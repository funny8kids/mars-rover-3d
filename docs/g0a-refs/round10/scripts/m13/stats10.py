#!/usr/bin/env python3
"""stats10.py — colourimetric statistics for RED STARBASE Round 10 real-machine shots (m13).

Round-10 copy of the Round-9 `stats.py` ruler: every definition below is IDENTICAL to the R9 ruler
(so base10_* vs base_* / r9_* numbers stay directly comparable); only the tool name/version bumped
and the CLI `--out` metadata changed.  R10 acceptance targets are judged in base10_audit.py.

Original header:

stats.py — colourimetric statistics for RED STARBASE Round 9 real-machine shots.

PIL + numpy. Every definition is reported in the output `params` block so a reader can
reproduce or argue with the ruler:

  luma            Rec.709 on 8-bit sRGB: 0.2126 R + 0.7152 G + 0.0722 B (0..255)
  clip_pct        % pixels with luma >= 250
  clip_any_pct    % pixels with max(R,G,B) >= 250 (single-channel clipping)
  dark_pct        % pixels with luma <= 10
  bands           top / mid / bottom thirds of the frame: mean, median, p95 luma
  extra_bands     top20 (% rows 0-20), horizon (% rows 35-50), bottom20 (% rows 80-100)
  sat             HSV saturation (max-min)/max; mean and p95
  cyan/magenta/amber
                  % pixels (and % of total luma) in hue/sat/val windows:
                    cyan    hue [160,210)  sat >= 0.22  val >= 0.12
                    magenta hue [275,335)  sat >= 0.22  val >= 0.12
                    amber   hue [15,60)    sat >= 0.28  val >= 0.12
  neon_pct        % pixels with sat >= 0.45 and val >= 0.55
  hbar            "horizontal bright bar" = anamorphic-streak proxy: bright pixels (luma >=
                  150) whose horizontal run length is >= 24 px and >= 2.5x their vertical run
                  length.  share_pct (% of frame), lum_share_pct (% of total luma), mean/p95/max
                  vertical thickness (px), mean horizontal length (px).  hbar_bright repeats
                  the same ruler at luma >= 200 (the hot cores of the bars).

Usage:
  python3 stats.py IMG [IMG ...] [--out=stats.json] [--pretty]
Import:
  from stats import image_stats, aggregate_stats
"""
import json
import math
import sys

import numpy as np
from PIL import Image

PARAMS = {
    "luma": "Rec.709 on 8-bit sRGB (0..255)",
    "clip_luma": 250,
    "dark_luma": 10,
    "band_split": "rows top [0,1/3) mid [1/3,2/3) bottom [2/3,1)",
    "extra_bands": {"top20": [0.0, 0.20], "horizon": [0.35, 0.50], "bottom20": [0.80, 1.0]},
    "color_windows": {
        "cyan": {"hue": [160, 210], "sat_min": 0.22, "val_min": 0.12},
        "magenta": {"hue": [275, 335], "sat_min": 0.22, "val_min": 0.12},
        "amber": {"hue": [15, 60], "sat_min": 0.28, "val_min": 0.12},
        "neon": {"sat_min": 0.45, "val_min": 0.55},
    },
    "hbar": {"luma_min": 150, "min_len_px": 24, "min_ratio_h_over_v": 2.5},
    "hbar_bright": {"luma_min": 200, "min_len_px": 24, "min_ratio_h_over_v": 2.5},
}


def _run_lengths(mask, axis):
    """Length of the contiguous True run each True pixel belongs to, along axis (1=row, 0=col)."""
    m = mask if axis == 1 else mask.T
    out = np.zeros(m.shape, dtype=np.int32)
    for i in range(m.shape[0]):
        row = m[i]
        if not row.any():
            continue
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            out[i, s:e] = e - s
    return out if axis == 1 else out.T


def _bar_stats(lum, rgb, thr, min_len=24, min_ratio=2.5):
    mask = lum >= thr
    n_mask = int(mask.sum())
    if n_mask == 0:
        return {"threshold": thr, "pixels": 0, "share_pct": 0.0, "lum_share_pct": 0.0,
                "mean_thick_px": 0.0, "p95_thick_px": 0.0, "max_thick_px": 0, "mean_len_px": 0.0,
                "mean_sat": 0.0, "blue_red_ratio": 0.0}
    hrun = _run_lengths(mask, 1)
    vrun = _run_lengths(mask, 0)
    bar = mask & (hrun >= min_len) & (hrun >= min_ratio * vrun)
    n = int(bar.sum())
    out = {"threshold": thr, "pixels": n, "share_pct": round(100.0 * n / lum.size, 4)}
    if n == 0:
        out.update({"lum_share_pct": 0.0, "mean_thick_px": 0.0, "p95_thick_px": 0.0,
                    "max_thick_px": 0, "mean_len_px": 0.0, "mean_sat": 0.0, "blue_red_ratio": 0.0})
        return out
    vt = vrun[bar].astype(np.float64)
    ht = hrun[bar].astype(np.float64)
    px = rgb[bar].astype(np.float64)
    total_lum = float(lum.sum())
    out.update({
        "lum_share_pct": round(100.0 * float(lum[bar].sum()) / max(total_lum, 1.0), 4),
        "mean_thick_px": round(float(vt.mean()), 3),
        "p95_thick_px": round(float(np.percentile(vt, 95)), 3),
        "max_thick_px": int(vt.max()),
        "mean_len_px": round(float(ht.mean()), 2),
        "p95_len_px": round(float(np.percentile(ht, 95)), 2),
        "mean_sat": round(float(((px.max(axis=1) - px.min(axis=1)) / np.maximum(px.max(axis=1), 1.0)).mean()), 4),
        "blue_red_ratio": round(float(px[:, 2].mean() / max(px[:, 0].mean(), 1e-6)), 3),
    })
    return out


