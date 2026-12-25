# m11 · `post.js` 后期 v2（RED STARBASE 第八轮「天穹围城 / Skyline Siege」）

**结论**：`out/post.js` 完成，可直接整文件替换 `src/fx/post.js`（无需改 main.js / director.js 任何调用点）。
在 R7「霓虹余晖」链路（现 `src/fx/post.js`，503 行，sha256 `5fd273ae12d6…`）的基础上做**夜驱动增强、白天克制**：
① anamorphic 夜间 0.60→**0.80**、提取阈值 0.8→**0.55**；② **十字星芒**：对 >2.2 线性极亮核叠加短竖直光刺，FINAL 内**恰好 2 次额外全屏采样**（零新 pass / 零新 RT / 零新 draw）；③ 青-品红分离夜加强、暗部青蓝更深（cool 0.82/1.01/1.20→**0.73/1.015/1.33**，暗部靛蓝底更深更蓝）；④ 夜间径向色散上限 0.002→**0.0026**；⑤ 扫描线最坏 0.0120 线性 **≤0.015**；⑥ 见 §8 main.js 夜间 bloom 乘子建议（`(1−nightF·0.40)` 与 threshold 0.42→0.45）。
返回键 / 全部既有 uniform 名 / bloom 三参数原样保留；pass 数仍 7（ssao on）/ 6（ssao off）。
自检：`node --check` PASS、Node 自检 **146/146 PASS**（R7 109 项基线逐项保留并按 R8 规格更新期望值 + 37 项 R8 新增）、GLSL ES1.00 编译 **5/5 PASS**、沙箱 `check-js` PASS、numpy R7-vs-R8 数值模拟 **19/19 PASS**、两次 `run_all.sh` 全部产物 sha256 逐字节一致。**STATUS: READY**。

---

## 1. 产物路径

均在本目录 `.ultramath/smy2ic203/m11/` 下：

| 路径 | 说明 | 规模 / sha256（前 12 位） |
|---|---|---|
| `out/post.js` | **交付件**：整文件替换 `src/fx/post.js`（R8 post v2） | 578 行 / 32 261 B / `f825faa5dc8e` |
| `out/selftest.mjs` | 与 `scripts/selftest.mjs` 同一文件（m15 member 模式 `../m11/out/selftest.mjs` 可直接跑，cwd 无关） | 398 行 / 30 114 B / `acca73330f1a` |
| `scripts/selftest.mjs` | Node 自检：stub `document`/renderer，真构造 `createPost`，走真 `Pass.render` 钩子跑 2×120 帧 + 尺寸 / 合同 / 确定性断言 | 同上 |
| `scripts/glsl_validate.py` | 从 `out/post.js` 抽 5 段 GLSL，套 three 的 ES1.00 prelude，用 `/opt/math/bin/glslangValidator` 编译 | 124 行 / `104e07e94448` |
| `scripts/cyber_sim.py` | numpy 逐式移植 R7 链与 R8 链（含 bloom 近似前端），合成帧对比 + 星芒单元测试 + 预览 PNG | 490 行 / `e3f85431b2fa` |
| `scripts/curves_table.mjs` | 从 `out/post.js` 导出曲线打印全表与 R7→R8 对照 → `audits/curves_table.md` | 68 行 / `4bcf8cadca3e` |
| `scripts/run_all.sh` | 一键重跑以上全部检查 + 确定性哈希（`bash .ultramath/smy2ic203/m11/scripts/run_all.sh`） | 68 行 / `8a2c75c046b3` |
| `audits/selftest.txt`、`selftest_out_copy.txt` | 自检原始输出（146 PASS / 0 FAIL） | `2a2b52896520` |
| `audits/glsl_validate.{txt,json}` | 5 段着色器编译结果 | `911bed2f07e1` |
| `audits/curves_table.md` | 7 条曲线全扫 + R7→R8 对照表 | `930dae1ae41a` |
| `audits/cyber_sim.json`、`cyber_sim_stdout.txt` | 数值模拟 + 19 项断言 | `d9f8b981cb2b` |
| `audits/check_js_post.json` | 仓库自带 `tools/qa/check-js.mjs` 沙箱副本（post.js + depth_ao.js）检查 | `cb5b342fa6ae` |
| `audits/node_check.txt` | `node --check` 输出 | — |
| `scripts/run_all_{1,2}.log` | 两次完整重跑日志（哈希逐字节一致） | — |
| `previews/r8_night_r7.png` / `r8_night_v2.png` / `r8_night_compare.png` | 合成夜景：R7 链 vs R8 链（左 R7 / 右 R8，960×540） | — |
| `previews/r8_day_r7.png` / `r8_day_v2.png` / `r8_day_compare.png` | 合成日景：R7 链 vs R8 链（应几乎无差） | — |
| `previews/r8_cross_zoom.png` | 青色霓虹牌十字星芒 3× 放大（左 R7 / 右 R8） | — |
| `previews/r8_star_night.png`、`r8_streak_night.png` | 星芒层 / 光条层单独可视化（线性→ACES→sRGB） | — |

