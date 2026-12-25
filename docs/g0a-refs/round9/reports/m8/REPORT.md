# m8 · `post.js` 后期 v3（RED STARBASE 第九轮「雨夜霓虹 · 天穹演出」）

**结论**：`out/post.js` 完成，可直接整文件替换 `src/fx/post.js`（无需改 `main.js` / `fx/director.js` 任何调用点）。
在 R8 post v2（现 `src/fx/post.js`，578 行，sha256 `f825faa5dc8e…`）基础上：
① **anamorphic 收敛**：夜间权重 0.80→**0.48**、提取阈值 0.55→**0.95**、水平模糊 σ 0.0501→**0.02802** 屏宽；
② **星芒收敛**：`uStarAmt` 夜间 0.62→**0.42**；
③ 青-品红分离/扫描线沿用 R8，径向色散上限 0.0026→**0.0020**；
④ **FINAL 程序化镜头雨滴/雨痕**：28 颗（12 颗缓滑+尾迹、16 颗静态水珠），随 `uNight`/`uStorm`，仅 **1 次新增 tDiffuse 采样**（规格 ≤3）、白昼零成本；
⑤ 新增三个总权重旋钮 `uAnaW` / `uStarW` / `uRainLensW`（默认 1.0，0=关），另加派生 uniform `uRainLens`（0 昼 / 0.55 晴夜 / 1.0 暴雨夜）。
返回键 `{composer,bloom,ssao,final,fxaa,setSize}`、18 个旧 uniform、R7 9 键、R8 4 键原样保留；bloom 三参数不写；pass 链仍 7（ssao on）/6（ssao off），零新 pass / 零新 RT / 零新 draw。
自检 `node --check` PASS、Node 自检 **182/182 PASS**（R8 146 项基线逐项保留并按 R9 数值更新 + 36 项 R9 新增）、GLSL ES 1.00 编译 **5/5 PASS**、沙箱 `check-js` PASS、numpy R8-vs-R9 数值模拟 **20/20 PASS**、两次 `run_all.sh` 全部产物 sha256 逐字节一致。
`main.js` 夜间 bloom 建议见 §5（`(1−nightF·0.42)`、threshold 0.45）。**STATUS: READY**。

---

## 1. 产物路径

均在本目录 `.ultramath/smy2mscs2/m8/` 下：

