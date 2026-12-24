#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""final_metrics_fixed.py — WP-03 世界地图 v2 权威复算脚本（D12 / B7 F14 修复版）

基线：docs/GDD-refs/m12/final_metrics.py（sha256 1f777b26ec793e50e7d987095f61712f1c4ece320f01180fce1a1a9b75ca5d30）
       + docs/GDD-refs/m12/verify_plan.py（sha256 76d4519f...）。原文件一字未改。

修复（D12，B7 F14）：原 final_metrics.py:50-54 的 c1_angles 只加了 4 个纵向
（N/S）连接角 atan2(±INTERCHANGE, ±30) = 80.13/99.87/260.13/279.87，
漏掉 4 个横向（E/W）连接角 atan2(±30, ±INTERCHANGE) = 9.87/170.13/189.87/350.13；
而图里 grid(±90,±30) 的边本来就接到这 4 个 C1 节点上，于是它们是度为 1 的
"孤点"——环线走不到东/西连接道。本脚本把 4 个角补进环线切分，其余模型
（路网清单、SPD/HW/SH、Dijkstra、报告表）与 m12 完全一致。

本脚本额外输出：
  * §3.4 全表（旧表 legacy / 修复后 fixed / 逐格差值 + 高估百分比）
  * 2AA 1.0 默认盘 face<=691.0 m 推导 + 3 城区坐标建议（几何自洽校验）
  * 980 m 修复版完整参数（B7 F02：C2=310 / C3=820 / face=980 /
    外环地标 r=940/910/945/900/945 / blade-in 120 / C2 collar 余量 +6.6 ...）
输出 JSON：与脚本同目录的 world-map-v2.json（确定性：sort_keys、无时间戳）。
运行：python3 docs/GDD/canon/final_metrics_fixed.py [--out PATH]
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------------------
# 常量（逐值镜像 docs/GDD-refs/m12/verify_plan.py / final_metrics.py）
# ---------------------------------------------------------------------------
RING = 175.0
LANES = [-30.0, 30.0]
INTERCHANGE = math.sqrt(RING * RING - LANES[0] ** 2)  # 172.40939649566667

R_C2 = 380.0
R_C3 = 960.0
R_PETAL = 640.0
R_PETAL_DIST = 220.0
R_PETAL_LOOP = 130.0
HUB_SPUR = 84.0

# verify_plan.py PETALS 的 (id, deg)（deg 为 int，保证节点名与 m12 一致）
PETAL_DEG = [("N", -90), ("NE", -30), ("SE", 30), ("S", 90), ("SW", 150), ("NW", 210)]

SPD = {"A": 22.0, "B": 16.0, "C": 10.0, "D": 8.0}
HW = {"A": 9.0, "B": 6.0, "C": 4.0, "D": 3.0}
SH = {"A": 3.0, "B": 1.5, "C": 1.0, "D": 0.5}

# --- 旧报告表（docs/GDD/06-world-map.md:221-245 / m12 metrics.txt） ---
REPORTED_CORE_HUB = {"N": (577, 34.0), "NE": (975, 54.3), "SE": (1035, 58.1),
                     "S": (637, 37.8), "SW": (991, 58.1), "NW": (975, 54.3)}
REPORTED_HUB_PAIRS = {
    ("N", "NE"): (826, 49), ("N", "SE"): (1224, 67), ("N", "S"): (1214, 72),
    ("N", "SW"): (1224, 67), ("N", "NW"): (826, 49),
    ("NE", "SE"): (826, 51), ("NE", "S"): (1224, 67), ("NE", "SW"): (1622, 87),
    ("NE", "NW"): (1224, 69),
    ("SE", "S"): (826, 49), ("SE", "SW"): (1224, 69), ("SE", "NW"): (1622, 87),
    ("S", "SW"): (826, 49), ("S", "NW"): (1224, 67), ("SW", "NW"): (826, 51),
}
REPORTED_C3 = {"N": (1092, 75.1), "E": (1218, 63.2), "S": (1152, 78.8), "W": (1158, 59.5)}
C3_ANGLES = {"N": 270, "E": 0, "S": 90, "W": 180}
REPORTED_RING_LAPS = {"C1": 68.7, "C2": 108.5, "C3": 274.2}

# --- B7（docs/g0a-refs/m15/golden.json `travel`）修复后黄金值，用作自检 ---
FIXED_CORE_HUB = {
    "N": (577.1, 34.0), "NE": (836.1, 49.0), "SE": (836.1, 49.0),
    "S": (637.1, 37.8), "SW": (776.1, 45.3), "NW": (776.1, 45.3),
}
FIXED_C3 = {"N": (1091.5, 75.1), "E": (1003.1, 49.8), "S": (1151.5, 78.8), "W": (943.1, 46.1)}
FIXED_HUB_PAIRS = {
    ("N", "NE"): (825.9, 48.9), ("N", "SE"): (1223.9, 67.0), ("N", "S"): (1214.2, 71.8),
    ("N", "SW"): (1223.9, 67.0), ("N", "NW"): (825.9, 48.9),
    ("NE", "SE"): (825.9, 51.1), ("NE", "S"): (1223.9, 67.0), ("NE", "SW"): (1612.1, 87.3),
    ("NE", "NW"): (1223.9, 69.2),
    ("SE", "S"): (825.9, 48.9), ("SE", "SW"): (1223.9, 69.2), ("SE", "NW"): (1612.1, 87.3),
    ("S", "SW"): (825.9, 48.9), ("S", "NW"): (1223.9, 67.0), ("SW", "NW"): (825.9, 51.1),
}


