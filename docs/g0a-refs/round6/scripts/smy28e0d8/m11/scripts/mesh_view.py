#!/usr/bin/env python3
"""Software orthographic rasteriser -> ASCII shading, pure numpy (no viewer needed).
Reads a GLB directly (world transforms applied), z-buffers triangles, Lambert + ambient shade.
usage: mesh_view.py file.glb [azimuth_deg=35] [elevation_deg=22] [cols=150] [--flat] [--sil] [--ry=deg]
Prints one ASCII frame. Ground reference: y=0 plane (glTF up) drawn as a faint horizon line where a ray
hits the plane first (only if --ground).
"""
import sys, json, struct, math
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from glb_inspect import load, acc, walk

def gather(path, only=None):
    j, data, boff = load(path)
    tris = []
    cols = []
    # average texture colour per material (cheap): decode first baseColorTexture if PNG available
    for i, n, M in walk(j):
        if 'mesh' not in n: continue
        if only and n.get('name') not in only: continue
        for p in j['meshes'][n['mesh']]['primitives']:
            pos = acc(j, data, boff, p['attributes']['POSITION']).astype(np.float64)
            idx = acc(j, data, boff, p['indices']).reshape(-1).astype(np.int64) if 'indices' in p else np.arange(len(pos))
            W = pos @ M[:3, :3].T + M[:3, 3]
            T = W[idx].reshape(-1, 3, 3)
            tris.append(T)
            mat = j['materials'][p['material']] if 'material' in p else {}
            f = mat.get('pbrMetallicRoughness', {}).get('baseColorFactor', [0.8, 0.8, 0.8, 1])
            cols.append(np.array(f[:3]))
    T = np.concatenate(tris)
    C = np.concatenate([np.tile(c, (len(t), 1)) for c, t in zip(cols, tris)])
    return T, C

def render(path, az=35, el=22, cols=150, flat=False, sil=False, ground=False, yaw_extra=0.0, roll=0.0, zoom=None, only=None):
    T, C = gather(path, only)
    az = math.radians(az); el = math.radians(el)
    # camera looks from direction (az, el) toward origin; right/up basis
    d = np.array([math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az)])  # from origin -> camera
    up0 = np.array([0.0, 1.0, 0.0])
    r = np.cross(up0, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    # screen coords: right = r, up = u, depth along d (bigger = closer)
    def proj(P):
        return np.stack([P @ r, P @ u, P @ d], axis=-1)
    S = proj(T.reshape(-1, 3)).reshape(-1, 3, 3)
    allp = S[:, :, :2].reshape(-1, 2)
    lo = allp.min(0); hi = allp.max(0)
    if zoom:
        c = (lo + hi) / 2; half = (hi - lo).max() / 2 / zoom
        lo = c - half; hi = c + half
    w = hi[0] - lo[0]; h = hi[1] - lo[1]
    # char aspect: rows = cols * (h/w) * 0.5
    rows = max(8, int(round(cols * h / w * 0.5)))
    SS = 2
    W, H = cols * SS, rows * SS
    # fit: preserve aspect by expanding width or height
    scale = min(W / w, H / h)
    cx = (lo[0] + hi[0]) / 2; cy = (lo[1] + hi[1]) / 2
    def to_px(P):
        return np.stack([(P[:, 0] - cx) * scale + W / 2, H / 2 - (P[:, 1] - cy) * scale], axis=-1)
    P2 = to_px(S.reshape(-1, 3)).reshape(-1, 3, 2)
    zbuf = np.full((H, W), -1e18)
    nbuf = np.zeros((H, W, 3))
    cbuf = np.zeros((H, W, 3))
    # face normals in world (CCW front)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(N, axis=1); good = ln > 1e-12
    N[good] /= ln[good][:, None]
    # lighting: key from camera-left-top, fill ambient
    Ldir = np.array([-0.35, 0.80, 0.50]); Ldir /= np.linalg.norm(Ldir)
    L2 = np.stack([Ldir @ r, Ldir @ u, Ldir @ d])
    for ti in range(len(T)):
        a, b, c = P2[ti]
        za, zb, zc = S[ti, 0, 2], S[ti, 1, 2], S[ti, 2, 2]
        x0 = int(max(0, math.floor(min(a[0], b[0], c[0])))); x1 = int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
        y0 = int(max(0, math.floor(min(a[1], b[1], c[1])))); y1 = int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
        if x1 < x0 or y1 < y0: continue
        xs = np.arange(x0, x1 + 1) + 0.5; ys = np.arange(y0, y1 + 1) + 0.5
        X, Y = np.meshgrid(xs, ys)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
        if not m.any(): continue
        z = l1 * za + l2 * zb + l3 * zc
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = m & (z > sub)
        if not upd.any(): continue
        sub[upd] = z[upd]
        nn = N[ti] if good[ti] else np.array([0, 1, 0.0])
        # lighting in view space; flip if facing away (open shells/double-sided seen from behind)
        nv = np.array([nn @ r, nn @ u, nn @ d])
        ndl = max(0.0, float(nv @ L2))
        shade = 0.18 + 0.82 * ndl
        nbuf[y0:y1 + 1, x0:x1 + 1][upd] = nv
        col = C[ti] * shade
        if sil: col = C[ti] * 0.8 + 0.2 * shade
        cbuf[y0:y1 + 1, x0:x1 + 1][upd] = col
    cov = zbuf > -1e17
    RAMP = " .:-=+*#%@"
    lum = 0.2126 * cbuf[..., 0] + 0.7152 * cbuf[..., 1] + 0.0722 * cbuf[..., 2]
    if cov.any():
        vals = lum[cov]
        lo, hi = np.percentile(vals, 3), np.percentile(vals, 97)
        if hi - lo > 1e-6:
            lum = np.clip((lum - lo) / (hi - lo), 0, 1) ** 0.85
    # edge enhance: mark silhouette boundary with '|'? keep simple
    out = []
    for ry in range(rows):
        line = []
        for cx in range(cols):
            blk = cov[ry * SS:(ry + 1) * SS, cx * SS:(cx + 1) * SS]
            if not blk.any():
                line.append(' ')
                continue
            lb = lum[ry * SS:(ry + 1) * SS, cx * SS:(cx + 1) * SS][blk].mean()
            v = min(0.999, max(0.0, lb))
            line.append(RAMP[int(v * (len(RAMP) - 1))])
        out.append(''.join(line))
    print('\n'.join(out))
    print('# %s  tris=%d  bbox=%s..%s  az=%g el=%g' % (path.split('/')[-1], len(T),
          np.round(T.reshape(-1, 3).min(0), 2).tolist(), np.round(T.reshape(-1, 3).max(0), 2).tolist(), math.degrees(az), math.degrees(el)))

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    flags = set(x for x in sys.argv[1:] if x.startswith('--'))
    only = [x.split('=',1)[1] for x in sys.argv[1:] if x.startswith('--node=')]
    only = only[0].split(',') if only else None
    path = a[0]; az = float(a[1]) if len(a) > 1 else 35; el = float(a[2]) if len(a) > 2 else 22; cols = int(a[3]) if len(a) > 3 else 150
    render(path, az, el, cols, flat='--flat' in flags, sil='--sil' in flags, ground='--ground' in flags, only=only)