> 预览是 **numpy 合成示意图**（VM 无 Chromium/WebGL），不是真机截图；见 §6/§10。

重跑：
```bash
bash .ultramath/smy2ic203/m11/scripts/run_all.sh
# 或单步：
REPO=$(pwd); NODE=.scratch/node/bin/node
$NODE --check .ultramath/smy2ic203/m11/out/post.js
$NODE .ultramath/smy2ic203/m11/scripts/selftest.mjs
python3 .ultramath/smy2ic203/m11/scripts/glsl_validate.py
$NODE .ultramath/smy2ic203/m11/scripts/curves_table.mjs
PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m11/scripts/cyber_sim.py
```

---

## 2. 契约保持与改动清单

- **返回键不变**：`{ composer, bloom, ssao, final, fxaa, setSize }`（自检钉死）；`setSize()` 逻辑原样（`setPixelRatio → setSize → depthTexture 重发 → uRes=物理像素`）。
- **既有 uniform 全部保留**（名字/类型/旧语义不变）：`tDiffuse uTime uSunUV uGodRay uCA uGrain uVignette uDirt uDirtTex uFlash uFlashCol uHeat uHotspot uStorm uGrade uNight uRes uExposure`（18 键）——main.js 2534–2578 与 director.js 188–193 每帧所写全部命中；`uCA` 仍恒 0，夜间色散走独立通道。
- **bloom 三参数不动**：构造仍 `atScale(new UnrealBloomPass(new THREE.Vector2(w, h), quality.bloomStrength, 0.55, 1.5), 0.5)`，`strength/threshold/radius` 从不在本文件被写。
- **pass 结构不动**：`RenderPass → DepthAOpass(可选) → UnrealBloomPass → AnamorphicPass → ShaderPass(FINAL) → OutputPass → FXAA`，ssao on = 7、ssao off = 6；`passes[0]` 仍是 RenderPass；`post.ssao = passes[1]`。**R8 没有新增 pass，也没有新增 RT**。
- **R7 九键原样**：`tStreak uCyberCA uCyberAna uCaAmount uAnaStrength uCyberTone uScanAmt uAnaThreshold uAnaGate`；派生值改由 `syncCyber()` 按 R8 曲线写入。
- **R8 新增 4 键**（见 §4）：`uStarAmt uStarThr uStarStep uCyberStar`。`final.uniforms` 总键数 18+9+4 = **31**（`tDiffuse` 仍第一键）。
- **确定性**：无 `Math.random()`（dirt canvas 仍是固定种子 `mulberry32(0x5EED7A11)`）；新增着色器只依赖 `uNight/uStorm/uTime` 与 uniform；`syncCyber()` 零分配、NaN 安全（非有限输入回退白天值）。
- **导出面**：`createPost` + 7 个纯曲线函数 + `STARBURST_STEP`（R7 已额外导出 5 个曲线函数，R8 再 +2 函数 +1 常量；`check-imports` 不禁止额外 export，若协调者要求严格导出面可去掉 `export`，selftest 相应改走 `final.render` 断言）。

### 改动一目了然（相对 R7）

