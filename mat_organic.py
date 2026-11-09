"""
mat_organic.py -- grown / living / composite block surfaces.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mcgen import LIGHT, S, Wrap, blob, fbm, hsl, lerp3, mixrgb, noise, shade
from mat_core import (base_field, bricks, cracks, grain, patch_light, ramp,
                      rock, speckle, to_img)
from mat_soft import granular, log_side, planks

TAU = math.tau


def fleshy(size, rng, pal):
    """Netherrack / magma: thick sinewy ridges over a dark mineral mass."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .5)), .2), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("ridges", .0018) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .06, size * .20)
        a = rng.uniform(0, TAU)
        c = hsl(*ramp(pal["ramp"], rng.uniform(.2, .95)))

        def go(px, py, L=L, a=a, c=c):
            pts = [(px + math.cos(a) * L * t + math.sin(t * 5 + a) * L * .10,
                    py + math.sin(a) * L * t + math.cos(t * 5 + a) * L * .10)
                   for t in np.linspace(0, 1, 9)]
            d.line(pts, fill=shade(c, .42), width=5)
            d.line([(p[0] + LIGHT[0] * 2.2, p[1] + LIGHT[1] * 2.2) for p in pts],
                   fill=shade(c, 1.45, 8), width=2)

        wr.around(x, y, L + 6, go)
    speckle(d, wr, rng, int(.008 * size * size), .7, 2.2, pal["ramp"], lum=(.7, 1.2))
    return grain(patch_light(img, rng, .14), rng, 2.4)


def velvet(size, rng, pal):
    """Moss block / moss carpet / green ground cover: dense short pile."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 6, 1), (1 / 3, .45))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(.13 * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .008, size * .032)
        a = -math.pi / 2 + rng.uniform(-.9, .9)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.15, 1.0))), rng.uniform(.78, 1.22))

        def go(px, py, L=L, a=a, c=c):
            d.line([(px, py), (px + math.cos(a) * L, py + math.sin(a) * L)], fill=c, width=2)
            d.point((px + math.cos(a) * L, py + math.sin(a) * L), fill=shade(c, 1.2, 6))

        wr.around(x, y, L + 3, go)
    img = img.filter(ImageFilter.GaussianBlur(.5))
    return grain(patch_light(img, rng, .09), rng, 2.2)


def straw(size, rng, pal):
    """Hay bale / dried vegetation: long layered stems with nodes and lit edges."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .5))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(.012 * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .10, size * .26)
        a = rng.uniform(-.3, .3) + (math.pi if rng.random() < .5 else 0)
        c = hsl(*ramp(pal["ramp"], rng.uniform(.25, 1.0)))

        def go(px, py, L=L, a=a, c=c):
            d.line([(px, py), (px + math.cos(a) * L, py + math.sin(a) * L)],
                   fill=shade(c, .78), width=4)
            d.line([(px, py - 1.5), (px + math.cos(a) * L, py + math.sin(a) * L - 1.5)],
                   fill=shade(c, 1.22, 6), width=2)
            for t in (rng.uniform(.2, .45), rng.uniform(.55, .8)):
                d.point((px + math.cos(a) * L * t, py + math.sin(a) * L * t),
                        fill=shade(c, .58))

        wr.around(x, y, L + 5, go)
    return grain(patch_light(img, rng, .08), rng, 2.0)


