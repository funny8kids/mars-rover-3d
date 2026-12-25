"""WP-R12 build: reactor_tap.glb residual coplanar cleanup (headless-Blender-run GLB patcher).

Input : .scratch/latest/reactor_tap.glb
Output: out/reactor_tap.glb

m2 same-metric residual before: 220 coplanar pairs / 0.0593 m2 total,
0.0569 m2 visible (196 pairs).  All node TRS/hierarchy/materials/textures/
UVs/normals/indices untouched; only vertex POSITION data of 44 nodes moves.

  1. braces (24 nodes brace{side}_{bay}_{sign}, 44 tris each; a diagonal truss
     X per bay/side, both signs share one 50 mm slab -> all their parallel
     side faces were coincident and overlap where the diagonals cross and at
     shared bay corners: 160 pairs / 0.0534 m2 visible).
     Shift sign=+1 5 mm outward and sign=-1 5 mm inward along the side normal
     (glTF Y-up frame: side0 -z, side1 +x, side2 +z, side3 -x): the two crossing families are
     now 10 mm apart in thickness (bucket width 3.3 mm, copl_tol 5.27 mm) and
     both still sit inside the 100 mm corner leg sections (0.55..0.65).
  2. rails rail{side}_{level} (16 nodes) and guardrails guardrail{side}
     (4 nodes): four boxes butt-overlap at square corners with identical top
     and bottom planes (32+28 pairs, 0.0028 m2 visible + bevel corner pairs).
     guardrail0/2 also trimmed in x 0.72 -> 0.705 to separate the vertical
     corner-bevel planes (normal (+-0.71,0,-+0.71)) from guardrail1/3.
     Shift sides 0,2 by -4 mm and sides 1,3 by -16 mm vertically (glTF Y): adjacent sides
     differ 12 mm (corner bevel faces 0.577*12 = 6.9 mm apart > copl_tol
     5.27 mm), still 50 mm/29 mm overlap at corners and still embedded in
     the corner posts / legs.  Guardrail top stays 12 mm below the post top
     (5.25) so no new coplanar pair with the post cap.

Run:  Blender --background --python scripts/build_reactor_tap.py -- [src.glb] [dst.glb] [--dry]
"""
import os
import sys
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbpatch import Glb

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DRY = '--dry' in argv
argv = [a for a in argv if a != '--dry']
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
SRC = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(REPO, '.scratch', 'latest', 'reactor_tap.glb')
DST = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(REPO, '.ultramath', 'smy2cen3n', 'm12', 'out', 'reactor_tap.glb')

# glTF (Y-up) world frame: side0 plane z=-0.6, side1 x=+0.6, side2 z=+0.6, side3 x=-0.6
OUTWARD = {0: np.array([0.0, 0.0, -1.0]), 1: np.array([1.0, 0.0, 0.0]),
           2: np.array([0.0, 0.0, 1.0]), 3: np.array([-1.0, 0.0, 0.0])}
DZ = {0: -0.004, 2: -0.004, 1: -0.016, 3: -0.016}

g = Glb(SRC)
moved = {'brace': 0, 'rail': 0, 'guardrail': 0}


def shift_node(name, delta_world):
    ns = g.nodes_with_name(name)
    assert len(ns) == 1, (name, len(ns))
    ni, nd = ns[0]
    assert 'mesh' in nd
    R = g.node_rot(nd)
    dloc = R.T @ delta_world
    ais = g.pos_accessors_of_mesh(nd['mesh'])
    assert len(ais) == 1, (name, len(ais))
    P = g.read_acc(ais[0])
    P = P + dloc[None, :]
    if not DRY:
        g.write_acc(ais[0], P, is_pos=True)
    return len(P)


for nd in g.j['nodes']:
    nm = nd.get('name', '')
    m = re.fullmatch(r'brace(\d)_(\d)_(-?1)', nm)
    if m:
        side = int(m.group(1))
        sign = int(m.group(3))
        nv = shift_node(nm, OUTWARD[side] * (0.005 * sign))
        assert 40 <= nv <= 100, (nm, nv)
        moved['brace'] += 1
        continue
    m = re.fullmatch(r'rail(\d)_(\d)', nm)
    if m:
        side = int(m.group(1))
        nv = shift_node(nm, np.array([0.0, DZ[side], 0.0]))
        assert 40 <= nv <= 100, (nm, nv)
        moved['rail'] += 1
        continue
    m = re.fullmatch(r'guardrail(\d)', nm)
    if m:
        side = int(m.group(1))
        nv = shift_node(nm, np.array([0.0, DZ[side], 0.0]))
        assert 40 <= nv <= 100, (nm, nv)
        moved['guardrail'] += 1
        continue

# guardrail0/2 run along world x; trim their x extent 0.72 -> 0.705 so their
# vertical corner-bevel planes (normal (+-0.71, 0, -+0.71)) no longer coincide
# with guardrail1/3's corner bevels (15 mm plan offset -> 10.6 mm plane offset
# > copl_tol 5.27 mm); the boxes still overlap 28 mm at each corner.
for nm in ('guardrail0', 'guardrail2'):
    ns = g.nodes_with_name(nm)
    nd = ns[0][1]
    assert nd.get('translation', [0, 0, 0])[0] == 0.0 and 'scale' not in nd, nm
    q = nd.get('rotation', [0, 0, 0, 1])
    assert abs(q[0]) < 1e-6 and abs(q[2]) < 1e-6, (nm, q)  # rotation about Y only -> local x == world +-x
    ai = g.pos_accessors_of_mesh(nd['mesh'])[0]
    P = g.read_acc(ai)
    P[:, 0] *= (0.705 / 0.72)
    if not DRY:
        g.write_acc(ai, P, is_pos=True)

assert moved == {'brace': 24, 'rail': 16, 'guardrail': 4}, moved
print('REACTOR_TAP moved nodes:', moved, '(braces +-5 mm thickness, rails/guardrails dz -4/-16 mm)')
if DRY:
    print('REACTOR_TAP_DRY_RUN_OK')
else:
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    n = g.save(DST)
    print('REACTOR_TAP_BUILD_DONE', DST, n)
