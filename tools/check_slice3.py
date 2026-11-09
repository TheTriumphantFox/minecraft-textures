#!/usr/bin/env python3
"""Acceptance for slice 3: plants and leaves. Exit 0 only if all pass."""
import hashlib, json, os, sys, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(HERE, "pack/assets/minecraft/textures/block")
REF = os.path.expanduser("~/Projects/minecraft-reference/26.3")
sys.path.insert(0, HERE)
import gen_all
import mat_sprite as MS

fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail else ""))


def rgba(path):
    a = np.asarray(Image.open(path).convert("RGBA"))
    return a[:a.shape[1]]


# from the game's BlockColors
TINTED = """grass_block_top grass_block_side_overlay short_grass fern tall_grass_top tall_grass_bottom large_fern_top
large_fern_bottom bush leaf_litter pink_petals_stem wildflowers_stem spruce_leaves birch_leaves oak_leaves jungle_leaves
acacia_leaves dark_oak_leaves mangrove_leaves vine water_still water_flow water_overlay redstone_dust_dot redstone_dust_line0
redstone_dust_line1 sugar_cane melon_stem pumpkin_stem attached_melon_stem attached_pumpkin_stem lily_pad""".split()
names = sorted(n[:-4] for n in os.listdir(PACK) if n.endswith(".png"))
route = {n: gen_all.route(n) for n in names}
print("routes", {m: sum(r == m for r in route.values()) for m in set(route.values())})
check("nothing left as flora", "flora" not in route.values())
check("routes valid", set(route.values()) <= {"fire", "leafy", "leaf", "plant", "guided", "remaster", "match", "keep"})
check("all full-block leaves routed", all(route[n] == "leaf" for n in MS.LEAF_CUBE))

shape_bad, bleed_bad, thin = [], [], []
for n in names:
    if route[n] not in ("plant", "leaf"):
        continue
    a, v = rgba(f"{PACK}/{n}.png"), rgba(f"{REF}/block/{n}.png")
    pm = np.asarray(Image.fromarray(a).resize((16, 16), Image.BOX))[..., 3] > 127
    vm = v[..., 3] > 127
    if a.shape[:2] != (256, 256):
        shape_bad.append((n, a.shape[:2]))
    if abs(pm.mean() - vm.mean()) > (0.16 if route[n] == "plant" else 0.10):
        shape_bad.append((n, round(float(pm.mean()), 2), round(float(vm.mean()), 2)))
    if vm.mean() > 0.05 and pm.mean() < 0.5 * vm.mean():
        thin.append(n)
    if (a[..., 3] == 0).any() and (a[..., :3][a[..., 3] == 0].sum(1) < 30).mean() > (a[..., :3][a[..., 3] > 0].sum(1) < 30).mean() + 0.05:
        bleed_bad.append(n)
    binary = ((a[..., 3] == 0) | (a[..., 3] == 255)).mean()
    if binary < 0.99:
        bleed_bad.append((n, "alpha"))
check("plant and leaf coverage near vanilla", not shape_bad, f"{len(shape_bad)} {shape_bad[:10]}")
check("nothing nearly invisible", not thin, f"{thin[:10]}")
check("no black under transparency, alpha hard", not bleed_bad, f"{bleed_bad[:8]}")

tint_bad = []
for n in TINTED:
    a, v = rgba(f"{PACK}/{n}.png"), rgba(f"{REF}/block/{n}.png")
    m = a[..., 3] > 127
    if np.ptp(v[..., :3][v[..., 3] > 127].mean(0)) > 12:     # vanilla itself is not grey (e.g. leaf_litter accents)
        continue
    per_px = (a[..., :3][m].max(1).astype(int) - a[..., :3][m].min(1)).mean()
    if per_px > 5 or abs(a[..., :3][m].mean() - v[..., :3][v[..., 3] > 127].mean()) > 22:
        tint_bad.append((n, round(float(per_px), 1), round(float(a[..., :3][m].mean())), round(float(v[..., :3][v[..., 3] > 127].mean()))))
check("every tinted texture grey and near vanilla brightness", not tint_bad, str(tint_bad[:10]))

base = dict(reversed(l.split()) for l in open(os.path.join(HERE, "review/baseline3.md5")))
unexpected = []
for n in names:
    if route[n] in ("fire", "leafy", "guided"):
        if hashlib.md5(open(f"{PACK}/{n}.png", "rb").read()).hexdigest() != base[n + ".png"]:
            unexpected.append(n)
check("fire and vines untouched", not unexpected, str(unexpected[:8]))

src = open(os.path.join(HERE, "gen_all.py")).read()
check("hidden_rgb removed", "hidden_rgb" not in src)
txt = open(os.path.join(HERE, "review/REVIEW.md")).read()
check("review has no placeholders or numbers-only rows", "rewritten below" not in txt and "numbers only |" not in txt)
with zipfile.ZipFile(os.path.join(HERE, "Photoreal-256.zip")) as z:
    current = all(hashlib.md5(z.read(f"assets/minecraft/textures/block/{n}.png")).hexdigest() ==
                  hashlib.md5(open(f"{PACK}/{n}.png", "rb").read()).hexdigest()
                  for n in ("oak_leaves", "poppy", "short_grass", "barrel_side", "cherry_door_bottom"))
check("zip is current", current)
print("FAILED" if fails else "ALL PASS", fails)
sys.exit(1 if fails else 0)
