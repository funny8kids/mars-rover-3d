#!/usr/bin/env python3
"""build_manifest.py — docs/GDD-assets/MANIFEST.json generator & checker (WP-05 / m5).

Usage (cwd = repo root):
    python3 docs/GDD-assets/build_manifest.py           # (re)write MANIFEST.json
    python3 docs/GDD-assets/build_manifest.py --check   # verify MANIFEST.json is current, rc 0/1

GLB tris/verts/prims/images/materials are parsed with the repository's own
`docs/GDD-refs/m14/glb_art_audit.py::asset_stub` (imported via importlib, not copied),
so the ledger uses the exact arithmetic of the m14 art-library audit.
Output is deterministic (no timestamps): re-running on an unchanged tree gives identical bytes.
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ASSETS = os.path.join(ROOT, 'docs', 'GDD-assets')
MANIFEST = os.path.join(ASSETS, 'MANIFEST.json')

GROUP_ORDER = ['hub', 'crane', 'vehicles', 'modules', 'npc', 'signs', 'budget-fixes']
GROUP_META = {
    'hub':          dict(wp='A1', member='m2',  report='docs/g0a-refs/m2/REPORT.md'),
    'crane':        dict(wp='A5', member='m16', report='docs/g0a-refs/m16/REPORT.md'),
    'vehicles':     None,  # per file: sol_mule* -> m10 A8, sol_kestrel -> m11 A7
    'modules':      dict(wp='A4', member='m3',  report='docs/g0a-refs/m3/REPORT.md'),
    'npc':          dict(wp='A2', member='m4',  report='docs/g0a-refs/m4/REPORT.md'),
    'signs':        dict(wp='A3', member='m6',  report='docs/g0a-refs/m6/REPORT.md'),
    'budget-fixes': dict(wp='A6', member='m9',  report='docs/g0a-refs/m9/REPORT.md'),
}

HUB_ROLES = {
    'hub_shell_v1': 'composite room shell (atrium relay control room 18×12×4.2 m, 8 draw)',
    'hub_floor': 'prefab: floor deck', 'hub_walls': 'prefab: walls + door/window openings',
    'hub_ceiling': 'prefab: ceiling', 'hub_portal': 'prefab: entrance portal',
    'hub_window': 'prefab: warm window', 'hub_wayfind': 'prefab: wayfinding lightbox',
    'hub_console': 'prefab: relay control console', 'hub_lounge': 'prefab: lounge',
    'hub_storage': 'prefab: storage', 'hub_planter': 'prefab: planter',
    'hub_lights': 'prefab: ceiling lights', 'hub_duct': 'prefab: ceiling duct',
}

NPCS = ('stand', 'wave', 'carry', 'point')
OUTFITS = ('engineer', 'miner')
LODS = ('lod0', 'lod1')


def classify(group, fn):
    """Category / budget class / integration / role / drop-in target for one GLB."""
    name = fn[:-4]
    if group == 'hub':
        return dict(category='hub-shell' if name == 'hub_shell_v1' else 'hub-prefab',
                    budget_class='prop_kit', integration='needs-wiring', drop_in_target=None,
                    role=HUB_ROLES.get(name, 'prefab'))
    if group == 'crane':
        if name == 'overhead_crane':
            return dict(category='landmark', budget_class='cc0_hero', integration='drop-in',
                        drop_in_target='public/assets/overhead_crane.glb',
                        role='LOD0 landmark; drop-in replacement (same filename as old CC0 crane)')
        return dict(category='landmark', budget_class='prop_kit', integration='needs-wiring',
                    drop_in_target=None,
                    role='LOD1 (5,444 tris = 23.9% of LOD0); not referenced by src/ (G0-b LOD band)')
    if group == 'vehicles':
        if name == 'sol_kestrel':
            return dict(category='vehicle', budget_class='vehicle', integration='needs-wiring',
                        drop_in_target=None,
                        role='KS-2 Kestrel 4-wheel race hero (23,436 unique tris; 4 wheelpivots)')
        roles = {'sol_mule': 'M-2 6-wheel cargo hero (LOD0; 6 wheelpivots, 9 slot anchors, 7 hardpoints)',
                 'sol_mule_lod1': 'M-2 LOD1 (12,593 mesh-def tris)',
                 'sol_mule_deployed': 'M-2 crane deployed work pose (envelope demo; not for driving)'}
        return dict(category='vehicle' if name == 'sol_mule' else ('vehicle-lod1' if name == 'sol_mule_lod1' else 'vehicle-deployed'),
                    budget_class='vehicle', integration='needs-wiring', drop_in_target=None,
                    role=roles.get(name, 'vehicle variant'))
    if group == 'modules':
        if name == 'a4_fit_t8':
            return dict(category='assembly-demo', budget_class='n/a (fit-check demo, not gated)',
                        integration='needs-wiring', drop_in_target=None,
                        role='T-8 + cargo pod + winch assembly fit-check demo (reference only, not a runtime asset)')
        return dict(category='module', budget_class='a4_module', integration='needs-wiring',
                    drop_in_target=None,
                    role='cargo pod module (T-8 hp_bed mount)' if name == 'cargo_pod' else 'winch module (32 kN / 20 m class)')
    if group == 'npc':
        return dict(category='npc',
                    budget_class='npc_lod1' if name.endswith('_lod1') else 'npc_lod0',
                    integration='needs-wiring', drop_in_target=None,
                    role=name.replace('npc_', 'NPC ').replace('_', ' '))
    if group == 'signs':
        if name == 'signs_kit':
            return dict(category='sign-kit', budget_class='sign_kit', integration='needs-wiring',
                        drop_in_target=None,
                        role='9-sign display/batch kit (459 parts -> 1 mesh); not for per-sign runtime placement')
        roles = {'sign_panel': '7.831×1.069 m front sign prefab (zh); matches districts.js:117 plane',
                 'sign_panel_en': 'sign_panel with English UV strip (16 bytes differ, same geometry)',
                 'storm_panel': '1.2×0.6 m storm-warning level sign prefab'}
        return dict(category='sign-prefab', budget_class='sign_prefab', integration='needs-wiring',
                    drop_in_target=None, role=roles.get(name, 'sign prefab'))
    if group == 'budget-fixes':
        roles = {
            'astronaut': 'drop-in replacement: 48,610 -> 11,428 tris (8 materials, 101 nodes unchanged)',
            'sol_rover': 'drop-in replacement: 58,456 -> 31,816 tris (13 materials unchanged)',
            'starship_stack': 'drop-in replacement: 62,996 -> 41,700 tris (hot_ring node retained)',
            'drum_crate': 'drop-in replacement: tex 16.24 -> 5.73 MB raw RGBA; 11,664 tris unchanged',
        }
        budget = {'astronaut': 'npc', 'sol_rover': 'vehicle',
                  'starship_stack': 'landmark', 'drum_crate': 'small_prop'}[name]
        return dict(category='budget-fix', budget_class=budget, integration='drop-in',
                    drop_in_target='public/assets/%s.glb' % name, role=roles[name])
    raise SystemExit('unknown group: %s' % group)


def source_of(group, fn):
    """(source_wp, source_member, source_report, source_out_dir_rel)."""
    if group == 'vehicles':
        if fn == 'sol_kestrel.glb':
            return ('A7', 'm11', 'docs/g0a-refs/m11/REPORT.md', 'docs/g0a-refs/m11/out')
        return ('A8', 'm10', 'docs/g0a-refs/m10/REPORT.md', 'docs/g0a-refs/m10/out')
    m = GROUP_META[group]
    out = 'docs/g0a-refs/%s/out' % m['member']
    return (m['wp'], m['member'], m['report'], out)


def _node_matrix(n):
    """glTF node -> row-major 4x4 matrix (list of 4 lists)."""
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0.0, 0.0, 0.0])
    x, y, z, w = n.get('rotation', [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = n.get('scale', [1.0, 1.0, 1.0])
    R = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    return [
        [R[0][0] * sx, R[0][1] * sy, R[0][2] * sz, t[0]],
        [R[1][0] * sx, R[1][1] * sy, R[1][2] * sz, t[1]],
        [R[2][0] * sx, R[2][1] * sy, R[2][2] * sz, t[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _matmul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def gltf_world_bbox(path):
    """World-space bbox of all POSITION accessor min/max corners (glTF Y-up metres)."""
    import struct
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j.get('accessors', [])
    meshes = j.get('meshes', [])
    nodes = j.get('nodes', [])
    lo = [float('inf')] * 3
    hi = [float('-inf')] * 3

    def visit(i, parent):
        n = nodes[i]
        M = _matmul(parent, _node_matrix(n))
        if 'mesh' in n:
            for prim in meshes[n['mesh']].get('primitives', []):
                a = acc[prim['attributes']['POSITION']]
                if 'min' not in a or 'max' not in a:
                    continue
                for x in (a['min'][0], a['max'][0]):
                    for y in (a['min'][1], a['max'][1]):
                        for z in (a['min'][2], a['max'][2]):
                            v = [M[r][0] * x + M[r][1] * y + M[r][2] * z + M[r][3] for r in range(3)]
                            for k in range(3):
                                if v[k] < lo[k]:
                                    lo[k] = v[k]
                                if v[k] > hi[k]:
                                    hi[k] = v[k]
        for c in n.get('children', []):
            visit(c, M)

    scenes = j.get('scenes') or [{}]
    roots = scenes[j.get('scene', 0)].get('nodes', [])
    if not roots:
        children = {c for n in nodes for c in n.get('children', [])}
        roots = [i for i in range(len(nodes)) if i not in children]
    ident = [[1.0 if r == c else 0.0 for c in range(4)] for r in range(4)]
    for r in roots:
        visit(r, ident)
    if lo[0] == float('inf'):
        return None
    return [round(v, 4) for v in lo], [round(v, 4) for v in hi]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load_audit_parser():
    spec = importlib.util.spec_from_file_location(
        'glb_art_audit', os.path.join(ROOT, 'docs', 'GDD-refs', 'm14', 'glb_art_audit.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_reported():
    """Member-reported tris/verts/materials per GLB -> {(group, file): (audit_json, tris, verts, materials)}."""
    rep = {}
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m2/audit_after.json'), encoding='utf-8'))
    for a in j['assets']:
        rep[('hub', a['file'])] = ('docs/g0a-refs/m2/audit_after.json', a['tris'], a['verts'], a['mats'])
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m3/out/audit_a4_after.json'), encoding='utf-8'))
    for k in ('cargo_pod', 'winch_module'):
        a = j['modules'][k]
        rep[('modules', k + '.glb')] = ('docs/g0a-refs/m3/out/audit_a4_after.json', a['tris'], a['verts'], a['materials'])
    a = j['fit_demo']
    rep[('modules', 'a4_fit_t8.glb')] = ('docs/g0a-refs/m3/out/audit_a4_after.json', a['tris'], a['verts'], a['materials'])
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m4/audit/npc_audit.json'), encoding='utf-8'))
    for a in j['after']:
        rep[('npc', os.path.basename(a['file']))] = (
            'docs/g0a-refs/m4/audit/npc_audit.json', a['tris'], a['verts'], len(a['materials']))
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m6/audit/after.json'), encoding='utf-8'))
    for k, a in j['assets'].items():
        rep[('signs', k)] = ('docs/g0a-refs/m6/audit/after.json', a['tris'], a['verts'], a['materials'])
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m9/audits/after_four.json'), encoding='utf-8'))
    for k, a in j.items():
        rep[('budget-fixes', k + '.glb')] = (
            'docs/g0a-refs/m9/audits/after_four.json', a['tris'], a['verts'], a['material_count'])
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m10/audit/sol_mule_after.json'), encoding='utf-8'))
    for k, a in j['files'].items():
        rep[('vehicles', k + '.glb')] = (
            'docs/g0a-refs/m10/audit/sol_mule_after.json', sum(a['tris_mesh_defs']), a['verts_mesh_defs'], a['materials'])
    j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m11/audit/kestrel_audit.json'), encoding='utf-8'))
    rep[('vehicles', 'sol_kestrel.glb')] = (
        'docs/g0a-refs/m11/audit/kestrel_audit.json', j['tris_unique_meshes'], j['verts'], len(j['materials']))
    for tag, fn in (('lod0', 'overhead_crane.glb'), ('lod1', 'overhead_crane_lod1.glb')):
        j = json.load(open(os.path.join(ROOT, 'docs/g0a-refs/m16/audit/after_%s.json' % tag), encoding='utf-8'))
        rep[('crane', fn)] = ('docs/g0a-refs/m16/audit/after_%s.json' % tag, j['tris'], j['verts'], len(j['materials']))
    return rep


def build():
    audit = load_audit_parser()
    reported = load_reported()
    assets = []
    problems = []
    for group in GROUP_ORDER:
        gdir = os.path.join(ASSETS, group)
        for fn in sorted(os.listdir(gdir)):
            if not fn.endswith('.glb'):
                continue
            p = os.path.join(gdir, fn)
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            s = audit.asset_stub(p)
            wp, member, report, outdir = source_of(group, fn)
            src_rel = '%s/%s' % (outdir, fn)
            src_abs = os.path.join(ROOT, src_rel)
            sha = sha256_file(p)
            src_sha = sha256_file(src_abs) if os.path.exists(src_abs) else None
            cls = classify(group, fn)
            r = reported.get((group, fn))
            if r is None:
                problems.append('%s: no member-reported row' % rel)
                rep_json = rep_vals = None
                match = False
            else:
                rep_json, rt, rv, rm = r
                rep_vals = dict(tris=rt, verts=rv, materials=rm)
                match = (s['tris'], s['verts'], len(s['materials'])) == (rt, rv, rm)
                if not match:
                    problems.append('%s: parser %s != reported %s' % (
                        rel, (s['tris'], s['verts'], len(s['materials'])), (rt, rv, rm)))
            if src_sha != sha:
                problems.append('%s: sha256 != source copy %s' % (rel, src_rel))
            bbox = gltf_world_bbox(p)
            rec = [round((bbox[0][0] + bbox[1][0]) / 2, 4), round((bbox[0][2] + bbox[1][2]) / 2, 4)] if bbox else None
            row = dict(
                path=rel, group=group, file=fn, name=fn[:-4],
                source_wp=wp, source_member=member, source_report=report, source_path=src_rel,
                category=cls['category'], role=cls['role'], budget_class=cls['budget_class'],
                integration=cls['integration'], drop_in_target=cls['drop_in_target'],
                sha256=sha, bytes=s['bytes'], tris=s['tris'], verts=s['verts'],
                materials=len(s['materials']), material_names=s['materials'],
                prims=s['prims'], images=s['images'], img_bytes=s['img_bytes'],
                max_res=s['max_res'], geo_bytes=s['geo_bytes'],
                bbox_gltf_min=bbox[0] if bbox else None,
                bbox_gltf_max=bbox[1] if bbox else None,
                recentre_shift_xz=rec,
                verify=dict(source_copy_sha256_match=(src_sha == sha),
                            member_audit_json=rep_json,
                            member_reported=rep_vals,
                            m14_parser_matches_member=match),
            )
            assets.append(row)

    # directory summary (all files, not just GLBs)
    all_files = 0
    all_bytes = 0
    max_file = (0, '')
    over_100mb = []
    for r_, _, fs in os.walk(ASSETS):
        for f in fs:
            if f in ('MANIFEST.json', 'INTEGRATION.md', 'build_manifest.py'):
                continue  # WP-05 meta files, not asset payload
            fp = os.path.join(r_, f)
            sz = os.path.getsize(fp)
            all_files += 1
            all_bytes += sz
            if sz > max_file[0]:
                max_file = (sz, os.path.relpath(fp, ROOT).replace(os.sep, '/'))
            if sz > 100 * 1024 * 1024:
                over_100mb.append(os.path.relpath(fp, ROOT).replace(os.sep, '/'))
    for a in assets:
        if a['bytes'] > 100 * 1024 * 1024:
            over_100mb.append(a['path'])

    by_group = {}
    for group in GROUP_ORDER:
        rows = [a for a in assets if a['group'] == group]
        by_group[group] = dict(
            files=len(rows), bytes=sum(a['bytes'] for a in rows),
            tris=sum(a['tris'] for a in rows), verts=sum(a['verts'] for a in rows),
            materials=sum(a['materials'] for a in rows),
            drop_in=sum(1 for a in rows if a['integration'] == 'drop-in'),
            needs_wiring=sum(1 for a in rows if a['integration'] == 'needs-wiring'),
            source_wp=sorted(set(a['source_wp'] for a in rows)),
            source_member=sorted(set(a['source_member'] for a in rows)),
        )

    drop_in = []
    for a in assets:
        if a['integration'] != 'drop-in':
            continue
        target = a['drop_in_target']
        tpath = os.path.join(ROOT, target)
        tsha = sha256_file(tpath) if os.path.exists(tpath) else None
        drop_in.append(dict(
            name=a['name'], candidate=a['path'], target=target,
            candidate_sha256=a['sha256'], target_sha256=tsha,
            target_bytes=os.path.getsize(tpath) if tsha else None,
            target_matches_candidate=(tsha == a['sha256']),
        ))

    doc = {
        'schema': 'red-starbase.gdd-assets-manifest/v1',
        'description': 'G0-a 精工资产台账：docs/GDD-assets/**/*.glb 的 sha256/字节/tris/verts/材质数/类别/来源 WP/入库方式。',
        'generated_by': 'docs/GDD-assets/build_manifest.py',
        'scope': 'docs/GDD-assets/**/*.glb (46 files)',
        'parser': 'docs/GDD-refs/m14/glb_art_audit.py::asset_stub',
        'field_notes': {
            'path': 'repo-root-relative path (posix separators)',
            'source_wp': 'third-round G0-a work package id (A1..A8)',
            'source_member': 'third-round swarm member id',
            'source_path': 'byte-identical member output copy under docs/g0a-refs/<member>/out/',
            'source_report': 'member REPORT.md with design/audit/wiring evidence',
            'category': 'hub-shell | hub-prefab | landmark | vehicle | vehicle-lod1 | vehicle-deployed | module | assembly-demo | npc | sign-prefab | sign-kit | budget-fix',
            'budget_class': 'budget class used by the member audit (docs/g0a-refs/.../budgets*.json; m14 defaults where noted)',
            'integration': 'drop-in = overwrite public/assets/<same name>, no code change | needs-wiring = not referenced by src/ yet, see INTEGRATION.md',
            'drop_in_target': 'public/assets/<name>.glb for drop-in assets else null',
            'sha256': 'sha256 of the GLB bytes stored in docs/GDD-assets',
            'bytes': 'file size in bytes',
            'tris': 'triangles from m14 asset_stub (accessor counts summed over meshes/primitives; unique mesh definitions, NOT node-instanced)',
            'verts': 'POSITION accessor count summed over primitives (unique mesh definitions, NOT node-instanced)',
            'materials': 'material count = len(gltf.materials)',
            'material_names': 'material names in glTF order',
            'prims': 'mesh primitive count', 'images': 'embedded image count',
            'img_bytes': 'embedded image payload bytes', 'max_res': 'max image width in px',
            'geo_bytes': 'geometry buffer bytes excluding images',
            'bbox_gltf_min/max': 'world-space bbox from POSITION accessor min/max + node transforms (glTF Y-up, metres)',
            'recentre_shift_xz': 'bbox centre x/z = amount src/world/assets.js recentre() subtracts from children; [0,0] means recentre() is a no-op',
            'verify.source_copy_sha256_match': 'docs/GDD-assets copy == docs/g0a-refs/<member>/out copy',
            'verify.member_reported': 'tris/verts/materials reported in the member audit JSON',
            'verify.m14_parser_matches_member': 'asset_stub() output == member-reported values',
        },
        'directory_summary': dict(
            note='payload only: excludes MANIFEST.json / INTEGRATION.md / build_manifest.py',
            glb_files=len(assets), glb_bytes=sum(a['bytes'] for a in assets),
            other_files=all_files - len(assets), other_bytes=all_bytes - sum(a['bytes'] for a in assets),
            total_files=all_files, total_bytes=all_bytes,
            max_file_bytes=max_file[0], max_file_path=max_file[1],
            files_over_100MB=over_100mb,
        ),
        'totals': dict(
            files=len(assets), bytes=sum(a['bytes'] for a in assets),
            tris=sum(a['tris'] for a in assets), verts=sum(a['verts'] for a in assets),
            materials=sum(a['materials'] for a in assets),
            drop_in=sum(1 for a in assets if a['integration'] == 'drop-in'),
            needs_wiring=sum(1 for a in assets if a['integration'] == 'needs-wiring'),
            source_copy_sha256_match=sum(1 for a in assets if a['verify']['source_copy_sha256_match']),
            m14_parser_matches_member=sum(1 for a in assets if a['verify']['m14_parser_matches_member']),
            by_group=by_group,
        ),
        'drop_in_ingest': drop_in,
        'assets': assets,
    }
    return doc, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='verify MANIFEST.json is current')
    a = ap.parse_args()
    doc, problems = build()
    text = json.dumps(doc, ensure_ascii=False, indent=1) + '\n'
    if a.check:
        cur = open(MANIFEST, encoding='utf-8').read() if os.path.exists(MANIFEST) else ''
        ok = (cur == text) and not problems
        if cur != text:
            print('MANIFEST.json is stale: re-run python3 docs/GDD-assets/build_manifest.py')
        for p in problems:
            print('PROBLEM:', p)
        print('MANIFEST_CHECK %s files=%d drop_in=%d/%d parser_match=%d/%d' % (
            'PASS' if ok else 'FAIL', doc['totals']['files'], doc['totals']['drop_in'],
            doc['totals']['files'], doc['totals']['m14_parser_matches_member'], doc['totals']['files']))
        sys.exit(0 if ok else 1)
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        f.write(text)
    print('WROTE', os.path.relpath(MANIFEST, ROOT), len(text.encode('utf-8')), 'bytes')
    print('assets=%d bytes=%d tris=%d verts=%d drop_in=%d needs_wiring=%d' % (
        doc['totals']['files'], doc['totals']['bytes'], doc['totals']['tris'],
        doc['totals']['verts'], doc['totals']['drop_in'], doc['totals']['needs_wiring']))
    print('source_sha_match=%d/%d parser_match=%d/%d max_file=%d(%s) over_100MB=%d' % (
        doc['totals']['source_copy_sha256_match'], doc['totals']['files'],
        doc['totals']['m14_parser_matches_member'], doc['totals']['files'],
        doc['directory_summary']['max_file_bytes'], doc['directory_summary']['max_file_path'],
        len(doc['directory_summary']['files_over_100MB'])))
    for p in problems:
        print('PROBLEM:', p)
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
