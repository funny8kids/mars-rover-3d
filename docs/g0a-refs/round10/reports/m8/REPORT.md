# m8 — `neon_life.js` v4（RED STARBASE 第十轮「雨夜盛典 · 观感收口与升级优化」）

**结论：交付完成。** `out/neon_life.js` 是 `src/fx/neon_life.js`（R9 v3，sha256 `6029df87…75b`）的整文件替换件：
R9 的导出 / 方法 / 字段 / uniform 名 / tune 4 键 / counts 键与数值 / lane·anchor·mount 布局**逐位保留**；
新增演出 2.0 响应（A 青潮 / B 品红风暴 / C 白热终章 三节目颜色+节奏+3 s 预演）、车流/探照灯画质 LOD、
22 键零分配 `stats`。**未改动的 R9 selftest（2007 checks）与 R8 selftest 直接跑在 v4 上全部通过**，
v4 selftest 2317 checks exit 0，8 段 GLSL 全部 glslangValidator ESSL 1.00 PASS，一键审计 14/14 PASS；
m15 `verify_round10.py` 成员模式对 m8 行 10/10 PASS、0 warning。

---

## 1. 产物

| 文件 | 说明 | 字节 | sha256 |
|---|---|---|---|
| `out/neon_life.js` | **成品**：替换 `src/fx/neon_life.js`（R9 基线 68,000 B，未改动，sha `6029df87…75b`） | 87,351 | `0e5e2987448bf342dbb7588016352531a31430c6d29699c4632b3191d3a66ffa` |
| `out/selftest.mjs` | Node + three r169 自测：保留 R9 selftest A–N 原样 + 新增 O–S（R10），**2317 checks**（`--expose-gc` 2319），exit 0 | 81,446 | `e3d89277b544dad3ada9254e801746d6a4c124775109da19264d11db5eb0d594` |
| `scripts/build_neon_life_v4.py` | 由 R9 基线做 **12 处精确单次替换 + 5 段 shader 整块替换** 生成 `out/neon_life.js`（先校验基线 sha；锚点匹配数 ≠ 1 即失败；重跑两次 sha 一致） | 40,289 | `b74c1f5da081c97c…` |
| `scripts/build_selftest_v4.py` | 由 R9 selftest（sha 校验）追加 O–S 节 + 改 header/import/tag 生成 `out/selftest.mjs`（两次构建 sha 一致） | 35,419 | `fa3038f641b22ea6…` |
| `scripts/validate_glsl.py` | 抽取 8 段 GLSL，three r169 前缀 + `#version 100` 交 `/opt/math/bin/glslangValidator`（ESSL 1.00），并核对 R10 新 uniform 声明 + shader 调色板常量 → `audits/glsl_validate.json/.txt` | 5,490 | `b3c47f3fe0212066…` |
| `scripts/show_math_v4.py` | **从成品源码反解** SHOW_PROGRAMS + 19 条 GLSL 表达式，独立求值：调色板 == 表、静止恒等 1.0/0.0、节奏表、各节目/预演增益 → `audits/show_math.json`（13 checks） | 12,553 | `56f8c1bcf4eb7d89…` |
| `scripts/show2_probe.mjs` | 实测表：program×level 矩阵、pre 三种通道、LOD 13 行、stats 白天/夜间 → `audits/show2_probe.json` | 6,598 | `65f5b5f21549449d…` |
| `scripts/contract_probe.mjs` | 运行时契约超集探针：v4 vs `docs/g0a-refs/round9/modules/neon_life.js`（导出/返回键/tune/counts/uniform/group）→ `audits/contract_probe.json` | 6,056 | `9fb5883cc2ce65a3…` |
| `scripts/integration_m5_probe.mjs` | 用 **m5 已交付的 night_show.js v2** 驱动 v4 端到端（`setShow(level,phase,program,pre)`）→ `audits/integration_m5.json` | 7,212 | `71fc47f5f716337e…` |
| `scripts/run_audit.py` | 一键审计（14 步）→ `audits/run_audit.json` + `selftest*.txt` + `r9_selftest_on_v4.txt` + `r8_selftest_on_v4.txt` | 8,600 | `b580c508ad1ba998…` |
| `audits/` | `run_audit.json` `selftest.txt` `selftest_expose_gc.txt` `glsl_validate.json/.txt` `show_math.json` `show2_probe.json` `contract_probe.json` `integration_m5.json` `r8_selftest_on_v4.txt` `r9_selftest_on_v4.txt` `m15_verify_r10_member.json` `m15_verify_r10_stdout.txt` | — | — |

