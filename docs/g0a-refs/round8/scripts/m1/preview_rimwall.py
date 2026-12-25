#!/usr/bin/env python3
"""Night preview renderer for mega_rimwall.glb (m1 / R8).

Run inside Blender:
  RSB_PREVIEW_OUT=<dir> .scratch/blender/squashfs-root/AppRun --background \
      --python .ultramath/smy2ic203/m1/scripts/preview_rimwall.py -- <glb> [views...]
Env knobs: W, H, SMP, THREADS, EXPOSURE.
"""
import bpy, os, sys, math, time
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.normpath(os.path.join(HERE, '..', 'out', 'mega_rimwall.glb'))
OUTDIR = os.environ.get('RSB_PREVIEW_OUT') or os.path.normpath(os.path.join(HERE, '..', 'previews'))
os.makedirs(OUTDIR, exist_ok=True)
W = int(os.environ.get('W', '720'))
H = int(os.environ.get('H', '405'))
SMP = int(os.environ.get('SMP', '16'))
THREADS = int(os.environ.get('THREADS', '1'))
EXPOSURE = float(os.environ.get('EXPOSURE', '0.45'))
views_wanted = argv[1:] if len(argv) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SMP
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 1
sc.cycles.transparent_max_bounces = 2
sc.render.threads_mode = 'FIXED'
sc.render.threads = THREADS
sc.render.resolution_x = W
sc.render.resolution_y = H
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.view_settings.exposure = EXPOSURE

# dark blue night world
world = bpy.data.worlds.new('rimwall_night')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.006, 0.010, 0.026, 1.0)
bg.inputs[1].default_value = 1.0

# preview ground slab at z=0 (not part of GLB)
me = bpy.data.meshes.new('preview_ground')
s = 1600.0
me.from_pydata([(-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0)], [], [(0, 1, 2, 3)])
me.update()
gm = bpy.data.materials.new('preview_ground_mat')
gm.use_nodes = True
gb = gm.node_tree.nodes.get('Principled BSDF')
gb.inputs['Base Color'].default_value = (0.012, 0.014, 0.020, 1.0)
gb.inputs['Metallic'].default_value = 0.1
gb.inputs['Roughness'].default_value = 0.72
me.materials.append(gm)
go = bpy.data.objects.new('preview_ground', me)
sc.collection.objects.link(go)


def sun(name, loc, target, energy, color=(1, 1, 1), angle_deg=2.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle_deg)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


# cool moon key from the pit side (front-left), warm amber rim, cool fill
sun('moon_key', (-260, -420, 300), (120, 0, 90), 2.1, (0.62, 0.76, 1.0), 1.5)
sun('amber_rim', (420, 260, 220), (120, 0, 90), 1.0, (1.0, 0.66, 0.38), 3.0)
sun('cool_fill', (380, -300, 120), (120, 0, 90), 0.5, (0.55, 0.72, 1.0), 3.0)

cam_d = bpy.data.cameras.new('preview_cam')
cam = bpy.data.objects.new('preview_cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 5000.0
cam_d.sensor_width = 36.0

# name: (location, target, lens, exposure_shift)
VIEWS = {
    'hero':      ((120.0, -492.0, 126.0), (120.0, 0.0, 90.0), 34.0, 0.0),
    'front_low': ((120.0, -350.0, 28.0),  (120.0, 0.0, 108.0), 23.0, 0.2),
    'close_a':   ((155.0, -260.0, 82.0),  (0.0, 0.0, 95.0),    28.0, 0.1),
    'close_b':   ((295.0, -252.0, 80.0),  (240.0, 0.0, 94.0),  28.0, 0.1),
    'back_high': ((120.0, 440.0, 260.0),  (120.0, 0.0, 82.0),  36.0, 0.2),
    'ground':    ((120.0, -230.0, 3.0),   (120.0, 0.0, 118.0), 18.0, 0.25),
}
order = views_wanted if views_wanted else ['hero', 'front_low', 'close_a', 'close_b', 'ground', 'back_high']
for v in order:
    if v not in VIEWS:
        print('SKIP unknown view', v); continue
    loc, tgt, lens, eoff = VIEWS[v]
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.view_settings.exposure = EXPOSURE + eoff
    sc.render.filepath = os.path.join(OUTDIR, 'rimwall_%s.png' % v)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print('RENDERED %s  %.1fs  %dx%d %dspp' % (sc.render.filepath, time.time() - t0, W, H, SMP), flush=True)
print('PREVIEW_DONE')
