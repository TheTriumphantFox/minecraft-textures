"""
op_faces.py -- portraits for the Wanted posters in gen_paintings.py. Fan art, for personal use.

Each function draws one bust on a 200 x 200 canvas (head about 70 across, shoulders at the bottom) and
returns the finished picture; the poster scales it into its photo box. None of these characters is a mob
in the pack: the villagers and illagers have their own cast (gen_crew.py), one role per character.
"""
import math

from op_canvas import INK, WHITE, Canvas, curve, dark, disc, lite, rgb, ribbon

N = 200
SKIN, SKIN_LO = rgb("f6c79a"), rgb("dd9f70")
TAN, TAN_LO = rgb("d9a06c"), rgb("b07848")
PALE, PALE_LO = rgb("f8dcc0"), rgb("e0b494")
PHOTO = rgb("e9dcc4")


def canvas():
    c = Canvas(N, N, bg=PHOTO)
    return c


def bust(c, coat, lo=None, open_to=None, inner=None, w=1.0):
    """Shoulders and chest; open_to leaves a V of `inner` down the middle."""
    lo = lo or dark(coat)
    sh = c.shape(curve([(100 - 92 * w, N + 4), (100 - 84 * w, 168), (100 - 52 * w, 150), (100, 146), (100 + 52 * w, 150),
                        (100 + 84 * w, 168), (100 + 92 * w, N + 4)], closed=False) + [(100 + 92 * w, N + 6), (100 - 92 * w, N + 6)], coat)
    sh.paint([(100 + 20 * w, 140), (100 + 100 * w, 140), (100 + 100 * w, N + 8), (100 + 40 * w, N + 8)], lo, smooth=False)
    if open_to:
        sh.paint([(100 - 18, 146), (100 + 18, 146), (100, open_to)], inner, smooth=False)
        sh.line([(82, 146), (100, open_to)], 2.5, taper=False).line([(118, 146), (100, open_to)], 2.5, taper=False)
    sh.ink(4)
    return sh


def neck(c, skin, lo, w=16):
    n = c.shape([(100 - w, 120), (100 + w, 120), (100 + w, 152), (100, 158), (100 - w, 152)], skin)
    n.paint([(100 - w, 120), (100 + w, 120), (100 + w, 136), (100 - w, 140)], lo, smooth=False)
    n.ink(3)


def head(c, skin, lo, cx=100, cy=90, w=34, h=42, jaw=.62, chin=0.0):
    """Face: round top, cheeks, a jaw narrowing to the chin; the cel shadow falls on the right."""
    pts = [(cx - w, cy - h * .15), (cx - w * .92, cy - h * .62), (cx - w * .55, cy - h * .95), (cx, cy - h * 1.02), (cx + w * .55, cy - h * .95),
           (cx + w * .92, cy - h * .62), (cx + w, cy - h * .15), (cx + w * .95, cy + h * .3), (cx + w * jaw, cy + h * .72),
           (cx + w * .2, cy + h * (.98 + chin)), (cx - w * .2, cy + h * (.98 + chin)), (cx - w * jaw, cy + h * .72), (cx - w * .95, cy + h * .3)]
    f = c.shape(curve(pts), skin)
    f.paint([(cx + w * .35, cy - h * 2), (cx + w * 2, cy - h * 2), (cx + w * 2, cy + h * 2), (cx + w * .15, cy + h * 2)], lo, smooth=False)
    f.paint([(cx - w * 1.2, cy + h * .86), (cx + w * 1.2, cy + h * .86), (cx + w * 1.2, cy + h * 2), (cx - w * 1.2, cy + h * 2)], lo, smooth=False)
    f.ink(4)
    return f


def ear(c, x, y, skin, lo, side):
    e = c.shape(curve([(x, y - 9), (x + side * 7, y - 7), (x + side * 8, y + 2), (x + side * 3, y + 9), (x, y + 6)]), skin)
    e.line([(x + side * 2, y - 4), (x + side * 5, y), (x + side * 2, y + 4)], 1.6, lo)
    e.ink(3)


