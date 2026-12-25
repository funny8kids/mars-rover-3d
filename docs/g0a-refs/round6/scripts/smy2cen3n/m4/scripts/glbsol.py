"""Pure-python GLB analysis (Blender Z-up coords) replicating m2 visual_audit coplanar rule."""
import struct, json, math
import numpy as np

def load_glb(path):
    b = open(path, 'rb').read()
    off = 12
    j = None; bin_ = None
    while off < len(b):
        clen, ctype = struct.unpack('<II', b[off:off+8])
        if ctype == 0x4E4F534A:
            j = json.loads(b[off+8:off+8+clen])
        else:
            bin_ = b[off+8:off+8+clen]
        off += 8 + clen
    def acc(name_or_idx):
        ai = name_or_idx if isinstance(name_or_idx, int) else j['accessors'].index(name_or_idx)
        a = j['accessors'][ai]
        bv = j['bufferViews'][a['bufferView']]
        bo = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        ct = a['componentType']; n = a['count']; typ = a['type']
        ncomp = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[typ]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[ct]
        stride = bv.get('byteStride', 0)
        itemsize = np.dtype(dt).itemsize * ncomp
        if stride and stride != itemsize:
            arr = np.zeros((n, ncomp), dtype=dt)
            for i in range(n):
                arr[i] = np.frombuffer(bin_, dtype=dt, count=ncomp, offset=bo + i*stride)
        else:
            arr = np.frombuffer(bin_, dtype=dt, count=n*ncomp, offset=bo).reshape(n, ncomp)
        return arr.copy()
    meshes = {}
    # node name -> mesh
    node_of_mesh = {}
    for nd in j['nodes']:
        if 'mesh' in nd:
            node_of_mesh[nd['mesh']] = nd['name']
    for mi, m in enumerate(j['meshes']):
        name = node_of_mesh.get(mi, m['name'])
        pr = m['primitives'][0]
        pos = acc(pr['attributes']['POSITION']).astype(np.float64)
        # glTF Y-up -> Blender Z-up: (x, -z, y)
        v = np.stack([pos[:,0], -pos[:,2], pos[:,1]], axis=1)
        idx = acc(pr['indices']).astype(np.int64).reshape(-1, 3)
        nrm = None
        if 'NORMAL' in pr['attributes']:
            nn = acc(pr['attributes']['NORMAL']).astype(np.float64)
            nrm = np.stack([nn[:,0], -nn[:,2], nn[:,1]], axis=1)
        meshes[name] = {'v': v, 'tris': idx, 'n': nrm,
                        'mat': j['materials'][pr['material']]['name'] if 'material' in pr else None}
    return j, meshes

def weld_key(v, eps=1e-5):
    return tuple(np.round(v / eps).astype(np.int64).tolist())

def tri_area(a,b,c):
    return np.linalg.norm(np.cross(b-a, c-a)) * 0.5

def tri_normal(a,b,c):
    n = np.cross(b-a, c-a)
    l = np.linalg.norm(n)
    if l < 1e-14: return np.zeros(3)
    return n / l

def components(mesh, eps=1e-5):
    """Connected components by shared welded vertices (through triangles)."""
    v = mesh['v']; tris = mesh['tris']
    keys = {}
    vk = []
    for i in range(len(v)):
        k = weld_key(v[i], eps)
        if k not in keys: keys[k] = len(keys)
        vk.append(keys[k])
    vk = np.array(vk)
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a,b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    tkey = []
    for t in tris:
        a,b,c = vk[t[0]], vk[t[1]], vk[t[2]]
        union(a,b); union(b,c)
        tkey.append(find(a))
    comp_of_tri = np.array([find(tkey[i]) for i in range(len(tris))])
    # remap to 0..n-1
    uniq = {}
    cid = np.zeros(len(tris), dtype=int)
    for i,k in enumerate(comp_of_tri):
        if k not in uniq: uniq[k] = len(uniq)
        cid[i] = uniq[k]
    return cid, vk

def comp_stats(mesh, cid):
    v = mesh['v']; tris = mesh['tris']
    n = cid.max()+1 if len(cid) else 0
    out = []
    for ci in range(n):
        ts = tris[cid == ci]
        pts = v[ts.reshape(-1)]
        mn = pts.min(axis=0); mx = pts.max(axis=0)
        area = 0.0
        for t in ts:
            area += tri_area(v[t[0]], v[t[1]], v[t[2]])
        out.append({'ci': ci, 'n_tri': len(ts), 'area': area, 'min': mn, 'max': mx,
                    'center': (mn+mx)/2, 'size': mx-mn})
    return out