def porous(size, rng, pal):
    """Sponge / pumice / coral block: open cell structure."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .5))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("cells", .00035) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(*pal.get("r", (7.0, 17.0)))
        dark = shade(hsl(*ramp(pal["ramp"], .10)), .60)

        def go(px, py, r=r, dark=dark):
            d.ellipse([px - r, py - r * .9, px + r, py + r * .9], fill=dark)
            d.arc([px - r, py - r * .9, px + r, py + r * .9], 190, 330,
                  fill=shade(hsl(*ramp(pal["ramp"], .9)), 1.18, 5), width=3)

        wr.around(x, y, r + 4, go)
    return grain(patch_light(img, rng, .07), rng, 2.2)


def cellular(size, rng, pal):
    """Slime / honey: translucent membrane cells."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 4, 1), (1, .3))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("cells", .0008) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(*pal.get("r", (8.0, 20.0)))
        c = hsl(*ramp(pal["ramp"], rng.uniform(.4, .95)))

        def go(px, py, r=r, c=c):
            d.ellipse([px - r, py - r, px + r, py + r], fill=shade(c, 1.1, 6) + (120,))
            d.ellipse([px - r, py - r, px + r, py + r], outline=shade(c, .6) + (160,), width=2)
            d.ellipse([px - r * .45 + LIGHT[0] * r * .3, py - r * .45 + LIGHT[1] * r * .3,
                       px - r * .05 + LIGHT[0] * r * .3, py - r * .05 + LIGHT[1] * r * .3],
                      fill=(255, 255, 255, 70))

        wr.around(x, y, r + 4, go)
    img = img.filter(ImageFilter.GaussianBlur(.6))
    img = grain(img, rng, 2.0).convert("RGBA")
    a = np.asarray(img, dtype=np.float64)
    a[..., 3] = pal.get("alpha", 200)
    return to_img(np.clip(a, 0, 255), "RGBA")


def coral(size, rng, pal):
    """Nylium / nether growth: mineral base covered in small organic nubs."""
    img = granular(size, rng, pal["base"])
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(pal.get("nubs", .0004) * size * size)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(3.5, 10.0)
        c = hsl(*ramp(pal["ramp"], rng.uniform(.3, 1.0)))
        blob(d, wr, x, y, r, c, elong=rng.uniform(.8, 1.3), rot=rng.uniform(0, TAU),
             rough=.25, glow=.8)
    for _ in range(int(size * .5)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .02, size * .06)
        a = -math.pi / 2 + rng.uniform(-.7, .7)
        c = shade(hsl(*ramp(pal["ramp"], rng.uniform(.5, 1.0))), 1.1)

        def go(px, py, L=L, a=a, c=c):
            d.line([(px, py), (px + math.cos(a) * L, py + math.sin(a) * L)], fill=c, width=2)

        wr.around(x, y, L + 3, go)
    return grain(img, rng, 2.4)


