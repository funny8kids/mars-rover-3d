# Defect scan across all objects of a GLB (welded components):
#   - buried components (fully inside another closed component)
#   - loose/floating components (min gap to everything else > tol, min z > 0.02)
#   - coplanar up-facing overlapping faces (z-fight proxy)
#   - inverted closed shells (negative signed volume)
# usage: blender --background --python defect_scan.py -- <abs.glb> <out.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]
EPS = 1e-5
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

comps = []   # global list of dicts with bm-independent numpy data
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=EPS)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    parent = list(range(len(bm.verts)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a,b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    for e in bm.edges:
        union(e.verts[0].index, e.verts[1].index)
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.verts[0].index), []).append(f)
    for r, fs in groups.items():
        vs = list(set(v for f in fs for v in f.verts))
        co = np.array([v.co[:] for v in vs])
        vmap = {v.index: k for k, v in enumerate(vs)}
        # faces as triangles (local vertex indices into co)
        tris = []
        for f in fs:
            idx = [vmap[v.index] for v in f.verts]
            for k in range(1, len(idx)-1):
                tris.append([idx[0], idx[k], idx[k+1]])
        tris = np.array(tris, dtype=int)
        mats = sorted(set(f.material_index for f in fs))
        mnames = [o.material_slots[m].material.name if m < len(o.material_slots) and o.material_slots[m].material else str(m) for m in mats]
        ed = {}
        for f in fs:
            for e in f.edges: ed[e] = ed.get(e, 0) + 1
        closed = all(c >= 2 for c in ed.values()) and all(c == 2 for c in ed.values())
        # signed volume
        v0 = co[tris[:,0]]; v1 = co[tris[:,1]]; v2 = co[tris[:,2]]
        vol = float(np.sum(np.einsum('ij,ij->i', v0, np.cross(v1, v2))) / 6.0)
        area = float(np.sum(np.linalg.norm(np.cross(v1-v0, v2-v0), axis=1)) / 2.0)
        comps.append(dict(obj=o.name, nf=len(fs), tris=tris, co=co, closed=closed, vol=vol, area=area,
                          mn=co.min(0).tolist(), mx=co.max(0).tolist(), mats=mnames,
                          idx=len(comps)))
    bm.free()
print("SCAN comps", len(comps))

# --- inverted / degenerate closed shells
inv = [c for c in comps if c['closed'] and c['vol'] < -1e-9]
print("INVERTED closed shells:", len(inv))
for c in inv[:10]: print("   ", c['obj'], c['mats'], 'vol', round(c['vol'],4), 'area', round(c['area'],4), [round(x,2) for x in c['mn']], [round(x,2) for x in c['mx']])

# --- buried: component A fully inside closed component B with larger bbox
def point_in_comp_bvh(c):
    verts = [tuple(p) for p in c['co']]
    tris = [tuple(t) for t in c['tris']]
    return BVHTree.FromPolygons(verts, tris)
