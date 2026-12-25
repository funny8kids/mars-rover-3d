# Exact orthographic first-hit depth map printed as ASCII (no lighting/render needed).
# Run: blender --background --python ortho_ascii.py -- <glb> <view: +x|-x|+y|-y|+z|-z> [u0,u1,v0,v1] [cols=110] [rows=60] [objfilter=substr]
import bpy, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); VIEW = argv[1]
cols = int(argv[3]) if len(argv) > 3 else 110
rows = int(argv[4]) if len(argv) > 4 else 60
filt = argv[5] if len(argv) > 5 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
verts = []; polys = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if filt and filt not in o.name: continue
    oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
    base = len(verts)
    verts += [mw @ v.co for v in me.vertices]
    for p in me.polygons:
        polys.append(tuple(base + i for i in p.vertices))
    oe.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, polys)
mn = [min(v[i] for v in verts) for i in range(3)]
mx = [max(v[i] for v in verts) for i in range(3)]
axis = {'+x': (0, 1, 1), '-x': (0, 1, 1), '+y': (1, 1, 2), '-y': (1, 1, 2), '+z': (0, 1, 2), '-z': (0, 1, 2)}[VIEW]
# u = horizontal axis, v = vertical axis (z), depth = view axis; for top views horizontal = x, vertical = y
if VIEW in ('+z', '-z'):
    hu, vv, dd = 0, 1, 2
else:
    hu, vv, dd = (1, 2, 0) if VIEW[1] == 'x' else (0, 2, 1)
if len(argv) > 2 and argv[2] != 'auto':
    u0, u1, v0, v1 = [float(x) for x in argv[2].split(',')]
else:
    u0, u1, v0, v1 = mn[hu], mx[hu], mn[vv], mx[vv]
sign = 1.0 if VIEW[0] == '+' else -1.0
start = (mx[dd] + 1.0) if sign > 0 else (mn[dd] - 1.0)
dirv = Vector((0, 0, 0)); dirv[dd] = -sign
ramp = " .:-=+*#%@"
print(f"# {os.path.basename(GLB)} view={VIEW} u[{u0:.2f},{u1:.2f}] v[{v0:.2f},{v1:.2f}] ({cols}x{rows}) depth: near=dense")
rows_out = []
depths = []
for r in range(rows):
    v = v1 - (v1 - v0) * (r + 0.5) / rows
    line = []
    for c in range(cols):
        u = u0 + (u1 - u0) * (c + 0.5) / cols
        o = Vector((0, 0, 0)); o[hu] = u; o[vv] = v; o[dd] = start
        hit = bvh.ray_cast(o, dirv)
        if hit[0] is None:
            line.append(' ')
        else:
            d = abs(hit[0][dd] - start)
            depths.append(d); line.append(d)
    rows_out.append(line)
if depths:
    dmin, dmax = min(depths), max(depths)
    span = max(1e-6, dmax - dmin)
    for line in rows_out:
        s = ''.join(ch if ch == ' ' else ramp[min(9, int((ch - dmin) / span * 9.999))] for ch in line)
        print(s)
else:
    print("(no hits)")
