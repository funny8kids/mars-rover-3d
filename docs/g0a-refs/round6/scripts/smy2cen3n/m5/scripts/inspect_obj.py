# Dump per-island structure + plane groups for a named object of a GLB.
# Usage: blender --background --python inspect_obj.py -- <glb> <objname> [max_islands]
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
NAME = argv[1]
MAXI = int(argv[2]) if len(argv) > 2 else 40

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
o = bpy.data.objects[NAME]
me = o.data
mw = o.matrix_world
print("OBJ %s verts=%d polys=%d mats=%s matrix_world=%s" % (NAME, len(me.vertices), len(me.polygons),
      [s.material.name for s in o.material_slots], [round(x, 4) for x in o.matrix_world.to_translation()]))
print("  rot=%s scale=%s" % (tuple(round(a, 4) for a in o.matrix_world.to_euler()), tuple(round(a, 4) for a in o.matrix_world.to_scale())))

# islands via polygon connectivity through shared vertices
vf = {}
for p in me.polygons:
    for v in p.vertices:
        vf.setdefault(v, []).append(p.index)
seen = set()
islands = []
for p in me.polygons:
    if p.index in seen:
        continue
    stack = [p.index]; seen.add(p.index); faces = []
    while stack:
        f = stack.pop(); faces.append(f)
        for v in me.polygons[f].vertices:
            for g in vf[v]:
                if g not in seen:
                    seen.add(g); stack.append(g)
    islands.append(sorted(faces))
print("  islands=%d" % len(islands))
islands.sort(key=lambda fl: -len(fl))
for ii, fl in enumerate(islands[:MAXI]):
    mns = [1e9] * 3; mxs = [-1e9] * 3
    mats = {}
    area = 0.0
    for f in fl:
        p = me.polygons[f]
        mats[p.material_index] = mats.get(p.material_index, 0) + 1
        pts = [mw @ me.vertices[v].co for v in p.vertices]
        area += p.area
        for q in pts:
            for k in range(3):
                mns[k] = min(mns[k], q[k]); mxs[k] = max(mxs[k], q[k])
    print("  [%2d] faces=%3d mats=%s area=%8.3f bbox=(%.3f,%.3f,%.3f)..(%.3f,%.3f,%.3f)" % (
        ii, len(fl), mats, area, mns[0], mns[1], mns[2], mxs[0], mxs[1], mxs[2]))
    # plane groups inside island
    pg = {}
    for f in fl:
        p = me.polygons[f]
        vs = [mw @ me.vertices[v].co for v in p.vertices]
        n = p.normal.normalized()
        d = n.dot(vs[0])
        key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(d, 3))
        pg.setdefault(key, []).append((f, round(p.area, 4)))
    if len(fl) <= 80:
        for k, v in sorted(pg.items()):
            print("        plane n=(%+.2f,%+.2f,%+.2f) d=%9.3f faces=%s" % (k[0], k[1], k[2], k[3], [(a, b) for a, b in v]))
print("  total islands", len(islands))
