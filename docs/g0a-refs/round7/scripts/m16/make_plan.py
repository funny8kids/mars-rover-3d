#!/usr/bin/env python3
"""make_plan.py — RED STARBASE Round 7 / m16: canonical megacity layout plan + sightline audit.

Writes  <my dir>/out/megacity_plan.json  with
  * every standard instance (name / x / y / z / ry / scale) that src/world/megacity.js (m15) places,
  * the silhouette proxy of every megastructure (footprint parts + top height),
  * the sightline audit from 6 eye points at 3 m (START, hub, SITE N/E/S/W):
      horizontal angular width, top elevation angle, distance, in-front-120deg flag,
      qualification (elev >= 10 deg OR width >= 12 deg),
  * layout checks (ring closure, r>=300 rule, pairwise footprint conflicts, skyline-ring conflicts),
  * fixes applied vs. the literal brief + red flags.

Optional measurement: if sibling member GLBs are present in ../m*/out/ (or --glb-dir),
their real node bounding boxes are read from the GLB (pure stdlib) and replace the
spec-derived proxies for the measured asset (field "source": "glb:<name>").

Usage:
  python3 scripts/make_plan.py [--measure] [--out out/megacity_plan.json]
  deterministic: PYTHONHASHSEED=0, fixed seeds, no timestamps.
"""
import argparse, json, math, os, random, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)                      # .../.ultramath/smy2g33zh/m16
REPO = os.path.abspath(os.path.join(HOME, "..", "..", ".."))
DEFAULT_OUT = os.path.join(HOME, "out", "megacity_plan.json")

EYE_Y = 3.0
THRESH = dict(cone_deg=120.0, half_cone_deg=60.0, elev_deg=10.0, width_deg=12.0,
              min_mega_in_cone=2, min_hero_in_cone=1)

PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"]

# ───────────────────────────── geometry helpers ─────────────────────────────
def r4(v): return round(float(v), 4)
def r6(v): return round(float(v), 6)
def wrap180(a): return (a + 180.0) % 360.0 - 180.0
def face_hub(x, z): return math.atan2(-x, -z)
def tangent_ry(x, z): return math.atan2(-z, x)          # local +Z along CCW tangent at (x,z)
def pol(R, az_deg):
    a = math.radians(az_deg); return R * math.cos(a), R * math.sin(a)

def xf(lx, lz, x, z, ry, s=1.0):
    c, sn = math.cos(ry), math.sin(ry)
    return x + s * (lx * c + lz * sn), z + s * (-lx * sn + lz * c)

# ───────────────────────────── instance table ─────────────────────────────
def build_instances():
    ins = []
    def add(name, asset, node, group, x, y, z, ry, scale, **kw):
        d = dict(name=name, asset=asset, node=node, group=group,
                 x=r4(x), y=r4(y), z=r4(z), ry=r6(ry), scale=scale)
        if isinstance(scale, list): d["scale"] = [r6(v) for v in scale]
        else: d["scale"] = r4(scale)
        d.update(kw); ins.append(d)

    # ── six placed giants + skyline ring (m15 DEFAULT_PLAN.landmarks; name = m15 instances[].name) ──
    add("spire", "mega_spire", None, "giant", -300, 0, -700, 0.0, 1.0, note="brief: ry 0, s 1.0")
    add("arcology_a_1", "mega_arcology_a", None, "giant", 720, 0, -320, face_hub(720, -320), 1.0,
        note="ry=atan2(-x,-z) faces hub")
    add("arcology_a_2", "mega_arcology_a", None, "giant", 980, 0, 240, face_hub(980, 240), 0.72,
        note="clone s 0.72; m15 ryFrom arcology_a_1 -> same heading as the first")
    add("arcology_b", "mega_arcology_b", None, "giant", -640, 0, 520, face_hub(-640, 520) + math.pi / 2, 1.0,
        note="ry=atan2(-x,-z)+pi/2 (twin axis radial)")
    add("gate", "mega_gate", None, "giant", 170, 0, 520, face_hub(170, 520), 1.0,
        note="ry=atan2(-x,-z) faces hub; ring axis Z")
    add("refinery", "mega_refinery", None, "giant", 520, 0, 160, face_hub(520, 160), 1.0,
        note="ry=atan2(-x,-z) faces hub")
    add("skyline", "mega_skyline", None, "giant", 0, 0, 0, 0.0, 1.0,
        note="ring r=820 around the origin")

    # ── maglev: n = ceil(2*pi*R/120) -> 18 (R340) and 20 (R372) spans; tangent-centred spans ──
    # joint-exact chord = 2*R*tan(pi/n)  (m15 code currently uses 2*R*sin(pi/n), leaving a seam gap)
    rings = [dict(rid=0, name="r1", R=340.0, n=18, az0=0.0, y=24.0, pylon_sy=1.0),
             dict(rid=1, name="r2", R=372.0, n=20, az0=8.0, y=32.0, pylon_sy=32.0 / 24.0)]
    ring_meta = []
    for rg in rings:
        R, n, az0, y = rg["R"], rg["n"], rg["az0"], rg["y"]
        step = 360.0 / n
        L = 2.0 * R * math.tan(math.pi / n)
        sx = L / 120.0
        L_ins = 2.0 * R * math.sin(math.pi / n)
        gap = 2.0 * R * (math.tan(math.pi / n) - math.sin(math.pi / n))
        for k in range(n):
            azd = az0 + k * step
            x, z = pol(R, azd); az = math.radians(azd)
            add("maglev_span_%s_%02d" % (rg["name"], k), "mega_maglev", "maglev_span", "transit",
                x, y, z, -az - math.pi / 2, [sx, 1.0, 1.0], m15_name="maglev_span", ring=rg["rid"], index=k,
                az_deg=r4(azd % 360.0),
                note="ry=-az-pi/2: local +X = CCW tangent (verified in three.js); sx=2R*tan(pi/n)/120 closes the ring exactly")
        for j, k in enumerate(range(0, n, 2)):
            azd = az0 + k * step
            x, z = pol(R, azd); az = math.radians(azd)
            add("maglev_pylon_%s_%02d" % (rg["name"], j), "mega_maglev", "maglev_pylon", "transit",
                x, 0, z, -az - math.pi / 2, [1.0, rg["pylon_sy"], 1.0], m15_name="maglev_pylon",
                ring=rg["rid"], index=k, az_deg=r4(azd % 360.0),
                note="every other span (i mod 2 == 0); sy=%.4f -> top y=%.0f" % (rg["pylon_sy"], 24.0 * rg["pylon_sy"]))
        ring_meta.append(dict(ring=rg["name"], ring_index=rg["rid"], R=R, y=y, spans=n,
                              angle_step_deg=round(step, 4), az0_deg=az0,
                              chord_tan_m=round(L, 4), sx=round(sx, 6),
                              chord_inscribed_m=round(L_ins, 4), sx_inscribed=round(L_ins / 120.0, 6),
                              seam_gap_if_inscribed_m=round(gap, 3),
                              pylons=len(range(0, n, 2)),
                              vertex_radius_m=round(math.hypot(R, L / 2.0), 4), seam_gap_m=0.0,
                              polygon_perimeter_m=round(n * L, 3),
                              circle_circumference_m=round(2 * math.pi * R, 3),
                              by_36_spans_overlap_x=round(36 * 120.0 / (2 * math.pi * R), 3)))
    for i, azd in enumerate([30.0, 210.0]):
        x, z = pol(340.0, azd); az = math.radians(azd)
        add("maglev_station_%d" % i, "mega_maglev", "maglev_station", "transit",
            x, 24.0, z, -az - math.pi / 2, 1.0, m15_name="maglev_station", az_deg=azd,
            note="y=24 = R340 deck height (m15 subtracts a measured deck child named *deck*); az 30/210 are ring-0 span joints")

    # ── holo ads kit (m15 DEFAULT_PLAN.ads; name = `${key}_${i:02d}`) ──
    ads = [
        ("billboard_a", 315.0, [0, 60, 120, 180, 240, 300], [1.00, 1.08, 0.94, 1.12, 1.04, 0.97], "every 60deg from az 0"),
        ("billboard_b", 400.0, [30, 120, 210, 300], [1.05, 0.92, 1.10, 0.98], "every 90deg from az 30 (+30deg offset vs billboard_a)"),
        ("billboard_c", 455.0, [100, 280], [1.00, 1.06], "az 100 / 280"),
        ("neon_arch", 300.0, [45, 135, 225, 315], [1.00, 1.08, 0.95, 1.05], "every 90deg from az 45"),
    ]
    for key, rr, azs, scs, note in ads:
        for i, (azd, sc) in enumerate(zip(azs, scs)):
            x, z = pol(rr, azd)
            add("%s_%02d" % (key, i), "mega_holo_ads", key, "prop", x, 0, z, face_hub(x, z), sc,
                az_deg=azd, note="r=%.0f, %s, faces hub" % (rr, note))
    lp_s = [0.90, 1.10, 0.96, 1.14, 1.02, 0.92, 1.12, 0.98, 1.06, 0.90, 1.15, 1.00]
    for i, sc in enumerate(lp_s):
        azd = 15.0 + 30.0 * i
        # m15 alternates 300 / 480, but k=4 (az 135) and k=10 (az 315) at r=300 sit exactly on
        # neon_arch_01 / neon_arch_03 (r=300, same azimuth) -> push those two out to 480 (FIX-7)
        rr = 480.0 if (i in (4, 10) or i % 2 == 1) else 300.0
        x, z = pol(rr, azd)
        add("light_pylon_%02d" % i, "mega_holo_ads", "light_pylon", "prop", x, 0, z, face_hub(x, z), sc,
            az_deg=azd, r=rr, note="az 15+30k, r=300/480 alternating except k=4,10 pushed to 480 (clear of neon_arch)")

    # ── airships (origin = hull centre; m15 DEFAULT_PLAN.airships) ──
    th_b2 = math.atan2(520.0, -150.0)
    add("airship_a_1", "mega_airships", "airship_a", "airship", 120, 250, -420, tangent_ry(120, -420), 1.0,
        mode="orbit", direction=1, speed=4.5, bob=1.5, note="orbit r=437, dir +1, 4.5 m/s; ry = tangent at t=0")
    add("airship_a_2", "mega_airships", "airship_a", "airship", -430, 310, 180, face_hub(-430, 180), 1.0,
        mode="static", bob=1.2, note="static hover + bob 1.2 m @0.1 Hz; ry = faceCentre")
    add("airship_b_1", "mega_airships", "airship_b", "airship", 430, 190, 320,
        math.atan2(250 - 430, 600 - 320), 1.0,
        mode="pingpong", target=[250, 196, 600], speed=5.0, bob=1.2,
        note="pingpong (430,190,320)<->(250,196,600); ry = atan2(dx,dz) outbound")
    add("airship_b_2", "mega_airships", "airship_b", "airship", -150, 280, 520,
        math.atan2(math.sin(th_b2), -math.cos(th_b2)), 1.0,
        mode="orbit", direction=-1, speed=3.5, bob=1.6, note="orbit r=541, dir -1, 3.5 m/s; ry = tangent(dir -1)")
    return ins, ring_meta

