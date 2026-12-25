# WP-R10 habitat_dome: scripted residual-geometry fixes from the input candidate GLB.
#  - 24 window mullions shortened 10 mm at each end (coplanar with pane end faces)
#  - wall hatch assembly (15 welded components incl. frame, door, hinge, bolts) moved
#    12 mm off the drum cladding panels as one unit
#  - latitude ring (576p) moved down 32 mm: every facet clears the window head channel
#  - door header & sill shortened in x (2.5 mm shadow gap at each jamb): no shared
#    y/top/chamfer faces and no welded contact edges
#  - 19 'HAB-1' door-tag letters extended through the door surround (flush -> 11 mm relief)
#  - plenum door pull bar seated 10 mm into the door face, ends shortened inside the door
#  - 5 plenum louver slats pushed 40 mm into the plenum body face (floating 33 mm)
#  - 20 catwalk grating pads: inner corners trimmed to the angular sector boundary
#    (kills adjacent-pad coplanar deck overlaps); outer lip lifted 2 mm as a closed
#    shell (kills 20 non-manifold lip-deck edges)
#  - 8 walkway rail return tubes lowered 10 mm off the main rail crown (coplanar top faces)
# usage: blender --background --python fix_habitat_dome.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import editlib as E

argv = sys.argv[sys.argv.index("--") + 1:]
E.reset_import(argv[0])
shell = E.obj("habitat_shell")
me = shell.data
Mw = shell.matrix_world
CX, CY = 0.07225, 0.0

# ---------------- 1. window mullions (24) : shorten 10 mm each end ----------------
mull = E.comp_one(shell, lambda c: c['npoly']==12 and c['mats']=={'steel'}
                  and abs(c['mn'].z-2.7192)<2e-3 and abs(c['mx'].z-3.3508)<2e-3, "mullions", expect=24)
M3 = Mw.to_3x3()
for c in mull:
    best = None
    for pi in c['pids']:
        n = (M3 @ me.polygons[pi].normal).normalized()
        if best is None or abs(n.z) > abs(best.z):
            best = n.copy()
    S = best.normalized()
    pts = [Mw @ me.vertices[i].co for i in c['vids']]
    ctr = sum(pts, Vector((0,0,0))) / len(pts)
    f = 0.70/0.72
    def sh(w, S=S, ctr=ctr, f=f):
        v = w - ctr
        return ctr + v + S * ((v.dot(S)) * (f - 1.0))
    E.move_verts_world(shell, c['vids'], sh)

# ---------------- 2. wall hatch assembly (15 comps) : +12 mm along cladding normal ----------------
hatch = [c for c in E.components(shell)
         if c['mn'].x >= 3.49 and c['mx'].x <= 3.81 and c['mn'].y >= 0.51 and c['mx'].y <= 1.40
         and c['mn'].z >= 0.50 and c['mx'].z <= 1.40]
print("HATCH_COMPS", len(hatch), [c['cid'] if 'cid' in c else c['npoly'] for c in hatch][:20])
assert len(hatch) == 15, len(hatch)
N = Vector((0.9659258262890683, 0.25881904510252074, 0.0))
for c in hatch:
    E.move_verts_world(shell, c['vids'], lambda w: w + N * 0.012)

# ---------------- 3. latitude ring (#412) : down 32 mm ----------------
ring = E.comp_one(shell, lambda c: c['npoly']==576 and c['mats']=={'dust_mars','steel'}
                  and abs(c['mn'].z-3.305)<2e-3 and abs(c['mx'].z-3.395)<2e-3, "latitude_ring", expect=1)
for c in ring:
    E.move_verts_world(shell, c['vids'], lambda w: Vector((w.x, w.y, w.z - 0.032)))

# ---------------- 4. door header & sill : butt with 2.5 mm gap at each jamb ----------------
frame = E.comp_one(shell, lambda c: c['npoly']==44 and
                   ((abs(c['mn'].z-2.28)<2e-3 and abs(c['mx'].z-2.4)<2e-3) or
                    (abs(c['mn'].z-0.2)<2e-3 and abs(c['mx'].z-0.32)<2e-3))
                   and abs(c['mn'].x+0.8278)<2e-3 and abs(c['mx'].x-0.9722)<2e-3, "door_head_sill", expect=2)
for c in frame:
    xc = 0.5*(c['mn'].x + c['mx'].x)
    fac = (1.62 - 0.005) / 1.80
    E.move_verts_world(shell, c['vids'], lambda w, xc=xc, fac=fac: Vector((xc + (w.x-xc)*fac, w.y, w.z)))

# ---------------- 5. HAB-1 door-tag letters (19) : extend through surround ----------------
tag = E.comp_one(shell, lambda c: c['npoly']==12 and c['mats']=={'light_amber'}
                 and abs(c['mn'].y+4.655)<1.5e-3 and abs(c['mx'].y+4.645)<1.5e-3
                 and c['mn'].z > 2.4, "door_tag", expect=19)
def tag_map(w):
    y = -4.666 if w.y < -4.650 else -4.640
    return Vector((w.x, y, w.z))
for c in tag:
    E.move_verts_world(shell, c['vids'], tag_map)

