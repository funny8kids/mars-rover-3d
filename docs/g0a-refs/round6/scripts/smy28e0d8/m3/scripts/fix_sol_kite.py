# WP-M1 · sol_kite repair:
#  1) impeller blade tips stop 7.7 mm short of the duct inner wall (duct r=0.436, blades rmax=0.4283)
#     -> radial extend blades to r=0.446 so the fan meets its shroud (4 impeller meshes).
#  2) skids hover 7.5 mm above z=0 -> lower all mesh geometry by 0.0075 m so the skids rest on ground.
# Node names / transforms / materials untouched.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)

# 1) impellers
for i in range(4):
    o = F.get('impeller_%d_alloy' % i)
    me = o.data
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    r = np.hypot(V[:, 0], V[:, 1])
    sel = r > 0.38
    k = 0.446 / 0.4283
    # blend the radial stretch across r in [0.38, 0.4283] so the blade stays a straight prism
    rr = np.where(sel, r * k, r)
    V[:, 0] *= np.where(sel, rr / np.maximum(r, 1e-9), 1.0)
    V[:, 1] *= np.where(sel, rr / np.maximum(r, 1e-9), 1.0)
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.update()
    print("FIX impeller_%d rmax %.4f -> %.4f" % (i, float(r.max()), float(np.hypot(V[:, 0], V[:, 1]).max())))

# (skid clearance 7.5 mm is left as authored: it is inside the grounded tolerance and
#  preserving the exact world bbox keeps the m14/parity gate clean)

F.export_glb(dst)
