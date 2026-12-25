"""WP-R3 sol_tower geometry cleanup (Round 6b, m3).

Headless Blender build from .scratch/latest/sol_tower.glb -> out/sol_tower.glb.
All ops mirror scripts/fixops.py (pure-numpy verification model).
Run:  PYTHONHASHSEED=0 blender --background --python scripts/build_sol_tower.py
Env:  RSB_IN (input glb), RSB_OUT (output glb)
"""
import os, sys, math
import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
INP = os.environ.get('RSB_IN') or os.path.join(REPO, '.scratch', 'latest', 'sol_tower.glb')
OUT = os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out', 'sol_tower.glb')
OUT = os.path.abspath(OUT)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INP)

OBJS = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}

def world_bm(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm

def finish_bm(o, bm):
    bm.transform(o.matrix_world.inverted())
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

def components(bm):
    """Connected face components via shared vertices, with world bbox/area."""
    bm.faces.ensure_lookup_table()
    seen = set()
    comps = []
    for f in bm.faces:
        if f.index in seen:
            continue
        comp = [f]; seen.add(f.index)
        i = 0
        while i < len(comp):
            g = comp[i]; i += 1
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); comp.append(h)
        # note: adjacent seam vertices are shared by index after weld below? we call after remove_doubles-free
        vs = set()
        for g in comp:
            for v in g.verts: vs.add(v)
        ps = [v.co for v in vs]
        mn = [min(p[k] for p in ps) for k in range(3)]
        mx = [max(p[k] for p in ps) for k in range(3)]
        area = sum(g.calc_area() for g in comp)
        comps.append(dict(faces=comp, verts=list(vs), mn=mn, mx=mx,
                          sz=[mx[k]-mn[k] for k in range(3)], area=area, tris=len(comp)))
    return comps

def weld_exact(bm):
    """Merge vertices with exactly equal positions (seam duplicates) so components match GLB topology."""
    # group by exact coordinate tuple
    groups = {}
    for v in bm.verts:
        key = (v.co.x, v.co.y, v.co.z)
        groups.setdefault(key, []).append(v)
    # use bmesh remove_doubles with distance 0 is not exact; merge manually via target mapping
    # (glTF duplicate positions are bit-identical)
    for vs in groups.values():
        if len(vs) > 1:
            keep = vs[0]
            for v in vs[1:]:
                if v.is_valid:
                    bmesh.ops.weld_verts(bm, targetmap={v: keep})
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    for i, f in enumerate(bm.faces):
        f.index = i
    for i, v in enumerate(bm.verts):
        v.index = i

def classify(bm):
    """Build components matching sim.obj_comps (exact-position welded)."""
    weld_exact(bm)
    return components(bm)

def get_comps(name):
    o = OBJS[name]
    bm = world_bm(o)
    comps = classify(bm)
    return o, bm, comps

def op(name, pred, fn, count=None, label=''):
    o, bm, comps = get_comps(name)
    sel = [c for c in comps if pred(c)]
    if count is not None and len(sel) != count:
        raise AssertionError('%s: %s matched %d expected %d' % (label, name, len(sel), count))
    for c in sel:
        fn(c)
    finish_bm(o, bm)
    print('OP %-42s %s: %d comps' % (label or name, name, len(sel)))
    return len(sel)

def delete_comps(name, pred, count=None, label=''):
    o, bm, comps = get_comps(name)
    sel = [c for c in comps if pred(c)]
    if count is not None and len(sel) != count:
        raise AssertionError('%s: %s matched %d expected %d' % (label, name, len(sel), count))
    for c in sel:
        bmesh.ops.delete(bm, geom=list(c['faces']), context='FACES')
    # drop loose verts
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    finish_bm(o, bm)
    print('OP %-42s %s: %d comps (DELETED)' % (label or name, name, len(sel)))

# ---- coordinate helpers on a component (world coords; bm already world) ----
def verts_at(c, axis, val, eps=1e-6):
    return [v for v in c['verts'] if abs(v.co[axis] - val) < eps]

