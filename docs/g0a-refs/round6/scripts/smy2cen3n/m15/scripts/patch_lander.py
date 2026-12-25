#!/usr/bin/env python3
"""WP-R15 lander surgical GLB patch (headless, deterministic, pure numpy).

Reads .scratch/latest/lander.glb, edits ONLY POSITION bytes (+ POSITION accessor min/max)
for three subsets of vertices, leaves NORMAL/UV/indices/materials/extensions/nodes byte-identical:
  1. nm=2 fix: the two 44-tri closed tank-line shells share 2 welded edges (4 faces per edge).
     Translate one shell's raw vertices by +1.0 mm in +X (inside the hull hub) so the audit weld
     (0.107 mm) no longer merges the two shells; each shell stays a closed manifold.
  2. coplanar z-fight fix (376 pairs / 0.1594 m2): 8 leg pins are 10-gon cylinders (r=0.036, L=0.34)
     placed in collinear pairs at +-0.13 along the leg tangent, overlapping 8 cm each (coincident
     cylindrical surfaces). Scale each pin along its own axis from 0.34 to 0.25 (centred), leaving a
     10 mm seam hidden inside the leg shoulder bracket (tangential half-width 0.15). Radial/cap
     normals are invariant under axial scaling, so stored normals remain exact.
  3. float fix: the bay hinge ring (100-tri torus, center builder (0.95,-1.44,2.14)) floats 50.0 mm
     from the bay opening edge (nearest surface x_b=0.815). Translate it -55 mm in X so its rim
     seats 5 mm into the bay cut wall. Pure translation -> normals unchanged.
Usage: python3 patch_lander.py <input.glb> <output.glb> [--no-hinge] [--no-pins] [--no-nm]
"""
import sys, os, json, struct, hashlib
from collections import defaultdict
import numpy as np

# Works both as `python3 patch_lander.py in out` and as a headless Blender script:
#   blender --background --python patch_lander.py -- in.glb out.glb
if '--' in sys.argv:
    argv = sys.argv[sys.argv.index('--') + 1:]
else:
    argv = sys.argv[1:]
SRC = argv[0]
DST = argv[1]
flags = set(argv[2:])
DO_NM = '--no-nm' not in flags
DO_PINS = '--no-pins' not in flags
DO_HINGE = '--no-hinge' not in flags
WELD = 5.363 * 2e-5  # m2 visual_audit weld_eps = size * 2e-5

def parse_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF' and ver == 2 and length == len(data)
    off = 12
    chunks = []
    while off < len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        chunks.append((ctype, data[off + 8: off + 8 + clen]))
        off += 8 + clen
    assert chunks[0][0] == 0x4E4F534A and chunks[1][0] == 0x004E4942
    j = json.loads(chunks[0][1])
    binc = bytearray(chunks[1][1])
    return j, binc

