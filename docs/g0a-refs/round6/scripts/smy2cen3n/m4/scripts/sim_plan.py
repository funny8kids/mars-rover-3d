import sys, json, collections
import numpy as np
sys.path.insert(0, '.ultramath/smy2cen3n/m4/scripts')
import glbsol

GLB = sys.argv[1] if len(sys.argv) > 1 else '.scratch/latest/sol_districts.glb'
j, meshes = glbsol.load_glb(GLB)
for name, m in meshes.items():
    cid, _ = glbsol.components(m); m['cid'] = cid; m['st'] = glbsol.comp_stats(m, cid)

base_all = glbsol.poly_coplanar_pairs(meshes, only_visible=False, group=True)
base_pairs = [p for p in base_all if p['visible']]
size = 20.612
step = max(1e-3, size * 0.0005)
def bucket(d): return round(d / step)
def pairs_by_comp(pairs, obj, other):
    out = collections.defaultdict(list)
    for p in pairs:
        if p['a'] == obj and p['b'] == other:
            ci = int(meshes[obj]['cid'][p['ti_a']]); oi = int(meshes[other]['cid'][p['ti_b']])
        elif p['b'] == obj and p['a'] == other:
            ci = int(meshes[obj]['cid'][p['ti_b']]); oi = int(meshes[other]['cid'][p['ti_a']])
        else:
            continue
        out[ci].append((p['normal'], p['plane_d'], p['area'], p['a'], p['b'], oi))
    return out

moves = {}
notes = []
# ---------- 1. hab_wire core slabs raised 4 mm (wire top is already 1.5mm proud of stone) ----------
wi = pairs_by_comp(base_pairs, 'hab_wire', 'hab_stone')
for ci, lst in wi.items():
    s = meshes['hab_wire']['st'][ci]
    if s['size'][0] > 9.0 and s['size'][1] > 3.0:
        moves[('hab_wire', ci)] = np.array([0, 0, 0.004])
        notes.append(f"hab_wire#{ci}: dz=+4mm top {s['max'][2]:.4f}->{s['max'][2]+0.004:.4f} bucket {bucket(s['max'][2])}->{bucket(s['max'][2]+0.004)}")
# ---------- 2. window glass panes recessed in Y ----------
def plan_windows(module):
    glass = module + '_glass'; stone = module + '_stone'
    gb = pairs_by_comp(base_pairs, glass, stone)
    for ci, lst in gb.items():
        sel = [t for t in lst if abs(abs(t[0][1]) - 1.0) < 1e-6]
        if not sel: continue
        m = meshes[glass]; tris = m['tris'][m['cid'] == ci]
        vidx = np.unique(tris); ys = m['v'][vidx][:, 1]
        ymin, ymax = float(ys.min()), float(ys.max())
        stone_d = sorted(set(round(t[1], 4) for t in sel))
        new_ymin, new_ymax = ymin, ymax
        for side in (+1, -1):
            yface = ymax if side == +1 else ymin
            ad = round(side * yface, 4)
            match = [sd for sd in stone_d if abs(ad - sd) < 0.006]
            if not match: continue
            sd = match[0]
            inset = None
            for k in range(2, 17):
                cand = sd - k * 0.0005
                if bucket(cand) != bucket(sd):
                    inset = k * 0.0005; break
            assert inset is not None
            target = side * (sd - inset)
            if side == +1: new_ymax = min(new_ymax, target)
            else: new_ymin = max(new_ymin, target)
            notes.append(f"{glass}#{ci}: y{'+' if side>0 else '-'} {yface:.4f}->{target:.4f} (stone {sd:.4f}, inset {inset*1000:.1f}mm, bucket {bucket(sd)}->{bucket(sd-inset)})")
        if abs(new_ymax-ymax) > 1e-9 or abs(new_ymin-ymin) > 1e-9:
            moves[(glass, ci)] = ('ybox', new_ymin, new_ymax)
for mod in ['arcade', 'atrium', 'hab', 'farm']:
    plan_windows(mod)
# ---------- 3. farm vault stone ribs: tangential shift ----------
VAULT_DELTA = float(sys.argv[2]) if len(sys.argv) > 2 else 0.004
VAULT_SIGN = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
vf = pairs_by_comp(base_pairs, 'farm_stone', 'farm_glass')
nrib = 0
for ci, lst in vf.items():
    sel = [t for t in lst if abs(abs(t[0][1]) - 1.0) >= 1e-6]
    if not sel: continue
    s = meshes['farm_stone']['st'][ci]
    cy, cz = s['center'][1], s['center'][2]
    axis_z = 10.135
    dy, dz = cy - 0.0, cz - axis_z
    R = (dy*dy + dz*dz) ** 0.5
    t = np.array([0.0, -dz / R, dy / R]) * VAULT_SIGN
    moves[('farm_stone', ci)] = t * VAULT_DELTA
    nrib += 1
