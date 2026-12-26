# m10 — `neon_life.js` v5（RED STARBASE 第十一轮「盛典终章 · 天际线平衡 + 烟花盛典」）

**结论：交付完成。** `out/neon_life.js` 是当前仓库 `src/fx/neon_life.js`（R10 v4，sha256 `4b640dec…a12b4b`）的整文件替换件：
R10 的导出 / 方法 / 字段 / 10 个 uniform 名 / `tune` 4 键 / `counts` / `stats` 22 键 / lane·anchor·mount 布局 / `setShow(level, phase, program, pre)`
默认**逐位不变**（新 uniform 全部恰好 0，新状态默认中性）；**未改动的 R10 selftest（m8 v4）在 v5 上 `ok:true, 2337 checks` 直接通过**，
R9 selftest（2027 checks）与 R8 selftest 也原样通过；另加 4 层可开关 R11 能力：**6 级 graded LOD 梯（含三角预算 API）**、
**演出平衡 `showBalance`**、**节目响应 v5 `response.level`（潮涌/频闪/慢涌）**、**烟花爆点同步（`setBurst` / `pulseBurst` / `state.burst` / `env.burst` / `burstAuto`）**。
`PYTHONHASHSEED=0 python3 scripts/run_audit.py` → **15/15 PASS**；m15 `verify_round11.py` 成员模式 m10 行 **12/12 PASS，0 warning**；
glslangValidator ESSL 1.00 **8/8**；`v5 selftest` **2662 checks**（`--expose-gc` 2665）exit 0；m5 `night_show` v3 导演 420 s 端到端 **12 600 帧与 R10 参考模块 0 差异**。

---

## 1. 产物

| 文件 | 说明 | 字节 | sha256 |
|---|---|---:|---|
| `out/neon_life.js` | **成品**（替换 `src/fx/neon_life.js`；R10 基线 87,219 B / 1,739 行未改动） | 114,032 | `80725037a3b286613553a89a874ae379eb46c917956de2804269dfe3e42e793a` |
| `out/selftest.mjs` | Node + three r169 自测：A–S = R10 v4 selftest 原样 + T–X（R11），**2662 checks**（`--expose-gc` 2665），exit 0 | 121,444 | `46d77926acadb737c34bb40a5afda00753af159fb914ee8da0b2fef5ec8ce5fb` |
| `scripts/build_neon_life_v5.py` | 由 R10 参考件（sha 校验）做 **25 处精确单次替换** 生成 `out/neon_life.js`（锚点匹配数 ≠ 1 即失败；重建两次 sha 一致） | 41,783 | `cac0a4744aea0c03…` |
| `scripts/sync_burst_schedule.py` | 从 m4 `FIREWORKS_PROGRAMS`（缺则 m5 `NIGHT_SHOW_FIREWORKS`）重新同步 `BURST_SCHED` 到构建脚本（幂等） | 2,904 | `9c96300e60fd17d5…` |
| `scripts/build_selftest_v5.py` | 由 R10 v4 selftest（sha 校验）追加 T–X 节并改头/import/tail 生成 `out/selftest.mjs`（两次构建 sha 一致） | 43,781 | `798ae57e43f4c321…` |
| `scripts/validate_glsl.py` | 抽 8 段 GLSL，three r169 前缀 + `#version 100` 交 `/opt/math/bin/glslangValidator`（ESSL 1.00）；核对 R9/R10/R11 uniform 声明、调色板常量、4 个材质的 v5 uniform 初值 0 | 7,569 | `3b8a047957f8d193…` |
| `scripts/show_math_v5.py` | **从成品源码反解** SHOW_PROGRAMS / LOD_LEVELS / BURST_SCHEDULE / 4 段 shader 的 v5 表达式独立求值（默认恒等、权值、×1.25/×0.6 平衡、爆点峰/底、响应区间） | 16,885 | `48dc3fa17cb2d14e…` |
| `scripts/contract_probe.mjs` | v5 vs R10 参考模块运行时契约超集探针（导出/返回键/tune/counts/uniform/stats/90 帧位等）→ `audits/contract_probe.json` | 7,583 | `3f75c06b868ed7aa…` |
| `scripts/v5_probe.mjs` | 实测表：4 密度 × 11 档 LOD 矩阵、预算选择、爆点包络、响应区间、balance → `audits/v5_probe.json` | 9,335 | `82149752ffa8c80a…` |
| `scripts/integration_m5_probe.mjs` | 用 **m5 已交付 night_show v3** 驱 v5（420 s @30 Hz）并与 R10 参考模块逐帧对比 → `audits/integration_m5.json` | 8,521 | `8f7c337f105c67e2…` |
| `scripts/run_audit.py` | 一键审计（15 步）→ `audits/run_audit.json` + `selftest*.txt` + `r10/r9/r8_selftest_on_v5.txt` | 7,665 | `777bf620cc0264ae…` |
| `audits/` | `run_audit.json` `selftest.txt` `selftest_expose_gc.txt` `glsl_validate.json/.txt` `show_math.json` `contract_probe.json` `v5_probe.json` `integration_m5.json` `r10/r9/r8_selftest_on_v5.txt` `m15_verify_r11_m10_row.json` `m15_verify_r11_member.json` `m15_runtime_probe_v5.json` | — | — |

