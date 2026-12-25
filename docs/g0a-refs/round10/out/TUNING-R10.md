# TUNING-R10 — m14 真机调参（R9 faf9383 树 · 22 张 1280×720 std 实拍）

> 成员 m14 · 蜂群 smy30sq63 · 方向 `d4`。全部数据来自**真机** headless Chrome 159 + SwiftShader WebGL2
> （`.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell`，1280×720，`--quality` 未指定 → auto→std），
> 在**未改动任何仓库文件**的 R9 树（HEAD `faf9383`）上用 `shot9.mjs`（m13 R9 工具只读副本 `scripts/shot9.mjs`）
> 的 `--eval` 注入调参；每张一个独立 Chrome 进程，串行、用完即杀。共 **22 张**（START 17 / HUB 2 / SITE_E 1 / STORM 2；
> 其中 2 张为诊断/控制：`s_base` 控制、`diag_nosky` 诊断）——满足 WP「START+HUB(+site_e/storm) ≤22 张」。

**一句话结论**：在 R9 树上，`夜曝光乘子 0.44` + `uGlowW 0.70` + `post 分离强度 ×0.55` + `fill 品红/青 1.30/0.60` +
`暖 key(0.80/0.86)` + `wetness 0.46 / refl 1.60` 的实测组合把 **B/R 2.45→2.04 / 2.24→1.76 / 2.06→1.72**、
**median 48.0→43.3 / 30.8→26.3 / 45.9→40.8**、**clip ≤0.49%**、**hbar ≤1.97% / 7.9 px**；
**但 T/B 仍是 1.59 / 1.94 / 1.54（目标 ≤1.15）**——真机天空遮蔽消融证明 R9 顶三分之一只有 **12% 像素 / 17% 顶带**是天空穹顶，
遮掉整个天空顶带只降 **−0.6**（第 0–120 行 −1.7）；顶带亮度 83% 来自霓虹天际线/雾/bloom。
**m6 sky v4 报告按「天空占满顶带」(f≈1.0) 预测的 T/B 0.72–1.00 在真机上不成立**，需按本报告 §4/§7 的预算另找杠杆。
暴风：`m1 精确 stormLift 1.45 + 曝光乘子 0.44` 实测 median **35.9（+5.5）**，仍差 2.1 → 需 `stormLift ≈1.6`。

---

## 1. 方法与口径

- **工具**：`scripts/shot9.mjs`（= `.ultramath/smy2mscs2/m13/scripts/shot9.mjs` 的只读副本，未改）。命令模板：

```bash
.scratch/node/bin/node scripts/shot9.mjs previews/<name> --view=<start|hub|site_e> --day=0.02 --photo --wait=2500 \
    [--storm] --eval='<m14lib.build_eval(cfg)>'
```

  `--eval` 在 `setDay/warp/photo/photo-snap(90×frame)/storm` 之后、`--wait` 之前注入（与 m13 `final_*.json` 同一流程）。
- **统计**：`scripts/stats.py`（= m13 R9 口径逐字副本：Rec.709 luma、`clip_any_pct`、三带 mean → T/B、B/R、hbar 代理）。
- **所有旋钮都是运行时写入，不改文件**（语义见 `scripts/m14lib.py` 头注释）：
  - `exposure_mul` M：main.js 夜间乘子 `(1 − nightF·M)`（R9 M=0.50 → 相对曝光 1.0）。因为 main.js 每帧重写
    `renderer.toneMappingExposure`，实现为 FINAL `uExposure = M/0.50`（`col *= uExposure` 在 OutputPass ACES 之前，
    与缩放 `toneMappingExposure` 等价；main.js 从不写 `uExposure`）。
  - `env.tune.{fogScale,fogColorMul}`、`sky.mat.uniforms.uGlowW`、`wetGround.tune.{wetness,refl}`：直接写，每帧读取。
  - `keyB/hemiB/fillCyan/fillMag`：包一层 `Environment.update`，在 `orig()` 之后乘 `env.sun.color.b / env.hemi.color.b`
    与 `env.fillCyan/fillMagenta.intensity`（这些量每帧被 env.update 重写，只能 post-hook）。
  - `postSplit` S：运行时替换 FINAL `fragmentShader` 的 4 处 cyber 分离常量（cool/hot 权重 ×S、两条靛蓝 toe floor ×S）
    并 `needsUpdate=true`（只在页面内重编译，不改文件）。`S=1.00` 即 R9 原值。
  - `stormLift`（旧语义，仅 `storm_lift080` 用）：灯 ×(1+L·stormF·nightF)、雾 ×(1+0.5·L·stormF·nightF)。
  - `stormLiftM1`：**与 m1 environment v4 的 `tune.stormLift` 公式完全一致**：雾色 ×(1+0.62·S·stormF·nightF)、
    hemi/amb/fill/fillMag/fillCyan ×(1+0.32·S·stormF·nightF)（不动 sun）。`final_storm` 用该语义，可直接落 m1 默认值。
- **基线一致性（控制）**：`s_base`（今天实拍，无 eval）vs R9 存档 `r9_start.png` vs m13 今日 `base10_start.png`：

| 来源 | mean | median | clip_any% | T/B | B/R | hbar% / px |
|---|---:|---:|---:|---:|---:|---:|
| `r9_start.png`（R9 存档） | 58.52 | 47.99 | 0.53 | 1.579 | 2.446 | 0.96 / 6.7 |
| `s_base`（本次控制，45 s） | 58.40 | 48.04 | 0.51 | 1.591 | 2.448 | 0.96 / 6.8 |
| `base10_start`（m13 同日） | 58.04 | 47.55 | 0.52 | 1.568 | 2.472 | 0.93 / 6.9 |

  三者互差：mean ≤ ±0.5、median ≤ ±0.5、T/B ≤ ±0.03、B/R ≤ ±0.03——**单张噪声量级**（像素级 |Δ| 均值 0.98/255，p95 3.4）。
  因此下表中 |Δmean| < 0.7、|ΔT/B| < 0.03 的条目按「噪声内/弱」解读。

- **耗时**：单张 42–224 s（多数 45–90 s；s_warm1/s_warm2 两张 213–224 s 是当时其他成员并发占用 CPU）。22 张合计约 30 min。

---

## 2. R9 真机问题（R9 基线 vs R10 目标）

