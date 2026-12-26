# m9 — `wet_ground.js` v3（第十一轮 · 湿地面 3.0：烟花倒影 / 圆环克制 / 演出倒影增益）

> 交付物：`out/wet_ground.js`（R10 v2 契约超集，仅依赖 `three`）、`out/selftest.mjs`（`node` 直接跑，exit 0，末行 JSON）、`scripts/{glsl_validate.py,sim_preview.py,sim_compare.py,bench.mjs,audit_contract.mjs,parity_v2_v3.mjs,integration_probe.mjs,integration_probe_m5.mjs}`、`audits/*`、`previews/*`、本 REPORT。
> 仅写本机目录 `.ultramath/smy3piz6g/m9/`；未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html` 或他人目录；未启动 Chrome（m9 无真机预算）；协调者集成。

## 1. 产物清单

| 路径 | 内容 | 状态 |
|---|---|---|
| `out/wet_ground.js` | `createWetGround(scene, opts)` 单文件 ESM（具名导出 `WET_GROUND_LIGHTS` / `WET_GROUND_BUDGET` / `WET_GROUND_SHOW_TINTS` / **`WET_GROUND_BURST_ANCHORS`** / `default`） | ✅ 1 150 行 / 52 437 B，`node --check` OK |
| `out/selftest.mjs` | Node + three 构造 + 120 帧断言：R9 70 项 + R10 27 项全部保留 + v3 新增 51 项 | ✅ **148 passed / 0 failed**，exit 0，末行 JSON |
| `scripts/glsl_validate.py` | 抽 `WET_VERT`/`WET_FRAG` → `glslangValidator` ESSL 1.00 + uniform 28↔28 交叉 | ✅ PASS |
| `scripts/sim_preview.py` | `WET_FRAG` v3 的 CPU/numpy 逐式移植：v2↔v3 默认位级对照、ringGain/showRefl/burst 杠杆扫频、autoBurst 包络表 | ✅ `audits/shader_sim_stats.json` + `previews/sim_v3_*.png` |
| `scripts/sim_compare.py` | 2 张并排对照条（plain｜showRefl 1.8｜+burst；ring 1.0｜0.55｜0.0） | ✅ `previews/sim_compare_*.png` |
| `scripts/bench.mjs` | `update()` / `resample()` CPU 基准（R10 等价环 + R11 show/burst 环） | ✅ `audits/bench.json` |
| `scripts/audit_contract.mjs` | R10 v2（`src/fx/wet_ground.js`）↔ v3 运行时契约逐键比对 | ✅ `audits/contract_v3.json`（pass） |
| `scripts/parity_v2_v3.mjs` | R10 v2 ↔ v3 在 R10 默认下 240 帧 uniform/counts 逐位对照 | ✅ 0 diff（`audits/parity_v2_v3.txt`） |
| `scripts/integration_probe.mjs` | 真实 `m4/out/fireworks.js` + v3：`opts.fireworks` 绑定同步探针（三节目 28 s） | ✅ `audits/integration_m4.json`（pass） |
| `scripts/integration_probe_m5.mjs` | 真实 `m5/out/night_show.js v3` + 真实 m4 fireworks + v3：`setBurst` 事件同步 + 默认无烟花对照 | ✅ `audits/integration_m5.json`（pass） |
| `audits/*` | `selftest.txt`（148/148）、`glsl_validate.txt/.json`、`shader_sim_stats.json`、`bench.json`、`contract_v3.json`、`integration_m4.json`、`integration_m5.json`、`parity_v2_v3.txt`、`sha256.txt`、`previews_sha256.txt`、`sim_run.txt` | ✅ |
| `previews/*.png` | 7 张 `sim_v3_*.png` + 2 张 `sim_compare_*.png`（**CPU 着色器校准图，非真机 WebGL 截图**，见 §7 声明） | ✅ 9 张 |

## 2. API 契约（R10 v2 严格超集）

`createWetGround(scene, opts = {}) → { group, update, setShow, setBurst, setFireworks, setPixelRatio, resize, dispose, counts, tune, mesh, materials, uniforms, lights }`

- **导出**：R10 的 `createWetGround` / `WET_GROUND_LIGHTS` / `WET_GROUND_BUDGET`（含 `sparkleLayers` 等）/ `WET_GROUND_SHOW_TINTS` / `default` 全部原样保留（`audit_contract.mjs` 验证 lights 8 锚点逐值、show tints 逐值不变）；新增 `WET_GROUND_BURST_ANCHORS`（4 个冻结 `{name,x,z}`：spire/holotower/stadium/gate，供 `autoBurst` 循环）。
- **uniform（22 → 28，R10 22 键名/类型/默认值全保留）**：新增 `uRingGain`(1) `uShowRefl`(1) `uFireworkGain`(1) `uBurst`(0) `uBurstTint`(Color A 青) `uBurstDir`(Vector2 = 首 burst 锚点 x,z)。`uBurst = 0` 时片元里 ④b 整块 `if (bst > 0.0005)` 不执行 → R10 逐式等价。
- **返回键（12 → 14）**：R10 的 `group update setShow setPixelRatio resize dispose counts tune mesh materials uniforms lights` 全保留；新增 `setBurst`、`setFireworks`。
- **`tune`（7 → 12 键，前 7 键原序原默认）**：
  - 前 7 键：`wetness, refl, ripple, spread, segment, glint, showGain`（R9/R10，默认 1，原 clamp 不变）。
  - 新增：`ringGain` 0..4 默认 **1**（雨环 + 环致 wobble 的独立倍率；1 = R10）；`showRefl` 0..4 默认 **1**（R10 演出脉动/染色两式的倍率；1 = R10）；`fireworkGain` 0..4 默认 **1**（烟花倒影倍率；`uBurst=0` 时无效）；`autoBurst` 0..2 默认 **0**（自驱烟花包络，0 = 关）；`preGlow` 0..2 默认 **0**（预备窗辉光，0 = 关）。非有限值回落 1/1/1/0/0，越界 clamp。
- **`counts`（23 → 32 键）**：R10 23 键全保留原语义；新增 `ringGain, showRefl, fireworkGain, autoBurst, preGlow, pre, burst, burstX, burstZ`（全部 finite，键集构造时固定；`visible` 仍是 bool 与 R10 一致）。
- **`setShow(level, phase?, program?, pre?, burst?)`**：R10 3 参调用逐位不变（`setShow(1,0.25)`、`setShow(0.5)`、`setShow(0,0)` 与 v2 输出 JSON 相等，`audit_contract` 验证）。第 4 参 `pre`（m5 night_show 的 0..1 预备窗爬升）仅在 `tune.preGlow > 0` 时生效：`uShow = clamp01(level·showGain + pre·preGlow·(1−level))`；默认 0 → 与 R10 完全一致。第 5 参 `burst` = 数字（能量 0..1，色=当前节目色）或对象 `{energy|level|amp, x, z, color|tint|program|r,g,b}`；省略时保持当前 burst 请求，但 **`level <= 0` 时清空 burst 请求**（`setShow(0,0)` = 精确回 R10 基线）。
- **`setBurst(energy 0..1, x?, z?, tint?)`（新）**：写穿式设置烟花倒影 **脉冲**请求；`x/z` = 世界锚点（megacity x/z 约定，米），`tint` 可省（→ 当前节目色）、或 0/1/2、`'A'/'B'/'C'`、`[r,g,b]`；也接受单对象参数（字段同上）。能量以当前 `uTime` 为冲激时刻，并在后续帧按 `exp(−2.2·age)`（e 折 0.455 s）衰减——每帧调用（或像 m5 night_show v3 在每个爆点事件调用）即可持续/重新点亮倒影。`setBurst(0)` = 基线；返回当前有效 `effBurst`；dispose 后安全 no-op。
- **`setFireworks(fw)` / `opts.fireworks`（新，可选）**：绑定 m4 `fireworks.js` 实例；`update()` 读取 `fw.counts.{program,showT,activeBursts}` + `fw.events[].triples/x/z`，把当前在飞的烟花壳体映射为湿地面倒影（爆点瞬间 0.85 → `0.85·exp(−5.5·age/life)` 衰减；上升段 `0.10·(t−launch)/rise`；色=节目色；方位=事件 x/z）。未绑定 → 零行为变化（R10 逐位）。与显式 `setBurst`/`state.burst`/`autoBurst` 取 max。
- **state 读取**：仍只读 `state.nightF/duskF/stormF/dayF`（15 键对象不改写）+ 可选 `state.show / showPhase / showProgram`（R10 单帧非粘滞）；新增可选单帧非粘滞 `state.burst`（或别名 `state.firework`）0..1（该帧值不衰减）、`state.burstX/Z`、`state.burstTint`（`[r,g,b]` 或节目号）、`state.burstR/G/B`（NaN 忽略）。
- **`opts`**：R10 全部不变；新增可选 `opts.burstAnchors = [{x,z},...]`（非法/空回落默认 4 锚点）、`opts.fireworks` 与 `opts.tune.{ringGain,showRefl,fireworkGain,autoBurst,preGlow}`。
- **`WET_GROUND_BUDGET`**：原键不变（grid 48 / verts 2401 / tris 4608 / draws 1 / lights 8 / rippleLayers 3 / sparkleLayers 1 / textures 0 / maxTris 5000）；新增 `burstAnchors: 4, burstSlots: 1`。
- **几何/材质/可见性/storm 公式**：与 R10 逐字相同（48×48 翘曲网格 2 401 顶点 / 4 608 tris、`y=groundAt+0.06`、>8 m 原地重采样、r 82→102 淡出、Additive / depthWrite false / depthTest true / fog false / polygonOffset(-2,-2) / FrontSide / frustumCulled false / renderOrder 2；`level=max(nightF, 0.8·duskF)·(1−0.90·dayF)`；storm wet ×1.20 / refl ×0.70 / ripple ×0.45；白昼隐藏）。

## 3. v3 改动（片元 + JS 驱动，几何不变）

| # | 改动 | 实现 |
|---|---|---|
| ① | **雨环克制 `uRingGain`** | `rip` 在 `ripFade` 之后乘 `ringAmt = clamp(uRingGain, 0, 4)`（`rip *= ringAmt;`）。只影响 `rippleCol` 的雨环项与 `wob += rip·0.008` 的环致抖动；落点闪烁 `spark`（`uRipple × uGlint`）不受影响。`uRingGain=1` 为 R10 恒等。 |
| ② | **演出倒影增益 `uShowRefl`** | `shr = sh * clamp(uShowRefl, 0, 4)`；R10 两条 show 式改乘 `shr`：`neon *= 1 + shr·sBoost`；`neon += uShowTint·(shr·(0.18+0.62·sWave)·mirror·(0.05+0.92·fresR)·radial·reflLvl·0.16)`。`uShowRefl=1` 为 R10 恒等。 |
| ③ | **烟花爆点倒影 `uBurst`/`uBurstTint`/`uBurstDir`（× `uFireworkGain`）** | `bst = clamp(uBurst,0,1)·clamp(uFireworkGain,0,4)`；`if (bst > 0.0005)`（一致 uniform 分支，默认整块跳过，0 额外 ALU）：`bBase = bst·mirror·(0.05+0.92·fresR)·radial·reflLvl`；**a. 水洼泛光** `uBurstTint·bBase·(0.26+0.22·deep+0.30·bfront·bprof)`；**b. 爆点镜像光柱**（相机→爆点方位角，宽 `0.16 rad × spreadW`，`bprof=0.55·core²+0.62·core+0.42·halo`，`halo=exp(−0.085x²)`，镜像抖动 `wob·1.6`，`bfront=smoothstep(−0.18,0.42,cosΔθ)`）；**c. 水面闪粒**（2.4 m 世界格每格 1 抖动点，`exp(−d²·180)` × `sin(t·(4+7gh)+2πgh)³` 闪动，`0.80·(0.45+0.55·deep)`）。`uBurst=0` 为 R10 恒等。 |
| ④ | **预备窗辉光 `tune.preGlow`（默认 0）** | JS：`uShow = clamp01(effLevel·showGain + effPre·preGlow·(1−effLevel))`，用 m5 已传的第 4 参 `pre`；`preGlow=0` 时公式与 R10 完全相同。 |
| ⑤ | **自驱烟花包络 `tune.autoBurst`（默认 0）** | 当 `autoBurst>0` 且 `eff>0.0005`，按节目周期 `per = A 0.95 s / B 0.62 s / C 1.30 s`：`u=frac(t/per)`，攻击 5% 周期 + `(1−u)³` 衰减 × 舞台增益 `0.5+0.5·min(1,phase/0.75)` × `autoBurst` × `eff`；每周期按 `floor(t/per) % nAnchors` 在 `opts.burstAnchors`（默认 4 锚点）间轮换，色=节目色。与显式 burst 取 max。 |
| ⑥ | **奇偶/事件同步（`setBurst` 冲激 + `setFireworks` 绑定）** | `setBurst(energy,…)` 以当前 `uTime` 为冲激时刻，`applyShowUniforms()` 里按 `exp(−2.2·(uTime−burstTime))` 衰减（state.burst 镜像与 auto/sync 不衰减）。`setFireworks(fw)` 绑定 m4 实例后读 `counts/showT/activeBursts/events`（无分配循环 ~64 事件）把在飞壳映射为爆点冲激（0.85 峰，`exp(−5.5·age/life)` 衰减）。m5 night_show v3 已在其 `fireworkBurst` 里对每个爆点调用 `wetGround.setBurst(en, x, z, prog)`（真实 m4 x/z），因此**即使不绑定 `opts.fireworks` 也能同步**；绑定后可获得壳寿命内的连续包络（两者取 max）。 |

**默认等价证明**：`uRingGain=1` → 乘 1.0（IEEE 恒等）；`uShowRefl=1` → `shr===sh`；`uBurst=0` → 分支不进；`preGlow=0`/`autoBurst=0`/无 `setBurst`/无 `fireworks`/无 `state.burst` → JS 公式退化为 R10。两路独立证据：
- CPU 逐式移植：5 机位 `max|v3−v2| = 0.000e+00`（`audits/shader_sim_stats.json.v2_v3_parity_max_abs_diff`）；
- Node 运行期：R10 v2（`src/fx/wet_ground.js`）↔ v3 同 opts（`wetness .40 / refl 1.25 / ripple .40`）240 帧（含 setShow 0/0.85 与 storm/dusk/day 切换、相机移动重采样）22 个旧 uniform + 23 个旧 counts 逐位 `0 diff`（`audits/parity_v2_v3.txt`）；`audit_contract.mjs` 的 R10 `setShow` 探针输出 JSON 相等。

## 4. 实测数据

### 4.1 `node --check` / selftest / GLSL / 契约审计 / CPU 基准 / 真实同伴探针

| 项 | 结果 |
|---|---|
| `node --check out/wet_ground.js` | OK |
| `node out/selftest.mjs` | **148 passed / 0 failed**，exit 0，末行 JSON `{"module":"wet_ground.js","round":11,"version":"v3","passed":148,"failed":0,"checks":148,"exit":0,"uniforms":28,"tuneKeys":12,"countsKeys":32,"grid":48,"verts":2401,"tris":4608,"draws":1,"textures":0}`；两次运行日志逐字节一致 |
| 覆盖 | R9 70 项 + R10 27 项原样保留（含 2401 顶点/4608 三角 +Y 绕序/8 锚点/storm/可见性/重采样/dispose/两次构建逐字节/22 键 uniform/setShow/state.show 镜像/60 帧零分配） + v3 新增 51 项（O 契约超集与 28/12/32 键；P setBurst 数字/对象/钳制/清零/**冲激衰减 0.8→0.8·e^(−1.1) 与重武装**；Q 第 4 参 pre 与 preGlow、第 5 参 burst、setShow(0,0) 清 burst；R state.burst/firework/X/Z/Tint/RGB 镜像非粘滞且不衰减；S autoBurst 确定性/节目节奏/倍率/关断/显式优先；T 新 tune 键 live/clamp/非有限/default、opts.burstAnchors、60 帧含 5 参 setShow+setBurst+tune+state 的零分配、dispose 后安全；U setFireworks/opts.fireworks：爆点 0.85·exp(−5.5·age/life)、上升段 0.10、壳体结束/active 0 → 0、显式优先、解绑） |
| `python3 scripts/glsl_validate.py` | **PASS**：`WET_VERT` 210 B / 8 行；`WET_FRAG` 10222 B / 242 行；uniform 交叉 **glsl=28 js=28**，missing/unused 均 []；ESSL 1.00 危险项 0（无 texture()/in-out/非字面量循环上界/数组下标仅循环索引） |
| `node scripts/audit_contract.mjs` | **pass**：exports/returnKeys/uniforms/tune/counts 缺失全 []；added tune = ringGain,showRefl,fireworkGain,autoBurst,preGlow；added returnKeys = setBurst,setFireworks；R10 tune 默认全 1；新键默认中性；预算 1 draw / 4608 tris / 0 贴图；lights 8 锚点与 show tints 与 R10 逐值相同；无 Math.random/Date |
| `node scripts/bench.mjs` | R10 等价环（update + 每 3 帧 setShow 3 参）**0.00220 ms/帧**；R11 show 环（update + 5 参 setShow + setBurst + autoBurst + 每 7 帧 state.burst）**0.00400 ms/帧**；`resample()` **0.1076 ms/次**（400 次）；零对象分配（selftest 身份断言） |
| **真实 m4 fireworks 探针** `integration_probe.mjs` | 三节目 28 s（841 帧 @30 Hz，`setShow(..., showT)`+4 参 wetGround）：`burstMax 0.85/0.85/0.85`；`uBurst>0.1` 帧 495/741/455；倒影锚点 = 事件 x/z 命中 794/826/736、**miss 0**；色=节目色 tintOk；演出后 `uBurst=0`；未绑定对照组 `uBurst=0` → **pass** |
| **真实 m5 night_show v3 + m4 探针** `integration_probe_m5.mjs` | main.js 顺序（nightShow.update → fw.update → wg.update）触发 A/B/C 各 28 s（819 show 帧）：`burstMax 0.906/0.929/0.929`，show 帧均 `0.254/0.359/0.229`，锚点命中 806/819/737（**miss 0**），演出后 `restAfter 0`；**不绑定** `opts.fireworks` 的 `setBurst` 单路亦工作（B: max 0.929, rest 0）；无 fireworks 的默认 night_show 对照组 `uBurst≡0` → **pass** |
| 预算 | **1 draw / 4 608 tris（≤5 000）/ 0 贴图 / 0 采样器 / 0 额外 RT**；几何缓冲 ~85 KB 与 R9/R10 相同；片元在 `uBurst=0` 时新增 ALU ≈ 0（1 次乘 ringAmt + 1 次乘 showReflW + 1 个 uniform 分支判断）；爆点激活时 +3 exp +1 hash12 +1 sin +2 smoothstep +1 length |
| 确定性 | 无 `Math.random` / `Date`；同 opts 两次构建顶点/法线逐字节一致（selftest）；selftest 两次运行日志一致；`sim_preview.py` + `sim_compare.py` 重跑 9 张 PNG sha256 一致（`audits/previews_sha256.txt`）；sha256 清单 `audits/sha256.txt`（`out/wet_ground.js` = `c74e9f70…`） |

### 4.2 CPU 着色器校准（`scripts/sim_preview.py` → `audits/shader_sim_stats.json`、`previews/sim_v3_*.png`）

> **声明**：m9 未启动 Chrome；以下为 `WET_FRAG` v3 逐式移植到 numpy 的离线校准（平地深色夜空底 `(0.008,0.010,0.016)` + 本层，480×270，fov 55°，ACES+sRGB），**不是真机 WebGL 截图**。指标为「本层线性亮度」（全画面 mean/p99/max），B/R 为有效地面像素层均值蓝/红比。

**A. v2↔v3 默认对照（tune 全默认）**：spire/gate/closeup/dusk/storm 五机位 `max|v3−v2| = 0.000e+00`（逐像素逐通道）。

**B. R10 现行 main.js tune（`wetness .40 / refl 1.25 / ripple .40`，R11 新键中性）基线**

| 机位（uTime） | 层 mean / p99 / max | 雨环占比 | 闪烁占比 | 层 B/R | 层最大 sRGB |
|---|---|---|---|---|---|
| spire（3.7 s） | 0.0033 / 0.0352 / 0.5405 | 2.73 % | 0.15 % | 3.16 | 189.8 |
| gate（5.3 s） | 0.0034 / 0.0371 / 0.2603 | 2.69 % | 0.13 % | 2.46 | 153.1 |
| closeup（2.1 s，低机位） | 0.0045 / 0.0432 / 0.2402 | 3.90 % | 0.32 % | 3.42 | 163.8 |
| dusk（5.3 s） | 0.0026 / 0.0205 / 0.1830 | 2.89 % | 0.11 % | 0.94 | 134.7 |
| storm（stormF 0.8） | 0.0032 / 0.0281 / 0.4174 | 2.73 % | 0.15 % | 3.53 | 178.6 |

**C. `ringGain` 扫频（spire）——圆环更克制、闪烁不动**

| ringGain | 层 mean | 层 max | 层 B/R | rippleCol 均 lum（相对 1.0） | 雨环占比 | 闪烁占比 | neon 均 lum |
|---|---|---|---|---|---|---|---|
| 1.00（R10） | 0.0033 | 0.5405 | 3.161 | 0.00040（1.00×） | 2.73 % | 0.15 % | 0.00272 |
| 0.70 | 0.0032 | 0.5405 | 3.179 | 0.00029（0.73×） | 2.08 % | 0.15 % | 0.00272 |
| **0.55（推荐）** | 0.0032 | 0.5405 | 3.189 | 0.00024（**0.60×**） | 1.65 % | 0.15 % | 0.00272 |
| 0.40 | 0.0032 | 0.5405 | 3.198 | 0.00018（0.45×） | 1.16 % | 0.15 % | 0.00272 |
| 0.00 | 0.0031 | 0.5405 | 3.225 | 0.00003（0.08×） | 0.00 % | 0.15 % | 0.00272 |

→ `ringGain 0.55` 让雨环能量 −40%、环覆盖 −40%、层 B/R 略降（+0.03 更暖），闪烁/光柱/峰值完全不变；对 T/B 与 median 影响 <1%（层 mean 0.0033→0.0032）。

**D. 演出帧（show 0.95 / phase 0.40；spire 机位；爆点锚点 = stadium(−537,−310)，与视线夹角 ~7°；T=3.7 s）**

| 节目 | 变体 | 层 mean | 层 p99 | 层 max | neon 均 | burst 均 | 层最大 sRGB | clip>250 |
|---|---|---|---|---|---|---|---|---|
| A 青 | R10 show | 0.0057 | 0.0684 | 0.9836 | 0.00976 | 0 | 212.4 | 0 % |
| A 青 | showRefl 1.8 | 0.0076 | 0.1054 | 1.3382 | 0.01540 | 0 | 221.8 | 0 % |
| A 青 | showRefl 1.8 + burst 0.8 | 0.0259 | 0.3081 | 1.5673 | 0.06546 | 0.05006 | 227.8 | 0 % |
| A 青 | burst 0.8 + fireworkGain 1.6 | 0.0350 | 0.4075 | 1.3503 | 0.08986 | 0.08009 | 225.1 | 0 % |
| A 青 | burst 1.0 | 0.0286 | 0.3317 | 1.2701 | 0.07234 | 0.06257 | 222.9 | 0 % |
| A 青 | **r11_reco（ringGain .55, showRefl 1.6, burst 0.6）** | 0.0208 | 0.2470 | 1.4214 | 0.05154 | 0.03754 | 224.9 | 0 % |
| B 品红 | R10 show | 0.0049 | 0.0515 | 0.9593 | 0.00742 | 0 | 218.2 | 0 % |
| B 品红 | showRefl 1.8 | 0.0062 | 0.0752 | 1.2944 | 0.01118 | 0 | 228.8 | 0 % |
| B 品红 | showRefl 1.8 + burst 0.8 | 0.0174 | 0.2005 | 1.4350 | 0.04191 | 0.03073 | 237.1 | 0 % |
| B 品红 | **r11_reco** | 0.0142 | 0.1626 | 1.3161 | 0.03329 | 0.02305 | 234.4 | 0 % |
| C 白热 | R10 show | 0.0063 | 0.0817 | 1.0032 | 0.01164 | 0 | 219.0 | 0 % |
| C 白热 | showRefl 1.8 | 0.0087 | 0.1281 | 1.3733 | 0.01878 | 0 | 229.7 | 0 % |
| C 白热 | showRefl 1.8 + burst 0.8 | 0.0327 | 0.3941 | 1.6734 | 0.08434 | 0.06556 | 239.2 | 0 % |
| C 白热 | **r11_reco** | 0.0260 | 0.3144 | 1.5059 | 0.06617 | 0.04917 | 236.4 | 0 % |

→ 演出帧倒影能量：showRefl 1.8 单独 +33~58 %（neon 均）；再加爆点 0.8 后层 mean 为 R10 show 的 **2.9–5.2×**（A 4.5× / B 3.6× / C 5.2×），burst 分量 0.023–0.066（层 neon 同级）；推荐组合（showRefl 1.6 + burst 0.6）为 **2.2–4.1×**，层峰值 1.32–1.51 线性、本层 sRGB 最大 225–236、**clip 0 %**（留真机 post/bloom 余量）。真实 m5+m4 事件驱动时 show 帧 uBurst 均 0.25/0.36/0.23、峰 0.91–0.93（§4.1），介于上表 r11_reco(0.6) 与 burst 0.8 之间。

**E. `autoBurst` 自驱包络（JS 镜像；level 0.8 / phase 0.5 / mult 1）**

| 节目 | 周期 s | 峰值 | 谷值 | 均值 | 240 抽样内峰数 |
|---|---|---|---|---|---|
| A 青 | 0.95 | 0.567 | 0.000 | 0.155 | 15 |
| B 品红 | 0.62 | 0.546 | 0.000 | 0.142 | 23 |
| C 白热 | 1.30 | 0.551 | 0.000 | 0.136 | 11 |

## 5. 集成说明（main.js / m5 / m14 / m16，协调者）

1. **替换文件即可**：`out/wet_ground.js` → `src/fx/wet_ground.js`。R10 main.js 调用（`createWetGround(scene,{groundAt:surfaceAt,pixelRatio,tune:{wetness:.40,refl:1.25,ripple:.40}})` + `update(dt,elapsed,camera,st)` + `setPixelRatio/resize`）**零改动可跑**，且默认与 R10 逐位一致（§3 证明）；`setShow(level,phase,program,pre)` 4 参调用继续有效。
2. **推荐 R11 main.js tune（实测依据见 §4.2 C/D，待 m14 真机复核）**：
   `tune: { wetness: 0.40, refl: 1.25, ripple: 0.40, spread: 1.0, segment: 1.0, glint: 1.0, showGain: 1.0, ringGain: 0.55, showRefl: 1.6, fireworkGain: 1.0, autoBurst: 0, preGlow: 0.4 }`
   - `ringGain 0.55`：雨环 −40%、B/R 略暖；`showRefl 1.6`：演出帧倒影 +40–50 %；`preGlow 0.4` 可选（预备 3 s 微亮，默认关；嫌分心设 0）。
   - **烟花倒影同步无需 main 改线**：m5 night_show v3 的 `fireworkBurst()` 已对每个爆点调用 `wetGround.setBurst(en, x, z, prog)`（真实 m4 事件 x/z；`audits/integration_m5.json` 实测：锚点 0 miss、max 0.91–0.93、show 帧均 0.25/0.36/0.23、演出后归 0）。若 night_show 不带 fireworks（旧版/无烟花），把 `autoBurst` 设 1 即得自驱包络（A .95 / B .62 / C 1.30 s 周期，峰≈0.55）。
   - 可选连续包络：`wetGround.setFireworks(fireworks)`（或 `createWetGround(..., { fireworks })`）后，`update()` 直接读 `fireworks.counts/events` 把在飞壳体映射为 0.85 峰冲激（`exp(−5.5·age/life)`），与 `setBurst` 取 max（`audits/integration_m4.json` 实测 pass）。
3. **m5 night_show v3**：现有 `setShow(levelV, phaseV, progV, preV)` 4 参 fan-out 不变即可；其 `setBurst` 调用已对接本模块（实测 pass）。若想更细腻，可在 `fireworkBurst` 里传 `en = min(1, 1.1*power)`（现为 `power*0.75` → 0.675–1.0；本模块衰减 e 折 0.455 s）。
4. **m14 真机杠杆**（`__RSB.wetGround.tune.*`，全部运行时可写）：`ringGain`（雨环）、`showRefl`（演出倒影）、`fireworkGain`（爆点倒影）、`autoBurst`（0/1/2）、`preGlow`、以及 R10 的 `spread/segment/glint/ripple/refl/wetness`；`__RSB.wetGround.setBurst(...)` / `setShow(..., burst)` / `setFireworks(fw)`；`__RSB.wetGround.counts`（32 键含 `burst/burstX/burstZ/pre/ringGain/showRefl/fireworkGain/autoBurst/preGlow`）。
5. **m13/m16 真机断言入口**：show/烟花帧（`show_hub`、`--shot=fireworks`、`--show-program=B/C`）可对比 `__RSB.wetGround.counts.burst > 0`、`counts.show > 0`；`counts.draws === 1`、`counts.tris === 4608`、`counts.activeDraws ∈ {0,1}`、白昼 `visible === false`；湿地面仍是单 draw 单材质（`materials.wet`，无 map）。
6. **性能**：1 draw / 4 608 tris / 0 贴图；`uBurst = 0` 时片元不执行爆点分支；不新增任何材质/几何/RT/采样器 → 不改 hi/std 预算（m15 预算表里 wet_ground 仍 1/4608）。

## 6. 与 WP 逐条对照

- ✅ 烟花在湿地面倒影更醒目：uBurst 泛光 + 爆点方位镜像光柱 + 2.4 m 格闪粒；真实 m4/m5 事件驱动下 show 帧 uBurst 均 0.25/0.36/0.23、峰 0.91–0.93（锚点 0 miss）；CPU 校准爆点帧层 mean 2.2–5.2×，clip 0 %。
- ✅ 演出倒影更醒目：`showRefl`（默认 1=R10，推荐 1.6）、`preGlow`（pre 预备窗 3 s 微光，默认关）、`autoBurst` 三节目节奏（默认关）。
- ✅ 圆环更克制：`ringGain` 独立于闪烁/光柱（0.55 → rippleCol −40%、环覆盖 2.73 %→1.65 %，spark/neon/峰值不变），默认 1=R10。
- ✅ `tune` 超集：R9 3 键 + R10 4 键原序默认保留 + R11 5 键（默认中性/关）。
- ✅ R10 契约超集：导出/uniform 22→28/返回键 12→14/counts 23→32/state 读取/WET_GROUND_LIGHTS 8 锚点/SHOW_TINTS/BUDGET/setShow(level,phase,program,pre) 行为；默认位级一致（CPU 0.000e+00 + Node 240 帧 0 diff）。
- ✅ 1 draw / 4 608 tris（≤5 000）/ 0 贴图 / 无 Math.random / 无 Date / 仅 three / 零分配。
- ✅ Node selftest 148/148 exit 0；glslang ESSL 1.00 PASS（2/2，28↔28）；契约审计 PASS；真实 m4/m5 集成探针 PASS。

## 7. 未做 / 待真机确认

1. **未启动 Chrome / 未拍真机图**：m9 无真机预算；§4.2 是 CPU 逐式移植的校准（非 WebGL 截图），真机亮度/clip/B/R/T-B 影响由 m13/m14/m16 复拍裁定。
2. **真实同伴探针基于当前 m4/m5 输出**：`audits/integration_m4.json` / `integration_m5.json` 用当前 `m4/out/fireworks.js`、`m5/out/night_show.js v3` 实测（只读，不写对方目录）；若二者后续改字段（`counts.program/showT/activeBursts`、`events[].triples/x/z`、`setBurst` 调用）需以最终版重跑 `integration_probe*.mjs` 复核。未测 m5 的 `showCue('burst')`/m6 音频链路（与湿地面无关）。
3. **真机 clip 余量**：CPU 校准推荐组合层峰值 1.32–1.51 线性、本层最大 sRGB 225–236、clip 0 %；真机叠加 megacity/bloom/post 后若 show 帧 clip >1.2 %，优先降 `fireworkGain 0.8` / `showRefl 1.3`（运行时 tune，不改文件）。
4. **T/B 与 median**：本模块对六视点非 show 帧影响 <1 %（ringGain 0.55 仅改雨环），不会单独把 T/B 或 median 拉到目标；T/B 主要靠 m1/m2/m3/m7，show 帧 median 余量（R10 show_hub 37.32）足够容纳本模块实测的 +层能量（建议 m14 复拍 show_hub 确认）。
5. **m12 套件锚点**：未依赖 `mega_festival_kit.glb`；如需把发射筒位置用作 burst 锚点，可传 `opts.burstAnchors` 或在 `setBurst(x,z)` 直接用其世界坐标。

## 8. 复跑命令（仓库根目录）

```bash
NODE=.scratch/node/bin/node
$NODE --check .ultramath/smy3piz6g/m9/out/wet_ground.js
$NODE .ultramath/smy3piz6g/m9/out/selftest.mjs                    # 148 passed / 0 failed, exit 0, 末行 JSON
$NODE .ultramath/smy3piz6g/m9/scripts/audit_contract.mjs          # R10↔v3 契约审计 PASS (audits/contract_v3.json)
$NODE .ultramath/smy3piz6g/m9/scripts/parity_v2_v3.mjs            # R10 v2↔v3 240 帧 0 diff
$NODE .ultramath/smy3piz6g/m9/scripts/bench.mjs                   # CPU 基准 JSON
$NODE .ultramath/smy3piz6g/m9/scripts/integration_probe.mjs       # 真实 m4 fireworks 同步探针 PASS
$NODE .ultramath/smy3piz6g/m9/scripts/integration_probe_m5.mjs    # 真实 m5 night_show v3 + m4 探针 PASS
PYTHONHASHSEED=0 python3 .ultramath/smy3piz6g/m9/scripts/glsl_validate.py   # verdict PASS (28↔28)
PYTHONHASHSEED=0 python3 .ultramath/smy3piz6g/m9/scripts/sim_preview.py     # CPU 校准 + audits/shader_sim_stats.json
PYTHONHASHSEED=0 python3 .ultramath/smy3piz6g/m9/scripts/sim_compare.py     # 2 张并排对照条
```

STATUS: READY
