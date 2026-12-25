import bpy, bmesh, sys
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
if len(argv) > 2:
    o = bpy.data.objects[argv[2]]
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.to_mesh(o.data); bm.free()
    o.data.update()
bpy.ops.export_scene.gltf(filepath=argv[1], export_format='GLB', export_yup=True, export_apply=True)
