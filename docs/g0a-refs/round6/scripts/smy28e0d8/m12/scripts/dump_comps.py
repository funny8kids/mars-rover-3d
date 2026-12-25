# Dump welded connected components of a GLB with bbox/tris/area (for identifying parts).
# Run: PYTHONHASHSEED=0 blender --background --python scripts/dump_comps.py -- a.glb [min_tris]
import bpy, bmesh, sys, os, json
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
path = os.path.abspath(argv[0])
min_tris = int(argv[1]) if len(argv) > 1 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
rows = []
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bm.faces.ensure_lookup_table()
    seen = set()
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; seen.add(f.index); fs = []
        while stack:
            cur = stack.pop(); fs.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index); stack.append(nf)
        vs = {v for x in fs for v in x.verts}
        xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
        nt = sum(len(x.verts) - 2 for x in fs)
        area = sum(x.calc_area() for x in fs)
        mats = sorted({me.materials[x.material_index].name for x in fs if me.materials and x.material_index < len(me.materials) and me.materials[x.material_index]})
        rows.append(dict(obj=o.name, tris=nt, area=round(area, 4),
                         bbox=[round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)],
                         ctr=[round(sum(xs)/len(xs), 3), round(sum(ys)/len(ys), 3), round(sum(zs)/len(zs), 3)], mats=mats))
    bm.free()
rows.sort(key=lambda r: -r['tris'])
for r in rows:
    if r['tris'] >= min_tris:
        print('COMP %-18s t=%4d a=%.4f bb=%s ctr=%s %s' % (r['obj'], r['tris'], r['area'], r['bbox'], r['ctr'], ','.join(r['mats'])))
print('TOTAL_COMPS', len(rows))
