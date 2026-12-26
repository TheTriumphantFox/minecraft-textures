"""
gen_op_bedrock.py -- the One Piece style pack for Minecraft Bedrock (phones, Windows, consoles).

Bedrock keeps the same art under other names, folders and encodings. Nothing here is a hand-made name
list: Mojang's own Bedrock sample textures are compared with the Java client's, pixel by pixel, and that
says which of our textures goes where. Each Bedrock texture takes the first route that fits:

  special  Bedrock stores it differently, so it is composed from our own art: grass sides (alpha is the
           tint mask), pre-tinted "carried" leaves, chains cut in half, potions and tipped arrows (bottle
           plus liquid times one colour), leather (alpha 3 means "do not dye"), villager jobs (black under
           transparent hides the biome layer, which is how the characters lose the biome hat and nose),
           the moon, banners, and mobs whose boxes sit elsewhere on the sheet
  copy     the vanilla pictures are identical (or mirrored / rotated): our file, turned the same way
  frames   a strip whose frames are separate files, or in another order, in Java (compass, clock, lava)
  near     the same drawing with stray pixels changed, and ours is hand-drawn: our file, with any pixel
           Java leaves empty filled in
  atlas    a sheet that holds Java pictures: ours are pasted over the filtered sheet
  filter   everything else goes through op_filter from Bedrock's own art, as gen_op.py does for Java

Menus, store pages and technical textures keep the game's own files (see SKIP and ui_scope()).

Needs: python3 gen_op.py first, and ~/Projects/minecraft-reference/bedrock-1.26.70/ (Mojang/bedrock-samples).

  python3 gen_op_bedrock.py     # pack_bedrock/, op_routes_bedrock.json, OnePiece-Style-Full-128-Bedrock.mcpack
"""

import argparse
import hashlib
import io
import json
import multiprocessing
import os
import re
import shutil
import time
import zipfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one process per texture already fills the cores
import numpy as np
from PIL import Image

import gen_onepiece as gp
import gen_op as op
import op_filter

HERE = op.HERE
SAMPLES = Path.home() / "Projects/minecraft-reference/bedrock-1.26.70/bedrock-samples-v1.26.70.3-full.zip"
JAVA_ZIP = op.ZIP  # the finished Java pack: same bytes as pack/, one file to open
PACK = HERE / "pack_bedrock"
OUT = HERE / "OnePiece-Style-Full-128-Bedrock.mcpack"
ROUTES = HERE / "op_routes_bedrock.json"
VERSION = [1, 8, 0]  # follows the Java release this was built from
MIN_ENGINE = [1, 26, 0]
MAX_SIDE = 4096  # pixels; the safe texture limit on phones
# fixed for good: a new uuid would install beside the old pack instead of updating it
UUIDS = ("e2b8c0a4-7f5d-4c39-9a56-1d0b6f3e8a71", "5c91d7e3-08ab-4e62-b7f4-92ce4a6d1f05")

RP = "resource_pack/"
TEXP = RP + "textures/"
SCALE = {"blocks": 8, "items": 8, "entity": 4, "models": 4, "particle": 4, "ui": 4, "painting": 8, "environment": 4}
JCAT = {"blocks": "block", "items": "item", "ui": "gui", "models": "entity"}
SKIP = re.compile(
    r"blocks/(missing_tile|end_portal|end_gateway|structure_air|build_allow|build_deny|border|camera_|"
    r"grass_side_snowed\.png)|"
    r"items/(chalkboard|egg_agent|egg_npc|egg_null|egg_mask|ruby|quiver)|"
    r"entity/(npc/|agent|camera_tripod|cape_invisible|dummy|enchanting_table_book_shadow|lead_rope|loyalty_rope)|"
    # skins of mob versions the current game no longer loads
    r"entity/(horse/|villager/|zombie_villager/|iron_golem/iron_golem\.|cow/(cow|mooshroom|brown_mooshroom)\.|"
    r"rabbit/(blackrabbit|brown|gold|salt|toast|white|white_splotched)\.|polarbear\.)|items/egg_|"
    r"environment/(clouds|weather|sun_vv|end_portal_colors|end_sky)|particle/pixel")


# Half size, to fit the texture memory Mojang allows a pack on phones and mid-range devices: small moving
# bits, overlays seen for a moment, and the three ships (drawn at 8x where other boats are 4x)
HALF = re.compile(r"blocks/(bubble_column|conduit_wind)|entity/(boat/(boat_oak|boat_darkoak|bamboo_raft|chest_boat_(oak|darkoak|bamboo))\.|iron_golem/cracked|dragon/dragon_(eyes|exploding)|end_portal)|"
                  r"ui/frozen_effect")


# ---------------------------------------------------------------- pictures
def rgba(b):
    return np.array(Image.open(io.BytesIO(b)).convert("RGBA"))


def clean(a):
    """Colour under full transparency is junk in most files, so it must not stop a match."""
    a = a.copy()
    a[a[..., 3] == 0] = 0
    return a


OPS = {"id": lambda a: a, "fx": lambda a: a[:, ::-1], "fy": lambda a: a[::-1], "r180": lambda a: a[::-1, ::-1],
       "r90": lambda a: np.rot90(a), "r270": lambda a: np.rot90(a, 3),
       "t": lambda a: a.transpose(1, 0, 2), "tt": lambda a: np.rot90(a, 2).transpose(1, 0, 2)}


def key(a):
    return a.shape, hashlib.md5(np.ascontiguousarray(a).tobytes()).digest()


def up(a, k):
    return a.repeat(k, 0).repeat(k, 1)


def resize(a, size, how=Image.LANCZOS):
    return np.array(Image.fromarray(a, "RGBA").resize(size, how)) if a.shape[1::-1] != tuple(size) else a


def over(dst, src):
    """src painted on dst, both RGBA uint8."""
    d, s = dst.astype(np.float32) / 255, src.astype(np.float32) / 255
    a = s[..., 3:] + d[..., 3:] * (1 - s[..., 3:])
    rgb = (s[..., :3] * s[..., 3:] + d[..., :3] * d[..., 3:] * (1 - s[..., 3:])) / np.maximum(a, 1e-6)
    return (np.concatenate([rgb, a], 2) * 255).round().clip(0, 255).astype(np.uint8)


def tint(a, c):
    out = a.astype(np.float32)
    out[..., :3] *= np.asarray(c, np.float32)
    return out.round().clip(0, 255).astype(np.uint8)


def tint_of(b, j, mask):
    """The colour Mojang multiplied a grey Java picture by to get the Bedrock one."""
    return b[mask][:, :3].astype(float).sum(0) / np.maximum(j[mask][:, :3].astype(float).sum(0), 1)


def words_of(p):
    p = re.sub(r"^(blocks|items|ui|models)/", lambda m: JCAT[m[1]] + "/", p.rsplit(".", 1)[0].lower())
    return set(re.split(r"[/_.\-]+", re.sub(r"(villager|horse)2", r"\1", p)))


