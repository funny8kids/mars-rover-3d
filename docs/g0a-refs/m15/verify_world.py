#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B7 independent audit of the RED STARBASE 3A world plan (m12) vs m16/m5 and the
G0-a old-map slice (m1).

Run from the repository root (or anywhere; --repo defaults to 3 parents up):
    python3 .ultramath/smy1jjz8j/m15/verify_world.py --out golden.json

Everything is recomputed from first principles + constants copied from docs/GDD/06-world-map.md
and the repository source (read-only).  No repository file is modified.
Deterministic: no timestamps, sorted JSON keys.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

try:
    import numpy as np
    HAVE_NP = True
except Exception:  # pragma: no cover
    HAVE_NP = False

DEG = math.pi / 180.0


def r(x, n=4):
    if isinstance(x, float):
        if math.isnan(x) or math.isinf(x):
            return x
        return round(x, n)
    return x


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# 1. Constants transcribed from docs/GDD/06-world-map.md (§1-§4) + JS draft
# ---------------------------------------------------------------------------
RING = 175.0
LANES = [-30.0, 30.0]
STREET_HW = 6.0
PAVEMENT = 1.5
SETBACK = 4.0
CORRIDOR = 3.2
MOUTH = 1.2
INTERCHANGE = math.sqrt(RING * RING - LANES[0] ** 2)

RIM_DISC_R = 243.6
RIM_DISC = 3.6
RIM_FACE = RIM_DISC_R - RIM_DISC          # 240.0
RIM_ARC = 5.4
RIM_TALL = 8.5
ISLAND = dict(radius=246.0, rim=260.0)
TERRAIN = dict(size=570.0, seg=364, core=98, step=15.0 / 14.0)

WORLD = dict(face=1140.0, discR=1143.6, disc=3.6, radius=1146.0, rim=1180.0,
             terrain=2304.0, chunk=256.0, datum=0.55, gateHalf=28.0, veilTall=14.0)
W_FACE = WORLD["face"]
CHUNK = WORLD["chunk"]
DATUM = WORLD["datum"]
BODY_R = 1.6

CORE_R = 260.0
C2_R = 380.0
C3_R = 960.0
PETAL_DIST = 640.0
PETAL_RAD = 220.0
PETAL_LOOP = 130.0
HUB_SPUR = 84.0
HUB_PAD_R = 46.0
HUB_ARRIVE_R = 18.0
GATE_HALF = 28.0
GATE_BEARINGS = [-90.0, 0.0, 90.0, 180.0]
GATE_HALF_DEG = math.degrees(math.asin(GATE_HALF / 246.0))

ROAD_CLASSES = {
    "A": dict(hw=9.0, shoulder=3.0, setback=6.0, speed=22.0, paved=True),
    "B": dict(hw=6.0, shoulder=1.5, setback=4.0, speed=16.0, paved=True),
    "C": dict(hw=4.0, shoulder=1.0, setback=3.0, speed=10.0, paved=True),
    "D": dict(hw=3.0, shoulder=0.5, setback=2.0, speed=8.0, paved=False),
}

# PETALS: id, bearing deg, centre x,z, radius, biome, entry, reactor  (GDD §2.2, draft PETALS)
def _polar(rad, deg):
    return (rad * math.cos(deg * DEG), rad * math.sin(deg * DEG))


PETAL_DEFS = [
    ("N", -90.0, "dune", (0.0, -594.0), (111.7, -751.7)),
    ("NE", -30.0, "playa", (514.4, -297.0), (706.9, -279.1)),
    ("SE", 30.0, "rift", (514.4, 297.0), (595.1, 472.6)),
    ("S", 90.0, "rift", (0.0, 594.0), (-111.7, 751.7)),
    ("SW", 150.0, "playa", (-514.4, 297.0), (-706.9, 279.1)),
    ("NW", 210.0, "dune", (-514.4, -297.0), (-595.1, -472.6)),
]
PETALS = []
for pid, bearing, biome, entry, reactor in PETAL_DEFS:
    cx, cz = _polar(PETAL_DIST, bearing)
    PETALS.append(dict(id=pid, bearing=bearing, x=round(cx, 3), z=round(cz, 3),
                       r=PETAL_RAD, biome=biome, entry=list(entry), reactor=list(reactor)))

HUBS = [dict(id="H" + p["id"], district=p["id"], pos=[p["x"], p["z"]], entry=p["entry"],
             pad=HUB_PAD_R, foot=[44.0, 28.0], interior_m2=536) for p in PETALS]

# 20 LANDMARKS: id, code, district/biome, x, z, collider r, top, reported nearest-road distance,
#               reported hw+sh, reported clearance  (GDD §4.1 table)
LANDMARKS = [
    ("L01", "WX", "D0", -126.0, -126.0, 6.0, 16.0, 3.2, 7.5, -10.3),
    ("L02", "OR", "D0", 126.0, -126.0, 7.0, 13.0, 3.2, 7.5, -11.3),
    ("L03", "CR", "D0", 126.0, 126.0, 8.0, 15.0, 3.2, 7.5, -12.3),
    ("L04", "N-A", "N", 170.0, -640.0, 8.0, 22.0, 40.0, 5.0, 27.0),
    ("L05", "N-B", "N", -170.0, -640.0, 6.0, 18.0, 40.0, 5.0, 29.0),
    ("L06", "NE-A", "NE", 639.3, -172.8, 8.0, 14.0, 40.0, 5.0, 27.0),
    ("L07", "NE-B", "NE", 469.3, -467.2, 8.0, 18.0, 40.0, 5.0, 27.0),
    ("L08", "SE-A", "SE", 639.3, 172.8, 9.0, 16.0, 40.0, 5.0, 26.0),
    ("L09", "SE-B", "SE", 469.3, 467.2, 8.0, 26.0, 40.0, 5.0, 27.0),
    ("L10", "S-A", "S", 170.0, 640.0, 8.0, 30.0, 40.0, 5.0, 27.0),
    ("L11", "S-B", "S", -170.0, 640.0, 9.0, 12.0, 40.0, 5.0, 26.0),
    ("L12", "SW-A", "SW", -639.3, 172.8, 7.0, 24.0, 40.0, 5.0, 28.0),
    ("L13", "SW-B", "SW", -469.3, 467.2, 9.0, 16.0, 40.0, 5.0, 26.0),
    ("L14", "NW-A", "NW", -639.3, -172.8, 6.0, 28.0, 40.0, 5.0, 29.0),
    ("L15", "NW-B", "NW", -469.3, -467.2, 9.0, 14.0, 40.0, 5.0, 26.0),
    ("L16", "RF-1", "rift", 279.5, 1043.2, 8.0, 20.0, 120.0, 12.0, 100.0),
    ("L17", "RF-2", "rift", 742.5, 742.5, 10.0, 24.0, 90.0, 12.0, 68.0),
    ("L18", "DS-1", "dune", -542.5, -939.6, 6.0, 26.0, 125.0, 12.0, 107.0),
    ("L19", "DS-2", "dune", 520.0, -900.7, 9.0, 10.0, 80.0, 12.0, 59.0),
    ("L20", "PL-1", "playa", -1085.0, 0.0, 10.0, 6.0, 125.0, 12.0, 103.0),
]
TRAILS = [
    ("L16", 75.0, 120.0), ("L17", 45.0, 90.0), ("L18", -120.0, 125.0),
    ("L19", -60.0, 80.0), ("L20", 180.0, 125.0),
]

# ---------------------------------------------------------------------------
# 2. Road inventory (independent construction from the topology in GDD §3.2)
# ---------------------------------------------------------------------------
def build_roads():
    items = []

    def seg(iid, cls, a, b, group):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        items.append(dict(id=iid, cls=cls, kind="seg", a=list(a), b=list(b),
                          len=L, group=group))

    def ring(iid, cls, c, rad, group):
        items.append(dict(id=iid, cls=cls, kind="ring", c=list(c), r=rad,
                          len=2 * math.pi * rad, group=group))

    # 5.1 old core 4 streets + 8 connectors
    seg("west-avenue", "B", (-30, -90), (-30, 90), "core_street")
    seg("east-avenue", "B", (30, -90), (30, 90), "core_street")
    seg("south-street", "B", (-90, -30), (90, -30), "core_street")
    seg("north-street", "B", (-90, 30), (90, 30), "core_street")
    ring("C1", "B", (0, 0), RING, "C1")
    for sx in (-1, 1):
        for sz in (-1, 1):
            seg(f"conn-v{sx}{sz}", "B", (sx * 30, sz * 90), (sx * 30, sz * INTERCHANGE), "connector")
            seg(f"conn-h{sx}{sz}", "B", (sz * 90, sx * 30), (sz * INTERCHANGE, sx * 30), "connector")
    # 5.2 Y forks at 4 gates (C1 +/-8 deg -> merge r=205)
    for b in GATE_BEARINGS:
        p1 = _polar(RING, b - 8.0)
        p2 = _polar(RING, b + 8.0)
        pm = _polar(205.0, b)
        seg(f"fork-{int(b)}-a", "B", p1, pm, "fork")
        seg(f"fork-{int(b)}-b", "B", p2, pm, "fork")
    # 5.3 E/W arterials r=205..960
    seg("arterial-E", "A", _polar(205.0, 0.0), _polar(C3_R, 0.0), "arterial")
    seg("arterial-W", "A", _polar(205.0, 180.0), _polar(C3_R, 180.0), "arterial")
    # 5.4 N/S arterials (205->510, 770->960)
    for b in (-90.0, 90.0):
        seg(f"arterial-NS-in-{int(b)}", "A", _polar(205.0, b), _polar(PETAL_DIST - PETAL_LOOP, b), "arterial")
        seg(f"arterial-NS-out-{int(b)}", "A", _polar(PETAL_DIST + PETAL_LOOP, b), _polar(C3_R, b), "arterial")
    # 5.5 4 diagonal petals: blade in/out
    for p in PETALS:
        if p["id"] in ("N", "S"):
            continue
        b = p["bearing"]
        seg(f"blade-in-{p['id']}", "B", _polar(C2_R, b), _polar(PETAL_DIST - PETAL_LOOP, b), "blade")
        seg(f"blade-out-{p['id']}", "B", _polar(PETAL_DIST + PETAL_LOOP, b), _polar(C3_R, b), "blade")
    # 5.6 six hub spurs 510 -> 594
    for p in PETALS:
        b = p["bearing"]
        seg(f"spur-{p['id']}", "C", _polar(PETAL_DIST - PETAL_LOOP, b), _polar(PETAL_DIST - HUB_PAD_R, b), "spur")
    # C2 / C3 rings
    ring("C2", "A", (0, 0), C2_R, "C2")
    ring("C3", "A", (0, 0), C3_R, "C3")
    # six petal loops C r=130
    for p in PETALS:
        ring(f"loop-{p['id']}", "C", (p["x"], p["z"]), PETAL_LOOP, "petal_loop")
    # 5.7 three old-landmark layby arcs r=193 +-9 deg (4 segments of 4.5 deg each)
    for b in (-135.0, -45.0, 45.0):
        prev = _polar(193.0, b - 9.0)
        for k in range(1, 5):
            q = _polar(193.0, b - 9.0 + 4.5 * k)
            seg(f"layby-{int(b)}-{k}", "C", prev, q, "layby")
            prev = q
    # 5.8 five D trails C3 -> outer landmark
    for lid, b, L in TRAILS:
        row = next(x for x in LANDMARKS if x[0] == lid)
        seg(f"trail-{lid}", "D", _polar(C3_R, b), (row[3], row[4]), "trail")
    for it in items:
        c = ROAD_CLASSES[it["cls"]]
        it["hw"] = c["hw"]
        it["sh"] = c["shoulder"]
    return items


ROADS = build_roads()
ALL_ITEMS = ROADS  # rings + segs (already includes C1/C2/C3 + loops)
PAD_PRE = 26.0


def _dist_item(x, z, it):
    if it["kind"] == "ring":
        return abs(math.hypot(x - it["c"][0], z - it["c"][1]) - it["r"])
    ax, az = it["a"]
    bx, bz = it["b"]
    dx, dz = bx - ax, bz - az
    t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1.0)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return math.hypot(x - (ax + dx * t), z - (az + dz * t))


def road_query_all(x, z):
    """Nearest item by centreline distance, and nearest by (d - hw) edge margin."""
    best_d = None
    best_edge = None
    for it in ALL_ITEMS:
        d = _dist_item(x, z, it)
        if best_d is None or d < best_d[0]:
            best_d = (d, it)
        e = d - it["hw"]
        if best_edge is None or e < best_edge[0]:
            best_edge = (e, d, it)
    return best_d, best_edge


def road_field(x, z):
    """Exact port of worldPlan.draft.js roadField(), including its PAD_PRE=26 bbox prefilter."""
    best = None
    bd = 1e9
    out = {}
    for it in ALL_ITEMS:
        if it["kind"] == "ring":
            x0 = it["c"][0] - it["r"] - PAD_PRE
            x1 = it["c"][0] + it["r"] + PAD_PRE
            z0 = it["c"][1] - it["r"] - PAD_PRE
            z1 = it["c"][1] + it["r"] + PAD_PRE
        else:
            x0 = min(it["a"][0], it["b"][0]) - PAD_PRE
            x1 = max(it["a"][0], it["b"][0]) + PAD_PRE
            z0 = min(it["a"][1], it["b"][1]) - PAD_PRE
            z1 = max(it["a"][1], it["b"][1]) + PAD_PRE
        if x < x0 or x > x1 or z < z0 or z > z1:
            continue
        d = _dist_item(x, z, it)
        if d - it["hw"] < bd:
            bd = d - it["hw"]
            best = it
            out["d"] = d
    if best is None:
        return dict(d=99.0, cls=None, hw=0.0, sh=0.0, deck=0.0, grade=0.0, trail=0.0, id=None)
    c = ROAD_CLASSES[best["cls"]]
    out["cls"] = best["cls"]
    out["id"] = best["id"]
    out["hw"] = c["hw"]
    out["sh"] = c["shoulder"]
    out["deck"] = 1 - smoothstep(c["hw"] * 0.90, c["hw"] * 1.14, out["d"]) if c["paved"] else 0.0
    out["grade"] = 1 - smoothstep(c["hw"] * 0.80, c["hw"] * 2.60, out["d"])
    out["trail"] = 1 - smoothstep(c["hw"] * 0.8, c["hw"] * 2.4, out["d"]) if best["cls"] == "D" else 0.0
    return out


def road_distance(x, z):
    return min(_dist_item(x, z, it) for it in ALL_ITEMS)