buried = []
# candidate by bbox containment
for i, a in enumerate(comps):
    mnA = np.array(a['mn']); mxA = np.array(a['mx'])
    for j, b in enumerate(comps):
        if i == j or not b['closed']: continue
        if b['area'] <= a['area'] * 0.5: continue
        mnB = np.array(b['mn']); mxB = np.array(b['mx'])
        if not (mnB[0] < mnA[0] and mnB[1] < mnA[1] and mnB[2] < mnA[2] and mxB[0] > mxA[0] and mxB[1] > mxA[1] and mxB[2] > mxA[2]):
            continue
        # test sample vertices inside B via ray casting
        bvh = point_in_comp_bvh(b)
        inside = 0
        pts = a['co'][::max(1, len(a['co'])//20)]
        for p in pts:
            # cast ray +x, count hits
            cnt = 0
            o = Vector(p) + Vector((1e-6, 0, 0))
            d = Vector((1, 0.0001, 0.0002))
            while True:
                hit = bvh.ray_cast(o, d)
                if hit[0] is None: break
                cnt += 1
                o = hit[0] + d * 1e-6
                if cnt > 50: break
            if cnt % 2 == 1: inside += 1
        if inside == len(pts):
            buried.append((i, j, inside, len(pts)))
print("BURIED comps:", len(buried))
for i, j, n, tot in buried[:40]:
    a, b = comps[i], comps[j]
    print(f"   A[{a['obj']} {','.join(a['mats'])} area{a['area']:.3f} x[{a['mn'][0]:.2f},{a['mx'][0]:.2f}] y[{a['mn'][1]:.2f},{a['mx'][1]:.2f}] z[{a['mn'][2]:.2f},{a['mx'][2]:.2f}]] inside B[{b['obj']} {','.join(b['mats'])} area{b['area']:.2f} z[{b['mn'][2]:.2f},{b['mx'][2]:.2f}]] ({n}/{tot})")

# --- floating: min distance from comp A to any other comp touching its bbox neighbourhood
from mathutils.bvhtree import BVHTree
mns = np.array([c['mn'] for c in comps]); mxs = np.array([c['mx'] for c in comps])
bvh_cache = {}
def get_bvh(j):
    if j not in bvh_cache:
        c = comps[j]
        bvh_cache[j] = BVHTree.FromPolygons([tuple(p) for p in c['co']], [tuple(t) for t in c['tris']])
    return bvh_cache[j]
floaters = []
for i, a in enumerate(comps):
    if a['mn'][2] < 0.025: continue        # grounded-ish
    if a['area'] < 0.004: continue
    d = np.maximum(0, np.maximum(mns - mxs[i], mns[i] - mxs))
    bdist = np.sqrt((d*d).sum(1)); bdist[i] = 1e9
    cand = np.where(bdist <= 0.06)[0]
    if len(cand) == 0:
        j = int(np.argmin(bdist)); floaters.append((i, j, float(bdist[j]))); continue
    pts = a['co'][::max(1, len(a['co'])//40)]
    best = 1e9
    for j in cand:
        bvh = get_bvh(int(j))
        for p in pts:
            hit = bvh.find_nearest(Vector(p))
            if hit[0] is not None and hit[3] < best: best = hit[3]
    if best > 0.012:
        j = int(cand[0])
        floaters.append((i, j, best))
print("FLOATERS (gap>12mm, minz>2.5cm, area>0.004):", len(floaters))
for i, j, dd in sorted(floaters, key=lambda t: -t[2])[:45]:
    a = comps[i]; b = comps[j]
    print(f"   gap {dd*1000:6.1f}mm A[{a['obj']} {','.join(a['mats'])} area{a['area']:.3f} x[{a['mn'][0]:.2f},{a['mx'][0]:.2f}] y[{a['mn'][1]:.2f},{a['mx'][1]:.2f}] z[{a['mn'][2]:.2f},{a['mx'][2]:.2f}]] nearest B[{b['obj']} {','.join(b['mats'])}]")

# --- coplanar up-facing overlaps (z-fight): same z (2mm), overlapping XY, both upward
faces = []
for c in comps:
    co = c['co']; tr = c['tris']
    v0 = co[tr[:,0]]; v1 = co[tr[:,1]]; v2 = co[tr[:,2]]
    n = np.cross(v1-v0, v2-v0)
    ln = np.linalg.norm(n, axis=1); ln[ln==0] = 1
    nz = n[:,2]/ln
    sel = nz > 0.985
    for k in np.where(sel)[0]:
        z = (v0[k,2]+v1[k,2]+v2[k,2])/3.0
        if abs(v0[k,2]-v1[k,2]) > 0.003 or abs(v0[k,2]-v2[k,2]) > 0.003: continue
        xs = [v0[k,0],v1[k,0],v2[k,0]]; ys = [v0[k,1],v1[k,1],v2[k,1]]
        faces.append((z, min(xs), max(xs), min(ys), max(ys), c['idx'], c['obj'], c['mats'], ln[k]/2.0))
print("UPFACES", len(faces))
pairs = []
faces.sort(key=lambda f: f[0])
for a in range(len(faces)):
    fa = faces[a]
    for b in range(a+1, len(faces)):
        fb = faces[b]
        if fb[0] - fa[0] > 0.0015: break
        if fa[5] == fb[5]: continue
        ox = min(fa[2], fb[2]) - max(fa[1], fb[1])
        oy = min(fa[4], fb[4]) - max(fa[3], fb[3])
        if ox > 0.005 and oy > 0.005:
            pairs.append((fa, fb, ox*oy))
print("COPLANAR up-face overlap pairs:", len(pairs))
seen = set()
for fa, fb, ov in sorted(pairs, key=lambda t: -t[2])[:40]:
    key = (fa[6], fb[6], round(fa[0],2))
    if key in seen: continue
    seen.add(key)
    print(f"   z={fa[0]:.3f} ov={ov:.3f} {fa[6]}[{','.join(fa[7])}] x[{fa[1]:.2f},{fa[2]:.2f}] y[{fa[3]:.2f},{fa[4]:.2f}] <> {fb[6]}[{','.join(fb[7])}] x[{fb[1]:.2f},{fb[2]:.2f}] y[{fb[3]:.2f},{fb[4]:.2f}]")
json.dump(dict(ncomp=len(comps), inverted=len(inv), buried=[(comps[i]['obj'], comps[j]['obj'], comps[i]['area']) for i,j,_,_ in buried],
               floaters=[(comps[i]['obj'], comps[i]['mats'], round(dd,4), comps[i]['mn'], comps[i]['mx']) for i,j,dd in floaters],
               coplanar=len(pairs)), open(OUT,'w'), indent=1)