| # | 项 | R7 | **R8 v2** |
|---|---|---|---|
| ① | `cyberAnamorphicStrength(1,0)` 午夜权重 | 0.60 | **0.80**（`mixNum(0.10, 0.30+0.50n, n)·(1−0.30s)`；夜带 n 0.6–1.0 → 0.40–0.80；风暴 ×0.70） |
| ① | `cyberAnaThreshold(1,0)` 夜间提取阈值 | 0.80 | **0.55**（`mixNum(2.0, 0.55, smooth01(0,1,n))·(1+0.25s)`；白昼 2.0 不变） |
| ② | 十字星芒 | — | FINAL 内 `R8-STAR` 块：±`uStarStep`（0.0075 UV-y ≈ 8.1 px @1080p）2 次 tDiffuse 采样，亮度 `smoothstep(uStarThr, 1.55·uStarThr+0.10, l)`，`uStarAmt`（白昼 0 → 午夜 0.62） |
| ③ | 青-品红分离 | cool `(0.82,1.01,1.20)`，hot `(1.14,0.88,1.14)`/`(1.16,1.00,0.78)`，权重 0.90/0.85，shW 0.015–0.30，地板 `(0.0009,0.0028,0.0080)` | cool **`(0.73,1.015,1.33)`**，hot **`(1.19,0.82,1.24)`/`(1.18,0.98,0.70)`**，权重 **0.98/0.92**，shW **0.015–0.34**，hiW **0.30–1.00**，地板 **`(0.0006,0.0028,0.0110)`** + toe 深层 **`(0.0000,0.0006,0.0030)`** |
| ④ | `cyberChromaticAmount(1)` 午夜 CA | 0.0020 | **0.0026**（`(0.0008+0.0018n)·smooth01(0.02,0.5,n)`；夜带 n≥0.5 → 0.0017–0.0026；风暴 ×0.65） |
| ⑤ | 扫描线 + holo 噪 | 0.014 → 最坏 0.0120 线性 | **不变**（`0.014·smooth01(0.10,0.85,n)·(1−0.35s)`，0.72 压暗 + 0.28·0.5 噪 = 0.86× = 0.0120 ≤ 0.015） |
| ⑥ | main.js bloom 建议 | `(1−nightF·0.42)` | **`(1−nightF·0.40)` + threshold `lerp(6.0, 0.45, nightF)`**（见 §8，本文件不写 bloom） |

---

## 3. 曲线与数值（R7 → R8）

完整 33 行 × 10 列见 `audits/curves_table.md`；节选（`storm = 0`）：

| uNight | ana R7 | **ana R8** | thr R7 | **thr R8** | CA R7 | **CA R8** | star R8（新） | starThr R8（新） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 0.1000 | **0.1000** | 2.000 | **2.000** | 0.000000 | **0.000000** | 0.0000 | 3.600 |
| 0.2 | 0.1600 | **0.1600** | 1.875 | **1.849** | 0.000329 | **0.000367** | 0.0079 | 3.237 |
| 0.4 | 0.2400 | **0.2600** | 1.578 | **1.490** | 0.001136 | **0.001350** | 0.1607 | 2.563 |
| 0.6 | 0.3400 | **0.4000** | 1.222 | **1.060** | 0.001520 | **0.001880** | 0.4018 | 2.200 |
| 0.8 | 0.4600 | **0.5800** | 0.925 | **0.701** | 0.001760 | **0.002240** | 0.5899 | 2.200 |
| 1.0 | 0.6000 | **0.8000** | 0.800 | **0.550** | 0.002000 | **0.002600** | 0.6200 | 2.200 |
| 1.0（storm 1） | 0.4200 | **0.5600** | 1.000 | **0.688** | 0.002000 | **0.002600** | 0.3720 | 2.860 |

- `uCyberTone` 曲线与 R7 相同（昼 0.12 → 夜 1.0，storm −30%），R8 的“分离夜加强”全部落在 FINAL 着色器的色向量/权重里（§2 表），保证白昼权重仍 0.12。
- 色散像素位移（1920×1080，公式 `shift = fromCenter·caAmt·(0.5+r2·2.5)`）：边中 R/B **2.81 px**（R7 2.16）、四角水平 **4.37 px** / 垂直 **2.46 px**（R7 3.36 / 1.89）；满风暴 ×0.65。

### 3.1 十字星芒（新）实现细节

```glsl
// R8-STAR-BEGIN  (FINAL, 位于 tStreak 加色之后、沙暴/积尘/暗角之前)
float star = uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt);
if (star > 0.0001){
  vec2 sOff = vec2(0.0, uStarStep);
  vec3 sUp = texture2D(tDiffuse, clamp(uv + sOff, 0.001, 0.999)).rgb;   // tap 1
  vec3 sDn = texture2D(tDiffuse, clamp(uv - sOff, 0.001, 0.999)).rgb;   // tap 2
  float lUp = dot(sUp, vec3(0.2126, 0.7152, 0.0722));
  float lDn = dot(sDn, vec3(0.2126, 0.7152, 0.0722));
  float kUp = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lUp);        // > 2.2 线性（清晰夜空）
  float kDn = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lDn);
  float sSum = lUp * kUp + lDn * kDn;
  vec3 sHi = sUp * kUp + sDn * kDn;
  col += (sHi * 0.22 + vec3(0.72, 0.88, 1.00) * (sSum * 0.16)) * star;  // 58% 源色相 + 42% 冷白
}
// R8-STAR-END
```

