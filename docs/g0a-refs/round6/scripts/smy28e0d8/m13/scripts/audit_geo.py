# Blender Python geometry audit for a GLB.
# Run: blender --background --python scripts/audit_geo.py -- <abs.glb> [out.json]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()


def mesh_stats(o, deps):
    oe = o.evaluated_get(deps)
    me = oe.to_mesh()
    me.calc_loop_triangles()
    mw = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    # weld by quantized position (1e-4 m) for topology metrics
    Q = 1e3
    key = {}
    rep = {}
    for v in bm.verts:
        k = (round(v.co.x * Q), round(v.co.y * Q), round(v.co.z * Q))
        if k not in key:
            key[k] = v.index
        rep[v.index] = key[k]
    # edge counting on welded verts
    ecount = {}
    for f in bm.faces:
        vs = [rep[v.index] for v in f.verts]
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            if a == b:
                continue
            e = (a, b) if a < b else (b, a)
            ecount[e] = ecount.get(e, 0) + 1
    boundary = sum(1 for c in ecount.values() if c == 1)
    nonman = sum(1 for c in ecount.values() if c > 2)
    # degenerate faces (area)
    degen = 0
    areas = []
    for f in bm.faces:
        a = f.calc_area()
        areas.append(a)
        if a < 1e-9:
            degen += 1
    # loose verts (not used by any face)
    used = set()
    for f in bm.faces:
        for v in f.verts:
            used.add(v.index)
    loose = sum(1 for v in bm.verts if v.index not in used)
    # connected components over welded edges
    parent = {}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    for v in bm.verts:
        parent.setdefault(rep[v.index], rep[v.index])
    for f in bm.faces:
        vs = [rep[v.index] for v in f.verts]
        for i in range(1, len(vs)):
            union(vs[0], vs[i])
    comps = {}
    for v in bm.verts:
        r = find(rep[v.index])
        c = comps.setdefault(r, [Vector((1e18,)*3), Vector((-1e18,)*3), 0])
        c[2] += 1
        for i in range(3):
            c[0][i] = min(c[0][i], v.co[i]); c[1][i] = max(c[1][i], v.co[i])
    # world bbox
    mn = Vector((1e18,)*3); mx = Vector((-1e18,)*3)
    for v in bm.verts:
        for i in range(3):
            mn[i] = min(mn[i], v.co[i]); mx[i] = max(mx[i], v.co[i])
    # coplanar duplicate faces proxy: hash (rounded centroid, rounded normal)
    fh = {}
    for f in bm.faces:
        c = f.calc_center_median()
        n = f.normal
        k = (round(c.x, 4), round(c.y, 4), round(c.z, 4), round(n.x, 2), round(n.y, 2), round(n.z, 2))
        fh[k] = fh.get(k, 0) + 1
    coplanar_dup = sum(c - 1 for c in fh.values() if c > 1)
    # sharp edges without bevel proxy: edges whose two adjacent faces meet at > 50 deg
    sharp = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            if ang > math.radians(50):
                sharp += 1
    # smooth/flat polygon flags
    n_smooth = sum(1 for p in me.polygons if p.use_smooth)
    n_poly = len(me.polygons)
    tris = len(me.loop_triangles); verts = len(me.vertices); faces = len(me.polygons)
    bm.free()
    oe.to_mesh_clear()
    return dict(
        name=o.name, tris=tris, verts=verts, faces=faces,
        boundary_edges=boundary, nonmanifold_edges=nonman,
        degenerate_faces=degen, loose_verts=loose, components=len(comps),
        comp_detail=sorted([dict(verts=c[2], min=[round(x,3) for x in c[0]], max=[round(x,3) for x in c[1]]) for c in comps.values()], key=lambda d: -d['verts'])[:6],
        zmin=round(mn.z, 4), zmax=round(mx.z, 4),
        bbox=[[round(x, 4) for x in mn], [round(x, 4) for x in mx]],
        coplanar_dup=coplanar_dup, sharp_edges=sharp,
        smooth_faces=n_smooth, polys=n_poly,
        materials=[m.name if m else None for m in o.data.materials],
    )


deps = bpy.context.evaluated_depsgraph_get()
objs = [o for o in bpy.data.objects if o.type == 'MESH']
per = []
tot = dict(tris=0, verts=0, boundary_edges=0, nonmanifold_edges=0, degenerate_faces=0, loose_verts=0,
           coplanar_dup=0, sharp_edges=0, components=0, objects=len(objs))
gmn = Vector((1e18,)*3); gmx = Vector((-1e18,)*3)
for o in objs:
    s = mesh_stats(o, deps)
    per.append(s)
    for k in ('tris', 'verts', 'boundary_edges', 'nonmanifold_edges', 'degenerate_faces', 'loose_verts', 'coplanar_dup', 'sharp_edges', 'components'):
        tot[k] += s[k]
    for i in range(3):
        gmn[i] = min(gmn[i], s['bbox'][0][i]); gmx[i] = max(gmx[i], s['bbox'][1][i])

mats = set()
for o in objs:
    for m in o.data.materials:
        if m: mats.add(m.name)
res = dict(glb=GLB, asset=os.path.splitext(os.path.basename(GLB))[0], total=tot,
           world_bbox=[[round(x, 4) for x in gmn], [round(x, 4) for x in gmx]],
           materials=sorted(mats), objects=per)
print("AUDIT", res['asset'], json.dumps(tot), 'bbox', res['world_bbox'])
if OUT:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w'), indent=1)
