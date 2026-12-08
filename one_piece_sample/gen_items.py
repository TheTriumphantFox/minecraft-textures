"""
gen_items.py -- items drawn as shapes instead of traced from vanilla's 16 px art.

The ink filter can only follow vanilla's pixels, so its items keep a staircase silhouette. These recipes share nothing
with those pixels except what an item is, where it sits in the square, and how it is held.

Coordinates are 0..128 whatever the output size. Light comes from the top left.

Layered items follow vanilla's model layers: leather armour's base and the potion liquid are greyscale because the game
tints them, and the bottle sits over the liquid, so its belly is see-through.

Run: python3 gen_items.py --out DIR      # write somewhere to look at
     python3 gen_items.py --install      # write hand_mobs/item/, which gen_op.py routes as hand-drawn
"""

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
INK = (21, 17, 15, 255)
GREY_INK = (18, 18, 18, 255)
CLEAR = (0, 0, 0, 0)
LIGHT = (.7071, .7071)  # outlines get heavier on the side facing away from the light


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def grey(v):
    return (v, v, v, 255)


WHITE = rgb("ffffff")


def dark(c, f=.72):
    return tuple(int(v * f) for v in c[:3]) + (255,)


def curve(pts, closed=True, n=14):
    """Catmull-Rom through the control points."""
    out = []
    m = len(pts)
    for i in range(m if closed else m - 1):
        if closed:
            p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        else:
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, m - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                   + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def path(*segments):
    """Smooth runs joined at sharp corners. Each run is an open curve; a run of two points is a straight edge."""
    out = []
    for s in segments:
        out += curve(s, closed=False)[:-1]
    return out


def ribbon(centre, width):
    """A closed outline around a centre line. `width` maps 0..1 along the line to a half width."""
    c = curve(centre, closed=False)
    a, b = [], []
    for i, (x, y) in enumerate(c):
        x0, y0 = c[max(i - 1, 0)]
        x1, y1 = c[min(i + 1, len(c) - 1)]
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        h = width(i / (len(c) - 1)) if callable(width) else width
        a.append((x + nx * h, y + ny * h))
        b.append((x - nx * h, y - ny * h))
    return a + b[::-1]


def disc(x, y, r, n=28, ry=None):
    return [(x + r * math.cos(2 * math.pi * i / n), y + (ry or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def sym(pts):
    """A shape mirrored about x=64: give the right side from top to bottom."""
    return pts + [(128 - x, y) for x, y in reversed(pts)]


def axis(a, b):
    """P(t, s): t along a->b, s pixels to the side."""
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    return lambda t, s=0: (a[0] + (b[0] - a[0]) * t - uy * s, a[1] + (b[1] - a[1]) * t + ux * s)


def _line(d, c, w, taper, k):
    dense = []
    for (x0, y0), (x1, y1) in zip(c, c[1:]):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) * k / 2))
        dense += [(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps) for i in range(steps)]
    dense.append(c[-1])
    n = len(dense)
    for i, (x, y) in enumerate(dense):
        t = i / max(n - 1, 1)
        r = w / 2 * ((.25 + .75 * math.sin(math.pi * t)) if taper else 1) * k
        d.ellipse((x * k - r, y * k - r, x * k + r, y * k + r), fill=255)


class Art:
    def __init__(self, size=128, ink=INK):
        self.size, self.ink_col = size, ink
        self.k = size / 128 * 4
        self.im = Image.new("RGBA", (size * 4, size * 4), CLEAR)

    def mask(self, pts):
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).polygon([(x * self.k, y * self.k) for x, y in pts], fill=255)
        return m

    def shape(self, pts, fill):
        m = self.mask(pts)
        self.im.paste(fill, (0, 0), m)
        return Shape(self, pts, m)

    def blob(self, pts, base, lo=None, shift=9):
        """A smooth shape with a cel shadow on its lower right."""
        s = self.shape(curve(pts), base)
        return s.cel(lo or dark(base), shift) if shift else s

    def stroke(self, pts, w, col=None, taper=True, smooth=True):
        c = curve(pts, closed=False) if smooth else list(pts)
        m = Image.new("L", self.im.size, 0)
        _line(ImageDraw.Draw(m), c, w, taper, self.k)
        self.im.paste(col or self.ink_col, (0, 0), m)

    def outline(self, pts, w=6):
        Shape(self, pts, None).ink(w)

    def finish(self):
        """Box down with colour weighted by alpha, then a hard silhouette so edges stay clean when mipmapped."""
        px = self.im.convert("RGBa").resize((self.size, self.size), Image.BOX).convert("RGBA")
        r, g, b, a = px.split()
        return Image.merge("RGBA", (r, g, b, a.point(lambda v: 255 if v >= 128 else 0)))


class Shape:
    def __init__(self, art, pts, m):
        self.art, self.pts, self.m = art, pts, m

    def paint(self, pts, col, smooth=True):
        """Fill a region, clipped to this shape."""
        m = self.art.mask(curve(pts) if smooth else pts)
        self.art.im.paste(col, (0, 0), ImageChops.multiply(m, self.m))
        return self

    def _offset(self, dx, dy):
        out = Image.new("L", self.m.size, 0)
        out.paste(self.m, (int(dx * self.art.k), int(dy * self.art.k)))
        return out

    def cel(self, col, shift=9):
        """Shadow: whatever is left of the shape once a copy of it slides up and left."""
        self.art.im.paste(col, (0, 0), ImageChops.subtract(self.m, self._offset(-shift, -shift)))
        return self

    def rim(self, col, shift=3):
        """Lit edge: the same trick the other way round."""
        self.art.im.paste(col, (0, 0), ImageChops.subtract(self.m, self._offset(shift, shift)))
        return self

    def line(self, pts, w, col=None, taper=True, smooth=True):
        c = curve(pts, closed=False) if smooth else list(pts)
        m = Image.new("L", self.art.im.size, 0)
        _line(ImageDraw.Draw(m), c, w, taper, self.art.k)
        self.art.im.paste(col or self.art.ink_col, (0, 0), ImageChops.multiply(m, self.m))
        return self

    def hatch(self, x, y, angle, length, count, gap=6, w=2.4, col=None):
        """Parallel tapered strokes, the manga way of darkening a shadow."""
        dx, dy = math.cos(angle), math.sin(angle)
        for i in range(count):
            px, py = x - dy * gap * i, y + dx * gap * i
            ln = length * (1 - .12 * i)
            self.line([(px, py), (px + dx * ln * .5, py + dy * ln * .5), (px + dx * ln, py + dy * ln)], w, col)
        return self

    def gloss(self, x, y, ln=16, ang=-.8, w=7, col=WHITE, dot=True):
        """The hard white glint: one stroke and a dot trailing it."""
        dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
        self.line([(x, y), (x + dx * .5, y + dy * .5), (x + dx, y + dy)], w, col)
        if dot:
            self.paint(disc(x - dx * .32, y - dy * .32, w * .42), col, smooth=False)
        return self

    def ink(self, w=5.5, col=None):
        """Outline whose weight swells on the shadow side, like a loaded brush."""
        c, k = self.pts, self.art.k
        m = Image.new("L", self.art.im.size, 0)
        d = ImageDraw.Draw(m)
        area = sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))
        sign = 1 if area > 0 else -1
        for i, (x, y) in enumerate(c):
            x1, y1 = c[(i + 1) % len(c)]
            ln = math.hypot(x1 - x, y1 - y) or 1
            steps = max(1, int(ln * k / 3))
            nx, ny = sign * (y1 - y) / ln, -sign * (x1 - x) / ln
            r = w / 2 * (.62 + .62 * max(0, nx * LIGHT[0] + ny * LIGHT[1])) * k
            for s in range(steps):
                px, py = (x + (x1 - x) * s / steps) * k, (y + (y1 - y) * s / steps) * k
                d.ellipse((px - r, py - r, px + r, py + r), fill=255)
        self.art.im.paste(col or self.art.ink_col, (0, 0), m)
        return self


# ---------------------------------------------------------------- materials

MAT = {
    "wooden": (rgb("c98a3f"), rgb("8a5a24"), rgb("eeb868"), rgb("6b4218")),
    "stone": (rgb("a9a9a4"), rgb("6f6f6b"), rgb("dcdcd6"), rgb("5a5a58")),
    "copper": (rgb("e8814f"), rgb("b0532b"), rgb("ffc39a"), rgb("3fb39b")),
    "iron": (rgb("cfd8e0"), rgb("8d9bab"), WHITE, rgb("f2b632")),
    "golden": (rgb("ffcf3a"), rgb("d98a14"), rgb("fff6b8"), rgb("ff9a1f")),
    "diamond": (rgb("3fe3d3"), rgb("12a29b"), rgb("d6fff6"), rgb("f2b632")),
    "netherite": (rgb("5a5058"), rgb("332c33"), rgb("9a8d96"), rgb("e0a040")),
    "chainmail": (rgb("b8bcc4"), rgb("7a7f8a"), rgb("eef0f5"), rgb("5a5f6a")),
    "leather": (grey(205), grey(135), grey(240), grey(90)),
}
WOOD = (rgb("c98a3f"), rgb("8a5a24"), rgb("eeb868"))
LEATHER = rgb("7a4a22")


def marks(s, mat, pts):
    """Each material's own surface: grain, chips or patina, placed along the given points."""
    if mat == "wooden":
        for i in range(len(pts) - 1):
            s.line([pts[i], pts[i + 1]], 2, MAT[mat][1])
    elif mat == "stone":
        for x, y in pts:
            s.paint(disc(x, y, 2.6), MAT[mat][1], smooth=False)
    elif mat == "copper":
        for x, y in pts:
            s.paint(disc(x, y, 3.4), MAT[mat][3], smooth=False)
    elif mat == "netherite":
        for x, y in pts:
            s.paint(disc(x, y, 1.6), rgb("c8392b"), smooth=False)


def handle(a, top=(92, 36), w=5.5):
    h = a.shape(ribbon([(10, 120), ((10 + top[0]) / 2, (120 + top[1]) / 2), top], w), WOOD[0])
    h.cel(WOOD[1], 3.5)
    h.line([(24, 102), (34, 92), (44, 80)], 2.2).line([(52, 76), (60, 68), (68, 60)], 2.2).ink(5)
    return h


def collar(a, x, y):
    b = a.blob([(x - 12, y + 2), (x, y - 12), (x + 12, y - 2), (x + 1, y + 13)], LEATHER, shift=3)
    b.line([(x - 6, y - 6), (x + 7, y + 7)], 2.2).line([(x + 1, y - 10), (x + 11, y + 2)], 2.2).ink(4.5)


# ---------------------------------------------------------------- tools and weapons

