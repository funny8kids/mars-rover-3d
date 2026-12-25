# -*- coding: utf-8 -*-
"""Programmatic QC of before/after Cycles previews (no human eyeballing available
in this session): framing, ink coverage, luminance extrema and before/after diff."""
import os, json, glob
from PIL import Image
import numpy as np

M = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PRE = os.path.join(M, "previews")
out = {}
for bpath in sorted(glob.glob(os.path.join(PRE, "before", "*.png"))):
    name = os.path.basename(bpath)
    aname = name.replace("before_interior_", "after_interior_")
    apath = os.path.join(PRE, "after", aname)
    def stats(p):
        a = np.asarray(Image.open(p).convert("RGB")).astype(float)
        bg = a[2, 2]
        diff = np.abs(a - bg).sum(axis=2)
        mask = diff > 25
        ys, xs = np.where(mask)
        lum = a.mean(axis=2)
        d = dict(w=a.shape[1], h=a.shape[0], ink=round(float(mask.mean()), 4),
                 bg=[int(x) for x in bg],
                 lum_mean=round(float(lum.mean()), 1), lum_p5=round(float(np.percentile(lum, 5)), 1),
                 lum_p95=round(float(np.percentile(lum, 95)), 1),
                 bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                 mask=mask, arr=a)
        return d
    b = stats(bpath)
    if not os.path.exists(apath):
        out[name] = dict(error="missing after")
        continue
    a = stats(apath)
    inter = float((b["mask"] & a["mask"]).sum())
    union = float((b["mask"] | a["mask"]).sum())
    both = b["mask"] | a["mask"]
    mad = float(np.abs(a["arr"] - b["arr"]).mean(axis=2)[both].mean()) if both.any() else 0.0
    out[name] = dict(
        asset=name[:-4].rsplit("_", 1)[0], view=name[:-4].rsplit("_", 1)[1],
        before=dict(ink=b["ink"], lum=b["lum_mean"], p5=b["lum_p5"], p95=b["lum_p95"], bbox=b["bbox"]),
        after=dict(ink=a["ink"], lum=a["lum_mean"], p5=a["lum_p5"], p95=a["lum_p95"], bbox=a["bbox"]),
        silhouette_iou=round(inter / union, 3) if union else 0,
        changed_mean_abs=round(mad, 2),
        ok=bool(b["ink"] > 0.03 and a["ink"] > 0.03 and a["lum_mean"] > 15 and a["lum_p95"] > 60),
    )
    print(f"{name:34s} ink {b['ink']:.3f}->{a['ink']:.3f} iou {out[name]['silhouette_iou']:.3f} mad {mad:5.1f} lum {b['lum_mean']:.0f}->{a['lum_mean']:.0f} ok={out[name]['ok']}")
json.dump(out, open(os.path.join(PRE, "qc.json"), "w"), indent=1)
print("QC_TOTAL", len(out), "ok", sum(1 for v in out.values() if v.get("ok")))
