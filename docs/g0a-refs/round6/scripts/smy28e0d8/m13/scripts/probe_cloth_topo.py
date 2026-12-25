import bpy, sys, os, math
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = o.data
verts = [o.matrix_world @ v.co for v in me.vertices]
tris = [tuple(p.vertices) for p in me.polygons]
import numpy as np
for thr in (1e-9, 1e-6, 2e-5, 1e-4):
    key = {}; rep = {}
    for i, v in enumerate(verts):
        k = (round(v.x/thr), round(v.y/thr), round(v.z/thr))
        rep[i] = key.setdefault(k, i)
    ec = {}
    for t in tris:
        vs = [rep[i] for i in t]
        for a, b in ((vs[0],vs[1]),(vs[1],vs[2]),(vs[2],vs[0])):
            if a == b: continue
            e = (a,b) if a<b else (b,a)
            ec[e] = ec.get(e, 0) + 1
    bnd = sum(1 for c in ec.values() if c == 1)
    nm = sum(1 for c in ec.values() if c > 2)
    print("thr=%.0e boundary=%d nonmanifold=%d edges=%d" % (thr, bnd, nm, len(ec)))
# nearest non-identical vertex pairs within 1e-4
arr = np.array([[v.x,v.y,v.z] for v in verts])
print("bbox", arr.min(0).round(4), arr.max(0).round(4))
