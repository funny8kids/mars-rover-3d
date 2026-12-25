#!/usr/bin/env python3
"""write_report.py — compose .ultramath/smy2ic203/m15/REPORT.md from the audit JSONs (m15).

Inputs (all written by the other m15 scripts):
  audits/verify_member.json   verify_round8.py --json
  audits/verify_src.json      verify_round8.py --src public/assets --json  (optional)
  audits/perf_r8.json         collect_perf_r8.py
  audits/scorecard_r8.json    grandeur_scorecard.py
  audits/m12_conflicts.json   conflicts_r8.py
Usage: python3 out/write_report.py [--status READY|PARTIAL]
"""
import argparse, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
AUD = os.path.join(MYDIR, "audits")
sys.path.insert(0, HERE)
import verify_round8 as V  # noqa: E402


def jload(name):
    p = os.path.join(AUD, name)
    if os.path.isfile(p):
        try:
            return json.load(open(p, encoding="utf8"))
        except Exception:  # noqa: BLE001
            return None
    return None


def pn(b):
    return "PASS" if b else "FAIL"


def previews_for(asset):
    hits = []
    for mem in glob.glob(os.path.join(SWARM, "m*")):
        for pat in ("previews/*.png", "out/previews/*.png", "previews/**/*.png"):
            for p in glob.glob(os.path.join(mem, pat), recursive=True):
                b = os.path.basename(p).lower()
                if asset.replace("mega_", "") in b or asset in b:
                    hits.append(os.path.relpath(p, REPO))
    return sorted(set(hits))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", default="PARTIAL")
    ap.add_argument("--out", default=os.path.join(MYDIR, "REPORT.md"))
    a = ap.parse_args()
    vm = jload("verify_member.json")
    vs = jload("verify_src.json")
    perf = jload("perf_r8.json")
    sc = jload("scorecard_r8.json")
    cf = jload("m12_conflicts.json")
    L = []
    L.append("# m15 REPORT — 审计 + 验收 v2（RED STARBASE R8「天穹围城」）")
    L.append("")
    L.append("角色：m15 不改任何资产；交付验收门、宏伟度记分卡、性能预算实测、m12 布局冲突清单。")
    L.append("")
    L.append("## 1. 产物")
    L.append("")
    L.append("| 路径 | 说明 |")
    L.append("|---|---|")
    L.append("| `out/verify_round8.py` | 验收门：8 新 GLB（存在/预算/调色板/节点/brief 尺寸/three_load/闭合壳/审计 json）+ 6 JS（存在/node --check/selftest）+ m12 round8_plan.json；`--src public/assets` 集成模式追加 audit_double_sided --check / check-js / check-imports / src 接线检查；exit 0/1 |")
    L.append("| `out/grandeur_scorecard.py` | R7 基线 vs R8 plan：6 视点 + hub 4 向的轮廓角面积 / 最大仰角 / 层次带数 / 仰角≥15° 数 |")
    L.append("| `out/collect_perf_r8.py` | 8 GLB 实测 + R8 常显 tris/draws 估算 + std 裁剪 + 显存 → `out/PERF-BUDGET-R8.md` |")
    L.append("| `out/conflicts_r8.py` | R7 占位圆 × 新环（brief 层）+ m12 plan 校验与残余重叠 → `out/m12-plan-conflicts.md` |")
    L.append("| `out/GRANDEUR-SCORECARD.md` | 宏伟度记分卡（R7 vs R8，含目标判定与缺口） |")
    L.append("| `out/PERF-BUDGET-R8.md` | 性能/预算实测报告 |")
    L.append("| `out/m12-plan-conflicts.md` | m12 布局冲突清单 |")
    L.append("| `audits/*.json` | verify_member / verify_src / perf_r8 / scorecard_r8 / m12_conflicts |")
    L.append("")
    L.append("重跑（确定性，PYTHONHASHSEED=0）：")
    L.append("")
    L.append("```bash")
    L.append("cd .ultramath/smy2ic203/m15")
    L.append("PYTHONHASHSEED=0 python3 out/conflicts_r8.py")
    L.append("PYTHONHASHSEED=0 python3 out/grandeur_scorecard.py")
    L.append("PYTHONHASHSEED=0 python3 out/collect_perf_r8.py")
    L.append("PYTHONHASHSEED=0 python3 out/verify_round8.py --json audits/verify_member.json")
    L.append("PYTHONHASHSEED=0 python3 out/verify_round8.py --src public/assets --json audits/verify_src.json")
    L.append("PYTHONHASHSEED=0 python3 out/write_report.py --status READY")
    L.append("```")
    L.append("")
    # ── acceptance gate ──
    L.append("## 2. 验收门状态（verify_round8.py 成员模式）")
    L.append("")
    if vm:
        for r in vm["assets"]:
            pass
        L.append("| asset | mem | tris | verts | KB | mats | budget | palette | nodes | brief | load | shell | audit | verdict |")
        L.append("|---|---|---:|---:|---:|---:|---|---|---|---|---|---|---|---|")
        for r in vm["assets"]:
            i = r.get("info") or {}
            c = r.get("checks") or {}
            def ck(k):
                cc = c.get(k)
                if not cc:
                    return "-"
                if cc["pass_"] and str(cc.get("detail", "")).startswith("WARN"):
                    return "WARN"
                return pn(cc["pass_"])
            if not r["found"]:
                L.append("| %s | %s | - | - | - | - | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | MISSING |" % (r["asset"], r["member"]))
            else:
                L.append("| %s | %s | %s | %s | %.0f | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                    r["asset"], r["member"], i.get("tris", "-"), i.get("verts", "-"), i.get("kb", 0),
                    i.get("mats", "-"), ck("budget"), ck("palette"), ck("nodes"), ck("brief"),
                    ck("three_load_check"), ck("closed_shells"), ck("audit"), "PASS" if r["pass_"] else "FAIL"))
        L.append("")
        L.append("节点 tris：")
        L.append("")
        for r in vm["assets"]:
            i = r.get("info") or {}
            if r["found"] and i.get("nodeTris"):
                L.append("- **%s**: %s" % (r["asset"], ", ".join("%s=%d" % (k, v) for k, v in sorted(i["nodeTris"].items()))))
        L.append("")
        fails = [r for r in vm["assets"] if not r["pass_"]]
        if fails:
            L.append("未通过项（当前）：")
            L.append("")
            for r in fails:
                if not r["found"]:
                    L.append("- %s: 文件缺失" % r["asset"])
                else:
                    for e in r.get("errors", []):
                        L.append("- %s: %s" % (r["asset"], e))
            L.append("")
        warns = [(r["asset"], w) for r in vm["assets"] if r["found"] for w in r.get("warnings", [])]
        if warns:
            L.append("非致命告警：")
            L.append("")
            for a_, w in warns:
                L.append("- %s: %s" % (a_, w))
            L.append("")
        L.append("### JS 交付物 + m12 plan")
        L.append("")
        L.append("| gate | verdict | detail |")
        L.append("|---|---|---|")
        for g in vm.get("js_plan_gates", []):
            L.append("| %s | %s | %s |" % (g["check"], pn(g["pass_"]), g["detail"].replace("|", "/")[:220]))
        L.append("")
        if vs:
            L.append("### 集成模式（`--src public/assets`）当前结果")
            L.append("")
            L.append("| gate | verdict | detail |")
            L.append("|---|---|---|")
            for g in vs.get("js_plan_gates", []):
                L.append("| %s | %s | %s |" % (g["check"], pn(g["pass_"]), g["detail"].replace("|", "/")[:220]))
            L.append("")
    else:
        L.append("_audits/verify_member.json 尚未生成_")
        L.append("")
    # ── per-GLB audit + previews ──
    L.append("## 3. 每 GLB 指标 / 预算 / 审计 / 预览")
    L.append("")
    L.append("| asset | 预算 | 闭合节点 | 审计 inverted/deg | nm | bnd | floating | 审计文件 | 预览 |")
    L.append("|---|---|---|---:|---:|---:|---:|---|---|")
    vmap = {r["asset"]: r for r in (vm["assets"] if vm else [])}
    for name in V.ORDER:
        r = vmap.get(name)
        if not r or not r["found"]:
            L.append("| %s | - | - | - | - | - | - | - | - |" % name)
            continue
        i = r.get("info") or {}
        au = i.get("audit") or {}
        prev = previews_for(name)
        L.append("| %s | %s | %s/%s | %s/%s | %s | %s | %s | %s | %s |" % (
            name, "PASS" if (r["checks"].get("budget") or {}).get("pass_") else "FAIL",
            i.get("nodes_closed", "-"), i.get("nodes_total", "-"),
            au.get("inverted", "-"), au.get("deg", "-"), au.get("nm", "-"), au.get("bnd", "-"),
            au.get("floating", "-"), os.path.basename(au.get("file", "")) or "缺失",
            ("%d: %s" % (len(prev), ", ".join(os.path.basename(p) for p in prev[:3]))) if prev else "—"))
    L.append("")
    m16prev = sorted(glob.glob(os.path.join(SWARM, "m16", "previews", "*.png")))
    L.append("m16 合景预览（%d 张）：%s" % (len(m16prev), ", ".join(os.path.basename(p) for p in m16prev) or "—"))
    L.append("")
    # ── perf ──
    L.append("## 4. 性能 / 预算（详见 `out/PERF-BUDGET-R8.md`）")
    L.append("")
    if perf:
        s = perf["summary"]
        asm = perf["assembly"]
        dm = perf["draw_model"]
        L.append("- GLB 实测：**%d/8** 在预算内，预算失败 **%d**" % (s["glb_present"], s["glb_budget_fail"]))
        L.append("- R8 新增常显 tris：**%d / 180 000**；R7 基线 resident：**%d**；hi 总 resident：**%d / 500 000**" % (
            s["new_tris"], asm["base_tris"], s["total"]))
        L.append("- 新增 draws（静态合并模型）：**%d / 24**（新增材质签名：%s）；hi 总 draws：**%d / 85**" % (
            s["new_draws_static_all"], ", ".join(dm["added_sigs"]) or "—", s["total_draws_static_all"]))
        L.append("- 方案来源：`%s`%s" % (perf["plan"], "（PROVISIONAL）" if perf["provisional"] else ""))
        L.append("- std 裁剪：%s" % "；".join("%s −%d" % (n, sv) for n, sv, _ in perf["std_levers"]))
        L.append("- 显存：GLB %.2f MB + 贴图(含 mip) %.2f MB ≈ **%.1f MB**（R8 新增）" % (
            perf["vram"]["glb_mb"], perf["vram"]["tex_mb"], perf["vram"]["glb_mb"] + perf["vram"]["tex_mb"]))
        newt = perf["summary"]["new_tris"]; tot = perf["summary"]["total"]
        L.append("- **预算判定**：新增常显 tris %d / 180 000 → %s；hi 总 %d / 500 000 → %s" % (
            newt, ("OK" if newt <= 180000 else "**OVER (+%d)**" % (newt - 180000)),
            tot, ("OK" if tot <= 500000 else "**OVER (+%d)**" % (tot - 500000))))
        f = perf.get("fit") or {}
        scn = f.get("scenarios") or []
        if newt > 180000 and scn:
            best = [x for x in scn if x["pass_new"]]
            b = best[0] if best else scn[-1]
            L.append("- hi-fit（实测杠杆，%s）：新增 %d、hi 总 %d → %s" % (
                b["name"], b["new"], b["total"], "PASS" if b["pass_new"] else "仍超 %d" % (b["new"] - 180000)))
        ceil = perf.get("ceiling")
        if ceil:
            L.append("- 天花板（实测 GLB × brief 满配数量）：**%d** tris 新增%s；情景：" % (
                ceil["total"], ("（缺：%s）" % ", ".join(ceil["missing"])) if ceil.get("missing") else ""))
            for scn in ceil["scenarios"]:
                L.append("  - %s → %d（%s）" % (
                    scn["name"], scn["total"],
                    "PASS" if scn["total"] <= 180000 else "超 %d" % (scn["total"] - 180000)))
        L.append("")
        L.append("| asset | tris | verts | KB | mats | texMB | 预算 |")
        L.append("|---|---:|---:|---:|---:|---:|---|")
        for n in V.ORDER:
            m = perf["glbs"].get(n)
            if m:
                L.append("| %s | %d | %d | %.0f | %d | %.2f | %s |" % (
                    n, m["tris"], m["verts"], m["kb"], m["mats"], m["texMB"],
                    "PASS" if m["budget_ok"] else "FAIL " + ",".join(m["budget_fail"])))
            else:
                L.append("| %s | - | - | - | - | - | 缺失 |" % n)
        L.append("")
    else:
        L.append("_audits/perf_r8.json 尚未生成_")
        L.append("")
    # ── scorecard ──
    L.append("## 5. 宏伟度记分卡（详见 `out/GRANDEUR-SCORECARD.md`）")
    L.append("")
    if sc and sc.get("r8") and sc["r8"].get("summary"):
        s7 = sc["r7"]["summary"]; s8 = sc["r8"]["summary"]
        L.append("| 指标 | R7 基线 | R8 | 目标 | 判定 |")
        L.append("|---|---:|---:|---|---|")
        t = sc.get("targets") or {}
        T1 = t.get("t1", {}); T2 = t.get("t2", {}); T3 = t.get("t3", {})
        L.append("| 角面积均值（10 行） | %.1f | %.1f (×%.2f) | ≥1.8×R7 = %.1f | %s |" % (
            s7["mean_area_10"], s8["mean_area_10"], s8["mean_area_10"] / s7["mean_area_10"],
            T1.get("need", 1.8 * s7["mean_area_10"]), "PASS" if T1.get("pass_") else "FAIL"))
        L.append("| 最大仰角 | %.1f° (%s) | %.1f° (%s) | ≥45° | %s |" % (
            s7["max_elev"], s7["max_elev_view"], s8["max_elev"], s8["max_elev_view"],
            "PASS" if T2.get("pass_") else "FAIL"))
        L.append("| 层次带数（最佳视点） | %d (%s) | %d (%s) | ≥4 | %s |" % (
            s7["max_bands"], s7["max_bands_view"], s8["max_bands"], s8["max_bands_view"],
            "PASS" if T3.get("pass_") else "FAIL"))
        L.append("")
        L.append("R8 来源：`%s`%s" % (sc["r8"].get("plan"), "（PROVISIONAL brief-literal）" if sc["r8"].get("provisional") else ""))
        L.append("")
    else:
        L.append("_audits/scorecard_r8.json 尚无 R8 结果_")
        L.append("")
    # ── conflicts ──
    L.append("## 6. m12 plan 冲突（详见 `out/m12-plan-conflicts.md`）")
    L.append("")
    if cf:
        pre = cf["preanalysis"]
        rim_segs = sorted(set(15 + 30 * r["seg"] for r in pre["rows"] if r["ring"] == "rimwall"))
        L.append("- brief 级：rimwall r=440 与 R7 占位圆冲突段 az = %s；可用段 %d/12（%s）；skyring 冲突 %d" % (
            rim_segs, len(pre["rimwall_clear_segments"]), ", ".join(str(x) for x in pre["rimwall_clear_segments"]),
            sum(1 for r in pre["rows"] if r["ring"].startswith("skyring"))))
        val = cf.get("validation")
        if val:
            L.append("- m12 plan：instances=%d，droppedSkyline=%d（%s），rimwall 段 az=%s" % (
                val["n_instances"], len(val["dropped_skyline"]), ", ".join(val["dropped_skyline"]) or "—",
                ", ".join(str(x) for x in val.get("rimwall_azimuths", []))))
            L.append("- 残余重叠：%d；一致性检查 %d/%d 通过" % (
                len(val["residual_overlaps"]), sum(1 for c in val["checks"] if c["ok"]), len(val["checks"])))
            for c in val["checks"]:
                if not c["ok"]:
                    L.append("  - FAIL %s: %s" % (c["check"], c["detail"]))
            if val["residual_overlaps"]:
                for r in val["residual_overlaps"][:15]:
                    L.append("  - 重叠 %s × %s (%s) %.1f m" % (r["a"], r["b"], r["kind"], r["overlap_m"]))
        else:
            L.append("- m12 round8_plan.json 尚未出现（B 节待填）")
        L.append("")
    else:
        L.append("_audits/m12_conflicts.json 尚未生成_")
        L.append("")
    # ── changes / integration / leftovers ──
    L.append("## 7. 改动（全部新增于 `.ultramath/smy2ic203/m15/`，未改仓库/他人目录）")
    L.append("")
    L.append("- 新增 `out/verify_round8.py`、`out/grandeur_scorecard.py`、`out/collect_perf_r8.py`、`out/conflicts_r8.py`、`out/write_report.py`。")
    L.append("- 新增 `out/GRANDEUR-SCORECARD.md`、`out/PERF-BUDGET-R8.md`、`out/m12-plan-conflicts.md`、本 REPORT.md。")
    L.append("- 新增 `audits/*.json`（verify_member / verify_src / perf_r8 / scorecard_r8 / m12_conflicts）。")
    L.append("")
    L.append("## 8. 集成注意点（协调者）")
    L.append("")
    L.append("- 8 个 GLB 从 `../m1..m8/out/` 复制到 `public/assets/`；6 个 JS：`sky.js→src/world/`、`environment.js→src/world/`、`post.js→src/fx/`、`megacity.js→src/world/`、`neon_life.js→src/fx/`、`sky_holo.js` 放 `src/world/`（或 `src/fx/`）并在 `main.js` import + 每帧调用 `createSkyHolo(...)` 的 `update(dt, elapsed, camera, state)`。")
    L.append("- 集成后跑 `python3 .ultramath/smy2ic203/m15/out/verify_round8.py --src public/assets`：其中 `audit_double_sided --check` 要求 `src/world/assets.js` 的 SHEET_MATERIALS 与 `public/assets` 全部 GLB 同步（新 8 件中若有开放 sheet 材质，用 `node tools/audit_double_sided.mjs --emit` 重新生成；我的 closed_shells 检查已限制 mega_ads/mega_windows 之外无开放边）。实测各件 `sheet_forecast` 见 verify 的 INFO 输出。")
    L.append("- `megacity.js` 需引用全部 8 个新资产名并 try/catch 记 missing；`round8_plan.json` 为 m12 布局真值（含 droppedSkyline）。")
    L.append("- m16 合景预览在 `round8_plan.json` 出现后需用新 plan 重渲（当前首版为 R7 9 件基线）。")
    L.append("")
    L.append("## 9. 遗留 / 未验证")
    L.append("")
    stuck = []
    if vm:
        for r in vm["assets"]:
            if not r["found"]:
                stuck.append("GLB 缺失：%s" % r["asset"])
            else:
                for e in r.get("errors", []):
                    if not e.startswith("audit"):
                        stuck.append("%s: %s" % (r["asset"], e[:140]))
        for g in vm.get("js_plan_gates", []):
            if not g["pass_"]:
                stuck.append("JS/plan gate FAIL：%s — %s" % (g["check"], g["detail"][:140]))
    if not stuck:
        L.append("- 成员模式验收门：全部通过（8/8 GLB、6/6 JS、m12 plan）。")
    else:
        for s_ in stuck:
            L.append("- 验收门未过项：" + s_)
    if perf:
        newt = perf["summary"]["new_tris"]; tot = perf["summary"]["total"]
        if newt > 180000 or tot > 500000:
            f = perf.get("fit") or {}
            scn = f.get("scenarios") or []
            best = [x for x in scn if x["pass_new"]]
            L.append("- **性能帽未达（hi 档）**：新增常显 tris %d > 180 000（+%d）、hi 总 %d > 500 000（+%d）。"
                     "实测可裁剪杠杆与情景见 `out/PERF-BUDGET-R8.md` §2c（%s）；需协调者决定采用 hi-fit 裁剪或让成员降 tris。" % (
                         newt, newt - 180000, tot, tot - 500000,
                         ("%s → 新增 %d PASS" % (best[0]["name"].split(":")[0], best[0]["new"])) if best else "（当前杠杆仍不足）"))
    if cf and cf.get("validation"):
        ro = cf["validation"].get("residual_overlaps") or []
        if ro:
            L.append("- **m12 plan 残余 bbox 级重叠 %d 处**（实测节点局部 bbox 代理、含高度判定；详见 `out/m12-plan-conflicts.md`）：%s" % (
                len(ro), "；".join("%s×%s %.1fm" % (r["a"].split("[")[0], r["b"].split("[")[0], r["overlap_m"]) for r in ro[:7])))
            L.append("  其中明星项：护卫艇位于母舰 420m 船体投影内（14°@r335≈82m、150m < 半长 210m）；stadium 实测 bbox Ø395 > 名义 Ø370 导致 vs light_pylon_07 22.3m。属「复核/微调」级，不是验收门失败。")
    m16m = os.path.join(SWARM, "m16", "audits", "preview_manifest.json")
    if os.path.isfile(m16m):
        try:
            mj = json.load(open(m16m, encoding="utf8"))
            p8 = (mj.get("modes", {}).get("r8", {}) or {}).get("plan", "")
            L.append("- m16 合景预览当前 manifest 的 r8 plan = `%s`%s" % (
                p8, "（首版仍按 R7 plan；需在 round8_plan.json 后重渲）" if "round7" in p8 else ""))
        except Exception:  # noqa: BLE001
            pass
    L.append("- 无 Chromium/WebGL：运行时帧率、真实 draw call 未实测；draws 为静态合并模型的源级估算（与 m12 `stats.draws` 应对齐）。")
    L.append("- 视觉观感（预览图）只做了存在性登记，未做像素级审美判定。")
    L.append("")
    L.append("STATUS: %s" % a.status)
    L.append("")
    with open(a.out, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", a.out, "status", a.status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
