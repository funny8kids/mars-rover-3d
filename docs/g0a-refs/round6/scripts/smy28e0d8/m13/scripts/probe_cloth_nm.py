import bpy, bmesh, sys, os, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = o.data
verts = [o.matrix_world @ v.co for v in me.vertices]
tris = [tuple(p.vertices) for p in me.polygons]
# exact-coincident weld (1e-7)
key = {}
rep = {}
for i, v in enumerate(verts):
    k = (round(v.x*1e7), round(v.y*1e7), round(v.z*1e7))
    rep[i] = key.setdefault(k, i)   # map to first vertex index
ec = {}
for fi, t in enumerate(tris):
    vs = [rep[i] for i in t]
    for a, b in ((vs[0],vs[1]),(vs[1],vs[2]),(vs[2],vs[0])):
        if a == b: continue
        e = (a,b) if a<b else (b,a)
        ec.setdefault(e, []).append(fi)
nm = [(k, v) for k, v in ec.items() if len(v) > 2]
print("exact-weld nonmanifold edges:", len(nm))
for (a, b), fs in nm:
    pa = verts[a]; pb = verts[b]
    print("  edge %.3f,%.3f,%.3f - %.3f,%.3f,%.3f  faces=%d" % (pa.x,pa.y,pa.z,pb.x,pb.y,pb.z,len(fs)))
    for fi in fs:
        t = tris[fi]
        c = sum((verts[i] for i in t), verts[0]*0) / 3
        n = (verts[t[1]]-verts[t[0]]).cross(verts[t[2]]-verts[t[0]])
        if n.length > 0: n.normalize()
        print("     tri %d c=(%.4f,%.4f,%.4f) n=(%.2f,%.2f,%.2f) area=%.2e" % (fi, c.x,c.y,c.z, n.x,n.y,n.z, n.length/2))
