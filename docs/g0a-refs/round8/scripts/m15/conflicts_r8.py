#!/usr/bin/env python3
"""conflicts_r8.py — R7 placeholder × R8 insertion conflict audit + m12 plan validation (m15).

Two layers:
  A. Brief-level pre-analysis (works with or without the m12 plan):
     the two new rings (rimwall r=440 x 12 segments at az 15+30k, depth 48, buttress towers +8 m
     inward; skyring r=264 y=96 spans + 6 piers) against the R7 placeholder table
     (9 giant circles, 20 preserved skyline towers, billboard_a/b/c, neon_arch, light_pylon,
     maglev) with the Round-8 moves applied (billboard_c 455 -> 392, light_pylon outer 480 -> 492).
  B. m12 plan validation (when ../m12/out/round8_plan.json exists):
     droppedSkyline list, rimwall / skyring instance geometry vs the brief, ring-axis yaw rule
     (ry = -theta - pi/2 for ring pieces), residual footprint overlaps between the placed R8
     structures and the R7 structures (with droppedSkyline removed) and between R8 pieces.

Writes: audits/m12_conflicts.json, out/m12-plan-conflicts.md (and audits/m12_conflicts.md which
grandeur_scorecard.py embeds into GRANDEUR-SCORECARD.md).

Usage: python3 .ultramath/smy2ic203/m15/out/conflicts_r8.py [--provisional] [--json ...]
"""
import argparse, glob, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
sys.path.insert(0, HERE)
import verify_round8 as V          # noqa: E402
import grandeur_scorecard as G     # noqa: E402

# R7 placeholder table (brief, x=east z=south)
R7_GIANTS = [
    ("spire", -300.0, -700.0, 100.0), ("arco_a1", 720.0, -320.0, 210.0), ("arco_a2", 980.0, 240.0, 150.0),
    ("arco_b", -640.0, 520.0, 230.0), ("gate", 170.0, 520.0, 105.0), ("refinery", 520.0, 160.0, 215.0),
    ("dome", 253.0, -780.0, 172.0), ("monolith", 459.0, -680.0, 32.0), ("antenna", -410.0, 710.0, 55.0),
]
R7_TOWERS = [
    (537, -640, 55, 310), (0, -830, 45, 270), (-141, -801, 40, 260), (-539, -642, 55, 230), (-633, -531, 45, 220),
    (-697, -402, 45, 210), (-783, -285, 45, 200), (-795, -140, 45, 190), (-819, 144, 60, 170), (-754, 275, 50, 160),
    (-537, 640, 45, 130), (-284, 780, 45, 110), (-143, 810, 50, 100), (0, 816, 45, 90), (142, 803, 45, 80),
    (285, 782, 45, 70), (523, 623, 45, 50), (638, 535, 45, 40), (706, 408, 55, 30), (776, 282, 45, 20),
]
RIM_R = 440.0
RIM_HALF_TAN = 114.0
RIM_HALF_RAD = 24.0
RIM_TOWER_IN = 8.0
SKY_R = 264.0
SKY_PIER_R = 14.0            # 20x20 base
R8_RING_PIECES = {"rimwall_a", "rimwall_b", "skyring_span", "skyring_pier"}


# ───────────────────────────── polygons ─────────────────────────────
def _pol(R, az_deg):
    a = math.radians(az_deg)
    return R * math.cos(a), R * math.sin(a)


def rimwall_poly(az_deg):
    """Segment rectangle in world xz: chord 228 long (tangent), 48 deep, +8 m tower protrusion inward."""
    a = math.radians(az_deg)
    ux, uz = math.cos(a), math.sin(a)
    tx, tz = -math.sin(a), math.cos(a)
    r0 = RIM_R - RIM_HALF_RAD - RIM_TOWER_IN
    r1 = RIM_R + RIM_HALF_RAD
    return [(rr * ux + tt * tx, rr * uz + tt * tz)
            for rr, tt in ((r0, -RIM_HALF_TAN), (r0, RIM_HALF_TAN), (r1, RIM_HALF_TAN), (r1, -RIM_HALF_TAN))]


def rect_from_inst(inst, hx, hz):
    x, z, ry = inst["x"], inst["z"], inst.get("ry", 0.0)
    c, s = math.cos(ry), math.sin(ry)
    return [(x + a * c + b * s, z - a * s + b * c)
            for a, b in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]


