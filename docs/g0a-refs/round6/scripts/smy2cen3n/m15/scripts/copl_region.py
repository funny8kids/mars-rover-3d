import bpy, sys, math
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
OFF=Vector((0.640,0.512,1.609))
def is_near_face(n, target, tol=0.03):
    return (Vector(n)-Vector(target)).length < tol
# collect all polygons with normal ~ (0.71,-0.71,0) and z_b 2.33..2.39
sel=[]
for poly in me.polygons:
    n=poly.normal
    if abs(n.x-0.7071)<0.02 and abs(n.y+0.7071)<0.02 and abs(n.z)<0.02:
        vs=[mw @ me.vertices[vi].co - OFF for vi in poly.vertices]
        zmin=min(v.z for v in vs); zmax=max(v.z for v in vs)
        if 2.30<zmin and zmax<2.42:
            sel.append((poly.index, poly.material_index, vs))
print('selected faces', len(sel))
mats={}
for fi,mi,vs in sel:
    mn=me.materials[mi].name; mats[mn]=mats.get(mn,0)+1
print('mats', mats)
# radius / tangential extent
rs=[]; ts=[]; zs=[]
for fi,mi,vs in sel:
    for v in vs:
        # face normal is (0.707,-0.707): radial outward direction here is (-0.707,0.707)
        r = -(-0.7071*v.x + 0.7071*v.y) # projection along outward radial (-0.707,0.707)
        t = 0.7071*v.x + 0.7071*v.y
        rs.append(r); ts.append(t); zs.append(v.z)
print('proj radial', round(min(rs),3), round(max(rs),3), 'tangential', round(min(ts),3), round(max(ts),3), 'z', round(min(zs),3), round(max(zs),3))
# count faces by vertex count / area
areas=[round(poly.area,5) for poly in me.polygons if poly.index in [s[0] for s in sel]]
print('areas min/max', min(areas), max(areas), 'total', round(sum(areas),4))
# any faces at same location with opposite normal?
opp=[]
for poly in me.polygons:
    n=poly.normal
    if abs(n.x+0.7071)<0.05 and abs(n.y-0.7071)<0.05 and abs(n.z)<0.05:
        vs=[mw @ me.vertices[vi].co - OFF for vi in poly.vertices]
        zmin=min(v.z for v in vs); zmax=max(v.z for v in vs)
        if 2.30<zmin and zmax<2.42: opp.append(poly.index)
print('opposite-normal faces in same region:', len(opp))
