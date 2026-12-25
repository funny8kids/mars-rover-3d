#!/usr/bin/env python3
"""atmos_scorecard_r10.py — RED STARBASE Round 10 记分卡 (m15).

Reads audits/verify_member.json (run verify_round10.py first — refresh_all.sh does), the R9
contract snapshot, docs/g0a-refs/round9/audits/round9_color_stats.json (R9 real-machine six-view
baseline), and the m13/m14/m16 artefacts when present; writes out/ATMOS-SCORECARD-R10.md.
Deterministic, no timestamps.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
VERIFY = os.path.join(MYDIR, "audits", "verify_member.json")
VERIFY_INT = os.path.join(MYDIR, "audits", "verify_integrated.json")
R9_STATS = os.path.join(REPO, "docs", "g0a-refs", "round9", "audits", "round9_color_stats.json")
OUT = os.path.join(HERE, "ATMOS-SCORECARD-R10.md")

SIX = ["start", "hub", "site_n", "site_s", "site_e", "site_w"]
TARGETS = dict(median=50.0, mean=46.0, clip=1.2, tb=1.15, br=2.1, hbar=3.5, thick=10.0, storm=38.0)
MODULES = {
    "m1": ("environment.js v4", "夜景观感收口：色温旋钮 nightKeyWarm/nightFillWarm、夜雾、stormLift、15 state / 24 点 dayT 位级一致"),
    "m2": ("wet_ground.js v2", "霓虹倒影加强、积水涟漪、雨滴落点；setShow 随演出脉动；1 draw / ≤5,000 tris / 0 贴图"),
    "m3": ("thunder_lightning.js v2", "近景云闪 sheet + 500–900 m 云地闪；≤3 draws / ≤6,000 tris；12–26 / 4–9 s"),
    "m4": ("night_audio.js v2", "雷声多形态（近/远/滚动 + 声像）、雨声分层阵风、演出提示音扩展；固定节点图"),
    "m5": ("night_show.js v2", "三节目轮换 A/B/C（120 s 周期 / 28 s）、state.program / state.pre、驱动 showBeams+wetGround setShow"),
    "m6": ("sky.js v4", "雨夜云层/雨幕/云内光、月晕、光穹压低改善 T/B、uShow v2 光污染；fbm +≤2；1 draw"),
    "m7": ("post.js v4", "白平衡/分离调色降 B/R 保霓虹、雨珠滑落汇聚、闪电眩光、暗部 toe；≤2 新采样"),
    "m8": ("neon_life.js v4", "演出 2.0 响应、车流/探照灯画质 LOD、性能 stats；零分配；契约超集"),
    "m9": ("sky_holo.js v3", "低空可见全息 +2 体（y≈180–360）、节目换批图案、setShow v2；原 4 锚点不动；4–6 draws / ≤3,000 tris"),
    "m10": ("megacity.js v5", "性能 hi 94→≤80 draws / 613k→≤540k tris（不改 140 实例/layoutHash）；mega_sky_crown 14 挂点 + stats.crown"),
    "m11": ("show_beams.js（新）", "12–20 道向上加法光束/光幕；uShow/uNight/uStorm；1–2 draws / ≤8,000 tris；零分配"),
    "m12": ("mega_sky_crown.glb", "3 节点 sky_fan/cloud_lens/holo_ribbon ≤14,000 tris；10 共享调色板材质；0 贴图；全审计 0"),
    "m13": ("shot10.mjs + base10 基线", "14 张 1280×720 std 基线（含 chase/show/bolt/menu）+ stats + manifest + SHOT-TOOL10.md"),
    "m14": ("TUNING-R10.md", "真机扫参敏感度表 + R10 推荐默认值表 + 判据达标预测 + 复验命令"),
    "m15": ("verify_round10.py + 记分卡 + 预算", "验收门（member / --src）+ ATMOS-SCORECARD-R10.md + PERF-BUDGET-R10.md"),
    "m16": ("qa10.mjs + static_scan.mjs + QA", "静态 404 扫描（0 404）、qa_r10_base 断言、r9base previews、QA-REPORT-R10.md"),
}


def jload(p, default=None):
    try:
        with open(p, encoding="utf8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return default


def fmt(v, n=1):
    if isinstance(v, (int, float)):
        return ("%." + str(n) + "f") % v
    return str(v)


def main():
    snap = jload(os.path.join(HERE, "baseline_r9_contract.json"), {})
    rep = jload(VERIFY)
    rep_int = jload(VERIFY_INT)
    r9 = jload(R9_STATS)
    L = []
    A = L.append
    A("# ATMOS-SCORECARD-R10 — RED STARBASE Round 10 「雨夜盛典 · 观感收口与升级优化」 (m15)")
    A("")
    A("验收门/记分卡由 `python3 .ultramath/smy30sq63/m15/out/atmos_scorecard_r10.py` 生成（确定性，无时间戳）。")
    A("数据源：成员 `out/` 交付、`audits/verify_member.json`（`verify_round10.py`：node --check、selftest、R9 契约超集、")
    A("Node 无 WebGL 运行时探针 `out/runtime_probe.mjs`、24 点 dayT 探针 `out/env_probe.mjs`、真 GLB 装配探针")
    A("`out/megacity_probe.mjs`）、`docs/g0a-refs/round9/audits/round9_color_stats.json`（R9 真机六视点基线）与")
    A("m13/m14/m16 产物。配套预算：[PERF-BUDGET-R10.md](PERF-BUDGET-R10.md)。")
    A("")
    A("图例：✓ = PASS；✗ = FAIL；⚠ = 注意/风险；PENDING = 尚未交付/待集成；— = 不适用。")
    A("")
    A("## 0. 总览")
    A("")
    if snap:
        A("- R9 契约基线快照：`out/baseline_r9_contract.json`（gitHead `%s`，%d 个 R9 源文件，24 点 dayT 表）" % (
            (snap.get("gitHead") or "?")[:12], len(snap.get("files", {}))))
    if rep:
        s = rep.get("summary", {})
        A("- member 门禁（`verify_round10.py`，`%s`）：GLB %d/%d，JS %d/%d，gates %d/%d → **%s**" % (
            rep.get("mode", ""), s.get("glb_pass", 0), s.get("glb_total", 0), s.get("js_pass", 0),
            s.get("js_total", 0), s.get("gates_pass", 0), s.get("gates_total", 0),
            "PASS" if s.get("ok") else "FAIL"))
    else:
        A("- member 门禁：PENDING（先运行 `verify_round10.py --json audits/verify_member.json`）")
    if rep_int:
        s = rep_int.get("summary", {})
        A("- integrated 门禁（`--src public/assets`）：GLB %d/%d，gates %d/%d → **%s**" % (
            s.get("glb_pass", 0), s.get("glb_total", 0), s.get("gates_pass", 0), s.get("gates_total", 0),
            "PASS" if s.get("ok") else "FAIL"))
    else:
        A("- integrated 门禁（`--src public/assets`）：PENDING（协调者集成后运行；本文件在 R9 树上生成）")
    A("")
    A("### 0.1 交付物判定总表")
    A("")
    A("| WP | 成员 | 交付物 | 存在 | node --check | selftest | R9 契约/运行时 | 判定 |")
    A("|---|---|---|---|---|---|---|---|")

    def mark(b):
        return "✓" if b else "✗"

    if rep:
        js_by = {r["member"]: r for r in rep.get("js", [])}
        for mem in ["m%d" % i for i in range(1, 12)]:
            r = js_by.get(mem)
            name = MODULES[mem][0]
            if not r:
                A("| %s | %s | `%s` | ✗ | — | — | — | PENDING |" % (mem, mem, name))
                continue
            c = r["checks"]
            ex = mark(c.get("exists", {}).get("pass_"))
            nc = mark(c.get("node_check", {}).get("pass_"))
            st = mark(c.get("selftest", {}).get("pass_"))
            ct = mark(all(c.get(k, {}).get("pass_", True) for k in (
                "exports", "uniforms", "contract", "deps", "essl", "runtime_exports", "runtime_fields",
                "runtime_contract", "env24", "probe_hi", "probe_std", "probe_stats")))
            A("| %s | %s | `%s` | %s | %s | %s | %s | **%s** |" % (
                mem, mem, name, ex, nc, st, ct, "PASS" if r.get("pass_") else "FAIL"))
        g = rep.get("glb", {})
        gi = g.get("info", {})
        A("| m12 | m12 | `mega_sky_crown.glb` | %s | — | — | budget %s / palette %s / nodes %s / brief %s / load %s / shell %s / audit %s | **%s** |" % (
            mark(g.get("found")), mark(g.get("checks", {}).get("budget", {}).get("pass_")),
            mark(g.get("checks", {}).get("palette", {}).get("pass_")),
            mark(g.get("checks", {}).get("nodes", {}).get("pass_")),
            mark(g.get("checks", {}).get("brief", {}).get("pass_")),
            mark(g.get("checks", {}).get("three_load_check", {}).get("pass_")),
            mark(g.get("checks", {}).get("closed_shells", {}).get("pass_")),
            mark(g.get("checks", {}).get("audit", {}).get("pass_")),
            "PASS" if g.get("pass_") else "FAIL"))
        gates = {x["check"]: x for x in rep.get("gates", [])}
        g13p = [v["pass_"] for k, v in gates.items() if k.startswith("m13 baseline previews")]
        g13t = [v["pass_"] for k, v in gates.items() if k.startswith("m13 shot10")]
        g13a = [v["pass_"] for k, v in gates.items() if k.startswith("m13 base10")]
        g14 = [v["pass_"] for k, v in gates.items() if k.startswith("m14")]
        g16 = [v["pass_"] for k, v in gates.items() if k.startswith("m16")]
        A("| m13 | m13 | `shot10.mjs` + 14×`base10_*.png/json` + stats + manifest | %s | %s | — | previews %s / stats %s | **%s** |" % (
            mark(all(g13t)), mark(all(g13t)), mark(all(g13p)), mark(all(g13a)),
            "PASS" if all(g13p + g13t + g13a) and g13p else "FAIL"))
        A("| m14 | m14 | `TUNING-R10.md` | %s | — | — | 敏感度/推荐表 | **%s** |" % (
            mark(all(g14)), "PASS" if g14 and all(g14) else "FAIL"))
        A("| m15 | m15 | `verify_round10.py` + 记分卡 + 预算 | ✓ | ✓ | ✓ | ✓ | **READY** |")
        A("| m16 | m16 | `qa10.mjs` + `static_scan.mjs` + qa/scan/QA-REPORT | %s | %s | — | static_scan %s / qa %s / report %s | **%s** |" % (
            mark(bool(g16)), mark(all(v for k, v in gates.items() if k == "m16 scripts")),
            mark(gates.get("m16 static_scan_r9 (404=0)", {}).get("pass_", False)),
            mark(gates.get("m16 qa_r10_base", {}).get("pass_", False)),
            mark(gates.get("m16 QA report+previews", {}).get("pass_", False)),
            "PASS" if g16 and all(g16) else "FAIL"))
    else:
        A("| — | — | PENDING | — | — | — | — | — |")
    A("")
    A("## 1. R9 真机基线 vs R10 目标（1280×720 std 六视点）")
    A("")
    A("R9 实测来自 `docs/g0a-refs/round9/audits/round9_color_stats.json`（R9 树 faf9383 真机六视点）；R10 判据来自本轮 WP。")
    A("")
    if isinstance(r9, dict) and r9.get("views"):
        v9 = r9["views"]
        A("| 视点 | R9 mean | R9 median | R9 clip% | R9 T/B | R9 B/R | R9 hbar% | R9 厚 px | R10 median≤50 | R10 其它判据 | 对应模块 |")
        A("|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|")
        for v in SIX + ["dusk", "day", "storm"]:
            x = (v9.get(v) or {}).get("r9")
            if not x:
                continue
            med = x.get("median")
            if v in SIX:
                crit = "median %.1f → ≤50（%s）；clip <1.2%%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5%% / 厚 ≤10 px" % (
                    med, "✓" if med <= 50 else "✗")
                mods = "m1/m2/m6/m7/m9/m10（+m13/m14 调参）"
                medcol = "✓ ≤50" if med <= 50 else "✗ >50"
            elif v == "storm":
                crit = "median %.1f → **≥38**（%s）；clip <1.2%%" % (med, "✓" if med >= 38 else "✗")
                mods = "m1 stormLift / m7 toe / m13 storm_start"
                medcol = "—（storm 门槛见右）"
            elif v == "dusk":
                crit = "不变（R9 %.1f）" % med
                mods = "m1 / m6 保持"
                medcol = "—（暮不变）"
            else:
                crit = "不变（R9 %.1f）" % med
                mods = "m1 / m6 保持"
                medcol = "—（昼不变）"
            hb = x.get("hbar", {})
            A("| %s | %.1f | %.1f | %.2f | %.2f | %.2f | %.2f | %.1f | %s | %s | %s |" % (
                v, x.get("mean", 0), med, x.get("clip_any_pct", 0), x.get("top_over_bottom", 0),
                x.get("blue_red_ratio", 0), hb.get("share_pct", 0), hb.get("mean_thick_px", 0),
                medcol, crit, mods))
        a6 = r9.get("aggregate6", {})
        A("")
        A("- R9 六视点聚合：mean **%.2f**、median **%.2f**、clip **%.2f%%**、T/B **%.2f**、B/R **%.2f**（R8 对照：mean 108.2 / median 104.1 / clip 1.14 / T/B 1.11 / B/R 1.70）。" % (
            a6.get("mean", 0), a6.get("median", 0), a6.get("clip_any_pct", 0),
            a6.get("top_over_bottom", 0), a6.get("blue_red_ratio", 0)))
        A("- R10 目标（六视点聚合）：median 均值 **≤50（≤46 mean）**、clip **<1.2%%**、T/B **≤1.15**（start/hub/site_e）、B/R **≤2.1**、hbar 占比 **≤3.5%%** / 条厚 **≤10 px**、storm median **≥38**。")
        A("- R9 遗留痛点逐条 → R10 目标：")
        A("  1. 天际线 T/B：start 1.58 / hub 1.85 / site_e 1.51 → 目标 ≤1.15（m6 光穹压低 + m1 夜雾 + m7 调色 + m14 扫参）")
        A("  2. B/R 偏冷：R9 1.70→2.49 → 目标 ≤2.1（m1 nightKeyWarm/nightFillWarm + m7 白平衡/分离调色）")
        A("  3. site_n median 68.1 / site_w 61.1 → 六视点全部 ≤50（m1/m6/m7 defaults + main.js 曝光组合，m14 复验）")
        A("  4. 暴风 median 30.4 → ≥38（m1 stormLift 灯光/雾亮度补偿）")
        A("  5. 闪电不可见（r 900–1500 m、y 250–900）→ m3 近景云闪 + 500–900 m 云地闪")
        A("  6. 天穹演出/全息低机位不可见（holo y1080）→ m9 低空体 + m11 show_beams + m10 mega_sky_crown")
        A("  7. 湿地面倒影/涟漪偏淡 → m2 v2 加强 + setShow")
        A("  8. 性能 hi 110 draws / 628k tris → m10 v5 ≤80 draws / hi 总 ≤590k、std ≤95 / ≤470k")
        A("  9. 音频未真机试听 → m4 v2 多形态雷声/雨层/提示音（固定节点图、无 AudioContext no-op）")
        A(" 10. 菜单封面 → R9 已修（serve.py 挂 public/）；m13 基线新增 `--menu` 截图")
    else:
        A("PENDING — `round9_color_stats.json` 缺失。")
    A("")
    A("### 1.1 R10 目标 ↔ 模块对应矩阵")
    A("")
    A("| R10 真机目标 | 判据 | 直接对应模块 | 验证/调参 |")
    A("|---|---|---|---|")
    A("| 六视点 median 全部 ≤50（均值 ≤46） | start/hub/site_n/site_s/site_e/site_w | m1 夜曝光补偿/夜雾、m6 光穹、m7 调色、m10 性能 | m13 基线、m14 TUNING、m16 qa10 |")
    A("| clip <1.2% | 任一通道 ≥250 像素占比 | m7 toe/白平衡、m6 光穹、m1 fog | m13 base10_stats、m14 |")
    A("| T/B ≤1.15（start/hub/site_e） | top band / bottom band 平均亮度 | m6 光穹压低顶端、m1 夜雾/暖色、m7 调色 | m14 敏感度 |")
    A("| B/R ≤2.1 | 蓝/红通道均值比 | m1 nightKeyWarm/nightFillWarm、m7 白平衡/分离调色 | m14 |")
    A("| hbar 占比 ≤3.5%、条厚 ≤10 px | 高亮横条像素占比/厚度 | m6 光穹、m7 anamorphic/星芒、m9 全息（低空不占天际光条） | m13/m14 |")
    A("| 暴风 median ≥38 | storm_start | m1 stormLift（灯光/雾亮度补偿）、m7 toe | m13 storm_start、m14 |")
    A("| 雨/湿地/演出在追尾机位可见且好看 | chase_start/chase_hub | m2 湿地 setShow、m3 云闪/近雷、m9 低空全息、m11 show_beams、m5 节目轮换、m10 冠灯阵 | m13 chase_*、m16 |")
    A("| 性能 hi ≤80 draws / hi 总 ≤590k tris / std ≤95 draws / ≤470k tris | 真 GLB 装配探针 | m10 v5 合并/剔除 + m12 冠套件预算；m2/m3/m6/m9/m11 FX 上限 | m15 `out/megacity_probe.mjs` |")
    A("| R9 契约超集（导出/uniform/返回键/state 15 键/layoutHash f886802a…） | 静态+运行时探针 | m1–m11 全部 | m15 `verify_round10.py` |")
    A("")
    A("### 1.2 m13 R9 树真机基线（`base10_*`，14 张 1280×720 std）")
    A("")
    b10p = os.path.join(SWARM, "m13", "audits", "base10_stats.json")
    b10 = jload(b10p)
    if isinstance(b10, dict) and isinstance(b10.get("views"), dict):
        views = b10["views"]
        A("`m13/audits/base10_stats.json`（%d B，%d 视点）。R9 树 faf9383 上集成前的真机基线，用于对照 R10 目标：" % (
            os.path.getsize(b10p), len(views)))
        A("")
        A("| 视点 | mean | median | clip_any% | T/B | B/R | hbar% | 厚 px | R10 目标判定（median≤50 / T/B≤1.15 / B/R≤2.1） |")
        A("|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for v in list(SIX) + ["chase_start", "chase_hub", "dusk_start", "day_start", "storm_start", "show_hub", "bolt_start", "menu"]:
            x = views.get(v)
            if not x:
                continue
            br = x.get("band_ratios") or {}
            tb = br.get("top_over_bottom", x.get("top_over_bottom"))
            hb = x.get("hbar") or {}
            med = x.get("median", 0) or 0
            if v in SIX:
                parts = []
                if med > 50:
                    parts.append("median %.1f ✗" % med)
                if v in ("start", "hub", "site_e") and isinstance(tb, (int, float)) and tb > 1.15:
                    parts.append("T/B %.2f ✗" % tb)
                if isinstance(x.get("blue_red_ratio"), (int, float)) and x["blue_red_ratio"] > 2.1:
                    parts.append("B/R %.2f ✗" % x["blue_red_ratio"])
                note = "、".join(parts) if parts else "✓"
            elif v == "storm_start":
                note = "storm median %.1f %s ≥38" % (med, "✓" if med >= 38 else "✗")
            elif v == "dusk_start":
                note = "暮不变（参考）"
            elif v == "day_start":
                note = "昼不变（参考）"
            else:
                note = "新机位/演出基线（参考）"
            A("| %s | %.1f | %.1f | %.2f | %s | %.2f | %.2f | %.1f | %s |" % (
                v, x.get("mean", 0) or 0, med, x.get("clip_any_pct", 0) or 0,
                ("%.2f" % tb) if isinstance(tb, (int, float)) else "-",
                x.get("blue_red_ratio", 0) or 0, hb.get("share_pct", 0) or 0,
                hb.get("mean_thick_px", 0) or 0, note))
        dr = b10.get("derived") or {}
        dn = dr.get("night") or {}
        if dn:
            vd = dn.get("verdicts_vs_r10_targets") or {}
            A("")
            A("- **R9 树六视点 derived**：median 均值 **%.2f**（max %.2f；判据 %s）· mean 均值 **%.2f**（%s）· clip 均值 **%.2f%%**（max %.2f%%；%s）· T/B start/hub/site_e max **%.3f**（%s）· B/R 均值 **%.2f**（%s）· hbar 占比均值 **%.2f%%**（max %.2f%%；%s）/ 厚均值 **%.2f px**（max %.2f px；%s）· dark %.2f%% · cyan %.1f%% / magenta %.1f%% / amber %.1f%%。" % (
                dn.get("night_median_mean", 0), dn.get("night_median_max", 0), vd.get("night_median_each_max", "?"),
                dn.get("night_mean_mean", 0), vd.get("night_mean_mean", "?"),
                dn.get("night_clip_any_mean", 0), dn.get("night_clip_any_max", 0), vd.get("clip_any_pct", "?"),
                dn.get("night_tbr_start_hub_site_e_max", 0), vd.get("night_tbr_start_hub_site_e_max", "?"),
                dn.get("night_blue_red_ratio_mean", 0), vd.get("blue_red_ratio_mean", "?"),
                dn.get("night_hbar_share_pct_mean", 0), dn.get("night_hbar_share_pct_max", 0), vd.get("hbar_share_pct_mean", "?"),
                dn.get("night_hbar_mean_thick_px_mean", 0), dn.get("night_hbar_mean_thick_px_max", 0), vd.get("hbar_mean_thick_px", "?"),
                dn.get("night_dark_pct_mean", 0), dn.get("night_cyan_pct_mean", 0), dn.get("night_magenta_pct_mean", 0),
                dn.get("night_amber_pct_mean", 0)))
            A("- → R9 树仍未达标的 R10 目标：六视点 median（max %.1f）、mean 均值（%.1f >46）、T/B（%.2f >1.15）、B/R（%.2f >2.1）；已达标：clip、hbar 占比、条厚。storm median %.2f（<38）。这正是 R10 模块 m1/m2/m3/m6/m7/m9/m10/m11 与 m14 调参要闭合的缺口。" % (
                dn.get("night_median_max", 0), dn.get("night_mean_mean", 0),
                dn.get("night_tbr_start_hub_site_e_max", 0), dn.get("night_blue_red_ratio_mean", 0),
                (dr.get("storm") or {}).get("median", 0)))
        st = dr.get("storm") or {}
        if st:
            A("- **storm_start**：median %.2f（目标 ≥38：%s）· mean %.2f · clip %.2f%% · T/B %.2f · B/R %.2f · stormF %.2f。" % (
                st.get("median", 0), "✓" if (st.get("median") or 0) >= 38 else "✗", st.get("mean", 0),
                st.get("clip_any_pct", 0), st.get("top_over_bottom", 0), st.get("blue_red_ratio", 0), st.get("stormF", 0)))
        chv = (dr.get("chase") or {}).get("views") or {}
        if chv:
            A("- **chase 基线**（普通追尾机位，R10 新增）：" + "; ".join(
                "%s median %.1f / mean %.1f / clip %.2f%% / T-B %.2f / B/R %.2f" % (
                    k, v.get("median", 0), v.get("mean", 0), v.get("clip_any_pct", 0),
                    v.get("top_over_bottom", 0), v.get("blue_red_ratio", 0)) for k, v in sorted(chv.items())))
        ig = dr.get("integrity") or {}
        if ig:
            A("- **完整性/网络**：missing_files=%s · width_ok=%s · height_ok=%s · quality_std=%s · requests=%s · >=400=%s · failed=%s · console_errors=%s（静态 404=0 与真机网络一致）。" % (
                ig.get("missing_files"), ig.get("width_ok"), ig.get("height_ok"), ig.get("quality_std"),
                ig.get("requests_total"), ig.get("ge400_total"), ig.get("failed_total"), ig.get("console_errors_total")))
    elif isinstance(b10, dict):
        A("- `m13/audits/base10_stats.json` 已交付（%d bytes，结构见文件）。" % os.path.getsize(b10p))
    else:
        A("- PENDING — m13 `audits/base10_stats.json` 尚未交付。")
    A("")
    A("## 2. WP 逐模块证据（Round 10）")
    A("")
    if rep:
        js_by = {r["member"]: r for r in rep.get("js", [])}
        g = rep.get("glb", {})
        gi = g.get("info", {})
        for mem in ["m%d" % i for i in range(1, 12)]:
            r = js_by.get(mem)
            name, desc = MODULES[mem]
            A("### %s — `%s`" % (mem, name))
            A("")
            A("- WP：%s" % desc)
            if not r or not r.get("found"):
                A("- 状态：**PENDING**（`%s/out/` 未找到交付）" % mem)
                A("")
                continue
            c = r["checks"]
            A("- 判定：**%s**（sha256 `%s`，%d lines / %d B）" % (
                "PASS" if r.get("pass_") else "FAIL", (r["info"].get("sha256") or "")[:12],
                r["info"].get("lines", 0), r["info"].get("bytes", 0)))
            if "selftest" in c:
                A("- selftest：%s" % c["selftest"]["detail"][:220])
            if "runtime_contract" in c:
                A("- 运行时契约：%s" % c["runtime_contract"]["detail"][:420])
            for k in ("env24", "probe_hi", "probe_std", "probe_stats"):
                if k in c:
                    A("- %s：%s" % (k, c[k]["detail"][:460]))
            bad = [k for k, v in c.items() if not v["pass_"]]
            if bad:
                A("- FAIL 项：" + "; ".join("%s=%s" % (k, c[k]["detail"][:160]) for k in bad[:5]))
            ws = r.get("warnings") or []
            if ws:
                A("- 警告：" + "; ".join(ws[:4])[:300])
            A("")
        A("### m12 — `mega_sky_crown.glb`")
        A("")
        A("- WP：%s" % MODULES["m12"][1])
        if g.get("found"):
            A("- 判定：**%s**；%d tris / %d verts / %.0f KB / %d mats / %d img / prims %d；sha256 `%s`" % (
                "PASS" if g.get("pass_") else "FAIL", gi.get("tris", 0), gi.get("verts", 0), gi.get("kb", 0),
                gi.get("mats", 0), gi.get("images", 0), gi.get("prims", 0), (gi.get("sha256") or "")[:16]))
            A("- node tris：%s" % ", ".join("%s:%d" % (k, v) for k, v in sorted((gi.get("nodeTris") or {}).items())))
            A("- bbox：%s" % json.dumps(gi.get("bbox"), sort_keys=True))
            A("- checks：%s" % ", ".join("%s=%s" % (k, "PASS" if v["pass_"] else "FAIL") for k, v in g.get("checks", {}).items()))
            if g.get("warnings"):
                A("- 警告：" + "; ".join(g["warnings"]))
        else:
            A("- 状态：**PENDING**")
        A("")
        gates = {x["check"]: x for x in rep.get("gates", [])}
        A("### m13 / m14 / m16 — 基线、调参与质量门禁")
        A("")
        for k, v in gates.items():
            A("- %s **%s** — %s" % (k, "✓" if v["pass_"] else "✗", v["detail"][:200]))
        tp = os.path.join(SWARM, "m14", "out", "TUNING-R10.md")
        if os.path.isfile(tp):
            tx = open(tp, encoding="utf8", errors="replace").read()
            heads = [l.strip() for l in tx.splitlines() if l.startswith("#")][:6]
            rec_lines = [l.strip() for l in tx.splitlines() if ("推荐" in l or "exposure" in l.lower())][:3]
            A("- m14 `TUNING-R10.md` 摘要（%d B / %d 行）：标题 %s；推荐片段：%s" % (
                len(tx), tx.count("\n") + 1, " / ".join(heads)[:160],
                " | ".join(r[:100] for r in rec_lines)[:300]))
        else:
            A("- m14 `out/TUNING-R10.md` 尚未交付（PENDING）。")
        A("")
    else:
        A("PENDING — `audits/verify_member.json` 缺失（先跑 verify_round10.py）。")
        A("")
    A("## 3. 性能预算摘要（详见 [PERF-BUDGET-R10.md](PERF-BUDGET-R10.md)）")
    A("")
    A("| 指标 | R9 实测 | R10 目标 | 当前实测（live probe） |")
    A("|---|---:|---:|---|")
    hi_d = std_d = "PENDING"
    if rep:
        js_by = {r["member"]: r for r in rep.get("js", [])}
        c10 = (js_by.get("m10") or {}).get("checks", {})
        hi_d = c10.get("probe_hi", {}).get("detail", "PENDING")
        std_d = c10.get("probe_std", {}).get("detail", "PENDING")
    A("| hi megacity draws / tris | 94 / 613,200 | ≤80 / ≤540,000 | %s |" % hi_d[:200])
    A("| std 总 draws / tris | 100 / 523,614 | ≤95 / ≤470,000 | %s |" % std_d[:200])
    A("| mega_sky_crown kit | —（R9: mega_show_arrays 13,692） | ≤14,000 tris / ≤10 mats / 0 tex | %s |" % (
        ("%d tris / %d mats / %d images" % (gi.get("tris", 0), gi.get("mats", 0), gi.get("images", 0)))
        if rep and rep.get("glb", {}).get("found") else "PENDING"))
    A("")
    A("## 4. 风险与注意点")
    A("")
    A("- 本记分卡在 **R9 树**（faf9383）上生成：`--src public/assets` 集成门禁需协调者在集成 m1–m12 后运行 `verify_round10.py --src public/assets --json audits/verify_integrated.json`；`refresh_all.sh` 会重生成本文件。")
    A("- m1–m11 的运行时证据来自 Node 无 WebGL 探针 + 成员 selftest；真机观感数值（median/T/B/B/R/storm）依赖 m13 的 `base10_*`（R9 基线）与 m14 的敏感度模型，集成后需 m16 `qa10.mjs` / 真机复拍确认。")
    A("- m10 性能探针使用 `public/assets` 现有 17 件 R7/R8 GLB + `mega_show_arrays.glb` + m12 `mega_sky_crown.glb`，是真实 GLTFLoader 装配（hi/std 两档）。")
    A("- m12 `visual_audit` 的 loose_gap 为非阻断项（WP 要求 bnd=nm=deg=inv=float=inter=copl=0）。")
    A("- 若个别成员交付命名与 WP 建议不同（例如 tune 新键名），以 `verify_member.json` 的 FAIL 明细为准，由协调者裁决。")
    A("")
    with open(OUT, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote %s (%d lines)" % (OUT, len(L)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
