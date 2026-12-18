"""
gen_paintings.py -- every painting as One Piece: Wanted posters, small icons and scenes. Fan art, for personal use.

Drawn at 8x vanilla (128 px per block, the same as the pack's blocks); a hand-drawn painting may be any
size, and the game stretches it over its frame. back.png, the frame's wooden back, stays filtered.
Titles and authors for the lang file (gen_words.py) come from PAINTINGS below.

  python3 gen_paintings.py --out DIR [--only a,b]   # write somewhere to look at, with a sheet
  python3 gen_paintings.py --install                # write hand_mobs/painting/
"""
import argparse
import io
import math
import random
import zipfile
from pathlib import Path

from PIL import Image

import gen_items as gi
import op_canvas as oc
import op_faces as faces
from op_canvas import INK, WHITE, Canvas, cloud, curve, dark, disc, mix, rgb, ribbon, sea, sky, sun

HERE = Path(__file__).resolve().parent
K = 8
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
AUTHOR = "One Piece pack (fan art)"
PAPER, PAPER_LO, PAPER_EDGE = rgb("f0dfb4"), rgb("dcc48e"), rgb("b89a62")
BROWN = rgb("3a2a1c")


# ---------------------------------------------------------------- Wanted posters

def beri(c, x, y, h, col):
    """The Beri sign: a B with two strokes through it."""
    c.text("B", x, y, h, col)
    for dx in (-.12, .12):
        c.stroke([(x + dx * h, y - h * .72), (x + dx * h, y + h * .72)], max(1.2, h * .1), col, taper=False)


def poster(w, h, who, name, bounty):
    c = Canvas(w, h, bg=PAPER)
    r = random.Random(who)
    c.rect(0, 0, w, h, PAPER_EDGE)
    c.shape(curve([(3, 4), (w / 2, 2), (w - 3, 4), (w - 2, h / 2), (w - 3, h - 4), (w / 2, h - 2), (3, h - 4), (2, h / 2)]), PAPER)
    for _ in range(5):  # stains
        x, y = r.uniform(.1, .9) * w, r.uniform(.1, .9) * h
        c.shape(disc(x, y, r.uniform(.03, .07) * w, 20), mix(PAPER, PAPER_LO, .5))
    m = w * .06
    c.text("WANTED", w / 2, h * .1, h * .1, BROWN, w=w - 2 * m)
    bw = w - 2 * m
    bh = min(bw * .86, h * .44)
    bw = min(bw, bh / .86)
    bx, by = (w - bw) / 2, h * .175
    c.rect(bx - 2, by - 2, bx + bw + 2, by + bh + 2, BROWN)
    c.paste(faces.FACES[who](), bx, by, bw, bh)
    y = by + bh
    c.text("DEAD OR ALIVE", w / 2, y + h * .055, h * .045, BROWN, w=w - 2 * m)
    c.text(name, w / 2, y + h * .14, h * .085, BROWN, w=w - 2 * m)
    bh2 = h * .075
    tw = min(w - 2 * m - bh2, len(bounty) * bh2 * .55)
    beri(c, w / 2 - tw / 2 - bh2 * .25, y + h * .245, bh2, BROWN)
    c.text(bounty, w / 2 + bh2 * .35, y + h * .245, bh2, BROWN, w=tw)
    c.text("MARINE", w / 2, h - h * .045, h * .035, BROWN, font=oc.SANS)
    return c.done()


POSTERS = {  # painting -> (character, name on the poster, bounty, title)
    "graham": ("shanks", "SHANKS", "4,048,900,000-", "Wanted: Red-Haired Shanks"),
    "prairie_ride": ("mihawk", "MIHAWK", "3,590,000,000-", "Wanted: Dracule Mihawk"),
    "wanderer": ("crocodile", "CROCODILE", "1,965,000,000-", "Wanted: Sir Crocodile"),
    "bust": ("roger", "GOL D. ROGER", "5,564,800,000-", "Wanted: Gol D. Roger"),
    "baroque": ("doflamingo", "DONQUIXOTE DOFLAMINGO", "340,000,000-", "Wanted: Donquixote Doflamingo"),
    "humble": ("whitebeard", "EDWARD NEWGATE", "5,046,000,000-", "Wanted: Whitebeard"),
    "match": ("blackbeard", "MARSHALL D. TEACH", "3,996,000,000-", "Wanted: Blackbeard"),
    "skull_and_roses": ("hancock", "BOA HANCOCK", "1,659,000,000-", "Wanted: Boa Hancock"),
    "stage": ("big_mom", "CHARLOTTE LINLIN", "4,388,000,000-", "Wanted: Big Mom"),
    "wither": ("kaido", "KAIDO", "4,611,100,000-", "Wanted: Kaido"),
}


# ---------------------------------------------------------------- small icons (1 x 1)

def framed(bg, rim=None):
    c = Canvas(128, 128, bg=bg)
    if rim:
        c.rect(0, 0, 128, 128, rim)
        c.rect(6, 6, 122, 122, bg)
    return c


def straw_hat_flag(w, h):
    c = Canvas(w, h)
    sky(c, h, oc.SKY)
    flag = c.shape(curve([(10, 22), (64, 14), (118, 22), (120, 64), (118, 106), (64, 112), (10, 106), (12, 64)]), INK)
    flag.ink(4, rgb("5a4a3a"))
    oc.jolly_roger(c, 64, 66, 70, col=WHITE, back=INK, ink=False)
    return c.done()


def gomu_fruit(w, h):
    c = framed(rgb("fff0c0"), rgb("e8c070"))
    body = c.shape(curve([(28, 66), (36, 36), (64, 26), (94, 36), (102, 66), (92, 98), (64, 108), (36, 98)]), rgb("8a4ac0"))
    body.cel(rgb("5e2a90"), 10)
    for cx, cy, r in ((50, 56, 12), (78, 52, 11), (58, 84, 12), (86, 82, 10)):  # the swirls
        pts = [(cx + math.cos(t) * r * t / 9, cy + math.sin(t) * r * t / 9) for t in [i * .35 for i in range(28)]]
        body.line(pts, 3, rgb("3a1a60"), taper=False, smooth=False)
    body.gloss(46, 40, 10, -.9, 4)
    body.ink(4.5)
    c.shape(ribbon([(64, 28), (62, 16), (70, 8)], 3), rgb("6a4a2a")).ink(2.5)
    c.shape(curve([(66, 18), (84, 8), (100, 14), (86, 24)]), rgb("4fb04a")).ink(2.5)
    return c.done()


def den_den_mushi(w, h):
    c = framed(rgb("e8f4e0"), rgb("9ac08a"))
    green, shell = rgb("8ad06a"), rgb("e8c88a")
    body = c.shape(curve([(14, 104), (30, 96), (60, 98), (90, 100), (112, 96), (118, 86), (112, 70), (100, 66), (96, 88), (60, 88), (24, 92)]), green)
    body.cel(dark(green), 4).ink(4)
    sh = c.shape(curve([(30, 92), (28, 62), (46, 38), (72, 36), (90, 52), (92, 76), (84, 92)]), shell)
    sh.line([(60, 64), (66, 58), (72, 64), (66, 72), (56, 66), (60, 54), (74, 54), (80, 66)], 3, rgb("a07a40"))
    sh.ink(4)
    c.shape(ribbon([(38, 50), (60, 30), (88, 34)], 6), rgb("3a3a44")).ink(3)  # the receiver
    for x in (104, 114):
        c.stroke([(x - 4, 70), (x, 54)], 3, green)
        c.shape(disc(x, 52, 4, 10), WHITE).ink(2)
    c.stroke([(100, 82), (108, 86), (114, 82)], 2.6)
    return c.done()


