# WP-R11 gantry_service.glb — coplanar / duplicate / non-manifold cleanup.
# Input : .scratch/latest/gantry_service.glb (m9 round-6 candidate)
# Output: out/gantry_service.glb
# Usage : RSB_OUT=<abs outdir> blender --background --python fix_gantry_service.py -- <in.glb>
import bpy, bmesh, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, '.ultramath/smy28e0d8/m9/scripts'))
import blib

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'gantry_service.glb')

blib.reset()
blib.import_glb(IN)
bpy.context.view_layer.update()
o = blib.obj_by_name('gantry_service')
assert o.location.length < 1e-6 and abs(o.scale.x - 1) < 1e-6
me = o.data
print('INPUT polys', len(me.polygons), 'verts', len(me.vertices), 'mats', [m.name for m in me.materials])

def matname(p, me):
    return me.materials[p.material_index].name

def sel_polys(pred):
    me = o.data
    return [p.index for p in me.polygons if pred(p, me)]

def verts_closure(o, sel, label, allow_outside=0):
    me = o.data
    sel = set(sel)
    sv = set()
    for pi in sel:
        sv.update(me.polygons[pi].vertices)
    shared = set()
    for p in me.polygons:
        if p.index in sel: continue
        for v in p.vertices:
            if v in sv:
                shared.add(v); break
    if len(shared) > allow_outside:
        raise AssertionError('%s: %d selected verts shared with outside polys' % (label, len(shared)))
    return sorted(sv)

def xform_polys(o, sel, fn, label, allow_outside=0):
    sv = verts_closure(o, sel, label, allow_outside)
    blib.xform_verts(o, sv, fn)
    print('XF %-28s polys=%4d verts=%4d' % (label, len(sel), len(sv)))

def verts_closure(o, sel, label, allow_outside=0):
    return verts_closure_real(o, sel, label, allow_outside)

def verts_closure_real(o, sel, label, allow_outside=0):
    me = o.data
    sel = set(sel)
    sv = set()
    for pi in sel:
        sv.update(me.polygons[pi].vertices)
    shared = 0
    for p in me.polygons:
        if p.index in sel: continue
        if any(v in sv for v in p.vertices):
            shared += 1
    if shared:
        print('WARN %s: %d outside polys share verts' % (label, shared))
        if shared > allow_outside:
            raise AssertionError('%s: %d outside polys share selected verts' % (label, shared))
    return sorted(sv)

def verts_of_mat(me, mat, pred):
    inc = {}
    for p in me.polygons:
        mn = matname(p, me)
        for v in p.vertices:
            inc.setdefault(v, set()).add(mn)
    out = []
    for v, ms in inc.items():
        if ms == {mat} and pred(me.vertices[v].co):
            out.append(v)
    return sorted(out)

# ---------------------------------------------------------------- 1. exact duplicate polygons
me = o.data
dup_map = {}
for p in me.polygons:
    vs = [me.vertices[i].co for i in p.vertices]
    key = (p.material_index, tuple(sorted((round(v.x, 4), round(v.y, 4), round(v.z, 4)) for v in vs)))
    dup_map.setdefault(key, []).append(p.index)
dup_del = []
for key, idxs in dup_map.items():
    if len(idxs) > 1:
        dup_del.extend(sorted(idxs)[1:])
dup_del = sorted(set(dup_del))
print('DEDUP groups', sum(1 for v in dup_map.values() if len(v) > 1), 'delete polys', len(dup_del))
blib.delete_polys(o, dup_del)

# ---------------------------------------------------------------- 2. ladder rungs: shrink x width 0.048 -> 0.0384 (s=0.8)
def rung_pred(p, me):
    if matname(p, me) != 'alu_bright': return False
    for i in p.vertices:
        c = me.vertices[i].co
        if not (-5.679 < c.x < -5.621 and -2.81 < c.y < -2.23 and 0.54 < c.z < 7.43):
            return False
    return True
sel = sel_polys(rung_pred)
xform_polys(o, sel, lambda c: Vector((-5.65 + (c.x + 5.65) * 0.8, c.y, c.z)), 'ladder rungs x*0.8')

