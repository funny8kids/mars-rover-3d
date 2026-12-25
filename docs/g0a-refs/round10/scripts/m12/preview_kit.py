# m12 (R10) -- per-node + night previews for mega_sky_crown.glb (Cycles CPU).
# Usage: RSB_PREVIEW_OUT=$OUT/previews blender --background --python scripts/preview_kit.py -- <glb> [view ...]
import bpy, math, sys, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
rest = argv[1:]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
SPP = int(os.environ.get("RSB_PREVIEW_SPP", "20"))
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.device = 'CPU'
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")

objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}


def bbox_of(names):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for nm in names:
        o = objs[nm]
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx


def add_plane(size=900.0):
    me = bpy.data.meshes.new("ground")
    h = size * 0.5
    me.from_pydata([(-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0)], [], [(0, 1, 2, 3)])
    me.update()
    m = bpy.data.materials.new("groundmat"); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.020, 0.021, 0.026, 1.0)
    b.inputs["Metallic"].default_value = 0.2
    b.inputs["Roughness"].default_value = 0.75
    me.materials.append(m)
    o = bpy.data.objects.new("ground", me)
    sc.collection.objects.link(o)
    return o


add_plane(900.0)


def light(name, loc, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2); d.color = color
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


day_lights = [light("key", (4, -5, 6), 4.2), light("rim", (-5, 4, 3), 1.4), light("fill", (-2, -6, 1), 0.8)]
night_lights = [light("moon", (-5, -4, 8), 0.88, (0.62, 0.74, 1.0)), light("fill", (4, -6, 2), 0.18, (0.5, 0.6, 1.0))]
for o in night_lights:
    o.hide_render = True

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.5; cam_d.clip_end = 8000.0

ALL = ["sky_fan", "cloud_lens", "holo_ribbon"]
# name: (node list, dir, lens, night, resx, resy, focus_z_frac)
VIEWS = {
    "sky_fan_front":        (["sky_fan"], (0.0, -1.0, 0.42), 50, False, 880, 620, 0.0),
    "sky_fan_threeq":       (["sky_fan"], (-0.72, -1.0, 0.58), 50, False, 880, 620, 0.0),
    "sky_fan_night":        (["sky_fan"], (-0.72, -1.0, 0.40), 50, True, 880, 620, 0.0),
    "cloud_lens_front":     (["cloud_lens"], (0.0, -1.0, 0.10), 48, False, 520, 900, 0.0),
    "cloud_lens_threeq":    (["cloud_lens"], (-0.78, -1.0, 0.26), 48, False, 520, 900, 0.0),
    "cloud_lens_night":     (["cloud_lens"], (-0.70, -1.0, 0.20), 48, True, 520, 900, 0.0),
    "holo_ribbon_front":    (["holo_ribbon"], (0.0, -1.0, 0.32), 55, False, 1100, 460, 0.0),
    "holo_ribbon_threeq":   (["holo_ribbon"], (-0.52, -1.0, 0.50), 55, False, 1100, 460, 0.0),
    "holo_ribbon_night":    (["holo_ribbon"], (-0.52, -1.0, 0.36), 55, True, 1100, 460, 0.0),
    "lineup_day":           (ALL, (-0.16, -1.0, 0.34), 42, False, 1200, 420, 0.04),
    "lineup_night":         (ALL, (-0.16, -1.0, 0.34), 42, True, 1200, 420, 0.04),
}


def fit_cam(nodes, d, lens, fz, margin=0.86):
    mn, mx = bbox_of(nodes)
    ctr = (mn + mx) * 0.5
    size = max((mx - mn)[i] for i in range(3))
    focus = ctr + Vector((0, 0, size * fz))
    dirn = Vector(d).normalized()
    corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    dist = size * 1.6
    for _ in range(24):
        cam.location = focus + dirn * dist
        cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        bpy.context.view_layer.update()
        worst = 0.0
        for p in corners:
            co = world_to_camera_view(sc, cam, p)
            worst = max(worst, abs(co.x - 0.5), abs(co.y - 0.5))
        if worst < 1e-6 or abs(worst - margin) < 0.004:
            break
        dist *= (worst / margin)
    return focus


for v in (rest or list(VIEWS)):
    nodes, d, lens, night, rx, ry, fz = VIEWS[v]
    for nm, ob in objs.items():
        ob.hide_render = (nm not in nodes)
    sc.render.resolution_x = rx; sc.render.resolution_y = ry
    if night:
        bg.inputs[0].default_value = (0.006, 0.010, 0.026, 1); bg.inputs[1].default_value = 0.38
        for o in day_lights: o.hide_render = True
        for o in night_lights: o.hide_render = False
        sc.view_settings.exposure = 0.7
    else:
        bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
        for o in day_lights: o.hide_render = False
        for o in night_lights: o.hide_render = True
        sc.view_settings.exposure = 0.0
    fit_cam(nodes, d, lens, fz)
    sc.render.filepath = os.path.join(OUTDIR, "kit_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("KIT_PREVIEW_DONE")
