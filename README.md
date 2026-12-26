# Minecraft texture packs

Free resource packs for **Minecraft Java Edition**. The One Piece style pack also comes for **Bedrock** (phones and Windows).

**Download the One Piece pack:**
- **[Bedrock, for phones and Windows](https://github.com/TheTriumphantFox/minecraft-textures/releases/latest/download/OnePiece-Style-Full-128-Bedrock.mcpack)** (`.mcpack`, 20 MB)
- **[Java 26.4](https://github.com/TheTriumphantFox/minecraft-textures/releases/latest/download/OnePiece-Style-Full-128.zip)** (`.zip`, 19 MB)

Other versions and packs are in the [table below](#get-a-pack).

<p>
<img src="one_piece_sample/items_drawn_preview.png" height="160" alt="One Piece style items">
<img src="preview_grass.png" height="160" alt="Photoreal-256 grass block">
</p>

## Get a pack

| Pack | Look | For Minecraft | Download |
|---|---|---|---|
| **One Piece style** | Hand-drawn cartoon art with ink outlines | **26.4** | [OnePiece-Style-Full-128.zip](https://github.com/TheTriumphantFox/minecraft-textures/releases/latest/download/OnePiece-Style-Full-128.zip) (19 MB) |
| **One Piece style, 1.21.1** | The same art in softer colours; fine with NeoForge modpacks | **1.21 / 1.21.1** | [OnePiece-Style-Full-128-1.21.1.zip](https://github.com/TheTriumphantFox/minecraft-textures/releases/latest/download/OnePiece-Style-Full-128-1.21.1.zip) (14 MB) |
| **One Piece style, Bedrock** | The Java 26.4 pack converted for phones and Windows; new, not tried on every device yet | **Bedrock 1.26 or newer** | [OnePiece-Style-Full-128-Bedrock.mcpack](https://github.com/TheTriumphantFox/minecraft-textures/releases/latest/download/OnePiece-Style-Full-128-Bedrock.mcpack) (20 MB) |
| **Photoreal-256** | Realistic stone, wood, grass and ores at 256 px | **1.21.11 to 26.3** | [Photoreal-256.zip](https://github.com/TheTriumphantFox/minecraft-textures/releases/download/v1.0/Photoreal-256.zip) (112 MB) |
| **Anime sample** | Flat cel-shaded colour, only 21 blocks | **26.3** | [Anime-Sample-128.zip](https://github.com/TheTriumphantFox/minecraft-textures/releases/download/v1.0/Anime-Sample-128.zip) (0.2 MB) |

Your Minecraft version is shown in the bottom left of the title screen.

### Install

**Bedrock:** open the downloaded `.mcpack` and Minecraft imports it, then turn it on under **Settings > Global Resources**.

**Java:**

1. Click the download for your version. You get a `.zip` file; **don't unzip it**.
2. In Minecraft go to **Options > Resource Packs > Open Pack Folder**.
3. Drop the zip into the folder that opens.
4. Back in Minecraft, click the pack in the left list so it moves to the right, then **Done**.

Older builds and change notes are on the [Releases page](https://github.com/TheTriumphantFox/minecraft-textures/releases).

These are unofficial fan packs. Not affiliated with Mojang or Microsoft, or with Eiichiro Oda,
Shueisha or Toei Animation.

---

# Building the packs yourself

Every pack is built entirely by Python generators in this repo. Everything is seeded, so a
rebuild gives the same pack byte for byte.

**Not in git:** the built `pack/` folders, the zips, review contact sheets and anything copied
straight out of Mojang's client jar. The generators read the vanilla jar from
`~/Projects/minecraft-reference/<version>/client.jar` (download it from Mojang's version manifest;
`jar_urls.json` has two of the URLs).

Status: the One Piece 1.21.1 build has been checked in-game. Every pack passes the client's own
`pack.mcmeta` parser and the checks in `tools/` and `one_piece_sample/tools/`.

## One Piece style pack (`one_piece_sample/`)

| Script | What it does |
|---|---|
| `gen_onepiece.py` | The 21 pinned block samples and the block recipes the family route reuses |
| `gen_items.py`, `gen_items_more.py` | Draw 830 of the 831 item sprites; `--install` writes `hand_mobs/item/` |
| `gen_blocks.py` | Doors, trapdoors, full-cube machines, hearts, armor and food icons, the moon; `--install` writes `hand_mobs/` |
| `gen_blocks_more.py` | 80 block textures the recipe table got wrong (polished stones, pillars, cracked bricks, farmland, cut copper, torches...) and the decorated pot patterns; `--install` writes `hand_mobs/` |
| `gen_blocks_chiseled.py` | The chiseled blocks, each carved with a One Piece motif (ship's helm, Poneglyph, Alabasta's falcon and jackal, Franky's star, the Marine gull...), and the chiseled bookshelf; `--install` writes `hand_mobs/` |
| `gen_mobs.py` | The cow and chicken skins (reindeer cow, Chopper chicken) into `hand_mobs/entity/` |
| `gen_crew.py` | Villagers with a job as One Piece characters, pillagers and vindicators as Marines, into `hand_mobs/entity/`; needs the Noto Sans and Noto Serif CJK fonts |
| `gen_monsters.py` | Mobs recast from the series into `hand_mobs/entity/`: Thriller Bark zombies (zombie, husk, frostbite, zombie villager), fish-man drowned, Pacifista iron golem (its damage stages tear the clothes to show metal), Sea King guardians, Admiral Kizaru evoker, Matsuge camel (26.4 only: 1.21.1 paints the saddle into the camel's own sheet) |
| `gen_paintings.py` (with `op_faces.py`) | Every painting as One Piece: ten Wanted posters, eight small icons, 33 scenes, drawn at 8x into `hand_mobs/painting/` (`--install`) |
| `gen_flags.py` | The eight symbol banner and shield patterns as Jolly Rogers (one-colour grey masks the game dyes) into `hand_mobs/entity/` (`--install`) |
| `gen_treasure.py` | Items and archaeology from the series: emerald as Beri notes, compass and recovery compass as the Log Pose and Eternal Pose (all 64 frames), maps as sea charts, chorus fruit as the Mera Mera no Mi, name tag as a vivre card, the enchanted golden apple as the Gomu Gomu no Mi (its own texture and model, under `hand_text/`), the 23 sherds and their pot sides as One Piece motifs, and the Jolly Roger banner pattern items; runs after the item, block and flag scripts because it overwrites some of their files |
| `gen_story.py` | Tier 4: the Going Merry, Marine boat and barrel raft (with chests, and their icons), story blocks (mikan on flowering azalea, the sake mark on barrel lids, Jolly Roger pumpkins, Shandora's golden bell, Sabaody resin bubbles on mangrove logs), the ender dragon as Kaido's dragon form, the dolphin as Laboon, and the rename-to-reveal items below (26.4 only, under `hand_text/26.4/`) |
| `gen_words.py` | Lang names for what was redrawn (paintings, flags, recast mobs and their spawn eggs, tier 2 items and sherds) and the title-screen splashes (vanilla's plus ours), into `hand_text/<version>/` |
| `op_canvas.py` | The shared drawing kit for paintings and flags: ink-and-cel shapes on any canvas size, sky, sea, clouds, ships |
| `op_families.py`, `op_filter.py` | The palette-family routing table and the ink filter for everything not hand-drawn |
| `gen_op.py` | Builds the full 26.4 pack: `pack/`, `op_routes.json`, `review/` and the zip |
| `gen_op_1211.py` | Builds the 1.21.1 pack from the 1.21.1 jar, reusing 26.4 output where safe (run `gen_op.py` first) |
| `gen_op_bedrock.py` | Builds the Bedrock pack (`pack_bedrock/`, `OnePiece-Style-Full-128-Bedrock.mcpack`) from the finished 26.4 zip; see [Bedrock](#bedrock) |
| `tools/check_pack.py` | Scope and format checks for the built pack |
| `tools/check_bedrock.py`, `tools/bedrock_preview.py` | The same for the Bedrock pack, and a preview that draws its mobs on Mojang's own Bedrock models |

Build order: `gen_items.py --install`, `gen_items_more.py --install`, `gen_blocks.py --install`, `gen_blocks_more.py --install`, `gen_blocks_chiseled.py --install`,
`gen_mobs.py`, `gen_crew.py`, `gen_monsters.py`, `gen_paintings.py --install`, `gen_flags.py --install`, `gen_treasure.py`, `gen_story.py`, `gen_words.py`, then `gen_op.py`, then `gen_op_1211.py` and `gen_op_bedrock.py`.

### Rename to reveal (26.4 zip only)
Name an item in an anvil as written here (all lowercase or all capitals work too; other mixes don't), and it shows something else in the hand and the inventory:

| Item | Name | Shows |
|---|---|---|
| any sword | `Wado Ichimonji`, `Sandai Kitetsu`, `Shusui` or `Enma` | that katana |
| mace | `Kanabo` | Kaido's club |
| bow | `Kabuto` | Usopp's slingshot, with its own draw stages |
| leather helmet | `Straw Hat` | the straw hat (worn on the head it stays a leather helmet: worn armour can't follow a name) |

The 1.21.1 zip can't do this: its item models can't look at a name.

Still filtered rather than drawn: plants, coral, particles, effect icons, most mobs
(drawn so far: cow, chicken, villagers, pillager, vindicator, evoker, the zombie family, drowned, iron golem, guardians, camel, dolphin and ender dragon), machines whose models use exact texture regions (hopper, cauldron, brewing stand and
similar) and rare technical blocks.

### Bedrock

`python3 gen_op_bedrock.py` (after `gen_op.py`, about 20 seconds) turns the finished Java pack into a Bedrock one, built against
Bedrock 1.26.70. It needs `bedrock-samples-v1.26.70.3-full.zip` from
[Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples/releases) in `~/Projects/minecraft-reference/bedrock-1.26.70/`.

It has no hand-made name list. Mojang's Java and Bedrock pictures are compared pixel by pixel, which says where each of ours
goes; `op_routes_bedrock.json` records the answer for every file. What Bedrock stores differently is composed from our own art
(tint masks, dyed leather, potions, villager layers, mobs with other box layouts), and the rest goes through the ink filter.

Not in it, because Bedrock has no way to do it from a resource pack: rename-to-reveal items, painting titles, and a separate
picture for the enchanted golden apple. Menus and store pages, and small icons the ink would spoil, keep the game's own art.

## Anime sample (`anime_sample/`)

`python3 gen_anime.py` writes `anime_sample/pack` and zips it. Flat colour in 3 to 4 tones, coloured
ink lines (never black), hard-edged highlight upper left and shadow lower right. Tinted textures stay
grey so the game can tint them; the greens come from recoloured colormaps.

## Session tools (`session_tools/`)

Scratch scripts from the build sessions: preview page builders, mob model harnesses, compatibility
checks and review scripts. Some still use absolute paths from the original machine.

---

## Photoreal-256 (repo root)

Procedural generator + ready-to-install Java resource pack. Everything is
seeded, so any look can be reproduced or re-rolled.

**Coverage: 1,302 block textures, all 1,300 that Minecraft 26.3 asks for**, plus
`purpur_pillar` / `quartz_pillar` (renamed to `*_pillar_side` in 26.3) so the
same pack still fully covers 1.21.11's 1,111. Rendered from 66 material recipes
with zero errors.

### Files

| Path | What it is |
|---|---|
| `mcgen.py` | Shared engine: seamless (periodic) noise, wrapped strokes, lumpy soil aggregates, baked micro-lighting, hue-aware colour interpolation |
| `gen_grass.py` | Hand-tuned lush grass/dirt recipe + isometric cube renderer |
| `mat_core.py` | Mineral materials: `rock`, `polished`, `sedimentary`, `cobble` (wrapped Voronoi), `bricks` |
| `mat_soft.py` | `planks`, `log_side` (phase-field bark), `log_top`, `leaves`, `granular`, `ore`, `fabric`, `concrete`, `glass`, `ice`, `metal` |
| `mat_organic.py` | `fleshy`, `velvet`, `straw`, `porous`, `cellular`, `coral`, `fungal`, `rind_side/top`, `bookshelf`, `banded_tech` |
| `mat_extra.py` | Sprites & composites: `panel` (doors/trapdoors), `bars` (fences, grates, chains, ladders), `rail`, `fluid`, `candle`, `egg`, `torch`, `web`, `plant`, `machine`, `bed` (pillow band + stitched hem, rotated per facing), `sign` (bevelled board) |
| `mat_sprite.py` | Vanilla-guided sprites: `plant_sprite` (crossed-plant art: flowers, crops, saplings, grasses, roots), `leafy_sprite` (drawn leaves, `vine` and cave vines with stems, full-block leaf cubes with `stems=False`), `bleed_rgb` (no dark fringes under alpha 0), `flame_strip` (animated fire/campfire strips + `.png.mcmeta`), `guided_sprite` (shape and colour taken from vanilla's own art, then warped, shaded and grained), `remaster_frames` (redraw vanilla's own strip at 256 px), `match_vanilla` (pull a rendered tile's mean colour to vanilla's) |
| `reg_palettes.py` | Palette library: `STONE`, `SEDIMENT`, `MASONRY`, `COBBLE`, `METAL`, `WOOD`, `COLORS`, `GLASS_TINT`, ramps via `R()` |
| `gen_all.py` | Name → (renderer, palette) resolver + batch renderer + coverage report |
| `sheet.py` | Labelled contact-sheet utility for review |
| `vanilla_block_assets.txt` | The 1,302 target names (26.3 ∪ 1.21.11, from the client jars) |
| `cross_models.txt` | The 116 textures the game maps whole onto crossed planes, read off the block models; `route()` uses it to send a name to `plant_sprite` rather than `remaster_frames` |
| `vanilla_block_assets_1.21.11.bak` | The pre-26.3 name list, kept for diffing |
| `coverage.json` / `unmapped.txt` | Coverage report written by each run |
| `pack/` | Installable Java resource pack |
| `Photoreal-256.zip` | Same pack, zipped, drop-in for `resourcepacks/` |
| `tools/` | `build_zip.py` (rebuild `Photoreal-256.zip` from `pack/` only), `McmetaCheck.java` (validate `pack.mcmeta` with the game's codec), `audit_vs_vanilla.py` (per-texture diff vs vanilla → `review/audit.json`, `review/model_tintindex.txt`), `review_sheets.py` (contact sheets), `check_slice1.py` / `check_slice2.py` / `check_slice3.py` (slice acceptance) |
| `review/` | Audit output, tinted list, baseline checksums and the contact sheets used for the review; `review/REVIEW.md` is the honest per-recipe verdict |
| `review1..10.png` | Review sheets used to tune the materials |
| `preview_grass.png`, `sheet_grass.png`, `wall_check.png`, `tilecheck_top.png` | Grass-specific checks |

### Install (Java Edition)

Copy `Photoreal-256.zip` (or the `pack/` folder) into
`.minecraft/resourcepacks/`, then enable *Photoreal 256* in
Options → Resource Packs.

`pack.mcmeta` says `min_format: 75`, `max_format: 97`. 75 is 1.21.11's resource
format and 97 is 26.3's (its `version.json` reports `pack_version.resource_major`
= **97.1**), both read from the client jars, not guessed. So the pack loads on
**1.21.11 through 26.3** and nothing older, `min_format`/`max_format` are the
1.21.9+ keys, and no `pack_format`/`supported_formats` are needed above format
65. Do not add a `supported_formats` object back: 26.3's codec only accepts a
number, an array or `{min_inclusive,max_inclusive}`, and a shape it rejects makes
the game fall back to description-only metadata, which shows the pack in red as
*incompatible*. `tools/McmetaCheck.java` parses the file with the game's own
codec and prints `STRICT: OK ... compat=COMPATIBLE` when it is right. If a future
version flags the pack as incompatible, that jar's `version.json` gives the
number to bump.

Two shipped names are not in the 26.3 list and are kept on purpose:

- `purpur_pillar.png` / `quartz_pillar.png`, 26.3 renamed these to
  `*_pillar_side`; the old names keep 1.21.x clients complete.

### Regenerate

```bash
python3 -c "import gen_all; gen_all.main()"                    # all 1,302, ~90 s (leaves are slow)
python3 -c "import gen_all; gen_all.main(only=['log','planks'])"  # a subset by substring
python3 -c "import gen_all; gen_all.main(names=['vine'])"      # an exact list, forces held names
python3 -c "import gen_all; gen_all.main(report_only=True)"    # coverage only
python3 gen_grass.py 918273                                    # grass cube + previews
```

#### Retargeting another Minecraft version

The expected pack format is inside the client jar, not on the launcher screen:

```bash
unzip -p client.jar version.json     # -> pack_version.resource_major
```

Diff that jar's `assets/minecraft/textures/block/` listing against
`vanilla_block_assets.txt` to find added/renamed faces, then extend `lookup()`
and re-run. That is how 26.3's 191 new names were found and mapped: beds per
colour/part/facing, per-species signs and `*_shelf`, the poplar wood set with
autumn leaf colours, cinnabar, sulfur and its spikes, `destroy_oit_stage_*`,
`golden_dandelion`, `red_shrub`, `shelf_mushroom_*`.

#### The reference tree is a generator input

`~/Projects/minecraft-reference/26.3/` (`block/`, `models/`, `client.jar`, `lib/`)
is not just documentation: `mat_sprite.guided_sprite` reads
`block/<name>.png` as the shape/colour guide, `flame_strip` measures its target
coverage from `block/fire_0.png`, and `tools/audit_vs_vanilla.py` walks `block/`
and `models/` for the audit and the tint list. Those two renderers and the audit
fail without it; every other recipe still renders. `gen_all.py` takes the path
from `mat_sprite.REF`.

#### Vanilla-guided sprites (`mat_sprite.py`)

Fire is a **strip**, not a tile: `flame_strip` renders 16 frames (fire) or 8
(campfire) stacked vertically at 256 px wide, thresholds alpha to 0/255, bisects
the threshold onto vanilla's measured 16×16 coverage, scrolls the noise by whole
tile heights so the loop is exact, and writes the `.png.mcmeta` beside it
(`gen_all.ANIMATED`). The vine family uses `guided_sprite`: upscale vanilla's own
sprite, warp it with periodic noise so the 16×16 stair-steps go away, shade it
from its own height map, and keep vanilla's colours, which is why `vine` stays
neutral grey and glow berries stay orange.
`vine` and the four cave vine textures use `leafy_sprite` instead: it draws individual
leaves and uses vanilla's sprite only to decide where they go, because upscaling
leafy art looked melted. The same renderer draws the fourteen full-block leaf
cubes with `stems=False`, no hanging stems, leaves repeated across both edges so
the cube tiles, because a leaf cube is a surface, not a spray of stems.

`plant_sprite` is the crossed-plant renderer. It reads vanilla's own sprite, splits
its pixels into foliage, "head" and (for a grayscale sprite) nothing else by
hue/saturation/value, and redraws the foliage as tapered blades and the head as
small masses, keeping vanilla's colours. It is used only on names the game maps
whole onto crossed planes, the list is `cross_models.txt`, read once by
`gen_all.CROSS_MODELS`, so its layout is vanilla's layout.

Every texture is seeded from its own name (`gen_all.seed_for`, base `SEED =
4242`), so a re-run is byte-identical and one file can be re-rolled without
disturbing the rest.

### How a name becomes a material

`gen_all.lookup(name)` returns `(renderer, palette, recipe_name)` or `None`.
Order matters: colour families → ores → wood parts → grass/dirt → masonry →
cobble → sediment → metals → organic → glass/ice → sprites → copper stages →
coral → machine faces → `ONEOFF`. `gen_all.route(name)` then runs **after**
`lookup()`, on the recipe name `lookup()` returned, and decides whose picture
the file keeps, see the next section.

Colour families (wool, concrete, concrete powder, terracotta, glazed
terracotta, shulker boxes, stained glass, candles) are **palette swaps** over
one recipe, which is why 16 variants cost one renderer each.

### Routing: `route()` decides whose picture the file keeps

`gen_all.route(name)` returns one of `fire`, `leafy`, `leaf`, `plant`, `guided`,
`keep`, `remaster` or `match`.

| route | what happens to the PNG |
|---|---|
| `fire`, `leafy`, `guided` | already final from slice 1, a full run does not touch them |
| `plant` | `plant_sprite(size, rng, name)` redraws the crossed-plant sprite |
| `leaf` | `leafy_sprite(size, rng, name, stems=False)` draws a full-block leaf cube |
| `keep` | vanilla has no such texture (`purpur_pillar`, `quartz_pillar`): render ours |
| `remaster` | skip the renderer; `remaster_frames` redraws vanilla's own art |
| `match` | render ours, then `match_vanilla` pulls its mean colour to vanilla's |

The order of the tests is the design. The finished sets come first, so nothing
here touches them. Then the names vanilla does not have, so the reference
lookups below are safe. Then vanilla's own `.png.mcmeta` animations, **ahead of
the plant rule**, because kelp and seagrass are plants that still have to keep
vanilla's frame count. Then the plant recipes: a name in `mat_sprite.LEAF_CUBE` is
a leaf cube, a name listed in `cross_models.txt` (except `sugar_cane` and `cobweb`,
whose models are not plain crossed planes) is crossed-plant art, and the rest of
those recipes, stems, lily pad, cocoa, pitcher crop, azalea faces, sugar cane,
cobweb, is a layout, so it is remastered. Then the drawn-layout recipes
(machine faces, beds, rails, candles, torches, redstone, fluids…), then drawn
layouts recognised by the shape of the name (`destroy_*`, `chiseled_*`,
`*_coral_fan`, `carved_pumpkin`). Last, any texture whose vanilla top frame is
under 97% opaque: a cutout we invent a layout for reads as holes. Everything
else keeps our rendering. Current split: 765 remaster, 407 match, 86 plant,
17 guided, 14 leaf, 6 fire, 5 leafy, 2 keep.

`mat_sprite.remaster_frames(name, size, rng)` reads vanilla's strip and returns
a strip with the same frame count at `size`. Each frame is upscaled twice -
bicubic for the soft shape, nearest for the pixel edges, and the two are
averaged, so the layout survives but the stair-steps do not. Grain, speckle,
brush or mottle is then added per pixel, chosen from that pixel's own
hue/saturation/value band (wood, metal, stone, else), and a micro-relief pass
lights the surface along the gradient of its own luminance. The noise is drawn
once per texture, so an animated strip's surface stays put between frames, and
alpha is copied from vanilla pixel-for-pixel, so a cutout stays a cutout.

`mat_sprite.match_vanilla(img, name, grey=False)` scales RGB by a per-channel
gain, clamped to [0.3, 3], so the mean colour over the opaque pixels equals
vanilla's. `grey=True` flattens to luminance first, that is `grass_block_top`,
which the game tints, so our chroma must not survive into the tint.

Metadata follows the same rule: vanilla's `.png.mcmeta` is copied verbatim for
every name that has one (its `animation` block, or its `texture` blur/clamp
settings), fire keeps the one `gen_all.ANIMATED` describes, and a `.png.mcmeta`
vanilla does not have is removed. Under a pixel we leave fully transparent the file
keeps whatever `bleed_rgb` bled there for the upscale: nothing is drawn there, the
game never reads it, and an earlier attempt to overwrite it with vanilla's own RGB
was removed, the check that asked for it had averaged RGB under transparent pixels.

### Tuning knobs

| Want | Change |
|---|---|
| Different roll of every texture | `gen_all.SEED` |
| One texture re-rolled | `gen_all.seed_for(name, salt=1)` |
| Stone/rock colour | `reg_palettes.STONE[...]` ramps |
| Wood species colour | `reg_palettes.WOOD[...]` (`furrows`, `style`, `strokes`) |
| Bark style per species | `WOOD[sp]["style"] = "furrow" \| "lenticel"` (birch uses lenticels) |
| Ore crystal size / shine | `mat_soft.ore` (`pal["n"]`, `pal["r"]`) |
| Cobble stone size | `COBBLE[key]["grid"]` (Voronoi seed density) |
| Brick course size | `MASONRY[key]["rows"] / ["per_row"] / ["mortar"]` |
| Grass lushness | `gen_grass.STYLE` (see below) |
| Sprite density | `mat_extra.plant(pal["stems"], pal["leafy"], pal["heads"])` |
| Machine face inset | `gen_all._machine` face rectangles + `pal["glow"]` |

#### Grass preset (`gen_grass.STYLE`)

```python
STYLE = {
    "top_density":  0.225,   # blades per unit area on the top face
    "top_dry":      0.020,   # share of dead/thatch blades
    "lmin":         0.100, "lmax": 0.240,   # blade length (fraction of tile)
    "wmin":         1.2,   "wmax": 3.0,     # blade width (px)
    "band_density": 0.30,  "band_dry": 0.035,
    "band_lmin":    0.045, "band_lmax": 0.125,
    "hang_n":       0.50,  "hang_lo": 0.030, "hang_hi": 0.085,
    "mottle":       0.09,  # low-frequency sun/shadow variation
    "depth_mix":    (0.42, 0.44, 0.14),  # shadow / mid / sun-lit blade shares
}
```

`depth_mix` is the one to watch: pushing the sun-lit share up turns the tile
lime. Lush wants *deep green with a few lit tips*, not a bright carpet.

### Notes on the approach

- **All noise is periodic and all strokes wrap**, so every full face tiles with
  no visible seam, verified in `wall_check.png`.
- Blades are drawn as **tapered polygons** with a lit edge and tip catch-light,
  not strokes; strokes read as worms at this size.
- Soil aggregates are **jittered blobs** with three shading lobes; circles read
  as chocolate chips.
- Cobblestone is a **wrapped Voronoi tessellation** with Poisson-ish seeds, so
  stones pack irregularly and the joints read as mortar.
- Bark is a **phase field**: k vertical furrows warped by periodic noise, each
  ridge carrying its own tone, over-drawn with lengthwise grain strokes.
- Lighting is baked per-element (light direction `mcgen.LIGHT`), because a
  global gradient across a face would break tiling.
- Colour ramps interpolate in **hue space taking the short way round**, so a
  red→crimson ramp no longer passes through blue.

### Honest limits

- Plants on crossed planes go through `plant_sprite`, full-block leaves through `leafy_sprite(stems=False)`.
  Plants whose art is a solid cap or flower mass (`ROUTE_SOLID_PLANTS`) use `remaster_frames` instead.
- `dried_ghast_hydration_*`, `pointed_dripstone_*`, `destroy_stage_*`,
  `debug`/`debug2` and multipart decorative blocks are approximated by the
  nearest material rather than modelled per part.
- "Hyper-realistic" here means physically-plausible material structure (grain,
  furrows, crystal facets, mortar, caustics) at 256 px, not photographic maps.
  There are no normal/specular maps; only the `_png` colour maps exist, which
  is what vanilla's block pipeline consumes.
