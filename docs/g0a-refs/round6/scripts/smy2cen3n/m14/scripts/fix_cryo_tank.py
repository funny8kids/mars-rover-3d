# WP-R14 cryo_tank.glb geometry repair (run inside headless Blender; pure array surgery).
# Fixes (world Blender frame = glTF node local + translation [-0.081025, 0.25, 0.42], y-up->z-up):
#   A. platform rail/skirt/edge-beam near-coplanar stacks (m2 visible coplanar 0.0449 m2):
#      - dark_panel rails N/S nudged 12 mm inward (off the steel stair stringers, 11-13 mm clear)
#      - dark_panel east rail raised 12 mm (off the N/S rail caps + skirt top)
#      - steel east edge beam nudged 12 mm in -y (off the dark skirt outer walls, 12 mm clear)
#      - lamp mast foot ring raised 10 mm inside its base (off the base bottom disc)
#   B. flange pipe stub pushed 10 mm outward off the flange face (0.0062 m2)
#   C. 8 base gusset feet: top dust cap lowered 13 mm (off the base ring top, 10.5 mm clear) (0.0184 m2)
#   D. white arc placard trimmed 40 mm at the top so its inner facet clears the shell band at z 2.405..2.455 (0.0016 m2)
#   E. 2 floating red chevrons (m2 float 2, gap 22.1 / 23.6 mm) translated along the exact
#      nearest vector into the backing panel (2 mm seated) -> float 0
# Nodes / materials / normals untouched; all unmodified vertices keep their exact float32 bytes.
# Run: PYTHONHASHSEED=0 blender --background --python fix_cryo_tank.py -- <in.glb> <out.glb>
import bpy, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbpatch_m14 as GP

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
J, BIN = GP.read_glb(SRC)
nodes = J['nodes']
assert [n.get('name') for n in nodes] == ['cryo_body', 'cryo_tank'], [n.get('name') for n in nodes]
assert nodes[1].get('children') == [0]
assert 'rotation' not in nodes[0] and 'scale' not in nodes[0] and 'matrix' not in nodes[0]
tr = np.array(nodes[0].get('translation', [0, 0, 0]), dtype=np.float64)
mesh_i = nodes[0]['mesh']
mesh = J['meshes'][mesh_i]
prims = mesh['primitives']
matnames = [J['materials'][p['material']]['name'] for p in prims]
print('cryo prims', len(prims), 'translation', tr.tolist())

# ---- load all primitives ----
P = []   # per prim float32 (V,3) local
N = []
I = []   # per prim int64 (T,3) local vertex ids
for p in prims:
    assert p['attributes'].get('NORMAL') is not None and 'TEXCOORD_0' not in p['attributes']
    P.append(GP.accessor_array(J, BIN, p['attributes']['POSITION']).astype(np.float32))
    N.append(GP.accessor_array(J, BIN, p['attributes']['NORMAL']).astype(np.float32))
    I.append(GP.accessor_array(J, BIN, p['indices']).astype(np.int64).reshape(-1, 3))

def w_from_l(pl):
    """local glTF (n,3) -> world Blender (n,3): (x+tx, -(z+tz), y+ty)"""
    out = np.empty_like(pl, dtype=np.float64)
    out[:, 0] = pl[:, 0] + tr[0]
    out[:, 1] = -(pl[:, 2] + tr[2])
    out[:, 2] = pl[:, 1] + tr[1]
    return out

def l_from_w(pw):
    out = np.empty_like(pw, dtype=np.float64)
    out[:, 0] = pw[:, 0] - tr[0]
    out[:, 1] = pw[:, 2] - tr[1]
    out[:, 2] = -pw[:, 1] - tr[2]
    return out

WP = [w_from_l(p.astype(np.float64)) for p in P]   # world positions per prim
# global triangle table: (prim, local tri idx, 3 raw (prim,vid) refs, world coords)
TR = []
for pi in range(len(prims)):
    for ti, idx in enumerate(I[pi]):
        TR.append((pi, ti, idx, WP[pi][idx]))
