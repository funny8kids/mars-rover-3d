# Blender-python geometry audit for one or more GLB files.
# Run: blender --background --python geo_audit.py -- <out.json> <glb> [<glb>...]
import bpy, bmesh, sys, json, os, math
from mathutils import Vector, kdtree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; GLBS = argv[1:]

def audit_mesh(obj, mesh):
    mw = obj.matrix_world
    me = mesh
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    # world verts
    wv = [mw @ v.co for v in bm.verts]
    # weld map by quantized position (1e-5): wid[i] = id of the welded position
    key = {}
    wid = [0] * len(bm.verts)
    for i, p in enumerate(wv):
        k = (round(p.x * 1e5), round(p.y * 1e5), round(p.z * 1e5))
        if k in key: wid[i] = key[k]
        else: key[k] = i; wid[i] = i
    # boundary / non-manifold at welded level
    ecount = {}
    for f in bm.faces:
        vs = [wid[v.index] for v in f.verts]
        for i in range(len(vs)):
            a, b = vs[i], vs[(i+1) % len(vs)]
            if a == b: continue
            ek = (min(a, b), max(a, b))
            ecount[ek] = ecount.get(ek, 0) + 1
    boundary = sum(1 for c in ecount.values() if c == 1)
    nonman = sum(1 for c in ecount.values() if c > 2)
    # connectivity union-find over mesh edges on welded ids
    rep = list(range(len(bm.verts)))
    for i in range(len(bm.verts)): rep[i] = wid[i]
    def find(a):
        while rep[a] != a:
            rep[a] = rep[rep[a]]; a = rep[a]
        return a
    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b: rep[a] = b
    # degenerate faces (world area)
    degen = 0; degen_objs = []
    for f in bm.faces:
        a = mw @ f.verts[0].co; b = mw @ f.verts[1].co; c = mw @ f.verts[2].co
        if len(f.verts) == 4:
            d = mw @ f.verts[3].co
            ar = ((b-a).cross(c-a)).length/2 + ((c-a).cross(d-a)).length/2
        else:
            ar = ((b-a).cross(c-a)).length/2
        if ar < 1e-10:
            degen += 1
    # loose verts
    used = set()
    for f in bm.faces:
        for v in f.verts: used.add(v.index)
    loose = len(bm.verts) - len(used)
    # connected components via face-sharing (welded)
    comp = {}
    def cf(a):
        while comp.get(a, a) != a:
            comp[a] = comp.get(comp[a], comp[a]); a = comp[a]
        return a
    for f in bm.faces:
        vs = [find(v.index) for v in f.verts]
        r = cf(vs[0])
        for v in vs[1:]:
            q = cf(v)
            if q != r: comp[q] = r
    comps = {}
    for f in bm.faces:
        r = cf(find(f.verts[0].index))
        comps.setdefault(r, []).append(f)
    comp_list = []
    for r, faces in comps.items():
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
        for f in faces:
            for v in f.verts:
                p = wv[v.index]
                for i in range(3):
                    mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
        comp_list.append(dict(faces=len(faces), tris=sum(len(f.verts)-2 for f in faces),
                              min=[round(x,4) for x in mn], max=[round(x,4) for x in mx]))
    comp_list.sort(key=lambda c: -c['faces'])
    # normal consistency: geometric face normal vs stored corner normals (mesh loop normals)
    me.calc_loop_triangles()
    flipped = 0; checked = 0
    for poly in me.polygons:
        n = mw.to_3x3() @ poly.normal
        if n.length < 1e-9: continue
        n.normalize()
        for li in poly.loop_indices:
            ln = mw.to_3x3() @ me.loops[li].normal
            if ln.length < 1e-9: continue
            checked += 1
            if ln.normalized().dot(n) < -0.05: flipped += 1
    # coincident duplicate faces (same centroid & area)
    sig = {}
    dup = 0
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        a = f.calc_area()
        k = (round(c.x*1e3), round(c.y*1e3), round(c.z*1e3), round(a*1e4))
        sig[k] = sig.get(k, 0) + 1
    dup = sum(v-1 for v in sig.values() if v > 1)
    # world bbox
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for p in wv:
        for i in range(3):
            mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    tris = sum(len(f.verts)-2 for f in bm.faces)
    # materials
    mats = {}
    for poly in me.polygons:
        mi = poly.material_index
        mn_ = me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else f"slot{mi}"
        mats[mn_] = mats.get(mn_, 0) + 1
    bm.free()
    return dict(name=obj.name, verts=len(me.vertices), faces=len(me.polygons), tris=tris,
                boundary=boundary, nonmanifold=nonman, degenerate=degen, loose=loose,
                components=len(comp_list), comp_top=comp_list[:12],
                bbox_min=[round(x,4) for x in mn], bbox_max=[round(x,4) for x in mx],
                flipped_corners=flipped, corners_checked=checked, dup_faces=dup,
                mats=mats,
                has_custom_normals=bool(me.has_custom_normals))

res = {}
for glb in GLBS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    objs = []
    for o in bpy.data.objects:
        if o.type == 'MESH':
            objs.append(audit_mesh(o, o.data))
    # world bbox overall using evaluated mesh (mesh objects incl modifiers none)
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    tot = dict(meshes=len(objs), tris=sum(o['tris'] for o in objs), verts=sum(o['verts'] for o in objs),
               boundary=sum(o['boundary'] for o in objs), nonmanifold=sum(o['nonmanifold'] for o in objs),
               degenerate=sum(o['degenerate'] for o in objs), loose=sum(o['loose'] for o in objs),
               dup_faces=sum(o['dup_faces'] for o in objs),
               flipped_corners=sum(o['flipped_corners'] for o in objs),
               corners_checked=sum(o['corners_checked'] for o in objs),
               bbox_min=[round(x,4) for x in mn], bbox_max=[round(x,4) for x in mx],
               materials=sorted({m.name for m in bpy.data.materials}),
               objects=[m.name for m in bpy.data.objects])
    res[os.path.basename(glb)] = dict(total=tot, objects=objs)
    print("AUDITED", os.path.basename(glb), json.dumps({k: tot[k] for k in ('meshes','tris','verts','boundary','nonmanifold','degenerate','loose','dup_faces','flipped_corners','corners_checked','bbox_min','bbox_max')}))

json.dump(res, open(OUT, 'w'), indent=1)
print("WROTE", OUT)
