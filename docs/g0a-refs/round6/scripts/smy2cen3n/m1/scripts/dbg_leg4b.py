import bpy, bmesh, sys, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects['lox_0_leg_4']
me = o.data
MW = np.array(o.matrix_world)
print('matrix_world det', np.linalg.det(MW[:3,:3]))
print('loc', list(o.location), 'rot', list(o.rotation_euler), 'scale', list(o.scale))
print('parent', o.parent.name if o.parent else None, list(o.parent.location) if o.parent else None, list(o.parent.rotation_euler) if o.parent else None)
print('matrix_world\n', np.round(MW,4))
# bmesh welded like audit
bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0016)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
visited=set(); comps=[]
for f in bm.faces:
    if f.index in visited: continue
    st=[f]; visited.add(f.index); cf=[]
    while st:
        cur=st.pop(); cf.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); st.append(nf)
    comps.append(cf)
for ci, cf in enumerate(sorted(comps, key=lambda c: -len(c))):
    vol = 0.0
    for fc in cf:
        vs=[v.co for v in fc.verts]
        for i in range(1, len(vs)-1):
            vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
    P = np.array([list(v.co) for fc in cf for v in fc.verts])
    print('BMESH comp%d faces=%d vol=%.6f bbox=%s..%s' % (ci, len(cf), vol, np.round(P.min(axis=0),3), np.round(P.max(axis=0),3)))
    if len(cf) == 12:
        for fc in cf[:12]:
            vs=[v.co for v in fc.verts]
            n=(vs[1]-vs[0]).cross(vs[2]-vs[0])
            print('    f', fc.index, [tuple(round(x,3) for x in v) for v in vs], 'n', tuple(round(x,3) for x in n))
