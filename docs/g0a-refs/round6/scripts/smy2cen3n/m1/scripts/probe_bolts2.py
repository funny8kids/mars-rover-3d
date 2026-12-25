import bpy, bmesh, sys, math
from mathutils import Vector
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

def bolt_comps(name):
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
        out.append(dict(faces=[[v.co.copy() for v in fc.verts] for fc in cf]))
    bm.free()
    return out

def vol_m2(faces, dy=(0,0,0)):
    d = Vector(dy)
    vol = 0.0
    for vs0 in faces:
        vs = [v + d for v in vs0]
        for i in range(1, len(vs)-1):
            vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
    return vol

names = ['lox_%d_leg_4' % i for i in range(6)] + ['ch4_%d_leg_3' % i for i in range(6)]
allb = {}
for nm in names:
    cs = bolt_comps(nm)
    allb[nm] = [c['faces'] for c in cs if len(c['faces']) == 12]
print('bolt counts', {nm: len(b) for nm, b in allb.items()})
for dy in [0.0, 0.07, 0.075, 0.08, 0.085, 0.09, 0.10]:
    neg = []
    for nm, bs in allb.items():
        for i, bf in enumerate(bs):
            v = vol_m2(bf, (0, dy, 0))
            if v < 0: neg.append((nm, i, round(v,6)))
    print('dy', dy, 'neg', len(neg), neg[:8])
# detailed bbox of ch4_0_leg_3 comps
o = bpy.data.objects['ch4_0_leg_3']
cs = bolt_comps('ch4_0_leg_3')
for ci, c in enumerate(cs):
    P = [v for fc in c['faces'] for v in fc]
    print(' ch4_0_leg_3 comp%d faces=%d bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f]' % (ci, len(c['faces']),
        min(p.x for p in P), min(p.y for p in P), min(p.z for p in P),
        max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
