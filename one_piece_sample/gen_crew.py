"""
gen_crew.py -- villagers as One Piece characters, pillagers and vindicators as Marines. Fan art, for personal use.

A villager is drawn in three passes over the same boxes: villager.png, then type/<biome>.png, then
profession/<job>.png, then the small level badge. The job pass may cover everything, so each job is a whole character.
Three facts from the game's code make it work (VillagerProfessionLayer, VillagerModel, IllagerModel):
  * a job whose .mcmeta says hat "full" makes the biome pass skip the head, so no biome hat lands on a character
  * the nose is in villager.png, where a job cannot remove it. It moves to the biome files here: villagers with
    no job still get it, and characters do not, because their biome pass has no head
  * an illager's hat box is never drawn (bar the illusioner's), so the Marine cap is painted on the head box

Writes hand_mobs/entity/villager/... and hand_mobs/entity/illager/...; the pack builds copy from there.
Usage: python3 gen_crew.py
"""
import io
import json
import math
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gen_op as op
from gen_mobs import INK, OUT, WHITE, Sheet, hexc, rects

S = 8
BIOMES = "desert jungle plains savanna snow swamp taiga".split()
NOSE_BOX = (24, 0, 8, 6)  # the nose's six faces on the sheet
CJK = "/usr/share/fonts/noto-cjk/NotoSerifCJK-Black.ttc"
SANS = "/usr/share/fonts/noto/NotoSans-Black.ttf"

SKIN, SKIN_LO = hexc("#f6c79a"), hexc("#dd9f70")
TAN, TAN_LO = hexc("#c98a58"), hexc("#a3683c")
BLACK, BLACK_HI = hexc("#23212b"), hexc("#454356")
GOLD = hexc("#f4c430")


class Wrap:
    """The four side faces of a box as one strip: west, north (the front), east, south (the back).
    They are neighbours on the sheet, so a stroke can run round a corner."""

    def __init__(self, who, uv, d, fill=None):
        self.w, self.h, self.d = d
        u, v = uv
        self.rect = (u, v + self.d, 2 * (self.w + self.d), self.h)
        self.who, self.r = who, rects(uv, d)
        self.f = who.sheet.face(self.rect, fill)
        self.front, self.east, self.back = self.d, self.d + self.w, self.w + 2 * self.d
        self.cx, self.bx = self.front + self.w / 2, self.back + self.w / 2
        self.W = self.rect[2]

    def done(self, top=None, bottom=None):
        self.who.sheet.put(self.rect, self.f)
        for name, fill in (("top", top), ("bottom", bottom)):
            if fill is None:
                continue
            g = self.who.sheet.face(self.r[name], None if callable(fill) else fill)
            if callable(fill):
                fill(g)
            self.who.sheet.put(self.r[name], g)


class Person:
    def __init__(self):
        self.sheet = Sheet(64, 64, S)

    def head(self, fill):
        return Wrap(self, (0, 0), (8, 10, 8), fill)

    def hat(self):
        return Wrap(self, (32, 0), (8, 10, 8))

    def coat(self, fill):
        """The long outer box, 20 tall: the whole body down to the shins."""
        return Wrap(self, (0, 38), (8, 20, 6), fill)

    def sleeve(self, fill):
        return Wrap(self, (44, 22), (4, 8, 4), fill)

    def forearm(self, fill):
        return Wrap(self, (40, 38), (8, 4, 4), fill)

    def leg(self, fill):
        return Wrap(self, (0, 22), (4, 12, 4), fill)

    def inner_body(self, col):
        """Inside the coat box; seen only through gaps, so one flat colour."""
        self.sheet.box((16, 20), (8, 12, 6), lambda n, f: f.rect(0, 0, f.w, f.h, col))

    def brim(self, fn, under=None):
        r = rects((30, 47), (16, 16, 1))
        for name in ("north", "south"):
            f = self.sheet.face(r[name])
            (under if name == UNDER and under else fn)(f)
            self.sheet.put(r[name], f)

    def nose(self, fn):
        self.sheet.box((24, 0), (2, 4, 2), fn)


UNDER = "south"  # the brim face that looks down
BACK = -1  # the back of the head is up on the brim's top face


# ---------------------------------------------------------------- shared strokes
def zig(x0, x1, y, n, deep, lean=0.0):
    """Points of a spiky hair edge from x0 to x1."""
    out, st = [], (x1 - x0) / n
    for i in range(n):
        out += [(x0 + i * st, y), (x0 + (i + .5 + lean) * st, y + deep * (1 + .25 * (i % 2)))]
    return out + [(x1, y)]


def scallop(x0, x1, y, n, deep):
    out, st = [], (x1 - x0) / n
    for i in range(n):
        out += [(x0 + (i + t) * st, y + deep * math.sin(math.pi * t)) for t in (0, .2, .4, .6, .8)]
    return out + [(x1, y)]


def mass(f, edge, col, ink=.22, top=0):
    """Everything between the top of the face and an edge, inked along the edge."""
    f.poly([(edge[0][0], top)] + edge + [(edge[-1][0], top)], col)
    f.line(edge, ink, INK, taper=False)


def locks(f, pts, col, ln=1.6, w=.22):
    for x, y, dx in pts:
        f.line([(x, y), (x + dx * .4, y + ln * .5), (x + dx, y + ln)], w, col)


def ear(w, skin, lo):
    for x in (w.front - 3.4, w.east + 3.4):
        f = w.f
        f.ell(x, 6.4, .85, 1.15, INK)
        f.ell(x, 6.4, .66, .95, skin)
        f.line([(x - .2, 6.0), (x + .2, 6.4), (x, 6.9)], .16, lo)


def skin_shade(w, lo, y=9.3):
    """Shadow under the jaw."""
    w.f.rect(0, y, w.W, w.h, lo)


def round_eye(f, x, y, r=.95, pupil=.34):
    f.ell(x, y, r, r * 1.12, INK)
    f.ell(x, y, r * .82, r * .94, WHITE)
    f.ell(x, y, pupil, pupil * 1.2, INK)


def sharp_eye(f, x, y, side, iris=INK, w=1.0):
    """A flat upper lid with the iris hanging from it. side: -1 for the eye on the viewer's left."""
    a, b = x - w, x + w
    lid = [(a, y - .55 + (.28 if side > 0 else 0)), (b, y - .55 + (.28 if side < 0 else 0))]
    f.poly([lid[0], lid[1], (b - .25, y + .48), (a + .25, y + .48)], WHITE)
    f.ell(x - side * .12, y - .02, .42, .5, iris)
    f.ell(x - side * .12, y - .02, .2, .26, INK)
    f.line(lid, .34, INK, taper=False)
    f.line([(a + .25, y + .5), (b - .25, y + .5)], .12, INK)


def lash_eye(f, x, y, side, iris):
    f.ell(x, y, .98, 1.1, INK)
    f.ell(x, y + .1, .78, .92, WHITE)
    f.ell(x - side * .1, y + .08, .56, .82, iris)
    f.ell(x - side * .1, y + .12, .28, .44, INK)
    f.ell(x - side * .1 - .2, y - .3, .18, .22, WHITE)
    f.line([(x - .95, y - .75), (x, y - 1.12), (x + .95, y - .75)], .34, INK, taper=False)
    f.line([(x + side * .8, y - .8), (x + side * 1.4, y - 1.15)], .22, INK)


def brow(f, x, y, side, tilt=.3, ln=1.0, col=INK, w=.34):
    """tilt > 0 lowers the inner end: a frown."""
    f.line([(x + side * ln, y - tilt), (x, y - tilt * .3), (x - side * ln, y + tilt)], w, col)


def grin(f, x, y, w=2.3, h=1.1):
    pts = [(x - w, y - .25), (x - w * .5, y + .05), (x, y + .12), (x + w * .5, y + .05), (x + w, y - .25),
           (x + w * .72, y + h * .6), (x, y + h), (x - w * .72, y + h * .6)]
    f.poly(pts, WHITE)
    f.line(pts + [pts[0]], .18, INK, taper=False)
    for i in (-2, -1, 0, 1, 2):
        f.line([(x + i * w * .3, y), (x + i * w * .28, y + h * (.95 - .1 * abs(i)))], .1, INK, taper=False)


def smile(f, x, y, w=1.1, bend=.35):
    f.line([(x - w, y), (x, y + bend), (x + w, y)], .24, INK)


def trousers(w, y0, col, lo, split=True):
    f = w.f
    f.rect(0, y0, w.W, w.h, col)
    for x0, x1 in ((0, w.d * .4), (w.east + w.d * .6, w.east + w.d)):
        f.rect(x0, y0, x1, w.h, lo)
    if split:
        for cx in (w.cx, w.bx):
            f.poly([(cx - .2, y0 + 1), (cx + .2, y0 + 1), (cx + .42, w.h), (cx - .42, w.h)], INK)


def band(w, y0, y1, col, lo=None):
    w.f.rect(0, y0, w.W, y1, col)
    if lo:
        w.f.rect(0, y1 - (y1 - y0) * .3, w.W, y1, lo)
    for y in (y0, y1):
        w.f.line([(0, y), (w.W, y)], .18, INK, taper=False)


def open_coat(w, col, lo, inner, half0, half1, y1=20.0):
    """Coat panels over the chest: the gap is half0 wide at the collar and half1 at the hem."""
    f, cx = w.f, w.cx
    f.rect(0, 0, w.front, y1, col)
    f.rect(w.east, 0, w.W, y1, col)
    for s, x in ((-1, w.front), (1, w.east)):
        pts = [(cx + s * half0, 0), (cx + s * (half0 + half1) / 2 + s * .12, y1 / 2), (cx + s * half1, y1)]
        f.poly([(x, 0)] + pts + [(x, y1)], col)
        f.line([(p[0] + s * .42, p[1]) for p in pts], .3, lo, taper=False)
        f.line(pts, .22, INK, taper=False)
    for x in (w.front, w.east, w.back):
        f.line([(x, 1), (x, y1 - .5)], .1, lo, taper=False)


def crossed(w, skin_lo):
    """The line where one forearm lies over the other, and the fingers tucked at the elbow."""
    f, cx = w.f, w.cx
    f.line([(w.front + .2, 3.1), (cx, 2.1), (w.east - .2, 1.2)], .26, INK)
    for i in range(3):
        f.line([(w.front + .7 + i * .55, .75), (w.front + .9 + i * .55, 1.75)], .13, INK)
    f.rect(0, 3.55, w.W, 4, skin_lo)


def arms(p, sleeve, sleeve_lo, skin, skin_lo, cuff=8.0, forearm=None, extra=None):
    """sleeve runs to row `cuff` of 8, bare skin after it. forearm: a colour when the sleeve is long."""
    w = p.sleeve(skin)
    if cuff > 0:
        w.f.rect(0, 0, w.W, cuff, sleeve)
        w.f.rect(0, 0, 1.1, cuff, sleeve_lo)
        if cuff < 8:
            w.f.line([(0, cuff), (w.W, cuff)], .2, INK, taper=False)
        w.f.hatch(w.cx - .9, min(cuff, 8) - .7, ln=.9, n=2, gap=.6, w=.12, col=sleeve_lo)
    if extra:
        extra(w)
    w.done(top=sleeve if cuff > 0 else skin, bottom=skin if cuff < 8 else sleeve)
    col = forearm or skin
    w = p.forearm(col)
    crossed(w, sleeve_lo if forearm else skin_lo)
    if forearm:  # hands show at the cuffs
        for x in (w.front + 1.1, w.east - 1.1):
            w.f.ell(x, 2.1, .95, .8, INK)
            w.f.ell(x, 2.1, .77, .62, skin)
    return w, col


