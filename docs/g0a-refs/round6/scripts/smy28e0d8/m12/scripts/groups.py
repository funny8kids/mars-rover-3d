import bpy, bmesh, sys, os
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
path = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
comps=[]
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bm.faces.ensure_lookup_table(); seen=set()
    for f in bm.faces:
        if f.index in seen: continue
        st=[f]; seen.add(f.index); fs=[]
        while st:
            c=st.pop(); fs.append(c)
            for e in c.edges:
                for nf in e.link_faces:
                    if nf.index not in seen: seen.add(nf.index); st.append(nf)
        vs={v for x in fs for v in x.verts}
        wv=[v.co.copy() for v in vs]
        # need index map
        vlist=list(vs); vid={v:i for i,v in enumerate(vlist)}
        polys=[[vid[v] for v in x.verts] for x in fs]
        xs=[v.co.x for v in vlist]; ys=[v.co.y for v in vlist]; zs=[v.co.z for v in vlist]
        bvh=BVHTree.FromPolygons(wv, polys, all_triangles=False, epsilon=0.0)
        comps.append(dict(obj=o.name, tris=sum(len(x.verts)-2 for x in fs), area=sum(x.calc_area() for x in fs),
                          bb=(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)), wv=wv, bvh=bvh))
    bm.free()
n=len(comps); par=list(range(n))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for i in range(n):
    for j in range(i+1,n):
        a,b=comps[i]['bb'],comps[j]['bb']
        if a[1]+0.003<b[0] or b[1]+0.003<a[0] or a[3]+0.003<b[2] or b[3]+0.003<a[2] or a[5]+0.003<b[4] or b[5]+0.003<a[4]: continue
        hit=False
        if comps[i]['bvh'].overlap(comps[j]['bvh']): hit=True
        else:
            for v in comps[i]['wv'][::max(1,len(comps[i]['wv'])//16)]:
                nr=comps[j]['bvh'].find_nearest(v, 0.002)
                if nr and nr[3] is not None and nr[3]<=0.002: hit=True; break
        if hit:
            ra,rb=find(i),find(j)
            if ra!=rb: par[ra]=rb
groups={}
for i in range(n): groups.setdefault(find(i),[]).append(i)
print('GROUPS', len(groups), 'comps', n)
for r,ids in sorted(groups.items(), key=lambda kv:-sum(comps[i]['tris'] for i in kv[1])):
    bb=[min(comps[i]['bb'][0] for i in ids), max(comps[i]['bb'][1] for i in ids), min(comps[i]['bb'][2] for i in ids), max(comps[i]['bb'][3] for i in ids), min(comps[i]['bb'][4] for i in ids), max(comps[i]['bb'][5] for i in ids)]
    print('GROUP tris=%d members=%d bb=%s' % (sum(comps[i]['tris'] for i in ids), len(ids), [round(v,3) for v in bb]))
    if len(ids) <= 30:
        for i in ids:
            print('    M t=%d a=%.4f bb=%s' % (comps[i]['tris'], comps[i]['area'], [round(v,3) for v in comps[i]['bb']]))