# ---------------------------------------------------------------- 3. ladder m9 foot legs: enlarge cross-section (+30 mm each axis)
me = o.data
for (cy, oldw, zlo, zhi) in ((-2.52, 0.066, 0.395, 0.725), (-2.80, 0.056, 0.405, 0.775), (-2.24, 0.056, 0.405, 0.775)):
    bx = (-5.69, -5.61, cy - 0.040, cy + 0.040, zlo, zhi)
    def pred(p, me, bx=bx):
        if matname(p, me) != 'alu_bright': return False
        zs = [me.vertices[i].co.z for i in p.vertices]
        if all(abs(z - 0.70) < 2e-3 for z in zs) or all(abs(z - 0.75) < 2e-3 for z in zs):
            return False   # rail bottom caps, not the leg box
        ys = [me.vertices[i].co.y for i in p.vertices]
        if all(abs(y - cy) < 2e-3 for y in ys):
            return False   # foot rung end cap passing through this leg box
        for i in p.vertices:
            c = me.vertices[i].co
            if not (bx[0] <= c.x <= bx[1] and bx[2] <= c.y <= bx[3] and bx[4] <= c.z <= bx[5]): return False
        return True
    sel = sel_polys(pred)
    neww = oldw + 0.030
    s = neww / oldw
    xform_polys(o, sel, lambda c, cy=cy, s=s: Vector((-5.65 + (c.x + 5.65) * s, cy + (c.y - cy) * s, c.z)),
                'ladder leg y=%.2f w%.3f->%.3f' % (cy, oldw, neww))

# ---------------------------------------------------------------- 4. leg top cap plates z 7.395 -> 7.380
me = o.data
cap_vids = []
for v in me.vertices:
    c = v.co
    if abs(c.z - 7.395) < 2e-4 and 5.05 <= abs(c.x) <= 6.15 and 1.35 <= abs(c.y) <= 2.45:
        cap_vids.append(v.index)
print('leg cap vertices (plate + rim copies)', len(cap_vids))
assert len(cap_vids) >= 16, len(cap_vids)
blib.xform_verts(o, cap_vids, lambda c: Vector((c.x, c.y, 7.380)))

# ---------------------------------------------------------------- 5. §7 phase clamps + clevis
me = o.data
clamp_boxes = []
for x0 in (-5.0, 0.0, 5.0):
    for sy in (-1.0, 1.0):
        for ph in (-1, 0, 1):
            yc = sy * (1.38 + ph * 0.28)
            clamp_boxes.append((x0 - 0.076, x0 + 0.076, yc - 0.051, yc + 0.051, 6.303, 6.487))
def clamp_pred(p, me):
    if matname(p, me) != 'dark': return False
    for b in clamp_boxes:
        if all(b[0] <= me.vertices[i].co.x <= b[1] and b[2] <= me.vertices[i].co.y <= b[3] and b[4] <= me.vertices[i].co.z <= b[5] for i in p.vertices):
            return True
    return False
sel = sel_polys(clamp_pred)
xform_polys(o, sel, lambda c: Vector((c.x, c.y, 6.385 + (c.z - 6.395) * (0.160 / 0.175))), 'phase clamps z 0.175->0.160')

me = o.data
clevis_boxes = [(x0 - 0.071, x0 + 0.071, sy * 1.94 - 0.071, sy * 1.94 + 0.071, 6.283, 6.487)
                for x0 in (-5.0, 0.0, 5.0) for sy in (-1.0, 1.0)]
def clevis_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[i].co for i in p.vertices]
    for b in clevis_boxes:
        if not all(b[0] <= c.x <= b[1] and b[2] <= c.y <= b[3] and b[4] <= c.z <= b[5] for c in co):
            continue
        x0 = 0.0 if -0.5 < b[0] + 0.071 < 0.5 else (5.0 if b[0] > 2 else -5.0)
        y0 = 1.94 if b[2] > 0 else -1.94
        # only clevis-box faces: x=+-0.07 planes, y=+-0.07 planes, or z=6.285/6.485 planes
        if (all(abs(abs(c.x - x0) - 0.07) < 1e-3 for c in co) or
                all(abs(abs(c.y - y0) - 0.07) < 1e-3 for c in co) or
                all(abs(c.z - 6.285) < 1e-3 for c in co) or
                all(abs(c.z - 6.485) < 1e-3 for c in co)):
            return True
    return False
