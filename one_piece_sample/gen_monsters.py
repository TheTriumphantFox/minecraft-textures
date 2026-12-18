"""
gen_monsters.py -- tier 3 of the One Piece plan: hostile and neutral mobs recast from the series. Fan art, for personal use.

  * zombies, husks, frostbites and zombie villagers are Thriller Bark zombies: patched, sewn up, still zombie green
    (husks sand, frostbites ice), so a zombie still reads as a zombie at a glance
  * drowned are fish-men, a species: gills, a head fin, webbed hands, a ragged pirate vest on the outer layer
  * the iron golem is a Pacifista: bear-eared cap, PX number on the chest, palm lasers, metal under torn cloth
  * guardians and elder guardians are Sea Kings: scaled, toothed, the spikes keep their danger colours
  * the evoker is Admiral Kizaru: yellow pinstripes under the Admiral's coat, hands glowing when he casts
  * the camel is Matsuge, the long-lashed camel

The boxes come from the 26.4 client's own models (session_tools/mob/tier3.json, dumped with dump/E.java), so every
face lands where the game reads it. Babies have their own layouts in 26.4, so each gets its own drawing.
Writes hand_mobs/entity/...; the pack builds copy from there.
Usage: python3 gen_monsters.py [name ...]
"""
import math
import random
import sys

sys.dont_write_bytecode = True
from gen_crew import (CJK, GOLD, SANS, SKIN, SKIN_LO, TAN, TAN_LO, Person, Wrap, arms, band, brow, ear, label, locks,
                      mass, open_coat, shoes, skin_shade, smile, zig)
from gen_mobs import INK, WHITE, Sheet, coat, hexc, rects

S = 8  # drawn at 8x, like the villagers


class Mob:
    def __init__(self, w=64, h=64):
        self.sheet = Sheet(w, h, S)

    def box(self, uv, d, fill=None):
        return Wrap(self, uv, d, fill)

    def flat(self, uv, d, fn):
        """Each of the six faces painted by fn(name, face)."""
        self.sheet.box(uv, d, fn)

    def save(self, rel):
        self.sheet.save(rel)


def lite(c, k=.25):
    return tuple(round(v + (255 - v) * k) for v in c[:3]) + (255,)


def dark(c, k=.25):
    return tuple(round(v * (1 - k)) for v in c[:3]) + (255,)


# ---------------------------------------------------------------- shared marks
def stitches(f, pts, w=.13, tick=.5, gap=.6, col=INK):
    """A sewn seam: the thread line, crossed every `gap` voxels."""
    f.line(pts, w, col, taper=False)
    run = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 1e-6:
            continue
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        t = (gap - run) if run else gap / 2
        while t < ln:
            x, y = x0 + (x1 - x0) * t / ln, y0 + (y1 - y0) * t / ln
            f.line([(x - nx * tick / 2 - (x1 - x0) / ln * .08, y - ny * tick / 2), (x + nx * tick / 2 + (x1 - x0) / ln * .08, y + ny * tick / 2)], w * .9, col, taper=False)
            t += gap
        run = (t - ln) if t > ln else 0.0


def patch(f, pts, col, seam=True):
    f.poly(pts, col)
    if seam:
        stitches(f, pts + [pts[0]])


def blotches(f, rng, n, col, r=.6):
    for _ in range(n):
        x, y = rng.uniform(0, f.w), rng.uniform(0, f.h)
        rr = r * rng.uniform(.6, 1.3)
        f.ell(x, y, rr, rr * rng.uniform(.6, 1.0), col)


def torn(f, x0, x1, y, col, n=5, deep=.6, bottom=None, lean=0.0):
    """Fill from a ragged edge at y down to `bottom` (default: the face's bottom)."""
    edge = zig(x0, x1, y, n, deep, lean)
    f.poly(edge + [(x1, bottom if bottom is not None else f.h), (x0, bottom if bottom is not None else f.h)], col)
    f.line(edge, .14, INK, taper=False)


def hollow_eye(f, x, y, r, glint=WHITE, big=1.0):
    """A sunken zombie eye: a dark socket with a small, off-centre pupil."""
    f.ell(x, y, r * 1.15 * big, r * big, dark((40, 50, 30, 255), 0))
    f.ell(x, y, r * .95 * big, r * .8 * big, INK)
    f.ell(x + r * .25, y - r * .1, r * .32 * big, r * .32 * big, glint)


def sewn_mouth(f, x, y, w, bend=.15):
    pts = [(x - w, y), (x - w * .4, y + bend), (x + w * .4, y + bend * .6), (x + w, y - bend * .4)]
    f.line(pts, .2, INK, taper=False)
    for i in range(5):
        t = (i + .5) / 5
        xx = x - w + 2 * w * t
        f.line([(xx, y - .35), (xx + .05, y + .45)], .12, INK, taper=False)


def scales(f, col, rng=None, size=.7, x0=0, y0=0, x1=None, y1=None, w=.1):
    """Overlapping scale arcs in rows."""
    x1, y1 = x1 if x1 is not None else f.w, y1 if y1 is not None else f.h
    row = 0
    y = y0 + size * .5
    while y < y1 + size:
        off = (row % 2) * size * .5
        x = x0 - size + off
        while x < x1 + size:
            f.line([(x - size * .5, y - size * .15), (x - size * .25, y + size * .25), (x + size * .25, y + size * .25), (x + size * .5, y - size * .15)], w, col, taper=False)
            x += size
        y += size * .55
        row += 1


# ---------------------------------------------------------------- humanoid zombies
# box layouts, (uv, dims): the classic humanoid (zombie, husk) mirrors its left limbs from the right ones;
# drowned and frostbite have their own left arm and leg at the bottom of the sheet
HUMAN = {"head": ((0, 0), (8, 8, 8)), "body": ((16, 16), (8, 12, 4)), "rarm": ((40, 16), (4, 12, 4)), "rleg": ((0, 16), (4, 12, 4))}
HUMAN4 = dict(HUMAN, larm=((32, 48), (4, 12, 4)), lleg=((16, 48), (4, 12, 4)))
BABY = {"head": ((3, 3), (6, 6, 6)), "body": ((16, 16), (4, 5, 2)), "rarm": ((36, 16), (2, 5, 2)), "larm": ((28, 16), (2, 5, 2)),
        "rleg": ((8, 16), (2, 4, 2)), "lleg": ((0, 16), (2, 4, 2))}

ZOMBIE = dict(skin=hexc("#6fa357"), lo=hexc("#4c7a3c"), patch=hexc("#93b86a"), patch2=hexc("#5e8f86"), shirt=hexc("#2fb5bd"),
              trousers=hexc("#4a47a8"), shoe=hexc("#55555f"), hair=hexc("#2c3a22"), glint=hexc("#e8f0c8"), seed=11)
HUSK = dict(skin=hexc("#c9a465"), lo=hexc("#9b783f"), patch=hexc("#ddbf85"), patch2=hexc("#a88c62"), shirt=hexc("#8b6b45"),
            trousers=hexc("#5d4630"), shoe=hexc("#3f3125"), hair=hexc("#4a3a22"), glint=hexc("#f4d27a"), bandage=hexc("#eee0c2"), seed=12)
FROST = dict(skin=hexc("#9fc6cf"), lo=hexc("#6e98a6"), patch=hexc("#c3e2e8"), patch2=hexc("#7fa3c4"), shirt=hexc("#2e5a86"),
             trousers=hexc("#253f62"), shoe=hexc("#3b4652"), hair=hexc("#e9f6fa"), glint=hexc("#d9fbff"), frost=hexc("#f4fdff"), seed=13)


