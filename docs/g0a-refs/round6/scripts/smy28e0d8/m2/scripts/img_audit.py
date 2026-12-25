# WP-Q2 render-image analyzer: substitutes instrumented "looking at the picture" for the
# 162 Cycles previews (this session has no view_image tool). For each preview PNG it measures
#   - foreground mask vs background, bbox, frame-border clipping,
#   - disconnected foreground islands (floating bits / kit pieces), island boxes,
#   - luminance stats, clipping (white/black), contrast, edge sharpness,
#   - silhouette fill ratio + monotony (row-width profile entropy).
# Usage: python3 img_audit.py [--ascii asset:view ...]
import os, sys, json, math
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
M2 = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(M2, "..", "..", ".."))
PREV = os.environ.get("RSB_PREV_DIR") or os.path.join(M2, "previews")
DATA = os.path.join(M2, "data")
CH = " .:-=+*#%@"


def components(mask):
    """Label 4-connected components of a downsampled bool mask; returns list of stats."""
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    cur = 0
    out = []
    for y in range(h):
        row = mask[y]
        xs = np.where(row)[0]
        for x in xs:
            if lab[y, x]:
                continue
            cur += 1
            stack = [(y, x)]
            lab[y, x] = cur
            n = 0
            x0 = x1 = x; y0 = y1 = y
            while stack:
                cy, cx = stack.pop()
                n += 1
                if cx < x0: x0 = cx
                if cx > x1: x1 = cx
                if cy < y0: y0 = cy
                if cy > y1: y1 = cy
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        stack.append((ny, nx))
            out.append((n, x0, y0, x1, y1))
    out.sort(key=lambda t: -t[0])
    return out


