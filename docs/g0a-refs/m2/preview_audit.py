#!/usr/bin/env python3
"""preview_audit.py — numeric sanity of the A1 preview PNGs (PIL + numpy, no viewer needed).

For every previews/*.png: size, mean/p05/p50/p95 luminance, fraction below 45 (the GDD
target-frame "below45" gate), fraction above 250 (clip), mean |gradient| (detail proxy)
and the bounding box of pixels that differ from the modal background (subject fill).
Writes preview_stats.json and prints a markdown-ish table.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "previews", "*.png"))):
    im = Image.open(f).convert("RGB")
    a = np.asarray(im).astype(float)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    g = np.asarray(im.convert("L")).astype(float)
    edge = float(np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean())
    bg = np.median(lum)
    mask = np.abs(lum - bg) > 18
    ys, xs = np.where(mask)
    subj_h = 100.0 * (ys.max() - ys.min()) / lum.shape[0] if len(ys) else 0.0
    subj_w = 100.0 * (xs.max() - xs.min()) / lum.shape[1] if len(xs) else 0.0
    hue_amber = float(((a[..., 0] > a[..., 2] + 30) & (a[..., 0] > 110) & (a[..., 0] >= a[..., 1])).mean())
    rows.append(dict(file=os.path.basename(f), w=im.size[0], h=im.size[1], bytes=os.path.getsize(f),
                     mean=round(float(lum.mean()), 1), p05=round(float(np.percentile(lum, 5)), 1),
                     p50=round(float(np.percentile(lum, 50)), 1),
                     p95=round(float(np.percentile(lum, 95)), 1),
                     frac_below_45=round(float((lum < 45).mean()), 4),
                     frac_above_250=round(float((lum > 250).mean()), 4),
                     edge_grad=round(edge, 2), subject_h_pct=round(float(subj_h), 1),
                     subject_w_pct=round(float(subj_w), 1), amber_frac=round(hue_amber, 4)))
json.dump(rows, open(os.path.join(HERE, "preview_stats.json"), "w"), indent=1)
print("%-30s %4s %4s %6s %6s %6s %8s %8s %6s %6s" % ("file", "w", "h", "mean", "p05", "p95", "<45", ">250", "edge", "subj%"))
for r in rows:
    print("%-30s %4d %4d %6.1f %6.1f %6.1f %8.4f %8.4f %6.2f %6s" % (
        r["file"], r["w"], r["h"], r["mean"], r["p05"], r["p95"], r["frac_below_45"],
        r["frac_above_250"], r["edge_grad"], "%.0fx%.0f" % (r["subject_w_pct"], r["subject_h_pct"])))
