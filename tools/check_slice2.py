#!/usr/bin/env python3
"""Acceptance for slice 2: remaster routing, animation, mcmeta, tint and colour. Exit 0 only if all pass."""
import hashlib, json, os, subprocess, sys, tempfile, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(HERE, "pack/assets/minecraft/textures/block")
REF = os.path.expanduser("~/Projects/minecraft-reference/26.3")
sys.path.insert(0, HERE)
import gen_all

fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail else ""))


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def first(a):
    return a[:a.shape[1]]


# The tint list read from the game's BlockColors, not from models.
TINTED_NOW = ["grass_block_top", "grass_block_side_overlay", "water_still", "water_flow", "water_overlay",
              "redstone_dust_dot", "redstone_dust_line0", "redstone_dust_line1"]
names = sorted(n[:-4] for n in os.listdir(PACK) if n.endswith(".png"))
vanilla = {n[:-4] for n in os.listdir(f"{REF}/block") if n.endswith(".png")}
route = {n: gen_all.route(n) for n in names}
counts = {m: sum(1 for r in route.values() if r == m) for m in set(route.values())}
print("routes", counts)
base = dict(reversed(l.split()) for l in open(os.path.join(HERE, "review/baseline2.md5")))

check("extras removed", not {"grass_block_front", "grass_block_bottom"} & set(names))
check("pillars kept for 1.21.11", {"purpur_pillar", "quartz_pillar"} <= set(names))
check("every vanilla texture present", not vanilla - set(names), str(sorted(vanilla - set(names))[:6]))
check("routes valid", set(route.values()) <= {"fire", "leafy", "leaf", "plant", "guided", "remaster", "match", "flora", "keep"})

flora = {"flower", "crop", "sapling", "roots", "propagule", "web", "leaves"}
bad_cut, bad_rem, bad_col = [], [], []
for n in sorted(vanilla & set(names)):
    v = first(rgba(f"{REF}/block/{n}.png"))
    a = rgba(f"{PACK}/{n}.png")
    m = route[n]
    if m in ("fire", "leafy", "leaf", "plant", "guided", "flora"):
        continue
    if (v[..., 3] > 127).mean() < 0.97 and m != "remaster":
        bad_cut.append(n)
    if m == "remaster":
        w = v.shape[0]
        vf = rgba(f"{REF}/block/{n}.png")
        if a.shape[0] // a.shape[1] != vf.shape[0] // vf.shape[1] or a.shape[1] != 256:
            bad_rem.append((n, "frames", a.shape[:2]))
            continue
        pa = np.asarray(Image.fromarray(first(a)).resize((w, w), Image.NEAREST))[..., 3]
        if not np.array_equal(pa, v[..., 3]):
            bad_rem.append((n, "alpha"))
        vm = v[..., 3] > 127
        if vm.any():
            small = np.asarray(Image.fromarray(first(a)[..., :3]).resize((w, w), Image.BOX)).astype(float)
            d = np.abs(small[vm] - v[..., :3][vm]).mean()
            if d > 22:
                bad_rem.append((n, "colour", round(float(d), 1)))
    if m == "match":
        vm, pm = v[..., 3] > 127, first(a)[..., 3] > 127
        if vm.any() and pm.any():
            d = np.abs(v[..., :3][vm].mean(0) - first(a)[..., :3][pm].mean(0)).max()
            if d > 8:
                bad_col.append((n, round(float(d), 1)))
check("all non-flora cutouts remastered", not bad_cut, f"{len(bad_cut)} {bad_cut[:8]}")
check("remaster keeps frames, alpha, colour", not bad_rem, f"{len(bad_rem)} {bad_rem[:8]}")
check("match within 8 of vanilla mean", len(bad_col) <= 10, f"{len(bad_col)} {bad_col[:10]}")

# black-square renderer gone from every family it was used on
sq = []
for n in names:
    if n in vanilla and gen_all.lookup(n)[2] == "machine":
        a, v = first(rgba(f"{PACK}/{n}.png")), first(rgba(f"{REF}/block/{n}.png"))
        vb = np.asarray(Image.fromarray(v).resize((256, 256), Image.NEAREST))[72:184, 72:184]
        pb = a[72:184, 72:184]
        m = vb[..., 3] > 127
        if not m.any():
            continue
        cp, cv = pb[..., :3][m].mean(), vb[..., :3][m].mean()
        if abs(cp - cv) > 30:
            sq.append(n)
