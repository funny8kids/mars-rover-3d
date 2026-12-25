# Independent diff of world-space triangles between input and output GLB (pure python + numpy).
# For each node: counts identical-winding tris, reversed-winding tris (normal flips), new/removed tris.
import json, struct, sys
from collections import Counter
import numpy as np

def parse_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF'
    off = 12; chunks = []
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        chunks.append((ctype, off + 8, clen)); off = off + 8 + clen
        if off % 4: off += 4 - off % 4
    j = json.loads(data[chunks[0][1]:chunks[0][1] + chunks[0][2]])
    binbuf = data[chunks[1][1]:chunks[1][1] + chunks[1][2]]
    return j, binbuf

CT = {5120: '<i1', 5121: '<u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def read_acc(j, binbuf, ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']])
    n = NC[a['type']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    cnt = a['count']
    stride = bv.get('byteStride', dt.itemsize * n)
    if stride == dt.itemsize * n:
        arr = np.frombuffer(binbuf, dtype=dt, count=cnt * n, offset=start).reshape(cnt, n)
    else:
        arr = np.zeros((cnt, n), dtype=dt)
        for i in range(cnt):
            arr[i] = np.frombuffer(binbuf, dtype=dt, count=n, offset=start + i * stride)
    return arr.astype(np.float64 if a['componentType'] == 5126 else np.int64)

def quat_to_mat(q):
    x, y, z, w = q
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
        [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]])

def local_mat(n):
    if 'matrix' in n:
        return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T
    M = np.eye(4)
    R = quat_to_mat(n.get('rotation', [0, 0, 0, 1]))
    S = np.diag(n.get('scale', [1, 1, 1]))
    M[:3, :3] = R @ S
    M[:3, 3] = n.get('translation', [0, 0, 0])
    return M

def node_tris(j, binbuf):
    nodes = j['nodes']; meshes = j['meshes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    out = {}
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        M = np.eye(4); cur = i
        while True:
            M = local_mat(nodes[cur]) @ M
            if cur not in parent: break
            cur = parent[cur]
        path = n['name']
        me = meshes[n['mesh']]
        tris = []
        for p in me['primitives']:
            pos = read_acc(j, binbuf, p['attributes']['POSITION'])
            idx = read_acc(j, binbuf, p['indices']).ravel().astype(np.int64).reshape(-1, 3)
            w = pos @ M[:3, :3].T + M[:3, 3]
            for t in idx:
                tris.append(tuple(tuple(round(float(x), 5) for x in w[k]) for k in t))
        out[path] = tris
    return out

def canon_cycle(a, b, c):
    seq = (a, b, c)
    return min(seq, (b, c, a), (c, a, b))

def main(pin, pout):
    ja, ba = parse_glb(pin); jb, bb = parse_glb(pout)
    ta = node_tris(ja, ba); tb = node_tris(jb, bb)
    print('nodes in', len(ta), 'out', len(tb), 'same names', set(ta) == set(tb))
    tot_same = tot_rev = tot_new = tot_gone = 0
    for name in sorted(ta):
        A = [canon_cycle(*t) for t in ta[name]]
        B = [canon_cycle(*t) for t in tb[name]]
        Arev = [canon_cycle(t[0], t[2], t[1]) for t in ta[name]]
        ca = Counter(A); cb = Counter(B)
        same = sum((ca & cb).values())
        remain_cb = cb - (ca & cb)
        crev = Counter(Arev)
        rev = sum((crev & remain_cb).values())
        gone = len(A) - same - rev
        new = len(B) - same - rev
        tot_same += same; tot_rev += rev; tot_new += new; tot_gone += gone
        if not (same == len(A) == len(B) and rev == 0):
            print('%-16s tris %5d -> %5d | same %5d reversed %5d new %5d gone %5d' % (name, len(A), len(B), same, rev, new, gone))
    print('TOTAL same %d reversed %d new %d gone %d' % (tot_same, tot_rev, tot_new, tot_gone))

main(sys.argv[1], sys.argv[2])
