# A4 · cargo_pod.glb — modular 160 kg-class cargo pod for the m4 Rig Lab cargo slot.
#
# Design brief (docs/GDD/12-art-pipeline.md §6.1 item 6; docs/GDD-refs/m4/GDD-RigLab.md §8.3):
#   * ≤ 2,500 tris LOD0, origin at the m4 hardpoint datum hp_bed.
#   * Local frame: Blender z up, -Y = vehicle nose (glTF +Z).  Identity rotation at hp_bed.
#   * T-8 bed fit (sol_truck.py): usable tray y 0.829..2.055, inner half-width 0.714 at the
#     sail-post pinch.  With hp_bed at Blender y=1.49 the pod half-length is 0.555 m
#     (envelope 1.111 m along the bed) and half-width 0.7005 m, so it clears the tailgate,
#     the front bulkhead and both sail posts.  Its four feet rest on the bed-rib crest
#     (z=1.070) via the fitted 15 mm shim on the nominal hp_bed height (z=1.06).
#   * Lock down: 4 corner twist-lock feet + 4 over-centre side latches + dark clamshell seam.
#   * Readable hard surface: two-tone lofted clamshell with formed shoulder/chamfered ends,
#     4 corner armour castings, 4 vertical stiffener ribs, roof inspection hatch + grab rail,
#     galvanised grab handles, rear vents/hinges, front connector panel with status LED.
#   * 6 materials (crew_paint / crew_frame / tap_iron / drum_yellow / emissive / a4_decal).
#
# Run:  python3 forge_decals.py
#       PYTHONHASHSEED=0 RSB_OUT="$PWD/out" \
#         <blender> --background --python build_cargo_pod.py
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import a4kit
from a4kit import (Bundle, init_materials, init_decals, plain_box, bolt, tube, decal_quad,
                   loft_rings, dims_report, tri_count, crash_guard, empty, rbox, cyl,
                   torus, purge, export, smooth_angle, mesh_obj, MATS)

bpy.ops.wm.read_factory_settings(use_empty=True)
init_materials(); init_decals()
B = Bundle()

# ── footprint constants (metres) ──────────────────────────────────────────────────────
Z0 = 0.060          # underside of the shell above the skid
Z_SEAM = 0.545      # clamshell split line (tub top / lid bottom)
Y_END = 0.520       # tapered shell end station
Y_BODY = 0.480      # full-section station
Y_BELT = 0.495      # seam-belt end station

# 12-point tub cross-section (x,z): bottom centre -> right flank -> top centre -> left flank
TUB_RING = [(0.000, Z0), (0.548, Z0), (0.622, 0.092), (0.644, 0.155),
            (0.650, 0.420), (0.642, Z_SEAM), (0.000, Z_SEAM),
            (-0.642, Z_SEAM), (-0.650, 0.420), (-0.644, 0.155),
            (-0.622, 0.092), (-0.548, Z0)]
# 14-point lid cross-section: formed shoulder + crowned roof
LID_RING = [(0.000, Z_SEAM), (0.642, Z_SEAM), (0.660, 0.558), (0.660, 0.585),
            (0.636, 0.642), (0.548, 0.742), (0.420, 0.792), (0.000, 0.805),
            (-0.420, 0.792), (-0.548, 0.742), (-0.636, 0.642),
            (-0.660, 0.585), (-0.660, 0.558), (-0.642, Z_SEAM)]
# 12-point seam belt: a 27 mm flange standing 12 mm proud of the shell
BELT_RING = [(0.000, 0.522), (0.632, 0.522), (0.656, 0.528), (0.662, 0.548),
             (0.662, 0.572), (0.650, 0.578), (0.000, 0.578),
             (-0.650, 0.578), (-0.662, 0.572), (-0.662, 0.548),
             (-0.656, 0.528), (-0.632, 0.522)]


def station(ring, y, sx=1.0, sz=1.0, zref=Z0):
    return [(x * sx, y, zref + (z - zref) * sz) for x, z in ring]


