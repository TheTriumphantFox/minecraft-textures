"""
gen_onepiece.py -- sample block textures in the visual style of Eiichiro Oda's colour manga pages.

An unofficial style test. It borrows a way of drawing only: no characters, logos or art from the series.

Style rules used by every texture:
  * heavy near-black brush ink whose lines taper at both ends
  * parallel hatching in the shadows
  * puffy, wobbly, hand-drawn shapes
  * hot, saturated, tropical colour, plus ship-built details (nailed planks, portholes)
  * tinted textures stay greyscale; the ink survives the tint because it multiplies

Shares its low-level helpers with ../anime_sample/gen_anime.py and does not change that sample.
Run: python3 gen_onepiece.py
"""

import json
import math
import random
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "anime_sample"))
from gen_anime import (C, FORMAT, JAR, SIZE, SS, blob, canvas, finish, gem, grey, jittered, lit, offsets, paint, poly,
                       rgb, round_mask, shaded, smooth, stroke, to_image, voronoi)

PACK = HERE / "pack"
BLOCK = PACK / "assets/minecraft/textures/block"
COLORMAP = PACK / "assets/minecraft/textures/colormap"
INK = rgb("15110f")
THICK, MED, THIN = C * .03, C * .02, C * .012


def brush(d, pts, w, col=INK, wrap_x=True, wrap_y=True, min_w=.2):
    """A tapered brush line: thin at both ends, full width in the middle."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        ax, ay = pts[max(i - 1, 0)]
        bx, by = pts[min(i + 1, n - 1)]
        tx, ty = bx - ax, by - ay
        ln = math.hypot(tx, ty) or 1
        t = i / max(n - 1, 1)
        half = w / 2 * (min_w + (1 - min_w) * math.sin(math.pi * t))
        nx, ny = -ty / ln * half, tx / ln * half
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    poly(d, left + right[::-1], col, wrap_x, wrap_y)


def inked(d, pts, fill, w=THICK, ink=INK, wrap_x=True, wrap_y=True):
    """A filled shape with a heavy outline. Half the outline width sits outside the fill."""
    stroke(d, pts + [pts[0]], ink, int(w), wrap_x, wrap_y)
    poly(d, pts, fill, wrap_x, wrap_y)


def circle(x, y, r, n=18):
    return [(x + math.cos(math.tau * i / n) * r, y + math.sin(math.tau * i / n) * r) for i in range(n)]


def hatch(d, x, y, ln, count=4, gap=C * .022, w=THIN, col=INK, wrap_x=True, wrap_y=True):
    """Parallel diagonal strokes: the manga shadow."""
    for i in range(count):
        ox, oy = x + i * gap, y + i * gap * .25
        k = ln * (1 - .16 * i)
        brush(d, [(ox + k * t, oy - k * t) for t in (0, .33, .66, 1)], w, col, wrap_x, wrap_y)


def spiral(cx, cy, r, turns=2.5, n=70, square=False):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        a = t * turns * math.tau
        rr = r * t
        ca, sa = math.cos(a), math.sin(a)
        if square:  # superellipse, so wood rings fill a square face
            k = (abs(ca) ** 3.4 + abs(sa) ** 3.4) ** (-1 / 3.4)
            rr *= k * .88
        pts.append((cx + ca * rr, cy + sa * rr))
    return pts


def hatch_mask(rng, spots, ln, count=4):
    """Hatching as a boolean mask, so it can be clipped to one stone."""
    im = Image.new("L", (C, C), 0)
    d = ImageDraw.Draw(im)
    for x, y in spots:
        hatch(d, x, y, ln, count=count, col=255)
    return np.asarray(im) > 127


# ---------------------------------------------------------------- ground
DIRT = dict(base=rgb("cf7f3d"), lo=rgb("b0642b"), hi=rgb("e49a55"), pebble=rgb("e8cfa8"), pebble_hi=rgb("fff2d9"))


def dirt_canvas(seed=211, pal=None, ink=INK):
    """pal overrides the dirt colours (base / lo / hi / pebble / pebble_hi); the defaults are the sample's."""
    c = dict(DIRT, **(pal or {}))
    rng = random.Random(seed)
    im = canvas(c["base"])
    d = ImageDraw.Draw(im)
    for _ in range(7):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.08, .15), elong=1.5), c["lo"])
    for _ in range(5):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.04, .07), elong=1.4), c["hi"])
    for _ in range(5):  # chunky pebbles
        x, y, r = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.03, .05)
        inked(d, blob(rng, x, y, r, rough=.14, elong=1.25), c["pebble"], MED, ink)
        poly(d, blob(rng, x - r * .25, y - r * .3, r * .38, rough=.1), c["pebble_hi"])
    for _ in range(7):  # curved flecks
        x, y, r = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.025, .05)
        a0 = rng.uniform(0, math.tau)
        brush(d, [(x + math.cos(a0 + t * 1.9) * r, y + math.sin(a0 + t * 1.9) * r) for t in np.linspace(0, 1, 8)], MED, ink)
    for _ in range(3):
        hatch(d, rng.uniform(0, C), rng.uniform(0, C), C * .06, count=3, col=ink)
    return im


