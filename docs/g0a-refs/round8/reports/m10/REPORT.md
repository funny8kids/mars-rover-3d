# m10 — `environment.js` 夜雾调色 v2（RED STARBASE 第八轮「天穹围城」）

**结论**：`out/environment.js` 完成，可整文件替换 `src/world/environment.js`，无需改任何调用点。
公开面（构造签名 / 原型成员 / 26 个实例字段 / state 15 键）全部保留；雾密度三锚点按 WP 下调
（夜 0.00130→0.00095、暮 0.00205→0.00175、昼 0.00300→0.00280），沙暴追加项原样保留（满风暴 +0.026、
半风暴 +0.013，均 ≥0.012）；夜雾色保持靛青紫略偏深蓝；夜 hemi/amb 微调；补光夜 0.80/0.60→0.95/0.72；
`NIGHT_SKY` 抬亮 ~11 %。29 点 dayT 扫描中 **state 15 键、sun（强度/颜色/位置/目标）、moonDir、
sky.setSun 七参、fill.intensity、streetLevel/streetLights** 与原文件逐位一致（`===`）。
全部审计 PASS（selftest 83 项、numeric 0 failures、真实 sky/storm 集成 0 failures、repo check-js 0 failures）。
**STATUS: READY**。

---

## 1. 产物

| 路径 | 说明 | 大小 | sha256（前 16 位） |
|---|---|---|---|
| `out/environment.js` | **成品**，替换 `src/world/environment.js` | 19 354 B | `050c20a1a0da1f73` |
| `out/selftest.mjs` | Node+three 自测：接口/公开面/R8 目标/基线逐位对照/120 帧全有限 → exit 0 | 17 815 B | `71e1fe88a84f1a1f` |
| `scripts/numeric_table.mjs` | 29 点 dayT 前后数值表 + 逐位合同 + 锚点/沙暴/补光/调色断言（stub field/sky/renderer） | 28 308 B | `efde8354417fc8aa` |
| `scripts/baseline_r7_environment.js` | 冻结的 R7 基线副本（现 `src/world/environment.js`，sha256 `b32cf565…`），保证集成后重跑 before 列/哈希不变 | 18 584 B | `b32cf5650b911bff` |
| `scripts/integration_real_deps.mjs` | 与真实 `src/world/sky.js`（createSky）+ `src/world/storm.js`（StormField）无头集成 5 场景×40 帧 | 8 046 B | `7f95974f8c18bdb1` |
| `scripts/make_previews.py` | 由 numeric JSON 生成 3 张预览（matplotlib/Pillow，可重跑） | 6 023 B | `21447289b01da8ce` |
| `scripts/run_audit.py` | 一键审计：node --check → selftest → numeric → integration → check-js（staged+全 src）→ previews → diff → 哈希表 | 6 573 B | `0a42820d1583499c` |
| `audits/environment_numeric_table.json` | 29 点 before/after 快照 + anchors + stormCases + palette + fillChecks + dynamicSweep + determinism | 111 480 B | `1ab5d157f6af332b` |
| `audits/integration_real_deps.json` | 真实 Sky/StormField 5 场景结果 | 4 708 B | `3c89cb3485323419` |
| `audits/check_js_environment.json` | 仓库 `tools/qa/check-js.mjs` 对 out 模块（staged：environment.js+noise.js）检查 | 2 316 B | （含工具时间戳） |
| `audits/check_js_full_src.json` | 仓库 check-js 对**整棵 src**（72 文件，新 environment.js 换入）检查：ok=true，0 failures | — | （含工具时间戳） |
| `audits/environment.diff` | 相对现 `src/world/environment.js` 的 unified diff（88 行） | — | `19966b90b39bf1a5` |
| `audits/run_audit_summary.json` | 一键审计汇总（steps/selftest/hashes） | 5 688 B | `26d69ee9db668910` |
| `audits/*_console.txt` | 各命令原始输出 | — | — |
| `previews/fog_before_after.png` | 雾化比例–距离曲线（0–1200 m，夜/暮/昼 before vs after，标 110/500/820/1100 m） | 175 KB | `2ef508a8ac0ac86b` |
| `previews/palette_before_after.png` | 夜/暮/昼 5 色板 before/after 色卡（sRGB hex + ρ） | 61 KB | `fd7f8991ae0b52d6` |
| `previews/lights_before_after.png` | 满夜灯光 rig before/after 柱状（hemi/amb/fillMagenta/fillCyan） | 41 KB | `81919e37ea87d7ac` |

