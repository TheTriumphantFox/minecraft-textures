"""
gen_blocks_more.py -- the blocks the 2026-12-16 review found wrong, drawn as shapes.

gen_op's recipe table sent every stone-like block to one drawing (pale blobs and ink cracks), so whatever made a block
itself was lost: gold, tiles, frames, stripes, furrows, cracks. Each of those gets its own recipe here, plus the
decorated pot patterns. Colours come from the block's own vanilla art through op_families.pal(), so a redrawn block
keeps the hue it had.

Nothing here reads pack/, so the order of the builds does not matter and a re-render is byte-identical.

Run: python3 gen_blocks_more.py --out DIR      # write somewhere to look at
     python3 gen_blocks_more.py --install      # write hand_mobs/, which gen_op.py routes as hand-drawn
"""

import argparse
import math
import random
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import gen_onepiece as gp
import gen_op
import op_families as fam
import op_filter
from gen_blocks import canvas, hash_of, light, rr
from gen_items import CLEAR, INK, WHITE, Art, curve, dark, disc, path, rgb, ribbon

HERE = Path(__file__).resolve().parent
OFFSETS = [(x, y) for x in (0, -128, 128) for y in (0, -128, 128)]


# ---------------------------------------------------------------- helpers

def colours(name):
    """base, lo, hi and a half-way shade for one block, from its own vanilla art."""
    p = fam.pal(name)
    b, lo, hi = (tuple(p[k]) + (255,) for k in ("base", "lo", "hi"))
    return b, lo, hi, blend(b, lo, .45)


def blend(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a[:3], b[:3])) + (255,)


def slid(s, col, d):
    """Paint what is left of a shape once a copy of its outline slides by d. Shape.cel and Shape.rim slide the clipped
    mask instead, so a shape that runs off the tile picks up a false shadow line along the tile's edge."""
    s.art.im.paste(col, (0, 0), ImageChops.subtract(s.m, s.art.mask([(x + d, y + d) for x, y in s.pts])))
    return s


def shade(s, col, d=4):
    return slid(s, col, -d)


def lit(s, col, d=2.2):
    return slid(s, col, d)


def panel(a, x0, y0, x1, y1, col, r=5, w=3.4, shift=4, hi=None):
    """gen_blocks.panel with the edge-safe shading."""
    s = a.shape(rr(x0, y0, x1, y1, r), col)
    if shift:
        shade(s, dark(col), shift)
    if hi:
        lit(s, hi)
    s.ink(w)
    return s


def near(pts, dx, dy, m=8):
    xs, ys = [x + dx for x, _ in pts], [y + dy for _, y in pts]
    return max(xs) > -m and min(xs) < 128 + m and max(ys) > -m and min(ys) < 128 + m


def wshape(a, pts, col, w=0, inside=None, ink=None):
    """A shape drawn at every tile offset it reaches, so it runs off one edge and back in at the other.
    `inside(shape, move)` draws the details; move() shifts its points along with the copy."""
    for dx, dy in OFFSETS:
        if not near(pts, dx, dy):
            continue
        move = lambda p, dx=dx, dy=dy: [(x + dx, y + dy) for x, y in p]
        s = a.shape(move(pts), col)
        if inside:
            inside(s, move)
        if w:
            s.ink(w, ink)


def wstroke(a, pts, w, col=None, taper=True, smooth=True):
    for dx, dy in OFFSETS:
        if near(pts, dx, dy):
            a.stroke([(x + dx, y + dy) for x, y in pts], w, col, taper, smooth)


def lump(r, x, y, rad, n=8, rough=.22, squash=1.0):
    """A wobbly closed blob."""
    return curve([(x + math.cos(math.tau * i / n) * rad * r.uniform(1 - rough, 1 + rough),
                   y + math.sin(math.tau * i / n) * rad * squash * r.uniform(1 - rough, 1 + rough)) for i in range(n)], n=5)


def scatter(r, n, jit=.3):
    """n x n points spread evenly over the tile."""
    c = 128 / n
    return [((i + .5 + r.uniform(-jit, jit)) * c, (j + .5 + r.uniform(-jit, jit)) * c) for j in range(n) for i in range(n)]


def on(im):
    """An art board that starts from a finished 128 px texture."""
    return canvas(im.convert("RGBA"))


def rocky(name, like=None):
    """The pack's own face for a rock, as v1.4 draws it."""
    return fam.render(like or name, "stone_canvas")


def filtered(name):
    """The ink filter's version of a texture, every frame, whatever route gen_op gives it."""
    with zipfile.ZipFile(gen_op.JAR) as z:
        keep, gen_op.route_of = gen_op.route_of, lambda rel: "filter"
        try:
            return gen_op.render(z, f"block/{name}")
        finally:
            gen_op.route_of = keep


# ---------------------------------------------------------------- dressed stone

def dressed(name, kind="", halves=False):
    """One polished slab per block: a shaded joint, a lit edge and the stone's own grain, with no cracks."""
    b, lo, hi, mid = colours(name)
    a, _ = canvas(fill=dark(lo, .8))
    r = random.Random(hash_of(name))
    for x0, y0, x1, y1 in ((4, 4, 124, 60), (4, 68, 124, 124)) if halves else ((4, 4, 124, 124),):
        p = panel(a, x0, y0, x1, y1, b, r=6, shift=5, hi=hi)
        pick = lambda m=13: (r.uniform(x0 + m, x1 - m), r.uniform(y0 + m, y1 - m))
        for _ in range(int((x1 - x0) * (y1 - y0) / 1900)):  # soft mottling
            x, y = pick(18)
            p.paint(lump(r, x, y, r.uniform(7, 13), squash=.6), blend(b, r.choice((lo, hi)), .22), smooth=False)
        if kind == "flecks":  # granite, andesite, diorite: crystals in the stone
            for i in range(15):
                x, y = pick()
                q = r.uniform(2.2, 4.2)
                p.paint([(x - q, y), (x, y - q * .8), (x + q, y), (x, y + q * .8)], hi if i % 3 else lo, smooth=False)
        elif kind == "layers":  # deepslate and tuff: level bedding
            for i in range(6):
                y = y0 + 16 + i * (y1 - y0 - 28) / 5 + r.uniform(-3, 3)
                x, ln = r.uniform(x0 + 10, x0 + 50), r.uniform(26, 56)
                p.line([(x, y), (x + ln / 2, y + r.uniform(-1.5, 1.5)), (x + ln, y)], 3, lo if i % 2 else blend(b, hi, .6))
        p.gloss(x0 + 16, y0 + 14, 14, 0, 3.4, blend(hi, WHITE, .4), False)
        p.hatch(x1 - 26, y1 - 9, -.85, 13, 3, gap=5, w=2.2)
    return a.finish()


def quartz_block(name):
    """A clean cream slab with the soft diagonal sheen vanilla has; the smooth one has no frame at all."""
    b, lo, hi, _ = colours(name)
    sheen, dim = blend(b, WHITE, .6), blend(b, lo, .16)
    framed = name != "quartz_block_bottom"
    a, s = canvas(fill=blend(b, lo, .75) if framed else b)
    p = panel(a, 4, 4, 124, 124, b, r=5, shift=4, hi=WHITE) if framed else s
    for k, (c, w) in enumerate(((dim, 9), (sheen, 12), (dim, 6), (sheen, 8))):
        for base in (-128, 0, 128):  # 1:2 bands, so they meet themselves across both edges
            x = k * 32 + 12 + base
            p.paint([(x, 128), (x + w, 128), (x + w + 64, 0), (x + 64, 0)], c, smooth=False)
            p.paint([(x - 64, 128), (x + w - 64, 128), (x + w, 0), (x, 0)], c, smooth=False)
    if framed:
        shade(p, blend(b, lo, .4), 4)
        lit(p, WHITE, 2.4)
        p.ink(3.4)
        p.hatch(98, 115, -.85, 13, 3, gap=5, w=2.2)
    else:
        for x, y, ln in ((22, 40, 15), (78, 92, 18), (92, 26, 11)):
            p.line([(x, y), (x + ln / 2, y - ln / 2), (x + ln, y - ln)], 2.2, blend(b, lo, .9))
    return a.finish()


