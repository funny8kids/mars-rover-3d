# lox_stand.glb repair: seat the valve chest valve, rebuild the mis-oriented branch pipes and
# their floating blind flanges; add valve stem + handwheel. Nodes/materials/textures untouched.
# Run: PYTHONHASHSEED=0 blender --background --python fix_lox_stand.py -- <in.glb> <out.glb>
import bpy, sys, math, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import glbpatch as GP
from rsb_build import (box, cyl, torus, tube_path, merge, make_object, extract_prims_world,
                       world_to_gltf_local, dedup_prim, extract_prims_world as epw)

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
J, BIN = GP.read_glb(SRC)
WM = GP.node_world_matrices(J)
name2node = {n.get('name'): i for i, n in enumerate(J['nodes'])}
MESH_OF = {n.get('name'): n['mesh'] for n in J['nodes'] if 'mesh' in n}
node_mat = {}
for n in J['nodes']:
    if 'mesh' in n:
        p = J['meshes'][n['mesh']]['primitives'][0]
        node_mat[n.get('name')] = J['materials'][p['material']]['name']
MATS = [m.get('name') for m in J['materials']]

def obj_world_bbox(ob):
    MW = np.array(ob.matrix_world)
    vs = np.array([MW[:3, :3] @ np.array(v.co) + MW[:3, 3] for v in ob.data.vertices])
    return vs.min(0), vs.max(0), vs

def shift_object_world(ob, fn):
    MW = np.array(ob.matrix_world); MWi = np.linalg.inv(MW)
    for v in ob.data.vertices:
        w = MW[:3, :3] @ np.array(v.co) + MW[:3, 3]
        q = fn(w)
        v.co = Vector(MWi[:3, :3] @ q + MWi[:3, 3])
    ob.data.update()

TILE = {'tap_iron': 0.40, 'tap_soot': 0.56, 'stand_hazard': 0.455, 'stand_cryo': 0.56, 'stand_cast': 1.6}

def finalize_uv(P, N, I, tile):
    """box-projected UVs per triangle corner (face-normal axis), deduplicated so shared
    vertices that need different UVs are split; returns (P, N, UV, I)."""
    tri = I.reshape(-1, 3)
    p = P[tri]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ax = np.argmax(np.abs(fn), axis=1)
    corner_uv = np.zeros((len(tri) * 3, 2))
    for t in range(len(tri)):
        ids = tri[t]
        if ax[t] == 0: u = np.stack([P[ids, 2], P[ids, 1]], axis=1) / tile
        elif ax[t] == 1: u = np.stack([P[ids, 0], P[ids, 2]], axis=1) / tile
        else: u = np.stack([P[ids, 0], P[ids, 1]], axis=1) / tile
        corner_uv[t * 3:(t + 1) * 3] = u
    corner_v = tri.reshape(-1)
    key = np.column_stack([corner_v, np.rint(corner_uv * 1e5).astype(np.int64)])
    uk, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[corner_v[first]], N[corner_v[first]], corner_uv[first], inv

def local_prims_to_gltf(ob, tile):
    """extract triangulated prims from an imported/modified object (mesh local = C * gltf-local)."""
    me = ob.data
    me.calc_loop_triangles()
    cn = me.corner_normals
    out = []
    for pr in epw(ob):
        pos = pr['pos']; nrm = pr['nrm']
        P, N, U, I = dedup_prim(pos @ GP.CINV.T, nrm @ GP.CINV.T, None, pr['idx'])
        P, N, UV, I = finalize_uv(P, N, I, tile)
        out.append(dict(pos=P, nrm=N, uv=UV, idx=I))
    return out

def rebuild_node(node_name, prims_gltf, tile=1.0):
    gp = [dict(mat=node_mat[node_name], pos=p['pos'], nrm=p['nrm'], uv=p.get('uv'), idx=p['idx']) for p in prims_gltf]
    J2, B2 = GP.set_mesh_prims(J, BIN, MESH_OF[node_name], gp)
    return J2, B2

def new_world_parts(node_name, parts, angle=40.0):
    ob = make_object(parts, angle=angle)
    prs = extract_prims_world(ob)
    bpy.data.objects.remove(ob, do_unlink=True)
    M = WM[name2node[node_name]]
    res = []
    for pr in prs:
        pos, nrm = world_to_gltf_local(pr['pos'], pr['nrm'], M)
        P, N, U, I = dedup_prim(pos, nrm, None, pr['idx'])
        P, N, UV, I = finalize_uv(P, N, I, TILE.get(node_mat[node_name], 1.0))
        res.append(dict(pos=P, nrm=N, uv=UV, idx=I))
    return res

