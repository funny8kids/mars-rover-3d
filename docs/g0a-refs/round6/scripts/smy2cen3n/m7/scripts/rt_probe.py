import bpy, sys, os
argv = sys.argv[sys.argv.index("--")+1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.ops.object.select_all(action='SELECT')
rc = bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True,
                               export_yup=True, export_apply=True)
print("EXPORT_RC", rc, os.path.getsize(dst))
