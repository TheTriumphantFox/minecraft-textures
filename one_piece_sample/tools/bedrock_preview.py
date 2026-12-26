#!/usr/bin/env python3
"""Draw Bedrock mobs from Mojang's own geometry files, Mojang's texture beside ours, front and back.

  python3 tools/bedrock_preview.py <pack_bedrock folder> <out.png> [mob ...]

Models and vanilla textures come from the bedrock-samples zip. The villager layers are combined the way
the game's mask does it: where the job texture is transparent and black, the biome layer is hidden.
"""
import io
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SAMPLES = Path.home() / "Projects/minecraft-reference/bedrock-1.26.70/bedrock-samples-v1.26.70.3-full.zip"
Z = zipfile.ZipFile(SAMPLES)
NAMES = set(Z.namelist())
V = "entity/villager2/"

# mob: (geometry, layers). A layer is a texture, or (biome, job) for a masked pair
MOBS = {
    "zombie": ("geometry.zombie.v1.8", ["entity/zombie/zombie"]),
    "husk": ("geometry.zombie.husk.v1.8", ["entity/zombie/husk"]),
    "drowned": ("geometry.zombie.drowned.v1.16", ["entity/zombie/drowned"]),
    "drowned_baby": ("geometry.zombie.baby", ["entity/zombie/drowned_baby"]),
    "frostbite": ("geometry.frostbite", ["entity/frostbite/frostbite"]),
    "dolphin": ("geometry.dolphin", ["entity/dolphin"]),
    "dolphin_baby": ("geometry.dolphin.baby", ["entity/dolphin/dolphin_baby"]),
    "dragon": ("geometry.dragon", ["entity/dragon/dragon"]),
    "camel": ("geometry.camel", ["entity/camel/camel"]),
    "iron_golem": ("geometry.irongolem", ["entity/iron_golem"]),
    "evoker": ("geometry.evoker.v1.8", ["entity/illager/evoker"]),
    "pillager": ("geometry.pillager", ["entity/pillager"]),
    "vindicator": ("geometry.vindicator.v1.8", ["entity/vindicator"]),
    "guardian": ("geometry.guardian.v1.8", ["entity/guardian"]),
    "cow": ("geometry.cow.v2", ["entity/cow/cow_v2"]),
    "cow_cold": ("geometry.cow.cold", ["entity/cow/cow_cold"]),
    "chicken": ("geometry.chicken.v1.12", ["entity/chicken/chicken"]),
    "sheep": ("geometry.sheep.v1.8", ["entity/sheep/sheep"]),
    "wolf_tame": ("geometry.wolf", ["entity/wolf/wolf_tame"]),
    "spider": ("geometry.spider.v1.8", ["entity/spider/spider"]),
    "no_job": ("geometry.villager_v2", [V + "villager", (V + "biomes/biome_plains", None)]),
    "zombie_farmer": ("geometry.zombie.villager_v2", ["entity/zombie_villager2/zombie-villager",
                      ("entity/zombie_villager2/biomes/biome-desert-zombie", "entity/zombie_villager2/professions/farmer")]),
}
for i, j in enumerate(("farmer", "fisherman", "butcher", "cleric", "librarian", "cartographer", "fletcher", "weaponsmith",
                       "toolsmith", "shepherd", "armorer", "leatherworker", "stonemason", "nitwit")):
    biome = ("desert", "jungle", "plains", "savanna", "snow", "swamp", "taiga")[i % 7]
    MOBS[j] = ("geometry.villager_v2", [V + "villager", (V + f"biomes/biome_{biome}", V + f"professions/{j}")])


def loads(b):
    t = re.sub(r"/\*.*?\*/", "", b.decode("utf-8-sig"), flags=re.S)
    t = re.sub(r'(?m)(^|[\s,{\[\]}"\d])//.*$', r"\1", t)
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", t))


