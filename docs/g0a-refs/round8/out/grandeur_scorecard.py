#!/usr/bin/env python3
"""grandeur_scorecard.py — RED STARBASE Round 8 「天穹围城」 grandeur scorecard (m15).

Compares the Round 7 baseline plan (docs/g0a-refs/round7/out/megacity_plan.json) against the
Round 8 plan (../m12/out/round8_plan.json) on the same silhouette model:

  eye height 3.0 m; a structure is "in view" when its silhouette centre azimuth is within +/-60 deg
  of the view heading (same rule as the R7 make_plan.py audit).
  angular silhouette area = sum over in-view counted megastructures of  width_deg * top_deg   [deg^2]
      width_deg = angular span of the footprint boundary seen from the eye
      top_deg   = atan2(top_m - eye_y, horizontal distance to the silhouette centre)
  max elevation  = max top_deg over the in-view structures
  layer bands    = how many of the five height bands [250,350) [400,470) [500,720) [780,950)
                   [1100,inf) hold at least one in-view structure top
  elev>=15 count = number of in-view structures with top_deg >= 15

Rows: the six canonical viewpoints (START, hub, SITE_N, SITE_E, SITE_S, SITE_W) plus the four
cardinal hub directions (hub_N / hub_E / hub_S / hub_W from (0,0)).  The hub row is the best of
12 overlapping 120-degree sectors (30 deg step) chosen by maximum angular area.

Acceptance targets (Round 8):
  T1  mean angular area over the 10 rows >= 1.8 x the R7 mean over the same 10 rows
  T2  max elevation (best row) >= 45 deg
  T3  layer bands (best row) >= 4
Stretch (reported, not required): every canonical view reaches max elevation >= 45 deg and >= 3 bands.

R8 silhouette sources:
  * R7 assets kept in the R8 plan (spire, arcology_a x2, arcology_b, gate, refinery, skyline ring):
    the R7 silhouette templates re-placed onto the R8 instance transforms (so the billboard /
    pylon / skyline changes only matter for the skyline towers; props are not counted, same as R7).
  * R8 assets (rimwall, skyring, pyramid, stadium, megablocks, holotower, flagship, arch):
    measured world node bbox of the member GLB when present (../m*/out/<asset>.glb, else
    public/assets or --glb-dir), falling back to the brief dimensions in R8_SPEC.
  * droppedSkyline ids are removed from the R7 skyline tower list.

Usage:
  python3 .ultramath/smy2ic203/m15/out/grandeur_scorecard.py
  python3 .ultramath/smy2ic203/m15/out/grandeur_scorecard.py --provisional   # brief-only estimate
  python3 .ultramath/smy2ic203/m15/out/grandeur_scorecard.py --r8-plan PATH --json out.json --md out.md
Deterministic (sorted output, no timestamps).
"""
import argparse, glob, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
sys.path.insert(0, HERE)
import verify_round8 as V  # noqa: E402

EYE_Y = 3.0
HALF_CONE = 60.0
BANDS = [(250, 350), (400, 470), (500, 720), (780, 950), (1100, 10 ** 9)]
BANDS_TXT = ["250-350", "400-470", "500-720", "780-950", "1100+"]

R7_PLAN = os.path.join(REPO, "docs", "g0a-refs", "round7", "out", "megacity_plan.json")
R8_PLAN = os.path.join(SWARM, "m12", "out", "round8_plan.json")

# Brief dimensions fallback (local frame: +X tangent, +Z toward hub for ring pieces; origin bottom centre)
R8_SPEC = {
    ("mega_rimwall", "rimwall_a"): dict(shape="rect", hx=114.0, hz=24.0, top=185.0),
    ("mega_rimwall", "rimwall_b"): dict(shape="rect", hx=114.0, hz=24.0, top=185.0),
    ("mega_skyring", "skyring_span"): dict(shape="rect", hx=68.0, hz=8.0, top=9.0),
    ("mega_skyring", "skyring_pier"): dict(shape="circle", r=10.0, top=96.0),
    ("mega_pyramid", "pyramid_assembly"): dict(shape="rect", hx=120.0, hz=120.0, top=840.0),
    ("mega_stadium", "stadium_assembly"): dict(shape="circle", r=180.0, top=400.0),
    ("mega_megablocks", "megablock_a"): dict(shape="rect", hx=45.0, hz=32.0, top=300.0),
    ("mega_megablocks", "megablock_b"): dict(shape="rect", hx=48.0, hz=32.0, top=360.0),
    ("mega_megablocks", "megablock_c"): dict(shape="rect", hx=45.0, hz=34.0, top=420.0),
    ("mega_megablocks", "megablock_d"): dict(shape="rect", hx=52.0, hz=36.0, top=480.0),
    ("mega_megablocks", "megablock_e"): dict(shape="rect", hx=55.0, hz=36.0, top=560.0),
    ("mega_megablocks", "megablock_f"): dict(shape="rect", hx=58.0, hz=38.0, top=640.0),
    ("mega_holotower", "holotower_assembly"): dict(shape="rect", hx=45.0, hz=45.0, top=430.0),
    ("mega_flagship", "mothership_a"): dict(shape="rect", hx=54.0, hz=210.0, top=54.0, y_center=True),
    ("mega_flagship", "escort_a"): dict(shape="rect", hx=16.0, hz=31.0, top=10.0, y_center=True),
    ("mega_arch", "arch_assembly"): dict(shape="rect", hx=260.0, hz=45.0, top=520.0),
}
R8_COUNTED = {"mega_rimwall", "mega_skyring", "mega_pyramid", "mega_stadium", "mega_megablocks",
              "mega_holotower", "mega_flagship", "mega_arch"}
