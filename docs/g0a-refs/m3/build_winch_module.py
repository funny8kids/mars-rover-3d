# A4 · winch_module.glb — recovery winch for the m4 Rig Lab winch slot (winch2 class).
#
# Design brief (docs/GDD/12-art-pipeline.md §6.1 item 6; docs/GDD-refs/m4/GDD-RigLab.md §8.3):
#   * ≤ 2,500 tris LOD0, origin at the m4 hardpoint datum hp_front, identity rotation.
#   * Local frame: Blender z up, -Y = vehicle nose (glTF +Z); +Y = mount plate against the
#     vehicle bumper.  Rear adapter plate back face is at y = +0.118 m so the m4 hp_front
#     on T-8 (glTF z=+2.50) leaves a 7 mm stand-off to the real bumper face at y=-2.375.
#   * Parts: ribbed steel cable drum with two flanges + hubs, side cheek cradle, bottom skid,
#     bolted adapter plate + gussets, top tie brace, ivory ribbed motor with terminal box,
#     gearbox with bolted cover + free-spool lever, 4-roller fairlead on a pedestal with two
#     stays and a branded header plate, braided cable, yellow clevis + J-hook + safety latch.
#   * 6 materials, one shared decal atlas (a4_decal) with the cargo pod.
#
# Run:  python3 forge_decals.py
#       PYTHONHASHSEED=0 RSB_OUT="$PWD/out" \
#         <blender> --background --python build_winch_module.py
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import a4kit
from a4kit import (Bundle, init_materials, init_decals, plain_box, bolt, tube, decal_quad,
                   dims_report, tri_count, crash_guard, empty, rbox, cyl, ball, torus,
                   purge, export, smooth_angle, mesh_obj, MATS)
from rsbkit import limb

bpy.ops.wm.read_factory_settings(use_empty=True)
init_materials(); init_decals()
B = Bundle()

# ── datum constants ───────────────────────────────────────────────────────────────────
DY, DZ = -0.115, 0.030          # drum axis (y, z)
DR = 0.076                      # drum barrel radius
FLANGE_X = 0.238                # flange centres at x = ±FLANGE_X
BACK_Y = 0.108                  # rear mounting plate back face (towards vehicle, +Y)
TOP_BAR_Z = DZ + 0.122          # fairlead top bar centre = 0.152


def build_drum():
    # drum barrel + ribbed cable wrap (lofted radius modulation = 8 wound turns)
    B.add(cyl("drum_barrel", DR, 0.440, (0, DY, DZ), None,
              rot=(0, math.pi / 2, 0), verts=16, br=0.0), "tap_iron")
    xs = [-0.176 + i * 0.044 for i in range(9)]
    radii = [0.080 if i % 2 == 0 else 0.091 for i in range(9)]
    pts = [(x, DY, DZ) for x in xs]
    wrap = limb("cable_wrap", pts, radii, None, steps=1, verts=12, cap=True, shade=44)
    B.add(wrap, "tap_iron")
    for s in (-1, 1):
        B.add(cyl("drum_flange", 0.130, 0.020, (s * FLANGE_X, DY, DZ), None,
                  rot=(0, math.pi / 2, 0), verts=20, br=0.0), "crew_paint")
        B.add(cyl("drum_hub", 0.045, 0.030, (s * 0.256, DY, DZ), None,
                  rot=(0, math.pi / 2, 0), verts=10, br=0.0), "tap_iron")
        # 4 flange bolts on the visible gap between flange and cheek plate
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            B.add(bolt("flange_bolt", (s * 0.250, DY + 0.098 * math.cos(a),
                                       DZ + 0.098 * math.sin(a)), "X",
                       r=0.010, h=0.012), "tap_iron")