def circle_poly(cx, cz, r, n=16):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def part_poly(p):
    if p["type"] == "circle":
        return circle_poly(p["cx"], p["cz"], p["r"])
    if "poly" in p:
        return list(p["poly"])
    cx, cz, hx, hz = p["cx"], p["cz"], p["hx"], p["hz"]
    return [(cx - hx, cz - hz), (cx + hx, cz - hz), (cx + hx, cz + hz), (cx - hx, cz + hz)]


def _seg_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _pip(px, pz, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if (z1 > pz) != (z2 > pz):
            xi = x1 + (pz - z1) * (x2 - x1) / (z2 - z1)
            if px < xi:
                inside = not inside
    return inside


def dist_point_poly(px, pz, poly):
    if _pip(px, pz, poly):
        return 0.0
    n = len(poly)
    return min(_seg_dist(px, pz, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1])
               for i in range(n))


def sat_overlap_depth(A, B):
    """Convex polygon overlap depth (m) via SAT; 0 if disjoint."""
    def axes(P):
        out = []
        for i in range(len(P)):
            x1, z1 = P[i]; x2, z2 = P[(i + 1) % len(P)]
            dx, dz = x2 - x1, z2 - z1
            L = math.hypot(dx, dz)
            if L > 1e-9:
                out.append((-dz / L, dx / L))
        return out
    best = 1e30
    for ax, az in axes(A) + axes(B):
        pa = [p[0] * ax + p[1] * az for p in A]
        pb = [p[0] * ax + p[1] * az for p in B]
        ov = min(max(pa), max(pb)) - max(min(pa), min(pb))
        if ov <= 1e-6:
            return 0.0
        best = min(best, ov)
    return best if best < 1e29 else 0.0


def shape_overlap(A, B):
    """A/B: dict(kind='poly', poly=[...]) or dict(kind='circle', cx, cz, r). Returns depth (m)."""
    if A["kind"] == "circle" and B["kind"] == "circle":
        d = math.hypot(A["cx"] - B["cx"], A["cz"] - B["cz"])
        return max(0.0, A["r"] + B["r"] - d)
    if A["kind"] == "circle" and B["kind"] == "poly":
        return max(0.0, A["r"] - dist_point_poly(A["cx"], A["cz"], B["poly"]))
    if A["kind"] == "poly" and B["kind"] == "circle":
        return max(0.0, B["r"] - dist_point_poly(B["cx"], B["cz"], A["poly"]))
    return sat_overlap_depth(A["poly"], B["poly"])


def _bbox_of_poly(poly):
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    return min(xs), max(xs), min(zs), max(zs)


def _bbox_gap(pa, pb):
    a = _bbox_of_poly(pa); b = _bbox_of_poly(pb)
    return max(a[0] - b[1], b[0] - a[1], a[2] - b[3], b[2] - a[3])


# ───────────────────────────── shapes from R7 plan ─────────────────────────────
def r7_counted_shapes(r7):
    """Counted R7 megastructures (heroes + skyline towers) from the R7 plan silhouettes -> world polys."""
    out = []
    for s in r7["silhouettes"]:
        if not s.get("counted"):
            continue
        polys = [part_poly(p) for p in s["parts"]]
        out.append(dict(id=s["id"], asset=s["asset"], hero=bool(s.get("hero")), polys=polys,
                        top=s.get("top_m", 0.0), y0=0.0, y1=float(s.get("top_m", 0.0))))
    return out


