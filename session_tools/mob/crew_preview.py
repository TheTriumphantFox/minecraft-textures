"""Render the villager characters and the Marine pillager in the game's own draw order, from its real boxes.

Usage: python3 crew_preview.py <out.png> [name ...]     front, angle and rear of each, over a biome's clothes
       TEX=<textures folder> reads another build (default: hand_mobs/, falling back to pack/)
"""
import copy
import json
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import preview as P

HERE = Path(__file__).resolve().parent
OP = HERE.parents[1] / "one_piece_sample"
ROOTS = [Path(os.environ["TEX"])] if os.environ.get("TEX") else [OP / "hand_mobs", OP / "pack/assets/minecraft/textures"]
P.M.update(json.loads((HERE / "more.json").read_text()))
Z = [0.0] * 6 + [1.0]


def part(name, cubes, pose=Z):
    return {"part": name, "pose": pose, "cubes": [{"o": o, "d": d, "uv": uv, "mirror": m, "grow": g} for o, d, uv, m, g in cubes]}


LEGS = [part("root/right_leg", [([-2, 0, -2], [4, 12, 4], [0, 22], False, 0)], [-2, 12, 0, 0, 0, 0, 1]),
        part("root/left_leg", [([-2, 0, -2], [4, 12, 4], [0, 22], True, 0)], [2, 12, 0, 0, 0, 0, 1])]
BODY = [part("root", []), part("root/head", [([-4, -10, -4], [8, 10, 8], [0, 0], False, 0)]),
        part("root/head/nose", [([-1, -1, -6], [2, 4, 2], [24, 0], False, 0)], [0, -2, 0, 0, 0, 0, 1]),
        part("root/body", [([-4, 0, -3], [8, 12, 6], [16, 20], False, 0), ([-4, 0, -3], [8, 20, 6], [0, 38], False, .5)])]
# IllagerModel as a pillager shows it: no hat box, free arms. Here they hold a crossbow out in front.
P.M["Pillager"] = {"tex": [64, 64], "parts": BODY + LEGS + [
    part("root/right_arm", [([-3, -2, -2], [4, 12, 4], [40, 46], False, 0)], [-5, 2, 0, -1.47, -.3, 0, 1]),
    part("root/left_arm", [([-1, -2, -2], [4, 12, 4], [40, 46], True, 0)], [5, 2, 0, -1.5, .6, 0, 1])]}
# a vindicator at rest folds its arms like a villager
P.M["Vindicator"] = {"tex": [64, 64], "parts": BODY + LEGS + [q for q in P.M["VillagerModel"]["parts"] if q["part"] == "root/arms"]}
no_head = copy.deepcopy(P.M["VillagerModel"])
for q in no_head["parts"]:
    if q["part"].startswith("root/head"):
        q["cubes"] = []
P.M["VillagerNoHead"] = no_head


def find(rel):
    for r in ROOTS:
        if (r / f"{rel}.png").exists():
            return r / f"{rel}.png"
    return OP / "pack/assets/minecraft/textures" / f"{rel}.png"


def passes(name, biome="plains", level="gold"):
    if name == "pillager":
        return [("Pillager", find("entity/illager/pillager"))]
    if name.startswith("vindicator"):  # "vindicator_attack" shows the free arms
        return [("Pillager" if name.endswith("attack") else "Vindicator", find("entity/illager/vindicator"))]
    if name == "none":
        return [("VillagerModel", find("entity/villager/villager")), ("VillagerModel", find(f"entity/villager/type/{biome}"))]
    job = find(f"entity/villager/profession/{name}")
    meta = Path(f"{job}.mcmeta")
    hat = json.loads(meta.read_text())["villager"]["hat"] if meta.exists() else "none"
    return [("VillagerModel", find("entity/villager/villager")), ("VillagerNoHead" if hat == "full" else "VillagerModel", find(f"entity/villager/type/{biome}")),
            ("VillagerModel", job)] + ([("VillagerModel", find(f"entity/villager/profession_level/{level}"))] if name != "nitwit" else [])