def log_pose(w, h):
    c = framed(rgb("dff1ff"), rgb("8ab8d8"))
    strap = rgb("8a5a30")
    c.shape([(8, 82), (120, 82), (120, 106), (8, 106)], strap).cel(dark(strap), 4).ink(4)
    c.shape([(40, 78), (88, 78), (84, 92), (44, 92)], rgb("c0a060")).ink(3.5)
    glass = c.shape(disc(64, 54, 30, 40), rgb("bfe8ff"))
    glass.paint(disc(64, 54, 30, 40), rgb("dff4ff"), smooth=False)
    glass.line([(64, 30), (66, 54), (64, 76)], 2, rgb("8ab8d8"))
    glass.ink(4)
    c.shape([(64, 30), (70, 54), (64, 60), (58, 54)], rgb("d8262c")).ink(2.2)
    c.shape([(64, 78), (70, 54), (64, 60), (58, 54)], rgb("e8e8f0")).ink(2.2)
    c.shape(disc(64, 54, 3, 10), rgb("f2c230")).ink(1.6)
    c.shape(curve([(46, 38), (56, 30), (52, 40)]), WHITE)
    return c.done()


def meat(w, h):
    c = framed(rgb("fff2d8"), rgb("e0b070"))
    c.paste(gi.meat_on_bone(rgb("b9531f"), rgb("7c2f12"), rgb("e98a45"), rgb("ffe3b8")), 6, 6, 116, 116)
    return c.done()


def straw_hat(w, h):
    c = Canvas(w, h, bg=rgb("c99a62"))
    for y in range(0, 128, 16):  # the plank wall
        c.rect(0, y, 128, y + 1.5, rgb("8a6038"))
    c.shape(disc(64, 20, 3, 10), rgb("6a6a70")).ink(1.6)
    c.stroke([(64, 20), (48, 44)], 1.6, rgb("5a4a3a"))
    c.stroke([(64, 20), (80, 44)], 1.6, rgb("5a4a3a"))
    straw, band = rgb("f4cf5a"), rgb("d8262c")
    crown = c.shape(curve([(40, 74), (42, 46), (64, 38), (86, 46), (88, 74)]) + [(88, 78), (40, 78)], straw)
    crown.paint([(30, 60), (98, 60), (98, 74), (30, 74)], band, smooth=False)
    crown.ink(4)
    brim = c.shape(curve([(10, 80), (40, 70), (64, 68), (88, 70), (118, 80), (100, 94), (64, 98), (28, 94)]), straw)
    brim.cel(dark(straw), 6)
    for t in range(6):
        brim.line([(20 + t * 18, 84), (24 + t * 18, 92)], 1.6, dark(straw, .8))
    brim.ink(4)
    return c.done()


def mikan(w, h):
    c = framed(rgb("e8f6ff"), rgb("9cc8e0"))
    c.stroke([(0, 30), (40, 34), (80, 26), (128, 36)], 6, rgb("6a4a2a"))
    leaf = rgb("3fa84a")
    for x, y, a in ((24, 28, -1), (58, 40, 1), (96, 26, -1), (110, 40, 1)):
        c.shape(curve([(x, y), (x + 10 * a, y + 6), (x + 20 * a, y + 4), (x + 10 * a, y - 4)]), leaf).ink(2.5)
    orange = rgb("ff9a2a")
    for x, y, r in ((40, 70, 22), (82, 62, 20), (66, 98, 18)):
        c.stroke([(x, y - r), (x + 2, y - r - 14)], 2.4, rgb("6a4a2a"))
        f = c.shape(disc(x, y, r, 32), orange)
        f.cel(rgb("d86a10"), r * .3).gloss(x - r * .45, y - r * .35, r * .35, -.9, r * .14)
        f.ink(3.5)
    return c.done()


def marine_gull(w, h):
    c = framed(WHITE, rgb("2f6fc0"))
    blue = rgb("2f6fc0")
    for sg in (-1, 1):
        c.shape(curve([(64, 52), (64 + sg * 14, 36), (64 + sg * 36, 28), (64 + sg * 54, 34), (64 + sg * 42, 44), (64 + sg * 50, 52),
                       (64 + sg * 32, 56), (64 + sg * 36, 64), (64 + sg * 16, 62)]), blue).ink(3)
    c.shape(curve([(56, 52), (64, 34), (72, 52), (68, 70), (60, 70)]), blue).ink(3)
    c.text("MARINE", 64, 92, 16, blue, font=oc.SANS, w=96)
    return c.done()


ICONS = {  # painting -> (title, drawing)
    "alban": ("The Straw Hat Jolly Roger", straw_hat_flag),
    "aztec": ("Gomu Gomu no Mi", gomu_fruit),
    "aztec2": ("Den Den Mushi", den_den_mushi),
    "bomb": ("Log Pose", log_pose),
    "kebab": ("Meat!", meat),
    "meditative": ("The Straw Hat", straw_hat),
    "plant": ("Nami's Mikan", mikan),
    "wasteland": ("Marine Emblem", marine_gull),
}


# ---------------------------------------------------------------- ships

SHIPS = {  # kind -> hull, hull shadow, rail, sail, sail mark
    "merry": (rgb("c8955a"), rgb("94663a"), rgb("f3efe4"), rgb("f6f2e6"), "roger"),
    "sunny": (rgb("b8743c"), rgb("80502a"), rgb("f2c230"), rgb("f6f2e6"), "roger"),
    "marine": (rgb("e8eef4"), rgb("a8b8c8"), rgb("2f6fc0"), rgb("f6f2e6"), "marine"),
    "moby": (rgb("f0f0f0"), rgb("b8b8c0"), rgb("c0272d"), rgb("f6f2e6"), "whitebeard"),
}


def mark(c, kind, x, y, s):
    if kind == "roger":
        c.shape(disc(x, y, s * .5, 24), INK)
        oc.jolly_roger(c, x, y + s * .04, s * .62, col=WHITE, back=INK, ink=False)
    elif kind == "marine":
        c.text("MARINE", x, y, s * .26, rgb("2f6fc0"), font=oc.SANS, w=s * 1.1)
    else:
        c.shape(disc(x, y, s * .5, 24), INK)
        c.shape(disc(x, y - s * .04, s * .2, 16), WHITE)
        c.stroke([(x - s * .36, y - s * .1), (x - s * .1, y + s * .1), (x, y + s * .06), (x + s * .1, y + s * .1), (x + s * .36, y - s * .1)], s * .06, WHITE)


def figurehead(c, kind, x, y, s, d):
    if kind == "merry":
        head = c.shape(disc(x, y, s * .06, 20), WHITE)
        head.paint(disc(x + d * s * .03, y + s * .015, s * .025, 12), rgb("f0e0d0"), smooth=False)
        head.ink(max(1.5, s * .01))
        for k in (-1, 1):
            c.stroke([(x - d * s * .02, y - s * .03 * k), (x - d * s * .06, y - s * .05 * k), (x - d * s * .07, y - s * .01 * k)], max(1.5, s * .014), rgb("a07a40"))
        c.shape(disc(x + d * s * .02, y - s * .015, s * .008, 8), INK)
    elif kind == "sunny":
        for i in range(14):
            a = i * math.tau / 14
            c.shape(disc(x + math.cos(a) * s * .07, y + math.sin(a) * s * .07, s * .035, 12), rgb("f2a020")).ink(max(1, s * .006))
        f = c.shape(disc(x, y, s * .065, 20), rgb("f8d25a"))
        f.ink(max(1.5, s * .01))
        for k in (-1, 1):
            c.shape(disc(x + k * s * .022, y - s * .01, s * .008, 8), INK)
        c.stroke([(x - s * .02, y + s * .025), (x, y + s * .035), (x + s * .02, y + s * .025)], max(1, s * .008))
    elif kind == "marine":
        c.shape(disc(x, y, s * .05, 18), rgb("e8e8f0")).ink(max(1.5, s * .01))
        c.shape(disc(x + d * s * .035, y + s * .01, s * .014, 8), INK)
        c.shape(curve([(x - d * s * .02, y - s * .04), (x - d * s * .05, y - s * .01), (x - d * s * .03, y + s * .03)]), rgb("c8c8d0")).ink(max(1, s * .008))


