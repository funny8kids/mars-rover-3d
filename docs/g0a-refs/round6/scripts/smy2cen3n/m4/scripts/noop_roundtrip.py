import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsb_fix_lib as L
import bpy
NAME = 'sol_districts'
INP = Path(os.environ['RSB_IN'])
OUT = Path(os.environ['RSB_OUT'])
L.reset_scene()
L.import_glb(str(INP))
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
ndup = ndead = nsmooth = 0
for o in meshes:
    bm = L.begin(o)
    ndup += L.weld_dedupe(bm)
    ndead += L.drop_degenerate(bm)
    nsmooth += L.smooth_round_components(bm)
    L.finish(o, bm)
size = L.export_glb(str(OUT))
print('NOOP dup=%d dead=%d smooth=%d size=%d' % (ndup, ndead, nsmooth, size))
