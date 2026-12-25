# Compact report of coplanar pairs for an object, annotated with welded island ids.
# Usage: python3 pairreport.py <copl_diag.json> <geom.json> <object> [maxrows]
import json, sys, collections

diag = json.load(open(sys.argv[1]))
geom = json.load(open(sys.argv[2]))
OBJ = sys.argv[3]
MAXR = int(sys.argv[4]) if len(sys.argv) > 4 else 60

O = geom[OBJ]; P = O['polys']; V = O['verts']
# welded islands (vertices merged at 1e-4 rounding)
key = {}
vid = []
for v in V:
    k = (round(v[0], 3), round(v[1], 3), round(v[2], 3))
    if k not in key:
        key[k] = len(key)
    vid.append(key[k])
vf = {}
for p in P:
    for v in p['v']:
        vf.setdefault(vid[v], []).append(p['i'])
seen = set(); isl_of = {}
isl_info = []
for p in P:
    if p['i'] in seen: continue
    st = [p['i']]; seen.add(p['i']); fl = []
    while st:
        f = st.pop(); fl.append(f)
        for v in P[f]['v']:
            for q in vf[vid[v]]:
                if q not in seen: seen.add(q); st.append(q)
    ii = len(isl_info)
    pts = [V[v] for f in fl for v in P[f]['v']]
    mn = [min(q[k] for q in pts) for k in range(3)]; mx = [max(q[k] for q in pts) for k in range(3)]
    isl_info.append((ii, len(fl), [round(x, 3) for x in mn], [round(x, 3) for x in mx],
                     sorted(set(P[f]['m'] for f in fl))))
    for f in fl:
        isl_of[f] = ii

print("== %s: %d polys, %d islands ==" % (OBJ, len(P), len(isl_info)))
rows = []
for p in diag['pairs']:
    if p['a'] == OBJ and p['b'] == OBJ:
        rows.append((isl_of[p['a_poly']], isl_of[p['b_poly']], p['a_poly'], p['b_poly'], p['area'], p['dev'],
                     tuple(p['a_n']), tuple(p['b_n']), p['vis'], p['same_side']))
rows.sort(key=lambda r: -r[4])
print("pairs: %d  total area %.3f" % (len(rows), sum(r[4] for r in rows)))
# aggregate by island pair
agg = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0])
for r in rows:
    k = (r[0], r[1])
    a = agg[k]
    a[0] += 1; a[1] += r[4]; a[2] = max(a[2], r[5]); a[3] = r[3]
print("-- by island pair (ia, ib, npairs, area, maxdev, n_a, bbox_a, bbox_b, mats) --")
for k, v in sorted(agg.items(), key=lambda kv: -kv[1][1])[:MAXR]:
    ia, ib = k
    A = isl_info[ia]; B = isl_info[ib]
    print("  isl %2d(nf=%2d %s %s m%s) ~ isl %2d(nf=%2d %s %s m%s): n=%2d area=%7.4f dev=%.4f" % (
        ia, A[1], A[2], A[3], A[4], ib, B[1], B[2], B[3], B[4], v[0], v[1], v[2]))
print("-- pairs (islA, islB, a_poly, b_poly, area, dev, normal) --")
for r in rows[:MAXR]:
    print("  i%2d~i%2d p%4d~p%4d area=%7.4f dev=%.4f n=%s/%s vis=%s" % (
        r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]))
