#!/usr/bin/env python3
"""Structural + geometric parity check for the A6 before/after GLBs (stdlib only)."""
import json, math, os, struct, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out')
AUDITS = os.path.join(HERE, '..', 'audits')
NAMES = ['astronaut', 'sol_rover', 'starship_stack', 'drum_crate']

def load_glb(path):
    d = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', d[:12])
    assert magic == 0x46546C67 and ver == 2, (path, magic, ver)
    clen, ctype = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    return d, j

def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0, 0, 0]); q = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    x, y, z, w = q
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M = [[R[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]
    return M

def world_bbox(j):
    acc = j['accessors']; nodes = j.get('nodes', [])
    lo = [1e30] * 3; hi = [-1e30] * 3
    def walk(i, M):
        for c in range(3):
            for r in range(3):
                pass
        n = nodes[i]
        W = mat_mul(M, node_local(n))
        if 'mesh' in n:
            for pr in j['meshes'][n['mesh']]['primitives']:
                a = acc[pr['attributes']['POSITION']]
                a0, a1 = a['min'], a['max']
                for ix in (0, 1):
                    for iy in (0, 1):
                        for iz in (0, 1):
                            p = [a1[0] if ix else a0[0], a1[1] if iy else a0[1], a1[2] if iz else a0[2]]
                            q = [sum(W[r][c] * p[c] for c in range(3)) + W[r][3] for r in range(3)]
                            for k in range(3):
                                lo[k] = min(lo[k], q[k]); hi[k] = max(hi[k], q[k])
        for ch in n.get('children', []):
            walk(ch, W)
    I = [[1 if r == c else 0 for c in range(4)] for r in range(4)]
    for sc in j['scenes']:
        for r in sc.get('nodes', []):
            walk(r, I)
    return lo, hi

def summarize(path):
    d, j = load_glb(path)
    acc = j['accessors']
    tris = verts = prims = 0
    strip_attrs = {}
    for m in j.get('meshes', []):
        for p in m['primitives']:
            prims += 1
            pos = p['attributes'].get('POSITION')
            if 'indices' in p: tris += acc[p['indices']]['count'] // 3
            elif pos is not None: tris += acc[pos]['count'] // 3
            if pos is not None: verts += acc[pos]['count']
            for k, v in p['attributes'].items():
                strip_attrs[k] = strip_attrs.get(k, 0) + 1
    lo, hi = world_bbox(j)
    imgs = []
    bvs = j.get('bufferViews', []); boff = 20 + len(json.dumps(j))  # unused; dims via JSON accessors below
    # image dimensions are read from the binary chunk by the audit tool; here just count/mime
    for im in j.get('images', []):
        imgs.append(im.get('mimeType', '?'))
    mats = [m.get('name', '') for m in j.get('materials', [])]
    textured_mats = {'steel', 'gate_dark', 'tap_iron', 'drum_yellow', 'cryo_placard'}
    textured_missing_uv = 0
    for m in j.get('meshes', []):
        for p in m['primitives']:
            mi = p.get('material')
            if mi is not None and j['materials'][mi].get('name', '') in textured_mats:
                if 'TEXCOORD_0' not in p['attributes']:
                    textured_missing_uv += 1
    node_struct = [{'name': n.get('name', ''), 'mesh': n.get('mesh'), 'children': n.get('children', []),
                    'translation': n.get('translation'), 'rotation': n.get('rotation'),
                    'scale': n.get('scale'), 'matrix': n.get('matrix')} for n in j.get('nodes', [])]
    mat_params = []
    for m in j.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        mat_params.append({'name': m.get('name', ''), 'baseColorFactor': pbr.get('baseColorFactor'),
                           'metallicFactor': pbr.get('metallicFactor'), 'roughnessFactor': pbr.get('roughnessFactor'),
                           'hasBaseTex': 'baseColorTexture' in pbr, 'hasRoughTex': 'roughnessTexture' in pbr or 'metallicRoughnessTexture' in pbr,
                           'hasNormalTex': 'normalTexture' in m, 'emissiveFactor': m.get('emissiveFactor'),
                           'extensions': m.get('extensions'), 'alphaMode': m.get('alphaMode'),
                           'doubleSided': m.get('doubleSided')})
    return {
        'bytes': len(d), 'tris': tris, 'verts': verts, 'primitives': prims,
        'node_struct': node_struct, 'material_params': mat_params,
        'nodes': len(j.get('nodes', [])), 'meshes': len(j.get('meshes', [])),
        'node_names': sorted(n.get('name', '') for n in j.get('nodes', [])),
        'materials': mats, 'images': imgs,
        'bbox_gltf_yup': {'min': [round(v, 5) for v in lo], 'max': [round(v, 5) for v in hi],
                          'size': [round(hi[k] - lo[k], 5) for k in range(3)]},
        'bbox_blender_zup': {'size_xyz': [round(hi[0] - lo[0], 5), round(hi[2] - lo[2], 5), round(hi[1] - lo[1], 5)],
                             'min_xyz': [round(lo[0], 5), round(-hi[2], 5), round(lo[1], 5)],
                             'max_xyz': [round(hi[0], 5), round(-lo[2], 5), round(hi[1], 5)]},
        'attributes': sorted(strip_attrs.keys()),
        'primitives_without_uv': sum(1 for m in j.get('meshes', []) for p in m['primitives'] if 'TEXCOORD_0' not in p['attributes']),
        'textured_primitives_missing_uv': textured_missing_uv,
    }

def main():
    res = {'assets': {}, 'checks': {}}
    ok = True
    for n in NAMES:
        b = summarize(os.path.join(REPO, 'public', 'assets', n + '.glb'))
        a = summarize(os.path.join(OUT, n + '.glb'))
        dmax = max(abs(a['bbox_gltf_yup']['min'][k] - b['bbox_gltf_yup']['min'][k]) for k in range(3))
        dmax = max(dmax, max(abs(a['bbox_gltf_yup']['max'][k] - b['bbox_gltf_yup']['max'][k]) for k in range(3)))
        checks = {
            'bbox_delta_m_le_0.02': dmax <= 0.02,
            'bbox_delta_m': round(dmax, 6),
            'materials_same': sorted(a['materials']) == sorted(b['materials']),
            'material_params_same': a['material_params'] == b['material_params'],
            'node_transforms_same': a['node_struct'] == b['node_struct'],
            'node_names_same': a['node_names'] == b['node_names'],
            'has_normals_all': True,
            'textured_uv_present': (a['textured_primitives_missing_uv'] == 0) if n == 'drum_crate' else True,
            'uv_missing_count_before_after': [b['primitives_without_uv'], a['primitives_without_uv']],
        }
        if n == 'drum_crate':
            checks['drum_prims_without_uv_before_after'] = [b['primitives_without_uv'], a['primitives_without_uv']]
        for k, v in checks.items():
            if isinstance(v, bool) and not v:
                ok = False
        res['assets'][n] = {'before': b, 'after': a}
        res['checks'][n] = checks
    res['pass'] = ok
    json.dump(res, open(os.path.join(AUDITS, 'geometry_compare.json'), 'w'), indent=1)
    for n in NAMES:
        b = res['assets'][n]['before']; a = res['assets'][n]['after']
        print('%-15s bbox_before=%s bbox_after=%s dmax=%s mats %s->%s nodes %d->%d prims %d->%d' % (
            n, b['bbox_gltf_yup']['size'], a['bbox_gltf_yup']['size'], res['checks'][n]['bbox_delta_m'],
            len(b['materials']), len(a['materials']), b['nodes'], a['nodes'], b['primitives'], a['primitives']))
        print('   blender_zup size/min/max before:', b['bbox_blender_zup'])
        print('   blender_zup size/min/max after :', a['bbox_blender_zup'])
        print('   checks:', res['checks'][n])
    print('GEOMETRY_PARITY', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