改幅：基线 1383 行 → 成品 1739 行（+356 行，全部是新增语义；R9 行为未删）。预览：本模块是叠加 shader 层
（4 draws，无独立场景），WP 不要求预览图；Chrome 本轮仅 m13/m14/m16 可启动，视觉确认由集成后真机实拍（见 §10）。

---

## 2. 方法（`out/neon_life.js` 相对 R9 基线）

| # | 位置 | 改动 |
|---|---|---|
| 1 | 文件头 | 追加 R10 v4 说明（保留 R9/R8 注释） |
| 2 | `SHOW_PROGRAMS`（新导出，冻结） | 3 节目表：`A/cyan_tide` 青潮、`B/magenta_storm` 品红风暴、`C/white_finale` 白热终章（primary/secondary 颜色 + rate） |
| 3–7 | 模块级解析器 | `parseShowProgram`（0/1/2、'A'/'B'/'C'、cyan/magenta/white、表 key、对象）、`preSecondsToRamp`（秒→ramp）、`preArgToRamp`（0..1 ramp / >1 秒） |
| 8 | `TRAFFIC_FS` | +`uTime,uProgram,uShowRate,uPre`；`progTint` 混色；`hot` 增益；`beat` 节奏；`amt` 预演混色 |
| 9 | `BEACON_VS` | +`uProgram,uShowRate,uPre`；波速×(1+uShowRate)；`preWave` 预演追逐 +10 % base；`hot` +25 %；`vCol` 节目混色 |
| 10 | `BEAM_VS` | +`uShowRate`；摆相 `sw = uTime*0.16*(1+uShowRate)+aPhase` |
| 11 | `BEAM_FS` | +`uProgram,uPre`；`gain *= (1+0.16uPre)(1+0.25·hot·uShow)`；节目混色 |
| 12 | `PILLAR_FS` | +`uProgram,uShowRate,uPre`；c0/c1/底辉节目混色；`pulseR` 变频（mix 权重 = clamp(|uShowRate|·4)）；`gain *= (1+0.15uPre)(1+0.35·hot·uShow)` |
| 13–16 | 4 个 ShaderMaterial uniforms | 每个 +`uProgram, uShowRate, uPre`（初始 0；旧 uniform 全保留） |
| 17 | 状态块 | `showProgram, showPre` + `envRef`；`setShow(level, phase, program, pre)`（兼容 R9 2 参 + 对象形式）；`setProgram(program, pre)`；`show()` 快照加 program/pre |
| 18 | LOD + stats 块（counts 后） | `LOD_TIERS/LOD_FRAC/LOD_BEAMS`、`arcCumCars`、`trafficCut`、`stats`(22 键)、`applyLOD`、初始 tier 推断（opts.quality/tier/lod → density） |
| 19 | `update()` | 读 `state.level/program/pre` 与 `opts.env.pre/program`；写 12 个新 uniform；写 stats 标量（零分配） |
| 20 | `setQuality` + `setLOD` | 字符串档位切 LOD（保留 R9 'std' pixel 夹取）；新 `setLOD(0/1/2 或档名)` |
| 21 | 返回对象 | +`setProgram, setLOD, stats`（其余 R9 键不变；`counts` **逐字节相同**） |

