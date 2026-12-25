# Exact contact graph: for every object pair, triangle overlap (BVH) or min vertex-to-surface distance
# (all vertices, both directions). Connected components at a weld threshold reveal floating sub-assemblies.
# Run: blender --background --python scripts/contact_graph.py -- <in.glb> <out.json> [thresh_mm]
import bpy, bmesh, sys, json, os
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, OUTJ = argv[0], argv[1]; TH = float(argv[2])/1000.0 if len(argv) > 2 else 0.0005
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
objs = [o for o in bpy.data.objects if o.type == 'MESH']
items = []
for o in objs:
    mw = o.matrix_world; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    verts = [tuple(v.co) for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    tree = BVHTree.FromPolygons(verts, faces, all_triangles=False, epsilon=0.0)
    xs=[v[0] for v in verts]; ys=[v[1] for v in verts]; zs=[v[2] for v in verts]
    items.append(dict(name=o.name, verts=verts, tree=tree, bbox=([min(xs),min(ys),min(zs)],[max(xs),max(ys),max(zs)])))
    bm.free()
def bbox_gap(A, B):
    g = 0.0
    for i in range(3):
        g = max(g, A['bbox'][0][i]-B['bbox'][1][i], B['bbox'][0][i]-A['bbox'][1][i], 0.0)
    return g
pairs = []
N = len(items)
for i in range(N):
    for j in range(i+1, N):
        A, B = items[i], items[j]
        if bbox_gap(A, B) > 0.15: continue
        ov = len(A['tree'].overlap(B['tree']))
        d = 0.0
        if not ov:
            best = 0.15
            for S, T in ((A, B), (B, A)):
                if bbox_gap(S, T) > best: continue
                # only verts near other bbox matter, but full loop is cheap here
                for co in S['verts']:
                    loc, nor, idx, dist = T['tree'].find_nearest(co, best)
                    if loc is not None and dist < best: best = dist
            d = best
        pairs.append(dict(a=A['name'], b=B['name'], overlap=ov, dist=round(d, 6)))
# union find at threshold
par = {it['name']: it['name'] for it in items}
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: par[rb] = ra
for p in pairs:
    if p['overlap'] > 0 or p['dist'] <= TH: union(p['a'], p['b'])
clusters = {}
for it in items:
    clusters.setdefault(find(it['name']), []).append(it['name'])
# min gap between clusters
cl = list(clusters.values())
cgaps = []
for i in range(len(cl)):
    for j in range(i+1, len(cl)):
        best = 1e9; pair = None
        for p in pairs:
            if (p['a'] in cl[i] and p['b'] in cl[j]) or (p['a'] in cl[j] and p['b'] in cl[i]):
                if p['overlap'] > 0: g = 0.0
                else: g = p['dist']
                if g < best: best = g; pair = (p['a'], p['b'])
        cgaps.append(dict(a=cl[i], b=cl[j], gap=best, pair=pair))
out = dict(src=SRC, thresh_mm=TH*1000, clusters=sorted(cl, key=len, reverse=True),
           cluster_gaps=sorted(cgaps, key=lambda x: x['gap']),
           pairs=[p for p in pairs if p['overlap'] > 0 or p['dist'] < 0.05])
json.dump(out, open(OUTJ, 'w'), indent=1)
print("CONTACT_DONE", SRC, "clusters", len(cl), "main", len(cl[0]) if cl else 0,
      "sizes", [len(c) for c in sorted(cl, key=len, reverse=True)])
if len(cl) > 1:
    for c in sorted(cl, key=len, reverse=True)[1:]:
        print("  CLUSTER", len(c), c[:12])