sel = sel_polys(clevis_pred)
def clevis_fn(c):
    x0 = min((-5.0, 0.0, 5.0), key=lambda v: abs(v - c.x))
    return Vector((x0 + (c.x - x0) * (0.10 / 0.14), c.y, c.z))
xform_polys(o, sel, clevis_fn, 'clevis x 0.14->0.10')

# ---------------------------------------------------------------- 6. cable tray splice plates (10 x)
me = o.data
for i in range(10):
    xj = -5.4 + i * 1.2
    x0, x1 = xj - 0.112, xj + 0.112
    # +y side plate: y -2.229..-2.171, z 8.297..8.543 -> y -2.240..-2.160, z 8.260..8.525
    def pred_yp(p, me, x0=x0, x1=x1):
        if matname(p, me) != 'alu_bright': return False
        for k in p.vertices:
            c = me.vertices[k].co
            if not (x0 <= c.x <= x1 and -2.231 <= c.y <= -2.169 and 8.295 <= c.z <= 8.545): return False
        if not all(abs(abs(me.vertices[k].co.x - xj) - 0.110) < 1e-3 for k in p.vertices): return False
        return True
    sel = sel_polys(pred_yp)
    xform_polys(o, sel, lambda c: Vector((c.x, -2.20 + (c.y + 2.20) * (0.080 / 0.058), 8.3925 + (c.z - 8.42) * (0.265 / 0.246))), 'tray +y splice %d' % i)
    # -y side plate: y -2.929..-2.871 -> -2.940..-2.860
    def pred_yn(p, me, x0=x0, x1=x1):
        if matname(p, me) != 'alu_bright': return False
        for k in p.vertices:
            c = me.vertices[k].co
            if not (x0 <= c.x <= x1 and -2.931 <= c.y <= -2.869 and 8.295 <= c.z <= 8.545): return False
        if not all(abs(abs(me.vertices[k].co.x - xj) - 0.110) < 1e-3 for k in p.vertices): return False
        return True
    sel = sel_polys(pred_yn)
    xform_polys(o, sel, lambda c: Vector((c.x, -2.90 + (c.y + 2.90) * (0.080 / 0.058), 8.3925 + (c.z - 8.42) * (0.265 / 0.246))), 'tray -y splice %d' % i)
    # bottom plate: y -2.912..-2.188, z 8.272..8.328 -> y -2.895..-2.205, z 8.258..8.342
    def pred_b(p, me, x0=x0, x1=x1):
        if matname(p, me) != 'alu_bright': return False
        for k in p.vertices:
            c = me.vertices[k].co
            if not (x0 <= c.x <= x1 and -2.914 <= c.y <= -2.186 and 8.270 <= c.z <= 8.330): return False
        if not all(abs(abs(me.vertices[k].co.x - xj) - 0.110) < 1e-3 for k in p.vertices): return False
        return True
    sel = sel_polys(pred_b)
    xform_polys(o, sel, lambda c: Vector((xj + (c.x - xj) * (0.19 / 0.22), -2.55 + (c.y + 2.55) * (0.690 / 0.724), 8.30 + (c.z - 8.30) * (0.084 / 0.056))), 'tray bottom splice %d' % i)

