import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
bpy.context.view_layer.update()
objs=[o for o in bpy.data.objects if o.type=='MESH']
print('MESHES', [(o.name, len(o.data.vertices), len(o.data.polygons)) for o in objs])
o=objs[0]
me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
# size from vertex bbox
xs=[v.co for v in bm.verts]
mn=[min(v[i] for v in xs) for i in range(3)]; mx=[max(v[i] for v in xs) for i in range(3)]
size=max(mx[i]-mn[i] for i in range(3))
print('vertex bbox', [round(v,5) for v in mn], [round(v,5) for v in mx], 'size', round(size,5))
weld=max(1e-5, size*2e-5)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
print('after weld verts', len(bm.verts), 'edges', len(bm.edges), 'faces', len(bm.faces), 'weld', weld)
print('--- nonmanifold edges ---')
for e in bm.edges:
    if len(e.link_faces) > 2:
        print('NM edge idx', e.index, 'faces', len(e.link_faces), 'verts', [tuple(round(c,5) for c in v.co) for v in e.verts], 'len', round(e.calc_length(),5))
        for f in e.link_faces:
            print('   face', f.index, 'mat', me.materials[f.material_index].name if f.material_index < len(me.materials) else f.material_index,
                  'area', round(f.calc_area(),6), 'normal', tuple(round(c,3) for c in f.normal),
                  'verts', [tuple(round(c,4) for c in v.co) for v in f.verts])
print('--- boundary edges ---')
cnt=0
for e in bm.edges:
    if len(e.link_faces)==1:
        cnt+=1
        if cnt<10: print('  BND', e.index, [tuple(round(c,4) for c in v.co) for v in e.verts])
print('bnd count', cnt)
# find faces adjacent to each NM edge and other faces sharing same vertices / overlapping
print('--- faces around NM edges (all faces touching either endpoint) ---')
nm_verts=set()
for e in bm.edges:
    if len(e.link_faces)>2:
        nm_verts.update(e.verts)
for f in bm.faces:
    if any(v in nm_verts for v in f.verts) and len(f.verts)>=3:
        # only print small local faces
        pass
# duplicate face check on welded mesh
from collections import defaultdict
d=defaultdict(list)
for f in bm.faces:
    key=tuple(sorted((round(v.co.x,4),round(v.co.y,4),round(v.co.z,4)) for v in f.verts))
    d[key].append(f.index)
print('duplicate face groups (welded, 4dp):', sum(1 for k,v in d.items() if len(v)>1))
# connected components stats
visited=set(); comps=[]
for f in bm.faces:
    if f.index in visited: continue
    stack=[f]; visited.add(f.index); faces=[]
    while stack:
        cur=stack.pop(); faces.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); stack.append(nf)
    comps.append(faces)
print('components:', len(comps))
mats_by_name={i:m.name for i,m in enumerate(me.materials)}
floating_report=[]
# BVH over all faces for gap
allv=[]; allp=[]
for f in bm.faces:
    k=len(allv); allv.extend([v.co.copy() for v in f.verts]); allp.append(tuple(range(k,k+len(f.verts))))
# use triangulated? BVHTree.FromPolygons accepts polygons; use loops list
bvh=BVHTree.FromPolygons(allv, allp)
search_r=max(0.02, size*0.012)
for ci,faces in enumerate(comps):
    mn=[1e9]*3; mx=[-1e9]*3; area=0.0; mats=defaultdict(int); tris=0
    for f in faces:
        tris += len(f.verts)-2
        area += f.calc_area()
        mats[mats_by_name.get(f.material_index,str(f.material_index))]+=1
        for v in f.verts:
            for k in range(3):
                mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
    if tris>=12:
        floating_report.append(dict(ci=ci,tris=tris,area=round(area,5),min=[round(x,4) for x in mn],max=[round(x,4) for x in mx],mats=dict(mats)))
# compute gaps for candidates: only components with >=12 tris and not huge
# map face index -> comp
fcomp={}
for ci,faces in enumerate(comps):
    for f in faces: fcomp[f.index]=ci
print('--- small/mid components (<=400 tris) sorted by tri count ---')
for r in sorted([x for x in floating_report if x['tris']<=400], key=lambda x:(-x['tris'], x['min'][2])):
    print(r)