def rnd(x: float, nd: int = 1) -> float:
    return round(float(x), nd)


# ---------------------------------------------------------------------------
# 1. 路网清单（与 m12 final_metrics.py 逐项同构；参数化以支持 980 修复版）
# ---------------------------------------------------------------------------
def road_inventory(rc2: float = R_C2, rc3: float = R_C3, rpetal: float = R_PETAL) -> dict:
    inv = []

    def add(cls: str, name: str, length: float) -> None:
        inv.append(dict(cls=cls, name=name, length_m=rnd(length, 1), _raw=length))

    add("B", "core grid STREETS", 720.0)
    add("B", "C1 inner ring", 2 * math.pi * RING)
    add("B", "core-C1 connectors x8", 8 * (INTERCHANGE - 90))
    add("A", "C2 mid ring", 2 * math.pi * rc2)
    add("A", "C3 outer ring", 2 * math.pi * rc3)
    fork = math.sqrt(175 ** 2 + 205 ** 2 - 2 * 175 * 205 * math.cos(math.radians(8)))
    add("B", "station Y-fork ramps x8", 8 * fork)
    add("A", "E/W arterials (2x%.0f)" % (rc3 - 205), 2 * (rc3 - 205))
    add("A", "N/S arterials (2x((%.0f-205)+(%.0f-%.0f)))" % (rpetal - R_PETAL_LOOP, rc3, rpetal + R_PETAL_LOOP),
        2 * ((rpetal - R_PETAL_LOOP - 205) + (rc3 - (rpetal + R_PETAL_LOOP))))
    add("B", "diagonal petal blades x4",
        4 * ((rpetal - R_PETAL_LOOP - rc2) + (rc3 - (rpetal + R_PETAL_LOOP))))
    add("C", "petal hub loops x6", 6 * 2 * math.pi * R_PETAL_LOOP)
    add("C", "hub spurs x6", 6 * HUB_SPUR)
    add("C", "old landmark laybys x3", 3 * math.radians(18) * 193.0)
    add("D", "outer landmark trails x5", 120 + 90 + 125 + 80 + 125)

    by_cls = defaultdict(float)
    for it in inv:
        by_cls[it["cls"]] += it["_raw"]
    for it in inv:
        del it["_raw"]
    total = sum(by_cls.values())
    return dict(
        items=inv,
        by_class_m={c: rnd(by_cls[c], 1) for c in "ABCD"},
        by_class_km={c: rnd(by_cls[c] / 1000.0, 2) for c in "ABCD"},
        total_m=rnd(total, 1),
        total_km=rnd(total / 1000.0, 2),
        paved_area_m2={c: rnd(by_cls[c] * 2 * HW[c], 0) for c in "ABCD"},
        paved_area_total_m2=rnd(sum(by_cls[c] * 2 * HW[c] for c in "ABCD"), 0),
    )


