#!/usr/bin/env python3
"""WP-R13 verification: raw GLB parity (nodes/materials/textures/images bytes), world bbox,
tris/verts, C19/C20/C21 recompute for overhead_crane out, feeder basics. Read-only."""
import json, struct, hashlib, sys, os, math
from pathlib import Path
from collections import defaultdict

ROOT = Path('.').resolve()

def parse_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF' and ver == 2 and length == len(data), path
    off = 12; chunks = []
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        chunks.append((ctype, data[off + 8:off + 8 + clen])); off = off + 8 + clen
        if off % 4:
            off += 4 - off % 4
    j = json.loads(chunks[0][1]); b = chunks[1][1] if len(chunks) > 1 else b''
    return j, b

def img_hashes(j, b):
    out = {}
    for i, im in enumerate(j.get('images', [])):
        bv = j['bufferViews'][im['bufferView']]
        o = bv.get('byteOffset', 0); l = bv['byteLength']
        out[i] = (im.get('mimeType'), l, hashlib.sha256(b[o:o + l]).hexdigest())
    return out

def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0, 0, 0])
    x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    s = n.get('scale', [1, 1, 1])
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]

def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def xform(m, p):
    return [sum(m[i][j] * p[j] for j in range(3)) + m[i][3] for i in range(3)]

def world_bbox(j):
    nodes = j.get('nodes', []); acc = j.get('accessors', []); meshes = j.get('meshes', [])
    mn, mx = [1e9] * 3, [-1e9] * 3
    I = [[1 if i == k else 0 for k in range(4)] for i in range(4)]
    def walk(i, P):
        n = nodes[i]; M = mat_mul(P, node_local(n))
        if 'mesh' in n:
            for pr in meshes[n['mesh']].get('primitives', []):
                a = acc[pr['attributes']['POSITION']]
                lo, hi = a.get('min'), a.get('max')
                if not lo or not hi: continue
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            p = xform(M, [cx, cy, cz])
                            for k in range(3):
                                mn[k] = min(mn[k], p[k]); mx[k] = max(mx[k], p[k])
        for c in n.get('children', []): walk(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, I)
    return mn, mx

def read_accessor(j, b, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    ct = a['componentType']; ty = a['type']
    ncomp = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[ty]
    fmt = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[ct]
    size = struct.calcsize(fmt)
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride') or size * ncomp
    out = []
    for i in range(a['count']):
        vals = struct.unpack_from('<' + fmt * ncomp, b, off + i * stride)
        out.append(vals[0] if ncomp == 1 else vals)
    return out

def topology_boundary(pos, idx):
    Q = 1e4; weld = {}; vid = 0
    def at(vi):
        nonlocal vid
        p = pos[vi]; k = (round(p[0] * Q), round(p[1] * Q), round(p[2] * Q))
        v = weld.get(k)
        if v is None:
            v = vid; vid += 1; weld[k] = v
        return v
    edges = defaultdict(int)
    tris = len(idx) // 3
    for t in range(tris):
        v = [at(idx[t * 3 + j]) for j in range(3)]
        for a_, b_ in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
            edges[(a_, b_) if a_ < b_ else (b_, a_)] += 1
    return sum(1 for c in edges.values() if c == 1)

def per_material_boundary(j, b):
    """boundary edges per material name, using node world transforms applied to positions."""
    acc = j['accessors']; meshes = j['meshes']; nodes = j['nodes']
    res = {}
    def walk(i, P):
        n = nodes[i]; M = mat_mul(P, node_local(n))
        if 'mesh' in n:
            for pr in meshes[n['mesh']]['primitives']:
                pos = read_accessor(j, b, pr['attributes']['POSITION'])
                wp = [xform(M, p) for p in pos]
                idx = read_accessor(j, b, pr['indices']) if 'indices' in pr else list(range(len(pos)))
                mname = j['materials'][pr['material']]['name'] if 'material' in pr else None
                res[mname] = res.get(mname, 0) + topology_boundary(wp, idx)
        for c in n.get('children', []): walk(c, M)
    I = [[1 if i == k else 0 for k in range(4)] for i in range(4)]
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, I)
    return res

def node_rows(j):
    return [dict(name=n.get('name'), mesh=n.get('mesh'), children=n.get('children'),
                 translation=n.get('translation'), rotation=n.get('rotation'), scale=n.get('scale'),
                 matrix=n.get('matrix')) for n in j['nodes']]