def zombie_head(m, uv, d, p, rng, wide=1.0):
    w = m.box(uv, d, p["skin"])
    f, cx, H = w.f, w.cx, w.h
    k = w.w / 8  # 1 for an adult head, .75 for a baby's
    blotches(f, rng, int(w.W * H * .06), p["lo"], .45 * k)
    skin_shade(w, p["lo"], H * .86)
    # a sewn-on patch of other skin over one temple, and the scar across the brow
    patch(f, [(w.front - 2.6 * k, 1.6 * k), (w.front + 2.2 * k, 1.1 * k), (w.front + 1.6 * k, 3.4 * k), (w.front - 2.2 * k, 3.6 * k)], p["patch2"])
    stitches(f, [(cx - .4 * k, .4 * k), (cx + 1.0 * k, 2.0 * k), (w.east + 1.5 * k, 2.6 * k)], tick=.45 * k, gap=.5 * k)
    if "bandage" in p:
        for y0 in (.9 * k, 5.2 * k):
            f.poly([(0, y0), (w.W, y0 + .9 * k), (w.W, y0 + 1.9 * k), (0, y0 + 1.0 * k)], p["bandage"])
            f.line([(0, y0), (w.W, y0 + .9 * k)], .1, dark(p["bandage"], .3), taper=False)
    if "frost" in p:
        for x in (w.front + .6, w.east - 1.0, w.back + 2.0, 2.0):
            f.poly([(x * 1.0, 0), (x + .8 * k, 0), (x + .4 * k, 1.1 * k)], p["frost"])
    hollow_eye(f, cx - 1.8 * k, 3.9 * k, .95 * k, p["glint"], 1.08)
    hollow_eye(f, cx + 1.8 * k, 4.0 * k, .95 * k, p["glint"], .9)
    brow(f, cx - 1.8 * k, 2.75 * k, -1, .25 * k, 1.0 * k, INK, .3 * k)
    brow(f, cx + 1.8 * k, 2.85 * k, 1, -.1 * k, 1.0 * k, INK, .3 * k)
    f.ell(cx - .35 * k, 5.4 * k, .18 * k, .14 * k, INK)
    f.ell(cx + .35 * k, 5.4 * k, .18 * k, .14 * k, INK)
    sewn_mouth(f, cx, 6.6 * k, 1.9 * k * wide)
    # hair, thin and ragged
    edge = zig(0, w.W, 1.2 * k, int(w.W / 1.3), .9 * k, .2)
    mass(f, [(x, y if not (w.front + .5 < x < w.east - .5) else min(y, .9 * k)) for x, y in edge], p["hair"], .14)
    f.rect(w.back, 0, w.W, 2.4 * k, p["hair"])

    def top(g):
        g.rect(0, 0, g.w, g.h, p["hair"])
        locks(g, [(x, y, .3) for x in (1 * k, 3 * k, 5 * k) for y in (.6 * k, 3 * k)], dark(p["hair"], .3) if "frost" not in p else p["lo"], 1.2 * k, .16 * k)
        stitches(g, [(g.w * .2, g.h * .8), (g.w * .75, g.h * .3)], tick=.4 * k, gap=.45 * k)

    w.done(top=top, bottom=p["lo"])


def zombie_body(m, uv, d, p, rng, chest=True):
    w = m.box(uv, d, p["shirt"])
    f, cx, k = w.f, w.cx, w.w / 8
    blotches(f, rng, int(w.W * w.h * .05), dark(p["shirt"], .14), .5 * k)
    # the shirt is torn open over a sewn-up chest
    if chest:
        tear = [(cx - 1.6 * k, 0), (cx + 1.4 * k, 0), (cx + 2.2 * k, 3 * k), (cx + .6 * k, 5.4 * k), (cx - .9 * k, 5.0 * k), (cx - 2.3 * k, 2.6 * k)]
        f.poly(tear, p["skin"])
        f.line(tear, .16, INK, taper=False)
        stitches(f, [(cx - 1.4 * k, .6 * k), (cx + .2 * k, 2.4 * k), (cx + .6 * k, 4.6 * k)], tick=.5 * k, gap=.55 * k)
    patch(f, [(w.back + .8 * k, 2 * k), (w.back + 4 * k, 1.6 * k), (w.back + 4.2 * k, 5 * k), (w.back + 1 * k, 5.3 * k)], p["patch2"] if "bandage" not in p else dark(p["shirt"], .2))
    patch(f, [(w.front + 4.8 * k, 7 * k), (w.front + 7.4 * k, 7.2 * k), (w.front + 7.2 * k, 9.4 * k), (w.front + 5 * k, 9.2 * k)], lite(p["shirt"], .25))
    torn(f, 0, w.W, w.h - 2.2 * k, p["trousers"], int(w.W / 1.4), .7 * k)
    f.rect(0, w.h - .7 * k, w.W, w.h, dark(p["trousers"], .2))
    w.done(top=p["shirt"], bottom=p["trousers"])


def zombie_arm(m, uv, d, p, rng, sleeve=3.6, forearm=None):
    """Held out in front, so the hand is the bottom face. The forearm is someone else's, sewn on at the elbow."""
    w = m.box(uv, d, p["skin"])
    f, k = w.f, w.w / 4
    fa = forearm or p["patch"]
    f.rect(0, w.h * .55, w.W, w.h, fa)
    blotches(f, rng, int(w.W * w.h * .05), p["lo"], .35 * k)
    stitches(f, [(0, w.h * .55), (w.W, w.h * .55)], tick=.55 * k, gap=.6 * k)
    if "bandage" in p:
        for y0 in (w.h * .62, w.h * .8):
            f.poly([(0, y0), (w.W, y0 + .8 * k), (w.W, y0 + 1.6 * k), (0, y0 + .8 * k)], p["bandage"])
    edge = zig(0, w.W, sleeve * k * .55, int(w.W / 1.1), .8 * k)
    f.poly([(0, 0)] + edge + [(w.W, 0)], p["shirt"])
    f.line(edge, .14, INK, taper=False)

    def hand(g):
        g.rect(0, 0, g.w, g.h, fa)
        for i in range(3):
            g.line([(g.w * (.25 + i * .25), g.h * .15), (g.w * (.25 + i * .25), g.h * .85)], .12 * k, INK, taper=False)

    w.done(top=p["shirt"], bottom=hand)


def zombie_leg(m, uv, d, p, rng, knee=True):
    w = m.box(uv, d, p["trousers"])
    f, k = w.f, w.w / 4
    blotches(f, rng, int(w.W * w.h * .04), dark(p["trousers"], .15), .4 * k)
    if knee:
        patch(f, [(w.front + .4 * k, 4.2 * k), (w.front + 3.4 * k, 4.0 * k), (w.front + 3.5 * k, 6.6 * k), (w.front + .5 * k, 6.8 * k)], lite(p["trousers"], .2))
    torn(f, 0, w.W, w.h - 3.2 * k, p["skin"], int(w.W / 1.2), .8 * k)
    stitches(f, [(0, w.h - 1.6 * k), (w.W, w.h - 1.6 * k)], tick=.45 * k, gap=.55 * k)
    f.rect(0, w.h - 1.0 * k, w.W, w.h, p["shoe"])
    f.line([(0, w.h - 1.0 * k), (w.W, w.h - 1.0 * k)], .14, INK, taper=False)
    w.done(top=p["trousers"], bottom=p["shoe"])


def thriller_zombie(p, layout, rel, frost_layer=False):
    m = Mob()
    rng = random.Random(p["seed"])
    zombie_head(m, *layout["head"], p, rng)
    zombie_body(m, *layout["body"], p, rng)
    zombie_arm(m, *layout["rarm"], p, rng)
    zombie_leg(m, *layout["rleg"], p, rng)
    if "larm" in layout:  # its own left limbs: a different sewn-on forearm, no knee patch
        zombie_arm(m, *layout["larm"], p, rng, forearm=p["patch2"])
        zombie_leg(m, *layout["lleg"], p, rng, knee=False)
    m.save(rel)


