import bpy,bmesh,math,sys
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.geometry import closest_point_on_tri
path=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
gverts=[]; gtris=[]; all_comps=[]
for o in sorted([x for x in bpy.data.objects if x.type=='MESH'], key=lambda o:o.name):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bm.verts.index_update(); bm.edges.index_update(); bm.faces.index_update(); bm.normal_update()
    nv=len(bm.verts)
    parent=list(range(nv))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:
            if ra<rb: parent[rb]=ra
            else: parent[ra]=rb
    for e in bm.edges:
        union(e.verts[0].index,e.verts[1].index)
    base=len(gverts)
    vco=[v.co.copy() for v in bm.verts]
    comps={}
    for vi in range(nv):
        r=find(vi); st=comps.setdefault(r,{'gids':[],'min':[1e9]*3,'max':[-1e9]*3,'tris':0})
        st['gids'].append(base+vi)
        for k in range(3):
            st['min'][k]=min(st['min'][k],vco[vi][k]); st['max'][k]=max(st['max'][k],vco[vi][k])
    root_uid={}
    for r,st in comps.items():
        st['uid']=len(all_comps); root_uid[r]=st['uid']
        st['object']=o.name
        all_comps.append(st)
    for f in bm.faces:
        cu=root_uid.get(find(f.verts[0].index),-1)
        fv=f.verts; i0=base+fv[0].index
        for i in range(1,len(fv)-1):
            gtris.append((i0, base+fv[i].index, base+fv[i+1].index, o.name, cu))
            comps[find(fv[0].index)]['tris']+=1
    for c in vco: gverts.append((c[0],c[1],c[2]))
    bm.free()
print('total comps',len(all_comps),'verts',len(gverts),'tris',len(gtris))
gvert_tris=[[] for _ in range(len(gverts))]
for ti,tr in enumerate(gtris):
    for vv in tr[:3]:
        if len(gvert_tris[vv])<48: gvert_tris[vv].append(ti)
# find comp near target
tgt=Vector((-2.842,3.655,87.54))
cand=[]
for rec in all_comps:
    ctr=[(rec['min'][k]+rec['max'][k])/2 for k in range(3)]
    d=sum((ctr[k]-tgt[k])**2 for k in range(3))
    cand.append((d,rec,ctr))
cand.sort(key=lambda t:t[0])
d,rec,ctr=cand[0]
print('target comp',rec['object'],'uid',rec['uid'],'tris',rec['tris'],'center',ctr,'gids',len(rec['gids']))
kd=KDTree(len(gverts))
for gi,c in enumerate(gverts): kd.insert(c,gi)
kd.balance()
uid=rec['uid']; gids=rec['gids']
vcomp={}
for r in all_comps:
    for g in r['gids']: vcomp[g]=r['uid']
step=max(1,len(gids)//64); sample=gids[::step][:64]
vv=[]
for gi in sample:
    c=gverts[gi]
    for (_co,hidx,hd) in kd.find_n(c, 32):
        if vcomp[hidx]!=uid:
            vv.append((hd,gi,hidx)); break
    else:
        for (_co,hidx,hd) in kd.find_n(c, min(len(gverts), len(gids)+16)):
            if vcomp[hidx]!=uid:
                vv.append((hd,gi,hidx)); break
vv.sort()
print('vv top', [(round(a,4),b,c) for a,b,c in vv[:5]])
best=vv[0][0]
for (d0,gi,qgid) in vv[:4]:
    p=Vector(gverts[gi]); c=gverts[gi]
    hits=kd.find_n(c, max(min(48,len(gverts)), min(len(gverts), len(gids)+8)))
    qgids=[qgid]
    for (_co,hidx,hd) in hits:
        if vcomp[hidx]!=uid and hidx not in qgids: qgids.append(hidx)
        if len(qgids)>=4: break
    print('sample', gi, 'd0', round(d0,4), 'qgids', qgids, 'tris of q0', len(gvert_tris[qgids[0]]))
    for qg in qgids:
        for ti in gvert_tris[qg][:12]:
            tr=gtris[ti]
            if tr[4]==uid: continue
            cp=closest_point_on_tri(p, Vector(gverts[tr[0]]), Vector(gverts[tr[1]]), Vector(gverts[tr[2]]))
            dd=(cp-p).length
            if dd<best: best=dd
    print('  best now', best)
print('FINAL', best)
