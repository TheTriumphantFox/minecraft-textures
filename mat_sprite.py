"""
mat_sprite.py -- sprite renderers that fix coverage and mipmap fringing.

Two problems this solves:

* coverage. A sprite that is 0% opaque in the middle of its own tile reads as
  nothing in game. `flame_strip` bisects its threshold until the 16x16 box
  filtered coverage of frame 0 matches vanilla's, measured from the reference
  art rather than hardcoded.
* mipmap fringing. Minecraft averages RGB across transparent pixels when it
  builds mip levels, so RGB under alpha==0 must already be the colour of the
  nearest opaque pixel. `bleed_rgb` does that; every sprite renderer here ends
  with it.
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from mcgen import LIGHT

VANILLA = os.path.expanduser("~/Projects/minecraft-reference/26.3/block")
REF = os.path.dirname(VANILLA)            # the reference tree, a generator input


# ------------------------------------------------------------------ helpers --
def bleed_rgb(rgba):
    """Copy the nearest opaque pixel's RGB into every transparent pixel."""
    a = np.asarray(rgba, dtype=np.uint8).copy()
    transparent = a[..., 3] == 0
    if transparent.any() and not transparent.all():
        iy, ix = ndimage.distance_transform_edt(transparent, return_indices=True)[1]
        a[..., :3][transparent] = a[..., :3][iy[transparent], ix[transparent]]
    return a


def pnoise(rng, cx, cy, w, h):
    """Periodic value noise on a w x h canvas: cx cycles across, cy down.

    The grid is tiled 3x3 before the resize and the middle third is cropped,
    so bicubic never samples past an image edge (PIL clamps there, which used
    to leave a hard seam one tile wide). Every edge of the crop is surrounded
    by copies of itself, which is what makes the noise wrap.
    """
    cx, cy = max(2, int(cx)), max(2, int(cy))
    grid = np.array([[rng.random() for _ in range(cx)] for _ in range(cy)], dtype=np.float64)
    tile = np.tile(grid, (3, 3))
    img = Image.fromarray((tile * 255).astype(np.uint8), "L")
    img = img.resize((3 * w, 3 * h), Image.BICUBIC)
    return np.asarray(img, dtype=np.float64)[h:2 * h, w:2 * w] / 255.0


def fbm(rng, cx, cy, w, h, octaves=4):
    """Periodic fractal noise, amplitude halved and cycles doubled per octave."""
    acc = np.zeros((h, w))
    amp = 1.0
    tot = 0.0
    for k in range(octaves):
        acc += amp * pnoise(rng, cx * (2 ** k), cy * (2 ** k), w, h)
        tot += amp
        amp *= 0.5
    return acc / tot


def _hex(h):
    return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], dtype=np.float64)


def ramp_rgb(stops, t):
    """Stops = [(pos, 0xRRGGBB), ...]; t is a float array -> (h, w, 3) float."""
    out = np.zeros(t.shape + (3,))
    pos = [s[0] for s in stops]
    cols = [_hex(s[1]) for s in stops]
    for i in range(len(stops) - 1):
        lo, hi = pos[i], pos[i + 1]
        m = (t >= lo) & (t <= hi) if i < len(stops) - 1 else (t >= lo)
        f = np.clip((t - lo) / max(1e-6, hi - lo), 0.0, 1.0)[..., None]
        out = np.where(m[..., None], cols[i] * (1 - f) + cols[i + 1] * f, out)
    out[t > pos[-1]] = cols[-1]
    out[t < pos[0]] = cols[0]
    return out


