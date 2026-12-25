# WP-M4 habitat_dome: the dome shell's crown plateau sits at z=4.40 but the crown deck
# (crown_plate z 4.24..4.36, 16 crown_bolts z 4.34..4.39, cupola base ring z 4.24..4.46) was
# authored 0.10 m lower, so the deck, its bolt ring and the cupola base ring were swallowed by
# the shell top; the four pressure-relief valves, two burst plugs, vent stack and cupola all
# sat at the old datum.  Raise the crown stack onto the plateau (keeping total height) and seat
# the plenum roof onto its body/posts and the lift eye onto the roof.
# usage: blender --background --python fix_habitat_dome.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import glbtool as G
import gm_edit as E

argv = sys.argv[sys.argv.index("--") + 1:]
G.reset_import(argv[0])
SH = Vector((0.07224965, 0.0, 0.0))
shell = G.obj("habitat_shell")

def bb(c):
    return (c['mn'] - SH, c['mx'] - SH)

def dim(c):
    mn, mx = bb(c)
    return (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)

def rmax(c):
    mn, mx = bb(c)
    return max(abs(mn.x), abs(mx.x), abs(mn.y), abs(mx.y))

def isz(c, z0, z1, tol=0.01):
    mn, mx = bb(c)
    return abs(mn.z - z0) < tol and abs(mx.z - z1) < tol

def move(c, dz):
    E.move_verts(shell, c['vids'], delta_world=Vector((0, 0, dz)))

# 1. crown plate (r 1.66, z 4.24..4.36) -> 4.34..4.46 (deck 60 mm above the plateau)
plates = E.find_comps(shell, lambda c: isz(c, 4.24, 4.36) and 15 < c['area'] < 20 and rmax(c) > 1.5 and rmax(c) < 1.8)
print("CROWN_PLATE", len(plates))
for c in plates: move(c, +0.10)

# 2. crown bolts (z 4.3425..4.3875, r 1.52) -> sit on new deck
bolts = E.find_comps(shell, lambda c: 4.33 < bb(c)[0].z < 4.355 and 4.37 < bb(c)[1].z < 4.40
                      and max(dim(c)) < 0.09 and 1.0 < rmax(c) < 1.65)
print("CROWN_BOLTS", len(bolts))
for c in bolts: move(c, +0.10)

# 3. cupola base ring (z 4.24..4.46, area ~4.55) -> centre 4.53 so it caps the joint on the deck
rims = E.find_comps(shell, lambda c: isz(c, 4.24, 4.46, 0.02) and 4.0 < c['area'] < 5.0)
print("CUPOLA_BASE_RIM", len(rims))
for c in rims: move(c, +0.18)

# 4. pressure relief valves (base / shank / hood), burst plugs -> 60 mm up onto the deck
prv_base = E.find_comps(shell, lambda c: isz(c, 4.39, 4.49, 0.015) and 0.08 < c['area'] < 0.16
                          and abs(dim(c)[0] - 0.20) < 0.03 and abs(dim(c)[2] - 0.10) < 0.02)
prv_shank = E.find_comps(shell, lambda c: isz(c, 4.49, 4.71, 0.015) and abs(dim(c)[0] - 0.11) < 0.02 and abs(dim(c)[2] - 0.22) < 0.02)
prv_hood = E.find_comps(shell, lambda c: isz(c, 4.70, 4.84, 0.015) and 0.235 < dim(c)[0] < 0.27 and 0.12 < dim(c)[2] < 0.16
                          and 0.85 < rmax(c) < 1.3)
plugs = E.find_comps(shell, lambda c: isz(c, 4.355, 4.445, 0.012) and 0.24 < dim(c)[0] < 0.30 and abs(dim(c)[2] - 0.09) < 0.01)
print("PRV base/shank/hood/plug", len(prv_base), len(prv_shank), len(prv_hood), len(plugs))
for c in prv_base + prv_shank + prv_hood + plugs: move(c, +0.06)

# 5. vent stack (pipe + base flange at (0.55,-0.35)) -> start on the deck (z 4.46)
vent = E.find_comps(shell, lambda c: abs(0.5*(bb(c)[0].x+bb(c)[1].x) - 0.55) < 0.12
                    and abs(0.5*(bb(c)[0].y+bb(c)[1].y) + 0.35) < 0.12
                    and bb(c)[0].z > 4.25 and bb(c)[1].z < 5.10)
print("VENT_STACK", len(vent))
for c in vent: move(c, +0.11)

# 6. plenum roof down 30 mm onto body (2.22) and posts (2.25)
roofs = E.find_comps(shell, lambda c: isz(c, 2.24, 2.34, 0.012) and 9 < c['area'] < 12 and dim(c)[0] > 2.5)
print("PLENUM_ROOF", len(roofs))
for c in roofs: move(c, -0.03)

# 7. plenum lift eye down onto the roof (roof top 2.31)
eyes = E.find_comps(shell, lambda c: 2.24 < bb(c)[0].z < 2.30 and 2.54 < bb(c)[1].z < 2.60
                       and bb(c)[0].y > 4.0 and bb(c)[1].y < 4.5 and dim(c)[0] < 0.08 and c['area'] > 0.1)
print("LIFT_EYE", len(eyes))
for c in eyes: move(c, -0.11)

G.export_glb(argv[1])
print("HABITAT_DOME_FIXED", argv[1])
