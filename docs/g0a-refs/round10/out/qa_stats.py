#!/usr/bin/env python3
"""qa_stats.py — deterministic PIL/numpy statistics for m16 QA screenshots.

Usage:
  python3 qa_stats.py <img.png> [<img.png> ...] [--out result.json] [--compact]

Prints a JSON list (one record per image) to stdout, or writes it to --out.
All thresholds are defined here and repeated in QA-REPORT.md so a reader can
recompute any number in the table from the PNG alone:

  luma         0.2126 R + 0.7152 G + 0.0722 B on 8-bit sRGB (0..255)
  mean/median/p5/p95/p99   linear percentiles of luma over every pixel
  clip_pct     % of pixels with any channel >= 250
  clip255_pct  % of pixels with any channel == 255 (hard clip)
  dark_pct     % of pixels with luma < 16
  band_top/mid/bottom   mean luma of rows [0,H/3) / [H/3,2H/3) / [2H/3,H)
  sat_mean     mean HSV saturation (max-min)/max over pixels with max > 0
  cyan_pct     % of pixels with hue 150..200 deg, sat >= 0.25, val >= 0.25
  magenta_pct  % of pixels with hue 270..335 deg, sat >= 0.25, val >= 0.25
  amber_pct    % of pixels with hue 15..55 deg,  sat >= 0.35, val >= 0.35
  bright_pct   % of pixels with luma >= 180
  bar_pct      % of pixels that are bright (luma >= 180) AND sit in a row whose
               bright-pixel count >= 20 % of the width (horizontal bright bar)
  bar_rows     number of such rows
  bar_thick_px longest run of consecutive bar rows (horizontal bar thickness, px)
  bar_runs     number of separate runs of bar rows
  mean_r/g/b   mean channel values (0..255 sRGB)
  br_ratio     mean_b / mean_r  (R10 acceptance: <= 2.1)
  tb_ratio     band_top / band_bottom (R10 acceptance: <= 1.15 on start/hub/site_e)
  sha256_16    first 16 hex chars of the file sha256, bytes = file size

PYTHONHASHSEED is irrelevant to the result (pure numpy in fixed order).
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def _r(x, nd=2):
    return round(float(x), nd)


def stats(path):
    p = Path(path)
    raw = p.read_bytes()
    im = Image.open(p).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    h, w, _ = a.shape
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) * 255.0

    mx = a.max(-1)
    mn = a.min(-1)
    d = mx - mn
    sat = d / (mx + 1e-6)
    val = mx

    # vectorised HSV hue in degrees (0 where achromatic)
    hue = np.zeros_like(mx)
    nz = d > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    hue[rm] = (((g[rm] - b[rm]) / d[rm]) % 6.0)
    hue[gm] = ((b[gm] - r[gm]) / d[gm]) + 2.0
    hue[bm] = ((r[bm] - g[bm]) / d[bm]) + 4.0
    hue *= 60.0

    cyan = (hue >= 150) & (hue <= 200) & (sat >= 0.25) & (val >= 0.25)
    magenta = (hue >= 270) & (hue <= 335) & (sat >= 0.25) & (val >= 0.25)
    amber = (hue >= 15) & (hue <= 55) & (sat >= 0.35) & (val >= 0.35)

    bright = lum >= 180.0
    row_bright = bright.sum(axis=1)
    bar_row = row_bright >= (0.20 * w)
    bar = bright & bar_row[:, None]

    # longest run of consecutive bright-bar rows = horizontal bar thickness in px
    # (R10 acceptance: hbar 占比 <= 3.5 %, 条厚 <= 10 px), plus the number of runs.
    thick = 0
    run = 0
    runs = 0
    for v in bar_row.tolist():
        if v:
            run += 1
            if run == 1:
                runs += 1
            if run > thick:
                thick = run
        else:
            run = 0

    t = h // 3
    bands = (lum[:t].mean(), lum[t:2 * t].mean(), lum[2 * t:].mean())
    mean_r = r.mean() * 255.0
    mean_g = g.mean() * 255.0
    mean_b = b.mean() * 255.0

    return {
        "file": p.name,
        "size": [int(w), int(h)],
        "bytes": len(raw),
        "sha256_16": hashlib.sha256(raw).hexdigest()[:16],
        "lum_mean": _r(lum.mean()),
        "lum_median": _r(np.percentile(lum, 50)),
        "lum_p5": _r(np.percentile(lum, 5)),
        "lum_p95": _r(np.percentile(lum, 95)),
        "lum_p99": _r(np.percentile(lum, 99)),
        "clip_pct": _r((mx >= 250 / 255.0).mean() * 100.0, 3),
        "clip255_pct": _r((mx >= 255 / 255.0).mean() * 100.0, 3),
        "dark_pct": _r((lum < 16.0).mean() * 100.0, 3),
        "band_top": _r(bands[0]),
        "band_mid": _r(bands[1]),
        "band_bottom": _r(bands[2]),
        "sat_mean": _r(sat.mean(), 3),
        "cyan_pct": _r(cyan.mean() * 100.0, 3),
        "magenta_pct": _r(magenta.mean() * 100.0, 3),
        "amber_pct": _r(amber.mean() * 100.0, 3),
        "bright_pct": _r(bright.mean() * 100.0, 3),
        "bar_pct": _r(bar.mean() * 100.0, 3),
        "bar_rows": int(bar_row.sum()),
        # ── R10 additive metrics (same definitions as the R10 acceptance table) ──
        "bar_thick_px": int(thick),
        "bar_runs": int(runs),
        "mean_r": _r(mean_r, 2),
        "mean_g": _r(mean_g, 2),
        "mean_b": _r(mean_b, 2),
        "br_ratio": _r(mean_b / mean_r, 3) if mean_r > 1e-6 else None,
        "tb_ratio": _r(bands[0] / bands[2], 3) if bands[2] > 1e-6 else None,
    }


def main(argv):
    out = None
    compact = False
    files = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--out":
            i += 1
            out = argv[i]
        elif a.startswith("--out="):
            out = a.split("=", 1)[1]
        elif a == "--compact":
            compact = True
        else:
            files.append(a)
        i += 1
    if not files:
        print("usage: qa_stats.py <img.png> [...] [--out result.json] [--compact]", file=sys.stderr)
        return 2
    res = [stats(f) for f in files]
    text = json.dumps(res, ensure_ascii=False, separators=(",", ":") if compact else None,
                      indent=None if compact else 2)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text + "\n", encoding="utf-8")
    if not compact or not out:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
