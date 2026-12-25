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
nm=set()
for e in bm.edges:
    if len(e.link_faces)>2: nm.update(e.link_faces)
seed=next(iter(nm)); seen={seed.index}; stack=[seed]; comp=[]
while stack:
    cur=stack.pop(); comp.append(cur)
    for e in cur.edges:
        for nf in e.link_faces:
            if nf.index not in seen: seen.add(nf.index); stack.append(nf)
print('comp tris', sum(len(f.verts)-2 for f in comp), 'faces', len(comp))
OFF=Vector((0.640,0.512,1.609))
# clusters by normal rounded
from collections import defaultdict
cl=defaultdict(list)
for f in comp:
    n=f.normal.copy()
    key=(round(n.x,2),round(n.y,2),round(n.z,2))
    cl[key].append(f)
print('normal clusters:')
for k,v in sorted(cl.items(), key=lambda kv:-len(kv[1])):
    pts=[v.co-OFF for f in v for v in f.verts]
    mn=[round(min(p[i] for p in pts),3) for i in range(3)]
    mx=[round(max(p[i] for p in pts),3) for i in range(3)]
    print(' n',k,'faces',len(v),'tris',sum(len(f.verts)-2 for f in v),'bbox_builder',mn,mx, 'mats', sorted(set(me.materials[f.material_index].name for f in v)))
# vertex count
vs=set(v for f in comp for v in f.verts)
print('verts', len(vs))
# list boundary? no
# find which faces are "tube walls" outside radius 0.06 from center
C=Vector((0.640,0.512,3.6292))
far=[f for f in comp if any((v.co-C).length>0.06 for v in f.verts)]
print('faces touching beyond r=0.06:', len(far))
for f in far[:20]:
    print('  f',f.index,'mat',me.materials[f.material_index].name,'n',tuple(round(c,2) for c in f.normal),'cen',tuple(round(c,3) for c in (f.calc_center_median()-OFF)),'area',round(f.calc_area(),5))