def dirt():
    return finish(dirt_canvas())


def sand():
    rng = random.Random(223)
    im = canvas(rgb("ffdf85"))
    d = ImageDraw.Draw(im)
    for _ in range(5):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.07, .12), elong=1.8, rot=0), rgb("fff0b5"))
    for _ in range(4):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.05, .09), elong=2, rot=0), rgb("f2c763"))
    for _ in range(9):  # wind ticks
        x, y, ln = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.05, .1)
        brush(d, [(x + ln * t, y + math.sin(t * 3) * C * .008) for t in np.linspace(0, 1, 7)], THIN, rgb("9c6a22"))
    for cx, cy in ((.26, .3), (.72, .68)):  # little spiral shells
        x, y, r = cx * C, cy * C, C * .05
        inked(d, circle(x, y, r), rgb("ffa98f"), MED)
        brush(d, spiral(x, y, r * .78, turns=2), THIN, min_w=.6)
    return finish(im)


def grass_top():
    """Greyscale, multiplied by the biome colour. The ink stays dark under any tint."""
    rng = random.Random(231)
    im = canvas(grey(236))
    d = ImageDraw.Draw(im)
    for _ in range(5):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.1, .17), rough=.32, n=9, elong=1.3), grey(210))
    for _ in range(5):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.06, .11), rough=.3, n=9, elong=1.3), grey(255))
    ink = grey(32)
    for sx, sy in jittered(rng, 3, .3):  # a three-blade manga tuft
        h = C * rng.uniform(.05, .075)
        for lean, k in ((-.6, .72), (0, 1), (.6, .72)):
            brush(d, [(sx + lean * h * .3, sy), (sx + lean * h * .62, sy - h * k * .55), (sx + lean * h, sy - h * k)], MED, ink, min_w=.55)
    return finish(im)


def fringe_edge():
    """Rounded grass lobes, cusped where they meet. Tiles in x."""
    rng = random.Random(237)
    lobes = 5
    pts = []
    for i in range(lobes):
        depth = C * rng.uniform(.13, .23)
        w = C / lobes
        for t in np.linspace(0, 1, 15):
            pts.append((w * (i + t), C * .13 + depth * math.sqrt(max(0, 1 - (2 * t - 1) ** 2))))
    return pts


def fringe_band(shift):
    return [(0, 0)] + [(x, y + shift) for x, y in fringe_edge()] + [(C, 0)]


def grass_overlay():
    im = Image.new("RGBA", (C, C), grey(230) + (0,))
    d = ImageDraw.Draw(im)
    poly(d, fringe_band(0), grey(30), wrap_y=False)
    poly(d, fringe_band(-THICK), grey(190), wrap_y=False)
    poly(d, fringe_band(-THICK * 2), grey(232), wrap_y=False)
    poly(d, [(0, 0), (C, 0), (C, C * .05), (0, C * .05)], grey(255), wrap_y=False)
    return finish(im, cutout=True)


def grass_side():
    im = dirt_canvas(seed=213)
    poly(ImageDraw.Draw(im), fringe_band(C * .05), rgb("8e4f20"), wrap_y=False)
    return finish(im)


