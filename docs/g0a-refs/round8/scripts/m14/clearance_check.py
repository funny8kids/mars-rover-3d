#!/usr/bin/env python3
"""clearance_check.py — measure the clearance between each sky hologram and the placed city.

Every instance in docs/g0a-refs/round7/out/megacity_plan.json (and, when present, m12's
.ultramath/smy2ic203/m12/out/round8_plan.json) is resolved to the GLB geometry of the placed node
(kits: that node's mesh; whole-GLB landmarks: every mesh), transformed to world space with the
plan's (x, y, z, ry, scale), and a KD-tree answers the nearest-city-vertex distance for a dense
sample of each hologram surface. Also reports city vertices *inside* each hologram volume
(should be 0) and AABB distance. Writes audits/clearance.json.

Usage: PYTHONHASHSEED=0 python3 scripts/clearance_check.py [--json out.json]
"""
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))  # repo root
# sanity: when run from the repo root this resolves to it; fall back to cwd-relative search
if not os.path.exists(os.path.join(ROOT, 'docs', 'g0a-refs', 'round7', 'out', 'megacity_plan.json')):
    for cand in [os.getcwd(), os.path.join(os.getcwd(), '..'), os.path.join(os.getcwd(), '..', '..'), os.path.join(os.getcwd(), '..', '..', '..'), os.path.join(os.getcwd(), '..', '..', '..', '..')]:
        if os.path.exists(os.path.join(cand, 'docs', 'g0a-refs', 'round7', 'out', 'megacity_plan.json')):
            ROOT = os.path.abspath(cand)
            break
ASSETS = os.path.join(ROOT, 'public', 'assets')
R7_PLAN = os.path.join(ROOT, 'docs', 'g0a-refs', 'round7', 'out', 'megacity_plan.json')
R8_PLAN = os.path.join(ROOT, '.ultramath', 'smy2ic203', 'm12', 'out', 'round8_plan.json')
OUT = os.path.join(HERE, '..', 'audits', 'clearance.json')
for i, a in enumerate(sys.argv):
    if a == '--json' and i + 1 < len(sys.argv):
        OUT = sys.argv[i + 1]

from scipy.spatial import cKDTree  # noqa: E402


# ── GLB reader ────────────────────────────────────────────────────────────────────────────────
def load_glb_nodes(path):
    """Returns {node_name: (N,3) float32 world-space-within-GLB}, and '_all' with every mesh."""
    with open(path, 'rb') as f:
        data = f.read()
    magic, version, length = struct.unpack('<4sII', data[:12])
    assert magic == b'glTF', path
    off = 12
    js = None
    bin_ = b''
    while off < length:
        clen, ctype = struct.unpack('<II', data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode('utf-8'))
        elif ctype == 0x004E4942:
            bin_ = chunk
        off += 8 + clen + ((4 - clen % 4) % 4 if False else 0)
        # glTF chunk lengths are already 4-byte aligned; keep the plain step
    g = js

    def mat_mul(a, b):
        return (a @ b)

    def node_matrix(n):
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T  # column-major
        m = np.eye(4)
        t = n.get('translation', [0, 0, 0])
        r = n.get('rotation', [0, 0, 0, 1])  # x,y,z,w
        s = n.get('scale', [1, 1, 1])
        x, y, z, w = r
        R = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ])
        m[:3, :3] = R * np.array(s)[None, :]
        m[:3, 3] = t
        return m

    def positions_of_mesh(mi):
        out = []
        for p in g['meshes'][mi]['primitives']:
            acc = g['accessors'][p['attributes']['POSITION']]
            bv = g['bufferViews'][acc['bufferView']]
            st = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
            stride = bv.get('byteStride', 12)
            n = acc['count']
            if stride == 12:
                arr = np.frombuffer(bin_, dtype=np.float32, count=n * 3, offset=st).reshape(n, 3)
            else:
                rows = [struct.unpack_from('<3f', bin_, st + k * stride) for k in range(n)]
                arr = np.array(rows, dtype=np.float32)
            out.append(arr.astype(np.float64))
        return np.concatenate(out, 0) if out else np.zeros((0, 3))

    nodes = g.get('nodes', [])
    by_name = {}
    all_pts = []

    def walk(ni, parent):
        n = nodes[ni]
        M = parent @ node_matrix(n)
        pts_world = None
        pts_local = None
        if 'mesh' in n:
            local = positions_of_mesh(n['mesh'])
            if len(local):
                pts_world = local @ M[:3, :3].T + M[:3, 3]
                all_pts.append(pts_world)
                # node-local frame: origin at the node, undo the node's world rotation/translation
                # (kit nodes carry a translation in the GLB so the parts sit side by side; the
                # coordinator places each node at its own origin — m12's nodeBuckets does exactly
                # node.matrixWorld^-1 * mesh.matrixWorld)
                Rn = M[:3, :3]
                try:
                    Rn_inv = np.linalg.inv(Rn)
                except np.linalg.LinAlgError:
                    Rn_inv = np.eye(3)
                pts_local = (pts_world - M[:3, 3]) @ Rn_inv.T
        if n.get('name') and pts_local is not None:
            by_name.setdefault(n['name'], []).append(pts_local)
        for c in n.get('children', []):
            walk(c, M)

    for sc in g.get('scenes', [{}]):
        for ni in sc.get('nodes', []):
            walk(ni, np.eye(4))
    if not g.get('scenes'):
        for ni in range(len(nodes)):
            walk(ni, np.eye(4))
    by_name = {k: np.concatenate(v, 0) for k, v in by_name.items()}
    by_name['_all'] = np.concatenate(all_pts, 0) if all_pts else np.zeros((0, 3))
    return by_name


