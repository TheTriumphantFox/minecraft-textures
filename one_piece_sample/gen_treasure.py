"""
gen_treasure.py -- tier 2 of the One Piece plan: items and archaeology recast from the series. Fan art, for personal use.

  * emerald as Beri notes, compass as the Log Pose and recovery compass as the Eternal Pose (32 frames each, the
    needle still turns), empty and filled maps as sea charts (the filled one shows the Red Line and the Grand Line),
    chorus fruit as the Mera Mera no Mi, name tag as a vivre card
  * the enchanted golden apple as the Gomu Gomu no Mi. It shares golden_apple.png with the plain golden apple, so it
    gets its own texture and a model file pointing at it (both under hand_text/<version>/, which the builds copy in)
  * the 23 pottery sherds as One Piece motifs, each echoing its vanilla meaning (archer: Usopp's slingshot, mourner:
    a Poneglyph, prize: a bounty poster...). The same motif is carved on the decorated pot's side, so a sherd still
    shows what it puts on a pot; the pot's terracotta, bands, base and plain side stay as gen_blocks_more.py draws them
  * 1.21.1's filled map also draws a markings layer tinted with the map's colour; it gets a route to an X that fits the chart
  * the eight banner pattern items that gen_flags.py recast as Jolly Rogers now show those flags (tier 1 left the
    old vanilla glyphs on them)

Runs after gen_items.py, gen_items_more.py, gen_blocks_more.py and gen_flags.py (it overwrites some of their files).
Usage: python3 gen_treasure.py [--out DIR]   # default: install into hand_mobs/ and hand_text/
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image

import gen_blocks_more as gb
import gen_flags
import gen_items_more as gm
from gen_items import INK, WHITE, Art, Shape, curve, dark, disc, rgb, ribbon
from op_canvas import SANS, SERIF, Canvas, lite

HERE = Path(__file__).resolve().parent
VERSIONS = ("26.4", "1.21.1")


# ---------------------------------------------------------------- Beri notes (emerald)
NOTE, NOTE_LO, NOTE_INK = rgb("cfe8b0"), rgb("98c47a"), rgb("3f6a34")


def rot(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def beri_sign(c, x, y, h, col):
    c.text("B", x, y, h, col, font=SERIF)
    for dx in (-.12, .12):
        c.stroke([(x + dx * h, y - h * .72), (x + dx * h, y + h * .72)], max(1.2, h * .11), col, taper=False, smooth=False)


def beri_notes():
    c = Canvas(128, 128)
    for i, ang in enumerate((-.28, -.1, .1)):
        pts = rot([(14, 38), (114, 38), (114, 92), (14, 92)], 64, 66, ang)
        s = c.shape(pts, NOTE)
        s.cel(NOTE_LO, 5)
        inner = rot([(22, 45), (106, 45), (106, 85), (22, 85)], 64, 66, ang)
        s.line(inner + [inner[0]], 2.2, NOTE_INK, taper=False, smooth=False)
        s.ink(4.5)
    s.paint(disc(64, 65, 17, ry=15), lite(NOTE, .5), smooth=False)
    s.line(disc(64, 65, 17, ry=15) + [disc(64, 65, 17, ry=15)[0]], 2.4, NOTE_INK, taper=False, smooth=False)
    beri_sign(c, 64, 65, 20, NOTE_INK)
    for x, y in ((30, 52), (98, 80)):  # corner values
        c.text("1", x, y, 9, NOTE_INK, font=SANS)
    s.gloss(26, 48, 10, -.4, 3, WHITE, dot=False)
    return c.done(alpha="cut")


# ---------------------------------------------------------------- Log Pose and Eternal Pose
def pose_needle(a, i, tip, tail, cx=64, cy=56, r=26):
    dx, dy = gm.needle_points(i)
    ln = math.hypot(dx, dy)
    px, py = -dy / ln, dx / ln
    nose, back = (cx + dx * r, cy + dy * r), (cx - dx * r * .72, cy - dy * r * .72)
    side = lambda s: (cx + px * s, cy + py * s)
    a.shape([back, side(6), side(-6)], tail).ink(2.6)
    a.shape([nose, side(6), side(-6)], tip).ink(2.6)
    a.shape(disc(cx, cy, 4, n=10, ry=3.4), rgb("f2b632")).ink(2.2)


def clip(a, pts):
    """A shape to draw inside without painting it first."""
    return Shape(a, pts, a.mask(pts))


def glass(a, cx, cy, r, tint):
    g = a.shape(disc(cx, cy, r, n=36), tint)
    g.paint(disc(cx + r * .25, cy + r * .3, r * .8, n=30), dark(tint, .88), smooth=False)
    return g


def log_pose(i):
    """A glass ball on a wrist strap; the needle floats inside it."""
    a = Art()
    strap, strap_lo = rgb("8a5a2c"), rgb("5e3a1a")
    s = a.shape([(4, 92), (124, 92), (124, 114), (4, 114)], strap)
    s.paint([(4, 108), (124, 108), (124, 114), (4, 114)], strap_lo, smooth=False)
    for x in (16, 28, 100, 112):
        s.paint(disc(x, 103, 2.6, n=8), strap_lo, smooth=False)
    s.ink(5)
    cup = a.shape([(38, 80), (90, 80), (84, 100), (44, 100)], rgb("e8b13a"))
    cup.cel(rgb("a87a1c"), 4).ink(4.5)
    g = glass(a, 64, 54, 36, rgb("bfe8ff"))
    g.ink(5)
    a.shape(disc(64, 66, 24, n=28, ry=9), rgb("9fd0ee")).ink(2)  # the dial plate seen through the glass
    pose_needle(a, i, rgb("e0241c"), rgb("f4f4f4"), cy=62, r=22)
    clip(a, disc(64, 54, 36, n=36)).gloss(46, 34, 14, -.9, 6)
    return a.finish()


def eternal_pose(i):
    """A glass ball held in a wooden stand, with a blank name plate; the needle is teal like the recovery compass's."""
    a = Art()
    wood, wood_lo, plate = rgb("9a6434"), rgb("6a3e1c"), rgb("f2e2b4")
    for x in (22, 100):  # posts
        a.shape([(x - 6, 20), (x + 6, 20), (x + 6, 104), (x - 6, 104)], wood).cel(wood_lo, 3).ink(4)
    for y in (12, 104):  # top and base
        a.shape([(10, y), (118, y), (118, y + 12), (10, y + 12)], wood).cel(wood_lo, 4).ink(4.5)
    g = glass(a, 64, 60, 32, rgb("c8f4ee"))
    g.ink(5)
    a.shape(disc(64, 70, 21, n=28, ry=8), rgb("8fd8d0")).ink(2)
    pose_needle(a, i, rgb("2ab0b8"), rgb("a8fff4"), cy=66, r=19)
    clip(a, disc(64, 60, 32, n=36)).gloss(48, 42, 12, -.9, 5)
    p = a.shape([(40, 106), (88, 106), (88, 114), (40, 114)], plate)
    p.ink(3)
    return a.finish()