# ---------------------------------------------------------------------------
# 3. Areas (analytic + 4 m grid exactly like m12) and biomes
# ---------------------------------------------------------------------------
def area_block(out):
    face = W_FACE
    analytic = math.pi * face * face / 1e6
    skin = math.pi * (face - BODY_R) ** 2 / 1e6
    old_face = math.pi * RIM_FACE * RIM_FACE / 1e6
    old_skin = math.pi * (RIM_FACE - BODY_R) ** 2 / 1e6
    A = out["areas"] = {
        "analytic_face_km2": r(analytic, 6),
        "analytic_skin_radius_km2": r(skin, 6),
        "old_rim_face_240_km2": r(old_face, 6),
        "old_skin_238.4_km2": r(old_skin, 6),
        "ratio_face_old_face": r(analytic / old_face, 3),
        "ratio_skin_old_skin": r(skin / old_skin, 3),
        "linear_radius_ratio": r(face / (RIM_FACE - BODY_R), 3),
    }
    step = 4.0
    if HAVE_NP:
        xs = np.arange(-face + step / 2, face, step)
        X, Z = np.meshgrid(xs, xs)
        RR = np.hypot(X, Z)
        inside = RR <= face
        cell = step * step
        th = np.degrees(np.arctan2(Z, X)) % 360.0
        core = RR <= CORE_R
        petal_mask = np.zeros_like(inside)
        petal_each = {}
        for p in PETALS:
            m = np.hypot(X - p["x"], Z - p["z"]) <= p["r"]
            petal_each[p["id"]] = float(m.sum() * cell / 1e6)
            petal_mask |= m
        petal_mask &= inside
        rift = (~core) & (th >= 15) & (th < 135) & inside
        dune = (~core) & (th >= 195) & (th < 315) & inside
        playa = (~core) & (~rift) & (~dune) & inside
        # r in (380, 1140] variant (GDD §2.5 radial column says 380-1140)
        outer380 = RR > C2_R
        biomes_grid = {}
        for nm, m in (("rift", rift), ("dune", dune), ("playa", playa)):
            biomes_grid[nm] = {
                "raw_260_1140": r(float(m.sum() * cell / 1e6), 4),
                "net_260_1140": r(float((m & ~petal_mask).sum() * cell / 1e6), 4),
                "petals_inside": r(float((m & petal_mask).sum() * cell / 1e6), 4),
                "raw_380_1140": r(float((m & outer380).sum() * cell / 1e6), 4),
                "net_380_1140": r(float((m & outer380 & ~petal_mask).sum() * cell / 1e6), 4),
            }
        A["grid4m"] = {
            "world_km2": r(float(inside.sum() * cell / 1e6), 4),
            "core_r260_km2": r(float(core.sum() * cell / 1e6), 4),
            "petals_union_km2": r(float(petal_mask.sum() * cell / 1e6), 4),
            "petal_each_km2": {k: r(v, 4) for k, v in petal_each.items()},
            "wild_km2": r(float((inside & ~core & ~petal_mask).sum() * cell / 1e6), 4),
            "biomes": biomes_grid,
        }
    # analytic composition
    core_a = math.pi * CORE_R ** 2 / 1e6
    petal_a = 6 * math.pi * PETAL_RAD ** 2 / 1e6
    A["composition_analytic"] = {
        "core_r260_km2": r(core_a, 6),
        "six_petals_km2": r(petal_a, 6),
        "wild_km2": r(analytic - core_a - petal_a, 6),
        "petals_do_not_overlap": all(
            math.hypot(p["x"] - q["x"], p["z"] - q["z"]) > 2 * PETAL_RAD
            for i, p in enumerate(PETALS) for q in PETALS[i + 1:]
        ),
        "petal_centre_distance": r(PETAL_DIST, 3),
        "petal_gap_m": r(PETAL_DIST - 2 * PETAL_RAD, 3),
        "wild_biome_wedge_analytic_260_1140": r((analytic - core_a) / 3.0, 6),
        "wild_biome_wedge_analytic_380_1140": r(math.pi * (face ** 2 - C2_R ** 2) / 3.0 / 1e6, 6),
    }
    A["m12_reported"] = dict(world=4.083, core=0.2122, petals=0.9124, wild=2.959,
                               biome_raw=[1.289, 1.289, 1.293],
                               biome_net=[0.985, 0.985, 0.988])
    return out


# ---------------------------------------------------------------------------
# 4. Roads
# ---------------------------------------------------------------------------
def road_block(out):
    by_cls = defaultdict(float)
    count_cls = defaultdict(int)
    by_group = defaultdict(lambda: dict(n=0, len=0.0))
    for it in ROADS:
        by_cls[it["cls"]] += it["len"]
        count_cls[it["cls"]] += 1
        g = by_group[it["group"]]
        g["n"] += 1
        g["len"] += it["len"]
    total = sum(by_cls.values())
    out["length_m"] = {c: r(by_cls[c], 2) for c in "ABCD"}
    out["length_km"] = {c: r(by_cls[c] / 1000.0, 3) for c in "ABCD"}
    out["total_m"] = r(total, 2)
    out["total_km"] = r(total / 1000.0, 3)
    out["segments_by_class"] = {c: count_cls[c] for c in "ABCD"}
    out["paved_area_m2"] = {c: r(by_cls[c] * 2 * ROAD_CLASSES[c]["hw"], 1) for c in "ABCD"}
    out["paved_area_km2"] = r(sum(by_cls[c] * 2 * ROAD_CLASSES[c]["hw"] for c in "ABCD") / 1e6, 4)
    out["by_group"] = {k: dict(n=v["n"], len_m=r(v["len"], 2)) for k, v in sorted(by_group.items())}
    out["seg_count_excl_rings_loops"] = sum(1 for it in ROADS if it["kind"] == "seg")
    out["ring_count"] = 3
    out["loop_count"] = 6
    out["items_total"] = len(ROADS)
    out["m12_reported"] = dict(A=10.92, B=4.08, C=5.59, D=0.54, total=21.12,
                               paved={"A": 196550, "B": 48944, "C": 44694, "D": 3240})
    # old network comparison (1.4.0: 4 streets + C1 + 8 connectors)
    old_len = 720.0 + 2 * math.pi * RING + 8 * (INTERCHANGE - 90.0)
    out["old_core_network_m"] = r(old_len, 2)
    out["ratio_new_old"] = r(total / old_len, 2)
    out["density_km_per_km2"] = r((total / 1000.0) / (math.pi * W_FACE ** 2 / 1e6), 2)
    built = math.pi * CORE_R ** 2 / 1e6 + 6 * math.pi * PETAL_RAD ** 2 / 1e6
    out["built_area_km2"] = r(built, 4)
    out["density_built_km_per_km2"] = r((total / 1000.0) / built, 2)
    return out


# ---------------------------------------------------------------------------
# 5. Travel-time graph (Dijkstra) - independent reconstruction
# ---------------------------------------------------------------------------
def build_graph():
    adj = defaultdict(list)

    def ae(a, b, w, cls):
        adj[a].append((b, w, cls))
        adj[b].append((a, w, cls))

    def c1id(a):
        return f"C1@{a % 360:.3f}"

    def c2id(a):
        return f"C2@{a % 360:.3f}"

    def c3id(a):
        return f"C3@{a % 360:.3f}"

    # core streets: corners + lane ends
    for sx in (-1, 1):
        for sz in (-1, 1):
            ae(f"V({sx*30},{sz*90})", f"grid({sx*30},{sz*30})", 60.0, "B")
            ae(f"H({sz*90},{sx*30})", f"grid({sx*30},{sz*30})", 60.0, "B")
    for sx in (-1, 1):
        ae(f"grid({sx*30},-30)", f"grid({sx*30},30)", 60.0, "B")
    for sz in (-1, 1):
        ae(f"grid(-30,{sz*30})", f"grid(30,{sz*30})", 60.0, "B")
    # C1 node angles: stations + connectors + fork points
    c1_angles = set([0.0, 90.0, 180.0, 270.0])
    for sx in (-1, 1):
        for sz in (-1, 1):
            c1_angles.add(math.degrees(math.atan2(sz * INTERCHANGE, sx * 30)) % 360.0)
            c1_angles.add(math.degrees(math.atan2(sx * 30, sz * INTERCHANGE)) % 360.0)
            ae(f"V({sx*30},{sz*90})", c1id(math.degrees(math.atan2(sz * INTERCHANGE, sx * 30))),
               INTERCHANGE - 90.0, "B")
            ae(f"H({sz*90},{sx*30})", c1id(math.degrees(math.atan2(sx * 30, sz * INTERCHANGE))),
               INTERCHANGE - 90.0, "B")
    for b in GATE_BEARINGS:
        c1_angles.add((b - 8.0) % 360.0)
        c1_angles.add((b + 8.0) % 360.0)
    c1_angles = sorted(c1_angles)
    for i, a in enumerate(c1_angles):
        b = c1_angles[(i + 1) % len(c1_angles)]
        ae(c1id(a), c1id(b), math.radians((b - a) % 360.0) * RING, "B")
    ring_angles = sorted([0.0, 30.0, 90.0, 150.0, 180.0, 210.0, 270.0, 330.0])
    for ring_r, fn in ((C2_R, c2id), (C3_R, c3id)):
        for i, a in enumerate(ring_angles):
            b = ring_angles[(i + 1) % len(ring_angles)]
            ae(fn(a), fn(b), math.radians((b - a) % 360.0) * ring_r, "A")
    # gates -> merge G@b (r=205), forks
    fork_len = math.hypot(205.0 * math.cos(8 * DEG) - RING, 205.0 * math.sin(8 * DEG))
    for b in GATE_BEARINGS:
        g = f"G@{b % 360:.0f}"
        for d in (-8.0, 8.0):
            ae(c1id(b + d), g, fork_len, "B")
    # E/W arterials: G -> C2 -> C3
    for b in (0.0, 180.0):
        g = f"G@{b % 360:.0f}"
        ae(g, c2id(b), C2_R - 205.0, "A")
        ae(c2id(b), c3id(b), C3_R - C2_R, "A")
    # N/S: G->C2 (A), C2->inner (A), inner<->outer half loop (C), outer->C3 (A)
    for p in PETALS:
        b = p["bearing"]
        th = b % 360.0
        inner, outer, hub = f"in-{p['id']}", f"out-{p['id']}", f"hub-{p['id']}"
        if p["id"] in ("N", "S"):
            g = f"G@{th:.0f}"
            ae(g, c2id(th), C2_R - 205.0, "A")
            ae(c2id(th), inner, (PETAL_DIST - PETAL_LOOP) - C2_R, "A")
            ae(outer, c3id(th), C3_R - (PETAL_DIST + PETAL_LOOP), "A")
        else:
            ae(c2id(th), inner, (PETAL_DIST - PETAL_LOOP) - C2_R, "B")
            ae(outer, c3id(th), C3_R - (PETAL_DIST + PETAL_LOOP), "B")
        ae(inner, outer, math.pi * PETAL_LOOP, "C")
        ae(inner, hub, HUB_SPUR, "C")
    return adj


def dijkstra(adj, src, use_time=False):
    import heapq
    dist = {src: 0.0}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18) + 1e-12:
            continue
        for v, w, cls in adj.get(u, []):
            nd = d + (w / ROAD_CLASSES[cls]["speed"] if use_time else w)
            if nd < dist.get(v, 1e18) - 1e-9:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def travel_block(out):
    adj = build_graph()
    START = "grid(-30,-30)"
    D = dijkstra(adj, START, False)
    T = dijkstra(adj, START, True)
    reported_core = {"N": (577, 34.0), "NE": (975, 54.3), "SE": (1035, 58.1),
                     "S": (637, 37.8), "SW": (991, 58.1), "NW": (975, 54.3)}
    core = {}
    for p in PETALS:
        k = f"hub-{p['id']}"
        d, t = D[k], T[k]
        rd, rt = reported_core[p["id"]]
        core[p["id"]] = dict(dist_m=r(d, 1), time_s=r(t, 1), reported_m=rd, reported_s=rt,
                             delta_m=r(d - rd, 1), delta_s=r(t - rt, 1))
    reported_hub = {
        ("N", "NE"): (826, 49), ("N", "SE"): (1224, 67), ("N", "S"): (1214, 72),
        ("N", "SW"): (1224, 67), ("N", "NW"): (826, 49),
        ("NE", "SE"): (826, 51), ("NE", "S"): (1224, 67), ("NE", "SW"): (1622, 87),
        ("NE", "NW"): (1224, 69),
        ("SE", "S"): (826, 49), ("SE", "SW"): (1224, 69), ("SE", "NW"): (1622, 87),
        ("S", "SW"): (826, 49), ("S", "NW"): (1224, 67), ("SW", "NW"): (826, 51),
    }
    pair = {}
    for i, p in enumerate(PETALS):
        for q in PETALS[i + 1:]:
            dd = dijkstra(adj, f"hub-{p['id']}", False)
            tt = dijkstra(adj, f"hub-{p['id']}", True)
            key = (p["id"], q["id"])
            kv = f"{p['id']}<->{q['id']}"
            rd, rt = reported_hub[key]
            pair[kv] = dict(dist_m=r(dd[f"hub-{q['id']}"], 1), time_s=r(tt[f"hub-{q['id']}"], 1),
                            reported_m=rd, reported_s=rt,
                            delta_m=r(dd[f"hub-{q['id']}"] - rd, 1),
                            delta_s=r(tt[f"hub-{q['id']}"] - rt, 1))
    reported_c3 = {"N": (1092, 75.1), "E": (1218, 63.2), "S": (1152, 78.8), "W": (1158, 59.5)}
    c3_keys = {"N": 270.0, "E": 0.0, "S": 90.0, "W": 180.0}
    c3 = {}
    for k, ang in c3_keys.items():
        d, t = D[f"C3@{ang:.3f}"], T[f"C3@{ang:.3f}"]
        rd, rt = reported_c3[k]
        c3[k] = dict(dist_m=r(d, 1), time_s=r(t, 1), reported_m=rd, reported_s=rt,
                     delta_m=r(d - rd, 1), delta_s=r(t - rt, 1))
    # true spawn (-22,-33.6) instead of the (-30,-30) proxy: walk 8 m along z=-30 to corner
    # plus the perpendicular 3.6 m from the spawn to the street centreline.
    spawn = (-22.0, -33.6)
    spawn_to_corner = math.hypot(-22.0 - (-30.0), 0.0) + 3.6  # 8.0 + 3.6 = 11.6 m
    out["core_to_hub"] = core
    out["hub_pairs"] = pair
    out["core_to_c3"] = c3
    out["ring_laps"] = {
        "C1": dict(len_m=r(2 * math.pi * RING, 1), speed=16.0, time_s=r(2 * math.pi * RING / 16.0, 1), reported_s=68.7),
        "C2": dict(len_m=r(2 * math.pi * C2_R, 1), speed=22.0, time_s=r(2 * math.pi * C2_R / 22.0, 1), reported_s=108.5),
        "C3": dict(len_m=r(2 * math.pi * C3_R, 1), speed=22.0, time_s=r(2 * math.pi * C3_R / 22.0, 1), reported_s=274.2),
        "petal_loop": dict(len_m=r(2 * math.pi * PETAL_LOOP, 1), speed=10.0, time_s=r(2 * math.pi * PETAL_LOOP / 10.0, 1)),
    }
    out["spawn_proxy"] = {
        "report_uses": [-30.0, -30.0],
        "config_START": list(spawn),
        "off_road_extra_m": r(spawn_to_corner, 2),
        "N_true_spawn_m": r(core["N"]["dist_m"] + spawn_to_corner, 1),
        "N_true_spawn_time_s": r(core["N"]["time_s"] + spawn_to_corner / 16.0, 1),
        "gate_577_pct3_upper": r(577 * 1.03, 1),
        "within_gate": (core["N"]["dist_m"] + spawn_to_corner) <= 577 * 1.03,
    }
    return out


