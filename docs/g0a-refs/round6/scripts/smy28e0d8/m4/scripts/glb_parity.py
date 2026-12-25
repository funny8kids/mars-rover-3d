#!/usr/bin/env python3
"""GLB parity report: candidate vs baseline. Pure-Python GLB parse (no deps).
Usage: glb_parity.py <baseline.glb> <candidate.glb> [out.json]"""
import json, struct, sys, hashlib

def parse(path):
    d = open(path, 'rb').read()
    clen, ctype = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    return d, j

def stats(path):
    d, j = parse(path)
    acc = j.get('accessors', [])
    tris = verts = 0
    attrs = set()
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            attrs.update(p.get('attributes', {}).keys())
            pos = p['attributes'].get('POSITION')
            if 'indices' in p: tris += acc[p['indices']]['count'] // 3
            elif pos is not None: tris += acc[pos]['count'] // 3
            if pos is not None: verts += acc[pos]['count']
    # world bbox from POSITION accessor min/max hashed through node transforms (assume no scale/rot at nodes except root rotation)
    nodes = j.get('nodes', [])
    roots = set(j['scenes'][0]['nodes'])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent[c] = i
    def qrot(q, v):
        x, y, z, w = q
        vx, vy, vz = v
        cx = y*vz - z*vy; cy = z*vx - x*vz; cz = x*vy - y*vx
        dx = y*cz - z*cy; dy = z*cx - x*cz; dz = x*cy - y*cx
        return (vx + 2*(w*cx + dx), vy + 2*(w*cy + dy), vz + 2*(w*cz + dz))
    def world_bbox():
        mn = [1e30]*3; mx = [-1e30]*3
        for i, n in enumerate(nodes):
            if 'mesh' not in n: continue
            # accumulate transform up the chain (nodes are single-level children of roots in these assets)
            t = [0,0,0]; q = [0,0,0,1]
            cur = i
            chain = []
            while cur is not None:
                chain.append(cur); cur = parent.get(cur)
            for ci in reversed(chain):
                cn = nodes[ci]
                ct = cn.get('translation', [0,0,0]); cq = cn.get('rotation', [0,0,0,1])
                # t = ct + q* t
                # compose q = cq * q
                x1,y1,z1,w1 = cq; x2,y2,z2,w2 = q
                q = [w1*x2 + x1*w2 + y1*z2 - z1*y2,
                     w1*y2 - x1*z2 + y1*w2 + z1*x2,
                     w1*z2 + x1*y2 - y1*x2 + z1*w2,
                     w1*w2 - x1*x2 - y1*y2 - z1*z2]
                rt = qrot((x1,y1,z1,w1), t)
                t = [ct[k] + rt[k] for k in range(3)]
            m = j['meshes'][n['mesh']]
            for p in m['primitives']:
                a = acc[p['attributes']['POSITION']]
                for cx in (a['min'][0], a['max'][0]):
                    for cy in (a['min'][1], a['max'][1]):
                        for cz in (a['min'][2], a['max'][2]):
                            v = qrot(tuple(q), [cx, cy, cz])
                            for k in range(3):
                                mn[k] = min(mn[k], t[k] + v[k]); mx[k] = max(mx[k], t[k] + v[k])
        return mn, mx
    mn, mx = world_bbox()
    return dict(bytes=len(d), sha256=hashlib.sha256(d).hexdigest(), tris=tris, verts=verts,
                nodes=len(nodes), meshes=len(j.get('meshes', [])),
                node_names=[n.get('name') for n in nodes],
                material_names=[m.get('name') for m in j.get('materials', [])],
                images=len(j.get('images', [])), attrs=sorted(attrs),
                bbox=[mn, mx], roots=[nodes[i].get('name') for i in sorted(roots)])

if __name__ == '__main__':
    base, cand = sys.argv[1], sys.argv[2]
    A, B = stats(base), stats(cand)
    out = {}
    print("== parity", base.split('/')[-1], '->', cand.split('/')[-1])
    for k in ('tris', 'verts', 'nodes', 'meshes', 'images', 'bytes'):
        print(f"  {k:9s} {A[k]:>10} -> {B[k]:>10}  delta {B[k]-A[k]:+}")
    print(f"  materials same={A['material_names']==B['material_names']} {B['material_names'] if A['material_names']!=B['material_names'] else ''}")
    print(f"  node names same set={sorted(A['node_names'])==sorted(B['node_names'])} order={A['node_names']==B['node_names']}")
    if sorted(A['node_names'])!=sorted(B['node_names']):
        print("   only base:", sorted(set(A['node_names'])-set(B['node_names']))[:10])
        print("   only cand:", sorted(set(B['node_names'])-set(A['node_names']))[:10])
    print(f"  roots {A['roots']} -> {B['roots']}")
    print(f"  bbox base min {[round(v,4) for v in A['bbox'][0]]} max {[round(v,4) for v in A['bbox'][1]]} size {[round(A['bbox'][1][i]-A['bbox'][0][i],4) for i in range(3)]}")
    print(f"  bbox cand min {[round(v,4) for v in B['bbox'][0]]} max {[round(v,4) for v in B['bbox'][1]]} size {[round(B['bbox'][1][i]-B['bbox'][0][i],4) for i in range(3)]}")
    print(f"  bbox delta min {[round(B['bbox'][0][i]-A['bbox'][0][i],4) for i in range(3)]} max {[round(B['bbox'][1][i]-A['bbox'][1][i],4) for i in range(3)]}")
    if len(sys.argv) > 3:
        json.dump(dict(baseline=A, candidate=B), open(sys.argv[3], 'w'), indent=1)
