# m7 · `post.js` 后期 v4（RED STARBASE 第十轮「雨夜盛典 · 观感收口与升级优化」）

**结论**：`out/post.js` 完成，可直接整文件替换 `src/fx/post.js`（R9，714 行，sha256 `c392c84339b9…`）。
R9 的 pass 链 / 渲染目标 / bloom 三参数 / 返回键 / 旧 35 个 uniform / 8 条旧曲线 / R9 常量全部原样保留，
`final.uniforms` 35 → **41** 键（新增 `uWarmAmt/uWarmW/uToneW/uToeW/uLightning/uLightW`）。v4 做四件事：
① **白平衡 + 分离调色收口**：夜间低中调暖化 `(R×1.040, G×0.992, B×0.940)`（`uWarmAmt`: 昼 0 / 晴夜 1 / 暴风 0.434），
高光霓虹 90% / 品红招牌 65% 豁免；冷阴影 split 权重 0.98→**0.75**（`uToneW` 可调），高光品红/琥珀 0.92 不变，
青主导高光 95% 拉回中性冷（保青霓虹）。模型六视点 **B/R 2.493 → 1.991（−20.1%）**，cyan 29.9→32.3%、magenta 2.84→3.90%；
**暮/昼与 R9 位级一致**（night gate = 0 时公式严格退化为 R9）。② **暗部 toe 抬升**：去掉 R9 两条靛蓝 floor（只在昼暮
`legacy=1-nightGate` 保留以守昼暮），夜间加一条中性暖 toe floor `(0.0120, 0.0108, 0.0078)`×toe mask（`uToeW`），
六视点 dark%（luma≤10）**0.26 → 0.009**（hub 1.57 → 0.05），median 50.43 → **50.20**（不升反降）。③ **雨珠层 v2**：
12 颗滑落珠改 stick-slip 曲线 + **汇聚**（半径 0.78→1.34，带卫星珠被吸入 + 闪烁脉冲）；16 颗静态珠改**凝结**
（0.58→1.22 缓慢长大、微漂移、末段滑落淡出）；仍 1 次 tDiffuse 采样 / 0 贴图 / 28 颗。④ **闪电眩光**：新增输入
`uLightning`（main.js 一行 `fu.uLightning.value = env.flash || 0`，缺省 0 = 无操作）+ `uLightW`(默认 1)；
复用 anamorphic 的中心 tStreak 采样 + **恰好 2 次新增 tStreak 采样**（±0.012 UV-y，`LIGHTNING_STEP`）构成冷白宽光晕，
另有径向 + 上半屏解析提亮（uLightning=1 时中心 ≈ +0.04 linear / 顶带 ≈ +0.02）。全 FINAL `texture2D` 9 → 11（+2 ≤ 2）。

自检 `node --check` PASS、`out/selftest.mjs` **240/240 PASS**（R9 182 项基线逐项保留更新 + 58 项 R10 新增，exit 0 打印 JSON）、
GLSL ES 1.00 编译 **5/5 PASS**、沙箱 `check-js` PASS、R9 契约超集 9/9 PASS、两次完整 `run_all.sh` 产物 sha256 逐字节一致。
CPU 模型预测（非真机，禁 Chrome）：六视点 B/R 1.991、median 50.20、day/dusk 不动、storm median 30.4→31.4（另有 m1
stormLift 到 ≥38）、雨层/闪电模拟均 PASS。真机复验属 m13/m14/m16。**STATUS: READY**。

---

## 1. 产物路径

均在本目录 `.ultramath/smy30sq63/m7/` 下：