def ship(c, x, y, s, kind="merry", d=1, masts=None, fit=True):
    """A ship sailing toward d (1 = right), waterline y, s long, centre x. With fit, s shrinks until the
    flag top clears the frame (hull, tallest mast and flag stand about .9 s above the waterline)."""
    if fit:
        s = min(s, (y - c.h * .04) / .9)
    hull, lo, rail, sail, sm = SHIPS[kind]
    bow, stern = x + d * s / 2, x - d * s / 2
    hh = s * .16
    if kind == "moby":  # the whale is the hull
        body = c.shape(curve([(stern, y - hh * 1.2), (x, y - hh * 1.35), (bow - d * s * .08, y - hh * 1.3), (bow, y - hh * .6), (bow - d * s * .02, y + hh * .2),
                              (x, y + hh * .35), (stern, y + hh * .2)]), hull)
        body.paint([(stern - s, y - hh * .2), (bow + s, y - hh * .2), (bow + s, y + s), (stern - s, y + s)], lo, smooth=False)
        body.paint(disc(bow - d * s * .1, y - hh * .75, s * .018, 12), INK, smooth=False)
        body.line([(bow - d * s * .02, y - hh * .25), (bow - d * s * .14, y - hh * .1)], max(1.5, s * .01))
        body.ink(max(2, s * .012))
    else:
        body = c.shape(curve([(stern - d * s * .04, y - hh * 1.4), (stern + d * s * .1, y - hh * .9), (x, y - hh * .85), (bow - d * s * .1, y - hh * .9),
                              (bow + d * s * .02, y - hh * 1.5), (bow - d * s * .04, y + hh * .1), (x, y + hh * .4), (stern + d * s * .02, y + hh * .2)]), hull)
        body.paint([(stern - s, y - hh * .35), (bow + s, y - hh * .35), (bow + s, y + s), (stern - s, y + s)], lo, smooth=False)
        body.line([(stern + d * s * .06, y - hh * .85), (x, y - hh * .78), (bow - d * s * .08, y - hh * .85)], max(2, s * .018), rail, taper=False)
        for t in (-.2, 0, .2):
            body.paint(disc(x + d * s * t, y - hh * .5, s * .014, 10), dark(lo, .7), smooth=False)
        body.ink(max(2, s * .012))
        figurehead(c, kind, bow + d * s * .02, y - hh * 1.55, s, d)
    masts = masts or ([(-.08, 1.0)] if kind == "merry" else [(-.18, .85), (.12, 1.0)] if kind != "moby" else [(-.15, .9), (.12, 1.05)])
    top_y = y - hh * (1.3 if kind == "moby" else .85)
    for i, (t, hgt) in enumerate(masts):
        mx = x + d * s * t
        my = top_y - s * .62 * hgt
        c.shape([(mx - s * .008, top_y), (mx - s * .006, my), (mx + s * .006, my), (mx + s * .008, top_y)], rgb("8a5a30")).ink(max(1, s * .006))
        sw, sh = s * .3 * hgt, s * .34 * hgt
        sy0, sy1 = my + s * .06, my + s * .06 + sh
        sl = c.shape(curve([(mx - sw / 2, sy0), (mx, sy0 + sh * .06), (mx + sw / 2, sy0), (mx + sw / 2 + d * sw * .12, (sy0 + sy1) / 2),
                            (mx + sw / 2, sy1), (mx, sy1 - sh * .04), (mx - sw / 2, sy1), (mx - sw / 2 + d * sw * .12, (sy0 + sy1) / 2)]), sail)
        sl.cel(rgb("d8d4c8"), s * .02).ink(max(1.5, s * .01))
        if i == len(masts) - 1 or kind == "merry":
            mark(c, sm, mx + d * sw * .04, (sy0 + sy1) / 2, sh * .62)
        c.shape([(mx, my), (mx, my - s * .07), (mx - d * s * .09, my - s * .05)], INK if sm != "marine" else rgb("2f6fc0")).ink(max(1, s * .005))


def scene(w, h, bands=oc.SKY, horizon=.62, seacols=oc.SEA, seed="s"):
    c = Canvas(w, h)
    sky(c, h * horizon, bands)
    sea(c, h * horizon, seacols, seed=seed)
    return c


# ---------------------------------------------------------------- scenes

def going_merry(w, h):
    c = scene(w, h, seed="merry")
    cloud(c, w * .2, h * .22, h * .1)
    cloud(c, w * .78, h * .3, h * .08)
    ship(c, w * .5, h * .74, w * .52, "merry")
    return c.done()


def laboon(w, h):
    c = scene(w, h, oc.DUSK, .6, oc.SEA_DUSK, seed="laboon")
    sun(c, w * .2, h * .52, h * .18, rgb("fff0b0"))
    c.rect(0, h * .6, w, h, oc.SEA_DUSK[0])
    whale, lo = rgb("5a6a8a"), rgb("3a4664")
    body = c.shape(curve([(w * .3, h * .7), (w * .38, h * .38), (w * .62, h * .3), (w * .92, h * .42), (w * 1.02, h * .62), (w * .9, h * .78), (w * .4, h * .8)]), whale)
    body.paint([(0, h * .6), (w, h * .6), (w, h), (0, h)], lo, smooth=False)
    body.paint(disc(w * .82, h * .5, h * .03, 10), INK, smooth=False)
    for i in range(4):
        body.line([(w * (.5 + i * .05), h * .34), (w * (.52 + i * .05), h * .45)], 2, rgb("8a8aa8"))
    body.ink(3)
    c.shape(disc(w * .62, h * .4, h * .07, 20), INK)  # the Jolly Roger Luffy painted on him
    oc.jolly_roger(c, w * .62, h * .41, h * .1, col=WHITE, back=INK, ink=False, hat=False)
    c.shape([(w * .08, h * .62), (w * .11, h * .3), (w * .14, h * .62)], rgb("f3efe4")).ink(2)
    c.rect(w * .095, h * .27, w * .125, h * .31, rgb("d8262c"))
    sea(c, h * .78, oc.SEA_DUSK, seed="laboon2", crest=True)
    return c.done()


def puffing_tom(w, h):
    c = scene(w, h, seed="tom", horizon=.58)
    cloud(c, w * .8, h * .2, h * .09)
    c.rect(0, h * .78, w, h * .8, rgb("6a5a4a"))
    for x in range(0, w, 10):
        c.rect(x, h * .76, x + 4, h * .82, rgb("8a6a4a"))
    eng = rgb("3a3a46")
    c.shape([(w * .28, h * .76), (w * .28, h * .48), (w * .62, h * .48), (w * .62, h * .76)], rgb("2f6fc0")).cel(rgb("1f4f90"), 4).ink(2.5)
    c.shape([(w * .62, h * .76), (w * .62, h * .4), (w * .74, h * .4), (w * .74, h * .76)], eng).ink(2.5)
    c.shape(curve([(w * .44, h * .48), (w * .42, h * .3), (w * .5, h * .3), (w * .48, h * .48)]), eng).ink(2.5)
    for x in (.34, .48, .66):
        wheel = c.shape(disc(w * x, h * .76, h * .08, 20), rgb("c0272d"))
        wheel.line([(w * x - h * .08, h * .76), (w * x + h * .08, h * .76)], 1.6).ink(2)
    for i, (x, y, r) in enumerate(((.47, .24, .06), (.4, .14, .08), (.3, .1, .09))):
        c.shape(disc(w * x, h * y, h * r, 16), rgb("eeeeee")).ink(2)
    c.shape(disc(w * .7, h * .5, h * .045, 14), rgb("fff0a0")).ink(2)
    return c.done()


def marine_ship(w, h):
    c = scene(w, h, seed="marineship")
    cloud(c, w * .15, h * .2, h * .08)
    ship(c, w * .5, h * .74, w * .55, "marine", d=-1)
    return c.done()


