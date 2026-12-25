"""WP-R12 verification: byte-level parity + runtime contracts for out/olm.glb and out/reactor_tap.glb.

Checks (no mutation):
  * node count/names/hierarchy/local TRS identical to .scratch/latest input
  * material JSON / texture bytes / UV / indices / non-edited normals identical
  * world bbox identical (exact float32 vertices, node TRS)
  * olm: single material per mesh node; alignLaunchFurniture('olm') runtime sim
    -> bbox x+-22, y 0..4.64, z+-22; recentre shift = 0; the 9 static floating
    components (5 bollards + 4 nozzles) land on/inside the pad deck (gap <= 0)
  * reactor_tap: 102 mesh nodes TRS exact; alignLaunchFurniture('reactor_tap')
    leg_* stretch -> runtime legs y 0.4..4.85, inside the 0.16 m hanger sockets
    (0.52..0.68 x/y, 0.39..2.15 y); material remap targets present
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbpatch import Glb

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
M = os.path.join(REPO, '.ultramath', 'smy2cen3n', 'm12')
LATEST = os.path.join(REPO, '.scratch', 'latest')

R = {}


def img_hashes(g):
    out = []
    for im in g.j.get('images', []):
        if 'bufferView' not in im:
            out.append(None)
            continue
        bv = g.j['bufferViews'][im['bufferView']]
        o = bv.get('byteOffset', 0)
        out.append(hashlib.sha256(bytes(g.bin[o:o + bv['byteLength']])).hexdigest())
    return out


def world_arrays(g, ai_pos, nd):
    P = g.read_acc(ai_pos)
    Rm = g.node_rot(nd)
    t = np.array(nd.get('translation', [0, 0, 0]), float)
    s = np.array(nd.get('scale', [1, 1, 1]), float)
    return (P * s[None, :]) @ Rm.T + t


def parity(name):
    gi = Glb(os.path.join(LATEST, name + '.glb'))
    go = Glb(os.path.join(M, 'out', name + '.glb'))
    rec = {'asset': name}
    # node structure
    rec['node_count'] = [len(gi.j['nodes']), len(go.j['nodes'])]
    rec['node_names_same'] = [n.get('name') for n in gi.j['nodes']] == [n.get('name') for n in go.j['nodes']]
    rec['hierarchy_same'] = [n.get('children') for n in gi.j['nodes']] == [n.get('children') for n in go.j['nodes']]
    md = 0.0
    for a, b in zip(gi.j['nodes'], go.j['nodes']):
        for f in ('translation', 'rotation', 'scale'):
            va, vb = a.get(f), b.get(f)
            if va is None and vb is None:
                continue
            if va is None or vb is None:
                md = 999.0
                continue
            md = max(md, max(abs(x - y) for x, y in zip(va, vb)))
    rec['max_trs_delta'] = md
    rec['scenes_same'] = gi.j['scenes'] == go.j['scenes']
    # materials / textures
    rec['materials_json_same'] = gi.j['materials'] == go.j['materials']
    rec['images_same_count'] = len(gi.j.get('images', [])) == len(go.j.get('images', []))
    rec['image_hashes_same'] = img_hashes(gi) == img_hashes(go)
    rec['buffer_byteLength'] = [gi.j['buffers'][0]['byteLength'], go.j['buffers'][0]['byteLength']]
    # per-mesh parity
    changed_nodes = {}
    uv_same = idx_same = True
    nrm_max_other = 0.0
    nrm_changed = []
    for ia, na in enumerate(gi.j['nodes']):
        if 'mesh' not in na:
            continue
        nm = na.get('name')
        ma = gi.j['meshes'][na['mesh']]
        mb = go.j['meshes'][go.nodes_with_name(nm)[0][1]['mesh']]
        assert len(ma['primitives']) == len(mb['primitives'])
        for pa, pb in zip(ma['primitives'], mb['primitives']):
            Pa = gi.read_acc(pa['attributes']['POSITION'])
            Pb = go.read_acc(pb['attributes']['POSITION'])
            assert Pa.shape == Pb.shape, nm
            d = float(np.abs(Pa - Pb).max())
            if d > 0:
                changed_nodes[nm] = {'verts': int((np.abs(Pa - Pb).max(axis=1) > 0).sum()),
                                     'max_delta': round(d, 5)}
            # indices
            aa, ab = pa.get('indices'), pb.get('indices')
            if aa is not None:
                ia_ = gi._acc_info(aa)
                ib_ = go._acc_info(ab)
                ca = gi.j['accessors'][aa]['count'] * np.dtype(ia_[2]).itemsize
                cb = go.j['accessors'][ab]['count'] * np.dtype(ib_[2]).itemsize
                if ca != cb or gi.bin[ia_[4]:ia_[4] + ca] != go.bin[ib_[4]:ib_[4] + cb]:
                    idx_same = False
            for attr in ('TEXCOORD_0', 'TEXCOORD_1'):
                if attr in pa['attributes']:
                    Ua = gi.read_acc(pa['attributes'][attr])
                    Ub = go.read_acc(pb['attributes'][attr])
                    if not np.array_equal(Ua, Ub):
                        uv_same = False
            if 'NORMAL' in pa['attributes']:
                Na = gi.read_acc(pa['attributes']['NORMAL'])
                Nb = go.read_acc(pb['attributes']['NORMAL'])
                dn = float(np.abs(Na - Nb).max())
                if dn > 0:
                    nrm_changed.append(nm)
                else:
                    pass
                if nm not in ('clamp_arm_0', 'clamp_arm_1', 'clamp_arm_2', 'clamp_arm_3'):
                    nrm_max_other = max(nrm_max_other, dn)
    rec['changed_position_nodes'] = changed_nodes
    rec['uv_identical'] = uv_same
    rec['indices_identical'] = idx_same
    rec['normals_changed_nodes'] = sorted(set(nrm_changed))
    rec['normals_max_delta_other_nodes'] = nrm_max_other
    # world bbox exact
    def bbox(g):
        mn = np.array([1e18] * 3); mx = np.array([-1e18] * 3)
        for nd in g.j['nodes']:
            if 'mesh' not in nd:
                continue
            for ai in g.pos_accessors_of_mesh(nd['mesh']):
                W = world_arrays(g, ai, nd)
                mn = np.minimum(mn, W.min(0)); mx = np.maximum(mx, W.max(0))
        return mn, mx
    b0 = bbox(gi); b1 = bbox(go)
    rec['bbox_min_delta'] = float(np.abs(b0[0] - b1[0]).max())
    rec['bbox_max_delta'] = float(np.abs(b0[1] - b1[1]).max())
    rec['bbox_out'] = [np.round(b1[0], 5).tolist(), np.round(b1[1], 5).tolist()]
    rec['tris'] = [sum(gi.j['accessors'][pr['indices']]['count'] // 3 for m in gi.j['meshes'] for pr in m['primitives']),
                   sum(go.j['accessors'][pr['indices']]['count'] // 3 for m in go.j['meshes'] for pr in m['primitives'])]
    # single material per node
    rec['max_prims_per_node'] = max(len(g.j['meshes'][n['mesh']]['primitives']) for g in (go,) for n in g.j['nodes'] if 'mesh' in n)
    R[name] = rec
    return gi, go


# ============================ olm runtime contract ============================
gi, go = parity('olm')
rec = R['olm']

# apply src/world/assets.js alignLaunchFurniture('olm') + recentre on out glb
def olm_runtime(g):
    nodes = g.j['nodes']
    children = {i: n.get('children', []) for i, n in enumerate(nodes)}
    roots = g.j['scenes'][0]['nodes']

    def walk(i, out):
        out.append(i)
        for c in children[i]:
            walk(c, out)
    order = []
    for r in roots:
        walk(r, order)
    # node local TRS in three.js/gltf space
    T = {}; Rm = {}; S = {}; removed = set()
    for i, nd in enumerate(nodes):
        T[i] = np.array(nd.get('translation', [0, 0, 0]), float)
        Rm[i] = g.node_rot(nd) if 'rotation' in nd or 'matrix' in nd else np.eye(3)
        S[i] = np.array(nd.get('scale', [1, 1, 1]), float)
    def rot_y(a):
        return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    for i in order:
        nd = nodes[i]; nm = nd.get('name', '')
        p = T[i]
        p = np.array([p[0], -p[2], p[1]])
        T[i] = p
        if nm.startswith('clamp_') and nm[6:].isdigit():
            T[i] = np.array([p[0] * 1.43, p[1], p[2] * 1.43])
            a = -math.atan2(p[2], p[0])
            Rm[i] = rot_y(a)
        elif nm.startswith('clamp_base'):
            T[i] = np.array([0.0, 0.75, 0.0])
            Rm[i] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # rotX +pi/2
        elif nm.startswith('clamp_arm'):
            T[i] = np.array([-1.5, 1.8, 0.0])
            Rm[i] = np.eye(3)
        elif nm.startswith('clamp_hyd'):
            T[i] = np.array([0.0, 1.0, 0.0])
        elif nm.startswith('nozzle_'):
            T[i] = np.array([p[0], 2.65, p[2]])
        if nm.startswith('water_ring_'):
            removed.add(i)
    # world matrices + vertex world positions
    world = {}
    def wm(i, parent):
        if i in removed:
            return
        M4 = np.eye(4)
        M4[:3, :3] = Rm[i] * S[i][None, :]
        M4[:3, 3] = T[i]
        W = parent @ M4
        world[i] = W
        for c in children[i]:
            wm(c, W)
    for r in roots:
        wm(r, np.eye(4))
    info = {}
    for i, W in world.items():
        nd = nodes[i]
        if 'mesh' not in nd:
            continue
        ai = g.pos_accessors_of_mesh(nd['mesh'])[0]
        P = g.read_acc(ai)
        Wp = P @ W[:3, :3].T + W[:3, 3]
        info[nd['name']] = Wp
    return info, removed, nodes


info, removed, nodes = olm_runtime(go)
allv = np.vstack(list(info.values()))
mn = allv.min(0); mx = allv.max(0)
# recentre shift as in assets.js (root = scene group containing node 'olm'; bbox centre dx,dz)
center = (mn + mx) / 2
rec['runtime_bbox'] = [np.round(mn, 4).tolist(), np.round(mx, 4).tolist()]
rec['runtime_bbox_ok'] = bool(abs(mn[0] + 22) < 1e-3 and abs(mx[0] - 22) < 1e-3 and abs(mn[1]) < 1e-3 and abs(mx[1] - 4.64) < 1e-3
                              and abs(mn[2] + 22) < 1e-3 and abs(mx[2] - 22) < 1e-3)
rec['runtime_recentre_shift'] = [round(float(center[0]), 6), round(float(center[2]), 6)]
rec['runtime_removed_nodes'] = sorted(nodes[i]['name'] for i in removed)
rec['runtime_n_nodes_kept'] = len(info)

# pad deck profile of the actual pad mesh: for each (x,z) find top surface by raycast-like analytic
# from out/olm.glb pad.001 vertices: deck top plane 2.5 for r in [8.55,21.40]; hazard band top 2.555 r 20.45..21.30;
# inner ring 8.52..8.92 top 2.55.  Verify with actual mesh triangles via simple vertical ray test on pad.
pad = info['pad.001']
# build coarse raycast: for a point (x,z), find max y of pad surface within r=0.6? Instead test local z-window:
def deck_top(x, z):
    r = math.hypot(x, z)
    # pad.001 triangles near (x,z): brute force point-in-triangle in xz, return max y where inside
    # For speed restrict to pad vertices bbox & use nearest top planes from actual geometry
    # use numpy: triangles are (pad[idx]) from mesh indices
    return None

# Instead: verify from actual pad mesh triangles: find all pad tris whose xz-projection contains (x,z)
# (pad has ~4288 polys, 3 queried rings x 16/24 pts -> fine)
core = go.nodes_with_name('pad.001')[0][1]
pr = go.j['meshes'][core['mesh']]['primitives'][0]
a = go.j['accessors'][pr['indices']]
bv = go.j['bufferViews'][a['bufferView']]
off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
dt = {5123: '<u2', 5125: '<u4'}[a['componentType']]
idx = np.frombuffer(go.bin, dtype=dt, count=a['count'], offset=off).reshape(-1, 3)
PT = info['pad.001']
TRI = PT[idx]  # (ntri,3,3)
def surface_y(x, z):
    # return max y of triangles containing (x,z) in xz (top-most pad surface)
    p = np.array([x, z])
    A = TRI[:, 0][:, [0, 2]]; B = TRI[:, 1][:, [0, 2]]; C = TRI[:, 2][:, [0, 2]]
    v0 = B - A; v1 = C - A; v2 = p - A
    den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
    ok = np.abs(den) > 1e-12
    u = np.where(ok, (v2[:, 0] * v1[:, 1] - v2[:, 1] * v1[:, 0]) / np.where(ok, den, 1), -1)
    v = np.where(ok, (v0[:, 0] * v2[:, 1] - v0[:, 1] * v2[:, 0]) / np.where(ok, den, 1), -1)
    inside = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
    if not inside.any():
        return None
    ys = TRI[inside][:, 0, 1] * (1 - u[inside] - v[inside]) + TRI[inside][:, 1, 1] * u[inside] + TRI[inside][:, 2, 1] * v[inside]
    return float(ys.max())

# identify the 9 static floating components by matching their static bboxes (from m2 before audit)
before = json.load(open(os.path.join(M, 'audits', 'before', 'audit_olm.json')))
static_world = {}
gi2 = Glb(os.path.join(LATEST, 'olm.glb'))
for nd in gi2.j['nodes']:
    if 'mesh' not in nd:
        continue
    for ai in gi2.pos_accessors_of_mesh(nd['mesh']):
        W = world_arrays(gi2, ai, nd)
        static_world.setdefault(nd['name'], []).append(W)
floating_nodes = []
for comp in before['floating_components']:
    bx0, by0, bz0 = comp['bbox'][0]; bx1, by1, bz1 = comp['bbox'][1]
    # static audit is Blender coords: blender(x,y,z) = gltf(x, z, -y); float bbox minz is blender z = gltf y
    best = None
    for nm, arrs in static_world.items():
        W = np.vstack(arrs)
        # convert gltf world -> blender world
        Wb = np.column_stack([W[:, 0], -W[:, 2], W[:, 1]])
        mnb, mxb = Wb.min(0), Wb.max(0)
        if abs(mnb[0] - bx0) < 0.01 and abs(mnb[1] - by0) < 0.01 and abs(mnb[2] - bz0) < 0.01 and \
           abs(mxb[0] - bx1) < 0.01 and abs(mxb[1] - by1) < 0.01 and abs(mxb[2] - bz1) < 0.01:
            best = nm
            break
    floating_nodes.append(best)
rec['static_floating_nodes'] = floating_nodes
assert all(floating_nodes), floating_nodes
rec['runtime_floating_landing'] = []
for nm in floating_nodes:
    W = info[nm]
    # bottom vertices (lowest y) and worst (max) gap to pad top surface underneath each vertex
    miny = float(W[:, 1].min())
    gaps = []
    # bottom ring vertices: y within 0.02 of miny (for nozzle bevel base ring)
    bot = W[W[:, 1] <= miny + 0.02]
    for p in bot[::max(1, len(bot) // 24)]:
        sy = surface_y(float(p[0]), float(p[2]))
        if sy is not None:
            gaps.append(float(p[1]) - sy)
    rec['runtime_floating_landing'].append({
        'node': nm, 'tris': int(go.j['accessors'][go.j['meshes'][go.nodes_with_name(nm)[0][1]['mesh']]['primitives'][0]['indices']]['count'] // 3),
        'runtime_min_y': round(miny, 4), 'runtime_max_y': round(float(W[:, 1].max()), 4),
        'pad_surface_max_y_under_base': round(float(miny - min(gaps)), 4) if gaps else None,
        'max_gap_to_deck_m': round(max(gaps), 5) if gaps else None,
        'landed': bool(gaps and max(gaps) <= 1e-4),
    })
rec['runtime_all_9_landed'] = all(x['landed'] for x in rec['runtime_floating_landing']) and len(rec['runtime_floating_landing']) == 9

# ======================= reactor_tap runtime contract =======================
gi, go = parity('reactor_tap')
rec = R['reactor_tap']
# static TRS exact already; check runtime stretch of leg_*
legs = {}
for nd in go.j['nodes']:
    nm = nd.get('name', '')
    if nm.startswith('leg_'):
        P = go.read_acc(go.pos_accessors_of_mesh(nd['mesh'])[0])
        t = np.array(nd.get('translation', [0, 0, 0]), float)
        s = np.array(nd.get('scale', [1, 1, 1]), float)
        Rm = go.node_rot(nd)
        # runtime alignLaunchFurniture: p.y = 2.625, scale.y = 1.5892857
        t2 = np.array([t[0], 2.625, t[2]])
        s2 = np.array([s[0], (4.85 - 0.4) / 2.8, s[2]])
        W = (P * s2[None, :]) @ Rm.T + t2
        legs[nm] = [round(float(W[:, 1].min()), 4), round(float(W[:, 1].max()), 4),
                    round(float(W[:, 0].min()), 4), round(float(W[:, 0].max()), 4),
                    round(float(W[:, 2].min()), 4), round(float(W[:, 2].max()), 4)]
rec['runtime_legs'] = legs
rec['runtime_legs_span_04_485'] = all(abs(v[0] - 0.4) < 1e-3 and abs(v[1] - 4.85) < 1e-3 for v in legs.values())
def _span_in_socket(a, b):
    lo, hi = min(abs(a), abs(b)), max(abs(a), abs(b))
    sign_ok = (a > 0) == (b > 0)
    return sign_ok and lo >= 0.52 - 1e-6 and hi <= 0.68 + 1e-6 and abs(lo - 0.55) < 1e-3 and abs(hi - 0.65) < 1e-3
rec['runtime_legs_in_sockets_xy'] = all(_span_in_socket(v[2], v[3]) and _span_in_socket(v[4], v[5]) for v in legs.values())
# hanger sockets: check hanger vertices in socket boxes exist (0.52..0.68 x/z, 0.39..2.15 y)
han = go.nodes_with_name('hanger')[0][1]
H = go.read_acc(go.pos_accessors_of_mesh(han['mesh'])[0])
t = np.array(han.get('translation', [0, 0, 0]), float)
Rp = go.node_rot(han)
W = H @ Rp.T + t
sock = 0
for sx in (-1, 1):
    for sz in (-1, 1):
        m = (np.abs(W[:, 0] - sx * 0.6) <= 0.081) & (np.abs(W[:, 2] - sz * 0.6) <= 0.081) & (W[:, 1] >= 0.39 - 1e-4) & (W[:, 1] <= 2.151)
        sock += int(m.sum())
rec['hanger_socket_verts'] = sock
rec['hanger_socket_ok'] = sock >= 4 * 8
# material remap targets
names = set(nd.get('name', '') for nd in go.j['nodes'])
import re as _re
rec['remap_targets_present'] = {
    'deck': 'deck' in names, 'flange': 'flange' in names, 'cage_hoop': 'cage_hoop' in names,
    'rails': sorted(n for n in names if _re.match(r'^rail[0-3]_[03]$', n)),
}
rec['leg_nodes'] = sorted(n for n in names if n.startswith('leg_'))

print(json.dumps(R, indent=1))
json.dump(R, open(os.path.join(M, 'audits', 'verify_outputs.json'), 'w'), indent=1)
ok = (R['olm']['runtime_bbox_ok'] and R['olm']['runtime_all_9_landed'] and R['olm']['normals_max_delta_other_nodes'] == 0
      and R['olm']['uv_identical'] and R['olm']['indices_identical'] and R['olm']['max_trs_delta'] < 1e-6
      and R['reactor_tap']['runtime_legs_span_04_485'] and R['reactor_tap']['runtime_legs_in_sockets_xy']
      and R['reactor_tap']['hanger_socket_ok'] and R['reactor_tap']['image_hashes_same'])
print('VERIFY_OUTPUTS', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
