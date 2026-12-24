#!/usr/bin/env python3
"""KS-2 Kestrel audit: m14 vehicle-class budget gate + m4 §3.2 / §8.3 geometry contract.

Uses the repo's own `glb_art_audit.asset_stub` for the base measurements (tris / verts /
materials / texture bytes) and `budgets_3a.json.per_asset_classes.vehicle` for the gate.

Run (any cwd):  python3 audit/audit_kestrel.py [--glb out/sol_kestrel.glb] [--json audit/kestrel_audit.json]
Exit code 0 = every check passed.
"""
import argparse, importlib.util, json, math, os, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMBER = HERE.parent
REPO = MEMBER.parents[2]
M14 = REPO / 'docs' / 'GDD-refs' / 'm14'


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ga = load_mod('glb_art_audit', M14 / 'glb_art_audit.py')


def glb(path):
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    return data, json.loads(data[20:20 + clen]), 20 + clen + 8


def node_matrix(n):
    T = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    if 'matrix' in n:
        return n['matrix']
    tx, ty, tz = n.get('translation', [0, 0, 0])
    qx, qy, qz, qw = n.get('rotation', [0, 0, 0, 1])
    sx, sy, sz = n.get('scale', [1, 1, 1])
    R = [[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
         [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
         [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]]
    return [R[0][0] * sx, R[0][1] * sy, R[0][2] * sz, 0,
            R[1][0] * sx, R[1][1] * sy, R[1][2] * sz, 0,
            R[2][0] * sx, R[2][1] * sy, R[2][2] * sz, 0,
            tx, ty, tz, 1]


def mul(a, b):
    # column-major 4x4
    out = [0.0] * 16
    for c in range(4):
        for r in range(4):
            out[c * 4 + r] = sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4))
    return out