def poly_coplanar_pairs(meshes, size=20.612, only_visible=True, group=None):
    """Replicate visual_audit coplanar pair detection exactly (per triangle).
    Returns list of dicts: a,b,area,normal,plane_d,point,ci_a,ci_b,ti_a,ti_b,same_side,visible."""
    step_d = max(1e-3, size * 0.0005)
    copl_tol = max(0.0008, size * 0.0008)
    eps2 = max(1e-5, (size * 0.0005) ** 2)
    buckets = {}
    all_tris = []  # (obj, tri_idx, verts[3], n)
    for name, m in meshes.items():
        v = m['v']; tris = m['tris']
        for ti, t in enumerate(tris):
            vs = [v[t[0]], v[t[1]], v[t[2]]]
            n = tri_normal(*vs)
            if np.linalg.norm(n) < 0.5: continue
            d = float(np.dot(n, vs[0]))
            key = (round(n[0]*50), round(n[1]*50), round(n[2]*50), round(d / step_d))
            fi = len(all_tris)
            all_tris.append((name, ti, vs, n))
            buckets.setdefault(key, []).append(fi)
    def clip_area(t1, t2):
        def area2(poly):
            s = 0.0
            for i in range(len(poly)):
                x1,y1 = poly[i]; x2,y2 = poly[(i+1)%len(poly)]
                s += x1*y2 - x2*y1
            return s*0.5
        def ccw(poly): return poly if area2(poly) >= 0 else list(reversed(poly))
        a = ccw(list(t1)); b = ccw(list(t2))
        out = a
        for i in range(len(b)):
            x1,y1 = b[i]; x2,y2 = b[(i+1)%len(b)]
            inp = out; out = []
            if not inp: break
            ex, ey = x2-x1, y2-y1
            def side(p): return ex*(p[1]-y1) - ey*(p[0]-x1)
            prev = inp[-1]; sp = side(prev)
            for cur in inp:
                sc = side(cur)
                if sc >= 0:
                    if sp < 0:
                        t = sp/(sp-sc); out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
                    out.append(cur)
                elif sp >= 0:
                    t = sp/(sp-sc); out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
                prev = cur; sp = sc
        return abs(area2(out)) if len(out) >= 3 else 0.0
    pairs = []
    for key, items in buckets.items():
        if len(items) < 2 or len(items) > 4000: continue
        n = all_tris[items[0]][3]
        ax = np.array([1.0,0,0]) if abs(n[0]) < 0.9 else np.array([0,1.0,0])
        u = np.cross(n, ax); u /= np.linalg.norm(u)
        w = np.cross(n, u); w /= np.linalg.norm(w)
        proj = {}
        for fi in items:
            vs = all_tris[fi][2]
            pts2 = [(float(np.dot(p,u)), float(np.dot(p,w))) for p in vs]
            xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
            proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
        arr = sorted(items, key=lambda fi: proj[fi][0])
        for ii in range(len(arr)):
            fi = arr[ii]
            ab = proj[fi]
            for jj in range(ii+1, len(arr)):
                fj = arr[jj]; bb = proj[fj]
                if bb[0] >= ab[2] - 1e-9: break
                if bb[1] >= ab[3] or bb[3] <= ab[1]: continue
                if group and all_tris[fi][0].split('_')[0] != all_tris[fj][0].split('_')[0]: continue
                n1 = all_tris[fi][3]; n2 = all_tris[fj][3]
                if abs(float(np.dot(n1,n2))) < 0.997: continue
                p0 = all_tris[fi][2][0]
                dev = max(abs(float(np.dot(n1, p-p0))) for p in all_tris[fj][2])
                if dev > copl_tol: continue
                t1s = [(ab[4][0], ab[4][i], ab[4][i+1]) for i in range(1, len(ab[4])-1)]
                t2s = [(bb[4][0], bb[4][i], bb[4][i+1]) for i in range(1, len(bb[4])-1)]
                area = 0.0
                for t1 in t1s:
                    ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                    ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                    for t2 in t2s:
                        if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1: continue
                        if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1: continue
                        area += clip_area(t1, t2)
                if area > eps2:
                    same = float(np.dot(n1,n2)) > 0
                    nn = n1 if same else -n1
                    if only_visible and nn[2] < -0.5: continue
                    ctr = np.mean(all_tris[fi][2], axis=0)
                    pairs.append({'a': all_tris[fi][0], 'b': all_tris[fj][0],
                                  'ti_a': all_tris[fi][1], 'ti_b': all_tris[fj][1],
                                  'area': float(area), 'same_side': same,
                                  'normal': nn, 'plane_d': float(np.dot(nn, all_tris[fi][2][0])),
                                  'point': ctr, 'visible': nn[2] >= -0.5})
    return pairs