| 路径 | 说明 | 规模 / sha256（前 12 位） |
|---|---|---|
| `out/post.js` | **交付件**：整文件替换 `src/fx/post.js`（R9 post v3） | 714 行 / 40 884 B / `2b9e28127e0f` |
| `out/selftest.mjs` | **交付件**：Node 自检（m15 直接跑，cwd 无关）；与 `scripts/selftest.mjs` 同一文件 | 38 732 B / `89c579a78ec6` |
| `scripts/selftest.mjs` | 同上（备份路径，与 `out` 逐字节一致） | `89c579a78ec6` |
| `scripts/glsl_validate.py` | 抽 `out/post.js` 5 段 GLSL，套 three 的 ES 1.00 prelude，用 `/opt/math/bin/glslangValidator` 编译 + ES1 危险项扫描 | 5 033 B / `aedd7a15424c` |
| `scripts/update_selftest_r9.py` | 从 R8 基线（146 项）确定性生成 R9 自检（锚点替换，每处必须唯一命中） | 24 126 B / `d29fade19b5a` |
| `scripts/curves_table.mjs` | 由 `out/post.js` 导出曲线打印全表与 R8→R9 对照 → `audits/curves_table.md` | 7 790 B / `b38e65efe1d2` |
| `scripts/contract_dump.mjs` | 导出返回键/pass 链/35 个 uniform 默认/day-night-storm 派生值 → `audits/contract.json` | 5 776 B / `631ed30e84c1` |
| `scripts/cyber_sim_r9.py` | numpy 逐式移植 R8 链 vs R9 链（含雨滴层）+ 20 项断言 + 预览 PNG | 34 846 B / `90a337804166` |
| `scripts/run_all.sh` | 一键重跑以上全部检查 + 确定性 sha256 | 3 700 B / `181d0c1e058f` |
| `audits/selftest.txt`、`selftest_out_copy.txt` | 自检原始输出（182 PASS / 0 FAIL，两份相同） | `b70c70efa7bc` |
| `audits/glsl_validate.{txt,json}` | 5 段着色器编译结果 | `6637eb3c67df` / `35649fdc98d3` |
| `audits/check_js_post.json` | 仓库 `tools/qa/check-js.mjs` 沙箱副本检查（post.js + depth_ao.js） | `e6ac8feb3ae0` |
| `audits/contract.json` | 契约快照：返回键/pass 链/uniform 默认/派生 night-day-storm | `136908b59f63` |
| `audits/curves_table.md` | 9 条曲线全扫（uNight×storm）+ R8→R9 对照 + 头条数字 | `14b757d735df` |
| `audits/cyber_sim.json`、`cyber_sim_stdout.txt` | numpy 模拟 20/20 断言与统计（两份内容相同） | `88dce3c3754f` |
| `audits/node_check.txt` | `node --check` 两文件输出 | `629bc83d30dd` |
| `scripts/run_all_{1,2}.log` | 两次完整重跑日志（sha256 逐字节一致） | — |
| `previews/r9_night_r8.png` / `r9_night_v3.png` / `r9_night_compare.png` | 合成夜景：R8 链 vs R9 链（960×540 各一张 + 并排对比） | — |
| `previews/r9_night_norain.png` / `r9_night_stormrain.png` | R9 关雨滴对照 / 暴雨夜（uRainLens=1.0） | — |
| `previews/r9_rain_zoom.png` | 雨滴最多处 3× 放大（左：无雨滴 / 右：R9 雨滴） | — |
| `previews/r9_rain_delta_x6.png` | 雨滴层显示域差值 ×6（看雨珠/尾迹分布） | — |
| `previews/r9_streak_zoom.png`、`r9_streak_star_night.png` | 霓虹牌 3× 放大（左 R8 / 右 R9 光条+星芒）；R9 光条+星芒层单独可视化 | — |
| `previews/r9_day_compare.png` | 合成日景：R8 链 vs R9 链（并排） | — |

> 预览是 **numpy 合成示意图**（m8 不持有 Chrome，VM 无 GPU 直连），不是真机截图；真机截图/验收属 m13/m14/m16。

重跑：
```bash
bash .ultramath/smy2mscs2/m8/scripts/run_all.sh
# 或单步：
REPO=$(pwd); NODE=.scratch/node/bin/node
$NODE --check .ultramath/smy2mscs2/m8/out/post.js
$NODE .ultramath/smy2mscs2/m8/out/selftest.mjs
python3 .ultramath/smy2mscs2/m8/scripts/glsl_validate.py
$NODE .ultramath/smy2mscs2/m8/scripts/curves_table.mjs
$NODE .ultramath/smy2mscs2/m8/scripts/contract_dump.mjs
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m8/scripts/cyber_sim_r9.py
```

---

## 2. 契约保持与改动清单

