"""WP-M8 fix for drum_crate.glb (3-drum LOX skid).
Input : public/assets/drum_crate.glb   Output: out/drum_crate.glb
Fixes:
  P0 pallet deck floated 24 mm above the skid frame (rails 92 mm tall, deck underside 116 mm):
     rails raised to 120 mm so the deck lands 4 mm into them; rail_y / rail_c butt joints had
     coplanar end faces (4 welded non-manifold edges, z-fight) — lengthened 7 mm into rail_x.
  P0 drums Ø0.600 on 0.580 m centres interpenetrated 20 mm shell-to-shell, and the Ø0.646
     chime collars cut 43 mm into the neighbouring shells.  Shell radius 0.280, chime solid
     collar Ø0.570 + rolled beads Ø0.578 (2 mm gap between neighbours), drums still on 0.58 m
     centres so the manifold drops, valve bodies, necks, cleats and skid stay registered.
     Chime is now a solid skirt cup (embeds 2 mm into the deck) instead of an open ring the
     drum head floated inside.
  P1 strapping bands floated 3 mm off the shells (ty 0.303 -> 0.2785, 1.5 mm embed) and their
     buckles/tails sat in front of the band; buckle/tail repositioned to clamp the band.
  P0 gauge body floated 5 mm off the manifold header: added a socket neck into the header.
  P1 placard laminate floated/conformed poorly: rebuilt as an exact cylindrical patch
     (inner r 0.2775 cutting 0.7 mm into the 28-gon shell, outer 0.282), same 240x300 mm UV.
  P2 lift lugs sat coplanar on the deck top: sunk 2 mm into the deck.
  P1 top valve bonnets only touched the valve body face (coplanar): sunk 2 mm.
Run: PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
     .ultramath/smy28e0d8/m10/scripts/fix_drum_crate.py -- <in.glb> <out.glb>
"""
import sys, os, math, bpy, bmesh
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rfix
from rfix import (rbox, cyl, ball, torus, join, apply_mods, smooth_angle, place,
                  swap_into, clamp_deg, edit_world_verts, TILE, TAU)
from rsbkit import mesh_obj, uv_cube, link

inp, outp = rfix.args()
rfix.load(inp)

DR_R = 0.280
DR_X = 0.580
DR_Z0, DR_Z1 = 0.26, 1.50
HEAD = 0.10
SKID_X, SKID_Y = 0.93, 0.54
DECK_Z = 0.13
Z_HDR = 1.80

# ───────────────────────────── drums ─────────────────────────────
def uv_cyl(o, cx, cy=0.0, R=DR_R, u_m=2.5, v_m=2.5):
    if not o.data.uv_layers:
        nl = o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active = nl
    elif o.data.uv_layers.active is None:
        o.data.uv_layers.active = o.data.uv_layers[0]
    uvl = o.data.uv_layers.active
    for li in range(len(o.data.loops)):
        co = o.data.vertices[o.data.loops[li].vertex_index].co
        ang = math.atan2(co.y - cy, co.x - cx)
        uvl.data[li].uv = (ang * R / u_m, (co.z + 0.23) / v_m)

for i, (dx, dx_uv) in enumerate(((-DR_X, -0.58), (0.0, 0.0), (DR_X, 0.58))):
    body = cyl('shell', DR_R, DR_Z1 - DR_Z0, (dx, 0, (DR_Z0 + DR_Z1) / 2),
               verts=28, br=0.012)
    lo = ball('head_lo', DR_R, (dx, 0, DR_Z0), segs=26, rings=10,
              scale=(1, 1, HEAD / DR_R))
    hi = ball('head_hi', DR_R, (dx, 0, DR_Z1), segs=26, rings=10,
              scale=(1, 1, HEAD / DR_R))
    neck = cyl('neck', 0.062, 0.085, (dx, 0, DR_Z1 + HEAD - 0.010), verts=14, br=0.008)
    d = join([body, lo, hi, neck], 'drum_%d' % (i + 1))
    d.data.materials.clear(); d.data.materials.append(rfix.material('steel'))
    uv_cyl(d, dx_uv)
    swap_into(rfix.obj('drum_%d' % (i + 1)), d, 'steel', clean=True)

