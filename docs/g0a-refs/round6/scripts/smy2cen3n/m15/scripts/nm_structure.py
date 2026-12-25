import bpy, bmesh, sys
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.363*2e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
nmedges=[e for e in bm.edges if len(e.link_faces)>2]
nm_faces=set(f for e in nmedges for f in e.link_faces)
seed=next(iter(nm_faces))
# full component
seen={seed.index}; stack=[seed]; comp=[]
while stack:
    cur=stack.pop(); comp.append(cur)
    for e in cur.edges:
        if len(e.link_faces)>2: continue   # cut NM edges
        for nf in e.link_faces:
            if nf.index not in seen: seen.add(nf.index); stack.append(nf)
print('after cutting NM edges, subcomponents inside 88-tri comp:')
# repeat global to find all components with cut edges? just find all subcomponents in comp
visited=set(); subs=[]
for f in comp:
    if f.index in visited: continue
    stack=[f]; visited.add(f.index); sub=[]
    while stack:
        cur=stack.pop(); sub.append(cur)
        for e in cur.edges:
            if len(e.link_faces)>2: continue
            for nf in e.link_faces:
                if nf.index not in visited: visited.add(nf.index); stack.append(nf)
    subs.append(sub)
for i,sub in enumerate(subs):
    # edges within sub
    from collections import Counter
    ec=Counter()
    vs=set()
    for f in sub:
        for e in f.edges: ec[e.index]+=1
        for v in f.verts: vs.add(v)
    bnd=sum(1 for k,c in ec.items() if c==1)
    multi=sum(1 for k,c in ec.items() if c>2)
    mn=[1e9]*3; mx=[-1e9]*3
    for v in vs:
        for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
    print(' sub',i,'faces',len(sub),'tris',sum(len(f.verts)-2 for f in sub),'verts',len(vs),'edges',len(ec),'bnd',bnd,'multi',multi,'bbox',[round(x,3) for x in mn],[round(x,3) for x in mx])
# print which subcomp uses shared NM edge endpoints
for ei,e in enumerate(nmedges):
    print('NMedge',ei,[tuple(round(c,4) for c in v.co) for v in e.verts], 'verts ids', [v.index for v in e.verts], 'faces',[f.index for f in e.link_faces])
# map each face to sub index
fsub={f.index:i for i,sub in enumerate(subs) for f in sub}
for ei,e in enumerate(nmedges):
    print(' NM edge',ei,'faces sub:',[(f.index,fsub.get(f.index)) for f in e.link_faces])