def image_stats(path):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    H, W = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    ch = mx - mn
    sat = np.where(mx > 0, ch / np.maximum(mx, 1e-6), 0.0)
    val = mx / 255.0

    # hue in degrees, 0..360
    hue = np.zeros_like(mx)
    nz = ch > 1e-6
    rmax = nz & (mx == r)
    gmax = nz & (mx == g) & ~rmax
    bmax = nz & ~rmax & ~gmax
    if rmax.any():
        hue[rmax] = (((g[rmax] - b[rmax]) / ch[rmax]) % 6.0)
    if gmax.any():
        hue[gmax] = (b[gmax] - r[gmax]) / ch[gmax] + 2.0
    if bmax.any():
        hue[bmax] = (r[bmax] - g[bmax]) / ch[bmax] + 4.0
    hue *= 60.0

    total_lum = float(lum.sum())
    total_px = float(lum.size)

    def color_share(mask):
        n = int(mask.sum())
        return {
            "pct": round(100.0 * n / total_px, 4),
            "lum_pct": round(100.0 * float(lum[mask].sum()) / max(total_lum, 1.0), 4),
            "pixels": n,
        }

    cyan_m = (hue >= 160) & (hue < 210) & (sat >= 0.22) & (val >= 0.12)
    magenta_m = (hue >= 275) & (hue < 335) & (sat >= 0.22) & (val >= 0.12)
    amber_m = (hue >= 15) & (hue < 60) & (sat >= 0.28) & (val >= 0.12)
    neon_m = (sat >= 0.45) & (val >= 0.55)

    def band(y0, y1):
        bl = lum[y0:y1]
        return {"mean": round(float(bl.mean()), 3), "median": round(float(np.median(bl)), 3),
                "p95": round(float(np.percentile(bl, 95)), 2)}

    y3 = [int(round(H * k / 3.0)) for k in (0, 1, 2, 3)]
    top, mid, bot = band(y3[0], y3[1]), band(y3[1], y3[2]), band(y3[2], y3[3])
    extra = {k: band(int(round(H * v[0])), int(round(H * v[1])))
             for k, v in PARAMS["extra_bands"].items()}

    out = {
        "file": path,
        "width": W, "height": H, "pixels": int(lum.size),
        "mean": round(float(lum.mean()), 3),
        "median": round(float(np.median(lum)), 3),
        "std": round(float(lum.std()), 3),
        "min": round(float(lum.min()), 2),
        "max": round(float(lum.max()), 2),
        "p5": round(float(np.percentile(lum, 5)), 3),
        "p95": round(float(np.percentile(lum, 95)), 3),
        "p99": round(float(np.percentile(lum, 99)), 3),
        "clip_pct": round(100.0 * float((lum >= 250).sum()) / total_px, 4),
        "clip_any_pct": round(100.0 * float((mx >= 250).sum()) / total_px, 4),
        "dark_pct": round(100.0 * float((lum <= 10).sum()) / total_px, 4),
        "bands": {"top": top, "mid": mid, "bottom": bot},
        "band_ratios": {
            "top_over_bottom": round(top["mean"] / max(bot["mean"], 1e-6), 4),
            "top_over_mid": round(top["mean"] / max(mid["mean"], 1e-6), 4),
            "mid_over_bottom": round(mid["mean"] / max(bot["mean"], 1e-6), 4),
        },
        "extra_bands": extra,
        "channel_mean": {"r": round(float(r.mean()), 3), "g": round(float(g.mean()), 3), "b": round(float(b.mean()), 3)},
        "blue_red_ratio": round(float(b.mean() / max(r.mean(), 1e-6)), 4),
        "blue_green_ratio": round(float(b.mean() / max(g.mean(), 1e-6)), 4),
        "sat_mean": round(float(sat.mean()), 4),
        "sat_p95": round(float(np.percentile(sat, 95)), 4),
        "cyan": color_share(cyan_m),
        "magenta": color_share(magenta_m),
        "amber": color_share(amber_m),
        "neon": color_share(neon_m),
        "hbar": _bar_stats(lum, a, PARAMS["hbar"]["luma_min"], PARAMS["hbar"]["min_len_px"], PARAMS["hbar"]["min_ratio_h_over_v"]),
        "hbar_bright": _bar_stats(lum, a, PARAMS["hbar_bright"]["luma_min"], PARAMS["hbar_bright"]["min_len_px"], PARAMS["hbar_bright"]["min_ratio_h_over_v"]),
    }
    return out


def _flat(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = prefix + k
        if isinstance(v, dict):
            out.update(_flat(v, key + "."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[key] = float(v)
    return out


def aggregate_stats(per_image):
    """Mean of every scalar metric across the given per-image stat dicts."""
    flats = [_flat(s) for s in per_image.values()]
    keys = sorted(set().union(*[set(f) for f in flats])) if flats else []
    agg = {}
    for k in keys:
        vals = [f[k] for f in flats if k in f]
        if vals:
            agg[k] = round(sum(vals) / len(vals), 4)
    return {"images": len(per_image), "metric_means": agg}


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    out_path = None
    pretty = False
    for a in argv[1:]:
        if a.startswith("--out="):
            out_path = a.split("=", 1)[1]
        elif a == "--pretty":
            pretty = True
    if not args:
        print(__doc__)
        return 64
    per = {}
    for p in args:
        per[p] = image_stats(p)
    res = {"tool": "stats10.py", "version": 2, "params": PARAMS, "images": per,
           "aggregate": aggregate_stats(per)}
    txt = json.dumps(res, indent=1 if pretty else None, ensure_ascii=False)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        print(json.dumps({"ok": True, "out": out_path, "images": len(per)}))
    else:
        print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
