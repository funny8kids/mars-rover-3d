import bpy, sys, os, math
from mathutils import Vector
from collections import defaultdict
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
o=bpy.data.objects['pad.001']; me=o.data; mw=o.matrix_world
nm=mw.inverted().transposed().to_3x3()
grp=defaultdict(lambda:[0,0.0,1e9,-1e9])
for p in me.polygons:
    n=(nm@p.normal).normalized()
    if abs(n.z)<0.9: continue
    vs=[mw@me.vertices[i].co for i in p.vertices]
    z=round(sum(v.z for v in vs)/len(vs),4)
    a=p.area if False else 0.0
    # world area approx via polygon
    import mathutils
    ws=[mw@me.vertices[i].co for i in p.vertices]
    area=0.0
    for i in range(1,len(ws)-1):
        area += ((ws[i]-ws[0]).cross(ws[i+1]-ws[0])).length*0.5
    rs=[math.hypot(v.x,v.y) for v in ws]
    k=(z, 1 if n.z>0 else -1)
    g=grp[k]; g[0]+=1; g[1]+=area; g[2]=min(g[2],min(rs)); g[3]=max(g[3],max(rs))
for k in sorted(grp):
    if k[0]>2.3:
        g=grp[k]
        print('z=%7.4f nz=%+d nfaces=%3d area=%8.4f r=[%.2f..%.2f]'%(k[0],k[1],g[0],g[1],g[2],g[3]))
