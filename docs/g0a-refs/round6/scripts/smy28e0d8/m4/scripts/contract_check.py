#!/usr/bin/env python3
"""Mirror the astronaut-specific checks of docs/GDD/canon/verify_asset_code_contracts.py
(C05/C06/C27/C28/C29) against the rework GLBs, since public/assets is left untouched."""
import json, re, struct, sys, math
def load(path):
    d = open(path, 'rb').read(); clen, ct = struct.unpack('<II', d[12:20])
    return d, json.loads(d[20:20 + clen])
def bbox_of(d, j):
    acc = j['accessors']; nodes = j['nodes']
    mn = [1e30]*3; mx = [-1e30]*3
    for n in nodes:
        if 'mesh' not in n: continue
        t = n.get('translation', [0, 0, 0])
        for m in [j['meshes'][n['mesh']]]:
            for p in m['primitives']:
                a = acc[p['attributes']['POSITION']]
                for i in range(3):
                    mn[i] = min(mn[i], t[i] + a['min'][i]); mx[i] = max(mx[i], t[i] + a['max'][i])
    return mn, mx
ok = True
def chk(cond, tag, detail):
    global ok
    ok &= bool(cond)
    print(('PASS ' if cond else 'FAIL ') + tag + ': ' + detail)
for name in ['astronaut', 'optimus_bot', 'drone']:
    d, j = load(sys.argv[1] % name if '%s' in sys.argv[1] else None)
    nodes = j.get('nodes', []); mats = sorted(m.get('name') for m in j.get('materials', []))
    roots = [nodes[i].get('name') for i in j['scenes'][0]['nodes']]
    mn, mx = bbox_of(d, j)
    names = [n.get('name') for n in nodes]
    san = [re.sub(r'[\[\]\.:\/]', '', x) for x in names]
    dups = sorted({x for x in san if san.count(x) > 1})
    chk(not dups, name + ' C05 sanitize', f'nodes={len(names)} dup_after_sanitize={dups}')
    texmats = {i for i, m in enumerate(j['materials']) if 'baseColorTexture' in m.get('pbrMetallicRoughness', {})}
    bad = []
    for n in nodes:
        if 'mesh' not in n: continue
        for p in j['meshes'][n['mesh']]['primitives']:
            a = p['attributes']
            if 'POSITION' not in a or 'NORMAL' not in a or 'indices' not in p: bad.append((n['name'], 'attr'))
            if p.get('material') is None: bad.append((n['name'], 'mat'))
            if p.get('material') in texmats and 'TEXCOORD_0' not in a: bad.append((n['name'], 'uv'))
    chk(not bad, name + ' C28 primitives', f'prims={sum(len(j["meshes"][n["mesh"]]["primitives"]) for n in nodes if "mesh" in n)} bad={bad}')
    if name == 'astronaut':
        base_mats = {'acc_orange', 'dark_panel', 'glass_pane', 'hull_warm', 'hull_white', 'light_cyan', 'steel', 'visor_gold'}
        h = mx[2] - mn[2]  # glTF Y-up: height is Y index 1 actually
        h = mx[1] - mn[1]
        chk('astronaut' in roots and len(nodes) == 101 and len(j.get('meshes', [])) == 100
            and set(mats) == base_mats and abs(h - 1.89) <= 0.02 and abs(mn[1]) <= 0.01,
            'astronaut C06', f'roots={roots} nodes={len(nodes)} meshes={len(j["meshes"])} mats={mats} height={h:.4f} minY={mn[1]:.4f}')
    chk('KHR_materials_emissive_strength' in j.get('extensionsUsed', []), name + ' C29 emissive ext',
        str(j.get('extensionsUsed')))
print('CONTRACT_CHECK', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
