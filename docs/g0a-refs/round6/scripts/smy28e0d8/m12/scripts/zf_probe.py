import bpy, bmesh, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
pt = Vector(tuple(map(float, argv[1].split(','))))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
bm.faces.ensure_lookup_table()
seen=set(); cid={}; nc=0
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index)
    while st:
        c=st.pop(); cid[c.index]=nc
        for e in c.edges:
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); st.append(nf)
    nc+=1
for f in bm.faces:
    n = f.normal
    c = f.calc_center_median()
    d = abs(n.dot(pt - c))
    if d < 0.0006 and f.calc_area() > 1e-4:
        xs=[v.co.x for v in f.verts]; ys=[v.co.y for v in f.verts]; zs=[v.co.z for v in f.verts]
        if min(xs)-0.002<=pt.x<=max(xs)+0.002 and min(ys)-0.002<=pt.y<=max(ys)+0.002 and min(zs)-0.002<=pt.z<=max(zs)+0.002:
            print('FACE comp=%d n=%s ctr=%s area=%.5f nverts=%d verts=%s' % (cid[f.index], [round(x,2) for x in n], [round(x,3) for x in c], f.calc_area(), len(f.verts), [[round(v.co.x,3),round(v.co.y,3),round(v.co.z,4)] for v in f.verts]))