def baby_zombie(p, rel):
    m = Mob()
    rng = random.Random(p["seed"] + 100)
    zombie_head(m, *BABY["head"], p, rng)
    zombie_body(m, *BABY["body"], p, rng, chest=False)
    zombie_arm(m, *BABY["rarm"], p, rng)
    zombie_arm(m, *BABY["larm"], p, rng, forearm=p["patch2"])
    zombie_leg(m, *BABY["rleg"], p, rng, knee=False)
    zombie_leg(m, *BABY["lleg"], p, rng, knee=False)
    m.save(rel)


# ---------------------------------------------------------------- zombie villagers
ZV = dict(ZOMBIE, robe=hexc("#6b5a4a"), robe_lo=hexc("#4c3f34"), seed=21)


def zombie_villager(rel, baby=False):
    p = ZV
    m = Mob()
    rng = random.Random(p["seed"] + baby)
    if baby:
        head, nose, body, coat = ((0, 0), (8, 8, 7)), ((23, 0), (2, 2, 1)), ((0, 15), (4, 5, 3)), ((16, 22), (4, 6, 3))
        arms, legs = [((24, 15), (2, 5, 2)), ((16, 15), (2, 5, 2))], [((0, 23), (2, 3, 2)), ((8, 23), (2, 3, 2))]
    else:
        head, nose, body, coat = ((0, 0), (8, 10, 8)), ((24, 0), (2, 4, 2)), ((16, 20), (8, 12, 6)), ((0, 38), (8, 20, 6))
        arms, legs = [((44, 22), (4, 12, 4))], [((0, 22), (4, 12, 4))]
    w = m.box(*head, p["skin"])
    f, cx, H = w.f, w.cx, w.h
    k = H / 10
    blotches(f, rng, int(w.W * H * .05), p["lo"], .45)
    skin_shade(w, p["lo"], H * .9)
    patch(f, [(w.east - 1.4, 1.5 * k), (w.east + 2.6, 1.2 * k), (w.east + 2.4, 4.0 * k), (w.east - 1.0, 4.4 * k)], p["patch2"])
    stitches(f, [(w.front + .4, 6.6 * k), (cx - 1.2, 7.6 * k), (cx - .6, 9.4 * k)], tick=.45, gap=.5)
    f.rect(w.front + .9, 3.1 * k, w.east - .9, 3.5 * k, dark(p["lo"], .2))  # the villager's heavy brow
    hollow_eye(f, cx - 2.0, 4.3 * k, .85, p["glint"], 1.05)
    hollow_eye(f, cx + 2.0, 4.4 * k, .85, p["glint"], .85)
    sewn_mouth(f, cx, 8.2 * k, 1.6)
    edge = zig(0, w.W, 1.0 * k, int(w.W / 1.4), .7, .2)
    mass(f, [(x, y if not (w.front + .5 < x < w.east - .5) else min(y, .8 * k)) for x, y in edge], p["hair"], .14)
    w.done(top=lambda g: (g.rect(0, 0, g.w, g.h, p["hair"]), stitches(g, [(g.w * .2, g.h * .7), (g.w * .8, g.h * .35)], tick=.4, gap=.45)), bottom=p["lo"])

    def nose_face(name, g):
        g.rect(0, 0, g.w, g.h, p["skin"] if name != "bottom" else p["lo"])
        if name == "north":
            stitches(g, [(g.w * .2, g.h * .3), (g.w * .8, g.h * .5)], tick=.35, gap=.4)
            g.rect(0, g.h * .8, g.w, g.h, p["lo"])

    m.flat(*nose, nose_face)
    m.flat(*body, lambda n, g: g.rect(0, 0, g.w, g.h, p["robe_lo"]))
    w = m.box(*coat, p["robe"])
    f, cx, kk = w.f, w.cx, w.w / 8
    blotches(f, rng, int(w.W * w.h * .05), p["robe_lo"], .5 * kk)
    patch(f, [(w.front + 1 * kk, 3 * kk), (w.front + 3.6 * kk, 2.6 * kk), (w.front + 3.8 * kk, 5.6 * kk), (w.front + 1.2 * kk, 5.8 * kk)], hexc("#8a7a5c"))
    patch(f, [(w.back + 3.4 * kk, 7 * kk), (w.back + 6.8 * kk, 6.6 * kk), (w.back + 7 * kk, 10 * kk), (w.back + 3.6 * kk, 10.4 * kk)], hexc("#5d6b55"))
    f.rect(0, w.h * .5, w.W, w.h * .5 + .9 * kk, hexc("#3a2e24"))  # rope belt
    torn(f, 0, w.W, w.h * .82, (0, 0, 0, 0), int(w.W / 1.2), .9 * kk)
    w.done(top=p["robe"], bottom=p["robe_lo"])
    for uv, d in arms:
        zombie_arm(m, uv, d, dict(p, shirt=p["robe"]), rng, sleeve=5.0)
    for uv, d in legs:
        lw = m.box(uv, d, p["skin"])
        blotches(lw.f, rng, int(lw.W * lw.h * .05), p["lo"], .35 * lw.w / 4)
        stitches(lw.f, [(0, lw.h * .4), (lw.W, lw.h * .4)], tick=.45 * lw.w / 4, gap=.55 * lw.w / 4)
        lw.f.rect(0, lw.h * .82, lw.W, lw.h, p["shoe"])
        lw.done(top=p["skin"], bottom=p["shoe"])
    m.save(rel)


# ---------------------------------------------------------------- fish-men (drowned)
FISH = dict(skin=hexc("#4f9fae"), lo=hexc("#337988"), belly=hexc("#bfe3d8"), fin=hexc("#2b5f8f"), fin_lo=hexc("#1d4268"),
            eye=hexc("#f2d23c"), lip=hexc("#3a6f8a"), vest=hexc("#9b2f2f"), vest_lo=hexc("#6e1f22"), shorts=hexc("#2d4f7c"),
            shorts_lo=hexc("#1f3758"), weed=hexc("#3f8f3a"), seed=31)


def fish_head(m, uv, d, p):
    w = m.box(uv, d, p["skin"])
    f, cx, H = w.f, w.cx, w.h
    k = w.w / 8
    scales(f, p["lo"], size=.8 * k, w=.09 * k)
    f.rect(w.front, 5.2 * k, w.east, H, p["skin"])
    f.ell(cx, H * 1.05, 3.4 * k, 2.4 * k, p["belly"])  # pale throat
    for x in (w.front - 2.4 * k, w.east + 2.4 * k):  # gills on both sides
        for i in range(3):
            f.line([(x - .8 * k + i * .55 * k, 4.2 * k), (x - .55 * k + i * .55 * k, 5.4 * k), (x - .8 * k + i * .55 * k, 6.6 * k)], .17 * k, INK)
    for s in (-1, 1):  # round fish eyes, set wide
        ex = cx + s * 2.1 * k
        f.ell(ex, 3.6 * k, 1.15 * k, 1.15 * k, INK)
        f.ell(ex, 3.6 * k, .95 * k, .95 * k, p["eye"])
        f.ell(ex, 3.6 * k, .25 * k, .7 * k, INK)
        f.ell(ex - .3 * k, 3.2 * k, .18 * k, .18 * k, WHITE)
        brow(f, ex, 2.2 * k, s, .35 * k, 1.1 * k, INK, .3 * k)
    # a wide, thick-lipped frown with two small fangs
    lip = [(cx - 2.6 * k, 6.4 * k), (cx - 1.2 * k, 5.9 * k), (cx + 1.2 * k, 5.9 * k), (cx + 2.6 * k, 6.4 * k)]
    f.line(lip, .55 * k, p["lip"], taper=False)
    f.line(lip, .2 * k, INK, taper=False)
    for s in (-1, 1):
        f.poly([(cx + s * 1.3 * k, 6.0 * k), (cx + s * 1.0 * k, 6.0 * k), (cx + s * 1.15 * k, 6.8 * k)], WHITE)
    f.ell(cx - .4 * k, 4.9 * k, .14 * k, .2 * k, INK)
    f.ell(cx + .4 * k, 4.9 * k, .14 * k, .2 * k, INK)
    # the head fin runs over the crown and down the back
    fin = [(w.back + 1.5 * k, 0), (w.back + 2.4 * k, 3.6 * k), (w.bx, 5.6 * k), (w.back + 5.6 * k, 3.6 * k), (w.back + 6.5 * k, 0)]
    f.poly(fin, p["fin"])
    f.line(fin, .16, INK, taper=False)
    for i in range(4):
        f.line([(w.back + (2.4 + i * .9) * k, .2), (w.bx + (i - 1.5) * .3 * k, 4.2 * k)], .1 * k, p["fin_lo"], taper=False)

    def top(g):
        g.rect(0, 0, g.w, g.h, p["skin"])
        scales(g, p["lo"], size=.8 * k, w=.09 * k)
        g.poly([(g.w / 2 - 1.5 * k, 0), (g.w / 2 + 1.5 * k, 0), (g.w / 2 + .9 * k, g.h), (g.w / 2 - .9 * k, g.h)], p["fin"])
        for x in (g.w / 2 - 1.5 * k, g.w / 2 + 1.5 * k):
            g.line([(x, 0), (x * .6 + g.w / 2 * .4, g.h)], .14, INK, taper=False)

    w.done(top=top, bottom=p["belly"])