- **返回键不变**：`{ composer, bloom, ssao, final, fxaa, setSize }`（`contract.json` + 自检钉死）；`setSize()` 逻辑原样（`setPixelRatio → setSize → depthTexture 重发 → uRes=物理像素`）。
- **既有 uniform 全部保留（名字/类型/旧语义不变，18 键）**：`tDiffuse uTime uSunUV uGodRay uCA uGrain uVignette uDirt uDirtTex uFlash uFlashCol uHeat uHotspot uStorm uGrade uNight uRes uExposure`——`main.js` 2534–2578 与 `director.js` 188–193 每帧所写全部命中；`uCA` 仍恒 0。
- **R7 九键原样**：`tStreak uCyberCA uCyberAna uCaAmount uAnaStrength uCyberTone uScanAmt uAnaThreshold uAnaGate`；**R8 四键原样**：`uStarAmt uStarThr uStarStep uCyberStar`。
- **R9 新增 4 键**：`uAnaW`（默认 1.0）、`uStarW`（默认 1.0）、`uRainLensW`（默认 1.0）、`uRainLens`（派生，初值 0）。`final.uniforms` 总键数 18+9+4+4 = **35**（`tDiffuse` 仍第一键）。
- **bloom 三参数不动**：构造仍 `atScale(new UnrealBloomPass(new THREE.Vector2(w, h), quality.bloomStrength, 0.55, 1.5), 0.5)`；`contract.json` 的 `bloomKnobsAtCreate = {strength:0.4, radius:0.55, threshold:1.5}`（创建后未写）；本文件从不写 `strength/threshold/radius`。
- **pass 结构不动**：`RenderPass → DepthAOpass(可选) → UnrealBloomPass → AnamorphicPass → ShaderPass(FINAL) → OutputPass → FXAA`；ssao on = 7、ssao off = 6；`passes[0]` 仍是 RenderPass、`post.ssao = passes[1]`。**R9 没有新增 pass，也没有新增 RT / draw call**；AnamorphicPass 仍半分辨率 4 次 9-tap 水平高斯。
- **确定性**：无 `Math.random()`（dirt canvas 仍固定种子 `mulberry32(0x5EED7A11)`）；雨滴只用 `h12` 哈希 + `uTime`；`syncCyber()` 零分配、NaN 安全（`uNight/uStorm` 非有限回退白天值；三个权重只在 NaN→1、负值→0 时校正，正常调参值逐帧保留）。
- **导出面**：`createPost` + 8 个纯曲线函数 + `STARBURST_STEP` + 新增 `ANA_BLUR_SIGMA`、`RAIN_LENS`（R7 起已额外导出曲线函数；`check-js` 不禁止额外 export，`main.js` 的 import 不受影响）。

### 改动一目了然（相对 R8 v2）

| # | 项 | R8 v2 | **R9 v3** |
|---|---|---|---|
| ① | `cyberAnamorphicStrength(1,0)` 午夜权重 | 0.80 | **0.48**（`mixNum(0.10, 0.30+0.18n, n)·(1−0.30s)`；夜带 n 0.6–1.0 → 0.285–0.48；风暴 ×0.70 → 0.336）|
| ① | `cyberAnaThreshold(1,0)` 夜间提取阈值 | 0.55 | **0.95**（`mixNum(2.0, 0.95, smooth01(0,1,n))·(1+0.25s)`；白昼 2.0 不变；暴雨 1.1875）|
| ① | 水平模糊 σ（屏宽） | 0.05014（步长 1.4/3.5/9/22 @960 半分辨率） | **0.02802**（步长 **0.8/2.0/5.0/12.3**；σ=2·√Σstep²；0.559×；半分辨率 26.9 px @960）|
| ① | 新旋钮 `uAnaW` | — | 默认 **1.0**，乘 auto 权重（`anaAuto = uAnaStrength * uAnaW`）；`uCyberAna` 手钉仍优先 |
| ② | `cyberStarburstAmount(1,0)` | 0.62 | **0.42**（风暴 0.252；阈值 `uStarThr` 2.2/3.6 不变；`STARBURST_STEP` 0.0075 不变）|
| ② | 新旋钮 `uStarW` | — | 默认 **1.0**，乘 auto 权重（`uCyberStar` 手钉仍优先）|
| ③ | 青-品红分离（色向量/权重/地板） | R8 向量 | **不变**（`cool (0.73,1.015,1.33)`、`hot (1.19,0.82,1.24)/(1.18,0.98,0.70)`、0.98/0.92、0.015–0.34、`(0.0006,0.0028,0.0110)`+toe）|
| ③ | `cyberChromaticAmount(1)` 午夜 CA | 0.0026 | **0.0020**（`(0.0008+0.0012n)·smooth01(0.02,0.5,n)`；夜带 n≥0.6 → 0.00152–0.0020；`uCyberCA` 手钉仍优先；`uStorm` ×0.65 项不变）|
| ④ | 镜头雨滴/雨痕（FINAL） | — | **R9-RAIN 块 + `rainLayer()` 程序化水珠**：12 缓滑+尾迹 + 16 静态 = **28 颗**；权重 `uRainLens`(派生) × `clamp(uRainLensW,0,2)`；**+1 次 tDiffuse 采样**（R8 6 → R9 7）|
| ⑤ | 扫描线/holo 噪 | 0.014，最坏 0.01204 线性 | **不变**（≤0.015）|
| ⑥ | main.js 夜间 bloom 建议 | `(1−nightF·0.40)` | **`(1−nightF·0.42)`，threshold 0.45**（见 §5；本文件不写 bloom）|

