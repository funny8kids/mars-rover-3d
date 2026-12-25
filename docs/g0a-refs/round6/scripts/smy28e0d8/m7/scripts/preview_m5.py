"""WP-M5 Cycles preview renderer (before/after) with in-game composition for
sol_districts FRONTAGES and sol_outposts ring SITES. 700x860, 24 samples CPU.
Usage: blender --background --python scripts/preview_m5.py -- <name> <abs.glb>
Env: RSB_PREVIEW_OUT = output dir (default previews/); RSB_TAG = before|after
"""
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ASSET, GLB = argv[0], os.path.abspath(argv[1])
OUT = os.environ.get('RSB_PREVIEW_OUT') or 'previews'
TAG = os.environ.get('RSB_TAG') or 'x'
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

# ---- in-game composition (mirrors src/world/{districts,outposts,frontierPlan}.js) ----
if ASSET == 'sol_districts':
    FRONT = [('cargo', 14.7, -43.4, 0.0), ('ice', 43.7, 10.0, -math.pi / 2),
             ('farm', 13.7, 44.0, math.pi), ('hab', -17.0, 0.0, -math.pi / 2),
             ('arcade', 17.0, -3.0, math.pi / 2), ('atrium', 8.0, 17.0, 0.0)]
    for nm, gx, gz, yaw in FRONT:
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        o.location = (gx, -gz, 0.0)
        o.rotation_euler = (0.0, 0.0, yaw)
    sw = bpy.data.objects.get('skywalk')
    if sw is not None:
        s = Vector((16.5, -3.16, 6.17)); e = Vector((12.98, -15.91, 6.17))
        d = e - s
        sw.location = (s + e) * 0.5
        sw.rotation_euler = (0.0, 0.0, -math.atan2(-d.y, d.x))
        sw.scale = (d.length / 13.1, 1.0, 1.0)
elif ASSET == 'sol_outposts':
    R = 175.0 * (1.0 + 13.5 / 175.0)
    SITES = [('station_N', 0.0, -R), ('station_E', R, 0.0), ('station_S', 0.0, R), ('station_W', -R, 0.0)]
    for nm, gx, gz in SITES:
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        o.location = (gx, -gz, 0.0)
        o.rotation_euler = (0.0, 0.0, math.atan2(-gx, -gz))
bpy.context.view_layer.update()

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.device = 'CPU'
sc.render.resolution_x = 700
sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55
for nm, loc, en in (('key', (40, -50, 60), 5.0), ('rim', (-50, 40, 30), 1.6), ('fill', (-20, -60, 10), 0.9)):
    d = bpy.data.lights.new(nm, 'SUN'); d.energy = en; d.angle = math.radians(2)
    o = bpy.data.objects.new(nm, d); o.location = loc
    o.rotation_euler = (Vector((13, 0, 8)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam); sc.camera = cam

def bbox_of(names=None):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if names is not None:
            ok = False; p = o
            while p is not None:
                if p.name in names: ok = True
                p = p.parent
            if not ok: continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx

def shoot(tag, direction, focus, dist, lens):
    dirn = Vector(direction).normalized()
    cam.location = Vector(focus) + dirn * dist
    cam.rotation_euler = (Vector(focus) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    cam_d.clip_start = max(0.01, dist / 2000)
    cam_d.clip_end = max(2000.0, dist * 20)
    sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (ASSET, tag, TAG))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)

if ASSET == 'sol_districts':
    mn, mx = bbox_of()
    ctr = (mn + mx) * 0.5; size = max(mx - mn)
    shoot('threeq', (-0.75, -0.9, 0.42), ctr, size * 1.25, 55)
    shoot('reverse', (0.8, 0.85, 0.36), ctr, size * 1.25, 55)
    shoot('front', (0.05, -1.0, 0.16), ctr, size * 1.15, 60)
elif ASSET == 'sol_outposts':
    for st in ('station_N', 'station_E', 'station_S', 'station_W'):
        mn, mx = bbox_of({st})
        ctr = (mn + mx) * 0.5
        size = max((mx - mn)[i] for i in range(3))
        if st == 'station_S':
            ctr = Vector((ctr.x, ctr.y, 7.0)); size = max(size, 19.0)
        shoot(st[8:] + '_threeq', (-0.75, -0.9, 0.35), ctr, size * 1.65, 55)
        shoot(st[8:] + '_front', (0.0, -1.0, 0.14), ctr, size * 1.55, 60)
else:  # sol_tower
    mn, mx = bbox_of()
    ctr = (mn + mx) * 0.5; size = max(mx - mn)
    shoot('threeq', (-0.75, -0.9, 0.28), ctr, size * 1.35, 55)
    shoot('front', (0.0, -1.0, 0.10), ctr, size * 1.3, 60)
    shoot('base', (-0.8, -1.0, 0.35), (7.0, 0.0, 9.0), 32.0, 45)
    shoot('arms', (-0.7, -0.9, 0.16), (11.0, 0.0, 84.0), 52.0, 45)
print('PREVIEW_DONE', ASSET, TAG)