def sea_king(w, h):
    c = scene(w, h, horizon=.5, seed="seaking")
    king, belly = rgb("5aa05a"), rgb("e8d89a")
    neckp = [(w * .5, h * 1.1), (w * .55, h * .7), (w * .62, h * .45), (w * .7, h * .32)]
    c.shape(ribbon(neckp, lambda t: h * (.16 - .06 * t)), king).cel(dark(king), 5).ink(3)
    head = c.shape(curve([(w * .58, h * .3), (w * .68, h * .14), (w * .86, h * .16), (w * .96, h * .28), (w * .88, h * .34), (w * .78, h * .3),
                          (w * .9, h * .42), (w * .74, h * .46), (w * .62, h * .42)]), king)
    head.paint([(w * .76, h * .3), (w * .96, h * .28), (w * .9, h * .42), (w * .74, h * .46)], rgb("8a1f22"), smooth=False)
    for i in range(5):
        head.paint([(w * (.78 + i * .03), h * .3), (w * (.79 + i * .03), h * .35), (w * (.8 + i * .03), h * .3)], WHITE, smooth=False)
    head.paint(disc(w * .74, h * .2, h * .035, 12), rgb("f2c230"), smooth=False)
    head.paint(disc(w * .745, h * .2, h * .014, 8), INK, smooth=False)
    head.ink(3)
    for i in range(4):
        c.shape([(w * (.6 + i * .025), h * (.48 + i * .08)), (w * (.56 + i * .025), h * (.46 + i * .08)), (w * (.57 + i * .025), h * (.52 + i * .08))], rgb("3a7a3a")).ink(1.6)
    ship(c, w * .2, h * .74, w * .2, "merry")
    return c.done()


def moby_dick(w, h):
    c = scene(w, h, seed="moby")
    cloud(c, w * .12, h * .2, h * .08)
    cloud(c, w * .85, h * .16, h * .1)
    ship(c, w * .5, h * .78, w * .62, "moby")
    return c.done()


def water_seven(w, h):
    c = scene(w, h, horizon=.7, seed="w7")
    cloud(c, w * .1, h * .2, h * .08)
    r = random.Random("w7")
    stone, roof = rgb("e8dcc0"), rgb("c86a4a")
    c.shape(curve([(w * .3, h * .7), (w * .38, h * .32), (w * .5, h * .12), (w * .62, h * .32), (w * .7, h * .7)]), rgb("d8ccb0")).ink(3)
    for i in range(36):
        x = r.uniform(.3, .7)
        top = h * (.7 - (1 - abs(x - .5) / .2) * .5 * r.uniform(.6, 1))
        bw = w * r.uniform(.025, .045)
        bx = w * x
        c.shape([(bx - bw / 2, h * .7), (bx - bw / 2, top), (bx + bw / 2, top), (bx + bw / 2, h * .7)], stone).ink(1.6)
        c.shape([(bx - bw * .6, top), (bx, top - bw * .5), (bx + bw * .6, top)], roof).ink(1.6)
        c.rect(bx - bw * .15, top + bw * .4, bx + bw * .15, top + bw * .8, rgb("6a9ad0"))
    c.shape([(w * .48, h * .7), (w * .49, h * .02), (w * .51, h * .02), (w * .52, h * .7)], rgb("f3efe4")).ink(2)
    for x in (.36, .64):  # the fountain water falling
        c.stroke([(w * x, h * .4), (w * (x + (.06 if x > .5 else -.06)), h * .55), (w * (x + (.08 if x > .5 else -.08)), h * .7)], 4, rgb("bfe8ff"))
    return c.done()


def treasure_island(w, h):
    c = scene(w, h, horizon=.55, seed="treasure")
    cloud(c, w * .75, h * .18, h * .08)
    oc.island(c, w * .5, h * .82, w * .6, h * .4)
    for x, s in ((.38, h * .38), (.6, h * .32)):
        oc.palm(c, w * x, h * .7, s, lean=.3 if x < .5 else -.3)
    c.stroke([(w * .47, h * .72), (w * .53, h * .78)], 5, rgb("d8262c"), taper=False)
    c.stroke([(w * .53, h * .72), (w * .47, h * .78)], 5, rgb("d8262c"), taper=False)
    ship(c, w * .14, h * .76, w * .16, "merry")
    return c.done()


def marine_fleet(w, h):
    c = scene(w, h, (rgb("b8c4cc"), rgb("c8d2d8"), rgb("d8e0e4")), .62, (rgb("7a8a98"), rgb("5a6a78"), rgb("c8d4dc")), seed="fleet")
    for x, s, sh in ((.22, .22, .55), (.5, .3, .35), (.8, .22, .55)):
        ship(c, w * x, h * .74, w * s, "marine", d=-1)
    mist = Canvas(w, h)
    for i, y in enumerate((.5, .66, .82)):
        oc.wave_band(mist, h * y, (230, 236, 240, 255), amp=h * .02, period=w * .25, phase=i * .3, fill_to=h * (y + .07))
    c.im.alpha_composite(Image.blend(Image.new("RGBA", mist.im.size, (0, 0, 0, 0)), mist.im, .7))
    return c.done()


def reverse_mountain(w, h):
    c = scene(w, h, horizon=.78, seed="reverse")
    rock, lo, snow = rgb("8a6a52"), rgb("6a4e3c"), rgb("f3efe4")
    m = c.shape(curve([(w * .1, h * .8), (w * .3, h * .3), (w * .5, h * .05), (w * .7, h * .3), (w * .9, h * .8)]) + [(w * .9, h * .82), (w * .1, h * .82)], rock)
    m.paint([(w * .5, 0), (w, 0), (w, h), (w * .5, h)], lo, smooth=False)
    m.paint(curve([(w * .42, h * .16), (w * .5, h * .04), (w * .58, h * .16), (w * .5, h * .2)]), snow)
    m.ink(3.5)
    ch = c.shape([(w * .47, h * .8), (w * .49, h * .1), (w * .51, h * .1), (w * .53, h * .8)], rgb("4fa8e8"))
    for y in range(int(h * .15), int(h * .8), 14):
        ch.line([(w * .48, y + 6), (w * .5, y), (w * .52, y + 6)], 1.8, WHITE)
    ch.ink(2.5)
    ship(c, w * .5, h * .55, w * .08, "merry", d=1)
    cloud(c, w * .2, h * .18, h * .07)
    cloud(c, w * .82, h * .26, h * .07)
    return c.done()


def wano(w, h):
    c = Canvas(w, h)
    sky(c, h * .7, (rgb("ff9a7a"), rgb("ffbf8a"), rgb("ffe0b0")))
    sun(c, w * .72, h * .3, h * .12, rgb("fff3c0"))
    m = c.shape([(w * .05, h * .72), (w * .36, h * .2), (w * .44, h * .2), (w * .75, h * .72)], rgb("7a6a9a"))
    m.paint([(w * .3, h * .3), (w * .36, h * .2), (w * .44, h * .2), (w * .5, h * .3), (w * .44, h * .34), (w * .4, h * .3), (w * .35, h * .34)], WHITE, smooth=False)
    m.ink(3)
    c.rect(0, h * .7, w, h, rgb("6aa05a"))
    red = rgb("d8262c")
    c.rect(w * .58, h * .44, w * .6, h * .86, red)
    c.rect(w * .78, h * .44, w * .8, h * .86, red)
    c.shape(curve([(w * .54, h * .44), (w * .69, h * .4), (w * .84, h * .44), (w * .84, h * .47), (w * .54, h * .47)]), INK)
    c.rect(w * .56, h * .5, w * .82, h * .53, red)
    for x, y in ((.12, .74), (.3, .8), (.92, .76)):
        tree = c.shape(disc(w * x, h * y - h * .08, h * .09, 18), rgb("f8b8d0"))
        tree.cel(rgb("e890b0"), 5).ink(2.5)
        c.rect(w * x - 3, h * y - h * .02, w * x + 3, h * y + h * .06, rgb("6a4a2a"))
    r = random.Random("wano")
    for _ in range(40):
        c.shape(disc(r.uniform(0, w), r.uniform(0, h), 2.4, 6), rgb("ffd0e0"))
    return c.done()