def shoes(p, leg, shoe, top=9.6, sandal=False, bare=SKIN):
    w = p.leg(leg)
    f = w.f
    if sandal:
        f.rect(0, 11.1, w.W, 12, shoe)
        f.line([(0, 11.1), (w.W, 11.1)], .16, INK, taper=False)
        f.line([(w.front + .3, 9.6), (w.cx, 10.9), (w.east - .3, 9.6)], .34, shoe, taper=False)
    else:
        f.rect(0, top, w.W, 12, shoe)
        f.line([(0, top), (w.W, top)], .2, INK, taper=False)
        f.line([(0, 11.5), (w.W, 11.5)], .16, INK, taper=False)
    w.done(top=leg, bottom=shoe)


def label(f, text, font, x, y, h, col, stretch=1.0, index=0, vertical=False):
    """Text centred on x, y, with capitals h voxels tall."""
    ft = ImageFont.truetype(font, 220, index=index)
    cells = []
    for part in (text if vertical else [text]):
        b = ft.getbbox(part)
        im = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
        ImageDraw.Draw(im).text((-b[0], -b[1]), part, font=ft, fill=255)
        cells.append(im)
    for i, im in enumerate(cells):
        hh = h * f.k
        im = im.resize((max(1, round(im.width * hh / im.height * stretch)), round(hh)), Image.LANCZOS)
        yy = y + (i - (len(cells) - 1) / 2) * h * 1.12
        f.im.paste(Image.new("RGBA", im.size, col), (round(x * f.k - im.width / 2), round(yy * f.k - im.height / 2)), im)


def disc(f, rx, ry, col, lo=None, ring=None):
    f.ell(8, 8, rx, ry, INK)
    f.ell(8, 8, rx - .22, ry - .22, col)
    if ring:
        f.ell(8, 8, rx * .78, ry * .78, ring)
        f.ell(8, 8, rx * .72, ry * .72, col)
    if lo:
        for i in range(24):
            a = i * math.tau / 24
            f.line([(8 + math.cos(a) * rx * .6, 8 + math.sin(a) * ry * .6), (8 + math.cos(a) * rx * .93, 8 + math.sin(a) * ry * .93)], .13, lo)


# ---------------------------------------------------------------- the crew
def luffy(p):
    red, red_lo = hexc("#d8262c"), hexc("#a3161f")
    straw, straw_lo = hexc("#f3cf63"), hexc("#c79a35")
    blue, blue_lo = hexc("#3f74c9"), hexc("#2b549b")
    edge = zig(0, 8, 6.6, 4, 1.3) + zig(8, 16, 4.6, 5, 1.1)[1:] + zig(16, 24, 6.6, 4, 1.3) + zig(24, 32, 8.0, 5, 1.2)[1:]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    ear(w, SKIN, SKIN_LO)
    for s in (-1, 1):
        round_eye(w.f, w.cx + s * 1.9, 6.5)
    # the scar under his left eye
    w.f.line([(w.cx + 1.2, 7.9), (w.cx + 2.6, 7.9)], .18, INK, taper=False)
    for x in (1.6, 2.2):
        w.f.line([(w.cx + x, 7.65), (w.cx + x, 8.15)], .13, INK, taper=False)
    grin(w.f, w.cx, 8.35, 2.3, 1.15)
    mass(w.f, edge, BLACK)
    w.done(top=BLACK, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, BLACK)
    h.f.rect(0, 0, 32, 4.9, straw)
    for i in range(22):
        h.f.line([(i * 1.5, .3 + (i % 2) * .9), (i * 1.5 + .8, .3 + (i % 2) * .9)], .13, straw_lo)
    h.f.rect(0, 2.7, 32, 4.9, red)
    h.f.rect(0, 4.3, 32, 4.9, red_lo)
    h.f.line([(0, 2.7), (32, 2.7)], .2, INK, taper=False)

    def crown(g):
        g.rect(0, 0, 8, 8, straw)
        for r in (3.2, 2.1, 1.0):
            g.ell(4, 4, r, r, straw_lo)
            g.ell(4, 4, r - .16, r - .16, straw)

    h.done(top=crown)
    p.brim(lambda f: disc(f, 7.9, 7.9, straw, straw_lo), lambda f: disc(f, 7.9, 7.9, straw_lo))
    w = p.coat(SKIN)
    f = w.f
    f.line([(w.cx - 1.7, 2.2), (w.cx + 1.7, 7.4)], .5, hexc("#d9825c"), taper=False)
    f.line([(w.cx + 1.7, 2.2), (w.cx - 1.7, 7.4)], .5, hexc("#d9825c"), taper=False)
    open_coat(w, red, red_lo, SKIN, 1.5, 2.6, 10.2)
    for y in (2.2, 5.0, 7.8):
        f.ell(w.cx - 2.9, y, .34, .34, GOLD)
    band(w, 9.8, 12.0, GOLD, hexc("#cf9a1e"))
    f.poly([(w.cx - 3.2, 12), (w.cx - 1.7, 12), (w.cx - 1.4, 15.6), (w.cx - 3.4, 15.2)], GOLD)
    f.line([(w.cx - 3.2, 12), (w.cx - 3.4, 15.2), (w.cx - 1.4, 15.6), (w.cx - 1.7, 12)], .18, INK, taper=False)
    sash = f.im.crop((int(6 * f.k), int(12 * f.k), int(9.2 * f.k), int(15.9 * f.k)))
    trousers(w, 12.1, blue, blue_lo)
    f.im.paste(sash, (int(6 * f.k), int(12 * f.k)))
    f.rect(0, 16.9, w.W, 20, SKIN)
    band(w, 16.6, 17.6, WHITE, hexc("#cfd6e4"))
    for cx in (w.cx, w.bx):
        f.rect(cx - .3, 16.6, cx + .3, 20, INK)
    w.done(top=red, bottom=SKIN_LO)
    f, col = arms(p, red, red_lo, SKIN, SKIN_LO, cuff=5.6)
    f.done(top=col, bottom=col)
    shoes(p, SKIN, hexc("#8a5a2e"), sandal=True)


def zoro(p):
    green, green_lo = hexc("#5fae5b"), hexc("#3d7f41")
    coat, coat_lo = hexc("#2f6b4a"), hexc("#1f4a34")
    edge = zig(0, 8, 4.8, 5, .9) + zig(8, 16, 3.0, 6, .9)[1:] + zig(16, 24, 4.8, 5, .9) + zig(24, 32, 7.2, 6, 1.0)[1:]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    ear(w, SKIN, SKIN_LO)
    f = w.f
    for i in range(3):  # three gold drops, left ear
        x = w.east + 2.7 + i * .62
        f.line([(x, 7.5), (x, 9.0)], .5, INK, taper=False)
        f.line([(x, 7.6), (x, 8.9)], .28, GOLD, taper=False)
    sharp_eye(f, w.cx - 1.85, 6.3, -1, hexc("#4a4a4a"))
    x = w.cx + 1.85  # the scarred, closed eye
    f.line([(x - 1, 6.3), (x, 6.65), (x + 1, 6.3)], .3, INK)
    f.line([(x - .1, 4.3), (x + .1, 8.0)], .26, hexc("#b4603f"), taper=False)
    for s in (-1, 1):
        brow(f, w.cx + s * 1.85, 5.0, s, .35, 1.15, green_lo, .4)
    f.line([(w.cx - 1.2, 8.5), (w.cx + .3, 8.45), (w.cx + 1.3, 8.15)], .26, INK)
    mass(f, edge, green)
    w.done(top=green, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, green)
    locks(h.f, [(x + .6, .5 + (x % 3) * .5, .3) for x in range(0, 32, 2)], green_lo)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, green), locks(g, [(x, y, .5) for x in (1, 3, 5, 6.6) for y in (1, 3.6, 5.8)], green_lo)))
    w = p.coat(SKIN)
    f = w.f
    f.line([(w.cx + 2.2, .6), (w.cx - 2.2, 8.4)], .5, hexc("#b4603f"), taper=False)
    for i in range(5):
        x, y = w.cx + 1.7 - i * .8, 1.6 + i * 1.45
        f.line([(x - .45, y - .25), (x + .45, y + .25)], .16, hexc("#b4603f"), taper=False)
    f.rect(0, 12, w.W, 20, hexc("#2a2a33"))
    f.rect(w.cx - .2, 13, w.cx + .2, 20, INK)
    open_coat(w, coat, coat_lo, SKIN, 1.7, 2.1)
    band(w, 9.6, 12.4, hexc("#c22f36"), hexc("#8f1d28"))
    # three scabbards at his right hip, which is the west face
    for i, (col, guard) in enumerate(((hexc("#f1efe8"), GOLD), (hexc("#7a2440"), GOLD), (hexc("#2b2833"), hexc("#d9d9e2")))):
        a, b = (6.9 - i * .5, 7.6 + i * 1.75), (.6, 13.4 + i * 1.75)
        f.line([a, b], 1.15, INK, taper=False)
        f.line([a, b], .78, col, taper=False)
        mx, my = a[0] + (b[0] - a[0]) * .3, a[1] + (b[1] - a[1]) * .3
        f.line([(mx - .55, my - .75), (mx + .55, my + .75)], .62, INK, taper=False)
        f.line([(mx - .45, my - .6), (mx + .45, my + .6)], .34, guard, taper=False)
    w.done(top=coat, bottom=hexc("#2a2a33"))
    f, col = arms(p, coat, coat_lo, SKIN, SKIN_LO, forearm=coat)
    f.done(top=col, bottom=col)
    shoes(p, hexc("#2a2a33"), BLACK, 8.6)


def nami(p):
    hair, hair_lo = hexc("#f28a2c"), hexc("#c4621a")
    blue = hexc("#3b7fd0")
    skirt, skirt_lo = hexc("#f2a23a"), hexc("#c9761c")
    edge = [(0, 10)] + [(6.4, 10), (7.2, 7.5), (8.4, 5.6), (9.6, 4.0), (11.0, 2.9), (12.4, 4.3), (14.0, 5.0), (15.6, 5.8), (16.8, 7.6), (17.6, 10), (32, 10)]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    f = w.f
    for s in (-1, 1):
        lash_eye(f, w.cx + s * 1.8, 6.5, s, hexc("#8a4b22"))
        brow(f, w.cx + s * 1.8, 4.85, s, -.12, .9, hair_lo, .24)
    smile(f, w.cx, 8.55, 1.0, .4)
    mass(f, edge, hair)
    w.done(top=hair, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, 1 + (x % 4) * 1.4, .3) for x in list(range(0, 7)) + list(range(18, 32))], hair_lo, 2.6)
    locks(h.f, [(10.6, .4, -.7), (12.2, .4, .8), (14, .6, .9)], hair_lo, 2.2)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), g.line([(3, 8), (3.2, 4), (4, 1)], .25, hair_lo)))
    w = p.coat(WHITE)
    f = w.f
    for y in (1.2, 3.6, 6.0, 8.4):
        f.rect(0, y, w.W, y + 1.1, blue)
    f.poly([(w.cx - 1.8, 0), (w.cx + 1.8, 0), (w.cx, 1.7)], SKIN)
    f.line([(w.cx - 1.8, 0), (w.cx, 1.7), (w.cx + 1.8, 0)], .2, INK, taper=False)
    f.rect(0, 10.4, w.W, 16, skirt)
    for x in (3, 8, 12.2, 17, 22, 26):
        f.ell(x, 13.9, .95, .95, WHITE)
        f.ell(x, 13.9, .6, .6, skirt)
    band(w, 10.2, 11.3, skirt_lo)
    f.rect(0, 15.8, w.W, 20, SKIN)
    f.line([(0, 15.8), (w.W, 15.8)], .24, INK, taper=False)
    for cx in (w.cx, w.bx):
        f.rect(cx - .28, 15.8, cx + .28, 20, INK)
    # her hair falls down the back
    back = [(18.6, 0), (19.2, 4)] + [(20 + i, 8.6 + (1.1 if i % 2 else 0)) for i in range(9)]
    f.poly([(18.6, 0)] + back[1:] + [(28, 0)], hair)
    f.line(back, .22, INK, taper=False)
    f.poly([(0, 0), (1.4, 0), (.8, 4), (0, 8.4)], hair)
    f.line([(1.4, 0), (.8, 4), (0, 8.4)], .2, INK, taper=False)
    locks(f, [(20.6 + i * 1.1, .5 + (i % 3) * 1.6, .3) for i in range(7)], hair_lo, 3.2)
    w.done(top=WHITE, bottom=SKIN_LO)

    def tattoo(s):  # the pinwheel and tangerine
        x, y, b = s.front - 2, 4.9, hexc("#2d5fa8")
        s.f.line([(x, y - 1.3), (x, y + 1.4)], .3, b, taper=False)
        s.f.line([(x - .9, y - .3), (x, y + .2), (x + .9, y - .6)], .32, b, taper=False)
        s.f.ell(x + .55, y + .9, .48, .48, b)

    f, col = arms(p, WHITE, hexc("#cfd8e6"), SKIN, SKIN_LO, cuff=2.8, extra=tattoo)
    f.f.line([(f.east - 1.4, .1), (f.east - 1.4, 3.9)], .8, INK, taper=False)  # the Log Pose
    f.f.line([(f.east - 1.4, .1), (f.east - 1.4, 3.9)], .5, hexc("#7d5132"), taper=False)
    f.f.ell(f.east - 1.4, 2.0, 1.0, 1.0, INK)
    f.f.ell(f.east - 1.4, 2.0, .8, .8, hexc("#bfe6f2"))
    f.f.line([(f.east - 1.75, 2.3), (f.east - 1.05, 1.7)], .2, hexc("#d8262c"), taper=False)
    f.done(top=col, bottom=col)
    shoes(p, SKIN, hexc("#d9772a"), sandal=True)


