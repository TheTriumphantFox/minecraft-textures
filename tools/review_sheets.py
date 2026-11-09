#!/usr/bin/env python3
"""review_sheets.py -- side-by-side vanilla/pack sheets for eyeball review.

    python3 tools/review_sheets.py                  # every recipe, review/<recipe>_NN.png
    python3 tools/review_sheets.py fire_vines       # the repaired set, one sheet
    python3 tools/review_sheets.py --cell 128 rock

Each pair is vanilla's top frame on the left and the pack's on the right, on a
mid-grey background, with the name under the pair and the pack sprite repeated
at 64 px and 16 px so it can be judged at game distance. At most 40 pairs per
sheet. Animated strips contribute the frames named in --frames (0, 5, 10).
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK = os.path.join(ROOT, "pack", "assets", "minecraft", "textures", "block")
VANILLA = os.path.expanduser("~/Projects/minecraft-reference/26.3/block")
OUTDIR = os.path.join(ROOT, "review")

FIRE = ["fire_0", "fire_1", "soul_fire_0", "soul_fire_1",
        "campfire_fire", "soul_campfire_fire"]
VINES = ["big_dripleaf_side", "big_dripleaf_stem", "big_dripleaf_tip", "big_dripleaf_top",
         "cave_vines", "cave_vines_lit", "cave_vines_plant", "cave_vines_plant_lit",
         "hanging_roots", "pale_hanging_moss", "pale_hanging_moss_tip",
         "pale_moss_carpet_side_small", "pale_moss_carpet_side_tall", "small_dripleaf_side",
         "small_dripleaf_stem_bottom", "small_dripleaf_stem_top", "small_dripleaf_top",
         "twisting_vines", "twisting_vines_plant", "vine", "weeping_vines",
         "weeping_vines_plant"]
GROUPS = {"fire_vines": FIRE + VINES, "fire": FIRE, "vines": VINES}
GREY = (128, 128, 128)


def _font():
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, 12)
    return ImageFont.load_default()


def frame(path, k=0):
    """Frame k of a texture file (frame 0 for a square sprite)."""
    if not os.path.isfile(path):
        return None
    im = Image.open(path).convert("RGBA")
    w = im.size[0]
    if im.size[1] > w:
        k = min(k, im.size[1] // w - 1)
        im = im.crop((0, k * w, w, (k + 1) * w))
    return im


def block(name, cell, frames, font):
    """One review block: vanilla|pack at `cell`, then pack at 64 and 16 px."""
    v, p = frame(os.path.join(VANILLA, name + ".png"), frames[0]), \
        frame(os.path.join(BLOCK, name + ".png"), frames[0])
    if p is None:
        return None
    n = max(len(frames), 1)
    two = n > 1
    W = ((2 * n + 2) if not two else (n + 1)) * cell + 4 * n
    H = cell + (cell if two else 0) + 64 + 16 + 22
    img = Image.new("RGBA", (W, H), GREY)
    d = ImageDraw.Draw(img)
    for row, src in ((0, os.path.join(VANILLA, name + ".png")), (1, os.path.join(BLOCK, name + ".png"))):
        x = row * (cell + 4) if not two else 0      # single frame: vanilla left, pack right
        for k in frames:
            im = frame(src, k)
            if im is not None:
                r = im.resize((cell, cell), Image.BILINEAR)
                img.paste(r, (x, row * (cell + 2) if two else 0), r)
            x += cell + 2
            if not two:
                x += 2
    y = cell + (cell + 2 if two else 0) + 4
    x = 0
    for px in (64, 16):
        r = p.resize((px, px), Image.BILINEAR)
        img.paste(r, (x, y), r)
        d.text((x + px + 3, y + 20), f"{px}px", fill=(20, 20, 20), font=font)
        x += px + 40
    d.text((0, y + 82), name + ("  (top row vanilla, bottom pack)" if two else ""),
           fill=(10, 10, 10), font=font)
    return img


def sheet(pairs, out, cell=96, cols=4, per_sheet=40, font=None):
    font = font or _font()
    blocks, idx = [], 0
    for name, frames in pairs:
        b = block(name, cell, frames, font)
        if b is None:
            continue
        blocks.append(b)
    wrote = []
    for s in range(0, len(blocks), per_sheet):
        chunk = blocks[s:s + per_sheet]
        rows = (len(chunk) + cols - 1) // cols
        W = max(b.width for b in chunk) * cols + 8 * (cols + 1)
        H = max(b.height for b in chunk) * rows + 8 * (rows + 1)
        img = Image.new("RGB", (W, H), (40, 40, 44))
        for i, b in enumerate(chunk):
            img.paste(b, (8 + (i % cols) * (b.width + 8), 8 + (i // cols) * (b.height + 8)))
        img.save(out if len(blocks) <= per_sheet else
                 out[:-4] + "_%02d.png" % (s // per_sheet + 1))
        wrote.append(out if len(blocks) <= per_sheet else out[:-4] + "_%02d.png" % (s // per_sheet + 1))
    return wrote, len(blocks)


def recipes():
    sys.path.insert(0, ROOT)
    import gen_all
    names = [l.strip() for l in open(os.path.join(ROOT, "vanilla_block_assets.txt")) if l.strip()]
    out = {}
    for n in names:
        hit = gen_all.lookup(n)
        if hit:
            out.setdefault(hit[2], []).append(n)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--cell", type=int, default=96)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--frames", default="0,5,10")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    os.makedirs(OUTDIR, exist_ok=True)
    fr = [int(x) for x in a.frames.split(",")]
    if a.names and all(n in GROUPS for n in a.names):
        names = [n for g in a.names for n in GROUPS[g]]
        pairs = [(n, fr if n in FIRE else [0]) for n in names]
        out = a.out or os.path.join(OUTDIR, "fire_vines.png")
        wrote, n = sheet(pairs, out, a.cell, cols=2 if a.names == ["fire_vines"] else a.cols)
        print(f"wrote {wrote} ({n} pairs)")
        return 0
    rec = recipes()
    for r, names in sorted(rec.items()):
        pairs = [(n, [0]) for n in sorted(names)]
        out = os.path.join(OUTDIR, f"{r}.png")
        wrote, n = sheet(pairs, out, a.cell, a.cols)
        print(f"{r}: {n} pairs -> {wrote}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