def thriller_bark(w, h):
    c = scene(w, h, oc.NIGHT, .7, oc.SEA_NIGHT, seed="thriller")
    sun(c, w * .7, h * .28, h * .16, rgb("f8f0c8"))
    isle = rgb("2a2438")
    c.shape(curve([(w * .1, h * .74), (w * .2, h * .5), (w * .4, h * .44), (w * .6, h * .46), (w * .82, h * .56), (w * .92, h * .74)]) + [(w * .92, h * .76), (w * .1, h * .76)], isle).ink(3)
    c.shape([(w * .42, h * .46), (w * .42, h * .24), (w * .46, h * .18), (w * .5, h * .24), (w * .5, h * .46)], rgb("3a3048")).ink(2.5)
    c.shape([(w * .52, h * .46), (w * .52, h * .3), (w * .56, h * .26), (w * .6, h * .3), (w * .6, h * .46)], rgb("3a3048")).ink(2.5)
    for x, y in ((.45, .3), (.56, .36), (.47, .38)):
        c.rect(w * x - 3, h * y - 4, w * x + 3, h * y + 4, rgb("f2c230"))
    for x in (.22, .3, .7, .78):
        c.stroke([(w * x, h * .6), (w * x - 6, h * .44), (w * x + 4, h * .38), (w * x - 2, h * .3)], 4, rgb("1a1626"))
    for x, y in ((.2, .2), (.3, .26), (.86, .4)):
        c.shape([(w * x - 10, h * y), (w * x - 4, h * y - 4), (w * x, h * y + 1), (w * x + 4, h * y - 4), (w * x + 10, h * y), (w * x, h * y + 4)], INK)
    return c.done()


def drum_island(w, h):
    c = Canvas(w, h)
    sky(c, h, (rgb("2c3766"), rgb("434f86"), rgb("6a6aa8")))
    snow, rock = rgb("f3f6ff"), rgb("8a8aa8")
    for x, top, bw in ((.25, .42, .16), (.7, .28, .2), (.48, .56, .14)):
        cyl = c.shape([(w * (x - bw), h), (w * (x - bw), h * top), (w * (x + bw), h * top), (w * (x + bw), h)], rock)
        cyl.paint([(w * x, 0), (w, 0), (w, h), (w * x, h)], dark(rock), smooth=False)
        cyl.ink(3)
        c.shape(curve([(w * (x - bw - .02), h * top), (w * x, h * (top - .04)), (w * (x + bw + .02), h * top), (w * x, h * (top + .03))]), snow).ink(3)
    r = random.Random("drum")
    pink = rgb("ff9ac8")
    for _ in range(90):  # Hiluluk's pink snow
        c.shape(disc(r.uniform(0, w), r.uniform(0, h * .6), r.uniform(2, 5), 8), pink)
    c.rect(0, h * .9, w, h, snow)
    return c.done()


def sabaody(w, h):
    c = Canvas(w, h, bg=rgb("bfe8b0"))
    sky(c, h * .5, (rgb("bfe8ff"), rgb("d8f2ff"), rgb("e8f8ff")))
    trunk = rgb("8a6a4a")
    for x, s in ((.22, .16), (.72, .2)):
        c.shape([(w * (x - s / 2), h), (w * (x - s / 3), h * .2), (w * (x + s / 3), h * .2), (w * (x + s / 2), h)], trunk).cel(dark(trunk), 6).ink(3)
        c.shape(disc(w * x, h * .18, w * s * 1.1, 24), rgb("4fa84a")).cel(rgb("3a8a3a"), 8).ink(3)
        for k in (-1, 1):
            c.stroke([(w * x, h * .82), (w * (x + k * s * .7), h * .92), (w * (x + k * s), h)], 8, trunk)
    c.text("41", w * .72, h * .62, h * .06, WHITE, font=oc.SANS)
    r = random.Random("sabaody")
    for _ in range(14):  # the resin bubbles
        x, y, rr = r.uniform(.05, .95) * w, r.uniform(.2, .9) * h, r.uniform(.03, .07) * w
        b = c.shape(disc(x, y, rr, 28), (220, 240, 255, 255))
        b.paint(disc(x, y, rr * .86, 28), (235, 248, 255, 255), smooth=False)
        b.gloss(x - rr * .4, y - rr * .4, rr * .4, -.9, rr * .12)
        b.ink(2, rgb("8ab8d8"))
    return c.done()


def thousand_sunny(w, h):
    c = scene(w, h, seed="sunny", horizon=.6)
    cloud(c, w * .2, h * .2, h * .07)
    ship(c, w * .45, h * .78, w * .8, "sunny")
    return c.done()


def news_coo(w, h):
    c = Canvas(w, h)
    sky(c, h, oc.SKY)
    cloud(c, w * .2, h * .78, h * .08)
    cloud(c, w * .82, h * .2, h * .07)
    gull, grey = WHITE, rgb("c8ccd4")
    for k in (-1, 1):
        c.shape(curve([(w * .5, h * .5), (w * (.5 + k * .14), h * .36), (w * (.5 + k * .4), h * .32), (w * (.5 + k * .3), h * .44), (w * (.5 + k * .12), h * .54)]), grey).ink(3)
    body = c.shape(curve([(w * .4, h * .52), (w * .5, h * .4), (w * .62, h * .46), (w * .6, h * .62), (w * .46, h * .64)]), gull)
    body.ink(3)
    c.shape([(w * .6, h * .44), (w * .7, h * .47), (w * .6, h * .5)], rgb("f2b632")).ink(2)
    c.shape(disc(w * .56, h * .44, h * .015, 8), INK)
    c.shape(curve([(w * .5, h * .4), (w * .56, h * .35), (w * .62, h * .4)]) + [(w * .62, h * .42), (w * .5, h * .42)], rgb("2f6fc0")).ink(2.5)
    bag = c.shape([(w * .44, h * .58), (w * .56, h * .58), (w * .55, h * .72), (w * .45, h * .72)], rgb("a8743c"))
    bag.ink(2.5)
    c.rect(w * .46, h * .6, w * .54, h * .64, rgb("f3efe4"))
    return c.done()


def karoo(w, h):
    c = Canvas(w, h)
    sky(c, h * .6, (rgb("ffd98a"), rgb("ffe6a8"), rgb("fff2cc")))
    c.rect(0, h * .6, w, h, rgb("e8c47a"))
    c.shape(curve([(0, h * .66), (w * .3, h * .58), (w * .6, h * .66), (w, h * .6)]) + [(w, h), (0, h)], rgb("dcb468")).ink(2.5)
    duck, lo = rgb("f8d84a"), rgb("d8b030")
    body = c.shape(curve([(w * .3, h * .62), (w * .36, h * .44), (w * .56, h * .42), (w * .66, h * .56), (w * .56, h * .7), (w * .38, h * .72)]), duck)
    body.cel(lo, 8).ink(3.5)
    neckp = c.shape(ribbon([(w * .55, h * .48), (w * .6, h * .34), (w * .62, h * .24)], h * .05), duck)
    neckp.ink(3)
    head = c.shape(disc(w * .63, h * .22, h * .08, 20), duck)
    head.ink(3.5)
    c.shape(curve([(w * .68, h * .2), (w * .78, h * .22), (w * .78, h * .26), (w * .68, h * .26)]), rgb("f29a2a")).ink(2.5)
    c.shape(disc(w * .64, h * .2, h * .014, 8), INK)
    c.stroke([(w * .6, h * .14), (w * .58, h * .07), (w * .62, h * .1)], 3)
    for x in (.42, .52):
        c.stroke([(w * x, h * .7), (w * (x - .02), h * .82), (w * (x + .03), h * .84)], 5, rgb("f29a2a"))
    for i in range(3):
        c.stroke([(w * (.12 + i * .04), h * (.5 + i * .06)), (w * (.24 + i * .04), h * (.5 + i * .06))], 2.4, rgb("c8a060"))
    return c.done()


def mikan_grove(w, h):
    c = scene(w, h, horizon=.42, seed="cocoyasi")
    c.rect(0, h * .5, w, h, rgb("7ac05a"))
    c.shape(curve([(0, h * .52), (w * .4, h * .48), (w, h * .54)]) + [(w, h), (0, h)], rgb("6ab04a")).ink(2.5)
    house = c.shape([(w * .64, h * .6), (w * .64, h * .44), (w * .86, h * .44), (w * .86, h * .6)], rgb("f3efe4"))
    house.ink(2.5)
    c.shape([(w * .6, h * .45), (w * .75, h * .34), (w * .9, h * .45)], rgb("c86a4a")).ink(2.5)
    for row, y in enumerate((.62, .78, .94)):
        for i in range(4):
            x = .12 + i * .24 + (row % 2) * .08
            c.rect(w * x - 3, h * y - h * .02, w * x + 3, h * y + h * .04, rgb("6a4a2a"))
            t = c.shape(disc(w * x, h * y - h * .07, h * .075, 18), rgb("3fa84a"))
            t.cel(rgb("2f8a3a"), 5).ink(2.5)
            for dx, dy in ((-.025, -.09), (.02, -.06), (0, -.11)):
                c.shape(disc(w * (x + dx), h * (y + dy), h * .016, 8), rgb("ff9a2a")).ink(1.4)
    return c.done()