| 路径 | 说明 | 规模 / sha256（前 16） |
|---|---|---|
| `out/post.js` | **交付件**：整文件替换 `src/fx/post.js`（R10 post v4） | 869 行 / 51 424 B / `a8ed3138634d48e1` |
| `out/selftest.mjs` | **交付件**：Node 自检（可直接 `node out/selftest.mjs`，exit 0 打印 JSON） | 765 行 / 57 556 B / `f47b33c82350613f` |
| `scripts/build_v4.py` | 由 `src/fx/post.js` 精确锚点生成 `out/post.js`（每处锚点唯一断言） | 25 975 B |
| `scripts/build_selftest_v4.py` | 由 R9 m8 selftest 精确锚点生成 `out/selftest.mjs`（保留 182 项 + 追加第 8 节） | 28 930 B |
| `scripts/glsl_validate.py` | 抽 `out/post.js` 5 段 GLSL 套 three ES 1.00 prelude，`/opt/math/bin/glslangValidator` 编译 + ES1 危险项扫描 | → `audits/glsl_validate.{txt,json}` |
| `scripts/contract_dump.mjs` | 导出/返回键/pass 链/41 uniform 默认/昼-夜-暴风-闪电派生值 → `audits/contract.json` | — |
| `scripts/verify_superset.mjs` | vs `src/fx/post.js`：导出/返回键/35 旧 uniform 类型默认/pass 链/bloom/8 曲线位级一致 → `audits/superset_vs_r9.json` | 9/9 PASS |
| `scripts/curves_table.mjs` | 全曲线表 + 常量 → `audits/curves_table.md` | — |
| `scripts/grade_model.py` | 精确 three.js r169 ACES + sRGB 正/逆变换 + R9 cyber grade 逆 + 平滑函数 | — |
| `scripts/grade_v4.py` | R10 cyber block 的逐像素 numpy 镜像（与 shader 逐行一致，含 nightGate / 相位保护 / toe / legacy floor） | — |
| `scripts/predict_v4.py` | 在 6 张 R9 夜图 + storm/dusk/day/show_hub/bolt 上预测 v4 → `previews/pred_v4_*.png`、`audits/pred_v4_stats.json` | — |
| `scripts/sensitivity_v4.py` | `uWarmW × uToneW × uToeW` 敏感度表 → `audits/sensitivity_v4.{json,md}` | — |
| `scripts/rain_sim.py` | 雨珠层 GLSL 的 numpy 逐像素移植 + 解析单元检查 + 4 帧预览 → `audits/rain_sim.json`、`previews/rain_v4_t*.png` | PASS |
| `scripts/lightning_sim.py` | 闪电眩光块 CPU 模拟（近似 tStreak：R9 提取 + σ0.028 水平高斯）→ `audits/lightning_sim.json`、`previews/pred_v4_*_glare*.png` | PASS |
| `scripts/make_previews.py` | 并排对比图 `previews/pred_v4_compare.png`、B/R 柱状图 `previews/pred_v4_bars.png` | — |
| `scripts/run_all.sh` | 一键重跑全部检查/预测/模拟 + sha256 manifest（两次运行 manifest 逐字节一致） | 58→61 行 manifest |
| `audits/selftest.txt` | 自检原始输出（240 PASS / 0 FAIL） | — |
| `audits/glsl_validate.{txt,json}` | 5 段着色器 ESSL 1.00 编译结果 | 5/5 PASS |
| `audits/check_js_post.json` | 仓库 `tools/qa/check-js.mjs` 沙箱副本（post.js + depth_ao.js） | ok=true |
| `audits/contract.json` | 契约快照（41 uniform 默认 / 派生 / 曲线 / 常量） | — |
| `audits/superset_vs_r9.json`、`superset_stdout.txt` | R9 契约超集 9 项检查 | 9/9 |
| `audits/curves_table.md` | 10 条曲线全扫 + 常量 | — |
| `audits/pred_v4_stats.json`、`predict_v4_stdout.txt` | 预测统计（R9 vs R10 默认） | — |
| `audits/sensitivity_v4.{json,md}` | 调参敏感度表（给 m14） | — |
| `audits/rain_sim.json`、`lightning_sim.json` | 雨层 / 闪电 CPU 模拟结果 | PASS / PASS |
| `audits/manifest_sha256.txt`、`run_all_{1,2,3}.log` | 产物 sha256 清单与三次完整运行日志（1/2 逐字节一致） | — |
| `previews/pred_v4_{start,hub,site_n,site_s,site_e,site_w,storm,dusk,day,show_hub,bolt}.png` | **CPU 预测**图（1280×720） | 非真机 |
| `previews/pred_v4_compare.png`、`pred_v4_bars.png` | R9 vs 预测 R10 三视点并排 / B/R 柱状图 | — |
| `previews/rain_v4_t{00,04,08,12}.png` | 雨珠层 v2（滑落/汇聚/凝结 + 折射 + glint）合成预览 | 480×270 |
| `previews/pred_v4_{bolt,start,hub}_glare{0,1}.png`、`pred_v4_bolt_glare_diff_x4.png` | 闪电眩光模拟（uLightning 0 vs 1）及 ×4 差值图 | — |

