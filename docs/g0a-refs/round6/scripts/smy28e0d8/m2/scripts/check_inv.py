import bpy, bmesh, sys, os, math
args=sys.argv[sys.argv.index("--")+1:]
for glb in args:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    tot_closed=0; tot_inv=0; neg_samples=[]; pos=0
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(1e-5, 2e-5*5))
        bm.faces.ensure_lookup_table(); bm.faces.index_update()
        bm.edges.ensure_lookup_table()
        visited=set()
        for f in bm.faces:
            if f.index in visited: continue
            stack=[f]; cf=[]; visited.add(f.index); closed=True
            while stack:
                cur=stack.pop(); cf.append(cur)
                for e in cur.edges:
                    if len(e.link_faces)!=2: closed=False
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index); stack.append(nf)
            if closed and len(cf)>=4:
                tot_closed+=1
                vol=0.0
                for c in cf:
                    vs=[v.co for v in c.verts]
                    for i in range(1,len(vs)-1): vol+=vs[0].dot(vs[i].cross(vs[i+1]))/6.0
                if vol<0:
                    tot_inv+=1
                    if len(neg_samples)<5:
                        neg_samples.append((o.name,len(cf),round(vol,5),[round(sum(v.co[k] for f2 in cf for v in f2.verts)/(3*len(cf)),3) for k in range(3)]))
                else:
                    pos+=1
        bm.free()
    print("INVCHECK", os.path.basename(os.path.dirname(os.path.dirname(glb))), os.path.basename(glb), "closed=",tot_closed,"pos=",pos,"neg=",tot_inv, "samples=",neg_samples[:4], flush=True)
