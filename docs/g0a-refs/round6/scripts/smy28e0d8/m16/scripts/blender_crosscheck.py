# Blender-side independent cross-check of a GLB (second oracle vs pure-Python audit).
# Run: RSB_OUT=<abs json> PYTHONHASHSEED=0 <repo>/.scratch/blender/squashfs-root/AppRun \
#        --background --python .ultramath/smy28e0d8/m16/scripts/blender_crosscheck.py -- <abs.glb> [out.json]
import json
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GLB = os.path.abspath(argv[0])
OUT = argv[1] if len(argv) > 1 else os.environ.get('RSB_OUT')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
deps = bpy.context.evaluated_depsgraph_get()

tris = []
verts_world = []
mat_names = []
obj_names = []
tris_total = 0
raw_verts_total = 0
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    obj_names.append(o.name)
    me = o.data
    me.calc_loop_triangles()
    nv = len(me.vertices)
    co = np.empty(nv * 3, dtype=np.float64)
    me.vertices.foreach_get('co', co)
    co = co.reshape(nv, 3)
    M = np.array(o.matrix_world, dtype=np.float64)
    w = co @ M[:3, :3].T + M[:3, 3]
    verts_world.append(w)
    lt = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', lt)
    tris.append(lt.reshape(-1, 3))
    tris_total += len(me.loop_triangles)
    raw_verts_total += nv
    for m in me.materials:
        mat_names.append(m.name if m else '')

P = np.concatenate(verts_world, axis=0) if verts_world else np.zeros((0, 3))
T = np.concatenate(tris, axis=0) if tris else np.zeros((0, 3), dtype=np.int32)
# offset triangle indices per object
off = 0
blocks = []
for t, w in zip(tris, verts_world):
    blocks.append(t + off)
    off += len(w)
T = np.concatenate(blocks, axis=0) if blocks else np.zeros((0, 3), dtype=np.int64)

# weld 0.1 mm (Q=1e4) and topology
q = np.rint(P / 1e-4).astype(np.int64)
qs = np.ascontiguousarray(q).view(np.dtype([('x', '<i8'), ('y', '<i8'), ('z', '<i8')])).ravel()
uq, inv = np.unique(qs, return_inverse=True)
nv_w = int(uq.size)
tw = inv[T]
a = tw; b = np.roll(tw, -1, axis=1)
lo = np.minimum(a, b); hi = np.maximum(a, b)
ek = (lo.astype(np.int64) * (nv_w + 1) + hi).ravel()
eu, ec = np.unique(ek, return_counts=True)
p0 = P[T[:, 0]]; p1 = P[T[:, 1]]; p2 = P[T[:, 2]]
area2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
res = dict(
    glb=GLB,
    blender_version=bpy.app.version_string,
    objects=len(obj_names),
    tris=int(len(T)),
    raw_verts=int(len(P)),
    welded_verts=nv_w,
    boundary_edges=int((ec == 1).sum()),
    nonmanifold_edges=int((ec > 2).sum()),
    degenerate_tris=int((area2 <= 2e-12).sum()),
    bbox_min=[round(float(x), 6) for x in P.min(axis=0)] if len(P) else None,
    bbox_max=[round(float(x), 6) for x in P.max(axis=0)] if len(P) else None,
    materials=sorted(set(mat_names)),
    object_names=sorted(obj_names)[:400],
)
print('CROSSCHECK', json.dumps({k: v for k, v in res.items() if k != 'object_names'}))
if OUT:
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    json.dump(res, open(OUT, 'w'), indent=1)
