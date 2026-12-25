#!/usr/bin/env python3
"""WP-R8 rover repair script (headless Blender not required; runs under system python3).
Input : .scratch/latest/rover.glb (byte-identical to smy28e0d8/m3/out/rover.glb)
Output: out/rover.glb  (same file length; only the patched accessor bytes differ)

Repairs the two assigned visible-coplanar groups:
  A) deck ~ solar_cells2 (2 pairs, 0.76440 m2, n=+Z Blender / +Y glTF):
     solar_cells2 is a 10 mm cell plate buried in the solid deck slab (deck top z=1.500,
     plate top z=1.4985: separation 1.5 mm < copl_tol 3.178 mm).  Translate the whole plate
     down 3.5 mm -> plate z 1.4850..1.4950: separation from deck top 5.0 mm > 3.178 mm and
     still 5.0 mm from the deck top surface (< attachment tol 7.94 mm; nearest geometry is
     cradle_base at 2.0 mm).  No bbox / normal / UV change.
  B) bayrim_+-1 ~ bayin_+-1 (8 pairs, 0.28800 m2, n=+-X):
     bayin is a 16 mm box whose outer face is flush with bayrim's outer face (x=+-1.0900);
     louvers protrude to +-1.0980 and bayout sits at +-1.065..1.085.  Whole-box shifts in
     either direction land on louver / bayout planes, so only the outer face of bayin is
     extruded 4.0 mm outward (x=+-1.0940): 4.0 mm from the rim face (1.090) and 4.0 mm from
     the louver face (1.098), both > copl_tol 3.178 mm ; inner face stays at +-1.0740
     (4.0 mm from louver inner face 1.078).  Box stays closed; side faces stay planar,
     normals/UV/indices untouched.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbpatch import Glb

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
INP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, '.scratch', 'latest', 'rover.glb')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'out', 'rover.glb')
OUT = os.path.abspath(OUT)

CELLS_SINK = 0.0035   # metres down (glTF -Y)
BAYIN_OUT = 0.0040    # metres outward (+-X)

g = Glb(INP)
orig_len = g.len
W = g.world_matrices()

# ---- A) sink solar_cells2 3.5 mm ------------------------------------------------
scni = g.node_by_name('solar_cells2')
assert np.allclose(W[scni], np.eye(4), atol=1e-6)
_, dl = g.translate_node('solar_cells2', (0.0, -CELLS_SINK, 0.0))
print('solar_cells2 world delta (glTF) = (0, %.4f, 0) local = %s' % (-CELLS_SINK, [round(float(v), 6) for v in dl]))

# ---- B) extrude bayin outer faces 4 mm outward ------------------------------------
for nm, sign in (('bayin_1', 1.0), ('bayin_-1', -1.0)):
    ni = g.node_by_name(nm)
    assert np.allclose(W[ni], np.eye(4), atol=1e-6)
    prims = g.prims_of_node(ni)
    assert len(prims) == 1
    ai = prims[0]['attributes']['POSITION']
    pos = g.read_acc(ai).astype(np.float64)
    if sign > 0:
        sel = pos[:, 0] > 1.089
    else:
        sel = pos[:, 0] < -1.089
    assert sel.sum() >= 4, (nm, int(sel.sum()))
    if sign > 0:
        assert pos[sel, 0].max() < 1.0901 and pos[~sel, 0].max() < 1.0741
    else:
        assert pos[sel, 0].min() > -1.0901 and pos[~sel, 0].min() > -1.0741
    pos[sel, 0] += sign * BAYIN_OUT
    g.write_acc(ai, pos.astype(np.float32))
    print('%s: moved %d outer-face verts by %+.4f m -> x range [%.4f, %.4f]' % (
        nm, int(sel.sum()), sign * BAYIN_OUT, float(pos[:, 0].min()), float(pos[:, 0].max())))

accs = g.refresh_position_minmax(('solar_cells2', 'bayin_1', 'bayin_-1'))
print('refreshed POSITION min/max on accessors', accs)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
g.save(OUT)
assert os.path.getsize(OUT) == orig_len, 'file length changed'
print('saved', OUT, 'bytes', os.path.getsize(OUT), '(unchanged length; JSON+textures untouched)')
