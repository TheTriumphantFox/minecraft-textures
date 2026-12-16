"""
op_families.py -- the drawn families, recoloured from vanilla.

`routes(name)` says how a block texture is made: `hand` (the 21 pinned sample textures),
`family` (one of the 14 recipes below, drawn by gen_onepiece.py with a palette derived from
the vanilla art) or `filter` (op_filter.ink_filter).

`pal(name)` is the palette rule: the median colour of vanilla's opaque pixels in the top
frame, pushed hotter, plus a highlight and a shade off it. Recipes that use three tone
variants get them by value x.96 / x1 / x1.04. A texture the game tints collapses to grey and
its ink goes grey too, so the tint still works.
"""

import colorsys
import math
import random
import zlib

import numpy as np
from PIL import Image, ImageDraw

import gen_onepiece as gp
from gen_anime import C, SIZE, blob, canvas, finish, gem, grey, jittered, poly, rgb
from op_filter import INK, grey_mode, luma8, tone

HERE = gp.HERE
TINTED = set((HERE / "tools/tinted_blocks.txt").read_text().split())
HAND = {l.split()[1][:-4] for l in (HERE / "tools/hand.md5").read_text().splitlines()}

# (vanilla recipe, old route) -> family recipe. First match wins in gen_op's routing.
FAMILY = {("planks", "match"): "planks", ("bark", "match"): "bark", ("stripped", "match"): "stripped",
          ("endgrain", "match"): "log_top", ("leaves", "leaf"): "leaves", ("rock", "match"): "stone_canvas",
          ("bricks", "match"): "bricks", ("cobble", "match"): "cobblestone", ("ore", "match"): "ore",
          ("concrete", "match"): "concrete", ("wool", "match"): "wool", ("powder", "match"): "powder",
          ("terracotta", "match"): "terracotta", ("sediment", "match"): "dirt_canvas"}
# the stripped logs get 3 lines instead of 5, and a lighter palette
LIGHTEN = 1.12


def mix(a, b, t):
    return tuple(round((1 - t) * x + t * y) for x, y in zip(a, b))


def set_value(c, f):
    """Scale a colour's HSV value by f, leaving hue and saturation alone."""
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, min(1.0, v * f)))


def palette_of(median, greyish):
    """base / hi / lo from one median colour, the same colour push the filter uses."""
    base = tone(tuple(int(round(v)) for v in median), greyish)
    return {"base": base, "hi": mix(base, (255, 255, 255), .35), "lo": tuple(round(x * .74) for x in base),
            "grey": greyish, "ink": (28, 28, 28) if greyish else INK}


def pal(name, arr=None):
    """The family palette for one texture, derived from its own vanilla art."""
    arr = vanilla(name) if arr is None else arr
    vis = arr[..., 3] > 0
    pix = arr[..., :3][vis]
    greyish = grey_mode(pix, name in TINTED)
    top = arr[:arr.shape[1]]  # the top frame of a strip
    tpix = top[..., :3][top[..., 3] > 0]
    med = np.median(tpix if len(tpix) else pix, axis=0)
    return palette_of(med, greyish)


def triad(p):
    """Three (base, hi, lo) triples for recipes that vary the tone block to block."""
    return tuple(tuple(set_value(c, f) for c in (p["base"], p["hi"], p["lo"])) for f in (.96, 1.0, 1.04))


def lighten(p, f=LIGHTEN):
    return {**p, "base": set_value(p["base"], f), "hi": set_value(p["hi"], f), "lo": set_value(p["lo"], f)}


def quiet_seam(im):
    """Slide the tile boundary to the quietest cut in the pattern.

    Every family recipe draws a periodic pattern, but the boundary of the tile is wherever the
    recipe happened to put it: an ink line can end up sawn in half across it. The check measures
    that (edge vs interior contrast), so when it bites, the tile is rolled to the column and row
    where the art is smoothest. Same pattern, different origin.
    """
    a = np.asarray(im, np.float32)[..., :3]
    if a.shape[0] != a.shape[1] or np.asarray(im, np.float32)[..., 3].min() != 255:
        return im
    inner = np.abs(a[:, 1:] - a[:, :-1]).mean() + np.abs(a[1:] - a[:-1]).mean()
    edge = np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0] - a[-1]).mean()
    if edge <= 2.5 * inner + 4:
        return im
    cx = np.abs(a - np.roll(a, 1, 1)).mean(2).mean(0)  # cost of cutting left of each column
    cy = np.abs(a - np.roll(a, 1, 0)).mean(2).mean(1)
    out = np.roll(np.asarray(im), -int(np.argmin(cy)), 0)
    out = np.roll(out, -int(np.argmin(cx)), 1)
    return Image.fromarray(out, im.mode)


