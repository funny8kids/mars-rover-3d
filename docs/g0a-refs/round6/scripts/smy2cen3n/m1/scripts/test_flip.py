# Experiment: flip inverted comps on one object via bmesh; test normal handling & export.
import bpy, bmesh, sys, os, json
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
print('objects', len(bpy.data.objects))
o = bpy.data.objects['lox_0_cap_18']
me = o.data
print('out_tri', len(me.polygons), 'verts', len(me.vertices), 'has_custom_normals', me.has_custom_normals)
print('attributes', [a.name for a in me.attributes])
# check normals domain/layer
print('corner normals sample', [tuple(round(x,3) for x in me.corner_normals[i].vector) for i in range(3)])
print('loop normals sample', [tuple(round(x,3) for x in me.loops[i].normal) for i in range(3)])
# build exact-position components
V = np.array([list(o.matrix_world @ v.co) for v in me.vertices])
key = np.round(V / 1e-6).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
nv = int(inv.max()) + 1
par = list(range(nv))
def find(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
polys = [tuple(p.vertices) for p in me.polygons]
for p in polys:
    r0 = find(int(inv[p[0]]))
    for v in p[1:]:
        r = find(int(inv[v]))
        if r != r0: par[r] = r0
groups = {}
for fi, p in enumerate(polys):
    groups.setdefault(find(int(inv[p[0]])), []).append(fi)
# component with positive volume?
for r, fl in groups.items():
    vol = 0.0
    for fi in fl:
        vs = [V[v] for v in polys[fi]]
        for i in range(1, len(vs)-1):
            vol += np.dot(vs[0], np.cross(vs[i], vs[i+1])) / 6.0
    print('comp faces', len(fl), 'vol', round(vol,4))
# now bmesh reverse faces of that comp
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table()
fl = list(groups.values())[0]
faces = [bm.faces[i] for i in fl]
res = bmesh.ops.reverse_faces(bm, faces=faces, flip_multires=False)
bm.to_mesh(me); bm.free(); me.update()
print('after flip has_custom_normals', me.has_custom_normals)
print('after corner normals', [tuple(round(x,3) for x in me.corner_normals[i].vector) for i in range(3)])
# recompute geometric face normal
print('face0 verts', [tuple(round(x,3) for x in (o.matrix_world @ me.vertices[v].co)) for v in me.polygons[0].vertices])
print('face0 normal', tuple(round(x,3) for x in me.polygons[0].normal))
os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_extras=True)
print('EXPORTED', dst)
