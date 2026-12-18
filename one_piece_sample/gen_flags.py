"""
gen_flags.py -- the eight symbol banner and shield patterns as Jolly Rogers. Fan art, for personal use.

A pattern is a mask the game tints with the dye: near-white where the charge is, clear elsewhere. So
each flag is one colour; detail comes from holes (the banner's own colour shows through) and from darker
greys, which come out as a darker shade of the same dye. Everything stays pure grey (r = g = b).

Banner texture (64 x 64 vanilla): the front face is x 1..21, y 1..41; the back face x 22..42 is the
front mirrored. Shield: the face is x 2..12, y 2..22, clipped to vanilla's base mask. Drawn at 8x.

  python3 gen_flags.py --out DIR      # write somewhere to look at, with a preview sheet
  python3 gen_flags.py --install      # write hand_mobs/entity/{banner,shield}/
"""
import argparse
import io
import math
import zipfile
from pathlib import Path

from PIL import Image, ImageChops

import op_canvas as oc
from op_canvas import Canvas, curve, disc, ribbon

HERE = Path(__file__).resolve().parent
K = 8
JAR = Path.home() / "Projects/minecraft-reference/26.4/client.jar"
W, MID, LO = (242, 242, 242, 255), (200, 200, 200, 255), (150, 150, 150, 255)
CLEAR = (0, 0, 0, 0)

# pattern -> (name shown in game, drawing). The lang file (gen_words.py) reads the names from here.
NAMES = {
    "skull": "Straw Hat Jolly Roger",
    "creeper": "Heart Pirates Jolly Roger",
    "flower": "Whitebeard Jolly Roger",
    "globe": "Marine Emblem",
    "piglin": "Red Hair Jolly Roger",
    "mojang": "Blackbeard Jolly Roger",
    "flow": "Sun Pirates Emblem",
    "guster": "Roger Pirates Jolly Roger",
}


def skull(c, x, y, s, eyes=True, grin=False):
    """A plain skull, s across: cranium, cheeks, jaw, holes for eyes and nose."""
    head = c.shape(curve([(x - s * .5, y + s * .05), (x - s * .47, y - s * .45), (x, y - s * .65), (x + s * .47, y - s * .45),
                          (x + s * .5, y + s * .05), (x + s * .3, y + s * .25), (x + s * .26, y + s * .5), (x - s * .26, y + s * .5),
                          (x - s * .3, y + s * .25)]), W)
    if eyes:
        for d in (-1, 1):
            head.paint(disc(x + d * s * .2, y - s * .08, s * .14, 20), CLEAR, smooth=False)
    head.paint([(x, y + s * .06), (x - s * .07, y + s * .2), (x + s * .07, y + s * .2)], CLEAR, smooth=False)
    if grin:
        head.paint([(x - s * .3, y + s * .27), (x + s * .3, y + s * .27), (x + s * .24, y + s * .4), (x - s * .24, y + s * .4)], CLEAR, smooth=False)
        for t in (-.18, -.06, .06, .18):
            head.line([(x + t * s, y + s * .26), (x + t * s, y + s * .41)], s * .05, W, taper=False, smooth=False)
    else:
        for t in (-.12, 0, .12):
            head.line([(x + t * s, y + s * .32), (x + t * s, y + s * .49)], s * .035, CLEAR, taper=False, smooth=False)
    head.ink(s * .045, LO)
    return head


def bones(c, x, y, s, upright=False):
    """Two bones crossed behind x, y, s long; upright makes a + instead of an x."""
    for i in range(2):
        if upright:
            a, b = ((x, y - s * .62), (x, y + s * .62)) if i else ((x - s * .62, y), (x + s * .62, y))
        else:
            sg = 1 if i else -1
            a, b = (x - s * .5 * sg, y - s * .42), (x + s * .5 * sg, y + s * .42)
        c.shape(ribbon([a, b], s * .055), W).ink(s * .03, LO)
        for e, f in ((a, b), (b, a)):
            ux, uy = (e[0] - f[0]), (e[1] - f[1])
            ln = math.hypot(ux, uy)
            ux, uy = ux / ln, uy / ln
            for d in (-1, 1):
                c.shape(disc(e[0] - uy * d * s * .065, e[1] + ux * d * s * .065, s * .075, 16), W).ink(s * .03, LO)


