# Blender builder for the Starbase Production Tent (Starfactory)
# Large tent structure where Starships are assembled
#
# Run: blender --background --python tools/blender/build_production_tent.py
import os, sys, math, bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, rbox, cyl, cone, empty, parent, purge, export)

bpy.ops.wm.read_factory_settings(use_empty=True)

# Dimensions
WIDTH = 50
DEPTH = 35
HEIGHT = 18
ARCH_SPACING = 5

P = {
    "frame": mat("tent_frame", (0.65, 0.63, 0.60), rough=0.40, metal=0.80),
    "cover": mat("tent_cover", (0.85, 0.82, 0.78), rough=0.70, metal=0.10),
    "ground": mat("tent_ground", (0.45, 0.42, 0.38), rough=0.95, metal=0.05),
    "detail": mat("tent_detail", (0.35, 0.33, 0.30), rough=0.60, metal=0.70),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def build_production_tent():
    purge()
    PARTS.clear()
    root = empty("production_tent")

    # Ground pad
    ground = rbox("ground", WIDTH + 6, 0.6, DEPTH + 6, (0, 0.3, 0), None)
    place(ground, "ground")
    parent(ground, root)

    # Arch frames
    n_arches = int(WIDTH / ARCH_SPACING)
    for i in range(n_arches):
        x = -WIDTH/2 + i * ARCH_SPACING + ARCH_SPACING/2
        
        # Main arch beam
        arch = cyl(f"arch_{i}", 0.4, HEIGHT, (x, HEIGHT/2, 0), None, verts=8)
        place(arch, "frame")
        parent(arch, root)

        # Cross beams at top
        if i < n_arches - 1:
            cross = rbox(f"cross_{i}", ARCH_SPACING, 0.3, 0.3, 
                        (x + ARCH_SPACING/2, HEIGHT - 0.5, 0), None)
            place(cross, "frame")
            parent(cross, root)

    # Tent covering (multiple panels)
    n_panels = 4
    for i in range(n_panels):
        y_offset = i * (HEIGHT / n_panels)
        panel = rbox(f"panel_{i}", WIDTH, HEIGHT/n_panels + 0.5, DEPTH,
                    (0, y_offset + HEIGHT/(2*n_panels), 0), None)
        place(panel, "cover")
        parent(panel, root)

    # Side walls
    for side in [-1, 1]:
        wall = rbox(f"wall_{side}", 0.3, HEIGHT * 0.7, DEPTH,
                   (side * WIDTH/2, HEIGHT * 0.35, 0), None)
        place(wall, "cover")
        parent(wall, root)

    # End walls
    for end in [-1, 1]:
        wall = rbox(f"end_{end}", WIDTH, HEIGHT * 0.7, 0.3,
                   (0, HEIGHT * 0.35, end * DEPTH/2), None)
        place(wall, "cover")
        parent(wall, root)

    # Large door opening (south face)
    door_frame = rbox("door_frame", 15, HEIGHT * 0.85, 0.4,
                     (0, HEIGHT * 0.425, DEPTH/2 + 0.2), None)
    place(door_frame, "detail")
    parent(door_frame, root)

    # Roof ridge beam
    ridge = rbox("ridge", WIDTH, 0.4, 0.4, (0, HEIGHT + 0.2, 0), None)
    place(ridge, "frame")
    parent(ridge, root)

    # Support cables
    for i in range(0, n_arches, 2):
        x = -WIDTH/2 + i * ARCH_SPACING + ARCH_SPACING/2
        for side in [-1, 1]:
            cable = cyl(f"cable_{i}_{side}", 0.08, HEIGHT * 1.2,
                       (x, HEIGHT/2, side * (DEPTH/2 + 1)), None, verts=6)
            cable.rotation_euler = (0, side * 0.3, 0)
            place(cable, "detail")
            parent(cable, root)

    export(root, "production_tent.glb")
    print(f"Production Tent exported: {len(PARTS)} parts, {WIDTH}x{DEPTH}x{HEIGHT}m")
    return root

build_production_tent()
