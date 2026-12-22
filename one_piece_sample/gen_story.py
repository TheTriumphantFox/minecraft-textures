"""
gen_story.py -- tier 4 of the One Piece plan, plus Laboon (hm: "go with tier 4 and your recommendation"). Fan art, for personal use.

  * rename to reveal, 26.4 only (its item model definitions can select on an item's custom name; 1.21.1 cannot):
      any sword named Wado Ichimonji, Sandai Kitetsu, Shusui or Enma shows that katana; a mace named Kanabo shows
      Kaido's club; a bow named Kabuto shows Usopp's slingshot (with its own three draw stages); a leather helmet named
      Straw Hat shows the hat in the hand and the inventory (worn armour keeps the helmet: armour can't follow a name).
      The names match as written, all lowercase or all capitals ("Shusui", "shusui", "SHUSUI").
  * boats painted as ships (the model is fixed): oak as the Going Merry, dark oak as a Marine boat, the bamboo raft as
    a barrel raft; their chest versions and item icons too
  * story blocks that still read as themselves: flowering azalea leaves with mikan, the sake mark on the barrel lid,
    carved pumpkins and jack o'lanterns with Jolly Roger skull faces, the bell as Shandora's golden bell with its
    carved script band, mangrove logs with Sabaody's resin bubbles
  * the ender dragon as Kaido's dragon form: azure scales, white mane, golden horns, whiskers; the wing membranes become
    the clouds he rides (cut out, so only the cloud shows), and its glowing eyes move with the new face
  * the dolphin as Laboon, the scarred Jolly Roger on his forehead (the Laboon question in the plan: Claude's call)

Boxes come from the 26.4 client's models (session_tools/mob/tier3.json and tier4.json). Run after gen_blocks.py,
gen_items.py and gen_items_more.py, which draw some of the files this one replaces.
Usage: python3 gen_story.py
"""
import copy
import io
import json
import math
import random
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont

import gen_blocks as gbk
import gen_op as op
from gen_crew import CJK, label
from gen_items import INK, WHITE, Art, Shape, curve, dark, disc, rgb, ribbon
from gen_monsters import Mob, blotches, lite, scales, stitches
from gen_mobs import Sheet, hexc, rects
import gen_mobs

HERE = Path(__file__).resolve().parent
JAR = op.JAR
ITEMS = HERE / "hand_mobs/item"
BLOCKS = HERE / "hand_mobs/block"
NEW = HERE / "hand_text/26.4"  # the rename-to-reveal files: 26.4 only


def clip(a, pts):
    return Shape(a, pts, a.mask(pts))


# ---------------------------------------------------------------- rename to reveal (26.4)
STEEL, STEEL_HI, STEEL_LO = rgb("d8dee6"), rgb("ffffff"), rgb("8a96a6")
KATANAS = {  # name: (file, wrap, wrap_lo, guard, blade)
    "Wado Ichimonji": ("wado_ichimonji", rgb("f4f4f0"), rgb("b8bcc8"), rgb("e8b13a"), STEEL),
    "Sandai Kitetsu": ("sandai_kitetsu", rgb("d8262c"), rgb("8a161a"), rgb("e8b13a"), STEEL),
    "Shusui": ("shusui", rgb("2a2a30"), rgb("121216"), rgb("a8742c"), rgb("3a3a44")),
    "Enma": ("enma", rgb("8a4ac0"), rgb("5a2a80"), rgb("e8b13a"), STEEL),
}


def katana(wrap, wrap_lo, guard, blade):
    """Diagonal like the game's swords: hilt bottom left, tip top right."""
    a = Art()
    b = a.shape([(44, 78), (50, 84), (116, 18), (122, 6), (110, 12)], blade)
    b.paint([(47, 81), (50, 84), (116, 18), (122, 6)], dark(blade, .78), smooth=False)
    b.line([(52, 74), (108, 18)], 2.2, lite(blade, .7) if blade != STEEL else STEEL_HI, taper=False, smooth=False)
    b.ink(4)
    g = a.shape(disc(44, 84, 11, n=16, ry=7), guard)  # the tsuba, seen edge-on
    g.ink(3.6)
    h = a.shape(ribbon([(40, 88), (24, 104), (10, 118)], 5), wrap)
    for t in range(5):  # the diamond wrap
        x, y = 36 - t * 6, 92 + t * 6
        h.line([(x - 5, y - 1), (x + 1, y + 5)], 2.4, wrap_lo, taper=False, smooth=False)
        h.line([(x + 1, y - 5), (x - 5, y + 1)], 2.4, wrap_lo, taper=False, smooth=False)
    h.ink(3.6)
    a.shape(disc(9, 119, 5, n=10), guard).ink(3)
    return a.finish()


def kanabo():
    """Kaido's club: a long iron club, thick and studded at the head."""
    a = Art()
    a.shape(ribbon([(28, 100), (14, 114)], 6), rgb("4a3424")).ink(4)  # grip
    c = a.shape([(26, 92), (36, 102), (114, 30), (118, 12), (100, 14)], rgb("4a4e5a"))
    c.paint([(32, 98), (36, 102), (114, 30), (118, 12)], rgb("2a2c34"), smooth=False)
    for t in (.3, .45, .6, .75, .9):  # studs
        x, y = 30 + (110 - 30) * t, 96 + (18 - 96) * t
        for s in (-1, 1):
            c.paint(disc(x + s * 5 * t, y + s * 5 * t, 3 + 2 * t, n=8), rgb("c8ccd6"), smooth=False)
    c.ink(4.5)
    return a.finish()