# ---------------------------------------------------------------------------
# 6. Fog
# ---------------------------------------------------------------------------
def fog_block(out):
    cases = [
        ("old_day", 0.00475), ("old_night", 0.00475 + 0.0019),
        ("3a_day", 0.00085), ("3a_night", 0.00085 + 0.0002),
        ("3a_dusk_extra", 0.00085 + 0.0001),
        ("storm", 0.0268),
    ]
    rows = {}
    for name, rho in cases:
        rows[name] = dict(rho=rho, d50_m=r(math.log(2) / rho, 1),
                          t500=r(math.exp(-rho * 500.0), 3),
                          t1100=r(math.exp(-rho * 1100.0), 3))
    out["cases"] = rows
    # derive storm density from the source formula: base + column*.015 + stormMix*.011 at night full
    base_night = 0.00085 + 0.0002
    storm_full = base_night + 0.015 + 0.011
    out["derived_storm_full_3a"] = dict(rho=r(storm_full, 5), d50_m=r(math.log(2) / storm_full, 1))
    out["old_storm_full"] = dict(rho=r(0.00665 + 0.015 + 0.011, 5),
                                 d50_m=r(math.log(2) / (0.00665 + 0.015 + 0.011), 1))
    out["m12_reported"] = {"old_day": [146, 0.09, 0.01], "3a_day": [815, 0.65, 0.39],
                           "3a_night": [660, 0.59, 0.32], "storm": [26, 0.0, 0.0]}
    return out


# ---------------------------------------------------------------------------
# 7. Chunks
# ---------------------------------------------------------------------------
def chunk_list():
    out = []
    for cx in range(9):
        for cz in range(9):
            x0 = -1152.0 + cx * CHUNK
            z0 = -1152.0 + cz * CHUNK
            nx = min(max(0.0, x0), x0 + CHUNK)
            nz = min(max(0.0, z0), z0 + CHUNK)
            if math.hypot(nx, nz) > W_FACE:
                continue
            out.append(dict(id=f"c{cx}{cz}", cx=cx, cz=cz, x0=x0, z0=z0,
                            core=(3 <= cx <= 5 and 3 <= cz <= 5)))
    return out


def chunks_block(out):
    CH = chunk_list()
    ids = [c["id"] for c in CH]
    excluded = [f"c{cx}{cz}" for cx in range(9) for cz in range(9)
                if f"c{cx}{cz}" not in ids]
    out["count"] = len(CH)
    out["excluded"] = excluded
    out["core_count"] = sum(1 for c in CH if c["core"])
    out["chunk_area_m2"] = CHUNK * CHUNK
    # petal overlap lists (draft's clamp formula)
    report_lists = {
        "N": "c31 c32 c41 c42 c51 c52",
        "NE": "c52 c53 c54 c62 c63 c64 c72 c73 c74",
        "SE": "c54 c55 c56 c64 c65 c66 c74 c75 c76",
        "S": "c36 c37 c46 c47 c56 c57",
        "SW": "c14 c15 c16 c24 c25 c26 c34 c35 c36",
        "NW": "c12 c13 c14 c22 c23 c24 c32 c33 c34",
    }
    petal_chunks = {}
    for p in PETALS:
        lst = []
        for c in CH:
            x0, z0 = c["x0"], c["z0"]
            qx = min(max(p["x"], x0), x0 + CHUNK)
            qz = min(max(p["z"], z0), z0 + CHUNK)
            if math.hypot(p["x"] - qx, p["z"] - qz) <= p["r"]:
                lst.append(c["id"])
        petal_chunks[p["id"]] = lst
    out["petal_chunks"] = petal_chunks
    out["petal_chunk_deltas"] = {
        pid: dict(actual=petal_chunks[pid],
                  reported_extra=sorted(set(report_lists[pid].split()) - set(petal_chunks[pid])),
                  actual_extra=sorted(set(petal_chunks[pid]) - set(report_lists[pid].split())))
        for pid in petal_chunks
    }
    out["petal_new_chunks_outside_core"] = {
        pid: len([i for i in lst if not next(c for c in CH if c["id"] == i)["core"]])
        for pid, lst in petal_chunks.items()
    }
    # N slice 6 chunks
    out["n_slice_chunks"] = petal_chunks["N"]
    out["n_slice_area_km2"] = r(len(petal_chunks["N"]) * CHUNK * CHUNK / 1e6, 4)
    # camera-centred counts (nearest point to chunk <= radius)
    if HAVE_NP:
        C = np.array([[c["x0"], c["z0"]] for c in CH], dtype=float)
        xs = np.arange(-W_FACE + 4.0, W_FACE, 8.0)
        X, Z = np.meshgrid(xs, xs)
        m = X * X + Z * Z <= W_FACE * W_FACE
        pos = np.stack([X[m], Z[m]], axis=1)
        P = pos[:, None, :]
        Q = np.clip(P, C[None, :, :], C[None, :, :] + CHUNK)
        D = np.hypot(P[..., 0] - Q[..., 0], P[..., 1] - Q[..., 1])
        stats = {}
        for rad in (330.0, 600.0):
            cnt = (D <= rad).sum(axis=1)
            i = int(cnt.argmax())
            stats[f"within_{int(rad)}m"] = dict(max=int(cnt.max()),
                                                at=[r(float(pos[i, 0]), 1), r(float(pos[i, 1]), 1)],
                                                positions_over_reported=int((cnt > (12 if rad == 330 else 26)).sum()),
                                                samples=int(len(pos)))
        out["camera_chunk_counts_8m_grid"] = stats
        # petal centres / entries specifically
        pc = {}
        for p in PETALS:
            for label, pt in (("centre", (p["x"], p["z"])), ("entry", tuple(p["entry"]))):
                q = np.clip(np.array(pt), C, C + CHUNK)
                d = np.hypot(q[:, 0] - pt[0], q[:, 1] - pt[1])
                pc[f"{p['id']}_{label}"] = dict(within_330=int((d <= 330).sum()),
                                                within_600=int((d <= 600).sum()))
        out["camera_chunk_counts_petal_points"] = pc
    # terrain LOD vertex arithmetic (m13 numbers referenced by m12 §6.1)
    out["lod_vertices"] = {
        "LOD0_121sq": 121 ** 2, "LOD1_121sq": 121 ** 2, "LOD2_61sq": 61 ** 2,
        "LOD0_3x3": 9 * 121 ** 2,
        "existing_365sq": 365 ** 2,
        "existing_tris_2x364sq": 2 * 364 * 364,
    }
    out["m12_reported"] = dict(count=77, max_within_330=12, max_within_600=26,
                               n_slice_area_km2=0.39, lod0_3x3_vertices=131769)
    return out


# ---------------------------------------------------------------------------
# 8. Gates / rim discs
# ---------------------------------------------------------------------------
def gates_block(out):
    count = math.ceil(2 * math.pi * RIM_DISC_R / RIM_ARC)
    step = 360.0 / count
    per_gate = {}
    for b in GATE_BEARINGS:
        removed = []
        surviving = []
        for k in range(count):
            a = (k * step + 180.0) % 360.0 - 180.0
            d = (a - b + 180.0) % 360.0 - 180.0
            if abs(d) <= GATE_HALF_DEG:
                removed.append(k)
            else:
                surviving.append(abs(d))
        first = min(surviving)
        arc = RIM_DISC_R * math.sin(first * DEG)
        per_gate[str(int(b))] = dict(removed=len(removed), first_surviving_deg=r(first, 3),
                                     first_arc_m=r(arc, 2), half_clear_m=r(arc - RIM_DISC, 2),
                                     opening_m=r(2 * (arc - RIM_DISC), 2),
                                     car_centre_opening_m=r(2 * (arc - RIM_DISC - BODY_R), 2))
    total_removed = sum(g["removed"] for g in per_gate.values())
    out["rim_discs"] = count
    out["arc_step_deg"] = r(step, 4)
    out["chord_between_discs_m"] = r(2 * RIM_DISC_R * math.sin(step / 2 * DEG), 3)
    out["disc_diameter_m"] = 2 * RIM_DISC
    out["sealed_before_gates"] = (2 * RIM_DISC_R * math.sin(step / 2 * DEG)) < 2 * RIM_DISC
    out["gate_half_deg"] = r(GATE_HALF_DEG, 3)
    out["per_gate"] = per_gate
    out["removed_total"] = total_removed
    out["remaining"] = count - total_removed
    out["m12_reported"] = dict(rim_discs=284, per_gate_removed=11, remaining=240,
                               gate_half_deg=6.54, first_surviving_deg=7.61,
                               first_arc_m=32.3, half_clear_m=28.7)
    # rim_veil column arithmetic
    old_cols = math.ceil(2 * math.pi * RIM_FACE / 2.75)
    new_cols = math.ceil(2 * math.pi * W_FACE / 2.75)
    out["rim_veil"] = {
        "old_face_cols_actual": old_cols, "m12_claimed_old_cols": 548,
        "old_vertices_rows13": (old_cols + 1) * 13,
        "new_face_cols": new_cols, "new_vertices_rows13": (new_cols + 1) * 13,
        "tall_deg_at_1km_old": r(math.degrees(math.atan(RIM_TALL / 1000.0)), 3),
        "tall_deg_at_1km_new": r(math.degrees(math.atan(WORLD["veilTall"] / 1000.0)), 3),
    }
    return out


# ---------------------------------------------------------------------------
# 9. Landmarks: clearance, neighbours, roadField port
# ---------------------------------------------------------------------------
def landmarks_block(out):
    rows = []
    nn = {}
    for lm in LANDMARKS:
        lid, code, dist_, x, z, rad, top, rep_d, rep_hsh, rep_clr = lm
        rr = math.hypot(x, z)
        best_d, best_edge = road_query_all(x, z)
        rf = road_field(x, z)
        # audit clearance to the access road that the table intends
        if dist_ == "D0":
            # pre-layby: C1 B; post-layby: layby C at r=193 (same bearing)
            ang = math.degrees(math.atan2(z, x))
            lay_d = abs(193.0 - rr)
            pre = abs(rr - RING) - (ROAD_CLASSES["B"]["hw"] + ROAD_CLASSES["B"]["shoulder"]) - rad
            post = lay_d - (ROAD_CLASSES["C"]["hw"] + ROAD_CLASSES["C"]["shoulder"]) - rad
            audit = dict(pre_layby_clearance_m=r(pre, 2), post_layby_clearance_m=r(post, 2),
                         layby_centreline_dist_m=r(lay_d, 2))
        elif dist_ in ("N", "NE", "SE", "S", "SW", "NW"):
            p = next(p for p in PETALS if p["id"] == dist_)
            dl = abs(math.hypot(x - p["x"], z - p["z"]) - PETAL_LOOP)
            audit = dict(petal_loop_dist_m=r(dl, 2),
                         clearance_m=r(dl - (ROAD_CLASSES["C"]["hw"] + ROAD_CLASSES["C"]["shoulder"]) - rad, 2),
                         r_local=r(math.hypot(x - p["x"], z - p["z"]), 2))
        else:
            dc3 = abs(rr - C3_R)
            trail_d = 0.0  # D trail terminates exactly at the landmark coordinate
            audit = dict(c3_dist_m=r(dc3, 2),
                         clearance_to_C3_m=r(dc3 - 12.0 - rad, 2),
                         trail_endpoint_dist_m=trail_d,
                         clearance_if_trail_counted_m=r(0.0 - (3.0 + 0.5) - rad, 2))
        rows.append(dict(id=lid, code=code, district=dist_, x=x, z=z, r_global=r(rr, 2),
                         collider_r=rad, top=top,
                         reported_d=rep_d, reported_hw_sh=rep_hsh, reported_clearance=rep_clr,
                         audit_clearance=audit,
                         nearest_any=dict(id=best_d[1]["id"], cls=best_d[1]["cls"], d=r(best_d[0], 2)),
                         nearest_edge=dict(id=best_edge[2]["id"], cls=best_edge[2]["cls"],
                                           d=r(best_edge[1], 2), margin=r(best_edge[0], 2)),
                         roadField={k: (r(v, 3) if isinstance(v, float) else v) for k, v in rf.items()}))
        dmin = min(math.hypot(x - o[3], z - o[4]) for o in LANDMARKS if o[0] != lid)
        nn[lid] = r(dmin, 1)
    out["rows"] = rows
    out["nearest_neighbour_m"] = nn
    reported_nn = {"L01": 252.0, "L02": 252.0, "L03": 252.0, "L04": 340.0, "L05": 340.0,
                   "L06": 340.0, "L07": 340.0, "L08": 340.0, "L09": 340.0, "L10": 340.0,
                   "L11": 340.0, "L12": 340.0, "L13": 340.0, "L14": 340.0, "L15": 340.0,
                   "L16": 417.8, "L17": 387.8, "L18": 478.1, "L19": 436.4, "L20": 478.0}
    out["nearest_neighbour_deltas"] = {k: r(nn[k] - reported_nn[k], 2) for k in nn}
    # C3 ring nearest-landmark at 30deg samples
    samples = []
    for a in range(0, 360, 30):
        x, z = _polar(C3_R, float(a))
        d, lm = min((math.hypot(x - o[3], z - o[4]), o[0]) for o in LANDMARKS)
        samples.append(dict(angle=a, nearest=lm, d=r(d, 1)))
    out["c3_30deg_nearest_landmark"] = samples
    ds = [s["d"] for s in samples]
    out["c3_30deg_max"] = max(ds)
    out["c3_30deg_min"] = min(ds)
    # outer landmarks outside a 980 m face?
    out["outer_landmark_r"] = {o[0]: r(math.hypot(o[3], o[4]), 1) for o in LANDMARKS[15:]}
    # roadField gate check: which landmarks does planned gate "roadField matches table" fail?
    fails = []
    for row in rows:
        rf = row["roadField"]
        rep_d = row["reported_d"]
        ok = rf["cls"] is not None and abs(rf["d"] - rep_d) <= 1.5
        if not ok:
            fails.append(dict(id=row["id"], roadField_d=r(rf["d"], 2), roadField_cls=rf["cls"],
                              roadField_id=rf["id"], reported_d=rep_d))
    out["roadField_vs_table_failures"] = fails
    out["m12_reported_clearance"] = {o[0]: o[8] for o in LANDMARKS}
    return out


