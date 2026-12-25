# Convert a PNG to a compact text luminance/colour grid for inspection without a GUI.
import sys
from PIL import Image
import numpy as np
def view(path, w=72):
    im = Image.open(path).convert('RGB')
    W,H = im.size
    h = max(1, int(w * H / W * 0.5))
    a = np.asarray(im.resize((w,h), Image.BILINEAR)).astype(float)/255.0
    lum = a @ np.array([0.299,0.587,0.114])
    # background is dark brown (0.1,0.085,0.075) -> subtract
    chars = ' .:-=+*#%@'
    print(f"## {path} {W}x{H} lum[{lum.min():.2f},{lum.max():.2f}]")
    for y in range(h):
        row = ''.join(chars[min(9, int(lum[y,x]*10))] for x in range(w))
        print(row)
if __name__ == '__main__':
    w = int(sys.argv[1]) if len(sys.argv)>1 else 72
    for p in sys.argv[2:]:
        view(p, w)
