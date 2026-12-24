#!/usr/bin/env python3
"""Text-mode look at a rendered PNG: luminance + colour-class map for terminal inspection."""
import sys
from PIL import Image
import numpy as np

RAMP = " .:-=+*#%@"

def show(path, cols=96, crop=None):
    im = Image.open(path).convert("RGB")
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    w, h = im.size
    rows = max(1, int(cols * h / w * 0.5))
    a = np.asarray(im.resize((cols, rows), Image.BOX)).astype(float) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    # stretch a bit so the dark body reads
    lo, hi = np.percentile(lum, 3), np.percentile(lum, 99.5)
    n = np.clip((lum - lo) / max(hi - lo, 1e-6), 0, 1)
    print(f"== {path}  {w}x{h}  lum p50={np.median(lum):.3f} p95={np.percentile(lum,95):.3f} mean={lum.mean():.3f}")
    for r in range(rows):
        print("".join(RAMP[int(v * (len(RAMP) - 1) + 0.5)] for v in n[r]))
    return a, lum

def colours(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    masks = {
        "warm(orange/rust)": (r > 0.35) & (r > g * 1.5) & (g >= b * 0.8),
        "bright(lamp/white)": (r > 0.75) & (g > 0.75) & (b > 0.7),
        "cyan(link/boost)": (b > 0.45) & (g > 0.45) & (r < g * 0.7),
        "red(brake)": (r > 0.6) & (g < 0.25) & (b < 0.25),
    }
    print("   colour classes:", {k: round(float(m.mean()) * 100, 2) for k, m in masks.items()})

if __name__ == "__main__":
    for p in sys.argv[1:]:
        show(p)
        colours(p)
