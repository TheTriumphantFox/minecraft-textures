"""
op_filter.py -- the ink filter: vanilla art in, manga ink out.

One entry point, `ink_filter(frames, scale, seed, wrap)`, so run 2 can reuse it for items,
mobs and the interface. It turns any vanilla texture into

  * a small median-cut palette, pushed a little more saturated (flat colour, no gradients)
  * rounded region borders instead of pixel stair-steps
  * a brush-weighted ink line on every tone change and along the silhouette
  * diagonal hatching in the darkest tone
  * colour under the transparent pixels, so mipmaps do not get dark fringes

Everything is computed at twice the output size and reduced with a box filter, except binary
alpha, which is thresholded after reducing. All randomness comes from the seed that is handed
in (callers use zlib.crc32(name)), never from Python's hash, so a re-render is byte-identical.

A texture the game tints stays greyscale: `grey_mode` is the same test the acceptance check
uses, and in that mode every tone collapses to grey and the ink is grey 28.
"""

import colorsys
import fnmatch
import math

import numpy as np
from PIL import Image
from scipy import ndimage

# ---------------------------------------------------------------- knobs (all in output pixels, per 1 px of scale)
K = 5              # palette tones: min(K, unique colours in the vanilla art)
BLUR = .3          # region rounding: gaussian sigma on the one-hot masks
LUMA_EDGE = 28     # tones further apart than this get an ink line between them
W0 = .16           # mean ink half-width; the brush varies it by +-45%
HATCH_P = .75      # hatch period
HATCH_FRAC = .22   # stroke width as a fraction of the period
HATCH_MIN = .06    # hatch only if the darkest tone covers this much of the visible area
HATCH_NOISE = .55  # and only where a second noise field exceeds this
MIN_INK = .004     # ink floor: below this the texture reads as un-inked flat colour
PROTECT = 3        # extra tones kept for rare colours far from the palette: eyes, gems, buttons
PROTECT_DIST = 70  # how far from every tone (RGB, summed) a colour must be to earn one
SPECK = .012       # specks up to this share of the sprite's pixels merge into their surroundings...
SPECK_KEEP = 62    # ...unless they contrast with them by this much luma, which makes them a feature
FEATURE_CONTRAST = 32  # with features=N: islands up to N pixels this far from their surroundings stay crisp
SAT_T = .06        # HSV saturation above which a tone is pushed
SAT_MUL, VAL_MUL = 1.25, 1.05

# settings per texture category, passed straight to ink_filter. Mobs and the interface have far less
# room per feature than a block face, so they get thinner lines, less rounding and more tones.
CATEGORY = {
    "block": {}, "item": {},
    "entity": {"k": 9, "blur": .16, "w0": .14, "features": 10},
    "particle": {"blur": .2, "w0": .1, "features": 4},
    "painting": {"k": 8, "blur": .2, "w0": .1},
    "mob_effect": {"blur": .2, "w0": .1},
    "gui": {"k": 8, "blur": .12, "w0": .06, "features": 6, "luma_edge": 40, "hatching": False},
    "environment": {},
}

# named exceptions, first match wins, on "<category>/<path>". Noisy art gets fewer tones, which leaves fewer
# borders to ink. Instruments must keep their hands and needles, because that is how the game shows the reading.
OVERRIDES = (
    ("item/clock_*", {"k": 7, "blur": .12, "w0": .08, "features": 6}),
    ("item/compass_*", {"k": 7, "blur": .12, "w0": .08, "features": 6}),
    ("item/recovery_compass_*", {"k": 7, "blur": .12, "w0": .08, "features": 6}),
    ("item/diamond", {"k": 3}), ("item/emerald", {"k": 3}), ("item/lapis_lazuli", {"k": 3}), ("item/amethyst_shard", {"k": 3}),
    ("item/*_ingot", {"k": 3}), ("item/*_sword", {"k": 4}),
    ("item/*_sign", {"k": 3}), ("item/*_hanging_sign", {"k": 3}), ("block/*_sign", {"k": 3}), ("block/*_hanging_sign", {"k": 3}),
    ("entity/signs/*", {"k": 3}),
    ("entity/creeper/creeper", {"k": 4, "blur": .16, "w0": .14, "features": 12}),
)


def settings(rel):
    """ink_filter's keyword arguments for one texture."""
    for pattern, kw in OVERRIDES:
        if fnmatch.fnmatchcase(rel, pattern):
            return kw
    return CATEGORY[rel.split("/")[0]]


INK = (21, 17, 15)  # same ink as the hand-drawn textures
GREY_INK = 28       # tinted textures must stay greyscale, so they get grey ink

