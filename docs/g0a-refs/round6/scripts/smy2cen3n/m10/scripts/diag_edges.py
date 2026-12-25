# Locate non-manifold (link_faces>2) and winding-inconsistent edges per object using m2 weld_eps.
# usage: blender --background --python diag_edges.py -- <glb> <out.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb, outp = argv[0], argv[1]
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
res = {}
for o in meshes:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    mats = [s.material.name if s.material else None for s in o.material_slots]
    nm=[]; inc=[]
    for e in bm.edges:
        lf=len(e.link_faces)
        mid=[round((e.verts[0].co[k]+e.verts[1].co[k])/2,4) for k in range(3)]
        length=round((e.verts[0].co-e.verts[1].co).length,5)
        fcent=[[round(x,3) for x in f.calc_center_median()] for f in e.link_faces]
        fmat=[mats[f.material_index] if f.material_index < len(mats) else None for f in e.link_faces]
        if lf==1:
            inc.append(dict(mid=mid,len=length,fc=fcent,fm=fmat,bnd=True))
        if lf>2:
            nm.append(dict(mid=mid,len=length,nfaces=lf,fc=fcent,fm=fmat))
        elif lf==2:
            loops=e.link_loops
            def dirsign(l):
                nxt=l.link_loop_next
                return 1 if (l.vert==e.verts[0] and nxt.vert==e.verts[1]) else -1
            if dirsign(loops[0])==dirsign(loops[1]):
                inc.append(dict(mid=mid,len=length,fc=fcent,fm=fmat))
    res[o.name]=dict(nm=nm,inc=inc)
    bm.free()
print("EDGES_DONE", {k:(len(v["nm"]),len(v["inc"])) for k,v in res.items()})
json.dump(res, open(outp,"w"), indent=1)
