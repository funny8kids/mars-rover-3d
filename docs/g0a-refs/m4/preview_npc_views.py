# Extra true-front Cycles views for the NPC assets (derived from
# .scratch/blender/preview_cycles.py, same engine/settings). The stock script's
# `front` camera sits at -Y; these +Y views look at the +Y-facing NPC front.
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ASSET = argv[0]
GLB = os.path.abspath(argv[1])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath("previews")
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
deps = bpy.context.evaluated_depsgraph_get()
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
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
sc.render.resolution_x = 700; sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
def light(name, loc, energy):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
light("key", (4, 5, 6), 5.0)
light("rim", (-5, -4, 3), 1.6)
light("fill", (-2, 6, 1), 0.9)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = max(0.001, size / 2000); cam_d.clip_end = max(1000.0, size * 20)
SPAN = {
    "nface":   ((0.0, 1.0, 0.06), 0.0, 1.90, 60),
    "nface34": ((-0.62, 0.86, 0.16), 0.0, 1.90, 60),
    "nface34r": ((0.62, 0.86, 0.16), 0.0, 1.90, 60),
    "nside":   ((1.0, 0.06, 0.06), 0.0, 1.90, 60),
    "nback34": ((0.68, -0.86, 0.22), 0.0, 1.90, 60),
    "nbust":   ((-0.30, 0.92, 0.20), 0.30, 1.15, 85),
    "nhead":   ((-0.18, 0.98, 0.03), 0.42, 0.62, 85),
    "nlegs":   ((-0.35, 0.90, -0.05), -0.28, 1.25, 75),
}
print('BOUNDS', tuple(round(c,3) for c in mn), tuple(round(c,3) for c in mx), 'size', round(size,3))
for v in (argv[2:] or ["nface"]):
    d, fz, fd, lens = SPAN[v]
    dirn = Vector(d).normalized(); dist = size * fd
    focus = ctr + Vector((0, 0, size * fz))
    print('CAMDBG', v, 'size', round(size,3), 'ctr', tuple(round(c,3) for c in ctr), 'dist', round(dist,3), 'loc', tuple(round(c,3) for c in (focus + dirn * dist)), 'lens', lens)
    cam.location = focus + dirn * dist
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (ASSET, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_DONE", ASSET)
