#!/usr/bin/env python3
"""GLB structural summary / parity diff (pure python: struct+json).
Usage: glbinfo.py summary <a.glb>   |   glbinfo.py diff <a.glb> <b.glb>
"""
import sys, json, struct, hashlib, math

def read_glb(path):
    data = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<4sII', data[:12])
    assert magic == b'glTF' and total == len(data), (magic, total, len(data))
    clen, ctype = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20+clen])
    off = 20 + clen
    blen, btype = struct.unpack('<II', data[off:off+8])
    binc = data[off+8:off+8+blen]
    return j, binc, data

def acc_data(j, binc, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    ncomp = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    fmt = {5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    size = struct.calcsize(fmt) * ncomp
    stride = bv.get('byteStride', size)
    base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    out = []
    for i in range(a['count']):
        vals = struct.unpack_from('<' + fmt*ncomp, binc, base + i*stride)
        out.append(vals if ncomp > 1 else vals[0])
    return out

NODE_M = None
def mat_mul(a, b):
    r = [[0]*4 for _ in range(4)]
    for i in range(4):
        for k in range(4):
            if a[i][k]:
                for jj in range(4):
                    r[i][jj] += a[i][k]*b[k][jj]
    return r

def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[0],m[4],m[8],m[12]],[m[1],m[5],m[9],m[13]],[m[2],m[6],m[10],m[14]],[m[3],m[7],m[11],m[15]]]
    t = n.get('translation', [0,0,0]); q = n.get('rotation', [0,0,0,1]); s = n.get('scale', [1,1,1])
    x,y,z,w = q
    R = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    return [[R[i][0]*s[0], R[i][1]*s[1], R[i][2]*s[2], t[i]] for i in range(3)] + [[0,0,0,1]]

def xform(m, p):
    return [sum(m[i][k]*p[k] for k in range(3)) + m[i][3] for i in range(3)]

def world_bbox(j, binc):
    mn = [1e30]*3; mx = [-1e30]*3
    per = {}
    def walk(ni, parent):
        n = j['nodes'][ni]
        M = mat_mul(parent, node_local(n))
        if 'mesh' in n:
            for p in j['meshes'][n['mesh']]['primitives']:
                pa = j['accessors'][p['attributes']['POSITION']]
                for corner in [(pa['min'][0],pa['min'][1],pa['min'][2]),(pa['max'][0],pa['max'][1],pa['max'][2])]:
                    pass
                # full transform of 8 corners of local bbox
                lo, hi = pa['min'], pa['max']
                for cx in (lo[0],hi[0]):
                    for cy in (lo[1],hi[1]):
                        for cz in (lo[2],hi[2]):
                            w = xform(M, (cx,cy,cz))
                            for k in range(3):
                                mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
        for c in n.get('children', []): walk(c, M)
    for r in j['scenes'][j.get('scene',0)]['nodes']:
        walk(r, [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]])
    return mn, mx

def summary(path):
    j, binc, data = read_glb(path)
    acc = j.get('accessors', [])
    tris = verts = 0; prims = 0
    per_mesh = {}
    for mi, m in enumerate(j.get('meshes', [])):
        t = v = 0
        for p in m['primitives']:
            prims += 1
            pos = p['attributes']['POSITION']
            v += acc[pos]['count']
            t += (acc[p['indices']]['count']//3) if 'indices' in p else acc[pos]['count']//3
        per_mesh[m.get('name', str(mi))] = (t, v)
        tris += t; verts += v
    mn, mx = world_bbox(j, binc)
    mats = {}
    for m in j.get('materials', []):
        mats[m.get('name')] = m
    imgs = []
    for im in j.get('images', []):
        bv = j['bufferViews'][im['bufferView']]
        b = binc[bv.get('byteOffset',0): bv.get('byteOffset',0)+bv['byteLength']]
        w = h = 0
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', b[16:24])
        imgs.append((im.get('name'), w, h, len(b), hashlib.sha256(b).hexdigest()[:12]))
    nodes = []
    def walk(ni, depth, parent):
        n = j['nodes'][ni]
        nodes.append((depth, n.get('name'), n.get('mesh'), n.get('children', [])))
        for c in n.get('children', []): walk(c, depth+1, n.get('name'))
    for r in j['scenes'][j.get('scene',0)]['nodes']:
        walk(r, 0, None)
    return dict(bytes=len(data), json_bytes=len(json.dumps(j)), tris=tris, verts=verts, prims=prims,
                meshes=len(j.get('meshes', [])), nodes=len(j.get('nodes', [])), materials=sorted(mats),
                images=imgs, bbox=[mn, mx], per_mesh=per_mesh, extensions=j.get('extensionsUsed', []),
                node_names=[n[1] for n in nodes], tree=nodes, matjson=mats, sha=hashlib.sha256(data).hexdigest())

def mat_bindings(j, binc):
    imgs = []
    for im in j.get('images', []):
        bv = j['bufferViews'][im['bufferView']]
        b = binc[bv.get('byteOffset',0): bv.get('byteOffset',0)+bv['byteLength']]
        imgs.append(hashlib.sha256(b).hexdigest()[:16])
    out = {}
    for m in j.get('materials', []):
        def tex(t):
            if not t: return None
            tt = j['textures'][t['index']]
            src = tt.get('source')
            tc = t.get('texCoord', 0)
            if tc is not None and tc < 0: tc = 0   # three treats texCoord<=0 as channel 0
            return (imgs[src] if src is not None else None, json.dumps(tt.get('sampler'), sort_keys=True),
                    json.dumps(tc))
        pbr = m.get('pbrMetallicRoughness', {})
        out[m.get('name')] = dict(
            base=tex(pbr.get('baseColorTexture')), mr=tex(pbr.get('metallicRoughnessTexture')),
            nrm=tex(m.get('normalTexture')), emi=tex(m.get('emissiveTexture')),
            occ=tex(m.get('occlusionTexture')),
            factors=dict(base=pbr.get('baseColorFactor'), metal=pbr.get('metallicFactor'),
                         rough=pbr.get('roughnessFactor'), emis=m.get('emissiveFactor'),
                         estr=m.get('extensions', {}).get('KHR_materials_emissive_strength'),
                         alpha=m.get('alphaMode'), ds=m.get('doubleSided'),
                         ext=sorted(m.get('extensions', {}).keys())))
    return out

def node_transforms(j):
    out = {}
    for n in j.get('nodes', []):
        out[n.get('name')] = (n.get('translation'), n.get('rotation'), n.get('scale'), n.get('matrix'))
    return out

def approx(a, b, tol=1e-4):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a-b) <= tol
    return a == b