GEO = {}
for n in sorted(NAMES):
    if re.match(r"resource_pack/models/(entity/.*|mobs)\.json$", n):
        d = loads(Z.read(n))
        for g in d.get("minecraft:geometry", []):
            q = g["description"]
            GEO[q["identifier"]] = (None, q.get("texture_width", 64), q.get("texture_height", 64), g.get("bones", []))
        for k, g in d.items():
            if k.startswith("geometry."):
                name, _, base = k.partition(":")
                GEO[name] = (base or None, g.get("texturewidth"), g.get("textureheight"), g.get("bones", []))


def geometry(name):
    base, w, h, bones = GEO[name]
    bones = {b["name"].lower(): dict(b) for b in bones}
    if base:
        bw, bh, up = geometry(base)
        w, h = w or bw, h or bh
        merged = {k: dict(v) for k, v in up.items()}
        for k, b in bones.items():
            merged.setdefault(k, {}).update(b)
        bones = merged
    return w or 64, h or 32, bones


def rot(r):
    x, y, z = (math.radians(a) for a in r)
    x = -x
    X = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Y = np.array([[math.cos(-y), 0, math.sin(-y)], [0, 1, 0], [-math.sin(-y), 0, math.cos(-y)]])
    Zr = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Zr @ Y @ X


def faces(name):
    """Every face as (top-left, top-right, bottom-left corners, u, v, w, h) in texture pixels."""
    tw, th, bones = geometry(name)
    out = []
    for b in bones.values():
        if b.get("neverRender"):
            continue
        if b["name"].lower() == "brim":  # the game's animation lays the hat brim flat
            b["rotation"] = [-90, 0, 0]
        chain = []
        c = b
        while c:
            r = np.add(c.get("rotation", [0, 0, 0]), c.get("bind_pose_rotation", [0, 0, 0])) if c is b else c.get("rotation", [0, 0, 0])
            chain.append((np.array(c.get("pivot", [0, 0, 0]), float), rot(r)))
            c = bones.get((c.get("parent") or "").lower())
        for q in b.get("cubes", []):
            if not isinstance(q.get("uv"), list):
                continue
            o, s = np.array(q["origin"], float), np.array(q["size"], float)
            g = q.get("inflate", b.get("inflate", 0)) or 0
            (x0, y0, z0), (x1, y1, z1) = o - g, o + s + g
            u, v = q["uv"]
            w, h, d = (math.floor(a) for a in s)
            if q.get("mirror", b.get("mirror")):
                x0, x1 = x1, x0
            f = [((x1, y1, z0), (x0, y1, z0), (x1, y0, z0), u + d, v + d, w, h),
                 ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1), u, v + d, d, h),
                 ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0), u + d + w, v + d, d, h),
                 ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1), u + 2 * d + w, v + d, w, h),
                 ((x1, y1, z1), (x0, y1, z1), (x1, y1, z0), u + d, v, w, d),
                 ((x1, y0, z1), (x0, y0, z1), (x1, y0, z0), u + d + w, v, w, d)]
            for *pts, fu, fv, fw, fh in f:
                if fw <= 0 or fh <= 0:
                    continue
                P = np.array(pts, float)
                for piv, R in chain:
                    P = (P - piv) @ R.T + piv
                out.append((P, fu / tw, fv / th, fw / tw, fh / th))
    return out


