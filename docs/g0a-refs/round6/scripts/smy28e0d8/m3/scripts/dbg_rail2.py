import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
d_old = np.array([np.sin(np.radians(9.0)), 0.0, np.cos(np.radians(9.0))])
d_new = np.array([-0.045, 0.0, 0.30]); d_new /= np.linalg.norm(d_new)
c_new = np.array([-1.9375, 0.0, 1.31])
for nm, y in (('ladder_rail_y0.17', 0.17), ('ladder_rail_y-0.17', -0.17)):
    o = F.get(nm); W = F.world_verts(o)
    c_old = np.array([-1.89, y, 1.32])
    rel = W - c_old
    t = rel @ d_old
    radial = rel - np.outer(t, d_old)
    W2 = c_new + np.outer(t, d_new) + radial
    W2[:, 1] = y
    print(nm, "W2 y range", W2[:,1].min(), W2[:,1].max(), "x", W2[:,0].min(), W2[:,0].max())
    F.set_world_verts(o, W2)
    W3=F.world_verts(o); print("   after set: y", W3[:,1].min(), W3[:,1].max(), "local y", np.array([v.co[1] for v in o.data.vertices]).min(), np.array([v.co[1] for v in o.data.vertices]).max())
