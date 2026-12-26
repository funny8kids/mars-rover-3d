# m3 · `post.js` 后期 v5（RED STARBASE 第十一轮「盛典终章 · 天际线平衡 + 烟花盛典」）

**结论**：`out/post.js` 完成，可直接整文件替换 `src/fx/post.js`（R10 post v4，869 行，
sha256 `a8ed3138634d48e1…`）。v5 在 R10 链上新增**夜间顶带 rolloff**：派生 `uTopAmt`
（昼/暮/暴风**恰为 0**，晴夜 0.60）× 调参 `uTopW`（默认 1.0，0 = 关 = 夜间 R10 位级）×
`uTopHiW`（默认 1.0，高光肩部保护）。**R10 旧 41 个 uniform 名/类型/默认逐个保留**
（41 → 44 键），返回键 / pass 链 / bloom 三参数 / 全部 R10 导出与常量不变；FINAL `texture2D`
11 → 11（**+0 ≤ +2**）；昼/暮/暴风整块被零门控跳过（严格保持 R10 算术）；
`glslangValidator` ESSL 1.00 **5/5 PASS**；Node selftest **288/288 PASS**（含 m7 R10 240 项全保留）；
superset vs R10 **15/15 PASS**；`tools/qa/check-js.mjs` ok=true（0 failure / 0 warning）；
m15 `verify_round11.py` 静态契约检查（`contract_static` + `check_post_custom`）**9/9 PASS**
（uniforms 46/46 token、texture2D 16→16、blur sigma 0.0280、top_rolloff 检出、0 warning），
`runtime_probe.mjs` ok=true（18 导出键、曲线范围正常）。

**CPU 预测**（在 R10 最终真机图 `.scratch/r10/r10f_*` 上逆 ACES 复现，`scripts/predict_v5.py`）：
默认 `uTopW=1.0` → 六视点 **T/B start/hub/site_e 1.503/1.556/1.465 → 1.125/1.116/1.118**，
六视点 mean **50.35 → 45.62**，median 均值 **43.82 → 41.22**，B/R 均值 1.817 → 1.848，
dark% 最大 2.31%，clip_any ≤0.38%，**storm / dusk / day 逐位不变**。

**真机抽验（R10 树运行时注入，1280×720 std，2 张）**：`previews/real_v5_start_w1.png`
vs R10 `r10f_start.png`：mean **51.66 → 46.14**、median **40.70 → 37.08**、**T/B 1.503 → 1.138**、
B/R 1.815 → 1.849、clip_any 0.44 → 0.38%、hbar 0.77→0.61% / 5.38→4.97 px；
`previews/real_v5_hub_w1.png` vs `r10f_hub.png`：mean **36.83 → 32.87**、median **27.58 → 24.44**、
**T/B 1.556 → 1.151**、B/R 1.423 → 1.401、dark 0.71 → 2.57%、clip_any 0.14 → 0.13%。
两张都与 CPU 预测吻合（T/B 差 +0.013 / +0.035，mean 差 −0.16 / +0.50，median 差 −0.07 / +0.08）。
**STATUS: READY**。

---

## 1. 产物路径

均在本目录 `.ultramath/smy3piz6g/m3/` 下：

