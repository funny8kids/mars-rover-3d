#!/usr/bin/env python3
"""Independent GLB-space self-check for mega_arcology_a.glb.

Usage: python3 check_glb.py <mega_arcology_a.glb> [--json out.json]

Checks (all in exported glTF space, independent of the authoring mesh):
  * prop_kit budgets: tris<=25000, verts<=30000, KB<=3072, mats<=10, res<=1024, tex raw<=6MB
  * material names subset of the round-7 shared palette (m2 set, no mega_ads)
  * KHR_materials_emissive_strength present; neon+windows emissive; doubleSided != true
  * node name `arcology_assembly`, single node, identity transform
  * per primitive (after welding duplicate positions at 1e-4 m):
      boundary edges == 0, non-manifold edges == 0, inconsistent winding == 0,
      degenerate triangles == 0  -> every material primitive is a closed outward shell
  * deterministic sha256
"""
import sys, os, json, struct, hashlib, math

PALETTE = {'mega_dark', 'mega_steel', 'mega_hull', 'mega_rust', 'mega_glass', 'mega_trim',
           'neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red',
           'mega_windows', 'mega_ads'}
M2_ALLOWED = PALETTE - {'mega_ads', 'neon_magenta', 'neon_white'}
EMISSIVE_REQUIRED = {'neon_cyan', 'neon_amber', 'neon_red', 'mega_windows'}
COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read_accessor(j, buf, boff, ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    fmt, sz = COMP[a['componentType']]
    nc = NCOMP[a['type']]
    stride = bv.get('byteStride') or sz * nc
    start = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    out = []
    for i in range(a['count']):
        vals = struct.unpack_from('<' + fmt * nc, buf, start + i * stride)
        out.append(vals if nc > 1 else vals[0])
    return out


def check(path):
    data = open(path, 'rb').read()
    sha = hashlib.sha256(data).hexdigest()
    magic, ver, total = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67, 'not a GLB'
    clen, ctype = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen].decode('utf-8'))
    boff = 20 + clen + 8
    acc = j['accessors']

    tris = verts = 0
    prims = []
    for mesh in j.get('meshes', []):
        for p in mesh['primitives']:
            pos = acc[p['attributes']['POSITION']]['count']
            idx = acc[p['indices']]['count'] if 'indices' in p else pos
            t = idx // 3
            tris += t; verts += pos
            mat = j['materials'][p['material']]['name'] if 'material' in p else ''
            prims.append((mesh.get('name', ''), mat, p, t, pos))

    # image stats
    px = 0; maxres = 0; imgs = []
    for im in j.get('images', []):
        bv = j['bufferViews'][im['bufferView']]
        b = data[boff + bv.get('byteOffset', 0): boff + bv.get('byteOffset', 0) + bv['byteLength']]
        w = h = 0
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', b[16:24])
        px += w * h; maxres = max(maxres, w, h)
        imgs.append({'name': im.get('name'), 'w': w, 'h': h, 'bytes': len(b), 'mime': im.get('mimeType')})
    img_mb = px * 4 / 1e6
    kb = len(data) / 1024.0
    mats = [m['name'] for m in j.get('materials', [])]

    # bbox from POSITION accessors
    mn = [1e9] * 3; mx = [-1e9] * 3
    for (_, _, p, _, _) in prims:
        a = acc[p['attributes']['POSITION']]
        if 'min' in a:
            for k in range(3):
                mn[k] = min(mn[k], a['min'][k]); mx[k] = max(mx[k], a['max'][k])

    # per-primitive closed-shell test (weld positions at 0.1 mm)
    Q = 1e4
    shell = {}
    tot_bnd = tot_nm = tot_inc = tot_deg = 0
    for (mesh_name, mat, p, t, posn) in prims:
        P = read_accessor(j, data, boff, p['attributes']['POSITION'])
        I = read_accessor(j, data, boff, p['indices']) if 'indices' in p else list(range(posn))
        wmap = {}
        def wid(vi):
            k = (round(P[vi][0] * Q), round(P[vi][1] * Q), round(P[vi][2] * Q))
            v = wmap.get(k)
            if v is None:
                v = len(wmap); wmap[k] = v
            return v
        edges = {}
        deg = 0
        for k in range(0, len(I), 3):
            a, b, c = I[k], I[k + 1], I[k + 2]
            pa, pb, pc = P[a], P[b], P[c]
            ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
            cr = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            if (cr[0] * cr[0] + cr[1] * cr[1] + cr[2] * cr[2]) * 0.25 < 1e-10:
                deg += 1
            w = (wid(a), wid(b), wid(c))
            for e0, e1 in ((w[0], w[1]), (w[1], w[2]), (w[2], w[0])):
                key = (e0, e1) if e0 < e1 else (e1, e0)
                cnt, dsum = edges.get(key, (0, 0))
                edges[key] = (cnt + 1, dsum + (1 if e0 < e1 else -1))
        bnd = sum(1 for cnt, _ in edges.values() if cnt == 1)
        nm = sum(1 for cnt, _ in edges.values() if cnt > 2)
        inc = sum(1 for cnt, ds in edges.values() if cnt == 2 and ds != 0)
        shell[mat] = {'tris': t, 'verts': posn, 'boundary_edges': bnd, 'nonmanifold_edges': nm,
                      'inconsistent_edges': inc, 'degenerate_tris': deg}
        tot_bnd += bnd; tot_nm += nm; tot_inc += inc; tot_deg += deg

    exts = j.get('extensionsUsed', [])
    mat_recs = {}
    for m in j.get('materials', []):
        ex = m.get('extensions', {}).get('KHR_materials_emissive_strength', {})
        mat_recs[m['name']] = {
            'doubleSided': m.get('doubleSided', False),
            'emissiveFactor': m.get('emissiveFactor'),
            'emissiveStrength': ex.get('emissiveStrength'),
            'emissiveTexture': 'emissiveTexture' in m,
        }
    nodes = j.get('nodes', [])
    fails = []
    if tris > 25000: fails.append('tris>25000')
    if verts > 30000: fails.append('verts>30000')
    if kb > 3072: fails.append('kb>3072')
    if len(mats) > 10: fails.append('mats>10')
    if maxres > 1024: fails.append('res>1024')
    if img_mb > 6.0: fails.append('texraw>6MB')
    bad_mats = [m for m in mats if m not in PALETTE]
    if bad_mats: fails.append('bad palette: %s' % bad_mats)
    not_m2 = [m for m in mats if m not in M2_ALLOWED]
    if not_m2: fails.append('non-m2 materials: %s' % not_m2)
    for m in EMISSIVE_REQUIRED:
        if m in mat_recs and not (mat_recs[m]['emissiveFactor'] and mat_recs[m]['emissiveStrength']):
            fails.append('emissive missing on ' + m)
    if 'KHR_materials_emissive_strength' not in exts: fails.append('no KHR_materials_emissive_strength')
    if 'mega_windows' in mat_recs and not mat_recs['mega_windows']['emissiveTexture']:
        fails.append('mega_windows has no emissiveMap')
    if any(m['doubleSided'] for m in mat_recs.values()): fails.append('doubleSided material present')
    if not (len(nodes) == 1 and nodes[0].get('name') == 'arcology_assembly'):
        fails.append('node tree != single arcology_assembly')
    for k in ('translation', 'rotation', 'scale'):
        if k in nodes[0]:
            fails.append('node has non-identity ' + k)
    if tot_bnd: fails.append('boundary_edges=%d' % tot_bnd)
    if tot_nm: fails.append('nonmanifold_edges=%d' % tot_nm)
    if tot_inc: fails.append('inconsistent_edges=%d' % tot_inc)
    if tot_deg: fails.append('degenerate_tris=%d' % tot_deg)
    if not (abs(mn[1] + 45.0) < 1e-3 and mx[1] > 500.0): fails.append('unexpected bbox y')
    if abs(mn[0] + mx[0]) > 0.5 or abs(mn[2] + mx[2]) > 0.5: fails.append('not centered on layout origin')

    res = {
        'file': os.path.basename(path), 'bytes': len(data), 'kb': round(kb, 1), 'sha256': sha,
        'tris': tris, 'verts': verts, 'materials': mats, 'n_materials': len(mats),
        'images': imgs, 'tex_raw_mb': round(img_mb, 3), 'max_res_px': maxres,
        'extensionsUsed': exts, 'nodes': [n.get('name') for n in nodes],
        'bbox_gltf': {'min': [round(v, 3) for v in mn], 'max': [round(v, 3) for v in mx]},
        'primitives': prims and len(prims), 'shell_per_material': shell,
        'totals': {'boundary_edges': tot_bnd, 'nonmanifold_edges': tot_nm,
                   'inconsistent_edges': tot_inc, 'degenerate_tris': tot_deg},
        'material_detail': mat_recs,
        'budget': {'tris': '<=25000', 'verts': '<=30000', 'kb': '<=3072', 'mats': '<=10',
                   'res': '<=1024', 'texraw': '<=6MB'},
        'fails': fails, 'PASS': not fails,
    }
    return res


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(2)
    path = args[0]
    out = None
    if '--json' in args:
        out = args[args.index('--json') + 1]
    r = check(path)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, 'w') as f:
            json.dump(r, f, indent=1)
    print('CHECK %s  PASS=%s  tris=%d verts=%d KB=%.1f mats=%d res=%d tex=%.2fMB' % (
        r['file'], r['PASS'], r['tris'], r['verts'], r['kb'], r['n_materials'], r['max_res_px'], r['tex_raw_mb']))
    print('  nodes=%s bbox=%s' % (r['nodes'], r['bbox_gltf']))
    print('  shell: bnd=%d nm=%d inc=%d deg=%d' % (r['totals']['boundary_edges'], r['totals']['nonmanifold_edges'],
                                                  r['totals']['inconsistent_edges'], r['totals']['degenerate_tris']))
    for m, s in sorted(r['shell_per_material'].items(), key=lambda kv: -kv[1]['tris']):
        print('    %-12s tris=%5d verts=%5d bnd=%d nm=%d inc=%d deg=%d' % (
            m, s['tris'], s['verts'], s['boundary_edges'], s['nonmanifold_edges'], s['inconsistent_edges'], s['degenerate_tris']))
    if r['fails']:
        print('  FAILS:', r['fails'])
    print('  sha256', r['sha256'])
    sys.exit(0 if r['PASS'] else 1)


if __name__ == '__main__':
    main()
