# Wide-angle 3/4 preview for the 5.4 m M-2 hauler. Adapted from
# .scratch/blender/preview_cycles.py (same Cycles CPU 24-sample lighting and
# 700x860 frame); only the camera distance/lens differ so the whole 5.4 m
# vehicle fits the portrait frame without clipping.
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or "/tmp/rsb_preview"
PREFIX = argv[1] if len(argv) > 1 else "sol_mule"
VIEWS = argv[2:] or ["threeq", "rear34"]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.device = 'CPU'
sc.render.resolution_x = 700
sc.render.resolution_y = 860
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

light("key", (4, -5, 6), 5.0)
light("rim", (-5, 4, 3), 1.6)
light("fill", (-2, -6, 1), 0.9)
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = max(0.001, size / 2000)
cam_d.clip_end = max(1000.0, size * 30)

SPAN = {
    "threeq": ((-0.85, -1.0, 0.36), 0.02, 2.35, 55),
    "rear34": ((0.85, 1.0, 0.40), 0.02, 2.35, 55),
    "frontlow": ((-0.45, -1.0, 0.10), 0.0, 2.15, 60),
    "side": ((-1.0, 0.0, 0.12), 0.02, 2.35, 60),
}
for v in VIEWS:
    d, fz, fd, lens = SPAN[v]
    dirn = Vector(d).normalized()
    focus = ctr + Vector((0, 0, size * fz))
    cam.location = focus + dirn * (size * fd)
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (PREFIX, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("WIDE_PREVIEW_DONE", PREFIX)
