"""
mat_soft.py -- wood, growth, sediment, manufactured and organic archetypes.

Same contract as mat_core: f(size, rng, pal) -> tileable PIL image.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mcgen import LIGHT, S, Wrap, blob, fbm, hsl, lerp3, mixrgb, noise, shade
from mat_core import (base_field, bricks, cracks, grain, patch_light, ramp,
                      rock, speckle, to_img)

TAU = math.tau


# ------------------------------------------------------------------ wood ---
def planks(size, rng, pal):
    """Boards with lengthwise grain, knots, and lit/shadowed seams."""
    rows = pal.get("rows", 4)
    h = size / rows
    img = to_img(base_field(size, rng, pal["ramp"], pal.get("oct", ((1 / 6, 1), (1 / 3, .5))),
                            pal.get("warp", .12)), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    # grain: long shallow waves, tone varying along the board
    for _ in range(int(pal.get("grain_n", .09) * size * size / rows) * rows // 6):
        r0 = rng.randrange(rows)
        y0 = r0 * h + rng.uniform(h * .12, h * .88)
        amp = rng.uniform(.5, h * .10)
        per = rng.uniform(size * .3, size * 1.1)
        ph = rng.uniform(0, TAU)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.15, .95))), rng.uniform(.78, 1.18))
        pts = [(x, y0 + amp * math.sin(x / per * TAU + ph)) for x in range(0, size + 1, 4)]
        d.line(pts, fill=c, width=1)
    # knots
    for _ in range(pal.get("knots", 2)):
        x, y = rng.uniform(0, size), (rng.randrange(rows) + .5) * h + rng.uniform(-h * .2, h * .2)
        r = rng.uniform(size * .018, size * .045)
        for k in range(4, 0, -1):
            rr = r * k / 4
            c = shade(hsl(*ramp(pal["ramp"], .2 + .1 * k)), 1.0 + .1 * (k % 2) - .18)
            d.ellipse([x - rr * 1.5, y - rr, x + rr * 1.5, y + rr], outline=c, width=1)
    # seams between boards
    for r in range(rows):
        y = r * h
        dark = shade(hsl(*ramp(pal["ramp"], .12)), .62)
        lit = shade(hsl(*ramp(pal["ramp"], .95)), 1.16, 5)
        wr.around(0, y, 4, lambda px, py, dark=dark: d.line(
            [(px, py), (px + size, py)], fill=dark, width=2))
        wr.around(0, y + 2, 4, lambda px, py, lit=lit: d.line(
            [(px, py), (px + size, py)], fill=lit, width=1))
    return grain(patch_light(img, rng, .07), rng, pal.get("grain", 2.4))


def log_side(size, rng, pal):
    """Bark as a phase field: k vertical furrows warped by periodic noise, each
    ridge carrying its own tone, over-drawn with lengthwise grain strokes.
    style="lenticel" gives birch-type pale bark with dark horizontal dashes."""
    style = pal.get("style", "furrow")
    k = int(pal.get("furrows", 16))
    yy, xx = np.mgrid[0:size, 0:size]
    w = fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size) - .5
    u = (xx / size) * k + w * k * .5 + np.sin(yy / size * TAU + rng.uniform(0, TAU)) * .06
    cell = np.floor(u).astype(int) % k
    f = u - np.floor(u)
    prof = 1 - np.abs(f - .5) * 2                 # 1 on the ridge crest, 0 in the furrow
    cols = np.array([hsl(*ramp(pal["ramp"], rng.uniform(.15, .95))) for _ in range(k)])
    tone = np.array([rng.uniform(.78, 1.12) for _ in range(k)])
    floor, span, exp = (.34, .66, .85) if style == "furrow" else (.74, .28, .6)
    a = cols[cell] * (tone[cell] * (floor + span * prof ** exp))[..., None]
    a *= (1 + pal.get("tex", .06) * (fbm(rng, ((1 / 4, 1), (1 / 2, .5), (1, .25)), size)
                                     - .5) * 2)[..., None]
    img = to_img(np.clip(a, 0, 255), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    # lengthwise grain: long thin vertical strokes, tone spread both ways
    for _ in range(int(size * pal.get("strokes", 2.4))):
        x = rng.uniform(0, size)
        yc = rng.uniform(0, size)
        L = rng.uniform(size * .15, size * .7)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.1, .95))), rng.uniform(.82, 1.2))
        wd = rng.choice((1, 1, 2))

        def go(px, py, x=x, yc=yc, L=L, c=c, wd=wd):
            d.line([(px, py - L / 2), (px, py + L / 2)], fill=c, width=wd)

        wr.around(x, yc, L / 2 + 3, go)
    if style == "lenticel":
        dark = shade(hsl(*pal["bark"]), .55)
        for _ in range(int(size * pal.get("lens", .5))):
            x, y = rng.uniform(0, size), rng.uniform(0, size)
            L = rng.uniform(size * .02, size * .12)
            wr.around(x, y, L / 2 + 4,
                      lambda px, py, L=L, dark=dark: d.line(
                          [(px - L / 2, py), (px + L / 2, py)], fill=dark, width=2))
    else:
        for _ in range(int(size * pal.get("tears", .10))):
            y = rng.uniform(0, size)
            x0 = rng.uniform(0, size)
            L = rng.uniform(size * .03, size * .14)
            c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.05, .35))), .6)
            wr.around(x0 + L / 2, y, L / 2 + 4,
                      lambda px, py, L=L, y=y, c=c: d.line(
                          [(px - L / 2, py), (px + L / 2, py)], fill=c, width=2))
        cracks(d, wr, rng, pal.get("cracks", 5), size,
               shade(hsl(*ramp(pal["ramp"], .08)), .5), shade(hsl(*ramp(pal["ramp"], .9)), 1.1))
    speckle(d, wr, rng, int(.006 * size * size), .7, 2.0, pal["fleck"], lum=(.75, 1.25))
    return grain(patch_light(img, rng, .09), rng, 1.8)


def log_top(size, rng, pal):
    """Cut end grain: concentric growth rings inside a bark rim."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 4, 1), (1, .3))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    cx = cy = size / 2
    cx += rng.uniform(-size * .04, size * .04)
    cy += rng.uniform(-size * .04, size * .04)
    rings = pal.get("rings", 16)
    for i in range(1, rings):
        r = size * .46 * i / rings
        c = shade(hsl(*ramp(pal["ramp"], .25 + .6 * (i % 2) * .5 + .1 * (i / rings))),
                  1.0 + (.10 if i % 2 else -.12))
        d.ellipse([cx - r * 1.06, cy - r * .94, cx + r * 1.06, cy + r * .94], outline=c, width=2)
    # pith + ray flecks
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=shade(hsl(*ramp(pal["ramp"], .15)), .7))
    for _ in range(int(size * .35)):
        a = rng.uniform(0, TAU)
        r0 = rng.uniform(size * .08, size * .42)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.3, .9))), 1.12)
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                (cx + math.cos(a) * (r0 + size * .03), cy + math.sin(a) * (r0 + size * .03))],
               fill=c, width=1)
    # bark rim
    rim = shade(hsl(*pal["bark"]), 1.0)
    d.rectangle([0, 0, size - 1, size - 1], outline=rim, width=int(size * .055))
    d.rectangle([size * .045, size * .045, size * .955, size * .955],
                outline=shade(rim, .6), width=2)
    return grain(patch_light(img, rng, .06), rng, 2.2)


