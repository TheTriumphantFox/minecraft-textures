"""
gen_items_more.py -- the second batch of drawn items: colour sets, wood sets, spawn eggs, maps, discs, clocks, compasses
and the one-off items. Uses the drawing kit in gen_items.py, which merges this list into its own.

Left on the ink filter on purpose: spyglass_model, whose pixels are mapped onto a 3D model by UV.
"""

import math
import random

from PIL import Image

from gen_items import (CLEAR, GREY_INK, INK, LEATHER, MAT, WHITE, WOOD, Art, Shape, arrow_on, axis, bucket, curve, dark, disc,
                       grey, path, rgb, ribbon, sparkle, sym)


def light(c, f=.45):
    return tuple(int(v + (255 - v) * f) for v in c[:3]) + (255,)


def over(*images):
    out = images[0].copy()
    for im in images[1:]:
        out.alpha_composite(im)
    return out


DYES = {"white": "f4f4f4", "orange": "f9801d", "magenta": "c74ebd", "light_blue": "3ab3da", "yellow": "fed83d", "lime": "80c71f",
        "pink": "f38baa", "gray": "5a6268", "light_gray": "a4a49e", "cyan": "169c9c", "purple": "8932b8", "blue": "3c44aa",
        "brown": "835432", "green": "5e7c16", "red": "b02e26", "black": "2e2e36"}


# ---------------------------------------------------------------- colour sets

def bundle(col):
    a = Art()
    lo, hi = dark(col), light(col)
    for pts in ([(50, 26), (34, 6), (56, 12), (64, 22)], [(78, 26), (94, 6), (72, 12), (64, 22)]):
        a.blob(pts, col, lo, 2).ink(4)
    s = a.blob([(50, 30), (78, 30), (86, 44), (112, 68), (116, 100), (94, 120), (34, 120), (12, 100), (16, 68), (42, 44)], col, lo, 10)
    s.paint(curve([(30, 72), (42, 58), (50, 58), (42, 72), (34, 92), (26, 86)]), hi, smooth=False)
    s.line([(60, 48), (64, 72)], 2.6).line([(74, 50), (84, 72)], 2.6)
    s.line([(44, 112), (64, 116), (86, 112)], 2.4, taper=True)
    s.hatch(92, 106, -.8, 16, 3, gap=5).ink(6)
    tie = a.blob([(44, 26), (84, 26), (86, 38), (42, 38)], rgb("e8b13a"), shift=2)
    tie.ink(4)
    return a.finish()


def bundle_back(col):
    a = Art()
    s = a.shape(disc(64, 56, 58, n=26, ry=20), dark(col, .55))
    s.paint(disc(64, 40, 58, n=26, ry=16), dark(col, .4), smooth=False).ink(5.5)
    return a.finish()


def bundle_front(col):
    a = Art()
    lo, hi = dark(col), light(col)
    s = a.shape(path([(4, 58), (32, 70), (64, 74), (96, 70), (124, 58)], [(124, 58), (120, 96), (104, 122)], [(104, 122), (24, 122)], [(24, 122), (8, 96), (4, 58)]), col)
    s.cel(lo, 9)
    s.line([(10, 66), (64, 82), (118, 66)], 3, hi)
    s.paint(curve([(18, 84), (28, 82), (32, 104), (24, 108)]), hi, smooth=False)
    s.hatch(90, 112, -.8, 15, 3, gap=5).ink(5.5)
    return a.finish()


def candle(col):
    a = Art()
    lo, hi = dark(col), light(col)
    a.stroke([(64, 28), (66, 18), (62, 8)], 4.5, taper=False)
    s = a.shape(path([(44, 30), (64, 24), (84, 30)], [(84, 30), (86, 122)], [(86, 122), (42, 122)], [(42, 122), (44, 30)]), col)
    s.cel(lo, 8)
    s.paint(curve([(50, 40), (56, 38), (56, 92), (50, 96)]), hi, smooth=False)
    s.line([(44, 38), (64, 44), (84, 38)], 2.6)
    s.ink(5.5)
    d = a.blob([(70, 36), (84, 36), (88, 66), (80, 72), (72, 62)], col, shift=2)
    d.ink(3.2)
    return a.finish()


def cushion(col):
    a = Art()
    lo, hi = dark(col), light(col)
    s = a.blob([(4, 56), (24, 36), (64, 30), (104, 36), (124, 56), (112, 88), (64, 100), (16, 88)], col, lo, 9)
    s.paint(curve([(22, 54), (40, 44), (66, 40), (58, 50), (34, 60)]), hi, smooth=False)
    for (p, q) in (((64, 48), (56, 62)), ((64, 48), (76, 62)), ((64, 48), (40, 56)), ((64, 48), (92, 54))):
        s.line([p, q], 2.4)
    s.paint(disc(64, 50, 5, n=9), rgb("e8b13a"), smooth=False)
    s.ink(6)
    for x, y in ((4, 58), (124, 58)):
        t = a.blob(disc(x if x > 60 else x + 3, y, 6, n=8), rgb("e8b13a"), shift=2)
        t.ink(3)
    return a.finish()


def dye(col, seed):
    a = Art()
    d = a.blob(sym([(64, 84), (118, 84), (104, 110), (64, 118)]), rgb("a86d30"), rgb("6d4218"), 6)
    d.ink(5.5)
    s = a.blob([(8, 88), (28, 60), (48, 26), (72, 20), (92, 48), (120, 88)], col, dark(col), 8)
    s.paint(curve([(36, 62), (48, 38), (58, 34), (50, 56), (42, 72)]), light(col), smooth=False).ink(5.5)
    r = random.Random(seed)
    for x, y in ((14, 74), (112, 72), (30, 42), (96, 34)):
        g = a.blob(disc(x + r.uniform(-2, 2), y + r.uniform(-2, 2), 6, n=8), col, shift=2)
        g.ink(3)
    return a.finish()


def harness(col):
    a = Art()
    box = a.blob([(8, 66), (20, 34), (64, 22), (108, 34), (120, 66), (112, 106), (64, 118), (16, 106)], rgb("a86d30"), rgb("6d4218"), 8)
    for y in (46, 60, 74):
        box.line([(10, y), (64, y + 8), (118, y)], 2.4)
    band = box.paint([(0, 82), (64, 94), (128, 82), (128, 104), (64, 114), (0, 104)], col, smooth=False)
    band.line([(8, 84), (64, 96), (120, 84)], 2.4).line([(16, 104), (64, 112), (112, 104)], 2.4)
    box.ink(6)
    for x in (38, 90):
        g = a.shape(disc(x, 46, 15, n=16), rgb("7ec8e8"))
        g.paint(disc(x + 4, 50, 10, n=10), rgb("4a9ac8"), smooth=False).gloss(x - 7, 44, 8, -.8, 3.4, WHITE, False).ink(5)
    a.stroke([(52, 46), (76, 46)], 5, taper=False)
    return a.finish()


# ---------------------------------------------------------------- wood sets

WOODS = {
    "oak": ("b8945f", "7f6236", "d8bb85"), "spruce": ("7a5636", "4c331c", "a07a52"), "birch": ("e0d6a8", "b0a378", "f6f0cc"),
    "jungle": ("b98a60", "85603c", "d8ad84"), "acacia": ("c46a3a", "8f4522", "e49460"), "dark_oak": ("54381c", "33200e", "7a5a34"),
    "mangrove": ("8a3a36", "5e2220", "ad5e58"), "cherry": ("f0c4bc", "c8908c", "fde0da"), "pale_oak": ("e8e0d6", "bab0a2", "f8f4ee"),
    "poplar": ("c8b98a", "97885c", "e4d8ae"), "bamboo": ("e0c85a", "ad9430", "f6e88c"), "crimson": ("7e3a58", "54213a", "a45f7e"),
    "warped": ("2f8a84", "1a5c58", "5ab8ae"),
}
COPPER = {"": ("e8814f", "b0532b", "ffc39a"), "exposed_": ("b98a6c", "85604a", "d8b49a"),
          "weathered_": ("6dae8a", "437c60", "9ed4b4"), "oxidized_": ("4fc0a0", "2c8a70", "90e6cc")}


def pal(t):
    return tuple(rgb(h) for h in t)


def boat(wood, chest=False, raft=False):
    base, lo, hi = pal(WOODS[wood])
    a = Art()
    oar = a.shape(ribbon([(84, 8), (72, 40), (60, 76)], 3.4), rgb("c98a3f"))
    oar.ink(4)
    a.blob([(78, 4), (92, 0), (98, 10), (88, 18)], rgb("c98a3f"), shift=2).ink(3.6)
    if chest:
        c = a.blob([(40, 34), (88, 34), (92, 70), (36, 70)], rgb("c98a3f"), rgb("8a5a24"), 4)
        c.paint([(30, 50), (98, 50), (98, 54), (30, 54)], INK, smooth=False)
        c.paint(disc(64, 54, 5, n=8), rgb("f2b632"), smooth=False).ink(5)
    if raft:
        s = a.shape([(4, 72), (124, 58), (124, 88), (4, 106)], base)
        s.cel(lo, 6)
        for t in (0, 1, 2, 3, 4):
            s.line([(26 + t * 22, 66 - t * 2), (26 + t * 22, 104 - t * 2)], 2.8, smooth=False)
        s.line([(10, 80), (120, 68)], 3, hi).ink(6)
    else:
        s = a.shape(path([(4, 56), (34, 66), (64, 68), (94, 66), (124, 54)], [(124, 54), (118, 86), (96, 114)], [(96, 114), (32, 114)], [(32, 114), (10, 86), (4, 56)]), base)
        s.cel(lo, 9)
        s.line([(10, 70), (64, 84), (118, 68)], 3)
        s.line([(16, 88), (64, 100), (112, 86)], 2.6)
        s.line([(10, 62), (64, 76), (118, 60)], 3, hi)
        s.hatch(84, 110, -.5, 16, 3, gap=5).ink(6)
    return a.finish()


def door(base, lo, hi, window=True, handle=rgb("f2b632"), metal=False):
    a = Art()
    s = a.shape([(30, 4), (98, 4), (98, 124), (30, 124)], base)
    s.cel(lo, 6)
    for t in (0, 1):
        s.paint([(38, 62 + t * 28), (90, 62 + t * 28), (90, 84 + t * 28), (38, 84 + t * 28)], lo, smooth=False)
        s.paint([(42, 66 + t * 28), (86, 66 + t * 28), (86, 80 + t * 28), (42, 80 + t * 28)], hi, smooth=False)
    if window:
        s.paint([(38, 12), (90, 12), (90, 54), (38, 54)], rgb("15110f"), smooth=False)
        s.paint([(42, 16), (86, 16), (86, 50), (42, 50)], rgb("bde4f4"), smooth=False)
        s.line([(64, 16), (64, 50)], 3, taper=False, smooth=False).line([(42, 33), (86, 33)], 3, taper=False, smooth=False)
        s.line([(48, 30), (58, 20)], 3, WHITE)
    else:
        s.paint([(38, 12), (90, 12), (90, 54), (38, 54)], lo, smooth=False)
        s.paint([(42, 16), (86, 16), (86, 50), (42, 50)], hi, smooth=False)
    if metal:
        for x, y in ((36, 10), (92, 10), (36, 118), (92, 118)):
            s.paint(disc(x, y, 2.6, n=8), INK, smooth=False)
    else:
        s.line([(52, 66), (56, 80)], 2).line([(70, 94), (76, 108)], 2)
    s.paint(disc(90, 62, 5, n=9), handle, smooth=False)
    s.ink(6)
    return a.finish()


def sign(wood):
    base, lo, hi = pal(WOODS[wood])
    a = Art()
    p = a.shape([(56, 70), (72, 70), (72, 124), (56, 124)], lo)
    p.line([(62, 80), (62, 116)], 2.2).ink(5)
    s = a.blob([(6, 16), (64, 12), (122, 16), (122, 68), (64, 72), (6, 68)], base, lo, 6)
    s.line([(18, 28), (64, 26), (110, 28)], 2.6).line([(18, 42), (64, 40), (110, 42)], 2.6).line([(30, 56), (64, 54), (98, 56)], 2.6)
    s.paint(curve([(14, 22), (40, 20), (40, 24), (14, 26)]), hi, smooth=False)
    s.ink(6)
    return a.finish()


def hanging_sign(wood):
    base, lo, hi = pal(WOODS[wood])
    a = Art()
    for x in (28, 100):
        a.stroke([(x, 8), (x, 40)], 6, taper=False, smooth=False)
        a.stroke([(x, 8), (x, 40)], 2.6, rgb("aab0ba"), taper=False, smooth=False)
    bar = a.blob([(8, 6), (120, 6), (120, 22), (8, 22)], rgb("6d4218"), shift=3)
    bar.ink(5)
    s = a.blob([(12, 42), (64, 38), (116, 42), (116, 118), (64, 122), (12, 118)], base, lo, 6)
    s.line([(24, 58), (64, 56), (104, 58)], 2.6).line([(24, 74), (64, 72), (104, 74)], 2.6).line([(36, 90), (64, 88), (92, 90)], 2.6)
    s.paint(curve([(20, 48), (48, 46), (48, 50), (20, 52)]), hi, smooth=False)
    s.ink(6)
    return a.finish()


def chain(base, lo, hi):
    a = Art()
    for i, y in enumerate((14, 42, 70, 98)):
        wide = i % 2 == 0
        r, ry = (15, 17) if wide else (6, 17)
        s = a.shape(disc(64, y + 8, r, n=18, ry=ry), base)
        s.cel(lo, 3)
        if wide:
            s.paint(disc(64, y + 8, 7, n=12, ry=9), CLEAR, smooth=False)
        a.outline(disc(64, y + 8, r, n=18, ry=ry), 4)
        if wide:
            a.outline(disc(64, y + 8, 7, n=12, ry=9), 2.6)
        else:
            s.line([(62, y - 2), (62, y + 16)], 2, hi)
    return a.finish()


def lantern(base, lo, flame, glow):
    a = Art()
    a.stroke([(50, 18), (64, 4), (78, 18)], 7, taper=False)
    a.stroke([(50, 18), (64, 4), (78, 18)], 3, lo, taper=False)
    top = a.blob([(40, 18), (88, 18), (98, 36), (30, 36)], base, lo, 3)
    top.ink(5)
    g = a.shape([(38, 36), (90, 36), (90, 96), (38, 96)], glow)
    g.paint(curve([(64, 44), (78, 62), (78, 84), (64, 92), (50, 84), (50, 62)]), flame)
    g.paint(curve([(64, 60), (70, 72), (70, 84), (64, 88), (58, 84), (58, 72)]), WHITE)
    g.line([(52, 36), (52, 96)], 3, smooth=False, taper=False).line([(76, 36), (76, 96)], 3, smooth=False, taper=False).ink(5)
    bot = a.blob([(30, 96), (98, 96), (92, 118), (36, 118)], base, lo, 4)
    bot.ink(5)
    return a.finish()


# ---------------------------------------------------------------- glyphs: strokes in a 40..88 box, shared by sherds, templates and patterns

