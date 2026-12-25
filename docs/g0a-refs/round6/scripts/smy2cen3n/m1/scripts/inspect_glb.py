# Inspect a GLB: per-object world bbox, signed volumes of welded closed components, etc.
# usage: blender --background --python inspect_glb.py -- <glb> [--json out.json]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
glb = argv[0]
outjson = None
if '--json' in argv:
    outjson = argv[argv.index('--json') + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

res = {'glb': glb, 'objects': []}
# global bbox
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
size = max((mx-mn)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)
res['size'] = round(size, 4)
res['bbox_min'] = [round(v,4) for v in mn]
res['bbox_max'] = [round(v,4) for v in mx]

inv_shells = []
for o in meshes:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    if weld_eps > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    # bbox from verts
    amn = [1e9]*3; amx = [-1e9]*3
    for v in bm.verts:
        for i in range(3):
            if v.co[i] < amn[i]: amn[i] = v.co[i]
            if v.co[i] > amx[i]: amx[i] = v.co[i]
    # connected components (faces)
    visited = set(); comps = []
    for f in bm.faces:
        if f.index in visited: continue
        stack = [f]; visited.add(f.index); cf = []; closed = True
        while stack:
            cur = stack.pop(); cf.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2: closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        vol = 0.0
        for fc in cf:
            vs = [v.co for v in fc.verts]
            for i in range(1, len(vs)-1):
                vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
        comps.append({'faces': len(cf), 'closed': closed, 'vol': vol})
    n_closed = sum(1 for c in comps if c['closed'] and c['faces'] >= 4)
    n_inv = sum(1 for c in comps if c['closed'] and c['faces'] >= 4 and c['vol'] < 0)
    if n_inv:
        inv_shells.append({'obj': o.name, 'n_inv': n_inv, 'n_closed': n_closed,
                           'vols': [round(c['vol'],5) for c in comps if c['closed'] and c['vol'] < 0][:12]})
    rec = {
        'name': o.name,
        'parent': o.parent.name if o.parent else None,
        'loc': [round(v,4) for v in o.location],
        'rot': [round(v,4) for v in o.rotation_euler],
        'scale': [round(v,4) for v in o.scale],
        'bv': len(bm.verts), 'bf': len(bm.faces),
        'tris': sum(len(f.verts)-2 for f in bm.faces),
        'bbox_min': [round(v,4) for v in amn], 'bbox_max': [round(v,4) for v in amx],
        'materials': [s.material.name if s.material else None for s in o.material_slots],
        'components': len(comps),
        'closed_comps': n_closed,
        'inverted_comps': n_inv,
        'total_vol': round(sum(c['vol'] for c in comps if c['closed'] and c['faces'] >= 4), 4),
    }
    res['objects'].append(rec)
    bm.free()

res['inverted_objects'] = inv_shells
res['n_inverted_objects'] = len(inv_shells)
res['n_inverted_shells'] = sum(x['n_inv'] for x in inv_shells)

if outjson:
    with open(outjson, 'w') as f:
        json.dump(res, f, indent=1)
print('INSPECT', os.path.basename(glb), 'objs', len(meshes), 'size', res['size'], 'inv_objs', res['n_inverted_objects'], 'inv_shells', res['n_inverted_shells'])
for r in res['objects']:
    print('OBJ %-28s par=%-8s tris=%4d comps=%3d closed=%3d inv=%2d vol=%9.2f bbox=[%s]..[%s] mats=%s' % (
        r['name'], r['parent'], r['tris'], r['components'], r['closed_comps'], r['inverted_comps'], r['total_vol'],
        ','.join('%.2f'%x for x in r['bbox_min']), ','.join('%.2f'%x for x in r['bbox_max']), ','.join(x or '-' for x in r['materials'])))