print('total tris', len(TR))
allw = np.concatenate([w_from_l(P[pi]) for pi in range(len(prims))])
size = float(max((allw.max(0) - allw.min(0))))
print('world bbox', allw.min(0).round(5).tolist(), allw.max(0).round(5).tolist(), 'size', round(size, 5))

# ---- weld + union-find components (eps = size*2e-5 = m2 per-object weld) ----
eps = max(1e-5, size * 2e-5)
par = {}
def find(a):
    while par.setdefault(a, a) != a:
        par[a] = par[par[a]]
        a = par[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        par[ra] = rb
def vkey(p):
    return (round(float(p[0]) / eps), round(float(p[1]) / eps), round(float(p[2]) / eps))
tri_keys = []
for (pi, ti, idx, wtri) in TR:
    ks = [vkey(wtri[k]) for k in range(3)]
    union(ks[0], ks[1]); union(ks[0], ks[2])
    tri_keys.append(ks)
tri_roots = [find(ks[0]) for ks in tri_keys]
comp_tris = {}
for g, r in enumerate(tri_roots):
    comp_tris.setdefault(r, []).append(g)
root_of_g = tri_roots
print('components', len(comp_tris))

def comp_info(r):
    gs = comp_tris[r]
    pts = np.concatenate([TR[g][3] for g in gs])
    mats = sorted(set(matnames[TR[g][0]] for g in gs))
    return dict(r=r, n=len(gs), mn=pts.min(0), mx=pts.max(0), mats=mats, pts=pts)

def select(pred, expect, label):
    got = []
    for r in comp_tris:
        info = comp_info(r)
        if pred(info):
            got.append(info)
    print('SELECT %-14s -> %d comps (expect %d): %s' % (label, len(got), expect,
          [(g['n'], g['mats'], g['mn'].round(3).tolist(), g['mx'].round(3).tolist()) for g in got]))
    assert len(got) == expect, 'selection mismatch for ' + label
    return got

def bbox_is(info, mn, mx, tol=0.0015):
    return bool(np.all(np.abs(info['mn'] - np.array(mn)) <= tol) and np.all(np.abs(info['mx'] - np.array(mx)) <= tol))

# ---- component picks ----
D_railN = select(lambda c: c['n'] == 12 and 'dark_panel' in c['mats'] and bbox_is(c, [1.529, 0.415, 7.52], [2.629, 0.465, 7.66]), 1, 'D_railN')[0]
D_railS = select(lambda c: c['n'] == 12 and 'dark_panel' in c['mats'] and bbox_is(c, [1.529, -1.305, 7.52], [2.629, -1.255, 7.66]), 1, 'D_railS')[0]
D_edge  = select(lambda c: c['n'] == 12 and 'dark_panel' in c['mats'] and bbox_is(c, [2.574, -1.28, 7.52], [2.624, 0.44, 7.66]), 1, 'D_edge')[0]
S_end   = select(lambda c: c['n'] == 12 and 'steel' in c['mats'] and bbox_is(c, [2.5915, -1.28, 7.34], [2.6665, 0.44, 7.54]), 1, 'S_endplate')[0]
S_mast  = select(lambda c: c['n'] == 28 and c['mats'] == ['steel'] and bbox_is(c, [2.334, 0.125, 7.47], [2.504, 0.295, 7.62]), 1, 'S_lamp_mast')[0]
B_stub  = select(lambda c: c['n'] == 36 and 'steel' in c['mats'] and bbox_is(c, [-0.125, 1.414, 4.654], [-0.037, 1.552, 4.746], 0.002), 1, 'B_stub')[0]
LEGS = select(lambda c: c['n'] == 28 and c['mn'][2] < 0.19 and c['mx'][2] > 0.719 and c['mx'][0] - c['mn'][0] < 0.4
              and abs((c['mx'][0] - c['mn'][0]) - (c['mx'][1] - c['mn'][1])) < 0.06
              and any(m in c['mats'] for m in ('worn_metal', 'cryo_insul')) and 'dust_mars' in c['mats'],
              8, 'base_legs')
PLACARD = select(lambda c: c['n'] == 100 and c['mats'] == ['hull_white'] and bbox_is(c, [-1.009, 1.183, 1.97], [-0.381, 1.427, 2.43], 0.002), 1, 'placard')[0]
CH_A = select(lambda c: c['n'] == 20 and c['mats'] == ['acc_red'] and bbox_is(c, [-2.2287, 0.9119, 1.5095], [-1.9185, 1.0661, 1.5446], 0.002), 1, 'chevron_top')[0]
CH_B = select(lambda c: c['n'] == 20 and c['mats'] == ['acc_red'] and bbox_is(c, [-2.1636, 0.9119, 1.3554], [-1.8533, 1.0661, 1.3905], 0.002), 1, 'chevron_bot')[0]
RAIL = select(lambda c: c['n'] == 12 and c['mats'] == ['cryo_insul', 'dust_mars', 'worn_metal'] and bbox_is(c, [-1.7714, 0.2626, 1.04], [-1.7394, 0.2881, 7.76], 0.002), 1, 'conduit_rail')[0]

# ---- mutation bookkeeping: raw vertex (prim, vid) -> new world position ----
moves = {}   # (prim, vid) -> (old_world np.array, new_world np.array)

def comp_raw_verts(info):
    vs = set()
    for g in comp_tris[info['r']]:
        pi, ti, idx, _ = TR[g]
        for k in range(3):
            vs.add((pi, int(idx[k])))
    return vs

def apply_translate(info, delta, label):
    dv = np.array(delta, dtype=np.float64)
    nv = 0
    for (pi, vi) in comp_raw_verts(info):
        old = w_from_l(P[pi][vi:vi + 1].astype(np.float64))[0]
        new = old + dv
        moves[(pi, vi)] = (old, new)
        nv += 1
    print('MOVE %-14s %d verts by %s' % (label, nv, dv.tolist()))

def apply_filtered(info, mask_fn, delta, label):
    dv = np.array(delta, dtype=np.float64)
    nv = 0
    for (pi, vi) in comp_raw_verts(info):
        old = w_from_l(P[pi][vi:vi + 1].astype(np.float64))[0]
        if mask_fn(old):
            moves[(pi, vi)] = (old, old + dv)
            nv += 1
    print('MOVE %-14s %d verts by %s' % (label, nv, dv.tolist()))
    assert nv > 0

apply_translate(D_railN, [0, -0.012, 0], 'D_railN')
apply_translate(D_railS, [0, -0.012, 0], 'D_railS')
apply_translate(D_edge,  [0, 0, +0.012], 'D_edge')
apply_translate(S_end,   [0, -0.012, 0], 'S_endplate')
apply_filtered(S_mast, lambda p: p[2] < 7.471, [0, 0, +0.010], 'S_lamp_mast')
apply_translate(B_stub,  [0, +0.010, 0], 'B_stub')
for i, leg in enumerate(LEGS):
    apply_filtered(leg, lambda p: p[2] > 0.719, [0, 0, -0.013], 'leg%d' % i)
apply_filtered(PLACARD, lambda p: p[2] > 2.42, [0, 0, -0.040], 'placard')
# vertical conduit rail: nudge 5.5 mm radially outward (away from the 4 steel bands it hovers 4.07 mm over)
apply_translate(RAIL, [-0.005082, +0.002112, 0.0], 'conduit_rail')

# ---- floating chevrons: exact closest-point shift into the backing panel ----
def closest_on_tri(P0, a, b, c):
    """Ericson: closest point Q on triangle (a,b,c) to P0; returns (Q, dist)."""
    ab = b - a; ac = c - a; ap = P0 - a
    d1 = ap.dot(ab); d2 = ap.dot(ac)
    if d1 <= 0 and d2 <= 0:
        q = a
    else:
        bp = P0 - b
        d3 = bp.dot(ab); d4 = bp.dot(ac)
        if d3 >= 0 and d4 <= d3:
            q = b
        else:
            vc = d1 * d4 - d3 * d2
            if vc <= 0 and d1 >= 0 and d3 <= 0:
                v = d1 / (d1 - d3)
                q = a + v * ab
            else:
                cp = P0 - c
                d5 = cp.dot(ab); d6 = cp.dot(ac)
                if d6 >= 0 and d5 <= d6:
                    q = c
                else:
                    vb = d5 * d2 - d1 * d6
                    if vb <= 0 and d2 >= 0 and d6 <= 0:
                        w = d2 / (d2 - d6)
                        q = a + w * ac
                    else:
                        va = d3 * d6 - d5 * d4
                        if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
                            w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
                            q = b + w * (c - b)
                        else:
                            denom = 1.0 / (va + vb + vc)
                            v = vb * denom; w = vc * denom
                            q = a + ab * v + ac * w
    return q, float(np.linalg.norm(P0 - q))

def chevron_shift(info, label):
    # candidate host triangles: any other comp whose bbox is within 0.25 m of this comp bbox
    mn = info['mn'] - 0.05; mx = info['mx'] + 0.05
    host = []
    for g in range(len(TR)):
        if root_of_g[g] == info['r']:
            continue
        w = TR[g][3]
        if np.all(w.max(0) >= mn) and np.all(w.min(0) <= mx):
            host.append(w)
    assert host, 'no host candidates'
    # dense samples on chevron surface
    samples = []
    for g in comp_tris[info['r']]:
        w = TR[g][3]
        for u in range(5):
            for v in range(5 - u):
                uu = u / 4.0; vv = v / 4.0
                samples.append(w[0] * (1 - uu - vv) + w[1] * uu + w[2] * vv)
    best = (1e9, None, None)
    for sp in samples:
        for w in host:
            q, d = closest_on_tri(sp, w[0], w[1], w[2])
            if d < best[0]:
                best = (d, sp, q)
    dist, P0, Q = best
    dvec = Q - P0
    nrm = np.linalg.norm(dvec)
    shift = dvec / nrm * (nrm + 0.002)   # seat 2 mm into the host
    print('CHEVRON %-12s host tris %d samples %d nearest %.5f at P=%s Q=%s shift=%s |%.5f|' % (
        label, len(host), len(samples), dist, P0.round(4).tolist(), Q.round(4).tolist(), shift.round(5).tolist(), float(np.linalg.norm(shift))))
    apply_translate(info, shift, 'shift_' + label)

chevron_shift(CH_A, 'top')
chevron_shift(CH_B, 'bottom')

# ---- write moves back into float32 primitive arrays ----
Pout = [p.copy() for p in P]
for (pi, vi), (old, new) in moves.items():
    loc = l_from_w(new.reshape(1, 3))[0]
    Pout[pi][vi] = np.array(loc, dtype='<f4')
print('total moved raw vertices', len(moves))

# ---- rebuild primitives (same order/materials); normals + indices verbatim ----
gp = []
for pi, p in enumerate(prims):
    gp.append(dict(mat_index=p['material'], pos=Pout[pi], nrm=N[pi], uv=None, idx=I[pi].reshape(-1),
                   mode=p.get('mode', 4)))
J, BIN = GP.set_mesh_prims(J, BIN, mesh_i, gp)
J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
print('CRYOFIX tris', sum(J['accessors'][q['indices']]['count'] // 3 for q in J['meshes'][mesh_i]['primitives']),
      'bytes', os.path.getsize(OUT))
