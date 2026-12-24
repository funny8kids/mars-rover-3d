"""Build the RD-06 survey vehicle. blender -b -P tools/blender/sol_rover.py [-- --preview]

Metres. Local -Y is the nose (+Z after glTF export). The wheel pivots are
steered in the game, with the shared roller mesh spinning beneath each.
"""
from pathlib import Path
from math import sin, cos, pi, tau
from collections import defaultdict
from functools import lru_cache
import sys, os

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

root = Path('/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def paint(name, rgb, rough=.4, metal=.08, glow=0):
    m = bpy.data.materials.new('sol_' + name)
    if not m.node_tree:
        m.use_nodes = True
    inputs = m.node_tree.nodes.get('Principled BSDF').inputs
    inputs['Base Color'].default_value = (*rgb, 1)
    inputs['Metallic'].default_value = metal
    inputs['Roughness'].default_value = rough
    if glow:
        inputs['Emission Color'].default_value = (*rgb, 1)
        inputs['Emission Strength'].default_value = glow
    return m


ivory = paint('ivory', (.91, .852, .714), .32)
orange = paint('orange', (1, .152, .013), .34, .15)
ink = paint('graphite', (.031, .042, .06), .41, .28)
alloy = paint('alloy', (.34, .397, .428), .34, .75)
black = paint('seal', (.008, .013, .019), .64, .04)
tyre = paint('tyre', (.046, .05, .056), .84, .01)
cell = paint('cell', (.026, .079, .136), .27, .32)
glass = paint('glass', (.012, .031, .053), .15, .26)
cyan = paint('link', (.07, .83, 1), .18, .04, 2.1)
brake = paint('brake', (1, .021, .005), .2, .02, 2)
boost = paint('boost', (.054, .66, .91), .2, .05, .35)
lamp = paint('lamp', (1, .91, .71), .25, .04, 1.8)
nav = paint('nav', (1, .32, .017), .27, .04, 1.5)


@lru_cache(None)
def form(size, bevel=0, segments=2, sides=0):
    bm = bmesh.new()
    if sides:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=size[0], radius2=size[1], depth=size[2])
    else:
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts[:])
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel,
                        segments=segments, profile=.5, clamp_overlap=True)
    # Axis-aligned faces stay planar, bevels pick up each panel's edge light.
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


def link(obj, loc):
    scene.collection.objects.link(obj)
    obj.location = loc
    return obj


class Kit:
    """Batch the fixed parts before export. One primitive per paint per pivot."""
    def __init__(self):
        self.layers = defaultdict(lambda: ([], []))

    def add(self, shape, loc, paint, rot=None):
        verts, faces = self.layers[paint]
        n = len(verts)
        p = Vector(loc)
        tx = Matrix.Identity(3) if rot is None else (Euler(rot).to_matrix() if isinstance(rot, tuple) else rot)
        verts.extend(p + tx @ v for v in shape[0])
        faces.extend(tuple(n + j for j in f) for f in shape[1])

    # ── A6 rework: budget policy ────────────────────────────────────────────
    # Same parts, same placement, same paint; only bevel rings and rod radial
    # segments are capped so the RD-06 lands inside the m14 vehicle gate
    # (<=45k tris / <=55k verts). Override through the environment to audit.
    BOX_SEG = int(os.environ.get('RSB_ROVER_BOXSEG', '3'))
    ROD_SIDES = int(os.environ.get('RSB_ROVER_SIDES', '16'))
    ROD_BEVEL_SEG = int(os.environ.get('RSB_ROVER_RODBEVEL', '1'))

    def box(self, loc, dims, paint, bevel=.012, seg=2, rot=None):
        self.add(form(dims, bevel, max(1, min(seg, self.BOX_SEG))), loc, paint, rot)

    def rod(self, a, b, r, paint, bevel=0, sides=20, tip=None):
        u, v = Vector(a), Vector(b)
        sides = max(6, min(sides, self.ROD_SIDES))
        self.add(form((r, tip or r, (v-u).length), bevel, self.ROD_BEVEL_SEG, sides),
                 (u+v)*.5, paint, (v-u).to_track_quat('Z', 'Y').to_matrix())

    def mesh(self, name):
        geo = bpy.data.meshes.new(name)
        verts, faces, indices = [], [], []
        for i, (m, (points, polys)) in enumerate(self.layers.items()):
            geo.materials.append(m)
            off = len(verts)
            verts.extend(points)
            faces.extend(tuple(off+j for j in p) for p in polys)
            indices.extend([i]*len(polys))
        geo.from_pydata(verts, [], faces)
        geo.polygons.foreach_set('material_index', indices)
        geo.update()
        return geo

    def make(self, name, loc=(0, 0, 0)):
        return link(bpy.data.objects.new(name, self.mesh(name)), loc)