def usopp(p):
    hat, hat_lo = hexc("#a89a4a"), hexc("#7c7030")
    brown, brown_lo = hexc("#8a5a34"), hexc("#633d20")
    edge = scallop(0, 8, 8.0, 4, 1.6) + scallop(8, 16, 4.6, 6, .7)[1:] + scallop(16, 24, 8.0, 4, 1.6) + scallop(24, 32, 8.4, 5, 1.5)[1:]
    w = p.head(TAN)
    skin_shade(w, TAN_LO)
    f = w.f
    for s in (-1, 1):
        round_eye(f, w.cx + s * 2.05, 6.3, .95, .4)
        f.line([(w.cx + s * 2.6, 7.3), (w.cx + s * 2.9, 7.6)], .18, INK)
    f.poly([(w.cx - 1.5, 8.9), (w.cx + 1.5, 8.9), (w.cx + .9, 9.8), (w.cx - .9, 9.8)], hexc("#7c2a22"))
    f.line([(w.cx - 1.9, 8.7), (w.cx, 9.0), (w.cx + 1.9, 8.7)], .24, INK)
    mass(f, edge, BLACK)
    w.done(top=BLACK, bottom=TAN_LO)
    h = p.hat()
    mass(h.f, edge, BLACK)
    for i, x in enumerate([1, 3, 5, 7, 17.4, 19.4, 21.4, 23.4, 25.4, 27.4, 29.4, 31]):
        h.f.ell(x, 6.4 + (i % 2) * 1.0, .62, .62, BLACK_HI)
        h.f.ell(x + .1, 6.5 + (i % 2) * 1.0, .42, .42, BLACK)
    h.f.rect(0, 0, 32, 4.9, hat)
    h.f.rect(0, 3.0, 32, 4.9, hexc("#5a4a2a"))
    h.f.line([(0, 3.0), (32, 3.0)], .2, INK, taper=False)
    for s in (-1, 1):  # sniper goggles
        h.f.ell(h.cx + s * 1.75, 2.9, 1.6, 1.45, INK)
        h.f.ell(h.cx + s * 1.75, 2.9, 1.32, 1.18, hexc("#d8dde6"))
        h.f.ell(h.cx + s * 1.75, 2.9, .95, .85, hexc("#49a6c9"))
        h.f.ell(h.cx + s * 1.75 - .3, 2.6, .3, .25, WHITE)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hat), g.ell(4, 4, 2.6, 2.6, hat_lo), g.ell(4, 4, 2.4, 2.4, hat)))
    p.brim(lambda f: disc(f, 6.9, 6.9, hat, hat_lo), lambda f: disc(f, 6.9, 6.9, hat_lo))

    def long_nose(name, f):  # the top half of the nose box
        if name == "bottom":
            return
        f.rect(0, 0, f.w, f.h, TAN)
        if name != "top":
            f.rect(0, 1.25, f.w, 1.75, TAN_LO)
            f.line([(0, 1.7), (f.w, 1.7)], .2, INK, taper=False)
            f.clear([(0, 1.8), (f.w, 1.8), (f.w, f.h), (0, f.h)])

    p.nose(long_nose)
    w = p.coat(TAN)
    f = w.f
    f.rect(0, 5.2, w.W, 20, brown)
    for x in (w.front + 1.2, w.east - 1.2, w.back + 1.2, w.W - 1.2):
        f.rect(x - .55, 0, x + .55, 5.6, brown)
        f.line([(x - .55, 0), (x - .55, 5.2)], .16, INK, taper=False)
        f.line([(x + .55, 0), (x + .55, 5.2)], .16, INK, taper=False)
    f.line([(0, 5.2), (w.W, 5.2)], .2, INK, taper=False)
    trousers(w, 12.0, brown, brown_lo)
    band(w, 10.2, 12.0, hexc("#e9e4d2"), hexc("#b9b096"))
    f.line([(w.front - .5, 1), (w.cx, 5.6), (w.east + 1.5, 11.5)], .95, INK, taper=False)  # the bag strap
    f.line([(w.front - .5, 1), (w.cx, 5.6), (w.east + 1.5, 11.5)], .64, hexc("#d9b23a"), taper=False)
    f.rect(15.0, 10.6, 19.2, 15.4, INK)
    f.rect(15.2, 10.8, 19.0, 15.2, hexc("#d9b23a"))
    f.line([(15.2, 12.4), (17.1, 13.2), (19, 12.4)], .2, INK, taper=False)
    # Kabuto, the big slingshot, across his back
    for ln in ([(22, 15), (24.2, 7)], [(24.2, 7), (22.8, 3)], [(24.2, 7), (26.6, 3.6)]):
        f.line(ln, 1.0, INK, taper=False)
        f.line(ln, .66, hexc("#3f8f86"), taper=False)
    f.line([(22.8, 3), (25, 5.2), (26.6, 3.6)], .26, hexc("#c22f36"), taper=False)
    w.done(top=TAN, bottom=brown_lo)

    def stripes(s):
        for y in (4.0, 5.4, 6.8):
            s.f.rect(0, y, s.W, y + .7, hexc("#3b6fb5"))
        s.f.line([(0, 3.6), (s.W, 3.6)], .18, INK, taper=False)
        s.f.line([(0, 7.7), (s.W, 7.7)], .18, INK, taper=False)

    w2, col = arms(p, None, TAN_LO, TAN, TAN_LO, cuff=0, extra=stripes)
    w2.done(top=col, bottom=col)
    shoes(p, brown, hexc("#4a3a26"), 9.4)


def sanji(p):
    hair, hair_lo = hexc("#f6d552"), hexc("#cfa22c")
    suit, suit_lo = hexc("#2b2b36"), hexc("#191921")
    # parted so the fringe hides his left eye
    edge = [(0, 7.2), (2, 8.0), (4, 7.0), (6, 7.4), (7.6, 5.6), (8.8, 4.5), (10.2, 3.2), (11.4, 4.6), (12.3, 6.8), (13.2, 8.1),
            (14.6, 8.6), (15.8, 8.2), (17.2, 8.8), (19, 7.4), (21, 8.2), (24, 7.8)] + zig(24, 32, 8.4, 5, .9)[1:]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    f = w.f
    x = w.cx - 1.85
    sharp_eye(f, x, 6.6, -1, hexc("#3d6fb5"))
    curl = [(x + 1.1, 5.3), (x + .2, 4.9), (x - .8, 5.0), (x - 1.5, 5.3), (x - 1.55, 4.65), (x - 1.0, 4.45), (x - .85, 4.8)]
    f.line(curl, .28, hexc("#8a6414"), taper=False)
    f.line([(w.cx - .9, 8.5), (w.cx + .2, 8.65), (w.cx + 1.2, 8.35)], .24, INK)
    f.line([(w.cx - .35, 9.45), (w.cx, 9.85), (w.cx + .35, 9.45)], .3, hair_lo)
    mass(f, edge, hair)
    w.done(top=hair, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, 1 + (x % 3) * 1.1, .3) for x in list(range(0, 7)) + list(range(17, 32))], hair_lo, 2.4)
    locks(h.f, [(11.6, .5, 1.2), (12.8, .8, 1.4), (13.6, 2.6, 1.0), (10.4, .4, -1.0)], hair_lo, 3.2)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), g.line([(2.6, 8), (3, 4), (4, 1)], .25, hair_lo)))
    w = p.coat(suit)
    f, cx = w.f, w.cx
    f.poly([(cx - 2.4, 0), (cx + 2.4, 0), (cx, 8.6)], hexc("#7fb2e6"))
    f.poly([(cx - .55, 0), (cx + .55, 0), (cx + .75, 5.2), (cx, 6.5), (cx - .75, 5.2)], hexc("#16161c"))
    for s in (-1, 1):  # lapels
        f.poly([(cx + s * 2.4, 0), (cx + s * 3.5, 0), (cx + s * 3.3, 3.2), (cx + s * 2.7, 3.4), (cx, 9.0)], hexc("#3d3d4c"))
        f.line([(cx + s * 3.5, 0), (cx + s * 3.3, 3.2), (cx + s * 2.7, 3.4), (cx, 9.0), (cx + s * 2.4, 0)], .17, INK, taper=False)
    for y in (9.8, 11.8):
        for s in (-1, 1):
            f.ell(cx + s * 1.1, y, .36, .36, GOLD)
    trousers(w, 14.0, suit_lo, hexc("#121218"))
    f.line([(0, 14.0), (w.W, 14.0)], .24, INK, taper=False)
    f.line([(0, 13.7), (w.W, 13.7)], .14, hexc("#4a4a5c"), taper=False)
    f.line([(w.bx, 9), (w.bx, 14)], .18, INK, taper=False)
    w.done(top=suit, bottom=suit_lo)
    w2, col = arms(p, suit, suit_lo, SKIN, SKIN_LO, forearm=suit)
    for x in (w2.front + 2.15, w2.east - 2.15):
        w2.f.line([(x, 1.2), (x, 3.0)], .36, hexc("#7fb2e6"), taper=False)
    w2.done(top=col, bottom=col)
    shoes(p, suit_lo, hexc("#0e0e12"), 10.3)