def eye(c, x, y, side, w=9, h=5, iris=INK, white=WHITE, lid=True, glint=True, tilt=0.0):
    """An almond eye: lid line heavier on top, round iris, one glint."""
    e = c.shape(curve([(x - w, y + side * tilt), (x - w * .3, y - h - side * tilt * .3), (x + w * .4, y - h * .9), (x + w, y - side * tilt),
                       (x + w * .3, y + h * .7), (x - w * .4, y + h * .6)]), white)
    e.paint(disc(x + side * 1, y, h * .95, 18), iris, smooth=False)
    if glint:
        e.paint(disc(x + side * 1 - 1.6, y - 1.6, h * .3, 10), WHITE, smooth=False)
    if lid:
        c.stroke([(x - w - 1, y + side * tilt + 1), (x - w * .3, y - h - side * tilt * .3 - .5), (x + w * .4, y - h * .95 - .5), (x + w + 1.5, y - side * tilt)], 3.6, taper=True)
    return e


def brow(c, x, y, side, ln=11, tilt=4, w=3.6, col=INK):
    c.stroke([(x - ln * side * .1 - ln / 2, y + tilt * side * 0 + (tilt if side > 0 else -tilt) * 0), (x, y - 2), (x + ln / 2, y + tilt * side)], w, col)


def brows(c, cx, y, sep=15, ln=14, angry=0.0, w=3.8, col=INK):
    for s in (-1, 1):
        x = cx + s * sep
        inner, outer = (x - s * ln / 2, y + angry), (x + s * ln / 2, y - angry * .4)
        c.stroke([inner, ((inner[0] + outer[0]) / 2, y - 2), outer], w, col)


def nose(c, x, y, lo, ln=7):
    c.stroke([(x + 1, y - ln), (x + 3, y), (x - 1, y + 2)], 2.2, lo)


def mouth_line(c, x, y, w=10, bend=2.5, col=INK, th=2.6):
    c.stroke([(x - w, y - bend * .3), (x, y + bend), (x + w, y - bend * .3)], th, col)


def grin(c, x, y, w=16, h=9, teeth=True, gap=None):
    m = c.shape(curve([(x - w, y - 2), (x, y - 1), (x + w, y - 2), (x + w * .6, y + h * .7), (x, y + h), (x - w * .6, y + h * .7)]), rgb("7a1f22"))
    if teeth:
        m.paint([(x - w, y - 4), (x + w, y - 4), (x + w, y + h * .42), (x - w, y + h * .42)], WHITE, smooth=False)
        for t in range(-3, 4):
            m.line([(x + t * w / 4, y - 3), (x + t * w / 4, y + h * .4)], 1.2, rgb("9a9a9a"), taper=False, smooth=False)
        if gap:
            for gx in gap:
                m.paint([(x + gx - 2.4, y - 3), (x + gx + 2.4, y - 3), (x + gx + 2.4, y + h * .45), (x + gx - 2.4, y + h * .45)], rgb("7a1f22"), smooth=False)
    m.ink(3)
    return m


def hair(c, pts, col, lo=None, strands=(), sw=2.2):
    h = c.shape(curve(pts), col)
    for s in strands:
        h.line(s, sw, lo or dark(col))
    h.ink(4)
    return h


def hat_brim(c, cx, y, w, h, col, lo=None):
    b = c.shape(curve([(cx - w, y), (cx - w * .5, y - h), (cx, y - h * 1.1), (cx + w * .5, y - h), (cx + w, y), (cx + w * .4, y + h * .6), (cx - w * .4, y + h * .6)]), col)
    b.cel(lo or dark(col), 5).ink(4)
    return b


# ---------------------------------------------------------------- the portraits

def shanks():
    c = canvas()
    cloak, shirt = rgb("2a2a33"), rgb("f3efe4")
    bust(c, cloak, rgb("17171d"), open_to=196, inner=shirt, w=1.05)
    neck(c, SKIN, SKIN_LO)
    red, red_lo = rgb("d8262c"), rgb("9e161c")
    hair(c, [(60, 92), (58, 60), (70, 40), (92, 32), (118, 34), (138, 46), (146, 70), (142, 100), (136, 80), (128, 62), (108, 56),
             (90, 62), (74, 74), (68, 96)], red, red_lo)
    head(c, SKIN, SKIN_LO, cy=92, w=33, h=40)
    ear(c, 67, 92, SKIN, SKIN_LO, -1)
    hair(c, [(64, 70), (72, 46), (96, 38), (124, 42), (138, 60), (134, 72), (120, 58), (104, 66), (110, 54), (92, 62), (80, 58), (76, 74)],
         red, red_lo, strands=[[(84, 50), (92, 58)], [(112, 46), (118, 56)]])
    brows(c, 100, 79, sep=15, ln=13, angry=-1)
    eye(c, 85, 90, -1, w=8, h=4.4)
    eye(c, 115, 90, 1, w=8, h=4.4)
    for i in range(3):  # the three scars over his left eye
        c.stroke([(111 + i * 5, 74), (113 + i * 5, 90), (114 + i * 5, 104)], 2.4, rgb("a8323a"), taper=True)
    nose(c, 100, 100, SKIN_LO)
    c.stroke([(90, 114), (100, 117), (111, 113)], 2.6)
    for x, y in ((88, 124), (94, 127), (100, 128), (106, 127), (112, 124), (97, 122), (104, 122)):
        c.shape(disc(x, y, 1.1, 8), dark(SKIN_LO, .8))
    return c.done()