# ---------------------------------------------------------------- 7. lamp lens: shift +14mm along (0,-0.91,-0.41)
me = o.data
n1 = Vector((0.0, -0.9138, -0.4061)).normalized()
for cx in (-4.8, -2.4, 0.0, 2.4, 4.8):
    def lens_pred(p, me, cx=cx):
        if matname(p, me) != 'light_amber': return False
        for k in p.vertices:
            c = me.vertices[k].co
            if not (cx - 0.28 <= c.x <= cx + 0.28 and -0.16 <= c.y <= 0.16 and 6.68 <= c.z <= 6.88): return False
        return True
    sel = sel_polys(lens_pred)
    print('lamp lens x=%.1f polys' % cx, len(sel))
    assert len(sel) == 12, len(sel)
    xform_polys(o, sel, lambda c: c + n1 * 0.014, 'lamp lens x=%.1f +14mm n1' % cx)

# ---------------------------------------------------------------- 8. orange sign: delete inner octagonal prism
me = o.data
def oct_pred(p, me):
    if matname(p, me) != 'orange': return False
    for k in p.vertices:
        c = me.vertices[k].co
        if not (6.0445 <= c.x <= 6.2555 and -1.7105 <= c.y <= -1.4895 and 8.7195 <= c.z <= 9.4405): return False
    return True
sel = sel_polys(oct_pred)
print('orange octagon polys', len(sel))
assert len(sel) == 36, len(sel)
blib.delete_polys(o, sel)

# ---------------------------------------------------------------- 9. railing +x: delete shifted duplicate posts at x=6.204, fix yellow collars
me = o.data
def shifted_post_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[k].co for k in p.vertices]
    if not all(6.168 <= c.x <= 6.240 and 8.754 <= c.z <= 9.806 and (abs(c.y - 2.1) <= 0.036 or abs(c.y + 2.1) <= 0.036) for c in co):
        return False
    zmin = min(c.z for c in co); zmax = max(c.z for c in co)
    if zmax <= 8.756 or (zmin >= 9.804 and zmax <= 9.806) or (zmax - zmin) >= 0.3:
        # require at least one vertex on the shifted-only x planes 6.17925 / 6.22875
        if any(abs(c.x - 6.17925) < 5e-4 or abs(c.x - 6.22875) < 5e-4 or abs(c.x - 6.204) < 5e-4 for c in co):
            return True
    return False
sel = sel_polys(shifted_post_pred)
print('shifted post polys', len(sel))
assert len(sel) == 56, len(sel)
blib.delete_polys(o, sel)

me = o.data
def collar_pred(p, me):
    if matname(p, me) != 'yellow': return False
    for k in p.vertices:
        c = me.vertices[k].co
        if not (6.178 <= c.x <= 6.230 and 8.764 <= c.z <= 8.876 and (abs(c.y - 2.1) <= 0.081 or abs(c.y + 2.1) <= 0.081)):
            return False
    return True
sel = sel_polys(collar_pred)
print('collar polys', len(sel))
xform_polys(o, sel, lambda c: Vector((6.2 + (c.x - 6.204) * (0.094 / 0.050), c.y, c.z)), 'railing +x collars widen')

# ---------------------------------------------------------------- 10. transformer conservator drum end caps inset 12mm
me = o.data
for x_end, dx in ((-4.45, 0.012), (-2.15, -0.012), (2.15, 0.012), (4.45, -0.012)):
    vids = []
    for v in me.vertices:
        c = v.co
        if abs(c.x - x_end) < 2e-4 and c.y * c.y + (c.z - 11.24) ** 2 < 0.42 ** 2:
            vids.append(v.index)
    print('drum end x=%.2f verts' % x_end, len(vids))
    assert len(vids) >= 16, len(vids)
    blib.xform_verts(o, vids, lambda c, dx=dx: Vector((c.x + dx, c.y, c.z)))

# ---------------------------------------------------------------- 11. sign bracket gussets: shift outward 15mm from post axis
me = o.data
def gusset_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[k].co for k in p.vertices]
    if not all(8.489 <= c.z <= 8.751 and 1.779 <= abs(c.y) <= 2.021 for c in co): return False
    if all(1.724 <= abs(c.x) <= 1.766 for c in co) or all(1.894 <= abs(c.x) <= 1.936 for c in co):
        return True
    return False
