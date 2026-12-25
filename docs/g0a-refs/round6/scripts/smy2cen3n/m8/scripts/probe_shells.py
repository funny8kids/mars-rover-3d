import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i]=min(mns[i],w[i]); mxs[i]=max(mxs[i],w[i])
size = max((mxs-mns)[i] for i in range(3))
weld_eps = max(1e-5, size*2e-5)
print("SIZE", round(size,5), "WELD", weld_eps)
for o in meshes:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    if len(bm.faces) == 0:
        bm.free(); continue
    visited=set(); comps=[]
    for f in bm.faces:
        if f.index in visited: continue
        stack=[f]; visited.add(f.index); cf=[]; closed=True
        while stack:
            cur=stack.pop(); cf.append(cur)
            for e in cur.edges:
                if len(e.link_faces)!=2: closed=False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        vol=0.0
        for x in cf:
            vs=[v.co for v in x.verts]
            for i in range(1,len(vs)-1):
                vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
        mn=[1e9]*3; mx=[-1e9]*3
        for x in cf:
            for v in x.verts:
                for k in range(3):
                    mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
        comps.append((len(cf), closed, vol, mn, mx))
    bad=[c for c in comps if c[1] and c[0]>=4 and c[2]<0]
    # report objects with negative closed shells OR multi-component info when relevant
    if bad:
        print("NEG_SHELL obj=%s faces=%d verts=%d comps=%d neg=%d" % (o.name, len(bm.faces), len(bm.verts), len(comps), len(bad)))
        for c in bad:
            print("   faces=%d vol=%.8f bbox=[%s]..[%s]" % (c[0], c[2], ",".join("%.4f"%v for v in c[3]), ",".join("%.4f"%v for v in c[4])))
    bm.free()
print("PROBE_DONE")
