"""Simulate src/world/assets.js alignLaunchFurniture('olm') on a GLB and report
the three.js-world result (Y up): per-node world bbox, clamp positions, nozzle
ring, collision sanity. Pure numpy; no three.js needed."""
import json, struct, sys, math
import numpy as np

T = {5120: np.uint8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load(p):
    d = open(p, 'rb').read()
    clen, _ = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    return j, d, 20 + clen + 8

def acc(j, d, boff, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    dt = T[a['componentType']]; n = NC[a['type']]
    off = boff + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    arr = np.frombuffer(d, dtype=dt, count=a['count'] * n, offset=off)
    return arr.reshape(-1, n) if n > 1 else arr

def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def euler_mat(x, y, z):
    cx, sx = math.cos(x), math.sin(x)
    cy, sy = math.cos(y), math.sin(y)
    cz, sz = math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

def simulate(path):
    j, d, boff = load(path)
    nodes = j['nodes']
    # three.js GLTFLoader node local transforms (as loaded, Y-up)
    trs = []
    for n in nodes:
        t = np.array(n.get('translation', [0, 0, 0]), dtype=float)
        q = n.get('rotation', [0, 0, 0, 1])
        R = qmat(q)
        s = np.array(n.get('scale', [1, 1, 1]), dtype=float)
        trs.append([t, R, s, 0.0, 0.0, 0.0])  # pos, R, scale, euler x y z
    name2idx = {n.get('name'): i for i, n in enumerate(nodes)}
    # apply alignLaunchFurniture traversal: parents first
    children = {i: n.get('children', []) for i, n in enumerate(nodes)}
    roots = j['scenes'][0]['nodes']
    order = []
    def walk(i):
        order.append(i)
        for c in children[i]:
            walk(c)
    for r in roots:
        walk(r)
    removed = set()
    for i in order:
        n = nodes[i]; nm = n.get('name', '')
        p = trs[i][0]
        p = np.array([p[0], -p[2], p[1]])
        trs[i][0] = p
        if nm.startswith('clamp_') and nm[6:].isdigit():
            trs[i][3] = 0.0; trs[i][4] = -math.atan2(p[2], p[0]); trs[i][5] = 0.0
            trs[i][1] = euler_mat(0, trs[i][4], 0)
            p[0] *= 1.43; p[2] *= 1.43
        elif nm.startswith('clamp_base'):
            trs[i][0] = np.array([0, 0.75, 0.0]); trs[i][1] = euler_mat(math.pi / 2, 0, 0)
        elif nm.startswith('clamp_arm'):
            trs[i][0] = np.array([-1.5, 1.8, 0.0]); trs[i][1] = np.eye(3)
        elif nm.startswith('clamp_hyd'):
            trs[i][0] = np.array([0.0, 1.0, 0.0])
        elif nm.startswith('water_ring_'):
            removed.add(i)
        elif nm.startswith('nozzle_'):
            p[1] = 2.65
    # world matrices
    world = {}
    def wm(i, parent=np.eye(4)):
        if i in removed:
            return
        t, R, s = trs[i][0], trs[i][1], trs[i][2]
        M = np.eye(4); M[:3, :3] = R * s[None, :]; M[:3, 3] = t
        W = parent @ M
        world[i] = W
        for c in children[i]:
            wm(c, W)
    for r in roots:
        wm(r)
    # geometry bbox world for each mesh node
    allmn = np.array([1e9]*3); allmx = np.array([-1e9]*3)
    info = {}
    for i, W in world.items():
        n = nodes[i]
        if 'mesh' not in n: continue
        m = j['meshes'][n['mesh']]
        pts = []
        for pr in m['primitives']:
            P = acc(j, d, boff, pr['attributes']['POSITION']).astype(float)
            pts.append(P @ W[:3, :3].T + W[:3, 3])
        P = np.vstack(pts)
        mn, mx = P.min(0), P.max(0)
        allmn = np.minimum(allmn, mn); allmx = np.maximum(allmx, mx)
        info[n.get('name')] = (mn, mx, P)
    return nodes, name2idx, world, info, allmn, allmx, removed

if __name__ == '__main__':
    path = sys.argv[1]
    nodes, name2idx, world, info, mn, mx, removed = simulate(path)
    print('OLM_RUNTIME bbox', np.round(mn, 3), np.round(mx, 3), 'dims', np.round(mx - mn, 3))
    print('nodes in world', len(world), 'removed(water_ring)', len(removed))
    for i in range(4):
        nm = 'clamp_%d' % i
        idx = name2idx[nm]
        t = world[idx][:3, 3]
        print('clamp', i, 'world pos', np.round(t, 3), 'radius', round(float(np.hypot(t[0], t[2])), 3),
              'rotY', round(float(math.atan2(world[idx][2, 0], world[idx][0, 0])), 3))
        for part in ('clamp_base_%d' % i, 'clamp_arm_%d' % i, 'clamp_hyd_%d' % i):
            w = world[name2idx[part]]
            bmn, bmx, _ = info[part]
            print('   ', part, 'bbox', np.round(bmn, 2), np.round(bmx, 2))
    for k in ('nozzle_0', 'bollard_0', 'pad.001'):
        bmn, bmx, _ = info[k]
        print(k, 'world bbox', np.round(bmn, 2), np.round(bmx, 2))
    # min z
    print('MIN_Y', round(float(mn[1]), 4))
