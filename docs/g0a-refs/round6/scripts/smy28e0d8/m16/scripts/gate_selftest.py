#!/usr/bin/env python3
"""Negative/positive self-test of tools/qa/glb_quality_gate.py on synthetic GLBs.

Builds a tiny valid quad GLB plus deliberately broken variants and asserts the
gate reports the expected check failures. Proves the gate is not a rubber stamp.
Run from anywhere: python3 .ultramath/smy28e0d8/m16/scripts/gate_selftest.py
"""
import importlib.util
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
TMP = os.path.join(ROOT, 'audits', 'selftest')
os.makedirs(TMP, exist_ok=True)

spec = importlib.util.spec_from_file_location('gate', os.path.join(REPO, 'tools', 'qa', 'glb_quality_gate.py'))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def build_glb(path, pos, idx, nrm=None, uv=None, matname='test_mat', nodename='test_node'):
    pos = np.asarray(pos, dtype='<f4')
    idx = np.asarray(idx, dtype='<u2').ravel()
    parts = []
    views = []
    accs = []
    off = 0

    def add(arr, target=None):
        nonlocal off
        b = arr.tobytes()
        pad = (-len(b)) % 4
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), **({'target': target} if target else {})})
        parts.append(b + b'\x00' * pad)
        off += len(b) + pad
        return len(views) - 1

    vp = add(pos, 34962)
    accs.append({'bufferView': vp, 'componentType': 5126, 'count': int(len(pos)), 'type': 'VEC3',
                 'min': [float(x) for x in pos.min(axis=0)], 'max': [float(x) for x in pos.max(axis=0)]})
    a_pos = 0
    attrs = {'POSITION': a_pos}
    if nrm is not None:
        nrm = np.asarray(nrm, dtype='<f4')
        vn = add(nrm, 34962)
        accs.append({'bufferView': vn, 'componentType': 5126, 'count': int(len(nrm)), 'type': 'VEC3'})
        attrs['NORMAL'] = len(accs) - 1
    if uv is not None:
        uv = np.asarray(uv, dtype='<f4')
        vu = add(uv, 34962)
        accs.append({'bufferView': vu, 'componentType': 5126, 'count': int(len(uv)), 'type': 'VEC2'})
        attrs['TEXCOORD_0'] = len(accs) - 1
    vi = add(idx, 34963)
    accs.append({'bufferView': vi, 'componentType': 5123, 'count': int(len(idx)), 'type': 'SCALAR'})
    a_idx = len(accs) - 1
    j = {
        'asset': {'version': '2.0', 'generator': 'm16 selftest'},
        'scene': 0,
        'scenes': [{'nodes': [0]}],
        'nodes': [{'name': nodename, 'mesh': 0}],
        'meshes': [{'name': 'test_mesh', 'primitives': [{'attributes': attrs, 'indices': a_idx, 'material': 0}]}],
        'materials': [{'name': matname, 'pbrMetallicRoughness': {'baseColorFactor': [0.5, 0.5, 0.5, 1]}}],
        'accessors': accs,
        'bufferViews': views,
        'buffers': [{'byteLength': off}],
    }
    jb = json.dumps(j, separators=(',', ':')).encode()
    jb += b' ' * ((-len(jb)) % 4)
    bb = b''.join(parts)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<II', len(jb), 0x4E4F534A)); f.write(jb)
        f.write(struct.pack('<II', len(bb), 0x004E4942)); f.write(bb)


# base: a closed tetrahedron (4 verts, 4 tris) -> boundary 0, manifold, consistent
POS = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]]
IDX = [0, 2, 1, 0, 1, 3, 0, 3, 2, 1, 2, 3]
NRM = [[-1, -1, -1], [1, 1, -1], [-1, 1, 1], [1, -1, 1]]
base = os.path.join(TMP, 'selftest_base.glb')
build_glb(base, POS, IDX, NRM)

tests = []
def case(name, expect_fail=None):
    def deco(fn):
        tests.append((name, fn, expect_fail))
        return fn
    return deco

@case('identical', [])
def t_ident():
    return base

@case('bbox_shift', ['parity_bbox', 'parity_origin'])
def t_bbox():
    p = os.path.join(TMP, 'c_bbox.glb')
    build_glb(p, (np.array(POS, dtype=float) + [0.1, 0, 0]).tolist(), IDX, NRM)
    return p

