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
    out=[[[v.co.copy() for v in fc.verts] for fc in cf] for cf in comps]
    bm.free()
    return out

def vol_m2(faces):
    vol = 0.0
    for vs in faces:
        for i in range(1, len(vs)-1):
            vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
    return vol

def transform(faces, sxz, sy, new_bottom):
    P = [v for fc in faces for v in fc]
    cx = sum(p.x for p in P)/len(P); cz = sum(p.z for p in P)/len(P)
    y0 = min(p.y for p in P)
    out = []
    for fc in faces:
        nf = []
        for p in fc:
            nf.append(Vector((cx + (p.x-cx)*sxz, new_bottom + (p.y-y0)*sy, cz + (p.z-cz)*sxz)))
        out.append(nf)
    return out

names = ['lox_%d_leg_4' % i for i in range(6)] + ['ch4_%d_leg_3' % i for i in range(6)]
for sxz, sy, gap in [(1.5,1.6,0.075), (1.6,1.6,0.075), (1.5,1.6,0.08), (1.7,1.6,0.075)]:
    vals = []
    for nm in names:
        cs = comps_of(nm)
        lid = cs[1]
        P = [v for fc in lid for v in fc]
        yb = min(p.y for p in P)
        yt = max(p.y for p in P)
        for c in cs:
            if len(c) != 12: continue
            v = vol_m2(transform(c, sxz, sy, yb + gap))
            vals.append(v)
    print('sxz %.2f sy %.2f neg=%d min=%.6f max=%.6f' % (sxz, sy, sum(1 for v in vals if v<0), min(vals), max(vals)))
# print lid y ranges and bolt protrusion for reference
for nm in ['lox_0_leg_4', 'ch4_0_leg_3']:
    cs = comps_of(nm)
    P = [v for fc in cs[1] for v in fc]
    print(nm, 'lid y', round(min(p.y for p in P),4), round(max(p.y for p in P),4))