def r7_prop_shapes(r7):
    """R7 props (billboards / pylons / arches) as footprint polygons, R8 moves applied."""
    out = []
    for s in r7["silhouettes"]:
        if s.get("counted"):
            continue
        if s["asset"] not in ("mega_holo_ads",):
            continue
        cx = sum(p["cx"] for p in s["parts"]) / len(s["parts"])
        cz = sum(p["cz"] for p in s["parts"]) / len(s["parts"])
        d = math.hypot(cx, cz)
        # R8 brief moves: billboard_c r455->392, light_pylon outer 480->492
        shift = 0.0
        if s["id"].startswith("billboard_c") and 430 <= d <= 480:
            shift = 392.0 - d
        elif s["id"].startswith("light_pylon") and 460 <= d <= 500:
            shift = 492.0 - d
        polys = []
        r = max(max(math.hypot(x - cx, z - cz) for x, z in part_poly(p)) for p in s["parts"])
        top = float(s.get("top_m", 0.0))
        for p in s["parts"]:
            poly = part_poly(p)
            if shift:
                ux, uz = cx / d, cz / d
                poly = [(x + ux * shift, z + uz * shift) for x, z in poly]
            polys.append(poly)
        out.append(dict(id=s["id"], asset=s["asset"], cx=cx + (cx / d * shift if shift else 0.0),
                        cz=cz + (cz / d * shift if shift else 0.0), polys=polys, moved=round(shift, 1), r=r,
                        y0=0.0, y1=top))
    return out


# ───────────────────────────── ring × R7 pre-analysis ─────────────────────────────
def ring_preanalysis(r7):
    rows = []
    # rimwall vs R7 giants / preserved towers
    for k in range(12):
        az = 15 + 30 * k
        poly = rimwall_poly(az)
        for nm, cx, cz, R in R7_GIANTS:
            d = dist_point_poly(cx, cz, poly)
            ov = R - d
            if ov > 0:
                rows.append(dict(ring="rimwall", seg=k, az=az, other=nm, kind="giant", overlap_m=round(ov, 1)))
        for x, z, R, taz in R7_TOWERS:
            d = dist_point_poly(x, z, poly)
            ov = R - d
            if ov > 0:
                rows.append(dict(ring="rimwall", seg=k, az=az, other="tower_az%d_r%d" % (taz, R), kind="skyline", overlap_m=round(ov, 1)))
    # rimwall vs R7 props (R8 moves applied)
    props = r7_prop_shapes(r7)
    for k in range(12):
        az = 15 + 30 * k
        poly = rimwall_poly(az)
        sh = dict(kind="poly", poly=poly)
        for p in props:
            ov = 0.0
            for pp in p["polys"]:
                ov = max(ov, sat_overlap_depth(pp, poly))
            if ov > 0.0:
                rows.append(dict(ring="rimwall", seg=k, az=az, other=p["id"], kind="prop", overlap_m=round(ov, 1),
                                 moved=p["moved"]))
    # skyring band annulus [256,272] + piers r=14 at az 15+60k vs R7 counted + props
    for s in r7["silhouettes"]:
        for p in s["parts"]:
            poly = part_poly(p)
            rs = [math.hypot(x, z) for x, z in poly]
            if min(rs) <= SKY_R + 8 and max(rs) >= SKY_R - 8:
                rows.append(dict(ring="skyring_band", seg=None, az=round(math.degrees(math.atan2(p["cz"], p["cx"])), 1),
                                 other=s["id"], kind=s.get("role", "?"), overlap_m=round(min(max(rs) - (SKY_R - 8), 8 - min(rs)), 1)))
    for k in range(0, 12, 2):
        az = 15 + 30 * k
        px, pz = _pol(SKY_R, az)
        for s in r7["silhouettes"]:
            if s.get("counted"):
                for p in s["parts"]:
                    d = dist_point_poly(px, pz, part_poly(p))
                    if d < SKY_PIER_R:
                        rows.append(dict(ring="skyring_pier", seg=k, az=az, other=s["id"], kind="giant",
                                         overlap_m=round(SKY_PIER_R - d, 1)))
    # which rimwall segments survive (no conflict with giant/skyline/prop)
    hit = set(r["seg"] for r in rows if r["ring"] == "rimwall" and r["kind"] in ("giant", "skyline", "prop"))
    clear = [15 + 30 * k for k in range(12) if k not in hit]
    return dict(rows=sorted(rows, key=lambda r: (r["ring"], r["seg"] if r["seg"] is not None else -1, r["other"])),
                rimwall_conflict_segments=sorted(hit), rimwall_clear_segments=clear,
                n_conflicts=len(rows))


# ───────────────────────────── R8 shapes from the m12 plan ─────────────────────────────
def _glb_node_specs(assets, extra_dirs):
    cache = {}
    for a in assets:
        p = G._find_glb(a, extra_dirs)
        if p:
            try:
                cache[a] = V.node_local_bboxes(V.read_glb(p))
            except Exception:  # noqa: BLE001
                cache[a] = None
        else:
            cache[a] = None
    return cache


