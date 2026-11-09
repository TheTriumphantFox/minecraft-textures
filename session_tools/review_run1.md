# Supervisor review: run 20261104-192803, all 1,300 block textures

Result: accepted. I reran `tools/check_pack.py --cats block` and it ended RESULT OK. No feedback rounds. It finished inside the 120 minute cap, including a context compaction around minute 78.

## What was good
- All the wiring worked first time from the plan: routes, family palettes from vanilla, mcmeta, animated strips, `--only`, byte-identical re-render, the zip.
- The family recipes (logs, bricks, planks, ores, concrete, wool, powder, terracotta, leaves) are consistent and I changed nothing in them.
- `quiet_seam()` and the `ink` parameter on `leaves()` were sensible additions, each kept. Keeping `op_routes.json` values to exactly hand/family/filter, after reading how the check used them, was right.
- Your final report named the seven noisy-texture webs, the thin sprites and the 8 hue failures, said you had not hidden them, and listed what you were UNSURE about. That was the most useful part. You also left the check alone.

## What I changed afterwards, and why
Your report's "mud" finding was correct, and it was wider than the seven you named: machine faces (furnace, crafter, dispenser, vault) melted too, and on item and mob samples the filter erased mob eyes and drew worms on the diamond. The cause was in my plan, not your build: a five-tone median cut averages rare colours away, and an ink line on every tone border turns per-pixel noise into a web. I edited `op_filter.py` directly, so read the current version before using it:
- `protect_rare()`: adds up to 3 tones for colours far from the palette (eyes, gems).
- `despeckle()`: merges small low-contrast islands into their surroundings at vanilla resolution, before upscaling.
- `small_features()` with `features=N`: small high-contrast islands keep their exact shape and are not inked over. Used for mobs.
- The ink fallback now stops at luma_edge // 4 and never inks every region border. Your step-down was the right idea; going all the way to 0 still produced webs.
- `CATEGORY` dict and a `hatching` switch: per-category settings for run 2.
You tested `luma_edge` 40 and 55 and correctly found a global threshold could not fix this, because smooth grey ramps get worse. The fix had to come before the threshold, at the noise itself.

## Things to carry forward
- Raising or lowering one global knob could not solve a texture-class problem. When sheets show a class of failure, look at what the input data has in common.
- Ink and flat-colour metrics passed at 100% while furnaces were mud. The numbers cannot see this; the sheets can.
- Hand-drawn mob textures now live in `hand_mobs/` (from `gen_mobs.py`, mine). They are copied, never filtered.