# ---------------------------------------------------------------------------
# 10. Reactors, hubs
# ---------------------------------------------------------------------------
def hubs_block(out):
    rows = []
    for p, h in zip(PETALS, HUBS):
        rx, rz = p["reactor"]
        rl = math.hypot(rx - p["x"], rz - p["z"])
        rf = road_field(rx, rz)
        rows.append(dict(id=h["id"], district=p["id"], centre=[p["x"], p["z"]], entry=p["entry"],
                         entry_r_local=r(math.hypot(h["entry"][0] - p["x"], h["entry"][1] - p["z"]), 1),
                         pad_r=h["pad"], foot=h["foot"], foot_m2=h["foot"][0] * h["foot"][1],
                         interior_m2=h["interior_m2"], interior_sum=336 + 120 + 80,
                         footprint_half_diag=r(math.hypot(h["foot"][0] / 2, h["foot"][1] / 2), 2),
                         reactor=[rx, rz], reactor_r_local=r(rl, 1),
                         reactor_roadField=dict(d=r(rf["d"], 1), cls=rf["cls"], id=rf["id"]),
                         reactor_d_loop=r(abs(rl - PETAL_LOOP), 1)))
    out["hubs"] = rows
    out["reactor_min_clearance_to_loop_m"] = r(min(x["reactor_d_loop"] for x in rows) - 5.0, 1)
    out["foot_diag_lt_pad"] = all(x["footprint_half_diag"] < x["pad_r"] for x in rows)
    return out


# ---------------------------------------------------------------------------
# 11. Anchors / contracts (m5 cross-check)
# ---------------------------------------------------------------------------
def anchors_block(out):
    comp = {"传送/补给": 35, "站点": 8, "吊舱": 16, "地标": 24, "样本点": 27, "信件": 21}
    total = sum(comp.values())
    m12_new = 6 + 6 + 17 + 4        # hubs + reactors + new landmarks + stations
    old = 37
    lots = (48, 60)
    cap = (old + m12_new + lots[0], old + m12_new + lots[1])
    area = math.pi * W_FACE ** 2 / 1e6
    out["m5_anchor_composition"] = comp
    out["m5_anchor_total"] = total
    out["m5_anchor_total_check"] = (total == 131)
    out["m5_density_3km2"] = r(total / 3.0, 2)
    out["density_at_m12_area"] = r(total / area, 2)
    out["density_at_5km2"] = r(total / 5.0, 2)
    out["m12_new_fixed_anchors"] = m12_new
    out["m12_capacity_total"] = list(cap)
    out["m12_capacity_density"] = [r(cap[0] / area, 1), r(cap[1] / area, 1)]
    out["m12_capacity_gap_to_131"] = [131 - cap[1], 131 - cap[0]]
    out["m5_required_anchors_at_m12_area"] = r(total * area / 3.0, 1)
    out["m5_line514_formula_4km2"] = r(total * 4.0 / 3.0, 1)
    out["contracts"] = dict(orders=150, families=12, min_variants_per_family=15,
                            capacity=12 * 15, avg_per_family=r(150 / 12.0, 2),
                            is_rule_count_not_points=True)
    out["old_anchor_area_m5_km2"] = 0.181
    out["old_anchor_area_m12_km2"] = 0.179
    out["old_anchor_density_m5"] = r(37 / 0.181, 1)
    out["old_anchor_density_m12"] = r(37 / 0.179, 1)
    return out


# ---------------------------------------------------------------------------
# 12. 2AA scaling conflict (m12 §9 R1 vs m16)
# ---------------------------------------------------------------------------
def scale_block(out):
    f = 980.0
    rp, rc3, rc2, pr = 560.0, 820.0, 380.0, 220.0
    area = math.pi * f * f / 1e6
    out["scaled"] = dict(R_PETAL=rp, R_C3=rc3, face=f, area_km2=r(area, 4),
                         petals_6_km2=r(6 * math.pi * pr * pr / 1e6, 4),
                         core_r260=math.pi * CORE_R ** 2 / 1e6,
                         petal_inner_global_r=rp - pr, petal_outer_global_r=rp + pr,
                         C2_CUTS_PETALS=((rp - rc2) < pr),
                         c2_penetration_m=r(pr - (rp - rc2), 1),
                         c2_collar_inner_r=rc2 - 23.4,
                         c2_collar_overlap_petal_m=r((rc2 - 23.4) - (rp - pr), 1),
                         blade_in_len_m=r((rp - PETAL_LOOP) - rc2, 1),
                         blade_out_len_m=r(rc3 - (rp + PETAL_LOOP), 1),
                         petal_gap_m=r(rp - 2 * pr, 1),
                         c3_margin_to_petal_outer_m=r(rc3 - (rp + pr), 1),
                         c3_collar_clear_m=r((rc3 - 23.4) - (rp + pr), 1),
                         c3_to_face_band_m=r(f - rc3, 1),
                         outer_landmarks_outside_face={
                             o[0]: r(math.hypot(o[3], o[4]) - f, 1) for o in LANDMARKS[15:]},
                         all_outer_landmarks_outside=all(math.hypot(o[3], o[4]) > f for o in LANDMARKS[15:]),
                         overshoot_vs_1p5_km2=r(area / 1.5, 2))
    # a repaired 3 km2 variant: move C2 inward and pull outer landmarks inside face with trails
    rep = dict(R_PETAL=rp, R_C3=rc3, face=f, C2=310.0,
               c2_petal_clear_m=r((rp - pr) - 310.0, 1),
               c2_collar_clear_m=r((rp - pr) - (310.0 + 23.4), 1),
               blade_in_len_m=r((rp - PETAL_LOOP) - 310.0, 1),
               outer_landmark_r_target=940.0,
               trails_m={"L16": 120, "L17": 90, "L18": 125, "L19": 80, "L20": 125},
               outer_landmark_rs={lid: rc3 + L for lid, L in
                                  (("L16", 120), ("L17", 90), ("L18", 125), ("L19", 80), ("L20", 125))},
               max_outer_r=rc3 + 125,
               margin_to_face=r(f - (rc3 + 125), 1))
    out["repaired_3km2_variant"] = rep
    # P2AA <= 1.5 km2
    out["p2aa"] = dict(area_cap_km2=1.5,
                       face_for_disc_km2_1p5=r(math.sqrt(1.5e6 / math.pi), 2),
                       core_plus_2_petals_km2=r(math.pi * CORE_R ** 2 / 1e6 + 2 * math.pi * PETAL_RAD ** 2 / 1e6, 4),
                       m12_4p083_is_p3a=True)
    out["m16_reported"] = dict(p2aa_area_cap_km2=1.5, districts_1p0=3, p3a_area="3-5 km2")
    return out


# ---------------------------------------------------------------------------
# 12b. Navigation / radar numbers (m12 §7.6)
# ---------------------------------------------------------------------------
def nav_block(out):
    mid_old = math.ceil(RIM_FACE) + 3
    n_old = 2 * mid_old + 1
    len_old = n_old * n_old
    mid_new = math.ceil(W_FACE) + 3
    n_new = 2 * mid_new + 1
    len_new = n_new * n_new
    out["guidance"] = dict(mid_old=mid_old, N_old=n_old, len_old=len_old,
                           bytes_old_3arrays=len_old * 12,
                           mid_if_world_face=mid_new, N_if_world_face=n_new,
                           len_if_world_face=len_new, bytes_if_world_face=len_new * 12,
                           m12_claimed_len=5303809, m12_claimed_bytes=64 * 1024 * 1024,
                           len_for_claimed_2303sq=2303 * 2303,
                           mid_for_2303=1151)
    out["radar"] = dict(RADAR_R=70.0, SIZE=150.0, HALF=75.0, SCALE=r(75.0 / 70.0, 4),
                        plate_extent_m=140.0, blank_beyond_m=140.0)
    out["disc_radii_for_area"] = {
        "3km2_radius_m": r(math.sqrt(3e6 / math.pi), 1),
        "5km2_radius_m": r(math.sqrt(5e6 / math.pi), 1),
        "1p5km2_radius_m": r(math.sqrt(1.5e6 / math.pi), 2),
    }
    return out


# ---------------------------------------------------------------------------
# 13. G0-a old-map four-block slice (m1 §2.1 / §2.2)
# ---------------------------------------------------------------------------
SLICE_POINTS = {
    "motor_pad": (1.5, -51.5), "hub_pad": (-6.77, 9.98), "science_pad": (4.0, 70.0),
    "habitat_pad": (-44.0, 62.0), "greenhouse": (-54.0, 64.0), "refinery": (50.0, 85.0),
    "port_A": (16.0, -34.0), "night_watch": (60.0, 0.0), "watch_deck": (-16.0, -17.0),
}
ZONES_EXPECTED = {
    "hub": ((0, 0), 22, 0.6, True), "launch": ((-60, -60), 26, 0.6, True),
    "habitat": ((-60, 60), 22, 0.5, True), "industry": ((60, 60), 22, 0.5, True),
    "comms": ((60, -60), 20, 0.5, True), "science": ((0, 60), 20, 0.4, True),
    "motor": ((0, -60), 20, 0.5, True), "watch": ((-16, -17), 11, 0.5, False),
    "night": ((60, 0), 18, 0.4, False), "storm": ((-60, 0), 22, None, False),
    "roadster": ((100, -8), 12, None, False), "wild": ((0, 0), 246, None, False),
}
STREETS_EXPECTED = [
    ("west-avenue", (-30, -90), (-30, 90)),
    ("east-avenue", (30, -90), (30, 90)),
    ("south-street", (-90, -30), (90, -30)),
    ("north-street", (-90, 30), (90, 30)),
]
SLICE_REPORTED_DIST = {
    ("motor_pad", "science_pad"): 121.5, ("science_pad", "habitat_pad"): 48.7,
    ("habitat_pad", "science_pad"): 48.7, ("science_pad", "port_A"): 104.7,
    ("port_A", "refinery"): 123.8, ("refinery", "greenhouse"): 106.1,
    ("greenhouse", "night_watch"): 130.7, ("night_watch", "hub_pad"): 67.5,
    ("hub_pad", "habitat_pad"): 64.0,
}


def parse_config_js(repo):
    txt = (repo / "src/config.js").read_text(encoding="utf-8")
    zones = {}
    for m in re.finditer(r"(\w+):\s*\{\s*name:'[^']*',\s*pos:\[\s*(-?[\d.]+),\s*(-?[\d.]+)\],\s*radius:(\d+)([^}]*)\}", txt):
        key, x, z, rad, rest = m.group(1), float(m.group(2)), float(m.group(3)), int(m.group(4)), m.group(5)
        ph = re.search(r"padHeight:([\d.]+)", rest)
        tp = "teleport:true" in rest
        zones[key] = dict(pos=[x, z], radius=rad, padHeight=float(ph.group(1)) if ph else None,
                          teleport=tp)
    return zones


def parse_plan_js(repo):
    txt = (repo / "src/world/plan.js").read_text(encoding="utf-8")
    streets = []
    for m in re.finditer(r"\{ id: '([^']+)', a: \[\s*(-?[\d.]+),\s*(-?[\d.]+)\], b: \[\s*(-?[\d.]+),\s*(-?[\d.]+)\]\s*\}", txt):
        streets.append((m.group(1), (float(m.group(2)), float(m.group(3))),
                        (float(m.group(4)), float(m.group(5)))))
    return streets


def parse_frontier(repo):
    txt = (repo / "src/world/frontierPlan.js").read_text(encoding="utf-8")
    ring = float(re.search(r"export const RING=([\d.]+)", txt).group(1))
    lanes = [float(x) for x in re.search(r"export const LANES=\[(-?[\d.]+),(-?[\d.]+)\]", txt).groups()]
    sites = []
    for m in re.finditer(r"\{id:'(\w)',x:([^,]+),z:([^,]+),name:\[", txt):
        def ev(s):
            return eval(s.replace("RING", str(ring)), {"__builtins__": {}}, {})
        sites.append((m.group(1), ev(m.group(2)), ev(m.group(3))))
    pods = [(154, -154), (154, 154), (-154, 154), (-154, -154)]
    lms = []
    for m in re.finditer(r"\{id:'(\w+)',x:(-?[\d.]+),z:(-?[\d.]+),name:\[[^\]]*\],asset:'(\w+)',scale:([\d.]+),heading:(-?[\d.]+),r:(\d+),top:(\d+)\}", txt):
        lms.append(dict(id=m.group(1), x=float(m.group(2)), z=float(m.group(3)),
                        asset=m.group(4), scale=float(m.group(5)), r=float(m.group(7)),
                        top=float(m.group(8))))
    return dict(ring=ring, lanes=lanes, sites=sites, pods=pods, landmarks=lms)


