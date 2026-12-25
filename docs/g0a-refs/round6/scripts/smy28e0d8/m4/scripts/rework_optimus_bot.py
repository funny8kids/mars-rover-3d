# WP-M2 rework of optimus_bot: rebuilt from the optimus section of tools/blender/build_vehicles.py
# with WP-M2 fixes (joint sockets / collars, ankle gap, floating latch/badge/valves, chest z-fight).
# Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_optimus_bot.py -- <in.glb> <out.glb>
import os, sys, math, bpy, bmesh
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m4kit import (TAU, mat, mat_pbr, textures, uv_cube, rbox, ball, cyl, band, limb, folds,
                   empty, parent, purge, bool_op, join, export_glb, clean_mesh, trecount, seam_ring)

bpy.ops.wm.read_factory_settings(use_empty=True)
TEX = textures()

MAPPED = {}
for k in ("bot_shell", "bot_poly", "bot_joint", "crew_metal"):
    d = TEX[k]
    MAPPED[k] = (mat_pbr(k, d["maps"], rough=1.0,
                         metal={"crew_metal": 0.86, "bot_shell": 0.06, "bot_poly": 0.22,
                                "bot_joint": 0.92}[k]), d["v_m"])

FLAT = {
    "bot_glass":  mat("bot_glass", (0.035, 0.05, 0.06), rough=0.05, metal=0.55, alpha=0.80),
    "bot_eye":    mat("light_bot_eye", (0.09, 0.15, 0.17), rough=0.3, metal=0.0,
                      emis=(0.62, 0.83, 0.91), estr=1.1),
    "bot_accent": mat("bot_accent", (0.10, 0.095, 0.10), rough=0.42, metal=0.30),
}

PARTS = []


def place(o, key):
    if key in MAPPED:
        m, tile = MAPPED[key]
        o.data.materials.clear()
        o.data.materials.append(m)
        uv_cube(o, tile)
    else:
        o.data.materials.clear()
        o.data.materials.append(FLAT[key])
    PARTS.append(o)
    return o


def attach(target, ring, key):
    """Merge a transition ring into an existing node's mesh (node list stays 61) with a
    proper material + metric UV so the joined primitive still satisfies contract C28."""
    if key in MAPPED:
        m, tile = MAPPED[key]
        ring.data.materials.clear()
        ring.data.materials.append(m)
        uv_cube(ring, tile)
    else:
        ring.data.materials.clear()
        ring.data.materials.append(FLAT[key])
    join([target, ring], name=target.name)
    return target


def hand(tag, s, frame, origin):
    pm = rbox(tag + "_palm", 0.055, 0.032, 0.092, origin + frame @ Vector((0, 0, -0.050)),
              None, bevel_r=0.012, segs=2)
    place(pm, "bot_poly")
    for i in range(4):
        off = -0.019 + i * 0.0128
        b = origin + frame @ Vector((off, 0, -0.080))   # rooted inside the palm (was 7.5 mm off it)
        tip = b + frame @ Vector((off * 0.35, 0.012, -0.076))
        fg = limb(tag + "_finger%d" % i, [b, b.lerp(tip, 0.55), tip],
                  [0.0085, 0.008, 0.0065], [0.011, 0.010, 0.008], None, steps=5, verts=10)
        place(fg, "bot_shell")
    thb = origin + frame @ Vector((s * 0.030, 0.016, -0.052))
    th = limb(tag + "_thumb", [thb, thb + frame @ Vector((s * 0.020, 0.026, -0.044))],
              [0.009, 0.0075], [0.009, 0.0075], None, steps=4, verts=10)
    place(th, "bot_shell")