# ---- 1. valve: lower 0.075 onto the manifold chest, add stem + handwheel ----
valve = bpy.data.objects['valve']
vmn, vmx, vv = obj_world_bbox(valve)
vc = (vmn + vmx) / 2
print('VALVE bbox', vmn.round(3), vmx.round(3))
shift_object_world(valve, lambda p: np.array([p[0], p[1], p[2] - 0.090]))
vz_top = vmx[2] - 0.090
stem_wheel = [
    cyl((vc[0], vc[1], vz_top - 0.02), (vc[0], vc[1], vz_top + 0.20), 0.035, 8),
    torus((vc[0], vc[1], vz_top + 0.22), (0, 0, 1), 0.145, 0.032, 14, 5),
    cyl((vc[0], vc[1], vz_top + 0.175), (vc[0], vc[1], vz_top + 0.245), 0.125, 10),
]
# merge existing valve mesh (already shifted) + new parts into one object
base_ob = valve
newob = make_object(stem_wheel, angle=40.0)
# combine: extract prims from both in world space
MW = np.array(valve.matrix_world)
me = valve.data
me.calc_loop_triangles()
# build combined via bmesh
import bmesh
bm = bmesh.new(); bm.from_mesh(valve.data)
MWi = np.linalg.inv(MW)
nmw = np.array(newob.matrix_world)
for v in newob.data.vertices:
    p = nmw[:3, :3] @ np.array(v.co) + nmw[:3, 3]
    bm.verts.new(Vector(MWi[:3, :3] @ p + MWi[:3, 3]))
bm.verts.ensure_lookup_table()
# add faces from newob (indexed)
newob.data.calc_loop_triangles()
voff = len(me.vertices)
for tri in newob.data.loop_triangles:
    vs = [voff + v for v in tri.vertices]
    try:
        f = bm.faces.new([bm.verts[i] for i in vs]); f.smooth = True
    except ValueError:
        pass
bm.to_mesh(me); bm.free(); me.update()
bpy.data.objects.remove(newob, do_unlink=True)
for o in bpy.context.selected_objects: o.select_set(False)
valve.select_set(True); bpy.context.view_layer.objects.active = valve
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
J, BIN = rebuild_node('valve', local_prims_to_gltf(valve, TILE['stand_hazard']))

# ---- 2. branch + blind flange geometry along the real branch axis ----
EX, EY = -2.5491175651550293, -5.098235130310059   # mana_chest centre (from node translations)
pa = math.atan2(EY, EX) + math.pi / 2
u = np.array([math.cos(pa), math.sin(pa), 0.0])
print('BRANCH pa', round(pa, 4), 'u', u.round(3))
for s, nm_branch, nm_blind in ((1, 'branch_+1', 'blind_+1'), (-1, 'branch_-1', 'blind_-1')):
    c0 = np.array([EX, EY, 0.45])
    # chest half-extent along u: chest is a 0.8 x 0.8 square, half diagonal 0.4*1.414 = 0.566 -> face at ~0.40
    p_chest = c0 + u * (0.40 * s)
    p_fl = c0 + u * (0.68 * s)
    pipe_parts = [cyl(p_chest - u * 0.06 * s, p_fl - u * 0.03 * s, 0.112, 14, caps=True),
                  cyl(p_chest, p_chest + u * 0.055 * s, 0.168, 14),          # weld neck collar
                  ]
    J, BIN = rebuild_node(nm_branch, new_world_parts(nm_branch, pipe_parts))
    fl_parts = [cyl(p_fl - u * 0.035 * s, p_fl + u * 0.035 * s, 0.1679, 14),  # blind flange disc
                cyl(p_fl - u * 0.05 * s, p_fl + u * 0.070 * s, 0.072, 8)]    # blind boss
    # 6 flange bolts around the flange
    a1 = np.array([-u[1], u[0], 0.0])
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        q = p_fl + a1 * (0.130 * math.cos(a)) + np.array([0, 0, 1.0]) * (0.130 * math.sin(a))
        fl_parts.append(cyl(q - u * 0.040 * s, q + u * 0.040 * s, 0.022, 6))
    J, BIN = rebuild_node(nm_blind, new_world_parts(nm_blind, fl_parts))

J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
print('LOXFIX bytes', os.path.getsize(OUT))
