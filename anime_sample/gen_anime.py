"""
gen_anime.py -- sample of an anime (TV cel-shaded) block style for Minecraft 26.3.

Style rules used by every texture:
  * flat colour: 3-4 tones per material, no noise and no gradients
  * coloured ink lines (a dark version of the material, never black)
  * hard-edged highlight on the upper left, hard-edged shadow on the lower right
  * tinted textures (grass, oak leaves, water) stay greyscale so the game can tint them;
    the saturated greens come from the recoloured colormaps

Writes the pack to anime_sample/pack and zips it. Run: python3 gen_anime.py
Reads the client jar only for the colormaps and vanilla's .png.mcmeta files.
"""

import colorsys
import json
import math
import random
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 128
SS = 4
C = SIZE * SS
HERE = Path(__file__).resolve().parent
PACK = HERE / "pack"
BLOCK = PACK / "assets/minecraft/textures/block"
COLORMAP = PACK / "assets/minecraft/textures/colormap"
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
FORMAT = 104  # resource_major in 26.4's version.json (26.3 was 97)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def grey(v):
    return (v, v, v)


def canvas(col, alpha=255):
    return Image.new("RGBA", (C, C), tuple(col) + (alpha,))


def offsets(wrap_x=True, wrap_y=True):
    for dx in ((-C, 0, C) if wrap_x else (0,)):
        for dy in ((-C, 0, C) if wrap_y else (0,)):
            yield dx, dy


def poly(d, pts, fill, wrap_x=True, wrap_y=True):
    for dx, dy in offsets(wrap_x, wrap_y):
        d.polygon([(x + dx, y + dy) for x, y in pts], fill=fill)


def stroke(d, pts, fill, width, wrap_x=True, wrap_y=True):
    for dx, dy in offsets(wrap_x, wrap_y):
        q = [(x + dx, y + dy) for x, y in pts]
        d.line(q, fill=fill, width=width, joint="curve")
        r = width / 2
        for x, y in (q[0], q[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def smooth(pts, passes=3):
    """Chaikin corner cutting on a closed polygon."""
    for _ in range(passes):
        out = []
        for i, (x, y) in enumerate(pts):
            nx, ny = pts[(i + 1) % len(pts)]
            out += [(.75 * x + .25 * nx, .75 * y + .25 * ny), (.25 * x + .75 * nx, .25 * y + .75 * ny)]
        pts = out
    return pts


def blob(rng, x, y, r, rough=.25, n=8, elong=1.0, rot=None):
    rot = rng.uniform(0, math.tau) if rot is None else rot
    ca, sa = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        rad = r * (1 + rng.uniform(-rough, rough))
        px, py = math.cos(a) * rad * elong, math.sin(a) * rad
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    return smooth(pts)


def paint(arr, mask, col):
    arr[mask] = col


def round_mask(mask, r):
    """Blur and threshold a boolean mask, which rounds its corners. Wraps at the edges."""
    pad = int(r * 4)
    tiled = np.pad(mask.astype(np.uint8) * 255, pad, mode="wrap")
    im = Image.fromarray(tiled, "L").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im)[pad:-pad, pad:-pad] > 127


def lit(mask, o):
    """Region of `mask` within o px of its upper-left edge."""
    return mask & ~np.roll(mask, (o, o), (0, 1))


def shaded(mask, o):
    """Region of `mask` within o px of its lower-right edge."""
    return mask & ~np.roll(mask, (-o, -o), (0, 1))


def voronoi(seeds):
    """Wrapped Voronoi: nearest label, second-nearest label, distance to the cell edge."""
    yy, xx = np.mgrid[0:C, 0:C].astype(np.float32)
    dist = np.empty((len(seeds), C, C), dtype=np.float32)
    for i, (sx, sy) in enumerate(seeds):
        dx = np.abs(xx - sx)
        dy = np.abs(yy - sy)
        dist[i] = np.hypot(np.minimum(dx, C - dx), np.minimum(dy, C - dy))
    order = np.argsort(dist, axis=0)[:2]
    near = np.take_along_axis(dist, order, 0)
    return order[0], order[1], near[1] - near[0]


def jittered(rng, n, jit=.32):
    cell = C / n
    return [((i + .5 + rng.uniform(-jit, jit)) * cell, (j + .5 + rng.uniform(-jit, jit)) * cell)
            for j in range(n) for i in range(n)]


def finish(im, cutout=False):
    """Supersampled canvas down to SIZE. Cutouts get binary alpha, as the block renderer expects."""
    out = im.reduce(SS)
    if cutout:
        a = np.array(out)
        a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
        out = Image.fromarray(a, "RGBA")
    return out


def to_image(arr):
    alpha = np.full(arr.shape[:2] + (1,), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([arr, alpha], 2), "RGBA")


# ---------------------------------------------------------------- ground
def dirt_canvas(seed=11):
    rng = random.Random(seed)
    im = canvas(rgb("a56f43"))
    d = ImageDraw.Draw(im)
    for _ in range(9):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.07, .14), elong=1.5), rgb("8f5d37"))
    for _ in range(7):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.04, .08), elong=1.4), rgb("ba8452"))
    for _ in range(6):  # pebbles with an ink outline and a lit cap
        x, y, r = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.022, .04)
        pts = blob(rng, x, y, r, rough=.15, elong=1.25)
        poly(d, blob(random.Random(seed), x, y, r * 1.28, rough=.1, elong=1.25), rgb("6a4126"))
        poly(d, pts, rgb("c9a27a"))
        poly(d, blob(rng, x - r * .22, y - r * .28, r * .45, rough=.1), rgb("e4c7a2"))
    return im


