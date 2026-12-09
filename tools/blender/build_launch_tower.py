# Blender builder for the Starbase Launch Tower (Mechazilla / Chopsticks)
# The iconic 146m twin-arm tower that catches and lifts Starships
#
# Run: blender --background --python tools/blender/build_launch_tower.py
import os, sys, math, bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, mat_pbr, rbox, cyl, cone, torus, band, shell, limb,
                    empty, parent, purge, export, smooth_angle, bevel, mesh_obj, join)

bpy.ops.wm.read_factory_settings(use_empty=True)

# ── Tower dimensions (metres) ─────────────────────────────────────────────────────
TOWER_H = 146.0
TOWER_W = 18.0
COL_W = 4.5
BASE_H = 8.0
ARM_LEN = 35.0

# Materials
P = {
    "steel":    mat("tower_steel", (0.55, 0.54, 0.52), rough=0.55, metal=0.75),
    "dark":     mat("tower_dark", (0.18, 0.17, 0.16), rough=0.70, metal=0.60),
    "accent":   mat("tower_accent", (0.85, 0.35, 0.10), rough=0.40, metal=0.30),
    "light":    mat("tower_light", (1.0, 0.95, 0.85), rough=0.30, metal=0.10, emis=(0.6, 0.55, 0.45), estr=0.8),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def build_tower():
    purge()
    PARTS.clear()
    root = empty("launch_tower")

    # Two main columns
    for side, name in [(-1, "left"), (1, "right")]:
        col = empty(f"col_{name}")
        parent(col, root)

        # Four corner beams per column
        for dx in [-COL_W/2, COL_W/2]:
            for dz in [-COL_W/2, COL_W/2]:
                beam = cyl(f"beam_{name}_{dx}_{dz}", 0.6, TOWER_H,
                          (dx, BASE_H + TOWER_H/2, dz), None, verts=8)
                place(beam, "steel")
                parent(beam, col)

        # Cross-bracing every 8 metres
        for i in range(int(TOWER_H / 8)):
            y = BASE_H + i * 8 + 4
            for angle_idx in range(2):
                brace = rbox(f"brace_{name}_{i}_{angle_idx}", COL_W * 0.8, 0.4, 0.4,
                            (0, y, 0), None, bevel_r=0.02, segs=1,
                            rot=(0, 0, math.pi/4 * (i % 2)))
                place(brace, "dark")
                parent(brace, col)

    # Cross-bracing between columns
    for i in range(int(TOWER_H / 12)):
        y = BASE_H + i * 12 + 6
        brace = rbox(f"cross_{i}", TOWER_W, 0.5, 0.5, (0, y, 0), None)
        place(brace, "dark")
        parent(brace, root)

    # Work platforms at key heights
    for h in [20, 40, 60, 80, 100, 120]:
        plat = rbox(f"platform_{h}", TOWER_W + 4, 1.0, 16, (0, h, 0), None)
        place(plat, "dark")
        parent(plat, root)

        # Railings
        for side in [-1, 1]:
            rail = rbox(f"rail_{h}_{side}", 0.1, 1.1, 16,
                       (side * (TOWER_W/2 + 2), h + 0.55, 0), None)
            place(rail, "accent")
            parent(rail, root)

    # Two chopstick arms at the top
    for i, (y, side) in enumerate([(TOWER_H - 5, 1), (TOWER_H - 20, -1)]):
        arm = empty(f"arm_{i}")
        parent(arm, root)

        # Main arm beam
        beam = rbox(f"arm_beam_{i}", ARM_LEN, 2.8, 3.2,
                   (side * ARM_LEN/2, 0, 0), None)
        place(beam, "steel")
        parent(beam, arm)

        # End effector fingers
        for dz in [-1.2, 1.2]:
            finger = rbox(f"arm_finger_{i}_{dz}", 3.0, 0.8, 0.8,
                         (side * ARM_LEN, 0, dz), None)
            place(finger, "dark")
            parent(finger, arm)

        # Hydraulic cylinders
        for dx in [ARM_LEN * 0.3, ARM_LEN * 0.7]:
            hyd = cyl(f"arm_hyd_{i}_{dx}", 0.3, 4.0,
                     (side * dx, 2.5, 0), None, verts=8,
                     rot=(0, 0, math.pi/2))
            place(hyd, "accent")
            parent(hyd, arm)

    # Top beacon light
    beacon = cyl("beacon", 0.5, 2.0, (0, TOWER_H + 1, 0), None, verts=8)
    place(beacon, "light")
    parent(beacon, root)

    # Base platform
    base = rbox("base", TOWER_W + 8, BASE_H, 20, (0, BASE_H/2, 0), None)
    place(base, "dark")
    parent(base, root)

    export(root, "launch_tower.glb")
    print(f"Launch Tower exported: {len(PARTS)} parts, {TOWER_H}m tall")
    return root

build_tower()