**未改**：所有 R9 既有代码（赛道候选/障碍/航标与炮位布局、车辆/光束/天柱几何与缓冲、动态母舰/静态母舰、holo 广告牌呼吸、`tune` 4 键顺序 `beam,pillar,traffic,beacon`、`counts` 键与数值、`group.userData.round = 8`、`rsbNoMerge = true`、`dispose`）。`Math.random`/`Date` 出现 0 次。

---

## 3. 演出 2.0 响应

### 3.1 三节目表（`SHOW_PROGRAMS`，shader 内混色链常量与之逐项一致，`show_math_v4.py` 反解核对）

| 节目 | primary（主色） | secondary（副色） | rate | 节奏（满 level） | 特有效果 |
|---|---|---|---|---|---|
| **A 青潮** `cyan_tide` | (0.10, 0.86, 1.00) | (0.48, 0.97, 1.00) | 1.00 | = R9 节奏（beat 1.0 Hz / 波 2.4 rad·s⁻¹ / 柱脉冲 3.0 Hz / 摆 0.16 rad·s⁻¹） | 与 R9 show **uniform 完全一致**（uProgram=0, uShowRate=0） |
| **B 品红风暴** `magenta_storm` | (1.00, 0.16, 0.72) | (1.00, 0.28, 0.34) | 1.50 | 双倍速（1.5 Hz / 3.6 rad·s⁻¹ / 4.5 Hz / 0.24 rad·s⁻¹） | `uShowRate → +0.5·level` |
| **C 白热终章** `white_finale` | (1.00, 0.93, 0.80) | (1.00, 0.62, 0.26) | 0.75 | 慢涌（0.75 Hz / 1.8 rad·s⁻¹ / 2.25 Hz / 0.12 rad·s⁻¹） | `uShowRate → −0.25·level`；`hot=1` 增益：traffic/beacon/beam ×1.25、pillar ×1.35 |

`hot = clamp(uProgram − 1, 0, 1)`（selftest R：0/0/1）。C 满 level 实测增益（`show_math.json`）：
traffic 1.35×1.25=**1.6875**、beam 1.9×1.25=**2.375**、pillar 均值 2.2×1.35=**2.97**、beacon base 1.45×1.25=**1.8125**+波；
A/B 与 R9 相同（1.35 / 1.9 / 2.2 / 1.45）。

### 3.2 新增 uniform（全部 **标量 float**，静止时**恰好 0**，因此 R9/R8 基线 uniform 逐位一致）

每个材质 +3：`uProgram`（0/1/2 调色板索引，静止 0）、`uShowRate`（节奏增量，speed=1+uShowRate，静止 0）、`uPre`（0..1 预演 ramp，静止 0）。
共 12 个 float。`show2_probe.json` 实测矩阵（`update()` 后）：

| program | level | uProgram | uShowRate | stats.rate |
|---|---|---|---|---|
| A (0) | 0 → 1 | 0（恒 0，静止） | 0 | 1.0 |
| B (1) | 0.25 / 0.5 / 0.75 / 1 | 1 | 0.125 / 0.25 / 0.375 / 0.5 | 1.125 … 1.5 |
| C (2) | 0.25 / 0.5 / 0.75 / 1 | 2 | −0.0625 / −0.125 / −0.1875 / −0.25 | 0.9375 … 0.75 |
| C 节目结束后 `setShow(0,0)` | 0 | **0** | **0** | 1.0（uPre 0） |

静止恒等（`show_math.json` rest 项）：traffic gain `1.0+0.35·uShow`=1 × `(1+0.10uPre+0.25·hot·uShow)`=1，beat=1，
amt=0；beacon `vBlink=base`（R9 原句保留）×1 + `uPre·0.22·pow(preWave,6)`=0；beam gain=1、sw 相移 0；pillar gain=1、
pulse mix 权重 0（rate=0 时 `pulseR≡pulse`，节目 A 的 3 Hz 脉冲与 R9 逐式相同）。

### 3.3 驱动通道（全部可选，互不冲突；m5 已交付 v2 用第 1 条，**零接线即可**）