# ---------------------------------------------------------------- stone family
def crack(rng, x, y, a, steps, seg):
    pts = [(x, y)]
    for _ in range(steps):
        a += rng.choice((-1, 1)) * rng.uniform(.25, .6)
        x, y = x + math.cos(a) * seg, y + math.sin(a) * seg
        pts.append((x, y))
    return pts


STONE = dict(base=rgb("c9c2b4"), lo=rgb("aba394"), hi=rgb("e1dbcf"))


def stone_canvas(seed=241, pal=None, ink=INK):
    """pal overrides the rock colours (base / lo / hi); the defaults are the sample's stone."""
    c = dict(STONE, **(pal or {}))
    rng = random.Random(seed)
    im = canvas(c["base"])
    d = ImageDraw.Draw(im)
    for _ in range(5):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.1, .17), rough=.34, n=7, elong=1.3), c["lo"])
    for _ in range(4):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.06, .11), rough=.3, n=7, elong=1.3), c["hi"])
    for _ in range(3):
        x, y = rng.uniform(0, C), rng.uniform(0, C)
        a = rng.uniform(0, math.tau)
        main = crack(rng, x, y, a, 5, C * .065)
        brush(d, main, THICK * 1.15, ink)
        hatch(d, main[-1][0] + C * .02, main[-1][1] + C * .03, C * .055, count=3, col=ink)
    return im


def stone():
    return finish(stone_canvas())


def diamond_ore():
    rng = random.Random(253)
    im = stone_canvas(seed=247)
    d = ImageDraw.Draw(im)
    base, light, dark = rgb("24dcef"), rgb("cbfff9"), rgb("0b92c4")
    for cx, cy, r in ((.27, .3, .13), (.72, .34, .1), (.34, .74, .1), (.73, .75, .135)):
        gem(d, rng, cx * C, cy * C, r * C, INK, base, light, dark)
    for sx, sy, s in ((.21, .22, .1), (.8, .67, .09)):  # star with short action lines
        x, y, r = sx * C, sy * C, s * C
        w = r * .14
        d.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w), (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
                  fill=(255, 255, 255, 255))
    return finish(im)


COBBLE = [(rgb("c9c2b4"), rgb("ebe6da"), rgb("9a9284")), (rgb("b7afa0"), rgb("dbd5c8"), rgb("8c8476")),
          (rgb("d6cfc0"), rgb("f2eee4"), rgb("a79f90"))]


