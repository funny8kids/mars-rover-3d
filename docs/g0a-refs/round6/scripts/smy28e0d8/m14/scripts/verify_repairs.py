# -*- coding: utf-8 -*-
"""Objective contact/defect assertions on m14 repaired outputs (Blender).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/verify_repairs.py
Writes audit/verify_repairs.json and prints PASS/FAIL lines.
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(M, "..", "..", ".."))
sys.path.insert(0, HERE)
import rsb_fix_kit as K

RESULTS = []


def load(rel):
    K.reset()
    K.load_glb(os.path.join(ROOT, rel))


def bb(name):
    return K.bbox_world(K.get(name))


def check(asset, label, cond, detail=""):
    RESULTS.append(dict(asset=asset, check=label, ok=bool(cond), detail=detail))
    print(("PASS" if cond else "FAIL"), asset, label, detail)


def tol(a, b, e=1e-3):
    return abs(a - b) <= e


# ---------------- hub_storage ----------------
A = "hub_storage"
load(".ultramath/smy28e0d8/m14/out/hub_storage.glb")
for n in ("bin", "bin.001", "bin.002"):
    mn, mx = bb(n)
    check(A, n + " seated on sdeck top 0.535", tol(mn.z, 0.535, 2e-3), f"zmin={mn.z:.4f}")
for n in ("crate_a", "crate_b"):
    mn, mx = bb(n)
    check(A, n + " seated on sdeck.001 top 1.135", tol(mn.z, 1.135, 2e-3), f"zmin={mn.z:.4f}")
for n in ("drum", "drum.001"):
    mn, mx = bb(n)
    check(A, n + " seated on sdeck.002 top 1.735", tol(mn.z, 1.735, 2e-3), f"zmin={mn.z:.4f}")
for n in ("bin_lbl", "bin_lbl.001", "bin_lbl.002"):
    mn, mx = bb(n)
    host = K.get(n.replace("bin_lbl", "bin"))
    hmn, hmx = K.bbox_world(host)
    check(A, n + " inside bin front", mn.z >= hmn.z and mx.z <= hmx.z and mn.y <= hmx.y + 1e-3, f"z {mn.z:.3f}..{mx.z:.3f}")
for n in ("drum_lo", "drum_lo.001"):
    mn, mx = bb(n)
    check(A, n + " rests on floor (z=0)", tol(mn.z, 0.0, 2e-3), f"zmin={mn.z:.4f}")
    for bn in ("bin", "bin.001", "bin.002"):
        bmn, bmx = bb(bn)
        ox = min(mx.x, bmx.x) - max(mn.x, bmn.x)
        oy = min(mx.y, bmx.y) - max(mn.y, bmn.y)
        check(A, n + " clear of " + bn, ox <= 0 or oy <= 0, f"ox={ox:.3f} oy={oy:.3f}")
for n in ("brace_f", "brace_f.001"):
    mn, mx = bb(n)
    other = bb(n.replace("brace_f", "brace_b"))
    check(A, n + " non-coplanar with brace_b", mx.x < other[0].x or mn.x > other[1].x, f"x={mn.x:.4f}..{mx.x:.4f} vs {other[0].x:.4f}..{other[1].x:.4f}")
for n in ("fix_brace_bolt", "fix_brace_bolt.001"):
    mn, mx = bb(n)
    check(A, n + " spans both braces", mx.x - mn.x > 0.11, f"len={mx.x-mn.x:.3f}")

# ---------------- hub_lounge ----------------
A = "hub_lounge"
load(".ultramath/smy28e0d8/m14/out/hub_lounge.glb")
smn, smx = bb("shelf")
check(A, "shelf along Y (1.30 long, 0.30 deep)", tol(smx.y - smn.y, 1.30, 5e-3) and tol(smx.x - smn.x, 0.30, 5e-3), f"x {smn.x:.3f}..{smx.x:.3f} y {smn.y:.3f}..{smx.y:.3f}")
check(A, "shelf inside prefab envelope x<=2.0", smx.x <= 2.0, f"xmax={smx.x:.3f}")
for n in ("sh_box1", "sh_can1", "sh_can2", "sh_book"):
    mn, mx = bb(n)
    ok = tol(mn.z, smx.z, 2e-3) and mn.x >= smn.x - 1e-3 and mx.x <= smx.x + 1e-3 and mn.y >= smn.y - 1e-3 and mx.y <= smx.y + 1e-3
    check(A, n + " seated on shelf top 1.7425 & on shelf plan", ok, f"zmin={mn.z:.4f} x {mn.x:.3f}..{mx.x:.3f}")
for n in ("shelf_br", "shelf_br.001"):
    mn, mx = bb(n)
    ok = mx.z >= smn.z + 0.005 and mn.x >= smn.x and mx.x <= smx.x and mn.z < smn.z
    check(A, n + " corbel under shelf (embeds 7.5mm)", ok, f"z {mn.z:.4f}..{mx.z:.4f}")
smnf, smxf = bb("slate")
sfmn, sfmx = bb("slate_face")
check(A, "slate_face lies flat on slate", (sfmx.z - sfmn.z) < 0.012 and sfmn.z <= smxf.z + 1e-3 and sfmn.z >= smxf.z - 3e-3, f"z {sfmn.z:.4f}..{sfmx.z:.4f} slate top {smxf.z:.4f}")

# ---------------- hub_console ----------------
A = "hub_console"
load(".ultramath/smy28e0d8/m14/out/hub_console.glb")
tmn, tmx = bb("top")
for n in ("arm_c", "arm_l", "arm_r"):
    o = K.get(n)
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    low = [v for v in vs if v.z <= tmx.z + 0.01]
    ok = (mn.z <= tmx.z - 0.01 and low and all(v.x >= tmn.x and v.x <= tmx.x and v.y >= tmn.y and v.y <= tmx.y for v in low))
    check(A, n + " reaches desk top (z<=0.82) inside desk plan", ok, f"zmin={mn.z:.4f} low_verts={len(low)}")
for tag in ("c", "l", "r"):
    mn, mx = bb("fix_arm_flange_" + tag)
    check(A, "flange_" + tag + " on desk top 0.82", mn.z <= tmx.z and mx.z > tmx.z, f"z {mn.z:.4f}..{mx.z:.4f}")
for n in ("stool_post", "stool_post.001"):
    mn, mx = bb(n)
    bmn, bmx = bb(n.replace("stool_post", "stool_base"))
    smn, smx = bb(n.replace("stool_post", "stool_seat"))
    check(A, n + " into base (zmin<=0.04) and seat (zmax>=0.49)", mn.z <= bmx.z and mx.z >= smn.z, f"z {mn.z:.4f}..{mx.z:.4f}")
fmn, fmx = bb("hd_frame")
hmn, hmx = bb("hd_face")
check(A, "hd_face on frame front", abs(hmn.y - fmx.y) <= 1e-3 and hmx.y > fmx.y, f"frame y {fmn.y:.4f}..{fmx.y:.4f} face y {hmn.y:.4f}..{hmx.y:.4f}")

# ---------------- hub_window ----------------
A = "hub_window"
load(".ultramath/smy28e0d8/m14/out/hub_window.glb")
pmn, pmx = bb("pane")
for n in ("latch", "latch.001", "latch.002"):
    mn, mx = bb(n)
    check(A, n + " touches pane interior face y=0.02", tol(mx.y, pmn.y, 1.5e-3), f"ymax={mx.y:.4f} pane_ymin={pmn.y:.4f}")
hmn, hmx = bb("hbar")
for n in ("vbar", "vbar.001", "vbar.002"):
    mn, mx = bb(n)
    check(A, n + " recessed behind hbar front", mx.y < hmx.y - 2e-3 and mn.y > hmn.y, f"y {mn.y:.3f}..{mx.y:.3f} h {hmn.y:.3f}..{hmx.y:.3f}")
hdmn, hdmx = bb("head.001")
for n in ("blind_v", "blind_v.001", "blind_v.002"):
    mn, mx = bb(n)
    check(A, n + " top reaches head (>=3.05)", mx.z >= hdmn.z - 2e-3, f"zmax={mx.z:.4f} head zmin={hdmn.z:.4f}")
emn, emx = bb("eyebrow")
check(A, "eyebrow seats into wall (y_min<0.15)", emn.y <= 0.151, f"ymin={emn.y:.4f}")
efmn, efmx = bb("eyebrow_f")
check(A, "eyebrow_f bonded to eyebrow, keeps outer edge 0.71",
      efmn.y <= emx.y - 0.02 and tol(efmx.y, 0.71, 1e-3), f"face y {efmn.y:.4f}..{efmx.y:.4f} eyebrow front {emx.y:.4f}")

# ---------------- hub_wayfind ----------------
A = "hub_wayfind"
load(".ultramath/smy28e0d8/m14/out/hub_wayfind.glb")
hmn, hmx = bb("fr_h")
for n in ("fr_v", "fr_v.001"):
    mn, mx = bb(n)
    check(A, n + " recessed behind fr_h front", mx.y < hmx.y - 2e-3, f"ymax={mx.y:.4f} h={hmx.y:.4f}")
fnmn, fnmx = bb("nb_fh")
fn2mn, fn2mx = bb("nb_fh.001")
for n in ("nb_fv", "nb_fv.001"):
    mn, mx = bb(n)
    ok = mn.y > fnmn.y + 2e-3 and mx.y < fnmx.y - 2e-3 and mn.z >= fnmn.z and mx.z <= fn2mx.z
    check(A, n + " recessed + butt-jointed between nb_fh", ok, f"y={mx.y:.4f} z {mn.z:.3f}..{mx.z:.3f}")
bmn, bmx = bb("blade")
brmn, brmx = bb("blade_br")
check(A, "blade_br laps blade top", brmn.z <= bmx.z - 3e-3, f"br_zmin={brmn.z:.4f} blade_zmax={bmx.z:.4f}")
for n in ("stay", "stay.001"):
    mn, mx = bb(n)
    check(A, n + " into wall (ymin<0.15)", mn.y < 0.15, f"ymin={mn.y:.4f}")
for n in ("wash_h", "wash_h.001"):
    mn, mx = bb(n)
    check(A, n + " into wall (ymin<0.15)", mn.y < 0.15, f"ymin={mn.y:.4f}")
for n, host in (("wash_l", "wash_h"), ("wash_l.001", "wash_h.001")):
    mn, mx = bb(n)
    hmn, hmx = bb(host)
    ov = min(mx.y, hmx.y) - max(mn.y, hmn.y)
    check(A, n + " clipped onto wash_h", ov > 0.02 and mx.y > hmx.y, f"overlap_y={ov:.4f}")

# ---------------- hub_ceiling ----------------
A = "hub_ceiling"
load(".ultramath/smy28e0d8/m14/out/hub_ceiling.glb")
bmn, bmx = bb("cove_b")
for n in ("cove_l", "cove_r"):
    mn, mx = bb(n)
    check(A, n + " bottom recessed 6mm above cove_b", mn.z > bmn.z + 4e-3, f"zmin={mn.z:.4f} vs {bmn.z:.4f}")
fmn, fmx = bb("ch_f")
for n in ("ch_f.002", "ch_f.003"):
    mn, mx = bb(n)
    check(A, n + " bottom recessed 3.5mm", mn.z > fmn.z + 2e-3, f"zmin={mn.z:.4f} vs {fmn.z:.4f}")
pmn, pmx = bb("ch_p")
for n, ax in (("ch_f.002", 0), ("ch_f.003", 0), ("ch_f", 1), ("ch_f.001", 1)):
    fmn2, fmx2 = bb(n)
    ov = min(pmx[ax], fmx2[ax]) - max(pmn[ax], fmn2[ax])
    check(A, f"ch_p laps into {n}", ov > 0.01, f"overlap={ov:.4f}")

# ---------------- hub_floor ----------------
A = "hub_floor"
load(".ultramath/smy28e0d8/m14/out/hub_floor.glb")
ns = bb("inlay_ns")[1].z
ew = bb("inlay_ew")[1].z
tk = bb("inlay_tick")[1].z
tk2 = bb("inlay_tick.001")[1].z
check(A, "3-level inlay tops 0.010 / 0.008 / 0.006", ns > ew + 1e-3 and ew > tk + 1e-3 and tol(tk, tk2, 1e-4), f"{ns:.4f}/{ew:.4f}/{tk:.4f}")

# ---------------- hub_portal ----------------
A = "hub_portal"
load(".ultramath/smy28e0d8/m14/out/hub_portal.glb")
stmn, stmx = bb("leaf_stile")
rmn, rmx = bb("leaf_rail")
check(A, "leaf_rail recessed behind leaf_stile front", rmx.y < stmx.y - 2e-3, f"rail {rmx.y:.4f} stile {stmx.y:.4f}")
check(A, "bottom rail inside stile z range", rmn.z > stmn.z + 2e-3, f"{rmn.z:.4f} vs {stmn.z:.4f}")
trmn, trmx = bb("leaf_rail.002")
check(A, "top rail inside stile z range", trmx.z < stmx.z - 2e-3, f"{trmx.z:.4f} vs {stmx.z:.4f}")
shmn, shmx = bb("sign_fr_h")
svmn, svmx = bb("sign_fr_v")
check(A, "sign_fr_v recessed behind sign_fr_h", svmx.y < shmx.y - 2e-3, f"{svmx.y:.4f} vs {shmx.y:.4f}")
tkmn, tkmx = bb("track")
tbmn, tbmx = bb("track_br")
check(A, "track_br reaches track (ymax>=0.285)", tbmx.y >= tkmn.y - 1e-3 and tbmn.y <= 0.151, f"y {tbmn.y:.4f}..{tbmx.y:.4f}")
sbmn, sbmx = bb("sign_box")
sbr = bb("sign_br")
check(A, "sign_br bridges wall(0.15) to sign_box back(0.19)", sbr[0].y <= 0.151 and sbr[1].y >= sbmn.y - 1e-3, f"y {sbr[0].y:.4f}..{sbr[1].y:.4f} box_back={sbmn.y:.4f}")
for n in ("pull", "pull.001"):
    mn, mx = bb(n)
    check(A, n + " embeds into leaf rail (ymin<=0.334)", mn.y <= rmx.y + 1e-3, f"ymin={mn.y:.4f} rail_front={rmx.y:.4f}")
for n, rail in (("guide_roll", "leaf_rail"), ("guide_roll.001", "leaf_rail.003")):
    gmn, gmx = bb(n)
    lmn, lmx = bb(rail)
    ov = min(gmx.x, lmx.x) - max(gmn.x, lmn.x)
    check(A, n + " laps bottom rail >=20mm", ov >= 0.02, f"overlap={ov:.4f}")

# ---------------- cargo_pod ----------------
A = "cargo_pod"
load(".ultramath/smy28e0d8/m14/out/cargo_pod.glb")
paint = K.get("crew_paint_mesh")
bm = bmesh.new(); bm.from_mesh(paint.data); bm.transform(paint.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
bd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
bm.free()
check(A, "crew_paint_mesh manifold (0 nonmanifold, 0 boundary)", nm == 0 and bd == 0, f"nonm={nm} bnd={bd}")
frame = K.get("crew_frame_mesh")
for x0, x1 in ((0.282, 0.328), (-0.328, -0.282)):
    vids = K.select_component_verts(frame, (x0, -0.36, 0.792), (x1, 0.06, 0.808), tol=0.004)
    zs = [(frame.matrix_world @ frame.data.vertices[i].co).z for i in vids]
    roof_z = 0.805 - 0.013 * (abs(x0) / 0.42)
    check(A, "roof_rib seats into roof", len(vids) > 0 and min(zs) <= roof_z + 1e-3, f"n={len(vids)} zmin={min(zs) if zs else None:.4f} roof={roof_z:.4f}")
decal = K.get("cargo_decal_mesh")
xs = [abs((decal.matrix_world @ v.co).x) for v in decal.data.vertices]
check(A, "decal stand-off <=4mm", max(xs) <= 0.6505, f"xmax={max(xs):.4f}")

# ---------------- winch_module ----------------
A = "winch_module"
load(".ultramath/smy28e0d8/m14/out/winch_module.glb")
frame = K.get("crew_frame_mesh")
vids = K.select_component_verts(frame, (-0.32, -0.125, 0.140), (0.32, -0.065, 0.170), tol=0.004)
zs = [(frame.matrix_world @ frame.data.vertices[i].co).z for i in vids]
check(A, "top_brace laps cheek top 0.145", len(vids) > 0 and min(zs) <= 0.1451 and max(zs) > 0.145, f"n={len(vids)} z {min(zs) if zs else None:.4f}..{max(zs) if zs else None:.4f}")
iron = K.get("tap_iron_mesh")
for x0, x1 in ((0.047, 0.103), (-0.103, -0.047)):
    vids = K.select_component_verts(iron, (x0, -0.345, -0.09), (x1, -0.285, 0.15), tol=0.004)
    zs = [(iron.matrix_world @ iron.data.vertices[i].co).z for i in vids]
    check(A, "vertical roller into both bars (-0.081 / 0.141)", len(vids) > 0 and min(zs) <= -0.0805 and max(zs) >= 0.1405, f"z {min(zs):.4f}..{max(zs):.4f}")
for z0, z1 in ((0.077, 0.133), (-0.073, -0.017)):
    vids = K.select_component_verts(iron, (-0.125, -0.345, z0), (0.125, -0.285, z1), tol=0.004)
    xs = [abs((iron.matrix_world @ iron.data.vertices[i].co).x) for i in vids]
    check(A, "horizontal roller into both cheeks (|x|>=0.114)", len(vids) > 0 and max(xs) >= 0.114, f"xmax={max(xs):.4f}")
for x0, x1 in ((0.111, 0.139), (-0.139, -0.111)):
    vids = K.select_component_verts(iron, (x0, -0.329, 0.155), (x1, -0.301, 0.178), tol=0.003)
    zs = [(iron.matrix_world @ iron.data.vertices[i].co).z for i in vids]
    check(A, "top axle pin into top bar (top 0.163)", len(vids) > 0 and min(zs) <= 0.163 and max(zs) > 0.163, f"z {min(zs) if zs else None:.4f}..{max(zs) if zs else None:.4f}")
paint = K.get("crew_paint_mesh")
for x0, x1 in ((0.12, 0.29), (-0.29, -0.12)):
    vids = K.select_component_verts(paint, (x0, -0.285, 0.0), (x1, -0.225, 0.06), tol=0.004)
    xs = [(paint.matrix_world @ paint.data.vertices[i].co).x for i in vids]
    cheek_lo = 0.114 if x0 > 0 else -0.136
    cheek_hi = 0.136 if x0 > 0 else -0.114
    lap = min(max(xs), cheek_hi) - max(min(xs), cheek_lo) if vids else 0
    check(A, "fairlead stay laps cheek >=10mm", len(vids) > 0 and lap >= 0.010, f"lap={lap:.4f}")

# ---------------- hub_shell_v1 ----------------
A = "hub_shell_v1"
load(".ultramath/smy28e0d8/m14/out/hub_shell_v1.glb")
objs = [o for o in bpy.data.objects if o.type == "MESH"]
names = sorted(o.name for o in objs)
check(A, "8 material primitives", names == sorted("hub_shell__hub_" + m for m in
      ["wall", "deck", "steel", "amber", "rubber", "warm", "leaf", "screen"]), str(len(names)))
mats = sorted({o.data.materials[0].name for o in objs if o.data.materials})
check(A, "8 material names", mats == sorted(["hub_wall", "hub_deck", "hub_steel", "hub_amber", "hub_rubber", "hub_warm", "hub_leaf", "hub_screen"]), str(mats))
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in objs:
    a, b = K.bbox_world(o)
    for i in range(3):
        mn[i] = min(mn[i], a[i]); mx[i] = max(mx[i], b[i])
check(A, "world bbox equals baseline [-9.3,-6.3,-0.14]..[9.3,7.92,4.42]",
      all(tol(mn[i], v, 2e-3) for i, v in enumerate((-9.3, -6.3, -0.14))) and
      all(tol(mx[i], v, 2e-3) for i, v in enumerate((9.3, 7.92, 4.42))),
      f"{[round(x,3) for x in mn]}..{[round(x,3) for x in mx]}")

npass = sum(1 for r in RESULTS if r["ok"])
print(f"VERIFY_SUMMARY total={len(RESULTS)} pass={npass} fail={len(RESULTS)-npass}")
with open(os.path.join(M, "audit", "verify_repairs.json"), "w") as f:
    json.dump(RESULTS, f, indent=1)
