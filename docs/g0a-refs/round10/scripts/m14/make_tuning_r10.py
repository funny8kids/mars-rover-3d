#!/usr/bin/env python3
"""Generate out/TUNING-R10.md from audits/*.json (single source of numbers)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
AUD = os.path.join(OUT, "audits")
sys.path.insert(0, HERE)
import m14lib  # noqa: E402

S = json.load(open(os.path.join(AUD, "sensitivity.json")))
FIN = json.load(open(os.path.join(AUD, "final_vs_r9.json")))
TB = json.load(open(os.path.join(AUD, "tb_budget.json")))
SW = json.load(open(os.path.join(AUD, "sweep_stats.json")))
R9 = json.load(open(os.path.join(AUD, "r9_baseline_stats.json")))
B10 = json.load(open(os.path.join(AUD, "base10_crosscheck.json")))
c = m14lib.compact
base_s = S["baselines"]["s_base"]
r9c = {v: c(R9[v]) for v in R9}
der = S["derivatives"]

def f2(x): return ("%.2f" % x)
def f1(x): return ("%.1f" % x)
def sg(x, d=2): return (("%+." + str(d) + "f") % x)

L = []
A = L.append

A("# TUNING-R10 — m14 真机调参（R9 faf9383 树 · 22 张 1280×720 std 实拍）")
A("")
A("> 成员 m14 · 蜂群 smy30sq63 · 方向 `d4`。全部数据来自**真机** headless Chrome 159 + SwiftShader WebGL2")
A("> （`.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell`，1280×720，`--quality` 未指定 → auto→std），")
A("> 在**未改动任何仓库文件**的 R9 树（HEAD `faf9383`）上用 `shot9.mjs`（m13 R9 工具只读副本 `scripts/shot9.mjs`）")
A("> 的 `--eval` 注入调参；每张一个独立 Chrome 进程，串行、用完即杀。共 **22 张**（START 17 / HUB 2 / SITE_E 1 / STORM 2；")
A("> 其中 2 张为诊断/控制：`s_base` 控制、`diag_nosky` 诊断）——满足 WP「START+HUB(+site_e/storm) ≤22 张」。")
A("")
A("**一句话结论**：在 R9 树上，`夜曝光乘子 0.44` + `uGlowW 0.70` + `post 分离强度 ×0.55` + `fill 品红/青 1.30/0.60` +")
A("`暖 key(0.80/0.86)` + `wetness 0.46 / refl 1.60` 的实测组合把 **B/R 2.45→2.04 / 2.24→1.76 / 2.06→1.72**、")
A("**median 48.0→43.3 / 30.8→26.3 / 45.9→40.8**、**clip ≤0.49%**、**hbar ≤1.97% / 7.9 px**；")
A("**但 T/B 仍是 1.59 / 1.94 / 1.54（目标 ≤1.15）**——真机天空遮蔽消融证明 R9 顶三分之一只有 **12% 像素 / 17% 顶带**是天空穹顶，")
A("遮掉整个天空顶带只降 **−0.6**（第 0–120 行 −1.7）；顶带亮度 83% 来自霓虹天际线/雾/bloom。")
A("**m6 sky v4 报告按「天空占满顶带」(f≈1.0) 预测的 T/B 0.72–1.00 在真机上不成立**，需按本报告 §4/§7 的预算另找杠杆。")
A("暴风：`m1 精确 stormLift 1.45 + 曝光乘子 0.44` 实测 median **35.9（+5.5）**，仍差 2.1 → 需 `stormLift ≈1.6`。")
A("")
A("---")
A("")
A("## 1. 方法与口径")
A("")
A("- **工具**：`scripts/shot9.mjs`（= `.ultramath/smy2mscs2/m13/scripts/shot9.mjs` 的只读副本，未改）。命令模板：")
A("")
A("```bash")
A(".scratch/node/bin/node scripts/shot9.mjs previews/<name> --view=<start|hub|site_e> --day=0.02 --photo --wait=2500 \\")
A("    [--storm] --eval='<m14lib.build_eval(cfg)>'")
A("```")
A("")
A("  `--eval` 在 `setDay/warp/photo/photo-snap(90×frame)/storm` 之后、`--wait` 之前注入（与 m13 `final_*.json` 同一流程）。")
A("- **统计**：`scripts/stats.py`（= m13 R9 口径逐字副本：Rec.709 luma、`clip_any_pct`、三带 mean → T/B、B/R、hbar 代理）。")
A("- **所有旋钮都是运行时写入，不改文件**（语义见 `scripts/m14lib.py` 头注释）：")
A("  - `exposure_mul` M：main.js 夜间乘子 `(1 − nightF·M)`（R9 M=0.50 → 相对曝光 1.0）。因为 main.js 每帧重写")
A("    `renderer.toneMappingExposure`，实现为 FINAL `uExposure = M/0.50`（`col *= uExposure` 在 OutputPass ACES 之前，")
A("    与缩放 `toneMappingExposure` 等价；main.js 从不写 `uExposure`）。")
A("  - `env.tune.{fogScale,fogColorMul}`、`sky.mat.uniforms.uGlowW`、`wetGround.tune.{wetness,refl}`：直接写，每帧读取。")
A("  - `keyB/hemiB/fillCyan/fillMag`：包一层 `Environment.update`，在 `orig()` 之后乘 `env.sun.color.b / env.hemi.color.b`")
A("    与 `env.fillCyan/fillMagenta.intensity`（这些量每帧被 env.update 重写，只能 post-hook）。")
A("  - `postSplit` S：运行时替换 FINAL `fragmentShader` 的 4 处 cyber 分离常量（cool/hot 权重 ×S、两条靛蓝 toe floor ×S）")
A("    并 `needsUpdate=true`（只在页面内重编译，不改文件）。`S=1.00` 即 R9 原值。")
A("  - `stormLift`（旧语义，仅 `storm_lift080` 用）：灯 ×(1+L·stormF·nightF)、雾 ×(1+0.5·L·stormF·nightF)。")
A("  - `stormLiftM1`：**与 m1 environment v4 的 `tune.stormLift` 公式完全一致**：雾色 ×(1+0.62·S·stormF·nightF)、")
A("    hemi/amb/fill/fillMag/fillCyan ×(1+0.32·S·stormF·nightF)（不动 sun）。`final_storm` 用该语义，可直接落 m1 默认值。")
A("- **基线一致性（控制）**：`s_base`（今天实拍，无 eval）vs R9 存档 `r9_start.png` vs m13 今日 `base10_start.png`：")
A("")
A("| 来源 | mean | median | clip_any% | T/B | B/R | hbar% / px |")
A("|---|---:|---:|---:|---:|---:|---:|")
b10s = B10["views"]["start"]
A("| `r9_start.png`（R9 存档） | %.2f | %.2f | %.2f | %.3f | %.3f | %.2f / %.1f |" % (
    r9c["start"]["mean"], r9c["start"]["median"], r9c["start"]["clip_any_pct"], r9c["start"]["T/B"], r9c["start"]["B/R"], r9c["start"]["hbar"], r9c["start"]["hbar_thick"]))
A("| `s_base`（本次控制，45 s） | %.2f | %.2f | %.2f | %.3f | %.3f | %.2f / %.1f |" % (
    base_s["mean"], base_s["median"], base_s["clip_any_pct"], base_s["T/B"], base_s["B/R"], base_s["hbar"], base_s["hbar_thick"]))
A("| `base10_start`（m13 同日） | %.2f | %.2f | %.2f | %.3f | %.3f | %.2f / %.1f |" % (
    b10s["mean"], b10s["median"], b10s["clip_any_pct"], b10s["T/B"], b10s["B/R"], b10s["hbar"], b10s["hbar_thick"]))
A("")
A("  三者互差：mean ≤ ±0.5、median ≤ ±0.5、T/B ≤ ±0.03、B/R ≤ ±0.03——**单张噪声量级**（像素级 |Δ| 均值 0.98/255，p95 3.4）。")
A("  因此下表中 |Δmean| < 0.7、|ΔT/B| < 0.03 的条目按「噪声内/弱」解读。")
A("")
A("- **耗时**：单张 42–224 s（多数 45–90 s；s_warm1/s_warm2 两张 213–224 s 是当时其他成员并发占用 CPU）。22 张合计约 30 min。")
A("")

# ---------------- 2. R9 problems ----------------
A("---")
A("")
A("## 2. R9 真机问题（R9 基线 vs R10 目标）")
A("")
A("R9 基线 = `docs/g0a-refs/round9/previews/r9_*.png`（与 m13 `base10_*` 同日对照一致，见 `audits/base10_crosscheck.json`）。")
A("")
A("| 视点 | mean | median | clip_any% | T/B | B/R | hbar% | 条厚 px | R10 目标判定 |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---|")
views = ["start", "hub", "site_n", "site_s", "site_e", "site_w", "storm", "dusk", "day", "show_hub", "bolt"]
for v in views:
    x = r9c[v]
    bad = []
    if v not in ("dusk", "day"):
        if x["median"] > 50: bad.append("median>50")
        if x["clip_any_pct"] >= 1.2: bad.append("clip")
        if v in ("start", "hub", "site_e") and x["T/B"] > 1.15: bad.append("T/B>1.15")
        if x["B/R"] > 2.10: bad.append("B/R>2.1")
        if x["hbar"] > 3.5: bad.append("hbar")
        if x["hbar_thick"] > 10: bad.append("厚>10")
        if v == "storm" and x["median"] < 38: bad.append("storm median<38")
    if v in ("dusk", "day"):
        verdict = "保持（R9 不变）"
    elif v == "show_hub":
        verdict = "演出视点参考；B/R>2.1" if x["B/R"] > 2.1 else "演出视点参考"
    elif v == "bolt":
        verdict = "闪电峰值参考"
    else:
        verdict = "FAIL: " + ", ".join(bad) if bad else "PASS"
    A("| %s | %.2f | %.2f | %.2f | %.3f | %.3f | %.2f | %.1f | %s |" % (
        v, x["mean"], x["median"], x["clip_any_pct"], x["T/B"], x["B/R"], x["hbar"], x["hbar_thick"], verdict))
A("")
A("- 六视点 night median 均值 = **%.2f**（目标 ≤46），逐图 start 48.0 / hub 30.8 / site_n 68.1 / site_s 48.7 / site_e 45.9 / site_w 61.1。"
  % (sum(r9c[v]["median"] for v in ["start", "hub", "site_n", "site_s", "site_e", "site_w"]) / 6.0))
A("- 六视点 mean B/R 均值 = **%.2f**（目标 ≤2.1），6/6 视点超线（1.53→site_w 2.74，site_n 3.41）。"
  % (sum(r9c[v]["B/R"] for v in ["start", "hub", "site_n", "site_s", "site_e", "site_w"]) / 6.0))
A("- **T/B**：start 1.58 / hub 1.85 / site_e 1.51（目标 ≤1.15），其余三视点 0.70–0.94 已达标。")
A("- 暴风 median 30.4（目标 ≥38，−7.6）。")
A("- 追尾机位（m13 base10，同一 R9 树）：`chase_start` mean %.2f / median %.2f / T/B %.2f / B/R %.2f / hbar %.2f%%；"
  "`chase_hub` mean %.2f / median %.2f / T/B %.2f / B/R %.2f / hbar %.2f%%。"
  % (B10["views"]["chase_start"]["mean"], B10["views"]["chase_start"]["median"], B10["views"]["chase_start"]["T/B"],
     B10["views"]["chase_start"]["B/R"], B10["views"]["chase_start"]["hbar"],
     B10["views"]["chase_hub"]["mean"], B10["views"]["chase_hub"]["median"], B10["views"]["chase_hub"]["T/B"],
     B10["views"]["chase_hub"]["B/R"], B10["views"]["chase_hub"]["hbar"]))
A("")
A("---")
A("")
A("## 3. 真机敏感度表（22 张实拍，`audits/sweep_stats.json` / `sensitivity.csv`）")
A("")
A("行 = 单因子（除 final_* 为组合）；Δ 相对该视点基线（start→`s_base`；hub/site_e/storm→R9 存档）。")
A("`cyan%`/`mag%` 为 stats.py 的色窗占比（青 [160,210)、品红 [275,335)，sat≥0.22 val≥0.12）。")
A("")
A("| shot | 视点 | 旋钮=值 | mean | median | clip% | T/B | B/R | hbar%/px | Δmean | Δmed | ΔT/B | ΔB/R | cyan% | mag% |")
A("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
order = ["s_exp044", "s_exp054", "s_glow070", "s_glow100", "h_glow070", "s_fogS090", "s_fogS110", "s_fogC065",
         "s_warm1", "s_warm2", "s_fillRatio", "s_wet020", "s_wetRefl19", "s_postS060", "s_postS035",
         "storm_lift080", "diag_nosky", "final_start", "final_hub", "final_site_e", "final_storm"]
for n in order:
    r = S["shots"].get(n)
    if r is None:
        continue
    x = r["abs"]; d = r["delta"]
    A("| `%s` | %s | %s | %.2f | %.2f | %.2f | %.3f | %.3f | %.2f/%.1f | %s | %s | %s | %s | %.1f | %.1f |" % (
        n, r["view"], r["value"], x["mean"], x["median"], x["clip_any_pct"], x["T/B"], x["B/R"], x["hbar"], x["hbar_thick"],
        sg(d.get("mean", 0)), sg(d.get("median", 0)), sg(d.get("T/B", 0), 3), sg(d.get("B/R", 0), 3), x["cyan"], x["magenta"]))
A("")
A("`diag_nosky` = 诊断（把 `env.sky.mesh.visible=false`，天空位置显示雾色清屏色 `#2b2f54`），不是候选配置。")
A("`storm_lift080` 用旧语义 L=0.8（灯 ×1.742 / 雾 ×1.371，曝光 M=0.50）；`final_storm` 用 **m1 精确公式** S=1.45（见 §1）。")
A("")
A("### 3.1 导数与读法（每单位旋钮的边际效应）")
A("")
ex = der["exposure_mul"]
A("| 旋钮（R9 树） | 实测范围 | 边际效应（START 除非注明） | 结论 |")
A("|---|---|---|---|")
A("| 夜曝光乘子 M (`(1−nightF·M)`) | 0.44 / 0.50 / 0.54 | d(median)/dM = **%.1f**、d(mean)/dM = %.1f、dT/dM = %.1f、dB/dM = %.1f；dB/R/dM = **%+.3f**（降曝光使 B/R 略升）；d(T/B)/dM ≈ %+.3f | **最强全局旋钮**；median 与相对曝光近似 `median ∝ rel^%.2f`；对 T/B 基本无效 |" % (
    ex["d_median_dM"], ex["d_mean_dM"], ex["d_T_dM"], ex["d_B_dM"], ex["d_BR_dM"], ex["d_TB_dM"], ex["rel_gamma_ln_median"]))
g = der["uGlowW_start"]; gh = der["uGlowW_hub"]
A("| `sky.uGlowW` | 0.70 / 0.85 / 1.00（hub 0.70） | dT/duGlowW = %.1f、dmean/duGlowW = %.1f、d(T/B)/duGlowW = %+.3f；hub: dmean/duGlowW = %.1f、dT/duGlowW = %.1f、d(T/B) = %+.3f | 弱。0.85→0.70 仅 −1.1 顶带 / −0.4 mean（start）、−0.8 mean（hub）；说明 R9 光穹在画面里占比很小 |" % (
    g["d_T_dGlow"], g["d_mean_dGlow"], g["d_TB_dGlow"], gh["d_mean_dGlow"], gh["d_T_dGlow"], gh["d_TB_dGlow"]))
fg = der["fogScale_start"]
A("| `env.tune.fogScale` | 0.90 / 0.977 / 1.10 | dmean/dfogScale = %.1f、dT/dfogScale = %.1f、d(T/B)/dfogScale = %+.3f、d(median) = %.1f | 弱；1.10 时 mean −0.46、median −0.77（压远景） |" % (
    fg["d_mean_dFog"], fg["d_T_dFog"], fg["d_TB_dFog"], fg["d_median_dFog"]))
fc = S["shots"]["s_fogC065"]["delta"]
A("| `env.tune.fogColorMul` | 0.85 → 0.65 | Δmean %s、Δmedian %s、ΔT/B %s、ΔB/R %s | **噪声内且方向不利**（变亮+顶带升）；保持 0.85，不建议再压 |" % (
    sg(fc["mean"]), sg(fc["median"]), sg(fc["T/B"], 3), sg(fc["B/R"], 3)))
wk = der["warmKey_start"]
A("| 暖 key `keyB/hemiB` | 0.78/0.85（≈m1 `nightKeyWarm` 0.5）/ 0.60/0.72（≈1.0） | ΔB/R = %s / %s；Δcyan = %s / %s pp；Δmean = %s / %s；ΔT/B = %s / %s | 很弱：降 blue 通道几乎不降整帧 B/R（画面蓝来自天/雾/后处理），只把青窗推宽；适合做「去冷」小修，不可当 B/R 主杠杆 |" % (
    sg(wk["dB/R_warm1"], 3), sg(wk["dB/R_warm2"], 3), sg(wk["dcyan_warm1"]), sg(wk["dcyan_warm2"]),
    sg(S["shots"]["s_warm1"]["delta"]["mean"]), sg(S["shots"]["s_warm2"]["delta"]["mean"]),
    sg(wk["dT_B_warm1"], 3), sg(wk["dT_B_warm2"], 3)))
fr = der["fillRatio_start"]
A("| fill 品红/青比（cyan×0.60、mag×1.30 ≡ m1 `nightFillWarm` 1.0） | — | ΔB/R %s、Δcyan %s pp、Δmag %s pp、ΔT/B %s、Δmean %s、Δmedian %s | 中等 B/R 杠杆（−0.08）；青色窗掉 3.9 pp、品红 +1.0 pp |" % (
    sg(fr["B/R"], 3), sg(fr["cyan"]), sg(fr["magenta"]), sg(fr["T/B"], 3), sg(fr["mean"]), sg(fr["median"])))
ww = der["wetWetness_start"]; wr = der["wetRefl_start"]
A("| `wetGround.tune.wetness` | 0.40 → 0.20 | d(median)/dwet = %.1f、d(mean)/dwet = %.1f、d(T/B)/dwet = %+.3f、dB/dwet = %.1f（降 wetness 抬高 T/B、压 median） | 提高 wetness 可小幅降 T/B（0.40→0.60 ≈ −0.05）并升 median（+1.6） |" % (
    ww["d_median_dWet"], ww["d_mean_dWet"], ww["d_TB_dWet"], ww["d_B_dWet"]))
A("| `wetGround.tune.refl` | 1.25 → 1.90 | d(T/B)/drefl = %+.3f、dT/drefl = %.1f、dmedian = %.1f、dmean = %.1f | 提高 refl 主要压 T（−0.8）→ 轻微改善 T/B（−0.02）；R9 v1 倒影柱太暗，杠杆有限 |" % (
    wr["d_TB_dRefl"], wr["d_T_dRefl"], wr["d_median_dRefl"], wr["d_mean_dRefl"]))
ps = der["postSplit_start"]
A("| **post 分离强度 S**（cool/hot 权重 + 靛蓝 toe floor ×S） | 1.00 / 0.60 / 0.35 | B/R %.2f → **%.2f** → **%.2f**（d(B/R)/dS ≈ %.2f（1→0.6）、%.2f（0.6→0.35））；Δmag +%.1f / +%.1f pp；Δcyan +%.1f / +%.1f pp；Δmedian %.2f / %.2f；Δclip %.2f / %.2f | **B/R 第一杠杆**，且**同时保/增品红与青**（R9 冷分离把品红压到 2.8%%）；S 0.55–0.60 可把 start 2.45→~2.10、与 fill/暖 key 叠加 → ≤2.05 |" % (
    ps["S1.00_B/R"], ps["S0.60_B/R"], ps["S0.35_B/R"], ps["d_BR_dS_1_to_06"], ps["d_BR_dS_06_to_035"],
    S["shots"]["s_postS060"]["delta"]["magenta"], S["shots"]["s_postS035"]["delta"]["magenta"],
    S["shots"]["s_postS060"]["delta"]["cyan"], S["shots"]["s_postS035"]["delta"]["cyan"],
    ps["d_median_S060"], S["shots"]["s_postS035"]["delta"]["median"], ps["d_clip_S060"], S["shots"]["s_postS035"]["delta"]["clip_any_pct"]))
sl = der["stormLift"]
A("| 暴风补偿（灯+雾） | R9 30.37 → `storm_lift080` %.2f（+%.2f）、`final_storm`（m1 公式 S=1.45 & M=0.44）%.2f（+%.2f） | 旧语义 L=0.8：d(median)/dL = **%.2f**（+%.2f / 0.1L）；m1 公式 S: `median ∝ F^1.05`，F=1+0.575·S | 旧语义 L=0.8 已 +7.4；m1 公式在 M=0.50 时 S≈1.0 达标（m1 预测 39.6），**M=0.44 时需 S≈1.6** |" % (
    sl["lift080_median"], sl["delta_median_per_L"] * 0.8, sl["final_S1.45_M0.44_median"], sl["final_delta_vs_r9"],
    sl["delta_median_per_L"], sl["delta_median_per_0.1L"]))
A("")
A("> 噪声门槛：Δmean ±0.7、ΔT/B ±0.03、ΔB/R ±0.03（同树基线互差）。上表大于门槛的结论可复现；标「弱」的条目不要单独依赖。")
A("")
A("---")
A("")
A("## 4. 专章：为什么 R9 树上的运行时旋钮拉不动 T/B（以及 R10 需要的预算）")
A("")
A("### 4.1 真机天空遮蔽消融（`diag_nosky`，START）")
A("")
sky = TB["sky_hide_diag"]
A("把 `env.sky.mesh.visible=false`（天空区域显示清屏雾色 `#2b2f54`，显示 luma≈48.8）后与 `s_base` 逐像素对比：")
A("")
A("| 指标 | s_base | diag_nosky | Δ |")
A("|---|---:|---:|---:|")
for k, lab in [("mean", "整帧 mean"), ("median", "整帧 median"), ("T", "顶带 mean (行 0–239)"), ("M", "中带 mean"), ("B", "底带 mean"), ("T/B", "T/B")]:
    A("| %s | %.3f | %.3f | %s |" % (lab, sky["base"][k], sky["nosky"][k], sg(sky["delta"][k], 3)))
A("")
A("- 天空类像素（|Δ|>4）只占整帧 **12.0%**、顶带 **17.0%**；其均值 82.5 → 73.2（换清屏色）。")
A("- 行剖面：第 0–120 行 78.1→76.4（**−1.7**）、第 120–240 行基本不变、整顶带 **−0.58**。")
A("- 结论：**R9 六视点（photo 俯 12.6°，画面顶 +14.9°）的顶带 83% 是 megacity 塔群/天际线+雾+bloom**，")
A("  天空穹顶（光穹 10 瓣 + 极光 + 银河/星云/环 + 双月）只占 17%。uGlowW 0.85→0.70 实测顶带 −1.1 也吻合")
A("  （dT/duGlowW≈8 → uGlowW=0 也只能降 ~7）。**任何只改 sky 的改动（m6 v4）在真机顶带上最多降个位数 luma。**")
A("")
A("> ⚠️ 给 m6/m15/协调者：m6 REPORT 的预测模型用 `f = clamp((real_top−15)/(sky_top_R9−15),0,1)` → START f≈1.0、")
A("> `pred_top = real_top − (67.2−29.2) = 31.6`，隐含「顶带 100% 是天空」。真机实测 f_sky ≈ 0.17（顶带天空像素占比），")
A("> 即使 v4 把天空压到 0，START 顶带也只能从 70.0 降到约 **68–64**（不是 31.6）。m6 的 T/B 0.72–1.00 预测不成立，")
A("> 真实顶带位移应按 `ΔT ≈ 0.17 × (sky_R9 − sky_v4) × 像素增益` 量级估算（≈ −3…−7），T/B 最多 1.59→1.45–1.52。")
A("")
A("### 4.2 需要的 T/B 预算（`audits/tb_budget.json`，基于 R9 树组合实测 `final_*`）")
A("")
A("| 视点 | T | B | T/B | 若 B 不变需 T ≤ / ΔT（%） | 若 T 不变需 B ≥ / ΔB（%） |")
A("|---|---:|---:|---:|---|---|")
for v in ["start", "hub", "site_e"]:
    x = TB[v]
    A("| %s | %.2f | %.2f | %.3f | %.1f / %s（%+.1f%%） | %.1f / %+.1f（%+.1f%%） |" % (
        v, x["T"], x["B"], x["T/B"], x["T_for_1.15_if_B_fixed"], sg(x["dT_needed"], 1), x["dT_pct"],
        x["B_for_1.15_if_T_fixed"], x["dB_needed"], x["dB_pct"]))
A("")
A("即：**start/site_e 各需顶带 −18/255（−25~28%）或底带 +15/255（+34~38%）**，**hub 需顶带 −19（−41%）或底带 +16.5（+69%）**。")
A("按实测单因子最大可得：")
A("- m7 toe 抬底（其 CPU 模型）：hub T/B 1.85→1.72（dark 1.57%→0.05%）、start/site_e 不变 → 贡献 hub 约 −0.13（≈底带 +1.5–2）。")
A("- m2 wet_ground v2（层能量 ≈1.5× v1）：层 mean 占整帧 ~1–2 luma → 底带 +1~2，T/B −0.02~−0.04。")
A("- m6 sky v4（按 §4.1 修正）：顶带 −3…−7（start/site_e），hub 顶带更小 → T/B −0.05~−0.10。")
A("- m9 低空全息（2 体，y 190/290，photo 可见 3.6–4.0% 画面）与 m10 crown（14 挂点）是**加分项**，会把顶/中带推高（反转 T/B）。")
A("- **合起来乐观估计**：start 1.59→1.38–1.48、hub 1.94→1.65–1.80、site_e 1.54→1.35–1.46 —— 仍 **>1.15**。")
A("")
A("可再开的杠杆（本班次未实拍量化，按预期收益排序，供协调者定夺）：")
A("1. **夜间 bloom**（main.js `quality.bloomStrength` 0.40→0.28–0.32，或夜乘子 `1−nightF·0.42`→`0.55–0.60`）：")
A("   顶带 0–180 行霓虹窗/牌被 bloom 光晕抬亮；m7 不写 bloom 三参数，这是 main.js 的合法旋钮（**未测**，建议 1 张 `--eval` 验证）。")
A("2. **megacity 夜间发光总量**（`megacity.materialGroups.{windows,ads,cyan,...}` 或 `neon_life` billboard 强度 ×0.85–0.9）：顶带 83% 来自天际线，")
A("   收益最大但触碰 m10「外观不变」约束 → 需要协调者把它作为显式 R10 调参决策（并复验 layoutHash 不变）。")
A("3. **m7 `uToeW 1.2–1.5`**（m7 sensitivity：uToeW 2.0 → median +0.54、dark 0；对 hub 底带增益最大）。")
A("4. **m2 `uGain 1.15–1.3` / `tune.spread 1.25 / segment 1.4 / glint 1.6`**（只抬湿地层，对 T/B 有利，幅度 ~+1–2 底带）。")
A("5. **uVignette 0.26→0.34–0.40**（main.js 写；暗角压顶/底两角，对顶带约 −2~−4，未测）。")
A("6. 若以上都不够：**在 R10 记分卡里明确 T/B 目标对 skyline 三视点不可达**（R9 报告已指出这是「天际线视图固有性质」，")
A("   或把 T/B 评分改为「顶带非几何（sky-only）占比」口径）。")
A("")
A("---")
A("")
A("## 5. 专章：site_n / site_w median 68/61（目标 ≤50）")
A("")
A("- 行剖面（`r9_site_n.png`）：顶带 57.6 / 中带 62.7 / 底带 **81.8**；行 360–720 = 79.3 / 81.0 / 82.6，")
A("  颜色 R≈26–31、G≈89–93、B≈130–136 → **青绿色（G/B 主导）大平面**；cyan 色窗占 59.4%。`r9_site_w.png` 同类（底带 71.1，cyan 52.3%）。")
A("- 归属：下半幅的**晶簇场（`crystal` 材质 emissive 0x36d8bd、emissiveIntensity 0.9）** + 湿地/地面 + 远景霓虹；")
A("  顶带本身是暗的（site_n T/B 0.70），所以 **m6 sky v4 对这两个视点的 median 几乎无影响**（m6 自己也预测 67.1 / 60.2）。")
A("- m7 v4 默认（白平衡/split/toe）CPU 模型：site_n 68.07→67.88、site_w 61.11→60.61（几乎不变：保亮度、只调色）。")
A("- 曝光：`median ∝ rel^1.02` → M=0.44 时 site_n ≈ 59.5、site_w ≈ 53.4；M=0.42 → 57.0 / 51.1；**要 ≤50 需 M≈0.37**（在 WP 0.42–0.58 之外，")
A("  且会把 hub median 压到 ~22、start ~35）。")
A("- 结论：**六视点「median 全部 ≤50」在本轮模块集合下只有 4/6（start/hub/site_s/site_e）可达**；")
A("  site_n/site_w 需要：① 降低晶簇场/近景青绿亮度（props/crystal emissive 或街灯/环境光），② 或大幅降曝光，③ 或接受两项超线。")
A("  m1 默认把 `NIGHT_GROUND` luma +22%（下向半球光提底）与 m2 v2 湿地面增亮会**进一步推高**这两个视点，集成后务必复验。")
A("")
A("---")
A("")
A("## 6. R10 推荐默认值表（落点 main.js + m1/m2/m6/m7/m10）")
A("")
A("> 依据：本表 §3 真机敏感度 + m1/m2/m6/m7/m9/m10/m11 各自 REPORT 的已实现键名/默认值。")
A("> 「R9 树验证值」= 我在 faf9383 树上实拍验证过的等价旋钮（`final_*`）；R10 模块集成后按「R10 落点值」逐键写即可，")
A("> 所有值都能用 `__RSB` 运行时改写复验。")
A("")
A("| 落点（文件/键） | R9 现状 | R9 树验证值（本班实拍） | **R10 推荐默认** | 预期效果 |")
A("|---|---|---|---|---|")
A("| **main.js** 夜间曝光乘子 `(1−nightF·M)` | 0.50 | **0.44**（`s_exp044`/`final_*`） | **0.44**（区间 0.42–0.45；均值>46→0.42，hub 过暗→0.45） | 六视点 median −4.5~−5.5（六视点均值 50.4→≈44–45）；T/B 不变；clip −0.1；B/R +0.07→由 m7 抵消 |")
A("| **main.js** `sky.uGlowW` | 0.85 | **0.70** | **0.70**（m6 重加权后 0.70–0.85，线性；m6 建议最大值 0.85） | start 顶带 −1.1、mean −0.4；hub mean −0.8；T/B −0.02…−0.03 |")
A("| **main.js** `env.tune.fogScale` | 0.977 | 0.977（0.90/1.10 实测 ≤±0.5） | **0.977**（保持 1100 m 72.0% 约定；1.00–1.05 可选，仅 −0.5 mean） | 3 视点 mean −0.3~−0.5（弱） |")
A("| **main.js** `env.tune.fogColorMul` | 0.85 | 0.85（0.65 实测变亮+0.75、T/B +0.03） | **0.85**（保持；m1 新 NIGHT_FOG 已把色相 B/R 3.75→2.05） | 不动 |")
A("| **main.js** `wetGround` 创建 opts.tune | `{wetness .40, refl 1.25, ripple .30}` | `{wetness .46, refl 1.60, ripple .30}` | **m2 v2 推荐**：`{ wetness: 0.40, refl: 1.00, ripple: 0.50, spread: 1.00, segment: 1.00, glint: 1.00, showGain: 1.00 }`（v2 层已 1.5× v1；如仍偏暗 refl 1.10–1.20、spread 1.2） | v2 层 mean +1.5× / p99 1.86×，底带 +1~2 → T/B −0.02~−0.04；B/R 层内 3.93→3.31 |")
A("| **main.js** `post.final.uniforms` | （uExposure 1） | `uExposure=0.88`（等价 M=0.44） | 无需写 uExposure（uExposure 保持 1，曝光走 `toneMappingExposure`） | — |")
A("| **main.js** 新接：(m7) `fu.uLightning = env.flash || 0` | 无 | — | 按 m7 REPORT 接线（缺省 0 = 无操作） | 闪电眩光 |")
A("| **m1** `env.tune.nightKeyWarm` | 0（新键） | keyB 0.80 / hemiB 0.86（`final_*`）≈ **nightKeyWarm 0.5** | **0.25–0.50**（m1 默认 0 已把夜板 B/R ×0.852；若集成后 B/R < 1.8 回调 0–0.25） | ΔB/R −0.02~−0.03；cyan +1.7~+4.4 pp；luma 几乎不变 |")
A("| **m1** `env.tune.nightFillWarm` | 0（新键） | fillCyan×0.60 / fillMag×1.30 ≡ **1.0** | **0.5–1.0**（B/R 偏高取 1.0；青色窗 −3.9 pp） | ΔB/R −0.04…−0.08；mag +1.0 pp |")
A("| **m1** `env.tune.stormLift` | 1（新键，默认 1） | `stormLiftM1 1.45` @M=0.44 → storm median **35.9** | **1.6**（M=0.44；1.5 @M=0.45；1.8 @M=0.42；M=0.50 保持 1.0） | 暴风 median 30.4→38.0–39（`∝F^1.05`）；T/B 0.87→1.14；B/R 1.09→0.89；mag 26.6→36.7% |")
A("| **m1** `env.tune.{nightHemi,nightAmb,fillScale}` | 1 | — | **1**（保持） | — |")
A("| **m2** `wet_ground.tune`（见上） + `setShow` | tune 3 键 | — | 新 4 键默认 1；`setShow(level, phase, program)` 由 m5 驱动 | 演出时倒影脉动 / 节目色 |")
A("| **m6** `sky` 新 uniform | uRain/uCloud/uDomeH/uHaloW 默认 1、uShowProg 0 | — | **uRain 1、uCloud 1.0（1.0–1.15 压顶可到 1.15）、uDomeH 0.85–1.0（想再压顶取 0.85）、uHaloW 1.0、uShowProg 由 m5 写** | 天空-only 顶带 67–73→29–37（m6 CPU）；真机顶带 −3…−7（§4.1 修正） |")
A("| **m7** `post.final.uniforms` 新键 | 新键默认 `uWarmW/uToneW/uToeW/uLightW=1` | `postSplit 0.55`（≈ `uToneW` 1.0 的 0.75 冷权重 + WB 的等效） | **uWarmW 1.0、uToneW 1.0（B/R<1.8 时 0.9；>2.1 时 1.15–1.3）、uToeW 1.0（hub 仍死黑可 1.1–1.3）、uLightW 1.0、uRainLensW 1.0–1.2** | m7 CPU：六视点 B/R 2.49→1.99、cyan 29.9→32.3%、mag 2.84→3.90%、median 50.43→50.20、hub dark 1.57→0.05% |")
A("| **m10** `megacity.js` v5 | — | — | 无调参键（layoutHash/appearance 不变）。性能：hi draws ≤80 / tris ≤540k；新 `mega_sky_crown` 14 挂点只在 `showMounts`/`stats.crown` 暴露 | **注意**：crown 14 挂点 + m9 低空全息 + m11 光束会在夜间加亮天空线 → 集成后首张真机图需复算 median/T/B |")
A("| **m9** `sky_holo.tune` | `{intensity:1, low:1}` | — | **intensity 1、low 0.8–1.0**（若新增低空 2 体把 median/T/B 推高则降 low 到 0.6–0.8） | 低空 2 体 photo 可见 3.6–4.0% 画面 |")
A("| **m11** `show_beams.tune` | 默认 | — | 默认（uShow 门控，show=0 不可见；不影响基线六视点） | show 期间 12–20 道光束 |")
A("| **m5** `night_show` | — | — | 默认 120 s/28 s 周期；演出视点 B/R 2.50（base10 show_hub）需靠 m7 uWarmW/uToneW 收 | — |")
A("")
A("---")
A("")
A("## 7. 判据达标预测（R9 树实测 → R10 集成树预测）")
A("")
A("### 7.1 R9 树组合实测（`final_*`，曝光 0.44 + glow 0.70 + wet .46/1.60 + keyB .80/hemiB .86 + fill .60/1.30 + split .55 [+stormLiftM1 1.45]）")
A("")
A("| 视点 | R9 | final 实测 | Δ | 判据 | 结果 |")
A("|---|---:|---:|---:|---|---|")
for name, v in [("final_start", "start"), ("final_hub", "hub"), ("final_site_e", "site_e"), ("final_storm", "storm")]:
    x = FIN[name]["final"]; b = FIN[name]["r9"]
    vd = FIN[name]["verdict"]
    txt = ", ".join("%s=%s" % (k, "✓" if val else "✗") for k, val in vd.items())
    A("| %s | med %.2f / B/R %.2f / T/B %.2f | med **%.2f** / B/R **%.2f** / T/B **%.2f** / clip %.2f / hbar %.2f%% %.1fpx | med %s / B/R %s / T/B %s | %s |" % (
        v, b["median"], b["B/R"], b["T/B"], x["median"], x["B/R"], x["T/B"], x["clip_any_pct"], x["hbar"], x["hbar_thick"],
        sg(x["median"] - b["median"], 2), sg(x["B/R"] - b["B/R"], 3), sg(x["T/B"] - b["T/B"], 3), txt))
A("")
A("- `final_start`：mean %.2f / median %.2f / clip %.2f%% / T/B %.3f / B/R %.3f / hbar %.2f%% %.2f px / cyan %.1f%% / mag %.1f%%" % (
    FIN["final_start"]["final"]["mean"], FIN["final_start"]["final"]["median"], FIN["final_start"]["final"]["clip_any_pct"],
    FIN["final_start"]["final"]["T/B"], FIN["final_start"]["final"]["B/R"], FIN["final_start"]["final"]["hbar"],
    FIN["final_start"]["final"]["hbar_thick"], FIN["final_start"]["final"]["cyan"], FIN["final_start"]["final"]["magenta"]))
A("- `final_hub`：mean %.2f / median %.2f / clip %.2f%% / T/B %.3f / B/R %.3f / hbar %.2f%% / dark %.2f%%（死黑；m7 toe 抬底会修正，m7 模型 hub dark 1.57→0.05%%）" % (
    FIN["final_hub"]["final"]["mean"], FIN["final_hub"]["final"]["median"], FIN["final_hub"]["final"]["clip_any_pct"],
    FIN["final_hub"]["final"]["T/B"], FIN["final_hub"]["final"]["B/R"], FIN["final_hub"]["final"]["hbar"], FIN["final_hub"]["final"]["dark_pct"]))
A("- `final_site_e`：mean %.2f / median %.2f / clip %.2f%% / T/B %.3f / B/R %.3f / hbar %.2f%% %.1f px" % (
    FIN["final_site_e"]["final"]["mean"], FIN["final_site_e"]["final"]["median"], FIN["final_site_e"]["final"]["clip_any_pct"],
    FIN["final_site_e"]["final"]["T/B"], FIN["final_site_e"]["final"]["B/R"], FIN["final_site_e"]["final"]["hbar"], FIN["final_site_e"]["final"]["hbar_thick"]))
A("- `final_storm`：mean %.2f / median %.2f / clip %.2f%% / T/B %.3f / B/R %.3f / magenta %.1f%%" % (
    FIN["final_storm"]["final"]["mean"], FIN["final_storm"]["final"]["median"], FIN["final_storm"]["final"]["clip_any_pct"],
    FIN["final_storm"]["final"]["T/B"], FIN["final_storm"]["final"]["B/R"], FIN["final_storm"]["final"]["magenta"]))
A("")
A("### 7.2 R10 集成树预测（m1 默认夜板 + m2 v2 + m6 v4 + m7 v4 + 本表 §6 默认）")
A("")
A("六视点 median 投影（底 = m7 v4 CPU 模型在 R9 六视点上的预测 `audits/pred_v4_stats.json`；再按 `median ∝ rel^1.02` 套 M）：")
A("")
A("| M（main.js 夜曝光乘子） | start | hub | site_n | site_s | site_e | site_w | 均值 | >50 个数 |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for k in ["M=0.50", "M=0.47", "M=0.45", "M=0.44", "M=0.42"]:
    v = S["projection_m7_base"][k]
    A("| %s | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | **%.2f** | %d |" % (
        k, v["medians"]["start"], v["medians"]["hub"], v["medians"]["site_n"], v["medians"]["site_s"],
        v["medians"]["site_e"], v["medians"]["site_w"], v["mean"], v["n_over_50"]))
A("")
A("上表未含：m1 夜板 luma +0.8%（+0.4）、m6 v4 天空（median −0.2…−1）、m2 v2（+0.2…0.5）、m9 低空全息 + m10 crown（+0.5…+1.5）→")
A("**M=0.44 时六视点 median 均值预测 ≈ 44.5–45.8（≤46 ✓）**，M=0.45 时 ≈ 45.5–46.8（临界），M=0.42 时 ≈ 42.5–43.8。")
A("")
A("| 判据 | R9 基线 | R10 集成预测（M=0.44，§6 默认） | 结论 |")
A("|---|---|---|---|")
A("| 六视点 median 均值 ≤46 | 50.43 | **44.5–45.8** | ✅ 预期达标（M=0.44；若实测 >46 降 0.42） |")
A("| 六视点 median 全部 ≤50 | 4/6（site_n 68.1 / site_w 61.1） | start ~41–42 ✓、hub ~28 ✓、site_s ~41 ✓、site_e ~40 ✓；**site_n ~59–61 ✗、site_w ~53–55 ✗** | ⚠️ 4/6；§5 需额外处理 |")
A("| clip < 1.2% | 0.42%（max 0.72%） | 0.3–0.6% | ✅ 预期达标 |")
A("| T/B ≤1.15（start/hub/site_e） | 1.58 / 1.85 / 1.51 | **1.38–1.50 / 1.65–1.82 / 1.35–1.48**（§4.2） | ❌ 不达标；需 §4.2 额外杠杆或改口径 |")
A("| B/R ≤2.1 | 均值 2.49（6/6 超） | m7 默认 1.99（六视点）；叠 m1 夜板 ×0.852 → **≈1.70–1.90**；本班 R9 树实测 2.04/1.76/1.72 | ✅ 预期达标（若 <1.7 回调 m7 uWarmW 0.7–0.8） |")
A("| hbar ≤3.5%、厚 ≤10 px | 0.39–2.24%、6.6–9.3 px | final 实测 0.32–1.97%、6.0–7.9 px；m7 不改光条权重 | ✅ 预期达标 |")
A("| 暴风 median ≥38 | 30.37 | m1 stormLift=1.0@M0.50 → 39.6/38.8/38.0（m1 模型）；**M=0.44 需 stormLift 1.63**（本班实测 S=1.45→35.9） | ✅ 取 stormLift 1.6 时预期 38–39（紧）；1.7 更稳 |")
A("| 暮/昼不变 | 62.3 / 131.3 | m1/m7/m6 都断言 night gate=0 位级不变；本班未重拍暮/昼（m13 base10：dusk 61.07 / day 130.82） | ✅（R10 模块 selftest 保证） |")
A("")
A("### 7.3 风险清单（按严重度）")
A("")
A("1. **T/B ≤1.15 三视点不可达**（§4）：m6 的预测模型 f=1 与真机天空占比 17% 矛盾；若不追加杠杆，预期 1.35–1.82。")
A("2. **site_n / site_w median ≤50 不可达**（§5）：亮区在下半幅晶簇场；M 需 ~0.37 才能压到 50。")
A("3. **stormLift 与曝光乘子耦合**：M 每降 0.01，storm median −约 0.9；M=0.44 时 stormLift 必须 ≥1.6（m1 默认 1.0 只够 M=0.50）。")
A("4. **m9 低空全息 + m10 crown + m11 beams 加亮天空线**：按 m9 自报覆盖 3.6–4.0% 画面，可能把 median/T/B 再推高 ~0.5–1.5；首张集成真机图需复算。")
A("5. **m1 默认 stormLift=1 与 m1 夜板同时生效**：m1 的 NIGHT_FOG luma +4.2% 与 stormLift 的雾色倍率叠加，M=0.44 若 storm 过亮（>42）把 stormLift 降到 1.4–1.5。")
A("6. `final_hub` 在 M=0.44 下 dark% 4.66%（R9 树无 m7 toe）；m7 `uToeW=1` 是必选项（其模型 hub dark 1.57→0.05），否则 hub 会「死黑」。")
A("")
A("---")
A("")
A("## 8. 复验命令")
A("")
A("在 `.ultramath/smy30sq63/m14/` 下（确定性：无随机、固定输入；`audits/*.json` 可逐字节重建）：")
A("")
A("```bash")
A("# 1) 统计/敏感度/预算（读 sweeps + R9 预览图；~1 s）")
A("PYTHONHASHSEED=0 python3 scripts/analyze.py")
A("# 2) 重建本报告（读 audits/*.json）")
A("PYTHONHASHSEED=0 python3 scripts/make_tuning_r10.py")
A("# 3) 自检（22 张 previews + audits + TUNING-R10.md 数字一致性；exit 0 打印 JSON）")
A("../../../.scratch/node/bin/node out/selftest.mjs")
A("# 4) 重拍全部 22 张（resume-safe：已有 png+json 的跳过；~30 min；每次只开 1 个 Chrome）")
A("PYTHONHASHSEED=0 python3 scripts/run_jobs.py")
A("#    或单张（示例：final_start）")
A("python3 - <<'EOF'")
A("import sys, json; sys.path.insert(0,'scripts'); import m14lib")
A("cfg = json.load(open('scripts/final_cfg.json'))")
A("print(' '.join(m14lib.shot_cmd('final_start', 'start', cfg)))")
A("EOF")
A("```")
A("")
A("**集成后（R10 树）复验配方**：把上述 eval 换成 R10 真键（`__RSB.env().tune.nightKeyWarm=0.5`、")
A("`__RSB.env().tune.nightFillWarm=1.0`、`__RSB.env().tune.stormLift=1.6`、`__RSB.post().final.uniforms.uToneW=1.0`）")
A("——或用 m13 `shot10.mjs --view=<v> --day=0.02 --photo --wait=2500` 拍 R10 六视点后跑 `scripts/stats.py`：")
A("")
A("```bash")
A("# R10 集成后六视点 + storm + 追尾/演出（m13 shot10；--eval 写 main.js 调好的默认后不再需要 eval）")
A("for v in start hub site_n site_s site_e site_w; do")
A("  .scratch/node/bin/node ../m13/scripts/shot10.mjs previews/r10_$v --view=$v --day=0.02 --photo --wait=2500")
A("done")
A(".scratch/node/bin/node ../m13/scripts/shot10.mjs previews/r10_storm --view=start --day=0.02 --photo --wait=2500 --storm \\")
A("    --eval='window.__RSB.pinStorm(\"front\", -80)'")
A("python3 scripts/stats.py previews/r10_*.png --out=audits/r10_real_stats.json")
A("```")
A("")
A("---")
A("")
A("## 9. 遗留 / 未做")
A("")
A("1. **未在 R10 集成树实拍**：本班按 WP 在 R9 faf9383 树上扫参；§7.2 的 R10 预测来自 m1/m2/m6/m7 报告 + 本班 R9 真机敏感度的叠加，")
A("   未含 m9 低空全息 / m10 crown / m11 光束 / m3 云闪的实际像素增量（需集成后首轮真机图复算）。")
A("2. **未独测的旋钮**：夜间 bloom（`quality.bloomStrength` / 夜乘子）、`uVignette`、`megacity` 发光总量、m7 `uToeW>`1、")
A("   逐视点（site_n/site_w）的湿地/晶簇场去亮——因 22 张预算用尽，均为估计（§4.2 已排序）。")
A("3. **site_n/site_w 未拍**：按 WP 只拍 START+HUB(+site_e/storm)；它们的分析基于 R9 存档图 + m13 base10 同日图。")
A("4. `h_glow070` 的 HUB 基线用 R9 存档 `r9_hub.png`（与 m13 base10_hub 一致，无同日控制图）；HUB 噪声量级同 START（±0.5）。")
A("5. 噪声：单张复拍 band mean ±0.7；表里 |Δmean|<0.7、|ΔT/B|<0.03 的条目仅作参考。")
A("")
A("---")
A("")
A("## 附录 A：22 张清单（`audits/sweep_stats.json` + `previews/<name>.{png,json}`）")
A("")
A("| # | name | 视点 | storm | cfg | mean | median | T/B | B/R | 耗时 s |")
A("|---:|---|---|---|---|---:|---:|---:|---:|---:|")
jobs = json.load(open(os.path.join(HERE, "jobs_r10.py")).__str__()) if False else None
names = ["s_base", "s_exp044", "s_exp054", "s_glow070", "s_glow100", "h_glow070", "s_fogS090", "s_fogS110",
         "s_fogC065", "s_warm1", "s_warm2", "s_fillRatio", "s_wet020", "s_wetRefl19", "s_postS060", "s_postS035",
         "storm_lift080", "diag_nosky", "final_start", "final_hub", "final_site_e", "final_storm"]
for i, n in enumerate(names, 1):
    x = SW[n]; s = x["stats"]
    cfg = x["cfg"]
    if cfg == "FINAL":
        cfg = json.load(open(os.path.join(HERE, "final_cfg.json")))
    cfg_s = json.dumps(cfg, separators=(",", ":")) if cfg else "{}"
    A("| %d | `%s` | %s | %s | `%s` | %.2f | %.2f | %.3f | %.3f | %.0f |" % (
        i, n, x["view"], "yes" if x["storm"] else "no", cfg_s[:120], s["mean"], s["median"], s["T/B"], s["B/R"],
        x["timing"]["totalMs"] / 1000.0))
A("")
A("（`diag_nosky` 的 cfg 为 `{}`，另带 1 条 raw eval 隐藏天空；`storm_lift080` 另有 `pinStorm(\"front\",-80)`；`final_storm` 同。）")
A("")
txt = "\n".join(L) + "\n"
outp = os.path.join(OUT, "out", "TUNING-R10.md")
os.makedirs(os.path.dirname(outp), exist_ok=True)
open(outp, "w").write(txt)
print("wrote", outp, len(txt), "bytes,", len(L), "lines")
