# Night previews for mega_megablocks.glb (one 3/4 view per node + whole-kit night hero).
# Run: blender --background --python scripts/preview_nodes_night.py -- <glb> [outdir]
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 12
sc.cycles.use_denoising = False
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.view_settings.exposure = 0.25

world = bpy.data.worlds.new("night") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.004, 0.007, 0.020, 1.0)
bg.inputs[1].default_value = 0.30


def sun(name, loc, energy, color=(1, 1, 1), angle=3.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


moon = sun("moon", (-0.55, -0.8, 0.55), 0.75, (0.62, 0.72, 1.0))
fill = sun("fill", (0.85, -0.3, 0.25), 0.18, (0.55, 0.62, 0.9))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.lens = 30.0
cam_d.sensor_width = 36.0
cam_d.clip_start = 1.0
cam_d.clip_end = 20000.0


def look_at(obj, target, direction, dist):
    d = Vector(direction).normalized()
    obj.location = Vector(target) + d * dist
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def bbox(o):
    mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
    mw = o.matrix_world
    for c in o.bound_box:
        w = mw @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
    return mns, mxs


# ---- per-node 3/4 views
sc.render.resolution_x = 520
sc.render.resolution_y = 700
orig_loc = {o.name: o.location.copy() for o in meshes}
for o in meshes:
    for q in meshes:
        q.hide_render = (q is not o)
    o.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    mn, mx = bbox(o)
    H = mx.z - mn.z
    W = max(mx.x - mn.x, mx.y - mn.y)
    target = (0.0, 0.0, H * 0.47)
    dist = max(H * 1.18, W * 2.1)
    look_at(cam, target, (-0.52, -0.84, 0.18), dist)
    sc.render.filepath = os.path.join(OUTDIR, "night_%s.png" % o.name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
    o.location = orig_loc[o.name]

# ---- whole-kit night hero
for q in meshes:
    q.hide_render = False
    q.location = orig_loc[q.name]
bpy.context.view_layer.update()
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    a, b = bbox(o)
    for i in range(3):
        mns[i] = min(mns[i], a[i]); mxs[i] = max(mxs[i], b[i])
ctr = (mns + mxs) / 2
size = max((mxs - mns)[i] for i in range(3))
sc.render.resolution_x = 760
sc.render.resolution_y = 480
cam_d.lens = 34.0
look_at(cam, (ctr.x, ctr.y, ctr.z * 0.92), (-0.45, -0.86, 0.22), size * 1.45)
sc.render.filepath = os.path.join(OUTDIR, "night_kit_hero.png")
bpy.ops.render.render(write_still=True)
print("RENDERED", sc.render.filepath)
print("NIGHT_PREVIEW_DONE")
