"""Diagnostic: replicate m16 gate coplanar bucketing and list SAME-facing
coplanar overlap pairs >= 1 cm^2 with owner/material/position."""
import json, struct, sys, collections
import numpy as np
T = {5120: np.uint8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(p):
    d = open(p, 'rb').read(); clen, _ = struct.unpack('<II', d[12:20])
    return json.loads(d[20:20+clen]), d, 20+clen+8
def acc(j, d, boff, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    dt = T[a['componentType']]; n = NC[a['type']]
    off = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    arr = np.frombuffer(d, dtype=dt, count=a['count']*n, offset=off)
    return arr.reshape(-1, n) if n > 1 else arr
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def world_mats(j):
    par = {}
    for i, nd in enumerate(j['nodes']):
        for c in nd.get('children', []): par[c] = i
    cache = {}
    def loc(nd):
        M = np.eye(4)
        if 'matrix' in nd:
            return np.array(nd['matrix']).reshape(4, 4).T
        M[:3, :3] = qmat(nd.get('rotation', [0, 0, 0, 1])) @ np.diag(nd.get('scale', [1, 1, 1]))
        M[:3, 3] = nd.get('translation', [0, 0, 0])
        return M
    def W(i):
        if i not in cache:
            M = loc(j['nodes'][i])
            cache[i] = (W(par[i]) @ M) if i in par else M
        return cache[i]
    return W
def sarea(t):
    return (t[1,0]-t[0,0])*(t[2,1]-t[0,1]) - (t[2,0]-t[0,0])*(t[1,1]-t[0,1])
def clip(sub, clp):
    def inside(p,a,b): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) >= 0
    def inter(p,q,a,b):
        den=(p[0]-q[0])*(a[1]-b[1])-(p[1]-q[1])*(a[0]-b[0])
        if abs(den)<1e-18: return q
        t=((p[0]-a[0])*(a[1]-b[1])-(p[1]-a[1])*(a[0]-b[0]))/den
        return (p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1]))
    out=sub
    for i in range(len(clp)):
        a,b=clp[i],clp[(i+1)%len(clp)]
        inp=out; out=[]
        if not inp: break
        s=inp[-1]
        for e in inp:
            if inside(e,a,b):
                if not inside(s,a,b): out.append(inter(s,e,a,b))
                out.append(e)
            elif inside(s,a,b): out.append(inter(s,e,a,b))
            s=e
    return out
def parea(pl):
    return abs(sum(pl[i][0]*pl[(i+1)%len(pl)][1]-pl[(i+1)%len(pl)][0]*pl[i][1] for i in range(len(pl))))*0.5
def main(path):
    j, d, boff = load(path); W = world_mats(j)
    tris = []; owner = []; pts = []
    for i, nd in enumerate(j['nodes']):
        if 'mesh' not in nd: continue
        M = W(i)
        for pr in j['meshes'][nd['mesh']]['primitives']:
            P = acc(j, d, boff, pr['attributes']['POSITION']).astype(float)
            Pw = P @ M[:3, :3].T + M[:3, 3]
            base = len(pts); pts.extend(Pw.tolist())
            idx = acc(j, d, boff, pr['indices']).reshape(-1, 3).astype(int) + base
            mat = j['materials'][pr['material']]['name'] if 'material' in pr else ''
            for t in idx:
                tris.append(t); owner.append('%s[%s]' % (nd.get('name'), mat))
    P = np.array(pts); T_idx = np.array(tris)
    tri = P[T_idx]
    n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    ar = np.linalg.norm(n, axis=1) * 0.5
    valid = ar > 1e-12
    fn = np.zeros_like(n); fn[valid] = n[valid] / (2*ar[valid])[:, None]
    dom = np.argmax(np.abs(fn), axis=1)
    sgn = np.where(fn[np.arange(len(fn)), dom] < 0, -1.0, 1.0)
    nc = fn * sgn[:, None]
    dd = np.einsum('ij,ij->i', nc, tri[:,0])
    qn = np.rint(nc / 1e-3).astype(np.int64)
    qd = np.rint(dd / 1e-4).astype(np.int64)
    keys = np.column_stack([qn, qd])
    uk, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    same_pairs = collections.Counter(); same_area = collections.Counter(); samples = collections.defaultdict(list)
    for g in np.flatnonzero(cnt >= 2):
        mem = np.flatnonzero(inv == g)
        if mem.size > 2500: continue
        k = int(np.argmax(np.abs(nc[mem[0]])))
        ua, va = ((1,2),(0,2),(0,1))[k]
        t2 = tri[mem][:, :, [ua, va]]
        a2 = (t2[:,1,0]-t2[:,0,0])*(t2[:,2,1]-t2[:,0,1]) - (t2[:,2,0]-t2[:,0,0])*(t2[:,1,1]-t2[:,0,1])
        fl = a2 < 0; t2[fl] = t2[fl][:, [0,2,1], :]
        for ia in range(len(mem)):
            for ib in range(ia+1, len(mem)):
                if abs(np.dot(fn[mem[ia]], fn[mem[ib]])) < 0.5: continue
                ta, tb = t2[ia].tolist(), t2[ib].tolist()
                inter = clip(ta, tb)
                if len(inter) >= 3:
                    a = parea(inter)
                    if a >= 1e-4:
                        if np.dot(fn[mem[ia]], fn[mem[ib]]) >= 0.5:
                            key = (owner[mem[ia]], owner[mem[ib]]) if owner[mem[ia]] <= owner[mem[ib]] else (owner[mem[ib]], owner[mem[ia]])
                            same_pairs[key] += 1; same_area[key] += a
                            c = tri[mem[ia]].mean(0)
                            if len(samples[key]) < 3:
                                samples[key].append((round(float(a),4), [round(float(x),2) for x in c]))
    print('SAME-FACING >=1cm2 pairs', sum(same_pairs.values()), 'area', round(sum(same_area.values()),4))
    for k, v in same_pairs.most_common(30):
        print('%3d %7.3f m2  %s <> %s  e.g. %s' % (v, same_area[k], k[0], k[1], samples[k][:2]))
if __name__ == '__main__':
    main(sys.argv[1])