def build_shell():
    # tapered end stations make the pod ends chamfer in plan and in elevation
    tub = loft_rings("tub", [station(TUB_RING, -Y_END, .945, .955),
                             station(TUB_RING, -Y_BODY, 1.0, 1.0),
                             station(TUB_RING, Y_BODY, 1.0, 1.0),
                             station(TUB_RING, Y_END, .945, .955)], "crew_paint", shade=30)
    B.add(tub, "crew_paint")
    lid = loft_rings("lid", [station(LID_RING, -Y_END, .945, .955, Z_SEAM),
                             station(LID_RING, -Y_BODY, 1.0, 1.0, Z_SEAM),
                             station(LID_RING, Y_BODY, 1.0, 1.0, Z_SEAM),
                             station(LID_RING, Y_END, .945, .955, Z_SEAM)], "crew_paint", shade=30)
    B.add(lid, "crew_paint")
    belt = loft_rings("seam_belt", [station(BELT_RING, -Y_BELT, .958, 1.0, 0.522),
                                    station(BELT_RING, Y_BELT, .958, 1.0, 0.522)],
                      "crew_frame", shade=30)
    B.add(belt, "crew_frame")


def build_skid():
    # twin skid rails + cross members + four twist-lock feet (z=0 is the mounting datum)
    for s in (-1, 1):
        B.add(rbox("skid_rail", 0.095, 0.980, 0.058, (s * 0.50, 0.0, 0.029),
                   None, bevel_r=0.012, segs=1), "crew_frame")
        B.add(rbox("cross_member", 1.04, 0.075, 0.048, (0.0, s * 0.335, 0.034),
                   None, bevel_r=0.010, segs=1), "crew_frame")
    for sx in (-1, 1):
        for sy in (-1, 1):
            fx, fy = sx * 0.52, sy * 0.400
            B.add(rbox("mount_foot", 0.165, 0.165, 0.064, (fx, fy, 0.032),
                       None, bevel_r=0.014, segs=1), "crew_frame")
            # twist-lock pin through the foot + its flat yellow locking lever on top
            B.add(bolt("lock_pin", (sx * 0.612, fy, 0.032), "X", r=0.020, h=0.036, sides=6),
                  "tap_iron")
            B.add(plain_box("lock_lever", 0.085, 0.026, 0.014,
                            (sx * 0.630, fy, 0.046), "drum_yellow",
                            rot=(0, 0, sx * sy * 0.35)), "drum_yellow")


def build_frame_details():
    # corner armour castings (4) wrap the tub corners; vertical stiffener ribs (4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(rbox("corner_guard", 0.062, 0.094, 0.400,
                       (sx * 0.633, sy * 0.478, 0.286), None, bevel_r=0.014, segs=1),
                  "crew_frame")
        for sy in (-1, 1):
            B.add(rbox("stiffener_rib", 0.026, 0.075, 0.345,
                       (sx * 0.648, sy * 0.360, 0.278), None, bevel_r=0.008, segs=1),
                  "crew_frame")
    # horizontal rub rail under the seam, both flanks (ties the ribs together)
    for sx in (-1, 1):
        B.add(rbox("rub_rail", 0.020, 0.860, 0.034,
                   (sx * 0.644, 0.0, 0.475), None, bevel_r=0.007, segs=1), "crew_frame")


def build_latches():
    # Over-centre latches (4): galvanised base plate on the seam, yellow lever, pivot rod.
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(rbox("latch_plate", 0.018, 0.090, 0.150,
                       (sx * 0.666, sy * 0.232, 0.532), None, bevel_r=0.006, segs=1),
                  "tap_iron")
            B.add(rbox("latch_lever", 0.022, 0.062, 0.152,
                       (sx * 0.680, sy * 0.232, 0.505), None, bevel_r=0.007, segs=1,
                       rot=(0, sx * 0.11, 0)), "drum_yellow")
            B.add(bolt("latch_pivot", (sx * 0.670, sy * 0.232, 0.588), "Y",
                       r=0.014, h=0.104, sides=6), "tap_iron")


def build_roof():
    # inspection hatch with 4 bolts + grab rail, two dark anti-slip ribs, two lifting eyes
    B.add(rbox("roof_hatch", 0.400, 0.260, 0.020, (0.0, 0.090, 0.812),
               None, bevel_r=0.008, segs=1), "crew_frame")
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(bolt("hatch_bolt", (sx * 0.155, 0.090 + sy * 0.095, 0.826), "Z",
                       r=0.011, h=0.014), "tap_iron")
    B.add(tube("hatch_handle", [(-0.070, 0.195, 0.826), (-0.070, 0.195, 0.856),
                                (0.070, 0.195, 0.856), (0.070, 0.195, 0.826)],
               0.010, "tap_iron", verts=6, steps=1), "tap_iron")
    for sx in (-1, 1):
        B.add(rbox("roof_rib", 0.046, 0.420, 0.016, (sx * 0.305, -0.150, 0.812),
                   None, bevel_r=0.005, segs=1), "crew_frame")
        # welded lifting eye, torus standing half out of the roof corner
        B.add(torus("lifting_eye", (sx * 0.395, -0.330, 0.798), (0, 1, 0), (1, 0, 0),
                    0.036, 0.009, None, maj=8, mino=4), "tap_iron")