sel = sel_polys(gusset_pred)
print('gusset polys', len(sel))
assert len(sel) == 4 * 2 * 12, len(sel)
def gusset_fn(c):
    postx = 1.83 if c.x > 0 else -1.83
    d = 1.0 if c.x > postx else -1.0
    return Vector((c.x + d * 0.015, c.y, c.z))
xform_polys(o, sel, gusset_fn, 'sign bracket gussets +-15mm')


# ---------------------------------------------------------------- 12. sign side frames: shrink x (0.10->0.07) and y (0.054->0.028)
me = o.data
def sf_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[k].co for k in p.vertices]
    if not all(8.779 <= c.z <= 10.121 for c in co): return False
    if not all(1.779 <= abs(c.x) <= 1.881 and 2.172 <= abs(c.y) <= 2.228 for c in co): return False
    return True
sel = sel_polys(sf_pred)
print('sign side frame polys', len(sel))
assert len(sel) == 4 * 12, len(sel)
def sf_fn(c):
    sx = 1.0 if c.x > 0 else -1.0
    sy = 1.0 if c.y > 0 else -1.0
    return Vector((sx * 1.82 + (c.x - sx * 1.83) * (0.07 / 0.10),
                   sy * 2.20 + (c.y - sy * 2.20) * (0.028 / 0.054), c.z))
xform_polys(o, sel, sf_fn, 'sign side frames shrink x/y')

# ---------------------------------------------------------------- 13. sign bracket webs: x 0.12 -> 0.06
me = o.data
def web_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[k].co for k in p.vertices]
    if not all(8.499 <= c.z <= 8.821 and 1.769 <= abs(c.y) <= 2.031 and 1.769 <= abs(c.x) <= 1.891 for c in co):
        return False
    return True
sel = sel_polys(web_pred)
print('bracket web polys', len(sel))
assert len(sel) == 4 * 44, len(sel)
def web_fn(c):
    sx = 1.0 if c.x > 0 else -1.0
    return Vector((sx * 1.83 + (c.x - sx * 1.83) * 0.5, c.y, c.z))
xform_polys(o, sel, web_fn, 'bracket webs x 0.12->0.06')

# ---------------------------------------------------------------- 14. hull_white deck rub-rail ends inset 12mm
me = o.data
hv = verts_of_mat(me, 'hull_white', lambda c: abs(abs(c.x) - 6.30) < 2e-4 and 1.95 < abs(c.y) < 2.25 and 8.55 < c.z < 8.85)
print('hull_white rub end verts', len(hv))
assert len(hv) >= 8, len(hv)
blib.xform_verts(o, hv, lambda c: Vector((c.x - (0.012 if c.x > 0 else -0.012), c.y, c.z)))

# ---------------------------------------------------------------- 15. alu grating bar ends (y=+-2.10) inset 12mm
me = o.data
av = verts_of_mat(me, 'alu_bright', lambda c: abs(abs(c.y) - 2.10) < 2e-4 and 8.68 < c.z < 8.75 and abs(c.x) < 6.26)
print('alu grating bar end verts', len(av))
assert len(av) >= 40, len(av)
blib.xform_verts(o, av, lambda c: Vector((c.x, c.y - (0.012 if c.y > 0 else -0.012), c.z)))

# ---------------------------------------------------------------- 16. yellow transformer labels proud 12mm
me = o.data
yv1 = verts_of_mat(me, 'yellow', lambda c: -2.63 < c.x < -2.595 and 0.84 < c.y < 0.90 and 9.39 < c.z < 9.75)
yv2 = verts_of_mat(me, 'yellow', lambda c: 3.97 < c.x < 4.00 and 0.84 < c.y < 0.90 and 9.39 < c.z < 9.75)
print('yellow label verts', len(yv1), len(yv2))
assert len(yv1) >= 8 and len(yv2) >= 8, (len(yv1), len(yv2))
blib.xform_verts(o, yv1, lambda c: Vector((c.x - 0.012, c.y, c.z)))
blib.xform_verts(o, yv2, lambda c: Vector((c.x + 0.012, c.y, c.z)))

