#!/usr/bin/env python3
import sys
from PIL import Image
import numpy as np
p=sys.argv[1]; W=int(sys.argv[2]) if len(sys.argv)>2 else 150; TH=int(sys.argv[3]) if len(sys.argv)>3 else 22
im=Image.open(p).convert('RGB'); a=np.asarray(im,dtype=float)
# background model: median of the 4 border strips
border=np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)])
bg=np.median(border,axis=0)
diff=np.abs(a-bg).max(2); mask=diff>TH
ys,xs=np.where(mask)
x0,x1=max(0,xs.min()-5),min(a.shape[1],xs.max()+6); y0,y1=max(0,ys.min()-5),min(a.shape[0],ys.max()+6)
lum=a.mean(2); obj=lum[mask]
lo,hi=np.percentile(obj,[3,99.5])
v=np.clip((lum-lo)/(hi-lo+1e-6),0,1); v[~mask]=0
crop=Image.fromarray((v[y0:y1,x0:x1]*255).astype(np.uint8))
sw,sh=crop.size; H=max(8,int(W*sh/sw/2.05))
out=np.asarray(crop.resize((W,H), Image.BILINEAR),dtype=float)/255.0
chars=' .:-=+*#%@'
print('%s crop %dx%d (x %d..%d, y %d..%d) -> %dx%d'%(p.split('/')[-1],sw,sh,x0,x1,y0,y1,W,H))
for y in range(H):
    print(''.join(chars[min(9,int(out[y,x]*9.999))] if out[y,x]>0.04 else ' ' for x in range(W)))
