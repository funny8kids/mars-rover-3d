#!/usr/bin/env python3
"""WP-R16 · GLB 贴图字节 / 材质参数 / 节点层级 独立 parity 检查（只读）。

Usage: python3 glb_parity.py <candidate.glb> <baseline.glb> [--json out.json]
Exit 0 if parity clean (images byte-identical, material params identical,
node hierarchy/names/TRS identical, mesh->material assignment identical).
"""
import argparse
import hashlib
import json
import struct
import sys


def parse_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67, 'not a GLB'
    off = 12
    j = None
    binbuf = b''
    while off < length:
        clen, ctype = struct.unpack('<II', data[off:off + 8])
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            j = json.loads(chunk)
        elif ctype == 0x004E4942:
            binbuf = chunk
        off += 8 + clen
    return j, binbuf


def images(path):
    j, binbuf = parse_glb(path)
    bvs = j.get('bufferViews', [])
    out = []
    for i, im in enumerate(j.get('images', [])):
        name = im.get('name', '') or ('image_%d' % i)
        b = b''
        if 'bufferView' in im and im['bufferView'] < len(bvs):
            bv = bvs[im['bufferView']]
            o = bv.get('byteOffset', 0)
            b = binbuf[o:o + bv.get('byteLength', 0)]
        out.append(dict(name=name, sha=hashlib.sha256(b).hexdigest(), len=len(b), mime=im.get('mimeType', '')))
    return out


def node_rec(j):
    nodes = j.get('nodes', [])
    meshes = j.get('meshes', [])
    children = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            children.setdefault(i, []).append(c)

    def path(i):
        # find parent
        par = None
        for pi, cs in children.items():
            if i in cs:
                par = pi
                break
        nm = nodes[i].get('name', 'node%d' % i)
        return (path(par) + '/' + nm) if par is not None else nm

    out = {}
    for i, n in enumerate(nodes):
        mesh_name = None
        if n.get('mesh') is not None and n['mesh'] < len(meshes):
            mesh_name = meshes[n['mesh']].get('name', 'mesh%d' % n['mesh'])
        out[path(i)] = dict(
            t=n.get('translation'), r=n.get('rotation'), s=n.get('scale'), m=n.get('matrix'),
            mesh=mesh_name, skin=n.get('skin'), extras=n.get('extras'))
    return out


def _num_close(a, b, tol=1e-5):
    if a is None or b is None:
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= tol
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_num_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def node_close(na, nb, tol=1e-5):
    if set(na) != set(nb):
        return False
    for k in na:
        if k in ('t', 'r', 's', 'm'):
            if not _num_close(na[k], nb[k], tol):
                return False
        elif na[k] != nb[k]:
            return False
    return True


def mesh_assign(j):
    out = {}
    for mi, me in enumerate(j.get('meshes', [])):
        nm = me.get('name', 'mesh%d' % mi)
        prims = []
        for p in me.get('primitives', []):
            prims.append(dict(mat=p.get('material'),
                              attrs=sorted((p.get('attributes') or {}).keys()),
                              mode=p.get('mode', 4),
                              has_indices=('indices' in p)))
        out[nm] = prims
    return out


def material_params(j):
    out = {}
    for i, m in enumerate(j.get('materials', [])):
        nm = m.get('name', 'mat%d' % i)
        d = {k: v for k, v in m.items() if k != 'name'}
        out[nm] = d
    return out


def compare(cand, base):
    jc, _ = parse_glb(cand)
    jb, _ = parse_glb(base)
    rep = {}
    ic, ib = images(cand), images(base)
    rep['images_base'] = ib
    rep['images_cand'] = ic
    rep['images_same'] = ([x['sha'] for x in ic] == [x['sha'] for x in ib])
    rep['image_names_same'] = ([x['name'] for x in ic] == [x['name'] for x in ib])
    mc, mb = material_params(jc), material_params(jb)
    rep['material_names_same'] = (sorted(mc) == sorted(mb))
    rep['material_params_diff'] = sorted(k for k in set(mc) | set(mb) if mc.get(k) != mb.get(k))
    nc, nb = node_rec(jc), node_rec(jb)
    rep['nodes_missing'] = sorted(set(nb) - set(nc))
    rep['nodes_extra'] = sorted(set(nc) - set(nb))
    tdiff = []
    exact_diff = []
    for k in sorted(set(nc) & set(nb)):
        if nc[k] != nb[k]:
            exact_diff.append(k)
        if not node_close(nc[k], nb[k]):
            tdiff.append(k)
    rep['node_diff_tol'] = tdiff
    rep['node_diff_exact_ulp'] = exact_diff
    rep['node_diff'] = tdiff
    rep['mesh_assign_same'] = (mesh_assign(jc) == mesh_assign(jb))
    rep['ext_used_same'] = (sorted(jc.get('extensionsUsed', [])) == sorted(jb.get('extensionsUsed', [])))
    rep['ok'] = (rep['images_same'] and rep['material_names_same'] and not rep['material_params_diff']
                 and not rep['nodes_missing'] and not rep['nodes_extra'] and not tdiff
                 and rep['mesh_assign_same'])
    # material param changes are sometimes legal (e.g. none expected in R6b); report separately
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cand')
    ap.add_argument('base')
    ap.add_argument('--json', default=None)
    a = ap.parse_args()
    rep = compare(a.cand, a.base)
    if a.json:
        json.dump(rep, open(a.json, 'w'), indent=1)
    fresh = dict(ok=rep['ok'], images_same=rep['images_same'], image_names_same=rep['image_names_same'],
                 material_names_same=rep['material_names_same'], material_params_diff=rep['material_params_diff'],
                 nodes_missing=len(rep['nodes_missing']), nodes_extra=len(rep['nodes_extra']),
                 node_diff=len(rep['node_diff']), node_diff_ulp=len(rep['node_diff_exact_ulp']),
                 mesh_assign_same=rep['mesh_assign_same'],
                 ext_used_same=rep['ext_used_same'])
    print(json.dumps(fresh, ensure_ascii=False))
    sys.exit(0 if rep['ok'] else 1)


if __name__ == '__main__':
    main()