# ---------------------------------------------------------------- sea charts (maps)
def chart_rose(s, x, y, r, col):
    for ang in range(0, 360, 90):
        t = math.radians(ang)
        s.paint([(x + math.cos(t) * r, y + math.sin(t) * r), (x + math.cos(t + .5) * r * .28, y + math.sin(t + .5) * r * .28),
                 (x, y), (x + math.cos(t - .5) * r * .28, y + math.sin(t - .5) * r * .28)], col, smooth=False)
    s.line(disc(x, y, r * .55, n=20) + [disc(x, y, r * .55, n=20)[0]], 1.6, col, taper=False, smooth=False)


def empty_chart():
    a = Art()
    s = gm.parchment(a)
    for k in range(1, 4):  # faint grid
        s.line([(22, 22 + k * 22), (106, 22 + k * 22)], 1.4, rgb("d8c49a"), taper=False, smooth=False)
        s.line([(22 + k * 22, 22), (22 + k * 22, 106)], 1.4, rgb("d8c49a"), taper=False, smooth=False)
    chart_rose(s, 64, 64, 22, rgb("b8965c"))
    s.ink(6)
    return a.finish()


def sea_chart():
    """The world of the series: the Red Line runs north to south, the Grand Line crosses it, calm belts either side."""
    a = Art()
    s = gm.parchment(a)
    s.paint([(22, 24), (108, 24), (104, 106), (24, 108)], rgb("5fb4e0"), smooth=False)
    for y0, y1 in ((52, 56), (72, 76)):  # the calm belts
        s.paint([(18, y0), (110, y0), (110, y1), (18, y1)], rgb("8fd0ee"), smooth=False)
    s.paint([(18, 57), (110, 57), (110, 71), (18, 71)], rgb("3f8fcc"), smooth=False)  # the Grand Line
    s.paint([(56, 18), (72, 18), (70, 110), (58, 110)], rgb("c8463a"), smooth=False)  # the Red Line
    s.line([(58, 18), (57, 110)], 2, rgb("8a2a22"), taper=False, smooth=False)
    for x, y, r in ((34, 38, 4), (90, 40, 3.5), (36, 90, 3.5), (92, 92, 4), (44, 64, 2.6), (84, 64, 2.6), (98, 64, 2.2)):
        s.paint(disc(x, y, r, n=10), rgb("6cc94e"), smooth=False)
    chart_rose(s, 92, 92, 9, rgb("f4e6c4"))
    s.ink(6)
    return a.finish()