def analyze_png(path, ds=4):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float32) / 255.0
    H, W, _ = a.shape
    # background = median of a 12px border ring
    ring = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3),
                           a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    diff = np.abs(a - bg).max(axis=2)
    # foreground threshold: > 0.055 in any channel (bg is flat world colour)
    fg = diff > 0.055
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    fg_n = int(fg.sum())
    rec = {"file": os.path.basename(path), "w": W, "h": H, "bg": [round(float(x), 3) for x in bg],
           "fg_frac": round(fg_n / (W * H), 4)}
    if fg_n > 0:
        ys, xs = np.where(fg)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        rec.update({"bbox_px": [int(x0), int(y0), int(x1), int(y1)],
                    "margins_px": [int(x0), int(y0), int(W - 1 - x1), int(H - 1 - y1)],
                    "clip_touch": bool(x0 <= 2 or y0 <= 2 or x1 >= W - 3 or y1 >= H - 3),
                    "bbox_fill": round(fg_n / max(1, (x1 - x0 + 1) * (y1 - y0 + 1)), 3),
                    "bbox_area_frac": round((x1 - x0 + 1) * (y1 - y0 + 1) / (W * H), 3)})
        fl = lum[fg]
        rec.update({"lum_mean": round(float(fl.mean()), 3), "lum_std": round(float(fl.std()), 3),
                    "lum_p05": round(float(np.percentile(fl, 5)), 3),
                    "lum_p95": round(float(np.percentile(fl, 95)), 3),
                    "white_clip_frac": round(float((fl > 0.97).mean()), 4),
                    "black_frac": round(float((fl < 0.03).mean()), 4)})
        gx = np.abs(np.diff(lum, axis=1))
        gy = np.abs(np.diff(lum, axis=0))
        fgm = fg[:, :-1] & fg[:, 1:]
        fgv = fg[:-1, :] & fg[1:, :]
        g = np.concatenate([gx[fgm], gy[fgv]])
        rec["edge_sharpness"] = round(float(g.mean()), 4) if len(g) else 0.0
        rec["edge_p99"] = round(float(np.percentile(g, 99)), 3) if len(g) else 0.0
        # downsample mask for island analysis
        h2, w2 = H // ds, W // ds
        m2 = fg[:h2 * ds, :w2 * ds].reshape(h2, ds, w2, ds).mean(axis=(1, 3)) > 0.35
        comps = components(m2)
        tot = max(1, int(m2.sum()))
        isl = [{"px_frac": round(n / tot, 4), "box": [int(x0 * ds), int(y0 * ds), int((x1 + 1) * ds), int((y1 + 1) * ds)]}
               for (n, x0, y0, x1, y1) in comps if n / tot > 0.0008]
        rec["n_islands"] = len(isl)
        rec["islands"] = isl[:8]
        rec["largest_island_frac"] = isl[0]["px_frac"] if isl else 0.0
        # silhouette row-width profile monotony
        rows = np.where(fg.any(axis=1))[0]
        widths = []
        for r in range(rows.min(), rows.max() + 1, max(1, (rows.max() - rows.min() + 1) // 64)):
            xr = np.where(fg[r])[0]
            widths.append((xr.max() - xr.min() + 1) if len(xr) else 0)
        widths = np.asarray(widths, dtype=np.float32)
        rec["width_profile_cv"] = round(float(widths.std() / max(1.0, widths.mean())), 3)
        # number of separated runs per row (holes / gaps in silhouette)
        gaps_rows = 0
        for r in range(rows.min(), rows.max() + 1, max(1, (rows.max() - rows.min() + 1) // 48)):
            xr = fg[r]
            if xr.any():
                runs = int(((xr[1:] & ~xr[:-1]).sum()) + (1 if xr[0] else 0))
                if runs > 1:
                    gaps_rows += 1
        rec["rows_with_multi_runs"] = gaps_rows
    else:
        rec["empty"] = True
    return rec, fg, lum


def ascii_thumb(path, cols=64, rows=34):
    rec, fg, lum = analyze_png(path)
    im = Image.open(path).convert("RGB").resize((cols, rows), Image.BILINEAR)
    a = np.asarray(im, dtype=np.float32) / 255.0
    l = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    bg = np.array(rec.get("bg", [0.1, 0.1, 0.1]))
    d = np.abs(a - bg).max(axis=2)
    mask = d > 0.055
    lines = []
    for y in range(rows):
        s = ""
        for x in range(cols):
            if not mask[y, x]:
                s += " "
            else:
                v = min(0.999, max(0.0, l[y, x]))
                s += CH[int(v * len(CH))]
        lines.append(s.rstrip())
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    if args and args[0] == "--ascii":
        for spec in args[1:]:
            asset, view = spec.split(":")
            p = os.path.join(PREV, "%s_%s.png" % (asset, view))
            print("=== ASCII %s ===" % spec)
            print(ascii_thumb(p))
        return
    out = {}
    for fn in sorted(os.listdir(PREV)):
        if not fn.endswith(".png"):
            continue
        asset = fn.rsplit("_", 1)[0]
        rec, _, _ = analyze_png(os.path.join(PREV, fn))
        out.setdefault(asset, {})[fn.rsplit("_", 1)[1][:-4]] = rec
    # merge frame metrics
    for asset in out:
        fp = os.path.join(DATA, "frame_%s.json" % asset)
        if os.path.exists(fp):
            fr = json.load(open(fp))
            for v, vr in fr["views"].items():
                if v in out[asset]:
                    out[asset][v]["ndc_clip"] = vr["clip_border"]
                    out[asset][v]["ndc_cover"] = round(vr["coverage_box"], 3)
    with open(os.path.join(DATA, "img_audit.json"), "w") as f:
        json.dump(out, f, indent=1)
    for asset in sorted(out):
        vs = out[asset]
        anyclip = any(v.get("clip_touch") or v.get("ndc_clip") for v in vs.values())
        isl = max(v.get("n_islands", 0) for v in vs.values())
        tints = []
        for v, r in vs.items():
            if r.get("clip_touch") or r.get("ndc_clip"):
                tints.append(v + ":CLIP")
            if r.get("n_islands", 0) > 1:
                tints.append(v + ":isl%d" % r["n_islands"])
            if r.get("white_clip_frac", 0) > 0.01:
                tints.append(v + ":white%.3f" % r["white_clip_frac"])
            if r.get("fg_frac", 1) < 0.05:
                tints.append(v + ":tiny%.3f" % r["fg_frac"])
        print("%-20s %s" % (asset, " ".join(tints) if tints else "ok"))


if __name__ == "__main__":
    main()