if __name__ == '__main__':
    if sys.argv[1] == 'summary':
        s = summary(sys.argv[2])
        s2 = {k: v for k, v in s.items() if k not in ('matjson', 'per_mesh', 'tree')}
        print(json.dumps(s2, indent=1))
    elif sys.argv[1] == 'diff':
        a = summary(sys.argv[2]); b = summary(sys.argv[3])
        print("bytes", a['bytes'], '->', b['bytes'])
        print("tris", a['tris'], '->', b['tris'], "verts", a['verts'], '->', b['verts'], "prims", a['prims'], '->', b['prims'])
        print("nodes", a['nodes'], '->', b['nodes'], "meshes", a['meshes'], '->', b['meshes'])
        print("materials same names:", a['materials'] == b['materials'], set(b['materials']) - set(a['materials']), set(a['materials']) - set(b['materials']))
        for nm in a['materials']:
            if nm in b['matjson'] and a['matjson'][nm] != b['matjson'][nm]:
                print("  MAT DIFF", nm)
                print("    A:", json.dumps(a['matjson'][nm])[:300])
                print("    B:", json.dumps(b['matjson'][nm])[:300])
        print("bbox A", [[round(x,5) for x in c] for c in a['bbox']])
        print("bbox B", [[round(x,5) for x in c] for c in b['bbox']])
        print("bbox delta", [[round(b['bbox'][i][k]-a['bbox'][i][k],6) for k in range(3)] for i in range(2)])
        print("node_names same:", a['node_names'] == b['node_names'])
        if a['node_names'] != b['node_names']:
            print("  only A", [x for x in a['node_names'] if x not in b['node_names']][:20])
            print("  only B", [x for x in b['node_names'] if x not in a['node_names']][:20])
        print("tree same:", a['tree'] == b['tree'])
        print("images A", len(a['images']), "B", len(b['images']), "same sha set:", sorted(x[4] for x in a['images']) == sorted(x[4] for x in b['images']))
        diffm = [(k, a['per_mesh'].get(k), b['per_mesh'].get(k)) for k in sorted(set(a['per_mesh'])|set(b['per_mesh'])) if a['per_mesh'].get(k) != b['per_mesh'].get(k)]
        if diffm:
            print("per_mesh diffs:")
            for k, x, y in diffm: print("  ", k, x, '->', y)
        print("extensions", a['extensions'], '->', b['extensions'])
        ja, ba, _ = read_glb(sys.argv[2]); jb, bb, _ = read_glb(sys.argv[3])
        ma, mb = mat_bindings(ja, ba), mat_bindings(jb, bb)
        bad = []
        for nm in sorted(set(ma) | set(mb)):
            if ma.get(nm) != mb.get(nm):
                # allow 1e-6 float noise in factors
                A, B = ma.get(nm), mb.get(nm)
                same = True
                if A is None or B is None: same = False
                else:
                    for k in A:
                        if k == 'factors':
                            fa, fb = A[k], B[k]
                            for fk in fa:
                                va, vb = fa[fk], fb[fk]
                                if isinstance(va, list) and isinstance(vb, list):
                                    for x, y in zip(va, vb):
                                        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                                            if abs(x-y) > 1e-6: same = False
                                        elif x != y: same = False
                                elif isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                                    if abs(va-vb) > 1e-6: same = False
                                elif isinstance(va, dict) and isinstance(vb, dict):
                                    for kk in set(va) | set(vb):
                                        x, y = va.get(kk), vb.get(kk)
                                        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                                            if abs(x-y) > 1e-6: same = False
                                        elif x != y: same = False
                                elif va != vb: same = False
                        elif A[k] != B[k]: same = False
                if not same: bad.append(nm)
                else:
                    print("  material %s: equal up to float rounding / texture index order" % nm)
        print("material bindings semantically same:", not bad, "bad:", bad)
        ta = node_transforms(ja); tb = node_transforms(jb)
        same_names = set(ta) == set(tb)
        tdiff = []
        for nm in ta:
            if nm not in tb: continue
            for i, lab in enumerate(('T', 'R', 'S', 'M')):
                va, vb = ta[nm][i], tb[nm][i]
                if va is None and vb is None: continue
                if va is None or vb is None or len(va) != len(vb) or any(abs(x-y) > 1e-5 for x, y in zip(va, vb)):
                    tdiff.append((nm, lab, va, vb))
        print("node names same:", same_names, "transform diffs:", len(tdiff))
        for d in tdiff[:12]: print("   TDIFF", d)
