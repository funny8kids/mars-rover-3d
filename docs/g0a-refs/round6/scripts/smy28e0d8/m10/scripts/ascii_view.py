#!/usr/bin/env python3
"""Render a PNG as terminal ASCII art for headless visual inspection.
Usage: ascii_view.py <png> [width=110] [y0=0] [y1=1] [x0=0] [x1=1]
"""
import sys
import numpy as np
from PIL import Image, ImageOps

p = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 110
y0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
y1 = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
x0 = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
x1 = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
im = Image.open(p).convert('RGB')
w, h = im.size
box = (int(x0*w), int(y0*h), int(x1*w), int(y1*h))
im = im.crop(box)
W = min(W, im.size[0])
H = max(1, int(round(W * im.size[1] / im.size[0] * 0.48)))
g = ImageOps.grayscale(im).resize((W, H), Image.LANCZOS)
a = np.asarray(g, dtype=np.float32) / 255.0
lo, hi = np.percentile(a, 2), np.percentile(a, 98)
a = np.clip((a - lo) / max(1e-6, hi - lo), 0, 1)
chars = " .:-=+*#%@"
for row in a:
    print(''.join(chars[min(9, int(v * 9.999))] for v in row))