R8_NOT_COUNTED_NODES = {"escort_a"}


# ───────────────────────────── geometry (same math as R7 make_plan.py) ─────────────────────────────
def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def part_boundary(p, nseg=48):
    if p["type"] == "circle":
        cx, cz, r = p["cx"], p["cz"], p["r"]
        return [(cx + r * math.cos(2 * math.pi * i / nseg), cz + r * math.sin(2 * math.pi * i / nseg))
                for i in range(nseg)]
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


def _point_in_poly(px, pz, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if (z1 > pz) != (z2 > pz):
            xi = x1 + (pz - z1) * (x2 - x1) / (z2 - z1)
            if px < xi:
                inside = not inside
    return inside


def dist_point_to_part(px, pz, part):
    poly = part_boundary(part, 32)
    if _point_in_poly(px, pz, poly):
        return 0.0
    d = 1e30
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % n]
        d = min(d, _seg_dist(px, pz, ax, az, bx, bz))
    return d


def eval_silhouette(sil, eye_x, eye_z, fwd_deg):
    allpts = []
    for p in sil["parts"]:
        allpts += part_boundary(p, 48)
    ccx = sum(p["cx"] for p in sil["parts"]) / len(sil["parts"])
    ccz = sum(p["cz"] for p in sil["parts"]) / len(sil["parts"])
    az_c = math.degrees(math.atan2(ccz - eye_z, ccx - eye_x))
    rels = [wrap180(math.degrees(math.atan2(b - eye_z, a - eye_x)) - az_c) for a, b in allpts]
    width = max(rels) - min(rels)
    d_center = math.hypot(ccx - eye_x, ccz - eye_z)
    d_near = min(dist_point_to_part(eye_x, eye_z, p) for p in sil["parts"])
    top = sil["top_m"]
    top_c = math.degrees(math.atan2(top - EYE_Y, max(d_center, 1e-6)))
    top_n = math.degrees(math.atan2(top - EYE_Y, max(d_near, 1e-6)))
    rel_c = wrap180(az_c - fwd_deg)
    in_cone = abs(rel_c) <= HALF_CONE
    return dict(id=sil["id"], asset=sil["asset"], width_deg=round(width, 4),
                top_m=round(top, 3), top_deg=round(top_c, 4), top_near_deg=round(top_n, 4),
                dist_m=round(d_center, 3), az_deg=round(wrap180(az_c), 3),
                rel_az_deg=round(rel_c, 3), in_cone=bool(in_cone))


# ───────────────────────────── view metrics ─────────────────────────────
def view_metrics(sils, eye_x, eye_z, fwd_deg):
    recs = [eval_silhouette(s, eye_x, eye_z, fwd_deg) for s in sils]
    inc = [r for r in recs if r["in_cone"]]
    area = sum(r["width_deg"] * r["top_deg"] for r in inc)
    max_el = max([r["top_deg"] for r in inc] + [0.0])
    n15 = sum(1 for r in inc if r["top_deg"] >= 15.0)
    band_hits = []
    for (lo, hi), txt in zip(BANDS, BANDS_TXT):
        if any(lo <= r["top_m"] < hi for r in inc):
            band_hits.append(txt)
    return dict(n_in_view=len(inc), area_deg2=round(area, 1), max_elev_deg=round(max_el, 2),
                n_elev_ge_15=n15, bands=len(band_hits), band_names=band_hits,
                structures=inc)


