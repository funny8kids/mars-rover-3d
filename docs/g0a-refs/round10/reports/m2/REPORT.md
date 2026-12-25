# m2 — `wet_ground.js` v2（第十轮 · 湿地面 2.0：霓虹倒影加强 / 积水涟漪 / 落点闪烁 / 演出脉动）REPORT

> 交付物：`out/wet_ground.js`（R9 契约超集，仅依赖 `three`）、`out/selftest.mjs`（`node` 直接跑，exit 0 打印 JSON）、`scripts/glsl_validate.py`、`scripts/sim_preview.py`、`scripts/bench.mjs`、`audits/*`、`previews/*`、本 REPORT。
> 仅写本机目录 `.ultramath/smy30sq63/m2/`；未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html` 或他人目录；未启动 Chrome（m2 无 Chrome 权限）；协调者集成。

## 1. 产物清单

| 路径 | 内容 | 状态 |
|---|---|---|
| `out/wet_ground.js` | `createWetGround(scene, opts)` 单文件 ESM（含具名导出 `WET_GROUND_LIGHTS` / `WET_GROUND_BUDGET` / `WET_GROUND_SHOW_TINTS` / `default`） | ✅ 33.3 KB，`node --check` 通过 |
| `out/selftest.mjs` | Node + three 构造 + 120 帧断言（R9 全部断言 + v2 新断言） | ✅ **97 passed / 0 failed**，exit 0，末行 JSON |
| `scripts/glsl_validate.py` | 抽取 `WET_VERT`/`WET_FRAG` → `glslangValidator` ESSL 1.00 + uniform 22↔22 交叉检查 | ✅ PASS |
| `scripts/sim_preview.py` | `WET_FRAG` v2 与 R9 参考的 CPU/numpy 逐式移植（离线校准 + R9↔v2 对比） | ✅ 7 张预览 + `audits/shader_sim_stats.json`，重跑 PNG sha256 一致 |
| `scripts/bench.mjs` | `update()` / `resample()` CPU 基准 | ✅ `audits/bench.json` |
| `audits/glsl_validate.txt/.json` | GLSL 审计输出 | ✅ verdict PASS（2/2 shader，22/22 uniform） |
| `audits/selftest.txt` | selftest 完整日志 | ✅ 97/97 |
| `audits/shader_sim_stats.json` | 6 机位 + R9↔v2 同 tune 对比 + tune 扫频 + 光柱剖面 | ✅ |
| `audits/bench.json` / `audits/sha256.txt` | CPU 基准 / 产物 sha256 | ✅ |
| `previews/sim_v2_*.png`（6）+ `sim_compare_spire_r9_vs_v2.png` | CPU 着色器校准图（**非真机 WebGL 截图**，见 §5 声明） | ✅ 7 张 |

## 2. API 契约（R9 严格超集）

`createWetGround(scene, opts = {}) → { group, update, setPixelRatio, resize, dispose, counts, tune, mesh, materials, uniforms, lights, setShow }`

- **导出**：`createWetGround`、`WET_GROUND_LIGHTS`、`WET_GROUND_BUDGET`、`default` 全部保留且语义不变；新增 `WET_GROUND_SHOW_TINTS`（3 套节目色，冻结）。
- **uniform（16 → 22）**：R9 的 `uTime uLevel uNight uDusk uStorm uDay uWetness uRefl uRipple uGain uCamPos uSeed uSkyCol uDuskCol uLightA uLightC` 名称/类型/默认值全部保留；新增 `uSpread uSegment uGlint uShow uShowPhase uShowTint`（`uShow=0 uShowPhase=0`，三者 trim 默认 1，`uShowTint` 默认 A 青 `(0.18,0.80,1.00)`）。`uShow=0` 时所有演出项严格乘 0 → 基线等价。
- **返回键**：R9 的 `group update setPixelRatio resize dispose counts tune mesh materials uniforms lights` 全部保留；新增 `setShow`。
- **`tune`（3 → 7 键）**：`wetness, refl, ripple`（R9，默认 1，clamp 0..4）**保留为前 3 键**；新增 `spread`（0.4..2.5，光柱角宽）、`segment`（0..2，窗段反差，0 = R9 平滑段）、`glint`（0..3，高光/落点闪烁）、`showGain`（0..3，演出增益）；新键默认 1、非有限 → 1。`opts.tune` 只传 R9 的 3 键时新键自动 1（已断言）。
- **`counts`（17 → 23 键）**：R9 的 17 键（`grid verts tris draws activeDraws maxDraws maxTris radius lights ripples resamples pixelRatio level refl ripple wet visible`）原样保留；新增 `sparkles:1`、`spread`、`segment`、`glint`、`show`、`showPhase`（全部 finite）。`draws=1`、`tris=4608≤5000`。
- **state 读取**：仍只读 `env.state` 的 `nightF/duskF/stormF/dayF`（15 键对象不被修改）；另**可选**读取有限数值 `state.show / state.showPhase / state.showProgram`（仅该帧覆盖，非粘滞，state 缺失即回落到 setShow 源）。`camera===null` 保留上次视点；`state===null` → level 0 隐藏；`elapsed` 非有限 → dt 累加。
- **`setShow(level, phase?, program?)`**：按 m5 公告的接口实现——`level` 0..1（clamp），`phase` 任何有限数 wrap 到 `[0,1)`（m5 传 stage/4 ∈ {0,.25,.5,.75} 正好），`program` 0/1/2 或 `'A'/'B'/'C'/'cyan'/'magenta'/'white'` 或 `[r,g,b]`（最近色映射）；省略 `program` 保留当前色，省略 `phase` 保持（level≤0 时相位归 0）。`setShow` 立即写穿 uniforms/counts；`update()` 每帧重算（`uShow = clamp01(level × showGain)`）。
- `opts` 其余全部不变（`groundAt / seed / radius / offset / warp / lights / gain / tune / pixelRatio / renderOrder`）；`WET_GROUND_LIGHTS` 8 锚点表**逐值不变**（坐标/颜色/强度/角宽与 R9 相同）；`WET_GROUND_BUDGET` 原键不变，新增 `sparkleLayers:1`。

## 3. v2 改动（片元、几何不变）

几何与 R9 完全相同：相机跟随 48×48 翘曲网格（2 401 顶点 / **4 608 tris**）、`y=groundAt+0.06`、>8 m 原地重采样、r=82→102 m 淡出、`FrontSide` +Y 绕序。材质 flags 不变：`AdditiveBlending, depthWrite:false, depthTest:true, fog:false, polygonOffset(-2,-2), transparent, frustumCulled:false, renderOrder 2`。**1 draw / 4 608 tris / 0 贴图 / 0 采样器 / 0 额外 RT**。

| # | 效果 | R9 → v2 实现 |
|---|---|---|
| ① | **积水掩码更自然** | 中频八度各向异性拉伸（`p.x·0.185 / p.y·0.118`）→ 长条状水洼；新增 `micro` 微积水（高频 `f3` 0.685→0.80，×0.62，受平坦度加权）；新增 `damp` 岸线湿边环（`pond 0.375→0.455→0.575` 带）抬升薄膜与积水天空反射（`0.11+0.035·damp`，`dome + 0.12·damp`）。`puddle = max(basin, micro)`，`deep` 同样含微积水核。 |
| ② | **涟漪更自然** | 3 层世界格哈希保持（1.40/2.15/3.30 m，0.40/0.54/0.72 s）；每滴现在砸出**主环 + 内侧拖尾环**（`rad·0.58`，宽 ×0.72，权重 0.42，`(1−ph)³` 衰减，延迟 0.05→0.12 淡入），主环略细（0.050→0.020 m）；新生滴落 `glint` 更紧（330）权重 0.62；镜像光柱抖动被涟漪扰动（`wob += rip·0.008`）。涟漪总系数 0.30→0.33（默认）。 |
| ②b | **雨滴落点闪烁** | 新增 `sparkleLayer`：0.92 m 世界格、0.31 s 周期、每格 1 个抖动落点，`(1−ph)^5·smoothstep(0,0.055,ph)` 极短闪光 + `exp(−d²·520)` 亮点 + 十字星芒（`lx/lz` 2.4 cm 细线 × glow）。近场 1→9 m 全强、9→26 m 淡出；冷白 `(0.74,0.88,1.00)`；受 `uRipple`/storm/`tune.glint`/积水权重调制；权重 0.70（默认峰值 sRGB ≈ 220–231，不裁）。 |
| ③ | **霓虹倒影加强** | 8 锚点循环：角宽 `A.w × 1.25 × uSpread`（默认宽 1.25×）；剖面 `0.50·spec·(0.55+0.85·sparkN) + 0.82·core + 0.40·halo`，其中 `core=exp(−x²)`，`halo=exp(−0.11x²)`（R9 0.16，更宽 0.30→0.40 权重），`spec=core²`（≈窄 0.71× 的高光核），`sparkN=max(0,s3)³` 让高光沿径向成节点闪动（无新增 exp，`core²` 只是乘法）；径向分段 = R9 平滑双正弦 × `(1−0.45·min(seg,1))` + `0.55·seg·smoothstep(−0.5,0.3, s3+0.42·s4)` 的**建筑窗段**（`uSegment` 0 = 完全 R9 平滑段）；总系数 0.50→**0.56**；镜面权重 `mirror=(0.10+0.90·puddle)(0.75+0.25·deep)` 不变。 |
| ④ | **演出脉动** | `sh=uShow, sph=uShowPhase`：外传波带 `sWave=exp(−(fract(sph−r·0.010)−0.5)²·49)`（≈10 m 宽带 0→100 m 外传）；`sBeat=0.5+0.5·sin(2π·2·sph)`；`neon *= 1 + sh·(0.28+0.26·sBeat+0.55·sWave)`；`neon += uShowTint · sh·(0.18+0.62·sWave)·mirror·(0.05+0.92·fresR)·radial·reflLvl·0.16`。`uShow=0` 全部为 0。 |
| ⑤ | **湿沥青/天空膜** | 公式与 R9 一致（`uSkyCol/uDuskCol`、`fres`、`wetLvl`、storm ×1.20），仅叠加 ① 的 `damp` 岸线项；`uWetness` 仍控制整层膜/天空反射。 |

storm 修正、可见性公式与 R9 完全一致：`level=max(nightF,0.80·duskF)·(1−0.90·dayF)`；storm：wet ×1.20、refl ×0.70、ripple ×0.45；白昼隐藏。

## 4. 预算与实测

| 项 | 数值 |
|---|---|
| Draws / tris / 贴图 | **1 / 4 608（≤5 000）/ 0**（0 采样器、0 RT） |
| 顶点 | 2 401（49×49），索引 Uint16 4 608×3；浮点缓冲 ≈85 KB（与 R9 同） |
| Uniforms | 22（R9 16 + 新 6）；每帧写 12 标量 + 3 vec3 + 1 vec2(Vector2 原地) + 相机 copy，无对象替换 |
| `update()` CPU（含每 3 帧一次 `setShow`） | **0.00129 ms/帧**（5 000 帧均值，Node v24.24.0） |
| `resample()`（>8 m 一次，2 401 顶点 + 法线） | **0.0805 ms/次**（400 次均值） |
| 片元 ALU | 6 次 vnoise（24 hash）+ 3 涟漪 hash + 1 闪烁 hash = 28 hash（R9 27）；exp：3 glint + 1 sparkle + 8 光柱×2 = 20（R9 19）；sin：光柱 8×4=32（R9 16）→ 真机 GPU 可忽略；**SwiftShader 截图预计比 R9 慢 ~10–20%**（见 §6） |
| 确定性 | 无 `Math.random`/`Date`；同 opts 两次构建顶点/法线逐字节一致；同 120 帧两次运行日志一致；`sim_preview.py` 重跑 PNG sha256 一致 |
| sha256 | `out/wet_ground.js` `a56ba697…`（见 `audits/sha256.txt`，报告生成后若有注释改动以该文件为准） |

## 5. 审计与校准证据

### 5.1 `node --check` + selftest（`audits/selftest.txt`）
- `node --check out/wet_ground.js` → OK（`.scratch/node/bin/node v24.24.0`）。
- `node out/selftest.mjs` → **97 passed, 0 failed, exit 0**，末行 JSON：
  `{"module":"wet_ground.js","round":10,"version":"v2","passed":97,"failed":0,"checks":97,"exit":0,"uniforms":22,"tuneKeys":7,"countsKeys":23,"grid":48,"verts":2401,"tris":4608,"draws":1,"textures":0}`
- 覆盖：R9 的 70 项全部保留（静态源/仅 three/无随机；API/单 Mesh/材质 flags；2 401 顶点 `y=groundAt+0.06`（maxErr 2.3e-7）/法线单位 +Y/±110 m 范围/4 608 三角形全 +Y 绕序；8 锚点四色族；16 旧 uniform 逐一；相机 >8 m 重采样不变量；夜可见/昼隐藏/暮 level=0.72/storm wet×1.16 refl×0.76 ripple×0.56；tune 旧 3 键；`groundAt` 缺省/坏值；`opts.lights` 6/12/[]、radius/gain/seed；dispose；两次运行确定性）+ v2 新增 27 项：
  - uniform 22 键精确、新键默认中性；`setShow` 存在；
  - `tune` 7 键默认 1；`opts.tune` 只传 R9 三键时新键默认 1 且到达 uniform；
  - 120 帧 uniform 全 finite（含 6 个新 uniform）、`Object.keys(counts).length===23`、uniform 22 键恒定；
  - `setShow`：写穿（`uShow=0.75`、phase 1.25→0.25）、clamp（2.5→1）、负相位 wrap（−0.25→0.75）、省略 phase 保持、A/B/C 色映射与 `[r,g,b]` 最近色、`showGain`（0.5→uShow=0.2；0→uShow=0）、NaN/undefined 回落 0、`setShow(0,0)` 精确回基线、`state.show/showPhase/showProgram` 镜像路径 + NaN 忽略/非粘滞、dispose 后安全 no-op；
  - 新 tune 键到达 uniform/counts、非有限→1、clamp（spread 2.5 / segment 0 / glint 3）；
  - **零分配**：60 帧 `setShow+tune+camera` 变化下 uniform 对象、uCamPos/uShowTint/uLightA/uLightC、position/normal/index 属性、counts 引用全部不变；
  - 静态 shader token：`sparkleLayer` / `ring2` / `spec = core*core` / `win = smoothstep` / `micro` / `damp` / `uShow/ uShowPhase/ uShowTint/ uSpread/ uSegment/ uGlint` / `neon *= 1.0 + sh * sBoost` / `neon += uShowTint * (sh *` / `sh = clamp(uShow…)`。

### 5.2 GLSL（`scripts/glsl_validate.py` → `audits/glsl_validate.txt/.json`）
```
PASS WET_VERT   vert bytes=210    lines=8
PASS WET_FRAG   frag bytes=8352   lines=199
PASS uniform cross-check: glsl=22 js=22 missing_in_js=[] js_not_in_glsl=[]
verdict: PASS
```
ESSL 1.00 静态检查：无 `#version`/`texture()`/`in-out`；所有 `for` 上界字面量（`i<8`）；数组下标仅整数字面量/循环索引（`uLightA[i]`、`uLightC[i]`）；片元无 `attribute`；无动态长度数组；无 `pow`（`core²`、`sp³` 用乘法）。

### 5.3 CPU 着色器校准（`scripts/sim_preview.py` → `audits/shader_sim_stats.json`、`previews/sim_v2_*.png`）
> **声明**：m2 未启动 Chrome；以下为 `WET_FRAG` v2 逐式移植到 numpy 的离线校准（平地深色夜空底 `(0.008,0.010,0.016)` + 本层，480×270，fov 55°，ACES+sRGB），**不是真机 WebGL 截图**；指标为「层线性亮度」（全画面含天空 0 稀释的 mean/p99/max；B/R 为有效地面像素层均值蓝/红比；积水/涟漪/闪烁占比为有效地面像素占比）。

**A. v2 默认（tune 全 1）**

| 机位（uTime） | 层 mean / p99 / max | 积水 / 涟漪 / 闪烁占比 | 层 B/R | 场景 sRGB 中位 / p99 / max | clip>250 |
|---|---|---|---|---|---|
| `sim_v2_night_spire`（3.7 s，247°） | 0.0064 / 0.0519 / 0.4605 | 0.327 / 0.027 / 0.0015 | 3.93 | 5.9 / 65.5 / 184.3 | 0 % |
| `sim_v2_night_gate`（5.3 s，72°） | 0.0065 / 0.0507 / 0.3089 | 0.347 / 0.027 / 0.0013 | 3.43 | 5.9 / 64.2 / 179.8 | 0 % |
| `sim_v2_night_closeup`（2.1 s，低机位 247°） | 0.0093 / 0.0592 / 0.5999 | 0.189 / 0.039 / 0.0032 | 3.99 | 16.5 / 71.9 / 214.4 | 0 % |
| `sim_v2_dusk`（5.3 s，80°） | 0.0056 / 0.0375 / 0.2843 | 0.343 / 0.029 / 0.0011 | 0.80 | 6.0 / 52.5 / 174.8 | 0 % |
| `sim_v2_storm_night`（3.7 s，stormF 0.8） | 0.0067 / 0.0479 / 0.3665 | 0.327 / 0.027 / 0.0015 | 4.25 | 5.9 / 61.6 / 174.0 | 0 % |
| `sim_v2_show_spire`（show 0.95，phase 0.40，program B） | 0.0077 / 0.0663 / 0.7956 | 0.327 / 0.027 / 0.0015 | 2.62 | 5.9 / 77.0 / 212.2 | 0 % |

**B. R9 ↔ v2 同 tune 对比（R9 main.js 现用 tune `{wetness:0.40, refl:1.25, ripple:0.30}`）**

| 机位 | R9 mean / p99 / max | v2 mean / p99 / max | Δmean / Δp99 | 层 B/R R9→v2 | neon 均 lum | rippleCol 均 lum |
|---|---|---|---|---|---|---|
| night_spire | 0.0021 / 0.0178 / 0.2868 | 0.0032 / 0.0331 / 0.5405 | **1.51× / 1.86×** | 3.68 → **3.18** | 0.00120→0.00272（2.27×） | 0.00021→0.00030（1.43×） |
| night_gate | 0.0022 / 0.0192 / 0.1444 | 0.0033 / 0.0356 / 0.2603 | 1.48× / 1.86× | 3.12 → **2.46** | 0.00167→0.00340（2.04×） | 0.00020→0.00030（1.50×） |
| night_closeup | 0.0027 / 0.0172 / 0.0953 | 0.0044 / 0.0414 / 0.1965 | 1.62× / **2.41×** | 3.57 → 3.47 | 0.00035→0.00132（3.77×） | 0.00027→0.00041（1.52×，峰值 0.0395→0.175，4.4×） |
| dusk | 0.0020 / 0.0142 / 0.1134 | 0.0026 / 0.0194 / 0.1830 | 1.30× / 1.37× | 0.84 → 0.93 | 0.00076→0.00164（2.16×） | 0.00019→0.00026（1.37×） |
| storm_night | 0.0022 / 0.0181 / 0.2224 | 0.0032 / 0.0276 / 0.4174 | 1.44× / 1.52× | 4.01 → **3.55** | 0.00091→0.00207（2.27×） | 0.00012→0.00017（1.42×） |

- 积水占比（有效地面）：0.231→0.327（spire）、0.226→0.347（gate）、0.098→0.189（closeup）；微积水/岸线是主因。
- 落点闪烁占比：R9 0 → v2 0.13–0.32 % 有效地面像素（closeup 约 280 px @480×270）；层 max 仍 <0.81 线性（sRGB ≤ 220–231，clip 0 %）。
- `base` 均 lum 0.00209→0.00229（+10%），`sky` 0.00183→0.00253（+38%，来自更多积水/微积水/岸线 + `damp`）；整体层 mean 1.5×、p99 1.86× → 对应 R9 遗留「湿地面倒影/涟漪偏淡」。
- **B/R 改善**：同 tune 下 v2 层自身 B/R 全线下降（spire 3.68→3.18、gate 3.12→2.46、storm 4.01→3.55）——反射能量更多落在品红/琥珀/白柱与宽晕，且积水覆盖上升 → 对 R10「B/R ≤2.1」方向有利（整帧 B/R 仍由 m1/m7 主导）。

**C. 光柱角剖面（`column_profile`，以 R9 基础角宽 w 为单位；v2 用 1.25w×spread）**

| | 峰值（相对 R9） | 半高全宽 FWHM（相对 R9） | 2w 处亮度 | 剖面能量 |
|---|---|---|---|---|
| 中性节点（sparkN=0.10） | ×1.18 | **×1.20** | **×2.08**（宽晕） | ×1.01（×系数 1.12 = 1.13×） |
| 高光节点（sparkN=1.0） | **×1.48** | ×1.07（更窄更锐） | ×2.09 | ×1.13（×系数 1.12 = 1.27×） |

即：核心更亮（+18–48%）、半高宽 +20%、带外宽晕 2×、高光节点更窄更亮（`core²` + 脉冲节点）。

**D. tune 扫频（spire 机位，静态度量；供 m14 真机复验）**

| tune | mean | p99 | max | 层 B/R | 场景 max |
|---|---|---|---|---|---|
| 模块默认（全 1） | 0.0064 | 0.0519 | 0.4605 | 3.93 | 184.3 |
| **推荐集成（wetness .40 / refl 1.00 / ripple .50）** | 0.0031 | 0.0326 | 0.4357 | 3.31 | 180.4 |
| 保守（wetness .40 / refl 0.85 / ripple .45） | 0.0030 | 0.0290 | 0.3728 | 3.43 | 173.1 |
| 推荐 + spread 1.25 | 0.0034 | 0.0367 | 0.4430 | 3.15 | 181.2 |
| 推荐 + segment 1.4 | 0.0033 | 0.0346 | 0.5326 | 3.20 | 189.2 |
| 推荐 + glint 1.6 | 0.0031 | 0.0329 | 0.4357 | 3.30 | 180.4 |

**演出脉动（spire，程序 A/B/C，show 0.95 / phase 0.40，默认 tune，有效地面均 lum）**：无演出 0.0117 / neon 0.00218 / max 0.460 → A 青 0.0152 / neon 0.0078 / max 0.815；B 品红 0.0141 / neon 0.0059 / max 0.796；C 白热 0.0162 / neon 0.0093 / max 0.831（均 0 clip）。`uShow=0` 时全部归零，与 R9 基线逐式一致。

## 6. 集成说明（main.js / m5 / m14 / m16，协调者）

1. **替换文件即可**：把 `out/wet_ground.js` 放到 `src/fx/wet_ground.js`，现有 main.js 调用（`createWetGround(scene,{ groundAt: surfaceAt, pixelRatio, tune:{wetness:.40,refl:1.25,ripple:.30} })` + `update` + `setPixelRatio/resize`）**无需改动即可运行**：新 tune 键默认 1、`uShow` 默认 0、旧 16 uniform 与返回键不变。在该 R9 现用 tune 下，层均值约 R9 的 1.5×、p99 1.86×、峰值 0.54 线性（sRGB ≈ 211，CPU 校准 0 clip）。
2. **推荐 R10 main.js tune**（基于 §5.3 D；由 m14 真机复核后落定）：
   `tune: { wetness: 0.40, refl: 1.00, ripple: 0.50, spread: 1.00, segment: 1.00, glint: 1.00, showGain: 1.00 }`
   - `wetness .40` 保持夜空膜/天空反射不抬蓝（层 B/R 3.31 vs 3.93）；
   - `refl 1.00`（而非 R9 1.25）落在 v2 更亮更宽剖面上 → 相对 R9 实测仍 +1.5× mean / +1.8× p99，峰值 0.44 线性；
   - `ripple .50`（R9 .30）让「拖尾环 + 落点闪烁」在普通追尾机位可见（闪烁峰值 ≈ 0.44 线性）；若 m1 雨溅过密可回 0.35–0.45；
   - `spread` 1.0（真机想更宽 1.1–1.25，B/R 更暖）；`segment` 1.0（0 = R9 平滑段；1.2–1.5 更硬朗）；`glint` 1.0（0 关闪烁/高光节点）；`showGain` 1.0。
3. **m5 night_show v2**：按 m5 公告直接调用 `wetGround.setShow(level, phase, program)`（level 0..1，phase = stage/4 ∈ {0,.25,.5,.75}，program 0=A 青 / 1=B 品红 / 2=C 白热）；`setShow(0,0)` 归零即回 R9 基线。**注意 main.js 里 nightShow 与 wetGround 的 update 顺序**：`nightShow.update()` 在 `wetGround.update()` 之前已满足（nightShow 调 setShow 写穿，随后 wetGround.update 保留 setShow 源并再写同一值；env.state 无 show 键 → 不冲突）。m5 需在 createNightShow opts 传 `{ wetGround }`（或 main 在 nightShow.update 后调用也可，但 setShow 写穿已足够）。
4. **m7 post / m1 environment**：本层只读 `state` 的 4 个 F 键，不改写 state；`uSkyCol/uDuskCol`、`uLightA/uLightC`、`uGain` 仍可由 main/m14 用 `__RSB.wetGround.uniforms.*` 覆盖；`opts.lights` 可用 `megacity.anchors` 派生（8 槽，`strength=0` 关某柱）。
5. **真机调参入口**：`__RSB.wetGround.tune.{wetness,refl,ripple,spread,segment,glint,showGain}`、`__RSB.wetGround.setShow(level, phase, program)`、`__RSB.wetGround.counts`（23 键含 `show/showPhase/sparkles`）、`__RSB.neon().wet`（dev-api 已暴露 counts）。
6. **SwiftShader 提示（m13/m14/m16）**：片元比 R9 多 1 次 hash + 16 次 sin + 少量 smoothstep（无新增 exp 级联），真机 GPU 可忽略；SwiftShader 截图预计比 R9 慢 ~10–20%；如截图超时可临时 `__RSB.wetGround.tune.refl = 0.0`（仅保留膜层）或 `tune.glint = 0`，不改文件。
7. **applyQuality 重建**：仍先 `wetGround?.dispose?.()` 再创建（本模块 dispose 清理 group/geometry/material，可重复）；重建后需重新调用 `setShow`（或由 nightShow 每帧驱动）。

## 7. 与 WP 逐条对照

- ✅ 霓虹倒影加强：光柱更亮（峰值 +18–48%、总系数 0.50→0.56）、更宽（1.25× 角宽 + 宽晕 0.40/0.11，2w 处 2.08×）、分段（窗段 `win`，`uSegment` 0–2）、高光（`core²` 窄高光 + 节点脉冲）。
- ✅ 积水与涟漪更自然：各向异性长条水洼 + 微积水 + 岸线湿边；主环 + 拖尾环 + 更紧 glint + 涟漪扰动镜像。
- ✅ 雨滴落点闪烁：`sparkleLayer` 0.92 m 格十字星闪光（近场 1–26 m），`tune.glint` 可调。
- ✅ `tune` 超集：R9 3 键原序默认 1 + `spread/segment/glint/showGain`（默认 1、clamp、非有限回落、基线恢复）。
- ✅ 新 `setShow(level, phase?, program?)`（并可选读 `state.show/showPhase/showProgram`）让倒影随演出脉动：亮度波 + 外传波带 + 节目色 tint；`uShow=0` 精确基线。
- ✅ 仍 1 draw / 4 608 tris（≤5 000）/ 0 贴图；几何/材质 flags 不变。
- ✅ GLSL 全过 `/opt/math/bin/glslangValidator` ESSL 1.00（2/2 shader、22/22 uniform 交叉检查）。
- ✅ `out/selftest.mjs` node 直接跑 exit 0（97/97，打印 JSON）；确定性（无随机/无 Date、两次构建/两次运行/重跑 PNG 逐位一致）。
- ✅ R9 契约超集：导出、16 旧 uniform、返回键、tune 旧 3 键、state 4 读键（不改 state）、counts 旧 17 键、WET_GROUND_LIGHTS 8 锚点表、WET_GROUND_BUDGET 均保留。

## 8. 遗留 / 待真机确认

1. **真机观感**（与 m1 暖 key/夜雾、m7 白平衡/bloom、m1 雨溅叠加后的最终亮度/色温/条带粗细/闪烁密度）需集成后由 m14/m16 真机截图微调；本模块已留 7 个 tune 键 + `uGain` + `opts.lights`。
2. **m14 若沿用 R9 main tune（refl 1.25）**：v2 反射将比 R9 更亮（峰值 0.54 线性，sRGB ≈ 211，CPU 校准 0 clip）；若真机觉得过亮，按 §6.2 推荐调 `refl 1.0` 或降 0.85。
3. **B/R**：同 tune 下本层 B/R 已低于 R9（3.18 vs 3.68 @spire），但层本身仍偏青蓝（青塔最强）；整帧 B/R ≤2.1 依赖 m1 暖 key + m7 白平衡分色；如需本层更暖可把 `spread` 1.25（B/R 3.15）或 `opts.lights` 略提琥珀/品红柱强度。
4. **`state.show` 镜像路径**：m5 实际用 setShow 直驱（已按 m5 公告签名）；state 镜像为附带能力（非粘滞、仅单帧覆盖），不用也可。
5. **SwiftShader 帧率**：未在真机/Chrome 量化（m2 无 Chrome 权限）；预计比 R9 慢 ~10–20%，截图超时按 §6.6 临时降 tune。
6. **片元峰值**：极限叠加（show 1.0 + 白热 C + 高光节点 + 掠射积水）CPU 校准最大 0.83 线性（sRGB ≈ 220，未裁）；若真机 post 曝光/眩光叠加导致 clip，可降 `tune.showGain` 0.8 或 `tune.glint` 0.8。

## 9. 复跑命令（仓库根目录）

```bash
.scratch/node/bin/node --check .ultramath/smy30sq63/m2/out/wet_ground.js
.scratch/node/bin/node .ultramath/smy30sq63/m2/out/selftest.mjs           # 97 passed / 0 failed, exit 0, 末行 JSON
PYTHONHASHSEED=0 python3 .ultramath/smy30sq63/m2/scripts/glsl_validate.py   # verdict PASS, exit 0
PYTHONHASHSEED=0 python3 .ultramath/smy30sq63/m2/scripts/sim_preview.py     # 确定性 PNG + audits/shader_sim_stats.json
.scratch/node/bin/node .ultramath/smy30sq63/m2/scripts/bench.mjs            # CPU 基准 JSON
```

STATUS: READY