def scale_xy_out(c, dx, dy):
    cx = (c['mn'][0] + c['mx'][0]) * 0.5; cy = (c['mn'][1] + c['mx'][1]) * 0.5
    kx = 1.0 + 2 * dx / c['sz'][0]; ky = 1.0 + 2 * dy / c['sz'][1]
    for v in c['verts']:
        v.co.x = cx + (v.co.x - cx) * kx
        v.co.y = cy + (v.co.y - cy) * ky

def scale_xy_k(c, k):
    cx = (c['mn'][0] + c['mx'][0]) * 0.5; cy = (c['mn'][1] + c['mx'][1]) * 0.5
    for v in c['verts']:
        v.co.x = cx + (v.co.x - cx) * k
        v.co.y = cy + (v.co.y - cy) * k

def translate(c, dx, dy, dz):
    for v in c['verts']:
        v.co.x += dx; v.co.y += dy; v.co.z += dz

def cy_of(c): return (c['mn'][1] + c['mx'][1]) * 0.5

# ====================== OP 1 ======================
def pred_collar(c):
    return c['tris'] == 28 and 0.9 < c['sz'][0] < 1.05 and 0.9 < c['sz'][1] < 1.05 and 0.7 < c['sz'][2] < 0.85
def fn_collar(c):
    cx = (c['mn'][0] + c['mx'][0]) * 0.5; cy = (c['mn'][1] + c['mx'][1]) * 0.5
    kx = 1.0 + 2 * 0.050 / c['sz'][0]; ky = 1.0 + 2 * 0.050 / c['sz'][1]
    for v in c['verts']:
        v.co.x = cx + (v.co.x - cx) * kx
        v.co.y = cy + (v.co.y - cy) * ky
op('tower_fixed_weld', pred_collar, fn_collar, 84, 'collar XY +0.050')

# ---- OP 2/3 alloy strips ----
def pred_strip_x(c):
    return c['tris'] == 12 and c['sz'][2] > 100 and 0.08 < c['sz'][0] < 0.15 and 0.4 < c['sz'][1] < 0.5
def fn_strip_minus(c):
    for v in verts_at(c, 0, c['mn'][0]): v.co.x = -6.190
def fn_strip_plus(c):
    for v in verts_at(c, 0, c['mx'][0]): v.co.x = 2.335
op('tower_fixed_alloy', lambda c: pred_strip_x(c) and c['mx'][0] < 0, fn_strip_minus, 2, 'strip -X outer -> -6.190')
op('tower_fixed_alloy', lambda c: pred_strip_x(c) and c['mn'][0] > 0, fn_strip_plus, 2, 'strip +X outer -> 2.335')

# ---- OP 4 deck plates ----
def pred_deck(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 8.22) < 0.03 and abs(c['sz'][1] - 8.5) < 0.03 and c['sz'][2] < 0.2
def fn_deck(c):
    mnx, mxx = c['mn'][0], c['mx'][0]; mny, mxy = c['mn'][1], c['mx'][1]
    for v in c['verts']:
        v.co.x = -5.92 + (v.co.x - mnx) / (mxx - mnx) * (2.04 + 5.92)
        v.co.y = -4.09 + (v.co.y - mny) / (mxy - mny) * 8.18
        v.co.z -= 0.038
op('tower_fixed_alloy', pred_deck, fn_deck, 11, 'deck shrink + z-0.038')

# ---- OP 5 pucks ----
def pred_puck(c):
    return c['tris'] == 36 and 0.65 < max(c['sz']) < 0.75
def fn_puck(c):
    ax = 0 if c['sz'][0] <= c['sz'][1] and c['sz'][0] <= c['sz'][2] else (1 if c['sz'][1] <= c['sz'][2] else 2)
    hi = c['mx'][ax]
    target = None
    if ax == 0:
        if abs(hi - (-5.297)) < 0.002: target = -5.256
        elif abs(hi - 2.003) < 0.002: target = 2.044
    elif ax == 1:
        if abs(hi - 4.047) < 0.002: target = 4.088
    if target is not None:
        for v in verts_at(c, ax, hi): v.co[ax] = target
