import bpy, sys, os, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for name in ('warn','conduit'):
    o=bpy.data.objects[name]; me=o.data; me.calc_loop_triangles(); uv=me.uv_layers.active.data
    n=0
    for lt in me.loop_triangles:
        p=[uv[l].uv for l in lt.loops]
        a=abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1]) - (p[2][0]-p[0][0])*(p[1][1]-p[0][1]))*0.5
        if a<1e-12:
            n+=1
            if n<=6:
                co=[tuple(round(c,4) for c in me.vertices[v].co) for v in lt.vertices]
                print(name, 'uvarea', a, 'uv', [tuple(round(x,4) for x in q) for q in p], 'co', co)