G = {
    "angler": [[(44, 50), (64, 44), (82, 52), (64, 62), (44, 50)], [(82, 52), (92, 44)], [(82, 52), (92, 60)], [(54, 70), (64, 82), (74, 70)]],
    "archer": [[(46, 42), (70, 54), (46, 88)], [(46, 42), (46, 88)], [(38, 64), (90, 64)], [(84, 58), (90, 64), (84, 70)]],
    "arms_up": [[(64, 56), (64, 88)], [(44, 44), (64, 62), (84, 44)], [(50, 88), (64, 76), (78, 88)]],
    "blade": [[(52, 88), (82, 42)], [(44, 70), (66, 84)], [(46, 96), (52, 88)]],
    "brewer": [[(52, 46), (76, 46)], [(58, 46), (58, 60), (46, 86), (82, 86), (70, 60), (70, 46)], [(52, 74), (76, 74)]],
    "burn": [[(50, 88), (42, 66), (56, 54), (60, 40), (72, 56), (84, 66), (78, 88), (50, 88)], [(60, 88), (56, 74), (66, 66), (72, 88)]],
    "danger": [[(64, 40), (90, 86), (38, 86), (64, 40)], [(64, 56), (64, 72)], [(64, 78), (64, 80)]],
    "explorer": [[(64, 40), (70, 60), (90, 64), (70, 70), (64, 90), (58, 70), (38, 64), (58, 60), (64, 40)]],
    "flow": [[(44, 64), (54, 48), (72, 48), (82, 62), (70, 78), (56, 70), (62, 60), (70, 62)]],
    "friend": [[(52, 62), (52, 48)], [(76, 62), (76, 48)], [(42, 72), (56, 88), (72, 88), (86, 72)]],
    "guster": [[(42, 52), (66, 50), (82, 54), (72, 62), (60, 58)], [(42, 66), (70, 66), (88, 72), (76, 80), (64, 74)], [(48, 82), (58, 84)]],
    "heart": [[(64, 86), (42, 62), (46, 46), (58, 46), (64, 56), (70, 46), (82, 46), (86, 62), (64, 86)]],
    "heartbreak": [[(64, 86), (42, 62), (46, 46), (58, 46), (64, 56), (70, 46), (82, 46), (86, 62), (64, 86)], [(64, 56), (58, 66), (68, 72), (62, 84)]],
    "howl": [[(46, 80), (54, 52), (64, 44), (86, 40)], [(54, 52), (46, 44)], [(64, 62), (80, 58)], [(64, 62), (76, 74)]],
    "miner": [[(44, 50), (64, 40), (84, 50)], [(64, 44), (64, 88)], [(54, 88), (74, 88)]],
    "mourner": [[(64, 40), (64, 52)], [(50, 54), (78, 54), (82, 88), (46, 88), (50, 54)], [(58, 64), (58, 72)], [(70, 64), (70, 72)]],
    "plenty": [[(46, 50), (82, 50), (86, 66), (76, 88), (52, 88), (42, 66), (46, 50)], [(54, 62), (54, 76)], [(64, 62), (64, 76)], [(74, 62), (74, 76)]],
    "prize": [[(46, 58), (82, 58), (64, 88), (46, 58)], [(46, 58), (56, 44), (72, 44), (82, 58)], [(56, 44), (64, 58), (72, 44)]],
    "scrape": [[(44, 46), (58, 88)], [(56, 42), (70, 88)], [(68, 40), (84, 86)]],
    "sheaf": [[(64, 88), (64, 50)], [(64, 70), (46, 46)], [(64, 70), (82, 46)], [(48, 74), (80, 74)]],
    "shelter": [[(40, 66), (64, 42), (88, 66)], [(48, 60), (48, 88), (80, 88), (80, 60)], [(58, 88), (58, 72), (70, 72), (70, 88)]],
    "skull": [[(46, 66), (48, 46), (64, 40), (80, 46), (82, 66), (74, 74), (74, 86), (54, 86), (54, 74), (46, 66)], [(56, 58), (58, 60)], [(70, 58), (72, 60)], [(64, 74), (64, 86)]],
    "snort": [[(46, 66), (64, 46), (82, 66), (64, 84), (46, 66)], [(56, 62), (56, 70)], [(72, 62), (72, 70)]],
    "bolt": [[(70, 40), (50, 68), (66, 68), (56, 90), (80, 58), (64, 58), (70, 40)]],
    "coast": [[(40, 74), (52, 62), (64, 74), (76, 62), (88, 74)], [(40, 56), (52, 44), (64, 56), (76, 44), (88, 56)]],
    "dune": [[(38, 84), (56, 58), (72, 72), (90, 84)], [(56, 58), (64, 44)]],
    "eye": [[(40, 64), (64, 46), (88, 64), (64, 82), (40, 64)], [(58, 60), (70, 60), (70, 70), (58, 70), (58, 60)]],
    "host": [[(40, 46), (88, 46)], [(48, 46), (48, 86)], [(80, 46), (80, 86)], [(64, 46), (64, 70)], [(52, 70), (76, 70)]],
    "raiser": [[(64, 88), (64, 44)], [(46, 62), (64, 44), (82, 62)], [(50, 84), (78, 84)]],
    "rib": [[(64, 42), (64, 88)], [(44, 50), (84, 50)], [(42, 64), (86, 64)], [(46, 78), (82, 78)]],
    "sentry": [[(44, 44), (84, 44), (84, 72), (64, 88), (44, 72), (44, 44)], [(64, 54), (64, 72)]],
    "shaper": [[(44, 44), (84, 44), (84, 84), (44, 84), (44, 44)], [(44, 44), (64, 64), (84, 84)]],
    "silence": [[(40, 64), (50, 48), (64, 64), (78, 48), (88, 64)], [(50, 82), (78, 82)], [(64, 64), (64, 82)]],
    "snout": [[(42, 50), (86, 50), (78, 84), (50, 84), (42, 50)], [(58, 64), (58, 72)], [(70, 64), (70, 72)]],
    "spire": [[(64, 38), (72, 66), (84, 90), (44, 90), (56, 66), (64, 38)], [(56, 66), (72, 66)]],
    "tide": [[(40, 60), (52, 46), (66, 54), (60, 64), (52, 60)], [(40, 80), (54, 68), (68, 78), (82, 66), (90, 72)]],
    "vex": [[(46, 42), (64, 60), (82, 42)], [(64, 60), (64, 88)], [(50, 74), (78, 74)]],
    "ward": [[(40, 48), (88, 48)], [(48, 60), (80, 60)], [(56, 72), (72, 72)], [(64, 84), (64, 86)]],
    "wayfinder": [[(64, 40), (64, 88)], [(40, 64), (88, 64)], [(50, 50), (78, 78)], [(78, 50), (50, 78)]],
    "wild": [[(64, 88), (64, 60)], [(64, 70), (46, 54), (52, 42), (64, 60), (76, 42), (82, 54), (64, 70)]],
    "upgrade": [[(64, 88), (64, 44)], [(46, 62), (64, 44), (82, 62)], [(50, 76), (64, 62), (78, 76)]],
    "bordure": [[(40, 48), (48, 40), (56, 48), (64, 40), (72, 48), (80, 40), (88, 48)], [(40, 88), (48, 80), (56, 88), (64, 80), (72, 88), (80, 80), (88, 88)]],
    "creeper": [[(48, 48), (58, 48), (58, 58), (48, 58), (48, 48)], [(70, 48), (80, 48), (80, 58), (70, 58), (70, 48)], [(58, 62), (70, 62), (70, 72), (76, 72), (76, 86), (70, 86), (70, 80), (58, 80), (58, 86), (52, 86), (52, 72), (58, 72), (58, 62)]],
    "field": [[(42, 50), (86, 50)], [(42, 66), (86, 66)], [(42, 82), (86, 82)], [(58, 50), (58, 66)], [(74, 66), (74, 82)]],
    "flower": [[(64, 64), (64, 46)], [(64, 64), (80, 56)], [(64, 64), (74, 80)], [(64, 64), (54, 80)], [(64, 64), (48, 56)]],
    "globe": [[(44, 64), (50, 48), (64, 42), (78, 48), (84, 64), (78, 80), (64, 86), (50, 80), (44, 64)], [(44, 64), (84, 64)], [(64, 42), (56, 64), (64, 86), (72, 64), (64, 42)]],
    "thing": [[(46, 76), (46, 52), (64, 42), (82, 52), (82, 76)], [(40, 76), (88, 76)], [(56, 88), (72, 88)]],
    "piglin": [[(44, 44), (84, 44), (84, 74), (44, 74), (44, 44)], [(54, 60), (74, 60), (74, 74), (54, 74), (54, 60)], [(50, 74), (50, 86)], [(78, 74), (78, 86)]],
}


def glyph(s, name, col, w=4.2, dx=0, dy=0):
    for st in G[name]:
        s.line([(x + dx, y + dy) for x, y in st], w, col, taper=False, smooth=False)


def sherd(name):
    a = Art()
    s = a.shape([(24, 24), (54, 12), (90, 16), (112, 38), (106, 74), (112, 104), (72, 120), (40, 110), (18, 96), (24, 60)], rgb("c0683c"))
    s.cel(rgb("8a4424"), 7)
    s.line([(32, 28), (58, 20), (88, 24)], 3.4, rgb("e8986a"))
    s.line([(96, 92), (84, 112)], 2.4).line([(28, 84), (36, 100)], 2.4)
    glyph(s, name, rgb("3a1a0c"), 4.4, dy=0)
    s.ink(6)
    return a.finish()


def template(name, base, glow):
    a = Art()
    lo = dark(base, .6)
    s = a.shape([(40, 8), (110, 22), (92, 120), (18, 104)], base)
    s.cel(lo, 7)
    s.line([(44, 14), (70, 19), (100, 26)], 3, light(base, .35))
    glyph(s, name, dark(glow, .5), 7, dx=1, dy=2)
    glyph(s, name, glow, 3.8, dx=0, dy=1)
    s.ink(6)
    return a.finish()


def scroll_body(a, tone=rgb("f4e6c4")):
    s = a.shape([(24, 18), (104, 18), (104, 112), (24, 112)], tone)
    s.cel(rgb("cdb88c"), 5)
    s.ink(5)
    for y in (18, 112):
        r = a.blob([(16, y - 8), (112, y - 8), (112, y + 8), (16, y + 8)], rgb("c8a46c"), rgb("8a6a3c"), 3)
        r.line([(22, y - 3), (106, y - 3)], 2.4, rgb("f4dcae")).ink(4.5)
    return s


def banner_pattern(name):
    a = Art()
    s = scroll_body(a)
    glyph(s, name, rgb("5a3a1c"), 4.4)
    return a.finish()


MAP_ICONS = {
    "abandoned_camp": [(rgb("c8392b"), [(34, 92), (64, 44), (94, 92)]), (INK, [(56, 92), (64, 70), (72, 92)])],
    "buried_ancient_city": [(rgb("23354a"), [(38, 90), (38, 56), (64, 40), (90, 56), (90, 90)]), (rgb("3fd8e0"), [(52, 90), (52, 62), (76, 62), (76, 90)])],
    "buried_mineshaft": [(rgb("8a5a24"), [(40, 90), (40, 48), (88, 48), (88, 90), (78, 90), (78, 58), (50, 58), (50, 90)])],
    "buried_treasure": [(rgb("d8352a"), [(42, 44), (50, 40), (64, 56), (78, 40), (86, 44), (72, 64), (86, 84), (78, 90), (64, 72), (50, 90), (42, 84), (56, 64)])],
    "buried_trial_chambers": [(rgb("c0683c"), [(38, 90), (38, 44), (90, 44), (90, 90)]), (rgb("2ba8a0"), [(52, 90), (52, 58), (76, 58), (76, 90)])],
    "desert_pyramid": [(rgb("e0c070"), [(30, 90), (64, 40), (98, 90)]), (rgb("8a6a2c"), [(56, 90), (64, 70), (72, 90)])],
    "jungle_pyramid": [(rgb("6a9a4a"), [(32, 90), (32, 76), (44, 76), (44, 60), (56, 60), (56, 46), (72, 46), (72, 60), (84, 60), (84, 76), (96, 76), (96, 90)])],
    "ocean_monument": [(rgb("3fb39b"), [(30, 90), (42, 64), (54, 64), (64, 40), (74, 64), (86, 64), (98, 90)])],
    "swamp_hut": [(rgb("6d4a2c"), [(36, 70), (64, 44), (92, 70)]), (rgb("a87c50"), [(46, 70), (82, 70), (82, 88), (46, 88)])],
    "warm_ocean_ruins": [(rgb("c8a06a"), [(38, 90), (38, 56), (52, 56), (52, 72), (66, 72), (66, 44), (90, 44), (90, 90)])],
    "woodland_mansion": [(rgb("54381c"), [(32, 90), (32, 56), (46, 44), (60, 56), (60, 48), (74, 40), (88, 48), (96, 56), (96, 90)]), (rgb("bde4f4"), [(44, 66), (54, 66), (54, 76), (44, 76)]), (rgb("bde4f4"), [(72, 66), (82, 66), (82, 76), (72, 76)])],
}
VILLAGE = {"desert": "d8c070", "plains": "c8392b", "savanna": "c46a3a", "snowy": "e8f4ff", "taiga": "54381c"}


def parchment(a, tone=rgb("f4e6c4"), lo=rgb("c8ae7c")):
    s = a.shape(path([(14, 24), (64, 12), (114, 20)], [(114, 20), (108, 64), (118, 108)], [(118, 108), (64, 120), (12, 112)], [(12, 112), (20, 64), (14, 24)]), tone)
    s.cel(lo, 6)
    return s


def map_item(icons=None, blank=False):
    a = Art()
    s = parchment(a)
    if blank:
        s.line([(38, 44), (88, 42)], 2.4, rgb("c8ae7c")).line([(38, 62), (88, 60)], 2.4, rgb("c8ae7c")).line([(38, 80), (72, 78)], 2.4, rgb("c8ae7c"))
    s.ink(6)
    if icons:
        for col, pts in icons:
            a.shape(pts, col).ink(3.4)
    return a.finish()


def filled_map():
    a = Art()
    s = parchment(a)
    s.paint([(22, 24), (108, 24), (104, 106), (24, 108)], rgb("5fb4e0"), smooth=False)
    s.paint([(24, 56), (40, 30), (72, 30), (90, 50), (78, 78), (44, 92), (26, 84)], rgb("6cc94e"))
    s.paint([(52, 44), (70, 42), (76, 56), (58, 66)], rgb("e0c070"))
    s.line([(30, 30), (64, 34)], 2, rgb("3a84b4"))
    s.ink(6)
    a.stroke([(50, 50), (66, 66)], 5, rgb("d8352a"), taper=False, smooth=False)
    a.stroke([(66, 50), (50, 66)], 5, rgb("d8352a"), taper=False, smooth=False)
    return a.finish()


def village_map(roof):
    return map_item([(rgb(roof), [(34, 68), (64, 40), (94, 68)]), (rgb("efe0c0"), [(44, 68), (84, 68), (84, 92), (44, 92)]), (rgb("6d4a2c"), [(58, 92), (58, 76), (70, 76), (70, 92)])])


# ---------------------------------------------------------------- music

def disc_body(a, label, broken=False):
    s = a.shape(disc(64, 66, 60, n=36, ry=42), rgb("26222a"))
    s.cel(rgb("14121a"), 5)
    for r in (50, 42, 34):
        s.line(disc(64, 66, r, n=36, ry=r * .7) + [(64 + r, 66)], 1.4, rgb("46424e"), taper=False, smooth=False)
    s.line([(22, 50), (40, 38), (60, 34)], 4.5, rgb("8a8694"))
    s.paint(disc(64, 66, 22, n=22, ry=15), label, smooth=False)
    s.paint(disc(64, 66, 22, n=22, ry=15), label, smooth=False)
    s.line([(50, 66), (64, 74), (80, 62)], 2.4, dark(label))
    s.paint(disc(64, 66, 4, n=10, ry=3), INK, smooth=False)
    if broken:
        s.paint([(90, 20), (128, 40), (128, 96), (92, 72), (104, 58), (86, 44)], CLEAR, smooth=False)
    s.ink(5.5)
    return s