def chart_markings():
    """1.21.1 only: the filled map's second layer, which the game tints with the map's colour. A dashed route between
    the chart's islands to an X, drawn light so the tint shows; 26.4 has no such layer."""
    a = Art()
    route = [(36, 90), (30, 76), (40, 62), (54, 50), (76, 44), (88, 40)]
    pts = curve(route, closed=False)
    for i in range(0, len(pts) - 3, 6):
        a.stroke(pts[i:i + 4], 6, INK, taper=False, smooth=False)
        a.stroke(pts[i:i + 4], 3, rgb("f4f4f4"), taper=False, smooth=False)
    for d in ((-1, -1, 1, 1), (-1, 1, 1, -1)):
        seg = [(92 + d[0] * 7, 34 + d[1] * 7), (92 + d[2] * 7, 34 + d[3] * 7)]
        a.stroke(seg, 8, INK, taper=False, smooth=False)
        a.stroke(seg, 4.4, rgb("f4f4f4"), taper=False, smooth=False)
    return a.finish()


# ---------------------------------------------------------------- Devil Fruits
def swirl(s, cx, cy, r, col, w=3.2):
    pts = [(cx + math.cos(t) * r * t / 9, cy + math.sin(t) * r * t / 9) for t in [i * .35 for i in range(27)]]
    s.line(pts, w, col, taper=False, smooth=False)


def devil_fruit(body, lo, mark, leaf=rgb("4fb04a"), swirls=((48, 60, 12), (78, 56, 11), (56, 88, 12), (84, 86, 10))):
    a = Art()
    s = a.shape(curve([(22, 72), (30, 42), (64, 30), (98, 42), (106, 72), (96, 104), (64, 116), (32, 104)]), body)
    s.cel(lo, 10)
    for cx, cy, r in swirls:
        swirl(s, cx, cy, r, mark)
    s.gloss(42, 44, 12, -.9, 5)
    s.ink(5.5)
    a.shape(ribbon([(64, 32), (60, 18), (70, 8), (78, 12)], 3.4), rgb("6a4a2a")).ink(3)  # the curly stem
    a.shape(curve([(66, 20), (86, 8), (104, 14), (88, 26)]), leaf).ink(3)
    return a.finish()


