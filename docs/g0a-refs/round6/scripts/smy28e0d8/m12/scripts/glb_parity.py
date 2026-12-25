#!/usr/bin/env python3
"""GLB parity check: baseline vs candidate.
Checks node names, material names/params, world bbox, root origin, image pixel equality (pixel hash),
primitive attributes, tris/verts. Usage: python3 scripts/glb_parity.py baseline.glb candidate.glb [--json out.json]
"""
import json, struct, sys, hashlib, io
import numpy as np
from PIL import Image

def load(path):
    d = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    boff = 20 + clen + 8
    binc = d[boff:]
    return j, binc, len(d)

def img_px(j, binc, i):
    im = j['images'][i]
    v = j['bufferViews'][im['bufferView']]
    b = binc[v.get('byteOffset', 0): v.get('byteOffset', 0) + v['byteLength']]
    arr = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))
    return arr

def accessor_data(j, binc, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    ct = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(binc, dtype=ct, count=a['count'] * nc, offset=off).reshape(a['count'], nc)

def world_bbox(j, binc):
    # compute world bbox via node hierarchy matrices (TRS)
    mn = np.array([1e9] * 3); mx = -mn
    def quat_mat(q):
        x, y, z, w = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    def walk(ni, M):
        nonlocal mn, mx
        nd = j['nodes'][ni]
        t = np.eye(4)
        if 'matrix' in nd:
            t = np.array(nd['matrix']).reshape(4, 4).T
        else:
            if 'rotation' in nd:
                t[:3, :3] = quat_mat(nd['rotation'])
            if 'scale' in nd:
                t[:3, :3] = t[:3, :3] * np.array(nd['scale'])
            if 'translation' in nd:
                t[:3, 3] = nd['translation']
        M2 = M @ t
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']:
                P = accessor_data(j, binc, p['attributes']['POSITION']).astype(float)
                P = (M2[:3, :3] @ P.T).T + M2[:3, 3]
                mn = np.minimum(mn, P.min(0)); mx = np.maximum(mx, P.max(0))
        for c in nd.get('children', []):
            walk(c, M2)
    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    return mn, mx

def summarize(path):
    j, binc, nbytes = load(path)
    nodes = [n.get('name') for n in j.get('nodes', [])]
    mats = j.get('materials', [])
    tris = verts = prims = 0
    attrs_bad = 0
    for m in j.get('meshes', []):
        for p in m['primitives']:
            prims += 1
            pos = j['accessors'][p['attributes']['POSITION']]['count']
            verts += pos
            tris += (j['accessors'][p['indices']]['count'] // 3) if 'indices' in p else pos // 3
            if 'NORMAL' not in p['attributes'] or 'indices' not in p: attrs_bad += 1
    return dict(bytes=nbytes, nodes=nodes, mats=mats, tris=tris, verts=verts, prims=prims,
                attrs_bad=attrs_bad, j=j, binc=binc, nimages=len(j.get('images', [])))

def main():
    a_path, b_path = sys.argv[1], sys.argv[2]
    outj = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == '--json' else None
    A = summarize(a_path); B = summarize(b_path)
    rep = {}
    rep['file_a'] = a_path; rep['file_b'] = b_path
    rep['bytes'] = [A['bytes'], B['bytes']]
    rep['tris'] = [A['tris'], B['tris']]; rep['verts'] = [A['verts'], B['verts']]
    rep['prims'] = [A['prims'], B['prims']]; rep['attrs_bad'] = [A['attrs_bad'], B['attrs_bad']]
    rep['node_names_same'] = A['nodes'] == B['nodes']
    rep['node_names_only_a'] = sorted(set(A['nodes']) - set(B['nodes']))
    rep['node_names_only_b'] = sorted(set(B['nodes']) - set(A['nodes']))
    rep['node_order_same'] = A['nodes'] == B['nodes']
    rep['mat_names'] = [[m.get('name') for m in A['mats']], [m.get('name') for m in B['mats']]]
    rep['mat_names_same'] = sorted(m.get('name') for m in A['mats']) == sorted(m.get('name') for m in B['mats'])
    rep['mat_order_same'] = [m.get('name') for m in A['mats']] == [m.get('name') for m in B['mats']]
    # material params compare ignoring texture index remap: normalize texture refs by image name
    def mat_norm(j, m):
        def tex(t):
            if not isinstance(t, dict) or 'index' not in t: return t
            ti = t['index']
            tx = j.get('textures', [])[ti]
            src = tx.get('source')
            nm = j['images'][src].get('name') if src is not None else None
            d = {k: v for k, v in t.items() if k != 'index'}
            d['image'] = nm
            return d
        mm = json.loads(json.dumps(m))
        pbr = mm.get('pbrMetallicRoughness', {})
        for k in list(pbr):
            if k.endswith('Texture'): pbr[k] = tex(pbr[k])
        for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
            if k in mm: mm[k] = tex(mm[k])
        return mm
    if rep['mat_names_same']:
        def close(x, y):
            if isinstance(x, float) and isinstance(y, float): return abs(x - y) <= 1e-5 * max(1.0, abs(x), abs(y))
            if isinstance(x, list) and isinstance(y, list): return len(x) == len(y) and all(close(a, b) for a, b in zip(x, y))
            if isinstance(x, dict) and isinstance(y, dict): return set(x) == set(y) and all(close(x[k], y[k]) for k in x)
            return x == y
        ma = {m.get('name'): mat_norm(A['j'], m) for m in A['mats']}
        mb = {m.get('name'): mat_norm(B['j'], m) for m in B['mats']}
        rep['mat_params_same'] = all(close(ma[k], mb[k]) for k in ma)
    else:
        rep['mat_params_same'] = False
    # image pixels
    imgs = []
    ai = {im.get('name'): i for i, im in enumerate(A['j'].get('images', []))}
    bi = {im.get('name'): i for i, im in enumerate(B['j'].get('images', []))}
    same_px = 0; diff_px = []
    for nm, i in ai.items():
        if nm not in bi:
            diff_px.append((nm, 'missing')); continue
        pa = img_px(A['j'], A['binc'], i); pb = img_px(B['j'], B['binc'], bi[nm])
        if pa.shape == pb.shape and np.array_equal(pa, pb):
            same_px += 1
        else:
            diff_px.append((nm, 'shape' if pa.shape != pb.shape else int(np.abs(pa.astype(int) - pb.astype(int)).max())))
            imgs.append((nm, pa.shape, pb.shape))
    rep['images_total'] = len(ai); rep['images_pixel_identical'] = same_px; rep['images_diff'] = diff_px
    # world bbox
    amn, amx = world_bbox(A['j'], A['binc']); bmn, bmx = world_bbox(B['j'], B['binc'])
    rep['bbox_a'] = [amn.round(4).tolist(), amx.round(4).tolist()]
    rep['bbox_b'] = [bmn.round(4).tolist(), bmx.round(4).tolist()]
    rep['bbox_delta_max'] = float(max(np.abs(amn - bmn).max(), np.abs(amx - bmx).max()))
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    if outj:
        json.dump(rep, open(outj, 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
