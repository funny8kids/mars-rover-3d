import bpy, bmesh, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]; want = argv[1]
cx, cz = float(argv[2]), float(argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects[want]
mw = o.matrix_world
me = o.data
bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0016)
bm.faces.ensure_lookup_table()
visited=set(); comps=[]
for f in bm.faces:
    if f.index in visited: continue
    st=[f]; visited.add(f.index); cf=[]
    while st:
        c=st.pop(); cf.append(c)
        for e in c.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); st.append(nf)
    comps.append(cf)
comps.sort(key=lambda c: -len(c))
for ci, cf in enumerate(comps):
    print('COMP', ci, 'faces', len(cf))
    prof = {}
    for f in cf:
        for v in f.verts:
            r = round(math.hypot(v.co.x-cx, v.co.z-cz), 4)
            ang = round(math.degrees(math.atan2(v.co.z-cz, v.co.x-cx)) % 360, 1)
            key = (round(v.co.y,4), r)
            prof[key] = prof.get(key, 0) + 1
    for k in sorted(prof):
        print('  (y=%.4f r=%.4f) x%d' % (k[0], k[1], prof[k]))
    # face normal histogram
    nh = {}
    for f in cf:
        n = f.normal
        key = (round(n.x,2), round(n.y,2), round(n.z,2))
        nh[key] = nh.get(key,0)+1
    print('  normals:', sorted(nh.items(), key=lambda kv:-kv[1])[:10])