改幅：基线 1,739 行 → 2,194 行（+455 行，全部是新增语义；R10 代码未删改语义）。**未改** `src/ public/ docs/ tools/`；`src/fx/neon_life.js` 与 R10 参考件 sha 在审计中核对未动。

---

## 2. 方法（`out/neon_life.js` 相对 R10 v4 基线）

**总原则**：R10 默认路径逐位不变 + 新能力全部走**新 uniform（初值 0）/ 新返回键 / 新 opts，默认中性**。
R10 的 4 段 shader 只**追加** v5 语句；R10 selftest / R9 / R8 解析的所有旧行（`gain *= …`、`vBlink = …`、`pulse = mix(…)`、`progTint*` 等）逐字保留且仍是各自正则的**首个匹配**。

| # | 位置 | 改动 |
|---|---|---|
| 1 | 文件头 | 追加 R11 v5 说明（保留 R10/R9/R8 注释） |
| 2 | `TRAFFIC_VS` | +`varying float vAz`（= `ang`，与 beacon 的 `atan(z,x)` 同坐标系） |
| 3 | `TRAFFIC_FS` | +uniform `uBurst uBurstPhase uBurstAz uResp uBal`；v5 块：节目权值 `wA/wB/wC`、`tide/strobe/swell`、响应/爆点/平衡三个 `gain *= 1 + …`、`col = mix(col, 暖白, 0.30·uBurst)` |
| 4 | `BEACON_VS` | +uniform `uBurst uBurstPhase uBurstAz uResp uBal`；v5 块：响应三项（`vBlink *=`）、方位向爆点环波 `burstWave=0.5+0.5·cos(az−uBurstAz−2π·uBurstPhase)`、`vBlink *= 1+uBal`、`vCol` 暖白混 0.35·uBurst |
| 5 | `BEAM_FS` | +`uniform float uShowRate`（材质早已有该 uniform）与 `uBurst uBurstPhase uResp uBal`；v5 块同上（`burstWave` 用 `vPhase`） |
| 6 | `PILLAR_FS` | +uniform `uBurst uBurstPhase uResp uBal`；v5 块同上（`burstWave` 用 `vFrac` 竖向脉冲） |
| 7 | `SHOW_PROGRAMS` 后 | **新导出** `LOD_LEVELS`（6 档冻结表）、`BURST_SCHEDULE` / `BURST_AUTO_TIMING`（冻结）；`resolveBurstSchedule()` |
| 8–11 | 4 个材质 `uniforms` | **+18 个 float uniform（初值全 0）**：traffic 5（含 `uBurstAz`）、beacons 5、beams 4、pillar 4 |
| 12 | 状态块（`tuneOf` 后） | +`showBalance`（A/B/C × traffic/beacon/beam/pillar，默认全 1）、`response={level:0}`、`setShowResponse`、`setBurst` / `pulseBurst`（1.0 s 包络）、`burstAuto` / `setBurstAuto` / `setBurstSchedule` |
| 13 | `getShow()` | +`burst` 字段（R10 4 键保留） |
| 14–17 | LOD 块 | +`lodPillarShells`、`lodRungCars[6]`（R10 rung 0/1/2 用原 `trafficCut`，rung 3..5 用精确车数前缀并夹到上一档保证单调）；`applyLOD` 入口在细档后恢复 pillar `drawRange=Infinity`；+`lodOf/lodRungAt/applyLODFine/trisAtLevel/setLODLevel/setTrisBudget`；`opts.lodLevel` / `opts.trisBudget` 新选项（缺省→R10 density/quality 推断，完全不变） |
| 18 | `update()` | 读 `state.burst/state.burstPhase/state.burstAz`、`env.burst/...`、`burstAuto`（`state.clock`+`state.nightF` 回放 R11 导演时间表）；写 18 个新 uniform（未驱动时严格 0）；`burstEnv/burstPhaseNow/burstAzNow/lastBurst`；`stats` 22 键与写入值不变 |
| 19 | `setLOD` | 字符串表新增 `'eco' | 'min' | 'micro'`（旧 4 个字面与 0..2 数值语义、`setLOD(7)→2` 夹取不变） |
| 20 | 返回对象 | +9 键：`setLODLevel, setTrisBudget, showBalance, response, setShowResponse, setBurst, pulseBurst, setBurstAuto, setBurstSchedule`（R10 20 键全在 → 29 键） |