# ───────────────────────────── skyline spec proxy ─────────────────────────────
def skyline_spec():
    """30 towers (5 silhouette classes x 6) on r=820 at 12deg steps + 3 landmarks.
    Deterministic. Replaced by measured GLB nodes when m4's GLB is available."""
    rng = random.Random(2077)
    towers = []
    classes = [("terrace_megablock", 220, 360), ("spindle_twin", 260, 400), ("crown_slab", 160, 260),
               ("cantilever_stack", 180, 300), ("needle", 300, 420)]
    order = []
    for ci in range(5):
        order += [ci] * 6
    rng.shuffle(order)
    for k in range(30):
        ci = order[k]
        cname, lo, hi = classes[ci]
        h = lo + (hi - lo) * rng.random()
        azd = k * 12.0
        x, z = pol(820.0, azd)
        towers.append(dict(id="sky_tower_%02d" % k, kind="tower", cls=cname, az_deg=azd,
                           x=r4(x), z=r4(z), radius_m=32.0 + 6.0 * rng.random(), top_m=round(h, 1),
                           hero=h >= 300.0))
    lms = [dict(id="sky_landmark_dome", kind="landmark", cls="ribbed_dome", az_deg=195.0,
                x=r4(pol(820, 195)[0]), z=r4(pol(820, 195)[1]), radius_m=150.0, top_m=165.0,
                shape="circle", hero=True),
           dict(id="sky_landmark_monolith", kind="landmark", cls="oblique_monolith", az_deg=65.0,
                x=r4(pol(820, 65)[0]), z=r4(pol(820, 65)[1]), radius_m=None, hx=40.0, hz=25.0,
                top_m=420.0, shape="rect", hero=True),
           dict(id="sky_landmark_antenna", kind="landmark", cls="stepped_antenna_tower", az_deg=320.0,
                x=r4(pol(820, 320)[0]), z=r4(pol(820, 320)[1]), radius_m=45.0, top_m=450.0,
                shape="circle", hero=True)]
    return towers, lms

# ───────────────────────────── GLB measurement (stdlib) ─────────────────────────────
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

