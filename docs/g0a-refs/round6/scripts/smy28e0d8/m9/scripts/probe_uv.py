import bpy, sys, os, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    me=o.data; me.calc_loop_triangles()
    if not me.uv_layers: continue
    uv=me.uv_layers.active.data
    bad=0; tot=0
    for lt in me.loop_triangles:
        tot+=1
        p=[uv[l].uv for l in lt.loops]
        a=abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1]) - (p[2][0]-p[0][0])*(p[1][1]-p[0][1]))*0.5
        if a<1e-12: bad+=1
    if bad: print('UVBAD', o.name, bad, 'of', tot)
