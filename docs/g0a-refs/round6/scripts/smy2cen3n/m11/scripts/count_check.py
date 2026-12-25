import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
for o in bpy.data.objects:
    if o.type=='MESH':
        me=o.data; me.calc_loop_triangles()
        print('OBJ', o.name, 'verts', len(me.vertices), 'edges', len(me.edges), 'polys', len(me.polygons), 'looptris', len(me.loop_triangles), 'ngons', sum(1 for p in me.polygons if len(p.vertices)!=3), 'maxnv', max(len(p.vertices) for p in me.polygons))