1. **`setShow(level, phase, program, pre)`** — m5 night_show v2 现成调用（`setShow(0, phase, upcoming, ramp)` 预演帧 + `setShow(level, phase, program, 0)` 演出帧 + `setShow(0, 0, prog, 0)` 收尾）。
   `program` 接受 0/1/2、'A'/'B'/'C'、'cyan'/'magenta'/'white'、`cyan_tide` 等 key、对象；非法值保留上一个节目。`pre` 4 参数接受 0..1 ramp（m5 传的是 ramp）或 >1 视为 3 s 窗内剩余秒数。
2. **`setProgram(program, pre)`**（新返回键）— 不改 level 单独设节目/预演。
3. **`update(dt, elapsed, camera, state)`** — 若 state 带 `level`/`program`/`pre`（m5 `state` 形：level 0..1、program 0..2、pre 为 3 s 窗**剩余秒数** 0..3）则直接吃；`env.state` 15 键不含这些字段 → 默认无影响。
4. **`opts.env`** — 若把 `env` 传给 `createNeonLife`，读取 night_show 镜像的 `env.pre`（秒）/ `env.program`（m5 同时镜像 `env.show`/`env.showPhase`，不断言）。当前 m5 走通道 1，**不需要**这步接线。

### 3.4 3 s 预演（开演前 3 s）

m5 在窗口内每帧调 `setShow(0, 0, upcomingProgram, ramp=1−pre/3)`：`uShow` 保持 0（R9 消费者基线不变），
`uPre→ramp`，`uShowRate→0.35·ramp`，`uProgram=upcoming`（ramp=0 那帧门控回 0）。shader 预演效果（pre=1）：
beacon base +10 % + 单臂 `preWave⁶` 追逐（峰值 +0.22）、traffic +10 %、beam +16 %、pillar +15 % 且脉冲变频，
四层颜色向节目色混 30 %（`amt=0.30·uPre`）。实测 ramp 表（`show2_probe.json`）：
arg 0.25/0.5/1 → uPre 0.25/0.5/1，rate 0.0875/0.175/0.35；arg 2.25/1.5/0.75（秒）→ 0.25/0.5/0.75；
state.pre 3/2.25/1.5/0.75/0 → uPre 0/0.25/0.5/0.75/0。

### 3.5 与 m5 已交付 `night_show.js` v2 端到端实测（`audits/integration_m5.json`）

420 s、30 Hz 驱动（天然调度，无手动触发）：**4 场 / 4 scheduled / 4 completed**，programA 2（cycle 0、3）、B 1、C 1；
3 s 预演窗 4 个、**360 帧**预演采样，`uPre` 与 m5 ramp 误差 0 帧（uPre/uProgram/uShow 误差均 0），preMaxUPre **0.989**；
演出中 `uProgram == state.program` 全程成立；A 节目 uShowRate 恒 0、B 峰值 +0.4999、C 谷值 −0.2495；
演出外 9240 帧静止帧 `uShow/uPre/uShowRate/uProgram` 全 0；`trigger(1)` 手动触发 → uProgram 1 + uShow>0 + rate>0 ✓；
`show.dispose()` 后回基线 ✓。

---

## 4. 车流 / 探照灯画质 LOD（`drawRange` only；几何、索引、counts 不变）

规则：`ultra|hi → lod 0` 全量；`std → lod 1` 62 % 车（按 arc 边界整弧裁尾：先丢外圈 ring-690/760/fallback）+ 12 道光束；
`low → lod 2` 38 % 车 + 8 道光束。beacon 各档 1 draw/≤60 点不裁（比裁动态母舰座位更划算）。初始 tier：
`opts.quality`/`opts.tier`/`opts.lod` 优先，否则由 main.js 现有 `density` 推断（≤0.60 → std，≥0.95 → ultra，其余 hi）——
**main.js std 档 density 0.55 无需任何接线即落到 LOD 1**。运行时：`setQuality('std'|'hi'|'ultra'|'low')`（保留 R9 `'std'` pixelRatio≤1 夹取与数值=pixelRatio 语义）+ 新 `setLOD(0|1|2|'std'|'hi'|'ultra'|'low')`。

