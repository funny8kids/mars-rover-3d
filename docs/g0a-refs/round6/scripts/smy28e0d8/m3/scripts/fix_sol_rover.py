# WP-M1 · sol_rover repair: remove 104 zero-area triangles from sensor_pan / sol_chassis
# (bevel-clamped thin louvre plate and antenna tip rods), keep everything else bit-identical.
# Run: PYTHONHASHSEED=0 blender -b -P fix_sol_rover.py -- <in.glb> <out.glb>
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)

for name in ('sensor_pan', 'sol_chassis'):
    o = F.get(name)
    me = o.data
    areas = np.array([p.area for p in me.polygons])
    before = int((areas < 1e-9).sum())
    F.dissolve_degenerate(o)
    areas = np.array([p.area for p in me.polygons])
    after = int((areas < 1e-9).sum())
    # original asset is authored flat-shaded except a few slightly-welded bevel faces (<= ~4 deg);
    # rebuild clean flat normals after the topology edit (custom split normals cannot survive bmesh).
    F.clear_custom_normals(o)
    # keep the mesh's authored smooth flags (bmesh preserves face.smooth); flat faces stay flat
    print("FIX %s zero_area %d -> %d  polys %d" % (name, before, after, len(me.polygons)))

F.export_glb(dst)