def r8_shapes_from_plan(plan, extra_dirs=()):
    """R8 instances -> footprint shapes (poly / circle) from measured GLB node bbox, fallback brief spec."""
    cache = _glb_node_specs(V.ORDER, extra_dirs)
    out = []
    for it in plan.get("instances", []):
        asset = it.get("asset"); node = it.get("node")
        if asset not in V.ORDER:
            continue
        sp = None
        ymin = ymax = None
        if cache.get(asset) and node in cache[asset]:
            mn, mx = cache[asset][node]
            ymin, ymax = mn[1], mx[1]
            b = G.R8_SPEC.get((asset, node), {})
            if b.get("shape") == "circle":
                cx = (mn[0] + mx[0]) / 2.0; cz = (mn[2] + mx[2]) / 2.0
                r = max(mx[0] - mn[0], mx[2] - mn[2]) / 2.0
                sp = dict(kind="circle_local", cx=cx, cz=cz, r=r)
            else:
                sp = dict(kind="rect_local", cx=(mn[0] + mx[0]) / 2.0, cz=(mn[2] + mx[2]) / 2.0,
                          hx=(mx[0] - mn[0]) / 2.0, hz=(mx[2] - mn[2]) / 2.0)
        else:
            b = G.R8_SPEC.get((asset, node))
            if not b:
                continue
            if b["shape"] == "circle":
                sp = dict(kind="circle_local", cx=b.get("cx", 0.0), cz=b.get("cz", 0.0), r=b["r"])
            else:
                sp = dict(kind="rect_local", cx=b.get("cx", 0.0), cz=b.get("cz", 0.0), hx=b["hx"], hz=b["hz"])
        x, z, ry = it["x"], it["z"], it.get("ry", 0.0)
        sc = it.get("scale", 1.0)
        sx = it.get("sx", 1.0); sz = it.get("sz", 1.0)
        if not it.get("sx") and isinstance(sc, (list, tuple)):
            sx, sz = sc[0], sc[2] if len(sc) > 2 else sc[0]
        elif not it.get("sx"):
            sx = sz = float(sc)
        c, s = math.cos(ry), math.sin(ry)
        if sp["kind"] == "circle_local":
            wx = x + sp["cx"] * c * sx + sp["cz"] * s * sz
            wz = z + (-sp["cx"] * s * sx + sp["cz"] * c * sz)
            shape = dict(kind="circle", cx=wx, cz=wz, r=sp["r"] * (sx + sz) / 2.0)
        else:
            poly = [(x + (a + sp["cx"]) * c * sx + (b + sp["cz"]) * s * sz,
                     z + (-(a + sp["cx"]) * s * sx + (b + sp["cz"]) * c * sz))
                    for a, b in ((-sp["hx"], -sp["hz"]), (sp["hx"], -sp["hz"]), (sp["hx"], sp["hz"]), (-sp["hx"], sp["hz"]))]
            shape = dict(kind="poly", poly=poly)
        iy = it.get("y", 0.0)
        sy = it.get("sy", 1.0)
        if ymin is None:
            y0, y1 = iy, iy + (G.R8_SPEC.get((asset, node), {}) or {}).get("top", 0.0)
        else:
            y0, y1 = iy + ymin * sy, iy + ymax * sy
        out.append(dict(id=it.get("name"), asset=asset, node=node, shape=shape,
                        x=x, y=iy, z=z, ry=ry, scale=it.get("scale", 1.0), y0=y0, y1=y1))
    return out


def _shape_of_polys(polys):
    # use largest part as the collision proxy for multi-part R7 silhouettes
    best = max(polys, key=lambda p: abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0])))
    return dict(kind="poly", poly=best)


