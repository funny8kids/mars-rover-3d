# Pure-python GLB topology analysis (no Blender): index-connected vs welded components,
# signed volumes per component, vertex sharing, accessor layout summary.
# usage: python3 glb_analyze.py <glb> [out.json]
import json, struct, sys, math
import numpy as np

def parse_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF'
    off = 12; chunks = []
    while off < length:
        clen, ctype = struct.unpack_from('<II', data, off)
        chunks.append((ctype, data[off+8:off+8+clen]))
        off += 8 + clen
    j = json.loads(chunks[0][1].decode('utf-8'))
    binbuf = chunks[1][1] if len(chunks) > 1 else b''
    return j, binbuf

COMP_DTYPE = {5120:'<i1',5121:'<u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
NCOMP = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}

def read_accessor(j, binbuf, idx):
    a = j['accessors'][idx]
    ct = a['componentType']; nc = NCOMP[a['type']]; n = a['count']
    dt = np.dtype(COMP_DTYPE[ct])
    bv = j['bufferViews'][a['bufferView']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    elem = dt.itemsize * nc
    stride = bv.get('byteStride') or elem
    if stride == elem:
        arr = np.frombuffer(binbuf, dtype=dt, count=n*nc, offset=start).reshape(n, nc)
    else:
        arr = np.empty((n, nc), dtype=dt)
        for i in range(n):
            arr[i] = np.frombuffer(binbuf, dtype=dt, count=nc, offset=start + i*stride)
    return arr.astype(np.float64)

def quat_mat(q):
    x,y,z,w = q
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]], dtype=np.float64)

def local_mat(n):
    t = np.array(n.get('translation', [0,0,0]), dtype=np.float64)
    r = n.get('rotation', [0,0,0,1])
    s = np.array(n.get('scale', [1,1,1]), dtype=np.float64)
    M = np.eye(4); M[:3,:3] = quat_mat(r) @ np.diag(s); M[:3,3] = t
    return M

def world_mats(j):
    nodes = j['nodes']
    scenes = j['scenes']; roots = scenes[j.get('scene',0)]['nodes']
    out = {}
    stack = [(r, np.eye(4)) for r in roots]
    while stack:
        i, PM = stack.pop()
        if i in out: continue
        M = PM @ local_mat(nodes[i])
        out[i] = M
        for c in nodes[i].get('children', []):
            stack.append((c, M))
    return out

def comps_by_edges(nv, tris, weld=None):
    # tris: (T,3) int; if weld given (array mapping vertex->welded id)
    if weld is None:
        v = tris.reshape(-1)
    else:
        v = weld[tris.reshape(-1)]
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        r = x
        while parent[r] != r: r = parent[r]
        while parent[x] != r:
            parent[x], x = r, parent[x]
        return r
    for t in range(tris.shape[0]):
        a = find(int(v[t*3])); b = find(int(v[t*3+1])); c = find(int(v[t*3+2]))
        if a != b: parent[a] = b
        b = find(b); c = find(c)
        if b != c: parent[b] = c
    groups = {}
    for t in range(tris.shape[0]):
        r = find(int(v[t*3]))
        groups.setdefault(r, []).append(t)
    return list(groups.values())