- **采样预算**：`R8-STAR` 块内 `texture2D` 恰 **2** 次（selftest 用标记切片断言 ==2）；两处都采样 `tDiffuse`（bloom 之后的 HDR 帧，即 FINAL 的输入）；x 分量恒 0 → 只竖直；中心像素复用已有的 `col` 采样，构成 3-tap 竖向星芒。**新增全屏等量采样 = 2**（白昼 `uStarAmt = 0`，分支跳过，实际 0 次）。
- **阈值**：`uStarThr` = `mixNum(3.6, 2.2, smooth01(0, 0.6, nightF)) · (1 + 0.30·storm)` → 清晰夜晚 **2.2 线性**（规格），风暴抬高 30%（2.86），白昼 3.6（权重 0，无意义）。
- **权重**：`uStarAmt = 0.62 · smooth01(0.15, 0.90, nightF) · (1 − 0.40·storm)` → 白昼 **0**、nightF 0.6→0.402、0.8→0.590、≥0.9→**0.620**、满风暴 0.372。
- **步长** `STARBURST_STEP = 0.0075`（UV-y）：1080p ≈ 8.1 px、720p ≈ 5.4 px、540p ≈ 4.05 px——短刺而非第二根横条。
- **旋钮** `uCyberStar`：`0` = 自动（`uStarAmt`）；`> 0` 固定权重（如 0.35 减弱）；`< 0`（如 −1）彻底关闭星芒（降档/口味）。`uStarStep` 也可运行时改。
- 星芒与 R7 的 `tStreak` 水平光条（半分辨率 4×9-tap 高斯，σ = 0.050 屏宽）叠加后，极亮核呈“横长竖短”的十字。加色发生在 `uCyberTone` 分离之后、沙暴/积尘/暗角之前，所以风暴与暗角会自然衰减它。

### 3.2 numpy 模拟（`audits/cyber_sim.json`，960×540，R7 链 vs R8 链，同一 bloom 近似前端）

| 指标 | 夜 R7 链 | **夜 R8 链** |
|---|---:|---:|
| 亮度均值（sRGB 0–255） | 46.05 | **48.72**（+2.67；其中星芒层 +0.47） |
| p99 | 250.45 | 251.97 |
| 过曝占比（max ≥0.985） | 4.216% | **4.298%**（+0.08pp） |
| RGB 均值 | [33.20, 47.21, 72.35] | [32.71, 50.10, 82.09] |
| 暗部（亮度<0.12）均值 RGB | [5.51, 19.48, 42.95] | [2.90, 20.13, 51.18] |
| 暗部 **B/R 比** | 7.79 | **17.63**（青蓝更深） |
| 光条加色均值（线性） | 0.03361 | **0.04578**（+36%） |
| 光条加色最大（线性） | 1.638 | **2.186** |
| 星芒加色均值 / 最大（线性） | — | 0.02809 / **2.482**；触及像素 **3.62%** |
| 扫描线最坏（线性） | 0.01203 | 0.01203（≤0.015） |

| 指标 | 昼 R7 链 | **昼 R8 链** |
|---|---:|---:|
| 亮度均值（sRGB） | 186.877 | 186.860（**−0.017/255**） |
| 过曝占比 | 0.270% | 0.272%（+0.002pp） |
| 光条加色最大（线性） | 0.1506 | 0.1506（阈值 2.0 / 权重 0.10 不变） |
| 星芒加色 | — | **0（权重 0，分支不取样）** |

**星芒单元测试**（小合成帧 400×200，5×5 核，步长 3 px，核亮度 4.076 线性）：
- 加色行恰为 `[195..199] ∪ [201..205]`（核 198–202 向上下各延伸 3 px → 195–205，共 11 px），**列方向 0 命中**（只竖直）；
- 峰值加色 RGB `[0.5639, 0.9833, 1.0864]`（权重 0.62 后仍 ~1.1 线性，与 R7 光条最大 1.64 同量级）；
- 核亮度 2.0（<2.2）→ **0**；核亮度 2.3（>2.2）→ 0.01018（软膝）；权重 0 → 0。
- 合成夜景青色霓虹牌列剖面：R7 行 246–248 为 `(94,199,207)`，R8 同行为 `(215,240,241)`，牌上下各被短竖直光刺“顶”出 ~4 行（540p），见 `previews/r8_cross_zoom.png`。

