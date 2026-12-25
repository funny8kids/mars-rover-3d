import bpy, sys, os, statistics
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
import collections
res = collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials: continue
    m = o.data.materials[0].name
    if WANT and m not in WANT: continue
    me = o.data
    if not me.uv_layers: continue
    uv = me.uv_layers.active.data
    mw = o.matrix_world
    for p in me.polygons:
        if p.area < 0.02: continue
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[ax]) < 0.95: continue
        axes = [i for i in range(3) if i != ax]
        lo = p.loop_start
        pts = []
        for k in range(p.loop_total):
            l = me.loops[lo + k]
            c = mw @ me.vertices[l.vertex_index].co
            pts.append((c, uv[lo + k].uv))
        # fit slope of uv.u vs c[axes[0]] and uv.v vs c[axes[1]] (or swapped)
        for uvi, ci in ((0, axes[0]), (1, axes[1]), (0, axes[1]), (1, axes[0])):
            cs = [pt[0][ci] for pt in pts]; us = [pt[1][uvi] for pt in pts]
            dc = max(cs) - min(cs); du = max(us) - min(us)
            if dc > 0.15 and du > 0.01 and abs(us[0]-us[-1]) > 1e-9:
                # slope via ccw ordering: use (u - u0)/(c - c0) for each pair with largest |dc|
                i0 = cs.index(min(cs)); i1 = cs.index(max(cs))
                s = (us[i1] - us[i0]) / (cs[i1] - cs[i0])
                if s != 0: res[m].append(1.0 / abs(s))
for m, v in res.items():
    v.sort()
    print("MAT %-12s n=%4d  size_median=%.4f  p25=%.4f p75=%.4f" % (m, len(v), statistics.median(v), v[len(v)//4], v[len(v)*3//4]))