# ---------------- 6. plenum door pull bar (#151) : seat into door, shorten ends ----------------
bar = E.comp_one(shell, lambda c: c['npoly']==28 and c['mats']=={'alu_bright','worn_metal'}
                 and abs(c['mn'].x+1.3698)<2e-3 and abs(c['mn'].y-4.2)<2e-3, "plenum_door_bar", expect=1)
for c in bar:
    def seat(w):
        return Vector((w.x + 0.038, 4.5 + (w.y - 4.5)*(0.56/0.60), w.z))
    E.move_verts_world(shell, c['vids'], seat)

# ---------------- 7. plenum louver slats (5) : -40 mm into plenum body ----------------
slats = E.comp_one(shell, lambda c: c['npoly']==12 and 'dark_panel' in c['mats']
                   and abs(c['mn'].x-1.405)<2e-3 and abs(c['mx'].x-1.4595)<2e-3
                   and (c['mx'].y-c['mn'].y) > 1.0, "louver_slats", expect=5)
for c in slats:
    E.move_verts_world(shell, c['vids'], lambda w: Vector((w.x - 0.040, w.y, w.z)))

# ---------------- 8. walkway rail return tubes (8) : lower 10 mm ----------------
rets = E.comp_one(shell, lambda c: c['npoly']==20 and c['mats']=={'alu_bright','dust_mars'}
                  and (abs((c['mx'].z-c['mn'].z)-0.0484)<2e-3 or abs((c['mx'].z-c['mn'].z)-0.0382)<2e-3),
                  "walk_returns", expect=8)
for c in rets:
    E.move_verts_world(shell, c['vids'], lambda w: Vector((w.x, w.y, w.z - 0.010)))

# ---------------- 9. catwalk grating pads (20) ----------------
pads = E.comp_one(shell, lambda c: c['npoly']==24 and 'floor_grate' in c['mats']
                  and abs(c['mn'].z-1.445)<2e-3 and abs(c['mx'].z-1.62)<2e-3, "walk_pads", expect=20)
mats_slot = [s.material.name if s.material else None for s in shell.material_slots]

def wrap_pi(a):
    while a > math.pi: a -= 2*math.pi
    while a < -math.pi: a += 2*math.pi
    return a

pinfo = []
for c in pads:
    corner_set = []
    for pi in c['pids']:
        vs = [Mw @ me.vertices[i].co for i in me.polygons[pi].vertices]
        if all(abs(v.z - 1.5) < 1e-4 for v in vs) and me.polygons[pi].area > 0.3:
            for v in vs:
                if not any((v - q).length < 1e-4 for q in corner_set):
                    corner_set.append(v)
    assert len(corner_set) == 4, len(corner_set)
    mx_ = sum(v.x for v in corner_set)/4; my_ = sum(v.y for v in corner_set)/4
    ang = math.atan2(my_ - CY, mx_ - CX)
    pinfo.append(dict(c=c, ang=ang, corners=corner_set))
pinfo.sort(key=lambda d: d['ang'] % (2*math.pi))
nP = len(pinfo)
for i, d in enumerate(pinfo):
    nxt = pinfo[(i+1) % nP]; prv = pinfo[(i-1) % nP]
    dnext = (nxt['ang'] - d['ang']) % (2*math.pi)
    dprev = (d['ang'] - prv['ang']) % (2*math.pi)
    lim_next = (dnext/2 - 0.001/3.892) if dnext < math.radians(20) else None
    lim_prev = (dprev/2 - 0.001/3.892) if dprev < math.radians(20) else None
    c = d['c']; ang0 = d['ang']; moved = [0]
    def trim(w, ang0=ang0, lim_next=lim_next, lim_prev=lim_prev, moved=moved):
        if w.z > 1.51:
            return w
        dx, dy = w.x - CX, w.y - CY
        r = math.hypot(dx, dy)
        if r > 4.0:
            return w
        beta = math.atan2(dy, dx)
        delta = wrap_pi(beta - ang0)
        newd = delta
        if delta > 0 and lim_next is not None and delta > lim_next:
            newd = lim_next
        if delta < 0 and lim_prev is not None and delta < -lim_prev:
            newd = -lim_prev
        if newd != delta:
            moved[0] += 1
            na = ang0 + newd
            return Vector((CX + r*math.cos(na), CY + r*math.sin(na), w.z))
        return w
    E.move_verts_world(shell, c['vids'], trim)
    d['trimmed'] = moved[0]
    # lip = steel + dust_mars polys (12), slab = floor_grate polys (12)
    lip_pids = []; slab_pids = []
    for pi in c['pids']:
        mn_ = mats_slot[me.polygons[pi].material_index]
        (lip_pids if mn_ != 'floor_grate' else slab_pids).append(pi)
    assert len(lip_pids) == 12 and len(slab_pids) == 12, (len(lip_pids), len(slab_pids))
    lip_vids = set(); slab_verts = set()
    for pi in lip_pids: lip_vids.update(me.polygons[pi].vertices)
    for pi in slab_pids: slab_verts.update(me.polygons[pi].vertices)
    assert not (lip_vids & slab_verts), ("lip/slab shared verts", c['mn'])
    E.move_verts_world(shell, lip_vids, lambda w: Vector((w.x, w.y, w.z + 0.002)))
print("PAD_TRIMFIX", [d['trimmed'] for d in pinfo])

print("HABITAT_DOME_FIXED", argv[1])
E.export_glb(argv[1])
