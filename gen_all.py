"""
gen_all.py -- name -> material resolution + batch rendering for the pack.

Every vanilla block texture name in vanilla_block_assets.txt is run through
lookup(); a hit returns (renderer, palette), a miss is reported. Nothing here
invents new file names: we only ever write files Minecraft already asks for.
"""

import json
import os
import random
import re
import time

import numpy as np
from PIL import Image

import mat_core as MC
import mat_organic as MO
import mat_soft as MS
import mat_extra as MX
import mat_sprite as MSP
import reg_palettes as P
import gen_grass as GG


def _grass_top(size, rng, pal):
    return GG.make_top(size, rng)


def _grass_side(size, rng, pal):
    return GG.make_side(size, rng)


def _grass_bottom(size, rng, pal):
    return GG.make_bottom(size, rng)


def _dirt(size, rng, pal):
    return GG.make_dirt(size, rng)
from mcgen import hsl, shade

# --- animated sprite sets -------------------------------------------------
# name -> strip config; ANIMATED drives the .png.mcmeta written next to it.
FIRE_SET = {
    "fire_0": {"src": "fire_0", "frames": 16},
    "fire_1": {"src": "fire_1", "frames": 16},
    "soul_fire_0": {"src": "soul_fire_0", "frames": 16, "soul": True},
    "soul_fire_1": {"src": "soul_fire_1", "frames": 16, "soul": True},
    "campfire_fire": {"src": "campfire_fire", "frames": 8, "campfire": True},
    "soul_campfire_fire": {"src": "soul_campfire_fire", "frames": 8, "campfire": True,
                           "soul": True},
}
# frametime 2 everywhere: vanilla fire runs 32 frames at frametime 1 (1.6 s loop) and
# campfire 8 frames at frametime 2; at 16 frames, frametime 2 keeps the same loop speed.
ANIMATED = {n: {"frames": p["frames"], "frametime": 2} for n, p in FIRE_SET.items()}


def _guided(name):
    """Renderer wrapper: the vanilla art to follow is picked by texture name."""
    def go(size, rng, pal):
        return MSP.guided_sprite(size, rng, pal, name)
    return go


def _leafy(name):
    """Renderer wrapper for the true vines: drawn as stems and leaves."""
    def go(size, rng, pal):
        return MSP.leafy_sprite(size, rng, name)
    return go

SIZE = 256
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pack",
                   "assets", "minecraft", "textures", "block")
LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vanilla_block_assets.txt")

COLORS16 = list(P.COLORS)


def pal_solid(base, h, s, l):
    """Copy a material palette and recolour it to a solid hue."""
    q = dict(base)
    q["ramp"] = P.solid(h, s, l)
    q["fleck"] = P.R((0, h, s * 1.05, max(0, l - .16)), (1, h, s * .9, min(1, l + .12)))
    return q