> 预览是 **CPU 数值模拟**（m7 不持有 Chrome 权限，铁律 4），不是真机截图；真机截图/验收属 m13/m14/m16。

重跑：
```bash
bash .ultramath/smy30sq63/m7/scripts/run_all.sh
# 或单步：
REPO=$(pwd); NODE=.scratch/node/bin/node
$NODE --check .ultramath/smy30sq63/m7/out/post.js
$NODE .ultramath/smy30sq63/m7/out/selftest.mjs
python3 .ultramath/smy30sq63/m7/scripts/glsl_validate.py
$NODE .ultramath/smy30sq63/m7/scripts/verify_superset.mjs
```

---

## 2. 契约保持与新增面

- **返回键不变**：`{ composer, bloom, ssao, final, fxaa, setSize }`（`contract.json` + selftest 钉死）。
- **pass 链不动**：`RenderPass → DepthAOpass(可选) → UnrealBloomPass → AnamorphicPass → ShaderPass(FINAL) → OutputPass → FXAA`；
  ssao on = 7 pass、off = 6 pass；`passes[0]` RenderPass、`post.ssao = passes[1]`。**零新 pass / 零新 RT / 零新 draw**。
- **bloom 三参数不写**：创建仍 `atScale(new UnrealBloomPass(new THREE.Vector2(w, h), quality.bloomStrength, 0.55, 1.5), 0.5)`；
  `bloomKnobsAtCreate = {strength:0.4, radius:0.55, threshold:1.5}`（测试值），本文件从不写 `strength/threshold/radius`。
- **旧 35 uniform 原样**：18 个 legacy + R7 9 + R8 4 + R9 4 = 35；名字/类型/数值默认均与 R9 逐项一致
  （`superset_vs_r9.json`：missing=none、kind mismatch=none、default mismatch=none）。
  `main.js` 每帧写的 9 个（`uTime uStorm uGodRay uCA uNight uGrain uVignette uDirt uFlash`）与 `director.js` 写的 10 个全部命中。
- **新 6 键（35 → 41）**：

  | uniform | 默认 | 语义 |
  |---|---|---|
  | `uWarmAmt` | `0` | **派生**（同 `uRainLens` 模式）：`cyberWhiteBalanceAmount(night, storm)`，昼 0 / 晴夜 1 / 暴风 0.4（stormF 0.943 → 0.4342） |
  | `uWarmW` | `1.0` | 调参：乘 `uWarmAmt`（0 = 关白平衡；clamp 0..2；NaN→1、负→0 由 sync 治愈） |
  | `uToneW` | `1.0` | 调参：乘冷阴影 split 权重（默认 0.75；0 = 无冷 split；clamp 0..2） |
  | `uToeW` | `1.0` | 调参：乘中性暖 toe floor（0 = 关；clamp 0..2） |
  | `uLightning` | `0` | **输入**：闪电 0..1，集成时 main.js 写 `env.flash`；shader clamp 0..1.5；sync 只治 NaN/负 |
  | `uLightW` | `1.0` | 调参：乘闪电眩光（0 = 关；clamp 0..2） |