LUMA = np.array([.299, .587, .114], np.float32)


def luma8(c):
    return float(np.asarray(c, np.float32) @ LUMA)


def grey_mode(pix, tinted=False):
    """True when the art has to come out greyscale, because the game tints the block.

    The same test the acceptance check applies: pure grey vanilla art, or a tinted block
    whose vanilla art is within 8 of grey.
    """
    if not len(pix):
        return False
    spread = int((pix.max(1) - pix.min(1)).max())
    return spread <= 3 or (tinted and spread <= 8)


def tone(c, gm):
    """One palette colour in its final form: pushed for colour, collapsed for grey.

    The push never makes a tone darker in total: a saturated tone that lost brightness to the
    saturation boost is lifted back, so the pack keeps vanilla's light/dark balance (and the
    mean colour the game's tint and the acceptance check both look at).
    """
    c = tuple(int(v) for v in c)
    if gm:
        v = int(round(luma8(c)))
        return (v, v, v)
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    if s > SAT_T:
        s, v = min(1.0, s * SAT_MUL), min(1.0, v * VAL_MUL)
    out = tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, v))
    if sum(out) < sum(c) and sum(out) > 0:
        k = sum(c) / sum(out)
        out = tuple(min(255, round(x * k)) for x in out)
    return out


def palette(pix, k=K):
    """Median-cut one palette for the whole texture, every frame together, so animation
    does not flicker from frame to frame."""
    k = max(1, min(k, len(np.unique(pix, axis=0))))
    if k == 1:
        return np.unique(pix, axis=0)[:1]
    im = Image.fromarray(pix.reshape(-1, 1, 3), "RGB")
    q = im.quantize(colors=k, method=0)  # 0 = MEDIANCUT
    return np.array(q.getpalette()[:3 * k], np.uint8).reshape(k, 3)


def protect_rare(pix, pal, extra=PROTECT, dist=PROTECT_DIST):
    """Median cut averages a rare colour away, and on a mob that is the eyes. Add back the colours
    furthest from every tone, so small features keep their own tone. Returns the palette and how
    many of its tones are the original ones."""
    base = len(pal)
    pal = pal.astype(np.int32)
    uniq = np.unique(pix, axis=0).astype(np.int32)
    for _ in range(extra):
        d = np.abs(uniq[:, None, :] - pal[None, :, :]).sum(2).min(1)
        i = int(d.argmax())
        if d[i] < dist:
            break
        pal = np.vstack([pal, uniq[i]])
    return pal.astype(np.uint8), base


def despeckle(lab, lum, base, trans, limit, keep=SPECK_KEEP, passes=2):
    """Merge small low-contrast islands into the tone around them, at vanilla resolution. Vanilla's
    per-pixel noise is what becomes a web of worm-like ink. Protected tones and islands that stand
    out strongly are features, so they stay."""
    lab = lab.copy()
    cross = ndimage.generate_binary_structure(2, 1)
    for _ in range(passes):
        changed = False
        for v in np.unique(lab):
            if v == trans or v >= base:
                continue
            comps, n = ndimage.label(lab == v, cross)
            if not n:
                continue
            sizes = ndimage.sum_labels(np.ones_like(comps), comps, range(1, n + 1))
            for c in np.nonzero(sizes <= limit)[0] + 1:
                m = comps == c
                around = lab[ndimage.binary_dilation(m, cross) & ~m]
                around = around[around != trans]
                if not len(around):
                    continue
                best = np.bincount(around).argmax()
                if abs(lum[v] - lum[best]) < keep:
                    lab[m] = best
                    changed = True
        if not changed:
            break
    return lab


def small_features(lab, lum, trans, limit, contrast=FEATURE_CONTRAST):
    """Small islands that stand out from what is around them, at vanilla resolution: eyes, mouths,
    noses. Blurring eats anything a pixel or two wide, so these keep their exact shape."""
    out = np.zeros(lab.shape, bool)
    cross = ndimage.generate_binary_structure(2, 1)
    for v in np.unique(lab):
        if v == trans:
            continue
        comps, n = ndimage.label(lab == v, cross)
        sizes = ndimage.sum_labels(np.ones_like(comps), comps, range(1, n + 1))
        for c in np.nonzero(sizes <= limit)[0] + 1:
            m = comps == c
            around = lab[ndimage.binary_dilation(m, cross) & ~m]
            around = around[around != trans]
            if len(around) and abs(lum[v] - lum[np.bincount(around).argmax()]) >= contrast:
                out |= m
    return out


