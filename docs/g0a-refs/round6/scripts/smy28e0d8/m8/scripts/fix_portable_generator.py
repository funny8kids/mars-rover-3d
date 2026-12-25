# portable_generator.glb repair (pure array surgery on the GLB, run inside Blender):
#   * drop the 61 opposite-facing coincident slit-lip triangles on the +x vent panel (z-fight)
#   * drop the stray hidden 2-triangle panel floating 2 cm behind the rear wall
# All POSITION / NORMAL / TEXCOORD_0 bytes of surviving corners are preserved bit-for-bit.
# Run: PYTHONHASHSEED=0 blender --background --python fix_portable_generator.py -- <in.glb> <out.glb>
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbpatch as GP

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
J, BIN = GP.read_glb(SRC)
node = [i for i, n in enumerate(J['nodes']) if n.get('name') == 'portable_generator'][0]
mi = J['nodes'][node]['mesh']
prims = J['meshes'][mi]['primitives']
matname = [J['materials'][p['material']]['name'] for p in prims]
main_idx = matname.index('portable_generator')
p = prims[main_idx]
pos = GP.accessor_array(J, BIN, p['attributes']['POSITION']).astype(np.float64)
nrm = GP.accessor_array(J, BIN, p['attributes']['NORMAL']).astype(np.float64)
uv = GP.accessor_array(J, BIN, p['attributes']['TEXCOORD_0']).astype(np.float64)
idx = GP.accessor_array(J, BIN, p['indices']).astype(np.int64).reshape(-1, 3)
# world (Blender import frame): (x, -z, y); node has no transform (identity)
W = np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], axis=1)
Nw = np.stack([nrm[:, 0], -nrm[:, 2], nrm[:, 1]], axis=1)
tri_w = W[idx]                     # (T,3,3)
tri_n = Nw[idx]
# 1. duplicate opposite pairs: same vertex position set (rounded 4) -> keep the +x facing copy
key = np.round(tri_w, 4)
sig = {}
for t in range(len(idx)):
    k = tuple(sorted(map(tuple, key[t])))
    sig.setdefault(k, []).append(t)
drop = np.zeros(len(idx), bool)
ndup = 0
for k, ts in sig.items():
    if len(ts) < 2: continue
    ndup += 1
    nx = [tri_n[t, :, 0].mean() for t in ts]
    keep = int(np.argmax(nx))
    for j_, t in enumerate(ts):
        if j_ != keep: drop[t] = True
# 2. floating hidden 2-tri panel: centre y=0.19, normal +-y, area > 0.01, x 0.14..0.34, z 0.06..0.30
cen = tri_w.mean(axis=1)
area = 0.5 * np.linalg.norm(np.cross(tri_w[:, 1] - tri_w[:, 0], tri_w[:, 2] - tri_w[:, 0]), axis=1)
nquad = 0
for t in range(len(idx)):
    if abs(cen[t, 1] - 0.19) < 0.003 and abs(tri_n[t, :, 1].mean()) > 0.99 and area[t] > 0.01 \
       and 0.14 < cen[t, 0] < 0.34 and 0.06 < cen[t, 2] < 0.30 and not drop[t]:
        drop[t] = True; nquad += 1
print('PG drop dup', int(drop.sum()) - nquad, 'groups', ndup, 'quad', nquad)
keep_tris = idx[~drop]
# compact vertices
used = np.unique(keep_tris)
remap = -np.ones(len(pos), np.int64); remap[used] = np.arange(len(used))
new_idx = remap[keep_tris]
gp = [dict(mat='portable_generator', pos=pos[used].astype('<f4'), nrm=nrm[used].astype('<f4'),
           uv=uv[used].astype('<f4'), idx=new_idx.reshape(-1))]
for k, pr in enumerate(prims):
    if k != main_idx:
        gp.append(dict(mat=matname[k], pos=GP.accessor_array(J, BIN, pr['attributes']['POSITION']).astype('<f4'),
                       nrm=GP.accessor_array(J, BIN, pr['attributes']['NORMAL']).astype('<f4'),
                       uv=GP.accessor_array(J, BIN, pr['attributes']['TEXCOORD_0']).astype('<f4'),
                       idx=GP.accessor_array(J, BIN, pr['indices']).reshape(-1)))
# keep original primitive order
order = [main_idx] + [k for k in range(len(prims)) if k != main_idx]
gp_ordered = [None] * len(prims)
gp_ordered[main_idx] = gp[0]
others = gp[1:]
oi = 0
for k in range(len(prims)):
    if k != main_idx:
        gp_ordered[k] = others[oi]; oi += 1
J, BIN = GP.set_mesh_prims(J, BIN, mi, gp_ordered)
J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
print('PGFIX tris', sum(len(p['idx']) // 3 for p in gp_ordered), 'verts', sum(len(p['pos']) for p in gp_ordered), 'bytes', os.path.getsize(OUT))