def slice_block(repo, out):
    zones = parse_config_js(repo)
    streets = parse_plan_js(repo)
    fr = parse_frontier(repo)
    src_props = (repo / "src/world/props.js").read_text(encoding="utf-8")
    src_conf = (repo / "src/config.js").read_text(encoding="utf-8")
    src_deliv = (repo / "src/deliveries.js").read_text(encoding="utf-8")
    src_disp = (repo / "src/dispatch.js").read_text(encoding="utf-8")

    # source pins
    pins = {
        "zones_count_is_12": len(zones) == 12,
        "zones_teleport_7": sum(1 for z in zones.values() if z["teleport"]) == 7,
        "grid_count_6": sum(1 for z in zones.values() if z["teleport"]) - 1 == 6,
        "zones_exact_match": all(k in zones and zones[k]["pos"] == list(v[0]) and
                                 zones[k]["radius"] == v[1] and zones[k]["padHeight"] == v[2] and
                                 zones[k]["teleport"] == v[3]
                                 for k, v in ZONES_EXPECTED.items()) and len(zones) == len(ZONES_EXPECTED),
        "streets_exact_match": len(streets) == 4 and
                               all((n, a, b) in [(s[0], s[1], s[2]) for s in streets]
                                   for n, a, b in STREETS_EXPECTED),
        "frontier_ring_175": fr["ring"] == 175.0,
        "frontier_lanes_pm30": fr["lanes"] == [-30.0, 30.0],
        "frontier_sites_4": [(s[0], round(s[1], 3), round(s[2], 3)) for s in fr["sites"]] ==
                            [("N", 0.0, -175.0), ("E", 175.0, 0.0), ("S", 0.0, 175.0), ("W", -175.0, 0.0)],
        "frontier_landmarks_3": [(l["id"], l["x"], l["z"]) for l in fr["landmarks"]] ==
                                [("WX", -126.0, -126.0), ("OR", 126.0, -126.0), ("CR", 126.0, 126.0)],
        "props_hub_expr": "hx - 6.77, hz + 9.98" in src_props,
        "props_habitat_expr": "vx + 16, vz + 2" in src_props,
        "props_science_expr": "sx + 4, sz + 10" in src_props,
        "props_motor_expr": "mx + 1.5, mz + 8.5" in src_props,
        "dispatch_A_16_-34": "{id:'A',x:16,z:-34" in src_disp,
        "deliveries_greenhouse": "[-54,64,'温室'" in src_deliv,
        "deliveries_refinery": "[50,85,'提纯站'" in src_deliv,
        "deliveries_labs_8_79": "[8,79,'科研区'" in src_deliv,
        "config_START": "export const START = { pos:[-22, -33.6, 0.6]" in src_conf,
    }
    # pads recomputed from ZONES + offsets in props.js
    pads = {
        "hub_pad": (zones["hub"]["pos"][0] - 6.77, zones["hub"]["pos"][1] + 9.98),
        "habitat_pad": (zones["habitat"]["pos"][0] + 16, zones["habitat"]["pos"][1] + 2),
        "science_pad": (zones["science"]["pos"][0] + 4, zones["science"]["pos"][1] + 10),
        "motor_pad": (zones["motor"]["pos"][0] + 1.5, zones["motor"]["pos"][1] + 8.5),
    }
    la = (zones["launch"]["pos"][0] + 4, zones["launch"]["pos"][1] + 17)
    ind = (zones["industry"]["pos"][0] - 3, zones["industry"]["pos"][1] + 20)
    com = (zones["comms"]["pos"][0] - 9, zones["comms"]["pos"][1] - 8)

    # distances (m1 verify_output)
    dists = {}
    for (a, b), rep in SLICE_REPORTED_DIST.items():
        d = math.hypot(SLICE_POINTS[a][0] - SLICE_POINTS[b][0], SLICE_POINTS[a][1] - SLICE_POINTS[b][1])
        dists[f"{a}->{b}"] = dict(actual=r(d, 1), reported=rep, delta=r(d - rep, 2))
    ice_run = (dists["science_pad->port_A"]["actual"] + dists["port_A->refinery"]["actual"] +
               dists["refinery->greenhouse"]["actual"])
    # four blocks (3x3 lattice cells) and zone containment
    blocks = {
        "hub": dict(bounds=(-30, 30, -30, 30), zone="hub", pad="hub_pad"),
        "motor": dict(bounds=(-30, 30, -90, -30), zone="motor", pad="motor_pad"),
        "science": dict(bounds=(-30, 30, 30, 90), zone="science", pad="science_pad"),
        "habitat": dict(bounds=(-90, -30, 30, 90), zone="habitat", pad="habitat_pad"),
    }
    blk = {}
    for k, v in blocks.items():
        x0, x1, z0, z1 = v["bounds"]
        px, pz = SLICE_POINTS[v["pad"]]
        zc = zones[v["zone"]]
        blk[k] = dict(bounds=list(v["bounds"]), zone=v["zone"], zone_pos=zc["pos"], zone_radius=zc["radius"],
                      pad=[px, pz], pad_in_block=(x0 <= px <= x1 and z0 <= pz <= z1),
                      pad_to_zone_centre=r(math.hypot(px - zc["pos"][0], pz - zc["pos"][1]), 2),
                      pad_inside_zone=math.hypot(px - zc["pos"][0], pz - zc["pos"][1]) <= zc["radius"])
    # all slice points: zone membership & street corridor distance
    sp = {}
    for name, (x, z) in SLICE_POINTS.items():
        inside = [k for k, v in zones.items() if k != "wild" and
                  math.hypot(x - v["pos"][0], z - v["pos"][1]) <= v["radius"]]
        dstreet = min(_dist_item(x, z, it) for it in ROADS if it["group"] == "core_street")
        sit = min((it for it in ROADS if it["group"] == "core_street"),
                  key=lambda it: _dist_item(x, z, it))
        sp[name] = dict(x=x, z=z, r=r(math.hypot(x, z), 2), zones=inside,
                        nearest_street=sit["id"], d_street=r(dstreet, 2),
                        inside_street_hw=(dstreet <= STREET_HW),
                        inside_street_corridor=(dstreet <= STREET_HW + PAVEMENT),
                        signed_clearance_to_rim_inner_m=r((RIM_DISC_R - RIM_DISC) - math.hypot(x, z), 2))
    # on-road detour estimator: walk on grid streets via nearest point projection to the street
    # network (4 streets + C1 + connectors are the only paved roads on the old map).
    # Build a fine graph along the 4 streets + C1 + connectors at 5 m steps and attach each point
    # to its nearest street point (with straight off-road leg).
    def street_graph():
        import heapq
        nodes = {}

        def key(x, z):
            return (round(x, 3), round(z, 3))

        def add(x, z):
            nodes.setdefault(key(x, z), [])

        def link(a, b, w):
            nodes.setdefault(a, []).append((b, w))
            nodes.setdefault(b, []).append((a, w))
        segs = [((-30, -90), (-30, 90)), ((30, -90), (30, 90)), ((-90, -30), (90, -30)), ((-90, 30), (90, 30))]
        for a, b in segs:
            n = int(round(math.hypot(b[0] - a[0], b[1] - a[1]) / 5.0))
            pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
            for p in pts:
                add(*p)
            for p, q in zip(pts, pts[1:]):
                link(key(*p), key(*q), 5.0)
        return nodes, key

    return pins, pads, la, ind, com, dists, ice_run, blk, sp, fr, zones, streets


def slice_node_route(points, nodes, key):
    """Return shortest distances between given points on 4-street grid (off-road legs counted)."""
    import heapq

    def nearest_node(x, z):
        best = None
        for k in nodes:
            d = math.hypot(k[0] - x, k[1] - z)
            if best is None or d < best[0]:
                best = (d, k)
        return best

    attach = {n: nearest_node(*p) for n, p in points.items()}

    def dij(src):
        dist = {src: 0.0}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e18) + 1e-9:
                continue
            for v, w in nodes[u]:
                nd = d + w
                if nd < dist.get(v, 1e18) - 1e-9:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return dist

    out = {}
    for i, a in enumerate(["science_pad", "port_A", "refinery", "greenhouse"]):
        pass
    seq = ["science_pad", "port_A", "refinery", "greenhouse"]
    total = 0.0
    legs = {}
    for a, b in zip(seq, seq[1:]):
        da, ka = attach[a]
        db, kb = attach[b]
        dd = dij(ka)[kb] + da + db
        legs[f"{a}->{b}"] = dict(offroad_attach_m=r(da + db, 1), on_road_m=r(dd - da - db, 1),
                                 total_m=r(dd, 1))
        total += dd
    out["ice_run_legs"] = legs
    out["ice_run_road_total_m"] = r(total, 1)
    return out


def slice_g0a_block(repo, out):
    pins, pads, la, ind, com, dists, ice_run, blk, sp, fr, zones, streets = slice_block(repo, out)
    out["source_pins"] = pins
    out["all_source_pins_pass"] = all(pins.values())
    out["pads_recomputed"] = {k: [r(v[0], 2), r(v[1], 2)] for k, v in pads.items()}
    out["other_pads_recomputed"] = {"launch": [r(la[0], 1), r(la[1], 1)],
                                    "industry": [r(ind[0], 1), r(ind[1], 1)],
                                    "comms": [r(com[0], 1), r(com[1], 1)]}
    out["pads_match_m1"] = all(abs(pads[k][0] - SLICE_POINTS[k][0]) < 1e-6 and
                               abs(pads[k][1] - SLICE_POINTS[k][1]) < 1e-6 for k in pads)
    out["distances"] = dists
    out["ice_run_straight_total_m"] = r(ice_run, 1)
    out["ice_run_reported_m"] = 334.6
    out["blocks"] = blk
    out["points"] = sp
    # zone circle overlaps (excluding wild, which intentionally covers everything)
    zl = list(zones.items())
    overl = []
    for i, (ka, va) in enumerate(zl):
        if ka == "wild":
            continue
        for kb, vb in zl[i + 1:]:
            if kb == "wild":
                continue
            d = math.hypot(va["pos"][0] - vb["pos"][0], va["pos"][1] - vb["pos"][1])
            if d < va["radius"] + vb["radius"]:
                overl.append(dict(a=ka, b=kb, d=r(d, 2), sum_r=va["radius"] + vb["radius"]))
    out["zone_circle_overlaps_ex_wild"] = overl
    # rim barrier: 284 discs, clearance of the whole slice region
    min_rim = min(math.hypot(x, z) for x, z in SLICE_POINTS.values())
    max_r_pts = max(math.hypot(x, z) for x, z in SLICE_POINTS.values())
    out["rim_check"] = dict(nearest_disc_surface_m=r((RIM_DISC_R - RIM_DISC) - max_r_pts, 1),
                            farthest_slice_point_r=r(max_r_pts, 1),
                            block_max_r=r(math.hypot(90, 90), 2),
                            clear_of_rim=max_r_pts < (RIM_DISC_R - RIM_DISC - BODY_R),
                            clearance_to_rim_inner_m=r((RIM_DISC_R - RIM_DISC) - max_r_pts, 1))
    # straight ice-run legs: do they cut the hub plaza (pedestrian, r=22)?
    hub = zones["hub"]
    legs = []
    pts = {"science_pad": SLICE_POINTS["science_pad"], "port_A": SLICE_POINTS["port_A"],
           "refinery": SLICE_POINTS["refinery"], "greenhouse": SLICE_POINTS["greenhouse"]}
    seq = ["science_pad", "port_A", "refinery", "greenhouse"]
    for a, b in zip(seq, seq[1:]):
        ax, az = pts[a]
        bx, bz = pts[b]
        dx, dz = bx - ax, bz - az
        t = ((hub["pos"][0] - ax) * dx + (hub["pos"][1] - az) * dz) / (dx * dx + dz * dz)
        t = max(0.0, min(1.0, t))
        px, pz = ax + dx * t, az + dz * t
        dhub = math.hypot(px - hub["pos"][0], pz - hub["pos"][1])
        legs.append(dict(leg=f"{a}->{b}", min_dist_to_hub_centre=r(dhub, 2),
                         crosses_hub_plaza_r22=dhub < hub["radius"],
                         closest_point=[r(px, 2), r(pz, 2)]))
    out["ice_run_legs_vs_hub_plaza"] = legs
    # on-road route estimate
    nodes, key = street_graph_local()
    out["ice_run_road_route"] = slice_node_route(pts, nodes, key)
    # G0-a N slice geometry (m12 §8.1)
    new_roads = 2 * math.hypot(205.0 * math.cos(8 * DEG) - RING, 205.0 * math.sin(8 * DEG)) + \
                (510.0 - 205.0) + 2 * math.pi * PETAL_LOOP + HUB_SPUR
    out["g0a_n_slice"] = dict(new_roads_m=r(new_roads, 1), reported=1286.0,
                              chunks=6, chunk_area_km2=r(6 * CHUNK * CHUNK / 1e6, 4),
                              reported_area_km2=0.39,
                              n_route_from_corner_m=577.1)
    draft_txt = (repo / "docs/GDD-refs/m12/worldPlan.draft.js").read_text(encoding="utf-8")
    draft_imports = [ln for ln in draft_txt.split("\n") if ln.strip().startswith("import ")]
    out["zones_zero_change"] = dict(
        zones_count=len(zones),
        teleport_count=sum(1 for z in zones.values() if z["teleport"]),
        grid_count=sum(1 for z in zones.values() if z["teleport"]) - 1,
        world_plan_exists=(repo / "src/world/worldPlan.js").exists(),
        draft_imports=draft_imports,
        draft_imports_zones=any("ZONES" in ln for ln in draft_imports),
        draft_mutates_zones=bool(re.search(r"ZONES\s*(\[|=|\.)\s*(push|splice|sort|pop)|\bZONES\s*=", draft_txt)),
        zones_sha_pinned=hashlib.sha256((repo / "src/config.js").read_bytes()).hexdigest()[:16])
    out["hub_watch_overlap"] = dict(zone="hub/watch", overlap_note="watch (-16,-17,r11) lies inside hub r22 (existing 1.4.0 design: viewing deck on plaza)")
    return out


def street_graph_local():
    nodes = {}

    def key(x, z):
        return (round(x, 3), round(z, 3))

    def add(x, z):
        nodes.setdefault(key(x, z), [])

    def link(a, b, w):
        nodes.setdefault(a, []).append((b, w))
        nodes.setdefault(b, []).append((a, w))
    segs = [((-30, -90), (-30, 90)), ((30, -90), (30, 90)), ((-90, -30), (90, -30)), ((-90, 30), (90, 30))]
    for a, b in segs:
        n = int(round(math.hypot(b[0] - a[0], b[1] - a[1]) / 5.0))
        pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        for p in pts:
            add(*p)
        for p, q in zip(pts, pts[1:]):
            link(key(*p), key(*q), 5.0)
    return nodes, key