重跑（确定性）：
```bash
cd .ultramath/smy2ic203/m10
python3 scripts/run_audit.py        # 全流程，exit 0；两次运行全部哈希一致
```

---

## 2. 改动摘要（`out/environment.js` 相对现文件，diff 88 行）

只改文件头常量、两处灯光系数与注释；**未改任何计算公式结构、未改 `update` 的状态/太阳/月亮分支**。

1. **雾密度三锚点**（`FOG_NIGHT/FOG_DUSK/FOG_DAY`）：
   `0.00130 / 0.00205 / 0.00300` → **`0.00095 / 0.00175 / 0.00280`**。
   调度公式 `FOG_NIGHT + (FOG_DUSK-FOG_NIGHT)*duskW + (FOG_DAY-FOG_NIGHT)*dayF*(1-duskW)` 与
   `duskW = duskF*(1.35-0.35*duskF)` 原样保留。
   沙暴追加项 `column*0.015 + stormMix*0.011` **一字未动**（满风暴 +0.026、半风暴 +0.013，≥0.012）。
2. **夜雾色 `NIGHT_FOG`**：线性 `(0.040,0.036,0.122)` → **`(0.035,0.043,0.132)`**
   （sRGB `#383562` → `#353A66`；G>R 由偏品红转靛青蓝，B +8 %，色相 242.8°→235.1°，亮度 +10.8 %：
   仍是"靛青紫略偏深蓝"）。
3. **`NIGHT_SKY` 抬亮**：`(0.085,0.185,0.38)` → **`(0.095,0.205,0.415)`**（`#5277A6` → `#577DAC`，
   线性亮度 0.1778 → 0.1968，**+10.7 %**）；色相仍青蓝。`NIGHT_GROUND` 未动（仍是 `#6F3C6E`）。
4. **夜 hemi/amb 微调**：
   - `hemi.intensity` 夜项 `nightF*0.90` → **`nightF*0.96`**（满夜 2.30 → **2.36**，+2.6 %）；
   - `amb.intensity` 夜项 `nightF*0.45` → **`nightF*0.50`**（满夜 0.61 → **0.66**，+8.2 %）；
   - `AMBIENT_COOL` `(0.075,0.105,0.235)` → **`(0.070,0.110,0.250)`**（`#4D5B85` → `#4B5D89`，
     映到夜 amb 实际颜色 `#454D77` → `#42507B`，蓝更强、亮度 +5.2 %）。
   日/暮/沙暴的公式与权重未动（`hemi` 昼 1.53、`amb` 昼 0.24 与基线逐位相同）。
5. **无影霓虹补光**：`fillMagenta 0.80*rimF` → **`0.95*rimF`**；`fillCyan 0.60*rimF` → **`0.72*rimF`**
   （`rimF = max(nightF, duskF*0.5)` 不变；满夜 0.95 / 0.72，暮 0.5 倍，昼 0）。
6. 注释同步为 R8 数值/锚点（文件头 + `update` 内雾注释 + `duskW` 肩部说明）。代码行无其它改动。

---

## 3. 数值表（before → after，全部实测自 `audits/environment_numeric_table.json`）

### 3.1 雾密度与 FogExp2 雾化比例（`1−exp(−(dρ)²)`）