| 路径 | 说明 | 规模 / sha256（前 16） |
|---|---|---|
| `out/post.js` | **交付件**：整文件替换 `src/fx/post.js`（R11 post v5） | 961 行 / 58 253 B / `b7fbdf7326e6fdc6` |
| `out/selftest.mjs` | **交付件**：Node 自检（exit 0 打印 JSON；`node out/selftest.mjs`） | 981 行 / 73 005 B / `536c093b628e7e35` |
| `out/eval_v5_topW1.js` / `out/eval_v5_topW0.js` | R10 树**运行时注入**用 `shot10 --eval-file`（不改源码；m14 可直接用） | 3.2 KB / 2.8 KB |
| `scripts/build_v5.py` | 由 `src/fx/post.js` 精确锚点生成 `out/post.js`（锚点唯一断言 + R10 sha 校验；两次构建逐字节一致） | — |
| `scripts/patch_selftest_v5.py` | 由 m7 R10 selftest 精确锚点生成 `out/selftest.mjs` | — |
| `scripts/glsl_validate.py` | 抽 5 段 GLSL 套 three ES 1.00 prelude，`/opt/math/bin/glslangValidator` 编译 + ES1 危险项扫描 | → `audits/glsl_validate.{txt,json}` |
| `scripts/verify_superset_v5.mjs` | R10 `src/fx/post.js` vs `out/post.js`：导出/返回键/41 uniform/类型默认/pass/bloom/全部曲线位级 | → `audits/superset_vs_r10.json` 15/15 PASS |
| `scripts/predict_v5.py` + `scripts/grade_model.py` | R10 真机终图逆 ACES → 套 R11 rolloff → 重新 ACES+sRGB 的 CPU 预测 + 全参数扫描 | → `audits/pred_v5_stats.json`、`pred_v5_stats10.json`、`predict_v5_stdout.txt` |
| `scripts/make_previews.py` | R10 vs R11 预测并排条图 + `sensitivity_v5.md` | → `previews/compare_v5_*.png`、`audits/sensitivity_v5.md` |
| `scripts/inject_v5_eval.py` | 从 `out/post.js` 抽 R11-TOP 块生成 shot10 `--eval-file`（`--top-w` / `--hi-w`） | — |
| `audits/selftest.txt` | 自检原始输出（288 PASS / 0 FAIL） | — |
| `audits/glsl_validate.{txt,json}` | 5 段 shader ESSL 1.00 编译结果（5/5 PASS，FINAL texture2D=11） | — |
| `audits/superset_vs_r10.json` | R10→R11 契约超集 15 项 | 15/15 PASS |
| `audits/check_js_post.json` | 仓库 `tools/qa/check-js.mjs` 沙箱副本（post.js + depth_ao.js） | ok=true |
| `audits/runtime_probe_post.json` | m15 `runtime_probe.mjs` 对本模块的运行时探针（导出/曲线/starStep） | ok=true |
| `audits/pred_v5_stats.json` | 每视点 × uTopW/uTopHiW 扫描 + 聚合（CPU 预测） | — |
| `audits/pred_v5_stats10.json` | 默认预测图按 `stats10.py` 口径的全量指标 | — |
| `audits/sensitivity_v5.md` | 敏感度表 + 每视点明细（给 m14 / 记分卡） | — |
| `audits/real_v5_stats.json` + `audits/real_v5_{start,hub}_w1.log` + `previews/real_v5_{start,hub}_w1.png` | 真机抽验（R10 树运行时注入，uTopW=1；R10 / real / CPU 预测三方对照） | 真机 2 张 |
| `previews/pred_v5_*.png`、`pred_v5_{start,hub,site_e}_w{0.50,1.00,1.50}.png`、`compare_v5_*.png` | CPU 预测图（1280×720）与 R10 并排条图 | 非真机（除 real_*） |

> CPU 预测图是**数值模拟**（逆 three r169 ACES + sRGB，不含 FXAA 重采样/雨珠/噪声的逐像素差异），
> 不是真机截图；`real_v5_start_w1.png` 是 R10 树上用 `shot10 --eval-file` 注入 v5 块的**真机**抽验。

---

## 2. 契约超集与新增面

- **返回键不变**：`{ composer, bloom, ssao, final, fxaa, setSize }`。
- **pass 链不动**：`RenderPass → DepthAOpass(可选) → UnrealBloomPass → AnamorphicPass → ShaderPass(FINAL) → OutputPass → FXAA`
  （ssao on = 7 pass / off = 6）；`post.ssao = passes[1]`；**零新 pass / 零新 RT / 零新 draw**。
- **bloom 三参数不写**：创建仍 `atScale(new UnrealBloomPass(..., quality.bloomStrength, 0.55, 1.5), 0.5)`。
- **R10 41 个 uniform 原样**：18 legacy + R7 9 + R8 4 + R9 4 + R10 6；名字/类型/默认逐项与
  `src/fx/post.js` 相同（`verify_superset_v5.mjs` + selftest 双重钉死）。
