"""
mat_extra.py -- sprites, composites and utility surfaces: doors, bars, rails,
fluids, candles, eggs, web, plants, crops, machine faces.

Sprites are RGBA: Minecraft uses them for cross-shaped / non-cube blocks, and
the transparent pixels are what make them look right in game.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mcgen import LIGHT, S, Wrap, blob, fbm, hsl, lerp3, mixrgb, noise, shade
from mat_core import (base_field, bricks, cracks, grain, patch_light, ramp,
                      rock, speckle, to_img, voronoi)
import mat_soft as MS
import reg_palettes as P

TAU = math.tau


def _rgba(size, rng, pal):
    """Render the palette's base material into an RGBA canvas."""
    img = pal["base_fn"](size, rng, pal["base"]).convert("RGBA")
    return img


# ------------------------------------------------------------- composites --
def panel(size, rng, pal):
    """Door / trapdoor / gate leaf: frame, inset panel, transparent gaps."""
    img = MS.planks(size, rng, pal["wood"])
    d = ImageDraw.Draw(img, "RGBA")
    t = int(size * pal.get("thick", .10))
    keep = Image.new("L", (size, size), 0)
    kd = ImageDraw.Draw(keep)
    kd.rectangle([0, 0, size - 1, size - 1], fill=255)
    for (x0, y0, x1, y1) in pal.get("holes", []):
        kd.rectangle([int(x0 * size) + t, int(y0 * size) + t,
                      int(x1 * size) - t, int(y1 * size) - t], fill=0)
    img.putalpha(keep)
    frame = shade(hsl(*ramp(pal["wood"]["ramp"], .18)), .72)
    lit = shade(hsl(*ramp(pal["wood"]["ramp"], .95)), 1.18, 6)
    for k in (0, 1):
        y = k * (size - t)
        d.rectangle([0, y, size, y + t], fill=frame)
        d.line([(0, y + t - 1), (size, y + t - 1)], fill=shade(frame, .7), width=1)
        d.line([(0, y), (size, y)], fill=lit, width=1)
        x = k * (size - t)
        d.rectangle([x, 0, x + t, size], fill=frame)
        d.line([(x + t - 1, 0), (x + t - 1, size)], fill=shade(frame, .7), width=1)
        d.line([(x, 0), (x, size)], fill=lit, width=1)
    for (x0, y0, x1, y1) in pal.get("panels", []):
        a, b, c, e = int(x0 * size), int(y0 * size), int(x1 * size), int(y1 * size)
        d.rectangle([a, b, c, e], outline=frame, width=3)
        d.rectangle([a + 2, b + 2, c - 2, e - 2], outline=lit, width=1)
    return img


