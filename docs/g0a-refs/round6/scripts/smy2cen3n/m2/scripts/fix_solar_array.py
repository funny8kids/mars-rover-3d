# WP-R2 solar_array.glb fix (headless Blender, reproducible from .scratch/latest/solar_array.glb)
#   (1) Reorient every inverted closed shell (face-edge flood-fill components; signed-volume
#       orientation + outward-normal cross-check) by flipping winding AND corner normals
#       (Blender local-space custom split normals kept consistent, incl. smooth pylon flanges).
#   (2) Remove residual near-coplanar overlaps (m2 audit tolerance ~7.9 mm on this 9.84 m asset):
#       - grid / grid.004: the 4 overlapping frame-rail boxes are replaced by one mitred,
#         beveled frame ring (outer 1.725 x 2.660, inner 1.625 x 2.546, z 0.09, bevel 0.008)
#         with identical outer planes/bbox and identical local AABB; backsheet kept verbatim.
#       - grid.002 / grid.006: horizontal busbars split into 6 segments per row with 2 mm
#         clearance at the 5 vertical busbars (crossing boxes no longer interpenetrate).
#       - pylon: 4 base-bolt shafts shortened at the hidden top (z 0.300 -> 0.289, still 10 mm
#         inside the M12 hex nut whose top is z 0.301), removing nut-top/shaft-top near-coplanarity.
#   Node names/hierarchy/transforms, material names/params, world bbox, budgets untouched.
# Usage: blender --background --python fix_solar_array.py -- <in.glb> <out.glb>
import bpy, bmesh, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'solar_array.glb'))

COS32 = math.cos(math.radians(32.0))
SIN32 = math.sin(math.radians(32.0))
CY = 3.73963

def frame_pt(s, a, b, c):
    """World (Blender Z-up) point on a panel frame. s=-1 -> -Y panel (grid/panel), s=+1 -> +Y."""
    C = Vector((0.0, s * CY, 2.55))
    u = Vector((1.0, 0.0, 0.0))
    l = Vector((0.0, -s * COS32, SIN32))
    n = Vector((0.0, s * SIN32, COS32))
    return C + u * a + l * b + n * c

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mesh_objects():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def get_bbox_size(objs):
    mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
    return max((mxs - mns)[i] for i in range(3))

