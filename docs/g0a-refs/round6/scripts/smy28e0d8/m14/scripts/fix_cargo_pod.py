# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: modules/cargo_pod.glb.

 P1  7 non-manifold edges (4 faces each) along the tub/lid seam at z=0.545:
     the tub top cap and lid bottom cap were two coincident internal faces
     (normal -Z / +Z, 0.308 m2 each) whose shared seam perimeter was welded.
     Both internal caps are deleted -> tub + lid become ONE closed manifold
     shell (0 boundary, 0 non-manifold, 0 degenerate) hidden under the seam belt.
 P1  both roof anti-slip ribs floated 8.4 mm above the crowned roof (rib bottom
     0.804 vs roof surface 0.7948..0.7963 at x=0.305); lowered 12 mm so they
     seat 3-4 mm into the roof.
 P2  stencil decal cards stood 4-7 mm proud of the tapered flank; pulled in by
     3.5 mm to 1-3.5 mm stand-off.

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_cargo_pod.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)

paint = K.get("crew_paint_mesh")
n = K.delete_faces(paint, lambda c, nrm, a: abs(c.z - 0.545) < 2e-4 and abs(nrm.z) > 0.99 and a > 0.05)
print("CARGO_DELETED_CAPS", n)

frame = K.get("crew_frame_mesh")
for x0, x1 in ((0.282, 0.328), (-0.328, -0.282)):
    vids = K.select_component_verts(frame, (x0, -0.36, 0.804), (x1, 0.06, 0.820), tol=0.003)
    print("ROOF_RIB verts", x0, len(vids))
    K.edit_verts(frame, vids, lambda w: w + K.Vector((0, 0, -0.012)))

decal = K.get("cargo_decal_mesh")
def pull_in(w):
    if w.x > 0.3:
        w.x -= 0.0035
    elif w.x < -0.3:
        w.x += 0.0035
    return w
K.edit_world(decal, pull_in)

K.export(dst)
print("FIX_DONE cargo_pod ->", dst)