def build_cradle():
    # side cheek plates, bottom skid plate, rear adapter plate, gussets, mounting bolts
    for s in (-1, 1):
        B.add(rbox("cheek_plate", 0.026, 0.300, 0.250, (s * 0.305, -0.095, 0.020),
                   None, bevel_r=0.008, segs=1), "crew_frame")
        B.add(rbox("gusset", 0.045, 0.140, 0.110, (s * 0.215, 0.018, 0.010),
                   None, bevel_r=0.006, segs=1), "crew_frame")
        for sy in (-1, 1):
            B.add(bolt("mount_bolt", (s * 0.245, 0.082, 0.005 + sy * 0.068), "Y",
                       r=0.013, h=0.018), "tap_iron")
    B.add(rbox("base_plate", 0.640, 0.430, 0.024, (0.0, -0.135, -0.120),
               None, bevel_r=0.008, segs=1), "crew_frame")
    B.add(rbox("adapter_plate", 0.660, 0.025, 0.200, (0.0, BACK_Y - 0.0125, 0.005),
               None, bevel_r=0.008, segs=1), "crew_frame")
    B.add(rbox("top_brace", 0.630, 0.055, 0.024, (0.0, -0.095, 0.196),
               None, bevel_r=0.007, segs=1), "crew_frame")


def build_motor():
    # ivory motor can with radial cooling fins, dark end cap, terminal box + glands + LED
    mx = 0.395
    B.add(cyl("motor_can", 0.088, 0.150, (mx, DY, DZ), None,
              rot=(0, math.pi / 2, 0), verts=16, br=0.0), "crew_paint")
    for deg in (-62, -22, 22, 62):
        a = math.radians(deg)
        rad = 0.098
        B.add(plain_box("motor_fin", 0.120, 0.012, 0.040,
                        (mx, DY + rad * math.sin(a), DZ + rad * math.cos(a)),
                        "crew_paint", rot=(a, 0, 0)), "crew_paint")
    B.add(cyl("motor_cap", 0.070, 0.028, (0.492, DY, DZ), None,
              rot=(0, math.pi / 2, 0), verts=12, br=0.0), "crew_frame")
    B.add(rbox("terminal_box", 0.110, 0.090, 0.052, (mx, DY, DZ + 0.114),
               None, bevel_r=0.008, segs=1), "crew_frame")
    for dx in (-0.035, 0.035):
        B.add(cyl("cable_gland", 0.016, 0.032, (mx + dx, DY - 0.060, DZ + 0.114), None,
                  rot=(math.pi / 2, 0, 0), verts=6, br=0.0), "tap_iron")
    B.add(plain_box("status_led", 0.030, 0.008, 0.012, (mx, DY - 0.047, DZ + 0.122),
                    "emissive"), "emissive")


def build_gearbox():
    gx = -0.380
    B.add(rbox("gearbox", 0.130, 0.220, 0.210, (gx, DY, DZ),
               None, bevel_r=0.010, segs=1), "crew_frame")
    B.add(cyl("gear_cover", 0.072, 0.030, (-0.462, DY, DZ), None,
              rot=(0, math.pi / 2, 0), verts=12, br=0.0), "crew_paint")
    for sy in (-1, 1):
        for sz in (-1, 1):
            B.add(bolt("cover_bolt", (-0.480, DY + sy * 0.040, DZ + sz * 0.040), "X",
                       r=0.010, h=0.012), "tap_iron")
    # free-spool / clutch lever on top of the gearbox: yellow knob on a short steel rod
    B.add(cyl("clutch_rod", 0.010, 0.105, (gx + 0.010, DY + 0.020, 0.190), None,
              rot=(0.45, 0, 0), verts=6, br=0.0), "tap_iron")
    B.add(rbox("clutch_knob", 0.036, 0.036, 0.040, (gx + 0.010, DY - 0.014, 0.240),
               None, bevel_r=0.010, segs=1), "drum_yellow")


