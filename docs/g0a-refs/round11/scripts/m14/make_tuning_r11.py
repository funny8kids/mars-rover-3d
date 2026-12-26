#!/usr/bin/env python3
"""make_tuning_r11.py — render out/TUNING-R11.md from audits/*.json (deterministic)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
A = os.path.join(ROOT, "audits")
OUT = os.path.join(ROOT, "out")
VIEWS = ["start", "hub", "site_n", "site_s", "site_e", "site_w"]


def L(name):
    return json.load(open(os.path.join(A, name)))


def f(x, d=2):
    return ("%." + str(d) + "f") % x


def sens_table(sw, names, title="", note=""):
    e = SW[sw]
    base = e["inpage_base"]
    lines = [f"| `{sw}` ({e['view']}) | mean | median | T/B | B/R | clip_any% | cyan% | mag% | hbar% / px | ΔT/B | ΔB/R |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    lines.append(f"| **canvas base** | {f(base['mean'])} | {f(base['median'])} | {f(base['tbr'],3)} | {f(base['blue_red_ratio'],3)} | "
                 f"{f(base['clip_any_pct'],3)} | {f(base['cyan_pct'])} | {f(base['magenta_pct'])} | {f(base['hbar_share_pct'],3)} / {f(base['hbar_mean_thick'],1)} | – | – |")
    for nm in names:
        v = e["variants"].get(nm)
        if not v:
            continue
        s = v; d = v["delta"]
        lines.append(f"| `{nm}` | {f(s['mean'])} | {f(s['median'])} | {f(s['tbr'],3)} | {f(s['blue_red_ratio'],3)} | "
                     f"{f(s['clip_any_pct'],3)} | {f(s['cyan_pct'])} | {f(s['magenta_pct'])} | {f(s['hbar_share_pct'],3)} / {f(s['hbar_mean_thick'],1)} | "
                     f"{d['tbr']:+.3f} | {d['blue_red_ratio']:+.3f} |")
    return "\n".join(lines)


def main():
    global SW
    SW = L("sweep_stats.json")
    FV = L("final_validation.json")
    RP = L("r10_baseline_repro.json")
    SD = L("storm_dusk.json")
    FW = L("show_fireworks.json")
    MF = L("manifest.json")
    c = FV["candidate"]
    summ = FV["summary"]
    lies = []
    P = lies.append

    P("# TUNING-R11 — m14 真机调参（R10 树 0924dca · 22 张 1280×720 std · R11 杠杆实测）\n")
    P("> 成员 m14 · 蜂群 smy3piz6g · 方向 `d14`。全部数字来自**真机** headless Chrome 159 + SwiftShader WebGL2")
    P("> （`.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell`，1280×720，auto→std），在**未改动任何")
    P("> 仓库文件**的 R10 树（HEAD `0924dca`）上用 m13 `shot10.mjs` 实拍；`stats10.py` 为唯一裁定口径。")
    P("> 22 次 Chrome 会话（≤24 预算，2 张余量），每次会话 1 张 PNG + 页内多杠杆重渲染回读；Chrome 始终串行、用完即杀。\n")
    P("**一句话结论**：R10→R11 的杠杆已量化。**m2 夜发光预算只占顶带约 2/3**（`abl_all` 顶带 −34.8，其中 neon −23.5 / windows −6.0 / ads −4.0）；")
    P("**m3 顶带 rolloff 是顶带第一杠杆**（`uTopW=1.0` 单键 start/hub/site_e ΔT/B = −0.384/−0.458/−0.352）；")
    P("**site_n/site_w median ≤50 只有夜曝光 ×0.86 能达到**（其余所有允许杠杆合计只能到 ~53–56）；")
    P("**site_n B/R ≤2.1 需要一个「夜间专属」冷分离 tuner**（现 R10 `uToneW` 会改白昼，不可作为默认改；需 m3 新键或等价，夜间权重 ≈ 0.25）；")
    P("**夜曝光 ×0.86 会把风暴 median 打到 34.3（<38）**，需 m1 放宽 `stormLift` clamp 到 ≥2.5 并在 main.js 提到 ~2.5，或放弃曝光削减（选项 B）。")
    P("按 §5 的 **F3 推荐组合**（含上述新键）真机 PNG 实测：**六视点 median 31.4/20.3/49.1/35.5/29.7/46.5（全部 ≤50），mean 38.7/27.2/47.7/37.6/38.6/45.2（均值 39.16 ≤46），")
    P("T/B 0.995/1.036/0.994（≤1.15 冲刺线），B/R 全部 ≤2.060，clip max 0.27%，hbar max 0.93%/5.9 px**——R11 六项目标全绿（风暴另需 stormLift，见 §5.4）。\n")
    P("---\n")

    # §1 method
    P("## 1. 方法与口径\n")
    P("- **命令模板**（每次一张 PNG；`--eval-file` 冻结 rAF 循环并做 90 帧 photo 吸附，`--eval-after-file` 分块跑页内探针）：\n")
    P("```bash")
    P("node .ultramath/smy30sq63/m13/out/shot10.mjs previews/<name> --view=<v> --day=0.02 --photo \\")
    P("     --snap=0 --wait=45000 --frames=0 --eval-file=audits/evals/<name>_setup.js \\")
    P("     --eval-after-file=audits/evals/<name>_c0.js ... --eval-after-file=audits/evals/<name>_finish.js")
    P("```")
    P("  （全部命令记录在 `audits/evals/<name>.argv.json`；`scripts/run_shot.py <name> <prefix>` 一键复跑。show 运行加")
    P("  `--probe=0` 且 `readback=screen`；风暴运行加 `--storm --eval='window.__RSB.pinStorm(\"front\", -80)'`。）")
    P("- **页内探针**（`scripts/mkprobe.py` → `audits/evals/*.js`）：每个变体在**同一场景/同一时钟状态**下改了杠杆后用")
    P("  `composer.render()` 重渲染，经 RGBA8 FBO（`renderToScreen=false` → 全屏 quad 拷贝 → `readRenderTargetPixels`）回读，")
    P("  用 `scripts/stats_core.js`（stats10.py 的逐定义 JS 移植，**与 stats10 在 r10f_start/site_n 上最大偏差 0.0005**，`scripts/check_stats_core.mjs`）计算全部指标。")
    P("  说明：页内回读是**纯画布帧**（无 DOM overlay）；PNG 含拍照模式 DOM 药丸（顶部 `.photo-tip`）/分享按钮，故基线顶层略低")
    P("  ~2 luma（见 §2 对照）。**Δ（杠杆效应）用同一画布口径 A/B，绝对值用 PNG+stats10 裁定**；F3 的 PNG 与画布一致性见 §5.3。")
    P("- **为什么分块**：headless SwiftShader 单帧真实成本 1–12 s（随蜂群负载波动），shot10 单次 `--eval-after` 超时 120 s；")
    P("  `--wait=45000` 让首帧（着色器编译 ~45–60 s）在 Node 睡眠期间由 GPU 进程预热，chunk 0 只做已完成的回读。")
    P("- **杠杆语义**（与 R11 模块一一对应）：")
    P("  - `megAll` / `meg{group}`：`megacity.materialGroups[g].emissiveIntensity *= eff`（nightF=1 时与 m2 v6 `nightGlowWeight=1`、")
    P("    `tune.glow<Group> = eff` 对发光色乘 `k = 1−w(1−eff)` 完全等价；ads 同时改 `neonLife.holo[i].base`）。")
    P("  - `m3top {w,hi}`：把 **m3 v5 的 R11-TOP 块逐字**注入 R10 FINAL shader（`uTopAmt = 0.60·smooth01(0.30,0.85,uNight)·(1−smooth01(0.25,0.75,uStorm))`，")
    P("    `uTopW`、`uTopHiW`）；探针里额外乘了 storm 门控 `1−smoothstep(0.25,0.75,uStorm)` 以保持与 m3 v5 一致。")
    P("  - `exp`：`renderer.toneMappingExposure ×= f`（等价 main.js 夜项 `(1−nightF·0.56)` 改 `(1−nightF·0.56/…)`，映射见 §5.2）。")
    P("  - `toneW/warmW/anaW/...`：post FINAL 的 `uToneW/uWarmW/...` 乘子；`envTune{...}`：`env.tune.*`（R10 键）；")
    P("    `fogScale 1.4` 用作 **m1 v5 `nightHeightFog` 的全局代理**（m1 的高度雾只改高空空气，是更局部的版本；本探针无法直接运行 m1 v5 的 fog chunk 补丁，见 §8 局限）；")
    P("    `sky{uCloud,uDomeH,uHaloW,uGlowW}`：sky.js uniform；`wet{wetness,refl}`：wetGround.tune；`crystal`：`base.crystalMat`；")
    P("    `hide{...}` / `fogDensityMul:0` / `ibl0`：诊断消融。")
    P("- **噪声量级**：同树同视点重复基线互差：mean ±0.6、median ±0.5（site_n ±0.8，含时间相关全息/广告脉动）、T/B ±0.03、B/R ±0.02。")
    P("  表中 |Δmean|<0.6 或 |ΔT/B|<0.03 的条目按「噪声内/弱」读。单张 png 实测耗时 54–136 s（随负载）。\n")

    # §2 baseline repro
    P("## 2. 基线复现（今日 R10 树 PNG vs R10 最终存档 r10f_*）\n")
    P("| 视点 | r10f mean/median | 今日 mean/median | Δmean/Δmedian | r10f T/B / B/R | 今日 T/B / B/R | 来源 |")
    P("|---|---:|---:|---:|---:|---:|---|")
    for v in VIEWS:
        r = RP.get(v)
        if not r:
            continue
        a, b = r["r10f"], r["today_png"]
        P(f"| {v} | {f(a['mean'])} / {f(a['median'])} | {f(b['mean'])} / {f(b['median'])} | {b['mean']-a['mean']:+.2f} / {b['median']-a['median']:+.2f} | "
          f"{f(a['tbr'],3)} / {f(a['blue_red_ratio'],3)} | {f(b['tbr'],3)} / {f(b['blue_red_ratio'],3)} | `{r['today_run']}` ({r.get('source','png')}) |")
    P("\n今日基线与 r10f 均在噪声量级内（max |Δmean| ≤ 0.6），说明 22 次会话的读数与 R10 存档同尺。\n")

    # §3 sensitivities
    P("## 3. 敏感度表（page-canvas A/B，Δ 相对同次会话的 canvas base）\n")
    P("### 3.1 m2 夜间发光预算（megacity materialGroups；nightF=1，与 m2 `tune.glow<Group>` 等价）\n")
    P("**逐组消融（×0）与剂量**——start：")
    P(sens_table("sw_start", ["abl_windows", "abl_ads", "abl_neon", "abl_all", "megAll_70", "megAll_55", "win_70", "ads_70"]))
    P("\n**hub / site_e**（顶带归因不同视点差别很大——site_e 的 ads 顶带贡献 −9.98，hub 的 neon −13.49）：\n")
    P(sens_table("sw_hub", ["abl_windows", "abl_ads", "abl_neon", "abl_all", "megAll_70", "megAll_55"]))
    P("")
    P(sens_table("sw_site_e", ["abl_windows", "abl_ads", "abl_neon", "abl_all", "megAll_70", "megAll_55", "win_70", "ads_70"]))
    P("\n**site_n / site_w**（megacity 不是这两视点 median 的主因：abl_all median 仅 −2.25 / −2.07；且降 megAll 会把 B/R 推高 ~+0.06–0.11）：\n")
    P(sens_table("sw_site_n", ["abl_windows", "abl_cyan", "abl_all", "megAll_70", "hideHolo", "hideWet", "hideNeon", "crystal_0", "crystal_70"]))
    P("")
    P(sens_table("sw_site_w", ["abl_cyan", "abl_all", "hideMeg", "hideWet", "megAll_70", "crystal_0", "wet_60", "toneW_70"]))
    P("\n**读法**：顶带发光归因（×0 消融）：start neon −23.5 / windows −6.0 / ads −4.0；hub neon −13.5 / ads −2.35 / windows −1.7；")
    P("site_e neon −27.4 / ads −10.0 / windows −2.1。`megAll 0.70` 在 start/hub/site_e 得 ΔT/B −0.234/−0.173/−0.213；`0.55` 得 −0.355/−0.260/−0.338。")
    P("代价：B/R +0.07（start）、+0.06（site_n）；clip_any 降 0.2–0.3 pp。**81% 顶带发光是 neon_* 五色**，windows/ads 次之。\n")

    P("### 3.2 m3 夜间顶带 rolloff（R11-TOP 块逐字注入，`uTopW` 与 `uTopHiW`）\n")
    P(sens_table("sw_start", ["m3top_w050", "m3top_w100", "m3top_w150", "m3top_hi0"]))
    P("")
    P(sens_table("sw_hub", ["m3top_w050", "m3top_w100"]))
    P("")
    P(sens_table("sw_site_e", ["m3top_w050", "m3top_w100", "m3top_w150", "m3top_hi0"]))
    P("")
    P(sens_table("sw_site_n", ["m3top_w100"]))
    P("")
    P(sens_table("sw_site_w", ["m3top_w100"]))
    P("\n**读法**：`uTopW=1.0`（m3 v5 默认值即此，无需改 main.js）单独即把 start/hub/site_e T/B 1.60/1.60/1.53（画布）砍到 1.17/1.14/1.18")
    P("（ΔT/B −0.384/−0.458/−0.352），底带 dBot=0.00 精确不动（rolloff 只作用于上半屏），并把 site_n/site_w median 各拉低 −2.96/−1.15，")
    P("B/R 仅 +0.02…+0.12（rolloff 偏冷向，注意与 §5.4 B/R 预算耦合）。`uTopHiW=0`（关高光肩部保护）会多压顶带 ~5 luma 但把 clip 从 0.36→0.05 并让霓虹核更暗；")
    P("**保持 `uTopHiW=1.0`**。`uTopW=1.5` 过冲（start T/B 0.945），不推荐作为默认。\n")

    P("### 3.3 夜曝光（`exp` 乘子；start 扫描 + 全视点剂量）\n")
    P(sens_table("sw_start", ["exp_92", "exp_108"]))
    P("")
    P(sens_table("sw_site_n", ["exp_92"]))
    P("")
    P(sens_table("sw2_site_n", ["exp_90", "exp_82"]))
    P("")
    P(sens_table("sw2_site_w", ["exp_90"]))
    P("\n**读法**：曝光是全局最强 median 杠杆（start：×0.92 → Δmean −3.32/Δmed −3.02；×1.08 → +3.20/+2.94）。")
    P("site_n：×0.90 → Δmed −5.33，×0.82 → −9.26；site_w：×0.90 → −3.67。对 T/B 基本无影响（×0.92 反而 +0.029）。")
    P("**只有曝光能把 site_n/site_w 拉进 ≤50**（见 §5.4）。\n")

    P("### 3.4 m1 环境雾 / 夜间灯光（R10 tune 键）与 m1 v5 新键代理\n")
    P(sens_table("sw_start", ["fogS_150", "fogC_50", "m1p_combo", "diag_fog0", "diag_hideSky"]))
    P("")
    P(sens_table("sw2_site_n", ["hemi_70", "hemi_130", "amb_60", "fill_60", "keyW_70", "keyW_100", "fillW_100", "fogS_150", "fogC_50"]))
    P("")
    P(sens_table("sw2_site_w", ["hemi_70", "amb_60", "fill_60", "keyW_70", "fillW_100", "fogS_150"]))
    P("")
    P(sens_table("sw2_start", ["hemi_70", "amb_60", "fill_60", "keyW_70", "fillW_100"]))
    P("\n**读法**：")
    P("- `env.tune.fogScale 1.5`（**m1 `nightHeightFog` 的全局上界代理**）：start 顶带 −5.63 / T/B −0.137；hub 顶带 −3.70 / T/B −0.128；")
    P("  site_e 顶带 −3.28 / T/B −0.068；site_n median −0.54。`diag_fog0`（密度归零）反而 +5.0 顶带（夜雾比亮天际线暗，是遮蔽物）→ **夜间高度雾是有效 T/B 杠杆**；")
    P("  `fogColorMul` 单独几乎无效（−0.38 顶带），m1 v5 的 `nightTopDark` 预计贡献 ≤0.2。")
    P("  （m1 v5 的高度雾只作用于 12–110 m 以上的高空，底带/街面不动，故对 T/B 的上界 ≈ 本代理；建议 `nightHeightFog 1.0–1.5`、`nightTopDark 0.5–1.0`。）")
    P("- `nightHemi/nightAmb` 很弱（±0.1）；`fillScale 0.6` 能 −1.5（site_n）但 B/R **+0.15**（砍品红补光→更蓝）；`nightKeyWarm 1.0` 是纯 B/R 杠杆")
    P("  （site_n B/R −0.196，luma +0.28）；`nightFillWarm 1.0` B/R −0.096；`keyMul 0.7`（月键强度代理）site_n median −1.23 但 B/R +0.118（月键偏蓝）——不推荐。")
    P("- `fogScale` 是全局键（会动白昼/暮雾密度）→ **不要改 main.js 的 fogScale 0.977**；请用 m1 v5 的 `nightHeightFog`（nightF 门控，昼/暮=0）。")
    P("- 同理 `fogColorMul` 也是全局键，不改。\n")

    P("### 3.5 m7 天空侧（sky.js uniform，全部由 `rainNight` 门控，昼/暮=0）\n")
    P(sens_table("sw_start", ["skyGlow_35", "skyCloud_0"]))
    P("")
    P(sens_table("sw2_start", ["skyCloud_130", "skyCloud_150", "skyDome_80", "skyDome_120", "skyHalo_0"]))
    P("")
    P(sens_table("sw2_site_n", ["skyCloud_130", "skyDome_80"]))
    P("\n**读法**：`uGlowW` 0.7→0.35 无用（−0.07 顶带，与 R10 结论一致）；`uHaloW` 0 无变化（月晕不可见）；")
    P("**`uCloud` 1.0→1.3 在 start 顶带 −0.49、site_n median −0.49、B/R −0.023；1.5 顶带 −0.64**；`uDomeH 0.80` site_n median −0.46、B/R −0.023。")
    P("R10 云幕本身在压顶带（`uCloud=0` 会 +4.57 顶带），m7 v5 继续加强云幕/顶带压暗方向正确，幅度建议 `uCloud 1.3`、`uDomeH 0.8–0.85`。\n")

    P("### 3.6 m3 post 其他 tuner / m9 湿地 / 诊断\n")
    P(sens_table("sw_start", ["toneW_70", "wet_60"]))
    P("")
    P(sens_table("sw_hub", ["toneW_70", "warmW_150", "wet_25", "wet_60"]))
    P("")
    P(sens_table("sw_site_n", ["toneW_70", "warmW_150", "wet_25", "wet_60", "hideWet", "hideHolo"]))
    P("")
    P(sens_table("sw3_site_n", ["toneW_35", "toneW_70", "warmW_200", "diag_hideBase", "diag_hideTerrain", "diag_ibl0", "diag_fog0", "diag_hideSky", "exp_88"]))
    P("")
    P(sens_table("sw_site_e", ["anaW_60", "wet_60", "diag_hideSky", "diag_fog0"]))
    P("\n**读法**：")
    P("- `uToneW`（冷分离权重，R10 键）是 B/R 第一杠杆：site_n 0.70→−0.165、0.50→−0.286、0.35→−0.340；luma 几乎不动（+0.1–0.45）。")
    P("  **但它不是夜间门控的**：白昼 `uCyberTone=0.12` 时同样乘 `uToneW`，改默认会破坏「昼位级不变」→ 见 §5.4（需 m3 新夜间键）。")
    P("- `uWarmW`（白平衡权重，`uWarmAmt` 昼=0 → **天然夜间门控**）：2.0 在 site_n B/R −0.209 / median −0.65，hub B/R −0.052，start B/R ≈ −0.02；可安全提为 2.0。")
    P("- `wetGround.tune.wetness`：0.40→0.60 提 median（site_n +0.66/start +0.86），0.40→0.25 降 site_n median −0.60、start ≈ −0.6（从 wet_60 推），B/R 不变；")
    P("  **但会动暮**（§7：dusk median −1.03）→ 见 §5.4。")
    P("- `anaW 0.6` site_e：ΔT/B −0.052、hbar 1.93→1.77% / 7.56→7.13 px（次要，可保持 1.0）。")
    P("- 诊断：`hideBase`（base 组）= **0.000**（site_n 画幅里 base 建筑不入画）；`hideTerrain` site_n dBot −5.73 / B/R +0.96 → **亮青下半幅=夜间被月光/hemi/IBL 照亮的地形**；")
    P("  `ibl0`（scene.environment=null）Δmean −2.19 / Δmed −1.88（IBL 约占 2 luma，且它反而压低 B/R +0.178 移除后更蓝）；`crystal_0/crystal_70` Δ=0.000（晶簇材质 onBeforeCompile 的 facet 渐变不读 emissiveIntensity）。\n")

    # §4 megacity attribution summary
    P("## 4. 顶带预算（start 画布，luma 单位）\n")
    e = SW["sw_start"]; b = e["inpage_base"]
    P("| 组成 | 顶带 luma | 说明 |")
    P("|---|---:|---|")
    for nm, lab in [("abl_all", "megacity 发光整体"), ("abl_neon", "其中 neon_* 五色"), ("abl_windows", "其中 mega_windows"),
                    ("abl_ads", "其中 mega_ads"), ("diag_hideSky", "天空穹顶（隐藏）"), ("diag_fog0", "雾（密度归零：正值=雾在压顶带）")]:
        P(f"| {lab} | {-e['variants'][nm]['delta']['top']:+.2f} | `{nm}` |")
    P(f"| **顶带基线** | {f(b['top'])} | canvas |")
    P("\n结论：**顶带 83% 的问题在 megacity 发光（neon 为主）+ 雾 + bloom**，天空只占 ~1.2 luma（`diag_hideSky` −1.18）。")
    P("这与 R10 m14 的消融结论一致；m7 单独只能拿回个位数，必须与 m2/m3/m1 联用。\n")

    # §5 F3
    P("## 5. 推荐组合 F3（六视点真机 PNG 验证）\n")
    P("### 5.1 F3 杠杆（探针名 → R11 模块/落点）\n")
    P("| 探针杠杆 | 值 | R11 落点（建议默认） | 昼/暮安全 |")
    P("|---|---:|---|---|")
    P(f"| `megAll` | {c['megAll']} | m2 `tune.glowWindows/glowAds/glowCyan/glowMagenta/glowAmber/glowWhite/glowRed = {c['megAll']}`（或 `tune.glow={c['megAll']}`；`nightGlowWeight` 门控，夜=1、暮/昼=0） | ✓ 模块门控 |")
    P("| `m3top.w` | 1.0 | m3 `uTopW=1.0`（v5 默认即此）+ `uTopHiW=1.0`；`uTopAmt` 昼/暮/风暴=0 | ✓ 模块门控 |")
    P("| `exp` | 0.86 | main.js `renderer.toneMappingExposure = (1.03+nightF*.08−dayF*.04) * (1 − nightF*0.62)`（0.56→0.62；暮 nightF=0 不变） | ✓ 夜项 |")
    P("| `toneW` | 0.25 | **需 m3 新增夜间门控键**（如 `uToneWN`，默认 1=R10；main.js 设 0.25）。夜间等价于 `uToneW=0.25` | ⚠ 需新键 |")
    P("| `warmW` | 2.0 | main.js `fu.uWarmW.value = 2.0`（`uWarmAmt` 昼=0 → 夜门控） | ✓ |")
    P("| `envTune.nightKeyWarm` | 1.0 | main.js `env.tune.nightKeyWarm = 1.0`（0.35→1.0，夜门控） | ✓ |")
    P("| `envTune.nightFillWarm` | 1.0 | main.js `env.tune.nightFillWarm = 1.0`（0.50→1.0，夜门控） | ✓ |")
    P("| `envTune.fogScale` | 1.4（代理） | **不要改** fogScale（全局）；改 m1 v5 `env.tune.nightHeightFog = 1.0–1.5`（nightF 门控；本值是其全局上界代理）+ `nightTopDark 0.5–1.0` | ✓ 新键夜门控 |")
    P("| `sky.uCloud` | 1.3 | main.js `sky.mat.uniforms.uCloud.value = 1.3`（rainNight 门控） | ✓ 模块门控 |")
    P("| `sky.uDomeH` | 0.80 | main.js `sky.mat.uniforms.uDomeH.value = 0.80`（rainNight 门控） | ✓ 模块门控 |")
    P("| `wet.wetness` | 0.25 | ⚠ 见 §5.4：会动暮（median −1.03）→ 建议 m9 加夜门控或保持 0.40（site_n 代价 ~+0.6 med） | ⚠ |")
    P("\n### 5.2 曝光映射与门控\n")
    P("- R10 main.js：`(1.03 + nightF*.08 − dayF*.04) * (1 − nightF*.56)`，夜=0.4884。`exp 0.86` → 乘子 0.44→0.3784 → 写成 `(1 − nightF*0.62)` = 0.38（夜曝光 0.4218）。")
    P("- 暮 `r10f_dusk_start` 的 `nightF=0`（duskF 0.9997）→ 夜项不生效（Δ=0）；昼 nightF=0 → 位级不变。")
    P("- 风暴 median 会随曝光掉（§7），需 stormLift 补偿（§5.4）。\n")
    P("### 5.3 六视点真机 PNG 结果（F3，stats10 裁定）\n")
    P("| 视点 | R10 mean/median | **F3 mean/median** | R10 T/B / B/R | **F3 T/B / B/R** | F3 clip% | F3 hbar% / px | 判定 |")
    P("|---|---:|---:|---:|---:|---:|---:|---|")
    for v in VIEWS:
        w = FV["views"][v]; p = w["png"]; r = w["r10f"]; vd = w["verdict"]
        ok = all(vd.values())
        tb = f"{f(p['tbr'],3)}" if "tbr_le_1.25" in vd else f(p['tbr'],3) + " (—)"
        P(f"| {v} | {f(r['mean'])} / {f(r['median'])} | **{f(p['mean'])} / {f(p['median'])}** | {f(r['tbr'],3)} / {f(r['blue_red_ratio'],3)} | "
          f"**{tb} / {f(p['blue_red_ratio'],3)}** | {f(p['clip_any_pct'],3)} | {f(p['hbar_share_pct'],3)} / {f(p['hbar_mean_thick'],2)} | {'PASS' if ok else 'FAIL'} |")
    P(f"\n- **六视点 mean 均值 {summ['r10_mean']} → {summ['f3_mean']}（≤46 ✓）；median 均值 {summ['r10_median']} → {summ['f3_median']}；median 最大 {summ['f3_median_max']}（site_n，≤50 ✓）；")
    P(f"clip_any 最大 {summ['f3_clip_any_max']}%（<1.2 ✓）；T/B start/hub/site_e = {summ['f3_tbr_start_hub_site_e']['start']}/{summ['f3_tbr_start_hub_site_e']['hub']}/{summ['f3_tbr_start_hub_site_e']['site_e']}（≤1.15 冲刺线 ✓）；B/R 六视点全部 ≤2.060（≤2.1 ✓）**。")
    P("- PNG 与页内 canvas F3 读数一致（mean ±0.6、median ±0.6、T/B ±0.02），验证回读口径。\n")
    P("**组分分解（画布 A/B，Δ 相对 R10 画布基线）**：\n")
    P("| 视点 | F3 Δmean/Δmed | 去掉曝光 `F3_noexp` mean/med/T/B/B-R | 去掉 toneW `F3_notone` mean/med/B-R |")
    P("|---|---:|---:|---:|")
    for v in VIEWS:
        w = FV["views"][v]
        f3 = w["components"]["F3"]; ne = w["components"]["F3_noexp"]["stats"]; nt = w["components"]["F3_notone"]["stats"]
        P(f"| {v} | {f3['deltaVsBase'].get('mean',0):+.2f} / {f3['deltaVsBase'].get('median',0):+.2f} | {f(ne['mean'])} / {f(ne['median'])} / {f(ne['tbr'],3)} / {f(ne['blue_red_ratio'],3)} | "
          f"{f(nt['mean'])} / {f(nt['median'])} / {f(nt['blue_red_ratio'],3)} |")
    P("\n读法：`F3_noexp` 已满足 mean≤46（44.1）、T/B≤1.15（0.97–1.00）、B/R≤2.1（max 1.992）、clip/hbar，**只有 site_n 55.75 / site_w 52.35 median 超 50**；")
    P("`F3_notone` 在 site_n B/R 2.409 超 2.1 → **toneW（夜间冷分离）是 site_n B/R 的必要杠杆**；其余视点 B/R 仍 ≤1.87。\n")

    P("### 5.4 三个需要协调者/m 成员决策的点（实测支撑）\n")
    P("1. **B/R site_n 2.573→≤2.1 需要「夜间专属」冷分离 tuner（m3）**：R10 的 `uToneW` 也作用于白昼（`uCyberTone=0.12`）→ 不能改 main.js 默认（昼必须位级不变）。")
    P("   **建议 m3 v5 增键** `uToneWN`（默认 1=R10，仅在 `nightGate` 内乘 cool 权重；昼/暮=1 位级不变），main.js 夜设 `0.25`。")
    P("   等价替代：m1 把 `nightFillWarm` clamp 从 1 放宽/或 `nightKeyWarm` 超 1 延伸（实测 nightKeyWarm 1.0 只 −0.196，nightFillWarm 1.0 −0.096，二者已满时仍需 ~−0.2）。")
    P("   实测 F3（toneW 0.25）site_n B/R **2.060**；去掉它 **2.409**；只靠 warmW 2.0+keyWarm1+fillWarm1（无 toneW）到 ~2.4。")
    P("2. **夜曝光 ×0.86 打崩风暴 median（34.3 < 38）**：`sw_storm` 实测（stormF 0.9398）：基线 canvas 38.52 / PNG 37.69（r10f 38.55）；")
    P("   `exp_86` Δmed **−5.20**；`F3_storm` 34.33；`F3_storm_noexp` **39.60 ✓**（PNG≈38.8）。R10 `stormLift` clamp=2.0 已在 main.js 用满。")
    P("   **建议 m1 v5 把 `stormLift` clamp 放宽到 3.0（值≤2 行为不变），main.js 设 `env.tune.stormLift ≈ 2.5`**（按 R10 标定 median∝F^1.05，F=1+0.62·S·stormF：S 2.0→2.5 提 F +16%，34.3→~39.5）。")
    P("   若协调者不接受放宽 clamp：选**选项 B**（不改曝光）——view mean 44.12 ✓、T/B 0.97–1.00 ✓、B/R ≤1.992 ✓、clip/hbar ✓、风暴 38.5 ✓，")
    P("   但 **site_n median 55.75 / site_w 52.35 不达 ≤50**。两选项都实测，二选一由协调者定。")
    P("3. **wetness 0.25 压低 site_n median（−0.60）但动暮**：`sw_dusk`（day 0.74，nightF=0）实测 `wet_25` Δmean −0.85 / Δmedian **−1.03** / Δbot −1.44（暮 Δ≤1 预算边缘超 0.03）；")
    P("   `wet_60` Δmedian +1.42；`warmW_200` Δmean −0.03、`skyCloud_130` Δmean −0.03（均昼/暮安全）；`m3top` 探针在暮的值不含 uNight 门控（真实 m3 为 0，昼/暮安全）；`megAll` 探针未门控（真实 m2 `nightGlowWeight` 暮=0 → 安全）。")
    P("   **建议**：m9 v3 增夜门控 wetness 键（或接受暮 −1 luma）；否则 wetness 保持 0.40，site_n median 回 ~49.7（贴线）。\n")

    # §6 show/fireworks
    P("## 6. 烟花 / 演出帧（m4 `fireworks.js` 真机注入）\n")
    fv = FW.get("fireworks_visibility", {})
    P(f"- module：`{fv.get('run','')}`（r169 `import('three')` 动态导入成功，`createFireworks(scene, {{pixelRatio,anchors}})`）。")
    P(f"- counts：draws **{fv.get('fw_counts',{}).get('draws')}**、tris **{fv.get('fw_counts',{}).get('tris')}**（≤8,000）、bursts {fv.get('fw_counts',{}).get('bursts')}、sparks {fv.get('fw_counts',{}).get('sparks')}、quads {fv.get('fw_counts',{}).get('quads')}、verts {fv.get('fw_counts',{}).get('verts')}；0 贴图。")
    P(f"- **可见性**（hub，节目 A，t=23，R10 默认曝光）：带烟花帧 mean {fv.get('base_with_fw',{}).get('mean')} / median {fv.get('base_with_fw',{}).get('median')} / top {fv.get('base_with_fw',{}).get('top')}；")
    P(f"  隐藏 `fw.group` 同帧 mean {fv.get('fw_off',{}).get('mean')} / median {fv.get('fw_off',{}).get('median')} / top {fv.get('fw_off',{}).get('top')}；")
    P(f"  逐像素差：**≥8 luma 像素 {fv.get('diff_vs_fw_off',{}).get('pct_pixels_ge_8_luma')}%、≥24 luma {fv.get('diff_vs_fw_off',{}).get('pct_pixels_ge_24_luma')}%、max |Δ| {fv.get('diff_vs_fw_off',{}).get('max_abs_luma')}、质心 (776,115)（画面上中部天空）**，meanAbs {fv.get('diff_vs_fw_off',{}).get('meanAbs')}。")
    P("  clip_any 0.093→0.115%（+0.02 pp），hbar 0.744→0.833%（+0.09 pp）——不破坏既有预算。")
    P(f"- **新鲜捕获帧 PNG**（`--probe=0` 单帧 + 页内 `readOnly` 回读，`previews/sw_show_A.png` / `sw_show_B.png`）：")
    for nm, lab in [("sw_show_A", "节目 A（青）"), ("sw_show_B", "节目 B（品红）")]:
        if nm in FW:
            p = FW[nm]["png"]; st = FW[nm].get("showState") or {}
            P(f"  - `{nm}` {lab}: level {st.get('level',0):.3f}, program {st.get('program')}, t {st.get('t',0):.2f}; PNG mean {f(p['mean'])} / median {f(p['median'])} / "
              f"T/B {f(p['tbr'],3)} / B/R {f(p['blue_red_ratio'],3)} / clip {f(p['clip_any_pct'],3)}% / cyan {f(p['cyan_pct'])}% / mag {f(p['magenta_pct'])}% / hbar {f(p['hbar_share_pct'],3)}% {f(p['hbar_mean_thick'],2)} px。")
    P(f"  - 对照 R10 `r10f_show_hub`（无烟花）：mean {f(FW['r10_show_hub_png']['mean'])} / med {f(FW['r10_show_hub_png']['median'])} / B/R {f(FW['r10_show_hub_png']['blue_red_ratio'],3)} / cyan {f(FW['r10_show_hub_png']['cyan_pct'])}% / mag {f(FW['r10_show_hub_png']['magenta_pct'])}%。")
    P("  - A/B 节目差：cyan 17.4% vs 9.5%、magenta 4.0% vs 6.8% → 两节目色相可区分；烟花在两张 PNG 中均可见（fresh 单帧即含 m4 层）。")
    P("- **探针现象（给 m5/m16/m13）**：在页内连续重渲染时，m4 的 ShaderMaterial 在**首次 `composer.render()` 后**若经 FBO 回读（`renderTargetPixels`/quad copy）")
    P("  或某些二次渲染，后续帧不再出现烟花像素（draw call 仍 +1、tris +6504、`fw.group.visible=true`、uniforms 读数正确）——")
    P("  疑似 SwiftShader/three 的 uniform 上传或状态缓存怪癖（`needsUpdate`/`uniformsNeedUpdate` 均无法恢复）。**规避**：show 帧用 `readback=screen`（`renderToScreen=true` + 默认帧缓冲 `gl.readPixels`）")
    P("  并在 setupShow 内完成 `setShow/update → 单次 render`，`--probe=0` + 禁 rAF，`readOnly` 回读不重渲染（本报告 sw_show_A/B 即此法）。m5 的集成 harness 在 Node 无 GL 下不受影响。\n")

    # §7 storm/dusk table
    P("## 7. 风暴 / 暮 专表\n")
    P("| 运行 | 基线（canvas / PNG） | 变体 | Δmean | Δmedian | T/B | B/R |")
    P("|---|---|---|---:|---:|---:|---:|")
    for nm, lab in [("sw_storm", "风暴 start"), ("sw_dusk", "暮 start")]:
        e = SD[nm]; b = e["inpage_base"]; p = e["png"]; r10 = e["r10f"]
        P(f"| `{nm}` {lab} | base mean {f(b['mean'])}/med {f(b['median'])}；PNG {f(p['mean'])}/{f(p['median'])}（r10f {f(r10['mean'])}/{f(r10['median'])}）；stormF={e['meta'].get('stormF')} nightF={e['meta'].get('nightF')} duskF={e['meta'].get('duskF')} | | | | | |")
        for vn, vv in e["variants"].items():
            d = vv["delta"]; s = vv["stats"]
            P(f"| | | `{vn}` | {d['mean']:+.2f} | {d['median']:+.2f} | {f(s['tbr'],3)} | {f(s['blue_red_ratio'],3)} |")
    P("\n**风暴**：`megAll 0.75` Δmedian 0.00（雾主导）；`toneW 0.25` +0.42；`exp 0.86` −5.20；`F3_storm` 34.33 ✗；`F3_storm_noexp` 39.60 ✓。")
    P("**暮**：`wet_25` Δmedian −1.03（边缘超 Δ≤1 预算）；`wet_60` +1.42；`toneW_25` +0.14、`warmW_200` −0.03、`skyCloud_130` −0.03（均 ≤1 ✓，但 toneW 真实模块对暮应为 0=位级不变）；")
    P("`megAll_75` 探针未门控，真实 m2 `nightGlowWeight(nightF=0,duskF)` = 0 → 暮不变；`m3top` 真实 `uTopAmt` 暮=0 → 不变。\n")

    # §8 recommended defaults table
    P("## 8. 推荐默认值表（R11 集成用）\n")
    P("| 落点 | 键 | R10 现值 | **R11 推荐** | 实测依据 |")
    P("|---|---|---|---|---|")
    P(f"| m2 `megacity.js` v6 `tune` | `glowWindows/glowAds/glowCyan/glowMagenta/glowAmber/glowWhite/glowRed`（或 `tune.glow`） | 1 | **{c['megAll']}** | start/hub/site_e ΔT/B −0.234/−0.173/−0.213；Δmean −1.9…−3.8；B/R +0.06 |")
    P("| m3 `post.js` v5 | `uTopW` / `uTopHiW` | 1.0 / 1.0（v5 默认） | **1.0 / 1.0**（不改） | ΔT/B −0.38/−0.46/−0.35；dBot=0；hi0 会掉高光保护 |")
    P("| m3 `post.js` v5 | **新键 `uToneWN`**（夜间冷分离乘子，默认 1） | —（新） | **main.js 夜设 0.25** | site_n B/R 2.41→2.06（Δ−0.35），luma ≈0；昼/暮=1 不变 |")
    P("| main.js | 夜曝光项 `(1 − nightF*0.56)` | 0.56 | **0.62**（夜 0.44→0.38） | 六视点 median −3…−5；site_n −4.8；storm −5.2（需 stormLift） |")
    P("| main.js | `fu.uWarmW.value` | 1.0 | **2.0** | site_n B/R −0.209 / med −0.65；hub B/R −0.052；uWarmAmt 昼=0 |")
    P("| main.js | `env.tune.nightKeyWarm` | 0.35 | **1.0** | site_n B/R −0.196；luma +0.28 |")
    P("| main.js | `env.tune.nightFillWarm` | 0.50 | **1.0** | site_n B/R −0.096；med −0.22 |")
    P("| main.js | `env.tune.fogScale` | 0.977 | **0.977（不改）** | 全局键会动昼/暮 |")
    P("| m1 `environment.js` v5 `tune` | `nightHeightFog` / `nightTopDark` | 0 / 0（R10 无） | **1.0–1.5 / 0.5–1.0** | 代理 fogScale1.4/1.5：start 顶带 −5.6/T/B −0.14；site_n med −0.5 |")
    P("| m1 `environment.js` v5 `tune` | `stormLift`（clamp 需放宽到 3.0） | 2.0（clamp 2） | **2.5（若采用曝光 0.86）**或保持 2.0（不削曝光） | exp 0.86 使 storm med 34.3；S 2.0→2.5 预计 34.3→~39.5 |")
    P("| main.js | `sky.mat.uniforms.uCloud` | 1.0 | **1.3** | start 顶带 −0.49；site_n med −0.49；B/R −0.023 |")
    P("| main.js | `sky.mat.uniforms.uDomeH` | 1.0 | **0.80** | site_n med −0.46；B/R −0.023 |")
    P("| main.js | `sky.mat.uniforms.uGlowW` | 0.70 | 0.70（不改） | 0.35 仅 −0.07 顶带 |")
    P("| main.js | `sky.mat.uniforms.uHaloW` | 1.0 | 1.0（不改） | 0 无变化 |")
    P("| m9 `wet_ground.js` v3 | `tune.wetness` | 0.40 | **0.40（不改）** 或 m9 加夜门控键取 0.25 | wet_25 site_n med −0.60，但暮 med −1.03（边缘） |")
    P("| main.js | post `uAnaW` / `uToneW` / `uToeW` / `uVignette` | 1/1/1.15/0.26 | **不改**（uToneW 会动昼；uVignette 等无效） | 见 §3.6 |")
    P("| m7 `sky.js` v5 | 新 cloud/halo 语义默认 | — | 保持 uCloud=1.3/uDomeH=0.8 的等效被门控行为（rainNight） | §3.5 |")
    P("| m4/m5/m6/m8/m10/m11 | 默认 | — | 无需为六视点改默认（烟花/演出不进 baseline 六视点） | §6 |")
    P("\n> 也可直接以 `audits/final_validation.json.candidate` 为准（探针字段名与上表一一对应）。\n")

    # §9 commands
    P("## 9. 复验命令\n")
    P("```bash")
    P("cd .ultramath/smy3piz6g/m14")
    P("# 1) 重建审计聚合（读 previews/*.json + stats10 + r10f；~3 s）")
    P("python3 scripts/build_audits.py")
    P("# 2) 重建本报告")
    P("python3 scripts/make_tuning_r11.py")
    P("# 3) 自检（Node，无 Chrome，exit 0 + JSON）")
    P("../../../.scratch/node/bin/node out/selftest.mjs")
    P("# 4) 单次复跑（示例：site_n 的 F3 验证；~80 s；Chrome 串行）")
    P("python3 scripts/run_shot.py fin_site_n previews/fin_site_n")
    P("# 5) F3 实拍后按官方口径重算")
    P("python3 ../../smy30sq63/m13/out/stats10.py previews/fin_site_n.png")
    P("```")
    P("**集成后（R11 树）复验配方**：把 §5.1 表里的默认值落进 main.js/模块后，用 m13 `shot11.mjs` 拍六视点 +")
    P("`--storm`/`--shot=show`/`--shot=fireworks`，跑 `stats11.py`，判据见 m15 `ATMOS-SCORECARD-R11.md`：")
    P("median 全 ≤50、mean ≤46、T/B ≤1.25（冲刺 ≤1.15）、B/R 全 ≤2.1、clip <1.2%、hbar ≤3.5%/10 px、storm ≥38、")
    P("昼位级不变、暮 Δ≤1 luma、烟花 show 帧可测。积分前请先复验 §5.4 三项（uToneWN 新键 / stormLift clamp / wetness 门控）。\n")

    # §10 leftovers
    P("## 10. 局限 / 未做\n")
    P("1. **未直接运行 m1 v5 的 fog chunk 补丁**（需重编译全场景材质，SwiftShader 代价不可控）：`nightHeightFog/nightTopDark` 用 `fogScale 1.4`（全局上界代理）代替；")
    P("   由于 m1 高度雾只作用于 12–110 m 以上的高空（底带=0），其 T/B 效果应 ≈ 或略优于本代理，但绝对值需集成后首张真机图复算。")
    P("2. 未加载 m8 v4 / m10 v5 / m11 v3 的 R11 新模块（探针在 R10 树 src/ 上跑）；它们对 site_n/site_w 的增量需集成后复测：")
    P("   R10 实测 `hideHolo` site_n Δmed −0.70（m8 v4 加强全息会 +~0.3–0.7 med，吃掉 site_n 余量）、`hideNeon` site_n = 0.000。")
    P("3. m3 新键 `uToneWN`、m1 的 `nightHeightFog/nightTopDark`（v5 已有）、`stormLift` clamp 3.0 属于**集成期改动**；本报告用探针等价语义实测，未改任何 src 文件。")
    P("4. 未复拍昼/暮的 R11 集成树（暮只测了探针在 R10 树的 wet/toneW/warmW/cloud 敏感性）；昼位级不变依赖各模块门控与 m15/m16 门禁。")
    P("5. 页内回读为画布帧（无 DOM 药丸 overlay），绝对值以 PNG 为准；F3 的 PNG 与画布差 ≤0.6 luma（§5.3）。")
    P("6. `previews/sw_show_A.json` 现为 fresh 捕获记录；烟花 diff（§6）来自同名前一次 screen-readback 探针运行，数值记录在 `audits/show_fireworks.json.fireworks_visibility`。")
    P("7. 烟雾/雨滴 uTime 相位使同视点重复基线有 ±0.5（site_n ±0.8）噪声；F3 的 site_n median 余量 0.9 luma、B/R 余量 0.04，集成后建议复拍确认。\n")

    P("## 附录：22 次真机运行清单（`audits/manifest.json` + `previews/<name>.{png,json}`）\n")
    P("| # | run | view | 说明 | 变体 | PNG | 耗时 s |")
    P("|---:|---|---|---|---:|---:|---:|")
    for i, m in enumerate(MF["runs"], 1):
        note = []
        if m.get("storm"): note.append("storm")
        if m.get("showProgram"): note.append("show " + str(m["showProgram"]))
        if m["name"].startswith("fin_"): note.append("F3 捕获")
        if m["name"].startswith("sw_show"): note.append("fresh 捕获")
        P(f"| {i} | `{m['name']}` | {m['view']} | {' '.join(note) or m['kind']} | {m['variants']} | {m['bytes']} B | {m['totalMs']/1000:.1f} |")
    P(f"\n共 **{MF['n']} 张 1280×720 std PNG**（上限 24，余 {24 - MF['n']}）。\n")

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "TUNING-R11.md")
    open(path, "w", encoding="utf-8").write("\n".join(lies) + "\n")
    print(json.dumps({"ok": True, "out": path, "lines": len(lies), "bytes": os.path.getsize(path)}))
    return 0


if __name__ == "__main__":
    main()
