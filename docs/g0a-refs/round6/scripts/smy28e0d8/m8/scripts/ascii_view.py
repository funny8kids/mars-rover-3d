#!/usr/bin/env python3
"""Render a PNG as a compact ASCII luminance map so the agent can inspect composition without a GUI."""
import sys
from PIL import Image
import numpy as np
path, W = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 110
im = Image.open(path).convert('RGB')
w, h = im.size
H = max(8, int(W * h / w * 0.48))
a = np.asarray(im.resize((W, H), Image.BILINEAR), dtype=float)
lum = 0.2126*a[:,:,0] + 0.7152*a[:,:,1] + 0.0722*a[:,:,2]
sat = a.max(2) - a.min(2)
# backdrop is dark brown ~ (40,36,32); mark background with space
bg = (lum < 46) & (sat < 18)
chars = ' .:-=+*#%@'
lo, hi = 20, 235
out = []
for y in range(H):
    row = []
    for x in range(W):
        if bg[y, x]:
            row.append(' ')
        else:
            v = int(np.clip((lum[y, x]-lo)/(hi-lo)*(len(chars)-1), 0, len(chars)-1))
            c = chars[v]
            if sat[y, x] > 70 and lum[y, x] > 60:
                c = {' ': ' ', '.': 'r', ':': 'r', '-': 'o', '=': 'y', '+': 'y', '*': 'g', '#': 'c', '%': 'b', '@': 'w'}[c]
            row.append(c)
    out.append(''.join(row))
print('\n'.join(out))
