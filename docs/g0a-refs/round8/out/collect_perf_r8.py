#!/usr/bin/env python3
"""collect_perf_r8.py — RED STARBASE Round 8 perf / budget collector (m15).

Measures the eight Round-8 GLBs (member out dirs, --src or --glb-dir), builds the R8 scene
assembly from ../m12/out/round8_plan.json (falls back to the brief-literal provisional placement
clearly labelled PROVISIONAL), and writes:
  * audits/perf_r8.json  (machine readable, deterministic)
  * out/PERF-BUDGET-R8.md

Budgets (Round 8 brief): per GLB prop_kit <=25000 tris / <=30000 verts / <=3072 KB / <=12 mats
(brief rule 7 <=10 preferred) / <=1024 px / <=6 MB tex; scene: NEW always-resident tris <=180k,
hi total <=500k; NEW draws <=24, total <=85.

Usage:
  python3 .ultramath/smy2ic203/m15/out/collect_perf_r8.py [--src public/assets] [--json ...] [--md ...]
  --no-write-md  only refresh the json
"""
import argparse, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
sys.path.insert(0, HERE)
import verify_round8 as V          # noqa: E402
import grandeur_scorecard as G     # noqa: E402
import conflicts_r8 as C           # noqa: E402

R8_ORDER = V.ORDER
R7_ASSETS = ["mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_skyline", "mega_maglev",
             "mega_holo_ads", "mega_airships", "mega_gate", "mega_refinery"]
KIT_NODES = {("mega_maglev", "maglev_span"), ("mega_maglev", "maglev_pylon"),
             ("mega_airships", "airship_a"), ("mega_airships", "airship_b")}

LIMITS = dict(tris=25000, verts=30000, kb=3072.0, mats=12, mats_rule=10, maxres=1024, texmb=6.0)
KIT_CAPS = {
    "mega_rimwall": dict(nodes={"rimwall_a": 7500, "rimwall_b": 7500}, total=14000),
    "mega_skyring": dict(total=5000),
    "mega_megablocks": dict(nodes={"megablock_a": 4000, "megablock_b": 4000, "megablock_c": 4000,
                                   "megablock_d": 4000, "megablock_e": 4000, "megablock_f": 4000},
                            total=23000),
    "mega_flagship": dict(nodes={"mothership_a": 22000}, total=25000),
    "mega_pyramid": dict(total=25000),
    "mega_stadium": dict(total=25000),
    "mega_holotower": dict(total=25000),
    "mega_arch": dict(total=25000),
}

R7_RESIDENT_DOC = 313220      # R7 PERF-BUDGET.md measured resident (98 instances)
R7_DRAWS_DOC = 54             # R7 PERF-BUDGET.md draw model


# ───────────────────────────── GLB measurement ─────────────────────────────
def measure_glb(path):
    g = V.read_glb(path)
    st = V.glb_stats(g)
    j = g["json"]
    mats = j.get("materials", [])
    tex_mats = []
    for i, m in enumerate(mats):
        pbr = m.get("pbrMetallicRoughness", {})
        tex = any(k in pbr for k in ("baseColorTexture", "metallicRoughnessTexture")) \
            or any(k in m for k in ("normalTexture", "occlusionTexture", "emissiveTexture"))
        if tex:
            tex_mats.append(m.get("name", ""))
    prims = sum(len(mm.get("primitives", [])) for mm in j.get("meshes", []))
    wb = V.node_world_bboxes(g)
    try:
        mn = [min(b[0][i] for b in wb.values()) for i in range(3)]
        mx = [max(b[1][i] for b in wb.values()) for i in range(3)]
    except ValueError:
        mn = mx = [0.0, 0.0, 0.0]
    budget = []
    if st["tris"] > LIMITS["tris"]: budget.append("tris>%d" % LIMITS["tris"])
    if st["verts"] > LIMITS["verts"]: budget.append("verts>%d" % LIMITS["verts"])
    if st["kb"] > LIMITS["kb"]: budget.append("KB>%d" % LIMITS["kb"])
    if len(st["matNames"]) > LIMITS["mats"]: budget.append("mats>%d" % LIMITS["mats"])
    if st["maxRes"] > LIMITS["maxres"]: budget.append("res>%d" % LIMITS["maxres"])
    if st["imgMB"] > LIMITS["texmb"]: budget.append("tex>%.1fMB" % LIMITS["texmb"])
    return dict(path=path, kb=round(st["kb"], 1), tris=st["tris"], verts=st["verts"],
                mats=len(st["matNames"]), matNames=st["matNames"], tex_mats=sorted(tex_mats),
                images=len(st["images"]), maxRes=st["maxRes"], texMB=round(st["imgMB"], 2),
                prims=prims, nodeTris=st["nodeTris"],
                bbox=dict(min=[round(v, 2) for v in mn], max=[round(v, 2) for v in mx]),
                budget_ok=not budget, budget_fail=budget)


