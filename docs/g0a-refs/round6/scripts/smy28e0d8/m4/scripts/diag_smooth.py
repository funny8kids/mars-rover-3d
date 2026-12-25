import bpy, sys, bmesh
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for f in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    print("FILE", f.split('/')[-1])
    for name in ('thigh_1','tether','hose_1','hut','helmet_shell','elbow_1'):
        o = bpy.data.objects.get(name)
        if not o: continue
        me = o.data
        sm = sum(1 for p in me.polygons if p.use_smooth)
        # unique normals per vertex
        me.calc_loop_triangles()
        print("  %-12s tris=%d smooth=%d/%d verts=%d" % (name, len(me.loop_triangles), sm, len(me.polygons), len(me.vertices)))