| 标签 | dayT | dayF / duskF / nightF | before ρ | **after ρ** | 110 m | 500 m | 820 m | 900 m | 1100 m |
|---|---|---|---|---|---|---|---|---|---|
| 夜 | 0.02 / 0.05 | 0 / 0 / 1 | 0.00130 | **0.00095** | 1.1 % | **20.2 %** | **45.5 %** | 51.9 % | **66.4 %** |
| 暮（锚点） | 0.74 | 0.149 / 1.000 / 0 | 0.00205 | **0.00175** | 3.6 % | **53.5 %** | 87.2 % | 91.6 % | 97.5 % |
| 暮（峰值） | 0.7468 | 0.038 / 1.000 / 0.082 | 0.00205 | **0.00175** | 3.6 % | 53.5 % | 87.2 % | 91.6 % | 97.5 % |
| 暮（日落） | 0.75 | 0.010 / 0.957 / 0.209 | 0.002029 | **0.001728** | 3.5 % | 52.6 % | 86.6 % | 91.1 % | 97.3 % |
| 暮（发射门） | 0.7556 | 0 / 0.725 / 0.502 | 0.001896 | **0.001586** | 3.0 % | 46.7 % | 81.6 % | 87.0 % | 95.2 % |
| 暮（hold） | 0.758 | 0 / 0.591 / 0.633 | 0.001807 | **0.001490** | 2.7 % | 42.6 % | 77.5 % | 83.5 % | 93.2 % |
| 昼（早） | 0.295 | 0.960 / 0.122 / 0 | 0.002791 | **0.002570** | 7.7 % | 80.8 % | 98.8 % | 99.5 % | 100 % |
| 昼（启动） | 0.313 | 1 / 0 / 0 | 0.00300 | **0.00280** | **9.1 %** | 85.9 % | 99.5 % | 99.8 % | 100 % |
| 昼 | 0.40 / 0.50 / 0.60 | 1 / 0 / 0 | 0.00300 | **0.00280** | 9.1 % | 85.9 % | 99.5 % | 99.8 % | 100 % |
| 昼（晚） | 0.70 | 0.997 / 0.034 / 0 | 0.002952 | **0.002747** | 8.7 % | 84.8 % | 99.4 % | 99.8 % | 100 % |

- 规格：夜 500 m **20 %** / 820 m **46 %** / 1100 m **67 %** → 实测 **20.2 % / 45.5 % / 66.4 %**
  （ρ=0.00095 精确值：`1−e^(−1.092)=66.45 %`，与 67 % 的差是四舍五入）；暮 0.00175 ✔；昼 0.00280（110 m 9.1 %）✔。
- 夜 500 m 雾化从 34.5 % → 20.2 %、820 m 从 67.9 % → 45.5 %：中环 540–660 m 巨构与 r=440 环城巨壁
  在夜雾中清晰度显著提高（仍在"透光剪影"范围，1100 m 66.4 %）。
- 暮→夜过渡带（0.7556/0.758）随 nightF 上升到 0.00159/0.00149，`duskW` 形状与 R7 相同（只随锚点整体下移）。

### 3.2 夜/暮/昼 色板与灯光 before → after（选中 dayT）