def build_ends():
    # front (-Y) connector panel: dark backplate, 2 galvanised ports, LED strip, yellow tag
    B.add(rbox("iface_plate", 0.440, 0.024, 0.220, (0.0, -0.523, 0.360),
               None, bevel_r=0.009, segs=1), "crew_frame")
    for sx in (-1, 1):
        B.add(cyl("iface_port", 0.040, 0.030, (sx * 0.130, -0.541, 0.385), None,
                  rot=(math.pi / 2, 0, 0), verts=10, br=0.0), "tap_iron")
        B.add(cyl("iface_socket", 0.022, 0.036, (sx * 0.130, -0.544, 0.385), None,
                  rot=(math.pi / 2, 0, 0), verts=8, br=0.0), "crew_frame")
    B.add(plain_box("status_led", 0.170, 0.012, 0.022, (0.0, -0.538, 0.315),
                    "emissive"), "emissive")
    B.add(rbox("hazard_tag", 0.190, 0.012, 0.052, (0.0, -0.536, 0.270),
               None, bevel_r=0.003, segs=1), "drum_yellow")
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(bolt("iface_bolt", (sx * 0.188, -0.537, 0.360 + sy * 0.082), "Y",
                       r=0.010, h=0.014), "tap_iron")
    # rear (+Y): two galvanised grab handles, three louvre slots, two seam hinges
    for sx in (-1, 1):
        B.add(tube("grab_handle", [(sx * 0.300, 0.508, 0.300), (sx * 0.300, 0.543, 0.300),
                                   (sx * 0.300, 0.543, 0.420), (sx * 0.300, 0.508, 0.420)],
                   0.012, "tap_iron", verts=5, steps=1), "tap_iron")
        B.add(bolt("hinge_barrel", (sx * 0.340, 0.522, 0.556), "X",
                   r=0.020, h=0.090, sides=6), "tap_iron")
    for z in (0.318, 0.354, 0.390):
        B.add(plain_box("vent_slot", 0.220, 0.010, 0.016, (0.0, 0.522, z), "crew_frame"),
              "crew_frame")


def build_decals():
    # stencil decal on both flanks between the stiffener ribs (0.50 x 0.15 m, 1:1 UV)
    for sx, facing in ((1, "X+"), (-1, "X-")):
        B.add(decal_quad("decal_%s" % ("R" if sx > 0 else "L"),
                         (sx * 0.6535, 0.0, 0.300), facing, 0.50, 0.15, "cargo_decal"),
              "cargo_decal")


if __name__ == "__main__":
    crash_guard("CARGO_POD")
    purge()
    ROOT = empty("cargo_pod")
    build_shell()
    build_skid()
    build_frame_details()
    build_latches()
    build_roof()
    build_ends()
    build_decals()
    parts = B.finish(ROOT)
    # hardpoint socket Empty at the m4 hp_bed datum (identity transform) — the contract
    # the game binds to; its local origin is where the vehicle hardpoint sits.
    sock = empty("hp_bed_socket", (0, 0, 0))
    sock.parent = ROOT
    mn, mx = dims_report(parts)
    ROOT["slot"] = "cargo"
    ROOT["hardpoint"] = "hp_bed"
    ROOT["tris"] = tri_count(parts)
    ROOT["envelope_m"] = [round(mx.x - mn.x, 3), round(mx.y - mn.y, 3), round(mx.z - mn.z, 3)]
    export(ROOT, "cargo_pod.glb")
    print("CARGO_POD_MESHES", len(parts), "MATS", len({o.data.materials[0].name for o in parts}))
    print("CARGO_POD_TRIS", tri_count(parts))
    print("CARGO_POD_BOUNDS", [round(v, 4) for v in mn], [round(v, 4) for v in mx])
    print("CARGO_POD_DONE")
