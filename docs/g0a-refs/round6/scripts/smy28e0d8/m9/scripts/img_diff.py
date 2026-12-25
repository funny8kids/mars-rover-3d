import sys, numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGB'),dtype=np.float32)
b=np.asarray(Image.open(sys.argv[2]).convert('RGB'),dtype=np.float32)
d=np.abs(a-b)
mse=float((d**2).mean()); psnr=10*np.log10(255**2/max(mse,1e-9))
print('%s vs %s: MAD %.3f  PSNR %.2f  frac>8 %.4f  maxdiff %.0f' % (sys.argv[1].split('/')[-1], sys.argv[2].split('/')[-1], d.mean(), psnr, float((d.max(axis=2)>8).mean()), d.max()))