def music_disc(label, broken=False):
    a = Art()
    disc_body(a, rgb(label), broken)
    return a.finish()


def disc_fragment():
    a = Art()
    s = a.shape([(26, 34), (92, 16), (112, 64), (72, 112), (40, 88)], rgb("26222a"))
    s.cel(rgb("14121a"), 5)
    s.line([(40, 44), (84, 30)], 1.8, rgb("46424e")).line([(46, 62), (92, 50)], 1.8, rgb("46424e"))
    s.line([(44, 40), (68, 32)], 4, rgb("8a8694"))
    s.paint(disc(96, 74, 12, n=12), rgb("3fb39b"), smooth=False).ink(5.5)
    return a.finish()


# ---------------------------------------------------------------- spawn eggs

EGG = [(64, 6), (92, 24), (110, 60), (104, 98), (82, 120), (46, 120), (24, 98), (18, 60), (36, 24)]


def _eyes(s, a, kind, col, y=52):
    if kind == "none":
        return
    for x in (44, 84):
        if kind == "dot":
            s.paint(disc(x, y, 7), col or INK, smooth=False).paint(disc(x - 2, y - 2.5, 2.4), WHITE, smooth=False)
        elif kind == "white":
            s.paint(disc(x, y, 9), WHITE, smooth=False).paint(disc(x, y + 1, 4.6), col or INK, smooth=False)
        elif kind == "glow":
            s.paint(disc(x, y, 8.5), INK, smooth=False).paint(disc(x, y, 5.5), col or rgb("ffe24a"), smooth=False)
        elif kind == "hollow":
            s.paint(disc(x, y, 9, n=9), col or INK, smooth=False)
        elif kind == "angry":
            s.paint(disc(x, y, 7), col or INK, smooth=False)
            s.line([(x - 12, y - 11) if x < 64 else (x + 12, y - 11), (x + 7, y - 4) if x < 64 else (x - 7, y - 4)], 4.4)
        elif kind == "slit":
            s.paint(disc(x, y, 9.5), col or rgb("ffe24a"), smooth=False).paint(disc(x, y, 2.4, n=9, ry=8), INK, smooth=False)
        elif kind == "tri":
            pts = [(x - 9, y + 7), (x, y - 8), (x + 9, y + 7)]
            s.paint(pts, col or INK, smooth=False)


def _back(a, f, c):
    """Things that stick out behind the egg."""
    if f == "ears":
        for m in (1, -1):
            a.shape([(64 - m * 40, 34), (64 - m * 44, 4), (64 - m * 14, 20)], c).cel(dark(c), 3).ink(4.5)
    elif f == "round":
        for x in (24, 104):
            a.blob(disc(x, 28, 14, n=12), c, shift=3).ink(4.5)
    elif f == "long":
        for m in (1, -1):
            a.shape(curve([(64 - m * 14, 28), (64 - m * 24, 2), (64 - m * 40, 2), (64 - m * 32, 34)]), c).cel(dark(c), 3).ink(4.5)
    elif f == "horns":
        for m in (1, -1):
            a.shape(ribbon([(64 - m * 28, 30), (64 - m * 50, 22), (64 - m * 54, 2)], lambda t: 8 - 7 * t), c).cel(dark(c), 2).ink(4.5)
    elif f == "wings":
        for m in (1, -1):
            a.shape([(64 - m * 40, 42), (64 - m * 56, 30), (64 - m * 56, 72), (64 - m * 42, 76)], c).cel(dark(c), 3).ink(4.5)
    elif f == "gills":
        for m in (1, -1):
            for dy in (0, 16, 32):
                a.shape(ribbon([(64 - m * 42, 44 + dy), (64 - m * 52, 38 + dy), (64 - m * 56, 30 + dy)], 4), c).ink(3.5)
    elif f == "tent":
        for x in (34, 54, 74, 94):
            a.shape(ribbon([(x, 112), (x - 4, 122), (x + 2, 127)], 4.5), c).ink(3.5)
    elif f == "antenna":
        for x in (46, 82):
            a.stroke([(x, 26), (x + (x - 64) * .4, 10), (x + (x - 64) * .6, 3)], 4)


def _front(s, a, f, c):
    if f == "snout":
        sn = a.blob([(44, 74), (64, 68), (84, 74), (86, 92), (64, 98), (42, 92)], c, shift=3)
        sn.paint(disc(56, 83, 3.6), dark(c, .45), smooth=False).paint(disc(72, 83, 3.6), dark(c, .45), smooth=False).ink(4)
    elif f == "beak":
        a.shape([(46, 72), (82, 72), (64, 94)], c).cel(dark(c), 3).ink(4)
    elif f == "wattle":
        a.blob([(58, 92), (70, 92), (70, 108), (58, 108)], c, shift=2).ink(3)
    elif f == "tusks":
        for x in (44, 84):
            a.shape([(x - 6, 90), (x + 6, 90), (x, 70)], c).ink(3.4)
    elif f == "mouth":
        s.line([(46, 80), (64, 88), (82, 80)], 3.6)
    elif f == "open":
        s.paint(curve([(46, 74), (82, 74), (74, 98), (54, 98)]), c, smooth=False)
        s.line([(46, 74), (64, 76), (82, 74)], 2.6)
    elif f == "teeth":
        for x in (48, 60, 72):
            s.paint([(x, 78), (x + 10, 78), (x + 5, 90)], c, smooth=False)
    elif f == "nose":
        a.blob([(56, 58), (72, 58), (74, 84), (54, 84)], c, shift=2).ink(3.5)
    elif f == "spots":
        for x, y, r in ((36, 30, 8), (92, 42, 7), (28, 86, 9), (92, 92, 10), (62, 22, 6), (62, 108, 8)):
            s.paint(disc(x, y, r, n=10), c, smooth=False)
    elif f == "stripes":
        for y in (34, 76, 96):
            s.paint([(0, y - 6), (128, y - 6), (128, y + 6), (0, y + 6)], c, smooth=False)
    elif f == "patch":
        for x in (44, 84):
            s.paint(disc(x, 52, 15, n=12), c, smooth=False)
    elif f == "mask":
        s.paint([(0, 38), (128, 38), (128, 66), (0, 66)], c, smooth=False)
    elif f == "belly":
        s.paint(curve([(36, 80), (64, 74), (92, 80), (86, 120), (42, 120)]), c, smooth=False)
    elif f == "hood":
        s.paint([(0, 0), (128, 0), (128, 36), (0, 36)], c, smooth=False)
    elif f == "hat":
        a.shape([(36, 20), (64, 0), (92, 20)], c).cel(dark(c), 3).ink(4.5)
        s.line([(30, 28), (64, 22), (98, 28)], 4)
    elif f == "brow":
        s.line([(34, 40), (64, 44), (94, 40)], 5)
    elif f == "crack":
        s.line([(84, 12), (76, 26), (90, 38), (78, 48)], 3, c, taper=True, smooth=False)
        s.line([(28, 72), (40, 84), (32, 96)], 3, c, smooth=False)
    elif f == "glow":
        for x, y in ((36, 28), (88, 28), (64, 16), (30, 88), (96, 88)):
            s.paint(disc(x, y, 4.4, n=8), c, smooth=False)
    elif f == "beard":
        s.paint(curve([(38, 82), (64, 76), (90, 82), (78, 118), (50, 118)]), c, smooth=False)
    elif f == "swirl":
        s.line([(30, 86), (56, 96), (84, 88), (74, 76), (60, 82)], 3.6, c)
        s.line([(34, 30), (60, 22), (84, 30)], 3.6, c)
    elif f == "scales":
        for row, y in enumerate((30, 44, 86, 100)):
            for x in range(26 + row % 2 * 8, 104, 16):
                s.line([(x - 6, y), (x, y + 5), (x + 6, y)], 2.4, c)
    elif f == "creeper":
        for x in (34, 72):
            s.paint([(x, 40), (x + 18, 40), (x + 18, 58), (x, 58)], INK, smooth=False)
        s.paint([(55, 58), (73, 58), (73, 70), (82, 70), (82, 96), (73, 96), (73, 88), (55, 88), (55, 96), (46, 96), (46, 70), (55, 70)], INK, smooth=False)
    elif f == "bones":
        for y in (72, 84, 96):
            s.line([(44, y), (84, y)], 3.4, c, taper=False, smooth=False)
        s.line([(64, 68), (64, 100)], 3.2, c, taper=False, smooth=False)
    elif f == "fin":
        a.shape([(50, 16), (64, 0), (78, 16)], c).cel(dark(c), 2).ink(4)


def spawn_egg(base, eye="dot", eyec=None, back=(), front=(), lo=None):
    a = Art()
    col = rgb(base)
    for code, c in back:
        _back(a, code, rgb(c))
    s = a.shape(curve(EGG), col)
    for code, c in front:
        if code in ("spots", "stripes", "patch", "mask", "belly", "hood", "beard", "swirl", "scales", "glow", "crack", "bones", "creeper", "brow"):
            _front(s, a, code, rgb(c))
    s.cel(rgb(lo) if lo else dark(col), 9)
    s.paint(curve([(36, 30), (50, 18), (58, 22), (46, 34), (36, 52), (30, 46)]), light(col, .75), smooth=False)
    _eyes(s, a, eye, rgb(eyec) if eyec else None)
    for code, c in front:
        if code in ("mouth", "open", "teeth"):
            _front(s, a, code, rgb(c))
    s.ink(6)
    for code, c in front:
        if code in ("snout", "beak", "wattle", "tusks", "nose", "hat", "fin"):
            _front(s, a, code, rgb(c))
    return a.finish()


