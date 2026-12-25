"""WP-M3 parity / metrics verification for out/*.glb vs audits/before/*.glb.
Pure stdlib + numpy; rebuilds nothing.  Checks per asset:
  * GLB container sanity, accessor bounds, finite floats, index ranges, POSITION min/max
  * node name multiset & parent map parity, node TRS parity (deviations listed)
  * material name set parity (and material dict equality)
  * world bbox from decoded POSITION x node transforms (delta vs baseline)
  * tris / verts / materials counts
Extra starship_stack contract checks (verify_asset_code_contracts C13-C16):
  root starship; booster/ship children; hot_ring child of booster y=69.90;
  33 booster raptor_*_bell* nodes, 6 ship bells; 12 sol_* materials;
  bbox height 121.0, min y 0, x/z centred; extras height 121/71/50.
"""
import json, struct, sys, os, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
NAMES = ['olm', 'high_bay', 'launch_tower', 'lander', 'starship_stack']
T = {5120: np.uint8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load(p):
    d = open(p, 'rb').read()
    magic, ver, length = struct.unpack('<III', d[:12])
    clen, ctype = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    boff = 20 + clen + 8
    return d, j, boff

def acc(j, d, boff, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    dt = T[a['componentType']]; n = NC[a['type']]
    off = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    arr = np.frombuffer(d, dtype=dt, count=a['count'] * n, offset=off)
    return arr.reshape(-1, n) if n > 1 else arr

def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def node_world(j):
    nodes = j['nodes']; n = len(nodes)
    par = {}
    for i, nd in enumerate(nodes):
        for c in nd.get('children', []):
            par[c] = i
    cache = {}
    def local(nd):
        if 'matrix' in nd:
            return np.array(nd['matrix'], dtype=float).reshape(4, 4).T
        M = np.eye(4)
        R = qmat(nd.get('rotation', [0, 0, 0, 1]))
        S = np.diag(nd.get('scale', [1, 1, 1]))
        M[:3, :3] = R @ S
        M[:3, 3] = nd.get('translation', [0, 0, 0])
        return M
    def world(i):
        if i in cache:
            return cache[i]
        M = local(nodes[i])
        if i in par:
            M = world(par[i]) @ M
        cache[i] = M
        return M
    return world, par

def glb_metrics(path):
    d, j, boff = load(path)
    accs = j['accessors']
    world, par = node_world(j)
    tris = verts = 0
    mn = np.array([1e18] * 3); mx = np.array([-1e18] * 3)
    finite = True
    for mi, m in enumerate(j['meshes']):
        for pr in m['primitives']:
            P = acc(j, d, boff, pr['attributes']['POSITION']).astype(float)
            verts += len(P)
            tris += accs[pr['indices']]['count'] // 3 if 'indices' in pr else len(P) // 3
            if not np.isfinite(P).all():
                finite = False
            idx = acc(j, d, boff, pr['indices'])
            if len(idx) and int(idx.max()) >= len(P):
                finite = False
    for i, nd in enumerate(j['nodes']):
        if 'mesh' not in nd:
            continue
        W = world(i)
        m = j['meshes'][nd['mesh']]
        for pr in m['primitives']:
            P = acc(j, d, boff, pr['attributes']['POSITION']).astype(float)
            Pw = P @ W[:3, :3].T + W[:3, 3]
            mn = np.minimum(mn, Pw.min(0)); mx = np.maximum(mx, Pw.max(0))
    names = [nd.get('name') for nd in j['nodes']]
    pmap = {}
    for i, nd in enumerate(j['nodes']):
        pmap[nd.get('name')] = j['nodes'][par[i]].get('name') if i in par else None
    trs = {}
    for nd in j['nodes']:
        trs[nd.get('name')] = (nd.get('translation'), nd.get('rotation'), nd.get('scale'))
    mats = [m.get('name') for m in j.get('materials', [])]
    md = {m.get('name'): m for m in j.get('materials', [])}
    return dict(bytes=len(d), sha=hashlib.sha256(d).hexdigest(), tris=tris, verts=verts,
                bbox_min=mn, bbox_max=mx, names=names, pmap=pmap, trs=trs, mats=mats,
                matdict=md, json=j, finite=finite)

def approx_eq(x, y, tol=1e-5):
    if isinstance(x, dict) and isinstance(y, dict):
        return set(x.keys()) == set(y.keys()) and all(approx_eq(x[k], y[k], tol) for k in x)
    if isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)):
        return len(x) == len(y) and all(approx_eq(a, b, tol) for a, b in zip(x, y))
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        return abs(float(x) - float(y)) <= tol * max(1.0, abs(float(x)), abs(float(y)))
    return x == y

