"""Render a mob from the game's real boxes and UVs (the ModelPart.Cube rules), to review textures without launching the game."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

M = json.loads(Path("/home/hm/Projects/minecraft-textures/one_piece_sample/tools/mob_models.json").read_text())


def rot(x, y, z):
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def quads(model):
    """(verts 4x3 model space, uv 4x2 in texels, normal name)"""
    parts = {p["part"]: p for p in M[model]["parts"]}
    out = []
    for name, p in parts.items():
        chain = []
        cur = name
        while cur:
            chain.append(parts[cur])
            cur = cur.rsplit("/", 1)[0] if "/" in cur else None
        chain.reverse()
        R, T = np.eye(3), np.zeros(3)
        for c in chain:
            x, y, z, rx, ry, rz = c["pose"][:6]
            T = T + R @ np.array([x, y, z], float)
            R = R @ rot(rx, ry, rz)
        for cube in p["cubes"]:
            ox, oy, oz = cube["o"]
            w, h, d = cube["d"]
            g = cube.get("grow") or 0.0
            x0, y0, z0, x1, y1, z1 = ox - g, oy - g, oz - g, ox + w + g, oy + h + g, oz + d + g
            if cube.get("mirror"):
                x0, x1 = x1, x0
            u, v = cube["uv"]
            v0, v1, v2, v3 = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
            v4, v5, v6, v7 = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
            u0, u1, u2, u3, u4, u5 = u, u + d, u + d + w, u + d + w + w, u + d + w + d, u + d + w + d + w
            a0, a1, a2 = v, v + d, v + d + h
            faces = [([v5, v4, v0, v1], u1, a0, u2, a1), ([v2, v3, v7, v6], u2, a1, u3, a0), ([v0, v4, v7, v3], u0, a1, u1, a2),
                     ([v1, v0, v3, v2], u1, a1, u2, a2), ([v5, v1, v2, v6], u2, a1, u4, a2), ([v4, v5, v6, v7], u4, a1, u5, a2)]
            for vs, a, b, c_, e in faces:
                if cube.get("mirror"):
                    a, c_ = c_, a
                P = np.array([R @ np.array(q, float) + T for q in vs])
                uv = np.array([(c_, b), (a, b), (a, e), (c_, e)], float)
                if cube.get("mirror"):
                    uv = np.array([(a, b), (c_, b), (c_, e), (a, e)], float)
                out.append((P, uv))
    return out


def render(model, tex_path, yaw, pitch=22, size=460, ss=2, zoom=1.0, center=None):
    tex = np.asarray(Image.open(tex_path).convert("RGBA"), dtype=np.float32)
    tw, th = M[model]["tex"]
    W = size * ss
    frame = np.zeros((W, W, 4), dtype=np.float32)
    z = np.full((W, W), np.inf)
    qs = quads(model)
    pts = np.concatenate([q[0] for q in qs])
    # the game flips x and y when it draws a mob
    flip = np.array([-1., -1., 1.])
    pts = pts * flip
    c = (pts.min(0) + pts.max(0)) / 2 if center is None else np.array(center)
    yw, pt = math.radians(yaw), math.radians(-pitch)
    Ry = np.array([[math.cos(yw), 0, math.sin(yw)], [0, 1, 0], [-math.sin(yw), 0, math.cos(yw)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(pt), -math.sin(pt)], [0, math.sin(pt), math.cos(pt)]])
    V = Rx @ Ry
    ext = np.abs((pts - c) @ V.T).max()
    scale = W * .46 * zoom / ext
    for P, uv in qs:
        Q = ((P * flip - c) @ V.T)
        n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        shade = .62 + .38 * max(0, abs(n[1] / ln) if n[1] / ln > 0 else abs(n[2] / ln))
        S = np.stack([W / 2 + Q[:, 0] * scale, W / 2 - Q[:, 1] * scale, Q[:, 2]], 1)
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c3 = S[list(tri)]
            ta, tb, tc = uv[list(tri)]
            xs0, xs1 = int(max(min(a[0], b[0], c3[0]), 0)), int(min(max(a[0], b[0], c3[0]) + 1, W - 1))
            ys0, ys1 = int(max(min(a[1], b[1], c3[1]), 0)), int(min(max(a[1], b[1], c3[1]) + 1, W - 1))
            if xs1 < xs0 or ys1 < ys0:
                continue
            area = (b[0] - a[0]) * (c3[1] - a[1]) - (c3[0] - a[0]) * (b[1] - a[1])
            if abs(area) < 1e-6:
                continue
            py, px = np.mgrid[ys0:ys1 + 1, xs0:xs1 + 1]
            px, py = px + .5, py + .5
            w0 = ((b[0] - px) * (c3[1] - py) - (c3[0] - px) * (b[1] - py)) / area
            w1 = ((c3[0] - px) * (a[1] - py) - (a[0] - px) * (c3[1] - py)) / area
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            zz = w0 * a[2] + w1 * b[2] + w2 * c3[2]
            uu = w0 * ta[0] + w1 * tb[0] + w2 * tc[0]
            vv = w0 * ta[1] + w1 * tb[1] + w2 * tc[1]
            tx = np.clip((uu / tw * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)
            ty = np.clip((vv / th * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
            s = tex[ty, tx]
            keep = m & (s[..., 3] > 127) & (zz < z[py.astype(int), px.astype(int)])
            iy, ix = py[keep].astype(int), px[keep].astype(int)
            z[iy, ix] = zz[keep]
            frame[iy, ix, :3] = s[keep][:, :3] * shade
            frame[iy, ix, 3] = 255
    return Image.fromarray(frame.astype(np.uint8), "RGBA").reduce(ss)


def sheet(entries, out, cols, size=420):
    """entries: (model, texture, yaw, label)"""
    from PIL import ImageDraw
    rows = (len(entries) + cols - 1) // cols
    s = Image.new("RGBA", (cols * size, rows * (size + 22)), (143, 182, 255, 255))
    d = ImageDraw.Draw(s)
    for i, (model, tex, yaw, label) in enumerate(entries):
        im = render(model, tex, yaw, size=size)
        x, y = (i % cols) * size, (i // cols) * (size + 22)
        s.alpha_composite(im, (x, y + 22))
        d.text((x + 8, y + 5), label, fill=(16, 32, 58, 255))
    s.convert("RGB").save(out)


if __name__ == "__main__":
    H = Path("/home/hm/Projects/minecraft-textures/one_piece_sample/hand_mobs/entity")
    out = Path(sys.argv[1])
    sheet([
        ("CowModel", H / "cow/cow_temperate.png", 0, "temperate cow, straight on"), ("CowModel", H / "cow/cow_temperate.png", 40, "temperate cow, front"),
        ("CowModel", H / "cow/cow_temperate.png", 140, "temperate cow, rear"), ("WarmCowModel", H / "cow/cow_warm.png", 40, "warm cow"),
        ("ColdCowModel", H / "cow/cow_cold.png", 40, "cold cow"), ("BabyCowModel", H / "cow/cow_temperate_baby.png", 40, "calf"),
        ("AdultChickenModel", H / "chicken/chicken_temperate.png", 0, "chicken, straight on"), ("AdultChickenModel", H / "chicken/chicken_temperate.png", 40, "chicken, front"),
        ("AdultChickenModel", H / "chicken/chicken_temperate.png", 130, "chicken, rear"), ("ColdChickenModel", H / "chicken/chicken_cold.png", 0, "cold chicken, straight on"),
        ("ColdChickenModel", H / "chicken/chicken_cold.png", 40, "cold chicken, front"), ("BabyChickenModel", H / "chicken/chicken_temperate_baby.png", 40, "chick"),
], out / "mobs_review.png", 4)
