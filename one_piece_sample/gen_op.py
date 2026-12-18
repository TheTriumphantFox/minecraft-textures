"""
gen_op.py -- build the whole One Piece style pack: every texture in Minecraft 26.4 that a
style pack may redraw. Blocks, items, mobs and the interface.

Three routes, recorded in op_routes.json as `<category>/<path>` -> hand | family | filter:

  hand    a file we draw ourselves: the 21 pinned block samples from gen_onepiece.py (pinned by
          tools/hand.md5), and the 12 cow and chicken textures sitting in hand_mobs/, which are
          copied byte for byte
  family  a recipe from gen_onepiece.py drawn with a palette taken from the vanilla art
          (op_families.py holds the routing table and the palette rule) -- blocks only
  filter  op_filter.ink_filter: vanilla art through flat colour, brush ink and hatching, with the
          per-category settings in op_filter.CATEGORY

  python3 gen_op.py                                        # everything: pack/, op_routes.json, review/, the zip
  python3 gen_op.py --only block/dirt,item/iron_sword --out D   # a few textures into D, nothing else

`--only` entries are `<category>/<path>` with no `.png`, and work for any category in SCALE.

What stays vanilla: font, map, palettes, trims, effect, misc, and every environment file except
environment/celestial/; also gui/title/background/ (the title panorama). Same scope as
tools/check_pack.py, restated in in_scope() below.

Nothing here is random across runs: every recipe and the filter is seeded from crc32(name), and
the workers only ever write the texture they were given, so a re-render is byte-identical.
The art is One Piece style throughout; One Piece characters, symbols and places are fan art for personal use,
drawn by the hand_mobs/ scripts (gen_mobs, gen_crew, gen_paintings, gen_flags). Words (lang names for what was
redrawn, the splashes) come from hand_text/26.4/, written by gen_words.py and copied in as they are.
"""

import argparse
import io
import json
import multiprocessing
import re
import sys
import time
import zipfile
import zlib
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "anime_sample"))
import gen_onepiece as gp  # noqa: E402  (the hand textures and the recipe helpers)
import op_families as fam  # noqa: E402
import op_filter  # noqa: E402

JAR = gp.JAR
PREFIX = "assets/minecraft/textures/"
PACK = HERE / "pack"
TEX = PACK / "assets/minecraft/textures"
REVIEW = HERE / "review"
ROUTES = HERE / "op_routes.json"
ZIP = HERE / "OnePiece-Style-Full-128.zip"
HAND_MOBS = HERE / "hand_mobs"
# vanilla px -> pack px, per category. A 16 px block face becomes 128; a 16 px item 128; a mob
# skin, the interface and the sky stay at 4x, where the art is already crowded.
SCALE = {"block": 8, "item": 8, "entity": 4, "particle": 4, "painting": 4, "mob_effect": 4, "gui": 4,
         "environment": 4}
JOBS = 10  # the pool the full build runs in

HAND = {l.split()[1][:-4] for l in (HERE / "tools/hand.md5").read_text().splitlines()}
RECIPES = json.loads((HERE / "tools/op_recipes.json").read_text())
TINTED = set((HERE / "tools/tinted_blocks.txt").read_text().split())


def in_scope(rel):
    """The two rules tools/check_pack.py applies on top of the category list: environment means
    the celestial textures only (clouds is a shape map, rain and snow stay soft), and the title
    panorama is a photo-like six-sided scene that keeps vanilla's file."""
    cat = rel.split("/")[0]
    if rel.startswith("environment/"):
        return rel.startswith("environment/celestial/")
    return cat in SCALE and not rel.startswith("gui/title/background/")


def route_of(rel):
    """How one texture gets made. First match wins: hand, family, filter."""
    if (HAND_MOBS / f"{rel}.png").exists():
        return "hand"
    if rel.startswith("block/"):
        short = rel.split("/")[-1]
        if short in HAND:
            return "hand"
        r = RECIPES.get(short)
        if r and tuple(r) in fam.FAMILY:
            return "family"
    return "filter"


def targets(z, cats=tuple(SCALE)):
    """Every in-scope texture in the jar, at any depth, as `category/path`."""
    out = []
    for n in z.namelist():
        if not n.startswith(PREFIX) or not n.endswith(".png"):
            continue
        rel = n[len(PREFIX):-4]
        if rel.split("/")[0] in cats and in_scope(rel):
            out.append(rel)
    return sorted(out)