def main(path, outpath=None):
    j, binbuf = parse_glb(path)
    WM = world_mats(j)
    nodes = j['nodes']; meshes = j['meshes']
    node_by_mesh = {}
    for ni, n in enumerate(nodes):
        if 'mesh' in n and ni in WM:
            node_by_mesh.setdefault(n['mesh'], []).append((ni, n.get('name',''), WM[ni]))
    print('file', path, 'nodes', len(nodes), 'meshes', len(meshes), 'materials', len(j.get('materials',[])),
          'images', len(j.get('images',[])), 'accessors', len(j['accessors']), 'bufferViews', len(j['bufferViews']))
    summary = []
    nonmatch = []
    shared_bad = []
    total_inv = 0
    for mi, m in enumerate(meshes):
        for pi, p in enumerate(m.get('primitives', [])):
            pa = p['attributes']
            pos = read_accessor(j, binbuf, pa['POSITION'])
            nrm = read_accessor(j, binbuf, pa['NORMAL']) if 'NORMAL' in pa else None
            idx = read_accessor(j, binbuf, p['indices']).astype(np.int64).ravel() if 'indices' in p else np.arange(len(pos))
            tris = idx.reshape(-1, 3)
            # instance(s)
            insts = node_by_mesh.get(mi, [(None, m.get('name',''), np.eye(4))])
            ni, nname, M = insts[0]
            P = pos @ M[:3,:3].T + M[:3,3]
            # index components
            c_idx = comps_by_edges(len(pos), tris)
            # welded positions (grid 1e-4 and 1.6e-3 to compare)
            def welded(eps):
                q = np.rint(P / eps).astype(np.int64)
                _, inv = np.unique(q, axis=0, return_inverse=True)
                return inv
            w16 = welded(1.6e-3)
            c_w = comps_by_edges(len(pos), tris, weld=w16)
            def vol(tl):
                v = 0.0
                a = P[tris[tl,0]]; b = P[tris[tl,1]]; c = P[tris[tl,2]]
                return float(np.sum(np.einsum('ij,ij->i', a, np.cross(b, c))) / 6.0)
            def is_closed(tl):
                # edges among comp tris: count occurrences per welded edge
                tt = w16[tris[tl]].reshape(-1,3)
                e = np.concatenate([tt[:,[0,1]], tt[:,[1,2]], tt[:,[2,0]]], axis=0)
                e = np.sort(e, axis=1)
                uniq, cnt = np.unique(e, axis=0, return_counts=True)
                return bool(np.all(cnt == 2))
            idx_vols = [(len(t), vol(t), is_closed(t)) for t in c_idx]
            w_vols = [(len(t), vol(t), is_closed(t)) for t in c_w]
            inv_idx = [(t, v) for (n,(t,v,c)) in [(len(x),x) for x in idx_vols] if False]
            n_inv_idx = sum(1 for t,v,c in idx_vols if c and t >= 4 and v < 0)
            n_inv_w = sum(1 for t,v,c in w_vols if c and t >= 4 and v < 0)
            total_inv += n_inv_w
            rec = dict(mesh=mi, prim=pi, mname=m.get('name',''), node=ni, nname=nname,
                       verts=len(pos), tris=len(tris), comps_idx=len(c_idx), comps_w=len(c_w),
                       inv_idx=n_inv_idx, inv_w=n_inv_w, inv_vols=[round(v,4) for t,v,c in w_vols if c and t>=4 and v<0])
            summary.append(rec)
            if n_inv_idx != n_inv_w or len(c_idx) != len(c_w):
                nonmatch.append(rec)
            # shared vertices between inverted and non-inverted welded comps
            if n_inv_w > 0:
                inv_tris = np.zeros(len(tris), dtype=bool)
                for tl in c_w:
                    t, v, c = len(tl), vol(tl), is_closed(tl)
                    if c and t >= 4 and v < 0:
                        inv_tris[tl] = True
                v_inv = set(tris[inv_tris].ravel().tolist())
                v_non = set(tris[~inv_tris].ravel().tolist())
                shared = v_inv & v_non
                if shared:
                    shared_bad.append((m.get('name',''), len(shared)))
    print('total inverted (welded, closed>=4):', total_inv)
    print('prims:', len(summary), 'nonmatch idx-vs-weld:', len(nonmatch))
    for r in nonmatch[:40]: print('  NONMATCH', r)
    print('prims with shared verts between inv and non-inv:', shared_bad)
    for r in summary:
        if r['inv_w']:
            print('INV %-22s prim%d verts=%d tris=%d comps_w=%d inv=%d vols=%s' % (
                r['mname'], r['prim'], r['verts'], r['tris'], r['comps_w'], r['inv_w'], r['inv_vols'][:6]))
    if outpath:
        json.dump(dict(summary=summary, total_inv=total_inv), open(outpath,'w'), indent=1)

main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