- **导出超集**：R9 12 个导出（`createPost` + 8 曲线 + `STARBURST_STEP` + `RAIN_LENS` + `ANA_BLUR_SIGMA`）全部保留且 8 曲线位级一致；
  新增 4 个：`cyberWhiteBalanceAmount(night, storm)`、`TONE_CLOSURE`（冻结常量表）、`LIGHTNING_STEP`（0.012）、`LIGHTNING_GLARE`（冻结权重）。
  `RAIN_LENS` 旧字段（6×2 + 8×2 = 28）不变，新增 `{merging: 12, condensing: 16, version: 4}`。
- **确定性**：无 `Math.random()`/`Date`；dirt canvas 仍固定种子 `mulberry32(0x5EED7A11)`；雨滴/闪电/new grade 全是
  `uTime/uNight/uStorm/uLightning` 的纯函数；`syncCyber()` 零分配（只写 number 字段）。
- **采样预算**：FINAL `texture2D` 静态计数 **11**（R9 9）：`tDiffuse` 7（不变；中心 1 + CA 2 + god-ray 1 + star 2 + 雨 1）、
  `tStreak` 3（R9 1，**+2 = 闪电竖直偏移**，中心采样与 anamorphic 共享）、`uDirtTex` 1（不变）。**新增采样 = 2 ≤ 2**。
  白昼 / `uRainLensW=0` / `uLightning=0` 时对应分支不进入，不取样。

### 与 R9 的差异一览

| # | 项 | R9 v3 | **R10 v4** |
|---|---|---|---|
| ① | 夜间白平衡 | 无 | `uWarmAmt` 夜间 1：低中调 `(1+0.040wb, 1-0.008wb, 1-0.060wb)`；高光 `hiW` 90% / 品红牌 `magKeep` 65% 豁免；uWarmW 乘 |
| ② | 冷阴影 split | `mix(1, (0.73,1.015,1.33), 0.98·shW·uCyberTone)` | `coolW = mix(0.98, 0.75, nightGate)`，`× shW·uCyberTone·clamp(uToneW,0,2)`（昼暮 nightGate=0 → 0.98 = R9） |
| ③ | 高光 split | 品红/琥珀 0.92 | 不变；青主导高光 `hot = mix(hot, (1.01,0.995,1.03), 0.95·cyanHi·nightGate)`（cyan 霓虹 hue 205.5→207.2，R9 为 217.6 出青窗） |
| ④ | 暗部 floor | indigo `(0.0006,0.0028,0.0110)·shW` + `(0,0.0006,0.0030)·toeW` | 夜间改中性暖 toe floor `(0.0120,0.0108,0.0078)·toeW`（&times;uToeW）；旧 floor &times;(1-nightGate) 只留给昼暮位级不变 |
| ⑤ | 雨珠层 | 12 匀速滑落 + 16 静止 | 12 stick-slip + **汇聚**（半径 0.78→1.34、卫星珠吸入、merge=0.80 glint 脉冲）+ 16 **凝结**（0.58→1.22、漂移、末段滑落）；仍 1 tap / 0 贴图 |
| ⑥ | 闪电 | 无（uFlash 仅 launch 暖偏置） | 新 `uLightning`/`uLightW` + 2 新 tStreak tap 的冷白眩光（halo×0.22 + 解析 0.005+0.015·sky+0.020·rad+0.010·lum） |
| ⑦ | `final.uniforms` | 35 键 | **41 键**（+6） |
| ⑧ | 采样 | 9 次 texture2D（7 tDiffuse + 1 tStreak + 1 dirt） | 11 次（+2，仅闪电） |

---

## 3. CPU 模型与实测数字（非真机）

### 3.1 方法

