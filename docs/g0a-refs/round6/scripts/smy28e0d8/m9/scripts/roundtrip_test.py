import bpy, sys, os, time
argv=sys.argv[sys.argv.index('--')+1:]
src=os.path.abspath(argv[0]); dst=os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in bpy.context.scene.objects:
    if o.type=='MESH':
        me=o.data
        sm=sum(1 for p in me.polygons if p.use_smooth)
        print('OBJ', o.name, 'verts', len(me.vertices), 'polys', len(me.polygons), 'smooth', sm, 'custom_normals', me.has_custom_normals, 'mats', [m.name for m in me.materials], 'loc', tuple(round(v,4) for v in o.location), 'rot', tuple(round(v,4) for v in o.rotation_quaternion), 'scale', tuple(round(v,4) for v in o.scale))
bpy.ops.object.select_all(action='SELECT')
t=time.time()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
print('EXPORTED', dst, os.path.getsize(dst), 'in %.2fs'%(time.time()-t))
