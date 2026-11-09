# Full One Piece style pack, run 2: items, mobs, particles, paintings, effects, sky, interface

## Goal
Extend `gen_op.py` from blocks to every other texture category, using the existing ink filter with per-category settings
that are already written. The user asked for "tools, weapons, villagers, everything". This is wiring and a big render, not
art direction: do not retune the filter's logic.

## Where
Working directory: `/home/hm/Projects/minecraft-textures/one_piece_sample`. Run Python with `PYTHONDONTWRITEBYTECODE=1`.

You may write ONLY: `gen_op.py`, `op_routes.json`, `pack/`, `review/`, `OnePiece-Style-Full-128.zip`.

Read-only, do not edit: `op_filter.py`, `op_families.py`, `gen_onepiece.py`, `gen_mobs.py`, `hand_mobs/`, `tools/`. If you
think `op_filter.py` or the check is wrong, stop and say why.

## Read first
`op_filter.py` (I changed it after your last run: `protect_rare`, `despeckle`, `small_features`, `CATEGORY`, `hatching`),
your `gen_op.py`, and `tools/check_pack.py`.

## What to build
1. In `gen_op.py`, set:
   `SCALE = {"block": 8, "item": 8, "entity": 4, "particle": 4, "painting": 4, "mob_effect": 4, "gui": 4, "environment": 4}`
2. The target list for each category is every PNG under `assets/minecraft/textures/<category>/`, at any depth, in the jar.
   Use the same scope as `in_scope()` in `tools/check_pack.py`: `environment` means `environment/celestial/` only, and
   `gui/title/background/` is left out. Import nothing from `tools/`; repeat the two rules in `gen_op.py`.
   Do not write anything for font, map, palettes, trims, effect, misc or other environment files: vanilla's files stay in use.
3. Routes, first match wins. `op_routes.json` keys become `"<category>/<path>"` (blocks already are):
   - The file exists at `hand_mobs/<category>/<path>.png`: route `hand`. Copy it byte for byte. These are the 12 cow and
     chicken textures. Mooshrooms have no hand file and go through the filter.
   - Blocks: routed as they are now.
   - Everything else: route `filter`, calling `op_filter.ink_filter(frames, scale, seed, wrap, tinted=False, **op_filter.CATEGORY[cat])`.
     For blocks keep your current call, with `**op_filter.CATEGORY["block"]`, which is empty.
4. The seed is `zlib.crc32` of the full `<category>/<path>` for non-block categories. Block seeds stay as they are, so block
   output does not change. Names repeat across categories and folders, which is why the full path matters.
5. Frames: split a strip into frames by vanilla's `.png.mcmeta` animation exactly as for blocks. If the animation block gives
   an explicit `width` or `height`, the frame size is that, not a square. Two entity and four gui files do this.
6. `.png.mcmeta`: copy vanilla's verbatim for every texture in scope that has one, with one exception: if its `animation`
   block has an explicit `width` or `height`, multiply just those numbers by the category's scale, because they count pixels.
   Do not change `gui` scaling blocks (`nine_slice`, `stretch`, `tile`): their sizes are logical, not pixels.
7. Wrap: `True` only for blocks, as now. Every other category is `False`, even when opaque.
8. Keep `--only` working for all categories, for example `--only item/iron_sword,entity/villager/villager,gui/sprites/hud/heart/full`.
   A full run still writes everything, the routes file, the zip and the sheets. `pack.mcmeta` keeps its current content.
9. Use the same `multiprocessing.Pool` of at most 10 workers. Some entity and gui textures are large, so watch memory:
   if the machine has under 6 GB available, drop to 5 workers. Check with `free -g` before a full run.

## Contact sheets (in `review/`)
Keep the six block sheets. Add these, with name labels, at most 64 textures each, first frame only, on the mid-blue background,
each texture scaled to 128 px on its longest side (use NEAREST when scaling up, BOX when scaling down):
- `sheet_tools.png`: every `item/*_sword`, `*_pickaxe`, `*_axe`, `*_shovel`, `*_hoe`, plus `item/mace`, `item/trident`, `item/bow`, `item/crossbow_standby`, `item/shield`-like names that exist.
- `sheet_armor_food.png`: a sample of `item/*_helmet`, `*_chestplate`, `*_leggings`, `*_boots`, plus food (`apple`, `bread`, `cooked_beef`, and similar).
- `sheet_items.png`: a sample of the remaining items, including `diamond`, `emerald`, `potion`, `clock_00`, `compass_00`, `book`, `spawn` eggs.
- `sheet_villagers.png`: everything under `entity/villager/` and `entity/zombie_villager/`.
- `sheet_mobs.png`: a sample of common mobs: zombie, skeleton, creeper, pig, sheep, wolf, spider, enderman, iron golem, cat, horse, and the player skins.
- `sheet_entity_misc.png`: chests, signs, boats, minecarts, shulker, banner base, armour under `entity/equipment/`.
- `sheet_gui.png`: `gui/sprites/hud/heart/*`, `gui/sprites/hud/food_*`, hotbar, `gui/sprites/widget/button*`, `gui/container/inventory`, `gui/container/crafting_table`.
- `sheet_other.png`: a sample of particles, paintings, mob effects, and the sun and moon.
Look at each new sheet and report what reads badly. Name textures; do not fix art by editing the filter.

## Acceptance
```
python3 tools/check_pack.py --cats all
```
must end `RESULT OK`. Report the check's output, per-category route counts, the full-run time, the zip's size, and your
findings from the sheets. Also list, from the jar, how many PNGs each left-out category has, so I can report it to the user.

## Don'ts
No git, no network, no installs. No edits outside the list above. Do not weaken a rule to pass the check: if a texture
legitimately cannot meet a rule, name it in your report and stop rather than special-casing around it. Do not copy anything
into `~/.minecraft`.