- **精确逆变换**：`grade_model.py` 实现 three r169 `ACESFilmicToneMapping`（含 ACESInput/Output 矩阵、RRTAndODTFit）与 sRGB 传递函数的正/逆；
  把 R9 真机预览（1280×720）逆回线性 HDR（往返误差 ~1e-5 级），再在**线性域**先逆 R9 cyber grade，再套 `grade_v4.py`
  （与 `out/post.js` 的 `if (uCyberTone > 0.001){…}` 逐行一致），按新旧 grade 比值乘回原 HDR，重新 ACES+sRGB 得预测图。
- 每视点 `nightF/stormF`：六夜视点 (1,0)、storm (1, 0.943)、dusk/day (0,0)（dusk 的 `uCyberTone` 由 `cyberToneWeight` 给 0.12，
  nightGate/白平衡均 0 → 与 R9 公式完全一致，模型对随机样本最大差 1e-10）。
- 方法只覆盖 FINAL 的 cyber block（白平衡 + split 收口 + toe floor），**不含**雨珠/闪电/streak 等时空层（分别用 `rain_sim.py` /
  `lightning_sim.py` 验）；模型不含 FXAA 后再采样差异，也不含 m1/m6/m2/m3 等其它模块的改动。**真机数字待 m13/m14/m16**。

### 3.2 六视点 + 附加视点（默认 uWarmW=uToneW=uToeW=1）

| 视点 | B/R | medianY | meanY | cyan% | magenta% | dark% | clip_any% |
|---|---|---|---|---|---|---|---|
| start | 2.45 → **1.99** | 48.0 → 47.3 | 58.52 → 58.60 | 17.7 → 20.5 | 2.8 → 6.7 | 0 → 0 | 0.53 → 0.53 |
| hub | 2.24 → **1.64** | 30.8 → 32.2 | 41.33 → 42.71 | 11.7 → 13.1 | 1.8 → 1.9 | 1.57 → **0.05** | 0.18 → 0.18 |
| site_n | 3.41 → **2.74** | 68.1 → 67.9 | 67.38 → 67.61 | 59.4 → 60.4 | 3.4 → 4.6 | 0 → 0 | 0.28 → 0.28 |
| site_s | 2.07 → **1.67** | 48.7 → 47.9 | 54.81 → 54.93 | 18.3 → 22.0 | 2.8 → 4.9 | 0 → 0 | 0.41 → 0.41 |
| site_e | 2.06 → **1.69** | 45.9 → 45.3 | 58.32 → 58.44 | 20.2 → 23.4 | 3.2 → 2.8 | 0 → 0 | 0.72 → 0.66 |
| site_w | 2.74 → **2.20** | 61.1 → 60.6 | 62.93 → 63.21 | 52.3 → 54.7 | 3.1 → 2.4 | 0 → 0 | 0.37 → 0.30 |
| **六视点均值** | **2.493 → 1.991（−20.1%）** | **50.43 → 50.20** | **57.22 → 57.58** | **29.9 → 32.3** | **2.84 → 3.90** | **0.262 → 0.009** | **0.417 → 0.396** |
| storm | 1.09 → 0.90 | 30.4 → 31.4 | 36.61 → 37.54 | 2.5 → 2.4 | 26.6 → 22.0 | 0.32 → 0.01 | 0.05 → 0.05 |
| dusk | 0.89 → 0.89 | 62.3 → 62.3 | 75.50 → 75.50 | 1.3 → 1.4 | 28.7 → 28.7 | 0.02 → 0.02 | 0.49 → 0.49 |
| day | 0.69 → 0.69 | 131.3 → 131.3 | 123.66 → 123.66 | 2.3 → 2.3 | 0.6 → 0.6 | 0.02 → 0.02 | 0.51 → 0.51 |
| show_hub | 2.45 → 1.87 | 41.0 → 40.9 | 47.72 → 48.38 | 16.4 → 20.8 | 1.7 → 1.8 | 1.24 → 0.02 | 0.24 → 0.24 |
| bolt | 2.09 → 1.77 | 54.6 → 53.9 | 65.43 → 65.19 | 10.1 → 12.3 | 4.2 → 6.8 | 0 → 0 | 0.50 → 0.50 |