_CACHE = {}
# Round-8 GLBs are authored in the sibling member directories; the coordinator copies them into
# public/assets later. Prefer public/assets, fall back to the author's out/ dir when absent.
SIBLING_OUT = {
    'mega_rimwall.glb': 'm1', 'mega_skyring.glb': 'm2', 'mega_pyramid.glb': 'm3',
    'mega_stadium.glb': 'm4', 'mega_megablocks.glb': 'm5', 'mega_holotower.glb': 'm6',
    'mega_flagship.glb': 'm7', 'mega_arch.glb': 'm8',
}
SIB = os.path.abspath(os.path.join(HERE, '..', '..'))  # .ultramath/smy2ic203


def get_asset(asset):
    name = asset if asset.endswith('.glb') else asset + '.glb'
    if name not in _CACHE:
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p) and name in SIBLING_OUT:
            alt = os.path.join(SIB, SIBLING_OUT[name], 'out', name)
            if os.path.exists(alt):
                p = alt
        _CACHE[name] = load_glb_nodes(p) if os.path.exists(p) else None
    return _CACHE[name]


# ── plan traversal ────────────────────────────────────────────────────────────────────────────
def place(points, inst):
    x, y, z = float(inst.get('x', 0.0)), float(inst.get('y', 0.0)), float(inst.get('z', 0.0))
    ry = float(inst.get('ry', 0.0))
    sc = inst.get('scale', 1.0)
    if isinstance(sc, (list, tuple)):
        sx, sy, sz = [float(v) for v in sc[:3]]
    else:
        sx = sy = sz = float(sc if sc is not None else 1.0)
    c, s = math.cos(ry), math.sin(ry)
    X = points[:, 0] * sx
    Y = points[:, 1] * sy
    Z = points[:, 2] * sz
    # three.js rotation.y: x' = c*x + s*z ; z' = -s*x + c*z
    return np.stack([c * X + s * Z + x, Y + y, -s * X + c * Z + z], 1)


def collect_city():
    entries = []
    plans = []
    if os.path.exists(R7_PLAN):
        plans.append(('round7', R7_PLAN))
    if os.path.exists(R8_PLAN):
        plans.append(('round8', R8_PLAN))
    for tag, path in plans:
        d = json.load(open(path))
        insts = d if isinstance(d, list) else d.get('instances', [])
        for inst in insts:
            if not isinstance(inst, dict):
                continue
            asset = inst.get('asset') or ''
            if not asset:
                continue
            nodes = get_asset(asset)
            if not nodes:
                continue
            node = inst.get('node')
            pts = nodes.get(node) if node else None
            if node and pts is None:
                # kit node not found -> skip rather than mis-place the whole kit
                continue
            if pts is None:
                pts = nodes['_all']
            if pts.size == 0:
                continue
            w = place(pts, inst)
            entries.append({
                'round': tag, 'name': inst.get('name') or asset, 'asset': asset, 'node': node,
                'points': w,
            })
    return entries, [p[0] for p in plans]


def hologram_samples():
    out = {}
    # 1. halo: annulus r 132..280 at y=1080 around (-300, -700)
    rs = np.linspace(132, 280, 10)
    th = np.linspace(0, 2 * math.pi, 144, endpoint=False)
    R, T = np.meshgrid(rs, th)
    out['halo'] = np.stack([-300 + (R * np.cos(T)).ravel(), np.full(R.size, 1080.0), -700 + (R * np.sin(T)).ravel()], 1)
    # 2. sphere r=130 at (80, 560, -330): fibonacci 1600 pts
    n = 1600
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = math.pi * (1 + 5 ** 0.5) * i
    dirs = np.stack([np.sin(phi) * np.cos(theta), np.cos(phi), np.sin(phi) * np.sin(theta)], 1)
    out['sphere'] = np.array([80.0, 560.0, -330.0])[None, :] + 130.0 * dirs
    # 3. banner: plane 150x380 at (-520, 520, 330), ry = atan2(520, -330)
    ry = math.atan2(520.0, -330.0)
    c, s = math.cos(ry), math.sin(ry)
    lx = np.linspace(-75, 75, 16)
    ly = np.linspace(-190, 190, 39)
    LX, LY = np.meshgrid(lx, ly)
    wx = c * LX.ravel() + s * 0.0 - 520.0
    wz = -s * LX.ravel() + 0.0 + 330.0
    out['banner'] = np.stack([wx, 520.0 + LY.ravel(), wz], 1)
    # 4. rune: disc r<=100 at y=380 around (170, 520)
    rr = np.linspace(0, 100, 11)
    tt = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    RR, TT = np.meshgrid(rr, tt)
    out['rune'] = np.stack([170 + (RR * np.cos(TT)).ravel(), np.full(RR.size, 380.0), 520 + (RR * np.sin(TT)).ravel()], 1)
    return out