def law(p):
    fur, spot = hexc("#f4f1ea"), hexc("#4a3a34")
    yellow, yellow_lo = hexc("#f2c62e"), hexc("#c4941a")
    skin, skin_lo = hexc("#e3ad7c"), hexc("#bf8452")
    jean, jean_lo = hexc("#5f86b8"), hexc("#44648e")
    edge = zig(0, 8, 7.2, 4, 1.0) + zig(8, 16, 4.6, 6, .7)[1:] + zig(16, 24, 7.2, 4, 1.0) + zig(24, 32, 8.0, 5, 1.0)[1:]
    w = p.head(skin)
    skin_shade(w, skin_lo)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        f.ell(cx + s * 1.9, 6.75, 1.15, .7, hexc("#a87a66"))  # he never sleeps
        sharp_eye(f, cx + s * 1.9, 6.4, s, hexc("#e0a520"))
        brow(f, cx + s * 1.9, 5.45, s, .28, 1.0, INK, .26)
        f.line([(cx + s * 3.85, 7.0), (cx + s * 3.6, 9.0)], .5, BLACK, taper=False)  # sideburns
    f.line([(cx - 1.2, 8.35), (cx + .2, 8.55), (cx + 1.4, 8.1)], .26, INK)
    f.poly([(cx - .75, 9.1), (cx + .75, 9.1), (cx + .35, 10), (cx - .35, 10)], BLACK)
    ear(w, skin, skin_lo)
    for x in (w.front - 3.4, w.east + 3.4):
        for d in (-.35, .35):
            f.ell(x + d, 7.6, .34, .34, INK)
            f.ell(x + d, 7.6, .22, .22, GOLD)
    mass(f, edge, BLACK)
    w.done(top=BLACK, bottom=skin_lo)
    h = p.hat()
    mass(h.f, [(x, min(y, 6.2)) for x, y in edge], BLACK)
    h.f.rect(0, 0, 32, 4.9, fur)
    for i in range(16):  # the spots run round the lower half
        h.f.ell(i * 2 + .7, 3.0 + (i % 2) * .95, .62, .42, spot)
    for i in range(16):
        h.f.line([(i * 2, .5 + (i % 3) * .5), (i * 2 + .5, 1.0 + (i % 3) * .5)], .14, hexc("#c9c2b4"))
    h.f.line([(0, 4.85), (32, 4.85)], .22, INK, taper=False)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, fur), g.ell(4, 4, 2.9, 2.9, hexc("#c9c2b4")), g.ell(4, 4, 2.7, 2.7, fur)))

    def peak(col):
        def paint(f):  # the front of the head is at the bottom of a brim face
            f.ell(8, 11.2, 4.5, 3.5, INK)
            f.ell(8, 11.2, 4.28, 3.28, col)
            for x, y in ((5.6, 13.0), (8, 13.6), (10.4, 13.0)):
                f.ell(x, y, .5, .36, spot)
        return paint

    p.brim(peak(fur), peak(hexc("#c9c2b4")))
    w = p.coat(yellow)
    f, cx = w.f, w.cx
    f.poly([(cx - 1.6, 0), (cx + 1.6, 0), (cx, 1.7)], skin)
    for s in (-1, 1):  # the black hood, lying open
        f.poly([(cx + s * 1.6, 0), (cx + s * 4, 0), (cx + s * 4, 1.3), (cx + s * 1.4, 2.9), (cx, 1.7)], BLACK)
    f.rect(0, 0, w.front, 1.3, BLACK)
    f.rect(w.east, 0, w.W, 1.3, BLACK)
    f.poly([(w.bx - 3, 1.2), (w.bx + 3, 1.2), (w.bx + 1.8, 3.2), (w.bx - 1.8, 3.2)], BLACK)

    def heart_pirates(x, y, r):
        for i in range(6):  # the grinning virus of his flag
            a = i * math.tau / 6 + math.pi / 6
            f.line([(x + math.cos(a) * r, y + math.sin(a) * r), (x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5)], .26, INK, taper=False)
            f.ell(x + math.cos(a) * r * 1.55, y + math.sin(a) * r * 1.55, .34, .34, INK)
        f.ell(x, y, r, r, INK)
        f.ell(x, y, r * .8, r * .8, yellow)
        for s in (-1, 1):
            f.ell(x + s * r * .32, y - r * .2, r * .17, r * .2, INK)
        f.poly([(x - r * .55, y + r * .15), (x + r * .55, y + r * .15), (x + r * .3, y + r * .55), (x - r * .3, y + r * .55)], INK)
        f.line([(x - r * .42, y + r * .33), (x + r * .42, y + r * .33)], .16, WHITE, taper=False)

    heart_pirates(cx, 5.6, 1.7)
    heart_pirates(w.bx, 7.0, 2.0)
    trousers(w, 12.2, jean, jean_lo)
    band(w, 10.9, 12.2, BLACK)
    for i in range(18):
        x, y = .7 + (i * 5.3) % 27, 16.8 + (i * 1.3) % 3
        f.ell(x, y, .5, .4, spot)
    # Kikoku, the long sword, at his right
    f.line([(5.4, 3.5), (1.4, 18.8)], 1.05, INK, taper=False)
    f.line([(5.4, 3.5), (1.4, 18.8)], .7, hexc("#2b2833"), taper=False)
    for i in range(5):
        y = 9 + i * 2
        x = 5.4 - (y - 3.5) * 4 / 15.3
        f.line([(x - .35, y - .3), (x + .35, y + .3)], .24, WHITE, taper=False)
    f.line([(3.2, 7.1), (5.8, 7.9)], .75, INK, taper=False)
    f.line([(3.4, 7.2), (5.6, 7.85)], .42, fur, taper=False)
    w.done(top=BLACK, bottom=jean_lo)
    w2, col = arms(p, BLACK, hexc("#16151c"), skin, skin_lo, cuff=5.0, extra=lambda s: s.f.rect(0, 3.9, s.W, 4.9, yellow))
    for x in (w2.front + 2.2, w2.east - 2.2):  # the ring tattoos on his forearms
        w2.f.ell(x, 2.0, .95, .95, INK)
        w2.f.ell(x, 2.0, .7, .7, skin)
        w2.f.ell(x, 2.0, .3, .3, INK)
    w2.done(top=col, bottom=col)
    shoes(p, jean, hexc("#23212b"), 9.4)


def buggy(p):
    hair, hair_lo = hexc("#3f9be0"), hexc("#2468a8")
    coat, coat_lo = hexc("#ef7d2a"), hexc("#b9541a")
    red, blue = hexc("#e02a2e"), hexc("#2f62c4")
    edge = [(0, 8.6), (2, 9.4), (4, 8.4), (6, 8.8), (7.4, 6.4), (8.4, 4.8), (15.6, 4.8), (16.6, 6.4), (18, 8.8), (20, 8.4), (22, 9.4), (24, 8.6)] + zig(24, 32, 8.6, 4, .9)[1:]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    f, cx = w.f, w.cx
    for s in (-1, 1):  # the painted bones that cross over his eyes
        x = cx + s * 2.0
        for a, b in (((-1.5, 5.2), (1.5, 8.1)), ((1.5, 5.2), (-1.5, 8.1))):
            f.line([(x + a[0], a[1]), (x + b[0], b[1])], .62, blue, taper=False)
        round_eye(f, x, 6.5, .85, .3)
        brow(f, x, 5.3, s, .32, .95, hair_lo, .3)
    lips = [(cx - 2.6, 8.2), (cx, 8.7), (cx + 2.6, 8.2), (cx + 1.7, 9.6), (cx - 1.7, 9.6)]
    f.poly(lips, red)
    f.line(lips + [lips[0]], .16, INK, taper=False)
    f.poly([(cx - 1.9, 8.75), (cx, 9.0), (cx + 1.9, 8.75), (cx + 1.3, 9.35), (cx - 1.3, 9.35)], WHITE)
    for i in (-1, 0, 1):
        f.line([(cx + i * .8, 8.85), (cx + i * .8, 9.35)], .1, INK, taper=False)
    mass(f, edge, hair)
    w.done(top=hair, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, 5.2 + (x % 3) * .4, .2) for x in list(range(0, 7)) + list(range(17, 32))], hair_lo, 2.6)
    h.f.rect(0, 0, 32, 4.9, coat)
    h.f.rect(0, 4.0, 32, 4.9, WHITE)
    h.f.line([(0, 4.0), (32, 4.0)], .18, INK, taper=False)
    for a, b in (((-1.9, 1.0), (1.9, 3.5)), ((1.9, 1.0), (-1.9, 3.5))):  # skull and bones, with a red nose
        h.f.line([(h.cx + a[0], a[1]), (h.cx + b[0], b[1])], .85, INK, taper=False)
        h.f.line([(h.cx + a[0], a[1]), (h.cx + b[0], b[1])], .5, WHITE, taper=False)
    h.f.ell(h.cx, 2.1, 1.35, 1.4, INK)
    h.f.ell(h.cx, 2.1, 1.14, 1.18, WHITE)
    for s in (-1, 1):
        h.f.ell(h.cx + s * .45, 1.8, .26, .32, INK)
    h.f.ell(h.cx, 2.35, .3, .3, red)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, coat), g.ell(4, 4, 2.8, 2.8, coat_lo), g.ell(4, 4, 2.6, 2.6, coat)))

    def cocked(col):
        def paint(f):  # a wide captain's hat, with the two tails of hair tied at the sides
            for s in (-1, 1):
                f.ell(8 + s * 5.6, 8.6, 2.1, 1.5, INK)
                f.ell(8 + s * 5.6, 8.6, 1.88, 1.28, hair)
            pts = [(1.0, 6.6), (4, 4.0), (8, 3.2), (12, 4.0), (15, 6.6), (12.6, 11.6), (8, 13.4), (3.4, 11.6)]
            f.poly(pts, INK)
            f.poly([(8 + (x - 8) * .95, 8 + (y - 8) * .95) for x, y in pts], WHITE)
            f.poly([(8 + (x - 8) * .84, 8 + (y - 8) * .84) for x, y in pts], col)
        return paint

    p.brim(cocked(coat), cocked(coat_lo))

    def red_nose(name, f):  # do not mention it
        if name == "bottom":
            return
        f.rect(0, 0, f.w, f.h, red)
        if name == "top":
            f.ell(.7, .8, .4, .4, hexc("#ffb0a8"))
            return
        f.rect(0, 1.45, f.w, 2, hexc("#a3161f"))
        if name == "north":
            f.ell(.62, .5, .32, .28, hexc("#ffb0a8"))
        f.clear([(0, 2), (f.w, 2), (f.w, f.h), (0, f.h)])
        for x, s in ((0, 1), (f.w, -1)):
            for y, t in ((0, 1), (2, -1)):
                f.clear([(x, y), (x + s * .34, y), (x, y + t * .34)])

    p.nose(red_nose)
    w = p.coat(WHITE)
    f, cx = w.f, w.cx
    for y in (.9, 3.1, 5.3, 7.5):
        f.rect(0, y, w.W, y + 1.1, red)
    trousers(w, 11.6, hexc("#cfe3ea"), hexc("#9fbcc8"))
    sash = hexc("#3f8f5a")
    open_coat(w, coat, coat_lo, WHITE, 2.1, 2.5)
    for s in (-1, 1):  # white fur down the front edges
        for i in range(14):
            f.ell(cx + s * (2.3 + .02 * i), .7 + i * 1.48, .62, .72, hexc("#f3efe2"))
    f.rect(cx - 2.2, 9.6, cx + 2.2, 11.8, sash)
    for x in range(-2, 2):
        f.rect(cx + x + (0 if x % 2 else .5), 9.6, cx + x + (.5 if x % 2 else 1), 11.8, hexc("#2c6a41"))
    for y in (9.6, 11.8):
        f.line([(cx - 2.2, y), (cx + 2.2, y)], .2, INK, taper=False)
    band(w, 18.6, 20, hexc("#f3efe2"))
    f.rect(cx - 1.8, 18.5, cx + 1.8, 20, hexc("#cfe3ea"))
    f.rect(cx - .22, 13, cx + .22, 20, INK)
    for a, b in (((-2.5, 4.2), (2.5, 9.4)), ((2.5, 4.2), (-2.5, 9.4))):  # his flag on the back
        f.line([(w.bx + a[0], a[1]), (w.bx + b[0], b[1])], 1.0, INK, taper=False)
        f.line([(w.bx + a[0], a[1]), (w.bx + b[0], b[1])], .62, WHITE, taper=False)
    f.ell(w.bx, 6.6, 2.0, 2.05, INK)
    f.ell(w.bx, 6.6, 1.75, 1.8, WHITE)
    for s in (-1, 1):
        f.ell(w.bx + s * .7, 6.2, .4, .48, INK)
    f.ell(w.bx, 7.1, .48, .48, red)
    w.done(top=hexc("#f3efe2"), bottom=coat_lo)
    w2, col = arms(p, coat, coat_lo, WHITE, SKIN_LO, forearm=coat)
    w2.done(top=col, bottom=col)
    shoes(p, hexc("#cfe3ea"), hexc("#7a3f22"), 9.0)


