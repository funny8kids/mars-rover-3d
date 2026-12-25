# Reproduce m2's global component + gap logic exactly (read-only), dump floating comps in detail.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUTJ = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
if size <= 0: size = 1.0
weld_eps = max(1e-5, size * 2e-5)
gap_tol = max(0.003, size * 0.002)
ground_eps = max(0.005, size * 0.0015)
print('size', size, 'gap_tol', gap_tol)

all_tris = []  # (a,b,c,oi)
obj_names = []
obj_tri_mat = []
for oi, o in enumerate(meshes):
    obj_names.append(o.name)
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    if weld_eps > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        vs = [v.co.copy() for v in f.verts]
        mat = me.materials[f.material_index].name if me.materials else '?'
        for i in range(1, len(vs) - 1):
            if ((vs[i] - vs[0]).cross(vs[i + 1] - vs[0])).length * 0.5 > 0:
                all_tris.append((vs[0], vs[i], vs[i + 1], oi, mat))
    bm.free()
print('all_tris', len(all_tris))

class UF:
    p = {}
    def find(self, a):
        p = self.p
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]; a = p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[ra] = rb
eps = max(1e-4, size * 2e-4)
vkey = {}; vid = []
for (a, b, c, _, _) in all_tris:
    ids = []
    for p in (a, b, c):
        k = (round(p.x / eps), round(p.y / eps), round(p.z / eps))
        if k not in vkey: vkey[k] = len(vkey)
        ids.append(vkey[k])
    vid.append(ids)
uf = UF()
for ids in vid:
    uf.union(ids[0], ids[1]); uf.union(ids[0], ids[2])
comps = {}
for ti, ids in enumerate(vid):
    r = uf.find(ids[0]); comps.setdefault(r, []).append(ti)
comp_list = []; comp_pts = {}
for r, tlist in comps.items():
    mn = [1e9]*3; mx = [-1e9]*3; pts = []; area = 0.0
    for ti in tlist:
        a, b, c, oi, mat = all_tris[ti]
        area += ((b - a).cross(c - a)).length * 0.5
        for p in (a, b, c):
            for k in range(3):
                mn[k] = min(mn[k], p[k]); mx[k] = max(mx[k], p[k])
            pts.append(p)
    step = max(1, len(pts) // 1500); pts = pts[::step]
    comp_pts[r] = pts
    comp_list.append(dict(root=r, tris=len(tlist), area=round(area, 5), min=[round(v,4) for v in mn], max=[round(v,4) for v in mx],
                          minz=round(mn[2],4), maxz=round(mx[2],4), cx=round((mn[0]+mx[0])/2,4), cy=round((mn[1]+mx[1])/2,4)))
comp_list.sort(key=lambda c: -c['tris'])
roots = [c['root'] for c in comp_list]
comp_of_tri = [0]*len(all_tris)
for ci, r in enumerate(roots):
    for ti in comps[r]: comp_of_tri[ti] = ci
bvh_verts = []; bvh_polys = []
for a, b, c, _, _ in all_tris:
    k = len(bvh_verts); bvh_verts.extend((a, b, c)); bvh_polys.append((k, k+1, k+2))
global_bvh = BVHTree.FromPolygons(bvh_verts, bvh_polys)
search_r = max(0.02, size * 0.012)
floating = []; gaps = []
comp_tris = {c['root']: comps[c['root']] for c in comp_list}
for ci, c in enumerate(comp_list):
    r = c['root']; pts = comp_pts[r]
    if len(pts) > 220:
        step = max(1, len(pts)//220); pts = pts[::step]
    qpts = list(pts); tl = comp_tris[r]
    if len(tl) <= 200:
        for ti in tl:
            a, b, c2, _, _ = all_tris[ti]; qpts.append((a+b+c2)/3.0)
    best = search_r + 1.0; penetrating = False
    for p in qpts:
        hits = global_bvh.find_nearest_range(p, min(best, search_r))
        for (co, nrm, idx, dist) in hits:
            if comp_of_tri[idx] != ci and dist < best: best = dist
    if best > gap_tol:
        ct = comp_tris[r]; cv = []; cp = []
        for ti in ct:
            a, b, c2, _, _ = all_tris[ti]; k0 = len(cv); cv.extend((a, b, c2)); cp.append((k0,k0+1,k0+2))
        cbvh = BVHTree.FromPolygons(cv, cp)
        ov = cbvh.overlap(global_bvh)
        for (ii, jj) in ov:
            if comp_of_tri[jj] != ci: penetrating = True; break
        if penetrating: best = 0.0
    gap = 0.0 if (penetrating or best <= 0.0) else (round(best,5) if best <= search_r else None)
    grounded = c['minz'] <= ground_eps
    rec = dict(ci=ci, **c, gap=gap, grounded=bool(grounded), penetrating=bool(penetrating))
    gaps.append(rec)
    if (not grounded) and best > gap_tol:
        # member tris details
        mem = []
        for ti in comp_tris[r]:
            a, b, c2, oi, mat = all_tris[ti]
            mem.append(dict(mat=mat, tri=[[round(x,4) for x in p] for p in (a,b,c2)]))
        rec['members'] = mem
        floating.append(rec)
floating.sort(key=lambda x: -x['tris'])
print('components', len(comp_list), 'floating', len(floating))
for f in floating:
    print('FLOAT ci', f['ci'], 'tris', f['tris'], 'gap', f['gap'], 'bbox', f['min'], f['max'], 'mats', sorted(set(m['mat'] for m in f['members'])))
# nearest gap candidates just above gap_tol too (for info)
cand = sorted([g for g in gaps if (not g['grounded']) and g['gap'] not in (None, 0.0)], key=lambda x: -x['gap'])
print('top ungrounded gaps:')
for g in cand[:15]:
    print('  ci', g['ci'], 'tris', g['tris'], 'gap', g['gap'], 'minz', g['minz'], 'bbox', g['min'], g['max'])
with open(OUTJ, 'w') as fp:
    json.dump(dict(floating=floating, gaps=gaps, n_components=len(comp_list)), fp)
