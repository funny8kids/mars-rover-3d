import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
print("IMPORTED objects:", [(o.name, o.type, o.data.name if o.type=='MESH' else None) for o in bpy.data.objects][:12])
for o in bpy.data.objects:
    if o.type == 'MESH':
        for s in o.material_slots:
            print("  MAT", o.name, s.material.name if s.material else None)
print("MESH NAMES:", sorted(o.data.name for o in bpy.data.objects if o.type=='MESH')[:10])
# select all and export
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(dst), exist_ok=True)
rc = bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_yup=True, export_apply=True)
print("EXPORT rc", rc, os.path.getsize(dst))
