import bpy, sys, os
argv=sys.argv[sys.argv.index('--')+1:]
src=argv[0]
for i,args in enumerate([
    dict(export_texcoords=False),
    dict(export_texcoords=False, export_normals=False),
    dict(export_texcoords=False, export_materials='EXPORT'),
]):
    dst=argv[1]%i
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_animations=False, **args)
    print("EXP", i, args, os.path.getsize(dst))
