# Probe: reproduce m15 glbtool Part.add / recalc_face_normals winding sign on the two part
# families that ended up inverted (gate flutes/claws, spaceport_gate chan_brk1 bolts).
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'smy28e0d8', 'm15', 'scripts'))
from mathutils import Matrix
import glbtool as G

def sgn_vol(bm):
    vol = 0.0
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
    return vol

def rotz(a):
    return Matrix.Rotation(a, 4, 'Z')

# 1) spaceport_gate chan_brk bolts: part_cyl(segs=6, axis='X', bevel=0.006) at x = sgn*(face-0.085)
#    INNER faces per tier from build_spaceport_gate.py
INNER = (6.65, 6.76, 6.87, 6.98)
print('--- chan_brk hex bolts (sgn, tier, center_x -> volume) ---')
for sgn in (-1, 1):
    for ci, face in enumerate(INNER):
        zb = 0.78 + (ci + 1) * 2.35 - 2.35 + 0.9  # arbitrary matching height; sign of volume independent of z
        p = G.Part()
        p.add(G.part_cyl(0.030, 0.035, (sgn * (face - 0.085), 0.16, zb), segs=6, axis='X', bevel=0.006))
        v = sgn_vol(p.bm)
        print('  sgn=%+d tier=%d cx=%+.4f vol=%+.8f %s' % (sgn, ci, sgn * (face - 0.085), v, 'INVERTED' if v < 0 else 'ok'))
        p.bm.free()

# 2) gate flutes: part_box((0.055,0.05,5.30),(cx+0.185 cos a, 0.185 sin a, 3.15), bevel=0.010, rot=rotz(a))
print('--- gate flutes (post, k, angle -> volume) ---')
for cx in (-4.0, 4.0):
    for k in range(8):
        a = math.tau * k / 8.0
        px, py = cx + 0.185 * math.cos(a), 0.185 * math.sin(a)
        p = G.Part()
        p.add(G.part_box((0.055, 0.05, 5.30), (px, py, 3.15), bevel=0.010, rot=rotz(a)))
        v = sgn_vol(p.bm)
        print('  cx=%+.1f k=%d a=%5.1fdeg vol=%+.8f %s' % (cx, k, math.degrees(a), v, 'INVERTED' if v < 0 else 'ok'))
        p.bm.free()

# 3) gate claw arms: part_box((0.05,0.05,0.40),..., rot=M) M = T(cx,0,0) @ rotz(a) @ T(0.3225,0,6.845) @ Ry(0.18)
print('--- gate claw arms (post, k -> volume) ---')
for cx in (-4.0, 4.0):
    for k in range(4):
        a = math.tau * (k * 0.25 + 0.125)
        M = Matrix.Translation((cx, 0, 0)) @ rotz(a) @ Matrix.Translation((0.3225, 0, 6.845)) @ Matrix.Rotation(0.18, 4, 'Y')
        p = G.Part()
        p.add(G.part_box((0.05, 0.05, 0.40), (0, 0, 0), bevel=0.010, rot=M))
        v = sgn_vol(p.bm)
        print('  cx=%+.1f k=%d a=%5.1fdeg vol=%+.8f %s' % (cx, k, math.degrees(a), v, 'INVERTED' if v < 0 else 'ok'))
        p.bm.free()
