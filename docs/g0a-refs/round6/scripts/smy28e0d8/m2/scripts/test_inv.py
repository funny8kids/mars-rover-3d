import bpy, bmesh
from mathutils import Vector
def inv_check(me):
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table(); bm.faces.index_update()
    bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    visited=set(); inv=0; comps=0
    for f in bm.faces:
        if f.index in visited: continue
        stack=[f]; cf=[]; visited.add(f.index); closed=True
        while stack:
            cur=stack.pop(); cf.append(cur)
            for e in cur.edges:
                if len(e.link_faces)!=2: closed=False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        comps+=1
        if closed and len(cf)>=4:
            vol=0.0
            for c in cf:
                vs=[v.co for v in c.verts]
                for i in range(1,len(vs)-1): vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
            if vol<0: inv+=1
    bm.free(); return comps, inv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=2, location=(5,0,0))
o=bpy.context.object
print("CUBE outward:", inv_check(o.data))
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
print("CUBE inverted:", inv_check(o.data))
# simulate remove_doubles like audit
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
print("CUBE inverted after weld+index_update:", inv_check(o.data))
# test without index_update after weld
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
visited=set(); inv=0; comps=0
for f in bm.faces:
    if f.index in visited: continue
    stack=[f]; cf=[]; visited.add(f.index); closed=True
    while stack:
        cur=stack.pop(); cf.append(cur)
        for e in cur.edges:
            if len(e.link_faces)!=2: closed=False
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); stack.append(nf)
    comps+=1
    if closed and len(cf)>=4:
        vol=0.0
        for c in cf:
            vs=[v.co for v in c.verts]
            for i in range(1,len(vs)-1): vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
        if vol<0: inv+=1
print("NO index_update: comps",comps,"inv",inv, "face idx sample", [f.index for f in bm.faces][:6])
