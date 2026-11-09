"""Build the new gallery sections for the One Piece preview page and splice them into the live page."""
import base64
import html
import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = Path("/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures")
JAR = zipfile.ZipFile(Path.home() / "Projects/minecraft-reference/26.3/client.jar")
SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])


def van(path):
    return Image.open(io.BytesIO(JAR.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def op(path):
    return Image.open(PACK / f"{path}.png").convert("RGBA")


def uri(im, jpeg=False):
    b = io.BytesIO()
    if jpeg:
        im.convert("RGB").save(b, "JPEG", quality=88)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def frame0(im):
    return im.crop((0, 0, im.width, im.width)) if im.height > im.width else im


def tint(im, col):
    a = np.asarray(im, dtype=np.float32).copy()
    a[..., :3] *= np.array(col, dtype=np.float32) / 255
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def esc(s):
    return html.escape(s, quote=True)


def label(name):
    return name.replace("_", " ").capitalize()


def swap_img(o, v, alt, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<img{c} alt="{esc(alt)}" title="{esc(alt)}" src="{o}" data-alt="{v}">'


def toggle(sid):
    return (f'<div class="group" role="group" aria-label="Texture set">'
            f'<button type="button" data-set="op" aria-pressed="true">One Piece style</button>'
            f'<button type="button" data-set="van" aria-pressed="false">Vanilla</button></div>')


# ---------------- items
ITEMS = """diamond_sword iron_pickaxe golden_axe netherite_shovel wooden_hoe iron_spear bow crossbow_standby trident mace
fishing_rod flint_and_steel shears compass_16 clock_00 spyglass brush bucket water_bucket milk_bucket
apple golden_apple bread cooked_beef cooked_chicken cake cookie melon_slice carrot baked_potato wheat egg cod salmon pufferfish glow_berries honey_bottle
iron_ingot gold_ingot diamond emerald netherite_ingot redstone lapis_lazuli coal
ender_pearl ender_eye blaze_rod nether_star heart_of_the_sea totem_of_undying experience_bottle POTION
filled_map book enchanted_book name_tag lead saddle minecart oak_boat music_disc_cat goat_horn firework_rocket
iron_chestplate diamond_helmet golden_boots turtle_helmet elytra chicken_spawn_egg cow_spawn_egg oak_door""".split()
HEALING = (0xF8, 0x24, 0x23)


def item(read, n):
    if n == "POTION":
        im = tint(read("item/potion_overlay"), HEALING)
        im.alpha_composite(read("item/potion"))
        return im
    return frame0(read(f"item/{n}"))


slots = []
for n in ITEMS:
    name = "Potion of healing" if n == "POTION" else label(n.replace("_standby", "").replace("_16", "").replace("_00", ""))
    slots.append(swap_img(uri(item(op, n)), uri(item(van, n)), name))
items_html = f'''
  <section class="stack swap" data-show="op">
    <div class="swap-head"><h2>Items, drawn by hand</h2>{toggle("items")}</div>
    <p>All 830 items are now drawn as clean shapes with brush ink and flat cel shading, instead of being filtered up from the 16×16 art. Chickens and cows keep the theme on their spawn eggs. Here are {len(ITEMS)} of them; switch to vanilla to compare.</p>
    <div class="slots">{"".join(slots)}</div>
    <p class="note">The potion shows its healing colour. In the game it gets that colour, and the compass and clock their animation, exactly as vanilla does.</p>
  </section>
'''

# ---------------- doors and trapdoors
DOORS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "bamboo",
         "crimson", "warped", "poplar", "iron", "copper", "exposed_copper", "weathered_copper", "oxidized_copper"]


def door(read, w):
    top, bot = frame0(read(f"block/{w}_door_top")), frame0(read(f"block/{w}_door_bottom"))
    s = top.width
    im = Image.new("RGBA", (s, 2 * s))
    im.paste(top, (0, 0))
    im.paste(bot, (0, s))
    return im


figs = []
for w in DOORS:
    nm = label(w)
    d = swap_img(uri(door(op, w)), uri(door(van, w)), f"{nm} door")
    t = ""
    if (PACK / f"block/{w}_trapdoor.png").exists():
        t = swap_img(uri(frame0(op(f"block/{w}_trapdoor"))), uri(frame0(van(f"block/{w}_trapdoor"))), f"{nm} trapdoor", "trap")
    figs.append(f'<figure><div class="doorset">{d}{t}</div><figcaption><span>{nm}</span></figcaption></figure>')
doors_html = f'''
  <section class="stack swap" data-show="op">
    <div class="swap-head"><h2>Doors and trapdoors</h2>{toggle("doors")}</div>
    <p>Each door is drawn as its top half over its bottom half, with the trapdoor beside it. Boards and metal run right to the edge of the block, with no frame around them.</p>
    <div class="doors">{"".join(figs)}</div>
    <p class="note">Windows stop 3 vanilla pixels short of the edge, because the game paints a door's thin sides from that outer strip and a hole there would leave gaps in the side. The iron trapdoor still uses the ink filter.</p>
  </section>
'''

# ---------------- machines and workstations
MACHINES = ["crafting_table_front", "furnace_front_on", "blast_furnace_front", "smoker_front_on", "dispenser_front", "dropper_front",
            "observer_front", "piston_side", "piston_top_sticky", "crafter_north", "jukebox_side", "note_block", "barrel_side",
            "barrel_top", "loom_front", "cartography_table_top", "fletching_table_top", "smithing_table_front", "beehive_front_honey",
            "bee_nest_front", "bookshelf", "tnt_side", "target_side", "redstone_lamp_on", "lodestone_side", "anvil_top",
            "carved_pumpkin", "jack_o_lantern"]
tiles = []
for m in MACHINES:
    nm = label(m.replace("_front_on", "_front").replace("_front", "").replace("_side", "").replace("_top", " top")
               .replace("_north", "").replace("_on", "")).replace("Piston sticky top", "Sticky piston")
    if m == "furnace_front_on" or m == "smoker_front_on" or m == "redstone_lamp_on":
        nm += ", lit"
    if m == "beehive_front_honey":
        nm = "Beehive, full"
    if m == "piston_top_sticky":
        nm = "Sticky piston"
    if m == "anvil_top":
        nm = "Anvil top"
    nm = {"Tnt": "TNT", "Jack o lantern": "Jack o'lantern"}.get(nm, nm)
    img = swap_img(uri(frame0(op(f"block/{m}"))), uri(frame0(van(f"block/{m}"))), nm)
    tiles.append(f'<figure>{img}<figcaption><span>{esc(nm)}</span></figcaption></figure>')
mach_html = f'''
  <section class="stack swap" data-show="op">
    <div class="swap-head"><h2>Machines and workstations</h2>{toggle("machines")}</div>
    <p>165 block textures are now hand-drawn: the doors and trapdoors above, plus every full-cube machine and workstation, including their lit, triggered and honey states.</p>
    <div class="machines">{"".join(tiles)}</div>
    <p class="note">Blocks whose 3D models cut exact pieces out of the texture, such as the hopper, cauldron, brewing stand, lectern, grindstone, stonecutter, composter, bell, campfire and enchanting table, still use the ink filter.</p>
  </section>
'''

# ---------------- HUD
ICON, STEP, GAP = 72, 64, 96


def hud(read, scale):
    def icon(p):
        im = read(f"gui/sprites/hud/{p}")
        return im.resize((ICON, ICON), Image.NEAREST) if im.width != ICON else im

    row = 9 * STEP + ICON
    W, H = 2 * row + GAP, ICON * 2 + 16
    im = Image.new("RGBA", (W, H), (0x8F, 0xB6, 0xF2, 255))
    y_arm, y_low = 0, ICON + 16
    for i in range(10):  # armour: 7 full, 1 half, 2 empty
        im.alpha_composite(icon("armor_full" if i < 7 else "armor_half" if i == 7 else "armor_empty"), (i * STEP, y_arm))
    for i in range(10):  # hearts: 8 full, 1 half, 1 empty
        im.alpha_composite(icon("heart/container"), (i * STEP, y_low))
        if i < 9:
            im.alpha_composite(icon("heart/full" if i < 8 else "heart/half"), (i * STEP, y_low))
    x0 = row + GAP
    for i in range(10):  # food fills from the right: 7 full, 1 half, 2 empty
        x = x0 + (9 - i) * STEP
        im.alpha_composite(icon("food_empty"), (x, y_low))
        if i < 8:
            im.alpha_composite(icon("food_full" if i < 7 else "food_half"), (x, y_low))
    return im


def variants(read):
    def icon(p):
        im = read(f"gui/sprites/hud/{p}")
        return im.resize((ICON, ICON), Image.NEAREST) if im.width != ICON else im

    names = ["full", "poisoned_full", "withered_full", "frozen_full", "absorbing_full", "hardcore_full", "vehicle_full"]
    im = Image.new("RGBA", (len(names) * (ICON + 32) - 32 + 2 * (ICON + 32), ICON), (0x8F, 0xB6, 0xF2, 255))
    for i, n in enumerate(names):
        c = "heart/vehicle_container" if n.startswith("vehicle") else "heart/container_hardcore" if "hardcore" in n else "heart/container"
        im.alpha_composite(icon(c), (i * (ICON + 32), 0))
        im.alpha_composite(icon(f"heart/{n}"), (i * (ICON + 32), 0))
    x = len(names) * (ICON + 32)
    im.alpha_composite(icon("food_empty_hunger"), (x, 0))
    im.alpha_composite(icon("food_full_hunger"), (x, 0))
    im.alpha_composite(icon("food_empty_hunger"), (x + ICON + 32, 0))
    im.alpha_composite(icon("food_half_hunger"), (x + ICON + 32, 0))
    return im


hud_html = f'''
  <section class="stack swap" data-show="op">
    <div class="swap-head"><h2>Health, armour and food</h2>{toggle("hud")}</div>
    <p>The hearts, armour and food icons are redrawn so they read at their real size of 9 pixels: a round inked heart, a chest plate, and the bone-in meat Luffy never stops eating.</p>
    <div class="hud">{swap_img(uri(hud(op, 1)), uri(hud(van, 8)), "Armour row above the health row, with the hunger row on the right, each partly full")}
    {swap_img(uri(variants(op)), uri(variants(van)), "Heart variants: normal, poisoned, withered, frozen, absorption, hardcore and mount health, then hunger-poisoned food full and half", "variants")}</div>
    <p class="note">Second row: poisoned, withered, frozen, absorption, hardcore and mount hearts, then food while you have Hunger. Shown here 8 times their size in the game.</p>
  </section>
'''

# ---------------- moon
PHASES = ["full_moon", "waning_gibbous", "third_quarter", "waning_crescent", "new_moon", "waxing_crescent", "first_quarter", "waxing_gibbous"]
SKY = np.array([0x0B, 0x14, 0x30], dtype=np.float32)


def moons(read):
    S, G = 128, 16
    out = np.zeros((S, len(PHASES) * (S + G) - G, 3), dtype=np.float32) + SKY
    for i, p in enumerate(PHASES):
        im = read(f"environment/celestial/moon/{p}")
        im = im.resize((S, S), Image.NEAREST) if im.width != S else im
        a = np.asarray(im, dtype=np.float32)
        out[:, i * (S + G): i * (S + G) + S] += a[..., :3] * (a[..., 3:] / 255)  # the sky adds the moon on top
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


moon_html = f'''
  <section class="stack swap" data-show="op">
    <div class="swap-head"><h2>The moon</h2>{toggle("moon")}</div>
    <p>All eight phases are redrawn as a pale cratered disc with a soft halo, added onto the night sky the way the game draws it. From the left: full, waning, new and waxing back to full.</p>
    <div class="moon">{swap_img(uri(moons(op)), uri(moons(van)), "The eight moon phases from full moon through new moon and back")}</div>
  </section>
'''

# ---------------- mobs (keep the filtered mob row from the old figure)
page = SRC.read_text()
lines = page.split("\n")
old = lines[143]
m = re.search(r'base64,([^"]+)"', old)
mob = Image.open(io.BytesIO(base64.b64decode(m.group(1))))
mob = mob.crop((0, 0, mob.width, 272))
mobs_html = f'''
  <section class="stack">
    <h2>Villagers and other mobs</h2>
    <figure style="overflow-x:auto"><img style="display:block;min-width:640px;width:100%;border:3px solid var(--rule)" alt="Three villagers in different outfits, an iron golem and a pig, all inked by the filter." src="{uri(mob, jpeg=True)}"></figure>
    <p class="note">Apart from the reindeer and Chopper, mobs still run through the ink filter over the vanilla skins.</p>
  </section>
'''

CSS = '''
/* new: swappable galleries */
.swap-head { display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: end; justify-content: space-between }
.swap > p:not(.note) { max-width: 65ch; color: var(--soft) }
.swap img { display: block }
.swap[data-show="van"] img { image-rendering: pixelated }
.slots { display: grid; grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); gap: 4px; padding: 8px; background: #c6c6c6; border: 3px solid var(--rule) }
.slots img { width: 100%; aspect-ratio: 1; padding: 14%; background: #8b8b8b; border: 3px solid; border-color: #373737 #ffffff #ffffff #373737 }
.doors { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 150px), 1fr)); gap: 20px }
.doorset { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; align-items: end; padding: 10px; background: #8fb6f2; border: 3px solid var(--rule) }
.doorset img { width: 100%; aspect-ratio: 1 / 2 }
.doorset img.trap { aspect-ratio: 1 }
.machines { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 112px), 1fr)); gap: 16px }
.machines img { width: 100%; aspect-ratio: 1; border: 3px solid var(--rule); background: #8fb6f2 }
.machines figcaption { font-size: .88rem; color: var(--soft) }
.hud, .moon { display: grid; gap: 16px; padding: 16px; border: 3px solid var(--rule); background: #8fb6f2; overflow-x: auto }
.hud img { width: 100%; min-width: 520px; max-width: 900px }
.hud img.variants { width: 72%; min-width: 380px }
.moon { background: #0b1430 }
.moon img { width: 100%; min-width: 640px }
'''

JS = '''<script>
// One Piece / vanilla switches on the galleries: each image keeps the other set in data-alt.
for (const sec of document.querySelectorAll('.swap')) {
  const btns = sec.querySelectorAll('.swap-head button');
  for (const b of btns) b.addEventListener('click', () => {
    if (sec.dataset.show === b.dataset.set) return;
    sec.dataset.show = b.dataset.set;
    for (const x of btns) x.setAttribute('aria-pressed', x === b);
    for (const img of sec.querySelectorAll('img[data-alt]')) { const s = img.src; img.src = img.dataset.alt; img.dataset.alt = s; }
  });
}
</script>'''

STATUS = ('    <p>The pack has 3,832 redrawn textures for 26.3: 1,300 blocks, 831 items, 743 mobs and other entities, 556 interface files, '
          '300 particles, 52 paintings, 40 effect icons and 10 sun and moon textures. 830 items, 165 blocks, the health, armour and food icons '
          'and the moon are drawn by hand as shapes. Paintings, plants, particles, effect icons and most mobs still use the ink filter over vanilla art. '
          'Fonts, maps, armour-trim colour keys and a few overlays stay vanilla, because the game reads them as data or layout. '
          'It passes the game\'s format check and our automated checks, but it hasn\'t been loaded in the game yet. The first things to check there '
          'are items held in the hand, the thin edges of doors, and the HUD icons at their real size.</p>')

# splice: replace the old "Tools, villagers and mobs" section (lines 142-146, 1-based) and the status paragraph
assert lines[142].strip() == '<h2>Tools, villagers and mobs</h2>' and lines[145].strip() == '</section>', lines[142]
assert lines[175].lstrip().startswith('<p>The pack now has 3,832')
lines[175] = STATUS
new_sections = items_html + doors_html + mach_html + hud_html + moon_html + mobs_html
lines[141:146] = [new_sections.strip("\n")]
page = "\n".join(lines)
assert page.count("</style>") >= 2
i = page.index("\n.status {")
page = page[:i] + "\n" + CSS + page[i:]
anchor = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>'
assert page.count(anchor) == 1
page = page.replace(anchor, JS + "\n" + anchor)
OUT.write_text(page)
print(f"page {OUT.stat().st_size / 1e6:.2f} MB")