def kabuto(stage):
    """Usopp's Kabuto: a staff with a fork at the top and a sling band; stage None is at rest, 0-2 drawn back."""
    a = Art()
    wood, lo = rgb("a86a3a"), rgb("6a3e1c")
    a.shape(ribbon([(18, 112), (60, 70), (86, 44)], 4.4), wood).ink(3.6)
    for tip in ((86, 14), (116, 44)):  # the fork
        a.shape(ribbon([(86, 44), ((86 + tip[0]) / 2 + 4, (44 + tip[1]) / 2 + 4), tip], 3.8), wood).ink(3.4)
        a.shape(disc(tip[0], tip[1], 4.4, n=10), rgb("e8b13a")).ink(2.6)
    pull = [0, 12, 22, 30][0 if stage is None else stage + 1]
    pouch = (101 - pull * .75, 29 + pull * .75)
    for tip in ((86, 14), (116, 44)):
        a.stroke([tip, pouch], 2.6, rgb("2a2a30"), taper=False, smooth=False)
    a.shape(disc(pouch[0], pouch[1], 5, n=10), rgb("6a4a2a")).ink(2.6)
    if stage is not None:
        a.shape(disc(pouch[0] - 3, pouch[1] + 3, 3.4, n=8), rgb("e8e2d0")).ink(2)
    a.shape(ribbon([(28, 102), (40, 90)], 5.6), lo).ink(3)  # grip wrap
    return a.finish()


def straw_hat():
    a = Art()
    straw, lo, band = rgb("f4cf5a"), rgb("c89a2a"), rgb("d8262c")
    b = a.shape(disc(64, 82, 58, n=36, ry=22), straw)
    b.paint(disc(64, 90, 58, n=36, ry=18), lo, smooth=False)
    b.ink(5)
    c = a.shape(curve([(28, 84), (30, 46), (64, 28), (98, 46), (100, 84), (64, 92)]), straw)
    c.cel(lo, 6)
    c.paint([(26, 66), (102, 66), (102, 82), (26, 82)], band, smooth=False)
    c.line([(26, 66), (102, 66)], 3, taper=False, smooth=False).line([(26, 82), (102, 82)], 3, taper=False, smooth=False)
    c.hatch(44, 40, .9, 12, 3, gap=8, w=2, col=lo)
    c.ink(5)
    return a.finish()


def vanilla_json(rel):
    with zipfile.ZipFile(JAR) as z:
        return json.loads(z.read(f"assets/minecraft/{rel}"))


def by_name(base, cases):
    """Wrap an item's own model so it shows another when the item carries one of these custom names."""
    return {"model": {"type": "minecraft:select", "property": "minecraft:component", "component": "minecraft:custom_name",
                      "cases": [{"when": spellings(name), "model": model} for name, model in cases], "fallback": base["model"]}}


def spellings(name):
    """The name as written, all lowercase and all capitals: the match is exact, so "shusui" would otherwise miss."""
    return list(dict.fromkeys([name, name.lower(), name.upper()]))


def renamed(model):
    return {"type": "minecraft:model", "model": f"minecraft:item/{model}"}


def swap_models(tree, old, new):
    s = json.dumps(tree)
    return json.loads(s.replace(f'"minecraft:item/{old}"', f'"minecraft:item/{new}"').replace(f'"minecraft:item/{old}_', f'"minecraft:item/{new}_'))


def write_renames():
    tex, models, items = NEW / "textures/item", NEW / "models/item", NEW / "items"
    for d in (tex, models, items):
        d.mkdir(parents=True, exist_ok=True)
    put = lambda name, parent, im: (im.save(tex / f"{name}.png"), (models / f"{name}.json").write_text(
        json.dumps({"parent": parent, "textures": {"layer0": f"minecraft:item/{name}"}}, indent=2) + "\n"))
    for file, wrap, wrap_lo, guard, blade in KATANAS.values():
        put(file, "minecraft:item/handheld", katana(wrap, wrap_lo, guard, blade))
    put("kanabo", "minecraft:item/handheld_mace", kanabo())
    put("kabuto", "minecraft:item/bow", kabuto(None))
    for i in range(3):
        put(f"kabuto_pulling_{i}", "minecraft:item/bow", kabuto(i))
    put("straw_hat", "minecraft:item/generated", straw_hat())
    swords = [n for n in zipfile.ZipFile(JAR).namelist() if n.startswith("assets/minecraft/items/") and n.endswith("_sword.json")]
    for n in swords:
        rel = n[len("assets/minecraft/"):]
        out = by_name(vanilla_json(rel), [(name, renamed(v[0])) for name, v in KATANAS.items()])
        (items / Path(rel).name).write_text(json.dumps(out, indent=2) + "\n")
    (items / "mace.json").write_text(json.dumps(by_name(vanilla_json("items/mace.json"), [("Kanabo", renamed("kanabo"))]), indent=2) + "\n")
    bow = vanilla_json("items/bow.json")
    (items / "bow.json").write_text(json.dumps(by_name(bow, [("Kabuto", swap_models(bow["model"], "bow", "kabuto"))]), indent=2) + "\n")
    (items / "leather_helmet.json").write_text(json.dumps(by_name(vanilla_json("items/leather_helmet.json"), [("Straw Hat", renamed("straw_hat"))]), indent=2) + "\n")
    return len(swords)


