#!/usr/bin/env python3
"""check_connectivity.py — AABB attachment test for the NPC GLBs.

Every mesh node's world AABB is computed from the glTF accessor min/max.  Two
parts are linked when their AABBs touch/overlap within `tol` metres on all three
axes.  A well-built figure is one connected component; any other component is a
floating part and is reported by name.

Run: python3 check_connectivity.py [tol_m]
"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from audit_npc import world_bounds  # reuse matrix helpers? world_bounds only gives global
import audit_npc as A

def node_aabbs(path):
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j['accessors']; nodes = j['nodes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    cache = {}
    def wm(i):
        if i in cache: return cache[i]
        m = A.node_local(nodes[i])
        if i in parent: m = A.mat_mul(wm(parent[i]), m)
        cache[i] = m; return m
    out = []
    for i, n in enumerate(nodes):
        if 'mesh' not in n: continue
        m = wm(i)
        lo = [1e9]*3; hi = [-1e9]*3
        for p in j['meshes'][n['mesh']]['primitives']:
            a = acc[p['attributes']['POSITION']]
            for cx in (a['min'][0], a['max'][0]):
                for cy in (a['min'][1], a['max'][1]):
                    for cz in (a['min'][2], a['max'][2]):
                        q = A.transform_point(m, (cx, cy, cz))
                        for k in range(3):
                            lo[k] = min(lo[k], q[k]); hi[k] = max(hi[k], q[k])
        out.append((n.get('name', 'node%d' % i), lo, hi))
    return out

def check(path, tol):
    boxes = node_aabbs(path)
    n = len(boxes); par = list(range(n))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    for i in range(n):
        _, lo1, hi1 = boxes[i]
        for k in range(i + 1, n):
            _, lo2, hi2 = boxes[k]
            if all(lo1[d] - tol <= hi2[d] and lo2[d] - tol <= hi1[d] for d in range(3)):
                union(i, k)
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(boxes[i][0])
    comp_list = sorted(comps.values(), key=len, reverse=True)
    return dict(file=os.path.basename(path), parts=n, clusters=len(comp_list),
                largest=len(comp_list[0]),
                stray=[c for c in comp_list[1:]])

def main():
    tol = float(sys.argv[1]) if len(sys.argv) > 1 else 0.004
    rows = []
    bad = 0
    for f in sorted(os.listdir(os.path.join(HERE, 'out'))):
        if not (f.startswith('npc_') and f.endswith('.glb')): continue
        r = check(os.path.join(HERE, 'out', f), tol)
        rows.append(r)
        if r['clusters'] > 1:
            bad += 1
            print('DISCONNECTED', f, 'clusters', r['clusters'], 'stray', r['stray'][:4])
    print('connectivity tol=%.4f m: %d/%d files in one cluster' % (tol, len(rows) - bad, len(rows)))
    os.makedirs(os.path.join(HERE, 'audit'), exist_ok=True)
    json.dump(dict(tol_m=tol, rows=rows), open(os.path.join(HERE, 'audit', 'connectivity.json'), 'w'), indent=1)
    return 0 if bad == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
