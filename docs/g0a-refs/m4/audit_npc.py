#!/usr/bin/env python3
"""audit_npc.py — budget + geometry audit for the A2 NPC stand-ins.

Reads the 16 delivered GLBs, the two shipped NPC-class references
(astronaut / optimus_bot), and docs/GDD-refs/m14/budgets_3a.json.
Writes audit/npc_audit.json (machine readable) and prints a markdown table.
Uses the m14 audit helper for tri/vert/image accounting so the numbers are the
same ones the art budget gate sees.

Run:  python3 audit_npc.py
"""
import json, math, os, sys, hashlib, struct

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'docs', 'GDD-refs', 'm14'))
import glb_art_audit as ga  # noqa: E402

BUDGETS = json.load(open(os.path.join(REPO, 'docs', 'GDD-refs', 'm14', 'budgets_3a.json')))
NPC_BUDGET = BUDGETS['per_asset_classes']['npc']
SLICE_GATE = {'lod0_maxTris': 8000, 'lod1_maxTris': 2000, 'maxMats': 3}
POSES = ('stand', 'wave', 'carry', 'point')
OUTFITS = ('engineer', 'miner')
LODS = ('lod0', 'lod1')


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0, 0, 0])
    q = n.get('rotation', [0, 0, 0, 1])
    s = n.get('scale', [1, 1, 1])
    x, y, z, w = q
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[0][0] * s[0], R[0][1] * s[1], R[0][2] * s[2], t[0]],
            [R[1][0] * s[0], R[1][1] * s[1], R[1][2] * s[2], t[1]],
            [R[2][0] * s[0], R[2][1] * s[1], R[2][2] * s[2], t[2]],
            [0, 0, 0, 1]]