def dirt():
    return finish(dirt_canvas())


def sand():
    rng = random.Random(23)
    im = canvas(rgb("f2dfa8"))
    d = ImageDraw.Draw(im)
    for i in range(5):  # wind ripples
        y0 = (i + .5) * C / 5 + rng.uniform(-C * .03, C * .03)
        ph, amp = rng.uniform(0, math.tau), C * .022
        wave = [(C * t / 60, y0 + amp * math.sin(math.tau * 2 * t / 60 + ph)) for t in range(61)]
        stroke(d, [(x, y + C * .013) for x, y in wave], rgb("dcc184"), int(C * .018))
        stroke(d, wave, rgb("fbf0cb"), int(C * .012))
    for _ in range(26):
        x, y, r = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.005, .01)
        poly(d, [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], rgb(rng.choice(["c9a768", "e3cb8f"])))
    return finish(im)


def grass_top():
    """Greyscale: the game multiplies this by the biome colour."""
    rng = random.Random(31)
    im = canvas(grey(214))
    d = ImageDraw.Draw(im)
    for _ in range(7):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.09, .17), rough=.34, n=9, elong=1.3),
             grey(198))
    for _ in range(6):
        poly(d, blob(rng, rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.06, .12), rough=.34, n=9, elong=1.3),
             grey(228))
    for _ in range(40):  # small painted tufts, three pointed blades each
        x, y, h = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.035, .06)
        dark = rng.random() < .55
        col = grey(160) if dark else grey(250)
        for lean, k in ((-.55, .75), (0, 1), (.55, .75)):
            w = h * .17
            poly(d, [(x - w + lean * h * .35, y), (x + lean * h, y - h * k), (x + w + lean * h * .35, y)], col)
    return finish(im)


def fringe_edge():
    """Lower edge of the grass fringe: wide tufts with a pointed tip, shared by the overlay and its cast shadow."""
    rng = random.Random(37)
    n = 7
    pts = []
    for i in range(n):
        w = C / n
        x = C * i / n
        tip = rng.uniform(.3, .4) if i % 2 else rng.uniform(.22, .29)
        pts += [(x, C * rng.uniform(.14, .17)), (x + w * .22, C * (tip - .07)), (x + w * .5, C * tip), (x + w * .78, C * (tip - .08))]
    return pts + [(C, pts[0][1])]


def fringe_band(shift):
    return [(0, 0)] + [(x, y + shift) for x, y in fringe_edge()] + [(C, 0)]


