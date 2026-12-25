# WP-R10 greenhouse: scripted residual-geometry fixes from the input candidate GLB.
#  - 14 walkway pads raised 10 mm above the plinth (flush 2 mm -> z-fight)
#  - 12 knee-wall cap seams raised 10 mm and inset 10 mm inside each knee wall panel
#  - door leaf + door light recessed 9.1 mm; door head inset so its faces clear the
#    jambs and the gable eave plane
#  - 2 corner pilasters pushed 13 mm proud of the low side walls
#  - 2 gutter pipes shortened 20 mm at each end (end caps were coplanar with gutter caps)
#  - 50 vault glass strips trimmed 8.5 mm at both chord ends (remove 15 mm overlap extensions)
#  - 2 gable arc-curb sweeps: reverse the 8 end-cap triangles (inconsistent edges -> 0)
#    and move 20 mm outward clear of the gable eave/mullion/vent faces
#  - 8 bed rails lowered 40 mm into the bed bevel (floating 24 mm -> buried)
#  - 35 'AG BAY 03' letter segments placed on a new dark_panel sign rail embedded in the
#    knee post, extended through the rail (floating 22-65 mm -> attached; no coplanar)
#  - 3 gable backing panels moved +31 mm into the low side walls (floating), middle panel
#    shortened 10 mm at its end to clear the wall joint face
#  - 8 rack rails shortened 5 mm at each end to butt exactly on the rack post faces
# usage: blender --background --python fix_greenhouse.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import editlib as E

argv = sys.argv[sys.argv.index("--") + 1:]
E.reset_import(argv[0])
body = E.obj("greenhouse_body")
glass = E.obj("greenhouse_glass")

# ---------------- 1. walkway pads (14) : top +10 mm ----------------
pads = E.comp_one(body, lambda c: c['npoly']==12 and abs(c['mn'].z-0.4182)<2e-3 and abs(c['mx'].z-0.4422)<2e-3
                  and 0.15 < c['mx'].x-c['mn'].x < 0.22, "pads", expect=14)
for c in pads:
    E.move_verts_world(body, c['vids'], lambda w: Vector((w.x, w.y, w.z + (0.010 if w.z > 0.4302 else 0.0))))

# ---------------- 2. knee-wall cap seams (12) : +10 mm, inset 10 mm in x ----------------
walls = [c for c in E.components(body) if c['npoly']==12 and abs(c['mn'].z-0.1902)<2e-3
         and abs(c['mx'].z-0.6902)<2e-3 and abs((c['mx'].x-c['mn'].x)-1.34)<0.01
         and abs(c['mx'].y-c['mn'].y-0.075)<0.01]
print("knee_walls", len(walls))
assert len(walls) == 12
caps = E.comp_one(body, lambda c: c['npoly']==12 and abs(c['mn'].z-0.6352)<2e-3 and abs(c['mx'].z-0.6902)<2e-3
                  and 0.09 < c['mx'].y-c['mn'].y < 0.11, "caps", expect=12)
for c in caps:
    # match wall with same y side and max x overlap
    best = None; bestov = -1
    for wl in walls:
        if (wl['mn'].y < 0) != (c['mn'].y < 0):
            continue
        ov = min(wl['mx'].x, c['mx'].x) - max(wl['mn'].x, c['mn'].x)
        if ov > bestov:
            bestov = ov; best = wl
    assert best is not None and bestov > 1.2, (bestov,)
    x0o, x1o = c['mn'].x, c['mx'].x
    x0n, x1n = best['mn'].x + 0.010, best['mx'].x - 0.010
    def remap(w, x0o=x0o, x1o=x1o, x0n=x0n, x1n=x1n):
        x = x0n + (w.x - x0o) * (x1n - x0n) / (x1o - x0o)
        return Vector((x, w.y, w.z + 0.010))
    E.move_verts_world(body, c['vids'], remap)

# ---------------- 3. door leaf + door light recess 9.1 mm / head inset ----------------
leaf = E.comp_one(body, lambda c: c['npoly']==12 and 'hull_white' in c['mats'] and 7.5 < c['area'] < 8.5,
                  "door_leaf", expect=1)
for c in leaf:
    E.move_verts_world(body, c['vids'], lambda w: Vector((w.x - 0.0091, w.y, w.z)))
dlight = E.comp_one(glass, lambda c: c['npoly']==12 and (c['mx'].x-c['mn'].x) < 0.12
                    and 2.8 < c['area'] < 3.2 and c['mn'].x > 3.0, "door_light", expect=1)
for c in dlight:
    E.move_verts_world(glass, c['vids'], lambda w: Vector((w.x - 0.0091, w.y, w.z)))
head = E.comp_one(body, lambda c: c['npoly']==12 and 'steel' in c['mats'] and 'dust_mars' in c['mats']
                  and abs(c['mn'].x-3.7034)<2e-3 and abs(c['mx'].z-2.2802)<2e-3, "door_head", expect=1)
