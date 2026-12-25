# m14 REPORT — R8 真机观感调参分析（离线前向模型 · 无浏览器）

**方向**：`d16`。本板中 m13/d15 拥有真机 R8 基线与拍摄工具、m16/d1 拥有 CDP QA 工具，Chrome 采集方向已被占用。
m14 按注册方向实现**源码同式离线前向调参模型**，用 m13 已拍好的真机 R8 基线 `base_start.png` /
`base_site_s.png` 及其 `shot9.mjs` JSON 作锚点，完成 START + SITE_S 两视点的因子扫频、敏感度表与 R9 默认值建议。
**没有新启动 Chrome，没有改 `public/assets/`、`src/`、`docs/`、`tools/`、`index.html`、`.scratch/chrome/shoot.mjs` 或任何他人目录。**

## 产物

| 路径 | 内容 |
|---|---|
| `out/TUNING.md` | **主交付**：R8 问题、统计口径、模型校验、环境/post/光穹敏感度表、R9 推荐默认值表、`uGlowW` 区间、量化判据达标表、真机复验命令 |
| `out/sim/*.png` | 22 张模型预测扫频图（11 组合 × START/SITE_S；1280×720；**非真机新拍**，真机原图在 `previews/`） |
| `out/figures/sensitivity_luma.png` `sensitivity_geometry.png` `r9_before_after.png` `glow_weights.png` | 敏感度条形图、R9 前后对照、R8→m6 R9 光穹权重图 |
| `previews/r8_start_real.png` `previews/r8_site_s_real.png` | m13 真机 R8 基线（只读复制，用于报告自包含对照） |
| `audits/tuning_stats.json` `audits/tuning_sensitivity.csv` | 25 因子 × 2 视点完整指标 + 相对 base 数据 |
| `audits/model_validation.json` `audits/model_diagnostics.json` | ACES 往返、decompose/beauty 往返误差、模型 base 与真机偏差、雾/光穹诊断 |
| `audits/lever_analysis.json` `audits/lever_analysis.log` | 额外全局杠杆（`toneMappingExposure` 1.11→0.50…1.00、moon ×0.4…1.0）预测表 |
| `scripts/` | `stats.py` `color_model.py` `pipeline_model.py` `env_model.py` `sky_model.py` `run_tuning.py` `lever_analysis.py` `validate_model.py` `plot_results.py` `make_tuning_md.py`（固定输入、无随机、可重跑） |

## 核心指标（真机 R8 基线 → 模型预测 R9 默认）

| 视点 | 状态 | meanY /255 | medianY /255 | clip% | T/B | bar% | cyan% | B−R |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| START | R8 真机 | 106.6 | 96.9 | 1.49 | 1.40 | 2.43 | 14.7 | +0.240 |
| START | R9 默认（m6+m7(含 fogScale 0.9769)+m8+bloom×0.9667，模型） | 88.6 | 78.8 | 1.04 | 1.26 | 1.44 | 30.3 | +0.245 |
| SITE_S | R8 真机 | 106.6 | 103.0 | 1.03 | 0.93 | 2.93 | 19.2 | +0.187 |
| SITE_S | R9 默认（模型） | 83.8 | 85.4 | 0.84 | 0.81 | 1.81 | 23.0 | +0.181 |

模型校验：ACES 逆变换 MAE 0.0017 LSB（[0,4]³ 非截断网格）；decompose 往返 MAE 0.081 LSB（两视点）；
beauty 全链往返 MAE 3.21 / 4.47 LSB（p99 32.9 / 30.2）；模型 base 相对真机 meanY −1.6 / −3.8、median −2.6 / −3.1。
用于**相对敏感度**可信；绝对数值有 ~2–3/255 模型误差。

## 关键结论

1. **R8 问题量化**：两视点 median 96.9–103.0/255、dark% 0%、clip 1.03–1.49%（贴 1.5% 线）、
   START T/B 1.40、bar 2.43–2.93%、cyan 14.7–19.2%、B−R +0.187…+0.240——过亮、偏蓝、光条粗亮、顶部偏亮。
2. **敏感度排序（|ΔmeanY|，START / SITE_S）**：hemi×0.60 −5.9/−5.9；fill×0.50 −4.9/−4.9；
   m6 R9 glow −3.4/−6.4（R8 权重×0.60 −3.4/−6.5）；fog×1.30 −4.1/−3.1；ana0.25 −2.6/−2.6；
   amb×0.60 −1.0/−1.1；bloom×0.80 −1.8/−1.9；bloom×0.9667 −0.3/−0.3；fogcol×0.70 −0.6/−0.7；star0.42 −0.1/−0.1。
3. **光条**：`uCyberAna 0.25/0.40/0.55` 使 bar% Δ −0.59/−0.50/−0.39 pp（START）、−0.34/−0.29/−0.25（SITE_S）；
   R9 0.48+阈值0.95+σ0.559 组合 bar 1.92/2.57（−0.48/−0.26）。**R8 `uCyberAna=0` = 自动 0.80，不是关闭**（模型 Δ=0）。
