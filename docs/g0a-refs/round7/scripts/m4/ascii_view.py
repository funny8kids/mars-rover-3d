#!/usr/bin/env python3
"""ascii_view.py <png> [cols] [rows] — print a gamma-mapped ASCII preview + stats (no image viewer here)."""
import sys
import numpy as np
from PIL import Image
p = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 110; rows = int(sys.argv[3]) if len(sys.argv) > 3 else 46
im = Image.open(p).convert("RGB")
w, h = im.size
# crop to content aspect: image is 900x1100 -> keep as is
im2 = im.resize((cols, rows), Image.BOX)
a = np.asarray(im2).astype(np.float32) / 255.0
lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
chars = " .:-=+*#%@"
g = np.clip(lum, 0, 1) ** 0.55
print("FILE", p, "size", (w, h), "mean_lum=%.3f" % float(lum.mean()), "p99=%.3f" % float(np.percentile(lum, 99)), "max=%.3f" % float(lum.max()))
for j in range(rows):
    line = ""
    for i in range(cols):
        v = g[j, i]
        ch = chars[min(9, int(v * 9.999))]
        r, gg, b = a[j, i]
        # colour tag for saturated bright pixels
        if lum[j, i] > 0.18 and (max(r, gg, b) - min(r, gg, b)) > 0.18:
            if r > b and gg > b * 0.6:
                ch = ch if ch in "*#%@" else "*"
            elif r > gg and b > gg:
                ch = ch if ch in "%#@" else "%"
            elif b >= r and gg > r:
                ch = ch if ch in "#@" else "#"
        line += ch
    print(line)