def gomu_gomu():
    return devil_fruit(rgb("8a4ac0"), rgb("5e2a90"), rgb("3a1a60"))


def mera_mera():
    return devil_fruit(rgb("f06a24"), rgb("b83a14"), rgb("ffd23a"))


# ---------------------------------------------------------------- vivre card (name tag)
def vivre_card():
    a = Art()
    s = a.shape([(28, 30), (106, 24), (110, 60), (104, 70), (112, 84), (102, 104), (34, 108), (24, 70)], rgb("fbfaf4"))
    s.cel(rgb("d6d6e0"), 5)
    for y, x1 in ((50, 92), (64, 84), (78, 96)):  # a scrawled name
        s.line([(40, y), (52, y - 3), (62, y + 2), (74, y - 2), (x1, y + 1)], 2.2, rgb("6a6a7a"))
    s.ink(5)
    a.shape(disc(22, 36, 7, n=14), (0, 0, 0, 0))
    a.stroke([(30, 34), (16, 28), (8, 40), (18, 48), (30, 40)], 3.4, rgb("c8a46c"), taper=False)  # the string loop
    return a.finish()


# ---------------------------------------------------------------- sherd and pot motifs
# Each motif is a list of parts in a 100 x 100 box: ("fill", pts) carved, ("line", pts, w) carved,
# ("hole", pts) and ("gap", pts, w) left uncut inside a carved part.
def heart_pts(cx, cy, s):
    out = []
    for i in range(40):
        t = i / 40 * math.tau
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((cx + x * s, cy - y * s))
    return out


def spiral(cx, cy, r, turns=2.2, n=36, out_first=True):
    pts = [(cx + math.cos(t) * r * (1 - k / n), cy + math.sin(t) * r * (1 - k / n)) for k, t in ((k, k / n * turns * math.tau) for k in range(n))]
    return pts if out_first else pts[::-1]


def bones(a, b, w=7):
    out = [("line", [a, b], w)]
    for p in (a, b):
        out.append(("fill", disc(p[0], p[1], w * .8, n=12)))
    return out


def star(cx, cy, r0, r1, n):
    return [(cx + math.cos(i * math.pi / n - math.pi / 2) * (r1 if i % 2 == 0 else r0), cy + math.sin(i * math.pi / n - math.pi / 2) * (r1 if i % 2 == 0 else r0)) for i in range(2 * n)]


def ring(cx, cy, r, w):
    return [("fill", disc(cx, cy, r, n=24)), ("hole", disc(cx, cy, r - w, n=24))]


def swords3():
    out = []
    for a, b in (((16, 88), (84, 12)), ((84, 88), (16, 12)), ((50, 94), (50, 6))):
        out.append(("line", [a, b], 5))
        gx, gy = a[0] + (b[0] - a[0]) * .24, a[1] + (b[1] - a[1]) * .24
        out.append(("fill", disc(gx, gy, 5.5, n=12)))
    return out