4. **光穹**：m6 R9 权重表（3.539/5.677=0.623×）+ 高度 ×0.912，在视野天空上能量 0.612/0.601×，
   单因子 meanY −3.4/−6.4、顶带 −7.5/−12.8、T/B −0.09/−0.11。`uGlowW` 默认 1.0；微调建议 **0.85–1.15**
   （若沿用 R8 权重等价 **0.58–0.62**）。
5. **发现 m7 默认雾密度与 WP 约束冲突**：`FOG_NIGHT=0.00105` 在 1100 m 不透明度 **73.66%** > 72%；
   精确上限 ρ≤0.0010257。建议 `env.tune.fogScale` 默认 **0.9769**（或 `FOG_NIGHT=0.00102–0.00103`），
   本报告 R9 合成按 0.00105×0.9769 建模。
6. **硬判据 gap**：m6+m7+m8 默认仅把 median 降到 79–85/255，**达不到 WP 字面 median 25–50/255**。
   若必须达标，模型显示需 main.js 夜间 `toneMappingExposure` 1.11→**0.55**（median 44.3/48.7、clip 0.44–0.63%），
   或 moon×0.60+exposure 0.65（median 42.5/45.9，但 sat 0.62–0.68、START T/B 变差）；详见 `out/TUNING.md` §6.2。
   R9 新 wet_ground/雨滴/show 灯未入模型，集成后会再增亮，最终曝光需真机复核。
7. **START T/B**：R9 默认 1.26 仍高于 1.0；SITE_S 0.81 已过。R9 wet_ground 倒影/溅射为 additive 地面层，
   预期抬底带改善 T/B；需真机确认。若仍高，可 `uGlowW=0.85` + 提高 `fogScale`（模型顶带可再降 ~5–10/255）。

## 集成注意点

- 对齐 m6/m7/m8 已交付文件：光穹权重取 m6 `out/sky.js` v3（`R9_WEIGHTS` + 新高度 profile），
  env 取 m7 `out/environment.js`（`FOG_NIGHT=0.00105`、雾色 (0.028,0.034,0.105)、hemi 夜项 0.55、
  `NIGHT_SKY×0.75`、amb 0.28、fill 0.55/0.42；**请把 `tune.fogScale` 默认改为 0.9769** 或调整常量为 ≤0.0010257），
  post 取 m8 `out/post.js`（0.48 / 0.95 / σ0.02802 / uStarAmt 0.42 / `uAnaW` `uStarW` `uRainLensW`=1）。
- main.js bloom 建议按 m8：`strength *= (1−nightF·0.42)`（夜 std 0.232，hi 0.278；仅 −3.3%）；
  若集成后仍亮可改 `0.45`（std 0.22，再 −5%）或采用 §6.2 曝光杠杆。
- 不要在 R8 语义下用 `uCyberAna=0` 当关闭；R9 用 `uAnaW=0`，或 `uCyberAna` 钉一个极小非零值（如 `0.0002`）。
- `out/sim` 22 张为模型预测；真机复验用 m13 的 `scripts/shot9.mjs --eval ...`（`out/TUNING.md` §7 有 22 张图对应组合与
  fog/hemi/amb/fill/ana/bloom 的注入片段），或集成后用 m16 `qa9.mjs --all`。

## 审计/检查

- `python3 scripts/run_tuning.py ...` 退出 0；`audits/tuning_stats.json` 含 2 poses × 25 factors；22 张 `out/sim/*.png`
  逐张重新 `stats.analyze()` 与 JSON 对比 0 mismatch（1280×720）。
- `python3 scripts/validate_model.py` 退出 0（ACES 往返、decompose/beauty 往返、base 对照）。
- `python3 scripts/lever_analysis.py` 退出 0（exposure/moon 19 组合 × 2 视点）。
- `python3 scripts/plot_results.py`、`python3 scripts/make_tuning_md.py` 退出 0（4 张图、TUNING.md 重新生成）。
- 所有脚本无随机数/固定种子；`PYTHONHASHSEED=0` 可重跑。

## 遗留 / 未做

1. **未做 m14 真机运行时扫频**：Chrome 方向被 m13/m16 占用，本板要求方向唯一；本报告的扫频是离线模型预测，
   不是 WebGL 实拍。§7 已给出可直接由 m13/m16/协调者执行的 `shot9.mjs --eval` 复验配方。
2. 模型不含 R9 新 wet_ground / 雨溅 / 镜头雨珠 / 天空全息 / show arrays / 雷闪 / 演出脉冲；粒子与 wet_ground 的
   实际增量亮度可能使 median/T-B 偏移 ±5–10/255，需集成后真机复测。
3. 字面 median 25–50/255 未由 m6–m8 默认值达成；是否动 main.js 夜间曝光由协调者决策。
4. m7 默认 `tune.fogScale=1` 时 1100 m 雾遮挡 73.66% 超 WP 72% 上限，需按上文改默认或常量。

STATUS: READY