# ---------------------------------------------------------------- boats as ships
SHIPS = {  # wood: (hull, hull_lo, trim, deck)
    "oak": dict(hull=hexc("#b8783c"), lo=hexc("#8a5226"), trim=hexc("#f4efe0"), deck=hexc("#d8a464"), name="merry"),
    "dark_oak": dict(hull=hexc("#f2f2ee"), lo=hexc("#c4cad6"), trim=hexc("#2f5fae"), deck=hexc("#8a6a48"), name="marine"),
    "bamboo": dict(hull=hexc("#b07a40"), lo=hexc("#7a4e24"), trim=hexc("#8d9098"), deck=hexc("#c8924e"), name="barrel"),
}


def planks(f, col, lo, gap=1.6, vertical=False):
    f.rect(0, 0, f.w, f.h, col)
    n = f.w if vertical else f.h
    k = gap
    while k < n:
        if vertical:
            f.line([(k, 0), (k, f.h)], .12, lo, taper=False)
        else:
            f.line([(0, k), (f.w, k)], .12, lo, taper=False)
        k += gap


def ram_face(f, cx, cy, s):
    """The Going Merry's figurehead: a white ram with curled horns."""
    for side in (-1, 1):
        pts = [(cx + side * (1.2 + .9 * math.cos(t)) * s, cy - .2 * s + .9 * math.sin(t) * s * .8) for t in [i * .4 for i in range(18)]]
        f.line(pts, .5 * s, INK, taper=False)
        f.line(pts, .3 * s, hexc("#c89a5a"), taper=False)
    f.ell(cx, cy, .95 * s, 1.0 * s, INK)
    f.ell(cx, cy, .8 * s, .86 * s, WHITE)
    f.ell(cx - .35 * s, cy - .1 * s, .14 * s, .18 * s, INK)
    f.ell(cx + .35 * s, cy - .1 * s, .14 * s, .18 * s, INK)
    f.line([(cx - .25 * s, cy + .45 * s), (cx, cy + .55 * s), (cx + .25 * s, cy + .45 * s)], .1 * s, INK)


def gull_mark(f, x, y, s, col):
    for d in (-1, 1):
        f.poly([(x, y + .35 * s), (x + d * .9 * s, y - .55 * s), (x + d * 2.3 * s, y - .75 * s), (x + d * 1.5 * s, y - .15 * s), (x + d * .5 * s, y + .65 * s), (x, y + .75 * s)], col)
    f.ell(x, y + .3 * s, .42 * s, .5 * s, col)


def hull_side(f, p, outer=True, bow_mark=False):
    """One wall of the boat (28 x 6, or 18 or 16 wide at the ends). The top two rows are the gunwale."""
    kind = p["name"]
    if kind == "barrel":
        planks(f, p["hull"], p["lo"], 1.7, vertical=True)
        for x in (f.w * .25, f.w * .75):
            f.rect(x - .5, 0, x + .5, f.h, p["trim"])
            f.line([(x - .5, 0), (x - .5, f.h)], .1, INK, taper=False)
        return
    planks(f, p["hull"], p["lo"], 1.5)
    f.rect(0, 0, f.w, 1.2, p["trim"])
    f.line([(0, 1.2), (f.w, 1.2)], .14, INK, taper=False)
    if kind == "merry" and outer:  # the Merry's curling wave line
        pts = [(x * .5, 3.4 + .6 * math.sin(x * .5)) for x in range(int(f.w * 2) + 1)]
        f.line(pts, .32, p["trim"], taper=False)
    if kind == "marine":
        f.rect(0, f.h - 1.4, f.w, f.h, p["trim"])
        if outer and f.w >= 20:
            label(f, "MARINE", "/usr/share/fonts/noto/NotoSans-Black.ttf", f.w / 2, 3.4, 1.9, p["trim"], .9)
    if bow_mark:
        if kind == "merry":
            ram_face(f, f.w / 2, 3.4, 1.7)
        elif kind == "marine":
            gull_mark(f, f.w / 2, 3.2, 1.3, p["trim"])


