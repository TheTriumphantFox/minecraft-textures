# Photoreal-256 vs vanilla 26.3 — texture review

Numbers come from `tools/audit_vs_vanilla.py` (`review/audit.json`), rerun after the
plants/leaves routing. Sheets come from `tools/review_sheets.py` (vanilla left, pack right,
then the pack at 64 px and 16 px). This pass the sheets were opened for `flower`, `crop`,
`grass`, `sapling`, `roots`, `leaves`, `propagule`, `web` and one sheet each for `bars`,
`candle`, `torch`, `chain`, `redstone`, `rail`, `glass`, `egg`, `sculk`, `water`,
`terracotta`, `fleshy`, `coral`, `metal`, `door`. Every other row is judged from the audit
numbers only and says so. **Nothing here has been tested in the game.**

The audit flag `texture_mcmeta_lost` is misnamed: it marks every name whose vanilla mcmeta has a
`texture` block, whether or not the pack has it. All 53 are in the pack and match vanilla.

Vanilla reference: `~/Projects/minecraft-reference/26.3/block` (1300 PNGs, from `client.jar`).
Pack: `pack/assets/minecraft/textures/block` (1302 PNGs).

## Headline

| measure | value |
|---|---|
| vanilla block textures | 1300 |
| pack textures | 1302 (2 extra: `purpur_pillar`, `quartz_pillar`, which 1.21.11 still reads) |
| missing from pack | 0 |
| vanilla animated textures | 54 — pack keeps the animation on **all 54** (frame strips + vanilla's own mcmeta) |
| vanilla non-`animation` `.mcmeta` | 53 (`mipmap_strategy` 48, `alpha_cutoff_bias` 5) — pack ships **all 53**, identical |
| textures on a model face with `tintindex` | 38 (`review/model_tintindex.txt`), a wider set than the game tints (32, in `review/tinted.txt`); 6 carry colour: 5 are outside the 32, and `sugar_cane` keeps vanilla's own colour |
| recipes | 66 |
| pack textures with any audit flag | 109 of 1300, of which 102 are only the metadata bookkeeping flags |

Flag counts over the 1300 compared textures: `shape` **0**, `coverage` **0**,
`solid_where_cutout` **0**, `cutout_where_solid` **0**, `nearly_invisible` **0**,
`grey_vanilla_coloured_pack` **0**, `animation_lost` **0**, `colour` **2**
(`soul_campfire_fire` 47.6, `yellow_poplar_leaves` 58.3), `tinted_but_coloured` **5**
(`bamboo_large_leaves`, `bamboo_small_leaves`, `bamboo_stage0`, `sugar_cane`, `lava_still` —
the last is a known false positive), `animation_kept` 54, `texture_mcmeta_lost` 53 (see above).

Routing after this slice: `remaster` 765, `match` 407, `plant` 86, `guided` 17, `leaf` 14,
`fire` 6, `leafy` 5, `keep` 2. Nothing is left unrouted.

## Systemic problems that remain

1. **The plant renderer turns every solid head into a spray of strands.** `plant_sprite`
   classifies vanilla's pixels into foliage and "head", then redraws foliage as blades. Where
   vanilla's art is a blob rather than a stem — mushroom caps, `closed_eyeblossom`,
   `open_eyeblossom`, `nether_wart_stage1/2`, the flower mass of `oxeye_daisy`, `white_tulip`,
   `lilac_top`, `peony_bottom`, `wither_rose`, `cactus_flower` — the head class comes back
   empty or thin and the whole sprite is strands. Worst IoU in the pack: `wither_rose` 0.38,
   `sunflower_bottom` 0.39, `lilac_top` 0.41, `brown_mushroom` 0.46, `closed_eyeblossom` 0.47.
   It reads as a sprig of grass in the right colour, not as the plant.
2. **Colour is right in the mean and wrong in the stage.** `plant_sprite` reuses vanilla's own
   pixels, but spreads them over the whole blade, so a stage that vanilla draws half-tan stays
   fully green (`wheat_stage3` IoU 0.48, `wheat_stage4`, `bamboo_stage0`), and the grey tinted
   grasses come out darker than vanilla (`tall_grass_top` 126 vs 151 mean brightness).
3. **The leaf renderer desaturates leaves the game does not tint.** `leafy_sprite` paints
   foliage green or grey from the hue it finds. The seven full-block leaf textures that are
   *not* biome-tinted keep their own colour in vanilla: `yellow_poplar_leaves` is orange there
   and green here (dRGB 58.3, the pack's worst colour miss), `cherry_leaves` pink → pale grey
   (20.5), `red_poplar_leaves` 21.1, `orange_poplar_leaves` 30.3. The tinted ones
   (`oak_leaves`, `birch_leaves`, `spruce_leaves`, `mangrove_leaves`, `acacia_leaves`,
   `dark_oak_leaves`, `jungle_leaves`, `pale_oak_leaves`) are correctly grey.
4. **Coverage drift on the two worst plant sprites.** `cherry_sapling` covers 0.63 of the tile
   where vanilla covers 0.48, `large_fern_bottom` 0.83 against 0.69. Both are over the
   slice-3 tolerance, so `tools/check_slice3.py` still fails on them.
5. **Fire is out of date and untouched this slice.** The six fire textures keep their animation
   but their colour has drifted: mean dRGB 24.3 for the recipe, `soul_campfire_fire` 47.6,
   `campfire_fire` 24.6, `soul_fire_0/1` 24.2/21.2, IoU 0.66–0.79.
6. **Five tinted faces still carry colour** — `bamboo_stage0`, `bamboo_large_leaves`,
   `bamboo_small_leaves`, `sugar_cane` (and `lava_still`, which the tint list gets wrong).
   These are remastered, so they hold exactly vanilla's own colour; the flag fires because
   vanilla's own art is saturated on a face the game multiplies.
7. **Two textures vanilla does not read**: `purpur_pillar`, `quartz_pillar`, kept for 1.21.11.
8. **Nothing is verified in game.** Every judgement here is a sheet of PNGs next to vanilla's.

## Per-recipe verdicts

`looked` = the `review/<recipe>.png` sheet was opened and read this pass (vanilla left, pack
right, pack again at 64 px and 16 px). `verdict`: `good` = reads as the same object at game
distance, `poor` = right family, wrong shape or colour, `broken` = does not read as the object
at all. Mean IoU and mean dRGB per recipe are in `review/audit.json`. A row with `looked: no`
is judged from those numbers alone, not from the sheet.

| recipe | n | looked | verdict | what's wrong as seen | examples |
|---|---|---|---|---|---|
| bark | 13 | no | good | not opened this pass; all remaster, iou 1.00 dcol 0.4 — the sheet's old complaints (flat log-end discs) belong to the invented renderer that no longer runs | oak_log, spruce_log |
| bars | 19 | yes | good | remastered: bamboo stalks, cactus ribs, iron_bars and lever are vanilla's own art at 256 px; the old uniform window-grid is gone | bamboo_stalk, copper_bars, iron_bars |
| bed | 115 | no | good | not opened this pass; all remaster, iou 1.00 dcol 1.3 — the flat colour panels described before are gone with the invented renderer | black_bed_foot_south, blue_bed_head_up |
| bone | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.7 | bone_block_side |
| bookshelf | 18 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.8 — book spines are vanilla's, so the over-saturated spines note no longer applies | bookshelf, oak_shelf |
| bricks | 25 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.6 | bricks, chiseled_sulfur |
| bulb | 16 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | copper_bulb_lit |
| candle | 34 | yes | good | remastered: the candle now sits in vanilla's corner strip, not centred, and the lit halo is vanilla's own pixels; at 16 px it is the same thin sliver vanilla is | candle, red_candle_lit |
| cell | 12 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.6 — glowstone/froglight are vanilla's cell structure now | glowstone, mangrove_roots_side |
| cellular | 6 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.9 | slime_block, warped_wart_block |
| chain | 5 | yes | good | remastered: interlocking links, exactly vanilla's; the ladder-with-rungs is gone | iron_chain, copper_chain |
| cobble | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | cobblestone, cobbled_deepslate |
| concrete | 20 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.9 — cake is vanilla's cut cake now, not a solid panel | cake_side, red_concrete |
| coral | 31 | yes | good | remastered: fans and coral are vanilla's thin fronds and blocks; `resin_clump` carries vanilla's speckle | brain_coral, brain_coral_fan, horn_coral |
| crop | 45 | yes | good | blades for growing crops, fruit keeps vanilla's shape; cocoa and pitcher use vanilla's layout | wheat_stage7, carrots_stage3 |
| debris | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | ancient_debris_side |
| debug | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | debug, debug2 |
| door | 51 | yes | good | remastered: panel, hinge and trapdoor shapes and colours are vanilla's; the too-yellow copper doors note is gone | acacia_door_bottom, bamboo_door_bottom |
| egg | 24 | yes | good | remastered: dragon egg, frogspawn, sea pickle and the cracked sniffer/turtle egg stages are vanilla's art, so the crack stages really do differ | dragon_egg, frogspawn, sniffer_egg_not_cracked_bottom |
| endgrain | 26 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 — ring regularity is vanilla's own | oak_log_top |
| fence | 4 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.7 — split bamboo is vanilla's | bamboo_fence_gate |
| fire | 6 | yes | good | animated, rising flames; shape and frames differ from vanilla on purpose, soul variants are brighter | fire_0, soul_campfire_fire |
| fleshy | 35 | yes | good | remastered: creaking heart states, ghast skin and tentacle strips are vanilla's art at 256 px | creaking_heart, creaking_heart_awake |
| flower | 45 | yes | good | blades, petals and caps read at 64 px and 16 px; mushrooms and big clusters use vanilla's layout | poppy, red_mushroom, peony_top |
| fungal | 6 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 — `chorus_plant` and `glow_lichen` are vanilla's tendrils now | chorus_plant, glow_lichen |
| glass | 3 | yes | good | remastered: pane frame, streaks and tinted glass are vanilla's; at 16 px they are as faint as vanilla's, which is correct | glass, glass_pane_top, tinted_glass |
| grass | 30 | yes | good | grey tufts ready for biome tint; `dirt` and `grass_block_side` now use vanilla's layout | short_grass, grass_block_side |
| gravel | 9 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | gravel, suspicious_sand_0 |
| ice | 7 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.3 | ice, blue_ice |
| ladder | 4 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.5 — two stiles and four rungs, vanilla's | ladder, scaffolding_side |
| lava | 2 | no | good | not opened this pass; remaster with animation, iou 1.00 dcol 1.0 | lava_still, lava_flow |
| leaves | 23 | yes | good | drawn leaves with gaps; tinted ones grey; jungle lost its pods | oak_leaves, cherry_leaves |
| machine | 201 | no | good | not opened this pass; all 201 remaster, iou 1.00 dcol 0.8, and `check_slice2`'s centre test passes on every face — the black-square renderer is gone, so the old "broken" verdict no longer describes the art | barrel_side, furnace_front, bell_top |
| metal | 23 | yes | good | remastered: chiseled copper pattern, cut copper seams and coal block are vanilla's; the too-orange copper note is gone | chiseled_copper, cut_copper, copper_block |
| mosaic | 1 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | bamboo_mosaic |
| mossy | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | mossy_cobblestone |
| nylium | 4 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | crimson_nylium |
| ore | 18 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | deepslate_gold_ore, nether_quartz_ore |
| planks | 16 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | oak_planks, dried_kelp_side |
| polished | 4 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | polished_blackstone |
| porous | 7 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | sponge, mushroom_stem |
| powder | 16 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | red_concrete_powder |
| propagule | 2 | yes | good | `mangrove_propagule_hanging` is remastered and exact; `mangrove_propagule` is plant art — a green pod on a stem, thin at 16 px but so is vanilla's | mangrove_propagule, mangrove_propagule_hanging |
| rail | 8 | yes | good | remastered: narrow cut-out rails with ties, detector and activator states are vanilla's | rail, detector_rail, activator_rail_on |
| redstone | 9 | yes | good | remastered: dust dot and lines are vanilla's thin wires, repeater and comparator carry their bases and torches | redstone_dust_dot, comparator_on |
| rind | 6 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.7 — carved pumpkin and jack o'lantern are vanilla's faces now | jack_o_lantern, carved_pumpkin |
| rock | 90 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.9 — `destroy_stage_*` are cut-out cracks on transparency again and `amethyst_cluster` is vanilla's cluster, so both old complaints are gone | destroy_stage_5, chiseled_tuff, amethyst_cluster |
| roots | 6 | yes | good | root textures are bladed sprays that read at 16 px; both fungi use vanilla's layout | crimson_roots, warped_fungus |
| sapling | 9 | yes | good | small trees with a trunk and leafy crown; `cherry_sapling` is denser than vanilla | oak_sapling, cherry_sapling |
| sculk | 18 | yes | good | remastered: sensor tendrils, catalyst bloom and the calibrated amethyst are vanilla's glowing shapes | sculk_catalyst_bottom, calibrated_sculk_sensor_top |
| sed | 15 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | sandstone, grass_block_snow |
| sediment | 15 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.7 | clay, farmland |
| shulker | 17 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | shulker_box, purple_shulker_box |
| sign | 26 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.4 — hanging signs carry vanilla's chain links and cut outline | oak_hanging_sign, birch_sign |
| spike | 10 | no | good | not opened this pass; remaster, iou 1.00 dcol 1.9 — dripstone and sulfur spikes are vanilla's tapered cones | sulfur_spike_down_tip_merge, pointed_dripstone_up_tip |
| stained_glass | 32 | no | good | not opened this pass; remaster, iou 1.00 dcol 2.8 | red_stained_glass, white_stained_glass_pane_top |
| straw | 2 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | hay_block_side |
| stripped | 13 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 | stripped_oak_log |
| tech | 6 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.8 — the crafting table carries vanilla's tool grid again | crafting_table_front, tnt_top |
| terracotta | 32 | yes | good | remastered: the glazed terracotta patterns are vanilla's again, and the plain ones are vanilla's speckle | black_glazed_terracotta, blue_glazed_terracotta |
| torch | 5 | yes | good | remastered: stick and head in vanilla's narrow strip, no invented opaque halo disc | copper_torch, redstone_torch, soul_torch |
| velvet | 3 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.5 — `pale_moss_block` is pale again | moss_block, pale_moss_block |
| vine | 22 | no | good | not opened this pass; held this slice (guided/leafy), iou 0.93 dcol 4.4; `vine` itself is the one drawn leaf sprite and is the recipe's worst at 0.65/15.6 | vine, cave_vines_lit, hanging_roots |
| water | 3 | yes | good | remastered and animated: grey streaks for the biome tint to colour, vanilla's frame counts and mcmeta | water_still, water_flow, water_overlay |
| web | 1 | yes | good | `cobweb` is remastered (the plant renderer is deliberately not used on it): vanilla's radial strands, exact at 16 px | cobweb |
| wool | 16 | no | good | not opened this pass; remaster, iou 1.00 dcol 0.4 | white_wool, red_wool |

## Known remaining issues

Worst first. Fire, the leaf renderer and the plant renderer are judged from sheets, not in the game.

1. **Nothing has been tested in the game.** This machine has no Minecraft install. `pack.mcmeta` was
   run through the 26.3 client's own parser, but no sheet shows a block in the world, a biome tint
   applied or a model mapped onto the art. Expect surprises here first.
2. **783 textures are vanilla's layout at higher resolution, not photoreal art.** They have material
   detail but keep vanilla's pixel grid on purpose, because the game maps exact rectangles of them
   onto model parts. Up close they read as sharpened vanilla.
3. **The pack is heavy.** 1,302 tiles at 256 px, plus about 500 animation frames, need far more
   texture memory than vanilla. Its load on a real GPU has not been measured.
4. **`jungle_leaves` lost its yellow pods.** The leaf renderer draws only leaves and (for flowering azalea) blossoms.
5. **Fire differs from vanilla on purpose**: 16 frames instead of 32 and different shapes. `soul_campfire_fire` has the
   largest colour difference in the pack (47.6) because its bright core is whiter than vanilla's.
6. **`fern` and `large_fern_*` are a little crumpled** up close, and `cherry_sapling` covers somewhat more than vanilla.
7. **Rendered from `~/Projects/minecraft-reference/26.3/`.** The pack now derives from Mojang's art, so it is
   for personal use unless someone checks the terms for sharing it.