def _mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def _trs_matrix(n):
    if "matrix" in n:
        m = n["matrix"]; return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get("translation", [0, 0, 0]); q = n.get("rotation", [0, 0, 0, 1]); s = n.get("scale", [1, 1, 1])
    x, y, z, w = q
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M = [[R[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)]
    M.append([0, 0, 0, 1.0])
    return M

def _apply(M, p):
    return [M[r][0] * p[0] + M[r][1] * p[1] + M[r][2] * p[2] + M[r][3] for r in range(3)]

def read_glb_bboxes(path):
    """-> dict(node_name -> {'min':[x,y,z],'max':[x,y,z]}) in glTF world space (Y-up),
    one entry per named node that owns (directly or via subtree) mesh geometry."""
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise ValueError("not a GLB")
    clen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + clen].decode("utf8"))
    bin_off = 20 + clen + 8
    nodes = j.get("nodes", [])
    meshes = j.get("meshes", [])
    acc = j.get("accessors", []); bvs = j.get("bufferViews", [])
    def acc_pos(ai):
        a = acc[ai]; bv = bvs[a["bufferView"]]
        fmt, sz = COMP[a["componentType"]]; nc = NCOMP[a["type"]]
        off = bin_off + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride") or sz * nc
        out = []
        for i in range(a["count"]):
            base = off + i * stride
            out.append(struct.unpack_from("<" + fmt * nc, data, base))
        return out
    # local bbox per mesh
    mesh_minmax = []
    for m in meshes:
        mn = [1e30] * 3; mx = [-1e30] * 3
        for p in m.get("primitives", []):
            pi = p.get("attributes", {}).get("POSITION")
            if pi is None: continue
            for v in acc_pos(pi):
                for c in range(3):
                    mn[c] = min(mn[c], v[c]); mx[c] = max(mx[c], v[c])
        mesh_minmax.append((mn, mx))
    children = [[] for _ in nodes]
    for i, n in enumerate(nodes):
        for c in n.get("children", []): children[i].append(c)
    world = {}
    def walk(i, P):
        M = _mat_mul(P, _trs_matrix(nodes[i]))
        world[i] = M
        for c in children[i]: walk(c, M)
    for r in j.get("scenes", [{}])[j.get("scene", 0)].get("nodes", []):
        walk(r, [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    # subtree bbox
    res = {}
    def sub_bbox(i):
        mn = [1e30] * 3; mx = [-1e30] * 3
        n = nodes[i]
        if "mesh" in n:
            mmn, mmx = mesh_minmax[n["mesh"]]
            if mmn[0] < 1e29:
                for cx in (mmn[0], mmx[0]):
                    for cy in (mmn[1], mmx[1]):
                        for cz in (mmn[2], mmx[2]):
                            w = _apply(world[i], (cx, cy, cz))
                            for k in range(3):
                                mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
        for c in children[i]:
            cmn, cmx = sub_bbox(c)
            for k in range(3):
                mn[k] = min(mn[k], cmn[k]); mx[k] = max(mx[k], cmx[k])
        return mn, mx
    for i, n in enumerate(nodes):
        if i not in world: continue
        if not n.get("name"): continue
        mn, mx = sub_bbox(i)
        if mn[0] < 1e29:
            res[n["name"]] = dict(min=[round(v, 4) for v in mn], max=[round(v, 4) for v in mx])
    return res

def read_glb_local_bboxes(path):
    """node name -> bbox of its mesh subtree expressed in the node's OWN frame
    (what m15's addNodeStatic/nodeBuckets see after clearing the kit packing transform)."""
    data = open(path, "rb").read()
    clen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + clen].decode("utf8"))
    bin_off = 20 + clen + 8
    nodes = j.get("nodes", []); meshes = j.get("meshes", [])
    acc = j.get("accessors", []); bvs = j.get("bufferViews", [])
    def acc_pos(ai):
        a = acc[ai]; bv = bvs[a["bufferView"]]
        fmt, sz = COMP[a["componentType"]]; nc = NCOMP[a["type"]]
        off = bin_off + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride") or sz * nc
        return [struct.unpack_from("<" + fmt * nc, data, off + i * stride) for i in range(a["count"])]
    mesh_pos = []
    for m in meshes:
        pts = []
        for p in m.get("primitives", []):
            pi = p.get("attributes", {}).get("POSITION")
            if pi is not None: pts += acc_pos(pi)
        mesh_pos.append(pts)
    children = [[] for _ in nodes]
    for i, n in enumerate(nodes):
        for c in n.get("children", []): children[i].append(c)
    world = {}
    def walk(i, P):
        M = _mat_mul(P, _trs_matrix(nodes[i])); world[i] = M
        for c in children[i]: walk(c, M)
    for r in j.get("scenes", [{}])[j.get("scene", 0)].get("nodes", []):
        walk(r, [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    def inv4(M):
        # rigid + uniform scale + translation inverse via 3x3 inverse
        a = [[M[r][c] for c in range(3)] for r in range(3)]
        det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
               + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
        if abs(det) < 1e-18: return None
        inv = [[0] * 3 for _ in range(3)]
        inv[0][0] = (a[1][1] * a[2][2] - a[1][2] * a[2][1]) / det
        inv[0][1] = (a[0][2] * a[2][1] - a[0][1] * a[2][2]) / det
        inv[0][2] = (a[0][1] * a[1][2] - a[0][2] * a[1][1]) / det
        inv[1][0] = (a[1][2] * a[2][0] - a[1][0] * a[2][2]) / det
        inv[1][1] = (a[0][0] * a[2][2] - a[0][2] * a[2][0]) / det
        inv[1][2] = (a[0][2] * a[1][0] - a[0][0] * a[1][2]) / det
        inv[2][0] = (a[1][0] * a[2][1] - a[1][1] * a[2][0]) / det
        inv[2][1] = (a[0][1] * a[2][0] - a[0][0] * a[2][1]) / det
        inv[2][2] = (a[0][0] * a[1][1] - a[0][1] * a[1][0]) / det
        t = [M[0][3], M[1][3], M[2][3]]
        it = [-sum(inv[r][c] * t[c] for c in range(3)) for r in range(3)]
        return [inv[0] + [it[0]], inv[1] + [it[1]], inv[2] + [it[2]], [0, 0, 0, 1.0]]
    def subtree(i):
        out = []
        if "mesh" in nodes[i]: out.append(i)
        for c in children[i]: out += subtree(c)
        return out
    res = {}
    for i, n in enumerate(nodes):
        nm = n.get("name")
        if not nm or i not in world: continue
        sub = subtree(i)
        if not sub: continue
        inv = inv4(world[i])
        if inv is None: continue
        mn = [1e30] * 3; mx = [-1e30] * 3
        for di in sub:
            M = _mat_mul(inv, world[di])
            for p in mesh_pos[nodes[di]["mesh"]]:
                w = _apply(M, p)
                for k in range(3):
                    mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
        if mn[0] < 1e29:
            res[nm] = dict(min=[round(v, 4) for v in mn], max=[round(v, 4) for v in mx])
    return res

# ───────────────────────────── silhouette model ─────────────────────────────
def local_to_world_parts(parts, inst):
    """parts: list of local dicts {type:'circle',cx,cz,r} | {type:'rect',cx,cz,hx,hz}
    -> world-space parts with explicit polygon boundary points and centre."""
    x, z, ry = inst["x"], inst["z"], inst["ry"]
    sc = inst["scale"]; sx = sy = sz = sc if isinstance(sc, (int, float)) else sc[0]
    s = (sx + sz) / 2.0 if not isinstance(sc, (int, float)) else sc
    # non-uniform scale on rects: scale hx by sx, hz by sz (ry rotation mixes them, fine for our uses)
    out = []
    for p in parts:
        if p["type"] == "circle":
            wx, wz = xf(p["cx"], p["cz"], x, z, ry, s)
            out.append(dict(type="circle", cx=wx, cz=wz, r=p["r"] * s, top=p.get("top", 0) * sy))
        else:
            hx = p["hx"] * (sx if not isinstance(sc, (int, float)) else sc)
            hz = p["hz"] * (sz if not isinstance(sc, (int, float)) else sc)
            corners = [xf(p["cx"] + dx, p["cz"] + dz, x, z, ry, 1.0)
                       for dx in (-hx, hx) for dz in (-hz, hz)]
            # order the 4 corners around the rectangle
            c, sn = math.cos(ry), math.sin(ry)
            order = [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
            poly = [xf(p["cx"] + a, p["cz"] + b, x, z, ry, 1.0) for a, b in order]
            wx, wz = xf(p["cx"], p["cz"], x, z, ry, 1.0)
            out.append(dict(type="rect", cx=wx, cz=wz, hx=hx, hz=hz, poly=poly, top=p.get("top", 0) * sy))
    return out

def part_boundary(part, nseg=48):
    if part["type"] == "circle":
        cx, cz, r = part["cx"], part["cz"], part["r"]
        return [(cx + r * math.cos(2 * math.pi * i / nseg), cz + r * math.sin(2 * math.pi * i / nseg)) for i in range(nseg)]
    if "poly" in part:
        return list(part["poly"])
    cx, cz, hx, hz = part["cx"], part["cz"], part["hx"], part["hz"]
    return [(cx - hx, cz - hz), (cx + hx, cz - hz), (cx + hx, cz + hz), (cx - hx, cz + hz)]

def part_poly(part):
    return part_boundary(part, 32)

def _seg_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-12: return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))

def _point_in_poly(px, pz, poly):
    inside = False; n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if (z1 > pz) != (z2 > pz):
            xi = x1 + (pz - z1) * (x2 - x1) / (z2 - z1)
            if px < xi: inside = not inside
    return inside

def dist_point_to_part(px, pz, part):
    poly = part_poly(part)
    if _point_in_poly(px, pz, poly): return 0.0
    d = 1e30; n = len(poly)
    for i in range(n):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % n]
        d = min(d, _seg_dist(px, pz, ax, az, bx, bz))
    return d

def parts_bbox(parts):
    xs = []; zs = []
    for p in parts:
        for a, b in part_boundary(p, 24): xs.append(a); zs.append(b)
    return min(xs), max(xs), min(zs), max(zs)

