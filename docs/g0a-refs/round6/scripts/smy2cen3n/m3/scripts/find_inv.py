import bpy, bmesh, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
meshes=[o for o in bpy.data.objects if o.type=='MESH']
mns=Vector((1e9,)*3); mxs=Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w=o.matrix_world@Vector(c)
        for i in range(3): mns[i]=min(mns[i],w[i]); mxs[i]=max(mxs[i],w[i])
size=max((mxs-mns)[i] for i in range(3))
weld_eps=max(1e-5,size*2e-5)
for o in meshes:
    me=o.data
    bm=bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    if weld_eps>0: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.faces.ensure_lookup_table(); bm.normal_update()
    visited=set()
    for f in bm.faces:
        if f.index in visited: continue
        stack=[f]; comp=[]; visited.add(f.index); closed=True
        while stack:
            cur=stack.pop(); comp.append(cur)
            for e in cur.edges:
                if len(e.link_faces)!=2: closed=False
                for nf in e.link_faces:
                    if nf.index not in visited: visited.add(nf.index); stack.append(nf)
        if closed and len(comp)>=4:
            vol=0.0
            for cf in comp:
                vs=[v.co for v in cf.verts]
                for i in range(1,len(vs)-1):
                    vol+=vs[0].dot(vs[i].cross(vs[i+1]))/6.0
            if vol<0:
                pts=[v.co for cf in comp for v in cf.verts]
                mn=[min(p[k] for p in pts) for k in range(3)]
                mx=[max(p[k] for p in pts) for k in range(3)]
                print('INVERTED', o.name, 'faces', len(comp), 'vol', round(vol,4), 'bbox', [round(x,2) for x in mn], [round(x,2) for x in mx])
    bm.free()