def fish_body(m, uv, d, p):
    w = m.box(uv, d, p["skin"])
    f, cx, k = w.f, w.cx, w.w / 8
    scales(f, p["lo"], size=.9 * k, w=.1 * k)
    f.poly([(cx - 3 * k, 0), (cx + 3 * k, 0), (cx + 2.5 * k, w.h), (cx - 2.5 * k, w.h)], p["belly"])
    for y in (2.5, 4.5, 6.5, 8.5, 10.5):
        f.line([(cx - 2.4 * k, y * k), (cx, y * k + .3 * k), (cx + 2.4 * k, y * k)], .1 * k, dark(p["belly"], .2), taper=False)
    f.poly([(w.bx - 1.2 * k, 0), (w.bx + 1.2 * k, 0), (w.bx, 4 * k)], p["fin"])  # the back fin's root
    f.rect(0, w.h - 2 * k, w.W, w.h, p["shorts"])
    f.line([(0, w.h - 2 * k), (w.W, w.h - 2 * k)], .14, INK, taper=False)
    w.done(top=p["skin"], bottom=p["shorts"])


def fish_arm(m, uv, d, p):
    w = m.box(uv, d, p["skin"])
    f, k = w.f, w.w / 4
    scales(f, p["lo"], size=.8 * k, w=.09 * k)
    # an arm fin trailing down the outside
    for x0 in (0, w.east):
        fin = [(x0 + .3 * k, 3 * k), (x0 + 1.8 * k, 4.5 * k), (x0 + 3.2 * k, 8.6 * k), (x0 + .5 * k, 8 * k)]
        f.poly(fin, p["fin"])
        f.line(fin, .14, INK, taper=False)
    f.rect(0, w.h - 1.6 * k, w.W, w.h, p["lo"])

    def hand(g):  # webbed fingers
        g.rect(0, 0, g.w, g.h, p["lo"])
        g.rect(g.w * .1, g.h * .1, g.w * .9, g.h * .9, lite(p["fin"], .25))
        for i in range(3):
            g.line([(g.w * (.2 + i * .3), g.h * .1), (g.w * (.2 + i * .3), g.h * .9)], .16 * k, INK, taper=False)

    w.done(top=p["skin"], bottom=hand)


def fish_leg(m, uv, d, p):
    w = m.box(uv, d, p["skin"])
    f, k = w.f, w.w / 4
    scales(f, p["lo"], size=.8 * k, w=.09 * k)
    f.rect(0, 0, w.W, 2.5 * k, p["shorts"])
    f.line([(0, 2.5 * k), (w.W, 2.5 * k)], .14, INK, taper=False)
    # bare webbed feet
    f.rect(0, w.h - 1.4 * k, w.W, w.h, p["fin"])
    for x in range(int(w.W / (1.0 * k))):
        f.line([(x * k + .5 * k, w.h - 1.3 * k), (x * k + .5 * k, w.h - .1 * k)], .1 * k, INK, taper=False)
    w.done(top=p["shorts"], bottom=p["fin"])


def fish_man(rel, layout, baby=False):
    p = FISH
    m = Mob()
    fish_head(m, *layout["head"], p)
    fish_body(m, *layout["body"], p)
    for a in ("rarm", "larm"):
        fish_arm(m, *layout[a], p)
    for l in ("rleg", "lleg"):
        fish_leg(m, *layout[l], p)
    m.save(rel)


def fish_outer(rel, layout):
    """The outer layer (drawn 0.25 bigger): a ragged open vest, rolled shorts and a headband; the rest stays clear."""
    p = FISH
    m = Mob()
    rng = random.Random(p["seed"])
    uv, d = layout["head"]
    w = m.box(uv, d)
    k = w.w / 8
    band = [(0, 1.4 * k), (w.W, 1.4 * k), (w.W, 2.5 * k), (0, 2.5 * k)]
    w.f.poly(band, p["vest"])
    for y in (1.4 * k, 2.5 * k):
        w.f.line([(0, y), (w.W, y)], .14, INK, taper=False)
    w.f.poly([(w.bx - .4 * k, 2.4 * k), (w.bx + .4 * k, 2.4 * k), (w.bx + 1.3 * k, 5.2 * k), (w.bx + .2 * k, 4.4 * k), (w.bx - 1 * k, 5.4 * k)], p["vest_lo"])  # knot tails
    w.done()
    uv, d = layout["body"]
    w = m.box(uv, d)
    f, cx = w.f, w.cx
    f.rect(0, 0, w.W, w.h * .8, p["vest"])
    blotches(f, rng, int(w.W * w.h * .04), p["vest_lo"], .5 * k)
    f.clear([(cx - 1.4 * k, 0), (cx + 1.4 * k, 0), (cx + 2.2 * k, w.h * .8), (cx - 2.2 * k, w.h * .8)])  # open at the front
    for s in (-1, 1):
        f.line([(cx + s * 1.4 * k, 0), (cx + s * 2.2 * k, w.h * .8)], .16, INK, taper=False)
    edge = zig(0, w.W, w.h * .72, int(w.W / 1.3), .8 * k)
    f.clear(edge + [(w.W, w.h), (0, w.h)])
    f.line(edge, .14, INK, taper=False)
    # a crossbones patch on the back
    bx, by = w.bx, w.h * .35
    for a in (1, -1):
        f.line([(bx - 1.5 * k, by - a * 1.2 * k), (bx + 1.5 * k, by + a * 1.2 * k)], .4 * k, WHITE, taper=False)
    f.ell(bx, by - .3 * k, .9 * k, .8 * k, WHITE)
    w.done(top=p["vest"])
    for a in ("rarm", "larm"):
        uv, d = layout[a]
        w = m.box(uv, d)
        w.f.rect(0, 0, w.W, 2.2 * w.w / 4, p["vest"])
        w.f.line([(0, 2.2 * w.w / 4), (w.W, 2.2 * w.w / 4)], .14, INK, taper=False)
        w.done(top=p["vest"])
    for l in ("rleg", "lleg"):
        uv, d = layout[l]
        w = m.box(uv, d)
        kk = w.w / 4
        w.f.rect(0, 0, w.W, 5 * kk, p["shorts"])
        w.f.rect(0, 4.2 * kk, w.W, 5 * kk, p["shorts_lo"])  # rolled cuff
        w.f.line([(0, 5 * kk), (w.W, 5 * kk)], .14, INK, taper=False)
        strand = [(w.front + 1 * kk, 4.8 * kk), (w.front + 1.4 * kk, 7 * kk), (w.front + .9 * kk, 9 * kk)]
        w.f.line(strand, .5 * kk, p["weed"])
        w.done(top=p["shorts"])
    m.save(rel)


