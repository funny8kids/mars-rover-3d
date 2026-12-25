#!/usr/bin/env python3
# m12 (R10) -- luminance stats for previews/*.png -> audits/preview_stats.json
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "previews")
DST = os.path.join(HERE, "..", "audits", "preview_stats.json")
files = sorted(glob.glob(os.path.join(OUT, "*.png")))
rep = {}
for f in files:
    im = Image.open(f).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    rep[os.path.basename(f)] = {
        "w": im.width, "h": im.height,
        "mean": round(float(lum.mean()), 1),
        "median": round(float(np.median(lum)), 1),
        "p99": round(float(np.percentile(lum, 99)), 1),
        "max": round(float(lum.max()), 1),
        "bright220": round(float((lum > 220).mean()), 4),
    }
os.makedirs(os.path.dirname(DST), exist_ok=True)
open(DST, "w").write(json.dumps(rep, indent=1))
print(json.dumps({k: (v["w"], v["h"], v["mean"], v["median"], v["bright220"]) for k, v in rep.items()}, indent=1))
