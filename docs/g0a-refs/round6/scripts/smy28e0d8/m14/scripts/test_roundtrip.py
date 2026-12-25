import bpy, sys, os
argv = sys.argv[sys.argv.index("--")+1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_apply=False,
                          export_yup=True, export_normals=True, export_texcoords=True,
                          export_materials='EXPORT', export_image_format='AUTO',
                          export_cameras=False, export_lights=False, export_extras=True)
print("RT_DONE", dst, os.path.getsize(dst))