def boat_entity(wood, chest, raft):
    p = SHIPS[wood]
    tex = (128, 128) if chest else (128, 64)
    m = Mob(*tex)
    rng = random.Random(wood)
    if raft:
        def deck(name, f):  # a barrel cut in half: staves and hoops
            planks(f, p["hull"], p["lo"], 2.0, vertical=True)
            if name in ("top", "bottom", "north", "south") and f.h > 4:
                for y in (f.h * .25, f.h * .75):  # iron hoops
                    f.rect(0, y - 1.0, f.w, y + 1.0, hexc("#5a6068"))
                    f.rect(0, y - 1.0, f.w, y - .5, hexc("#a8b0bc"))
                    f.line([(0, y - 1.0), (f.w, y - 1.0)], .14, INK, taper=False)
                    f.line([(0, y + 1.0), (f.w, y + 1.0)], .14, INK, taper=False)
        m.flat((0, 0), (28, 20, 4), deck)
        m.flat((0, 0), (28, 16, 4), deck)
        paddles = ((0, 24), (40, 24))
    else:
        def floor(name, f):
            planks(f, p["deck"], dark(p["deck"], .8), 1.6, vertical=name in ("north", "south"))
            if name in ("west", "east", "top", "bottom"):
                f.rect(0, 0, f.w, f.h, p["hull"])
        m.flat((0, 0), (28, 16, 3), floor)
        for uv, d, mark in (((0, 19), (18, 6, 2), False), ((0, 27), (16, 6, 2), True), ((0, 35), (28, 6, 2), False), ((0, 43), (28, 6, 2), False)):
            def wall(name, f, mark=mark):
                if name in ("north", "south"):
                    hull_side(f, p, outer=True, bow_mark=mark)
                else:
                    f.rect(0, 0, f.w, f.h, p["trim"] if p["name"] != "barrel" else p["hull"])
            m.flat(uv, d, wall)
        paddles = ((62, 0), (62, 20))
    for uv in paddles:
        def oar(name, f):
            f.rect(0, 0, f.w, f.h, hexc("#c98a3f"))
            f.line([(0, f.h - .2), (f.w, f.h - .2)], .1, hexc("#8a5a24"), taper=False)
        m.flat(uv, (2, 2, 18), oar)

        def blade(name, f):
            f.rect(0, 0, f.w, f.h, p["trim"] if p["name"] == "marine" else hexc("#c98a3f"))
            if name in ("west", "east"):
                f.rect(0, 0, f.w, 1, hexc("#8a5a24"))
        m.flat(uv, (1, 6, 7), blade)
    if chest:  # a treasure chest: dark wood, gold bands
        def wood_face(name, f, lock_side=False):
            planks(f, hexc("#8a5226"), hexc("#5e3418"), 1.5)
            if name in ("west", "east", "north", "south"):
                for x in (f.w * .2, f.w * .8):
                    f.rect(x - .5, 0, x + .5, f.h, GOLD_)
        m.flat((0, 59), (12, 4, 12), wood_face)
        m.flat((0, 76), (12, 8, 12), wood_face)
        m.flat((0, 59), (2, 4, 1), lambda n, f: f.rect(0, 0, f.w, f.h, GOLD_))
    m.save(f"{'chest_boat' if chest else 'boat'}/{wood}")


GOLD_ = hexc("#e8b13a")


def boat_item(wood, chest):
    p = SHIPS[wood]
    rgbp = lambda c: c[:3] + (255,)
    a = Art()
    oar = a.shape(ribbon([(84, 8), (72, 40), (60, 76)], 3.4), rgb("c98a3f"))
    oar.ink(4)
    a.blob([(78, 4), (92, 0), (98, 10), (88, 18)], rgb("c98a3f"), shift=2).ink(3.6)
    if chest:
        c = a.blob([(40, 34), (88, 34), (92, 70), (36, 70)], rgb("8a5226"), rgb("5e3418"), 4)
        c.paint([(30, 50), (98, 50), (98, 54), (30, 54)], rgb("e8b13a"), smooth=False)
        c.paint(disc(64, 54, 5, n=8), rgb("f2b632"), smooth=False).ink(5)
    if p["name"] == "barrel":  # a barrel on two planks
        d = a.shape([(4, 92), (124, 80), (124, 100), (4, 112)], rgbp(p["deck"]))
        d.cel(dark(rgbp(p["deck"]), .7), 4).ink(5)
        b = a.shape(curve([(22, 92), (24, 64), (64, 54), (104, 62), (106, 88), (64, 100)]), rgbp(p["hull"]))
        b.cel(rgbp(p["lo"]), 6)
        for x in (44, 64, 84):
            b.line([(x, 56), (x, 98)], 2.4, rgbp(p["lo"]), taper=False)
        for x in (32, 96):
            b.line([(x, 60), (x + 2, 94)], 4.4, rgb("8d9098"), taper=False)
        b.ink(5)
        return a.finish()
    hull = [(4, 56), (34, 66), (64, 68), (94, 66), (124, 54)]
    s = a.shape(curve(hull, closed=False)[:-1] + [(118, 86), (96, 114), (32, 114), (10, 86)], rgbp(p["hull"]))
    s.cel(rgbp(p["lo"]), 9)
    s.paint([(0, 56), (128, 52), (128, 70), (0, 74)], rgbp(p["trim"]), smooth=False)
    s.line([(4, 72), (64, 84), (124, 70)], 2.6)
    if p["name"] == "merry":
        s.line([(14, 94), (30, 88), (46, 96), (62, 88), (78, 96), (94, 88), (110, 94)], 3.4, rgbp(p["trim"]))
    else:
        s.paint([(0, 100), (128, 96), (128, 120), (0, 120)], rgbp(p["trim"]), smooth=False)
        label_art(a, "MARINE", 64, 88, 10, rgbp(p["trim"]))
    s.ink(6)
    if p["name"] == "merry":  # the ram at the bow
        a.shape(disc(112, 52, 11, n=16), WHITE).ink(3.6)
        for side in (-1, 1):
            a.stroke([(112 + side * 10, 46), (112 + side * 16, 40), (112 + side * 14, 52), (112 + side * 9, 54)], 4, rgb("c89a5a"), taper=False)
        a.shape(disc(108, 50, 1.8, n=6), INK)
        a.shape(disc(116, 50, 1.8, n=6), INK)
    return a.finish()