def vanilla_coverage(name):
    """(frame-0 coverage, mean coverage over all frames) at the audit's 16x16 metric."""
    im = Image.open(os.path.join(VANILLA, name + ".png")).convert("RGBA")
    w = im.size[0]
    cov = []
    for i in range(im.size[1] // w):
        f = np.asarray(im.crop((0, i * w, w, (i + 1) * w)).resize((16, 16),
                                                                 Image.BOX))[..., 3]
        cov.append(float((f > 127).mean()))
    return cov[0], sum(cov) / len(cov)


def vanilla_frame0(name):
    """Top frame of the vanilla sprite as RGBA uint8, plus its 16x16 coverage."""
    im = Image.open(os.path.join(VANILLA, name + ".png")).convert("RGBA")
    w = im.size[0]
    top = np.asarray(im.crop((0, 0, w, w)))
    cov = float((np.asarray(Image.fromarray(top).resize((16, 16), Image.BOX))[..., 3] > 127).mean())
    return top, cov


# ------------------------------------------------------------------- vines --
# Names whose vanilla art tiles in y (and, for vine, in x): the sprite must
# keep that, so the source is tiled before it is warped and the displacement
# field is periodic over one tile.
WRAP_Y = {"vine", "cave_vines_plant", "cave_vines_plant_lit", "weeping_vines_plant",
          "twisting_vines_plant", "pale_hanging_moss"}
WRAP_X = {"vine"}


def guided_sprite(size, rng, pal, name):
    """Redraw one vanilla sprite: its shape and colour, our detail and edges.

    The vanilla top frame is upscaled, warped by a periodic displacement field
    (about 5 px at 256, ~6 cycles), hard-thresholded at alpha 0.5, then given a
    baked height map and fine grain. Wrapping art is tiled 3x before the warp
    and the middle tile is cropped out, so the seams still join.
    """
    src, _ = vanilla_frame0(name)
    src = bleed_rgb(src)
    wrap_y, wrap_x = name in WRAP_Y, name in WRAP_X
    pad = int(round(size * 0.10))
    amp = 5.0 * size / 256.0

    # --- canvas: 3 tiles along a wrapping axis, transparent padding otherwise
    oy = size if wrap_y else pad
    ox = size if wrap_x else pad
    H = 3 * size if wrap_y else size + 2 * pad
    W = 3 * size if wrap_x else size + 2 * pad
    up = np.asarray(Image.fromarray(src).resize((size, size), Image.BICUBIC))
    blank_v = np.zeros((pad, size, 4), dtype=np.uint8)
    canvas = np.concatenate(([up] * 3) if wrap_y else ([blank_v, up, blank_v]), 0)
    blank_h = np.zeros((canvas.shape[0], pad, 4), dtype=np.uint8)
    canvas = np.concatenate(([canvas] * 3) if wrap_x else ([blank_h, canvas, blank_h]), 1)

    # --- displacement field, periodic over one tile on the wrapping axes
    def field(cx, cy):
        fx = pnoise(rng, cx, cy, size, size) - 0.5
        fy = pnoise(rng, cx, cy, size, size) - 0.5
        if wrap_y:
            fx, fy = np.tile(fx, (3, 1)), np.tile(fy, (3, 1))
        if wrap_x:
            fx, fy = np.tile(fx, (1, 3)), np.tile(fy, (1, 3))
        py = (0, 0) if wrap_y else (pad, pad)
        px = (0, 0) if wrap_x else (pad, pad)
        return (np.pad(fx, (py, px), mode="edge") * amp, np.pad(fy, (py, px), mode="edge") * amp)

    dx, dy = field(6, 6)
    yy, xx = np.mgrid[0:H, 0:W]
    coords = (np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1))
    warped = np.stack([ndimage.map_coordinates(canvas[..., c].astype(np.float64), coords,
                                               order=1, mode="nearest") for c in range(4)], -1)
    warped = warped[oy:oy + size, ox:ox + size]

    alpha = np.where(warped[..., 3] >= 128.0, 255.0, 0.0)
    mask = alpha > 0
    rgb = warped[..., :3].astype(np.float64)

    # --- baked height map: distance in from the edge, plus vanilla's own shading
    cap = 9.0 * size / 256.0
    h = np.minimum(ndimage.distance_transform_edt(mask), cap)
    h = ndimage.gaussian_filter(h, 1.2 * size / 256.0)
    luma = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    h = h + 0.5 * luma
    gy, gx = np.gradient(h)
    slope = -(gx * LIGHT[0] + gy * LIGHT[1])
    norm = max(1e-6, float(np.quantile(np.abs(slope[mask]), 0.98)) if mask.any() else 1.0)
    mul = 0.96 + 0.24 * np.clip(slope / norm, -1.0, 1.0)
    mul = np.clip(mul, 0.72, 1.20)

    # --- fine mottling, then grain that runs along the length of the sprite
    mul = mul * (1.0 + 0.22 * (pnoise(rng, 40, 40, size, size) - 0.5))
    mul = mul * (1.0 + 0.16 * (pnoise(rng, 60, 15, size, size) - 0.5))
    rgb = np.clip(rgb * mul[..., None], 0, 255)

    out = np.dstack([rgb, alpha])
    return Image.fromarray(bleed_rgb(out.astype(np.uint8)))


BLOSSOM = {"flowering_azalea_leaves"}
# full-block leaves: repeat both ways, no stems
LEAF_CUBE = {"acacia_leaves", "azalea_leaves", "birch_leaves", "cherry_leaves", "dark_oak_leaves",
             "flowering_azalea_leaves", "jungle_leaves", "mangrove_leaves", "oak_leaves",
             "orange_poplar_leaves", "pale_oak_leaves", "red_poplar_leaves", "spruce_leaves",
             "yellow_poplar_leaves"}
WRAP_Y = WRAP_Y | LEAF_CUBE
WRAP_X = WRAP_X | LEAF_CUBE
LEAFY = ("vine", "cave_vines", "cave_vines_lit", "cave_vines_plant",
         "cave_vines_plant_lit")


def _offs(name, S):
    """Draw offsets that make a wrapping sprite join at its edges."""
    ys = (-S, 0, S) if name in WRAP_Y else (0,)
    xs = (-S, 0, S) if name in WRAP_X else (0,)
    return [(dy, dx) for dy in ys for dx in xs]


