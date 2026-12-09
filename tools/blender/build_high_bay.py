# Blender builder for the Starbase Integration High Bay
# Large enclosed building for rocket integration
#
# Run: blender --background --python tools/blender/build_high_bay.py
import os, sys, math, bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, rbox, cyl, cone, empty, parent, purge, export)

bpy.ops.wm.read_factory_settings(use_empty=True)

# Dimensions
WIDTH = 40
DEPTH = 30
HEIGHT = 30
WALL_THICK = 0.8

P = {
    "wall": mat("hb_wall", (0.70, 0.68, 0.65), rough=0.60, metal=0.40),
    "roof": mat("hb_roof", (0.55, 0.53, 0.50), rough=0.70, metal=0.50),
    "frame": mat("hb_frame", (0.45, 0.43, 0.40), rough=0.50, metal=0.75),
    "door": mat("hb_door", (0.35, 0.33, 0.30), rough=0.60, metal=0.70),
    "detail": mat("hb_detail", (0.85, 0.30, 0.10), rough=0.40, metal=0.60),
}

PARTS = []

def place(o, key):
    o.data.materials.clear()
    o.data.materials.append(P[key])
    PARTS.append(o)
    return o

def build_high_bay():
    purge()
    PARTS.clear()
    root = empty("high_bay")

    # Main structure
    # Four corner pillars
    for x, z in [(-WIDTH/2, -DEPTH/2), (WIDTH/2, -DEPTH/2), 
                 (-WIDTH/2, DEPTH/2), (WIDTH/2, DEPTH/2)]:
        pillar = cyl(f"pillar_{x}_{z}", 1.2, HEIGHT, (x, HEIGHT/2, z), None, verts=12)
        place(pillar, "frame")
        parent(pillar, root)

    # Walls
    # North wall
    wall_n = rbox("wall_n", WIDTH, HEIGHT, WALL_THICK,
                 (0, HEIGHT/2, -DEPTH/2), None)
    place(wall_n, "wall")
    parent(wall_n, root)

    # South wall (with door opening)
    wall_s_left = rbox("wall_s_left", WIDTH/2 - 8, HEIGHT, WALL_THICK,
                      (-WIDTH/4 - 4, HEIGHT/2, DEPTH/2), None)
    place(wall_s_left, "wall")
    parent(wall_s_left, root)

    wall_s_right = rbox("wall_s_right", WIDTH/2 - 8, HEIGHT, WALL_THICK,
                       (WIDTH/4 + 4, HEIGHT/2, DEPTH/2), None)
    place(wall_s_right, "wall")
    parent(wall_s_right, root)

    wall_s_top = rbox("wall_s_top", 16, HEIGHT - 20, WALL_THICK,
                     (0, HEIGHT - (HEIGHT-20)/2, DEPTH/2), None)
    place(wall_s_top, "wall")
    parent(wall_s_top, root)

    # East wall
    wall_e = rbox("wall_e", WALL_THICK, HEIGHT, DEPTH,
                 (WIDTH/2, HEIGHT/2, 0), None)
    place(wall_e, "wall")
    parent(wall_e, root)

    # West wall
    wall_w = rbox("wall_w", WALL_THICK, HEIGHT, DEPTH,
                 (-WIDTH/2, HEIGHT/2, 0), None)
    place(wall_w, "wall")
    parent(wall_w, root)

    # Roof
    roof = rbox("roof", WIDTH + 2, 1.5, DEPTH + 2,
               (0, HEIGHT + 0.75, 0), None)
    place(roof, "roof")
    parent(roof, root)

    # Roof trusses
    for i in range(int(WIDTH / 8)):
        x = -WIDTH/2 + 4 + i * 8
        truss = rbox(f"truss_{i}", 0.3, 2.0, DEPTH,
                    (x, HEIGHT + 1.5, 0), None)
        place(truss, "frame")
        parent(truss, root)

    # Large sliding door
    door = rbox("door", 14, 18, 0.3,
               (0, 9, DEPTH/2 + 0.3), None)
    place(door, "door")
    parent(door, root)

    # Door tracks
    for side in [-1, 1]:
        track = rbox(f"track_{side}", 0.2, 0.3, DEPTH + 4,
                    (side * 8, 18.5, DEPTH/2), None)
        place(track, "frame")
        parent(track, root)

    # Ventilation units on roof
    for i in range(3):
        x = -WIDTH/3 + i * WIDTH/3
        vent = rbox(f"vent_{i}", 3, 2, 3,
                   (x, HEIGHT + 2.5, 0), None)
        place(vent, "detail")
        parent(vent, root)

    # Warning lights on corners
    for x, z in [(-WIDTH/2, -DEPTH/2), (WIDTH/2, -DEPTH/2),
                 (-WIDTH/2, DEPTH/2), (WIDTH/2, DEPTH/2)]:
        light = cyl(f"light_{x}_{z}", 0.3, 0.8, (x, HEIGHT + 2, z), None, verts=8)
        place(light, "detail")
        parent(light, root)

    export(root, "high_bay.glb")
    print(f"High Bay exported: {len(PARTS)} parts, {WIDTH}x{DEPTH}x{HEIGHT}m")
    return root

build_high_bay()