---

## 3. 曲线与数值（R8 → R9）

完整 33 行 × 11 列见 `audits/curves_table.md`；节选（`storm = 0`）：

| uNight | ana R8 | **ana R9** | thr R8 | **thr R9** | CA R8 | **CA R9** | star R8 | **star R9** | rain R9（新） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 0.1000 | **0.1000** | 2.000 | **2.000** | 0.000000 | **0.000000** | 0.0000 | **0.0000** | 0.0000 |
| 0.2 | 0.1600 | **0.1472** | 1.875 | **1.891** | 0.000329 | **0.000329** | 0.0079 | **0.0054** | 0.0184 |
| 0.4 | 0.2600 | **0.2088** | 1.578 | **1.630** | 0.001136 | **0.001136** | 0.1607 | **0.1089** | 0.1807 |
| 0.6 | 0.4000 | **0.2848** | 1.222 | **1.320** | 0.001520 | **0.001520** | 0.4018 | **0.2722** | 0.4007 |
| 0.8 | 0.5800 | **0.3752** | 0.925 | **1.059** | 0.001760 | **0.001760** | 0.5899 | **0.3996** | 0.5426 |
| 1.0 | 0.8000 | **0.4800** | 0.550 | **0.950** | 0.002600 | **0.002000** | 0.6200 | **0.4200** | 0.5500 |
| 1.0（storm 1） | 0.5600 | **0.3360** | 0.688 | **1.1875** | 0.002600 | **0.002000** | 0.3720 | **0.2520** | **1.0000** |

同步钩子（`syncCyber` 后 `contract.json` 的 `derived`，自检逐值断言）：

| 状态 | uAnaStrength | uAnaThreshold | uCaAmount | uCyberTone | uScanAmt | uStarAmt | uStarThr | uRainLens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 白昼 (uNight 0, storm 0) | 0.10 | 2.0 | 0 | 0.12 | 0 | 0 | 3.6 | **0** |
| 晴夜 (1, 0) | 0.48 | 0.95 | 0.0020 | 1.0 | 0.014 | 0.42 | 2.2 | **0.55** |
| 暴雨夜 (1, 1) | 0.336 | 1.1875 | 0.0020 | 0.70 | 0.0091 | 0.252 | 2.86 | **1.0** |

- 色散像素位移（1920×1080，`shift = fromCenter·caAmt·(0.5+r2·2.5)`）：边中 R/B **2.16 px**（R8 2.81）、四角水平 **3.36 px**（R8 4.37）/ 垂直 **1.89 px**（R8 2.46）；暴雨 ×0.65。
- 扫描线最坏 0.014×0.86 = **0.01204 线性**（R8 同，≤0.015）。
- 分离权重 `uCyberTone` 曲线同 R8（昼 0.12 → 夜 1.0，storm ×0.70）；FINAL 的色向量/权重与 R8 逐字符相同（自检 4 条字符串断言）。

### 3.1 Anamorphic 收敛（`AnamorphicPass`）

- **权重**：`uAnaStrength` 夜 0.48（R8 0.80）；终值 `ana = (uCyberAna > 1e-4 ? uCyberAna : uAnaStrength · uAnaW) · uAnaGate`。`uAnaGate` 仍在 pass 被降档关闭时置 0（不残留冻结条）。
- **阈值**：`uAnaThreshold` 夜 0.95（R8 0.55）→ 只有线性亮度 >0.95 的灯/霓虹核进入光条提取（`smoothstep(uThreshold, uThreshold*1.45+0.06, lum)` 不变）。
- **模糊**：4 次 9-tap 水平高斯（`for i=-4..4`，`exp(-i²/8)` 归一），步长 `[0.8, 2.0, 5.0, 12.3]/960`；方差相加 `σ = 2·√(Σstep²) = 0.0269`（半分辨率 960 宽）= **0.02802 屏宽**（R8 0.05014）。导出 `ANA_BLUR_SIGMA` 供自检/报告引用。
- **采样/通道**：AnamorphicPass 仍 1 extract + 4 blur = 5 个全屏 quad、2 个半分辨率 HalfFloat RT，无变化；`extractMaterial.uniforms` 仍 `{tInput,uTexel,uThreshold}`，`blurMaterial` 仍 `{tInput,uStep}`（自检钉死）。