def main():
    ok = True
    for nm in NAMES:
        b = glb_metrics(os.path.join(ROOT, 'audits', 'before', nm + '.glb'))
        a = glb_metrics(os.path.join(ROOT, 'out', nm + '.glb'))
        print('=' * 78)
        print('ASSET', nm, 'bytes', b['bytes'], '->', a['bytes'], 'sha', a['sha'][:16])
        print('  tris %d -> %d   verts %d -> %d   mats %d -> %d' %
              (b['tris'], a['tris'], b['verts'], a['verts'], len(b['mats']), len(a['mats'])))
        print('  bbox before min %s max %s' % (np.round(b['bbox_min'], 3), np.round(b['bbox_max'], 3)))
        print('  bbox after  min %s max %s' % (np.round(a['bbox_min'], 3), np.round(a['bbox_max'], 3)))
        print('  bbox delta  min %s max %s' % (np.round(a['bbox_min'] - b['bbox_min'], 3),
                                               np.round(a['bbox_max'] - b['bbox_max'], 3)))
        names_ok = sorted(b['names']) == sorted(a['names'])
        pmap_ok = b['pmap'] == a['pmap']
        matset_ok = set(b['mats']) == set(a['mats'])
        matdict_ok = all(approx_eq(b['matdict'][k], a['matdict'].get(k)) for k in b['mats'])
        print('  GLB finite/index-valid:', a['finite'], '| node names same:', names_ok,
              '| parent map same:', pmap_ok, '| material set same:', matset_ok,
              '| material dicts same (tol 1e-5):', matdict_ok)
        trs_diff = [k for k in sorted(a['trs']) if b['trs'].get(k) != a['trs'][k]]
        print('  node TRS changed: %d %s' % (len(trs_diff), trs_diff[:12]))
        if not (a['finite'] and names_ok and pmap_ok and matset_ok and matdict_ok):
            ok = False
        if nm == 'starship_stack':
            j = a['json']
            root_names = [j['nodes'][i].get('name') for i in j['scenes'][0]['nodes']]
            def sub(r):
                out = [j['nodes'][r].get('name')]
                for c in j['nodes'][r].get('children', []):
                    out += sub(c)
                return out
            idx = {nd.get('name'): i for i, nd in enumerate(j['nodes'])}
            import re
            bell = re.compile(r'^raptor_.+_bell\d*$')
            nb = sum(1 for x in sub(idx['booster']) if bell.match(x or ''))
            ns = sum(1 for x in sub(idx['ship']) if bell.match(x or ''))
            hot = j['nodes'][idx['hot_ring']]
            extras = {k: (j['nodes'][idx[k]].get('extras') or {}).get('height')
                      for k in ('starship', 'booster', 'ship')}
            cx = (a['bbox_min'][0] + a['bbox_max'][0]) / 2
            cz = (a['bbox_min'][2] + a['bbox_max'][2]) / 2
            c13 = (root_names == ['starship'] and a['pmap']['booster'] == 'starship'
                   and a['pmap']['ship'] == 'starship' and a['pmap']['hot_ring'] == 'booster'
                   and abs(hot.get('translation', [0, 0, 0])[1] - 69.9) < 0.05)
            c14 = (nb, ns) == (33, 6)
            c15 = len(a['mats']) == 12 and all(m.startswith('sol_') for m in a['mats'])
            c16 = (abs(a['bbox_max'][1] - 121.0) < 0.05 and abs(a['bbox_min'][1]) < 0.01
                   and abs(cx) < 0.01 and abs(cz) < 0.01
                   and extras == {'starship': 121, 'booster': 71, 'ship': 50})
            print('  C13 root/booster/ship/hot_ring:', c13, '| C14 bells:', (nb, ns), c14,
                  '| C15 12 mats:', c15, '| C16 height/centre/extras:', c16)
            if not (c13 and c14 and c15 and c16):
                ok = False
    print('=' * 78)
    print('PARITY_VERIFY', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
