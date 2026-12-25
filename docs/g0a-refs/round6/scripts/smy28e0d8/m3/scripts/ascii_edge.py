import sys
from PIL import Image, ImageFilter
import numpy as np
path=sys.argv[1]; W=int(sys.argv[2]) if len(sys.argv)>2 else 110
crop_top=float(sys.argv[3]) if len(sys.argv)>3 else 0.0
crop_bot=float(sys.argv[4]) if len(sys.argv)>4 else 1.0
im=Image.open(path).convert('RGB'); w,h=im.size
im=im.crop((0,int(h*crop_top),w,int(h*crop_bot)))
w,h=im.size
H=max(1,int(W*h/w*0.5))
im2=im.resize((W,H), Image.LANCZOS)
a=np.asarray(im2).astype(np.float32)/255.0
lum=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
blur=np.asarray(im2.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255.0
bl=0.2126*blur[...,0]+0.7152*blur[...,1]+0.0722*blur[...,2]
hp=np.abs(lum-bl)
# also colorfulness saturation
mx=a.max(axis=2); mn=a.min(axis=2); sat=(mx-mn)/(mx+1e-4)
chars=" .:-=+*#%@"
v=np.clip((hp*6.0 + sat*0.35),0,1)
print("#",path,im.size,"hp/sat")
for y in range(H):
    row=""
    for x in range(W):
        row+=chars[int(v[y,x]*(len(chars)-1)+0.5)]
    print(row.rstrip())
