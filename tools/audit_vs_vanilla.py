#!/usr/bin/env python3
"""audit_vs_vanilla.py -- compare the pack against vanilla and write review/audit.json.

    python3 tools/audit_vs_vanilla.py            # uses the default paths
    python3 tools/audit_vs_vanilla.py VANILLA PACK OUT

For every name in vanilla's block texture dir it records the recipe gen_all
would use, both 16x16 coverages, the alpha IoU, the mean colour distance and a
set of flags. It also splits vanilla's 105 .png.mcmeta files into the ones that
declare an animation (54) and the ones that only carry `texture` metadata such
as mipmap_strategy or alpha_cutoff_bias (51) -- the first need a .mcmeta in the
pack, the second do not but are still reported as lost metadata.

Finally it walks the vanilla block models, follows `parent`, and collects every
texture reached through a face with `tintindex` into review/model_tintindex.txt: those
are the textures the game recolours, so a saturated pack version is wrong.
"""

import glob
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_VAN = os.path.expanduser("~/Projects/minecraft-reference/26.3/block")
DEF_MODELS = os.path.expanduser("~/Projects/minecraft-reference/26.3/models")
DEF_PACK = os.path.join(ROOT, "pack", "assets", "minecraft", "textures", "block")
DEF_OUT = os.path.join(ROOT, "review", "audit.json")


def load_recipes():
    sys.path.insert(0, ROOT)
    import gen_all
    return gen_all


def top_frame(path):
    im = Image.open(path).convert("RGBA")
    w = im.size[0]
    if im.size[1] > w:
        im = im.crop((0, 0, w, w))
    return im


def small16(im):
    return np.asarray(im.resize((16, 16), Image.BOX))


def mcmeta_split(van):
    anim, tex = [], []
    for f in sorted(glob.glob(os.path.join(van, "*.png.mcmeta"))):
        n = os.path.basename(f)[: -len(".png.mcmeta")]
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if "animation" in d:
            anim.append(n)
        if "texture" in d:
            tex.append(n)
    return anim, tex


def tinted(models_dir):
    """Texture names reached by a face with tintindex, following `parent`."""
    files = {}
    for f in glob.glob(os.path.join(models_dir, "**", "*.json"), recursive=True):
        rel = os.path.relpath(f, models_dir)[:-5].replace(os.sep, "/")
        try:
            files[rel] = json.load(open(f))
        except Exception:
            continue

    def resolve(ref):
        """Model names may be 'block/x', 'minecraft:block/x' or a bare 'x'."""
        if not ref:
            return None
        last = ref.split("/")[-1]
        for cand in (ref, ref.replace("minecraft:", ""), "block/" + last, last):
            if cand in files:
                return cand
        return None

    def merged(name, seen=()):
        d = files.get(name)
        if d is None or name in seen:
            return {}
        p = resolve(d.get("parent", ""))
        tex = merged(p, seen + (name,)) if p else {}
        for k, v in (d.get("textures") or {}).items():
            if isinstance(v, str):
                tex[k] = v.replace("minecraft:", "")
            elif isinstance(v, dict) and isinstance(v.get("sprite"), str):
                # 26.3 may write a texture slot as an object with `sprite`
                # (redstone_dust, and anything else that sets
                # force_translucent); a scan that only reads strings loses it
                tex[k] = v["sprite"].replace("minecraft:", "")
        return tex

    def elements(name, seen=()):
        """A model with no `elements` of its own inherits its parent's."""
        d = files.get(name)
        if d is None or name in seen:
            return []
        el = d.get("elements")
        if el:
            return el
        p = resolve(d.get("parent", ""))
        return elements(p, seen + (name,)) if p else []

    out = set()
    for name, d in files.items():
        tex = merged(name)
        for el in elements(name):
            for face in (el.get("faces") or {}).values():
                if "tintindex" not in face:
                    continue
                ref = face.get("texture", "")
                if ref.startswith("#"):
                    ref = tex.get(ref[1:], "")
                if isinstance(ref, str) and ref and not ref.startswith("#"):
                    out.add(ref.replace("minecraft:", "").split("/")[-1])
    return out


