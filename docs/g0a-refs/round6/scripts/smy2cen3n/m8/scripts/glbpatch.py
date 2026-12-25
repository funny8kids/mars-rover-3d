"""Minimal in-place GLB accessor patcher (surgical, byte-preserving outside patched ranges).
Only supports tightly packed, non-interleaved accessors (as in the two target GLBs).
Everything except the explicitly overwritten accessor bytes stays identical to the input."""
import json, struct
import numpy as np

CT_DTYPE = {5120: '<i1', 5121: '<u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        raw = open(path, 'rb').read()
        self.path = path
        self.len = len(raw)
        magic, ver, length = struct.unpack_from('<4sII', raw, 0)
        assert magic == b'glTF' and ver == 2 and length == len(raw), 'bad GLB header'
        off = 12
        chunks = []
        while off + 8 <= len(raw):
            clen, ctype = struct.unpack_from('<II', raw, off)
            start = off + 8
            chunks.append((ctype, start, clen))
            off = start + clen
            if off % 4:
                off += 4 - off % 4
        assert len(chunks) == 2 and chunks[0][0] == 0x4E4F534A and chunks[1][0] == 0x004E4942, 'unexpected chunks'
        self.json_start, self.json_len = chunks[0][1], chunks[0][2]
        self.bin_start, self.bin_len = chunks[1][1], chunks[1][2]
        self.j = json.loads(raw[self.json_start:self.json_start + self.json_len].decode('utf-8'))
        self.data = bytearray(raw)  # whole file; patch only inside BIN chunk

    def refresh_position_minmax(self, node_names=None):
        """Recompute accessor min/max for POSITION accessors of the given nodes (or all nodes).
        Required because glTF validators cross-check declared POSITION bounds against the buffer."""
        accs = set()
        names = None if node_names is None else set(node_names)
        for ni, nd in enumerate(self.j['nodes']):
            if 'mesh' not in nd:
                continue
            if names is not None and nd.get('name') not in names:
                continue
            for p in self.j['meshes'][nd['mesh']]['primitives']:
                if 'POSITION' in p.get('attributes', {}):
                    accs.add(p['attributes']['POSITION'])
        for ai in sorted(accs):
            pos = self.read_acc(ai)
            acc = self.j['accessors'][ai]
            acc['min'] = [float(v) for v in pos.min(axis=0)]
            acc['max'] = [float(v) for v in pos.max(axis=0)]
        return sorted(accs)

    def save(self, path):
        """Re-serialize the GLB: JSON chunk (compact, 4-byte padded) + untouched BIN bytes."""
        jb = json.dumps(self.j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        jb += b' ' * ((4 - len(jb) % 4) % 4)
        bin_data = bytes(self.data[self.bin_start:self.bin_start + self.bin_len])
        assert len(bin_data) % 4 == 0
        total = 12 + 8 + len(jb) + 8 + len(bin_data)
        out = bytearray()
        out += struct.pack('<4sII', b'glTF', 2, total)
        out += struct.pack('<II', len(jb), 0x4E4F534A)
        out += jb
        out += struct.pack('<II', len(bin_data), 0x004E4942)
        out += bin_data
        with open(path, 'wb') as f:
            f.write(out)

    # ---- accessors ----
    def acc_abs(self, ai, for_write=False):
        acc = self.j['accessors'][ai]
        assert 'bufferView' in acc and 'sparse' not in acc, 'sparse/unsupported accessor %d' % ai
        bv = self.j['bufferViews'][acc['bufferView']]
        assert bv.get('byteStride') in (None, 0), 'interleaved accessor %d' % ai
        dt = np.dtype(CT_DTYPE[acc['componentType']])
        nc = NC[acc['type']]
        n = acc['count']
        off = self.bin_start + bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
        assert acc.get('byteOffset', 0) == 0, 'byteOffset in accessor %d' % ai
        span = n * nc * dt.itemsize
        assert acc.get('byteOffset', 0) + span <= bv['byteLength'], 'accessor overruns bufferView'
        return off, n, nc, dt

    def read_acc(self, ai):
        off, n, nc, dt = self.acc_abs(ai)
        return np.frombuffer(bytes(self.data[off:off + n * nc * dt.itemsize]), dtype=dt).reshape(n, nc).copy()

    def write_acc(self, ai, arr):
        off, n, nc, dt = self.acc_abs(ai, True)
        arr = np.ascontiguousarray(arr, dtype=dt)
        assert arr.shape == (n, nc), (ai, arr.shape, (n, nc))
        self.data[off:off + arr.nbytes] = arr.tobytes()

    # ---- nodes ----
    def nodes_by_name(self, name):
        return [i for i, nd in enumerate(self.j['nodes']) if nd.get('name') == name]

    def node_by_name(self, name):
        ids = self.nodes_by_name(name)
        assert len(ids) == 1, 'node %s ids=%s' % (name, ids)
        return ids[0]

    def world_matrices(self):
        nodes = self.j['nodes']
        W = {}

        def trs(nd):
            if 'matrix' in nd:
                return np.array(nd['matrix'], dtype=np.float64).reshape(4, 4).T
            t = np.array(nd.get('translation', [0, 0, 0]), dtype=np.float64)
            q = np.array(nd.get('rotation', [0, 0, 0, 1]), dtype=np.float64)
            s = np.array(nd.get('scale', [1, 1, 1]), dtype=np.float64)
            x, y, z, w = q
            R = np.array([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            M = np.eye(4)
            M[:3, :3] = R @ np.diag(s)
            M[:3, 3] = t
            return M

        def walk(i, parent):
            W[i] = parent @ trs(nodes[i])
            for c in nodes[i].get('children', []):
                walk(c, W[i])

        scene = self.j['scenes'][self.j.get('scene', 0)]
        for r in scene['nodes']:
            walk(r, np.eye(4))
        assert len(W) == len(nodes), 'unreachable nodes'
        return W

    def prims_of_node(self, ni):
        nd = self.j['nodes'][ni]
        assert 'mesh' in nd
        m = self.j['meshes'][nd['mesh']]
        return m['primitives']

    def local_delta(self, ni, delta_world):
        """Linear part inverse: convert a world-space translation vector into the node's local frame."""
        W = self.world_matrices()[ni]
        L = W[:3, :3]
        return np.linalg.solve(L, np.asarray(delta_world, dtype=np.float64))

    def translate_node(self, name, delta_world_gltf):
        ni = self.node_by_name(name)
        dl = self.local_delta(ni, delta_world_gltf)
        for p in self.prims_of_node(ni):
            ai = p['attributes']['POSITION']
            pos = self.read_acc(ai).astype(np.float64)
            pos += dl[None, :]
            self.write_acc(ai, pos.astype(np.float32))
        return ni, dl

    def flip_prim(self, name, seen=None):
        """Reverse triangle winding of the node's primitive and negate its stored normals.
        Index/normal accessors shared between nodes are only modified once (tracked in `seen`)."""
        ni = self.node_by_name(name)
        if seen is None:
            seen = set()
        for p in self.prims_of_node(ni):
            ia = p.get('indices')
            assert ia is not None
            key = ('idx', ia)
            if key not in seen:
                idx = self.read_acc(ia)
                assert idx.shape[1] == 1 and idx.shape[0] % 3 == 0
                t = idx.reshape(-1, 3).copy()
                t[:, [1, 2]] = t[:, [2, 1]]
                self.write_acc(ia, t.reshape(-1, 1))
                seen.add(key)
            na = p['attributes'].get('NORMAL')
            if na is not None:
                key = ('nrm', na)
                if key not in seen:
                    nrm = self.read_acc(na).astype(np.float64)
                    self.write_acc(na, (-nrm).astype(np.float32))
                    seen.add(key)
        return ni
