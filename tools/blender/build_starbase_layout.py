# Blender builder for the complete Starbase scene layout
# Arranges all buildings to match the real SpaceX Starbase at Boca Chica
#
# Real Starbase layout (simplified):
# - Launch site (OLM + Tower) at the south end, near the water
# - Tank farm to the west of launch
# - Production tent (Starfactory) to the north
# - Integration high bay to the northeast
# - Road network connecting everything
#
# Run: blender --background --python tools/blender/build_starbase_layout.py
import os, sys, math, bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbkit import (OUT, TAU, mat, rbox, cyl, empty, export)

bpy.ops.wm.read_factory_settings(use_empty=True)

# ── Starbase layout coordinates (metres from centre) ─────────────────────────────
# Real Starbase is roughly 1km x 500m, we scale to fit our ~300m island
SCALE = 0.25  # Scale factor to fit the island

# Key locations (x, z) in scene coordinates
LAUNCH_POS = (0, -80)           # Launch pad at south end
TOWER_POS = (0, -78)            # Launch tower just north of pad
TANK_FARM_POS = (-50, -60)      # Tank farm west of launch
PRODUCTION_POS = (0, 40)        # Production tent to the north
HIGHBAY_POS = (45, 30)          # Integration high bay northeast
ROAD_NORTH = 0                  # Main north-south road
ROAD_EAST = 35                  # East-west road

# Materials
P = {
    "road":     mat("base_road", (0.35, 0.33, 0.30), rough=0.90, metal=0.05),
    "pad":      mat("base_pad", (0.50, 0.48, 0.45), rough=0.85, metal=0.10),
    "building": mat("base_building", (0.60, 0.58, 0.55), rough=0.70, metal=0.30),
    "tent":     mat("base_tent", (0.75, 0.73, 0.70), rough=0.60, metal=0.20),
}

PARTS = []

def add(o):
    PARTS.append(o)
    return o

def make_road(name, x1, z1, x2, z2, width=8):
    """Build a road segment between two points"""
    dx = x2 - x1
    dz = z2 - z1
    length = math.sqrt(dx*dx + dz*dz)
    angle = math.atan2(dx, dz)

    road = rbox(name, width, 0.3, length)
    road.location = ((x1+x2)/2, 0.15, (z1+z2)/2)
    road.rotation_euler = (0, angle, 0)
    road.data.materials.append(P["road"])
    add(road)
    return road

def make_building(name, x, z, width, depth, height, roof_type="flat"):
    """Build a simple building"""
    building = bpy.data.objects.new(name, None)
    building.empty_display_type = 'PLAIN_AXES'
    building.location = (x, 0, z)
    bpy.context.collection.objects.link(building)

    # Main structure
    body = rbox(f"{name}_body", width, height, depth)
    body.location = (0, height/2, 0)
    body.data.materials.append(P["building"])
    building.children.link(body)
    add(body)

    # Roof
    if roof_type == "peaked":
        roof = rbox(f"{name}_roof", width + 1, 2.0, depth + 1)
        roof.location = (0, height + 1, 0)
    else:
        roof = rbox(f"{name}_roof", width + 0.5, 0.5, depth + 0.5)
        roof.location = (0, height + 0.25, 0)
    roof.data.materials.append(P["pad"])
    building.children.link(roof)
    add(roof)

    return building

def make_tent(name, x, z, width, depth, height):
    """Build a tent-like structure (for production tent)"""
    tent = bpy.data.objects.new(name, None)
    tent.empty_display_type = 'PLAIN_AXES'
    tent.location = (x, 0, z)
    bpy.context.collection.objects.link(tent)

    # Tent frame (arched)
    n_arches = int(width / 5)
    for i in range(n_arches):
        xp = -width/2 + i * 5 + 2.5
        arch = cyl(f"{name}_arch_{i}", 0.3, height, 8)
        arch.location = (xp, height/2, 0)
        arch.data.materials.append(P["building"])
        tent.children.link(arch)
        add(arch)

    # Tent covering (simplified as a box)
    cover = rbox(f"{name}_cover", width, height * 0.8, depth)
    cover.location = (0, height * 0.6, 0)
    cover.data.materials.append(P["tent"])
    tent.children.link(cover)
    add(cover)

    return tent

# ── Build the Starbase layout ────────────────────────────────────────────────────
starbase = bpy.data.objects.new("StarbaseLayout", None)
starbase.empty_display_type = 'PLAIN_AXES'
bpy.context.collection.objects.link(starbase)

# Main north-south road
make_road("road_main", 0, -100, 0, 80, 10)

# East-west roads
make_road("road_east_west", -70, -60, 70, -60, 8)
make_road("road_east_west_2", -70, 20, 70, 20, 8)

# Launch pad area (large concrete pad)
launch_pad = cyl("launch_area", 35, 0.8, 32)
launch_pad.location = (LAUNCH_POS[0], 0.4, LAUNCH_POS[1])
launch_pad.data.materials.append(P["pad"])
starbase.children.link(launch_pad)
add(launch_pad)

# Tank farm pad
tank_pad = rbox("tank_farm_pad", 50, 0.5, 40)
tank_pad.location = (TANK_FARM_POS[0], 0.25, TANK_FARM_POS[1])
tank_pad.data.materials.append(P["pad"])
starbase.children.link(tank_pad)
add(tank_pad)

# Production tent (Starfactory) - large tent structure
make_tent("starfactory", PRODUCTION_POS[0], PRODUCTION_POS[1], 40, 25, 15)

# Integration high bay
make_building("high_bay", HIGHBAY_POS[0], HIGHBAY_POS[1], 30, 20, 25, "peaked")

# Support buildings
make_building("control_center", -30, -40, 20, 15, 8)
make_building("warehouse_1", -40, 50, 25, 18, 10)
make_building("warehouse_2", 40, 50, 25, 18, 10)
make_building("office", 30, -40, 15, 12, 6)

# Perimeter fence (simplified as a ring of posts)
fence_r = 110
fence_n = 48
for i in range(fence_n):
    angle = i * TAU / fence_n
    x = math.cos(angle) * fence_r
    z = math.sin(angle) * fence_r
    post = cyl(f"fence_post_{i}", 0.2, 3.0, 6)
    post.location = (x, 1.5, z)
    post.data.materials.append(P["building"])
    starbase.children.link(post)
    add(post)

# Export
export("starbase_layout", starbase)
print(f"Starbase layout exported: {len(PARTS)} parts")
print(f"Launch at {LAUNCH_POS}, Tank Farm at {TANK_FARM_POS}")
print(f"Production at {PRODUCTION_POS}, High Bay at {HIGHBAY_POS}")
