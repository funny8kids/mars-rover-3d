# Blender floating-island audit using AABB contact graph (m15 WP-M13).
# Conservative: two objects connect if their world AABBs are within TOL (overlap or <= 2.5 mm apart).
# Anything in a non-ground island is therefore *definitely* detached.
# Usage: blender --background --python scripts/island_audit.py -- <out.json> <a.glb> [...]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUTJSON = os.path.abspath(argv[0]); GLBS = [os.path.abspath(p) for p in argv[1:]]
TOL = 0.0025

def aabb_dist(a, b):
    d2 = 0.0
    for i in range(3):
        if a[1][i] < b[0][i]: d2 += (b[0][i] - a[1][i]) ** 2
        elif b[1][i] < a[0][i]: d2 += (a[0][i] - b[1][i]) ** 2
    return math.sqrt(d2)

def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name)
    info = []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
        for v in bm.verts:
            for i in range(3):
                if v.co[i] < mn[i]: mn[i] = v.co[i]
                if v.co[i] > mx[i]: mx[i] = v.co[i]
        bm.free()
        info.append(dict(name=o.name, mn=mn, mx=mx))
    n = len(info)
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    for i in range(n):
        A = info[i]
        for j in range(i+1, n):
            B = info[j]
            if aabb_dist((A['mn'], A['mx']), (B['mn'], B['mx'])) <= TOL:
                union(i, j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    islands = []
    for g, idxs in groups.items():
        zmin = min(info[i]['mn'].z for i in idxs)
        mn = [min(info[i]['mn'][k] for i in idxs) for k in range(3)]
        mx = [max(info[i]['mx'][k] for i in idxs) for k in range(3)]
        islands.append(dict(members=[info[i]['name'] for i in idxs], size=len(idxs),
                            zmin=round(zmin, 4), bbox_min=[round(x,3) for x in mn], bbox_max=[round(x,3) for x in mx],
                            grounded=zmin <= 0.006))
    floating = [isl for isl in islands if not isl['grounded']]
    floating.sort(key=lambda x: -x['size'])
    for isl in floating:
        mem = set(isl['members'])
        best = (1e9, None)
        for i in range(n):
            if info[i]['name'] in mem: continue
            A = info[i]
            for j in range(n):
                if info[j]['name'] not in mem: continue
                B = info[j]
                d = aabb_dist((A['mn'], A['mx']), (B['mn'], B['mx']))
                if d < best[0]: best = (d, info[i]['name'])
        isl['aabb_gap_to_rest'] = round(best[0], 4); isl['nearest'] = best[1]
    res = dict(file=os.path.basename(path), objects=n, islands=len(islands),
               grounded_islands=sum(1 for x in islands if x['grounded']), floating_islands=floating)
    print("ISLAND %-20s objs=%d islands=%d grounded=%d floating=%d" % (
        res['file'], n, len(islands), res['grounded_islands'], len(floating)))
    for isl in floating[:20]:
        nm = isl['members']
        print("  FLOAT-ISL n=%d zmin=%.3f gap=%.4f nearest=%s members=%s" % (
            isl['size'], isl['zmin'], isl['aabb_gap_to_rest'], isl['nearest'], nm[:6] + (['...'] if len(nm)>6 else [])))
    return res

out = [audit(g) for g in GLBS]
json.dump(out, open(OUTJSON, 'w'), indent=1)
print("WROTE", OUTJSON)