结论：m7 默认单独把六视点 B/R 从 2.49 拉到 **1.99**（已 < 2.1，给 m1 留 ~20% 余量；m1 自报默认夜色温 + 雾改色后合计预计
1.7–1.9，见 d8 f8）；median 均值 50.43→50.20（**不增**，且 hub dark 1.57→0.05 达成防死黑）；cyan / magenta 份额不降反升
（冷蓝雾变青/品红更饱和）；暮/昼位级不变。

### 3.3 调参敏感度（给 m14；完整表 `audits/sensitivity_v4.md`）

| 旋钮 | 值 | 六视点 B/R | median | mean | cyan% | magenta% | dark% | hub dark% | storm median |
|---|---|---|---|---|---|---|---|---|---|
| `uWarmW` | 0.0 | 2.150 | 50.29 | 57.72 | 30.6 | 4.09 | 0.01 | 0.04 | 31.44 |
| | 0.5 | 2.069 | 50.25 | 57.65 | 31.5 | 4.03 | 0.01 | 0.05 | 31.43 |
| | **1.0** | **1.991** | **50.20** | **57.58** | **32.3** | **3.90** | **0.01** | **0.05** | **31.41** |
| | 1.5 | 1.917 | 50.15 | 57.51 | 33.3 | 3.79 | 0.01 | 0.06 | 31.40 |
| | 2.0 | 1.845 | 50.07 | 57.42 | 34.9 | 3.69 | 0.01 | 0.06 | 31.40 |
| `uToneW` | 0.0 | 1.583 | 50.81 | 58.05 | 36.1 | 4.49 | 0.01 | 0.05 | 31.94 |
| | 0.5 | 1.770 | 50.59 | 57.85 | 34.0 | 3.94 | 0.01 | 0.06 | 31.70 |
| | **1.0** | **1.991** | **50.20** | **57.58** | **32.3** | **3.90** | **0.01** | **0.05** | **31.41** |
| | 1.5 | 2.261 | 49.71 | 57.24 | 31.8 | 3.48 | 0.01 | 0.06 | 31.11 |
| | 2.0 | 2.582 | 49.26 | 56.87 | 32.5 | 1.94 | 0.01 | 0.05 | 30.79 |
| `uToeW` | 0.0 | 2.073 | 49.64 | 56.35 | 33.0 | 3.94 | 0.55 | 3.26 | 29.40 |
| | 0.5 | 2.030 | 49.92 | 56.98 | 32.7 | 3.99 | 0.17 | 1.04 | 30.41 |
| | **1.0** | **1.991** | **50.20** | **57.58** | **32.3** | **3.90** | **0.01** | **0.05** | **31.41** |
| | 2.0 | 1.925 | 50.74 | 58.75 | 31.5 | 3.69 | 0.00 | 0.00 | 33.40 |

读数：
- `uWarmW` 每 +1.0：B/R ≈ **−0.16**，median −0.08，cyan +2.5pp；0 = 关白平衡但保留 split 收口/toe。
- `uToneW` 每 +1.0：B/R ≈ **+0.40**（冷阴影 split 变强）；0 时 cyan 36.1 / B/R 1.58（很暖），2.0 时 B/R 2.58 / magenta 1.94（冲淡品红，不推荐 >1.2）。
- `uToeW` 1.0 是拐点：0 时 hub dark 3.26%（死黑）、median 49.64（−0.56）；1.0 时 dark 0.01%、median 50.20；2.0 时 dark 0、median 50.74、storm median 33.4。
- **m14 建议**：先 `uWarmW=1, uToneW=1, uToeW=1`；若集成后（含 m1 默认）六视点 B/R < 1.70 或观感过暖 → `uWarmW 0.7–0.8` 或 `uToneW 0.9`；
  若仍 > 2.10 → `uWarmW 1.2–1.5`（或 `uToneW 0.9`）；需要再压 median 0.3–0.5 且可接受 hub dark ~0.7% → `uToeW 0.8`；
  暴风若被 m1 提亮后偏橙 → `uWarmW 0.8`（暴风本来就 ×(1−0.60·stormF)=0.434 自阻尼）。

