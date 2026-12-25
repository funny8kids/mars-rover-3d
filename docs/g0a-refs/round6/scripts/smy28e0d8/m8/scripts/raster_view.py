#!/usr/bin/env python3
"""Software orthographic rasterizer for GLB files (no Blender, no GPU).
Prints ASCII maps: material-ID map and shaded luminance map of a cropped view.
Usage: raster_view.py <glb> --center x,y,z --size S [--dir dx,dy,dz] [--up ux,uy,uz]
       [--res 120] [--mode mat|lum|both] [--plane xy|xz|yz] [--hide mat1,mat2]
Coords are Blender-frame (x, y_up, z) = glTF (x, z, -y) -> we convert glTF->Blender.
"""
import sys, json, struct, argparse, math
import numpy as np

def parse_glb(path):
    d = open(path, 'rb').read()
    jlen, = struct.unpack('<I', d[12:16])
    j = json.loads(d[20:20 + jlen])
    boff = 20 + jlen + 8
    return j, d, boff

def acc_np(j, d, boff, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    off = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    ct = a['componentType']; n = a['count']; tp = a['type']
    dt = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[ct]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[tp]
    stride = bv.get('byteStride')
    if stride and stride != nc * np.dtype(dt).itemsize:
        raw = np.frombuffer(d, dtype=np.uint8, count=stride * n, offset=off).reshape(n, stride)
        raw = raw[:, :nc * np.dtype(dt).itemsize].copy().view(dt).reshape(n, nc)
    else:
        raw = np.frombuffer(d, dtype=dt, count=n * nc, offset=off).reshape(n, nc)
    if nc == 1: return raw.reshape(-1)
    return raw

def quat_to_mat(q):
    x, y, z, w = q
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]], dtype=np.float64)

def node_mat(n):
    if 'matrix' in n:
        return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T
    M = np.eye(4)
    R = quat_to_mat(n.get('rotation', [0, 0, 0, 1]))
    S = np.diag(n.get('scale', [1, 1, 1]))
    M[:3, :3] = R @ S
    M[:3, 3] = n.get('translation', [0, 0, 0])
    return M

def load_geo(path):
    j, d, boff = parse_glb(path)
    nodes = j['nodes']
    mats = [m.get('name', '?') for m in j.get('materials', [])]
    tris = []   # (N,3,3) world Blender coords
    tmat = []
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent[c] = i
    world = {}
    def wmat(i):
        if i in world: return world[i]
        M = node_mat(nodes[i])
        if i in parent: M = wmat(parent[i]) @ M
        world[i] = M
        return M
    # glTF -> Blender: (x,y,z) -> (x,-z,y)
    C = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
    for i, n in enumerate(nodes):
        if 'mesh' not in n: continue
        M = C @ wmat(i)
        mesh = j['meshes'][n['mesh']]
        for p in mesh['primitives']:
            pos = acc_np(j, d, boff, p['attributes']['POSITION']).astype(np.float64)
            pos = np.concatenate([pos, np.ones((len(pos), 1))], axis=1) @ M.T
            pos = pos[:, :3]
            if 'indices' in p:
                idx = acc_np(j, d, boff, p['indices']).astype(np.int64).reshape(-1, 3)
            else:
                idx = np.arange(len(pos)).reshape(-1, 3)
            tris.append(pos[idx])
            mi = p.get('material', -1)
            tmat.append(np.full(len(idx), mi, dtype=np.int32))
    if not tris: raise SystemExit('no geometry')
    return np.concatenate(tris), np.concatenate(tmat), mats