def flutes(a, b, lo, hi, n, line, gap=2):
    """Vertical flutes that run off the top and bottom, so a pillar tiles upward."""
    w = 128 / n
    for i in range(n):
        x0, x1 = i * w + gap, (i + 1) * w - gap
        f = a.shape(rr(x0, -12, x1, 140, 4), b)
        f.paint([(x0, -12), (x0 + (x1 - x0) * .42, -12), (x0 + (x1 - x0) * .42, 140), (x0, 140)], hi, smooth=False)
        f.paint([(x1 - 5, -12), (x1, -12), (x1, 140), (x1 - 5, 140)], lo, smooth=False)
        f.ink(2, line)


def ringed_end(b, lo, hi, joint):
    """A pillar's end: rings inside rings."""
    a, _ = canvas(fill=joint)
    panel(a, 4, 4, 124, 124, b, r=8, hi=hi)
    a.shape(rr(22, 22, 106, 106, 7), lo).ink(3.6)
    panel(a, 32, 32, 96, 96, hi, r=6, hi=WHITE if sum(hi[:3]) > 500 else None)
    a.shape(rr(46, 46, 82, 82, 5), lo).ink(3.4)
    panel(a, 55, 55, 73, 73, b, r=3, w=2.8, shift=3)
    return a.finish()


def quartz_pillar(face):
    b, lo, hi, _ = colours("quartz_pillar_side")
    cream = blend(b, rgb("e9e2cf"), .5)
    if face == "top":
        return ringed_end(b, blend(cream, lo, .35), blend(b, WHITE, .7), blend(b, lo, .75))
    a, _ = canvas(fill=blend(b, lo, .8))
    flutes(a, cream, blend(cream, lo, .45), blend(b, WHITE, .8), 5, rgb("6e6557"))
    return a.finish()


# ---------------------------------------------------------------- purpur and prismarine

def purpur_block():
    b, lo, hi, _ = colours("purpur_block")
    a, _ = canvas(fill=dark(lo, .85))
    r = random.Random(7)
    for j in range(2):
        for i in range(2):
            x, y = i * 64, j * 64
            p = panel(a, x + 3, y + 3, x + 61, y + 61, blend(b, (lo, hi)[(i + j) % 2], .12), r=5, w=3.2, shift=5, hi=hi)
            p.paint(lump(r, x + r.uniform(24, 40), y + r.uniform(26, 40), 11, squash=.6), blend(b, hi, .35), smooth=False)
            p.hatch(x + 43, y + 55, -.85, 10, 3, gap=4.5, w=2)
    return a.finish()


def purpur_pillar(face):
    b, lo, hi, mid = colours("purpur_pillar_side")
    if face == "top":
        return ringed_end(b, mid, blend(b, hi, .6), dark(lo, .85))
    a, _ = canvas(fill=dark(lo, .85))
    for x0 in (3, 103):  # the two rails
        panel(a, x0, -12, x0 + 22, 140, blend(b, hi, .45), r=3, w=3.2, shift=4, hi=hi)
    for k in range(-1, 5):  # and the blocks stacked between them
        p = panel(a, 31, k * 32 + 2, 97, k * 32 + 30, b, r=4, w=3, shift=4, hi=hi)
        p.line([(42, k * 32 + 12), (60, k * 32 + 11), (74, k * 32 + 12)], 2.4, blend(b, hi, .8))
    return a.finish()


def dark_prismarine():
    """Sixteen small bevelled tiles, each lit from the top left."""
    b, lo, hi, _ = colours("dark_prismarine")
    bright = blend(rgb("3f9a78"), b, .25)
    a, _ = canvas(fill=dark(lo, .6))
    r = random.Random(11)
    for j in range(4):
        for i in range(4):
            x, y = i * 32, j * 32
            c = blend(b, bright, r.choice((0, .18, .36)))
            p = a.shape(rr(x + 2, y + 2, x + 30, y + 30, 3), c)
            p.paint([(x, y), (x + 27, y), (x, y + 27)], blend(c, bright, .6), smooth=False)
            shade(p, lo, 4)
            p.line([(x + 7, y + 15), (x + 10, y + 10), (x + 15, y + 7)], 2.2, blend(bright, WHITE, .45))
            p.ink(2.8)
    return a.finish()


# ---------------------------------------------------------------- blackstone, obsidian, deepslate

def gilded_blackstone():
    """The pack's blackstone with ink-ringed veins and nuggets of gold."""
    a, _ = on(rocky("blackstone"))
    gold, low, shine = rgb("fcb92a"), rgb("c0720e"), rgb("fff0a0")
    veins = ([(-6, 34), (8, 26), (22, 30), (34, 18)], [(84, 24), (92, 36), (88, 48), (100, 58)], [(22, 88), (36, 86), (46, 98), (60, 102)])
    for v in veins:
        wstroke(a, v, 11)
    for v in veins:
        wstroke(a, v, 6.6, low)
        wstroke(a, [(x - .8, y - 1) for x, y in v], 4.2, gold)
        wstroke(a, [(x - 1, y - 2) for x, y in v[1:-1]], 1.8, shine)
    r = random.Random(5)
    for x, y, q in ((36, 16, 8), (100, 60, 9), (21, 87, 7), (110, 98, 7), (50, 58, 6), (66, 14, 4.5)):
        def glint(s, move, x=x, y=y, q=q):
            shade(s, low, q * .45)
            s.paint(move(disc(x - q * .3, y - q * .35, q * .28, n=8)), shine, smooth=False)
        wshape(a, lump(r, x, y, q, n=6), gold, 3.2, glint)
    return a.finish()


def crying_obsidian():
    """Near-black glass with violet light running down it in drips."""
    a, _ = canvas(fill=rgb("0d0719"))
    r = random.Random(21)
    for x, y in scatter(r, 3, .35):  # facets of the glass
        wshape(a, lump(r, x, y, r.uniform(13, 22), n=5, rough=.35), r.choice((rgb("191030"), rgb("050209"), rgb("21143f"))))
    runs = ([(6, 14), (20, 22), (30, 16), (40, 34)], [(66, -6), (74, 10), (66, 24), (74, 42)], [(88, 30), (104, 24), (112, 40)],
            [(16, 62), (30, 70), (42, 64), (50, 84)], [(76, 76), (90, 84), (100, 78), (104, 96)], [(-4, 100), (10, 108), (18, 102), (26, 112)])
    ends = [p[-1] for p in runs]
    for w, q, c in ((11, 8, "34108a"), (6.6, 5.6, "7a1ee0"), (2.8, 2.4, "dca2ff")):
        for p in runs:
            wstroke(a, p, w, rgb(c), smooth=False)
        for x, y in ends:
            wshape(a, path([(x, y - q * 1.2), (x + q * .9, y + 8), (x, y + 8 + q), (x - q * .9, y + 8), (x, y - q * 1.2)]), rgb(c))
    return a.finish()


def reinforced_deepslate(face):
    """Dark deepslate held in a pale green frame: claws down the sides, corner plates on the ends."""
    stone, lo, hi, _ = colours("polished_deepslate")
    sage, cream, teal = rgb("8ba88e"), rgb("dde2b4"), rgb("0b5263")
    if face == "side":
        a, s = canvas(fill=stone)
        r = random.Random(3)
        for i in range(8):
            y = 8 + i * 16 + r.uniform(-3, 3)
            x = r.uniform(34, 62)
            s.line([(x, y), (x + 18, y + 1), (x + r.uniform(26, 38), y)], 3, lo if i % 2 else blend(stone, hi, .5))
        for x0, x1 in ((-8, 13), (115, 136)):  # the frame's posts
            panel(a, x0, -12, x1, 140, sage, r=2, w=3.8, shift=4)
        for y in (14, 78):
            for flip in (False, True):
                m = (lambda p: [(128 - x, v) for x, v in p]) if flip else (lambda p: p)
                a.shape(m([(13, y + 24), (38, y + 24), (38, y + 33), (13, y + 33)]), teal).ink(3)
                c = a.shape(m(path([(-8, y - 8), (14, y - 6)], [(14, y - 6), (24, y + 6), (42, y + 10)], [(42, y + 10), (42, y + 25)], [(42, y + 25), (-8, y + 25)])), cream)
                c.paint(m([(-8, y + 17), (44, y + 17), (44, y + 27), (-8, y + 27)]), rgb("b3c08f"), smooth=False)
                c.ink(4)
        return a.finish()
    a, _ = canvas(fill=sage)
    for x, y in ((0, 0), (128, 0), (0, 128), (128, 128)):
        a.shape(disc(x, y, 30, n=4), cream if face == "top" else sage).ink(3.4)
    k = 34
    plate = a.shape([(k, 2), (128 - k, 2), (126, k), (126, 128 - k), (128 - k, 126), (k, 126), (2, 128 - k), (2, k)], stone)
    shade(plate, lo, 6)
    lit(plate, hi, 2.4)
    plate.ink(5)
    r = random.Random(hash_of(face))
    if face == "top":
        a.shape(rr(30, 30, 98, 98, 5), dark(lo, .8)).ink(4)
        panel(a, 38, 38, 90, 90, blend(stone, hi, .2), r=4, hi=hi).gloss(48, 50, 14, 0, 3.2, hi, False)
    else:
        for i in range(7):
            x, y = r.uniform(22, 60), 22 + i * 14
            plate.line([(x, y), (x + 16, y + 1), (x + r.uniform(24, 44), y)], 3.2, lo if i % 2 else blend(stone, hi, .5))
    return a.finish()


