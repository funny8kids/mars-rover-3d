# Blender builder for a detailed exploration drone
# Quadcopter with camera, sensors, and realistic proportions
#
# Run: blender --background --python tools/blender/build_drone.py
import os, sys, math, bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, mat_pbr, rbox, cyl, cone, ball, torus, band, shell, limb,
                    folds, lobes, ramp, chain, empty, parent, purge, export, bool_op, smooth_angle,
                    bevel, mesh_obj, solidify, join, apply_mods)

bpy.ops.wm.read_factory_settings(use_empty=True)

# Materials
P = {
    "body":     mat("drone_body", (0.18, 0.18, 0.20), rough=0.35, metal=0.85),
    "arm":      mat("drone_arm", (0.15, 0.15, 0.17), rough=0.40, metal=0.80),
    "rotor":    mat("drone_rotor", (0.08, 0.08, 0.10), rough=0.25, metal=0.90),
    "lens":     mat("drone_lens", (0.02, 0.02, 0.03), rough=0.05, metal=0.95),
    "led_g":    mat("drone_led_g", (0.0, 1.0, 0.0), rough=0.3, metal=0.1, emis=(0.0, 1.0, 0.0), estr=2.0),
    "led_r":    mat("drone_led_r", (1.0, 0.0, 0.0), rough=0.3, metal=0.1, emis=(1.0, 0.0, 0.0), estr=2.0),
    "sensor":   mat("drone_sensor", (0.10, 0.10, 0.12), rough=0.20, metal=0.90),
    "antenna":  mat("drone_antenna", (0.25, 0.25, 0.28), rough=0.30, metal=0.85),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def build_drone():
    purge()
    PARTS.clear()
    root = empty("drone")

    # Main body - sleek aerodynamic shape
    body = cyl("body", 0.5, 0.25, (0, 0, 0), None, verts=16, br=0.08)
    place(body, "body")
    parent(body, root)

    # Top dome (camera housing)
    dome = ball("dome", 0.35, (0, 0.15, 0), None, segs=16, rings=12)
    place(dome, "body")
    parent(dome, root)

    # Camera lens (front)
    lens = cyl("lens", 0.12, 0.08, (0, 0.05, 0.45), None, verts=12, br=0.02,
              rot=(math.pi/2, 0, 0))
    place(lens, "lens")
    parent(lens, root)

    # Lens glass
    glass = ball("lens_glass", 0.10, (0, 0.05, 0.48), None, segs=12, rings=8)
    place(glass, "lens")
    parent(glass, root)

    # Four arms with motors
    arm_positions = [
        (0.7, 0.7, math.pi/4),
        (-0.7, 0.7, -math.pi/4),
        (0.7, -0.7, -math.pi/4),
        (-0.7, -0.7, math.pi/4)
    ]

    for i, (x, y, rot) in enumerate(arm_positions):
        # Arm
        arm = rbox(f"arm_{i}", 1.4, 0.08, 0.12, (x/2, 0, y/2), None,
                  bevel_r=0.02, segs=2, rot=(0, rot, 0))
        place(arm, "arm")
        parent(arm, root)

        # Motor housing
        motor = cyl(f"motor_{i}", 0.15, 0.12, (x, 0.08, y), None, verts=12, br=0.03)
        place(motor, "body")
        parent(motor, root)

        # Rotor disc (spinning)
        rotor = cyl(f"rotor_{i}", 0.45, 0.02, (x, 0.15, y), None, verts=20, br=0.0)
        place(rotor, "rotor")
        parent(rotor, root)

        # LED lights (front = green, back = red)
        led_color = "led_g" if y > 0 else "led_r"
        led = ball(f"led_{i}", 0.04, (x, 0, y), None, segs=8, rings=6)
        place(led, led_color)
        parent(led, root)

    # Landing gear (4 legs)
    leg_positions = [
        (0.35, 0.35),
        (-0.35, 0.35),
        (0.35, -0.35),
        (-0.35, -0.35)
    ]

    for i, (x, z) in enumerate(leg_positions):
        # Leg
        leg = cyl(f"leg_{i}", 0.04, 0.3, (x, -0.2, z), None, verts=6, br=0.01)
        place(leg, "arm")
        parent(leg, root)

        # Foot pad
        foot = cyl(f"foot_{i}", 0.08, 0.03, (x, -0.35, z), None, verts=8, br=0.02)
        place(foot, "arm")
        parent(foot, root)

    # Antenna (top)
    antenna = cyl("antenna", 0.02, 0.2, (0, 0.35, 0), None, verts=6, br=0.0)
    place(antenna, "antenna")
    parent(antenna, root)

    # Antenna tip
    tip = ball("antenna_tip", 0.03, (0, 0.45, 0), None, segs=8, rings=6)
    place(tip, "led_r")
    parent(tip, root)

    # Sensor array (bottom)
    sensor = rbox("sensor", 0.3, 0.08, 0.2, (0, -0.15, 0), None, bevel_r=0.02, segs=2)
    place(sensor, "sensor")
    parent(sensor, root)

    # Battery indicator lights (side)
    for i in range(3):
        indicator = ball(f"indicator_{i}", 0.025, (-0.52, 0, -0.1 + i * 0.1), None, segs=6, rings=4)
        place(indicator, "led_g")
        parent(indicator, root)

    export(root, "drone.glb")
    print(f"Drone exported: {len(PARTS)} parts")
    return root

build_drone()