notes.append(f"farm vault: {nrib} stone rib wedges moved tangentially delta={VAULT_DELTA} sign={VAULT_SIGN}")
# ---------- 4. lamp bars pushed 2 mm proud of wire fascia ----------
LIGHT_OBJS = {'arcade_light_ice': 'arcade_wire', 'atrium_light_amberline': 'atrium_wire',
              'cargo_light_amberline': 'cargo_wire', 'farm_light_grow': 'farm_wire',
              'hab_light_coral': 'hab_wire', 'ice_light_ice': 'ice_wire'}
for lo, wo in LIGHT_OBJS.items():
    lb = pairs_by_comp(base_pairs, lo, wo)
    for ci, lst in lb.items():
        sel = [t for t in lst if abs(t[0][1] - 1.0) < 1e-6 and abs(t[1] + 2.479) < 0.01]
        if not sel: continue
        moves[(lo, ci)] = np.array([0.0, 0.002, 0.0])
notes.append("lights: pushed lamp bars +2mm in +Y (proud of wire fascia) across 6 modules")

# ---------- apply ----------
meshes2 = {}
for name, m in meshes.items():
    meshes2[name] = {'v': m['v'].copy(), 'tris': m['tris'].copy(), 'n': m['n'], 'mat': m['mat']}
for (obj, ci), op in moves.items():
    m = meshes2[obj]; src = meshes[obj]
    tris = src['tris'][src['cid'] == ci]
    vidx = np.unique(tris)
    if isinstance(op, tuple) and op[0] == 'ybox':
        _, ny0, ny1 = op
        ys = m['v'][vidx][:, 1]
        ymin0, ymax0 = ys.min(), ys.max()
        for i, idx in enumerate(vidx):
            yv = ys[i]
            if abs(yv - ymax0) < 1e-6: m['v'][idx, 1] = ny1
            elif abs(yv - ymin0) < 1e-6: m['v'][idx, 1] = ny0
            else: print('WARN nonextreme y', obj, ci, yv)
    else:
        m['v'][vidx] += op

pairs2_all = glbsol.poly_coplanar_pairs(meshes2, only_visible=False, group=True)
pairs2 = [p for p in pairs2_all if p['visible']]
area0 = sum(p['area'] for p in base_pairs); area2 = sum(p['area'] for p in pairs2)
print('BASELINE visible: pairs=%d area=%.4f' % (len(base_pairs), area0))
print('AFTER visible: pairs=%d area=%.4f' % (len(pairs2), area2))
by = collections.defaultdict(lambda: [0, 0.0])
for p in pairs2:
    k = tuple(sorted((p['a'], p['b'])))
    by[k][0] += 1; by[k][1] += p['area']
for k, v in sorted(by.items(), key=lambda kv: -kv[1][1]):
    if v[1] > 0.001: print('  %-22s ~ %-22s %4d %8.4f' % (k[0], k[1], v[0], v[1]))
# new pairs (including down-facing)
base_sig = collections.Counter()
for p in base_all:
    ca = int(meshes[p['a']]['cid'][p['ti_a']]); cb = int(meshes[p['b']]['cid'][p['ti_b']])
    nb = tuple(np.round(p['normal'], 2))
    base_sig[(p['a'], ca, p['b'], cb, nb)] += 1
newp = []
for p in pairs2_all:
    ca = int(meshes[p['a']]['cid'][p['ti_a']]); cb = int(meshes[p['b']]['cid'][p['ti_b']])
    nb = tuple(np.round(p['normal'], 2))
    if base_sig[(p['a'], ca, p['b'], cb, nb)] == 0:
        newp.append(p)
print('NEW pair signatures:', len(newp), 'area', round(sum(p['area'] for p in newp), 5))
for p in sorted(newp, key=lambda x: -x['area'])[:15]:
    print('  NEW', p['a'], int(meshes[p['a']]['cid'][p['ti_a']]), '~', p['b'], int(meshes[p['b']]['cid'][p['ti_b']]), 'n=', np.round(p['normal'],2), 'd=', round(p['plane_d'],4), 'area=', round(p['area'],4), 'pt=', np.round(p['point'],2))
print('NOTES:')
for n in notes: print(' ', n)
