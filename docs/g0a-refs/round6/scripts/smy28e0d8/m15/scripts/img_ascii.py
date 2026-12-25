import sys
from PIL import Image
import numpy as np
for p in sys.argv[1:]:
    im = Image.open(p).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    bg = a[2,2]
    lum = a.mean(axis=2)
    mask = np.abs(a - bg).sum(axis=2) > 18
    ys, xs = np.where(mask)
    if len(xs)==0:
        print(p, "EMPTY"); continue
    y0,y1,x0,x1 = ys.min(), ys.max(), xs.min(), xs.max()
    crop = im.crop((x0,y0,x1+1,y1+1))
    # fit to width 110, keep aspect ~0.5 char ratio
    W = 110
    H = max(8, int((y1-y0+1)/(x1-x0+1)*W*0.5))
    H = min(H, 70)
    sm = crop.resize((W,H), Image.BILINEAR)
    g = np.asarray(sm.convert('L')).astype(np.float32)
    cm = np.asarray(sm).astype(np.float32)
    # mask in small
    m = np.abs(cm - bg).sum(axis=2) > 18
    ramp = " .:-=+*#%@"
    lo, hi = np.percentile(g[m], 2), np.percentile(g[m], 98)
    print("=== %s  fg=%.1f%% crop=(%d,%d)-(%d,%d)" % (p.split('/')[-1], mask.mean()*100, x0,y0,x1,y1))
    for r in range(H):
        line = ""
        for c in range(W):
            if not m[r,c]: line += " "
            else:
                v = (g[r,c]-lo)/max(1e-6, hi-lo)
                line += ramp[min(9, max(1, int(v*9)))]
        print(line)