def hub_best(sils):
    """Best of 12 overlapping 120-deg sectors (30 deg step), chosen by maximum angular area."""
    best = None
    for fwd in range(0, 360, 30):
        m = view_metrics(sils, 0.0, 0.0, float(fwd))
        m["forward_deg"] = float(fwd)
        key = (m["area_deg2"], m["max_elev_deg"], m["bands"])
        if best is None or key > (best["area_deg2"], best["max_elev_deg"], best["bands"]):
            best = m
    return best


def viewpoint_specs():
    """(row name, x, z, fwd or None=hub_best)."""
    return [
        ("START", -22.0, -33.6, 180.0),
        ("hub", 0.0, 0.0, None),
        ("SITE_N", 0.0, -175.0, -90.0),
        ("SITE_E", 175.0, 0.0, 0.0),
        ("SITE_S", 0.0, 175.0, 90.0),
        ("SITE_W", -175.0, 0.0, 180.0),
        ("hub_N", 0.0, 0.0, -90.0),
        ("hub_E", 0.0, 0.0, 0.0),
        ("hub_S", 0.0, 0.0, 90.0),
        ("hub_W", 0.0, 0.0, 180.0),
    ]


def evaluate(sils):
    rows = []
    for name, x, z, fwd in viewpoint_specs():
        if fwd is None:
            m = hub_best(sils)
            m["view"] = name
            m["fwd_deg"] = m["forward_deg"]
        else:
            m = view_metrics(sils, x, z, fwd)
            m["view"] = name
            m["fwd_deg"] = fwd
        m["eye"] = [x, z]
        rows.append(m)
    areas = [r["area_deg2"] for r in rows]
    summary = dict(
        mean_area_10=round(sum(areas) / len(areas), 1),
        mean_area_6=round(sum(areas[:6]) / 6.0, 1),
        max_elev=round(max(r["max_elev_deg"] for r in rows), 2),
        max_elev_view=max(rows, key=lambda r: r["max_elev_deg"])["view"],
        max_bands=max(r["bands"] for r in rows),
        max_bands_view=max(rows, key=lambda r: r["bands"])["view"],
        min_area=round(min(areas), 1),
        max_area=round(max(areas), 1),
        n_rows=len(rows),
    )
    return dict(rows=rows, summary=summary)


# ───────────────────────────── silhouette sources ─────────────────────────────
def r7_silhouettes(r7):
    return [s for s in r7["silhouettes"] if s.get("counted")]


def _r7_instance_map(r7):
    return {i["name"]: i for i in r7["instances"]}


def _to_local_parts(sil, inst):
    """Invert the R7 instance transform on world-space parts -> local template parts."""
    x0, z0, ry0 = inst["x"], inst["z"], inst["ry"]
    sc = inst.get("scale", 1.0)
    sx = sc[0] if isinstance(sc, (list, tuple)) else sc
    sz = sc[2] if isinstance(sc, (list, tuple)) else sc
    c, sn = math.cos(ry0), math.sin(ry0)
    out = []
    for p in sil["parts"]:
        if p["type"] == "circle":
            dx = (p["cx"] - x0) / sx; dz = (p["cz"] - z0) / sz
            lx = dx * c - dz * sn; lz = dx * sn + dz * c
            out.append(dict(type="circle", cx=lx, cz=lz, r=p["r"] / ((sx + sz) / 2.0)))
        else:
            poly = part_boundary(p, 32)
            lp = []
            for wx, wz in poly:
                dx = (wx - x0) / sx; dz = (wz - z0) / sz
                lp.append((dx * c - dz * sn, dx * sn + dz * c))
            xs = [a for a, _ in lp]; zs = [b for _, b in lp]
            out.append(dict(type="poly", cx=(min(xs) + max(xs)) / 2.0, cz=(min(zs) + max(zs)) / 2.0, pts=lp))
    return out


