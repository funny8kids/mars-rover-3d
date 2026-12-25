import bpy, bmesh, sys, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
o = bpy.data.objects[0]
bm = bmesh.new(); bm.from_mesh(o.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
mw = o.matrix_world
wv = [mw @ v.co for v in bm.verts]
key = {}; rep = list(range(len(bm.verts)))
for i, p in enumerate(wv):
    k = (round(p.x * 1e5), round(p.y * 1e5), round(p.z * 1e5))
    if k in key: rep[i] = key[k]
    else: key[k] = i
def find(a):
    while rep[a] != a:
        rep[a] = rep[rep[a]]; a = rep[a]
    return a
print('DBG2 e0 verts idx', bm.edges[0].verts[0].index, bm.edges[0].verts[1].index)
for e in bm.edges:
    a, b = find(e.verts[0].index), find(e.verts[1].index)
    if a != b: rep[a] = b
ecount = {}
for f in bm.faces:
    vs = [find(v.index) for v in f.verts]
    for i in range(len(vs)):
        a, b = vs[i], vs[(i+1) % len(vs)]
        if a == b: continue
        ek = (min(a, b), max(a, b)); ecount[ek] = ecount.get(ek, 0) + 1
print('DBG2 boundary', sum(1 for c in ecount.values() if c == 1), 'edges', len(ecount))