def sword(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art()
    P = axis((8, 120), (122, 6))
    grip = a.shape([P(.06, -5), P(.27, -5), P(.27, 5), P(.06, 5)], LEATHER)
    for t in (.1, .15, .2, .25):
        grip.line([P(t, -6), P(t + .03, 6)], 2.2, taper=False, smooth=False)
    grip.ink(4)
    a.shape(curve([P(.015, -7), P(.05, -9), P(.085, -7), P(.085, 7), P(.05, 9), P(.015, 7)]), acc).cel(dark(acc), 3).ink(4.5)
    blade = a.shape(path([P(.27, -8), P(.55, -9.5), P(.82, -8), P(1, 0)], [P(1, 0), P(.82, 10), P(.55, 12), P(.27, 9)],
                         [P(.27, 9), P(.27, -8)]), base)
    blade.paint([P(.2, 1), P(1.02, 0), P(1, 20), P(.2, 20)], lo, smooth=False)
    blade.paint([P(.33, -6), P(.62, -7.2), P(.88, -3.6), P(.62, -3.4), P(.33, -3)], hi)
    marks(blade, mat, [P(.42, 5), P(.58, 8), P(.74, 5)] if mat != "wooden" else [P(.36, 6), P(.56, 7), P(.72, 5)])
    blade.line([P(.3, 1), P(.6, 1), P(.86, 1)], 2.2)
    blade.hatch(*P(.34, 11), 3 * math.pi / 4, -14, 4, gap=5, w=2.2)
    blade.ink(5)
    guard = a.shape(curve([P(.245, -21), P(.27, -24), P(.31, -19), P(.3, 0), P(.31, 19), P(.27, 24), P(.245, 21), P(.262, 0)]), acc)
    guard.paint([P(.2, 0), P(.33, 0), P(.33, 30), P(.2, 30)], dark(acc), smooth=False)
    guard.line([P(.27, -19), P(.285, -6)], 2.6, rgb("fff0a8")).ink(5)
    return a.finish()


def pickaxe(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art()
    handle(a)
    head = a.shape(path([(22, 20), (58, 6), (96, 8), (120, 32), (122, 70), (108, 106)],
                        [(108, 106), (98, 72), (84, 50), (60, 32), (22, 20)]), base)
    head.paint(path([(22, 20), (60, 32), (84, 50), (98, 72), (108, 106)],
                    [(108, 106), (106, 66), (92, 42), (62, 22), (22, 20)]), lo, smooth=False)
    head.paint(curve([(44, 15), (72, 11), (98, 17), (112, 38), (106, 40), (92, 25), (70, 18)]), hi, smooth=False)
    marks(head, mat, [(54, 20), (76, 24), (100, 44), (108, 62)])
    head.hatch(92, 56, math.pi / 4, 15, 3, gap=5.5, w=2.2)
    head.ink(5.5)
    collar(a, 88, 42)
    return a.finish()


def axe(mat):
    """A broad blade flaring away from the handle, with a spike behind: it must not read as a pickaxe at 32 px."""
    base, lo, hi, acc = MAT[mat]
    a = Art()
    spike = a.shape([(92, 46), (124, 58), (108, 26)], lo)
    spike.ink(4.5)
    handle(a, (104, 24))
    head = a.shape(path([(100, 28), (84, 2)], [(84, 2), (46, 4), (18, 26), (14, 58)], [(14, 58), (84, 52)], [(84, 52), (100, 28)]), base)
    head.paint([(84, 52), (100, 28), (92, 15), (66, 34), (14, 58)], lo, smooth=False)
    head.paint(curve([(36, 16), (60, 8), (80, 8), (62, 15), (34, 30), (24, 46), (24, 32)]), hi, smooth=False)
    marks(head, mat, [(50, 28), (66, 22), (42, 42)])
    head.hatch(56, 48, -.3, 16, 2, gap=5, w=2.2)
    head.ink(5.5)
    collar(a, 94, 36)
    return a.finish()


def shovel(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art()
    handle(a, (82, 46))
    P = axis((70, 58), (122, 6))
    head = a.shape(curve([P(.02, -9), P(.3, -19), P(.72, -18), P(1, 0), P(.72, 18), P(.3, 19), P(.02, 9)]), base)
    head.cel(lo, 7)
    head.paint(curve([P(.25, -14), P(.65, -14), P(.84, -5), P(.6, -8), P(.3, -9)]), hi, smooth=False)
    marks(head, mat, [P(.4, 4), P(.6, 8), P(.5, -2)])
    head.line([P(.14, 1), P(.44, 1), P(.7, 1)], 2.4)
    head.ink(5.5)
    collar(a, 74, 54)
    return a.finish()


def hoe(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art()
    handle(a, (96, 32))
    head = a.shape(path([(30, 34), (32, 14), (62, 6), (100, 12), (112, 30), (98, 44)], [(98, 44), (82, 36), (60, 30), (30, 34)]), base)
    head.cel(lo, 6)
    head.paint(curve([(40, 20), (62, 12), (92, 17), (88, 22), (62, 18), (44, 26)]), hi, smooth=False)
    marks(head, mat, [(46, 24), (66, 22), (88, 28)])
    head.ink(5.5)
    collar(a, 94, 36)
    return a.finish()


def spear_on(a, mat, tail, tip):
    base, lo, hi, acc = MAT[mat]
    P = axis(tail, tip)
    shaft = a.shape(ribbon([P(0), P(.35), P(.72)], 3.6), WOOD[0])
    shaft.cel(WOOD[1], 2.5).ink(4.5)
    tuft = a.blob([P(.56, -3), P(.64, -5), P(.58, -18), P(.44, -24), P(.46, -12)], rgb("d8352a"), shift=3)
    tuft.line([P(.6, -5), P(.5, -16)], 2).ink(3.5)
    head = a.shape(path([P(.66, -4), P(.76, -12), P(1, 0)], [P(1, 0), P(.76, 12), P(.66, 4)], [P(.66, 4), P(.66, -4)]), base)
    head.paint([P(.6, 0), P(1.02, 0), P(1.02, 20), P(.6, 20)], lo, smooth=False)
    head.paint(curve([P(.74, -8), P(.84, -6), P(.94, -1.5), P(.82, -2), P(.72, -3)]), hi, smooth=False)
    head.line([P(.7, 0), P(.84, 0), P(.97, 0)], 2)
    head.ink(4.5)
    collar_p = P(.65)
    a.blob(disc(*collar_p, 6, n=8), LEATHER, shift=2).ink(3.5)


def spear(mat):
    a = Art()
    spear_on(a, mat, (8, 120), (122, 6))
    return a.finish()


def spear_in_hand(mat):
    a = Art(256)
    spear_on(a, mat, (124, 124), (4, 4))
    return a.finish()


def mace():
    a = Art()
    handle(a, (78, 50), 5)
    head = a.blob([(62, 34), (84, 16), (110, 22), (118, 46), (106, 68), (82, 66)], rgb("8d9bab"), rgb("566273"))
    for p, q in (((70, 22), (52, 8)), ((102, 14), (112, 2)), ((122, 34), (124, 14)), ((116, 62), (126, 74)), ((88, 72), (92, 88)), ((60, 56), (42, 56))):
        spike = a.shape([(p[0] - 7, p[1] + 3), q, (p[0] + 7, p[1] - 3)], rgb("cfd8e0"))
        spike.cel(rgb("8d9bab"), 3).ink(3.5)
    head.paint(curve([(70, 34), (86, 22), (102, 24), (88, 32), (76, 42)]), WHITE, smooth=False)
    head.line([(70, 50), (90, 44), (108, 34)], 3).line([(82, 62), (94, 54), (112, 50)], 3)
    a.outline(head.pts, 5.5)
    return a.finish()


def trident():
    a = Art()
    teal, lo, hi = rgb("3fb39b"), rgb("1c7464"), rgb("bdf5e4")
    P = axis((8, 120), (118, 10))
    shaft = a.shape(ribbon([P(0), P(.3), P(.62)], 3.8), teal)
    shaft.cel(lo, 2.5).ink(4.5)
    for s, far in ((-20, .92), (20, .92), (0, 1.04)):
        prong = a.shape(path([P(.62, s - 4), P(far - .12, s - 4), P(far, s)], [P(far, s), P(far - .12, s + 4), P(.62, s + 4)], [P(.62, s + 4), P(.62, s - 4)]), teal)
        prong.cel(lo, 2.5).ink(4)
    fork = a.shape(ribbon([P(.62, -22), P(.6, 0), P(.62, 22)], 5), teal)
    fork.cel(lo, 3).line([P(.62, -14), P(.62, 14)], 2, hi).ink(4.5)
    a.blob(disc(*P(.56), 7, n=10), rgb("f2b632"), shift=3).ink(4)
    return a.finish()


def bow_limb(a, pull=0):
    """Limb arcs through the top right; the string runs down the other diagonal."""
    nock1, nock2 = (20, 12), (116, 108)
    mid = (68 - pull * .7, 60 + pull * .7)
    pts = [nock1, mid, nock2]
    a.stroke(pts, 4.4, smooth=False, taper=False)
    a.stroke(pts, 2.2, rgb("efe6d0"), taper=False, smooth=False)
    limb = a.shape(ribbon([(16, 10), (46, 6), (82, 18), (108, 44), (120, 82), (118, 114)], lambda t: 3 + 5 * math.sin(math.pi * t)), WOOD[0])
    limb.cel(WOOD[1], 3.5)
    limb.line([(40, 4), (62, 9), (82, 17)], 2.6, WOOD[2]).ink(5.5)
    wrap = a.blob([(76, 12), (92, 16), (108, 30), (118, 46), (104, 54), (90, 38), (72, 26)], rgb("c8392b"), shift=3)
    wrap.line([(84, 12), (78, 28)], 2.4).line([(96, 20), (88, 36)], 2.4).line([(108, 32), (98, 46)], 2.4).ink(4.5)
    return mid


def arrow_on(a, tail, tip, head=None, fletch=None, shaft=None, w=2.8):
    P = axis(tail, tip)
    head = head or MAT["iron"]
    s = a.shape(ribbon([P(.08), P(.5), P(.88)], w), shaft or WOOD[0])
    s.cel(WOOD[1], 1.6).ink(3.4)
    for sg in (-1, 1):
        f = a.shape([P(0, sg * 2), P(.02, sg * 11), P(.2, sg * 8), P(.22, sg * 1)], fletch or WHITE)
        f.cel(rgb("c9c9c9"), 2).ink(3.2)
    t = a.shape([P(1), P(.83, -9), P(.87, 0), P(.83, 9)], head[0])
    t.cel(head[1], 3).ink(3.6)


def vanilla_facing(im):
    """Turn a drawn bow or crossbow a quarter turn counter-clockwise. They are drawn facing the top
    right; vanilla's face the top left (bow arc in the upper left, crossbow stock from the bottom
    right), and the game's hand pose is set for that, so unturned they sit 90 degrees off in the hand."""
    return im.transpose(Image.Transpose.ROTATE_90)


def bow(state=None):
    a = Art()
    pull = {None: 0, 0: 10, 1: 16, 2: 24}[state]
    mid = bow_limb(a, pull)
    if state is not None:
        arrow_on(a, mid, (mid[0] + 72, mid[1] - 72))
    return vanilla_facing(a.finish())


def crossbow(state):
    a = Art()
    pull = {"standby": 0, "0": 8, "1": 16, "2": 24, "arrow": 24, "firework": 24}[state]
    stock = a.shape(ribbon([(10, 118), (54, 74), (90, 38)], lambda t: 9 - 3 * t), WOOD[0])
    stock.cel(WOOD[1], 4).line([(24, 100), (40, 84)], 2.4).ink(5)
    limb = a.shape(ribbon([(24, 26), (56, 14), (88, 28), (108, 58), (108, 100)], lambda t: 4 + 4 * math.sin(math.pi * t)), rgb("8a8f98"))
    limb.cel(rgb("565a62"), 3.5).line([(50, 13), (72, 16), (92, 28)], 2.4, WHITE).ink(5)
    mid = (74 - pull * .7, 58 + pull * .7)
    a.stroke([(26, 28), mid, (106, 98)], 4.2, smooth=False, taper=False)
    a.stroke([(26, 28), mid, (106, 98)], 2, rgb("efe6d0"), taper=False, smooth=False)
    if state == "arrow":
        arrow_on(a, mid, (mid[0] + 62, mid[1] - 62))
    if state == "firework":
        P = axis(mid, (mid[0] + 56, mid[1] - 56))
        r = a.shape(ribbon([P(.1), P(.5), P(.85)], 8), rgb("d8352a"))
        r.cel(rgb("97201a"), 3).line([P(.4, -9), P(.42, 9)], 2.6, WHITE).ink(4.5)
        a.shape([P(1.1), P(.82, -9), P(.82, 9)], WHITE).cel(rgb("c9c9c9"), 2).ink(4)
    grip = a.blob([(70, 40), (86, 32), (98, 44), (84, 58)], rgb("565a62"), shift=3)
    grip.ink(4.5)
    return vanilla_facing(a.finish())


def fishing_rod(cast=False):
    a = Art()
    if not cast:
        a.stroke([(112, 16), (118, 60), (112, 100)], 2.6, smooth=True, taper=False)
        hook = a.shape(curve([(106, 100), (118, 98), (122, 110), (110, 118), (102, 112)]), WHITE)
        hook.cel(rgb("c2c9d2"), 3).ink(3.5)
    rod = a.shape(ribbon([(10, 120), (54, 72), (92, 32), (114, 12)], lambda t: 5.5 - 3 * t), WOOD[0])
    rod.cel(WOOD[1], 3).ink(4.5)
    grip = a.shape(ribbon([(10, 120), (22, 108), (34, 94)], 6.5), LEATHER)
    grip.line([(18, 104), (26, 112)], 2.4).line([(26, 96), (34, 104)], 2.4).ink(4.5)
    reel = a.blob(disc(44, 90, 7, n=10), rgb("cfd8e0"), rgb("8d9bab"), shift=3)
    reel.ink(4)
    return a.finish()


def shears():
    a = Art()
    steel, lo = MAT["iron"][:2]
    for e, m in (((110, 16), 1), ((62, 12), -1)):
        blade = a.shape(ribbon([(58, 62), (72 + m * 12, 34), e], lambda t: 9 - 8 * t), steel)
        blade.cel(lo, 3.5).line([(58, 58), (72 + m * 9, 34)], 2.2, WHITE).ink(4.5)
    for c in ((30, 96), (86, 100)):
        loop = a.blob(disc(*c, 19, n=16), rgb("d8352a"), shift=4)
        loop.paint(disc(c[0], c[1], 9.5, n=16), CLEAR, smooth=False)
        a.outline(disc(c[0], c[1], 19, n=16), 5)
        a.outline(disc(c[0], c[1], 9.5, n=16), 3.5)
        a.stroke([(c[0] + (58 - c[0]) * .32, c[1] + (62 - c[1]) * .32), (58, 62)], 10, rgb("d8352a"), taper=False, smooth=False)
    a.blob(disc(58, 62, 7, n=10), rgb("fff0a8"), shift=2).ink(3.5)
    return a.finish()


def flint_and_steel():
    a = Art()
    ring = a.shape(curve([(24, 18), (54, 10), (58, 38), (44, 40), (40, 26), (30, 32), (30, 68), (48, 76), (44, 88), (20, 80)]), MAT["iron"][0])
    ring.cel(MAT["iron"][1], 4).line([(24, 28), (22, 48), (24, 68)], 2.6, WHITE).ink(5)
    stone = a.blob([(62, 54), (94, 44), (122, 64), (120, 106), (90, 122), (58, 104)], rgb("3f3b42"), rgb("211e24"))
    stone.paint([(72, 62), (92, 52), (106, 62), (88, 68), (76, 78)], rgb("77717c"), smooth=False)
    stone.line([(86, 92), (100, 80), (112, 82)], 2.6, rgb("000000")).ink(6)
    a.shape([(50, 42), (56, 30), (60, 42), (70, 36), (62, 50), (52, 52)], rgb("ffd23a")).ink(2.6)
    return a.finish()


def brush():
    """The handle goes bottom left, where the hand grips, and the bristles top right, as in vanilla."""
    a = Art()
    h = a.shape(ribbon([(12, 116), (38, 90), (60, 68)], lambda t: 5 + 3 * t), WOOD[0])
    h.cel(WOOD[1], 3).ink(5)
    band = a.shape(ribbon([(58, 70), (66, 62)], 11), MAT["iron"][0])
    band.cel(MAT["iron"][1], 3).ink(4.5)
    tuft = a.blob([(62, 58), (72, 44), (86, 26), (108, 10), (122, 8), (118, 32), (100, 54), (84, 68), (68, 72)], rgb("f1c98f"), rgb("c49260"))
    for p, q in (((70, 56), (106, 18)), ((76, 60), (112, 22)), ((82, 62), (108, 34))):
        tuft.line([p, q], 2.4)
    tuft.ink(5.5)
    return a.finish()


def arrow():
    a = Art()
    arrow_on(a, (14, 114), (118, 10), w=3.2)
    return a.finish()


def spectral_arrow():
    a = Art()
    arrow_on(a, (14, 114), (118, 10), MAT["golden"], rgb("ffe07a"), rgb("f2b632"), 3.2)
    a.stroke([(100, 42), (114, 46)], 3, rgb("fff6b8"))
    a.stroke([(82, 16), (86, 30)], 3, rgb("fff6b8"))
    return a.finish()


def tipped_base():
    a = Art()
    P = axis((14, 114), (118, 10))
    s = a.shape(ribbon([P(.1), P(.5), P(.86)], 3.2), WOOD[0])
    s.cel(WOOD[1], 1.6).ink(3.4)
    return a.finish()


def tipped_head():
    a = Art(ink=GREY_INK)
    P = axis((14, 114), (118, 10))
    for sg in (-1, 1):
        f = a.shape([P(0, sg * 2), P(.02, sg * 11), P(.2, sg * 8), P(.22, sg * 1)], grey(235))
        f.cel(grey(170), 2).ink(3.2)
    t = a.shape([P(1), P(.83, -9), P(.87, 0), P(.83, 9)], grey(235))
    t.cel(grey(170), 3).ink(3.6)
    return a.finish()


# ---------------------------------------------------------------- armour

def chain_rings(s, box):
    x0, y0, x1, y1 = box
    y, row = y0, 0
    while y < y1:
        x = x0 + (row % 2) * 5
        while x < x1:
            s.line([(x - 3.5, y + 1), (x, y - 2.5), (x + 3.5, y + 1)], 1.8, taper=False)
            x += 10
        y += 7
        row += 1


def helmet_pts():
    return sym([(64, 14), (92, 20), (112, 44), (116, 82), (100, 92), (92, 70), (64, 62)])


def helmet(mat, ink=INK):
    base, lo, hi, acc = MAT[mat]
    a = Art(ink=GREY_INK if mat == "leather" else ink)
    pts = curve(helmet_pts())
    h = a.shape(pts, base).cel(lo, 8)
    h.paint(curve([(30, 44), (42, 28), (62, 21), (66, 27), (46, 34), (36, 48)]), hi, smooth=False)
    if mat == "chainmail":
        chain_rings(h, (16, 24, 112, 92))
    if mat in ("wooden", "stone", "copper"):
        marks(h, mat, [(40, 54), (72, 40), (98, 56)])
    h.line([(64, 18), (64, 60)], 2.4, taper=False, smooth=False)
    h.hatch(96, 74, -1.1, 18, 3, gap=5, w=2.2)
    h.paint([(64, 58), (92, 66), (100, 96), (86, 102), (42, 102), (28, 96), (36, 66)], CLEAR)
    h.ink(5.5)
    return a.finish()


def chestplate(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art(ink=GREY_INK if mat == "leather" else INK)
    pts = path([(46, 12), (64, 30), (82, 12)], [(82, 12), (106, 14), (124, 34), (120, 62), (100, 58)], [(100, 58), (102, 114)],
               [(102, 114), (64, 120), (26, 114)], [(26, 114), (28, 58)], [(28, 58), (8, 62), (4, 34), (22, 14), (46, 12)])
    c = a.shape(pts, base).cel(lo, 9)
    c.paint(curve([(22, 34), (36, 22), (46, 22), (40, 34), (30, 48)]), hi, smooth=False)
    c.paint(curve([(36, 62), (54, 52), (58, 60), (42, 72), (36, 88)]), hi, smooth=False)
    if mat == "chainmail":
        chain_rings(c, (6, 16, 124, 120))
    if mat in ("wooden", "stone", "copper"):
        marks(c, mat, [(84, 62), (54, 90), (86, 92)])
    c.line([(64, 34), (64, 74), (64, 116)], 2.8)
    c.line([(30, 74), (64, 84), (98, 74)], 2.6)
    c.line([(28, 58), (28, 40)], 2.6).line([(100, 58), (100, 40)], 2.6)
    c.hatch(90, 104, -1.1, 18, 3, gap=5, w=2.2)
    c.ink(5.5)
    return a.finish()


def leggings(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art(ink=GREY_INK if mat == "leather" else INK)
    pts = path([(22, 10), (106, 10)], [(106, 10), (112, 60), (110, 122)], [(110, 122), (76, 122)], [(76, 122), (72, 80), (64, 54)],
               [(64, 54), (56, 80), (52, 122)], [(52, 122), (18, 122)], [(18, 122), (16, 60), (22, 10)])
    l = a.shape(pts, base).cel(lo, 8)
    l.paint(curve([(26, 40), (34, 30), (42, 34), (36, 56), (32, 86), (26, 72)]), hi, smooth=False)
    l.paint(curve([(78, 36), (86, 32), (90, 40), (86, 66), (80, 56)]), hi, smooth=False)
    if mat == "chainmail":
        chain_rings(l, (16, 30, 112, 122))
    if mat in ("wooden", "stone", "copper"):
        marks(l, mat, [(38, 92), (92, 90), (70, 34)])
    l.paint([(0, 0), (128, 0), (128, 26), (0, 26)], lo, smooth=False)
    l.line([(20, 26), (64, 26), (108, 26)], 2.8, taper=False, smooth=False)
    l.paint(disc(64, 18, 6, n=10), acc, smooth=False)
    l.line([(36, 88), (50, 92)], 2.4).line([(78, 92), (94, 88)], 2.4)
    l.ink(5.5)
    return a.finish()


def boots(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art(ink=GREY_INK if mat == "leather" else INK)
    for m in (0, 1):
        f = (lambda x: x) if m == 0 else (lambda x: 128 - x)
        pts = [(f(26), 30), (f(54), 30), (f(56), 78), (f(60), 104), (f(6), 108), (f(4), 86), (f(24), 72)]
        pts = path([pts[0], pts[1]], [pts[1], pts[2], pts[3]], [pts[3], pts[4]], [pts[4], pts[5], pts[6], pts[0]])
        b = a.shape(pts, base).cel(lo, 6)
        b.paint(curve([(f(32), 40), (f(38), 38), (f(38), 64), (f(32), 74)]), hi, smooth=False)
        if mat == "chainmail":
            chain_rings(b, (f(60) if m else f(2), 30, f(2) if m else f(60), 108))
        if mat in ("wooden", "stone", "copper"):
            marks(b, mat, [(f(44), 50), (f(22), 90)])
        b.paint([(0, 94), (128, 94), (128, 120), (0, 120)], dark(lo, .75), smooth=False)
        b.line([(f(24), 44), (f(54), 44)], 2.4, taper=False, smooth=False)
        b.ink(5.5)
    return a.finish()


def leather_overlay(piece):
    a = Art()
    brass, lace, sole = rgb("e8b13a"), rgb("4a2b12"), rgb("3a2412")
    if piece == "helmet":
        a.blob([(58, 16), (70, 16), (72, 30), (56, 30)], lace, shift=0).ink(3)
    elif piece == "chestplate":
        for y in (44, 56, 68):
            a.stroke([(54, y), (74, y + 6)], 3.4, lace, taper=False)
            a.stroke([(74, y), (54, y + 6)], 3.4, lace, taper=False)
        a.blob(disc(64, 92, 6, n=10), brass, shift=2).ink(3)
    elif piece == "leggings":
        a.blob([(50, 12), (78, 12), (78, 24), (50, 24)], brass, shift=2).ink(3)
        a.stroke([(30, 104), (46, 104)], 3.4, lace, taper=False)
        a.stroke([(82, 104), (98, 104)], 3.4, lace, taper=False)
    else:
        for c in (30, 98):
            a.stroke([(c - 16, 102), (c + 16, 102)], 9, sole, taper=False, smooth=False)
            a.blob(disc(c + 6, 44, 4.5, n=10), brass, shift=2).ink(2.6)
    return a.finish()


def turtle_helmet():
    a = Art()
    g, lo, hi = rgb("53b93d"), rgb("2c7a26"), rgb("a8ec7a")
    h = a.shape(curve(helmet_pts()), g).cel(lo, 8)
    for pts in ([(50, 24), (78, 24), (84, 42), (64, 52), (44, 42)], [(24, 44), (40, 34), (44, 54), (28, 66)], [(104, 44), (88, 34), (84, 54), (100, 66)]):
        h.paint(pts, rgb("3a9730"), smooth=False)
        h.line(pts + [pts[0]], 2.6, smooth=False, taper=False)
    h.gloss(32, 40, 10)
    h.paint([(64, 58), (92, 66), (100, 96), (86, 102), (42, 102), (28, 96), (36, 66)], CLEAR)
    h.ink(5.5)
    return a.finish()


def horse_armor(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art(ink=GREY_INK if mat == "leather" else INK)
    body = a.blob([(8, 70), (20, 58), (66, 58), (78, 70), (74, 104), (62, 112), (54, 88), (24, 88), (18, 112), (8, 104)], base, lo, 6)
    if mat in ("wooden", "stone", "copper"):
        marks(body, mat, [(30, 74), (54, 78)])
    body.line([(14, 76), (44, 80), (74, 76)], 2.6).gloss(24, 70, 12, 0, 4, hi, False).ink(5)
    head = a.blob([(70, 66), (82, 30), (98, 12), (114, 16), (124, 44), (116, 56), (104, 46), (98, 66), (92, 84), (76, 84)], base, lo, 6)
    head.paint(curve([(92, 20), (106, 20), (112, 34), (96, 34)]), hi, smooth=False)
    head.paint(disc(102, 32, 4), INK if mat != "leather" else GREY_INK, smooth=False)
    head.line([(84, 44), (88, 62), (84, 78)], 2.4).ink(5)
    plume = a.blob([(94, 12), (102, 0), (112, 2), (106, 16)], acc if mat != "leather" else grey(90), shift=2)
    plume.ink(3.5)
    return a.finish()


def leather_horse_overlay():
    a = Art()
    a.stroke([(36, 60), (36, 88)], 5, rgb("4a2b12"), taper=False, smooth=False)
    a.blob(disc(36, 72, 5, n=10), rgb("e8b13a"), shift=2).ink(3)
    a.stroke([(84, 44), (102, 46)], 4, rgb("4a2b12"), taper=False)
    return a.finish()


def nautilus_armor(mat):
    base, lo, hi, acc = MAT[mat]
    a = Art()
    shell = a.blob([(8, 64), (24, 26), (64, 8), (106, 22), (122, 62), (108, 104), (64, 122), (22, 104)], base, lo, 8)
    for p in ([(64, 66), (46, 40), (64, 18)], [(64, 66), (90, 40), (108, 42)], [(64, 66), (98, 72), (112, 90)], [(64, 66), (62, 96), (56, 116)], [(64, 66), (34, 84), (20, 84)]):
        shell.line(p, 3)
    shell.paint(disc(64, 66, 14, n=14), lo, smooth=False)
    shell.line(disc(64, 66, 14, n=14) + [(78, 66)], 2.6, smooth=False, taper=False)
    shell.gloss(30, 54, 16)
    if mat == "copper":
        marks(shell, mat, [(86, 56), (42, 92)])
    shell.ink(6)
    return a.finish()


def wolf_armor():
    a = Art()
    band = a.blob([(8, 42), (40, 30), (88, 30), (120, 42), (124, 62), (96, 58), (32, 58), (4, 62)], rgb("a4744a"), rgb("6d4a2c"), 5)
    for x in (30, 52, 76, 98):
        band.line([(x, 34), (x, 56)], 2.4, taper=False, smooth=False)
    band.ink(5)
    for x in (22, 106):
        a.blob([(x - 10, 56), (x + 10, 56), (x + 8, 86), (x, 96), (x - 8, 86)], rgb("8a5e3a"), rgb("5e3f24"), 4).ink(4.5)
    return a.finish()


def wolf_armor_overlay():
    a = Art(ink=GREY_INK)
    for x in (30, 64, 98):
        a.blob([(x - 10, 34), (x + 10, 34), (x + 10, 52), (x, 58), (x - 10, 52)], grey(235), grey(170), 3).ink(3.4)
    return a.finish()


def elytra(broken=False):
    a = Art()
    for m in (0, 1):
        f = (lambda x: x) if m == 0 else (lambda x: 128 - x)
        pts = [(f(60), 8), (f(30), 6), (f(8), 28), (f(6), 86), (f(18), 122), (f(40), 100), (f(58), 62)]
        w = a.blob(pts, rgb("8e8fa6"), rgb("5c5d73"), 6)
        for q in ([(f(52), 22), (f(30), 44), (f(16), 84)], [(f(54), 40), (f(38), 66), (f(26), 104)], [(f(56), 56), (f(46), 74), (f(38), 90)]):
            w.line(q, 2.6)
        w.line([(f(46), 14), (f(26), 18), (f(14), 34)], 2.6, rgb("c9cadb"))
        if broken:
            for p, q in (((f(16), 110), (f(46), 88)), ((f(4), 60), (f(28), 54))):
                w.line([p, q], 8, CLEAR, taper=True)
        w.ink(5.5)
    return a.finish()


# ---------------------------------------------------------------- food

def apple(gold=False):
    a = Art()
    base, lo = (rgb("ffcf3a"), rgb("d98a14")) if gold else (rgb("f0282c"), rgb("b5121e"))
    a.shape(ribbon([(62, 46), (66, 30), (76, 12)], lambda t: 5 - 1.5 * t), rgb("8a5a24")).ink(4)
    body = a.shape(curve([(64, 42), (86, 30), (112, 44), (120, 76), (104, 110), (82, 122), (64, 116), (46, 122),
                          (24, 110), (8, 76), (16, 44), (40, 30)]), base)
    body.paint([(130, 40), (108, 72), (88, 100), (52, 114), (20, 108), (40, 135), (130, 135)], lo)
    body.paint([(22, 62), (30, 46), (46, 42), (50, 50), (38, 56), (30, 70)], WHITE)
    body.paint(disc(30, 80, 4.5), WHITE, smooth=False)
    body.paint([(48, 44), (64, 50), (80, 44), (64, 58)], lo)
    body.hatch(84, 108, -math.pi / 4, 20, 4, gap=6)
    body.ink(6)
    leaf = a.shape(path([(74, 28), (86, 8), (118, 6)], [(118, 6), (110, 28), (74, 28)]), rgb("6cc92e"))
    leaf.paint(path([(74, 28), (96, 18), (118, 6)], [(118, 6), (110, 28), (74, 28)]), rgb("3b9420"), smooth=False)
    leaf.line([(78, 26), (96, 18), (112, 10)], 2).ink(4.5)
    if gold:
        sparkle(a, 96, 72, 10)
        sparkle(a, 44, 96, 7)
    return a.finish()


def sparkle(a, x, y, r, col=WHITE):
    a.shape([(x, y - r), (x + r * .22, y - r * .22), (x + r, y), (x + r * .22, y + r * .22), (x, y + r), (x - r * .22, y + r * .22), (x - r, y), (x - r * .22, y - r * .22)], col)


def bread():
    a = Art()
    loaf = a.shape(curve([(8, 104), (10, 78), (30, 50), (60, 24), (92, 8), (116, 10), (122, 30), (112, 58), (88, 88),
                          (58, 112), (28, 122)]), rgb("f0a93a"))
    loaf.paint(path([(0, 128), (42, 106), (84, 74), (108, 44), (128, 22)], [(128, 22), (128, 128), (0, 128)]), rgb("c0701c"), smooth=False)
    loaf.paint(curve([(20, 76), (44, 48), (72, 26), (90, 18), (84, 28), (58, 48), (30, 76)]), rgb("ffd98a"), smooth=False)
    for (x0, y0), (x1, y1) in (((40, 88), (28, 62)), ((64, 66), (52, 40)), ((88, 44), (76, 20))):
        loaf.line([(x0, y0), ((x0 + x1) / 2 - 2, (y0 + y1) / 2), (x1, y1)], 7, rgb("fff0c4"))
        loaf.line([(x0 + 2, y0), ((x0 + x1) / 2 + 2, (y0 + y1) / 2), (x1 + 2, y1)], 2.6)
    loaf.hatch(46, 108, -math.pi / 4, 18, 3, gap=6)
    loaf.ink(6)
    return a.finish()


def meat_on_bone(base, lo, hi, shine, score=True):
    """Grilled meat on the bone."""
    a = Art()
    P = axis((10, 118), (118, 10))
    bone_c, bone_l = rgb("fff3d6"), rgb("d8c39a")
    b = a.shape(ribbon([P(.05), P(.5), P(.95)], 7), bone_c)
    b.cel(bone_l, 3).ink(5)
    for t in (.06, .94):
        knob = a.shape(curve([P(t - .07, -3), P(t - .05, -14), P(t + .04, -13), P(t + .05, 0), P(t + .04, 13), P(t - .05, 14), P(t - .07, 3)]), bone_c)
        knob.cel(bone_l, 3).ink(5)
    meat = a.shape(curve([P(.2, -18), P(.32, -32), P(.5, -36), P(.68, -33), P(.8, -18), P(.82, 4), P(.72, 26), P(.54, 36), P(.34, 33),
                          P(.2, 20), P(.17, 2)]), base)
    meat.paint(curve([P(.1, 12), P(.32, 18), P(.56, 22), P(.74, 10), P(.9, 8), P(.9, 50), P(.1, 50)]), lo, smooth=False)
    meat.paint(curve([P(.28, -20), P(.42, -28), P(.6, -28), P(.7, -18), P(.56, -18), P(.4, -14)]), hi, smooth=False)
    meat.paint(curve([P(.36, -24), P(.48, -27), P(.56, -24), P(.46, -20)]), shine, smooth=False)
    if score:
        for t in (.34, .5, .66):
            meat.line([P(t, -12), P(t + .02, 2), P(t, 16)], 3.2)
    meat.hatch(*P(.52, 30), -2.4, 16, 3, gap=6)
    meat.ink(6)
    return a.finish()


def beef():
    return meat_on_bone(rgb("e8434a"), rgb("a81f2c"), rgb("ff8a8a"), WHITE, score=False)


def cooked_beef():
    return meat_on_bone(rgb("b9531f"), rgb("7c2f12"), rgb("e98a45"), rgb("ffe3b8"))


def chop(base, lo, fat, cooked):
    a = Art()
    c = a.blob([(12, 58), (42, 22), (90, 14), (118, 32), (116, 72), (88, 100), (48, 116), (18, 98)], fat, dark(fat, .8), 6)
    inner = a.blob([(26, 58), (48, 34), (86, 28), (104, 40), (102, 66), (80, 88), (50, 100), (30, 88)], base, lo, 7)
    inner.gloss(44, 56, 18, -.7, 6, rgb("ffe3b8") if cooked else WHITE)
    if cooked:
        for t in (0, 1, 2):
            inner.line([(40 + t * 20, 78 - t * 6), (56 + t * 20, 54 - t * 6)], 3)
    a.outline(inner.pts, 3)
    a.outline(c.pts, 6)
    return a.finish()


def leg(base, lo, hi, cooked):
    """Mutton: a whole leg with the bone at the top right."""
    a = Art()
    bone = a.shape(ribbon([(84, 42), (108, 18)], 6), rgb("fff3d6"))
    bone.cel(rgb("d8c39a"), 3).ink(4.5)
    k = a.blob([(102, 10), (116, 4), (124, 14), (120, 28), (108, 26)], rgb("fff3d6"), rgb("d8c39a"), 3)
    k.ink(4.5)
    m = a.blob([(92, 36), (98, 56), (78, 88), (48, 116), (18, 118), (8, 94), (26, 68), (58, 44)], base, lo, 9)
    m.paint(curve([(28, 84), (44, 66), (66, 50), (72, 54), (50, 74), (36, 92)]), hi, smooth=False)
    if cooked:
        for t in (0, 1, 2):
            m.line([(38 + t * 16, 100 - t * 14), (28 + t * 16, 84 - t * 14)], 2.8)
    else:
        m.line([(48, 92), (60, 88), (70, 76)], 3, WHITE)
    m.gloss(24, 90, 8, -.8, 4, WHITE)
    m.ink(6)
    return a.finish()


def bird(base, lo, hi, cooked):
    """A whole plucked or roasted chicken, legs up."""
    a = Art()
    for pts in ([(88, 38), (102, 22), (112, 6), (124, 12), (118, 28), (104, 52)], [(106, 62), (118, 56), (124, 74), (112, 88), (98, 82)]):
        l = a.blob(pts, base, lo, 4)
        l.ink(5)
    b = a.blob([(8, 72), (20, 36), (56, 18), (92, 32), (112, 62), (102, 98), (66, 118), (26, 110)], base, lo, 10)
    b.paint(curve([(24, 56), (40, 36), (60, 30), (56, 40), (40, 50), (30, 66)]), hi, smooth=False)
    if cooked:
        b.gloss(26, 80, 12, -.8, 5, rgb("ffe9c8"))
    else:
        for x, y in ((62, 66), (78, 80), (54, 88), (80, 54)):
            b.paint(disc(x, y, 1.8), lo, smooth=False)
    b.line([(70, 34), (84, 58), (82, 82)], 2.8)
    b.hatch(66, 104, -.6, 18, 3, gap=5)
    b.ink(6)
    return a.finish()


def rabbit_meat(base, lo, hi, cooked):
    a = Art()
    for pts in ([(14, 48), (4, 26), (16, 14), (32, 24), (38, 44)], [(44, 40), (46, 14), (64, 14), (66, 36)]):
        a.blob(pts, base, lo, 4).ink(5)
    b = a.blob([(10, 66), (34, 38), (70, 32), (106, 44), (122, 72), (112, 104), (82, 110), (70, 92), (46, 92), (36, 112), (14, 104)], base, lo, 8)
    b.paint(curve([(26, 62), (44, 46), (70, 42), (64, 52), (44, 58), (32, 72)]), hi, smooth=False)
    if cooked:
        b.gloss(92, 58, 10, -.6, 4, rgb("ffe9c8"))
    b.line([(76, 44), (82, 66), (72, 88)], 2.8).ink(6)
    return a.finish()


def fish(body, belly, fin, stripe=None, cooked=False):
    a = Art()
    tail = a.shape(path([(92, 34), (118, 4), (108, 28)], [(108, 28), (126, 34), (100, 48)], [(100, 48), (92, 34)]), fin)
    tail.cel(dark(fin), 3).line([(104, 28), (116, 10)], 2).line([(106, 34), (120, 34)], 2).ink(4.5)
    top = a.blob([(50, 38), (66, 18), (80, 30), (68, 48)], fin, shift=3)
    top.ink(4.5)
    low = a.blob([(50, 92), (66, 112), (78, 98), (68, 84)], fin, shift=3)
    low.ink(4.5)
    b = a.blob([(6, 108), (14, 78), (40, 50), (74, 32), (100, 36), (104, 52), (84, 80), (52, 104), (22, 120)], body, dark(body), 7)
    b.paint(path([(0, 128), (32, 106), (64, 86), (108, 44)], [(108, 44), (128, 128), (0, 128)]), belly, smooth=False)
    if stripe:
        for t in (0, 1, 2):
            b.line([(44 + t * 16, 56 - t * 10), (58 + t * 16, 88 - t * 12)], 6, stripe)
    b.cel(dark(body), 4)
    if cooked:
        for t in (0, 1, 2):
            b.line([(42 + t * 15, 62 - t * 10), (54 + t * 15, 84 - t * 12)], 3)
    else:
        for t in (0, 1, 2):
            b.line([(50 + t * 14, 60 - t * 8), (58 + t * 14, 72 - t * 8)], 2)
    b.gloss(30, 74, 16, -.75, 4, WHITE, False)
    b.line([(30, 74), (36, 94), (30, 110)], 2.6)
    if cooked:
        b.line([(14, 96), (22, 104)], 3).line([(22, 96), (14, 104)], 3)
    else:
        b.paint(disc(20, 94, 6.5), WHITE, smooth=False).paint(disc(20, 94, 3.4), INK, smooth=False)
    b.ink(6)
    return a.finish()


def pufferfish():
    a = Art()
    for ang in range(0, 360, 40):
        x, y = 64 + 56 * math.cos(math.radians(ang)), 66 + 52 * math.sin(math.radians(ang))
        bx, by = 64 + 40 * math.cos(math.radians(ang)), 66 + 40 * math.sin(math.radians(ang))
        nx, ny = -math.sin(math.radians(ang)) * 7, math.cos(math.radians(ang)) * 7
        a.shape([(bx + nx, by + ny), (x, y), (bx - nx, by - ny)], rgb("fff0a8")).ink(3.5)
    b = a.blob(disc(64, 66, 44, n=14), rgb("f6c63a"), rgb("d0901c"), 8)
    b.paint(curve([(26, 84), (64, 92), (102, 84), (92, 112), (36, 112)]), rgb("fff6d4"), smooth=False)
    for x, y in ((70, 34), (88, 50), (46, 38)):
        b.paint(disc(x, y, 4), rgb("b0651a"), smooth=False)
    for x in (44, 84):
        b.paint(disc(x, 62, 9.5), WHITE, smooth=False).paint(disc(x, 63, 5), INK, smooth=False)
    b.paint(disc(64, 82, 6.5, ry=4.5), rgb("c8392b"), smooth=False)
    b.gloss(30, 44, 8, -.8, 4)
    b.ink(6)
    return a.finish()


def tropical_fish():
    return fish(rgb("ff8a24"), rgb("ffc24a"), rgb("ffa43a"), WHITE)


def potato(base, lo, spots=None, baked=False):
    a = Art()
    p = a.blob([(6, 80), (20, 44), (58, 24), (96, 24), (122, 46), (112, 86), (76, 110), (28, 112)], base, lo, 9)
    p.paint(curve([(24, 62), (40, 42), (64, 34), (60, 44), (42, 54), (32, 72)]), tuple(min(255, int(v * 1.2)) for v in base[:3]) + (255,), smooth=False)
    if baked:
        p.paint(curve([(40, 70), (60, 52), (84, 46), (88, 56), (66, 78), (48, 86)]), rgb("fff0b0"), smooth=False)
        p.line([(40, 72), (60, 54), (86, 46)], 3).line([(48, 86), (68, 78), (88, 56)], 3)
        butter = a.shape([(56, 58), (72, 52), (78, 62), (62, 70)], rgb("ffe24a"))
        butter.cel(rgb("e8b13a"), 2).ink(2.6)
    else:
        for x, y in ((48, 60), (78, 48), (92, 72), (58, 90)):
            p.line([(x - 4, y), (x, y + 2), (x + 4, y)], 2.6)
    for x, y in spots or ():
        p.paint(disc(x, y, 7, n=9), rgb("6a9a2c"), smooth=False)
    p.ink(6)
    return a.finish()


def carrot(gold=False):
    a = Art()
    for pts, col in (([(86, 40), (88, 18), (108, 4), (112, 24), (100, 40)], rgb("ffd23a") if gold else rgb("6cc92e")),
                     ([(92, 44), (110, 28), (126, 34), (118, 50), (100, 52)], rgb("d98a14") if gold else rgb("3b9420")),
                     ([(82, 42), (70, 22), (78, 6), (92, 18), (92, 38)], rgb("d98a14") if gold else rgb("3b9420"))):
        leaf = a.shape(curve(pts), col)
        leaf.line([pts[0], pts[2]], 2.2, smooth=False).ink(4.5)
    root = a.shape(path([(6, 122), (28, 92), (58, 56), (84, 34), (102, 42), (96, 60), (72, 92), (40, 112), (6, 122)]), rgb("ffcf3a") if gold else rgb("ff8f1f"))
    root.paint(path([(0, 128), (44, 104), (76, 76), (104, 42)], [(104, 42), (128, 128), (0, 128)]), rgb("d98a14") if gold else rgb("d9600f"), smooth=False)
    root.paint(curve([(36, 90), (56, 66), (78, 44), (82, 48), (62, 72), (42, 94)]), rgb("fff6b8") if gold else rgb("ffc98a"), smooth=False)
    for p in ([(62, 56), (72, 64)], [(44, 78), (56, 86)], [(84, 56), (78, 50)], [(30, 96), (38, 102)]):
        root.line(p, 2.8, smooth=False)
    root.ink(5.5)
    if gold:
        sparkle(a, 60, 74, 8)
    return a.finish()


def beetroot():
    a = Art()
    for pts in ([(78, 44), (82, 22), (100, 6), (104, 24), (92, 44)], [(88, 50), (106, 36), (124, 40), (112, 56), (96, 60)]):
        a.blob(pts, rgb("c8392b"), shift=3).ink(4.5)
    r = a.blob([(84, 42), (98, 62), (86, 92), (54, 112), (22, 122), (28, 96), (42, 62), (62, 42)], rgb("a8243f"), rgb("6e1228"), 8)
    r.paint(curve([(46, 74), (60, 54), (76, 50), (70, 60), (56, 74), (50, 86)]), rgb("e0607e"), smooth=False)
    r.line([(52, 92), (64, 92), (74, 80)], 2.6).line([(40, 104), (50, 104)], 2.6).ink(6)
    return a.finish()


def bowl(contents=None, bits=()):
    a = Art()
    b = a.blob(sym([(64, 58), (118, 58), (108, 90), (88, 112), (64, 116)]), rgb("a86d30"), rgb("6d4218"), 8)
    b.line([(12, 66), (64, 72), (116, 66)], 2.8)
    b.paint(curve([(20, 72), (30, 72), (42, 92), (34, 94)]), rgb("e0a868"), smooth=False)
    b.ink(6)
    rim = a.shape(disc(64, 58, 56, n=24, ry=16), rgb("6d4218") if contents is None else contents)
    if contents is not None:
        rim.cel(dark(contents), 4)
        for (x, y, r, c) in bits:
            rim.paint(disc(x, y, r, n=10, ry=r * .7), c, smooth=False)
        rim.gloss(36, 54, 14, -.15, 4, WHITE, False)
    else:
        rim.paint(disc(66, 62, 44, n=24, ry=10), rgb("553013"), smooth=False)
    rim.ink(5.5)
    return a.finish()


def cake():
    a = Art()
    side = a.blob(sym([(64, 58), (118, 58), (120, 92), (100, 110), (64, 118)]), rgb("f5e0b6"), rgb("d3a86e"), 6)
    side.paint([(0, 82), (128, 82), (128, 90), (0, 90)], rgb("c8392b"), smooth=False)
    side.ink(6)
    top = a.shape(curve(sym([(64, 14), (98, 22), (120, 42), (118, 58), (98, 68), (64, 72)])), WHITE)
    top.cel(rgb("dfe5ee"), 3)
    for x, y in ((64, 30), (40, 40), (88, 38), (64, 52)):
        top.paint(disc(x, y, 6.5, n=10), rgb("d8352a"), smooth=False).gloss(x - 2, y - 1, 2, -.8, 2.4, WHITE, False)
    top.ink(5.5)
    for x, ln in ((26, 14), (50, 22), (80, 16), (104, 22)):
        drip = a.blob([(x - 7, 58), (x + 7, 60), (x + 6, 58 + ln), (x, 62 + ln), (x - 6, 58 + ln)], WHITE, rgb("dfe5ee"), 2)
        drip.ink(3)
    return a.finish()


def cookie():
    a = Art()
    c = a.blob(disc(64, 66, 52, n=16), rgb("d98f3f"), rgb("a8642a"), 8)
    for x, y, r in ((44, 44, 9), (80, 38, 7), (92, 70, 9), (56, 76, 8), (36, 82, 6), (72, 98, 7)):
        c.paint(disc(x, y, r, n=9), rgb("4a2b12"), smooth=False)
    c.gloss(24, 60, 10, -.9, 4, rgb("ffd9a0"), False).ink(6)
    return a.finish()


def dried_kelp():
    a = Art()
    w = a.blob([(8, 88), (32, 46), (84, 20), (122, 28), (118, 62), (88, 100), (40, 118), (14, 112)], rgb("3a4a2c"), rgb("1f2a18"), 8)
    for t in (0, 1, 2, 3):
        w.line([(30 + t * 22, 96 - t * 16), (20 + t * 22, 58 - t * 12)], 3, rgb("7a8a4a"))
    w.line([(16, 74), (64, 66), (112, 34)], 2.6, rgb("7a8a4a")).ink(6)
    return a.finish()


def berries(col, lo, hi, leaf):
    a = Art()
    a.stroke([(96, 12), (70, 34), (46, 56)], 4, rgb("6d4218"))
    a.stroke([(70, 34), (92, 58), (98, 76)], 3.4, rgb("6d4218"))
    lf = a.blob([(76, 26), (96, 6), (122, 8), (112, 30), (90, 36)], leaf, shift=3)
    lf.line([(82, 28), (98, 18), (114, 12)], 2).ink(4.5)
    for x, y, r in ((46, 62, 20), (24, 92, 17), (62, 98, 18), (98, 82, 16)):
        b = a.blob(disc(x, y, r, n=14), col, lo, 4)
        b.gloss(x - r * .45, y - r * .25, r * .5, -.8, 3.6, hi, False).ink(4.5)
    return a.finish()


def melon(gold=False):
    a = Art()
    wedge = path([(10, 28), (40, 22)], [(40, 22), (118, 44)], [(118, 44), (116, 84), (84, 112), (44, 116), (18, 88), (10, 28)])
    w = a.shape(wedge, rgb("3b9420"))
    w.paint(path([(16, 30), (40, 28)], [(40, 28), (110, 48)], [(110, 48), (108, 80), (80, 102), (46, 106), (26, 84), (16, 30)]), rgb("fff0c0"), smooth=False)
    w.paint(path([(22, 32), (42, 32)], [(42, 32), (102, 50)], [(102, 50), (100, 74), (76, 94), (48, 96), (32, 80), (22, 32)]), rgb("e8343c"), smooth=False)
    w.paint(path([(102, 50), (98, 76), (74, 94), (48, 96)], [(48, 96), (72, 72), (102, 50)]), rgb("b5121e"), smooth=False)
    for x, y in ((44, 48), (68, 52), (54, 72), (82, 68), (40, 76)):
        w.paint(disc(x, y, 3, n=8, ry=4.2), INK, smooth=False)
    w.line([(34, 44), (52, 42), (70, 44)], 3.4, rgb("ffb4b4"))
    w.line([(24, 96), (44, 110), (84, 106)], 2.6, rgb("6cc92e"))
    w.ink(5.5)
    if gold:
        for x, y, r in ((30, 26, 9), (96, 30, 8), (112, 92, 8), (58, 58, 7)):
            sparkle(a, x, y, r + 2, INK)
            sparkle(a, x, y, r, rgb("ffe24a"))
    return a.finish()


def pumpkin_pie():
    a = Art()
    p = a.blob([(6, 72), (24, 40), (64, 26), (104, 40), (122, 72), (104, 108), (64, 118), (24, 108)], rgb("d98a3f"), rgb("a0602a"), 7)
    p.paint(disc(64, 66, 44, n=20, ry=30), rgb("f08a24"), smooth=False)
    p.paint(curve([(32, 62), (48, 46), (66, 42), (56, 52), (42, 62)]), rgb("ffc27a"), smooth=False)
    for ang in range(0, 360, 30):
        x, y = 64 + 52 * math.cos(math.radians(ang)), 70 + 38 * math.sin(math.radians(ang))
        p.paint(disc(x, y, 2.4), rgb("7a4a22"), smooth=False)
    p.line(disc(64, 66, 44, n=20, ry=30) + [(108, 66)], 2.8, smooth=False, taper=False).ink(6)
    return a.finish()


def rotten_flesh():
    a = Art()
    f = a.blob([(6, 76), (30, 40), (68, 22), (106, 22), (122, 46), (104, 86), (68, 112), (24, 116)], rgb("9a7a4a"), rgb("5e4a2a"), 8)
    for pts, c in (([(36, 62), (60, 44), (74, 54), (50, 76)], rgb("7a8a3a")), ([(70, 80), (92, 62), (100, 74), (82, 92)], rgb("7a8a3a"))):
        f.paint(pts, c)
    for x, y in ((46, 92), (88, 42), (30, 80)):
        f.paint(disc(x, y, 5, n=9), rgb("3a2a18"), smooth=False)
    f.line([(60, 96), (72, 80)], 3, rgb("4a0f12")).line([(96, 44), (104, 60)], 3, rgb("4a0f12")).ink(6)
    return a.finish()


def spider_eye():
    a = Art()
    a.stroke([(74, 72), (92, 96), (108, 116)], 5, rgb("6e1228"))
    e = a.blob(disc(58, 52, 38, n=14), rgb("c8243a"), rgb("7a1024"), 7)
    e.paint(disc(58, 52, 17, n=14), rgb("15110f"), smooth=False)
    e.line([(24, 40), (38, 46)], 2.6, rgb("7a1024")).line([(88, 30), (78, 40)], 2.6, rgb("7a1024"))
    e.gloss(46, 42, 8, -.8, 5)
    e.ink(6)
    return a.finish()


def chorus(base, lo, hi, popped=False):
    a = Art()
    c = a.blob([(8, 68), (26, 28), (64, 12), (104, 26), (122, 66), (106, 106), (64, 122), (22, 106)], base, lo, 9)
    for p in ([(40, 38), (56, 56), (40, 74)], [(82, 30), (72, 56), (92, 68)], [(58, 82), (72, 76), (84, 94)], [(30, 88), (42, 98)]):
        c.line(p, 3.2)
    if popped:
        for x, y in ((60, 32), (92, 88), (28, 56)):
            c.paint(disc(x, y, 5, n=9), hi, smooth=False)
    else:
        c.gloss(30, 52, 14, -.9, 5, hi)
    c.ink(6)
    return a.finish()


# ---------------------------------------------------------------- bottles and buckets

BOTTLE = [(50, 30), (78, 30), (79, 48), (108, 68), (112, 96), (92, 120), (36, 120), (16, 96), (20, 68), (49, 48)]


def bottle(kind="potion", fill=None, cork=True):
    """fill=None: see-through below the waterline, for the tinted liquid. A colour: honey and the like, opaque."""
    a = Art()
    glass = a.shape(curve(BOTTLE), rgb("dcefff"))
    glass.paint([(0, 66), (40, 60), (88, 64), (128, 60), (128, 128), (0, 128)], fill or CLEAR)
    if fill:
        glass.paint([(128, 62), (106, 92), (80, 110), (30, 118), (30, 135), (128, 135)], dark(fill))
    glass.paint(curve([(30, 76), (36, 68), (42, 70), (36, 84), (30, 96), (26, 90)]), WHITE, smooth=False)
    glass.paint(disc(36, 104, 3.5), WHITE, smooth=False)
    glass.line([(58, 34), (58, 50)], 3, WHITE)
    glass.ink(6)
    a.shape(curve([(44, 24), (64, 21), (84, 24), (84, 33), (64, 36), (44, 33)]), rgb("dcefff")).ink(4.5)
    if kind == "splash":
        c = a.blob([(50, 12), (64, 4), (80, 10), (78, 22), (50, 22)], rgb("d8352a"), shift=3)
        c.ink(4.5)
        a.stroke([(82, 14), (98, 6), (108, 12)], 3.4, rgb("e8b13a"))
    elif kind == "lingering":
        c = a.blob([(46, 6), (82, 6), (84, 22), (44, 22)], rgb("8a5ac8"), shift=3)
        c.ink(4.5)
    elif cork:
        c = a.shape(curve([(50, 8), (78, 8), (80, 22), (48, 22)]), rgb("d99a52"))
        c.paint([(66, 4), (84, 4), (84, 24), (66, 24)], rgb("a86d30"), smooth=False).ink(4.5)
    return a.finish()


def glass_bottle():
    a = Art()
    glass = a.shape(curve(BOTTLE), rgb("dcefff"))
    glass.paint(curve([(36, 74), (60, 58), (100, 72), (102, 100), (82, 112), (42, 112), (26, 96)]), CLEAR)
    glass.paint(curve([(30, 76), (36, 68), (42, 70), (36, 84), (30, 96), (26, 90)]), WHITE, smooth=False)
    glass.line([(58, 34), (58, 50)], 3, WHITE)
    glass.ink(6)
    a.shape(curve([(44, 24), (64, 21), (84, 24), (84, 33), (64, 36), (44, 33)]), rgb("dcefff")).ink(4.5)
    return a.finish()


def potion_liquid():
    a = Art(ink=GREY_INK)
    body = a.shape(curve(BOTTLE), WHITE)
    body.paint([(0, 0), (128, 0), (128, 60), (88, 64), (40, 60), (0, 66)], CLEAR)
    body.paint([(128, 62), (106, 92), (80, 110), (30, 118), (30, 135), (128, 135)], grey(180))
    return a.finish()


def bucket(contents=None, lo=None, bits=()):
    a = Art()
    steel, slo, hi = MAT["iron"][:3]
    a.stroke([(12, 44), (64, 2), (116, 44)], 7, taper=False)
    a.stroke([(12, 44), (64, 2), (116, 44)], 3, slo, taper=False)
    b = a.shape(path([(14, 44), (114, 44)], [(114, 44), (106, 112)], [(106, 112), (64, 122), (22, 112)], [(22, 112), (14, 44)]), steel)
    b.cel(slo, 10)
    b.paint(curve([(26, 54), (36, 54), (40, 98), (32, 98)]), hi, smooth=False)
    b.line([(19, 72), (64, 82), (109, 72)], 2.4)
    b.hatch(82, 112, -.8, 18, 3, gap=5)
    b.ink(6)
    rim = a.shape(disc(64, 42, 52, n=24, ry=15), contents or rgb("5a6470"))
    if contents:
        rim.cel(lo or dark(contents), 4)
        for x, y, r, c in bits:
            rim.paint(disc(x, y, r, n=9, ry=r * .7), c, smooth=False)
        rim.gloss(36, 38, 14, -.15, 4, WHITE, False)
    else:
        rim.paint(disc(66, 46, 42, n=24, ry=9), rgb("333a42"), smooth=False)
    rim.ink(5.5)
    return a.finish()


# ---------------------------------------------------------------- materials

def diamond():
    a = Art()
    gem = a.shape([(34, 12), (94, 12), (122, 50), (64, 122), (6, 50)], rgb("3fe3d3"))
    plain = lambda pts, col: gem.paint(pts, col, smooth=False)
    plain([(34, 12), (52, 50), (6, 50)], rgb("9ff5e8"))
    plain([(34, 12), (94, 12), (76, 50), (52, 50)], rgb("e6fffa"))
    plain([(94, 12), (122, 50), (76, 50)], rgb("35c9c0"))
    plain([(6, 50), (52, 50), (64, 122)], rgb("2fd0c4"))
    plain([(52, 50), (76, 50), (64, 122)], rgb("7df0e2"))
    plain([(76, 50), (122, 50), (64, 122)], rgb("0f9b98"))
    for p in ([(6, 50), (122, 50)], [(34, 12), (52, 50)], [(94, 12), (76, 50)], [(52, 50), (64, 122)], [(76, 50), (64, 122)]):
        gem.line(p, 2.8, smooth=False)
    gem.hatch(92, 66, 2.2, 22, 3, gap=6, w=2.2)
    plain([(44, 20), (58, 20), (46, 42), (36, 42)], WHITE)
    gem.ink(6)
    return a.finish()


def emerald():
    a = Art()
    out = [(46, 6), (82, 6), (112, 36), (112, 88), (82, 122), (46, 122), (16, 88), (16, 36)]
    g = a.shape(out, rgb("2ed16a"))
    g.paint([(82, 6), (112, 36), (112, 88), (82, 122), (82, 92), (90, 82), (90, 44), (82, 34)], rgb("169146"), smooth=False)
    g.paint([(46, 6), (82, 6), (82, 34), (46, 34)], rgb("8cf5ac"), smooth=False)
    g.paint([(16, 36), (46, 34), (38, 44), (38, 82), (16, 88)], rgb("5be58a"), smooth=False)
    g.paint([(46, 92), (82, 92), (82, 122), (46, 122)], rgb("1fae57"), smooth=False)
    for p in ([(46, 34), (82, 34)], [(82, 34), (90, 44)], [(90, 44), (90, 82)], [(90, 82), (82, 92)], [(82, 92), (46, 92)], [(46, 92), (38, 82)], [(38, 82), (38, 44)], [(38, 44), (46, 34)]):
        g.line(p, 2.8, smooth=False, taper=False)
    for p in ([(46, 34), (46, 6)], [(82, 34), (82, 6)], [(90, 44), (112, 36)], [(90, 82), (112, 88)], [(82, 92), (82, 122)], [(46, 92), (46, 122)], [(38, 82), (16, 88)], [(38, 44), (16, 36)]):
        g.line(p, 2.2, smooth=False)
    g.paint([(46, 42), (62, 42), (48, 66), (44, 60)], WHITE, smooth=False)
    g.ink(6)
    return a.finish()


def lump(base, lo, hi, pts=None, ticks=True):
    a = Art()
    pts = pts or [(8, 76), (22, 36), (58, 14), (98, 22), (122, 56), (108, 100), (66, 120), (24, 112)]
    s = a.shape(pts, base)
    s.cel(lo, 10)
    s.paint([(26, 58), (44, 32), (66, 26), (54, 46), (36, 68)], hi, smooth=False)
    if ticks:
        s.line([(50, 56), (78, 46), (98, 62)], 3, smooth=False, taper=True)
        s.line([(78, 46), (74, 78), (54, 94)], 3, smooth=False)
    s.hatch(88, 102, -.75, 20, 3, gap=6)
    s.ink(6)
    return a.finish()


def nugget(mat):
    base, lo, hi, _ = MAT[mat]
    a = Art()
    s = a.blob([(26, 72), (36, 46), (66, 36), (96, 44), (106, 70), (90, 94), (52, 98)], base, lo, 7)
    s.gloss(44, 62, 12, -.8, 5, hi)
    s.ink(5.5)
    return a.finish()


def raw_ore(base, lo, hi, vein):
    a = Art()
    s = a.blob([(6, 64), (24, 30), (60, 14), (96, 22), (124, 52), (112, 100), (72, 114), (40, 104), (14, 100)], base, lo, 9)
    for p in ([(28, 50), (48, 36)], [(70, 34), (92, 42)], [(46, 76), (70, 66)], [(88, 74), (100, 66)]):
        s.line(p, 7, vein)
    s.gloss(24, 74, 10, -.8, 4, hi, False)
    s.line([(60, 24), (64, 54), (50, 88)], 2.8).ink(6)
    return a.finish()


def lapis():
    a = Art()
    s = a.blob([(6, 92), (28, 58), (56, 26), (96, 8), (122, 26), (108, 66), (72, 96), (30, 120)], rgb("2f5fd8"), rgb("173590"), 8)
    s.paint(curve([(32, 74), (54, 48), (84, 26), (82, 34), (56, 58), (40, 80)]), rgb("9ec0ff"), smooth=False)
    for x, y in ((62, 72), (90, 50), (40, 94)):
        s.paint(disc(x, y, 3.4, n=8), rgb("ffd94a"), smooth=False)
    s.line([(70, 28), (64, 58), (84, 76)], 2.8).ink(6)
    return a.finish()


def pile(cols, seed, base_y=110, height=70, width=52, ink=4):
    """A heap of small grains, biggest at the bottom."""
    a = Art()
    r = random.Random(seed)
    grains = []
    for i in range(46):
        t = r.random()
        y = base_y - t * height
        hw = width * (1 - t) ** .75
        grains.append((64 + r.uniform(-hw, hw), y, r.uniform(6.5, 10.5), r.choice(cols)))
    grains.sort(key=lambda g: g[1])
    for x, y, s, c in grains:
        g = a.blob(disc(x, y, s, n=9), c, dark(c), s * .35)
        g.gloss(x - s * .3, y - s * .3, s * .3, -.8, s * .3, WHITE, False)
        g.ink(ink)
    return a.finish()


def quartz():
    a = Art()
    for pts in ([(26, 118), (10, 56), (30, 14), (50, 46), (58, 118)], [(62, 122), (56, 42), (82, 6), (102, 46), (98, 122)], [(90, 122), (100, 72), (122, 56), (120, 122)]):
        s = a.shape(pts, rgb("f6efe6"))
        s.cel(rgb("c4b6a8"), 6)
        s.line([pts[2], pts[0]], 2.6, smooth=False).ink(5)
    return a.finish()


def amethyst_shard():
    a = Art()
    P = axis((12, 118), (118, 10))
    s = a.shape([P(0, -8), P(.74, -17), P(1, 0), P(.74, 17), P(.08, 14)], rgb("b47cf0"))
    s.paint([P(0, 1), P(1, 0), P(.74, 17), P(.08, 14)], rgb("7a4ac0"), smooth=False)
    s.paint([P(.2, -6), P(.68, -12), P(.82, -3), P(.3, -1)], rgb("eadcff"), smooth=False)
    s.line([P(.74, -17), P(.74, 17)], 2.8, smooth=False).line([P(.04, 0), P(.74, 0)], 2.4, smooth=False)
    s.ink(5.5)
    return a.finish()


def netherite_scrap():
    a = Art()
    for pts, shift in (([(36, 34), (72, 14), (112, 22), (118, 50), (84, 66), (42, 58)], 0), ([(14, 66), (52, 48), (94, 56), (102, 84), (66, 100), (20, 94)], 0), ([(26, 94), (60, 80), (100, 88), (104, 110), (68, 122), (28, 116)], 0)):
        s = a.blob(pts, rgb("5a4238"), rgb("33241e"), 5)
        s.gloss(pts[0][0] + 12, pts[0][1] + 8, 18, -.45, 3.2, rgb("9a7a68"), False)
        s.ink(5)
    return a.finish()


def stick():
    a = Art()
    s = a.shape(ribbon([(10, 120), (56, 74), (118, 10)], lambda t: 6 - 1.4 * t), WOOD[0])
    s.cel(WOOD[1], 3.5).line([(30, 100), (40, 90)], 2.2).line([(68, 62), (80, 50)], 2.2).ink(5)
    return a.finish()


def string():
    a = Art()
    pts = [(18, 112), (44, 96), (92, 110), (116, 82), (84, 62), (38, 74), (20, 46), (52, 22), (96, 34), (112, 16)]
    a.stroke(pts, 8, taper=False)
    a.stroke(pts, 4, rgb("f4f0e4"), taper=False)
    return a.finish()


def feather():
    a = Art()
    v = a.shape(path([(12, 118), (40, 62), (84, 22), (118, 10)], [(118, 10), (116, 44), (88, 76), (60, 88), (64, 72), (44, 92), (30, 92)], [(30, 92), (12, 118)]), WHITE)
    v.cel(rgb("c2c9d2"), 6)
    v.line([(14, 118), (56, 70), (112, 14)], 3)
    for p, q in (((64, 60), (82, 66)), ((80, 44), (100, 50)), ((50, 76), (64, 84)), ((70, 40), (62, 30)), ((86, 28), (80, 22))):
        v.line([p, q], 2.2)
    v.ink(5)
    return a.finish()


def leather():
    a = Art()
    s = a.blob([(50, 8), (78, 8), (84, 24), (112, 28), (102, 54), (94, 80), (108, 112), (82, 106), (64, 122), (46, 106), (20, 112), (34, 80), (26, 54), (16, 28), (44, 24)], rgb("c47a3a"), rgb("8a4f20"), 7)
    s.paint(curve([(40, 38), (56, 32), (54, 44), (42, 58)]), rgb("eeb074"), smooth=False)
    for x, y in ((64, 60), (74, 82), (52, 90)):
        s.paint(disc(x, y, 2.6), rgb("6d3e18"), smooth=False)
    s.line([(64, 20), (64, 40)], 2.4).ink(6)
    return a.finish()


def flint():
    a = Art()
    s = a.shape([(58, 8), (98, 28), (112, 72), (86, 114), (42, 120), (22, 84), (30, 40)], rgb("4a4852"))
    s.cel(rgb("282730"), 9)
    s.paint([(40, 42), (60, 20), (68, 38), (46, 62)], rgb("9694a2"), smooth=False)
    s.line([(68, 38), (84, 70), (60, 104)], 2.8, smooth=False).line([(46, 62), (84, 70)], 2.8, smooth=False)
    s.ink(6)
    return a.finish()


def bone():
    a = Art()
    P = axis((14, 114), (114, 14))
    c, lo = rgb("fff3d6"), rgb("d8c39a")
    b = a.shape(ribbon([P(.05), P(.5), P(.95)], 7.5), c)
    b.cel(lo, 3).ink(5)
    for t in (.06, .94):
        for s in (-8, 8):
            k = a.blob(disc(*P(t, s), 11, n=12), c, lo, 3)
            k.ink(4.5)
    b2 = a.shape(ribbon([P(.1), P(.5), P(.9)], 5), c)
    b2.cel(lo, 2.5).line([P(.3, -2), P(.6, -2)], 2.4, WHITE)
    return a.finish()


def paper():
    a = Art()
    s = a.shape(path([(14, 34), (64, 22), (118, 18)], [(118, 18), (114, 62), (116, 104)], [(116, 104), (66, 110), (14, 112)], [(14, 112), (18, 74), (14, 34)]), rgb("fffbef"))
    s.cel(rgb("dcd2b6"), 5)
    for y in (44, 58, 72, 86):
        s.line([(30, y), (64, y - 2), (100, y - 3)], 2.2, rgb("9a9078"))
    s.ink(5.5)
    return a.finish()


def book():
    a = Art()
    pages = a.shape([(30, 16), (116, 24), (120, 116), (34, 124)], rgb("fff6df"))
    for y in (56, 72, 88, 104):
        pages.line([(100, y), (120, y)], 1.8, smooth=False)
    pages.ink(4.5)
    cover = a.shape(curve([(14, 10), (60, 6), (106, 12), (108, 60), (112, 106), (62, 110), (20, 116), (16, 60)], n=8), rgb("a8552a"))
    cover.paint([(112, 8), (100, 60), (108, 110), (50, 114), (130, 130), (130, 0)], rgb("7a3517"))
    cover.paint([(0, 0), (30, 0), (30, 130), (0, 130)], rgb("6a2c12"), smooth=False)
    cover.line([(31, 8), (32, 60), (35, 116)], 3)
    cover.paint(curve([(44, 28), (70, 26), (92, 30), (92, 62), (68, 60), (46, 62)]), rgb("f4d27a"), smooth=False)
    cover.line([(52, 38), (70, 37), (84, 39)], 2.6).line([(52, 50), (66, 49), (78, 51)], 2.6)
    cover.paint(curve([(46, 16), (70, 13), (88, 16), (70, 19)]), rgb("d98a5a"), smooth=False)
    cover.hatch(62, 104, -.5, 18, 3, gap=5)
    cover.ink(6)
    return a.finish()


def wheat():
    a = Art()
    tie = (30, 96)
    for tip in ((42, 12), (84, 20), (116, 62)):
        base = (tie[0] + (tip[0] - tie[0]) * .45, tie[1] + (tip[1] - tie[1]) * .45)
        a.stroke([(12, 120), tie, base], 6.5, taper=False)
        a.stroke([(12, 120), tie, base], 3.2, rgb("d8b050"), taper=False)
        P = axis(base, tip)
        for t in (.92, .72, .52, .32, .12):
            for side in (-1, 1):
                x0, y0 = P(t, side * 2)
                x1, y1 = P(t + .24, side * 12)
                k = a.shape(ribbon([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1)], lambda u: 2.5 + 3.5 * math.sin(math.pi * u)), rgb("f2c94e"))
                k.cel(rgb("c08a1e"), 2).ink(3.2)
        k = a.shape(ribbon([P(.86), P(1.04), P(1.2)], lambda u: 1.5 + 4 * math.sin(math.pi * u)), rgb("ffe07a"))
        k.ink(3.2)
    a.blob([(18, 92), (38, 86), (44, 100), (26, 110)], rgb("b5652a"), shift=2).ink(3.5)
    return a.finish()


def seeds(cols=(rgb("7ec23a"),), seed=3):
    a = Art()
    r = random.Random(seed)
    pos = [(30, 34), (70, 22), (104, 44), (52, 62), (88, 80), (24, 88), (60, 106), (108, 104)]
    for x, y in pos:
        s = a.blob(disc(x, y, 7.5, n=9, ry=10.5), r.choice(cols), shift=2.5)
        s.ink(3.6)
    return a.finish()


def clay_ball():
    a = Art()
    s = a.blob(disc(64, 66, 50, n=14), rgb("a4b0c4"), rgb("707c92"), 10)
    s.gloss(34, 52, 16, -.9, 6, rgb("dfe6f2")).line([(70, 70), (84, 66), (92, 76)], 2.6).ink(6)
    return a.finish()


def bar(base, lo, hi):
    a = Art()
    A, B, C, D, E, F, G = (8, 64), (78, 28), (122, 44), (54, 84), (8, 88), (54, 112), (122, 70)
    a.shape([A, D, F, E], lo)
    a.shape([D, C, G, F], base)
    top = a.shape([A, B, C, D], hi)
    top.line([(26, 62), (52, 48), (78, 36)], 3.4, WHITE)
    for p in ([A, D], [D, C], [D, F]):
        a.stroke(p, 3.4, smooth=False)
    a.outline([A, B, C, G, F, E], 6)
    return a.finish()


def ingot(mat):
    base, lo, hi, _ = MAT[mat]
    return bar(base, lo, hi)


def slime_ball():
    a = Art()
    s = a.blob(disc(64, 66, 50, n=14), rgb("78d858"), rgb("3f9a34"), 10)
    s.paint(disc(70, 74, 24, n=12), rgb("a8ee84"), smooth=False)
    s.gloss(34, 50, 16, -.9, 6).ink(6)
    return a.finish()


def orb(rim, mid, core, pupil=None):
    a = Art()
    s = a.blob(disc(64, 66, 52, n=20), rim, dark(rim, .55), 7)
    s.paint(disc(64, 66, 36, n=18), mid, smooth=False)
    s.paint(disc(64, 66, 22, n=16), core, smooth=False)
    if pupil:
        s.paint(disc(64, 66, 7, n=10, ry=22), pupil, smooth=False)
    for i in range(10):
        ang = i * 2 * math.pi / 10
        s.line([(64 + 24 * math.cos(ang), 66 + 24 * math.sin(ang)), (64 + 36 * math.cos(ang + .3), 66 + 36 * math.sin(ang + .3))], 2.6, dark(rim, .55))
    s.gloss(34, 48, 14, -.8, 6)
    s.ink(6)
    return a.finish()


def blaze_rod():
    a = Art()
    s = a.shape(ribbon([(12, 118), (60, 70), (116, 12)], 7.5), rgb("ffd23a"))
    s.cel(rgb("e87a12"), 5).line([(30, 92), (52, 70), (90, 32)], 3, rgb("fff6b8")).ink(5.5)
    for x, y in ((30, 72), (86, 76), (58, 46)):
        sparkle(a, x, y, 7, rgb("ffd23a"))
    return a.finish()


def blaze_powder():
    a = Art()
    f = a.shape(path([(20, 112), (10, 70), (30, 44), (36, 62), (52, 14), (70, 44), (84, 26), (96, 58), (116, 50)], [(116, 50), (118, 92), (100, 118)], [(100, 118), (20, 112)]), rgb("ff9a1f"))
    f.cel(rgb("d9600f"), 7)
    f.paint(curve([(38, 112), (32, 84), (50, 68), (56, 80), (70, 60), (86, 88), (88, 112)]), rgb("ffe24a"))
    f.paint(curve([(52, 110), (54, 92), (68, 84), (74, 110)]), WHITE)
    f.ink(5.5)
    return a.finish()


def egg():
    a = Art()
    s = a.blob([(64, 12), (88, 30), (102, 66), (94, 102), (64, 118), (34, 102), (26, 66), (40, 30)], rgb("f4dcae"), rgb("c8a46c"), 8)
    s.gloss(42, 58, 18, -1.1, 6).ink(6)
    return a.finish()


def snowball():
    a = Art()
    s = a.blob(disc(64, 66, 50, n=12), WHITE, rgb("b4cfe6"), 9)
    for x, y in ((76, 50), (50, 84), (88, 86)):
        s.line([(x - 6, y), (x, y + 2), (x + 6, y)], 2.4, rgb("7ea4c4"))
    s.gloss(32, 54, 14, -.9, 5, rgb("dff0ff"))
    s.ink(6)
    return a.finish()


ICE, ICE_LO, ICE_HI = rgb("b4d4ff"), rgb("6a8ee0"), rgb("e8f4ff")


def ice_ball():
    """26.4: a packed ball of ice, faceted where the snowball is round."""
    a = Art()
    s = a.blob(disc(64, 66, 48, n=9), ICE, ICE_LO, 9)
    s.paint([(38, 46), (66, 28), (82, 54), (54, 66)], ICE_HI, smooth=False)
    s.line([(66, 28), (82, 54), (106, 66)], 2.6, ICE_LO, smooth=False)
    s.line([(82, 54), (64, 98)], 2.6, ICE_LO, smooth=False)
    s.gloss(36, 54, 12, -.9, 4.5, WHITE)
    s.ink(6)
    return a.finish()


def icicle():
    """26.4: one icicle hanging point down, dark on its right face like the amethyst shard."""
    a = Art()
    s = a.shape([(40, 8), (88, 8), (80, 40), (74, 76), (64, 122), (54, 80), (48, 42)], ICE)
    s.paint([(64, 8), (88, 8), (80, 40), (74, 76), (64, 122), (64, 60)], ICE_LO, smooth=False)
    s.line([(52, 16), (58, 66)], 3.2, ICE_HI)
    s.line([(40, 8), (88, 8)], 3.4, ICE_HI, taper=False, smooth=False)
    s.ink(5.5)
    return a.finish()


def ice_crystal():
    """26.4: a cluster of three ice spikes, the tall one in front."""
    a = Art()
    for base, tip, w in ((34, (24, 46), 18), (96, (106, 40), 18), (64, (64, 8), 22)):
        s = a.shape([(base - w, 120), tip, (base + w, 120)], ICE)
        s.paint([tip, (base + w, 120), (base, 120)], ICE_LO, smooth=False)
        s.line([(tip[0] - 2, tip[1] + 12), (base - w * .45, 112)], 2.8, ICE_HI)
        s.ink(5)
    return a.finish()


def pig_egg():
    a = Art()
    egg_ = a.shape(curve([(64, 6), (92, 24), (110, 60), (104, 98), (82, 120), (46, 120), (24, 98), (18, 60), (36, 24)]), rgb("ffa3b0"))
    egg_.paint([(128, 30), (104, 70), (84, 104), (40, 112), (16, 100), (30, 135), (128, 135)], rgb("e5707f"))
    egg_.paint(curve([(36, 30), (50, 18), (58, 22), (46, 34), (36, 52), (30, 46)]), WHITE, smooth=False)
    for x, y in ((42, 58), (86, 58)):
        egg_.paint(disc(x, y, 7.5), INK, smooth=False)
        egg_.paint(disc(x - 2.2, y - 2.6, 2.8), WHITE, smooth=False)
    snout = a.shape(curve([(46, 74), (64, 68), (82, 74), (84, 90), (64, 96), (44, 90)]), rgb("ffc4cc"))
    snout.paint(disc(56, 82, 3.6), rgb("a33f4f"), smooth=False).paint(disc(72, 82, 3.6), rgb("a33f4f"), smooth=False).ink(4)
    egg_.hatch(94, 90, 2.3, 16, 3, gap=5.5)
    egg_.ink(6)
    return a.finish()


# ---------------------------------------------------------------- the list

def build():
    items = {}
    for m in ("wooden", "stone", "copper", "iron", "golden", "diamond", "netherite"):
        items[f"{m}_sword"] = lambda m=m: sword(m)
        items[f"{m}_pickaxe"] = lambda m=m: pickaxe(m)
        items[f"{m}_axe"] = lambda m=m: axe(m)
        items[f"{m}_shovel"] = lambda m=m: shovel(m)
        items[f"{m}_hoe"] = lambda m=m: hoe(m)
        items[f"{m}_spear"] = lambda m=m: spear(m)
        items[f"{m}_spear_in_hand"] = lambda m=m: spear_in_hand(m)
    for m in ("leather", "chainmail", "copper", "iron", "golden", "diamond", "netherite"):
        items[f"{m}_helmet"] = lambda m=m: helmet(m)
        items[f"{m}_chestplate"] = lambda m=m: chestplate(m)
        items[f"{m}_leggings"] = lambda m=m: leggings(m)
        items[f"{m}_boots"] = lambda m=m: boots(m)
    for p in ("helmet", "chestplate", "leggings", "boots"):
        items[f"leather_{p}_overlay"] = lambda p=p: leather_overlay(p)
    for m in ("copper", "iron", "golden", "diamond", "netherite", "leather"):
        items[f"{m}_horse_armor"] = lambda m=m: horse_armor(m)
    for m in ("copper", "iron", "golden", "diamond", "netherite"):
        items[f"{m}_nautilus_armor"] = lambda m=m: nautilus_armor(m)
    items.update({
        "leather_horse_armor_overlay": leather_horse_overlay, "turtle_helmet": turtle_helmet, "wolf_armor": wolf_armor,
        "wolf_armor_overlay": wolf_armor_overlay, "elytra": elytra, "elytra_broken": lambda: elytra(True),
        "mace": mace, "trident": trident, "bow": bow, "bow_pulling_0": lambda: bow(0), "bow_pulling_1": lambda: bow(1),
        "bow_pulling_2": lambda: bow(2), "crossbow_standby": lambda: crossbow("standby"),
        "crossbow_pulling_0": lambda: crossbow("0"), "crossbow_pulling_1": lambda: crossbow("1"),
        "crossbow_pulling_2": lambda: crossbow("2"), "crossbow_arrow": lambda: crossbow("arrow"),
        "crossbow_firework": lambda: crossbow("firework"), "fishing_rod": fishing_rod,
        "fishing_rod_cast": lambda: fishing_rod(True), "shears": shears, "flint_and_steel": flint_and_steel, "brush": brush,
        "arrow": arrow, "spectral_arrow": spectral_arrow, "tipped_arrow_base": tipped_base, "tipped_arrow_head": tipped_head,
        # food
        "apple": apple, "golden_apple": lambda: apple(True), "bread": bread, "beef": beef, "cooked_beef": cooked_beef,
        "porkchop": lambda: chop(rgb("ff9aa2"), rgb("d8646e"), rgb("fff0e6"), False),
        "cooked_porkchop": lambda: chop(rgb("c97a3f"), rgb("8f4f22"), rgb("f6d9a8"), True),
        "mutton": lambda: leg(rgb("e8434a"), rgb("a81f2c"), rgb("ff8a8a"), False),
        "cooked_mutton": lambda: leg(rgb("b9531f"), rgb("7c2f12"), rgb("e98a45"), True),
        "chicken": lambda: bird(rgb("ffd3c4"), rgb("e8a092"), WHITE, False),
        "cooked_chicken": lambda: bird(rgb("d98a3f"), rgb("a0602a"), rgb("f6c47a"), True),
        "rabbit": lambda: rabbit_meat(rgb("ffc4b4"), rgb("e08a80"), WHITE, False),
        "cooked_rabbit": lambda: rabbit_meat(rgb("c97a3f"), rgb("8f4f22"), rgb("f0b070"), True),
        "cod": lambda: fish(rgb("c2a57a"), rgb("efe0c0"), rgb("8a7050")),
        "cooked_cod": lambda: fish(rgb("e8c088"), rgb("fff0cc"), rgb("b08a5a"), cooked=True),
        "salmon": lambda: fish(rgb("d8483a"), rgb("ffb08a"), rgb("6e8a84"), rgb("8a2f28")),
        "cooked_salmon": lambda: fish(rgb("e8804a"), rgb("ffd0a0"), rgb("8a7050"), cooked=True),
        "pufferfish": pufferfish, "tropical_fish": tropical_fish,
        "potato": lambda: potato(rgb("d9b060"), rgb("a8803c")),
        "baked_potato": lambda: potato(rgb("c98a3f"), rgb("8f5a26"), baked=True),
        "poisonous_potato": lambda: potato(rgb("b8b050"), rgb("848030"), spots=((40, 56), (86, 42), (92, 82), (54, 92))),
        "carrot": carrot, "golden_carrot": lambda: carrot(True), "beetroot": beetroot,
        "beetroot_soup": lambda: bowl(rgb("b5243a"), ((48, 56, 7, rgb("7a1024")), (82, 60, 6, rgb("7a1024")))),
        "mushroom_stew": lambda: bowl(rgb("c8a06a"), ((46, 56, 7, rgb("8a5a30")), (80, 60, 7, rgb("e8d0a8")))),
        "rabbit_stew": lambda: bowl(rgb("c47a3a"), ((44, 56, 7, rgb("ff8f1f")), (66, 62, 6, rgb("d9b060")), (88, 56, 7, rgb("8a4f20")))),
        "suspicious_stew": lambda: bowl(rgb("a8b86a"), ((46, 56, 6, rgb("d8352a")), (70, 62, 6, rgb("ffd23a")), (90, 54, 6, rgb("8a5ac8")))),
        "bowl": bowl, "cake": cake, "cookie": cookie, "dried_kelp": dried_kelp,
        "sweet_berries": lambda: berries(rgb("d8253a"), rgb("8e1226"), rgb("ff9aa8"), rgb("3b9420")),
        "glow_berries": lambda: berries(rgb("ff9f22"), rgb("cc6a10"), rgb("fff0a8"), rgb("6cc92e")),
        "melon_slice": melon, "glistering_melon_slice": lambda: melon(True), "pumpkin_pie": pumpkin_pie,
        "rotten_flesh": rotten_flesh, "spider_eye": spider_eye,
        "chorus_fruit": lambda: chorus(rgb("9a78b4"), rgb("664a80"), rgb("e0ccf0")),
        "popped_chorus_fruit": lambda: chorus(rgb("b89ccc"), rgb("7e6396"), rgb("f4ecf8"), True),
        # bottles and buckets
        "potion": lambda: bottle("potion"), "splash_potion": lambda: bottle("splash"), "lingering_potion": lambda: bottle("lingering"),
        "potion_overlay": potion_liquid, "glass_bottle": glass_bottle, "honey_bottle": lambda: bottle("potion", rgb("f6a81f")),
        "bucket": bucket, "water_bucket": lambda: bucket(rgb("3f8ae0"), rgb("2460b0")),
        "lava_bucket": lambda: bucket(rgb("ff8a1f"), rgb("d8401a"), ((46, 40, 7, rgb("ffe24a")), (80, 44, 8, rgb("ffe24a")))),
        "milk_bucket": lambda: bucket(WHITE, rgb("dfe5ee")),
        # materials
        "iron_ingot": lambda: ingot("iron"), "gold_ingot": lambda: ingot("golden"), "copper_ingot": lambda: ingot("copper"),
        "netherite_ingot": lambda: ingot("netherite"), "iron_nugget": lambda: nugget("iron"), "gold_nugget": lambda: nugget("golden"),
        "copper_nugget": lambda: nugget("copper"),
        "raw_iron": lambda: raw_ore(rgb("d8bfa0"), rgb("a08a70"), WHITE, rgb("f0e0c8")),
        "raw_gold": lambda: raw_ore(rgb("f2c23a"), rgb("c0861a"), rgb("fff6b8"), rgb("ffe07a")),
        "raw_copper": lambda: raw_ore(rgb("d8804a"), rgb("a0552c"), rgb("ffc39a"), rgb("3fb39b")),
        "diamond": diamond, "emerald": emerald, "lapis_lazuli": lapis,
        "coal": lambda: lump(rgb("3a3640"), rgb("1e1c22"), rgb("7a7684")),
        "charcoal": lambda: lump(rgb("3f3026"), rgb("231a14"), rgb("86705e")),
        "redstone": lambda: pile((rgb("e8242a"), rgb("c8141c"), rgb("ff4a3a")), 7),
        "gunpowder": lambda: pile((rgb("5e5e62"), rgb("46464a"), rgb("78787c")), 11),
        "sugar": lambda: pile((WHITE, rgb("eef2f8"), rgb("dbe4ee")), 13),
        "bone_meal": lambda: pile((WHITE, rgb("eeeaf4"), rgb("d8d0e4")), 17),
        "quartz": quartz, "amethyst_shard": amethyst_shard, "netherite_scrap": netherite_scrap, "stick": stick, "string": string,
        "feather": feather, "leather": leather, "flint": flint, "bone": bone, "paper": paper, "book": book, "wheat": wheat,
        "wheat_seeds": seeds, "clay_ball": clay_ball, "brick": lambda: bar(rgb("d9704a"), rgb("a0472c"), rgb("f09a70")),
        "nether_brick": lambda: bar(rgb("6e3036"), rgb("401a20"), rgb("94505a")), "slime_ball": slime_ball,
        "ender_pearl": lambda: orb(rgb("1f8f88"), rgb("23c2b0"), rgb("0f4a4a")),
        "ender_eye": lambda: orb(rgb("3f8f4a"), rgb("8ad05a"), rgb("d8f07a"), rgb("15110f")),
        "blaze_rod": blaze_rod, "blaze_powder": blaze_powder, "egg": egg, "snowball": snowball, "pig_spawn_egg": pig_egg,
        "ice_ball": ice_ball, "icicle": icicle, "ice_crystal": ice_crystal,
    })
    from gen_items_more import extra
    items.update(extra())
    return items


GREY = {"leather_helmet", "leather_chestplate", "leather_leggings", "leather_boots", "leather_horse_armor", "potion_overlay",
        "tipped_arrow_head", "wolf_armor_overlay", "firework_star", "firework_star_overlay"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    out = HERE / "hand_mobs/item" if args.install else Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    items = build()
    wanted = args.only.split(",") if args.only else list(items)
    for name in wanted:
        im = items[name]()
        if name in GREY:
            px = im.convert("RGBA").tobytes()
            bad = sum(1 for i in range(0, len(px), 4) if px[i + 3] and max(px[i:i + 3]) - min(px[i:i + 3]) > 3)
            assert not bad, f"{name} must stay grey, the game tints it: {bad} coloured pixels"
        im.save(out / f"{name}.png")
    print(len(wanted), "items")


if __name__ == "__main__":
    main()
