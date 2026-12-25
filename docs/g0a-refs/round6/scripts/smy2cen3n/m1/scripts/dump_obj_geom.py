# Dump vertex groups and radial ranges for selected objects (diagnosis).
# usage: blender --background --python dump_obj_geom.py -- <glb> <obj> [cx cz]
import bpy, bmesh, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]; want = argv[1]
cx = float(argv[2]) if len(argv) > 2 else None
cz = float(argv[3]) if len(argv) > 3 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects[want]
me = o.data
mw = o.matrix_world
verts = [mw @ v.co for v in me.vertices]
# connected components in mesh polygon adjacency
parent = list(range(len(me.vertices)))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a,b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
for p in me.polygons:
    vs = list(p.vertices)
    for i in range(1, len(vs)):
        union(vs[0], vs[i])
groups = {}
for i in range(len(verts)):
    if not any(i in p.vertices for p in []):
        pass
used = set()
for p in me.polygons:
    for v in p.vertices: used.add(v)
for i in used:
    groups.setdefault(find(i), []).append(i)
print('OBJ', want, 'verts', len(verts), 'polys', len(me.polygons), 'groups', len(groups))
for r, ids in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    mn = [min(verts[i][k] for i in ids) for k in range(3)]
    mx = [max(verts[i][k] for i in ids) for k in range(3)]
    if cx is not None:
        radii = [math.hypot(verts[i][0]-cx, verts[i][2]-cz) for i in ids]
        print(' group nverts=%d bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f] r=[%.3f,%.3f]' % (len(ids), *mn, *mx, min(radii), max(radii)))
    else:
        print(' group nverts=%d bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f]' % (len(ids), *mn, *mx))
    # unique y levels and radial levels
    ys = sorted(set(round(verts[i][1], 3) for i in ids))
    print('   y levels:', ys[:20], '...' if len(ys) > 20 else '')
    if cx is not None:
        rs = sorted(set(round(math.hypot(verts[i][0]-cx, verts[i][2]-cz), 3) for i in ids))
        angs = sorted(set(round(math.degrees(math.atan2(verts[i][2]-cz, verts[i][0]-cx)) % 90, 1) for i in ids))
        print('   r levels:', rs[:20], '...' if len(rs) > 20 else '')
        print('   angle mod 90:', angs[:20], '...' if len(angs) > 20 else '')
