"""
gen_op_1211.py -- the One Piece style pack for Minecraft 1.21 and 1.21.1 (resource format 34).

The main pack (gen_op.py) targets 26.4, whose texture names and sizes moved a long way since 1.21.1:
about 1,100 of its files have no place in 1.21.1, and 1.21.1 wants about 190 textures the 26.4 pack
never made (cow/cow, chicken, armorstand/wood, the old banner and sign names...). This builds a second
pack from the 1.21.1 jar's own texture list, reusing 26.4 output wherever it is safe:

  same     the 1.21.1 vanilla file is byte-identical to 26.4's, so the 26.4 pack's file is too
  drawn    a hand or family texture (blocks, items, HUD icons) whose 1.21.1 vanilla size matches;
           drawn art does not depend on vanilla pixels, so it carries over unchanged
  filter   everything else goes through op_filter from the 1.21.1 art, so layouts that changed
           (mob skins, gui sheets, the ghast and magma cube) match what 1.21.1 maps onto them

The sky is the one rename that needs drawing: 1.21.1 reads environment/sun.png and one
moon_phases.png atlas (4 x 2 phases) instead of environment/celestial/. The 26.4 sun is copied and
the eight hand-drawn moons are tiled into the atlas in the game's phase order. The reindeer cow and
Chopper chicken are re-laid for 1.21.1's single cow and chicken (see MOBS). Last, every texture is
toned down (SATURATION, VALUE), so this pack is calmer than the 26.4 one.

  python3 gen_op.py         # first: the 26.4 pack this one reuses
  python3 gen_op_1211.py    # pack_1.21.1/ and OnePiece-Style-Full-128-1.21.1.zip
"""

import io
import json
import multiprocessing
import shutil
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

import gen_op as op

HERE = op.HERE
JAR = Path.home() / "Projects/minecraft-reference/1.21.1/client.jar"
NEW_JAR = op.JAR  # the version pack/ was built from
FORMAT = 34  # 1.21 and 1.21.1
SRC = op.TEX  # the 26.4 pack's textures
PACK = HERE / "pack_1.21.1"
TEX = PACK / "assets/minecraft/textures"
ZIP = HERE / "OnePiece-Style-Full-128-1.21.1.zip"
PREFIX = op.PREFIX
# moon_phases.png, left to right then top to bottom
MOON = ["full_moon", "waning_gibbous", "third_quarter", "waning_crescent",
        "new_moon", "waxing_crescent", "first_quarter", "waxing_gibbous"]
SKY = {"environment/sun", "environment/moon_phases"}
# 1.21.1 has one cow and one chicken. Its ChickenModel is 26.3's AdultChickenModel box for box, so the
# temperate Chopper fits as it is. Its CowModel is 26.3's CowModel without the snout box, on a 64x32
# sheet: the top half of the temperate reindeer, with the snout's front face painted onto the face.
MOBS = {"entity/chicken": "entity/chicken/chicken_temperate", "entity/cow/cow": "entity/cow/cow_temperate"}
# drawn textures that had another name in 1.21.1
RENAMED = {"block/chain": "block/iron_chain", "block/purpur_pillar": "block/purpur_pillar_side",
           "block/quartz_pillar": "block/quartz_pillar_side",
           "entity/guardian": "entity/guardian/guardian", "entity/guardian_elder": "entity/guardian/guardian_elder",
           "entity/dolphin": "entity/dolphin/dolphin"}
# gen_monsters.py's and gen_story.py's mobs whose vanilla sheet has the same size and the same filled pixels in 1.21.1 as in 26.4,
# so the same boxes read the same places. The camel is not here: 1.21.1 paints its saddle and reins into
# camel.png (948 more pixels), which 26.4 moved to a file of their own. 1.21.1's babies use the adult sheets.
SAME_BOXES = {"entity/zombie/zombie", "entity/zombie/husk", "entity/zombie/drowned", "entity/zombie/drowned_outer_layer",
              "entity/zombie_villager/zombie_villager", "entity/illager/evoker", "entity/iron_golem/iron_golem",
              "entity/iron_golem/iron_golem_crackiness_low", "entity/iron_golem/iron_golem_crackiness_medium",
              "entity/iron_golem/iron_golem_crackiness_high",
              "entity/guardian", "entity/guardian_elder",
              # gen_story.py's (tier 4): Laboon, Kaido and his eyes, the golden bell, the three ships with and without chests
              "entity/dolphin", "entity/enderdragon/dragon", "entity/enderdragon/dragon_eyes", "entity/bell/bell_body",
              "entity/boat/oak", "entity/boat/dark_oak", "entity/boat/bamboo",
              "entity/chest_boat/oak", "entity/chest_boat/dark_oak", "entity/chest_boat/bamboo"}
