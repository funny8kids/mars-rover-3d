# Blender-side geometry audit for a GLB: per-object health + inter-part contact graph.
# Run: PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python scripts/geo_audit.py -- <in.glb> <out.json> [<out.md>]
import bpy, bmesh, sys, json, math, os, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, OUTJ = argv[0], argv[1]
OUTM = argv[2] if len(argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

objs = [o for o in bpy.data.objects if o.type == 'MESH']
data = []
for o in objs:
    me = o.data
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
    raw_verts = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    nv, ne, nf = len(bm.verts), len(bm.edges), len(bm.faces)
    ntris = sum(max(0, len(f.verts) - 2) for f in bm.faces)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    loose_e = sum(1 for e in bm.edges if len(e.link_faces) == 0)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    seen = set(); comps = 0
    for v in bm.verts:
        if v.index in seen: continue
        comps += 1; stack = [v]; seen.add(v.index)
        while stack:
            x = stack.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); stack.append(y)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    mn = [min(xs), min(ys), min(zs)]; mx = [max(xs), max(ys), max(zs)]
    vol = round(bm.calc_volume(signed=True), 9) if boundary == 0 and nonman == 0 else None
    mats = [m.name if m else None for m in me.materials]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    verts = [tuple(v.co) for v in bm.verts]
    tree = BVHTree.FromPolygons(verts, faces, all_triangles=False, epsilon=0.0)
    step = max(1, len(verts) // 160)
    sample = verts[::step]
    data.append(dict(name=o.name, mesh=me.name, raw_verts=raw_verts, verts=nv, tris=ntris, faces=nf, boundary=boundary,
                     nonmanifold=nonman, loose_edges=loose_e, loose_verts=loose_v, degenerate=deg,
                     components=comps, bbox=[mn, mx], mats=mats, size=[mx[i]-mn[i] for i in range(3)],
                     center=[(mx[i]+mn[i])/2 for i in range(3)], signed_volume=vol,
                     _tree=tree, _sample=sample))
    bm.free()

n = len(data)
def bbox_gap(a, b):
    g = 0.0
    for i in range(3):
        d = max(a['bbox'][0][i] - b['bbox'][1][i], b['bbox'][0][i] - a['bbox'][1][i], 0.0)
        g = max(g, d)
    return g

contacts = []
for i in range(n):
    for j in range(i+1, n):
        A, B = data[i], data[j]
        g = bbox_gap(A, B)
        if g > 0.02: continue
        ov = A['_tree'].overlap(B['_tree'])
        best = 1e9
        if ov: best = 0.0
        else:
            for (S, T) in ((A, B), (B, A)):
                tree = T['_tree']
                for co in S['_sample']:
                    loc, nor, idx, dist = tree.find_nearest(co, 1.0)
                    if loc is not None and dist < best: best = dist
        contacts.append(dict(a=A['name'], b=B['name'], overlap_pairs=len(ov), min_dist=round(best, 5)))

# neighbor map
nbr = {d['name']: [] for d in data}
for c in contacts:
    if c['overlap_pairs'] > 0:
        nbr[c['a']].append((c['b'], 'touch', c['overlap_pairs']))
        nbr[c['b']].append((c['a'], 'touch', c['overlap_pairs']))
    elif c['min_dist'] < 0.02:
        nbr[c['a']].append((c['b'], 'near', c['min_dist']))
        nbr[c['b']].append((c['a'], 'near', c['min_dist']))

for d in data:
    ns = nbr[d['name']]
    d['neighbors'] = len(ns)
    d['nearest_touch'] = sorted([x[1:] for x in ns], key=lambda t: t[1])[:1]
    # nearest non-contact distance to any other object within 0.35m
    best = 1e9; bn = None
    for e in data:
        if e is d: continue
        for co in d['_sample']:
            loc, nor, idx, dist = e['_tree'].find_nearest(co, min(0.5, best))
            if loc is not None and dist < best:
                best = dist; bn = e['name']
    d['float_gap'] = round(best, 4)
    d['float_nearest'] = bn

gmin = [min(d['bbox'][0][i] for d in data) for i in range(3)]
gmax = [max(d['bbox'][1][i] for d in data) for i in range(3)]
summary = dict(src=SRC, objects=len(data), tris=sum(d['tris'] for d in data),
               verts=sum(d['verts'] for d in data),
               boundary=sum(d['boundary'] for d in data),
               nonmanifold=sum(d['nonmanifold'] for d in data),
               degenerate=sum(d['degenerate'] for d in data),
               loose_verts=sum(d['loose_verts'] for d in data),
               bbox=[gmin, gmax], size=[gmax[i]-gmin[i] for i in range(3)],
               materials=sorted({m for d in data for m in d['mats'] if m}))
for d in data:
    for k in ('_tree', '_sample'): d.pop(k, None)
res = dict(summary=summary, objects=data, contacts=contacts)
os.makedirs(os.path.dirname(os.path.abspath(OUTJ)), exist_ok=True)
with open(OUTJ, 'w') as f: json.dump(res, f, indent=1)

if OUTM:
    lines = ["# geo audit %s" % os.path.basename(SRC), "",
             "objs=%d tris=%d verts=%d boundary=%d nonmanifold=%d degenerate=%d bbox=%s" % (
                 summary['objects'], summary['tris'], summary['verts'], summary['boundary'],
                 summary['nonmanifold'], summary['degenerate'],
                 [[round(v,4) for v in g] for g in summary['bbox']]), "",
             "| obj | tris | bnd | nonm | deg | comp | size (x,y,z) | center | float_gap | float_near | touch |",
             "|---|---:|---:|---:|---:|---:|---|---|---:|---|---:|"]
    for d in sorted(data, key=lambda d: -d['float_gap']):
        lines.append("| %s | %d | %d | %d | %d | %d | %.3f,%.3f,%.3f | %.3f,%.3f,%.3f | %.4f | %s | %d |" % (
            d['name'], d['tris'], d['boundary'], d['nonmanifold'], d['degenerate'], d['components'],
            *d['size'], *d['center'], d['float_gap'], d['float_nearest'], d['neighbors']))
    with open(OUTM, 'w') as f: f.write("\n".join(lines) + "\n")
print("GEO_AUDIT_DONE", SRC, "objs", summary['objects'], "tris", summary['tris'],
      "bnd", summary['boundary'], "deg", summary['degenerate'])