def locate_r8_glbs(src=None, extra_dirs=()):
    found = {}
    if src:
        for n in R8_ORDER:
            p = os.path.join(src, n + ".glb")
            if os.path.isfile(p):
                found[n] = p
        return found
    dirs = sorted(glob.glob(os.path.join(SWARM, "m*", "out")))
    for n in R8_ORDER:
        for d in dirs:
            p = os.path.join(d, n + ".glb")
            if os.path.isfile(p):
                found[n] = p; break
    for d in extra_dirs:
        for root, _s, files in os.walk(d):
            for n in R8_ORDER:
                if n not in found and n + ".glb" in files:
                    found[n] = os.path.join(root, n + ".glb")
    return found


def r7_glbs():
    out = {}
    for n in R7_ASSETS:
        p = os.path.join(REPO, "public", "assets", n + ".glb")
        if os.path.isfile(p):
            out[n] = p
    return out


# ───────────────────────────── assembly model ─────────────────────────────
def instance_tris(inst, meas):
    """measured tris for one instance given measured GLBs (None if unknown)."""
    asset, node = inst.get("asset"), inst.get("node")
    m = meas.get(asset)
    if not m:
        return None
    if node and node in m["nodeTris"]:
        return m["nodeTris"][node]
    if node:
        return None
    return m["tris"]


def assembly(plan, meas, dropped_skyline=None):
    """-> dict(new_tris, base_tris, total, per_key, unknown, counts)."""
    rows = {}
    unknown = []
    new_tris = 0
    base_tris = 0
    for it in plan.get("instances", []):
        asset, node = it.get("asset"), it.get("node") or "-"
        key = (asset, node)
        t = instance_tris(it, meas)
        if t is None:
            unknown.append((it.get("name"), asset, node))
            t = 0
        rows.setdefault(key, dict(asset=asset, node=None if node == "-" else node, n=0, tris_node=t))
        rows[key]["n"] += 1
        if asset in R8_ORDER:
            new_tris += t
        else:
            base_tris += t
    # skyline drops: subtract node tris of dropped tower nodes from the mega_skyline whole-GLB instance
    sky_saved = 0
    if dropped_skyline and "mega_skyline" in meas:
        nt = meas["mega_skyline"]["nodeTris"]
        for d in dropped_skyline:
            nm = d.get("name") if isinstance(d, dict) else str(d)
            sky_saved += nt.get(nm, 0)
    if sky_saved:
        base_tris -= sky_saved
        rows[("mega_skyline", "dropped")] = dict(asset="mega_skyline", node="(dropped %s)" % "", n=len(dropped_skyline),
                                                 tris_node=0, saved=sky_saved)
    per = []
    for (asset, node), r in sorted(rows.items()):
        if "saved" in r:
            continue
        per.append(dict(asset=asset, node=r["node"], n=r["n"], tris_node=r["tris_node"],
                        tris_scene=r["tris_node"] * r["n"]))
    return dict(new_tris=new_tris, base_tris=base_tris, total=new_tris + base_tris,
                skyline_saved=sky_saved, per=per, unknown=unknown)


# ───────────────────────────── draw model ─────────────────────────────
def material_signatures(meas):
    """{asset: set(sig)} where sig = mat (+ '@asset' when the material carries a texture)."""
    sigs = {}
    for asset, m in meas.items():
        s = set()
        for mat in m["matNames"]:
            s.add(mat + ("@" + asset if mat in m.get("tex_mats", []) else ""))
        sigs[asset] = s
    return sigs


def r7_base_from_plan(r7plan, meas, dropped_skyline=None):
    """Resident tris of the R7 plan (98 instances) from measured R7 GLBs; returns (total, skyline_saved)."""
    total = 0
    unknown = []
    for it in r7plan.get("instances", []):
        t = instance_tris(it, meas)
        if t is None:
            unknown.append(it.get("name"))
            continue
        total += t
    saved = 0
    if dropped_skyline and "mega_skyline" in meas:
        nt = meas["mega_skyline"]["nodeTris"]
        for d in dropped_skyline:
            nm = d.get("name") if isinstance(d, dict) else str(d)
            saved += nt.get(nm, 0)
    return total - saved, saved, unknown


