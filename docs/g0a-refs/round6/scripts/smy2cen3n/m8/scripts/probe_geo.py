import bpy, sys, os, math, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb = argv[0]; want = argv[1].split(",")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for name in want:
    o = bpy.data.objects.get(name)
    if not o:
        print("MISSING", name); continue
    me = o.data; mw = o.matrix_world
    W = [mw @ v.co for v in me.vertices]
    mn = [min(p[k] for p in W) for k in range(3)]; mx = [max(p[k] for p in W) for k in range(3)]
    mats = [s.material.name if s.material else None for s in o.material_slots]
    print("OBJ %s tris=%d verts=%d mats=%s bbox=[%s]..[%s] loc=%s rot=%s scl=%s" % (
        name, sum(len(p.vertices)-2 for p in me.polygons), len(me.vertices), mats,
        ",".join("%.4f"%v for v in mn), ",".join("%.4f"%v for v in mx),
        tuple(round(v,4) for v in o.location), tuple(round(v,4) for v in o.rotation_euler), tuple(round(v,4) for v in o.scale)))
    # group faces by normal/plane
    planes = {}
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (mw.to_3x3() @ p.normal).normalized()
        d = n.dot(vs[0])
        key = (round(n.x,2), round(n.y,2), round(n.z,2), round(d,4))
        planes.setdefault(key, []).append((p, vs))
    for key, lst in sorted(planes.items(), key=lambda kv:-sum(1 for _ in kv[1])):
        area=0.0
        for p,vs in lst:
            a=0.0
            for i in range(1,len(vs)-1):
                a += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
            area+=a
        # bbox of all verts in this plane group
        allv=[v for _,vs in lst for v in vs]
        bmn=[min(v[k] for v in allv) for k in range(3)]; bmx=[max(v[k] for v in allv) for k in range(3)]
        print("   plane n=(%s) d=%.4f faces=%d area=%.5f bbox=[%s]..[%s]" % (
            ",".join("%.2f"%x for x in key[:3]), key[3], len(lst), area,
            ",".join("%.4f"%v for v in bmn), ",".join("%.4f"%v for v in bmx)))