# ------------------------------------------------------------- soft goods --
def bed(size, rng, pal):
    """Bed cover panel: felted cloth, a pillow band on the head end, a stitched
    hem on the foot end. `rot` (0-3) turns the head end up/right/down/left."""
    col = pal["color"]
    mid = hsl(*ramp(P.solid(*col), .5))
    img = MS.fabric(size, rng, {"ramp": P.solid(*col),
                               "fleck": P.solid(col[0], min(1, col[1] * 1.15),
                                                max(0, col[2] - .14)),
                               "n": pal.get("n", .10)}).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    dark = shade(mid, .60)
    lite = shade(mid, 1.30, 6)
    ph = int(size * .30)                                   # pillow band
    d.rectangle([0, 0, size, ph], fill=shade(mid, 1.14, 3))
    d.rectangle([0, ph - 3, size, ph], fill=dark)
    d.line([(0, 1), (size, 1)], fill=lite, width=1)
    for k in range(1, 4):                                  # pillow creases
        y = int(ph * k / 4)
        d.line([(int(size * .05), y), (int(size * .95), y)], fill=shade(dark, 1.2), width=1)
    fh = int(size * .12)                                   # folded hem at the foot
    d.rectangle([0, size - fh, size, size], fill=shade(mid, .84))
    d.line([(0, size - fh), (size, size - fh)], fill=lite, width=2)
    step = max(4, int(size * .055))
    for x in range(0, size, step):
        d.line([(x, size - int(fh * .55)), (x + step // 2, size - int(fh * .55))],
               fill=shade(dark, 1.25), width=2)
    d.rectangle([0, 0, size, 2], fill=shade(mid, .7))       # frame edge under the pillow
    arr = np.rot90(np.asarray(img, dtype=np.float64), int(pal.get("rot", 0)) % 4)
    return to_img(np.clip(arr, 0, 255), "RGBA")


def sign(size, rng, pal):
    """Sign face: a plank board with a bevelled, lightly worn writing face."""
    img = MS.planks(size, rng, dict(pal["wood"], rows=2)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    rc = pal["wood"]["ramp"]
    face = shade(hsl(*ramp(rc, .62)), 1.08, 4)
    edge = shade(hsl(*ramp(rc, .18)), .64)
    m, r = int(size * .10), int(size * .05)
    d.rounded_rectangle([m, m, size - m, size - m], radius=r, fill=face)
    d.rounded_rectangle([m, m, size - m, size - m], radius=r, outline=edge, width=3)
    d.rounded_rectangle([m + 3, m + 3, size - m - 3, size - m - 3], radius=r,
                        outline=shade(face, 1.16, 6), width=1)
    for k in range(1, 3):                                  # faint board seam
        y = int(size * (.5 - .18 + .36 * k / 2))
        d.line([(m + 4, y), (size - m - 4, y)], fill=shade(edge, 1.3), width=1)
    if pal.get("hang"):                                    # hanging signs: notch + rope
        for x in (int(size * .30), int(size * .70)):
            d.rectangle([x - 5, 0, x + 5, m + 2], fill=edge)
            d.rectangle([x - 5, 0, x - 2, m + 2], fill=shade(edge, 1.3, 5))
    return grain(img, rng, 1.6)


def bars(size, rng, pal):
    """Iron bars / grates / ladders / scaffolding / chains: solid members over
    open space, with a lit edge on the light side and a dark edge opposite."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    rampc = pal["ramp"]
    w = int(size * pal.get("w", .055))
    n = int(pal.get("n", 3))
    for i in range(n):
        x = int((i + .5) * size / n) - w // 2
        col = hsl(*ramp(rampc, rng.uniform(.35, .7)))
        d.rectangle([x, 0, x + w, size], fill=col + (255,))
        d.rectangle([x, 0, x + max(1, w // 4), size], fill=shade(col, 1.25, 8) + (255,))
        d.rectangle([x + w - max(1, w // 5), 0, x + w, size], fill=shade(col, .55) + (255,))
    for y in pal.get("rungs", [0.5]):
        y = int(y * size)
        col = hsl(*ramp(rampc, rng.uniform(.3, .6)))
        wr.around(0, y, w + 4, lambda px, py, y=y, col=col, w=w: d.rectangle(
            [px, py - w // 2, px + size, py + w // 2], fill=col + (255,)))
        wr.around(0, y, w + 4, lambda px, py, y=y, col=col, w=w: d.line(
            [(px, py - w // 2), (px + size, py - w // 2)], fill=shade(col, 1.25, 8) + (255,),
            width=1))
    a = np.asarray(img, dtype=np.float64)
    a[..., :3] *= (1 + .10 * (fbm(rng, ((1 / 6, 1), (1 / 3, .5)), size) - .5) * 2)[..., None]
    return to_img(np.clip(a, 0, 255), "RGBA")


def rail(size, rng, pal):
    """Track on a ballast bed: sleepers across, two running rails on top."""
    bed = dict(P.SEDIMENT["gravel"], fleck=P.SEDIMENT["gravel"]["ramp"])
    img = MS.granular(size, rng, bed)
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)
    wood = P.WOOD["spruce"]
    for i in range(int(pal.get("ties", 6))):
        y = int((i + .5) * size / pal.get("ties", 6))
        c = shade(hsl(*ramp(wood["ramp"], rng.uniform(.2, .5))), .8)
        wr.around(0, y, size * .06, lambda px, py, y=y, c=c: d.rectangle(
            [px, py - int(size * .045), px + size * .8, py + int(size * .045)], fill=c))
    steel = hsl(*ramp(P.METAL[pal.get("metal", "iron")], .55))
    for fx in (.30, .70):
        x = int(fx * size)
        w = max(3, int(size * .045))
        col = shade(steel, 1.0, 6)
        d.rectangle([x - w // 2, 0, x + w // 2, size], fill=col)
        d.rectangle([x - w // 2, 0, x - w // 2 + max(1, w // 3), size],
                    fill=shade(col, 1.3, 10))
        d.rectangle([x + w // 2 - max(1, w // 4), 0, x + w // 2, size], fill=shade(col, .6))
    if pal.get("lit"):
        glow = hsl(*pal["lit"])
        for x in (int(.30 * size), int(.70 * size)):
            d.rectangle([x - 3, 0, x + 3, size], fill=glow + (120,))
    return grain(img, rng, 2.0)


def fluid(size, rng, pal):
    """Water (translucent, caustic ripples) or lava (opaque, crust + cracks)."""
    img = to_img(base_field(size, rng, pal["ramp"], ((1 / 3, 1), (1 / 2, .6), (1 / 6, .4)), .25),
                 "RGB")
    a = np.asarray(img, dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size]
    caust = np.sin(xx / size * TAU * pal.get("ripples", 3) +
                  fbm(rng, ((1 / 3, 1), (1 / 2, .5)), size) * 6) * .5 + .5
    a[..., :3] *= (1 - pal.get("rip_amp", .10) + pal.get("rip_amp", .10) * 2 * caust)[..., None]
    img = to_img(np.clip(a, 0, 255), "RGB")
    if pal.get("crust"):
        d = ImageDraw.Draw(img, "RGBA")
        wr = Wrap(d, size)
        cracks(d, wr, rng, pal.get("cracks", 10), size,
               shade(hsl(*ramp(pal["ramp"], .05)), .5), shade(hsl(*pal["glow"]), 1.2, 10),
               width=2, curve=.4, seg=8)
    img = grain(patch_light(img, rng, .08), rng, 1.6).convert("RGBA")
    a = np.asarray(img, dtype=np.float64)
    a[..., 3] = pal.get("alpha", 255)
    return to_img(np.clip(a, 0, 255), "RGBA")


def candle(size, rng, pal):
    """Small candle centred on a transparent tile; lit variant adds a flame."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    c = hsl(*pal["wax"])
    w, h = int(size * .16), int(size * .30)
    cx = size // 2
    d.rectangle([cx - w, size - h - int(size * .06), cx + w, size - int(size * .06)], fill=c)
    d.rectangle([cx - w, size - h - int(size * .06), cx - w + 3, size - int(size * .06)],
                fill=shade(c, 1.25, 8))
    d.rectangle([cx + w - 3, size - h - int(size * .06), cx + w, size - int(size * .06)],
                fill=shade(c, .6))
    d.ellipse([cx - w, size - h - int(size * .08), cx + w, size - h + int(size * .04)],
              fill=shade(c, 1.12, 4))
    d.rectangle([cx - 1, size - h - int(size * .10), cx + 1, size - h - int(size * .04)],
                fill=(30, 26, 22, 255))
    if pal.get("lit"):
        f = hsl(*pal["flame"])
        r = int(size * .05)
        cy = size - h - int(size * .12)
        d.ellipse([cx - r, cy - r * 1.6, cx + r, cy + r], fill=f + (230,))
        d.ellipse([cx - r * .5, cy - r * .9, cx + r * .5, cy + r * .5], fill=(255, 250, 220, 255))
        glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse([cx - r * 5, cy - r * 5, cx + r * 5, cy + r * 5], fill=f + (60,))
        glow = glow.filter(ImageFilter.GaussianBlur(size * .03))
        img = Image.alpha_composite(img, glow)
    return img


def egg(size, rng, pal):
    """Speckled egg centred on a transparent tile; optional crack lines."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rx, ry = int(size * .30), int(size * .38)
    cx, cy = size // 2, int(size * .56)
    c = hsl(*pal["shell"])
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=c)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=shade(c, .6), width=2)
    sh = Image.new("L", (size, size), 0)
    sd = ImageDraw.Draw(sh)
    sd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    a = np.asarray(img, dtype=np.float64)
    m = np.asarray(sh, dtype=np.float64)[..., None] / 255.0
    shade_f = (1 - .35 * ((np.mgrid[0:size, 0:size][1] / size)[..., None] - .3))
    a[..., :3] = a[..., :3] * shade_f
    a[..., :3] += (fbm(rng, ((1 / 8, 1), (1 / 3, .5)), size) - .5)[..., None] * 18 * m
    img = to_img(np.clip(a, 0, 255), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(int(pal.get("speckle", .004) * size * size)):
        x, y = rng.uniform(cx - rx, cx + rx), rng.uniform(cy - ry, cy + ry)
        if (x - cx) ** 2 / rx ** 2 + (y - cy) ** 2 / ry ** 2 > 1:
            continue
        d.point((x, y), fill=shade(c, rng.uniform(.45, .7)) + (255,))
    for _ in range(pal.get("cracks", 0)):
        x, y = rng.uniform(cx - rx * .7, cx + rx * .7), rng.uniform(cy - ry * .7, cy + ry * .7)
        pts = [(x, y)]
        for _ in range(5):
            pts.append((pts[-1][0] + rng.uniform(-12, 12), pts[-1][1] + rng.uniform(-12, 12)))
        d.line(pts, fill=shade(c, .45) + (255,), width=2)
    return img


def web(size, rng, pal):
    """Cobweb: radial + spiral threads, translucent white."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = size / 2, size / 2
    col = hsl(*pal["thread"]) + (pal.get("alpha", 190),)
    for a in np.linspace(0, TAU, pal.get("spokes", 12), endpoint=False):
        d.line([(cx, cy), (cx + math.cos(a) * size, cy + math.sin(a) * size)], fill=col, width=2)
    for r in range(int(size * .10), size, int(size * .11)):
        pts = [(cx + math.cos(t) * r * (1 + .06 * math.sin(t * 6)),
                cy + math.sin(t) * r * (1 + .06 * math.sin(t * 6)))
               for t in np.linspace(0, TAU, 48)]
        d.line(pts, fill=col, width=1)
    return img.filter(ImageFilter.GaussianBlur(.4))


def plant(size, rng, pal):
    """Cross-sprite flora: stems, leaves, optional flower head or berries."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    base = hsl(*ramp(pal["ramp"], .35))
    for _ in range(pal.get("stems", 7)):
        x = rng.uniform(size * .18, size * .82)
        top = rng.uniform(size * .18, size * .70)
        bot = size * rng.uniform(.92, 1.0)
        lean = rng.uniform(-size * .12, size * .12)
        pts = [(x, bot)]
        for i in range(1, 7):
            t = i / 6
            pts.append((x + lean * t + math.sin(t * 3 + x) * size * .02, bot + (top - bot) * t))
        c = shade(base, rng.uniform(.75, 1.15))
        d.line(pts, fill=c + (255,), width=max(2, int(size * .012)))
        for i in range(1, 6):
            if rng.random() > pal.get("leafy", .7):
                continue
            px, py = pts[i]
            L = rng.uniform(size * .04, size * .12)
            a = rng.uniform(-2.6, -0.5) * (1 if rng.random() < .5 else -1)
            lc = shade(base, rng.uniform(.85, 1.3))
            d.line([(px, py), (px + math.cos(a) * L, py + math.sin(a) * L)], fill=lc + (255,),
                   width=max(2, int(size * .010)))
    for _ in range(pal.get("heads", 0)):
        px, py = rng.uniform(size * .25, size * .75), rng.uniform(size * .12, size * .5)
        r = rng.uniform(size * .03, size * .07)
        hc = hsl(*pal["head"])
        for k in range(pal.get("petals", 6)):
            a = TAU * k / pal.get("petals", 6)
            d.ellipse([px + math.cos(a) * r - r * .55, py + math.sin(a) * r - r * .55,
                       px + math.cos(a) * r + r * .55, py + math.sin(a) * r + r * .55],
                      fill=shade(hc, 1.0 + .12 * (k % 2)) + (255,))
        d.ellipse([px - r * .45, py - r * .45, px + r * .45, py + r * .45],
                  fill=shade(hc, .55) + (255,))
    return img


def torch(size, rng, pal):
    """Torch sprite: a stick with a lit (or unlit) head at the top."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    w = int(size * .07)
    cx = size // 2
    top, bot = int(size * .18), int(size * .95)
    stick = hsl(*ramp(pal["wood"], .35))
    d.rectangle([cx - w, top, cx + w, bot], fill=stick)
    d.rectangle([cx - w, top, cx - w + max(1, w // 3), bot], fill=shade(stick, 1.2, 6))
    d.rectangle([cx + w - max(1, w // 3), top, cx + w, bot], fill=shade(stick, .6))
    head = hsl(*pal["head"])
    d.ellipse([cx - w * 1.6, top - w * 1.4, cx + w * 1.6, top + w * 1.6], fill=head)
    if pal.get("lit"):
        gl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        gd.ellipse([cx - w * 5, top - w * 5, cx + w * 5, top + w * 5], fill=head + (90,))
        gl = gl.filter(ImageFilter.GaussianBlur(size * .03))
        img = Image.alpha_composite(img, gl)
    return img


def machine(size, rng, pal):
    """Utility block face: base material, recessed panel, optional glow or ring."""
    img = _rgba(size, rng, pal)
    d = ImageDraw.Draw(img, "RGBA")
    for (x0, y0, x1, y1), kind in pal.get("faces", []):
        a, b, c, e = [int(v * size) for v in (x0, y0, x1, y1)]
        if kind == "dark":
            col = hsl(*pal["face"])
            d.rectangle([a, b, c, e], fill=col)
            d.line([(a, b), (c, b)], fill=shade(col, .6), width=3)
            d.line([(a, e), (c, e)], fill=shade(col, 1.2, 6), width=2)
            d.rectangle([a, b, c, e], outline=shade(col, .7), width=2)
        elif kind == "glow":
            col = hsl(*pal["glow"])
            d.rectangle([a, b, c, e], fill=shade(col, .55))
            gl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            gd = ImageDraw.Draw(gl)
            gd.rectangle([a, b, c, e], fill=col + (255,))
            gl = gl.filter(ImageFilter.GaussianBlur(size * .02))
            img = Image.alpha_composite(img, gl)
            d = ImageDraw.Draw(img, "RGBA")
        elif kind == "ring":
            col = hsl(*pal.get("face", (.11, .1, .7)))
            cx, cy = (a + c) / 2, (b + e) / 2
            r = min(c - a, e - b) / 2
            for i in range(pal.get("rings", 3)):
                rr = r * (1 - i / pal.get("rings", 3))
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                          outline=shade(col, 1 + .3 * (i % 2)), width=max(2, int(size * .02)))
    return grain(img, rng, 2.0)
