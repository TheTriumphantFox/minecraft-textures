#!/usr/bin/env python3
"""
gen_grass.py -- hyper-realistic 256x256 grass block (top / side / bottom).

Usage:  python3 gen_grass.py [seed]
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import mcgen
from mcgen import S, Wrap, blob, clod, fbm, hsl, lerp3, mixrgb, noise, shade

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pack")
TEX = os.path.join(OUT, "assets", "minecraft", "textures", "block")

# ---------------------------------------------------------------- palettes --
GRASS = {
    "shadow":  [(0.300, 0.46, 0.085), (0.330, 0.50, 0.150)],
    "mid":     [(0.262, 0.50, 0.200), (0.288, 0.53, 0.305)],
    "lit":     [(0.225, 0.54, 0.345), (0.248, 0.58, 0.450)],
    "tip":     [(0.188, 0.52, 0.420), (0.212, 0.58, 0.545)],
    "dry":     [(0.112, 0.34, 0.270), (0.136, 0.40, 0.440)],
}

# Style preset. "Lush" = dense, healthy, well-watered sward: more blades per
# unit area, longer and slightly broader leaves, deep saturated greens, and
# almost no dead thatch. Every number is a fraction of the tile unless noted.
STYLE = {
    "top_density":  0.225,
    "top_dry":      0.020,
    "lmin":         0.100, "lmax": 0.240,
    "wmin":         1.2,   "wmax": 3.0,
    "band_density": 0.30,  "band_dry": 0.035,
    "band_lmin":    0.045, "band_lmax": 0.125,
    "hang_n":       0.50,
    "hang_lo":      0.030, "hang_hi": 0.085,
    "mottle":       0.09,
    # share of shadow / mid / sun-lit blades. Lush reads deep green with a few
    # lit tips; too many bright blades turn the tile lime at high density.
    "depth_mix":    (0.42, 0.44, 0.14),
}
DIRT = {
    "dark": (0.058, 0.40, 0.115),
    "mid":  (0.066, 0.36, 0.235),
    "warm": (0.075, 0.33, 0.330),
    "dry":  (0.083, 0.28, 0.415),
    "grey": (0.070, 0.10, 0.300),
}

# flowers are a close-up nicety; at block scale they look like white specks
FLOWER_DENSITY = 0.0


def pick(rng, pair):
    """Random colour inside a palette pair (two hsl anchors)."""
    t = rng.random()
    return hsl(*lerp3(pair[0], pair[1], t))


# ------------------------------------------------------------------- dirt ---
def dirt_base(size, rng, compact=0.0):
    """Soil base field -> rgb array. Structure, not flat noise."""
    macro = fbm(rng, ((1 / 6, 1.0), (1 / 3, 0.55), (2 / 3, 0.28), (1, 0.14)), size)
    micro = fbm(rng, ((4, 1.0), (8, 0.5)), size)
    moist = fbm(rng, ((1 / 4, 1.0), (1 / 2, 0.5)), size)
    arr = np.empty((size, size, 3), dtype=np.uint8)
    for y in range(size):
        for x in range(size):
            v = macro[y, x] * 0.72 + micro[y, x] * 0.28
            v = v * (1 - 0.30 * moist[y, x]) + 0.15 * (1 - moist[y, x])
            v -= compact * 0.06
            if v < 0.42:
                t = v / 0.42
                c = lerp3(DIRT["dark"], DIRT["mid"], t)
            elif v < 0.62:
                t = (v - 0.42) / 0.20
                c = lerp3(DIRT["mid"], DIRT["warm"], t)
            else:
                t = (v - 0.62) / 0.38
                c = lerp3(DIRT["warm"], DIRT["dry"], t)
            # occasional grey silt / mineral fleck
            if micro[y, x] > 0.86 and moist[y, x] < 0.4:
                c = lerp3(c, DIRT["grey"], 0.45)
            arr[y, x] = hsl(*c)
    return arr


def dirt_layer(size, rng, compact=0.0, roots=0):
    img = Image.fromarray(dirt_base(size, rng, compact), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # --- fine soil granules: subtle tone, not confetti --------------------
    n_grain = int(size * size * 0.04)
    for _ in range(n_grain):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(0.6, 2.0)
        lum = rng.uniform(0.86, 1.14)
        c = hsl(*lerp3(DIRT["mid"], DIRT["warm"], rng.random()))
        c = shade(c, lum)

        def go(px, py, c=c, r=r):
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)

        wr.around(x, y, r + 1, go)

    # --- clods and pebbles ------------------------------------------------
    for _ in range(int(size * size * 0.0007)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(2.0, 5.5)
        c = hsl(*lerp3(DIRT["mid"], DIRT["dry"], rng.uniform(0.0, 0.85)))
        blob(d, wr, x, y, r, c, elong=rng.uniform(0.85, 1.35),
             rot=rng.uniform(0, math.tau), rough=rng.uniform(0.12, 0.26), glow=0.36)
    for _ in range(int(size * size * 0.00006)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(5.5, 11.0)
        if rng.random() < 0.55:  # mineral pebble: desaturated grey
            c = hsl(*lerp3(DIRT["grey"], (0.08, 0.14, 0.44), rng.random()))
        else:
            c = hsl(*lerp3(DIRT["mid"], DIRT["warm"], rng.random()))
        blob(d, wr, x, y, r, c, elong=rng.uniform(0.9, 1.3),
             rot=rng.uniform(0, math.tau), rough=rng.uniform(0.08, 0.18), glow=0.75)

    # --- voids: real soil has pore space, not solid filler ----------------
    for _ in range(int(size * size * 0.0003)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(1.0, 3.2)
        c = hsl(*lerp3(DIRT["dark"], (0.06, 0.42, 0.075), rng.random()))

        def go(px, py, c=c, r=r):
            d.polygon([(px + math.cos(math.tau * i / 7) * r * rng.uniform(0.6, 1.2),
                        py + math.sin(math.tau * i / 7) * r * rng.uniform(0.6, 1.2))
                       for i in range(7)], fill=c)

        wr.around(x, y, r + 2, go)

    # --- organic flecks (rotting matter, seeds) ---------------------------
    for _ in range(int(size * size * 0.0009)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(0.8, 2.4)
        hue = rng.choice([0.03, 0.05, 0.09, 0.11])
        c = hsl(hue, rng.uniform(0.3, 0.6), rng.uniform(0.10, 0.30))

        def go(px, py, c=c, r=r):
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)

        wr.around(x, y, r + 1, go)

    # --- root hairs -------------------------------------------------------
    for _ in range(roots):
        x = rng.uniform(0, size)
        y0 = rng.uniform(0, size * 0.55)
        L = rng.uniform(size * 0.06, size * 0.30)
        ang = math.pi / 2 + rng.uniform(-0.55, 0.55)
        c0 = hsl(0.105, 0.34, rng.uniform(0.30, 0.44))
        c1 = hsl(0.095, 0.26, rng.uniform(0.14, 0.22))

        def go(px, py, x=x, y0=y0, L=L, ang=ang, c0=c0, c1=c1):
            pts = []
            n = 9
            for i in range(n + 1):
                t = i / n
                a = ang + math.sin(t * 5.5 + x) * 0.30
                px += math.cos(a) * (L / n)
                py += math.sin(a) * (L / n)
                pts.append((px, py))
            for i in range(n):
                t = i / n
                c = shade(lerp3(c0, c1, t), 1.0)
                d.line([pts[i], pts[i + 1]], fill=c, width=2 if t < 0.45 else 1)
            # lit edge
            for i in range(1, n):
                t = i / n
                if t > 0.8:
                    continue
                d.point((pts[i][0] - 1, pts[i][1] - 1), fill=shade(lerp3(c0, c1, t), 1.35))

        wr.around(x, y0, L + 6, go)

    return img


# ------------------------------------------------------------------ grass ---
def blade(d, wr, x, y, ang, L, w, cbase, ctip, curl, lit=True):
    """One tapered grass blade drawn as a filled polygon.

    Strokes read as worms; a blade is a flat ribbon that tapers to a point,
    with a lit edge on the light-facing side and a bright tip catch-light.
    """
    n = 8

    def go(px, py):
        # spine
        sp = []
        for i in range(n + 1):
            t = i / n
            a = ang + curl * t * t
            sp.append((px + math.cos(a) * L * t, py + math.sin(a) * L * t))
        # ribbon outline (half-width tapers to a point at the tip)
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            if i == 0:
                dx, dy = math.cos(ang), math.sin(ang)
            elif i == n:
                dx, dy = math.cos(ang + curl), math.sin(ang + curl)
            else:
                dx, dy = sp[i + 1][0] - sp[i - 1][0], sp[i + 1][1] - sp[i - 1][1]
                m = math.hypot(dx, dy) or 1.0
                dx, dy = dx / m, dy / m
            hw = 0.5 * w * (1.0 - t) ** 0.8
            left.append((sp[i][0] - dy * hw, sp[i][1] + dx * hw))
            right.append((sp[i][0] + dy * hw, sp[i][1] - dx * hw))

        def poly(i0, i1):
            return list(left[i0:i1 + 1]) + list(reversed(right[i0:i1 + 1]))

        # 1. cast shadow onto the sward behind it
        d.polygon([(p[0] + 1.0, p[1] + 1.6) for p in poly(0, n)],
                  fill=shade(lerp3(cbase, ctip, 0.3), 0.36))
        # 2. body in three lengthwise bands -> gradient toward the tip
        d.polygon(poly(0, n), fill=cbase)
        d.polygon(poly(n // 2, n), fill=mixrgb(cbase, ctip, 0.55))
        d.polygon(poly(int(n * 0.78), n), fill=mixrgb(cbase, ctip, 0.92))
        if not lit:
            return
        # 3. waxy specular edge on the light-facing side
        d.line(left[1:n], fill=shade(mixrgb(cbase, ctip, 0.45), 1.12, 4), width=1)
        # 4. tip catch-light
        d.point(sp[n], fill=shade(ctip, 1.15, 12))

    wr.around(x, y, L + w + 4, go)


def grass_layer(size, rng, dominant=None, density=0.16, dry=0.05,
                lmin=0.090, lmax=0.210, wmin=1.2, wmax=2.6,
                depth_mix=(0.34, 0.44, 0.22)):
    img = Image.new("RGB", (size, size), hsl(*GRASS["shadow"][0]))
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # dark soil/thatch showing through the sward
    base = fbm(rng, ((1 / 5, 1.0), (1 / 2, 0.4)), size)
    arr = np.asarray(img, dtype=np.float64)
    for y in range(size):
        for x in range(size):
            v = 0.55 + 0.45 * base[y, x]
            arr[y, x] = np.asarray(hsl(*lerp3((0.075, 0.34, 0.055), (0.26, 0.42, 0.16),
                                              base[y, x])), dtype=np.float64) * v
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # direction field -> blades grow in clumps, not uniformly
    dirf = fbm(rng, ((1 / 7, 1.0), (1 / 3, 0.45)), size)
    dens = fbm(rng, ((1 / 6, 1.0), (1 / 2, 0.5)), size)

    count = int(size * size * density)
    for _ in range(count):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        if rng.random() > 0.35 + 0.65 * dens[int(y), int(x)]:
            continue
        if dominant is None:
            ang = dirf[int(y), int(x)] * math.tau * 1.25 + rng.uniform(-0.55, 0.55)
        else:
            ang = dominant + dirf[int(y), int(x)] * 1.1 - 0.55 + rng.uniform(-0.42, 0.42)
        L = rng.uniform(size * lmin, size * lmax)
        w = rng.uniform(wmin, wmax)
        curl = rng.uniform(-0.42, 0.42)
        if rng.random() < dry:
            # dry thatch must blend into the sward, not read as brown sticks
            cbase = hsl(*lerp3(GRASS["dry"][0], GRASS["mid"][0], rng.uniform(0.25, 0.75)))
            ctip = hsl(*lerp3(GRASS["dry"][1], GRASS["mid"][1], rng.uniform(0.35, 0.9)))
        else:
            d1, d2, _ = depth_mix
            depth = rng.random()
            if depth < d1:
                cbase = pick(rng, GRASS["shadow"])
                ctip = hsl(*lerp3(GRASS["mid"][0], GRASS["mid"][1], rng.uniform(0.2, 0.9)))
            elif depth < d1 + d2:
                cbase = pick(rng, GRASS["mid"])
                ctip = hsl(*lerp3(GRASS["lit"][0], GRASS["lit"][1], rng.uniform(0.3, 1.0)))
            else:
                cbase = pick(rng, GRASS["lit"])
                ctip = hsl(*lerp3(GRASS["tip"][0], GRASS["tip"][1], rng.uniform(0.35, 1.0)))
        blade(d, wr, x, y, ang, L, w, cbase, ctip, curl)

    # tiny flowers: off by default, they read as specks at block scale
    for _ in range(int(size * size * FLOWER_DENSITY)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(1.6, 3.2)
        c = hsl(*rng.choice([(0.14, 0.55, 0.72), (0.11, 0.30, 0.86), (0.30, 0.35, 0.78)]))

        def go(px, py, c=c, r=r):
            d.ellipse([px - r + 1, py - r + 1.6, px + r + 1, py + r + 1.6], fill=(0, 0, 0, 90))
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)
            d.ellipse([px - r * 0.4, py - r * 0.5, px + r * 0.1, py + r * 0.1],
                      fill=shade(c, 1.25, 8))

        wr.around(x, y, r + 3, go)

    return img


def patch_light(img, rng, amp=0.11, cyc=(1 / 4, 1.0), seed_shift=0):
    """Low-frequency sun/shadow mottling. Periodic, so the face still tiles."""
    f = fbm(rng, (cyc, (cyc[0] * 2, 0.5)), img.size[0])
    a = np.asarray(img, dtype=np.float64)
    a *= ((1.0 - amp) + 2 * amp * f)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), img.mode)


def grain(img, rng, amp=3.4):
    a = np.asarray(img, dtype=np.float64)
    a = a + np.random.normal(0, amp, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), img.mode)


# -------------------------------------------------------------- the block ---
def make_top(size, rng):
    img = grass_layer(size, rng, density=STYLE["top_density"], dry=STYLE["top_dry"],
                      lmin=STYLE["lmin"], lmax=STYLE["lmax"],
                      wmin=STYLE["wmin"], wmax=STYLE["wmax"],
                      depth_mix=STYLE["depth_mix"])
    return grain(patch_light(img, rng, amp=STYLE["mottle"]), rng)


def make_dirt(size, rng):
    """Vanilla's grass block BOTTOM samples dirt.png, so this face matters."""
    img = dirt_layer(size, rng, compact=0.0, roots=int(size * 0.10))
    return grain(patch_light(img, rng, amp=0.08), rng)


