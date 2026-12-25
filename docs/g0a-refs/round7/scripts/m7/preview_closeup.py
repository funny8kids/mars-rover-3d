# Close-up night renders for detail checks on mega_airships.glb (m7).
# Usage: blender --background --python scripts/preview_closeup.py -- <glb> <outdir> <spec> [<spec> ...]
# spec = name:node:tx,ty,tz:dx,dy,dz:dist:lens   (local Blender offsets from the node origin)
import math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); OUTDIR = os.path.abspath(argv[1]); SPECS = argv[2:]
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 28; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Filmic"; sc.view_settings.look = "Medium High Contrast"; sc.view_settings.exposure = 0.6
sc.world = bpy.data.worlds.new("night"); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.012, 0.016, 0.034, 1); bg.inputs[1].default_value = 1.0
def sun(name, direction, color, energy):
    d = bpy.data.lights.new(name, "SUN"); d.energy = energy; d.color = color; d.angle = math.radians(4)
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
sun("moon", (0.45, 0.55, -0.70), (0.62, 0.80, 1.00), 2.2)
sun("mrim", (-0.65, -0.55, -0.25), (1.00, 0.22, 0.62), 1.1)
sun("cfill", (0.30, -0.20, 0.90), (0.25, 0.80, 1.00), 0.45)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam; cam_d.clip_start = 0.1; cam_d.clip_end = 50000
for spec in SPECS:
    name, node, tgt, dr, dist, lens = spec.split(":")
    tx, ty, tz = [float(v) for v in tgt.split(",")]
    dx, dy, dz = [float(v) for v in dr.split(",")]
    dist = float(dist); lens = float(lens)
    objs = [o for o in meshes if o.name == node or o.name.startswith(node)]
    for o in meshes: o.hide_render = o not in objs
    base = objs[0].matrix_world.translation if objs else Vector((0,0,0))
    focus = base + Vector((tx, ty, tz))
    dirn = Vector((dx, dy, dz)).normalized()
    cam.location = focus + dirn * dist
    cam.rotation_euler = (-dirn).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    sc.render.resolution_x = 900; sc.render.resolution_y = 560; sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUTDIR, "close_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("CLOSE", name, sc.render.filepath, flush=True)
print("CLOSE_DONE")
