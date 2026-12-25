import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
me=o.data
print('OBJ', o.name, 'loc', tuple(o.location), 'rot', tuple(o.rotation_quaternion), 'scale', tuple(o.scale), 'parent', o.parent.name if o.parent else None)
print('polys', len(me.polygons), 'smooth', sum(1 for p in me.polygons if p.use_smooth), 'custom', me.has_custom_normals)
print('attrs', [a.name for a in me.attributes])