---

## 4. Uniform 表

既有（保持，18 键）：`tDiffuse uTime uSunUV uGodRay uCA uGrain uVignette uDirt uDirtTex uFlash uHeat uHotspot uFlashCol uStorm uGrade uNight uRes uExposure`——类型/默认/语义与 R7 完全一致，本文件未改任何一行写入方约定。

R7 新增（9 键，R8 仅更新派生值范围）：

| uniform | 类型 | 默认 | 写入方 | R8 取值 |
|---|---|---|---|---|
| `tStreak` | sampler2D | anamorphic.output.texture | AnamorphicPass（每帧同一对象） | 半分辨率光条 |
| `uCyberCA` | float | **0** | 手调（>1e-5 固定） | 0 = 自动 0→0.0026 |
| `uCyberAna` | float | 0 | 手调（>1e-4 固定） | 0 = 自动 0.10 / 0.40–0.80 |
| `uCaAmount` | float | 0 | `syncCyber` | 0（昼）→ **0.0026**（午夜） |
| `uAnaStrength` | float | 0.1 | `syncCyber` | 0.10（昼）→ **0.40–0.80**（夜） |
| `uCyberTone` | float | 0.12 | `syncCyber` | 0.12（昼）→ 1.0（夜）（着色器色向量已加强） |
| `uScanAmt` | float | 0 | `syncCyber` | 0（昼）→ 0.014（夜），最坏 0.0120 |
| `uAnaThreshold` | float | 2.0 | `syncCyber` → 桥接 AnamorphicPass `uThreshold` | 2.0（昼）→ **0.55**（夜） |
| `uAnaGate` | float | 1 | FINAL 钩子（`anamorphic.enabled ? 1 : 0`） | 0 时忽略冻结光条 |

R8 新增（4 键）：

| uniform | 类型 | 默认 | 写入方 | 说明 |
|---|---|---|---|---|
| `uStarAmt` | float | 0 | `syncCyber` | 星芒权重：0（昼）→ 0.62（nightF≥0.9），风暴 ×0.60 |
| `uStarThr` | float | 3.6 | `syncCyber` | 星芒亮度门：3.6（昼）→ **2.2 线性**（夜晚清晰），风暴 ×1.30 |
| `uStarStep` | float | `STARBURST_STEP` = 0.0075 | createPost 初始化（固定，可手调） | 竖直 tap 偏移（UV-y；≈8.1 px @1080p） |
| `uCyberStar` | float | 0 | 手调 | 0 = 自动；>1e-4 固定星芒权重；<−1e-4 关闭星芒 |

新增导出（纯函数/常量，供自检与调参）：`cyberStarburstAmount(night, storm)`、`cyberStarburstThreshold(night, storm)`、`STARBURST_STEP`。

---

## 5. 自检与审计结果（本 VM 实跑）

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `.scratch/node/bin/node --check .ultramath/smy2ic203/m11/out/post.js` | **PASS**（`audits/node_check.txt`） |
| Node 自检 | `.scratch/node/bin/node .ultramath/smy2ic203/m11/scripts/selftest.mjs`（与 `out/selftest.mjs` 同文件，两者均跑过） | **PASS 146 / FAIL 0**（`audits/selftest.txt`、`selftest_out_copy.txt`） |
| GLSL | `python3 .ultramath/smy2ic203/m11/scripts/glsl_validate.py` | **PASS 5/5**：ANA_VERT 114B / ANA_EXTRACT_FRAG 719B / ANA_BLUR_FRAG 374B / FINAL_VERT 113B / **FINAL_FRAG 8167B**；无 GLSL3 `texture()`、无 in/out、无动态数组/变量循环上限（`audits/glsl_validate.{txt,json}`） |
| 静态 check-js（沙箱副本 `scripts/.stage/src/fx/post.js + depth_ao.js`，跑完即删） | `node tools/qa/check-js.mjs --root scripts/.stage --roots src --json` | **ok: true**：2 files、syntax 2/2、imports 11（relative 1/1 解析、bare 10/10 ok、missing 0）、cycles 0（`audits/check_js_post.json`，`generatedAt` 归一化便于复现哈希） |
| 数值模拟 | `python3 .ultramath/smy2ic203/m11/scripts/cyber_sim.py` | **PASS 19/19**（6 项星芒单元测试 + 5 项夜景 + 4 项日景 + 4 项曲线/成本） |
| 确定性 | `run_all.sh` 连续两次全量重跑 | `out/post.js`、`selftest`、`audits/*`、`previews/*` **sha256 逐字节一致**（`scripts/run_all_{1,2}.log` 对照） |