def _leaf_half_width(u, W):
    """Half the leaf's width at u along its axis (0 base, 1 tip), widest below the middle."""
    return 0.5 * W * np.sin(np.pi * u ** 0.75)


def _leaf_outline(rng, L, W, ang, tooth=0.06, n=14):
    """Ovate leaf with its base at the origin and a slightly toothed edge.

    The axis runs along (-sin ang, cos ang) in image coordinates, so ang = 0 hangs
    straight down. Returns (right side, left side), each from base to tip.
    """
    ax, ay = -np.sin(ang), np.cos(ang)
    px, py = np.cos(ang), np.sin(ang)
    sides = []
    for sgn in (1, -1):
        side = []
        for i in range(n + 1):
            u = i / n
            h = sgn * _leaf_half_width(u, W) * (1.0 + tooth * rng.uniform(-1, 1))
            side.append((L * u * ax + h * px, L * u * ay + h * py))
        sides.append(side)
    return sides


def leafy_sprite(size, rng, name, stems=True):
    """Return a (size, size) RGBA PIL image for one of the LEAFY or LEAF_CUBE names."""
    src, vcov = vanilla_frame0(name)
    S = 2 * size                          # draw at 2x, downsample at the end
    u = np.asarray(Image.fromarray(src).resize((S, S), Image.BICUBIC))
    M = u[..., 3] > 127                   # vanilla's own coverage, upscaled
    M3 = np.tile(M, (3, 3))              # same mask over the whole canvas
    M16 = M.reshape(16, S // 16, 16, S // 16).mean(axis=(1, 3)) > 0.35

    opaque = src[..., 3] > 127
    r, g, b = (src[..., i].astype(np.int32) for i in range(3))
    berry = (opaque & (r > 170) & (r > 1.25 * g)) if name.endswith("_lit") else np.zeros_like(opaque)
    leafpx = opaque & ~berry
    if name in BLOSSOM:                   # flowering art: the leaves are its green pixels
        leafpx = leafpx & (g >= r)
    mean_leaf = np.array([src[..., i][leafpx].mean() for i in range(3)]) if leafpx.any() \
        else np.array([90, 120, 60], float)
    luma_v = float((0.299 * src[..., 0] + 0.587 * src[..., 1] + 0.114 * src[..., 2])[opaque].mean()) \
        if opaque.any() else 120.0
    brown = leafpx & (r > g)
    stem_col = (np.array([src[..., i][brown].mean() for i in range(3)]) if brown.any()
                else mean_leaf * 0.8)
    neutral = name == "vine" or np.median(_hsv(src[..., :3].astype(float))[1][opaque]) < 0.06
    if neutral:                           # tinted art is grey in vanilla; keep it grey
        v = 0.65 * luma_v
        stem_col = np.array([v, v, v])

    # The canvas is three tiles wide and tall; every element is stamped at all
    # nine offsets, so whatever hangs off one edge lands on the opposite one and
    # the tile still joins. The middle tile is cropped out at the end.
    cv = Image.new("RGBA", (3 * S, 3 * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(cv)
    wrap_y, wrap_x = name in WRAP_Y, name in WRAP_X
    offs = [(dy, dx) for dy in ((-S, 0, S) if wrap_y else (0,))
            for dx in ((-S, 0, S) if wrap_x else (0,))]

    def poly(pts, col, off=(0, 0)):
        for dy, dx in offs:
            dr.polygon([(x + dx + S + off[0], y + dy + S + off[1]) for x, y in pts],
                       fill=col)

    # ---- stems: 2-3 wavy vertical strokes at the densest columns of M
    dens = ndimage.gaussian_filter1d(M.mean(axis=0), S / 24.0)
    cand = [x for x in range(2, S - 2)
            if dens[x] >= dens[max(0, x - S // 12):x + S // 12].max() - 1e-9]
    cand.sort(key=lambda x: -dens[x])
    xs = []
    for x in cand:
        if all(abs(x - q) > 0.22 * S for q in xs):
            xs.append(x)
    for x0 in (xs[:rng.randint(2, 3)] if stems else []):
        wdt = rng.uniform(5.0, 6.0) * size / 256.0 * 2
        cyc = rng.choice([1, 2]) if name in WRAP_Y else rng.uniform(0.8, 1.6)
        ph = rng.uniform(0, 2 * np.pi)
        amp = rng.uniform(0.03, 0.07) * S
        left, right = [], []
        for i in range(0, 65):
            y = S * i / 64.0
            x = x0 + amp * np.sin(2 * np.pi * cyc * i / 64.0 + ph)
            left.append((x - wdt, y))
            right.append((x + wdt, y))
        poly(left + right[::-1], tuple(int(round(c)) for c in stem_col))

    # ---- leaves, until the 16x16 coverage matches vanilla's own
    #
    # Every leaf is stamped at each wrapping offset, so one hanging over a wrapping
    # edge continues on the far side and the tile joins. On a non-wrapping axis it
    # must stay inside the tile.
    B = S // 16
    bled = bleed_rgb(src)                 # a leaf's base can land on a transparent vanilla pixel

    def a16of(img):
        a = np.asarray(img)[S:S + S, S:S + S, 3] > 127
        return a.reshape(16, B, 16, B).mean(axis=(1, 3)) > 0.5

    def draw_leaf(x, y, L, ang, br):
        nonlocal cv, dr
        W = 0.55 * L
        right, left = _leaf_outline(rng, L, W, ang)
        local = right + left[::-1][1:-1]
        wx = x + np.array([p[0] for p in local])
        wy = y + np.array([p[1] for p in local])
        if (not wrap_x and (min(wx) < 0 or max(wx) >= S)) or \
                (not wrap_y and (min(wy) < 0 or max(wy) >= S)):
            return False
        at = lambda pts: [(px + x, py + y) for px, py in pts]
        # a full-block leaf takes vanilla's pixel at its base, so mixed and autumn colours survive
        here = bled[int(y) // B % 16, int(x) // B % 16, :3] if name in LEAF_CUBE and not neutral else mean_leaf
        tint = lambda k: tuple(int(np.clip(c * br * k, 0, 255)) for c in here)
        # shadow first, and only where the sprite is already opaque, so a
        # shadow can never add coverage
        sh = Image.new("RGBA", (3 * S, 3 * S), (0, 0, 0, 0))
        dsh = ImageDraw.Draw(sh)
        for dy, dx in offs:
            dsh.polygon([(px + dx + S + 3 * size / 256 * 2, py + dy + S + 4 * size / 256 * 2)
                         for px, py in at(local)], fill=(0, 0, 0, 70))
        sa = np.asarray(sh).copy()
        sa[..., 3] = np.where(np.asarray(cv)[..., 3] > 0, sa[..., 3], 0)
        cv = Image.alpha_composite(cv, Image.fromarray(sa))
        dr = ImageDraw.Draw(cv)
        # the leaf, then one side of the midrib in shade
        poly(at(local), tint(1.0))
        poly(at(left), tint(0.85))
        # midrib and side veins, kept inside the outline
        ax, ay = -np.sin(ang), np.cos(ang)
        px, py = np.cos(ang), np.sin(ang)
        rib, vein = tint(1.2), tint(1.1)
        nv = rng.randint(4, 6)
        for dy, dx in offs:
            ox, oy = x + dx + S, y + dy + S
            dr.line([(ox, oy), (ox + L * ax, oy + L * ay)], fill=rib,
                    width=max(2, int(round(2 * size / 256 * 2))))
            for i in range(nv):
                t = (i + 1) / (nv + 1.0)
                e = min(1.0, t + 0.14)
                reach = 0.82 * _leaf_half_width(e, W)
                for sgn in (-1, 1):
                    dr.line([(ox + t * L * ax, oy + t * L * ay),
                             (ox + e * L * ax + sgn * reach * px,
                              oy + e * L * ay + sgn * reach * py)],
                            fill=vein, width=max(1, int(round(1 * size / 256 * 2))))
        return True

    def try_leaf(y, x, lmin, lmax):
        if not M[y, x] or np.asarray(cv)[y + S, x + S, 3] > 40:
            return False
        return draw_leaf(x, y, rng.uniform(lmin, lmax) * (2.0 * size / 256.0),
                         rng.uniform(-70, 70) * np.pi / 180.0,
                         rng.uniform(0.72, 1.22))

    placed = tries = 0
    while tries < 30000 and placed < 400:
        tries += 1
        a16 = a16of(cv)
        if float(a16.mean()) >= vcov:
            break
        ys, xs = np.nonzero(M16)
        if not len(ys):
            break
        cell = (int(rng.choice(ys)), int(rng.choice(xs)))
        y = cell[0] * B + rng.randrange(B)
        x = cell[1] * B + rng.randrange(B)
        if try_leaf(y, x, 20, 34):
            placed += 1

    # ---- berries: vanilla's own, so the lit set lines up across the family
    if name.endswith("_lit"):
        lab, n = ndimage.label(berry)
        for i in range(1, n + 1):
            ys, xs2 = np.nonzero(lab == i)
            if len(ys) < 2:
                continue
            cy, cx = (ys.mean() + 0.5) * (S / 16.0), (xs2.mean() + 0.5) * (S / 16.0)
            rad = np.sqrt(len(ys) / np.pi) * (S / 16.0)
            y0, y1 = int(cy - rad - 1) + S, int(cy + rad + 2) + S
            x0, x1 = int(cx - rad - 1) + S, int(cx + rad + 2) + S
            cy, cx = cy + S, cx + S
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2) / max(1e-6, rad)
            t = np.clip(1.0 - d, 0, 1)
            col = ramp_rgb([(0, 0xD07010), (1, 0xFFD060)], t)
            hl = np.clip(1.0 - np.sqrt((yy - (cy - 0.45 * rad)) ** 2 +
                                       (xx - (cx - 0.4 * rad)) ** 2) / (0.55 * rad), 0, 1)
            col = np.clip(col + (110 * hl)[..., None], 0, 255)
            a = np.where(d <= 1.0, 255, 0).astype(np.uint8)
            patch = Image.fromarray(np.dstack([col.astype(np.uint8), a]))
            for dy, dx in offs:
                cv.paste(patch, (x0 + dx, y0 + dy), patch)

    # ---- blossoms: small five-petal flowers where vanilla has its pink pixels
    if name in BLOSSOM:
        dr = ImageDraw.Draw(cv)
        ys, xs2 = np.nonzero(opaque & (r > g * 1.1))
        for y, x in zip(ys, xs2):
            cx, cy = (x + 0.5) * B + S, (y + 0.5) * B + S
            c = tuple(int(q) for q in src[y, x, :3])
            pr = B * 0.34
            for i in range(5):
                a2 = i * 2 * math.pi / 5 + rng.uniform(0, 1)
                px, py = cx + math.cos(a2) * pr, cy + math.sin(a2) * pr
                dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=c + (255,))
            dr.ellipse([cx - pr * 0.5, cy - pr * 0.5, cx + pr * 0.5, cy + pr * 0.5], fill=(240, 215, 120, 255))

    # ---- downsample, hard alpha, grain, bleed
    mid = cv.crop((S, S, 2 * S, 2 * S))
    out = mid.resize((size, size), Image.BOX)
    a = np.asarray(out).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    m = a[..., 3] > 0
    if neutral:
        lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])
        a[..., :3] = np.round(lum)[..., None].astype(np.uint8)
    mul = 1.0 + 0.14 * (pnoise(random.Random(rng.randrange(1 << 30)), 60, 60, size, size) - 0.5)
    a[..., :3] = np.clip(a[..., :3] * np.where(m, mul, 1.0)[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(bleed_rgb(a))


# ---------------------------------------------------------------- fire set --
FIRE_RAMP = [(0.00, 0xB8300A), (0.25, 0xE8620F), (0.55, 0xF7A21B),
             (0.80, 0xFFD84A), (1.00, 0xFFF6C8)]
SOUL_RAMP = [(0.00, 0x0E4A4E), (0.25, 0x1E8A96), (0.55, 0x46C8CE),
             (0.80, 0x8AE8E8), (1.00, 0xD8FBF8)]


def flame_strip(size, rng, pal):
    """Vertical flame: scrolling periodic noise, thresholded to vanilla coverage.

    pal keys: src (vanilla name to match), frames, soul, campfire, scale.
    Returns a (size, size*frames) RGBA strip.
    """
    frames = int(pal.get("frames", 16))
    src = pal.get("src", "fire_0")
    # vanilla's own coverage, both readings: frame 0 alone and the mean over its
    # frames. Aim between them so either comparison lands inside the tolerance.
    f0cov, mcov = vanilla_coverage(src)
    target = 0.5 * (f0cov + mcov)
    if pal.get("target_scale", 1.0) != 1.0:
        target *= pal["target_scale"]

    ss = 2                       # supersample, kills the stair-step edge
    w, h = size * ss, size * ss
    # more cycles across than up, so the features read as tall tongues
    A = fbm(rng, 6, 2, w, h)
    B = fbm(rng, 11, 3, w, h)
    # 1-D periodic noise in x (~5 cycles); the two copies travel sideways in
    # opposite directions, and at t=1 each has moved a whole tile width, so the
    # loop is exact.
    T1 = pnoise(rng, 5, 2, w, h)
    T2 = pnoise(rng, 5, 2, w, h)

    yy = 1.0 - (np.arange(h) + 0.5) / h          # 0 at the bottom of the tile
    xx = (np.arange(w) + 0.5) / w - 0.5
    # A campfire flame is a plume, not a column: it narrows as it rises, so the
    # sideways falloff is a Gaussian whose width shrinks with height.
    camp = bool(pal.get("campfire"))
    gauss = None
    if camp:
        gauss = np.exp(-((xx[None, :] / (0.30 * (1.0 - 0.75 * yy[:, None]))) ** 2))

    def field(t):
        # flames rise: content moves to lower row numbers as the frame advances
        k = int(round(t * h))
        a = np.roll(A, -k, axis=0)
        b = np.roll(B, -2 * k, axis=0)
        F = 0.65 * a + 0.35 * b
        # each column burns to its own height, and that height travels sideways
        c = int(round(t * w))
        tt = 0.5 * (np.roll(T1, c, axis=1) + np.roll(T2, -c, axis=1))
        H = (0.72 + 0.28 * tt) if camp else (0.62 + 0.38 * tt)
        prof = np.clip(1.0 - yy[:, None] / (0.96 * H), 0.0, 1.0) ** 0.55
        if gauss is not None:
            prof = prof * gauss
        return prof * (0.35 + 1.3 * F)

    def cov_of(I, thr):
        m = I >= thr
        small = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(
            (16, 16), Image.BOX))
        return float((small > 127).mean())

    # the fields do not depend on the threshold, so scroll them once
    fields = [field(f / frames) for f in range(frames)]

    def cov(thr):
        # mean coverage over every frame, the metric the acceptance check uses
        return sum(cov_of(I, thr) for I in fields) / frames

    # One threshold per frame, each hitting the same coverage: the flame shape
    # still changes frame to frame, but the sprite never thins out and re-swells,
    # so frame 0 and the frame mean agree and both match vanilla.
    thrs, spans = [], []
    for I in fields:
        lo, hi = 0.0, float(I.max())
        for _ in range(26):
            mid = 0.5 * (lo + hi)
            if cov_of(I, mid) > target:
                lo = mid
            else:
                hi = mid
        t = 0.5 * (lo + hi)
        thrs.append(t)
        # spread the colour ramp over the range the flame actually occupies
        spans.append(max(1e-3, float(np.quantile(I[I >= t], 0.97)) - t))

    out = np.zeros((size * frames, size, 4), dtype=np.uint8)
    for f in range(frames):
        I, thr, span = fields[f], thrs[f], spans[f]
        m = I >= thr
        # 2x2 supersampled coverage -> soft 1 px edge, hard elsewhere
        aa = m.reshape(size, ss, size, ss).mean(axis=(1, 3))
        alpha = np.where(aa > 0.97, 255.0, np.where(aa < 0.03, 0.0, aa * 255.0))
        u = np.clip((I.reshape(size, ss, size, ss).mean(axis=(1, 3)) - thr) / span, 0.0, 1.0)
        col = ramp_rgb(pal.get("ramp", SOUL_RAMP if pal.get("soul") else FIRE_RAMP), u)
        rgba = np.dstack([col, alpha])
        out[f * size:(f + 1) * size] = bleed_rgb(np.clip(rgba, 0, 255).astype(np.uint8))
    return Image.fromarray(out)


# ----------------------------------------------------------------- remaster --
# For art whose layout matters: machine faces, multi-part models and anything
# with holes. The game maps exact rectangles of these textures onto model parts,
# so vanilla's layout and alpha are kept on its own pixel grid and only the
# surface gets new detail. The result stays in vanilla's colours and tint.
def vanilla_frames(name):
    """Every frame of a vanilla texture as RGBA uint8 arrays, top to bottom."""
    im = Image.open(os.path.join(VANILLA, name + ".png")).convert("RGBA")
    w = im.size[0]
    return [np.asarray(im.crop((0, i * w, w, (i + 1) * w))) for i in range(im.size[1] // w)]


def _hsv(a):
    r, g, b = a[..., 0] / 255.0, a[..., 1] / 255.0, a[..., 2] / 255.0
    mx, mn = a.max(2) / 255.0, a.min(2) / 255.0
    d = mx - mn + 1e-6
    h = np.select([mx == r, mx == g], [((g - b) / d) % 6, (b - r) / d + 2], (r - g) / d + 4) * 60
    return h, d / (mx + 1e-6), mx


def remaster_frames(name, size, rng):
    """Vertical RGBA strip, one frame per vanilla frame, sharing one detail pattern."""
    frames = vanilla_frames(name)
    w = frames[0].shape[0]
    k = size // w
    if k * w != size:
        raise ValueError(f"{name}: width {w} does not divide {size}")
    # noise is drawn once, so an animated texture's surface stays put between frames
    L0 = frames[0][..., :3].mean(2).astype(float)
    horiz = np.abs(np.diff(L0, axis=1)).mean() <= np.abs(np.diff(L0, axis=0)).mean()
    gx, gy = (8, 70) if horiz else (70, 8)      # cycles across, cycles down
    grain = fbm(rng, gx, gy, size, size, 3) - 0.5
    speck = fbm(rng, 28, 28, size, size, 4) - 0.5
    brush = pnoise(rng, gx * 2, gy * 2, size, size) - 0.5
    mottle = fbm(rng, 14, 14, size, size, 4) - 0.5
    out = np.zeros((size * len(frames), size, 4), dtype=np.uint8)
    for i, src in enumerate(frames):
        tile = (src[..., 3] > 127).mean() > 0.995
        s = bleed_rgb(src)[..., :3]
        if tile:      # bicubic across the tile edge, so a full face still repeats cleanly
            big = Image.fromarray(np.tile(s, (3, 3, 1))).resize((3 * size, 3 * size), Image.BICUBIC)
            up = np.asarray(big)[size:2 * size, size:2 * size]
        else:
            up = np.asarray(Image.fromarray(s).resize((size, size), Image.BICUBIC))
        near = np.kron(s, np.ones((k, k, 1), dtype=np.uint8))
        col = 0.5 * up.astype(float) + 0.5 * near.astype(float)
        alpha = np.kron(src[..., 3], np.ones((k, k), dtype=np.uint8))
        h, sat, val = _hsv(col)
        wood = (h >= 15) & (h <= 52) & (sat >= 0.22) & (val < 0.85)
        metal = (sat < 0.14) & (val >= 0.48)
        stone = (sat < 0.28) & (val < 0.48)
        d = np.where(wood, 0.55 * grain,
                     np.where(metal, 0.16 * brush + 0.06 * speck,
                              np.where(stone, 0.42 * speck, 0.30 * mottle)))
        lum = (col * [0.299, 0.587, 0.114]).sum(2)
        gy2, gx2 = np.gradient(ndimage.gaussian_filter(lum, 2.2 * size / 256))
        sl = -(gx2 * LIGHT[0] + gy2 * LIGHT[1])
        sl = np.clip(sl / max(1e-6, float(np.quantile(np.abs(sl), 0.985))), -1, 1)
        rgb = np.clip(col * ((1 + d) * (1 + 0.16 * sl))[..., None], 0, 255)
        out[i * size:(i + 1) * size] = bleed_rgb(np.dstack([rgb, alpha]).astype(np.uint8))
    return Image.fromarray(out)


def match_vanilla(img, name, grey=False):
    """Scale RGB so the mean colour equals vanilla's. grey=True drops chroma first (tinted art)."""
    a = np.asarray(img.convert("RGBA")).astype(float)
    a0 = a[:a.shape[1]]
    v = vanilla_frames(name)[0].astype(float)
    vm, pm = v[..., 3] > 127, a0[..., 3] > 127
    if grey:
        lum = (a[..., :3] * [0.299, 0.587, 0.114]).sum(2)
        if vm.any() and pm.any():     # at most 1.6x vanilla's contrast
            vstd = (v[..., :3][vm] * [0.299, 0.587, 0.114]).sum(1).std()
            mid, pstd = lum[:a.shape[1]][pm].mean(), lum[:a.shape[1]][pm].std()
            lum = mid + (lum - mid) * min(1.0, 1.6 * vstd / max(pstd, 1e-6))
        a[..., 0], a[..., 1], a[..., 2] = lum, lum, lum
        a0 = a[:a.shape[1]]
    if not vm.any() or not pm.any():
        return img
    target = v[..., :3][vm].mean(0)
    rgb = a[..., :3]
    if grey:
        a[..., :3] = np.clip(rgb + (target.mean() - rgb[:a.shape[1]][pm].mean()), 0, 255)
        return Image.fromarray(a.astype(np.uint8))
    for _ in range(4):        # repeated, because clipping at 255 keeps one pass short of the target
        cur = rgb[:a.shape[1]][pm].mean(0)
        rgb = np.clip(rgb * np.clip(target / np.maximum(cur, 1.0), 0.3, 3.0), 0, 255)
    a[..., :3] = rgb
    return Image.fromarray(a.astype(np.uint8))


# -------------------------------------------------------------------- plants --
# For art on crossed planes (flowers, grass, crops, saplings): the game shows the
# whole tile, so its pixel grid need not survive. Each vertical run of foliage
# pixels becomes a tapered blade, a sapling's or fern's foliage becomes small
# leaves, and coloured parts (petals, fruit) keep vanilla's smoothed shape.
TREE_PLANTS = ("_sapling", "fern", "large_fern_top", "large_fern_bottom")


def plant_sprite(size, rng, name):
    src = vanilla_frames(name)[0]
    w = src.shape[0]
    S = 2 * size
    K = S / w
    op = src[..., 3] > 127
    h, sat, val = _hsv(src[..., :3].astype(float))
    grey = op.any() and sat[op].mean() < 0.06
    green = (h >= 55) & (h <= 175) & (sat >= 0.12)
    brown = (h >= 12) & (h < 45) & (sat >= 0.25) & (val < 0.62)
    white = (sat < 0.25) & (val > 0.72)       # white petals are petals, not foliage
    head = (op & ~green & ~brown & ((sat >= 0.28) | white)) if not grey else np.zeros_like(op)
    # no green at all, or a coloured mass rising from the ground (wheat, nether roots): all foliage
    if (op & green).sum() < 0.08 * op.sum() or (head.sum() > 0.6 * op.sum() and head[-3:].any()):
        head = np.zeros_like(op)
    foliage = op & ~head
    cv = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(cv)

    def blade(x0, y0, x1, y1, wd, col, tip=True):
        """Tapered curved blade from base to tip, with a shaded side and a midrib."""
        n = 10
        bend = rng.uniform(-0.18, 0.18) * abs(y1 - y0)
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) + 1e-6
        px, py = -dy / ln, dx / ln
        lf, rt, mid = [], [], []
        for i in range(n + 1):
            t = i / n
            c = 4 * t * (1 - t) * bend
            cx, cy = x0 + dx * t + px * c, y0 + dy * t + py * c
            hw = wd * (1 - t ** 1.6 if tip else 1) * 0.5
            lf.append((cx + px * hw, cy + py * hw))
            rt.append((cx - px * hw, cy - py * hw))
            mid.append((cx, cy))
        dr.polygon(lf + rt[::-1], fill=col + (255,))
        dr.polygon(mid + rt[::-1], fill=tuple(int(c * 0.72) for c in col) + (255,))
        dr.line(mid, fill=tuple(min(255, int(c * 1.18)) for c in col) + (255,), width=max(1, int(wd * 0.12)))

    def shade(c, k):
        """One brightness factor for all channels, so grey art stays grey."""
        return tuple(int(np.clip(q * k, 0, 255)) for q in c)

    tree = name.endswith("_sapling") or name in TREE_PLANTS
    leafpx = foliage & ~brown if tree else np.zeros_like(foliage)
    if tree:
        foliage = foliage & ~leafpx
    runs = []
    for x in range(w):
        y = 0
        while y < w:
            if foliage[y, x]:
                e = y
                while e + 1 < w and foliage[e + 1, x]:
                    e += 1
                runs.append((x, y, e))
                y = e + 1
            else:
                y += 1
    rng.shuffle(runs)
    for x, y, e in runs:
        col = shade(src[y:e + 1, x, :3].mean(0), rng.uniform(0.82, 1.16))
        bx, lean = (x + 0.5) * K, rng.uniform(-0.9, 0.9) * K
        by, ty = (e + 1.0) * K, (y - 0.1) * K
        below = np.nonzero(foliage[e + 1:, x])[0]   # grow from the foliage below, so nothing floats
        if len(below) and below[0] <= 6:
            by = (e + 1 + below[0] + 0.5) * K
        wd = K * (rng.uniform(1.25, 1.7) if e - y >= 2 else rng.uniform(0.95, 1.15))
        blade(bx, by, bx + (lean if e - y >= 2 else lean * 0.3), ty, wd, col, tip=(e - y) >= 1)
        if e - y >= 3:      # a second, thinner blade makes tufts rather than posts
            blade(bx + rng.uniform(-0.3, 0.3) * K, by, bx + lean * 1.6, ty + rng.uniform(0.2, 1.4) * K,
                  wd * 0.6, shade(col, 0.9))
    if tree:
        ys, xs = np.nonzero(leafpx)
        order = list(range(len(ys)))
        rng.shuffle(order)
        target = op.mean()
        for rep in range(2):
            for j, i in enumerate(order):
                if rep and j % 8 == 0:
                    a16 = np.asarray(cv.resize((16, 16), Image.BOX))[..., 3] > 127
                    if a16.mean() >= target:
                        break
                y, x = ys[i], xs[i]
                ang = rng.uniform(-1.3, 1.3) + (math.pi if y < w * 0.4 and rng.random() < 0.5 else 0)
                L = K * rng.uniform(1.5, 2.6)
                cx, cy = (x + 0.5) * K, (y + 0.5) * K
                blade(cx, cy, cx - math.sin(ang) * L, cy + math.cos(ang) * L, L * 0.5,
                      shade(src[y, x, :3], rng.uniform(0.8, 1.2)))
    a = np.asarray(cv).copy()
    if head.any():
        s2 = bleed_rgb(np.dstack([src[..., :3], (head * 255).astype(np.uint8)]))
        up = np.asarray(Image.fromarray(s2).resize((S, S), Image.BICUBIC)).astype(float)
        hm = ndimage.gaussian_filter(np.kron(head, np.ones((int(K), int(K)))).astype(float), K * 0.22) > 0.5
        d = np.minimum(ndimage.distance_transform_edt(hm), K * 1.2)
        gy, gx = np.gradient(ndimage.gaussian_filter(d + up[..., :3].mean(2) * 0.05, K * 0.12))
        sl = -(gx * LIGHT[0] + gy * LIGHT[1])
        if hm.any():
            sl = np.clip(sl / max(1e-6, float(np.quantile(np.abs(sl[hm]), 0.98))), -1, 1)
        mul = (1 + 0.22 * sl) * (1 + 0.25 * (fbm(rng, 30, 30, S, S, 3) - 0.5))
        rgb = np.clip(up[..., :3] * mul[..., None], 0, 255)
        a[..., :3] = np.where(hm[..., None], rgb, a[..., :3])
        a[..., 3] = np.where(hm, 255, a[..., 3])
    o = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((size, size), Image.BOX)).copy()
    o[..., 3] = np.where(o[..., 3] >= 128, 255, 0)
    return Image.fromarray(bleed_rgb(o))
