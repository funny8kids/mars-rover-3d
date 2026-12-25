import bpy, sys, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
print('blender', bpy.app.version_string)
for name in ('edge_light.001','grid.004','panel.001','pylon','grid'):
    o = bpy.data.objects[name]
    me = o.data
    print('OBJ', name, 'verts', len(me.vertices), 'polys', len(me.polygons), 'loops', len(me.loops))
    print('   attrs', [a.name for a in me.attributes])
    print('   has_custom_normals', getattr(me, 'has_custom_normals', 'NA'))
    print('   polygons.use_smooth count', sum(1 for p in me.polygons if p.use_smooth), '/', len(me.polygons))
    print('   corner_normals?', hasattr(me, 'corner_normals'), 'normals_split_custom_set?', hasattr(me, 'normals_split_custom_set'))
    try:
        cn = me.corner_normals
        print('   corner_normals len', len(cn), 'sample', tuple(round(x,3) for x in cn[0].vector))
    except Exception as e:
        print('   corner_normals err', e)
    # compare corner normals with geometric loop normals
    me.calc_loop_triangles()
    # sample first polygon
    p = me.polygons[0]
    print('   poly0 normal', tuple(round(x,3) for x in p.normal), 'verts', list(p.vertices), 'loop_start', p.loop_start, 'loop_total', p.loop_total)
    try:
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            print('     loop', li, 'v', me.loops[li].vertex_index, 'n', tuple(round(x,3) for x in me.corner_normals[li].vector))
    except Exception as e:
        print('   loop n err', e)