op('tower_fixed_weld', pred_puck, fn_puck, 160, 'puck caps extend')

# ---- OP 6 winch wire collar ----
def pred_hoist_wire(c):
    return c['tris'] == 28 and abs(c['sz'][0] - 1.959) < 0.02 and abs(c['sz'][1] - 2.828) < 0.02 and abs(c['sz'][2] - 1.186) < 0.02
def fn_hoist_wire(c):
    scale_xy_out(c, 0.10, 0.10)
    xmin = min(v.co.x for v in c['verts'])
    for v in c['verts']:
        if abs(v.co.x - xmin) < 1e-6:
            v.co.x = -7.52
op('tower_fixed_wire', pred_hoist_wire, fn_hoist_wire, 1, 'winch wire collar XY +0.10, -X -7.52')

# ---- OP 7 hoist top plate ----
def pred_hoist_plate(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 2.09) < 0.03 and abs(c['sz'][1] - 2.965) < 0.03 and abs(c['mx'][2] - 28.302) < 0.01
op('tower_fixed_bare', pred_hoist_plate, lambda c: translate(c, 0, 0, -0.06), 1, 'hoist top plate z-0.06')

# ---- OP 8 delete alloy liners ----
def pred_liner(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.055) < 0.01 and 5.5 < c['sz'][1] < 5.8 and 6.4 < c['sz'][2] < 6.7
delete_comps('tower_fixed_alloy', pred_liner, 40, 'hidden alloy stair liners')

# ---- OP 9 treads ----
def pred_tread(c):
    return c['tris'] == 12 and 1.1 < c['sz'][0] < 1.25 and 0.3 < c['sz'][1] < 0.45 and c['sz'][2] < 0.1
def fn_tread(c):
    zc = (c['mn'][2] + c['mx'][2]) * 0.5
    k = int(round((zc - 11.215) / 6.55)); k = max(0, min(9, k))
    xl = -5.50 if (k % 2 == 0) else -5.432
    xr = -4.37
    mnx, mxx = c['mn'][0], c['mx'][0]
    for v in c['verts']:
        v.co.x = xl + (v.co.x - mnx) / (mxx - mnx) * (xr - xl)
op('tower_fixed_alloy', pred_tread, fn_tread, 280, 'treads x-span')

# ---- OP 10 arm-root safety caps ----
def pred_armcap(c):
    return c['tris'] == 52 and 76.5 < c['mn'][2] < 82.0
op('tower_fixed_safety', pred_armcap, lambda c: scale_xy_k(c, 1.045), 4, 'arm-root safety caps k=1.045')

# ---- OP 11 arm-root alloy blocks ----
def pred_arm_block(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 1.584) < 0.02 and abs(c['sz'][1] - 1.38) < 0.02
def fn_arm_block(c):
    if c['mx'][1] > 0:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = 5.60
    else:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = -5.60
op('tower_fixed_alloy', pred_arm_block, fn_arm_block, 6, 'arm-root alloy blocks outer y -> 5.60')

# ---- OP 12..17 catch arms ----
def pred_brace(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 2.26) < 0.05 and abs(c['sz'][1] - 0.185) < 0.02 and abs(c['sz'][2] - 2.37) < 0.05
def fn_brace(c):
    cy = cy_of(c); s = 1.0 if cy > 0 else -1.0; acy = abs(cy)
    bandA = acy < 6.0
    lapped = (bandA and acy < 5.565) or ((not bandA) and acy < 6.375)
    if lapped:
        translate(c, 0, -s * (0.02 if bandA else 0.055), 0)
for on in ('catch_plus_bare', 'catch_minus_bare'):
    op(on, pred_brace, fn_brace, None, on + ' brace lap')