| dayT | 量 | before | **after** |
|---|---|---|---|
| 0.02 (夜) | `fog.color` | `#383562` ρ 0.00130 | **`#353A66`** ρ **0.00095** |
| | `hemi.color` (sky) | `#5277A6` | **`#577DAC`** |
| | `hemi.groundColor` | `#6F3C6E` | `#6F3C6E`（未动） |
| | `amb.color` | `#454D77` | **`#42507B`** |
| | `hemi.intensity` / `amb.intensity` | 2.30 / 0.61 | **2.36 / 0.66** |
| | `fillMagenta` / `fillCyan` | 0.80 / 0.60 | **0.95 / 0.72** |
| | `sun.color` / `sun.intensity` | `#C9E5FB` / 1.655 | 同（逐位一致） |
| 0.75 (暮) | `fog.color` | `#B3697E` ρ 0.002029 | `#B3697E` ρ **0.001728** |
| | `hemi.color` / `amb.color` | `#9E85AE` / `#AB687F` | `#9F86AF` / `#AA6880`（nightF 0.209 混合的微小差） |
| | `hemi.intensity` / `amb.intensity` | 1.5891 / 0.2547 | **1.6016 / 0.2651** |
| | 补光 (m/c) | 0.383 / 0.287 | **0.4546 / 0.3445**（0.5·rimF 比例不变） |
| 0.7556 (暮) | `fog.color` | `#946275` ρ 0.001896 | `#936376` ρ **0.001586** |
| 0.313 (昼) | `fog.color` / `hemi` / `amb` / `sun` / 补光 | `#C29D87` ρ 0.00300 / `#A0C5E2` / `#899EB3` / `#FFD4B2` 4.45 / 0/0 | **完全相同**，ρ **0.00280** |
| 0.50 (正午) | 同上 | `#C29D87` ρ 0.00300 / `#A0C5E2` / `#899EB3` / `#FFEDD7` 4.45 / 0/0 | **完全相同**，ρ **0.00280** |

### 3.3 夜雾/夜天常量（线性 RGB，THREE.Color 工作空间）

| 常量 | before | **after** | sRGB | 线性亮度 |
|---|---|---|---|---|
| `NIGHT_FOG` | (0.040, 0.036, 0.122) | **(0.035, 0.043, 0.132)** | `#383562` → **`#353A66`** | 0.0431 → 0.0477 (+10.8 %) |
| `NIGHT_SKY` | (0.085, 0.185, 0.380) | **(0.095, 0.205, 0.415)** | `#5277A6` → **`#577DAC`** | 0.1778 → 0.1968 (+10.7 %) |
| `NIGHT_GROUND` | (0.16, 0.045, 0.155) | 同 | `#6F3C6E` | — |
| `AMBIENT_COOL` | (0.075, 0.105, 0.235) | **(0.070, 0.110, 0.250)** | `#4D5B85` → **`#4B5D89`** | 0.1080 → 0.1116 (+3.3 %) |
| 夜 `amb.color`（混合后） | (0.05925, 0.07395, 0.18415) | **(0.05425, 0.07985, 0.19690)** | `#454D77` → **`#42507B`** | 0.0788 → 0.0829 (+5.2 %) |

夜雾色彩检验（脚本断言）：B>2.5R、B>2.5G、G>R、B−G=0.089>0.05 → 靛青紫略偏深蓝成立。

### 3.4 无影补光（`rimF = max(nightF, duskF*0.5)`）

| 时刻 | before (magenta / cyan) | **after (magenta / cyan)** |
|---|---|---|
| 夜 dayT 0.02（rimF=1） | 0.8000 / 0.6000 | **0.9500 / 0.7200** |
| 暮 dayT 0.75（rimF=0.4785） | 0.3828 / 0.2871 | **0.4546 / 0.3445** |
| 昼 0.313 / 正午 0.5 | 0 / 0 | 0 / 0 |

方向性不变：`dot(opposite key) = −1.0000`（品红）、`−0.7648`（青，偏 40°）；`castShadow=false`，共享 `sun.target`，
随 nightF 单调上升（0.75→0.7556→0.758→…→0.02 检查通过）。`fillMagenta/Cyan` 颜色 `#FF59CE` / `#45EAFF` 未动。

### 3.5 沙暴追加项（原样保住）

| 场景（dayT 0.02） | stormF | clear ρ | **storm ρ (R8)** | 旧 storm ρ | 追加项 after | 追加项 before | 判定 |
|---|---|---|---|---|---|---|---|
| full+view (here=1,local=1) | 1.00 | 0.00095 | **0.02695** | 0.02730 | **0.026000** | 0.026000 | 逐位同、≥0.012 ✔ |
| full-noview (viewDir=null) | 1.00 | 0.00095 | **0.02695** | 0.02730 | **0.026000** | 0.026000 | 逐位同、≥0.012 ✔ |
| half+view (here=0.5,local=0.5) | 0.50 | 0.00095 | **0.01395** | 0.01430 | **0.013000** | 0.013000 | 逐位同 ✔ |

