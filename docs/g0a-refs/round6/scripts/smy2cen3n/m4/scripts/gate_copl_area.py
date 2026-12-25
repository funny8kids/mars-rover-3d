import sys, os, numpy as np, collections
sys.path.insert(0, 'tools/qa')
import glb_quality_gate as G

def load(path):
    j, binbuf, issues, info = G.parse_glb(path)
    nodes = j.get('nodes', []); meshes = j.get('meshes', []); mats = j.get('materials', []); accs = j.get('accessors', [])
    recs = G.walk_node_hierarchy(j)
    positions = []; tri_blocks = []; owners = []; prim_records = []
    v_off = 0
    for r in recs:
        M = r['world']
        if r['mesh'] is None or r['mesh'] >= len(meshes): continue
        mesh = meshes[r['mesh']]
        for pi, p in enumerate(mesh.get('primitives', [])):
            pa = p.get('attributes', {})
            if 'POSITION' not in pa: continue
            pos = G.read_accessor(j, binbuf, pa['POSITION'])
            if pos.size == 0: continue
            nraw = pos.shape[0]
            if 'indices' in p:
                idx = G.read_accessor(j, binbuf, p['indices']).astype(np.int64).ravel()
            else:
                idx = np.arange(nraw, dtype=np.int64)
            ntri = idx.size // 3
            idx = idx[:ntri*3].reshape(-1, 3)
            M3 = M[:3, :3]
            pos_w = pos @ M3.T + M[:3, 3][None, :]
            matname = mats[p['material']].get('name', '') if 'material' in p else ''
            prim_id = len(prim_records)
            prim_records.append('%s [%s]' % (r['path'], matname))
            positions.append(pos_w)
            tri_blocks.append(idx + v_off)
            owners.append(np.full(ntri, prim_id, dtype=np.int32))
            v_off += nraw
    P = np.vstack(positions); T_idx = np.vstack(tri_blocks); owner = np.concatenate(owners)
    return P, T_idx, owner, prim_records

def copl_area(path):
    P, T_idx, owner, prim_records = load(path)
    weld_eps = 1e-4
    q = np.rint(P / weld_eps).astype(np.int64)
    qs = np.ascontiguousarray(q).view(np.dtype([('x','<i8'),('y','<i8'),('z','<i8')])).ravel()
    uq, inv = np.unique(qs, return_inverse=True)
    tri_w = inv[T_idx]
    p0 = P[T_idx[:,0]]; p1 = P[T_idx[:,1]]; p2 = P[T_idx[:,2]]
    cross = np.cross(p1-p0, p2-p0)
    area2 = np.linalg.norm(cross, axis=1)
    valid = area2 > 2e-12
    fnorm = np.zeros((len(T_idx),3)); fnorm[valid] = cross[valid]/area2[valid,None]
    idx = np.flatnonzero(valid & (tri_w[:,0]!=tri_w[:,1]) & (tri_w[:,1]!=tri_w[:,2]) & (tri_w[:,0]!=tri_w[:,2]))
    n = fnorm[idx]
    dom = np.argmax(np.abs(n), axis=1)
    sgn = np.where(n[np.arange(len(n)), dom] < 0, -1.0, 1.0)
    nc = n * sgn[:, None]
    p0_ = P[T_idx[idx, 0]]
    d = np.einsum('ij,ij->i', nc, p0_)
    qn = np.rint(nc / 1e-3).astype(np.int64)
    qd = np.rint(d / 1e-4).astype(np.int64)
    keys4 = np.column_stack([qn, qd])
    uk, invg, cnt = np.unique(keys4, axis=0, return_inverse=True, return_counts=True)
    tri_pts = P[T_idx[idx]]
    by_area = collections.defaultdict(float)
    n_pairs = 0; tot = 0.0
    for g in np.flatnonzero(cnt >= 2):
        members = np.flatnonzero(invg == g)
        if members.size > 2500: continue
        if members.size == 2:
            cand_pairs = [(0,1)]
        else:
            k = int(np.argmax(np.abs(nc[members[0]])))
            ua, va = (1,2) if k == 0 else ((0,2) if k == 1 else (0,1))
            pts2 = tri_pts[members][:, :, [ua, va]]
            a2 = (pts2[:,1,0]-pts2[:,0,0])*(pts2[:,2,1]-pts2[:,0,1]) - (pts2[:,2,0]-pts2[:,0,0])*(pts2[:,1,1]-pts2[:,0,1])
            flip = a2 < 0
            if flip.any(): pts2[flip] = pts2[flip][:, [0,2,1], :]
            umin = pts2[:,:,0].min(1); umax = pts2[:,:,0].max(1)
            vmin = pts2[:,:,1].min(1); vmax = pts2[:,:,1].max(1)
            order = np.argsort(umin); cand_pairs = []; active = []
            for oi in order:
                cu = umin[oi]
                active = [aj for aj in active if umax[aj] >= cu - 1e-9]
                for aj in active:
                    if vmax[aj] >= vmin[oi] - 1e-9 and vmax[oi] >= vmin[aj] - 1e-9:
                        cand_pairs.append((int(oi), int(aj)))
                active.append(int(oi))
        for ia, ib in cand_pairs:
            ga, gb = members[ia], members[ib]
            wa = tri_w[idx[ga]]; wb = tri_w[idx[gb]]
            if len(set(wa.tolist()) & set(wb.tolist())) >= 2: continue
            ta = tri_pts[ga]; tb = tri_pts[gb]
            k = int(np.argmax(np.abs(nc[ga])))
            ua, va = (1,2) if k == 0 else ((0,2) if k == 1 else (0,1))
            ta2 = [(float(p[ua]), float(p[va])) for p in ta]
            tb2 = [(float(p[ua]), float(p[va])) for p in tb]
            if G._signed_area2(ta2) < 0: ta2 = [ta2[0], ta2[2], ta2[1]]
            if G._signed_area2(tb2) < 0: tb2 = [tb2[0], tb2[2], tb2[1]]
            a = G._plane_overlap_2d(ta2, tb2)
            if a > 1e-7:
                n_pairs += 1; tot += a
                o1 = int(owner[idx[ga]]); o2 = int(owner[idx[gb]])
                kk = '%s <> %s' % (prim_records[min(o1,o2)], prim_records[max(o1,o2)]) if o1!=o2 else prim_records[o1]
                by_area[kk] += a
    return n_pairs, tot, by_area

if __name__ == '__main__':
    pa = sys.argv[1]; pb = sys.argv[2]
    na, ta, ba = copl_area(pa)
    nb, tb, bb = copl_area(pb)
    print('A:', na, round(ta,4), 'B:', nb, round(tb,4), 'delta', round(tb-ta,4))
    keys = sorted(set(ba)|set(bb), key=lambda k: -(bb.get(k,0)-ba.get(k,0)))
    for k in keys[:30]:
        d = bb.get(k,0)-ba.get(k,0)
        if abs(d) > 0.001:
            print(f"  {d:+10.4f}  {k}  ({ba.get(k,0):.4f} -> {bb.get(k,0):.4f})")