**自检 146 项构成**：
- **R7 109 项基线**（逐项保留原检查名与结构，仅把 R8 规格改动的期望值就地更新：`curve anamorphic night 0.60→0.80`、`(0.8,0)=0.46→0.58`、`storm 0.42→0.56`、`curve threshold night 0.8→0.55`、`CA night 0.002→0.0026`、`CA band [0.0008,0.0026]`、120 帧区间 `uAnaStrength ≤0.80`、`uCaAmount ≤0.0026`、`uAnaThreshold ≥0.55`、夜间交接 `0.0026/1/0.014/0.8/0.55`、`anamorphic disabled` 期望 0.8）：返回键、31 个旧/新 uniform 的存在与类型、pass 顺序（ssao on 7 / off 6）、bloom 三参数未被构造改写、`needsSwap=false`、半分辨率 RT、4 次模糊、`uCyberCA/uCyberAna` 默认 0、FINAL 声明↔uniform 块双向一致、extract/blur 材质 uniform 集合、120 帧 finite/区间/键数稳定/每帧 6 个全屏 quad（draws=720，R8 不增加）、`tStreak` 身份稳定、`renderer.autoClear` 还原、NaN 回退、`anamorphic.enabled=false ⇒ uAnaGate=0`、两次构建 canvas ops / 120 帧日志 / 着色器源逐字节一致、`setSize(1600,900)@1.25`（composer 2000×1125 / RT 1000×563 / uRes / depthTexture 重发）。
- **R8 新增 37 项**：星芒曲线 9 项（昼 0、夜 0.62、0.8→0.59、风暴 0.372、NaN→0、门 2.2/3.6/2.86、`STARBURST_STEP`）；anamorphic 夜带 [0.40,0.80] 与阈值 0.55 2 项；`uStarAmt/uStarThr/uStarStep/uCyberStar` 初值 4 项；着色器/结构 11 项（`R8-STAR` 块存在 → 恰好 **2** 次 `texture2D` → 两次都读 `tDiffuse` → 仅竖直 ±`uStarStep` → `star > 0.0001` 门控 → `uCyberStar` 三态 → `smoothstep(uStarThr, …)` → 加色公式；FINAL 全文件 `texture2D(tDiffuse` 计数 **6** = R7 的 4 + 星芒 2；R8 分离色向量/权重/地板/阴影掩码 5 项；CA 径向项与扫描线系数保留 2 项）；120 帧星芒区间 2 项；星芒夜/昼/NaN 交接 3 项；`uCyberStar/uStarStep` 不被 sync 覆盖 1 项。

---

## 6. 预览说明（合成示意）

- `previews/r8_night_compare.png`（左 R7 / 右 R8）/ `r8_night_r7.png` / `r8_night_v2.png`：合成夜城（靛青夜空 + 天际线 + 4 色窗格 + 6 块 HDR 霓虹牌 + 红航标/白灯），bloom 近似（gate 0.42、strength 0.30、σ10 px）→ 分别走 R7 链与 R8 链 → ACES + sRGB。可见 R8：霓虹水平光条更宽更亮、亮核上下出现短竖直光刺、暗部更青蓝。
- `previews/r8_cross_zoom.png`：青色霓虹牌（原图 270–470 × 210–330）3× 最近邻放大，左 R7 / 右 R8——星芒与光条叠加成十字。
- `previews/r8_day_compare.png`：合成日景两链几乎无差（−0.017/255）。
- `previews/r8_star_night.png`：R8 星芒加色层单独可视化（线性×1.2 → sRGB）。
- `previews/r8_streak_night.png`：R8 光条层（`tStreak × 0.80 × 1.6` → sRGB）。

**局限**：合成帧没有真实场景几何/材质/阴影，bloom 用单高斯近似；它验证的是**新增数学与相对幅度**，不是真机观感。

---

## 7. 性能 / 成本估算

