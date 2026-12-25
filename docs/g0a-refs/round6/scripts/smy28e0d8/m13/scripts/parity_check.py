#!/usr/bin/env python3
"""Structural parity check between a baseline GLB and a candidate GLB.
Usage: parity_check.py <baseline.glb> <candidate.glb> [--json out.json]
Compares node names + TRS, material names + PBR factors, world bbox, tri/vert counts,
primitive attributes, images (count/size). Prints PASS/DIFF lines, exit 1 on any diff.
"""
import sys, os, json, struct, hashlib

def read_glb(path):
    buf = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', buf[:12])
    assert magic == 0x46546C67, path
    jlen, jtype = struct.unpack('<II', buf[12:20])
    j = json.loads(buf[20:20 + jlen])
    boff = 20 + jlen + 8
    return j, buf, boff

NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c*4+r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0,0,0]); x,y,z,w = n.get('rotation', [0,0,0,1]); s = n.get('scale', [1,1,1])
    R = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    return [[R[i][j]*s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0,0,0,1]]
def mat_mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def xform(m,p):
    return [sum(m[i][j]*p[j] for j in range(3)) + m[i][3] for i in range(3)]
def world_bbox(j):
    nodes = j.get('nodes', []); acc = j.get('accessors', []); meshes = j.get('meshes', [])
    mn, mx = [1e9]*3, [-1e9]*3
    I = [[1 if i==k else 0 for k in range(4)] for i in range(4)]
    def walk(i, P):
        n = nodes[i]; M = mat_mul(P, node_local(n))
        if 'mesh' in n:
            for pr in meshes[n['mesh']].get('primitives', []):
                a = acc[pr['attributes']['POSITION']]
                lo, hi = a.get('min'), a.get('max')
                if not lo or not hi: continue
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            p = xform(M, [cx, cy, cz])
                            for k in range(3):
                                mn[k] = min(mn[k], p[k]); mx[k] = max(mx[k], p[k])
        for c in n.get('children', []):
            walk(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(r, I)
    return mn, mx

def stats(path):
    j, buf, boff = read_glb(path)
    acc = j.get('accessors', [])
    tris = verts = 0
    attrs = set()
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            pos = p.get('attributes', {}).get('POSITION')
            if 'indices' in p: tris += acc[p['indices']]['count'] // 3
            elif pos is not None: tris += acc[pos]['count'] // 3
            if pos is not None: verts += acc[pos]['count']
            attrs.update(p.get('attributes', {}).keys())
    mn, mx = world_bbox(j)
    nodes = {}
    for n in j.get('nodes', []):
        key = n.get('name')
        trs = (tuple(round(x, 5) for x in n.get('translation', [0,0,0])),
               tuple(round(x, 5) for x in n.get('rotation', [0,0,0,1])),
               tuple(round(x, 5) for x in n.get('scale', [1,1,1])),
               'mesh' in n, len(n.get('children', [])))
        nodes.setdefault(key, []).append(trs)
    mats = {}
    for m in j.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        mats[m.get('name')] = dict(
            bcf=[round(x, 5) for x in pbr.get('baseColorFactor', [1,1,1,1])],
            met=round(pbr.get('metallicFactor', 1.0), 5),
            rough=round(pbr.get('roughnessFactor', 1.0), 5),
            emis=[round(x, 5) for x in m.get('emissiveFactor', [0,0,0])],
            alpha=m.get('alphaMode', 'OPAQUE'),
            ds=m.get('doubleSided', False),
            bct='baseColorTexture' in pbr, mrt='metallicRoughnessTexture' in pbr,
            nt='normalTexture' in m, emt='emissiveTexture' in m)
    imgs = []
    bvs = j.get('bufferViews', [])
    for im in j.get('images', []):
        v = bvs[im['bufferView']]
        b = buf[boff + v.get('byteOffset', 0): boff + v.get('byteOffset', 0) + v['byteLength']]
        w = h = 0
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', b[16:24])
        imgs.append((im.get('name'), im.get('mimeType'), w, h, hashlib.sha256(b).hexdigest()[:12]))
    return dict(tris=tris, verts=verts, attrs=sorted(attrs), bbox=[[round(x,4) for x in mn], [round(x,4) for x in mx]],
                nodes=nodes, mats=mats, imgs=sorted(imgs, key=lambda x: str(x[0])), nprim=sum(len(m['primitives']) for m in j.get('meshes', [])),
                bytes=len(buf), nims=len(j.get('images', [])))

def main():
    base, cand = sys.argv[1], sys.argv[2]
    outjson = None
    if '--json' in sys.argv: outjson = sys.argv[sys.argv.index('--json') + 1]
    a, b = stats(base), stats(cand)
    diffs = []
    def cmp(label, x, y, tol=0.0):
        if isinstance(x, float) or isinstance(y, float):
            if abs(x - y) > tol: diffs.append(f"{label}: {x} -> {y}")
        elif x != y:
            diffs.append(f"{label}: {x} -> {y}")
    cmp('tris', a['tris'], b['tris']); cmp('verts', a['verts'], b['verts'])
    cmp('bbox_min', a['bbox'][0], b['bbox'][0], 1e-3); cmp('bbox_max', a['bbox'][1], b['bbox'][1], 1e-3)
    cmp('prim_attrs', a['attrs'], b['attrs'])
    an = sorted(a['nodes']); bn = sorted(b['nodes'])
    if an != bn:
        missing = [k for k in an if k not in bn]; added = [k for k in bn if k not in an]
        diffs.append(f"node_names: missing={missing[:8]} added={added[:8]}")
    else:
        for k in an:
            if sorted(a['nodes'][k]) != sorted(b['nodes'][k]):
                diffs.append(f"node_trs {k}: {a['nodes'][k]} -> {b['nodes'][k]}")
    if sorted(a['mats']) != sorted(b['mats']):
        diffs.append(f"material_names: {sorted(a['mats'])} -> {sorted(b['mats'])}")
    else:
        for k in a['mats']:
            if a['mats'][k] != b['mats'][k]:
                diffs.append(f"material {k}: {a['mats'][k]} -> {b['mats'][k]}")
    if [i[:4] for i in a['imgs']] != [i[:4] for i in b['imgs']]:
        diffs.append(f"images: {[(i[0],i[2],i[3]) for i in a['imgs']]} -> {[(i[0],i[2],i[3]) for i in b['imgs']]}")
    else:
        changed = [i[0] for i, j in zip(a['imgs'], b['imgs']) if i[4] != j[4]]
        if changed: diffs.append(f"image bytes changed: {changed}")
    print(f"PARITY {os.path.basename(cand)} vs {os.path.basename(base)}: tris {a['tris']}->{b['tris']} verts {a['verts']}->{b['verts']} nodes {len(an)}->{len(bn)} mats {len(a['mats'])}->{len(b['mats'])} bytes {a['bytes']}->{b['bytes']}")
    if diffs:
        for d in diffs: print("  DIFF", d)
    else:
        print("  PARITY_OK (nodes/TRS/materials/images/bbox identical)")
    if outjson:
        json.dump(dict(base=os.path.basename(base), cand=os.path.basename(cand), diffs=diffs, a=a, b=b), open(outjson, 'w'), indent=1)
    sys.exit(1 if diffs else 0)

if __name__ == '__main__':
    main()