- 风暴 `stormF / sunShade / sun.intensity` 与基线一致；`fog.color` 夜沙暴 `#654557`（旧 `#614258`，仅因新 `NIGHT_FOG` 作为 lerp 起点，dust lerp 链未改）。
- 真实 StormField 集成：peak_night `stormF 0.87`，ρ `0.0245`（追加 0.0235 ≥0.012）；front_day ρ `0.02608`。

### 3.6 逐位一致（基线 `src/world/environment.js` vs `out/environment.js`，29 点扫描）

以下全部 **`===` / JSON 全等**（差异 0）：
- `state` 15 键：`sunDir, dayF, nightF, duskF, stormF, clock, stormAmp, stormPhase, stormSpeed, stormGust,
  stormLoad, stormWindX, stormWindZ, stormEta, sunShade`（每点逐位 `===`）；
- `sun.intensity / sun.color.(r,g,b) / sun.position.(x,y,z) / sun.target.position.(x,y,z)`；
- `moonDir.(x,y,z)`；`sky.setSun(...)` 7 个实参；`fill.intensity / fill.color`；
- `streetLevel.value`、`streetLights.material.uniforms.uLight.value`；
- 昼间（dayT 0.313/0.40/0.50/0.60，dayF=1）色板/强度全部与基线相同（`fog/sun/hemi/amb` 颜色与 `hemi/amb/fill` 强度）。

---

## 4. 公开面 / 合同核对

- 构造：`new Environment(scene, sky, quality, field)` — 原签名；`update(dt, focus, elapsed, renderer, viewDir)` 返回 `this.state`。
- 原型：`constructor, update, forceNight, toggleWeather, weather`（getter）— 与基线集合完全相同。
- 实例自有字段（26 个）：原 25 个 + R7 的 `fillMagenta/fillCyan` 全部保留，**added=[]、missing=[]**
  （`scene, sky, q, field, streetLevel, streetLights, dayT, dayLength, cycleOn, dayHold, sun, hemi, amb, fill,
  fillMagenta, fillCyan, fog, pmrem, envRT, envTimer, _c, _mh, _look, sunShade, moonDir, state`）。
- `state` 键集合恰 15 个；`weather` getter + `toggleWeather()`（calm→watch→clearing）与 `forceNight()`（dayT=0.02）行为不变。
- 灯光 rig：traversal 第一盏 DirectionalLight 仍是 `sun`（dev-api `shot()` 约定）；方向光仍 4 盏常驻
  （sun+fill+fillMagenta+fillCyan，昼间补光 intensity=0，不触发着色器变体切换）；`sun.castShadow=true`；`scene.fog` 为 `FogExp2`。
- 依赖仍只有 `three` + `../utils/noise.js`；无新增 import / uniform / GLSL（本模块无着色器；GLSL 校验 N/A）。

---