R9 基线 = `docs/g0a-refs/round9/previews/r9_*.png`（与 m13 `base10_*` 同日对照一致，见 `audits/base10_crosscheck.json`）。

| 视点 | mean | median | clip_any% | T/B | B/R | hbar% | 条厚 px | R10 目标判定 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| start | 58.52 | 47.99 | 0.53 | 1.579 | 2.446 | 0.96 | 6.7 | FAIL: T/B>1.15, B/R>2.1 |
| hub | 41.33 | 30.76 | 0.18 | 1.851 | 2.236 | 0.39 | 6.6 | FAIL: T/B>1.15, B/R>2.1 |
| site_n | 67.39 | 68.07 | 0.28 | 0.704 | 3.406 | 1.59 | 7.0 | FAIL: median>50, B/R>2.1 |
| site_s | 54.81 | 48.72 | 0.41 | 0.938 | 2.072 | 1.33 | 8.8 | PASS |
| site_e | 58.32 | 45.92 | 0.72 | 1.510 | 2.060 | 2.24 | 9.3 | FAIL: T/B>1.15 |
| site_w | 62.93 | 61.11 | 0.37 | 0.744 | 2.738 | 1.21 | 8.7 | FAIL: median>50, B/R>2.1 |
| storm | 36.61 | 30.37 | 0.05 | 0.868 | 1.087 | 0.14 | 6.4 | FAIL: storm median<38 |
| dusk | 75.50 | 62.26 | 0.49 | 1.620 | 0.891 | 1.57 | 10.8 | 保持（R9 不变） |
| day | 123.66 | 131.26 | 0.51 | 0.910 | 0.685 | 4.41 | 10.6 | 保持（R9 不变） |
| show_hub | 47.72 | 41.00 | 0.24 | 1.365 | 2.454 | 0.47 | 7.5 | 演出视点参考；B/R>2.1 |
| bolt | 65.43 | 54.63 | 0.50 | 1.633 | 2.088 | 1.03 | 7.0 | 闪电峰值参考 |

- 六视点 night median 均值 = **50.43**（目标 ≤46），逐图 start 48.0 / hub 30.8 / site_n 68.1 / site_s 48.7 / site_e 45.9 / site_w 61.1。
- 六视点 mean B/R 均值 = **2.49**（目标 ≤2.1），6/6 视点超线（1.53→site_w 2.74，site_n 3.41）。
- **T/B**：start 1.58 / hub 1.85 / site_e 1.51（目标 ≤1.15），其余三视点 0.70–0.94 已达标。
- 暴风 median 30.4（目标 ≥38，−7.6）。
- 追尾机位（m13 base10，同一 R9 树）：`chase_start` mean 56.23 / median 48.27 / T/B 1.47 / B/R 2.47 / hbar 0.81%；`chase_hub` mean 42.42 / median 33.85 / T/B 1.73 / B/R 2.32 / hbar 0.34%。

---

## 3. 真机敏感度表（22 张实拍，`audits/sweep_stats.json` / `sensitivity.csv`）

行 = 单因子（除 final_* 为组合）；Δ 相对该视点基线（start→`s_base`；hub/site_e/storm→R9 存档）。
`cyan%`/`mag%` 为 stats.py 的色窗占比（青 [160,210)、品红 [275,335)，sat≥0.22 val≥0.12）。

| shot | 视点 | 旋钮=值 | mean | median | clip% | T/B | B/R | hbar%/px | Δmean | Δmed | ΔT/B | ΔB/R | cyan% | mag% |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `s_exp044` | start | M=0.44 (uExposure 0.88; R9 M=0.50) | 52.24 | 42.12 | 0.42 | 1.596 | 2.552 | 0.79/6.0 | -6.16 | -5.92 | +0.005 | +0.104 | 16.6 | 2.7 |
| `s_exp054` | start | M=0.54 (uExposure 1.08) | 62.75 | 51.95 | 0.60 | 1.576 | 2.376 | 1.04/7.0 | +4.35 | +3.91 | -0.015 | -0.072 | 17.9 | 2.9 |
| `s_glow070` | start | 0.70 (R9 0.85) | 58.01 | 47.48 | 0.52 | 1.566 | 2.471 | 0.94/6.8 | -0.39 | -0.56 | -0.025 | +0.023 | 17.7 | 2.7 |
| `s_glow100` | start | 1.00 (R9 0.85) | 58.72 | 48.05 | 0.53 | 1.586 | 2.433 | 0.96/6.7 | +0.33 | +0.01 | -0.005 | -0.015 | 17.2 | 3.0 |
| `h_glow070` | hub | 0.70 (R9 0.85) | 40.52 | 30.22 | 0.17 | 1.833 | 2.260 | 0.38/6.6 | -0.81 | -0.54 | -0.018 | +0.024 | 11.6 | 1.8 |
| `s_fogS090` | start | 0.90 (R9 0.977) | 58.06 | 47.60 | 0.53 | 1.574 | 2.462 | 0.94/6.9 | -0.34 | -0.44 | -0.017 | +0.014 | 17.7 | 2.7 |
| `s_fogS110` | start | 1.10 (R9 0.977) | 57.93 | 47.27 | 0.51 | 1.574 | 2.469 | 0.94/6.7 | -0.46 | -0.77 | -0.017 | +0.021 | 17.5 | 2.8 |
| `s_fogC065` | start | 0.65 (R9 0.85) | 59.14 | 48.38 | 0.56 | 1.616 | 2.414 | 0.98/6.8 | +0.75 | +0.33 | +0.025 | -0.034 | 17.2 | 2.9 |
| `s_warm1` | start | keyB 0.78 / hemiB 0.85 (~m1 nightKeyWarm 0.5) | 58.34 | 47.88 | 0.52 | 1.583 | 2.428 | 0.95/6.8 | -0.05 | -0.17 | -0.008 | -0.020 | 19.0 | 2.9 |
| `s_warm2` | start | keyB 0.60 / hemiB 0.72 (~m1 nightKeyWarm 1.0) | 58.07 | 47.47 | 0.53 | 1.584 | 2.420 | 0.94/6.9 | -0.32 | -0.57 | -0.007 | -0.028 | 21.7 | 2.9 |
| `s_fillRatio` | start | fillCyan x0.60, fillMag x1.30 (= m1 nightFillWarm 1.0) | 58.10 | 47.70 | 0.51 | 1.564 | 2.365 | 0.92/6.9 | -0.30 | -0.35 | -0.027 | -0.083 | 13.4 | 3.8 |
| `s_wet020` | start | 0.20 (R9 0.40) | 57.43 | 46.47 | 0.53 | 1.641 | 2.429 | 0.95/6.6 | -0.96 | -1.58 | +0.050 | -0.019 | 19.0 | 2.8 |
| `s_wetRefl19` | start | 1.90 (R9 1.25) | 58.38 | 47.86 | 0.50 | 1.564 | 2.436 | 0.93/6.9 | -0.02 | -0.18 | -0.027 | -0.012 | 17.8 | 2.8 |
| `s_postS060` | start | S=0.60 | 58.10 | 47.73 | 0.47 | 1.566 | 2.134 | 0.94/6.6 | -0.30 | -0.31 | -0.025 | -0.314 | 18.8 | 5.8 |
| `s_postS035` | start | S=0.35 | 57.73 | 47.17 | 0.43 | 1.567 | 1.967 | 0.92/6.8 | -0.66 | -0.87 | -0.024 | -0.481 | 21.1 | 6.9 |
| `storm_lift080` | storm | L=0.80 (lights x(1+L*stormF), fog x(1+0.5*L*stormF)) | 43.95 | 37.77 | 0.05 | 0.887 | 1.017 | 0.14/6.3 | +7.35 | +7.40 | +0.020 | -0.070 | 2.4 | 31.5 |
| `final_start` | start | M0.44+glow.70+wet.46/refl1.6+keyB.80/hemiB.86+fill.60/1.30+split.55(+stormLiftM1 1.45 unused in clear) | 53.26 | 43.25 | 0.40 | 1.588 | 2.039 | 0.81/6.0 | -5.13 | -4.79 | -0.004 | -0.409 | 14.3 | 6.3 |
| `final_hub` | hub | same as final_start | 35.76 | 26.33 | 0.13 | 1.940 | 1.757 | 0.32/6.0 | -5.57 | -4.43 | +0.089 | -0.480 | 11.5 | 2.4 |
| `final_site_e` | site_e | same as final_start | 52.87 | 40.83 | 0.49 | 1.541 | 1.719 | 1.97/7.9 | -5.46 | -5.08 | +0.032 | -0.341 | 22.0 | 3.5 |
| `final_storm` | storm | same + m1-exact stormLift 1.45 | 39.56 | 35.90 | 0.05 | 1.144 | 0.892 | 0.14/6.4 | +2.96 | +5.53 | +0.276 | -0.196 | 2.3 | 36.7 |

