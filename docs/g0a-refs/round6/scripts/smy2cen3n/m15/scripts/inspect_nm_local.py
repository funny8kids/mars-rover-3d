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
C=Vector((0.6396,0.5124,3.6292))
R=0.10
nearfaces=[f for f in bm.faces if all((v.co-C).length<R for v in f.verts)]
print('faces fully within R:', len(nearfaces))
# build connectivity among near faces only; print components
fn={f.index:f for f in nearfaces}
seen=set()
for f in nearfaces:
    if f.index in seen: continue
    stack=[f]; seen.add(f.index); comp=[]
    while stack:
        cur=stack.pop(); comp.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index in fn and nf.index not in seen:
                    seen.add(nf.index); stack.append(nf)
    print('--- near comp', len(comp), 'faces, tris', sum(len(x.verts)-2 for x in comp))
    for x in sorted(comp, key=lambda x:x.index):
        print('   f', x.index, 'mat', me.materials[x.material_index].name, 'n', tuple(round(c,2) for c in x.normal),
              'v', [tuple(round(c,4) for c in v.co) for v in x.verts])
print('--- NM edges ---')
for e in bm.edges:
    if len(e.link_faces)>2:
        print('NM', e.index, [tuple(round(c,4) for c in v.co) for v in e.verts], 'faces', [f.index for f in e.link_faces])
        for f in e.link_faces:
            print('   f', f.index, 'n', tuple(round(c,2) for c in f.normal), [tuple(round(c,4) for c in v.co) for v in f.verts])
# vertex degree distribution around the center: find vertices with |v-C|<0.06 and count linked faces
print('--- vertices near center ---')
for v in bm.verts:
    if (v.co-C).length < 0.065:
        print(' v', v.index, tuple(round(c,4) for c in v.co), 'rel', tuple(round(c,4) for c in (v.co-C)), 'faces', len(v.link_faces), 'edges', len(v.link_edges))