# ---------------------------------------------------------------------------
# 14. Source claim audit (file:line evidence against m12 §7.1 / §5.3 / §11)
# ---------------------------------------------------------------------------
SOURCE_CLAIMS = [
    # id, file, claimed line spec, literal/substring
    ("config.ISLAND", "src/config.js", "33", "export const ISLAND"),
    ("config.RIM", "src/config.js", "42-52", "export const RIM ="),
    ("config.RIM.face", "src/config.js", "42-52", "face: RIM_DISC_R - RIM_DISC"),
    ("config.RIM.arc", "src/config.js", "42-52", "arc: 5.4"),
    ("config.ZONES", "src/config.js", "54-71", "export const ZONES ="),
    ("config.TERRAIN", "src/config.js", "77", "export const TERRAIN"),
    ("plan.STREET_HW", "src/world/plan.js", "13-15", "export const STREET_HW"),
    ("plan.PAVEMENT", "src/world/plan.js", "13-15", "export const PAVEMENT"),
    ("plan.SETBACK", "src/world/plan.js", "13-15", "export const SETBACK"),
    ("plan.CORRIDOR", "src/world/plan.js", "16", "export const CORRIDOR"),
    ("plan.MOUTH", "src/world/plan.js", "27", "export const MOUTH"),
    ("plan.STREETS", "src/world/plan.js", "32-37", "export const STREETS"),
    ("plan.frontageLimit", "src/world/plan.js", "43-44", "export const frontageLimit"),
    ("frontierPlan.RING", "src/world/frontierPlan.js", "2-17", "export const RING"),
    ("frontierPlan.LANES", "src/world/frontierPlan.js", "2-17", "export const LANES"),
    ("frontierPlan.SITES", "src/world/frontierPlan.js", "4-9", "export const SITES"),
    ("frontierPlan.PODS", "src/world/frontierPlan.js", "10", "export const PODS"),
    ("frontierPlan.LANDMARKS", "src/world/frontierPlan.js", "13-17", "export const LANDMARKS"),
    ("outerTerrain.DATUM", "src/world/outerTerrain.js", "7-17", "const DATUM = .55"),
    ("outerTerrain.frontierDistance", "src/world/outerTerrain.js", "22-31", "export function frontierDistance"),
    ("outerTerrain.frontierRoute", "src/world/outerTerrain.js", "30-51", "export function frontierRoute"),
    ("outerTerrain.stationDeck", "src/world/outerTerrain.js", "36-51", "export function stationDeck"),
    ("outerTerrain.frontierGrade", "src/world/outerTerrain.js", "42-51", "export function frontierGrade"),
    ("outerTerrain.badlands", "src/world/outerTerrain.js", "60-81", "export function badlands"),
    ("outerTerrain.railPass", "src/world/outerTerrain.js", "83-85", "export function railPass"),
    ("props.rimDiscs", "src/world/props.js", "677-685", "const rimDiscs"),
    ("props.teleports", "src/world/props.js", "1157", "const teleports"),
    ("props.rimRing", "src/world/props.js", "3044-3070", "const ring = rimDiscs(RIM.discR)"),
    ("props.rimReport", "src/world/props.js", "3044-3070", "rimReport ="),
    ("physics.MAX_SPEED", "src/vehicle/physics.js", "4", "const MAX_SPEED = 32"),
    ("physics.RIDE", "src/vehicle/physics.js", "12-15", "export const RIDE"),
    ("physics.BODY_R", "src/vehicle/physics.js", "12-15", "export const BODY_R"),
    ("physics.ROOF", "src/vehicle/physics.js", "12-15", "export const ROOF"),
    ("physics.topSpeed", "src/vehicle/physics.js", "112", "const topSpeed"),
    ("physics.collidePad", "src/vehicle/physics.js", "249-278", "this.truck ? 1.24 : BODY_R"),
    ("physics.SOFT_R", "src/vehicle/physics.js", "289-296", "const SOFT_R = 1140, HARD_R = 1180"),
    ("environment.fogInit", "src/world/environment.js", "57-65", "scene.fog = new THREE.FogExp2"),
    ("environment.fogDensity", "src/world/environment.js", "188", "this.fog.density = 0.00475"),
    ("environment.stormAdd", "src/world/environment.js", "197", "column * 0.015"),
    ("expedition.slot", "src/expedition.js", "14", "const slot='rsb.sol.v2'"),
    ("expedition.poseGuard", "src/expedition.js", "26", "RIM.face+1"),
    ("expedition.saveGame", "src/expedition.js", "29", "export const saveGame"),
    ("storm.HOLD", "src/world/storm.js", "23-28", "const HOLD = { calm: [140, 230]"),
    ("storm.LEAD_SPEED", "src/world/storm.js", "23-28", "const LEAD_SPEED = 21"),
    ("storm.SPAWN", "src/world/storm.js", "23-28", "const SPAWN = 320"),
    ("storm.SLAB_TAIL", "src/world/storm.js", "23-28", "const SLAB_TAIL = 260"),
    ("storm.BAND", "src/world/storm.js", "23-28", "const BAND = 46"),
    ("rim_veil.COLS", "src/world/rim_veil.js", "45", "const COLS = Math.ceil(2*Math.PI*RIM.face/2.75)"),
    ("rim_veil.create", "src/world/rim_veil.js", "90", "export function createRimVeil"),
    ("chart.EXTENT", "src/ui/chart.js", "28-30", "const EXTENT = ISLAND.rim + 4"),
    ("chart.GS", "src/ui/chart.js", "28-30", "const GS = 240"),
    ("chart.heightAt", "src/ui/chart.js", "46", "heightAt(-EXTENT + i * CELL, z)"),
    ("radar.RADAR_R", "src/ui/radar.js", "8-12", "const RADAR_R = 70"),
    ("radar.SIZE", "src/ui/radar.js", "8-12", "const SIZE = 150"),
    ("radar.bakePlate", "src/ui/radar.js", "130-165", "function bakePlate(ctx)"),
    ("guidance.mid", "src/ui/guidance.js", "8-10", "const mid=Math.ceil(RIM.face)+3"),
    ("frontier.landmarkMask", "src/frontier.js", "16-21", "landmarkMask=()=>Number(read(landmarkKey,0))&((1<<LANDMARKS.length)-1)"),
    ("frontier.scanLandmark", "src/frontier.js", "17-21", "export function scanLandmark(i)"),
    ("contracts.SOL", "src/contracts.js", "9", "const SOL = 300"),
    ("contracts.landmarkPoints", "src/contracts.js", "20-24", "const landmarkPoints"),
    ("contracts.TEMPLATES", "src/contracts.js", "26-63", "const TEMPLATES"),
    ("main.camera", "src/main.js", "55", "new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.4, 9000)"),
    ("main.GRID_COUNT", "src/main.js", "90", "const GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1"),
    ("main.scanDist12", "src/main.js", "774", "LANDMARKS.findIndex(lm=>dist(phys,lm)<12)"),
    ("terrain.PlaneGeometry", "src/world/terrain.js", "838-856", "new THREE.PlaneGeometry(size, size, seg, seg)"),
    ("terrain.survey", "src/world/terrain.js", "872-885", "function survey(regrade=false)"),
    ("terrain.SCATTER_R", "src/world/terrain.js", "1032-1034", "const SCATTER_R = ISLAND.rim + 12"),
    ("terrain.SAND_R", "src/world/terrain.js", "1032-1034", "const SAND_R = ISLAND.radius - 8"),
    ("height.rimWall", "src/world/height.js", "281-345", "function rimWall(th, r)"),
    ("height.rawHeight", "src/world/height.js", "348-380", "function rawHeight(x, z)"),
    ("height.pads", "src/world/height.js", "391-392", "const pads = []"),
    ("height.roads", "src/world/height.js", "447", "const roads = STREETS.map"),
    ("height.deckAt", "src/world/height.js", "596-755", "export function deckAt"),
    ("height.pavedAt", "src/world/height.js", "596-755", "export function pavedAt"),
    ("height.roadAt", "src/world/height.js", "596-755", "export function roadAt"),
    ("height.gradedAt", "src/world/height.js", "596-755", "export function gradedAt"),
    ("height.surfaceAt", "src/world/height.js", "596-755", "export function surfaceAt"),
    ("height.surfaceType", "src/world/height.js", "596-755", "export function surfaceType"),
    ("height.SURFACE_GRIP", "src/world/height.js", "753-755", "const SURFACE_GRIP"),
    ("height.SURFACE_DRAG", "src/world/height.js", "753-755", "const SURFACE_DRAG"),
    ("districts.FRONTAGES", "src/world/districts.js", "7-14", "export const FRONTAGES"),
]


def parse_line_spec(spec):
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.append((int(a), int(b)))
        elif part:
            out.append((int(part), int(part)))
    return out


def source_audit(repo, out):
    cache = {}
    results = []
    mism = []
    missing = []
    for cid, rel, claimed, pat in SOURCE_CLAIMS:
        p = repo / rel
        if rel not in cache:
            cache[rel] = p.read_text(encoding="utf-8").split("\n")
        lines = cache[rel]
        hits = [i + 1 for i, ln in enumerate(lines) if pat in ln]
        if not hits:
            status = "missing"
            missing.append(dict(id=cid, file=rel, claimed=claimed, pattern=pat))
            results.append(dict(id=cid, file=rel, claimed=claimed, hits=[], status=status))
            continue
        ranges = parse_line_spec(claimed)
        in_claim = any(any(a <= h <= b for h, _ in [(h, 1)] for a, b in [rg]) for h in hits for rg in ranges)
        # simpler explicit check
        in_claim = any(a <= h <= b for h in hits for a, b in ranges)
        status = "ok" if in_claim else "line_mismatch"
        row = dict(id=cid, file=rel, claimed=claimed, hits=hits, actual_first=hits[0],
                   status=status)
        results.append(row)
        if status != "ok":
            mism.append(row)
    out["claims"] = results
    out["summary"] = dict(total=len(results),
                          ok=sum(1 for x in results if x["status"] == "ok"),
                          line_mismatch=len(mism), missing=len(missing))
    out["mismatches"] = mism
    out["missing"] = missing
    # m1 line-ref spot checks (G0-a data) — from draft-firstNightData.js comments
    m1_checks = []
    deliv = (repo / "src/deliveries.js").read_text(encoding="utf-8").split("\n")
    for pat, claimed_line, note in [("[50,85,'提纯站'", 14, "m1 draft says deliveries.js:14 for refinery [50,85]"),
                                    ("[-54,64,'温室'", 8, "m1 draft says deliveries.js:8 for greenhouse [-54,64]")]:
        hits = [i + 1 for i, ln in enumerate(deliv) if pat in ln]
        m1_checks.append(dict(pattern=pat, claimed=claimed_line, hits=hits,
                              ok=(claimed_line in hits), note=note))
    out["m1_line_checks"] = m1_checks
    return out