`Math.random` / `Date` / `performance.now` 出现 **0 次**；import 仍只有 `three`。

---

## 3. 性能：更细的 LOD 梯（新 `LOD_LEVELS` 6 档 + 预算 API）

`LOD_LEVELS`（冻结；导出并由 `show_math_v5.py` 反解核对）：

| 档 level | tier | carFrac | beams | pillarShells |
|---:|---|---:|---:|---:|
| 0 | hi（ultra 同） | 1.00 | 999=全 18 | 2 |
| 1 | std | 0.62 | 12 | 2 |
| 2 | low | 0.38 | 8 | 2 |
| 3 | **eco** | 0.30 | 6 | **1** |
| 4 | **min** | 0.22 | 4 | **1** |
| 5 | **micro** | 0.15 | 3 | **1** |

- **0/1/2 与 R10 完全一致**（走原 `applyLOD`：同 `trafficCut` 整弧裁尾、同 `trisDrawn` 公式）。R10 `setLOD/setQuality/density` 推断不动（R10 selftest P 原样通过）。
- **新档 3..5**：车数用精确前缀 `round(nCars·frac)` 并夹到上一档（保证车数单调不增）；**从档 3 起丢弃天柱外晕壳**（`pillarGeo.setDrawRange(0, 1920)`，内柱 640 tris 保留，省 640 tris）。
- **分数档**：`setLODLevel(0..5 任意小数)` 在相邻档间线性插值车数/束数（`stats.lod` 记小数，`stats.tier` 取下档名）；3.0 起切 1 壳。
- **`setTrisBudget(maxTris)` / `opts.trisBudget`**：选“绘制 tris ≤ 预算”的最精细档；非法/≤0 忽略。`opts.lodLevel` 直接指定档/名。`setLODLevel('garbage')` 忽略；越界夹到 0..5。

实测（`audits/v5_probe.json`，`setLODLevel` 后 `stats` 与三个 `drawRange`）：

| density（cars / 几何总 tris） | lv0 | lv1 | lv2 | lv3 eco | lv4 min | lv5 micro |
|---|---:|---:|---:|---:|---:|---:|
| 1.00（480 / 2960） | 480c·18b·2960 | 294·12·2348 | 145·8·1890 | 144·6·1168 | 106·4·1012 | 72·3·904 |
| **0.80（384 / 2768，hi 默认）** | 384·18·2768 | 235·12·2230 | 115·8·1830 | 115·6·1110 | 84·4·968 | 58·3·876 |
| **0.55（264 / 2528，std 默认）** | 264·18·2528 | 162·12·2084 | 78·8·1756 | 78·6·1036 | 58·4·916 | 40·3·840 |
| 0.20（120 / 2240） | 120·18·2240 | 72·12·1904 | 34·8·1668 | 34·6·948 | 26·4·852 | 18·3·796 |

`trisDrawn` 逐档严格下降（0.8：2768 > 2230 > 1830 > 1110 > 968 > 876；0.55：2528 > 2084 > 1756 > 1036 > 916 > 840）；车数逐档单调不增。
分数档实测（density 0.8）：0.5 → 310c/15b/2500 tris；1.5 → 175c/10b/2030；2.5 → 115c/7b/1790（壳仍 2）；3.5 → 100c/5b/1040（壳 1，`pillar drawRange=1920`）。
`setTrisBudget` 在 density 0.8：2500→rung1(2230)、2200→rung2(1830)、1800/1500/1200→rung3(1110)、1100/1000→rung4(968)、900→rung5(876)；density 0.55：1500→rung3(1036)、1000→rung4(916)、900→rung5(840)。
**对 R11 预算的意义**：std 默认仍为 R10 的 2084 tris；如需为烟花/套件再腾预算，`setLODLevel('eco')` 可到 **1036 tris（−1048，−50.3%）**，hi 默认 2768 → eco **1110（−1658）**、micro **876**；几何总量 / `counts` / `draws=4` 不变。
几何与索引缓冲、`counts` 仍与 R10 逐字节相同（`contract_probe` `counts.byteEqual`；R10 selftest Q/I `geometry buffers byte-identical`）。

