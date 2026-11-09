"""Bake biome tints into preview copies of both texture sets and write the page."""
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = Path("/home/hm/Projects/minecraft-textures")
PACK = ROOT / "one_piece_sample/pack/assets/minecraft/textures"
FIRST = ROOT / "anime_sample/pack/assets/minecraft/textures"
JAR = Path.home() / ".minecraft/versions/26.3/26.3.jar"
WATER = (0x3F, 0x76, 0xE4)  # plains water tint
SCENE = ["dirt", "sand", "stone", "diamond_ore", "cobblestone", "bricks", "oak_planks", "oak_log", "oak_log_top",
         "cherry_log", "cherry_log_top", "cherry_leaves", "oak_leaves", "poppy", "dandelion", "short_grass", "glass",
         "water_still"]


def uri(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def tint(im, col):
    a = np.asarray(im.convert("RGBA"), dtype=np.float32).copy()
    a[..., :3] *= np.array(col, dtype=np.float32) / 255
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def plains(cm):
    return cm.convert("RGB").getpixel((51, 173))  # temperature 0.8, downfall 0.4


def bake(read):
    grass = plains(read("colormap/grass"))
    foliage = plains(read("colormap/foliage"))
    block = lambda n: read(f"block/{n}").convert("RGBA")
    out = {n: block(n) for n in SCENE}
    out["grass_top"] = tint(block("grass_block_top"), grass)
    side = block("grass_block_side")
    side.alpha_composite(tint(block("grass_block_side_overlay"), grass))
    out["grass_side"] = side
    out["oak_leaves"] = tint(out["oak_leaves"], foliage)
    out["short_grass"] = tint(out["short_grass"], grass)
    out["water_still"] = tint(out["water_still"], WATER)
    return out, grass, foliage


jar = zipfile.ZipFile(JAR)
vanilla, vg, vf = bake(lambda n: Image.open(jar.open(f"assets/minecraft/textures/{n}.png")))
onepiece, ag, af = bake(lambda n: Image.open(PACK / f"{n}.png"))
anime, _, _ = bake(lambda n: Image.open(FIRST / f"{n}.png"))
print("plains grass vanilla", vg, "anime", ag, "| foliage vanilla", vf, "anime", af)

GALLERY = [("Grass block side", "grass_side", "grass_block_side"), ("Cherry leaves", "cherry_leaves", "cherry_leaves"),
           ("Diamond ore", "diamond_ore", "diamond_ore"), ("Cobblestone", "cobblestone", "cobblestone"),
           ("Bricks", "bricks", "bricks"), ("Oak planks", "oak_planks", "oak_planks"),
           ("Glass", "glass", "glass"), ("Water, one frame", "water_still", "water_still")]


def tile(im):
    return im.crop((0, 0, im.width, im.width))


for name, baked in (("onepiece", onepiece), ("anime", anime), ("vanilla", vanilla)):
    (HERE / "baked" / name).mkdir(parents=True, exist_ok=True)
    for k, v in baked.items():
        v.save(HERE / "baked" / name / f"{k}.png")

gallery = [{"label": label, "file": f"{f}.png", "vanilla": uri(tile(vanilla[k])), "anime": uri(tile(onepiece[k]))}
           for label, k, f in GALLERY]
tex = {n: {k: uri(v) for k, v in s.items()} for n, s in (("onepiece", onepiece), ("anime", anime), ("vanilla", vanilla))}

html = (HERE / "template_op.html").read_text()
html = html.replace("__TEX__", json.dumps(tex)).replace("__GALLERY__", json.dumps(gallery))
def poster(name):
    p = HERE / f"r-{name}-full.png"
    if not p.exists():
        return ""
    b = io.BytesIO()
    Image.open(p).convert("RGB").save(b, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


html = html.replace("__POSTERS__", json.dumps({n: poster(n) for n in ("onepiece", "anime", "vanilla")}))
for mark, key in (("__R_PLANKS__", "oak_planks"), ("__R_COBBLE__", "cobblestone"), ("__R_LEAVES__", "cherry_leaves"), ("__R_GLASS__", "glass")):
    html = html.replace(mark, uri(onepiece[key]))
out = Path(sys.argv[1])
out.write_text(html)
print(f"page {out.stat().st_size / 1e6:.2f} MB")