# ---------------------------------------------------------------- vanilla art
_jar = None


def vanilla(name, cat="block"):
    """Vanilla's RGBA pixels for one texture (the whole file, frames and all)."""
    global _jar
    if _jar is None:
        _jar = __import__("zipfile").ZipFile(gp.JAR)
    import io
    return np.asarray(Image.open(io.BytesIO(_jar.read(f"assets/minecraft/textures/{cat}/{name}.png"))).convert("RGBA"))


def seed_of(name):
    return zlib.crc32(name.encode())


# ---------------------------------------------------------------- new family recipes
# Ore gem colours (base, light, dark), picked by eye on 2026-12-02 so every ore reads as itself
# and no two look alike. Taking them from vanilla's most saturated pixels went wrong wherever an
# ore has two colours or the rock is the colourful part: copper's orange and teal averaged to
# olive, coal fell back to its lightest (grey) pixels, nether quartz and nether gold took the
# netherrack's red. Deepslate and nether ores use the same gems as the stone ones.
ORE_GEMS = {"coal": ("2f2f36", "77777f", "111114"), "iron": ("e2b493", "fae4d2", "a5775a"),
            "copper": ("e8743a", "ffc49c", "a3421d"), "gold": ("fcd535", "fff6b4", "c48a0c"),
            "redstone": ("e3261f", "ff9c8c", "8c0e0e"), "emerald": ("19c24a", "a6f5bc", "0b7a2c"),
            "lapis": ("1f52c4", "8fb0f2", "0f2c78"), "diamond": ("24dcef", "cbfff9", "0b92c4"),
            "quartz": ("eee7da", "ffffff", "b9ab96")}
ORE_PATINA = ("43b393", "b4f0dc", "1f7a60")  # copper's teal-green patina, on its two small gems


def ore(name, seed, arr=None):
    """The rock's face with gems in it: stone_canvas plus four gems and a star, the gems in the
    ore's colours from ORE_GEMS. Stone ores sit on the pack's own hand-drawn stone, so they match
    the stone around them; deepslate and nether ores keep the face derived from vanilla, which
    already matches their rock."""
    kind = name.removeprefix("deepslate_").removeprefix("nether_").removesuffix("_ore")
    if name.startswith(("deepslate_", "nether_")):
        arr = vanilla(name) if arr is None else arr
        pix = arr[..., :3][arr[..., 3] > 0].astype(np.float32)
        mx, mn = pix.max(1), pix.min(1)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
        stone = np.median(pix[np.argsort(sat)[:int(.6 * len(pix))]], axis=0)
        p = palette_of(stone, grey_mode(pix, name in TINTED))
        im = gp.stone_canvas(seed=seed, pal={"base": p["base"], "lo": p["lo"], "hi": p["hi"]}, ink=p["ink"])
    else:
        im = gp.stone_canvas(seed=seed)
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    for i, (cx, cy, r) in enumerate(((.27, .3, .13), (.72, .34, .1), (.34, .74, .1), (.73, .75, .135))):
        base, light, dark = map(rgb, ORE_PATINA if kind == "copper" and i in (1, 2) else ORE_GEMS[kind])
        gem(d, rng, cx * C, cy * C, r * C, INK, base, light, dark)
    x, y, r = .21 * C, .22 * C, .1 * C  # one white star, as in diamond_ore
    w = r * .14
    d.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w), (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
              fill=(255, 255, 255, 255))
    return finish(im)


def concrete(seed, p):
    """Flat colour with a few darker lumps, one crack and a patch of hatching."""
    rng = random.Random(seed)
    im = canvas(p["base"])
    d = ImageDraw.Draw(im)
    r = C * math.sqrt(.07 / math.pi)  # each lump covers 7% of the tile
    for _ in range(3):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), r, rough=.16, n=9, elong=1.3), p["lo"])
    gp.brush(d, gp.crack(rng, rng.uniform(0, C), rng.uniform(0, C), rng.uniform(0, math.tau), 5, C * .06), gp.THICK, p["ink"])
    gp.hatch(d, rng.uniform(0, C), rng.uniform(0, C), C * .075, count=4, col=p["ink"])
    return finish(im)