---

## 4. 演出再平衡与节目响应（全部默认中性）

### 4.1 新 uniform（18 float，静止严格 0；四段 shader 里每个 v5 因子在默认下是精确 `×1.0`）

| 材质 | 新 uniform |
|---|---|
| NeonTraffic | `uBurst uBurstPhase uBurstAz uResp uBal` |
| NeonBeacons | `uBurst uBurstPhase uBurstAz uResp uBal` |
| NeonSearchlights | `uBurst uBurstPhase uResp uBal`（FS 另声明既有 `uShowRate`） |
| NeonSkyPillar | `uBurst uBurstPhase uResp uBal` |

### 4.2 节目响应 v5（`response.level` 0..1，默认 0；`setShowResponse(v)` / `opts.showResponse`）

叠加在 R10 三节目（A 青潮 / B 品红风暴 / C 白热终章：调色板/节奏/hot 增益原样）之上的**节目专属空间运动**（`uResp·uShow` 门控）：
A 行进潮涌 `tide`、B 双倍速频闪 `strobe`、C 慢涌 `swell`。实测乘子区间（`show_math_v5.py`/`v5_probe`，采样 40×40；`uResp=1, uShow=1`）：

| shader | rest（默认） | A | B | C |
|---|---|---|---|---|
| TRAFFIC_FS | 1 / 1 / 1 | 0.85–1.15 | 0.80–1.20 | 0.825–1.175 |
| BEACON_VS | 1 / 1 / 1 | 0.825–1.175 | 0.725–1.275 | 0.825–1.175 |
| BEAM_FS | 1 / 1 / 1 | 0.85–1.15 | 0.775–1.225 | 0.80–1.20 |
| PILLAR_FS | 1 / 1 / 1 | 0.85–1.15 | 0.80–1.20 | 0.775–1.225 |

权值 `wA/wB/wC` 实测按节目 0/1/2 = `1/0/0`、`0/1/0`、`0/0/1`；默认 `uResp=0` 时四段 shader 输出严格 `1`（`show_math` restIdentity PASS）。

### 4.3 烟花爆点同步（`uBurst` / `uBurstPhase` / `uBurstAz`）

- 驱动通道（任选）：`setBurst(level, azimuth?, phase?)` 直通；`pulseBurst(strength=1, azimuth?)` 一次性 1.0 s 确定性包络（0.06 s 攻、二次衰减，`clockT` 驱动）；`state.burst/burstPhase/burstAz` 与 `env.burst/...`（取最大值）；`burstAuto`（见 4.5）。
- 包络实测（`pulseBurst(1)`）：t=0.03→0.532；**0.06→1.0**；0.15→0.818；0.30→0.555；0.53→0.250；0.8→0.045；0.99→0.0001；1.0→**0**（两实例逐帧全等；`1.0` 后严格 0）。
- shader 峰值/底值（`uBurst=1`）：traffic **1.65 / 1.15**（`burstWave=0.5+0.5cos(vAz−uBurstAz−2π·uBurstPhase)`），beacons **2.15 / 1.30**，beams **1.65 / 1.20**，pillar **1.65 / 1.25**；颜色向暖白 `vec3(1.0,0.86,0.64)` 混 0.30（beacon 0.35）。`uBurst=0` → 全部 `×1.0` / `mix t=0` 精确恒等。

### 4.4 演出平衡 `showBalance`（默认全 1 → `uBal = mul − 1` 精确 0）

