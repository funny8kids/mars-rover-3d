import bpy, bmesh, sys, os
from mathutils import Vector
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data
    tris=sum(len(p.vertices)-2 for p in me.polygons)
    # world bbox
    ws=[o.matrix_world @ v.co for v in me.vertices]
    mn=Vector((min(w.x for w in ws),min(w.y for w in ws),min(w.z for w in ws)))
    mx=Vector((max(w.x for w in ws),max(w.y for w in ws),max(w.z for w in ws)))
    print('OBJ',o.name,'tris',tris,'verts',len(me.vertices),'bbox',tuple(round(x,2) for x in mn),tuple(round(x,2) for x in mx),'mats',[m.name for m in me.materials])
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen=set(); comps=[]
    for v in bm.verts:
        if v.index in seen: continue
        stack=[v]; seen.add(v.index); vs=[]
        while stack:
            u=stack.pop(); vs.append(u)
            for e in u.link_edges:
                w=e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index); stack.append(w)
        comps.append(vs)
    bm.free()
    comps.sort(key=lambda vs:-len(vs))
    print('  components',len(comps))
    for c in comps[:40]:
        pts=[o.matrix_world @ v.co for v in c] if False else [ws[v.index] for v in c]
        mn=Vector((min(q.x for q in pts),min(q.y for q in pts),min(q.z for q in pts)))
        mx=Vector((max(q.x for q in pts),max(q.y for q in pts),max(q.z for q in pts)))
        print('   comp nverts=%4d bbox=(%.2f,%.2f,%.2f)-(%.2f,%.2f,%.2f) size=(%.2f,%.2f,%.2f)'%(len(c),mn.x,mn.y,mn.z,mx.x,mx.y,mx.z,mx.x-mn.x,mx.y-mn.y,mx.z-mn.z))
