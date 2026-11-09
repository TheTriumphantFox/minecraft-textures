"""sheet.py -- labelled contact sheet for reviewing generated textures."""
import os
import sys

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pack",
                   "assets", "minecraft", "textures", "block")


def sheet(names, path, thumb=112, cols=8):
    rows = (len(names) + cols - 1) // cols
    pad, lab = 6, 13
    W = cols * (thumb + pad) + pad
    H = rows * (thumb + lab + pad) + pad
    canvas = Image.new("RGB", (W, H), (24, 24, 26))
    d = ImageDraw.Draw(canvas)
    for i, n in enumerate(names):
        x = pad + (i % cols) * (thumb + pad)
        y = pad + (i // cols) * (thumb + lab + pad)
        p = os.path.join(OUT, n + ".png")
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
            if im.mode == "RGBA":
                bg = Image.new("RGBA", im.size, (40, 40, 44, 255))
                bg.alpha_composite(im)
                im = bg.convert("RGB")
            im = im.resize((thumb, thumb), Image.LANCZOS)
            canvas.paste(im, (x, y))
        d.text((x, y + thumb + 1), n[:18], fill=(220, 220, 220))
    canvas.save(path)
    print(f"{path}  {len(names)} tiles  {canvas.size}")


if __name__ == "__main__":
    names = [a for a in sys.argv[2:] if a] or sorted(os.listdir(OUT))
    names = [n[:-4] if n.endswith(".png") else n for n in names]
    sheet(names, sys.argv[1])