# Pressure hull, sandwich frame, modular side boxes and crash rails.
body = Kit()
B, R = body.box, body.rod
B((0, 0, .635), (1.31, 2.66, .46), ink, .12, 4)
B((0, 0, .794), (1.56, 2.95, .29), black, .11, 4)
B((0, 0, 1.041), (1.625, 2.86, .457), ivory, .139, 5)
B((0, 0, 1.245), (1.495, 2.651, .154), ink, .069, 3)
B((0, -.6, 1.331), (1.524, 1.29, .152), orange, .071, 3)
for s in (-1, 1):
    B((.8*s, .4, 1.071), (.127, .98, .374), orange, .049, 3)
    B((.84*s, .417, 1.079), (.076, .681, .243), ink, .031)
    for i in range(7):
        B((.885*s, .167+.083*i, 1.083), (.028, .031, .184), alloy, .005, 1, (-.29, 0, 0))
    for y in (-1.04, -.18, 1):
        B((.788*s, y, 1.068), (.105, .092, .42), ink, .02)
        R((.832*s, y, 1.17), (.858*s, y, 1.17), .026, alloy, sides=8)
    # Flush badge on the tool locker.
    B((.815*s, -.599, 1.067), (.031, .526, .211), ink, .014)
    B((.834*s, -.598, 1.067), (.014, .481, .161), ivory, .006)
    for i in (-1, 0, 1):
        B((.845*s, -.594 + i*.113, 1.066), (.011, .064, .124), orange, .003, 1, (-.39, 0, 0))
    # Hinged, high fenders above each tyre leave room for suspension travel.
    for y in (-1.13, 0, 1.13):
        B((.988*s, y, 1.065), (.462, .622, .103), orange if y else ivory, .047, 3)
        # Grip strips and service latches, visible in the driving view.
        B((1.064*s, y, 1.116), (.132, .453, .014), ink, .006, 1)
        for z in (-.117, 0, .117):
            B((1.066*s, y+z, 1.125), (.093, .041, .008), ivory if y else orange, 0,
              rot=(0, 0, s*.37))
        for j in (-1, 1):
            R((.89*s, y+j*.211, 1.105), (.89*s, y+j*.211, 1.122), .024, ink, sides=8)
        B((1.214*s, y, 1.06), (.022, .16, .039), nav, .009, 1)
        B((.924*s, y, 1.006), (.352, .448, .039), ink, .014)
        R((.572*s, y, .728), (.842*s, y, .46), .095, ink, .012)
        R((.71*s, y, .46), (1.062*s, y, .46), .095, alloy, .01)
    # Twin control links behind each wheel and coloured shock absorbers.
    for t in (-1, 1):
        R((.78*s, .546*t, .732), (.81*s, 1.13*t, .466), .066, alloy, .012)
        R((.78*s, .546*t, .732), (.81*s, 0, .466), .066, alloy, .012)
        R((.795*s, .57*t, .579), (.81*s, 1.13*t, .465), .042, ink, .008)
        R((.794*s, .549*t, .91), (.801*s, .549*t, .583), .067, orange, .012)
        R((.8*s, .549*t, .583), (.8*s, .549*t, .48), .037, alloy)
        R((.731*s, .55*t, .644), (.86*s, .55*t, .644), .084, ink, .01)
        R((.86*s, .55*t, .644), (.876*s, .55*t, .644), .042, ivory)
        B((.598*s, t*1.376, .798), (.33, .226, .212), ink, .061, 3)
        R((.498*s, t*1.39, .556), (.498*s, t*1.39, .742), .032, orange, sides=10)
        R((.353*s, t*1.39, .556), (.353*s, t*1.39, .742), .032, orange, sides=10)
        R((.353*s, t*1.39, .556), (.498*s, t*1.39, .556), .032, orange, sides=10)
        B((.59*s, t*1.392, 1.029), (.309, .135, .33), ink, .055, 3)
        for dz in (-.067, .067):
            B((.59*s, t*1.46, 1.034+dz), (.231, .037, .078), brake if t == 1 else lamp, .018, 2)
    # Top carrier, curved corner handles, rail-mounted rear work lights.
    R((.665*s, -.984, 1.427), (.665*s, 1.122, 1.427), .027, ivory, sides=12)
    for y in (-.96, -.12, .480, 1.103):
        B((.665*s, y, 1.359), (.084, .077, .18), alloy, .022)
    B((.61*s, 1.22, 1.314), (.202, .139, .134), orange, .038)
    B((.61*s, 1.293, 1.323), (.12, .022, .047), nav, .008)
    B((.46*s, -1.257, 1.281), (.331, .18, .113), ink, .04)
    B((.46*s, -1.347, 1.281), (.247, .025, .063), lamp, .012)
    # Isolated power arrays, with inset metallic grid. 
    B((.292*s, .508, 1.341), (.577, 1.204, .083), alloy, .032)
    B((.292*s, .508, 1.376), (.526, 1.151, .032), cell, .013)
    for i in range(1, 6):
        B((.292*s, -.068 + .192*i, 1.393), (.521, .009, .004), alloy, 0)
    for i in range(1, 3):
        B(((.028 + .176*i)*s, .508, 1.393), (.007, 1.141, .004), alloy, 0)

