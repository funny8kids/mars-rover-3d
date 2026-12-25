import sys, json, importlib.util
import numpy as np
sys.path.insert(0, 'scripts')
import glbpatch as GP
spec = importlib.util.spec_from_file_location('gate', '../../../tools/qa/glb_quality_gate.py')
gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)

def diag(path, amin=1e-4):
    j, b = GP.read_glb(path)
    WM = GP.node_world_matrices(j)
    mats = [m.get('name') for m in j.get('materials', [])]
    tris = []; owners = []
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n: continue
        M = WM[i]
        for p in j['meshes'][n['mesh']]['primitives']:
            pos = GP.accessor_array(j, b, p['attributes']['POSITION']).astype(float)
            idx = GP.accessor_array(j, b, p['indices']).astype(np.int64).reshape(-1, 3)
            w = (pos @ GP.C.T) @ M[:3, :3].T + M[:3, 3]
            tris.append(w[idx])
            owners.extend([f"{n['name']}[{mats[p['material']]}]"] * len(idx))
    tri_w = np.concatenate(tris); owners = np.array(owners)
    v0 = tri_w[:, 0]; v1 = tri_w[:, 1]; v2 = tri_w[:, 2]
    fn = np.cross(v1 - v0, v2 - v0)
    ar = np.linalg.norm(fn, axis=1) / 2
    fn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    valid = ar > 1e-9
    dom = np.argmax(np.abs(fn), axis=1)
    sgn = np.where(fn[np.arange(len(fn)), dom] < 0, -1.0, 1.0)
    nc = fn * sgn[:, None]
    d = np.einsum('ij,ij->i', nc, v0)
    qn = np.rint(nc / 1e-3).astype(np.int64); qd = np.rint(d / 1e-4).astype(np.int64)
    keys = np.column_stack([qn, qd])
    uk, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    out = []
    for g in np.flatnonzero(cnt >= 2):
        mem = np.flatnonzero(inv == g)
        if mem.size > 2500: continue
        k = int(np.argmax(np.abs(nc[mem[0]])))
        ua, va = [(1, 2), (0, 2), (0, 1)][k]
        for a_i in range(len(mem)):
            for b_i in range(a_i + 1, len(mem)):
                ga, gb = mem[a_i], mem[b_i]
                if not (valid[ga] and valid[gb]): continue
                if len(set(map(tuple, np.round(tri_w[ga], 4))) & set(map(tuple, np.round(tri_w[gb], 4)))) >= 2: continue
                ta = [tuple(p) for p in tri_w[ga][:, [ua, va]]]
                tb = [tuple(p) for p in tri_w[gb][:, [ua, va]]]
                if gate._signed_area2(ta) < 0: ta = [ta[0], ta[2], ta[1]]
                if gate._signed_area2(tb) < 0: tb = [tb[0], tb[2], tb[1]]
                a = gate._plane_overlap_2d(ta, tb)
                if a >= amin:
                    ca = tri_w[ga].mean(0); cb = tri_w[gb].mean(0)
                    out.append((a, owners[ga], owners[gb], np.round((ca + cb) / 2, 2).tolist()))
    out.sort(key=lambda t: -t[0])
    print(path.split('/')[-1], 'pairs>=%.0e' % amin, len(out), 'area', round(sum(o[0] for o in out), 4))
    seen = {}
    for a, o1, o2, c in out:
        k = tuple(sorted((o1, o2)))
        seen.setdefault(k, [0, 0.0, c]); seen[k][0] += 1; seen[k][1] += a
    for k, v in sorted(seen.items(), key=lambda kv: -kv[1][1])[:14]:
        print('  %3d pairs area %.3f at %s  %s <> %s' % (v[0], v[1], v[2], k[0], k[1]))
if __name__ == '__main__':
    for p in sys.argv[1:]:
        diag(p)
