"""
gen_mobs.py -- hand-drawn replacements for the cow and chicken textures.

Cows become reindeer. Chickens become a fan-art take on Tony Tony Chopper, for personal use. A resource pack cannot change a
mob's boxes, so the likeness works with what the models offer, read from the game's own model classes (models.json):
  * mob textures honour transparency, so the chicken's beak box is hidden and its 2x2x2 wattle becomes the blue nose
  * the cold chicken's 6-wide hat box becomes the top hat, with antlers cut out of its outer columns
  * the warm and cold cows' larger horn boxes become the antlers; the temperate cow's tiny horns are the best it has

Writes to hand_mobs/entity/... ; the pack build copies from there.
Usage: python3 gen_mobs.py
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
MODELS = json.loads((HERE / "tools/mob_models.json").read_text())
OUT = HERE / "hand_mobs/entity"
SS = 3
INK = (21, 17, 15, 255)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def rects(uv, d):
    u, v = uv
    w, h, dp = d
    return {"top": (u + dp, v, w, dp), "bottom": (u + dp + w, v, w, dp), "west": (u, v + dp, dp, h),
            "north": (u + dp, v + dp, w, h), "east": (u + dp + w, v + dp, dp, h), "south": (u + dp + w + dp, v + dp, w, h)}


class Face:
    """One box face. All coordinates are in voxels, with the origin at the face's top left."""

    def __init__(self, w, h, S, fill=None):
        self.w, self.h, self.k = w, h, S * SS
        self.im = Image.new("RGBA", (max(1, round(w * self.k)), max(1, round(h * self.k))), (0, 0, 0, 0) if fill is None else fill)
        self.d = ImageDraw.Draw(self.im)

    def pts(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def poly(self, pts, col):
        self.d.polygon(self.pts(pts), fill=col)

    def rect(self, x0, y0, x1, y1, col):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)

    def ell(self, cx, cy, rx, ry, col):
        self.poly([(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in np.linspace(0, math.tau, 28)[:-1]], col)

    def line(self, pts, w, col=INK, taper=True):
        """A brush stroke, w voxels wide at its fattest."""
        pts = list(pts)
        n = len(pts)
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            ax, ay = pts[max(i - 1, 0)]
            bx, by = pts[min(i + 1, n - 1)]
            tx, ty = bx - ax, by - ay
            ln = math.hypot(tx, ty) or 1
            t = i / max(n - 1, 1)
            half = w / 2 * ((.3 + .7 * math.sin(math.pi * t)) if taper else 1)
            left.append((x - ty / ln * half, y + tx / ln * half))
            right.append((x + ty / ln * half, y - tx / ln * half))
        self.poly(left + right[::-1], col)

    def clear(self, pts):
        self.poly(pts, (0, 0, 0, 0))

    def hatch(self, x, y, ln=.5, n=3, gap=.2, w=.09, col=INK):
        for i in range(n):
            k = ln * (1 - .15 * i)
            self.line([(x + i * gap, y), (x + i * gap + k * .5, y - k * .5), (x + i * gap + k, y - k)], w, col)

    def fur(self, rng, n, col, ln=.55, w=.13):
        """Short curved fur flicks, in a tone of the coat."""
        for _ in range(n):
            x, y = rng.uniform(0, self.w), rng.uniform(0, self.h)
            s = rng.choice((-1, 1)) * ln * rng.uniform(.7, 1.2)
            self.line([(x, y), (x + s * .4, y + ln * .35), (x + s, y + ln * .45)], w, col)


class Sheet:
    def __init__(self, w, h, S):
        self.S = S
        self.im = Image.new("RGBA", (w * S * SS, h * S * SS), (0, 0, 0, 0))

    def face(self, rect, fill=None):
        return Face(rect[2], rect[3], self.S, fill)

    def put(self, rect, f, flip=False):
        im = f.im.transpose(Image.FLIP_LEFT_RIGHT) if flip else f.im
        self.im.paste(im, (round(rect[0] * self.S * SS), round(rect[1] * self.S * SS)))

    def box(self, uv, d, fn):
        """fn(name, face) paints each of the six faces."""
        for name, r in rects(uv, d).items():
            if r[2] <= 0 or r[3] <= 0:
                continue
            f = self.face(r)
            fn(name, f)
            self.put(r, f)

    def save(self, rel, cutout=True):
        out = self.im.reduce(SS)
        a = np.array(out)
        # no dark fringe under transparent pixels when the game makes mipmaps
        a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
        p = OUT / f"{rel}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(a, "RGBA").save(p)


def cubes(model, part):
    for p in MODELS[model]["parts"]:
        if p["part"] == "root/" + part:
            return p["cubes"]
    return []


# ---------------------------------------------------------------- reindeer
TEMPERATE = {"fur": "#8d5a30", "dark": "#62391b", "light": "#b07c46", "cream": "#f2e2c1", "antler": "#efdcae", "antler_lo": "#b6935c", "seed": 1}
WARM = {"fur": "#ad7238", "dark": "#7c4c20", "light": "#cf9a58", "cream": "#f7e8c6", "antler": "#f2dfb0", "antler_lo": "#bb9860", "seed": 2}
COLD = {"fur": "#6d4426", "dark": "#472a14", "light": "#8d623a", "cream": "#ece0cb", "antler": "#efe2c2", "antler_lo": "#ac9468", "seed": 3}


def coat(f, p, rng, n=None):
    f.rect(0, 0, f.w, f.h, hexc(p["fur"]))
    f.fur(rng, n if n is not None else int(f.w * f.h * .5), hexc(p["dark"]))
    f.fur(rng, int(f.w * f.h * .16), hexc(p["light"]))


def antler_mark(f, x, y, s, side, p):
    """A branching antler painted flat on a face: base at x,y, growing up and away."""
    col, lo = hexc(p["antler"]), hexc(p["antler_lo"])
    main = [(x, y), (x + side * .35 * s, y - .9 * s), (x + side * .95 * s, y - 1.55 * s), (x + side * 1.2 * s, y - 2.4 * s)]
    tines = [[(x + side * .34 * s, y - .85 * s), (x - side * .3 * s, y - 1.55 * s)], [(x + side * .9 * s, y - 1.5 * s), (x + side * .35 * s, y - 2.3 * s)]]
    for ln in [main] + tines:
        f.line(ln, .62 * s, INK, taper=False)
    for ln in [main] + tines:
        f.line(ln, .36 * s, col, taper=False)
    f.line([(q[0] + .07 * s, q[1] + .03 * s) for q in main], .1 * s, lo, taper=False)


def reindeer_head(sheet, uv, d, p, rng, antler_scale=1.0):
    w, h, _ = d

    def paint(name, f):
        coat(f, p, rng, n=int(f.w * f.h * .28))
        if name == "north":
            cx = w / 2
            f.ell(cx, h * .92, w * .46, h * .46, hexc(p["light"]))  # paler face
            # a pale blaze down the nose
            f.poly([(cx - w * .1, h * .22), (cx + w * .1, h * .22), (cx + w * .17, h * .7), (cx - w * .17, h * .7)], hexc(p["cream"]))
            for side in (-1, 1):
                ex, ey = cx + side * w * .29, h * .46
                f.ell(ex, ey, w * .14, h * .15, INK)
                f.ell(ex, ey, w * .105, h * .11, hexc("#2a1610"))
                f.ell(ex - w * .035, ey - h * .05, w * .045, h * .05, (255, 255, 255, 255))
                f.line([(ex - side * w * .15, ey - h * .17), (ex, ey - h * .23), (ex + side * w * .17, ey - h * .13)], .3, INK)
            if antler_scale:
                for side in (-1, 1):
                    antler_mark(f, cx + side * w * .3, h * .34, 1.2 * antler_scale, side, p)
        elif name == "top":
            for side in (-1, 1):
                x0 = w / 2 + side * w * .28
                f.line([(x0, f.h * .95), (x0 + side * .2, f.h * .5), (x0 + side * .7, f.h * .1)], .75, INK, taper=False)
                f.line([(x0, f.h * .95), (x0 + side * .2, f.h * .5), (x0 + side * .7, f.h * .1)], .42, hexc(p["antler"]), taper=False)
        elif name in ("west", "east"):
            f.ell(f.w * .62 if name == "west" else f.w * .38, f.h * .36, .95, .62, hexc(p["dark"]))  # the ear patch
            f.ell(f.w * .62 if name == "west" else f.w * .38, f.h * .36, .55, .32, hexc("#d99a7c"))
            f.hatch(f.w * .25, f.h * .86, ln=.8)

    sheet.box(uv, d, paint)


def snout(sheet, uv, d, p):
    w, h, _ = d

    def paint(name, f):
        f.rect(0, 0, f.w, f.h, hexc(p["cream"]))
        if name == "north":
            f.ell(w / 2, h * .34, w * .25, h * .3, INK)  # big dark nose
            f.ell(w / 2 - w * .07, h * .25, w * .07, h * .08, hexc("#7f7f8c"))
            f.line([(w / 2, h * .62), (w / 2, h * .78)], .2, INK, taper=False)
            f.line([(w * .24, h * .72), (w * .38, h * .9), (w / 2, h * .78), (w * .62, h * .9), (w * .76, h * .72)], .24, INK)
        elif name == "top":
            f.rect(0, 0, f.w, f.h, hexc(p["light"]))

    sheet.box(uv, d, paint)


def bone(sheet, uv, d, p, mirror=False):
    """A horn box drawn as antler: only the antler shape is opaque, so the silhouette forks."""
    col, lo = hexc(p["antler"]), hexc(p["antler_lo"])

    def shape(f, pts_list, w):
        for ln in pts_list:
            f.line(ln, w + .3, INK, taper=False)
        for ln in pts_list:
            f.line(ln, w, col, taper=False)

    def paint(name, f):
        W, H = f.w, f.h
        if name in ("top", "bottom"):
            f.rect(0, 0, W, H, lo)
            return
        if W > H:  # a sideways arm with tines rising from it
            shape(f, [[(0, H * .68), (W, H * .68)], [(W * .3, H * .68), (W * .42, H * .1)], [(W * .7, H * .68), (W * .86, H * .1)]], H * .3)
        elif H > W:  # an upright post that forks at its tip
            shape(f, [[(W / 2, H), (W / 2, H * .34)], [(W / 2, H * .42), (W * .1, H * .03)], [(W / 2, H * .42), (W * .9, H * .03)]], W * .34)
        else:  # a short tip
            f.poly([(W * .08, H), (W * .92, H), (W * .68, H * .1), (W * .32, H * .1)], INK)
            f.poly([(W * .24, H), (W * .76, H), (W * .58, H * .22), (W * .42, H * .22)], col)

    sheet.box(uv, d, paint)


def long_antler(sheet, uv, d, p):
    """The cold cow's long horn. It runs along the head, so tines are cut out of its long faces."""

    def paint(name, f):
        f.rect(0, 0, f.w, f.h, hexc(p["antler"]))
        f.rect(f.w * .6, 0, f.w, f.h, hexc(p["antler_lo"]))
        if name in ("west", "east", "north", "south"):
            # notches between the tines along the length of the antler
            for y in (1.5, 3.2, 4.9):
                f.clear([(0, y), (f.w * .62, y + .32), (0, y + .64)])
            f.line([(f.w * .72, 0), (f.w * .72, f.h)], .14, INK, taper=False)

    sheet.box(uv, d, paint)


def leg(sheet, uv, d, p, rng):
    w, h, _ = d

    def paint(name, f):
        coat(f, p, rng, n=int(f.w * f.h * .35))
        if name in ("west", "east", "north", "south"):
            k = h / 12
            f.rect(0, h - 4.2 * k, f.w, h - 1.6 * k, hexc(p["cream"]))
            f.rect(0, h - 1.6 * k, f.w, h, hexc("#2c1c14"))
            f.line([(0, h - 1.65 * k), (f.w, h - 1.65 * k)], .2 * k, INK, taper=False)
            f.hatch(f.w * .15, h * .28, ln=.7, n=3)
        elif name == "bottom":
            f.rect(0, 0, f.w, f.h, hexc("#2c1c14"))

    sheet.box(uv, d, paint)


def body_side(sheet, r, p, rng, flip):
    """Drawn with the back on the left and the belly on the right, the head end at the top."""
    f = sheet.face(r)
    W, H = f.w, f.h
    coat(f, p, rng)
    f.rect(0, 0, W * .2, H, hexc(p["dark"]))
    f.fur(rng, 10, hexc(p["fur"]))
    # the pale belly, with a wavy edge
    edge = [(W * (.74 + .05 * math.sin(i * 1.1)), H * i / 24) for i in range(25)]
    f.poly(edge + [(W, H), (W, 0)], hexc(p["cream"]))
    f.line(edge, .22, INK, taper=False)
    # the pale mane at the neck, and the white rump
    f.poly([(W * .15, 0), (W, 0), (W, H * .17), (W * .5, H * .2), (W * .2, H * .13)], hexc(p["cream"]))
    f.poly([(W * .1, H), (W, H), (W, H * .86), (W * .4, H * .83), (W * .1, H * .9)], hexc(p["cream"]))
    for i in range(6):
        x = W * .22 + i * W * .13
        f.line([(x, H * .19 + (i % 2) * .15), (x + .15, H * .27 + (i % 2) * .15)], .22, INK)
    f.hatch(W * .36, H * .55, ln=1.4, n=5, gap=.36, w=.17)
    f.hatch(W * .28, H * .3, ln=1.0, n=3, gap=.3, w=.14)
    sheet.put(r, f, flip=flip)


def reindeer_body(sheet, uv, d, p, rng):
    r = rects(uv, d)
    body_side(sheet, r["west"], p, rng, False)
    body_side(sheet, r["east"], p, rng, True)
    f = sheet.face(r["north"], hexc(p["cream"]))  # belly
    f.fur(rng, 14, hexc(p["antler_lo"]))
    sheet.put(r["north"], f)
    f = sheet.face(r["south"])  # back, with a dark line along the spine
    coat(f, p, rng)
    f.rect(f.w * .44, 0, f.w * .56, f.h, hexc(p["dark"]))
    f.rect(0, f.h * .86, f.w, f.h, hexc(p["cream"]))
    f.rect(0, 0, f.w, f.h * .14, hexc(p["cream"]))
    sheet.put(r["south"], f)
    f = sheet.face(r["top"], hexc(p["cream"]))  # chest; back of the animal at the image top
    f.rect(0, 0, f.w, f.h * .35, hexc(p["fur"]))
    f.fur(rng, 22, hexc(p["antler_lo"]))
    for i in range(7):
        x = f.w * (i + .5) / 7
        f.line([(x - .3, f.h * .34), (x, f.h * .5), (x + .3, f.h * .34)], .25, INK)
    sheet.put(r["top"], f)
    f = sheet.face(r["bottom"], hexc(p["cream"]))  # rump, with a small tail
    f.ell(f.w / 2, f.h * .18, 1.2, 1.5, hexc(p["fur"]))
    f.line([(f.w / 2 - 1.2, f.h * .2), (f.w / 2, f.h * .36), (f.w / 2 + 1.2, f.h * .2)], .25, INK)
    sheet.put(r["bottom"], f)


def udder_as_tuft(sheet, uv, d, p, rng):
    def paint(name, f):
        f.rect(0, 0, f.w, f.h, hexc(p["cream"]))
        f.fur(rng, 3, hexc(p["antler_lo"]), ln=.35)

    sheet.box(uv, d, paint)


def shaggy_coat(sheet, uv, d, p, rng):
    """The cold cow's outer shell: a heavy coat that hangs off the back in a ragged fringe, with a pale mane."""
    r = rects(uv, d)

    def fringe(f, flip):
        W, H = f.w, f.h
        pts = [(0, 0)]
        n = 10
        for i in range(n + 1):
            y = H * i / n
            pts.append((W * (.56 if i % 2 else .66) + rng.uniform(-.25, .25), y))
        pts.append((0, H))
        f.poly(pts, hexc(p["dark"]))
        inner = [(x * .86, y) for x, y in pts]
        f.poly(inner, hexc(p["fur"]))
        f.fur(rng, 26, hexc(p["dark"]))
        # pale mane at the neck
        f.poly([(0, 0), (W, 0), (W, H * .19), (W * .66, H * .24), (W * .3, H * .17), (0, H * .15)], hexc(p["cream"]))
        for i in range(7):
            x = W * (i + .5) / 7
            f.line([(x - .22, H * .19 + (i % 2) * .15), (x + .22, H * .26 + (i % 2) * .15)], .24, INK)
        f.hatch(W * .1, H * .6, ln=1.2, n=4, gap=.34, w=.16)

    for name, flip in (("west", False), ("east", True)):
        f = sheet.face(r[name])
        fringe(f, flip)
        sheet.put(r[name], f, flip=flip)
    f = sheet.face(r["south"])
    coat(f, p, rng)
    f.rect(f.w * .44, 0, f.w * .56, f.h, hexc(p["dark"]))
    f.rect(0, 0, f.w, f.h * .15, hexc(p["cream"]))
    sheet.put(r["south"], f)
    f = sheet.face(r["top"], hexc(p["cream"]))
    f.fur(rng, 20, hexc(p["antler_lo"]))
    for i in range(7):
        x = f.w * (i + .5) / 7
        f.line([(x - .3, f.h * .7), (x, f.h * .92), (x + .3, f.h * .7)], .25, INK)
    sheet.put(r["top"], f)
    f = sheet.face(r["bottom"])
    f.poly([(0, 0), (f.w, 0), (f.w, f.h * .5), (0, f.h * .5)], hexc(p["fur"]))
    sheet.put(r["bottom"], f)


def reindeer(model, p, rel):
    rng = random.Random(p["seed"])
    tex = MODELS[model]["tex"]
    s = Sheet(tex[0], tex[1], 8)
    head = cubes(model, "head")
    large_horns = model in ("WarmCowModel", "ColdCowModel")
    for c in head:
        d = c["d"]
        if d == [8.0, 8.0, 6.0]:
            reindeer_head(s, c["uv"], d, p, rng, antler_scale=.55 if large_horns else 1.0)
        elif d == [6.0, 3.0, 1.0]:
            snout(s, c["uv"], d, p)
        else:
            bone(s, c["uv"], d, p)
    if model == "ColdCowModel":
        for part in ("head/right_horn", "head/left_horn"):
            for c in cubes(model, part):
                long_antler(s, c["uv"], c["d"], p)
    leg(s, cubes(model, "right_front_leg")[0]["uv"], cubes(model, "right_front_leg")[0]["d"], p, rng)
    for c in cubes(model, "body"):
        if c["d"] == [4.0, 6.0, 1.0]:
            udder_as_tuft(s, c["uv"], c["d"], p, rng)
        elif c["grow"]:
            shaggy_coat(s, c["uv"], c["d"], p, rng)
        else:
            reindeer_body(s, c["uv"], c["d"], p, rng)
    s.save(rel)


def calf(p, rel):
    """Calves are fawns: paler, with white spots."""
    rng = random.Random(p["seed"] + 10)
    model = "BabyCowModel"
    s = Sheet(64, 64, 8)
    q = dict(p, fur=p["light"], dark=p["fur"])

    def spots(f, n):
        for _ in range(n):
            f.ell(rng.uniform(.5, f.w - .5), rng.uniform(.5, f.h - .5), .42, .36, hexc("#fff6e2"))

    for c in cubes(model, "head"):
        d = c["d"]
        if d == [6.0, 6.0, 5.0]:
            reindeer_head(s, c["uv"], d, q, rng, antler_scale=0)
        elif d == [4.0, 3.0, 1.0]:
            snout(s, c["uv"], d, p)
        else:
            bone(s, c["uv"], d, p)
    for part in ("right_front_leg", "left_front_leg", "right_hind_leg", "left_hind_leg"):
        c = cubes(model, part)[0]
        leg(s, c["uv"], c["d"], q, rng)
    c = cubes(model, "body")[0]

    def paint(name, f):
        coat(f, q, rng, n=int(f.w * f.h * .3))
        if name == "bottom":
            f.rect(0, 0, f.w, f.h, hexc(p["cream"]))
        elif name in ("north", "south"):
            f.rect(0, f.h * .55, f.w, f.h, hexc(p["cream"]))
        else:
            spots(f, int(f.w * f.h * .1))
            if name in ("west", "east"):
                f.rect(0, f.h * .78, f.w, f.h, hexc(p["cream"]))
                f.line([(0, f.h * .78), (f.w, f.h * .78)], .2, INK, taper=False)

    s.box(c["uv"], c["d"], paint)
    s.save(rel)


# ---------------------------------------------------------------- Chopper
FUR, FUR_DK, FUR_LT = hexc("#b8763d"), hexc("#8a5226"), hexc("#d79a5f")
MUZZLE = hexc("#f5dcae")
HAT, HAT_DK, HAT_LT = hexc("#f2699f"), hexc("#c53f7c"), hexc("#ffa6c8")
NOSE, NOSE_LT, NOSE_DK = hexc("#2f83ea"), hexc("#a4d4ff"), hexc("#1a55ad")
SHORTS, SHORTS_DK = hexc("#3a6fd8"), hexc("#264a9c")
HOOF = hexc("#5b3a22")
ANTLER, ANTLER_LO = hexc("#7b4a24"), hexc("#a8713d")
WHITE = (255, 255, 255, 255)


def hat_cross(f, cx, cy, r):
    """The white cross on the front of the hat."""
    for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        f.line([(cx + a[0] * r, cy + a[1] * r * .8), (cx + b[0] * r, cy + b[1] * r * .8)], r * .78, INK, taper=False)
    for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        f.line([(cx + a[0] * r, cy + a[1] * r * .8), (cx + b[0] * r, cy + b[1] * r * .8)], r * .46, WHITE, taper=False)


def eye(f, x, y, s):
    """Big, black and round, with two highlights."""
    f.ell(x, y, .5 * s, .68 * s, INK)
    f.ell(x - .14 * s, y - .24 * s, .19 * s, .24 * s, WHITE)
    f.ell(x + .16 * s, y + .22 * s, .09 * s, .11 * s, WHITE)


def chopper_head(sheet, uv, d, hat_box):
    """hat_box: the model also has the separate hat box, which covers the top two rows."""
    band = 2.15

    def paint(name, f):
        W, H = f.w, f.h
        f.rect(0, 0, W, H, FUR)
        if name == "bottom":
            return
        if name == "top":
            f.rect(0, 0, W, H, HAT)
            f.ell(W * .4, H * .4, W * .25, H * .22, HAT_LT)
            return
        f.fur(random.Random(hash_name(name)), 3, FUR_DK, ln=.3, w=.08)
        f.rect(0, 0, W, band, HAT)
        f.rect(0, band - .34, W, band, HAT_DK)
        f.line([(0, band), (W, band)], .14, INK, taper=False)
        if name == "north":
            f.ell(W / 2, H * .8, W * .5, H * .36, MUZZLE)
            f.rect(0, band, W, band + .08, INK)
            if not hat_box:
                hat_cross(f, W / 2, 1.02, .56)
            eye(f, W * .23, 3.05, 1.0)
            eye(f, W * .77, 3.05, 1.0)
            # a smile either side of the nose
            f.line([(.12, 4.55), (.42, 5.1), (.95, 5.25)], .13)
            f.line([(W - .12, 4.55), (W - .42, 5.1), (W - .95, 5.25)], .13)
        elif name in ("west", "east"):
            # antlers painted on the side, branching up over the hat
            mx = W / 2
            f.line([(mx, 3.5), (mx, 2.0), (mx + .5, 1.0)], .42, INK, taper=False)
            f.line([(mx, 3.5), (mx, 2.0), (mx + .5, 1.0)], .24, ANTLER_LO, taper=False)
            f.line([(mx, 2.1), (mx - .65, 1.25)], .36, INK, taper=False)
            f.line([(mx, 2.1), (mx - .65, 1.25)], .2, ANTLER_LO, taper=False)
        elif name == "south":
            f.hatch(.6, H - .4, ln=.8, n=3, gap=.26, w=.1)

    sheet.box(uv, d, paint)


def hash_name(name):
    return sum(ord(c) for c in name)


def blue_nose(sheet, uv, d):
    """Rounded by cutting the corners off each face."""

    def paint(name, f):
        W, H = f.w, f.h
        f.rect(0, 0, W, H, NOSE)
        if name in ("bottom", "south"):
            f.rect(0, 0, W, H, NOSE_DK)
        else:
            f.poly([(0, H * .66), (W, H * .66), (W, H), (0, H)], NOSE_DK)
        if name in ("north", "top"):
            f.ell(W * .32, H * .28, W * .13, H * .11, NOSE_LT)
        c = min(W, H) * .12
        for cx, cy, sx, sy in ((0, 0, 1, 1), (W, 0, -1, 1), (0, H, 1, -1), (W, H, -1, -1)):
            f.clear([(cx, cy), (cx + sx * c, cy), (cx, cy + sy * c)])

    sheet.box(uv, d, paint)


def top_hat(sheet, uv, d):
    """The cold chicken's hat box. The middle four columns are the hat; the outer columns are cut-out antlers."""

    def antlers(f):
        for x0, side in ((1, -1), (5, 1)):
            base = (x0, 2.6)
            main = [base, (x0 + side * .5, 1.9), (x0 + side * .78, .85)]
            tine = [(x0 + side * .45, 1.95), (x0 + side * .1, 1.0)]
            for ln in (main, tine):
                f.line(ln, .42, INK, taper=False)
            for ln in (main, tine):
                f.line(ln, .22, ANTLER_LO, taper=False)

    def paint(name, f):
        W, H = f.w, f.h
        if name in ("west", "east"):
            return  # stays transparent
        if name == "north" or name == "south":
            antlers(f)
            f.rect(1, 0, 5, H, HAT)
            f.rect(1, 0, 1.12, H, INK)
            f.rect(4.88, 0, 5, H, INK)
            f.rect(1, 0, 5, .12, INK)
            f.rect(1, H - .48, 5, H, HAT_DK)
            if name == "north":
                hat_cross(f, W / 2, 1.2, .72)
        elif name == "top":
            f.rect(1, 0, 5, H, HAT)
            f.ell(2.6, H * .4, 1.0, H * .24, HAT_LT)
        else:
            f.rect(1, 0, 5, H, HAT_DK)

    sheet.box(uv, d, paint)


def chopper_body(sheet, uv, d):
    r = rects(uv, d)
    waist = d[1] * .54

    def side(rc, flip):
        f = sheet.face(rc)
        W, H = f.w, f.h
        f.rect(0, 0, W, H, FUR)
        f.fur(random.Random(rc[0] + 7), 7, FUR_DK, ln=.4, w=.1)
        f.poly([(W * .62, 0), (W, 0), (W, waist), (W * .7, waist)], MUZZLE)  # pale tummy
        f.rect(0, waist, W, H, SHORTS)
        f.rect(0, waist, W, waist + .4, SHORTS_DK)
        f.line([(0, waist), (W, waist)], .16, INK, taper=False)
        f.hatch(W * .3, H - .4, ln=1.0, n=3, gap=.3, w=.13)
        sheet.put(rc, f, flip=flip)

    side(r["west"], False)
    side(r["east"], True)
    f = sheet.face(r["north"], MUZZLE)
    f.rect(0, waist, f.w, f.h, SHORTS)
    f.line([(0, waist), (f.w, waist)], .16, INK, taper=False)
    sheet.put(r["north"], f)
    f = sheet.face(r["south"], FUR)
    f.fur(random.Random(5), 7, FUR_DK, ln=.4, w=.1)
    f.rect(0, waist, f.w, f.h, SHORTS)
    f.line([(0, waist), (f.w, waist)], .16, INK, taper=False)
    sheet.put(r["south"], f)
    f = sheet.face(r["top"], MUZZLE)  # chest
    f.rect(0, 0, f.w, f.h * .25, FUR)
    f.line([(.5, f.h * .3), (f.w / 2, f.h * .42), (f.w - .5, f.h * .3)], .15, INK)
    sheet.put(r["top"], f)
    f = sheet.face(r["bottom"], SHORTS)
    f.ell(f.w / 2, f.h * .3, .75, .75, FUR)  # the tail
    f.line([(f.w / 2 - .7, f.h * .36), (f.w / 2, f.h * .5), (f.w / 2 + .7, f.h * .36)], .13, INK)
    sheet.put(r["bottom"], f)


def chopper_limb(sheet, uv, d, shorts_rows=0.0):
    def paint(name, f):
        f.rect(0, 0, f.w, f.h, FUR)
        if name == "bottom":
            f.rect(0, 0, f.w, f.h, HOOF)
        elif name == "top":
            f.rect(0, 0, f.w, f.h, SHORTS if shorts_rows else FUR)
        else:
            if shorts_rows:
                f.rect(0, 0, f.w, shorts_rows, SHORTS)
                f.line([(0, shorts_rows), (f.w, shorts_rows)], .12, INK, taper=False)
            f.rect(0, f.h - 1.05, f.w, f.h, HOOF)
            f.line([(0, f.h - 1.05), (f.w, f.h - 1.05)], .12, INK, taper=False)

    sheet.box(uv, d, paint)


def chopper(model, rel):
    s = Sheet(64, 32, 8)
    head = cubes(model, "head")
    has_hat = any(c["d"] == [6.0, 3.0, 4.0] for c in head)
    chopper_head(s, head[0]["uv"], head[0]["d"], has_hat)
    if has_hat:
        hat = next(c for c in head if c["d"] == [6.0, 3.0, 4.0])
        top_hat(s, hat["uv"], hat["d"])
    # the beak box stays transparent; the wattle box is the nose
    c = cubes(model, "head/red_thing")[0]
    blue_nose(s, c["uv"], c["d"])
    c = cubes(model, "left_leg")[0]
    chopper_limb(s, c["uv"], c["d"], shorts_rows=1.6)
    c = cubes(model, "right_wing")[0]
    chopper_limb(s, c["uv"], c["d"])
    for c in cubes(model, "body"):
        if c["d"] == [6.0, 8.0, 6.0]:
            chopper_body(s, c["uv"], c["d"])
    s.save(rel)


def chopper_baby(rel):
    """The chick is one 4x4x4 box with a small nose box: a tiny, nearly all-head Chopper."""
    import io
    import zipfile
    s = Sheet(16, 16, 16)
    jar = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
    with zipfile.ZipFile(jar) as z:
        v = Image.open(io.BytesIO(z.read("assets/minecraft/textures/entity/chicken/chicken_temperate_baby.png"))).convert("RGBA")
    # legs and wings: vanilla's shapes, recoloured
    a = np.array(v)
    vis = a[..., 3] > 0
    a[vis, :3] = FUR[:3]
    k = 16 * SS
    s.im.paste(Image.fromarray(a, "RGBA").resize((16 * k, 16 * k), Image.NEAREST), (0, 0))
    body = cubes("BabyChickenModel", "body")
    main = next(c for c in body if c["d"] == [4.0, 4.0, 4.0])
    nose = next(c for c in body if c["d"] == [2.0, 1.0, 1.0])

    def paint(name, f):
        W, H = f.w, f.h
        f.rect(0, 0, W, H, FUR)
        if name == "bottom":
            return
        if name == "top":
            f.rect(0, 0, W, H, HAT)
            f.ell(W * .4, H * .4, W * .25, H * .22, HAT_LT)
            return
        f.rect(0, 0, W, 1.3, HAT)
        f.rect(0, 1.05, W, 1.3, HAT_DK)
        f.line([(0, 1.3), (W, 1.3)], .1, INK, taper=False)
        if name == "north":
            f.ell(W / 2, H * .95, W * .42, H * .34, MUZZLE)
            hat_cross(f, W / 2, .56, .36)
            eye(f, W * .15, 2.05, .78)
            eye(f, W * .85, 2.05, .78)

    s.box(main["uv"], main["d"], paint)
    blue_nose(s, nose["uv"], nose["d"])
    s.save(rel)


def main():
    reindeer("CowModel", TEMPERATE, "cow/cow_temperate")
    reindeer("WarmCowModel", WARM, "cow/cow_warm")
    reindeer("ColdCowModel", COLD, "cow/cow_cold")
    calf(TEMPERATE, "cow/cow_temperate_baby")
    calf(WARM, "cow/cow_warm_baby")
    calf(COLD, "cow/cow_cold_baby")
    chopper("AdultChickenModel", "chicken/chicken_temperate")
    chopper("AdultChickenModel", "chicken/chicken_warm")
    chopper("ColdChickenModel", "chicken/chicken_cold")
    for v in ("temperate", "warm", "cold"):
        chopper_baby(f"chicken/chicken_{v}_baby")
    print("wrote", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.png")))


if __name__ == "__main__":
    main()
