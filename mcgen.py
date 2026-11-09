"""
mcgen.py -- procedural hyper-realistic Minecraft texture engine.

Design goals
  * 256x256 output, but every layer is resolution-independent (scales off S).
  * Faces TILE SEAMLESSLY (all noise is periodic, all strokes wrap).
  * "Polished hyper-realistic": real material structure (grains, pebbles,
    roots, blades) + baked micro-lighting, no flat noise, no banding.
"""

import colorsys
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 256


# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------
def hsl(h, s, l):
    """h in [0,1) degrees/360, returns 8-bit rgb tuple."""
    return tuple(int(round(c * 255)) for c in colorsys.hls_to_rgb(h % 1.0, l, s))


def jitter(rng, base, spread):
    return [max(0.0, min(1.0, base[i] + rng.uniform(-spread[i], spread[i]))) for i in range(3)]


def shade(rgb, mul=1.0, add=0):
    return tuple(max(0, min(255, int(c * mul + add))) for c in rgb)


def lerp3(a, b, t):
    """Interpolate an hsl triple (floats kept). Hue travels the short way round
    the colour wheel, so a red->crimson ramp never passes through blue."""
    dh = b[0] - a[0]
    if dh > .5:
        dh -= 1.0
    elif dh < -.5:
        dh += 1.0
    return ((a[0] + dh * t) % 1.0, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def mixrgb(a, b, t):
    """Interpolate an rgb triple (PIL needs ints)."""
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# --------------------------------------------------------------------------
# seamless (periodic) value noise
# --------------------------------------------------------------------------
def noise(rng, freq, size=S, smooth=True):
    """Periodic value noise in [0,1]; period == size, so it tiles."""
    g = rng.randrange(0, 1 << 16)
    rs = random.Random(g)
    grid = np.array([[rs.random() for _ in range(freq)] for _ in range(freq)], dtype=np.float64)
    if freq >= size:
        return grid[:size, :size]
    # tile 2x2 then resample -> the result is periodic with period `size`
    tile = np.tile(grid, (2, 2))
    img = Image.fromarray((tile * 255).astype(np.uint8), "L")
    img = img.resize((2 * size, 2 * size), Image.BICUBIC if smooth else Image.NEAREST)
    a = np.asarray(img, dtype=np.float64)[size: 2 * size, size: 2 * size]
    return a / 255.0


def fbm(rng, octaves=((1 / 8, 1.0), (1 / 4, 0.5), (1 / 2, 0.25), (1, 0.12)), size=S):
    """Fractal sum of the periodic noise above. freq given as cycles-per-tile."""
    total = np.zeros((size, size), dtype=np.float64)
    norm = 0.0
    for cyc, amp in octaves:
        f = max(2, int(round(cyc * size)))
        total += amp * noise(rng, f, size)
        norm += amp
    return total / norm


def field_to_rgb(size, base_fn, field):
    """Map a [0,1] scalar field to rgb via a callable -> (h,s,l)."""
    out = np.empty((size, size, 3), dtype=np.uint8)
    for y in range(size):
        for x in range(size):
            out[y, x] = hsl(*base_fn(field[y, x]))
    return out


# --------------------------------------------------------------------------
# wrapped drawing (keeps strokes seamless across tile edges)
# --------------------------------------------------------------------------
class Wrap:
    """Calls a draw fn with the 9 offsets that can touch the canvas."""

    def __init__(self, draw, size=S):
        self.d = draw
        self.size = size

    def around(self, x, y, pad, fn):
        n = self.size
        for dx in (-n, 0, n):
            if x + dx + pad < 0 or x + dx - pad >= n:
                continue
            for dy in (-n, 0, n):
                if y + dy + pad < 0 or y + dy - pad >= n:
                    continue
                fn(x + dx, y + dy)


# --------------------------------------------------------------------------
# micro-lighting for small solids (pebbles, clods): fake a light direction
# --------------------------------------------------------------------------
LIGHT = (-0.62, -0.78)  # from upper-left, normalised-ish


def clod(draw, wr, x, y, rx, ry, col, rot=0.0, rough=0.18, glow=0.55):
    """A rounded soil clod / pebble with a lit top-left and a shadowed base."""
    ang = rot

    def go(px, py):
        # contact shadow
        sh = shade(col, 0.42)
        draw.ellipse([px - rx + 1.5, py - ry + 2.0, px + rx + 1.5, py + ry + 2.0], fill=sh)
        # body
        draw.ellipse([px - rx, py - ry, px + rx, py + ry], fill=col)
        # terminator: darken the lower-right crescent
        steps = 14
        for i in range(steps):
            t = i / (steps - 1)
            a0 = 0.15 * math.pi + t * 1.15 * math.pi
            c = shade(col, 1.0 - 0.30 * t * glow)
            r0 = rx * (1 - 0.02 * i)
            r1 = rx * (1 - 0.02 * i - 0.16)
            pts = []
            for k in range(9):
                a = a0 + (0.9 * math.pi) * k / 8
                pts.append((px + math.cos(a + ang) * r0, py + math.sin(a + ang) * r0 * (ry / rx)))
            for k in range(8, -1, -1):
                a = a0 + (0.9 * math.pi) * k / 8
                pts.append((px + math.cos(a + ang) * r1, py + math.sin(a + ang) * r1 * (ry / rx)))
            draw.polygon(pts, fill=c)
        # specular / lit crescent
        hx, hy = px + LIGHT[0] * rx * 0.42, py + LIGHT[1] * ry * 0.42
        hr = rx * 0.46
        draw.ellipse([hx - hr, hy - hr * (ry / rx), hx + hr, hy + hr * (ry / rx)],
                     fill=shade(col, 1.0 + 0.34 * glow, 6))
        # grit on the surface
        for _ in range(max(2, int(rx * 1.2))):
            gx = px + rng_u(rx * 1.6) * 0.5
            gy = py + rng_u(ry * 1.6) * 0.5
            if (gx - px) ** 2 / rx ** 2 + (gy - py) ** 2 / ry ** 2 > 1:
                continue
            c = shade(col, 1.0 + rng_u(0.34), int(rng_u(-8, 8)))
            draw.point((int(gx), int(gy)), fill=c)

    wr.around(x, y, max(rx, ry) + 3, go)


def blob(draw, wr, x, y, r, col, elong=1.0, rot=0.0, rough=0.22, glow=0.6, n=11,
         shadow=1.6):
    """Irregular soil aggregate / pebble with 3-tone baked shading.

    Circles look like chocolate chips; real clods are lumpy, so the outline
    radius is jittered and shading is done with two inset lobes.
    """
    tau = math.tau

    def shape(px, py, scale, dx, dy):
        pts = []
        for i in range(n):
            a = rot + tau * i / n
            rad = r * scale * (1.0 + rough * _rng.uniform(-1.0, 1.0))
            pts.append((px + dx + math.cos(a) * rad * elong,
                        py + dy + math.sin(a) * rad))
        return pts

    def go(px, py):
        # contact shadow
        draw.polygon(shape(px, py, 1.0, shadow + 1.0, shadow + 1.6), fill=shade(col, 0.40))
        # body
        draw.polygon(shape(px, py, 1.0, 0.0, 0.0), fill=col)
        # shaded lobe (away from the light)
        draw.polygon(shape(px, py, 0.80, -LIGHT[0] * r * 0.34, -LIGHT[1] * r * 0.34),
                     fill=shade(col, 1.0 - 0.26 * glow))
        # lit lobe (toward the light)
        draw.polygon(shape(px, py, 0.52, LIGHT[0] * r * 0.40, LIGHT[1] * r * 0.40),
                     fill=shade(col, 1.0 + 0.30 * glow, 5))
        # catch-light
        if r > 3.0:
            hx, hy = px + LIGHT[0] * r * 0.5, py + LIGHT[1] * r * 0.5
            hr = r * 0.20
            draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=shade(col, 1.0 + 0.55 * glow, 12))
        # surface grit
        for _ in range(max(2, int(r * 1.4))):
            gx = px + _rng.uniform(-r, r) * elong
            gy = py + _rng.uniform(-r, r)
            if (gx - px) ** 2 / (r * elong) ** 2 + (gy - py) ** 2 / r ** 2 > 1:
                continue
            draw.point((int(gx), int(gy)),
                       fill=shade(col, 1.0 + _rng.uniform(-0.3, 0.4), int(_rng.uniform(-7, 7))))

    wr.around(x, y, r * max(1.0, elong) + shadow + 3, go)


_rng = random.Random(1)


def rng_u(a, b=None):
    if b is None:
        return _rng.uniform(-a, a)
    return _rng.uniform(a, b)
