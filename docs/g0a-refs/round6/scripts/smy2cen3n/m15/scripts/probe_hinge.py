import bpy, bmesh, sys, math
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
OFF=Vector((0.640,0.512,1.609))
# hinge expected center blender: (0.95+0.640, -1.4413+0.512, 2.14+1.609) = (1.59, -0.9293, 3.749)
C=Vector((1.59,-0.9293,3.749))
# list faces whose centroid within 0.16 of C, grouped by material and bbox
near={}
for poly in me.polygons:
    vs=[mw @ me.vertices[vi].co for vi in poly.vertices]
    c=sum(vs,vs[0]*0)/len(vs)
    if (c-C).length<0.20:
        mn=me.materials[poly.material_index].name
        near.setdefault(mn,[0,1e9,-1e9])
        near[mn][0]+=1
        for v in vs:
            for k in range(3): pass
        break
# instead: find hull vertices nearest the point in the -y direction around x=0.95,z=2.14 builder
# scan all vertices for y_b<-1.0 at z_b in [2.0,2.3]
cand=[]
for v in me.vertices:
    q=mw @ v.co - OFF
    if 2.0<q.z<2.3 and q.y<-1.0:
        cand.append((round(q.x,3),round(q.y,3),round(q.z,3)))
xs=sorted(set((x,y,z) for x,y,z in cand if 0.7<x<1.2))
print('hull verts near x 0.7..1.2, y<-1, z 2..2.3:')
for t in xs[:60]: print('  ',t)
print('count', len(xs))
# distances from hinge component to other faces: use bmesh welded BVH
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.363*2e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
# find component near C
seed=None
for f in bm.faces:
    if (f.calc_center_median()-C).length<0.05: seed=f; break
seen={seed.index}; stack=[seed]; comp=[]
while stack:
    cur=stack.pop(); comp.append(cur)
    for e in cur.edges:
        for nf in e.link_faces:
            if nf.index not in seen: seen.add(nf.index); stack.append(nf)
print('seeded comp tris', sum(len(f.verts)-2 for f in comp), 'bbox', end=' ')
mn=[1e9]*3; mx=[-1e9]*3; mats={}
for f in comp:
    mats[me.materials[f.material_index].name]=mats.get(me.materials[f.material_index].name,0)+1
    for v in f.verts:
        for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
print([round(x,3) for x in mn],[round(x,3) for x in mx], mats)
# distances to nearest other-component face centroid/vertices
from mathutils.bvhtree import BVHTree
otherv=[]; otherp=[]
incomp=set(f.index for f in comp)
for f in bm.faces:
    if f.index in incomp: continue
    k=len(otherv); otherv.extend([v.co.copy() for v in f.verts]); otherp.append(tuple(range(k,k+len(f.verts))))
bvh=BVHTree.FromPolygons(otherv, otherp)
best=1e9; bp=None
for f in comp:
    for v in f.verts:
        loc,n,idx,d=bvh.find_nearest(v.co)
        if d is not None and d<best: best=d; bp=(tuple(round(c,3) for c in v.co), tuple(round(c,3) for c in loc), round(d,4))
print('nearest other-component surface to hinge comp vertices:', best, bp)