def leaves(size, rng, pal):
    """RGBA canopy: overlapping leaf blades with real gaps for light to pass."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("n", .016) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .045, size * .105)
        w = L * rng.uniform(.30, .52)
        ang = rng.uniform(0, TAU)
        dark = rng.random() < pal.get("deep", .45)
        t = rng.uniform(.12, .4) if dark else rng.uniform(.45, .95)
        c = hsl(*ramp(pal["ramp"], t))
        c = shade(c, rng.uniform(.85, 1.05) if dark else rng.uniform(1.0, 1.2))

        def go(px, py, L=L, w=w, ang=ang, c=c):
            pts = []
            for i in range(9):
                t = i / 8
                pts.append((px + math.cos(ang) * L * t - math.sin(ang) * w * math.sin(t * math.pi),
                            py + math.sin(ang) * L * t + math.cos(ang) * w * math.sin(t * math.pi)))
            for i in range(8, -1, -1):
                t = i / 8
                pts.append((px + math.cos(ang) * L * t + math.sin(ang) * w * math.sin(t * math.pi),
                            py + math.sin(ang) * L * t - math.cos(ang) * w * math.sin(t * math.pi)))
            d.polygon(pts, fill=c + (255,))
            d.line([(px, py), (px + math.cos(ang) * L, py + math.sin(ang) * L)],
                   fill=shade(c, 1.18, 4) + (255,), width=1)

        wr.around(x, y, L + 4, go)
    return img


# -------------------------------------------------------------- sediment ---
def granular(size, rng, pal):
    """Loose particulate: dirt, sand, gravel, clay, snow, soul sand, mud."""
    img = to_img(base_field(size, rng, pal["ramp"], pal.get("oct", ((1 / 6, 1), (1 / 3, .5))),
                            pal.get("warp", .12)), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(pal.get("n", .05) * size * size),
            *pal.get("r", (.7, 2.4)), pal["fleck"], lum=pal.get("lum", (.8, 1.2)))
    for _ in range(int(pal.get("clods", .0007) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(*pal.get("clod_r", (2.0, 5.5)))
        blob(d, wr, x, y, r, hsl(*ramp(pal["ramp"], rng.uniform(.3, .9))),
             elong=rng.uniform(.85, 1.3), rot=rng.uniform(0, TAU),
             rough=rng.uniform(.12, .3), glow=pal.get("clod_glow", .4))
    if pal.get("pits"):
        for _ in range(int(pal["pits"] * size * size * .0004)):
            x, y = rng.uniform(0, size), rng.uniform(0, size)
            r = rng.uniform(2.5, 7)
            d.ellipse([x - r, y - r, x + r, y + r], fill=shade(hsl(*ramp(pal["ramp"], .08)), .6))
            d.arc([x - r, y - r, x + r, y + r], 200, 340,
                  fill=shade(hsl(*ramp(pal["ramp"], .8)), 1.2), width=2)
    return grain(patch_light(img, rng, pal.get("mottle", .07)), rng, pal.get("grain", 2.6))


def ore(size, rng, pal):
    """Host rock with mineral veins: chunky faceted crystals or matte lumps."""
    img = rock(size, rng, pal["host"])
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(pal.get("veins", 7)):
        vx, vy = rng.uniform(0, size), rng.uniform(0, size)
        chunks = rng.randint(4, 9)
        rad = rng.uniform(size * .05, size * .10)
        for _ in range(chunks):
            a = rng.uniform(0, TAU)
            x = vx + math.cos(a) * rng.uniform(0, rad)
            y = vy + math.sin(a) * rng.uniform(0, rad)
            r = rng.uniform(size * .022, size * .052)
            n = rng.randint(5, 7)
            rot = rng.uniform(0, TAU)
            c0 = hsl(*ramp(pal["ramp"], rng.uniform(.45, .95)))
            c1 = hsl(*ramp(pal["ramp"], rng.uniform(.1, .4)))

            def go(px, py, r=r, n=n, rot=rot, c0=c0, c1=c1):
                pts = [(px + math.cos(rot + TAU * i / n) * r * rng.uniform(.75, 1.2),
                        py + math.sin(rot + TAU * i / n) * r * rng.uniform(.75, 1.2))
                       for i in range(n)]
                d.polygon(pts, fill=c1)
                d.polygon([(p[0] + LIGHT[0] * r * .25, p[1] + LIGHT[1] * r * .25) for p in pts],
                          fill=c0)
                d.line(pts + [pts[0]], fill=shade(c1, .55), width=1)
                d.polygon([(px + (p[0] - px) * .30 + LIGHT[0] * r * .25,
                            py + (p[1] - py) * .30 + LIGHT[1] * r * .25) for p in pts],
                          fill=shade(c0, 1.0 + pal.get("shine", .18), 6))

            wr.around(x, y, r + 4, go)
    return grain(img, rng, 2.6)


# --------------------------------------------------------- manufactured ---
def fabric(size, rng, pal):
    """Woven/felted fibre mat: wool, carpet, banner-ish cloth."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .4))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("n", .11) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .012, size * .05)
        a = rng.uniform(0, TAU)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.2, 1.0))), rng.uniform(.8, 1.22))

        def go(px, py, L=L, a=a, c=c):
            d.line([(px, py), (px + math.cos(a) * L, py + math.sin(a) * L)], fill=c, width=2)
            d.point((px + math.cos(a) * L, py + math.sin(a) * L), fill=shade(c, 1.18, 5))

        wr.around(x, y, L + 3, go)
    img = img.filter(ImageFilter.GaussianBlur(.55))
    return grain(patch_light(img, rng, .06), rng, 2.2)


