"""Geometry audit for a GLB (Blender Python).
Usage: blender --background --python audit_geo.py -- <in.glb> <out.json> [weld=1e-4]
Reports per-object: tris, verts, boundary edges, non-manifold edges, degenerate faces,
loose verts, connected components, bbox, z-range, material names; plus global node tree.
"""
import sys, os, json, math, bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
inp, outp = argv[0], argv[1]
WELD = float(argv[2]) if len(argv) > 2 else 1e-4

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
dg = bpy.context.evaluated_depsgraph_get()

def world_bbox(obj):
    mn = Vector((1e30,)*3); mx = Vector((-1e30,)*3)
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return [list(mn), list(mx)]

def analyze(obj, weld):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    # boundary/non-manifold on raw topology
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    # components on raw mesh
    visited = set(); comps = 0
    for v in bm.verts:
        if v.index in visited: continue
        comps += 1
        stack = [v]; visited.add(v.index)
        while stack:
            u = stack.pop()
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in visited:
                    visited.add(w.index); stack.append(w)
    # welded duplicate geometry: merge by distance in a copy for welded components + open edges
    bm2 = bmesh.new(); bm2.from_mesh(me)
    bmesh.ops.remove_doubles(bm2, verts=bm2.verts[:], dist=weld)
    w_boundary = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
    w_nonman = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
    visited = set(); w_comps = 0
    for v in bm2.verts:
        if v.index in visited: continue
        w_comps += 1
        stack = [v]; visited.add(v.index)
        while stack:
            u = stack.pop()
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in visited:
                    visited.add(w.index); stack.append(w)
    # pointing consistency: fraction of shared edges between faces traversed opposite
    bm2.faces.ensure_lookup_table()
    good = bad = 0
    for e in bm2.edges:
        if len(e.link_faces) == 2:
            f1, f2 = e.link_faces
            # find loop directions
            def dirn(f):
                for l in f.loops:
                    if l.edge == e:
                        return (l.vert.index, l.link_loop_next.vert.index)
                return None
            d1, d2 = dirn(f1), dirn(f2)
            if d1 is None or d2 is None: continue
            if d1[0] == d2[1] and d1[1] == d2[0]: good += 1
            else: bad += 1
    bm.free(); bm2.free()
    return dict(tris=tris, verts=len(me.vertices), polys=len(me.polygons),
                boundary=boundary, nonmanifold=nonman, degenerate=degen, loose_verts=loose_v,
                components_raw=comps, welded_boundary=w_boundary, welded_nonmanifold=w_nonman,
                welded_components=w_comps, edge_dir_good=good, edge_dir_bad=bad,
                mats=[m.name if m else None for m in me.materials],
                bbox=world_bbox(obj), has_uv=len(me.uv_layers) > 0,
                uv_layers=[l.name for l in me.uv_layers])

def walk(o, depth=0, out=None):
    if out is None: out = []
    d = dict(name=o.name, type=o.type, parent=o.parent.name if o.parent else None,
             loc=[round(x,5) for x in o.location],
             rot=[round(math.degrees(x),3) for x in o.rotation_euler],
             scale=[round(x,5) for x in o.scale], depth=depth)
    if o.type == 'MESH' and o.data:
        d.update(analyze(o, WELD))
    out.append(d)
    for c in o.children:
        walk(c, depth+1, out)
    return out

nodes = []
for o in bpy.context.scene.objects:
    if o.parent is None:
        walk(o, 0, nodes)

# global
allmn = [1e30]*3; allmx = [-1e30]*3
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        bb = world_bbox(o)
        for i in range(3):
            allmn[i] = min(allmn[i], bb[0][i]); allmx[i] = max(allmx[i], bb[1][i])
tot = dict(tris=0, verts=0, boundary=0, nonmanifold=0, degenerate=0, welded_boundary=0, w_nonman=0)
for n in nodes:
    if n['type'] == 'MESH':
        tot['tris'] += n['tris']; tot['verts'] += n['verts']
        tot['boundary'] += n['boundary']; tot['nonmanifold'] += n['nonmanifold']
        tot['degenerate'] += n['degenerate']; tot['welded_boundary'] += n['welded_boundary']
        tot['w_nonman'] += n['welded_nonmanifold']
res = dict(file=os.path.basename(inp), bytes=os.path.getsize(inp), weld=WELD,
           n_objects=len(nodes), n_meshes=sum(1 for n in nodes if n['type'] == 'MESH'),
           totals=tot, bbox_blender=[allmn, allmx], nodes=nodes)
os.makedirs(os.path.dirname(outp), exist_ok=True)
json.dump(res, open(outp, 'w'), indent=1)
print("AUDIT_DONE", os.path.basename(inp), tot)
