"""Minimal deterministic GLB in-place geometry patcher (float32 POSITION edits).

Used by build_olm.py / build_reactor_tap.py (run through headless Blender).
Preserves the JSON structure, node hierarchy/TRS, materials, textures, UVs,
normals, indices and buffer layout byte-for-byte apart from the POSITION
values that are explicitly edited and the affected accessor min/max fields.
"""
import json
import struct

import numpy as np

COMP_DTYPE = {5120: '<i1', 5121: '<u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        self.path = path
        self.raw = open(path, 'rb').read()
        magic, ver, total = struct.unpack_from('<4sII', self.raw, 0)
        assert magic == b'glTF' and ver == 2 and total == len(self.raw), 'bad GLB header'
        off = 12
        chunks = []
        while off < len(self.raw):
            ln, ty = struct.unpack_from('<II', self.raw, off)
            start = off + 8
            chunks.append((ty, start, ln))
            off = start + ln
            if off % 4:
                off += 4 - (off % 4)
        assert chunks[0][0] == 0x4E4F534A, 'first chunk not JSON'
        _, js, jl = chunks[0]
        self.json_text_in = self.raw[js:js + jl]
        self.j = json.loads(self.json_text_in.decode('utf-8'))
        self.bin = bytearray()
        self.bin_prefix = b''
        self.bin_trailer = b''
        if len(chunks) > 1:
            assert chunks[1][0] == 0x004E4942, 'second chunk not BIN'
            _, bs, bl = chunks[1]
            self.bin = bytearray(self.raw[bs:bs + bl])
            self.bin_trailer = self.raw[bs + bl:]
        self.j_prefix = self.raw[20:js]
        self._dirty = set()
        self._orig = {}

    # ---- accessor access -------------------------------------------------
    def _acc_info(self, ai):
        a = self.j['accessors'][ai]
        bv = self.j['bufferViews'][a['bufferView']]
        dt = COMP_DTYPE[a['componentType']]
        nc = NCOMP[a['type']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride') or (nc * np.dtype(dt).itemsize)
        return a, bv, dt, nc, off, stride

    def read_acc(self, ai):
        a, bv, dt, nc, off, stride = self._acc_info(ai)
        cnt = a['count']
        if stride == nc * np.dtype(dt).itemsize:
            arr = np.frombuffer(self.bin, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc).astype(np.float64)
        else:
            arr = np.zeros((cnt, nc), dtype=np.float64)
            for i in range(cnt):
                arr[i] = np.frombuffer(self.bin, dtype=dt, count=nc, offset=off + i * stride)
        return arr

    def write_acc(self, ai, arr, is_pos=False):
        a, bv, dt, nc, off, stride = self._acc_info(ai)
        assert stride == nc * np.dtype(dt).itemsize, 'strided accessor not supported'
        flat = np.asarray(arr, dtype=dt).reshape(-1)
        raw = flat.tobytes()
        self.bin[off:off + len(raw)] = raw
        if is_pos:
            self._dirty.add(ai)

    def read_attr(self, name, attr):
        """List of (accessor_index, NxNcomp float64) for each primitive attribute."""
        ns = self.nodes_with_name(name)
        assert len(ns) == 1
        nd = ns[0][1]
        out = []
        for pr in self.j['meshes'][nd['mesh']]['primitives']:
            if attr in pr['attributes']:
                ai = pr['attributes'][attr]
                out.append((ai, self.read_acc(ai)))
        return out

    def write_attr(self, name, attr, arrs, is_pos=False):
        ns = self.nodes_with_name(name)
        assert len(ns) == 1
        nd = ns[0][1]
        prs = self.j['meshes'][nd['mesh']]['primitives']
        ks = [i for i, pr in enumerate(prs) if attr in pr['attributes']]
        assert len(ks) == len(arrs)
        for k, arr in zip(ks, arrs):
            self.write_acc(prs[k]['attributes'][attr], arr, is_pos=is_pos)

    def pos_accessors_of_mesh(self, mi):
        m = self.j['meshes'][mi]
        out = []
        for pr in m['primitives']:
            out.append(pr['attributes']['POSITION'])
        return out

    def nodes_with_name(self, name):
        return [(i, n) for i, n in enumerate(self.j['nodes']) if n.get('name') == name]

    def mesh_positions(self, name):
        """Return list of (accessor_index, Nx3 float64 local positions)."""
        ns = self.nodes_with_name(name)
        assert len(ns) == 1, 'expected exactly one node named %s, got %d' % (name, len(ns))
        ni, nd = ns[0]
        assert 'mesh' in nd, '%s has no mesh' % name
        res = []
        for ai in self.pos_accessors_of_mesh(nd['mesh']):
            res.append((ai, self.read_acc(ai)))
        return res

    def set_mesh_positions(self, name, arrays):
        ns = self.nodes_with_name(name)
        assert len(ns) == 1
        nd = ns[0][1]
        ais = self.pos_accessors_of_mesh(nd['mesh'])
        assert len(ais) == len(arrays)
        for ai, arr in zip(ais, arrays):
            self.write_acc(ai, arr, is_pos=True)

    def quat_to_mat(self, q):
        x, y, z, w = q
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def node_rot(self, nd):
        if 'rotation' in nd:
            return self.quat_to_mat(nd['rotation'])
        if 'matrix' in nd:
            return np.array(nd['matrix'], dtype=float).reshape(4, 4)[:3, :3]
        return np.eye(3)

    # ---- save ------------------------------------------------------------
    def save(self, path):
        # refresh accessor min/max for dirty POSITION accessors
        for ai in sorted(self._dirty):
            a = self.j['accessors'][ai]
            arr = self.read_acc(ai)
            a['min'] = [float(v) for v in arr.min(axis=0)]
            a['max'] = [float(v) for v in arr.max(axis=0)]
        js = json.dumps(self.j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        js += b' ' * ((4 - len(js) % 4) % 4)
        binb = bytes(self.bin)
        if len(self.bin) % 4:
            binb += b'\x00' * (4 - len(binb) % 4)
        total = 12 + 8 + len(js) + 8 + len(binb)
        out = bytearray()
        out += struct.pack('<4sII', b'glTF', 2, total)
        out += struct.pack('<II', len(js), 0x4E4F534A) + js
        out += struct.pack('<II', len(binb), 0x004E4942) + binb
        assert not self.bin_trailer
        with open(path, 'wb') as f:
            f.write(bytes(out))
        return len(out)