@case('degenerate_tri', ['geo_degenerate'])
def t_degen():
    p = os.path.join(TMP, 'c_degen.glb')
    pos = POS + [[2, 0, 0], [3, 0, 0], [4, 0, 0]]
    build_glb(p, pos, IDX + [4, 5, 6], NRM + [[0, 1, 0]] * 3)
    return p

@case('material_rename', ['parity_materials'])
def t_mat():
    p = os.path.join(TMP, 'c_mat.glb')
    build_glb(p, POS, IDX, NRM, matname='other_mat')
    return p

@case('node_rename', ['parity_nodes'])
def t_node():
    p = os.path.join(TMP, 'c_node.glb')
    build_glb(p, POS, IDX, NRM, nodename='other_node')
    return p

@case('open_boundary', ['geo_boundary'])
def t_bnd():
    p = os.path.join(TMP, 'c_bnd.glb')
    build_glb(p, POS, IDX[:9], NRM)
    return p

@case('flipped_normals', ['geo_flipped_normals'])
def t_flip():
    p = os.path.join(TMP, 'c_flip.glb')
    build_glb(p, POS, IDX, [[-x for x in n] for n in NRM])
    return p

@case('floating_island_above', ['geo_floating_comps'])
def t_float():
    p = os.path.join(TMP, 'c_float.glb')
    # second tetrahedron hovering 3 m directly above the first (same x/z plan bbox)
    pos = POS + [[0.2, 3.0, 0.2], [1.2, 3.0, 0.2], [0.2, 4.0, 0.2], [0.2, 3.0, 1.2]]
    build_glb(p, pos, IDX + [4, 6, 5, 4, 5, 7, 4, 7, 6, 5, 6, 7], NRM + NRM)
    return p

@case('detached_beside_not_hovering', ['parity_bbox', 'parity_origin'])
def t_float2():
    p = os.path.join(TMP, 'c_float2.glb')
    # separate solid 5 m to the side: unattached but NOT hovering (plan bbox disjoint) -> only parity fails
    pos = POS + [[5, 0, 0], [6, 0, 0], [5, 1, 0], [5, 0, 1]]
    build_glb(p, pos, IDX + [4, 6, 5, 4, 5, 7, 4, 7, 6, 5, 6, 7], NRM + NRM)
    return p

@case('bad_index', ['glb_valid'])
def t_idx():
    p = os.path.join(TMP, 'c_idx.glb')
    build_glb(p, POS, IDX[:-1] + [99], NRM)
    return p

@case('duplicate_faces', ['geo_duplicate_faces'])
def t_dup():
    p = os.path.join(TMP, 'c_dup.glb')
    build_glb(p, POS, IDX + IDX[:3], NRM)
    return p

@case('truncated', ['glb_valid'])
def t_trunc():
    p = os.path.join(TMP, 'c_trunc.glb')
    b = open(base, 'rb').read()
    open(p, 'wb').write(b[:60])
    return p

@case('three_missing_file', ['glb_valid'])
def t_empty():
    p = os.path.join(TMP, 'c_empty.glb')
    open(p, 'wb').write(b'')
    return p

fails = 0
rows = []
for name, fn, expect in tests:
    cand = fn()
    r = gate.run_gate(cand, base, repo=REPO, use_three=False, verbose=False)
    got = set(r.get('failed', []))
    ok = (r['status'] == 'RETURN') if expect else (r['status'] == 'PASS')
    if expect:
        ok = ok and all(x in got for x in expect)
    if not ok:
        fails += 1
    rows.append(dict(case=name, status=r['status'], failed=sorted(got), expected=expect, ok=ok))
    print('%-18s %-6s failed=%s expected=%s %s' % (name, r['status'], sorted(got), expect, 'OK' if ok else 'MISMATCH'))
out = os.path.join(ROOT, 'audits', 'gate_selftest.json')
json.dump(dict(cases=rows, pass_=fails == 0), open(out, 'w'), indent=1)
print('GATE_SELFTEST', 'PASS' if fails == 0 else 'FAIL', '(%d/%d cases)' % (len(tests) - fails, len(tests)))
sys.exit(0 if fails == 0 else 1)