# ----------------------------------------------------------------------------- components
def analyze_components(o, weld_eps):
    """World-space welded bmesh component analysis (same tolerance as m2 visual_audit).
    Returns list of dicts: faces, polys(set of original polygon indices), closed, vol."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    assert len(bm.faces) == len(me.polygons), 'face count mismatch on %s' % o.name
    lay = bm.faces.layers.int.new('orig_poly')
    for i, f in enumerate(bm.faces):
        assert set(v.index for v in f.verts) == set(me.polygons[i].vertices), \
            'bm face order mismatch on %s poly %d' % (o.name, i)
        f[lay] = i
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    assert len(bm.faces) == len(me.polygons), 'weld changed face count on %s' % o.name
    visited = set()
    out = []
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]; visited.add(f.index); comp = []
        closed = True
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2:
                    closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        vol = 0.0
        for cf in comp:
            vs = [v.co for v in cf.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        polys = set(cf[lay] for cf in comp)
        out.append(dict(faces=len(comp), polys=polys, closed=closed, vol=vol))
    bm.free()
    return out

def inverted_poly_set(o, comps):
    s = set()
    for c in comps:
        if c['closed'] and c['faces'] >= 4 and c['vol'] < 0:
            s |= c['polys']
    return s

# ----------------------------------------------------------------------------- mesh rebuild
def mesh_corner_normals(me):
    cn = me.corner_normals
    return [Vector((cn[li].vector.x, cn[li].vector.y, cn[li].vector.z)) for li in range(len(me.loops))]

def replace_mesh(o, verts, faces, mats, smooth, normals):
    """Build a fresh mesh datablock keeping the object, its name, transforms and material table."""
    old = o.data
    old_name = old.name
    mat_list = list(old.materials)
    nm = bpy.data.meshes.new(old_name + '_new')
    nm.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    nm.update()
    for m in mat_list:
        nm.materials.append(m)
    assert len(nm.polygons) == len(faces), 'poly count mismatch on %s' % o.name
    for i, p in enumerate(nm.polygons):
        assert p.loop_total == len(faces[i]), 'loop count mismatch on %s poly %d' % (o.name, i)
        p.material_index = mats[i]
        p.use_smooth = smooth[i]
    nm.update()
    assert len(nm.loops) == len(normals), 'normal count mismatch on %s (%d vs %d)' % (o.name, len(nm.loops), len(normals))
    nrm = []
    for n in normals:
        v = Vector(n)
        if v.length < 1e-8:
            raise RuntimeError('zero normal in %s' % o.name)
        v.normalize()
        nrm.append((v.x, v.y, v.z))
    nm.normals_split_custom_set(nrm)
    nm.update()
    o.data = nm
    bpy.data.meshes.remove(old)
    nm.name = old_name
    return nm

def rebuild_flipped_only(o, flip_set):
    """Same topology/vertex order/normals; reverse winding of flip_set polygons and negate their
    corner normals (corner order reversed to stay attached to the same vertices)."""
    me = o.data
    verts = [v.co.copy() for v in me.vertices]
    cn = mesh_corner_normals(me)
    faces = []; mats = []; smooth = []; normals = []
    for pi, p in enumerate(me.polygons):
        li0 = p.loop_start; nv = p.loop_total
        vs = [me.loops[li].vertex_index for li in range(li0, li0 + nv)]
        ns = [cn[li] for li in range(li0, li0 + nv)]
        if pi in flip_set:
            vs = list(reversed(vs))
            ns = [-ns[nv - 1 - k] for k in range(nv)]
        faces.append(vs); mats.append(p.material_index); smooth.append(p.use_smooth)
        normals.extend(ns)
    replace_mesh(o, verts, faces, mats, smooth, normals)
    return len(flip_set)

def bmesh_signature(bm):
    """closed-manifold check + signed volume"""
    closed = all(len(e.link_faces) == 2 for e in bm.edges)
    vol = 0.0
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
    return closed, vol

def bmesh_to_local_parts(bm, inv, mat_index=0):
    """Transform closed outward bmesh (world) to local coords; return verts, faces, normals(flat)."""
    for v in bm.verts:
        v.co = inv @ v.co
    bm.normal_update()
    bm.verts.index_update(); bm.faces.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = []; normals = []; smooth = []
    for f in bm.faces:
        vs = [v.index for v in f.verts]
        faces.append(vs)
        n = f.normal.copy(); n.normalize()
        normals.extend([n] * len(vs))
        smooth.append(False)
    return verts, faces, normals, smooth

def build_frame_ring_world(s):
    """Mitred beveled frame ring replacing the 4 overlapping rail boxes."""
    A, B = 0.8625, 1.33          # outer half extents (unchanged silhouette planes)
    ai, bi = 0.8125, 1.273       # inner opening planes (unchanged cell overlap)
    ct, cb = 0.04, -0.05         # top / bottom planes (unchanged)
    outer = [(-A, -B), (A, -B), (A, B), (-A, B)]
    inner = [(-ai, -bi), (ai, -bi), (ai, bi), (-ai, bi)]
    bm = bmesh.new()
    def V(a, b, c):
        return bm.verts.new(frame_pt(s, a, b, c))
    ot = [V(a, b, ct) for a, b in outer]; it = [V(a, b, ct) for a, b in inner]
    ob = [V(a, b, cb) for a, b in outer]; ib = [V(a, b, cb) for a, b in inner]
    def quad(vs):
        return bm.faces.new(vs)
    for i in range(4):
        j = (i + 1) % 4
        quad([ob[i], ob[j], ot[j], ot[i]])
        quad([ib[i], ib[j], it[j], it[i]])
        quad([ot[i], ot[j], it[j], it[i]])
        quad([ob[i], ob[j], ib[j], ib[i]])
    bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    res = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, offset_type='OFFSET',
                          segments=1, profile=0.7, affect='EDGES', clamp_overlap=True)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    closed, vol = bmesh_signature(bm)
    if not closed or abs(vol) < 1e-6:
        raise RuntimeError('frame ring invalid closed=%s vol=%s' % (closed, vol))
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        closed, vol = bmesh_signature(bm)
    assert closed and vol > 0, 'ring orientation failed'
    for f in bm.faces:
        f.material_index = 0
        f.smooth = False
    return bm

def rebuild_frame_object(o, s, flip_set):
    """grid / grid.004: ring frame + verbatim backsheet polygons."""
    me = o.data; inv = o.matrix_world.inverted()
    cn = mesh_corner_normals(me)
    # --- backsheet component keys: the 12-face closed component of the original mesh
    comps = analyze_components(o, WELD_EPS)
    bs_polys = None
    for c in comps:
        if c['faces'] == 12:
            bs_polys = sorted(c['polys'])
    assert bs_polys is not None and len(bs_polys) == 12, 'backsheet comp not found in %s' % o.name
    # --- remap kept backsheet vertices (local coords copied verbatim)
    vmap = {}
    verts = []; faces = []; mats = []; smooth = []; normals = []
    for pi in bs_polys:
        p = me.polygons[pi]
        li0 = p.loop_start; nv = p.loop_total
        vs_old = [me.loops[li].vertex_index for li in range(li0, li0 + nv)]
        ns_old = [cn[li] for li in range(li0, li0 + nv)]
        if pi in flip_set:
            vs_old = list(reversed(vs_old))
            ns_old = [-ns_old[nv - 1 - k] for k in range(nv)]
        vs_new = []
        for vi in vs_old:
            if vi not in vmap:
                vmap[vi] = len(verts)
                verts.append(me.vertices[vi].co.copy())
            vs_new.append(vmap[vi])
        faces.append(vs_new); mats.append(p.material_index); smooth.append(False)
        normals.extend(ns_old)
    # --- ring frame (built in world, converted to local)
    bm = build_frame_ring_world(s)
    rv, rf, rn, rs = bmesh_to_local_parts(bm, inv)
    bm.free()
    base = len(verts)
    verts.extend(rv)
    for f in rf:
        faces.append([base + i for i in f])
    normals.extend(rn); smooth.extend(rs); mats.extend([0] * len(rf))
    replace_mesh(o, verts, faces, mats, smooth, normals)
    return len(bs_polys), len(rf)

def build_busbar_segments_world(s):
    """grid.002 / grid.006 horizontal busbars split into 6 segments per row (2 mm clearance)."""
    av = [-0.56, -0.28, 0.0, 0.28, 0.56]
    edges = [-0.83]
    for a in av:
        edges.append(a - 0.007)
        edges.append(a + 0.007)
    edges.append(0.83)
    segs = [(edges[2 * i], edges[2 * i + 1]) for i in range(6)]
    assert len(segs) == 6
    bm = bmesh.new()
    def V(a, b, c):
        return bm.verts.new(frame_pt(s, a, b, c))
    for j in range(9):
        bj = (j - 4) * 0.258
        for (a0, a1) in segs:
            b0, b1 = bj - 0.005, bj + 0.005
            c0, c1 = 0.005, 0.017
            p = {}
            for ia, a in enumerate((a0, a1)):
                for ib, b in enumerate((b0, b1)):
                    for ic, c in enumerate((c0, c1)):
                        p[(ia, ib, ic)] = V(a, b, c)
            # 6 quads, arbitrary winding -> recalc later
            bm.faces.new([p[(0, 0, 0)], p[(1, 0, 0)], p[(1, 1, 0)], p[(0, 1, 0)]])  # c0
            bm.faces.new([p[(0, 0, 1)], p[(1, 0, 1)], p[(1, 1, 1)], p[(0, 1, 1)]])  # c1
            bm.faces.new([p[(0, 0, 0)], p[(1, 0, 0)], p[(1, 0, 1)], p[(0, 0, 1)]])  # b0
            bm.faces.new([p[(0, 1, 0)], p[(1, 1, 0)], p[(1, 1, 1)], p[(0, 1, 1)]])  # b1
            bm.faces.new([p[(0, 0, 0)], p[(0, 1, 0)], p[(0, 1, 1)], p[(0, 0, 1)]])  # a0
            bm.faces.new([p[(1, 0, 0)], p[(1, 1, 0)], p[(1, 1, 1)], p[(1, 0, 1)]])  # a1
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    closed, vol = bmesh_signature(bm)
    if not closed or abs(vol) < 1e-6:
        raise RuntimeError('busbars invalid closed=%s vol=%s' % (closed, vol))
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        closed, vol = bmesh_signature(bm)
    assert closed and vol > 0
    for f in bm.faces:
        f.material_index = 0
        f.smooth = False
    return bm

def rebuild_busbar_object(o, s):
    me = o.data; inv = o.matrix_world.inverted()
    bm = build_busbar_segments_world(s)
    lv, lf, ln, ls = bmesh_to_local_parts(bm, inv)
    bm.free()
    replace_mesh(o, lv, lf, [0] * len(lf), ls, ln)
    return len(lf)

def fix_pylon(o, flip_set):
    """Shorten the 4 base-bolt shafts' hidden tops (z 0.300 -> 0.289 world) and flip shells."""
    me = o.data; mw = o.matrix_world; inv = mw.inverted()
    verts = [v.co.copy() for v in me.vertices]
    cxy = 0.56 * math.cos(math.pi / 4.0)
    moved = 0
    for vi, v in enumerate(me.vertices):
        w = mw @ v.co
        if 0.295 < w.z < 0.305:
            # only the 4 base-bolt shaft top rings (r=0.022 around (+-cxy,+-cxy)); hex nut r=0.034 excluded
            dx = abs(w.x) - cxy; dy = abs(w.y) - cxy
            if math.hypot(dx, dy) <= 0.025:
                w2 = Vector((w.x, w.y, 0.289))
                verts[vi] = inv @ w2
                moved += 1
    assert moved == 96, 'expected 96 base-bolt shaft top verts (8 cap + 16 side corners x4) moved, got %d' % moved
    cn = mesh_corner_normals(me)
    faces = []; mats = []; smooth = []; normals = []
    for pi, p in enumerate(me.polygons):
        li0 = p.loop_start; nv = p.loop_total
        vs = [me.loops[li].vertex_index for li in range(li0, li0 + nv)]
        ns = [cn[li] for li in range(li0, li0 + nv)]
        if pi in flip_set:
            vs = list(reversed(vs))
            ns = [-ns[nv - 1 - k] for k in range(nv)]
        faces.append(vs); mats.append(p.material_index); smooth.append(p.use_smooth)
        normals.extend(ns)
    replace_mesh(o, verts, faces, mats, smooth, normals)
    return moved, len(flip_set)