# ───────────────────────────── chimes (solid skirt cups) ─────────────────────────────
for i, dx in enumerate((-DR_X, 0.0, DR_X)):
    cup = cyl('collar', 0.285, 0.107, (dx, 0, 0.1815), verts=28, br=0.006)
    beads = [torus('bead', (dx, 0, z), (0, 0, 1), (1, 0, 0), 0.2845, 0.0045, None,
                   maj=28, mino=6) for z in (0.144, 0.222)]
    o = join(place([cup] + beads, 'drum_yellow', TILE['drum_yellow']), 'chime_%d' % (i + 1))
    swap_into(rfix.obj('chime_%d' % (i + 1)), o, 'drum_yellow', clean=True)

# ───────────────────────────── strapping bands ─────────────────────────────
def strap_band(name, z, ty, thick, half_h, cx, n=96):
    arc = TAU * ty / 2.0
    seg = 2 * (2 * cx) + 2 * arc
    bm = bmesh.new()
    rings = []
    for i in range(n):
        s = i / n * seg
        if s < 2 * cx:
            p, nr = Vector((-cx + s, -ty, 0)), Vector((0, -1, 0))
        elif s < 2 * cx + arc:
            a = -math.pi / 2 + (s - 2 * cx) / ty
            p, nr = Vector((cx + ty * math.cos(a), ty * math.sin(a), 0)), \
                Vector((math.cos(a), math.sin(a), 0))
        elif s < 4 * cx + arc:
            p, nr = Vector((cx - (s - 2 * cx - arc), ty, 0)), Vector((0, 1, 0))
        else:
            a = math.pi / 2 + (s - 4 * cx - arc) / ty
            p, nr = Vector((-cx + ty * math.cos(a), ty * math.sin(a), 0)), \
                Vector((math.cos(a), math.sin(a), 0))
        p.z = z
        rings.append([bm.verts.new(p + nr * tt + Vector((0, 0, dz)))
                      for tt, dz in ((0.0, -half_h), (0.0, half_h),
                                     (thick, half_h), (thick, -half_h))])
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    return mesh_obj(name, bm, shade=44)

TY = 0.2785
for tag, z, bx in (('lo', 0.78, 0.20), ('hi', 1.26, -0.16)):
    s = strap_band('strap_' + tag, z, TY, 0.008, 0.024, DR_X)
    buck = rbox('buckle', 0.095, 0.030, 0.066, (bx, 0.2975, z), bevel_r=0.008, segs=1)
    tail = rbox('tail', 0.050, 0.014, 0.085, (bx + 0.070, 0.2915, z - 0.020),
                bevel_r=0.004, segs=1, rot=(0, 0.28, 0))
    o = join([s, buck, tail], 'strap_' + tag)          # keeps s's 44-deg smooth modifier
    place([o], 'tap_iron', TILE['tap_iron'])
    swap_into(rfix.obj('strap_' + tag), o, 'tap_iron', clean=True)

