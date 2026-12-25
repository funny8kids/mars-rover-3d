# Cross-section ASCII: intersect mesh with plane axis=value, print segment raster.
# Run: blender --background --python slice_ascii.py -- <glb> <x|y|z> <value> "u0,u1,v0,v1" [cols] [rows] [filter]
import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); AX = argv[1]; VAL = float(argv[2])
u0, u1, v0, v1 = [float(x) for x in argv[3].split(',')]
cols = int(argv[4]) if len(argv) > 4 else 110
rows = int(argv[5]) if len(argv) > 5 else 50
filt = argv[6] if len(argv) > 6 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
ai = {'x': 0, 'y': 1, 'z': 2}[AX]
hu, vv = [i for i in range(3) if i != ai]
segs = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if filt and filt not in o.name: continue
    oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    for p in me.polygons:
        idx = list(p.vertices)
        pts = []
        for k in range(len(idx)):
            a = vs[idx[k]]; b = vs[idx[(k + 1) % len(idx)]]
            da = a[ai] - VAL; db = b[ai] - VAL
            if abs(da) < 1e-9: pts.append(a)
            elif (da < 0) != (db < 0):
                t = da / (da - db)
                pts.append(a.lerp(b, t))
        if len(pts) >= 2:
            segs.append((pts[0][hu], pts[0][vv], pts[1][hu], pts[1][vv]))
    oe.to_mesh_clear()
grid = [[' '] * cols for _ in range(rows)]
for ua, va, ub, vb in segs:
    n = max(2, int(max(abs(ub - ua) / (u1 - u0) * cols, abs(vb - va) / (v1 - v0) * rows) * 3))
    for i in range(n + 1):
        t = i / n
        u = ua + (ub - ua) * t; v = va + (vb - va) * t
        c = int((u - u0) / (u1 - u0) * cols)
        r = int((v1 - v) / (v1 - v0) * rows)
        if 0 <= c < cols and 0 <= r < rows:
            grid[r][c] = '#'
print(f"# slice {os.path.basename(GLB)} {AX}={VAL} u[{u0},{u1}] v[{v0},{v1}] segs={len(segs)}")
for r in grid:
    print(''.join(r))