def cobblestone(seed=261, tones=None, ink=INK):
    rng = random.Random(seed)
    seeds = jittered(rng, 3, .25)
    l1, _, edge = voronoi(seeds)
    rock = round_mask(edge > C * .024, C * .014)
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = ink
    tones = tones or COBBLE
    o = int(C * .035)
    for i in range(9):
        base, hi, lo = tones[(i * 2 + i // 3) % 3]
        m = rock & (l1 == i)
        paint(arr, m, base)
        paint(arr, round_mask(shaded(m, o), 3) & m, lo)
        paint(arr, round_mask(lit(m, int(o * .6)), 3) & m, hi)
        sx, sy = seeds[i]
        strokes = hatch_mask(rng, [(sx + C * .02, sy + C * .1)], C * .055, count=3)
        paint(arr, strokes & m, ink)
    return finish(to_image(arr))


BRICK = dict(mortar=rgb("efd9ae"), tones=[(rgb("e4583a"), rgb("f98e6c"), rgb("b73a26")), (rgb("d94c33"), rgb("f07e5e"), rgb("a93322")),
                                           (rgb("ec6a45"), rgb("ffa07c"), rgb("c24429"))])


def bricks(seed=271, tones=None, mortar=None, ink=INK):
    """tones and mortar come from the family palette; the defaults are the sample's red brick."""
    tones = tones or BRICK["tones"]
    mortar = mortar or BRICK["mortar"]
    rng = random.Random(seed)
    im = canvas(mortar)
    d = ImageDraw.Draw(im)
    rows, per = 4, 2
    h, w = C / rows, C / per
    pad = C * .02
    for r in range(rows):
        for b in range(per):
            x0 = (b + (.5 if r % 2 else 0)) * w
            y0 = r * h
            j = lambda: rng.uniform(-C * .011, C * .011)
            pts = [(x0 + pad + j(), y0 + pad + j()), (x0 + w - pad + j(), y0 + pad + j()),
                   (x0 + w - pad + j(), y0 + h - pad + j()), (x0 + pad + j(), y0 + h - pad + j())]
            base, hi, lo = tones[rng.randrange(3)]
            inked(d, pts, lo, THICK, ink)
            cx, cy = x0 + w / 2, y0 + h / 2
            poly(d, [(cx + (x - cx) * .97 - C * .006, cy + (y - cy) * .86 - C * .012) for x, y in pts], base)
            brush(d, [(x0 + pad * 2, y0 + pad * 1.9), (x0 + w * .3, y0 + pad * 1.75), (x0 + w * .55, y0 + pad * 1.9)], MED, hi, min_w=.4)
            hatch(d, x0 + w - pad - C * .085, y0 + h - pad * 1.5, C * .04, count=3, gap=C * .018, col=ink)
    return finish(im)


# ---------------------------------------------------------------- wood
PLANK = [(rgb("e0923f"), rgb("f6b566"), rgb("b96f2a")), (rgb("d78837"), rgb("efab5c"), rgb("ad6626")),
         (rgb("e89c48"), rgb("fcc072"), rgb("c47630"))]


def planks(seed=283, tones=None):
    """tones comes from the family palette, one (base, hi, lo) triple per row."""
    rng = random.Random(seed)
    im = canvas(INK)
    d = ImageDraw.Draw(im)
    rows = 3
    h = C / rows
    gap = C * .012
    tones = tones or PLANK
    for r in range(rows):
        base, hi, lo = tones[r]
        y0, y1 = r * h + gap, (r + 1) * h - gap
        j = rng.uniform(0, C)  # the butt joint
        poly(d, [(0, y0), (C, y0), (C, y1), (0, y1)], base)
        poly(d, [(0, y1 - C * .03), (C, y1 - C * .03), (C, y1), (0, y1)], lo)
        poly(d, [(0, y0), (C, y0), (C, y0 + C * .022), (0, y0 + C * .022)], hi)
        for _ in range(3):  # wavy grain
            x, y = rng.uniform(0, C), rng.uniform(y0 + C * .05, y1 - C * .055)
            ln, amp, ph = C * rng.uniform(.3, .55), C * .008, rng.uniform(0, 6)
            brush(d, [(x + ln * t, y + amp * math.sin(t * 6 + ph)) for t in np.linspace(0, 1, 14)], MED)
        if r != 1:  # a wood knot, ringed like an eye
            kx, ky = (j + C * .55) % C, (y0 + y1) / 2
            inked(d, [(kx + math.cos(a) * C * .058, ky + math.sin(a) * C * .03) for a in np.linspace(0, math.tau, 18)[:-1]], lo, MED)
            poly(d, [(kx + math.cos(a) * C * .018, ky + math.sin(a) * C * .012) for a in np.linspace(0, math.tau, 12)[:-1]], INK)
        poly(d, [(j - gap, y0), (j + gap, y0), (j + gap, y1), (j - gap, y1)], INK)
        for side in (-1, 1):  # nails either side of the joint
            for ny in (.27, .73):
                inked(d, circle(j + side * C * .05, y0 + (y1 - y0) * ny, C * .012, 10), rgb("f3e5c5"), THIN)
    return finish(im)


def bark(seed, base, hi, lo, count, dash=None):
    rng = random.Random(seed)
    im = canvas(base)
    d = ImageDraw.Draw(im)
    ys = np.linspace(0, C, 49)
    for i in range(count):
        x0 = C * (i + rng.uniform(-.13, .13)) / count
        k, ph, amp = rng.choice((1, 2)), rng.uniform(0, math.tau), C * rng.uniform(.012, .026)
        wk, wph = rng.choice((2, 3)), rng.uniform(0, math.tau)
        x = lambda y: x0 + amp * math.sin(math.tau * k * y / C + ph)
        width = lambda y: THICK * (.75 + .5 * math.sin(math.tau * wk * y / C + wph))
        # a flat shadow on the left of each line and a lit edge on its right
        poly(d, [(x(y) - C * .05, y) for y in ys] + [(x(y), y) for y in ys[::-1]], lo)
        poly(d, [(x(y), y) for y in ys] + [(x(y) + C * .022, y) for y in ys[::-1]], hi)
        poly(d, [(x(y) - width(y) / 2, y) for y in ys] + [(x(y) + width(y) / 2, y) for y in ys[::-1]], INK)
    for _ in range(4):
        hatch(d, rng.uniform(0, C), rng.uniform(0, C), C * .05, count=3, gap=C * .017)
    if dash:
        for _ in range(10):
            x, y, ln = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.04, .08)
            brush(d, [(x, y), (x + ln / 2, y - C * .004), (x + ln, y)], MED, dash)
    return finish(im)


def oak_log():
    return bark(291, rgb("9b6532"), rgb("c48a4d"), rgb("774a22"), 5)


def cherry_log():
    return bark(293, rgb("7b3f4c"), rgb("a8626f"), rgb("5a2b37"), 6, dash=rgb("d39aa3"))


def log_top(seed, barkc, inner, band):
    rng = random.Random(seed)
    im = canvas(barkc)
    d = ImageDraw.Draw(im)
    m = C * .1
    wob = lambda: rng.uniform(-C * .012, C * .012)
    pts = smooth([(m + wob(), m + wob()), (C - m + wob(), m + wob()), (C - m + wob(), C - m + wob()), (m + wob(), C - m + wob())], 4)
    inked(d, pts, inner, THICK, wrap_x=False, wrap_y=False)
    cx, cy = C / 2 + rng.uniform(-C * .02, C * .02), C / 2 + rng.uniform(-C * .02, C * .02)
    poly(d, [(cx + (x - C / 2) * .58, cy + (y - C / 2) * .58) for x, y in pts], band, wrap_x=False, wrap_y=False)
    poly(d, [(cx + (x - C / 2) * .3, cy + (y - C / 2) * .3) for x, y in pts], inner, wrap_x=False, wrap_y=False)
    brush(d, spiral(cx, cy, C * .33, turns=3, square=True), MED, wrap_x=False, wrap_y=False, min_w=.55)
    return finish(im)


def oak_log_top():
    return log_top(295, rgb("7c4d23"), rgb("f2c27a"), rgb("e3a95d"))


def cherry_log_top():
    return log_top(297, rgb("5a2b37"), rgb("ffc0bf"), rgb("f2a0a6"))


LEAF_OPEN = .21  # share of a leaf texture you can see through; vanilla's run from .16 to .44
LEAF_HOLES = 7


def hollows(spots, n):
    """The n points furthest from every puff and from each other, measured round the tile's edges."""
    g = (np.arange(64) + .5) * C / 64
    xx, yy = np.meshgrid(g, g)
    gap = lambda x, y: np.hypot((xx - x + C / 2) % C - C / 2, (yy - y + C / 2) % C - C / 2)
    dist = np.min([gap(x, y) for x, y in spots], 0)
    out = []
    for _ in range(n):
        j, i = np.unravel_index(int(dist.argmax()), dist.shape)
        out.append((g[i], g[j]))
        dist = np.minimum(dist, gap(g[i], g[j]))
    return out


def cusped(rng, x, y, r):
    """The shape left between round things: three or four points joined by sides that curve inward."""
    n, rot = rng.choice((3, 4, 4)), rng.uniform(0, math.tau)
    tips = [(x + math.cos(rot + math.tau * i / n) * r * q, y + math.sin(rot + math.tau * i / n) * r * q)
            for i in range(n) for q in (rng.uniform(1.25, 1.75),)]
    pts = []
    for (ax, ay), (bx, by) in zip(tips, tips[1:] + tips[:1]):
        mx, my = x + ((ax + bx) / 2 - x) * .62, y + ((ay + by) / 2 - y) * .62  # the side's control point, pulled in
        pts += [((1 - t) ** 2 * ax + 2 * t * (1 - t) * mx + t * t * bx, (1 - t) ** 2 * ay + 2 * t * (1 - t) * my + t * t * by)
                for t in np.linspace(0, 1, 10)[:-1]]
    return pts


def leaves(seed, mid, hi, lo, flowers=False, ink=INK, open_share=LEAF_OPEN):
    """A puffy cloud of foliage with ragged, ink-ringed gaps where the puffs meet. The gaps widen in small steps until
    they reach open_share, so every tree is equally open whatever its seed."""
    for step in range(24):
        im = _leaves(seed, mid, hi, lo, flowers, ink, C * (.07 + .005 * step))
        if (np.asarray(im)[..., 3] == 0).mean() >= open_share:
            break
    return im


def _leaves(seed, mid, hi, lo, flowers, ink, hole):
    """One canopy, with ink arcs left where one puff overlaps the next and gaps of about `hole` radius."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (C, C), lo + (255,))
    d = ImageDraw.Draw(im)
    spots = jittered(rng, 3, .22)
    rng.shuffle(spots)
    ink = ink + (255,)
    for x, y in spots:
        r = C * rng.uniform(.125, .15)
        bumps = [(x + math.cos(a) * r, y + math.sin(a) * r) for a in np.linspace(0, math.tau, 8)[:-1]]
        rb = r * .62
        for bx, by in bumps:
            poly(d, circle(bx, by, rb + THICK * .42), ink)
        poly(d, circle(x, y, r + rb * .3), ink)
        for bx, by in bumps:
            poly(d, circle(bx, by, rb), mid + (255,))
        poly(d, circle(x, y, r + rb * .25), mid + (255,))
        poly(d, blob(rng, x - r * .55, y - r * .62, r * .5, rough=.16, n=6), hi + (255,))
        a0 = rng.uniform(.2, 1.2)
        brush(d, [(x + math.cos(a0 + t * 1.5) * r * .72, y + math.sin(a0 + t * 1.5) * r * .72) for t in np.linspace(0, 1, 9)],
              THIN, ink)
    gaps = [cusped(rng, x, y, hole * rng.uniform(.8, 1.2)) for x, y in hollows(spots, LEAF_HOLES)]
    for pts in gaps:
        stroke(d, pts + [pts[0]], ink, int(THICK))
    for pts in gaps:  # the colour under a gap is what "fast" leaves show
        for dx, dy in offsets():
            d.polygon([(px + dx, py + dy) for px, py in pts], fill=lo + (0,))
    if flowers:
        for x, y in rng.sample(spots, 6):  # on the puffs, so none hangs in a gap
            x, y, s = x + C * rng.uniform(-.05, .05), y + C * rng.uniform(-.05, .05), C * rng.uniform(.03, .038)
            a0 = rng.uniform(0, math.tau)
            for k in range(5):
                a = a0 + math.tau * k / 5
                inked(d, circle(x + math.cos(a) * s, y + math.sin(a) * s, s * .7, 10), (255, 244, 247, 255), THIN, ink)
            poly(d, circle(x, y, s * .4, 10), rgb("f02d6e") + (255,))
    return finish(im, cutout=True)


def cherry_leaves():
    return leaves(301, rgb("ff9ac6"), rgb("ffd3e5"), rgb("e0659c"), flowers=True)


def oak_leaves():
    return leaves(303, grey(226), grey(255), grey(175))  # tinted by the game


# ---------------------------------------------------------------- plants, glass, water
def stem(d, x, top, bottom, col):
    ink = INK + (255,)
    w = C * .024
    inked(d, [(x - w, bottom), (x - w * .8, top), (x + w * .8, top), (x + w, bottom)], col, MED, ink, False, False)
    for side, yb in ((-1, bottom - C * .08), (1, bottom - C * .17)):
        pts = [(x, yb), (x + side * C * .13, yb - C * .14), (x + side * C * .3, yb - C * .19),
               (x + side * C * .25, yb - C * .05), (x + side * C * .11, yb + C * .012)]
        inked(d, smooth(pts, 2), col, MED, ink, False, False)


def poppy():
    rng = random.Random(307)
    ink = INK + (255,)
    im = Image.new("RGBA", (C, C), rgb("ee2b35") + (0,))
    d = ImageDraw.Draw(im)
    stem(d, C * .5, C * .46, C * .98, rgb("3fcf5a") + (255,))
    cx, cy, s = C * .5, C * .3, C * .165
    for k in range(5):
        a = math.tau * k / 5 - math.pi / 2
        x, y = cx + math.cos(a) * s * .9, cy + math.sin(a) * s * .9
        inked(d, blob(rng, x, y, s * .8, rough=.08, n=7), rgb("ee2b35") + (255,), MED, ink, False, False)
        d.polygon(blob(rng, x - s * .22, y - s * .24, s * .3, rough=.1, n=6), fill=rgb("ff8c86") + (255,))
    inked(d, circle(cx, cy, s * .34), rgb("ffd21f") + (255,), MED, ink, False, False)
    return finish(im, cutout=True)


def dandelion():
    im = Image.new("RGBA", (C, C), rgb("ffd21f") + (0,))
    d = ImageDraw.Draw(im)
    ink = INK + (255,)
    stem(d, C * .5, C * .52, C * .98, rgb("3fcf5a") + (255,))
    cx, cy, s = C * .5, C * .36, C * .21
    pts = [(cx + math.cos(math.tau * k / 16) * s * (1.05 if k % 2 else .76),
            cy + math.sin(math.tau * k / 16) * s * (1.05 if k % 2 else .76)) for k in range(16)]
    inked(d, pts, rgb("ffd21f") + (255,), MED, ink, False, False)
    d.polygon(circle(cx - s * .16, cy - s * .18, s * .36), fill=rgb("fff39a") + (255,))
    brush(d, spiral(cx, cy, s * .55, turns=2.2), MED, ink, False, False, min_w=.6)
    return finish(im, cutout=True)


def short_grass():
    rng = random.Random(313)
    im = Image.new("RGBA", (C, C), grey(230) + (0,))
    d = ImageDraw.Draw(im)
    ink = grey(28) + (255,)
    for tone in (190, 232, 255):
        for _ in range(3):
            x = C * rng.uniform(.14, .86)
            h = C * rng.uniform(.42, .78)
            lean = rng.uniform(-.2, .2) * C
            w = C * rng.uniform(.05, .07)
            pts = [(x - w, C), (x - w * .4 + lean * .4, C - h * .6), (x + lean, C - h), (x + w * .6 + lean * .4, C - h * .55), (x + w, C)]
            inked(d, pts, grey(tone) + (255,), MED, ink, False, False)
    return finish(im, cutout=True)


def glass():
    """A ship's porthole. Glass renders as a cutout, so the pane is simply transparent."""
    im = Image.new("RGBA", (C, C), rgb("7c4d23") + (255,))
    d = ImageDraw.Draw(im)
    cx = cy = C / 2
    r = C * .44
    inked(d, circle(cx, cy, r, 40), rgb("e7b444") + (255,), THICK, INK + (255,), False, False)
    d.polygon(circle(cx - C * .012, cy - C * .012, r * .94, 40), fill=rgb("f9d978") + (255,))
    d.polygon(circle(cx + C * .012, cy + C * .012, r * .82, 40), fill=rgb("b47f22") + (255,))
    for k in range(8):
        a = math.tau * k / 8 + math.pi / 8
        inked(d, circle(cx + math.cos(a) * r * .86, cy + math.sin(a) * r * .86, C * .017, 10), rgb("fff3c4") + (255,),
              THIN, INK + (255,), False, False)
    d.polygon(circle(cx, cy, r * .72 + THICK / 2, 40), fill=INK + (255,))
    d.polygon(circle(cx, cy, r * .72, 40), fill=rgb("dcf3f8") + (0,))
    for x0, y0, w in ((.34, .56, .07), (.46, .56, .03)):  # glints across the pane
        d.polygon([(x0 * C, y0 * C), ((x0 + .17) * C, (y0 - .22) * C), ((x0 + .17 + w) * C, (y0 - .22) * C), ((x0 + w) * C, y0 * C)],
                  fill=(255, 255, 255, 255))
    return finish(im, cutout=True)


def water_frames(frames=32):
    """Greyscale with curling crests, tinted by the game. Marks scroll by whole tiles, so it loops."""
    rng = random.Random(327)
    layers = []
    for speed, count in ((1, 3), (-1, 3)):
        layers.append((speed, [(rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.11, .15), rng.uniform(0, math.tau)) for _ in range(count)]))
    strip = Image.new("RGBA", (SIZE, SIZE * frames))
    for f in range(frames):
        phase = f / frames
        im = Image.new("RGBA", (C, C), grey(214) + (190,))
        d = ImageDraw.Draw(im)
        for speed, marks in layers:
            for x, y, r, ph in marks:
                px = x + speed * phase * C
                py = y + C * .018 * math.sin(math.tau * phase + ph)
                crest = [(px + math.cos(a) * r, py + math.sin(a) * r * .72) for a in np.linspace(math.pi, 0, 13)]
                curl = [(px + r * .45 + math.cos(a) * r * .55 * (1 - t * .75), py + math.sin(a) * r * .5 * (1 - t * .75))
                        for t, a in zip(np.linspace(0, 1, 13), np.linspace(0, math.tau * .85, 13))]
                poly(d, crest + [(px + r, py + r * .34), (px - r, py + r * .34)], grey(255) + (230,))
                brush(d, crest + curl[1:], THICK, grey(60) + (240,), min_w=.3)
                brush(d, [(px - r * 1.5 + r * 3 * t, py + r * .62 + math.sin(t * 6 + ph) * C * .006) for t in np.linspace(0, 1, 10)],
                      MED, grey(110) + (230,))
        strip.paste(im.reduce(SS), (0, f * SIZE))
    return strip