MOTIFS = {
    "angler": ("Sea King", [("fill", curve([(6, 66), (14, 42), (36, 26), (64, 24), (88, 34), (98, 48), (74, 50), (52, 52), (30, 58)])),
                            ("fill", curve([(30, 62), (54, 60), (80, 60), (94, 68), (78, 76), (50, 78), (26, 76)])),
                            ("fill", [(30, 32), (38, 8), (52, 28)]),
                            ("hole", disc(62, 36, 5, n=12))] + [("hole", [(x, 50), (x + 5, 50), (x + 2.5, 57)]) for x in (58, 68, 78)]),
    "archer": ("Slingshot", [("line", [(50, 94), (50, 58)], 10), ("line", [(50, 60), (28, 22)], 9), ("line", [(50, 60), (72, 22)], 9),
                             ("line", [(28, 24), (50, 46), (72, 24)], 3), ("fill", disc(50, 46, 6, n=12))]),
    "arms_up": ("Straw Hat", [("fill", disc(50, 64, 44, n=32, ry=13)), ("fill", curve([(26, 62), (28, 36), (50, 24), (72, 36), (74, 62)])),
                              ("gap", [(27, 52), (73, 52)], 7), ("gap", [(12, 70), (88, 70)], 2.5)]),
    "blade": ("Three Swords", swords3()),
    "brewer": ("Sake", [("fill", [(42, 10), (58, 10), (58, 22), (54, 30), (70, 48), (76, 70), (68, 92), (32, 92), (24, 70), (30, 48), (46, 30), (42, 22)]),
                        ("gap", [(43, 24), (57, 24)], 3), ("hole", [(36, 56), (64, 56), (64, 80), (36, 80)]),
                        ("line", [(42, 62), (58, 62)], 3), ("line", [(50, 60), (50, 76)], 3), ("line", [(42, 74), (58, 74)], 3)]),
    "burn": ("Flame", [("fill", curve([(50, 96), (22, 82), (20, 56), (32, 40), (36, 58), (42, 30), (52, 6), (62, 30), (66, 50), (74, 36), (82, 58), (80, 82)])),
                       ("gap", spiral(50, 72, 12, 1.6, 24), 4)]),
    "danger": ("Marine", [("fill", [(50, 58), (34, 38), (4, 30), (20, 52), (40, 70), (50, 74)]), ("fill", [(50, 58), (66, 38), (96, 30), (80, 52), (60, 70), (50, 74)]),
                          ("fill", disc(50, 62, 10, n=16, ry=13)), ("fill", disc(50, 44, 8, n=14))]),
    "explorer": ("Log Pose", [("fill", [(8, 66), (92, 66), (92, 82), (8, 82)]), ("fill", [(38, 66), (62, 66), (58, 74), (42, 74)]),
                              ("fill", disc(50, 40, 28, n=28)), ("hole", disc(50, 40, 21, n=28)), ("line", [(38, 50), (62, 30)], 5),
                              ("fill", disc(50, 40, 4, n=10))]),
    "flow": ("Devil Fruit", [("fill", disc(50, 60, 38, n=32, ry=33)), ("line", [(50, 28), (47, 16), (56, 8)], 4),
                             ("fill", curve([(52, 16), (70, 6), (84, 12), (68, 20)]))]
             + [("gap", spiral(x, y, 10, 1.8, 26), 3.4) for x, y in ((34, 52), (62, 48), (44, 76), (70, 74))]),
    "friend": ("Merry", [("fill", curve([(34, 32), (66, 32), (72, 58), (62, 90), (38, 90), (28, 58)])),
                         ("line", spiral(20, 44, 17, 1.5, 26), 8), ("line", spiral(80, 44, 17, 1.5, 26)[::1], 8),
                         ("fill", curve([(36, 34), (42, 18), (50, 28), (58, 18), (64, 34)])),
                         ("hole", disc(42, 54, 4.5, n=10)), ("hole", disc(58, 54, 4.5, n=10)), ("hole", disc(45, 80, 2.2, n=8)), ("hole", disc(55, 80, 2.2, n=8))]),
    "guster": ("Thundercloud", [("fill", disc(28, 44, 16, n=20)), ("fill", disc(50, 32, 21, n=24)), ("fill", disc(72, 44, 16, n=20)),
                                ("fill", [(14, 44), (86, 44), (86, 60), (14, 60)]),
                                ("fill", [(54, 60), (38, 82), (49, 82), (40, 100), (68, 72), (56, 72), (64, 60)])]),
    "heart": ("Heart Pirates", bones((14, 20), (86, 88)) + bones((86, 20), (14, 88)) + [("fill", heart_pts(50, 52, 2.3)), ("gap", [(36, 54), (50, 64), (64, 54)], 4.5),
                                                                                       ("hole", disc(41, 42, 4, n=10)), ("hole", disc(59, 42, 4, n=10))]),
    "heartbreak": ("Vivre Card", [("fill", [(14, 22), (84, 16), (86, 48), (78, 56), (86, 66), (72, 72), (78, 84), (60, 86), (54, 78), (42, 88), (18, 86)]),
                                  ("gap", [(26, 38), (40, 34), (52, 40), (66, 34)], 3), ("gap", [(26, 54), (42, 50), (56, 56)], 3),
                                  ("line", [(84, 50), (92, 40), (86, 30), (94, 20)], 3), ("line", [(74, 92), (82, 98)], 3)]),
    "howl": ("Sunny", [("fill", star(50, 50, 34, 47, 14)), ("hole", disc(50, 52, 26, n=28)),
                       ("fill", disc(41, 46, 4, n=10)), ("fill", disc(59, 46, 4, n=10)), ("fill", [(44, 56), (56, 56), (50, 63)]),
                       ("line", [(40, 68), (50, 73), (60, 68)], 3)]),
    "miner": ("Seastone", ring(28, 62, 20, 9) + ring(72, 62, 20, 9) + [("line", [(36, 44), (44, 34), (56, 34), (64, 44)], 6)]),
    "mourner": ("Poneglyph", [("fill", [(18, 28), (54, 16), (86, 26), (50, 38)]), ("fill", [(16, 33), (47, 43), (47, 92), (16, 80)]),
                              ("fill", [(53, 43), (86, 31), (86, 80), (53, 92)])]
                + [("gap", g, 3) for g in ([(22, 50), (41, 56)], [(22, 60), (34, 64)], [(26, 70), (41, 75)], [(59, 52), (80, 45)], [(60, 63), (72, 59)], [(59, 74), (80, 66)])]),
    "plenty": ("Treasure", [("fill", [(14, 48), (86, 48), (86, 90), (14, 90)]), ("fill", curve([(14, 44), (16, 26), (50, 16), (84, 26), (86, 44)])),
                            ("gap", [(30, 18), (30, 90)], 4), ("gap", [(70, 18), (70, 90)], 4), ("gap", [(12, 46), (88, 46)], 3),
                            ("hole", [(42, 52), (58, 52), (58, 68), (42, 68)]), ("fill", disc(50, 60, 3, n=8))]),
    "prize": ("Bounty", [("fill", [(18, 8), (82, 8), (82, 94), (18, 94)]), ("hole", [(25, 15), (75, 15), (75, 26), (25, 26)]),
                         ("hole", [(28, 32), (72, 32), (72, 68), (28, 68)]), ("fill", disc(50, 46, 9, n=14)), ("fill", curve([(32, 68), (36, 58), (50, 54), (64, 58), (68, 68)])),
                         ("hole", [(26, 76), (74, 76), (74, 84), (26, 84)])] + [("fill", [(x, 18), (x + 4, 18), (x + 4, 23), (x, 23)]) for x in (29, 37, 45, 53, 61, 69)]),
    "scrape": ("Anchor", ring(50, 14, 10, 5) + [("line", [(50, 22), (50, 88)], 8), ("line", [(28, 32), (72, 32)], 7),
                                                ("line", [(12, 62), (20, 80), (50, 92), (80, 80), (88, 62)], 8),
                                                ("fill", [(4, 66), (18, 52), (22, 70)]), ("fill", [(96, 66), (82, 52), (78, 70)])]),
    "sheaf": ("Mikan", [("fill", disc(50, 62, 32, n=30)), ("line", [(50, 30), (50, 20)], 4),
                        ("fill", curve([(50, 24), (30, 8), (14, 18), (34, 28)])), ("fill", curve([(52, 24), (72, 8), (88, 18), (68, 28)]))]
             + [("hole", disc(x, y, 1.8, n=8)) for x, y in ((38, 54), (56, 50), (64, 68), (44, 74), (52, 62))]),
    "shelter": ("Mangrove", [("fill", disc(32, 30, 16, n=20)), ("fill", disc(52, 22, 18, n=22)), ("fill", disc(70, 32, 16, n=20)), ("fill", disc(50, 38, 20, n=22)),
                             ("line", [(50, 46), (50, 70)], 10), ("line", [(50, 62), (34, 74), (24, 94)], 6), ("line", [(50, 62), (66, 74), (76, 94)], 6),
                             ("line", [(50, 68), (42, 94)], 5), ("line", [(50, 68), (58, 94)], 5)] + ring(86, 60, 8, 2.6) + ring(14, 72, 6, 2.2) + ring(88, 84, 4.5, 2)),
    "skull": ("Jolly Roger", bones((14, 34), (86, 96)) + bones((86, 34), (14, 96))
              + [("fill", curve([(28, 58), (26, 40), (50, 28), (74, 40), (72, 58), (64, 66), (64, 80), (36, 80), (36, 66)])),
                 ("hole", disc(40, 52, 6, n=12)), ("hole", disc(60, 52, 6, n=12)), ("hole", [(50, 58), (46, 66), (54, 66)]),
                 ("gap", [(44, 70), (44, 80)], 2.5), ("gap", [(50, 70), (50, 80)], 2.5), ("gap", [(56, 70), (56, 80)], 2.5),
                 ("fill", disc(50, 34, 33, n=28, ry=6)), ("fill", curve([(30, 32), (32, 14), (50, 8), (68, 14), (70, 32)])),
                 ("gap", [(31, 26), (69, 26)], 4.5), ("gap", [(17, 40), (83, 40)], 2.4)]),
    "snort": ("Den Den Mushi", [("fill", [(6, 92), (94, 92), (94, 82), (86, 76), (70, 80), (20, 82), (6, 86)]),
                                ("fill", curve([(68, 82), (72, 54), (84, 46), (96, 54), (92, 82)])),
                                ("fill", disc(44, 54, 27, n=28)), ("gap", spiral(44, 54, 20, 2.0, 30), 3),
                                ("line", [(82, 48), (78, 30)], 3), ("line", [(90, 48), (94, 30)], 3), ("fill", disc(78, 28, 4, n=8)), ("fill", disc(94, 28, 4, n=8)),
                                ("line", [(26, 32), (44, 22), (64, 30)], 6), ("fill", disc(25, 33, 6, n=10)), ("fill", disc(65, 31, 6, n=10))]),
}
SHERD, SHERD_LO, SHERD_HI, SHERD_CUT = rgb("c0683c"), rgb("8a4424"), rgb("e8986a"), rgb("3a1a0c")