for c in head:
    x0o, x1o = 3.7034, 3.8634
    x0n, x1n = 3.7084, 3.8484
    yc, sy = 0.1514, 1.94/1.96
    def remap(w):
        x = x0n + (w.x - x0o) * (x1n - x0n) / (x1o - x0o)
        return Vector((x, yc + (w.y-yc)*sy, w.z))
    E.move_verts_world(body, c['vids'], remap)

# ---------------- 4. pilasters (2) : +13 mm proud in x ----------------
pil = E.comp_one(body, lambda c: c['npoly']==12 and abs(c['mn'].x-3.7259)<2e-3 and abs(c['mx'].x-3.8009)<2e-3
                 and abs(c['mn'].z-0.3602)<2e-3, "pilasters", expect=2)
for c in pil:
    E.move_verts_world(body, c['vids'], lambda w: Vector((w.x + 0.013, w.y, w.z)))

# ---------------- 5. gutter pipes (2) : shorten 20 mm each end ----------------
pipes = E.comp_one(body, lambda c: c['npoly']==36 and 'steel' in c['mats'] and abs(c['mn'].z-1.0317)<2e-3
                   and c['mx'].x-c['mn'].x > 8.0, "gutter_pipes", expect=2)
for c in pipes:
    def short(w):
        x = w.x
        if x < -4.70: x += 0.020
        elif x > 3.83: x -= 0.020
        return Vector((x, w.y, w.z))
    E.move_verts_world(body, c['vids'], short)

# ---------------- 6. vault glass strips (50) : trim chord ends 8.5 mm ----------------
strips = E.comp_one(glass, lambda c: c['npoly']==12 and (c['mx'].x-c['mn'].x) > 1.0
                    and math.hypot(c['mx'].y-c['mn'].y, c['mx'].z-c['mn'].z) > 1.2, "glass_strips", expect=50)
for c in strips:
    m = glass.data; Mw_ = glass.matrix_world
    pts = [Mw_ @ m.vertices[i].co for i in c['vids']]
    ys = [p.y for p in pts]; zs = [p.z for p in pts]
    my = sum(ys)/len(ys); mz = sum(zs)/len(zs)
    syy = sum((p.y-my)**2 for p in pts); szz = sum((p.z-mz)**2 for p in pts)
    syz = sum((p.y-my)*(p.z-mz) for p in pts)
    theta = 0.5*math.atan2(2*syz, syy-szz)
    uy, uz = math.cos(theta), math.sin(theta)
    proj = [(p.y-my)*uy + (p.z-mz)*uz for p in pts]
    mid = 0.5*(min(proj)+max(proj))
    def trim(w, uy=uy, uz=uz, mid=mid, my=my, mz=mz):
        pr = (w.y-my)*uy + (w.z-mz)*uz
        d = 0.0085 if pr < mid else -0.0085
        return Vector((w.x, w.y + d*uy, w.z + d*uz))
    E.move_verts_world(glass, c['vids'], trim)

# ---------------- 7. gable arc curbs : flip end caps + 10 mm outward ----------------
curbs = E.comp_one(body, lambda c: c['npoly']==116 and c['mats']=={'alu_bright'}
                   and abs((c['mx'].x-c['mn'].x)-0.1)<2e-3, "curbs", expect=2)
me = body.data; Mw = body.matrix_world
flip_pis = []
for c in curbs:
    dx = -0.020 if c['mn'].x < 0 else 0.020
    E.move_verts_world(body, c['vids'], lambda w, dx=dx: Vector((w.x + dx, w.y, w.z)))
    for pi in c['pids']:
        ctr = Mw @ me.polygons[pi].center
        if ctr.y < -3.0 or ctr.y > 3.3:
            flip_pis.append(pi)
print("CURB_CAP_POLYS", len(flip_pis))
assert len(flip_pis) == 8
for pi in flip_pis:
    me.polygons[pi].flip()
me.update()

# ---------------- 8. bed rails (8) : lower 40 mm into the bed bevel ----------------
rails = E.comp_one(body, lambda c: c['npoly']==28 and 'alu_bright' in c['mats']
                   and abs((c['mx'].x-c['mn'].x)-7.2)<0.02 and abs((c['mx'].z-c['mn'].z)-0.052)<2e-3,
                   "bed_rails", expect=8)
for c in rails:
    E.move_verts_world(body, c['vids'], lambda w: Vector((w.x, w.y, w.z - 0.040)))

# ---------------- 9. 'AG BAY 03' letters (35) : onto sign rail ----------------
letters = E.comp_one(body, lambda c: c['npoly']==12 and 'dust_mars' in c['mats'] and 'worn_metal' in c['mats']
                     and abs(c['mn'].y + 3.8441)<1.5e-3 and abs(c['mx'].y + 3.8331)<1.5e-3, "letters", expect=35)
