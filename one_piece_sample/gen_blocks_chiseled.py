"""
gen_blocks_chiseled.py -- every chiseled block, carved with a One Piece motif that suits its stone.

The ink filter melted vanilla's small carvings into blobs. Here each block is a dressed slab in its own colour (the one
its bricks and polished slab have), a sunken field, and one raised emblem that reads from across a room:

  stone bricks  ship's helm          sandstone      Alabasta's falcon      copper (x4)   Franky's star in a cog
  deepslate     Poneglyph            red sandstone  Alabasta's jackal      quartz        Marine gull, scrolls on the end
  nether bricks horned skull         cinnabar       Wano blossom           tuff          Grand Line waves, a key on the end
  blackstone    tusked boar          sulfur         laughing sun           tuff bricks   anchor, compass rose on the end
  resin bricks  Mera Mera flame      soulshale      the Soul King          bookshelf     Ohara's books and Tree of Knowledge

chiseled_packed_ice keeps its snowflake (gen_blocks.py). The bookshelf's front is cut into six by the game's models
(u 0-6, 6-11, 11-16; v 0-8, 8-16), so its posts and boards sit on those cuts and are the same full and empty.
Nothing here reads pack/, and a re-render is byte-identical.

Run: python3 gen_blocks_chiseled.py --out DIR      # write somewhere to look at
     python3 gen_blocks_chiseled.py --install      # write hand_mobs/, which gen_op.py routes as hand-drawn
"""

import argparse
import math
import random
from pathlib import Path

from gen_blocks import canvas, hash_of, light, rr
from gen_blocks_more import blend, colours, lit, lump, panel, shade
from gen_items import INK, WHITE, curve, dark, disc, path, rgb

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------- the carving kit

def polar(cx, cy, r, deg):
    return cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg))


def flip(pts):
    return [(128 - x, y) for x, y in pts]


def both(pts):
    """A half outline drawn down the right side, closed with its mirror image."""
    return pts + flip(pts)[::-1]


class Stone:
    """One block's colours: the slab, the sunken field and the raised carving."""

    def __init__(self, name, like=None, b=None, lo=None, hi=None):
        B, L, H, _ = colours(like or name)
        self.name, self.b, self.lo, self.hi = name, b or B, lo or L, hi or H
        self.joint = dark(self.lo, .8)
        self.field = blend(self.b, dark(self.lo, .72), .72)
        self.up = blend(self.b, self.hi, .55)


def slab(c, r=6):
    """The dressed slab every block here is cut from, with the soft mottling the polished blocks have."""
    a, _ = canvas(fill=c.joint)
    p = panel(a, 4, 4, 124, 124, c.b, r=r, shift=5, hi=c.hi)
    q = random.Random(hash_of(c.name))
    for _ in range(7):
        p.paint(lump(q, q.uniform(14, 114), q.uniform(14, 114), q.uniform(7, 13), squash=.6), blend(c.b, q.choice((c.lo, c.hi)), .22), smooth=False)
    return a, p


def sink(a, c, pts, w=3.4, d=5):
    """A sunken field: its top left wall is in shadow and its lower right lip catches the light."""
    a.shape([(x + 1.8, y + 1.8) for x, y in pts], c.hi)
    s = a.shape(pts, c.field)
    lit(s, dark(c.field, .72), d)  # slid the other way, so the dark lands top left
    s.ink(w)
    return s


def raise_(a, c, pts, w=3.6, d=4, col=None, field=None, drop=3.5):
    """A raised carving: a drop shadow on the field, a lit edge, a shaded edge, an ink line."""
    if field:
        field.paint([(x + drop, y + drop) for x, y in pts], dark(c.field, .66), smooth=False)
    col = col or c.up
    s = a.shape(pts, col)
    shade(s, blend(col, c.lo, .65), d)
    lit(s, light(col, .35), 2)
    s.ink(w)
    return s


def cut(s, c, pts, w=3.6):
    """An incised line with a lit lower edge."""
    s.line([(x + 1.3, y + 1.5) for x, y in pts], w, light(c.up, .3), taper=False, smooth=False)
    s.line(pts, w, None, taper=False, smooth=False)


def framed(c, m=15, r=6):
    a, p = slab(c)
    return a, p, sink(a, c, rr(m, m, 128 - m, 128 - m, r))


# ---------------------------------------------------------------- the stones