## 5. 验证记录（全部本 VM 实跑；`scripts/run_audit.py` 一键复现）

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `node --check out/environment.js`；`node --check out/selftest.mjs`；`node --check scripts/*.mjs` | 全 OK |
| 自测（Node+three，120 帧） | `node out/selftest.mjs` | `{"ok":true,"checks":83,"failures":[],"baselineCompared":true}` exit 0（`audits/selftest_console.txt`） |
| 数值/合同审计 | `node scripts/numeric_table.mjs` | **M10_R8_NUMERIC_PASS**，failures 0（`audits/numeric_console.txt`） |
| 真实依赖集成 | `node scripts/integration_real_deps.mjs`（真实 createSky + StormField，5 场景×40 帧） | **M10_R8_INTEGRATION_PASS**，failures 0 |
| 仓库 check-js（staged 2 文件） | `node tools/qa/check-js.mjs --root scripts/.stage --roots src --json` | ok=true；syntax 2/2；imports 2（relative 1 resolved、bare three ok）；cycles 0；failures 0 |
| 仓库 check-js（整棵 src 72 文件，新模块换入） | `node tools/qa/check-js.mjs --root scripts/.stage_full --roots src --json` | ok=true；syntax 72/72；imports 235（178 relative resolved、57 bare ok、0 missing）；cycles 0；failures 0 |
| 120 帧动态扫描（含日→暮→夜→晨 + 变化焦点/沙暴场） | 含在 numeric_table（60 个量/帧） | 0 非有限值；ρ 0.007876–0.011381（含固定沙暴分量） |
| 确定性 | `python3 scripts/run_audit.py` 连跑两次 | `environment_numeric_table.json` `1ab5d157…`、`integration_real_deps.json` `3c89cb34…`、`run_audit_summary.json` `26d69ee9…`、`environment.diff` `19966b90…`、3 张 PNG、`out/*` 哈希两次全同 |
| 自测确定性 | selftest 内两次结果哈希 | `ee90a361ab9f8d75…` 相同 |

**集成测试表**（真实 Sky uniforms + StormField，40 帧后）：

| 场景 | clock | nightF | duskF | stormF | 雾色 / ρ | hemi / amb | sunI | fills m/c | uMoonF | uStorm |
|---|---|---|---|---|---|---|---|---|---|---|
| calm_night (0.02) | 00:28 | 1.00 | 0.00 | 0.00 | `#353A66` / **0.00095** | 2.36 / 0.66 | 1.655 | 0.95 / 0.72 | 1.000 | 0.000 |
| calm_dusk (0.75) | 18:00 | 0.21 | 0.96 | 0.00 | `#B3697E` / **0.00173** | 1.602 / 0.265 | 0.417 | 0.455 / 0.345 | 0.209 | 0.000 |
| calm_day (0.313) | 07:30 | 0.00 | 0.00 | 0.00 | `#C29D87` / **0.00280** | 1.53 / 0.24 | 4.450 | 0 / 0 | 0.000 | 0.000 |
| peak_night（pinned peak） | 00:28 | 1.00 | 0.00 | 0.87 | `#604359` / 0.02450 | 2.58 / 0.75 | 1.637 | 0.95 / 0.72 | 0.219 | 0.867 |
| front_day（pinned front） | 07:30 | 0.00 | 0.00 | 0.85 | `#B4845D` / 0.02608 | 1.78 / 0.33 | 2.169 | 0 / 0 | 0.000 | 0.854 |

**未验证**：本 VM 无 Chromium/WebGL，未做真机帧渲染与肉眼观感确认；PMREM/env 立方体块（需 WebGL）原样未改，
headless 下以 `envTimer=1e9` 跳过；`renderer.setClearColor` 由 stub 记录验证。

---

## 6. 预览（`previews/`，数据图，非渲染帧）

- `fog_before_after.png`：FogExp2 雾化比例随距离（0–1200 m）曲线，夜/暮/昼各两条（虚=before、实=after），
  标 110/500/820/1100 m 与夜 20.2/45.5/66.4 % 三个锚点 → 夜雾显著变清、暮昼同步略减。
- `palette_before_after.png`：夜/暮/昼 × 雾/主光/hemi 天/hemi 地/ambient 的 before/after 色卡（hex + 夜间 ρ）。
- `lights_before_after.png`：满夜 hemi 2.30→2.36、amb 0.61→0.66、fillMagenta 0.80→0.95、fillCyan 0.60→0.72。

---

## 7. 集成注意点

1. **落地**：`cp .ultramath/smy2ic203/m10/out/environment.js src/world/environment.js`，无需改
   `main.js / dev-api / sky.js / storm.js / post.js / megacity.js` 任何调用点。
