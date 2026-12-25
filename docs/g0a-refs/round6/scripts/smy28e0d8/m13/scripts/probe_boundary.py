import bpy, bmesh, sys, os, math
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:] if len(argv) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if WANT and not any(w in o.name for w in WANT): continue
    oe = o.evaluated_get(deps); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.transform(bm, matrix=o.matrix_world, verts=bm.verts)
    bm.verts.ensure_lookup_table()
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
    nm = [(k,v) for k,v in ec.items() if len(v) > 2]
    if bnd or nm:
        print(f"OBJ {o.name!r}: bnd={len(bnd)} nm={len(nm)} verts={len(bm.verts)} faces={len(bm.faces)}")
        if bnd:
            pts = [(bm.verts[fi].co + bm.verts[fj].co) / 2 for (fi, fj), _ in bnd[:500]]
            print("  bnd sample:", [[round(x,3) for x in p] for p in pts[:10]])
            print("  bnd radii:", sorted(set(round(math.hypot(p.x,p.y),2) for p in pts))[:12], "z:", sorted(set(round(p.z,3) for p in pts))[:12])
            coinc = sum(1 for i, p in enumerate(pts) if any(i != j and (p-q).length < 2e-3 for j, q in enumerate(pts)))
            print("  coincident-midpoint boundary edges:", coinc, "/", len(pts))
        if nm:
            print("  nm face-count histogram:", {n: sum(1 for _,v in nm if len(v)==n) for n in set(len(v) for _,v in nm)})
            print("  nm sample:", [[round(x,3) for x in (bm.verts[fi].co + bm.verts[fj].co)/2] for (fi,fj),_ in nm[:6]])
    bm.free(); oe.to_mesh_clear()