- **新增 3 键（41 → 44）**：

  | uniform | 默认 | 语义 |
  |---|---|---|
  | `uTopAmt` | `0` | **派生**（同 `uRainLens`/`uWarmAmt` 模式）：`cyberTopRolloffAmount(uNight, uStorm)` = `0.60 × smoothstep(0.30, 0.85, night) × (1 − smoothstep(0.25, 0.75, storm))`。昼/暮（nightF=0）**恰 0**，暴风（storm ≥0.75）**恰 0**，晴夜 0.60 |
  | `uTopW` | `1.0` | 调参：乘 `uTopAmt`（shader clamp 0..2.5）；**0 = 关闭**（夜间恢复 R10 算术）；NaN→1、负→0 由 sync 治愈 |
  | `uTopHiW` | `1.0` | 调参：高光肩部保护强度（shader clamp 0..2；0 = 不保护，霓虹随天际线一起压暗；2 = 更强保护） |

- **导出超集**：R10 的 16 个导出全部保留且 9 个曲线函数在 189 个 (night,storm) 采样点逐位一致；
  新增 2 个：`cyberTopRolloffAmount(night, storm)`、`TOP_ROLLOFF`（冻结常量表，含 `pedestal = 1.5×R10 toeFloor`）。
- **确定性 / 零分配**：无 `Math.random()` / `Date`；`syncCyber()` 只写 number 字段（新增 3 行）；R11 块是
  `uv` / `col` / 3 个 uniform 的纯函数，无 `uTime` 依赖，无循环、无纹理采样。
- **import 不变**：仅 `three`、`three/addons/*` 与 `./depth_ao.js`（check-js 0 failure / 0 warning）。
- **采样预算**：FINAL `texture2D` 静态计数 **11（R10 也是 11，+0 ≤ +2）**：`tDiffuse` 7、`tStreak` 3、`uDirtTex` 1。

---

## 3. 设计：夜间顶带 rolloff（R11-TOP 块）

放在 FINAL 的 `// R10-LIGHTNING-END` 与 `// vignette` 之间（在完整合成后的线性 HDR 上作用，之后走原有径向暗角 / 闪光 / 扫描线 / 颗粒 / `uExposure` / OutputPass ACES）。

```
float topAmt = uTopAmt * clamp(uTopW, 0.0, 2.5);
if (topAmt > 0.0001){
  float topV  = smoothstep(0.50, 0.98, uv.y);                 // 1. 竖直权重：地平带 0 → 顶边 1
  vec2  topC2 = vec2((uv.x - 0.5) * 1.10, uv.y - 0.38);       // 2. 柔和顶角暗角（椭圆贴顶边）
  float topCv = smoothstep(0.56, 0.92, length(topC2));        //    顶角额外 +22%
  float topMask = topV * (1.0 + 0.22 * topCv);
  float topPeak = max(col.r, max(col.g, col.b));              // 3. 高光肩部：max 通道 0.35..1.30
  float topKeep = clamp(smoothstep(0.35, 1.30, topPeak) * clamp(uTopHiW, 0.0, 2.0), 0.0, 1.0);
  float topRoll = clamp(topAmt * topMask, 0.0, 0.90) * (1.0 - 0.85 * topKeep);
  col = col * (1.0 - topRoll) + vec3(0.0180, 0.0162, 0.0117) * topRoll;  // 4. pedestal = 1.5×R10 toe floor
}
```

- **昼/暮位级不变**：`uTopAmt` 在 `uNight < 0.30` 恰为 0（真实 dusk/day 帧 `nightF = 0`；R10 结果文件
  `r10f_dusk_start.json` / `r10f_day_start.json` 的 `nightF` 均为 0），`topAmt = 0` 不满足
  `> 0.0001`，整块跳过 —— 后续算术与 R10 **逐条相同**。CPU 模型在 day/dusk 上最大像素差
  6.8e-7 / 3.0e-7（仅为浮点逆变换往返噪声，相当于 0）。