# ---------------------------------------------------------------- the three sources
class Src:
    """Bedrock vanilla, Java vanilla and our Java pack, all read once into memory."""

    def __init__(self):
        with zipfile.ZipFile(SAMPLES) as z:
            names = [n for n in z.namelist() if n.startswith(TEXP)]
            aux = set()
            self.sets = set()
            for n in names:
                if n.endswith(".texture_set.json"):
                    d = json.loads(z.read(n))["minecraft:texture_set"]
                    folder = n[len(TEXP):].rpartition("/")[0]
                    pre = folder + "/" if folder else ""
                    self.sets.add(n[len(TEXP):-len(".texture_set.json")])
                    aux |= {pre + v for k, v in d.items() if k != "color" and isinstance(v, str)}
            self.bed = {}
            for n in names:
                rel = n[len(TEXP):]
                if n.endswith((".png", ".tga")) and rel.rsplit(".", 1)[0] not in aux:
                    try:
                        self.bed[rel] = rgba(z.read(n))
                    except Exception:  # a few menu images carry Photoshop data Pillow refuses; all out of scope
                        pass
            self.uijson = {n[len(TEXP):-5]: json.loads(z.read(n)) for n in names
                           if n.startswith(TEXP + "ui/") and n.endswith(".json") and "texture_set" not in n}
            self.lang = z.read(RP + "texts/en_US.lang").decode("utf-8-sig")
            self.uidefs = {n: z.read(n).decode("utf-8-sig") for n in z.namelist()
                           if n.startswith(RP + "ui/") and n.endswith(".json")}
        P = op.PREFIX
        with zipfile.ZipFile(op.JAR) as z:
            self.java = {n[len(P):-4]: rgba(z.read(n)) for n in z.namelist() if n.startswith(P) and n.endswith(".png")}
            self.jlang = json.loads(z.read("assets/minecraft/lang/en_us.json"))
        with zipfile.ZipFile(JAVA_ZIP) as z:
            self.ours = {n[len(P):-4]: rgba(z.read(n)) for n in z.namelist() if n.startswith(P) and n.endswith(".png")}
            self.olang = json.loads(z.read("assets/minecraft/lang/en_us.json"))
            self.splash = z.read("assets/minecraft/texts/splashes.txt").decode().splitlines()
        with zipfile.ZipFile(op.JAR) as z:
            self.jsplash = set(z.read("assets/minecraft/texts/splashes.txt").decode().splitlines())
        self.jroute = json.loads(op.ROUTES.read_text())
        self.idx = defaultdict(list)
        self.frame = defaultdict(list)
        for r, a in self.java.items():
            if r not in self.ours:
                continue
            c = clean(a)
            if not c[..., 3].any():
                continue
            for o, f in OPS.items():
                self.idx[key(f(c))].append((r, o))
            h, w = c.shape[:2]
            if h % w == 0:
                for i in range(h // w):
                    self.frame[key(c[i * w:(i + 1) * w])].append((r, i))

    def exact(self, rel, a):
        hits = self.idx.get(key(clean(a)))
        if not hits:
            return None
        w = words_of(rel)
        return min(hits, key=lambda h: (h[1] != "id", -len(w & words_of(h[0])), len(words_of(h[0]) - w), h[0]))


S = None  # set in main(), inherited by the forked workers


# ---------------------------------------------------------------- filter
def filtered(rel, a, scale=None):
    """op_filter over Bedrock's own art, frame by frame, with the settings its Java cousin gets."""
    cat = rel.split("/")[0]
    k = scale or SCALE.get(cat, 4)
    path = rel.rsplit(".", 1)[0]
    jrel = JCAT.get(cat, cat) + "/" + path.split("/", 1)[1]
    h, w = a.shape[:2]
    strip = cat in ("blocks", "items", "particle") and h > w and h % w == 0
    fr = [a[i * w:(i + 1) * w] for i in range(h // w)] if strip else [a]
    solid = all(f[..., 3].min() == 255 for f in fr)
    out = op_filter.ink_filter(fr, k, zlib.crc32(path.encode()), cat == "blocks" and solid, **op_filter.settings(jrel))
    return np.concatenate(out, 0)


def filtered_data(rel, a, scale=None):
    """The same for a file whose alpha is data (glow, dye or tint masks): the picture is inked as if it
    were opaque, and Mojang's alpha goes back on, enlarged without smoothing."""
    solid = a.copy()
    solid[..., 3] = 255
    out = filtered(rel, solid, scale)
    k = out.shape[1] // a.shape[1]
    out[..., 3] = up(a[..., 3:], k)[..., 0]
    return out


# ---------------------------------------------------------------- specials
CARRIED = {  # pre-tinted or opaque versions of a texture Java tints at run time
    "blocks/leaves_oak": "block/oak_leaves", "blocks/leaves_big_oak": "block/dark_oak_leaves",
    "blocks/leaves_birch": "block/birch_leaves", "blocks/leaves_spruce": "block/spruce_leaves",
    "blocks/leaves_jungle": "block/jungle_leaves", "blocks/leaves_acacia": "block/acacia_leaves",
    "blocks/mangrove_leaves": "block/mangrove_leaves", "blocks/azalea_leaves": "block/azalea_leaves",
    "blocks/azalea_leaves_flowers": "block/flowering_azalea_leaves", "blocks/cherry_leaves": "block/cherry_leaves",
    "blocks/pale_oak_leaves": "block/pale_oak_leaves", "blocks/orange_poplar_leaves": "block/orange_poplar_leaves",
    "blocks/red_poplar_leaves": "block/red_poplar_leaves", "blocks/yellow_poplar_leaves": "block/yellow_poplar_leaves",
    "blocks/grass": "block/grass_block_top", "blocks/fern": "block/fern", "blocks/tallgrass": "block/short_grass",
    "blocks/double_plant_fern": "block/large_fern_top", "blocks/double_plant_grass": "block/tall_grass_top",
    "blocks/vine": "block/vine", "blocks/seagrass": "block/seagrass"}
CHAINS = {"": "iron_chain", "copper_": "copper_chain", "exposed_copper_": "exposed_copper_chain",
          "weathered_copper_": "weathered_copper_chain", "oxidized_copper_": "oxidized_copper_chain"}
LEATHER = {"items/leather_helmet.tga": "item/leather_helmet", "items/leather_boots.tga": "item/leather_boots",
           "items/leather_leggings.tga": "item/leather_leggings", "items/leather_horse_armor.tga": "item/leather_horse_armor",
           "items/fireworks_charge.tga": "item/firework_star", "items/wolf_armor_dyed.tga": "item/wolf_armor"}
MOON = ["full_moon", "waning_gibbous", "third_quarter", "waning_crescent",
        "new_moon", "waxing_crescent", "first_quarter", "waxing_gibbous"]
SAME = {  # the same thing under another name, where the vanilla drawings differ too much to match on their own
    "blocks/coral_purple.png": "block/bubble_coral_block", "blocks/coral_red.png": "block/fire_coral_block",
    "blocks/redstone_torch_on.png": "block/redstone_torch", "blocks/bamboo_leaf.png": "block/bamboo_large_leaves",
    "blocks/bamboo_small_leaf.png": "block/bamboo_small_leaves",
    "blocks/trial_spawner_top.png": "block/trial_spawner_top_active", "blocks/lever.png": "block/lever",
    "items/wildflowers.png": "item/wildflowers",
    "items/potion_overlay.png": "item/potion_overlay", "items/tipped_arrow.png": "item/tipped_arrow_base",
    "ui/freeze_heart_flash.png": "gui/sprites/hud/heart/frozen_full_blinking",
    "ui/freeze_heart_flash_half.png": "gui/sprites/hud/heart/frozen_half_blinking"}
FLASH = {  # Bedrock has its own lighter picture for the blink; Java shows the plain one
    "ui/hunger_blink.png": "gui/sprites/hud/food_empty", "ui/hunger_flash_full.png": "gui/sprites/hud/food_full", "ui/hunger_flash_half.png": "gui/sprites/hud/food_half",
    "ui/hunger_effect_flash_full.png": "gui/sprites/hud/food_full_hunger",
    "ui/hunger_effect_flash_half.png": "gui/sprites/hud/food_half_hunger",
    "ui/horse_heart_flash.png": "gui/sprites/hud/heart/vehicle_full",
    "ui/horse_heart_flash_half.png": "gui/sprites/hud/heart/vehicle_half"}
WATER = {"blocks/water_still": "water_still", "blocks/water_still_grey": "water_still", "blocks/water_placeholder": "water_still",
         "blocks/cauldron_water": "water_still", "blocks/cauldron_water_placeholder": "water_still",
         "blocks/water_flow": "water_flow", "blocks/water_flow_grey": "water_flow"}
COLOURS = set("white orange magenta light blue yellow lime pink gray silver cyan purple brown green red black".split())
# mobs whose boxes moved: our sheets to look in, and the Bedrock boxes (u, v, w, h, d) with where Java
# keeps the same box, as (sheet, u, v). None: found by comparing the vanilla pictures.
NETS = {
    "entity/zombie/drowned.tga": (("entity/zombie/drowned", "entity/zombie/drowned_outer_layer"), [
        ((0, 0, 8, 8, 8), (0, 0, 0)), ((16, 16, 8, 12, 4), (0, 16, 16)), ((32, 0, 8, 8, 8), None),
        ((16, 32, 8, 12, 4), None), ((0, 16, 4, 12, 4), None), ((40, 16, 4, 12, 4), None),
        ((48, 48, 4, 12, 4), None), ((40, 32, 4, 12, 4), None), ((16, 48, 4, 12, 4), None),
        ((0, 48, 4, 12, 4), None), ((32, 48, 4, 12, 4), None), ((0, 32, 4, 12, 4), None)]),
    "entity/zombie/drowned_baby.tga": (("entity/zombie/drowned_baby", "entity/zombie/drowned_outer_layer_baby"), [
        ((3, 3, 6, 6, 6), None), ((35, 3, 6, 6, 6), None), ((16, 16, 4, 5, 2), None), ((36, 16, 2, 5, 2), None),
        ((28, 16, 2, 5, 2), None), ((8, 16, 2, 4, 2), None), ((0, 16, 2, 4, 2), None)]),
    "entity/frostbite/frostbite.png": (("entity/zombie/frostbite", "entity/zombie/frostbite_outer_layer"), [
        ((u, v, w, h, d), None) for u, v, w, h, d in (
            (0, 0, 8, 8, 8), (32, 0, 8, 8, 8), (16, 16, 8, 12, 4), (16, 32, 8, 12, 4), (40, 16, 4, 12, 4), (40, 32, 4, 12, 4),
            (32, 48, 4, 12, 4), (48, 48, 4, 12, 4), (0, 16, 4, 12, 4), (0, 32, 4, 12, 4), (16, 48, 4, 12, 4), (0, 48, 4, 12, 4))]),
    # Laboon: same box sizes, other places. The fins are other shapes there, see dolphin_fins()
    "entity/dolphin.png": (("entity/dolphin/dolphin",), [
        ((0, 13, 8, 7, 13), (0, 22, 0)), ((0, 0, 8, 7, 6), (0, 0, 0)), ((0, 13, 2, 2, 4), (0, 0, 13)),
        ((0, 33, 4, 5, 11), (0, 0, 19)), ((0, 49, 10, 1, 6), (0, 19, 20))]),
}


def net_mask(shape, u, v, w, h, d):
    """The unfolded box: top and bottom faces above the strip of four sides."""
    m = np.zeros(shape, bool)
    m[v:v + d, u + d:u + d + 2 * w] = True
    m[v + d:v + d + h, u:u + 2 * (w + d)] = True
    return m


def find_net(b, sheets, box):
    """Where a Java sheet holds the picture Bedrock has in this box: the offset with the least difference."""
    u, v, w, h, d = box
    m = net_mask(b.shape[:2], *box)[v:v + d + h, u:u + 2 * (w + d)]
    want = b[v:v + d + h, u:u + 2 * (w + d)]
    vis = want[..., 3] > 0
    best = None
    for i, s in enumerate(sheets):
        c = clean(s)
        for y in range(0, c.shape[0] - want.shape[0] + 1):
            for x in range(0, c.shape[1] - want.shape[1] + 1):
                g = c[y:y + want.shape[0], x:x + want.shape[1]]
                gap = (((g[..., 3] > 0) != vis) & m).sum()
                if best and gap * 100 > best[0]:
                    continue
                both = m & vis & (g[..., 3] > 0)
                e = gap * 100 + np.abs(g[..., :3].astype(int) - want[..., :3])[both].sum() / 3
                if best is None or e < best[0]:
                    best = (e, i, x, y)
    return best[0] / m.sum(), best[1:]


def nets(rel, b):
    names, boxes = NETS[rel]
    data = rel.endswith(".tga")
    k = S.ours[names[0]].shape[1] // S.java[names[0]].shape[1]
    out = (filtered_data if data else filtered)(rel, b, k)
    notes = []
    for box, at in boxes:
        err = 0
        if at is None:
            err, at = find_net(b, [S.java[n] for n in names], box)
        i, x, y = at
        u, v, w, h, d = box
        notes.append((box, names[i].rsplit("/", 1)[1], x, y, round(float(err), 1)))
        if err > 25:  # nothing alike in Java: the filtered Bedrock art stays
            notes[-1] += ("kept filtered",)
            continue
        m = up(net_mask(b.shape[:2], *box)[..., None], k)[..., 0]
        W, H = 2 * (w + d) * k, (d + h) * k
        sheet = S.ours[names[i]]  # a filtered layer is drawn at half the scale of a hand-drawn one
        sheet = resize(sheet, tuple(n * k for n in S.java[names[i]].shape[1::-1]), Image.NEAREST)
        if rel == "entity/zombie/drowned_baby.tga":  # Bedrock's baby wears both Java layers as one skin
            sheet = over(S.ours[names[0]], resize(S.ours[names[1]], S.ours[names[0]].shape[1::-1], Image.NEAREST))
        art = sheet[y * k:y * k + H, x * k:x * k + W].copy()
        sub = m[v * k:v * k + H, u * k:u * k + W]
        dst = out[v * k:v * k + H, u * k:u * k + W]
        if data:  # Mojang's glow values stay where ours is solid; where ours is cut away, so is Bedrock's
            glow = up(b[v:v + d + h, u:u + 2 * (w + d), 3:], k)[..., 0]
            glow = np.where(glow < 100, 255, glow)
            if names[i].endswith(("drowned", "_baby")):  # our eyes are not where Mojang's are: no glow squares beside them
                glow[:] = 255
            art[..., 3] = np.where(art[..., 3] > 127, glow, 0)
        dst[sub] = art[sub]
    if rel == "entity/dolphin.png":
        dolphin_fins(out, k)
    return out, notes


def dolphin_fins(out, k):
    """Bedrock's fins are 8 x 1 x 4 plates and its back fin is 1 x 5 x 4, where Java has 1 x 4 x 7 and 1 x 4 x 5.
    Each face is taken from the matching Java face and stretched to its new shape."""
    j = S.ours["entity/dolphin/dolphin"]

    def face(x, y, w, h):
        return j[y * k:(y + h) * k, x * k:(x + w) * k]

    def put(x, y, w, h, a, rot=0):
        out[y * k:(y + h) * k, x * k:(x + w) * k] = resize(np.rot90(a, rot).copy(), (w * k, h * k))

    flat = face(48, 27, 7, 4)  # the side fin's broad side: box (48, 20), 1 x 4 x 7
    for u, v in ((40, 0), (40, 6)):
        put(u + 4, v, 8, 4, flat)
        put(u + 12, v, 8, 4, flat[::-1])
        for x, w in ((u, 4), (u + 4, 8), (u + 12, 4), (u + 16, 8)):
            put(x, v + 4, w, 1, face(48, 27, w if w < 7 else 7, 1))
    back = face(51, 5, 5, 4)  # the back fin's broad side: box (51, 0), 1 x 4 x 5
    put(29, 4, 4, 5, back, 1)
    put(34, 4, 4, 5, back[:, ::-1], 1)
    put(33, 4, 1, 5, back[:, :k])
    put(38, 4, 1, 5, back[:, :k])
    put(33, 0, 1, 4, back[:, :k])
    put(34, 0, 1, 4, back[:, :k])


def dragon(rel, b):
    """Kaido: Java's sheet, plus the undersides of the wings, which Java leaves blank and Bedrock draws."""
    o, j = S.ours["entity/enderdragon/dragon"], S.java["entity/enderdragon/dragon"]
    k = o.shape[1] // j.shape[1]
    out = o.copy()
    for v in (88, 144):
        want = clean(b)[v:v + 56, 56:112]
        have = clean(j)[v:v + 56, 0:56]
        turn = min(OPS, key=lambda q: np.abs(OPS[q](have).astype(int) - want).mean())
        out[v * k:(v + 56) * k, 56 * k:112 * k] = OPS[turn](o[v * k:(v + 56) * k, :56 * k])
    if "exploding" in rel:
        return filtered(rel, b)
    return out


def banner_alpha(rel):
    """entity/banner/banner_<x>.tga -> the Java pattern whose shape it has (Bedrock swaps left and right names)."""
    a = S.bed[rel][..., 3] > 0
    best = min((r for r in S.java if r.startswith("entity/banner/") and S.java[r].shape == S.bed[rel].shape and r in S.ours),
               key=lambda r: ((S.java[r][..., 3] > 0) != a).mean())
    return best, float(((S.java[best][..., 3] > 0) != a).mean())


def special(rel, b):
    """(picture, note) for a texture Bedrock encodes in its own way, or None."""
    stem, ext = rel.rsplit(".", 1)
    o, j = S.ours, S.java
    if rel == "blocks/grass_side.tga":  # alpha: 255 where the biome colour goes, 0 on the bare soil
        side, grass = o["block/grass_block_side"].copy(), o["block/grass_block_side_overlay"]
        on = grass[..., 3] > 127
        side[on] = grass[on]
        side[..., 3] = np.where(on, 255, 0)
        return side, "side + tint mask"
    if rel == "blocks/grass_side_snowed.tga":
        a = o["block/grass_block_snow"].copy()
        a[..., 3] = 0
        return a, "snowy side, no tint"
    for end in ("_carried", "_opaque", "_top_carried"):
        if stem.endswith(end) and stem[:-len(end)] in CARRIED:
            src = CARRIED[stem[:-len(end)]]
            art, van = o[src], j[src][:16, :16]
            art = art[:art.shape[1]]
            both = (b[:16, :16, 3] > 0) & (van[..., 3] > 0)
            c = tint_of(b[:16, :16], van, both)
            if end == "_opaque":  # drawn when fancy leaves are off: the gaps show shade, not sky
                vis = art[..., 3] > 127
                back = np.empty_like(art)
                back[...] = np.r_[art[vis][:, :3].mean(0) * .45, 255]
                return over(back, art), "leaves on shade"
            return tint(art, c), "tinted " + ",".join(f"{x:.2f}" for x in c)
    if rel == "blocks/carried_waterlily.png":
        van = j["block/lily_pad"]
        c = tint_of(b, van, (b[..., 3] > 0) & (van[..., 3] > 0))
        return tint(o["block/lily_pad"], c), "tinted " + ",".join(f"{x:.2f}" for x in c)
    if rel == "items/bush.png":  # Java tints it in the hand, Bedrock ships it green
        van = j["block/bush"]
        c = tint_of(b, van, (b[..., 3] > 0) & (van[..., 3] > 0))
        return tint(o["block/bush"], c), "tinted " + ",".join(f"{x:.2f}" for x in c)
    if rel in FLASH:
        a = o[FLASH[rel]].copy()
        a[..., :3] = (a[..., :3] + (255 - a[..., :3].astype(float)) * .45).round()  # .45 by eye, beside heart_flash
        return a, FLASH[rel] + " lightened"
    if stem in WATER:  # our drawn water in Bedrock's shade: grey where the game tints it, blue where it does not
        art, van = o["block/" + WATER[stem]], j["block/" + WATER[stem]]
        n = min(b.shape[0] // b.shape[1], art.shape[0] // art.shape[1])
        if n < b.shape[0] // b.shape[1]:
            return None
        a = tint(art[:n * art.shape[1]], b[..., :3].reshape(-1, 3).mean(0) / van[..., :3].reshape(-1, 3).mean(0))
        a[..., 3] = int(np.median(b[..., 3]))
        return a, f"our water, {n} frames"
    m = re.fullmatch(r"blocks/glass_pane_top(?:_(.+))?", stem)
    if m:  # Java draws only the narrow edge, Bedrock wants the whole square covered: the edge, repeated
        c = {"silver": "light_gray"}.get(m[1], m[1])
        art = o[f"block/{c}_stained_glass_pane_top" if c else "block/glass_pane_top"]
        cols = np.flatnonzero((art[..., 3] > 0).mean(0) > .9)
        n = art.shape[1] // 8  # two vanilla pixels
        mid = (cols[0] + cols[-1] + 1) // 2 - n // 2
        return np.tile(art[:, mid:mid + n], (1, 8, 1)), "pane edge repeated"
    if stem.startswith("entity/shield_patterns/") and not stem.endswith("illager"):  # that one is a coloured picture
        a = b[..., 3].astype(int)
        src = min((r for r in j if r.startswith("entity/shield/") and r in o and j[r].shape == b.shape),
                  key=lambda r: np.abs(j[r][..., 3].astype(int) - a).mean())
        if np.abs(j[src][..., 3].astype(int) - a).mean() < 2.5:
            return o[src], src
    m = re.fullmatch(r"blocks/(.*?)chain([12])", stem)
    if m and m[1] in CHAINS:
        art = o["block/" + CHAINS[m[1]]]
        k = art.shape[1] // 16
        out = np.zeros_like(art)
        x = 3 if m[2] == "1" else 0  # chain1 is the Java strip's second column of links
        out[:, :3 * k] = art[:, x * k:(x + 3) * k]
        return out, f"links from column {x}"
    if rel in LEATHER:
        base, lay = o[LEATHER[rel]], o[LEATHER[rel] + "_overlay"]
        jl = j[LEATHER[rel] + "_overlay"][..., 3] > 0
        jb = (j[LEATHER[rel]][..., 3] > 0) & ~jl
        dye, fixed = int(np.median(b[jb][:, 3])), int(np.median(b[jl][:, 3]))
        out = base.copy()
        on, solid = lay[..., 3] > 127, base[..., 3] > 127
        out[on] = lay[on]
        out[..., 3] = np.where(on, fixed, np.where(solid, dye, 0))
        return out, f"dyed alpha {dye}, fixed alpha {fixed}"
    m = re.fullmatch(r"items/(potion_bottle(?:_splash|_lingering)?|tipped_arrow)(?:_(.+))?", stem)
    if m and rel not in SAME:
        base, lay = {"potion_bottle": ("item/potion", "item/potion_overlay"),
                     "potion_bottle_splash": ("item/splash_potion", "item/potion_overlay"),
                     "potion_bottle_lingering": ("item/lingering_potion", "item/potion_overlay"),
                     "tipped_arrow": ("item/tipped_arrow_base", "item/tipped_arrow_head")}[m[1]]
        # a few names carry another bottle's drawing (levitation is a splash bottle): believe the picture
        if m[1].startswith("potion"):
            base = min(("item/potion", "item/splash_potion", "item/lingering_potion"),
                       key=lambda q: ((j[q][..., 3] > 0) | (j[lay][..., 3] > 0) != (b[..., 3] > 0)).mean())
        liquid = (j[lay][..., 3] > 0) & (b[..., 3] > 0) & ~(j[base][..., 3] > 0)
        if liquid.any():
            c = tint_of(b, j[lay], liquid)
            return over(tint(o[lay], c), o[base]) if m[1].startswith("potion") else over(o[base], tint(o[lay], c)), \
                "liquid " + ",".join(f"{x:.2f}" for x in c)
    m = re.fullmatch(r"items/bundle_(?:(.+)_)?open", stem)
    if m:
        pre = f"item/{m[1]}_" if m[1] else "item/"
        if pre + "bundle_open_back" in o:
            return over(o[pre + "bundle_open_back"], o[pre + "bundle_open_front"]), "back + front"
    if re.fullmatch(r"items/light_block_\d+", stem):
        return o[f"item/light_{int(stem.rsplit('_', 1)[1]):02d}"], "our light item"
    if rel == "environment/moon_phases.png":
        moons = [o[f"environment/celestial/moon/{p}"] for p in MOON]
        # Mojang's phases sit on a dim blue halo in an opaque sheet; ours keep their own sky, on black
        rows = [np.concatenate(moons[i:i + 4], 1) for i in (0, 4)]
        a = np.concatenate(rows, 0)
        black = np.zeros_like(a)
        black[..., 3] = 255
        return over(black, a), "eight phases"
    if stem.startswith(("entity/villager2/professions/", "entity/zombie_villager2/professions/")):
        name = stem.rsplit("/", 1)[1]
        if name == "unskilled":
            return None
        who = "zombie_villager" if "zombie" in stem else "villager"
        src = f"entity/{who}/profession/" + {"stonemason": "mason"}.get(name, name)
        a = o[src].copy()
        k = a.shape[1] // 64
        clear = a[..., 3] < 128
        if S.jroute.get(src) == "hand":  # a whole character: nothing of the biome layer may show
            a[clear] = 0
            note = "character, biome layer hidden"
        else:  # Mojang's mask: black hides the biome layer, any colour lets it through
            under = up(b[..., :3], k)
            shut = up((b[..., 3:] == 0) & (b[..., :3].sum(2, keepdims=True) == 0), k)[..., 0]
            a[clear] = 0
            a[clear & ~shut, :3] = np.maximum(under, 1)[clear & ~shut]
            note = "Mojang's mask"
        a[~clear, 3] = 255
        return a, note
    if stem in ("entity/villager2/professions/unskilled", "entity/zombie_villager2/professions/unskilled"):
        return None
    if rel.startswith("entity/dragon/dragon."):
        return dragon(rel, b), "Java sheet + wing undersides"
    if rel in NETS:
        a, notes = nets(rel, b)
        return a, "; ".join(map(str, notes))
    if rel.startswith("entity/banner/banner_") and "base" not in stem:
        src, err = banner_alpha(rel)
        if err < .02:
            a = o[src].copy()
            a[..., :3][a[..., 3] == 0] = 255
            return a, src
    if rel == "entity/banner/banner.tga":
        return banner_sheet(b)
    return None


def banner_sheet(b):
    """All patterns on one 512 x 512 sheet, 64 px a cell: each cell is found by its shape."""
    k = 4
    pats = {r: S.bed[r] for r in S.bed if r.startswith("entity/banner/banner_")}
    out = up(b, k)
    n = 0
    for y in range(0, 512, 64):
        for x in range(0, 512, 64):
            cell = b[y:y + 64, x:x + 64]
            if not (cell[..., 3] > 0).any() or (y, x) == (0, 0):
                continue
            hit = min(pats, key=lambda r: ((pats[r][:42, :42, 3] > 0) != (cell[:42, :42, 3] > 0)).mean())
            if ((pats[hit][:42, :42, 3] > 0) != (cell[:42, :42, 3] > 0)).mean() > .02 or "base" in hit:
                continue
            src, err = banner_alpha(hit)
            if err >= .02:
                continue
            art = resize(S.ours[src], (64 * k, 64 * k))
            art = art[:42 * k, :42 * k].copy()
            art[:k][up(cell[:1, :42, 3:], k)[..., 0] == 0] = 0  # Java patterns also colour the flag's thin top edge
            art[..., :3][art[..., 3] == 0] = 255
            out[y * k:(y + 42) * k, x * k:(x + 42) * k] = art
            n += 1
    return out, f"{n} cells"


# ---------------------------------------------------------------- the other routes
def frames(rel, b):
    """A strip made of frames Java also has, one file each or in another order."""
    h, w = b.shape[:2]
    if h <= w or h % w:
        return None
    base = words_of(rel)
    c = clean(b)
    pick = []
    for i in range(h // w):
        f = c[i * w:(i + 1) * w]
        hits = S.frame.get(key(f))
        if not hits:
            if f[..., 3].any():
                return None
            pick.append(None)
            continue
        pick.append(min(hits, key=lambda t: (-len(base & words_of(t[0])), t[0], abs(t[1] - i))))
    size = max(S.ours[r].shape[1] for r, _ in filter(None, pick))
    out = []
    for p in pick:
        if p is None:
            out.append(np.zeros((size, size, 4), np.uint8))
            continue
        a = S.ours[p[0]]
        n = a.shape[1]
        out.append(resize(a[p[1] * n:(p[1] + 1) * n].copy(), (size, size)))
    return np.concatenate(out, 0), pick


def near(rel, b):
    """The Java picture this one was made from, if ours is drawn (hand or family) and few pixels differ."""
    cat = rel.split("/")[0]
    jc = JCAT.get(cat, cat)
    h, w = b.shape[:2]
    c = clean(b).astype(int)
    best = None
    for r, a in S.java.items():
        if r.split("/")[0] != jc or a.shape[1] != w or S.jroute.get(r) not in ("hand", "family"):
            continue
        g = clean(a[:h]).astype(int)
        y = c[:g.shape[0]]
        gap = ((g[..., 3] > 0) != (y[..., 3] > 0)).mean()
        vis = (g[..., 3] > 0) & (y[..., 3] > 0)
        if gap > .12 or not vis.any():
            continue
        d = float(np.abs(g[..., :3] - y[..., :3])[vis].mean()) + 60 * float(gap)
        kin = (words_of(rel) & words_of(r)) - COLOURS - {jc, "top", "bottom", "side", "front", "back"}
        if d > 3.5 and not kin:  # alike in colour only: wool is not a glass pane
            continue
        if best is None or d < best[0]:
            best = (d, r)
    return best


def patch(rel, b, src):
    """Our art for `src`, cut to Bedrock's height, with the pixels only Bedrock has filled from the filter."""
    j, o = S.java[src], S.ours[src]
    k = o.shape[1] // j.shape[1]
    h, w = b.shape[:2]
    if j.shape[0] < h:
        return None
    a = o[:h * k].copy()
    gap = (b[..., 3] > 0) & (j[:h, :, 3] == 0)
    if gap.any():
        f = filtered(rel, b, k)
        m = up(gap[..., None], k)[..., 0]
        a[m & (a[..., 3] < 128)] = f[m & (a[..., 3] < 128)]
    return a


def atlas(rel, b):
    """Java pictures found whole inside a Bedrock sheet. Paintings and piston faces are the point of it."""
    cats, k = {"painting/kz.png": (("painting/",), 8), "particle/particles.png": (("particle/",), 4),
               "entity/pistonarm/pistonArm.png": (("block/piston_top", "block/piston_side"), 8),
               "entity/pistonarm/pistonArmSticky.png": (("block/piston_top", "block/piston_side"), 8)}[rel]
    # every painting on kz.png gets replaced, so there is nothing to ink under them
    out = up(b, k) if rel.startswith("painting/") else filtered(rel, b, k)
    if rel.startswith("particle/"):  # the big glow is a gradient: ink hatching would show in every flash
        out[16 * k:48 * k, 32 * k:64 * k] = resize(b[16:48, 32:64].copy(), (32 * k, 32 * k), Image.BICUBIC)
    c = clean(b)
    taken = np.zeros(b.shape[:2], bool)
    n = []
    pics = sorted((r for r in S.java if r.startswith(cats) and r in S.ours), key=lambda r: (-S.java[r].size, r))
    for r in pics:
        a = clean(S.java[r])
        h, w = a.shape[:2]
        if h > c.shape[0] or w > c.shape[1] or (a[..., 3] > 0).sum() < 6:
            continue
        step = 16 if cats[0] == "painting/" else (4 if cats[0].startswith("block") else 8)
        for y in range(0, c.shape[0] - h + 1, step):
            for x in range(0, c.shape[1] - w + 1, step):
                if taken[y:y + h, x:x + w].any():
                    continue
                g = c[y:y + h, x:x + w].astype(int)
                vis = a[..., 3] > 0
                if ((g[..., 3] > 0) == vis).all() and np.abs(g - a)[vis].mean() < 3:
                    out[y * k:(y + h) * k, x * k:(x + w) * k] = resize(S.ours[r], (w * k, h * k))
                    taken[y:y + h, x:x + w] = True
                    n.append(r.rsplit("/", 1)[1])
    return out, n


# ---------------------------------------------------------------- scope
GAME_SCREENS = ("hud_screen", "inventory_screen", "crafting_screen", "chest_screen", "furnace_screen", "anvil_screen",
                "enchanting_screen", "brewing", "beacon", "horse", "stonecutter", "smithing", "cartography", "loom", "trade",
                "grindstone", "redstone", "mob_effect", "pocket_containers", "ui_template_buttons", "ui_template_toggles",
                "ui_template_dialogs", "ui_template_scroll", "ui_template_progress")


def ui_scope():
    """The interface images the play screens use. A picture may grow only if the game knows its logical size:
    with a nine-slice file the size is written there, without one it is stretched to its control. Images the
    screens cut up by pixel (uv, inline nine-slice) keep Mojang's file."""
    used, cut = defaultdict(set), set()

    def walk(o, f):
        if isinstance(o, dict):
            t = [re.sub(r"\.png$", "", v)[9:] for v in o.values() if isinstance(v, str) and v.startswith("textures/ui/")]
            for x in t:
                used[x].add(f)
            if any(k.split("|")[0].lstrip("$") in ("uv", "uv_size", "nineslice_size") for k in o):
                cut.update(t)
            for v in o.values():
                walk(v, f)
        elif isinstance(o, list):
            for v in o:
                walk(v, f)

    for n, t in S.uidefs.items():
        t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
        t = re.sub(r'(?m)(^|[\s,{\[\]}"\d])//.*$', r"\1", t)
        try:
            walk(json.loads(re.sub(r",(\s*[}\]])", r"\1", t)), n.rsplit("/", 1)[1])
        except ValueError:
            pass
    keep = set()
    for x, fs in used.items():
        if any(f.startswith(GAME_SCREENS) for f in fs) and x not in cut:
            nine = S.uijson.get(x)
            if nine is None or "base_size" in nine:
                keep.add(x)
    return keep, cut


def plan():
    """`rel` -> (route, source) for every Bedrock texture in scope."""
    play, cut = ui_scope()
    out = {}
    for rel, b in sorted(S.bed.items()):
        cat, stem = rel.split("/")[0], rel.rsplit(".", 1)[0]
        if cat not in SCALE or SKIP.match(rel):
            continue
        if rel.endswith(".png") and stem + ".tga" in S.bed:
            continue  # the game reads the .tga of the two
        hit = S.exact(rel, b)
        if cat == "ui":
            if stem in cut:
                continue
            if not hit and rel not in SAME and stem not in play and not re.match(
                    r"ui/(hotbar_\d|hunger_|armor_(empty|half)|freeze_heart|horse_heart|poison_heart|wither_heart|.*_effect$)", stem):
                continue
            if stem in S.uijson and "base_size" not in S.uijson[stem]:
                continue
        if not (b[..., 3] > 0).any() and rel != "blocks/grass_side_snowed.tga":
            continue  # an empty picture stays the game's own
        if hit and rel not in ("blocks/grass_side.tga", "blocks/grass_side_snowed.tga") and "/professions/" not in rel:
            out[rel] = ("copy", hit)
        elif rel in SAME:
            out[rel] = ("same", SAME[rel])
        elif rel in ("painting/kz.png", "particle/particles.png") or rel.startswith("entity/pistonarm/"):
            out[rel] = ("atlas", None)
        else:
            out[rel] = ("try", None)
    return out


def likeness(a, b):
    """How much of a small icon is still there after inking: correlation with Mojang's, on the icon's own grid."""
    s = np.array(Image.fromarray(a, "RGBA").resize(b.shape[1::-1], Image.BOX))
    x, y = ((p[..., :3].mean(2) * (p[..., 3] / 255.) + 90 * (1 - p[..., 3] / 255.)).ravel() for p in (s, b))
    return 1. if y.std() < 2 else float(np.corrcoef(x, y)[0, 1]) if x.std() > 1e-6 else 0.


def make(job):
    rel, (route, src) = job
    b = S.bed[rel]
    note = ""
    if route == "copy":
        a = OPS[src[1]](S.ours[src[0]])
        note = src[0] + ("" if src[1] == "id" else " " + src[1])
    elif route == "same":
        a, note = S.ours[src], src
    elif route == "atlas":
        a, n = atlas(rel, b)
        note = f"{len(n)} pasted: " + ",".join(sorted(n))
    else:
        got = special(rel, b)
        if got:
            route, (a, note) = "special", got
        elif (fr := frames(rel, b)) is not None:
            route, a, note = "frames", fr[0], f"{len(fr[1])} frames of " + str(Counter(p[0] for p in fr[1] if p).most_common(1)[0][0])
        else:
            n = near(rel, b) if b.shape[0] <= 1024 else None
            data = rel.endswith(".tga") and rel.startswith(("entity/", "models/")) and "/banner/" not in rel
            a = patch(rel, b, n[1]) if n and n[0] < 13 and not data else None
            if a is not None:
                route, note = "near", f"{n[1]} ({n[0]:.1f})"
            else:
                route = "filter"
                a = (filtered_data if data else filtered)(rel, b)
                if rel.startswith("ui/") and not rel.endswith("_effect.png"):
                    like = likeness(a, b)
                    if like < .95 or min(b.shape[:2]) < 9:
                        return rel, "kept", f"Mojang's file, ink costs detail ({like:.2f})"
    big = rel.startswith("entity/") and b.shape[0] * b.shape[1] >= 128 * 128 and "/banner" not in rel \
        and (route == "filter" or route == "copy" and S.jroute.get(src[0]) == "filter")
    if HALF.match(rel) or big:  # an inked sheet this large has no finer lines to lose
        a = np.array(Image.fromarray(np.ascontiguousarray(a), "RGBA").resize(
            (a.shape[1] // 2, a.shape[0] // 2), Image.NEAREST if rel.endswith(".tga") else Image.BOX))
        note += " half size"
    while a.shape[0] > MAX_SIDE:  # long animations: a phone's graphics chip may refuse a taller strip
        a = np.array(Image.fromarray(np.ascontiguousarray(a), "RGBA").resize((a.shape[1] // 2, a.shape[0] // 2), Image.BOX))
        note += " halved"
    p = PACK / "textures" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(np.ascontiguousarray(a), "RGBA")
    im.save(p, **({"optimize": True} if rel.endswith(".png") else {"compression": "tga_rle"}))
    return rel, route, note


# ---------------------------------------------------------------- the rest of the pack
def words():
    """Names: a Java key's old English text says which Bedrock keys carry the same words. Bedrock has no
    painting titles, so those stay behind."""
    bed = {}
    for line in S.lang.splitlines():
        line = line.split("\t")[0].rstrip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            bed[k] = v
    by = defaultdict(list)
    for k, v in bed.items():
        if re.match(r"(item|tile|entity)\.", k):
            by[v].append(k)
    out, left = {}, []
    for k, v in S.olang.items():
        old = S.jlang.get(k)
        if old is None or old == v:
            continue
        kind = k.split(".")[0]
        want = {"entity": ("entity.", "item.spawn_egg.entity."), "item": ("item.",), "block": ("tile.", "item.")}.get(kind, ())
        hits = [x for x in by.get(old, []) if x.startswith(want)] if want else []
        for x in hits:
            out[x] = v
        if not hits:
            left.append(k)
    return out, left


def colormaps():
    """gp.colormap's push toward a hotter green, on Bedrock's longer list of colour maps."""
    done = []
    with zipfile.ZipFile(SAMPLES) as z:
        for n in z.namelist():
            if not (n.startswith(TEXP + "colormap/") and n.endswith(".png")):
                continue
            rel = n[len(TEXP):]
            a = S.bed[rel]
            hit = next((r for r in ("colormap/grass", "colormap/foliage") if S.java[r].shape == a.shape
                        and (S.java[r] == a).all()), None)
            out = S.ours[hit] if hit else shift(a)
            p = PACK / "textures" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(out, "RGBA").save(p, optimize=True)
            done.append((rel, hit or "shifted"))
    return done


def shift(a):
    """The change our foliage map makes to vanilla's, as a colour lookup: each colour moves the way the
    nearest colour in vanilla's foliage and grass maps moved."""
    v = np.concatenate([S.java[f"colormap/{n}"][..., :3].reshape(-1, 3) for n in ("foliage", "grass")]).astype(np.int32)
    o = np.concatenate([S.ours[f"colormap/{n}"][..., :3].reshape(-1, 3) for n in ("foliage", "grass")]).astype(np.int32)
    u, i = np.unique(v, axis=0, return_index=True)
    move = o[i] - u
    cols, inv = np.unique(a[..., :3].reshape(-1, 3), axis=0, return_inverse=True)
    near_ = np.concatenate([((c[None] - u) ** 2).sum(1).argmin(keepdims=True) for c in cols.astype(np.int32)])
    new = (cols.astype(np.int32) + move[near_]).clip(0, 255).astype(np.uint8)
    out = a.copy()
    out[..., :3] = new[inv.ravel()].reshape(a.shape[:2] + (3,))
    return out


def finish(done):
    tex = PACK / "textures"
    # Mojang's texture-set files point at Mojang's pictures, and a set only ever reads its own pack, so each
    # picture that has one there gets one here
    for rel, *_ in done:
        stem = rel.rsplit(".", 1)[0]
        if stem in S.sets:
            (tex / f"{stem}.texture_set.json").write_text(json.dumps(
                {"format_version": "1.16.100", "minecraft:texture_set": {"color": stem.rsplit("/", 1)[1]}}) + "\n")
    listed = sorted("textures/" + str(p.relative_to(tex)).rsplit(".", 1)[0] for p in tex.rglob("*") if p.suffix in (".png", ".tga"))
    (tex / "texture_list.json").write_text(json.dumps(listed, indent=0) + "\n")

    lang, left = words()
    (PACK / "texts").mkdir(exist_ok=True)
    body = "".join(f"{k}={v}\n" for k, v in sorted(lang.items()))
    head = "pack.name=One Piece style\npack.description=Hand-drawn cartoon blocks, items and mobs. Unofficial fan pack.\n"
    for code in ("en_US", "en_GB"):
        (PACK / f"texts/{code}.lang").write_text(head + body, encoding="utf-8")
    (PACK / "texts/languages.json").write_text('["en_US", "en_GB"]\n')
    mine = [s for s in S.splash if s and s not in S.jsplash]
    (PACK / "splashes.json").write_text(json.dumps({"canMerge": True, "splashes": mine}, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    (PACK / "manifest.json").write_text(json.dumps({
        "format_version": 2,
        "header": {"name": "pack.name", "description": "pack.description", "uuid": UUIDS[0], "version": VERSION,
                   "min_engine_version": MIN_ENGINE},
        "modules": [{"type": "resources", "uuid": UUIDS[1], "version": VERSION}],
        "capabilities": ["pbr"]}, indent=2) + "\n")
    Image.fromarray(S.ours["item/enchanted_golden_apple"] if "item/enchanted_golden_apple" in S.ours
                    else S.ours["item/gomu_gomu_no_mi"], "RGBA").resize((256, 256), Image.LANCZOS).save(PACK / "pack_icon.png")
    return lang, left, mine


def write_zip():
    """Fixed dates and order, so the same art gives the same file."""
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(q for q in PACK.rglob("*") if q.is_file()):
            i = zipfile.ZipInfo(str(p.relative_to(PACK)), (2026, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            i.external_attr = 0o644 << 16
            z.writestr(i, p.read_bytes())


def main():
    global S, PACK, OUT, ROUTES
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="", help="build in this folder instead (pack, routes and .mcpack)")
    ap.add_argument("--only", default="", help="regex: build only these textures, no zip")
    a = ap.parse_args()
    if a.out:
        PACK, OUT, ROUTES = Path(a.out) / PACK.name, Path(a.out) / OUT.name, Path(a.out) / ROUTES.name
    t0 = time.time()
    S = Src()
    gone = [r for r in list(SAME.values()) + list(CARRIED.values()) if r not in S.ours]
    if gone:
        raise SystemExit(f"not in the Java pack: {gone}")
    jobs = plan()
    print(f"read {len(S.bed)} Bedrock, {len(S.java)} Java, {len(S.ours)} pack textures; {len(jobs)} in scope ({time.time() - t0:.0f}s)", flush=True)
    if a.only:
        jobs = {r: j for r, j in jobs.items() if re.search(a.only, r)}
    elif PACK.exists():
        shutil.rmtree(PACK)
    done = []
    order = sorted(jobs.items(), key=lambda kv: (kv[1][0] == "copy", -S.bed[kv[0]].size))  # slow ones first
    with multiprocessing.get_context("fork").Pool(op.pool_jobs(op.JOBS)) as pool:
        for r in pool.imap_unordered(make, order, chunksize=2):
            done.append(r)
    done.sort()
    kept = [d for d in done if d[1] == "kept"]
    # an icon's hover, pressed and numbered versions stay together: one kept keeps them all
    fam = lambda r: re.sub(r"(_?(hover|pressed|nohover|default|locked|light|dark|full|empty|small|large|pocket|compact|on|off|\d+))+$", "",
                           r.rsplit(".", 1)[0], flags=re.I)
    odd = {fam(d[0]) for d in kept}
    for d in done:
        if d[1] == "filter" and d[0].startswith("ui/") and fam(d[0]) in odd:
            (PACK / "textures" / d[0]).unlink()
            kept.append(d)
    gone = {d[0] for d in kept}
    done = [d for d in done if d[0] not in gone]
    print(f"{len(kept)} interface icons left as Mojang's:", ", ".join(sorted(d[0][3:-4] for d in kept)))
    print(Counter(r for _, r, _ in done), f"({time.time() - t0:.0f}s)", flush=True)
    if a.only:
        for d in done:
            print(*d)
        return
    maps = colormaps()
    done += [(r, "colormap", n) for r, n in maps]
    lang, left, mine = finish(done)
    ROUTES.write_text(json.dumps({r: [k, n] for r, k, n in sorted(done)}, indent=0) + "\n")
    write_zip()
    print(f"{len(lang)} names ({len(left)} Java-only, {sum(k.startswith('painting.') for k in left)} of them painting titles), "
          f"{len(mine)} splashes; {OUT.name} {OUT.stat().st_size / 1e6:.1f} MB, sha1 {hashlib.sha1(OUT.read_bytes()).hexdigest()} "
          f"({time.time() - t0:.0f}s)")
    print("Java-only names:", [k for k in left if not k.startswith("painting.")])


if __name__ == "__main__":
    main()