# ============================================================================== main
reset()
bpy.ops.import_scene.gltf(filepath=IN)
bpy.context.view_layer.update()
objs = mesh_objects()
WELD_EPS = max(1e-5, get_bbox_size(objs) * 2e-5)
print('SOLAR INPUT', IN, 'objects', len(objs), 'weld_eps %.7f' % WELD_EPS)

by_name = {o.name: o for o in objs}
assert set(by_name) == {'edge_light', 'edge_light.001', 'foot', 'grid', 'grid.001', 'grid.002', 'grid.003',
                        'grid.004', 'grid.005', 'grid.006', 'grid.007', 'node', 'panel', 'panel.001', 'pylon'}, sorted(by_name)

# ---- 1) identify inverted closed shells exactly like the m2 audit (same weld tolerance)
inv_by_obj = {}
for o in objs:
    comps = analyze_components(o, WELD_EPS)
    inv = inverted_poly_set(o, comps)
    if inv:
        inv_by_obj[o.name] = inv
print('SOLAR INVERTED_SHELLS_BY_OBJ', {k: len(v) for k, v in sorted(inv_by_obj.items())})
expect_inv = {'edge_light.001': 36, 'grid.004': 188, 'grid.005': 60, 'grid.006': 108,
              'grid.007': 152, 'panel.001': 2640, 'pylon': 88}