def frames_of(img, meta):
    """Split a texture file into its animation frames, as the game does. With an animation block a
    strip is a column of square frames unless the .mcmeta spells out another size. Without one, the
    whole file is a single picture. Each frame has to go through the filter on its own: filtered as
    one tall image, frames disagree with each other (flicker) and do not tile."""
    an = (meta or {}).get("animation")
    a = np.asarray(img, np.uint8)
    if an is None:
        return [a]
    fw = an.get("width", img.width)
    fh = an.get("height", fw)
    if fh > img.height or fw != img.width or img.height % fh:
        return [a]
    return [a[i * fh:(i + 1) * fh] for i in range(img.height // fh)]


def seed_of(rel):
    """The filter's seed. Block seeds are crc32 of the bare name, as in run 1, so block output is
    unchanged; every other category uses the full path, because names repeat across folders."""
    return zlib.crc32((rel.split("/", 1)[1] if rel.startswith("block/") else rel).encode())


def render(z, rel):
    """The pixels for one texture, at vanilla size times its category's scale."""
    cat, path = rel.split("/", 1)
    s = SCALE[cat]
    route = route_of(rel)
    if route == "hand":
        if (HAND_MOBS / f"{rel}.png").exists():
            return Image.open(HAND_MOBS / f"{rel}.png").convert("RGBA")
        return gp.TEXTURES[path]()
    if route == "family":
        return fam.render(path, fam.FAMILY[tuple(RECIPES[path])])
    src = Image.open(io.BytesIO(z.read(PREFIX + rel + ".png"))).convert("RGBA")
    meta = json.loads(z.read(PREFIX + rel + ".png.mcmeta")) if PREFIX + rel + ".png.mcmeta" in z.namelist() else None
    frames = frames_of(src, meta)
    out = op_filter.ink_filter(frames, s, seed_of(rel), cat == "block" and frames[0][..., 3].min() == 255,
                               tinted=cat == "block" and path in TINTED, **op_filter.settings(rel))
    return Image.fromarray(np.concatenate(out, 0), "RGBA")


def write_texture(z, rel, out_dir):
    """Write one texture. A hand-drawn file from hand_mobs/ is copied byte for byte, never filtered."""
    if route_of(rel) == "hand" and (HAND_MOBS / f"{rel}.png").exists():
        (out_dir / f"{rel}.png").write_bytes((HAND_MOBS / f"{rel}.png").read_bytes())
    else:
        render(z, rel).save(out_dir / f"{rel}.png")
    return rel


def write_meta(z, rel):
    """Vanilla's .png.mcmeta for a texture in scope. Verbatim, except an explicit animation frame
    size, which counts pixels and so scales with the art. gui scaling blocks (nine_slice, stretch,
    tile) are left alone: those sizes are logical, not pixels."""
    name = PREFIX + rel + ".png.mcmeta"
    hand = HAND_MOBS / f"{rel}.png.mcmeta"
    if hand.exists():  # gen_crew.py's villagers: the hat setting belongs to the drawn character
        (TEX / f"{rel}.png.mcmeta").write_bytes(hand.read_bytes())
        return
    d = json.loads(z.read(name))
    an = d.get("animation") or {}
    if "width" in an or "height" in an:
        for k in ("width", "height"):
            if k in an:
                an[k] *= SCALE[rel.split("/")[0]]
        (TEX / f"{rel}.png.mcmeta").write_text(json.dumps(d) + "\n")
    else:
        (TEX / f"{rel}.png.mcmeta").write_bytes(z.read(name))


_z = None


def _child():
    """Each worker reads the jar through its own handle: a forked ZipFile would share one
    file offset and the reads would trip over each other."""
    global _z
    _z = zipfile.ZipFile(JAR)


def _write_one(rel):
    write_texture(_z, rel, OUT)
    return rel


OUT = TEX  # set by main(); a module global so the forked workers see OUT


def pool_jobs(n):
    """At most 10 workers. The filter works at twice the output size, and the largest gui and
    entity textures are 512 px across, so on a machine with under 6 GB free the pool halves."""
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    if int(line.split()[1]) < 6 * 1024 * 1024:
                        return min(n, 5)
    except OSError:
        pass
    return min(n, 10)


# ---------------------------------------------------------------- contact sheets
BG = (58, 92, 130)  # mid-blue
LABEL = 16
CELL = 128
FONT = None


def first_frame(rel):
    """The pack's own pixels, first frame only, fitted into a 128 px box: NEAREST up, BOX down."""
    im = Image.open(TEX / f"{rel}.png").convert("RGBA")
    s = SCALE[rel.split("/")[0]]
    meta = Path(f"{TEX / rel}.png.mcmeta")
    an = json.loads(meta.read_text()).get("animation", {}) if meta.exists() else {}
    if "height" in an:  # the mcmeta says how tall a frame is, in vanilla pixels
        im = im.crop((0, 0, an.get("width", im.width // s) * s, an["height"] * s))
    elif im.height > im.width:  # a strip of square frames: the first one is on top
        im = im.crop((0, 0, im.width, im.width))
    w, h = im.size
    if max(w, h) != CELL:
        k = CELL / max(w, h)
        im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.NEAREST if k > 1 else Image.BOX)
    return im


def spread(names, n):
    """Every len/n-th name of a sorted list: a sample that reaches the whole group."""
    if len(names) <= n:
        return list(names)
    step = len(names) / n
    return [names[int(i * step)] for i in range(n)]


def pick(names, n, forced=()):
    """The forced names first, then an even sample of the rest, capped at n."""
    forced = [f for f in forced if f in names]
    rest = [x for x in names if x not in forced]
    return forced + spread(rest, max(0, n - len(forced)))


MISC_FORCED = ["fire_0", "fire_1", "soul_fire_0", "water_still", "water_flow", "water_overlay", "lava_still",
               "lava_flow", "nether_portal", "redstone_dust_dot", "redstone_dust_line0", "redstone_dust_overlay",
               "redstone_wire", "rail", "rail_corner", "powered_rail_on", "detector_rail", "torch", "redstone_torch",
               "soul_torch", "glass", "tinted_glass", "glass_pane_top", "cobweb", "iron_bars", "ladder",
               "crafting_table_front", "tnt_side", "dragon_egg", "cobblestone", "gravel", "snow", "ice", "bedrock"]
PLANT = ("crop", "flower", "sapling", "grass", "coral")

TOOL_TAIL = re.compile(r"item/.*_(sword|pickaxe|axe|shovel|hoe)$")
TOOL_EXTRA = ["item/mace", "item/trident", "item/bow", "item/crossbow_standby"] + \
             ["item/shears", "item/flint_and_steel", "item/fishing_rod", "item/brush", "item/spyglass",
              "item/carrot_on_a_stick", "item/warped_fungus_on_a_stick", "item/recovery_compass_00"]
ARMOR_TAIL = re.compile(r"item/.*_(helmet|chestplate|leggings|boots)$")
FOOD = ["apple", "baked_potato", "beef", "beetroot", "beetroot_soup", "bread", "cake", "carrot", "cheese",
        "chorus_fruit", "cod", "cooked_beef", "cooked_chicken", "cooked_cod", "cooked_mutton", "cooked_porkchop",
        "cooked_rabbit", "cookie", "dried_kelp", "egg", "glow_berries", "golden_apple", "golden_carrot",
        "honey_bottle", "melon_slice", "mushroom_stew", "mutton", "porkchop", "potato", "pufferfish",
        "pumpkin_pie", "rabbit", "rabbit_stew", "salmon", "sweet_berries", "suspicious_stew", "tropical_fish",
        "wheat"]
ITEM_FORCED = ["item/diamond", "item/emerald", "item/potion", "item/clock_00", "item/compass_00", "item/book",
               "item/cow_spawn_egg", "item/zombie_spawn_egg", "item/enderman_spawn_egg", "item/gold_ingot",
               "item/nether_star", "item/ender_eye", "item/arrow", "item/map", "item/paper", "item/saddle"]
MOB_FORCED = ["entity/zombie/zombie", "entity/skeleton/skeleton", "entity/creeper/creeper",
              "entity/pig/pig_temperate", "entity/sheep/sheep_wool", "entity/wolf/wolf",
              "entity/spider/spider", "entity/enderman/enderman", "entity/iron_golem/iron_golem",
              "entity/cat/cat_tabby", "entity/horse/horse_brown"]
MOB_FAMILIES = [m.split("/")[1] for m in MOB_FORCED] + ["player"]


def groups(blocks):
    """The six block review groups, by vanilla recipe."""
    rec = {b: RECIPES[b.split("/")[-1]][0] for b in blocks}
    fam_names = [b for b in blocks if route_of(b) == "family"]
    by_rec = {}
    for b in blocks:
        by_rec.setdefault(rec[b], []).append(b)
    out = {"family": [], "machine": spread(by_rec.get("machine", []), 64), "door": by_rec.get("door", []),
           "bed_sign": spread(by_rec.get("bed", []) + by_rec.get("sign", []), 64),
           "plant": spread([b for b in blocks if rec[b] in PLANT], 64)}
    for r in sorted({fam.FAMILY[tuple(RECIPES[b.split("/")[-1]])] for b in fam_names}):
        out["family"] += spread([b for b in fam_names if fam.FAMILY[tuple(RECIPES[b.split("/")[-1]])] == r], 4)
    rest = [b for b in blocks if route_of(b) == "filter" and rec[b] not in ("machine", "door", "bed", "sign") + PLANT]
    forced = [b for b in rest if b.split("/")[-1] in MISC_FORCED]
    out["misc"] = forced + spread([b for b in rest if b not in forced], 64 - len(forced))
    return out


def groups2(all_names):
    """The eight sheets for the rest of the pack, each at most 64 textures."""
    def cat(c):
        return [t for t in all_names if t.startswith(c)]

    items = cat("item/")
    ents = cat("entity/")
    guis = cat("gui/")
    armor = [i for i in items if ARMOR_TAIL.match(i)]
    tools = [i for i in items if TOOL_TAIL.match(i)] + [t for t in TOOL_EXTRA if t in items] + \
            [i for i in items if i.endswith("_spear")]
    food = [f"item/{f}" for f in FOOD if f"item/{f}" in items]
    armor_food = pick(armor, 36) + pick(food, 64 - len(pick(armor, 36)))
    done = set(tools) | set(armor_food)
    eggs = [i for i in items if i.endswith("_spawn_egg")]
    sheet_items = pick([i for i in items if i not in done], 64, ITEM_FORCED + spread(eggs, 4))
    villagers = pick(cat("entity/villager/") + cat("entity/zombie_villager/"), 64,
                     ["entity/villager/villager", "entity/villager/villager_baby",
                      "entity/zombie_villager/zombie_villager", "entity/zombie_villager/profession/librarian"])
    mob_pool = [e for e in ents if e.split("/")[1] in MOB_FAMILIES]
    mobs = pick(mob_pool, 64, MOB_FORCED + [e for e in ents if e.startswith("entity/player/")])
    misc = (pick(cat("entity/chest/"), 10) + pick(cat("entity/chest_boat/"), 4) +
            pick([i for i in items if i.endswith("_sign") or i.endswith("_hanging_sign")], 8) +
            pick(cat("entity/boat/"), 8) +
            pick([i for i in items if "minecart" in i] + cat("entity/minecart/"), 7) +
            pick(cat("entity/shulker/"), 8) + ["entity/banner/banner_base", "entity/banner/base"] +
            pick(cat("entity/equipment/humanoid/") + cat("entity/equipment/humanoid_baby/") +
                 cat("entity/equipment/humanoid_leggings/"), 12))
    hearts = [g for g in guis if g.startswith("gui/sprites/hud/heart/")]
    sheet_gui = (pick(hearts, 20) + [g for g in guis if g.startswith("gui/sprites/hud/food")] +
                 [g for g in guis if g.startswith("gui/sprites/hud/hotbar")] +
                 [g for g in guis if g.startswith("gui/sprites/widget/button")] +
                 [g for g in ("gui/container/inventory", "gui/container/crafting_table") if g in guis])
    other = (spread(cat("particle/"), 24) + spread(cat("painting/"), 16) + spread(cat("mob_effect/"), 16) +
             [e for e in ("environment/celestial/sun", "environment/celestial/moon/full_moon",
                          "environment/celestial/moon/new_moon") if e in all_names])
    return {"tools": tools, "armor_food": armor_food, "items": sheet_items, "villagers": villagers,
            "mobs": mobs, "entity_misc": misc, "gui": sheet_gui, "other": other}


def label_of(rel, counts):
    """The bare file name, unless the sheet holds that name twice (villager/type/desert and
    villager/baby/desert, player/wide/alex and player/slim/alex), then the folders come with it,
    each cut to four letters so the file name itself still fits the 132 px cell."""
    short = rel.split("/")[-1]
    if counts[short] == 1:
        return short
    parts = rel.split("/")[1:]
    return "/".join([p[:4] for p in parts[:-1]] + parts[-1:])


def sheet(group, names):
    """Up to 64 textures in 128 px cells, name labels under each, on mid-blue."""
    global FONT
    FONT = FONT or ImageFont.load_default(size=13)
    counts = Counter(n.split("/")[-1] for n in names)
    cols = 8
    rows = -(-len(names) // cols)
    w, h = cols * 132 + 4, rows * (CELL + LABEL + 8) + 8
    im = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(im)
    for i, rel in enumerate(names):
        x, y = 4 + (i % cols) * 132, 4 + (i // cols) * (CELL + LABEL + 8)
        cell = first_frame(rel)
        im.paste(cell, (x + (CELL - cell.width) // 2, y), cell)
        text = label_of(rel, counts)
        while text and d.textlength(text + "+", font=FONT) > 128:
            text = text[:-1]
        d.text((x + 2, y + CELL + 2), text + ("+" if text != label_of(rel, counts) else ""),
               fill=(235, 240, 245), font=FONT)
    REVIEW.mkdir(parents=True, exist_ok=True)
    im.save(REVIEW / f"sheet_{group}.png")
    return im.size


# ---------------------------------------------------------------- build
def copy_words(src, dst):
    """hand_text/<version>/ into the pack, byte for byte: gen_words.py's lang and splashes, gen_treasure.py's model and texture."""
    for f in sorted(src.rglob("*")):
        if f.is_file():
            (dst / f.relative_to(src)).parent.mkdir(parents=True, exist_ok=True)
            (dst / f.relative_to(src)).write_bytes(f.read_bytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma separated cat/name textures to write")
    ap.add_argument("--out", default="", help="write these textures here instead of pack/ (no routes, review, zip)")
    ap.add_argument("--jobs", type=int, default=JOBS)
    a = ap.parse_args()
    global OUT
    base = OUT = Path(a.out) if a.out else TEX
    t0 = time.time()
    with zipfile.ZipFile(JAR) as z:
        if a.only:
            for rel in sorted(a.only.split(",")):
                (base / rel.rsplit("/", 1)[0]).mkdir(parents=True, exist_ok=True)
                write_texture(z, rel, base)
            print(f"{len(a.only.split(','))} textures in {time.time() - t0:.1f}s -> {base}")
            return

        names = targets(z)
        routes = {t: route_of(t) for t in names}
        ROUTES.write_text(json.dumps(routes, indent=0, sort_keys=True) + "\n")
        counts = {}
        for t, r in routes.items():
            counts.setdefault(t.split("/")[0], {}).setdefault(r, 0)
            counts[t.split("/")[0]][r] += 1

        for t in names:  # entity/villager/profession/... : every folder the jar has
            (base / t.rsplit("/", 1)[0]).mkdir(parents=True, exist_ok=True)
        jobs = pool_jobs(a.jobs)
        if jobs > 1 and len(names) > 24:
            with multiprocessing.Pool(jobs, initializer=_child) as pool:
                for _ in pool.imap_unordered(_write_one, names, chunksize=8):
                    pass
        else:
            _child()
            for b in names:
                _write_one(b)

        jar_names = set(z.namelist())
        for b in names:
            if PREFIX + b + ".png.mcmeta" in jar_names or (HAND_MOBS / f"{b}.png.mcmeta").exists():
                write_meta(z, b)

        (TEX / "colormap").mkdir(parents=True, exist_ok=True)
        for name in ("grass", "foliage"):
            gp.colormap(name).save(TEX / "colormap" / f"{name}.png")
        (PACK / "pack.mcmeta").write_text(json.dumps({
            "pack": {"description": "One Piece style blocks and more (unofficial)",
                     "min_format": gp.FORMAT, "max_format": gp.FORMAT}}, indent=2) + "\n")
        Image.open(base / "block" / "oak_planks.png").save(PACK / "pack.png")
        copy_words(HERE / "hand_text" / "26.4", PACK / "assets/minecraft")

        groups_all = dict(groups([n for n in names if n.startswith("block/")]), **groups2(names))
        for g in sorted(groups_all):
            n = groups_all[g]
            print(f"  review/sheet_{g}.png {len(n)} textures {sheet(g, n)}")

    if not a.out:
        with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(PACK.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(PACK))
    parts = ", ".join(f"{c} {sum(counts[c].values())} ({counts[c].get('hand', 0)} hand, "
                      f"{counts[c].get('family', 0)} family, {counts[c].get('filter', 0)} filter)"
                      for c in sorted(counts))
    print(f"{len(names)} textures in {jobs} workers ({parts}) in {time.time() - t0:.1f}s -> {base}")


if __name__ == "__main__":
    main()
