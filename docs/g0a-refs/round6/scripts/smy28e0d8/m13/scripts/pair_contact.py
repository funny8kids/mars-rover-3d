# Pairwise contact: for each pair of objects matching filters, report intersection or gap < 0.06.
# Run: blender --background --python pair_contact.py -- <glb> <substr> [substr2]
import bpy, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); FILT = argv[1].split(','); FILT2 = argv[2].split(',') if len(argv) > 2 else FILT
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
def geo(names):
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if not any(f in o.name for f in names): continue
        oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        out[o.name] = (vs, BVHTree.FromPolygons(vs, ps), mn, mx)
        oe.to_mesh_clear()
    return out
A = geo(FILT); B = geo(FILT2) if FILT2 != FILT else A
for na, (va, ba, mna, mxa) in A.items():
    best = (1e9, None)
    for nb, (vb, bb, mnb, mxb) in B.items():
        if na == nb: continue
        gap = max(max(mna[i]-mxb[i], mnb[i]-mxa[i], 0) for i in range(3))
        if gap > 0.08 or gap > best[0]: continue
        if ba.overlap(bb): d = 0.0
        else:
            d = min((bb.find_nearest(v)[3] or 1e9) for v in va)
        if d < best[0]: best = (d, nb)
    print("PAIR %-24s best=%-24s %.4f" % (na, best[1], best[0]))
