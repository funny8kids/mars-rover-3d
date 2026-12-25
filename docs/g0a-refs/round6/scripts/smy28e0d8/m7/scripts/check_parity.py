#!/usr/bin/env python3
"""Parity gate: baseline vs candidate GLB: node names/hierarchy/TRS, material names &
PBR params (float32 tolerance), world bbox, scene roots, tris."""
import json, struct, sys, math

def load(path):
    d = open(path, 'rb').read()
    magic, ver, ln = struct.unpack('<4sII', d[:12])
    off = 12
    clen, ct = struct.unpack('<II', d[off:off + 8])
    j = json.loads(d[off + 8:off + 8 + clen])
    bin_off = off + 8 + clen + 8
    return j, d[bin_off:], len(d)

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def acc(j, binc, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    fmt, sz = COMP[a['componentType']]
    n = NCOMP[a['type']]
    cnt = a['count']
    st = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    import numpy as np
    return np.frombuffer(binc, dtype=np.dtype(fmt).newbyteorder('<'), count=cnt * n, offset=st).reshape(cnt, n)

def world_bbox(j, binc):
    import numpy as np
    nodes = j['nodes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent[c] = i
    def local(n):
        m = np.eye(4)
        t = n.get('translation', [0, 0, 0]); q = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
        x, y, z, w = q
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                      [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                      [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        m[:3, :3] = R @ np.diag(s); m[:3, 3] = t
        return m
    cache = {}
    def W(i):
        if i in cache: return cache[i]
        m = local(nodes[i])
        if i in parent: m = W(parent[i]) @ m
        cache[i] = m; return m
    mn = np.full(3, 1e9); mx = np.full(3, -1e9)
    tris = 0
    for i, n in enumerate(nodes):
        if 'mesh' not in n: continue
        M = W(i)
        for p in j['meshes'][n['mesh']]['primitives']:
            pos = acc(j, binc, p['attributes']['POSITION'])
            wp = pos @ M[:3, :3].T + M[:3, 3]
            mn = np.minimum(mn, wp.min(0)); mx = np.maximum(mx, wp.max(0))
            tris += j['accessors'][p['indices']]['count'] // 3 if 'indices' in p else len(pos) // 3
    return mn, mx, tris

def cmp_mats(a, b, tol=2e-6):
    diffs = []
    if len(a) != len(b): return ['material count %d -> %d' % (len(a), len(b))]
    for ma, mb in zip(a, b):
        if ma.get('name') != mb.get('name'):
            diffs.append('name %s -> %s' % (ma.get('name'), mb.get('name')))
        for k in set(ma) | set(mb):
            if k == 'name': continue
            va, vb = ma.get(k), mb.get(k)
            if k == 'pbrMetallicRoughness':
                for kk in set(va or {}) | set(vb or {}):
                    xa, xb = (va or {}).get(kk), (vb or {}).get(kk)
                    if isinstance(xa, list):
                        if not isinstance(xb, list) or len(xa) != len(xb) or any(abs(x-y) > tol for x, y in zip(xa, xb)):
                            diffs.append('%s.%s %s -> %s' % (ma.get('name'), kk, xa, xb))
                    elif isinstance(xa, float) or isinstance(xb, float):
                        if xa is None or xb is None or abs(xa-xb) > tol:
                            diffs.append('%s.%s %s -> %s' % (ma.get('name'), kk, xa, xb))
                    elif xa != xb:
                        diffs.append('%s.%s %s -> %s' % (ma.get('name'), kk, xa, xb))
            elif isinstance(va, list) and isinstance(vb, list):
                if len(va) != len(vb) or any(abs(x-y) > tol for x, y in zip(va, vb)):
                    diffs.append('%s.%s %s -> %s' % (ma.get('name'), k, va, vb))
            elif isinstance(va, dict) and isinstance(vb, dict):
                def deep(a, b, path):
                    out = []
                    for kk in set(a) | set(b):
                        xa, xb = a.get(kk), b.get(kk)
                        if isinstance(xa, dict) and isinstance(xb, dict):
                            out += deep(xa, xb, path + '.' + kk)
                        elif isinstance(xa, (int, float)) and isinstance(xb, (int, float)):
                            if abs(xa - xb) > tol:
                                out.append('%s %s -> %s' % (path + '.' + kk, xa, xb))
                        elif xa != xb:
                            out.append('%s %s -> %s' % (path + '.' + kk, xa, xb))
                    return out
                diffs += ['%s %s' % (ma.get('name'), x) for x in deep(va, vb, k)]
            elif va != vb:
                diffs.append('%s.%s %s -> %s' % (ma.get('name'), k, va, vb))
    return diffs

def check(base, cand, bbox_tol=0.002):
    ja, ba, sa = load(base); jb, bb, sb = load(cand)
    res = {}
    na = [(n.get('name'), tuple(n.get('translation', (0, 0, 0))), n.get('children', [])) for n in ja['nodes']]
    nb = [(n.get('name'), tuple(n.get('translation', (0, 0, 0))), n.get('children', [])) for n in jb['nodes']]
    res['nodes_same'] = na == nb
    if na != nb:
        res['nodes_diff'] = [(x, y) for x, y in zip(na, nb) if x != y][:5]
    res['scene_roots_same'] = ja['scenes'] == jb['scenes']
    res['material_names_same'] = [m.get('name') for m in ja['materials']] == [m.get('name') for m in jb['materials']]
    res['material_diffs'] = cmp_mats(ja['materials'], jb['materials'])
    mna, mxa, ta = world_bbox(ja, ba); mnb, mxb, tb = world_bbox(jb, bb)
    res['bbox_base'] = [list(map(float, mna.round(5))), list(map(float, mxa.round(5)))]
    res['bbox_cand'] = [list(map(float, mnb.round(5))), list(map(float, mxb.round(5)))]
    res['bbox_max_delta'] = float(max(abs(mna - mnb).max(), abs(mxa - mxb).max()))
    res['bbox_same'] = res['bbox_max_delta'] <= bbox_tol
    res['tris_base'] = ta; res['tris_cand'] = tb
    res['bytes_base'] = sa; res['bytes_cand'] = sb
    res['ok'] = res['nodes_same'] and res['scene_roots_same'] and res['material_names_same'] and not res['material_diffs'] and res['bbox_same']
    return res

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('base'); ap.add_argument('cand'); ap.add_argument('--bbox-tol', type=float, default=0.002)
    a = ap.parse_args()
    r = check(a.base, a.cand, bbox_tol=a.bbox_tol)
    print(json.dumps(r, indent=1))
    print('PARITY', 'PASS' if r['ok'] else 'FAIL')
    sys.exit(0 if r['ok'] else 1)