def helm():
    """Vanilla's rings, with a ship's wheel's spokes and grips."""
    c = Stone("chiseled_stone_bricks", "stone_bricks")
    a, _, f = framed(c)
    for k in range(4):
        spoke = [polar(*polar(64, 64, r, 45 * k), s, 45 * k + 90) for r, s in
                 ((-45, 3.4), (-37, 4.8), (-30, 3), (30, 3), (37, 4.8), (45, 3.4), (45, -3.4), (37, -4.8), (30, -3), (-30, -3), (-37, -4.8), (-45, -3.4))]
        raise_(a, c, spoke, 3.2, 2.5, field=f)
    raise_(a, c, disc(64, 64, 32, n=36), 3.8, 3.5)
    inner = sink(a, c, disc(64, 64, 21, n=30), 3.4, 3.5)
    for k in range(4):
        ends = [polar(64, 64, r, 45 * k) for r in (-24, 24)]
        inner.line(ends, 6, taper=False, smooth=False)
        inner.line(ends, 2.8, c.up, taper=False, smooth=False)
    raise_(a, c, disc(64, 64, 9, n=20), 3.4, 3)
    return a.finish()


GLYPHS = (  # invented strokes on a 0-10 square; not letters of any script
    (((1, 1), (9, 1), (9, 6)), ((1, 5), (5, 5), (5, 9))), (((5, 0), (5, 10)), ((1, 3), (9, 3)), ((2, 7), (8, 7))),
    (((1, 9), (1, 1), (9, 1), (9, 9)), ((5, 5), (5, 9))), (((1, 1), (9, 1)), ((5, 1), (1, 9)), ((5, 5), (9, 9))),
    (((1, 1), (1, 9), (9, 9), (9, 4), (5, 4)),), (((5, 1), (9, 5), (5, 9), (1, 5), (5, 1)),),
    (((1, 2), (5, 2)), ((1, 5), (9, 5), (9, 9)), ((2, 9), (5, 9))), (((1, 1), (5, 5), (9, 1)), ((5, 5), (5, 10))),
    (((9, 1), (1, 1), (1, 5), (9, 5), (9, 9), (1, 9)),))


