import bpy, bmesh, sys
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
names = argv[1:]
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if names and o.name not in names: continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    deg = [f for f in bm.faces if f.calc_area() < 1e-9]
    nm = [e for e in bm.edges if len(e.link_faces) > 2]
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    if deg or nm or bnd:
        print("MESH", o.name, "deg", len(deg), "nonman", len(nm), "bnd", len(bnd), "verts", len(bm.verts))
        for f in deg[:4]:
            print("   deg face area=%.3e verts=%s" % (f.calc_area(), [tuple(round(c,5) for c in v.co) for v in f.verts]))
        for e in nm[:4]:
            print("   nm edge faces=%d len=%.5f at %s" % (len(e.link_faces), e.calc_length(), tuple(round(c,4) for c in e.verts[0].co)))
        for e in bnd[:3]:
            print("   bnd edge len=%.5f at %s" % (e.calc_length(), tuple(round(c,4) for c in e.verts[0].co)))
    bm.free()