### 3.4 雨珠层 v2（`rain_sim.py`，PASS）

- 解析逐 cell：12 滑落珠周期 27.4–54.9 s，headY 行程 0.04–0.30（0.5 cell 内 0.26 帧高），半径 0.78→1.34（**汇聚**），
  卫星珠距离 `(0.012+0.014h2)·(1−merge)`→0 并在 merge≈0.80 触发 `1+0.9·exp(−pm²)` glint 脉冲（回缩时 1.0）；
- 16 静态珠凝结周期 28.3–60.1 s，半径 0.58→1.22，末段 26% 周期下滑 0.10 cell 并淡出；
- 4 帧 480×270 逐像素（遮罩覆盖 0.42–0.46%，glint 最大 1.08–1.65，mask 相邻帧平均差 0.0026–0.0029）；同 t 两次逐像素相等
  （确定性）；`RAIN_LENS = 12+16=28`、12 satellites；GLSL 零 texture tap；实际 shader 雨块仍 1 次 `tDiffuse` 取样。
- 说明：光晕/折射只需把 `rMask` 处的一小块屏幕混入翻转样本，不新增采样；glint 仍用 R9 冷白 `(0.60,0.78,1.00)×0.085`。

### 3.5 闪电眩光（`lightning_sim.py`，PASS）

以 R9 `r9_bolt` 预览近似 tStreak（R9 提取阈值 0.95 + σ=0.028 屏宽水平高斯）套 v4 闪电块：

| 视点 | uLightning | meanY | meanΔ/255 | topΔ/255 | bottomΔ/255 | maxΔ/255 | clip_any% |
|---|---|---|---|---|---|---|---|
| bolt | 0 | 65.43 | 0 | 0 | 0 | 0 | 0.495 |
| | 0.5 | 70.13 | +4.58 | +5.52 | +3.60 | +24.3 | 0.456 |
| | **1.0** | **74.56** | **+8.88** | **+10.68** | **+7.01** | **+39.0** | **0.455** |
| start | 1.0 | 68.35 | +9.66 | +11.84 | +7.54 | +42.0 | 0.503（R9 0.534） |
| hub | 1.0 | 52.21 | +10.74 | +13.07 | +8.32 | +50.2 | 0.151（R9 0.182） |

- 眩光在顶带/底带都可见（photo 机位也看到上半屏提亮；追尾机位底带也有 +7…+8），`clip_any` 不升反降、无白屏；
  解析分量在中心 ≈0.04 linear（+20–25 级）、顶带 ≈0.02、角落 ≈0.005；streak 分量 clamp 2.5×0.22 防爆。
- m3 给出 `--shot=bolt` 峰值 `env.flash≈0.779`（pulse 0.797）→ 预期 meanΔ≈+7、topΔ≈+8。

---

## 4. 集成说明（给协调者 / m14 / m15 / m16 / m13）

1. **整文件替换**：`cp .ultramath/smy30sq63/m7/out/post.js src/fx/post.js`。
2. **main.js 一行（闪电眩光输入）**：在 `fu.uFlash.value = launch.flash;` 同一段（2598–2625 附近，`thunder.update()` 已在
   2398 行写过本帧 `env.flash`）加：
   ```js
   fu.uLightning.value = env.flash || 0;
   ```
   不加也不会报错（`uLightning=0` 分支全跳过 = R9 行为），但闪电眩光不会出现。**不要**复用 `uFlash`：它仍是 launch 暖偏置。
3. **arch 行数**：`src/fx/post.js` 714 → **869 行**；集成后跑 `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md`
   （m7 不能改 docs/）。`node tools/qa/check-js.mjs` 沙箱副本已 PASS（`audits/check_js_post.json`）。