def draw_model(r8_meas, r7_meas, plan, dropped_skyline=None):
    sig_r8 = material_signatures(r8_meas)
    sig_r7 = material_signatures(r7_meas)
    # R7 static signature set: every R7 asset except the instanced airships (mega_maglev's
    # mega_windows@mega_maglev belongs to the statically-baked maglev_station) -> 19 (R7 doc)
    r7_static_sigs = set()
    for a, s in sig_r7.items():
        if a == "mega_airships":
            continue
        r7_static_sigs |= s
    new_static_sigs = set()
    for a in R8_ORDER:
        if a in sig_r8:
            new_static_sigs |= sig_r8[a]
    added_sigs = sorted(new_static_sigs - r7_static_sigs)
    already = sorted(new_static_sigs & r7_static_sigs)
    # option A: all new instances baked into the static batch -> +|added_sigs| draws
    draws_static_all = len(r7_static_sigs) + len(added_sigs)
    # R7 instanced kit draws (from R7 doc: airship_a 10 + airship_b 10 + maglev_pylon 8 + maglev_span 7 = 35)
    r7_kit_draws = 35
    total_static_all = draws_static_all + r7_kit_draws
    # option B: per-kit InstancedMesh per material: add the materials of the kit nodes instanced
    kit_nodes = {}
    for it in plan.get("instances", []):
        key = (it.get("asset"), it.get("node"))
        if key[0] in R8_ORDER and key[1]:
            kit_nodes.setdefault(key, 0)
            kit_nodes[key] += 1
    return dict(r7_static_sigs=len(r7_static_sigs), r7_static_list=sorted(r7_static_sigs),
                new_static_sigs=sorted(new_static_sigs), added_sigs=added_sigs,
                already_present_sigs=already, r7_kit_draws=r7_kit_draws,
                draws_static_all=draws_static_all, total_static_all=total_static_all,
                new_draws_static_all=len(added_sigs),
                kit_node_materials={"%s#%s" % k: len(sig_r8.get(k[0], ())) for k in sorted(kit_nodes)})