def label_art(a, text, x, y, h, col):
    ft = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Black.ttf", 200)
    b = ft.getbbox(text)
    im = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
    ImageDraw.Draw(im).text((-b[0], -b[1]), text, font=ft, fill=255)
    k = a.k
    im = im.resize((round(im.width * h / im.height * k), round(h * k)), Image.LANCZOS)
    a.im.paste(Image.new("RGBA", im.size, col), (round(x * k - im.width / 2), round(y * k - im.height / 2)), im)


# ---------------------------------------------------------------- story blocks
def base_render(rel, route):
    """What gen_op makes of a texture by this route, whatever hand_mobs/ holds now."""
    keep = op.route_of
    op.route_of = lambda r: route
    try:
        with zipfile.ZipFile(JAR) as z:
            return op.render(z, rel).convert("RGBA")
    finally:
        op.route_of = keep


def over_block(base):
    a = Art()
    a.im.paste(base.resize(a.im.size, Image.NEAREST), (0, 0))
    return a


def mikan_leaves():
    a = over_block(base_render("block/flowering_azalea_leaves", "filter"))
    for x, y, r in ((30, 34, 12), (88, 26, 11), (64, 70, 13), (24, 98, 11), (100, 92, 12)):
        f = a.shape(disc(x, y, r, n=18), rgb("f58a1f"))
        f.cel(rgb("c85a10"), 3)
        f.paint(disc(x - r * .35, y - r * .35, r * .3, n=8), rgb("ffc46a"), smooth=False)
        f.ink(3.4)
        a.shape(curve([(x, y - r + 1), (x + 7, y - r - 6), (x + 13, y - r - 2), (x + 6, y - r + 2)]), rgb("3f9a3a")).ink(2.4)
    return a.finish()


def sake_barrel():
    a = Art()
    a.im.paste(gbk.barrel("top").resize(a.im.size, Image.NEAREST), (0, 0))
    burnt = rgb("3a1f0e")
    a.stroke(disc(64, 64, 34, n=40) + [disc(64, 64, 34, n=40)[0]], 4, burnt, taper=False, smooth=False)
    ft = ImageFont.truetype(CJK, 240)
    b = ft.getbbox("酒")
    im = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
    ImageDraw.Draw(im).text((-b[0], -b[1]), "酒", font=ft, fill=255)
    h = 44 * a.k
    im = im.resize((round(im.width * h / im.height), round(h)), Image.LANCZOS)
    a.im.paste(Image.new("RGBA", im.size, burnt), (round(64 * a.k - im.width / 2), round(64 * a.k - im.height / 2)), im)
    return a.finish()


def skull_pumpkin(lit):
    a, s = gbk.canvas(gbk.tile("pumpkin_side"))
    glow, core = (rgb("ffb52a"), rgb("fff0a8")) if lit else (rgb("3a1f08"), rgb("1f1004"))
    for d in (-1, 1):  # crossbones carved behind the skull
        bone = [(64 - d * 52, 106), (64 + d * 52, 30)]
        a.stroke(bone, 12, INK, taper=False, smooth=False)
        a.stroke(bone, 7, glow, taper=False, smooth=False)
        for x, y in bone:
            e = a.shape(disc(x, y, 8, n=12), glow)
            e.ink(3.4)
    sk = a.shape(curve([(30, 66), (30, 34), (64, 18), (98, 34), (98, 66), (86, 76), (86, 100), (42, 100), (42, 76)]), rgb("f08a24"))
    sk.ink(4.5)
    for x in (48, 80):  # eye sockets
        e = a.shape(disc(x, 52, 12, n=16), glow)
        if lit:
            e.paint(disc(x, 54, 6, n=10), core, smooth=False)
        e.ink(4)
    n = a.shape([(64, 62), (56, 76), (72, 76)], glow)
    n.ink(3.6)
    t = a.shape([(46, 82), (82, 82), (82, 96), (46, 96)], glow)
    if lit:
        t.paint([(50, 86), (78, 86), (78, 93), (50, 93)], core, smooth=False)
    for x in (55, 64, 73):
        t.line([(x, 82), (x, 96)], 3, rgb("f08a24"), taper=False, smooth=False)
    t.ink(3.6)
    return a.finish()


