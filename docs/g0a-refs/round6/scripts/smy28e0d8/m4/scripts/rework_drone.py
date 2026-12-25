# WP-M2 rework of drone.glb: rebuilt as a proper Y-up quadcopter (the shipped file had
# every leg/foot/motor/rotor cylinder laid on the wrong axis and 16 floating clusters).
# Node set (34 nodes) and material set (8) preserved. Rotor nodes carry their mesh centred
# on the hub so src/vehicle/drone.js `rotor.rotation.y += speed` spins them about the shaft.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_drone.py -- <in.glb> <out.glb>
import os, sys, math, bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m4kit import (TAU, mat, rbox, ball, cyl, cone, torus, limb, empty, parent, purge, join,
                   export_glb, clean_mesh, trecount, seam_ring, chamfer_ring, mesh_obj)

bpy.ops.wm.read_factory_settings(use_empty=True)

P = {
    "body":    mat("drone_body", (0.18, 0.18, 0.20), rough=0.35, metal=0.85),
    "arm":     mat("drone_arm", (0.15, 0.15, 0.17), rough=0.40, metal=0.80),
    "rotor":   mat("drone_rotor", (0.08, 0.08, 0.10), rough=0.25, metal=0.90),
    "lens":    mat("drone_lens", (0.02, 0.02, 0.03), rough=0.05, metal=0.95),
    "led_g":   mat("drone_led_g", (0.0, 1.0, 0.0), rough=0.3, metal=0.1, emis=(0.0, 1.0, 0.0), estr=2.0),
    "led_r":   mat("drone_led_r", (1.0, 0.0, 0.0), rough=0.3, metal=0.1, emis=(1.0, 0.0, 0.0), estr=2.0),
    "sensor":  mat("drone_sensor", (0.10, 0.10, 0.12), rough=0.20, metal=0.90),
    "antenna": mat("drone_antenna", (0.25, 0.25, 0.28), rough=0.30, metal=0.85),
}

PARTS = []


def finish(o, key, name=None):
    """Assign the single material slot and register the node part."""
    o.data.materials.clear()
    o.data.materials.append(P[key])
    if name:
        o.name = name
        o.data.name = name
    PARTS.append(o)
    return o


def merge(parts, key, name):
    """Join several same-material pieces into one node mesh."""
    for p in parts[1:]:
        if p.name in bpy.data.objects:
            pass
    keep = join(parts, name=name)
    keep.data.name = name
    finish(keep, key, name)
    return keep


def radial_box(name, c, angle, length, width, height):
    return rbox(name, length, width, height, c, None, bevel_r=min(width, height) * 0.32,
                segs=1, rot=(0, 0, angle))


