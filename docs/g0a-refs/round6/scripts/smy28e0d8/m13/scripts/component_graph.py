# Object contact graph: union objects whose surfaces intersect or lie within tol.
# Run: blender --background --python component_graph.py -- <glb> [tol=0.001] [gap=0.02]
import bpy, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
TOL = float(argv[1]) if len(argv) > 1 else 0.001
GAP = float(argv[2]) if len(argv) > 2 else 0.02
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
G = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    mn = [min(v[i] for v in vs) for i in range(3)]; mx = [max(v[i] for v in vs) for i in range(3)]
    G[o.name] = dict(vs=vs, bvh=BVHTree.FromPolygons(vs, ps), mn=mn, mx=mx)
    oe.to_mesh_clear()
names = list(G)
parent = {n: n for n in names}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
pairs_checked = 0
for i, na in enumerate(names):
    ga = G[na]
    for j in range(i + 1, len(names)):
        nb = names[j]; gb = G[nb]
        if max(max(ga['mn'][k] - gb['mx'][k], gb['mn'][k] - ga['mx'][k]) for k in range(3)) > GAP:
            continue
        pairs_checked += 1
        if ga['bvh'].overlap(gb['bvh']):
            union(na, nb); continue
        d = 1e9
        for v in ga['vs']:
            r = gb['bvh'].find_nearest(v)
            if r[3] is not None and r[3] < d: d = r[3]
        if d > TOL:
            for v in gb['vs']:
                r = ga['bvh'].find_nearest(v)
                if r[3] is not None and r[3] < d: d = r[3]
        if d <= TOL:
            union(na, nb)
comps = {}
for n in names:
    comps.setdefault(find(n), []).append(n)
comps = sorted(comps.values(), key=lambda c: -len(c))
print("GRAPH", os.path.basename(GLB), "objects", len(names), "pairs_checked", pairs_checked, "components", len(comps), "small_components", sum(1 for c in comps if len(c) <= 3))
for c in comps:
    if len(c) <= 12:
        print("  COMP(%d): %s" % (len(c), c[:14]))
