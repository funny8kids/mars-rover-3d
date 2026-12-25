#!/usr/bin/env python3
"""Parity check: shipped GLB (baseline) vs m11 rebuilt candidate.
Compares node names / hierarchy / TRS, mesh names + attribute sets, material JSON, per-node and
overall world bbox, origin, and declares explicit allowed deltas.
usage: python3 scripts/parity_check.py <baseline.glb> <candidate.glb> [--allow-translation node=dx,dy,dz]
"""
import sys, json, struct, math
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def load(path):
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    return j, data, 20 + clen + 8


def acc(j, data, boff, idx):
    a = j['accessors'][idx]; bv = j['bufferViews'][a['bufferView']]
    dt = CT[a['componentType']]; n = NC[a['type']]
    start = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(data, dtype=dt, count=a['count'] * n, offset=start).reshape(a['count'], n)


def walk(j):
    out = []
    def mat(n):
        M = np.eye(4)
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T
        if 'rotation' in n:
            x, y, z, w = n['rotation']
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            M[:3, :3] = R
        if 'scale' in n:
            M[:3, :3] = M[:3, :3] @ np.diag(n['scale'])
        if 'translation' in n:
            M[:3, 3] = n['translation']
        return M
    def rec(i, P, parent):
        n = j['nodes'][i]; M = P @ mat(n)
        out.append((n.get('name'), parent, n, M))
        for c in n.get('children', []):
            rec(c, M, n.get('name'))
    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        rec(r, np.eye(4), None)
    return out


def world_bbox(j, data, boff, only=None):
    mn = np.full(3, 1e9); mx = np.full(3, -1e9)
    per = {}
    for name, parent, n, M in walk(j):
        if 'mesh' not in n:
            continue
        p = j['meshes'][n['mesh']]['primitives'][0]
        pos = acc(j, data, boff, p['attributes']['POSITION']).astype(np.float64)
        W = pos @ M[:3, :3].T + M[:3, 3]
        lo = W.min(0); hi = W.max(0)
        per[name] = (lo, hi)
        mn = np.minimum(mn, lo); mx = np.maximum(mx, hi)
    return mn, mx, per


def trs(n):
    return (tuple(round(v, 6) for v in n.get('translation', [0, 0, 0])),
            tuple(round(v, 6) for v in n.get('rotation', [0, 0, 0, 1])),
            tuple(round(v, 6) for v in n.get('scale', [1, 1, 1])))


def compare(A, B, allow_tr=None, allow_bbox=None, bbox_tol=1e-4):
    ja, da, ba = load(A); jb, db, bb = load(B)
    ok = True
    def chk(cond, msg):
        nonlocal ok
        print(("  PASS  " if cond else "  FAIL  ") + msg)
        if not cond: ok = False
    wa = walk(ja); wb = walk(jb)
    na = [x[0] for x in wa]; nb = [x[0] for x in wb]
    chk(na == nb, "node names/order identical: %s" % na)
    chk([x[1] for x in wa] == [x[1] for x in wb], "node parent hierarchy identical")
    for (a, b) in zip(wa, wb):
        name = a[0]
        ta, tb = trs(a[2]), trs(b[2])
        if allow_tr and name in allow_tr:
            # translation deliberately changed; rotation/scale must still match
            chk(ta[1] == tb[1] and ta[2] == tb[2],
                "%s rotation/scale identical; translation DELIBERATE %s -> %s (allowed)" % (name, ta[0], tb[0]))
        else:
            chk(ta == tb, "%s TRS identical" % name)
    ma = [(m.get('name'), [sorted(p['attributes']) for p in m['primitives']]) for m in ja['meshes']]
    mb = [(m.get('name'), [sorted(p['attributes']) for p in m['primitives']]) for m in jb['meshes']]
    chk(ma == mb, "mesh names/order + primitive attribute sets identical: %s" % [x[0] for x in mb])
    chk([m.get('name') for m in ja['materials']] == [m.get('name') for m in jb['materials']],
        "material names/order identical: %s" % [m.get('name') for m in jb['materials']])
    chk(ja['materials'] == jb['materials'], "material JSON deep-equal")
    chk(ja.get('extensionsUsed', []) == jb.get('extensionsUsed', []),
        "extensionsUsed identical: %s" % jb.get('extensionsUsed', []))
    amin, amax, aper = world_bbox(ja, da, ba)
    bmin, bmax, bper = world_bbox(jb, db, bb)
    da_ = np.abs(amin - bmin).max(); db_ = np.abs(amax - bmax).max()
    chk(da_ < bbox_tol and db_ < bbox_tol, "overall world bbox identical: before %s..%s after %s..%s (delta %.2e/%.2e)" % (
        np.round(amin, 4).tolist(), np.round(amax, 4).tolist(), np.round(bmin, 4).tolist(), np.round(bmax, 4).tolist(), da_, db_))
    for name in aper:
        if name in allow_tr or (allow_bbox and name in allow_bbox):
            lo, hi = bper[name]
            inside = bool((lo >= bmin - 1e-4).all() and (hi <= bmax + 1e-4).all())
            chk(inside, "%s bbox %s..%s (relocated, allowed) still inside overall bbox" % (
                name, np.round(lo, 4).tolist(), np.round(hi, 4).tolist()))
        else:
            d0 = np.abs(aper[name][0] - bper[name][0]).max(); d1 = np.abs(aper[name][1] - bper[name][1]).max()
            chk(d0 < bbox_tol and d1 < bbox_tol, "%s world bbox identical (delta %.2e/%.2e, tol %.0e)" % (name, d0, d1, bbox_tol))
    origins = all(np.allclose(x[3][:3, 3], y[3][:3, 3], atol=1e-5) or (allow_tr and x[0] in allow_tr) for x, y in zip(wa, wb))
    chk(origins, "node origin (world translation) identical")
    print("PARITY", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    A, B = sys.argv[1], sys.argv[2]
    allow = {}
    allow_bbox = set()
    bbox_tol = 1e-4
    for i, a in enumerate(sys.argv):
        if a == "--bbox-tol":
            bbox_tol = float(sys.argv[i + 1])
        if a == "--allow-translation":
            allow[sys.argv[i + 1].split('=')[0]] = True
        if a == "--allow-bbox":
            allow_bbox.add(sys.argv[i + 1].split('=')[0])
    print("== PARITY %s -> %s" % (A.split('/')[-1], B.split('/')[-1]))
    sys.exit(0 if compare(A, B, allow, allow_bbox, bbox_tol) else 1)