def swords(c, x, y, s):
    for sg in (-1, 1):
        a, b = (x - s * .55 * sg, y + s * .5), (x + s * .5 * sg, y - s * .5)
        c.shape(curve([a, ((a[0] + b[0]) / 2 + s * .05 * sg, (a[1] + b[1]) / 2), b, (b[0] + s * .04, b[1] + s * .05)], closed=False) +
                [(a[0] + s * .05, a[1])], W).ink(s * .03, LO)
        g = (a[0] + (b[0] - a[0]) * .22, a[1] + (b[1] - a[1]) * .22)
        c.shape(ribbon([(g[0] - s * .1, g[1] - s * .1 * sg), (g[0] + s * .1, g[1] + s * .1 * sg)], s * .03), W).ink(s * .025, LO)


def straw_hat(c, x, y, s):
    bones(c, x, y + s * .12, s * .86)
    oc.jolly_roger(c, x, y + s * .05, s * 1.1, col=W, back=CLEAR, hat=(W, MID), ink_col=LO)


def heart_pirates(c, x, y, s):
    n = 18
    ring = []
    for i in range(n * 2):
        a = i * math.pi / n
        r = s * (.62 if i % 2 == 0 else .5)
        ring.append((x + math.cos(a) * r, y + math.sin(a) * r))
    sh = c.shape(ring, W)
    sh.paint(disc(x, y, s * .44, 40), CLEAR, smooth=False)
    sh.ink(s * .03, LO)
    bones(c, x, y + s * .05, s * .8)
    skull(c, x, y, s * .52, grin=True)


def whitebeard(c, x, y, s):
    bones(c, x, y + s * .05, s * 1.1, upright=True)
    skull(c, x, y - s * .02, s * .62)
    tache = c.shape(curve([(x, y + s * .12), (x - s * .25, y + s * .08), (x - s * .48, y - s * .06), (x - s * .6, y - s * .22),
                           (x - s * .5, y - s * .02), (x - s * .3, y + s * .17), (x, y + s * .19), (x + s * .3, y + s * .17),
                           (x + s * .5, y - s * .02), (x + s * .6, y - s * .22), (x + s * .48, y - s * .06), (x + s * .25, y + s * .08)]), W)
    tache.ink(s * .03, LO)


def marine(c, x, y, s):
    for sg in (-1, 1):
        wing = c.shape(curve([(x, y - s * .02), (x + sg * s * .18, y - s * .2), (x + sg * s * .45, y - s * .3), (x + sg * s * .66, y - s * .24),
                              (x + sg * s * .52, y - s * .14), (x + sg * s * .6, y - s * .06), (x + sg * s * .42, y - s * .02),
                              (x + sg * s * .46, y + s * .06), (x + sg * s * .22, y + s * .05)]), W)
        wing.line([(x + sg * s * .16, y - s * .06), (x + sg * s * .44, y - s * .18)], s * .025, LO)
        wing.ink(s * .03, LO)
    body = c.shape(curve([(x - s * .1, y - s * .05), (x, y - s * .24), (x + s * .1, y - s * .05), (x + s * .06, y + s * .14), (x - s * .06, y + s * .14)]), W)
    body.ink(s * .03, LO)
    c.text("MARINE", x, y + s * .38, s * .2, W, font=oc.SANS, w=s * 1.0)


def red_hair(c, x, y, s):
    swords(c, x, y + s * .05, s * 1.1)
    sk = skull(c, x, y, s * .62)
    for i in (-1, 0, 1):
        sk.line([(x - s * .2 + i * s * .06, y - s * .3), (x - s * .14 + i * s * .07, y + s * .02)], s * .035, LO, taper=True)


def blackbeard(c, x, y, s):
    for dx, dy in ((0, -s * .36), (-s * .3, s * .22), (s * .3, s * .22)):
        skull(c, x + dx, y + dy, s * .46)


def sun_pirates(c, x, y, s):
    n = 12
    for i in range(n):
        a = i * math.tau / n
        base = [(x + math.cos(a + d) * s * .3, y + math.sin(a + d) * s * .3) for d in (-.2, .2)]
        tip = (x + math.cos(a + .25) * s * .66, y + math.sin(a + .25) * s * .66)
        bend = (x + math.cos(a + .05) * s * .5, y + math.sin(a + .05) * s * .5)
        c.shape(curve([base[0], bend, tip, (x + math.cos(a + .2) * s * .46, y + math.sin(a + .2) * s * .46), base[1]]), W).ink(s * .025, LO)
    core = c.shape(disc(x, y, s * .34, 40), W)
    core.paint(disc(x, y, s * .22, 40), MID, smooth=False)
    core.ink(s * .03, LO)


