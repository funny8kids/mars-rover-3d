# GLB JSON-level parity: baseline (public/assets) vs candidate (out/).
# usage: python3 parity_check.py <repo_root>
import json, struct, sys, os, hashlib

def load(p):
    d = open(p, 'rb').read()
    clen, _ = struct.unpack('<II', d[12:20])
    return json.loads(d[20:20+clen]), d

def sig_nodes(j):
    out = {}
    for x in j['nodes']:
        key = x.get('name')
        out[key] = dict(t=x.get('translation'), r=x.get('rotation'), s=x.get('scale'),
                        mesh=j['meshes'][x['mesh']]['name'] if 'mesh' in x else None,
                        children=sorted(j['nodes'][c].get('name') for c in x.get('children', [])))
    return out

def prim_mats(j):
    out = {}
    for x in j['nodes']:
        if 'mesh' not in x: continue
        m = j['meshes'][x['mesh']]
        out[x['name']] = sorted(j['materials'][p['material']]['name'] for p in m['primitives'] if 'material' in p)
    return out

ROOT = sys.argv[1]
HERE = os.path.join(ROOT, '.ultramath/smy28e0d8/m6')
NAMES = ['greenhouse', 'hab_link', 'habitat_dome', 'production_tent', 'hub_plaza']
res = {}
for name in NAMES:
    a, da = load(os.path.join(ROOT, 'public/assets', name + '.glb'))
    b, db = load(os.path.join(HERE, 'out', name + '.glb'))
    na, nb = sig_nodes(a), sig_nodes(b)
    r = dict(baseline_sha=hashlib.sha256(da).hexdigest()[:16], out_sha=hashlib.sha256(db).hexdigest()[:16],
             bytes_before=len(da), bytes_after=len(db),
             node_names_same=sorted(na) == sorted(nb),
             nodes_added=sorted(set(nb) - set(na)), nodes_missing=sorted(set(na) - set(nb)),
             material_names_same=sorted(m['name'] for m in a['materials']) == sorted(m['name'] for m in b['materials']),
             materials_before=len(a['materials']), materials_after=len(b['materials']),
             images_before=len(a.get('images', [])), images_after=len(b.get('images', [])),
             extensions_before=a.get('extensionsUsed'), extensions_after=b.get('extensionsUsed'),
             hierarchy_same=all(na[k]['children'] == nb[k]['children'] for k in na if k in nb),
             mesh_names_same=sorted(na[k]['mesh'] for k in na if na[k]['mesh']) == sorted(nb[k]['mesh'] for k in nb if nb[k]['mesh']))
    # transform differences
    moved = []
    maxnoise = 0.0
    for k in na:
        if k not in nb: continue
        delta = 0.0
        for f in ('t', 'r', 's'):
            va, vb = na[k][f], nb[k][f]
            if va == vb: continue
            if va and vb:
                delta = max(delta, max(abs(x - y) for x, y in zip(va, vb)))
            else:
                delta = 1e9
        if delta > 1e-4:
            moved.append(k)
        elif delta > 0:
            maxnoise = max(maxnoise, delta)
    r['nodes_with_transform_changes'] = moved
    r['transform_float_noise_max'] = round(maxnoise, 8)
    pm_a, pm_b = prim_mats(a), prim_mats(b)
    r['prim_material_changes'] = sorted(k for k in pm_a if pm_a[k] != pm_b.get(k))
    # material property parity by name
    ma = {m['name']: m for m in a['materials']}
    mb = {m['name']: m for m in b['materials']}
    def norm(x):
        if isinstance(x, float): return round(x, 5)
        if isinstance(x, list): return [norm(i) for i in x]
        if isinstance(x, dict): return {kk: norm(vv) for kk, vv in x.items()}
        return x
    r['material_prop_diffs'] = sorted(k for k in ma if norm(ma[k]) != norm(mb.get(k)))
    res[name] = r
json.dump(res, open(os.path.join(HERE, 'audits', 'parity.json'), 'w'), indent=1)
for name, r in res.items():
    print(name, 'nodes', r['node_names_same'], 'mats', r['material_names_same'], 'hier', r['hierarchy_same'],
          'mesh', r['mesh_names_same'], 'img', r['images_before'], '->', r['images_after'],
          'moved', len(r['nodes_with_transform_changes']), 'primdiff', r['prim_material_changes'],
          'matdiff', r['material_prop_diffs'])