def plan_validation(plan, r7, extra_dirs=()):
    rows = []
    insts = plan.get("instances") or []
    dropped = []
    for d in (plan.get("droppedSkyline") or []):
        dropped.append(d.get("name") if isinstance(d, dict) else str(d))
    res = dict(n_instances=len(insts), dropped_skyline=sorted(dropped), checks=[],
               ring_instances={}, residual_overlaps=[])
    # ring geometry + yaw rule
    def add(check, ok, detail):
        res["checks"].append(dict(check=check, ok=bool(ok), detail=detail))
    for asset, node, want_rs, want_y in (
            ("mega_rimwall", None, [RIM_R * math.cos(math.pi / 12), RIM_R], 0.0),
            ("mega_skyring", "skyring_span", [SKY_R * math.cos(math.pi / 12), SKY_R], 96.0),
            ("mega_skyring", "skyring_pier", [SKY_R * math.cos(math.pi / 12), SKY_R], 0.0)):
        sel = [it for it in insts if it.get("asset") == asset and (node is None or it.get("node") == node)]
        res["ring_instances"]["%s#%s" % (asset, node or "*")] = len(sel)
        if not sel:
            continue
        rs = [math.hypot(it["x"], it["z"]) for it in sel]
        ok_r = all(min(abs(r - w) for w in want_rs) <= 2.0 for r in rs)
        ok_y = all(abs(it.get("y", 0.0) - want_y) <= 0.5 for it in sel)
        add("%s#%s radius %s" % (asset, node or "*", "/".join("%.1f" % w for w in want_rs)), ok_r,
            "r in [%.1f, %.1f] over %d instances" % (min(rs), max(rs), len(sel)) if rs else "none")
        add("%s#%s y=%.0f" % (asset, node or "*", want_y), ok_y,
            "y in [%.1f, %.1f]" % (min(it.get("y", 0.0) for it in sel), max(it.get("y", 0.0) for it in sel)))
        if node in R8_RING_PIECES or asset == "mega_rimwall":
            errs = []
            for it in sel:
                th = math.atan2(it["z"], it["x"])
                want = -th - math.pi / 2.0
                e = (it.get("ry", 0.0) - want + math.pi) % (2 * math.pi) - math.pi
                errs.append(abs(e))
            add("%s axis ry=-theta-pi/2" % asset, max(errs) <= 0.02 if errs else True,
                "max |d ry| = %.4f rad over %d" % (max(errs) if errs else 0.0, len(sel)))
    # az coverage of rimwall segments present
    rims = [it for it in insts if it.get("asset") == "mega_rimwall"]
    azs = sorted(round((math.degrees(math.atan2(it["z"], it["x"])) % 360.0), 1) for it in rims)
    res["rimwall_azimuths"] = azs
    # residual overlaps (bbox-level, measured GLB node-local bboxes; height-aware)
    r8 = r8_shapes_from_plan(plan, extra_dirs)
    dropped_set = set(dropped)
    r7s = [s for s in r7_counted_shapes(r7) if s["id"] not in dropped_set]
    r7props = r7_prop_shapes(r7)
    proj_only = []
    def fmt_other(o):
        return "%s[%s]" % (o["id"], o.get("asset", "prop"))
    def vsep(a, b):
        return a["y1"] <= b["y0"] + 1.0 or b["y1"] <= a["y0"] + 1.0
    def record(d, a, b, kind, thr, yb=None):
        if d <= thr:
            return
        y0a, y1a = a.get("y0", 0.0), a.get("y1", 1e9)
        y0b, y1b = b.get("y0", 0.0), b.get("y1", 1e9)
        rec = dict(a=fmt_other(a), b=fmt_other(b), kind=kind, overlap_m=round(d, 1),
                   y=[[round(y0a), round(y1a)], [round(y0b), round(y1b)]])
        sep = (y1a <= y0b + 1.0) or (y1b <= y0a + 1.0)
        if sep:
            proj_only.append(rec)
        else:
            res["residual_overlaps"].append(rec)
    # R8 x R8 (skip same-asset ring adjacency: rimwall-rimwall, skyring span-span/pier-pier)
    for i in range(len(r8)):
        for j in range(i + 1, len(r8)):
            a, b = r8[i], r8[j]
            if a["asset"] == b["asset"] == "mega_rimwall":
                continue
            if a["asset"] == b["asset"] == "mega_skyring" and a["node"] == b["node"]:
                continue
            pa = a["shape"]["poly"] if a["shape"]["kind"] == "poly" else circle_poly(a["shape"]["cx"], a["shape"]["cz"], a["shape"]["r"])
            pb = b["shape"]["poly"] if b["shape"]["kind"] == "poly" else circle_poly(b["shape"]["cx"], b["shape"]["cz"], b["shape"]["r"])
            if _bbox_gap(pa, pb) > 0:
                continue
            record(shape_overlap(a["shape"], b["shape"]), a, b, "r8-r8", 0.05)
    # R8 x R7 counted (giants + kept skyline towers)
    for a in r8:
        for sh in r7s:
            d = 0.0
            for pl in sh["polys"]:
                d = max(d, shape_overlap(a["shape"], dict(kind="poly", poly=pl)))
            b = dict(id=sh["id"], asset=sh["asset"], y0=sh["y0"], y1=sh["y1"])
            record(d, a, b, "r8-r7", 0.05)
    # R8 x R7 props
    for a in r8:
        for pp in r7props:
            d = 0.0
            for poly in pp["polys"]:
                d = max(d, shape_overlap(a["shape"], dict(kind="poly", poly=poly)))
            b = dict(id=pp["id"], asset="prop", y0=pp["y0"], y1=pp["y1"])
            record(d, a, b, "r8-r7prop", 0.5)
    res["residual_overlaps"].sort(key=lambda r: (-r["overlap_m"], r["a"], r["b"]))
    proj_only.sort(key=lambda r: (-r["overlap_m"], r["a"], r["b"]))
    res["projection_only_overlaps"] = proj_only
    add("residual 3D overlaps", len(res["residual_overlaps"]) == 0,
        "%d height-overlapping bbox overlaps (>0.05 m; >0.5 m for props); %d ground-projection only (vertically clear)"
        % (len(res["residual_overlaps"]), len(proj_only)))
    return res