def poneglyph():
    c = Stone("chiseled_deepslate", "polished_deepslate")
    a, _, _ = framed(c, 13)
    p = raise_(a, c, rr(19, 19, 109, 109, 4), 3.4, 4, col=blend(c.b, c.hi, .3))
    ink = Stone("chiseled_deepslate", "polished_deepslate")
    ink.up = c.hi
    r = random.Random(4)
    order = [r.randrange(9) for _ in range(16)]
    for i, g in enumerate(order):
        if i and order[i - 1] == g:
            g = (g + 4) % 9
        x, y = 27.5 + (i % 4) * 20, 27.5 + (i // 4) * 20
        for st in GLYPHS[g]:
            cut(p, ink, [(x + u * 1.35, y + v * 1.35) for u, v in st], 3)
    return a.finish()


def skull_head(cy=64, w=26, jaw=13):
    return both(curve([(64, cy - 28), (64 + w * .7, cy - 24), (64 + w, cy - 6), (64 + w * .86, cy + 9), (64 + jaw + 2, cy + 13), (64 + jaw, cy + 27), (64, cy + 29)], closed=False))


def skull_face(a, s, cy, eye, w=26, lamp=None):
    for sx in (-1, 1):
        a.shape(disc(64 + sx * w * .45, cy - 3, w * .29, n=16, ry=w * .33), eye).ink(2.6)
        if lamp:
            a.shape(disc(64 + sx * w * .45, cy - 3, w * .13, n=10), lamp)
    s.paint([(64, cy + 5), (68, cy + 12), (60, cy + 12)], INK, smooth=False)
    for x in (-7, 0, 7):
        s.line([(64 + x, cy + 18), (64 + x, cy + 30)], 2.8, taper=False, smooth=False)


def horned_skull():
    c = Stone("chiseled_nether_bricks", "nether_bricks")
    c.up = rgb("7c3340")  # the bricks are near black, so the carving is brought up to be seen
    c.hi = blend(c.hi, rgb("8c3f4c"), .5)
    a, _, f = framed(c)
    horn = path([(80, 52), (104, 56), (107, 24)], [(107, 24), (98, 40), (74, 36)], [(74, 36), (80, 52)])
    for h in (horn, flip(horn)[::-1]):
        raise_(a, c, h, 3.6, 3, field=f)
    s = raise_(a, c, skull_head(70), 4, 5, field=f)
    skull_face(a, s, 70, rgb("22080e"), lamp=rgb("ff7a2a"))
    return a.finish()


def boar():
    """Vanilla's piglin snout, given Onigashima's brow and tusks."""
    c = Stone("chiseled_polished_blackstone", "polished_blackstone")
    c.up, c.hi = rgb("6d6480"), blend(c.hi, rgb("7a7090"), .5)
    a, _, f = framed(c)
    ear = path([(82, 40), (92, 22), (107, 27)], [(107, 27), (108, 46), (92, 56)], [(92, 56), (82, 40)])
    for e in (ear, flip(ear)[::-1]):
        raise_(a, c, e, 3.6, 3, field=f)
    s = raise_(a, c, both(curve([(64, 29), (84, 31), (97, 50), (95, 76), (82, 97), (64, 101)], closed=False)), 4, 5, field=f)
    for m in (lambda p: p, flip):
        a.shape(m([(71, 53), (89, 45), (88, 57), (74, 60)]), rgb("ff8a2c")).ink(3)
        s.line(m([(69, 51), (92, 41)]), 5, taper=False, smooth=False)
    n = raise_(a, c, rr(43, 65, 85, 88, 9), 3.8, 4, col=blend(c.up, c.hi, .5))
    for x in (55, 73):
        n.paint(disc(x, 76, 3.8, n=12, ry=5.4), INK, smooth=False)
    tusk = path([(84, 92), (98, 88), (96, 68)], [(96, 68), (89, 76), (80, 80)], [(80, 80), (84, 92)])
    for t in (tusk, flip(tusk)[::-1]):
        a.shape(t, rgb("e6dcc4")).ink(3.2)
    return a.finish()


def flame():
    c = Stone("chiseled_resin_bricks", "resin_bricks")
    a, _, f = framed(c)
    out = path([(62, 106), (24, 104), (28, 66)], [(28, 66), (32, 74), (38, 76)], [(38, 76), (34, 48), (62, 20)], [(62, 20), (62, 38), (76, 48)],
               [(76, 48), (82, 42), (82, 34)], [(82, 34), (102, 56), (100, 78)], [(100, 78), (98, 104), (62, 106)])
    raise_(a, c, out, 4.2, 5, col=rgb("ff8a14"), field=f)
    mid = path([(64, 101), (40, 100), (44, 76)], [(44, 76), (48, 84), (53, 84)], [(53, 84), (50, 66), (64, 50)], [(64, 50), (66, 64), (78, 70)],
               [(78, 70), (81, 66), (81, 62)], [(81, 62), (94, 98), (64, 101)])
    a.shape(mid, rgb("ffc22e")).ink(2.8, rgb("b03200"))
    a.shape(path([(65, 98), (50, 97), (64, 72)], [(64, 72), (82, 96), (65, 98)]), rgb("fff0a0"))
    return a.finish()


def blossom():
    c = Stone("chiseled_cinnabar", "cinnabar_bricks")
    c.up = rgb("f07a78")
    a, _, f = framed(c)
    a.shape(disc(64, 64, 45, n=48), blend(c.b, c.lo, .25)).ink(3.4)
    base = [(-5, -11), (-17, -27), (-13, -39), (-5, -42), (0, -35), (5, -42), (13, -39), (17, -27), (5, -11)]
    for k in range(5):
        t = math.radians(72 * k)
        petal = [(64 + x * math.cos(t) - y * math.sin(t), 65 + x * math.sin(t) + y * math.cos(t)) for x, y in base]
        s = raise_(a, c, petal, 3.6, 3)
        s.line([(64 + 13 * math.sin(t), 65 - 13 * math.cos(t)), (64 + 28 * math.sin(t), 65 - 28 * math.cos(t))], 2.8, rgb("9c1c22"), smooth=False)
    raise_(a, c, disc(64, 65, 9, n=18), 3.4, 3, col=rgb("ffd23a"))
    return a.finish()


def sun():
    c = Stone("chiseled_sulfur", "sulfur_bricks")
    c.up, c.field = rgb("f4e04a"), rgb("9c7420")
    a, _, f = framed(c)
    rays = []
    for k in range(12):
        rays += [polar(64, 64, 27, 30 * k - 11), polar(64, 64, 46 if k % 3 == 0 else 40, 30 * k), polar(64, 64, 27, 30 * k + 11)]
    raise_(a, c, rays, 3.8, 3.5, field=f)
    s = raise_(a, c, disc(64, 64, 25, n=32), 3.8, 4, col=rgb("fbeb6a"))
    for x in (54, 74):  # eyes shut with laughing
        s.line([(x - 6, 61), (x, 54), (x + 6, 61)], 3.6, taper=False)
    m = [(49, 67), (79, 67), (75, 77), (64, 82), (53, 77)]
    a.shape(m, WHITE).ink(3)
    s.line([(64, 67), (64, 81)], 2, taper=False, smooth=False)
    return a.finish()


# ---------------------------------------------------------------- Alabasta

def banded(name, sand, field):
    """Vanilla's layout: a carved field between two courses that run round the block."""
    c = Stone(name, sand)
    c.field, c.joint = rgb(field), dark(rgb(field), .72)
    a, _ = canvas(fill=c.joint)
    for y0, y1 in ((3, 21), (107, 125)):
        s = a.shape([(-9, y0), (137, y0), (137, y1), (-9, y1)], blend(c.b, c.hi, .5))
        s.paint([(-9, y0), (137, y0), (137, y0 + 3), (-9, y0 + 3)], light(c.hi, .4), smooth=False)
        s.paint([(-9, y1 - 4), (137, y1 - 4), (137, y1), (-9, y1)], blend(c.b, c.lo, .7), smooth=False)
        s.ink(3.4)
        for x in range(8, 128, 16):
            s.paint([(x - 4, y0 + 13), (x, y0 + 6), (x + 4, y0 + 13)], c.joint, smooth=False)
    f = a.shape([(-9, 24), (137, 24), (137, 104), (-9, 104)], c.field)
    f.paint([(-9, 24), (137, 24), (137, 29), (-9, 29)], dark(c.field, .74), smooth=False)
    f.ink(3.4)
    return a, c, f


def falcon():
    a, c, f = banded("chiseled_sandstone", "sandstone", "c79a50")
    c.up = rgb("fff0b8")
    c.lo = rgb("c08a3c")
    wing = [(68, 48), (88, 38), (121, 36), (119, 49), (111, 50), (111, 60), (101, 60), (101, 69), (90, 68), (88, 76), (70, 74)]
    for w, m in ((wing, lambda p: p), (flip(wing)[::-1], flip)):
        s = raise_(a, c, w, 3.6, 3.5, field=f)
        s.line(m([(74, 56), (92, 48), (114, 46)]), 2.8, c.lo, taper=False)
        for x0, x1 in ((108, 110), (98, 100), (86, 88)):
            s.line(m([(x0 - 3, 50), (x1, 66)]), 2.4, c.lo, taper=False, smooth=False)
    raise_(a, c, [(56, 78), (72, 78), (80, 100), (70, 96), (64, 101), (58, 96), (48, 100)], 3.4, 3, field=f)
    s = raise_(a, c, both(curve([(64, 33), (73, 36), (75, 46), (78, 60), (73, 78), (64, 84)], closed=False)), 3.8, 4)
    for y in (62, 70):
        s.line([(57, y), (64, y + 4), (71, y)], 2.4, c.lo, taper=False, smooth=False)
    for m in (lambda p: p, flip):
        s.line(m([(67, 43), (72, 41)]), 3.6, taper=False, smooth=False)
        s.line(m([(70, 43), (71, 51)]), 2.2, taper=False, smooth=False)
    a.shape([(59, 45), (69, 45), (64, 55)], rgb("e8952a")).ink(2.6)
    return a.finish()


def jackal():
    a, c, f = banded("chiseled_red_sandstone", "red_sandstone", "8f3f08")
    c.up = rgb("ffa548")
    c.lo = rgb("a84a08")
    for x in (12, 116):  # reeds either side fill the frieze
        raise_(a, c, rr(x - 5, 34, x + 5, 98, 4), 3, 2.5, field=f)
    for m in (lambda p: p, lambda p: flip(p)[::-1]):  # the striped headcloth
        s = raise_(a, c, m([(76, 52), (94, 66), (100, 99), (74, 99)]), 3.4, 3, col=rgb("2f5f8e"), field=f)
        for y in (70, 80, 90):
            s.line([(20, y), (108, y)], 3.4, rgb("ffd05a"), taper=False, smooth=False)
        s.ink(3.4)
        e = raise_(a, c, m([(69, 50), (74, 28), (81, 30), (88, 58)]), 3.4, 3, field=f)
        e.paint(m([(75, 50), (77, 36), (82, 53)]), c.lo, smooth=False)
    s = raise_(a, c, both([(64, 46), (78, 48), (86, 60), (78, 72), (74, 90), (69, 97), (64, 98)]), 3.8, 4)
    s.line([(64, 52), (64, 80)], 2.6, c.lo, taper=False, smooth=False)
    for m in (lambda p: p, flip):
        a.shape(m([(69, 64), (81, 58), (78, 67)]), WHITE).ink(2.8)
        s.line(m([(77, 72), (73, 78)]), 2.4, smooth=False)
    a.shape(both([(64, 84), (71, 84), (69, 90), (64, 93)]), INK)
    return a.finish()


# ---------------------------------------------------------------- copper

PATINA = {  # base, shade, light, star, patch colour (hand-picked from the pack's own copper blocks)
    "": ("ef7a48", "b84e24", "ffa678", "ffb184", None), "exposed_": ("c07c64", "8c5848", "dd9c84", "dba58c", "97905c"),
    "weathered_": ("5cb074", "3a7a54", "86cc94", "92d49c", "8f9c56"), "oxidized_": ("48c296", "2a8464", "7ce0ba", "92ecc8", None)}


def franky(age):
    b, lo, hi, star, patch = PATINA[age]
    c = Stone(f"{age}chiseled_copper", "copper_block", rgb(b), rgb(lo), rgb(hi))
    c.up = rgb(star)
    a, p = slab(c)
    q = random.Random(12)
    blotch = lambda s, n: [s.paint(lump(q, q.uniform(12, 116), q.uniform(12, 116), q.uniform(7, 14), squash=.7), rgb(patch), smooth=False) for _ in range(n)] if patch else None
    blotch(p, 20 if age == "exposed_" else 14)
    shade(p, c.lo, 5)
    lit(p, c.hi, 2.2)
    p.ink(3.4)
    for x, y in ((16, 16), (112, 16), (16, 112), (112, 112)):
        raise_(a, c, disc(x, y, 5, n=14), 2.8, 2)
    cog = []
    for k in range(10):
        cog += [polar(64, 64, r, 36 * k + d) for r, d in ((41, -12), (49, -8), (49, 8), (41, 12))]
    g = raise_(a, c, cog, 4, 4, col=c.b)
    blotch(g, 14 if age == "exposed_" else 9)
    g.ink(4)
    f = sink(a, c, disc(64, 64, 34, n=40), 3.6, 4)
    pts = [polar(64, 66, 32 if k % 2 == 0 else 14, -90 + 36 * k) for k in range(10)]
    s = raise_(a, c, pts, 3.8, 3.5, field=f)
    for k in range(5):  # a faceted star
        s.paint([(64, 66), pts[2 * k], pts[(2 * k + 1) % 10]], blend(c.up, c.lo, .4), smooth=False)
    s.ink(3.8)
    return a.finish()


# ---------------------------------------------------------------- quartz

def quartz_stone(name):
    c = Stone(name, "quartz_block_side")
    c.joint, c.field = blend(c.b, c.lo, .75), rgb("d5c8b2")
    c.lo, c.up, c.hi = rgb("c3b49c"), rgb("fffaf2"), WHITE
    return c


def gull():
    """The Marine gull over a line of sea."""
    c = quartz_stone("chiseled_quartz_block")
    a, _, f = framed(c)
    for y in (84, 97):
        w = [(x, y + 3.4 * math.sin(math.radians((x - 24) * 9))) for x in range(24, 105, 2)]
        f.line([(x, v + 2) for x, v in w], 5, WHITE, taper=False, smooth=False)
        f.line(w, 3.6, rgb("8a7a62"), taper=False, smooth=False)
    wing = path([(64, 48), (76, 24), (108, 34)], [(108, 34), (92, 38), (84, 56)], [(84, 56), (76, 66), (64, 72)])
    raise_(a, c, both(wing[:-1] if wing[-1] == wing[0] else wing), 4, 4, field=f)
    s = raise_(a, c, disc(64, 53, 12.5, n=24), 3.6, 3)
    for x in (59, 69):
        s.paint(disc(x, 49, 1.9, n=8, ry=2.6), INK, smooth=False)
    a.shape([(60, 54), (68, 54), (64, 66)], rgb("f0a83a")).ink(2.6)
    return a.finish()


def scrolls():
    """Vanilla's four spirals, one to a corner."""
    c = quartz_stone("chiseled_quartz_block_top")
    a, _ = canvas(fill=c.joint)
    for i in range(2):
        for j in range(2):
            x, y = i * 60 + 4, j * 60 + 4
            p = panel(a, x, y, x + 60, y + 60, c.b, r=5, shift=4, hi=WHITE)
            pts = [(12, 49), (12, 12), (48, 12), (48, 48), (24, 48), (24, 24), (36, 24), (36, 36)]
            pts = [(x + (60 - u if i else u), y + (60 - v if j else v)) for u, v in pts]
            p.line([(u + 1.8, v + 1.8) for u, v in pts], 5.4, WHITE, taper=False, smooth=False)
            p.line(pts, 5.4, rgb("8a7a62"), taper=False, smooth=False)
            p.line([(u + .8, v + .8) for u, v in pts], 2.4, rgb("c3b49c"), taper=False, smooth=False)
    return a.finish()


# ---------------------------------------------------------------- tuff

def tuff_stone(name):
    c = Stone(name, "polished_tuff")
    c.up = blend(c.hi, rgb("a9b8b2"), .6)
    return c


def course(a, c, y0, y1, teeth=0):
    """A course that runs off both sides, so a wall of these joins up. teeth: +1 hang down, -1 stand up."""
    s = a.shape([(-9, y0), (137, y0), (137, y1), (-9, y1)], blend(c.b, c.hi, .35))
    s.paint([(-9, y0), (137, y0), (137, y0 + 2.6), (-9, y0 + 2.6)], light(c.hi, .25), smooth=False)
    s.paint([(-9, y1 - 3.4), (137, y1 - 3.4), (137, y1), (-9, y1)], blend(c.b, c.lo, .8), smooth=False)
    s.ink(3.2)
    if teeth:
        for x in range(8, 128, 16):
            t = rr(x - 5, y1 - 1, x + 5, y1 + 8, 2) if teeth > 0 else rr(x - 5, y0 - 8, x + 5, y0 + 1, 2)
            raise_(a, c, t, 2.8, 2, col=c.b)


def waves():
    """Two curling breakers to a block; the sea runs on into the next one."""
    c = tuff_stone("chiseled_tuff")
    a, f = canvas(fill=c.field)
    f.paint([(0, 0), (128, 0), (128, 24), (0, 24)], dark(c.field, .72), smooth=False)
    outer = curve([(-6, 114), (-3, 92), (6, 70), (20, 51), (38, 42), (54, 47), (60, 61), (53, 73), (43, 71), (43, 62)], closed=False)
    inner = curve([(43, 62), (48, 58), (42, 53), (33, 60), (31, 76), (40, 91), (56, 97), (72, 98)], closed=False)
    for k in (-1, 0, 1, 2):
        m = lambda pts, k=k: [(x + 64 * k, y) for x, y in pts]
        s = raise_(a, c, m(outer + inner + [(72, 114)]), 3.8, 0, field=f)
        s.line(m([(7, 104), (11, 80), (22, 63), (36, 52)]), 3, c.lo)
        s.line(m([(18, 106), (20, 88), (25, 74)]), 3, c.lo)
    course(a, c, 3, 17)
    course(a, c, 104, 125)
    for x in range(0, 129, 32):
        a.stroke([(x, 109), (x, 119)], 2.8, c.lo, taper=False, smooth=False)
    return a.finish()


def tuff_key():
    c = tuff_stone("chiseled_tuff_top")
    a, _, f = framed(c, 14)
    pts = [(28, 100), (28, 28), (100, 28), (100, 100), (46, 100), (46, 46), (82, 46), (82, 82), (64, 82), (64, 64)]
    f.line([(x + 3, y + 3) for x, y in pts], 12, dark(c.field, .66), taper=False, smooth=False)
    f.line(pts, 12, taper=False, smooth=False)
    f.line(pts, 7, blend(c.up, c.lo, .5), taper=False, smooth=False)
    f.line([(x - .9, y - .9) for x, y in pts], 4.6, c.up, taper=False, smooth=False)
    f.ink(3.4)
    return a.finish()


def anchor_wall():
    c = tuff_stone("chiseled_tuff_bricks")
    a, _ = canvas(fill=c.field)
    course(a, c, 3, 15, 1)
    course(a, c, 113, 125, -1)
    p = panel(a, 4, 26, 124, 102, c.b, r=5, shift=4, hi=c.hi)
    f = sink(a, c, rr(12, 33, 116, 95, 4), 3.2, 4)
    for x in (22, 106):
        raise_(a, c, disc(x, 64, 5.5, n=4), 2.8, 2, field=f)
    fluke = path([(64, 80), (82, 80), (85, 64)], [(85, 64), (79, 67), (76, 66)], [(76, 66), (86, 54), (96, 68)], [(96, 68), (92, 69), (91, 67)], [(91, 67), (89, 91), (64, 92)])
    raise_(a, c, both(fluke), 3.4, 3, field=f)
    raise_(a, c, rr(60, 48, 68, 88, 2), 3.2, 2.5)
    raise_(a, c, rr(48, 50, 80, 57, 3), 3.2, 2.5)
    raise_(a, c, disc(64, 42, 7, n=18), 3, 2)
    a.shape(disc(64, 42, 2.8, n=12), c.field).ink(2)
    return a.finish()


def rose():
    c = tuff_stone("chiseled_tuff_bricks_top")
    a, _, f = framed(c)
    raise_(a, c, disc(64, 64, 34, n=40), 3.4, 3, col=c.b, field=f)
    sink(a, c, disc(64, 64, 26, n=36), 3, 3)
    for long, off, w in ((30, 45, 7), (45, 0, 9)):
        for k in range(4):
            t = off + 90 * k
            tip, l, r = polar(64, 64, long, t), polar(64, 64, w, t - 45), polar(64, 64, w, t + 45)
            a.shape([(64, 64), l, tip], c.up)
            a.shape([(64, 64), r, tip], blend(c.up, c.lo, .7))
            a.outline([(64, 64), l, tip, r], 3)
    raise_(a, c, disc(64, 64, 5, n=14), 2.8, 2)
    return a.finish()


# ---------------------------------------------------------------- soulshale

def soul_king():
    """Vanilla's carved face, as the Soul King: a skull under a great round afro, soul fire in its eyes."""
    c = Stone("chiseled_soulshale", None, rgb("216860"), rgb("0b3a3c"), rgb("3f8a80"))
    c.up = rgb("7fc4b4")
    a, _, f = framed(c)
    hair = [polar(64, 51, 34 + (4 if k % 2 else 0), 360 / 22 * k) for k in range(22)]
    hair = [(64 + (x - 64) * 1.12, y) for x, y in hair]
    h = raise_(a, c, curve(hair), 4, 5, col=rgb("154c4a"), field=f)
    q = random.Random(9)
    for _ in range(13):  # curls
        x, y = q.uniform(32, 96), q.uniform(20, 54)
        h.line([(x - 4, y + 2), (x, y - 3), (x + 4, y + 1)], 2.6, rgb("2f857a"), taper=False)
    s = raise_(a, c, skull_head(76, 22, 12), 3.8, 4)
    skull_face(a, s, 76, rgb("06313f"), 22, lamp=rgb("8cf6e4"))
    s.line([(70, 50), (74, 56), (71, 61), (75, 66)], 2.4, taper=False, smooth=False)  # the crack in his skull
    return a.finish()


# ---------------------------------------------------------------- Ohara's bookshelf

OAK, OAK_LO, OAK_HI = rgb("e0913f"), rgb("a85f22"), rgb("f6b566")  # the pack's oak planks and bookshelf
SLOTS = [(8, 45), (51, 85), (91, 120)]
ROWS = [(8, 58), (70, 120)]
BOOKS = [("2a9d8f", "gull"), ("5a9e3a", "x"), ("8648c8", "swirl"), ("d8435a", "sun"), ("b8642a", "x2"), ("3068c0", "swirl2")]


def shelf(full):
    a, s = canvas(fill=OAK)
    for y in (0, 64):
        s.paint([(0, y), (128, y), (128, y + 3), (0, y + 3)], OAK_HI, smooth=False)
    s.paint([(0, 125), (128, 125), (128, 128), (0, 128)], OAK_LO, smooth=False)
    for x, y, ln in ((14, 4.5, 30), (70, 4.6, 34), (20, 64.4, 26), (84, 64.2, 24), (34, 123.6, 30), (92, 123.4, 20)):
        s.line([(x, y), (x + ln, y)], 1.8, OAK_LO)
    for j, (y0, y1) in enumerate(ROWS):
        for i, (x0, x1) in enumerate(SLOTS):
            h = a.shape(rr(x0, y0, x1, y1, 3), rgb("5a3416"))
            lit(h, rgb("2e180a"), 8)
            h.paint([(x0, y1 - 5), (x1, y1 - 5), (x1, y1), (x0, y1)], rgb("7d4c22"), smooth=False)
            if full:
                book(a, h, j * 3 + i, x0, y0, x1, y1)
            h.ink(3.6)
    return a.finish()


def book(a, h, k, x0, y0, x1, y1):
    """One fat volume to a slot, with a thin one beside it where there is room."""
    col, mark = BOOKS[k]
    col, gold = rgb(col), rgb("ffd05a")
    wide = min(25, x1 - x0 - 4)
    bx = x0 + 3 if k % 2 == 0 else x1 - 3 - wide
    room = (x1 - x0) - wide - 6
    if room > 5:
        tx = bx + wide if k % 2 == 0 else x0 + 2
        t = h.art.shape(rr(tx, y0 + 13, tx + room + 1, y1 - 1, 1.5), rgb("f0e2c0") if k % 3 else rgb("c23a34"))
        t.ink(2.6)
    b = a.shape(rr(bx, y0 + 5, bx + wide, y1 - 1, 3), col)
    b.paint([(bx, y0), (bx + 6, y0), (bx + 6, y1), (bx, y1)], light(col, .35), smooth=False)
    b.paint([(bx + wide - 5, y0), (bx + wide, y0), (bx + wide, y1), (bx + wide - 5, y1)], dark(col, .7), smooth=False)
    for y in (y0 + 12, y1 - 9):
        b.paint([(bx, y), (bx + wide, y), (bx + wide, y + 4), (bx, y + 4)], gold, smooth=False)
        for v in (y, y + 4):
            b.line([(bx, v), (bx + wide, v)], 1.6, taper=False, smooth=False)
    b.ink(3)
    cx, cy = bx + wide / 2, (y0 + y1) / 2 + 3.5
    if mark == "gull":
        b.line([(cx - 8, cy - 2), (cx - 4, cy - 5), (cx, cy + 2), (cx + 4, cy - 5), (cx + 8, cy - 2)], 3, gold, taper=False)
    elif mark.startswith("x"):
        for d in (-1, 1):
            b.line([(cx - 6, cy - 6 * d), (cx + 6, cy + 6 * d)], 3.2, gold, taper=False, smooth=False)
    elif mark == "sun":
        b.paint(disc(cx, cy, 7, n=16), gold, smooth=False)
        b.paint(disc(cx, cy, 3, n=10), col, smooth=False)
    else:
        b.line([polar(cx, cy, 1 + 7 * i / 20, 26 * i) for i in range(21)], 2.8, gold, taper=False, smooth=False)


def timber(name):
    c = Stone(name, "oak_planks", OAK, OAK_LO, OAK_HI)
    c.field, c.up, c.joint = rgb("b56a2a"), rgb("f3ab58"), rgb("8a4a18")
    return c


def grain(p, name, n=7):
    r = random.Random(hash_of(name))
    for _ in range(n):
        x, y, ln = r.uniform(12, 80), r.uniform(12, 116), r.uniform(18, 34)
        p.line([(x, y), (x + ln / 2, y + 1), (x + ln, y)], 2, OAK_LO)


def tree_side():
    """Ohara's Tree of Knowledge carved in the shelf's side."""
    c = timber("chiseled_bookshelf_side")
    a, p = canvas(fill=OAK)
    grain(p, c.name)
    p = a.shape(rr(3, 3, 125, 125, 4), OAK)
    shade(p, OAK_LO, 4)
    lit(p, OAK_HI, 2.4)
    p.ink(3.4)
    f = sink(a, c, rr(16, 16, 112, 112, 6))
    trunk = both(path([(64, 48), (72, 48)], [(72, 48), (70, 84), (96, 103)], [(96, 103), (80, 103), (74, 99)], [(74, 99), (72, 105), (64, 105)]))
    s = raise_(a, c, trunk, 3.6, 3, field=f)
    for x in (60, 68):
        s.line([(x, 70), (x + (x - 64) * .3, 84), (x + (x - 64) * 1.4, 97)], 2.4, OAK_LO)
    puffs = [(38, 58, 13), (90, 58, 13), (44, 42, 15), (84, 42, 15), (64, 34, 16), (64, 54, 15)]
    for x, y, r in puffs:
        f.paint(disc(x + 3.5, y + 3.5, r, n=24), dark(c.field, .66), smooth=False)
    for x, y, r in puffs:
        raise_(a, c, disc(x, y, r, n=24), 3.4, 3.5)
    for x, y in ((40, 40), (62, 30), (84, 40), (62, 52), (36, 57), (90, 57)):
        a.stroke([(x - 5, y + 2), (x, y - 3), (x + 5, y + 2)], 2.4, OAK_LO, taper=False)
    for x, y in ((9.5, 9.5), (118.5, 9.5), (9.5, 118.5), (118.5, 118.5)):
        a.shape(disc(x, y, 2.6, n=10), rgb("fff0d0")).ink(1.8)
    return a.finish()


def shelf_top():
    """Four fielded boards pegged into a frame, vanilla's layout."""
    c = timber("chiseled_bookshelf_top")
    a, p = canvas(fill=OAK)
    p = a.shape(rr(3, 3, 125, 125, 4), OAK)
    grain(p, c.name)
    shade(p, OAK_LO, 4)
    lit(p, OAK_HI, 2.4)
    p.ink(3.4)
    for i in range(2):
        for j in range(2):
            x, y = 13 + 54 * i, 13 + 54 * j
            f = sink(a, c, rr(x, y, x + 48, y + 48, 4), 3.2, 4)
            q = raise_(a, c, rr(x + 9, y + 9, x + 39, y + 39, 3), 3, 3.5, field=f)
            for k, v in enumerate((18, 25, 32)):
                q.line([(x + 14 + 3 * k, y + v), (x + 24, y + v + 1), (x + 34 - 2 * k, y + v)], 2, OAK_LO)
    for x, y in ((64, 64), (64, 8), (64, 120), (8, 64), (120, 64)):
        a.shape(disc(x, y, 2.6, n=10), rgb("fff0d0")).ink(1.8)
    return a.finish()


# ---------------------------------------------------------------- the list

def build():
    B = {"chiseled_stone_bricks": helm, "chiseled_deepslate": poneglyph, "chiseled_nether_bricks": horned_skull, "chiseled_polished_blackstone": boar,
         "chiseled_resin_bricks": flame, "chiseled_cinnabar": blossom, "chiseled_sulfur": sun, "chiseled_sandstone": falcon, "chiseled_red_sandstone": jackal,
         "chiseled_quartz_block": gull, "chiseled_quartz_block_top": scrolls, "chiseled_tuff": waves, "chiseled_tuff_top": tuff_key,
         "chiseled_tuff_bricks": anchor_wall, "chiseled_tuff_bricks_top": rose, "chiseled_soulshale": soul_king,
         "chiseled_bookshelf_empty": lambda: shelf(False), "chiseled_bookshelf_occupied": lambda: shelf(True),
         "chiseled_bookshelf_side": tree_side, "chiseled_bookshelf_top": shelf_top}
    for age in PATINA:
        B[f"{age}chiseled_copper"] = lambda age=age: franky(age)
    return {f"block/{k}": v for k, v in B.items()}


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
