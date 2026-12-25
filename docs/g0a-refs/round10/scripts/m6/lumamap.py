import sys, numpy as np
from PIL import Image
chars = " .:-=+*#%@"
for f in sys.argv[1:]:
    im = Image.open(f).convert('RGB')
    a = np.asarray(im, dtype=np.float32)
    lum = 0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
    H,W = lum.shape
    gh,gw = 18, 48
    print("==", f.split('/')[-1], "mean", round(float(lum.mean()),1))
    for gy in range(gh):
        row = ""
        for gx in range(gw):
            cell = lum[gy*H//gh:(gy+1)*H//gh, gx*W//gw:(gx+1)*W//gw]
            v = float(cell.mean())
            idx = min(len(chars)-1, int(v/255*len(chars)*2.2))
            row += chars[idx]
        y0,y1 = gy*H//gh,(gy+1)*H//gh
        print(f"{y0:3d} {row} {lum[y0:y1].mean():5.1f}")
    # row thirds & channel means in top/mid/bot
    for name,(y0,y1) in (('top',(0,H//3)),('mid',(H//3,2*H//3)),('bot',(2*H//3,H))):
        c = a[y0:y1].mean(axis=(0,1))
        print(name, "mean", round(float(lum[y0:y1].mean()),1), "rgb", [round(float(x),1) for x in c], "B/R", round(float(c[2]/max(c[0],1e-3)),2))
