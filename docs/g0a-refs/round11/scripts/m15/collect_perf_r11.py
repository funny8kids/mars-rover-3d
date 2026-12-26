#!/usr/bin/env python3
"""collect_perf_r11.py — RED STARBASE Round 11 performance budget / model / VRAM report (m15).

Reads the R10 contract snapshot (out/baseline_r10_contract.json), the live member deliverables
(or --src integrated files) through the same headless probes verify_round11.py uses, and writes
out/PERF-BUDGET-R11.md (deterministic, no timestamps).
Usage:
  python3 .ultramath/smy3piz6g/m15/out/collect_perf_r11.py [--swarm DIR] [--src public/assets] [--json PATH]
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SWARM = os.path.dirname(os.path.dirname(HERE))


def load_verify():
    spec = importlib.util.spec_from_file_location("verify_round11", os.path.join(HERE, "verify_round11.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# R10 final measured baseline (docs/g0a-refs/round10/audits/perf_r10.json + REPORT.md).
R10 = dict(
    mega_hi=dict(draws=65, tris=536969, verts=550417, instances=140, anchors=90, showMounts=41),
    mega_std=dict(draws=56, tris=439671, instances=123, anchors=76, showMounts=32),
    fx_hi=dict(draws=20, tris=18836),
    fx_std=dict(draws=20, tris=17214),
    total_hi=dict(draws=85, tris=555805),
    total_std=dict(draws=76, tris=456885),
    glb=dict(name="mega_sky_crown", tris=12724, verts=17686, kb=650, mats=10, images=0, prims=28),
)


def gather(swarm, node, repo, V, integrated=None):
    find = {}
    if integrated:
        for mem in V.JS_ORDER:
            p = os.path.join(repo, V.JS_BY_MEMBER[mem]["src"])
            if not os.path.isfile(p):
                hits = [q for q in __import__("glob").glob(os.path.join(repo, "src", "**", V.JS_BY_MEMBER[mem]["file"]), recursive=True)]
                p = hits[0] if hits else None
            find[mem] = p
    else:
        find = {mem: V.find_member_file(swarm, mem, V.JS_BY_MEMBER[mem]["file"]) for mem in V.JS_ORDER}
    recs = V.run_probe([p for p in find.values() if p], node, repo) if node else {}
    need = [(mem, find[mem], V.JS_BY_MEMBER[mem]) for mem in V.JS_ORDER
            if find[mem] and V.JS_BY_MEMBER[mem].get("baseline")
            and not (recs.get(V.JS_BY_MEMBER[mem]["file"]) or {}).get("ok")]
    if need and node:
        stage, staged = V.build_member_stage([(V.JS_BY_MEMBER[mem]["baseline"], find[mem]) for mem, _p, _m in need], repo)
        try:
            if staged:
                srecs = V.run_probe(list(staged.values()), node, repo)
                for mem, _p, mod in need:
                    rec = srecs.get(mod["file"])
                    if rec and rec.get("ok"):
                        recs[mod["file"]] = rec
        finally:
            try:
                import shutil
                shutil.rmtree(stage)
            except OSError:
                pass
    sb_p = os.path.join(repo, "src", "fx", "show_beams.js")
    if node and os.path.isfile(sb_p) and not (recs.get("show_beams.js") or {}).get("ok"):
        r = V.run_probe([sb_p], node, repo)
        if r.get("show_beams.js"):
            recs["show_beams.js"] = r["show_beams.js"]
    return find, recs


def fmt_counts(rec):
    if not rec or not rec.get("ok"):
        return None
    c = rec.get("counts") or {}
    ds = [x for x in (c.get("draws"), c.get("activeDraws"), c.get("maxDraws")) if isinstance(x, (int, float))]
    ts = [x for x in (c.get("tris"), c.get("maxTris")) if isinstance(x, (int, float))]
    return (int(max(ds)) if ds else 0), (int(max(ts)) if ts else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--swarm", default=SWARM)
    ap.add_argument("--src", default=None, help="integrated assets dir (e.g. public/assets)")
    ap.add_argument("--out", default=os.path.join(HERE, "PERF-BUDGET-R11.md"))
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    swarm = os.path.abspath(a.swarm)
    V = load_verify()
    node = V.find_node(REPO)
    base, base_ok = V.load_baseline(REPO)
    data = {"schema": "rsb.round11_perf/v1", "baseline_loaded": base_ok, "mode": "integrated" if a.src else "member"}
    T = V.TARGETS

    assets_dir = os.path.join(REPO, "public", "assets")
    crown = os.path.join(assets_dir, "mega_sky_crown.glb")
    crown = crown if os.path.isfile(crown) else V.locate_member_glb(swarm, "mega_sky_crown", "m12")
    if a.src:
        kit = os.path.join(REPO, "public", "assets", V.GLB_NAME + ".glb")
        kit = kit if os.path.isfile(kit) else V.locate_member_glb(swarm, V.GLB_NAME)
    else:
        kit = V.locate_member_glb(swarm, V.GLB_NAME)
        p = os.path.join(assets_dir, V.GLB_NAME + ".glb")
        kit = kit or (p if os.path.isfile(p) else None)
    glb = V.verify_glb(V.GLB_NAME, kit, REPO, swarm, allow_missing_audit=False) if kit else None
    data["glb"] = glb

    found, recs = gather(swarm, node, REPO, V, integrated=bool(a.src))
    mg = found.get("m2")
    hi = V.run_megacity_probe(mg, assets_dir, crown, kit, "hi", node, REPO) if mg and node else {"ok": False}
    std = V.run_megacity_probe(mg, assets_dir, crown, kit, "std", node, REPO) if mg and node else {"ok": False}

    kit_tris = 0; kit_draws = 0
    if glb and glb.get("found"):
        kit_tris = glb["info"].get("tris", 0); kit_draws = glb["info"].get("prims", 0)
    bak = hi.get("byAssetKit") or None if hi.get("ok") else None
    kit_in_mega = bool(bak and (bak.get("placed") or bak.get("ok") is True))
    kt = 0 if kit_in_mega else kit_tris
    kd = 0 if kit_in_mega else kit_draws
    fxh_d, fxh_t, fxh_parts = V.fx_budget(recs, "hi", kt, kd, kit_in_mega)
    fxs_d, fxs_t, fxs_parts = V.fx_budget(recs, "std", kt, kd, kit_in_mega)
    data.update(dict(hi=hi, std=std, fx_hi=[fxh_d, fxh_t], fx_std=[fxs_d, fxs_t],
                     kit_in_megacity=kit_in_mega, kit_tris=kit_tris, kit_prims=kit_draws))
    fw = fmt_counts(recs.get("fireworks.js")) or V.FIREWORKS_FALLBACK
    data["fireworks"] = dict(draws=fw[0], tris=fw[1])

    L = []
    A = L.append
    A("# PERF-BUDGET-R11 — RED STARBASE Round 11 「盛典终章 · 天际线平衡 + 烟花盛典」 (m15)")
    A("")
    A("Generated by `python3 .ultramath/smy3piz6g/m15/out/collect_perf_r11.py` (%s mode; deterministic, reads" % data["mode"])
    A("the live member deliverables through the headless probes `out/runtime_probe.mjs` / `out/megacity_probe.mjs`).")
    A("Baseline snapshot: `out/baseline_r10_contract.json` (R10 tree `%s`)." % ((base.get("gitHead") or "?")[:12]))
    A("")
    A("## 0. Round 11 budgets (success criteria + WP)")
    A("")
    A("| 项 | R10 实测 | R11 预算 / 目标 |")
    A("|---|---:|---|")
    A("| megacity hi draws | %d | **≤ 65**（m2 WP：≤ 60 更好） |" % R10["mega_hi"]["draws"])
    A("| megacity hi tris | %s | **≤ 540,000**（m2 WP：≤ 520,000 更好） |" % format(R10["mega_hi"]["tris"], ","))
    A("| hi 总 tris（megacity + FX + 烟花 + 套件） | %s | **≤ 590,000** |" % format(R10["total_hi"]["tris"], ","))
    A("| std 总 draws | %d | **≤ 95** |" % R10["total_std"]["draws"])
    A("| std 总 tris | %s | **≤ 470,000** |" % format(R10["total_std"]["tris"], ","))
    A("| 140 实例 / layoutHash | 140 / `f886802a…` | **不变**（R8/R9 指纹不变） |")
    A("| m12 mega_festival_kit | — | 3 节点；合计 **≤ 8,000 tris**；≤ 8 共享调色板材质；0 贴图；≥6 预览；双构建 sha 一致 |")
    A("| m4 fireworks（新） | — | **1–2 draws / ≤ 8,000 tris** / 0 贴图 / 零分配 / 确定性；白昼隐藏 |")
    A("| m9 wet_ground v3 | 1 draw / 4,608 tris | 1 draw / ≤ 5,000 tris / 0 贴图 |")
    A("| m11 thunder v3 | 3 draws / 1,664 tris | ≤ 3 draws / ≤ 6,000 tris |")
    A("| m7 sky v5 | 1 draw / fbm 17 sites | 1 draw；fbm ≤ +2 |")
    A("| m8 sky_holo v4 | 6 draws / 1,954 tris | 4–6 draws / ≤ 3,000 tris |")
    A("| m10 neon_life v5 | 4 draws / 2,768 tris | ≤ 4 draws / ≤ 3,000 tris |")
    A("| m3 post v5 | 16 `texture2D(` taps | FINAL taps ≤ +2（≤ 18）；无新 pass |")
    A("| m1 / m2 / m5 / m6 | 0 GPU draws | 0 新增 draws（lights/fog/tune/director/WebAudio） |")
    A("")
    A("## 1. R10 → R11 headroom arithmetic")
    A("")
    A("- hi megacity headroom at ≤ 540,000 (from R10 %s): **%d tris**; stretch ≤ 520,000 needs a −%d tris cut." % (
        format(R10["mega_hi"]["tris"], ","), T["hi_mega_tris_max"] - R10["mega_hi"]["tris"],
        R10["mega_hi"]["tris"] - T["hi_mega_tris_stretch"]))
    A("- hi total headroom at ≤ 590,000 (from R10 %s): **%d tris** → fireworks (%d) + kit (%d) + FX drift fits%s." % (
        format(R10["total_hi"]["tris"], ","), T["hi_total_tris_max"] - R10["total_hi"]["tris"],
        T["fireworks_tris_max"], T["kit_tris_max"],
        "" if T["hi_total_tris_max"] - R10["total_hi"]["tris"] >= T["fireworks_tris_max"] + T["kit_tris_max"]
        else " ONLY if m2 shaves tris"))
    A("- std total headroom at ≤ 470,000 (from R10 %s): **%d tris** for fireworks + kit (R10 FX already counted)." % (
        format(R10["total_std"]["tris"], ","), T["std_total_tris_max"] - R10["total_std"]["tris"]))
    A("  With kit = %d tris separate, fireworks must be ≤ %d tris — or m2 must shave the difference from std." % (
        kit_tris or T["kit_tris_max"],
        max(0, T["std_total_tris_max"] - R10["total_std"]["tris"] - (kit_tris or T["kit_tris_max"]))))
    if kit_in_mega:
        A("  NOTE: megacity currently loads mega_festival_kit (byAssetKit placed) → its tris are inside megacity hi/std.")
    else:
        A("  Kit is a separate 3-node asset (not merged in megacity stats) → counted as its own FX/kit line.")
    A("")
    A("## 2. m12 `mega_festival_kit.glb` budget gate")
    A("")
    if glb and glb.get("found"):
        gi = glb["info"]
        A("| asset | mem | tris | verts | KB | mats | img | maxRes | prims | node tris | 判定 |")
        A("|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|")
        A("| %s | m12 | %d | %d | %.0f | %d | %d | %d | %d | %s | %s |" % (
            V.GLB_NAME, gi.get("tris", 0), gi.get("verts", 0), gi.get("kb", 0), gi.get("mats", 0),
            gi.get("images", 0), gi.get("maxRes", 0), gi.get("prims", 0),
            ", ".join("%s:%d" % (k, v) for k, v in sorted((gi.get("nodeTris") or {}).items())),
            "PASS" if glb["pass_"] else "FAIL"))
        A("")
        A("- checks: " + " · ".join("%s=%s" % (k, "PASS" if v["pass_"] else "FAIL") for k, v in glb["checks"].items()))
        A("- palette: %s" % ", ".join(gi.get("matNames", [])))
        A("- sha256: `%s` · %d bytes" % (gi.get("sha256", "")[:16], gi.get("bytes", 0)))
        if gi.get("bbox"):
            A("")
            A("| node | tris / soft cap | bbox min → max (m) |")
            A("|---|---:|---|")
            for nd in V.GLB_NODES:
                b = gi["bbox"].get(nd)
                if b:
                    A("| %s | %d / %d | [%.2f, %.2f, %.2f] → [%.2f, %.2f, %.2f] |" % (
                        nd, gi["nodeTris"].get(nd, 0), V.GLB_TRIS_CAP, b[0], b[1], b[2], b[3], b[4], b[5]))
        if glb.get("warnings"):
            A("- warnings: " + "; ".join(glb["warnings"]))
    else:
        A("PENDING — `mega_festival_kit.glb` not found in the swarm/member tree.")
    A("")
    A("## 3. megacity v6 — live assembly probe (17 R7/R8 GLBs + mega_show_arrays + mega_sky_crown ± kit)")
    A("")
    A("| 项 | R10 实测（probe） | R11 实测（probe） | 预算 | 判定 |")
    A("|---|---:|---:|---:|---|")
    if hi.get("ok"):
        hd, ht = hi["draws"], hi["tris"]
        hi_tot = ht + fxh_t
        A("| megacity hi draws | %d | **%d** | ≤ %d（stretch ≤ %d %s） | %s |" % (
            R10["mega_hi"]["draws"], hd, T["hi_mega_draws_max"], T["hi_mega_draws_stretch"],
            "met" if hd <= T["hi_mega_draws_stretch"] else "not met",
            "PASS" if hd <= T["hi_mega_draws_max"] else "FAIL"))
        A("| megacity hi tris | %s | **%s** | ≤ %s（stretch ≤ %s %s） | %s |" % (
            format(R10["mega_hi"]["tris"], ","), format(ht, ","), format(T["hi_mega_tris_max"], ","),
            format(T["hi_mega_tris_stretch"], ","), "met" if ht <= T["hi_mega_tris_stretch"] else "not met",
            "PASS" if ht <= T["hi_mega_tris_max"] else "FAIL"))
        A("| megacity hi verts | %s | %s | — | INFO |" % (format(R10["mega_hi"]["verts"], ","), format(hi.get("verts", 0), ",")))
        A("| megacity hi instances | %d | %d | 140 不变 | %s |" % (
            R10["mega_hi"]["instances"], hi.get("instances", 0), "PASS" if hi.get("instances") == 140 else "FAIL"))
        A("| megacity hi anchors | %d | %d | ≥ 76 | %s |" % (
            R10["mega_hi"]["anchors"], hi.get("anchors", 0), "PASS" if (hi.get("anchors") or 0) >= 76 else "FAIL"))
        A("| showMounts | 41 | %s (crown %s) | 27 + 14 crown | %s |" % (
            hi.get("showMounts"), hi.get("showMountCrownCount"),
            "PASS" if hi.get("showMounts") == 41 and hi.get("showMountCrownCount") == 14 else "FAIL"))
        A("| hi 总 tris（megacity + FX + 烟花 + 套件） | %s | **%s** | ≤ %s | %s |" % (
            format(R10["total_hi"]["tris"], ","), format(hi_tot, ","), format(T["hi_total_tris_max"], ","),
            "PASS" if hi_tot <= T["hi_total_tris_max"] else "FAIL"))
        A("| FX hi draws / tris | %d / %s | %d / %s | — | INFO |" % (
            R10["fx_hi"]["draws"], format(R10["fx_hi"]["tris"], ","), fxh_d, format(fxh_t, ",")))
        A("| hi 总 draws（megacity + FX） | %d | %d | — | INFO |" % (R10["total_hi"]["draws"], hd + fxh_d))
    else:
        A("| megacity hi probe | — | %s | — | PENDING |" % str(hi.get("error", "missing"))[:120])
    if std.get("ok"):
        sdt, stt = std["draws"] + fxs_d, std["tris"] + fxs_t
        A("| megacity std draws | %d | %d | — | INFO |" % (R10["mega_std"]["draws"], std["draws"]))
        A("| megacity std tris | %s | %s | — | INFO |" % (format(R10["mega_std"]["tris"], ","), format(std["tris"], ",")))
        A("| megacity std instances / anchors | 123 / 76 | %s / %s | — | INFO |" % (std.get("instances"), std.get("anchors")))
        A("| std 总 draws | %d | **%d** | ≤ %d | %s |" % (
            R10["total_std"]["draws"], sdt, T["std_total_draws_max"],
            "PASS" if sdt <= T["std_total_draws_max"] else "FAIL"))
        A("| std 总 tris | %s | **%s** | ≤ %s | %s |" % (
            format(R10["total_std"]["tris"], ","), format(stt, ","), format(T["std_total_tris_max"], ","),
            "PASS" if stt <= T["std_total_tris_max"] else "FAIL"))
        A("| FX std draws / tris | %d / %s | %d / %s | — | INFO |" % (
            R10["fx_std"]["draws"], format(R10["fx_std"]["tris"], ","), fxs_d, format(fxs_t, ",")))
    else:
        A("| std probe | — | %s | — | PENDING |" % str(std.get("error", "missing"))[:120])
    if hi.get("ok"):
        A("")
        A("- hi drawsByGroup: `%s`" % json.dumps(hi.get("drawsByGroup"), sort_keys=True))
        A("- hi materialCount: %s · materialGroups: `%s`" % (hi.get("materialCount"), json.dumps(hi.get("materialGroups"), sort_keys=True)))
        A("- stats.crown: `%s`" % json.dumps(hi.get("crown"), sort_keys=True))
        A("- stats.showArrays: `%s`" % json.dumps(hi.get("showArrays"), sort_keys=True))
        A("- byAssetKit: `%s` · tune: `%s`" % (json.dumps(bak), json.dumps(hi.get("tune"), sort_keys=True)[:240]))
        A("- missing assets: `%s`" % json.dumps(hi.get("missing")))
    A("")
    A("## 4. Per-module FX budget (R11 probe counts)")
    A("")
    A("| module | R10 measured | R11 budget | R11 probe counts | verdict |")
    A("|---|---|---|---|---|")
    rows = [
        ("m9 wet_ground.js v3", "1 draw / 4,608 tris", "1 draw / ≤5,000 tris / 0 tex", "wet_ground.js"),
        ("m11 thunder_lightning.js v3", "3 draws / 1,664 tris", "≤3 draws / ≤6,000 tris", "thunder_lightning.js"),
        ("m7 sky.js v5", "1 draw / fbm 17 sites", "1 draw / fbm +≤2", None),
        ("m10 neon_life.js v5", "4 draws / 2,768 tris", "≤4 draws / ≤3,000 tris", "neon_life.js"),
        ("m8 sky_holo.js v4", "6 draws / 1,954 tris", "4–6 draws / ≤3,000 tris", "sky_holo.js"),
        ("m4 fireworks.js（新）", "—", "1–2 draws / ≤8,000 tris / 0 tex / day hidden", "fireworks.js"),
        ("m12 mega_festival_kit（新）", "—", "3 nodes / ≤8,000 tris / ≤8 mats / 0 tex", None),
        ("show_beams.js（R10，不变）", "1 draw / 2,056 tris", "unchanged", "show_beams.js"),
        ("m1 environment.js v5", "0 draws", "0 draws; tune superset; 24-pt bit-identical", None),
        ("m2 megacity.js v6", "65 draws / 536,969 tris", "≤65 draws / ≤540,000 tris (stretch ≤60 / ≤520,000)", "megacity.js"),
        ("m3 post.js v5", "16 texture2D( taps", "≤+2 FINAL taps; no new pass", "post.js"),
        ("m5 night_show.js v3", "0 draws", "fireworks director + burst cue", "night_show.js"),
        ("m6 night_audio.js v3", "0 GPU draws", "fixed node graph; no AudioContext no-op", "night_audio.js"),
    ]
    for label, r10v, bud, key in rows:
        if key is None:
            A("| %s | %s | %s | — | INFO |" % (label, r10v, bud))
            continue
        rec = recs.get(key)
        fc = fmt_counts(rec) if rec and rec.get("ok") else None
        if key == "megacity.js":
            if hi.get("ok"):
                A("| %s | %s | %s | hi %d / %s | %s |" % (
                    label, r10v, bud, hi["draws"], format(hi["tris"], ","),
                    "PASS" if hi["draws"] <= T["hi_mega_draws_max"] and hi["tris"] <= T["hi_mega_tris_max"] else "FAIL"))
            else:
                A("| %s | %s | %s | PENDING | — |" % (label, r10v, bud))
            continue
        if key == "post.js":
            cur = (rec or {}).get("curves") or {}
            A("| %s | %s | %s | %s | INFO |" % (
                label, r10v, bud,
                ", ".join("%s=%s" % (k, cur.get(k)) for k in ("cyberAnamorphicStrength", "cyberAnaThreshold",
                                                              "cyberStarburstAmount", "cyberChromaticAmount")[:4]) if cur else "PENDING"))
            continue
        if fc:
            A("| %s | %s | %s | %d draws / %d tris | INFO |" % (label, r10v, bud, fc[0], fc[1]))
        else:
            A("| %s | %s | %s | PENDING | — |" % (label, r10v, bud))
    A("")
    A("FX budget used for the totals above (live counts, WP caps as fallback):")
    A("")
    A("- hi: %d draws / %s tris = %s" % (fxh_d, format(fxh_t, ","), "; ".join(fxh_parts)))
    A("- std: %d draws / %s tris = %s" % (fxs_d, format(fxs_t, ","), "; ".join(fxs_parts)))
    A("")
    A("### Fireworks (m4) budget")
    A("")
    A("- probe counts: **%d draws / %d tris** (cap 1–2 draws / ≤8,000 tris) · textures: %s"% (
        fw[0], fw[1], "none" if not (recs.get("fireworks.js") or {}).get("hasMap") else "PRESENT"))
    A("")
    A("### Festival kit (m12) budget")
    A("")
    A("- GLB: **%d tris / %d verts / %d prims / %d mats / %d images** (cap ≤8,000 tris / ≤8 mats / 0 tex)" % (
        kit_tris or 0, (glb or {}).get("info", {}).get("verts", 0) if glb else 0, kit_draws or 0,
        (glb or {}).get("info", {}).get("mats", 0) if glb else 0,
        (glb or {}).get("info", {}).get("images", 0) if glb else 0))
    A("- placement: %s" % ("inside megacity asset set (byAssetKit)" if kit_in_mega
                            else "separate mount (adds its prims as draws and tris to the totals)"))
    A("")
    A("## 5. CPU model (per-frame work)")
    A("")
    A("| system | per-frame work | cost class |")
    A("|---|---|---|")
    A("| m5 night_show v3 | O(materials) walk, zero allocation, 3-program table + fireworks launch schedule (scalar table lookups) | negligible |")
    A("| m4 fireworks | 1–2 additive draws, CPU side only writes uniforms/attributes; deterministic elapsed-based | small |")
    A("| m9 wet_ground v3 | uniforms only; re-sample on camera move; setShow writes uniforms | event-driven |")
    A("| m11 thunder v3 | O(1) scheduler; buffers rewritten on strike only | negligible |")
    A("| m6 night_audio v3 | AudioParam writes only, fixed node graph, no node creation in update | negligible |")
    A("| m3 post v5 | ≤2 extra procedural texture2D taps inside FINAL, no new pass / render target | 1–2 fill-rate samples |")
    A("| m7 sky v5 | fbm call sites +≤2, same 1 draw | small |")
    A("| m8 sky_holo v4 | 4–6 draws, ≤3,000 tris | small |")
    A("| m10 neon_life v5 | ≤4 draws / ≤3,000 tris, finer LOD | small |")
    A("| m2 megacity v6 | night glow budget = material emissiveIntensity writes (no new draws); fewer tris/draws | improved |")
    A("")
    A("## 6. VRAM (added GPU memory)")
    A("")
    A("| item | estimate | notes |")
    A("|---|---:|---|")
    if glb and glb.get("found"):
        gi = glb["info"]
        A("| mega_festival_kit.glb bytes | %.0f KB (%.2f MB) | geometry+indices, %d images |" % (
            gi.get("kb", 0), gi.get("kb", 0) / 1024.0, gi.get("images", 0)))
        A("| mega_festival_kit textures | 0.00 MB | maxRes %d px |" % gi.get("maxRes", 0))
    else:
        A("| mega_festival_kit.glb | PENDING | — |")
    A("| fireworks buffers | <0.5 MB | trails + shell points, 1–2 draws, procedural shader |")
    A("| post v5 | 0 | procedural taps in FINAL, no new render target |")
    A("| megacity v6 night budget | 0 | emissiveIntensity uniform/material writes only |")
    A("| R10 assets (unchanged) | 650 KB crown | 0 textures |")
    A("")
    A("## 7. Status vs budgets")
    A("")
    A("| gate | value | budget | verdict |")
    A("|---|---:|---|---|")
    if glb and glb.get("found"):
        A("| mega_festival_kit kit tris | %d | ≤ %d | %s |" % (
            glb["info"].get("tris", 0), T["kit_tris_max"],
            "PASS" if glb["info"].get("tris", 0) <= T["kit_tris_max"] else "FAIL"))
        A("| mega_festival_kit materials | %d | ≤ %d | %s |" % (
            glb["info"].get("mats", 0), T["kit_mats_max"],
            "PASS" if glb["info"].get("mats", 0) <= T["kit_mats_max"] else "FAIL"))
    else:
        A("| mega_festival_kit | — | ≤ 8,000 tris / ≤ 8 mats | PENDING |")
    A("| fireworks draws / tris | %d / %d | 1–2 / ≤ 8,000 | %s |" % (
        fw[0], fw[1], "PASS" if 1 <= fw[0] <= 2 and fw[1] <= 8000 else "FAIL"))
    if hi.get("ok"):
        A("| megacity hi draws | %d | ≤ 65 (stretch ≤ 60) | %s |" % (
            hi["draws"], "PASS" if hi["draws"] <= T["hi_mega_draws_max"] else "FAIL"))
        A("| megacity hi tris | %s | ≤ 540,000 (stretch ≤ 520,000) | %s |" % (
            format(hi["tris"], ","), "PASS" if hi["tris"] <= T["hi_mega_tris_max"] else "FAIL"))
        A("| hi total tris | %s | ≤ 590,000 | %s |" % (
            format(hi["tris"] + fxh_t, ","), "PASS" if hi["tris"] + fxh_t <= T["hi_total_tris_max"] else "FAIL"))
    else:
        A("| megacity hi probe | — | ≤ 65 / ≤ 540,000 | PENDING |")
    if std.get("ok"):
        A("| std total draws | %d | ≤ 95 | %s |" % (
            std["draws"] + fxs_d, "PASS" if std["draws"] + fxs_d <= T["std_total_draws_max"] else "FAIL"))
        A("| std total tris | %s | ≤ 470,000 | %s |" % (
            format(std["tris"] + fxs_t, ","), "PASS" if std["tris"] + fxs_t <= T["std_total_tris_max"] else "FAIL"))
    else:
        A("| std probe | — | ≤ 95 / ≤ 470,000 | PENDING |")
    A("| layoutHash f886802a… / 140 instances | %s / %s | unchanged | %s |" % (
        "ok" if (hi.get("ok") and hi.get("instances") == 140) else "?",
        hi.get("instances") if hi.get("ok") else "?",
        "PASS" if (hi.get("ok") and hi.get("instances") == 140) else "PENDING"))
    A("")
    A("## 8. Risks / notes")
    A("")
    A("- `std` totals use live FX probe counts where a module is delivered and the WP cap otherwise; re-run after every member delivery (`bash out/refresh_all.sh`).")
    A("- hi totals count neon_weather at its R10 measured 4 draws / 5,786 tris (unchanged) and the sky dome at 1 draw.")
    A("- If megacity keeps `mega_festival_kit` in MEGACITY_ASSETS, its tris move into the megacity hi/std numbers and the ≤540,000 / ≤520,000 gates tighten by the kit size.")
    A("- R10 crown kit stays 12,724 tris / 28 prims inside megacity's static batches (unchanged).")
    A("")
    with open(a.out, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("wrote %s (%d lines)" % (a.out, len(L)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