def arm(tag, s, shoulder, elbow, grip):
    # shoulder moved inboard so the socket ball seats into the chest carapace
    sh = Vector((s * 0.206, 0.0, 1.372))
    f1 = Euler((0, -s * shoulder, 0)).to_matrix()
    el = sh + f1 @ Vector((0, 0, -0.30))
    f2 = (f1 @ Euler((elbow, 0, 0)).to_matrix())
    wr = el + f2 @ Vector((0, 0, -0.275))
    f3 = (f2 @ Euler((grip, 0, 0)).to_matrix())
    ax1 = f1 @ Vector((1, 0, 0))          # shoulder / elbow hinge axis follows the arm pose
    ax2 = f2 @ Vector((1, 0, 0))
    up_dir = (el - sh).normalized()
    fore_dir = (wr - el).normalized()
    # ball socket + cap pauldron
    place(ball(tag + "_shoulder", 0.070, sh, None, segs=14, rings=8), "bot_joint")
    pauld = limb(tag + "_pauldron",
                 [sh + f1 @ Vector((0, 0, 0.014)), sh + f1 @ Vector((0, 0, -0.040)),
                  sh + f1 @ Vector((0, 0, -0.088))],
                 [0.058, 0.074, 0.064], [0.058, 0.072, 0.062], None, steps=3, verts=14)
    place(pauld, "bot_shell")
    up = limb(tag + "_upper", [sh + f1 @ Vector((0, 0, -0.050)), el], [0.047, 0.042],
              [0.049, 0.044], None, steps=8, verts=14, mod=folds(3, 0.07))
    place(up, "bot_poly")
    attach(up, seam_ring(tag + "_ring_up", sh + f1 @ Vector((0, 0, -0.072)), up_dir,
                         (1, 0, 0), 0.049, 0.016, 0.007, None, nseg=10), "bot_joint")
    place(cyl(tag + "_elbow", 0.044, 0.056, el, None,
              rot=ax1.to_track_quat('Z', 'Y').to_euler(), verts=16, br=0.012), "bot_joint")
    fore = limb(tag + "_fore", [el, wr], [0.041, 0.035], [0.043, 0.037], None,
                steps=8, verts=14, mod=folds(4, 0.06))
    place(fore, "bot_shell")
    attach(fore, seam_ring(tag + "_ring_el", el + fore_dir * 0.030, fore_dir,
                           (1, 0, 0), 0.040, 0.016, 0.008, None, nseg=10), "bot_joint")
    attach(fore, seam_ring(tag + "_ring_wr", wr - fore_dir * 0.030, fore_dir,
                           (1, 0, 0), 0.034, 0.018, 0.008, None, nseg=10), "bot_joint")
    place(cyl(tag + "_wrist", 0.034, 0.040, wr, None,
              rot=ax2.to_track_quat('Z', 'Y').to_euler(), verts=12, br=0.009), "bot_joint")
    hand(tag, s, f3, wr)
    return wr, f3


def leg(tag, s):
    hx = s * 0.118
    hip = Vector((hx, 0, 0.865))
    knee = Vector((hx, 0.012, 0.500))
    shin_end = Vector((hx, 0.004, 0.058))     # inside the boot top (ankle was a 39 mm air gap)
    place(cyl(tag + "_hip", 0.058, 0.062, hip, None, rot=(0, math.pi / 2, 0), verts=18,
              br=0.014), "bot_joint")
    thigh = limb(tag + "_thigh", [hip, knee], [0.064, 0.052], [0.060, 0.050], None,
                 steps=8, verts=16, mod=folds(3, 0.06))
    place(thigh, "bot_poly")
    attach(thigh, seam_ring(tag + "_ring_hip", hip + (knee - hip).normalized() * 0.060,
                            (knee - hip), (1, 0, 0), 0.058, 0.018, 0.008, None, nseg=12), "bot_joint")
    place(cyl(tag + "_knee", 0.054, 0.058, knee, None, rot=(0, math.pi / 2, 0), verts=18,
              br=0.012), "bot_joint")
    place(band(tag + "_kneeguard", knee, (0, 1, 0), (0, 0, 1), 0.062, 0.11, 0.014, None,
               arc=1.5, nseg=20, center_dir=(0, 1, 0.1)), "bot_shell")
    shin = limb(tag + "_shin", [knee, shin_end], [0.050, 0.036], [0.048, 0.035], None,
                steps=8, verts=16, mod=folds(4, 0.05))
    place(shin, "bot_shell")
    sd = (shin_end - knee).normalized()
    attach(shin, seam_ring(tag + "_ring_knee", knee + sd * 0.040, sd, (1, 0, 0),
                           0.046, 0.016, 0.008, None, nseg=12), "bot_joint")
    attach(shin, seam_ring(tag + "_cuff", Vector((hx, 0.006, 0.082)), sd, (1, 0, 0),
                           0.034, 0.040, 0.013, None, nseg=12), "bot_shell")
    foot = rbox(tag + "_foot", 0.108, 0.245, 0.062, (hx, 0.028, 0.032), None,
                bevel_r=0.022, segs=2)
    place(foot, "bot_poly")
    toe = rbox(tag + "_toe", 0.094, 0.062, 0.026, (hx, 0.176, 0.066), None,
               bevel_r=0.011, segs=1, rot=(0.22, 0, 0))
    place(toe, "bot_joint")