def resin_log():
    a = over_block(base_render("block/mangrove_log", "family"))
    for x, y, r in ((34, 30, 9), (90, 54, 11), (46, 92, 7), (104, 104, 6), (20, 70, 5)):
        b = a.shape(disc(x, y, r, n=18), rgb("cdeef6"))
        b.paint(disc(x + r * .3, y + r * .3, r * .7, n=14), rgb("a8d8e8"), smooth=False)
        b.paint(disc(x - r * .35, y - r * .35, r * .28, n=8), WHITE, smooth=False)
        b.ink(2.6)
    return a.finish()


def golden_bell():
    """Shandora's golden bell: gold, with a band of ancient script round its waist."""
    m = Mob(32, 32)
    gold, lo, hi = hexc("#f2c33a"), hexc("#b8861c"), hexc("#fff0a0")
    rng = random.Random(7)

    def body(name, f):
        f.rect(0, 0, f.w, f.h, gold)
        if name in ("west", "north", "east", "south"):
            f.rect(0, 0, .7, f.h, hi)
            f.rect(f.w - .9, 0, f.w, f.h, lo)
            f.rect(0, 3.0, f.w, 4.6, lo)
            for i in range(5):  # glyphs in the band
                x = .6 + i * 1.1
                f.line([(x, 3.3), (x + .3, 3.8), (x, 4.3)], .12, hexc("#5a3a0c"), taper=False)
                f.line([(x + .45, 3.3), (x + .45, 4.3)], .1, hexc("#5a3a0c"), taper=False)
            f.line([(0, 3.0), (f.w, 3.0)], .12, INK, taper=False)
            f.line([(0, 4.6), (f.w, 4.6)], .12, INK, taper=False)
            f.ell(f.w * .3, 1.4, .3, .5, hi)
    m.flat((0, 0), (6, 7, 6), body)

    def base(name, f):
        f.rect(0, 0, f.w, f.h, lo)
        if name in ("west", "north", "east", "south"):
            f.rect(0, 0, f.w, .6, gold)
            for i in range(int(f.w)):
                f.ell(i + .5, f.h * .6, .22, .22, hi)
    m.flat((0, 13), (8, 2, 8), base)
    m.save("bell/bell_body")


# ---------------------------------------------------------------- Kaido's dragon form
AZURE, AZURE_LO, AZURE_HI = hexc("#3f7fd4"), hexc("#2a5aa0"), hexc("#7fb2ee")
BELLY, BELLY_LO = hexc("#f2e2b4"), hexc("#c8b080")
MANE, HORN, HORN_LO = hexc("#f6f6f2"), hexc("#f2d36a"), hexc("#b8962c")


class Big(Mob):
    def __init__(self, w, h, s):
        self.sheet = Sheet(w, h, s)