def raster(tris, tmat, mats, center, size, view, up, res, hide):
    view = np.array(view, float); view /= np.linalg.norm(view)
    up = np.array(up, float)
    right = np.cross(view, up); right /= np.linalg.norm(right)   # camera looks along -view? define: view = direction from camera to scene
    up = np.cross(right, view)
    c = np.array(center, float)
    W = res; H = max(4, int(res * 0.82))
    # map: u in [-size/2,size/2] -> [0,W); v up -> [0,H)
    rel = tris - c
    u = rel @ right; v = rel @ up; dep = rel @ view   # depth: bigger = further from camera (camera at -view*inf)
    pu = (u / size + 0.5) * W
    pv = (0.5 - v / size) * H
    img = np.full((H, W), -1, dtype=np.int32)
    zbuf = np.full((H, W), 1e18)
    hide = set(hide)
    for t in range(len(tris)):
        if tmat[t] in hide: continue
        x0, x1 = pu[t, 0], pu[t, 1]; y0, y1 = pv[t, 0], pv[t, 1]
        ax0, ax1 = pu[t, 0], pu[t, 2]; ay0, ay1 = pv[t, 0], pv[t, 2]
        minx = int(math.floor(min(x0, x1, ax1))); maxx = int(math.ceil(max(x0, x1, ax1)))
        miny = int(math.floor(min(y0, y1, ay1))); maxy = int(math.ceil(max(y0, y1, ay1)))
        if maxx < 0 or minx >= W or maxy < 0 or miny >= H: continue
        minx = max(minx, 0); maxx = min(maxx, W - 1); miny = max(miny, 0); maxy = min(maxy, H - 1)
        if maxx < minx or maxy < miny: continue
        xs = np.arange(minx, maxx + 1) + 0.5; ys = np.arange(miny, maxy + 1) + 0.5
        X, Y = np.meshgrid(xs, ys)
        d = (y1 - ay1) * (x0 - ax1) + (ax1 - x1) * (y0 - ay1)
        if abs(d) < 1e-12: continue
        w0 = ((y1 - ay1) * (X - ax1) + (ax1 - x1) * (Y - ay1)) / d
        w1 = ((ay1 - y0) * (X - ax1) + (x0 - ax1) * (Y - ay1)) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any(): continue
        z = w0 * dep[t, 0] + w1 * dep[t, 1] + w2 * dep[t, 2]
        sub = zbuf[miny:maxy + 1, minx:maxx + 1]
        subi = img[miny:maxy + 1, minx:maxx + 1]
        better = inside & (z < sub)
        sub[better] = z[better]
        subi[better] = tmat[t]
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('--center', default='0,0,0')
    ap.add_argument('--size', type=float, default=1.0)
    ap.add_argument('--dir', default='0,-1,0.25')
    ap.add_argument('--up', default='0,0,1')
    ap.add_argument('--res', type=int, default=110)
    ap.add_argument('--mode', default='both')
    ap.add_argument('--plane', default='')
    ap.add_argument('--hide', default='')
    ap.add_argument('--flip', action='store_true')
    a = ap.parse_args()
    tris, tmat, mats = load_geo(a.glb)
    center = [float(x) for x in a.center.split(',')]
    view = [float(x) for x in a.dir.split(',')]
    up = [float(x) for x in a.up.split(',')]
    if a.plane == 'xy': view = [0, 0, -1]; up = [0, 1, 0]
    elif a.plane == 'xz': view = [0, -1, 0]; up = [0, 0, 1]
    elif a.plane == 'yz': view = [-1, 0, 0]; up = [0, 0, 1]
    if a.flip: view = [-v for v in view]
    hide = set()
    for hid in a.hide.split(','):
        if not hid: continue
        hide.add(mats.index(hid) if hid in mats else int(hid))
    img = raster(tris, tmat, mats, center, a.size, view, up, a.res, hide)
    H, W = img.shape
    # material chars
    alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    mchar = {}
    for i, m in enumerate(mats):
        if i not in mchar: mchar[i] = alpha[i % len(alpha)]
    if a.mode in ('mat', 'both'):
        if a.mode == 'both': print('MATERIAL MAP (legend: ' + ' '.join('%s=%s' % (mchar[i], mats[i][:14]) for i in sorted(mchar)) + ')')
        if a.mode == 'mat': print('# legend: ' + ' '.join('%s=%s' % (mchar[i], mats[i][:16]) for i in sorted(mchar)))
        for y in range(H):
            print(''.join('.' if img[y, x] < 0 else mchar.get(int(img[y, x]), '?') for x in range(W)))
    if a.mode in ('lum', 'both'):
        # simple shading from depth gradient
        dep = img.astype(float)
        valid = img >= 0
        gy, gx = np.gradient(np.where(valid, dep, np.nan))
        gy = np.nan_to_num(gy); gx = np.nan_to_num(gx)
        shade = np.clip(0.55 + gx * 0.0 - gy * 0.0015 + 0.0, 0, 1)
        # use normal-ish: gradient of depth in screen space
        nrm = np.sqrt(gx * gx + gy * gy) + 1e-9
        lit = np.clip((gx * 0.6 + gy * 0.8) / nrm, -1, 1) * 0.5 + 0.5
        chars = ' .:-=+*#%@'
        if a.mode == 'both': print('SHADED (depth-gradient relief):')
        for y in range(H):
            row = []
            for x in range(W):
                if not valid[y, x]: row.append(' ')
                else:
                    row.append(chars[int(lit[y, x] * (len(chars) - 1))])
            print(''.join(row))

if __name__ == '__main__':
    main()