# A bright serial plate, aft power strip and port-starboard service markings.
B((0, 1.419, 1.047), (.824, .052, .31), orange, .023, 2)
B((0, 1.45, 1.049), (.526, .022, .282), ivory, .009, 2)
for i, digits in enumerate(('abcdef', 'acdefg')):
    x = .098 - .196*i
    for j, (dx, dz, w, h) in enumerate(((0, .097, .139, .034), (-.054, .051, .035, .097),
            (-.054, -.051, .035, .097), (0, -.097, .139, .034), (.054, -.051, .035, .097),
            (.054, .051, .035, .097), (0, 0, .125, .034))):
        if 'abcdefg'[j] in digits:
            B((x+dx, 1.465, 1.079+dz*.84), (w, .01, h), ink, 0)
for t in (-1, 1):
    B((0, 1.451*t, .767), (.9, .111, .162), ink, .037)
    B((0, 1.51*t, .762), (.744, .036, .083), black, .014)
    for i in range(-4, 5):
        B((i*.079, 1.532*t, .762), (.056, .017, .062), boost if t == 1 else alloy, .005, 1)
B((0, -1.411, 1.048), (.827, .079, .244), ink, .036)
for i in range(-4, 5):
    B((i*.083, -1.454, 1.048), (.046, .017, .172), black, .007)
B((0, -1.272, 1.328), (.464, .181, .096), ivory, .034)
for s in [-1, 1]:
    B((s*.312, 1.452, 1.068), (.048, .019, .211), ivory, .005, 1, (0, -.29, 0))
    B((s*.533, -.868, 1.409), (.082, .478, .012), ivory, .005, 1)
    B((s*.533, -.388, 1.409), (.082, .412, .012), ivory, .005, 1)
    B((s*.546, -1.482, .762), (.19, .023, .073), alloy, .011)
    for i in (-1, 1):
        R((s*.542+i*.055, -1.486, .761), (s*.542+i*.055, -1.503, .761), .021, ink, sides=8)
# Raised sensor strip on the nose.
B((0, -1.36, 1.327), (.333, .017, .039), ink, .008)
for i in (-1, 0, 1):
    B((i*.086, -1.37, 1.329), (.039, .008, .023), cyan, .003, 1)
# The rear comms mast is intentionally offset to keep the camera silhouette clear.
for s, h in ((-1, 2.12), (1, 2.69)):
    x, y = .556*s, .921
    B((x, y, 1.447), (.18, .187, .136), ink, .047, 3)
    R((x, y, 1.496), (x, y, 1.684), .049, orange, .009, 12)
    R((x, y, 1.676), (x, y+.087, h-.07), .018, alloy, sides=12, tip=.013)
    R((x, y+.087, h-.082), (x, y+.087, h), .032, nav, .009, 12)
R((0, -.591, 1.337), (0, -.591, 1.521), .341, ink, .026, 32)
R((0, -.591, 1.51), (0, -.591, 1.543), .268, alloy, .011, 32)
B((0, -.591, 1.722), (.402, .333, .384), ivory, .074, 3)
B((0, -.413, 1.762), (.241, .061, .347), ink, .024, 2)
for i in range(4):
    B((0, -.382, 1.652+i*.055), (.159, .025, .022), alloy, .007, 1)
R((0, -.591, 1.847), (0, -.591, 1.974), .22, ink, .022, 24)
body.make('sol_chassis')

# Panoramic two-lens sensor with its own pan pivot.
head = Kit()
B, R = head.box, head.rod
B((0, 0, .224), (1.074, .581, .551), ivory, .167, 6)
B((0, -.129, .219), (1.104, .405, .493), ink, .156, 5)
B((0, -.26, .221), (.972, .197, .39), glass, .094, 4)
B((0, .238, .215), (.879, .164, .381), orange, .078, 4)
B((0, .316, .241), (.693, .051, .166), black, .023)
B((0, .343, .231), (.534, .026, .063), cyan, .012)
B((0, .019, .497), (.743, .289, .018), ink, .009)
for i in range(-3, 4):
    B((i*.09, .02, .51), (.037, .206, .013), alloy, .005, 1)
