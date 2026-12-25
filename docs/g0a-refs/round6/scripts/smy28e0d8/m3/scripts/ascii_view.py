import sys
from PIL import Image
import numpy as np
path=sys.argv[1]; W=int(sys.argv[2]) if len(sys.argv)>2 else 110
im=Image.open(path).convert('RGB')
w,h=im.size
H=max(1,int(W*h/w*0.48))
im2=im.resize((W,H), Image.LANCZOS)
a=np.asarray(im2).astype(np.float32)/255.0
lum=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
# background is near (0.10,0.085,0.075)*0.55 => dark ~0.05
bg=a[2,2]
mask=(np.abs(a-bg).sum(axis=2)>0.10)
chars=" .:-=+*#%@"
lo,hi=np.percentile(lum[mask],2) if mask.any() else 0, np.percentile(lum[mask],98) if mask.any() else 1
lo=0.06; hi=max(hi,0.5)
print("#", path, im.size, "fg%%=%.1f"%(100*mask.mean()))
for y in range(H):
    row=""
    for x in range(W):
        if not mask[y,x]: row+=" "
        else:
            v=(lum[y,x]-lo)/(hi-lo); v=max(0,min(1,v))
            row+=chars[int(v*(len(chars)-1)+0.5)]
    print(row.rstrip())