# ---------------------------------------------------------------- Pacifista (iron golem)
PX = dict(skin=TAN, lo=TAN_LO, cap=hexc("#26262e"), cap_hi=hexc("#45454f"), coat=hexc("#2f3646"), coat_lo=hexc("#1f2430"),
          shirt=hexc("#e9e4d6"), shirt_lo=hexc("#bdb6a4"), trousers=hexc("#3b3f4a"), boot=hexc("#4a3424"), beard=hexc("#2a201a"),
          metal=hexc("#a9b3bf"), metal_hi=hexc("#e3e9ef"), metal_lo=hexc("#66707d"), laser=hexc("#ffe066"), laser_hi=hexc("#fffbe0"))


def torn_metal(f, pts, p):
    """Torn cloth showing the machine underneath: plates, rivets and a few cut wires."""
    f.poly(pts, p["metal"])
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for i in range(1, 3):
        y = y0 + (y1 - y0) * i / 3
        f.line([(x0, y), (x1, y)], .12, p["metal_lo"], taper=False)
    f.line([(x0 + .3, y0 + .4), (x1 - .4, y0 + .3)], .1, p["metal_hi"], taper=False)
    for t in (.25, .7):
        f.ell(x0 + (x1 - x0) * t, y0 + (y1 - y0) * .5, .18, .18, p["metal_lo"])
    for col, dx in ((hexc("#d23c32"), .3), (hexc("#3c7bd2"), .55)):
        f.line([(x0 + (x1 - x0) * dx, y1 - .2), (x0 + (x1 - x0) * dx + .3, y1 + .7)], .14, col, taper=False)
    f.line(pts + [pts[0]], .16, INK, taper=False)


def pacifista():
    p = PX
    m = Mob(128, 128)
    rng = random.Random(41)
    w = m.box((0, 0), (8, 10, 8), p["skin"])
    f, cx = w.f, w.cx
    ear(w, p["skin"], p["lo"])
    for s in (-1, 1):  # small hard eyes under a heavy brow
        f.ell(cx + s * 1.9, 5.3, .7, .45, WHITE)
        f.ell(cx + s * 1.8, 5.35, .32, .4, INK)
        f.line([(cx + s * 2.9, 4.5), (cx + s * 1.9, 4.3), (cx + s * .8, 4.75)], .42, INK, taper=False)
    f.line([(cx - .6, 6.3), (cx, 6.6), (cx + .6, 6.3)], .16, p["lo"])
    beard = [(w.front - 2.2, 6.8), (w.front, 7.2), (cx - 1.6, 8.4), (cx, 8.7), (cx + 1.6, 8.4), (w.east, 7.2), (w.east + 2.2, 6.8)]
    f.poly(beard + [(w.east + 2.2, 10), (w.front - 2.2, 10)], p["beard"])
    for _ in range(40):
        x, y = rng.uniform(w.front - 2, w.east + 2), rng.uniform(6.6, 7.6)
        f.ell(x, y, .08, .08, p["beard"])
    f.line([(cx - 1.1, 7.7), (cx + 1.1, 7.7)], .22, p["skin"], taper=False)  # mouth showing through the beard
    f.line([(cx - 1.1, 7.7), (cx + 1.1, 7.7)], .1, INK, taper=False)
    # the bear-eared cap
    f.rect(0, 0, w.W, 3.3, p["cap"])
    f.line([(0, 3.3), (w.W, 3.3)], .2, INK, taper=False)
    f.rect(0, 2.7, w.W, 3.3, p["cap_hi"])
    for x in (w.front + 1.3, w.east - 1.3, w.back + 1.3, w.W - 1.3):
        f.ell(x, 1.0, 1.15, 1.0, INK)
        f.ell(x, 1.0, .95, .8, p["cap_hi"])
        f.ell(x, 1.15, .5, .4, p["cap"])

    def cap_top(g):
        g.rect(0, 0, g.w, g.h, p["cap"])
        for x in (1.6, g.w - 1.6):
            for y in (1.6, g.h - 1.6):
                g.ell(x, y, 1.2, 1.2, INK)
                g.ell(x, y, 1.0, 1.0, p["cap_hi"])
                g.ell(x, y, .5, .5, p["cap"])

    w.done(top=cap_top, bottom=p["beard"])
    m.flat((24, 0), (2, 4, 2), lambda n, g: (g.rect(0, 0, g.w, g.h, p["skin"]), g.rect(0, g.h * .75, g.w, g.h, p["lo"]) if n == "north" else None))
    # body: dark coat open over a shirt with the unit number
    w = m.box((0, 40), (18, 12, 11), p["shirt"])
    f, cx = w.f, w.cx
    f.rect(0, 0, w.W, w.h, p["coat"])
    f.poly([(cx - 4.2, 0), (cx + 4.2, 0), (cx + 3.4, w.h), (cx - 3.4, w.h)], p["shirt"])
    for s in (-1, 1):
        f.line([(cx + s * 4.2, 0), (cx + s * 3.4, w.h)], .24, INK, taper=False)
        f.line([(cx + s * 4.6, 0), (cx + s * 3.8, w.h)], .18, p["coat_lo"], taper=False)
    label(f, "PX-1", SANS, cx, 5.4, 2.4, INK, .9)
    f.line([(cx - 3.2, 7.4), (cx + 3.2, 7.4)], .14, p["shirt_lo"], taper=False)
    torn_metal(f, [(w.back + 6.0, 3.0), (w.back + 10.5, 2.4), (w.back + 11.6, 6.6), (w.back + 7.2, 8.0), (w.back + 5.2, 6.0)], p)
    for x in (w.front, w.east, w.back):
        f.line([(x, .5), (x, w.h - .5)], .12, p["coat_lo"], taper=False)
    w.done(top=p["coat"], bottom=p["coat_lo"])
    w = m.box((0, 70), (9, 5, 6), p["trousers"])
    w.f.rect(0, 0, w.W, 2.2, hexc("#3a2a1c"))
    w.f.rect(w.cx - 1, -.1, w.cx + 1, 2.3, GOLD)
    w.f.line([(0, 2.2), (w.W, 2.2)], .16, INK, taper=False)
    w.done(top=p["trousers"], bottom=p["trousers"])
    for uv, torn_arm in (((60, 21), False), ((60, 58), True)):
        w = m.box(uv, (4, 30, 6), p["skin"])
        f = w.f
        f.rect(0, 0, w.W, 17, p["coat"])
        f.rect(0, 15.6, w.W, 17, p["coat_lo"])
        f.line([(0, 17), (w.W, 17)], .2, INK, taper=False)
        for x in (w.front, w.east):
            f.line([(x, .5), (x, 16)], .12, p["coat_lo"], taper=False)
        if torn_arm:  # the cloth torn on the forearm, plating underneath
            torn_metal(f, [(w.front - 1.5, 20), (w.front + 3.0, 19.4), (w.front + 4.6, 23.6), (w.front + .4, 24.6)], p)
        f.rect(0, 26, w.W, 30, p["lo"])
        for i in range(4):  # knuckles
            f.line([(w.front + .5 + i, 26.3), (w.front + .5 + i, 29.6)], .12, INK, taper=False)

        def palm(g):  # the laser port in the hand
            g.rect(0, 0, g.w, g.h, p["lo"])
            g.ell(g.w / 2, g.h / 2, 1.5, 1.5, INK)
            g.ell(g.w / 2, g.h / 2, 1.2, 1.2, p["laser"])
            g.ell(g.w / 2, g.h / 2, .55, .55, p["laser_hi"])

        w.done(top=p["coat"], bottom=palm)
    for uv in ((37, 0), (60, 0)):
        w = m.box(uv, (6, 16, 5), p["trousers"])
        f = w.f
        blotches(f, rng, 10, dark(p["trousers"], .15), .5)
        f.rect(0, 10.5, w.W, 16, p["boot"])
        f.rect(0, 15, w.W, 16, dark(p["boot"], .3))
        f.line([(0, 10.5), (w.W, 10.5)], .2, INK, taper=False)
        w.done(top=p["trousers"], bottom=dark(p["boot"], .3))
    m.save("iron_golem/iron_golem")


