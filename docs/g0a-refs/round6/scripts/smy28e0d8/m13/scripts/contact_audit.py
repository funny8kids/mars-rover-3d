# Contact / floating-part audit: per object, nearest-contact distance to the rest of the asset.
# Run: blender --background --python scripts/contact_audit.py -- <abs.glb> [out.json]
import bpy, sys, os, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()

def world_geo(o):
    oe = o.evaluated_get(deps); me = oe.to_mesh()
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    ps = [tuple(p.vertices) for p in me.polygons]
    names = [o.name]
    oe.to_mesh_clear()
    return vs, ps

objs = [o for o in bpy.data.objects if o.type == 'MESH']
geo = {}
for o in objs:
    vs, ps = world_geo(o)
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    geo[o.name] = dict(vs=vs, ps=ps, bvh=BVHTree.FromPolygons(vs, ps, all_triangles=False), mn=mn, mx=mx)

def aabb_gap(a, b):
    g = 0.0
    for i in range(3):
        d = max(a['mn'][i] - b['mx'][i], b['mn'][i] - a['mx'][i], 0.0)
        g = max(g, d)
    return g

res = []
names = list(geo)
for i, ni in enumerate(names):
    gi = geo[ni]
    best = 1e9; bestj = None; best_kind = None
    for j, nj in enumerate(names):
        if i == j: continue
        gj = geo[nj]
        if aabb_gap(gi, gj) > best: continue
        ov = gi['bvh'].overlap(gj['bvh'])
        if ov:
            best = 0.0; bestj = nj; best_kind = 'intersect'; break
        # nearest distance between vertices and other bvh
        d = 1e9
        for v in gi['vs']:
            loc, nrm, idx, dist = gj['bvh'].find_nearest(v)
            if dist is not None and dist < d:
                d = dist
        # and other verts to gi bvh (for cases where i is large)
        if d > 0:
            for v in gj['vs']:
                loc, nrm, idx, dist = gi['bvh'].find_nearest(v)
                if dist is not None and dist < d:
                    d = dist
        if d < best:
            best = d; bestj = nj; best_kind = 'gap'
    res.append(dict(name=ni, min_dist=round(best, 5), nearest=bestj, kind=best_kind,
                    bbox=[[round(x,3) for x in gi['mn']], [round(x,3) for x in gi['mx']]]))
res.sort(key=lambda r: -r['min_dist'])
asset = os.path.splitext(os.path.basename(GLB))[0]
print("CONTACT", asset, "objects", len(res), "floating(>2mm)", sum(1 for r in res if r['min_dist'] > 0.002),
      "isolated(>1cm)", sum(1 for r in res if r['min_dist'] > 0.01))
for r in res:
    if r['min_dist'] > 0.002:
        print("  GAP %-28s %.4f m  nearest=%s  bbox=%s" % (r['name'], r['min_dist'], r['nearest'], r['bbox']))
if OUT:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w'), indent=1)