def concrete(size, rng, pal, powder=False):
    """Smooth fine-grained manufactured solid; powder = coarser, matte."""
    img = to_img(base_field(size, rng, pal["ramp"],
                           ((1 / 7, 1), (1 / 3, .4)) if not powder else ((1 / 5, 1), (1 / 2, .6))),
                 "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int((.02 if not powder else .09) * size * size),
            .6 if not powder else 1.0, 2.0 if not powder else 3.4,
            pal["fleck"], lum=(.85, 1.15) if not powder else (.72, 1.28))
    if not powder:
        cracks(d, wr, rng, pal.get("cracks", 5), size,
               shade(hsl(*ramp(pal["ramp"], .15)), .7), shade(hsl(*ramp(pal["ramp"], .9)), 1.1))
        img = img.filter(ImageFilter.GaussianBlur(.35))
    return grain(patch_light(img, rng, .05 if not powder else .09), rng,
                 1.8 if not powder else 3.2)


def glass(size, rng, pal):
    """RGBA vitreous sheet: clear field, bright frame, faint diagonal sheen."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    tint = hsl(*pal["tint"])
    a_t = pal.get("alpha", 26)
    d.rectangle([0, 0, size - 1, size - 1], fill=tint + (a_t,))
    b = int(size * .035)
    frame = shade(tint, 1.15, 12) + (pal.get("frame_a", 190),)
    d.rectangle([0, 0, size - 1, size - 1], outline=frame, width=b)
    d.rectangle([b, b, size - 1 - b, size - 1 - b], outline=shade(tint, .7, 0) + (120,), width=1)
    for _ in range(pal.get("streaks", 7)):
        x = rng.uniform(-size * .3, size)
        c = shade(tint, 1.25, 18) + (rng.randint(18, 55),)
        w = rng.randint(2, 7)
        d.line([(x, 0), (x + size * .55, size)], fill=c, width=w)
    return img


def ice(size, rng, pal):
    """Translucent crystalline solid: pale blue body, fractures, refracted light."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .45)), .15), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    cracks(d, wr, rng, pal.get("cracks", 16), size,
           shade(hsl(*ramp(pal["ramp"], .2)), .72), shade(hsl(*ramp(pal["ramp"], .98)), 1.22, 14),
           width=2, curve=.18, seg=7)
    speckle(d, wr, rng, int(.02 * size * size), .8, 2.6, pal["ramp"], lum=(1.05, 1.3))
    img = img.filter(ImageFilter.GaussianBlur(.4))
    img = grain(patch_light(img, rng, .10), rng, 2.0).convert("RGBA")
    a = np.asarray(img, dtype=np.float64)
    a[..., 3] = pal.get("alpha", 235)
    return to_img(np.clip(a, 0, 255), "RGBA")


