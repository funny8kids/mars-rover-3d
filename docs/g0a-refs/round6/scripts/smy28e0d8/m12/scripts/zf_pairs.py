import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
bm.faces.ensure_lookup_table(); seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); fs=[]
    while st:
        c=st.pop(); fs.append(c)
        for e in c.edges:
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); st.append(nf)
    comps.append(fs)
faces=[]
for ci, fs in enumerate(comps):
    for f in fs:
        if f.calc_area() < 2e-4: continue
        n=f.normal.copy()
        if n.length<0.5: continue
        n.normalize(); c=f.calc_center_median()
        faces.append((ci, c, n, [v.co.copy() for v in f.verts]))
buckets={}
for i,(ci,c,n,pts) in enumerate(faces):
    key=(round(n.x,2),round(n.y,2),round(n.z,2),round(n.dot(c)/0.0008))
    buckets.setdefault(key,[]).append(i)
for key, ids in buckets.items():
    if len(ids)<2: continue
    for a in range(len(ids)):
        for b in range(a+1,len(ids)):
            ia,ib=ids[a],ids[b]
            ca,cb=faces[ia],faces[ib]
            if ca[0]==cb[0]: continue
            if (ca[1]-cb[1]).length < 0.01:
                print('SAME', key, 'compA', ca[0], 'nA', [round(x,2) for x in ca[2]], 'cA', [round(x,3) for x in ca[1]], 'compB', cb[0], 'nB', [round(x,2) for x in cb[2]], 'cB', [round(x,3) for x in cb[1]])
