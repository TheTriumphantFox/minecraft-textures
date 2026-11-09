#!/usr/bin/env python3
"""Acceptance for slice 1: pack metadata, fire, guided and leafy sprites, scope. Exit 0 only if all pass."""
import glob, hashlib, json, os, subprocess, sys, tempfile, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(HERE, "pack/assets/minecraft/textures/block")
REF = os.path.expanduser("~/Projects/minecraft-reference/26.3")
sys.path.insert(0, HERE)
import gen_all
import mat_sprite as MS

FIRE = {"fire_0": 16, "fire_1": 16, "soul_fire_0": 16, "soul_fire_1": 16,
        "campfire_fire": 8, "soul_campfire_fire": 8}
LEAFY = set(MS.LEAFY)
VINE = sorted(n[:-4] for n in os.listdir(PACK) if n.endswith(".png") and
              (gen_all.lookup(n[:-4]) or (0, 0, ""))[2] == "vine")
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail else ""))


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def small(a):
    return np.asarray(Image.fromarray(a).resize((16, 16), Image.BOX))[..., 3] > 127


def mcmeta(path):
    with tempfile.TemporaryDirectory() as td:
        cp = f"{REF}/client.jar:{REF}/lib/*"
        r = subprocess.run(["java", "-cp", cp, os.path.join(HERE, "tools/McmetaCheck.java"), path],
                           cwd=td, capture_output=True, text=True)
    return [l.split("]: ")[-1] for l in r.stdout.splitlines() if "STRICT" in l or "FALLBACK" in l]


# 1. metadata, directly and from the zip
lines = mcmeta(os.path.join(HERE, "pack/pack.mcmeta"))
check("pack.mcmeta compatible", any("STRICT: OK" in l and "compat=COMPATIBLE" in l for l in lines), " ".join(lines)[:90])
with zipfile.ZipFile(os.path.join(HERE, "Photoreal-256.zip")) as z, tempfile.TemporaryDirectory() as td:
    names = z.namelist()
    z.extract("pack.mcmeta", td)
    lines = mcmeta(os.path.join(td, "pack.mcmeta"))
    packed_fire = hashlib.md5(z.read("assets/minecraft/textures/block/fire_0.png")).hexdigest()
check("zip mcmeta compatible", any("compat=COMPATIBLE" in l for l in lines))
check("zip has no project files", not [n for n in names if n.split("/")[0] in ("tools", "review", "logs", "reference")])
check("zip is current", packed_fire == hashlib.md5(open(f"{PACK}/fire_0.png", "rb").read()).hexdigest())

