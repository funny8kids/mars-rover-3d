import bpy, sys, os
argv=sys.argv[sys.argv.index('--')+1:]
IN=os.path.abspath(argv[0]); OUT=os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
bpy.context.view_layer.update()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True,
                          export_animations=False, export_extras=False,
                          export_cameras=False, export_lights=False)
print('ROUNDTRIP_DONE',OUT,os.path.getsize(OUT))
