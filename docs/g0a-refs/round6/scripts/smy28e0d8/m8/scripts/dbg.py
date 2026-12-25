import bpy, bmesh, sys, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    raw = collections.Counter()
    for f in bm.faces:
        vs=[v.index for v in f.verts]
        for i in range(len(vs)):
            a,b=vs[i],vs[(i+1)%len(vs)]
            raw[(min(a,b),max(a,b))]+=1
    # quantized weld
    W={}; rep=[]
    for v in bm.verts:
        p = o.matrix_world @ v.co
        k=(round(p.x*1e5),round(p.y*1e5),round(p.z*1e5))
        rep.append(W.setdefault(k,len(W)))
    q = collections.Counter()
    for f in bm.faces:
        vs=[rep[v.index] for v in f.verts]
        for i in range(len(vs)):
            a,b=vs[i],vs[(i+1)%len(vs)]
            if a!=b: q[(min(a,b),max(a,b))]+=1
    print('DBG', o.name, 'tris', len(bm.faces), 'raw boundary', sum(1 for c in raw.values() if c==1), 'welded boundary', sum(1 for c in q.values() if c==1), 'welded nonman', sum(1 for c in q.values() if c>2), 'nv', len(bm.verts), 'welded', len(W), 'has_custom_normals', me.has_custom_normals)
    bm.free()
