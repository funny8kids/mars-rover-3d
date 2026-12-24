# a4kit — shared helpers for the A4 cargo-pod + winch Blender builders.
#
# Conventions inherited from the repo's tools/blender/rsbkit.py and build_crate.py:
#   * metres, Blender Z up, -Y = vehicle nose (exports to glTF +Z), +Y = vehicle tail.
#   * every PBR field is UV-mapped in the field's own metre scale via rsbkit.uv_cube.
#   * RSB_OUT is the only export target; the shipped public/assets/*.glb are never written.
#
# Local frame of both modules: origin at the m4 hardpoint datum (the point the vehicle
# hardpoint Empty sits at, see GDD-RigLab.md §8.3); +Z up, -Y forward.  The module
# therefore drops onto hp_bed / hp_front with identity rotation, position = hardpoint.
import os, sys, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TOOLS = os.path.join(REPO, "tools", "blender")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import bpy, bmesh
from mathutils import Vector
import rsbkit
from rsbkit import (TAU, mat, mat_pbr, mat_decal, textures, img, uv_cube, rbox, ball, cyl,
                    cone, torus, empty, purge, export, bool_op, smooth_angle, bevel,
                    mesh_obj, solidify, join, apply_mods, crash_guard)

# ── texture manifests: the repo's forged fields + our two decal sheets ──
KIT = textures()                                    # /tmp/rsb_tex/manifest.json
with open(os.path.join(HERE, "tex", "manifest_a4.json")) as _f:
    A4TEX = json.load(_f)

# PBR fields used by both modules: key -> (material name, metallic, tile m)
FIELDS = {
    "crew_paint": ("a4_crew_paint", 0.05, KIT["crew_paint"]["v_m"]),
    "crew_frame": ("a4_crew_frame", 0.38, KIT["crew_frame"]["v_m"]),
    "tap_iron":   ("a4_tap_iron",   0.86, KIT["tap_iron"]["v_m"]),
    "drum_yellow": ("a4_drum_yellow", 0.08, KIT["drum_yellow"]["v_m"]),
}

MATS = {}
TILES = {}


def init_materials(extra_flat=True):
    """Create the shared PBR palette once per Blender process (name-stable across runs)."""
    for key, (name, metal, tile) in FIELDS.items():
        d = KIT[key]
        MATS[key] = mat_pbr(name, d["maps"], rough=1.0, metal=metal)
        TILES[key] = tile
    if extra_flat:
        # moulded rubber / gasket + a small emissive status strip (no image maps)
        MATS["emissive"] = mat("a4_emissive_led", (0.10, 0.78, 1.0), rough=0.25, metal=0.0,
                               emis=(0.10, 0.78, 1.0), estr=2.2)
        MATS["amber"] = mat("a4_emissive_amber", (1.0, 0.46, 0.05), rough=0.25, metal=0.0,
                            emis=(1.0, 0.46, 0.05), estr=1.8)
    return MATS


def init_decals():
    """One shared RGBA atlas => one material (a4_decal) across both modules."""
    dec = mat_decal("a4_decal", A4TEX["atlas"]["maps"], rough=0.42, metal=0.0)
    for key in ("cargo_decal", "winch_decal"):
        MATS[key] = dec
    return MATS


class Bundle:
    """Collect parts per material and join each material bucket into one mesh.

    One joined mesh per material = one glTF primitive per material = the draw count the
    GLB costs; keeping the buckets explicit makes that number auditable from the build.
    """

    def __init__(self):
        self.groups = {}

    def add(self, o, key, uv=None):
        if key in MATS:
            o.data.materials.clear()
            o.data.materials.append(MATS[key])
        if key in FIELDS and uv is not False:
            uv_cube(o, TILES[key])
        elif key in ("cargo_decal", "winch_decal"):
            pass  # authored UVs; never cube-project a decal
        self.groups.setdefault(key, []).append(o)
        return o

    def finish(self, root):
        out = []
        for key, objs in self.groups.items():
            o = objs[0] if len(objs) == 1 else join(objs, "%s_mesh" % key)
            o.name = "%s_mesh" % key
            # Bake the active object's transform into the mesh: every exported node then
            # has an identity transform and world-space vertices, so an AABB of the mesh
            # is exact (preview framing, BVH and runtime Box3 all agree with the datum).
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bpy.ops.object.select_all(action='DESELECT')
            o.parent = root
            out.append(o)
        return out


