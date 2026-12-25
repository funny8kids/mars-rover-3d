import bpy, bmesh, sys, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
for name in sys.argv[sys.argv.index('--')+2:]:
    o=bpy.data.objects[name]
    me=o.data; mw=o.matrix_world; inv=mw.inverted()
    print('OBJ', name, 'local aabb', [round(min(v.co[k] for v in me.vertices),4) for k in range(3)], [round(max(v.co[k] for v in me.vertices),4) for k in range(3)])
    bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    visited=set(); comps=[]
    for f in bm.faces:
        if f.index in visited: continue
        st=[f]; visited.add(f.index); fs=[]
        while st:
            c=st.pop(); fs.append(c)
            for e in c.edges:
                for nf in e.link_faces:
                    if nf.index not in visited: visited.add(nf.index); st.append(nf)
        vs=set(v for c in fs for v in c.verts)
        lmin=[min((inv@v.co)[k] for v in vs) for k in range(3)]
        lmax=[max((inv@v.co)[k] for v in vs) for k in range(3)]
        wmin=[min(v.co[k] for v in vs) for k in range(3)]
        wmax=[max(v.co[k] for v in vs) for k in range(3)]
        comps.append((len(fs), [round(x,4) for x in lmin],[round(x,4) for x in lmax],[round(x,3) for x in wmin],[round(x,3) for x in wmax]))
    comps.sort(key=lambda c:-c[0])
    for c in comps:
        print('   faces=%3d local %s..%s world %s..%s' % (c[0], c[1], c[2], c[3], c[4]))
    bm.free()
