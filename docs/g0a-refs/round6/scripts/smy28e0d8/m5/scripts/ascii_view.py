"""Coarse terminal preview of a rendered PNG: luminance ASCII + hue letters + stats.
Usage: python3 scripts/ascii_view.py <png> [cols] [rows]
"""
import sys
from PIL import Image
import numpy as np

path = sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 72
rows = int(sys.argv[3]) if len(sys.argv) > 3 else 44
im = Image.open(path).convert('RGB')
W, H = im.size
# foreground mask: background is near (0.10,0.085,0.075) linear-ish -> dark brown
a = np.asarray(im).astype(np.float32) / 255.0
lum = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
mx = a.max(axis=2); mn = a.min(axis=2)
sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
# background luminance ~ 0.1ish after filmic; estimate from corners
bg = np.median(np.concatenate([lum[:8, :8].ravel(), lum[:8, -8:].ravel(),
                               lum[-8:, :8].ravel(), lum[-8:, -8:].ravel()]))
fg = lum > bg + 0.06
ys, xs = np.where(fg)
if len(xs) == 0:
    print("EMPTY", path)
    sys.exit(0)
print("IMG", path, W, H, "bg=%.3f" % bg, "fg=%.1f%%" % (100.0 * fg.mean()),
      "fgbox x[%d,%d] y[%d,%d]" % (xs.min(), xs.max(), ys.min(), ys.max()),
      "fgmean=%.3f" % lum[fg].mean(), "fgmax=%.3f" % lum[fg].max())
chars = " .:-=+*#%@"
# crop to fg bbox with 4% margin, preserve aspect (chars are ~2:1 tall)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
w = max(1, x1 - x0); h = max(1, y1 - y0)
ar = (h / w) * (cols / rows) * 2.0  # adjust rows to roughly preserve shape
out_rows = max(8, min(rows, int(round(cols * (h / w) / 2.0))))
out_rows = min(out_rows, 70)
grid = np.zeros((out_rows, cols), dtype=np.float32)
fgrid = np.zeros((out_rows, cols), dtype=bool)
hscore = np.zeros((out_rows, cols), dtype=np.float32)
for r in range(out_rows):
    ya = int(y0 + (y1 - y0 + 1) * r / out_rows); yb = int(y0 + (y1 - y0 + 1) * (r + 1) / out_rows)
    for c in range(cols):
        xa = int(x0 + (x1 - x0 + 1) * c / cols); xb = int(x0 + (x1 - x0 + 1) * (c + 1) / cols)
        ya2 = max(ya, yb - 1); xb2 = max(xa, xb - 1)
        block = lum[ya:yb, xa:xb]
        fb = fg[ya:yb, xa:xb]
        if block.size == 0 or not fb.any():
            grid[r, c] = 0; fgrid[r, c] = False; continue
        grid[r, c] = block[fb].mean(); fgrid[r, c] = True
        rgb = a[ya2, xb2]
        hscore[r, c] = rgb[0] - rgb[2]
vmax = grid[fgrid].max() if fgrid.any() else 1
vmin = grid[fgrid].min() if fgrid.any() else 0
print("luminance map (fg only, normalized %.2f..%.2f):" % (vmin, vmax))
for r in range(out_rows):
    line = []
    for c in range(cols):
        if not fgrid[r, c]:
            line.append(' ')
        else:
            t = (grid[r, c] - vmin) / max(1e-5, vmax - vmin)
            line.append(chars[min(len(chars) - 1, int(t * (len(chars) - 1) + 0.5))])
    print('|' + ''.join(line) + '|')
# hue map: R=warm/red/orange, B=blue/cyan, G=green, . = neutral
print("hue map (R warm, B cool, G green, . neutral):")
for r in range(out_rows):
    line = []
    for c in range(cols):
        if not fgrid[r, c]:
            line.append(' ')
        else:
            v = hscore[r, c]
            line.append('R' if v > 0.07 else ('B' if v < -0.07 else '.'))
    print('|' + ''.join(line) + '|')