# ---------------------------------------------------------------- pack
def colormap(name):
    """Vanilla's colormap, pushed hotter and a little toward true green, for a tropical look."""
    with zipfile.ZipFile(JAR) as z, z.open(f"assets/minecraft/textures/colormap/{name}.png") as f:
        src = Image.open(f).convert("RGBA")
    hsv = np.array(src.convert("RGB").convert("HSV"), dtype=np.float32)
    hsv[..., 0] = (hsv[..., 0] + 7) % 256
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.28, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.14, 0, 255)
    out = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB").convert("RGBA")
    out.putalpha(src.getchannel("A"))
    return out


TEXTURES = {
    "dirt": dirt, "sand": sand, "grass_block_top": grass_top, "grass_block_side": grass_side,
    "grass_block_side_overlay": grass_overlay, "stone": stone, "diamond_ore": diamond_ore, "cobblestone": cobblestone,
    "bricks": bricks, "oak_planks": planks, "oak_log": oak_log, "oak_log_top": oak_log_top, "cherry_log": cherry_log,
    "cherry_log_top": cherry_log_top, "cherry_leaves": cherry_leaves, "oak_leaves": oak_leaves, "poppy": poppy,
    "dandelion": dandelion, "short_grass": short_grass, "glass": glass, "water_still": water_frames,
}


def main():
    BLOCK.mkdir(parents=True, exist_ok=True)
    COLORMAP.mkdir(parents=True, exist_ok=True)
    (PACK / "pack.mcmeta").write_text(json.dumps({"pack": {
        "description": "One Piece style block test (unofficial, 21 textures)", "min_format": FORMAT, "max_format": FORMAT}}, indent=2) + "\n")
    with zipfile.ZipFile(JAR) as z:
        names = set(z.namelist())
        for name, fn in TEXTURES.items():
            fn().save(BLOCK / f"{name}.png")
            meta = f"assets/minecraft/textures/block/{name}.png.mcmeta"
            if meta in names:
                (BLOCK / f"{name}.png.mcmeta").write_bytes(z.read(meta))
    for name in ("grass", "foliage"):
        colormap(name).save(COLORMAP / f"{name}.png")
    Image.open(BLOCK / "cherry_leaves.png").save(PACK / "pack.png")
    out = HERE / "OnePiece-Style-Sample-128.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PACK.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(PACK))
    print(f"{len(TEXTURES)} textures, {out.stat().st_size // 1024} KB -> {out}")


if __name__ == "__main__":
    main()
