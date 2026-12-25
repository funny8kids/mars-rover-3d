import bpy, sys, os
inp, outp = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
os.makedirs(os.path.dirname(outp), exist_ok=True)
rc = bpy.ops.export_scene.gltf(filepath=outp, export_format='GLB', export_yup=True,
                               export_texcoords=False, export_animations=False,
                               export_extras=True, export_cameras=False)
print('EXPORT', rc, os.path.getsize(outp))