def _place_local(local_parts, inst, top_local):
    """Transform local template parts by an instance dict -> world parts + top_m."""
    x, z, ry = inst["x"], inst["z"], inst.get("ry", 0.0)
    sc = inst.get("scale", 1.0)
    if "sx" in inst and inst.get("sx") is not None:
        sx = inst.get("sx", 1.0); sy = inst.get("sy", 1.0); sz = inst.get("sz", 1.0)
    elif isinstance(sc, (list, tuple)):
        sx, sy, sz = sc[0], sc[1] if len(sc) > 1 else sc[0], sc[2] if len(sc) > 2 else sc[0]
    else:
        sx = sy = sz = float(sc)
    y = inst.get("y", 0.0)
    c, sn = math.cos(ry), math.sin(ry)
    def xf(lx, lz):
        return x + lx * c * sx + lz * sn * sz, z + (-lx * sn * sx + lz * c * sz)
    out = []
    for p in local_parts:
        if p["type"] == "circle":
            wx, wz = xf(p["cx"], p["cz"])
            out.append(dict(type="circle", cx=wx, cz=wz, r=p["r"] * (sx + sz) / 2.0))
        elif p["type"] == "poly":
            wpts = [xf(a, b) for a, b in p["pts"]]
            wx, wz = xf(p["cx"], p["cz"])
            out.append(dict(type="poly", cx=wx, cz=wz, poly=wpts))
        else:
            corners = [xf(p["cx"] - p["hx"], p["cz"] - p["hz"]), xf(p["cx"] + p["hx"], p["cz"] - p["hz"]),
                       xf(p["cx"] + p["hx"], p["cz"] + p["hz"]), xf(p["cx"] - p["hx"], p["cz"] + p["hz"])]
            wx, wz = xf(p["cx"], p["cz"])
            out.append(dict(type="rect", cx=wx, cz=wz, hx=p["hx"] * sx, hz=p["hz"] * sz, poly=corners))
    return out, y + top_local * sy


def _find_glb(asset, extra_dirs):
    dirs = sorted(glob.glob(os.path.join(SWARM, "m*", "out")))
    dirs += list(extra_dirs) + [os.path.join(REPO, "public", "assets")]
    for d in dirs:
        p = os.path.join(d, asset + ".glb")
        if os.path.isfile(p):
            return p
    return None


def _measured_node_spec(asset, node, extra_dirs, cache):
    """Local bbox spec from the member GLB (preferred) else R8_SPEC fallback."""
    if asset not in cache:
        p = _find_glb(asset, extra_dirs)
        cache[asset] = None
        if p:
            try:
                g = V.read_glb(p)
                cache[asset] = (p, V.node_local_bboxes(g))
            except Exception:  # noqa: BLE001
                cache[asset] = None
    spec = R8_SPEC.get((asset, node))
    if cache[asset]:
        p, wb = cache[asset]
        b = wb.get(node)
        if b:
            mn, mx = b
            ex = mx[0] - mn[0]; ez = mx[2] - mn[2]
            cy = mx[1]
            if spec and spec.get("shape") == "circle":
                return dict(shape="circle", cx=(mn[0] + mx[0]) / 2.0, cz=(mn[2] + mx[2]) / 2.0,
                            r=max(ex, ez) / 2.0, top=cy, src="glb", glb=os.path.relpath(p, REPO))
            return dict(shape="rect", cx=(mn[0] + mx[0]) / 2.0, cz=(mn[2] + mx[2]) / 2.0,
                        hx=ex / 2.0, hz=ez / 2.0, top=cy, src="glb", glb=os.path.relpath(p, REPO))
    if spec:
        s = dict(spec)
        s.setdefault("cx", 0.0); s.setdefault("cz", 0.0)
        s["src"] = "brief"
        return s
    return None


