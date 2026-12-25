# Rebuild tank_farm.glb meshes (node names, hierarchy, transforms, materials unchanged).
# Run: PYTHONHASHSEED=0 blender --background --python fix_tank_farm.py -- <in.glb> <out.glb>
import bpy, sys, math, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import glbpatch as GP
from rsb_build import (box, cyl, lathe, torus, ring_band, tube_path, merge, make_object,
                       extract_prims_world, world_to_gltf_local, dedup_prim)

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
J, BIN = GP.read_glb(SRC)
WM = GP.node_world_matrices(J)
name2node = {n.get('name'): i for i, n in enumerate(J['nodes'])}
# baseline material of each node's mesh
node_mat = {}
for i, n in enumerate(J['nodes']):
    if 'mesh' in n:
        p = J['meshes'][n['mesh']]['primitives'][0]
        node_mat[n.get('name')] = J['materials'][p['material']]['name']
MESH_OF = {n.get('name'): n['mesh'] for n in J['nodes'] if 'mesh' in n}

Y0 = 0.5          # ground top
Y0S = 0.497       # support footprint sunk 3 mm into the slab (no coplanar z-fight)
def segs_for(R):  return 18 if R > 4.5 else 12

def build_tank(kind, x, z, R, H):
    """returns {nodename: parts-list} for one vertical tank at (x, z). Y-up frame."""
    n = segs_for(R); out = {}
    rim = 1.45 if kind == 'lox' else 1.30        # bottom head rim height
    depth = 0.55 if kind == 'lox' else 0.45      # bottom head dish depth
    yb = rim - depth
    c = (x, 0.0, z)
    # ---- body: shell + 2 stiffening rings
    body = [cyl((x, rim + 0.10, z), (x, H - 0.10, z), R, n, caps=True)]
    for yy in (rim + 0.26 * (H - rim), rim + 0.66 * (H - rim)):
        body.append(cyl((x, yy - 0.11, z), (x, yy + 0.11, z), R + 0.09, n))
    out[f'{kind}_X_body'] = body
    # ---- bottom head (dished)
    prof = [(0.0, yb)]
    for k in (1, 2, 3, 4):
        a = k / 4.0 * math.pi / 2
        prof.append((R * math.sin(a), yb + depth * (1 - math.cos(a))))
    prof += [(R, rim + 0.05), (0.0, rim + 0.05)]
    out[f'{kind}_X_cap_0'] = [lathe(c, prof, n)]
    # ---- top head (ellipsoidal, hemisphere)
    hh = 5.5 if kind == 'lox' else 3.5   # head height == R keeps baseline top (LOX 23.5 / CH4 15.5)
    hh = R
    prof = [(0.0, H - 0.05), (R, H - 0.05), (R, H)]
    for k in (1, 2, 3, 4):
        b = k / 4.0 * math.pi / 2
        prof.append((R * math.cos(b), H + hh * math.sin(b)))
    out[f'{kind}_X_cap_18' if kind == 'lox' else f'{kind}_X_cap_12'] = [lathe(c, prof, n)]
    # ---- support nodes
    fi = R * 0.62
    if kind == 'lox':
        legs = 6
        out[f'{kind}_X_leg_0'] = [ring_band(c, R - 0.62, R + 0.68, Y0S, rim, n)]                 # foundation ring
        sk = [cyl((x, rim - 0.03, z), (x, rim + 0.42, z), R + 0.07, n)]                       # skirt band
        for k in range(6):                                                                     # anchor bolts
            a = 2 * math.pi * (k + 0.5) / 6
            px, pz = x + (R + 0.38) * math.cos(a), z + (R + 0.38) * math.sin(a)
            sk.append(cyl((px, rim - 0.02, pz), (px, rim + 0.15, pz), 0.085, 6))
        out[f'{kind}_X_leg_1'] = sk
        out[f'{kind}_X_leg_2'] = ladder(x, z, R, 0.47, H + 0.02)
        out[f'{kind}_X_leg_3'] = platform(x, z, R, H, 4)
        out[f'{kind}_X_leg_4'] = manway(x, z, R, H + R * math.sqrt(1 - 0.42**2), R * 0.30)
        out[f'{kind}_X_leg_5'] = knees(x, z, R, H, 3)
    else:
        out[f'{kind}_X_leg_0'] = [ring_band(c, R - 0.55, R + 0.58, Y0S, rim, n),
                                  cyl((x, rim - 0.03, z), (x, rim + 0.36, z), R + 0.07, n)]
        out[f'{kind}_X_leg_1'] = platform(x, z, R, H, 4)
        out[f'{kind}_X_leg_2'] = ladder(x, z, R, 0.47, H + 0.02) + knees(x, z, R, H, 2)
        out[f'{kind}_X_leg_3'] = manway(x, z, R, H + R * math.sqrt(1 - 0.42**2), R * 0.28)
    # ---- pipe node: top nozzle + flange + cap, plus side outlet branch to the header
    y_top = H + R * 0.72
    pipe = [cyl((x + R * 0.28, H - 0.8, z), (x + R * 0.28, y_top + 0.55, z), R * 0.075, 8),
            cyl((x + R * 0.28, y_top + 0.50, z), (x + R * 0.28, y_top + 0.63, z), R * 0.14, 8)]
    yo = 3.2 if kind == 'lox' else 2.7
    dirx = -1.0 if x < 0 else 1.0
    xw = x + dirx * (R - 0.55)             # inside the shell wall
    xe = x + dirx * (R + 1.25)             # branch end
    rb = 0.34 if kind == 'lox' else 0.24
    pipe.append(cyl((x + dirx * (R - 0.02), yo, z), (x + dirx * (R + 0.10), yo, z), rb * 1.5, 8))
    if x < 0:
        # left column feeds the header: branch runs out and turns down
        xh = HEADER_X[kind]
        pipe.append(tube_path([(xw, yo, z), (xh, yo, z), (xh, HEADER_Y[kind] + 0.05, z)], rb, 8))
        pipe.append(cyl((xh, HEADER_Y[kind] + 0.10, z), (xh, HEADER_Y[kind] + 0.26, z), rb * 1.55, 8))
        pipe.append(cyl((xh, HEADER_Y[kind] + 0.08, z), (xh, HEADER_Y[kind] - 0.10, z), rb * 1.45, 8))
    else:
        # right column: outlet stub with a blind flange
        pipe.append(tube_path([(xw, yo, z), (xe, yo, z)], rb, 8))
        pipe.append(cyl((xe - 0.07 * dirx, yo, z), (xe + 0.06 * dirx, yo, z), rb * 1.5, 8))
    out[f'{kind}_X_pipe'] = pipe
    # ---- valve node: gate valve with handwheel on the branch
    xv = x + dirx * (R + 0.80)
    vb = 0.46 if kind == 'lox' else 0.34
    val = [cyl((xv - dirx * 0.30, yo, z), (xv + dirx * 0.30, yo, z), vb, 8),
           cyl((xv, yo + vb * 0.7, z), (xv, yo + vb * 0.7 + 0.54, z), 0.07, 6),
           torus((xv, yo + vb * 0.7 + 0.54, z), (0, 1, 0), vb * 1.05, 0.06, 8, 4),
           cyl((xv, yo + vb * 0.7 + 0.47, z), (xv, yo + vb * 0.7 + 0.61, z), vb * 0.38, 6)]
    out[f'{kind}_X_valve'] = val
    return out