def sat_overlap(A, B):
    """convex polygon overlap (SAT); returns True if interiors overlap."""
    def axes(P):
        out = []
        for i in range(len(P)):
            x1, z1 = P[i]; x2, z2 = P[(i + 1) % len(P)]
            dx, dz = x2 - x1, z2 - z1
            L = math.hypot(dx, dz)
            if L > 1e-9: out.append((-dz / L, dx / L))
        return out
    for ax, az in axes(A) + axes(B):
        pa = [p[0] * ax + p[1] * az for p in A]; pb = [p[0] * ax + p[1] * az for p in B]
        if max(pa) <= min(pb) + 1e-6 or max(pb) <= min(pa) + 1e-6:
            return False
    return True

def sat_depth(A, B):
    """penetration depth (m) of two overlapping convex polygons (SAT); 0 if disjoint."""
    def axes(P):
        out = []
        for i in range(len(P)):
            x1, z1 = P[i]; x2, z2 = P[(i + 1) % len(P)]
            dx, dz = x2 - x1, z2 - z1
            L = math.hypot(dx, dz)
            if L > 1e-9: out.append((-dz / L, dx / L))
        return out
    best = 1e30
    for ax, az in axes(A) + axes(B):
        pa = [p[0] * ax + p[1] * az for p in A]; pb = [p[0] * ax + p[1] * az for p in B]
        ov = min(max(pa), max(pb)) - max(min(pa), min(pb))
        if ov <= 1e-6: return 0.0
        best = min(best, ov)
    return best if best < 1e29 else 0.0

def eval_silhouette(sil, eye_x, eye_z, fwd_deg):
    """sil: {parts:[world parts], top_m, ...}. Returns sightline record."""
    allpts = []
    for p in sil["parts"]:
        allpts += part_boundary(p, 48)
    # silhouette reference centre = mean of part centres
    ccx = sum(p["cx"] for p in sil["parts"]) / len(sil["parts"])
    ccz = sum(p["cz"] for p in sil["parts"]) / len(sil["parts"])
    az_c = math.degrees(math.atan2(ccz - eye_z, ccx - eye_x))
    rels = [wrap180(math.degrees(math.atan2(b - eye_z, a - eye_x)) - az_c) for a, b in allpts]
    lo = az_c + min(rels); hi = az_c + max(rels)
    width = hi - lo
    d_center = math.hypot(ccx - eye_x, ccz - eye_z)
    d_near = min(dist_point_to_part(eye_x, eye_z, p) for p in sil["parts"])
    top = sil["top_m"]
    top_c = math.degrees(math.atan2(top - EYE_Y, max(d_center, 1e-6)))
    top_n = math.degrees(math.atan2(top - EYE_Y, max(d_near, 1e-6)))
    rel_c = wrap180(az_c - fwd_deg)
    rel_lo = wrap180(lo - fwd_deg); rel_hi = wrap180(hi - fwd_deg)
    # unwrap interval around rel_c
    dl = rel_c + wrap180(rel_lo - rel_c); dh = rel_c + wrap180(rel_hi - rel_c)
    half = THRESH["half_cone_deg"]
    in_cone = abs(rel_c) <= half
    ov = max(0.0, min(dh, half) - max(dl, -half))
    qualifies = in_cone and (top_c >= THRESH["elev_deg"] or width >= THRESH["width_deg"])
    return dict(id=sil["id"], asset=sil["asset"], role=sil["role"], hero=bool(sil["hero"]),
                counted=bool(sil["counted"]), counted_parts=sil.get("parts"),
                dist_m=r4(d_center), dist_near_m=r4(d_near), az_deg=r4(wrap180(az_c)),
                rel_az_deg=r4(rel_c), width_deg=r4(width), top_m=r4(top),
                top_deg=r4(top_c), top_near_deg=r4(top_n),
                in_cone=bool(in_cone), cone_overlap_deg=r4(ov), qualifies=bool(qualifies))

def json_light(rec):
    d = dict(rec); d.pop("counted_parts", None); return d