def noise(h, w, seed, waves=5, hi_freq=6):
    """Low-frequency noise in 0-1, built from whole-tile sinusoids so it is periodic in
    both axes: a tiling texture keeps tiling, and an animated frame never boils."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    acc = np.zeros((h, w), np.float64)
    for _ in range(waves):
        fx, fy = int(rng.integers(1, hi_freq)), int(rng.integers(1, hi_freq))
        acc += rng.uniform(.4, 1.0) * np.sin(math.tau * (fx * xx / w + fy * yy / h) + rng.uniform(0, math.tau))
    acc -= acc.min()
    return (acc / max(acc.max(), 1e-9)).astype(np.float32)


def _pad(a, pad, wrap):
    mode = "wrap" if wrap else "edge"
    if a.ndim == 2:
        return np.pad(a, pad, mode=mode)
    return np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode=mode)


def _crop(a, pad):
    return a[pad:-pad, pad:-pad] if a.ndim == 2 else a[pad:-pad, pad:-pad, :]


def _nearest_colour(rgb, vis, wrap, pad=3):
    """Fill the invisible pixels with the colour of the nearest visible one."""
    if vis.all():
        return rgb
    p = _pad(vis, pad, wrap)
    idx = ndimage.distance_transform_edt(~p, return_distances=False, return_indices=True)
    h, w = vis.shape
    if wrap:
        idx = [(c[pad:-pad, pad:-pad] - pad) % n for c, n in zip(idx, (h, w))]
    else:
        idx = [np.clip(c[pad:-pad, pad:-pad] - pad, 0, n - 1) for c, n in zip(idx, (h, w))]
    return rgb[tuple(idx)]


def _upscale(mask, W, H):
    """One-hot mask to the working size with bicubic, undershoot and all, so the argmax of
    the blurred masks lands on rounded region borders."""
    return np.asarray(Image.fromarray(mask.astype(np.float32), "F").resize((W, H), Image.BICUBIC))


def ink_filter(frames, scale, seed, wrap, tinted=False, w0=W0, k=K, luma_edge=LUMA_EDGE, blur=BLUR, features=0, hatching=True):
    """frames: vanilla frames at vanilla resolution, list of (h, w, 4) uint8.
    Returns frames at vanilla size times scale, same length and order.

    `wrap` says the texture tiles (callers: the top frame is fully opaque), and then every
    blur, distance transform and noise field wraps too.
    """
    frames = [np.asarray(f, np.uint8) for f in frames]
    h0, w0px = frames[0].shape[:2]
    opaque = np.concatenate([f[..., :3][f[..., 3] > 0] for f in frames]) if any((f[..., 3] > 0).any() for f in frames) else np.zeros((0, 3), np.uint8)
    if not len(opaque):  # nothing to draw on: keep it empty, at the right size
        return [np.zeros((h0 * scale, w0px * scale, 4), np.uint8) for _ in frames]

    alpha_all = np.concatenate([f[..., 3].ravel() for f in frames])
    if alpha_all.min() == 255:
        kind = "opaque"
    elif set(np.unique(alpha_all)) <= {0, 255}:
        kind = "binary"
    else:
        kind = "semi"

    gm = grey_mode(opaque, tinted)
    pal, n_base = protect_rare(opaque, palette(opaque, k))  # median-cut tones, plus rare features
    tones = np.array([tone(c, gm) for c in pal], np.uint8)  # what actually gets painted
    n_tone = len(tones)
    ink_col = np.array([GREY_INK] * 3, np.uint8) if gm else np.array(INK, np.uint8)

    # the transparent pixels are a label of their own only when alpha is binary
    trans = n_tone if kind == "binary" else -1
    lum = np.append(tones.astype(np.float32) @ LUMA, -1e6) if kind == "binary" else (tones.astype(np.float32) @ LUMA)

    W, H = w0px * scale * 2, h0 * scale * 2
    ow, oh = w0px * scale, h0 * scale
    sigma = blur * scale * 2
    w_base = w0 * scale * 2
    period = HATCH_P * scale * 2
    # snap the hatch period to the frame so the strokes wrap
    period = max(2.0, W / max(1, round(W / period)))
    n_ink = noise(H, W, seed)
    n_hatch = noise(H, W, seed + 7777)
    yy, xx = np.mgrid[0:H, 0:W]
    stripes = ((xx + yy) % period) < HATCH_FRAC * period

    out = []
    for f in frames:
        a0 = f[..., 3]
        rgb0 = f[..., :3].copy()
        if kind == "semi":  # the RGB under alpha 0 is junk; borrow the nearest real colour
            vis0 = a0 > 0
            if vis0.any() and not vis0.all():
                idx = ndimage.distance_transform_edt(~vis0, return_distances=False, return_indices=True)
                rgb0[~vis0] = rgb0[tuple(idx)][~vis0]
        lab0 = np.abs(rgb0.astype(np.int32)[:, :, None, :] - pal[None, None, :, :]).sum(3).argmin(2)
        if kind == "binary":
            lab0[a0 == 0] = trans
        speck = max(1, min(4, round(SPECK * (a0 > 0).sum())))
        lab0 = despeckle(lab0, lum, n_base, trans, speck)

        masks = np.empty((len(lum), H, W), np.float32)
        for i in range(len(lum)):
            m = _upscale((lab0 == i).astype(np.float32), W, H)
            masks[i] = ndimage.gaussian_filter(m, sigma, mode="wrap" if wrap else "nearest")
        lab = masks.argmax(0)
        crisp = None
        if features:  # eyes and mouths: exact vanilla shape, drawn over the rounded regions, never inked over
            f0 = small_features(lab0, lum, trans, features)
            crisp = np.kron(f0, np.ones((H // h0, W // w0px), bool))
            lab = np.where(crisp, np.kron(lab0, np.ones((H // h0, W // w0px), lab0.dtype)), lab)

        col = np.vstack([tones, tones[-1:]]) if kind == "binary" else tones
        rgb = col[lab]
        if kind == "binary":
            vis = lab != trans
        elif kind == "semi":  # translucent vanilla art keeps its own alpha, nearest-neighbour
            vis = np.asarray(Image.fromarray(np.where(a0 > 0, 255, 0).astype(np.uint8), "L").resize((W, H), Image.NEAREST)) > 0
        else:
            vis = np.ones((H, W), bool)

        # ink: between two tones far enough apart in luma, and along the silhouette
        def boundaries(thr):
            e = np.zeros((H, W), bool)
            for axis in (0, 1):
                sl_a = [slice(None)] * 2
                sl_b = [slice(None)] * 2
                sl_a[axis] = slice(1, None)
                sl_b[axis] = slice(None, -1)
                la, lb = lab[tuple(sl_a)], lab[tuple(sl_b)]
                mark = (la != lb) & (np.abs(lum[la] - lum[lb]) > thr)
                e[tuple(sl_a)] |= mark
                e[tuple(sl_b)] |= mark
            if not vis.all():  # the outline of the sprite is always inked
                for axis in (0, 1):
                    sl_a = [slice(None)] * 2
                    sl_b = [slice(None)] * 2
                    sl_a[axis] = slice(1, None)
                    sl_b[axis] = slice(None, -1)
                    mark = vis[tuple(sl_a)] != vis[tuple(sl_b)]
                    e[tuple(sl_a)] |= mark
                    e[tuple(sl_b)] |= mark
            return e

        pad = int(math.ceil(w_base * 2.2)) + 2
        for thr in (luma_edge, luma_edge // 2, luma_edge // 4):  # a smooth ramp has little luma contrast:
            edge = boundaries(thr)  # step down, but never to inking every border, which is a web
            e = _pad(edge, pad, wrap)
            dist = _crop(ndimage.distance_transform_edt(~e), pad)
            ink = vis & (dist < w_base * (.55 + .9 * n_ink))
            if ink.sum() >= MIN_INK * vis.sum():
                break
        if crisp is not None:
            ink = ink & ~crisp

        # hatching: the manga shadow, in the darkest tone only
        darkest = int(np.argmin(lum[:n_tone]))
        dark = lab == darkest
        if hatching and vis.any() and dark.sum() > HATCH_MIN * vis.sum():
            rgb = rgb.copy()
            rgb[ink] = ink_col
            rgb[vis & dark & stripes & (n_hatch > HATCH_NOISE) & ~ink] = ink_col
        else:
            rgb = rgb.copy()
            rgb[ink] = ink_col

        # bleed: colour under the transparent pixels, so mipmaps do not fringe
        if kind == "binary":
            rgb = _nearest_colour(rgb, vis, wrap)
            a = np.where(vis, 255, 0).astype(np.uint8)
            a = np.asarray(Image.fromarray(a, "L").resize((ow, oh), Image.BOX))
            a = np.where(a >= 128, 255, 0).astype(np.uint8)
        elif kind == "semi":
            rgb = _nearest_colour(rgb, vis, wrap)
            a = np.asarray(Image.fromarray(a0, "L").resize((ow, oh), Image.NEAREST))
        else:
            a = np.full((oh, ow), 255, np.uint8)

        rgb = np.asarray(Image.fromarray(rgb, "RGB").resize((ow, oh), Image.BOX))
        out.append(np.concatenate([rgb, a[..., None]], 2))
    return out
