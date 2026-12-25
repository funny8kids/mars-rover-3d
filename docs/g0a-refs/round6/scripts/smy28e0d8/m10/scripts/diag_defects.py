"""Detailed defect diagnostics: degenerate faces (with coords), non-manifold edges, and
pairwise object clearance/overlap using BVH trees. Blender Python.
Usage: blender --background --python diag_defects.py -- <in.glb> <out.json> [groupNode]
"""
import sys, os, json, math, bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
inp, outp = argv[0], argv[1]
GROUP = argv[2] if len(argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)

def descendants(o):
    out = [o]
    for c in o.children: out += descendants(c)
    return out

objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if GROUP:
    r = bpy.data.objects.get(GROUP)
    if r is None:
        r = next(o for o in bpy.data.objects if o.name == GROUP or o.name.startswith(GROUP + '.'))
    gs = set(descendants(r))
    objs = [o for o in objs if o in gs]

def world_tris(obj):
    me = obj.data
    me.calc_loop_triangles()
    mw = obj.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    return verts, tris

res = {"file": os.path.basename(inp), "objects": {}, "pairs": []}
trees = {}
for o in objs:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    mw = o.matrix_world
    degen = []
    for f in bm.faces:
        a = f.calc_area()
        if a < 1e-10:
            c = mw @ f.calc_center_median()
            degen.append(dict(fi=f.index, area=a, nverts=len(f.verts),
                              c=[round(x, 5) for x in c],
                              zc=round((mw @ f.calc_center_median()).z, 5)))
    # non-manifold: edges with >2 faces, after welding within object
    bm2 = bmesh.new(); bm2.from_mesh(me)
    bmesh.ops.remove_doubles(bm2, verts=bm2.verts[:], dist=1e-4)
    bm2.edges.ensure_lookup_table(); bm2.faces.ensure_lookup_table()
    nm = []
    for e in bm2.edges:
        if len(e.link_faces) > 2:
            c = mw @ ((e.verts[0].co + e.verts[1].co) / 2)
            nm.append(dict(c=[round(x, 4) for x in c], nfaces=len(e.link_faces)))
    # loose geometry
    loose = sum(1 for v in bm2.verts if not v.link_edges)
    # z range / xy range in world
    vs = [mw @ v.co for v in me.vertices]
    zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    res["objects"][o.name] = dict(tris=sum(max(1, len(f.verts)-2) for f in bm.faces),
                                  degen=len(degen), degen_sample=degen[:12],
                                  welded_nonman=len(nm), nm_sample=nm[:8], loose=loose,
                                  z=[round(zmin,4), round(zmax,4)], mats=[m.name if m else None for m in me.materials])
    bm.free(); bm2.free()
    verts, tris = world_tris(o)
    try:
        trees[o.name] = BVHTree.FromPolygons(verts, tris, epsilon=0.0)
    except Exception as e:
        print("BVH_FAIL", o.name, e)

names = list(trees.keys())
for i in range(len(names)):
    for j in range(i+1, len(names)):
        a, b = names[i], names[j]
        ta, tb = trees[a], trees[b]
        ov = ta.overlap(tb)
        # min distance: sample b vertices against a tree + a verts against b
        md = 1e9
        me_b = bpy.data.objects[b].data; me_a = bpy.data.objects[a].data
        mwb = bpy.data.objects[b].matrix_world; mwa = bpy.data.objects[a].matrix_world
        for v in me_b.vertices:
            w = mwb @ v.co
            r = ta.find_nearest(w, 10.0)
            if r and r[3] is not None and r[3] < md: md = r[3]
        for v in me_a.vertices:
            w = mwa @ v.co
            r = tb.find_nearest(w, 10.0)
            if r and r[3] is not None and r[3] < md: md = r[3]
        res["pairs"].append(dict(a=a, b=b, overlap_tri_pairs=len(ov), min_dist=round(md, 5)))

json.dump(res, open(outp, 'w'), indent=1)
print("DIAG_DONE", os.path.basename(inp), "objs", len(res["objects"]), "degen", sum(v['degen'] for v in res['objects'].values()),
      "nm", sum(v['welded_nonman'] for v in res['objects'].values()))