### 3.2 镜头雨滴 / 雨痕（FINAL `R9-RAIN`，程序化）

```glsl
// FINAL，紧随径向色散之后、god rays/分离调色之前（折射到的像素会走完整夜色分级）
float rainAmt = uRainLens * clamp(uRainLensW, 0.0, 2.0);
if(rainAmt > 0.001){
  float asp = uRes.x / max(uRes.y, 1.0);
  vec2 rp = vec2(uv.x * asp, uv.y);
  float rpx = 1.0 / max(uRes.y, 1.0);
  vec4 rSlide = rainLayer(rp, vec2(asp / 6.0, 0.5), 3.7, 1.0, rpx);   // 6x2 = 12 缓滑+尾迹
  vec4 rStill = rainLayer(rp, vec2(asp / 8.0, 0.5), 9.3, 0.0, rpx);   // 8x2 = 16 静态水珠
  float rMask = max(rSlide.z, rStill.z);
  if(rMask > 0.002){
    vec2 rOff = rSlide.xy + rStill.xy;
    vec3 rCol = texture2D(tDiffuse, clamp(uv + vec2(rOff.x / max(asp, 0.1), rOff.y), 0.002, 0.998)).rgb; // 唯一新增采样
    col = mix(col, rCol, clamp(rMask * rainAmt * 0.80, 0.0, 0.72));
    col += vec3(0.60, 0.78, 1.00) * ((rSlide.w + rStill.w) * rainAmt * 0.085);
  }
}
```

- **雨珠清单（`RAIN_LENS` 导出，自检钉死）**：`slideCols 6 × slideRows 2 = 12` 缓滑珠（带尾迹） + `staticCols 8 × staticRows 2 = 16` 静态水珠 = **28 颗**（规格 18–30）。
- **缓滑**：每格 1 颗，哈希决定列位 `cx∈[0.16,0.84]·cellW`、速度 `0.016+0.030·h2` 周/秒（周期 21.7–62.5 s，即真·缓滑）、相位 `h1·7.13+h2·3.7`；`fall=fract(uTime·speed+phase)`，珠心在格内 `y: 0.60→0.08` 下滑，`smoothstep(0,0.10,fall)·(1−smoothstep(0.88,1,fall))` 在格顶/格底淡入淡出（无跳变）。
- **尾迹**：珠心上方 `dy>0`，长 `(0.10+0.14·h3)·cellH`（屏高 0.05–0.12）、宽度由 `0.42r` 收窄到 `0.16r`、末端 0.80–1.0 渐隐；尾迹给 `off.x += dx·0.9·trail` 与 0.16 权重微光。格高 0.5 保证尾迹不越格（珠顶 0.30 + 尾 0.18 < 0.5）。
- **静态水珠**：位置 `(0.16+0.68h1, 0.18+0.64h2)·cell`，半径 0.72×；不随时间动，提供"挂在玻璃上"的细碎水珠。
- **尺寸**：半径 `mix(0.0045,0.0095,h3)·mix(0.72,1.15,sliding)`（帧高单位）→ 缓滑珠 0.0052–0.0109（1080p 约 5.6–11.8 px）、静态珠 0.0032–0.0068（约 3.5–7.3 px）；边缘 AA 宽度 `clamp(1.6·px/r, 0.06, 0.5)`（`px=1/uRes.y`），分辨率无关。
- **折射/高光**：珠内采样偏移 `vec2(dx, −dy)·body·mix(0.85,1.35,sliding)`（y 翻转 → 倒立小像，边缘最大、中心≈0）；`ring`（0.42–0.92 q）0.50 + 下缘 caustic 0.42 + 左上小高光点 0.85 + 尾迹 0.16；冷白 `(0.60,0.78,1.00)` 加色系数仅 0.085。
- **随 uNight/uStorm**：`uRainLens = smooth01(0.12, 0.85, uNight) · (0.55 + 0.45·uStorm)` → 白昼（含白昼沙暴）**0**、晴夜 **0.55**、暴雨夜 **1.0**；`uRainLensW` 默认 1.0（`clamp 0..2`），**0 即整块跳过**。分支为 uniform 分支，白昼/关雨时块内哈希与采样全部不执行。
- **采样/预算**：`R9-RAIN` 块内 `texture2D` 恰 **1** 次（tDiffuse，且在 `rMask > 0.002` 掩码分支内——模拟中仅 ~0.4% 像素命中）；R8 FINAL 有 6 次 tDiffuse，R9 共 **7** 次（≤3 新增）；零新 pass、零新 RT、零新 draw、零贴图。
- **幅度**：numpy 模拟（合成夜景）雨滴层：触及像素 **0.394%**、t=1.0 可见 11+16=27 颗、显示域平均 |Δ| **0.0225/255**、最大新增线性 0.778（晴夜）/1.415（暴雨，恰 1.818× = 1.0/0.55）。

