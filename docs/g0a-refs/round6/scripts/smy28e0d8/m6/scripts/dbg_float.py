import bpy, bmesh, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
o = bpy.data.objects[argv[1]]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.verts.ensure_lookup_table()
parent = list(range(len(bm.verts)))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
for e in bm.edges:
    a, b = find(e.verts[0].index), find(e.verts[1].index)
    if a != b: parent[a] = b
groups = {}
for v in bm.verts:
    groups.setdefault(find(v.index), []).append(v)
rows = []
for r, vs in groups.items():
    co = np.array([v.co[:] for v in vs])
    rows.append((co.min(0), co.max(0), len(vs)))
print('ncomp', len(rows))
target = np.array([float(x) for x in argv[2:5]]), np.array([float(x) for x in argv[5:8]])
best = []
for mn, mx, n in rows:
    if mn[0] >= target[0][0]-1e-6 and mx[0] <= target[1][0]+1e-6 and mn[1] >= target[0][1]-1e-6 and mx[1] <= target[1][1]+1e-6 and mn[2] >= target[0][2]-1e-6 and mx[2] <= target[1][2]+1e-6:
        print('FOUND target comp', n, mn.round(3), mx.round(3))
        d = np.maximum(0, np.maximum(mn - mx, np.array([1e9]*3)))
        ds = np.sqrt((d*d).sum())
        best.append((ds, mn.round(3), mx.round(3), n))
for mn, mx, n in rows:
    pass
# distances from target to every comp
tmn, tmx = target
d = np.maximum(0, np.maximum(tmn - np.array([r[1] for r in rows]), np.array([r[0] for r in rows]) - tmx))
dist = np.sqrt((d*d).sum(1))
order = np.argsort(dist)
for k in order[:6]:
    print('  d', round(float(dist[k]),3), rows[k][2], rows[k][0].round(3), rows[k][1].round(3))
