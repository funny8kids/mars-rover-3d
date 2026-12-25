import bpy, bmesh, sys, os, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]; OUT = argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs-mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)
out = {'weld_eps': weld_eps, 'objects_nm': {}, 'objects_bnd': {}, 'summary': {}}
tot_nm = tot_bnd = 0
for o in meshes:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    nm = []; bnd = []
    for e in bm.edges:
        lf = len(e.link_faces)
        if lf > 2:
            mid = (e.verts[0].co + e.verts[1].co) * 0.5
            nm.append({'mid': [round(x,4) for x in mid], 'len': round(e.calc_length(),4), 'nfaces': lf})
        elif lf == 1:
            mid = (e.verts[0].co + e.verts[1].co) * 0.5
            bnd.append([round(x,4) for x in mid])
    # connected comps with boundary
    if bnd:
        visited = set(); comps = []
        for f in bm.faces:
            if f.index in visited: continue
            stack=[f]; visited.add(f.index); cf=[]
            while stack:
                cur=stack.pop(); cf.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index); stack.append(nf)
            nb = sum(1 for ff in cf for e in ff.edges if len(e.link_faces)==1)
            if nb:
                # boundary edge count per comp: each boundary edge counted once per linked face
                be = set()
                for ff in cf:
                    for e in ff.edges:
                        if len(e.link_faces)==1: be.add(e.index)
                mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3); area=0.0
                for ff in cf:
                    area += ff.calc_area()
                    for v in ff.verts:
                        for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
                comps.append({'tris': len(cf), 'boundary_edges': len(be), 'area': round(area,4),
                              'bbox': [[round(x,3) for x in mn],[round(x,3) for x in mx]]})
        comps.sort(key=lambda c: -c['tris'])
        out['objects_bnd'][o.name] = {'n_boundary_edges': len(bnd), 'n_open_comps': len(comps), 'comps': comps[:8]}
        tot_bnd += len(bnd)
    if nm:
        out['objects_nm'][o.name] = {'n_nm_edges': len(nm), 'edges': sorted(nm, key=lambda x: x['len'])[:8],
                                     'len_min': min(x['len'] for x in nm), 'len_max': max(x['len'] for x in nm)}
        tot_nm += len(nm)
    bm.free()
out['summary'] = {'total_nm': tot_nm, 'total_bnd': tot_bnd}
json.dump(out, open(OUT, 'w'), indent=1)
print('TOPO_DONE nm=%d bnd=%d' % (tot_nm, tot_bnd))