def pred_cpost(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.228) < 0.01 and abs(c['sz'][1] - 0.279) < 0.01 and abs(c['sz'][2] - 2.391) < 0.01
def fn_cpost(c):
    cy = cy_of(c); s = 1.0 if cy > 0 else -1.0
    dy = -s * (0.19 if abs(cy) > 6.0 else 0.127)
    for v in c['verts']:
        v.co.x += 0.075; v.co.y += dy
    for v in verts_at(c, 2, c['mx'][2]): v.co.z = c['mx'][2] + 0.062
for on in ('catch_plus_weld', 'catch_minus_weld'):
    op(on, pred_cpost, fn_cpost, 16, on + ' post shift')

def pred_cstrip(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.742) < 0.02 and abs(c['sz'][1] - 0.09) < 0.02 and abs(c['sz'][2] - 0.38) < 0.02
def fn_cstrip(c):
    if cy_of(c) < 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = c['mn'][1] - 0.04
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = c['mx'][1] + 0.04
# strips kept at bbox extrema +/-6.665

def pred_ctip(c):
    return c['tris'] == 28 and c['mn'][0] > 20.0
def fn_ctip(c):
    for v in verts_at(c, 2, c['mx'][2]): v.co.z = 82.12
    if cy_of(c) < 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = -6.64
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = 6.64
for on in ('catch_plus_safety', 'catch_minus_safety'):
    op(on, pred_ctip, fn_ctip, 1, on + ' tip')

def pred_cstringer(c):
    return c['tris'] == 28 and c['sz'][0] > 15.0
def fn_cstringer(c):
    for v in verts_at(c, 0, c['mx'][0]): v.co.x = 20.98
for on in ('catch_plus_weld', 'catch_minus_weld'):
    op(on, pred_cstringer, fn_cstringer, 1, on + ' stringer xmax->20.98')

def pred_cwiretip(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.067) < 0.01 and abs(c['sz'][1] - 0.91) < 0.03 and abs(c['sz'][2] - 0.681) < 0.02
def fn_cwiretip(c):
    for v in verts_at(c, 0, c['mn'][0]): v.co.x = 20.98
for on in ('catch_plus_wire', 'catch_minus_wire'):
    op(on, pred_cwiretip, fn_cwiretip, 1, on + ' tip box xmin->20.98')

# ---- OP 18/19 facade lane ----
def pred_ytrim(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 7.90) < 0.05 and abs(c['sz'][1] - 0.044) < 0.01 and abs(c['sz'][2] - 0.043) < 0.01
def fn_ytrim(c):
    translate(c, 0, (-0.044 if cy_of(c) > 0 else 0.044), 0)
op('tower_fixed_alloy', pred_ytrim, fn_ytrim, 44, 'Y trim strips inward 0.044')

def pred_railpanel(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.918) < 0.01 and abs(c['sz'][1] - 0.114) < 0.01 and abs(c['sz'][2] - 0.924) < 0.01
def fn_railpanel(c):
    if cy_of(c) > 0:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = 4.36
    else:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = -4.36
op('tower_fixed_safety', pred_railpanel, fn_railpanel, 12, 'safety rail panels outer y -> 4.36')

# ---- OP 20 landing plate tops ----
PLATE_TARGETS = {
    14.562: 14.600, 27.662: 27.667, 40.762: 40.807, 53.862: 53.874, 66.962: 67.014,
    80.062: 80.081, 93.162: 93.221, 106.262: 106.288, 119.362: 119.355, 132.462: 132.495,
    21.112: 21.170, 34.212: 34.237, 47.312: 47.377, 60.412: 60.444, 73.512: 73.584,
    86.612: 86.651, 99.712: 99.791, 112.812: 112.858, 125.912: 125.998, 139.012: 139.065,
}
def pred_plate(c):
    return c['tris'] == 12 and 1.2 < c['sz'][0] < 1.35 and 1.15 < c['sz'][1] < 1.3 and 0.12 < c['sz'][2] < 0.17