def grass_overlay():
    """Tuft fringe for the side face. Greyscale, tinted by the game, tiles in x only."""
    im = Image.new("RGBA", (C, C), grey(214) + (0,))
    d = ImageDraw.Draw(im)
    poly(d, fringe_band(0), grey(132), wrap_y=False)  # ink rim
    poly(d, fringe_band(-C * .014), grey(192), wrap_y=False)  # shadow tone
    poly(d, fringe_band(-C * .06), grey(226), wrap_y=False)  # main tone
    poly(d, [(0, 0), (C, 0), (C, C * .05), (0, C * .05)], grey(250), wrap_y=False)  # sunlit lip
    return finish(im, cutout=True)


def grass_side():
    """Dirt, plus the shadow the fringe casts on it. The overlay is drawn on top of this."""
    im = dirt_canvas(seed=13)
    poly(ImageDraw.Draw(im), fringe_band(C * .045), rgb("714729"), wrap_y=False)
    return finish(im)


# ---------------------------------------------------------------- stone family
def stone_array(seed=41):
    rng = random.Random(seed)
    tones = [rgb("a2acbd"), rgb("95a0b3"), rgb("aeb7c6"), rgb("8b96aa")]
    l1, l2, edge = voronoi(jittered(rng, 3, .36))
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = tones[0]
    for i in range(9):
        paint(arr, l1 == i, tones[(i * 7 + seed) % 4])
    lo, hi = np.minimum(l1, l2), np.maximum(l1, l2)
    crack = (edge < C * .0085) & (((lo * 5 + hi * 3 + seed) % 3) == 0)
    crack = round_mask(crack, 1.5)
    o = int(C * .012)
    paint(arr, np.roll(crack, (o, o), (0, 1)) & ~crack, rgb("c6cedb"))  # the lit lip of each crack
    paint(arr, crack, rgb("5b6680"))
    return arr


def stone():
    return finish(to_image(stone_array()))


def gem(d, rng, x, y, r, ink, base, light, dark):
    n = 6
    rot = rng.uniform(0, math.tau)
    pts = [(x + math.cos(rot + math.tau * i / n) * r * (1 + rng.uniform(-.1, .1)),
            y + math.sin(rot + math.tau * i / n) * r * (1 + rng.uniform(-.1, .1))) for i in range(n)]
    cx, cy = x - r * .12, y - r * .12
    d.polygon([(px + (px - x) * .16, py + (py - y) * .16) for px, py in pts], fill=ink)
    d.polygon(pts, fill=base)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y
        facing = (mx * -.62 + my * -.78) / r
        col = light if facing > .35 else dark if facing < -.3 else None
        if col:
            d.polygon([a, b, (cx, cy)], fill=col)


def sparkle(d, x, y, r, col):
    """The four-point anime star."""
    w = r * .13
    d.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w), (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
              fill=col)


def diamond_ore():
    rng = random.Random(53)
    im = to_image(stone_array(seed=47))
    d = ImageDraw.Draw(im)
    ink, base, light, dark = rgb("0f5f80"), rgb("3fd8df"), rgb("b4fff6"), rgb("1a9dbb")
    for cx, cy, r in ((.27, .3, .1), (.42, .2, .07), (.72, .36, .085), (.34, .72, .08), (.73, .76, .105), (.57, .86, .06)):
        gem(d, rng, cx * C, cy * C, r * C, ink, base, light, dark)
    sparkle(d, .23 * C, .24 * C, C * .085, (255, 255, 255, 255))
    sparkle(d, .78 * C, .69 * C, C * .07, (255, 255, 255, 255))
    return finish(im)