def mihawk():
    c = canvas()
    coat = rgb("1f1f24")
    bust(c, coat, rgb("101014"), open_to=186, inner=rgb("8a1d2b"), w=.95)
    neck(c, PALE, PALE_LO, 14)
    head(c, PALE, PALE_LO, cy=94, w=31, h=41, jaw=.55, chin=.06)
    ear(c, 70, 94, PALE, PALE_LO, -1)
    ear(c, 130, 94, PALE, PALE_LO, 1)
    hair(c, [(68, 86), (70, 64), (84, 56), (116, 56), (130, 64), (132, 84), (124, 72), (110, 70), (96, 74), (80, 72)], rgb("1c1c22"))
    brows(c, 100, 81, sep=14, ln=13, angry=3.5, w=4)
    hawk = rgb("f2b632")
    eye(c, 86, 91, -1, w=8, h=3.4, iris=hawk, tilt=2)
    eye(c, 114, 91, 1, w=8, h=3.4, iris=hawk, tilt=2)
    for x in (87, 115):
        c.shape(disc(x, 91, 1.1, 8), INK)
    nose(c, 100, 104, PALE_LO, 9)
    c.stroke([(100, 111), (92, 112), (84, 108), (80, 104)], 2.6)  # the curled mustache
    c.stroke([(100, 111), (108, 112), (116, 108), (120, 104)], 2.6)
    c.stroke([(92, 117), (108, 117)], 2.2)
    c.shape([(96, 124), (104, 124), (100, 140)], rgb("1c1c22")).ink(2.4)  # the pointed beard
    hat = rgb("2b2b32")
    c.shape(curve([(74, 60), (80, 34), (100, 28), (120, 34), (126, 60)]) + [(126, 62), (74, 62)], hat).cel(dark(hat), 6).ink(4)
    hat_brim(c, 100, 62, 66, 10, hat)
    c.shape(ribbon([(108, 40), (132, 22), (162, 12), (176, 18)], lambda t: 3 + 9 * math.sin(math.pi * t)), rgb("f4f0e8")).ink(3)  # the plume
    return c.done()


def crocodile():
    c = canvas()
    fur, coat = rgb("4a3a2c"), rgb("2f4a3a")
    bust(c, coat, dark(coat), open_to=192, inner=rgb("e8d8b0"), w=1.0)
    for x in range(14, 190, 14):  # the fur collar
        c.shape(disc(x, 160 + 6 * math.sin(x), 12, 16), fur).ink(3)
    neck(c, PALE, PALE_LO, 15)
    head(c, PALE, PALE_LO, cy=92, w=33, h=41, jaw=.6)
    ear(c, 67, 94, PALE, PALE_LO, -1)
    ear(c, 133, 94, PALE, PALE_LO, 1)
    hair(c, [(66, 86), (64, 62), (78, 44), (100, 38), (124, 44), (136, 62), (134, 86), (128, 64), (112, 56), (90, 56), (72, 66)], rgb("17171d"),
         strands=[[(80, 52), (100, 48), (122, 52)], [(76, 60), (100, 54), (126, 60)]], sw=1.6)
    brows(c, 100, 80, sep=15, ln=14, angry=3)
    eye(c, 86, 89, -1, w=8, h=3.6, tilt=1.5)
    eye(c, 114, 89, 1, w=8, h=3.6, tilt=1.5)
    c.stroke([(66, 98), (84, 97), (100, 98), (116, 97), (134, 98)], 2.6, rgb("8a5a4a"), taper=False)  # the scar across the face
    for x in range(70, 134, 6):
        c.stroke([(x, 94), (x + 1, 102)], 1.4, rgb("8a5a4a"), taper=False)
    nose(c, 100, 106, PALE_LO)
    mouth_line(c, 96, 116, w=9, bend=-1)
    cig = c.shape(ribbon([(108, 116), (126, 120), (138, 122)], 3.4), rgb("8a5a30"))
    cig.ink(2.4)
    c.shape(disc(139, 122, 3.2, 10), rgb("ff7a2a"))
    for i, (x, y) in enumerate(((146, 108), (152, 92), (148, 76))):
        c.shape(disc(x, y, 5 + i * 1.5, 16), rgb("d8d8d8")).ink(2)
    return c.done()


