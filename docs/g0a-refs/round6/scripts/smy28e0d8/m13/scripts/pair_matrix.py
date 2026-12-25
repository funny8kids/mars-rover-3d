# Report all intersecting pairs between two name-prefix groups.
import bpy, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); A = argv[1].split(','); B = argv[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
G = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if not (any(o.name.startswith(a) for a in A) or any(o.name.startswith(b) for b in B)): continue
    oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    G[o.name] = (vs, BVHTree.FromPolygons(vs, ps))
    oe.to_mesh_clear()
out = []
for na in sorted(G):
    if not any(na.startswith(a) for a in A): continue
    for nb in sorted(G):
        if not any(nb.startswith(b) for b in B): continue
        if na == nb: continue
        if G[na][1].overlap(G[nb][1]):
            out.append((na, nb))
for na, nb in out:
    print("HIT %s <-> %s" % (na, nb))
print("TOTAL_HITS", len(out))