def plain_box(name, sx, sy, sz, loc, m_key=None, rot=(0, 0, 0)):
    """Un-bevelled 12-triangle box for tiny parts (LED bars, labels, thin plates)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    o = mesh_obj(name, bm, MATS.get(m_key) if m_key in MATS else None, shade=30)
    o.location = loc
    o.rotation_euler = rot
    return o


def bolt(name, loc, axis="Z", r=0.012, h=0.014, m_key="tap_iron", sides=6):
    """Low-poly hex bolt head; axis is the cylinder axis in world space."""
    rot = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
    o = cyl(name, r, h, loc, MATS.get(m_key), rot=rot, verts=sides, br=0.0)
    return o


def tube(name, pts, r, m_key=None, verts=6, steps=1):
    """Round sweep along a polyline — winch cable, J-hook, grab rails."""
    from rsbkit import limb
    o = limb(name, pts, r, m=None, steps=steps, verts=verts, cap=True, shade=44)
    if m_key in MATS:
        o.data.materials.append(MATS[m_key])
    return o


def decal_quad(name, center, facing, w, h, m_key):
    """Single planar decal card with authored 1:1 UVs, offset just off the host face.

    facing: 'X+' / 'X-' / 'Y-' / 'Y+'.  Text reads left-to-right from a viewer standing on
    that side, V is up (Blender image origin bottom-left).
    """
    cx, cy, cz = center
    u0, v0, u1, v1 = A4TEX[m_key]["uv"]
    if facing == "X+":
        verts = [(cx, cy - w / 2, cz - h / 2), (cx, cy + w / 2, cz - h / 2),
                 (cx, cy + w / 2, cz + h / 2), (cx, cy - w / 2, cz + h / 2)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    elif facing == "X-":
        verts = [(cx, cy + w / 2, cz - h / 2), (cx, cy - w / 2, cz - h / 2),
                 (cx, cy - w / 2, cz + h / 2), (cx, cy + w / 2, cz + h / 2)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    elif facing == "Y-":
        verts = [(cx - w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz - h / 2),
                 (cx + w / 2, cy, cz + h / 2), (cx - w / 2, cy, cz + h / 2)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    elif facing == "Y+":
        verts = [(cx + w / 2, cy, cz - h / 2), (cx - w / 2, cy, cz - h / 2),
                 (cx - w / 2, cy, cz + h / 2), (cx + w / 2, cy, cz + h / 2)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        raise ValueError(facing)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in enumerate(uvs):
        uvl.data[li].uv = uv
    o = rsbkit.link(bpy.data.objects.new(name, me))
    o.data.materials.append(MATS[m_key])
    return o


def loft_rings(name, sections, m_key=None, cap=True, shade=34):
    """Closed loft through a list of rings (each ring = list of (x,y,z) in order).

    Used for the cargo pod's two-tone clamshell: the cross-section is authored once and
    swept along +Y with tapered end stations, so the pod has real formed shoulders and
    chamfered ends rather than a stack of boxes.
    """
    bm = bmesh.new()
    rows = [[bm.verts.new(Vector(p)) for p in ring] for ring in sections]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap:
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
    o = mesh_obj(name, bm, MATS.get(m_key), shade=shade)
    return o


def scale_ring(ring, sy):
    """Taper a cross-section ring (x,z) about x=0, z=0 for an end station at y=sy."""
    return [(x, sy, z) for x, z in ring]


def dims_report(objs):
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH':
            continue
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def tri_count(objs):
    n = 0
    for o in objs:
        if o.type == 'MESH':
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n
