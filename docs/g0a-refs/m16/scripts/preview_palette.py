# Headless preview renderer for the RED STARBASE Blender assets.
# The viewport-screenshot operator is unavailable in this environment, so a real
# EEVEE render is the only way to look at what the builders produced.
# Run: blender --background --python tools/blender/preview.py -- astronaut [views...]
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ASSET = argv[0] if argv else "astronaut"
GLB = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "public", "assets", ASSET + ".glb"))
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or "/tmp/rsb_preview"
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
# In-game palette pass (src/world/props.js:290-296): three.js multiplies baseColorTexture by
# material.color.  Multiply the two retinted materials' base-color link by the same linear RGB.
PALETTE = {'overhead_crane': (0.26, 0.255, 0.25), 'overhead_crane_trim': (0.468, 0.144, 0.032)}
for m in bpy.data.materials:
    key = m.name.split('.')[0]
    if key in PALETTE and m.use_nodes:
        nt = m.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        inp = bsdf.inputs.get('Base Color') if bsdf else None
        if inp is not None and inp.links:
            src = inp.links[0].from_socket
            mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1.0
            mix.inputs['Color2'].default_value = (*PALETTE[key], 1.0)
            nt.links.new(src, mix.inputs['Color1']); nt.links.new(mix.outputs['Color'], inp)
            print('PALETTE_APPLIED', key, PALETTE[key])

# The glTF importer already undoes the exporter's Y-up bake, so the figure
# stands along Blender Z as authored — no manual rotation here.

# frame the object
deps = bpy.context.evaluated_depsgraph_get()
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    for c in o.bound_box:
        w = (o.matrix_world @ Vector(c))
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
sc.render.resolution_x = 700
sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55

def light(name, loc, energy, size=2.0):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o

light("key", (4, -5, 6), 5.0)
light("rim", (-5, 4, 3), 1.6)
light("fill", (-2, -6, 1), 0.9)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
# The default 100 m far plane simply hides anything the size of a launch stack.
cam_d.clip_start = max(0.001, size / 2000)
cam_d.clip_end = max(1000.0, size * 20)

VIEWS = argv[2:] or ["front", "threeq", "back", "helm"]
# name: (direction, focus offset as a fraction of size, distance fraction, lens)
SPAN = {"front": ((0, -1, 0.10), 0.0, 1.9, 60), "back": ((0, 1, 0.10), 0.0, 1.9, 60),
        "left": ((-1, 0, 0.06), 0.0, 1.9, 60), "right": ((1, 0, 0.06), 0.0, 1.9, 60),
        "threeq": ((-0.75, -0.9, 0.30), 0.0, 1.9, 60), "top": ((0, -0.2, 1.0), 0.0, 1.9, 60),
        "helm": ((0, -1, 0.30), 0.30, 1.35, 85), "boots": ((0, -1, -0.45), -0.42, 1.35, 85),
        "low34": ((-0.8, -1, -0.15), 0.0, 1.9, 60),
        # A ground fitting's beam faces +Y, so `front` (camera on −Y) is its back. `lamp` is the
        # viewpoint that matters for a flood bolted to a deck: standing on the pad, looking down.
        "lamp": ((0.42, 0.74, 0.52), 0.0, 1.5, 60),
        "nose": ((-0.7, -0.75, 0.22), 0.44, 0.30, 70),
        "mid": ((-0.8, -0.6, 0.05), 0.02, 0.30, 70),
        "aft": ((-0.7, -0.75, -0.20), -0.44, 0.30, 70),
        "word": ((0, -1, -0.05), -0.30, 0.20, 70),
        # Wide framing for the 12.49 m cargo gantry: the stock 1.9x distance clips the
        # first/last 0.5 m of a 12.5 m span in a 700x860 portrait frame (the 1.4.0
        # old_crane_front.png demonstrates the clip).  Same lights/world/samples/res.
        "crane_front": ((0, -1, 0.08), 0.0, 2.35, 60),
        "crane_threeq": ((-0.75, -0.9, 0.30), 0.0, 2.45, 60),
        "crane_close": ((-0.32, -1.0, 0.10), 0.0036, 1.05, 70)}
for v in VIEWS:
    d, fz, fd, lens = SPAN.get(v, ((0, -1, 0.2), 0.0, 1.9, 60))
    dirn = Vector(d).normalized()
    dist = size * fd
    focus = ctr + Vector((0, 0, size * fz))
    cam.location = focus + dirn * dist
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (ASSET, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_DONE", ASSET, "meshes", sum(1 for o in bpy.data.objects if o.type == 'MESH'),
      "tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
                  for o in bpy.data.objects if o.type == 'MESH'))
