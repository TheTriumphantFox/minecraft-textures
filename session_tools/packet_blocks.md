# Full One Piece style pack, run 1: the engine and all 1,300 block textures

## Goal
`one_piece_sample/` holds 21 hand-drawn block textures in a One Piece-inspired manga style. Extend it to every
block texture in Minecraft 26.3: redraw the families that have a recipe, and run everything else through a new
"ink filter" that turns vanilla art into flat colour, brush ink and hatching. A later run will reuse the filter for
items, mobs and the interface, so build it cleanly. Style only: no characters, logos or art from the series.

## Where
Working directory: `/home/hm/Projects/minecraft-textures/one_piece_sample`
Run Python with `PYTHONDONTWRITEBYTECODE=1`.

You may write ONLY:
- `gen_onepiece.py` (only to add palette and seed parameters; see below)
- `op_filter.py`, `op_families.py`, `gen_op.py`, `op_routes.json` (new)
- `pack/` , `review/` (new), `OnePiece-Style-Full-128.zip` (new)

Read-only: `tools/` (`check_pack.py`, `op_recipes.json`, `tinted_blocks.txt`, `hand.md5`),
`~/Projects/minecraft-reference/26.3/block/` and `~/.minecraft/versions/26.3/26.3.jar` (vanilla art and metadata),
`../anime_sample/gen_anime.py` (imported by `gen_onepiece.py`). Do not edit anything in the parent project.
Do not edit `tools/check_pack.py`. If you think it is wrong, stop and say why.
Do not write `OnePiece-Style-Sample-128.zip`. Do not install anything; numpy, scipy and PIL are present.

## Read first
`gen_onepiece.py` (the style in code: `brush`, `inked`, `hatch`, and every recipe), and `tools/check_pack.py`.

## Output rules (all enforced by the check)
- Output size is exactly vanilla's width and height times 8 (16x16 becomes 128x128, 32x32 becomes 256x256, a 16x512
  strip becomes 128x4096). Animated strips keep their frame count.
- Copy vanilla's `.png.mcmeta` verbatim for every texture that has one. Never add one vanilla lacks.
- A fully opaque vanilla texture stays fully opaque, in every frame. Vanilla alpha of only 0 and 255 stays only 0 and 255.
  Translucent vanilla textures keep their alpha.
- A greyscale vanilla texture stays greyscale, because the game tints it. Ink is fine; it is grey.
- The 21 files in `tools/hand.md5` must stay byte-identical. `gen_op.py` regenerates them through their original
  functions, with default arguments. Any new parameter you add to `gen_onepiece.py` defaults to the current value.
- All randomness is seeded from `zlib.crc32(name)`, never Python's `hash()`. A re-render is byte-identical. Use a
  `multiprocessing.Pool` of 10 workers at most, with one seed per texture.

## `gen_op.py` interface
```
python3 gen_op.py                                  # everything in scope, writes pack/, op_routes.json, the zip, review/
python3 gen_op.py --only block/oak_door_top,block/stone_bricks --out DIR   # writes DIR/block/oak_door_top.png ...
```
`--only` entries are `<category>/<path>` with no `.png`. It must work for any category key, because run 2 adds more.
For run 1, `SCALE = {"block": 8}` and the target list is every PNG under `assets/minecraft/textures/block/` in the jar
(1,300 names). Keep the existing `colormap/grass.png`, `colormap/foliage.png` and `pack.mcmeta`; change the
description to `"One Piece style blocks and more (unofficial)"`. `op_routes.json` maps `"block/<name>"` to `"hand"`,
`"family"` or `"filter"`. Build the zip with `pack.mcmeta` at its root, mirroring `pack/` exactly.

## Routing, first match wins
`tools/op_recipes.json` maps each name to `[recipe, old_route]`.
1. Name in `tools/hand.md5` -> `hand`.
2. `family` when the recipe and old route are listed in the table below.
3. Otherwise `filter`.

| recipe, old_route | family recipe |
|---|---|
| planks, match | `planks` |
| bark, match | `bark` (5 lines) |
| stripped, match | `bark` (3 lines, palette lightened by 12%) |
| endgrain, match | `log_top` |
| leaves, leaf | `leaves` (`flowers=True` only for `flowering_azalea_leaves`) |
| rock, match | `stone_canvas` |
| bricks, match | `bricks` |
| cobble, match | `cobblestone` |
| ore, match | new `ore` |
| concrete, match | new `concrete` |
| wool, match | new `wool` |
| powder, match | new `powder` |
| terracotta, match | new `terracotta` |
| sediment, match | `dirt_canvas` |

