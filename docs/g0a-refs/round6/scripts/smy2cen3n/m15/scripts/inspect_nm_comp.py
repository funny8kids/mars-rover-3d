import bpy, bmesh, sys, math
from mathutils import Vector
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
bpy.context.view_layer.update()
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.363*2e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
nm_faces=set()
for e in bm.edges:
    if len(e.link_faces)>2:
        for f in e.link_faces: nm_faces.add(f)
print('NM faces', sorted(f.index for f in nm_faces))
# component of first nm face
visited=set(); comp=[]
seed=next(iter(nm_faces))
stack=[seed]; visited.add(seed.index)
while stack:
    cur=stack.pop(); comp.append(cur)
    for e in cur.edges:
        for nf in e.link_faces:
            if nf.index not in visited:
                visited.add(nf.index); stack.append(nf)
mn=[1e9]*3; mx=[-1e9]*3; mats={}; area=0
for f in comp:
    area+=f.calc_area()
    mats[me.materials[f.material_index].name]=mats.get(me.materials[f.material_index].name,0)+1
    for v in f.verts:
        for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
print('component faces', len(comp), 'tris', sum(len(f.verts)-2 for f in comp), 'area', round(area,5), 'bbox', [round(v,4) for v in mn], [round(v,4) for v in mx], 'mats', mats)
# all separate components that intersect the NM region sphere
c = Vector((sum(mn[i]+mx[i] for i in range(3))/6 for i in range(3)))
print('center', [round(v,4) for v in c])
# print all faces within 0.15 of center and their components/bboxes
near=set()
for f in bm.faces:
    fc=f.calc_center_median()
    if (fc-c).length < 0.25:
        near.add(f.index)
print('faces near center', len(near))
# components near center
seen=set(); cid=0
for f in bm.faces:
    if f.index in seen: continue
    stack=[f]; seen.add(f.index); ff=[]
    while stack:
        cur=stack.pop(); ff.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in seen:
                    seen.add(nf.index); stack.append(nf)
    if any(x.index in near for x in ff):
        mn=[1e9]*3; mx=[-1e9]*3; mats={}
        for g in ff:
            mats[me.materials[g.material_index].name]=mats.get(me.materials[g.material_index].name,0)+1
            for v in g.verts:
                for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
        print('near comp', cid, 'tris', sum(len(g.verts)-2 for g in ff), 'bbox', [round(v,4) for v in mn], [round(v,4) for v in mx], 'mats', mats)
    cid+=1
# print faces of nm component near the NM edges
print('--- all faces of NM comp with z in 1.9..2.1 relative bbox ---')
for f in comp:
    vs=[v.co.copy() for v in f.verts]
    cen=sum(vs, Vector())/len(vs)
    if 3.55 < cen.z < 3.70 and abs(cen.x-0.64)<0.15 and abs(cen.y-0.512)<0.15:
        print(' f', f.index, me.materials[f.material_index].name, 'area', round(f.calc_area(),6), 'n', tuple(round(x,2) for x in f.normal), 'verts', [tuple(round(x,4) for x in v) for v in vs])
