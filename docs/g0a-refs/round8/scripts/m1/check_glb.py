#!/usr/bin/env python3
"""Independent GLB-space self-check for mega_rimwall.glb (m1 / R8).

Usage: python3 scripts/check_glb.py out/mega_rimwall.glb [--json audits/glb_check.json]
Checks budgets, palette, emissive extensions, node names/transforms, per-primitive
closed shells (boundary/nonmanifold/inconsistent/degenerate), attributes and bbox.
"""
import sys, os, json, struct, hashlib, math

PALETTE = {'mega_dark', 'mega_steel', 'mega_hull', 'mega_rust', 'mega_glass', 'mega_trim',
           'neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red',
           'mega_windows', 'mega_ads'}
ALLOWED = PALETTE - {'mega_ads'}
EMISSIVE_REQUIRED = {'neon_cyan', 'neon_magenta', 'neon_amber', 'neon_red', 'mega_windows'}
COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
NODE_OFFSET = 240.0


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
    for mi, mesh in enumerate(j.get('meshes', [])):
        for p in mesh['primitives']:
            pos = acc[p['attributes']['POSITION']]['count']
            idx = acc[p['indices']]['count'] if 'indices' in p else pos
            t = idx // 3
            tris += t; verts += pos
            mat = j['materials'][p['material']]['name'] if 'material' in p else ''
            prims.append((mesh.get('name', ''), mat, p, t, pos))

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

    # per-primitive closed-shell test, weld positions at 0.1 mm
    Q = 1e4
    shell = {}
    tot_bnd = tot_nm = tot_inc = tot_deg = 0
    missing_attr = []
    for (mesh_name, mat, p, t, posn) in prims:
        attrs = p.get('attributes', {})
        for req in ('POSITION', 'NORMAL', 'TEXCOORD_0'):
            if req not in attrs:
                missing_attr.append('%s/%s: %s' % (mesh_name, mat, req))
        P = read_accessor(j, data, boff, attrs['POSITION'])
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
        key = mesh_name + '/' + mat
        shell[key] = {'tris': t, 'verts': posn, 'boundary_edges': bnd, 'nonmanifold_edges': nm,
                      'inconsistent_edges': inc, 'degenerate_tris': deg}
        tot_bnd += bnd; tot_nm += nm; tot_inc += inc; tot_deg += deg

    # bbox local per node (using POSITION accessor min/max where available)
    bbox_by_mesh = {}
    for (mesh_name, mat, p, t, posn) in prims:
        a = acc[p['attributes']['POSITION']]
        if 'min' not in a:
            P = read_accessor(j, data, boff, p['attributes']['POSITION'])
            mn = [min(v[k] for v in P) for k in range(3)]
            mx = [max(v[k] for v in P) for k in range(3)]
        else:
            mn, mx = a['min'], a['max']
        r = bbox_by_mesh.setdefault(mesh_name, {'min': [1e9] * 3, 'max': [-1e9] * 3})
        for k in range(3):
            r['min'][k] = min(r['min'][k], mn[k]); r['max'][k] = max(r['max'][k], mx[k])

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
    if tris > 14000: fails.append('tris>r8-wp-14000')
    if verts > 30000: fails.append('verts>30000')
    if kb > 3072: fails.append('kb>3072')
    if len(mats) > 12: fails.append('mats>12')
    if len(mats) > 10: fails.append('mats>10(preferred)')
    if maxres > 1024: fails.append('res>1024')
    if img_mb > 6.0: fails.append('texraw>6MB')
    bad_mats = [m for m in mats if m not in PALETTE]
    if bad_mats: fails.append('bad palette: %s' % bad_mats)
    non_allowed = [m for m in mats if m not in ALLOWED]
    if non_allowed: fails.append('disallowed materials: %s' % non_allowed)
    for m in EMISSIVE_REQUIRED:
        if m in mat_recs and not (mat_recs[m]['emissiveFactor'] and mat_recs[m]['emissiveStrength']):
            fails.append('emissive missing on ' + m)
    if 'KHR_materials_emissive_strength' not in exts: fails.append('no KHR_materials_emissive_strength')
    if 'mega_windows' in mat_recs and not mat_recs['mega_windows']['emissiveTexture']:
        fails.append('mega_windows has no emissiveMap')
    if any(m['doubleSided'] for m in mat_recs.values()): fails.append('doubleSided material present')
    if missing_attr: fails.append('missing attrs: %s' % missing_attr[:3])
    # nodes: two named modules; a at origin, b offset on +X only
    names = [n.get('name') for n in nodes]
    if sorted(names) != ['rimwall_a', 'rimwall_b']:
        fails.append('node names %s' % names)
    by_name = {n.get('name'): n for n in nodes}
    for nm in ('rimwall_a', 'rimwall_b'):
        n = by_name.get(nm, {})
        if any(k in n for k in ('rotation', 'scale')):
            fails.append(nm + ' has rotation/scale')
    ta = by_name.get('rimwall_a', {}).get('translation', [0, 0, 0])
    tb = by_name.get('rimwall_b', {}).get('translation', [0, 0, 0])
    if any(abs(v) > 1e-6 for v in ta): fails.append('rimwall_a not at origin %s' % ta)
    if abs(tb[0] - NODE_OFFSET) > 1e-3 or abs(tb[1]) > 1e-6 or abs(tb[2]) > 1e-6:
        fails.append('rimwall_b translation %s != [240,0,0]' % tb)
    if tot_bnd: fails.append('boundary_edges=%d' % tot_bnd)
    if tot_nm: fails.append('nonmanifold_edges=%d' % tot_nm)
    if tot_inc: fails.append('inconsistent_edges=%d' % tot_inc)
    if tot_deg: fails.append('degenerate_tris=%d' % tot_deg)
    # expected local bboxes (glTF: x tangent, y up, z inward)
    exp = {
        'rimwall_a': {'min': [-114.0, -50.0, -24.0], 'max': [114.0, 188.0, 24.0]},
        'rimwall_b': {'min': [-114.0, -50.0, -24.0], 'max': [114.0, 185.0, 24.0]},
    }
    for mname, r in bbox_by_mesh.items():
        if mname not in exp:
            fails.append('unexpected mesh name ' + mname); continue
        e = exp[mname]
        if r['min'][1] > -49.9: fails.append('%s min y %.2f' % (mname, r['min'][1]))
        if r['max'][1] < 180.0: fails.append('%s max y %.2f' % (mname, r['max'][1]))
        if r['min'][0] < -119.5 or r['max'][0] > 119.5: fails.append('%s x range %s' % (mname, [r['min'][0], r['max'][0]]))
        if r['min'][2] < -24.01 or r['max'][2] > 24.01: fails.append('%s z range %s' % (mname, [r['min'][2], r['max'][2]]))

    res = {
        'file': os.path.basename(path), 'bytes': len(data), 'kb': round(kb, 1), 'sha256': sha,
        'tris': tris, 'verts': verts, 'materials': mats, 'n_materials': len(mats),
        'images': imgs, 'tex_raw_mb': round(img_mb, 3), 'max_res_px': maxres,
        'extensionsUsed': exts, 'nodes': [{'name': n.get('name'), 'translation': n.get('translation', [0, 0, 0]),
                                          'mesh': n.get('mesh')} for n in nodes],
        'local_bbox_gltf': bbox_by_mesh,
        'primitives': len(prims), 'shell_per_primitive': shell,
        'totals': {'boundary_edges': tot_bnd, 'nonmanifold_edges': tot_nm,
                   'inconsistent_edges': tot_inc, 'degenerate_tris': tot_deg},
        'material_detail': mat_recs, 'fails': fails, 'PASS': not fails,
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
    print('CHECK %s PASS=%s tris=%d verts=%d KB=%.1f mats=%d res=%d tex=%.2fMB' % (
        r['file'], r['PASS'], r['tris'], r['verts'], r['kb'], r['n_materials'], r['max_res_px'], r['tex_raw_mb']))
    print('  nodes=%s' % [(n['name'], n['translation']) for n in r['nodes']])
    print('  bbox=%s' % r['local_bbox_gltf'])
    print('  shell: bnd=%d nm=%d inc=%d deg=%d' % (r['totals']['boundary_edges'], r['totals']['nonmanifold_edges'],
                                                  r['totals']['inconsistent_edges'], r['totals']['degenerate_tris']))
    for m, s in sorted(r['shell_per_primitive'].items(), key=lambda kv: -kv[1]['tris']):
        print('    %-22s tris=%5d verts=%5d bnd=%d nm=%d inc=%d deg=%d' % (
            m, s['tris'], s['verts'], s['boundary_edges'], s['nonmanifold_edges'], s['inconsistent_edges'], s['degenerate_tris']))
    if r['fails']:
        print('  FAILS:', r['fails'])
    print('  sha256', r['sha256'])
    sys.exit(0 if r['PASS'] else 1)


if __name__ == '__main__':
    main()
