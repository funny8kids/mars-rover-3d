import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
o=F.get('ladder_rail_y0.17')
L=np.array([v.co[:] for v in o.data.vertices]); W=F.world_verts(o)
print("local min/max", np.round(L.min(0),4), np.round(L.max(0),4))
print("world min/max", np.round(W.min(0),4), np.round(W.max(0),4))
print("matrix_world\n", np.round(np.array(o.matrix_world),4))
