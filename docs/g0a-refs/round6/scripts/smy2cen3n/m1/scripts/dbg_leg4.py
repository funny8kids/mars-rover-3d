import bpy, sys, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects['lox_0_leg_4']
me = o.data
MW = np.array(o.matrix_world)
mw = MW[:3,:3]; tv = MW[:3,3]
V = np.array([list(v.co) for v in me.vertices]) @ mw.T + tv
polys = [tuple(p.vertices) for p in me.polygons]
# exact-position union-find with tol
q = np.rint(V / 1e-5).astype(np.int64)
_, pid = np.unique(q, axis=0, return_inverse=True)
edge_map = {}
for fi, vs in enumerate(polys):
    p = [int(pid[v]) for v in vs]
    for i in range(len(p)):
        a, b = p[i], p[(i+1) % len(p)]
        if a > b: a, b = b, a
        edge_map.setdefault((a,b), []).append(fi)
par = list(range(len(polys)))
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
def union(a,b):
    ra, rb = find(a), find(b)
    if ra != rb: par[ra] = rb
for e, fl in edge_map.items():
    for f in fl[1:]: union(fl[0], f)
groups = {}
for fi in range(len(polys)): groups.setdefault(find(fi), []).append(fi)
print('verts', len(V), 'polys', len(polys), 'groups', len(groups), 'pid count', pid.max()+1)
for root, fl in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    vol = 0.0
    for fi in fl:
        vs = [V[v] for v in polys[fi]]
        for i in range(1, len(vs)-1):
            vol += np.dot(vs[0], np.cross(vs[i], vs[i+1])) / 6.0
    edges_bad = 0
    for fi in fl:
        p = [int(pid[v]) for v in polys[fi]]
        for i in range(len(p)):
            a, b = p[i], p[(i+1) % len(p)]
            if a > b: a, b = b, a
            if len(edge_map[(a,b)]) != 2: edges_bad += 1
    P = np.array([V[v] for fi in fl for v in polys[fi]])
    print('comp faces=%d vol=%.6f closed_edges_bad=%d bbox=%s..%s' % (len(fl), vol, edges_bad,
          [round(x,3) for x in P.min(axis=0)], [round(x,3) for x in P.max(axis=0)]))
    if vol < 0:
        for fi in fl:
            vs = [V[v] for v in polys[fi]]
            n = np.cross(vs[1]-vs[0], vs[2]-vs[0])
            print('   face', fi, 'verts', [tuple(round(x,4) for x in v) for v in vs], 'n', [round(x,2) for x in n])
