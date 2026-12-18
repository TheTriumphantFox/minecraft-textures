"""
op_canvas.py -- the drawing kit for paintings and flags: gen_items.py's ink-and-cel shapes on a canvas
of any size. Coordinates are output pixels; the canvas draws SS times larger and boxes down at the end.

  c = Canvas(256, 128)
  c.rect(0, 0, 256, 64, SKY)                # flat fills
  c.blob([(..), ..], col).ink(4)            # gen_items.Shape: paint, cel, rim, line, hatch, gloss, ink
  img = c.done()                            # opaque RGB(A) at 256 x 128

Scene pieces (sky bands, sea, clouds, ships, islands) live here so every painting shares one hand.
Nothing is random across runs: anything scattered is seeded from the painting's name.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFont

import gen_items as gi
from gen_items import INK, WHITE, curve, dark, disc, rgb, ribbon  # noqa: F401  (re-exported for the scripts)

SS = 3
SERIF = "/usr/share/fonts/noto/NotoSerifDisplay-Black.ttf"
SANS = "/usr/share/fonts/noto/NotoSans-Black.ttf"


def lite(c, f=.35):
    return tuple(int(v + (255 - v) * f) for v in c[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


class Canvas(gi.Art):
    def __init__(self, w, h, bg=None, ink=INK):
        self.w, self.h, self.ink_col = w, h, ink
        self.k = SS
        self.im = Image.new("RGBA", (w * SS, h * SS), bg or (0, 0, 0, 0))

    def rect(self, x0, y0, x1, y1, col):
        if x1 <= x0 or y1 <= y0:
            return
        ImageDraw.Draw(self.im).rectangle((x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), fill=col)

    def poly(self, pts, col, smooth=False):
        return self.shape(curve(pts) if smooth else pts, col)

    def text(self, s, x, y, h, col, font=SERIF, stretch=1.0, w=None):
        """Text centred on x, y with its ink h pixels tall; w caps the width."""
        ft = ImageFont.truetype(font, 240)
        b = ft.getbbox(s)
        im = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
        ImageDraw.Draw(im).text((-b[0], -b[1]), s, font=ft, fill=255)
        tw = im.width * h / im.height * stretch
        if w and tw > w:
            tw = w
        im = im.resize((max(1, round(tw * SS)), max(1, round(h * SS))), Image.LANCZOS)
        self.im.paste(Image.new("RGBA", im.size, col), (round(x * SS - im.width / 2), round(y * SS - im.height / 2)), im)

    def paste(self, img, x, y, w, h):
        """Another finished picture into the box x, y, w, h."""
        self.im.alpha_composite(img.convert("RGBA").resize((round(w * SS), round(h * SS)), Image.LANCZOS),
                                (round(x * SS), round(y * SS)))

    def done(self, alpha="opaque"):
        px = self.im.convert("RGBa").resize((self.w, self.h), Image.BOX).convert("RGBA")
        if alpha == "opaque":
            return px.convert("RGB").convert("RGBA")
        r, g, b, a = px.split()
        return Image.merge("RGBA", (r, g, b, a.point(lambda v: 255 if v >= 128 else 0)))


# ---------------------------------------------------------------- scene pieces

SKY = (rgb("8fd3ff"), rgb("bfe8ff"), rgb("e6f7ff"))
DUSK = (rgb("ff8a5c"), rgb("ffb46b"), rgb("ffe0a0"))
NIGHT = (rgb("1b2346"), rgb("2c3766"), rgb("434f86"))
SEA = (rgb("2f8fd8"), rgb("1f68b3"), rgb("8fd8ff"))
SEA_DUSK = (rgb("c25a5a"), rgb("7d3a55"), rgb("ffc08a"))
SEA_NIGHT = (rgb("1c2b55"), rgb("111a38"), rgb("6a7fc0"))


def sky(c, y1, bands=SKY):
    """Flat bands, darkest at the top, the way cel backgrounds do it."""
    n = len(bands)
    for i, col in enumerate(bands):
        c.rect(0, y1 * i / n, c.w, y1 * (i + 1) / n + 1, col)


def sun(c, x, y, r, col=rgb("fff3a8"), rays=None):
    if rays:
        for i in range(12):
            a = i * math.tau / 12
            c.shape([(x + math.cos(a - .09) * r * 1.2, y + math.sin(a - .09) * r * 1.2),
                     (x + math.cos(a) * r * 1.9, y + math.sin(a) * r * 1.9),
                     (x + math.cos(a + .09) * r * 1.2, y + math.sin(a + .09) * r * 1.2)], rays)
    c.shape(disc(x, y, r, 40), col)


def cloud(c, x, y, s, col=WHITE, lo=rgb("d6e6f5"), ink=True):
    pts = []
    for i in range(14):
        a = math.pi + i * math.pi / 13
        bump = 1 + .22 * math.sin(i * 2.7)
        pts.append((x + math.cos(a) * s * 1.6 * bump, y + math.sin(a) * s * .9 * bump))
    pts += [(x + s * 1.5, y + s * .25), (x - s * 1.5, y + s * .25)]
    sh = c.shape(curve(pts), col)
    sh.paint([(x - s * 2, y + s * .02), (x + s * 2, y + s * .02), (x + s * 2, y + s), (x - s * 2, y + s)], lo, smooth=False)
    if ink:
        sh.ink(max(1.5, s * .12))
    return sh


def sea(c, y0, cols=SEA, seed="sea", crest=True):
    """Sea from y0 down: two bands and a scatter of white crest strokes."""
    base, deep, foam = cols
    c.rect(0, y0, c.w, c.h, base)
    c.rect(0, y0 + (c.h - y0) * .55, c.w, c.h, deep)
    if crest:
        r = random.Random(seed)
        n = int(c.w * (c.h - y0) / 900) + 3
        for _ in range(n):
            x, y = r.uniform(0, c.w), r.uniform(y0 + 3, c.h - 2)
            ln = r.uniform(6, 16) * (.5 + (y - y0) / max(1, c.h - y0))
            c.stroke([(x - ln, y), (x - ln * .3, y - ln * .18), (x + ln * .3, y - ln * .18), (x + ln, y)], max(1.2, ln * .16), foam)
    c.rect(0, y0, c.w, y0 + 1.5, dark(base, .8))


def wave_band(c, y, col, amp=4, period=24, phase=0.0, fill_to=None):
    pts = [(x, y + amp * math.sin((x / period + phase) * math.tau)) for x in range(-4, c.w + 6, 3)]
    pts += [(c.w + 6, fill_to or c.h), (-4, fill_to or c.h)]
    return c.shape(pts, col)


def island(c, x, y, w, h, col=rgb("e9cf8a"), grass=rgb("5fbf4f")):
    sand = c.shape(curve([(x - w / 2, y), (x - w * .3, y - h * .5), (x, y - h * .62), (x + w * .3, y - h * .5), (x + w / 2, y)]) + [(x + w / 2, y + 2), (x - w / 2, y + 2)], col)
    sand.cel(dark(col, .82), max(2, h * .2)).ink(max(1.6, w * .02))
    return sand


def palm(c, x, y, s, lean=.25, trunk=rgb("a8743c"), leaf=rgb("3fa84a")):
    top = (x + s * lean, y - s)
    c.shape(ribbon([(x, y), (x + s * lean * .4, y - s * .5), top], lambda t: s * .07 * (1.1 - .4 * t)), trunk).ink(max(1.2, s * .03))
    for a in (-2.6, -2.0, -1.2, -.5, .2):
        tip = (top[0] + math.cos(a) * s * .55, top[1] + math.sin(a) * s * .35 + s * .12)
        mid = ((top[0] + tip[0]) / 2, min(top[1], tip[1]) - s * .1)
        c.shape(ribbon([top, mid, tip], lambda t: s * .09 * math.sin(math.pi * min(1, t + .1))), leaf).ink(max(1.2, s * .03))


def jolly_roger(c, x, y, s, col=WHITE, back=INK, hat=(rgb("f4cf5a"), rgb("d8262c")), ink=True, ink_col=None):
    """The Straw Hat skull at centre x, y, s across: bones crossed behind, the hat on top."""
    for sgn in (-1, 1):
        a, b = (x - s * .55 * sgn, y + s * .55), (x + s * .55 * sgn, y - s * .1)
        c.shape(ribbon([a, b], s * .07), col)
        for end in (a, b):
            for d in (-1, 1):
                c.shape(disc(end[0] + d * s * .06, end[1] + s * .03 * d * sgn, s * .08, 16), col)
    head = c.shape(curve([(x - s * .32, y + s * .02), (x - s * .3, y - s * .3), (x, y - s * .42), (x + s * .3, y - s * .3),
                          (x + s * .32, y + s * .02), (x + s * .18, y + s * .14), (x + s * .16, y + s * .3), (x - s * .16, y + s * .3),
                          (x - s * .18, y + s * .14)]), col)
    for d in (-1, 1):
        head.paint(disc(x + d * s * .13, y - s * .06, s * .085, 20), back, smooth=False)
    head.paint([(x, y + s * .04), (x - s * .04, y + s * .12), (x + s * .04, y + s * .12)], back, smooth=False)
    for t in (-.08, 0, .08):
        head.line([(x + t * s, y + s * .19), (x + t * s, y + s * .29)], max(1, s * .025), back, taper=False, smooth=False)
    if ink:
        head.ink(max(1.2, s * .04), ink_col)
    if hat:
        straw, band = hat
        crown = c.shape(curve([(x - s * .27, y - s * .3), (x - s * .24, y - s * .52), (x, y - s * .58), (x + s * .24, y - s * .52), (x + s * .27, y - s * .3)]) +
                        [(x + s * .27, y - s * .26), (x - s * .27, y - s * .26)], straw)
        crown.paint([(x - s * .4, y - s * .4), (x + s * .4, y - s * .4), (x + s * .4, y - s * .3), (x - s * .4, y - s * .3)], band, smooth=False)
        if ink:
            crown.ink(max(1.2, s * .035), ink_col)
        brim = c.shape(curve([(x - s * .5, y - s * .28), (x, y - s * .35), (x + s * .5, y - s * .28), (x, y - s * .2)]), straw).cel(dark(straw), s * .04)
        if ink:
            brim.ink(max(1.2, s * .035), ink_col)