def robin(p):
    hair, hair_hi = hexc("#221f2e"), hexc("#4a4666")
    dress, dress_lo = hexc("#6a3fa0"), hexc("#48277a")
    edge = [(0, 10), (6.6, 10), (7.4, 7.4), (8.2, 5.2), (9.2, 4.3)] + zig(9.2, 14.8, 3.9, 6, .75)[1:] + [(15.8, 5.2), (16.6, 7.4), (17.4, 10), (32, 10)]
    skin, skin_lo = hexc("#eebb8e"), hexc("#cf9463")
    w = p.head(skin)
    skin_shade(w, skin_lo)
    f = w.f
    for s in (-1, 1):
        lash_eye(f, w.cx + s * 1.8, 6.6, s, hexc("#3f8fd6"))
        brow(f, w.cx + s * 1.8, 5.1, s, -.05, .85, INK, .2)
    f.line([(w.cx - .9, 8.65), (w.cx, 8.9), (w.cx + .9, 8.65)], .34, hexc("#b5443f"))
    f.line([(w.cx + .05, 7.5), (w.cx + .25, 7.9)], .14, skin_lo)
    mass(f, edge, hair)
    w.done(top=hair, bottom=skin_lo)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, 2 + (x % 4) * 1.2, .1) for x in list(range(0, 7)) + list(range(18, 32))], hair_hi, 3.2, .2)
    # sunglasses pushed up into her hair
    h.f.line([(4, 2.0), (20, 2.0)], .3, hexc("#e0a13a"), taper=False)
    for s in (-1, 1):
        h.f.ell(h.cx + s * 1.8, 2.1, 1.65, 1.1, INK)
        h.f.ell(h.cx + s * 1.8, 2.1, 1.4, .86, hexc("#e0803a"))
        h.f.line([(h.cx + s * 1.8 - .7, 2.3), (h.cx + s * 1.8 + .1, 1.6)], .24, hexc("#ffd9a0"), taper=False)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), g.line([(4, 8), (4, 1)], .2, hair_hi)))
    w = p.coat(dress)
    f, cx = w.f, w.cx
    f.poly([(cx - 2, 0), (cx + 2, 0), (cx, 2.5)], skin)
    f.line([(cx - 2, 0), (cx, 2.5), (cx + 2, 0)], .2, INK, taper=False)
    f.line([(cx, 2.5), (cx, 13)], .42, INK, taper=False)
    f.line([(cx, 2.5), (cx, 13)], .2, GOLD, taper=False)
    band(w, 9.8, 11.0, hexc("#e0a13a"), hexc("#a86f1d"))
    f.rect(0, 15.4, w.W, 20, skin)
    f.line([(0, 15.4), (w.W, 15.4)], .24, INK, taper=False)
    f.rect(0, 14.7, w.W, 15.3, dress_lo)
    for c in (cx, w.bx):
        f.rect(c - .28, 15.4, c + .28, 20, INK)
    # one of her blossoming petals by the hem, and the hair down her back
    for x, y in ((3.0, 12.9), (17.2, 13.1)):
        for i in range(5):
            a = i * math.tau / 5 - math.pi / 2
            f.ell(x + math.cos(a) * .7, y + math.sin(a) * .7, .5, .5, hexc("#f7a8c4"))
        f.ell(x, y, .34, .34, GOLD)
    back = [(19.0, 0), (19.6, 5), (20, 9.6), (22, 10.0), (24, 9.6), (26, 10.0), (28, 9.6)]
    f.poly(back + [(28, 0)], hair)
    f.line(back, .22, INK, taper=False)
    f.poly([(0, 0), (1.0, 0), (.6, 5), (0, 9.6)], hair)
    locks(f, [(20.8 + i * 1.1, .5 + (i % 3) * 1.7, .1) for i in range(7)], hair_hi, 3.6, .2)
    w.done(top=dress, bottom=skin_lo)
    w2, col = arms(p, dress, dress_lo, skin, skin_lo, cuff=2.6)
    w2.done(top=col, bottom=col)
    shoes(p, skin, dress_lo, 9.0)


def franky(p):
    hair, hair_lo = hexc("#4fc0e8"), hexc("#2a8fbf")
    shirt, shirt_lo = hexc("#e2453a"), hexc("#ad2a26")
    edge = [(0, 6.4), (3, 7.0), (6, 5.4), (7.4, 3.2), (8.6, 2.5)] + zig(8.6, 15.4, 2.5, 5, .6)[1:] + [(16.6, 3.2), (18, 5.4), (21, 7.0), (24, 6.4), (28, 6.9), (32, 6.4)]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    ear(w, SKIN, SKIN_LO)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 6.1, s)
        brow(f, cx + s * 1.9, 4.6, s, .3, 1.2, hair_lo, .5)
        f.line([(cx + s * 3.7, 7.6), (cx + s * 3.2, 9.0), (cx + s * 2.4, 10)], .24, hair_lo, taper=False)  # jaw stubble
    f.ell(cx, 7.4, .75, .6, INK)  # the iron nose
    f.ell(cx, 7.4, .56, .42, hexc("#b9c2cc"))
    grin(f, cx, 8.4, 1.7, .95)
    mass(f, edge, hair)
    w.done(top=hair, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .4, .4 + (x % 2) * .6, .5) for x in range(8, 16)], hair_lo, 1.8)
    locks(h.f, [(x + .4, 1.5 + (x % 3) * 1.0, .2) for x in list(range(0, 7, 2)) + list(range(18, 32, 2))], hair_lo, 2.2)
    for s in (-1, 1):  # shades on his forehead
        h.f.ell(h.cx + s * 1.8, 3.3, 1.65, .95, INK)
        h.f.ell(h.cx + s * 1.8 - .4, 3.0, .55, .25, hexc("#8d93a8"))
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), locks(g, [(x, 5, .2) for x in (1, 2.5, 4, 5.5, 7)], hair_lo, 2.6)))

    w = p.coat(SKIN)
    f, cx = w.f, w.cx
    trousers(w, 11.2, hexc("#2f4f9e"), hexc("#20387a"))
    f.rect(0, 15.0, w.W, 20, SKIN)
    f.line([(0, 15.0), (w.W, 15.0)], .24, INK, taper=False)
    for c in (w.cx, w.bx):
        f.rect(c - .3, 14.0, c + .3, 20, INK)
    open_coat(w, shirt, shirt_lo, SKIN, 1.6, 2.6, 12.0)
    f.line([(0, 12), (w.front + 1.4, 12)], .22, INK, taper=False)
    f.line([(w.east - 1.4, 12), (w.W, 12)], .22, INK, taper=False)
    for i, (x, y) in enumerate(((1.6, 2.6), (4.2, 7.6), (1.4, 10), (16, 3), (18.4, 8), (15.6, 10.2), (21.8, 2.6), (25.6, 4.8), (22.2, 8.4), (26.6, 10))):
        for k in range(5):  # hibiscus print
            a = k * math.tau / 5 + i
            f.ell(x + math.cos(a) * .62, y + math.sin(a) * .62, .44, .44, hexc("#ffe27a"))
        f.ell(x, y, .26, .26, shirt_lo)
    w.done(top=shirt, bottom=SKIN_LO)

    def flowers(s):
        for i, (x, y) in enumerate(((2, 1.6), (6, 2.9), (10, 1.6), (14, 2.9))):
            for k in range(5):
                a = k * math.tau / 5 + i
                s.f.ell(x + math.cos(a) * .55, y + math.sin(a) * .55, .4, .4, hexc("#ffe27a"))

    w2, col = arms(p, shirt, shirt_lo, SKIN, SKIN_LO, cuff=4.4, extra=flowers)
    for x in (w2.front + 2.0, w2.east - 2.0):  # the blue stars
        star(w2.f, x, 2.0, 1.45, INK)
        star(w2.f, x, 2.0, 1.2, hexc("#2f6fc9"))
    w2.done(top=col, bottom=col)
    shoes(p, SKIN, hexc("#8a5a2e"), sandal=True)


def star(f, x, y, r, col):
    f.poly([(x + math.cos(-math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r * .45),
             y + math.sin(-math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r * .45)) for i in range(10)], col)


def brook(p):
    bone, bone_lo = hexc("#f3efe2"), hexc("#c6bfa8")
    suit, suit_lo = hexc("#2a2733"), hexc("#17151d")
    edge = scallop(0, 8, 8.4, 4, 1.2) + scallop(8, 16, 4.6, 5, .6)[1:] + scallop(16, 24, 8.4, 4, 1.2) + scallop(24, 32, 8.8, 5, 1.1)[1:]
    w = p.head(bone)
    skin_shade(w, bone_lo, 9.6)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        f.ell(cx + s * 1.8, 6.0, 1.2, 1.25, INK)  # sockets
        f.line([(cx + s * 3.4, 7.6), (cx + s * 2.6, 8.0)], .18, bone_lo)
    f.poly([(cx, 6.9), (cx + .5, 7.8), (cx - .5, 7.8)], INK)
    f.rect(cx - 2.6, 8.3, cx + 2.6, 9.7, INK)
    for i in range(6):
        f.rect(cx - 2.45 + i * .83, 8.45, cx - 1.75 + i * .83, 8.95, bone)
        f.rect(cx - 2.45 + i * .83, 9.07, cx - 1.75 + i * .83, 9.55, bone)
    mass(f, edge, BLACK)
    w.done(top=BLACK, bottom=bone_lo)
    h = p.hat()
    mass(h.f, edge, BLACK)
    for i in range(40):  # the afro, under his top hat
        x, y = (i * 7.3) % 32, 5.2 + (i * 1.7) % 3.4
        if 7.4 < x < 16.6:
            continue
        h.f.ell(x, y, .62, .58, hexc("#5c5a72"))
        h.f.ell(x + .13, y + .15, .48, .44, BLACK)
    h.f.rect(0, 0, 32, 4.9, suit)
    h.f.rect(0, 3.1, 32, 4.9, hexc("#8a6bb8"))
    h.f.line([(0, 3.1), (32, 3.1)], .2, INK, taper=False)
    for x in (1.5, 9.4, 17.5, 25.4):
        h.f.line([(x, .5), (x, 2.6)], .22, hexc("#575269"), taper=False)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, suit), g.ell(4, 4, 3.2, 3.2, hexc("#575269")), g.ell(4, 4, 3.02, 3.02, suit)))
    p.brim(lambda f: disc(f, 6.8, 6.8, suit, None, hexc("#575269")), lambda f: disc(f, 6.8, 6.8, suit_lo))
    w = p.coat(suit)
    f, cx = w.f, w.cx
    f.poly([(cx - 2.3, 0), (cx + 2.3, 0), (cx + 1.4, 9.4), (cx - 1.4, 9.4)], hexc("#e58a2e"))
    for i, (x, y) in enumerate(((cx - 1.1, 5.2), (cx + .7, 6.6), (cx - .5, 8.2))):
        f.ell(x, y, .34, .34, hexc("#f6c95a"))
    # the big blue cravat
    f.poly([(cx - 1.9, 0), (cx + 1.9, 0), (cx + 1.5, 2.8), (cx, 4.0), (cx - 1.5, 2.8)], hexc("#3f6fd0"))
    for d in (-.7, 0, .7):
        f.line([(cx + d * .6, .3), (cx + d * 1.2, 3.0)], .16, hexc("#26478f"))
    f.line([(cx - 1.9, 0), (cx - 1.5, 2.8), (cx, 4.0), (cx + 1.5, 2.8), (cx + 1.9, 0)], .2, INK, taper=False)
    f.rect(cx - 2, 9.4, cx + 2, 20, suit_lo)
    f.rect(cx - .2, 12, cx + .2, 20, INK)
    for s in (-1, 1):
        f.line([(cx + s * 2.3, 0), (cx + s * 1.5, 9.4), (cx + s * 2.4, 20)], .24, INK, taper=False)
        f.line([(cx + s * 2.9, 0), (cx + s * 2.1, 9.4), (cx + s * 3.0, 20)], .18, hexc("#6b5a94"), taper=False)
    f.line([(w.bx, 10), (w.bx, 20)], .26, INK, taper=False)
    # the cane sword on his left
    f.line([(19.6, 8), (15.2, 19)], .8, INK, taper=False)
    f.line([(19.6, 8), (15.2, 19)], .46, hexc("#8a6bb8"), taper=False)
    w.done(top=suit, bottom=suit_lo)
    w2, col = arms(p, suit, suit_lo, bone, bone_lo, forearm=suit)
    for x in (w2.front + 1.1, w2.east - 1.1):
        for d in (-.4, 0, .4):
            w2.f.line([(x + d, 1.6), (x + d, 2.6)], .12, INK, taper=False)
    w2.done(top=col, bottom=col)
    shoes(p, suit_lo, hexc("#0f0e14"), 10.0)