def fungal(size, rng, pal):
    """Mycelium: soil threaded with pale hyphae."""
    img = granular(size, rng, pal["base"])
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    for _ in range(int(size * .09)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(size * .10, size * .28)
        a = rng.uniform(0, TAU)
        c = hsl(*ramp(pal["ramp"], rng.uniform(.5, 1.0)))

        def go(px, py, L=L, a=a, c=c):
            pts = [(px, py)]
            aa = a
            for i in range(8):
                aa += rng.uniform(-.5, .5)
                pts.append((pts[-1][0] + math.cos(aa) * L / 8, pts[-1][1] + math.sin(aa) * L / 8))
            d.line(pts, fill=c, width=1)
            for p in pts[::3]:
                d.ellipse([p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1], fill=shade(c, 1.2, 8))

        wr.around(x, y, L + 4, go)
    return grain(patch_light(img, rng, .08), rng, 2.2)


# ------------------------------------------------------- composite blocks --
def rind_side(size, rng, pal):
    """Pumpkin / melon side: broad vertical ribs, each rib its own tone."""
    bands = int(pal.get("bands", 5))
    yy, xx = np.mgrid[0:size, 0:size]
    w = fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size) - .5
    u = (xx / size) * bands + w * bands * .28
    cell = np.floor(u).astype(int) % bands
    f = u - np.floor(u)
    prof = 1 - np.abs(f - .5) * 2
    cols = np.array([hsl(*ramp(pal["ramp"], rng.uniform(.2, .95))) for _ in range(bands)])
    tone = np.array([rng.uniform(.85, 1.12) for _ in range(bands)])
    a = cols[cell] * (tone[cell] * (.62 + .46 * prof ** .7))[..., None]
    a *= (1 + .10 * (fbm(rng, ((1 / 5, 1), (1 / 2, .5), (1, .25)), size) - .5) * 2)[..., None]
    img = to_img(np.clip(a, 0, 255), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    speckle(d, wr, rng, int(.006 * size * size), .7, 2.2, pal["ramp"], lum=(.75, 1.25))
    return grain(patch_light(img, rng, .10), rng, 2.0)


def rind_top(size, rng, pal):
    """Pumpkin / melon top: concentric rind with a stem scar."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 5, 1), (1 / 2, .4))), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    cx = cy = size / 2
    for i in range(9, 0, -1):
        r = size * .46 * i / 9
        c = shade(hsl(*ramp(pal["ramp"], .25 + .55 * (i % 2))), 1.0 + (.07 if i % 2 else -.09))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=max(2, int(size * .02)))
    sr = size * .07
    d.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], fill=shade(hsl(*pal["stem"]), 1.0))
    d.ellipse([cx - sr * .5, cy - sr * .5, cx + sr * .5, cy + sr * .5],
              fill=shade(hsl(*pal["stem"]), .65))
    return grain(patch_light(img, rng, .09), rng, 2.2)


def bookshelf(size, rng, pal):
    """Plank frame with a course of book spines."""
    img = planks(size, rng, pal["wood"])
    a = np.asarray(img, dtype=np.float64)
    top = int(size * .18)
    img = img.copy()
    d = ImageDraw.Draw(img, "RGBA")
    # recessed interior
    d.rectangle([0, top, size, size - top], fill=shade(hsl(*ramp(pal["wood"]["ramp"], .12)), .5))
    x = 0
    while x < size:
        w = rng.uniform(size * .06, size * .14)
        c = hsl(*pal["books"][rng.randrange(len(pal["books"]))])
        c = shade(c, rng.uniform(.75, 1.1))
        d.rectangle([x + 1, top + 3, x + w - 1, size - top - 3], fill=c)
        d.rectangle([x + 1, top + 3, x + w - 1, size - top - 3], outline=shade(c, .55), width=1)
        d.line([(x + 3, top + 8), (x + w - 3, top + 8)], fill=shade(c, 1.3, 10), width=2)
        d.line([(x + 3, size - top - 10), (x + w - 3, size - top - 10)],
               fill=shade(c, 1.25, 8), width=2)
        x += w
    # shelf boards
    for y in (top, size - top):
        d.rectangle([0, y - 3, size, y + 3], fill=shade(hsl(*ramp(pal["wood"]["ramp"], .55)), 1.05))
        d.line([(0, y + 3), (size, y + 3)], fill=shade(hsl(*ramp(pal["wood"]["ramp"], .2)), .6),
               width=2)
    return grain(patch_light(img, rng, .07), rng, 2.2)


def banded_tech(size, rng, pal):
    """Crafting table / TNT / furnace face: base material + bold bands + panel."""
    img = pal["base_fn"](size, rng, pal["base"])
    d = ImageDraw.Draw(img, "RGBA")
    for y0, y1, col in pal["bands"]:
        d.rectangle([0, int(y0 * size), size, int(y1 * size)], fill=hsl(*col))
    for (x0, y0, x1, y1), col in pal.get("panels", []):
        c = hsl(*col)
        d.rectangle([int(x0 * size), int(y0 * size), int(x1 * size), int(y1 * size)], fill=c)
        d.rectangle([int(x0 * size), int(y0 * size), int(x1 * size), int(y1 * size)],
                    outline=shade(c, .6), width=3)
        d.line([(int(x0 * size), int(y0 * size)), (int(x1 * size), int(y0 * size))],
               fill=shade(c, 1.2, 8), width=2)
    return grain(patch_light(img, rng, .06), rng, 2.2)
