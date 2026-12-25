#!/usr/bin/env python3
"""ascii_view.py — text-mode inspection of a preview PNG (no image viewer in the VM)."""
import sys, numpy as np
from PIL import Image

RAMP = " .:-=+*#%@"
def main(path, w=96):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    h = max(1, int(w * H / W * 0.5))
    a = np.asarray(im.resize((w, h), Image.BILINEAR)).astype(np.float32) / 255.0
    lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    p1, p99 = np.percentile(lum, 1), np.percentile(lum, 99)
    norm = np.clip((lum - p1) / max(1e-4, p99 - p1), 0, 1)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    print("== %s  %dx%d  lum p1=%.3f p50=%.3f p99=%.3f  mean=%.3f" % (
        path, W, H, p1, np.median(lum), p99, lum.mean()))
    # hue tags: C cyan/green-blue, M magenta/red, A amber/yellow, W bright neutral
    tag = np.full((h, w), " ", dtype="<U1")
    bright = mx > 0.20
    tag[(sat > 0.38) & bright & (b >= r) & (g >= r * 0.8)] = "C"
    tag[(sat > 0.38) & bright & (r > g * 1.35) & (b > g * 0.9)] = "M"
    tag[(sat > 0.38) & bright & (r > b * 1.3) & (g > b * 1.05)] = "A"
    tag[(sat <= 0.38) & (lum > 0.60)] = "W"
    for y in range(h):
        row = []
        for x in range(w):
            if tag[y, x] != " ":
                row.append(tag[y, x])
            else:
                row.append(RAMP[int(norm[y, x] * (len(RAMP) - 1))])
        print("".join(row))
    # column brightness profile (silhouette width) and dominant tags
    cols = (norm > 0.18).mean(axis=0)
    print("coverage by 8 bands:", " ".join("%.2f" % cols[i * w // 8:(i + 1) * w // 8].mean() for i in range(8)))
    for k, name in (("C", "cyan"), ("M", "magenta"), ("A", "amber"), ("W", "white")):
        print("%s %.3f" % (name, (tag == k).mean()), end="  ")
    print()

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 96)