`diag_nosky` = 诊断（把 `env.sky.mesh.visible=false`，天空位置显示雾色清屏色 `#2b2f54`），不是候选配置。
`storm_lift080` 用旧语义 L=0.8（灯 ×1.742 / 雾 ×1.371，曝光 M=0.50）；`final_storm` 用 **m1 精确公式** S=1.45（见 §1）。

### 3.1 导数与读法（每单位旋钮的边际效应）

| 旋钮（R9 树） | 实测范围 | 边际效应（START 除非注明） | 结论 |
|---|---|---|---|
| 夜曝光乘子 M (`(1−nightF·M)`) | 0.44 / 0.50 / 0.54 | d(median)/dM = **98.3**、d(mean)/dM = 105.1、dT/dM = 115.7、dB/dM = 78.4；dB/R/dM = **-1.764**（降曝光使 B/R 略升）；d(T/B)/dM ≈ -0.201 | **最强全局旋钮**；median 与相对曝光近似 `median ∝ rel^1.02`；对 T/B 基本无效 |
| `sky.uGlowW` | 0.70 / 0.85 / 1.00（hub 0.70） | dT/duGlowW = 3.9、dmean/duGlowW = 2.4、d(T/B)/duGlowW = +0.066；hub: dmean/duGlowW = 5.4、dT/duGlowW = 6.2、d(T/B) = +0.119 | 弱。0.85→0.70 仅 −1.1 顶带 / −0.4 mean（start）、−0.8 mean（hub）；说明 R9 光穹在画面里占比很小 |
| `env.tune.fogScale` | 0.90 / 0.977 / 1.10 | dmean/dfogScale = -0.6、dT/dfogScale = -2.1、d(T/B)/dfogScale = -0.002、d(median) = -1.6 | 弱；1.10 时 mean −0.46、median −0.77（压远景） |
| `env.tune.fogColorMul` | 0.85 → 0.65 | Δmean +0.75、Δmedian +0.33、ΔT/B +0.025、ΔB/R -0.034 | **噪声内且方向不利**（变亮+顶带升）；保持 0.85，不建议再压 |
| 暖 key `keyB/hemiB` | 0.78/0.85（≈m1 `nightKeyWarm` 0.5）/ 0.60/0.72（≈1.0） | ΔB/R = -0.020 / -0.028；Δcyan = +1.73 / +4.42 pp；Δmean = -0.05 / -0.32；ΔT/B = -0.008 / -0.007 | 很弱：降 blue 通道几乎不降整帧 B/R（画面蓝来自天/雾/后处理），只把青窗推宽；适合做「去冷」小修，不可当 B/R 主杠杆 |
| fill 品红/青比（cyan×0.60、mag×1.30 ≡ m1 `nightFillWarm` 1.0） | — | ΔB/R -0.083、Δcyan -3.89 pp、Δmag +0.99 pp、ΔT/B -0.027、Δmean -0.30、Δmedian -0.35 | 中等 B/R 杠杆（−0.08）；青色窗掉 3.9 pp、品红 +1.0 pp |
| `wetGround.tune.wetness` | 0.40 → 0.20 | d(median)/dwet = 7.9、d(mean)/dwet = 4.8、d(T/B)/dwet = -0.248、dB/dwet = 7.5（降 wetness 抬高 T/B、压 median） | 提高 wetness 可小幅降 T/B（0.40→0.60 ≈ −0.05）并升 median（+1.6） |
| `wetGround.tune.refl` | 1.25 → 1.90 | d(T/B)/drefl = -0.041、dT/drefl = -1.3、dmedian = -0.3、dmean = -0.0 | 提高 refl 主要压 T（−0.8）→ 轻微改善 T/B（−0.02）；R9 v1 倒影柱太暗，杠杆有限 |
| **post 分离强度 S**（cool/hot 权重 + 靛蓝 toe floor ×S） | 1.00 / 0.60 / 0.35 | B/R 2.45 → **2.13** → **1.97**（d(B/R)/dS ≈ 0.79（1→0.6）、0.67（0.6→0.35））；Δmag +3.0 / +4.1 pp；Δcyan +1.5 / +3.9 pp；Δmedian -0.31 / -0.87；Δclip -0.04 / -0.07 | **B/R 第一杠杆**，且**同时保/增品红与青**（R9 冷分离把品红压到 2.8%）；S 0.55–0.60 可把 start 2.45→~2.10、与 fill/暖 key 叠加 → ≤2.05 |
| 暴风补偿（灯+雾） | R9 30.37 → `storm_lift080` 37.77（+7.40）、`final_storm`（m1 公式 S=1.45 & M=0.44）35.90（+5.53） | 旧语义 L=0.8：d(median)/dL = **9.25**（+0.92 / 0.1L）；m1 公式 S: `median ∝ F^1.05`，F=1+0.575·S | 旧语义 L=0.8 已 +7.4；m1 公式在 M=0.50 时 S≈1.0 达标（m1 预测 39.6），**M=0.44 时需 S≈1.6** |