def fn_plate_top(c):
    zt = round(c['mx'][2], 3)
    target = PLATE_TARGETS[zt]
    for v in verts_at(c, 2, c['mx'][2]): v.co.z = target
op('tower_fixed_bare', pred_plate, fn_plate_top, 20, 'landing plate tops')

# ---- OP 21 wings ----
def pred_wing(c):
    return c['tris'] == 68 and c['mn'][2] > 138.0
def fn_wing(c):
    for v in verts_at(c, 0, c['mn'][0]): v.co.x = 1.30
op('tower_fixed_bare', pred_wing, fn_wing, 2, 'top-house wings xmin->1.30')

# ---- OP 22/23 tabs ----
def pred_tab(c):
    return (c['tris'] == 12 and abs(c['sz'][0] - 0.03) < 0.005 and abs(c['sz'][1] - 0.03) < 0.005
            and abs(c['sz'][2] - 0.85) < 0.02 and abs(c['mn'][0] - 2.015) < 0.006)
def fn_tab(c):
    cy = cy_of(c)
    for v in c['verts']:
        v.co.x -= 0.035
        v.co.y += (-0.075 if cy > 0 else 0.075)
op('tower_fixed_bare', pred_tab, fn_tab, 22, 'box tabs hidden in column')
def pred_tab2(c):
    return (c['tris'] == 12 and abs(c['sz'][0] - 0.03) < 0.005 and abs(c['sz'][1] - 0.03) < 0.005
            and abs(c['sz'][2] - 0.85) < 0.02 and abs(c['mn'][0] - (-5.885)) < 0.006)
def fn_tab2(c):
    cy = cy_of(c)
    translate(c, 0, (-0.075 if cy > 0 else 0.075), 0)
op('tower_fixed_bare', pred_tab2, fn_tab2, 22, 'corner tabs hidden in column')

# ---- OP 24 base pads ----
def pred_basepad(c):
    return c['tris'] == 60 and c['mn'][0] > 6 and abs(c['sz'][0] - 1.354) < 0.02 and abs(c['sz'][1] - 1.354) < 0.02 and c['sz'][2] < 0.5
op('tower_fixed_alloy', pred_basepad, lambda c: scale_xy_k(c, 1.09), 6, 'base +X alloy pads k=1.09')

# ---- OP 25 base safety edge blocks ----
def pred_basesafety(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.267) < 0.01 and abs(c['sz'][1] - 0.038) < 0.01 and abs(c['sz'][2] - 0.176) < 0.01
def fn_basesafety(c):
    if cy_of(c) < 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = c['mn'][1] - 0.05
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = c['mx'][1] + 0.05
op('tower_fixed_safety', pred_basesafety, fn_basesafety, 36, 'base safety edge blocks y extend')

# ---- OP 26 plinth caps ----
def pred_plinthcap(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 1.47) < 0.03 and abs(c['sz'][1] - 2.79) < 0.03 and c['mx'][2] < 2.2
def fn_plinthcap(c):
    cx = (c['mn'][0] + c['mx'][0]) * 0.5; cy = (c['mn'][1] + c['mx'][1]) * 0.5
    kx = 1.0 - 2 * 0.055 / c['sz'][0]; ky = 1.0 - 2 * 0.055 / c['sz'][1]
    for v in c['verts']:
        v.co.x = cx + (v.co.x - cx) * kx
        v.co.y = cy + (v.co.y - cy) * ky
op('tower_fixed_weld', pred_plinthcap, fn_plinthcap, 3, 'base plinth caps shrink 0.055')

# ---- OP 27 base wire rails ----
def pred_basewire(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.48) < 0.02 and abs(c['sz'][1] - 0.07) < 0.02 and abs(c['sz'][2] - 0.05) < 0.02 and c['mx'][1] < 0 and c['mn'][2] > 4.9
def fn_basewire(c):
    for v in verts_at(c, 1, c['mn'][1]): v.co.y = -1.23