B, W_ = "15110f", "ffffff"
EGGS = {
    "allay": ("5ac8f0", "glow", "ffffff", [("wings", "a8f0ff")], [("glow", "d6fff6")]),
    "armadillo": ("c08a78", "dot", None, [("round", "e0a898")], [("stripes", "8a5a4a"), ("mouth", B)]),
    "axolotl": ("ffa8d0", "dot", None, [("gills", "e05a90")], [("mouth", B)]),
    "bat": ("4a3830", "white", None, [("ears", "2c1f18"), ("wings", "2c1f18")], [("teeth", W_)]),
    "bee": ("f6c63a", "dot", None, [("antenna", B)], [("stripes", "3a2412"), ("mouth", B)]),
    "blaze": ("f6a81f", "glow", "fff0a8", [], [("glow", "ffe24a"), ("mouth", B)]),
    "bogged": ("8a9a6a", "hollow", None, [("round", "c8392b")], [("bones", "e8e4c8")]),
    "breeze": ("a8c0f0", "glow", "ffffff", [], [("swirl", "ffffff")]),
    "camel": ("d8a860", "dot", None, [("round", "b8864a")], [("snout", "c49a58")]),
    "camel_husk": ("7a6444", "hollow", "2a1f12", [("round", "5e4c32")], [("crack", "3a2c1a"), ("snout", "6a5438")]),
    "cat": ("6a6a72", "slit", "9fe05a", [("ears", "6a6a72")], [("stripes", "3f3f46"), ("mouth", B)]),
    "cave_spider": ("1f4a50", "glow", "ff3a3a", [("tent", "143236")], [("spots", "143236")]),
    "chicken": ("b5815a", "white", None, [("horns", "8a5a30")], [("belly", "f0d8b8"), ("nose", "3f8ae0"), ("hat", "ff7ab0"), ("mouth", B)]),
    "cod": ("c2a57a", "white", None, [], [("belly", "efe0c0"), ("mouth", B), ("fin", "8a7050")]),
    "copper_golem": ("e8814f", "glow", "3fe3d3", [("antenna", B)], [("crack", "3fb39b"), ("nose", "b0532b")]),
    "cow": ("a86e3e", "dot", None, [("horns", "6d4424")], [("belly", "f0e0c8"), ("snout", "e8d0b0")]),
    "creaking": ("6a5a4e", "glow", "ff7a1f", [("horns", "4a3e34")], [("crack", "2a221c"), ("mouth", B)]),
    "creeper": ("5ac84a", "none", None, [], [("spots", "3a9430"), ("creeper", B)]),
    "dolphin": ("7a9ab4", "dot", None, [], [("belly", "dfe9f2"), ("mouth", B), ("fin", "5a7a94")]),
    "donkey": ("7a6a5a", "dot", None, [("long", "5a4c3e")], [("snout", "b8a48e")]),
    "drowned": ("3f9a8a", "glow", "9ff5e8", [], [("hood", "2a6a60"), ("mouth", B)]),
    "elder_guardian": ("d8d0b8", "glow", "ff9a3a", [], [("scales", "9a9078"), ("mouth", B)]),
    "ender_dragon": ("1f1a24", "slit", "d05af0", [("horns", "3a3444"), ("wings", "3a3444")], [("scales", "3a3444"), ("mouth", "d05af0")]),
    "enderman": ("1c1824", "glow", "d05af0", [], [("spots", "6a2a8a"), ("mouth", "d05af0")]),
    "endermite": ("3a2a4a", "glow", "d05af0", [("tent", "2a1c38")], [("stripes", "261a33")]),
    "evoker": ("8a8f98", "angry", None, [], [("hood", "1f2a3a"), ("brow", B), ("nose", "b8a080")]),
    "fox": ("f08a3a", "slit", B, [("ears", "c8622a")], [("belly", "fff4e4"), ("nose", "fff4e4")]),
    "frog": ("c8964a", "white", None, [("round", "c8964a")], [("belly", "e8d0a0"), ("mouth", B)]),
    "ghast": ("f4f4f0", "tri", None, [("tent", "dfdfd8")], [("open", "c8392b")]),
    "glow_squid": ("2fa8a0", "glow", "bdf5e4", [("tent", "1c7a74")], [("glow", "bdf5e4")]),
    "goat": ("e8e4d8", "slit", "ffcf3a", [("horns", "9a9078")], [("beard", "c8c4b4"), ("mouth", B)]),
    "guardian": ("4fa890", "glow", "ff9a3a", [], [("scales", "2c7a64"), ("mouth", B)]),
    "happy_ghast": ("f8f4ec", "white", None, [("tent", "dfdbd0")], [("spots", "ffd0d8"), ("mouth", B)]),
    "hoglin": ("b87a64", "dot", None, [("horns", "e8dcc0")], [("brow", "5a3028"), ("snout", "e0a890"), ("tusks", "fff3d6")]),
    "horse": ("9a6438", "dot", None, [("ears", "6d4424")], [("nose", "f4f0e4"), ("snout", "c49a70")]),
    "frostbite": ("7ab4c4", "hollow", "e8f8ff", [], [("hood", "3f6a80"), ("crack", "dff4ff"), ("mouth", B)]),
    "husk": ("b8a070", "hollow", "2a1f12", [], [("hood", "8a7650"), ("mouth", B)]),
    "iron_golem": ("cfd0c8", "angry", "b0241c", [], [("brow", "8a8c84"), ("crack", "6a8a4a"), ("nose", "a8a89e")]),
    "llama": ("efe4c8", "dot", None, [("long", "d8c8a0")], [("snout", "fff8e8")]),
    "magma_cube": ("5a2018", "glow", "ffcf3a", [], [("stripes", "e8701f"), ("mouth", "ffcf3a")]),
    "mooshroom": ("b82a24", "dot", None, [("round", "e8d0b0"), ("horns", "e8dcc0")], [("spots", "f4f0e4"), ("snout", "e8c4b0")]),
    "mule": ("5a4030", "dot", None, [("long", "402c20")], [("snout", "a08a70")]),
    "nautilus": ("efe0c8", "dot", None, [("tent", "c8392b")], [("stripes", "c8703a")]),
    "ocelot": ("f2c84a", "slit", "6acd3a", [("ears", "d8a838")], [("spots", "6a4a1f"), ("mouth", B)]),
    "panda": ("f4f4f0", "dot", None, [("round", "26262a")], [("patch", "26262a"), ("nose", "f4f4f0")]),
    "parched": ("d8c8a0", "hollow", "2a1f12", [], [("bones", "8a7650"), ("crack", "8a7650")]),
    "parrot": ("d8352a", "white", None, [("wings", "3fa0e0")], [("belly", "f2b632"), ("beak", "3a3a3a")]),
    "phantom": ("34466a", "glow", "9ff57a", [("wings", "263550")], [("scales", "263550"), ("mouth", B)]),
    "piglin": ("e8a088", "angry", None, [("ears", "c47a64")], [("hood", "f2b632"), ("snout", "f4c0a8"), ("tusks", "fff3d6")]),
    "piglin_brute": ("d88a74", "angry", None, [("ears", "a8604c")], [("brow", "2a2028"), ("hood", "2a2028"), ("snout", "e8a890"), ("tusks", "fff3d6")]),
    "pillager": ("9a9a9e", "angry", None, [], [("brow", B), ("hood", "4a4038"), ("nose", "7a7a7e")]),
    "polar_bear": ("f4f4f0", "dot", None, [("round", "e0e0d8")], [("snout", "ffffff")]),
    "pufferfish": ("f6c63a", "white", None, [("horns", "fff0a8")], [("spots", "c8862a"), ("belly", "fff6d4"), ("mouth", B)]),
    "rabbit": ("b8926a", "dot", None, [("long", "96744e")], [("belly", "f0e4d0"), ("nose", "e8a0a0")]),
    "ravager": ("5e5e5a", "angry", "c8392b", [("horns", "2a2a2a")], [("brow", B), ("teeth", W_), ("nose", "3e3e3a")]),
    "salmon": ("c8483a", "white", None, [], [("belly", "ffb08a"), ("mouth", B), ("fin", "6e8a84")]),
    "sheep": ("f4f4ee", "dot", None, [("round", "e4e4dc")], [("spots", "dcdcd2"), ("snout", "e8c8b0")]),
    "shulker": ("9a6aa0", "glow", "ffe24a", [], [("hood", "6e4a78"), ("stripes", "6e4a78")]),
    "silverfish": ("8a8f98", "dot", None, [("tent", "5e626a")], [("stripes", "5e626a")]),
    "skeleton": ("d8d8d0", "hollow", None, [], [("bones", "5a5a54")]),
    "skeleton_horse": ("d8d8d0", "hollow", None, [("ears", "a8a89e")], [("crack", "5a5a54"), ("bones", "5a5a54")]),
    "slime": ("78d858", "dot", None, [], [("belly", "a8ee84"), ("mouth", B)]),
    "sniffer": ("b8483a", "dot", None, [("round", "2f7a4a")], [("spots", "2f7a4a"), ("nose", "e8b13a")]),
    "snow_golem": ("f4f8ff", "dot", None, [], [("hood", "f08a24"), ("nose", "f08a24"), ("mouth", B)]),
    "spider": ("2a2428", "glow", "ff3a3a", [("tent", "1c181a")], [("spots", "1c181a"), ("teeth", "c8392b")]),
    "squid": ("2f4a6a", "white", None, [("tent", "1f3248")], [("mouth", B)]),
    "stray": ("9ab4b8", "hollow", "c8f0ff", [], [("hood", "6a8488"), ("bones", "4a6468")]),
    "strider": ("a8483a", "white", None, [("horns", "6e2c22")], [("stripes", "7a2c22"), ("mouth", B)]),
    "sulfur_cube": ("e8e070", "glow", "fff6b8", [], [("belly", "f6f0a0"), ("mouth", B)]),
    "tadpole": ("6a4a30", "white", None, [("tent", "4a3220")], [("mouth", B)]),
    "trader_llama": ("d8c8a0", "dot", None, [("long", "b8a880")], [("stripes", "3f7ad8"), ("snout", "fff8e8")]),
    "tropical_fish": ("ff8a24", "white", None, [], [("stripes", "ffffff"), ("mouth", B), ("fin", "ffa43a")]),
    "turtle": ("53b93d", "dot", None, [], [("scales", "2c7a26"), ("belly", "e0d8a0"), ("mouth", B)]),
    "vex": ("a8c0d8", "angry", "e04040", [("wings", "e8f0f8")], [("open", "3a3a4a")]),
    "villager": ("c49a78", "white", "4a8a4a", [], [("brow", "4a3020"), ("hood", "6a4a30"), ("nose", "a87e5e")]),
    "vindicator": ("8a8f98", "angry", None, [], [("brow", B), ("hood", "2a3a3a"), ("nose", "6e7278")]),
    "wandering_trader": ("c49a78", "white", "4a8ad8", [], [("brow", "4a3020"), ("hood", "2f5aa8"), ("nose", "a87e5e")]),
    "warden": ("0f2a30", "glow", "4fe0e8", [("horns", "1f4a50")], [("swirl", "4fe0e8"), ("mouth", "4fe0e8")]),
    "witch": ("6a4a7a", "dot", None, [], [("nose", "9fb06a"), ("hat", "26222a")]),
    "wither": ("2c2c30", "glow", "c8f0ff", [("round", "2c2c30")], [("bones", "6a6a70")]),
    "wither_skeleton": ("34343a", "hollow", None, [], [("bones", "78787e")]),
    "wolf": ("c8c4bc", "dot", None, [("ears", "a8a49c")], [("mask", "9a968e"), ("snout", "f0ece4")]),
    "zoglin": ("e88a9a", "glow", "ff3a3a", [("horns", "e8dcc0")], [("crack", "8a2a3a"), ("snout", "ffc0c8"), ("tusks", "fff3d6")]),
    "zombie": ("5a9a4a", "hollow", None, [], [("hood", "2f6e3a"), ("crack", "2f6e3a"), ("mouth", B)]),
    "zombie_horse": ("4a7a4a", "hollow", None, [("ears", "2f5a30")], [("crack", "2f5a30"), ("snout", "6a9a6a")]),
    "zombie_nautilus": ("7a9a6a", "hollow", None, [("tent", "4a6a3a")], [("stripes", "4a6a3a"), ("crack", "2f4a2a")]),
    "zombie_villager": ("5a9a4a", "white", "c8392b", [], [("brow", "2f6e3a"), ("hood", "4a3020"), ("nose", "3f7a38")]),
    "zombified_piglin": ("9ac08a", "hollow", None, [("ears", "6a9a60")], [("crack", "4a7a48"), ("snout", "e8a890"), ("tusks", "fff3d6")]),
}


# ---------------------------------------------------------------- clocks, compasses, light

def clock(i):
    a = Art()
    ring = a.shape(disc(64, 64, 60, n=36), rgb("ffcf3a"))
    ring.cel(rgb("d98a14"), 7)
    ring.line(disc(64, 64, 55, n=36)[20:30], 3.4, rgb("fff6b8"), smooth=False)
    t = math.radians(i * 360 / 64)
    dial = disc(64, 64, 42, n=36)
    sky = Shape(a, dial, a.mask(dial))
    a.im.paste(rgb("3f8ae0"), (0, 0), sky.m)
    # night half, opposite the sun
    n = (math.sin(t), -math.cos(t))
    px, py = -n[1], n[0]
    sky.paint([(64 + px * 90, 64 + py * 90), (64 - px * 90, 64 - py * 90), (64 - px * 90 - n[0] * 90, 64 - py * 90 - n[1] * 90), (64 + px * 90 - n[0] * 90, 64 + py * 90 - n[1] * 90)], rgb("1f2a4a"), smooth=False)
    sx, sy = 64 + n[0] * 26, 64 + n[1] * 26
    mx, my = 64 - n[0] * 26, 64 - n[1] * 26
    sky.paint(disc(sx, sy, 11, n=14), rgb("15110f"), smooth=False).paint(disc(sx, sy, 8.5, n=14), rgb("ffe24a"), smooth=False)
    sky.paint(disc(mx, my, 10, n=14), rgb("e8ecf4"), smooth=False).paint(disc(mx + 3, my - 3, 7, n=12), rgb("1f2a4a"), smooth=False)
    # the land is fixed and hides the lower half
    land = sky.paint([(0, 66), (128, 66), (128, 128), (0, 128)], rgb("ffcf3a"), smooth=False)
    land.paint([(0, 94), (128, 94), (128, 128), (0, 128)], rgb("d98a14"), smooth=False)
    land.line([(22, 66), (106, 66)], 3.4, taper=False, smooth=False)
    a.outline(dial, 4.5)
    a.shape([(56, 18), (72, 18), (64, 34)], rgb("d8352a")).ink(3)
    a.outline(disc(64, 64, 60, n=36), 6)
    return a.finish()


def needle_points(i):
    """Vanilla frame 16 points straight ahead, and frames go clockwise. The dial lies flat, so y is squashed."""
    t = math.radians((i - 16) * 360 / 32)
    return math.sin(t), -math.cos(t) * .62


def compass(i, recovery=False):
    a = Art()
    body, lo, dial, tip, tail = (rgb("1f3a44"), rgb("0f2028"), rgb("0f2a30"), rgb("4fe0e8"), rgb("a8fff4")) if recovery else (rgb("4a4e58"), rgb("2a2c34"), rgb("e8e2d0"), rgb("e0241c"), rgb("9aa0ac"))
    under = a.shape(disc(64, 74, 60, n=32, ry=38), lo)
    under.ink(6)
    top = a.shape(disc(64, 64, 60, n=32, ry=38), body)
    top.line(disc(64, 64, 55, n=32, ry=34)[20:30], 3.4, light(body, .5), smooth=False)
    inner = disc(64, 64, 45, n=32, ry=27)
    top.paint(inner, dial, smooth=False)
    top.line(inner + [inner[0]], 3.4, taper=False, smooth=False)
    if recovery:
        for ang in range(0, 360, 45):
            x, y = 64 + 38 * math.cos(math.radians(ang)), 64 + 22 * math.sin(math.radians(ang))
            top.paint(disc(x, y, 2.4, n=8), rgb("2ba8a0"), smooth=False)
    else:
        top.line([(64, 42), (64, 48)], 3, smooth=False, taper=False).line([(64, 80), (64, 86)], 3, smooth=False, taper=False)
        top.line([(24, 64), (32, 64)], 3, smooth=False, taper=False).line([(96, 64), (104, 64)], 3, smooth=False, taper=False)
    top.ink(6)
    dx, dy = needle_points(i)
    ln = math.hypot(dx, dy)
    px, py = -dy / ln, dx / ln
    nose = (64 + dx * 42, 64 + dy * 42)
    back = (64 - dx * 30, 64 - dy * 30)
    side = lambda s: (64 + px * s, 64 + py * s)
    a.shape([back, side(9), side(-9)], tail).ink(3.2)
    a.shape([nose, side(9), side(-9)], tip).ink(3.2)
    a.shape(disc(64, 64, 5.5, n=10, ry=4.5), rgb("f2b632")).ink(2.8)
    return a.finish()


SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
SEGP = {"a": ((0, 0), (1, 0)), "b": ((1, 0), (1, 1)), "c": ((1, 1), (1, 2)), "d": ((0, 2), (1, 2)), "e": ((0, 1), (0, 2)), "f": ((0, 0), (0, 1)), "g": ((0, 1), (1, 1))}


def digits(a, text, x, y, w=11, h=14):
    for i, ch in enumerate(text):
        ox = x + i * (w + 8)
        for seg in SEG[ch]:
            p, q = SEGP[seg]
            pts = [(ox + p[0] * w, y + p[1] * h), (ox + q[0] * w, y + q[1] * h)]
            a.stroke(pts, 7.5, INK, taper=False, smooth=False)
    for i, ch in enumerate(text):
        ox = x + i * (w + 8)
        for seg in SEG[ch]:
            p, q = SEGP[seg]
            pts = [(ox + p[0] * w, y + p[1] * h), (ox + q[0] * w, y + q[1] * h)]
            a.stroke(pts, 3.6, rgb("ffcf3a"), taper=False, smooth=False)


def light_item(level):
    a = Art()
    f = level / 15
    glass = tuple(int(c0 + (c1 - c0) * f) for c0, c1 in zip((70, 110, 150), (255, 248, 200))) + (255,)
    bulb = a.shape(curve([(78, 14), (106, 30), (112, 58), (96, 82), (92, 96), (60, 96), (56, 82), (40, 58), (46, 30)]), glass)
    if level == 0:
        bulb.paint(curve([(78, 22), (98, 34), (104, 58), (90, 76), (86, 90), (66, 90), (62, 76), (48, 58), (54, 34)]), CLEAR, smooth=False)
    elif level > 4:
        bulb.paint(disc(76, 54, 10 + level, n=14), light(glass, .6), smooth=False)
    bulb.line([(62, 46), (58, 36), (66, 28)], 3.6, WHITE)
    a.stroke([(70, 90), (70, 66), (82, 66), (82, 90)], 3, smooth=False, taper=False)
    bulb.ink(5.5)
    base = a.blob([(58, 96), (94, 96), (90, 118), (76, 124), (62, 118)], rgb("8d9bab"), rgb("566273"), 4)
    base.line([(58, 104), (94, 104)], 2.4).line([(60, 112), (92, 112)], 2.4).ink(4.5)
    digits(a, str(level), 8, 8)
    return a.finish()


# ---------------------------------------------------------------- minecarts and containers

def minecart(cargo=None):
    a = Art()
    if cargo:
        cargo(a)
    tub = a.shape(path([(6, 50), (122, 50)], [(122, 50), (108, 100)], [(108, 100), (20, 100)], [(20, 100), (6, 50)]), rgb("8a8f98"))
    tub.cel(rgb("565a62"), 7)
    tub.line([(14, 62), (114, 62)], 3, rgb("c8ccd4"), smooth=False)
    tub.line([(30, 56), (34, 96)], 2.6).line([(64, 56), (64, 96)], 2.6).line([(98, 56), (94, 96)], 2.6)
    tub.ink(6)
    for x in (36, 92):
        w = a.blob(disc(x, 106, 13, n=12), rgb("3a3a40"), shift=3)
        w.paint(disc(x, 106, 4.5, n=8), rgb("a8acb4"), smooth=False).ink(4.5)
    return a.finish()


def cargo_chest(a):
    c = a.blob([(30, 18), (98, 18), (102, 56), (26, 56)], rgb("c98a3f"), rgb("8a5a24"), 4)
    c.line([(26, 36), (102, 36)], 3, taper=False, smooth=False).paint(disc(64, 36, 6, n=8), rgb("f2b632"), smooth=False).ink(5)


def cargo_furnace(a):
    c = a.blob([(30, 18), (98, 18), (102, 56), (26, 56)], rgb("8a8a86"), rgb("5a5a58"), 4)
    c.paint([(46, 32), (82, 32), (82, 54), (46, 54)], INK, smooth=False).paint([(50, 42), (78, 42), (78, 52), (50, 52)], rgb("ff8a1f"), smooth=False).ink(5)