SNOUT = (2, 34, 6, 3)  # the 26.3 snout's north face, in vanilla px
SNOUT_AT = (7, 11)  # where that sits on the head's north face, (6, 6) + snout offset (1, 5)
# the whole pack is toned down from the 26.4 colours: saturation and brightness scaled in HSV.
# Greys stay grey, so tinted textures still tint correctly.
SATURATION = .8
VALUE = .85


def in_scope(rel):
    """gen_op's scope, with 1.21.1's sky files standing in for environment/celestial/."""
    if rel.startswith("environment/"):
        return rel in SKY
    return op.in_scope(rel)


def size_of(z, rel):
    return Image.open(io.BytesIO(z.read(PREFIX + rel + ".png"))).size


def fits(rel, drawn, vanilla):
    """Whether a drawn 26.4 file can stand in for this 1.21.1 texture. Blocks and items must be
    exactly vanilla times the category scale. HUD icons were drawn at 8x, not gui's 4x; the game
    stretches a gui sprite to its slot, so any whole multiple of the vanilla size works."""
    cat = rel.split("/")[0]
    if rel.startswith("entity/villager/") or rel in ("entity/illager/pillager", "entity/illager/vindicator"):  # gen_crew.py's; same boxes in 1.21.1
        return drawn[0] == drawn[1] and vanilla == (64, 64)
    if rel in SAME_BOXES:  # drawn at 8x (Kaido at 4x): any whole multiple of the vanilla sheet, same shape
        return drawn[0] % vanilla[0] == 0 and drawn[0] * vanilla[1] == drawn[1] * vanilla[0]
    if rel.startswith("painting/"):  # gen_paintings.py's, drawn at 8x; the frame stretches any picture of its shape
        return drawn[0] * vanilla[1] == drawn[1] * vanilla[0] and drawn[0] % vanilla[0] == 0
    if rel.startswith(("entity/banner/", "entity/shield/")):  # gen_flags.py's masks, 8x of the same 64 x 64 layout
        return drawn[0] == drawn[1] and vanilla == (64, 64)
    if rel.startswith("entity/decorated_pot/"):  # drawn at 8x; the model stretches any square picture over a side
        return drawn[0] == drawn[1] and vanilla[0] == vanilla[1]
    if cat in ("block", "item"):
        return drawn == tuple(op.SCALE[cat] * v for v in vanilla)
    if rel.startswith("gui/sprites/hud/"):
        k = drawn[0] // vanilla[0]
        return k >= 1 and drawn == (k * vanilla[0], k * vanilla[1])
    return False


def plan(z, new):
    """`rel` -> same | drawn | filter | sky, for every in-scope 1.21.1 texture."""
    routes = json.loads(op.ROUTES.read_text())
    have = set(new.namelist())
    out = {}
    for rel in op.targets(z) + sorted(SKY):
        if not in_scope(rel):
            continue
        cat = rel.split("/")[0]
        name = RENAMED.get(rel, rel)
        src = SRC / f"{name}.png"
        if rel in SKY:
            out[rel] = "sky"
        elif rel in MOBS:
            out[rel] = "mob"
        elif not src.exists():
            out[rel] = "filter"
        elif PREFIX + name + ".png" in have and z.read(PREFIX + rel + ".png") == new.read(PREFIX + name + ".png"):
            out[rel] = "same"
        elif routes.get(name) in ("hand", "family") and fits(rel, Image.open(src).size, size_of(z, rel)):
            out[rel] = "drawn"
        else:
            out[rel] = "filter"
    return out