# ───────────────────────────── std trim levers ─────────────────────────────
def std_levers(plan, meas, asm):
    """Concrete tris saved by candidate std-tier cuts (draws usually unchanged under static merge)."""
    levers = []
    cnt = {}
    for it in plan.get("instances", []):
        cnt[(it.get("asset"), it.get("node"))] = cnt.get((it.get("asset"), it.get("node")), 0) + 1

    def node_t(asset, node):
        m = meas.get(asset)
        return m["nodeTris"].get(node, 0) if m and node in m["nodeTris"] else 0
    # 1) megablocks keep the 6 tallest nodes (a..f map to distinct heights; instance counts by node)
    mb = [(k, v) for k, v in cnt.items() if k[0] == "mega_megablocks"]
    tot_mb = sum(node_t(k[0], k[1]) * v for k, v in mb)
    if mb:
        # keep one instance per node (the 6 tallest shapes), drop the rest
        keep = sum(node_t(k[0], k[1]) for k, _ in mb)
        levers.append(("megablocks %d -> %d (one per a..f)" % (sum(v for _, v in mb), len(mb)),
                       tot_mb - keep, "drops the 4 extra smallest slots"))
    # 2) escorts 2 -> 0
    esc = cnt.get(("mega_flagship", "escort_a"), 0)
    if esc:
        levers.append(("escort_a %d -> 0" % esc, node_t("mega_flagship", "escort_a") * esc, "mothership keeps its own escorts visually in hi"))
    # 3) skyring piers 6 -> 3 (every other)
    pier = cnt.get(("mega_skyring", "skyring_pier"), 0)
    if pier:
        levers.append(("skyring_pier %d -> %d" % (pier, pier // 2), node_t("mega_skyring", "skyring_pier") * (pier - pier // 2),
                       "alternate piers removed, spans stay"))
    # 4) skyline non-hero towers stride 2 (same as R7 QUALITY_STD)
    sky = meas.get("mega_skyline")
    if sky:
        drop = [n for n in sky["nodeTris"] if n.startswith("sky_tower_") and int(n.split("_")[-1]) % 2 == 1]
        levers.append(("skyline towerStride 2 (non-hero, %d towers)" % len(drop),
                       sum(sky["nodeTris"][n] for n in drop), "R7 QUALITY_STD lever"))
    # 5) rimwall alternate segments? breaks the ring silhouette -> explicitly not offered
    # 6) drop 2 of 10 megablocks (the two smallest remaining) -> covered by #1 option
    return levers


# ───────────────────────────── brief-literal ceiling scenarios ─────────────────────────────
BRIEF_COUNTS = [
    ("mega_rimwall", "rimwall_a", 6), ("mega_rimwall", "rimwall_b", 6),
    ("mega_skyring", "skyring_span", 12), ("mega_skyring", "skyring_pier", 6),
    ("mega_pyramid", "pyramid_assembly", 1), ("mega_stadium", "stadium_assembly", 1),
    ("mega_holotower", "holotower_assembly", 1), ("mega_arch", "arch_assembly", 1),
    ("mega_flagship", "mothership_a", 2), ("mega_flagship", "escort_a", 2),
    ("mega_megablocks", "megablock_a", 2), ("mega_megablocks", "megablock_b", 2),
    ("mega_megablocks", "megablock_c", 2), ("mega_megablocks", "megablock_d", 2),
    ("mega_megablocks", "megablock_e", 1), ("mega_megablocks", "megablock_f", 1),
]


def ceiling_scenarios(glbs):
    """Measured GLB tris x brief placement counts -> new resident tris under trim scenarios."""
    def nt(asset, node):
        m = glbs.get(asset)
        if not m:
            return None
        return m["nodeTris"].get(node)
    rows = []
    missing = []
    for a, n, c in BRIEF_COUNTS:
        t = nt(a, n)
        if t is None:
            missing.append("%s#%s" % (a, n))
            t = 0
        rows.append(dict(asset=a, node=n, unit=t, brief_count=c, brief_total=t * c))
    total = sum(r["brief_total"] for r in rows)
    def save(asset, node, count):
        t = nt(asset, node) or 0
        return t * count
    rim_avg = int(round(((nt("mega_rimwall", "rimwall_a") or 0) + (nt("mega_rimwall", "rimwall_b") or 0)) / 2.0))
    mb_second = sum(nt("mega_megablocks", n) or 0 for n in ("megablock_a", "megablock_b", "megablock_c", "megablock_d"))
    scenarios = []
    scenarios.append(dict(name="S0 brief max (12 rimwall, 12 span, 6 pier, 2 mothership, 2 escort, 10 megablocks)",
                          cut=0, total=total))
    c1 = 4 * rim_avg
    scenarios.append(dict(name="S1 m12 avoidance: 4 conflict rimwall segments dropped (8 instead of 12)",
                          cut=c1, total=total - c1))
    c2 = c1 + save("mega_flagship", "mothership_a", 1) + save("mega_flagship", "escort_a", 2) \
        + save("mega_skyring", "skyring_pier", 3) + mb_second
    scenarios.append(dict(name="S2 hi-fit A: S1 + 1 mothership (static dropped) + 0 escorts + 3 piers + 6 megablocks",
                          cut=c2, total=total - c2))
    c3 = c1 + save("mega_flagship", "mothership_a", 1) + save("mega_skyring", "skyring_pier", 3) + mb_second
    scenarios.append(dict(name="S3 hi-fit B: S1 + 1 mothership (static dropped) + 2 escorts + 3 piers + 6 megablocks",
                          cut=c3, total=total - c3))
    return dict(rows=rows, total=total, missing=missing,
                rim_avg_seg_tris=rim_avg, mb_second_copies_tris=mb_second,
                scenarios=scenarios)


def fit_scenarios(plan, glbs, asm):
    """From the actual m12 plan: exact savings of each hi-tier trim lever and cumulative fit scenarios."""
    cnt = {}
    for it in plan.get("instances", []):
        if it.get("asset") in R8_ORDER:
            cnt.setdefault((it.get("asset"), it.get("node")), []).append(it)
    def nt(a, n):
        m = glbs.get(a)
        return (m["nodeTris"].get(n, 0) if m and n in m["nodeTris"] else 0)
    lev = []
    ships = cnt.get(("mega_flagship", "mothership_a"), [])
    if len(ships) > 1:
        lev.append(dict(key="mothership", name="drop 1 mothership (static ship, keep orbiting)",
                        save=nt("mega_flagship", "mothership_a")))
    esc = cnt.get(("mega_flagship", "escort_a"), [])
    if esc:
        lev.append(dict(key="escorts", name="drop escorts ×%d" % len(esc), save=nt("mega_flagship", "escort_a") * len(esc)))
    mb = sorted(k for k in cnt if k[0] == "mega_megablocks")
    n_mb = sum(len(cnt[k]) for k in mb)
    if n_mb > 6:
        save = sum((len(cnt[k]) - 1) * nt(*k) for k in mb if len(cnt[k]) > 1)
        lev.append(dict(key="megablocks", name="megablocks %d -> 6 (one per node)" % n_mb, save=save))
    pier = cnt.get(("mega_skyring", "skyring_pier"), [])
    if len(pier) > 3:
        lev.append(dict(key="piers", name="skyring_pier %d -> 3" % len(pier),
                        save=(len(pier) - 3) * nt("mega_skyring", "skyring_pier")))
    # extra single drops to close a small remaining gap
    rw_nodes = sorted([k for k in cnt if k[0] == "mega_rimwall"], key=lambda k: nt(*k))
    if rw_nodes:
        lev.append(dict(key="one_chord", name="drop 1 rimwall chord (%s)" % rw_nodes[0][1], save=nt(*rw_nodes[0])))
    if mb:
        cheapest = min(mb, key=lambda k: nt(*k))
        lev.append(dict(key="one_mb", name="drop 1 megablock node (%s)" % cheapest[1], save=nt(*cheapest)))
    cur = asm["new_tris"]
    base = asm["base_tris"]
    def scen(name, keys):
        cut = sum(l["save"] for l in lev if l["key"] in keys)
        new = cur - cut
        return dict(name=name, keys=sorted(keys), cut=cut, new=new, total=base + new,
                    pass_new=new <= 180000, pass_total=base + new <= 500000)
    core = {"mothership", "escorts", "megablocks", "piers"}
    sc = [scen("current plan", set()),
          scen("F1: drop static mothership + escorts + megablocks→6 + piers→3", core),
          scen("F2: F1 + 1 extra megablock node", core | {"one_mb"}),
          scen("F3: F1 + 1 rimwall chord", core | {"one_chord"}),
          scen("F4: F1 + 1 rimwall chord + 1 megablock node", core | {"one_chord", "one_mb"})]
    return dict(levers=lev, scenarios=sc, current_new=cur, base=base,
                glb_cut_needed=max(0, cur - 180000),
                glb_cut_pct=round(100.0 * max(0, cur - 180000) / cur, 1) if cur else 0.0)


# ───────────────────────────── markdown ─────────────────────────────
def build_md(rep):
    L = []
    L.append("# PERF-BUDGET-R8 — RED STARBASE Round 8 「天穹围城」 (m15)")
    L.append("")
    L.append("Budgets (Round 8 brief): per GLB **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / ≤12 mats (rule 7 ≤10) / "
             "≤1024 px / ≤6 MB tex**; per frame **NEW always-resident tris ≤180 000 (hi total ≤500 000)**, "
             "**NEW draws ≤24 (total ≤85)**.")
    L.append("")
    L.append("Refresh: `python3 .ultramath/smy2ic203/m15/out/collect_perf_r8.py` (deterministic; scans ../m*/out, "
             "../m12/out/round8_plan.json; `--src public/assets` for integrated mode).")
    L.append("")
    L.append("## 1. Per-GLB budget gate (measured, 8 / 8 present)" if rep["summary"]["glb_present"] == 8 else
             "## 1. Per-GLB budget gate (measured %d / 8 present)" % rep["summary"]["glb_present"])
    L.append("")
    L.append("| asset | mem | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | node tris | bbox W×D×H m | budget |")
    L.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|")
    for a in R8_ORDER:
        m = rep["glbs"].get(a)
        mem = V.EXPECTED[a]["member"]
        if not m:
            L.append("| %s | %s | MISSING | - | - | - | - | - | - | - | - | - | - | PENDING |" % (a, mem))
            continue
        bb = m["bbox"]
        dims = "%.0f×%.0f×%.0f" % (bb["max"][0] - bb["min"][0], bb["max"][2] - bb["min"][2], bb["max"][1] - bb["min"][1])
        nt = ", ".join("%s:%d" % (k.replace("megablock_", "mb_").replace("skyring_", "sr_").replace("rimwall_", "rw_"), v)
                       for k, v in sorted(m["nodeTris"].items()))
        L.append("| %s | %s | measured | %d | %d | %.0f | %d | %d | %d | %.2f | %d | %s | %s | %s |" % (
            a, mem, m["tris"], m["verts"], m["kb"], m["mats"], m["images"], m["maxRes"], m["texMB"],
            m["prims"], nt, dims, "PASS" if m["budget_ok"] else "FAIL: " + ",".join(m["budget_fail"])))
    L.append("")
    caps = rep.get("kit_caps", [])
    if caps:
        L.append("Kit / node triangle caps from the brief:")
        L.append("")
        L.append("| asset | check | measured | limit | verdict |")
        L.append("|---|---|---:|---:|---|")
        for c in caps:
            L.append("| %s | %s | %d | %d | %s |" % (c["asset"], c["check"], c["value"], c["limit"], "PASS" if c["ok"] else "FAIL"))
        L.append("")
    # 2 assembly
    s = rep["summary"]
    L.append("## 2. R8 scene assembly (resident triangles)")
    L.append("")
    L.append("Plan source: `%s`%s" % (rep["plan"], " — **PROVISIONAL**" if rep["provisional"] else ""))
    L.append("")
    L.append("| asset | node | n | tris/node | tris × n |")
    L.append("|---|---|---:|---:|---:|")
    for r in rep["assembly"]["per"]:
        L.append("| %s | %s | %d | %d | %d |" % (r["asset"], r["node"] or "-", r["n"], r["tris_node"], r["tris_scene"]))
    L.append("| **R8 new resident** | | | | **%d** |" % rep["assembly"]["new_tris"])
    L.append("| **R7 base resident** | | | | **%d** |" % rep["assembly"]["base_tris"])
    L.append("| **hi total resident** | | | | **%d** |" % rep["assembly"]["total"])
    L.append("")
    t_new = s["new_tris"]; t_tot = s["total"]
    n_unknown = len(rep["assembly"].get("unknown") or [])
    pend = " — PENDING (%d instances unmeasured)" % n_unknown if n_unknown else ""
    L.append("- NEW resident tris: **%d / 180 000** → %s%s" % (
        t_new, ("OK" if t_new <= 180000 else "OVER") + pend,
        "" if t_new <= 180000 else " (over by %d)" % (t_new - 180000)))
    L.append("- hi total resident tris: **%d / 500 000** → %s%s" % (
        t_tot, ("OK" if t_tot <= 500000 else "OVER") + pend,
        "" if t_tot <= 500000 else " (over by %d)" % (t_tot - 500000)))
    if rep["assembly"].get("skyline_saved"):
        L.append("- skyline towers dropped by m12 (`droppedSkyline`): **%d tris** removed from the R7 base." % rep["assembly"]["skyline_saved"])
    if rep["assembly"].get("unknown"):
        L.append("- unknown tris for %d instances (GLB not measured yet): %s" % (
            len(rep["assembly"]["unknown"]), ", ".join("%s[%s]" % (u[0], u[1]) for u in rep["assembly"]["unknown"][:8])))
    L.append("")
    c = rep.get("ceiling")
    if c:
        L.append("### 2b. Brief-literal placement ceiling (measured GLB tris × brief counts, before m12 avoidance)")
        L.append("")
        L.append("| asset | node | tris/node | brief n | tris × n |")
        L.append("|---|---|---:|---:|---:|")
        for r in c["rows"]:
            L.append("| %s | %s | %d | %d | %d |" % (r["asset"], r["node"], r["unit"], r["brief_count"], r["brief_total"]))
        L.append("| **brief max new resident** | | | | **%d** |" % c["total"])
        L.append("")
        if c.get("missing"):
            L.append("> missing GLBs in this ceiling (counted as 0): %s — the ceiling is a lower bound." % ", ".join(c["missing"]))
            L.append("")
        L.append("| scenario | cut tris | new resident tris | vs 180 000 |")
        L.append("|---|---:|---:|---|")
        for scn in c["scenarios"]:
            L.append("| %s | −%d | %d | %s |" % (scn["name"], scn["cut"], scn["total"],
                                                  "PASS" if scn["total"] <= 180000 else "OVER by %d" % (scn["total"] - 180000)))
        L.append("")
        L.append("(rimwall segment average %d tris; megablocks second copies a–d = %d tris; hi total adds the measured R7 base %d.)"
                 % (c["rim_avg_seg_tris"], c["mb_second_copies_tris"], rep["assembly"]["base_tris"]))
        L.append("")
    fit = rep.get("fit")
    if fit and not rep.get("provisional"):
        L.append("### 2c. Hi-tier fit scenarios on the m12 plan (measured, actual instance counts)")
        L.append("")
        L.append("| trim lever | tris saved |")
        L.append("|---|---:|")
        for l in fit["levers"]:
            L.append("| %s | %d |" % (l["name"], l["save"]))
        L.append("")
        L.append("| scenario | cut | new resident | vs 180 000 | hi total | vs 500 000 |")
        L.append("|---|---:|---:|---|---:|---|")
        for scn in fit["scenarios"]:
            L.append("| %s | −%d | %d | %s | %d | %s |" % (
                scn["name"], scn["cut"], scn["new"],
                "PASS" if scn["pass_new"] else "OVER %d" % (scn["new"] - 180000),
                scn["total"], "PASS" if scn["pass_total"] else "OVER %d" % (scn["total"] - 500000)))
        L.append("")
        if fit["current_new"] > 180000:
            L.append("No-trim alternative: keep the full hi plan and cut **%d tris (−%.1f%%)** from the measured GLBs "
                     "themselves (e.g. rimwall −1.5k/segment × 6, stadium −5k, flagship −4k, megablocks −5k)." % (
                         fit["glb_cut_needed"], fit["glb_cut_pct"]))
            L.append("")
    # 3 draws
    d = rep["draw_model"]
    L.append("## 3. Draw-call model")
    L.append("")
    L.append("- R7 measured baseline: **%d draws** (19 static material batches + 35 instanced kit draws)." % R7_DRAWS_DOC)
    L.append("- R7 static material signatures recomputed from the R7 GLBs: **%d**" % d["r7_static_sigs"])
    L.append("- R8 GLB material signatures (union): %d — **new signatures vs R7: %d** [%s]" % (
        len(d["new_static_sigs"]), len(d["added_sigs"]), ", ".join(d["added_sigs"])))
    if d.get("already_present_sigs"):
        L.append("- signatures shared with R7 (no new draw): %s" % ", ".join(d["already_present_sigs"]))
    L.append("")
    L.append("**Option A — every R8 instance baked into the m12 static batch** (texture materials keyed per asset, "
             "same signature rule as R7 `materialSignature()`):")
    L.append("")
    L.append("| item | draws |")
    L.append("|---|---:|")
    L.append("| R7 static batches | %d |" % d["r7_static_sigs"])
    L.append("| new R8 signatures | %d |" % len(d["added_sigs"]))
    L.append("| R7 instanced kits (airship_a/b, maglev span/pylon) | %d |" % d["r7_kit_draws"])
    L.append("| **hi total** | **%d / 85** → %s |" % (d["total_static_all"], "OK" if d["total_static_all"] <= 85 else "OVER"))
    L.append("| **new draws** | **%d / 24** → %s |" % (len(d["added_sigs"]), "OK" if len(d["added_sigs"]) <= 24 else "OVER"))
    L.append("")
    L.append("Under the static merge the new draws depend on *new material signatures*, not instance counts: "
             "per-asset texture materials (`mega_windows@<asset>`, `mega_ads@<asset>`) are the cost. Instancing a kit "
             "(per-material InstancedMesh) instead costs the node's material count per kit type and drops the "
             "per-asset signature, so either strategy stays far under 24 new draws as long as the coordinator keeps "
             "one merged mesh per signature.")
    if rep.get("m12_reported"):
        L.append("")
        L.append("m12 self-reported (from its selftest / REPORT): %s" % rep["m12_reported"])
    L.append("")
    # 4 std
    L.append("## 4. std tier trim levers (measured tris saved)")
    L.append("")
    L.append("| lever | tris saved | note |")
    L.append("|---|---:|---|")
    for name, saved, note in rep["std_levers"]:
        L.append("| %s | %d | %s |" % (name, saved, note))
    L.append("")
    std_total = t_tot - sum(x[1] for x in rep["std_levers"])
    L.append("std estimate if all levers applied: %d tris (hi total %d → −%d). Draws are unchanged by "
             "count cuts under the static merge; dropping a whole asset/kit type is the only draw-saving cut."
             % (std_total, t_tot, sum(x[1] for x in rep["std_levers"])))
    L.append("")
    # 5 vram
    v = rep["vram"]
    L.append("## 5. VRAM (measured GLBs only)")
    L.append("")
    L.append("| item | estimate | notes |")
    L.append("|---|---:|---|")
    L.append("| R8 GLB bytes | %.2f MB | 8 GLBs geometry + indices + UV + embedded images |" % v["glb_mb"])
    L.append("| R8 textures uncompressed RGBA incl. mips | %.2f MB | Σ px×4 B × 4/3 |" % v["tex_mb"])
    L.append("| R7 existing GLB bytes (reference) | %.2f MB | unchanged |" % v["r7_glb_mb"])
    L.append("| R7 existing textures incl. mips (reference) | %.2f MB | unchanged |" % v["r7_tex_mb"])
    L.append("| **R8 added GPU memory** | **≈ %.1f MB** | GLB bytes + textures |" % (v["glb_mb"] + v["tex_mb"]))
    L.append("")
    L.append("## 6. Status vs budgets")
    L.append("")
    n_unknown = len(rep["assembly"].get("unknown") or [])
    ok_t = t_new <= 180000 and t_tot <= 500000 and n_unknown == 0
    ok_d = len(d["added_sigs"]) <= 24 and d["total_static_all"] <= 85
    ok_g = s["glb_present"] == 8 and s["glb_budget_fail"] == 0
    def vd(cond):
        if not cond:
            return "FAIL/OVER"
        if n_unknown:
            return "PENDING (%d instances unmeasured)" % n_unknown
        return "PASS"
    L.append("| gate | value | budget | verdict |")
    L.append("|---|---:|---|---|")
    L.append("| R8 GLBs present & within per-GLB budget | %d/8, %d fail | 8/8, 0 fail | %s |" % (
        s["glb_present"], s["glb_budget_fail"], ("PASS" if ok_g else "PENDING") if s["glb_present"] < 8 else ("PASS" if ok_g else "FAIL")))
    L.append("| NEW resident tris | %d | ≤180000 | %s |" % (t_new, vd(t_new <= 180000)))
    L.append("| hi total resident tris | %d | ≤500000 | %s |" % (t_tot, vd(t_tot <= 500000)))
    d_pend = " (PENDING: %d GLBs unmeasured)" % (8 - s["glb_present"]) if s["glb_present"] < 8 else ""
    L.append("| NEW draws (static-merge model) | %d | ≤24 | %s%s |" % (
        len(d["added_sigs"]), "PASS" if len(d["added_sigs"]) <= 24 else "FAIL", d_pend))
    L.append("| hi total draws (static-merge model) | %d | ≤85 | %s%s |" % (
        d["total_static_all"], "PASS" if d["total_static_all"] <= 85 else "FAIL", d_pend))
    L.append("")
    L.append("Node-cap / brief checks: see §1 (kit caps) and `out/verify_round8.py` (brief bbox checks).")
    L.append("")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="R8 perf / budget collector (m15)")
    ap.add_argument("--src", default=None)
    ap.add_argument("--glb-dir", action="append", default=[])
    ap.add_argument("--r8-plan", default=G.R8_PLAN)
    ap.add_argument("--provisional", action="store_true", help="force brief-literal provisional placement")
    ap.add_argument("--json", default=os.path.join(MYDIR, "audits", "perf_r8.json"))
    ap.add_argument("--md", default=os.path.join(HERE, "PERF-BUDGET-R8.md"))
    ap.add_argument("--no-write-md", action="store_true")
    a = ap.parse_args()
    paths = locate_r8_glbs(a.src, a.glb_dir)
    glbs = {}
    for n in R8_ORDER:
        if n in paths:
            try:
                glbs[n] = measure_glb(paths[n])
            except Exception as e:  # noqa: BLE001
                glbs[n] = None
    r7m = {}
    for n, p in r7_glbs().items():
        try:
            r7m[n] = measure_glb(p)
        except Exception:  # noqa: BLE001
            pass
    # plan
    provisional = False
    plan = None
    plan_rel = None
    if not a.provisional and os.path.isfile(a.r8_plan):
        plan = json.load(open(a.r8_plan, encoding="utf8"))
        plan_rel = os.path.relpath(a.r8_plan, REPO)
    else:
        plan = G.provisional_plan(); provisional = True; plan_rel = "PROVISIONAL brief-literal (m12 round8_plan.json missing)"
    # measurement map for assembly: R8 member GLBs + R7 public/assets GLBs
    meas = {}
    meas.update(r7m)
    for n, m in glbs.items():
        if m:
            meas[n] = m
    dropped = plan.get("droppedSkyline") or []
    asm = assembly(plan, meas, dropped)
    if asm["base_tris"] == 0:
        # the m12 plan only lists the R8 additions -> add the measured R7 plan base (98 instances)
        r7plan = json.load(open(G.R7_PLAN, encoding="utf8"))
        base, saved, unk = r7_base_from_plan(r7plan, r7m, dropped)
        asm["base_tris"] = base
        asm["total"] = asm["new_tris"] + base
        asm["skyline_saved"] = saved
        asm["base_source"] = "R7 plan (%d instances measured from public/assets)" % len(r7plan.get("instances", []))
    else:
        asm["base_source"] = "m12 plan R7 instances"
    dm = draw_model(glbs, r7m, plan, dropped)
    levers = std_levers(plan, meas, asm)
    fit = fit_scenarios(plan, glbs, asm)
    # kit caps
    caps = []
    for asset, spec in KIT_CAPS.items():
        m = glbs.get(asset)
        if not m:
            continue
        for node, lim in (spec.get("nodes") or {}).items():
            v = m["nodeTris"].get(node, 0)
            caps.append(dict(asset=asset, check="%s tris" % node, value=v, limit=lim, ok=v <= lim and v > 0))
        if "total" in spec:
            caps.append(dict(asset=asset, check="kit total tris", value=m["tris"], limit=spec["total"],
                             ok=m["tris"] <= spec["total"]))
    vram = dict(
        glb_mb=round(sum(m["kb"] for m in glbs.values() if m) / 1024.0, 2),
        tex_mb=round(sum(m["texMB"] for m in glbs.values() if m) * 4.0 / 3.0, 2),
        r7_glb_mb=round(sum(m["kb"] for m in r7m.values()) / 1024.0, 2),
        r7_tex_mb=round(sum(m["texMB"] for m in r7m.values()) * 4.0 / 3.0, 2),
    )
    rep = dict(schema="rsb.perf_r8/v1", glbs=glbs, plan=plan_rel, provisional=provisional,
               measurement_paths={k: os.path.relpath(v, REPO) for k, v in sorted(paths.items())},
               assembly=asm, draw_model=dm, std_levers=levers, kit_caps=caps, vram=vram,
               ceiling=ceiling_scenarios(glbs), fit=fit,
               summary=dict(glb_present=len(glbs), glb_budget_fail=sum(1 for m in glbs.values() if m and not m["budget_ok"]),
                            new_tris=asm["new_tris"], total=asm["total"],
                            new_draws_static_all=len(dm["added_sigs"]),
                            total_draws_static_all=dm["total_static_all"]))
    with open(a.json, "w", encoding="utf8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1); f.write("\n")
    if not a.no_write_md:
        with open(a.md, "w", encoding="utf8") as f:
            f.write(build_md(rep))
    print("GLBs measured: %d/8 (budget fail %d)" % (len(glbs), rep["summary"]["glb_budget_fail"]))
    for n in R8_ORDER:
        m = glbs.get(n)
        if m:
            print("  %-15s tris=%5d verts=%5d KB=%5.0f mats=%2d res=%4d tex=%.2fMB %s nodeTris=%s" % (
                n, m["tris"], m["verts"], m["kb"], m["mats"], m["maxRes"], m["texMB"],
                "PASS" if m["budget_ok"] else "FAIL " + ",".join(m["budget_fail"]),
                ",".join("%s:%d" % (k, v) for k, v in sorted(m["nodeTris"].items()))))
    print("plan=%s%s" % (plan_rel, " PROVISIONAL" if provisional else ""))
    print("assembly: new=%d base=%d total=%d" % (asm["new_tris"], asm["base_tris"], asm["total"]))
    print("draws: new sigs=%d (%s) total_static_all=%d" % (len(dm["added_sigs"]), ", ".join(dm["added_sigs"]), dm["total_static_all"]))
    print("std levers: " + " | ".join("%s: -%d" % (n, s) for n, s, _ in levers))
    print("wrote", a.json, a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
