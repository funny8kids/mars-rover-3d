#!/usr/bin/env python3
"""Minimal GLB inspector (stdlib only) — tris / verts / materials / bytes / node names / bbox.

  python3 glb_inspect.py [--json] <file.glb> [more.glb ...]

Prints one line per file plus the node tree (names only). Used by m15 to measure the real
mega_*.glb outputs for the draw/triangle estimate in REPORT.md, and to check the node names
megacity.js addresses (maglev_span, maglev_pylon, maglev_station, billboard_a..c, neon_arch,
light_pylon, airship_a, airship_b). Reads the file, writes nothing.
"""
import json
import struct
import sys
from pathlib import Path

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read_glb(path):
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from('<4sII', data, 0)
    if magic != b'glTF':
        raise SystemExit(f'{path}: not a GLB (magic {magic!r})')
    off = 12
    js, bin_chunk = None, b''
    while off < length:
        clen, ctype = struct.unpack_from('<I4s', data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == b'JSON':
            js = json.loads(chunk.decode('utf-8'))
        elif ctype == b'BIN\x00':
            bin_chunk = chunk
        off += 8 + clen + ((4 - clen % 4) % 4 if clen % 4 else 0)
    return js, bin_chunk, len(data)


def accessor_values(js, binc, idx):
    acc = js['accessors'][idx]
    bv = js['bufferViews'][acc['bufferView']]
    fmt, size = COMP[acc['componentType']]
    n = NCOMP[acc['type']]
    stride = bv.get('byteStride', size * n)
    start = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
    out = []
    for i in range(acc['count']):
        vals = struct.unpack_from('<' + fmt * n, binc, start + i * stride)
        out.append(vals if n > 1 else vals[0])
    return out


def inspect(path):
    js, binc, nbytes = read_glb(path)
    nodes = js.get('nodes', [])
    meshes = js.get('meshes', [])
    mats = js.get('materials', [])
    accs = js.get('accessors', [])
    tris = verts = 0
    prim_mats = set()
    mats_used = []
    for mi, mesh in enumerate(meshes):
        for prim in mesh.get('primitives', []):
            if 'indices' in prim:
                cnt = accs[prim['indices']]['count']
                tris += cnt // 3
            else:
                cnt = accs[prim['attributes']['POSITION']]['count']
                tris += cnt // 3
            verts += accs[prim['attributes']['POSITION']]['count']
            if 'material' in prim:
                mname = mats[prim['material']].get('name', f'mat{prim["material"]}')
                prim_mats.add(mname)
                if mname not in mats_used:
                    mats_used.append(mname)
    # node names + world positions (translation only; enough for kit packing detection)
    names = [n.get('name', '') for n in nodes]
    # bbox over POSITION accessors of all mesh primitives with node transforms ignored is wrong;
    # compute full world bbox using node TRS translations (rotations are rare in exported kits)
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i

    def world_t(i):
        t = [0.0, 0.0, 0.0]
        cur = i
        while cur is not None:
            n = nodes[cur]
            tr = n.get('translation', [0, 0, 0])
            sc = n.get('scale', [1, 1, 1])
            for k in range(3):
                t[k] += tr[k]
            cur = parent.get(cur)
        return t

    # accessor min/max are in mesh-local space; report per-mesh min/max from POSITION accessors
    mn = [float('inf')] * 3
    mx = [float('-inf')] * 3
    minmax_nodes = []
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        w = world_t(i)
        mesh = meshes[n['mesh']]
        nm = n.get('name', f'node{i}')
        lmn = [float('inf')] * 3
        lmx = [float('-inf')] * 3
        for prim in mesh.get('primitives', []):
            a = accs[prim['attributes']['POSITION']]
            if 'min' in a and 'max' in a:
                for k in range(3):
                    lmn[k] = min(lmn[k], a['min'][k])
                    lmx[k] = max(lmx[k], a['max'][k])
        if lmn[0] == float('inf'):
            continue
        for k in range(3):
            mn[k] = min(mn[k], lmn[k] + w[k])
            mx[k] = max(mx[k], lmx[k] + w[k])
        minmax_nodes.append((nm, [round(v, 2) for v in lmn], [round(v, 2) for v in lmx], [round(v, 2) for v in w]))
    images = js.get('images', [])
    textures = js.get('textures', [])
    return {
        'path': str(path), 'bytes': nbytes, 'kb': round(nbytes / 1024, 1), 'tris': tris, 'verts': verts,
        'materials': [m.get('name', '') for m in mats], 'materials_used': mats_used,
        'nodes': names, 'meshes': len(meshes), 'textures': len(textures), 'images': len(images),
        'bbox_min': [round(v, 2) for v in mn], 'bbox_max': [round(v, 2) for v in mx],
        'node_bounds': minmax_nodes, 'extensionsUsed': js.get('extensionsUsed', []),
    }


def main(argv):
    as_json = '--json' in argv
    files = [a for a in argv if not a.startswith('--')]
    rows = []
    for f in files:
        info = inspect(f)
        rows.append(info)
    if as_json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return 0
    for info in rows:
        print(f"{Path(info['path']).name}: {info['tris']} tris, {info['verts']} verts, {info['kb']} KB, "
              f"{len(info['materials'])} mats, {info['textures']} tex, meshes {info['meshes']}")
        print(f"  materials: {', '.join(info['materials'])}")
        print(f"  bbox y [{info['bbox_min'][1]}, {info['bbox_max'][1]}] x [{info['bbox_min'][0]}, {info['bbox_max'][0]}] z [{info['bbox_min'][2]}, {info['bbox_max'][2]}]  (node-translation only)")
        print(f"  nodes({len(info['nodes'])}): {', '.join(n for n in info['nodes'] if n)[:900]}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