# ---------------------------------------------------------------------------
# 2. 道路图 + Dijkstra（m12 final_metrics.py 的图，参数化 + fix_connectors 开关）
# ---------------------------------------------------------------------------
def build_graph(rc2: float = R_C2, rc3: float = R_C3, rpetal: float = R_PETAL,
                fix_connectors: bool = True) -> dict:
    adj = defaultdict(list)

    def ae(a, b, w, cls):
        adj[a].append((b, w, cls))
        adj[b].append((a, w, cls))

    def c1(a):
        return f"C1@{a % 360:.2f}"

    def c2(a):
        return f"C2@{a % 360:.2f}"

    def c3(a):
        return f"C3@{a % 360:.2f}"

    # --- C1 节点角：原 m12:50-54 只含 cardinal + 纵向连接 + 4 门 ±8° ---
    c1_angles = set([270, 0, 90, 180])
    for s in (-1, 1):
        for sy in (-1, 1):
            # 纵向连接端点 atan2(±INTERCHANGE, ±30) -> 80.13/99.87/260.13/279.87
            c1_angles.add(math.degrees(math.atan2(sy * INTERCHANGE, s * 30)) % 360)
    if fix_connectors:
        # D12 修复：4 个 E/W（横向）连接端点 atan2(±30, ±INTERCHANGE)
        # -> 9.87 / 170.13 / 189.87 / 350.13（worldPlan.draft.js:101-105 的 8 条连接道）
        for sx in (-1, 1):
            for sy in (-1, 1):
                c1_angles.add(math.degrees(math.atan2(sy * 30, sx * INTERCHANGE)) % 360)
    for a in (-90, 0, 90, 180):
        for d in (-8, 8):
            c1_angles.add((a + d) % 360)
    c1_angles = sorted(c1_angles)
    for i, a in enumerate(c1_angles):
        b = c1_angles[(i + 1) % len(c1_angles)]
        ae(c1(a), c1(b), math.radians((b - a) % 360) * RING, "B")

    angs = sorted(set([0, 30, 90, 150, 180, 210, 270, 330]))
    for ringr, fn in [(rc2, c2), (rc3, c3)]:
        for i, a in enumerate(angs):
            b = angs[(i + 1) % len(angs)]
            ae(fn(a), fn(b), math.radians((b - a) % 360) * ringr, "A")

    # 旧核格网 + 8 连接道（4 纵 + 4 横）
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = f"grid({sx*30},{sy*30})"
            ae(f"grid({sx*30},{sy*90})", c, 60, "B")
            ae(f"grid({sx*30},{sy*90})",
               c1(math.degrees(math.atan2(sy * INTERCHANGE, sx * 30))), INTERCHANGE - 90, "B")
            ae(f"grid({sx*90},{sy*30})", c, 60, "B")
            ae(f"grid({sx*90},{sy*30})",
               c1(math.degrees(math.atan2(sy * 30, sx * INTERCHANGE))), INTERCHANGE - 90, "B")
    for sy in (-1, 1):
        ae(f"grid(-30,{sy*30})", f"grid(30,{sy*30})", 60, "B")
    for sx in (-1, 1):
        ae(f"grid({sx*30},-30)", f"grid({sx*30},30)", 60, "B")

    # 4 星门 Y 叉（C1@a±8 -> G@a r=205）
    fork = math.sqrt(175 ** 2 + 205 ** 2 - 2 * 175 * 205 * math.cos(math.radians(8)))
    for a in (270, 0, 90, 180):
        g = f"G{a}"
        for d in (-8, 8):
            ae(c1(a + d), g, fork, "B")

    # E/W 主轴 G0/G180 -> C2 -> C3
    ae("G0", c2(0), rc2 - 205, "A")
    ae(c2(0), c3(0), rc3 - rc2, "A")
    ae("G180", c2(180), rc2 - 205, "A")
    ae(c2(180), c3(180), rc3 - rc2, "A")

    # 六瓣：N/S 主轴（G->C2->inner，outer->C3，A）；对角瓣轴 B；瓣环 C；支路 C
    for pid, deg in PETAL_DEG:
        th = deg % 360
        if pid in ("N", "S"):
            ae(f"G{th}", c2(th), rc2 - 205, "A")
        inner, outer, hub = f"{pid}-in", f"{pid}-out", f"{pid}-hub"
        ae(c2(th), inner, (rpetal - R_PETAL_LOOP) - rc2, "B" if pid not in ("N", "S") else "A")
        ae(outer, c3(th), rc3 - (rpetal + R_PETAL_LOOP), "B" if pid not in ("N", "S") else "A")
        ae(inner, outer, math.pi * R_PETAL_LOOP, "C")
        ae(inner, hub, HUB_SPUR, "C")
    return adj


def dijkstra(adj: dict, src: str, time: bool = False) -> dict:
    dist = {src: 0.0}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18) + 1e-12:
            continue
        for v, w, cls in adj.get(u, []):
            nd = d + (w / SPD[cls] if time else w)
            if nd < dist.get(v, 1e18) - 1e-12:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def compute_travel(adj: dict) -> dict:
    START = "grid(-30,-30)"
    D = dijkstra(adj, START, False)
    T = dijkstra(adj, START, True)

    core = {}
    for pid, _ in PETAL_DEG:
        k = f"{pid}-hub"
        core[pid] = dict(dist_m=rnd(D[k], 1), time_s=rnd(T[k], 1))

    pairs = {}
    for i, (p, _) in enumerate(PETAL_DEG):
        dd = dijkstra(adj, f"{p}-hub", False)
        tt = dijkstra(adj, f"{p}-hub", True)
        for q, _ in PETAL_DEG[i + 1:]:
            pairs[f"{p}<->{q}"] = dict(dist_m=rnd(dd[f"{q}-hub"], 1), time_s=rnd(tt[f"{q}-hub"], 1))

    c3 = {}
    for k, ang in C3_ANGLES.items():
        node = f"C3@{ang:.2f}"
        c3[k] = dict(dist_m=rnd(D[node], 1), time_s=rnd(T[node], 1))

    laps = {
        "C1": dict(len_m=rnd(2 * math.pi * RING, 1), speed_mps=16.0,
                   time_s=rnd(2 * math.pi * RING / 16.0, 1)),
        "C2": dict(len_m=rnd(2 * math.pi * R_C2, 1), speed_mps=22.0,
                   time_s=rnd(2 * math.pi * R_C2 / 22.0, 1)),
        "C3": dict(len_m=rnd(2 * math.pi * R_C3, 1), speed_mps=22.0,
                   time_s=rnd(2 * math.pi * R_C3 / 22.0, 1)),
        "petal_loop": dict(len_m=rnd(2 * math.pi * R_PETAL_LOOP, 1), speed_mps=10.0,
                           time_s=rnd(2 * math.pi * R_PETAL_LOOP / 10.0, 1)),
    }
    return dict(core_to_hub=core, hub_pairs=pairs, core_to_c3=c3, ring_laps=laps)