def dragon():
    m = Big(256, 256, 4)
    rng = random.Random(9)

    def scaly(name, f, belly="bottom"):
        if name == belly:
            f.rect(0, 0, f.w, f.h, BELLY)
            step = 3 if f.h > 10 else 1.5
            y = step
            while y < f.h:
                f.line([(0, y), (f.w, y)], .25, BELLY_LO, taper=False)
                y += step
            return
        f.rect(0, 0, f.w, f.h, AZURE)
        scales(f, AZURE_LO, size=2.2 if f.w > 20 else 1.4, w=.22)
        if name == "top":
            f.rect(0, 0, f.w, f.h, AZURE_LO)
            scales(f, dark(AZURE_LO, .8), size=2.2 if f.w > 20 else 1.4, w=.22)
        elif name in ("west", "east", "north", "south") and f.h >= 8:
            f.rect(0, f.h * .82, f.w, f.h, BELLY)
            f.line([(0, f.h * .82), (f.w, f.h * .82)], .3, BELLY_LO, taper=False)

    m.flat((0, 0), (24, 24, 64), scaly)  # body
    for uv, d in (((192, 104), (10, 10, 10)), ((112, 104), (8, 24, 8)), ((226, 138), (6, 24, 6)), ((0, 0), (16, 32, 16)), ((196, 0), (12, 32, 12))):
        m.flat(uv, d, scaly)

    def foot(name, f):
        scaly(name, f)
        if name == "north":
            for i in range(3):
                x = f.w * (i + .5) / 3
                f.poly([(x - .8, f.h * .3), (x + .8, f.h * .3), (x, f.h)], HORN)
    m.flat((144, 104), (8, 4, 16), foot)
    m.flat((112, 0), (18, 6, 24), foot)

    def mane(name, f):  # the spines become white mane tufts
        f.rect(0, 0, f.w, f.h, MANE)
        if name in ("west", "east"):
            for i in range(int(f.w)):
                f.line([(i + .2, f.h), (i + .9, f.h * .3), (i + .4, 0)], .18, hexc("#c8ccd6"))
    m.flat((220, 53), (2, 6, 12), mane)
    m.flat((48, 0), (2, 4, 6), mane)

    def skull(name, f):
        scaly(name, f)
        if name in ("west", "east"):  # eye near the front edge, mane at the back
            front = f.w - 4 if name == "west" else 4
            f.ell(front, 6.5, 2.4, 1.6, INK)
            f.ell(front, 6.5, 2.0, 1.25, hexc("#ffd83a"))
            f.ell(front, 6.5, .5, 1.1, INK)
            f.line([(front - 3, 4.4), (front, 4.0), (front + 3, 4.6)], .7, INK)
            back = 0 if name == "west" else f.w - 5
            f.rect(back, 0, back + 5, f.h, MANE)
            for y in range(0, int(f.h), 2):
                f.line([(back, y), (back + 5, y + 1)], .3, hexc("#c8ccd6"), taper=False)
        if name == "north":
            f.rect(0, f.h * .6, f.w, f.h, AZURE_HI)
    m.flat((112, 30), (16, 16, 16), skull)

    def snout(name, f):
        scaly(name, f)
        if name in ("west", "east"):
            f.line([(0, f.h - 1), (f.w, f.h - 1)], .5, INK, taper=False)
            for i in range(7):
                x = 1 + i * 2
                f.poly([(x, f.h - 1), (x + 1, f.h - 1), (x + .5, f.h - .1)], WHITE)
            f.line([(f.w * .2, 2), (f.w * .55, 1.2), (f.w * .9, 2.6)], .55, hexc("#ffcf3a"))  # a whisker
        if name == "north":
            f.ell(f.w * .3, 1.6, .9, .7, INK)
            f.ell(f.w * .7, 1.6, .9, .7, INK)
    m.flat((176, 44), (12, 5, 16), snout)

    def jaw(name, f):
        scaly(name, f)
        if name in ("west", "east"):
            for i in range(7):
                x = 1 + i * 2
                f.poly([(x, 0), (x + 1, 0), (x + .5, .9)], WHITE)
        if name == "bottom":  # a white beard under the chin
            f.rect(0, 0, f.w, f.h, MANE)
            for x in range(int(f.w)):
                f.line([(x + .5, 0), (x + .3, f.h)], .2, hexc("#c8ccd6"), taper=False)
    m.flat((176, 65), (12, 4, 16), jaw)

    def horn(name, f):
        f.rect(0, 0, f.w, f.h, HORN)
        f.rect(f.w * .6, 0, f.w, f.h, HORN_LO)
        f.line([(0, f.h * .3), (f.w, f.h * .5)], .25, HORN_LO, taper=False)
    m.flat((0, 0), (2, 4, 6), horn)
    m.flat((112, 0), (2, 2, 4), lambda n, f: f.rect(0, 0, f.w, f.h, dark(AZURE, .5)))

    # wings: azure bones, and clouds where the membranes were
    m.flat((112, 88), (56, 8, 8), scaly)
    m.flat((112, 136), (56, 4, 4), scaly)
    for v in (88, 144):
        for u in (0, 56):
            f = m.sheet.face((u, v, 56, 56))
            cr = random.Random(u * 7 + v)
            for _ in range(16):
                x, y, r = cr.uniform(4, 52), cr.uniform(3, 30), cr.uniform(5, 10)
                f.ell(x, y, r + .6, r * .7 + .6, hexc("#b8c4d8"))
            for _ in range(16):
                x, y, r = cr.uniform(4, 52), cr.uniform(3, 28), cr.uniform(4, 9)
                f.ell(x, y, r, r * .7, WHITE if u == 0 else hexc("#e8eef8"))
            m.sheet.put((u, v, 56, 56), f)
    m.save("enderdragon/dragon")
    # the glowing eyes, placed where the new face has them
    e = Big(256, 256, 4)
    r = rects((112, 30), (16, 16, 16))
    for name, front in (("west", 16 - 4), ("east", 4)):
        f = e.sheet.face(r[name])
        f.ell(front, 6.5, 1.8, 1.1, hexc("#ffcf3a"))
        f.ell(front, 6.5, .45, 1.0, (0, 0, 0, 0))
        e.sheet.put(r[name], f)
    e.save("enderdragon/dragon_eyes")


# ---------------------------------------------------------------- Laboon (dolphin)
WHALE, WHALE_LO, WHALE_BELLY = hexc("#6f84a8"), hexc("#4f6286"), hexc("#e6ecf2")


def crude_jolly_roger(f, cx, cy, s):
    """Luffy's painting on Laboon's forehead: wobbly skull, crossbones, a straw hat."""
    for d in (-1, 1):
        f.line([(cx - 1.6 * s, cy + d * 1.2 * s), (cx + 1.6 * s, cy - d * 1.0 * s)], .45 * s, INK)
    f.ell(cx, cy - .1 * s, 1.15 * s, 1.0 * s, INK)
    f.ell(cx - .4 * s, cy - .2 * s, .28 * s, .3 * s, WHALE)
    f.ell(cx + .45 * s, cy - .15 * s, .24 * s, .3 * s, WHALE)
    f.poly([(cx - 1.3 * s, cy - .9 * s), (cx + 1.4 * s, cy - 1.0 * s), (cx + 1.0 * s, cy - 1.5 * s), (cx - .9 * s, cy - 1.5 * s)], INK)