def build_r8_silhouettes(plan, r7, extra_dirs):
    """-> (silhouettes, meta) from an R8 plan dict (instances + droppedSkyline)."""
    insts = []
    dropped = set()
    if plan is not None:
        insts = plan.get("instances") or []
        for d in (plan.get("droppedSkyline") or []):
            dropped.add(d.get("name") if isinstance(d, dict) else str(d))
    r7map = _r7_instance_map(r7)
    r7sil = {s["id"]: s for s in r7_silhouettes(r7)}
    templates = {}
    for sid, inst in r7map.items():
        if sid in r7sil and inst.get("asset") != "mega_skyline":
            sc0 = inst.get("scale", 1.0)
            sy0 = sc0[1] if isinstance(sc0, (list, tuple)) else float(sc0)
            templates[sid] = dict(parts=_to_local_parts(r7sil[sid], inst),
                                  top_local=(r7sil[sid]["top_m"] - inst.get("y", 0.0)) / sy0)
    cache = {}
    out = []
    used = {}
    for it in insts:
        asset = it.get("asset", "")
        node = it.get("node")
        name = it.get("name", "?")
        if asset == "mega_skyline":
            continue
        if asset in R8_COUNTED:
            key = (asset, node)
            sp = _measured_node_spec(asset, node, extra_dirs, cache)
            if not sp:
                continue
            if sp["shape"] == "circle":
                local = [dict(type="circle", cx=sp["cx"], cz=sp["cz"], r=sp["r"])]
            else:
                local = [dict(type="rect", cx=sp["cx"], cz=sp["cz"], hx=sp["hx"], hz=sp["hz"])]
            parts, top = _place_local(local, it, sp["top"])
            counted = node not in R8_NOT_COUNTED_NODES
            out.append(dict(id=name, asset=asset, role="hero", hero=True, counted=counted,
                            parts=parts, top_m=top, source="%s:%s" % (sp["src"], asset)))
            used[asset] = used.get(asset, 0) + 1
        elif asset in ("mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_gate", "mega_refinery"):
            # kept R7 hero: re-place its R7 local template at the R8 plan transform when available
            sid = name
            if sid in templates:
                tpl = templates[sid]
                parts, _ = _place_local(tpl["parts"], it, tpl["top_local"])
                sc = it.get("scale", 1.0)
                sy = it.get("sy", sc[1] if isinstance(sc, (list, tuple)) else sc)
                top = it.get("y", 0.0) + tpl["top_local"] * sy
                out.append(dict(id=name, asset=asset, role="hero", hero=True, counted=True,
                                parts=parts, top_m=top, source="r7template"))
            elif sid in r7sil:
                out.append(dict(id=name, asset=asset, role="hero", hero=True, counted=True,
                                parts=r7sil[sid]["parts"], top_m=r7sil[sid]["top_m"], source="r7plan"))
            used[asset] = used.get(asset, 0) + 1
        # other R7 assets (props / airships / maglev): not counted in the scorecard
    # skyline towers from R7 plan, minus droppedSkyline
    for sid, s in sorted(r7sil.items()):
        if s.get("asset") != "mega_skyline":
            continue
        if sid in dropped:
            continue
        out.append(dict(id=sid, asset="mega_skyline", role=s.get("role", "mega"),
                        hero=bool(s.get("hero", False)), counted=True,
                        parts=s["parts"], top_m=s["top_m"], source="r7skyline"))
    meta = dict(instances=len(insts), dropped=list(sorted(dropped)), used=used,
                silhouettes=len(out), counted=sum(1 for s in out if s["counted"]))
    return out, meta


# ───────────────────────────── provisional R8 from the brief ─────────────────────────────
def provisional_plan():
    """Brief-literal fallback used only when ../m12/out/round8_plan.json does not exist yet."""
    ins = []
    def add(name, asset, node, x, y, z, ry=0.0):
        ins.append(dict(name=name, asset=asset, node=node, x=round(x, 4), y=round(y, 4), z=round(z, 4),
                        ry=round(ry, 6), scale=1.0, kind="provisional"))
    def pol(R, az):
        a = math.radians(az); return R * math.cos(a), R * math.sin(a)
    # rimwall r=440, 12 segments az=15+30k, local +X tangent, +Z inward -> ry=-theta-pi/2
    for k in range(12):
        az = 15.0 + 30.0 * k
        x, z = pol(440.0, az); th = math.radians(az)
        add("rimwall_%02d" % k, "mega_rimwall", "rimwall_a" if k % 2 == 0 else "rimwall_b",
            x, 0.0, z, -th - math.pi / 2)
    # skyring r=264 y=96: 12 spans (az=15+30k) + 6 piers at i=0,2..10
    for k in range(12):
        az = 15.0 + 30.0 * k
        x, z = pol(264.0, az); th = math.radians(az)
        add("skyring_span_%02d" % k, "mega_skyring", "skyring_span", x, 96.0, z, -th - math.pi / 2)
    for k in range(0, 12, 2):
        az = 15.0 + 30.0 * k
        x, z = pol(264.0, az); th = math.radians(az)
        add("skyring_pier_%02d" % k, "mega_skyring", "skyring_pier", x, 0.0, z, -th - math.pi / 2)
    # candidate first entries from the brief tables
    for nm, asset, node, R, azs, r_off in (
            ("pyramid", "mega_pyramid", "pyramid_assembly", 640.0, [100, 200, 290], None),
            ("stadium", "mega_stadium", "stadium_assembly", 620.0, [210, 290, 150, 60], None),
            ("arch", "mega_arch", "arch_assembly", 600.0, [160, 250, 100, 320], None),
            ("holotower", "mega_holotower", "holotower_assembly", 560.0, [55, 230, 160, 10, 345], None)):
        az = azs[0]
        x, z = pol(R, az)
        ry = -math.radians(az) - math.pi / 2 if asset in ("mega_arch",) else math.atan2(-x, -z)
        add(nm, asset, node, x, 0.0, z, ry)
    # megablocks: first 10 candidate slots, cycle nodes a..f
    slots = [(340, 540), (15, 650), (110, 600), (150, 560), (185, 620),
             (235, 580), (285, 640), (30, 600), (205, 540), (265, 590)]
    letters = "abcdef"
    for i, (az, R) in enumerate(slots):
        x, z = pol(R, az)
        add("megablock_%02d" % i, "mega_megablocks", "megablock_%s" % letters[i % 6], x, 0.0, z, math.atan2(-x, -z))
    # flagship: orbit + static, escorts
    add("mothership_orbit", "mega_flagship", "mothership_a", 150.0, 380.0, -300.0,
        math.atan2(-(-300.0), 150.0) + math.pi / 2)
    add("mothership_static", "mega_flagship", "mothership_a", -260.0, 430.0, 120.0,
        math.atan2(-120.0, 260.0))
    add("escort_1", "mega_flagship", "escort_a", 220.0, 372.0, -430.0, 0.0)
    add("escort_2", "mega_flagship", "escort_a", 60.0, 372.0, -240.0, 0.0)
    return dict(schema="rsb.round8_plan/provisional", instances=ins, droppedSkyline=[])


