"""Render the tier 3 mobs (Pacifista golem, Thriller Bark zombies, fish-men, Sea Kings, Kizaru, Matsuge)
from the game's real boxes, vanilla beside v1.6 (the filter) beside the new drawing.

Usage: python3 tier3_preview.py <out.png> [mob ...]
Models come from tier3.json (dumped from the 26.4 client with dump/E.java); poses below are the
ones each mob shows most (zombie arms out, the evoker's arms crossed or raised to cast).
"""
import copy
import json
import math
import sys
import zipfile
import io
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import preview as P

HERE = Path(__file__).resolve().parent
OP = HERE.parents[1] / "one_piece_sample"
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
HAND = OP / "hand_mobs"
PACK = OP / "pack/assets/minecraft/textures"
V16 = OP.parent / "archive-op-tier1-2026-12-17/OnePiece-Style-Full-128.zip"  # the release before this work
P.M.update(json.loads((HERE / "tier3.json").read_text()))


def variant(base, name, drop=(), pose=None, grow=0.0):
    m = copy.deepcopy(P.M[base])
    m["parts"] = [p for p in m["parts"] if not any(p["part"] == d or p["part"].startswith(d + "/") for d in drop)]
    for p in m["parts"]:
        if pose and p["part"] in pose:
            p["pose"][3:6] = pose[p["part"]]
        for c in p["cubes"]:
            c["grow"] = (c.get("grow") or 0) + grow
    P.M[name] = m


ARMS_OUT = {"root/right_arm": [-1.45, -.1, 0], "root/left_arm": [-1.45, .1, 0]}
variant("ZombieModel", "Zombie", pose=ARMS_OUT)
variant("ZombieModel", "ZombieHat", pose=ARMS_OUT)
variant("DrownedModel", "Drowned", pose=ARMS_OUT)
variant("DrownedModel", "DrownedOuter", pose=ARMS_OUT, grow=.25)
variant("FrostbiteModel", "Frostbite", pose=ARMS_OUT)
variant("FrostbiteModel", "FrostbiteOuter", pose=ARMS_OUT, grow=.25)
variant("BabyZombieModel", "BabyZombie", pose=ARMS_OUT)
variant("BabyDrownedModel", "BabyDrowned", pose=ARMS_OUT)
variant("BabyDrownedModel", "BabyDrownedOuter", pose=ARMS_OUT, grow=.25)
variant("ZombieVillagerModel", "ZombieVillager", drop=("root/head/hat",), pose=ARMS_OUT)
variant("BabyZombieVillagerModel", "BabyZombieVillager", drop=("root/head/hat", "root/head/hat_rim"), pose=ARMS_OUT)
variant("IllagerModel", "Evoker", drop=("root/head/hat", "root/right_arm", "root/left_arm"))
variant("IllagerModel", "EvokerCast", drop=("root/head/hat", "root/arms"),
        pose={"root/right_arm": [0, 0, 2.4], "root/left_arm": [0, 0, -2.4]})
variant("IronGolemModel", "Golem")
variant("GuardianModel", "Guardian")
variant("AdultCamelModel", "Camel")
variant("BabyCamelModel", "BabyCamel")

# mob: (title, [(model, texture), ...] drawn in order, views)
MOBS = {
    "zombie": ("Zombie: Thriller Bark zombie", [("Zombie", "entity/zombie/zombie")]),
    "zombie_baby": ("Baby zombie", [("BabyZombie", "entity/zombie/zombie_baby")]),
    "husk": ("Husk: desert zombie", [("Zombie", "entity/zombie/husk")]),
    "husk_baby": ("Baby husk", [("BabyZombie", "entity/zombie/husk_baby")]),
    "frostbite": ("Frostbite: frozen zombie", [("Frostbite", "entity/zombie/frostbite"), ("FrostbiteOuter", "entity/zombie/frostbite_outer_layer")]),
    "frostbite_baby": ("Baby frostbite", [("BabyZombie", "entity/zombie/frostbite_baby")]),
    "zombie_villager": ("Zombie villager", [("ZombieVillager", "entity/zombie_villager/zombie_villager")]),
    "zombie_villager_baby": ("Baby zombie villager", [("BabyZombieVillager", "entity/zombie_villager/zombie_villager_baby")]),
    "drowned": ("Drowned: fish-man", [("Drowned", "entity/zombie/drowned"), ("DrownedOuter", "entity/zombie/drowned_outer_layer")]),
    "drowned_baby": ("Baby drowned", [("BabyDrowned", "entity/zombie/drowned_baby"), ("BabyDrownedOuter", "entity/zombie/drowned_outer_layer_baby")]),
    "evoker": ("Evoker: Admiral Kizaru", [("Evoker", "entity/illager/evoker")]),
    "evoker_cast": ("Evoker casting", [("EvokerCast", "entity/illager/evoker")]),
    "golem": ("Iron golem: Pacifista", [("Golem", "entity/iron_golem/iron_golem")]),
    "guardian": ("Guardian: Sea King", [("Guardian", "entity/guardian/guardian")]),
    "elder": ("Elder guardian: old Sea King", [("Guardian", "entity/guardian/guardian_elder")]),
    "camel": ("Camel: Matsuge", [("Camel", "entity/camel/camel")]),
    "camel_baby": ("Baby camel", [("BabyCamel", "entity/camel/camel_baby")]),
}