def build_drone():
    purge()
    PARTS.clear()
    root = empty("drone")

    MX, MY = 0.64, 0.64
    ROT_Z = 0.135
    arms_xy = [(MX, MY), (-MX, MY), (MX, -MY), (-MX, -MY)]

    # ── body: lofted teardrop hull (stations along +Y = nose) ─────────────────────
    hull_pts = [(0, -0.46, 0.0), (0, -0.40, 0.0), (0, -0.28, 0.0), (0, 0.0, 0.0),
                (0, 0.26, 0.0), (0, 0.40, 0.0), (0, 0.46, 0.0)]
    hull_rx = [0.060, 0.200, 0.300, 0.330, 0.270, 0.160, 0.050]
    hull_rz = [0.045, 0.095, 0.125, 0.135, 0.115, 0.075, 0.035]
    hull = limb("hull_tmp", hull_pts, hull_rx, hull_rz, None, steps=3, verts=24, shade=48)
    deck = rbox("deck_tmp", 0.250, 0.400, 0.040, (0, -0.020, 0.130), None, bevel_r=0.014, segs=2)
    # tail heat-sink fins seated on the aft hull
    fins = []
    for i in range(3):
        fins.append(rbox("fin_tmp%d" % i, 0.150, 0.020, 0.016, (0, -0.300 - i * 0.045, 0.108),
                         None, bevel_r=0.005, segs=1))
    # side intake strakes
    for s in (-1, 1):
        fins.append(rbox("strake_tmp%d" % s, 0.018, 0.260, 0.048, (s * 0.312, 0.03, 0.010),
                         None, bevel_r=0.006, segs=1))
    # battery indicator bezel strip on the left flank
    fins.append(rbox("strip_tmp", 0.016, 0.180, 0.034, (-0.322, 0.02, 0.020), None,
                     bevel_r=0.005, segs=1))
    body = merge([hull, deck] + fins, "body", "body")

    # ── canopy dome in a base collar ─────────────────────────────────────────────
    dome = ball("dome_tmp", 0.150, (0, 0.150, 0.140), None, segs=28, rings=16)
    dome.scale = (1.0, 1.35, 0.78)
    bpy.context.view_layer.objects.active = dome
    dome.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    dome.select_set(False)
    dome_collar = chamfer_ring("dome_collar_tmp", (0, 0.150, 0.132), (0, 0, 1), (1, 0, 0),
                               0.148, 0.034, 0.014, None, nseg=28, chamfer=0.4)
    dome = merge([dome, dome_collar], "body", "dome")

    # ── arms: tapered spar + root collar + rotor duct + 3 struts ────────────────
    for i, (mx, my) in enumerate(arms_xy):
        ang = math.atan2(my, mx)
        d = Vector((mx, my, 0)).normalized()
        a0 = Vector((d.x * 0.16, d.y * 0.16, 0.020))
        a1 = Vector((mx - d.x * 0.065, my - d.y * 0.065, 0.048))
        spar = limb("spar_tmp", [a0, a1], [0.072, 0.050], [0.052, 0.040], None,
                    steps=8, verts=16)
        root_collar = chamfer_ring("acollar_tmp", a0 + d * 0.030, d, (0, 0, 1),
                                   0.060, 0.030, 0.012, None, nseg=24, chamfer=0.4)
        duct = chamfer_ring("duct_tmp", (mx, my, 0.060), (0, 0, 1), (1, 0, 0),
                            0.335, 0.062, 0.030, None, nseg=40, chamfer=0.45)
        struts = []
        for k in range(3):
            sa = ang + math.radians(60 + 120 * k)
            rc = 0.20
            c = (mx + math.cos(sa) * rc, my + math.sin(sa) * rc, 0.075)
            struts.append(radial_box("strut_tmp", c, sa, 0.275, 0.020, 0.016))
        arm = merge([spar, root_collar, duct] + struts, "arm", "arm_%d" % i)

    # ── motors: flanged pod with lower boss and shaft collar ────────────────────
    for i, (mx, my) in enumerate(arms_xy):
        pod = cyl("pod_tmp", 0.072, 0.070, (mx, my, 0.052), None, verts=24, br=0.014)
        boss = cyl("boss_tmp", 0.052, 0.036, (mx, my, 0.008), None, verts=20, br=0.010)
        flange = chamfer_ring("mflange_tmp", (mx, my, 0.084), (0, 0, 1), (1, 0, 0),
                              0.058, 0.014, 0.016, None, nseg=24, chamfer=0.4)
        shaft = cyl("shaft_tmp", 0.020, 0.040, (mx, my, 0.104), None, verts=16, br=0.004)
        motor = merge([pod, boss, flange, shaft], "body", "motor_%d" % i)

    # ── rotors: 2-blade propeller + hub + spinner, mesh centred on the hub ──────
    for i, (mx, my) in enumerate(arms_xy):
        hub = cyl("hub_tmp", 0.032, 0.028, (0, 0, 0), None, verts=20, br=0.008)
        bx = [0.018, 0.095, 0.180, 0.258, 0.300]
        bc = [0.014, 0.036, 0.048, 0.036, 0.011]     # half-chord: rounded tip taper
        bt = [0.008, 0.0075, 0.006, 0.004, 0.002]
        bz = [0.0, 0.002, 0.004, 0.004, 0.002]
        pts_a = [(bx[k], 0.0, bz[k]) for k in range(5)]
        pts_b = [(-bx[k], 0.0, bz[k]) for k in range(5)]
        blade_a = limb("blade_a_tmp", pts_a, bc, bt, None, steps=2, verts=14)
        blade_b = limb("blade_b_tmp", pts_b, bc, bt, None, steps=2, verts=14)
        spin = cone("spin_tmp", 0.022, 0.006, 0.026, (0, 0, 0.024), None, verts=20, br=0.005)
        rotor = merge([hub, blade_a, blade_b, spin], "rotor", "rotor_%d" % i)
        rotor.location = (mx, my, ROT_Z)

    # ── landing legs + feet (hull underside to skid pads) ──────────────────────
    for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (1, -1), (-1, -1)]):
        A = Vector((sx * 0.170, sy * 0.210, -0.055))
        B = Vector((sx * 0.300, sy * 0.340, -0.318))
        strut = limb("leg_tmp", [A, B], [0.034, 0.026], [0.034, 0.026], None, steps=6, verts=14)
        brk = rbox("brk_tmp", 0.095, 0.095, 0.050, (A.x, A.y, -0.058), None,
                   bevel_r=0.014, segs=2)
        collar = chamfer_ring("lcollar_tmp", A.lerp(B, 0.20), (B - A), (1, 0, 0),
                              0.030, 0.024, 0.010, None, nseg=16, chamfer=0.4)
        leg = merge([strut, brk, collar], "arm", "leg_%d" % i)
        pad = cyl("pad_tmp", 0.056, 0.036, (B.x, B.y, -0.345), None, verts=24, br=0.012)
        sole = cyl("sole_tmp", 0.064, 0.014, (B.x, B.y, -0.372), None, verts=24, br=0.006)
        foot = merge([pad, sole], "arm", "foot_%d" % i)

    # ── gimbal camera: sensor yoke + lens barrel + glass dome ───────────────────
    gim = rbox("gim_tmp", 0.230, 0.100, 0.070, (0, 0.290, -0.130), None, bevel_r=0.020, segs=3)
    yoke_l = rbox("yoke_l_tmp", 0.018, 0.070, 0.105, (-0.088, 0.300, -0.190), None,
                  bevel_r=0.006, segs=1)
    yoke_r = rbox("yoke_r_tmp", 0.018, 0.070, 0.105, (0.088, 0.300, -0.190), None,
                  bevel_r=0.006, segs=1)
    sensor = merge([gim, yoke_l, yoke_r], "sensor", "sensor")
    barrel = cyl("barrel_tmp", 0.058, 0.110, (0, 0.300, -0.200), None,
                 rot=(math.radians(90), 0, 0), verts=24, br=0.010)
    bezel = chamfer_ring("bezel_tmp", (0, 0.352, -0.200), (0, 1, 0), (1, 0, 0),
                         0.056, 0.016, 0.012, None, nseg=24, chamfer=0.4)
    lens = merge([barrel, bezel], "lens", "lens")
    glass = ball("lens_glass_tmp", 0.048, (0, 0.360, -0.200), None, segs=24, rings=12)
    lens_glass = finish(glass, "lens", "lens_glass")
    # reinforce the gimbal barrel pivot into the yokes (visually a stub axle)
    for s in (-1, 1):
        ax = cyl("gaxle_tmp", 0.020, 0.032, (s * 0.066, 0.300, -0.200), P["sensor"],
                 rot=(0, math.radians(90), 0), verts=16, br=0.005)
        join([sensor, ax], name="sensor")
        sensor.name = "sensor"

    # ── antenna whip + base collar, tip ball ───────────────────────────────────
    base = Vector((0, -0.300, 0.108))
    tip = Vector((0, -0.395, 0.470))
    whip = limb("whip_tmp", [base, base.lerp(tip, 0.55), tip], [0.011, 0.009, 0.006], None, None,
                steps=6, verts=10)
    acollar = chamfer_ring("ancollar_tmp", base + Vector((0, 0, 0.014)), (0, 0, 1), (1, 0, 0),
                           0.022, 0.032, 0.011, None, nseg=16, chamfer=0.4)
    antenna = merge([whip, acollar], "antenna", "antenna")
    atip = ball("atip_tmp", 0.022, tip, None, segs=16, rings=9)
    antenna_tip = finish(atip, "led_r", "antenna_tip")

    # ── nav LEDs on the arm pods (front green led_0/1, rear red led_2/3) ───────
    for i, (mx, my) in enumerate(arms_xy):
        key = "led_g" if my > 0 else "led_r"
        d = Vector((mx, my, 0)).normalized()
        lc = (mx + d.x * 0.072, my + d.y * 0.072, 0.052)   # seated 16 mm into the motor pod
        led = ball("led_tmp", 0.018, lc, None, segs=16, rings=8)
        finish(led, key, "led_%d" % i)

    # ── battery indicator LEDs in the flank bezel ──────────────────────────────
    for i in range(3):
        ind = ball("ind_tmp", 0.016, (-0.334, -0.030 + i * 0.050, 0.020), None, segs=14, rings=8)
        finish(ind, "led_g", "indicator_%d" % i)

    for o in PARTS:
        o.parent = root
    return root


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_path = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath("out/drone.glb")
    r = build_drone()
    for o in r.children_recursive:
        if o.type == 'MESH':
            clean_mesh(o)
    tris = sum(trecount(o) for o in r.children_recursive if o.type == 'MESH')
    meshes = sum(1 for o in r.children_recursive if o.type == 'MESH')
    export_glb(r, out_path)
    print("DRONE_REWORK_DONE meshes=%d tris=%d out=%s" % (meshes, tris, out_path))
