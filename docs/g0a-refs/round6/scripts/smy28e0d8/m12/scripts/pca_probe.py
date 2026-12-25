import bpy, bmesh, sys, os, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
path = os.path.abspath(argv[0]); names = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if names and o.name not in names: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bm.faces.ensure_lookup_table()
    seen=set()
    for f in bm.faces:
        if f.index in seen: continue
        stack=[f]; seen.add(f.index); fs=[]
        while stack:
            cur=stack.pop(); fs.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen: seen.add(nf.index); stack.append(nf)
        vs={v for x in fs for v in x.verts}
        P=np.array([v.co[:] for v in vs])
        c=P.mean(0); u,s,vt=np.linalg.svd(P-c, full_matrices=False)
        ax=vt[0]
        if ax[2]<0: ax=-ax
        print('PCA %-12s t=%4d ctr=%s ax=%s sv=%s bb=%s' % (o.name, sum(len(x.verts)-2 for x in fs), c.round(3), ax.round(3), s.round(3), [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]))
    bm.free()
