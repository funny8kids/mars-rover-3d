#!/usr/bin/env python3
"""ASCII preview of a PNG so it can be inspected in a text-only channel.
usage: ascii_view.py <png> [cols] [crop x0 y0 x1 y1 (fractions)] [mode: lum|edge|both]
"""
import sys
from PIL import Image, ImageFilter, ImageOps
import numpy as np

path = sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 110
crop = None
mode = 'lum'
if len(sys.argv) > 3 and sys.argv[3] != '-':
    x0, y0, x1, y1 = [float(v) for v in sys.argv[3].split(',')]
    crop = (x0, y0, x1, y1)
if len(sys.argv) > 4:
    mode = sys.argv[4]

im = Image.open(path).convert('L')
W, H = im.size
if crop:
    im = im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
W, H = im.size
# character cell ~2:1
rows = max(1, int(cols * H / W / 2.05))
g = np.asarray(im.resize((cols, rows), Image.LANCZOS), dtype=np.float32) / 255.0
ramp = ' .:-=+*#%@'
if mode == 'edge':
    e = np.asarray(im.filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0
    e = np.asarray(Image.fromarray((e * 255).astype(np.uint8)).resize((cols, rows), Image.LANCZOS), dtype=np.float32) / 255.0
    e = np.clip(e * 3.0, 0, 1)
    chars = np.array(list(ramp))[np.clip((e * (len(ramp) - 1)).round().astype(int), 0, len(ramp) - 1)]
elif mode == 'both':
    e = np.asarray(im.filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0
    e = np.asarray(Image.fromarray((e * 255).astype(np.uint8)).resize((cols, rows), Image.LANCZOS), dtype=np.float32) / 255.0
    chars = np.array(list(' .:*#'))[np.clip((np.clip(e * 2.5, 0, 1) * 4).round().astype(int), 0, 4)]
else:
    # contrast stretch
    lo, hi = np.percentile(g, 2), np.percentile(g, 98)
    g = np.clip((g - lo) / max(1e-5, hi - lo), 0, 1)
    chars = np.array(list(ramp))[np.clip((g * (len(ramp) - 1)).round().astype(int), 0, len(ramp) - 1)]
print('\n'.join(''.join(r) for r in chars))