### 3.3 旋钮（运行时全部可写，默认即 R9 推荐值）

| uniform | 默认 | 语义 | 0 值 | 建议扫频区间（给 m14/m16） |
|---|---:|---|---|---|
| `uAnaW` | 1.0 | 乘 **auto** 光条权重 `uAnaStrength`（不乘 `uCyberAna` 手钉） | 无光条（pass 仍跑） | 0.6–1.2（1.2 → 夜 0.576；0.83 → 0.40） |
| `uStarW` | 1.0 | 乘 **auto** 星芒权重 `uStarAmt`（不乘 `uCyberStar` 手钉） | 无星芒 | 0.6–1.2 |
| `uRainLensW` | 1.0 | 乘雨滴层权重，shader 内 `clamp(0,2)` | 彻底关雨滴（零采样） | 0–1.5（0.6 更克制，1.3 更明显） |
| `uRainLens` | 派生 | `syncCyber` 每帧写；**请勿从外部写** | — | — |
| `uCyberAna` / `uCyberStar` / `uCyberCA` | 0 | 既有手钉（>0 固定值；`uCyberStar` <0 关） | 0=auto | 不变 |

---

## 4. 验证结果

1. **`node --check`**：`out/post.js`、`out/selftest.mjs` 均 exit 0（`audits/node_check.txt`）。
2. **Node 自检**（`node out/selftest.mjs`，cwd 任意）：**182 PASS / 0 FAIL**（`{"selftest":"m8 post.js v3","baseline":146,"pass":182,"fail":0,"verdict":"PASS"}`）。
   - R8 **146 项基线**全部保留（曲线/构造/120 帧/确定性/setSize/星芒/分离调色），期望值按 R9 更新：ana 0.48、thr 0.95、CA 0.0020、star 0.42、σ 0.0280、tDiffuse 7 次等。
   - **36 项 R9 新增**：`ANA_BLUR_SIGMA`∈[0.026,0.030] 且 ≤ R8×0.60；`RAIN_LENS` 6×2+8×2=28∈[18,30]；`cyberRainLensAmount` 昼 0（含白昼暴雨）/晴夜 0.55/暴雨 1.0/NaN 安全/单调；实钩子 sync 的昼-晴夜-暴雨夜 `uRainLens`（0/0.55/1.0）；120 帧 `uRainLens∈[0,1]` 覆盖 0..0.827；`uAnaW/uStarW/uRainLensW` 默认 1、调参值（0.5/0.25/0）过 sync 不被改写、NaN→1、负值→0；`uAnaW` 只乘 auto、`uStarW` 只乘 auto；FINAL 声明 4 个新 uniform；R9-RAIN 块存在、块内恰 1 次 `texture2D` 且读 tDiffuse、`if(rainAmt>0.001)` 门控、`if(rMask>0.002)` 掩码门控、两次 `rainLayer` 6×2/8×2 调用、mix+glint 系数、`rainLayer` 零采样且用 `uTime`+哈希（无 Math.random）、位于色散后/god rays 前；σ 恒等式。
   - 120 帧：派生值全程 finite/in-range，uniform 键数 35 稳定、pass 数 7 稳定、`tStreak` 恒等、`renderer.autoClear` 复原、假 renderer 720 draw（120×(4+1+1)，与 R8 相同，零新 draw）。
   - 稳定性：两次 build 的 120 帧 log 逐字节相同；dirt canvas ops 相同；FINAL 源码相同。
   - `setSize` @pixelRatio 1.25：composer 2000×1125、半分辨率 anamorphic 1000×563、`uRes`、`uTexel`、depthTexture 重发全部通过。