def laboon(rel, L):
    m = Mob()
    k = L["k"]

    def skin(name, f):
        f.rect(0, 0, f.w, f.h, WHALE)
        if name == "bottom":
            f.rect(0, 0, f.w, f.h, WHALE_BELLY)
            for x in range(1, int(f.w)):
                f.line([(x, 0), (x, f.h)], .1, hexc("#b8c4d0"), taper=False)
        elif name in ("west", "east", "north", "south"):
            f.rect(0, f.h * .62, f.w, f.h, WHALE_BELLY)
            f.line([(0, f.h * .62), (f.w, f.h * .62)], .14, WHALE_LO, taper=False)
        elif name == "top":
            f.rect(0, 0, f.w, f.h, WHALE_LO)

    m.flat(*L["body"], skin)
    m.flat(*L["tail"], skin)

    def head(name, f):
        skin(name, f)
        if name == "north":  # the forehead with Luffy's Jolly Roger
            crude_jolly_roger(f, f.w / 2, f.h * .36, .85 * k)
        if name == "top":
            crude_jolly_roger(f, f.w / 2, f.h * .5, .8 * k)
            stitches(f, [(f.w * .15, f.h * .2), (f.w * .4, f.h * .05)], tick=.4 * k, gap=.45 * k)
        if name in ("west", "east"):  # small eyes, and old scars
            x = f.w * .7 if name == "west" else f.w * .3
            f.ell(x, f.h * .42, .45 * k, .45 * k, INK)
            f.ell(x - .12, f.h * .37, .14 * k, .14 * k, WHITE)
            f.line([(f.w * .15, f.h * .2), (f.w * .5, f.h * .3)], .14, WHALE_LO, taper=False)
    m.flat(*L["head"], head)
    m.flat(*L["nose"], lambda n, f: (skin(n, f), f.line([(0, f.h * .7), (f.w, f.h * .7)], .12, INK, taper=False) if n in ("west", "east", "north") else None))
    for uv, d in L["fins"]:
        m.flat(uv, d, lambda n, f: f.rect(0, 0, f.w, f.h, WHALE_LO))
    m.flat(*L["tail_fin"], lambda n, f: f.rect(0, 0, f.w, f.h, WHALE_LO if n != "bottom" else WHALE))
    m.save(rel)


LABOON = dict(body=((22, 0), (8, 7, 13)), head=((0, 0), (8, 7, 6)), nose=((0, 13), (2, 2, 4)), fins=[((48, 20), (1, 4, 7)), ((51, 0), (1, 4, 5))],
              tail=((0, 19), (4, 5, 11)), tail_fin=((19, 20), (10, 1, 6)), k=1.0)
LABOON_BABY = dict(body=((20, 0), (6, 5, 8)), head=((0, 0), (6, 5, 4)), nose=((0, 9), (2, 2, 2)), fins=[((34, 18), (1, 3, 6)), ((48, 18), (1, 3, 6)), ((42, 0), (1, 3, 4))],
                   tail=((0, 13), (4, 3, 7)), tail_fin=((22, 13), (8, 1, 4)), k=.75)

# lang (gen_words.py writes them): boats and the two creatures; the story blocks keep their names
NAMES = {"item.minecraft.oak_boat": "Going Merry", "item.minecraft.oak_chest_boat": "Going Merry with Chest",
         "entity.minecraft.oak_boat": "Going Merry", "entity.minecraft.oak_chest_boat": "Going Merry with Chest",
         "item.minecraft.dark_oak_boat": "Marine Boat", "item.minecraft.dark_oak_chest_boat": "Marine Boat with Chest",
         "entity.minecraft.dark_oak_boat": "Marine Boat", "entity.minecraft.dark_oak_chest_boat": "Marine Boat with Chest",
         "item.minecraft.bamboo_raft": "Barrel Raft", "item.minecraft.bamboo_chest_raft": "Barrel Raft with Chest",
         "entity.minecraft.bamboo_raft": "Barrel Raft", "entity.minecraft.bamboo_chest_raft": "Barrel Raft with Chest",
         "entity.minecraft.ender_dragon": "Kaido", "item.minecraft.ender_dragon_spawn_egg": "Kaido Spawn Egg",
         "entity.minecraft.dolphin": "Laboon", "item.minecraft.dolphin_spawn_egg": "Laboon Spawn Egg"}


def main():
    n = write_renames()
    for wood in SHIPS:
        raft = wood == "bamboo"
        for chest in (False, True):
            boat_entity(wood, chest, raft)
            item = f"{wood}_{'chest_' if chest else ''}{'raft' if raft else 'boat'}"
            boat_item(wood, chest).save(ITEMS / f"{item}.png")
    BLOCKS.mkdir(parents=True, exist_ok=True)
    mikan_leaves().save(BLOCKS / "flowering_azalea_leaves.png")
    sake_barrel().save(BLOCKS / "barrel_top.png")
    skull_pumpkin(False).save(BLOCKS / "carved_pumpkin.png")
    skull_pumpkin(True).save(BLOCKS / "jack_o_lantern.png")
    resin_log().save(BLOCKS / "mangrove_log.png")
    golden_bell()
    dragon()
    laboon("dolphin/dolphin", LABOON)
    laboon("dolphin/dolphin_baby", LABOON_BABY)
    print(f"renames for {n} swords, mace, bow and leather helmet; 6 boats and icons; 5 story blocks and the bell; Kaido; Laboon")


if __name__ == "__main__":
    main()