# 2. fire
for n, fr in FIRE.items():
    a = rgba(f"{PACK}/{n}.png")
    v = rgba(f"{REF}/block/{n}.png")
    check(f"{n} size", a.shape[:2] == (256 * fr, 256), str(a.shape[:2]))
    meta = json.load(open(f"{PACK}/{n}.png.mcmeta"))
    check(f"{n} animation", "animation" in meta)
    frames = [a[i * 256:(i + 1) * 256] for i in range(fr)]
    w = v.shape[1]
    vcov = np.mean([(v[i * w:(i + 1) * w, :, 3] > 127).mean() for i in range(v.shape[0] // w)])
    cov = np.mean([small(f).mean() for f in frames])
    check(f"{n} coverage", abs(cov - vcov) <= 0.03, f"{cov:.3f} vs vanilla mean {vcov:.3f}")
    diffs = [np.abs(frames[i].astype(int) - frames[i + 1].astype(int)).mean() for i in range(fr - 1)]
    loop = np.abs(frames[-1].astype(int) - frames[0].astype(int)).mean()
    check(f"{n} frames differ, loop closes", min(diffs) > 0 and loop <= 1.5 * np.median(diffs),
          f"loop {loop:.1f} median {np.median(diffs):.1f}")
    binary = ((a[..., 3] == 0) | (a[..., 3] == 255)).mean()
    check(f"{n} alpha binary", binary >= 0.97, f"{binary:.3f}")
    jump = max(np.abs(np.diff(f[..., :3].astype(float).mean(2), axis=0)).mean(1).max() for f in frames)
    check(f"{n} no seam", jump <= 8, f"max row jump {jump:.1f}")
    if fr == 16:
        # the flame outline barely moves, so compare what changes: each frame minus the mean frame
        lum = np.stack([f[..., :3].astype(float).mean(2) for f in frames])
        lum -= lum.mean(0)
        shifts = []
        for i in range(fr - 1):
            errs = {s: np.abs(lum[i] - np.roll(lum[i + 1], s, axis=0)).mean() for s in range(-40, 41)}
            shifts.append(min(errs, key=errs.get))
        check(f"{n} flames rise", np.median(shifts) > 0, f"median alignment shift {np.median(shifts)} rows")

# 3-5. guided and leafy sprites
check("vine recipe has 22 names", len(VINE) == 22, str(len(VINE)))
for n in VINE:
    a = rgba(f"{PACK}/{n}.png")
    v = rgba(f"{REF}/block/{n}.png")[:16, :16]
    vm, m = v[..., 3] > 127, small(a)
    iou = (vm & m).sum() / max(1, (vm | m).sum())
    need = 0.45 if n in LEAFY else 0.6
    check(f"{n} shape", abs(m.mean() - vm.mean()) <= 0.10 and iou >= need,
          f"cov {m.mean():.3f} vanilla {vm.mean():.3f} iou {iou:.2f}")
    if (a[..., 3] == 0).any():
        # bled pixels copy their nearest opaque neighbour, so none should be near black
        # unless the sprite itself is
        dark = (a[..., :3][a[..., 3] == 0].sum(1) < 30).mean()
        dark_ok = (a[..., :3][a[..., 3] > 0].sum(1) < 30).mean() + 0.05
        check(f"{n} no black bleed", dark <= dark_ok, f"{dark:.3f} of transparent px near black")
a = rgba(f"{PACK}/vine.png")[..., :3]
check("vine neutral", int(a.max(2).astype(int).__sub__(a.min(2)).max()) <= 3)
for n in sorted(MS.WRAP_Y):
    a = rgba(f"{PACK}/{n}.png")[..., 3] > 127
    edge = (a[0] == a[-1]).mean()
    check(f"{n} joins vertically", edge >= 0.85, f"{edge:.2f}")
a = rgba(f"{PACK}/vine.png")[..., 3] > 127
check("vine joins horizontally", (a[:, 0] == a[:, -1]).mean() >= 0.85)
for n in ("cave_vines_lit", "cave_vines_plant_lit"):
    a = rgba(f"{PACK}/{n}.png").astype(int)
    b = ((a[..., 3] > 127) & (a[..., 0] > 200) & (a[..., 0] > 1.4 * a[..., 1])).sum()
    check(f"{n} has berries", b > 300, f"{b} px")

# 6. scope
base = dict(reversed(l.split()) for l in open(os.path.join(HERE, "review/baseline.md5")))
changed = {n[:-4] for n, m in base.items() if hashlib.md5(open(f"{PACK}/{n}", "rb").read()).hexdigest() != m}
extra = changed - set(FIRE) - set(VINE)
check("no other texture changed", not extra, f"{len(changed)} changed; unexpected {sorted(extra)[:8]}")

# 7. review
txt = open(os.path.join(HERE, "review/REVIEW.md")).read()
rows = [l for l in txt.splitlines() if l.startswith("| ") and not l.startswith("| recipe") and not l.startswith("|--")]
recipes = {(gen_all.lookup(n[:-4]) or (0, 0, ""))[2] for n in os.listdir(PACK) if n.endswith(".png")} - {""}
missing = [r for r in recipes if not any(l.startswith(f"| {r} |") for l in rows)]
check("review covers every recipe", not missing, f"{len(recipes)} recipes; missing {missing}")
check("tinted list present", os.path.getsize(os.path.join(HERE, "review/tinted.txt")) > 0)

print("FAILED" if fails else "ALL PASS", fails)
sys.exit(1 if fails else 0)
