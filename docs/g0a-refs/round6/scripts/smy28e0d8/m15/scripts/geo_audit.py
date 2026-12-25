# Blender Python geometry audit for RED STARBASE GLBs (m15 WP-M13).
# Usage: blender --background --python scripts/geo_audit.py -- <out.json> <a.glb> [b.glb ...]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUTJSON = os.path.abspath(argv[0])
GLBS = [os.path.abspath(p) for p in argv[1:]]

def audit_one(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    # gltf-space world bbox: Blender (x,y,z) -> gltf (x, z, -y)
    gmin = [1e9]*3; gmax = [-1e9]*3
    tot_tris = tot_verts = 0
    per = []
    for o in objs:
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        # dedupe by welding grid 1e-5 for topology measures
        bm2 = bm.copy()
        bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-5)
        bm2.verts.ensure_lookup_table(); bm2.edges.ensure_lookup_table(); bm2.faces.ensure_lookup_table()
        boundary = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
        nonman = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
        wire = sum(1 for e in bm2.edges if len(e.link_faces) == 0)
        loose_v = sum(1 for v in bm2.verts if len(v.link_edges) == 0)
        degen = 0; faces = 0
        for f in bm2.faces:
            faces += 1
            if f.calc_area() < 1e-9:
                degen += 1
        # connected components
        seen = set(); comps = []
        for v in bm2.verts:
            if v.index in seen: continue
            stack = [v]; seen.add(v.index); nv = 0
            while stack:
                u = stack.pop(); nv += 1
                for e in u.link_edges:
                    w = e.other_vert(u)
                    if w.index not in seen:
                        seen.add(w.index); stack.append(w)
            comps.append(nv)
        bm2.free()
        # bbox gltf space
        mn = [1e9]*3; mx = [-1e9]*3
        for v in bm.verts:
            x, y, z = v.co
            g = (x, z, -y)
            for i in range(3):
                if g[i] < mn[i]: mn[i] = g[i]
                if g[i] > mx[i]: mx[i] = g[i]
        # winding consistency: count edges where two faces traverse edge in same direction (non-orientable/inconsistent)
        inconsistent = 0; shared = 0
        for e in bm.edges:
            lf = e.link_faces
            if len(lf) == 2:
                shared += 1
                # loops along edge
                dirs = []
                for f in lf:
                    for l in f.loops:
                        if l.edge == e:
                            dirs.append((l.vert.index, l.link_loop_next.vert.index))
                            break
                if len(dirs) == 2 and dirs[0][0] == dirs[1][0] and dirs[0][1] == dirs[1][1]:
                    inconsistent += 1
        # duplicate/coincident faces (same sorted vertex position centroid+normal): use face center & area key
        fkeys = {}
        coinc = 0
        for f in bm.faces:
            c = f.calc_center_median()
            k = (round(c.x/max(1e-4, 0.002), 0), round(c.y/0.002, 0), round(c.z/0.002, 0))
            # cheaper: exact-ish key by centroid 1cm + area
            pass
        bm.free()
        mats = []
        for s in o.material_slots:
            if s.material: mats.append(s.material.name)
        smooth = sum(1 for p in me.polygons if p.use_smooth)
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        verts = len(me.vertices)
        tot_tris += tris; tot_verts += verts
        if mn[0] < gmin[0]: gmin[0] = mn[0]
        if mn[1] < gmin[1]: gmin[1] = mn[1]
        if mn[2] < gmin[2]: gmin[2] = mn[2]
        if mx[0] > gmax[0]: gmax[0] = mx[0]
        if mx[1] > gmax[1]: gmax[1] = mx[1]
        if mx[2] > gmax[2]: gmax[2] = mx[2]
        per.append(dict(name=o.name, mesh=me.name, tris=tris, verts=verts,
                        boundary=boundary, nonmanifold=nonman, wire=wire, loose=loose_v,
                        degenerate=degen, faces=faces, components=len(comps),
                        comp_sizes=sorted(comps, reverse=True)[:6],
                        inconsistent_edges=inconsistent, shared_edges=shared,
                        smooth_polys=smooth, bbox_min=[round(x,4) for x in mn], bbox_max=[round(x,4) for x in mx],
                        mats=mats, mat_slots=len(mats)))
        bm.free()
    return dict(file=os.path.basename(path), bytes=os.path.getsize(path), objects=len(objs),
                tris=tot_tris, verts=tot_verts,
                bbox_min=[round(x,4) for x in gmin], bbox_max=[round(x,4) for x in gmax],
                totals=dict(boundary=sum(p['boundary'] for p in per), nonmanifold=sum(p['nonmanifold'] for p in per),
                            degenerate=sum(p['degenerate'] for p in per), loose=sum(p['loose'] for p in per),
                            components=sum(p['components'] for p in per),
                            inconsistent=sum(p['inconsistent_edges'] for p in per),
                            shared=sum(p['shared_edges'] for p in per),
                            objects_with_boundary=sum(1 for p in per if p['boundary']>0),
                            objects_with_nonmanifold=sum(1 for p in per if p['nonmanifold']>0),
                            objects_with_degenerate=sum(1 for p in per if p['degenerate']>0)),
                materials=sorted(set(m for p in per for m in p['mats'])),
                per_object=per)

res = []
for g in GLBS:
    r = audit_one(g)
    res.append(r)
    t = r['totals']
    print("AUDIT %-20s objs=%d tris=%d verts=%d boundary=%d nonman=%d degen=%d loose=%d comps=%d incons=%d/%d bbox=%s..%s" % (
        r['file'], r['objects'], r['tris'], r['verts'], t['boundary'], t['nonmanifold'], t['degenerate'],
        t['loose'], t['components'], t['inconsistent'], t['shared'], r['bbox_min'], r['bbox_max']))
with open(OUTJSON, 'w') as f:
    json.dump(res, f, indent=1)
print("WROTE", OUTJSON)
