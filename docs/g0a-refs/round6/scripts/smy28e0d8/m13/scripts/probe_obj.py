import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name not in WANT: continue
    wv = sorted([(round((o.matrix_world @ v.co).x,3), round((o.matrix_world @ v.co).y,3), round((o.matrix_world @ v.co).z,3)) for v in o.data.vertices])
    print("OBJ", o.name, "nverts", len(wv), "q", [round(x,3) for x in o.rotation_quaternion])
    print("   x", sorted(set(p[0] for p in wv))[:6], "...", "y", [min(p[1] for p in wv), max(p[1] for p in wv)], "z", [min(p[2] for p in wv), max(p[2] for p in wv)])
    # corner-ish: group by z
    for z in sorted(set(round(p[2],3) for p in wv))[:10]:
        pts = [p for p in wv if round(p[2],3)==z]
        print("    z=%.3f n=%d x[%.3f,%.3f] y[%.3f,%.3f]" % (z, len(pts), min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