def metal(size, rng, pal):
    """Forged/cast panel: brushed streaks, plate seams, broad specular sweep."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 6, 1), (1 / 2, .35))), "RGB")
    a = np.asarray(img, dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size]
    sweep = np.sin((xx + yy) * TAU / size * pal.get("sweep", 1.4) + rng.uniform(0, TAU)) * .5 + .5
    a[..., :3] *= (1 - .10 + .10 * sweep[..., None])
    img = to_img(np.clip(a, 0, 255), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(.06 * size * size)):
        y = rng.uniform(0, size)
        x0 = rng.uniform(0, size)
        L = rng.uniform(size * .04, size * .22)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.3, 1.0))), rng.uniform(.85, 1.25))
        wr.around(x0 + L / 2, y, L / 2 + 3,
                  lambda px, py, x0=x0, L=L, y=y, c=c: d.line(
                      [(px - L / 2, py), (px + L / 2, py)], fill=c, width=1))
    for k in (0.5,):
        m = shade(hsl(*ramp(pal["ramp"], .08)), .62)
        wr.around(size * k, 0, 6, lambda px, py, m=m: d.line([(px, py), (px, py + size)],
                                                             fill=m, width=2))
        wr.around(0, size * k, 6, lambda px, py, m=m: d.line([(px, py), (px + size, py)],
                                                             fill=m, width=2))
    return grain(patch_light(img, rng, .05), rng, 1.6)
