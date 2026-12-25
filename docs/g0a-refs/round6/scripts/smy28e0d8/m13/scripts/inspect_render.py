# Low-res targeted inspection render (Cycles CPU).
# Run: blender --background --python inspect_render.py -- <glb> <out.png> <camx,camy,camz> <tx,ty,tz> [lens=50] [resx=520] [resy=420] [samples=12]
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
cam_loc = Vector([float(x) for x in argv[2].split(",")])
tgt = Vector([float(x) for x in argv[3].split(",")])
lens = float(argv[4]) if len(argv) > 4 else 50.0
rx = int(argv[5]) if len(argv) > 5 else 520
ry = int(argv[6]) if len(argv) > 6 else 420
samples = int(argv[7]) if len(argv) > 7 else 12
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.device = 'CPU'
sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
def light(name, loc, energy, size=2.0):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
light("key", tgt + Vector((4, -5, 6)), 5.0)
light("rim", tgt + Vector((-5, 4, 3)), 1.6)
light("fill", tgt + Vector((-2, -6, 1)), 0.9)
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.01; cd.clip_end = 500; cd.lens = lens
cam.location = cam_loc
cam.rotation_euler = (tgt - cam_loc).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("INSPECT_RENDERED", OUT)