def cobblestone():
    rng = random.Random(61)
    l1, _, edge = voronoi(jittered(rng, 4, .28))
    rock = round_mask(edge > C * .014, C * .014)
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = rgb("4c566c")  # ink / mortar gap
    tones = [(rgb("9aa4b6"), rgb("c0c8d5"), rgb("78839a")),
             (rgb("8a95a9"), rgb("b2bbca"), rgb("6c778f")),
             (rgb("a7b0c0"), rgb("cdd4de"), rgb("848fa4"))]
    o = int(C * .02)
    for i in range(16):
        base, hi, lo = tones[(i * 5 + (i // 4)) % 3]
        m = rock & (l1 == i)
        paint(arr, m, base)
        paint(arr, round_mask(shaded(m, o), 2) & m, lo)
        paint(arr, round_mask(lit(m, o), 2) & m, hi)
    return finish(to_image(arr))


def bricks():
    rng = random.Random(71)
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = rgb("e2d3c2")  # mortar
    rows, per = 4, 2
    h = C // rows
    gap = int(C * .017)
    tones = [(rgb("cf6a55"), rgb("ea9179"), rgb("a94c40")),
             (rgb("c25f4e"), rgb("dd8570"), rgb("9c463b")),
             (rgb("d87660"), rgb("f09e86"), rgb("b4564a"))]
    o = int(C * .02)
    for r in range(rows):
        for b in range(per):
            x0 = int((b + (.5 if r % 2 else 0)) * C / per)
            m = np.zeros((C, C), bool)
            m[r * h + gap: (r + 1) * h - gap, gap: C // per - gap] = True
            m = round_mask(np.roll(m, x0, 1), C * .007)
            base, hi, lo = tones[rng.randrange(3)]
            paint(arr, m, base)
            paint(arr, shaded(m, o), lo)
            paint(arr, lit(m, o), hi)
    return finish(to_image(arr))


# ---------------------------------------------------------------- wood
def planks():
    rng = random.Random(83)
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = rgb("6f4b2a")
    rows = 4
    h = C // rows
    gap = int(C * .009)
    tones = [(rgb("cb9c5d"), rgb("e4bf82"), rgb("a97c44")),
             (rgb("c29355"), rgb("dbb577"), rgb("a0733e")),
             (rgb("d3a566"), rgb("ebc78c"), rgb("b0834a"))]
    o = int(C * .016)
    for r in range(rows):
        x0 = rng.randrange(C)
        m = np.zeros((C, C), bool)
        m[r * h + gap:(r + 1) * h - gap, gap:C - gap] = True
        m = np.roll(m, x0, 1)
        base, hi, lo = tones[r % 3]
        paint(arr, m, base)
        paint(arr, shaded(m, o), lo)
        paint(arr, lit(m, o), hi)
    im = to_image(arr)
    d = ImageDraw.Draw(im)
    for r in range(rows):
        for _ in range(3):  # grain: long tapered flicks in the shadow tone
            x = rng.uniform(0, C)
            y = (r + rng.uniform(.3, .78)) * h
            ln = C * rng.uniform(.2, .42)
            t = C * .0065
            poly(d, [(x, y), (x + ln * .5, y - t), (x + ln, y + rng.uniform(-t, t)), (x + ln * .5, y + t)],
                 rgb("9f7240"))
    return finish(im)


def bark(seed, ink, tones, hi, lo, plates=6, lenticels=None):
    rng = random.Random(seed)
    yy = np.arange(C, dtype=np.float32)[:, None]
    xx = np.arange(C, dtype=np.float32)[None, :]
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = ink
    o = int(C * .018)
    gap = C * .012
    edges = [C * (i + rng.uniform(-.14, .14)) / plates for i in range(plates)]
    waves = [(rng.choice((1, 2, 3)), rng.uniform(0, math.tau), C * rng.uniform(.012, .028)) for _ in range(plates)]

    def wob(i, y):
        k, ph, a = waves[i % plates]
        return edges[i % plates] + a * np.sin(math.tau * k * y / C + ph)

    for i in range(plates):
        left = wob(i, yy)
        width = (edges[(i + 1) % plates] - edges[i]) % C
        right = wob(i + 1, yy) + (C if i == plates - 1 else 0)
        rel = (xx - left) % C
        m = (rel > gap) & (rel < (right - left) % C - gap) & (rel < width * 1.6)
        m = round_mask(m, 2)
        paint(arr, m, tones[i % len(tones)])
        paint(arr, shaded(m, o), lo)
        paint(arr, lit(m, o), hi)
    im = to_image(arr)
    if lenticels:
        d = ImageDraw.Draw(im)
        for _ in range(16):
            x, y, ln = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.035, .075)
            t = C * .007
            poly(d, [(x, y), (x + ln / 2, y - t), (x + ln, y), (x + ln / 2, y + t)], lenticels)
    return finish(im)


def oak_log():
    return bark(91, rgb("3f2a1a"), [rgb("7d5a38"), rgb("735132"), rgb("86623e")], rgb("9d7a4e"), rgb("5f4229"))


def cherry_log():
    return bark(93, rgb("24141c"), [rgb("4c2f3b"), rgb("553541"), rgb("452a35")], rgb("7a5361"), rgb("35202a"),
                plates=7, lenticels=rgb("8e6a76"))


def log_top(seed, barkc, barkhi, tones, ring):
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:C, 0:C].astype(np.float32)
    dx, dy = xx - C / 2 + .5, yy - C / 2 + .5
    th = np.arctan2(dy, dx)
    # a superellipse keeps the rings square enough to fill the block face
    r = (np.abs(dx) ** 3.4 + np.abs(dy) ** 3.4) ** (1 / 3.4)
    r = r * (1 + .022 * np.sin(3 * th + rng.uniform(0, 6)) + .012 * np.sin(5 * th + rng.uniform(0, 6)))
    arr = np.zeros((C, C, 3), np.uint8)
    arr[:] = tones[0]
    bands = 5
    outer = C * .43
    step = outer / bands
    for i in range(bands):
        paint(arr, (r > i * step) & (r <= (i + 1) * step), tones[i % len(tones)])
        paint(arr, np.abs(r - (i + 1) * step) < C * .0055, ring)
    paint(arr, r < C * .03, ring)
    edge = np.maximum(np.abs(dx), np.abs(dy))
    out = (r > outer) | (edge > C * .44)
    paint(arr, out, barkc)
    paint(arr, out & (dy < -C * .44), barkhi)
    paint(arr, out & (dx < -C * .44), barkhi)
    return finish(to_image(arr))


def oak_log_top():
    return log_top(95, rgb("5f4229"), rgb("86623e"), [rgb("d9b478"), rgb("e6c58d")], rgb("ab8250"))


def cherry_log_top():
    return log_top(97, rgb("35202a"), rgb("5a3b48"), [rgb("e3a9ad"), rgb("edbcbe")], rgb("b67a84"))


def almond(x, y, ln, wid, rot):
    """A pointed leaf."""
    ca, sa = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(16):
        t = i / 8 if i <= 8 else (16 - i) / 8
        side = 1 if i <= 8 else -1
        u, v = (t - .5) * ln * 2, side * wid * math.sin(math.pi * t)
        pts.append((x + u * ca - v * sa, y + u * sa + v * ca))
    return pts


def leaves(seed, mid, hi, lo, flowers=False, count=13):
    rng = random.Random(seed)
    im = Image.new("RGBA", (C, C), mid + (0,))
    d = ImageDraw.Draw(im)
    spots = [(((i % 4) + .5 + rng.uniform(-.28, .28)) * C / 4, ((i // 4) + .5 + rng.uniform(-.28, .28)) * C / 4)
             for i in range(16)]
    rng.shuffle(spots)
    spots = spots[:count]
    r = C * .135

    def clump(x, y, spread, n, tone, ln):
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            k = spread * math.sqrt(rng.random())
            px, py = x + math.cos(a) * k, y + math.sin(a) * k
            poly(d, almond(px, py, ln * rng.uniform(.85, 1.15), ln * .4, a + rng.uniform(-.55, .55)), tone + (255,))

    # back to front: dark mass, the main tone shifted up-left, then a small lit cluster
    for x, y in spots:
        clump(x, y, r * 1.22, 44, lo, C * .058)
    for x, y in spots:
        clump(x - r * .14, y - r * .18, r * .86, 26, mid, C * .048)
    for x, y in spots:
        clump(x - r * .36, y - r * .42, r * .3, 6, hi, C * .036)
    if flowers:
        for _ in range(10):
            x, y, s = rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(.026, .036)
            a0 = rng.uniform(0, math.tau)
            for k in range(5):
                a = a0 + math.tau * k / 5
                poly(d, blob(rng, x + math.cos(a) * s * .95, y + math.sin(a) * s * .95, s * .68, rough=.08, n=6),
                     rgb("fff1f5") + (255,))
            poly(d, blob(rng, x, y, s * .36, rough=.05, n=6), rgb("e0457f") + (255,))
    return finish(im, cutout=True)


def cherry_leaves():
    return leaves(101, rgb("f7a8c6"), rgb("ffd0e1"), rgb("d9739f"), flowers=True, count=16)


def oak_leaves():
    return leaves(103, grey(205), grey(245), grey(140), count=16)  # tinted by the game


# ---------------------------------------------------------------- plants, glass, water
def outlined(d, pts, fill, ink, width):
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=ink, width=width, joint="curve")


def stem(d, x, top, bottom, col, ink):
    w = C * .017
    outlined(d, [(x - w, bottom), (x - w * .7, top), (x + w * .7, top), (x + w, bottom)], col, ink, int(C * .01))
    for side, y in ((-1, .68), (1, .78)):
        yb = bottom - (bottom - top) * (1 - y) * .9
        leaf = [(x, yb), (x + side * C * .12, yb - C * .10), (x + side * C * .23, yb - C * .19),
                (x + side * C * .10, yb - C * .005)]
        outlined(d, leaf, col, ink, int(C * .01))


def poppy():
    rng = random.Random(107)
    ink = rgb("7e1420") + (255,)
    im = Image.new("RGBA", (C, C), rgb("d9303e") + (0,))
    d = ImageDraw.Draw(im)
    stem(d, C * .5, C * .42, C * .98, rgb("4fbf5d") + (255,), rgb("1e6a3a") + (255,))
    cx, cy, s = C * .5, C * .3, C * .135
    for k in range(5):
        a = math.tau * k / 5 - math.pi / 2
        x, y = cx + math.cos(a) * s * .95, cy + math.sin(a) * s * .95
        pts = blob(rng, x, y, s * .86, rough=.08, n=7)
        outlined(d, pts, rgb("e6364a") + (255,), ink, int(C * .012))
        d.polygon(blob(rng, x - s * .2, y - s * .22, s * .36, rough=.1, n=6), fill=rgb("ff8086") + (255,))
    d.polygon(blob(rng, cx, cy, s * .4, rough=.08, n=7), fill=rgb("35202a") + (255,))
    d.polygon(blob(rng, cx - s * .1, cy - s * .1, s * .14, rough=.05, n=6), fill=rgb("f6c945") + (255,))
    return finish(im, cutout=True)


def dandelion():
    rng = random.Random(109)
    ink = rgb("a7650c") + (255,)
    im = Image.new("RGBA", (C, C), rgb("ffd23f") + (0,))
    d = ImageDraw.Draw(im)
    stem(d, C * .5, C * .5, C * .98, rgb("4fbf5d") + (255,), rgb("1e6a3a") + (255,))
    cx, cy, s = C * .5, C * .4, C * .17
    pts = []
    for k in range(20):  # spiky rosette
        a = math.tau * k / 20
        rr = s * (1.08 if k % 2 else .78)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    outlined(d, pts, rgb("ffcb2e") + (255,), ink, int(C * .012))
    d.polygon(blob(rng, cx - s * .14, cy - s * .16, s * .46, rough=.1, n=7), fill=rgb("fff09a") + (255,))
    return finish(im, cutout=True)


def short_grass():
    rng = random.Random(113)
    im = Image.new("RGBA", (C, C), grey(214) + (0,))
    d = ImageDraw.Draw(im)
    blades = 9
    for layer, tone in ((0, 150), (1, 214), (2, 250)):
        for i in range(blades if layer < 2 else 5):
            x = C * (.12 + .76 * rng.random())
            h = C * rng.uniform(.34, .72) * (1 if layer else 1.1)
            lean = rng.uniform(-.16, .16) * C
            w = C * rng.uniform(.04, .06)
            d.polygon([(x - w, C), (x + lean * .4, C - h * .6), (x + lean, C - h), (x + w, C)], fill=grey(tone) + (255,))
    return finish(im, cutout=True)


def glass():
    im = Image.new("RGBA", (C, C), rgb("dcf3f8") + (0,))
    d = ImageDraw.Draw(im)
    b = int(C * .045)
    d.rectangle([0, 0, C, b], fill=rgb("ecfbfd") + (255,))
    d.rectangle([0, 0, b, C], fill=rgb("ecfbfd") + (255,))
    d.rectangle([0, C - b, C, C], fill=rgb("9fd3e2") + (255,))
    d.rectangle([C - b, 0, C, C], fill=rgb("9fd3e2") + (255,))
    # the classic pair of diagonal glints
    for x0, w in ((.24, .11), (.41, .045)):
        d.polygon([(x0 * C, .62 * C), ((x0 + .36) * C, .18 * C), ((x0 + .36 + w) * C, .18 * C), ((x0 + w) * C, .62 * C)],
                  fill=(255, 255, 255, 255))
    return finish(im, cutout=True)


def water_frames(frames=32):
    """Greyscale, alpha 180 like vanilla, tinted by the game. Scrolls by whole tiles, so it loops."""
    rng = random.Random(127)
    layers = []
    for speed, tone, alpha, count, ln, t in ((1, 255, 235, 8, .27, .022), (-1, 160, 205, 6, .3, .017)):
        marks = []
        for _ in range(count):
            marks.append((rng.uniform(0, C), rng.uniform(0, C), C * rng.uniform(ln * .7, ln), C * rng.uniform(t, t * 1.6),
                          rng.uniform(0, math.tau)))
        layers.append((speed, tone, alpha, marks))
    strip = Image.new("RGBA", (SIZE, SIZE * frames))
    for f in range(frames):
        phase = f / frames
        im = Image.new("RGBA", (C, C), grey(205) + (180,))
        d = ImageDraw.Draw(im)
        for speed, tone, alpha, marks in layers:
            for x, y, w, th, ph in marks:
                # each mark drifts one whole tile a loop and breathes in and out
                px = x + speed * phase * C
                py = y + C * .02 * math.sin(math.tau * phase + ph)
                k = .72 + .28 * math.sin(math.tau * phase * 2 + ph)
                ww, tt = w * k, th * k
                pts = [(px - ww, py), (px - ww * .4, py - tt), (px, py - tt * 1.4), (px + ww * .4, py - tt), (px + ww, py),
                       (px + ww * .3, py + tt * .4), (px - ww * .3, py + tt * .4)]
                poly(d, pts, grey(tone) + (alpha,))
        strip.paste(im.reduce(SS), (0, f * SIZE))
    return strip


# ---------------------------------------------------------------- pack
def colormap(name):
    """Vanilla's colormap with more saturation, which is what makes the tinted greens read as anime."""
    with zipfile.ZipFile(JAR) as z, z.open(f"assets/minecraft/textures/colormap/{name}.png") as f:
        src = np.asarray(Image.open(f).convert("RGBA"), dtype=np.float32) / 255
    hsv = np.asarray(Image.fromarray((src[..., :3] * 255).astype(np.uint8), "RGB").convert("HSV"), dtype=np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.32, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.08, 0, 255)
    out = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB").convert("RGBA")
    out.putalpha(Image.fromarray((src[..., 3] * 255).astype(np.uint8), "L"))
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
        "description": "Anime block sample (21 textures)", "min_format": FORMAT, "max_format": FORMAT}}, indent=2) + "\n")
    with zipfile.ZipFile(JAR) as z:
        names = set(z.namelist())
        for name, fn in TEXTURES.items():
            fn().save(BLOCK / f"{name}.png")
            meta = f"assets/minecraft/textures/block/{name}.png.mcmeta"
            if meta in names:  # vanilla's own animation and mipmap settings, verbatim
                (BLOCK / f"{name}.png.mcmeta").write_bytes(z.read(meta))
    for name in ("grass", "foliage"):
        colormap(name).save(COLORMAP / f"{name}.png")
    Image.open(BLOCK / "cherry_leaves.png").save(PACK / "pack.png")
    out = HERE / "Anime-Sample-128.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PACK.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(PACK))
    print(f"{len(TEXTURES)} textures, {out.stat().st_size // 1024} KB -> {out}")


if __name__ == "__main__":
    main()