def summary(path):
    j, b = parse_glb(path)
    mn, mx = world_bbox(j)
    tris = 0; verts = 0
    for m in j['meshes']:
        for pr in m['primitives']:
            tris += j['accessors'][pr['indices']]['count'] // 3 if 'indices' in pr else j['accessors'][pr['attributes']['POSITION']]['count'] // 3
            verts += j['accessors'][pr['attributes']['POSITION']]['count']
    return dict(path=str(path), bytes=len(open(path, 'rb').read()),
                tris=tris, verts=verts, bbox_min=[round(v, 5) for v in mn], bbox_max=[round(v, 5) for v in mx],
                n_nodes=len(j.get('nodes', [])), n_meshes=len(j.get('meshes', [])),
                materials=[m.get('name') for m in j.get('materials', [])],
                n_images=len(j.get('images', [])), n_textures=len(j.get('textures', [])),
                img_hashes=img_hashes(j, b),
                node_rows=node_rows(j),
                materials_json=j.get('materials'), textures_json=j.get('textures'),
                samplers_json=j.get('samplers'), scenes_json=j.get('scenes'), scene=j.get('scene'),
                roots=[j['nodes'][i].get('name') for i in j['scenes'][j.get('scene', 0)]['nodes']],
                per_mat_boundary=per_material_boundary(j, b))

def main():
    out = {}
    for name in ['overhead_crane', 'feeder_pillar']:
        inp = f'.scratch/latest/{name}.glb'
        cand = f'.ultramath/smy2cen3n/m13/out/{name}.glb'
        si = summary(inp); so = summary(cand)
        parity = dict(
            nodes_identical=si['node_rows'] == so['node_rows'],
            materials_identical=si['materials_json'] == so['materials_json'],
            textures_identical=si['textures_json'] == so['textures_json'],
            samplers_identical=si['samplers_json'] == so['samplers_json'],
            scenes_identical=(si['scenes_json'] == so['scenes_json'] and si['scene'] == so['scene']),
            image_bytes_identical=si['img_hashes'] == so['img_hashes'],
            bbox_equal=(si['bbox_min'] == so['bbox_min'] and si['bbox_max'] == so['bbox_max']),
            tris_equal=si['tris'] == so['tris'], verts_equal=si['verts'] == so['verts'],
            material_names_equal=si['materials'] == so['materials'],
        )
        out[name] = dict(input=si, candidate=so, parity=parity)
        print('===', name)
        print(' tris', si['tris'], '->', so['tris'], 'verts', si['verts'], '->', so['verts'],
              'bbox', so['bbox_min'], so['bbox_max'])
        print(' parity', parity)
        print(' per-material boundary out:', so['per_mat_boundary'])
        print(' per-material boundary in :', si['per_mat_boundary'])
    # C19 / C21 overhead
    ov = out['overhead_crane']['candidate']
    j, b = parse_glb('.ultramath/smy2cen3n/m13/out/overhead_crane.glb')
    mats = sorted(set(ov['materials']))
    need = {'overhead_crane', 'overhead_crane_trim', 'light_amber'}
    c19 = ov['roots'] == ['overhead_crane'] and need <= set(mats) and len(mats) == 7
    # C20: carryOnPortal recompute (props.js GANTRY_FEET max |x| = 5.6; s=0.86; host gantry_service public/assets)
    gj, gb = parse_glb('public/assets/gantry_service.glb')
    gmn, gmx = world_bbox(gj)
    host_top = gmx[1]
    cmin = [ov['bbox_min'][0], ov['bbox_min'][1], ov['bbox_min'][2]]
    cmax = [ov['bbox_max'][0], ov['bbox_max'][1], ov['bbox_max'][2]]
    cx = (cmin[0] + cmax[0]) / 2; cz = (cmin[2] + cmax[2]) / 2
    cmin = [cmin[0] - cx, cmin[1], cmin[2] - cz]; cmax = [cmax[0] - cx, cmax[1], cmax[2] - cz]
    half_span = (cmax[0] - cmin[0]) / 2
    cs = 5.6 * 0.86 / half_span
    crown = host_top * 0.86
    hook = crown - (cmax[1] - cmin[1]) * cs
    span_x = (cmax[0] - cmin[0]) * cs
    base = dict(half_span=6.2458, cs=0.771074, crown=10.8102, hook=6.8526, span_x=9.6320)
    c20 = (abs(cs - base['cs']) <= 0.001 and abs(crown - base['crown']) <= 0.001 and abs(hook - base['hook']) <= 0.005 and abs(span_x - base['span_x']) <= 0.005)
    c21 = all(v == 0 for v in ov['per_mat_boundary'].values())
    out['contracts'] = dict(
        C19=dict(ok=c19, roots=ov['roots'], materials=mats),
        C20=dict(ok=c20, host_max_y=round(host_top, 4), half_span=round(half_span, 4), cs=round(cs, 6),
                 crown=round(crown, 4), hook=round(hook, 4), span_x=round(span_x, 4)),
        C21=dict(ok=c21, per_material_boundary=ov['per_mat_boundary']))
    print('C19', c19, 'C20', c20, out['contracts']['C20'], 'C21', c21)
    os.makedirs('.ultramath/smy2cen3n/m13/audits/out', exist_ok=True)
    json.dump(out, open('.ultramath/smy2cen3n/m13/audits/out/verify_m13.json', 'w'), indent=1)
    print('WROTE verify_m13.json')

if __name__ == '__main__':
    main()