**零新增 pass、零新增 RT、零新增 draw call、零新增显存**（R7 的 2 张半分辨率 RGBA16F 光条 RT 原样）。R8 每帧新增成本只有 FINAL 里 2 次全屏纹理采样（仅夜间，白昼分支跳过）：

| 档 | 有效像素（config.maxPixels） | R8 新增全屏采样/帧（夜） | 新增显存 | 粗估耗时（中端独显） |
|---|---:|---:|---:|---:|
| std | 1.6M | 3.2M texel（2×1.6M） | 0 | ~0.15–0.35 ms |
| hi | 3.0M | 6.0M texel | 0 | ~0.25–0.6 ms |
| ultra | 4.5M | 9.0M texel | 0 | ~0.4–0.9 ms |

R7 原有成本不变：AnamorphicPass 5 个半分辨率 quad（extract 4-tap + 4×9-tap，阈值 0.55 只让更多像素通过提取，采样数不变）+ FINAL 的 `tStreak` 1 次 + 夜间 CA 2 次。
**降档建议**：`degradeLevel >= 2` 时 `post.final.uniforms.uCyberStar.value = -1`（关星芒，省 2 次采样）；`uCyberAna.value = 0.45`（光条减半）；`post.composer.passes.find(p => p.isAnamorphicPass).enabled = false`（关整条 AnamorphicPass，`uAnaGate` 自动 0，零残留）。三个旋钮都可运行时改，无需改着色器。

---

## 8. 给 main.js 的夜间 bloom 乘子建议（本文件不写 bloom）

R8 把夜间光条提到 0.80、阈值降到 0.55，再加星芒，夜景亮行能量比 R7 明显更高；若真机觉得夜灯偏糊/偏亮，建议只动 `src/main.js` 三个数（**本文件未改 main.js**）：

| 位置（现 `src/main.js`） | 现值 | **R8 建议** | 效果 |
|---|---|---|---|
| L2562 `post.bloom.strength = … * (1 - st.nightF * 0.35)` | ×0.65 @night | **`(1 - st.nightF * 0.40)`** @night ×0.60 | 夜间 bloom −7.7% |
| L2571 `post.bloom.threshold = lerp(6.0, 0.42, st.nightF) * (1 - stormF * 0.45)` | 夜 0.42（风暴 ×0.55 → 0.231） | **`lerp(6.0, 0.45, st.nightF)`**（风暴 0.2475） | 夜间 bloom 门 +7.1% |
| L2577 `post.bloom.radius = lerp(0.28, 0.62, st.nightF)` | 0.62 | **保持 0.62**（不要再随光条加宽） | — |

按档位的夜间强度（clear，nightF=1，忽略 launch/降档乘子）：

| 档 | `quality.bloomStrength` | 现 `(1−nightF·0.35)` | **建议 `(1−nightF·0.40)`** | 降幅 |
|---|---:|---:|---:|---:|
| std | 0.40 | 0.260 | **0.240** | −7.7% |
| hi | 0.48 | 0.312 | **0.288** | −7.7% |
| ultra | 0.55 | 0.3575 | **0.330** | −7.7% |

最小改动（一行）：`post.bloom.strength = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel || 0) * 0.5) * (1 - st.nightF * 0.40);`
另一行：`post.bloom.threshold = THREE.MathUtils.lerp(6.0, 0.45, st.nightF) * (1 - stormF * 0.45);`
`post.bloom.strength *= 0.7`（L2672，既有降档/特殊态）不动。
**不改 main.js 的替代旋钮**：`post.final.uniforms.uCyberAna.value = 0.5`（固定光条 0.5，约 −37%）；`uCyberStar.value = 0.35`（星芒约 −44%）或 `-1`（关）；`uCyberCA.value = 0.002`（把色散压回 R7 上限）。这些直接在 `main.js` 的 `post.final.uniforms` 上写一次即可，`syncCyber` 不会覆盖非零的 `uCyberCA/uCyberAna/uCyberStar`。

---

## 9. 集成注意点