def baratie(w, h):
    c = scene(w, h, horizon=.56, seed="baratie")
    cloud(c, w * .2, h * .2, h * .07)
    fish = rgb("f3efe4")
    body = c.shape(curve([(w * .12, h * .62), (w * .22, h * .44), (w * .6, h * .4), (w * .86, h * .5), (w * .9, h * .66), (w * .5, h * .74), (w * .2, h * .72)]), fish)
    body.paint([(0, h * .62), (w, h * .62), (w, h), (0, h)], rgb("d8d0bc"), smooth=False)
    body.ink(3)
    c.shape([(w * .12, h * .62), (w * .02, h * .48), (w * .04, h * .7)], rgb("e8a040")).ink(2.5)  # tail
    c.shape(disc(w * .78, h * .52, h * .03, 12), INK)
    roof = rgb("d8262c")
    c.shape([(w * .3, h * .42), (w * .3, h * .26), (w * .68, h * .26), (w * .68, h * .42)], rgb("f0d8a8")).ink(2.5)
    c.shape([(w * .26, h * .27), (w * .49, h * .14), (w * .72, h * .27)], roof).ink(2.5)
    for x in (.36, .46, .56):
        c.rect(w * x, h * .3, w * x + w * .05, h * .37, rgb("6a9ad0"))
    c.text("BARATIE", w * .49, h * .22, h * .035, WHITE, font=oc.SANS)
    return c.done()


def alabasta(w, h):
    c = Canvas(w, h)
    sky(c, h * .62, (rgb("ffc86a"), rgb("ffd98a"), rgb("ffe8b0")))
    sun(c, w * .2, h * .2, h * .08, rgb("fff6d0"))
    sand, lo = rgb("e8c47a"), rgb("c8a05a")
    c.rect(0, h * .6, w, h, sand)
    stone = rgb("f0e2c4")
    c.shape([(w * .42, h * .62), (w * .42, h * .36), (w * .78, h * .36), (w * .78, h * .62)], stone).cel(rgb("d8c8a4"), 5).ink(3)
    for x, r in ((.5, .07), (.6, .1), (.7, .07)):
        c.shape(curve([(w * (x - r), h * .37), (w * x, h * (.37 - r * 1.8)), (w * (x + r), h * .37)]), rgb("f2c230")).ink(2.5)
    for x in (.46, .74):
        c.shape([(w * (x - .015), h * .36), (w * (x - .01), h * .18), (w * (x + .01), h * .18), (w * (x + .015), h * .36)], stone).ink(2)
    for i in range(3):
        c.shape(curve([(w * (-.1 + i * .4), h), (w * (.1 + i * .4), h * (.72 + .04 * i)), (w * (.4 + i * .4), h)]), lo if i % 2 else sand).ink(2.5)
    return c.done()


def dugong(w, h):
    c = scene(w, h, horizon=.5, seed="dugong")
    c.rect(0, h * .66, w, h, rgb("f0dca0"))
    body, belly = rgb("e8b8a8"), rgb("f8dcd0")
    b = c.shape(curve([(w * .3, h * .9), (w * .32, h * .5), (w * .5, h * .34), (w * .68, h * .5), (w * .7, h * .9)]), body)
    b.paint(curve([(w * .42, h * .9), (w * .44, h * .56), (w * .56, h * .56), (w * .58, h * .9)]), belly)
    b.ink(3.5)
    shell = c.shape(curve([(w * .36, h * .44), (w * .5, h * .28), (w * .64, h * .44), (w * .5, h * .5)]), rgb("c8955a"))
    shell.line([(w * .44, h * .34), (w * .5, h * .44), (w * .56, h * .34)], 2, rgb("94663a")).ink(3)
    for k in (-1, 1):  # flippers up, ready to fight
        c.shape(ribbon([(w * (.5 + k * .17), h * .56), (w * (.5 + k * .26), h * .44), (w * (.5 + k * .28), h * .36)], h * .035), body).ink(2.6)
    head = c.shape(curve([(w * .4, h * .3), (w * .42, h * .18), (w * .5, h * .14), (w * .58, h * .18), (w * .6, h * .3), (w * .5, h * .34)]), body)
    head.paint(curve([(w * .44, h * .3), (w * .5, h * .24), (w * .56, h * .3), (w * .5, h * .34)]), belly)
    head.ink(3.5)
    for k in (-1, 1):
        c.shape(disc(w * .5 + k * h * .045, h * .21, h * .013, 8), INK)
        c.stroke([(w * .5 + k * h * .02, h * .17), (w * .5 + k * h * .07, h * .19)], 3)  # fighting brows
        for j in (-1, 1):
            c.stroke([(w * .5 + k * h * .04, h * (.29 + j * .01)), (w * .5 + k * h * .11, h * (.28 + j * .025))], 1.6)
    c.shape(disc(w * .5, h * .27, h * .014, 8), rgb("7a4a4a"))
    c.stroke([(w * .48, h * .3), (w * .5, h * .31), (w * .52, h * .3)], 2.2)
    return c.done()


def onigashima(w, h):
    c = scene(w, h, (rgb("5a1a2a"), rgb("8a2a3a"), rgb("b84a4a")), .72, oc.SEA_NIGHT, seed="oni")
    isle = rgb("3a2a30")
    sk = c.shape(curve([(w * .5, h * .4), (w * .66, h * .46), (w * .7, h * .72), (w * .3, h * .72), (w * .34, h * .46)]), isle)
    for k in (-1, 1):
        sk.paint(disc(w * .5 + k * w * .07, h * .53, h * .05, 16), rgb("14101a"), smooth=False)
        sk.paint(disc(w * .5 + k * w * .07, h * .54, h * .015, 8), rgb("f2a030"), smooth=False)
    sk.paint([(w * .5, h * .58), (w * .48, h * .63), (w * .52, h * .63)], rgb("14101a"), smooth=False)
    for i in range(5):
        sk.paint([(w * (.43 + i * .03), h * .66), (w * (.445 + i * .03), h * .7), (w * (.46 + i * .03), h * .66)], rgb("e8e2d0"), smooth=False)
    sk.ink(3)
    for k in (-1, 1):
        c.shape(curve([(w * .5 + k * w * .1, h * .44), (w * .5 + k * w * .18, h * .3), (w * .5 + k * w * .2, h * .22), (w * .5 + k * w * .15, h * .32), (w * .5 + k * w * .06, h * .42)]), rgb("e8e2d0")).ink(2.5)
    blue, belly = rgb("3f7ad8"), rgb("a8c8f0")
    pts = [(w * .05, h * .3), (w * .25, h * .12), (w * .5, h * .2), (w * .75, h * .08), (w * .9, h * .18)]
    c.shape(ribbon(pts, lambda t: h * (.03 + .04 * math.sin(math.pi * t))), blue).cel(dark(blue), 4).ink(3)
    hd = c.shape(curve([(w * .86, h * .14), (w * .96, h * .12), (w * 1.0, h * .2), (w * .9, h * .24)]), blue)
    hd.paint(disc(w * .93, h * .16, h * .012, 8), rgb("f2c230"), smooth=False).ink(3)
    c.stroke([(w * .9, h * .12), (w * .86, h * .04)], 3, rgb("e8e2d0"))
    c.stroke([(w * .94, h * .12), (w * .96, h * .03)], 3, rgb("e8e2d0"))
    return c.done()