2. **与 m9 `sky.js`**：`sky.setSun(dir, dayF*(1−0.75·skyStorm), skyStorm, elapsed, moonDir, nightF*(1−0.9·skyStorm), dayF)`
   七参逐位不变；`sky.envScene` 用法不变。m9 的新天空可无缝对接；本模块 `NIGHT_SKY #577DAC` 与 m9 抬亮后的
   青蓝地平光穹同族。
3. **与 m12 `megacity.js` / m16 合景**：夜雾 ρ 0.00130→0.00095 后，r=440 环城巨壁（距心 ~440 m，从坑内看视线 ~440–600 m）
   雾化 16–30 %；r 540–660 中环巨像（840 m 金字塔/520 m 巨拱/430 m 全息塔/巨楼）视线 600–900 m 雾化 28–52 %；
   1100 m 66 %——正好落在"能读轮廓又有空气透视"的区间，比 R7（820 m 已 68 %）清楚一大截。
4. **下游读雾密度的着色器**（`uFogDen = fog.density` 的 beams/plume/staging/rim_veil/storm，以及 main.js 的 `uFogDen`）：
   全部每帧读 `scene.fog.density`，无硬编码旧值；`main.js:1514` 发射段（met≥400 覆写 0.00037/0.00165）与
   `main.js:2449` 高度衰减 `*exp(−(agl/H)²)` 在 `env.update` 之后执行，不受影响。
5. **沙暴**：追加项原样（满 +0.026 / 半 +0.013，≥0.012）；夜沙暴雾色从 `#614258` 微移到 `#654557`（仅 NIGHT_FOG 起点变化），
   dust lerp 0.89、`STORM_NIGHT` lerp 0.55 与 `storm.js` 的 `uTint/uGlow` 未动。
6. **旋钮**（若协调者实机观感需回调）：
   - 夜雾浓度：文件头 `FOG_NIGHT`（0.00095）；暮 `FOG_DUSK`（0.00175）；昼 `FOG_DAY`（0.00280）。
   - 夜雾色：`NIGHT_FOG`；夜天/地平：`NIGHT_SKY`；环境冷蓝：`AMBIENT_COOL`。
   - 夜补光：`update` 内 `0.95 * rimF` / `0.72 * rimF`；夜 hemi/amb 增量：`nightF * 0.96` / `nightF * 0.50`。
7. **文档**：`docs/GDD/12-art-pipeline.md`、`02-living-storm.md` 等仍写旧密度 0.00130/0.00205/0.00300（R7 时已 stale，
   `check:docs` 不解析 environment.js）；属协调者文档同步范围。

---

## 8. 遗留 / 风险

- **观感未实机确认**：无 Chromium/WebGL；夜雾更清（820 m 45.5 %）、夜补光更强（+0.15/+0.12）与夜天更亮的合成观感
  需协调者真机预览确认。数值/合同侧全绿。
- **1100 m 66.4 % vs WP 写的 67 %**：ρ=0.00095 时 `1−exp(−(1100·0.00095)²)=66.45 %`，差在四舍五入；未为凑 67 % 改锚点。
- **暮→夜肩部**：dayT 0.7556/0.758 的 ρ 为 0.00159/0.00149（低于暮锚点 0.00175，因 nightF 上升），`duskW` 形状沿用 R7；
  若验收要求 0.758 仍 ≥0.0015，可把 `(1.35−0.35*duskF)` 稍抬（属口味，未擅改）。
- **`NIGHT_SKY 地平略抬亮`** 在本模块体现为 hemi 天空色（`hemi.color`；夜 `#5277A6`→`#577DAC`，+10.7 %）；
  天空穹顶本身的地平光带由 m9 `sky.js` 负责，本模块未触碰其 uniform。
- `scripts/.load/`、`scripts/.stage/`、`scripts/.stage_full/`、`scripts/.selftest_load/` 为脚本可重建的暂存副本（非交付物）。
- `audits/check_js_environment.json` / `check_js_full_src.json` 含仓库工具写入的 `generatedAt` 时间戳（每次运行不同，属工具行为）。

STATUS: READY
