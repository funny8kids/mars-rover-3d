import bpy, bmesh, sys, os, math
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name != WANT: continue
    oe = o.evaluated_get(deps); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.transform(bm, matrix=o.matrix_world, verts=bm.verts)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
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
    bnd = [(k,v) for k,v in ec.items() if len(v) == 1]
    print("OBJ", o.name, "faces", len(bm.faces), "bnd", len(bnd))
    for (fi, fj), fs in bnd[:12]:
        a = bm.verts[fi].co; b = bm.verts[fj].co
        print("  (%.3f,%.3f,%.3f)-(%.3f,%.3f,%.3f) r=(%.2f,%.2f) face=%s nverts=%d" % (a.x,a.y,a.z,b.x,b.y,b.z, math.hypot(a.x,a.y), math.hypot(b.x,b.y), fs, len(bm.faces[fs[0]].verts)))
    # also count how many faces have N verts
    from collections import Counter
    print("  face sizes", Counter(len(f.verts) for f in bm.faces))
    bm.free(); oe.to_mesh_clear()