实测（`audits/show2_probe.json`，13 行，节选）：

| 配置 | lod/tier | cars→drawn | arcs | beams | tris→drawn | traffic/beam drawRange |
|---|---|---|---|---|---|---|
| density 1.0 | 0 ultra | 480→480 (100 %) | 26/26 | 18/18 | 2960→2960 (100 %) | 2880 / 2160 |
| density 0.8（hi 默认） | 0 hi | 384→384 (100 %) | 26/26 | 18/18 | 2768→2768 (100 %) | 2304 / 2160 |
| **density 0.55（main std）** | **1 std** | **264→162 (61.4 %)** | **15/26** | **12/18** | **2528→2084 (82.4 %)** | **972 / 1440** |
| density 0.8 + quality std | 1 std | 384→235 (61.2 %) | 15/26 | 12/18 | 2768→2230 (80.6 %) | 1410 / 1440 |
| density 1.0 + quality std | 1 std | 480→294 (61.3 %) | 15/26 | 12/18 | 2960→2348 (79.3 %) | 1764 / 1440 |
| density 0.8 + tier low / lod 2 | 2 low | 384→115 (29.9 %) | 7/26 | 8/18 | 2768→1830 (66.1 %) | 690 / 960 |
| density 0.55 + quality hi | 0 hi | 264→264 | 26/26 | 18/18 | 2528→2528 | 1584 / 2160 |
| density 0.2（下限） | 1 std | 120→72 (60.0 %) | 15/26 | 12/18 | 2240→1904 (85.0 %) | 432 / 1440 |

`drawRange.count` 精确 = `carsDrawn*6` / `beamsDrawn*20*6`；`trisDrawn = trafficTrisDrawn(carsDrawn×2) + beamTrisDrawn(beamsDrawn×40) + pillarTris(1280)`；
`counts`/`counts.tris` 仍为几何总量（R9 相同）。LOD 0 时 `drawRange` 回到全量且 `trisDrawn == tris`。

---

## 5. 性能 stats（新返回键 `stats`，22 键、身份与键集稳定、零分配）

`tier, lod, pixelRatio, draws, drawsActive, cars, carsDrawn, arcs, arcsDrawn, beams, beamsDrawn, beacons, tris, trisDrawn, trafficTrisDrawn, beamTrisDrawn, frames, program, pre, show, phase, rate`

- `draws` = 4（= counts.draws，R9 不变）；`drawsActive` 每帧按可见性：夜间 4、白天 2（只 traffic+beacons）。
- `frames` 每次 `update()` +1（20 000 帧后 = 20300）；`pixelRatio` 跟随 setter；`program/pre/show/phase/rate` 反映当帧实际 uniform 值（program 为门控后的有效值，静止 0）。
- 只在 `update()` / `applyLOD()` 写标量；`stats` 对象引用与键集在 20 000 帧（含 setShow 3 参/4 参、setLOD 切换、state 驱动）后不变。

---

## 6. 契约超集（`audits/contract_probe.json`，v4 vs `docs/g0a-refs/round9/modules/neon_life.js`，同 opts density 0.8 / pixelRatio 1.25）

- 导出：R9 `SHADERS, createNeonLife, default` ⊂ v4 `+ SHOW_PROGRAMS`。
- 返回键：R9 17 键全在；v4 20 键，新增 `setLOD, setProgram, stats`。
- `tune`：**恰好** R9 4 键 `beam, pillar, traffic, beacon`（顺序一致），默认全 1（m15 硬检项）。
- `counts`：键集相同、`JSON.stringify` 逐字节相同（v4 与 R9 实跑对比）。
- uniform：4 材质共享键全等 + 每材质新增 `uPre, uProgram, uShowRate`，静止值全 0；R9 uniform token 7 个全在（+uPre/uProgram/uShowRate → 10 个）。
- `SHADERS` 键相同（8 段），`group.children` 顺序/名称相同，`rsbNoMerge`/`round=8` 保留。
- `show()`：`{level, phase}` 保留，新增 `program, pre`。

