# -*- coding: utf-8 -*-
"""Fixed-camera interior renders of hub_shell_v1 (before/after) for defect review.
Run: RSB_PREVIEW_OUT=<dir> blender --background --python scripts/render_shell_interior.py -- <glb> <prefix>
"""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb, prefix = argv[0], argv[1]
OUT = os.environ.get("RSB_PREVIEW_OUT", "/tmp/rsb_preview")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 16
sc.cycles.device = "CPU"
try:
    sc.cycles.use_denoising = True
except Exception:
    pass
sc.render.resolution_x = 700
sc.render.resolution_y = 860
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.25

def area(name, loc, target, energy, size):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)

area("hall", (0.0, 0.0, 4.05), (0.0, 0.0, 0.0), 900, 5.0)
area("lounge", (-6.5, 0.5, 4.0), (-8.0, 0.5, 0.8), 380, 3.0)
area("rack", (-6.8, -4.0, 4.0), (-8.3, -4.0, 0.8), 380, 3.0)
area("front", (5.0, 4.5, 4.0), (5.0, 5.0, 1.5), 300, 3.0)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.05
cam_d.clip_end = 100.0
VIEWS = {
    "lounge": ((-1.2, 2.6, 1.62), (-8.2, 0.4, 1.12), 22),
    "storage": ((2.4, -1.0, 1.62), (-8.0, -3.9, 1.02), 24),
    "console": ((-1.6, 1.6, 1.62), (0.0, -4.9, 1.05), 22),
}
for vname, (loc, tgt, lens) in VIEWS.items():
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUT, "%s_interior_%s.png" % (prefix, vname))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("INTERIOR_DONE", prefix)
