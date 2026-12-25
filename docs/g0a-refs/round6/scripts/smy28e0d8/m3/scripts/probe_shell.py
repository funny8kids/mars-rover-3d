import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
sh=F.get('T8_shell'); isl=F.mesh_islands_welded(sh)
print("islands", len(isl))
for it in isl:
    s=it['bmax']-it['bmin']; c=it['cen']
    if abs(c[0])>1.05 and s[0]<0.06 and s[1]<0.06 and s[2]<0.06:
        print("  nf=%3d nv=%3d cen=%s size=%s"%(len(it['faces']), len(it['vids']), np.round(c,4), np.round(s,4)))
