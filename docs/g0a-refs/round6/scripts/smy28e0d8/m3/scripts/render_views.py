# Headless Cycles preview with ground plane, per-asset view presets.
# Usage: blender -b -P render_views.py -- <in.glb> <outdir> <prefix> <view,view,...> [samples] [resx resy]
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); OUTDIR = argv[1]; PREFIX = argv[2]
views = argv[3].split(',')
samples = int(argv[4]) if len(argv) > 4 else 20
RX = int(argv[5]) if len(argv) > 5 else 700
RY = int(argv[6]) if len(argv) > 6 else 860
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
deps = bpy.context.evaluated_depsgraph_get()
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))
if len(argv) > 7:  # optional "cx,cy,cz,size" framing override (for pixel-matched before/after pairs)
    cx, cy, cz, size = [float(x) for x in argv[7].split(',')]
    ctr = Vector((cx, cy, cz))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.device = 'CPU'
sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55
def light(name, loc, energy):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o
light("key", (4, -5, 6), 5.0); light("rim", (-5, 4, 3), 1.6); light("fill", (-2, -6, 1), 0.9)
# ground plane at z=0 (so contact/sinking is visible)
bpy.ops.mesh.primitive_plane_add(size=max(30.0, size * 8), location=(ctr.x, ctr.y, 0.0))
g = bpy.context.object; g.name = "_ground"
gm = bpy.data.materials.new("_groundmat"); gm.use_nodes = True
bs = gm.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = (0.13, 0.12, 0.11, 1); bs.inputs["Roughness"].default_value = 0.85
g.data.materials.append(gm)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = max(0.001, size / 2000); cam_d.clip_end = max(1000.0, size * 20)
SPAN = {"front": ((0, -1, 0.10), 0.0, 1.9, 60), "back": ((0, 1, 0.10), 0.0, 1.9, 60),
        "left": ((-1, 0, 0.08), 0.0, 1.9, 60), "right": ((1, 0, 0.08), 0.0, 1.9, 60),
        "threeq": ((-0.75, -0.9, 0.30), 0.0, 1.9, 60), "threeq2": ((0.85, 0.75, 0.32), 0.0, 1.9, 60),
        "top": ((0, -0.2, 1.0), 0.0, 1.9, 60), "low": ((-0.8, -1, -0.08), 0.0, 1.9, 60),
        "nose": ((0.55, 0.8, 0.24), 0.0, 1.9, 60), "tail": ((-0.55, -0.8, 0.24), 0.0, 1.9, 60),
        "wheel": ((-0.72, -0.55, 0.06), -0.33, 0.55, 70), "frontlow": ((0.2, -1, -0.05), -0.2, 1.2, 65)}
for v in views:
    d, fz, fd, lens = SPAN.get(v, SPAN["threeq"])
    dirn = Vector(d).normalized(); dist = size * fd
    focus = ctr + Vector((0, 0, size * fz))
    cam.location = focus + dirn * dist
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (PREFIX, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