def main():
    van = sys.argv[1] if len(sys.argv) > 1 else DEF_VAN
    pack = sys.argv[2] if len(sys.argv) > 2 else DEF_PACK
    out = sys.argv[3] if len(sys.argv) > 3 else DEF_OUT
    G = load_recipes()

    vn = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(van, "*.png"))}
    pn = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(pack, "*.png"))}
    anim, texmeta = mcmeta_split(van)
    pack_mcmeta = {os.path.basename(f)[: -len(".png.mcmeta")]
                   for f in glob.glob(os.path.join(pack, "*.png.mcmeta"))}
    tint = tinted(DEF_MODELS)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(os.path.join(ROOT, "review", "model_tintindex.txt"), "w") as f:
        f.write("\n".join(sorted(tint)) + "\n")

    rows = []
    for n in sorted(vn & pn):
        hit = G.lookup(n)
        a, b = top_frame(os.path.join(van, n + ".png")), top_frame(os.path.join(pack, n + ".png"))
        A, B = small16(a), small16(b)
        am, bm = A[..., 3] > 127, B[..., 3] > 127
        u = (am | bm).sum()
        iou = float((am & bm).sum()) / u if u else 1.0
        ca = A[..., :3][am].mean(0) if am.any() else np.zeros(3)
        cb = B[..., :3][bm].mean(0) if bm.any() else np.zeros(3)
        sat = lambda c: float(max(c) - min(c))
        flags = []
        if iou < 0.35:
            flags.append("shape")
        if abs(float(am.mean()) - float(bm.mean())) > 0.25:
            flags.append("coverage")
        if float(np.abs(ca - cb).mean()) > 40:
            flags.append("colour")
        if sat(ca) < 14 and sat(cb) > 35:
            flags.append("grey_vanilla_coloured_pack")
        if n in tint and sat(cb) > 35:
            flags.append("tinted_but_coloured")
        if float(am.mean()) < 0.8 and float(bm.mean()) > 0.97:
            flags.append("solid_where_cutout")
        if float(am.mean()) > 0.97 and float(bm.mean()) < 0.8:
            flags.append("cutout_where_solid")
        if n in anim and n not in pack_mcmeta:
            flags.append("animation_lost")
        if n in anim and n in pack_mcmeta:
            flags.append("animation_kept")
        if n in texmeta:
            flags.append("texture_mcmeta_lost")
        if float(bm.mean()) < 0.02 and float(am.mean()) > 0.05:
            flags.append("nearly_invisible")
        rows.append(dict(n=n, recipe=(hit[2] if hit else None),
                         vcov=round(float(am.mean()), 3), pcov=round(float(bm.mean()), 3),
                         iou=round(iou, 3), dcol=round(float(np.abs(ca - cb).mean()), 1),
                         vsat=round(sat(ca), 1), psat=round(sat(cb), 1), flags=flags))

    json.dump(rows, open(out, "w"), indent=1)

    def cnt(flag):
        return sum(1 for r in rows if flag in r["flags"])

    print(f"vanilla {len(vn)}  pack {len(pn)}  missing {sorted(vn - pn)}  extra {sorted(pn - vn)}")
    print(f"vanilla animated {len(anim)} (pack mcmeta {len(pack_mcmeta)}, "
          f"animation_lost {cnt('animation_lost')}, animation_kept {cnt('animation_kept')})")
    print(f"texture-only mcmeta {len(texmeta)} (all lost: {cnt('texture_mcmeta_lost')})")
    print(f"tinted textures {len(tint)}, coloured in pack {cnt('tinted_but_coloured')}")
    for flag in ("shape", "coverage", "colour", "grey_vanilla_coloured_pack",
                 "solid_where_cutout", "cutout_where_solid", "nearly_invisible"):
        ex = [r["n"] for r in rows if flag in r["flags"]][:8]
        print(f"{flag:26s} {cnt(flag):4d}  {ex}")
    byrec = {}
    for r in rows:
        byrec.setdefault(r["recipe"], []).append(r)
    print(f"recipes {len(byrec)}")
    for rec, rs in sorted(byrec.items(), key=lambda kv: -len(kv[1])):
        bad = [r for r in rs if r["flags"]]
        print(f"  {rec:22s} {len(rs):4d}  flagged {len(bad):4d}  "
              f"mean iou {np.mean([r['iou'] for r in rs]):.2f} mean dcol {np.mean([r['dcol'] for r in rs]):5.1f}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