def render(layers, yaw, pitch=14, size=420, ss=2, c=(0., -7., 0.), ext=19.5):
    """preview.render, for several passes: a later pass wins where the depth is equal, as in the game.
    The camera looks along +z, so +x is on the left of the picture; preview.py has that mirrored."""
    W = size * ss
    frame, zb = np.zeros((W, W, 4), np.float32), np.full((W, W), np.inf)
    c = np.array(c)
    yw, pt = math.radians(yaw), math.radians(-pitch)
    V = np.array([[1, 0, 0], [0, math.cos(pt), -math.sin(pt)], [0, math.sin(pt), math.cos(pt)]]) @ \
        np.array([[math.cos(yw), 0, math.sin(yw)], [0, 1, 0], [-math.sin(yw), 0, math.cos(yw)]])
    scale = W * .47 / ext
    for model, path in layers:
        tex = np.asarray(Image.open(path).convert("RGBA"), np.float32)
        for Pq, uv in P.quads(model):
            Q = (Pq * np.array([-1., -1., 1.]) - c) @ V.T
            n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
            ln = np.linalg.norm(n)
            if ln < 1e-9:
                continue
            n = n / ln
            shade = .7 + .3 * max(abs(n[2]) * .9, n[1] if n[1] > 0 else 0)
            Sx = np.stack([W / 2 - Q[:, 0] * scale, W / 2 - Q[:, 1] * scale, Q[:, 2]], 1)
            for t in ((0, 1, 2), (0, 2, 3)):
                a, b, d = Sx[list(t)]
                ta, tb, td = uv[list(t)]
                x0, x1 = max(int(min(a[0], b[0], d[0])), 0), min(int(max(a[0], b[0], d[0])) + 1, W - 1)
                y0, y1 = max(int(min(a[1], b[1], d[1])), 0), min(int(max(a[1], b[1], d[1])) + 1, W - 1)
                area = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
                if x1 < x0 or y1 < y0 or abs(area) < 1e-6:
                    continue
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                px, py = xx + .5, yy + .5
                w0 = ((b[0] - px) * (d[1] - py) - (d[0] - px) * (b[1] - py)) / area
                w1 = ((d[0] - px) * (a[1] - py) - (a[0] - px) * (d[1] - py)) / area
                w2 = 1 - w0 - w1
                zz = w0 * a[2] + w1 * b[2] + w2 * d[2]
                tx = np.clip(((w0 * ta[0] + w1 * tb[0] + w2 * td[0]) / 64 * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)
                ty = np.clip(((w0 * ta[1] + w1 * tb[1] + w2 * td[1]) / 64 * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
                s = tex[ty, tx]
                keep = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (s[..., 3] > 127) & (zz <= zb[yy, xx] + 1e-6)
                iy, ix = yy[keep], xx[keep]
                zb[iy, ix] = zz[keep]
                frame[iy, ix, :3] = s[keep][:, :3] * shade
                frame[iy, ix, 3] = 255
    return Image.fromarray(frame.astype(np.uint8), "RGBA").reduce(ss)


WHO = {"farmer": "Luffy", "fisherman": "Jinbe", "butcher": "Sanji", "cleric": "Law", "librarian": "Robin", "cartographer": "Nami",
       "fletcher": "Usopp", "weaponsmith": "Zoro", "toolsmith": "Franky", "shepherd": "Brook", "armorer": "Kid", "leatherworker": "Ace",
       "mason": "Oden", "nitwit": "Buggy", "pillager": "Marine", "vindicator": "Morgan", "vindicator_attack": "Morgan, arms free", "none": "no job"}


def sheet(names, out, views=(0, 35, 150), cols=2, size=300, biomes=("plains",)):
    font = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 17)
    cw, ch = size * len(views), size + 26
    rows = -(-len(names) // cols)
    s = Image.new("RGBA", (cols * cw, rows * ch), (143, 182, 220, 255))
    d = ImageDraw.Draw(s)
    for i, n in enumerate(names):
        x, y = (i % cols) * cw, (i // cols) * ch
        d.text((x + 8, y + 3), f"{n}: {WHO.get(n, n)}", fill=(16, 32, 58, 255), font=font)
        for j, v in enumerate(views):
            s.alpha_composite(render(passes(n, biomes[i % len(biomes)]), v, size=size), (x + j * size, y + 26))
    s.convert("RGB").save(out)


if __name__ == "__main__":
    sheet(sys.argv[2:] or list(WHO), sys.argv[1], biomes=("plains", "desert", "snow", "swamp", "savanna", "taiga", "jungle"))