def dried_kelp(face):
    """Pressed leaves tied with a tan cord."""
    b, lo, hi, _ = colours("dried_kelp_side")
    leaf = [b, blend(b, rgb("3f5a2c"), .5), blend(b, rgb("1a2a16"), .5)]
    a, _ = canvas(fill=dark(lo, .7))
    r = random.Random(hash_of(face))
    n = 8
    for i in range(n):  # fronds run across on the side and down on the ends, and wrap round the block
        for k in range(2):
            c, ln, off = (i + .5) * 128 / n, 64, k * 64 + (i % 2) * 32 + r.uniform(-8, 8)
            q = 128 / n / 2 + .5
            pts = curve([(off, c), (off + ln * .3, c - q), (off + ln * .75, c - q * .8), (off + ln, c), (off + ln * .7, c + q), (off + ln * .25, c + q * .85)], n=6)
            vein = [(off + 8, c), (off + ln * .5, c - 1), (off + ln - 9, c)]
            if face != "side":
                pts, vein = [(y, x) for x, y in pts], [(y, x) for x, y in vein]
            wshape(a, pts, leaf[(i + k * 2 + r.randrange(2)) % 3], 2.6, lambda s, move, vein=vein: s.line(move(vein), 2, blend(b, hi, .55)))
    cord, cord_lo, cord_hi = rgb("b5a77c"), rgb("857850"), rgb("ddd2a8")
    for across in ((False,) if face == "side" else (True, False)):
        turn = (lambda p: [(y, x) for x, y in p]) if across else (lambda p: p)
        s = a.shape(turn([(56, -8), (72, -8), (72, 136), (56, 136)]), cord)
        s.paint(turn([(66, -8), (72, -8), (72, 136), (66, 136)]), cord_lo, smooth=False)
        for t in range(-8, 136, 16):  # the twist
            s.line(turn([(56, t + 10), (64, t + 4), (72, t)]), 2.4, cord_lo, taper=False)
            s.line(turn([(57, t + 5), (62, t + 2)]), 2, cord_hi, taper=False)
        for x in (56, 72):
            a.stroke(turn([(x, -8), (x, 136)]), 3.4, taper=False, smooth=False)
    if face != "side":
        shade(a.shape(rr(51, 51, 77, 77, 8), cord), cord_lo, 5).ink(3.6)
        a.stroke([(57, 70), (64, 63), (71, 57)], 2.6, cord_hi)
    return a.finish()


# ---------------------------------------------------------------- bricks and tiles

def tiles(name):
    """Deepslate tiles: small square tiles in dark joints, so they do not read as deepslate bricks."""
    b, lo, hi, _ = colours("deepslate_tiles")
    a, _ = canvas(fill=dark(lo, .55))
    r = random.Random(17)
    for j in range(4):
        for i in range(4):
            x, y = i * 32 + (16 if j % 2 else 0), j * 32
            c = blend(b, (lo, b, hi)[r.randrange(3)], .22)

            def face(s, move, x=x, y=y):
                shade(s, lo, 4)
                lit(s, blend(b, hi, .75), 2)
            wshape(a, rr(x + 2, y + 2, x + 30, y + 30, 2.5), c, 2.6, face)
    return a.finish()


