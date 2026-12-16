"""
gen_blocks.py -- doors, trapdoors, full-cube machine blocks, the heart, armor and food icons, and the moon, drawn as shapes.

The ink filter melts anything made of small hard-edged details. These recipes replace it for the textures players see most.
Blocks start from the pack's own tiles (planks, cobblestone), so run gen_op.py once first.

Blocks whose 3D models take exact regions of a texture (hopper, cauldron, brewing stand, lectern, grindstone...) stay on the filter.
Faces here keep vanilla's layout where a model cuts them up: the piston side's wooden band and the door's outer frame.

Run: python3 gen_blocks.py --out DIR      # write somewhere to look at
     python3 gen_blocks.py --install      # write hand_mobs/, which gen_op.py routes as hand-drawn
"""

import argparse
import io
import math
import random
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

import op_families as fam
from gen_items import CLEAR, INK, WHITE, Art, Shape, curve, dark, disc, grey, path, rgb, ribbon, sparkle, sym

HERE = Path(__file__).resolve().parent
TILES = HERE / "pack/assets/minecraft/textures/block"
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
IRON = (rgb("cfd8e0"), rgb("8d9bab"), WHITE)
BRASS = rgb("f2b632")
GLOW = rgb("ffd23a")


def light(c, f=.4):
    return tuple(int(v + (255 - v) * f) for v in c[:3]) + (255,)


def tile(name):
    return Image.open(TILES / f"{name}.png").convert("RGBA").crop((0, 0, 128, 128))


def rough_stone():
    """The grey rock under the blast furnace, observer and crafter. It was the smooth_stone tile until that became one
    framed slab (gen_blocks_more.py), whose border would show around their own."""
    return fam.render("smooth_stone", "stone_canvas").convert("RGBA")


def tone(name):
    m = np.median(np.asarray(tile(name).convert("RGB")).reshape(-1, 3), axis=0).astype(int)
    return (int(m[0]), int(m[1]), int(m[2]), 255)


def rr(x0, y0, x1, y1, r=5):
    """Rounded rectangle."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + i * 22.5)), cy + r * math.sin(math.radians(a0 + i * 22.5))) for i in range(5)]
    return pts


def canvas(base=None, fill=None):
    """An art board filled edge to edge, plus a Shape covering all of it."""
    a = Art()
    if base is not None:
        a.im.paste(base.resize(a.im.size, Image.NEAREST), (0, 0))
    else:
        a.im.paste(fill, (0, 0, *a.im.size))
    return a, Shape(a, [(0, 0), (128, 0), (128, 128), (0, 128)], Image.new("L", a.im.size, 255))


def panel(a, x0, y0, x1, y1, col, r=5, w=3.4, shift=4, hi=None):
    s = a.shape(rr(x0, y0, x1, y1, r), col)
    s.cel(dark(col), shift)
    if hi:
        s.rim(hi, 2.2)
    s.ink(w)
    return s


def hole(a, s, pts, w=3.6):
    s.paint(pts, CLEAR, smooth=False)
    a.outline(pts, w)


def rivets(s, pts, col=None, r=2.4):
    for x, y in pts:
        s.paint(disc(x, y, r, n=8), col or rgb("4a4e58"), smooth=False)


# ---------------------------------------------------------------- doors and trapdoors

WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "poplar", "bamboo", "crimson", "warped")
COPPERS = {"copper": "copper_block", "exposed_copper": "exposed_copper", "weathered_copper": "weathered_copper", "oxidized_copper": "oxidized_copper"}


def boards(s, col, lo, hi, vertical=True, n=5, seed=1):
    r = random.Random(seed)
    for i in range(1, n):
        p = i * 128 / n
        pts = [(p, -2), (p + r.uniform(-1, 1), 64), (p, 130)] if vertical else [(-2, p), (64, p + r.uniform(-1, 1)), (130, p)]
        s.line(pts, 3, taper=False)
    for _ in range(9):
        p, q = r.uniform(8, 120), r.uniform(10, 100)
        ln = r.uniform(10, 22)
        s.line([(p, q), (p + 1, q + ln / 2), (p, q + ln)] if vertical else [(q, p), (q + ln / 2, p + 1), (q + ln, p)], 1.8, lo)
    if vertical:
        s.line([(128 / n * .4, 8), (128 / n * .4, 60)], 2.4, hi)
    else:
        s.line([(8, 128 / n * .4), (60, 128 / n * .4)], 2.4, hi)


def door_board(col, vertical=True, seed=1):
    """Boards running right to the block's edge, with no surrounding frame.

    Windows still stay 3 pixels (24 units) in from the edge: the game paints a door's and trapdoor's thin sides from
    those strips, so a hole there would show as a gap in the side. Solid panels may go closer.
    """
    lo, hi = dark(col, .78), light(col, .28)
    a, s = canvas(fill=col)
    boards(s, col, lo, hi, vertical, seed=seed)
    return a, s, lo, hi


def panes(a, s, boxes, r=5):
    for b in boxes:
        hole(a, s, rr(*b, r=r))


def tri_holes(a, s, m=30, c=64):
    """Copper's X: four triangles round a cross."""
    for pts in ([(m + 6, m), (128 - m - 6, m), (c, c - 8)], [(128 - m, m + 6), (128 - m, 128 - m - 6), (c + 8, c)],
                [(128 - m - 6, 128 - m), (m + 6, 128 - m), (c, c + 8)], [(m, 128 - m - 6), (m, m + 6), (c - 8, c)]):
        hole(a, s, pts)


FOUR_HOLES = [(25, 26, 60, 61), (68, 26, 103, 61), (25, 69, 60, 103), (68, 69, 103, 103)]


def tall_pair(part):
    """Two recessed panels side by side. Each keeps clear of the top or bottom edge only where the block ends."""
    y0, y1 = {"top": (24, 128 + 6), "bottom": (-6, 104), "trap": (12, 116)}[part]
    return (10, y0, 58, y1), (70, y0, 118, y1)


def wood_door(w, part):
    col = tone(f"{w}_planks")
    a, s, lo, hi = door_board(col, w not in ("crimson", "dark_oak"), seed=hash_of(w))
    if w == "oak":
        if part == "bottom":
            for b in ((10, 6, 58, 56), (70, 6, 118, 56), (10, 66, 58, 116), (70, 66, 118, 116)):
                panel(a, *b, lo, hi=hi)
        else:
            panes(a, s, FOUR_HOLES)
    elif w == "spruce":
        for y in ((36, 96) if part != "bottom" else (22, 80)):
            st = panel(a, -4, y - 7, 132, y + 7, rgb("4a4e58"), r=2, shift=3, hi=rgb("8a8e98"))
            rivets(st, [(14, y), (64, y), (114, y)], rgb("c8ccd4"))
    elif w == "birch":
        for b in tall_pair(part):
            panel(a, *b, light(col, .55), hi=WHITE)
    elif w == "jungle":
        if part == "bottom":
            for b in tall_pair(part):
                panel(a, *b, lo, hi=hi)
        elif part == "top":
            hole(a, s, path([(25, 104), (25, 62)], [(25, 62), (30, 42), (60, 28)], [(60, 28), (60, 104)], [(60, 104), (25, 104)]))
            hole(a, s, path([(68, 104), (68, 28)], [(68, 28), (98, 42), (103, 62)], [(103, 62), (103, 104)], [(103, 104), (68, 104)]))
        else:
            panes(a, s, FOUR_HOLES, r=11)
    elif w == "acacia":
        top, bot = (26, 102) if part == "trap" else ((26, 134) if part == "top" else (-6, 102))
        panes(a, s, [(30, top, 50, bot), (54, top, 74, bot), (78, top, 98, bot)], r=8)
    elif w == "dark_oak":
        if part == "trap":
            for b in ((10, 10, 58, 58), (70, 10, 118, 58), (10, 70, 58, 118), (70, 70, 118, 118)):
                panel(a, *b, lo, hi=hi)
        else:
            for b in tall_pair(part):
                panel(a, *b, lo, hi=hi)
    elif w == "mangrove":
        if part == "trap":
            hole(a, s, disc(64, 64, 32, n=28), 5)
            s.line(disc(64, 64, 39, n=28) + [(103, 64)], 4, BRASS, taper=False, smooth=False)
        else:
            for b in tall_pair(part):
                panel(a, *b, lo, hi=hi)
    elif w == "cherry":
        if part == "bottom":
            for b in tall_pair(part):
                panel(a, *b, light(col, .25), hi=WHITE)
        elif part == "top":
            for x, y in ((46, 46), (82, 46), (64, 66), (46, 86), (82, 86)):
                hole(a, s, [(x, y - 13), (x + 13, y), (x, y + 13), (x - 13, y)])
        else:
            panes(a, s, [(x, y, x + 18, y + 18) for y in (30, 55, 80) for x in (30, 55, 80)], r=7)
    elif w == "pale_oak":
        if part == "trap":
            for b in ((-4, 30, 132, 49), (-4, 55, 132, 74), (-4, 80, 132, 99)):
                panel(a, *b, lo, r=2, hi=hi)
        else:
            y = 92 if part == "top" else 40
            st = panel(a, -4, y - 8, 96, y + 8, rgb("3f4248"), r=4, shift=3, hi=rgb("80848c"))
            rivets(st, [(14, y), (44, y), (78, y)], rgb("c8ccd4"))
            a.shape(disc(100, y, 12, n=12), rgb("3f4248")).ink(3.4)
    elif w == "poplar":
        if part == "bottom":
            for p, q in (((-4, -4), (132, 132)), ((132, -4), (-4, 132))):
                s.line([p, q], 8, lo, taper=False, smooth=False)
                s.line([p, q], 2.4, taper=False, smooth=False)
        else:
            hole(a, s, [(64, 26), (102, 64), (64, 102), (26, 64)])
    elif w == "bamboo":
        if part == "bottom":
            for b in tall_pair(part):
                panel(a, *b, lo, hi=hi)
        elif part == "top":
            hole(a, s, rr(30, 30, 98, 98, 5))
            a.stroke([(64, 28), (64, 100)], 7, taper=False, smooth=False)
            a.stroke([(28, 64), (100, 64)], 7, taper=False, smooth=False)
            a.stroke([(64, 28), (64, 100)], 3.4, col, taper=False, smooth=False)
            a.stroke([(28, 64), (100, 64)], 3.4, col, taper=False, smooth=False)
        else:
            hole(a, s, [(50, 28), (78, 28), (78, 50), (100, 50), (100, 78), (78, 78), (78, 100), (50, 100), (50, 78), (28, 78), (28, 50), (50, 50)])
    elif w == "crimson":
        if part == "trap":
            panes(a, s, [(28, 28, 100, 47), (28, 55, 100, 74), (28, 82, 100, 100)], r=8)
    elif w == "warped":
        vein = light(col, .45)
        for pts, wid in (([(-4, 18), (40, 30), (50, 70), (88, 86), (108, 132)], 7), ([(132, 6), (82, 24), (92, 60)], 6)):
            s.line(pts, wid, vein)
            s.line(pts, 2.2)
        if part == "trap":
            for pts in ([(36, 28), (92, 28), (84, 50), (44, 50)], [(44, 78), (84, 78), (92, 100), (36, 100)]):
                hole(a, s, curve(pts))
    return a.finish()


