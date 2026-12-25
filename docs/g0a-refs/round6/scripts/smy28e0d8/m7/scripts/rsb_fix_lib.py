"""Shared Blender helpers for WP-M5 geometry fixes (headless Blender 5.2)."""
import bpy
import bmesh
import math
import os
from mathutils import Vector


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path, import_shading='FLAT', merge_vertices=False)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.has_custom_normals:
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
            o.select_set(False)


def obj(name):
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH':
        raise RuntimeError('missing mesh object ' + name)
    return o


def has_identity_rot(o):
    m = o.matrix_world.to_3x3()
    for r in range(3):
        for c in range(3):
            if abs(m[r][c] - (1.0 if r == c else 0.0)) > 1e-5:
                return False
    return True


def begin(o):
    assert has_identity_rot(o), 'object has rotation: ' + o.name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    return bm


def finish(o, bm):
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def clean_bmesh(bm, weld_dist=1e-4):
    """Weld coincident verts, drop duplicate faces, dissolve degenerate edges/faces."""
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=weld_dist)
    bm.verts.index_update()
    bm.faces.index_update()
    seen = {}
    dup = []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            dup.append(f)
        else:
            seen[key] = f
    if dup:
        bmesh.ops.delete(bm, geom=dup, context='FACES_ONLY')
    # collapse tiny edges / zero-area faces
    deg_edges = [e for e in bm.edges if e.calc_length() < 1e-5]
    if deg_edges:
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=list(bm.edges))
    dead = [f for f in bm.faces if f.calc_area() < 1e-10]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if _is_closed_comp_face(bm, f)]) if False else None
    bm.verts.index_update()
    bm.faces.index_update()
    return len(dup), len(dead)


def _is_closed_comp_face(bm, f):
    return False


def components(bm):
    """Connected face components (linked through shared vertices)."""
    bm.faces.index_update()
    seen = set()
    comps = []
    for f in bm.faces:
        if f.index in seen:
            continue
        comp = [f]
        seen.add(f.index)
        i = 0
        while i < len(comp):
            g = comp[i]
            i += 1
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        comp.append(h)
        comps.append(comp)
    return comps


def comp_world_bbox(o, faces):
    M = o.matrix_world
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for f in faces:
        for v in f.verts:
            w = M @ v.co
            for k in range(3):
                mn[k] = min(mn[k], w[k])
                mx[k] = max(mx[k], w[k])
    return tuple(mn), tuple(mx)


def comp_center_size(o, faces):
    mn, mx = comp_world_bbox(o, faces)
    c = tuple((mn[k] + mx[k]) * 0.5 for k in range(3))
    s = tuple(mx[k] - mn[k] for k in range(3))
    return c, s


def match_comps(o, comps, center=None, size=None, tol=0.05, size_tol=0.03, pred=None):
    out = []
    for c in comps:
        cc, ss = comp_center_size(o, c)
        if center is not None:
            if any(abs(cc[k] - center[k]) > tol for k in range(3)):
                continue
        if size is not None:
            if any(abs(ss[k] - size[k]) > size_tol for k in range(3)):
                continue
        if pred is not None and not pred(c, cc, ss):
            continue
        out.append(c)
    return out


def translate_comp(o, faces, delta):
    """Translate all verts of the given faces by delta (world == local, rot identity)."""
    d = Vector(delta)
    verts = set()
    for f in faces:
        for v in f.verts:
            verts.add(v)
    for v in verts:
        v.co = v.co + d


def delete_comp(bm, faces):
    bmesh.ops.delete(bm, geom=list(faces), context='FACES')


def reproject(o, bm, bm_fn):
    """Run a builder that creates verts/faces in bm (already built on object); return new faces."""
    before = set(bm.faces)
    bm_fn(bm)
    bm.faces.index_update()
    return [f for f in bm.faces if f not in before]


def mat_index(o, name):
    for i, m in enumerate(o.data.materials):
        if m and m.name == name:
            return i
    raise RuntimeError('material %s not on %s (have %s)' % (name, o.name, [m.name for m in o.data.materials]))


def add_poly(o, bm, mat_name, verts, faces, smooth=False):
    mi = mat_index(o, mat_name)
    vs = [bm.verts.new(Vector(v)) for v in verts]
    out = []
    for f in faces:
        try:
            face = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        face.material_index = mi
        face.smooth = smooth
        out.append(face)
    return out


# ---------- primitive builders (return verts, faces) ----------

def chamfer_box(cx, cy, cz, w, d, h, f=0.0):
    a, b = w * 0.5, d * 0.5
    f = min(f, a * 0.45, b * 0.45)
    if f <= 1e-6:
        corners = [(a, b), (-a, b), (-a, -b), (a, -b)]
    else:
        corners = [(a - f, b), (-a + f, b), (-a, b - f), (-a, -b + f),
                   (-a + f, -b), (a - f, -b), (a, -b + f), (a, b - f)]
    n = len(corners)
    verts = [(cx + x, cy + y, cz - h * 0.5) for x, y in corners] + \
            [(cx + x, cy + y, cz + h * 0.5) for x, y in corners]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return verts, faces