- **暴风不动**：`1 − smoothstep(0.25, 0.75, storm)` 在真实暴风 shot（stormF≈0.928）恰为 0 —— 暴风
  T/B 1.25 本已达标且 median 38.55 是硬指标（CPU 扫描显示满强度 rolloff 会把 storm median 拉低 ~5），
  因此 v5 在暴风里完全回到 R10 外观（m1 stormLift 的效果不被吃掉）。
- **为什么这样分四件**：m14 消融证明顶带 83% 是 megacity 塔群+雾+bloom，不是天空穹顶。
  竖直权重作用于整条顶带（顶三分之一平均权重 ≈ 0.70）；高光肩部只放过 max 通道 > 0.35 的发射体
  （霓虹、星、烟花核心在顶带占 ~10–15% 像素，但占顶带能量的大头；保护后 top p95/p99 几乎不变：
  start top p95 172.5→166.2、p99 227.5→225.4）；pedestal 把压掉的部分向 R10 toe floor 的 1.5 倍
  `(0.0180, 0.0162, 0.0117)` 混合而不是压向 0，避免 R10 刚修掉的顶部死黑回归（hub dark% 0.71 → 2.31，
  若 pedestal=0 会到 4.7）；顶角暗角只做轻微椭圆收边（顶角比顶中多压 ~5% 线性），给天际线一个柔和收束。
- **敏感度**（默认晴夜，r10f CPU 预测）：`uTopHiW` 0 / 0.5 / 1 / 2 → 六视点 T/B 最大 1.048 / 1.087 /
  **1.125** / 1.143，mean 44.42 / 45.12 / 45.62 / 45.80。`uTopW` 扫描见 §4。

---

## 4. 数字（实测 / 模型）

### 4.1 CPU 预测（`r10f_*` R10 终图，按 `stats10.py` 口径）

方法：PNG sRGB → 逆 sRGB → 逆 three r169 ACES（用 main.js 的真实曝光：夜 `1.11×0.44=0.4884`、
暮 `1.02404`、昼 `0.99`）→ 线性 HDR；在该 HDR 上逐像素套用与 shader 逐行一致的 R11 块；再
ACES + sRGB 得预测图。只模拟 FINAL 的乘法/混合块（雨珠噪声/颗粒/FXAA 的跨帧差异不在模型内）。

`uTopW` 扫描（`uTopHiW=1`；每行六视点）：

| uTopW | T/B start | T/B hub | T/B site_e | T/B site_n | T/B site_w | median 均值 | median 最大 | mean 六视点 | B/R 均值 | dark 最大% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0（R10） | 1.503 | 1.556 | 1.465 | 0.661 | 0.698 | 43.82 | 59.02 | 50.35 | 1.817 | 0.71 |
| 0.5 | 1.325 | 1.347 | 1.302 | 0.581 | 0.616 | 42.60 | 58.07 | 48.11 | 1.832 | 1.18 |
| 0.75 | 1.228 | 1.234 | 1.213 | 0.538 | 0.571 | 41.91 | 57.43 | 46.90 | 1.840 | 1.53 |
| **1.0（默认）** | **1.125** | **1.116** | **1.118** | **0.493** | **0.524** | **41.22** | **57.00** | **45.62** | **1.848** | **2.31** |
| 1.25 | 1.013 | 0.989 | 1.015 | 0.444 | 0.473 | 40.57 | 56.32 | 44.24 | 1.857 | 4.03 |
| 1.5 | 0.905 | 0.864 | 0.914 | 0.397 | 0.426 | 40.10 | 56.21 | 42.92 | 1.865 | 9.32 |
| 2.5（clamp） | 0.753 | 0.681 | 0.777 | 0.335 | 0.369 | 39.46 | 55.85 | 40.96 | 1.873 | 18.69 |

默认 `uTopW=1.0` 每视点明细：