def cargo_tnt(a):
    c = a.blob([(30, 18), (98, 18), (102, 56), (26, 56)], rgb("d8352a"), rgb("97201a"), 4)
    c.paint([(26, 28), (102, 28), (102, 44), (26, 44)], WHITE, smooth=False)
    for x in (46, 62, 78):
        c.line([(x, 31), (x + 8, 41)], 2.6, smooth=False, taper=False)
    c.ink(5)


def cargo_hopper(a):
    c = a.shape([(26, 22), (102, 22), (86, 56), (42, 56)], rgb("6a6e76"))
    c.cel(rgb("3f4248"), 4).paint([(34, 24), (94, 24), (94, 30), (34, 30)], INK, smooth=False).ink(5)


def cargo_command(a):
    c = a.blob([(30, 18), (98, 18), (102, 56), (26, 56)], rgb("c88a4a"), rgb("8a5a2c"), 4)
    c.paint([(40, 26), (88, 26), (88, 52), (40, 52)], rgb("2a2a30"), smooth=False)
    c.line([(46, 32), (56, 38), (46, 44)], 3, rgb("9ff57a"), smooth=False, taper=False).ink(5)


def cauldron():
    a = Art()
    for x, y in ((24, 118), (104, 118)):
        a.blob(disc(x, y, 8, n=8), rgb("3a3a42"), shift=2).ink(4)
    s = a.blob([(10, 40), (64, 44), (118, 40), (122, 78), (104, 110), (64, 118), (24, 110), (6, 78)], rgb("4a4a54"), rgb("2a2a32"), 9)
    s.paint(curve([(18, 58), (26, 56), (30, 88), (22, 84)]), rgb("8a8a96"), smooth=False).ink(6)
    r = a.shape(disc(64, 38, 58, n=24, ry=18), rgb("5a5a64"))
    r.paint(disc(64, 40, 46, n=24, ry=11), rgb("15110f"), smooth=False).ink(5.5)
    return a.finish()


def hopper():
    a = Art()
    s = a.shape(path([(8, 22), (120, 22)], [(120, 22), (120, 42)], [(120, 42), (88, 76)], [(88, 76), (80, 118)], [(80, 118), (48, 118)], [(48, 118), (40, 76)], [(40, 76), (8, 42)], [(8, 42), (8, 22)]), rgb("6a6e76"))
    s.cel(rgb("3f4248"), 7).line([(14, 30), (64, 30)], 3, rgb("b8bcc4")).paint([(20, 24), (108, 24), (108, 34), (20, 34)], rgb("23252a"), smooth=False)
    s.line([(40, 76), (88, 76)], 2.6, smooth=False, taper=False).ink(6)
    return a.finish()


def flower_pot():
    a = Art()
    s = a.shape(path([(30, 40), (98, 40)], [(98, 40), (88, 116)], [(88, 116), (40, 116)], [(40, 116), (30, 40)]), rgb("c0683c"))
    s.cel(rgb("8a4424"), 8).paint(curve([(40, 56), (48, 56), (52, 96), (46, 96)]), rgb("e8986a"), smooth=False).ink(6)
    r = a.blob([(24, 28), (104, 28), (106, 46), (22, 46)], rgb("d07a48"), rgb("8a4424"), 3)
    r.ink(5)
    return a.finish()


def brewing_stand():
    a = Art()
    b = a.blob([(14, 104), (64, 96), (114, 104), (110, 122), (18, 122)], rgb("6a6a72"), rgb("3f3f46"), 4)
    b.ink(5)
    rod = a.shape(ribbon([(64, 100), (64, 56), (64, 12)], 5.5), rgb("ffd23a"))
    rod.cel(rgb("e87a12"), 3).ink(4.5)
    for x in (22, 106):
        v = a.shape(curve([(x - 8, 64), (x + 8, 64), (x + 14, 94), (x, 104), (x - 14, 94)]), rgb("dcefff"))
        v.paint([(x - 20, 82), (x + 20, 82), (x + 20, 110), (x - 20, 110)], rgb("d8352a"), smooth=False).ink(4)
    a.stroke([(30, 66), (64, 34), (98, 66)], 4, taper=False, smooth=False)
    return a.finish()


def bell():
    a = Art()
    a.stroke([(52, 16), (64, 6), (76, 16)], 7, taper=False)
    s = a.shape(path([(46, 20), (82, 20)], [(82, 20), (90, 58), (112, 98)], [(112, 98), (16, 98)], [(16, 98), (38, 58), (46, 20)]), rgb("ffcf3a"))
    s.cel(rgb("d98a14"), 9).paint(curve([(46, 36), (52, 34), (46, 70), (36, 86), (34, 78)]), rgb("fff6b8"), smooth=False)
    s.line([(24, 88), (64, 92), (104, 88)], 2.8).ink(6)
    a.blob(disc(64, 106, 11, n=12), rgb("d98a14"), shift=3).ink(4.5)
    return a.finish()


def frame(rim, lo, inner, pic):
    a = Art()
    s = a.shape([(8, 10), (120, 10), (120, 118), (8, 118)], rim)
    s.cel(lo, 6).line([(14, 16), (114, 16)], 3, light(rim), smooth=False, taper=False)
    s.paint([(24, 26), (104, 26), (104, 102), (24, 102)], inner, smooth=False)
    s.line([(24, 26), (104, 26), (104, 102), (24, 102), (24, 26)], 3, smooth=False, taper=False)
    pic(s)
    s.ink(6)
    return a.finish()


def painting():
    def pic(s):
        s.paint([(24, 26), (104, 26), (104, 72), (24, 72)], rgb("5fb4e0"), smooth=False)
        s.paint(disc(84, 44, 9, n=12), rgb("ffe24a"), smooth=False)
        s.paint([(24, 72), (50, 48), (74, 72), (88, 58), (104, 72), (104, 102), (24, 102)], rgb("6cc94e"), smooth=False)
        s.line([(24, 72), (50, 48), (74, 72), (88, 58), (104, 72)], 2.6, smooth=False, taper=False)
    return frame(rgb("c98a3f"), rgb("8a5a24"), rgb("5fb4e0"), pic)


def item_frame(glow=False):
    rim, lo, inner = (rgb("3fd0c0"), rgb("1f8f88"), rgb("0f4a4a")) if glow else (rgb("c98a3f"), rgb("8a5a24"), rgb("7a4a22"))

    def pic(s):
        s.line([(44, 84), (64, 64), (84, 44)], 7, rgb("9ff5e8") if glow else WHITE)
        if glow:
            for x, y in ((40, 44), (88, 82), (82, 36)):
                s.paint(disc(x, y, 3.4, n=8), rgb("d6fff6"), smooth=False)
    return frame(rim, lo, inner, pic)


# ---------------------------------------------------------------- fire and rockets

def flame(s_col, m_col, c_col):
    a = Art()
    f = a.shape(path([(30, 92), (18, 62), (36, 42), (40, 56), (56, 8), (72, 42), (84, 24), (98, 60), (110, 92)], [(110, 92), (30, 92)]), s_col)
    f.cel(dark(s_col), 6).paint(curve([(42, 92), (40, 70), (54, 58), (60, 68), (72, 50), (84, 72), (86, 92)]), m_col).paint(curve([(54, 92), (56, 76), (66, 70), (74, 92)]), c_col).ink(5)
    return a


def campfire(soul=False):
    s_col, m_col, c_col = (rgb("3fd8e8"), rgb("9ff5f0"), WHITE) if soul else (rgb("ff8a1f"), rgb("ffd23a"), WHITE)
    a = flame(s_col, m_col, c_col)
    for p, q in (((8, 118), (96, 88)), ((32, 88), (120, 118))):
        lg = a.shape(ribbon([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], 9), rgb("7a5636"))
        lg.cel(rgb("4c331c"), 4).line([(p[0] + 10, p[1] - 2), (q[0] - 10, q[1] + 2)], 2.2).ink(5)
    return a.finish()


def fire_charge():
    a = Art()
    s = a.blob(disc(64, 66, 50, n=12), rgb("3a2a22"), rgb("1f1610"), 8)
    for p in ([(36, 52), (54, 62), (70, 44)], [(50, 92), (70, 74), (92, 78)], [(84, 36), (92, 56)]):
        s.line(p, 7, rgb("ff8a1f"))
        s.line(p, 3, rgb("ffe24a"))
    s.ink(6)
    return a.finish()


def firework_rocket():
    a = Art()
    a.stroke([(64, 92), (70, 110), (60, 126)], 4.4, rgb("e8c88a"))
    s = a.shape([(38, 42), (90, 42), (90, 100), (38, 100)], rgb("d8352a"))
    s.cel(rgb("97201a"), 7).paint([(30, 62), (98, 62), (98, 78), (30, 78)], WHITE, smooth=False).paint([(46, 42), (54, 42), (54, 90), (46, 90)], rgb("f06a5a"), smooth=False).ink(6)
    c = a.shape([(64, 4), (98, 44), (30, 44)], rgb("f2f2ea"))
    c.cel(rgb("c8c8c0"), 4).ink(5.5)
    return a.finish()


def firework_star():
    a = Art(ink=GREY_INK)
    s = a.blob(disc(64, 66, 46, n=12), grey(170), grey(115), 7)
    s.gloss(38, 50, 12, -.8, 4, grey(235), False).ink(6)
    return a.finish()


def firework_star_overlay():
    a = Art(ink=GREY_INK)
    for x, y, r in ((42, 44, 8), (80, 40, 7), (88, 76, 9), (54, 82, 8), (66, 60, 6)):
        a.shape(disc(x, y, r, n=9), grey(235)).ink(3)
    return a.finish()


def nether_star():
    a = Art()
    pts = []
    for i in range(16):
        r = 60 if i % 4 == 0 else (28 if i % 4 == 2 else 15)
        ang = math.radians(i * 22.5 - 90)
        pts.append((64 + r * math.cos(ang), 64 + r * math.sin(ang)))
    s = a.shape(pts, rgb("fff6c8"))
    s.cel(rgb("d8c48a"), 4).paint(disc(64, 64, 12, n=12), WHITE, smooth=False).ink(5)
    return a.finish()


def end_crystal():
    a = Art()
    s = a.shape([(64, 6), (108, 46), (64, 86), (20, 46)], rgb("e0a8f0"))
    s.paint([(64, 6), (108, 46), (64, 86)], rgb("a860c8"), smooth=False).paint([(46, 24), (60, 14), (56, 40), (38, 44)], WHITE, smooth=False)
    s.line([(20, 46), (108, 46)], 2.6, smooth=False).line([(64, 6), (64, 86)], 2.6, smooth=False)
    s.paint(disc(64, 46, 9, n=10), rgb("d8352a"), smooth=False).ink(5.5)
    b = a.shape([(26, 94), (102, 94), (112, 122), (16, 122)], rgb("3a3a42"))
    b.cel(rgb("1f1f26"), 4).line([(30, 100), (98, 100)], 3, rgb("7a7a86"), smooth=False).ink(5)
    return a.finish()


# ---------------------------------------------------------------- one-offs

def book_cover(col, lo, hi, emblem):
    a = Art()
    pages = a.shape([(30, 16), (116, 24), (120, 116), (34, 124)], rgb("fff6df"))
    for y in (56, 72, 88, 104):
        pages.line([(100, y), (120, y)], 1.8, smooth=False)
    pages.ink(4.5)
    c = a.shape(curve([(14, 10), (60, 6), (106, 12), (108, 60), (112, 106), (62, 110), (20, 116), (16, 60)], n=8), col)
    c.paint([(112, 8), (100, 60), (108, 110), (50, 114), (130, 130), (130, 0)], lo)
    c.paint([(0, 0), (30, 0), (30, 130), (0, 130)], dark(lo), smooth=False)
    c.line([(31, 8), (32, 60), (35, 116)], 3)
    c.paint(curve([(46, 16), (70, 13), (88, 16), (70, 19)]), hi, smooth=False)
    emblem(c)
    c.ink(6)
    return a


def enchanted_book():
    def e(c):
        c.paint(curve([(68, 34), (90, 58), (68, 86), (46, 58)]), rgb("c86ae8"), smooth=False)
        c.paint(curve([(68, 46), (78, 58), (68, 72), (58, 58)]), rgb("ffe24a"), smooth=False)
    a = book_cover(rgb("b02a4a"), rgb("741532"), rgb("e86a88"), e)
    sparkle(a, 104, 24, 10, rgb("e8c8ff"))
    sparkle(a, 20, 96, 7, rgb("e8c8ff"))
    return a.finish()


def knowledge_book():
    def e(c):
        c.paint(disc(68, 56, 22, n=14), rgb("f4d27a"), smooth=False)
        c.line([(68, 40), (68, 72)], 3, taper=False, smooth=False).line([(54, 56), (82, 56)], 3, taper=False, smooth=False)
    return book_cover(rgb("3f8a4a"), rgb("24602e"), rgb("8ad08a"), e).finish()


def writable_book():
    def e(c):
        c.paint(curve([(44, 28), (70, 26), (92, 30), (92, 62), (68, 60), (46, 62)]), rgb("fff6df"), smooth=False)
    a = book_cover(rgb("a8552a"), rgb("7a3517"), rgb("d98a5a"), e)
    q = a.shape(path([(26, 118), (60, 74), (104, 18)], [(104, 18), (106, 54), (72, 82)], [(72, 82), (26, 118)]), WHITE)
    q.cel(rgb("c2c9d2"), 4).line([(30, 114), (66, 72), (98, 28)], 2.6).ink(4.5)
    return a.finish()


def written_book():
    def e(c):
        c.paint(curve([(44, 28), (70, 26), (92, 30), (92, 62), (68, 60), (46, 62)]), rgb("f4d27a"), smooth=False)
        c.line([(52, 38), (70, 37), (84, 39)], 2.6).line([(52, 50), (66, 49), (78, 51)], 2.6)
        c.paint(disc(84, 92, 9, n=10), rgb("d8352a"), smooth=False)
    return book_cover(rgb("8a3f2a"), rgb("5e2416"), rgb("c87858"), e).finish()


def bottle_item(fill, lo, cap=None, stars=False):
    a = Art()
    BOT = [(50, 30), (78, 30), (79, 48), (108, 68), (112, 96), (92, 120), (36, 120), (16, 96), (20, 68), (49, 48)]
    s = a.shape(curve(BOT), rgb("dcefff"))
    s.paint([(0, 66), (40, 60), (88, 64), (128, 60), (128, 128), (0, 128)], fill)
    s.paint([(128, 62), (106, 92), (80, 110), (30, 118), (30, 135), (128, 135)], lo)
    if stars:
        for x, y in ((60, 90), (84, 80), (44, 100)):
            s.paint(disc(x, y, 3.6, n=8), WHITE, smooth=False)
    s.paint(curve([(30, 76), (36, 68), (42, 70), (36, 84), (30, 96), (26, 90)]), WHITE, smooth=False)
    s.line([(58, 34), (58, 50)], 3, WHITE).ink(6)
    a.shape(curve([(44, 24), (64, 21), (84, 24), (84, 33), (64, 36), (44, 33)]), rgb("dcefff")).ink(4.5)
    c = a.shape(curve([(50, 8), (78, 8), (80, 22), (48, 22)]), cap or rgb("d99a52"))
    c.ink(4.5)
    return a.finish()