def roger():
    c = canvas()
    coat, collar = rgb("c0272d"), rgb("f3efe4")
    bust(c, coat, rgb("8c181d"), open_to=196, inner=rgb("f3efe4"), w=1.05)
    neck(c, SKIN, SKIN_LO)
    hair(c, [(62, 96), (56, 64), (66, 40), (82, 28), (98, 22), (118, 26), (136, 40), (146, 64), (140, 98), (132, 72), (118, 58), (100, 56), (80, 62), (70, 74)],
         rgb("1c1c22"))
    head(c, SKIN, SKIN_LO, cy=94, w=33, h=40)
    ear(c, 67, 94, SKIN, SKIN_LO, -1)
    ear(c, 133, 94, SKIN, SKIN_LO, 1)
    hair(c, [(66, 74), (66, 54), (80, 40), (100, 36), (120, 40), (134, 54), (134, 74), (126, 60), (116, 66), (108, 56), (96, 64), (86, 56), (76, 66)], rgb("1c1c22"))
    brows(c, 100, 80, sep=15, ln=14, angry=-1.5, w=4.4)
    eye(c, 86, 90, -1, w=8, h=4.4)
    eye(c, 114, 90, 1, w=8, h=4.4)
    nose(c, 100, 102, SKIN_LO)
    grin(c, 100, 113, w=17, h=10)
    tache = c.shape(curve([(100, 108), (88, 106), (76, 102), (66, 88), (64, 96), (72, 110), (88, 114), (100, 111), (112, 114), (128, 110), (136, 96), (134, 88),
                           (124, 102), (112, 106)]), rgb("1c1c22"))
    tache.ink(2.6)
    return c.done()


def doflamingo():
    c = canvas()
    pink, pink_lo = rgb("f06aa8"), rgb("c04a84")
    for i, x in enumerate(range(4, 200, 16)):  # the feather coat
        c.shape(curve([(x - 14, 200), (x - 10, 156 + 6 * (i % 2)), (x, 146 + 4 * (i % 3)), (x + 10, 156), (x + 14, 200)]), pink if i % 2 else lite(pink, .2)).ink(3)
    neck(c, TAN, TAN_LO, 15)
    head(c, TAN, TAN_LO, cy=94, w=33, h=41, jaw=.66)
    ear(c, 67, 96, TAN, TAN_LO, -1)
    ear(c, 133, 96, TAN, TAN_LO, 1)
    blond = rgb("f5d24a")
    hair(c, [(66, 80), (68, 58), (76, 48), (82, 40), (90, 50), (96, 36), (104, 48), (112, 36), (118, 50), (126, 42), (130, 58), (134, 80), (124, 66), (100, 62), (76, 66)],
         blond, dark(blond, .8))
    glass = c.shape(curve([(64, 84), (100, 80), (136, 84), (130, 98), (112, 100), (100, 92), (88, 100), (70, 98)]), rgb("e0405a"))
    glass.paint([(64, 84), (136, 84), (136, 88), (64, 88)], rgb("ff8a9a"), smooth=False)
    glass.ink(3.2)
    nose(c, 100, 104, TAN_LO)
    grin(c, 100, 114, w=22, h=11)
    return c.done()