# ───────────────────────────── rendering ─────────────────────────────
def fmt_row(r):
    return "| %s | %s | %d | %.1f | %.1f | %d | %d | %s |" % (
        r["view"], ("%.0f" % r["fwd_deg"]), r["n_in_view"], r["area_deg2"], r["max_elev_deg"],
        r["bands"], r["n_elev_ge_15"], ",".join(r["band_names"]) or "-")


def build_md(r7_eval, r8_eval, r8_meta, r8_plan_path, provisional, conflicts=None):
    s7 = r7_eval["summary"]; s8 = r8_eval["summary"] if r8_eval else None
    L = []
    L.append("# GRANDEUR-SCORECARD — RED STARBASE R7 → R8 (m15)")
    L.append("")
    L.append("Metric model: eye height 3.0 m; in view = silhouette centre azimuth within ±60° of the view "
             "heading; **angular silhouette area** = Σ over in-view counted megastructures of "
             "`width_deg × top_deg` [deg²]; **max elevation** = max `top_deg`; **layer bands** = how many of "
             "the five height bands 250–350 / 400–470 / 500–720 / 780–950 / 1100+ hold an in-view structure "
             "top; **elev≥15°** = in-view structures with `top_deg ≥ 15°`.")
    L.append("")
    L.append("Rows: the 6 canonical viewpoints (START, hub, SITE_N/E/S/W) + the 4 cardinal hub directions "
             "(hub_N/E/S/W from (0,0)). `hub` = best of 12 overlapping 120° sectors (30° step) by maximum "
             "angular area. Counted megastructures only (R7 hero+mega silhouettes; R8 ring/giants; R7 props, "
             "airships and escorts excluded, same as the R7 plan's `counted` flag).")
    L.append("")
    L.append("R8 source: `%s`%s" % (
        os.path.relpath(r8_plan_path, REPO) if r8_plan_path else "PROVISIONAL",
        " — **PROVISIONAL brief-literal placement, refresh when m12 publishes round8_plan.json**" if provisional else ""))
    L.append("")
    L.append("## R7 baseline — `docs/g0a-refs/round7/out/megacity_plan.json`")
    L.append("")
    L.append("| view | fwd° | in-view | area deg² | max elev° | bands | elev≥15° | occupied bands |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for r in r7_eval["rows"]:
        L.append(fmt_row(r))
    L.append("| **mean (10 rows)** | | | **%.1f** | | | | |" % s7["mean_area_10"])
    L.append("| **mean (6 canonical)** | | | **%.1f** | | | | |" % s7["mean_area_6"])
    L.append("")
    L.append("R7 summary: mean10 **%.1f deg²**, mean6 **%.1f deg²**, max elevation **%.1f°** (%s), max bands **%d** (%s)."
             % (s7["mean_area_10"], s7["mean_area_6"], s7["max_elev"], s7["max_elev_view"], s7["max_bands"], s7["max_bands_view"]))
    L.append("")
    if r8_eval:
        L.append("## R8 — `%s`" % (os.path.relpath(r8_plan_path, REPO) if (r8_plan_path and not provisional) else "provisional"))
        L.append("")
        L.append("Silhouettes: %d counted of %d (%s)." % (
            r8_meta["counted"], r8_meta["silhouettes"],
            "; ".join("%s×%d" % (k.replace("mega_", ""), v) for k, v in sorted(r8_meta["used"].items()))))
        if r8_meta["dropped"]:
            L.append("droppedSkyline (%d): %s" % (len(r8_meta["dropped"]), ", ".join(r8_meta["dropped"])))
        L.append("")
        L.append("| view | fwd° | in-view | area deg² | Δ vs R7 | max elev° | bands | elev≥15° | occupied bands |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for r, b in zip(r8_eval["rows"], r7_eval["rows"]):
            delta = r["area_deg2"] / b["area_deg2"] if b["area_deg2"] > 0 else 0.0
            L.append("| %s | %.0f | %d | %.1f | ×%.2f | %.1f | %d | %d | %s |" % (
                r["view"], r["fwd_deg"], r["n_in_view"], r["area_deg2"], delta, r["max_elev_deg"],
                r["bands"], r["n_elev_ge_15"], ",".join(r["band_names"]) or "-"))
        L.append("| **mean (10 rows)** | | | **%.1f** | **×%.2f** | | | | |" % (
            s8["mean_area_10"], s8["mean_area_10"] / s7["mean_area_10"]))
        L.append("| **mean (6 canonical)** | | | **%.1f** | **×%.2f** | | | | |" % (
            s8["mean_area_6"], s8["mean_area_6"] / s7["mean_area_6"]))
        L.append("")
        # targets
        t1 = s8["mean_area_10"] >= 1.8 * s7["mean_area_10"]
        t2 = s8["max_elev"] >= 45.0
        t3 = s8["max_bands"] >= 4
        L.append("## Acceptance targets (R8)")
        L.append("")
        L.append("| target | R7 | R8 | requirement | verdict |")
        L.append("|---|---:|---:|---|---|")
        L.append("| T1 mean angular area (10 rows) | %.1f | %.1f | ≥ 1.8×R7 = %.1f | %s%s |" % (
            s7["mean_area_10"], s8["mean_area_10"], 1.8 * s7["mean_area_10"],
            "PASS" if t1 else "FAIL",
            "" if t1 else " — gap %.1f deg²" % (1.8 * s7["mean_area_10"] - s8["mean_area_10"])))
        L.append("| T2 max elevation | %.1f° | %.1f° (%s) | ≥ 45° | %s%s |" % (
            s7["max_elev"], s8["max_elev"], s8["max_elev_view"], "PASS" if t2 else "FAIL",
            "" if t2 else " — gap %.1f°" % (45.0 - s8["max_elev"])))
        L.append("| T3 layer bands (best view) | %d (%s) | %d (%s) | ≥ 4 | %s%s |" % (
            s7["max_bands"], s7["max_bands_view"], s8["max_bands"], s8["max_bands_view"],
            "PASS" if t3 else "FAIL", "" if t3 else " — gap %d band(s)" % (4 - s8["max_bands"])))
        L.append("")
        L.append("Overall: **%s**%s" % ("PASS" if (t1 and t2 and t3) else "FAIL",
                                        "" if (t1 and t2 and t3) else " — see gaps above"))
        L.append("")
        # stretch per-view table
        L.append("Stretch checklist (informational):")
        L.append("")
        L.append("| view | area×R7 | max elev ≥45° | bands ≥3 |")
        L.append("|---|---:|---|---|")
        for r, b in zip(r8_eval["rows"], r7_eval["rows"]):
            L.append("| %s | ×%.2f | %s (%.1f°) | %s (%d) |" % (
                r["view"], r["area_deg2"] / b["area_deg2"] if b["area_deg2"] else 0,
                "yes" if r["max_elev_deg"] >= 45 else "no", r["max_elev_deg"],
                "yes" if r["bands"] >= 3 else "no", r["bands"]))
        L.append("")
    if conflicts:
        L.append("## m12 plan conflicts")
        L.append("")
        L.append(conflicts)
        L.append("")
    return "\n".join(L) + "\n"


def selftest():
    """Feeding the R7 plan as the R8 plan must reproduce the R7 metrics exactly."""
    r7 = json.load(open(R7_PLAN, encoding="utf8"))
    base = evaluate(r7_silhouettes(r7))
    sils, meta = build_r8_silhouettes(r7, r7, [])
    ev = evaluate(sils)
    ok = len(sils) == len(r7_silhouettes(r7))
    for a, b in zip(base["rows"], ev["rows"]):
        ok = ok and abs(a["area_deg2"] - b["area_deg2"]) < 0.05 \
            and abs(a["max_elev_deg"] - b["max_elev_deg"]) < 0.01 \
            and a["bands"] == b["bands"] and a["n_in_view"] == b["n_in_view"]
    print("grandeur_scorecard selftest (R7 plan re-placed through the R8 builder):",
          "PASS" if ok else "FAIL", "(%d silhouettes)" % len(sils))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="R7 vs R8 grandeur scorecard (m15)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--r7-plan", default=R7_PLAN)
    ap.add_argument("--r8-plan", default=R8_PLAN)
    ap.add_argument("--provisional", action="store_true", help="ignore m12 plan, use brief-literal placement")
    ap.add_argument("--glb-dir", action="append", default=[])
    ap.add_argument("--json", default=os.path.join(HERE, "..", "audits", "scorecard_r8.json"))
    ap.add_argument("--md", default=os.path.join(HERE, "GRANDEUR-SCORECARD.md"))
    ap.add_argument("--no-md", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    r7 = json.load(open(a.r7_plan, encoding="utf8"))
    r7e = evaluate(r7_silhouettes(r7))
    r8_plan = None
    provisional = False
    r8_path_used = None
    if not a.provisional and os.path.isfile(a.r8_plan):
        r8_plan = json.load(open(a.r8_plan, encoding="utf8")); r8_path_used = a.r8_plan
    elif a.provisional:
        r8_plan = provisional_plan(); provisional = True; r8_path_used = None
    r8e = None; r8_meta = None
    if r8_plan is not None:
        sils, r8_meta = build_r8_silhouettes(r8_plan, r7, a.glb_dir)
        r8e = evaluate([s for s in sils if s.get("counted", True)])
    # conflicts text from m12 plan (filled by conflicts_m12.py when available)
    conflicts_txt = None
    cpath = os.path.join(HERE, "..", "audits", "m12_conflicts.md")
    if os.path.isfile(cpath):
        conflicts_txt = open(cpath, encoding="utf8").read().strip()
        if conflicts_txt.startswith("## "):
            conflicts_txt = conflicts_txt.split("\n", 1)[1].lstrip("\n")
    md = build_md(r7e, r8e, r8_meta, r8_path_used, provisional, conflicts_txt)
    if not a.no_md:
        with open(a.md, "w", encoding="utf8") as f:
            f.write(md)
    out = dict(schema="rsb.grandeur_scorecard/v1",
               r7=dict(plan=os.path.relpath(a.r7_plan, REPO), rows=r7e["rows"], summary=r7e["summary"]),
               r8=dict(plan=os.path.relpath(r8_path_used, REPO) if r8_path_used else None,
                       provisional=provisional, meta=r8_meta,
                       rows=r8e["rows"] if r8e else None,
                       summary=r8e["summary"] if r8e else None),
               targets=None)
    if r8e:
        s7 = r7e["summary"]; s8 = r8e["summary"]
        out["targets"] = dict(
            t1=dict(r7=s7["mean_area_10"], r8=s8["mean_area_10"], need=round(1.8 * s7["mean_area_10"], 1),
                    pass_=s8["mean_area_10"] >= 1.8 * s7["mean_area_10"]),
            t2=dict(r7=s7["max_elev"], r8=s8["max_elev"], need=45.0, pass_=s8["max_elev"] >= 45.0),
            t3=dict(r7=s7["max_bands"], r8=s8["max_bands"], need=4, pass_=s8["max_bands"] >= 4))
    with open(a.json, "w", encoding="utf8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1); f.write("\n")
    print("R7: mean10=%.1f mean6=%.1f maxel=%.1f(%s) bands=%d(%s)" % (
        r7e["summary"]["mean_area_10"], r7e["summary"]["mean_area_6"], r7e["summary"]["max_elev"],
        r7e["summary"]["max_elev_view"], r7e["summary"]["max_bands"], r7e["summary"]["max_bands_view"]))
    if r8e:
        print("R8%s: mean10=%.1f (x%.2f) mean6=%.1f (x%.2f) maxel=%.1f(%s) bands=%d(%s)" % (
            " PROVISIONAL" if provisional else "",
            r8e["summary"]["mean_area_10"], r8e["summary"]["mean_area_10"] / r7e["summary"]["mean_area_10"],
            r8e["summary"]["mean_area_6"], r8e["summary"]["mean_area_6"] / r7e["summary"]["mean_area_6"],
            r8e["summary"]["max_elev"], r8e["summary"]["max_elev_view"],
            r8e["summary"]["max_bands"], r8e["summary"]["max_bands_view"]))
        for t in out["targets"].values():
            print("  target", t, "PASS" if t["pass_"] else "FAIL")
        print("  silhouettes:", r8_meta["silhouettes"], "counted:", r8_meta["counted"], "used:", r8_meta["used"])
    else:
        print("R8: no plan (waiting for ../m12/out/round8_plan.json); wrote R7-only scorecard.")
    print("wrote", a.md, "and", a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