`life.showBalance.{A,B,C}.{traffic,beacon,beam,pillar} = 1`；演出进行（`uShow>0` 或预演）时按当前节目写该层 `uBal = clamp(mul,0..4)−1`；非法/负值→1（delta 0）；非演出帧 delta 0。实测（program B）：`B.pillar=0.6 → uBal −0.4`、`B.traffic=1.25 → +0.25`；`C.pillar=6 → +3`；A/C 互不影响；`setShow(0,0)` 时即使改了 balance 也输出 0。shader 端 `gain *= 1.0 + uBal`（`uBal=0.25 → ×1.25`、`−0.4 → ×0.6`，四层实测一致）。

### 4.5 `burstAuto`（可选，默认关）与时间表镜像

- `opts.burstAuto: true` 或 `life.setBurstAuto(true)`：`update()` 读 `state.clock` + `state.nightF`（main.js 传的 `env.state` 恰好带这两键；15 键未改），按 R11 导演时间表回放：`period 120 s / startAt 8 / duration 28 / nightMin 0.3 / program = cycle % 3`，爆点后 `min(1, power·0.75)·包络`，方位 `az = i·2.39996 mod 2π`。**默认关 → R10 行为不变**。
- 镜像表 `BURST_SCHEDULE`（A 20 / B 33 / C 16 发，时间+威力）与 `BURST_AUTO_TIMING` 导出。审计时与 **m4 `fireworks.js` 的 `FIREWORKS_PROGRAMS`（sha `16e897f8…`）及 m5 `night_show.js` v3 的 `NIGHT_SHOW_FIREWORKS`（sha `5ba351d4…`）逐项相同**（`show_math_v5.py` 记录 `matched m5 / matched m4`；m4/m5 若再改表，用覆盖入口即可）。
- 覆盖入口：`opts.burstSchedule` 或 `life.setBurstSchedule(sched)`，接受三种形状：`m5.NIGHT_SHOW_FIREWORKS`（`{bursts:[t…], power:[s…]}`）、`m4.FIREWORKS_PROGRAMS`（`{bursts:[{t,s,…}]}`，实测 A `t=2,s=0.8→0.6`、B `t=2,s=1.2→0.9`）、或 `{times,power}[]`。实测 `A[0]` 爆点 +0.06 s 峰值 `0.75`（power 1.0 × 0.75），周期 1/2/3 分别落 A/B/C、演出外/预演窗/nightF≤0.3 严格 0。
- 说明：`burstAuto` 只按**计划场**时间表推算；手动 `nightShow.trigger()` 场次请用 `setBurst`/`pulseBurst`（或把 `env.burst` 镜像进来）。

---

## 5. 契约超集与验证（全绿）

| 检查 | 结果 |
|---|---|
| **未改 R10 selftest（m8 v4）跑在 v5** | **PASS `{"selftest":"neon_life_v4","ok":true,"fails":0,"checks":2337}`**（含 A–S：R8/R9 等价、tune 4 键、stats 22 键、LOD R10 档、公式反解、零分配） |
| 未改 R9 selftest（m9 v3）跑在 v5 | PASS `{"selftest":"neon_life_v3","ok":true,"fails":0,"checks":2027}` |
| 未改 R8 selftest（m13 v2）跑在 v5 | PASS `ok:true` |
| v5 selftest（T LOD / U 公式 / V API / W 确定性与零分配 / X R10 等价） | PASS **2662 checks**（`--expose-gc` **2665**）；N 20k 帧堆 −31.1 KB、S −23.9 KB、W +72.9 KB（均 < 400 KiB） |
| **vs R10 参考模块运行时等价**（`contract_probe` 20/20；selftest X） | 120 静止帧 + 180 演出帧（A/B/C+pre）+ 对象/字符串 selector + 重置：**所有 R10 uniform 逐位相等，v5 专属 uniform 全 0，0 mismatch**；`stats` JSON 逐字节相等；`counts`/`lanes`/`anchors`/`layout`/`obstacles` 逐字节相等；几何/索引缓冲逐字节相等；`planSource` 相同 |
| 导出 / 返回键 / uniform 超集 | 导出 4→**7**（+`LOD_LEVELS, BURST_SCHEDULE, BURST_AUTO_TIMING`）；返回键 20→**29**；uniform 键为 R10 超集（+18 float，初始 0）；`tune` 仍**恰好 4 键** `beam,pillar,traffic,beacon` = 1；`stats` 仍**恰好 22 键** |
| glslangValidator ESSL 1.00 | **8/8 PASS**（TRAFFIC_VS 1482 / TRAFFIC_FS 2599 / BEACON_VS 3089 / BEACON_FS 336 / BEAM_VS 1244 / BEAM_FS 2225 / PILLAR_VS 616 / PILLAR_FS 3027 B）+ 4 材质 v5 uniform 初值 0 PASS |
| `show_math_v5.py`（独立反解） | **17/17 PASS**（palette==表、LOD 表、burstSchedule 19/31/14 + m5 match、默认恒等、权值、响应区间、爆点峰底、balance、无 Math.random/Date、import 仅 three） |
| **m5 `night_show` v3 集成**（`integration_m5_probe`，真实 m5 交付件） | 420 s @30 Hz = **12 600 帧**：4 shows / 4 scheduled / 4 completed，A2 B1 C1，预演窗 4 个 360 采样 `preMaxRamp 0.989`；**与 R10 参考模块逐帧 0 uniform 差异、v5 uniform 全程 0**；rest 恢复 0 错、pre 0 错；`pulseBurst(1)` 峰值 1.0；`burstAuto` 演出内峰 0.986、演出外 0、A[0] 精确 0.75 |
| **m15 `verify_round11.py` 成员模式 m10 行** | **12/12 PASS，0 warning**（exists/node_check/selftest/exports/uniforms/contract/determinism/essl/no_wallclock/runtime_exports/runtime_fields/runtime_contract；29 returned keys，counts 4 draws / 2768 tris）→ `audits/m15_verify_r11_m10_row.json` |
| `run_audit.py` | **15/15 PASS**（build×2 sha 一致、node --check×2、selftest 两种、glsl、show_math、contract、v5_probe、m5 integration、R10/R9/R8 selftest） |