def ominous_bottle():
    a = Art()
    s = a.shape(curve([(46, 28), (82, 28), (86, 46), (106, 66), (104, 104), (84, 122), (44, 122), (24, 104), (22, 66), (42, 46)]), rgb("2a2a3a"))
    s.cel(rgb("14141f"), 8).paint(disc(64, 82, 18, n=12), rgb("3fd0c0"), smooth=False)
    for x, y in ((56, 78), (72, 78)):
        s.paint(disc(x, y, 4.5, n=8), INK, smooth=False)
    s.line([(54, 92), (74, 92)], 3, taper=False, smooth=False).ink(6)
    a.blob([(46, 8), (82, 8), (84, 28), (44, 28)], rgb("c8392b"), shift=3).ink(4.5)
    return a.finish()


def key(col, lo, hi):
    a = Art()
    P = axis((36, 92), (96, 14))
    s = a.shape(ribbon([(48, 80), (70, 50), (98, 12)], 7), col)
    s.cel(lo, 3.5)
    s.ink(5)
    for t in (.72, .88):
        tooth = a.shape([P(t, 0), P(t, 20), P(t + .08, 20), P(t + .08, 0)], col)
        tooth.cel(lo, 2).ink(4)
    ring = a.shape(disc(36, 94, 24, n=18), col)
    ring.cel(lo, 4).paint(disc(36, 94, 11, n=14), CLEAR, smooth=False)
    a.outline(disc(36, 94, 24, n=18), 5.5)
    a.outline(disc(36, 94, 11, n=14), 3.6)
    return a.finish()


def name_tag():
    a = Art()
    s = a.shape(path([(28, 62), (64, 26)], [(64, 26), (116, 26)], [(116, 26), (124, 34), (124, 88), (116, 96)], [(116, 96), (64, 96)], [(64, 96), (28, 62)]), rgb("f4e6c4"))
    s.cel(rgb("c8ae7c"), 5).line([(68, 48), (108, 48)], 2.8).line([(68, 66), (100, 66)], 2.8)
    s.paint(disc(50, 62, 7, n=10), CLEAR, smooth=False).ink(5.5)
    a.outline(disc(50, 62, 7, n=10), 3)
    a.stroke([(48, 60), (28, 38), (8, 46), (14, 74), (40, 66)], 4.5)
    return a.finish()


def saddle():
    a = Art()
    a.stroke([(40, 92), (40, 122)], 8, taper=False, smooth=False)
    a.stroke([(40, 92), (40, 122)], 4, rgb("6d3e18"), taper=False, smooth=False)
    a.blob([(30, 116), (50, 116), (50, 126), (30, 126)], rgb("cfd8e0"), shift=2).ink(3.2)
    s = a.blob([(6, 62), (22, 30), (44, 36), (64, 56), (90, 36), (120, 22), (122, 48), (104, 84), (70, 98), (24, 100)], rgb("c47a3a"), rgb("8a4f20"), 8)
    s.paint(curve([(30, 44), (42, 46), (56, 62), (44, 66)]), rgb("eeb074"), smooth=False)
    s.line([(14, 76), (60, 84), (112, 56)], 2.6).ink(6)
    return a.finish()


def lead():
    a = Art()
    pts = [(24, 38), (14, 62), (30, 84), (58, 88), (80, 74), (86, 50), (66, 38), (48, 50), (56, 68), (92, 96), (112, 114)]
    a.stroke(pts, 10, taper=False)
    a.stroke(pts, 5.4, rgb("a8703c"), taper=False)
    k = a.blob(disc(28, 30, 11, n=10), rgb("8a5a24"), shift=3)
    k.ink(4.5)
    return a.finish()


def goat_horn():
    """Wide mouth at the top left, curling down to a tip on the right, as in vanilla."""
    a = Art()
    s = a.shape(ribbon([(24, 18), (28, 62), (56, 96), (96, 100), (122, 74)], lambda t: 19 - 17 * t), rgb("c8b89a"))
    s.cel(rgb("8e7e62"), 5)
    for p, q in (((8, 42), (46, 40)), ((14, 74), (50, 62)), ((40, 104), (68, 82)), ((86, 116), (92, 90))):
        s.line([p, q], 2.8)
    s.line([(14, 24), (18, 56), (40, 84)], 3, rgb("efe4c8")).ink(5.5)
    mouth = a.shape(disc(24, 16, 19, n=18, ry=9), rgb("3a2c1a"))
    mouth.ink(4.5)
    return a.finish()


def nautilus_shell():
    a = Art()
    s = a.blob(disc(64, 66, 54, n=20), rgb("f4e6c8"), rgb("c8ae7c"), 8)
    for i in range(6):
        ang = math.radians(i * 55 - 40)
        s.line([(64 + 12 * math.cos(ang), 66 + 12 * math.sin(ang)), (64 + 30 * math.cos(ang + .6), 66 + 30 * math.sin(ang + .6)), (64 + 52 * math.cos(ang + .9), 66 + 52 * math.sin(ang + .9))], 5, rgb("c8703a"))
    s.line([(44, 66), (52, 44), (78, 44), (88, 68), (70, 90), (50, 80), (56, 62), (70, 62), (70, 72)], 3)
    s.ink(6)
    return a.finish()


def heart_of_the_sea():
    a = Art()
    s = a.blob([(64, 26), (84, 10), (112, 22), (118, 54), (96, 90), (64, 118), (32, 90), (10, 54), (16, 22), (44, 10)], rgb("2fa8d8"), rgb("15608c"), 8)
    s.paint(curve([(64, 40), (84, 34), (92, 54), (78, 76), (64, 88), (50, 76), (36, 54), (44, 34)]), rgb("9fe8f4"), smooth=False)
    s.paint(disc(64, 58, 12, n=12), rgb("15608c"), smooth=False).paint(disc(62, 56, 5, n=8), WHITE, smooth=False)
    s.gloss(26, 40, 12, -.9, 5).ink(6)
    return a.finish()


def honeycomb():
    a = Art()
    s = a.shape([(20, 40), (56, 16), (98, 16), (118, 54), (100, 100), (62, 120), (26, 100)], rgb("ffb52a"))
    s.cel(rgb("c87a14"), 7)
    for x, y in ((46, 42), (82, 42), (64, 72), (36, 76), (92, 76)):
        h = [(x + 14 * math.cos(math.radians(a2)), y + 14 * math.sin(math.radians(a2))) for a2 in range(30, 390, 60)]
        s.paint(h, rgb("ffd86a"), smooth=False)
        s.line(h + [h[0]], 3, smooth=False, taper=False)
    s.ink(6)
    return a.finish()


def ink_sac(body, lo, drip):
    a = Art()
    s = a.blob([(22, 72), (40, 40), (78, 28), (112, 44), (112, 76), (84, 98), (44, 100)], body, lo, 8)
    s.gloss(44, 52, 16, -.5, 5, drip).ink(6)
    a.blob([(30, 96), (44, 96), (46, 112), (36, 124), (26, 112)], drip, shift=2).ink(4)
    a.blob([(66, 98), (76, 96), (78, 108), (70, 116), (62, 108)], drip, shift=2).ink(3.4)
    return a.finish()


def tear():
    a = Art()
    s = a.shape(path([(64, 6), (96, 60), (92, 96), (64, 118), (36, 96), (32, 60), (64, 6)]), rgb("c8f0ff"))
    s.cel(rgb("6ab4d8"), 7).paint(curve([(48, 62), (56, 50), (58, 56), (52, 78)]), WHITE, smooth=False).ink(5.5)
    return a.finish()


def shard(base, lo, hi, pts=None):
    a = Art()
    pts = pts or [(30, 22), (72, 8), (112, 40), (98, 104), (50, 118), (16, 76)]
    s = a.shape(pts, base)
    s.cel(lo, 9)
    s.paint([pts[0], pts[1], (70, 40), (36, 52)], hi, smooth=False)
    s.line([(36, 52), (70, 40), (98, 62)], 2.8, smooth=False).line([(70, 40), (64, 86)], 2.8, smooth=False).ink(5.5)
    return a.finish()


def crystals(base, lo, seed):
    a = Art()
    r = random.Random(seed)
    for x, y in ((30, 50), (68, 34), (96, 62), (48, 88), (84, 96)):
        ang = r.uniform(0, 3)
        pts = [(x + 15 * math.cos(ang + i * 1.3), y + 13 * math.sin(ang + i * 1.3)) for i in range(5)]
        s = a.shape(pts, base)
        s.cel(lo, 4).paint([pts[0], pts[1], (x, y)], WHITE, smooth=False).ink(4)
    return a.finish()


def scute(base, lo, hi):
    a = Art()
    s = a.shape([(44, 16), (84, 16), (112, 54), (96, 96), (64, 114), (32, 96), (16, 54)], base)
    s.cel(lo, 7)
    s.paint([(44, 16), (84, 16), (72, 38), (54, 38)], hi, smooth=False)
    s.line([(54, 38), (72, 38), (84, 66), (64, 88), (44, 66), (54, 38)], 2.8, smooth=False, taper=False).ink(6)
    return a.finish()


def rabbit_foot():
    a = Art()
    s = a.blob([(96, 10), (118, 18), (108, 52), (88, 92), (64, 118), (30, 122), (22, 98), (52, 74), (76, 42)], rgb("c8a478"), rgb("96744e"), 7)
    for p in ([(34, 112), (44, 100)], [(46, 118), (54, 104)], [(24, 102), (36, 92)]):
        s.line(p, 2.6)
    s.ink(6)
    a.blob([(90, 4), (122, 8), (120, 24), (90, 22)], rgb("d8352a"), shift=2).ink(4)
    return a.finish()


def rabbit_hide():
    a = Art()
    s = a.blob([(46, 8), (62, 22), (82, 8), (86, 40), (114, 56), (92, 80), (98, 118), (64, 104), (30, 118), (36, 80), (14, 56), (42, 40)], rgb("b8926a"), rgb("86664a"), 7)
    s.paint(curve([(40, 54), (54, 48), (52, 60), (42, 72)]), rgb("e0c098"), smooth=False)
    s.line([(64, 40), (64, 86)], 2.6).ink(6)
    return a.finish()


def membrane():
    a = Art()
    s = a.shape(path([(10, 24), (40, 14), (82, 18), (118, 34)], [(118, 34), (110, 62), (118, 96)], [(118, 96), (90, 90), (70, 112)], [(70, 112), (54, 90), (20, 104)], [(20, 104), (26, 64), (10, 24)]), rgb("b8b0d0"))
    s.cel(rgb("807aa0"), 7)
    for q in ([(30, 26), (44, 60), (40, 90)], [(62, 22), (68, 60), (70, 98)], [(94, 28), (92, 60), (102, 84)]):
        s.line(q, 2.6)
    s.ink(6)
    return a.finish()


def shulker_shell():
    a = Art()
    s = a.blob([(8, 96), (14, 46), (42, 18), (86, 18), (114, 46), (120, 96), (64, 112)], rgb("9a6aa0"), rgb("66456e"), 9)
    s.line([(14, 70), (64, 82), (114, 70)], 3).paint(curve([(26, 56), (40, 34), (56, 28), (46, 44), (34, 62)]), rgb("d0a0d8"), smooth=False).ink(6)
    return a.finish()


def turtle_egg():
    a = Art()
    for x, y, r in ((42, 70, 26), (88, 82, 24)):
        s = a.blob(disc(x, y, r, n=14, ry=r * 1.25), rgb("f4f0dc"), rgb("c8c0a0"), 5)
        for dx, dy in ((-8, -12), (8, 2), (-4, 16)):
            s.paint(disc(x + dx, y + dy, 3.4, n=8), rgb("8ac08a"), smooth=False)
        s.ink(5.5)
    return a.finish()


def sniffer_egg():
    a = Art()
    s = a.blob(disc(64, 66, 52, n=16, ry=48), rgb("b8483a"), rgb("7a2a22"), 9)
    s.line([(16, 44), (64, 66), (110, 40)], 9, rgb("2f7a4a")).line([(20, 90), (64, 96), (106, 84)], 9, rgb("2f7a4a"))
    s.gloss(34, 40, 12, -.8, 4).ink(6)
    return a.finish()


def wind_charge():
    a = Art()
    s = a.blob(disc(64, 64, 46, n=14), rgb("d8e8ff"), rgb("8aa4d0"), 8)
    s.line([(28, 64), (50, 44), (80, 46), (92, 68), (72, 84), (54, 72), (64, 60), (76, 66)], 4, rgb("6a84b8"))
    s.ink(6)
    for p in ([(6, 40), (18, 30)], [(112, 96), (122, 84)], [(14, 104), (24, 112)]):
        a.stroke(p, 4, rgb("d8e8ff"), smooth=False)
    return a.finish()


def rod(base, lo, hi):
    a = Art()
    s = a.shape(ribbon([(14, 116), (60, 70), (114, 14)], 7.5), base)
    s.cel(lo, 5)
    s.line([(30, 92), (52, 70), (90, 32)], 3, hi)
    for t in (0, 1, 2):
        s.line([(30 + t * 28, 84 - t * 28), (44 + t * 28, 98 - t * 28)], 2.6)
    s.ink(5.5)
    return a.finish()


def bait_rod(bait):
    a = Art()
    a.stroke([(112, 18), (124, 60), (106, 84)], 2.6, taper=False)
    s = a.shape(ribbon([(10, 120), (56, 72), (114, 12)], lambda t: 5.5 - 3 * t), WOOD[0])
    s.cel(WOOD[1], 3).ink(4.5)
    bait(a)
    return a.finish()


def bait_carrot(a):
    r = a.shape(path([(84, 124), (84, 92), (104, 76), (120, 92), (110, 110), (84, 124)]), rgb("ff8f1f"))
    r.cel(rgb("d9600f"), 3).ink(4)
    a.blob([(104, 76), (108, 62), (120, 66), (116, 84)], rgb("6cc92e"), shift=2).ink(3.4)


def bait_fungus(a):
    a.stroke([(102, 84), (104, 110)], 5, rgb("4fc0a0"), taper=False)
    c = a.blob([(82, 94), (92, 74), (112, 70), (124, 88), (112, 98)], rgb("2f8a84"), shift=3)
    c.paint(disc(102, 84, 3.4, n=8), rgb("ff8a1f"), smooth=False).ink(4)


def bamboo():
    a = Art()
    s = a.shape(ribbon([(20, 118), (64, 70), (110, 18)], 8.5), rgb("8ac83a"))
    s.cel(rgb("548a22"), 5).line([(34, 96), (58, 70), (88, 36)], 3, rgb("c8f07a"))
    for t in (0, 1, 2):
        s.line([(30 + t * 30, 94 - t * 34), (46 + t * 30, 110 - t * 34)], 3, taper=False, smooth=False)
    s.ink(5.5)
    leaf = a.blob([(70, 54), (92, 72), (112, 68), (92, 52)], rgb("6cc92e"), shift=2)
    leaf.ink(3.6)
    return a.finish()


def sugar_cane():
    a = Art()
    for x, tilt in ((40, -6), (68, 2), (94, 10)):
        s = a.shape(ribbon([(x, 122), (x + tilt * .5, 66), (x + tilt, 12)], 7), rgb("9fd86a"))
        s.cel(rgb("5e9a3a"), 3.5)
        for y in (36, 66, 96):
            s.line([(x - 10, y), (x + 10, y)], 2.6, taper=False, smooth=False)
        s.ink(4.5)
    return a.finish()


def plant_tuft(cols, seed, n=6, h=86):
    a = Art()
    r = random.Random(seed)
    for i in range(n):
        x = 18 + (92 * i) / max(n - 1, 1)
        top = (x + r.uniform(-18, 18), 118 - h * r.uniform(.6, 1))
        s = a.shape(ribbon([(x, 122), ((x + top[0]) / 2 + r.uniform(-6, 6), (122 + top[1]) / 2), top], lambda t: 7 - 6 * t), r.choice(cols))
        s.ink(3.8)
    return a.finish()