def roger(c, x, y, s):
    bones(c, x, y + s * .08, s * 1.05)
    skull(c, x, y, s * .62)
    tache = c.shape(curve([(x, y + s * .1), (x - s * .14, y + s * .07), (x - s * .3, y + s * .1), (x - s * .36, y + s * .02),
                           (x - s * .3, y + s * .17), (x - s * .12, y + s * .19), (x, y + s * .16), (x + s * .12, y + s * .19),
                           (x + s * .3, y + s * .17), (x + s * .36, y + s * .02), (x + s * .3, y + s * .1), (x + s * .14, y + s * .07)]), W)
    tache.ink(s * .03, LO)


DRAW = {"skull": straw_hat, "creeper": heart_pirates, "flower": whitebeard, "globe": marine, "piglin": red_hair,
        "mojang": blackbeard, "flow": sun_pirates, "guster": roger}


def banner(name):
    fw, fh = 20 * K, 40 * K
    c = Canvas(fw, fh)
    DRAW[name](c, fw / 2, fh * .48, fw * .72)
    face = c.done(alpha="cut")
    out = Image.new("RGBA", (64 * K, 64 * K), CLEAR)
    out.paste(face, (1 * K, 1 * K))
    out.paste(face.transpose(Image.FLIP_LEFT_RIGHT), (22 * K, 1 * K))
    return grey(out)


def shield(name, base_mask):
    fw, fh = 10 * K, 20 * K
    c = Canvas(fw, fh)
    DRAW[name](c, fw / 2, fh * .46, fw * .66)
    face = c.done(alpha="cut")
    out = Image.new("RGBA", (64 * K, 64 * K), CLEAR)
    out.paste(face, (2 * K, 2 * K))
    a = ImageChops.multiply(out.getchannel("A"), base_mask)
    out.putalpha(a)
    return grey(out)


def grey(im):
    """Pure grey, so the game's dye tint is the only colour."""
    r, g, b, a = im.split()
    l = Image.merge("RGB", (r, g, b)).convert("L")
    return Image.merge("RGBA", (l, l, l, a))


def preview(flags, out):
    """Each banner front on four dyes, as the game multiplies them."""
    dyes = [((29, 29, 33), (249, 255, 254)), ((176, 46, 38), (249, 255, 254)), ((249, 255, 254), (29, 29, 33)), ((60, 68, 170), (254, 216, 61))]
    cell_w, cell_h = 20 * K // 2, 40 * K // 2
    sheet = Image.new("RGB", (len(flags) * (cell_w + 12) + 12, len(dyes) * (cell_h + 12) + 12), (90, 90, 96))
    for i, (name, im) in enumerate(flags):
        face = im.crop((K, K, 21 * K, 41 * K)).resize((cell_w, cell_h), Image.LANCZOS)
        for j, (bg, fg) in enumerate(dyes):
            tile = Image.new("RGB", (cell_w, cell_h), bg)
            tint = Image.new("RGB", (cell_w, cell_h), fg)
            col = ImageChops.multiply(face.convert("RGB"), tint)
            tile.paste(col, (0, 0), face.getchannel("A"))
            sheet.paste(tile, (12 + i * (cell_w + 12), 12 + j * (cell_h + 12)))
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    root = HERE / "hand_mobs/entity" if a.install else Path(a.out)
    with zipfile.ZipFile(JAR) as z:
        base = Image.open(io.BytesIO(z.read("assets/minecraft/textures/entity/shield/base.png"))).convert("RGBA")
    base_mask = base.getchannel("A").resize((64 * K, 64 * K), Image.NEAREST)
    flags = []
    for name in DRAW:
        b, s = banner(name), shield(name, base_mask)
        for kind, im in (("banner", b), ("shield", s)):
            (root / kind).mkdir(parents=True, exist_ok=True)
            im.save(root / kind / f"{name}.png")
        flags.append((name, b))
    if not a.install:
        preview(flags, Path(a.out) / "flags_preview.png")
    print(f"{len(flags) * 2} pattern textures -> {root}")


if __name__ == "__main__":
    main()