# ---------------------------------------------------------------------------
# 15. Findings (conflicts / defects) — each has evidence and a ruling suggestion
# ---------------------------------------------------------------------------
def findings_block(out):
    f = []

    def add(fid, sev, title, evidence, *texts):
        impact = " ".join(texts[:-1])
        ruling = texts[-1]
        f.append(dict(id=fid, severity=sev, title=title, evidence=evidence,
                      impact=impact, ruling=ruling))

    add("F01", "high", "m12 4.083 km² 与 m16 1.0 默认盘「3 城区 ≤1.5 km²」冲突；m12 §9 R1 的 980 m 缩尺仍 3.02 km²",
        ["docs/GDD/06-world-map.md:9-31 (4.083 km² 目标)",
         "docs/GDD/06-world-map.md:669 (R1: R_PETAL 640→560 / R_C3 960→820 / face 1140→980 → 3.02 km²)",
         "docs/GDD/15-risk-gates-redteam.md:6,29,197,446,471,495,599",
         "docs/GDD/README.md:14,76,110 (A12)"],
        "π·980²=%.4f km² = 1.5 km² 上限的 %.2f×；m12 整盘 4.083 km² = %.2f×" %
        (out["scale_2aa"]["scaled"]["area_km2"], out["scale_2aa"]["scaled"]["overshoot_vs_1p5_km2"],
         out["areas"]["analytic_face_km2"] / 1.5),
        "裁决：1.0 默认按 m16 P2AA：≤1.5 km²、3 城区（旧核 0.181 km² + 2 区）＝圆盘 face≤%.1f m；m12 4.083 km² 与其 980 m 缩尺均为 P2/融资后（需先过 WP-09 3 km² 流式 spike）。980 m 缩尺不能直接当 1.0 盘。" %
        out["scale_2aa"]["p2aa"]["face_for_disc_km2_1p5"])
    s = out["scale_2aa"]["scaled"]
    add("F02", "high", "m12 §9 R1 的 980 m 缩尺几何不成立：C2 穿透六瓣、5 座外环地标越出 face 980",
        ["docs/GDD/06-world-map.md:669 (只改了 3 个参数)",
         "C2 r=380 vs 瓣内缘 560−220=340 → C2 环距瓣心 180 < 220，穿入瓣 %.0f m（含 A 级 grade collar %.1f m）" % (s["c2_penetration_m"], -s["c2_collar_overlap_petal_m"]),
         "外环地标 r=%s 全部 > 980（越界 %s m）" % (
             list(out["landmarks"]["outer_landmark_r"].values()),
             list(s["outer_landmarks_outside_face"].values())),
         "blade-in 从 130 m 缩到 %.0f m；若按该缩尺落地，6 瓣 pad 会被 C2 整平覆盖、5 座外环地标落在世界外。" % s["blade_in_len_m"]],
        "980 m 缩尺只改 3 个常量 → 路网/地标/地貌没有同步缩；不能作为可执行 3 km² 方案。",
        "若要做 3 km² spike：改用修复版（C2=310、face=980、C3=820；外环地标 r=940/910/945/900/945，D 支路 120/90/125/80/125 从 C3 起算；见 golden.scale_2aa.repaired_3km2_variant）或按 m13/m12 §6 重新排布。")
    add("F03", "medium", "m12 地貌面积表用 r∈(260,1140] 复算，但 §2.5 表中径向写「380–1140」",
        ["docs/GDD/06-world-map.md:64-76 (§1.3: 1.289/1.289/1.293 raw, 0.985/0.985/0.988 net)",
         "docs/GDD/06-world-map.md:158-170 (§2.5 地貌表: 径向 380–1140)",
         "verify_plan2.py: 用 core=R<=260 作为地貌起始"],
        "解析面积：r∈(260,1140] 每扇区 %.4f km²；r∈(380,1140] 每扇区 %.4f km²（差 %.4f km² = 260–380 环带的三分之一）。4 m 网格复算 raw=1.289/1.289/1.293 只在 260 起点成立。" %
        (out["areas"]["composition_analytic"]["wild_biome_wedge_analytic_260_1140"],
         out["areas"]["composition_analytic"]["wild_biome_wedge_analytic_380_1140"],
         out["areas"]["composition_analytic"]["wild_biome_wedge_analytic_260_1140"] - out["areas"]["composition_analytic"]["wild_biome_wedge_analytic_380_1140"]),
        "面积表与地貌公式的径向定义不一致；按 380 起点时 三地貌净面积合计只有约 2.718 km²（不是 2.959）。",
        "统一为 r∈(260,1140]：260–380 作为 frontierGrade/旧 badlands → biome 的 120 m 混合过渡带，面积表不变；并把 §2.5 表的径向改为 260–1140（注过渡 260–380）。")
    add("F04", "medium", "worldPlan.draft.js roadField() 的 PAD_PRE=26 方形预筛导致 4 座轴向瓣内地标返回错误道路（C3 d=297.8 而非瓣环 d=40）",
        ["docs/GDD-refs/m12/worldPlan.draft.js:152-196 (PAD_PRE=26; ring bbox = c ± (r+26); roadField 183)",
         "L04 (170,−640)/L05 (−170,−640)/L10 (170,640)/L11 (−170,640) 距环心 170 m > 130+26=156 → bbox 剔除",
         "out.landmarks.roadField_vs_table_failures 共 %d 条" % len(out["landmarks"]["roadField_vs_table_failures"])],
        "roadField(L04/L05/L10/L11) 返回 {d:297.8, cls:'A', id:'C3'}（应为 loop-N/S d=40）；另外 L16–L20 返回 trail d=0（表列 120/90/125/80/125）、L01–L03 返回 C1 d=3.19（不是港湾 14.8），按 §8.4 探针「roadField 在 20 地标处与表一致」会失败 %d/20。" % len(out["landmarks"]["roadField_vs_table_failures"]),
        "修：PAD_PRE 改为按最宽边界（或对 ring 预筛用 |hypot−r|≤PAD_PRE 不使用方形 bbox，改为 hypot ≤ r+PAD_PRE 的环形盒）；探针口径改为「clearance to through-road」，并对地标自身接入支路/港湾做白名单。")
    add("F05", "medium", "§6.2 对角瓣 chunk 表多算了 c54/c34（各瓣 8 块不是 9 块）",
        ["docs/GDD/06-world-map.md:355-373 (§6.2 表)",
         "实际 clamp 距离：NE 8 块=%s；SE 8 块=%s；SW 8 块=%s；NW 8 块=%s（见 golden.chunks.petal_chunks）" %
         (out["chunks"]["petal_chunks"]["NE"], out["chunks"]["petal_chunks"]["SE"],
          out["chunks"]["petal_chunks"]["SW"], out["chunks"]["petal_chunks"]["NW"]),
         "四瓣的 reported_extra/actual_extra: %s" % json.dumps(out["chunks"]["petal_chunk_deltas"], ensure_ascii=False)],
        "9×9=81→77 总块数仍对；但按报告清单去实例化会多建 4 个离瓣心最近点 256.4 m（超瓣半径 36.4 m）的块（c54 对 NE/SE、c34 对 SW/NW），并漏掉真实块 c52/c55/c35/c33。",
        "以 golden.chunks.petal_chunks 为准更新 §6.2 表；把 chunk-petal 相交做成可执行断言。")
    add("F06", "medium", "「≤330 m 最多 12 块、≤600 m 最多 26 块」不是全局最大值：8 m 采样为 14 / 32",
        ["docs/GDD/06-world-map.md:367,707 (§6.2 / §11)",
         "golden.chunks.camera_chunk_counts_8m_grid: within330 max=%d @%s；within600 max=%d @%s" %
         (out["chunks"]["camera_chunk_counts_8m_grid"]["within_330m"]["max"],
          out["chunks"]["camera_chunk_counts_8m_grid"]["within_330m"]["at"],
          out["chunks"]["camera_chunk_counts_8m_grid"]["within_600m"]["max"],
          out["chunks"]["camera_chunk_counts_8m_grid"]["within_600m"]["at"]),
         "12/26 只在瓣中心/部分边界取得（N 瓣中心 12/23，NE 中心 10/26）；超过 12/26 的采样点占 within330 %.0f%%, within600 %.0f%%。" %
         (100.0 * out["chunks"]["camera_chunk_counts_8m_grid"]["within_330m"]["positions_over_reported"] /
          out["chunks"]["camera_chunk_counts_8m_grid"]["within_330m"]["samples"],
          100.0 * out["chunks"]["camera_chunk_counts_8m_grid"]["within_600m"]["positions_over_reported"] /
          out["chunks"]["camera_chunk_counts_8m_grid"]["within_600m"]["samples"])],
        "该统计被用于论证内容流式负载；真实的常驻上限由 Chebyshev ≤2（5×5=25 块）决定，不受影响，但报告数字应按全局采样更正。",
        "改为「8 m 全域采样：≤330 m 最多 14 块、≤600 m 最多 32 块；5×5 激活上限 25 块不变」。")
    add("F07", "medium", "外环 5 地标「净空 59–107 m」忽略了以地标为端点的 D 级支路（最近中心线距离实际为 0）",
        ["docs/GDD/06-world-map.md:250-278 (§4.1 表 最近路中心线距离 120/90/125/80/125)",
         "worldPlan.draft.js TRAILS: to = 地标坐标；roadField(L16..L20)=%s" %
         [(x["id"], x["roadField"]["cls"], x["roadField"]["d"]) for x in out["landmarks"]["rows"][15:]],
         "golden.landmarks.rows[15:].audit_clearance.clearance_if_trail_counted_m = %s" %
         [x["audit_clearance"]["clearance_if_trail_counted_m"] for x in out["landmarks"]["rows"][15:]]],
        "表里的「最近路中心线距离」不是 roadField 的最近路；D 支路终点就在地标（d=0），净空为 −11.5..−13.5（接入支路是死路，可接受但口径需写明）。",\
        "裁决：净空定义改为「到非接入 through-road（C3）的距离」；D 支路在地标 pad 边缘截断或在数据里标 terminal=true；更新 §4.1 表脚注与 §8.4 探针。")
    add("F08", "low", "m12 小数字/行号偏差（COLS 548→549、height.js:753-755→755-756、锚点面积 0.179 vs 0.181）",
        ["src/world/rim_veil.js:45: ceil(2π·240/2.75)=%d（m12 写 548）" % out["gates"]["rim_veil"]["old_face_cols_actual"],
         "src/world/height.js:755-756 SURFACE_GRIP/DRAG（m12 写 753-755）",
         "m5 docs/GDD/13-content-volume.md:28 用 0.181 km²/204 密度；m12 §1.3 用 0.179 km²（37/0.179=206.7）",
         "旧核 246 m 圆盘 vs RIM.face 240（可驾驶半径 238.4）；m12 表 4.083 用 face 1140，而可驾驶面积按 skin 1138.4=%.4f km²（−0.28%%）" % out["areas"]["analytic_skin_radius_km2"],
         "§3.2 建成区路网密度写 17.6 km/km²；复算 %.2f / %.4f = %.2f km/km²（全域 %.2f ✓）" % (
             out["roads"]["total_km"], out["roads"]["built_area_km2"],
             out["roads"]["density_built_km_per_km2"], out["roads"]["density_km_per_km2"])],
        "均为口径/笔误级，不改变设计结论。",
        "统一口径：世界面积主口径=「face 圆盘 πR²」（与 m5 的 0.181 km² 一致）；skin 面积作脚注；修正 COLS 与行号。")
    add("F09", "medium", "m12 锚点容量 118–130 与 m5 的 131 锚点/44 km⁻² M 档冲突（4.083 km² 密度仅 29–32）",
        ["docs/GDD/13-content-volume.md:18,28,267-275 (M 档 3 km²→131 锚点/44 km⁻²；5 km²→26)",
         "docs/GDD/13-content-volume.md:514 (若 4 km² 需 175 锚点或接受 33 km⁻²)",
         "docs/GDD/06-world-map.md:74-76 (m12: 118–130 锚点、29–32 km⁻²「落在 m5 的 M–H 档区间」)",
         "golden.anchors: cap=%s, density=%s, gap_to_131=%s, required_at_4.083=%s" %
         (out["anchors"]["m12_capacity_total"], out["anchors"]["m12_capacity_density"],
          out["anchors"]["m12_capacity_gap_to_131"], out["anchors"]["m5_required_anchors_at_m12_area"])],
        "m5 没有「M–H 档」这个正式档位：M=3 km²/44 km⁻²，H=5 km²/26 km⁻²；4.083 km² 要保 M 密度需 %.0f 锚点（m12 规划上限 130，差 %d）。「150 合同」是 12 族×≥15 变体=≥180 能力的规则单数（150 单/12 族=12.5 单/族），不是 150 个点位。" %
        (out["anchors"]["m5_required_anchors_at_m12_area"], out["anchors"]["m12_capacity_gap_to_131"][0]),
        "若 4.083 km² 落地而锚点只有 118–130，实际密度≈M 的 66–73%；内容时长/体量承诺需同步下调（或补锚点到 175）。",
        "裁决：G1 前把「4.083 km²」与「131 锚点」解耦：4.083 盘按 175 锚点排内容预算，或按 m16 P2AA 1.5 km² 配 66 锚点（m5 回落 2 km²=66/km²）；删除「M–H 档」表述；报告写清 150=合同规则单数。")
    add("F10", "low", "G0-a 旧核出生点用 (−30,−30) 代理 vs 真实 START (−22,−33.6)：N 路线 577.1 → 588.7 m（+2.0%，仍在 ±3% 门内）",
        ["src/config.js:73 START pos [-22,-33.6,0.6]",
         "docs/GDD/06-world-map.md:221-236 (§3.4 表: 旧核出生点 (−30,−30) → N 577 m/34.0 s)",
         "golden.travel.spawn_proxy: extra=%.1f m, N=%.1f m, time=%.1f s" %
         (out["travel"]["spawn_proxy"]["off_road_extra_m"], out["travel"]["spawn_proxy"]["N_true_spawn_m"],
          out["travel"]["spawn_proxy"]["N_true_spawn_time_s"])],
        "报告把出生点写成 (−30,−30) 是格点角；真实出生点在 z=−30 街南 3.6 m、x=−22，到角点约 11.6 m。G0-a 门 ±3%（≤594.3 m）仍通过。",
        "W-06 的 roadNav 从真实 START 起算；表脚注注明「格点角代理，+11.6 m 到真实出生点」。")
    add("F11", "low", "冰块线路直走会穿过中央广场 r=22（行人区）；直线 334.6 m 不是可驾驶最短路径",
        ["docs/GDD/16-slice-15min.md:103-122 (§2.1 坐标表/关键距离), :134 (B4 冰芯四站 210 s)",
         "golden.slice_g0a.ice_run_legs_vs_hub_plaza = %s" % out["slice_g0a"]["ice_run_legs_vs_hub_plaza"],
         "golden.slice_g0a.ice_run_road_route: 沿 4 街绕行总长 %.1f m（vs 直线 334.6 m，+%.0f%%）" %
         (out["slice_g0a"]["ice_run_road_route"]["ice_run_road_total_m"],
          100.0 * (out["slice_g0a"]["ice_run_road_route"]["ice_run_road_total_m"] / 334.6 - 1.0))],
        "科研区 (4,70)→物流港 A (16,−34) 直线在 (11.9,1.4) 距广场中心 12.0 m，穿过中央广场 r=22（hub pad (−6.77,9.98) 也在广场内）；沿 4 街绕行约 +%.0f%% 路程。" % (100.0 * (out["slice_g0a"]["ice_run_road_route"]["ice_run_road_total_m"] / 334.6 - 1.0)),
        "切片 beat 的 210 s 限时按直线 334.6 m 设计（160 s 余量 50 s）；建议 W-06 roadNav 用道路图路径（≈%.0f m 总长）复核 6:15 送达节奏（10 m/s 下 ≈%.0f s 驾驶，仍有余量），或在 beat sheet 注明「允许穿广场」但广场内设施/碰撞需实测。" %
        (out["slice_g0a"]["ice_run_road_route"]["ice_run_road_total_m"],
         out["slice_g0a"]["ice_run_road_route"]["ice_run_road_total_m"] / 10.0))
    add("F12", "low", "hub 数据 foot 44×28=1232 m² vs interior_m2 536：不是同一量（需在字段名上消歧）",
        ["docs/GDD/06-world-map.md:133 (footprint 1,232 m²)",
         "docs/GDD/06-world-map.md:143-152 (interior 536 m² = 主厅 336 + 侧厅 120 + 门厅 80)",
         "worldPlan.draft.js HUBS: foot:[44,28], interior_m2:536"],
        "44×28=%.0f；536=336+120+80 自查 %s；内切半径 %.2f < pad 46 %s" %
        (out["hubs"]["hubs"][0]["foot_m2"], out["hubs"]["hubs"][0]["interior_sum"] == 536,
         out["hubs"]["hubs"][0]["footprint_half_diag"], out["hubs"]["foot_diag_lt_pad"]),
        "数据层两个面积字段并存易被误读为矛盾；实际是 footprint vs 逻辑内景面积。",
        "改名为 footprint_m2=1232 与 interior_logic_m2=536；报告 §2.3/§2.4 已写清，无需改设计。")
    add("F13", "low", "m12 语义细节：hub reactor 坐标与 GDD 表/推导有四舍五入差 0.1 m；L17/L18 最近邻差 0.1 m",
        ["worldPlan.draft.js PETALS.reactor SE=[595.1,472.6] vs 158·polar 推导 595.16；NW=[-595.1,-472.6] vs −595.16",
         "golden.landmarks.nearest_neighbour_deltas: %s" % out["landmarks"]["nearest_neighbour_deltas"]],
        "均为 0.1 m 级舍入；reactor r_local=158、离瓣环 28 m（净空 23 m）6 座一致。",
        "统一保留 1 位小数即可，不影响验收。")
    add("F14", "high", "m12 §3.4 行驶时间表被 final_metrics.py 的 C1 连接点遗漏高估：4 个 E/W 连接角未接入环线",
        ["docs/GDD-refs/m12/final_metrics.py:50-54 (c1_angles 只 add atan2(sy*INTERCHANGE, s*30) 的 4 个纵向角；漏掉 atan2(s*30, sy*INTERCHANGE) 的 4 个横向角)",
         "docs/GDD-refs/m12/worldPlan.draft.js:101-105 (road inventory 有 8 条连接道，含 connE 4 条)",
         "在 final_metrics.py 图上 C1@9.87 / 170.13 / 189.87 / 350.13 的度数=1（只连 grid 节点），不走环线",
         "独立全 8 连接图复算：core→hub NE %.1f/%.1fs（报 975/54.3）、SE %.1f/%.1fs（报 1035/58.1）、SW %.1f/%.1fs（报 991/58.1）、NW %.1f/%.1fs（报 975/54.3）；core→C3 E %.1f/%.1fs（报 1218/63.2）、W %.1f/%.1fs（报 1158/59.5）" % (
             out["travel"]["core_to_hub"]["NE"]["dist_m"], out["travel"]["core_to_hub"]["NE"]["time_s"],
             out["travel"]["core_to_hub"]["SE"]["dist_m"], out["travel"]["core_to_hub"]["SE"]["time_s"],
             out["travel"]["core_to_hub"]["SW"]["dist_m"], out["travel"]["core_to_hub"]["SW"]["time_s"],
             out["travel"]["core_to_hub"]["NW"]["dist_m"], out["travel"]["core_to_hub"]["NW"]["time_s"],
             out["travel"]["core_to_c3"]["E"]["dist_m"], out["travel"]["core_to_c3"]["E"]["time_s"],
             out["travel"]["core_to_c3"]["W"]["dist_m"], out["travel"]["core_to_c3"]["W"]["time_s"])],
        "§3.4 表 6 个条目高估 139–215 m / 5.3–13.4 s；hub↔hub 的 NE↔SW、SE↔NW 也高估 9.9 m。真实最短路线比旧表短 NE 16.6%、SE 23.8%、NW 25.6%、SW 27.7%，超 G1「6 条 hub 时间与 §3.4 表偏差 ≤15%」——不修表 G1 会误判失败。",
        "以 golden.travel 为准重发 §3.4 表（N/S 和 N↔NE 等多数条目不变）；修复 final_metrics.py 的 c1_angles（补 4 个横向连接角）并把 travel 表纳入 world-plan-probe 断言。")
    add("F15", "low", "导航栅格若直改 WORLD.face：实际 len=2287²=5,230,369，不是 m12 §7.6 的 2303²=5,303,809；内存 62.8 MB 仍不可接受",
        ["src/ui/guidance.js:8 `const mid=Math.ceil(RIM.face)+3, N=2*mid+1, len=N*N;`",
         "old: mid=243, N=487, len=237,169 (=m12) → 3 数组 12 B/格 = %.2f MB" % (out["nav"]["guidance"]["bytes_old_3arrays"] / 1e6),
         "if RIM.face→WORLD.face=1140: mid=1143, N=2287, len=5,230,369 → %.1f MB（m12 写 2303²=5,303,809 / ~64 MB，对应 mid=1151）" % (out["nav"]["guidance"]["bytes_if_world_face"] / 1e6),
         "radar: RADAR_R=70 → plate 覆盖 ±70 m，rover 离原点 >140 m 后整张出画（m12 §7.6 一致）"],
        "结论「必须换道路图」不变；只是 m12 的 2303²/64 MB 数字应为 2287²/5.23M 格/62.8 MB。",
        "改 §7.6 数字；roadNav 节点 ~1,100/边 ~2,200 的方案不变（routed Dijkstra <2 ms）。")
    add("F16", "low", "m12 对 m5 锚点密度的两个数字口径：4 km² 需 131×4/3=175（m5）vs 按 4.083 km² 为 178；旧核 0.179 vs 0.181 km²",
        ["docs/GDD/13-content-volume.md:514 (131×4/3=175)",
         "golden.anchors.m5_line514_formula_4km2=%.1f, m5_required_anchors_at_m12_area=%.1f" %
         (out["anchors"]["m5_line514_formula_4km2"], out["anchors"]["m5_required_anchors_at_m12_area"]),
         "m5 用 face 半径 240 → 0.181 km²/204 密度；m12 §1.3 用 skin 238.4 → 0.179 km²",
         "golden.areas: face 4.0828 / skin 4.0714 km²（差 0.28%%）"],
        "两套半径口径混用；锚点密度差 2–3%。",
        "统一主口径 face πR²；在报告里标注 skin 面积脚注；锚点需求按面积线性算（4.083→178）。")
    return dict(items=f)


