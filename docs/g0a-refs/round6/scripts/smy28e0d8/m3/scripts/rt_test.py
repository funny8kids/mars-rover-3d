import bpy, sys, os
argv=sys.argv[sys.argv.index('--')+1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
# report imported objects
mesh=[o for o in bpy.data.objects if o.type=='MESH']
print("IMPORTED objects", len(bpy.data.objects), "meshes", len(mesh), "mats", [m.name for m in bpy.data.materials])
for o in bpy.data.objects:
    if o.type=='MESH':
        print("  OBJ", repr(o.name), "mesh", repr(o.data.name), "parent", o.parent.name if o.parent else None, "loc", [round(x,4) for x in o.location], "rot", [round(x,4) for x in o.rotation_euler], "scale", [round(x,4) for x in o.scale], "verts", len(o.data.vertices), "polys", len(o.data.polygons), "mats", [m.name if m else None for m in o.data.materials])
    else:
        print("  EMPTY", repr(o.name), "parent", o.parent.name if o.parent else None, "loc", [round(x,4) for x in o.location])
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_animations=False)
print("EXPORTED", dst, os.path.getsize(dst))
