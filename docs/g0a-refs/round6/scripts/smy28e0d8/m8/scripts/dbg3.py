import bpy, bmesh, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
o = bpy.data.objects[0]
bm = bmesh.new(); bm.from_mesh(o.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
print('DBG3 nv', len(bm.verts), 'ne', len(bm.edges), 'nf', len(bm.faces))
idxs = [e.verts[0].index for e in bm.edges]
print('DBG3 idx range', min(idxs), max(idxs), 'sample', idxs[:10])
print('DBG3 e verts types', type(bm.edges[0].verts[0]), bm.edges[0].verts[0].index)
mw = o.matrix_world
wv = [mw @ v.co for v in bm.verts]
key = {}; rep = list(range(len(bm.verts)))
for i, p in enumerate(wv):
    k = (round(p.x * 1e5), round(p.y * 1e5), round(p.z * 1e5))
    if k in key: rep[i] = key[k]
    else: key[k] = i
print('DBG3 after key: distinct roots', len({rep[i] for i in range(len(rep))}))
def find(a):
    while rep[a] != a:
        rep[a] = rep[rep[a]]; a = rep[a]
    return a
print('DBG3 find(0..5)', [find(i) for i in range(6)])
for e in bm.edges:
    a, b = find(e.verts[0].index), find(e.verts[1].index)
    if a != b: rep[a] = b
roots = [find(i) for i in range(len(rep))]
print('DBG3 after unions distinct roots', len(set(roots)))
print('DBG3 face0 verts', [v.index for v in bm.faces[0].verts], [find(v.index) for v in bm.faces[0].verts])