def jinbe(p):
    blue, blue_lo = hexc("#4d7fb8"), hexc("#34598a")
    robe, robe_lo = hexc("#d2552e"), hexc("#9c3a1e")
    gold = hexc("#f2c94a")
    edge = [(0, 5.6), (3, 6.2), (6, 5.2), (7.6, 3.4), (9.2, 2.5), (12, 2.0), (14.8, 2.5), (16.4, 3.4), (18, 5.2), (21, 6.2), (24, 5.6), (26, 9.0), (28, 9.6), (30, 9.0), (32, 5.6)]
    w = p.head(blue)
    skin_shade(w, blue_lo)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 5.7, s)
        f.line([(cx + s * .8, 4.9), (cx + s * 2.0, 4.1), (cx + s * 3.5, 3.5)], .62, gold)  # swept-up brows
    f.ell(cx, 6.9, .8, .5, blue_lo)
    f.line([(cx - 2.1, 8.2), (cx, 7.9), (cx + 2.1, 8.2)], .3, INK)
    for s in (-1, 1):  # lower tusks
        f.poly([(cx + s * 2.2, 8.2), (cx + s * 1.3, 8.1), (cx + s * 1.7, 6.6)], WHITE)
        f.line([(cx + s * 2.2, 8.2), (cx + s * 1.7, 6.6), (cx + s * 1.3, 8.1)], .16, INK, taper=False)
    f.poly([(cx - .8, 8.8), (cx + .8, 8.8), (cx, 10)], gold)
    f.line([(cx - .8, 8.8), (cx, 10), (cx + .8, 8.8)], .15, INK, taper=False)
    for x0 in (w.front - 2.6, w.east + 1.4):  # gills
        for i in range(3):
            f.line([(x0 + i * .6, 7.6), (x0 + .15 + i * .6, 9.2)], .22, INK)
    mass(f, edge, BLACK)
    w.done(top=BLACK, bottom=blue_lo)
    h = p.hat()
    mass(h.f, edge, BLACK)
    for s in (-1, 1):  # the pale streaks beside the topknot
        h.f.line([(h.cx + s * 1.0, 0), (h.cx + s * 1.6, 2.0)], .5, hexc("#d7dbe6"), taper=False)
    locks(h.f, [(x + .5, 1 + (x % 3) * .8, .1) for x in list(range(0, 7)) + list(range(17, 32))], BLACK_HI, 2.2, .18)

    def topknot(g):
        g.rect(0, 0, 8, 8, BLACK)
        g.ell(4, 4, 2.1, 2.1, BLACK_HI)
        g.ell(4, 4, 1.8, 1.8, BLACK)
        g.line([(2.2, 5.0), (5.8, 5.0)], .5, gold, taper=False)

    h.done(top=topknot)
    w = p.coat(robe)
    f, cx = w.f, w.cx
    for i, y in enumerate((1.6, 5.2, 13.8, 17.4)):  # checked kimono
        for j in range(7):
            x = 2 + j * 4 + (i % 2) * 2
            f.rect(x - .7, y - .7, x + .7, y + .7, gold)
            f.rect(x - .35, y - .35, x + .35, y + .35, robe)
    f.poly([(cx - 2.1, 0), (cx + 2.1, 0), (cx - .1, 5.2)], blue)
    f.line([(cx - 2.1, 0), (cx - .1, 5.2)], .5, hexc("#f3efe2"), taper=False)
    f.line([(cx + 2.1, 0), (cx - .1, 5.2), (cx - 2.2, 9.6)], .5, hexc("#f3efe2"), taper=False)
    f.line([(cx + 1.8, 0), (cx - .35, 5.2), (cx - 2.5, 9.6)], .16, INK, taper=False)
    # the dark haori over his shoulders, with the sun crest behind
    haori, haori_lo = hexc("#3a3550"), hexc("#262238")
    for a, b in ((0, w.front + 1.3), (w.east - 1.3, w.W)):
        f.rect(a, 0, b, 20, haori)
    for x in (w.front + 1.3, w.east - 1.3):
        f.line([(x, 0), (x, 20)], .24, INK, taper=False)
    f.rect(0, 18.8, w.front + 1.3, 20, haori_lo)
    f.rect(w.east - 1.3, 18.8, w.W, 20, haori_lo)
    for i in range(12):
        a = i * math.tau / 12
        f.line([(w.bx + math.cos(a) * 1.7, 6 + math.sin(a) * 1.7), (w.bx + math.cos(a) * 3.0, 6 + math.sin(a) * 3.0)], .62, hexc("#e0493a"), taper=False)
    f.ell(w.bx, 6, 1.6, 1.6, hexc("#e0493a"))
    f.rect(w.front + 1.4, 9.6, w.east - 1.4, 12.0, hexc("#3f3a66"))
    f.line([(w.front + 1.4, 9.6), (w.east - 1.4, 9.6)], .2, INK, taper=False)
    f.line([(w.front + 1.4, 12), (w.east - 1.4, 12)], .2, INK, taper=False)
    w.done(top=haori, bottom=robe_lo)
    w2, col = arms(p, haori, haori_lo, blue, blue_lo, cuff=5.0)
    w2.done(top=col, bottom=col)
    shoes(p, blue, hexc("#7a4f2a"), sandal=True)


def ace(p):
    hat, hat_lo = hexc("#f08a28"), hexc("#bd5f14")
    red = hexc("#d8262c")
    edge = zig(0, 8, 7.0, 4, 1.4) + zig(8, 16, 4.7, 5, .9)[1:] + zig(16, 24, 7.0, 4, 1.4) + zig(24, 32, 8.4, 5, 1.2)[1:]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 6.6, s)
        for dx, dy in ((1.3, 7.75), (1.9, 8.05), (2.5, 7.75)):  # freckles
            f.ell(cx + s * dx, dy, .17, .17, hexc("#a8552c"))
    f.line([(cx - 1.3, 8.7), (cx + .2, 8.95), (cx + 1.5, 8.4)], .26, INK)
    mass(f, edge, BLACK)
    w.done(top=BLACK, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, BLACK)
    h.f.rect(0, 0, 32, 4.9, hat)
    h.f.rect(0, 3.5, 32, 4.9, hat_lo)
    for i in range(32):  # the string of red beads
        h.f.ell(i + .5, 4.0, .52, .52, INK)
        h.f.ell(i + .5, 4.0, .38, .38, red)
    for s, up in ((-1, 1), (1, -1)):  # the smiling and the frowning badge
        x = h.cx + s * 1.5
        h.f.ell(x, 2.0, 1.2, 1.2, INK)
        h.f.ell(x, 2.0, 1.0, 1.0, hexc("#5aa9e0"))
        for e in (-.38, .38):
            h.f.ell(x + e, 1.75, .14, .2, INK)
        h.f.line([(x - .5, 2.4), (x, 2.4 + up * .32), (x + .5, 2.4)], .18, INK)

    def crown(g):
        g.rect(0, 0, 8, 8, hat)
        g.ell(4, 4, 1.1, 2.9, hat_lo)

    h.done(top=crown)
    p.brim(lambda f: disc(f, 7.4, 7.9, hat, None, hat_lo), lambda f: disc(f, 7.4, 7.9, hat_lo))
    w = p.coat(SKIN)
    f, cx = w.f, w.cx
    for y in (4.6, 7.0):  # chest and stomach
        f.line([(cx - 1.9, y), (cx - .3, y + .35)], .16, SKIN_LO)
        f.line([(cx + 1.9, y), (cx + .3, y + .35)], .16, SKIN_LO)
    for i in range(20):  # the bead necklace, all the way round
        x = i * 28 / 20 + .7
        y = 1.0 + (1.5 * math.cos((x - cx) / 4 * math.pi / 2) if abs(x - cx) < 4 else 0)
        f.ell(x, y, .66, .66, INK)
        f.ell(x, y, .5, .5, red)
    trousers(w, 11.6, hexc("#26262e"), hexc("#17171c"))
    band(w, 10.0, 11.8, hexc("#c9702a"), hexc("#8f4a17"))
    f.ell(cx - 1.2, 10.9, .95, .8, INK)
    f.ell(cx - 1.2, 10.9, .74, .6, hexc("#e8e8ee"))
    f.ell(cx - 1.2, 10.9, .3, .3, red)
    # Whitebeard's mark on his back
    vio, bx = hexc("#6a4aa8"), w.bx
    for a, b in (((-2.4, 3.2), (2.4, 8.0)), ((2.4, 3.2), (-2.4, 8.0))):
        f.line([(bx + a[0], a[1]), (bx + b[0], b[1])], .75, vio, taper=False)
    f.ell(bx, 5.4, 1.7, 1.75, vio)
    f.ell(bx, 5.4, 1.35, 1.4, hexc("#efe8fb"))
    for s in (-1, 1):
        f.ell(bx + s * .55, 5.1, .32, .36, vio)
    f.line([(bx - 2.2, 5.5), (bx - 1.0, 6.5), (bx, 6.0), (bx + 1.0, 6.5), (bx + 2.2, 5.5)], .6, vio, taper=False)
    w.done(top=SKIN, bottom=hexc("#17171c"))

    def band_and_name(s):
        s.f.rect(0, 2.6, s.W, 3.7, hat)
        s.f.line([(0, 2.6), (s.W, 2.6)], .16, INK, taper=False)
        s.f.line([(0, 3.7), (s.W, 3.7)], .16, INK, taper=False)
        # his tattoo, A (S) C E: one sheet feeds both arms, and letters would come out backwards on one
        x = s.front - 2
        for i in range(4):
            s.f.line([(x - .5, 4.5 + i * .85), (x + .5, 4.5 + i * .85)], .42, hexc("#33405e"), taper=False)

    w2, col = arms(p, None, SKIN_LO, SKIN, SKIN_LO, cuff=0, extra=band_and_name)
    w2.done(top=col, bottom=col)
    shoes(p, hexc("#26262e"), hexc("#17171c"), 8.8)