def little_garden(w, h):
    c = Canvas(w, h)
    sky(c, h * .6, oc.SKY)
    c.shape([(w * .55, h * .6), (w * .7, h * .26), (w * .78, h * .26), (w * .95, h * .6)], rgb("8a6a52")).ink(3)
    for i in range(4):
        c.shape(disc(w * (.72 + i * .03), h * (.2 - i * .04), h * (.04 + i * .01), 12), rgb("c8c8c8")).ink(2)
    c.rect(0, h * .6, w, h, rgb("4f9a3f"))
    dino = rgb("8ab86a")
    c.shape(ribbon([(w * .3, h * .9), (w * .32, h * .5), (w * .4, h * .26), (w * .48, h * .2)], lambda t: h * (.1 - .07 * t)), dino).cel(dark(dino), 5).ink(3)
    c.shape(disc(w * .5, h * .2, h * .05, 16), dino).ink(3)
    c.shape(disc(w * .51, h * .19, h * .01, 8), INK)
    leaf = rgb("2f7a2f")
    for x in (.08, .18, .66, .86, .96):
        for k in range(5):
            a = -math.pi / 2 + (k - 2) * .5
            c.shape(ribbon([(w * x, h * .98), (w * x + math.cos(a) * h * .15, h * .98 + math.sin(a) * h * .25)], lambda t: h * .03 * math.sin(math.pi * t)), leaf).ink(2)
    return c.done()


def world_map(w, h):
    c = Canvas(w, h, bg=rgb("3f8fd8"))
    belt = rgb("2a6fb0")
    c.rect(0, h * .38, w, h * .62, belt)
    c.rect(0, h * .44, w, h * .56, rgb("8fd3ff"))
    red = rgb("c84a3a")
    c.shape(curve([(w * .46, 0), (w * .54, h * .2), (w * .5, h * .5), (w * .56, h * .8), (w * .52, h)], closed=False) + [(w * .6, h), (w * .62, h * .8), (w * .56, h * .5), (w * .6, h * .2), (w * .54, 0)], red).ink(3)
    r = random.Random("map")
    for _ in range(26):
        x, y = r.uniform(.05, .95) * w, r.uniform(.05, .95) * h
        if abs(x - w * .54) < w * .08 or (x < w * .5 and abs(y - h * .5) < h * .06):
            continue
        c.shape(disc(x, y, r.uniform(2, 5), 10), rgb("e9cf8a")).ink(1.4)
    c.shape(disc(w * .82, h * .82, h * .09, 24), rgb("f3efe4")).ink(2)
    c.shape([(w * .82, h * .72), (w * .84, h * .82), (w * .82, h * .92), (w * .8, h * .82)], rgb("d8262c")).ink(1.6)
    c.text("GRAND LINE", w * .25, h * .5, h * .05, rgb("1f4f90"), font=oc.SANS)
    return c.done()


def fishman_island(w, h):
    c = Canvas(w, h)
    sky(c, h, (rgb("0f3a6a"), rgb("1a5a8a"), rgb("2a7aa8")))
    dome = c.shape(disc(w * .5, h * .5, w * .32, 48), rgb("8fd8ff"))
    dome.paint(disc(w * .5, h * .5, w * .3, 48), rgb("bfeaff"), smooth=False)
    dome.paint([(0, h * .68), (w, h * .68), (w, h), (0, h)], rgb("e8d8a0"), smooth=False)
    for x, hh in ((.38, .3), (.5, .4), (.62, .26)):
        dome.paint([(w * (x - .04), h * .7), (w * (x - .03), h * (.7 - hh)), (w * (x + .03), h * (.7 - hh)), (w * (x + .04), h * .7)], rgb("f8b8d0"), smooth=False)
    dome.gloss(w * .32, h * .3, w * .08, -.9, w * .015)
    dome.ink(3, rgb("e8f8ff"))
    for x, col in ((.1, rgb("ff7a5a")), (.88, rgb("f2c230")), (.2, rgb("d870c0"))):
        c.shape(curve([(w * x, h), (w * (x - .03), h * .85), (w * (x + .02), h * .78), (w * (x + .05), h * .9)]), col).ink(2.5)
    r = random.Random("fish")
    for _ in range(6):
        x, y = r.uniform(.05, .95) * w, r.uniform(.05, .3) * h
        c.shape([(x, y), (x + 10, y - 5), (x + 14, y), (x + 10, y + 5)], rgb("f2c230")).ink(1.6)
    return c.done()


def skypiea(w, h):
    c = Canvas(w, h)
    sky(c, h, (rgb("6ab8f0"), rgb("8fd3ff"), rgb("bfe8ff")))
    for y, s in ((.72, .12), (.82, .14), (.92, .16)):
        for x in (.1, .4, .7, 1.0):
            cloud(c, w * x, h * y, h * s, ink=False)
    temple = rgb("f3efe4")
    c.shape([(w * .3, h * .62), (w * .34, h * .4), (w * .66, h * .4), (w * .7, h * .62)], rgb("e8d8a8")).ink(3)
    for x in (.38, .46, .54, .62):
        c.rect(w * x - 4, h * .42, w * x + 4, h * .6, temple)
    c.shape([(w * .32, h * .41), (w * .5, h * .28), (w * .68, h * .41)], rgb("c8955a")).ink(3)
    cloud(c, w * .5, h * .7, h * .16)
    return c.done()


def mera_fruit(w, h):
    c = Canvas(w, h, bg=rgb("3a1a1a"))
    for i, col in enumerate((rgb("c0272d"), rgb("f2782a"), rgb("f8c84a"))):
        r = 1 - i * .25
        c.shape(curve([(w * (.5 - .4 * r), h * .9), (w * (.3 - .05 * i), h * (.4 + .1 * i)), (w * .4, h * (.5 + .06 * i)), (w * .45, h * (.15 + .12 * i)),
                       (w * .55, h * (.45 + .06 * i)), (w * (.7 + .05 * i), h * (.3 + .1 * i)), (w * (.5 + .4 * r), h * .9)]), col)
    body = c.shape(curve([(w * .3, h * .58), (w * .36, h * .38), (w * .5, h * .32), (w * .64, h * .38), (w * .7, h * .58), (w * .6, h * .76), (w * .4, h * .76)]), rgb("f29a2a"))
    body.cel(rgb("c86a10"), 10)
    for cx, cy in ((.43, .5), (.57, .48), (.5, .64)):
        pts = [(w * cx + math.cos(t) * w * .05 * t / 9, h * cy + math.sin(t) * h * .05 * t / 9) for t in [i * .35 for i in range(28)]]
        body.line(pts, 3, rgb("8a3a10"), taper=False, smooth=False)
    body.ink(4)
    c.shape(ribbon([(w * .5, h * .33), (w * .53, h * .24)], 3), rgb("6a4a2a")).ink(2)
    return c.done()


def poneglyph(w, h):
    c = Canvas(w, h, bg=rgb("4a4038"))
    for y in range(0, h, 24):
        c.rect(0, y, w, y + 1.5, rgb("3a3028"))
    stone = c.shape([(w * .14, h * .12), (w * .86, h * .12), (w * .86, h * .9), (w * .14, h * .9)], rgb("b8423a"))
    stone.cel(rgb("8a2a26"), 8).rim(rgb("d86a5a"), 3)
    r = random.Random("poneglyph")
    for row in range(8):
        for col in range(6):
            x, y = w * (.2 + col * .1), h * (.18 + row * .088)
            pts = [(x + r.uniform(-6, 6), y + r.uniform(-6, 6)) for _ in range(3)]
            stone.line(pts, 2.2, rgb("5a1a18"), taper=False)
    stone.ink(4)
    return c.done()


def big_jolly_roger(w, h):
    c = Canvas(w, h)
    sky(c, h, oc.SKY)
    cloud(c, w * .2, h * .82, h * .06)
    c.shape([(w * .12, h), (w * .12, h * .06), (w * .15, h * .06), (w * .15, h)], rgb("8a5a30")).ink(3)
    flag = c.shape(curve([(w * .15, h * .1), (w * .5, h * .06), (w * .9, h * .12), (w * .88, h * .38), (w * .92, h * .62), (w * .55, h * .58), (w * .15, h * .62)]), INK)
    flag.ink(4, rgb("5a4a3a"))
    oc.jolly_roger(c, w * .53, h * .36, h * .36, col=WHITE, back=INK, ink=False)
    return c.done()


