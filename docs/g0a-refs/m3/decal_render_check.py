#!/usr/bin/env python3
"""decal_render_check.py — measure the decals inside the delivered Cycles previews.

Replicates preview_a4.py's camera for the two straight-on views (cargo_pod right +X flank,
winch_module front -Y), projects each decal quad's 4 corners to pixel space, crops the
rendered decal, records luminance percentiles / contrast, writes enlarged crops for the
report and a machine-readable tex/decal_render_check.json.  Also prints an ASCII luminance
map of each crop so the lettering can be reviewed without an image viewer.

Run: python3 decal_render_check.py
"""
import json, math, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "previews")
TEX = os.path.join(HERE, "tex")


def camera(bmin, bmax, view, factor=1.42, res=(700, 860), lens=60.0):
    cmin, cmax = np.array(bmin, float), np.array(bmax, float)
    ctr = (cmin + cmax) / 2.0
    size = float(max(cmax - cmin))
    d = np.array(view, float); d /= np.linalg.norm(d)
    dist = size * 1.9 * factor
    cam = ctr + d * dist
    fwd = -d
    up = np.array([0.0, 0.0, 1.0])
    up = up - np.dot(up, fwd) * fwd; up /= np.linalg.norm(up)
    right = np.cross(fwd, up); right /= np.linalg.norm(right)
    f = res[1] / (2.0 * math.tan(math.atan(18.0 / lens)))

    def proj(P):
        v = np.array(P, float) - cam
        dep = np.dot(v, fwd)
        return (res[0] / 2 + f * np.dot(v, right) / dep,
                res[1] / 2 - f * np.dot(v, up) / dep)
    return proj, size, ctr


def check(name, bmin, bmax, view, corners, on_light, out_png, tag):
    proj, size, ctr = camera(bmin, bmax, view)
    pts = [proj(c) for c in corners]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
    im = Image.open(os.path.join(PREV, name)).convert("RGB")
    crop = im.crop((x0, y0, x1, y1))
    a = np.asarray(crop).astype(float)
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    p5, p50, p95 = [float(v) for v in np.percentile(lum, [5, 50, 95])]
    res = dict(
        preview=name, projected_rect=[x0, y0, x1, y1], crop_px=[x1 - x0, y1 - y0],
        lum_p5=round(p5, 1), lum_p50=round(p50, 1), lum_p95=round(p95, 1),
        dark_share_lt80=round(float((lum < 80).mean()), 3),
        bright_share_gt150=round(float((lum > 150).mean()), 3),
        percentile_contrast=round((p95 + 5.0) / (p5 + 5.0), 2),
        out_png=os.path.relpath(out_png, HERE),
    )
    # enlarge crop 4x for the report
    crop.resize((crop.width * 4, crop.height * 4), Image.LANCZOS).save(out_png)
    # ASCII of the crop (report self-check)
    cols = 110
    rows = max(6, int(round(cols * crop.height / crop.width * 0.5)))
    g = np.asarray(crop.convert("L").resize((cols, rows), Image.BILINEAR)).astype(float) / 255.0
    chars = " .:-=+*#%@"
    ascii_lines = ["".join(chars[min(9, int(v * 10))] for v in g[r]) for r in range(rows)]
    print("==", tag, name, res)
    print("\n".join(ascii_lines))
    return res, ascii_lines


def main():
    out = {"cargo_decal": None, "winch_decal": None}
    # cargo pod +X flank decal: x=0.6535, y in [-0.25,0.25], z in [0.225,0.375]
    cargo_corners = [(0.6535, -0.25, 0.375), (0.6535, 0.25, 0.375),
                     (0.6535, 0.25, 0.225), (0.6535, -0.25, 0.225)]
    r, asc = check("cargo_pod_right.png", (-0.6985, -0.562, 0.0), (0.6985, 0.554, 0.8645),
                   (1, 0, 0.06), cargo_corners, True,
                   os.path.join(TEX, "check_render_cargo_decal_x4.png"), "CARGO_RENDER")
    r["ascii"] = asc
    out["cargo_decal"] = r
    # winch front decal: y=-0.3575, x in [-0.11,0.11], z in [0.1325,0.1875]
    winch_corners = [(-0.11, -0.3575, 0.1875), (0.11, -0.3575, 0.1875),
                     (0.11, -0.3575, 0.1325), (-0.11, -0.3575, 0.1325)]
    r, asc = check("winch_module_front.png", (-0.486, -0.5561, -0.1692), (0.506, 0.108, 0.26),
                   (0, -1, 0.10), winch_corners, False,
                   os.path.join(TEX, "check_render_winch_decal_x4.png"), "WINCH_RENDER")
    r["ascii"] = asc
    out["winch_decal"] = r
    with open(os.path.join(TEX, "decal_render_check.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("DECAL_RENDER_CHECK_WRITTEN")


if __name__ == "__main__":
    main()
