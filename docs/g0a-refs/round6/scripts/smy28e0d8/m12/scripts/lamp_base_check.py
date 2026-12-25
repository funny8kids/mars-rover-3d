import bpy, sys, os, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mw = o.matrix_world
    P = np.array([(mw @ v.co)[:] for v in o.data.vertices])
    low = P[P[:, 2] < 0.25]
    print('LAMP_BASE_DRUM min', low.min(0).round(4), 'max', low.max(0).round(4),
          'w', round(low[:,0].max()-low[:,0].min(),4), 'd', round(low[:,1].max()-low[:,1].min(),4),
          'cx', round((low[:,0].max()+low[:,0].min())/2,4))
    # light_warm lens bbox
    lw = [i for i, m in enumerate(o.data.materials) if m.name == 'light_warm']
    vs = set()
    for p in o.data.polygons:
        if p.material_index in lw: vs.update(p.vertices)
    Q = P[sorted(vs)]
    print('LIGHT_WARM bbox min', Q.min(0).round(4), 'max', Q.max(0).round(4))