def build_optimus():
    purge()
    PARTS.clear()
    root = empty("optimus")

    head = rbox("head", 0.206, 0.150, 0.214, (0, 0, 1.554), None, bevel_r=0.036, segs=3)
    bool_op(head, rbox("visor_slot", 0.20, 0.10, 0.086, (0, 0.055, 1.556), None,
                       bevel_r=0.04, segs=3))
    place(head, "bot_shell")
    visor = rbox("visor_glass", 0.192, 0.026, 0.080, (0, 0.062, 1.556), None,
                 bevel_r=0.032, segs=3)
    place(visor, "bot_glass")
    for s in (-1, 1):
        eye = rbox("eye_s%g" % s, 0.042, 0.012, 0.016, (s * 0.048, 0.0755, 1.566), None,
                   bevel_r=0.006, segs=1)
        place(eye, "bot_eye")
    for s in (-1, 1):
        pod = cyl("earpod_s%g" % s, 0.019, 0.036, (s * 0.106, 0, 1.552), None,
                  rot=(0, math.pi / 2, 0), verts=16, br=0.008)
        place(pod, "bot_joint")
    neck = limb("neck", [(0, 0, 1.452), (0, 0, 1.488)], 0.046, 0.046, None, steps=3,
                verts=14, mod=folds(5, 0.12))
    place(neck, "bot_poly")
    attach(neck, seam_ring("neck_collar", (0, 0, 1.466), (0, 0, 1), (1, 0, 0),
                           0.042, 0.016, 0.009, None, nseg=12), "bot_joint")
    place(cyl("neck_bearing", 0.060, 0.026, (0, 0, 1.440), None, verts=20, br=0.008),
          "bot_joint")

    # torso: dark frame wider than the white carapace -> layered trim, zero coplanar faces
    frame = rbox("torso_frame", 0.318, 0.188, 0.312, (0, -0.012, 1.278), None,
                 bevel_r=0.045, segs=3)
    place(frame, "bot_poly")
    chest = rbox("chest", 0.300, 0.196, 0.268, (0, 0.014, 1.325), None, bevel_r=0.072,
                 segs=3)
    place(chest, "bot_shell")
    collar = rbox("collar_trim", 0.150, 0.028, 0.056, (0, 0.108, 1.420), None,
                  bevel_r=0.012, segs=1)
    place(collar, "bot_joint")
    badge = rbox("chest_badge", 0.058, 0.016, 0.042, (0, 0.112, 1.372), None,
                 bevel_r=0.008, segs=1)
    place(badge, "bot_accent")
    pack = rbox("backpack", 0.272, 0.072, 0.318, (0, -0.138, 1.262), None, bevel_r=0.032,
                segs=3)
    place(pack, "bot_poly")
    latch = rbox("pack_latch", 0.092, 0.026, 0.092, (0, -0.181, 1.400), None,
                 bevel_r=0.014, segs=1)
    place(latch, "bot_joint")
    for x in (-0.09, 0.09):
        # service lines run out of the pack rear face (4 mm seated) instead of hovering behind it
        ln = limb("pack_line_x%g" % x, [(x, -0.188, 1.34), (x, -0.184, 1.16)],
                  0.016, 0.016, None, steps=5, verts=10, mod=folds(7, 0.14))
        place(ln, "bot_joint")
    place(cyl("waist", 0.131, 0.152, (0, 0, 1.050), None, verts=20, br=0.02), "bot_poly")
    place(cyl("hip_bearing", 0.138, 0.024, (0, 0, 0.968), None, verts=20, br=0.008),
          "bot_joint")
    pelvis = rbox("pelvis", 0.274, 0.172, 0.132, (0, 0, 0.900), None, bevel_r=0.048,
                  segs=3)
    place(pelvis, "bot_poly")

    arm("arm_l", -1, 0.09, 0.42, 0.30)
    wr, f3 = arm("arm_r", 1, 0.62, 1.15, -0.35)
    # service panel seated on the palm (was hovering 3.1 cm off the hand)
    panel = rbox("service_panel", 0.176, 0.030, 0.132, wr + f3 @ Vector((0, 0.024, -0.116)),
                 None, bevel_r=0.012, segs=1)
    panel.rotation_euler = f3.to_euler()
    place(panel, "bot_joint")
    for i in range(3):
        pin = rbox("panel_pin%d" % i, 0.014, 0.020, 0.014,
                   wr + f3 @ Vector((-0.048 + i * 0.048, 0.036, -0.116)), None,
                   bevel_r=0.005, segs=1)
        pin.rotation_euler = f3.to_euler()
        place(pin, "crew_metal")
    for s in (-1, 1):
        leg("leg" + ("_l" if s < 0 else "_r"), s)

    for o in PARTS:
        o.parent = root
    root.rotation_euler = (0, 0, -0.5)
    return root


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_path = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath("out/optimus_bot.glb")
    r = build_optimus()
    for o in r.children_recursive:
        if o.type == 'MESH':
            clean_mesh(o)
    tris = sum(trecount(o) for o in r.children_recursive if o.type == 'MESH')
    meshes = sum(1 for o in r.children_recursive if o.type == 'MESH')
    print("OPTMES", [(o.name, trecount(o)) for o in r.children_recursive if o.type == 'MESH' and trecount(o) > 250])
    export_glb(r, out_path)
    print("OPTIMUS_REWORK_DONE meshes=%d tris=%d out=%s" % (meshes, tris, out_path))
