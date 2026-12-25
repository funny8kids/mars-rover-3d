import bpy, bmesh, sys, math
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for name in argv[1:]:
    o = bpy.data.objects.get(name)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for it in range(12):
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        deg = [f for f in bm.faces if f.calc_area() < 1e-9]
        if not deg: break
        f = deg[0]
        # find the most collinear vertex (its two face edges nearly opposite)
        best = None
        vs = list(f.verts)
        for i, v in enumerate(vs):
            a = vs[(i+1) % 3].co - v.co; b = vs[(i-1) % 3].co - v.co
            if a.length < 1e-9 or b.length < 1e-9: continue
            ang = math.degrees(a.angle(b))  # 180 = collinear
            if best is None or ang > best[0]: best = (ang, v)
        if best is None: break
        print(name, "iter", it, "deg", len(deg), "collinear angle %.2f" % best[0], "valence", len(best[1].link_edges), "coord", tuple(round(c,5) for c in best[1].co))
        bmesh.ops.dissolve_verts(bm, verts=[best[1]])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    nonm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bnd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    print("RESULT", name, "deg", deg, "nonm", nonm, "bnd", bnd, "faces", len(bm.faces))
    bm.free()