def place(pts, ox, oy, k):
    return [(ox + (x - 50) * k, oy + (y - 50) * k) for x, y in pts]


def sherd(name):
    a = Art()
    s = a.shape([(24, 24), (54, 12), (90, 16), (112, 38), (106, 74), (112, 104), (72, 120), (40, 110), (18, 96), (24, 60)], SHERD)
    s.cel(SHERD_LO, 7)
    s.line([(32, 28), (58, 20), (88, 24)], 3.4, SHERD_HI)
    k, ox, oy = .66, 65, 66
    for part in MOTIFS[name][1]:
        kind, pts = part[0], place(part[1], ox, oy, k)
        if kind == "fill":
            s.paint(pts, SHERD_CUT, smooth=False)
        elif kind == "hole":
            s.paint(pts, SHERD, smooth=False)
        elif kind == "line":
            s.line(pts, part[2] * k, SHERD_CUT, taper=False, smooth=False)
        else:
            s.line(pts, part[2] * k, SHERD, taper=False, smooth=False)
    s.ink(6)
    return a.finish()


def pot_motif(name):
    """Carved into the pot side between its two bands, with the same lit lip as gen_blocks_more's carvings."""
    def draw(a):
        k, ox, oy = .84, 64, 64
        for part in MOTIFS[name][1]:
            kind, pts = part[0], place(part[1], ox, oy, k)
            if kind == "fill":
                gb.cutin(a, pts, 3)
            elif kind == "line":
                gb.rod(a, pts, part[2] * k)
            elif kind == "hole":
                a.shape(pts, gb.POT).ink(2.4)
            else:
                a.stroke(pts, part[2] * k + 2.4, INK, taper=False, smooth=False)
                a.stroke(pts, part[2] * k, gb.POT, taper=False, smooth=False)
    return draw


