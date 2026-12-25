import bpy, sys
p = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
print("OBJECTS", [(o.name, o.type, o.parent.name if o.parent else None) for o in bpy.data.objects][:12])
print("N_OBJ", len(bpy.data.objects), "n_mesh", len([o for o in bpy.data.objects if o.type=='MESH']))
for o in bpy.data.objects:
    if o.type=='MESH':
        me=o.data
        sm=sum(1 for p in me.polygons if p.use_smooth)
        print("MESH", o.name, "polys", len(me.polygons), "smooth", sm, "custom_normals", me.has_custom_normals,
              "attrs", [a.name for a in me.attributes if not a.name.startswith('.')][:8], "uv", [u.name for u in me.uv_layers],
              "mats", [m.name for m in me.materials], "loc", tuple(round(x,3) for x in o.location),
              "rot", tuple(round(x,3) for x in o.rotation_euler), "scale", tuple(round(x,3) for x in o.scale),
              "parent", o.parent.name if o.parent else None)
        break
print("MATS", [(m.name, m.use_nodes, m.blend_method if hasattr(m,'blend_method') else None) for m in bpy.data.materials])
for im in bpy.data.images:
    print("IMG", im.name, im.size[:], im.packed_file is not None)