op('tower_fixed_wire', pred_basewire, fn_basewire, None, 'base wire rails ymin->-1.23')

# ---- OP 28..31 quick_release ----
def pred_qrhousing(c):
    return c['tris'] == 28 and c['mn'][0] > 5.4 and c['mn'][2] > 86
def fn_qrhousing(c):
    for v in verts_at(c, 2, c['mx'][2]): v.co.z = 89.43
op('quick_release_bare', pred_qrhousing, fn_qrhousing, 1, 'QR housing top 89.43')

def pred_qrlowrail(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 3.632) < 0.03 and abs(c['sz'][1] - 0.234) < 0.02 and abs(c['sz'][2] - 0.244) < 0.02 and c['mx'][2] < 88
op('quick_release_bare', pred_qrlowrail, lambda c: translate(c, 0, 0, -0.05), 2, 'QR low rails z-0.05')

def pred_qrpanel(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 3.342) < 0.03 and abs(c['sz'][1] - 0.252) < 0.02 and abs(c['sz'][2] - 2.132) < 0.03
def fn_qrpanel(c):
    cy = cy_of(c)
    if cy > 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = 0.58
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = 0.73
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = -0.58
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = -0.73
op('quick_release_alloy', pred_qrpanel, fn_qrpanel, 2, 'QR alloy panels y 0.58..0.73')

def pred_qrinner(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 3.302) < 0.03 and abs(c['sz'][1] - 0.126) < 0.02 and abs(c['sz'][2] - 1.996) < 0.03
delete_comps('quick_release_alloy', pred_qrinner, 2, 'QR hidden inner alloy panels')

# ---- OP 32 light_red corner stripes ----
def pred_stripe(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.14) < 0.02 and abs(c['sz'][1] - 0.28) < 0.02 and abs(c['sz'][2] - 0.71) < 0.03 and c['mx'][2] < 140
def fn_stripe(c):
    if cy_of(c) > 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = 4.07
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = -4.07
op('tower_fixed_light_red', pred_stripe, fn_stripe, 6, 'light_red inner face 4.07')

# ---- OP 33 alloy side rails ----
def pred_siderail(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.111) < 0.01 and 0.5 < c['sz'][1] < 0.56 and c['sz'][2] > 120
def fn_siderail(c):
    for v in verts_at(c, 2, c['mn'][2]): v.co.z = 7.52
    for v in verts_at(c, 2, c['mx'][2]): v.co.z = 138.70
op('tower_fixed_alloy', pred_siderail, fn_siderail, 2, 'alloy side rails z 7.52..138.70')

# ---- OP 34 ring lights ----
def pred_ringlight(c):
    return c['tris'] == 36 and 12.0 < c['mn'][2] < 13.0 and c['mn'][0] > 4 and c['sz'][0] < 0.4
def fn_ringlight(c):
    cx = (c['mn'][0] + c['mx'][0]) * 0.5; cy = (c['mn'][1] + c['mx'][1]) * 0.5
    dx, dy = cx - 11.0, cy
    r = math.hypot(dx, dy)
    translate(c, 0.05 * dx / r, 0.05 * dy / r, 0)
op('tower_fixed_light_deck', pred_ringlight, fn_ringlight, 12, 'ring lights radial +0.05')

# ---- OP 35 landing plates x-range ----
def pred_plate2(c):
    return c['tris'] == 12 and 1.2 < c['sz'][0] < 1.45 and 1.15 < c['sz'][1] < 1.3 and 0.12 < c['sz'][2] < 0.25
def fn_plate_x(c):
    mnx, mxx = c['mn'][0], c['mx'][0]
    for v in c['verts']:
        v.co.x = -5.621 + (v.co.x - mnx) / (mxx - mnx) * (-4.380 + 5.621)
op('tower_fixed_bare', pred_plate2, fn_plate_x, 20, 'landing plates x-range -5.621..-4.380')

