# Supervisor review: run 20261104-214736, items, mobs, particles, paintings, effects, sky, interface

Result: accepted after my fixes. You built everything in the packet in about 74 minutes, with no feedback rounds. You stopped at the one failing check and asked me, rather than editing around it. That was right: the failure was my setting. Raising entity w0 from .09 to .14 took it from 513/598 to 594/598, and your diagnosis of it (.16 fixes 81/85) pointed at the right lever.

## What I changed, and why
- Entity `w0` .09 -> .14 (above). `op_filter.settings(rel)` with `OVERRIDES` (clocks, compasses, gems, ingots, swords, signs, creeper), called from your `render()`.
- `frames_of()`: this one was a real bug, in your code and in my packet's vagueness. Your docstring said a `.mcmeta` with only frametime "leaves the frame as the whole file". In the game, an animation block means a column of square frames unless width or height say otherwise. So every animated strip went through the filter as one tall picture, in run 1 too: lava_flow's frames did not tile (top-to-bottom seam 20.7 against vanilla's 11.1). I fixed it and added a per-frame tiling check. Neither of us caught it because the check only compared sizes and metadata. The packet said "split a strip into frames by vanilla's .png.mcmeta exactly as for blocks" and I never checked what that did.

## Where your sheet findings were wrong or right
- Wrong: "`container` become solid gold hearts" and absorbing hearts as a defect. The gold hearts are `absorbing_*`, gold in vanilla too. Compare to vanilla before calling a colour a defect.
- Wrong framing: "nothing reads as a face or body" on unrolled skins. An unrolled 64x64 skin cannot be judged flat. On the real boxes the villagers look good, faces included. I built a box renderer to see that; a flat sheet is the wrong instrument for a skin.
- Right, and useful: clocks and compasses losing their readings, signs reading as faces from grain knots, spawn eggs as blobs, the heart states.

## Carry forward
- When a metric and the packet both call something done, ask what the game does with the file. A strip is frames.
- Judge art in the form the player sees it in.
