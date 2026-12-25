#!/usr/bin/env python3
"""Strict neon-vs-surface colour class map: ' 'bg, '.'dark, 'o'lit, 'W'white-hot, 'C'cyan, 'M'magenta, 'R'red, 'A'amber"""
import sys
import numpy as np
from PIL import Image

def classify(path, cols=150, rows=None, thresh=0.12):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if rows is None:
        rows = max(1, int(cols * h / w * 0.5))
    a = np.asarray(im, dtype=np.float32) / 255.0
    bg = np.median(np.stack([a[0,0], a[0,-1], a[-1,0], a[-1,-1]]), axis=0)
    ys = np.linspace(0, h, rows + 1).astype(int); xs = np.linspace(0, w, cols + 1).astype(int)
    out = []
    bgl = float(bg @ np.array([0.3, 0.59, 0.11]))
    for j in range(rows):
        line = []
        for i in range(cols):
            blk = a[ys[j]:ys[j+1], xs[i]:xs[i+1]].reshape(-1, 3)
            # use bright quantile so thin neon lines still register
            lum = blk @ np.array([0.3, 0.59, 0.11])
            idx = np.argsort(lum)[-max(1, len(lum)//4):]
            m = blk[idx].mean(axis=0)
            r, g, b = m; mx = max(r, g, b); mn = min(r, g, b)
            l = float(m @ np.array([0.3, 0.59, 0.11]))
            if l < bgl + 0.02 and mx < 0.28:
                ch = " "
            elif mx > 0.80 and mn > 0.62:
                ch = "W"
            elif g > 1.7 * r and b > 1.7 * r and mx > 0.28:
                ch = "C"
            elif r > 1.45 * g and b > 1.35 * g and mx > 0.28:
                ch = "M"
            elif r > 1.6 * g and r > 1.6 * b and mx > 0.30:
                ch = "R"
            elif r > 1.35 * b and g > 0.55 * r and mx > 0.30:
                ch = "A"
            elif l > bgl + 0.05:
                ch = "o"
            else:
                ch = "."
            line.append(ch)
        out.append("".join(line))
    return "\n".join(out)

if __name__ == "__main__":
    print(classify(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 150))
