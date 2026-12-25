import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
for nm in ('T8_shell','field_case'):
    o=F.get(nm); isl=F.mesh_islands_welded(o)
    print("==",nm, len(isl))
    for it in isl:
        s=it['bmax']-it['bmin']; c=it['cen']
        if s.max()<0.14 and (abs(it['bmin'][2]-0.6735)<0.01 or abs(it['bmin'][2]-1.7395)<0.01 or abs(it['bmin'][2]-0.745)<0.01):
            print("   nf=%3d nv=%3d cen=%s size=%s"%(len(it['faces']), len(it['vids']), np.round(c,3), np.round(s,3)))
