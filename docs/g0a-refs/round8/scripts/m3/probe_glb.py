#!/usr/bin/env python3
"""Probe the exported GLB: degenerate triangles + boundary edges (float32 exact)."""
import json, struct, sys, math
import numpy as np

path = sys.argv[1]
data = open(path, 'rb').read()
jlen, = struct.unpack('<I', data[12:16])
j = json.loads(data[20:20 + jlen])
bin_off = 20 + jlen + 8
binbuf = data[bin_off:]
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def acc_array(ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    n = a['count'] * NC[a['type']]
    arr = np.frombuffer(binbuf, dtype=CT[a['componentType']], count=n, offset=off)
    return arr.reshape(a['count'], NC[a['type']])

tot_tri = 0
deg = []
for mi, m in enumerate(j['meshes']):
    for pi, p in enumerate(m['primitives']):
        pos = acc_array(p['attributes']['POSITION']).astype(np.float64)
        idx = acc_array(p['indices']).astype(np.int64).reshape(-1, 3)
        v0 = pos[idx[:, 0]]; v1 = pos[idx[:, 1]]; v2 = pos[idx[:, 2]]
        ar = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
        tot_tri += len(idx)
        bad = np.where(ar <= 840.0 * 840.0 * 1e-9)[0]
        for bi in bad:
            deg.append((mi, pi, float(ar[bi]), [round(float(c), 3) for c in v0[bi]],
                        [round(float(c), 3) for c in v1[bi]], [round(float(c), 3) for c in v2[bi]]))
print("tris", tot_tri, "degenerate", len(deg))
for d in deg[:20]:
    print("  DEG", d)
# boundary edges by welded vertex key
keys = {}
allE = {}
for mi, m in enumerate(j['meshes']):
    for pi, p in enumerate(m['primitives']):
        pos = acc_array(p['attributes']['POSITION']).astype(np.float32)
        idx = acc_array(p['indices']).astype(np.int64).reshape(-1, 3)
        wk = np.round(pos.astype(np.float64) / 0.02).astype(np.int64)
        for t in idx:
            ks = [tuple(wk[i]) for i in t]
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = (ks[a], ks[b]) if ks[a] <= ks[b] else (ks[b], ks[a])
                allE[e] = allE.get(e, 0) + 1
bnd = [e for e, c in allE.items() if c == 1]
nm = [e for e, c in allE.items() if c > 2]
print("edges", len(allE), "boundary", len(bnd), "nonmanifold", len(nm))
for e in bnd[:12]:
    print("  BND", [round(c * 0.02, 2) for c in e[0]], [round(c * 0.02, 2) for c in e[1]])
