# Dump the coplanar overlapping triangle pairs (gate's own tolerance) with centroids + owners.
import sys, numpy as np
sys.path.insert(0, 'tools/qa')
import glb_quality_gate as Q

def detail(path, filter_owner_substr=None, maxprint=25):
    saved = {}
    orig = Q._coplanar_overlaps
    def wrap(P, T_idx, tri_w, fnorm, valid, owner, max_group=2500):
        saved.update(P=P, T_idx=T_idx, tri_w=tri_w, fnorm=fnorm, valid=valid, owner=owner)
        return orig(P, T_idx, tri_w, fnorm, valid, owner, max_group)
    Q._coplanar_overlaps = wrap
    a = Q.audit_glb(path, do_coplanar=True)
    Q._coplanar_overlaps = orig
    P, T_idx, tri_w, fnorm, valid, owner = (saved[k] for k in ('P','T_idx','tri_w','fnorm','valid','owner'))
    prims = a['prims']
    idx = np.flatnonzero(valid & (tri_w[:,0]!=tri_w[:,1]) & (tri_w[:,1]!=tri_w[:,2]) & (tri_w[:,0]!=tri_w[:,2]))
    n = fnorm[idx]; dom = np.argmax(np.abs(n), axis=1)
    sgn = np.where(n[np.arange(len(n)), dom] < 0, -1.0, 1.0)
    nc = n * sgn[:, None]
    p0 = P[T_idx[idx, 0]]
    d = np.einsum('ij,ij->i', nc, p0)
    qn = np.rint(nc / 1e-3).astype(np.int64); qd = np.rint(d / 1e-4).astype(np.int64)
    keys4 = np.column_stack([qn, qd])
    uk, inv, cnt = np.unique(keys4, axis=0, return_inverse=True, return_counts=True)
    tri_pts = P[T_idx[idx]]; tri_wel = tri_w[idx]
    rows = []
    for g in np.flatnonzero(cnt >= 2):
        members = np.flatnonzero(inv == g)
        if members.size > 2500: continue
        k = int(np.argmax(np.abs(nc[members[0]])))
        ua, va = ((1,2),(0,2),(0,1))[k]
        for ii in range(len(members)):
            for jj in range(ii+1, len(members)):
                ga, gb = members[ii], members[jj]
                wa = tri_wel[ga]; wb = tri_wel[gb]
                if len(set(wa.tolist()) & set(wb.tolist())) >= 2: continue
                oa = int(owner[idx[ga]]); ob = int(owner[idx[gb]])
                pa = prims[oa]; pb = prims[ob]
                sa = '%s[%s]' % (pa['node'], pa['material']); sb = '%s[%s]' % (pb['node'], pb['material'])
                if filter_owner_substr and (filter_owner_substr not in sa and filter_owner_substr not in sb): continue
                ta2 = [(float(p[ua]), float(p[va])) for p in tri_pts[ga]]
                tb2 = [(float(p[ua]), float(p[va])) for p in tri_pts[gb]]
                if Q._signed_area2(ta2) < 0: ta2 = [ta2[0], ta2[2], ta2[1]]
                if Q._signed_area2(tb2) < 0: tb2 = [tb2[0], tb2[2], tb2[1]]
                ar = Q._plane_overlap_2d(ta2, tb2)
                if ar > 1e-4:
                    ca = tri_pts[ga].mean(0); cb = tri_pts[gb].mean(0)
                    rows.append((ar, sa, tuple(np.round(ca,2)), sb, tuple(np.round(cb,2)), round(float(p0[ga] @ nc[ga]),3)))
    rows.sort(key=lambda r: -r[0])
    for r in rows[:maxprint]:
        print('  %.4f %-45s %-24s <> %-45s %-24s d=%.3f' % (r[0], r[1], r[2], r[3], r[4], r[5]))
    print('  total filtered pairs', len(rows), 'area', round(sum(r[0] for r in rows), 4))

if __name__ == '__main__':
    detail(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, int(sys.argv[3]) if len(sys.argv) > 3 else 25)