j, binc = parse_glb(SRC)
orig_binc = bytes(binc)
COMP = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def acc_offset_view(ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    assert bv.get('byteStride') in (None, 0, NCOMP[a['type']] * np.dtype(COMP[a['componentType']]).itemsize)
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return a, start

def read_acc(ai):
    a, start = acc_offset_view(ai)
    n = a['count']; c = NCOMP[a['type']]
    arr = np.frombuffer(binc, dtype=COMP[a['componentType']], count=n * c, offset=start)
    return arr.reshape(n, c) if c > 1 else arr

prims = j['meshes'][0]['primitives']
# --- concatenate positions in Blender vertex order (verified identical to importer order) ---
pos_list, idx_list, vert_off = [], [], []
vo = 0
for pr in prims:
    p = read_acc(pr['attributes']['POSITION']).astype(np.float32)
    pos_list.append(p)
    idx_list.append(read_acc(pr['indices']).astype(np.int64).reshape(-1, 3) + vo)
    vert_off.append((vo, p.shape[0], pr['attributes']['POSITION']))
    vo += p.shape[0]
V = np.concatenate(pos_list, axis=0).astype(np.float64)
T = np.concatenate(idx_list, axis=0)
NV, NT = V.shape[0], T.shape[0]
assert NV == 26688 and NT == 20292, (NV, NT)
mats = [j['materials'][pr['material']]['name'] for pr in prims]
tri_mat = np.concatenate([np.full(len(idx_list[i]), i) for i in range(len(prims))])

# --- weld raw vertices within WELD (union-find over spatial-hash neighbour pairs; no scipy) ---
cell = defaultdict(list)
for i in range(NV):
    k = tuple(np.floor(V[i] / WELD).astype(np.int64))
    cell[k].append(i)
par = np.arange(NV)
def find(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
for i in range(NV):
    kx, ky, kz = np.floor(V[i] / WELD).astype(np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for jj in cell.get((kx + dx, ky + dy, kz + dz), ()):
                    if jj <= i: continue
                    d = V[i] - V[jj]
                    if d[0] * d[0] + d[1] * d[1] + d[2] * d[2] <= WELD * WELD:
                        ra, rb = find(i), find(jj)
                        if ra != rb: par[rb] = ra
roots = np.array([find(i) for i in range(NV)])
uniq, wid = np.unique(roots, return_inverse=True)
NW = len(uniq)
# welded coords = mean of raw copies
sums = np.zeros((NW, 3)); cnt = np.zeros(NW)
np.add.at(sums, wid, V); np.add.at(cnt, wid, 1)
WV = sums / cnt[:, None]
TW = wid[T]  # (NT,3)

# --- welded edge -> faces ---
edge_faces = defaultdict(list)
for ti in range(NT):
    a, b, c = TW[ti]
    for u, v in ((a, b), (b, c), (c, a)):
        k = (u, v) if u < v else (v, u)
        edge_faces[k].append(ti)

print(f'raw verts {NV} welded {NW} tris {NT} edges {len(edge_faces)}')

# welded face adjacency + connected components (once)
adj = defaultdict(set)
for k, fs in edge_faces.items():
    for t1 in fs:
        for t2 in fs:
            if t1 != t2: adj[t1].add(t2)
rem = set(range(NT)); comps = []
while rem:
    t0 = min(rem); comp = {t0}; stack = [t0]
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in comp: comp.add(nb); stack.append(nb)
    rem -= comp; comps.append(comp)
print('welded connected components:', len(comps))

raw_tris = defaultdict(set)
for ti in range(NT):
    for v in T[ti]: raw_tris[int(v)].add(ti)
tris_of_raw = {v: raw_tris[v] for v in raw_tris}

# ============ 1. NM shells fix ============
if DO_NM:
    nm_edges = [k for k, fs in edge_faces.items() if len(fs) > 2]
    print('NM edges:', len(nm_edges), [(int(k[0]), int(k[1]), len(edge_faces[k])) for k in nm_edges])
    assert len(nm_edges) == 2 and all(len(edge_faces[k]) == 4 for k in nm_edges)
    comps0 = comps
    nm_set = set(nm_edges)
    adj_cut = defaultdict(set)
    for k, fs in edge_faces.items():
        if k in nm_set: continue
        for t1 in fs:
            for t2 in fs:
                if t1 != t2: adj_cut[t1].add(t2)
    hubs = [c for c in comps0 if any(ti in c for k in nm_edges for ti in edge_faces[k])]
    print('hubs containing NM edges:', len(hubs), [len(h) for h in hubs])
    for h in hubs:
        remh = set(h); shells = []
        while remh:
            t0 = min(remh); comp = {t0}; stack = [t0]
            while stack:
                cur = stack.pop()
                for nb in adj_cut[cur]:
                    if nb in h and nb not in comp: comp.add(nb); stack.append(nb)
            remh -= comp; shells.append(comp)
        print('  hub cut shells:', sorted(len(s) for s in shells))
        assert len(shells) == 2 and len(shells[0]) == len(shells[1]) == len(h) // 2
        raw_sets = []
        for s in shells:
            vs = set()
            for ti in s: vs.update(T[ti].tolist())
            raw_sets.append(vs)
        assert len(raw_sets[0] & raw_sets[1]) == 0, 'raw verts shared across shells'
        # each shell must be a closed manifold on its own
        for s in shells:
            ec = defaultdict(int)
            for ti in s:
                a, b, c = TW[ti]
                for u, v in ((a, b), (b, c), (c, a)):
                    ec[(u, v) if u < v else (v, u)] += 1
            assert all(x == 2 for x in ec.values()), 'shell not closed manifold'
        cent = [WV[list({v for ti in s for v in TW[ti]})].mean(axis=0) for s in shells]
        bi = 0 if cent[0][0] < cent[1][0] else 1
        move = sorted(raw_sets[bi])
        V[move] += np.array([0.001, 0.0, 0.0])
        print(f'  NM fix: hub {len(h)} tris -> shift shell {bi} ({len(shells[bi])} tris, {len(move)} raw verts) +1.0 mm X; centroid {cent[bi].round(4)}')

# ============ 2. leg pin overlap fix ============
if DO_PINS:
    # Blender coords for screening: B = (x, -z, y); builder frame = subtract OFF approx? Use audit world directly:
    # pins sit at Blender z 3.933..4.005 (builder z 2.324..2.396), radius from builder axis ~1.41..1.47, 36 tris.
    pin_comps = []
    OFF = np.array([0.640, 0.512, 1.609])
    for ci, c in enumerate(comps):
        if len(c) != 36: continue
        vs = sorted({v for ti in c for v in TW[ti]})
        pw = WV[vs]  # gltf coords
        B = np.stack([pw[:, 0], -pw[:, 2], pw[:, 1]], axis=1)  # blender coords
        if B[:, 2].min() < 3.92 or B[:, 2].max() > 4.02: continue
        bb = B - OFF
        rad = np.hypot(bb[:, 0], bb[:, 1]).mean()
        if not (1.35 < rad < 1.52): continue
        size = bb.max(0) - bb.min(0)
        if not (0.25 < size[0] < 0.33 and 0.25 < size[1] < 0.33 and 0.05 < size[2] < 0.09): continue
        mset = sorted(set(mats[tri_mat[ti]] for ti in c))
        if not set(mset) <= {'alu_bright', 'dust_mars'}: continue
        pin_comps.append((ci, c, vs, bb))
    print('pin components found:', len(pin_comps))
    assert len(pin_comps) == 8, len(pin_comps)
    for ci, c, vs, bb in pin_comps:
        P = bb  # builder coords
        ctr = (P.min(axis=0) + P.max(axis=0)) / 2.0   # bbox midpoint == cylinder midpoint
        # PCA axis (largest eigenvalue) -> should be horizontal tangent
        Q = P - P.mean(axis=0)
        _, _, vt = np.linalg.svd(Q, full_matrices=False)
        axis = vt[0]
        # make horizontal (z~0)
        assert abs(axis[2]) < 1e-3, axis
        axis = axis / np.linalg.norm(axis)
        proj0 = (P - ctr) @ axis
        assert abs(proj0.min() + proj0.max()) < 1e-3 and abs(proj0.max() - 0.17) < 2e-3, (proj0.min(), proj0.max())
        # raw verts exclusive to this component
        raw = sorted({v for ti in c for v in T[ti].tolist()})
        assert all(raw_tris[v] <= c for v in raw), 'pin raw vertex shared with outside tris'
        raw_l = raw
        # work in gltf coords: convert center/axis from builder frame -> gltf
        # builder -> blender = +OFF; blender (x,y,z) -> gltf (x, z, -y)
        ctr_g = np.array([ctr[0] + OFF[0], ctr[2] + OFF[2], -(ctr[1] + OFF[1])])
        axis_g = np.array([axis[0], axis[2], -axis[1]])
        assert abs(np.linalg.norm(axis_g) - 1.0) < 1e-9
        rel = V[raw_l] - ctr_g
        par_len = rel @ axis_g
        assert abs(par_len.min() + par_len.max()) < 2e-4 and abs(par_len.max() - 0.17) < 2e-3, (par_len.min(), par_len.max())
        newrel = rel + (par_len[:, None] * (0.25 / 0.34 - 1.0)) * axis_g[None, :]
        V[raw_l] = ctr_g + newrel
        print(f'  pin {ci}: tri=36 center_builder={ctr.round(3)} axis_builder={axis.round(3)} verts={len(raw_l)} span {par_len.min():+.3f}..{par_len.max():+.3f} -> {par_len.min()*0.25/0.34:+.3f}..{par_len.max()*0.25/0.34:+.3f}')

# ============ 2b. crate band corner coplanar overlaps fix ============
DO_BANDS = '--no-bands' not in flags
if DO_BANDS:
    # m5 rebuilt crate bands: 4 crates x 2 z x (2 U-side + 2 V-side) 12-tri alu_bright boxes.
    # U-side and V-side bands overlap 25x35 mm at each crate corner with coincident top/bottom faces
    # (256 coplanar tri pairs, 0.0882 m2). Shorten the V-side bands along U by 40 mm per end so
    # they stop 15 mm short of the U-side bands' inner faces (U-band inner face at |U|=s/2-0.015,
    # V-band new end at s/2-0.03); axial scaling leaves all normals exact and the bbox untouched.
    CRATES = [(-0.44, -1.36, 1.44, 0.44, 0.05), (0.30, -1.30, 1.40, 0.40, -0.14),
              (-0.98, -2.26, 0.20, 0.42, 0.62), (0.72, -2.40, 0.16, 0.36, -0.30)]
    n_band = n_ushort = 0
    for ci, c in enumerate(comps):
        if len(c) != 12: continue
        if set(mats[tri_mat[ti]] for ti in c) != {'alu_bright'}: continue
        vs = sorted({v for ti in c for v in TW[ti]})
        assert len(vs) == 8
        pw = WV[vs]
        B = np.stack([pw[:, 0], -pw[:, 2], pw[:, 1]], axis=1) - OFF
        ctr = (B.min(0) + B.max(0)) / 2
        # match crate
        best = min(CRATES, key=lambda cr: np.hypot(ctr[0] - cr[0], ctr[1] - cr[1]))
        if np.hypot(ctr[0] - best[0], ctr[1] - best[1]) > 0.60: continue
        # ensure it is at one of the 2 band z levels of this crate
        s_cr, rz = best[3], best[4]
        zc0 = best[2] - s_cr * 0.22; zc1 = best[2] + s_cr * 0.22
        if min(abs(ctr[2] - zc0), abs(ctr[2] - zc1)) > 0.05: continue
        # must not be the original crate plate (acc_orange) / crate; already alu_bright 12-tri 8v
        n_band += 1
        Uax = np.array([np.cos(rz), np.sin(rz), 0.0])
        Vax = np.array([-np.sin(rz), np.cos(rz), 0.0])
        extU = (B - ctr) @ Uax; extV = (B - ctr) @ Vax
        lenU = extU.max() - extU.min(); lenV = extV.max() - extV.min()
        if lenU > 0.25 and lenV < 0.09:
            # V-side band (long along U): shorten along U by 40 mm per end (80 mm total), centred.
            # (The U-side bands are left untouched because crate_out1's U-side band corner is the
            #  global y-min bbox extreme; shortening V-side bands keeps the bbox exactly invariant.)
            half_new = (extU.max() - extU.min()) / 2.0 - 0.040
            factor = half_new / ((extU.max() - extU.min()) / 2.0)
            raw = sorted({v for ti in c for v in T[ti].tolist()})
            assert all(tris_of_raw[v] <= c for v in raw)
            # builder -> gltf for ctr, U
            ctr_g = np.array([ctr[0] + OFF[0], ctr[2] + OFF[2], -(ctr[1] + OFF[1])])
            U_g = np.array([Uax[0], Uax[2], -Uax[1]])
            assert abs(np.linalg.norm(U_g) - 1.0) < 1e-9
            rel = V[raw] - ctr_g
            par = rel @ U_g
            assert abs(par.min() + par.max()) < 1e-4 and abs(par.max() - lenU / 2) < 1e-3, (par.min(), par.max(), lenU)
            V[raw] = ctr_g + rel + (par[:, None] * (factor - 1.0)) * U_g[None, :]
            n_ushort += 1
            print(f'  crate band comp {ci}: crate {best[:2]} z={ctr[2]:.3f} V-side lenU {lenU:.3f} -> {2*half_new:.3f} (gap 15mm at U-band inner face) verts {len(raw)}')
    print(f'crate bands detected: {n_band} (expected 32), V-side shortened: {n_ushort} (expected 16)')
    assert n_band == 32 and n_ushort == 16, (n_band, n_ushort)

# ============ 3. bay hinge ring float fix ============
if DO_HINGE:
    # find component: 100 tris, alu_bright+dust_mars, center builder ~ (0.95,-1.44,2.14), bbox ~0.17x0.06x0.16
    hinge = None
    OFF = np.array([0.640, 0.512, 1.609])
    for ci, c in enumerate(comps):
        if len(c) != 100: continue
        mset = set(mats[tri_mat[ti]] for ti in c)
        if mset != {'alu_bright', 'dust_mars'}: continue
        vs = sorted({v for ti in c for v in TW[ti]})
        B = WV[vs]
        Bb = np.stack([B[:, 0], -B[:, 2], B[:, 1]], axis=1) - OFF
        ctr = (Bb.min(0) + Bb.max(0)) / 2
        if np.linalg.norm(ctr - np.array([0.95, -1.44, 2.14])) < 0.03:
            hinge = (ci, c, vs, ctr, Bb); break
    assert hinge is not None, 'hinge ring not found'
    ci, c, vs, ctr, Bb = hinge
    raw = sorted({v for ti in c for v in T[ti].tolist()})
    outside = [v for v in raw if not (tris_of_raw[v] <= c)]
    print('hinge comp', ci, 'tris 100 center_builder', ctr.round(3), 'raw verts', len(raw), 'outside raw verts', len(outside))
    assert not outside
    # translate -55 mm in Blender X == gltf X
    V[raw] += np.array([-0.055, 0.0, 0.0])
    print('hinge fix: translated -55 mm along X')

# --- write modified positions back into BIN + update POSITION accessor min/max ---
for i, (base, n, pai) in enumerate(vert_off):
    a, start = acc_offset_view(pai)
    arr = V[base:base + n].astype(np.float32)
    dt = np.dtype(COMP[a['componentType']])
    binc[start:start + n * 3 * dt.itemsize] = arr.tobytes()
    a['min'] = [float(x) for x in arr.min(axis=0)]
    a['max'] = [float(x) for x in arr.max(axis=0)]

# --- repack GLB ---
jbytes = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
jbytes += b' ' * ((4 - len(jbytes) % 4) % 4)
blen = j['buffers'][0]['byteLength']
assert blen <= len(binc) <= blen + 3
binc = bytes(binc[:blen])
bpad = ((4 - len(binc) % 4) % 4)
total = 12 + 8 + len(jbytes) + 8 + len(binc) + bpad
out = bytearray()
out += struct.pack('<4sII', b'glTF', 2, total)
out += struct.pack('<II', len(jbytes), 0x4E4F534A) + jbytes
out += struct.pack('<II', len(binc) + bpad, 0x004E4942) + binc + b'\x00' * bpad
os.makedirs(os.path.dirname(os.path.abspath(DST)), exist_ok=True)
with open(DST, 'wb') as f: f.write(out)
print('WROTE', DST, len(out), 'bytes sha256', hashlib.sha256(out).hexdigest())
