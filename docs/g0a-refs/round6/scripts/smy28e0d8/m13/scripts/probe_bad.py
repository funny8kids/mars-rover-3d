# Inspect non-manifold edges and degenerate faces in detail.
import bpy, bmesh, sys, os, math
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if WANT and not any(w == o.name or w in o.name for w in WANT): continue
    oe = o.evaluated_get(deps); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.transform(bm, matrix=o.matrix_world, verts=bm.verts)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    Q = 1e4
    key = {}; rep = {}
    for v in bm.verts:
        k = (round(v.co.x*Q), round(v.co.y*Q), round(v.co.z*Q))
        rep[v.index] = key.setdefault(k, v.index)
    ec = {}
    for f in bm.faces:
        vs = [rep[v.index] for v in f.verts]
        for i in range(len(vs)):
            a, b = vs[i], vs[(i+1)%len(vs)]
            if a == b: continue
            e = (a,b) if a<b else (b,a)
            ec.setdefault(e, []).append(f.index)
    nm = [(k, v) for k, v in ec.items() if len(v) > 2]
    deg = [f for f in bm.faces if f.calc_area() < 1e-8]
    if nm or deg:
        print(f"OBJ {o.name!r} tris={len(me.loop_triangles)} nm={len(nm)} deg={len(deg)}")
        for (fi, fj), fs in nm[:6]:
            a = bm.verts[fi].co; b = bm.verts[fj].co
            print("  NM edge %s faces=%d  (%.3f,%.3f,%.3f)-(%.3f,%.3f,%.3f) r=(%.3f,%.3f)" % (fs, len(fs), a.x,a.y,a.z,b.x,b.y,b.z, math.hypot(a.x,a.y), math.hypot(b.x,b.y)))
        for f in deg[:6]:
            c = f.calc_center_median()
            print("  DEG face area=%.3g verts=%d c=(%.3f,%.3f,%.3f)" % (f.calc_area(), len(f.verts), c.x,c.y,c.z))
    bm.free(); oe.to_mesh_clear()