3. **GLSL 静态编译**（glslangValidator，`#version 100` prelude）：**5/5 PASS**——`ANA_VERT 114B`、`ANA_EXTRACT_FRAG 719B (texture2D×4)`、`ANA_BLUR_FRAG 374B (×1)`、`FINAL_VERT 113B`、`FINAL_FRAG 12447B (texture2D×9 = tDiffuse×7 + tStreak×1 + uDirtTex×1)`；无 GLSL3 `texture()`、无 in/out、无动态数组下标、无不规则循环界。
4. **仓库 `tools/qa/check-js.mjs`**（沙箱副本 `src/fx/post.js + depth_ao.js`）：`ok:true`，2 文件 syntax 2/2，imports 11（1 relative resolved + 10 bare ok），cycles 0，warnings 0；`post.js` 714 行 / 531 代码 / 155 注释 / 28 空行 / 40 884 B / 9 imports / 注释密度 0.217。
5. **契约快照**（`audits/contract.json`）：返回键 6、pass 链 7/6、uniform 35 键及默认、three 状态派生值、导出面 12 项、`bloomKnobsAtCreate`。
6. **numpy R8-vs-R9 模拟**（`audits/cyber_sim.json`，20/20 PASS；同帧对比、确定种子合成夜景/日景）：

| 指标（合成夜景，uNight=1, 晴） | R8 链 | **R9 链** | 说明 |
|---|---:|---:|---|
| 显示域均值 (sRGB 0–255) | 48.715 | **43.743** | R9 更暗、更克制（−4.97） |
| 高光裁剪占比 | 4.298% | **4.245%** | 不更过曝 |
| 光条新增均值（线性，含权重） | 0.04578 | **0.02656** | **0.580×**（更细+更暗+阈值更高） |
| 光条新增峰值（线性） | 2.186 | **1.421** | 0.650× |
| 光条 σ（屏宽） | 0.05014 | **0.02802** | 0.559× → 半分辨率 48.1→26.9 px |
| 星芒峰值（线性） | 2.482 | **1.682** | 恰 0.42/0.62 = 0.677× |
| 星芒触达像素 | — | 3.62% | 保持局部 |
| 雨滴触达像素 / 可见珠数 | — | 0.394% / 11+16=27 | 幅度克制 |
| 雨滴显示域平均 |Δ| | — | 0.0225/255 | 暴雨 1.818×（权重比 1.0/0.55） |
| 日景平均 |Δ|（R9 vs R8） | — | **0.0206/255**（改变像素 1.96%，max 5.15） | 白昼权重全未动；仅 0.10 日光条在太阳高光附近变细 |
| 扫描线最坏开销（线性） | 0.01204 | 0.01204 | ≤0.015，不变 |

7. **确定性**：连续两次 `run_all.sh` 全部产物（post.js / selftest / audits / 10 张预览 PNG）sha256 **逐字节一致**（`scripts/run_all_{1,2}.log`）。
8. **预览**：10 张 `previews/r9_*.png`（见 §1）；`r9_rain_delta_x6.png` 可看到 28 颗珠子/尾迹散布全屏，`r9_rain_zoom.png` 为雨滴最多处 3× 前后对照，`r9_streak_zoom.png` 为霓虹牌 3× R8|R9 对照（条更细更淡）。

---

## 5. `main.js` 夜间 bloom 建议（本文件不写 bloom）

R8 `main.js` 现状（2567/2576/2582 行附近）：
```js
post.bloom.strength  = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel || 0) * 0.5) * (1 - st.nightF * 0.40);
post.bloom.threshold = THREE.MathUtils.lerp(6.0, 0.45, st.nightF) * (1 - stormF * 0.45);
post.bloom.radius    = THREE.MathUtils.lerp(0.28, 0.62, st.nightF);
```
**R9 建议（协调者集成时改一行）**：
```js
post.bloom.strength = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel || 0) * 0.5) * (1 - st.nightF * 0.42);
// threshold 保持 lerp(6.0, 0.45, storm 0.45 修正) = 晴夜 0.45、暴雨夜 0.2475；radius 保持 0.62
```
| 档位 `quality.bloomStrength` | R8 夜乘子 `(1−0.40)` | **R9 建议 `(1−0.42)`** | 夜 bloom.strength 变化 |
|---|---:|---:|---:|
| std 0.40 | 0.60 → 0.240 | 0.58 → **0.232** | −3.3% |
| hi 0.48 | 0.60 → 0.288 | 0.58 → **0.278** | −3.3% |
| ultra 0.55 | 0.60 → 0.330 | 0.58 → **0.319** | −3.3% |