def kid(p):
    hair, hair_lo = hexc("#e0352b"), hexc("#a31d1c")
    pale, pale_lo = hexc("#f7dcc4"), hexc("#d9ad8b")
    coat, coat_lo, fur = hexc("#7c2230"), hexc("#541420"), hexc("#c9503e")
    steel, steel_lo = hexc("#9aa3b0"), hexc("#626b7a")
    edge = zig(0, 8, 5.2, 4, 1.5) + [(9, 3.0), (10, 2.4), (12, 2.2), (14, 2.4), (15, 3.0), (16, 5.2)] + zig(16, 24, 5.2, 4, 1.5)[1:] + zig(24, 32, 7.6, 5, 1.8)[1:]
    w = p.head(pale)
    skin_shade(w, pale_lo)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        f.ell(cx + s * 1.9, 6.3, 1.3, .95, hexc("#4a2230"))  # dark round the eyes
        sharp_eye(f, cx + s * 1.9, 6.3, s, hexc("#f0a62a"))
    f.line([(cx + 2.3, 3.6), (cx + 2.9, 9.4)], .26, hexc("#b4603f"), taper=False)  # his scar
    f.poly([(cx - 2.0, 8.3), (cx, 8.55), (cx + 2.0, 8.1), (cx + .9, 9.2), (cx - 1.0, 9.2)], hexc("#6e1f2e"))
    f.line([(cx - 1.6, 8.6), (cx, 8.8), (cx + 1.7, 8.4)], .28, WHITE)
    mass(f, edge, hair)
    w.done(top=hair, bottom=pale_lo)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, .4 + (x % 3) * .9, .4) for x in list(range(0, 7)) + list(range(17, 32))], hair_lo, 2.4)
    h.f.rect(0, 2.2, 32, 3.6, hexc("#3a2a26"))
    h.f.line([(0, 2.2), (32, 2.2)], .16, INK, taper=False)
    h.f.line([(0, 3.6), (32, 3.6)], .16, INK, taper=False)
    for s in (-1, 1):  # goggles
        h.f.ell(h.cx + s * 1.8, 2.9, 1.65, 1.4, INK)
        h.f.ell(h.cx + s * 1.8, 2.9, 1.35, 1.12, steel)
        h.f.ell(h.cx + s * 1.8, 2.9, .95, .78, hexc("#3c4a5c"))
        h.f.ell(h.cx + s * 1.8 - .3, 2.6, .3, .2, WHITE)
    h.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), locks(g, [(x, y, .6) for x in (1, 3, 5, 6.8) for y in (.6, 3.2, 5.6)], hair_lo, 2.2)))

    def spikes(f):  # hair standing out round the back and sides
        pts = []
        for i in range(27):
            a = math.pi * (-.06 + 1.12 * i / 26)
            r = 7.7 if i % 2 else 5.0
            pts.append((8 + math.cos(a) * r, 8 + BACK * math.sin(a) * r))
        f.poly(pts + [(8, 8)], INK)
        f.poly([(8 + (x - 8) * .93, 8 + (y - 8) * .93) for x, y in pts] + [(8, 8)], hair)

    p.brim(spikes)
    w = p.coat(pale)
    f, cx = w.f, w.cx
    f.line([(cx - 1.8, 4.4), (cx - .3, 4.8)], .16, pale_lo)
    f.rect(w.front, 10, w.east, 20, hexc("#d9b23a"))
    for i in range(12):  # the spotted trousers
        f.ell(w.front + .6 + (i * 2.7) % 7, 12.6 + (i * 1.9) % 7, .42, .34, hexc("#5b3a22"))
    f.rect(cx - .25, 13.4, cx + .25, 20, INK)
    open_coat(w, coat, coat_lo, pale, 1.6, 2.2)
    band(w, 10.0, 11.6, hexc("#4a3a34"))
    for x in range(1, 28, 2):
        f.ell(x, 10.8, .34, .34, steel)
    # the spiked fur collar
    pts = zig(0, 28, 1.7, 16, 1.1)
    mass(f, [q for q in pts if q[0] <= w.front + 2.2], fur)
    mass(f, [q for q in pts if q[0] >= w.east - 2.2], fur)
    w.done(top=fur, bottom=coat_lo)
    w2, col = arms(p, coat, coat_lo, pale, pale_lo, forearm=coat, extra=lambda s: mass(s.f, zig(0, 16, 1.4, 9, 1.0), fur))
    f = w2.f  # his left arm is scrap metal
    f.rect(w2.cx + .3, 0, w2.W - w2.w - .2, 4, steel)
    f.rect(w2.cx + .3, 3.1, w2.W - w2.w - .2, 4, steel_lo)
    f.line([(w2.cx + .3, 0), (w2.cx + .3, 4)], .24, INK, taper=False)
    for x in (w2.cx + 1.5, w2.cx + 2.8, w2.cx + 4.6, w2.cx + 6.2):
        f.line([(x, 0), (x, 4)], .16, INK, taper=False)
        f.ell(x + .6, 1.0, .22, .22, INK)
        f.ell(x + .6, 2.8, .22, .22, INK)
    g = lambda q: (q.rect(0, 0, 8, 4, coat), q.rect(4.3, 0, 8, 4, steel), q.line([(4.3, 0), (4.3, 4)], .24, INK, taper=False))
    w2.done(top=g, bottom=g)
    shoes(p, hexc("#d9b23a"), hexc("#2a2226"), 8.4)


def oden(p):
    hair, hair_hi = hexc("#262430"), hexc("#4b4860")
    white, white_lo = hexc("#f4f0e6"), hexc("#cbc4b2")
    red, vio = hexc("#cf3038"), hexc("#5a3f8f")
    edge = [(0, 6.2), (2, 6.9), (4, 6.2), (6, 6.4), (7.4, 4.6), (9, 3.1), (12, 2.6), (15, 3.1), (16.6, 4.6), (18, 6.4), (20, 6.2), (22, 6.9), (24, 6.2), (26, 8.2), (28, 8.8), (30, 8.2), (32, 6.2)]
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    ear(w, SKIN, SKIN_LO)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 6.4, s, hexc("#4a2f1d"))
        brow(f, cx + s * 1.9, 5.0, s, .38, 1.35, INK, .72)
    grin(f, cx, 8.2, 2.4, 1.3)
    mass(f, edge, hair)
    w.done(top=hair, bottom=SKIN_LO)
    h = p.hat()
    mass(h.f, edge, hair)
    locks(h.f, [(x + .5, .6 + (x % 2) * .7, 0) for x in range(0, 32)], hair_hi, 1.9, .16)

    def bun(g):
        g.rect(0, 0, 8, 8, hair)
        g.ell(4, 4, 3.0, 3.0, INK)
        g.ell(4, 4, 2.75, 2.75, hair)
        g.line([(1.4, 4), (6.6, 4)], .7, red, taper=False)
        g.line([(2.2, 2.6), (3.4, 1.9)], .2, hair_hi)

    h.done(top=bun)

    def bowl(f):  # the wide pan of hair
        f.ell(8, 8, 6.6, 6.6, INK)
        f.ell(8, 8, 6.38, 6.38, hair)
        for i in range(28):
            a = i * math.tau / 28
            f.line([(8 + math.cos(a) * 4.6, 8 + math.sin(a) * 4.6), (8 + math.cos(a) * 6.1, 8 + math.sin(a) * 6.1)], .14, hair_hi)

    p.brim(bowl)
    w = p.coat(white)
    f, cx = w.f, w.cx
    f.poly([(cx - 2.4, 0), (cx + 2.4, 0), (cx, 7.8)], SKIN)
    f.line([(cx - .2, 2.6), (cx - .2, 5)], .14, SKIN_LO)
    f.line([(cx + 2.4, 0), (cx - .6, 9.6)], .62, vio, taper=False)
    f.line([(cx - 2.4, 0), (cx, 7.8)], .62, vio, taper=False)
    f.line([(cx + 2.05, 0), (cx - .95, 9.6)], .16, INK, taper=False)
    f.line([(cx - 2.05, 0), (cx + .1, 7.0)], .16, INK, taper=False)
    for i in range(14):  # flames at the hem
        x = 1 + i * 2
        f.poly([(x - 1, 20), (x - .5, 17.6), (x - .1, 18.5), (x + .3, 16.4 + (i % 2) * .8), (x + .6, 18.2), (x + 1, 20)], vio)
    f.line([(cx + .3, 12), (cx - .8, 20)], .24, INK, taper=False)
    # the twisted red and white rope belt
    f.rect(0, 9.5, w.W, 12.1, white)
    for i in range(-1, 15):
        f.poly([(i * 2, 12.1), (i * 2 + 1, 12.1), (i * 2 + 2.3, 9.5), (i * 2 + 1.3, 9.5)], red)
    for y in (9.5, 12.1):
        f.line([(0, y), (w.W, y)], .24, INK, taper=False)
    # the Kozuki crest: a crane in a ring
    f.ell(w.bx, 4.9, 2.6, 2.6, vio)
    f.ell(w.bx, 4.9, 2.2, 2.2, white)
    f.line([(w.bx - 1.7, 4.2), (w.bx - .5, 5.6), (w.bx + .5, 5.4), (w.bx + 1.7, 3.9)], .7, vio)
    f.line([(w.bx, 5.5), (w.bx + .3, 4.2), (w.bx + .1, 3.4)], .3, vio, taper=False)
    # Enma and Ame no Habakiri on his left
    for i, col in enumerate((hexc("#3a2d5c"), hexc("#f1efe8"))):
        a, b = (14.2 + i * .4, 8.6 + i * 2.0), (19.8, 13.6 + i * 2.0)
        f.line([a, b], 1.2, INK, taper=False)
        f.line([a, b], .82, col, taper=False)
        mx, my = a[0] + (b[0] - a[0]) * .3, a[1] + (b[1] - a[1]) * .3
        f.line([(mx - .5, my + .7), (mx + .5, my - .7)], .6, INK, taper=False)
        f.line([(mx - .4, my + .55), (mx + .4, my - .55)], .32, GOLD, taper=False)
    w.done(top=white, bottom=white_lo)
    w2, col = arms(p, white, white_lo, SKIN, SKIN_LO, cuff=5.6, extra=lambda s: s.f.rect(0, 4.7, s.W, 5.5, vio))
    w2.done(top=col, bottom=col)
    shoes(p, SKIN, hexc("#8a5a2e"), sandal=True)


# ---------------------------------------------------------------- the Marines
def gull(f, x, y, s, col):
    """The Marine seagull."""
    for d in (-1, 1):
        f.poly([(x, y + .35 * s), (x + d * .9 * s, y - .55 * s), (x + d * 2.3 * s, y - .75 * s), (x + d * 1.5 * s, y - .15 * s), (x + d * .5 * s, y + .65 * s), (x, y + .75 * s)], col)
    f.ell(x, y + .3 * s, .42 * s, .5 * s, col)


