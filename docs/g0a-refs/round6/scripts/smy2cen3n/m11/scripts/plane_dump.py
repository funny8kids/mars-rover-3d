# For a bbox region, summarize faces grouped by (material, rounded normal axis dir, plane offset 0.5mm)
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
    print("\n=== %s [%s] ===" % (name, bb))
    groups = defaultdict(list)
    for p in me.polygons:
        vs = [mw @ me.vertices[v].co for v in p.vertices]
        # face bbox
        mn = [min(v[k] for v in vs) for k in range(3)]; mx = [max(v[k] for v in vs) for k in range(3)]
        # include if face bbox intersects region
        if mx[0] < x0 or mn[0] > x1 or mx[1] < y0 or mn[1] > y1 or mx[2] < z0 or mn[2] > z1:
            continue
        c = [(mn[k]+mx[k])/2 for k in range(3)]
        if not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and z0 <= c[2] <= z1):
            continue
        n = (nmat @ p.normal).normalized()
        d = n.dot(vs[0])
        # plane key: normal rounded 0.01, offset rounded 0.0005
        k = (mats[p.material_index], round(n.x,2), round(n.y,2), round(n.z,2), round(d,3))
        groups[k].append((p.index, p.area, mn, mx))
    # sort by material then normal then offset
    for k in sorted(groups, key=lambda k:(k[0],k[1],k[2],k[3],k[4])):
        fs = groups[k]
        tot = sum(f[1] for f in fs)
        if tot < 0.0005: continue
        # combined extents in-plane
        mn = [min(f[2][i] for f in fs) for i in range(3)]
        mx = [max(f[3][i] for f in fs) for i in range(3)]
        idxs = [f[0] for f in fs]
        print(" %-11s n=(%4.2f,%4.2f,%4.2f) d=%8.3f nf=%3d A=%.4f bbox=(%6.2f,%6.2f,%6.2f)-(%6.2f,%6.2f,%6.2f) f[%d..%d]" % (
            k[0],k[1],k[2],k[3],k[4],len(fs),tot,mn[0],mn[1],mn[2],mx[0],mx[1],mx[2],min(idxs),max(idxs)))
