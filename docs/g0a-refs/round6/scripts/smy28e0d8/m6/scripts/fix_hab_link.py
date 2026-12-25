# WP-M4 hab_link surgical polish from the input GLB:
#  - foil_band was a solid disc plugging the corridor bore -> rebuild as an annular band (bore 0.92)
#  - port_glass sat 5 mm proud of the port rim -> recess 10 mm inside the rim
#  - cradle was a flat box that met the pressure tube on a 0.4 m strip -> rebuild as a real saddle
#    whose concave top hugs the shell (R 1.03) with chamfered haunches
#  - standoffs floated off the curved crown at their outer edge -> lengthened to seat 8 mm into shell
#  - straps coincided with hoop ribs (rib poked through the strap) -> moved beside the rib + buckles
#  - conduit landed on the footing edge -> moved 30 mm inboard; trunk clips 20 mm inboard
# usage: blender --background --python fix_hab_link.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import glbtool as G
import gm_edit as E

argv = sys.argv[sys.argv.index("--") + 1:]
G.reset_import(argv[0])

# 1. foil_band -> annular band (local z is the tube axis, rotated 90deg about X by node rotation)
o = G.obj("foil_band")
vs, fs = G.annulus(0.935, 1.10, -0.275, 0.275, nseg=26, chamfer=0.014)
G.replace_mesh_local(o, vs, fs, "crew_foil", smooth_angle=42)
o.location.z = 1.75

# 2. port glass recessed inside the port rim (mesh baked; node transform untouched)
for nm in ("port_glass", "port_glass.001", "port_glass.002", "port_glass.003"):
    g = G.obj(nm)
    s = 1.0 if g.matrix_world.translation.x > 0 else -1.0
    E.move_verts(g, range(len(g.data.vertices)), delta_world=Vector((-s * 0.010, 0, 0)))

# 3. cradle -> saddle
def saddle():
    R = 1.03
    cx, cz = 0.0, 1.75
    th_max = math.asin(0.62 / R)
    prof = [(-0.85, 0.50), (-0.85, 0.70), (-0.72, 0.86), (-0.62, 0.927)]
    n = 8
    arc = []
    for k in range(n + 1):
        th = th_max * (2.0 * k / n - 1.0)
        arc.append((R * math.sin(th), cz - R * math.cos(th)))
    prof += arc
    prof += [(0.62, 0.927), (0.72, 0.86), (0.85, 0.70), (0.85, 0.50)]
    ys = (-2.77, 2.77)
    vs = []
    for y in ys:
        for (x, z) in prof:
            vs.append((x, y, z))
    m = len(prof)
    fs = []
    for i in range(m):
        j = (i + 1) % m
        fs.append((i, j, m + j, m + i))
    # caps (fan around centroid; polygon is concave so triangulate via fan around centroid is safe here? use ngon)
    fs.append(tuple(range(m - 1, -1, -1)))
    fs.append(tuple(range(m, 2 * m)))
    return vs, fs

o = G.obj("cradle")
vs, fs = saddle()
G.replace_mesh_world(o, vs, fs, "tap_cast", smooth_angle=34)

# 4. standoffs lengthened so they seat into the curved crown
for i in list(range(4)) + [None]:
    pass
for i in range(8):
    nm = "standoff" if i == 0 else "standoff.%03d" % i
    s = G.obj(nm)
    G.scale_mesh_local(s, 2, 1.12)
    G.translate_mesh_local(s, 2, -0.005)      # 2.763..2.987, node kept at 2.88

# 5. straps moved beside the hoop ribs + buckle blocks
for nm, sgn in (("strap", -1), ("strap.001", 1)):
    st = G.obj(nm)
    G.translate_mesh_local(st, 1, sgn * 0.17)      # mesh is authored in place (node identity)
    parts = []
    for sx in (-1, 1):
        parts.append(G.box((sx * 1.035, sgn * 2.47, 2.14), (0.13, 0.15, 0.13), 0.0))
    G.add_geom(st, [(v, f, "crew_frame") for (v, f) in parts])

# 6. conduit 30 mm inboard, trunk clips 20 mm inboard (mesh baked; node transforms untouched)
G.translate_mesh_local(G.obj("conduit"), 0, -0.03)
for nm in ("trunk_clip", "trunk_clip.001", "trunk_clip.002", "trunk_clip.003"):
    G.translate_mesh_local(G.obj(nm), 0, 0.02)

G.export_glb(argv[1])
print("HAB_LINK_FIXED", argv[1])
