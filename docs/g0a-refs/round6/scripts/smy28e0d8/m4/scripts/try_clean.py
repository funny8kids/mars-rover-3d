import bpy, bmesh, sys
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for name in argv[1:]:
    o = bpy.data.objects.get(name)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    print(name, "before: deg", sum(1 for f in bm.faces if f.calc_area()<1e-9), "nonm", sum(1 for e in bm.edges if len(e.link_faces)>2))
    # collapse zero-area slivers: dissolve_degenerate with escalating dist
    for d in (1e-5, 1e-3, 5e-3, 1e-2):
        try:
            bmesh.ops.dissolve_degenerate(bm, dist=d, edges=list(bm.edges))
        except Exception as e:
            print("  err", e)
        deg = sum(1 for f in bm.faces if f.calc_area()<1e-9)
        nonm = sum(1 for e in bm.edges if len(e.link_faces)>2)
        bnd = sum(1 for e in bm.edges if len(e.link_faces)==1)
        print("  dist", d, "deg", deg, "nonm", nonm, "bnd", bnd, "faces", len(bm.faces))
        if deg == 0: break
    # duplicate faces removal (same vertex set)
    seen = {}
    dups = []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen: dups.append(f)
        else: seen[key] = f
    if dups:
        bmesh.ops.delete(bm, geom=dups, context='FACES_ONLY')
        print("  removed dup faces", len(dups), "now nonm", sum(1 for e in bm.edges if len(e.link_faces)>2), "bnd", sum(1 for e in bm.edges if len(e.link_faces)==1))
    bm.free()