4. **无需改 main.js 其它地方**：`uNight/uStorm/uTime/uSunUV…` 等旧写入不变；新权重/`uLightning` 若被外部写 NaN/负值，
   `syncCyber` 自动治愈（权重 NaN→1、负→0；`uLightning` NaN/负→0，>1.5 由 shader clamp）。
5. **dev API / m13**：`post().final.uniforms` 新增可读键 `uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW`；
   `__RSB` 无需改。`--shot=bolt` 时可在 eval 里读 `post().final.uniforms.uLightning.value` 验证 >0。
6. **m16 qa10 断言骨架建议**：夜视点 `uWarmAmt===1`、昼 `===0`、storm `≈0.434`；41 个 uniform 键；`uLightning` 随
   `thunder.trigger(1)` 峰值 ≈0.78；R9 旧键与 7 pass 不变。
7. **m14 真机调参**：可用 `post().final.uniforms.uWarmW/.uToneW/.uToeW/.uLightW/.uLightning` 直接 eval 注入（新权重
   sync 只治愈 NaN/负，正常值逐帧保留，同 R9 的 uAnaW/uStarW/uRainLensW 语义）；敏感度见 §3.3。
8. **其它模块**：不依赖 m2/m3/m5/m6/m8/m9/m10/m11 的新导出；m3 只通过 `env.flash`（经上面第 2 步一行）进入 post。

---

## 5. 遗留 / 风险

- **真机未验**：m7 按铁律 4 禁 Chrome；B/R 1.99 / median 50.20 / dark 0.01 是 CPU 线性 ACES 模型预测（基于 R9 真机预览），
  仅覆盖 cyber grade；需 m14 真机复验（预计 m1 默认夜色温/雾改色 + m7 合计 B/R 1.7–1.9，若过暖按 §3.3 trim `uWarmW/uToneW`）。
- **site_n / site_w median 仍高**：模型里 site_n 68→67.9、site_w 61.1→60.6（m7 不负责主曝光/天穹）；需 m6 光穹压低 + m1 雾
  + main.js/m14 曝光乘子收口到 ≤50。m7 默认不增加 median 负担（六视点 50.43→50.20），仅 hub +1.4 / storm +1.0。
- **site_n B/R 2.74（模型）**：m7 已把它从 3.41 降 20%，但单靠 post 未到 2.1；依赖 m1 默认夜雾/天色改色（m1 d8 f8 预计合计 1.7–1.9）。
- **storm 色偏**：v4 在暴风里把 B/R 1.09→0.90、magenta 26.6→22.0%（白平衡 storm ×0.434 已阻尼，但 split 收口仍作用）。
  m1 的 `stormLift` 只提亮不改色；若真机暴风尘墙偏橙/品红不足，m14 可 `uWarmW 0.7–0.8` 或 `uToneW 1.05`（仅暴风视点权衡）。
- **闪电眩光依赖 main.js 一行**：未接 `uLightning` 时无眩光（不影响旧契约）；m3 的 `env.flash` 必须在其 `update()` 之后、
  post uniforms 写入处赋给 `fu.uLightning.value`。m3 的 flash 峰值 ≈0.78（非 1.0），模拟对应 meanΔ≈+7 / topΔ≈+8。
- **雨珠层视觉强度**：仍沿用 R9 的 mix 0.80 / glint 0.085（未加新旋钮）；若真机觉得雨珠过淡，m14 可 `uRainLensW 1.2–1.4`，
  本次未改默认以免影响 R9 基线。
- **模型局限**：ACES 反演对已 clip 像素（clip_any ~0.4%）按 1.0 截断处理，对这类像素的预测略保守；不含 FXAA 后锐度变化；
  rain/lightning 的模拟分别独立，未叠加到同一帧（时序不同）。
- **ARCHITECTURE.md 行数**：需集成者跑 `--arch-write`（见 §4.3）。

**STATUS: READY**
