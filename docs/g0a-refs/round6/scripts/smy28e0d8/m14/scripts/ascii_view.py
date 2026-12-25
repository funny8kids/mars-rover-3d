import sys
from PIL import Image
import numpy as np
def show(path, w=100, h=48):
    im = Image.open(path).convert('RGB')
    W,H = im.size
    # crop to content bbox: pixels differing from corner bg
    a = np.asarray(im).astype(float)
    bg = a[2,2]
    diff = np.abs(a-bg).sum(axis=2)
    mask = diff > 25
    ys, xs = np.where(mask)
    if len(xs)>0:
        x0,x1,y0,y1 = xs.min(), xs.max(), ys.min(), ys.max()
        print(f"# {path} {W}x{H} bbox=({x0},{y0})-({x1},{y1}) ink={mask.mean()*100:.1f}% bg={bg.astype(int)}")
        a = a[y0:y1+1, x0:x1+1]
        mask = mask[y0:y1+1, x0:x1+1]
    else:
        print(f"# {path} EMPTY")
        return
    im2 = Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.BILINEAR)
    g = np.asarray(im2.convert('L')).astype(float)
    chars = " .:-=+*#%@"
    # normalize on content
    lo, hi = g.min(), g.max()
    lo = min(lo, 30); 
    print("   " + "".join(f"{(int(x*W/w)//100)%10}" for x in range(w)))
    for r in range(h):
        line = "".join(chars[min(9, int((g[r,c]-lo)/(max(hi-lo,1))*9.99))] for c in range(w))
        print(f"{int(r*h*H/h/H*h/ h) if False else r:2d} {line}")
if __name__ == '__main__':
    for p in sys.argv[1:]:
        show(p)