## Family palette, derived from vanilla (`op_families.py`)
`pal(name)`: take the median colour of vanilla's opaque pixels in the top frame. Then:
- `base`: if its HSV saturation is above .06, multiply saturation by 1.25 and value by 1.05 (clamp). Otherwise leave it.
- `hi`: base mixed 35% toward white.
- `lo`: base multiplied by .74.
Parameterise the existing recipes with these. Where a recipe uses three tone variants, derive them by value x.96, x1 and
x1.04. Ink stays `INK`. Mortar in `bricks` is base mixed 70% toward `#efd9ae`.
`leaves`: if the name is in `tools/tinted_blocks.txt` use the grey tones of `oak_leaves`; otherwise use `pal`.

New recipes, all seamless, 128x128, with `seed = crc32(name)`:
- `ore`: `stone_canvas` with `pal` taken from vanilla's lowest-saturation 60% of pixels, then 4 gems placed as in
  `diamond_ore`, coloured from the mean of vanilla's highest-saturation 15% of pixels, with `light` mixed 60% to white,
  `dark` x.6, and one white star. If that mean has saturation below .12 (coal, iron-like greys), use the lightest 15% instead.
- `concrete`: flat `base`, 3 flat `lo` wobbly blobs at 7% of the area each, one `brush` crack, one `hatch`.
- `terracotta`: flat `base`, 2 wide horizontal `hi` bands with wavy edges (period = tile), 2 `brush` lines, 2 `hatch`.
- `wool`: `leaves` geometry with `lo` backing, `mid=base`, no transparent gaps, no flowers: fully opaque puffs.
- `powder`: flat `base`, 30 round specks radius 1-2.5 px at 128 in `lo` and `hi`, 3 `hatch` clusters.

## The ink filter (`op_filter.py`)
`ink_filter(rgba_frame_list, scale, seed, wrap)` returns frames. Work at scale x2 and reduce with BOX to scale, except
binary alpha, which is thresholded at 128 after reducing.
1. **Palette.** One palette per texture, computed across all frames so animation does not flicker. Median-cut vanilla's
   opaque pixels (`Image.quantize`, method 0) into `k = min(5, unique colours)` tones.
2. **Smooth regions.** Label each pixel with its palette index. For each index, upscale the one-hot mask with bicubic,
   gaussian-blur by `.3 * scale` px, and take the argmax across indices. This gives rounded flat shapes instead of pixel
   stair-steps. Transparent vanilla pixels are a label of their own only when alpha is binary.
3. **Alpha.** Binary alpha: the transparent label's region is the alpha. Translucent vanilla: nearest-upscale alpha.
4. **Colour.** Per palette tone, with HSV saturation above .06: saturation x1.25, value x1.05. Otherwise keep it exactly grey.
5. **Ink.** An ink edge lies between two labels whose palette tones differ in luma by more than 28 (0-255), and along the
   silhouette, inside the visible area. Use `scipy.ndimage.distance_transform_edt` from the edge mask; ink where distance
   is below `w(x,y) = w0 * (.55 + .9 * n(x,y))`, where `n` is low-frequency seeded noise in 0-1 and `w0 = .16 * scale` px.
   That varies the line weight like a brush. Colour `INK` (#15110f), or, for greyscale textures, grey 28 so they stay grey.
6. **Hatching.** In the darkest tone's region only, if it covers over 6% of the visible area: diagonal strokes where
   `((x + y) mod p) < .22 * p`, `p = .75 * scale` px, kept only where a second low-frequency noise exceeds .55.
   Clip away from ink. Same colour rule as ink.
7. **Bleed.** Under alpha 0, fill RGB from the nearest visible pixel, so mipmaps do not get dark fringes.
Noise fields are made once per texture so animated frames do not boil. `wrap=True` when the top frame is fully opaque:
every blur, distance transform and noise field must wrap (pad with `mode="wrap"`, crop afterwards), so tiling textures
still tile. Otherwise `wrap=False`.

## Contact sheets for review (in `review/`)
`sheet_<group>.png`, up to 64 textures at 128 px with name labels, on a mid-blue background, first frame only.
Groups, by recipe: `family` (a sample across all 14 family recipes), `machine`, `door`, `bed_sign` (bed, sign),
`plant` (crop, flower, sapling, grass, coral), `misc` (a sample of the rest, including fire, water, lava, nether_portal,
redstone wire, rails, torches, glass). Look at each sheet yourself and report anything that reads badly: mud, unreadable
shapes, ink swamping a small sprite. Fix what the plan lets you fix by tuning `w0`, `k` or the luma threshold, globally or
for a named small-sprite case, and state what you changed.

## Acceptance
```
python3 tools/check_pack.py --cats block
```
must end `RESULT OK`. Then run `python3 gen_op.py --only block/oak_door_top --out /tmp/...` is not needed separately; the
check does it. Report: the check's output, route counts, full-run time, and your findings from the sheets.

## Don'ts
No git. No network. No edits outside the list above. Do not weaken a rule to pass the check: if a texture legitimately
cannot meet a rule, name it in your report and stop rather than special-casing the check.