def pot_side(name):
    gb.PATTERNS[name] = pot_motif(name)
    return gb.pot_side(name)


# ---------------------------------------------------------------- banner pattern items
def banner_item(pattern):
    """The scroll gen_items_more.py draws, with gen_flags.py's flag on it in brown ink."""
    a = Art()
    gm.scroll_body(a)
    c = Canvas(76, 84)
    gen_flags.DRAW[pattern](c, 38, 42, 66)
    flag = c.done(alpha="cut")
    lum = flag.convert("L")
    alpha = Image.eval(Image.merge("L", (flag.getchannel("A"),)), lambda v: v)
    ink = Image.new("RGBA", flag.size, rgb("5a3a1c"))
    ink.putalpha(Image.composite(alpha, Image.new("L", flag.size, 0), lum.point(lambda v: 255 if v > 170 else 0)))
    ink = ink.resize((ink.width * 4, ink.height * 4), Image.LANCZOS)
    a.im.alpha_composite(ink, (int(26 * 4), int(22 * 4)))
    return a.finish()


# ---------------------------------------------------------------- names (gen_words.py writes them)
NAMES = {"emerald": "Beri", "compass": "Log Pose", "lodestone_compass": "Lodestone Log Pose", "recovery_compass": "Eternal Pose",
         "map": "Empty Sea Chart", "filled_map": "Sea Chart", "enchanted_golden_apple": "Gomu Gomu no Mi", "chorus_fruit": "Mera Mera no Mi",
         "name_tag": "Vivre Card"}
