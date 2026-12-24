#!/usr/bin/env python3
"""audit_mule.py — before/after budget + contract audit for the A8 M-2 Mule GLBs.

Stdlib only. Replicates docs/GDD-refs/m14/glb_art_audit.py & art_budget_check.py
counters (mesh-definition tris/verts, materials, images, raw RGBA texture MB)
and additionally reports instance-weighted triangles/verts (6 shared wheel
nodes, 3 shared cargo-pod nodes) and a world-space bbox through the glTF node
hierarchy.  Run from this directory:
    python3 audit_mule.py
"""
import json, math, os, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE / "out"
AUDIT = HERE / "audit"
AUDIT.mkdir(exist_ok=True)


def glb_json(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', data[:12])
    clen, ctype = struct.unpack('<II', data[12:20])
    return data, json.loads(data[20:20 + clen]), 20 + clen + 8


def image_dims(b):
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return (*struct.unpack('>II', b[16:24]), 'png')
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xff:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack('>HH', b[i + 5:i + 9])
                return (w, h, 'jpg')
            L = struct.unpack('>H', b[i + 2:i + 4])[0]
            i += 2 + L
    return (0, 0, '?')


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_matrix(n):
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
    M = [[R[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]
    return M


def xform(M, p):
    return [sum(M[i][j] * p[j] for j in range(3)) + M[i][3] for i in range(3)]


def inspect(path):
    data, j, boff = glb_json(path)
    acc = j.get('accessors', [])
    bvs = j.get('bufferViews', [])
    meshes = j.get('meshes', [])
    nodes = j.get('nodes', [])
    tris_mesh = []
    verts_mesh = []
    prims = 0
    for m in meshes:
        t = v = 0
        for p in m.get('primitives', []):
            prims += 1
            if 'indices' in p:
                t += acc[p['indices']]['count'] // 3
            else:
                pos = p.get('attributes', {}).get('POSITION')
                t += (acc[pos]['count'] // 3) if pos is not None else 0
            pos = p.get('attributes', {}).get('POSITION')
            if pos is not None:
                v += acc[pos]['count']
        tris_mesh.append(t)
        verts_mesh.append(v)
    # instance-weighted counts
    tris_inst = verts_inst = 0
    for n in nodes:
        if 'mesh' in n:
            tris_inst += tris_mesh[n['mesh']]
            verts_inst += verts_mesh[n['mesh']]
    # textures (same metric as m14: w*h*4 raw RGBA)
    img_bytes = tex_px = max_res = 0
    for im in j.get('images', []):
        v = bvs[im['bufferView']]
        b = data[boff + v.get('byteOffset', 0): boff + v.get('byteOffset', 0) + v['byteLength']]
        w, h, fmt = image_dims(b)
        img_bytes += v['byteLength']
        tex_px += w * h
        max_res = max(max_res, w, h)
    mats = [m.get('name', '') for m in j.get('materials', [])]
    # world bbox + node world translations
    world = {}
    def walk(i, parent):
        n = nodes[i]
        M = mat_mul(parent, node_matrix(n))
        world[i] = (n.get('name', ''), M)
        for c in n.get('children', []):
            walk(c, M)
    roots = set(range(len(nodes))) - {c for n in nodes for c in n.get('children', [])}
    I = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r in roots:
        walk(r, I)
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        M = world[i][1]
        for p in meshes[n['mesh']].get('primitives', []):
            a = acc[p['attributes']['POSITION']]
            if 'min' not in a:
                continue
            for x in (a['min'][0], a['max'][0]):
                for y in (a['min'][1], a['max'][1]):
                    for z in (a['min'][2], a['max'][2]):
                        w = xform(M, [x, y, z])
                        for k in range(3):
                            mn[k] = min(mn[k], w[k])
                            mx[k] = max(mx[k], w[k])
    name_at = {n.get('name', ''): i for i, n in enumerate(nodes)}
    trans = {}
    for nm, i in name_at.items():
        M = world[i][1]
        trans[nm] = [round(M[k][3], 4) for k in range(3)]
    # parent map
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[nodes[c].get('name', '')] = n.get('name', '')
    return dict(
        file=os.path.basename(path), path=str(path), bytes=len(data), kb=round(len(data) / 1024, 1),
        tris_mesh_defs=tris_mesh, tris_mesh_defs_sum=sum(tris_mesh), tris_instanced=tris_inst,
        verts_mesh_defs=sum(verts_mesh), verts_instanced=verts_inst,
        prims=prims, mesh_count=len(meshes), mesh_nodes=sum(1 for n in nodes if 'mesh' in n),
        node_count=len(nodes), materials=len(mats), mat_names=sorted(mats),
        images=len(j.get('images', [])), img_bytes=img_bytes, img_mb_raw=round(tex_px * 4 / 1e6, 3),
        max_res=max_res, animations=len(j.get('animations', [])),
        bbox_gltf={'min': [round(v, 4) for v in mn], 'max': [round(v, 4) for v in mx],
                   'dims': [round(mx[k] - mn[k], 4) for k in range(3)]},
        node_world_translation=trans, parent=parent,
        has_skins=bool(j.get('skins')),
    )


def budget_check(st, b):
    v = []
    if st['tris_mesh_defs_sum'] > b['maxTris']:
        v.append('tris %d>%d' % (st['tris_mesh_defs_sum'], b['maxTris']))
    if st['verts_mesh_defs'] > b['maxVerts']:
        v.append('verts %d>%d' % (st['verts_mesh_defs'], b['maxVerts']))
    if st['kb'] > b['maxKB']:
        v.append('kb %.0f>%d' % (st['kb'], b['maxKB']))
    if st['max_res'] > b['maxResPx']:
        v.append('res %d>%d' % (st['max_res'], b['maxResPx']))
    if st['materials'] > b['maxMats']:
        v.append('mats %d>%d' % (st['materials'], b['maxMats']))
    if st['img_mb_raw'] > b['maxImgMB']:
        v.append('tex %.1f>%d' % (st['img_mb_raw'], b['maxImgMB']))
    return {'ok': not v, 'violations': v}


# --- load repo golden data ---
budgets = json.load(open(REPO / 'docs/GDD-refs/m14/budgets_3a.json'))
vb = budgets['per_asset_classes']['vehicle']
rig = json.load(open(REPO / 'docs/GDD-refs/m4/riglab-data.json'))
m2 = rig['vehicles']['m2']
m4 = {
    'model': m2['model'], 'dims': m2['dims'], 'wheelbase': m2['wheelbase'], 'track': m2['track'],
    'wheels': m2['wheels'], 'cargoBase': m2['cargoBase'], 'slotCaps': m2['slotCaps'],
    'slotPoints': sum(m2['slotCaps'].values()),
    'spec': m2['spec'], 'tri_target_lod0_m14': 42000, 'tri_target_lod1_m14': 12600,
    'budget_vehicle': vb,
}
missing = []
for k, want in [('model', 'sol_mule'), ('wheelbase', 3.2), ('track', 2.3), ('wheels', 6),
                ('cargoBase', 420)]:
    if m2[k] != want:
        missing.append('%s %r != %r' % (k, m2[k], want))
if m2['dims'] != [2.2, 5.4, 2.1]:
    missing.append('dims %r' % (m2['dims'],))
if sum(m2['slotCaps'].values()) != 9:
    missing.append('slotPoints %d != 9' % sum(m2['slotCaps'].values()))

# --- before state ---
before = {
    'asset': 'M-2 Mule / sol_mule', 'public_asset': str(REPO / 'public/assets/sol_mule.glb'),
    'public_asset_exists': (REPO / 'public/assets/sol_mule.glb').exists(),
    'before': {'exists': False, 'bytes': 0, 'tris': 0, 'note': 'new G0-a asset; no shipped GLB to replace'},
    'm4_contract': m4, 'm4_contract_missing_fields': missing,
    'repo_audit_reference': {},
}
for ref in ('sol_truck', 'sol_rover'):
    p = REPO / 'public/assets' / (ref + '.glb')
    if p.exists():
        st = inspect(p)
        before['repo_audit_reference'][ref] = {
            'bytes': st['bytes'], 'tris_mesh_defs': st['tris_mesh_defs_sum'],
            'tris_instanced': st['tris_instanced'], 'verts_mesh_defs': st['verts_mesh_defs'],
            'materials': st['materials'], 'images': st['images'], 'img_mb_raw': st['img_mb_raw'],
            'bbox_gltf_dims': st['bbox_gltf']['dims'],
        }
# expected m14 REPORT numbers for cross-check of this parser
before['parser_crosscheck'] = {
    'sol_truck_reported_m14_tris': 32720,
    'sol_truck_parser_tris': before['repo_audit_reference'].get('sol_truck', {}).get('tris_mesh_defs'),
    'sol_rover_reported_m14_tris': 58456,
    'sol_rover_parser_tris': before['repo_audit_reference'].get('sol_rover', {}).get('tris_mesh_defs'),
}
(AUDIT / 'sol_mule_before.json').write_text(json.dumps(before, ensure_ascii=False, indent=1))

# --- after audits ---
after = {'asset': 'M-2 Mule / sol_mule', 'm4_contract': m4, 'files': {}}
for nm in ('sol_mule', 'sol_mule_lod1', 'sol_mule_deployed'):
    p = OUT / (nm + '.glb')
    if not p.exists():
        after['files'][nm] = {'missing': True}
        continue
    st = inspect(p)
    st['budget'] = budget_check(st, vb)
    if nm == 'sol_mule':
        # instance-weighted envelopes: true drawn triangles must also fit 45k / 42k
        st['budget']['instanced_within_45k'] = st['tris_instanced'] <= 45000
        st['budget']['instanced_within_42k_target'] = st['tris_instanced'] <= 42000
        # contract checks
        piv = {k: v for k, v in st['node_world_translation'].items() if k.startswith('wheelpivot_')}
        want_piv = {'wheelpivot_%d' % i: [round(-1.15 if i % 2 == 0 else 1.15, 4),
                                         0.54, round(-(i // 2 - 1) * 1.60, 4)] for i in range(6)}
        slots = sorted(k for k in st['node_world_translation'] if k.startswith('hp_slot_'))
        anchors = sorted(k for k in st['node_world_translation']
                         if k.startswith('hp_') and not k.startswith('hp_slot_'))
        chain_ok = (st['parent'].get('crane_boom_pivot') == 'crane_turret' and
                    st['parent'].get('crane_jib_pivot') == 'crane_boom_pivot' and
                    st['parent'].get('crane_hook') == 'crane_jib_pivot')
        st['contract'] = {
            'wheelpivots_exact': piv == want_piv, 'wheelpivots': piv, 'wheelpivots_expected': want_piv,
            'slot_anchors': slots, 'slot_anchor_count': len(slots),
            'slots_expected': 9, 'slots_ok': len(slots) == 9,
            'hardpoint_anchors': anchors, 'hardpoint_anchor_count': len(anchors),
            'crane_chain_ok': chain_ok,
            'crane_nodes': {k: st['node_world_translation'].get(k) for k in
                            ('crane_turret', 'crane_boom_pivot', 'crane_jib_pivot', 'crane_hook')},
            'material_names_sol_prefix': all(m.startswith('sol_') for m in st['mat_names']),
            'images_zero': st['images'] == 0,
        }
    after['files'][nm] = st
(AUDIT / 'sol_mule_after.json').write_text(json.dumps(after, ensure_ascii=False, indent=1))

# --- summary table for terminal ---
print('BEFORE: public/assets/sol_mule.glb exists =', before['public_asset_exists'])
print('parser crosscheck: sol_truck %s (m14 says 32720)  sol_rover %s (m14 says 58456)' % (
    before['parser_crosscheck']['sol_truck_parser_tris'],
    before['parser_crosscheck']['sol_rover_parser_tris']))
for nm, st in after['files'].items():
    if st.get('missing'):
        print(nm, 'MISSING'); continue
    print('%-18s bytes=%-8d kb=%-7.1f mesh_tris=%-6d inst_tris=%-6d mesh_verts=%-6d inst_verts=%-6d mats=%-2d imgs=%d bbox=%s budget=%s' % (
        nm, st['bytes'], st['kb'], st['tris_mesh_defs_sum'], st['tris_instanced'],
        st['verts_mesh_defs'], st['verts_instanced'], st['materials'], st['images'],
        st['bbox_gltf']['dims'], st['budget']))
m = after['files']['sol_mule']
print('contract:', json.dumps(m['contract'], ensure_ascii=False)[:700])
print('wrote', AUDIT / 'sol_mule_before.json', AUDIT / 'sol_mule_after.json')