def ladder(x, z, R, y0, y1, n_side=1):
    y0 = 0.47
    """straight service ladder on the +x side, standoff from the shell, with ties."""
    parts = []
    sx = x + R + 0.30
    half = 0.26
    L = y1 - y0
    for s in (-1, 1):
        parts.append(box((sx, y0 + L / 2, z + s * half), (0.055, L, 0.055)))
    nr = max(2, int(L / 0.85))
    for k in range(nr):
        y = y0 + (k + 0.5) * L / nr
        parts.append(box((sx, y, z), (0.04, 0.04, 2 * half)))
    for yt in (y0 + 0.5, y1 - 0.6):
        parts.append(box((x + R + 0.12, yt, z), (0.32, 0.06, 0.06)))
    return parts

def platform(x, z, R, H, tj=6):
    """ring platform at shell top with posts and top rail."""
    parts = []
    c = (x, 0, z)
    ro = R + 1.15
    parts.append(ring_band(c, R - 0.12, ro, H - 0.04, H + 0.05, 20))
    for k in range(tj):
        a = 2 * math.pi * (k + 0.5) / tj
        px, pz = x + (ro - 0.06) * math.cos(a), z + (ro - 0.06) * math.sin(a)
        parts.append(box((px, H + 0.54, pz), (0.07, 1.08, 0.07)))
    parts.append(torus((x, H + 1.08, z), (0, 1, 0), ro - 0.06, 0.035, 14, 4))
    return parts

