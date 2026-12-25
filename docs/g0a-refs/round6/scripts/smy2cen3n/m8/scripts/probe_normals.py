"""Check stored normals vs geometric winding for selected nodes; compute signed volumes."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbpatch import Glb

path = sys.argv[1]; names = sys.argv[2].split(',')
g = Glb(path)
W = g.world_matrices()
for name in names:
    ni = g.node_by_name(name)
    M = W[ni]
    R = M[:3, :3]
    for p in g.prims_of_node(ni):
        pos = g.read_acc(p['attributes']['POSITION']).astype(np.float64) @ R.T + M[:3, 3]
        idx = g.read_acc(p['indices']).reshape(-1, 3).astype(np.int64)
        vol = 0.0
        dots = []
        area_neg = 0.0
        tot = 0.0
        nrm = g.read_acc(p['attributes']['NORMAL']).astype(np.float64) @ R.T if 'NORMAL' in p['attributes'] else None
        for t in idx:
            a, b, c = pos[t[0]], pos[t[1]], pos[t[2]]
            vol += np.dot(a, np.cross(b, c)) / 6.0
            gn = np.cross(b - a, c - a)
            ar = np.linalg.norm(gn) * 0.5
            tot += ar
            if ar > 0:
                gn = gn / np.linalg.norm(gn)
                if nrm is not None:
                    dots.append((ar, float(np.dot(gn, nrm[t].mean(axis=0)))))
        ntr = idx.shape[0]
        wsum = sum(w for _, w in dots)
        negw = sum(w for a, w in dots if w < 0)
        print("%-22s tris=%d vol=%+.6f area=%.5f stored-normal dot(area-wtd mean)=%+.4f neg-area-frac=%.3f" % (
            name, ntr, vol, tot, (wsum / sum(a for a, _ in dots)) if dots else float('nan'),
            (negw / sum(a for a, _ in dots)) if dots else float('nan')))
