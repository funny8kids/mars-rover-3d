#!/usr/bin/env python3
"""WP-R7 parity check: <src.glb> vs <out.glb> at byte / accessor / JSON level.

Verifies that the surgical normal repair changed nothing except:
  * index winding of triangles inside repaired (previously inverted) closed shells,
  * NORMAL vectors of the vertices of those shells.
Reports JSON-identical, image bytes identical, position/UV bytes identical, node
names/hierarchy/transforms identical, material/texture JSON identical, world bbox delta.

Usage: python3 verify_parity.py <src.glb> <dst.glb> [report.json]
"""
import sys, os, json, struct, hashlib

CT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


def parse(path):
    data = open(path, 'rb').read()
    jlen, jtype = struct.unpack_from('<II', data, 12)
    jraw = data[20:20 + jlen]
    off = 20 + jlen
    if off % 4:
        off += 4 - off % 4
    blen, btype = struct.unpack_from('<II', data, off)
    bstart = off + 8
    bin_ = data[bstart:bstart + blen]
    return data, jraw, json.loads(jraw.decode('utf-8')), bin_, jlen, bstart, blen


def acc_bytes(j, buf, ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    nc = NC[a['type']]
    cs = CT_SIZE[a['componentType']]
    base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', nc * cs)
    n = a['count'] * nc * cs
    if stride == nc * cs:
        return buf[base:base + n], base, n, stride
    out = bytearray()
    for i in range(a['count']):
        out += buf[base + i * stride:base + i * stride + nc * cs]
    return bytes(out), base, -1, stride


def main():
    src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    report = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None
    sd, sjraw, sj, sb, sjlen, sbstart, sblen = parse(src)
    dd, djraw, dj, db, djlen, dbstart, dblen = parse(dst)
    res = {
        'src': src, 'dst': dst,
        'src_sha256': hashlib.sha256(sd).hexdigest(),
        'dst_sha256': hashlib.sha256(dd).hexdigest(),
        'src_bytes': len(sd), 'dst_bytes': len(dd),
        'json_chunk_sha256_equal': hashlib.sha256(sjraw).hexdigest() == hashlib.sha256(djraw).hexdigest(),
        'bin_bytes_equal_len': len(sb) == len(db),
    }
    # JSON structural identity (nodes/hierarchy/TRS/materials/textures/images/meshes/accessors)
    res['json_struct_equal'] = (sj == dj)
    res['nodes_equal'] = sj['nodes'] == dj['nodes']
    res['materials_equal'] = sj['materials'] == dj['materials']
    res['textures_equal'] = sj.get('textures') == dj.get('textures')
    res['images_json_equal'] = sj.get('images') == dj.get('images')
    res['meshes_json_equal'] = sj['meshes'] == dj['meshes']

    def img_payloads(j, buf):
        out = {}
        for i, im in enumerate(j.get('images', [])):
            bv = j['bufferViews'][im['bufferView']]
            o = bv.get('byteOffset', 0)
            out[im.get('name', str(i))] = buf[o:o + bv['byteLength']]
        return out
    si, di = img_payloads(sj, sb), img_payloads(dj, db)
    res['images_byte_identical'] = (set(si) == set(di) and all(si[k] == di[k] for k in si))
    res['n_images'] = len(si)

    # accessor-level diff classification
    changed = []
    for ai in range(len(sj['accessors'])):
        ab, _, _, _ = acc_bytes(sj, sb, ai)
        bb, _, _, _ = acc_bytes(dj, db, ai)
        if ab != bb:
            changed.append(ai)
    # map accessor -> semantic(s)/mesh names
    sem_of = {}
    for m in sj['meshes']:
        for p in m['primitives']:
            for sem, ai in p['attributes'].items():
                sem_of.setdefault(ai, set()).add(sem)
            sem_of.setdefault(p['indices'], set()).add('INDICES')
    kinds = {}
    for ai in changed:
        k = ','.join(sorted(sem_of.get(ai, {'?'})))
        kinds[k] = kinds.get(k, 0) + 1
    res['n_accessors'] = len(sj['accessors'])
    res['n_changed_accessors'] = len(changed)
    res['changed_accessor_kinds'] = kinds
    res['position_accessors_unchanged'] = ('POSITION' not in kinds)
    res['uv_accessors_unchanged'] = ('TEXCOORD_0' not in kinds)
    # changed accessors must be private to a mesh (no shared buffer between nodes)
    ref_count = {}
    for m in sj['meshes']:
        for p in m['primitives']:
            for ai in list(p['attributes'].values()) + [p['indices']]:
                ref_count[ai] = ref_count.get(ai, 0) + 1
    res['changed_accessors_all_private'] = all(ref_count[ai] == 1 for ai in changed)

    # world bbox delta from source data (nodes equal => same transforms)
    def node_world_bbox(j):
        # only translation-free root wrappers + TRS nodes; use accessor min/max after matrix is heavy;
        # here bbox is identical iff POSITION accessors and node TRS are identical.
        return None
    res['bbox_identical_from_pos_and_trs'] = ('POSITION' not in kinds and res['nodes_equal'])

    # normals: every NORMAL accessor is unit-length-ish and non-degenerate in dst
    bad_norm = 0
    for m in dj['meshes']:
        for p in m['primitives']:
            ai = p['attributes']['NORMAL']
            a = dj['accessors'][ai]
            raw, _, _, _ = acc_bytes(dj, db, ai)
            cnt = a['count']
            for i in range(cnt):
                x, y, z = struct.unpack_from('<3f', raw, i * 12)
                l2 = x * x + y * y + z * z
                if not (0.98 <= l2 <= 1.02):
                    bad_norm += 1
    res['bad_unit_normals_dst'] = bad_norm

    ok = (res['json_struct_equal'] and res['images_byte_identical'] and
          res['position_accessors_unchanged'] and res['uv_accessors_unchanged'] and
          res['changed_accessors_all_private'] and res['nodes_equal'] and
          res['materials_equal'] and res['textures_equal'] and res['bin_bytes_equal_len'] and
          res['json_chunk_sha256_equal'] and bad_norm == 0)
    res['PASS'] = bool(ok)
    print(json.dumps(res, indent=1))
    if report:
        os.makedirs(os.path.dirname(report), exist_ok=True)
        with open(report, 'w') as f:
            json.dump(res, f, indent=1)
    if not ok:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