def merry_bow(w, h):
    c = scene(w, h, horizon=.66, seed="merrybow")
    cloud(c, w * .8, h * .18, h * .07)
    ship(c, w * .78, h * .86, w * 1.2, "merry", d=-1, fit=False)
    return c.done()


def golden_bell(w, h):
    c = Canvas(w, h)
    sky(c, h, (rgb("6ab8f0"), rgb("8fd3ff"), rgb("bfe8ff")))
    for x in (.1, .5, .9):
        cloud(c, w * x, h * .9, h * .14, ink=False)
    ruin = rgb("e8d8a8")
    for x, hh in ((.18, .34), (.82, .28)):
        c.shape([(w * (x - .04), h * .86), (w * (x - .035), h * (.86 - hh)), (w * (x + .035), h * (.86 - hh)), (w * (x + .04), h * .86)], ruin).ink(3)
    gold, lo = rgb("f2c230"), rgb("c8901a")
    bell = c.shape(curve([(w * .32, h * .72), (w * .36, h * .4), (w * .5, h * .24), (w * .64, h * .4), (w * .68, h * .72)]) + [(w * .72, h * .76), (w * .28, h * .76)], gold)
    bell.cel(lo, 12).gloss(w * .42, h * .36, w * .06, -1.2, w * .012)
    bell.line([(w * .34, h * .6), (w * .66, h * .6)], 3, lo)
    bell.ink(4.5)
    c.shape(disc(w * .5, h * .21, w * .03, 16), gold).ink(3)
    return c.done()


def marineford(w, h):
    c = scene(w, h, horizon=.66, seed="marineford")
    cloud(c, w * .16, h * .16, h * .06)
    wall = rgb("e8eef4")
    c.shape([(w * .2, h * .68), (w * .2, h * .3), (w * .8, h * .3), (w * .8, h * .68)], wall).cel(rgb("b8c4d0"), 8).ink(3.5)
    c.shape([(w * .34, h * .3), (w * .34, h * .14), (w * .66, h * .14), (w * .66, h * .3)], wall).ink(3)
    for x in (.26, .38, .5, .62, .74):
        c.rect(w * x - 6, h * .4, w * x + 6, h * .5, rgb("6a9ad0"))
    c.text("MARINE", w * .5, h * .22, h * .06, rgb("2f6fc0"), font=oc.SANS)
    for k in (-1, 1):
        c.shape(curve([(w * .5, h * .1), (w * (.5 + k * .06), h * .06), (w * (.5 + k * .1), h * .08), (w * (.5 + k * .06), h * .11)]), rgb("2f6fc0")).ink(2)
    ship(c, w * .2, h * .84, w * .22, "marine")
    ship(c, w * .8, h * .84, w * .22, "marine", d=-1)
    return c.done()


def treasure(w, h):
    c = Canvas(w, h, bg=rgb("f0dca0"))
    sky(c, h * .35, oc.SKY)
    sea(c, h * .35, seed="chest")
    c.rect(0, h * .5, w, h, rgb("f0dca0"))
    wood, lo, gold = rgb("a8743c"), rgb("7a4e24"), rgb("f2c230")
    box = c.shape([(w * .22, h * .9), (w * .22, h * .6), (w * .78, h * .6), (w * .78, h * .9)], wood)
    box.paint([(w * .22, h * .74), (w * .78, h * .74), (w * .78, h * .78), (w * .22, h * .78)], gold, smooth=False)
    box.cel(lo, 8).ink(4)
    c.shape([(w * .22, h * .6), (w * .26, h * .4), (w * .74, h * .4), (w * .78, h * .6)], lo).ink(4)
    r = random.Random("gold")
    for _ in range(50):
        x, y = r.uniform(.25, .75) * w, r.uniform(.5, .62) * h
        c.shape(disc(x, y, w * .02, 12), gold).ink(1.4)
    for x, col in ((.36, rgb("d8262c")), (.6, rgb("3fe3d3")), (.48, rgb("8a4ac0"))):
        c.shape([(x * w, h * .5), (x * w + 10, h * .54), (x * w, h * .58), (x * w - 10, h * .54)], col).ink(2)
    beri(c, w * .5, h * .83, h * .06, rgb("f8e8a0"))
    return c.done()


SCENES = {  # painting -> (title, drawing)
    "sea": ("The Going Merry", going_merry),
    "sunset": ("Laboon at the Twin Capes", laboon),
    "pool": ("The Puffing Tom", puffing_tom),
    "courbet": ("Marine Battleship", marine_ship),
    "creebet": ("Sea King", sea_king),
    "fighters": ("The Moby Dick", moby_dick),
    "changing": ("Water 7", water_seven),
    "finding": ("X Marks the Spot", treasure_island),
    "lowmist": ("The Marine Fleet", marine_fleet),
    "passage": ("Reverse Mountain", reverse_mountain),
    "donkey_kong": ("Wano Country", wano),
    "skeleton": ("Thriller Bark", thriller_bark),
    "backyard": ("Drum Island", drum_island),
    "pond": ("Sabaody Archipelago", sabaody),
    "tides": ("The Thousand Sunny", thousand_sunny),
    "owlemons": ("News Coo", news_coo),
    "cavebird": ("Karoo", karoo),
    "sunflowers": ("Cocoyasi Mikan Grove", mikan_grove),
    "bouquet": ("The Baratie", baratie),
    "cotan": ("Alabasta", alabasta),
    "dennis": ("Kung-Fu Dugong", dugong),
    "endboss": ("Onigashima", onigashima),
    "fern": ("Little Garden", little_garden),
    "earth": ("The Grand Line", world_map),
    "water": ("Fish-Man Island", fishman_island),
    "wind": ("Skypiea", skypiea),
    "fire": ("Mera Mera no Mi", mera_fruit),
    "void": ("Poneglyph", poneglyph),
    "burning_skull": ("Hoist the Colours", big_jolly_roger),
    "orb": ("Merry's Bow", merry_bow),
    "pigscene": ("The Golden Bell of Shandora", golden_bell),
    "pointer": ("Marineford", marineford),
    "unpacked": ("Treasure!", treasure),
}


# ---------------------------------------------------------------- the table

def poster_fn(spec):
    who, name, bounty, _ = spec
    return lambda w, h: poster(w, h, who, name, bounty)


PAINTINGS = {}  # painting -> (title, author, drawing(w, h) -> Image)
for n, spec in POSTERS.items():
    PAINTINGS[n] = (spec[3], AUTHOR, poster_fn(spec))
for n, (title, fn) in list(ICONS.items()) + list(SCENES.items()):
    PAINTINGS[n] = (title, AUTHOR, fn)


def sizes():
    with zipfile.ZipFile(JAR) as z:
        out = {}
        for n in z.namelist():
            if n.startswith("assets/minecraft/textures/painting/") and n.endswith(".png"):
                out[n.rsplit("/", 1)[1][:-4]] = Image.open(io.BytesIO(z.read(n))).size
        return out


def sheet(images, out):
    pad, row_h = 10, 0
    x = y = pad
    W = 1400
    placed = []
    for name, im in images:
        t = im if im.width <= 256 else im.resize((256, round(im.height * 256 / im.width)), Image.LANCZOS)
        if x + t.width > W:
            x, y, row_h = pad, y + row_h + pad, 0
        placed.append((t, x, y))
        x += t.width + pad
        row_h = max(row_h, t.height)
    s = Image.new("RGB", (W, y + row_h + pad), (70, 70, 76))
    for t, x, y in placed:
        s.paste(t, (x, y))
    s.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    root = HERE / "hand_mobs/painting" if a.install else Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    sz = sizes()
    want = a.only.split(",") if a.only else list(PAINTINGS)
    done = []
    for n in want:
        w, h = sz[n]
        im = PAINTINGS[n][2](w * K, h * K)
        assert im.size == (w * K, h * K), (n, im.size)
        im.save(root / f"{n}.png")
        done.append((n, im))
    if not a.install:
        sheet(done, root / "paintings_sheet.png")
    missing = sorted(set(sz) - set(PAINTINGS) - {"back"})
    print(f"{len(done)} paintings -> {root}; not drawn yet: {len(missing)} {missing}")


if __name__ == "__main__":
    main()