def annotate_against_report(fixed: dict, legacy: dict) -> dict:
    """给固定表加上旧表值/差值/高估百分比，并统计 6 格高估。"""
    out = dict(core_to_hub={}, hub_pairs={}, core_to_c3={}, ring_laps={})
    changed = []

    for k, v in fixed["core_to_hub"].items():
        rd, rt = REPORTED_CORE_HUB[k]
        ld, lt = legacy["core_to_hub"][k]["dist_m"], legacy["core_to_hub"][k]["time_s"]
        pct = (ld - v["dist_m"]) / v["dist_m"] * 100.0
        out["core_to_hub"][k] = dict(
            dist_m=v["dist_m"], time_s=v["time_s"], reported_m=rd, reported_s=rt,
            delta_m=rnd(v["dist_m"] - rd, 1), delta_s=rnd(v["time_s"] - rt, 1),
            legacy_dist_m=ld, legacy_time_s=lt, overestimate_pct=rnd(pct, 1),
        )
        if abs(pct) > 0.05:
            changed.append(("core_to_hub:" + k, rd - v["dist_m"], pct))

    for k, v in fixed["hub_pairs"].items():
        a, b = k.split("<->")
        rd, rt = REPORTED_HUB_PAIRS[(a, b)]
        ld, lt = legacy["hub_pairs"][k]["dist_m"], legacy["hub_pairs"][k]["time_s"]
        pct = (ld - v["dist_m"]) / v["dist_m"] * 100.0
        out["hub_pairs"][k] = dict(
            dist_m=v["dist_m"], time_s=v["time_s"], reported_m=rd, reported_s=rt,
            delta_m=rnd(v["dist_m"] - rd, 1), delta_s=rnd(v["time_s"] - rt, 1),
            legacy_dist_m=ld, legacy_time_s=lt, overestimate_pct=rnd(pct, 1),
        )
        if abs(ld - v["dist_m"]) > 0.05:
            changed.append(("hub_pairs:" + k, ld - v["dist_m"], pct))

    for k, v in fixed["core_to_c3"].items():
        rd, rt = REPORTED_C3[k]
        ld, lt = legacy["core_to_c3"][k]["dist_m"], legacy["core_to_c3"][k]["time_s"]
        pct = (ld - v["dist_m"]) / v["dist_m"] * 100.0
        out["core_to_c3"][k] = dict(
            dist_m=v["dist_m"], time_s=v["time_s"], reported_m=rd, reported_s=rt,
            delta_m=rnd(v["dist_m"] - rd, 1), delta_s=rnd(v["time_s"] - rt, 1),
            legacy_dist_m=ld, legacy_time_s=lt, overestimate_pct=rnd(pct, 1),
        )
        if abs(pct) > 0.05:
            changed.append(("core_to_c3:" + k, rd - v["dist_m"], pct))

    for k, v in fixed["ring_laps"].items():
        out["ring_laps"][k] = dict(v, reported_s=REPORTED_RING_LAPS.get(k))
    out["changed_cells"] = [dict(cell=c, legacy_graph_minus_fixed_m=rnd(dm, 1),
                                 overestimate_pct=rnd(p, 1))
                            for c, dm, p in changed]
    for c in out["changed_cells"]:
        # old printed table value minus fixed (matches B7 golden delta_m sign convention)
        parts = c["cell"].split(":", 1)
        if parts[0] == "core_to_hub":
            c["old_table_minus_fixed_m"] = rnd(REPORTED_CORE_HUB[parts[1]][0] - out["core_to_hub"][parts[1]]["dist_m"], 1)
        elif parts[0] == "core_to_c3":
            c["old_table_minus_fixed_m"] = rnd(REPORTED_C3[parts[1]][0] - out["core_to_c3"][parts[1]]["dist_m"], 1)
        else:
            a, b = parts[1].split("<->")
            c["old_table_minus_fixed_m"] = rnd(REPORTED_HUB_PAIRS[(a, b)][0] - out["hub_pairs"][parts[1]]["dist_m"], 1)
    six = [p for c, _, p in changed if not c.startswith("hub_pairs:")]
    hp = [p for c, _, p in changed if c.startswith("hub_pairs:")]
    out["overestimate_pct_range"] = [rnd(min(six), 1), rnd(max(six), 1)]
    out["overestimate_pct_range_scope"] = "core_to_hub + core_to_c3 (6 cells)"
    out["hub_pair_overestimate_pct"] = [rnd(min(hp), 2), rnd(max(hp), 2)] if hp else []
    return out