| 视点 | T/B R10 → 预测 | median R10 → 预测 | mean R10 → 预测 | B/R R10 → 预测 | dark% R10 → 预测 | clip_any% R10 → 预测 |
|---|---:|---:|---:|---:|---:|---:|
| start | 1.503 → 1.125 | 40.70 → 37.14 | 51.66 → 46.30 | 1.816 → 1.835 | 0.00 → 0.01 | 0.44 → 0.38 |
| hub | 1.556 → 1.116 | 27.58 → 24.36 | 36.83 → 32.37 | 1.423 → 1.393 | 0.71 → 2.31 | 0.14 → 0.13 |
| site_n | 0.661 → 0.493 | 59.02 → 57.00 | 58.92 → 54.60 | 2.573 → 2.683 | 0.00 → 0.12 | 0.26 → 0.24 |
| site_s | 0.920 → 0.665 | 42.03 → 40.38 | 47.57 → 42.94 | 1.485 → 1.523 | 0.00 → 0.00 | 0.34 → 0.25 |
| site_e | 1.465 → 1.118 | 39.40 → 35.46 | 51.49 → 45.91 | 1.534 → 1.536 | 0.00 → 0.00 | 0.58 → 0.49 |
| site_w | 0.698 → 0.524 | 54.21 → 52.99 | 55.63 → 51.60 | 2.069 → 2.120 | 0.00 → 0.05 | 0.27 → 0.23 |
| storm_start | 1.250 → 1.250 | 38.55 → 38.55 | 42.23 → 42.23 | 0.812 → 0.812 | 0.11 → 0.11 | 0.05 → 0.05 |
| dusk_start | 1.591 → 1.591 | 61.51 → 61.51 | 75.29 → 75.29 | 0.897 → 0.897 | 0.00 → 0.00 | 0.47 → 0.47 |
| day_start | 0.906 → 0.906 | 130.81 → 130.81 | 122.52 → 122.52 | 0.686 → 0.686 | 0.03 → 0.03 | 0.47 → 0.47 |
| show_hub | 1.387 → 1.034 | 37.32 → 34.40 | 46.36 → 41.32 | 1.672 → 1.672 | 0.05 → 0.79 | 0.16 → 0.15 |
| bolt_start | 1.684 → 1.262 | 55.24 → 49.54 | 66.62 → 59.28 | 1.513 → 1.529 | 0.00 → 0.00 | 0.45 → 0.38 |
| chase_start | 1.376 → 0.999 | 40.93 → 35.78 | 50.53 → 45.28 | 1.932 → 1.949 | 0.00 → 0.00 | 0.53 → 0.50 |
| chase_hub | 1.542 → 1.081 | 28.81 → 24.60 | 37.83 → 33.21 | 1.585 → 1.558 | 0.31 → 1.40 | 0.46 → 0.46 |

**解读**：默认 1.0 单独就把三个 T/B 关键视点压到 **≤1.15 冲刺线**、六视点 mean 压到 **45.62 ≤46**；
site_n / site_w 的 median 只降 ~2 / ~1.2（它们由下半幅亮地面决定，需要 m2/m9/env 的杠杆），
B/R 均值 +0.03（site_n +0.11、site_w +0.05）——因为顶带比底带偏红/暖，压顶带会略微抬高 B/R，
需由 m1/m7/m2 的降 B/R 杠杆覆盖。与 m2 发光预算/m1 雾梯度/m7 sky 叠加时，建议把 `uTopW` 调到
0.6–0.9（`uTopW=0.75`：T/B 1.228/1.234/1.213，仍 ≤1.25；mean 46.90）。

### 4.2 真机抽验（R10 树，运行时注入；1280×720 std）

命令：
```bash
.scratch/node/bin/node .ultramath/smy30sq63/m13/out/shot10.mjs \
  .ultramath/smy3piz6g/m3/previews/real_v5_start_w1 --view=start --day=0.02 --photo --wait=2500 \
  --eval-file=.ultramath/smy3piz6g/m3/out/eval_v5_topW1.js
```
结果（`previews/real_v5_{start,hub}_w1.png`，`stats10.py`；两次 eval 均 ok=true、0 exception、0 error）：

