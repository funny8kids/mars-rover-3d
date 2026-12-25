import bpy, sys, os, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    me=o.data; me.calc_loop_triangles(); mw=o.matrix_world
    co=np.array([tuple(mw@v.co) for v in me.vertices])
    areas=[]
    for lt in me.loop_triangles:
        a,b,c=[co[i] for i in lt.vertices]
        areas.append(np.linalg.norm(np.cross(b-a,c-a))*0.5)
    areas=np.array(areas)
    if (areas<1e-7).any() or len(areas)<60:
        print('%-14s tris %3d minarea %.3e tiny<1e-8: %d <1e-10: %d <1e-12: %d' % (o.name, len(areas), areas.min(), (areas<1e-8).sum(), (areas<1e-10).sum(), (areas<1e-12).sum()))
