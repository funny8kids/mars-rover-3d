#!/usr/bin/env python3
"""WP-R8 roadster repair script (headless Blender not required; runs under system python3).
Input : .scratch/latest/roadster.glb (byte-identical to smy28e0d8/m3/out/roadster.glb)
Output: out/roadster.glb  (same file length; only the patched accessor bytes differ)

Repairs:
  A) 2 inverted closed shells: rim_-0.92_-1.5 / rim_-0.92_1.55 (signed volume -0.04553 m3 each).
     Both share index accessor 99 (280 tris); reverse every triangle's winding once and negate
     their own NORMAL accessors (97 / 101). Mirrored geometry become outward-facing like the
     two +x rims (volume +0.04553 m3, stored normals consistent with winding).
  B) Coplanar visible pair glass ~ cabin (3 pairs, 0.13787 m2, plane normal (0,+0.58,+0.81) Blender
     / (0,+0.81,-0.58) glTF, plane separation 1.4 mm < copl_tol 3.94 mm).
     The glass canopy is the outer shell (also defines bbox z_max = 1.256); the cabin shell is
     inside it.  Translate the whole cabin mesh inward along -n by 4.0 mm (rigid, bbox-neutral),
     raising the plane separation to 5.4 mm > copl_tol.  Normals/UV/indices untouched.
Everything else (nodes, hierarchy, TRS, materials, textures/images bytes, JSON chunk) is
untouched: the script only overwrites bytes inside POSITION/NORMAL/indices accessor ranges.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbpatch import Glb

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
INP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, '.scratch', 'latest', 'roadster.glb')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'out', 'roadster.glb')
OUT = os.path.abspath(OUT)

CABIN_SINK = 0.004  # metres, along -normal of the rear-window overlap plane

g = Glb(INP)
orig_len = g.len

# ---- A) flip the two inverted rim shells ------------------------------------------------
seen = set()
for nm in ('rim_-0.92_-1.5', 'rim_-0.92_1.55'):
    g.flip_prim(nm, seen)
print('flipped shells: rim_-0.92_-1.5, rim_-0.92_1.55 (shared index accessor flipped once; normals 101/97 negated)')

# ---- B) sink cabin 4 mm along the overlap plane normal --------------------------------
W = g.world_matrices()
cni = g.node_by_name('cabin')
assert np.allclose(W[cni], np.eye(4), atol=1e-6), 'cabin world matrix not identity'
prims = g.prims_of_node(cni)
assert len(prims) == 1
pos = g.read_acc(prims[0]['attributes']['POSITION']).astype(np.float64)
idx = g.read_acc(prims[0]['indices']).reshape(-1, 3).astype(np.int64)
a = pos[idx[:, 0]]; b = pos[idx[:, 1]]; c = pos[idx[:, 2]]
cr = np.cross(b - a, c - a)
ar = np.linalg.norm(cr, axis=1) * 0.5
nrm = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-30)[:, None]
# glTF-space rear-window plane: Blender normal (0, 0.58, 0.81) -> glTF (0, 0.81, -0.58)
sel = (np.abs(nrm[:, 0]) < 0.05) & (nrm[:, 1] > 0.7) & (nrm[:, 2] < -0.5) & (ar > 1e-4)
assert sel.sum() > 0, 'rear-window faces not found'
n0 = (nrm[sel] * ar[sel, None]).sum(axis=0)
n0 /= np.linalg.norm(n0)
print('rear-window plane normal (glTF) =', [round(float(v), 6) for v in n0], 'faces=', int(sel.sum()))
assert abs(n0[0]) < 1e-3 and n0[1] > 0.75 and n0[2] < -0.5
delta = -CABIN_SINK * n0
_, dl = g.translate_node('cabin', delta)
print('cabin world delta (glTF) =', [round(float(v), 6) for v in delta],
      'local delta =', [round(float(v), 6) for v in dl])
assert abs(delta[0]) < 1e-9

accs = g.refresh_position_minmax(('cabin',))
print('refreshed POSITION min/max on accessors', accs)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
g.save(OUT)
assert os.path.getsize(OUT) == orig_len, 'file length changed'
print('saved', OUT, 'bytes', os.path.getsize(OUT), '(unchanged length; JSON+textures untouched)')
