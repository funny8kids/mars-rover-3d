#!/usr/bin/env python3
"""Render a PNG as compact ASCII luminance art for headless inspection."""
import sys
from PIL import Image, ImageOps
import numpy as np
path = sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 104
rows = int(sys.argv[3]) if len(sys.argv) > 3 else 56
im = Image.open(path).convert('RGB')
W, H = im.size
# crop to content bbox (non-background)
a = np.asarray(im).astype(np.float32) / 255.0
lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
bg = float(np.median(lum[:20, :20]))
mask = lum > bg + 0.025
ys, xs = np.where(mask)
if len(xs) > 0:
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
else:
    x0, x1, y0, y1 = 0, W - 1, 0, H - 1
# pad crop a bit
pad = 4
x0 = max(0, x0 - pad); x1 = min(W - 1, x1 + pad); y0 = max(0, y0 - pad); y1 = min(H - 1, y1 + pad)
# fit aspect (chars are ~2x tall)
cw = x1 - x0 + 1; ch = y1 - y0 + 1
target_h = int(round(cols * (ch / cw) * 0.5))
if target_h > rows:
    target_h = rows
    cols = int(round(rows * (cw / ch) * 2))
im2 = im.crop((x0, y0, x1 + 1, y1 + 1)).resize((cols, target_h), Image.LANCZOS)
l = np.asarray(im2.convert('L')).astype(np.float32) / 255.0
# normalize using percentiles
lo, hi = np.percentile(l, 3), np.percentile(l, 99.5)
n = np.clip((l - lo) / max(1e-5, hi - lo), 0, 1)
ramp = " .:-=+*#%@"
idx = (n * (len(ramp) - 1)).round().astype(int)
print(f"# {path} crop=({x0},{y0})-({x1},{y1}) {cw}x{ch} -> {cols}x{target_h}")
for r in idx:
    print(''.join(ramp[i] for i in r))
