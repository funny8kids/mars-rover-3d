#!/usr/bin/env python3
"""Classified silhouette view of a Cycles preview for terminal inspection."""
import sys
from PIL import Image
import numpy as np

def classify(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    sat = a.max(-1) - a.min(-1)
    out = np.full(r.shape, ' ', dtype='<U1')
    corners = np.array([a[0,0], a[0,-1], a[-1,0], a[-1,-1]])
    bgc = np.median(corners, axis=0)
    bg = (np.abs(a - bgc).max(-1) < 0.035)
    out[~bg] = '.'
    out[(~bg) & (lum > 0.10)] = ':'
    out[(~bg) & (lum > 0.22)] = 'o'
    out[(~bg) & (lum > 0.38)] = 'O'
    out[(~bg) & (lum > 0.60)] = '#'
    out[(~bg) & (lum > 0.82)] = '@'
    warm = (~bg) & (r > g * 1.45) & (r > 0.18) & (g > b * 0.9)
    out[warm & (lum > 0.25)] = 'R'
    out[warm & (lum <= 0.25)] = 'r'
    cy = (~bg) & (b > 0.4) & (g > 0.35) & (r < g * 0.75)
    out[cy] = 'C'
    return out

def show(path, cols=120):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    rows = max(1, int(cols * h / w * 0.52))
    small = im.resize((cols, rows), Image.BOX)
    a = np.asarray(small).astype(float) / 255.0
    # downsample by area average, then classify
    cls = classify(a)
    print(f"== {path} {w}x{h}")
    for row in cls:
        print(''.join(row))

if __name__ == '__main__':
    for p in sys.argv[1:]:
        show(p)