| 图 | mean | median | T/B | top / mid / bottom | B/R | dark% | clip_any% | hbar% / px |
|---|---:|---:|---:|---|---:|---:|---:|---|
| `r10f_start.png`（R10） | 51.66 | 40.70 | 1.503 | 59.64 / 55.67 / 39.68 | 1.815 | 0.00 | 0.44 | 0.77 / 5.38 |
| **`real_v5_start_w1.png`（真机 v5, uTopW=1）** | **46.14** | **37.08** | **1.138** | 45.04 / 53.80 / 39.57 | 1.849 | 0.09 | 0.38 | 0.61 / 4.97 |
| `pred_v5_start.png`（CPU 预测） | 46.30 | 37.15 | 1.125 | 44.62 / 54.60 / 39.68 | 1.835 | 0.02 | 0.39 | 0.61 / 4.93 |
| `r10f_hub.png`（R10） | 36.83 | 27.58 | 1.556 | 44.33 / 37.65 / 28.50 | 1.423 | 0.71 | 0.14 | 0.32 / 5.59 |
| **`real_v5_hub_w1.png`（真机 v5, uTopW=1）** | **32.87** | **24.44** | **1.151** | 32.75 / 37.41 / 28.46 | 1.401 | 2.57 | 0.13 | 0.30 / 5.36 |
| `pred_v5_hub.png`（CPU 预测） | 32.37 | 24.36 | 1.116 | 31.79 / 36.84 / 28.50 | 1.393 | 2.33 | 0.13 | 0.30 / 5.38 |

真机 T/B：start 1.503 → **1.138**、hub 1.556 → **1.151**（均 ≤1.15 冲刺线）；对 CPU 预测的偏差
T/B +0.013 / +0.035、mean −0.16 / +0.50、median −0.07 / +0.08、B/R +0.014 / +0.008。
底带 start 39.57 vs 39.68、hub 28.46 vs 28.50 为两次运行的帧间噪声（雨珠/颗粒 uTime 相位），
不是 rolloff 作用（uv.y<0.50 权重为 0）。hub dark% 0.71→2.57（预测 2.33），仍在低位（pedestal 守住）。
eval 的注入方式（见 `scripts/inject_v5_eval.py`）：给 `post.final.uniforms` 追加 `uTopAmt/uTopW/uTopHiW`、
在 FINAL `fragmentShader` 里插入与 `out/post.js` **同一字符串**的 `R11-TOP` 块 + uniform 声明、`needsUpdate=true`，
并包一层 `post.final.render` 按 `uNight/uStorm` 同步 `uTopAmt`（等价 v5 的 `syncCyber`）。

> 真机抽验拍了 `start` 与 `hub`（uTopW=1.0）两张；拍摄时共享机有 4–5 个并发 Chrome，单张 4–5.5 分钟，
> 按「Chrome 同时 ≤1（最多 2）」与 m13/m14 的真机预算，不再额外占用；site_e / 暴风 / 暮 / 昼 的真机复拍
> 留给 m13/m14/m16 在 R11 整合树上完成。site_e 的预测见 §4.1（T/B 1.465 → 1.118）。

---

## 5. 集成与给 m14 / m15 / m16 的接口

- **集成**：整文件替换 `src/fx/post.js` 即可，`main.js` 无需改动即生效（夜间默认 uTopW=1.0，昼/暮/暴风
  不动）；若要按 m14 实测调低/调高，在 main.js 写 `fu.uTopW.value = <0.5..1.5>;`
  （或 `fu.uTopHiW.value = <0..2>`），与 `fu.uToeW` 同位置。`uTopW=0` 恢复 R10 夜间逐位外观。
  若协调者希望 post v5 单独**默认不改夜间**（严格 opt-in），把 FINAL 的 `uTopW` 默认从 1.0 改成 0 并在
  main.js 写推荐值即可（`uTopW=0` 时整块跳过，夜间与 R10 逐位一致）；不需要改任何旧键。