def knees(x, z, R, H, k):
    """diagonal bracket tubes from the shell up to the platform underside."""
    parts = []
    for i in range(k):
        a = 0.42 * (1 if i % 2 == 0 else -1) + (0.0 if i < 2 else math.pi)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (x + (R - 0.25) * ca, H - 0.62, z + (R - 0.25) * sa)
        p1 = (x + (R + 0.75) * ca, H - 0.06, z + (R + 0.75) * sa)
        parts.append(tube_path([p0, p1], 0.055, 6))
    return parts

def manway(x, z, R, ytop, r):
    """top-head manway: collar, cover, bolt ring (on the +z meridian, clear of the vent nozzle)."""
    px, pz = x, z + R * 0.42
    parts = [cyl((px, ytop - 0.55 * R, pz), (px, ytop + 0.16, pz), r, 8),
             cyl((px, ytop + 0.12, pz), (px, ytop + 0.235, pz), r * 1.18, 8)]
    for k in range(4):
        a = 2 * math.pi * k / 4
        qx, qz = px + r * 0.95 * math.cos(a), pz + r * 0.95 * math.sin(a)
        parts.append(cyl((qx, ytop + 0.145, qz), (qx, ytop + 0.240, qz), 0.045, 4))
    return parts

HEADER_X = {'lox': -32.0, 'ch4': -16.5}
HEADER_Y = {'lox': 1.40, 'ch4': 1.40}
HEADER_R = {'lox': 0.42, 'ch4': 0.30}

def header_parts(x, r, z0, z1, nseg=10, flanges=None, sleeve=None):
    yh = HEADER_Y['lox']
    parts = [cyl((x, yh, z0), (x, yh, z1), r, nseg)]
    for zz in flanges:
        parts.append(cyl((x, yh, zz - 0.06), (x, yh, zz + 0.06), r * 1.42, nseg))
    for zz in np.arange(z0 + 4.5, z1 - 3.0, 10.0):
        parts.append(box((x, (Y0S + yh) / 2, zz), (0.55, yh - Y0S + 0.08, 0.9)))
        parts.append(box((x, yh - r - 0.03, zz), (0.95, 0.08, 1.0)))
    if sleeve:
        parts.append(cyl((x, yh, sleeve[0]), (x, yh, sleeve[1]), r * 1.45, 10))
    return parts

def buffer_parts(zb):
    """horizontal buffer vessel along X at (0, 3.35, zb) as ONE closed lathe capsule,
    two stiffener rings, two saddle piers with straps."""
    yc, R, half = 3.35, 2.45, 3.4
    prof = [(0.0, -(half + R))]
    for t in (67.5, 45, 22.5):
        tr = math.radians(t)
        prof.append((R * math.cos(tr), -half - R * math.sin(tr)))
    prof.append((R, -half))
    prof.append((R, half))
    for t in (22.5, 45, 67.5):
        tr = math.radians(t)
        prof.append((R * math.cos(tr), half + R * math.sin(tr)))
    prof.append((0.0, half + R))
    body = [lathe((0, yc, zb), prof, 16, axis='x')]
    for sx in (-2.1, 2.1):
        body.append(torus((sx, yc, zb), (1, 0, 0), R + 0.05, 0.09, 10, 4))
    saddles = {}
    for key, sx in (('-2.6666666666666665', -2.8), ('2.6666666666666665', 2.8)):
        pr = [box((sx, Y0S + 0.90, zb), (0.95, 1.60, 3.70)),
              torus((sx, yc, zb), (1, 0, 0), R + 0.06, 0.10, 10, 4),
              box((sx, Y0S + 0.06, zb), (1.35, 0.12, 4.10))]
        saddles[key] = pr
    return body, saddles