def make_bottom(size, rng):
    img = dirt_layer(size, rng, compact=0.5, roots=int(size * 0.16))
    # deeper / darker: this face is buried
    a = np.asarray(img, dtype=np.float64) * 0.90
    return grain(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"), rng, 3.0)


def make_side(size, rng):
    img = dirt_layer(size, rng, compact=0.15, roots=int(size * 0.22))
    img = patch_light(img, rng, amp=0.07)
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # ragged grass/dirt boundary, periodic in x so the face tiles
    prof = fbm(rng, ((1 / 5, 1.0), (1 / 2, 0.45), (2, 0.18)), size)
    deep = fbm(rng, ((1 / 3, 1.0),), size)
    bnd = np.empty(size, dtype=np.float64)
    for x in range(size):
        b = 0.30 + 0.11 * (prof[x, 0] - 0.5) * 2 + 0.075 * (deep[x, 0] - 0.5) * 2
        bnd[x] = b * size
    bnd = np.maximum(bnd, size * 0.16)

    # 1. ambient occlusion the dirt receives under the grass lip
    ao = Image.new("L", (size, size), 0)
    da = ImageDraw.Draw(ao)
    for x in range(size):
        y = bnd[x]
        da.line([(x, y), (x, y + size * 0.10)], fill=150, width=1)
    ao = ao.filter(ImageFilter.GaussianBlur(size * 0.022))
    aom = np.asarray(ao, dtype=np.float64) / 255.0
    a = np.asarray(img, dtype=np.float64)
    a *= (1 - 0.55 * aom[..., None])
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # 2. grass band: side-view sward, short dense blades, mostly vertical
    g = grass_layer(size, rng, dominant=math.pi / 2, density=STYLE["band_density"],
                    dry=STYLE["band_dry"], lmin=STYLE["band_lmin"],
                    lmax=STYLE["band_lmax"], wmin=1.3, wmax=2.6,
                    depth_mix=STYLE["depth_mix"])
    gd = np.asarray(g, dtype=np.float64)
    # per-column mask: full grass above boundary, ragged fade below it
    mask = np.zeros((size, size), dtype=np.float64)
    rag = fbm(rng, ((1, 1.0), (2, 0.5)), size)
    hang = fbm(rng, ((1 / 4, 1.0), (1, 0.4)), size)
    for x in range(size):
        b = bnd[x]
        edge = b + 4 + 8 * hang[x, 0]
        for y in range(size):
            if y < b:
                mask[y, x] = 1.0
            elif y < edge:
                t = (y - b) / max(1.0, edge - b)
                mask[y, x] = max(0.0, (1 - t) * (0.35 + 0.65 * rag[y, x]))
    m3 = mask[..., None]
    body = np.asarray(img, dtype=np.float64)
    # grass is a vertical face: slightly darker than the top, lit from the left
    gd *= 0.94
    # self-shadowing inside the band, strongest just above the dirt line
    for x in range(size):
        b = bnd[x]
        for y in range(int(b)):
            t = y / max(1.0, b)
            gd[y, x] *= 1.0 - 0.16 * t
    out = gd * m3 + body * (1 - m3)
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    wr = Wrap(d, size)

    # 3. individual blades hanging over the dirt edge
    for _ in range(int(size * STYLE["hang_n"])):
        x = rng.uniform(0, size)
        xi = int(x) % size
        y = bnd[xi] + rng.uniform(-3, 5)
        L = rng.uniform(size * STYLE["hang_lo"], size * STYLE["hang_hi"])
        ang = math.pi / 2 + rng.uniform(-0.55, 0.55)
        cbase = pick(rng, GRASS["mid"])
        ctip = hsl(*lerp3(GRASS["lit"][1], GRASS["tip"][1], rng.random()))
        blade(d, wr, x, y, ang, L, rng.uniform(1.3, 2.4), cbase, ctip, rng.uniform(-0.3, 0.3))

    # 4. roots descending from the grass into the soil
    for _ in range(int(size * 0.16)):
        x = rng.uniform(0, size)
        xi = int(x) % size
        y = bnd[xi] + rng.uniform(2, 10)
        L = rng.uniform(size * 0.05, size * 0.22)
        c0 = hsl(0.115, 0.32, 0.36)
        c1 = hsl(0.10, 0.24, 0.16)

        def go(px, py, x=x, y=y, L=L, c0=c0, c1=c1):
            pts = [(px, py)]
            n = 8
            for i in range(1, n + 1):
                t = i / n
                pts.append((px + math.sin(t * 6 + x * 0.2) * size * 0.012, py + L * t))
            for i in range(n):
                c = shade(lerp3(c0, c1, i / n), 1.0)
                d.line([pts[i], pts[i + 1]], fill=c, width=2 if i < 3 else 1)

        wr.around(x, y, L + 6, go)

    return grain(img, rng)


# ---------------------------------------------------------------- preview ---
def face_affine(tex, P, U, V, W, H):
    """Map a texture onto a parallelogram (exact affine, no perspective skew).

    U and V are the full edge vectors of the face, so the texture's pixel
    extent has to be folded into the inverse map or it samples a 1x1 patch.
    """
    ux, uy = U
    vx, vy = V
    px, py = P
    tw, th = tex.size
    det = ux * vy - uy * vx
    a, b, c = tw * vy / det, -tw * vx / det, tw * (-vy * px + vx * py) / det
    d, e, f = th * -uy / det, th * ux / det, th * (uy * px - ux * py) / det
    try:
        return tex.transform((W, H), Image.AFFINE, (a, b, c, d, e, f), Image.LANCZOS)
    except ValueError:
        return tex.transform((W, H), Image.AFFINE, (a, b, c, d, e, f), Image.BILINEAR)


def cube(top, side, bottom, size=256, out=760):
    """Isometric cube mock-up so the block can actually be judged."""
    W, H = out, int(out * 1.16)
    bg = np.empty((H, W, 3), dtype=np.uint8)
    for y in range(H):
        t = y / H
        bg[y] = (28 + 10 * t, 31 + 11 * t, 36 + 13 * t)
    img = Image.fromarray(bg, "RGB").convert("RGBA")

    cx = W / 2
    hw, hh, D = W * 0.395, W * 0.1975, W * 0.395
    y0 = H * 0.19
    T = (cx, y0)
    R = (cx + hw, y0 + hh)
    B = (cx, y0 + 2 * hh)
    L = (cx - hw, y0 + hh)

    faces = ((top, T, (hw, hh), (-hw, hh), 1.06),
             (side, L, (hw, hh), (0, D), 0.70),
             (side, B, (hw, -hh), (0, D), 0.88))

    for tex, P, U, V, mul in faces:
        t = tex.convert("RGBA")
        f = face_affine(t, P, U, V, W, H)
        a = np.asarray(f, dtype=np.float64)
        a[..., :3] *= mul
        f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        m = Image.new("L", (W, H), 0)
        P1 = (P[0] + U[0], P[1] + U[1])
        P2 = (P[0] + U[0] + V[0], P[1] + U[1] + V[1])
        ImageDraw.Draw(m).polygon([P, P1, P2, (P[0] + V[0], P[1] + V[1])], fill=255)
        img.paste(f, (0, 0), m)

    # contact shadow under the block
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    base = y0 + 2 * hh + D
    ds.polygon([(cx - hw, base - hh - D + 14), (cx, base + 14),
                (cx + hw, base - hh - D + 14), (cx, base - 2 * hh - D + 30)],
               fill=(0, 0, 0, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    img.alpha_composite(sh)
    return img.convert("RGB")


def contact(top, side, bottom, size=256):
    pad, lab = 26, 34
    W = 3 * size + 4 * pad
    H = size + lab + 2 * pad
    img = Image.new("RGB", (W, H), (26, 28, 32))
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansCondensed.ttf", 20)
    except OSError:
        f = ImageFont.load_default()
    for i, (nm, t) in enumerate((("grass_block_top", top),
                                 ("grass_block_side", side),
                                 ("grass_block_bottom", bottom))):
        x = pad + i * (size + pad)
        img.paste(t, (x, pad + lab))
        d.text((x, pad + 6), nm + ".png", font=f, fill=(210, 214, 220))
        d.rectangle([x, pad + lab, x + size - 1, pad + lab + size - 1], outline=(70, 74, 82))
    return img


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 4242
    mcgen._rng.seed(seed)
    np.random.seed(seed)
    # one stream per face: distinct but reproducible
    streams = {k: random.Random(seed + i) for i, k in
               enumerate(("top", "side", "front", "bottom", "dirt"))}

    os.makedirs(TEX, exist_ok=True)
    top = make_top(S, streams["top"])
    side = make_side(S, streams["side"])
    front = make_side(S, streams["front"])   # 1.20.2+ grass_block_front
    bottom = make_bottom(S, streams["bottom"])
    dirt = make_dirt(S, streams["dirt"])

    faces = (("grass_block_top", top), ("grass_block_side", side),
             ("grass_block_front", front), ("grass_block_bottom", bottom),
             ("dirt", dirt))
    for nm, t in faces:
        t.save(os.path.join(TEX, nm + ".png"))

    here = os.path.dirname(os.path.abspath(__file__))
    cube(top, side, bottom).save(os.path.join(here, "preview_grass.png"))
    contact(top, side, bottom).save(os.path.join(here, "sheet_grass.png"))

    # tiling proof: 2x2 of the top face, seams should be invisible
    t2 = Image.new("RGB", (2 * S, 2 * S))
    for i in range(2):
        for j in range(2):
            t2.paste(top, (i * S, j * S))
    t2.save(os.path.join(here, "tilecheck_top.png"))

    write_mcmeta()
    print(f"seed={seed}")
    for p in ("preview_grass.png", "sheet_grass.png", "tilecheck_top.png"):
        print(" ", os.path.join(here, p))
    print("  ", TEX)


PACK_MCMETA = """{
  "pack": {
    "description": "Photoreal 256x256 block textures",
    "pack_format": 34,
    "supported_formats": { "min": 8, "max": 999 }
  }
}
"""


def write_mcmeta():
    with open(os.path.join(OUT, "pack.mcmeta"), "w") as fh:
        fh.write(PACK_MCMETA)


if __name__ == "__main__":
    main()
