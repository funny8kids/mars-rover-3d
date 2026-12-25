import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
for o in bpy.data.objects if False else F.mesh_objs():
    if 'armbolt' in o.name or 'finger' in o.name or 'cratestrap' in o.name or 'buckle' in o.name:
        W=F.world_verts(o); print(o.name, len(o.data.polygons), np.round(W.min(0),3), np.round(W.max(0),3))
import bpy
print("ALL arm**:", [o.name for o in bpy.data.objects if 'arm' in o.name])
print("ALL buckle/crate/strap:", [o.name for o in bpy.data.objects if any(k in o.name for k in ('buckle','crate','strap'))])
print("taillight/thring:", [o.name for o in bpy.data.objects if 'tail' in o.name or 'thring' in o.name])