assert {k: len(v) for k, v in inv_by_obj.items()} == expect_inv, {k: len(v) for k, v in inv_by_obj.items()}

# ---- 2) flip inverted-only objects (winding + corner normals)
for name in ('edge_light.001', 'grid.005', 'grid.007', 'panel.001'):
    n = rebuild_flipped_only(by_name[name], inv_by_obj[name])
    print('SOLAR FLIP %-16s polys=%d' % (name, n))

# ---- 3) pylon: hidden shaft-top trim + flip the 2 strut-flange shells
moved, nflip = fix_pylon(by_name['pylon'], inv_by_obj['pylon'])
print('SOLAR PYLON moved_verts=%d flipped_polys=%d' % (moved, nflip))

# ---- 4) grid / grid.004: mitred beveled ring frame + verbatim backsheet
for name, s in (('grid', -1), ('grid.004', 1)):
    nb, nr = rebuild_frame_object(by_name[name], s, inv_by_obj.get(name, set()))
    print('SOLAR FRAME %-10s backsheet_polys=%d ring_faces=%d' % (name, nb, nr))

# ---- 5) grid.002 / grid.006: segmented horizontal busbars
for name, s in (('grid.002', -1), ('grid.006', 1)):
    nf = rebuild_busbar_object(by_name[name], s)
    print('SOLAR BUSBAR %-10s faces=%d' % (name, nf))

for o in objs:
    o.data.update()

# ---- 6) export (identical exporter settings to the m9 rebuild)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True, export_materials='EXPORT')
print('SOLAR_WROTE', OUT, os.path.getsize(OUT))
