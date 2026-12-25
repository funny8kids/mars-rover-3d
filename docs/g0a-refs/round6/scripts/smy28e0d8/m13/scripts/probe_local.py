import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name not in WANT: continue
    vs = [v.co for v in o.data.vertices]
    mn = [min(v[i] for v in vs) for i in range(3)]
    mx = [max(v[i] for v in vs) for i in range(3)]
    wv = [o.matrix_world @ v for v in vs]
    wmn = [min(v[i] for v in wv) for i in range(3)]
    wmx = [max(v[i] for v in wv) for i in range(3)]
    print("LOCAL %-18s loc=%s rot=%s scale=%s" % (o.name, [round(x,3) for x in o.location], [round(x,3) for x in o.rotation_euler], [round(x,3) for x in o.scale]))
    print("   local dims", [round(mx[i]-mn[i],3) for i in range(3)], "world dims", [round(wmx[i]-wmn[i],3) for i in range(3)], "world min", [round(x,3) for x in wmn], "max", [round(x,3) for x in wmx])