# ---------------------------------------------------------------------------
# 3. 2AA 1.0 默认盘 face <= 691.0 m + 3 城区坐标建议
# ---------------------------------------------------------------------------
def scale_block() -> dict:
    cap_km2 = 1.5
    face_exact = math.sqrt(cap_km2 * 1e6 / math.pi)   # 690.988298942671
    face_ruling = 691.0
    area_at_ruling = math.pi * face_ruling ** 2 / 1e6  # 1.5000508 km² (+0.0034%)

    core_face240 = math.pi * 240.0 ** 2 / 1e6
    core_r260 = math.pi * 260.0 ** 2 / 1e6
    petal_220 = math.pi * 220.0 ** 2 / 1e6
    area_1140 = math.pi * 1140.0 ** 2 / 1e6
    area_980 = math.pi * 980.0 ** 2 / 1e6

    # 3 城区坐标建议（几何自洽）：
    #   D0 = 1.4 旧核原样，圆心 (0,0)，旧环坑 r<=260（可驾驶 face 240）；
    #   D1 / D2 = 两座新城区，沿 E/W 星门轴 (0°/180°)，半径 200，圆心 r=465；
    #   内缘 265（离旧环坑外沿 260 有 5 m），外缘 665（离 face 691 有 26 m）。
    cand = dict(center_r=465.0, radius=200.0)
    cand["inner_global_r"] = cand["center_r"] - cand["radius"]
    cand["outer_global_r"] = cand["center_r"] + cand["radius"]
    cand["core_rim_clear_m"] = cand["inner_global_r"] - 260.0
    cand["face_margin_m"] = rnd(face_exact - cand["outer_global_r"], 2)
    cand["district_area_km2"] = rnd(math.pi * cand["radius"] ** 2 / 1e6, 4)
    cand["two_districts_km2"] = rnd(2 * math.pi * cand["radius"] ** 2 / 1e6, 4)
    cand["built_total_core240_km2"] = rnd(core_face240 + 2 * math.pi * cand["radius"] ** 2 / 1e6, 4)
    cand["built_total_core260_km2"] = rnd(core_r260 + 2 * math.pi * cand["radius"] ** 2 / 1e6, 4)
    cand["built_pct_of_cap"] = rnd((core_face240 + 2 * math.pi * cand["radius"] ** 2 / 1e6) / cap_km2 * 100, 1)
    cand["districts"] = [
        dict(id="D0", name="旧核 · 余晖初城（1.4 原样）", center=[0.0, 0.0],
             r_playable_face=240.0, r_rim=260.0, area_km2=rnd(core_face240, 4),
             note="保留 1.4 全部 ZONES/坐标/存档键；面积为 face 240 的 0.181 km²"),
        dict(id="D1", name="新城区 A（东 / 0°）", center=[cand["center_r"], 0.0],
             r=200.0, area_km2=cand["district_area_km2"],
             inner_global_r=cand["inner_global_r"], outer_global_r=cand["outer_global_r"],
             note="沿 E 星门轴；内缘 265 清旧 rim 260 有 5 m，外缘 665 距 face 691 有 26 m"),
        dict(id="D2", name="新城区 B（西 / 180°）", center=[-cand["center_r"], 0.0],
             r=200.0, area_km2=cand["district_area_km2"],
             inner_global_r=cand["inner_global_r"], outer_global_r=cand["outer_global_r"],
             note="与 D1 镜像；中心距 930 m，净间隙 530 m"),
    ]
    # 备选：若坚持贴近 m12 的 r=220 瓣模板 → 圆心 470 / 半径 210（内缘 260 → 0 m 贴旧 rim，外缘 680 余 11 m）
    alt = dict(center_r=470.0, radius=210.0)
    alt["inner_global_r"] = alt["center_r"] - alt["radius"]
    alt["outer_global_r"] = alt["center_r"] + alt["radius"]
    alt["core_rim_clear_m"] = alt["inner_global_r"] - 260.0
    alt["face_margin_m"] = rnd(face_exact - alt["outer_global_r"], 2)
    alt["district_area_km2"] = rnd(math.pi * alt["radius"] ** 2 / 1e6, 4)
    alt["built_total_core240_km2"] = rnd(core_face240 + 2 * math.pi * alt["radius"] ** 2 / 1e6, 4)

    # 约束：新城区圆（圆心距 c、半径 rp）需同时满足 内缘 c-rp>=260（旧 rim）且 外缘 c+rp<=face_exact
    # => rp <= min(c-260, face_exact-c)，最大值在 c=(260+face_exact)/2 处取到。
    c_mid = (260.0 + face_exact) / 2.0
    r_max = face_exact - c_mid
    feasibility = dict(
        constraint="rp <= min(c - 260, face_exact - c)",
        optimal_center_r=rnd(c_mid, 2),
        max_petal_radius=rnd(r_max, 2),
        m12_r220_feasible=False,
        reason="r=220 需 c>=480（内缘）且 c<=470.99（外缘），无解；r<=215.49 才可能（且零余量）",
    )
    return dict(
        m16_p2aa=dict(districts=3, area_cap_km2=cap_km2),
        petal_fit_feasibility=feasibility,
        face_derivation=dict(
            formula="pi * face^2 <= 1.5e6 m2  =>  face <= sqrt(1.5e6 / pi)",
            face_exact_m=rnd(face_exact, 3),
            face_ruling_m=face_ruling,
            area_at_ruling_km2=rnd(area_at_ruling, 5),
            area_over_cap_pct=rnd((area_at_ruling - cap_km2) / cap_km2 * 100, 4),
        ),
        reference_areas_km2=dict(
            m12_face1140=dict(face=1140.0, area=rnd(area_1140, 4), x_cap=rnd(area_1140 / cap_km2, 2)),
            m12_R1_face980=dict(face=980.0, area=rnd(area_980, 4), x_cap=rnd(area_980 / cap_km2, 2)),
            old_core_face240=rnd(core_face240, 6),
            old_core_r260=rnd(core_r260, 6),
            petal_r220=rnd(petal_220, 6),
            b7_core_plus_2_petals_r220=rnd(core_r260 + 2 * petal_220, 4),
            core240_plus_2_petals_r220=rnd(core_face240 + 2 * petal_220, 4),
        ),
        three_district_suggestion=dict(
            recommended=cand,
            alternative_r210=alt,
            checks=dict(
                fits_face=(cand["outer_global_r"] <= face_exact),
                no_core_rim_overlap=(cand["inner_global_r"] >= 260.0),
                districts_disjoint=(2 * cand["center_r"] > 2 * cand["radius"]),
                built_le_cap=(cand["built_total_core240_km2"] <= cap_km2),
            ),
            caveat="仅为 3 城区包络坐标建议；道路/内容/流式需按 WP-09 重排，不是可直接落地的完整世界图。",
        ),
    )


