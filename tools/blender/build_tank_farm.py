# Blender builder for the Starbase Tank Farm
# Liquid oxygen and methane storage tanks
#
# Run: blender --background --python tools/blender/build_tank_farm.py
import os, sys, math, bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, rbox, cyl, ball, empty, parent, purge, export)

bpy.ops.wm.read_factory_settings(use_empty=True)

P = {
    "lox":      mat("tank_lox", (0.75, 0.78, 0.82), rough=0.25, metal=0.85),
    "ch4":      mat("tank_ch4", (0.60, 0.62, 0.65), rough=0.30, metal=0.80),
    "pipe":     mat("tank_pipe", (0.50, 0.48, 0.46), rough=0.40, metal=0.75),
    "valve":    mat("tank_valve", (0.85, 0.30, 0.10), rough=0.35, metal=0.60),
    "support":  mat("tank_support", (0.35, 0.33, 0.30), rough=0.70, metal=0.70),
    "ground":   mat("tank_ground", (0.45, 0.42, 0.38), rough=0.95, metal=0.05),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def make_tank(name, radius, height, key, legs):
    """Build a vertical storage tank"""
    tank = empty(name)

    # Main body
    body = cyl(f"{name}_body", radius, height, (0, height/2, 0), None, verts=24)
    place(body, key)
    parent(body, tank)

    # End caps
    for y, flip in [(0, True), (height, False)]:
        cap = ball(f"{name}_cap_{y}", radius, (0, y, 0), None, segs=16, rings=8)
        if flip:
            cap.rotation_euler = (math.pi, 0, 0)
        place(cap, key)
        parent(cap, tank)

    # Support legs
    for i in range(legs):
        angle = i * TAU / legs
        lx = math.cos(angle) * radius * 0.7
        lz = math.sin(angle) * radius * 0.7
        leg = cyl(f"{name}_leg_{i}", 0.3, 3.0, (lx, 1.5, lz), None, verts=8)
        place(leg, "support")
        parent(leg, tank)

    # Top piping
    pipe = cyl(f"{name}_pipe", 0.2, 3.0, (0, height + 0.5, 0), None, verts=8)
    place(pipe, "pipe")
    parent(pipe, tank)

    # Valve
    valve = cyl(f"{name}_valve", 0.4, 0.6, (radius * 0.5, height + 0.5, 0), None, verts=8)
    place(valve, "valve")
    parent(valve, tank)

    return tank

def build_tank_farm():
    purge()
    PARTS.clear()
    root = empty("tank_farm")

    # Ground pad
    ground = rbox("ground", 80, 0.5, 60, (0, 0.25, 0), None)
    place(ground, "ground")
    parent(ground, root)

    # Large LOX tanks
    lox_positions = [(-25, -15), (-25, 5), (-25, 25), (25, -15), (25, 5), (25, 25)]
    for i, (x, z) in enumerate(lox_positions):
        tank = make_tank(f"lox_{i}", 5.5, 18, "lox", 6)
        tank.location = (x, 0, z)
        parent(tank, root)

    # Smaller CH4 tanks
    ch4_positions = [(-10, -20), (-10, 0), (-10, 20), (10, -20), (10, 0), (10, 20)]
    for i, (x, z) in enumerate(ch4_positions):
        tank = make_tank(f"ch4_{i}", 3.5, 12, "ch4", 4)
        tank.location = (x, 0, z)
        parent(tank, root)

    # Horizontal buffer tanks
    for i, z in enumerate([-25, 25]):
        tank = empty(f"buffer_{i}")
        tank.location = (0, 0, z)

        body = cyl(f"buffer_{i}_body", 2.5, 8, (0, 3.5, 0), None, verts=24,
                  rot=(0, 0, math.pi/2))
        place(body, "lox")
        parent(body, tank)

        # Saddle supports
        for sx in [-8/3, 8/3]:
            saddle = rbox(f"buffer_{i}_saddle_{sx}", 1.5, 3.0, 2.0, (sx, 1.5, 0), None)
            place(saddle, "support")
            parent(saddle, tank)

        parent(tank, root)

    # Main pipe runs
    # LOX header
    for i in range(2):
        z = -15 + i * 40
        pipe = cyl(f"lox_header_{i}", 0.4, 40, (-25, 3, z), None, verts=8,
                  rot=(0, 0, math.pi/2))
        place(pipe, "pipe")
        parent(pipe, root)

    # CH4 header
    pipe = cyl("ch4_header", 0.3, 40, (-10, 3, 0), None, verts=8,
              rot=(0, 0, math.pi/2))
    place(pipe, "pipe")
    parent(pipe, root)

    export(root, "tank_farm.glb")
    print(f"Tank Farm exported: {len(PARTS)} parts")
    return root

build_tank_farm()
