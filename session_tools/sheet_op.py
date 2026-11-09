"""Contact sheet: each tile shown 2x2 so seams show, on a checker for cutouts."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

B = Path("/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures/block")
names = ["dirt", "sand", "grass_block_top", "grass_block_side", "grass_block_side_overlay", "stone", "diamond_ore",
         "cobblestone", "bricks", "oak_planks", "oak_log", "oak_log_top", "cherry_log", "cherry_log_top",
         "cherry_leaves", "oak_leaves", "poppy", "dandelion", "short_grass", "glass", "water_still"]
T = 256
cols = 6
rows = (len(names) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (T + 8), rows * (T + 26)), (60, 70, 90))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    im = Image.open(B / f"{n}.png").convert("RGBA").crop((0, 0, 128, 128))
    tile = Image.new("RGBA", (T, T), (120, 170, 220, 255))
    for x in (0, 128):
        for y in (0, 128):
            tile.alpha_composite(im, (x, y))
    x, y = (i % cols) * (T + 8) + 4, (i // cols) * (T + 26) + 20
    sheet.paste(tile.convert("RGB"), (x, y))
    d.text((x, y - 14), n, fill=(255, 255, 255))
sheet.save(sys.argv[1])