`audits/v5_probe.json` 摘要：LOD 11 档×4 密度矩阵、预算选择表、爆点包络采样、响应区间、balance 实测、`counts/tune/stats/show` 快照。

---

## 6. 预算 / 性能增量（相对 R10）

| 项 | R10 v4 | R11 v5 | 增量 |
|---|---|---|---|
| draws | 4 | **4** | 0（无新 mesh/pass） |
| 几何总量 `counts.tris`（density 1.0/0.8/0.55/0.2） | 2960/2768/2528/2240 | **同左（逐字节相同）** | 0 |
| 实际绘制 tris（std 默认 rung1） | 2084 | 2084 | 0 |
| 可选 rung3 `eco`（std 密度） | — | **1036** | −1048（−50.3 %） |
| 可选 rung4/5（std 密度） | — | 916 / 840 | −56.0 % / −59.7 % |
| hi 默认 rung0 → eco/min/micro（density 0.8） | 2768 | 1110 / 968 / 876 | −59.9 % / −65.0 % / −68.4 % |
| uniform | 4 材质 27 float + 1 vec3 | 45 float + 1 vec3 | +18 float（全 0 静止） |
| 片元 ALU | — | 每层 +~10 标量（v5 因子仅 `uResp/uBurst/uBal>0` 时有可见差异） | 可忽略 |
| CPU `update()` | 稳态零分配 | 仍零分配（新增仅为标量读写与分支）；20 000 帧堆 −23.8 KB | ~0 |
| 显存 | — | 0 新缓冲 / 0 贴图 | 0 |

对 R11 总预算（m15 `PERF-BUDGET-R11.md`）：neon_life 记 4 draws / 2768 tris（≤4 / ≤3000 ✓）；如需再给烟花/套件腾 tris，std 侧 `setLODLevel('eco')` 可再省 **1048 tris**（2084→1036）。

---

## 7. 集成说明（协调者）

1. **替换**：`cp .ultramath/smy3piz6g/m10/out/neon_life.js src/fx/neon_life.js`（整文件替换，无其它必需改动）。
2. **零接线即工作**：默认 = R10 逐位行为（m5 night_show v3 驱动 v5 与驱动 R10 参考模块 12 600 帧零差异；m5 的 `opts.fireworks` / 音频 cue 不受影响）。
3. **可选（各 1 行/1 token，按需）**：
   - 性能余量：`createNeonLife(scene, { …, trisBudget: 1500 })` 或 `lodLevel: 'eco'`；运行时 `__RSB.neonLife.setTrisBudget(1500)` / `.setLODLevel('eco')` / `.setLODLevel(1.5)`。
   - 烟花同步（零 main 改动首选）：`createNeonLife(scene, { …, burstAuto: true, burstSchedule: NIGHT_SHOW_FIREWORKS })`（m5 导出；或 `FIREWORKS_PROGRAMS`（m4 导出）；不传 `burstSchedule` 则用内置镜像表）。也可运行时 `neonLife.setBurstAuto(true)` / `setBurstSchedule(NIGHT_SHOW_FIREWORKS)`；或由烟花/导演在爆点回调里 `neonLife.pulseBurst(power, az)`，或把 0..1 标量写到 `env.burst`（+`env.burstPhase/burstAz`）。
   - 节目响应加强：`life.response.level = 1`（或 `createNeonLife({ …, showResponse: 1 })` / `setShowResponse(1)`）；默认 0。
   - 演出平衡：`life.showBalance.B.pillar = 0.7` 等（默认 1）。
