import bpy, bmesh, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

def comps_of(name):
    o = bpy.data.objects[name]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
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
    out=[]
    for cf in comps:
        pts=[v.co.copy() for fc in cf for v in fc.verts]
        out.append(dict(n=len(cf), pts=pts))
    bm.free()
    return out

for i in range(6):
    for pref in ['ch4_%d_valve'%i, 'lox_%d_valve'%i]:
        cs = comps_of(pref)
        ring = cs[0]; hub = cs[3]; stem = cs[2]
        P = ring['pts']
        cx = (min(p.x for p in P)+max(p.x for p in P))/2; cz = (min(p.z for p in P)+max(p.z for p in P))/2
        rr = [math.hypot(p.x-cx, p.z-cz) for p in P]
        H = hub['pts']
        hr = max(math.hypot(p.x-(min(q.x for q in H)+max(q.x for q in H))/2, p.z-(min(q.z for q in H)+max(q.z for q in H))/2) for p in H)
        print('VALVE %-14s ring r %.4f..%.4f hub_r %.4f gap %.4f' % (pref, min(rr), max(rr), hr, min(rr)-hr))
for i in range(6):
    for nm in ['lox_%d_leg_3'%i, 'ch4_%d_leg_1'%i]:
        cs = comps_of(nm)
        rail = cs[1]; posts = cs[2:]
        P = rail['pts']
        cx = (min(p.x for p in P)+max(p.x for p in P))/2; cz = (min(p.z for p in P)+max(p.z for p in P))/2
        rr = sorted(set(round(math.hypot(p.x-cx, p.z-cz),4) for p in P))
        # post centers
        pc = []
        for po in posts:
            Q = po['pts']
            px = (min(q.x for q in Q)+max(q.x for q in Q))/2; pz = (min(q.z for q in Q)+max(q.z for q in Q))/2
            pr = [math.hypot(q.x-cx, q.z-cz) for q in Q]
            pc.append((round(px-cx,3), round(pz-cz,3), round(min(pr),4), round(max(pr),4)))
        print('RAIL %-14s rail_r %s posts %s' % (nm, rr[:3]+rr[-2:], pc[:2]))
