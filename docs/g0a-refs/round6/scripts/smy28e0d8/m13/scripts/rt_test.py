import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.ops.object.select_all(action='DESELECT')
roots = [o for o in bpy.data.objects if o.parent is None]
for r in roots:
    r.select_set(True)
    for c in r.children_recursive:
        c.select_set(True)
bpy.context.view_layer.objects.active = roots[0]
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=True)
print("RT_EXPORTED", OUT, os.path.getsize(OUT))
