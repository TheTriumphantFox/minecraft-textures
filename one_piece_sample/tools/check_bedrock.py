#!/usr/bin/env python3
"""Acceptance for the Bedrock pack: the .mcpack itself, against Mojang's bedrock-samples.

  python3 tools/check_bedrock.py [file.mcpack]

Exit 0 only if every check passes. These catch files the game would ignore, stretch or misread. They do
not judge the art (see bedrock_preview.py and the contact sheets), and nothing here runs the game.
"""
import io
import json
import re
import sys
import uuid
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "OnePiece-Style-Full-128-Bedrock.mcpack"
SAMPLES = Path.home() / "Projects/minecraft-reference/bedrock-1.26.70/bedrock-samples-v1.26.70.3-full.zip"
RP = "resource_pack/"
fails = 0


def check(name, bad, detail=""):
    global fails
    bad = list(bad) if not isinstance(bad, bool) else ([] if bad else ["no"])
    fails += bool(bad)
    print(("FAIL " if bad else "PASS ") + name + (f"  {detail}" if detail else "") + (f"  {len(bad)}: {bad[:8]}" if bad else ""))


def pic(z, n):
    return Image.open(io.BytesIO(z.read(n)))


def lang(b):
    out = {}
    for line in b.decode("utf-8-sig").splitlines():
        line = line.split("\t")[0]
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k] = v
    return out


z, v = zipfile.ZipFile(PACK), zipfile.ZipFile(SAMPLES)
names, theirs = set(z.namelist()), set(v.namelist())
check("zip is sound", z.testzip() is None)
check("manifest.json sits at the top", "manifest.json" in names)
m = json.loads(z.read("manifest.json"))
ids = [m["header"]["uuid"], m["modules"][0]["uuid"]]
check("manifest", [e for e, ok in (("format", m["format_version"] == 2), ("resources", m["modules"][0]["type"] == "resources"),
      ("uuids", len(set(ids)) == 2 and all(uuid.UUID(i).version == 4 for i in ids)), ("pbr", "pbr" in m.get("capabilities", []))) if not ok])
for n in names:
    if n.endswith(".json"):
        json.loads(z.read(n))

pics = sorted(n for n in names if n.startswith("textures/") and n.endswith((".png", ".tga")))
check("every picture has the name and type of one of Mojang's", [n for n in pics if RP + n not in theirs], f"{len(pics)} pictures")
sets = {n for n in theirs if n.endswith(".texture_set.json")}
stem = lambda n: n.rsplit(".", 1)[0]
check("a texture set beside each picture that has one in the game",
      [n for n in pics if RP + stem(n) + ".texture_set.json" in sets and stem(n) + ".texture_set.json" not in names])
check("each texture set points at its own picture", [n for n in names if n.endswith(".texture_set.json") and
      (json.loads(z.read(n))["minecraft:texture_set"]["color"] != n.rsplit("/", 1)[1][:-17] or
       not {n[:-17] + ".png", n[:-17] + ".tga"} & names)])

shape, tall, mode, blank, glow, see = [], [], [], [], [], []
total = 0
for n in pics:
    a, b = pic(z, n), pic(v, RP + n)
    total += a.width * a.height * 4
    if a.width * b.height != a.height * b.width:
        shape.append((n, a.size, b.size))
    if max(a.size) > 4096:
        tall.append(n)
    if a.mode not in ("RGBA", "RGB"):
        mode.append((n, a.mode))
    A, B = np.asarray(a.convert("RGBA"))[..., 3], np.asarray(b.convert("RGBA"))[..., 3]
    if (B > 0).any() and not (A > 0).any():
        blank.append(n)
    if n.endswith(".tga") and n.startswith("textures/entity/") and not re.search(r"banner|professions|drowned|dragon", n):
        k = a.width // b.width
        if not (A == B.repeat(k, 0).repeat(k, 1)).all():
            glow.append(n)
    if n.startswith("textures/blocks/") and B.min() == 255 and A.min() < 255:
        see.append(n)
check("same proportions as Mojang's, so animations keep their frames and mobs their boxes", shape)
check("nothing taller or wider than 4096", tall, f"{total / 1e6:.0f} MB of pixels if all were loaded at once")
check("texture memory inside Mojang's budget for mid-range devices", total <= 524_288_000)
check("full colour files, no palettes", mode)
check("nothing went blank", blank)
check("glow and dye masks on mobs are Mojang's, pixel for pixel", glow)
check("no holes in blocks that are solid in the game", see)

ours, game = lang(z.read("texts/en_US.lang")), lang(v.read(RP + "texts/en_US.lang"))
check("every renamed thing exists in the game", [k for k in ours if k not in game and not k.startswith("pack.")], f"{len(ours) - 2} names")
check("no name is Mojang's own", [k for k in ours if game.get(k) == ours[k]])
s = json.loads(z.read("splashes.json"))
check("splashes", s["canMerge"] is True and len(s["splashes"]) > 0, f"{len(s['splashes'])} lines")

got = Counter(n.split("/")[1] for n in pics)
aux = set()
for n in sets:
    d = json.loads(v.read(n))["minecraft:texture_set"]
    aux |= {n.rsplit("/", 1)[0] + "/" + x for k, x in d.items() if k != "color" and isinstance(x, str)}
have = Counter(n.split("/")[2] for n in theirs if n.startswith(RP + "textures/") and n.endswith((".png", ".tga")) and stem(n) not in aux)
print("cover: " + ", ".join(f"{k} {got[k]}/{have[k]}" for k in sorted(got)))
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
