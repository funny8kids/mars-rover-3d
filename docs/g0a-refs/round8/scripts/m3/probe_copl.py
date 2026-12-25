#!/usr/bin/env python3
"""GLB-level coplanar / nonmanifold probe (numpy; mirrors visual_audit tolerances)."""
import json, struct, sys, math
import numpy as np

path = sys.argv[1]
SIZE = 895.0
data = open(path, 'rb').read()
jlen, = struct.unpack('<I', data[12:16])
j = json.loads(data[20:20 + jlen])
binbuf = data[20 + jlen + 8:]
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def acc_array(ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    n = a['count'] * NC[a['type']]
    arr = np.frombuffer(binbuf, dtype=CT[a['componentType']], count=n, offset=off)
    return arr.reshape(a['count'], NC[a['type']])

tris = []
tri_mat = []
for mi, m in enumerate(j['meshes']):
    for pi, p in enumerate(m['primitives']):
        pos = acc_array(p['attributes']['POSITION']).astype(np.float64)
        idx = acc_array(p['indices']).astype(np.int64).reshape(-1, 3)
        tris.append(pos[idx])
        tri_mat.append(np.full(len(idx), pi))
T = np.concatenate(tris)           # (n,3,3)
TM = np.concatenate(tri_mat)
n = len(T)
matnames = [m.get('name') for m in j['materials']]
# triangle normals
e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
N = np.cross(e1, e2)
ln = np.linalg.norm(N, axis=1)
N = N / np.maximum(ln, 1e-12)[:, None]
D = np.einsum('ij,ij->i', N, T[:, 0])
area = 0.5 * ln

# ---------- nonmanifold / boundary via union-find weld (dist <= 0.0168)
eps = SIZE * 2e-5
pts = T.reshape(-1, 3)
key = np.round(pts / eps).astype(np.int64)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
vid = inv  # weld by exact grid cell (approx)
tri_v = vid.reshape(-1, 3)
def ekey(a, b):
    return np.where((a <= b).reshape(-1), a.reshape(-1) * 100000 + b.reshape(-1), b.reshape(-1) * 100000 + a.reshape(-1))
K1 = ekey(tri_v[:, 0], tri_v[:, 1]); K2 = ekey(tri_v[:, 1], tri_v[:, 2]); K3 = ekey(tri_v[:, 2], tri_v[:, 0])
EA = np.concatenate([tri_v[:, 0], tri_v[:, 1], tri_v[:, 2]])
EB = np.concatenate([tri_v[:, 1], tri_v[:, 2], tri_v[:, 0]])
K = ekey(EA, EB)
uk, uc = np.unique(K, return_counts=True)
print("weld grid", round(eps, 4), "boundary", int((uc == 1).sum()), "nonmanifold", int((uc > 2).sum()), "verts_welded", len(uniq), "of", len(pts))
for k in uk[uc > 2][:10]:
    a = k // 100000; b = k % 100000
    pa = pts[vid == a][0]; pb = pts[vid == b][0]
    print("  NM edge", np.round(pa, 3), np.round(pb, 3))

# ---------- coplanar pairs
tol_bucket = max(1e-3, SIZE * 0.0005)
copl_tol = max(0.0008, SIZE * 0.0008)
eps2 = max(1e-5, (SIZE * 0.0005) ** 2)
keyn = np.round(N * 50).astype(np.int64)
keyd = np.round(D / tol_bucket).astype(np.int64)
keys = [tuple(row) for row in np.concatenate([keyn, keyd[:, None]], axis=1)]
buckets = {}
for i, k in enumerate(keys):
    buckets.setdefault(k, []).append(i)
print("buckets", len(buckets), "max bucket", max(len(v) for v in buckets.values()))

def poly2(i):
    return T[i]

def area2d(tri_a, tri_b, u, v):
    # clip convex tri_a by tri_b
    def clip(poly, a, b):
        out = []
        ex, ey = b[0] - a[0], b[1] - a[1]
        def side(p):
            return ex * (p[1] - a[1]) - ey * (p[0] - a[0])
        prev = poly[-1]; sp = side(prev)
        for cur in poly:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
        return out
    def ar(poly):
        if len(poly) < 3:
            return 0.0
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s
    a2 = ar(tri_a); b2 = ar(tri_b)
    ta = tri_a if a2 >= 0 else list(reversed(tri_a))
    tb = tri_b if b2 >= 0 else list(reversed(tri_b))
    poly = ta
    for i in range(3):
        poly = clip(poly, tb[i], tb[(i + 1) % 3])
        if len(poly) < 3:
            return 0.0
    return abs(ar(poly)) * 0.5

pairs = []
for k, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    items = np.array(items)
    n0 = N[items[0]]
    ax = np.array([1.0, 0, 0]) if abs(n0[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n0, ax); u /= np.linalg.norm(u)
    v = np.cross(n0, u); v /= np.linalg.norm(v)
    proj = np.stack([T[items] @ u, T[items] @ v], axis=-1)  # (m,3,2)
    bmin = proj.min(axis=1); bmax = proj.max(axis=1)
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            ia, ib = items[a], items[b]
            if abs(float(N[ia] @ N[ib])) < 0.997:
                continue
            if bmax[a, 0] <= bmin[b, 0] or bmax[b, 0] <= bmin[a, 0] or bmax[a, 1] <= bmin[b, 1] or bmax[b, 1] <= bmin[a, 1]:
                continue
            dev = np.abs((T[ib] - T[ia][0]) @ N[ia]).max()
            if dev > copl_tol:
                continue
            ar = area2d([tuple(p) for p in proj[a]], [tuple(p) for p in proj[b]], u, v)
            if ar > eps2:
                pairs.append((ar, ia, ib, dev))
pairs.sort(key=lambda x: -x[0])
print("coplanar pairs", len(pairs), "area", round(sum(p[0] for p in pairs), 2))
for ar, ia, ib, dev in pairs[:30]:
    ca = T[ia].mean(axis=0); cb = T[ib].mean(axis=0)
    print("  area %.3f dev %.3f  nA %s  nB %s  cA %s  cB %s  matA %s matB %s" % (
        ar, dev, np.round(N[ia], 3), np.round(N[ib], 3), np.round(ca, 2), np.round(cb, 2),
        matnames[TM[ia]], matnames[TM[ib]]))
