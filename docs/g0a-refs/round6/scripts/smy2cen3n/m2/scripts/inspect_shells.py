# Inspect solar_array.glb connected components: signed volume sign, bbox, tris (read-only).
# Usage: blender --background --python inspect_shells.py -- <glb>
import bpy, bmesh, sys, os, math, json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
GLB = os.path.abspath(argv[0])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

# replicate visual_audit world bbox/size/weld_eps
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)
print('SIZE %.5f weld_eps %.6f bbox %s %s' % (size, weld_eps, tuple(round(v,4) for v in mns), tuple(round(v,4) for v in mxs)))

tot_inv = 0
rows = []
for o in meshes:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    visited = set()
    ncomp = 0; ninv = 0; nopen = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]; comp_faces = []
        visited.add(f.index)
        closed = True
        while stack:
            cur = stack.pop(); comp_faces.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2:
                    closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        ncomp += 1
        vol = 0.0; area = 0.0
        mn = [1e9]*3; mx = [-1e9]*3
        for cf in comp_faces:
            vs = [v.co for v in cf.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                area += (vs[i] - vs[0]).cross(vs[i + 1] - vs[0]).length * 0.5
            for v in cf.verts:
                for k in range(3):
                    mn[k] = min(mn[k], v.co[k]); mx[k] = max(mx[k], v.co[k])
        if not closed:
            nopen += 1
            continue
        if len(comp_faces) >= 4 and vol < 0:
            ninv += 1
        rows.append(dict(obj=o.name, faces=len(comp_faces), tris=sum(len(cf.verts) - 2 for cf in comp_faces),
                         vol=round(vol, 6), area=round(area, 5), closed=closed,
                         bmin=[round(v, 4) for v in mn], bmax=[round(v, 4) for v in mx]))
    tot_inv += ninv
    print('OBJ %-16s faces=%4d comps=%3d closed_inv=%3d open=%d' % (o.name, len(bm.faces), ncomp, ninv, nopen))
    bm.free()
print('TOTAL_INVERTED', tot_inv, 'rows', len(rows))

# summarise inverted by object
from collections import Counter, defaultdict
inv_by = defaultdict(lambda: [0, 0, 0.0])
for r in rows:
    if r['closed'] and r['vol'] < 0:
        inv_by[r['obj']][0] += 1
        inv_by[r['obj']][1] += r['tris']
        inv_by[r['obj']][2] += r['area']
for k in sorted(inv_by):
    print('INV %-16s comps=%3d tris=%5d area=%.4f' % (k, inv_by[k][0], inv_by[k][1], inv_by[k][2]))

inv = [r for r in rows if r['closed'] and r['vol'] < 0]
inv.sort(key=lambda r: (r['obj'], r['bmin']))
outp = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audits', 'shells_before.json')
with open(outp, 'w') as fh:
    json.dump(rows, fh, indent=1)
print('WROTE', outp)