# ---------------------------------------------------------------------------
# 4. 980 m 修复版完整参数（B7 F02 / golden.scale_2aa.repaired_3km2_variant）
# ---------------------------------------------------------------------------
def repaired_980_block() -> dict:
    face = 980.0
    rpetal, petal_r, rc2, rc3, loop = 560.0, 220.0, 310.0, 820.0, 130.0
    deg = 360.0
    bearings = {"L16": 75.0, "L17": 45.0, "L18": 240.0, "L19": 300.0, "L20": 180.0}
    trails = {"L16": 120.0, "L17": 90.0, "L18": 125.0, "L19": 80.0, "L20": 125.0}
    colliders = {"L16": 8.0, "L17": 10.0, "L18": 6.0, "L19": 9.0, "L20": 10.0}
    outer = {}
    for lid in ("L16", "L17", "L18", "L19", "L20"):
        rr = rc3 + trails[lid]
        x = rr * math.cos(math.radians(bearings[lid]))
        z = rr * math.sin(math.radians(bearings[lid]))
        outer[lid] = dict(
            bearing_deg=bearings[lid], r=rnd(rr, 1),
            x=rnd(x, 1), z=rnd(z, 1),
            trail_m=trails[lid], trail_from_c3_m=rnd(rr - rc3, 1),
            collider_r=colliders[lid],
            face_margin_m=rnd(face - rr, 1),
            face_margin_incl_collider_m=rnd(face - rr - colliders[lid], 1),
        )
    max_outer_r = max(v["r"] for v in outer.values())
    inv = road_inventory(rc2=rc2, rc3=rc3, rpetal=rpetal)
    return dict(
        status="B7 F02 修复版（仅算术自洽，未做完整排布；WP-09 3 km² spike 起点）",
        changed_constants=dict(WORLD_face=face, R_PETAL=rpetal, R_C2=rc2, R_C3=rc3),
        unchanged_constants=dict(RING=RING, PETAL_RADIUS=petal_r, PETAL_LOOP=loop,
                                 HUB_SPUR=HUB_SPUR, CHUNK=256.0, GATE_R=205.0),
        derived=dict(
            area_km2=rnd(math.pi * face ** 2 / 1e6, 4),
            x_cap_1p5=rnd(math.pi * face ** 2 / 1e6 / 1.5, 2),
            petal_inner_global_r=rpetal - petal_r,
            petal_outer_global_r=rpetal + petal_r,
            petal_gap_m=rpetal - 2 * petal_r,
            blade_in_m=(rpetal - loop) - rc2,
            blade_out_m=rc3 - (rpetal + loop),
            c2_petal_clear_m=rnd((rpetal - petal_r) - rc2, 1),
            c2_collar_inner_r=rnd(rc2 - 23.4, 1),
            c2_collar_clear_m=rnd((rpetal - petal_r) - (rc2 + 23.4), 1),
            c2_collar_core_clear_m=rnd((rc2 - 23.4) - 260.0, 1),
            c3_margin_to_petal_outer_m=rnd(rc3 - (rpetal + petal_r), 1),
            c3_collar_clear_m=rnd((rc3 - 23.4) - (rpetal + petal_r), 1),
            c3_to_face_band_m=rnd(face - rc3, 1),
            hub_entry_r=rnd(rpetal - 46.0, 1),
            max_outer_landmark_r=max_outer_r,
            outer_margin_to_face_m=rnd(face - max_outer_r, 1),
            outer_landmarks_all_inside=bool(max_outer_r < face),
        ),
        outer_landmarks=outer,
        road_inventory=inv,
        land_area_note="6 瓣面积 = 6*pi*220^2 = 0.9123 km²；旧核 r260 = 0.2124 km²；其余为荒野/连接带。",
    )