def hash_of(text):
    return sum(ord(c) for c in text)


def copper_door(name, part):
    col = tone(COPPERS[name])
    a, s, lo, hi = door_board(col, True, seed=hash_of(name))
    if part == "top":
        tri_holes(a, s, 28)
    elif part == "trap":
        tri_holes(a, s, 28)
        hole(a, s, disc(64, 64, 8, n=14))
    else:
        for p, q in (((-4, -4), (132, 132)), ((132, -4), (-4, 132))):
            s.line([p, q], 9, lo, taper=False, smooth=False)
            s.line([p, q], 2.4, taper=False, smooth=False)
    rivets(s, [(64, 14), (64, 114)] if part != "bottom" else [(16, 64), (112, 64)])
    return a.finish()


def iron_door(part):
    col, lo, hi = IRON
    a, s, _, _ = door_board(col, True, seed=3)
    if part == "top":
        panes(a, s, FOUR_HOLES)
    else:
        for b in ((10, 8, 118, 56), (10, 66, 118, 116)):
            p = panel(a, *b, lo, hi=hi)
            rivets(p, [(b[0] + 8, b[1] + 8), (b[2] - 8, b[1] + 8), (b[0] + 8, b[3] - 8), (b[2] - 8, b[3] - 8)])
    return a.finish()


# ---------------------------------------------------------------- stone-built machines

def flames(a, base=118, h=56, x0=30, x1=98, sway=0):
    w = x1 - x0
    f = a.shape(path([(x0, base), (x0 + 2, base - h * .45), (x0 + w * .22, base - h * .75 + sway), (x0 + w * .3, base - h * .5),
                      (x0 + w * .5 + sway, base - h), (x0 + w * .62, base - h * .55), (x0 + w * .8 - sway, base - h * .8), (x1 - 2, base - h * .4), (x1, base)],
                     [(x1, base), (x0, base)]), rgb("ff8a1f"))
    f.paint(curve([(x0 + w * .15, base), (x0 + w * .2, base - h * .4), (x0 + w * .42 + sway, base - h * .68), (x0 + w * .6, base - h * .4),
                   (x0 + w * .84, base - h * .46), (x0 + w * .85, base)]), GLOW)
    f.paint(curve([(x0 + w * .36, base), (x0 + w * .44, base - h * .28), (x0 + w * .56, base - h * .3), (x0 + w * .66, base)]), WHITE)
    f.ink(3.2)