# ───────────────────────────── placard (exact cylindrical laminate) ─────────────────────────────
def placard_patch(name, cx, R_in, R_out, z0, z1, arc, nseg):
    bm = bmesh.new()
    ts = [-arc / 2 + arc * i / nseg for i in range(nseg + 1)]
    cols = []
    for t in ts:
        so, co = math.sin(t), math.cos(t)
        cols.append([bm.verts.new((cx + R_out * so, R_out * co, z0)),
                     bm.verts.new((cx + R_out * so, R_out * co, z1)),
                     bm.verts.new((cx + R_in * so, R_in * co, z1)),
                     bm.verts.new((cx + R_in * so, R_in * co, z0))])
    for i in range(nseg):
        a, b = cols[i], cols[i + 1]
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bm.faces.new(cols[0][::-1])
    bm.faces.new(cols[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    return smooth_angle(o, 40)

W_M, H_M = 0.24, 0.30
Z0 = 1.02
ARC = W_M / 0.2775 + 0.02
p = placard_patch('placard', DR_X, 0.2775, 0.2820, Z0 - H_M / 2, Z0 + H_M / 2, ARC, 12)
p.data.materials.append(rfix.material('cryo_placard'))
uvl = p.data.uv_layers.new(name='UVMap')
p.data.uv_layers.active = uvl
for li in range(len(p.data.loops)):
    co = p.data.vertices[p.data.loops[li].vertex_index].co
    uvl.data[li].uv = (0.5 - (co.x - DR_X) / W_M, 0.5 + (co.z - Z0) / H_M)
swap_into(rfix.obj('placard'), p, 'cryo_placard', clean=True)

# ───────────────────────────── pallet (deck on 120 mm rails, no butt-joint coplanar) ─────────────────────────────
deck = rbox('deck', 2 * SKID_X - 0.02, 2 * SKID_Y - 0.02, 0.014, (0, 0, DECK_Z - 0.007),
            bevel_r=0.005, segs=1)
RAIL_H = 0.120
rails = [rbox('rail_x', 2 * SKID_X, 0.09, RAIL_H, (0, s * (SKID_Y - 0.045), RAIL_H / 2),
              bevel_r=0.010, segs=1) for s in (-1, 1)]
rails += [rbox('rail_y', 0.09, 0.914, RAIL_H, (s * (SKID_X - 0.045), 0, RAIL_H / 2),
               bevel_r=0.010, segs=1) for s in (-1, 1)]
rails.append(rbox('rail_c', 0.08, 0.914, RAIL_H, (0, 0, RAIL_H / 2), bevel_r=0.010, segs=1))
cleats = []
for dx in (-(DR_X + DR_R + 0.012), DR_X + DR_R + 0.012):
    for s in (-1, 1):
        cleats.append(rbox('cleat', 0.030, 0.070, 0.055, (dx, s * 0.24, DECK_Z + 0.020),
                           bevel_r=0.007, segs=1, rot=(0, 0, -s * 0.5)))
o = join(place([deck] + rails + cleats, 'gate_dark', TILE['gate_dark']), 'pallet')
swap_into(rfix.obj('pallet'), o, 'gate_dark', clean=True)

# ───────────────────────────── lugs: sink 2 mm into deck ─────────────────────────────
for nm in ('lug_1', 'lug_2', 'lug_3', 'lug_4'):
    n = edit_world_verts(rfix.obj(nm), lambda w: w - Vector((0, 0, 0.002)))
    assert n > 0

# ───────────────────────────── manifold: sink bonnets 2 mm into valve bodies ─────────────────────────────
hdr = cyl('header', 0.030, 1.30, (0.01, 0, Z_HDR), rot=(0, math.pi / 2, 0), verts=18, br=0.008)
parts = [hdr]
parts.append(cyl('cap', 0.040, 0.030, (0.665, 0, Z_HDR), rot=(0, math.pi / 2, 0),
                 verts=16, br=0.006))
for dx in (-DR_X, 0.0, DR_X):
    parts.append(cyl('drop', 0.020, 0.16, (dx, 0, Z_HDR - 0.075), verts=12, br=0.0))
    parts.append(rbox('vbody', 0.085, 0.085, 0.095, (dx, 0, DR_Z1 + HEAD + 0.045),
                      bevel_r=0.012, segs=2))
    parts.append(cyl('bonnet', 0.026, 0.045, (dx, 0, DR_Z1 + HEAD + 0.113), verts=10, br=0.0))
o = join(place(parts, 'tap_iron', TILE['tap_iron']), 'manifold')
swap_into(rfix.obj('manifold'), o, 'tap_iron')

# ───────────────────────────── gauge: socket neck into the header ─────────────────────────────
gbody = cyl('gauge_body', 0.050, 0.026, (-0.60, 0.048, Z_HDR), verts=18,
            rot=(math.pi / 2, 0, 0), br=0.005)
gneck = cyl('gauge_neck', 0.016, 0.030, (-0.60, 0.029, Z_HDR), verts=16,
            rot=(math.pi / 2, 0, 0), br=0.003)
o = join(place([gbody, gneck], 'tap_iron', TILE['tap_iron']), 'gauge_body')
swap_into(rfix.obj('gauge_body'), o, 'tap_iron', clean=True)

rfix.export_glb(outp)
print("DRUM_FIX_DONE")