**基线兼容铁证**：未改动的 **R9 selftest（`smy2mscs2/m9/out/selftest.mjs`）跑在 v4 上 `ok:true, 2007 checks`**
（含其 I 节与 R8 模块 120 帧 uniform 零差、J 节 show→reset 零差、M 节公式反解）；未改动的 **R8 selftest（m13）`ok:true`**。
m15 `verify_round10.py` 成员模式 m8 行：exists/node_check/selftest/exports/uniforms/contract/essl/runtime_exports/
runtime_fields/runtime_contract **10/10 PASS，warning 0**（`audits/m15_verify_r10_member.json`）。

---

## 7. 审计结果（`PYTHONHASHSEED=0 python3 scripts/run_audit.py` → 14/14 PASS，exit 0）

| 步骤 | 结果 |
|---|---|
| 基线 sha（src 与 R9 参考件） | PASS `6029df87e19a75d0…`（R9 基线未改动） |
| build ×2 | PASS `out/neon_life.js` `0e5e2987…` == 自身；`out/selftest.mjs` `e3d89277…` == 自身 |
| `node --check` ×2 | PASS |
| `node out/selftest.mjs` | PASS `{"selftest":"neon_life_v4","ok":true,"fails":0,"checks":2317}` |
| `node --expose-gc out/selftest.mjs` | PASS `checks:2319`（20 000 帧节目/预演/LOD 混合驱动：堆增长 **−21,728 B**，限 400 KiB） |
| glslangValidator ESSL 1.00 | PASS **8/8**（TRAFFIC_VS 1351 / TRAFFIC_FS 1380 / BEACON_VS 1919 / BEACON_FS 336 / BEAM_VS 1244 / BEAM_FS 1007 / PILLAR_VS 616 / PILLAR_FS 1941 B；无 GLSL3 构造；R10 uniform/调色板在对应 shader） |
| `show_math_v4.py` | PASS 13/13（调色板==表、静止恒等、节奏表、增益/预演表） |
| `show2_probe.mjs` | PASS（program×level 矩阵、pre 三通道、LOD 13 行、stats） |
| `contract_probe.mjs` | PASS（§6） |
| **未改 R9 selftest 跑在 v4** | PASS `{"selftest":"neon_life_v3","ok":true,"fails":0,"checks":2007}` |
| **未改 R8 selftest 跑在 v4** | PASS `{"selftest":"neon_life_v2","ok":true}` |
| m5 night_show v2 集成 | PASS（§3.5） |

v4 `out/selftest.mjs` 分节：A–N = R9 原版各节原样（默认布局/density/plan/custom anchors/plan8/确定性/wiring/setShow 120 帧/
R8 等价/恢复/tune/安全/公式/确定性+分配）；**O** 节目表+selector+setProgram+对象形+预演+state/env 驱动+90 帧三节目扫描；
**P** LOD（tier/推断/覆盖/drawRange/trisDrawn/stats 身份与 22 键/drawsActive 昼夜）；**Q** R9 参考模块等价（休息 120 帧 uniform 零差、
演出 120 帧 R9 legacy uniform 零差、节目 B/C+预演 90 轮复位全零差、buffers/lanes/anchors/layout/counts 全等）；
**R** 调色板常量反解、rest 恒等、rate/pre/hot 表达式求值；**S** 节目/预演/LOD 两实例 240 帧全等 + 20 000 帧零分配。

---

## 8. 预算 / 性能增量（相对 R9）