for s in (-1, 1):
    for j in (-1, 1):
        R((.36*s, .309, .216+j*.116), (.36*s, .329, .216+j*.116), .018, ink, sides=8)
    R((.228*s, -.302, .219), (.228*s, -.394, .219), .179, alloy, .009, 32)
    R((.228*s, -.39, .219), (.228*s, -.424, .219), .151, black, .01, 32)
    R((.228*s, -.418, .219), (.228*s, -.437, .219), .119, cyan, .006, 32)
    R((.228*s, -.431, .219), (.228*s, -.443, .219), .091, glass, .005, 32)
    R((.228*s+.033, -.441, .266), (.228*s+.033, -.446, .266), .026, lamp, sides=12)
    R((.472*s, .033, .216), (.553*s, .033, .216), .152, ink, .01, 24)
    R((.542*s, .033, .216), (.572*s, .033, .216), .103, orange, .01, 24)
    R((.568*s, .033, .216), (.578*s, .033, .216), .047, alloy, sides=8)
head.make('sensor_pan', (0, -.591, 1.948))


def wheel():
    w = Kit()
    R, B = w.rod, w.box
    # A single left-to-right roller mesh. Rotate 180 degrees at the opposite side.
    R((-.198, 0, 0), (.198, 0, 0), .424, black, .05, 32)
    R((.176, 0, 0), (.208, 0, 0), .354, tyre, .012, 32)
    R((.2, 0, 0), (.219, 0, 0), .29, orange, .007, 32)
    R((.216, 0, 0), (.227, 0, 0), .244, ink, .004, 32)
    R((.222, 0, 0), (.26, 0, 0), .139, alloy, .012, 12)
    R((.255, 0, 0), (.271, 0, 0), .092, orange, .005, 12)
    R((.27, 0, 0), (.275, 0, 0), .049, ink, sides=6)
    for i in range(24):
        a = i * tau / 24
        axle = Matrix.Rotation(a, 3, 'X')
        for s in (-1, 1):
            # Low-profile split chevrons. Mesh radius = 0.46 m including tread.
            B(axle @ Vector((.109*s, 0, .421)), (.217, .079, .069), tyre, .009, 1,
              axle @ Matrix.Rotation(-s*.257, 3, 'Z'))
        if i % 3 == 0:
            B(axle @ Vector((.226, 0, .183)), (.036, .077, .12), alloy, .01, 1, axle)
            R((.242, -.202*sin(a), .202*cos(a)), (.253, -.202*sin(a), .202*cos(a)), .019, ink, sides=6)
            B(axle @ Vector((.208, 0, .332)), (.018, .058, .051), black, .006, 1, axle)
    return w.mesh('sol_roller')


roller = wheel()
for i in range(6):
    side = -1 if i % 2 == 0 else 1
    pivot = link(bpy.data.objects.new(f'wheelpivot_{i}', None), (side*1.078, (i//2-1)*1.13, .46))
    part = link(bpy.data.objects.new(f'tread_{i}', roller), (0, 0, 0))
    part.parent = pivot
    if side < 0:
        part.rotation_euler.z = pi

scene.view_layers[0].update()
import os
dest = Path(os.environ.get('RSB_OUT', str(root / 'public' / 'assets'))) / 'sol_rover.glb'
dest.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(dest), export_format='GLB', export_yup=True,
                          export_animations=False, export_texcoords=False)
print('RD-06', dest, dest.stat().st_size, 'bytes')

if '--preview' in sys.argv:
    def station(obj, pos, focus=(0, 0, 1.26)):
        link(obj, pos)
        obj.rotation_euler = (Vector(focus) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        return obj

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.world = bpy.data.worlds.new('Ambient')
    scene.world.color = (.123, .148, .207)
    scene.render.resolution_x, scene.render.resolution_y = 1000, 800
    scene.render.resolution_percentage = 100
    for i, (pos, rgb, power) in enumerate((((-4, -4, 6), (1, .88, .73), 900),
            ((2, 4, 5), (.77, .884, 1), 600), ((4, -4, 6), (1, .611, .35), 1200))):
        light = bpy.data.lights.new(f'Light{i}', 'AREA')
        light.energy, light.color, light.size = power, rgb, 4
        station(bpy.data.objects.new(light.name, light), pos)
    floor = Kit()
    floor.box((0, 0, -.051), (80, 80, .1), paint('sand', (.27, .088, .047), .88))
    floor.make('ground')
    scene.camera = station(bpy.data.objects.new('camera', bpy.data.cameras.new('lens')), (4.96, -5.32, 3.3))
    scene.render.filepath = str(root / 'shots' / 'rover-preview.png')
    bpy.ops.render.render(write_still=True)
