# Detailed per-component geometry dump for selected objects.
# usage: blender --background --python inspect_components.py -- <glb> obj1,obj2,...
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
glb = argv[0]; want = argv[1].split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in meshes.values():
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
size = max((mx-mn)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)

for name in want:
    o = meshes.get(name)
    if not o: print('MISSING', name); continue
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    visited = set(); comps = []
    for f in bm.faces:
        if f.index in visited: continue
        stack = [f]; visited.add(f.index); cf = []
        while stack:
            cur = stack.pop(); cf.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        closed = all(len(e.link_faces) == 2 for fc in cf for e in fc.edges)
        vol = 0.0
        for fc in cf:
            vs = [v.co for v in fc.verts]
            for i in range(1, len(vs)-1):
                vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
        amn = [min(v.co[k] for fc in cf for v in fc.verts) for k in range(3)]
        amx = [max(v.co[k] for fc in cf for v in fc.verts) for k in range(3)]
        area = sum(fc.calc_area() for fc in cf)
        comps.append(dict(tris=sum(len(fc.verts)-2 for fc in cf), faces=len(cf), closed=closed, vol=vol,
                          area=area, mn=amn, mx=amx, faces_list=cf))
    comps.sort(key=lambda c: -c['tris'])
    print('==== OBJ %s verts=%d faces=%d tris=%d comps=%d' % (name, len(bm.verts), len(bm.faces), sum(len(f.verts)-2 for f in bm.faces), len(comps)))
    for ci, c in enumerate(comps):
        print('  comp%d tris=%d faces=%d closed=%s vol=%.5f area=%.4f bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f]' % (
            ci, c['tris'], c['faces'], c['closed'], c['vol'], c['area'], *c['mn'], *c['mx']))
        # group faces by normal & plane (rounded)
        pl = {}
        for fc in c['faces_list']:
            n = fc.normal
            d = n.dot(fc.verts[0].co)
            key = (round(n.x,2), round(n.y,2), round(n.z,2), round(d,3))
            r = pl.setdefault(key, [0, 0.0, [1e9]*3, [-1e9]*3])
            r[0] += 1; r[1] += fc.calc_area()
            for v in fc.verts:
                for k in range(3):
                    r[2][k] = min(r[2][k], v.co[k]); r[3][k] = max(r[3][k], v.co[k])
        for key, r in sorted(pl.items(), key=lambda kv: -kv[1][1])[:14]:
            print('     plane n=(%.2f,%.2f,%.2f) d=%.3f faces=%3d area=%7.3f bbox=[%.2f,%.2f,%.2f]..[%.2f,%.2f,%.2f]' % (
                key[0], key[1], key[2], key[3], r[0], r[1], *r[2], *r[3]))
    bm.free()
