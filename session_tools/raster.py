"""Software render of the page's own mesh (bins.json), with the same shading and filtering rules as the viewer."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SP = Path(__file__).resolve().parent
bins = json.loads((SP / "bins.json").read_text())
CUT = {"oak_leaves", "cherry_leaves", "glass", "poppy", "dandelion", "short_grass"}
VIEWS = {
    "full": ((15, 8.5, 15), (47, 31, 53)),
    "cottage": ((16.5, 11, 12), (21.5, 13.5, 27)),
    "tree": ((6, 15, 11), (-5, 12, 25)),
    "ore": ((25, 11, 20), (33, 14, 33)),
}


def render(texset, view, w=1200, h=675, ss=2, fov=38):
    W, H = w * ss, h * ss
    target, eye = (np.array(v, float) for v in VIEWS[view])
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    focal = (H / 2) / np.tan(np.radians(fov) / 2)

    t = np.linspace(0, 1, H)[:, None, None]
    top, mid, low = np.array([111, 159, 255.]), np.array([169, 201, 255.]), np.array([213, 230, 255.])
    sky = np.where(t < .62, top + (mid - top) * t / .62, mid + (low - mid) * (t - .62) / .38)
    frame = np.broadcast_to(sky, (H, W, 3)).copy()
    zbuf = np.full((H, W), np.inf)

    keys = sorted(bins, key=lambda k: k == "water_still")
    for key in keys:
        b = bins[key]
        tex = Image.open(SP / "baked" / texset / f"{key}.png").convert("RGBA")
        tex = np.asarray(tex.crop((0, 0, tex.width, tex.width)), dtype=np.float32)
        ts = tex.shape[0]
        pos = np.array(b["pos"], float).reshape(-1, 3)
        uv = np.array(b["uv"], float).reshape(-1, 2)
        col = np.array(b["col"], float).reshape(-1, 3)[:, 0]
        ind = np.array(b["ind"], int).reshape(-1, 3)
        rel = pos - eye
        cx, cy, cz = rel @ r, rel @ u, rel @ f
        sx = W / 2 + focal * cx / np.maximum(cz, 1e-3)
        sy = H / 2 - focal * cy / np.maximum(cz, 1e-3)
        cut = key in CUT
        water = key == "water_still"
        for i0, i1, i2 in ind:
            zs = cz[[i0, i1, i2]]
            if zs.min() < .2:
                continue
            xs, ys = sx[[i0, i1, i2]], sy[[i0, i1, i2]]
            area = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
            if abs(area) < 1e-6 or (not cut and area > 0):  # screen y points down, so front faces are negative
                continue
            x0, x1 = max(int(xs.min()), 0), min(int(xs.max()) + 1, W - 1)
            y0, y1 = max(int(ys.min()), 0), min(int(ys.max()) + 1, H - 1)
            if x1 < x0 or y1 < y0:
                continue
            px, py = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            w0 = ((xs[1] - px) * (ys[2] - py) - (xs[2] - px) * (ys[1] - py)) / area
            w1 = ((xs[2] - px) * (ys[0] - py) - (xs[0] - px) * (ys[2] - py)) / area
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            iz = w0 / zs[0] + w1 / zs[1] + w2 / zs[2]
            z = 1 / np.where(iz > 0, iz, 1e-9)
            ys_i, xs_i = np.nonzero(m)
            ys_i, xs_i = ys_i + y0, xs_i + x0
            zz = z[m]
            vis = zz < zbuf[ys_i, xs_i]
            if not vis.any():
                continue
            ys_i, xs_i, zz = ys_i[vis], xs_i[vis], zz[vis]
            a, c, e = (w[m][vis] for w in (w0, w1, w2))
            persp = zz
            uu = (a * uv[i0, 0] / zs[0] + c * uv[i1, 0] / zs[1] + e * uv[i2, 0] / zs[2]) * persp
            vv = (a * uv[i0, 1] / zs[0] + c * uv[i1, 1] / zs[1] + e * uv[i2, 1] / zs[2]) * persp
            ll = (a * col[i0] / zs[0] + c * col[i1] / zs[1] + e * col[i2] / zs[2]) * persp
            tx = np.clip((uu * ts).astype(int), 0, ts - 1)
            ty = np.clip(((1 - vv) * ts).astype(int), 0, ts - 1)
            s = tex[ty, tx]
            alpha = s[:, 3] / 255
            rgb = s[:, :3] * ll[:, None]
            if water:
                frame[ys_i, xs_i] = frame[ys_i, xs_i] * (1 - alpha[:, None]) + rgb * alpha[:, None]
                continue
            keep = alpha > .4
            frame[ys_i[keep], xs_i[keep]] = rgb[keep]
            zbuf[ys_i[keep], xs_i[keep]] = zz[keep]
    im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGB")
    return im.reduce(ss)


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        texset, view = spec.split(":")
        out = SP / f"r-{texset}-{view}.png"
        render(texset, view).save(out)
        print(out.name)