> 噪声门槛：Δmean ±0.7、ΔT/B ±0.03、ΔB/R ±0.03（同树基线互差）。上表大于门槛的结论可复现；标「弱」的条目不要单独依赖。

---

## 4. 专章：为什么 R9 树上的运行时旋钮拉不动 T/B（以及 R10 需要的预算）

### 4.1 真机天空遮蔽消融（`diag_nosky`，START）

把 `env.sky.mesh.visible=false`（天空区域显示清屏雾色 `#2b2f54`，显示 luma≈48.8）后与 `s_base` 逐像素对比：

| 指标 | s_base | diag_nosky | Δ |
|---|---:|---:|---:|
| 整帧 mean | 58.395 | 57.515 | -0.880 |
| 整帧 median | 48.044 | 47.035 | -1.010 |
| 顶带 mean (行 0–239) | 69.958 | 69.376 | -0.580 |
| 中带 mean | 61.258 | 59.257 | -2.000 |
| 底带 mean | 43.969 | 43.913 | -0.060 |
| T/B | 1.591 | 1.580 | -0.010 |

- 天空类像素（|Δ|>4）只占整帧 **12.0%**、顶带 **17.0%**；其均值 82.5 → 73.2（换清屏色）。
- 行剖面：第 0–120 行 78.1→76.4（**−1.7**）、第 120–240 行基本不变、整顶带 **−0.58**。
- 结论：**R9 六视点（photo 俯 12.6°，画面顶 +14.9°）的顶带 83% 是 megacity 塔群/天际线+雾+bloom**，
  天空穹顶（光穹 10 瓣 + 极光 + 银河/星云/环 + 双月）只占 17%。uGlowW 0.85→0.70 实测顶带 −1.1 也吻合
  （dT/duGlowW≈8 → uGlowW=0 也只能降 ~7）。**任何只改 sky 的改动（m6 v4）在真机顶带上最多降个位数 luma。**

> ⚠️ 给 m6/m15/协调者：m6 REPORT 的预测模型用 `f = clamp((real_top−15)/(sky_top_R9−15),0,1)` → START f≈1.0、
> `pred_top = real_top − (67.2−29.2) = 31.6`，隐含「顶带 100% 是天空」。真机实测 f_sky ≈ 0.17（顶带天空像素占比），
> 即使 v4 把天空压到 0，START 顶带也只能从 70.0 降到约 **68–64**（不是 31.6）。m6 的 T/B 0.72–1.00 预测不成立，
> 真实顶带位移应按 `ΔT ≈ 0.17 × (sky_R9 − sky_v4) × 像素增益` 量级估算（≈ −3…−7），T/B 最多 1.59→1.45–1.52。

### 4.2 需要的 T/B 预算（`audits/tb_budget.json`，基于 R9 树组合实测 `final_*`）

| 视点 | T | B | T/B | 若 B 不变需 T ≤ / ΔT（%） | 若 T 不变需 B ≥ / ΔB（%） |
|---|---:|---:|---:|---|---|
| start | 63.41 | 39.94 | 1.588 | 45.9 / -17.5（-27.6%） | 55.1 / +15.2（+38.1%） |
| hub | 46.59 | 24.01 | 1.940 | 27.6 / -19.0（-40.7%） | 40.5 / +16.5（+68.7%） |
| site_e | 71.12 | 46.15 | 1.541 | 53.1 / -18.1（-25.4%） | 61.8 / +15.7（+34.0%） |

即：**start/site_e 各需顶带 −18/255（−25~28%）或底带 +15/255（+34~38%）**，**hub 需顶带 −19（−41%）或底带 +16.5（+69%）**。
按实测单因子最大可得：
- m7 toe 抬底（其 CPU 模型）：hub T/B 1.85→1.72（dark 1.57%→0.05%）、start/site_e 不变 → 贡献 hub 约 −0.13（≈底带 +1.5–2）。
- m2 wet_ground v2（层能量 ≈1.5× v1）：层 mean 占整帧 ~1–2 luma → 底带 +1~2，T/B −0.02~−0.04。
- m6 sky v4（按 §4.1 修正）：顶带 −3…−7（start/site_e），hub 顶带更小 → T/B −0.05~−0.10。
- m9 低空全息（2 体，y 190/290，photo 可见 3.6–4.0% 画面）与 m10 crown（14 挂点）是**加分项**，会把顶/中带推高（反转 T/B）。
- **合起来乐观估计**：start 1.59→1.38–1.48、hub 1.94→1.65–1.80、site_e 1.54→1.35–1.46 —— 仍 **>1.15**。

可再开的杠杆（本班次未实拍量化，按预期收益排序，供协调者定夺）：
1. **夜间 bloom**（main.js `quality.bloomStrength` 0.40→0.28–0.32，或夜乘子 `1−nightF·0.42`→`0.55–0.60`）：
   顶带 0–180 行霓虹窗/牌被 bloom 光晕抬亮；m7 不写 bloom 三参数，这是 main.js 的合法旋钮（**未测**，建议 1 张 `--eval` 验证）。