def terracotta(seed, p):
    """Flat colour, two wide lit bands with wavy edges, a couple of brush strokes and hatching."""
    rng = random.Random(seed)
    im = canvas(p["base"])
    d = ImageDraw.Draw(im)
    xs = np.linspace(0, C, 49)
    for i in range(2):
        y0 = C * (i + .5 + rng.uniform(-.1, .1)) / 2
        k, ph = rng.choice((1, 2)), rng.uniform(0, math.tau)
        amp, half = C * rng.uniform(.012, .024), C * rng.uniform(.055, .085)
        y = lambda x: y0 + amp * math.sin(math.tau * k * x / C + ph)
        poly(d, [(x, y(x) - half) for x in xs] + [(x, y(x) + half) for x in xs[::-1]], p["hi"])
    for _ in range(2):
        x, yy, ln = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.18, .3)
        gp.brush(d, [(x + ln * t, yy + C * .01 * math.sin(t * 5 + rng.uniform(0, 6))) for t in np.linspace(0, 1, 11)],
                 gp.MED, p["ink"], min_w=.4)
    for _ in range(2):
        gp.hatch(d, rng.uniform(0, C), rng.uniform(0, C), C * .06, count=3, col=p["ink"])
    return finish(im)


def wool(seed, p):
    """The leaves puff geometry, but fully opaque: lo backing, mid=base, no gaps, no flowers."""
    rng = random.Random(seed)
    im = canvas(p["lo"])
    d = ImageDraw.Draw(im)
    ink = p["ink"] + (255,)
    mid = p["base"] + (255,)
    for x, y in jittered(rng, 3, .22):
        r = C * rng.uniform(.125, .15)
        bumps = [(x + math.cos(a) * r, y + math.sin(a) * r) for a in np.linspace(0, math.tau, 8)[:-1]]
        rb = r * .62
        for bx, by in bumps:
            poly(d, gp.circle(bx, by, rb + gp.THICK * .42), ink)
        poly(d, gp.circle(x, y, r + rb * .3), ink)
        for bx, by in bumps:
            poly(d, gp.circle(bx, by, rb), mid)
        poly(d, gp.circle(x, y, r + rb * .25), mid)
        poly(d, blob(rng, x - r * .55, y - r * .62, r * .5, rough=.16, n=6), p["hi"] + (255,))
        a0 = rng.uniform(.2, 1.2)
        gp.brush(d, [(x + math.cos(a0 + t * 1.5) * r * .72, y + math.sin(a0 + t * 1.5) * r * .72) for t in np.linspace(0, 1, 9)],
                 gp.THIN, ink)
    return finish(im)


def powder(seed, p):
    """Flat colour, thirty round specks of the shade and the highlight, three hatch clusters."""
    rng = random.Random(seed)
    im = canvas(p["base"])
    d = ImageDraw.Draw(im)
    for _ in range(30):
        x, y = rng.uniform(0, C), rng.uniform(0, C)
        r = C * rng.uniform(1, 2.5) / SIZE  # 1-2.5 px at 128
        poly(d, gp.circle(x, y, r, 10), p["lo"] if rng.random() < .5 else p["hi"])
    for _ in range(3):
        gp.hatch(d, rng.uniform(0, C), rng.uniform(0, C), C * .08, count=4, col=p["ink"])
    return finish(im)


# ---------------------------------------------------------------- bedrock
# Bedrock went through stone_canvas like deepslate, and with both palettes taken from grey vanilla
# art the two came out as near twins (hm, 2026-12-04). It gets its own recipe: a near-black base
# packed with hard, jagged shards, each ringed in ink, so it reads as unbreakable fractured rock
# next to deepslate's soft mid-grey blobs. Colours picked by eye, pure grey because
# check_pack holds grey vanilla art to grey.
BEDROCK = {"base": rgb("202020"), "slab": rgb("4b4b4b"), "slab_lo": rgb("373737"),
           "chip": rgb("8e8e8e"), "chip_lo": rgb("6c6c6c"), "glint": rgb("cccccc"), "ink": rgb("0a0a0a")}


def shard(rng, x, y, r, n):
    """A jagged rock shard: n corners at uneven radii, not smoothed, so its edges stay sharp."""
    rot = rng.uniform(0, math.tau)
    return [(x + math.cos(rot + math.tau * (i + rng.uniform(-.25, .25)) / n) * r * rng.uniform(.6, 1.15),
             y + math.sin(rot + math.tau * (i + rng.uniform(-.25, .25)) / n) * r * rng.uniform(.6, 1.15))
            for i in range(n)]


