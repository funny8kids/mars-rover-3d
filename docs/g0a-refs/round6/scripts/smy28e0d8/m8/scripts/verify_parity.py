#!/usr/bin/env python3
"""Parity report baseline vs out for the 5 WP-M6 assets (pure python, no Blender)."""
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbpatch as GP

def summarize(path):
    j, b = GP.read_glb(path)
    WM = GP.node_world_matrices(j)
    info = {}
    info['bytes'] = os.path.getsize(path)
    info['nodes'] = [(n.get('name'), tuple(round(x, 6) for x in n.get('translation', [0, 0, 0])),
                      tuple(round(x, 6) for x in n.get('rotation', [0, 0, 0, 1])),
                      tuple(round(x, 6) for x in n.get('scale', [1, 1, 1])),
                      tuple(n.get('children', []))) for n in j['nodes']]
    info['node_names'] = [n.get('name') for n in j['nodes']]
    info['materials'] = [(m.get('name'), hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:12]) for m in j.get('materials', [])]
    info['images'] = [hashlib.sha256(bytes(b[v.get('byteOffset', 0): v.get('byteOffset', 0) + v['byteLength']])).hexdigest()[:12]
                      if (v := j['bufferViews'][im['bufferView']]) is not None else None for im in j.get('images', [])]
    info['textures'] = j.get('textures', [])
    info['samplers'] = j.get('samplers', [])
    info['extensionsUsed'] = j.get('extensionsUsed', [])
    # per-node: material names + triangulated world bbox
    mats = [m.get('name') for m in j.get('materials', [])]
    nm = {}; tris = 0; verts = 0
    mn = np.array([1e9] * 3); mx = np.array([-1e9] * 3)
    node_bbox = {}
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n: continue
        prims = j['meshes'][n['mesh']]['primitives']
        nmat = sorted(mats[p['material']] for p in prims)
        nm[n['name']] = nmat
        M = WM[i]
        b0 = np.array([1e9] * 3); b1 = np.array([-1e9] * 3)
        for p in prims:
            pos = GP.accessor_array(j, b, p['attributes']['POSITION']).astype(float)
            idx = GP.accessor_array(j, b, p['indices']).reshape(-1)
            w = (pos @ GP.C.T) @ M[:3, :3].T + M[:3, 3]
            tris += len(idx) // 3; verts += len(pos)
            b0 = np.minimum(b0, w.min(0)); b1 = np.maximum(b1, w.max(0))
        node_bbox[n['name']] = (b0, b1)
        mn = np.minimum(mn, b0); mx = np.maximum(mx, b1)
    info['node_mats'] = nm
    info['tris'] = tris; info['verts'] = verts
    info['bbox'] = (mn, mx); info['node_bbox'] = node_bbox
    info['has_uv'] = {}
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n: continue
        info['has_uv'][n['name']] = all('TEXCOORD_0' in p['attributes'] for p in j['meshes'][n['mesh']]['primitives'])
    return info

pairs = [('tank_farm',), ('cryo_tank',), ('lox_stand',), ('portable_generator',), ('pipe_kit',)]
out = {}
ok_all = True
for (name,) in pairs:
    a = summarize(f'../../../public/assets/{name}.glb')
    c = summarize(f'out/{name}.glb')
    r = {}
    r['node_names_equal'] = a['node_names'] == c['node_names']
    r['node_trs_equal'] = a['nodes'] == c['nodes']
    r['materials_equal'] = a['materials'] == c['materials']
    r['images_equal'] = a['images'] == c['images']
    r['textures_equal'] = a['textures'] == c['textures']
    r['extensions_equal'] = a['extensionsUsed'] == c['extensionsUsed']
    r['node_mats_equal'] = a['node_mats'] == c['node_mats']
    r['tris'] = (a['tris'], c['tris'])
    r['verts'] = (a['verts'], c['verts'])
    r['bbox_before'] = [a['bbox'][0].round(4).tolist(), a['bbox'][1].round(4).tolist()]
    r['bbox_after'] = [c['bbox'][0].round(4).tolist(), c['bbox'][1].round(4).tolist()]
    r['bbox_delta'] = [np.round(c['bbox'][0] - a['bbox'][0], 4).tolist(), np.round(c['bbox'][1] - a['bbox'][1], 4).tolist()]
    # nodes whose world bbox changed
    ch = []
    for k in a['node_bbox']:
        d0 = np.abs(a['node_bbox'][k][0] - c['node_bbox'][k][0]); d1 = np.abs(a['node_bbox'][k][1] - c['node_bbox'][k][1])
        if max(d0.max(), d1.max()) > 0.011:
            ch.append((k, round(float(max(d0.max(), d1.max())), 3)))
    r['nodes_bbox_changed'] = len(ch)
    r['nodes_bbox_changed_list'] = ch[:20]
    r['has_uv_equal'] = a['has_uv'] == c['has_uv']
    allok = all(r[k] for k in ('node_names_equal', 'node_trs_equal', 'materials_equal', 'images_equal', 'textures_equal', 'extensions_equal', 'node_mats_equal', 'has_uv_equal'))
    r['STRUCT_OK'] = allok
    ok_all &= allok
    out[name] = r
    print(f"{name:20s} STRUCT={'OK' if allok else 'FAIL'} tris {a['tris']}->{c['tris']} verts {a['verts']}->{c['verts']}")
    print(f"   bbox delta {r['bbox_delta']}  nodes_bbox_changed {r['nodes_bbox_changed']} {ch[:6]}")
    for k in ('node_names_equal', 'node_trs_equal', 'materials_equal', 'images_equal', 'textures_equal', 'extensions_equal', 'node_mats_equal', 'has_uv_equal'):
        if not r[k]: print('   FAIL', k)
json.dump(out, open('audits/parity.json', 'w'), indent=1, default=str)
print('PARITY_ALL_STRUCT_OK', ok_all)