def inside_count(key, pts):
    """City vertices strictly inside the hologram's occupied volume."""
    if key == 'halo':
        r = np.hypot(pts[:, 0] + 300, pts[:, 2] + 700)
        return int(((np.abs(pts[:, 1] - 1080) < 8.0) & (r > 132) & (r < 280)).sum())
    if key == 'sphere':
        d = np.linalg.norm(pts - np.array([80.0, 560.0, -330.0]), axis=1)
        return int((d < 130.0).sum())
    if key == 'banner':
        ry = math.atan2(520.0, -330.0)
        c, s = math.cos(ry), math.sin(ry)
        dx = pts[:, 0] + 520.0
        dz = pts[:, 2] - 330.0
        u = dx * c + dz * (-s)  # local x = (cos ry, 0, -sin ry) ... dot
        w = dx * s + dz * c     # along normal = (sin ry, 0, cos ry)
        return int(((np.abs(u) <= 75) & (np.abs(pts[:, 1] - 520) <= 190) & (np.abs(w) <= 2.0)).sum())
    if key == 'rune':
        r = np.hypot(pts[:, 0] - 170, pts[:, 2] - 520)
        return int(((r <= 100) & (np.abs(pts[:, 1] - 380) <= 3.0)).sum())
    return 0


def main():
    entries, plan_tags = collect_city()
    all_pts = {}
    all_owner = []
    for k, e in enumerate(entries):
        all_pts[k] = e['points']
        all_owner.append(e)
    samples = hologram_samples()
    report = {
        'plans': plan_tags,
        'instanceCount': len(entries),
        'vertexCount': int(sum(len(e['points']) for e in entries)),
        'holograms': {},
        'note': 'distances are nearest city VERTEX distances (dense GLB meshes); inside counts are exact vertex-in-volume tests.',
    }
    # global KD-tree over all vertices + owner index
    pts_all = np.concatenate([e['points'] for e in entries], 0)
    owner_all = np.concatenate([np.full(len(e['points']), k, dtype=np.int32) for k, e in enumerate(entries)])
    tree = cKDTree(pts_all)
    # static-only tree: moving airships / flagship orbit entries are excluded for the static clearance
    MOVERS = {'mega_airships', 'mega_flagship'}
    stat_idx = [k for k, e in enumerate(entries) if e['asset'] not in MOVERS]
    pts_static = np.concatenate([entries[k]['points'] for k in stat_idx], 0)
    own_static = np.concatenate([np.full(len(entries[k]['points']), k, dtype=np.int32) for k in stat_idx])
    tree_static = cKDTree(pts_static)
    for key, S in samples.items():
        dist, idx = tree.query(S, k=1)
        j = int(np.argmin(dist))
        near = idx[j]
        e = entries[int(owner_all[near])]
        report['holograms'][key] = {
            'samples': int(len(S)),
            'minDistanceM': round(float(dist[j]), 2),
            'nearest': {'instance': e['name'], 'asset': e['asset'], 'node': e['node'], 'round': e['round']},
            'nearestVertex': [round(float(v), 2) for v in S[j]],
            'nearestCityPoint': [round(float(v), 2) for v in pts_all[near]],
            'insideVertices': inside_count(key, pts_all),
            'within60mVertices': int((tree.query_ball_point(S, 60.0, return_length=True)).sum()),
            'bbox': {'min': [round(float(v), 1) for v in S.min(0)], 'max': [round(float(v), 1) for v in S.max(0)]},
        }
        dstat, jstat = tree_static.query(S, k=1)
        js = int(np.argmin(dstat))
        es = entries[int(own_static[jstat[js]])]
        report['holograms'][key]['minDistanceStaticM'] = round(float(dstat[js]), 2)
        report['holograms'][key]['nearestStatic'] = {'instance': es['name'], 'asset': es['asset'], 'node': es['node'], 'round': es['round']}
        print(f"{key:7s} min={dist[j]:8.1f} m (static {dstat[js]:8.1f} m -> {es['name']})  nearest={e['name']} ({e['asset']})  inside={report['holograms'][key]['insideVertices']}  pairsWithin60m={report['holograms'][key]['within60mVertices']}")

    report['allOver60m'] = all(v['minDistanceM'] >= 60.0 for v in report['holograms'].values())
    report['allStaticOver60m'] = all(v['minDistanceStaticM'] >= 60.0 for v in report['holograms'].values())
    report['noInside'] = all(v['insideVertices'] == 0 for v in report['holograms'].values())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, 'w'), indent=2)
    print('plans:', plan_tags, 'instances:', len(entries), 'verdict:', 'PASS' if (report['allOver60m'] and report['noInside']) else 'CHECK')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