def cracked(name, base):
    """The whole wall of the uncracked block, with breaks running through it and bits knocked out."""
    im = tiles("deepslate_tiles") if base == "deepslate_tiles" else fam.render(base, "bricks")
    b, lo, hi, _ = colours(base)
    a, _ = on(im)
    r = random.Random(hash_of(name))
    edge = blend(b, WHITE, .42)  # the lit lip of a crack: on nether brick and blackstone, ink alone is invisible
    for k, (x, y) in enumerate(scatter(r, 2, .2)):  # long thin breaks, mostly downward, with one twig each
        ang = math.pi / 2 + (-1) ** (k + k // 2) * r.uniform(.35, .75)
        main = [(x - math.cos(ang) * 30, y - math.sin(ang) * 30)]
        for i in range(7):
            t = ang + (1 if i % 2 else -1) * r.uniform(.3, .6)
            ln = r.uniform(6, 12)
            main.append((main[-1][0] + math.cos(t) * ln, main[-1][1] + math.sin(t) * ln))
        u, v = main[3]
        t = ang + r.choice((-1, 1)) * r.uniform(.9, 1.2)
        twig = [(u, v), (u + math.cos(t) * 8, v + math.sin(t) * 8), (u + math.cos(t + .4) * 17, v + math.sin(t + .4) * 17)]
        for q, w in ((main, 3.8), (twig, 3)):
            wstroke(a, [(u + 1.5, v + 1.2) for u, v in q], w, edge, smooth=False)
        for q, w in ((main, 3.8), (twig, 3)):
            wstroke(a, q, w, smooth=False)
    for x, y in scatter(r, 2, .3)[::2]:  # chips
        x, y, q = x + 32, y + 30, r.uniform(5.5, 8)
        pts = [(x + math.cos(t) * q * r.uniform(.7, 1.25), y + math.sin(t) * q * r.uniform(.7, 1.1)) for t in np.linspace(0, math.tau, 7)[:-1]]
        wshape(a, [(u + 1.6, v + 1.8) for u, v in pts], edge)
        wshape(a, pts, dark(lo, .6), 2.4)
    return a.finish()


def cut_copper(name, full):
    """Four riveted plates. Verdigris spreads over them as the copper ages."""
    b, lo, hi, patches = full
    a, _ = canvas(fill=dark(lo, .72))
    r = random.Random(hash_of(name))
    for j in range(2):
        for i in range(2):
            x, y = i * 64, j * 64
            p = panel(a, x + 3, y + 3, x + 61, y + 61, b, r=4, w=3.2, shift=0)
            for c, n in patches:
                for _ in range(n):
                    p.paint(lump(r, x + r.uniform(8, 56), y + r.uniform(8, 56), r.uniform(7, 13), squash=.8), c, smooth=False)
            for q, w in ((14, 7), (28, 3)):  # the diagonal shine of cut metal
                p.paint([(x + q + 10, y), (x + q + 10 + w, y), (x, y + q + 10 + w), (x, y + q + 10)], hi, smooth=False)
            shade(p, lo, 5)
            lit(p, hi, 2.2)
            p.ink(3.2)
    return a.finish()


COPPER = {"cut_copper": (rgb("f0794a"), rgb("bd4d28"), rgb("ffb08a"), ()),
          "exposed_cut_copper": (rgb("cb8570"), rgb("94594a"), rgb("e9b09c"), ((rgb("a8806a"), 2), (rgb("86a072"), 1))),
          "weathered_cut_copper": (rgb("63ab7c"), rgb("3d7658"), rgb("98d6a8"), ((rgb("7f9a5c"), 2), (rgb("9a8a66"), 1))),
          "oxidized_cut_copper": (rgb("4cb992"), rgb("2b8068"), rgb("8ce6c2"), ((rgb("43a98a"), 2),))}


# ---------------------------------------------------------------- amethyst, basalt

def crystal(a, x, y, ln, w, ang, cols, ink=2.8):
    """One six-sided crystal seen from the side: a lit facet, a mid one and a dark one."""
    c, s = math.cos(ang), math.sin(ang)
    at = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    out = [at(-ln, 0), at(-ln * .55, -w), at(ln * .5, -w), at(ln, 0), at(ln * .5, w), at(-ln * .55, w)]

    def facets(sh, move):
        sh.paint(move([at(-ln, 0), at(-ln * .55, -w), at(ln * .5, -w), at(ln, 0), at(ln * .4, -w * .25), at(-ln * .5, -w * .25)]), cols[0], smooth=False)
        sh.paint(move([at(-ln, 0), at(-ln * .5, w * .35), at(ln * .4, w * .35), at(ln, 0), at(ln * .5, w), at(-ln * .55, w)]), cols[2], smooth=False)
        sh.line(move([at(-ln * .2, -w * .6), at(ln * .4, -w * .6)]), 2, cols[3], taper=False, smooth=False)
    wshape(a, out, cols[1], ink, facets, rgb("24104a"))


def amethyst(budding=False):
    a, _ = canvas(fill=rgb("3f2380"))
    sets = [(rgb("b48cff"), rgb("8a5cdc"), rgb("6539b4"), rgb("ffd0f4")), (rgb("9d74ee"), rgb("7848cc"), rgb("5430a0"), rgb("e6c4ff")),
            (rgb("d3a0ff"), rgb("9c66e4"), rgb("7444c2"), WHITE)]
    r = random.Random(41)
    for i, (x, y) in enumerate(scatter(r, 4, .22)):
        crystal(a, x, y, r.uniform(22, 28), r.uniform(10.5, 13.5), r.uniform(-.5, .5) + (math.pi / 2 if (i + i // 4) % 2 else 0) + .5, sets[i % 3])
    if budding:  # a dark star-shaped pocket with young buds in it
        star = [(64 + math.cos(math.tau * i / 16 - .2) * (50 if i % 2 else 25), 64 + math.sin(math.tau * i / 16 - .2) * (50 if i % 2 else 25)) for i in range(16)]
        a.shape(star, rgb("2a1458")).ink(4)
        bud = (rgb("ffd9f6"), rgb("e6a2f4"), rgb("b06ae0"), WHITE)
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            crystal(a, 64 + math.cos(t) * 21, 64 + math.sin(t) * 21, 17, 6.5, t, bud)
        a.shape(disc(64, 64, 8, n=6), rgb("ffe8fb")).ink(3, rgb("24104a"))
    return a.finish()


def basalt(face):
    """Raw basalt: cooled columns from the side, their rough six-sided ends on top."""
    b, seam = rgb("5b5a5e"), rgb("262c3c")
    hi, lo = rgb("807f82"), rgb("434248")
    a, _ = canvas(fill=seam)
    r = random.Random(61)
    if face == "top":
        for j in range(4):
            for i in range(4):
                x, y = (i + (.5 if j % 2 else 0) + .5) * 32 + r.uniform(-2, 2), (j + .5) * 32 + r.uniform(-2, 2)
                pts = [(x + math.sin(math.tau * k / 6) * 16.4 * r.uniform(.88, 1.05), y + math.cos(math.tau * k / 6) * 18.6 * r.uniform(.88, 1.02)) for k in range(6)]

                def top(s, move, x=x, y=y):
                    shade(s, lo, 4.5)
                    s.paint(move(disc(x - 4, y - 5, 5, n=7, ry=3.5)), hi, smooth=False)
                wshape(a, pts, blend(b, (lo, hi)[r.randrange(2)], r.uniform(0, .3)), 2.8, top)
        return a.finish()
    for i in range(5):  # columns of uneven width, broken across here and there
        w = 128 / 5
        x0, ph = i * w, r.uniform(0, 6)
        wav = lambda y, k=0, ph=ph: 2.2 * math.sin(math.tau * y / 128 + ph + k)
        top = (i * 51 + r.uniform(-12, 12)) % 128  # one break in each column, none beside the next
        for y0, y1 in ((top, top + 128),):
            ys = np.linspace(y0 + 2, y1 - 2, 24)
            pts = [(x0 + 2 + wav(y), y) for y in ys] + [(x0 + w - 2 + wav(y), y) for y in ys[::-1]]

            def col(s, move, x0=x0, w=w, ys=ys, wav=wav):
                shade(s, lo, 6)
                s.line(move([(x0 + 8 + wav(y), y) for y in ys[1:-1]]), 3.4, hi)
                s.line(move([(x0 + 15 + wav(y), y) for y in ys[4:-9]]), 2.2, lo)
            wshape(a, pts, blend(b, (lo, hi)[i % 2], .15), 2.8, col)
    return a.finish()


def polished_basalt(face):
    b, lo, hi = rgb("6c6b6e"), rgb("47464c"), rgb("97969a")
    if face == "top":
        return ringed_end(b, lo, hi, rgb("2a3040"))
    a, _ = canvas(fill=rgb("2a3040"))
    for x0, x1 in ((3, 27), (31, 61), (67, 97), (101, 125)):  # smooth staves; the blue-black gap falls on the block's edge
        f = panel(a, x0, -12, x1, 140, b, r=3, w=3, shift=0)
        f.paint([(x1 - 9, -12), (x1, -12), (x1, 140), (x1 - 9, 140)], lo, smooth=False)
        f.line([(x0 + 6, -8), (x0 + 6, 136)], 4, hi, taper=False, smooth=False)
        f.ink(3)
    return a.finish()


def smooth_basalt():
    """No columns, only smooth blue-black swirls, so it stays apart from basalt and deepslate."""
    b, blue, hi = rgb("4c4b51"), rgb("2e3548"), rgb("6a696e")
    a, _ = canvas(fill=b)
    r = random.Random(71)
    for x, y in scatter(r, 2, .25):
        wshape(a, ribbon([(x - 34, y + 20), (x - 12, y + 10), (x + 8, y - 10), (x + 32, y - 18)], lambda t: 2 + 10 * math.sin(math.pi * t)), blue)
    for x, y in scatter(r, 2, .25):
        wshape(a, ribbon([(x + 8, y + 42), (x + 26, y + 34), (x + 44, y + 18)], lambda t: 1 + 5 * math.sin(math.pi * t)), hi)
    for x, y in scatter(r, 2, .3):
        wstroke(a, [(x - 4, y + 30), (x + 12, y + 22), (x + 24, y + 8)], 3)
    return a.finish()


# ---------------------------------------------------------------- earth, snow, sand

def farmland(wet):
    """Four furrows: round ridges of turned earth with dark trenches between them."""
    b, lo, hi, trench = ((rgb("7d4219"), rgb("5a2c0e"), rgb("a35e2c"), rgb("2f1506")) if wet else
                         (rgb("c67a40"), rgb("9a5626"), rgb("e6a266"), rgb("6b3814")))
    a, _ = canvas(fill=trench)
    r = random.Random(81 + wet)
    for i in range(4):
        x0, p1, p2 = i * 32, r.uniform(0, 6), r.uniform(0, 6)
        ys = np.linspace(-8, 136, 40)
        left = lambda y: x0 + 5 + 1.8 * math.sin(math.tau * 2 * y / 128 + p1)
        right = lambda y: x0 + 27 + 1.8 * math.sin(math.tau * 3 * y / 128 + p2)
        s = a.shape([(left(y), y) for y in ys] + [(right(y), y) for y in ys[::-1]], b)
        shade(s, lo, 6)
        s.line([(left(y) + 6, y) for y in ys], 4, hi, taper=False, smooth=False)
        for k in range(3):  # crumbs on the ridge
            x, y = x0 + r.uniform(11, 21), 12 + k * 42 + r.uniform(-8, 8)
            s.paint(disc(x, y, r.uniform(2.5, 4), n=9, ry=2.4), r.choice((lo, hi)), smooth=False)
        for side in (left, right):
            a.stroke([(side(y), y) for y in ys], 3.2, taper=False, smooth=False)
    for k, (x, y) in enumerate(((32, 24), (96, 70), (64, 104))):  # a few clods in the trenches
        wshape(a, disc(x, y, 5, n=9, ry=4), blend(b, hi, .5), 2.6)
    if wet:
        for x, y in ((0, 50), (32, 88), (64, 40), (96, 112)):
            wstroke(a, [(x, y - 7), (x + .5, y), (x, y + 7)], 2.6, rgb("7fa0b8"))
    return a.finish()


def fringed(top, lo, hi, gap=0):
    """The pack's own dirt with a scalloped cover hanging over it, as on the side of the grass block."""
    d = ImageDraw.Draw(im := gp.dirt_canvas(seed=213))
    k = gp.C
    gp.poly(d, gp.fringe_band(k * .05), rgb("8e4f20")[:3], wrap_y=False)  # the shadow under it
    gp.poly(d, gp.fringe_band(gp.THICK * .6), gp.INK, wrap_y=False)
    gp.poly(d, gp.fringe_band(-gp.THICK * .4), lo[:3], wrap_y=False)
    gp.poly(d, gp.fringe_band(-gp.THICK * 1.9), top[:3], wrap_y=False)
    gp.poly(d, [(0, 0), (k, 0), (k, k * .05), (0, k * .05)], hi[:3], wrap_y=False)
    out = gp.finish(im)
    if gap:  # the dirt path is 15 pixels high
        px = np.array(out.convert("RGBA"))
        px[:gap] = (*px[gap, :, :3].mean(0).round().astype(np.uint8), 0)
        out = Image.fromarray(px, "RGBA")
    return out


def snow(powder=False):
    """Soft drifts and a few glints. Powder snow is the same in pure grey, because check_pack holds it to grey."""
    c = (lambda h: (lambda v: (v, v, v, 255))(round(op_filter.luma8(rgb(h)[:3])))) if powder else rgb
    a, _ = canvas(fill=c("fbffff"))
    r = random.Random(91 + powder)
    for x, y in scatter(r, 3, .3):
        q = r.uniform(13, 20)
        wshape(a, lump(r, x, y, q, squash=.5, rough=.12), c("e2f4f9"))
        wshape(a, lump(r, x - 1.5, y - 3.5, q, squash=.5, rough=.12), c("fbffff"))
    for x, y in scatter(r, 2, .3):
        wstroke(a, [(x + 20, y + 8), (x + 29, y + 12), (x + 39, y + 9)], 2.2, c("8fb9c8"))
    for x, y in scatter(r, 4 if powder else 2, .35):
        if powder:
            wshape(a, disc(x, y, r.uniform(1.6, 2.6), n=8), c("bfdbe4"))
        else:
            for p in ([(x - 5, y), (x + 5, y)], [(x, y - 5), (x, y + 5)]):
                wstroke(a, p, 2.2, c("9fd0e2"), smooth=False)
    return a.finish()


def sandstone_top():
    """Plain smoothed sandstone: level ripples and wind ticks, no worm lines."""
    b, lo, hi, mid = colours("sandstone_top")
    a, _ = canvas(fill=b)
    r = random.Random(101)
    for x, y in scatter(r, 2, .25):
        wshape(a, lump(r, x, y, r.uniform(20, 27), squash=.4), blend(b, hi, .75))
    for x, y in scatter(r, 2, .25):
        wshape(a, lump(r, x + 30, y + 28, r.uniform(16, 22), squash=.38), blend(b, lo, .28))
    for x, y in scatter(r, 3, .3):
        ln = r.uniform(9, 17)
        wstroke(a, [(x, y), (x + ln / 2, y + 2), (x + ln, y)], 2.2, rgb("94743a"))
    return a.finish()


def suspicious(kind, stage):
    """The plain block, with a disturbed patch that starts as a hint and opens up as it is brushed."""
    base = gp.sand() if kind == "sand" else filtered("gravel")
    soft, deep, item = ((rgb("ecc364"), rgb("c8923e"), rgb("b5765a")) if kind == "sand" else (rgb("75706f"), rgb("565050"), rgb("40393b")))
    a, _ = on(base)
    r = random.Random(hash_of(kind))
    a.shape(lump(r, 64, 64, 20 + stage * 5, n=9, rough=.14, squash=.8), soft)
    if stage:
        s = a.shape(lump(r, 64, 65, 11 + stage * 7, n=9, rough=.16, squash=.8), deep)
        if stage > 1:
            s.paint(lump(r, 65, 68, 4 + stage * 5, n=8, rough=.16, squash=.75), item)
        s.ink(2.2 + stage * .5)
    if not stage:  # only a faint mound gives it away
        a.stroke([(46, 70), (58, 78), (74, 78), (84, 68)], 2.6, blend(deep, INK, .25))
        a.shape(disc(70, 60, 2.2, n=8), deep)
    for k in range(stage * 2):  # loose grains thrown out of the hole
        t = k * 2.4 + .5
        a.shape(disc(64 + math.cos(t) * (27 + stage * 7), 64 + math.sin(t) * (22 + stage * 6), 2.8, n=8), deep).ink(1.8)
    return a.finish()


# ---------------------------------------------------------------- bamboo and dead coral

def bamboo_end(name):
    """A bundle of sixteen hollow canes, as vanilla has it, where the log recipe drew tree rings."""
    b, lo, hi, _ = colours(name)
    rim, hole = (rgb("a9b33c"), rgb("4e5c14")) if not name.startswith("stripped") else (rgb("e6c654"), rgb("75601c"))
    a, _ = canvas(fill=dark(lo, .62))
    for j in range(4):
        for i in range(4):
            x, y = i * 32 + 16, j * 32 + 16
            s = a.shape(disc(x, y, 15, n=20), rim)
            shade(s, blend(rim, hole, .4), 4)
            lit(s, blend(rim, WHITE, .5), 2.2)
            s.ink(2.6)
            a.shape(disc(x, y, 7, n=14), hole).ink(2.6)
            a.stroke([(x - 3, y + 4), (x + 1, y + 5), (x + 4, y + 2)], 1.8, blend(rim, hole, .35))
    return a.finish()


def dead_coral(kind):
    """Five bleached corals told apart by shape, because they have no colour left to do it."""
    b, lo, hi = rgb("8d8580"), rgb("68615f"), rgb("b7afa9")
    a, _ = canvas(fill=lo)
    r = random.Random(hash_of(kind))
    if kind == "brain":  # folds
        for i in range(5):
            y0 = (i + .5) * 25.6
            pts = [(x, y0 + 7 * math.sin(math.tau * 3 * x / 128 + i * 2.1)) for x in range(-8, 140, 4)]
            a.stroke(pts, 20.5, taper=False, smooth=False)
            a.stroke(pts, 15, b, taper=False, smooth=False)
            a.stroke([(x, y - 3.4) for x, y in pts], 4, hi, taper=False, smooth=False)
    elif kind == "bubble":  # round blisters
        for x, y in scatter(r, 4, .22):
            q = r.uniform(12, 18)

            def shine(s, move, x=x, y=y, q=q):
                shade(s, blend(b, lo, .7), q * .3)
                s.paint(move(disc(x - q * .35, y - q * .4, q * .24, n=10)), hi, smooth=False)
            wshape(a, disc(x, y, q, n=22), b, 3, shine)
    elif kind == "tube":  # open pipes
        for x, y in scatter(r, 3, .14):
            q = r.uniform(17, 21)
            wshape(a, disc(x, y, q, n=22), b, 3.4, lambda s, move, q=q: (shade(s, blend(b, lo, .7), 5), lit(s, hi, 3)))
            wshape(a, disc(x, y, q * .5, n=16), rgb("3a3434"), 3)
    elif kind == "fire":  # forked flames, all pointing up
        for j in range(3):
            for i in range(3):
                x, y = i * 42.67 + (21 if j % 2 else 0) + 12, j * 42.67 + 40
                f = path([(x - 15, y), (x - 17, y - 18), (x - 11, y - 34)], [(x - 11, y - 34), (x - 6, y - 22)], [(x - 6, y - 22), (x - 3, y - 38), (x + 3, y - 50)],
                         [(x + 3, y - 50), (x + 6, y - 28)], [(x + 6, y - 28), (x + 13, y - 38)], [(x + 13, y - 38), (x + 18, y - 16), (x + 14, y)], [(x + 14, y), (x - 15, y)])
                wshape(a, f, b, 3, lambda s, move, x=x, y=y: (shade(s, blend(b, lo, .7), 5), s.line(move([(x - 2, y - 6), (x + 1, y - 20), (x + 1, y - 34)]), 3, hi)))
    else:  # horn: antler branches
        for j in range(2):
            for i in range(2):
                x, y = i * 64 + (32 if j else 0) + 30, j * 64 + 60
                twigs = ([(x, y + 6), (x, y - 20), (x + 2, y - 50)], [(x, y - 14), (x - 15, y - 24), (x - 19, y - 42)], [(x, y - 20), (x + 15, y - 28), (x + 21, y - 46)], [(x - 24, y + 4), (x, y + 2), (x + 26, y + 5)])
                for w, c in ((15, None), (10, b)):
                    for t in twigs:
                        wstroke(a, t, w, c, taper=False)
                for t in twigs[:3]:
                    wstroke(a, [(u - 2, v) for u, v in t], 2.6, hi)
    return a.finish()


# ---------------------------------------------------------------- small cutouts: every edge follows vanilla's pixels

def torch(kind):
    """The stick fills pixels 7-8 and the flame its top two rows; the game also uses those rows as the torch's top."""
    glow, core = {"torch": ("ff9a18", "fff3a0"), "soul_torch": ("20c8d8", "dcffff"), "copper_torch": ("4ecb62", "eaffd8"),
                  "redstone_torch": ("ff5a48", "ffe2dc"), "redstone_torch_off": ("5a0d0a", "7c1a14")}[kind]
    a = Art()
    if kind == "redstone_torch":  # its halo: vanilla's flat red square behind the head
        a.shape([(48, 40), (80, 40), (80, 72), (48, 72)], rgb("ff1c10"))
    s = a.shape([(56, 48), (72, 48), (72, 128), (56, 128)], rgb("a8723a"))
    s.paint([(66, 48), (72, 48), (72, 128), (66, 128)], rgb("75481f"), smooth=False)
    for y in (84, 106):
        s.line([(57, y), (64, y + 3), (71, y - 1)], 2.4, rgb("4a2c12"))
    s.line([(59.5, 68), (59.5, 124)], 2, rgb("d39c5a"), taper=False)
    s.paint([(56, 48), (72, 48), (72, 64), (56, 64)], rgb(glow), smooth=False)
    s.paint(disc(64, 56.5, 5.2, n=14), rgb(core), smooth=False)
    s.paint([(56, 64), (72, 64), (72, 67), (56, 67)], INK, smooth=False)
    return a.finish()


def chain(name, metal):
    """Two strips of links, columns 0-2 and 3-5, each drawn inside its own strip: the two planes of the model sample
    them separately, so ink that crosses from one to the other shows up as a sliver."""
    b = metal
    lo, hi = dark(b, .62), light(b, .4)
    out = Image.new("RGBA", (128, 128), CLEAR)
    for x0, links in ((0, ((8, 32), (48, 80), (96, 120))), (24, ((-16, 16), (24, 56), (72, 104), (112, 144)))):
        a = Art()
        for y0, y1 in links:
            s = a.shape(rr(x0 + 1.5, y0 + 1.5, x0 + 22.5, y1 - 1.5, 6), b)
            s.paint([(x0 + 14, y0), (x0 + 24, y0), (x0 + 24, y1), (x0 + 14, y1)], lo, smooth=False)
            s.line([(x0 + 5.5, y0 + 7), (x0 + 5.5, y1 - 7)], 2.4, hi, taper=False)
            s.ink(3)
            mid = rr(x0 + 8, y0 + 8, x0 + 16, y1 - 8, 2)
            s.paint(mid, CLEAR, smooth=False)
            a.outline(mid, 2)
        strip = a.finish().crop((x0, 0, x0 + 24, 128))
        out.paste(strip, (x0, 0))
    return out


def glass_pane_top():
    """The pane's edge in the wood and brass of the porthole it belongs to."""
    a = Art()
    s = a.shape([(56, 0), (72, 0), (72, 128), (56, 128)], rgb("7a4a1e"))
    s.paint([(60, 0), (68, 0), (68, 128), (60, 128)], rgb("f0b83c"), smooth=False)
    s.paint([(66, 0), (68, 0), (68, 128), (66, 128)], rgb("b57a18"), smooth=False)
    for x in (59.5, 68.5):
        s.line([(x, -4), (x, 132)], 2, taper=False, smooth=False)
    for y in (16, 48, 80, 112):
        s.paint(disc(64, y, 2.8, n=10), rgb("fff0c0"), smooth=False)
        s.line(disc(64, y, 3.2, n=10) + [(67.2, y)], 1.2, taper=False, smooth=False)
    return a.finish()


def specks(name, hot, boost, r0=3.4):
    """The filter's version with vanilla's bright pixels put back as glowing dots, frame by frame.
    `hot(rgb)` picks the pixels; the filter merges them away because they are a single pixel wide."""
    base = filtered(name)
    van = fam.vanilla(name)
    out = base.copy()
    w = van.shape[1]
    for f in range(van.shape[0] // w):
        box = (0, f * 128, 128, (f + 1) * 128)
        a, _ = on(base.crop(box))
        fr = van[f * w:(f + 1) * w].astype(int)
        spots = {(x, y): tuple(min(255, int(v * boost + 12)) for v in fr[y, x, :3]) + (255,)
                 for y, x in zip(*np.nonzero(hot(fr[..., :3]) & (fr[..., 3] > 0)))}
        for grow, mixed in ((1.4, .55), (0, 0)):  # dark halos first, so neighbouring pixels join into one spot
            for (x, y), c in spots.items():
                at = (x * 8 + 4, y * 8 + 4)
                a.shape(disc(*at, r0 + grow, n=12), blend(c, INK, mixed))
                for n in ((x + 1, y), (x, y + 1)):
                    if n in spots:
                        a.stroke([at, (n[0] * 8 + 4, n[1] * 8 + 4)], 2 * (r0 + grow), blend(c, INK, mixed), taper=False, smooth=False)
        for (x, y), c in spots.items():
            if (x - 1, y) not in spots and (x, y - 1) not in spots:
                a.shape(disc(x * 8 + 3.2, y * 8 + 3.2, r0 * .38, n=8), blend(c, WHITE, .65))
        im = a.finish()
        im.putalpha(base.crop(box).getchannel("A"))  # vanilla's holes stay holes
        out.paste(im, box[:2])
    return out


# ---------------------------------------------------------------- decorated pot patterns

POT, POT_LO, POT_HI, BAND = rgb("a8452f"), rgb("7f2f1f"), rgb("c8634a"), rgb("d08a48")
CUT, CUT_HI = rgb("5c2115"), rgb("7d3324")  # the carved picture, and its lit parts


def pot_side(pattern=None):
    """Pixels 1 to 14 across, like vanilla. The plain side has no bands; a patterned one is framed by two."""
    a = Art()
    s = a.shape([(8, 0), (120, 0), (120, 128), (8, 128)], POT)
    s.paint([(8, 0), (14, 0), (14, 128), (8, 128)], POT_HI, smooth=False)
    s.paint([(112, 0), (120, 0), (120, 128), (112, 128)], POT_LO, smooth=False)
    r = random.Random(5)
    for _ in range(7):
        s.paint(lump(r, r.uniform(20, 108), r.uniform(14, 114), r.uniform(7, 12), squash=.5), blend(POT, r.choice((POT_LO, POT_HI)), .2), smooth=False)
    if pattern:
        for y0, y1 in ((8, 18), (110, 120)):
            s.paint([(8, y0), (120, y0), (120, y1), (8, y1)], BAND, smooth=False)
            s.paint([(8, y1 - 3), (120, y1 - 3), (120, y1), (8, y1)], dark(BAND, .75), smooth=False)
            for y in (y0, y1):
                s.line([(8, y), (120, y)], 2.6, taper=False, smooth=False)
        PATTERNS[pattern](a)
    else:
        s.hatch(92, 118, -.85, 16, 4, gap=6, w=2.4)
    return a.finish()


def cutin(a, pts, w=3.6, col=None):
    """One carved shape: dark fill, a lit lower lip outside it, ink round it."""
    a.shape([(x + 2, y + 2.4) for x, y in pts], POT_HI)
    s = a.shape(pts, col or CUT)
    s.ink(w)
    return s


def rod(a, pts, w, smooth=False):
    """A carved bar along a line."""
    a.stroke([(x + 2, y + 2.4) for x, y in pts], w + 4, POT_HI, taper=False, smooth=smooth)
    a.stroke(pts, w + 5, taper=False, smooth=smooth)
    a.stroke(pts, w, CUT_HI, taper=False, smooth=smooth)


def box(x0, y0, x1, y1, r=3):
    return rr(x0, y0, x1, y1, r)


def p_angler(a):
    rod(a, [(26, 98), (84, 34)], 6)
    a.stroke([(84, 34), (94, 40), (95, 76)], 3.4, taper=False)
    a.stroke([(95, 74), (96, 92), (86, 96), (81, 86)], 5, taper=False)
    cutin(a, disc(44, 84, 8), 3.4, CUT_HI)


def p_archer(a):
    rod(a, [(70, 28), (90, 44), (94, 64), (90, 84), (70, 100)], 6, True)
    a.stroke([(70, 28), (70, 100)], 2.8, taper=False)
    rod(a, [(24, 64), (92, 64)], 4)
    cutin(a, [(92, 54), (110, 64), (92, 74)])
    for y in (54, 74):
        a.stroke([(34, 64), (24, y)], 4, taper=False, smooth=False)


def p_arms_up(a):
    cutin(a, path([(54, 54), (40, 46), (36, 30)], [(36, 30), (26, 32)], [(26, 32), (30, 54), (50, 70)], [(50, 70), (46, 100)], [(46, 100), (59, 100)], [(59, 100), (64, 82), (69, 100)],
                  [(69, 100), (82, 100)], [(82, 100), (78, 70)], [(78, 70), (98, 54), (102, 32)], [(102, 32), (92, 30)], [(92, 30), (88, 46), (74, 54)], [(74, 54), (54, 54)]))
    cutin(a, disc(64, 40, 12), 3.6, CUT_HI)


def p_blade(a):
    cutin(a, [(48, 72), (84, 34), (98, 28), (94, 43), (57, 81)], 3.6, CUT_HI)
    a.stroke([(56, 74), (90, 37)], 2.4, taper=False, smooth=False)
    rod(a, [(40, 68), (61, 89)], 6)
    rod(a, [(47, 82), (31, 98)], 6)


def p_brewer(a):
    s = cutin(a, path([(54, 30), (54, 50)], [(54, 50), (34, 66), (32, 86), (46, 100)], [(46, 100), (82, 100)], [(82, 100), (96, 86), (94, 66), (74, 50)], [(74, 50), (74, 30)], [(74, 30), (54, 30)]), 3.8, CUT_HI)
    s.paint([(20, 76), (64, 72), (108, 76), (108, 110), (20, 110)], CUT, smooth=False)
    s.line([(30, 76), (64, 72), (98, 76)], 3, taper=False)
    for x, y, q in ((52, 88, 4), (70, 84, 5.5), (80, 92, 3)):
        s.paint(disc(x, y, q), POT_HI, smooth=False)
    s.ink(3.8)
    cutin(a, box(48, 26, 80, 35), 3.4)


def p_burn(a):
    cutin(a, path([(64, 100), (38, 94), (32, 74), (42, 54)], [(42, 54), (50, 68)], [(50, 68), (54, 44), (70, 26)], [(70, 26), (72, 48), (82, 60)], [(82, 60), (87, 50)], [(87, 50), (98, 72), (90, 94), (64, 100)]))
    cutin(a, path([(64, 96), (52, 90), (54, 76), (66, 60)], [(66, 60), (76, 76), (78, 88), (64, 96)]), 2.8, BAND)


def p_danger(a):
    cutin(a, box(32, 30, 96, 98, 4), 4, CUT_HI)
    for x in (42, 70):
        a.shape(box(x, 44, x + 16, 60, 2), INK)
    a.shape([(56, 60), (72, 60), (72, 68), (82, 68), (82, 90), (72, 90), (72, 82), (56, 82), (56, 90), (46, 90), (46, 68), (56, 68)], INK)


def p_explorer(a):
    s = cutin(a, path([(24, 38), (42, 32)], [(42, 32), (64, 40)], [(64, 40), (86, 32)], [(86, 32), (104, 38)], [(104, 38), (104, 96)], [(104, 96), (86, 90)], [(86, 90), (64, 98)], [(64, 98), (42, 90)], [(42, 90), (24, 96)], [(24, 96), (24, 38)]), 3.8, CUT_HI)
    for x, y0, y1 in ((42, 32, 90), (64, 40, 98), (86, 32, 90)):
        s.line([(x, y0), (x, y1)], 2.6, taper=False, smooth=False)
    for p, q in (((33, 80), (39, 73)), ((46, 68), (54, 66)), ((60, 62), (67, 57))):
        s.line([p, q], 4, BAND, taper=False, smooth=False)
    for d in (-6, 6):
        s.line([(84 - d, 48), (84 + d, 60)], 5, BAND, taper=False, smooth=False)


def p_flow(a):
    pts = [(30, 98), (30, 32), (98, 32), (98, 94), (48, 94), (48, 50), (80, 50), (80, 76), (64, 76), (64, 66)]
    rod(a, pts, 7)


def p_friend(a):
    cutin(a, box(36, 28, 92, 100, 6), 4, CUT_HI)  # a villager: one brow, close eyes, a long nose, folded arms
    a.stroke([(44, 46), (84, 46)], 7, taper=False, smooth=False)
    for x in (51, 77):
        a.shape(disc(x, 56, 4.6), BAND).ink(2.6)
    cutin(a, box(57, 54, 71, 80, 4), 3.2, CUT)
    a.stroke([(50, 89), (64, 91), (78, 89)], 3.6, taper=False)


def p_guster(a):
    for x0, x1, y in ((28, 100, 34), (36, 94, 49), (44, 84, 64), (51, 77, 78), (58, 72, 91)):
        rod(a, [(x0, y), ((x0 + x1) / 2, y + (x1 - x0) / 18), (x1, y - 1)], 5, True)


def heart(f=1.0, dy=0):
    half = [(64, 46), (72, 34), (88, 32), (100, 44), (98, 62), (84, 82), (64, 100)]
    pts = path(half, [(128 - x, y) for x, y in half[::-1]])
    return [(64 + (x - 64) * f, 66 + (y - 66) * f + dy) for x, y in pts]


def p_heart(a):
    s = cutin(a, heart(), 4)
    s.paint(disc(46, 48, 7, ry=5), POT_HI, smooth=False)


def p_heartbreak(a):
    s = cutin(a, heart(), 4)
    for w, c in ((11, None), (6, POT)):
        s.line([(64, 36), (56, 54), (72, 66), (60, 80), (66, 104)], w, c, taper=False, smooth=False)


def p_howl(a):
    cutin(a, path([(24, 46), (36, 52), (46, 58)], [(46, 58), (70, 56)], [(70, 56), (74, 40)], [(74, 40), (77, 28)], [(77, 28), (85, 38)], [(85, 38), (93, 36)], [(93, 36), (94, 44)], [(94, 44), (107, 49)], [(107, 49), (105, 58)], [(105, 58), (92, 60)],
                  [(92, 60), (88, 76)], [(88, 76), (88, 100)], [(88, 100), (77, 100)], [(77, 100), (76, 80)], [(76, 80), (52, 80)], [(52, 80), (51, 100)], [(51, 100), (40, 100)], [(40, 100), (38, 72), (26, 58)], [(26, 58), (24, 46)]), 3.8, CUT_HI)
    a.shape(disc(88, 47, 2.8), INK)


def p_miner(a):
    rod(a, [(64, 50), (64, 100)], 7)
    cutin(a, path([(22, 66), (34, 42), (64, 30), (94, 42), (106, 66)], [(106, 66), (88, 54), (64, 49), (40, 54), (22, 66)]), 3.8, CUT_HI)


def p_mourner(a):
    cutin(a, path([(48, 52), (48, 100)], [(48, 100), (80, 100)], [(80, 100), (80, 52)], [(80, 52), (48, 52)]), 3.6)  # the warden: body, long arms, horns
    for m in (lambda x: x, lambda x: 128 - x):
        cutin(a, [(m(x), y) for x, y in ((46, 56), (34, 58), (30, 92), (41, 94))], 3.2)
        cutin(a, [(m(x), y) for x, y in ((48, 42), (30, 40), (26, 26), (38, 30), (48, 32))], 3.2, BAND)
    cutin(a, box(46, 30, 82, 56, 3), 3.6, CUT_HI)
    a.stroke([(54, 47), (74, 47)], 3.4, taper=False, smooth=False)
    a.shape(disc(64, 76, 8), BAND).ink(3)


def p_plenty(a):
    s = cutin(a, path([(26, 56), (30, 38), (42, 32)], [(42, 32), (86, 32)], [(86, 32), (98, 38), (102, 56)], [(102, 56), (102, 98)], [(102, 98), (26, 98)], [(26, 98), (26, 56)]), 4, CUT_HI)
    s.line([(26, 60), (102, 60)], 4, taper=False, smooth=False)
    for x in (40, 88):
        s.line([(x, 32), (x, 98)], 3.4, taper=False, smooth=False)
    cutin(a, box(55, 52, 73, 74, 3), 3.4, BAND)
    a.shape(disc(64, 62, 3), INK)


def p_prize(a):
    s = cutin(a, [(44, 34), (84, 34), (104, 54), (64, 100), (24, 54)], 4, CUT_HI)
    s.paint([(44, 34), (24, 54), (48, 54), (64, 34)], BAND, smooth=False)
    s.line([(24, 54), (104, 54)], 3, taper=False, smooth=False)
    s.line([(64, 34), (48, 54), (64, 100), (80, 54), (64, 34)], 3, taper=False, smooth=False)
    s.ink(4)


def p_scrape(a):
    rod(a, [(80, 34), (34, 98)], 7)
    cutin(a, path([(66, 38), (58, 28), (46, 24)], [(46, 24), (32, 40), (28, 62)], [(28, 62), (42, 60), (56, 64)], [(56, 64), (78, 52)], [(78, 52), (66, 38)]), 3.8, CUT_HI)
    a.stroke([(47, 29), (37, 43), (33, 57)], 2.6, BAND)


def p_sheaf(a):
    for x, top in ((44, 40), (64, 30), (84, 40)):
        a.stroke([(64 + (x - 64) * .35, 100), (64 + (x - 64) * .6, 72), (x, top)], 5, taper=False)
        for k in range(4):
            for d in (-1, 1):
                y = top + 2 + k * 9
                cx = x + (64 - x) * .012 * k * 9
                cutin(a, [(cx, y + 8), (cx + d * 10, y + 1), (cx + d * 9, y - 7), (cx, y)], 2.2, BAND)
    rod(a, [(52, 82), (76, 82)], 6)


def p_shelter(a):
    cutin(a, box(57, 62, 71, 100, 2), 3.6, CUT_HI)  # a tree
    cutin(a, path([(34, 68), (22, 56), (32, 44)], [(32, 44), (38, 30), (56, 30)], [(56, 30), (70, 22), (86, 32)], [(86, 32), (98, 40), (94, 48)], [(94, 48), (108, 58), (94, 69)], [(94, 69), (64, 74), (34, 68)]), 3.8)
    for x, y in ((46, 46), (72, 42), (62, 60), (86, 58)):
        a.stroke([(x - 6, y), (x, y - 4), (x + 6, y)], 3, BAND)


def p_skull(a):
    s = cutin(a, path([(40, 78), (30, 64), (32, 40), (64, 28), (96, 40), (98, 64), (88, 78)], [(88, 78), (86, 98)], [(86, 98), (42, 98)], [(42, 98), (40, 78)]), 4, BAND)
    for x in (49, 79):
        a.shape(disc(x, 58, 9.5, n=10), INK)
    a.shape([(64, 66), (70, 78), (58, 78)], INK)
    for x in (53, 64, 75):
        s.line([(x, 84), (x, 98)], 3, taper=False, smooth=False)


def p_snort(a):
    cutin(a, path([(24, 92), (22, 60), (40, 38), (70, 38)], [(70, 38), (86, 48)], [(86, 48), (108, 54), (109, 80)], [(109, 80), (84, 84)], [(84, 84), (82, 100)], [(82, 100), (70, 100)], [(70, 100), (69, 88)], [(69, 88), (44, 88)],
                  [(44, 88), (43, 100)], [(43, 100), (30, 100)], [(30, 100), (24, 92)]), 3.8, CUT_HI)  # the sniffer: shaggy back, big snout
    for x in (34, 48, 62):
        a.stroke([(x, 46), (x - 4, 56), (x + 1, 66)], 3, taper=True)
    cutin(a, box(94, 56, 110, 76, 5), 3, BAND)
    a.shape(disc(84, 62, 3.2), INK)


PATTERNS = {n[2:]: f for n, f in list(globals().items()) if n.startswith("p_")}


# ---------------------------------------------------------------- the list

def build():
    B = {}
    for n, kind in (("andesite", "flecks"), ("diorite", "flecks"), ("granite", "flecks"), ("tuff", "layers"), ("deepslate", "layers"), ("blackstone", "")):
        B[f"polished_{n}"] = lambda n=n, kind=kind: dressed(f"polished_{n}", kind)
    B["smooth_stone"] = lambda: dressed("smooth_stone")
    B["smooth_stone_slab_side"] = lambda: dressed("smooth_stone", halves=True)
    for n in ("quartz_block_side", "quartz_block_top", "quartz_block_bottom"):
        B[n] = lambda n=n: quartz_block(n)
    for f in ("side", "top"):
        B[f"quartz_pillar_{f}"] = lambda f=f: quartz_pillar(f)
        B[f"purpur_pillar_{f}"] = lambda f=f: purpur_pillar(f)
        B[f"basalt_{f}"] = lambda f=f: basalt(f)
        B[f"polished_basalt_{f}"] = lambda f=f: polished_basalt(f)
    for f in ("side", "top", "bottom"):
        B[f"reinforced_deepslate_{f}"] = lambda f=f: reinforced_deepslate(f)
        B[f"dried_kelp_{f}"] = lambda f=f: dried_kelp(f)
    B.update({"purpur_block": purpur_block, "dark_prismarine": dark_prismarine, "gilded_blackstone": gilded_blackstone, "crying_obsidian": crying_obsidian,
              "amethyst_block": amethyst, "budding_amethyst": lambda: amethyst(True), "smooth_basalt": smooth_basalt,
              "deepslate_tiles": lambda: tiles("deepslate_tiles"), "farmland": lambda: farmland(False), "farmland_moist": lambda: farmland(True),
              "snow": snow, "powder_snow": lambda: snow(True), "sandstone_top": sandstone_top, "glass_pane_top": glass_pane_top,
              "grass_block_snow": lambda: fringed(rgb("f8feff"), rgb("bfe0ea"), WHITE),
              "podzol_side": lambda: fringed(rgb("7a4a16"), rgb("54300c"), rgb("9a6424")),
              "mycelium_side": lambda: fringed(rgb("80707c"), rgb("5c4f5a"), rgb("a394a0")),
              "dirt_path_side": lambda: fringed(rgb("b98a45"), rgb("8a6229"), rgb("d8ac62"), gap=8),
              "sculk": lambda: specks("sculk", lambda p: p.sum(-1) > 150, 1.9),
              "sculk_vein": lambda: specks("sculk_vein", lambda p: p.sum(-1) > 260, 1.25),
              "dragon_egg": lambda: specks("dragon_egg", lambda p: p[..., 0] > p[..., 1] + 20, 2.4)})
    for n in ("stone_bricks", "deepslate_bricks", "deepslate_tiles", "nether_bricks", "polished_blackstone_bricks"):
        B[f"cracked_{n}"] = lambda n=n: cracked(f"cracked_{n}", n)
    for n, c in COPPER.items():
        B[n] = lambda n=n, c=c: cut_copper(n, c)
    for k in range(4):
        B[f"suspicious_sand_{k}"] = lambda k=k: suspicious("sand", k)
        B[f"suspicious_gravel_{k}"] = lambda k=k: suspicious("gravel", k)
    for n in ("bamboo_block_top", "stripped_bamboo_block_top"):
        B[n] = lambda n=n: bamboo_end(n)
    for n in ("brain", "bubble", "fire", "horn", "tube"):
        B[f"dead_{n}_coral_block"] = lambda n=n: dead_coral(n)
    for n in ("torch", "soul_torch", "copper_torch", "redstone_torch", "redstone_torch_off"):
        B[n] = lambda n=n: torch(n)
    for n, c in (("iron", "565f7c"), ("copper", "e0703f"), ("exposed_copper", "b97a66"), ("weathered_copper", "5fa278"), ("oxidized_copper", "3fa383")):
        B[f"{n}_chain"] = lambda n=n, c=c: chain(n, rgb(c))
    items = {f"block/{k}": v for k, v in B.items()}
    items["entity/decorated_pot/decorated_pot_side"] = pot_side
    for n in PATTERNS:
        items[f"entity/decorated_pot/{n}_pottery_pattern"] = lambda n=n: pot_side(n)
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    if not (args.install or args.out):
        ap.error("give --out DIR or --install")
    out = HERE / "hand_mobs" if args.install else Path(args.out)
    items = build()
    names = args.only.split(",") if args.only else list(items)
    for name in names:
        p = out / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        items[name]().convert("RGBA").save(p)
    print(len(names), "textures")


if __name__ == "__main__":
    main()