def xform(m, p):
    x, y, z = p
    return [m[0] * x + m[4] * y + m[8] * z + m[12],
            m[1] * x + m[5] * y + m[9] * z + m[13],
            m[2] * x + m[6] * y + m[10] * z + m[14]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', default=str(MEMBER / 'out' / 'sol_kestrel.glb'))
    ap.add_argument('--json', default=str(HERE / 'kestrel_audit.json'))
    a = ap.parse_args()
    path = a.glb
    stub = ga.asset_stub(path)
    budgets = json.load(open(M14 / 'budgets_3a.json'))['per_asset_classes']['vehicle']
    riglab = json.load(open(REPO / 'docs' / 'GDD-refs' / 'm4' / 'riglab-data.json'))
    ks2 = riglab['vehicles']['ks2']
    data, j, boff = glb(path)
    acc, bvs, nodes = j['accessors'], j['bufferViews'], j['nodes']

    def read(i):
        ac = acc[i]; bv = bvs[ac['bufferView']]
        dt = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}[ac['componentType']]
        import numpy as np
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[ac['type']]
        start = boff + bv.get('byteOffset', 0) + ac.get('byteOffset', 0)
        arr = np.frombuffer(data, dtype=np.dtype('<' + dt), count=ac['count'] * n, offset=start)
        return arr.reshape(ac['count'], n) if n > 1 else arr

    # ---- walk the node graph: world bbox, instanced triangle count ----
    world_min = [1e9] * 3; world_max = [-1e9] * 3
    inst_tris = 0
    node_info = {}
    def walk(i, parent, depth=0):
        nonlocal inst_tris
        n = nodes[i]
        M = mul(parent, node_matrix(n))
        nm = n.get('name', '')
        if 'mesh' in n:
            m = j['meshes'][n['mesh']]
            tri = 0
            for p in m['primitives']:
                tri += acc[p['indices']]['count'] // 3 if 'indices' in p else acc[p['attributes']['POSITION']]['count'] // 3
                ac = acc[p['attributes']['POSITION']]
                lo, hi = ac['min'], ac['max']
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            w = xform(M, (cx, cy, cz))
                            for k in range(3):
                                world_min[k] = min(world_min[k], w[k]); world_max[k] = max(world_max[k], w[k])
            inst_tris += tri
            node_info[nm] = dict(mesh=m.get('name'), tris=tri, t=[round(v, 4) for v in (M[12], M[13], M[14])])
        else:
            node_info[nm] = dict(empty=True, t=[round(v, 4) for v in (M[12], M[13], M[14])])
        for c in n.get('children', []):
            walk(c, M, depth + 1)
    ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    for s in j['scenes'][0]['nodes']:
        walk(s, ident)

    # ---- wheel mesh radius (local) ----
    import numpy as np
    wmesh = next(m for m in j['meshes'] if m['name'] == 'KS2_wheel')
    wr = 0.0; wmin = 1e9
    for p in wmesh['primitives']:
        v = read(p['attributes']['POSITION'])
        r = np.sqrt(v[:, 1] ** 2 + v[:, 2] ** 2).max()
        wr = max(wr, float(r))
        wmin = min(wmin, float(v[:, 1].min()))
    pivots = {k: v['t'] for k, v in node_info.items() if k.startswith('wheelpivot_')}
    xs = sorted(abs(p[0]) for p in pivots.values())
    zs = sorted(p[2] for p in pivots.values())
    track = 2 * xs[-1]
    wheelbase = zs[-1] - zs[0]
    axle_y = pivots['wheelpivot_0'][1]
    shell_min, shell_max = [1e9] * 3, [-1e9] * 3
    smesh = next(m for m in j['meshes'] if m['name'] == 'KS2_shell')
    for p in smesh['primitives']:
        ac = acc[p['attributes']['POSITION']]
        for k in range(3):
            shell_min[k] = min(shell_min[k], ac['min'][k]); shell_max[k] = max(shell_max[k], ac['max'][k])

    mats = [m['name'] for m in j['materials']]
    livery_needed = ['sol_ivory', 'sol_orange', 'sol_cell', 'sol_alloy', 'sol_graphite', 'sol_tyre']
    hp_expected = {
        'hp_roof': (0.0, ks2['dims'][2] + 0.05, -0.15 * ks2['dims'][1]),
        'hp_front': (0.0, 0.55, ks2['dims'][1] / 2 + 0.05),
        'hp_rear': (0.0, 0.90, -ks2['dims'][1] / 2 - 0.05),
        'hp_bed': (0.0, ks2['dims'][2] - 0.1, -0.30 * ks2['dims'][1]),
        'hp_dock': (0.0, ks2['dims'][2] + 0.06, -0.25 * ks2['dims'][1]),
        'hp_sideL': (ks2['dims'][0] / 2 + 0.04, 0.95, -0.15 * ks2['dims'][1]),
        'hp_sideR': (-(ks2['dims'][0] / 2 + 0.04), 0.95, -0.15 * ks2['dims'][1]),
    }
    hp_err = {}
    for k, want in hp_expected.items():
        got = node_info.get(k, {}).get('t')
        hp_err[k] = None if got is None else max(abs(got[i] - want[i]) for i in range(3))

    kb = stub['bytes'] / 1024.0
    checks = [
        ('tris <= vehicle.maxTris (m14 45000)', stub['tris'] <= budgets['maxTris'], stub['tris'], budgets['maxTris']),
        ('tris <= m4 KS-2 target 34000', stub['tris'] <= 34000, stub['tris'], 34000),
        ('instanced tris <= 45000', inst_tris <= 45000, inst_tris, 45000),
        ('verts <= vehicle.maxVerts (55000)', stub['verts'] <= budgets['maxVerts'], stub['verts'], budgets['maxVerts']),
        ('size KB <= 4096', kb <= budgets['maxKB'], round(kb, 1), budgets['maxKB']),
        ('maxResPx <= 1024 (no images)', stub['max_res'] <= budgets['maxResPx'], stub['max_res'], budgets['maxResPx']),
        ('materials <= 16', len(mats) <= budgets['maxMats'], len(mats), budgets['maxMats']),
        ('texture RGBA MB <= 6', stub['tex_px'] * 4 / 1e6 <= budgets['maxImgMB'], round(stub['tex_px'] * 4 / 1e6, 3), budgets['maxImgMB']),
        ('all materials sol_*', all(m.startswith('sol_') for m in mats), mats, 'sol_*'),
        ('livery recolor keys present', all(k in mats for k in livery_needed), livery_needed, 'required'),
        ('wheel radius == RIDE 0.46 (<=0.4605)', 0.455 <= wr <= 0.4605, round(wr, 4), 0.46),
        ('track == 1.70', abs(track - ks2['track']) < 0.005, round(track, 3), ks2['track']),
        ('wheelbase == 1.90', abs(wheelbase - ks2['wheelbase']) < 0.005, round(wheelbase, 3), ks2['wheelbase']),
        ('axle height == 0.46', abs(axle_y - 0.46) < 0.003, round(axle_y, 3), 0.46),
        ('tyre touches ground (world min y == 0)', abs(world_min[1]) < 0.003, round(world_min[1], 4), 0.0),
        ('highest point <= ROOF-ish 1.70', world_max[1] <= 1.70, round(world_max[1], 3), 1.70),
        ('body shell W == 1.55', abs((shell_max[0] - shell_min[0]) - ks2['dims'][0]) < 0.004, round(shell_max[0] - shell_min[0], 4), ks2['dims'][0]),
        ('body shell L == 2.60', abs((shell_max[2] - shell_min[2]) - ks2['dims'][1]) < 0.004, round(shell_max[2] - shell_min[2], 4), ks2['dims'][1]),
        ('body shell top == 1.50', abs(shell_max[1] - ks2['dims'][2]) < 0.004, round(shell_max[1], 4), ks2['dims'][2]),
        ('4 wheelpivot_i + 4 instanced wheels', len(pivots) == 4 and sum(1 for k in node_info if k.startswith('KS2_tread_')) == 4, len(pivots), 4),
        ('hp_* hardpoints match m4 §8.3 formulas', all(v is not None and v < 0.002 for v in hp_err.values()), {k: (None if v is None else round(v, 4)) for k, v in hp_err.items()}, 0.002),
    ]
    ok_all = all(c[1] for c in checks)
    out = {
        'asset': os.path.basename(path), 'glb_bytes': stub['bytes'], 'glb_kb': round(kb, 1),
        'tris_unique_meshes': stub['tris'], 'tris_in_scene_instanced': inst_tris,
        'verts': stub['verts'], 'primitives': stub['prims'], 'meshes': [m['name'] for m in j['meshes']],
        'materials': mats, 'images': stub['images'], 'tex_rgba_mb': round(stub['tex_px'] * 4 / 1e6, 3),
        'world_bbox_gltf': {'min': [round(v, 3) for v in world_min], 'max': [round(v, 3) for v in world_max],
                            'size_xyz_up_forward': [round(world_max[i] - world_min[i], 3) for i in range(3)]},
        'shell_bbox_size': [round(shell_max[i] - shell_min[i], 4) for i in range(3)],
        'wheel_radius_local': round(wr, 4), 'track': round(track, 3), 'wheelbase': round(wheelbase, 3),
        'axle_y': round(axle_y, 3), 'wheelpivots': pivots, 'hardpoints': {k: node_info[k]['t'] for k in node_info if k.startswith('hp_')},
        'hardpoint_formula_err': {k: (None if v is None else round(v, 5)) for k, v in hp_err.items()},
        'budget_vehicle': budgets, 'm4_ks2_target_tris': 34000,
        'checks': [dict(name=c[0], ok=bool(c[1]), got=c[2], limit=c[3]) for c in checks],
        'verdict': 'PASS' if ok_all else 'FAIL',
    }
    Path(a.json).write_text(json.dumps(out, indent=1))
    print(f"{'check':52s} {'ok':4s} got -> limit")
    for c in checks:
        print(f"{c[0]:52s} {'PASS' if c[1] else 'FAIL':4s} {str(c[2])[:46]} -> {c[3]}")
    print(f"\nVERDICT {out['verdict']}: {os.path.basename(path)} {stub['tris']} tris (unique) / {inst_tris} instanced, "
          f"{stub['verts']} verts, {kb:.0f} KB, {len(mats)} mats, {stub['images']} images")
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()