# the three damage overlays: the clothes tear and the machine shows through, more of it at each stage
GOLEM_FACES = [((0, 40), (18, 12, 11)), ((60, 21), (4, 30, 6)), ((60, 58), (4, 30, 6)), ((37, 0), (6, 16, 5)), ((60, 0), (6, 16, 5)),
               ((0, 0), (8, 10, 8))]


def pacifista_damage(level, n):
    p = PX
    m = Mob(128, 128)
    rng = random.Random(70 + level)
    for i, (uv, d) in enumerate(GOLEM_FACES):
        w = m.box(uv, d)
        count = n if i < 3 else max(1, n // 2)
        for _ in range(count if i < 5 else (1 if level == 3 else 0)):
            rw, rh = rng.uniform(2.4, 4.4), rng.uniform(2.0, 3.6)
            x, y = rng.uniform(0, w.W - rw), rng.uniform(.5 if i else 3.6, w.h - rh - .3)
            pts = [(x, y + rng.uniform(0, .5)), (x + rw * .6, y), (x + rw, y + rh * .4), (x + rw * .8, y + rh), (x + rw * .2, y + rh * .9)]
            torn_metal(w.f, pts, p)
        w.done()
    m.save(f"iron_golem/iron_golem_crackiness_{['', 'low', 'medium', 'high'][level]}")


# ---------------------------------------------------------------- Sea Kings (guardians)
SEA_KING = dict(body=hexc("#3f9184"), lo=hexc("#2b6b62"), belly=hexc("#b9ddc4"), spike=hexc("#f07a22"), spike_lo=hexc("#b8321e"),
                tip=hexc("#ffe0a8"), fin=hexc("#f08a3c"), fin_lo=hexc("#b6481e"), eye=hexc("#ffe46a"), iris=hexc("#e0401e"),
                gum=hexc("#7a1f2a"), seed=51)
OLD_KING = dict(body=hexc("#c9c2ad"), lo=hexc("#958d78"), belly=hexc("#ece6d6"), spike=hexc("#7b58a6"), spike_lo=hexc("#3f2a5e"),
                tip=hexc("#e8dcff"), fin=hexc("#8a6bb4"), fin_lo=hexc("#4d3670"), eye=hexc("#ffe46a"), iris=hexc("#b02a6a"),
                gum=hexc("#5e1a32"), barnacle=hexc("#8d8a80"), seed=52)


def sea_king(p, rel):
    m = Mob()
    rng = random.Random(p["seed"])

    def scaly(f, belly_rows=0.0):
        f.rect(0, 0, f.w, f.h, p["body"])
        scales(f, p["lo"], size=1.1, w=.1)
        if belly_rows:
            f.rect(0, f.h - belly_rows, f.w, f.h, p["belly"])
            f.line([(0, f.h - belly_rows), (f.w, f.h - belly_rows)], .12, p["lo"], taper=False)
        if "barnacle" in p:
            for _ in range(3):
                x, y = rng.uniform(1, f.w - 1), rng.uniform(1, f.h - 1)
                for dx, dy in ((0, 0), (.6, .3), (-.3, .6)):
                    f.ell(x + dx, y + dy, .35, .35, INK)
                    f.ell(x + dx, y + dy, .25, .25, p["barnacle"])

    # the tail fin first: its 1-wide edge faces share pixels with the head's side, and the head should win
    def fin(name, f):
        f.rect(0, 0, f.w, f.h, p["fin"])
        if name in ("west", "east"):
            for i in range(6):
                f.line([(0, f.h / 2), (f.w, i * f.h / 5)], .14, p["fin_lo"], taper=False)
    m.flat((25, 19), (1, 9, 9), fin)
    w = m.box((0, 0), (12, 12, 16))
    f, cx = w.f, w.cx
    f.rect(0, 0, w.W, w.h, p["body"])
    scales(f, p["lo"], size=1.1, w=.1)
    f.rect(0, 9.4, w.W, 12, p["belly"])
    f.line([(0, 9.4), (w.W, 9.4)], .14, p["lo"], taper=False)
    for x in (w.front - 3.0, w.east + 3.0):  # gill slits behind the face
        for i in range(3):
            f.line([(x + (i - 1) * .8, 3.8), (x + (i - 1) * .8 - .3, 6.0), (x + (i - 1) * .8, 8.2)], .2, INK)
    # the face, built round the moving eye box at its centre
    f.rect(w.front, 0, w.east, w.h, p["body"])
    f.ell(cx, 6, 3.0, 2.5, INK)
    f.ell(cx, 6, 2.75, 2.25, p["eye"])
    f.ell(cx, 6, 1.6, 1.6, p["iris"])
    for a in range(6):  # veins in the eye
        t = a * math.tau / 6 + .3
        f.line([(cx + math.cos(t) * 1.7, 6 + math.sin(t) * 1.6), (cx + math.cos(t) * 2.5, 6 + math.sin(t) * 2.0)], .08, p["iris"])
    for s in (-1, 1):
        f.poly([(cx + s * .4, 3.6), (cx + s * 3.6, 2.4), (cx + s * 4.2, 3.4), (cx + s * 1.2, 4.0)], p["lo"])  # brow ridges
        f.line([(cx + s * .4, 3.6), (cx + s * 3.6, 2.4)], .2, INK, taper=False)
        f.ell(cx + s * .9, 1.2, .3, .2, INK)  # nostrils
    jaw = [(w.front + .4, 8.7), (cx - 3, 9.4), (cx, 9.6), (cx + 3, 9.4), (w.east - .4, 8.7)]
    low = [(w.east - .6, 10.4), (cx + 2.5, 11.4), (cx - 2.5, 11.4), (w.front + .6, 10.4)]
    f.poly(jaw + low, p["gum"])
    f.poly(zig(w.front + .6, w.east - .6, 8.95, 9, .85), WHITE)
    up = [(x, 8.95 + (0 if i % 2 == 0 else 0)) for i, (x, _) in enumerate(zig(w.front + .6, w.east - .6, 8.95, 9, .85))]
    bottom_teeth = [(x, 11.1 - (y - 8.95)) for x, y in zig(w.front + 1.2, w.east - 1.2, 8.95, 8, .75)]
    f.poly(bottom_teeth, WHITE)
    f.line(jaw + low + [jaw[0]], .2, INK, taper=False)

    def top(g):
        scaly(g)
        g.poly([(g.w / 2 - .8, 0), (g.w / 2 + .8, 0), (g.w / 2 + .8, g.h), (g.w / 2 - .8, g.h)], p["fin"])  # a dorsal ridge
        for y in range(1, int(g.h), 2):
            g.line([(g.w / 2 - .8, y), (g.w / 2 + .8, y + .8)], .12, p["fin_lo"], taper=False)

    w.done(top=top, bottom=lambda g: (g.rect(0, 0, g.w, g.h, p["belly"]), scales(g, dark(p["belly"], .15), size=1.2, w=.09)))
    m.flat((0, 28), (2, 12, 12), lambda n, g: scaly(g))
    m.flat((16, 40), (12, 2, 12), lambda n, g: scaly(g))
    for uv, d in (((40, 0), (4, 4, 8)), ((0, 54), (3, 3, 7)), ((41, 32), (2, 2, 6))):
        m.flat(uv, d, lambda n, g: scaly(g, .8 if n in ("west", "east") else 0))

    def spike(name, g):  # banded like a lionfish spine, pale at the ends
        g.rect(0, 0, g.w, g.h, p["spike"])
        if name in ("top", "bottom"):
            g.rect(0, 0, g.w, g.h, p["tip"])
            return
        for y in (2.0, 4.5, 7.0):
            g.rect(0, y, g.w, y + .9, p["spike_lo"])
        g.rect(0, 0, g.w, .8, p["tip"])
        g.rect(0, g.h - .8, g.w, g.h, p["tip"])
    m.flat((0, 0), (2, 9, 2), spike)

    def pupil(name, g):
        g.rect(0, 0, g.w, g.h, p["iris"])
        if name == "north":
            g.ell(g.w / 2, g.h / 2, .3, .85, INK)
            g.ell(g.w / 2 - .45, g.h / 2 - .45, .18, .18, WHITE)
    m.flat((8, 0), (2, 2, 1), pupil)
    m.save(rel)


# ---------------------------------------------------------------- Kizaru (evoker)
YELLOW, YELLOW_LO, STRIPE = hexc("#f2c62e"), hexc("#c99a1a"), hexc("#a87812")


def pinstripes(f, x0, x1, y0, y1, gap=.9):
    x = x0 + gap / 2
    while x < x1:
        f.line([(x, y0), (x, y1)], .08, STRIPE, taper=False)
        x += gap


def kizaru(p):
    white, white_lo = hexc("#f7f7f4"), hexc("#c9cfda")
    hair, hair_lo = hexc("#3a2a20"), hexc("#22170f")
    lens, rim = hexc("#e8a23a"), hexc("#d8b24a")
    w = p.head(SKIN)
    skin_shade(w, SKIN_LO, 9.4)
    ear(w, SKIN, SKIN_LO)
    f, cx = w.f, w.cx
    edge = [(0, 4.2), (4, 4.6), (7.4, 3.6), (8.6, 2.6), (12, 2.0), (15.4, 2.6), (16.6, 3.6), (20, 4.6), (24, 4.2), (28, 6.0), (32, 4.2)]
    mass(f, edge, hair, .18)
    for x in (w.front - 2.6, w.east + 2.6):  # sideburns
        f.rect(x - .5, 3.6, x + .5, 6.6, hair)
    for s in (-1, 1):  # round tinted glasses
        gx = cx + s * 1.95
        f.ell(gx, 5.4, 1.35, 1.05, rim)
        f.ell(gx, 5.4, 1.12, .85, lens)
        f.line([(gx - .6, 5.0), (gx - .1, 4.8)], .16, lite(lens, .6))
        f.line([(gx + s * 1.3, 5.2), (gx + s * 2.6, 5.0)], .14, rim, taper=False)
        f.line([(cx + s * .9, 4.0), (cx + s * 2.9, 3.9)], .3, hair_lo, taper=False)
    f.line([(cx - .6, 5.2), (cx + .6, 5.2)], .16, rim, taper=False)
    smile(f, cx + .3, 8.3, 1.2, .3)  # an easy smile
    f.line([(cx - 2.2, 7.2), (cx - 1.9, 8.4)], .12, SKIN_LO)
    f.line([(cx + 2.2, 7.2), (cx + 1.9, 8.4)], .12, SKIN_LO)
    w.done(top=lambda g: (g.rect(0, 0, 8, 8, hair), locks(g, [(x, y, .4) for x in (1, 3, 5, 6.8) for y in (.6, 3.2, 5.8)], hair_lo, 1.4)), bottom=SKIN_LO)
    p.nose(lambda n, g: (g.rect(0, 0, g.w, g.h, SKIN), g.rect(0, g.h * .75, g.w, g.h, SKIN_LO) if n != "top" else None))
    w = p.coat(YELLOW)
    f, cx = w.f, w.cx
    pinstripes(f, 0, w.W, 0, w.h)
    f.poly([(cx - 1.5, 0), (cx + 1.5, 0), (cx, 3.6)], WHITE)  # shirt
    f.poly([(cx - .45, .3), (cx + .45, .3), (cx + .6, 4.4), (cx, 5.2), (cx - .6, 4.4)], INK)  # tie
    f.line([(cx - 1.5, 0), (cx, 3.6), (cx + 1.5, 0)], .2, INK, taper=False)
    f.rect(0, 12, w.W, 20, YELLOW)
    pinstripes(f, 0, w.W, 12, 20)
    for c2 in (w.cx, w.bx):
        f.line([(c2, 12.6), (c2, 20)], .2, YELLOW_LO, taper=False)
    open_coat(w, white, white_lo, YELLOW, 2.6, 3.2, 18.5)  # the Admiral's coat
    label(f, "正義", CJK, w.bx, 7.8, 4.2, INK, 1.15, vertical=True)
    w.done(top=white, bottom=YELLOW_LO)
    p.inner_body(YELLOW)

    def stripes(s):
        pinstripes(s.f, 0, s.W, 0, s.h)
    w2, col = arms(p, YELLOW, YELLOW_LO, SKIN, SKIN_LO, forearm=YELLOW, extra=stripes)
    pinstripes(w2.f, 0, w2.W, 0, 3.55)
    w2.done(top=YELLOW, bottom=YELLOW)
    # the free arms, raised to cast: his hands turn to light
    a = Wrap(p, (40, 46), (4, 12, 4), YELLOW)
    pinstripes(a.f, 0, a.W, 0, 8.4)
    a.f.rect(0, 8.4, a.W, 9.2, WHITE)
    a.f.line([(0, 8.4), (a.W, 8.4)], .14, INK, taper=False)
    a.f.rect(0, 9.2, a.W, 12, hexc("#fff3a0"))
    for i in range(int(a.W / 1.0)):
        a.f.line([(i + .5, 12), (i + .5 + (i % 2 - .5) * .4, 9.6)], .16, WHITE, taper=False)

    def glow(g):
        g.rect(0, 0, g.w, g.h, hexc("#fff3a0"))
        g.ell(g.w / 2, g.h / 2, g.w * .4, g.h * .4, WHITE)

    a.done(top=YELLOW, bottom=glow)
    leg = p.leg(YELLOW)  # pinstriped trousers, dark shoes
    pinstripes(leg.f, 0, leg.W, 0, 9.4)
    leg.f.rect(0, 9.4, leg.W, 12, hexc("#3a2a20"))
    leg.f.line([(0, 9.4), (leg.W, 9.4)], .2, INK, taper=False)
    leg.f.line([(0, 11.5), (leg.W, 11.5)], .16, INK, taper=False)
    leg.done(top=YELLOW, bottom=hexc("#3a2a20"))


def evoker():
    p = Person()
    kizaru(p)
    p.sheet.save("illager/evoker")


# ---------------------------------------------------------------- Matsuge (camel)
MATSUGE = {"fur": "#dcae5f", "dark": "#b88a3c", "light": "#f0c97c", "cream": "#f6e3b4", "seed": 61}
ADULT_CAMEL = dict(body=((0, 25), (15, 12, 27)), base=((60, 24), (7, 8, 19)), neck=((21, 0), (7, 14, 7)), muzzle=((50, 0), (5, 5, 6)),
                   ears=[((67, 0), (3, 1, 2)), ((45, 0), (3, 1, 2))], hump=((74, 0), (9, 5, 11)), tail=((122, 0), (3, 14, 0)),
                   legs=[((0, 26), (5, 21, 5)), ((94, 16), (5, 21, 5)), ((58, 16), (5, 21, 5)), ((0, 0), (5, 21, 5))], tex=(128, 128))
BABY_CAMEL = dict(body=((0, 14), (9, 8, 16)), base=((20, 0), (5, 5, 7)), neck=((0, 0), (5, 9, 5)), muzzle=((0, 14), (5, 4, 3)),
                  ears=[((37, 0), (3, 1, 2)), ((47, 0), (3, 1, 2))], hump=None, tail=((50, 38), (3, 9, 0)),
                  legs=[((36, 14), (3, 13, 3)), ((0, 38), (3, 13, 3)), ((12, 38), (3, 13, 3)), ((48, 14), (3, 13, 3))], tex=(64, 64))


def lash_eye_side(f, x, y, s, front):
    """A droopy, long-lashed eye seen from the side; `front` is +1 when the face's front edge is to the right."""
    f.ell(x, y, .95 * s, .75 * s, INK)
    f.ell(x, y + .05 * s, .78 * s, .58 * s, WHITE)
    f.ell(x + front * .15 * s, y + .12 * s, .36 * s, .44 * s, hexc("#3a2414"))
    f.poly([(x - 1.0 * s, y - .05 * s), (x + 1.0 * s, y - .05 * s), (x + .9 * s, y - .8 * s), (x - .9 * s, y - .8 * s)], hexc("#c58e42"))  # heavy lid
    f.line([(x - 1.0 * s, y), (x, y - .15 * s), (x + 1.0 * s, y)], .22 * s, INK, taper=False)
    for i in range(5):  # the long lashes Matsuge is named for
        t = i / 4
        bx = x - .9 * s + 1.8 * s * t
        f.line([(bx, y - .05 * s), (bx + front * (.2 + .5 * t) * s, y - (.9 + .3 * math.sin(math.pi * t)) * s), (bx + front * (.6 + .7 * t) * s, y - (1.0 + .2 * t) * s)], .14 * s, INK)
    f.ell(x - front * .3 * s, y + 1.0 * s, .6 * s, .3 * s, hexc("#f2a088"))  # blush


def camel(L, rel, baby=False):
    p = MATSUGE
    m = Mob(*L["tex"])
    rng = random.Random(p["seed"] + baby)
    k = .6 if baby else 1.0

    def fur(n, g):
        coat(g, p, rng, n=int(g.w * g.h * .25))

    for uv, d in [L["body"], L["base"]] + L["ears"]:
        m.flat(uv, d, fur)
    if L["hump"]:
        m.flat(*L["hump"], fur)
    w = m.box(*L["neck"])
    coat(w.f, p, rng, n=int(w.W * w.h * .25))
    # eyes on the sides of the head, just behind the muzzle; the face's front edge meets the north face
    es = 2.0 if not baby else 1.15
    ey = 2.7 if not baby else 2.0
    lash_eye_side(w.f, w.front - 2.3 * min(es, 1.6) / 1.6, ey, es, 1)
    lash_eye_side(w.f, w.east + 2.3 * min(es, 1.6) / 1.6, ey, es, -1)
    w.done(top=lambda g: fur("top", g), bottom=lambda g: fur("bottom", g))

    def muzzle(name, g):
        g.rect(0, 0, g.w, g.h, hexc(p["cream"]))
        if name == "north":  # big lips in a grin
            g.ell(g.w * .3, g.h * .3, .3 * k, .22 * k, INK)
            g.ell(g.w * .7, g.h * .3, .3 * k, .22 * k, INK)
            g.line([(g.w * .1, g.h * .62), (g.w * .5, g.h * .85), (g.w * .9, g.h * .62)], .5 * k, hexc("#c07a5a"))
            g.line([(g.w * .1, g.h * .62), (g.w * .5, g.h * .85), (g.w * .9, g.h * .62)], .14 * k, INK)
        elif name in ("west", "east"):
            g.line([(0, g.h * .72), (g.w, g.h * .62)], .16 * k, INK, taper=False)
        elif name == "top":
            g.rect(0, 0, g.w, g.h, hexc(p["light"]))
    m.flat(*L["muzzle"], muzzle)
    if L["tail"][1][2] == 0:
        uv, d = L["tail"]
        r = rects(uv, d)
        g = m.sheet.face(r["north"])
        g.rect(g.w * .3, 0, g.w * .7, g.h, hexc(p["fur"]))
        g.ell(g.w / 2, g.h * .9, g.w * .45, g.h * .12, hexc("#5a3a1c"))
        m.sheet.put(r["north"], g)
        g = m.sheet.face(r["south"])
        g.rect(g.w * .3, 0, g.w * .7, g.h, hexc(p["fur"]))
        g.ell(g.w / 2, g.h * .9, g.w * .45, g.h * .12, hexc("#5a3a1c"))
        m.sheet.put(r["south"], g)
    for uv, d in L["legs"]:
        w = m.box(uv, d)
        coat(w.f, p, rng, n=int(w.W * w.h * .2))
        w.f.ell(w.W / 2, w.h * .45, w.W * .6, .9 * k, hexc(p["dark"]))  # knobbly knee
        w.f.rect(0, w.h - 1.6 * k, w.W, w.h, hexc("#6a4a2a"))
        w.f.line([(0, w.h - 1.6 * k), (w.W, w.h - 1.6 * k)], .16, INK, taper=False)
        w.done(top=hexc(p["fur"]), bottom=hexc("#5a3a1c"))
    m.save(rel)


# lang names for the recast mobs (gen_words.py writes them), with the version each picture ships in:
# the zombies keep their names, they are still zombies; the camel is Matsuge only where it is drawn (26.4)
NAMES = {"iron_golem": ("Pacifista", None), "evoker": ("Admiral Kizaru", None), "drowned": ("Fish-Man", None),
         "guardian": ("Sea King", None), "elder_guardian": ("Elder Sea King", None), "camel": ("Matsuge", "26.4")}

WHAT = {
    "zombie": lambda: thriller_zombie(ZOMBIE, HUMAN, "zombie/zombie"),
    "husk": lambda: thriller_zombie(HUSK, HUMAN, "zombie/husk"),
    "frostbite": lambda: thriller_zombie(FROST, HUMAN4, "zombie/frostbite"),
    "zombie_baby": lambda: baby_zombie(ZOMBIE, "zombie/zombie_baby"),
    "husk_baby": lambda: baby_zombie(HUSK, "zombie/husk_baby"),
    "frostbite_baby": lambda: baby_zombie(FROST, "zombie/frostbite_baby"),
    "zombie_villager": lambda: zombie_villager("zombie_villager/zombie_villager"),
    "zombie_villager_baby": lambda: zombie_villager("zombie_villager/zombie_villager_baby", baby=True),
    "drowned": lambda: fish_man("zombie/drowned", HUMAN4),
    "drowned_outer": lambda: fish_outer("zombie/drowned_outer_layer", HUMAN4),
    "drowned_baby": lambda: fish_man("zombie/drowned_baby", BABY, baby=True),
    "drowned_outer_baby": lambda: fish_outer("zombie/drowned_outer_layer_baby", BABY),
    "iron_golem": pacifista,
    "iron_golem_crackiness": lambda: [pacifista_damage(lv, n) for lv, n in ((1, 2), (2, 4), (3, 7))],
    "guardian": lambda: sea_king(SEA_KING, "guardian/guardian"),
    "guardian_elder": lambda: sea_king(OLD_KING, "guardian/guardian_elder"),
    "evoker": evoker,
    "camel": lambda: camel(ADULT_CAMEL, "camel/camel"),
    "camel_baby": lambda: camel(BABY_CAMEL, "camel/camel_baby", baby=True),
}


def main(names):
    for n in names or WHAT:
        WHAT[n]()
    print(f"wrote {len(names or WHAT)} textures")


if __name__ == "__main__":
    main(sys.argv[1:])