NAMES.update({f"{n}_pottery_sherd": f"{label} Pottery Sherd" for n, (label, _) in MOTIFS.items()})

ITEMS = {"emerald": beri_notes, "map": empty_chart, "filled_map": sea_chart, "chorus_fruit": mera_mera, "name_tag": vivre_card}
ITEMS.update({f"compass_{i:02}": (lambda i=i: log_pose(i)) for i in range(32)})
ITEMS.update({f"recovery_compass_{i:02}": (lambda i=i: eternal_pose(i)) for i in range(32)})
ITEMS.update({f"{n}_pottery_sherd": (lambda n=n: sherd(n)) for n in MOTIFS})
ITEMS.update({f"{p}_banner_pattern": (lambda p=p: banner_item(p)) for p in gen_flags.NAMES})
GOMU_MODEL = {"parent": "minecraft:item/generated", "textures": {"layer0": "minecraft:item/gomu_gomu_no_mi"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="", help="write everything under this folder instead of installing")
    a = ap.parse_args()
    root = Path(a.out) if a.out else HERE
    items = root / "hand_mobs/item"
    pots = root / "hand_mobs/entity/decorated_pot"
    items.mkdir(parents=True, exist_ok=True)
    pots.mkdir(parents=True, exist_ok=True)
    for name, fn in ITEMS.items():
        fn().save(items / f"{name}.png")
    for n in MOTIFS:
        pot_side(n).save(pots / f"{n}_pottery_pattern.png")
    fruit = gomu_gomu()
    for v in VERSIONS:
        d = root / "hand_text" / v
        (d / "textures/item").mkdir(parents=True, exist_ok=True)
        (d / "models/item").mkdir(parents=True, exist_ok=True)
        fruit.save(d / "textures/item/gomu_gomu_no_mi.png")
        (d / "models/item/enchanted_golden_apple.json").write_text(json.dumps(GOMU_MODEL, indent=2) + "\n")
    chart_markings().save(root / "hand_text/1.21.1/textures/item/filled_map_markings.png")
    print(f"wrote {len(ITEMS)} items, {len(MOTIFS)} pot sides, and the Gomu Gomu no Mi with its model for {len(VERSIONS)} versions")


if __name__ == "__main__":
    main()
