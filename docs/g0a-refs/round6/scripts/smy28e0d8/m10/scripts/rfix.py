"""Shared helpers for the WP-M8 Blender fix scripts (import GLB, rebuild meshes with
rsbkit primitives in the original builder idiom, bake into the original node transform,
export GLB). Geometry is authored in world (Blender Z-up) coordinates exactly like the
original builder; when swapped into an existing node the verts are baked into that
node's local frame so the node translation/rotation stays byte-identical to the input.
"""
import os, sys, math, bpy, bmesh
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, 'tools', 'blender'))
import rsbkit
from rsbkit import (TAU, rbox, cyl, cone, torus, ball, band, empty, bevel, smooth_angle,
                    uv_cube, apply_mods, join, act, link)

TILE = {'steel': 2.5, 'gate_dark': 0.70, 'tap_iron': 0.40, 'drum_yellow': 0.42,
        'tap_soot': 0.55, 'tap_cast': 1.20, 'bar_cast': 0.56, 'bar_soot': 0.34,
        'bar_stripe': 0.24, 'bar_white': 0.55, 'dark_poly': 0.30, 'haz_orange': 0.30,
        'haz_band': 0.30}

def load(inp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=inp)
    bpy.context.view_layer.update()

def obj(name):
    o = bpy.data.objects.get(name)
    if o is None:
        raise KeyError('object not found: ' + name)
    return o

def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise KeyError('material not found: ' + name)
    return m

def finish_mesh(o, matname, tile=None, special_uv=None):
    """Assign one material, optional cube-projected UV at the field's metric tile."""
    m = material(matname)
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = 0
    if tile is not None:
        uv_cube(o, tile)
    if special_uv is not None:
        special_uv(o)
    return o

def prism(name, poly_xz, y0, y1):
    """Extrude a closed 2D profile [(x,z),...] (CCW seen from -Y) along Y."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in poly_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in poly_xz]
    n = len(poly_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    return o

def bevel_smooth(o, width, segs=1, angle=40):
    bevel(o, width, segs)
    smooth_angle(o, angle)
    return o

def clamp_deg(o, tile=None):
    """Clean zero-area faces / duplicate verts (degenerate triangle slivers from bevels)."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bm.to_mesh(me); bm.free(); me.update()
    return o

def swap_into(old, parts, matname, tile=None, special_uv=None, clean=False):
    """Bake the new part(s) (authored in world coords) into old's node-local frame and
    replace old's mesh. old keeps its name, parent, transform and scene position."""
    if not isinstance(parts, (list, tuple)):
        parts = [parts]
    for p in parts:
        apply_mods(p)
        if clean:
            clamp_deg(p)
    o = parts[0] if len(parts) == 1 else join(list(parts), old.name + '_new')
    apply_mods(o)
    if clean:
        clamp_deg(o)
    # bake transform: local_old = inv(M_old) @ M_new @ local_new
    M = old.matrix_world.inverted() @ o.matrix_world
    me = o.data
    for v in me.vertices:
        v.co = M @ v.co
    me.update()
    # assign material / UV AFTER baking (uv_cube uses local coords? no: cube_project uses
    # object-space coordinates — must be computed before transform, so callers pass parts
    # already materialised/UV'd through place().)
    oldname = old.data.name if old.data else old.name
    oldmesh = old.data
    old.data = me
    me.name = oldname
    bpy.data.objects.remove(o, do_unlink=True)
    if oldmesh.users == 0:
        bpy.data.meshes.remove(oldmesh)
    return old

def place(parts, matname, tile=None, special_uv=None, clean=False):
    """Material + metric UV for fresh rsbkit primitive(s); returns list."""
    if not isinstance(parts, (list, tuple)):
        parts = [parts]
    m = material(matname)
    for o in parts:
        o.data.materials.clear()
        o.data.materials.append(m)
        if tile is not None:
            uv_cube(o, tile)
        if special_uv is not None:
            special_uv(o)
    return list(parts)

def export_glb(outp):
    os.makedirs(os.path.dirname(os.path.abspath(outp)), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.context.scene.objects[0]
    rc = bpy.ops.export_scene.gltf(filepath=os.path.abspath(outp), export_format='GLB',
                                   use_selection=True, export_yup=True, export_apply=True)
    assert rc == {'FINISHED'}, rc
    print("EXPORTED", outp, os.path.getsize(outp))

def args():
    argv = sys.argv[sys.argv.index('--') + 1:]
    return argv[0], argv[1]

def edit_world_verts(o, fn):
    """Apply fn(world_co) -> new world_co (or None to leave) to every vertex."""
    me = o.data
    M = o.matrix_world
    Mi = M.inverted()
    n = 0
    for v in me.vertices:
        w = M @ v.co
        nw = fn(w)
        if nw is not None:
            v.co = Mi @ nw
            n += 1
    me.update()
    return n