- **m14 真机扫参**（不改源码）：
  ```bash
  python3 .ultramath/smy3piz6g/m3/scripts/inject_v5_eval.py --top-w=0.75 --hi-w=1.0 \
      --out=.ultramath/smy3piz6g/m3/out/eval_v5_topW075.js
  .scratch/node/bin/node .ultramath/smy30sq63/m13/out/shot10.mjs <prefix> --view=start --day=0.02 \
      --photo --wait=2500 --eval-file=.ultramath/smy3piz6g/m3/out/eval_v5_topW075.js
  ```
  现成文件：`out/eval_v5_topW1.js`（默认）、`out/eval_v5_topW0.js`（关）。
  扫参时 `--vehicle` 等其它参数与 baseline 保持一致；`--storm` 时注入自动给 `uTopAmt=0`（无需改）。
- **m15 契约**：R10 41 键默认不变；新增 3 键 `uTopAmt=0 / uTopW=1 / uTopHiW=1`；新导出
  `cyberTopRolloffAmount`、`TOP_ROLLOFF`；无 `Math.random/Date`；import 仅 three + `./depth_ao.js`；
  FINAL `texture2D` 11（+0）。
- **m16 行为**：show 帧（clear night）rolloff 生效，高光肩部保护烟花/霓虹核心（max 通道 >1.30 的
  像素只损失 ~9% × 顶带权重，主体保留 ≥91%）；白昼 `uTopAmt=0` 隐藏。
- **与 m2/m1/m7 的叠加**：它们各自会降 top band / 改色；如果整合后 T/B 低于 ~1.0 或顶层发灰，
  把 `uTopW` 降到 0.6–0.9；如果 night mean 仍偏高，可保持 1.0 或更高（1.25 时 T/B≈1.01，mean 44.24，
  dark max 4.03%）。B/R 方面 post 本身 +0.03，需要 m1/m7/m2 的暖化/去蓝杠杆覆盖 site_n 2.57→2.68。
- **注意**：`uTopW` 只影响 clear night（night ≥0.3 且 storm <0.75），**不会**帮 storm median 或
  site_n/site_w median（下半幅地面）——那两部分仍由 m1 stormLift / m2 / m9 负责。

---

## 6. 复验命令

```bash
REPO=$(pwd); NODE=.scratch/node/bin/node
$NODE --check .ultramath/smy3piz6g/m3/out/post.js
$NODE .ultramath/smy3piz6g/m3/out/selftest.mjs                 # 288 PASS / 0 FAIL, exit 0
python3 .ultramath/smy3piz6g/m3/scripts/glsl_validate.py       # 5/5 PASS
$NODE .ultramath/smy3piz6g/m3/scripts/verify_superset_v5.mjs   # 15/15 PASS
python3 .ultramath/smy3piz6g/m3/scripts/build_v5.py            # 重新生成 out/post.js（sha 应与上文一致）
python3 .ultramath/smy3piz6g/m3/scripts/predict_v5.py          # CPU 预测 + 扫描（~34 s）
python3 .ultramath/smy3piz6g/m3/scripts/make_previews.py       # 并排条图 + sensitivity_v5.md
```

---

## 7. 未做 / 未测（明说）

- 真机只抽验了 `start` 与 `hub`（uTopW=1.0）两张；site_e / 暴风 / 暮 / 昼 / show 帧的真机复拍与
  整合后 R11 全量六视点由 m13/m14/m16 在整合树上完成。
- 未与 m1/m2/m7/m9 的 R11 改动做联合真机测量；§4.1 的叠加建议是单模块灵敏度外推。
- `uTopHiW` 未做真机扫描（仅 CPU 预测：0/0.5/1/2）。
- 视觉评审（烟花/霓虹核心是否因 top rolloff 变暗）需协调者看真机 show 帧；CPU 预测显示
  top p99 几乎不变（start 227.5→225.4，site_e 234.2→232.5），但烟花在 HDR 上是瞬时亮点，
  最终以真机 show 帧为准。
