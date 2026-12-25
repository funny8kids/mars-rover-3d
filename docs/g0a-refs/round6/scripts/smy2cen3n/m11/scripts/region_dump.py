# Dump faces intersecting a bbox, grouped by (mat, rounded normal, rounded plane offset)
import bpy, sys, os
from collections import defaultdict
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); regions = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data; mw = o.matrix_world; nmat = mw.inverted().transposed().to_3x3()
mats = [m.name if m else None for m in me.materials]
for spec in regions:
    name, bb = spec.split('=')
    x0,x1,y0,y1,z0,z1 = [float(t) for t in bb.split(',')]
    print("\n=== REGION %s [%s] ===" % (name, bb))
    groups = defaultdict(list)
    for p in me.polygons:
        vs = [mw @ me.vertices[v].co for v in p.vertices]
        cx = sum(v.x for v in vs)/len(vs); cy = sum(v.y for v in vs)/len(vs); cz = sum(v.z for v in vs)/len(vs)
        if not (x0 <= cx <= x1 and y0 <= cy <= y1 and z0 <= cz <= z1):
            continue
        n = (nmat @ p.normal).normalized()
        d = n.dot(vs[0])
        k = (mats[p.material_index], round(n.x,2), round(n.y,2), round(n.z,2), round(d,3))
        groups[k].append((p.index, len(vs), round(p.area,5), [round(x,3) for x in (cx,cy,cz)],
                          [[round(v.x,3),round(v.y,3),round(v.z,3)] for v in vs]))
    for k in sorted(groups):
        fs = groups[k]
        tot = sum(f[2] for f in fs)
        print(" %-12s n=(%5.2f,%5.2f,%5.2f) d=%8.3f  nfaces=%3d area=%.4f  e.g. f%d nv=%d A=%.5f ctr=%s %s" % (
            k[0], k[1], k[2], k[3], k[4], len(fs), tot, fs[0][0], fs[0][1], fs[0][2], fs[0][3], fs[0][4] if len(fs)<=2 else ''))