def revolve_closed(cx, cy, profile_rz, n=24, phase=0.0):
    """Closed profile (r,z) revolved around Z axis at (cx,cy): torus-like quad shell."""
    verts = []
    for r, z in profile_rz:
        for i in range(n):
            a = phase + i * math.tau / n
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    m = len(profile_rz)
    faces = []
    for k in range(m):
        k2 = (k + 1) % m
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, k2 * n + j, k2 * n + i))
    return verts, faces


def lathe_solid(profile_zr, n=24, cx=0.0, cy=0.0, phase=0.0):
    """Solid of revolution around Z: profile [(z, r), ...] from bottom to top, capped."""
    verts = []
    for z, r in profile_zr:
        for i in range(n):
            a = phase + i * math.tau / n
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    m = len(profile_zr)
    faces = []
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((m - 1) * n, m * n)))
    return verts, faces


def lathe_axis(p0, p1, profile_tr, n=12, phase=0.0):
    """Solid of revolution around the axis p0->p1. profile_tr = [(t, r)] with t metres from p0."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    axis = (p1 - p0)
    L = axis.length
    axis = axis / L
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    verts = []
    for t, r in profile_tr:
        c = p0 + axis * t
        for i in range(n):
            a = phase + i * math.tau / n
            p = c + u * (r * math.cos(a)) + w * (r * math.sin(a))
            verts.append(tuple(p))
    m = len(profile_tr)
    faces = []
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((m - 1) * n, m * n)))
    return verts, faces


# ---------- round-component smoothing ----------

def _dihedral(e):
    try:
        return e.calc_face_angle(0.0)
    except Exception:
        return 0.0


def smooth_round_components(bm, ring_tol=0.03, sharp_angle_deg=70.0, min_ring=6):
    """Detect revolution-like components (all verts on >=2 coaxial circular rings)
    and shade them smooth; keep sharp edges where dihedral > sharp_angle."""
    import numpy as np
    comps = components(bm)
    n_smooth_comps = 0
    sharp = math.radians(sharp_angle_deg)
    for comp in comps:
        vset = []
        for f in comp:
            for v in f.verts:
                vset.append(v)
        vset = list(set(vset))
        if len(vset) < 6:
            continue
        P = np.array([tuple(v.co) for v in vset], dtype=np.float64)
        c = P.mean(0)
        Q = P - c
        cov = Q.T @ Q
        evals, evecs = np.linalg.eigh(cov)
        is_round = False
        for ax in (np.argmax(evals), np.argmin(evals)):
            axis = evecs[:, ax]
            t = Q @ axis
            radial_vec = Q - np.outer(t, axis)
            rad = np.linalg.norm(radial_vec, axis=1)
            order = np.argsort(t)
            clusters = []
            cur = [order[0]]
            for idx in order[1:]:
                if abs(t[idx] - t[cur[-1]]) <= 0.0025:
                    cur.append(idx)
                else:
                    clusters.append(cur)
                    cur = [idx]
            clusters.append(cur)
            good = 0
            big = 0
            nring = 0
            for cl in clusters:
                if len(cl) < min_ring:
                    continue
                big += len(cl)
                nring += 1
                r = rad[cl]
                mean_r = r.mean()
                if mean_r < 1e-4:
                    good += len(cl)
                    continue
                cv = r.std() / mean_r
                if cv < ring_tol:
                    good += len(cl)
            if big > 0 and good >= 0.7 * len(vset) and nring >= 2:
                is_round = True
                break
        if not is_round:
            continue
        n_smooth_comps += 1
        for f in comp:
            f.smooth = True
        for f in comp:
            for e in f.edges:
                ang = _dihedral(e)
                if ang > sharp or len(e.link_faces) != 2:
                    e.smooth = False
                else:
                    e.smooth = True
    return n_smooth_comps


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True,
                                   export_texcoords=False, export_animations=False,
                                   export_extras=True, export_cameras=False)
    if 'FINISHED' not in rc:
        raise RuntimeError('glTF export failed')
    return os.path.getsize(path)


def weld_dedupe(bm, weld_dist=1e-4):
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=weld_dist)
    bm.verts.index_update()
    bm.faces.index_update()
    seen = {}
    dup = []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            dup.append(f)
        else:
            seen[key] = f
    if dup:
        bmesh.ops.delete(bm, geom=dup, context='FACES_ONLY')
    bm.verts.index_update()
    bm.faces.index_update()
    return len(dup)


def drop_degenerate(bm):
    deg_edges = [e for e in bm.edges if e.calc_length() < 1e-5]
    if deg_edges:
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=list(bm.edges))
    dead = [f for f in bm.faces if f.calc_area() < 1e-10]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.verts.index_update()
    bm.faces.index_update()
    return len(dead)
