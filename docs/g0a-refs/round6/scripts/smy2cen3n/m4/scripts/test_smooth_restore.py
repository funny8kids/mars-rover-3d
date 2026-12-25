import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsb_fix_lib as L
import bpy
INP = os.environ['RSB_IN']; OUT = os.environ['RSB_OUT']
# pass 1: default import -> record smooth flags
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INP)
flags = {}
for o in bpy.data.objects:
    if o.type == 'MESH':
        flags[o.name] = [bool(p.use_smooth) for p in o.data.polygons]
print('PASS1 total smooth', sum(sum(v) for v in flags.values()), 'faces', sum(len(v) for v in flags.values()))
# pass 2: fix lib import (FLAT + clear) then restore flags; no moves here (noop) for test
L.reset_scene()
L.import_glb(INP)
mis = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = L.begin(o)
    L.weld_dedupe(bm); L.drop_degenerate(bm)
    fl = flags[o.name]
    if len(bm.faces) != len(fl):
        print('FACE COUNT DIFF', o.name, len(bm.faces), len(fl)); mis += 1
    else:
        for f, s in zip(bm.faces, fl):
            f.smooth = s
    L.finish(o, bm)
print('mismatch objs', mis)
L.export_glb(OUT)
