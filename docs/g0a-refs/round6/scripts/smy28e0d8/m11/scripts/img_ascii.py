#!/usr/bin/env python3
"""Terminal (ASCII) look at a rendered PNG: luminance ramp, optional crop. No external viewer needed.
usage: img_ascii.py file.png [cols=110] [crop x0,y0,x1,y1 as fractions] [ramp]
"""
import sys
from PIL import Image
import numpy as np
RAMP = " .:-=+*#%@"
def show(path, cols=110, crop=None, gamma=0.75):
    im = Image.open(path).convert("RGB")
    if crop:
        w, h = im.size
        x0, y0, x1, y1 = [float(v) for v in crop.split(",")]
        im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    w, h = im.size
    cols = int(cols)
    rows = max(1, int(cols * (h / w) * 0.48))
    a = np.asarray(im.resize((cols * 2, rows), Image.BOX), dtype=np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    lum = np.clip(lum, 0, 1) ** gamma
    lo, hi = np.percentile(lum, 1), np.percentile(lum, 99.5)
    lum = np.clip((lum - lo) / max(1e-6, hi - lo), 0, 1)
    idx = (lum * (len(RAMP) - 1)).astype(int)
    for r in range(rows):
        row = idx[r]
        # merge pairs into one char to keep aspect closer to square
        line = "".join(RAMP[max(row[2 * c], row[2 * c + 1])] for c in range(cols))
        print(line)
if __name__ == "__main__":
    p = sys.argv[1]
    c = int(sys.argv[2]) if len(sys.argv) > 2 else 110
    crop = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    show(p, c, crop)