def lookup(name):
    """Return (renderer, palette, note) or None if we have no recipe yet."""
    n = name
    if n in FIRE_SET:                      # animated flame strips, before anything else
        return MSP.flame_strip, FIRE_SET[n], "fire"

    # ---- colour families (16 variants each) -----------------------------
    m = re.fullmatch(r"([a-z_]+?)_(wool|candle|candle_lit|concrete|concrete_powder|"
                      r"terracotta|glazed_terracotta|shulker_box|stained_glass|"
                      r"stained_glass_pane_top)", n)
    if m and m.group(1) in P.COLORS:
        c = P.COLORS[m.group(1)]
        kind = m.group(2)
        if kind == "wool":
            return MS.fabric, pal_solid({"ramp": P.solid(*c), "fleck": P.solid(*c)}, *c), "wool"
        if kind in ("candle", "candle_lit"):
            return MX.candle, {"wax": (c[0], c[1] * .7, min(1, c[2] + .25)),
                               "lit": kind == "candle_lit", "flame": (.10, .85, .60)}, "candle"
        if kind == "concrete":
            # a concrete block is a flat mass of saturated dye (orange_concrete
            # reads 224/97/1 in vanilla); the dye table's saturation is set for
            # wool and reads muted on a solid face
            cc = (c[0], min(1, c[1] * 1.25), c[2])
            return MS.concrete, pal_solid({"ramp": P.solid(*cc), "fleck": P.solid(*cc)}, *cc), "concrete"
        if kind == "concrete_powder":
            return MS.concrete, pal_solid({"ramp": P.solid(*c), "fleck": P.solid(*c)}, *c), "powder"
        if kind in ("terracotta", "glazed_terracotta"):
            q = pal_solid(P.MASONRY["bricks"], *c)
            q.update({"rows": 1, "per_row": 1, "mortar": P.solid(*[v * .8 for v in c])})
            return MC.bricks, q, "terracotta"
        if kind == "shulker_box":
            return MS.fabric, pal_solid({"ramp": P.solid(*c), "fleck": P.solid(*c)}, *c), "shulker"
        return MS.glass, {"tint": c, "alpha": 110}, "stained_glass"

    # ---- beds (26.3 split them per colour, part and orientation) ---------
    m = re.fullmatch(r"(?:([a-z_]+?)_)?bed_(foot|head)_(east|south|west|north|up|down)", n)
    if m and (m.group(1) is None or m.group(1) in P.COLORS):
        c = P.COLORS[m.group(1)] if m.group(1) else (.99, .50, .45)
        rot = {"up": 0, "north": 0, "east": 1, "right": 1, "down": 2,
               "south": 2, "west": 3, "left": 3}[m.group(3)]
        return MX.bed, {"color": c, "part": m.group(2), "rot": rot}, "bed"
    if n == "straw_bed":
        return MX.bed, {"color": (.125, .55, .52), "part": "head", "rot": 0, "n": .17}, "bed"
    if n == "bed_down":
        return MX.bed, {"color": (.99, .50, .45), "part": "foot", "rot": 2}, "bed"
    if n == "straw_bed_particle":
        return MX.plant, {"ramp": P.R((0, .11, .38, .26), (.5, .12, .34, .42),
                                      (1, .13, .30, .56)), "stems": 14, "leafy": .95}, "grass"

    # ---- ores -----------------------------------------------------------
    m = re.fullmatch(r"(?:(deepslate|nether)_(.+)|(.+))_ore", n)
    if m:
        if m.group(2):
            host = "netherrack" if m.group(1) == "nether" else "deepslate"
            min_ = ("nether_gold" if m.group(2) == "gold" else m.group(2))
        else:
            host, min_ = "stone", m.group(3)
        if min_ in P.MINERAL and host in P.HOST:
            return MS.ore, {"host": P.HOST[host], "ramp": P.MINERAL[min_],
                            "veins": 7, "shine": .4}, "ore"
        return None
    if n == "ancient_debris_side":
        return MC.rock, P.STONE["netherrack"], "debris"
    if n == "ancient_debris_top":
        return MC.rock, P.STONE["netherrack"], "debris"
    if n == "nether_quartz_ore":
        return MS.ore, {"host": P.HOST["netherrack"], "ramp": P.MINERAL["quartz"], "veins": 8}, "ore"

    # ---- wood families --------------------------------------------------
    m = re.fullmatch(r"(orange|red|yellow)_([a-z_]+?)_leaves", n)
    if m and m.group(2) in P.WOOD:                        # autumn-colour leaf variants
        t = {"orange": (.075, .55, .42), "red": (.99, .50, .34),
             "yellow": (.13, .58, .48)}[m.group(1)]
        return MS.leaves, {"ramp": P.R((0, t[0], t[1], t[2] * .42),
                                       (.5, t[0], t[1] * .9, t[2] * .72),
                                       (1, t[0], t[1] * .8, t[2])), "n": .006}, "leaves"
    for sp in P.WOOD:
        if n == f"{sp}_planks":
            return MS.planks, dict(P.WOOD[sp], rows=4), "planks"
        if n == f"{sp}_shelf":
            return MO.bookshelf, {"wood": dict(P.WOOD[sp], rows=2),
                                  "books": _books(sp)}, "bookshelf"
        if n == f"{sp}_sign" or n == f"{sp}_hanging_sign":
            return MX.sign, {"wood": dict(P.WOOD[sp], rows=2),
                             "hang": n.endswith("hanging_sign")}, "sign"
        if n == f"{sp}_log":
            return MS.log_side, P.WOOD[sp], "bark"
        if n == f"{sp}_log_top":
            return MS.log_top, P.WOOD[sp], "endgrain"
        if n == f"stripped_{sp}_log":
            return MS.planks, dict(P.WOOD[sp], rows=6), "stripped"
        if n == f"stripped_{sp}_log_top":
            return MS.log_top, P.WOOD[sp], "endgrain"
        if n == f"{sp}_leaves":
            return MS.leaves, {"ramp": LEAF[sp]}, "leaves"
    if n in ("crimson_stem", "warped_stem"):
        return MS.log_side, P.WOOD[n.split("_")[0]], "bark"
    if n in ("stripped_crimson_stem", "stripped_warped_stem"):
        return MS.planks, dict(P.WOOD[n.split("_")[1]], rows=6), "stripped"
    if n in ("stripped_crimson_stem_top", "stripped_warped_stem_top"):
        return MS.log_top, P.WOOD[n.split("_")[1]], "endgrain"
    if n in ("crimson_stem_top", "warped_stem_top"):
        return MS.log_top, P.WOOD[n.split("_")[0]], "endgrain"
    if n == "bamboo_block":
        return MS.log_side, P.WOOD["bamboo"], "bark"
    if n in ("bamboo_block_top", "stripped_bamboo_block_top"):
        return MS.log_top, P.WOOD["bamboo"], "endgrain"
    if n == "stripped_bamboo_block":
        return MS.planks, dict(P.WOOD["bamboo"], rows=6), "stripped"
    if n == "bamboo_mosaic":
        return MS.planks, dict(P.WOOD["bamboo"], rows=8), "mosaic"

    # ---- stone / mineral solids -----------------------------------------
    STONE_MAP = [
        (r"stone$|stone_slab_side|stone_slab_top", "stone"),
        (r"^(smooth_stone|stonebrick)", "stone"),
        (r"^polished_granite$|^granite$", "granite"),
        (r"^polished_diorite$|^diorite$", "diorite"),
        (r"^polished_andesite$|^andesite$", "andesite"),
        (r"^deepslate(_top)?$", "deepslate"),
        (r"^chiseled_deepslate$|^polished_deepslate$|^reinforced_deepslate", "deepslate"),
        (r"^tuff$|^chiseled_tuff(_top)?$|^polished_tuff$|^chiseled_tuff_bricks(_top)?$", "tuff"),
        (r"^calcite$", "calcite"),
        (r"^dripstone_block$", "dripstone"),
        (r"^basalt(_side|_top)?$|^polished_basalt(_side|_top)?$|^smooth_basalt$", "basalt"),
        (r"^blackstone(_top)?$|^polished_blackstone$|^gilded_blackstone$", "blackstone"),
        (r"^end_stone(_bricks)?$", "end_stone"),
        (r"^obsidian$|^crying_obsidian$", "obsidian"),
        (r"^bedrock$", "stone"),
        (r"^quartz_block(_side|_top|_bottom)?$|^chiseled_quartz_block(_top)?$", "quartz_block"),
        (r"^quartz_pillar(_top|_side)?$", "quartz_block"),
        (r"^amethyst_block$|^budding_amethyst$|^amethyst_cluster$|^large_amethyst_bud$|"
         r"^medium_amethyst_bud$|^small_amethyst_bud$", "amethyst"),
        (r"^purpur_block$|^purpur_pillar(_top|_side)?$", "end_stone"),
        (r"^prismarine$", "prismarine"),
        (r"^dark_prismarine$", "dark_prismarine"),
        (r"^netherrack$|^red_netherrack$", "netherrack"),
        (r"^sculk$|^sculk_vein$|^sculk_catalyst|^sculk_shrieker|^sculk_sensor", "sculk_stone"),
    ]
    for pat, key in STONE_MAP:
        if re.fullmatch(pat, n):
            pal = dict(P.STONE[key])
            if n.startswith("polished_") or n.startswith("smooth_"):
                pal["cracks"] = max(1, pal.get("cracks", 8) // 3)
                pal["grain"] = 1.4
            if n.startswith("chiseled_"):
                pal["cracks"] = max(1, pal.get("cracks", 8) // 2)
            return MC.rock, pal, "rock"

    # ---- 26.3 mineral families: cinnabar & sulfur ------------------------
    CINNABAR = {"ramp": P.R((0, .99, .52, .20), (.5, .99, .60, .32), (1, .01, .66, .46)),
                "fleck": P.R((0, .99, .58, .12), (1, .02, .70, .56)), "cracks": 10}
    SULFUR = {"ramp": P.R((0, .13, .58, .30), (.5, .14, .68, .46), (1, .15, .74, .62)),
              "fleck": P.R((0, .12, .68, .20), (1, .16, .78, .74)), "cracks": 8}
    if n in ("cinnabar", "sulfur"):
        return MC.rock, (CINNABAR if n == "cinnabar" else SULFUR), "rock"
    if n in ("polished_cinnabar", "polished_sulfur"):
        q = dict(CINNABAR if n.endswith("cinnabar") else SULFUR)
        q["vein"] = (.10, .40, .55)
        q["cracks"] = 3
        return MC.polished, q, "polished"
    if n in ("cinnabar_bricks", "sulfur_bricks", "chiseled_cinnabar", "chiseled_sulfur"):
        q = dict(CINNABAR if "cinnabar" in n else SULFUR)
        q["mortar"] = P.R((0, .10, .10, .18), (1, .10, .08, .28))
        q["rows"], q["per_row"] = (2, 1) if n.startswith("chiseled") else (4, 2)
        q["cracks"] = 5
        return MC.bricks, q, "bricks"
    if n == "potent_sulfur":
        return MO.cellular, {"ramp": P.R((0, .13, .70, .34), (.5, .14, .80, .54),
                                         (1, .16, .88, .74)), "n": .004}, "cell"
    if re.fullmatch(r"sulfur_spike_(up|down)_(base|middle|frustum|tip|tip_merge)", n):
        # spikes are non-cube sprites: one fluted column, lit on one edge
        return MX.bars, {"ramp": SULFUR["ramp"], "n": 1, "w": .40,
                         "rungs": [.12] if "tip" in n else []}, "spike"

    # ---- masonry --------------------------------------------------------
    for key, pal in P.MASONRY.items():
        if n == key or n == "cracked_" + key:
            q = dict(pal)
            if n.startswith("cracked_"):
                q["cracks"] = 14
            return MC.bricks, q, "bricks"
    if n == "chiseled_nether_bricks":
        return MC.bricks, dict(P.MASONRY["nether_bricks"], per_row=1, rows=2), "bricks"
    if n == "chiseled_stone_bricks":
        return MC.bricks, dict(P.MASONRY["stone_bricks"], per_row=1, rows=2), "bricks"
    if n == "chiseled_red_sandstone" or n == "chiseled_sandstone":
        return MC.sedimentary, P.SEDIMENT["red_sand" if "red" in n else "sand"], "sed"
    if n == "chiseled_polished_blackstone":
        return MC.polished, P.STONE["blackstone"], "polished"

    # ---- cobble ---------------------------------------------------------
    for key, pal in P.COBBLE.items():
        if n == key:
            return MC.cobble, pal, "cobble"
    if n == "mossy_cobblestone":
        return MC.cobble, dict(P.COBBLE["cobblestone"], moss_w=.55), "mossy"
    if n == "mossy_stone_bricks":
        return MC.bricks, dict(P.MASONRY["stone_bricks"], moss_w=.5), "mossy"

    # ---- grass & dirt: the hand-tuned recipe owns these ------------------
    if n == "grass_block_top":
        return _grass_top, {}, "grass"
    if n in ("grass_block_side", "grass_block_side_overlay", "grass_block_front"):
        return _grass_side, {}, "grass"
    if n == "grass_block_bottom":
        return _grass_bottom, {}, "grass"
    if n == "grass_block_snow":
        return MC.sedimentary, P.SEDIMENT["snow"], "sed"
    if n == "dirt":
        return _dirt, {}, "grass"

    # ---- sedimentary ----------------------------------------------------
    if n == "gravel":
        return MC.cobble, P.SEDIMENT["gravel"], "gravel"
    for key, pal in P.SEDIMENT.items():
        if n == key or n in (f"{key}_side", f"{key}_top", f"{key}_bottom"):
            if key in ("snow", "powder_snow"):    # vanilla snow is nearly white
                pal = _ramp_lift(pal, .24, .5)
            return MC.sedimentary, pal, "sediment"
    for base in ("sandstone", "red_sandstone"):
        if n in (base, f"{base}_top", f"{base}_bottom", f"cut_{base}"):
            return MC.sedimentary, P.SEDIMENT["red_sand" if base == "red_sandstone" else "sand"], "sed"
    if n in ("farmland", "farmland_moist", "dirt_path_side", "dirt_path_top"):
        return MC.sedimentary, P.SEDIMENT["farmland"], "sediment"

    # ---- granular extras -------------------------------------------------
    if n in ("bone_block_side", "bone_block_top"):
        return MC.sedimentary, {"ramp": P.R((0, .11, .12, .74), (.5, .11, .10, .84), (1, .10, .08, .92)),
                               "fleck": P.R((0, .11, .14, .6), (1, .10, .10, .98)), "n": .04}, "bone"

    # ---- metals ----------------------------------------------------------
    # redstone_block and gold_block are pure saturated colour in vanilla
    # (176/25/5 and 246/208/62); the shared metal ramps are too grey for the
    # gain in match_vanilla to close.
    if n == "redstone_block":
        return MS.metal, {"ramp": P.R((0, .99, .85, .22), (.5, .99, .82, .36), (1, .0, .78, .50))}, "metal"
    if n == "gold_block":
        return MS.metal, {"ramp": P.R((0, .115, .80, .42), (.5, .125, .78, .60), (1, .135, .74, .78))}, "metal"
    for key, ramp in P.METAL.items():
        if n == key or n == f"{key}_block":
            return MS.metal, {"ramp": ramp}, "metal"
    for stage in ("", "exposed_", "weathered_", "oxidized_"):
        base = f"{stage}copper"
        if n in (base, f"cut_{base}", f"chiseled_{base}", f"{base}_block"):
            return MS.metal, {"ramp": P.METAL[base]}, "metal"

    # ---- ice -------------------------------------------------------------
    # Vanilla ice is a deep saturated blue whose blue channel runs to 254; the
    # first ramps were pale blue-grey and match_vanilla cannot lift a pale blue
    # into that (its gain stops at 3 and the channel clips at 255 first).
    if n == "ice":
        return MS.ice, {"ramp": P.R((0, .58, .50, .68), (.5, .57, .46, .82), (1, .56, .40, .98)),
                        "cracks": 14, "alpha": 225}, "ice"
    if n == "packed_ice":
        return MS.ice, {"ramp": P.R((0, .55, .22, .66), (.5, .54, .18, .80), (1, .53, .14, .92)),
                        "cracks": 22, "alpha": 250}, "ice"
    if n == "blue_ice":
        return MS.ice, {"ramp": P.R((0, .60, .62, .54), (.5, .59, .58, .68), (1, .58, .52, .84)),
                        "cracks": 26, "alpha": 255}, "ice"
    m = re.fullmatch(r"frosted_ice_(\d)", n)
    if m:
        return MS.ice, {"ramp": P.R((0, .57, .42, .64), (.5, .56, .38, .78), (1, .55, .34, .92)),
                        "cracks": 8 + 8 * int(m.group(1)), "alpha": 235}, "ice"

    # ---- glass -----------------------------------------------------------
    if n == "glass":
        return MS.glass, {"tint": (.55, .04, .82), "alpha": 22}, "glass"
    if n == "tinted_glass":
        return MS.glass, {"tint": (.72, .12, .18), "alpha": 150, "frame_a": 210}, "glass"
    if n == "glass_pane_top":
        return MS.glass, {"tint": (.55, .04, .82), "alpha": 22}, "glass"

    # ---- organic / grown --------------------------------------------------
    if n in ("moss_block", "pale_moss_block", "pale_moss_carpet"):
        return MO.velvet, {"ramp": P.R((0, .30, .34, .12), (.5, .32, .30, .24), (1, .34, .26, .36))}, "velvet"
    if n == "hay_block_side" or n == "hay_block_top":
        # vanilla hay is a saturated yellow: its blue channel sits at 12-38
        return MO.straw, {"ramp": P.R((0, .115, .80, .34), (.5, .12, .72, .48), (1, .125, .65, .62))}, "straw"
    if n in ("sponge", "wet_sponge"):
        return MO.porous, {"ramp": P.R((0, .14, .42, .40), (.5, .15, .38, .54), (1, .16, .34, .66))}, "porous"
    if n == "slime_block":
        return MO.cellular, {"ramp": P.R((0, .28, .40, .38), (.5, .29, .36, .52), (1, .30, .30, .66)),
                             "alpha": 190}, "cellular"
    if n in ("honey_block_side", "honey_block_top", "honey_block_bottom"):
        return MO.cellular, {"ramp": P.R((0, .09, .55, .38), (.5, .10, .50, .52), (1, .11, .44, .66)),
                             "alpha": 215}, "cellular"
    if n in ("nether_wart_block", "warped_wart_block"):
        # nether wart is a near-black red (vanilla mean 115/3/2); the old ramp
        # read purple because its saturation was too low to survive the shading
        hue = .99 if n == "nether_wart_block" else .47
        sat = .85 if n == "nether_wart_block" else .45
        return MO.cellular, {"ramp": P.R((0, hue, sat, .10), (.5, hue, sat * .95, .18),
                                         (1, hue, sat * .9, .26)),
                             "alpha": 255, "cells": .0016, "r": (6, 16)}, "cellular"
    if n == "netherrack":
        return MO.fleshy, P.STONE["netherrack"], "fleshy"
    if n == "magma":
        return MO.fleshy, {"ramp": P.R((0, .06, .55, .16), (.5, .05, .50, .30), (1, .04, .45, .50))}, "fleshy"
    if n in ("crimson_nylium", "warped_nylium", "crimson_nylium_side", "warped_nylium_side"):
        sp = "crimson" if "crimson" in n else "warped"
        return MO.coral, {"base": P.SEDIMENT["soul_soil"], "ramp": P.WOOD[sp]["ramp"],
                          "nubs": .0022}, "nylium"
    if n in ("mycelium_top", "mycelium_side", "podzol_top", "podzol_side"):
        base = P.SEDIMENT["dirt"] if n.startswith("mycelium") else P.SEDIMENT["coarse_dirt"]
        ramp = (P.R((0, .12, .18, .55), (.5, .13, .15, .70), (1, .14, .12, .82))
                if n.startswith("mycelium") else P.R((0, .09, .30, .30), (.5, .10, .26, .42), (1, .11, .22, .54)))
        return MO.fungal, {"base": base, "ramp": ramp}, "fungal"
    if n in ("pumpkin_side", "carved_pumpkin", "jack_o_lantern", "melon_side"):
        return MO.rind_side, {"ramp": (P.R((0, .08, .55, .34), (.5, .09, .50, .46), (1, .10, .44, .58))
                                       if "melon" not in n else
                                       P.R((0, .28, .40, .30), (.5, .10, .50, .44), (1, .28, .36, .52))),
                              "bands": 4}, "rind"
    if n in ("pumpkin_top", "melon_top"):
        return MO.rind_top, {"ramp": (P.R((0, .08, .55, .34), (.5, .09, .50, .46), (1, .10, .44, .58))
                                      if "melon" not in n else
                                      P.R((0, .28, .40, .30), (.5, .10, .50, .44), (1, .28, .36, .52))),
                             "stem": (.09, .30, .30)}, "rind"

    # ---- wood furniture / composites -------------------------------------
    if n == "bookshelf" or n in ("chiseled_bookshelf_side", "chiseled_bookshelf_top",
                                 "chiseled_bookshelf_empty", "chiseled_bookshelf_occupied"):
        return MO.bookshelf, {"wood": dict(P.WOOD["oak"], rows=2),
                              "books": [(.02, .34, .30), (.60, .28, .30), (.11, .34, .40),
                                        (.30, .28, .26), (.75, .24, .30), (.16, .38, .44)]}, "bookshelf"
    if n.startswith("crafting_table"):
        return MO.banded_tech, {"base_fn": MS.planks, "base": dict(P.WOOD["oak"], rows=4),
                                "bands": [], "panels": [((0, .0, 1, .12), (.07, .30, .22))]}, "tech"
    if n == "tnt_side":
        return MO.banded_tech, {"base_fn": MS.planks, "base": dict(P.WOOD["oak"], rows=3),
                                "bands": [(.28, .42, (.0, .62, .30)), (.58, .72, (.60, .02, .12))],
                                "panels": []}, "tech"
    if n == "tnt_top" or n == "tnt_bottom":
        return MC.sedimentary, {"ramp": P.R((0, .0, .55, .28), (.5, .01, .50, .40), (1, .02, .44, .52)),
                                "fleck": P.R((0, .0, .58, .18), (1, .02, .50, .60)), "n": .05}, "tech"

    # ---- wood parts: doors, trapdoors, fences, saplings ------------------
    sp = _species(n)
    if sp:
        rest = n[len(sp) + 1:]
        wood = P.WOOD[sp]
        if rest in ("door_bottom", "door_top", "trapdoor"):
            holes = {"door_bottom": [], "door_top": [(.32, .30, .68, .62)],
                     "trapdoor": [(.24, .24, .76, .76)]}[rest]
            panels = {"door_bottom": [(.14, .16, .86, .52)], "door_top": [],
                      "trapdoor": []}[rest]
            return MX.panel, {"wood": dict(wood, rows=3), "holes": holes, "panels": panels}, "door"
        if rest in ("fence", "fence_gate", "fence_particle", "fence_gate_particle"):
            return MX.bars, {"ramp": wood["ramp"], "n": 2, "w": .11, "rungs": [.28, .62]}, "fence"
        if rest == "sapling":
            return MX.plant, {"ramp": LEAF.get(sp, LEAF["oak"]), "stems": 5, "leafy": .85,
                              "heads": 0}, "sapling"
        if rest in ("roots", "roots_pot", "fungus"):
            hue = (.97, .30, .35) if sp == "crimson" else (.47, .30, .35)
            return MX.plant, {"ramp": P.R((0, hue[0], hue[1], .18), (.5, hue[0], hue[1], .32),
                                          (1, hue[0], hue[1], .46)),
                              "stems": 9, "leafy": .9, "heads": 0}, "roots"
        if rest in ("large_leaves", "small_leaves", "singleleaf", "leaves"):
            return MS.leaves, {"ramp": LEAF.get(sp, LEAF["oak"]), "n": .006}, "leaves"
        if rest == "propagule" or rest == "propagule_hanging":
            return MX.plant, {"ramp": LEAF.get(sp, LEAF["oak"]), "stems": 3, "leafy": .9,
                              "heads": 0}, "propagule"

    # ---- rails -----------------------------------------------------------
    if re.fullmatch(r"(rail|rail_corner|activator_rail|activator_rail_on|detector_rail|"
                    r"detector_rail_on|powered_rail|powered_rail_on)", n):
        lit = (.10, .85, .55) if n.endswith("_on") else None
        return MX.rail, {"metal": "gold" if "powered" in n else "iron", "lit": lit,
                         "ties": 5 if "corner" not in n else 3}, "rail"

    # ---- fluids ----------------------------------------------------------
    if n in ("water_still", "water_flow", "water_overlay"):
        return MX.fluid, {"ramp": P.R((0, .56, .55, .28), (.5, .55, .50, .42), (1, .54, .45, .56)),
                          "alpha": 175, "ripples": 4, "rip_amp": .14}, "water"
    if n in ("lava_still", "lava_flow"):
        return MX.fluid, {"ramp": P.R((0, .06, .80, .28), (.5, .08, .78, .44), (1, .10, .72, .60)),
                          "crust": True, "cracks": 14, "glow": (.06, .90, .55), "alpha": 255}, "lava"

    # ---- candles ---------------------------------------------------------
    m = re.fullmatch(r"([a-z_]+?)_(candle|candle_lit)", n)
    if m and m.group(1) in P.COLORS:
        c = P.COLORS[m.group(1)]
        return MX.candle, {"wax": (c[0], c[1] * .7, min(1, c[2] + .25)),
                           "lit": n.endswith("_lit"), "flame": (.10, .85, .60)}, "candle"

    # ---- bars, grates, ladders, chains -----------------------------------
    if n == "iron_bars" or n == "iron_trapdoor" or n.endswith("_grate") or n.endswith("_bars"):
        base = "iron" if n in ("iron_bars", "iron_trapdoor") else _copper_key(n)
        return MX.bars, {"ramp": P.METAL[base], "n": 3, "w": .07, "rungs": [.5]}, "bars"
    if n in ("chain", "iron_chain", "copper_chain") or n.endswith("_chain"):
        base = "iron" if "iron" in n else ("copper" if "copper" in n else "iron")
        return MX.bars, {"ramp": P.METAL[base], "n": 1, "w": .11, "rungs": [.22, .78]}, "chain"
    if n.startswith("ladder") or n.startswith("scaffolding"):
        return MX.bars, {"ramp": P.WOOD["bamboo" if n.startswith("scaffolding") else "oak"]["ramp"],
                         "n": 2, "w": .10, "rungs": [.12, .37, .62, .87]}, "ladder"
    if n == "cobweb":
        return MX.web, {"thread": (.60, .05, .88)}, "web"

    # ---- eggs ------------------------------------------------------------
    if n.startswith("turtle_egg") or n.startswith("sniffer_egg") or n == "frogspawn" \
            or n == "dragon_egg":
        shell = ((.10, .12, .82) if n.startswith("turtle_egg") else
                 (.11, .22, .62) if n.startswith("sniffer_egg") else
                 (.35, .30, .45) if n == "frogspawn" else (.75, .30, .18))
        cracked = (1 if "slightly" in n else 3 if "very" in n else 0)
        return MX.egg, {"shell": shell, "cracks": cracked, "speckle": .006}, "egg"

    # ---- shelf mushrooms (26.3) ------------------------------------------
    if n.startswith("shelf_mushroom"):
        return MX.plant, {"ramp": P.R((0, .095, .14, .44), (.5, .10, .12, .60),
                                      (1, .11, .10, .74)),
                          "stems": 4, "leafy": .4, "heads": 3, "head": (.07, .45, .40)}, "crop"

    # ---- crops -----------------------------------------------------------
    m = re.fullmatch(r"([a-z_]+?)_stage(\d)", n)
    if m:
        stage = int(m.group(2))
        crop = m.group(1)
        green = P.R((0, .26, .34, .16), (.5, .30, .30, .30), (1, .36, .26, .48))
        head = {"wheat": (.12, .60, .55), "carrots": (.07, .60, .45), "potatoes": (.11, .35, .50),
                "beetroots": (.95, .50, .35), "sweet_berry_bush": (.98, .50, .30),
                "torchflower_crop": (.02, .70, .50), "pitcher_crop": (.55, .50, .45),
                "cocoa": (.08, .40, .30), "nether_wart": (.95, .55, .30),
                "bamboo": (.13, .40, .45)}.get(crop, (.12, .55, .50))
        maxs = {"wheat": 7, "carrots": 3, "potatoes": 3, "beetroots": 3, "cocoa": 2,
                "sweet_berry_bush": 3, "torchflower_crop": 1, "nether_wart": 2}.get(crop, 4)
        ripe = stage >= maxs
        return MX.plant, {"ramp": green, "stems": 4 + stage * 2, "leafy": .8,
                          "heads": (4 if ripe else 0), "head": head}, "crop"
    if n in ("pitcher_crop_top", "pitcher_crop_bottom", "pitcher_crop_side",
             "pitcher_crop_top_stage_3", "pitcher_crop_top_stage_4"):
        return MX.plant, {"ramp": P.R((0, .28, .32, .18), (.5, .32, .28, .32), (1, .36, .24, .46)),
                          "stems": 8, "leafy": .9, "heads": 2, "head": (.55, .50, .45)}, "crop"

    # ---- flora sprites ---------------------------------------------------
    if n in FLOWERS:
        return MX.plant, {"ramp": P.R((0, .28, .34, .16), (.5, .32, .30, .30), (1, .36, .26, .46)),
                          "stems": 6, "leafy": .8, "heads": 3, "head": FLOWERS[n]}, "flower"
    if n in GRASSY:
        return MX.plant, {"ramp": GRASSY[n], "stems": 12, "leafy": .95, "heads": 0}, "grass"
    if n in VINES:
        return (_leafy(n) if n in MSP.LEAFY else _guided(n)), None, "vine"

    # ---- fire, torches, redstone, sculk, dripstone, misc ----------------
    if n in ("torch", "soul_torch", "copper_torch", "redstone_torch", "redstone_torch_off"):
        head = {"soul_torch": (.52, .70, .60), "redstone_torch": (.99, .75, .45),
                "redstone_torch_off": (.99, .30, .25), "copper_torch": (.09, .55, .55)}
        return MX.torch, {"wood": P.WOOD["oak"]["ramp"],
                          "head": head.get(n, (.10, .80, .58)),
                          "lit": n != "redstone_torch_off"}, "torch"
    if n.startswith("redstone_dust"):
        return MX.bars, {"ramp": P.R((0, .99, .70, .30), (.5, .99, .75, .46), (1, .99, .70, .60)),
                         "n": 1, "w": .10, "rungs": [.5]}, "redstone"
    if n in ("repeater", "repeater_on", "comparator", "comparator_on", "comparator_front",
             "comparator_back", "repeater_on_locked", "repeater_off", "tripwire",
             "tripwire_source", "tripwire_hook_part", "unpowered_repeater", "unpowered_comparator"):
        on = n.endswith("_on")
        return MX.machine, {"base_fn": MC.rock, "base": P.STONE["stone"],
                            "faces": [((.20, .38, .80, .62), "glow" if on else "dark")],
                            "face": (.10, .10, .30), "glow": (.99, .75, .45)}, "redstone"
    if re.fullmatch(r"(calibrated_)?sculk_(catalyst|sensor|shrieker).*", n) \
            or n in ("sculk_vein", "sculk", "sculk_soul", "sculk_charge_pop"):
        return MO.cellular, P.STONE["sculk_stone"], "sculk"
    if re.fullmatch(r"pointed_dripstone_.*", n):
        return MC.rock, P.STONE["dripstone"], "rock"
    if re.fullmatch(r"destroy_stage_\d", n):
        return MC.rock, dict(P.STONE["stone"], cracks=10 + 2 * int(n[-1])), "rock"
    if re.fullmatch(r"destroy_oit_stage_\d", n):
        return MC.rock, dict(P.STONE["deepslate"], cracks=8 + 2 * int(n[-1])), "rock"
    if re.fullmatch(r"dried_ghast_hydration_.*", n):
        return MO.fleshy, {"ramp": P.R((0, .10, .12, .48), (.5, .09, .10, .62),
                                       (1, .08, .08, .76)), "ridges": .0008}, "fleshy"
    if re.fullmatch(r"creaking_heart.*", n):
        return MO.fleshy, {"ramp": P.R((0, .07, .25, .16), (.5, .06, .30, .26),
                                       (1, .05, .35, .38)), "ridges": .0012}, "fleshy"
    if re.fullmatch(r"(potted_)?(flowering_)?azalea.*", n):
        green = P.R((0, .28, .34, .16), (.5, .31, .30, .30), (1, .35, .26, .46))
        if n.endswith(("_top", "_side")):
            return MS.leaves, {"ramp": green, "n": .006}, "leaves"
        return MX.plant, {"ramp": green, "stems": 8, "leafy": .9, "heads": 2,
                          "head": (.10, .55, .60)}, "flower"
    if n in ("melon_stem", "pumpkin_stem", "attached_melon_stem", "attached_pumpkin_stem"):
        return MX.plant, {"ramp": P.R((0, .28, .40, .18), (.5, .31, .36, .32),
                                      (1, .34, .30, .46)), "stems": 4, "leafy": .9}, "grass"
    if re.fullmatch(r"(ochre|pearlescent|verdant)_froglight_.*", n):
        rampc = {"ochre": P.R((0, .11, .55, .40), (.5, .12, .62, .58), (1, .13, .68, .74)),
                 "verdant": P.R((0, .30, .50, .34), (.5, .33, .56, .52), (1, .36, .60, .68)),
                 "pearlescent": P.R((0, .85, .35, .48), (.5, .9, .40, .64), (1, .95, .45, .78))}
        return MO.cellular, {"ramp": rampc[n.split("_", 1)[0]], "n": .004}, "cell"
    if n == "glowstone":
        return MO.cellular, {"ramp": P.R((0, .11, .55, .40), (.5, .12, .65, .62),
                                         (1, .13, .75, .82)), "n": .005}, "cell"
    if n in ("candle", "candle_lit"):
        return MX.candle, {"wax": (.09, .20, .55), "lit": n.endswith("_lit"),
                           "flame": (.10, .85, .60)}, "candle"
    if n == "shulker_box":
        return MS.fabric, pal_solid({"ramp": P.solid(.78, .10, .50), "fleck": P.solid(.78, .10, .50)},
                                    .78, .10, .50), "shulker"
    if n == "blue_orchid":
        return MX.plant, {"ramp": P.R((0, .28, .34, .16), (.5, .32, .30, .30), (1, .36, .26, .46)),
                          "stems": 5, "leafy": .8, "heads": 2, "head": (.55, .55, .55)}, "flower"
    if re.fullmatch(r"pitcher_crop_bottom_stage_\d", n):
        return MX.plant, {"ramp": P.R((0, .28, .32, .18), (.5, .32, .28, .32), (1, .36, .24, .46)),
                          "stems": 6, "leafy": .9}, "crop"
    if n in ("debug", "debug2", "unknown_pack_format", "unknown_min_pack_format",
             "unknown_max_pack_format"):
        return MC.rock, P.STONE["stone"], "debug"

    # ---- machine / utility faces ----------------------------------------
    hit = _machine(n)
    if hit:
        return hit

    # ---- oxidation stages of copper goods -------------------------------
    m = re.fullmatch(r"(?:(exposed|weathered|oxidized)_)?(copper_bulb.*|copper_door_bottom|"
                     r"copper_door_top|copper_trapdoor|cut_copper|chiseled_copper)", n)
    if m and (m.group(1) or m.group(2) != "cut_copper"):
        met = P.METAL[(m.group(1) + "_copper") if m.group(1) else "copper"]
        rest = m.group(2)
        if rest.endswith(("door_bottom", "door_top", "trapdoor")):
            suf = next(s for s in ("door_bottom", "door_top", "trapdoor") if rest.endswith(s))
            holes = {"door_bottom": [], "door_top": [(.32, .30, .68, .62)],
                     "trapdoor": [(.24, .24, .76, .76)]}[suf]
            return MX.panel, {"wood": {"ramp": met, "fleck": met, "rows": 3}, "holes": holes,
                              "panels": [(.14, .16, .86, .52)]}, "door"
        if "bulb" in rest:
            lit = "lit" in rest
            return MX.machine, {"base_fn": MS.metal, "base": {"ramp": met},
                                "faces": [((.26, .26, .74, .74), "glow" if lit else "dark")],
                                "face": (.09, .25, .35), "glow": (.13, .80, .55)}, "bulb"
        if rest == "cut_copper":
            return MS.metal, {"ramp": met}, "metal"
        return MC.polished, {"ramp": met, "vein": (.09, .30, .55)}, "metal"

    # ---- coral -----------------------------------------------------------
    m = re.fullmatch(r"(dead_)?(brain|bubble|fire|horn|tube)_coral(_block|_fan)?", n)
    if m:
        if m.group(1):
            rampc = P.R((0, .10, .06, .28), (.5, .08, .05, .40), (1, .07, .04, .52))
            base = dict(P.SEDIMENT["gravel"], fleck=P.SEDIMENT["gravel"]["ramp"])
        else:
            rampc = CORAL[m.group(2)]
            # a coral block is a solid mass of the animal, not sand with spots:
            # the base carries the same hue darkened, and the nubs are dense
            base = dict(P.SEDIMENT["sand"],
                        ramp=[(p, (h, min(1, s * 1.3), max(0, l - .18))) for p, (h, s, l) in rampc])
        return MO.coral, {"ramp": rampc, "base": base, "n": .004, "nubs": .0016, "nub": .05}, "coral"

    # ---- remaining one-off families -------------------------------------
    if n in ONEOFF:
        return ONEOFF[n]
    return None


# Hues and lightness taken from vanilla's own *_coral_block means: brain
# 207/91/159, bubble 165/26/162, fire 164/35/47, horn 216/200/66, tube 49/87/207.
CORAL = {
    "brain": P.R((0, .92, .50, .42), (.5, .95, .55, .57), (1, .0, .60, .70)),
    "bubble": P.R((0, .85, .62, .40), (.5, .86, .64, .54), (1, .87, .60, .66)),
    "fire": P.R((0, .02, .70, .32), (.5, .03, .75, .48), (1, .05, .70, .60)),
    "horn": P.R((0, .12, .70, .42), (.5, .13, .72, .58), (1, .14, .68, .70)),
    "tube": P.R((0, .60, .60, .42), (.5, .62, .62, .60), (1, .64, .60, .70)),
}


def _sed(key, **kw):
    return dict(P.SEDIMENT[key], **kw)


def _ramp_lift(pal, dl, smul=1.0):
    """Copy a palette with every ramp lighter by dl and saturated by smul."""
    q = dict(pal)
    for k in ("ramp", "fleck"):
        if k in q:
            q[k] = [(p, (h, min(1, s * smul), max(0, min(1, l + dl)))) for p, (h, s, l) in q[k]]
    return q


def _brick(base, **kw):
    return MC.bricks, dict(P.MASONRY[base], **kw), "bricks"


def _books(sp):
    """Six book spines: the species' own hue desaturated, plus a few accents.

    Lightness sits at .42-.58, not .22-.42: vanilla's shelf faces are pale, and
    a dark field of spines drags the tile mean below what match_vanilla can lift
    back to (its gain stops at 3x).
    """
    h0 = P.WOOD[sp]["ramp"][0][1][0]
    return [(h0, .26, .42), ((h0 + .5) % 1, .30, .58), (.08, .40, .58),
            (.60, .34, .42), (.95, .30, .42), (.28, .26, .42)]


ONEOFF = {
    "terracotta": (MC.bricks, dict(pal_solid(P.MASONRY["bricks"], .02, .45, .55),
                                   rows=1, per_row=1), "bricks"),
    "packed_mud": (MS.concrete, _sed("mud"), "sediment"),
    "mud": (MS.concrete, _sed("mud"), "sediment"),
    "muddy_mangrove_roots_side": (MC.sedimentary, _sed("mud"), "sed"),
    "muddy_mangrove_roots_top": (MC.sedimentary, _sed("mud"), "sed"),
    "mangrove_roots_side": (MO.cellular, {"ramp": P.WOOD["mangrove"]["ramp"], "n": .004}, "cell"),
    "mangrove_roots_top": (MO.cellular, {"ramp": P.WOOD["mangrove"]["ramp"], "n": .004}, "cell"),
    "deepslate_tiles": _brick("deepslate_bricks", rows=5, per_row=3),
    "cracked_deepslate_tiles": _brick("deepslate_bricks", rows=5, per_row=3, cracks=16),
    "cracked_deepslate_bricks": _brick("deepslate_bricks", mortar=(20, 18, 22)),
    "polished_blackstone_bricks": _brick("blackstone_bricks"),
    "cracked_polished_blackstone_bricks": _brick("blackstone_bricks", cracks=16),
    "chiseled_resin_bricks": _brick("resin_bricks"),
    "resin_bricks": _brick("resin_bricks"),
    "resin_block": (MC.sedimentary, {"ramp": P.R((0, .03, .60, .34), (.5, .04, .66, .48),
                                                 (1, .05, .70, .60)), "cracks": 12}, "sed"),
    "resin_clump": (MO.coral, {"ramp": P.R((0, .03, .60, .34), (.5, .04, .66, .48),
                                           (1, .05, .70, .60)),
                               "base": P.SEDIMENT["soul_soil"], "nubs": .0006}, "coral"),
    "honeycomb_block": (MO.porous, {"ramp": P.R((0, .10, .60, .34), (.5, .11, .66, .50),
                                                (1, .12, .70, .64)), "n": .004}, "porous"),
    "smooth_stone_slab_side": (MC.polished, {"ramp": P.STONE["smooth_stone"]["ramp"],
                                             "vein": (.11, .08, .55)}, "polished"),
    "reinforced_deepslate_side": (MC.rock, dict(P.STONE["deepslate"], cracks=22), "rock"),
    "reinforced_deepslate_top": (MC.rock, dict(P.STONE["deepslate"], cracks=22), "rock"),
    "reinforced_deepslate_bottom": (MC.rock, dict(P.STONE["deepslate"], cracks=22), "rock"),
    "shroomlight": (MO.cellular, {"ramp": P.R((0, .08, .70, .38), (.5, .10, .78, .56),
                                              (1, .12, .80, .72)), "n": .004}, "cell"),
    "brown_mushroom_block": (MO.porous, {"ramp": P.R((0, .08, .40, .26), (.5, .09, .36, .40),
                                                     (1, .10, .30, .54)), "n": .004}, "porous"),
    "red_mushroom_block": (MO.porous, {"ramp": P.R((0, .99, .55, .34), (.5, .99, .60, .50),
                                                   (1, .99, .55, .64)), "n": .004}, "porous"),
    "mushroom_stem": (MO.porous, {"ramp": P.R((0, .10, .12, .62), (.5, .10, .10, .74),
                                              (1, .09, .08, .84)), "n": .003}, "porous"),
    "mushroom_block_inside": (MO.porous, {"ramp": P.R((0, .10, .14, .40), (.5, .10, .12, .52),
                                                      (1, .09, .10, .62)), "n": .006}, "porous"),
    "glow_lichen": (MO.fungal, {"ramp": P.R((0, .30, .40, .18), (.5, .34, .50, .34),
                                            (1, .38, .55, .50)),
                                "base": P.SEDIMENT["soul_soil"]}, "fungal"),
    "nether_portal": (MO.cellular, {"ramp": P.R((0, .78, .55, .22), (.5, .76, .60, .40),
                                                (1, .74, .55, .58)), "n": .003}, "cell"),
    "nether_sprouts": (MX.plant, {"ramp": P.R((0, .28, .30, .16), (.5, .30, .26, .28),
                                              (1, .33, .22, .40)), "stems": 10, "leafy": .9}, "grass"),
    "sugar_cane": (MX.plant, {"ramp": P.R((0, .28, .40, .22), (.5, .32, .36, .38),
                                          (1, .36, .30, .52)), "stems": 4, "leafy": .5}, "grass"),
    "bamboo_stalk": (MX.bars, {"ramp": P.R((0, .13, .40, .26), (.5, .16, .36, .42),
                                           (1, .19, .30, .56)), "n": 2, "w": .12,
                               "rungs": [.3, .7]}, "bars"),
    "chorus_plant": (MO.fungal, {"ramp": P.R((0, .78, .20, .22), (.5, .76, .18, .34),
                                             (1, .74, .16, .46)),
                                 "base": P.SEDIMENT["soul_soil"]}, "fungal"),
    "cactus_side": (MX.bars, {"ramp": P.R((0, .30, .45, .18), (.5, .33, .42, .32),
                                          (1, .36, .38, .46)), "n": 5, "w": .05, "rungs": []}, "bars"),
    "cactus_top": (MX.bars, {"ramp": P.R((0, .30, .45, .18), (.5, .33, .42, .32),
                                         (1, .36, .38, .46)), "n": 5, "w": .05, "rungs": [.5]}, "bars"),
    "cactus_bottom": (MC.sedimentary, {"ramp": P.R((0, .30, .40, .20), (.5, .33, .36, .34),
                                                   (1, .36, .32, .46)), "cracks": 12}, "sed"),
    "dried_kelp_side": (MS.planks, {"ramp": P.R((0, .28, .30, .14), (.5, .30, .26, .24),
                                                (1, .32, .22, .34)), "rows": 6}, "planks"),
    "dried_kelp_top": (MS.planks, {"ramp": P.R((0, .28, .30, .14), (.5, .30, .26, .24),
                                               (1, .32, .22, .34)), "rows": 6}, "planks"),
    "dried_kelp_bottom": (MS.planks, {"ramp": P.R((0, .28, .30, .14), (.5, .30, .26, .24),
                                                  (1, .32, .22, .34)), "rows": 6}, "planks"),
    "end_rod": (MX.bars, {"ramp": P.R((0, .11, .06, .78), (.5, .11, .05, .88),
                                      (1, .10, .04, .96)), "n": 1, "w": .12, "rungs": [.5]}, "bars"),
    "item_frame": (MX.bars, {"ramp": P.WOOD["oak"]["ramp"], "n": 2, "w": .12, "rungs": [.5]}, "bars"),
    "glow_item_frame": (MX.bars, {"ramp": P.R((0, .45, .50, .30), (.5, .47, .55, .48),
                                              (1, .50, .60, .66)), "n": 2, "w": .12,
                                  "rungs": [.5]}, "bars"),
    "flower_pot": (MX.bars, {"ramp": P.R((0, .02, .45, .34), (.5, .03, .50, .48),
                                         (1, .04, .55, .60)), "n": 2, "w": .14,
                             "rungs": [.35]}, "bars"),
    "tripwire_hook": (MX.bars, {"ramp": P.METAL["iron"], "n": 1, "w": .10, "rungs": [.35]}, "bars"),
    "lever": (MX.bars, {"ramp": P.WOOD["oak"]["ramp"], "n": 1, "w": .10, "rungs": [.3]}, "bars"),
    "sea_pickle": (MX.egg, {"shell": (.28, .45, .38), "speckle": .003, "cracks": 0}, "egg"),
    "cake_top": (MS.concrete, {"ramp": P.R((0, .10, .30, .62), (.5, .11, .35, .74),
                                           (1, .12, .40, .84)), "fleck": P.R((0, .10, .30, .5),
                                                                            (1, .12, .4, .9))}, "concrete"),
    "cake_side": (MS.concrete, {"ramp": P.R((0, .10, .30, .55), (.5, .11, .35, .68),
                                            (1, .12, .40, .80)), "fleck": P.R((0, .10, .30, .5),
                                                                             (1, .12, .4, .9))}, "concrete"),
    "cake_bottom": (MS.concrete, {"ramp": P.R((0, .09, .35, .40), (.5, .10, .40, .52),
                                              (1, .11, .45, .64)), "fleck": P.R((0, .09, .3, .3),
                                                                               (1, .11, .4, .7))}, "concrete"),
    "cake_inner": (MS.concrete, {"ramp": P.R((0, .08, .50, .45), (.5, .09, .55, .58),
                                             (1, .10, .60, .70)), "fleck": P.R((0, .08, .4, .3),
                                                                              (1, .10, .6, .8))}, "concrete"),
    "suspicious_sand_0": (MS.granular, _sed("sand"), "gravel"),
    "suspicious_sand_1": (MS.granular, _sed("sand"), "gravel"),
    "suspicious_sand_2": (MS.granular, _sed("sand"), "gravel"),
    "suspicious_sand_3": (MS.granular, _sed("sand"), "gravel"),
    "suspicious_gravel_0": (MS.granular, _sed("gravel", fleck=P.SEDIMENT["gravel"]["ramp"]), "gravel"),
    "suspicious_gravel_1": (MS.granular, _sed("gravel", fleck=P.SEDIMENT["gravel"]["ramp"]), "gravel"),
    "suspicious_gravel_2": (MS.granular, _sed("gravel", fleck=P.SEDIMENT["gravel"]["ramp"]), "gravel"),
    "suspicious_gravel_3": (MS.granular, _sed("gravel", fleck=P.SEDIMENT["gravel"]["ramp"]), "gravel"),
    "destroy_stage_0": (MC.rock, dict(P.STONE["stone"], cracks=26), "rock"),
    "fire_0": (MSP.flame_strip, FIRE_SET["fire_0"], "fire"),
    "fire_1": (MSP.flame_strip, FIRE_SET["fire_1"], "fire"),
    "soul_fire_0": (MSP.flame_strip, FIRE_SET["soul_fire_0"], "fire"),
    "soul_fire_1": (MSP.flame_strip, FIRE_SET["soul_fire_1"], "fire"),
    "campfire_fire": (MSP.flame_strip, FIRE_SET["campfire_fire"], "fire"),
    "soul_campfire_fire": (MSP.flame_strip, FIRE_SET["soul_campfire_fire"], "fire"),
    "ochre_froglight_side": (MO.cellular, {"ramp": P.R((0, .11, .55, .40), (.5, .12, .62, .58),
                                                       (1, .13, .68, .74)), "n": .004}, "cell"),
    "verdant_froglight_side": (MO.cellular, {"ramp": P.R((0, .30, .50, .34), (.5, .33, .56, .52),
                                                         (1, .36, .60, .68)), "n": .004}, "cell"),
    "pearlescent_froglight_side": (MO.cellular, {"ramp": P.R((0, .85, .35, .48), (.5, .9, .40, .64),
                                                             (1, .95, .45, .78)), "n": .004}, "cell"),
    "creaking_heart": (MO.fleshy, {"ramp": P.R((0, .07, .25, .16), (.5, .06, .30, .26),
                                               (1, .05, .35, .38)), "ridges": .0012}, "fleshy"),
}


SPECIES = list(P.WOOD)


def _species(n):
    for s in SPECIES:
        if n.startswith(s + "_"):
            return s
    return None


def _copper_key(n):
    for stage in ("oxidized", "weathered", "exposed"):
        if n.startswith(stage):
            return stage + "_copper"
    return "copper"


FLOWERS = {
    "poppy": (.99, .68, .40), "dandelion": (.13, .80, .55), "golden_dandelion": (.12, .88, .66),
    "allium": (.72, .55, .55),
    "azure_bluet": (.60, .10, .85), "red_tulip": (.99, .62, .38), "orange_tulip": (.07, .70, .50),
    "white_tulip": (.11, .08, .88), "pink_tulip": (.94, .55, .68), "oxeye_daisy": (.11, .10, .90),
    "cornflower": (.60, .50, .50), "lily_of_the_valley": (.11, .08, .90),
    "wither_rose": (.70, .10, .18), "torchflower": (.02, .72, .48),
    "sunflower_front": (.12, .70, .50), "sunflower_back": (.28, .40, .30),
    "sunflower_top": (.12, .70, .50), "sunflower_bottom": (.28, .40, .30),
    "lilac_top": (.88, .50, .55), "lilac_bottom": (.28, .40, .30),
    "peony_top": (.95, .50, .55), "peony_bottom": (.28, .40, .30),
    "rose_bush_top": (.99, .60, .38), "rose_bush_bottom": (.28, .40, .30),
    "pink_petals": (.94, .50, .60), "pink_petals_stem": (.28, .40, .30),
    "wildflowers": (.75, .50, .50), "wildflowers_stem": (.28, .40, .30),
    "spore_blossom": (.55, .55, .45), "spore_blossom_base": (.55, .55, .45),
    "cactus_flower": (.97, .60, .50), "closed_eyeblossom": (.75, .30, .30),
    "open_eyeblossom": (.75, .35, .45), "open_eyeblossom_emissive": (.75, .40, .55),
    "firefly_bush": (.28, .40, .30), "firefly_bush_emissive": (.16, .70, .55),
    "crimson_fungus": (.97, .40, .40), "warped_fungus": (.47, .40, .40),
    "brown_mushroom": (.08, .40, .40), "red_mushroom": (.99, .60, .45),
    "chorus_flower": (.78, .30, .40), "chorus_flower_dead": (.10, .15, .45),
}

GRASSY = {
    "short_grass": P.R((0, .28, .34, .16), (.5, .31, .30, .30), (1, .35, .26, .46)),
    "tall_grass_top": P.R((0, .28, .34, .16), (.5, .31, .30, .30), (1, .35, .26, .46)),
    "tall_grass_bottom": P.R((0, .10, .30, .18), (.5, .13, .26, .30), (1, .16, .22, .42)),
    "short_dry_grass": P.R((0, .10, .30, .22), (.5, .12, .26, .36), (1, .14, .22, .50)),
    "tall_dry_grass": P.R((0, .10, .30, .22), (.5, .12, .26, .36), (1, .14, .22, .50)),
    "fern": P.R((0, .28, .32, .14), (.5, .31, .28, .28), (1, .34, .24, .42)),
    "large_fern_top": P.R((0, .28, .32, .14), (.5, .31, .28, .28), (1, .34, .24, .42)),
    "large_fern_bottom": P.R((0, .28, .32, .14), (.5, .31, .28, .28), (1, .34, .24, .42)),
    "seagrass": P.R((0, .42, .40, .18), (.5, .45, .36, .34), (1, .48, .30, .50)),
    "tall_seagrass_top": P.R((0, .42, .40, .18), (.5, .45, .36, .34), (1, .48, .30, .50)),
    "tall_seagrass_bottom": P.R((0, .42, .40, .18), (.5, .45, .36, .34), (1, .48, .30, .50)),
    "kelp": P.R((0, .38, .40, .16), (.5, .42, .36, .30), (1, .46, .30, .46)),
    "kelp_plant": P.R((0, .38, .40, .16), (.5, .42, .36, .30), (1, .46, .30, .46)),
    "bush": P.R((0, .12, .34, .18), (.5, .15, .30, .32), (1, .18, .26, .46)),
    "shrub": P.R((0, .12, .34, .18), (.5, .15, .30, .32), (1, .18, .26, .46)),
    "red_shrub": P.R((0, .02, .40, .20), (.5, .04, .36, .34), (1, .06, .30, .48)),
    "dead_bush": P.R((0, .09, .26, .20), (.5, .11, .22, .34), (1, .13, .18, .48)),
    "leaf_litter": P.R((0, .09, .38, .22), (.5, .11, .34, .38), (1, .13, .28, .54)),
    "azalea_plant": P.R((0, .28, .34, .16), (.5, .31, .30, .30), (1, .35, .26, .46)),
    "lily_pad": P.R((0, .30, .40, .16), (.5, .33, .36, .30), (1, .36, .30, .44)),
}

VINES = {
    "vine": P.R((0, .28, .36, .12), (.5, .32, .32, .26), (1, .36, .28, .40)),
    "cave_vines": P.R((0, .26, .36, .14), (.5, .30, .32, .28), (1, .34, .28, .42)),
    "cave_vines_plant": P.R((0, .26, .36, .14), (.5, .30, .32, .28), (1, .34, .28, .42)),
    "cave_vines_lit": P.R((0, .16, .55, .30), (.5, .20, .50, .46), (1, .24, .44, .60)),
    "cave_vines_plant_lit": P.R((0, .16, .55, .30), (.5, .20, .50, .46), (1, .24, .44, .60)),
    "weeping_vines": P.R((0, .97, .34, .16), (.5, .98, .30, .30), (1, .0, .26, .44)),
    "weeping_vines_plant": P.R((0, .97, .34, .16), (.5, .98, .30, .30), (1, .0, .26, .44)),
    "twisting_vines": P.R((0, .46, .34, .14), (.5, .48, .30, .28), (1, .50, .26, .42)),
    "twisting_vines_plant": P.R((0, .46, .34, .14), (.5, .48, .30, .28), (1, .50, .26, .42)),
    "pale_hanging_moss": P.R((0, .26, .22, .22), (.5, .28, .18, .36), (1, .30, .14, .48)),
    "pale_hanging_moss_tip": P.R((0, .26, .22, .22), (.5, .28, .18, .36), (1, .30, .14, .48)),
    "pale_moss_carpet_side_small": P.R((0, .26, .22, .22), (.5, .28, .18, .36), (1, .30, .14, .48)),
    "pale_moss_carpet_side_tall": P.R((0, .26, .22, .22), (.5, .28, .18, .36), (1, .30, .14, .48)),
    "hanging_roots": P.R((0, .09, .28, .20), (.5, .11, .24, .34), (1, .13, .20, .48)),
    "big_dripleaf_side": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "big_dripleaf_top": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "big_dripleaf_stem": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "big_dripleaf_tip": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "small_dripleaf_side": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "small_dripleaf_top": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "small_dripleaf_stem_top": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
    "small_dripleaf_stem_bottom": P.R((0, .28, .36, .14), (.5, .32, .32, .28), (1, .36, .28, .42)),
}

# The vine set is drawn from vanilla's own art (see mat_sprite.guided_sprite);
# the ramps above stay as the colour reference, the renderer ignores them.
for _v in VINES:
    _r = _leafy(_v) if _v in MSP.LEAFY else _guided(_v)
    ONEOFF[_v] = (_r, None, "vine")


MACH = {}


def _machine(n):
    """Utility blocks: pick a base material from the name, then a face layout."""
    W = P.WOOD["oak"]
    wood_fam = ("barrel", "composter", "lectern", "loom", "jukebox", "note_block", "cartography",
                "fletching", "smithing", "crafting", "chest", "bookshelf", "beehive", "bee_nest",
                "scaffolding", "campfire", "bowl", "ladder")
    stone_fam = ("furnace", "blast_furnace", "smoker", "anvil", "grindstone", "stonecutter",
                 "cauldron", "brewing_stand", "enchanting", "dispenser", "dropper", "observer",
                 "piston", "hopper", "redstone_lamp", "spawner", "command_block",
                 "chain_command_block", "repeating_command_block", "structure_block", "jigsaw",
                 "test_block", "test_instance_block", "crafter", "vault", "trial_spawner",
                 "respawn_anchor", "lodestone", "beacon", "conduit", "end_portal_frame",
                 "daylight_detector", "target", "tnt", "crying", "scaffolding")
    metal_fam = ("lantern", "soul_lantern", "copper_lantern", "bell", "chain", "anvil",
                 "lightning_rod", "crafter", "vault", "hopper", "cauldron", "iron", "heavy_core")
    if any(k in n for k in wood_fam):
        base, br = MS.planks, dict(W, rows=4)
    elif any(k in n for k in metal_fam):
        base, br = MS.metal, {"ramp": P.METAL["iron"]}
    elif any(k in n for k in stone_fam):
        base, br = MC.rock, P.STONE["stone"]
    else:
        return None
    faces = []
    if n.endswith(("_front", "_front_on", "_front_off")) or "furnace" in n or "smoker" in n \
            or "anvil" in n or "barrel" in n:
        faces.append(((.18, .18, .82, .82), "glow" if n.endswith("_on") else "dark"))
    elif n.endswith(("_top", "_bottom", "_side", "_back", "_sides", "_inner", "_inside")):
        faces.append(((.28, .28, .72, .72), "dark"))
    glow = {"furnace_front_on": (.07, .85, .50), "blast_furnace_front_on": (.07, .85, .50),
            "smoker_front_on": (.07, .85, .50), "redstone_lamp_on": (.99, .70, .40),
            "crafter_east_triggered": (.99, .70, .40), "crafter_south_triggered": (.99, .70, .40),
            "crafter_west_triggered": (.99, .70, .40), "crafter_north_triggered": (.99, .70, .40)}
    pal = {"base_fn": base, "base": br, "faces": faces,
           "face": (.60, .05, .12), "glow": glow.get(n, (.07, .85, .50))}
    return MX.machine, pal, "machine"


# ---------------------------------------------------------------- routing --
# Which of the two jobs a name gets: keep our own rendering (`match`, `keep`),
# redraw vanilla's art on vanilla's own pixel grid (`remaster`), redraw it as
# crossed-plant art (`plant`) or as full-block leaves (`leaf`), or leave the
# file alone because another slice owns it (`fire`, `leafy`, `guided`).
# See route() for the order and why.

# Plants and leaves the game multiplies by a biome colour (from its BlockColors); their art must stay grey.
TINTED_ART = {"short_grass", "fern", "tall_grass_top", "tall_grass_bottom", "large_fern_top", "large_fern_bottom", "bush",
              "spruce_leaves", "birch_leaves", "oak_leaves", "jungle_leaves", "acacia_leaves", "dark_oak_leaves",
              "mangrove_leaves"}
ROUTE_FLORA = {"flower", "crop", "sapling", "roots", "propagule", "web", "leaves"}
# the textures the game maps whole onto crossed planes, read from the block models
CROSS_MODELS = {l.strip() for l in open(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "cross_models.txt")) if l.strip()}
# the grass recipe keeps these two; every other name in it is plant art or a layout
ROUTE_GRASS_OURS = {"grass_block_top", "grass_block_side_overlay"}
# recipes whose layout is a drawing, not a surface: machine faces, sprites,
# multi-part models. Their surface is remastered instead of invented.
ROUTE_REMASTER_RECIPES = {"machine", "tech", "candle", "torch", "redstone", "rail", "chain",
                          "bars", "ladder", "fence", "egg", "spike", "sculk", "bed", "fleshy",
                          "cell", "glass", "bone", "lava", "water"}
# Cross plants whose art is a solid cap or flower mass: blades would turn them into wisps.
ROUTE_SOLID_PLANTS = {"golden_dandelion", "brown_mushroom", "red_mushroom", "crimson_fungus", "warped_fungus", "closed_eyeblossom",
                      "open_eyeblossom", "wither_rose", "lilac_top", "lilac_bottom", "peony_top", "peony_bottom",
                      "rose_bush_top", "rose_bush_bottom", "sunflower_bottom", "cactus_flower", "bamboo_stage0"}
ROUTE_REMASTER_NAMES = {"amethyst_cluster", "glow_lichen", "chorus_plant", "carved_pumpkin",
                        "jack_o_lantern", "resin_clump", "grass_block_side_overlay"}
ROUTE_REMASTER_PREFIX = ("destroy_", "chiseled_", "pointed_dripstone_", "cake_")
ROUTE_REMASTER_SUFFIX = ("_glazed_terracotta", "_hanging_sign", "_coral_fan", "_coral",
                         "_amethyst_bud")

_VANILLA_META = {}


def vanilla_meta(name):
    """(vanilla has the png, its mcmeta has animation, its top frame's opaque fraction)."""
    hit = _VANILLA_META.get(name)
    if hit is None:
        png = os.path.join(MSP.VANILLA, name + ".png")
        if not os.path.isfile(png):
            hit = (False, False, 1.0)
        else:
            mc = png + ".mcmeta"
            anim = os.path.isfile(mc) and "animation" in json.load(open(mc))
            top = MSP.vanilla_frame0(name)[0]
            hit = (True, anim, float((top[..., 3] > 127).mean()))
        _VANILLA_META[name] = hit
    return hit


def route(n):
    """One word per name: fire, leafy, leaf, plant, guided, keep, remaster or match.

    Order is deliberate. The finished sprite sets come first, so nothing here
    touches them. Then the names vanilla does not even have, so the reference
    lookups below are safe. Then vanilla's own animations, ahead of the plant
    rule: an animated texture has to keep vanilla's frame count, and kelp and
    seagrass are otherwise plant art. Then the plant recipes: full-block leaves
    get the leaf renderer, anything the models map onto crossed planes gets the
    plant renderer, and the rest of those recipes (stems, lily pad, cocoa, sugar
    cane, cobweb...) is a layout, so it is remastered. Then the drawn-layout
    recipes, then the name families that are drawn
    layouts by shape of name. Last, anything whose vanilla top frame is not a
    full tile gets remastered: a cutout we invent a layout for reads as holes.
    Everything else keeps our rendering, colour-matched to vanilla.
    """
    recipe = (lookup(n) or (None, None, None))[2]
    if n in FIRE_SET:
        return "fire"
    if n in MSP.LEAFY:
        return "leafy"
    if recipe == "vine":
        return "guided"
    has_png, anim, opaque = vanilla_meta(n)
    if not has_png:
        return "keep"                      # purpur_pillar / quartz_pillar: ours only
    if anim:
        return "remaster"
    if recipe in ROUTE_FLORA or (recipe == "grass" and n not in ROUTE_GRASS_OURS):
        if n in MSP.LEAF_CUBE:
            return "leaf"
        if n in CROSS_MODELS and n not in ("sugar_cane", "cobweb"):
            return "remaster" if n in ROUTE_SOLID_PLANTS else "plant"
        return "remaster"
    if recipe in ROUTE_REMASTER_RECIPES:
        return "remaster"
    if n.startswith(ROUTE_REMASTER_PREFIX) or n.endswith(ROUTE_REMASTER_SUFFIX):
        return "remaster"
    if n in ROUTE_REMASTER_NAMES:
        return "remaster"
    if opaque < 0.97:
        return "remaster"
    return "match"


SEED = 4242


def seed_for(name, salt=0):
    h = 0
    for ch in name:
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return (SEED * 1000003 + h + salt * 7919) & 0x7FFFFFFF


def write_mcmeta(n):
    """Vanilla's own .png.mcmeta, verbatim; fire keeps the ANIMATED one; stale ones go.

    Vanilla's animation block carries its frame list and frametimes, and its
    `texture` block its blur/clamp settings. Both are what the game asks for, so
    they are copied rather than rewritten -- and a .png.mcmeta vanilla does not
    have is a file the game never asked for, so it is removed.
    """
    dst = os.path.join(OUT, n + ".png.mcmeta")
    if n in FIRE_SET:
        meta = ANIMATED.get(n)
        if meta:
            with open(dst, "w") as f:
                json.dump({"animation": {
                    "frametime": meta["frametime"], "interpolate": False,
                    "frames": list(range(meta["frames"]))}}, f, indent=1)
        return
    src = os.path.join(MSP.VANILLA, n + ".png.mcmeta")
    if os.path.isfile(src):
        with open(src, "rb") as f:
            data = f.read()
        with open(dst, "wb") as f:
            f.write(data)
    elif os.path.isfile(dst):
        os.remove(dst)


def main(only=None, names=None, size=SIZE, report_only=False):
    """Render the pack. `only` filters names by substring; `names` is an exact list.

    A full run renders what route() sends to remaster, match, keep, plant or leaf
    and leaves the fire, leafy and guided files exactly as they are on disk --
    those sets are owned by other slices. Passing `names` forces them: that is
    how one of them gets re-rolled without a full run.
    """
    listed = [l.strip() for l in open(LIST) if l.strip()]
    if names is not None:
        todo, force = list(names), True
    else:
        todo = [n for n in listed if not only or any(p in n for p in only)]
        force = False
    os.makedirs(OUT, exist_ok=True)
    done, miss, notes, errs, held = [], [], {}, [], []
    routes = {}
    t0 = time.time()
    for i, n in enumerate(todo):
        hit = lookup(n)
        if not hit:
            miss.append(n)
            continue
        fn, pal, note = hit
        notes[note] = notes.get(note, 0) + 1
        if report_only:
            done.append(n)
            continue
        r = route(n)
        routes[r] = routes.get(r, 0) + 1
        if r in ("fire", "leafy", "guided") and not force:
            held.append(n)                # another slice's art: do not touch the PNG
            done.append(n)
            continue
        try:
            if r == "remaster":
                img = MSP.remaster_frames(n, size, random.Random(seed_for(n)))
            elif r == "plant":
                img = MSP.match_vanilla(MSP.plant_sprite(size, random.Random(seed_for(n)), n), n,
                                        grey=n in TINTED_ART)
            elif r == "leaf":
                img = MSP.match_vanilla(MSP.leafy_sprite(size, random.Random(seed_for(n)), n, stems=False), n,
                                        grey=n in TINTED_ART)
            else:
                img = fn(size, random.Random(seed_for(n)), pal)
                if r == "match":
                    img = MSP.match_vanilla(img, n, grey=(n == "grass_block_top"))
        except Exception as exc:            # one broken recipe must not stop the whole run
            errs.append((n, type(exc).__name__, str(exc)))
            notes[note] -= 1
            continue
        try:
            img.save(os.path.join(OUT, n + ".png"))
        except Exception as exc:
            errs.append((n, type(exc).__name__, str(exc)))
            notes[note] -= 1
            continue
        done.append(n)
        if i % 50 == 0:
            print(f"  {i}/{len(todo)} {n}", flush=True)
    # metadata for every name this run owns, whether its PNG was rendered or held
    for n in done:
        write_mcmeta(n)
    dt = time.time() - t0
    print(f"\nrendered {len(done) - len(held)}  held {len(held)}  unmapped {len(miss)}"
          f"  errors {len(errs)}  in {dt:.1f}s")
    for e in errs[:12]:
        print("  ERR", *e)
    print("by recipe: " + ", ".join(f"{k}={v}" for k, v in sorted(notes.items(),
                                                                 key=lambda kv: -kv[1]) if v > 0))
    if routes:
        print("by route: " + ", ".join(f"{k}={v}" for k, v in sorted(
            routes.items(), key=lambda kv: -kv[1])))
    with open("coverage.json", "w") as f:
        json.dump({"total": len(todo), "mapped": len(done), "held": len(held),
                   "unmapped": miss, "errors": errs, "routes": routes,
                   "recipes": notes}, f, indent=1)
    with open("unmapped.txt", "w") as f:
        f.write("\n".join(miss) + "\n")
    return done, miss


LEAF = {
    "oak": P.R((0, .28, .38, .12), (.5, .30, .34, .26), (1, .32, .30, .40)),
    "spruce": P.R((0, .30, .34, .08), (.5, .32, .30, .18), (1, .34, .26, .30)),
    "birch": P.R((0, .24, .40, .18), (.5, .26, .36, .34), (1, .28, .32, .48)),
    "jungle": P.R((0, .29, .42, .14), (.5, .31, .38, .30), (1, .33, .34, .44)),
    "acacia": P.R((0, .17, .40, .16), (.5, .20, .36, .30), (1, .23, .32, .44)),
    "dark_oak": P.R((0, .30, .36, .09), (.5, .32, .32, .20), (1, .34, .28, .32)),
    "mangrove": P.R((0, .12, .34, .16), (.5, .15, .30, .28), (1, .18, .26, .40)),
    "cherry": P.R((0, .95, .34, .30), (.5, .96, .30, .44), (1, .97, .26, .58)),
    "pale_oak": P.R((0, .26, .22, .22), (.5, .28, .18, .36), (1, .30, .14, .48)),
    "poplar": P.R((0, .22, .40, .18), (.5, .24, .36, .34), (1, .26, .32, .48)),
    "azalea": P.R((0, .28, .34, .16), (.5, .30, .30, .30), (1, .32, .26, .42)),
    "flowering_azalea": P.R((0, .28, .34, .16), (.5, .30, .30, .30), (1, .32, .26, .42)),
}


if __name__ == "__main__":
    main()
