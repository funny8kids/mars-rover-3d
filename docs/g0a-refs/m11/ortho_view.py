#!/usr/bin/env python3
"""Orthographic material-coded rasteriser for a GLB (geometry inspection, no renderer).

Usage: python3 ortho_view.py <glb> <view> [cols]
views: side (from +x), left (from -x), front (from -z gltf = nose), rear (from +z),
       top (from +y), threeq (orthographic from front-left-high)
"""
import json, struct, sys
import numpy as np

CHAR = {
    'sol_ivory': 'W', 'sol_orange': 'R', 'sol_alloy': 'a', 'sol_graphite': 'k',
    'sol_cell': 'c', 'sol_seal': '.', 'sol_tyre': 'T', 'sol_glass': 'g',
    'sol_lamp': '*', 'sol_link': '*', 'sol_brake': '*', 'sol_nav': '*', 'sol_boost': '*',
    'sol_stripe': 's',
}

def load(path):
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    boff = 20 + clen + 8
    acc, bvs = j['accessors'], j['bufferViews']
    ctype = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}
    ncomp = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def read(i):
        a = acc[i]; bv = bvs[a['bufferView']]
        dt = np.dtype('<' + ctype[a['componentType']])
        n = ncomp[a['type']]
        start = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', dt.itemsize * n)
        raw = np.frombuffer(data, dtype=np.uint8, count=stride * (a['count'] - 1) + dt.itemsize * n, offset=start)
        if stride == dt.itemsize * n:
            arr = raw.view(dt).reshape(a['count'], n)
        else:
            arr = np.stack([np.frombuffer(raw[k * stride:k * stride + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
        return arr.astype(np.float64)
    def node_mat(n):
        T = np.eye(4)
        if 'translation' in n: T[:3, 3] = n['translation']
        R = np.eye(3)
        if 'rotation' in n:
            x, y, z, w = n['rotation']
            R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                          [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                          [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        S = np.diag(n.get('scale', [1, 1, 1]))
        M = np.eye(4); M[:3, :3] = R @ S; M[:3, 3] = T[:3, 3]
        return M
    tris = []  # (verts Nx3x3, char)
    mats = [m.get('name', '') for m in j.get('materials', [])]
    def walk(i, M):
        n = j['nodes'][i]; L = M @ node_mat(n)
        if 'mesh' in n:
            for p in j['meshes'][n['mesh']]['primitives']:
                if 'indices' not in p:
                    continue
                pos = read(p['attributes']['POSITION'])
                idx = read(p['indices']).astype(int).ravel().reshape(-1, 3)
                v = (L[:3, :3] @ pos.T).T + L[:3, 3]
                ch = CHAR.get(mats[p['material']] if 'material' in p else '', '?')
                tris.append((v[idx], ch))
        for c in n.get('children', []):
            walk(c, L)
    for s in j['scenes'][0]['nodes']:
        walk(s, np.eye(4))
    return tris

CAM = {
    # name: (right, up, toward-viewer) in glTF coords (x right, y up, z forward=nose)
    'side':   ((0, 0, 1), (0, 1, 0), (1, 0, 0)),       # see the +x flank, nose to the right
    'left':   ((0, 0, -1), (0, 1, 0), (-1, 0, 0)),
    'front':  ((-1, 0, 0), (0, 1, 0), (0, 0, 1)),      # camera in front of the nose looking back
    'rear':   ((1, 0, 0), (0, 1, 0), (0, 0, -1)),
    'top':    ((1, 0, 0), (0, 0, 1), (0, 1, 0)),       # nose up
    'threeq': None,
}

def render(path, view='threeq', cols=118):
    tris = load(path)
    if view == 'threeq':
        t = np.radians(32)
        ez = np.array([-0.62, 0.42, 0.66]); ez /= np.linalg.norm(ez)
        up = np.array([0, 1, 0.0])
        r = np.cross(up, -ez); r /= np.linalg.norm(r)
        u = np.cross(-ez, r)
        R, U, T = tuple(r), tuple(u), tuple(ez)
    else:
        R, U, T = CAM[view]
    R, U, T = np.array(R, float), np.array(U, float), np.array(T, float)
    allv = np.concatenate([t[0].reshape(-1, 3) for t in tris])
    px, py, pz = allv @ R, allv @ U, allv @ T
    x0, x1, y0, y1 = px.min(), px.max(), py.min(), py.max()
    aspect = (y1 - y0) / (x1 - x0)
    rows = max(8, int(cols * aspect * 0.5))
    W, H = cols, rows
    zbuf = np.full((H, W), -1e9)
    cbuf = np.full((H, W), ' ', dtype='<U1')
    sx = (W - 1) / (x1 - x0); sy = (H - 1) / (y1 - y0)
    for arr, ch in tris:
      for verts in arr:
        a = verts @ R; b = verts @ U; c = verts @ T
        X = (a - x0) * sx; Y = (H - 1) - (b - y0) * sy
        for k in range(3):
            pass
        xmin = int(max(0, np.floor(X.min()))); xmax = int(min(W - 1, np.ceil(X.max())))
        ymin = int(max(0, np.floor(Y.min()))); ymax = int(min(H - 1, np.ceil(Y.max())))
        if xmax < xmin or ymax < ymin:
            continue
        gx, gy = np.meshgrid(np.arange(xmin, xmax + 1), np.arange(ymin, ymax + 1))
        x0_, y0_, x1_, y1_ = X[0], Y[0], X[1], Y[1]
        den = (y1_ - Y[2]) * (x0_ - X[2]) + (X[2] - x1_) * (y0_ - Y[2])
        if abs(den) < 1e-12:
            continue
        w0 = ((y1_ - Y[2]) * (gx - X[2]) + (X[2] - x1_) * (gy - Y[2])) / den
        w1 = ((Y[2] - y0_) * (gx - X[2]) + (x0_ - X[2]) * (gy - Y[2])) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not m.any():
            continue
        z = w0 * c[0] + w1 * c[1] + w2 * c[2]
        sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
        better = m & (z > sub)
        sub[better] = z[better]
        csub = cbuf[ymin:ymax + 1, xmin:xmax + 1]
        csub[better] = ch
    print(f"== {path}  view={view}  extents(m): {x1-x0:.2f} x {y1-y0:.2f} x {pz.max()-pz.min():.2f}  "
          f"x:[{x0:.2f},{x1:.2f}] y:[{y0:.2f},{y1:.2f}]")
    import os
    if os.environ.get("RULER"):
        hdr = ' ' * 5
        for c in range(0, W, 10):
            xm = x0 + c / sx
            hdr += str(round(xm, 1)).ljust(10)
        print(hdr)
        for r in range(H):
            ym = y0 + ((H - 1) - r) / sy
            print(f"{ym:5.2f}" + ''.join(cbuf[r]).rstrip())
    else:
        for row in cbuf:
            print(''.join(row).rstrip())

if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'threeq',
           int(sys.argv[3]) if len(sys.argv) > 3 else 118)