# ---------------------------------------------------------------- 17. yellow centre plaque: delete internal x=0 faces (nm fix)
me = o.data
def yplaq_internal(p, me):
    if matname(p, me) != 'yellow': return False
    for k in p.vertices:
        c = me.vertices[k].co
        if abs(c.x) > 1e-3: return False
        if not (2.22 < abs(c.y) < 2.30 and 8.89 < c.z < 9.11): return False
    return True
sel = sel_polys(yplaq_internal)
print('yellow plaqu internal polys', len(sel))
assert len(sel) == 8, len(sel)
blib.delete_polys(o, sel)

# ---------------------------------------------------------------- 18. left railing posts: delete 2nd cap tiling (nm fix 32 edges)
me = o.data
# octagon local vertex ids around post centre (cx,cy): angle index -> offset
OFF = {0: (-0.035, 0.0), 1: (-0.02475, 0.02475), 2: (0.0, 0.035), 3: (0.02475, 0.02475),
       4: (0.035, 0.0), 5: (0.02475, -0.02475), 6: (0.0, -0.035), 7: (-0.02475, -0.02475)}
del_sel = []
for (cx, cy) in ((-6.2, 2.1), (-6.2, -2.1)):
    for zcap in (8.755, 9.805):
        polys = []
        for p in me.polygons:
            if matname(p, me) != 'struct': continue
            co = [me.vertices[k].co for k in p.vertices]
            if not all(abs(c.z - zcap) < 2e-4 and abs(c.x - cx) < 0.036 and abs(c.y - cy) < 0.036 for c in co):
                continue
            ids = set()
            ok = True
            for c in co:
                dx, dy = c.x - cx, c.y - cy
                hit = None
                for i, (ox, oy) in OFF.items():
                    if abs(dx - ox) < 1e-3 and abs(dy - oy) < 1e-3:
                        hit = i; break
                if hit is None:
                    ok = False; break
                ids.add(hit)
            if ok and len(ids) == 3:
                polys.append((p.index, frozenset(ids), p.area))
        print('post cap (%.1f,%.1f,z=%.3f) tris' % (cx, cy, zcap), len(polys))
        assert len(polys) == 12, len(polys)
        for pi, ids, ar in polys:
            if ar < 0.0006:
                # small corner triangle at vertex k: {k-1, k, k+1}; delete corners at even k
                corner = None
                for k in ids:
                    if (k - 1) % 8 in ids and (k + 1) % 8 in ids:
                        corner = k
                if corner is not None and corner % 2 == 0:
                    del_sel.append(pi)
            else:
                if all(k % 2 == 1 for k in ids):
                    del_sel.append(pi)
print('T2 cap polys to delete', len(del_sel))
assert len(del_sel) == 4 * 6, len(del_sel)
blib.delete_polys(o, del_sel)

# ---------------------------------------------------------------- 19. tray hanger arms x 0.10 -> 0.12
me = o.data
def arm_pred(p, me):
    if matname(p, me) != 'struct': return False
    co = [me.vertices[k].co for k in p.vertices]
    if not all(-2.926 <= c.y <= -1.984 and 8.5365 <= c.z <= 8.6135 for c in co): return False
    for xh in (-5.4, -3.6, -1.8, 0.0, 1.8, 3.6, 5.4):
        if all(abs(c.x - xh) <= 0.0505 for c in co):
            return True
    return False
sel = sel_polys(arm_pred)
print('hanger arm polys', len(sel))
assert len(sel) == 7 * 12, len(sel)
def arm_fn(c):
    xh = min((-5.4, -3.6, -1.8, 0.0, 1.8, 3.6, 5.4), key=lambda v: abs(v - c.x))
    return Vector((xh + (c.x - xh) * 1.2, c.y, c.z))
xform_polys(o, sel, arm_fn, 'tray hanger arms x 0.10->0.12')

# ---------------------------------------------------------------- export
blib.clear_custom_normals(o)
blib.canon_polys(o)
me = o.data
print('OUTPUT polys', len(me.polygons), 'verts', len(me.vertices))
blib.export_glb(OUT)
print('GANTRY_FIX_DONE')
