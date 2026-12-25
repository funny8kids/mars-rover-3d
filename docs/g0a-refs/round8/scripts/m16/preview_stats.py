#!/usr/bin/env python3
"""Summarise the composite preview PNGs (exposure / neon coverage) for REPORT.md.

Usage: python3 scripts/preview_stats.py [previews_dir] [out_json]
Writes audits/preview_image_stats.json next to the manifest and prints a table.
Deterministic: pure Pillow/numpy statistics of the 640x360 PNGs.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve()
OUT_DIR = HERE.parents[1]
PREV = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR / "previews"
OUT_JSON = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT_DIR / "audits" / "preview_image_stats.json"

ORDER = [
    "view_start_r8", "view_site_n_r8", "view_site_e_r8", "view_site_s_r8",
    "view_site_w_r8", "view_hub_r8", "view_start_r7", "view_site_s_r7",
]


def stats(path):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx = a.max(-1)
    mn = a.min(-1)
    sat = (mx - mn) / (mx + 1e-6)
    neon = (mx > 0.55) & (sat > 0.35)
    # horizon row: pitch 6 deg -> horizon at 50% - 6/60 = 40% from bottom
    h, w = lum.shape
    sky_rows = lum[: int(h * 0.30)]
    return {
        "size": [w, h],
        "lum_mean": round(float(lum.mean()), 4),
        "lum_p50": round(float(np.percentile(lum, 50)), 4),
        "lum_p90": round(float(np.percentile(lum, 90)), 4),
        "lum_p99": round(float(np.percentile(lum, 99)), 4),
        "frac_gt_0.85": round(float((lum > 0.85).mean()), 4),
        "frac_lt_0.04": round(float((lum < 0.04).mean()), 4),
        "sat_mean": round(float(sat.mean()), 4),
        "neon_frac": round(float(neon.mean()), 4),
        "sky_upper30_lum_mean": round(float(sky_rows.mean()), 4),
        "rgb_mean": [round(float(v), 4) for v in a.mean((0, 1))],
    }


def main():
    out = {}
    for name in ORDER:
        fp = PREV / (name + ".png")
        if fp.is_file():
            out[name] = stats(fp)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=1))
    print("%-16s %6s %6s %6s %6s %7s %7s %7s" % (
        "image", "mean", "p50", "p90", "p99", "sat", "neon%", ">0.85%"))
    for name, s in out.items():
        print("%-16s %6.3f %6.3f %6.3f %6.3f %7.3f %6.2f%% %6.2f%%" % (
            name, s["lum_mean"], s["lum_p50"], s["lum_p90"], s["lum_p99"],
            s["sat_mean"], 100 * s["neon_frac"], 100 * s["frac_gt_0.85"]))
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