2. **megacity 夜间发光总量**（`megacity.materialGroups.{windows,ads,cyan,...}` 或 `neon_life` billboard 强度 ×0.85–0.9）：顶带 83% 来自天际线，
   收益最大但触碰 m10「外观不变」约束 → 需要协调者把它作为显式 R10 调参决策（并复验 layoutHash 不变）。
3. **m7 `uToeW 1.2–1.5`**（m7 sensitivity：uToeW 2.0 → median +0.54、dark 0；对 hub 底带增益最大）。
4. **m2 `uGain 1.15–1.3` / `tune.spread 1.25 / segment 1.4 / glint 1.6`**（只抬湿地层，对 T/B 有利，幅度 ~+1–2 底带）。
5. **uVignette 0.26→0.34–0.40**（main.js 写；暗角压顶/底两角，对顶带约 −2~−4，未测）。
6. 若以上都不够：**在 R10 记分卡里明确 T/B 目标对 skyline 三视点不可达**（R9 报告已指出这是「天际线视图固有性质」，
   或把 T/B 评分改为「顶带非几何（sky-only）占比」口径）。

---

## 5. 专章：site_n / site_w median 68/61（目标 ≤50）

- 行剖面（`r9_site_n.png`）：顶带 57.6 / 中带 62.7 / 底带 **81.8**；行 360–720 = 79.3 / 81.0 / 82.6，
  颜色 R≈26–31、G≈89–93、B≈130–136 → **青绿色（G/B 主导）大平面**；cyan 色窗占 59.4%。`r9_site_w.png` 同类（底带 71.1，cyan 52.3%）。
- 归属：下半幅的**晶簇场（`crystal` 材质 emissive 0x36d8bd、emissiveIntensity 0.9）** + 湿地/地面 + 远景霓虹；
  顶带本身是暗的（site_n T/B 0.70），所以 **m6 sky v4 对这两个视点的 median 几乎无影响**（m6 自己也预测 67.1 / 60.2）。
- m7 v4 默认（白平衡/split/toe）CPU 模型：site_n 68.07→67.88、site_w 61.11→60.61（几乎不变：保亮度、只调色）。
- 曝光：`median ∝ rel^1.02` → M=0.44 时 site_n ≈ 59.5、site_w ≈ 53.4；M=0.42 → 57.0 / 51.1；**要 ≤50 需 M≈0.37**（在 WP 0.42–0.58 之外，
  且会把 hub median 压到 ~22、start ~35）。
- 结论：**六视点「median 全部 ≤50」在本轮模块集合下只有 4/6（start/hub/site_s/site_e）可达**；
  site_n/site_w 需要：① 降低晶簇场/近景青绿亮度（props/crystal emissive 或街灯/环境光），② 或大幅降曝光，③ 或接受两项超线。
  m1 默认把 `NIGHT_GROUND` luma +22%（下向半球光提底）与 m2 v2 湿地面增亮会**进一步推高**这两个视点，集成后务必复验。

---

## 6. R10 推荐默认值表（落点 main.js + m1/m2/m6/m7/m10）

> 依据：本表 §3 真机敏感度 + m1/m2/m6/m7/m9/m10/m11 各自 REPORT 的已实现键名/默认值。
> 「R9 树验证值」= 我在 faf9383 树上实拍验证过的等价旋钮（`final_*`）；R10 模块集成后按「R10 落点值」逐键写即可，
> 所有值都能用 `__RSB` 运行时改写复验。