1. **替换**：`cp .ultramath/smy2ic203/m11/out/post.js src/fx/post.js`（单文件；`src/fx/depth_ao.js` 与 import 路径不变）。main.js / director.js / 其他文件零改动。
2. **文档行数**：`docs/ARCHITECTURE.md` 的生成行仍记 `src/fx/post.js | 199 | …`，替换后 `npm run check:arch` 会因行数（503→578）失败；集成后运行 `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md`（我未改 docs/，按铁律）。
3. **pass 索引不变**：FINAL 仍 `passes[4]`（ssao on）/ `passes[3]`（ssao off），FXAA 仍 `passes[6]`/`passes[5]`；`director.js` 的 `passes[0]` 仍 RenderPass；按 uniform 名找 pass 的探针（`uGodRay/uStorm`）不受影响。
4. **uniform 键数**：`final.uniforms` 31 键（R7 是 27 键：18 旧 + 9 新；R8 再加 4）。`tDiffuse` 仍第一键；`Object.keys(post)` 仍 `bloom,composer,final,fxaa,setSize,ssao`。
5. **旧探针兼容**：`storm-grade-probe` 读的 `uStorm/uDirt/uVignette/uGrain/uCA/uGodRay` 写入逻辑与数值公式未变；`uCA` 仍恒 0；`uGrade=0` 只关旧 base split grade，不关 cyber 层。
6. **可选手调**：`uCyberAna`（光条固定）、`uCyberCA`（色散固定）、`uCyberStar`（星芒 0 自动 / >0 固定 / <0 关）、`uStarStep`（竖直步长）、`uStarThr`（仅手写，sync 每帧覆盖 `uStarThr/uStarAmt/uCaAmount/uAnaStrength/uCyberTone/uScanAmt/uAnaThreshold`——要改这些请改 `out/post.js` 的导出曲线）。
7. **与 m9/m10/m12/m13/m14 的关系**：本文件只消费既有 `uNight/uStorm/uTime`，不依赖天空/雾/光轨/全息模块；m13 探照光柱、m14 全息体等 >2.2 线性的发光体都会自然获得星芒/光条（这正是“天穹围城”要的夜景密度），若过强按 §8 调 `uCyberStar/uCyberAna`。
8. **落地验证建议**：真机/Chromium 抓 `nightF=1, storm=0` 的 START 朝北（通天塔/城墙方向）与 hub 两帧，与 R7 同机位对比 clip% 与亮行能量；再抓一帧白昼确认无差（本文件白昼只多一次 `if (star > 0.0001)` 判零 + 色向量微调，模拟 −0.017/255）。

---

## 10. 遗留 / 风险

- **本 VM 无 Chromium/WebGL**：未做真实 GPU 编译与真机截图。替代验证：glslangValidator（ES1.00 + three 同款 prelude）编译 5 段着色器；Node 用 three stub 真构造 `createPost` 并走真 `Pass.render` 钩子跑 120 帧（146 断言）；numpy 逐式移植 R7/R8 两链在合成夜景/日景上出指标与预览。**真机观感（光条强度、星芒长度/亮度、暗部蓝度）需协调者目检确认**。
- **R8 亮度增幅的合成估计**：合成夜景均值 46.05→48.72/255（+5.8%），过曝 +0.08pp；真实场景霓虹面积/亮度不同，若偏亮优先按 §8 调 bloom 乘子或 `uCyberAna/uCyberStar`。
- **星芒连续性**：2 次采样只能做 ±1 步长的竖刺；对 1–3 px 的孤立小灯（如远处红航标）会呈“上下两截短划”而非连续长芒，对霓虹牌/大窗/引擎口等有面积的热核是连续短刺。步长 `uStarStep` 0.0075 是“连续性 vs 长度”的折中（0.012 更长但小核可能断开；0.005 更连续但更短）。
- **暗部抬升**：R8 把最深阴影蓝底线从 0.008 提到 0.014 线性（合成暗部蓝 43→51/255，红 5.5→2.9/255），若真机觉得“黑位变蓝/发灰”，改 `out/post.js` 里 `vec3(0.0006, 0.0028, 0.0110)` / `vec3(0.0000, 0.0006, 0.0030)` 两处即可（单点可调）。
- **`docs/ARCHITECTURE.md` 行数**：集成后需 `--arch-write`（§9.2）。
- **导出面**：额外导出 7 个纯曲线函数 + `STARBURST_STEP`（R7 已额外导出 5 个）；若要求严格导出面可去掉 `export` 并同步改 selftest 走 `final.render` 断言。
- **未做**：未运行浏览器端探针（无 Chromium）；未改 `src/`、`docs/`、`tools/`、`index.html`、`public/assets`、`.scratch/latest` 或他人目录；未改 main.js（bloom 建议只写在 §8）。

STATUS: READY
