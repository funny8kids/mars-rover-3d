# Blender builder for the Starbase Orbital Launch Mount (OLM)
# The launch pad with water deluge system, flame trench, and hold-down clamps
#
# Run: blender --background --python tools/blender/build_olm.py
import os, sys, math, bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, rbox, cyl, torus, empty, parent, purge, export)

bpy.ops.wm.read_factory_settings(use_empty=True)

# Dimensions
PAD_R = 22.0
PAD_H = 2.5
TRENCH_R = 8.0
WATER_RING_R = 18.0
CLAMP_R = 12.0

P = {
    "concrete": mat("olm_concrete", (0.55, 0.52, 0.48), rough=0.92, metal=0.05),
    "steel":    mat("olm_steel", (0.45, 0.44, 0.42), rough=0.50, metal=0.80),
    "dark":     mat("olm_dark", (0.20, 0.19, 0.18), rough=0.75, metal=0.60),
    "rust":     mat("olm_rust", (0.55, 0.28, 0.12), rough=0.85, metal=0.40),
    "water":    mat("olm_water", (0.30, 0.45, 0.55), rough=0.10, metal=0.20),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def build_olm():
    purge()
    PARTS.clear()
    root = empty("olm")

    # Main concrete pad
    place(cyl("pad", PAD_R, PAD_H, (0, PAD_H/2, 0), None, verts=32), "concrete")
    parent(root.children[-1] if root.children else place(cyl("pad", PAD_R, PAD_H, (0, PAD_H/2, 0), None, verts=32), "concrete"), root)

    # Flame trench
    place(cyl("trench", TRENCH_R, 6.0, (0, -3.0, 0), None, verts=24), "dark")
    parent(root.children[-1], root)

    # Water deluge rings (simplified as thin cylinders)
    for i in range(3):
        r = WATER_RING_R - i * 3
        ring = cyl(f"water_ring_{i}", r, 0.3, (0, PAD_H + 0.5, 0), None, verts=32)
        place(ring, "water")
        parent(ring, root)

    # Water nozzles
    for i in range(24):
        angle = i * TAU / 24
        x = math.cos(angle) * WATER_RING_R
        z = math.sin(angle) * WATER_RING_R
        nozzle = cyl(f"nozzle_{i}", 0.25, 1.2, (x, PAD_H - 0.6, z), None, verts=8)
        place(nozzle, "steel")
        parent(nozzle, root)

    # Hold-down clamps
    for i in range(4):
        angle = i * TAU / 4 + math.pi/4
        x = math.cos(angle) * CLAMP_R
        z = math.sin(angle) * CLAMP_R

        clamp = empty(f"clamp_{i}")
        clamp.location = (x, PAD_H, z)
        parent(clamp, root)

        base = rbox(f"clamp_base_{i}", 2.5, 1.5, 2.5, (0, 0.75, 0), None)
        place(base, "steel")
        parent(base, clamp)

        arm = rbox(f"clamp_arm_{i}", 4.0, 0.8, 0.6, (-1.5, 1.5, 0), None,
                  rot=(0, 0, angle + math.pi))
        place(arm, "dark")
        parent(arm, clamp)

        hyd = cyl(f"clamp_hyd_{i}", 0.4, 2.0, (0, 2.0, 0), None, verts=8)
        place(hyd, "rust")
        parent(hyd, clamp)

    # Central mount
    place(cyl("mount", 3.0, 0.8, (0, PAD_H + 0.4, 0), None, verts=16), "steel")
    parent(root.children[-1], root)

    # Perimeter bollards
    for i in range(16):
        angle = i * TAU / 16
        x = math.cos(angle) * (PAD_R - 1)
        z = math.sin(angle) * (PAD_R - 1)
        bollard = cyl(f"bollard_{i}", 0.3, 1.0, (x, PAD_H + 0.5, z), None, verts=8)
        place(bollard, "rust")
        parent(bollard, root)

    export(root, "olm.glb")
    print(f"OLM exported: {len(PARTS)} parts, {PAD_R*2}m diameter")
    return root

build_olm()