def draw(fs, layers, yaw, pitch=18, size=300):
    a, p = math.radians(yaw), math.radians(pitch)
    R = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]]) @ \
        np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    M = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]]) @ R  # seen from -z: +x is on the left, y runs down
    Q = [(P @ M.T, *r) for P, *r in fs]
    pts = np.concatenate([np.concatenate([P, P[1:2] + P[2:3] - P[:1]]) for P, *_ in Q])
    lo, hi = pts.min(0), pts.max(0)
    k = (size - 12) / max(hi[0] - lo[0], hi[1] - lo[1])
    off = np.array([size / 2, size / 2]) - (lo[:2] + hi[:2]) / 2 * k
    img, zb = np.zeros((size, size, 3)), np.full((size, size), 1e9)
    img[:] = (104, 134, 168)
    for t in layers:
        H, W = t.shape[:2]
        for P, u, v, w, h in Q:
            A, B, C = P[0], P[1] - P[0], P[2] - P[0]
            q = np.array([A, A + B, A + C, A + B + C])[:, :2] * k + off
            x0, y0 = np.floor(q.min(0)).astype(int).clip(0, size)
            x1, y1 = np.ceil(q.max(0)).astype(int).clip(0, size)
            m = np.array([B[:2] * k, C[:2] * k]).T
            det = np.linalg.det(m)
            if x1 <= x0 or y1 <= y0 or abs(det) < 1e-6:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            st = np.linalg.inv(m) @ np.stack([xx.ravel() + .5 - (A[0] * k + off[0]), yy.ravel() + .5 - (A[1] * k + off[1])])
            s, r = st
            ok = (s >= 0) & (s < 1) & (r >= 0) & (r < 1)
            if not ok.any():
                continue
            zz = A[2] + s * B[2] + r * C[2]
            px = ((u + s * w) * W).astype(int) % W
            py = ((v + r * h) * H).astype(int) % H
            c = t[py, px]
            X, Y = xx.ravel(), yy.ravel()
            ok &= (c[:, 3] > 25) & (zz <= zb[Y, X] + 1e-3)
            n = np.cross(B, C)
            light = .62 + .38 * abs(n @ np.array([.35, -.75, -.55])) / (np.linalg.norm(n) + 1e-9)
            img[Y[ok], X[ok]] = c[ok, :3] * min(light, 1)
            zb[Y[ok], X[ok]] = zz[ok]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def texture(rel, pack):
    """Our file, or Mojang's where the pack leaves it alone (what the game does)."""
    for e in (".tga", ".png"):
        if pack and (pack / "textures" / (rel + e)).exists():
            return np.array(Image.open(pack / "textures" / (rel + e)).convert("RGBA"))
    for e in (".tga", ".png"):
        n = "resource_pack/textures/" + rel + e
        if n in NAMES:
            return np.array(Image.open(io.BytesIO(Z.read(n))).convert("RGBA"))
    raise SystemExit("no texture " + rel)


SEE_THROUGH = {"entity/sheep/sheep", "entity/wolf/wolf_tame", "entity/spider/spider"}  # alpha there is dye or glow, not holes


def layers(spec, pack):
    out = []
    for s in spec:
        if isinstance(s, str):
            t = texture(s, pack)
            if s in SEE_THROUGH:
                t = t.copy()
                t[..., 3] = 255
            out.append(t)
            continue
        biome = texture(s[0], pack)
        if s[1] is None:
            out.append(biome)
            continue
        job = texture(s[1], pack)
        n = max(biome.shape[0], job.shape[0])
        biome, job = (a.repeat(n // a.shape[0], 0).repeat(n // a.shape[1], 1) for a in (biome, job))
        show = np.ceil(job[..., :3].sum(2) / 255 * (1 - job[..., 3] / 255)).clip(0, 1)[..., None]
        out.append((job * (1 - show) + biome * show).astype(np.uint8))
    return out


def main():
    pack, out = Path(sys.argv[1]), sys.argv[2]
    mobs = sys.argv[3:] or list(MOBS)
    s, cols = 220, 2
    cell = 4 * s + 16
    rows = -(-len(mobs) // cols)
    im = Image.new("RGB", (cols * cell, rows * (s + 18)), (30, 34, 40))
    d = ImageDraw.Draw(im)
    for i, m in enumerate(mobs):
        geo, spec = MOBS[m]
        fs = faces(geo)
        x, y = (i % cols) * cell, (i // cols) * (s + 18)
        d.text((x + 4, y + 3), f"{m}:  Mojang front, back  |  ours front, back", fill=(240, 240, 240))
        for j, (p, yaw) in enumerate(((None, 32), (None, 212), (pack, 32), (pack, 212))):
            im.paste(draw(fs, layers(spec, p), yaw, size=s), (x + j * s, y + 18))
    im.save(out)


if __name__ == "__main__":
    main()