def kelp():
    a = Art()
    pts = [(24, 118), (48, 84), (38, 56), (66, 34), (92, 14)]
    s = a.shape(ribbon(pts, lambda t: 13 - 9 * t), rgb("3f8a3a"))
    s.cel(rgb("255e24"), 5).line(pts[:4], 2.4, rgb("8ad05a"))
    for p, q in (((46, 76), (70, 88)), ((42, 56), (20, 40)), ((64, 38), (84, 56))):
        lf = a.shape(ribbon([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], lambda t: 8 * math.sin(math.pi * t)), rgb("56a848"))
        lf.ink(3.4)
    s.ink(5)
    return a.finish()


def flower_set(colour, centre, stems, count):
    a = Art()
    r = random.Random(count)
    spots = [(34, 34), (88, 28), (58, 62), (102, 76), (26, 88), (72, 104)][:count]
    for x, y in spots:
        if stems:
            a.stroke([(x, y), (x + r.uniform(-4, 4), 122)], 4.6, rgb("3b9420"), taper=False)
    for x, y in spots:
        for ang in range(0, 360, 72):
            px, py = x + 10 * math.cos(math.radians(ang)), y + 10 * math.sin(math.radians(ang))
            p = a.blob(disc(px, py, 7, n=9), colour, shift=2)
            p.ink(3)
        a.shape(disc(x, y, 5, n=8), centre).ink(2.6)
    return a.finish()


def leaf_litter():
    a = Art()
    r = random.Random(4)
    for x, y in ((26, 34), (76, 24), (104, 58), (52, 66), (24, 96), (84, 100)):
        ang = r.uniform(0, 3.1)
        dx, dy = math.cos(ang) * 16, math.sin(ang) * 16
        s = a.shape(ribbon([(x - dx, y - dy), (x, y), (x + dx, y + dy)], lambda t: 9 * math.sin(math.pi * t)), r.choice((rgb("c87a2a"), rgb("a85a1f"), rgb("8a4a1a"))))
        s.line([(x - dx, y - dy), (x + dx, y + dy)], 2, smooth=False).ink(3.4)
    return a.finish()


def firefly_bush():
    a = Art()
    r = random.Random(9)
    for i in range(7):
        x = 14 + i * 16
        s = a.shape(ribbon([(64 + (x - 64) * .4, 122), ((64 + x) / 2, 76), (x, 26 + r.uniform(0, 26))], lambda t: 5.5 - 4 * t), rgb("7a8a3a"))
        s.ink(3.2)
    for x, y in ((30, 36), (88, 26), (112, 60), (54, 54)):
        sparkle(a, x, y, 9, INK)
        sparkle(a, x, y, 7, rgb("ffe24a"))
    return a.finish()


def nether_wart():
    a = Art()
    for x, y, r in ((42, 72, 22), (84, 62, 24), (64, 92, 22)):
        s = a.blob(disc(x, y, r, n=10), rgb("c8243a"), rgb("7a1024"), 5)
        s.line([(x - 9, y - 4), (x, y + 3), (x + 9, y - 2)], 2.4).gloss(x - r * .45, y - r * .4, 6, -.8, 2.8, rgb("ff8a8a"), False).ink(4.5)
    return a.finish()


def propagule():
    """A green pod hanging from a sprout with two small leaves on top, as in vanilla."""
    a = Art()
    st = a.shape(ribbon([(62, 44), (64, 78), (66, 122)], lambda t: 9 - 3 * t), rgb("6cc94e"))
    st.cel(rgb("3b8a2c"), 3.5).line([(60, 56), (62, 96)], 2.6, rgb("c0f08a")).ink(5)
    for pts, c in (([(60, 44), (50, 22), (26, 16), (32, 40), (46, 50)], rgb("6cc92e")), ([(66, 42), (72, 18), (104, 8), (100, 32), (78, 48)], rgb("3b9420"))):
        lf = a.blob(pts, c, shift=3)
        lf.line([pts[0], pts[2]], 2.2, smooth=False).ink(4.5)
    return a.finish()


def pitcher_pod():
    a = Art()
    a.stroke([(84, 22), (100, 8)], 5, rgb("6d4218"))
    s = a.blob([(84, 22), (100, 40), (92, 80), (66, 110), (32, 116), (30, 86), (48, 50)], rgb("9a6a3a"), rgb("6d4218"), 8)
    s.line([(44, 94), (64, 72), (80, 40)], 2.8).gloss(46, 64, 12, -1, 4, rgb("d8a86a"), False).ink(6)
    return a.finish()


def pitcher_plant():
    a = Art()
    b = a.blob([(30, 46), (46, 30), (84, 30), (100, 48), (96, 110), (64, 122), (34, 110)], rgb("8a6ad8"), rgb("5a3f9a"), 8)
    b.paint(disc(64, 40, 32, n=16, ry=10), rgb("2a1f4a"), smooth=False)
    b.line([(46, 56), (44, 100)], 2.8, rgb("c8b4f4")).line([(82, 58), (84, 96)], 2.8).ink(6)
    for pts, c in (([(50, 32), (42, 8), (64, 4), (70, 28)], rgb("6cc92e")), ([(76, 30), (92, 12), (112, 22), (96, 40)], rgb("3b9420"))):
        a.blob(pts, c, shift=3).ink(4)
    return a.finish()


def seagrass():
    return plant_tuft((rgb("56a848"), rgb("3f8a3a"), rgb("7ac85e")), 2, 6, 100)


def nether_sprouts():
    return plant_tuft((rgb("3fc0a8"), rgb("2a9a88"), rgb("7ae8d0")), 5, 7, 56)


def sea_pickle():
    a = Art()
    s = a.blob([(42, 42), (84, 42), (90, 74), (86, 118), (40, 118), (36, 74)], rgb("6a7a2c"), rgb("3f4a18"), 7)
    for y in (58, 76, 94):
        s.line([(40, y), (64, y + 3), (88, y)], 2.4)
    s.ink(6)
    t = a.shape(ribbon([(64, 44), (64, 26), (66, 10)], 5), rgb("c8f07a"))
    t.ink(4)
    sparkle(a, 66, 14, 9, rgb("fff6b8"))
    return a.finish()


def pointed_dripstone():
    a = Art()
    s = a.shape([(38, 8), (92, 8), (86, 48), (74, 86), (62, 124), (52, 86), (42, 48)], rgb("a8846a"))
    s.cel(rgb("745a48"), 7).line([(54, 18), (56, 50), (62, 92)], 3, rgb("d8b89c")).ink(5.5)
    return a.finish()


def sulfur_spike():
    """It hangs: wide and lumpy at the top, narrowing to a drip at the bottom, as in vanilla."""
    a = Art()
    s = a.shape(curve([(26, 10), (64, 4), (102, 10), (108, 34), (92, 48), (84, 74), (70, 92), (64, 124), (58, 92), (44, 74), (36, 48), (20, 34)]), rgb("e8e070"))
    s.cel(rgb("a8a03a"), 7).line([(38, 18), (42, 40), (54, 66)], 3.4, rgb("fffac8")).line([(66, 22), (72, 38)], 2.6).line([(50, 46), (60, 58)], 2.4).ink(5.5)
    return a.finish()


def cocoa():
    a = Art()
    for x, y, r, tilt in ((44, 44, 24, 1), (84, 82, 26, -1)):
        s = a.blob(disc(x, y, r, n=14, ry=r * 1.2), rgb("a8642a"), rgb("6d3e18"), 5)
        for dx in (-9, 0, 9):
            s.line([(x + dx, y - r), (x + dx, y + r)], 2.4)
        s.ink(5)
    return a.finish()


def seed_set(cols, seed, pts=None):
    a = Art()
    r = random.Random(seed)
    for x, y in pts or [(30, 34), (70, 22), (104, 44), (52, 62), (88, 80), (24, 88), (60, 106), (108, 104)]:
        a.blob(disc(x, y, 7.5, n=9, ry=10.5), r.choice(cols), shift=2.5).ink(3.6)
    return a.finish()


def dust(cols, seed):
    from gen_items import pile
    return pile(cols, seed)


def clump(base, lo, hi):
    a = Art()
    for x, y, r in ((42, 58, 28), (84, 50, 28), (64, 84, 32)):
        s = a.blob(disc(x, y, r, n=9), base, lo, 6)
        s.gloss(x - r * .4, y - r * .35, r * .35, -.8, 4, hi, False).ink(5)
    return a.finish()


def magma_cream():
    a = Art()
    s = a.blob(disc(64, 66, 50, n=12), rgb("e8701f"), rgb("a83a10"), 9)
    s.paint(disc(70, 74, 24, n=11), rgb("ffcf3a"), smooth=False)
    s.line([(60, 52), (64, 72), (84, 78)], 3, rgb("a83a10")).gloss(32, 48, 14, -.9, 5).ink(6)
    return a.finish()


def fermented_eye():
    a = Art()
    s = a.blob(disc(64, 62, 46, n=14), rgb("9a5a3a"), rgb("5e3320"), 8)
    s.paint(disc(64, 60, 20, n=14), rgb("c8e04a"), smooth=False).paint(disc(64, 60, 9, n=10), INK, smooth=False)
    for x, y in ((28, 40), (96, 34), (32, 84), (92, 88)):
        s.paint(disc(x, y, 6, n=8), rgb("8a2f3a"), smooth=False)
    s.gloss(52, 48, 6, -.8, 3).ink(6)
    a.blob([(48, 104), (60, 102), (62, 118), (54, 124), (46, 116)], rgb("c8e04a"), shift=2).ink(3.4)
    return a.finish()


def armor_stand():
    a = Art()
    W0, L0 = rgb("c98a3f"), rgb("8a5a24")
    for pts in ([(58, 8), (70, 8), (70, 104), (58, 104)], [(20, 38), (108, 38), (108, 50), (20, 50)], [(32, 68), (96, 68), (96, 78), (32, 78)], [(14, 106), (114, 106), (114, 122), (14, 122)]):
        s = a.shape(pts, W0)
        s.cel(L0, 3).ink(4.5)
    return a.finish()


def barrier():
    a = Art()
    s = a.shape(disc(64, 64, 58, n=30), rgb("e0241c"))
    s.cel(rgb("97141a"), 5)
    s.paint(disc(64, 64, 38, n=26), CLEAR, smooth=False)
    a.stroke([(32, 36), (96, 92)], 18, rgb("e0241c"), taper=False, smooth=False)
    a.outline(disc(64, 64, 58, n=30), 5.5)
    a.outline(disc(64, 64, 38, n=26), 3.6)
    return a.finish()


def structure_void():
    a = Art()
    for p in ([(20, 20), (108, 108)], [(108, 20), (20, 108)]):
        a.stroke(p, 18, taper=False, smooth=False)
        a.stroke(p, 10, rgb("3fc0d0"), taper=False, smooth=False)
    a.outline([(10, 10), (118, 10), (118, 118), (10, 118)], 4)
    return a.finish()


def comparator():
    a = Art()
    s = a.shape([(8, 72), (64, 44), (120, 72), (64, 104)], rgb("c8c8c0"))
    s.cel(rgb("8a8a84"), 5)
    s.line([(30, 72), (64, 54), (98, 72)], 3, rgb("c8392b")).ink(5.5)
    for x, y in ((36, 56), (92, 56), (64, 84)):
        t = a.shape(ribbon([(x, y + 16), (x, y)], 5.5), rgb("d8352a"))
        t.ink(4)
        a.blob(disc(x, y - 2, 7, n=9), rgb("ff5a3a"), shift=2).ink(3.4)
    return a.finish()


def repeater():
    a = Art()
    s = a.shape([(8, 80), (64, 52), (120, 80), (64, 110)], rgb("c8c8c0"))
    s.cel(rgb("8a8a84"), 5)
    s.line([(24, 80), (64, 80), (104, 80)], 3.4, rgb("c8392b")).ink(5.5)
    for x, y in ((40, 66), (88, 66)):
        t = a.shape(ribbon([(x, y + 16), (x, y)], 5.5), rgb("d8352a"))
        t.ink(4)
        a.blob(disc(x, y - 2, 7, n=9), rgb("ff5a3a"), shift=2).ink(3.4)
    return a.finish()


def totem():
    a = Art()
    for m in (1, -1):
        a.blob([(64 - m * 26, 62), (64 - m * 56, 52), (64 - m * 58, 72), (64 - m * 28, 80)], rgb("ffcf3a"), rgb("d98a14"), 3).ink(4.5)
    s = a.blob([(36, 28), (92, 28), (94, 72), (84, 76), (84, 122), (44, 122), (44, 76), (34, 72)], rgb("ffcf3a"), rgb("d98a14"), 7)
    for x in (50, 78):
        s.paint(disc(x, 48, 7, n=8), rgb("2fb868"), smooth=False)
    s.line([(50, 62), (64, 68), (78, 62)], 3)
    s.paint([(56, 84), (72, 84), (72, 108), (56, 108)], rgb("d98a14"), smooth=False)
    s.line([(46, 80), (82, 80)], 2.6, taper=False, smooth=False).ink(6)
    a.blob([(40, 8), (88, 8), (92, 30), (36, 30)], rgb("fff0a8"), rgb("d98a14"), 3).ink(4.5)
    return a.finish()


def spyglass():
    a = Art()
    P = axis((16, 112), (112, 16))
    s = a.shape(ribbon([P(.02), P(.25), P(.5)], 11), rgb("c8703a"))
    s.cel(rgb("8a4424"), 5).line([P(.08, -6), P(.42, -6)], 3, rgb("ffb878")).ink(5.5)
    t = a.shape(ribbon([P(.46), P(.7), P(.92)], 15), rgb("f2b632"))
    t.cel(rgb("b5801a"), 6).line([P(.54, -9), P(.86, -9)], 3, rgb("fff0a8")).ink(5.5)
    a.shape(ribbon([P(.9), P(1)], 15), rgb("bde4f4")).ink(5)
    return a.finish()


def bucket_mob(contents, creature, lo=None, bits=()):
    return over(bucket(contents, lo, bits), creature())


def mob_cod():
    a = Art()
    s = a.blob([(30, 44), (52, 24), (84, 28), (96, 36), (84, 50), (52, 54)], rgb("c2a57a"), rgb("8a7050"), 3)
    s.paint(disc(46, 36, 4, n=8), INK, smooth=False).ink(4.5)
    a.shape([(92, 36), (112, 22), (108, 46)], rgb("8a7050")).ink(3.8)
    return a.finish()


def mob_fish(body, fin, bars=None):
    a = Art()
    a.shape([(90, 36), (112, 20), (110, 48)], rgb(fin)).ink(3.8)
    s = a.blob([(30, 42), (52, 24), (84, 26), (96, 36), (84, 50), (52, 54)], rgb(body), shift=3)
    if bars:
        for x in (58, 74):
            s.line([(x, 24), (x, 54)], 6, rgb(bars), taper=False, smooth=False)
    s.paint(disc(44, 36, 4.5, n=8), INK, smooth=False).ink(4.5)
    return a.finish()