# ───────────────────────────── plan builder ─────────────────────────────
def build_plan(measure_dir=None):
    insts, ring_meta = build_instances()
    towers, lms = skyline_spec()
    sky_src = "spec-model (m4 GLB absent or unmeasured)"
    measured = {}
    if measure_dir:
        names = ["mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_skyline", "mega_maglev",
                 "mega_holo_ads", "mega_airships", "mega_gate", "mega_refinery"]
        for nm in names:
            for sub in ("m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9"):
                p = os.path.join(measure_dir, sub, "out", nm + ".glb")
                if os.path.exists(p):
                    try:
                        lb = read_glb_local_bboxes(p)
                    except Exception:  # noqa: BLE001
                        lb = {}
                    try:
                        measured[nm] = (p, read_glb_bboxes(p), lb)
                    except Exception as e:  # noqa: BLE001
                        measured[nm] = (p, None, lb)
                    break
    # ── silhouette proxies ──
    # local parts per asset (frame of the GLB root): circle/rect + top (m, GLB Y-up)
    SPEC = {
        "mega_spire": dict(parts=[dict(type="circle", cx=0, cz=0, r=95, top=900)],
                           note="skirt r~95 (y -40..60), shaft 160-700, crown ring dia 120-160 at 700-900; tether to y~2600 (thin, not in silhouette)"),
        "mega_arcology_a": dict(parts=[dict(type="rect", cx=0, cz=0, hx=170, hz=150, top=520)],
                                note="base 340x300 cut-corner, body ~430 m + 2 antenna masts 60-90 m -> top ~520"),
        "mega_arcology_b": dict(parts=[dict(type="circle", cx=-120, cz=0, r=45, top=520),
                                       dict(type="circle", cx=120, cz=0, r=45, top=460),
                                       dict(type="rect", cx=0, cz=0, hx=170, hz=60, top=80)],
                                note="towers x=+-120 dia 90 (520 m / 460 m), skybridges y 180/300/390, podium top ~80 (y -40 + 120)"),
        "mega_gate": dict(parts=[dict(type="rect", cx=0, cz=0, hx=95, hz=35, top=230)],
                          note="platform 190x70, ring outer dia ~184 (major 78 + tube 14), pylons 230 m"),
        "mega_refinery": dict(parts=[dict(type="rect", cx=0, cz=0, hx=170, hz=130, top=260)],
                              note="yard 340x260, stacks 110/160/210/260, cooling towers 90, furnace 60x40x32"),
    }
    PROP = {
        "billboard_a": dict(parts=[dict(type="rect", cx=0, cz=0, hx=40, hz=6, top=56)], note="80x46 frame on legs (proxy)"),
        "billboard_b": dict(parts=[dict(type="rect", cx=0, cz=0, hx=17, hz=5, top=90)], note="34x88 blade (proxy)"),
        "billboard_c": dict(parts=[dict(type="rect", cx=0, cz=0, hx=60, hz=5, top=44)], note="120x36 screen (proxy)"),
        "neon_arch": dict(parts=[dict(type="rect", cx=0, cz=0, hx=35, hz=8, top=55)], note="70x55 arch (proxy)"),
        "light_pylon": dict(parts=[dict(type="circle", cx=0, cz=0, r=13, top=52)], note="52 m, rings dia 26/20/14/9 (proxy)"),
        "maglev_station": dict(parts=[dict(type="rect", cx=0, cz=0, hx=45, hz=12, top=42)], note="90 m deck (proxy, deck at y=24)"),
        "airship_a": dict(parts=[dict(type="circle", cx=0, cz=0, r=23, top=25)], note="hull centre y; radius 23, top = y+25; length 172 along Z"),
        "airship_b": dict(parts=[dict(type="circle", cx=0, cz=0, r=11, top=13)], note="hull centre y; radius 11, top = y+13; length 96"),
    }
    assets_used = {}
    sils = []
    def add_sil(sid, asset, role, hero, countable, parts, top, src, note=None):
        d = dict(id=sid, asset=asset, role=role, hero=hero, counted=countable, parts=parts, top_m=top, source=src)
        if note: d["note"] = note
        sils.append(d)

    # skyline towers: world-space parts directly (ring is at origin, s=1, ry=0)
    for t in towers:
        parts = [dict(type="circle", cx=t["x"], cz=t["z"], r=t["radius_m"], top=t["top_m"])]
        add_sil(t["id"], "mega_skyline", "mega", t["hero"], True, parts, t["top_m"], sky_src,
                "tower az %.1f, %s, r=%.0f" % (t["az_deg"], t["cls"], t["radius_m"]))
    for lm in lms:
        if lm.get("shape") == "rect":
            ry_l = face_hub(lm["x"], lm["z"])
            parts = local_to_world_parts([dict(type="rect", cx=0, cz=0, hx=lm["hx"], hz=lm["hz"])],
                                         dict(x=lm["x"], z=lm["z"], ry=ry_l, scale=1.0))
        else:
            parts = [dict(type="circle", cx=lm["x"], cz=lm["z"], r=lm["radius_m"], top=lm["top_m"])]
        add_sil(lm["id"], "mega_skyline", "mega", True, True, parts, lm["top_m"], sky_src,
                "landmark az %.1f, %s" % (lm["az_deg"], lm["cls"]))

    for inst in insts:
        an = inst["asset"]
        if an == "mega_skyline": continue
        if an in SPEC:
            spec = SPEC[an]
            src = "spec"
            parts_l = [dict(p) for p in spec["parts"]]
            top_l = max(p["top"] for p in parts_l) if an != "mega_arcology_a" else 520.0
            note = spec["note"]
            if an in measured and measured[an][1]:
                bb = measured[an][1]
                # overall bbox of the subtree(s): use all top-level named nodes
                mn = [min(v["min"][k] for v in bb.values()) for k in range(3)]
                mx = [max(v["max"][k] for v in bb.values()) for k in range(3)]
                src = "glb:" + os.path.basename(measured[an][0])
                if an == "mega_arcology_b" and "twin_a" in bb and "twin_b" in bb:
                    parts_l = []; top_l = 0
                    for tn in ("twin_a", "twin_b"):
                        v = bb[tn]; cx = (v["min"][0] + v["max"][0]) / 2; cz = (v["min"][2] + v["max"][2]) / 2
                        r = max(v["max"][0] - v["min"][0], v["max"][2] - v["min"][2]) / 2
                        parts_l.append(dict(type="circle", cx=cx, cz=cz, r=r, top=v["max"][1])); top_l = max(top_l, v["max"][1])
                    if "podium" in bb:
                        v = bb["podium"]; cx = (v["min"][0] + v["max"][0]) / 2; cz = (v["min"][2] + v["max"][2]) / 2
                        parts_l.append(dict(type="rect", cx=cx, cz=cz, hx=(v["max"][0] - v["min"][0]) / 2,
                                            hz=(v["max"][2] - v["min"][2]) / 2, top=v["max"][1]))
                    note = "measured node bboxes (twin_a/twin_b/podium)"
                elif an == "mega_spire" and "spire_base" in bb:
                    hx = (bb["spire_base"]["max"][0] - bb["spire_base"]["min"][0]) / 2
                    hz = (bb["spire_base"]["max"][2] - bb["spire_base"]["min"][2]) / 2
                    parts_l = [dict(type="circle", cx=0, cz=0, r=(hx + hz) / 2, top=mx[1])]
                    top_l = mx[1]
                    note = "measured: base r=%.1f, overall top=%.1f" % ((hx + hz) / 2, mx[1])
                else:
                    hx = (mx[0] - mn[0]) / 2; hz = (mx[2] - mn[2]) / 2
                    cx = (mx[0] + mn[0]) / 2; cz = (mx[2] + mn[2]) / 2
                    parts_l = [dict(type="rect", cx=cx, cz=cz, hx=hx, hz=hz, top=mx[1])]; top_l = mx[1]
                    note = "measured bbox %.1f x %.1f m, top %.1f m" % (2 * hx, 2 * hz, mx[1])
            parts_w = local_to_world_parts(parts_l, inst)
            top_w = top_l * (inst["scale"] if isinstance(inst["scale"], (int, float)) else inst["scale"][1]) + inst["y"]
            hero = True
            add_sil(inst["name"], an, "hero", hero, True, parts_w, top_w, src, note)
        elif inst.get("node") in PROP:
            key = inst["node"]
            spec = PROP[key]
            src = "spec-proxy"
            parts_l = [dict(p) for p in spec["parts"]]
            top_l = max(p["top"] for p in parts_l)
            if an in measured and measured[an][1]:
                # measured GLB: node-local bbox (m15 clears the kit packing transform)
                node = key
                lb = measured[an][2].get(node) if len(measured[an]) > 2 else None
                if lb is not None:
                    if an in ("airship_a", "airship_b"):
                        r = max(lb["max"][0] - lb["min"][0], lb["max"][2] - lb["min"][2]) / 4.0
                        parts_l = [dict(type="circle", cx=(lb["min"][0] + lb["max"][0]) / 2,
                                        cz=(lb["min"][2] + lb["max"][2]) / 2, r=r, top=lb["max"][1])]
                        top_l = lb["max"][1]
                    else:
                        hx = (lb["max"][0] - lb["min"][0]) / 2; hz = (lb["max"][2] - lb["min"][2]) / 2
                        parts_l = [dict(type="rect", cx=(lb["min"][0] + lb["max"][0]) / 2,
                                        cz=(lb["min"][2] + lb["max"][2]) / 2, hx=hx, hz=hz, top=lb["max"][1])]
                        top_l = lb["max"][1]
                    src = "glb:" + os.path.basename(measured[an][0]) + " (node-local)"
            parts_w = local_to_world_parts(parts_l, inst)
            sc = inst["scale"]; sy = sc if isinstance(sc, (int, float)) else sc[1]
            top_w = top_l * sy + inst["y"]
            add_sil(inst["name"], an, "airship" if key.startswith("airship") else "prop", False, False,
                    parts_w, top_w, src, spec["note"])

    # measured skyline nodes override spec-model
    if "mega_skyline" in measured and measured["mega_skyline"][1]:
        bb = measured["mega_skyline"][1]
        tw = sorted([n for n in bb if n.startswith("sky_tower_")])
        other = [n for n in bb if not n.startswith("sky_tower_") and n not in ("mega_skyline", "skyline_ring", "skyline_root")]
        ok = len(tw) >= 28
        if ok:
            sils = [s for s in sils if s["asset"] != "mega_skyline"]
            sky_src = "glb:" + os.path.basename(measured["mega_skyline"][0])
            for n in tw:
                v = bb[n]; cx = (v["min"][0] + v["max"][0]) / 2; cz = (v["min"][2] + v["max"][2]) / 2
                r = max(v["max"][0] - v["min"][0], v["max"][2] - v["min"][2]) / 2
                top = v["max"][1]
                parts = [dict(type="circle", cx=cx, cz=cz, r=r, top=top)]
                add_sil(n, "mega_skyline", "mega", top >= 300.0, True, parts, top, sky_src,
                        "measured node bbox, r=%.0f, az=%.1f" % (r, math.degrees(math.atan2(cz, cx)) % 360))
            for n in other:
                v = bb[n]
                if v["max"][1] < 80.0: continue
                cx = (v["min"][0] + v["max"][0]) / 2; cz = (v["min"][2] + v["max"][2]) / 2
                hx = (v["max"][0] - v["min"][0]) / 2; hz = (v["max"][2] - v["min"][2]) / 2
                top = v["max"][1]
                parts = [dict(type="rect", cx=cx, cz=cz, hx=hx, hz=hz, top=top)]
                add_sil(n, "mega_skyline", "mega", True, True, parts, top, sky_src,
                        "measured landmark bbox %.0fx%.0f, top %.0f" % (2 * hx, 2 * hz, top))

    # ── viewpoints ──
    def vp(name, x, z, fwd_deg, fwd_src, mode="fixed"):
        if fwd_deg is None:
            fr = None; fd = None
        else:
            fr = [round(math.cos(math.radians(fwd_deg)), 6), round(math.sin(math.radians(fwd_deg)), 6)]
            fd = r4(fwd_deg)
        return dict(name=name, x=r4(x), z=r4(z), eye_y=EYE_Y, forward_xz=fr, forward_deg=fd,
                    forward_source=fwd_src, mode=mode)
    start_yaw = -math.pi / 2
    start_fwd = math.degrees(math.atan2(math.cos(start_yaw), math.sin(start_yaw)))  # dir=(sin yaw, cos yaw)
    views = [
        vp("START", -22, -33.6, start_fwd,
           "src/vehicle/physics.js:40 fwd=(sin yaw, cos yaw); START.heading=-pi/2 (src/config.js) -> az 180 (west)"),
        vp("hub", 0, 0, None, "centre of a ring of megastructures; no heading -> best of 12 overlapping 120deg sectors (30deg step) reported; all 12 sectors also audited", mode="best_sector"),
        vp("SITE_N", 0, -175, -90.0, "SITES[0] N (0,-175), facing outward (north, -Z)"),
        vp("SITE_E", 175, 0, 0.0, "SITES[1] E (175,0), facing outward (east, +X)"),
        vp("SITE_S", 0, 175, 90.0, "SITES[2] S (0,175), facing outward (south, +Z)"),
        vp("SITE_W", -175, 0, 180.0, "SITES[3] W (-175,0), facing outward (west, -X)"),
    ]

    # ── sightline audit ──
    audit_views = {}
    for v in views:
        ex, ez = v["x"], v["z"]
        if v["mode"] == "best_sector":
            sectors = []
            for k in range(12):
                f = k * 30.0
                recs = [eval_silhouette(s, ex, ez, f) for s in sils]
                mega = [r for r in recs if r["counted"] and r["in_cone"]]
                q = [r for r in mega if r["qualifies"]]
                qh = [r for r in q if r["hero"]]
                sectors.append(dict(forward_deg=f, n_mega_in_cone=len(mega), n_qualifying=len(q),
                                    n_hero_qualifying=len(qh), qualifying=[r["id"] for r in q],
                                    hero_qualifying=[r["id"] for r in qh],
                                    pass_=bool(len(q) >= THRESH["min_mega_in_cone"] and len(qh) >= THRESH["min_hero_in_cone"])))
            best = max(sectors, key=lambda s: (s["pass_"], s["n_hero_qualifying"], s["n_qualifying"], -s["forward_deg"]))
            f = best["forward_deg"]
            recs = [eval_silhouette(s, ex, ez, f) for s in sils]
            mega = [r for r in recs if r["counted"] and r["in_cone"]]
            q = [r for r in mega if r["qualifies"]]; qh = [r for r in q if r["hero"]]
            min_q = min(s["n_qualifying"] for s in sectors); min_h = min(s["n_hero_qualifying"] for s in sectors)
            audit_views[v["name"]] = dict(
                viewpoint={k: v[k] for k in ("name", "x", "z", "eye_y", "forward_xz", "forward_deg", "forward_source", "mode")},
                forward_used_deg=f, sector_mode=True,
                sectors=[{k: s[k] for k in ("forward_deg", "n_mega_in_cone", "n_qualifying", "n_hero_qualifying", "qualifying", "hero_qualifying")} for s in sectors],
                min_over_sectors=dict(n_qualifying=min_q, n_hero_qualifying=min_h),
                n_mega_in_cone=len(mega), n_qualifying=len(q), n_hero_qualifying=len(qh),
                qualifying=[json_light(r) for r in q], hero_qualifying=[r["id"] for r in qh],
                structures_in_cone=[json_light(r) for r in mega],
                props_in_cone=[json_light(r) for r in recs if (not r["counted"]) and r["in_cone"] and (r["top_deg"] >= THRESH["elev_deg"] or r["width_deg"] >= THRESH["width_deg"])],
                pass_=bool(best["pass_"]))
        else:
            f = v["forward_deg"]
            recs = [eval_silhouette(s, ex, ez, f) for s in sils]
            mega = [r for r in recs if r["counted"] and r["in_cone"]]
            q = [r for r in mega if r["qualifies"]]; qh = [r for r in q if r["hero"]]
            audit_views[v["name"]] = dict(
                viewpoint={k: v[k] for k in ("name", "x", "z", "eye_y", "forward_xz", "forward_deg", "forward_source", "mode")},
                forward_used_deg=f, sector_mode=False,
                n_mega_in_cone=len(mega), n_qualifying=len(q), n_hero_qualifying=len(qh),
                qualifying=[json_light(r) for r in q], hero_qualifying=[r["id"] for r in qh],
                structures_in_cone=[json_light(r) for r in mega],
                props_in_cone=[json_light(r) for r in recs if (not r["counted"]) and r["in_cone"] and (r["top_deg"] >= THRESH["elev_deg"] or r["width_deg"] >= THRESH["width_deg"])],
                pass_=bool(len(q) >= THRESH["min_mega_in_cone"] and len(qh) >= THRESH["min_hero_in_cone"]))
    all_pass = all(a["pass_"] for a in audit_views.values())

    # ── layout checks ──
    # footprint polygons of every silhouette (for conflicts) — megas + props (props only where they have ground footprint)
    def sil_polys(s):
        # union of part polygons (list of polys)
        return [part_poly(p) for p in s["parts"]]

    conflicting = []
    # pairwise conflicts among counted megas and props (skip skyline vs skyline, airships vs all)
    ground_sils = [s for s in sils if not s["id"].startswith("airship_")]
    for i in range(len(ground_sils)):
        for j in range(i + 1, len(ground_sils)):
            a, b = ground_sils[i], ground_sils[j]
            if a["asset"] == "mega_skyline" and b["asset"] == "mega_skyline":
                continue
            depth = 0.0
            for pa in sil_polys(a):
                for pb in sil_polys(b):
                    if sat_overlap(pa, pb):
                        depth = max(depth, sat_depth(pa, pb))
            if depth > 0.0:
                conflicting.append(dict(a=a["id"], b=b["id"], kind="footprint_overlap", overlap_m=r4(depth),
                                        a_asset=a["asset"], b_asset=b["asset"]))
    # r>=300 rule
    rviol = []
    for inst in insts:
        rr = math.hypot(inst["x"], inst["z"])
        if inst["asset"] in ("mega_skyline",): continue
        if rr < 300.0 - 0.05:   # 1e-4 coordinate rounding on the 300.000 m ring
            rviol.append(dict(name=inst["name"], r=r4(rr)))
    # ring (skyline r=820) conflict windows: azimuth where ring point is within tower_r of a giant footprint
    sky_tower_sils_pre = [s for s in sils if s["asset"] == "mega_skyline" and s["id"].startswith("sky_tower_")]
    tower_r = 32.0
    if sky_tower_sils_pre:
        tower_r = max(p.get("r", 0.0) for s_ in sky_tower_sils_pre for p in s_["parts"])
    elif towers:
        tower_r = max(t["radius_m"] for t in towers)
    ring_windows = []
    for s in sils:
        if not s["counted"] or s["asset"] == "mega_skyline": continue
        hit_az = []
        for step in range(1440):
            azd = step * 0.25
            px, pz = pol(820.0, azd)
            if any(dist_point_to_part(px, pz, p) <= tower_r for p in s["parts"]):
                hit_az.append(azd)
        if hit_az:
            # merge into windows (handle wrap)
            wins = []; cur = [hit_az[0], hit_az[0]]
            for a in hit_az[1:]:
                if a - cur[1] <= 0.2501: cur[1] = a
                else: wins.append(cur); cur = [a, a]
            wins.append(cur)
            if len(wins) > 1 and wins[0][0] <= 0.25 and wins[-1][1] >= 359.74:
                wins[0] = [wins[-1][0] - 360.0, wins[0][1]]; wins.pop()
            for w in wins:
                ring_windows.append(dict(feature=s["id"], az_from=r4(w[0]), az_to=r4(w[1]),
                                         note="ring r=820 footprint (tower r<=%.0f m)" % tower_r))
    ring_conflict_towers = []
    if sky_tower_sils_pre:
        for s_ in sky_tower_sils_pre:
            for c in conflicting:
                if "skyline" not in c["a_asset"] and "skyline" not in c["b_asset"]:
                    continue
                tw_id = c["a"] if (c["a_asset"] == "mega_skyline") else c["b"]
                if tw_id == s_["id"]:
                    other = c["b"] if tw_id == c["a"] else c["a"]
                    azv = math.degrees(math.atan2(s_["parts"][0]["cz"], s_["parts"][0]["cx"])) % 360.0
                    ring_conflict_towers.append(dict(tower=s_["id"], az_deg=r4(azv), collides_with=other,
                                                     overlap_m=c["overlap_m"]))
    else:
        for t in towers:
            for w in ring_windows:
                lo, hi = w["az_from"], w["az_to"]
                a = t["az_deg"]
                for cand in (a, a - 360.0, a + 360.0):
                    if lo <= cand <= hi:
                        ring_conflict_towers.append(dict(tower=t["id"], az_deg=t["az_deg"], collides_with=w["feature"]))
                        break
    # skyline fingerprint
    sky_towers = [s for s in sils if s["asset"] == "mega_skyline"]
    sky_in = []; sky_out = []
    for s in sky_towers:
        for p in s["parts"]:
            d = math.hypot(p["cx"], p["cz"])
            rr = p.get("r", 0.0)
            sky_in.append(d - rr); sky_out.append(d + rr)
    # every instance radius (excluding skyline origin)
    radii = [math.hypot(i["x"], i["z"]) for i in insts if i["asset"] != "mega_skyline"]

    fixes = [
        dict(id="FIX-1", topic="maglev span count per ring (brief '~36 spans each' is impossible)",
             brief="WP m15: maglev_span (120 m) rings at R=340 and R=372, 'each ~36 segments'",
             finding="A 120 m straight span tangent at R covers 2*atan(60/R): 20.02deg at R=340, 18.32deg at R=372. "
                     "36 spans per ring (4320 m) is 2.02x / 1.85x the ring circumference (2136 m / 2337 m): every span would be doubled on itself.",
             fix="n = ceil(2*pi*R/120) -> 18 spans on R340 (step 20deg, az0 0deg, sx=2R*tan(pi/18)/120=0.999186) and "
                 "20 spans on R372 (step 18deg, az0 8deg, sx=0.981984): 38 spans total, closed rings. Pylons every other span: 9 + 10 = 19. "
                 "m15 megacity.js already uses n=18/20 (confirmed in its source); see FIX-5 for the remaining chord formula.",
             severity="red"),
        dict(id="FIX-2", topic="light_pylon radius band vs r>=300 rule",
             brief="WP m15: light_pylon x12 at r290-480; same WP: everything at r>=300 m",
             finding="r290 sits inside the 300 m exclusion; radii in 325..387 m collide with the maglev decks (R340 deck z +-8 -> 332..348, R372 -> 364..380).",
             fix="m15 DEFAULT_PLAN uses az 15+30k with alternating r=300 (even) / r=480 (odd): all >=300 and outside 325..387. Plan mirrors that. "
                 "Earlier draft radii [304..460] were also compliant; m15's [300,480] is the canonical one.",
             severity="amber"),
        dict(id="FIX-3", topic="airship headings / flight envelopes (ry not given in brief)",
             brief="mega_airships: 2x airship_a + 2x airship_b placed by coordinates only",
             finding="hull +Z is the nose; a static ry=0 would fly them sideways. update() keeps them under r<=1100 and the orbit radius is their placement radius "
                     "(437 m for airship_a_1, 541 m for airship_b_2 -> stays inside the r=820 skyline ring); the pingpong segment (430,190,320)->(250,196,600) stays r<=660.",
             fix="m15 DEFAULT_PLAN.airships: airship_a_1 orbit dir +1 4.5 m/s, airship_a_2 static (ry=faceCentre) bob 1.2 m, "
                 "airship_b_1 pingpong to (250,196,600) 5 m/s, airship_b_2 orbit dir -1 3.5 m/s; all bob 1.2-1.6 m @0.1 Hz. "
                 "Plan ry mirrors m15's airshipMatrix(s, t=0). None of the three paths reaches r=820 (towers) or r=1100.",
             severity="amber"),
        dict(id="FIX-4", topic="skyline ring r=820 crosses three placed giants",
             brief="m4 towers on a local r=820 ring (origin = hub) + m15 fixed landmark placements",
             finding="spire skirt (r~95 at r=762), arcology_a 340x300 at r=788, arcology_b twin axis+podium at r=825 extend across r=820. See layout_checks.ring_windows.",
             fix="m4/m15 should omit (or skip at placement) the sky_tower_* slots whose azimuth falls inside ring_windows; flagged RED for the coordinator. Windows: "
                 + "; ".join("%s az [%.1f, %.1f]" % (w["feature"], w["az_from"], w["az_to"]) for w in ring_windows)
                 + ". m15 merges static geometry by material, so a colliding tower is a visual interpenetration only (no physics), but it would look like a tower growing out of the spire skirt.",
             severity="red"),
        dict(id="FIX-5", topic="m15 maglev span x-scale uses sin instead of tan (1.8 m / 1.5 m seam gaps)",
             brief="m15 megacity.js: chord = 2*R*Math.sin(Math.PI/n); sx = chord/spanLen; ry = th + PI/2, span centre on radius R",
             finding="With the span centre ON the circle, the end-to-end half-angle is atan(sin(pi/n)) < pi/n: "
                     "R340/n18 -> 9.851deg vs 10deg -> 1.82 m gap between consecutive span ends; R372/n20 -> 8.892deg vs 9deg -> 1.45 m gap. "
                     "Odd spans have no pylon (pylonEvery=2) and would visually float 1.8 m short at both ends.",
             fix="In megacity.js use const chord = 2 * R * Math.tan(Math.PI / n); (sx = 0.999186 / 0.981984) "
                 "-> span ends meet exactly at the polygon vertices (seam gap 0). m15 already applied this at 04:02 (megacity.js:587) — verified in source.",
             severity="red"),
        dict(id="FIX-6", topic="m15 maglev ry = th + pi/2 is RADIAL, not tangent (spans, pylons, stations)",
             brief="m15 megacity.js: `const ry = th + Math.PI / 2;` for spans and pylons; stations `ry = st.angle + Math.PI / 2`; selftest asserts it as 'tangent heading'",
             finding="three.js R_y(theta) maps local +X (1,0,0) to (cos theta, -sin theta) in (x,z). With theta = th + pi/2 that is (-sin th, -cos th): "
                     "radial inward at th=45deg, radial outward at th=135deg (measured in three r169: dot with CCW tangent = -0.000 at 45/135, -1.0 at 0). "
                     "Only at th = 0/90/180/270 does it happen to be tangent. The 120 m spans would stick out radially like a pinwheel instead of closing the ring.",
             fix="Use ry = -th - Math.PI/2 for spans, pylons and stations (local +X -> (-sin th, +cos th) = CCW tangent, dot = +1.000 at every th; verified in three). "
                 "Local +Z then points inward (-cos th, -sin th) so the 16 m pylon arm still straddles the deck. Update the selftest assertion to Math.abs(ry - (-th - Math.PI/2)). "
                 "Plan JSON uses the corrected ry. Reported to m15.",
             severity="red"),
        dict(id="FIX-7", topic="light_pylon_04 / _10 coincide with neon_arch_01 / _03",
             brief="m15 DEFAULT_PLAN.ads: light_pylon az 15+30k alternating r=300 (even) / 480 (odd); neon_arch az 45/135/225/315 at r=300",
             finding="k=4 -> az 135 r=300 lands on neon_arch_01 (r=300, az 135); k=10 -> az 315 r=300 lands on neon_arch_03: 10.7 m / 10.4 m footprint overlap (measured local bboxes).",
             fix="Push light_pylon k=4 and k=10 to r=480 (radii [300,480,300,480,480,480,300,480,300,480,480,480]): 0 overlaps with every measured prop/giant footprint (SAT checked). Plan mirrors it.",
             severity="amber"),
    ]
    red_flags = []
    if not all_pass:
        red_flags.append("SIGHTLINE: at least one viewpoint fails the front-120deg / >=2 mega / >=1 hero rule — see audit.views")
    if ring_conflict_towers:
        red_flags.append("SKYLINE_RING: %d skyline towers collide with a placed giant/landmark: %s"
                         % (len(ring_conflict_towers),
                            ", ".join("%s(az %.1f, vs %s)%s" % (c["tower"], c["az_deg"], c["collides_with"],
                                                                 (" %.1fm" % c["overlap_m"]) if "overlap_m" in c else "")
                                      for c in ring_conflict_towers)))
    if conflicting:
        red_flags.append("FOOTPRINT_OVERLAP: %d ground footprint overlaps: %s"
                         % (len(conflicting), "; ".join("%s x %s (%.1f m)" % (c["a"], c["b"], c["overlap_m"]) for c in conflicting[:10])))
    if rviol:
        red_flags.append("R_GE_300: %d instances inside r<300: %s" % (len(rviol), rviol))

    plan = dict(
        schema="rsb.megacity_plan/v1",
        round="RED STARBASE Round 7 — Neon Afterglow megacity",
        generated_by=".ultramath/smy2g33zh/m16/scripts/make_plan.py",
        coordinate_system=dict(up="+Y", east="+X", south="+Z", units="m",
                               yaw="three.js rotation.y: local +Z -> (sin ry, cos ry); local +X -> (cos ry, -sin ry); facing hub = atan2(-x, -z)",
                               az_deg="atan2(dz, dx): 0=+X(east), 90=+Z(south), 180=-X(west), -90=-Z(north)"),
        eye_height_m=EYE_Y,
        thresholds=THRESH,
        palette_materials=PALETTE,
        sources=dict(
            instances="m15 brief standard layout (problem statement WP m15)",
            giant_dimensions="m1..m9 brief; " + ("measured from sibling GLBs where present" if measured else "spec proxies (no sibling GLB measured yet)"),
            measured_glbs=sorted("%s <- %s" % (k, os.path.basename(v[0])) for k, v in measured.items() if v[1]),
            skyline=sky_src,
            start_heading="src/config.js START.heading=-Math.PI/2; src/vehicle/physics.js:40 fwd=(sin yaw, cos yaw)"),
        counts=dict(instances=len(insts),
                    giants=sum(1 for i in insts if i["group"] == "giant"),
                    transit=sum(1 for i in insts if i["group"] == "transit"),
                    props=sum(1 for i in insts if i["group"] == "prop"),
                    airships=sum(1 for i in insts if i["group"] == "airship"),
                    silhouettes=len(sils),
                    counted_megas=sum(1 for s in sils if s["counted"]),
                    skyline_nodes=len(sky_towers),
                    min_instance_radius_m=r4(min(radii))),
        instances=insts,
        maglev_rings=ring_meta,
        skyline=dict(source=sky_src,
                     ring_radius_m=820.0,
                     towers=towers if sky_src.startswith("spec") else [
                         dict(id=s["id"],
                              az_deg=r4(math.degrees(math.atan2(s["parts"][0]["cz"], s["parts"][0]["cx"])) % 360),
                              radius_m=r4(s["parts"][0].get("r", max(s["parts"][0].get("hx", 0), s["parts"][0].get("hz", 0)))),
                              top_m=r4(s["top_m"]), hero=s["hero"], kind=s.get("note", ""))
                         for s in sky_towers],
                     landmarks=lms if sky_src.startswith("spec") else []),
        silhouettes=[dict(id=s["id"], asset=s["asset"], role=s["role"], hero=s["hero"], counted=s["counted"],
                          top_m=r4(s["top_m"]), source=s["source"], parts=s["parts"], **({"note": s["note"]} if "note" in s else {}))
                     for s in sils],
        viewpoints=views,
        audit=dict(
            method="eye at (x, y=3, z); structures counted if silhouette centre azimuth is within +-60deg of forward; "
                   "width = angular span of footprint boundary; top_deg = atan2(top_m - 3, horizontal distance to centre) "
                   "(top_near_deg uses nearest footprint point); qualifies = in_cone AND (top_deg >= 10 OR width_deg >= 12); "
                   "hero = spire / arcology_a x2 / arcology_b / gate / refinery / skyline landmarks / towers >= 300 m",
            views={k: v for k, v in audit_views.items()},
            summary=dict(all_pass=all_pass,
                         per_view={k: dict(pass_=v["pass_"], forward_used_deg=v["forward_used_deg"],
                                           n_mega_in_cone=v["n_mega_in_cone"], n_qualifying=v["n_qualifying"],
                                           n_hero_qualifying=v["n_hero_qualifying"],
                                           hero_qualifying=v["hero_qualifying"]) for k, v in audit_views.items()})),
        layout_checks=dict(
            ring_closure=ring_meta,
            min_instance_radius_m=r4(min(radii)),
            r_ge_300_violations=rviol,
            footprint_overlaps=conflicting,
            skyline_inner_edge_m=r4(min(sky_in) if sky_in else 0),
            skyline_outer_edge_m=r4(max(sky_out) if sky_out else 0),
            ring_windows=ring_windows,
            ring_tower_slots_to_skip=[c["tower"] for c in ring_conflict_towers],
            ring_conflicting_towers=ring_conflict_towers),
        fixes=fixes,
        red_flags=red_flags,
    )
    return plan

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--measure", action="store_true", help="read sibling GLB node bboxes from ../m*/out/")
    ap.add_argument("--glb-dir", default=os.path.join(HOME, ".."), help="parent dir holding m1..m15 dirs")
    a = ap.parse_args()
    plan = build_plan(a.glb_dir if a.measure else None)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
    print("wrote", a.out, "(%d bytes)" % os.path.getsize(a.out))
    print("instances=%d counted_megas=%d min_r=%.1f" % (plan["counts"]["instances"], plan["counts"]["counted_megas"], plan["counts"]["min_instance_radius_m"]))
    for k, v in plan["audit"]["views"].items():
        print("  %-7s fwd=%6.1f  mega_in_cone=%2d  qualifying=%2d  hero=%d  %s  %s"
              % (k, v["forward_used_deg"], v["n_mega_in_cone"], v["n_qualifying"], v["n_hero_qualifying"],
                 "PASS" if v["pass_"] else "FAIL", ",".join(v["hero_qualifying"])))
    print("all_pass:", plan["audit"]["summary"]["all_pass"])
    for rf in plan["red_flags"]:
        print("RED:", rf)
    for fx in plan["fixes"]:
        print("FIX[%s] %s: %s" % (fx["severity"], fx["topic"], fx["fix"][:140]))
    return 0 if plan["audit"]["summary"]["all_pass"] else 1

if __name__ == "__main__":
    sys.exit(main())