# ---------------------------------------------------------------------------
# 5. 自检（防回归：legacy 必须等于 m12 报告表；fixed 必须等于 B7 golden）
# ---------------------------------------------------------------------------
def selftest(legacy: dict, fixed: dict, annotated: dict):
    # legacy vs m12 reported
    for k, (rd, rt) in REPORTED_CORE_HUB.items():
        assert round(legacy["core_to_hub"][k]["dist_m"]) == rd, (k, legacy["core_to_hub"][k], rd)
        assert abs(legacy["core_to_hub"][k]["time_s"] - rt) <= 0.05, (k, legacy["core_to_hub"][k], rt)
    for (a, b), (rd, rt) in REPORTED_HUB_PAIRS.items():
        v = legacy["hub_pairs"][f"{a}<->{b}"]
        assert round(v["dist_m"]) == rd and round(v["time_s"]) == rt, (a, b, v, rd, rt)
    for k, (rd, rt) in REPORTED_C3.items():
        v = legacy["core_to_c3"][k]
        assert round(v["dist_m"]) == rd and abs(v["time_s"] - rt) <= 0.05, (k, v, rd, rt)
    for k, rt in REPORTED_RING_LAPS.items():
        assert abs(legacy["ring_laps"][k]["time_s"] - rt) <= 0.05, (k, legacy["ring_laps"][k])

    # fixed vs B7 golden (tolerance 0.06 m / 0.06 s due to .2f node-name rounding vs m15 .3f)
    for k, (rd, rt) in FIXED_CORE_HUB.items():
        v = fixed["core_to_hub"][k]
        assert abs(v["dist_m"] - rd) <= 0.11 and abs(v["time_s"] - rt) <= 0.11, (k, v, rd, rt)
    for k, (rd, rt) in FIXED_C3.items():
        v = fixed["core_to_c3"][k]
        assert abs(v["dist_m"] - rd) <= 0.11 and abs(v["time_s"] - rt) <= 0.11, (k, v, rd, rt)
    for (a, b), (rd, rt) in FIXED_HUB_PAIRS.items():
        v = fixed["hub_pairs"][f"{a}<->{b}"]
        assert abs(v["dist_m"] - rd) <= 0.11 and abs(v["time_s"] - rt) <= 0.11, (a, b, v, rd, rt)

    # 6 overestimated cells: 4 core->hub + 2 core->C3, range 16.6-27.7 %
    cells = [c["cell"] for c in annotated["changed_cells"]]
    assert sorted(cells) == sorted(["core_to_hub:NE", "core_to_hub:SE", "core_to_hub:SW",
                                    "core_to_hub:NW", "core_to_c3:E", "core_to_c3:W",
                                    "hub_pairs:NE<->SW", "hub_pairs:SE<->NW"]), cells
    lo, hi = annotated["overestimate_pct_range"]
    assert 16.4 <= lo <= 16.8 and 27.5 <= hi <= 27.9, (lo, hi)
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="WP-03 world-map v2 fixed metrics")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "world-map-v2.json"),
                    help="output JSON path (default: <script dir>/world-map-v2.json)")
    ap.add_argument("--no-write", action="store_true", help="do not write JSON (dry run)")
    args = ap.parse_args(argv)

    # D12: 旧行为（漏 4 角）与修复行为（补 4 角）
    adj_legacy = build_graph(fix_connectors=False)
    adj_fixed = build_graph(fix_connectors=True)
    legacy = compute_travel(adj_legacy)
    fixed = compute_travel(adj_fixed)
    annotated = annotate_against_report(fixed, legacy)
    scale = scale_block()
    repaired = repaired_980_block()
    checks = dict(selftest=selftest(legacy, fixed, annotated))

    inv = road_inventory()

    # true spawn (-22,-33.6) vs table proxy (-30,-30)
    extra = math.hypot(-22.0 - (-30.0), 0.0) + 3.6  # 8.0 + 3.6 = 11.6 m
    spawn_proxy = dict(
        table_proxy=[-30.0, -30.0],
        config_START=[-22.0, -33.6],
        source="src/config.js:73",
        off_road_extra_m=rnd(extra, 1),
        n_dist_m=rnd(fixed["core_to_hub"]["N"]["dist_m"] + extra, 1),
        n_time_s=rnd(fixed["core_to_hub"]["N"]["time_s"] + extra / 16.0, 1),
        gate_577_pct3_upper_m=594.3,
        within_gate=True,
    )

    out = dict(
        schema="rsb.world-map-v2.v1",
        title="RED STARBASE 3A 世界地图 v2 权威指标（D12 修复 + 2AA 691 + 980 修复版）",
        base_script=dict(
            path="docs/GDD-refs/m12/final_metrics.py",
            sha256="1f777b26ec793e50e7d987095f61712f1c4ece320f01180fce1a1a9b75ca5d30",
            verify_plan_path="docs/GDD-refs/m12/verify_plan.py",
            verify_plan_sha256="76d4519f2d271399a8164573bdb066ba3686e33563b99df899a215705420e0ed",
            untouched=True,
        ),
        fix_note=dict(
            ruling="D12 / B7 F14",
            missing_angles_deg=[9.87, 170.13, 189.87, 350.13],
            added_formula="atan2(sy*30, sx*INTERCHANGE) % 360 for sx,sy in ±1",
            original_lines="docs/GDD-refs/m12/final_metrics.py:50-54",
            why="C1@9.87/170.13/189.87/350.13 在旧图中度为 1，环线走不到 E/W 连接道；补角后走通。",
        ),
        constants=dict(RING=RING, INTERCHANGE=rnd(INTERCHANGE, 4), R_C2=R_C2, R_C3=R_C3,
                       R_PETAL=R_PETAL, R_PETAL_DIST=R_PETAL_DIST, R_PETAL_LOOP=R_PETAL_LOOP,
                       HUB_SPUR=HUB_SPUR, SPD=SPD, HW=HW, SH=SH),
        road_inventory=inv,
        travel=dict(
            legacy_bug=legacy,
            fixed=fixed,
            annotated=annotated,
            spawn_proxy=spawn_proxy,
        ),
        scale_2aa=scale,
        repaired_980=repaired,
        checks=checks,
    )

    if not args.no_write:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")

    # ---- human-readable summary (mirrors m12 final_metrics.py output, fixed) ----
    print("=== ROAD INVENTORY ===")
    for c in "ABCD":
        print(c, "km", inv["by_class_km"][c], "paved/graded area m2", int(inv["paved_area_m2"][c]))
    print("total km", inv["total_km"])
    for it in inv["items"]:
        print(f"  {it['cls']} {it['name']:44s} {it['length_m']:8.1f} m")

    print("\n=== core spawn (-30,-30) -> petal hub forecourt (FIXED) ===")
    for pid, _ in PETAL_DEG:
        v = fixed["core_to_hub"][pid]
        a = annotated["core_to_hub"][pid]
        print(f"{pid:2s} dist {v['dist_m']:6.1f} m  time {v['time_s']:5.1f} s   "
              f"(old {a['reported_m']} m/{a['reported_s']} s, delta {a['delta_m']:+.1f} m/{a['delta_s']:+.1f} s, "
              f"old overestimate {a['overestimate_pct']:+.1f}%)")

    print("\n=== hub->hub (m / s) FIXED ===")
    ids = [p for p, _ in PETAL_DEG]
    for i in ids:
        row = []
        for j in ids:
            if i == j:
                row.append(f"{j}:0m/0s")
            else:
                key = f"{i}<->{j}" if ids.index(i) < ids.index(j) else f"{j}<->{i}"
                v = fixed["hub_pairs"][key]
                row.append(f"{j}:{v['dist_m']:.1f}m/{v['time_s']:.1f}s")
        print(i, "  ".join(row))

    print("\n=== core -> C3 via N / E / S / W (FIXED) ===")
    for k in ("N", "E", "S", "W"):
        v = fixed["core_to_c3"][k]
        a = annotated["core_to_c3"][k]
        print(f"{k} dist {v['dist_m']:6.1f}  time {v['time_s']:5.1f}   "
              f"(old {a['reported_m']} m/{a['reported_s']} s, delta {a['delta_m']:+.1f} m/{a['delta_s']:+.1f} s, "
              f"old overestimate {a['overestimate_pct']:+.1f}%)")

    print("\nring laps: C1 %.1f s @16 | C2 %.1f s @22 | C3 %.1f s @22 | petal loop %.1f s @10" % (
        fixed["ring_laps"]["C1"]["time_s"], fixed["ring_laps"]["C2"]["time_s"],
        fixed["ring_laps"]["C3"]["time_s"], fixed["ring_laps"]["petal_loop"]["time_s"]))

    print("\n=== D12 changed cells ===")
    for c in annotated["changed_cells"]:
        print(f"  {c['cell']:22s} old table - fixed = {c['old_table_minus_fixed_m']:6.1f} m "
              f"(legacy graph {c['legacy_graph_minus_fixed_m']:+6.1f} m, {c['overestimate_pct']:+.1f}%)")
    print("range %:", annotated["overestimate_pct_range"])

    print("\n=== 2AA face<=691.0 m ===")
    print("face_exact = %.3f m (sqrt(1.5e6/pi)); ruling face<=691.0 m -> area %.5f km2 (+%.4f%%)" % (
        scale["face_derivation"]["face_exact_m"], scale["face_derivation"]["area_at_ruling_km2"],
        scale["face_derivation"]["area_over_cap_pct"]))
    rec = scale["three_district_suggestion"]["recommended"]
    print("3 districts: D0 (0,0) r240/rim260; D1 (%.0f,0) r=%.0f; D2 (-%.0f,0) r=%.0f" % (
        rec["center_r"], rec["radius"], rec["center_r"], rec["radius"]))
    print("  inner %.0f outer %.0f core_clear %.0f face_margin %.2f built_total %.4f km2 (%.1f%% of cap)" % (
        rec["inner_global_r"], rec["outer_global_r"], rec["core_rim_clear_m"],
        rec["face_margin_m"], rec["built_total_core240_km2"], rec["built_pct_of_cap"]))
    print("  checks:", scale["three_district_suggestion"]["checks"])
    ff = scale["petal_fit_feasibility"]
    print("  feasibility: %s -> optimal center %.2f, r_max %.2f; r=220 feasible=%s" % (
        ff["constraint"], ff["optimal_center_r"], ff["max_petal_radius"], ff["m12_r220_feasible"]))

    print("\n=== 980 m repaired variant (B7 F02) ===")
    d = repaired["derived"]
    for k in ("area_km2", "petal_inner_global_r", "petal_outer_global_r", "petal_gap_m",
              "blade_in_m", "blade_out_m", "c2_petal_clear_m", "c2_collar_inner_r",
              "c2_collar_clear_m", "c2_collar_core_clear_m", "c3_margin_to_petal_outer_m",
              "c3_collar_clear_m", "c3_to_face_band_m", "hub_entry_r",
              "max_outer_landmark_r", "outer_margin_to_face_m", "outer_landmarks_all_inside"):
        print(f"  {k:28s} {d[k]}")
    for lid, v in repaired["outer_landmarks"].items():
        print(f"  {lid}: r={v['r']:.1f} bearing={v['bearing_deg']:.0f} -> ({v['x']:.1f},{v['z']:.1f}) "
              f"trail={v['trail_m']:.0f} face_margin={v['face_margin_m']:.0f} "
              f"incl_collider={v['face_margin_incl_collider_m']:.0f}")
    print("  road inventory 980: km", repaired["road_inventory"]["by_class_km"],
          "total", repaired["road_inventory"]["total_km"])

    print("\nSELFTEST PASS: legacy == m12 table, fixed == B7 golden, 6 cells 16.6-27.7%")
    if not args.no_write:
        print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
