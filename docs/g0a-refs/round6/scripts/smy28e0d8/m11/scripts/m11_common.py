# Shared Blender helpers for m11 rebuilds (crystal / rock_cluster / rim_rock).
# Imported by scripts/build_*.py inside Blender.
import bpy, bmesh, math, os, sys, time
from mathutils import Vector, Matrix

def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)

def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def mesh_obj(name, verts, faces, mat=None, mesh_name=None, smooth='flat'):
    """Build an object from python data. smooth: 'flat' | (deg, angle) smooth-by-angle via sharp edges | 'smooth'."""
    me = bpy.data.meshes.new(mesh_name or name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    me.validate(verbose=False)
    if mat is not None:
        me.materials.append(mat)
    if smooth == 'flat':
        me.shade_flat()
    elif smooth == 'smooth':
        me.shade_smooth()
    else:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth[1]))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob

def uv_cube(o, size):
    activate(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    return o

def export_glb(objs, path):
    """Export exactly `objs` (with children) to a GLB, with rc/size/freshness checks."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    t0 = time.time() - 2.0
    bpy.ops.object.select_all(action='DESELECT')
    def sel(o):
        o.select_set(True)
        for c in o.children:
            sel(c)
    for o in objs:
        sel(o)
    bpy.context.view_layer.objects.active = objs[0]
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                                   export_yup=True, export_apply=True)
    size = os.path.getsize(path) if os.path.exists(path) else -1
    fresh = os.path.exists(path) and os.path.getmtime(path) >= t0
    if rc != {'FINISHED'} or size <= 0 or not fresh:
        print("M11_EXPORT_FAILED", path, rc, size, fresh)
        raise SystemExit(1)
    print("M11_EXPORTED %s bytes=%d" % (path, size))
    return size

class Shells:
    """Accumulates closed shells as (verts, faces) with guaranteed outward winding (positive volume)."""
    def __init__(self):
        self.verts = []
        self.faces = []
        self.shell_of_face = []
        self.nshell = 0

    def add(self, verts, faces, flip_if_needed=True):
        verts = [tuple(float(c) for c in v) for v in verts]
        faces = [tuple(int(i) for i in f) for f in faces]
        vol = 0.0
        for f in faces:
            p0 = verts[f[0]]
            for k in range(1, len(f) - 1):
                p1 = verts[f[k]]; p2 = verts[f[k + 1]]
                vol += (p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
                        + p0[1] * (p1[2] * p2[0] - p1[0] * p2[2])
                        + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0])) / 6.0
        if flip_if_needed and vol < 0:
            faces = [tuple(reversed(f)) for f in faces]
        base = len(self.verts)
        self.verts.extend(verts)
        self.faces.extend(tuple(base + i for i in f) for f in faces)
        self.shell_of_face.extend([self.nshell] * len(faces))
        self.nshell += 1
        return base

    def data(self):
        return self.verts, self.faces

def fit_box(verts, target_min, target_max, axes=(0, 1, 2)):
    """Affine per-axis fit so the vertex bbox equals [target_min, target_max] on `axes`."""
    vs = [list(map(float, v)) for v in verts]
    for ax in axes:
        lo = min(v[ax] for v in vs); hi = max(v[ax] for v in vs)
        span = hi - lo
        if span < 1e-12:
            continue
        sc = (target_max[ax] - target_min[ax]) / span
        for v in vs:
            v[ax] = target_min[ax] + (v[ax] - lo) * sc
    return [tuple(v) for v in vs]


def fit_params(verts, target_min, target_max, axes=(0, 1, 2)):
    """Global per-axis affine fit parameters; apply with fit_apply so every shell moves together."""
    lo = [0.0, 0.0, 0.0]; sc = [1.0, 1.0, 1.0]
    for ax in axes:
        a = min(v[ax] for v in verts); b = max(v[ax] for v in verts)
        lo[ax] = a
        sc[ax] = (target_max[ax] - target_min[ax]) / (b - a) if b - a > 1e-12 else 1.0
    return (lo, sc, target_min)

def fit_apply(v, params):
    lo, sc, tmin = params
    return (tmin[0] + (v[0] - lo[0]) * sc[0],
            tmin[1] + (v[1] - lo[1]) * sc[1],
            tmin[2] + (v[2] - lo[2]) * sc[2])
