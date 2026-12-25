import bpy, sys
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
OFF=Vector((0.640,0.512,1.609))
# vertices with y_b < -1.25 and z_b in [1.2,2.6]
pts=[]
for v in me.vertices:
    q=mw @ v.co - OFF
    if q.y < -1.25 and 1.15 < q.z < 2.65:
        pts.append((round(q.x,3),round(q.y,3),round(q.z,3)))
xs=sorted(set((x,y,z) for x,y,z in pts if x>0.8))
print('verts x>0.8, y<-1.25, z 1.15..2.65 count', len(xs))
for t in xs[:80]: print('  ',t)
# faces in region y_b<-1.35, x_b>0.82, z 2.0..2.3
print('--- faces with center in x>0.82, y<-1.35, z 2.0..2.3 ---')
seen=set()
for poly in me.polygons:
    vs=[mw @ me.vertices[vi].co - OFF for vi in poly.vertices]
    c=sum(vs,vs[0]*0)/len(vs)
    if c.x>0.82 and c.y<-1.35 and 2.0<c.z<2.3:
        key=(me.materials[poly.material_index].name, tuple(round(x,2) for x in c))
        print('  mat',me.materials[poly.material_index].name,'cen',tuple(round(x,3) for x in c))