check("no machine face differs from vanilla in its centre", not sq, f"{len(sq)} {sq[:8]}")

# animation and texture metadata
anim_bad, tex_bad, anim = [], [], 0
for f in sorted(os.listdir(f"{REF}/block")):
    if not f.endswith(".png.mcmeta"):
        continue
    n = f[:-11]
    vm = json.load(open(f"{REF}/block/{f}"))
    p = f"{PACK}/{f}"
    if not os.path.exists(p):
        (anim_bad if "animation" in vm else tex_bad).append((n, "missing"))
        continue
    pm = json.load(open(p))
    if vm.get("texture") != pm.get("texture"):
        tex_bad.append((n, "texture differs"))
    if "animation" in vm:
        anim += 1
        a, vf = rgba(f"{PACK}/{n}.png"), rgba(f"{REF}/block/{n}.png")
        if route[n] != "fire":
            if vm != pm:
                anim_bad.append((n, "mcmeta differs"))
            if a.shape[0] // a.shape[1] != vf.shape[0] // vf.shape[1]:
                anim_bad.append((n, "frames", a.shape[:2]))
        if a.shape[0] <= a.shape[1]:
            anim_bad.append((n, "not a strip"))
check("54 animations present and matching", anim == 54 and not anim_bad, f"{anim} {anim_bad[:8]}")
check("texture settings present", not tex_bad, f"{len(tex_bad)} {tex_bad[:8]}")
for f in os.listdir(PACK):
    if f.endswith(".mcmeta"):
        json.load(open(f"{PACK}/{f}"))

# tint
tint_bad = []
for n in TINTED_NOW:
    a, v = first(rgba(f"{PACK}/{n}.png")), first(rgba(f"{REF}/block/{n}.png"))
    pm, vm = a[..., 3] > 127, v[..., 3] > 127
    mean = a[..., :3][pm].mean(0)
    if mean.max() - mean.min() > 6 or abs(mean.mean() - v[..., :3][vm].mean()) > 15:
        tint_bad.append((n, np.round(mean).tolist()))
check("tinted textures grey at vanilla brightness", not tint_bad, str(tint_bad))

# scope: everything routed elsewhere stays as it was
changed = []
for n in names:
    if route[n] in ("fire", "leafy", "guided"):
        if hashlib.md5(open(f"{PACK}/{n}.png", "rb").read()).hexdigest() != base.get(n + ".png"):
            changed.append(n)
check("fire and vines untouched", not changed, f"{len(changed)} {changed[:8]}")

# pack
with zipfile.ZipFile(os.path.join(HERE, "Photoreal-256.zip")) as z, tempfile.TemporaryDirectory() as td:
    zn = z.namelist()
    z.extract("pack.mcmeta", td)
    cp = f"{REF}/client.jar:{REF}/lib/*"
    r = subprocess.run(["java", "-cp", cp, os.path.join(HERE, "tools/McmetaCheck.java"), os.path.join(td, "pack.mcmeta")],
                       cwd=td, capture_output=True, text=True)
    current = all(hashlib.md5(z.read(f"assets/minecraft/textures/block/{n}.png")).hexdigest() ==
                  hashlib.md5(open(f"{PACK}/{n}.png", "rb").read()).hexdigest() for n in ("barrel_side", "water_still", "stone"))
check("zip mcmeta compatible", "compat=COMPATIBLE" in r.stdout)
check("zip is current", current)
check("zip has all mcmeta", sum(n.endswith(".png.mcmeta") for n in zn) >= 105, str(sum(n.endswith(".png.mcmeta") for n in zn)))
check("zip has no project files", not [n for n in zn if n.split("/")[0] in ("tools", "review", "logs", "reference")])
print("FAILED" if fails else "ALL PASS", fails)
sys.exit(1 if fails else 0)