4. **不要整体替换 `life.tune` 引用**（`tune` 仍 4 键、原地改；`showBalance` / `response` 是新对象，同理原地改）。
5. **注意**：`stats` 仍 22 键（未加新键，避免破坏 R10 旧检查）；`show()` 加 `burst` 字段。`burstAuto` 假定计划场（120 s 周期）而非手动 `trigger()` 场次。

---

## 8. 未做 / 未测（如实）

- **无真机 WebGL 截图**：Chrome 本轮由 m13/m14/m16 使用，我未启动浏览器；视觉验证为 Node+three 运行期（uniform/公式反解/与 R10 参考逐帧对比/m5 真件集成）+ glslangValidator ESSL 1.00。实际观感（`response.level=1`、`pulseBurst`/`burstAuto` 闪烁在 show/fireworks 帧的亮度）待集成后由 m13/m14/m16 实拍确认；若过亮/过闪可降 `response.level`、`showBalance` 或 `powerScale`。
- **`src/` 未改**：默认不启用任何 v5 行为；是否加 §7 的可选 token 由协调者决定。
- **`BURST_SCHEDULE` 是 m4/m5 时间表的快照**（审计时 m4 `fireworks.js` sha `16e897f8f6723d0f…`、m5 `night_show.js` sha `5ba351d485e39e76…`，A/B/C = 20/33/16 发逐项相同；`scripts/sync_burst_schedule.py` 可一键再同步）。m4/m5 若在集成前再改表，用 `opts.burstSchedule` / `setBurstSchedule` 传其导出即可；我的 selftest 对 m5 表只做信息性比对（不因他人迭代而失败）。
- **`opts.burstAuto` 仅按计划场**（不感知手动 `trigger()` 场次与 `period/startAt` 覆盖）。
- **m14 真机调参未回写**：v5 没改任何默认亮度/颜色；R11 六视点氛围目标（T/B、B/R 等）由 m1/m2/m3/m7/m14 负责，本模块默认位级不变。
- m15 `ATMOS-SCORECARD-R11.md` 当前记录的 m10 快照是较早一版（sha `f0470a4d…` / 2658 checks）；最终件 sha `80725037…` / 2662 checks，已用 m15 的 `verify_round11.py` 复跑 m10 行 12/12 PASS（`audits/m15_verify_r11_m10_row.json`）。
- `stats` 不含墙钟耗时（确定性要求）。

---

## 9. 复验命令（在 `.ultramath/smy3piz6g/m10/` 下）

```bash
R=../../../../.scratch/node/bin/node
python3 scripts/sync_burst_schedule.py            # 可选：与 m4/m5 当前时间表再同步，然后重跑 build
python3 scripts/run_audit.py                      # 15/15 PASS（含重建两次 sha、selftest、glsl、show_math、contract、v5_probe、m5 集成、R10/R9/R8 selftest）
python3 scripts/validate_glsl.py                  # 8/8 ESSL 1.00 PASS
python3 scripts/show_math_v5.py                   # 17/17 PASS
$R out/selftest.mjs                               # {"selftest":"neon_life_v5","ok":true,"fails":0,"checks":2662}
$R --expose-gc out/selftest.mjs                   # checks 2665（堆增长 < 400 KiB）
$R scripts/contract_probe.mjs                     # 20/20
$R scripts/v5_probe.mjs                           # LOD 矩阵 / 预算 / 包络 / 响应区间
$R scripts/integration_m5_probe.mjs               # m5 night_show v3 420 s：0 差异 / v5 uniform 全 0 / burstAuto 0.75
python3 ../../../m15/out/verify_round11.py --swarm <只含 m10 的 staged swarm>   # m10 行 12/12 PASS, 0 warning
```

STATUS: READY
