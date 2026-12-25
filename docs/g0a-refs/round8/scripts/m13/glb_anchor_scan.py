#!/usr/bin/env python3
"""glb_anchor_scan.py — local-space slices of the delivered R8 GLBs to seat beacons on real geometry."""
import sys, math
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from glb_probe import load, collect, trs

def local_pts(path):
    j, binc = load(path)
    nodes = j.get('nodes', [])
    scenes = j.get('scenes', [{'nodes': list(range(len(nodes)))}])
    roots = scenes[j.get('scene', 0)]['nodes']
    out = {}
    def walk(idx, parentM, prefix):
        nd = nodes[idx]; M = parentM @ trs(nd)
        nm = nd.get('name', f'node{idx}'); full = f'{prefix}/{nm}' if prefix else nm
        if 'mesh' in nd:
            pts = []
            for p in j['meshes'][nd['mesh']]['primitives']:
                from glb_probe import acc
                pos = acc(j, binc, p['attributes']['POSITION'])
                ph = np.concatenate([pos, np.ones((len(pos), 1))], axis=1)
                pts.append((M @ ph.T).T[:, :3])
            if pts: out[full] = (np.concatenate(pts, 0), np.linalg.inv(M))
        for c in nd.get('children', []): walk(c, M, full)
    for r in roots: walk(r, np.eye(4), '')
    # local = inv(M_node) applied to world? we stored inv(M) where M is the node's own world matrix,
    # but pts are in world -> local = inv(M) @ world
    loc = {}
    for k, (pts, inv) in out.items():
        ph = np.concatenate([pts, np.ones((len(pts), 1))], axis=1)
        loc[k.split('/')[-1]] = (inv @ ph.T).T[:, :3]
    return loc

base = '../../../.ultramath/smy2ic203/'
def _main():
  for name in ['m1/out/mega_rimwall.glb', 'm2/out/mega_skyring.glb']:
      d = local_pts(base + name)
      print('==', name)
      for k, p in d.items():
          print(' ', k, 'bounds x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (p[:,0].min(), p[:,0].max(), p[:,1].min(), p[:,1].max(), p[:,2].min(), p[:,2].max()))

d = local_pts(base + 'm1/out/mega_rimwall.glb')
for k, p in d.items():
    hi = p[p[:,1] > 120]
    print(k, 'verts y>120:', len(hi), 'x range', round(hi[:,0].min(),1), round(hi[:,0].max(),1), 'top', round(p[:,1].max(),1))
    # histogram of x for verts above 170
    top = p[p[:,1] > 170]
    if len(top):
        xs = top[:,0]
        hist, edges = np.histogram(xs, bins=24, range=(-120, 120))
        nz = [(round((edges[i]+edges[i+1])/2,1), int(hist[i])) for i in range(len(hist)) if hist[i] > 0]
        print('   y>170 x hist:', nz)
        print('   y>170 y range', round(top[:,1].min(),1), round(top[:,1].max(),1), 'z', round(top[:,2].min(),1), round(top[:,2].max(),1))
    # find local maxima columns: for x bins, max y
    bins = np.linspace(-115, 115, 24)
    prof = []
    for i in range(len(bins)-1):
        m = (p[:,0] >= bins[i]) & (p[:,0] < bins[i+1])
        if m.sum(): prof.append(round(bins[i+1] - 5, 0))
    prof = []
    for i in range(len(bins)-1):
        m = (p[:,0] >= bins[i]) & (p[:,0] < bins[i+1])
        prof.append(int(round(p[m,1].max())) if m.sum() else 0)
    print('   max-y profile over x [-115..115] step 10:', prof)

d = local_pts(base + 'm2/out/mega_skyring.glb')
for k, p in d.items():
    print(k, 'top y', round(p[:,1].max(),2), 'r max', round(np.hypot(p[:,0], p[:,2]).max(),1))
    top = p[p[:,1] > 90]
    if len(top): print('   y>90: r', round(np.hypot(top[:,0], top[:,2]).min(),1), round(np.hypot(top[:,0], top[:,2]).max(),1), 'y', round(top[:,1].min(),1), round(top[:,1].max(),1))

if __name__ == '__main__':
    _main()