def whitebeard():
    c = canvas()
    coat = rgb("f3efe4")
    bust(c, TAN, TAN_LO, w=1.15)
    for s in (-1, 1):  # the captain's coat on the shoulders
        c.shape([(100 + s * 40, 152), (100 + s * 110, 160), (100 + s * 110, 205), (100 + s * 52, 205)], coat).ink(3.5)
    for x in (88, 104):
        c.stroke([(x, 168), (x + 12, 196)], 2.4, TAN_LO)
    neck(c, TAN, TAN_LO, 18)
    head(c, TAN, TAN_LO, cy=92, w=36, h=42, jaw=.72)
    ear(c, 64, 94, TAN, TAN_LO, -1)
    ear(c, 136, 94, TAN, TAN_LO, 1)
    band = rgb("2a2a33")
    c.shape(curve([(62, 76), (66, 52), (84, 40), (100, 38), (116, 40), (134, 52), (138, 76), (120, 70), (100, 68), (80, 70)]), band).ink(4)
    c.shape(ribbon([(136, 64), (150, 76), (156, 92)], 4), band).ink(2.6)
    brows(c, 100, 80, sep=16, ln=14, angry=2, w=4.4, col=rgb("f0efe8"))
    eye(c, 86, 89, -1, w=8, h=3.8)
    eye(c, 114, 89, 1, w=8, h=3.8)
    nose(c, 100, 102, TAN_LO, 9)
    mouth_line(c, 100, 120, w=10, bend=1)
    tache = c.shape(curve([(100, 108), (86, 108), (70, 102), (58, 86), (48, 60), (56, 64), (64, 84), (76, 96), (90, 101), (100, 102), (110, 101), (124, 96),
                           (136, 84), (144, 64), (152, 60), (142, 86), (130, 102), (114, 108)]), WHITE)
    tache.cel(rgb("d8d8d0"), 3).ink(3.2)
    return c.done()


def blackbeard():
    c = canvas()
    coat = rgb("22222a")
    bust(c, coat, rgb("121216"), open_to=190, inner=rgb("e8e0c8"), w=1.2)
    neck(c, TAN, TAN_LO, 18)
    curly = rgb("1c1c22")
    for x, y, r in ((62, 70, 12), (70, 54, 12), (86, 44, 12), (104, 42, 12), (122, 46, 12), (136, 58, 12), (140, 76, 11), (58, 88, 10)):
        c.shape(disc(x, y, r, 16), curly).ink(3)
    head(c, TAN, TAN_LO, cy=94, w=38, h=40, jaw=.82)
    ear(c, 62, 94, TAN, TAN_LO, -1)
    ear(c, 138, 94, TAN, TAN_LO, 1)
    band = rgb("c0272d")
    c.shape(curve([(62, 74), (70, 60), (100, 54), (130, 60), (138, 74), (100, 68)]), band).ink(3.5)
    brows(c, 100, 80, sep=16, ln=13, angry=-1, w=4.4)
    eye(c, 86, 89, -1, w=7, h=4.4)
    eye(c, 114, 89, 1, w=7, h=4.4)
    c.shape(disc(100, 102, 6, 14), rgb("e0805a")).ink(2.4)
    for x, y, r in ((70, 122, 9), (80, 130, 9), (92, 135, 9), (108, 135, 9), (120, 130, 9), (130, 122, 9), (100, 140, 9)):
        c.shape(disc(x, y, r, 14), curly).ink(2.6)
    grin(c, 100, 112, w=18, h=11, gap=(-6, 9))
    return c.done()


def hancock():
    c = canvas()
    black = rgb("17171d")
    c.shape(curve([(66, 60), (100, 46), (134, 60), (146, 110), (150, 170), (158, 204), (42, 204), (50, 170), (54, 110)]), black).ink(3)  # long hair behind
    bust(c, rgb("c0272d"), rgb("8c181d"), w=.9)
    neck(c, PALE, PALE_LO, 12)
    head(c, PALE, PALE_LO, cy=94, w=30, h=40, jaw=.5, chin=.04)
    c.shape([(64, 66), (100, 52), (136, 66), (136, 80), (64, 80)], black).ink(3.5)  # the straight fringe
    for s in (-1, 1):  # side locks framing the face
        c.shape(ribbon([(100 + s * 30, 70), (100 + s * 33, 110), (100 + s * 31, 150), (100 + s * 36, 176)], lambda t: 7 - 4 * t), black).ink(3)
    lid = rgb("4a2a5a")
    eye(c, 87, 92, -1, w=8, h=4.4, iris=lid, tilt=1.2)
    eye(c, 113, 92, 1, w=8, h=4.4, iris=lid, tilt=1.2)
    for s in (-1, 1):
        c.stroke([(100 + s * 6, 82), (100 + s * 14, 79), (100 + s * 22, 81)], 2.2)
    nose(c, 100, 104, PALE_LO, 6)
    c.shape(curve([(92, 116), (100, 114), (108, 116), (100, 120)]), rgb("d8303a")).ink(1.6)
    snake = rgb("f2c230")
    for x in (64, 136):  # the snake earrings
        c.shape(ribbon([(x, 104), (x + 4, 112), (x - 3, 118), (x + 2, 126)], 2.6), snake).ink(1.8)
    return c.done()