def letter_map(w):
    y = -3.8806 if w.y < -3.838 else -3.8386
    z = w.z - 0.0727
    return Vector((w.x, y, z))
for c in letters:
    E.move_verts_world(body, c['vids'], letter_map)

# ---------------- 10. gable backing panels (3) : +31 mm into low side walls ----------------
backs = E.comp_one(body, lambda c: c['npoly']==12 and 'hull_white' in c['mats']
                   and c['mn'].x > 3.60 and abs(c['mx'].x - 3.6834)<2e-3, "gable_backing", expect=3)
backs_sorted = sorted(backs, key=lambda c: c['mn'].y)
for bi, c in enumerate(backs_sorted):
    if bi == 1:
        # middle panel end face coincides with wall joint at y=0.1514 -> trim 10 mm
        def mv(w):
            x = w.x + 0.031
            y = w.y - 0.010 if w.y > 0.10 else w.y
            return Vector((x, y, w.z))
        E.move_verts_world(body, c['vids'], mv)
    else:
        E.move_verts_world(body, c['vids'], lambda w: Vector((w.x + 0.031, w.y, w.z)))

# ---------------- 11. rack rails (8) : shorten 5 mm each end to butt on posts ----------------
rrails = E.comp_one(body, lambda c: c['npoly']==12 and abs((c['mx'].x-c['mn'].x)-0.80)<0.005
                    and abs((c['mx'].y-c['mn'].y)-0.05)<2e-3 and abs((c['mx'].z-c['mn'].z)-0.05)<2e-3,
                    "rack_rails", expect=8)
for c in rrails:
    xc = 0.5*(c['mn'].x + c['mx'].x)
    fac = 0.795/0.80
    E.move_verts_world(body, c['vids'], lambda w, xc=xc, fac=fac: Vector((xc + (w.x-xc)*fac, w.y, w.z)))

# ---------------- 12. sign rail + 2 door-bar standoff brackets (new boxes) ----------------
bar = E.comp_one(body, lambda c: c['npoly']==36 and abs(c['mn'].x-3.8754)<2e-3 and abs(c['mn'].z-1.0922)<2e-3,
                 "door_bar", expect=1)
me = body.data
old_npoly = len(me.polygons)
mats = [s.material.name if s.material else None for s in body.material_slots]
mi_dark = mats.index('dark_panel')
mi_steel = mats.index('steel')
Minv = body.matrix_world.inverted()
NEW_BOXES = [
    # (x0,x1, y0,y1, z0,z1, material index, label)
    (-2.005, -0.605, -3.8686, -3.8486, 0.465, 0.710, mi_dark, 'sign_rail'),
    (3.8468, 3.9090, -0.2700, -0.2300, 1.1002, 1.1402, mi_steel, 'bar_bracket0'),
    (3.8468, 3.9090,  0.5300,  0.5700, 1.1002, 1.1402, mi_steel, 'bar_bracket1'),
]
faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
bm = bmesh.new(); bm.from_mesh(me)
uvl = bm.loops.layers.uv.verify()
new_pis = []
for (x0, x1, y0, y1, z0, z1, mi, label) in NEW_BOXES:
    corners = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    bvs = [bm.verts.new(Minv @ Vector(p)) for p in corners]
    for f in faces:
        face = bm.faces.new([bvs[i] for i in f])
        face.material_index = mi
        face.smooth = False
        a, b, c = (Vector(corners[f[0]]), Vector(corners[f[1]]), Vector(corners[f[2]]))
        nrm = (b-a).cross(c-a).normalized()
        ax = max(range(3), key=lambda k: abs(nrm[k]))
        for lp, vi in zip(face.loops, f):
            p = Vector(corners[vi])
            if ax == 0: uv = (p.y*0.5+0.5, p.z*0.5+0.5)
            elif ax == 1: uv = (p.x*0.5+0.5, p.z*0.5+0.5)
            else: uv = (p.x*0.5+0.5, p.y*0.5+0.5)
            lp[uvl].uv = uv
    new_pis.append((label, len(me.polygons), 6))
bm.to_mesh(me); bm.free(); me.update()
rail_pis = list(range(old_npoly, len(me.polygons)))
print("NEW_BOX_POLYS", len(rail_pis), "total polys", len(me.polygons))
assert len(rail_pis) == 18

# ---------------- 13. fix custom split normals on flipped caps + new rail ----------------
me = body.data
arr = E.read_corner_normals(me)
for pi in flip_pis + rail_pis:
    p = me.polygons[pi]
    n = tuple(p.normal)
    for li in p.loop_indices:
        arr[li] = n
E.set_custom_normals(me, arr)
me.update()

print("GREENHOUSE_FIXED", argv[1])
E.export_glb(argv[1])
