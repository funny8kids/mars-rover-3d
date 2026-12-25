import sys, numpy as np
sys.path.insert(0, 'tools/qa')
import glb_quality_gate as G
orig = G._coplanar_overlaps
store = {}
def spy(P, T_idx, tri_w, fnorm, valid, owner, max_group=2500):
    res = orig(P, T_idx, tri_w, fnorm, valid, owner, max_group)
    store['args'] = (P.copy(), T_idx.copy(), tri_w.copy(), fnorm.copy(), valid.copy(), owner.copy() if owner is not None else None)
    return res
G._coplanar_overlaps = spy
m = G.audit_glb(sys.argv[1])
P, T_idx, tri_w, fnorm, valid, owner = store['args']
T = len(T_idx)
idx = np.flatnonzero(valid & (tri_w[:,0]!=tri_w[:,1]) & (tri_w[:,1]!=tri_w[:,2]) & (tri_w[:,0]!=tri_w[:,2]))
n = fnorm[idx]
dom = np.argmax(np.abs(n), axis=1)
sgn = np.where(n[np.arange(len(n)), dom] < 0, -1.0, 1.0)
nc = n * sgn[:, None]
p0 = P[T_idx[idx, 0]]
d = np.einsum('ij,ij->i', nc, p0)
qn = np.rint(nc / 1e-3).astype(np.int64)
qd = np.rint(d / 1e-4).astype(np.int64)
keys4 = np.column_stack([qn, qd])
uk, inv, cnt = np.unique(keys4, axis=0, return_inverse=True, return_counts=True)
tri_pts = P[T_idx[idx]]
out = []
for g in np.flatnonzero(cnt >= 2):
    members = np.flatnonzero(inv == g)
    if members.size > 2500 or members.size < 2: continue
    k = int(np.argmax(np.abs(nc[members[0]])))
    ua, va = ((1,2) if k==0 else ((0,2) if k==1 else (0,1)))
    for a in range(len(members)):
        for b in range(a+1, len(members)):
            ga, gb = members[a], members[b]
            wa = tri_w[idx[ga]]; wb = tri_w[idx[gb]]
            if len(set(wa.tolist()) & set(wb.tolist())) >= 2: continue
            ta = [(float(p[ua]), float(p[va])) for p in tri_pts[ga]]
            tb = [(float(p[ua]), float(p[va])) for p in tri_pts[gb]]
            if G._signed_area2(ta) < 0: ta = [ta[0], ta[2], ta[1]]
            if G._signed_area2(tb) < 0: tb = [tb[0], tb[2], tb[1]]
            ar = G._plane_overlap_2d(ta, tb)
            if ar > 1e-7:
                c1 = tri_pts[ga].mean(0); c2 = tri_pts[gb].mean(0)
                out.append((ar, c1.round(3).tolist(), c2.round(3).tolist(), [round(x,2) for x in n[idx[ga]]]))
out.sort(key=lambda x: -x[0])
print('TOTAL', len(out), 'area', round(sum(x[0] for x in out), 5))
for x in out[:14]:
    print('CP area=%.5f c1=%s c2=%s n=%s' % x)