def mob_puffer():
    a = Art()
    for ang in range(0, 360, 45):
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        a.shape([(64 + 22 * c - 4 * sn, 34 + 18 * sn + 4 * c), (64 + 34 * c, 34 + 28 * sn), (64 + 22 * c + 4 * sn, 34 + 18 * sn - 4 * c)], rgb("fff0a8")).ink(2.6)
    s = a.blob(disc(64, 34, 24, n=14, ry=20), rgb("f6c63a"), shift=3)
    s.paint(disc(54, 32, 3.6, n=8), INK, smooth=False).paint(disc(74, 32, 3.6, n=8), INK, smooth=False).ink(4.5)
    return a.finish()


def mob_axolotl():
    a = Art()
    for m in (1, -1):
        a.shape([(64 - m * 22, 28), (64 - m * 40, 10), (64 - m * 36, 34)], rgb("e05a90")).ink(3.4)
    s = a.blob(disc(64, 32, 28, n=14, ry=20), rgb("ffa8d0"), shift=3)
    s.paint(disc(50, 30, 3.8, n=8), INK, smooth=False).paint(disc(78, 30, 3.8, n=8), INK, smooth=False)
    s.line([(54, 40), (64, 44), (74, 40)], 2.4).ink(4.5)
    return a.finish()


def mob_tadpole():
    a = Art()
    a.stroke([(76, 34), (96, 42), (112, 30)], 6, rgb("4a3220"))
    s = a.blob(disc(58, 34, 18, n=12, ry=14), rgb("6a4a30"), shift=3)
    s.paint(disc(52, 32, 3.6, n=8), WHITE, smooth=False).ink(4.2)
    return a.finish()


def mob_cube():
    a = Art()
    s = a.shape([(38, 12), (90, 12), (96, 58), (32, 58)], rgb("e8e070"))
    s.cel(rgb("a8a03a"), 4).paint(disc(50, 32, 4.2, n=8), INK, smooth=False).paint(disc(78, 32, 4.2, n=8), INK, smooth=False).ink(4.5)
    return a.finish()


# ---------------------------------------------------------------- the list

TEMPLATES = {
    "bolt": ("b06a3a", "3fe3d3"), "coast": ("4a6a5a", "9ff5e8"), "dune": ("c8a86a", "fff0c0"), "eye": ("2a2a3a", "d05af0"),
    "flow": ("8a6ad8", "e8dcff"), "host": ("a8603c", "ffd08a"), "raiser": ("7a5a44", "ffb878"), "rib": ("2a2028", "ff7a3a"),
    "sentry": ("6a7078", "9fd8ff"), "shaper": ("9a7a58", "fff0c0"), "silence": ("0f2a30", "4fe0e8"), "snout": ("2a2028", "ffcf3a"),
    "spire": ("9a6aa0", "f0d8f8"), "tide": ("3fa890", "e0fff4"), "vex": ("6a7078", "d8e8ff"), "ward": ("0f2a30", "4fe0e8"),
    "wayfinder": ("9a7a58", "fff0c0"), "wild": ("4a7a4a", "c8f07a"),
}
DISCS = {"13": "e8dc4a", "5": "1f6a70", "blocks": "e8501f", "bounce": "c8d0d8", "cat": "6acd3a", "chirp": "d8352a", "creator": "e8e0a0",
         "creator_music_box": "e0a040", "far": "9acd3a", "flurry": "4a6ad8", "lava_chicken": "ff8a1f", "mall": "8a5ad8", "mellohi": "d860c8", "otherside": "3fb8d8",
         "pigstep": "c8703a", "precipice": "c86a4a", "relic": "4fc0b0", "stal": "8a8a8a", "strad": "f4f4f4", "tears": "4a8ad8", "wait": "4a70d8",
         "ward": "2f8a4a"}
EXPLORER = ("abandoned_camp", "buried_ancient_city", "buried_mineshaft", "buried_treasure", "buried_trial_chambers", "desert_pyramid",
            "jungle_pyramid", "ocean_monument", "swamp_hut", "warm_ocean_ruins", "woodland_mansion")
PATTERNS = {"bordure_indented": "bordure", "creeper": "creeper", "field_masoned": "field", "flow": "flow", "flower": "flower", "globe": "globe",
            "guster": "guster", "mojang": "thing", "piglin": "piglin", "skull": "skull"}
SHERDS = ("angler", "archer", "arms_up", "blade", "brewer", "burn", "danger", "explorer", "flow", "friend", "guster", "heart", "heartbreak",
          "howl", "miner", "mourner", "plenty", "prize", "scrape", "sheaf", "shelter", "skull", "snort")


def extra():
    items = {}
    for i in range(64):
        items[f"clock_{i:02}"] = lambda i=i: clock(i)
    for i in range(32):
        items[f"compass_{i:02}"] = lambda i=i: compass(i)
        items[f"recovery_compass_{i:02}"] = lambda i=i: compass(i, True)
    for i in range(16):
        items[f"light_{i:02}"] = lambda i=i: light_item(i)
    for n, (base, eye, eyec, back, front) in EGGS.items():
        items[f"{n}_spawn_egg"] = lambda base=base, eye=eye, eyec=eyec, back=back, front=front: spawn_egg(base, eye, eyec, back, front)
    for i, (n, h) in enumerate(DYES.items()):
        c = rgb(h)
        items[f"{n}_bundle"] = lambda c=c: bundle(c)
        items[f"{n}_bundle_open_back"] = lambda c=c: bundle_back(c)
        items[f"{n}_bundle_open_front"] = lambda c=c: bundle_front(c)
        items[f"{n}_candle"] = lambda c=c: candle(c)
        items[f"{n}_cushion"] = lambda c=c: cushion(c)
        items[f"{n}_dye"] = lambda c=c, i=i: dye(c, i)
        items[f"{n}_harness"] = lambda c=c: harness(c)
    leather = rgb("c47a3a")
    items.update({"bundle": lambda: bundle(leather), "bundle_open_back": lambda: bundle_back(leather),
                  "bundle_open_front": lambda: bundle_front(leather), "candle": lambda: candle(rgb("f4e0a8"))})
    for w in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "poplar"):
        items[f"{w}_boat"] = lambda w=w: boat(w)
        items[f"{w}_chest_boat"] = lambda w=w: boat(w, True)
    items["bamboo_raft"] = lambda: boat("bamboo", raft=True)
    items["bamboo_chest_raft"] = lambda: boat("bamboo", True, True)
    for w in WOODS:
        b, lo, hi = pal(WOODS[w])
        items[f"{w}_door"] = lambda b=b, lo=lo, hi=hi: door(b, lo, hi, True)
        items[f"{w}_sign"] = lambda w=w: sign(w)
        items[f"{w}_hanging_sign"] = lambda w=w: hanging_sign(w)
    items["iron_door"] = lambda: door(MAT["iron"][0], MAT["iron"][1], MAT["iron"][2], True, rgb("5a6470"), True)
    for pre, t in COPPER.items():
        b, lo, hi = pal(t)
        items[f"{pre}copper_door"] = lambda b=b, lo=lo, hi=hi: door(b, lo, hi, True, rgb("f2b632"), True)
        items[f"{pre}copper_chain"] = lambda b=b, lo=lo, hi=hi: chain(b, lo, hi)
        items[f"{pre}copper_lantern"] = lambda b=b, lo=lo: lantern(b, lo, rgb("9ff57a"), rgb("2f5a3a"))
    items["iron_chain"] = lambda: chain(*MAT["iron"][:3])
    items["lantern"] = lambda: lantern(rgb("5a6470"), rgb("333a42"), rgb("ffb52a"), rgb("7a3f12"))
    items["soul_lantern"] = lambda: lantern(rgb("5a6470"), rgb("333a42"), rgb("6ae8f0"), rgb("124a58"))
    for n in SHERDS:
        items[f"{n}_pottery_sherd"] = lambda n=n: sherd(n)
    for n, (b, g) in TEMPLATES.items():
        items[f"{n}_armor_trim_smithing_template"] = lambda n=n, b=b, g=g: template(n, rgb(b), rgb(g))
    items["netherite_upgrade_smithing_template"] = lambda: template("upgrade", rgb("3a2e2e"), rgb("ff9a3a"))
    for n, g in PATTERNS.items():
        items[f"{n}_banner_pattern"] = lambda g=g: banner_pattern(g)
    for n in EXPLORER:
        items[f"{n}_map"] = lambda n=n: map_item(MAP_ICONS[n])
    for n, r in VILLAGE.items():
        items[f"{n}_village_map"] = lambda r=r: village_map(r)
    for n, c in DISCS.items():
        items[f"music_disc_{n}"] = lambda c=c: music_disc(c)
    items["music_disc_11"] = lambda: music_disc("6a6a70", True)
    for n, ctor in (("minecart", None), ("chest_minecart", cargo_chest), ("furnace_minecart", cargo_furnace), ("tnt_minecart", cargo_tnt),
                    ("hopper_minecart", cargo_hopper), ("command_block_minecart", cargo_command)):
        items[n] = lambda ctor=ctor: minecart(ctor)
    items.update({
        "map": lambda: map_item(blank=True), "filled_map": filled_map, "disc_fragment_5": disc_fragment,
        "cauldron": cauldron, "hopper": hopper, "flower_pot": flower_pot, "brewing_stand": brewing_stand, "bell": bell,
        "painting": painting, "item_frame": item_frame, "glow_item_frame": lambda: item_frame(True),
        "campfire": campfire, "soul_campfire": lambda: campfire(True), "fire_charge": fire_charge,
        "firework_rocket": firework_rocket, "firework_star": firework_star, "firework_star_overlay": firework_star_overlay,
        "nether_star": nether_star, "end_crystal": end_crystal, "enchanted_book": enchanted_book, "knowledge_book": knowledge_book,
        "writable_book": writable_book, "written_book": written_book,
        "dragon_breath": lambda: bottle_item(rgb("c86ae8"), rgb("8a3fb0"), rgb("8a5ac8")),
        "experience_bottle": lambda: bottle_item(rgb("a8e84a"), rgb("6aa82a"), rgb("d99a52"), True),
        "ominous_bottle": ominous_bottle, "trial_key": lambda: key(rgb("c87a3a"), rgb("8a4f20"), rgb("ffc090")),
        "ominous_trial_key": lambda: key(rgb("2ba8a0"), rgb("15706a"), rgb("9ff5e8")),
        "name_tag": name_tag, "saddle": saddle, "lead": lead, "goat_horn": goat_horn, "nautilus_shell": nautilus_shell,
        "heart_of_the_sea": heart_of_the_sea, "honeycomb": honeycomb,
        "ink_sac": lambda: ink_sac(rgb("2e2e3a"), rgb("15151f"), rgb("4a4a5a")),
        "glow_ink_sac": lambda: ink_sac(rgb("1f8f88"), rgb("0f4a4a"), rgb("9ff5e8")),
        "ghast_tear": tear, "echo_shard": lambda: shard(rgb("15404a"), rgb("0a2228"), rgb("4fe0e8")),
        "prismarine_shard": lambda: shard(rgb("6ac8b0"), rgb("3a8a78"), rgb("c8f4e8")),
        "prismarine_crystals": lambda: crystals(rgb("a8e8d8"), rgb("5ab4a0"), 3),
        "armadillo_scute": lambda: scute(rgb("c08a78"), rgb("8a5a4a"), rgb("e8c0b0")),
        "turtle_scute": lambda: scute(rgb("53b93d"), rgb("2c7a26"), rgb("a8ec7a")),
        "rabbit_foot": rabbit_foot, "rabbit_hide": rabbit_hide, "phantom_membrane": membrane, "shulker_shell": shulker_shell,
        "turtle_egg": turtle_egg, "sniffer_egg": sniffer_egg, "wind_charge": wind_charge,
        "blue_egg": lambda: _egg_plain(rgb("8ac8e8"), rgb("5a94b8")), "brown_egg": lambda: _egg_plain(rgb("c8945a"), rgb("96683a")),
        "breeze_rod": lambda: rod(rgb("a8c0f0"), rgb("6a84b8"), WHITE),
        "carrot_on_a_stick": lambda: bait_rod(bait_carrot), "warped_fungus_on_a_stick": lambda: bait_rod(bait_fungus),
        "bamboo": bamboo, "sugar_cane": sugar_cane, "kelp": kelp, "seagrass": seagrass, "nether_sprouts": nether_sprouts,
        "pink_petals": lambda: flower_set(rgb("ffb0c8"), rgb("ffe24a"), False, 6),
        "wildflowers": lambda: flower_set(rgb("fff0a8"), rgb("ff9a1f"), True, 5),
        "leaf_litter": leaf_litter, "firefly_bush": firefly_bush, "nether_wart": nether_wart, "mangrove_propagule": propagule,
        "pitcher_pod": pitcher_pod, "pitcher_plant": pitcher_plant, "sea_pickle": sea_pickle, "pointed_dripstone": pointed_dripstone,
        "sulfur_spike": sulfur_spike, "cocoa_beans": cocoa,
        "beetroot_seeds": lambda: seed_set((rgb("c8a06a"), rgb("a87e48")), 1),
        "melon_seeds": lambda: seed_set((rgb("2a2420"), rgb("4a3e30")), 2),
        "pumpkin_seeds": lambda: seed_set((rgb("f4e6b8"), rgb("d8c48a")), 3),
        "torchflower_seeds": lambda: seed_set((rgb("6a8a4a"), rgb("a8c868")), 4),
        "glowstone_dust": lambda: dust((rgb("ffd86a"), rgb("ffb52a"), rgb("fff0a8")), 19),
        "resin_clump": lambda: clump(rgb("f08a24"), rgb("b8540f"), rgb("ffd8a0")),
        "resin_brick": lambda: _bar(rgb("e8701f"), rgb("a84210"), rgb("ffb878")),
        "magma_cream": magma_cream, "fermented_spider_eye": fermented_eye, "armor_stand": armor_stand, "barrier": barrier,
        "structure_void": structure_void, "comparator": comparator, "repeater": repeater, "totem_of_undying": totem, "spyglass": spyglass,
        "cod_bucket": lambda: bucket_mob(rgb("3f8ae0"), mob_cod, rgb("2460b0")),
        "salmon_bucket": lambda: bucket_mob(rgb("3f8ae0"), lambda: mob_fish("d8483a", "6e8a84"), rgb("2460b0")),
        "tropical_fish_bucket": lambda: bucket_mob(rgb("3f8ae0"), lambda: mob_fish("ff8a24", "ffa43a", "ffffff"), rgb("2460b0")),
        "pufferfish_bucket": lambda: bucket_mob(rgb("3f8ae0"), mob_puffer, rgb("2460b0")),
        "axolotl_bucket": lambda: bucket_mob(rgb("3f8ae0"), mob_axolotl, rgb("2460b0")),
        "tadpole_bucket": lambda: bucket_mob(rgb("3f8ae0"), mob_tadpole, rgb("2460b0")),
        "sulfur_cube_bucket": lambda: bucket_mob(rgb("d8d060"), mob_cube, rgb("a8a03a")),
        "powder_snow_bucket": lambda: bucket(WHITE, rgb("cfe4f4"), ((48, 40, 7, rgb("cfe4f4")), (82, 44, 6, rgb("cfe4f4")))),
    })
    return items


def _egg_plain(col, lo):
    a = Art()
    s = a.blob([(64, 12), (88, 30), (102, 66), (94, 102), (64, 118), (34, 102), (26, 66), (40, 30)], col, lo, 8)
    for x, y in ((80, 48), (56, 86), (82, 90)):
        s.paint(disc(x, y, 3, n=8), lo, smooth=False)
    s.gloss(42, 58, 18, -1.1, 6).ink(6)
    return a.finish()


def _bar(base, lo, hi):
    from gen_items import bar
    return bar(base, lo, hi)