- 配合本文件把夜间光条 0.80→0.48（−40%）、阈值 0.55→0.95、σ 0.050→0.028、星芒 0.62→0.42、色散 0.0026→0.0020，夜间"过亮发蓝 + 粗亮光条"的观感收敛主要落在 post 侧；`strength` 只再收 3.3% 是保守值。若 m14 真机扫频显示夜景仍偏亮，可把 `0.42` 提到 `0.45`（std 夜 0.220，−8.3%），无需再动 post.js。
- `threshold` 维持 `lerp(6.0, 0.45, nightF) * (1 - stormF*0.45)`（晴夜 0.45 已在 R8 就位）；`radius` 保持 `lerp(0.28, 0.62, nightF)`。
- 以上仅是建议，**`out/post.js` 没有写 `bloom.strength/threshold/radius`**（自检与 `contract.json` 钉死）。

---

## 6. 集成注意点

- **替换**：`cp .ultramath/smy2mscs2/m8/out/post.js src/fx/post.js`（整文件替换）；无需改 `main.js` / `fx/director.js` / import 图（import 与 R8 完全相同，9 条）。
- **架构行**：`docs/ARCHITECTURE.md` 第 56 行 `src/fx/post.js` 行仍是 R8 计数（578/434/118/26/32261/9/1）；集成后跑 `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md` 刷新（新实测：714 行 / 531 code / 155 comment / 28 blank / 40884 B / 9 imports）。
- **m14/m15/m16 可直接写**：`post.final.uniforms.uAnaW.value`、`.uStarW.value`、`.uRainLensW.value`（默认 1.0）；`uRainLens` 是派生值，不要写。`uCyberAna`/`uCyberStar`/`uCyberCA` 手钉语义不变（手钉时 `uAnaW`/`uStarW` 不参与）。
- **降档**：`anamorphic.enabled=false` 仍通过 `uAnaGate=0` 把已存光条清零（雨滴层不依赖 AnamorphicPass）；SSAO 关闭仍 6 pass；`setSize`/pixelRatio 逻辑不变。
- **导演模式**（`director.js` 写 uNight 0.2/0.36/0.7）：雨滴权重随之变淡（0.36 → `uRainLens≈0.14`），无须特判；`uHeat/uHotspot` 在雨滴块之前作用于 uv，无冲突。
- **自检**：`out/selftest.mjs` 与 `scripts/selftest.mjs` 同文件、路径自解析、cwd 无关；运行约 60 ms。
- **注意 `uRainLensW` 为 0 时**：`rainAmt=0`，整块跳过（零额外采样），不是仅淡出。

---

## 7. 遗留 / 未验证

- **真机 WebGL（SwiftShader）实拍未由 m8 执行**（Chrome 仅 m13/m14/m16 可用）：GLSL 经 glslangValidator ES 1.00 静态编译 + numpy 逐式模拟；真机夜景的雨珠大小/亮度、光条观感需 m16 集成后 `qa9.mjs --all` 复验。若雨珠过显/过隐，直接调 `uRainLensW`（默认 1.0，0 关；建议 0.6–1.3）；光条/星芒可调 `uAnaW`/`uStarW`（0.6–1.2），无需改代码。
- numpy 模拟的 `h12` 用 float64，GPU 用 float32 → 珠子具体落格与真机不同（只比较库存/覆盖率/幅度统计）；模拟的 bloom 为近似（frame + strength·gaussian(max(frame−thr,0))）。
- 自检条目数 146（R8 基线）→ **182**（+36 R9 项）；R8 中数值变化的若干检查名字已由 `R8 …` 改为 `R9 …`（数量与结构不变）。
- `docs/ARCHITECTURE.md` 需集成者 `--arch-write`（见 §6）。

STATUS: READY
