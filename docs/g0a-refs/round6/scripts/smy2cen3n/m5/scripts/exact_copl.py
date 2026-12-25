# Exact-coplanar (gate-equivalent) pair finder using geom.json (world-space polygons fan-triangulated).
# Usage: python3 exact_copl.py <geom.json> [objfilter] [minarea]
import json, sys, math, collections
import numpy as np

GEOM = sys.argv[1]
FILT = sys.argv[2] if len(sys.argv) > 2 else None
MINAREA = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4

g = json.load(open(GEOM))
tris = []   # (obj, poly, mat, p0,p1,p2, normal)
for name, O in g.items():
    V = O['verts']
    for p in O['polys']:
        vs = [np.array(V[v], dtype=float) for v in p['v']]
        n = np.array(p['n'], dtype=float)
        for i in range(1, len(vs) - 1):
            tris.append((name, p['i'], p['m'], vs[0], vs[i], vs[i + 1], n))
print("tris", len(tris))
P = np.array([[t[3], t[4], t[5]] for t in tris])       # (M,3,3)
N = np.array([t[6] for t in tris])
# weld vertex ids at 1e-4
vkey = {}
vid = np.zeros((len(tris), 3), dtype=np.int64)
for i in range(len(tris)):
    for j in range(3):
        k = tuple(np.rint(P[i, j] / 1e-4).astype(np.int64))
        vid[i, j] = vkey.setdefault(k, len(vkey))
# canonical normal, plane
dom = np.argmax(np.abs(N), axis=1)
sgn = np.where(N[np.arange(len(N)), dom] < 0, -1.0, 1.0)
nc = N * sgn[:, None]
d = np.einsum('ij,ij->i', nc, P[:, 0])
qn = np.rint(nc / 1e-3).astype(np.int64)
qd = np.rint(d / 1e-4).astype(np.int64)
keys = np.column_stack([qn, qd])
uk, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)

def area2(t):
    return (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[2][0] - t[0][0]) * (t[1][1] - t[0][1])

def clip(subj, clip_poly):
    out = list(subj)
    for i in range(len(clip_poly)):
        x1, y1 = clip_poly[i]; x2, y2 = clip_poly[(i + 1) % len(clip_poly)]
        ex, ey = x2 - x1, y2 - y1
        inp = out; out = []
        if not inp: break
        def side(p): return ex * (p[1] - y1) - ey * (p[0] - x1)
        s = inp[-1]; ss = side(s)
        for p in inp:
            ps = side(p)
            if ps >= 0:
                if ss < 0:
                    t = ss / (ss - ps); out.append((s[0] + t * (p[0] - s[0]), s[1] + t * (p[1] - s[1])))
                out.append(p)
            elif ss >= 0:
                t = ss / (ss - ps); out.append((s[0] + t * (p[0] - s[0]), s[1] + t * (p[1] - s[1])))
            s = p; ss = ps
    if len(out) < 3: return 0.0
    a = 0.0
    for i in range(len(out)):
        x1, y1 = out[i]; x2, y2 = out[(i + 1) % len(out)]
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5

pairs = []
for gi in np.flatnonzero(cnt >= 2):
    mem = np.flatnonzero(inv == gi)
    if mem.size > 2500: continue
    nn = nc[mem[0]]
    k = int(np.argmax(np.abs(nn)))
    ua, va = (1, 2) if k == 0 else ((0, 2) if k == 1 else (0, 1))
    for i in range(len(mem)):
        for j in range(i + 1, len(mem)):
            a, b = mem[i], mem[j]
            if len(set(vid[a].tolist()) & set(vid[b].tolist())) >= 2:
                continue
            if FILT and not (FILT in tris[a][0] or FILT in tris[b][0]):
                continue
            # bbox reject
            pa = P[a][:, [ua, va]]; pb = P[b][:, [ua, va]]
            if pa[:, 0].max() <= pb[:, 0].min() or pb[:, 0].max() <= pa[:, 0].min(): continue
            if pa[:, 1].max() <= pb[:, 1].min() or pb[:, 1].max() <= pa[:, 1].min(): continue
            ta = [(float(x), float(y)) for x, y in pa]; tb = [(float(x), float(y)) for x, y in pb]
            if area2(ta) < 0: ta = [ta[0], ta[2], ta[1]]
            if area2(tb) < 0: tb = [tb[0], tb[2], tb[1]]
            ar = clip(ta, tb)
            if ar >= MINAREA:
                same = float(np.dot(N[a], N[b])) >= 0.5
                opp = float(np.dot(N[a], N[b])) <= -0.5
                pairs.append((ar, tris[a][0], tris[b][0], tris[a][1], tris[b][1], tris[a][2], tris[b][2], tris[a][6], same, opp, P[a].mean(axis=0)))
pairs.sort(key=lambda r: -r[0])
print("pairs total", len(pairs), "area", round(sum(p[0] for p in pairs), 5),
      "same", sum(1 for p in pairs if p[8]), "opp", sum(1 for p in pairs if p[9]))
agg = collections.defaultdict(lambda: [0, 0.0])
for p in pairs:
    agg[(p[1], p[2], 'same' if p[8] else 'opp')][0] += 1
    agg[(p[1], p[2], 'same' if p[8] else 'opp')][1] += p[0]
for k, v in sorted(agg.items(), key=lambda kv: -kv[1][1])[:40]:
    print("  %-26s %-26s %-4s n=%3d area=%8.5f" % (k[0], k[1], k[2], v[0], v[1]))
for p in pairs[:12]:
    print("   %8.5f %-12s p%-4d m%d ~ %-12s p%-4d m%d n=%s pt=%s" % (p[0], p[1], p[3], p[5], p[2], p[4], p[6], np.round(p[7], 3), np.round(p[10], 3)))