def grow(pts, f):
    """The same shard scaled about its centre: drawn first in ink, it becomes the shard's outline."""
    cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def bedrock(seed):
    c = BEDROCK
    rng = random.Random(seed)
    im = canvas(c["base"])
    d = ImageDraw.Draw(im)
    for x, y in jittered(rng, 4, .3):  # big dark slabs, with a shaded lower lip for depth
        pts = shard(rng, x, y, C * rng.uniform(.1, .14), rng.choice((5, 6)))
        poly(d, grow(pts, 1.12), c["ink"])
        poly(d, pts, c["slab_lo"])
        poly(d, grow(pts, .78), c["slab"])
    for x, y in jittered(rng, 3, .4):  # pale chips between them, the high-contrast bit vanilla has
        pts = shard(rng, x + C / 6, y + C / 6, C * rng.uniform(.065, .095), rng.choice((4, 5)))
        poly(d, grow(pts, 1.25), c["ink"])
        poly(d, pts, c["chip_lo"])
        poly(d, [(px - C * .008, py - C * .008) for px, py in grow(pts, .7)], c["chip"])
        poly(d, grow(pts, .25), c["glint"])
    for _ in range(4):  # deep cracks
        x, y, a = rng.uniform(0, C), rng.uniform(0, C), rng.uniform(0, math.tau)
        gp.brush(d, gp.crack(rng, x, y, a, 4, C * .06), gp.THICK * 1.3, c["ink"])
    return finish(im)


# Leaves whose vanilla median lands on the wrong colour: yellow poplar is yellow and brown pixels, which average to
# the orange poplar's orange.
LEAF_BASE = {"yellow_poplar_leaves": "ffc526"}

OWN = {"bedrock": bedrock}  # blocks with a recipe of their own, ahead of the family table


# ---------------------------------------------------------------- dispatch
def render(name, recipe, seed=None):
    """One family texture at 128 px, drawn by gen_onepiece's recipes with this palette."""
    seed = seed_of(name) if seed is None else seed
    if name in OWN:
        return quiet_seam(OWN[name](seed))
    p = pal(name)
    if recipe == "planks":
        return quiet_seam(gp.planks(seed=seed, tones=triad(p)))
    if recipe == "bark":
        return quiet_seam(gp.bark(seed, p["base"], p["hi"], p["lo"], 5))
    if recipe == "stripped":  # the stripped logs: fewer lines, palette lightened by 12%
        q = lighten(p)
        return quiet_seam(gp.bark(seed, q["base"], q["hi"], q["lo"], 3))
    if recipe == "log_top":
        return quiet_seam(gp.log_top(seed, p["lo"], p["base"], mix(p["base"], p["lo"], .5)))
    if recipe == "leaves":
        if name in TINTED:  # the game tints these, so they stay greyscale like oak_leaves
            mid, hi, lo, ink = grey(226), grey(255), grey(175), (28, 28, 28)
        else:
            if name in LEAF_BASE:
                p = {**p, "base": rgb(LEAF_BASE[name]), "hi": mix(rgb(LEAF_BASE[name]), (255, 255, 255), .45), "lo": set_value(rgb(LEAF_BASE[name]), .74)}
            mid, hi, lo, ink = p["base"], p["hi"], p["lo"], p["ink"]
        return quiet_seam(gp.leaves(seed, mid, hi, lo, flowers=(name == "flowering_azalea_leaves"), ink=ink))
    if recipe == "stone_canvas":
        im = gp.stone_canvas(seed=seed, pal={"base": p["base"], "lo": p["lo"], "hi": p["hi"]}, ink=p["ink"])
        return quiet_seam(finish(im))
    if recipe == "bricks":
        cream = grey(round(luma8(rgb("efd9ae")))) if p["grey"] else rgb("efd9ae")
        return quiet_seam(gp.bricks(seed=seed, tones=triad(p), mortar=mix(p["base"], cream, .70), ink=p["ink"]))
    if recipe == "cobblestone":
        return quiet_seam(gp.cobblestone(seed=seed, tones=triad(p), ink=p["ink"]))
    if recipe == "dirt_canvas":
        im = gp.dirt_canvas(seed=seed, pal={"base": p["base"], "lo": p["lo"], "hi": p["hi"], "pebble": p["hi"],
                                            "pebble_hi": mix(p["hi"], (255, 255, 255), .55)}, ink=p["ink"])
        return quiet_seam(finish(im))
    if recipe == "ore":
        return quiet_seam(ore(name, seed))
    if recipe == "concrete":
        return quiet_seam(concrete(seed, p))
    if recipe == "terracotta":
        return quiet_seam(terracotta(seed, p))
    if recipe == "wool":
        return quiet_seam(wool(seed, p))
    if recipe == "powder":
        return quiet_seam(powder(seed, p))
    raise KeyError(f"no family recipe {recipe}")
