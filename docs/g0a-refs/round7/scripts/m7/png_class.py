#!/usr/bin/env python3
"""Coarse colour-class ASCII of a render: shows silhouette + which neon reads where.
Legend: ' '=background, '.'=dark object, 'o'=lit object, 'W'=white-hot, 'C'=cyan, 'M'=magenta, 'R'=red, 'A'=amber"""
import sys
import numpy as np
from PIL import Image

def classify(path, cols=150, rows=None):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if rows is None:
        rows = max(1, int(cols * h / w * 0.5))
    a = np.asarray(im, dtype=np.float32) / 255.0
    # background = median of the 4 corners (world colour)
    bg = np.median(np.stack([a[0,0], a[0,-1], a[-1,0], a[-1,-1]]), axis=0)
    ys = np.linspace(0, h, rows + 1).astype(int)
    xs = np.linspace(0, w, cols + 1).astype(int)
    out = []
    for j in range(rows):
        line = []
        for i in range(cols):
            blk = a[ys[j]:ys[j+1], xs[i]:xs[i+1]].reshape(-1, 3)
            m = blk.mean(axis=0)
            lum = float(m @ np.array([0.30, 0.59, 0.11]))
            bgl = float(bg @ np.array([0.30, 0.59, 0.11]))
            diff = lum - bgl
            r, g, b = m
            mx = max(r, g, b); mn = min(r, g, b)
            sat = (mx - mn) / (mx + 1e-5)
            if diff < 0.015 and mx < 0.25:
                ch = " "
            elif sat > 0.38 and mx > 0.35:
                # coloured: hue
                if r > g and g > b and r > 1.3 * b:
                    ch = "A" if g > 0.45 * r else "R"
                elif r > g and b > g:
                    ch = "M"
                elif b > r and g > 0.75 * b:
                    ch = "C"
                elif r > 0.85 and g > 0.85 and b > 0.85:
                    ch = "W"
                else:
                    ch = "o"
            elif mx > 0.80:
                ch = "W"
            elif diff > 0.035:
                ch = "o"
            else:
                ch = "."
            line.append(ch)
        out.append("".join(line))
    return "\n".join(out)

if __name__ == "__main__":
    p = sys.argv[1]
    cols = int(sys.argv[2]) if len(sys.argv) > 2 else 150
    print(classify(p, cols))
