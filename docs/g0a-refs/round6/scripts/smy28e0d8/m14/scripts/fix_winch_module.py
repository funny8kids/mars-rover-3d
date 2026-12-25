# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: modules/winch_module.glb.

 P0  top tie brace (crew_frame_mesh component, z 0.184..0.208) floated 39 mm
     above the cheek plates (top 0.145) and 49 mm above the gearbox; lowered
     39 mm so it laps onto both cheeks (x overlap 23 mm) at z 0.145..0.169.
 P1  the 4 fairlead rollers floated inside the cage: vertical rollers were
     200 mm in a 222 mm window (11 mm gaps to the bars), horizontal rollers
     220 mm between cheeks 228 mm apart (4 mm gaps).  Vertical rollers
     lengthened to 230 mm (z -0.085..0.145, 4 mm into both bars), horizontal
     rollers to 240 mm (x +-0.120, 6 mm into both cheeks).
 P1  the 2 top axle pins floated 5 mm above the top bar (z 0.168..0.182 vs bar
     top 0.163); moved -9 mm to z 0.159..0.173 (4 mm into the bar, 10 mm proud).
 P1  both fairlead stays only lapped 1 mm onto the cheek side; moved 10 mm
     inward (11 mm lap onto the cheek, still spans to the roller window).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_winch_module.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
from mathutils import Vector

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)

frame = K.get("crew_frame_mesh")
vids = K.select_component_verts(frame, (-0.315, -0.1225, 0.184), (0.315, -0.0675, 0.208), tol=0.003)
print("TOP_BRACE verts", len(vids))
K.edit_verts(frame, vids, lambda w: w + Vector((0, 0, -0.039)))

paint = K.get("crew_paint_mesh")
v1 = K.select_component_verts(paint, (0.135, -0.28, 0.005), (0.295, -0.23, 0.055), tol=0.003)
v2 = K.select_component_verts(paint, (-0.295, -0.28, 0.005), (-0.135, -0.23, 0.055), tol=0.003)
print("STAYS verts", len(v1), len(v2))
K.edit_verts(paint, v1, lambda w: w + Vector((-0.010, 0, 0)))
K.edit_verts(paint, v2, lambda w: w + Vector((0.010, 0, 0)))

iron = K.get("tap_iron_mesh")
# vertical rollers (z-scaled about z=0.030)
for x0, x1 in ((0.047, 0.103), (-0.103, -0.047)):
    vids = K.select_component_verts(iron, (x0, -0.343, -0.07), (x1, -0.287, 0.13), tol=0.003)
    print("ROLLER_V verts", x0, len(vids))
    K.edit_verts(iron, vids, lambda w: Vector((w.x, w.y, 0.030 + (w.z - 0.030) * 1.15)))
# horizontal rollers (x-scaled about x=0)
for z0, z1 in ((0.077, 0.133), (-0.073, -0.017)):
    vids = K.select_component_verts(iron, (-0.11, -0.343, z0), (0.11, -0.287, z1), tol=0.003)
    print("ROLLER_H verts", z0, len(vids))
    K.edit_verts(iron, vids, lambda w: Vector((w.x * (240.0 / 220.0), w.y, w.z)))
# top axle pins (z 0.168..0.182 -> -9 mm)
for x0, x1 in ((0.111, 0.139), (-0.139, -0.111)):
    vids = K.select_component_verts(iron, (x0, -0.329, 0.168), (x1, -0.301, 0.182), tol=0.002)
    print("AXLE_PIN_V verts", x0, len(vids))
    K.edit_verts(iron, vids, lambda w: w + Vector((0, 0, -0.009)))

K.export(dst)
print("FIX_DONE winch_module ->", dst)