def marine(p):
    white, white_lo = hexc("#f7f7f4"), hexc("#c9cfda")
    navy, navy_lo = hexc("#2f5fae"), hexc("#1f4382")
    hair = hexc("#5b3c22")
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO)
    ear(w, SKIN, SKIN_LO)
    f, cx = w.f, w.cx
    edge = [(0, 6.6), (3, 6.8), (6.4, 6.4), (7.6, 5.2), (16.4, 5.2), (17.6, 6.4), (21, 6.8), (24, 6.6), (28, 8.0), (32, 6.6)]
    mass(f, edge, hair, .18)
    f.rect(w.front, 4, w.east, 5.1, SKIN_LO)  # the peak's shadow
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 6.2, s)
        brow(f, cx + s * 1.9, 5.35, s, .3, 1.1, hair, .36)
    f.line([(cx + .1, 7.0), (cx + .35, 7.7), (cx - .15, 7.8)], .18, SKIN_LO)
    f.line([(cx - 1.2, 8.8), (cx, 8.6), (cx + 1.2, 8.8)], .28, INK)
    f.rect(0, 0, w.W, 4.0, white)
    f.rect(0, 2.95, w.W, 4.0, navy)
    for y in (2.95, 4.0):
        f.line([(0, y), (w.W, y)], .16, INK, taper=False)
    f.poly([(w.front + .2, 3.9), (w.east - .2, 3.9), (w.east - .7, 4.75), (cx, 5.0), (w.front + .7, 4.75)], navy_lo)
    f.line([(w.front + .2, 3.95), (w.front + .7, 4.75), (cx, 5.0), (w.east - .7, 4.75), (w.east - .2, 3.95)], .18, INK, taper=False)
    label(f, "MARINE", SANS, cx, 1.5, 1.7, navy, .76)

    def crown(g):
        g.rect(0, 0, 8, 8, white)
        g.ell(4, 4, 3.3, 3.3, white_lo)
        g.ell(4, 4, 3.1, 3.1, white)
        gull(g, 4, 4, 1.0, navy)

    w.done(top=crown, bottom=SKIN_LO)
    w = p.coat(white)
    f, cx = w.f, w.cx
    trousers(w, 11.4, navy, navy_lo)
    band(w, 10.2, 11.6, hexc("#5b4632"), hexc("#3d2e20"))
    f.rect(cx - .9, 10.0, cx + .9, 11.8, INK)
    f.rect(cx - .65, 10.25, cx + .65, 11.55, GOLD)
    for x in (w.front, w.east):
        f.line([(x, 2.4), (x, 10)], .14, white_lo, taper=False)
    # sailor collar and neckerchief
    f.poly([(cx - 1.2, 0), (cx + 1.2, 0), (cx, 2.1)], SKIN)
    for s in (-1, 1):
        f.poly([(cx + s * 1.2, 0), (cx + s * 4, 0), (cx + s * 4, 1.9), (cx + s * .2, 4.6), (cx, 2.1)], navy)
        f.line([(cx + s * 1.2, 0), (cx, 2.1), (cx + s * .2, 4.6), (cx + s * 4, 1.9)], .2, INK, taper=False)
        f.line([(cx + s * .7, 3.5), (cx + s * 4, 1.25)], .18, WHITE, taper=False)
    f.poly([(cx, 4.0), (cx - 1.3, 6.9), (cx, 6.3), (cx + 1.3, 6.9)], hexc("#e8c23a"))
    f.line([(cx, 4.0), (cx - 1.3, 6.9), (cx, 6.3), (cx + 1.3, 6.9), (cx, 4.0)], .17, INK, taper=False)
    f.rect(0, 0, w.front, 1.9, navy)
    f.rect(w.east, 0, w.W, 1.9, navy)
    f.line([(0, 1.9), (w.front, 1.9)], .2, INK, taper=False)
    f.line([(w.east, 1.9), (w.W, 1.9)], .2, INK, taper=False)
    f.line([(0, 1.3), (w.front, 1.3)], .16, WHITE, taper=False)
    f.line([(w.east, 1.3), (w.W, 1.3)], .16, WHITE, taper=False)
    label(f, "正義", CJK, w.bx, 6.1, 3.5, INK, 1.12, vertical=True)  # "Justice"
    w.done(top=navy, bottom=navy_lo)
    p.inner_body(white)

    def cuff(s, n):
        s.f.rect(0, n - 1.1, s.W, n, navy)
        s.f.line([(0, n - 1.1), (s.W, n - 1.1)], .16, INK, taper=False)
        s.f.line([(0, n), (s.W, n)], .16, INK, taper=False)
        gull(s.f, s.front - 2, 3.2, .62, navy)

    w2, col = arms(p, white, white_lo, SKIN, SKIN_LO, cuff=6.0, extra=lambda s: cuff(s, 6.0))
    w2.done(top=col, bottom=col)
    # the free arms that hold the crossbow
    a = Wrap(p, (40, 46), (4, 12, 4), SKIN)
    a.f.rect(0, 0, a.W, 8.4, white)
    a.f.rect(0, 0, 1.0, 8.4, white_lo)
    cuff(a, 8.4)
    for i in range(3):
        a.f.line([(a.cx - .7 + i * .7, 10.8), (a.cx - .7 + i * .7, 11.8)], .14, INK, taper=False)
    a.done(top=white, bottom=SKIN_LO)
    shoes(p, navy, hexc("#23212b"), 8.6)


def morgan(p):
    """Axe-Hand Morgan. One picture feeds both free arms, so the steel hand shows only while his arms are crossed;
    when he attacks, the vindicator's own iron axe takes over."""
    white, white_lo = hexc("#f7f7f4"), hexc("#c9cfda")
    navy, navy_lo = hexc("#2f4f8e"), hexc("#203868")
    hair, hair_lo = hexc("#e8c454"), hexc("#b8902c")
    steel, steel_hi, steel_lo = hexc("#97a1ae"), hexc("#d5dce4"), hexc("#626c7a")
    edge = zig(0, 8, 4.6, 5, .6) + zig(8, 16, 2.0, 6, .6)[1:] + zig(16, 24, 4.6, 5, .6) + zig(24, 32, 6.8, 6, .7)[1:]
    w = p.head(TAN)
    ear(w, TAN, TAN_LO)
    f, cx = w.f, w.cx
    for s in (-1, 1):
        sharp_eye(f, cx + s * 1.9, 4.9, s)
        brow(f, cx + s * 1.9, 3.75, s, .42, 1.3, hair_lo, .5)
        f.line([(cx + s * .9, 5.9), (cx + s * 1.5, 6.4)], .18, TAN_LO)
    f.line([(cx - .5, 6.3), (cx, 6.55), (cx + .5, 6.3)], .22, INK)
    mass(f, edge, hair)
    # the iron jaw, bolted on below the cheekbones and running back to the ears
    jaw = [(w.front - 3.0, 7.9), (w.front, 7.0), (cx - 2.0, 7.3), (cx, 7.9), (cx + 2.0, 7.3), (w.east, 7.0), (w.east + 3.0, 7.9)]
    f.poly(jaw + [(w.east + 3.0, 10), (w.front - 3.0, 10)], steel)
    f.rect(w.front - 3.0, 9.3, w.east + 3.0, 10, steel_lo)
    f.line(jaw, .24, INK, taper=False)
    f.line([(x, y + .35) for x, y in jaw[1:-1]], .16, steel_hi, taper=False)
    for x in (w.front - 3.0, w.east + 3.0):
        f.line([(x, 7.9), (x, 10)], .22, INK, taper=False)
    f.line([(cx - 2.4, 8.75), (cx + 2.4, 8.75)], .26, INK, taper=False)
    for i in range(7):
        f.line([(cx - 2.1 + i * .7, 8.4), (cx - 2.1 + i * .7, 9.1)], .13, INK, taper=False)
    for x in (w.front - 1.6, w.front + .8, w.east - .8, w.east + 1.6):
        f.ell(x, 8.5, .36, .36, INK)
        f.ell(x, 8.45, .2, .2, steel_hi)
    w.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), locks(g, [(x, y, .3) for x in (1, 3, 5, 6.8) for y in (.8, 3.4, 5.8)], hair_lo, 1.4)), bottom=steel_lo)
    w = p.coat(navy)
    f, cx = w.f, w.cx
    f.poly([(cx - 1.7, 0), (cx + 1.7, 0), (cx, 3.4)], TAN)
    f.line([(cx - 1.7, 0), (cx, 3.4), (cx + 1.7, 0)], .22, INK, taper=False)
    trousers(w, 11.8, navy_lo, hexc("#172a50"))
    f.rect(w.front, 10.2, w.east, 11.9, hexc("#3d2e20"))
    f.rect(cx - 1, 10.0, cx + 1, 12.1, INK)
    f.rect(cx - .75, 10.25, cx + .75, 11.85, GOLD)
    open_coat(w, white, white_lo, navy, 2.4, 2.8)  # a captain's coat
    for s in (-1, 1):
        for y in (4.0, 7.2, 10.8):
            f.ell(cx + s * 3.3, y, .34, .34, GOLD)
    band(w, 18.5, 19.2, hexc("#2f5fae"))
    f.rect(cx - 2.6, 18.3, cx + 2.6, 20, navy_lo)
    f.rect(cx - .25, 13, cx + .25, 20, INK)
    label(f, "正義", CJK, w.bx, 7.6, 4.2, INK, 1.15, vertical=True)
    w.done(top=white, bottom=navy_lo)
    p.inner_body(navy)

    def epaulette(s):
        s.f.rect(0, 0, s.W, 1.3, GOLD)
        s.f.line([(0, 1.3), (s.W, 1.3)], .18, INK, taper=False)
        for i in range(int(s.W / .8)):
            s.f.line([(.4 + i * .8, 1.3), (.4 + i * .8, 2.3)], .34, hexc("#cf9a1e"), taper=False)

    w2, col = arms(p, white, white_lo, TAN, TAN_LO, forearm=white, extra=epaulette)
    shoulder = rects((44, 22), (4, 8, 4))["top"]
    p.sheet.put(shoulder, p.sheet.face(shoulder, GOLD))
    f, x0, x1 = w2.f, w2.front, w2.cx - .2  # his right forearm, on the viewer's left
    f.rect(x0, 0, x1, 4, steel)
    f.rect(x0, 3.2, x1, 4, steel_lo)
    f.line([(x1, 0), (x1, 4)], .24, INK, taper=False)
    blade = [(x0 + .3, .5), (x0 + 1.5, .9), (x1 - .5, .3), (x1 - .5, 3.5), (x0 + 1.5, 2.9), (x0 + .3, 3.4)]
    f.poly(blade, steel_hi)
    f.line(blade + [blade[0]], .2, INK, taper=False)
    half = lambda g: (g.rect(0, 0, 8, 4, white), g.rect(0, 0, 3.8, 4, steel), g.line([(3.8, 0), (3.8, 4)], .24, INK, taper=False))
    w2.done(top=half, bottom=half)
    a = Wrap(p, (40, 46), (4, 12, 4), TAN)
    a.f.rect(0, 0, a.W, 9.2, white)
    a.f.rect(0, 0, 1.0, 9.2, white_lo)
    epaulette(a)
    a.f.rect(0, 7.6, a.W, 9.2, hexc("#2f5fae"))
    for y in (7.6, 9.2):
        a.f.line([(0, y), (a.W, y)], .18, INK, taper=False)
    for i in range(3):
        a.f.line([(a.cx - .7 + i * .7, 10.8), (a.cx - .7 + i * .7, 11.8)], .14, INK, taper=False)
    a.done(top=GOLD, bottom=TAN_LO)
    shoes(p, navy_lo, hexc("#23212b"), 8.6)


JOBS = {"farmer": luffy, "fisherman": jinbe, "butcher": sanji, "cleric": law, "librarian": robin, "cartographer": nami,
        "fletcher": usopp, "weaponsmith": zoro, "toolsmith": franky, "shepherd": brook, "armorer": kid, "leatherworker": ace, "mason": oden, "nitwit": buggy}
MARINES = {"pillager": marine, "vindicator": morgan}


def filtered(z, rel):
    """What gen_op's filter makes of a vanilla texture, whatever hand_mobs/ holds."""
    route_of = op.route_of
    op.route_of = lambda r: "filter"
    try:
        return op.render(z, rel)
    finally:
        op.route_of = route_of


def move_nose():
    """Take the nose off villager.png and put it on every biome file (see the top of this file)."""
    with zipfile.ZipFile(op.JAR) as z:
        base = filtered(z, "entity/villager/villager")
        k = base.width // 64
        box = tuple(k * v for v in (NOSE_BOX[0], NOSE_BOX[1], NOSE_BOX[0] + NOSE_BOX[2], NOSE_BOX[1] + NOSE_BOX[3]))
        nose = base.crop(box)
        base.paste((0, 0, 0, 0), box)
        (OUT / "villager/type").mkdir(parents=True, exist_ok=True)
        base.save(OUT / "villager/villager.png")
        for b in BIOMES:
            im = filtered(z, f"entity/villager/type/{b}")
            assert im.crop(box).getchannel("A").getextrema() == (0, 0), f"{b} already paints the nose"
            im.paste(nose, box)
            im.save(OUT / f"villager/type/{b}.png")


def main():
    move_nose()
    for job, fn in JOBS.items():
        p = Person()
        p.inner_body(INK)
        fn(p)
        p.sheet.save(f"villager/profession/{job}")
        (OUT / f"villager/profession/{job}.png.mcmeta").write_text(json.dumps({"villager": {"hat": "full"}}, indent=2) + "\n")
    for mob, fn in MARINES.items():
        p = Person()
        fn(p)
        p.sheet.save(f"illager/{mob}")
    print(f"wrote {len(JOBS)} characters, {len(MARINES)} Marines, and moved the nose to {len(BIOMES)} biome files")


if __name__ == "__main__":
    main()
