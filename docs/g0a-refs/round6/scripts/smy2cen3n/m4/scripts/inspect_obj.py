import bpy, bmesh, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
glb = os.environ.get("GLB")
names = argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for name in names:
    o = bpy.data.objects[name]
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    print("=== %s: verts=%d faces=%d mat=%s loc=%s rot=%s scale=%s" % (name, len(bm.verts), len(bm.faces), [s.material.name for s in o.material_slots], tuple(o.location), tuple(o.rotation_euler), tuple(o.scale)))
    # connected components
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
        mn=Vector((1e9,)*3); mx=Vector((-1e9,)*3); area=0.0
        for ff in cf:
            vs=[v.co for v in ff.verts]
            for i in range(1,len(vs)-1): area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
            for v in ff.verts:
                for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
        comps.append((len(cf), closed, round(area,4), [round(x,3) for x in mn], [round(x,3) for x in mx], cf[:1][0].normal.copy()))
    comps.sort(key=lambda c:-c[2])
    print("  n_comps=%d" % len(comps))
    for c in comps[:25]:
        print("   comp faces=%4d closed=%s area=%8.4f bbox=%s..%s n=%s" % (c[0], c[1], c[2], c[3], c[4], tuple(round(x,2) for x in c[5])))
    # Z-up faces by rounded z
    zup={}
    for f in bm.faces:
        n=f.normal
        if n.z > 0.99:
            vs=[v.co for v in f.verts]
            a=sum(((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5 for i in range(1,len(vs)-1))
            z=round(sum(v.z for v in vs)/len(vs),3)
            zup.setdefault(z, [0,0.0,1e9,-1e9])
            zup[z][0]+=1; zup[z][1]+=a
            for v in vs:
                zup[z][2]=min(zup[z][2],v.z); zup[z][3]=max(zup[z][3],v.z)
    print("  +Z faces by z (top 20 by area):")
    for z,(cnt,a,zmn,zmx) in sorted(zup.items(), key=lambda kv:-kv[1][1])[:20]:
        print("    z=%8.3f faces=%3d area=%8.4f zrange=[%.4f,%.4f]" % (z,cnt,a,zmn,zmx))
    bm.free()
