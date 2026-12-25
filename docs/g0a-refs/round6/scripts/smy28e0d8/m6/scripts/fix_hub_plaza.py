# WP-M4 hub_plaza: fix buried light studs + stud/drain collision, flush drains/joints/thresholds,
# replace the raised torus hazard ring with a flat painted band and the floating ring collar with
# a chamfered skirt grounded on the paving.
# All edits are baked into mesh-local coordinates so every node transform stays bit-identical.
# usage: blender --background --python fix_hub_plaza.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import glbtool as G

argv = sys.argv[sys.argv.index("--") + 1:]
G.reset_import(argv[0])

TAU = math.pi * 2
PHASE = 0.39
# 1. light studs: raise so the lens is flush with the deck (paving top 0.100) and rotate the ring
#    phase clear of the two drain grates at +/-45 deg and clear of the kerb inner face.
for i in range(12):
    a = i / 12.0 * TAU + PHASE
    xn, yn = math.cos(a) * 9.4, math.sin(a) * 9.4
    bowl = G.obj("stud_bowl%d" % i)
    x0, y0 = bowl.location.x, bowl.location.y
    dx, dy = xn - x0, yn - y0
    # local z: world 0.025..0.105 with node z = 0.035 -> local -0.010..+0.070
    vs, fs = G.annulus(0.146, 0.185, -0.010, 0.070, center=(dx, dy, 0.0), nseg=18, chamfer=0.006)
    G.replace_mesh_local(bowl, vs, fs, "plaza_steel")
    lens = G.obj("stud_lens%d" % i)
    lx0, ly0 = lens.location.x, lens.location.y
    G.translate_mesh_local(lens, 0, xn - lx0)
    G.translate_mesh_local(lens, 1, yn - ly0)
    G.scale_mesh_local(lens, 2, 0.030 / 0.028)
    G.translate_mesh_local(lens, 2, 0.011)     # local -0.004..+0.026 -> world 0.074..0.104

# 2. drains: frame -> open rim 0.045..0.107 (node z 0.10 -> local -0.055..+0.007),
#    bars -> flush grate 0.061..0.104 (node z 0.112 -> local -0.051..-0.008)
def drain_rim(z0, z1):
    ox, oy, ix, iy = 0.75, 0.35, 0.67, 0.27
    outer = [(-ox,-oy),(ox,-oy),(ox,oy),(-ox,oy)]
    inner = [(-ix,-iy),(ix,-iy),(ix,iy),(-ix,iy)]
    vs = []
    for z in (z0, z1):
        for (x, y) in outer + inner:
            vs.append((x, y, z))
    fs = []
    for k in range(4):
        k2 = (k+1) % 4
        fs.append((k, k2, 8+k2, 8+k))
        fs.append((4+k2, 4+k, 12+k, 12+k2))
        fs.append((8+k, 8+k2, 12+k2, 12+k))
        fs.append((k2, k, 4+k, 4+k2))
    return vs, fs

for dx0, dz0 in ((-6.6, 6.6), (6.6, -6.6)):
    d = G.obj("drain%g" % dx0)
    vs, fs = drain_rim(-0.055, 0.007)
    G.replace_mesh_local(d, vs, fs, "plaza_steel")
    for i in range(5):
        b = G.obj("drain_bar%g_%d" % (dx0, i))
        vs, fs = G.box((0, 0, 0), (1.38, 0.055, 0.043))
        lv = [(p[0], p[1], p[2] - 0.0295) for p in vs]
        G.replace_mesh_local(b, lv, fs, "plaza_steel")

# 3. hazard ring: flat painted band r 3.85..4.15, z 0.096..0.105 (chamfered top edges)
o = G.obj("hazard_ring")
vs, fs = G.annulus(3.85, 4.15, 0.096, 0.105, nseg=64, chamfer=0.003)
G.replace_mesh_local(o, vs, fs, "plaza_hazard")

# 4. landing disc collar: chamfered skirt hugging the disc rim and grounded on the paving
o = G.obj("disc_collar")
vs, fs = G.annulus(3.45, 3.66, 0.096, 0.200, center=(0, 0, 0), nseg=56, chamfer=0.022)
G.replace_mesh_local(o, vs, fs, "plaza_steel")

# 5. expansion joint strips: 2.5 mm proud (was 15.5 mm) - node z 0.098 unchanged
for s in (-1, 1):
    for nm in ("joint_x%g" % s, "joint_z%g" % s):
        j = G.obj(nm)
        G.scale_mesh_local(j, 2, 0.025 / 0.035)
        G.translate_mesh_local(j, 2, -0.008)      # world 0.0775..0.1025

# 6. threshold bands: 6.5 mm proud (was 40 mm) - node z 0.118 unchanged
for s in (-1, 1):
    t = G.obj("threshold_s%g" % s)
    G.scale_mesh_local(t, 2, 0.028 / 0.045)
    G.translate_mesh_local(t, 2, -0.0255)          # world 0.0785..0.1065

G.export_glb(argv[1])
print("HUB_PLAZA_FIXED", argv[1])