# ---------------------------------------------------------------------------
# 16. Summary / assertions
# ---------------------------------------------------------------------------
def build_assertions(out):
    a = {}

    def chk(name, cond, detail=None):
        a[name] = dict(pass_=bool(cond), detail=detail if detail is not None else "")

    ar = out["areas"]
    chk("area_face_analytic_4p083", abs(ar["analytic_face_km2"] - 4.082814) < 1e-3, ar["analytic_face_km2"])
    chk("grid4m_total_4p083", abs(out["areas"]["grid4m"]["world_km2"] - 4.083328) < 1e-3, out["areas"]["grid4m"]["world_km2"])
    chk("core_0p212", abs(ar["composition_analytic"]["core_r260_km2"] - 0.212372) < 1e-3)
    chk("petals_0p912", abs(ar["composition_analytic"]["six_petals_km2"] - 0.912317) < 1e-3)
    chk("wild_2p959", abs(ar["composition_analytic"]["wild_km2"] - 2.958311) < 1e-3,
        ar["composition_analytic"]["wild_km2"])
    rb = out["roads"]
    chk("roads_total_21p12km", abs(rb["total_km"] - 21.12) < 0.02, rb["total_km"])
    chk("roads_A_10p92", abs(rb["length_km"]["A"] - 10.92) < 0.01)
    chk("roads_B_4p08", abs(rb["length_km"]["B"] - 4.08) < 0.01)
    chk("roads_C_5p59", abs(rb["length_km"]["C"] - 5.59) < 0.01)
    chk("roads_D_0p54", abs(rb["length_km"]["D"] - 0.54) < 0.01)
    chk("paved_A_196550", abs(rb["paved_area_m2"]["A"] - 196550) < 30, rb["paved_area_m2"]["A"])
    chk("paved_B_48944", abs(rb["paved_area_m2"]["B"] - 48944) < 30, rb["paved_area_m2"]["B"])
    chk("paved_C_44694", abs(rb["paved_area_m2"]["C"] - 44694) < 30, rb["paved_area_m2"]["C"])
    chk("paved_D_3240", abs(rb["paved_area_m2"]["D"] - 3240) < 5, rb["paved_area_m2"]["D"])
    chk("roads_57_segs_6_loops_3_rings", rb["seg_count_excl_rings_loops"] == 57 and rb["items_total"] == 66)
    fg = out["fog"]["cases"]
    chk("fog_d50_815", abs(fg["3a_day"]["d50_m"] - 815.4) < 0.5, fg["3a_day"]["d50_m"])
    chk("fog_d50_old_146", abs(fg["old_day"]["d50_m"] - 145.9) < 0.5)
    chk("fog_d50_storm_26", abs(fg["storm"]["d50_m"] - 25.9) < 0.5)
    chk("fog_t500_3a_0p65", abs(fg["3a_day"]["t500"] - 0.654) < 0.005)
    chk("fog_t1100_3a_0p39", abs(fg["3a_day"]["t1100"] - 0.393) < 0.005)
    ch = out["chunks"]
    chk("chunks_77", ch["count"] == 77, ch["excluded"])
    chk("chunks_core_9", ch["core_count"] == 9)
    chk("chunks_n_slice_6_0p39km2", len(ch["n_slice_chunks"]) == 6 and abs(ch["n_slice_area_km2"] - 0.3932) < 1e-3)
    g = out["gates"]
    chk("rim_discs_284", g["rim_discs"] == 284)
    chk("rim_removed_44_remain_240", g["removed_total"] == 44 and g["remaining"] == 240)
    chk("gate_half_deg_6p54", abs(g["gate_half_deg"] - 6.5356) < 0.01)
    chk("rim_sealed_before_gates", g["sealed_before_gates"])
    chk("gate_opening_57p4", all(abs(v["opening_m"] - 57.3) < 0.2 for v in g["per_gate"].values()),
        g["per_gate"]["-90"]["opening_m"])
    chk("rim_veil_old_cols_549", g["rim_veil"]["old_face_cols_actual"] == 549)
    chk("rim_veil_new_cols_2605", g["rim_veil"]["new_face_cols"] == 2605)
    tr = out["travel"]
    chk("travel_core_N_577", abs(tr["core_to_hub"]["N"]["dist_m"] - 577) < 1.5, tr["core_to_hub"]["N"])
    # corrected (all 8 connectors attached to C1; see finding F14)
    corr_core = {"N": (577.1, 34.0), "NE": (836.1, 49.0), "SE": (836.1, 49.0),
                 "S": (637.1, 37.8), "SW": (776.1, 45.3), "NW": (776.1, 45.3)}
    chk("travel_core_corrected_values", all(
        abs(tr["core_to_hub"][k]["dist_m"] - v[0]) <= 0.6 and
        abs(tr["core_to_hub"][k]["time_s"] - v[1]) <= 0.15 for k, v in corr_core.items()),
        {k: (tr["core_to_hub"][k]["dist_m"], tr["core_to_hub"][k]["time_s"]) for k in corr_core})
    exp_delta = {"NE": -138.9, "NW": -198.9, "SE": -198.9, "SW": -214.9}
    chk("travel_report_discrepancy_matches", all(
        abs(tr["core_to_hub"][k]["delta_m"] - v) <= 0.6 for k, v in exp_delta.items()),
        {k: tr["core_to_hub"][k]["delta_m"] for k in exp_delta})
    chk("travel_hubpairs_match_report_except_2",
        all(abs(v["delta_m"]) <= 0.5 for k, v in tr["hub_pairs"].items()
            if k not in ("NE<->SW", "SE<->NW")) and
        all(abs(tr["hub_pairs"][k]["delta_m"] + 9.9) <= 0.6 for k in ("NE<->SW", "SE<->NW")),
        {k: v["delta_m"] for k, v in tr["hub_pairs"].items() if abs(v["delta_m"]) > 0.5})
    corr_c3 = {"N": (1091.5, 75.1), "E": (1003.1, 49.8), "S": (1151.5, 78.8), "W": (943.1, 46.1)}
    chk("travel_c3_corrected_values", all(
        abs(tr["core_to_c3"][k]["dist_m"] - v[0]) <= 0.6 and
        abs(tr["core_to_c3"][k]["time_s"] - v[1]) <= 0.15 for k, v in corr_c3.items()),
        {k: (tr["core_to_c3"][k]["dist_m"], tr["core_to_c3"][k]["time_s"]) for k in corr_c3})
    chk("travel_ring_laps_match", all(
        abs(tr["ring_laps"][k]["time_s"] - tr["ring_laps"][k]["reported_s"]) <= 0.1
        for k in ("C1", "C2", "C3")))
    lm = out["landmarks"]
    chk("landmarks_20", len(lm["rows"]) == 20)
    chk("landmarks_reported_clearance_arith_ok", all(
        (row["id"] in ("L01", "L02", "L03") or
         abs(row["reported_d"] - row["reported_hw_sh"] - row["collider_r"] - row["reported_clearance"]) < 0.15)
        for row in lm["rows"]),
        {row["id"]: row["reported_clearance"] for row in lm["rows"]})
    chk("c3_sample_max_364_min_80", abs(lm["c3_30deg_max"] - 364.3) < 0.5 and abs(lm["c3_30deg_min"] - 80.0) < 0.5)
    chk("hubs_6_interior_536", len(out["hubs"]["hubs"]) == 6 and
        all(h["interior_m2"] == 536 and h["interior_sum"] == 536 for h in out["hubs"]["hubs"]))
    chk("hubs_entry_r_local_46", all(abs(h["entry_r_local"] - 46.0) < 0.2 for h in out["hubs"]["hubs"]))
    chk("reactors_6_r158_off_road", all(abs(h["reactor_r_local"] - 158.0) < 0.2 and
                                        h["reactor_roadField"]["d"] > 5.0
                                        for h in out["hubs"]["hubs"]),
        {h["id"]: h["reactor_roadField"] for h in out["hubs"]["hubs"]})
    an = out["anchors"]
    chk("anchors_131_sum", an["m5_anchor_total"] == 131)
    chk("anchors_m12_capacity_118_130", an["m12_capacity_total"] == [118, 130])
    chk("contracts_150_12x15", an["contracts"]["orders"] == 150 and an["contracts"]["capacity"] == 180)
    sc = out["scale_2aa"]
    chk("scale_980_area_3p017", abs(sc["scaled"]["area_km2"] - 3.0172) < 1e-3)
    chk("scale_c2_cuts_petals", sc["scaled"]["C2_CUTS_PETALS"] is True)
    chk("scale_outer_landmarks_outside", sc["scaled"]["all_outer_landmarks_outside"] is True)
    chk("p2aa_face_for_1p5km2", abs(sc["p2aa"]["face_for_disc_km2_1p5"] - 690.99) < 0.1)
    sg = out["slice_g0a"]
    chk("slice_source_pins_all_pass", sg["all_source_pins_pass"], sg["source_pins"])
    chk("slice_pads_match_m1", sg["pads_match_m1"])
    chk("slice_distances_match_m1", all(abs(v["delta"]) <= 0.06 for v in sg["distances"].values()),
        {k: v["delta"] for k, v in sg["distances"].items() if abs(v["delta"]) > 0.06})
    chk("slice_ice_run_334p6", abs(sg["ice_run_straight_total_m"] - 334.6) < 0.15, sg["ice_run_straight_total_m"])
    chk("slice_four_blocks_pads_inside", all(b["pad_in_block"] and b["pad_inside_zone"] for b in sg["blocks"].values()))
    chk("slice_rim_clear", sg["rim_check"]["clear_of_rim"])
    chk("slice_n_new_roads_1286", abs(sg["g0a_n_slice"]["new_roads_m"] - 1286.0) < 1.0,
        sg["g0a_n_slice"]["new_roads_m"])
    sa = out["source_audit"]
    chk("source_claims_all_ok", sa["summary"]["missing"] == 0 and sa["summary"]["line_mismatch"] == 0,
        sa["mismatches"])
    nv = out["nav"]
    chk("nav_guidance_old_237169", nv["guidance"]["len_old"] == 237169)
    chk("nav_guidance_world_2287sq", nv["guidance"]["mid_if_world_face"] == 1143 and
        nv["guidance"]["N_if_world_face"] == 2287 and nv["guidance"]["len_if_world_face"] == 5230369,
        nv["guidance"])
    chk("nav_radar_blank_140", nv["radar"]["plate_extent_m"] == 140.0)
    chk("disc_radius_3km2_977", abs(nv["disc_radii_for_area"]["3km2_radius_m"] - 977.2) < 0.1)
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "golden.json"))
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    out = {"schema": "rsb.audit.b7.world.v1",
           "repo": str(repo.name),
           "inputs": {}}
    # file hashes
    files = ["src/config.js", "src/world/plan.js", "src/world/frontierPlan.js",
             "src/world/outerTerrain.js", "src/world/props.js", "src/world/height.js",
             "src/world/terrain.js", "src/vehicle/physics.js", "src/world/environment.js",
             "src/world/storm.js", "src/world/rim_veil.js", "src/expedition.js",
             "docs/GDD/06-world-map.md", "docs/GDD/13-content-volume.md",
             "docs/GDD/15-risk-gates-redteam.md", "docs/GDD/16-slice-15min.md",
             "docs/GDD/README.md", "docs/GDD-refs/m12/worldPlan.draft.js",
             "docs/GDD-refs/m12/report.md", "docs/GDD-refs/m12/final_metrics.py",
             "docs/GDD-refs/m16/RISK-REGISTER-3A.md", "docs/GDD-refs/m16/README.md",
             "docs/GDD-refs/m1/draft-firstNightData.js", "docs/GDD-refs/m1/verify_output.txt"]
    for f in files:
        p = repo / f
        if p.exists():
            out["inputs"][f] = hashlib.sha256(p.read_bytes()).hexdigest()
    area_block(out)
    out["roads"] = {}
    road_block(out["roads"])
    out["travel"] = {}
    travel_block(out["travel"])
    out["fog"] = {}
    fog_block(out["fog"])
    out["chunks"] = {}
    chunks_block(out["chunks"])
    out["gates"] = {}
    gates_block(out["gates"])
    out["landmarks"] = {}
    landmarks_block(out["landmarks"])
    out["hubs"] = {}
    hubs_block(out["hubs"])
    out["anchors"] = {}
    anchors_block(out["anchors"])
    out["scale_2aa"] = {}
    scale_block(out["scale_2aa"])
    out["nav"] = {}
    nav_block(out["nav"])
    out["slice_g0a"] = {}
    slice_g0a_block(repo, out["slice_g0a"])
    out["source_audit"] = {}
    source_audit(repo, out["source_audit"])
    out["findings"] = findings_block(out)
    out["assertions"] = build_assertions(out)
    npass = sum(1 for v in out["assertions"].values() if v["pass_"])
    out["summary"] = {
        "assertions_total": len(out["assertions"]),
        "assertions_pass": npass,
        "assertions_fail": [k for k, v in out["assertions"].items() if not v["pass_"]],
        "findings_total": len(out["findings"]["items"]),
        "findings_by_severity": {
            s: sum(1 for f in out["findings"]["items"] if f["severity"] == s)
            for s in ("high", "medium", "low")},
    }
    p = Path(args.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
    print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