def build_fairlead():
    fy = -0.315
    # housing: two side cheeks + top/bottom bars, on a pedestal off the skid plate
    for s in (-1, 1):
        B.add(rbox("fairlead_cheek", 0.022, 0.070, 0.245, (s * 0.125, fy, DZ),
                   None, bevel_r=0.006, segs=1), "crew_paint")
        B.add(rbox("fairlead_stay", 0.160, 0.050, 0.050, (s * 0.215, -0.255, DZ),
                   None, bevel_r=0.006, segs=1), "crew_paint")
    B.add(rbox("fairlead_top", 0.272, 0.070, 0.022, (0.0, fy, TOP_BAR_Z),
               None, bevel_r=0.006, segs=1), "crew_paint")
    B.add(rbox("fairlead_bottom", 0.272, 0.070, 0.022, (0.0, fy, DZ - 0.122),
               None, bevel_r=0.006, segs=1), "crew_paint")
    B.add(rbox("fairlead_pedestal", 0.300, 0.078, 0.016, (0.0, fy, -0.108),
               None, bevel_r=0.004, segs=1), "crew_paint")
    # 4 rollers: two vertical (axis Z) and two horizontal (axis X)
    for s in (-1, 1):
        B.add(cyl("roller_v", 0.028, 0.200, (s * 0.075, fy, DZ), None,
                  verts=12, br=0.0), "tap_iron")
        B.add(cyl("roller_h", 0.028, 0.220, (0.0, fy, DZ + s * 0.075), None,
                  rot=(0, math.pi / 2, 0), verts=12, br=0.0), "tap_iron")
    # roller axle pins through the housing bars (4 visible hex heads)
    for s in (-1, 1):
        B.add(bolt("axle_pin_v", (s * 0.125, fy, DZ + 0.145), "Z", r=0.014, h=0.014), "tap_iron")
        B.add(bolt("axle_pin_h", (s * 0.140, fy, DZ), "X", r=0.014, h=0.014), "tap_iron")
    # branded header plate above the fairlead top bar, with the shared atlas decal
    B.add(rbox("header_plate", 0.250, 0.018, 0.075, (0.0, -0.348, 0.160),
               None, bevel_r=0.005, segs=1), "crew_frame")
    B.add(decal_quad("winch_decal", (0.0, -0.3575, 0.160), "Y-", 0.22, 0.055, "winch_decal"),
          "winch_decal")


def build_cable_hook():
    # braided cable out of the fairlead window into a yellow clevis + J-hook + safety latch
    B.add(tube("cable", [(0.0, -0.340, DZ), (0.0, -0.385, 0.022),
                         (0.0, -0.425, -0.002), (0.0, -0.452, -0.035)],
               0.011, "tap_iron", verts=6, steps=1), "tap_iron")
    B.add(cyl("cable_ferrule", 0.017, 0.030, (0.0, -0.452, -0.043), None,
              rot=(0.35, 0, 0), verts=8, br=0.0), "tap_iron")
    B.add(rbox("hook_clevis", 0.048, 0.052, 0.058, (0.0, -0.456, -0.068),
               None, bevel_r=0.010, segs=1), "drum_yellow")
    hook_pts = [(0.0, -0.456, -0.094), (0.0, -0.462, -0.122), (0.0, -0.478, -0.148),
                (0.0, -0.506, -0.158), (0.0, -0.532, -0.144), (0.0, -0.545, -0.116),
                (0.0, -0.540, -0.092), (0.0, -0.522, -0.082)]
    B.add(tube("hook", hook_pts, 0.013, "drum_yellow", verts=6, steps=1), "drum_yellow")
    B.add(plain_box("hook_latch", 0.010, 0.060, 0.010, (0.0, -0.512, -0.096),
                    "drum_yellow", rot=(0, -0.55, 0)), "drum_yellow")


if __name__ == "__main__":
    crash_guard("WINCH")
    purge()
    ROOT = empty("winch_module")
    build_drum()
    build_cradle()
    build_motor()
    build_gearbox()
    build_fairlead()
    build_cable_hook()
    parts = B.finish(ROOT)
    sock = empty("hp_front_socket", (0, 0, 0))
    sock.parent = ROOT
    mn, mx = dims_report(parts)
    ROOT["slot"] = "winch"
    ROOT["hardpoint"] = "hp_front"
    ROOT["tris"] = tri_count(parts)
    ROOT["envelope_m"] = [round(mx.x - mn.x, 3), round(mx.y - mn.y, 3), round(mx.z - mn.z, 3)]
    export(ROOT, "winch_module.glb")
    print("WINCH_MESHES", len(parts), "MATS", len({o.data.materials[0].name for o in parts}))
    print("WINCH_TRIS", tri_count(parts))
    print("WINCH_BOUNDS", [round(v, 4) for v in mn], [round(v, 4) for v in mx])
    print("WINCH_DONE")