def big_mom():
    c = canvas()
    pinkh, dress = rgb("f58ab8"), rgb("f4a8c8")
    for x, y, r in ((52, 110, 18), (48, 86, 17), (58, 62, 17), (76, 46, 16), (100, 40, 16), (124, 46, 16), (142, 62, 17), (152, 86, 17), (148, 110, 18),
                    (44, 134, 16), (156, 134, 16)):
        c.shape(disc(x, y, r, 18), pinkh).ink(3)
    bust(c, dress, dark(dress), w=1.2)
    neck(c, PALE, PALE_LO, 18)
    head(c, PALE, PALE_LO, cy=100, w=40, h=42, jaw=.82)
    eye(c, 84, 94, -1, w=8, h=4.6)
    eye(c, 116, 94, 1, w=8, h=4.6)
    for s in (-1, 1):
        c.stroke([(100 + s * 8, 84), (100 + s * 16, 81), (100 + s * 24, 84)], 3)
    nose(c, 100, 106, PALE_LO, 6)
    m = grin(c, 100, 116, w=26, h=13)
    c.stroke([(74, 115), (100, 113), (126, 115)], 3, rgb("d8303a"), taper=False)
    hat = rgb("2a2a33")
    c.shape(curve([(66, 50), (80, 22), (100, 16), (120, 22), (134, 50)]) + [(134, 52), (66, 52)], hat).cel(dark(hat), 5).ink(4)
    hat_brim(c, 100, 52, 56, 9, hat)
    c.shape(disc(100, 34, 6, 12), WHITE).ink(2)  # the skull badge
    return c.done()


def kaido():
    c = canvas()
    coat = rgb("5a3a6a")
    bust(c, coat, dark(coat), open_to=196, inner=TAN, w=1.25)
    neck(c, TAN, TAN_LO, 19)
    black = rgb("17171d")
    c.shape(curve([(64, 62), (100, 50), (136, 62), (150, 110), (166, 160), (150, 186), (124, 150), (76, 150), (50, 186), (34, 160), (50, 110)]), black).ink(3)
    head(c, TAN, TAN_LO, cy=96, w=36, h=42, jaw=.74)
    ear(c, 64, 96, TAN, TAN_LO, -1)
    ear(c, 136, 96, TAN, TAN_LO, 1)
    hair(c, [(62, 82), (64, 60), (82, 46), (100, 44), (118, 46), (136, 60), (138, 82), (126, 66), (100, 64), (74, 66)], black)
    horn = rgb("e8e2d0")
    for s in (-1, 1):
        c.shape(curve([(100 + s * 24, 56), (100 + s * 40, 30), (100 + s * 56, 8), (100 + s * 50, 30), (100 + s * 36, 58)]), horn).cel(rgb("b8b2a0"), 3).ink(3)
    brows(c, 100, 82, sep=15, ln=15, angry=5, w=4.8)
    eye(c, 86, 92, -1, w=8, h=3.4, tilt=2.5)
    eye(c, 114, 92, 1, w=8, h=3.4, tilt=2.5)
    nose(c, 100, 106, TAN_LO, 9)
    beard = c.shape(curve([(70, 118), (100, 122), (130, 118), (122, 146), (100, 156), (78, 146)]), black)
    beard.ink(3)
    c.stroke([(100, 113), (86, 114), (72, 122), (66, 132)], 3.2)
    c.stroke([(100, 113), (114, 114), (128, 122), (134, 132)], 3.2)
    mouth_line(c, 100, 120, w=9, bend=-2, col=rgb("f0e0d0"))
    return c.done()


FACES = {"shanks": shanks, "mihawk": mihawk, "crocodile": crocodile, "roger": roger, "doflamingo": doflamingo,
         "whitebeard": whitebeard, "blackbeard": blackbeard, "hancock": hancock, "big_mom": big_mom, "kaido": kaido}