| 落点（文件/键） | R9 现状 | R9 树验证值（本班实拍） | **R10 推荐默认** | 预期效果 |
|---|---|---|---|---|
| **main.js** 夜间曝光乘子 `(1−nightF·M)` | 0.50 | **0.44**（`s_exp044`/`final_*`） | **0.44**（区间 0.42–0.45；均值>46→0.42，hub 过暗→0.45） | 六视点 median −4.5~−5.5（六视点均值 50.4→≈44–45）；T/B 不变；clip −0.1；B/R +0.07→由 m7 抵消 |
| **main.js** `sky.uGlowW` | 0.85 | **0.70** | **0.70**（m6 重加权后 0.70–0.85，线性；m6 建议最大值 0.85） | start 顶带 −1.1、mean −0.4；hub mean −0.8；T/B −0.02…−0.03 |
| **main.js** `env.tune.fogScale` | 0.977 | 0.977（0.90/1.10 实测 ≤±0.5） | **0.977**（保持 1100 m 72.0% 约定；1.00–1.05 可选，仅 −0.5 mean） | 3 视点 mean −0.3~−0.5（弱） |
| **main.js** `env.tune.fogColorMul` | 0.85 | 0.85（0.65 实测变亮+0.75、T/B +0.03） | **0.85**（保持；m1 新 NIGHT_FOG 已把色相 B/R 3.75→2.05） | 不动 |
| **main.js** `wetGround` 创建 opts.tune | `{wetness .40, refl 1.25, ripple .30}` | `{wetness .46, refl 1.60, ripple .30}` | **m2 v2 推荐**：`{ wetness: 0.40, refl: 1.00, ripple: 0.50, spread: 1.00, segment: 1.00, glint: 1.00, showGain: 1.00 }`（v2 层已 1.5× v1；如仍偏暗 refl 1.10–1.20、spread 1.2） | v2 层 mean +1.5× / p99 1.86×，底带 +1~2 → T/B −0.02~−0.04；B/R 层内 3.93→3.31 |
| **main.js** `post.final.uniforms` | （uExposure 1） | `uExposure=0.88`（等价 M=0.44） | 无需写 uExposure（uExposure 保持 1，曝光走 `toneMappingExposure`） | — |
| **main.js** 新接：(m7) `fu.uLightning = env.flash || 0` | 无 | — | 按 m7 REPORT 接线（缺省 0 = 无操作） | 闪电眩光 |
| **m1** `env.tune.nightKeyWarm` | 0（新键） | keyB 0.80 / hemiB 0.86（`final_*`）≈ **nightKeyWarm 0.5** | **0.25–0.50**（m1 默认 0 已把夜板 B/R ×0.852；若集成后 B/R < 1.8 回调 0–0.25） | ΔB/R −0.02~−0.03；cyan +1.7~+4.4 pp；luma 几乎不变 |
| **m1** `env.tune.nightFillWarm` | 0（新键） | fillCyan×0.60 / fillMag×1.30 ≡ **1.0** | **0.5–1.0**（B/R 偏高取 1.0；青色窗 −3.9 pp） | ΔB/R −0.04…−0.08；mag +1.0 pp |
| **m1** `env.tune.stormLift` | 1（新键，默认 1） | `stormLiftM1 1.45` @M=0.44 → storm median **35.9** | **1.6**（M=0.44；1.5 @M=0.45；1.8 @M=0.42；M=0.50 保持 1.0） | 暴风 median 30.4→38.0–39（`∝F^1.05`）；T/B 0.87→1.14；B/R 1.09→0.89；mag 26.6→36.7% |
| **m1** `env.tune.{nightHemi,nightAmb,fillScale}` | 1 | — | **1**（保持） | — |
| **m2** `wet_ground.tune`（见上） + `setShow` | tune 3 键 | — | 新 4 键默认 1；`setShow(level, phase, program)` 由 m5 驱动 | 演出时倒影脉动 / 节目色 |
| **m6** `sky` 新 uniform | uRain/uCloud/uDomeH/uHaloW 默认 1、uShowProg 0 | — | **uRain 1、uCloud 1.0（1.0–1.15 压顶可到 1.15）、uDomeH 0.85–1.0（想再压顶取 0.85）、uHaloW 1.0、uShowProg 由 m5 写** | 天空-only 顶带 67–73→29–37（m6 CPU）；真机顶带 −3…−7（§4.1 修正） |
| **m7** `post.final.uniforms` 新键 | 新键默认 `uWarmW/uToneW/uToeW/uLightW=1` | `postSplit 0.55`（≈ `uToneW` 1.0 的 0.75 冷权重 + WB 的等效） | **uWarmW 1.0、uToneW 1.0（B/R<1.8 时 0.9；>2.1 时 1.15–1.3）、uToeW 1.0（hub 仍死黑可 1.1–1.3）、uLightW 1.0、uRainLensW 1.0–1.2** | m7 CPU：六视点 B/R 2.49→1.99、cyan 29.9→32.3%、mag 2.84→3.90%、median 50.43→50.20、hub dark 1.57→0.05% |
| **m10** `megacity.js` v5 | — | — | 无调参键（layoutHash/appearance 不变）。性能：hi draws ≤80 / tris ≤540k；新 `mega_sky_crown` 14 挂点只在 `showMounts`/`stats.crown` 暴露 | **注意**：crown 14 挂点 + m9 低空全息 + m11 光束会在夜间加亮天空线 → 集成后首张真机图需复算 median/T/B |
| **m9** `sky_holo.tune` | `{intensity:1, low:1}` | — | **intensity 1、low 0.8–1.0**（若新增低空 2 体把 median/T/B 推高则降 low 到 0.6–0.8） | 低空 2 体 photo 可见 3.6–4.0% 画面 |
| **m11** `show_beams.tune` | 默认 | — | 默认（uShow 门控，show=0 不可见；不影响基线六视点） | show 期间 12–20 道光束 |
| **m5** `night_show` | — | — | 默认 120 s/28 s 周期；演出视点 B/R 2.50（base10 show_hub）需靠 m7 uWarmW/uToneW 收 | — |

---

## 7. 判据达标预测（R9 树实测 → R10 集成树预测）

### 7.1 R9 树组合实测（`final_*`，曝光 0.44 + glow 0.70 + wet .46/1.60 + keyB .80/hemiB .86 + fill .60/1.30 + split .55 [+stormLiftM1 1.45]）

| 视点 | R9 | final 实测 | Δ | 判据 | 结果 |
|---|---:|---:|---:|---|---|
| start | med 48.04 / B/R 2.45 / T/B 1.59 | med **43.25** / B/R **2.04** / T/B **1.59** / clip 0.40 / hbar 0.81% 6.0px | med -4.79 / B/R -0.409 / T/B -0.003 | median<=50=✓, clip<1.2=✓, B/R<=2.1=✓, hbar<=3.5=✓, hbar_thick<=10=✓, T/B<=1.15=✗ |
| hub | med 30.76 / B/R 2.24 / T/B 1.85 | med **26.33** / B/R **1.76** / T/B **1.94** / clip 0.13 / hbar 0.32% 6.0px | med -4.43 / B/R -0.479 / T/B +0.089 | median<=50=✓, clip<1.2=✓, B/R<=2.1=✓, hbar<=3.5=✓, hbar_thick<=10=✓, T/B<=1.15=✗ |
| site_e | med 45.92 / B/R 2.06 / T/B 1.51 | med **40.83** / B/R **1.72** / T/B **1.54** / clip 0.49 / hbar 1.97% 7.9px | med -5.08 / B/R -0.341 / T/B +0.031 | median<=50=✓, clip<1.2=✓, B/R<=2.1=✓, hbar<=3.5=✓, hbar_thick<=10=✓, T/B<=1.15=✗ |
| storm | med 30.37 / B/R 1.09 / T/B 0.87 | med **35.90** / B/R **0.89** / T/B **1.14** / clip 0.05 / hbar 0.14% 6.4px | med +5.53 / B/R -0.195 / T/B +0.276 | median<=50=✓, clip<1.2=✓, B/R<=2.1=✓, hbar<=3.5=✓, hbar_thick<=10=✓, storm_median>=38=✗ |

- `final_start`：mean 53.26 / median 43.25 / clip 0.40% / T/B 1.588 / B/R 2.039 / hbar 0.81% 6.03 px / cyan 14.3% / mag 6.3%
- `final_hub`：mean 35.76 / median 26.33 / clip 0.13% / T/B 1.940 / B/R 1.757 / hbar 0.32% / dark 4.66%（死黑；m7 toe 抬底会修正，m7 模型 hub dark 1.57→0.05%）
- `final_site_e`：mean 52.87 / median 40.83 / clip 0.49% / T/B 1.541 / B/R 1.719 / hbar 1.97% 7.9 px
- `final_storm`：mean 39.56 / median 35.90 / clip 0.05% / T/B 1.144 / B/R 0.892 / magenta 36.7%

### 7.2 R10 集成树预测（m1 默认夜板 + m2 v2 + m6 v4 + m7 v4 + 本表 §6 默认）

六视点 median 投影（底 = m7 v4 CPU 模型在 R9 六视点上的预测 `audits/pred_v4_stats.json`；再按 `median ∝ rel^1.02` 套 M）：

