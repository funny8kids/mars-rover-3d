import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = o.matrix_world
vs = [mw @ v.co for v in o.data.vertices]
print("VERTS", len(vs), "bbox", [[round(min(v[i] for v in vs),3) for i in range(3)], [round(max(v[i] for v in vs),3) for i in range(3)]])
# distributions
import collections
# top corner region
for name, cond in [
    ("top-right corner (x>2.0, z>-0.12)", lambda v: v.x > 2.0 and v.z > -0.12),
    ("hoist-top (x<0.06, z>-0.06)", lambda v: v.x < 0.06 and v.z > -0.06),
    ("hem bottom (z<-1.32)", lambda v: v.z < -1.32),
]:
    pts = [v for v in vs if cond(v)]
    if not pts: print(name, 0); continue
    print(name, len(pts), "x", round(min(p.x for p in pts),3), round(max(p.x for p in pts),3), "y", round(min(p.y for p in pts),3), round(max(p.y for p in pts),3), "z", round(min(p.z for p in pts),3), round(max(p.z for p in pts),3))
# check the sheet shape: sample mid-line z=-0.675: x,y for verts with |z+0.675|<0.02
mid = sorted([(round(v.x,3), round(v.y,3), round(v.z,3)) for v in vs if abs(v.z + 0.675) < 0.017 and v.y > -0.1])
print("midline n", len(mid), "sample", mid[:10], "...", mid[-6:])
# normal orientation stats
me = o.data
me.calc_loop_triangles()
pos_y = neg_y = 0
for p in me.polygons:
    n = (mw.to_3x3() @ p.normal)
    if n.y > 0: pos_y += 1
    elif n.y < 0: neg_y += 1
print("normals +y", pos_y, "-y", neg_y, "other", len(me.polygons)-pos_y-neg_y)
# curvature: range of y along columns
cols = collections.defaultdict(list)
for v in vs:
    cols[round(v.x,2)].append(v.y)
xs = sorted(cols)
print("y-range by x (sample):", [(x, round(min(cols[x]),2), round(max(cols[x]),2)) for x in xs[::5]])
# check for near-duplicate verts (hem seams)
Q = 1e4
seen = {}
dups = 0
for v in vs:
    k = (round(v.x*Q), round(v.y*Q), round(v.z*Q))
    if k in seen: dups += 1
    seen[k] = 1
print("coincident vert pairs at 1e-4:", dups)