def trim(a, s, col, t=9):
    """A dressed-stone border, so a machine reads as built, not cut from the wall."""
    for x0, y0, x1, y1 in ((0, 0, 128, t), (0, 128 - t, 128, 128), (0, 0, t, 128), (128 - t, 0, 128, 128)):
        s.paint([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, smooth=False)
    s.line([(t, t), (128 - t, t), (128 - t, 128 - t), (t, 128 - t), (t, t)], 3.2, taper=False, smooth=False)
    s.line([(3, 3), (124, 3)], 2.4, light(col, .45))


def furnace(face):
    a, s = canvas(tile("cobblestone"))
    trimc = rgb("a8a39a")
    if face == "top":
        trim(a, s, trimc)
        return a.finish()
    if face == "side":
        band = panel(a, 0, 86, 128, 128, rgb("b3aea4"), r=1, shift=5, hi=rgb("e4dfd4"))
        band.line([(0, 104), (128, 104)], 2.6, taper=False, smooth=False)
        trim(a, s, trimc)
        return a.finish()
    trim(a, s, trimc)
    vent = panel(a, 28, 18, 100, 40, rgb("3a3640"), r=4, hi=None)
    for x in (42, 56, 70, 84):
        vent.line([(x, 20), (x, 38)], 3, rgb("8d8a92"), taper=False, smooth=False)
    mouth = a.shape(path([(24, 118), (24, 72)], [(24, 72), (64, 48), (104, 72)], [(104, 72), (104, 118)], [(104, 118), (24, 118)]), rgb("211e24"))
    if face == "front_on":
        mouth.paint([(0, 40), (128, 40), (128, 128), (0, 128)], rgb("7a2810"), smooth=False)
        flames(a, 116, 50, 28, 100)
    a.stroke([(24, 118), (24, 72)], 5, taper=False, smooth=False)
    a.stroke([(104, 118), (104, 72)], 5, taper=False, smooth=False)
    a.stroke([(24, 72), (64, 48), (104, 72)], 5, taper=False)
    a.stroke([(20, 118), (108, 118)], 5, taper=False, smooth=False)
    return a.finish()


def blast_furnace(face, lit=0.0):
    base = rough_stone()
    a, s = canvas(base)
    dk, plate = rgb("4a4e58"), rgb("7a7e88")
    trim(a, s, dk, 11)
    if face == "top":
        p = panel(a, 24, 24, 104, 104, plate, hi=rgb("b4b8c2"))
        hole_c = a.shape(disc(64, 64, 26, n=24), rgb("211e24"))
        hole_c.ink(5)
        rivets(p, [(32, 32), (96, 32), (32, 96), (96, 96)], rgb("2a2c34"))
        return a.finish()
    if face == "side":
        p = panel(a, 0, 0, 128, 38, plate, r=1, hi=rgb("b4b8c2"))
        rivets(p, [(16, 20), (64, 20), (112, 20)], rgb("2a2c34"))
        s.line([(11, 66), (117, 66)], 3, taper=False, smooth=False).line([(11, 94), (117, 94)], 3, taper=False, smooth=False)
        return a.finish()
    p = panel(a, 0, 0, 128, 30, plate, r=1, hi=rgb("b4b8c2"))
    rivets(p, [(16, 15), (64, 15), (112, 15)], rgb("2a2c34"))
    glow = tuple(int(c0 + (c1 - c0) * lit) for c0, c1 in zip((33, 30, 36), (255, 150, 30))) + (255,)
    m = a.shape(rr(24, 42, 104, 112, 6), glow)
    if lit:
        m.paint(rr(40, 60, 88, 112, 10), light(glow, .5), smooth=False)
        flames(a, 112, 42 * lit + 14, 30, 98)
    a.outline(rr(24, 42, 104, 112, 6), 5)
    for x in (38, 54, 74, 90):
        a.stroke([(x, 42), (x, 112)], 7, taper=False, smooth=False)
        a.stroke([(x, 42), (x, 112)], 3, rgb("8d9098"), taper=False, smooth=False)
    return a.finish()


def log_band(a, y0, y1):
    b = panel(a, 0, y0, 128, y1, rgb("9b6532"), r=1, shift=5, hi=rgb("c88e50"))
    for x in (28, 70, 104):
        b.line([(x - 12, (y0 + y1) / 2 - 3), (x + 12, (y0 + y1) / 2 - 2)], 2.2)
    for x in (42, 88):
        b.line([(x, y0), (x, y1)], 2.6, taper=False, smooth=False)
    return b


def smoker(face, sway=None):
    a, s = canvas(tile("cobblestone"))
    trimc = rgb("a8a39a")
    if face == "bottom":
        trim(a, s, trimc)
        return a.finish()
    if face == "top":
        trim(a, s, trimc)
        a.shape(disc(64, 64, 42, n=26), rgb("8d9098")).ink(5)
        a.shape(disc(64, 64, 26, n=22), rgb("211e24")).ink(4)
        return a.finish()
    log_band(a, 92, 128)
    trim(a, s, trimc, 7)
    log_band(a, 92, 128)
    if face == "side":
        return a.finish()
    p = panel(a, 22, 14, 106, 92, rgb("6a6e76"), hi=rgb("a8acb4"))
    m = a.shape(rr(32, 40, 96, 88, 5), rgb("211e24"))
    if sway is not None:
        m.paint([(0, 0), (128, 0), (128, 128), (0, 128)], rgb("7a2810"), smooth=False)
        flames(a, 88, 42, 34, 94, sway)
    a.outline(rr(32, 40, 96, 88, 5), 4.4)
    for x in (48, 64, 80):
        a.stroke([(x, 40), (x, 88)], 5, taper=False, smooth=False)
        a.stroke([(x, 40), (x, 88)], 2, rgb("9a9ea6"), taper=False, smooth=False)
    p.line([(36, 26), (92, 26)], 3.4, rgb("c8ccd4"))
    return a.finish()


def face_block(kind):
    """Dispenser and dropper: a stone bust with a mouth."""
    a, s = canvas(tile("cobblestone"))
    trim(a, s, rgb("a8a39a"))
    if kind.endswith("vertical"):
        if kind.startswith("dispenser"):
            a.shape(disc(64, 64, 42, n=26), rgb("8d8a92")).cel(rgb("5e5c64"), 5).ink(5)
            a.shape(disc(64, 64, 22, n=22), rgb("15110f")).ink(4)
        else:
            panel(a, 22, 22, 106, 106, rgb("8d8a92"), hi=rgb("c4c0b8"))
            a.shape(rr(42, 52, 86, 76, 5), rgb("15110f")).ink(4)
        return a.finish()
    head = a.shape(curve([(32, 20), (64, 14), (96, 20), (112, 56), (108, 100), (64, 114), (20, 100), (16, 56)]), rgb("8d8a92"))
    head.cel(rgb("5e5c64"), 8).rim(rgb("c4c0b8"), 3).ink(5)
    for x in (42, 86):
        a.shape(disc(x, 48, 10, n=14), WHITE).ink(3.6)
        a.shape(disc(x, 49, 4.8, n=10), INK)
    if kind.startswith("dispenser"):
        a.shape(disc(64, 84, 18, n=20), rgb("15110f")).ink(4.5)
    else:
        a.shape(path([(30, 74), (64, 84), (98, 74)], [(98, 74), (84, 102), (64, 106), (44, 102), (30, 74)]), rgb("15110f")).ink(4.5)
    return a.finish()


# ---------------------------------------------------------------- wooden workstations

def plank_board(name="oak_planks"):
    return canvas(tile(name))


def tool_saw(a, x, y):
    b = a.shape([(x, y), (x + 34, y + 8), (x + 34, y + 22), (x, y + 24)], rgb("cfd8e0"))
    b.cel(rgb("8d9bab"), 3)
    for i in range(5):
        b.line([(x + 3 + i * 6, y + 24), (x + 6 + i * 6, y + 19)], 2.2)
    b.ink(3.2)
    a.shape(rr(x - 12, y + 2, x + 2, y + 22, 4), rgb("8a4f20")).ink(3.2)


def tool_hammer(a, x, y):
    a.shape(ribbon([(x, y), (x, y + 40)], 3.4), rgb("c98a3f")).ink(3.2)
    h = a.shape(rr(x - 16, y - 12, x + 16, y + 6, 3), rgb("8d9bab"))
    h.cel(rgb("566273"), 3).line([(x - 12, y - 8), (x + 8, y - 8)], 2.4, WHITE).ink(3.4)


def tool_pick(a, x, y):
    a.shape(ribbon([(x, y), (x, y + 42)], 3.2), rgb("c98a3f")).ink(3.2)
    h = a.shape(path([(x - 26, y + 10), (x, y - 8), (x + 26, y + 10)], [(x + 26, y + 10), (x, y + 2), (x - 26, y + 10)]), rgb("cfd8e0"))
    h.cel(rgb("8d9bab"), 2.5).ink(3.2)


def crafting_table(face):
    a, s = plank_board()
    if face == "top":
        t = panel(a, 10, 10, 118, 118, rgb("a8642a"), r=4, hi=rgb("d89a58"))
        for p in (46, 82):
            t.line([(p, 12), (p, 116)], 4, taper=False, smooth=False).line([(12, p), (116, p)], 4, taper=False, smooth=False)
        rivets(t, [(16, 16), (112, 16), (16, 112), (112, 112)], rgb("3a2412"))
        return a.finish()
    top = panel(a, 0, 0, 128, 26, rgb("8a5a24"), r=1, hi=rgb("c88e50"))
    top.line([(0, 14), (128, 14)], 2.4, taper=False, smooth=False)
    if face == "front":
        tool_saw(a, 30, 42)
        tool_hammer(a, 40, 86)
        tool_pick(a, 92, 74)
    else:
        tool_hammer(a, 40, 60)
        tool_pick(a, 90, 52)
    return a.finish()


def anvil(top=None):
    a, s = canvas(fill=rgb("4a4a54"))
    r = random.Random(5)
    for _ in range(26):
        x, y = r.uniform(0, 128), r.uniform(0, 128)
        s.line([(x, y), (x + r.uniform(4, 12), y + r.uniform(-2, 2))], 1.8, rgb("5e5e6a"))
    for _ in range(10):
        x, y = r.uniform(0, 128), r.uniform(0, 128)
        s.paint(disc(x, y, r.uniform(1.4, 2.6), n=8), rgb("34343c"), smooth=False)
    if top is not None:
        s.paint([(36, 0), (92, 0), (92, 128), (36, 128)], rgb("5a5a66"), smooth=False)
        s.line([(40, 6), (40, 122)], 2.4, rgb("8a8a96"))
        s.line([(36, 0), (36, 128)], 2.6, taper=False, smooth=False).line([(92, 0), (92, 128)], 2.6, taper=False, smooth=False)
        cracks = {"chipped": [[(44, 40), (58, 50), (52, 66)], [(86, 92), (74, 100)]],
                  "damaged": [[(40, 26), (62, 40), (54, 62), (72, 76), (64, 102)], [(88, 30), (72, 44)], [(38, 84), (54, 90)], [(88, 70), (72, 76)]]}.get(top, [])
        for c in cracks:
            s.line(c, 4, smooth=False)
    return a.finish()


def bookshelf():
    a, s = plank_board()
    r = random.Random(11)
    cols = ["c8392b", "3f7ad8", "3b9420", "e8b13a", "8a4fc8", "e87a2a", "2ba8a0", "a8552a", "f0e6d0"]
    for y0, y1 in ((12, 60), (68, 116)):
        s.paint([(0, y0), (128, y0), (128, y1), (0, y1)], rgb("2a1a0c"), smooth=False)
        x = 2
        while x < 124:
            w = r.choice((10, 12, 14, 16))
            top = y0 + r.choice((2, 5, 8, 11))
            c = rgb(r.choice(cols))
            b = a.shape([(x, top), (min(x + w, 126), top), (min(x + w, 126), y1), (x, y1)], c)
            b.cel(dark(c), 3)
            b.line([(x + 2, top + 8), (min(x + w, 126) - 2, top + 8)], 2.4, light(c, .6), taper=False, smooth=False)
            b.ink(2.6)
            x += w
    for y0, y1 in ((0, 12), (60, 68), (116, 128)):
        panel(a, -4, y0, 132, y1, rgb("c98a3f"), r=1, w=3, shift=2, hi=rgb("eeb868"))
    return a.finish()


def pumpkin_face(lit):
    a, s = canvas(tile("pumpkin_side"))
    glow, core = (rgb("ffb52a"), rgb("fff0a8")) if lit else (rgb("3a1f08"), rgb("1f1004"))
    if lit:
        for x in (40, 88):
            s.paint(disc(x, 48, 28, n=20), rgb("ff9a2a"), smooth=False)
        s.paint(curve([(14, 76), (64, 88), (114, 76), (100, 118), (28, 118)]), rgb("ff9a2a"), smooth=False)
    for pts in ([(40, 26), (60, 62), (20, 62)], [(88, 26), (108, 62), (68, 62)]):
        e = a.shape(pts, glow)
        if lit:
            e.paint([(pts[0][0], 42), (pts[0][0] + 12, 62), (pts[0][0] - 12, 62)], core, smooth=False)
        e.ink(4.5)
    m = a.shape([(16, 78), (34, 84), (42, 74), (54, 86), (64, 76), (74, 86), (86, 74), (94, 84), (112, 78), (104, 104), (88, 100), (78, 114), (64, 102), (50, 114), (40, 100), (24, 104)], glow)
    if lit:
        m.paint(curve([(40, 90), (64, 86), (88, 90), (78, 102), (50, 102)]), core)
    m.ink(4.5)
    return a.finish()


def tnt(face):
    red, redlo, redhi = rgb("e0322a"), rgb("a81c1a"), rgb("ff8878")
    a, s = canvas(fill=red)
    if face == "side":
        for x in (0, 26, 51, 77, 102):
            st = a.shape([(x, 0), (x + 26, 0), (x + 26, 128), (x, 128)], red)
            st.paint([(x + 17, 0), (x + 26, 0), (x + 26, 128), (x + 17, 128)], redlo, smooth=False)
            st.line([(x + 6, 4), (x + 6, 124)], 3, redhi, taper=False, smooth=False)
            st.line([(x, 0), (x, 128)], 2.6, taper=False, smooth=False)
        band = a.shape([(0, 36), (128, 36), (128, 92), (0, 92)], rgb("fff6e6"))
        band.cel(rgb("d8ccb4"), 3)
        a.stroke([(0, 36), (128, 36)], 4, taper=False, smooth=False)
        a.stroke([(0, 92), (128, 92)], 4, taper=False, smooth=False)
        for pts in ([(14, 48), (46, 48)], [(30, 48), (30, 82)], [(82, 48), (114, 48)], [(98, 48), (98, 82)], [(54, 82), (54, 48), (74, 82), (74, 48)]):
            a.stroke(pts, 7.5, taper=False, smooth=False)
        return a.finish()
    for y in (22, 64, 106):
        for x in (22, 64, 106):
            st = a.shape(disc(x, y, 21, n=18), redhi if face == "top" else redlo)
            st.paint(disc(x + 2, y + 2, 15, n=16), red, smooth=False)
            st.ink(3.6)
    if face == "top":
        a.stroke([(64, 64), (70, 48), (88, 40), (100, 24)], 6, taper=False)
        a.stroke([(64, 64), (70, 48), (88, 40), (100, 24)], 2.6, rgb("efe6d0"), taper=False)
        sparkle(a, 102, 22, 13, INK)
        sparkle(a, 102, 22, 10, rgb("ffe24a"))
    return a.finish()


def observer(face):
    dk, mid = rgb("4a4a54"), rgb("8d8a92")
    a, s = canvas(rough_stone())
    trim(a, s, mid, 7)
    if face == "front":
        brow = panel(a, 12, 24, 116, 44, rgb("34343c"), r=3, hi=rgb("6a6a76"))
        brow.line([(24, 34), (104, 34)], 2.4, rgb("6a6a76"))
        for x in (42, 86):
            a.shape(rr(x - 15, 50, x + 15, 76, 6), WHITE).ink(4)
            a.shape(disc(x, 63, 7, n=12), INK)
        n = a.shape(rr(52, 74, 76, 106, 6), mid)
        n.cel(dark(mid), 4).ink(4)
        return a.finish()
    if face in ("back", "back_on"):
        p = panel(a, 14, 14, 114, 114, rgb("34343c"), r=5, hi=rgb("6a6a76"))
        rivets(p, [(24, 24), (104, 24), (24, 104), (104, 104)], rgb("8d9098"))
        lens = rgb("ff3a2a") if face == "back_on" else rgb("5a1414")
        l = a.shape(disc(64, 64, 18, n=18), lens)
        if face == "back_on":
            l.paint(disc(60, 60, 8, n=12), rgb("ffd8c8"), smooth=False)
        l.ink(5)
        return a.finish()
    if face == "side":
        p = panel(a, 14, 48, 114, 80, rgb("34343c"), r=4, hi=rgb("6a6a76"))
        p.line([(24, 64), (104, 64)], 3, rgb("8d9098"), taper=False, smooth=False)
        return a.finish()
    panel(a, 14, 14, 114, 114, dk, r=5, hi=rgb("6a6a76"))
    ar = a.shape([(64, 22), (96, 66), (76, 66), (76, 104), (52, 104), (52, 66), (32, 66)], rgb("c8ccd4"))
    ar.cel(rgb("8d9098"), 4).ink(4.5)
    return a.finish()


def speaker(col, seed=2):
    a, s = canvas(fill=col)
    r = random.Random(seed)
    for y in range(10, 128, 21):
        for x in range(10, 128, 21):
            s.paint(disc(x, y, 6, n=10), rgb("2a140a"), smooth=False)
    s.line([(0, 2), (128, 2)], 4, light(col, .45))
    s.line([(0, 0), (128, 0), (128, 128), (0, 128), (0, 0)], 6, taper=False, smooth=False)
    return a, s


def note_block():
    a, s = speaker(rgb("8a4a2a"))
    n = a.shape(disc(50, 88, 15, n=14, ry=12), rgb("ffe07a"))
    n.ink(4.5)
    n2 = a.shape(disc(88, 76, 15, n=14, ry=12), rgb("ffe07a"))
    n2.ink(4.5)
    a.stroke([(62, 88), (62, 34), (100, 24), (100, 76)], 11, taper=False, smooth=False)
    a.stroke([(62, 88), (62, 34), (100, 24), (100, 76)], 4.4, rgb("ffe07a"), taper=False, smooth=False)
    return a.finish()


def jukebox(face):
    if face == "side":
        return speaker(rgb("8a4a2a"))[0].finish()
    a, s = plank_board("spruce_planks")
    p = panel(a, 12, 12, 116, 116, rgb("8a4a2a"), r=5, hi=rgb("c0784a"))
    if face == "bottom":  # 26.4 gave the jukebox its own bottom: a dark grille where the top has the slot
        g = a.shape(rr(30, 30, 98, 98, 6), rgb("2a140a"))
        for y in range(40, 98, 14):
            for x in range(40, 98, 14):
                g.paint(disc(x, y, 3.6, n=8), rgb("5a2e18"), smooth=False)
        g.ink(5)
        rivets(p, [(22, 22), (106, 22), (22, 106), (106, 106)], BRASS, 3)
        return a.finish()
    a.shape(rr(50, 26, 78, 102, 8), rgb("15110f")).ink(5)
    rivets(p, [(22, 22), (106, 22), (22, 106), (106, 106)], BRASS, 3)
    return a.finish()


def barrel(face):
    if face == "side":
        a, s = plank_board("spruce_planks")
        for x in (21, 43, 64, 85, 107):
            s.line([(x, 0), (x, 128)], 3.4, taper=False, smooth=False)
        for y in (26, 88):
            h = panel(a, -4, y, 132, y + 14, rgb("8d9098"), r=1, w=3, shift=3, hi=rgb("d0d4dc"))
            rivets(h, [(12, y + 7), (64, y + 7), (116, y + 7)], INK)
        return a.finish()
    a, s = plank_board("spruce_planks")
    if face == "bottom":
        for x in (32, 64, 96):
            s.line([(x, 0), (x, 128)], 3.4, taper=False, smooth=False)
        return a.finish()
    if face == "top_open":
        a.shape(rr(14, 14, 114, 114, 18), rgb("15110f")).ink(5)
    for x0, y0, x1, y1 in ((0, 0, 128, 14), (0, 114, 128, 128), (0, 0, 14, 128), (114, 0, 128, 128)):
        s.paint([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rgb("8d9098"), smooth=False)
    s.line([(14, 14), (114, 14), (114, 114), (14, 114), (14, 14)], 3.4, taper=False, smooth=False)
    s.line([(4, 4), (124, 4)], 2.6, rgb("e4e8f0"))
    if face == "top":
        for y in (42, 70, 98):
            s.line([(14, y), (114, y)], 3, taper=False, smooth=False)
        a.shape(disc(64, 64, 11, n=14), rgb("c98a3f")).ink(4)
    return a.finish()


def loom(face):
    if face == "bottom":
        a, s = plank_board()
        panel(a, 16, 16, 112, 112, rgb("a8642a"), r=3, hi=rgb("d89a58"))
        return a.finish()
    a, s = plank_board()
    panel(a, 0, 0, 128, 18, rgb("8a5a24"), r=1, hi=rgb("c88e50"))
    panel(a, 0, 110, 128, 128, rgb("8a5a24"), r=1, hi=rgb("c88e50"))
    if face == "side":
        cloth = a.shape(rr(24, 30, 104, 98, 3), rgb("c8392b"))
        cloth.cel(rgb("8a1f1a"), 4)
        for y in (46, 62, 78):
            cloth.line([(24, y), (104, y)], 3, rgb("f2d060"), taper=False, smooth=False)
        cloth.ink(3.4)
        return a.finish()
    if face == "top":
        for x in range(26, 108, 11):
            a.stroke([(x, 18), (x, 110)], 3.4, rgb("efe6d0"), taper=False, smooth=False)
        return a.finish()
    for x in range(22, 110, 11):
        a.stroke([(x, 18), (x, 66)], 3.4, rgb("efe6d0"), taper=False, smooth=False)
    cloth = a.shape(rr(18, 60, 110, 104, 3), rgb("3f7ad8"))
    cloth.cel(rgb("24509a"), 4).line([(18, 76), (110, 76)], 3, rgb("f2d060"), taper=False, smooth=False).ink(3.4)
    a.shape(rr(10, 52, 118, 64, 3), rgb("c98a3f")).ink(3.4)
    return a.finish()


def paper(a, x0, y0, x1, y1, ang=0):
    s = a.shape(rr(x0, y0, x1, y1, 2), rgb("f4e6c4"))
    s.cel(rgb("cdb88c"), 3)
    return s


def cartography(face):
    a, s = plank_board("dark_oak_planks")
    if face == "top":
        m = paper(a, 12, 12, 116, 116)
        m.paint(curve([(20, 66), (38, 26), (74, 22), (96, 48), (82, 84), (44, 100)]), rgb("6cc94e"))
        m.paint(curve([(46, 50), (66, 44), (74, 62), (54, 74)]), rgb("e0c070"))
        m.paint([(0, 90), (128, 86), (128, 128), (0, 128)], rgb("5fb4e0"), smooth=False)
        m.line([(44, 42), (56, 54)], 4, rgb("d8352a"), taper=False, smooth=False).line([(56, 42), (44, 54)], 4, rgb("d8352a"), taper=False, smooth=False).ink(4)
        return a.finish()
    panel(a, 0, 0, 128, 18, rgb("33200e"), r=1, hi=rgb("7a5a34"))
    if face == "side1":
        m = paper(a, 62, 34, 116, 96)
        m.paint(curve([(70, 60), (84, 44), (106, 50), (100, 80), (78, 86)]), rgb("6cc94e")).ink(3.4)
        a.shape(rr(20, 40, 50, 100, 3), rgb("c8ae7c")).ink(3)
    elif face == "side2":
        for x, y in ((40, 66), (64, 80), (90, 62)):
            a.shape(disc(x, y, 12, n=14), rgb("cfd8e0")).ink(3.4)
    else:
        m = paper(a, 18, 34, 72, 96)
        m.paint(curve([(26, 50), (46, 42), (64, 56), (54, 84), (32, 84)]), rgb("5fb4e0")).ink(3.4)
        a.shape(rr(84, 44, 110, 100, 3), rgb("c8ae7c")).ink(3)
    return a.finish()


def fletching(face):
    a, s = plank_board("birch_planks")
    if face == "top":
        t = panel(a, 12, 12, 116, 116, rgb("e8d8a0"), r=3, hi=WHITE)
        t.line([(26, 100), (64, 62), (98, 28)], 5, rgb("8a5a24"))
        t.line([(26, 100), (64, 62), (98, 28)], 2)
        return _feather(a, 86, 70).finish()
    panel(a, 0, 0, 128, 18, rgb("a8986a"), r=1, hi=WHITE)
    if face == "front":
        a.stroke([(30, 110), (64, 72), (96, 38)], 8, taper=False)
        a.stroke([(30, 110), (64, 72), (96, 38)], 3.6, rgb("c98a3f"), taper=False)
        a.shape([(106, 28), (86, 34), (100, 48)], rgb("cfd8e0")).ink(3.4)
        _feather(a, 40, 62)
    else:
        for x in (36, 64, 92):
            a.stroke([(x, 38), (x, 112)], 7, taper=False, smooth=False)
            a.stroke([(x, 38), (x, 112)], 3, rgb("c98a3f"), taper=False, smooth=False)
            a.shape([(x, 26), (x + 9, 42), (x - 9, 42)], rgb("cfd8e0")).ink(3)
    return a


def _feather(a, x, y):
    f = a.shape(curve([(x - 18, y + 18), (x - 12, y - 4), (x + 8, y - 18), (x + 20, y - 18), (x + 12, y + 4), (x - 4, y + 12)]), WHITE)
    f.cel(rgb("c2c9d2"), 3).line([(x - 16, y + 16), (x, y), (x + 16, y - 14)], 2.4).ink(3.4)
    return a


def fletch(face):
    r = fletching(face)
    return r.finish() if isinstance(r, Art) else r


def smithing(face):
    a, s = plank_board("dark_oak_planks")
    if face == "bottom":
        panel(a, 12, 12, 116, 116, rgb("5e2416"), r=3, hi=rgb("8a4a30"))
        return a.finish()
    if face == "top":
        t = panel(a, 6, 6, 122, 122, rgb("3a3640"), r=4, hi=rgb("6a6a76"))
        t.paint(rr(26, 26, 102, 102, 4), rgb("2a2830"), smooth=False)
        t.line([(26, 40), (60, 58)], 3, rgb("6a6a76")).line([(102, 84), (70, 92)], 3, rgb("6a6a76"))
        rivets(t, [(16, 16), (112, 16), (16, 112), (112, 112)], rgb("8d9098"), 3)
        return a.finish()
    top = panel(a, 0, 0, 128, 26, rgb("3a3640"), r=1, hi=rgb("6a6a76"))
    rivets(top, [(14, 13), (64, 13), (114, 13)], rgb("8d9098"))
    if face == "front":
        tool_hammer(a, 40, 58)
        for x in (82, 96):
            a.stroke([(x, 50), (88 + (x - 89) * 3, 74), (x, 108)], 7, taper=False)
            a.stroke([(x, 50), (88 + (x - 89) * 3, 74), (x, 108)], 3, rgb("cfd8e0"), taper=False)
    else:
        tool_hammer(a, 64, 58)
    return a.finish()


def beehive(face):
    a, s = plank_board()
    if face == "end":
        panel(a, 12, 12, 116, 116, rgb("e0a850"), r=4, hi=rgb("ffe0a0"))
        return a.finish()
    h = panel(a, 0, 0, 128, 40, rgb("f2c25a"), r=1, hi=rgb("fff0b8"))
    h.line([(0, 22), (128, 22)], 2.4, taper=False, smooth=False)
    if face == "side":
        panel(a, 0, 84, 128, 128, rgb("f2c25a"), r=1, hi=rgb("fff0b8"))
        return a.finish()
    a.shape(rr(34, 56, 94, 92, 8), rgb("211408")).ink(4.5)
    if face == "front_honey":
        for x, ln in ((20, 44), (46, 22), (88, 26), (110, 52)):
            d = a.shape(rr(x - 8, 34, x + 8, 40 + ln, 8), rgb("ffb52a"))
            d.cel(rgb("c87a14"), 2).ink(3.2)
    return a.finish()


def bee_nest(face):
    col = rgb("efc04a")
    a, s = canvas(fill=col)
    if face in ("top", "bottom"):
        for r0, co in ((58, rgb("efc04a")), (42, rgb("d89a2a")), (26, rgb("efc04a")), (12, rgb("8a5a24"))):
            a.shape(rr(64 - r0, 64 - r0, 64 + r0, 64 + r0, 8), co).ink(3.4)
        return a.finish()
    for y in (22, 46, 70, 94, 118):
        s.line([(0, y), (40, y + 2), (128, y)], 3.4)
    for x, y in ((24, 12), (86, 34), (46, 60), (102, 82), (24, 104)):
        s.paint(disc(x, y, 4, n=8), rgb("8a5a24"), smooth=False)
    if face.startswith("front"):
        a.shape(rr(36, 56, 92, 90, 8), rgb("211408")).ink(4.5)
    if face == "front_honey":
        for x, ln in ((24, 40), (60, 24), (100, 46)):
            a.shape(rr(x - 8, -4, x + 8, ln, 8), rgb("ffb52a")).ink(3.2)
    return a.finish()


def piston(face):
    if face == "top" or face == "top_sticky":
        a, s = plank_board()
        for x0, y0, x1, y1 in ((0, 0, 128, 14), (0, 114, 128, 128), (0, 0, 14, 128), (114, 0, 128, 128)):
            s.paint([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rgb("8d8a92"), smooth=False)
        s.line([(14, 14), (114, 14), (114, 114), (14, 114), (14, 14)], 3.4, taper=False, smooth=False)
        rivets(s, [(7, 7), (121, 7), (7, 121), (121, 121)], INK)
        if face == "top_sticky":
            g = a.shape(curve([(18, 26), (64, 16), (110, 26), (116, 70), (102, 110), (64, 104), (24, 112), (12, 66)]), rgb("6cd85a"))
            g.cel(rgb("3f9a34"), 7).paint(curve([(32, 40), (50, 32), (46, 46), (36, 54)]), WHITE, smooth=False).ink(4.5)
        return a.finish()
    a, s = canvas(tile("cobblestone"))
    if face == "side":
        # The model cuts this at 4/16: above is the wooden head and below is the stone base.
        band = a.shape([(0, 0), (128, 0), (128, 32), (0, 32)], rgb("d7893c"))
        band.cel(rgb("a0601f"), 4)
        for x in (32, 64, 96):
            band.line([(x, 0), (x, 32)], 2.6, taper=False, smooth=False)
        a.stroke([(0, 32), (128, 32)], 4.5, taper=False, smooth=False)
        panel(a, -4, 46, 132, 60, rgb("8d8a92"), r=1, w=3, shift=3, hi=rgb("c4c0b8"))
        panel(a, -4, 96, 132, 110, rgb("8d8a92"), r=1, w=3, shift=3, hi=rgb("c4c0b8"))
        return a.finish()
    if face == "inner":
        trim(a, s, rgb("8d8a92"), 12)
        a.shape(rr(38, 38, 90, 90, 6), rgb("211e24")).ink(4.5)
        return a.finish()
    trim(a, s, rgb("8d8a92"), 12)
    a.shape(disc(64, 64, 22, n=22), rgb("8d8a92")).cel(rgb("5e5c64"), 4).ink(4.5)
    a.shape(disc(64, 64, 9, n=14), rgb("211e24"))
    return a.finish()


def crafter(face, state=""):
    a, s = canvas(rough_stone())
    trim(a, s, rgb("8d8a92"), 8)
    lit = rgb("ff3a2a")
    if face == "bottom":
        panel(a, 16, 16, 112, 112, rgb("4a4a54"), hi=rgb("80808c"))
        return a.finish()
    if face == "top":
        p = panel(a, 14, 14, 114, 114, rgb("5a1a14") if state != "crafting" else rgb("a8241c"), r=4, hi=rgb("a85a50"))
        for y in (30, 64, 98):
            for x in (30, 64, 98):
                c = rgb("ff8a5a") if state == "crafting" else (rgb("ff3a2a") if state == "triggered" else rgb("8a2418"))
                a.shape(rr(x - 12, y - 12, x + 12, y + 12, 3), c).ink(3)
        return a.finish()
    wood = panel(a, 10, 62, 118, 118, rgb("c98a3f"), r=3, hi=rgb("eeb868"))
    wood.line([(10, 90), (118, 90)], 2.6, taper=False, smooth=False)
    if face == "east":
        tool_hammer(a, 90, 74)
    if face in ("east", "west"):
        tool_pick(a, 40, 72)
    if face in ("north", "south"):
        a.shape(rr(24, 16, 104, 56, 6), rgb("211e24")).ink(4.5)
    else:
        a.shape(rr(24, 22, 104, 50, 5), rgb("4a4a54")).ink(4)
    dot = lit if state in ("triggered", "crafting") else rgb("5a1a14")
    if face in ("north", "south"):
        for x in (46, 82):
            d = a.shape(disc(x, 36, 9, n=12), dot)
            d.ink(3.2)
    else:
        a.shape(disc(64, 36, 8, n=12), dot).ink(3.2)
    return a.finish()


def redstone_lamp(on):
    frame_c, lo = (rgb("c07a3a"), rgb("6d3e18")) if not on else (rgb("e0964a"), rgb("8a4f20"))
    a, s = canvas(fill=rgb("3a1f10") if not on else rgb("ffd86a"))
    for x0, y0 in ((6, 6), (70, 6), (6, 70), (70, 70)):
        c = rgb("6d3a1f") if not on else rgb("fff0a8")
        q = a.shape(rr(x0, y0, x0 + 52, y0 + 52, 12), c)
        q.cel(rgb("4a2412") if not on else rgb("ffc24a"), 5)
        if on:
            q.paint(disc(x0 + 22, y0 + 22, 11, n=12), WHITE, smooth=False)
        q.ink(3.6)
    cross = a.shape([(58, 0), (70, 0), (70, 58), (128, 58), (128, 70), (70, 70), (70, 128), (58, 128), (58, 70), (0, 70), (0, 58), (58, 58)], frame_c)
    cross.cel(lo, 3).ink(3.2)
    rivets(s, [(64, 64)], rgb("2a1408"), 5)
    return a.finish()


def target():
    a, s = canvas(fill=rgb("efe0c0"))
    s.line([(0, 2), (128, 2)], 3, WHITE)
    for r0, c in ((58, rgb("e0322a")), (42, rgb("fff6e6")), (26, rgb("e0322a")), (11, rgb("fff6e6"))):
        a.shape(disc(64, 64, r0, n=36), c).ink(3.4)
    a.outline([(0, 0), (128, 0), (128, 128), (0, 128)], 3.4)
    return a.finish()


def lodestone(face):
    a, s = canvas(tile("stone"))
    trim(a, s, rgb("8d8a92"), 10)
    if face == "top":
        a.shape(disc(64, 64, 38, n=28), rgb("5a5a66")).cel(rgb("34343c"), 5).ink(5)
        a.shape(disc(64, 64, 22, n=22), rgb("c8ccd4")).ink(4)
        a.shape([(64, 44), (72, 64), (64, 84), (56, 64)], rgb("d8352a")).ink(2.8)
    else:
        for y in (42, 86):
            p = panel(a, 10, y - 11, 118, y + 11, rgb("5a5a66"), r=3, hi=rgb("a0a0ac"))
            p.line([(24, y), (104, y)], 2.8, rgb("c8ccd4"), taper=False, smooth=False)
    return a.finish()


def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        out.paste(f, (0, i * h))
    return out


# ---------------------------------------------------------------- HUD icons

ICON = 72  # vanilla is 9 px; eight times that keeps edges clean at every GUI scale


def scale_pts(pts, f, cx=64, cy=66):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


HEART = path([(64, 40), (84, 14), (114, 16), (126, 46), (106, 82), (64, 122)], [(64, 122), (22, 82), (2, 46), (14, 16), (44, 14), (64, 40)])
HEART_COL = {"": ("f0282c", "a8121c", "ffc0c0"), "absorbing_": ("ffcf3a", "c88a14", "fff6c0"), "frozen_": ("7ae0f6", "2f9ac8", "ffffff"),
             "poisoned_": ("9aa82a", "5e6a14", "e0ec7a"), "withered_": ("3a3a42", "1c1c22", "8a8a96"), "vehicle_": ("c47a3a", "7a4620", "f0b880")}


def heart_container(blink=False, hardcore=False):
    a = Art(ICON)
    col = WHITE if blink else INK
    if hardcore:
        for m in (1, -1):
            a.shape([(64 - m * 42, 22), (64 - m * 58, 2), (64 - m * 22, 12)], col)
    s = a.shape(HEART, rgb("2a2028"))
    s.ink(16, col)
    return a.finish()


def heart_fill(kind="", half=None, blink=False, hardcore=False):
    a = Art(ICON)
    b, lo, hi = [rgb(c) for c in HEART_COL[kind]]
    if blink:
        b, lo = light(b, .45), light(lo, .35)
    s = a.shape(scale_pts(HEART, .86), b)
    s.cel(lo, 13)
    if hardcore:
        for m in (1, -1):
            s.line([(64 - m * 40, 46), (64 - m * 18, 60)], 11, lo, taper=False, smooth=False)
            s.paint(disc(64 - m * 22, 66, 7, n=10), rgb("15110f"), smooth=False)
    s.line([(22, 52), (30, 32), (48, 30)], 12, hi)
    if half == "left":
        s.paint([(64, 0), (128, 0), (128, 128), (64, 128)], CLEAR, smooth=False)
    elif half == "right":
        s.paint([(0, 0), (64, 0), (64, 128), (0, 128)], CLEAR, smooth=False)
    return a.finish()


MEAT = curve([(10, 42), (24, 14), (56, 8), (84, 22), (94, 52), (82, 76), (56, 88), (28, 80)])
BONE = ribbon([(70, 72), (92, 92), (106, 106)], 8)
FOOD_COL = {"": ("d0703a", "8f3f1c", "ffc08a"), "hunger": ("7a8a3a", "4a5a20", "b8c86a")}


def food_empty(hunger=False):
    a = Art(ICON)
    for pts in (BONE, disc(112, 108, 12, n=10), disc(102, 118, 12, n=10), MEAT):
        s = a.shape(pts, rgb("2a2028") if not hunger else rgb("1f2a18"))
        s.ink(14)
    for pts in (BONE, disc(112, 108, 12, n=10), disc(102, 118, 12, n=10), MEAT):
        a.shape(pts, rgb("2a2028") if not hunger else rgb("1f2a18"))
    return a.finish()


def food_fill(hunger=False, half=False):
    a = Art(ICON)
    b, lo, hi = [rgb(c) for c in FOOD_COL["hunger" if hunger else ""]]
    bone = rgb("fff3d6") if not hunger else rgb("c8d08a")
    a.shape(BONE, bone)
    a.shape(disc(112, 108, 9, n=10), bone)
    a.shape(disc(102, 118, 9, n=10), bone)
    m = a.shape(scale_pts(MEAT, .9, 50, 46), b)
    m.cel(lo, 13)
    m.line([(24, 42), (32, 26), (50, 20)], 10, hi)
    if half:
        # vanilla's half shank keeps the bone end, because the bar drains from the left
        m.paint([(0, 0), (40, 0), (40, 128), (0, 128)], CLEAR, smooth=False)
    return a.finish()


CHEST = path([(40, 10), (64, 26), (88, 10)], [(88, 10), (116, 14), (126, 48), (108, 56)], [(108, 56), (106, 120)], [(106, 120), (22, 120)], [(22, 120), (20, 56)], [(20, 56), (2, 48), (12, 14), (40, 10)])


def armor(state):
    a = Art(ICON)
    empty, steel, lo, hi = rgb("3d3d44"), rgb("cfd8e0"), rgb("8d9bab"), WHITE
    s = a.shape(CHEST, empty if state == "empty" else steel)
    if state != "empty":
        s.cel(lo, 13)
        s.line([(30, 30), (24, 20), (42, 18)], 10, hi)
        s.line([(34, 66), (38, 96)], 9, hi)
    if state == "half":
        s.paint([(64, 0), (128, 0), (128, 128), (64, 128)], empty, smooth=False)
        s.line([(64, 26), (64, 120)], 6, INK, taper=False, smooth=False)
    s.ink(12)
    return a.finish()


# ---------------------------------------------------------------- the moon

def moon(phase):
    """The sky adds this texture to the background, so black reads as clear sky and the halo stays from vanilla."""
    with zipfile.ZipFile(JAR) as z:
        v = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/environment/celestial/moon/{phase}.png"))).convert("RGBA")
    a = Art()
    cleaned = np.asarray(v).copy()
    cleaned[12:20, 12:20, :3] = np.median(np.concatenate([cleaned[10:22, 10:12, :3].reshape(-1, 3), cleaned[10:22, 20:22, :3].reshape(-1, 3)]), axis=0)
    a.im.paste(Image.fromarray(cleaned, "RGBA").resize(a.im.size, Image.BICUBIC), (0, 0))
    r = 18
    if phase == "new_moon":
        a.shape(disc(64, 64, r, n=30), rgb("0f1420")).ink(2.4, rgb("3a4258"))
        return a.finish()
    lit = {"full_moon": 1, "waxing_gibbous": -.5, "waning_gibbous": -.5, "first_quarter": 0, "third_quarter": 0, "waxing_crescent": .5, "waning_crescent": .5}[phase]
    right = phase.startswith("waxing") or phase == "first_quarter"
    body = a.shape(disc(64, 64, r, n=36), rgb("0f1420"))
    # the lit part: half a disc plus or minus an ellipse at the terminator
    if phase == "full_moon":
        body.paint(disc(64, 64, r, n=36), rgb("f0f2f6"), smooth=False)
    else:
        sign = 1 if right else -1
        half = [(64 + sign * r * math.cos(math.radians(t)), 64 + r * math.sin(math.radians(t))) for t in range(-90, 91, 6)]
        term = [(64 + sign * r * lit * math.cos(math.radians(t)), 64 + r * math.sin(math.radians(t))) for t in range(90, -91, -6)]
        body.paint(half + term, rgb("f0f2f6"), smooth=False)
    for x, y, c in ((58, 56, 4.5), (70, 62, 3.2), (60, 72, 3.6), (72, 74, 2.4)):
        body.paint(disc(x, y, c, n=10), rgb("b0b8c8"), smooth=False)
    if phase != "full_moon":
        sign = 1 if right else -1
        dark_half = [(64 - sign * r * math.cos(math.radians(t)), 64 + r * math.sin(math.radians(t))) for t in range(-90, 91, 6)]
        term2 = [(64 + sign * r * lit * math.cos(math.radians(t)), 64 + r * math.sin(math.radians(t))) for t in range(90, -91, -6)]
        body.paint(dark_half + term2, rgb("0f1420"), smooth=False)
    return a.finish()


# ---------------------------------------------------------------- the list

# ---------------------------------------------------------------- 26.4 calcite, ice and soulshale

CALC, CALC_LO, CALC_HI = rgb("d9dbd7"), rgb("a1a29f"), rgb("eef0ec")  # the pack's own calcite
PICE, PICE_LO, PICE_HI = rgb("80b5ff"), rgb("4f86e0"), rgb("cfe4ff")  # the pack's packed ice
SOUL, SOUL_LO, SOUL_HI = rgb("1b5c58"), rgb("0b3a3c"), rgb("3f8a80")  # chiseled soulshale's teal


def calcite_pillar(face):
    """Fluted like vanilla's stripes on the side; a carved ring on the end."""
    if face == "side":
        a, s = canvas(fill=CALC_LO)  # plain grey grooves between the flutes
        for x0 in range(3, 128, 32):  # four flutes; they run off the top and bottom, so the side tiles upward
            f = panel(a, x0, -8, x0 + 26, 136, CALC_HI, r=10, hi=WHITE)
            f.paint([(x0 + 17, -8), (x0 + 27, -8), (x0 + 27, 136), (x0 + 17, 136)], CALC, smooth=False)  # the round's shade
            f.line([(x0 + 17, -4), (x0 + 17, 132)], 2.2, CALC_LO, taper=False)
        return a.finish()
    a, s = canvas(tile("calcite"))
    panel(a, 8, 8, 120, 120, CALC, r=6, hi=CALC_HI)
    a.shape(rr(30, 30, 98, 98, 8), CALC_LO).ink(4.5)
    panel(a, 42, 42, 86, 86, CALC_HI, r=5, hi=WHITE)
    return a.finish()


def polished_calcite(face):
    """A dressed slab on the pack's calcite; the slab side is the same slab cut in two."""
    a, s = canvas(fill=CALC_LO)  # the joint between slabs, grey like the pack's smooth stone
    r = random.Random(hash_of(face))
    halves = ((5, 5, 123, 60), (5, 68, 123, 123)) if face == "slab_side" else ((5, 5, 123, 123),)
    for x0, y0, x1, y1 in halves:
        p = panel(a, x0, y0, x1, y1, rgb("e2e4e0"), r=6, hi=WHITE)
        for _ in range(int((x1 - x0) * (y1 - y0) / 900)):  # faint calcite mottling
            p.paint(disc(r.uniform(x0 + 8, x1 - 8), r.uniform(y0 + 8, y1 - 8), r.uniform(5, 10), n=10, ry=r.uniform(4, 7)), CALC)
        p.line([(x0 + 14, y1 - 12), (x1 - 30, y1 - 12)], 2.2, CALC_LO)
        p.gloss(x0 + 18, y0 + 14, 12, -.25, 3.2, WHITE, False)
    return a.finish()


def chiseled_packed_ice():
    """A snowflake carved into a raised ice panel."""
    a, s = canvas(tile("packed_ice"))
    panel(a, 8, 8, 120, 120, rgb("93c0ff"), r=6, hi=PICE_HI)
    arms = []
    for k in range(6):
        t = math.radians(90 + 60 * k)
        c, n = math.cos(t), math.sin(t)
        arms.append([(64 + 12 * c, 64 + 12 * n), (64 + 44 * c, 64 + 44 * n)])
        for side in (-1, 1):
            u = t + side * math.radians(42)
            arms.append([(64 + 28 * c, 64 + 28 * n), (64 + 28 * c + 13 * math.cos(u), 64 + 28 * n + 13 * math.sin(u))])
    for w, col in ((10, None), (4.6, PICE_LO)):
        for pts in arms:
            a.stroke(pts, w, col, taper=False, smooth=False)
    a.shape(disc(64, 64, 13, n=6), PICE_LO).ink(4)
    a.shape(disc(64, 64, 5.5, n=6), PICE_HI)
    return a.finish()


def chiseled_soulshale():
    """Vanilla's carved face in a framed panel: a heavy brow, two sockets and a row of teeth."""
    a, s = canvas(fill=SOUL)
    r = random.Random(hash_of("chiseled_soulshale"))
    for _ in range(14):
        x, y = r.uniform(0, 128), r.uniform(0, 128)
        s.paint(disc(x, y, r.uniform(5, 11), n=10, ry=r.uniform(4, 8)), SOUL_HI if r.random() < .4 else SOUL_LO, smooth=False)
    trim(a, s, rgb("216860"), 10)
    p = a.shape(rr(18, 18, 110, 110, 5), SOUL_LO)
    p.ink(4.5)
    panel(a, 26, 26, 102, 42, rgb("26746b"), r=3, hi=SOUL_HI)  # brow
    for x in (34, 72):  # eye sockets, pupils lit like soul fire
        a.shape(rr(x, 52, x + 22, 66, 4), rgb("06313f")).ink(3.6)
        a.shape(disc(x + 11, 59, 3.2, n=8), rgb("7ae8d8"))
    m = a.shape(rr(34, 78, 94, 98, 4), rgb("06313f"))
    m.ink(3.6)
    for x in range(40, 92, 10):  # teeth
        a.shape(rr(x, 79, x + 7, 89, 2), rgb("2f8a80")).ink(2.6)
    p.hatch(24, 96, -.9, 12, 3, gap=5)  # shadow under the brow side of the panel
    return a.finish()


def build():
    items = {}
    for w in WOODS:
        for part, name in (("top", f"{w}_door_top"), ("bottom", f"{w}_door_bottom"), ("trap", f"{w}_trapdoor")):
            items[f"block/{name}"] = lambda w=w, part=part: wood_door(w, part)
    for c in COPPERS:
        for part, name in (("top", f"{c}_door_top"), ("bottom", f"{c}_door_bottom"), ("trap", f"{c}_trapdoor")):
            items[f"block/{name}"] = lambda c=c, part=part: copper_door(c, part)
    items["block/iron_door_top"] = lambda: iron_door("top")
    items["block/iron_door_bottom"] = lambda: iron_door("bottom")
    B = {
        "furnace_front": lambda: furnace("front"), "furnace_front_on": lambda: furnace("front_on"), "furnace_side": lambda: furnace("side"), "furnace_top": lambda: furnace("top"),
        "blast_furnace_front": lambda: blast_furnace("front"), "blast_furnace_side": lambda: blast_furnace("side"), "blast_furnace_top": lambda: blast_furnace("top"),
        "blast_furnace_front_on": lambda: strip([blast_furnace("front", .75), blast_furnace("front", 1)]),
        "smoker_front": lambda: smoker("front"), "smoker_side": lambda: smoker("side"), "smoker_top": lambda: smoker("top"), "smoker_bottom": lambda: smoker("bottom"),
        "smoker_front_on": lambda: strip([smoker("front", 0), smoker("front", 5), smoker("front", -5)]),
        "dispenser_front": lambda: face_block("dispenser"), "dispenser_front_vertical": lambda: face_block("dispenser_vertical"),
        "dropper_front": lambda: face_block("dropper"), "dropper_front_vertical": lambda: face_block("dropper_vertical"),
        "crafting_table_front": lambda: crafting_table("front"), "crafting_table_side": lambda: crafting_table("side"), "crafting_table_top": lambda: crafting_table("top"),
        "anvil": anvil, "anvil_top": lambda: anvil("whole"), "chipped_anvil_top": lambda: anvil("chipped"), "damaged_anvil_top": lambda: anvil("damaged"),
        "bookshelf": bookshelf, "jack_o_lantern": lambda: pumpkin_face(True), "carved_pumpkin": lambda: pumpkin_face(False),
        "tnt_side": lambda: tnt("side"), "tnt_top": lambda: tnt("top"), "tnt_bottom": lambda: tnt("bottom"),
        "observer_front": lambda: observer("front"), "observer_back": lambda: observer("back"), "observer_back_on": lambda: observer("back_on"),
        "observer_side": lambda: observer("side"), "observer_top": lambda: observer("top"),
        "note_block": note_block, "jukebox_side": lambda: jukebox("side"), "jukebox_top": lambda: jukebox("top"), "jukebox_bottom": lambda: jukebox("bottom"),
        "calcite_pillar_side": lambda: calcite_pillar("side"), "calcite_pillar_top": lambda: calcite_pillar("top"),
        "polished_calcite": lambda: polished_calcite("full"), "polished_calcite_slab_side": lambda: polished_calcite("slab_side"),
        "chiseled_packed_ice": chiseled_packed_ice, "chiseled_soulshale": chiseled_soulshale,
        "barrel_side": lambda: barrel("side"), "barrel_top": lambda: barrel("top"), "barrel_top_open": lambda: barrel("top_open"), "barrel_bottom": lambda: barrel("bottom"),
        "loom_front": lambda: loom("front"), "loom_side": lambda: loom("side"), "loom_top": lambda: loom("top"), "loom_bottom": lambda: loom("bottom"),
        "cartography_table_side1": lambda: cartography("side1"), "cartography_table_side2": lambda: cartography("side2"),
        "cartography_table_side3": lambda: cartography("side3"), "cartography_table_top": lambda: cartography("top"),
        "fletching_table_front": lambda: fletch("front"), "fletching_table_side": lambda: fletch("side"), "fletching_table_top": lambda: fletch("top"),
        "smithing_table_front": lambda: smithing("front"), "smithing_table_side": lambda: smithing("side"), "smithing_table_top": lambda: smithing("top"), "smithing_table_bottom": lambda: smithing("bottom"),
        "beehive_front": lambda: beehive("front"), "beehive_front_honey": lambda: beehive("front_honey"), "beehive_side": lambda: beehive("side"), "beehive_end": lambda: beehive("end"),
        "bee_nest_front": lambda: bee_nest("front"), "bee_nest_front_honey": lambda: bee_nest("front_honey"), "bee_nest_side": lambda: bee_nest("side"),
        "bee_nest_top": lambda: bee_nest("top"), "bee_nest_bottom": lambda: bee_nest("bottom"),
        "piston_side": lambda: piston("side"), "piston_top": lambda: piston("top"), "piston_top_sticky": lambda: piston("top_sticky"),
        "piston_bottom": lambda: piston("bottom"), "piston_inner": lambda: piston("inner"),
        "crafter_north": lambda: crafter("north"), "crafter_north_crafting": lambda: crafter("north", "crafting"), "crafter_east": lambda: crafter("east"),
        "crafter_east_crafting": lambda: crafter("east", "crafting"), "crafter_east_triggered": lambda: crafter("east", "triggered"),
        "crafter_south": lambda: crafter("south"), "crafter_south_triggered": lambda: crafter("south", "triggered"), "crafter_west": lambda: crafter("west"),
        "crafter_west_crafting": lambda: crafter("west", "crafting"), "crafter_west_triggered": lambda: crafter("west", "triggered"),
        "crafter_top": lambda: crafter("top"), "crafter_top_crafting": lambda: crafter("top", "crafting"), "crafter_top_triggered": lambda: crafter("top", "triggered"),
        "crafter_bottom": lambda: crafter("bottom"), "redstone_lamp": lambda: redstone_lamp(False), "redstone_lamp_on": lambda: redstone_lamp(True),
        "target_side": target, "target_top": target, "lodestone_side": lambda: lodestone("side"), "lodestone_top": lambda: lodestone("top"),
    }
    items.update({f"block/{k}": v for k, v in B.items()})
    H = "gui/sprites/hud/"
    items.update({f"{H}heart/container": heart_container, f"{H}heart/container_blinking": lambda: heart_container(True),
                  f"{H}heart/container_hardcore": lambda: heart_container(False, True), f"{H}heart/container_hardcore_blinking": lambda: heart_container(True, True),
                  f"{H}heart/vehicle_container": heart_container, f"{H}heart/vehicle_full": lambda: heart_fill("vehicle_"),
                  f"{H}heart/vehicle_half": lambda: heart_fill("vehicle_", "right")})
    for kind in ("", "absorbing_", "frozen_", "poisoned_", "withered_"):
        for hard in ("", "hardcore_"):
            for fill in ("full", "half"):
                for blink in ("", "_blinking"):
                    items[f"{H}heart/{kind}{hard}{fill}{blink}"] = lambda k=kind, h=hard, f=fill, b=blink: heart_fill(k, "left" if f == "half" else None, bool(b), bool(h))
    items.update({f"{H}food_empty": food_empty, f"{H}food_empty_hunger": lambda: food_empty(True), f"{H}food_full": food_fill,
                  f"{H}food_full_hunger": lambda: food_fill(True), f"{H}food_half": lambda: food_fill(False, True), f"{H}food_half_hunger": lambda: food_fill(True, True),
                  f"{H}armor_empty": lambda: armor("empty"), f"{H}armor_full": lambda: armor("full"), f"{H}armor_half": lambda: armor("half")})
    for p in ("full_moon", "waning_gibbous", "third_quarter", "waning_crescent", "new_moon", "waxing_crescent", "first_quarter", "waxing_gibbous"):
        items[f"environment/celestial/moon/{p}"] = lambda p=p: moon(p)
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    out = HERE / "hand_mobs" if args.install else Path(args.out)
    items = build()
    names = args.only.split(",") if args.only else list(items)
    for name in names:
        p = out / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        items[name]().save(p)
    print(len(names), "textures")


if __name__ == "__main__":
    main()
