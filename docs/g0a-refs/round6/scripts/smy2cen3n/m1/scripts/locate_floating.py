# Locate the m2 'floating_components' (global welded components with gap > gap_tol and minz > ground_eps)
# and report member triangles/objects + nearest other component.
# usage: blender --background --python locate_floating.py -- <glb>
import bpy, bmesh, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs-mns)[i] for i in range(3))
weld_eps = max(1e-5, size*2e-5)
gap_tol = max(0.003, size*0.002)
ground_eps = max(0.005, size*0.0015)
search_r = max(0.02, size*0.012)
print('size', size, 'gap_tol', gap_tol, 'ground_eps', ground_eps, 'search_r', search_r)

# gather world tris per object after per-object weld (same as audit)
all_tris = []
for oi, o in enumerate(meshes):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        vs = [v.co.copy() for v in f.verts]
        for i in range(1, len(vs)-1):
            if ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5 > 0:
                all_tris.append((vs[0], vs[i], vs[i+1], oi, f.index))
    bm.free()
print('all_tris', len(all_tris))

eps = max(1e-4, size*2e-4)
vkey = {}
vid = []
for t in all_tris:
    ids = []
    for p in t[:3]:
        k = (round(p.x/eps), round(p.y/eps), round(p.z/eps))
        if k not in vkey: vkey[k] = len(vkey)
        ids.append(vkey[k])
    vid.append(ids)
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
for ids in vid:
    union(ids[0], ids[1]); union(ids[0], ids[2])
comps = {}
for ti, ids in enumerate(vid):
    comps.setdefault(find(ids[0]), []).append(ti)
print('n_global_comps', len(comps))

# bvh helper per comp
def make_bvh(tlist):
    verts = []; polys = []
    for ti in tlist:
        a, b, c = all_tris[ti][:3]
        k = len(verts); verts.extend((a, b, c)); polys.append((k, k+1, k+2))
    return BVHTree.FromPolygons(verts, polys)

comp_list = []
for r, tl in comps.items():
    pts = []
    mn = [1e9]*3; mx = [-1e9]*3
    for ti in tl:
        for p in all_tris[ti][:3]:
            for k in range(3):
                mn[k] = min(mn[k], p[k]); mx[k] = max(mx[k], p[k])
    comp_list.append(dict(root=r, tlist=tl, mn=mn, mx=mx))
# all bvh
bvhs_all = {}
def get_bvh(r):
    if r not in bvhs_all:
        bvhs_all[r] = make_bvh(comps[r])
    return bvhs_all[r]

for c in comp_list:
    r = c['root']; tl = c['tlist']
    minz = c['mn'][2]
    grounded = minz <= ground_eps
    if grounded: continue
    # nearest over all other comps using vertices+centroids
    qpts = []
    step = max(1, len(tl) // 400)
    for ti in tl[::step]:
        a, b, cc = all_tris[ti][:3]
        qpts.extend([a, b, cc, (a+b+cc)/3.0])
    best = 1e9; best_info = None
    # build candidate bvh lazily
    for c2 in comp_list:
        r2 = c2['root']
        if r2 == r: continue
        # bbox reject
        if all(c['mx'][k] + search_r < c2['mn'][k] or c2['mx'][k] + search_r < c['mn'][k] for k in range(3)):
            continue
        bvh = get_bvh(r2)
        for p in qpts:
            loc, nrm, idx, dist = bvh.find_nearest(p, search_r)
            if loc is not None and dist < best:
                best = dist; best_info = (r2, loc.copy(), idx)
    if best > gap_tol:
        objs = {}
        for ti in tl:
            oi = all_tris[ti][3]
            objs[meshes[oi].name] = objs.get(meshes[oi].name, 0) + 1
        print('FLOAT tris=%d minz=%.4f gap=%.4f bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f] objs=%s' % (
            len(tl), minz, best if best < 1e8 else -1, *c['mn'], *c['mx'], objs))
        if best_info:
            r2, loc, idx = best_info
            # identify nearest object of r2
            o2 = {}
            for ti in comps[r2]:
                name = meshes[all_tris[ti][3]].name
                o2[name] = o2.get(name, 0) + 1
            print('   nearest comp tris=%d objs=%s at %s' % (len(comps[r2]), o2, [round(v,3) for v in loc]))