# ---- OP 36 odd stair stringers ----
def pred_oddstr(c):
    return (c['tris'] == 12 and abs(c['sz'][0] - 0.076) < 0.01 and 5.6 < c['sz'][1] < 5.8
            and 6.5 < c['sz'][2] < 6.8 and (abs(c['mn'][0] + 5.502) < 0.01 or abs(c['mn'][0] + 4.388) < 0.01))
op('tower_fixed_bare', pred_oddstr, lambda c: translate(c, 0.05, 0, 0), 20, 'odd stair stringers x +0.05')

# ---- OP 37 catch end braces ----
def pred_endbrace(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 1.248) < 0.03 and abs(c['sz'][1] - 0.24) < 0.02 and abs(c['sz'][2] - 2.177) < 0.05
def fn_endbrace(c):
    s = 1.0 if cy_of(c) > 0 else -1.0
    translate(c, 0, -s * 0.08, 0)
for on in ('catch_plus_bare', 'catch_minus_bare'):
    op(on, pred_endbrace, fn_endbrace, 2, on + ' end braces')

# ---- OP 37b catch crossbars shrink outer |y| to 6.44 ----
def pred_crossbar(c):
    return c['tris'] == 12 and abs(c['sz'][0] - 0.19) < 0.02 and abs(c['sz'][1] - 1.411) < 0.03 and abs(c['sz'][2] - 0.175) < 0.02
def fn_crossbar(c):
    if cy_of(c) < 0:
        for v in verts_at(c, 1, c['mn'][1]): v.co.y = -6.44
    else:
        for v in verts_at(c, 1, c['mx'][1]): v.co.y = 6.44
for on in ('catch_plus_bare', 'catch_minus_bare'):
    op(on, pred_crossbar, fn_crossbar, 9, on + ' crossbar outer y 6.44')

# ---- OP 38 left truss arm A ----
def pred_armA(c):
    return (c['tris'] == 12 and abs(c['sz'][0] - 0.39) < 0.03 and 7.5 < c['sz'][1] < 8.0
            and 6.3 < c['sz'][2] < 6.8 and abs(c['mn'][0] + 5.787) < 0.02)
def fn_armA(c):
    for v in verts_at(c, 0, c['mx'][0]): v.co.x = -5.52
op('tower_fixed_bare', pred_armA, fn_armA, 20, 'left truss armA inner face -5.52')

# ---- OP 39 rebuild inverted catch_plus_weld bar with outward winding ----
o, bm, comps = get_comps('catch_plus_weld')
def pred_invbar(c):
    return (c['tris'] == 12 and abs(c['sz'][0] - 0.03) < 0.006 and abs(c['sz'][1] - 0.03) < 0.006
            and abs(c['sz'][2] - 0.68) < 0.02 and abs(c['mn'][0] - 13.783) < 0.01)
sel = [c for c in comps if pred_invbar(c)]
assert len(sel) == 1, ('invbar', len(sel))
c = sel[0]
x0, x1 = c['mn'][0], c['mx'][0]; y0, y1 = c['mn'][1], c['mx'][1]; z0, z1 = c['mn'][2], c['mx'][2]
bmesh.ops.delete(bm, geom=list(c['faces']), context='FACES')
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.verts.ensure_lookup_table()
coords = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
vs = [bm.verts.new(Vector(p)) for p in coords]
faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
newf = []
for f in faces:
    face = bm.faces.new([vs[i] for i in f])
    face.smooth = False
    face.material_index = 0
    newf.append(face)
bmesh.ops.recalc_face_normals(bm, faces=newf)
finish_bm(o, bm)
print('OP rebuilt inverted bar in catch_plus_weld with outward winding')

# ---- export ----
os.makedirs(os.path.dirname(OUT), exist_ok=True)
rc = bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True,
                               export_texcoords=False, export_animations=False,
                               export_extras=True, export_cameras=False)
if 'FINISHED' not in rc:
    raise RuntimeError('glTF export failed')
print('BUILT', OUT, os.path.getsize(OUT), 'bytes')