# ───────────────────────────── markdown ─────────────────────────────
def build_md(pre, val, provisional=False):
    L = []
    L.append("## ④ m12 plan conflicts & R7 placeholder avoidance (m15)")
    L.append("")
    L.append("### A. New rings vs R7 placeholder table (brief-level, independent of the plan)")
    L.append("")
    L.append("Rimwall ring r=440, 12 chord segments az=15°+30k (chord 228 m tangential, 48 m deep, buttress towers "
             "+8 m inward → radial band 408–464 m); skyring r=264 y=96 (band 256–272 m, 6 piers r=14 m).")
    L.append("R7 placeholders: 9 giant circles + 20 preserved skyline towers + holo-ad props (billboard_c moved "
             "455→392, light_pylon outer 480→492 as in the R8 brief).")
    L.append("")
    if pre["rows"]:
        L.append("| ring | seg / az | other | kind | overlap m |")
        L.append("|---|---|---|---|---:|")
        for r in pre["rows"]:
            L.append("| %s | %s | %s | %s | %.1f |" % (
                r["ring"], ("%s (az %s)" % (r["seg"], r["az"])) if r["seg"] is not None else ("az %s" % r["az"]),
                r["other"], r["kind"], r["overlap_m"]))
        L.append("")
    L.append("- **rimwall segments in conflict** (az): %s" % (", ".join(str(a) for a in
             sorted(15 + 30 * r["seg"] for r in pre["rows"] if r["ring"] == "rimwall")) or "none"))
    L.append("- **rimwall segments clear** (az): %s (%d / 12)" % (", ".join(str(a) for a in pre["rimwall_clear_segments"]),
                                                                  len(pre["rimwall_clear_segments"])))
    L.append("- skyring band / piers conflict rows: %d" % sum(1 for r in pre["rows"] if r["ring"].startswith("skyring")))
    L.append("")
    L.append("### B. m12 round8_plan.json decisions")
    L.append("")
    if val is None:
        L.append("_m12 `out/round8_plan.json` not present yet — this section is filled when it lands._")
        L.append("")
        return "\n".join(L) + "\n"
    L.append("- instances: **%d**; droppedSkyline: **%d** → %s" % (
        val["n_instances"], len(val["dropped_skyline"]),
        ", ".join(val["dropped_skyline"]) if val["dropped_skyline"] else "(none)"))
    L.append("- rimwall instances: %d at az %s" % (len(val.get("rimwall_azimuths", [])),
                                                   ", ".join(str(a) for a in val.get("rimwall_azimuths", []))))
    L.append("- ring instances: %s" % ", ".join("%s=%d" % (k, v) for k, v in sorted(val["ring_instances"].items())))
    L.append("")
    L.append("| consistency check | verdict | detail |")
    L.append("|---|---|---|")
    for c in val["checks"]:
        L.append("| %s | %s | %s |" % (c["check"], "PASS" if c["ok"] else "FAIL", c["detail"]))
    L.append("")
    if val["residual_overlaps"]:
        L.append("**Residual height-overlapping bbox overlaps in the m12 plan** (%d) — measured node-local bbox proxies:"
                 % len(val["residual_overlaps"]))
        L.append("")
        L.append("| a | b | kind | overlap m | y span a | y span b |")
        L.append("|---|---|---|---:|---|---|")
        for r in val["residual_overlaps"]:
            L.append("| %s | %s | %s | %.1f | %s | %s |" % (
                r["a"], r["b"], r["kind"], r["overlap_m"],
                "%s–%s" % tuple(r["y"][0]), "%s–%s" % tuple(r["y"][1])))
        L.append("")
    else:
        L.append("**Residual height-overlapping bbox overlaps in the m12 plan: none.**")
        L.append("")
    po = val.get("projection_only_overlaps") or []
    if po:
        L.append("<details><summary>Ground-projection-only bbox overlaps (vertically clear, informational): %d</summary>" % len(po))
        L.append("")
        L.append("| a | b | kind | overlap m | y span a | y span b |")
        L.append("|---|---|---|---:|---|---|")
        for r in po:
            L.append("| %s | %s | %s | %.1f | %s | %s |" % (
                r["a"], r["b"], r["kind"], r["overlap_m"],
                "%s–%s" % tuple(r["y"][0]), "%s–%s" % tuple(r["y"][1])))
        L.append("")
        L.append("</details>")
        L.append("")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="R8 conflicts & m12 plan validation (m15)")
    ap.add_argument("--r7-plan", default=G.R7_PLAN)
    ap.add_argument("--r8-plan", default=G.R8_PLAN)
    ap.add_argument("--provisional", action="store_true")
    ap.add_argument("--glb-dir", action="append", default=[])
    ap.add_argument("--json", default=os.path.join(MYDIR, "audits", "m12_conflicts.json"))
    ap.add_argument("--md", default=os.path.join(HERE, "m12-plan-conflicts.md"))
    ap.add_argument("--scorecard-md", default=os.path.join(MYDIR, "audits", "m12_conflicts.md"))
    a = ap.parse_args()
    r7 = json.load(open(a.r7_plan, encoding="utf8"))
    pre = ring_preanalysis(r7)
    val = None
    provisional = False
    if not a.provisional and os.path.isfile(a.r8_plan):
        plan = json.load(open(a.r8_plan, encoding="utf8"))
        val = plan_validation(plan, r7, a.glb_dir)
        src = os.path.relpath(a.r8_plan, REPO)
    elif a.provisional:
        plan = G.provisional_plan()
        val = plan_validation(plan, r7, a.glb_dir)
        provisional = True
        src = "PROVISIONAL"
    else:
        src = None
    md = build_md(pre, val, provisional)
    with open(a.md, "w", encoding="utf8") as f:
        f.write(md)
    with open(a.scorecard_md, "w", encoding="utf8") as f:
        f.write(md)
    rep = dict(schema="rsb.m12_conflicts/v1", plan=src, provisional=provisional,
               preanalysis=pre, validation=val)
    with open(a.json, "w", encoding="utf8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1); f.write("\n")
    print("pre-analysis: %d conflict rows; rimwall conflict segs az=%s; clear=%d/12" % (
        pre["n_conflicts"], sorted(15 + 30 * r["seg"] for r in pre["rows"] if r["ring"] == "rimwall"),
        len(pre["rimwall_clear_segments"])))
    if val:
        print("plan %s: instances=%d droppedSkyline=%d residual_overlaps=%d checks_pass=%d/%d" % (
            src, val["n_instances"], len(val["dropped_skyline"]), len(val["residual_overlaps"]),
            sum(1 for c in val["checks"] if c["ok"]), len(val["checks"])))
        for c in val["checks"]:
            if not c["ok"]:
                print("  FAIL", c["check"], c["detail"])
    else:
        print("plan: missing (pre-analysis only)")
    print("wrote", a.md, a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
