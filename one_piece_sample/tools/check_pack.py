#!/usr/bin/env python3
"""Acceptance for the full One Piece style pack. Supervisor-owned: the worker must not edit it.

  python3 tools/check_pack.py --cats block
  python3 tools/check_pack.py --cats all
  python3 tools/check_pack.py --cats block --names dirt,stone     (a subset, skips whole-set checks)

Exit 0 only if every check passes. Numeric checks catch damage to the format and plain failures of
style. They do not judge whether the art is good; that is reviewed by eye from the contact sheets.
"""
import argparse
import colorsys
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
TEX = HERE / "pack/assets/minecraft/textures"
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
PREFIX = "assets/minecraft/textures/"
SCALE = {"block": 8, "item": 8, "entity": 4, "particle": 4, "painting": 4, "mob_effect": 4, "gui": 4, "environment": 4}
# drawn scale: these keep vanilla's file, because the game reads their pixels as data or layout
LEFT_VANILLA_NOTE = "font, map, palettes, trims, effect, misc, colormap (colormap has its own two files), environment except celestial, the title panorama"
TINTED = set((HERE / "tools/tinted_blocks.txt").read_text().split())
HAND = {l.split()[1][:-4]: l.split()[0] for l in (HERE / "tools/hand.md5").read_text().splitlines()}
ZIP = HERE / "OnePiece-Style-Full-128.zip"

fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail else ""))


def in_scope(rel):
    cat = rel.split("/")[0]
    if rel.startswith("environment/"):
        return rel.startswith("environment/celestial/")  # clouds is a shape map; rain and snow stay soft
    return cat in SCALE and not rel.startswith("gui/title/background/")  # the title panorama is a photo-like 6-sided scene


def opaque_strip(im):
    return im.getchannel("A").getextrema()[0] == 255


