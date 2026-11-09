"""
mat_core.py -- hard / mineral material archetypes.

Every renderer has the same signature:  f(size, rng, pal) -> PIL.Image
and returns a tileable image (RGBA where the material needs alpha).

`pal` is a plain dict so the registry can express a whole block family as a
palette swap on one recipe.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mcgen import LIGHT, S, Wrap, blob, fbm, hsl, lerp3, mixrgb, noise, shade

TAU = math.tau


# --------------------------------------------------------------- helpers ---
def ramp(stops, v):
    """Piecewise-linear hsl ramp. stops = [(pos, (h,s,l)), ...] sorted."""
    if v <= stops[0][0]:
        return stops[0][1]
    for i in range(len(stops) - 1):
        a, b = stops[i], stops[i + 1]
        if v <= b[0]:
            return lerp3(a[1], b[1], (v - a[0]) / max(1e-6, b[0] - a[0]))
    return stops[-1][1]


def base_field(size, rng, stops, octaves=None, warp=0.0):
    """Scalar fbm mapped through an hsl ramp via a 1024-entry LUT (fast)."""
    if octaves is None:
        octaves = ((1 / 8, 1), (1 / 4, .55), (1 / 2, .3), (1, .15))
    f = fbm(rng, octaves, size)
    if warp:
        f = np.clip(f + warp * (fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size) - .5), 0, 1)
    lut = np.array([hsl(*ramp(stops, i / 1023)) for i in range(1024)], dtype=np.uint8)
    return lut[np.clip(f * 1023, 0, 1023).astype(np.int32)]


def to_img(arr, mode="RGB"):
    return Image.fromarray(arr.astype(np.uint8), mode)


def grain(img, rng, amp=3.0):
    a = np.asarray(img, dtype=np.float64)
    a[..., :3] += np.random.normal(0, amp, a[..., :3].shape)
    return to_img(np.clip(a, 0, 255), img.mode)


def patch_light(img, rng, amp=0.09, cyc=1 / 4):
    f = fbm(rng, ((cyc, 1.0), (cyc * 2, .5)), img.size[0])
    a = np.asarray(img, dtype=np.float64)
    a[..., :3] *= ((1 - amp) + 2 * amp * f)[..., None]
    return to_img(np.clip(a, 0, 255), img.mode)


def speckle(d, wr, rng, n, rmin, rmax, stops, lum=(.8, 1.2), glow=0.0):
    """Scatter small particles (mineral flecks, sediment, fibres of dust)."""
    for _ in range(n):
        x, y = rng.uniform(0, wr.size), rng.uniform(0, wr.size)
        r = rng.uniform(rmin, rmax)
        c = shade(hsl(*ramp(stops, rng.random())), rng.uniform(*lum), int(glow))

        def go(px, py, c=c, r=r):
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)

        wr.around(x, y, r + 1, go)


def cracks(d, wr, rng, n, size, col_dark, col_light, width=1, curve=0.35, seg=9):
    """Conchoidal / desiccation cracks: dark line with a lit lip offset up-left."""
    for _ in range(n):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .08, size * .3)
        ang = rng.uniform(0, TAU)

        def go(px, py, x=x, y=y, L=L, ang=ang):
            pts = [(px, py)]
            a = ang
            for i in range(seg):
                a += rng.uniform(-curve, curve)
                pts.append((pts[-1][0] + math.cos(a) * L / seg,
                            pts[-1][1] + math.sin(a) * L / seg))
            for i in range(seg):
                d.line([pts[i], pts[i + 1]], fill=col_dark, width=width)
            for p in pts[1:-1]:
                d.point((p[0] + LIGHT[0], p[1] + LIGHT[1]), fill=col_light)

        wr.around(x, y, L + 4, go)


def edge_shade(img, rng, amp=0.10, width=10):
    """Subtle darkening toward the tile border -> faces read as solid, not flat."""
    size = img.size[0]
    a = np.asarray(img, dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size]
    edge = np.minimum(np.minimum(xx, size - 1 - xx), np.minimum(yy, size - 1 - yy))
    k = np.clip(edge / width, 0, 1)
    a[..., :3] *= (1 - amp + amp * k)[..., None]
    return to_img(np.clip(a, 0, 255), img.mode)


# ------------------------------------------------------------------ rock ---
def rock(size, rng, pal):
    """Massive mineral solid: stone, granite, diorite, andesite, deepslate,
    basalt, end stone, obsidian, quartz, blackstone."""
    img = to_img(base_field(size, rng, pal["ramp"], pal.get("oct"), pal.get("warp", 0)))
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(pal.get("fleck_n", .006) * size * size),
            *pal.get("fleck_r", (.7, 2.2)),
            pal.get("fleck", pal["ramp"]), lum=pal.get("fleck_lum", (.82, 1.16)))
    if pal.get("cracks", 12):
        lo = hsl(*ramp(pal["ramp"], .18))
        hi = hsl(*ramp(pal["ramp"], .85))
        cracks(d, wr, rng, pal.get("cracks", 12), size,
               shade(mixrgb(lo, pal.get("crack_col", lo), .5), .55),
               shade(hi, 1.14, 4), width=pal.get("crack_w", 1))
    return grain(patch_light(img, rng, pal.get("mottle", .08)), rng, pal.get("grain", 3.0))


def polished(size, rng, pal):
    """Cut/polished stone: same mineral, finer grain, fewer cracks, sheen."""
    p = dict(pal)
    p["cracks"] = pal.get("cracks", 4) // 3 or 1
    p["grain"] = pal.get("grain", 3.0) * .45
    p["mottle"] = pal.get("mottle", .08) * .55
    p["fleck_r"] = pal.get("fleck_r", (.8, 2.2))
    img = rock(size, rng, p)
    img = img.filter(ImageFilter.GaussianBlur(.5))
    a = np.asarray(img, dtype=np.float64)
    f = fbm(rng, ((1 / 3, 1),), size)
    a[..., :3] *= (1 + .05 * (f - .5))[..., None]
    return to_img(np.clip(a, 0, 255), "RGB")


def sedimentary(size, rng, pal):
    """Bedded rock: sandstone, red sandstone, purpur. Horizontal strata."""
    img = to_img(base_field(size, rng, pal["ramp"], pal.get("oct"), pal.get("warp", .1)))
    a = np.asarray(img, dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size]
    beds = (fbm(rng, ((1 / 6, 1),), size)[:, 0] * 9).repeat(size).reshape(size, size)
    band = np.sin((yy + beds) * TAU / rng.uniform(14, 30)) * .5 + .5
    a[..., :3] *= (1 - pal.get("bed_amp", .07) + pal.get("bed_amp", .07) * band[..., None])
    img = to_img(np.clip(a, 0, 255), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(.05 * size * size), .8, 2.4, pal.get("fleck", pal["ramp"]),
            lum=(.75, 1.25))
    if pal.get("cracks", 6):
        cracks(d, wr, rng, pal.get("cracks", 6), size,
               shade(hsl(*ramp(pal["ramp"], .2)), .6), shade(hsl(*ramp(pal["ramp"], .9)), 1.12))
    return grain(patch_light(img, rng, .07), rng, pal.get("grain", 2.6))


# ---------------------------------------------------------------- cobble ---
def voronoi(size, rng, grid):
    """Wrapped Voronoi cells from Poisson-ish seeds -> (cell index, dist to own
    seed, dist to runner-up, seeds). Random seeds give irregular polygons; the
    wrap keeps the tile seamless in both axes."""
    step = size / grid
    pts = []
    target = int(grid * grid * 1.35)
    tries = 0
    while len(pts) < target and tries < target * 40:
        tries += 1
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        ok = True
        for (px, py) in pts:
            dx = min(abs(x - px), size - abs(x - px))
            dy = min(abs(y - py), size - abs(y - py))
            if dx * dx + dy * dy < (step * .52) ** 2:
                ok = False
                break
        if ok:
            pts.append((x, y))
    yy, xx = np.mgrid[0:size, 0:size]
    xn, yn = xx / size, yy / size
    best = np.full((size, size), np.inf)
    sec = np.full((size, size), np.inf)
    idx = np.zeros((size, size), dtype=np.int32)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xn - px / size); dx = np.minimum(dx, 1 - dx)
        dy = np.abs(yn - py / size); dy = np.minimum(dy, 1 - dy)
        d2 = dx * dx + dy * dy
        m = d2 < best
        sec = np.where(m, best, sec)
        best = np.where(m, d2, best)
        idx = np.where(m, i, idx)
    return idx, np.sqrt(best), np.sqrt(sec), pts


def cobble(size, rng, pal, moss=0.0):
    """Angular fragments in dark mortar, solved as wrapped Voronoi cells so the
    stones actually pack: cobblestone, cobbled deepslate, gravel, boulder faces."""
    grid = pal.get("grid", 5)
    idx, best, sec, pts = voronoi(size, rng, grid)
    n = len(pts)
    cols = np.array([hsl(*ramp(pal["ramp"], rng.uniform(.2, .95))) for _ in range(n)],
                    dtype=np.float64)
    tone = np.array([rng.uniform(.82, 1.10) for _ in range(n)])
    nx = np.array([rng.uniform(-.55, .55) for _ in range(n)])
    ny = np.array([rng.uniform(-.55, .55) for _ in range(n)])
    facet = 1 + (nx * LIGHT[0] + ny * LIGHT[1]) * pal.get("facet", 1.5)
    a = cols[idx] * (tone * facet)[:, None][idx]
    # rounded faces: darken toward the joints, plus a lit lip just inside them
    thr = pal.get("mortar_w", .010)
    prox = np.clip((sec - best) / thr, 0, 1)
    a *= (pal.get("joint_floor", .34) + (1 - pal.get("joint_floor", .34)) * prox ** .55)[..., None]
    lip = np.clip(1 - np.abs(prox - .55) / .30, 0, 1)
    a *= (1 + pal.get("lip", .16) * lip)[..., None]
    # per-stone internal texture
    nz = fbm(rng, ((1 / 6, 1), (1 / 3, .5), (1 / 1, .25)), size)
    a *= (1 + pal.get("tex", .13) * (nz - .5) * 2)[..., None]
    img = to_img(np.clip(a, 0, 255), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(.012 * size * size), .7, 2.2, pal.get("fleck", pal["ramp"]),
            lum=(.8, 1.2))
    if moss or pal.get("moss_w"):
        w = moss or pal.get("moss_w", .4)
        m = fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size)
        b = np.asarray(img, dtype=np.float64)
        mc = np.asarray(hsl(*pal["moss"]), dtype=np.float64)
        k = np.clip((m - (1 - w)) / max(.001, w), 0, 1)[..., None] * .85
        b[..., :3] = b[..., :3] * (1 - k) + mc * k
        img = to_img(np.clip(b, 0, 255), "RGB")
    return grain(patch_light(img, rng, .08), rng, pal.get("grain", 2.4))


def bricks(size, rng, pal, moss=0.0, cracked=0.0, chiseled=False):
    """Course-laid masonry: bricks, stone bricks, mud bricks, nether bricks."""
    rows = pal.get("rows", 4)
    h = size / rows
    img = to_img(base_field(size, rng, pal["mortar"], ((1 / 4, 1), (1, .4))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for r in range(rows):
        off = (r % 2) * size / (2 * pal.get("per_row", 2))
        for c in range(pal.get("per_row", 2)):
            x0 = (c * size / pal.get("per_row", 2) + off) % size
            y0 = r * h
            col = hsl(*ramp(pal["ramp"], rng.uniform(.2, .95)))
            gap = max(2, int(size * .012))

            def go(px, py, col=col):
                d.rectangle([px + gap, py + gap, px + size / pal.get("per_row", 2) - gap,
                             py + h - gap], fill=col)
                # bevel: lit top-left, shaded bottom-right
                d.line([(px + gap, py + gap), (px + size / pal.get("per_row", 2) - gap, py + gap)],
                       fill=shade(col, 1.16, 6))
                d.line([(px + gap, py + gap), (px + gap, py + h - gap)], fill=shade(col, 1.10, 4))
                d.line([(px + gap, py + h - gap - 1), (px + size / pal.get("per_row", 2) - gap,
                                                       py + h - gap - 1)], fill=shade(col, .72))
                d.line([(px + size / pal.get("per_row", 2) - gap - 1, py + gap),
                        (px + size / pal.get("per_row", 2) - gap - 1, py + h - gap)],
                       fill=shade(col, .78))

            wr.around(x0, y0, size / pal.get("per_row", 2) + 4, go)
    img = img.filter(ImageFilter.GaussianBlur(.4))
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(.02 * size * size), .8, 2.6, pal["fleck"], lum=(.75, 1.25))
    if cracked:
        for _ in range(int(cracked * size * size * .0004)):
            x, y = rng.uniform(0, size), rng.uniform(0, size)
            cracks(d, wr, rng, 3, size // 3, shade(hsl(*ramp(pal["ramp"], .2)), .55),
                   shade(hsl(*ramp(pal["ramp"], .9)), 1.1), seg=6)
    if chiseled:
        d.rectangle([size * .28, size * .28, size * .72, size * .72],
                    outline=shade(hsl(*ramp(pal["ramp"], .25)), .6), width=3)
    if moss:
        m = fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size)
        a = np.asarray(img, dtype=np.float64)
        mc = np.asarray(hsl(*pal["moss"]), dtype=np.float64)
        k = np.clip((m - (1 - moss)) / max(.001, moss), 0, 1)[..., None] * .75
        a[..., :3] = a[..., :3] * (1 - k) + mc * k
        img = to_img(np.clip(a, 0, 255), "RGB")
    return grain(patch_light(img, rng, .08), rng, 2.6)