# ---- build all node geometry ----
GEO = {}
# ground slab covers tanks + headers; overall bbox unchanged (x +-40, z -35..45, y 0..0.5)
GEO['ground'] = [box((0, 0.25, 5.0), (80.0, 0.5, 80.0))]
for kind, R, H, xs, zs in (('lox', 5.5, 18.0, (-25.0, 25.0), (-15.0, 5.0, 25.0)),
                           ('ch4', 3.5, 12.0, (-10.0, 10.0), (-20.0, 0.0, 20.0))):
    idx = 0
    for x in xs:
        for z in zs:
            per = build_tank(kind, x, z, R, H)
            for k, v in per.items():
                GEO[k.replace('_X_', f'_{idx}_')] = v
            idx += 1
for i, zb in enumerate((-25.0, 25.0)):
    body, saddles = buffer_parts(zb)
    GEO[f'buffer_{i}_body'] = body
    for k, v in saddles.items():
        GEO[f'buffer_{i}_saddle_{k}'] = v
GEO['lox_header_0'] = header_parts(HEADER_X['lox'], HEADER_R['lox'], -35.0, 5.05, 10,
                                   flanges=[-34.8, -22.0, -10.0, 2.0, 4.80], sleeve=(4.95, 5.15))
GEO['lox_header_1'] = header_parts(HEADER_X['lox'], HEADER_R['lox'], 4.98, 45.0, 12,
                                   flanges=[5.30, 13.0, 21.0, 29.0, 37.0, 44.80])
GEO['ch4_header'] = header_parts(HEADER_X['ch4'], HEADER_R['ch4'], -20.0, 20.0, 10,
                                 flanges=[-19.8, -10.0, 0.0, 10.0, 19.8])

# ---- extract, convert, patch ----
missing = [n for n in MESH_OF if n not in GEO]
extra = [n for n in GEO if n not in MESH_OF]
print('NODES geo', len(GEO), 'missing', missing[:5], 'extra', extra[:5])
tot_tris = 0; tot_verts = 0; TFCOST = {}
bbmin = np.array([1e9] * 3); bbmax = np.array([-1e9] * 3)
for name, mesh_index in MESH_OF.items():
    mat = node_mat[name]
    ob = make_object(GEO[name], angle=38.0)
    prims = extract_prims_world(ob)
    bpy.data.objects.remove(ob, do_unlink=True)
    M = WM[name2node[name]]
    gp = []
    for pr in prims:
        pos, nrm = world_to_gltf_local(pr['pos'], pr['nrm'], M)
        P, N, U, I = dedup_prim(pos, nrm, None, pr['idx'])
        gp.append(dict(mat=mat, pos=P, nrm=N, uv=None, idx=I))
        # world bbox from local: local->world
        wpos = pr['pos']
        bbmin = np.minimum(bbmin, wpos.min(axis=0)); bbmax = np.maximum(bbmax, wpos.max(axis=0))
        tot_tris += len(I) // 3; tot_verts += len(P)
        if os.environ.get('TF_DEBUG'):
            wmn = pr['pos'].min(axis=0); wmx = pr['pos'].max(axis=0)
            if wmn[1] < 0.495 or wmx[2] > 45.01 or wmn[2] < -35.01 or wmx[0] > 40.01 or wmn[0] < -40.01:
                print('OOB', name, np.round(wmn,3).tolist(), np.round(wmx,3).tolist())
            TFCOST[name] = len(I)//3
    J, BIN = GP.set_mesh_prims(J, BIN, mesh_index, gp)
J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
if os.environ.get('TF_DEBUG'):
    print('COST top', sorted(TFCOST.items(), key=lambda kv: -kv[1])[:12]); print('COST sum', sum(TFCOST.values()))
print('TANKFARM tris', tot_tris, 'verts', tot_verts, 'bbox', np.round(bbmin, 3).tolist(), np.round(bbmax, 3).tolist(), 'bytes', os.path.getsize(OUT))