def transform_point(m, p):
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def world_bounds(path):
    """glTF-space (Y up, -Z front) bounds from accessor min/max boxes."""
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j['accessors']
    nodes = j['nodes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    cache = {}
    def wm(i):
        if i in cache:
            return cache[i]
        m = node_local(nodes[i])
        if i in parent:
            m = mat_mul(wm(parent[i]), m)
        cache[i] = m
        return m
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        m = wm(i)
        for p in j['meshes'][n['mesh']]['primitives']:
            a = acc[p['attributes']['POSITION']]
            lo, hi = a['min'], a['max']
            for cx in (lo[0], hi[0]):
                for cy in (lo[1], hi[1]):
                    for cz in (lo[2], hi[2]):
                        q = transform_point(m, (cx, cy, cz))
                        for k in range(3):
                            mn[k] = min(mn[k], q[k]); mx[k] = max(mx[k], q[k])
    return mn, mx


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def row_for(path, rel):
    s = ga.asset_stub(path)
    mn, mx = world_bounds(path)
    lod = 'lod1' if '_lod1' in os.path.basename(path) else 'lod0'
    tris_limit = SLICE_GATE['lod1_maxTris'] if lod == 'lod1' else SLICE_GATE['lod0_maxTris']
    v = []
    if s['tris'] > tris_limit: v.append('slice tris %d>%d' % (s['tris'], tris_limit))
    if s['tris'] > NPC_BUDGET['maxTris']: v.append('m14 tris %d>%d' % (s['tris'], NPC_BUDGET['maxTris']))
    if s['verts'] > NPC_BUDGET['maxVerts']: v.append('m14 verts %d>%d' % (s['verts'], NPC_BUDGET['maxVerts']))
    if s['bytes'] / 1024 > NPC_BUDGET['maxKB']: v.append('m14 kb %.0f>%d' % (s['bytes'] / 1024, NPC_BUDGET['maxKB']))
    if s['max_res'] > NPC_BUDGET['maxResPx']: v.append('m14 res %d>%d' % (s['max_res'], NPC_BUDGET['maxResPx']))
    if len(s['materials']) > min(NPC_BUDGET['maxMats'], SLICE_GATE['maxMats']):
        v.append('mats %d>%d' % (len(s['materials']), min(NPC_BUDGET['maxMats'], SLICE_GATE['maxMats'])))
    if s['img_bytes'] / 1e6 > NPC_BUDGET['maxImgMB']:
        v.append('m14 imgMB %.2f>%s' % (s['img_bytes'] / 1e6, NPC_BUDGET['maxImgMB']))
    return dict(
        file=rel, bytes=s['bytes'], kb=round(s['bytes'] / 1024, 1), tris=s['tris'], verts=s['verts'],
        prims=s['prims'], materials=s['materials'], images=s['images'], maxRes=s['max_res'],
        imgMB=round(s['img_bytes'] / 1e6, 3),
        bounds_gltf=dict(min=[round(x, 3) for x in mn], max=[round(x, 3) for x in mx]),
        height_m=round(mx[1] - mn[1], 3),
        footprint_m=[round(mx[0] - mn[0], 3), round(mx[2] - mn[2], 3)],
        min_y=round(mn[1], 4), front_neg_z=round(mn[2], 3),
        sha256=sha256(path), ok=not v, violations=v)


def main():
    out = {'generated_by': 'audit_npc.py',
           'budgets_source': 'docs/GDD-refs/m14/budgets_3a.json#per_asset_classes.npc',
           'npc_budget': NPC_BUDGET, 'slice_gate': SLICE_GATE,
           'convention': 'glTF: Y up, character faces -Z, origin under feet at y=0',
           'before': [], 'after': [], 'determinism': {}}
    for name in ('astronaut', 'optimus_bot'):
        p = os.path.join(REPO, 'public', 'assets', name + '.glb')
        out['before'].append(row_for(p, 'public/assets/%s.glb' % name))
    for pose in POSES:
        for outfit in OUTFITS:
            for lod in LODS:
                f = 'npc_%s_%s_%s.glb' % (pose, outfit, lod)
                out['after'].append(row_for(os.path.join(HERE, 'out', f), 'out/' + f))
    ok = sum(1 for r in out['after'] if r['ok'])
    out['summary'] = dict(
        assets=len(out['after']), pass_=ok, fail=len(out['after']) - ok,
        before_fail=sum(1 for r in out['before'] if not r['ok']),
        lod0_tris=[min(r['tris'] for r in out['after'] if '_lod0' in r['file']),
                   max(r['tris'] for r in out['after'] if '_lod0' in r['file'])],
        lod1_tris=[min(r['tris'] for r in out['after'] if '_lod1' in r['file']),
                   max(r['tris'] for r in out['after'] if '_lod1' in r['file'])],
        max_kb=max(r['kb'] for r in out['after']),
        max_verts=max(r['verts'] for r in out['after']),
        max_height=max(r['height_m'] for r in out['after']),
        min_min_y=min(r['min_y'] for r in out['after']),
        materials_per_file=sorted({len(r['materials']) for r in out['after']}),
    )
    os.makedirs(os.path.join(HERE, 'audit'), exist_ok=True)
    with open(os.path.join(HERE, 'audit', 'npc_audit.json'), 'w') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    # markdown table
    print('| file | tris | limit | verts | KB | mats | height m | footprint m | ok |')
    print('|---|---:|---:|---:|---:|---:|---:|---|---|')
    for r in out['after']:
        lim = SLICE_GATE['lod1_maxTris'] if '_lod1' in r['file'] else SLICE_GATE['lod0_maxTris']
        print('| %s | %d | %d | %d | %.0f | %d | %.2f | %.2f x %.2f | %s |' % (
            r['file'].replace('out/', ''), r['tris'], lim, r['verts'], r['kb'], len(r['materials']),
            r['height_m'], r['footprint_m'][0], r['footprint_m'][1], 'PASS' if r['ok'] else '; '.join(r['violations'])))
    for r in out['before']:
        print('| %s (before) | %d | %d | %d | %.0f | %d | %.2f | - | %s |' % (
            r['file'].split('/')[-1], r['tris'], NPC_BUDGET['maxTris'], r['verts'], r['kb'],
            len(r['materials']), r['height_m'], 'PASS' if r['ok'] else '; '.join(r['violations'])))
    print('\nSUMMARY', json.dumps(out['summary'], ensure_ascii=False))
    return 0 if out['summary']['fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