| M（main.js 夜曝光乘子） | start | hub | site_n | site_s | site_e | site_w | 均值 | >50 个数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M=0.50 | 47.3 | 32.2 | 67.9 | 47.9 | 45.3 | 60.6 | **50.20** | 2 |
| M=0.47 | 44.4 | 30.2 | 63.7 | 45.0 | 42.5 | 56.9 | **47.12** | 2 |
| M=0.45 | 42.5 | 28.9 | 61.0 | 43.1 | 40.7 | 54.4 | **45.10** | 2 |
| M=0.44 | 41.5 | 28.2 | 59.6 | 42.1 | 39.8 | 53.2 | **44.07** | 2 |
| M=0.42 | 39.6 | 26.9 | 56.8 | 40.1 | 37.9 | 50.7 | **42.00** | 2 |

上表未含：m1 夜板 luma +0.8%（+0.4）、m6 v4 天空（median −0.2…−1）、m2 v2（+0.2…0.5）、m9 低空全息 + m10 crown（+0.5…+1.5）→
**M=0.44 时六视点 median 均值预测 ≈ 44.5–45.8（≤46 ✓）**，M=0.45 时 ≈ 45.5–46.8（临界），M=0.42 时 ≈ 42.5–43.8。

| 判据 | R9 基线 | R10 集成预测（M=0.44，§6 默认） | 结论 |
|---|---|---|---|
| 六视点 median 均值 ≤46 | 50.43 | **44.5–45.8** | ✅ 预期达标（M=0.44；若实测 >46 降 0.42） |
| 六视点 median 全部 ≤50 | 4/6（site_n 68.1 / site_w 61.1） | start ~41–42 ✓、hub ~28 ✓、site_s ~41 ✓、site_e ~40 ✓；**site_n ~59–61 ✗、site_w ~53–55 ✗** | ⚠️ 4/6；§5 需额外处理 |
| clip < 1.2% | 0.42%（max 0.72%） | 0.3–0.6% | ✅ 预期达标 |
| T/B ≤1.15（start/hub/site_e） | 1.58 / 1.85 / 1.51 | **1.38–1.50 / 1.65–1.82 / 1.35–1.48**（§4.2） | ❌ 不达标；需 §4.2 额外杠杆或改口径 |
| B/R ≤2.1 | 均值 2.49（6/6 超） | m7 默认 1.99（六视点）；叠 m1 夜板 ×0.852 → **≈1.70–1.90**；本班 R9 树实测 2.04/1.76/1.72 | ✅ 预期达标（若 <1.7 回调 m7 uWarmW 0.7–0.8） |
| hbar ≤3.5%、厚 ≤10 px | 0.39–2.24%、6.6–9.3 px | final 实测 0.32–1.97%、6.0–7.9 px；m7 不改光条权重 | ✅ 预期达标 |
| 暴风 median ≥38 | 30.37 | m1 stormLift=1.0@M0.50 → 39.6/38.8/38.0（m1 模型）；**M=0.44 需 stormLift 1.63**（本班实测 S=1.45→35.9） | ✅ 取 stormLift 1.6 时预期 38–39（紧）；1.7 更稳 |
| 暮/昼不变 | 62.3 / 131.3 | m1/m7/m6 都断言 night gate=0 位级不变；本班未重拍暮/昼（m13 base10：dusk 61.07 / day 130.82） | ✅（R10 模块 selftest 保证） |

### 7.3 风险清单（按严重度）

1. **T/B ≤1.15 三视点不可达**（§4）：m6 的预测模型 f=1 与真机天空占比 17% 矛盾；若不追加杠杆，预期 1.35–1.82。
2. **site_n / site_w median ≤50 不可达**（§5）：亮区在下半幅晶簇场；M 需 ~0.37 才能压到 50。
3. **stormLift 与曝光乘子耦合**：M 每降 0.01，storm median −约 0.9；M=0.44 时 stormLift 必须 ≥1.6（m1 默认 1.0 只够 M=0.50）。
4. **m9 低空全息 + m10 crown + m11 beams 加亮天空线**：按 m9 自报覆盖 3.6–4.0% 画面，可能把 median/T/B 再推高 ~0.5–1.5；首张集成真机图需复算。
5. **m1 默认 stormLift=1 与 m1 夜板同时生效**：m1 的 NIGHT_FOG luma +4.2% 与 stormLift 的雾色倍率叠加，M=0.44 若 storm 过亮（>42）把 stormLift 降到 1.4–1.5。
6. `final_hub` 在 M=0.44 下 dark% 4.66%（R9 树无 m7 toe）；m7 `uToeW=1` 是必选项（其模型 hub dark 1.57→0.05），否则 hub 会「死黑」。

---

## 8. 复验命令

在 `.ultramath/smy30sq63/m14/` 下（确定性：无随机、固定输入；`audits/*.json` 可逐字节重建）：

```bash
# 1) 统计/敏感度/预算（读 sweeps + R9 预览图；~1 s）
PYTHONHASHSEED=0 python3 scripts/analyze.py
# 2) 重建本报告（读 audits/*.json）
PYTHONHASHSEED=0 python3 scripts/make_tuning_r10.py
# 3) 自检（22 张 previews + audits + TUNING-R10.md 数字一致性；exit 0 打印 JSON）
../../../.scratch/node/bin/node out/selftest.mjs
# 4) 重拍全部 22 张（resume-safe：已有 png+json 的跳过；~30 min；每次只开 1 个 Chrome）
PYTHONHASHSEED=0 python3 scripts/run_jobs.py
#    或单张（示例：final_start）
python3 - <<'EOF'
import sys, json; sys.path.insert(0,'scripts'); import m14lib
cfg = json.load(open('scripts/final_cfg.json'))
print(' '.join(m14lib.shot_cmd('final_start', 'start', cfg)))
EOF
```

**集成后（R10 树）复验配方**：把上述 eval 换成 R10 真键（`__RSB.env().tune.nightKeyWarm=0.5`、
`__RSB.env().tune.nightFillWarm=1.0`、`__RSB.env().tune.stormLift=1.6`、`__RSB.post().final.uniforms.uToneW=1.0`）
——或用 m13 `shot10.mjs --view=<v> --day=0.02 --photo --wait=2500` 拍 R10 六视点后跑 `scripts/stats.py`：

