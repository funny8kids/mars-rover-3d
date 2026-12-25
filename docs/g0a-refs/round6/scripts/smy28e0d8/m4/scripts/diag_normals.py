import bpy, sys
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for f in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    print("FILE", f.split('/')[-1])
    for name in ('thigh_1','tether','hose_1','elbow_1','boot_1','hut','helmet_shell'):
        o = bpy.data.objects.get(name)
        if not o: continue
        me = o.data
        cn = me.corner_normals
        flat = 0
        for p in me.polygons:
            n0 = None; same = True
            for l in p.loop_indices:
                v = cn[l].vector
                if n0 is None: n0 = v.copy()
                elif (v - n0).length > 0.02: same = False; break
            if same: flat += 1
        print("  %-12s polys=%d flat_faces=%d verts=%d" % (name, len(me.polygons), flat, len(me.vertices)))
