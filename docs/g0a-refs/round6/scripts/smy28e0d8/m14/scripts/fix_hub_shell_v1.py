# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_shell_v1.glb — reassembled from the source hub
prefabs after applying the shared defect fixes (rsb_prefab_fixes.py).

The source hub_shell_v1 is literally the 12 prefabs placed by hub_layout.json
anchors/yaw and joined per material.  Rebuilding it with the fixed prefabs
removes every inherited prefab defect from the assembled room while keeping
exactly the 8 material primitives, node names, node transforms and world bbox.

Assembly fixes / notes:
 * hub_lounge anchor x moved -7.90 -> -8.00 so its back plane (local y=-1.0,
   art frame / art panel / sofa) sits on the wall face x=-9.0 instead of
   floating 7-10 cm off the wall and wainscot.
 * The bevel polish delivered in out/hub_*.glb is NOT applied here: the
   prop_kit vertex budget (30,000) leaves no headroom after the glTF
   import/join round-trip (a zero-bevel rebuild already exports 28.8k verts).
   All P0/P1 defect fixes are identical to the prefab repair scripts.
 * The 4 unrepaired prefabs (walls / planter / lights / duct) are used as-is.

Run:
  PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_shell_v1.py -- \
      docs/GDD-assets/hub out/hub_shell_v1.glb
"""
import os, sys, re, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector
import rsb_fix_kit as K
import rsb_prefab_fixes as F

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("usage: -- <src_hub_dir> <dst.glb>")
SRC_DIR = os.path.abspath(argv[0])
DST = os.path.abspath(argv[1])

# hub_layout.json anchors/yaw (m14: lounge x -7.90 -> -8.00 to seat on the wall)
LAYOUT = [
    ("hub_floor", (0.0, 0.0, 0.0), 0.0),
    ("hub_walls", (0.0, 0.0, 0.0), 0.0),
    ("hub_ceiling", (0.0, 0.0, 4.2), 0.0),
    ("hub_portal", (0.0, 6.15, 0.0), 0.0),
    ("hub_window", (-5.70, 6.15, 0.0), 0.0),
    ("hub_wayfind", (5.70, 6.15, 0.0), 0.0),
    ("hub_console", (0.0, -4.35, 0.0), 0.0),
    ("hub_lounge", (-8.00, 1.00, 0.0), -math.pi / 2),
    ("hub_storage", (-8.35, -4.20, 0.0), -math.pi / 2),
    ("hub_planter", (-5.70, 5.45, 0.0), math.pi),
    ("hub_lights", (0.0, 0.0, 4.2), 0.0),
    ("hub_duct", (0.0, 0.0, 4.2), 0.0),
]
MATERIAL_ORDER = ["hub_wall", "hub_deck", "hub_steel", "hub_amber", "hub_rubber",
                  "hub_warm", "hub_leaf", "hub_screen"]
I4 = Matrix.Identity(4)
canon = {}
groups = {}

# import all 12 prefabs in ONE scene; fix each prefab's fresh objects, then bake
K.reset()
imported_names = set(o.name for o in bpy.data.objects)
orig_get = K.get
for name, anchor, yaw in LAYOUT:
    path = os.path.join(SRC_DIR, name + ".glb")
    before = set(bpy.data.objects)
    K.load_glb(path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    new_meshes = [o for o in new_objs if o.type == "MESH"]
    new_map = {o.name: o for o in new_meshes}
    new_root = None
    for o in new_objs:
        if o.type == "EMPTY" and o.parent is None:
            new_root = o
    K.ACTIVE_ROOT = new_root
    K.get = lambda n, _m=new_map, _g=orig_get: _m.get(n) or _g(n)
    if name in F.FIXES:
        F.FIXES[name]()
    bpy.context.view_layer.update()   # make matrix_world of new fix_* objects valid
    K.get = orig_get
    K.ACTIVE_ROOT = None
    # fixes may add new mesh objects (already parented to new_root)
    new_objs = [o for o in bpy.data.objects if o not in before]
    new_meshes = [o for o in new_objs if o.type == "MESH"]
    M = Matrix.Translation(Vector(anchor)) @ Matrix.Rotation(yaw, 4, "Z")
    for o in new_meshes:
        if o.data.users > 1:
            o.data = o.data.copy()
        Mtotal = M @ o.matrix_world
        o.data.transform(Mtotal)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
        bm.normal_update()
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        o.parent = None
        o.matrix_world = I4.copy()
        o.matrix_basis = I4.copy()
        mats = []
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            base = re.sub(r"\.\d+$", "", m.name)
            if base not in canon:
                canon[base] = m
                m.name = base
            elif slot.material is not canon[base]:
                slot.material = canon[base]
            mats.append(canon[base].name)
        assert len(set(mats)) == 1, (o.name, mats)
        groups.setdefault(mats[0], []).append(o)
    print("PLACED", name, "objects", len(new_meshes))

root = bpy.data.objects.new("hub_shell_v1", None)
bpy.context.scene.collection.objects.link(root)
for mat in MATERIAL_ORDER:
    objs = groups.get(mat, [])
    if not objs:
        continue
    target = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=target, selected_objects=objs,
                                       selected_editable_objects=objs):
            bpy.ops.object.join()
    target.name = "hub_shell__" + mat
    target.data.name = "hub_shell__" + mat
    target.parent = root
    target.matrix_world = I4.copy()
    target.matrix_basis = I4.copy()
    target.data.materials.clear()
    target.data.materials.append(canon[mat])
    for p in target.data.polygons:
        p.material_index = 0
    print("JOINED", target.name, "polys", len(target.data.polygons))

for o in list(bpy.data.objects):
    if o.type == "EMPTY" and o is not root:
        bpy.data.objects.remove(o, do_unlink=True)

# replicate the baseline node local transforms (each joined primitive kept the
# origin of its first source object); mesh data is compensated so world
# geometry is unchanged and parity_node_transforms matches the baseline.
import json as _json, struct as _struct
from mathutils import Quaternion
_b = open(os.path.join(SRC_DIR, "hub_shell_v1.glb"), "rb").read()
_clen, _ = _struct.unpack("<II", _b[12:20])
_gj = _json.loads(_b[20:20 + _clen])
for _n in _gj["nodes"]:
    _nm = _n.get("name", "")
    if not _nm.startswith("hub_shell__"):
        continue
    _o = bpy.data.objects.get(_nm)
    if _o is None:
        continue
    if "matrix" in _n:
        _L = Matrix([_n["matrix"][j::4] for j in range(4)])
    else:
        _T = _n.get("translation", [0, 0, 0])
        _R = _n.get("rotation", [0, 0, 0, 1])
        _S = _n.get("scale", [1, 1, 1])
        _q = Quaternion((_R[3], _R[0], _R[1], _R[2]))
        _L = (Matrix.Translation(Vector(_T)) @ _q.to_matrix().to_4x4()
              @ Matrix.Diagonal(Vector(_S)).to_4x4())
    # glTF (Y-up) local matrix -> Blender (Z-up) local matrix
    _C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    _Lb = _C @ _L @ _C.inverted()
    _o.data.transform(_Lb.inverted())
    _o.matrix_world = _Lb
    _o.matrix_basis = _o.matrix_local
bpy.context.view_layer.update()

K.export(DST)
print("FIX_DONE hub_shell_v1 ->", DST,
      "objects", len([o for o in bpy.data.objects if o.type == "MESH"]))