def rgb_sat_hue(rgb):
    h, s, _ = colorsys.rgb_to_hsv(*(rgb / 255))
    return s, h * 360


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cats", default="block")
    ap.add_argument("--names", default="")
    a = ap.parse_args()
    cats = list(SCALE) if a.cats == "all" else a.cats.split(",")
    only = set(a.names.split(",")) if a.names else None
    z = zipfile.ZipFile(JAR)
    names = set(z.namelist())
    want = {}
    for n in names:
        if n.startswith(PREFIX) and n.endswith(".png"):
            rel = n[len(PREFIX):-4]
            if in_scope(rel) and rel.split("/")[0] in cats and (only is None or rel.split("/")[-1] in only):
                want[rel] = n
    routes_path = HERE / "op_routes.json"
    routes = json.loads(routes_path.read_text()) if routes_path.exists() else {}
    check("op_routes.json present", bool(routes))

    missing, bad_size, bad_meta, not_opaque, not_binary, bad_cover, bad_semi, not_grey = [], [], [], [], [], [], [], []
    hue_off, seam, hand_bad, flicker = [], [], [], []
    anim_seen = 0
    stats = {c: {"n": 0, "ink": 0, "flat": 0, "seen_i": 0, "seen_f": 0, "hue": 0} for c in cats}
    for rel, jar_name in sorted(want.items()):
        cat = rel.split("/")[0]
        short = rel.split("/")[-1]
        p = TEX / f"{rel}.png"
        if not p.exists():
            missing.append(rel)
            continue
        stats[cat]["n"] += 1
        if cat != "block" and routes.get(rel) == "hand":  # hand-drawn mobs: free size, must match their source
            src = HERE / "hand_mobs" / f"{rel}.png"
            if not src.exists() or src.read_bytes() != p.read_bytes():
                hand_bad.append(rel)
            hm = Path(f"{src}.mcmeta")  # its own metadata if it has any, or else vanilla's
            want_meta = hm.read_bytes() if hm.exists() else z.read(jar_name + ".mcmeta") if jar_name + ".mcmeta" in names else None
            got = Path(f"{p}.mcmeta")
            if (got.read_bytes() if got.exists() else None) != want_meta:
                bad_meta.append(rel + " hand")
            continue
        van_im = Image.open(io.BytesIO(z.read(jar_name))).convert("RGBA")
        out_im = Image.open(p).convert("RGBA")
        s = SCALE[cat]
        if out_im.size != (van_im.width * s, van_im.height * s):
            bad_size.append(f"{rel} {van_im.size}->{out_im.size}")
            continue
        # metadata: verbatim, except an explicit animation frame size, which scales with the art
        van_meta = jar_name + ".mcmeta"
        meta = Path(f"{p}.mcmeta")
        if van_meta in names:
            if not meta.exists():
                bad_meta.append(rel + " missing")
            else:
                vd, od = json.loads(z.read(van_meta)), json.loads(meta.read_text())
                an = vd.get("animation")
                if an:
                    for k in ("width", "height"):
                        if k in an:
                            an[k] *= s
                if vd != od:
                    bad_meta.append(rel + " differs")
        elif meta.exists():
            bad_meta.append(rel + " extra")
        route = routes.get(rel, "")
        an = json.loads(z.read(van_meta)).get("animation") if van_meta in names else None
        if an and cat == "block" and route == "filter" and "width" not in an and "height" not in an and out_im.height > out_im.width:
            # each frame of a strip must be filtered alone and tile on its own: its last row has to wrap to its
            # first. A strip filtered as one tall image has no reason to, because its neighbours are other frames.
            st_o = np.asarray(out_im.convert("RGB"), dtype=np.float32)
            fs, nf = out_im.width, out_im.height // out_im.width
            frames_o = [st_o[i * fs:(i + 1) * fs] for i in range(nf)]
            if opaque_strip(van_im):
                anim_seen += 1
                wrap = np.mean([np.abs(f[0] - f[-1]).mean() for f in frames_o])
                inner = np.mean([np.abs(f[1:] - f[:-1]).mean() for f in frames_o])
                # a seam no stronger than vanilla's own is not ours: flat art has little inner detail, so the ratio alone over-reports
                st_v = np.asarray(van_im.convert("RGB"), dtype=np.float32)
                fv = van_im.width
                wrap_v = np.mean([np.abs(st_v[i * fv] - st_v[(i + 1) * fv - 1]).mean() for i in range(nf)])
                if wrap > 2.5 * inner + 4 and wrap > 1.1 * wrap_v:
                    flicker.append(f"{rel} {wrap:.1f}/{inner:.1f}, vanilla {wrap_v:.1f}")
        drawn = route in ("hand", "family")
        van, out = np.asarray(van_im, dtype=np.float32), np.asarray(out_im, dtype=np.float32)
        va, oa = van[..., 3], out[..., 3]
        if short in HAND and cat == "block":
            continue  # hand textures are pinned by checksum below
        if va.min() == 255:
            if oa.min() != 255:
                not_opaque.append(rel)
        elif set(np.unique(va)) <= {0, 255}:
            if not set(np.unique(oa)) <= {0, 255}:
                not_binary.append(rel)
            elif not drawn:
                cov = np.asarray(out_im.getchannel("A").resize(van_im.size, Image.BOX), dtype=np.float32)
                if np.abs(cov - va).mean() / 255 > .12:
                    bad_cover.append(rel)
        elif not drawn and abs(oa.mean() - va.mean()) > 20:
            bad_semi.append(rel)
        vis_v, vis_o = va > 0, oa > 0
        if not vis_v.any() or not vis_o.any():
            continue
        vr, orgb = van[..., :3][vis_v], out[..., :3][vis_o]
        van_grey = (vr.max(1) - vr.min(1)).max() <= 3
        # A hand-drawn block outside TINTED is never tinted by the game, so it may use colour on a grey vanilla face.
        grey_rule = van_grey and not (cat == "block" and route == "hand" and short not in TINTED)
        if grey_rule or (cat == "block" and short in TINTED and (vr.max(1) - vr.min(1)).max() <= 8):
            if (orgb.max(1) - orgb.min(1)).max() > 3:
                not_grey.append(rel)
        vm = vr.mean(0)
        sv, hv = rgb_sat_hue(vm)
        if sv > .25 and not van_grey:
            light = orgb[orgb.sum(1) > 150]  # ink would drag the hue around
            if len(light):
                so, ho = rgb_sat_hue(light.mean(0))
                d = abs(ho - hv) % 360
                if min(d, 360 - d) > 30:
                    hue_off.append(rel)
                    stats[cat]["hue"] += 1
        uniq = len(np.unique(vr, axis=0))
        if vr.mean() > 70 and uniq >= 4:
            stats[cat]["seen_i"] += 1
            luma = orgb @ np.array([.299, .587, .114])
            if (luma < 50).mean() >= .003:
                stats[cat]["ink"] += 1
        if uniq >= 4:
            stats[cat]["seen_f"] += 1
            _, c = np.unique(orgb.astype(np.uint8), axis=0, return_counts=True)
            if np.sort(c)[-16:].sum() / c.sum() >= .55:
                stats[cat]["flat"] += 1
        if route == "family" and out_im.width == out_im.height and va.min() == 255:
            o3 = out[..., :3]
            inner = np.abs(o3[:, 1:] - o3[:, :-1]).mean() + np.abs(o3[1:] - o3[:-1]).mean()
            edge = np.abs(o3[:, 0] - o3[:, -1]).mean() + np.abs(o3[0] - o3[-1]).mean()
            if edge > 2.5 * inner + 4:
                seam.append(rel)

    check("every in-scope texture exists", not missing, f"{len(missing)} missing, first {missing[:6]}")
    check("hand-drawn mobs match hand_mobs/", not hand_bad, f"{hand_bad[:6]}")
    check("sizes are vanilla times the scale", not bad_size, f"{bad_size[:6]}")
    check("metadata rule holds", not bad_meta, f"{len(bad_meta)} {bad_meta[:6]}")
    check("opaque stays fully opaque", not not_opaque, f"{len(not_opaque)} {not_opaque[:6]}")
    check("cutouts stay binary", not not_binary, f"{len(not_binary)} {not_binary[:6]}")
    check("cutout coverage within 12%", not bad_cover, f"{len(bad_cover)} {bad_cover[:8]}")
    check("translucent alpha within 20", not bad_semi, f"{len(bad_semi)} {bad_semi[:8]}")
    check("grey stays grey (the game tints these)", not not_grey, f"{len(not_grey)} {not_grey[:8]}")
    check("family textures tile", not seam, f"{len(seam)} {seam[:8]}")
    check(f"animated frames tile on their own ({anim_seen} measured)", not flicker, f"{len(flicker)} {flicker[:8]}")
    for c, st in stats.items():
        if not st["n"]:
            continue
        check(f"{c}: hue kept in 98%", st["hue"] <= .02 * st["n"], f"{st['hue']} off of {st['n']}: {[h for h in hue_off if h.startswith(c)][:8]}")
        if only is None:
            lim = .7 if c == "gui" else .9
            check(f"{c}: ink present in {lim:.0%}", st["ink"] >= lim * st["seen_i"], f"{st['ink']}/{st['seen_i']}")
            check(f"{c}: flat colour in {lim:.0%}", st["flat"] >= lim * st["seen_f"], f"{st['flat']}/{st['seen_f']}")

    changed = [n for n, m in HAND.items() if hashlib.md5((TEX / f"block/{n}.png").read_bytes()).hexdigest() != m]
    check("21 hand-drawn blocks unchanged", not changed, f"{changed}")

    if only is None:
        extra = []
        modelled = set()  # textures the pack's own model files point at (gen_treasure.py's Gomu Gomu no Mi)
        for m in (TEX.parent / "models").rglob("*.json"):
            for t in json.loads(m.read_text()).get("textures", {}).values():
                modelled.add(t.split(":")[-1])
        for p in TEX.rglob("*.png"):
            rel = str(p.relative_to(TEX))[:-4]
            if rel in modelled:
                continue
            if not rel.startswith("colormap/") and (PREFIX + rel + ".png" not in names or not in_scope(rel)):
                extra.append(rel)
        check("no texture outside the scope", not extra, f"{len(extra)} {extra[:6]}")
        samples = {"block": "block/oak_door_top,block/stone_bricks,block/redstone_ore", "item": "item/iron_sword",
                   "entity": "entity/villager/villager", "gui": "gui/sprites/hud/heart/full"}
        pick = ",".join(v for k, v in samples.items() if k in cats)
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, str(HERE / "gen_op.py"), "--only", pick, "--out", tmp], capture_output=True, text=True,
                               env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            same = r.returncode == 0 and all(
                (Path(tmp) / f"{x}.png").read_bytes() == (TEX / f"{x}.png").read_bytes() for x in pick.split(","))
            check("a re-render is byte-identical", same, r.stderr[-300:] if r.returncode else "")
        check("zip exists", ZIP.exists())
        if ZIP.exists():
            zn = set(zipfile.ZipFile(ZIP).namelist())
            on_disk = {str(p.relative_to(HERE / "pack")).replace(os.sep, "/") for p in (HERE / "pack").rglob("*") if p.is_file()}
            check("zip mirrors pack/, pack.mcmeta at root", zn == on_disk and "pack.mcmeta" in zn, f"{len(zn)} vs {len(on_disk)}")
    print("left as vanilla on purpose:", LEFT_VANILLA_NOTE)
    print("RESULT", "OK" if not fails else f"{fails} FAILED")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
