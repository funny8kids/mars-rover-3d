#!/usr/bin/env python3
"""glb_probe.py — read a GLB (no deps): world/local node bounds + optional vertex dump for anchor
calibration (m13 uses it to seat beacons on the delivered R8 GLBs)."""
import json, struct, sys, math
import numpy as np

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def load(path):
    data = open(path, 'rb').read()
    magic, ver, total = struct.unpack_from('<4sII', data, 0)
    clen, ctype = struct.unpack_from('<II', data, 12)
    j = json.loads(data[20:20 + clen].decode('utf8'))
    off = 20 + clen
    blen, btype = struct.unpack_from('<II', data, off)
    binc = data[off + 8: off + 8 + blen]
    return j, binc

def acc(j, binc, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    fmt, sz = COMP[a['componentType']]
    n = NCOMP[a['type']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', sz * n)
    arr = np.frombuffer(binc, dtype=np.dtype(fmt), count=a['count'] * n if stride == sz * n else -1,
                        offset=start) if stride == sz * n else None
    if arr is None:
        out = np.zeros((a['count'], n), dtype=np.float64)
        for k in range(a['count']):
            out[k] = np.frombuffer(binc, dtype=np.dtype(fmt), count=n, offset=start + k * stride)
        return out
    return arr.reshape(a['count'], n).astype(np.float64)

def trs(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=np.float64).reshape(4, 4).T
    M = np.eye(4)
    if 'scale' in node:
        M[:3, :3] = np.diag(node['scale'])
    if 'rotation' in node:
        x, y, z, w = node['rotation']
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M[:3, :3] = R @ M[:3, :3]
    if 'translation' in node:
        M[:3, 3] = node['translation']
    return M

def collect(j, binc):
    """returns dict nodeName -> float array (N,3) in glTF world coords (Y up, metres)"""
    out = {}
    nodes = j.get('nodes', [])
    scenes = j.get('scenes', [{'nodes': list(range(len(nodes)))}])
    roots = scenes[j.get('scene', 0)]['nodes']
    def walk(idx, parentM, name_prefix):
        nd = nodes[idx]
        M = parentM @ trs(nd)
        nm = nd.get('name', f'node{idx}')
        full = f'{name_prefix}/{nm}' if name_prefix else nm
        if 'mesh' in nd:
            m = j['meshes'][nd['mesh']]
            pts = []
            for p in m['primitives']:
                pos = acc(j, binc, p['attributes']['POSITION'])
                ph = np.concatenate([pos, np.ones((len(pos), 1))], axis=1)
                w = (M @ ph.T).T[:, :3]
                pts.append(w)
            if pts:
                out[full] = np.concatenate(pts, axis=0)
        for c in nd.get('children', []):
            walk(c, M, full)
    for r in roots:
        walk(r, np.eye(4), '')
    return out

def main():
    path = sys.argv[1]
    j, binc = load(path)
    d = collect(j, binc)
    print(path.split('/')[-1], 'nodes:', len(d))
    for name, pts in d.items():
        mn = pts.min(axis=0); mx = pts.max(axis=0)
        print(f'{name:38s} n={len(pts):6d}  x[{mn[0]:8.1f},{mx[0]:8.1f}] y[{mn[1]:7.1f},{mx[1]:7.1f}] z[{mn[2]:8.1f},{mx[2]:8.1f}]')
    if len(sys.argv) > 2 and sys.argv[2] == '--npy':
        np.savez(sys.argv[3], **{k.replace('/', '__'): v for k, v in d.items()})

if __name__ == '__main__':
    main()