def vanilla(rel):
    with zipfile.ZipFile(JAR) as z:
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{rel}.png"))).convert("RGBA")


def source(which, rel):
    if which == "vanilla":
        return vanilla(rel)
    if which == "pack":
        with zipfile.ZipFile(V16) as z:
            return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{rel}.png"))).convert("RGBA")
    p = HAND / f"{rel}.png"
    return Image.open(p if p.exists() else PACK / f"{rel}.png").convert("RGBA")


def render(layers, yaw, pitch=14, size=300, ss=2):
    """Several passes; a later pass wins where depth is equal, as in the game. Framed to the first layer's boxes."""
    W = size * ss
    frame, zb = np.zeros((W, W, 4), np.float32), np.full((W, W), np.inf)
    yw, pt = math.radians(yaw), math.radians(-pitch)
    V = np.array([[1, 0, 0], [0, math.cos(pt), -math.sin(pt)], [0, math.sin(pt), math.cos(pt)]]) @ \
        np.array([[math.cos(yw), 0, math.sin(yw)], [0, 1, 0], [-math.sin(yw), 0, math.cos(yw)]])
    flip = np.array([-1., -1., 1.])
    pts = np.concatenate([q[0] for q in P.quads(layers[0][0])]) * flip
    c = (pts.min(0) + pts.max(0)) / 2
    ext = np.abs(pts - c).max() * 1.05
    scale = W * .47 / ext
    for model, im in layers:
        tw, th = P.M[model]["tex"]
        tex = np.asarray(im, np.float32)
        for Pq, uv in P.quads(model):
            Q = (Pq * flip - c) @ V.T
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
                tx = np.clip(((w0 * ta[0] + w1 * tb[0] + w2 * td[0]) / tw * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)
                ty = np.clip(((w0 * ta[1] + w1 * tb[1] + w2 * td[1]) / th * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
                s = tex[ty, tx]
                keep = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (s[..., 3] > 127) & (zz <= zb[yy, xx] + 1e-6)
                iy, ix = yy[keep], xx[keep]
                zb[iy, ix] = zz[keep]
                frame[iy, ix, :3] = s[keep][:, :3] * shade
                frame[iy, ix, 3] = 255
    return Image.fromarray(frame.astype(np.uint8), "RGBA").reduce(ss)


def sheet(names, out, columns=("vanilla", "v1.6", "new"), views=(30, 160), size=260):
    font = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 17)
    small = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 14)
    cw = size * len(views)
    s = Image.new("RGBA", (len(columns) * cw, len(names) * (size + 30) + 26), (143, 182, 220, 255))
    d = ImageDraw.Draw(s)
    for j, col in enumerate(columns):
        d.text((j * cw + 8, 4), col, fill=(16, 32, 58, 255), font=font)
    for i, n in enumerate(names):
        title, layers = MOBS[n]
        y = 26 + i * (size + 30)
        d.text((8, y + 4), title, fill=(16, 32, 58, 255), font=small)
        for j, col in enumerate(columns):
            which = {"v1.6": "pack"}.get(col, col)
            ls = [(m, source(which, rel)) for m, rel in layers]
            for k, v in enumerate(views):
                s.alpha_composite(render(ls, v, size=size), (j * cw + k * size, y + 26))
    s.convert("RGB").save(out)


if __name__ == "__main__":
    sheet(sys.argv[2:] or list(MOBS), sys.argv[1])