| 项 | R9 | R10 v4 | 增量 |
|---|---|---|---|
| draws | 4 | **4** | 0（无新 mesh/pass） |
| tris（几何总量，density 1.0 / 0.8 / 0.55） | 2960 / 2768 / 2528 | **同左** | 0（`counts` 逐字节同 R9） |
| 实际绘制 tris（std density 0.55，LOD1） | 2528 | **2084**（−17.6 %） | 车 528→324、束 720→480 |
| 实际绘制 tris（hi density 0.8 + tier low） | 2768 | **1830**（−33.9 %） | 车 768→230、束 720→320 |
| 几何/索引/贴图 | — | 完全未变（Q 节逐字节相等） | 0 |
| uniform | 4 材质共 15 float + 1 vec3 | 27 float + 1 vec3 | +12 float（每材质 +uProgram/uShowRate/uPre） |
| 片元/顶点 ALU | — | 每层 +progTint（3 mix）+ hot/amt/beat/rate 若干标量；仅在 uShow/uPre>0 时有可见差异（静止恒等） | 可忽略 |
| CPU `update()` | 标量 + uniform 写 + 动态点 | +state 读取（可选）+ 12 uniform 写 + 8 stats 标量写；稳态零分配（20k 帧堆 −21.7 KB） | ~0 |
| 显存 | — | 0 新缓冲/0 贴图 | 0 |
| std / hi 档 | density 0.55 / 0.8 | 增 LOD1（std 自动）/ LOD0（hi） | LOD1 车 −38.6 %、束 −33 % |

---

## 9. 集成说明（协调者）

1. **替换**：`cp .ultramath/smy30sq63/m8/out/neon_life.js src/fx/neon_life.js`（整文件替换，无需其它改动）。
2. **无需接线即可工作**：m5 已交付的 `night_show.js` v2 调 `neonLife.setShow(level, phase, program, pre)`（4 参）→ 三节目颜色/节奏/3 s 预演全部生效（§3.5 已用 m5 真件验证）。不接演出时静止 uniform 全 0，画面 = R9/R8 基线。
3. **可选 1 token**：在 `main.js selectTier(k)` 里 `skyHolo?.setQuality?.(k);` 旁加 `neonLife?.setQuality?.(k);`（初始档位已由 density 推断，不加也能在启动时得到 std=LOD1；加上后运行时切档也会切 LOD）。
4. **调参/探针**：`src/core/dev-api.js` 已暴露 `__RSB.neonLife` → `__RSB.neonLife.show()`（`{level,phase,program,pre}`）、`.stats`、`.setLOD(1)`、`.setProgram('B')`、`.tune.*`；场景内 `getObjectByName('neon-life').children[0..3]` 依次 traffic/beacons/searchlights/pillar。
5. **不要整体替换 `life.tune` 引用**（字段原地修改才生效，同 R9）；`tune` 4 键语义不变。

---

## 10. 遗留 / 未做

- **无真机 WebGL 截图**：Chrome 本轮仅 m13/m14/m16 可启动，未启动浏览器；验证为 Node+three 运行期（uniform/矩阵/LOD/drawRange/零分配）+ glslangValidator ESSL 1.00 + 从成品源码反解的数值表 + m5 真件集成。视觉确认待集成后由 m13/m14/m16 实拍（建议看：夜场 show_hub 三节目轮换颜色/预演前 3 s 航标追逐、std 档车流/探照灯 LOD 外观）。
- **`main.js selectTier` 尚未调用 `neonLife.setQuality`**（按铁律不改 src）；初始档位已由 density 推断，运行时切档需协调者加 §9.3 的 1 token。
- **零分配**：`update()/setShow()` 数值路径（selector 数字/对象）代码审计（标量运算 + uniform 数值写 + typed-array `setXYZ/setY` + stats 标量写）；字符串 selector（'cyan' 等）会 `trim().toLowerCase()` 分配一次，仅用于手动/触发路径，不在每帧循环；`--expose-gc` 20 000 帧保留堆 −21.7 KB。
- `stats` 不含墙钟耗时（确定性要求：无 `performance.now()/Date`）。
- `state.level` 直接喂入是防御性通道（m5 的 `state` 形对象）；`state.phase`（m5 为舞台索引 −1..3，不是 0..1）不读，相位由 `setShow` 第 2 参提供。
- R9 的 `group.userData.round` 保持 8（未新增 round10 字段）。

STATUS: READY
