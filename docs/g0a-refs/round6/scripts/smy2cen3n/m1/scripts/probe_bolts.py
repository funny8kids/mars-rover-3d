import bpy, bmesh, sys, math
from mathutils import Vector
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for nm in ['lox_0_leg_4','lox_1_leg_4','lox_2_leg_4','lox_3_leg_4','lox_4_leg_4','lox_5_leg_4']:
    o = bpy.data.objects[nm]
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
    for ci, cf in enumerate(comps):
        vol = 0.0
        for fc in cf:
            vs = [v.co for v in fc.verts]
            for i in range(1, len(vs)-1):
                vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
        if len(cf) == 12:
            c = sum((v.co for fc in cf for v in fc.verts), Vector())/ (len(cf)*3)
            out.append((round(vol,6), [round(x,3) for x in c]))
    print(nm, out)
    bm.free()