def sky():
    """sun.png from the 26.4 pack; moon_phases.png tiled from the eight hand-drawn moons."""
    shutil.copyfile(SRC / "environment/celestial/sun.png", TEX / "environment/sun.png")
    moons = [Image.open(op.HAND_MOBS / f"environment/celestial/moon/{m}.png").convert("RGBA") for m in MOON]
    c = moons[0].width
    atlas = Image.new("RGBA", (4 * c, 2 * c))
    for i, m in enumerate(moons):
        atlas.paste(m, ((i % 4) * c, (i // 4) * c))
    atlas.save(TEX / "environment/moon_phases.png")


def mobs():
    """The reindeer cow and Chopper chicken, laid out for the 1.21.1 models (see MOBS)."""
    for rel, src in MOBS.items():
        im = Image.open(op.HAND_MOBS / f"{src}.png").convert("RGBA")
        k = im.width // 64
        out = im.crop((0, 0, 64 * k, 32 * k))
        if rel == "entity/cow/cow":
            u, v, w, h = SNOUT
            out.paste(im.crop((u * k, v * k, (u + w) * k, (v + h) * k)), (SNOUT_AT[0] * k, SNOUT_AT[1] * k))
        out.save(TEX / f"{rel}.png")


def tone_down(path):
    """Scale saturation and brightness in place, leaving alpha alone."""
    im = Image.open(path).convert("RGBA")
    hsv = np.array(im.convert("RGB").convert("HSV"), np.float32)
    hsv[..., 1] *= SATURATION
    hsv[..., 2] *= VALUE
    out = Image.fromarray(hsv.round().astype(np.uint8), "HSV").convert("RGB").convert("RGBA")
    out.putalpha(im.getchannel("A"))
    out.save(path)
    return path


_z = None


def _child():
    global _z
    _z = zipfile.ZipFile(JAR)


def _filter_one(rel):
    """op.render() through the filter route only: a 26.4 hand file at this path does not fit here."""
    route_of = op.route_of
    op.route_of = lambda r: "filter"
    try:
        op.render(_z, rel).save(TEX / f"{rel}.png")
    finally:
        op.route_of = route_of
    return rel


def main():
    t0 = time.time()
    if not (SRC / "block/oak_planks.png").exists():
        sys.exit("pack/ is empty: run gen_op.py first")
    op.TEX = TEX  # write_meta() writes next to the textures
    if PACK.exists():
        shutil.rmtree(PACK)
    with zipfile.ZipFile(JAR) as z, zipfile.ZipFile(NEW_JAR) as new:
        routes = plan(z, new)
        for rel in routes:
            (TEX / rel.rsplit("/", 1)[0]).mkdir(parents=True, exist_ok=True)
        for rel, r in routes.items():
            if r in ("same", "drawn"):
                shutil.copyfile(SRC / f"{RENAMED.get(rel, rel)}.png", TEX / f"{rel}.png")
        sky()
        mobs()
        todo = [rel for rel, r in routes.items() if r == "filter"]
        with multiprocessing.Pool(op.pool_jobs(op.JOBS), initializer=_child) as pool:
            for _ in pool.imap_unordered(_filter_one, todo, chunksize=8):
                pass
        jar_names = set(z.namelist())
        for rel in routes:
            if PREFIX + rel + ".png.mcmeta" in jar_names or (op.HAND_MOBS / f"{rel}.png.mcmeta").exists():
                op.write_meta(z, rel)

    shutil.copytree(SRC / "colormap", TEX / "colormap")
    # words, and gen_treasure.py's extra texture and model; before the toning, so that texture is toned like the rest
    op.copy_words(HERE / "hand_text" / "1.21.1", PACK / "assets/minecraft")
    with multiprocessing.Pool(op.pool_jobs(op.JOBS)) as pool:
        for _ in pool.imap_unordered(tone_down, sorted(TEX.rglob("*.png")), chunksize=16):
            pass
    (PACK / "pack.mcmeta").write_text(json.dumps({
        "pack": {"description": "One Piece style blocks and more (unofficial) - 1.21.1",
                 "pack_format": FORMAT}}, indent=2) + "\n")
    shutil.copyfile(TEX / "block/oak_planks.png", PACK / "pack.png")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(PACK.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(PACK))
    by = Counter((rel.split("/")[0], r) for rel, r in routes.items())
    cats = sorted({c for c, _ in by})
    print(", ".join(f"{c} " + "/".join(f"{by[c, r]} {r}" for r in ("same", "drawn", "filter", "sky", "mob") if by[c, r])
                    for c in cats))
    print(f"{len(routes)} textures in {time.time() - t0:.1f}s -> {ZIP.name}")


if __name__ == "__main__":
    main()