```bash
# R10 集成后六视点 + storm + 追尾/演出（m13 shot10；--eval 写 main.js 调好的默认后不再需要 eval）
for v in start hub site_n site_s site_e site_w; do
  .scratch/node/bin/node ../m13/scripts/shot10.mjs previews/r10_$v --view=$v --day=0.02 --photo --wait=2500
done
.scratch/node/bin/node ../m13/scripts/shot10.mjs previews/r10_storm --view=start --day=0.02 --photo --wait=2500 --storm \
    --eval='window.__RSB.pinStorm("front", -80)'
python3 scripts/stats.py previews/r10_*.png --out=audits/r10_real_stats.json
```

---

## 9. 遗留 / 未做

1. **未在 R10 集成树实拍**：本班按 WP 在 R9 faf9383 树上扫参；§7.2 的 R10 预测来自 m1/m2/m6/m7 报告 + 本班 R9 真机敏感度的叠加，
   未含 m9 低空全息 / m10 crown / m11 光束 / m3 云闪的实际像素增量（需集成后首轮真机图复算）。
2. **未独测的旋钮**：夜间 bloom（`quality.bloomStrength` / 夜乘子）、`uVignette`、`megacity` 发光总量、m7 `uToeW>`1、
   逐视点（site_n/site_w）的湿地/晶簇场去亮——因 22 张预算用尽，均为估计（§4.2 已排序）。
3. **site_n/site_w 未拍**：按 WP 只拍 START+HUB(+site_e/storm)；它们的分析基于 R9 存档图 + m13 base10 同日图。
4. `h_glow070` 的 HUB 基线用 R9 存档 `r9_hub.png`（与 m13 base10_hub 一致，无同日控制图）；HUB 噪声量级同 START（±0.5）。
5. 噪声：单张复拍 band mean ±0.7；表里 |Δmean|<0.7、|ΔT/B|<0.03 的条目仅作参考。

---

## 附录 A：22 张清单（`audits/sweep_stats.json` + `previews/<name>.{png,json}`）

| # | name | 视点 | storm | cfg | mean | median | T/B | B/R | 耗时 s |
|---:|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | `s_base` | start | no | `{}` | 58.40 | 48.04 | 1.591 | 2.448 | 45 |
| 2 | `s_exp044` | start | no | `{"exposure_mul":0.44}` | 52.24 | 42.12 | 1.596 | 2.552 | 54 |
| 3 | `s_exp054` | start | no | `{"exposure_mul":0.54}` | 62.75 | 51.95 | 1.576 | 2.376 | 72 |
| 4 | `s_glow070` | start | no | `{"glowW":0.7}` | 58.01 | 47.48 | 1.566 | 2.471 | 83 |
| 5 | `s_glow100` | start | no | `{"glowW":1.0}` | 58.72 | 48.05 | 1.586 | 2.433 | 50 |
| 6 | `h_glow070` | hub | no | `{"glowW":0.7}` | 40.52 | 30.22 | 1.833 | 2.260 | 69 |
| 7 | `s_fogS090` | start | no | `{"fogScale":0.9}` | 58.06 | 47.60 | 1.574 | 2.462 | 66 |
| 8 | `s_fogS110` | start | no | `{"fogScale":1.1}` | 57.93 | 47.27 | 1.574 | 2.469 | 79 |
| 9 | `s_fogC065` | start | no | `{"fogColorMul":0.65}` | 59.14 | 48.38 | 1.616 | 2.414 | 114 |
| 10 | `s_warm1` | start | no | `{"keyB":0.78,"hemiB":0.85}` | 58.34 | 47.88 | 1.583 | 2.428 | 224 |
| 11 | `s_warm2` | start | no | `{"keyB":0.6,"hemiB":0.72}` | 58.07 | 47.47 | 1.584 | 2.420 | 213 |
| 12 | `s_fillRatio` | start | no | `{"fillCyan":0.6,"fillMag":1.3}` | 58.10 | 47.70 | 1.564 | 2.365 | 161 |
| 13 | `s_wet020` | start | no | `{"wetWetness":0.2}` | 57.43 | 46.47 | 1.641 | 2.429 | 148 |
| 14 | `s_wetRefl19` | start | no | `{"wetRefl":1.9}` | 58.38 | 47.86 | 1.564 | 2.436 | 129 |
| 15 | `s_postS060` | start | no | `{"postSplit":0.6}` | 58.10 | 47.73 | 1.566 | 2.134 | 102 |
| 16 | `s_postS035` | start | no | `{"postSplit":0.35}` | 57.73 | 47.17 | 1.567 | 1.967 | 64 |
| 17 | `storm_lift080` | start | yes | `{"stormLift":0.8}` | 43.95 | 37.77 | 0.887 | 1.017 | 46 |
| 18 | `diag_nosky` | start | no | `{}` | 57.52 | 47.03 | 1.580 | 2.493 | 47 |
| 19 | `final_start` | start | no | `{"exposure_mul":0.44,"glowW":0.7,"wetWetness":0.46,"wetRefl":1.6,"keyB":0.8,"hemiB":0.86,"fillCyan":0.6,"fillMag":1.3,"p` | 53.26 | 43.25 | 1.588 | 2.039 | 85 |
| 20 | `final_hub` | hub | no | `{"exposure_mul":0.44,"glowW":0.7,"wetWetness":0.46,"wetRefl":1.6,"keyB":0.8,"hemiB":0.86,"fillCyan":0.6,"fillMag":1.3,"p` | 35.76 | 26.33 | 1.940 | 1.757 | 55 |
| 21 | `final_site_e` | site_e | no | `{"exposure_mul":0.44,"glowW":0.7,"wetWetness":0.46,"wetRefl":1.6,"keyB":0.8,"hemiB":0.86,"fillCyan":0.6,"fillMag":1.3,"p` | 52.87 | 40.83 | 1.541 | 1.719 | 42 |
| 22 | `final_storm` | start | yes | `{"exposure_mul":0.44,"glowW":0.7,"wetWetness":0.46,"wetRefl":1.6,"keyB":0.8,"hemiB":0.86,"fillCyan":0.6,"fillMag":1.3,"p` | 39.56 | 35.90 | 1.144 | 0.892 | 48 |

（`diag_nosky` 的 cfg 为 `{}`，另带 1 条 raw eval 隐藏天空；`storm_lift080` 另有 `pinStorm("front",-80)`；`final_storm` 同。）

