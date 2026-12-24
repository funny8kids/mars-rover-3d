#!/usr/bin/env python3
import sys
from PIL import Image, ImageOps
p=sys.argv[1]; W=int(sys.argv[2]) if len(sys.argv)>2 else 110
im=Image.open(p).convert('L')
bounds=ImageOps.autocontrast(im, cutoff=1).getbbox()
print('size',im.size,'bbox',bounds)
if bounds:
    im=im.crop(bounds)
sw,sh=im.size
H=max(8,int(W*sh/sw/2.1))
im=ImageOps.autocontrast(im, cutoff=1).resize((W,H))
chars=' .:-=+*#%@'
px=list(im.getdata())
for y in range(H):
    print(''.join(chars[min(9,px[y*W+x]*10//256)] for x in range(W)))
