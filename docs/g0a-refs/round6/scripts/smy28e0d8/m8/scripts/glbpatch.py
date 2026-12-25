"""GLB geometry patcher (pure python; imported from Blender scripts).
Keeps nodes / materials / textures / extensions untouched; replaces mesh primitives
for the meshes you modify and compacts the binary buffer.
"""
import json, struct
import numpy as np

CINV = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])  # Blender(x,y,z) -> glTF(x,z,-y)
C = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])     # glTF -> Blender

CTYPE = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def read_glb(path):
    d = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', d[:12])
    assert magic == 0x46546C67, 'not glb'
    jlen, jtype = struct.unpack('<II', d[12:20])
    assert jtype == 0x4E4F534A
    j = json.loads(d[20:20 + jlen])
    boff = 20 + jlen
    blen, btype = struct.unpack('<II', d[boff:boff + 8])
    assert btype == 0x004E4942
    binb = bytearray(d[boff + 8: boff + 8 + blen])
    return j, binb

def write_glb(path, j, binb):
    j = dict(j)
    binb = bytes(binb)
    while len(binb) % 4: binb += b'\x00'
    j['buffers'] = [dict(byteLength=len(binb))]
    js = json.dumps(j, separators=(',', ':'), ensure_ascii=False, sort_keys=True).encode('utf-8')
    while len(js) % 4: js += b' '
    total = 12 + 8 + len(js) + 8 + len(binb)
    out = bytearray()
    out += struct.pack('<III', 0x46546C67, 2, total)
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(binb), 0x004E4942) + binb
    open(path, 'wb').write(bytes(out))

def accessor_array(j, binb, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    fmt, sz = CTYPE[a['componentType']]; nc = NCOMP[a['type']]
    dt = np.dtype('<' + fmt)
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride')
    if stride and stride != nc * sz:
        raw = np.frombuffer(bytes(binb), dtype=np.uint8, count=stride * a['count'], offset=off).reshape(a['count'], stride)
        raw = np.ascontiguousarray(raw[:, :nc * sz]).view(dt).reshape(a['count'], nc)
    else:
        raw = np.frombuffer(bytes(binb), dtype=dt, count=a['count'] * nc, offset=off).reshape(a['count'], nc)
    return raw

def compact(j, binb):
    """Drop unreferenced accessors/bufferViews and rebuild the bin buffer."""
    used_acc = set()
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            for v in p.get('attributes', {}).values(): used_acc.add(v)
            if 'indices' in p: used_acc.add(p['indices'])
            for t in p.get('targets', []):
                for v in t.values(): used_acc.add(v)
    # accessors referenced from elsewhere? none in our assets
    accs = j.get('accessors', [])
    used_bv = set()
    for im in j.get('images', []):
        if 'bufferView' in im: used_bv.add(im['bufferView'])
    for ai in used_acc:
        if 'bufferView' in accs[ai]: used_bv.add(accs[ai]['bufferView'])
    bvs = j.get('bufferViews', [])
    new_bin = bytearray()
    bv_map = {}
    for i, bv in enumerate(bvs):
        if i not in used_bv: continue
        off = bv.get('byteOffset', 0); ln = bv['byteLength']
        while len(new_bin) % 4: new_bin += b'\x00'
        nb = dict(bv); nb['byteOffset'] = len(new_bin)
        new_bin += bytes(binb[off:off + ln])
        bv_map[i] = len([1 for k in bv_map])  # placeholder
        bv_map[i] = None
    # rebuild properly
    new_bin = bytearray(); new_bvs = []; bv_map = {}
    for i, bv in enumerate(bvs):
        if i not in used_bv: continue
        off = bv.get('byteOffset', 0); ln = bv['byteLength']
        while len(new_bin) % 4: new_bin += b'\x00'
        nb = dict(bv); nb['byteOffset'] = len(new_bin)
        new_bin += bytes(binb[off:off + ln])
        bv_map[i] = len(new_bvs); new_bvs.append(nb)
    acc_map = {}; new_accs = []
    for i, a in enumerate(accs):
        if i not in used_acc: continue
        na = dict(a)
        if 'bufferView' in na: na['bufferView'] = bv_map[na['bufferView']]
        acc_map[i] = len(new_accs); new_accs.append(na)
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            p['attributes'] = {k: acc_map[v] for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = acc_map[p['indices']]
    for im in j.get('images', []):
        if 'bufferView' in im: im['bufferView'] = bv_map[im['bufferView']]
    j['accessors'] = new_accs; j['bufferViews'] = new_bvs
    j['buffers'] = [dict(byteLength=len(new_bin))]
    return j, new_bin

def append_prim(j, binb, mat_name, pos, nrm, uv, idx):
    """Append accessors for one primitive; returns primitive dict."""
    mats = [m.get('name', '') for m in j.get('materials', [])]
    mi = mats.index(mat_name)
    bvs = j['bufferViews']; accs = j['accessors']
    def add(arr, ctype, atype, target=None, minmax=False):
        nonlocal binb
        arr = np.ascontiguousarray(arr)
        while len(binb) % 4: binb += b'\x00'
        off = len(binb)
        raw = arr.tobytes()
        binb.extend(raw)
        bv = dict(buffer=0, byteOffset=off, byteLength=len(raw))
        if target: bv['target'] = target
        bvs.append(bv)
        a = dict(bufferView=len(bvs) - 1, componentType=ctype, count=int(arr.shape[0]), type=atype)
        if minmax:
            a['min'] = [float(x) for x in arr.min(axis=0)]
            a['max'] = [float(x) for x in arr.max(axis=0)]
        accs.append(a)
        return len(accs) - 1
    attrs = {}
    attrs['POSITION'] = add(pos.astype('<f4'), 5126, 'VEC3', 34962, minmax=True)
    attrs['NORMAL'] = add(nrm.astype('<f4'), 5126, 'VEC3', 34962)
    if uv is not None:
        attrs['TEXCOORD_0'] = add(uv.astype('<f4'), 5126, 'VEC2', 34962)
    use32 = len(pos) > 65535
    idxs = add(idx.astype('<u4' if use32 else '<u2').reshape(-1, 1), 5125 if use32 else 5123, 'SCALAR', 34963)
    p = dict(attributes=attrs, indices=idxs, material=mi, mode=4)
    return p

def set_mesh_prims(j, binb, mesh_index, prims):
    """prims: list of dict(mat=..., pos=..., nrm=..., uv=..., idx=...) in gltf-local coords."""
    out = []
    for p in prims:
        out.append(append_prim(j, binb, p['mat'], p['pos'], p['nrm'], p.get('uv'), p['idx']))
    j['meshes'][mesh_index]['primitives'] = out
    return j, binb

def node_world_matrices(j):
    """Blender-frame matrices for every node (4x4) from glTF nodes."""
    nodes = j['nodes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent[c] = i
    def local(n):
        if 'matrix' in n:
            M = np.array(n['matrix'], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get('rotation', [0, 0, 0, 1])
            R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                          [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                          [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]], float)
            S = np.diag(n.get('scale', [1, 1, 1])).astype(float)
            M = np.eye(4); M[:3, :3] = R @ S; M[:3, 3] = n.get('translation', [0, 0, 0])
        return M
    C4 = np.eye(4); C4[:3, :3] = C
    raw = {}
    def wg(i):
        if i in raw: return raw[i]
        M = local(nodes[i])
        if i in parent: M = wg(parent[i]) @ M
        raw[i] = M
        return M
    out = {}
    for i in range(len(nodes)):
        W = wg(i)
        out[i] = C4 @ W @ C4.T
    return out
