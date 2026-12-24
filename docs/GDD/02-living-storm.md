# RED STARBASE 3A · GDD 第 2 章 —— Living Storm 活体风暴
### 系统规格、数据模型、文件映射、15 分钟切片实施与验收

| 项 | 值 |
|---|---|
| 成员 / 方向 | m6 / d10（Living Storm 系统规格） |
| 代码基线 | commit `fe0115e`（1.4.0 余晖行动），只读核对；未修改仓库任何 `src/public/docs/tools` 文件 |
| 交付物 | 本文件；`storm_sim.py`（公式复算脚本）；`sim_out.txt`（运行输出）；`save.example.json`（存档样例） |
| 合并方式 | §0 一页纸 → GDD 摘要；§3–§11 → GDD 第 2 章正文；§12–§16 → 切片实施 / backlog；§17 → 风险章 |
| 证据口径 | 所有 `文件:行号` 均在本仓库 1.4.0 中实际读取；所有标「实测」的数值标了来源；标「复算」的来自 `storm_sim.py`（Python 复刻公式，不是游戏运行时测量） |

---

## 0. 一页纸摘要（给主协调者）

**一句话定位**：Living Storm 不是「天气开关」，而是一套 **可预报、可追踪、会改道、会留下账单** 的风暴系统：1–3 个带轨迹的风暴单体（`StormCell`）在 3–5 km² 世界上运动，玩家从三档预报渠道读到「何时、从哪来、多强、能见度多少」，风暴改变能见度、驾驶抓地、太阳出力、样本覆沙、道路沙阻和任务窗口——一张风暴，六本账。

**七条结论（可直接排期）**

1. **先纠正一个前提**：仓库 1.4 的 `src/world/storm.js` 已经不是「静态风暴」。它是一个 576 行的移动一维尘墙（注释 4–17 行：「The storm as a *thing that travels*, not a weather switch」），有六相状态机 `calm→watch→front→peak→clearing→aftermath`（23 行常量、41 行类）、逐点采样 `local()`（337 行）、解析倒计时 `timeToClear()`（152 行）、预报输出 `outlook()`（185 行）。本规格是 **在它之上加宏观层**，不是重写。
2. **架构一句话**：新增 `src/world/stormSystem.js` 的 `StormSystem`（宏观，5 Hz 固定步）拥有 `StormCell[≤3]`、天气导演、预报、道路沙阻、事件总线；现有 `StormField` 保留为「局地执行器 + 渲染器」，每帧由主控单体驱动；`field.sampler` 钩子让现有全部消费者（环境、粒子、音频、积尘、导航）零改动地读到多单体合成场。**`mode:'slice'` 时 sampler=null，行为与 1.4 逐位一致**（§3.6、AC-01/02）。
3. **世界尺度**：以 `R_WORLD = 1100 m`（面积 3.80 km²）为参考世界，给出 977 / 1100 / 1250 m（3.0 / 3.8 / 4.9 km²）的缩放表；所有常量以 `R_WORLD` 表示，若 m12 世界图最终定稿不是圆形，以等面积半径 `R=sqrt(A/π)` 代入（§4.1、§12）。
4. **核心方程**（全部有复算数字）：强度 logistic ODE `dI/dt = α·A·dayF·I(1−I) − β(dayF)·I − δ·P·I`（α=.035, β_day=.004, β_night=.011, δ=.004；沙地日稳态 0.88、城区日 0.40、夜间半衰 63 s）；速度 `v = 22·(0.9+0.2I)·(1−0.30R_t)`（≈23.1 m/s，横穿 1100 m 世界 121 s）；带电 `dQ/dt = .020·I·(0.5+0.5·gust) − .024·Q`，闪电泊松率 `λ=.05·Q²`（成熟单体 60 s 期望 0.40 次）；沙阻 `dD/dt = .006·local·(1−.5·shelter)`（暴露 0.7 的一场 120 s 风暴 +0.50，两场封顶）。
5. **预报误差模型是诚实可验证的**：`σ_eta(L)=3+0.10L` s、`σ_bearing(L)=2+0.045L` °、`σ_I(L)=0.04+0.0006L`（`L` 为提前量秒），观测站在线（0–2 座）乘 `0.85^n`。20 000 次蒙特卡洛复算：60 s 提前量下 ETA MAE 7.2 s、方位 MAE 3.73°、90% 区间覆盖率 0.897、Brier(±10 s) 0.134（点预报 0.203、气候态 0.207）。验收阈值见 AC-11/12。
6. **可玩性承诺（每个都有钩子和测试）**：8 类风暴事件（前沿/阵风锋/白化/静电放电/尘卷风/风暴眼/沙埋封路/暴后积尘，§7）；3 条电台频道 + 两层真相（HUD 精确倒计时只在 `watch/front` 出现，更远只给带 ± 的预报，§8.4）；4 个新任务模板 + 4 个现有钩子（arm 48、发射窗口、风暴转运 138 s、风暴压测合同）改造（§9）；1.4 已有 9 个样本点、7 个反应桩、4 站环线、3 地标可直接复用（§9.1、§12）。
7. **成本**：15 分钟切片子集 **P0 8.0 人日 + P1 2.5 人日**（1 人 2 周）；完整 3A 章节 **≈38 人日（7.6 人周；单系统工程师 8 周，或 2 人 4 周）**，分 6/12 周里程碑（§15）。**最重要的反方**：如果盲测里玩家说不出「墙在哪、还有多久、能不能过」，Living Storm 就不配做 3A 支柱——§17 给了 4 道 gate 与砍单顺序。

---

## 1. 现状基线：1.4.0 到底有什么（证据）

### 1.1 已有系统（可复用，不要重写）

| 能力 | 文件:行号 | 事实（读源码得到） |
|---|---|---|
| 移动尘墙状态机 | `src/world/storm.js:23-37` | `HOLD={calm:[140,230],watch:42,peak:26,aftermath:55}`；`LEAD_SPEED=21`、`TAIL_SPEED=27`、`SPAWN=320`、`SLAB_TAIL=260`、`BAND=46`、`FACE_AT_LAUNCH=150`、`WATCH_CREEP=2.95 m/s` |
| `StormField` | `src/world/storm.js:41-388` | `advance()` 226；`coverage()` 328；`local()` 337；`eta()` 350；`timeToClear()` 152；`outlook()` 185；`arm()/holdSky()/freeSky()/pin()/force()` 95–224；`get state` 363 |
| 尘墙网格 | `src/world/storm.js:390-551` | `WALL_SPAN=760, WALL_TALL=88, WALL_DECK=0.30`，`88×22` 平面，`createStormWall` 393，`placeStormWall` 547（吊在 deck 线、按 `field.edge` 与 `field.wx/wz` 定位） |
| 风暴作为任务变量 | `src/main.js:976-983` | `stormBeat`；样本任务触发 `if(stormField.phase==='calm') stormField.arm(48)` |
| 积尘账本（阵列出力） | `src/main.js:1160-1176` | `FILM={DEPOSIT:.016, RIDE:.075, SCOUR:.0075, LANCE_R:9, LANCE_TAP:.30, LANCE_SELF:.55, LANCE_DRAIN:.011, YIELD:.85, WARN:.35}` |
| HUD 天气条 | `src/main.js:1192-1215`，`src/ui.js:146-148`，`index.html:64` | `weatherLabel()` 用 `outlook(phys)` 的 `phase/in/on` 输出「沙暴逼近/前沿/过境/暴后降尘/下一场沙暴 mm:ss/阵列积尘 %」；写进 `#tb-weather` |
| 覆沙账本（样本点） | `src/main.js:1242-1254, 1308-1345` | `SAND={DEFLATE:.015, AGGRADE:.019, WAKE:100, DRIVE:.10, R:9, DEAD:.5, SHOW:.05}`；`exposure(x,z)=clamp(-stormField.along(x,z)/WAKE,-1,1)`（1261）；`updateSand()` 用 `stormField.local(s.x,s.z)` 与车轮 `phys.speed` 刮沙 |
| 风暴玩法总成 | `src/main.js:1355-1428` | 前沿 toast、阵列 film 累加、`roverFilm`、`updateSand`、F 键吹扫（9 m 射程） |
| 信标失锁（导航） | `src/main.js:1434-1475` | `NAV={LOSS:.30, DECAY:.62, HOLD:1.8, REACQ:.34, LAND_MIN:.30, LAND_R:58, BLIND:.34}`；`dust=max(stormField.local(phys), st.stormF*.55)` |
| 发射窗口门 | `src/main.js:1489-1508` | `LAUNCH_DUST_LIMIT=.12`；`launchWindowHold()` 用 `stormField.timeToClear()` 与 `local(pad)`；等待日落 `LAUNCH_DUSK_AT=.7556` |
| 风力/软地交给物理 | `src/main.js:2120-2127`，`src/vehicle/physics.js:97,104-105,131,152` | `wind={vx:wx*speed, vz:wz*speed, soft:clamp(.8*here+.4*dustLoad,0,1), gust}`；`soft` 进 drag（131 行 `+.25*soft`）与 grip（152 行 `*(1-.30*soft)`） |
| 雾/能见度 | `src/world/environment.js:17,109,131,137,163,188-197,203,216-220` | `SUN_PATH=[45,110,190,285,400]`；`stormMix=here`；`fog.density = .00475+.0019*nightF+.00075*duskF`；有 `viewDir` 时沿视线 40/110/220 m 采样 `local()` 加权；`state` 输出 `stormF/stormAmp/stormPhase/stormSpeed/stormGust/stormLoad/stormWindX/Z/stormEta/sunShade` |
| 粒子三层 | `src/fx/particles.js:464-476,487,495-535` | `stormParticles` 分 `salt/susp/haze` 三层；`updateStorm()` 用 `field.local(x,z)` 拒绝采样、用 `field.wx/wz/speed/gustEnv` 平流 |
| 音频 | `src/audio/audio.js:283,352-357,481` | 风噪增益 `windLoad/windGust`；主低通 `20000−stormF*9000`；`radio('bad'|'good')` 播提示音 |
| 地图 | `src/ui/chart.js:159,384,549` | `createMapChart({side:400})`，`draw(st)` 有 live 层；`toWorld` 点击换算；**无风暴图层** |
| 雷达 | `src/ui/radar.js:1-168` | `createRadar()`、`RADAR_R=70`、`bakePlate`；**全仓无任何 import（死代码，m10 亦核实）** |
| 合同/货运 | `src/contracts.js:25-66,107-128`；`src/deliveries.js:21-63`；`src/dispatch.js:14-15` | 4 模板（survey/relay/sample/storm，`mode:'storm'` 在 118 行读 `ctx.storm`）；`stormRelay` 138 s 限时；`packageStep` 需停 1.4 s（40 行）；夜班 120 s |

### 1.2 1.4 的七个局限（为什么不能直接把 246 m 的方案放大 5 倍）

| # | 局限 | 证据 |
|---|---|---|
| L1 | **单体、全局、无横向边界**：`coverage()` 只比较沿风向坐标 `s=x*wx+z*wz`（328–335），没有 cell 中心、没有横向 `cross` 裁切 → 无法表达「风暴从旁边过去」「同时两个单体」 | `storm.js:323-348` |
| L2 | **相位时间机是全局的**：`advance()` 在固定 `t` 上切相，`hold` 是精确倒计时（`outlook.in`），没有「预报—误差」概念 | `storm.js:226-321,185-199` |
| L3 | **雾基线按 246 m 盘调的**：`rho0=.00475` → `D50=sqrt(ln2)/rho≈175 m`（复算），在 3.8 km² 世界上只有直径的 16%；3 个视线探针 40/110/220 m 也太近 | `environment.js:17,188-197`；§5 复算表 |
| L4 | **无电气状态、无闪电**：全文无 `charge/lightning` | `storm.js` / `main.js` 检索 |
| L5 | **风暴不进入道路系统**：只影响样本（`updateSand`）与阵列积尘（`film`），道路/载具抓地不知道沙阻；`soft` 只吃 `here+dustLoad` | `main.js:1242,2120-2127` |
| L6 | **地图无风暴**：真正在用的 `chart.js` 无风暴层；`radar.js` 是死代码 | §1.1；命令 `rg -n "createRadar" src` 无输出 |
| L7 | **存档只有单场标量**：`save.weather` 存 `gust…edge,trail,amplitude,speed,heading,h0,wx,wz`，无 cells/forecast/drift | `main.js:532-534,565-566` |

### 1.3 1.4 的数值事实（本规格的锚点）

| 量 | 值 | 来源 |
|---|---|---|
| 可玩半径 / 面积 | 240–246 m / 0.19 km² | `config.js:33,43`；m5 已发布基线 |
| 外环半径/周长 | 175 m / 1 100 m | `frontierPlan.js:2` |
| 1.4 风暴事件时长 | `watch42 + (160+320)/21 + peak26 + (640+260)/27 = 124 s`；+aftermath 55 = **179 s** | `storm.js:123-127` 复算 |
| 1.4 自然风暴周期 | 179 + calm 均值 185 = **≈364 s / 次** | `storm.js:23` 复算 |
| 1.4 雾 D50 | 晴 175 m / 黄昏 151 m / 夜 125 m / 满风暴 27 m | 复算（`sim_out.txt` A 段） |
| 车速 | RD-06 32 m/s、T-8 38 m/s；实测赛道均速 10.7–12.0 m/s | `physics.js:4,112`；m5 基线 |
| 空气密度 | `RHO=0.020 kg/m³`、`CD_A=1.9`、`MASS=260` → 23 m/s 风压仅 ≈0.039 m/s² | `physics.js:16-18`；`main.js:2115` 注释自证 |
| 存档频率 | `campaignTime-lastSave>=4` → 每 4 s | `main.js:2109` 附近（`storeRun`） |

---

## 2. 设计目标、边界与玩家幻想

### 2.1 3A 承诺与明确边界

| 做（1.0 必须） | 不做（明确边界，写进 GDD） |
|---|---|
| 3 个可观测答案：**何时到 / 从哪来 / 多强（能见度）**；每个在 HUD/电台/地图至少两个渠道可读 | 不做真实气象/流体模拟；不做 per-particle 物理；不做全球尘暴灭世 |
| 1–3 个带轨迹单体，会改道（地形转向 ±20°），会增强/衰减（沙地增强、城区减弱、夜间衰减） | 不做可摧毁建筑、不做风暴物理推车（火星风压 <0.04 m/s²，见 §6.1） |
| 每场风暴至少留下 **两本账**：能见度/抓地，+ 阵列积尘/样本覆沙/道路沙阻/任务窗口 四选二 | 不做「只改雾色」的风暴；不做无决策的随机惩罚 |
| 预报带明确误差：提前量越大误差越大；观测站越多误差越小；预报文本 5 s 冻结不闪 | 不做「100% 精准 ETA」的上帝预报（除 watch/front 42 s 内沿用现有精确倒计时） |
| 事件全部可被至少 2 个系统消费（任务/合同/资源/音频/视觉），否则砍掉 | 不做只有一种用法的事件贴纸 |
| 性能封顶：晴/暴/双单体三工况都 ≥55 fps（1080p hi，RTX 5060 Laptop 级基线 1.4 满风暴 75 fps） | 不做 3 张全屏尘墙；不做新增后处理 pass |

### 2.2 玩家幻想 → 机制 → 验证

| 玩家幻想 | 机制（文件/章节） | 怎么验（AC） |
|---|---|---|
| F1「我能读懂这堵墙」 | `outlook()` + 三档预报 + 地图锥（§8/§10） | 盲测 8 题中 ≥6 人能说出墙的方位与 ETA 区间（AC-24） |
| F2「我能比它快 / 我敢现在走」 | 预报误差 ±、路线 ETA 公式、`reserve()` 调度（§8/§9） | 盲测中 ≥70% 在「现在走 vs 等 40 s」二选一里给出理由（AC-25） |
| F3「我能利用它」 | 风暴眼（取样本）、覆沙刮开（现有 SAND）、尘卷风清样本、沙阻清路（§7） | 每类事件至少 1 个正向奖励路径（AC-18/19） |
| F4「我得为它付账」 | FILM 积尘、道路沙阻、电池/太阳出力、导航失锁（§6/§9） | 一场风暴后 4 本账至少 2 本非零（AC-20） |
| F5「城市是活的」 | 城区减弱风暴（`A/P` 字段，§4.3）、观测站提升预报（§8.5）、雷达/无线电（§10） | 城区日稳态 I*=0.40 vs 沙地 0.88（AC-08） |
| F6「它写进故事」 | 三幕节点/风暴眼/沙埋封路合同（§9.4、§16） | 至少 6 个系统化任务单元可用（§9.5 表） |

### 2.3 三个尺度（设计语言统一）

| 尺度 | 范围 | 玩家问题 | 主要表现 | 主要模块 |
|---|---|---|---|---|
| 战术 | 0–200 m | 我现在能不能开？ | 尘墙、粒子、雾、抓地、失锁 | 现有 `storm.js`/environment/particles/audio（保留） |
| 战役 | 0.2–1.5 km | 它什么时候到我这？ | 预报、ETA、道路沙阻、任务窗口 | 新增 `stormSystem.js`、`forecast.js`、chart 图层 |
| 战略 | 1.5–5 km | 今天是什么天？下一个单体从哪来？ | `StormCell[≤3]`、生成节奏、雷达/地图 | 新增 `StormSystem` 导演 + chart |

---

## 3. 系统架构与数据模型

### 3.1 双模式，一条边界

```
STORM_MODE = 'slice' | 'full'            // config 常量，默认 'slice' 到 1.0 切片通关为止

┌────────────────────────────── StormSystem (macro, 5 Hz) ──────────────────────────────┐
│ cells: StormCell[≤ maxActive]   director: spawn/reserve/freeSky/holdSky                  │
│ step(dt, focus, env): {here, events[], forecast, visibility}                            │
│ local(x,z) · exposure(x,z) · windAt(x,z) · eta(x,z) · timeToClear(p) · outlook(focus)   │
│ roadDrift · forecast.cells · serialize()/restore()                                       │
└───────┬───────────────────────────────┬───────────────────────────────┬─────────────────┘
        │ drives dominant cell          │ binds field.sampler           │ events[]
        ▼                               ▼                               ▼
┌──────────────────────┐      ┌────────────────────────┐      ┌──────────────────────────┐
│ StormField (60 Hz)   │◄─────│ field.local = sampler  │      │ main.js consumers        │
│ phase/edge/trail/    │      │ → sys.local(x,z)       │      │ FILM / SAND / NAV /      │
│ amplitude/wx/wz      │      │ (multi-cell composite) │      │ weatherLabel / launchGate│
│ createStormWall/     │      └────────────────────────┘      │ audio / particles (via  │
│ placeStormWall       │                                      │ field.local)             │
└──────────────────────┘                                      └──────────────────────────┘
```

- **`slice` 模式**：`StormSystem` 存在但 `enabled=false`；全部逻辑仍走现有 `StormField.arm/holdSky/freeSky/advance/pin`。`field.sampler=null`。→ 1.4 行为逐位一致（AC-01/02）。
- **`full` 模式**：`StormSystem` 拥有宏观状态；每帧选「主控单体」写入 `StormField`（heading/edge/trail/amplitude/speed/gust），`StormField.advance()` 跳过自己的相位切换与 edge 积分，只保留 `veer/gustEnv/dustLoad` 公共尾部；`field.sampler=sys.local`，所以所有 `field.local()` 调用者自动获得多单体合成。

### 3.2 `StormCell` 状态表

| 字段 | 类型 | 单位 | 初值/范围 | 说明 |
|---|---|---|---|---|
| `id` | uint | — | 单调递增 | 存档 / 事件引用 |
| `seed` | uint32 | — | `hash(sol, spawnIx)` | 所有随机（误差、抖动、kind）由它派生 |
| `kind` | enum | — | `front/electric/fast/dense` | 4 种单体性格（§4.5） |
| `x, z` | float | m | 生成环上 `SPAWN_R` | 单体中心（+X 东、+Z 南，与 config.js 一致） |
| `heading` / `h0` | float | rad | `h0=θ0`，`|θ−θ0|≤0.90` | 风向；`wx=cosθ, wz=sinθ`（与 `storm.js:50` 一致） |
| `veer` | float | s | 0 起 | 与 `storm.js:51` 同名的摆动时钟 |
| `speed` | float | m/s | 10–34 | §4.2 |
| `intensity` | float | 0–1 | 0.30–0.45 出生 | 强度 `I`，§4.3 |
| `slab` | float | m | 360（fast: 280） | 沿风向厚度；slice=260 |
| `halfWidth` | float | m | 0.55·R_WORLD=605 | 横向半宽；slice=380（=`WALL_SPAN/2` 760/2） |
| `band` | float | m | 64（slice 46） | 前沿过渡带 |
| `charge` | float | 0–1 | `Q`，§4.4 | 静电 |
| `age` | float | s | 0.. |  |
| `ttl` | float | s | 130–210 | 或离开世界即死（§4.5） |
| `eye` | `{has,nextAt,dur}` | — | 40% mature 有 | 风暴眼（§7 E6） |
| `state` | enum | — | `forming/active/mature/decaying` | 由 `I/age` 派生，用于 HUD/雷达 |
| `reservedBy` | string\|null | — | 任务 beat tag | `reserve()` 占用 |

**`StormSystem` 状态表（宏观）**：`cells[]`、`nextSpawnAt`、`spawnIx`、`maxActive`、`reserved[]`、`roadDrift: Map<segId,0..1>`、`lastForecast`、`stats:{strikes,devils,eyes,driftCleared,windHits}`、`reservedOnly:boolean`（对应 `holdSky/freeSky`）。

### 3.3 时间步（全部确定性）

| 子系统 | 频率 / 步长 | 说明 |
|---|---|---|
| 宏观 `StormSystem.step` | **5 Hz，固定 dt=0.2 s**，累加器（帧率无关） | 位置/速度、I、Q、生成/合并、消失 |
| 局地 `StormField` | 每帧，游戏 dt | 从主控单体同步；`veer/gustEnv/dustLoad` 沿用现有 |
| 预报发布 | 5 s + 相变时 + 存档恢复时 | 每条预报冻结到下次发布（防闪烁） |
| 道路沙阻 | 2 Hz（0.5 s） | 每段中点 1 次 `local()` |
| 雷达/地图图层 | 10 Hz（开图时每帧画缓存） | 只画不采样 |
| 存档 | 4 s（沿用 `main.js:2109`）+ 关键事件即时 | 体积预算 <1.2 KB（§11） |

**为什么固定步**：`storm.js` 现在的 `damp` 用 `1−exp(−k·dt)` 本身帧率无关，但轨迹积分 `c.x += wx*v*dt` 在大 dt 下会漂；5 Hz 累加器吸收帧抖动。**禁止在 `stormSystem.js` 里使用 `Math.random()`**——全部随机走 `seeded(seed)`（复用 `contracts.js:10-17` 的 mulberry32 写法），这是可重放/可测的前提。

### 3.4 公开 API（可被 main / contracts / 测试直接调用）

```js
// src/world/stormSystem.js
export class StormSystem {
  constructor({ surfaceAt, field, world = { R: 1100, spawnR: 1400 }, dayLength = 300,
                seed = 0x5eed, mode = 'slice', act = 1, stations = 0 })
  step(dt, focus, env)            // env:{dayF, nightF, duskF, elapsed} → {here, events[]}
  local(x, z)                     // 0..1 合成尘量（单体内：coverage × I × fingers × 1.5；多体：1−Π(1−L_i)）
  exposure(x, z)                  // 0..1 沙源 A（surfaceType：sand .92 / dirt .72 / rock .45 / paved .38）
  windAt(x, z)                    // {vx,vz,speed,gust,soft,cellId}   —— 主控/加权
  eta(x, z)                       // {s,cellId,in,confidence}  秒；无威胁 -1
  timeToClear(point)              // 秒；兼容 launchWindowHold()
  outlook(focus)                  // 扩展 storm.js:185 的返回：+ visibilityM, cells:[...], exact:boolean
  forecastAt(point, id)           // Forecast；带 σ 与概率（§8）
  reserve({tag, lead, at:{x,z}, kind, intensity}) // → cellId；任务导演用（§9.3）
  holdSky() / freeSky()           // 对应 1.4 语义：冻结随机生成 / 交还骰子
  stepRoads(dt)                   // 2 Hz
  events                          // 本帧事件数组（见 §7.5）
  serialize() / restore(obj)      // 存档（§11）
}
```

`StormField` 只加 3 个钩子（不改其它）：

```js
// src/world/storm.js（改造点，约 +25 行）
constructor(...) { ...; this.sampler = null; }          // 外部注入
local(x, z) {
  if (this.sampler) return this.sampler(x, z);           // ← 第 337 行首行插入
  /* 原实现原封不动：slice 模式走这里 */
}
applyCell(cell, dt) {                                    // full 模式：由 StormSystem 每帧调用
  this.heading = cell.heading; this.wx = Math.cos(cell.heading); this.wz = Math.sin(cell.heading);
  this.edge = cell.sAlong + cell.slab / 2;
  this.trail = cell.sAlong - cell.slab / 2;
  this.amplitude = cell.intensity; this.speed = cell.speed;   // gust/veer/dustLoad 仍由 advance 尾部算
}
```

> 关键不变量：`slice` 模式 `sampler===null` 且不调用 `applyCell`，所以 `local()`/`advance()`/`state` 与 1.4 完全一致。回归用 AC-01 的黄金 trace 锁死。

### 3.5 `StormField` 相位在 full 模式下的合成（给 HUD/音频/旧探针用）

`StormSystem.outlook(focus)` 仍返回 1.4 的 `{phase,in,on,bearing,speed,load,scheduled}` 形状，并新增 `{exact, visibilityM, cells, cellId, risk}`；`phase` 按下表合成：

| 宏观条件（对 focus 点） | 输出 `phase` | `in`（秒） | `exact` |
|---|---|---|---|
| 无威胁单体、无预约 | `calm` | 下一自然生成 ETA（仅当 <70 s 显示）或 `Infinity` | false |
| 有单体接近、`eta > T_WATCH(42)` | `calm` | `eta`（预报口径，带 ±） | **false** |
| `0 < eta ≤ 42` | `watch` | `eta` | true |
| 已进入前沿 `eta ≤ 0`、`local<0.5` 且点在中心前 | `front` | 0 | true |
| `local ≥ 0.5` 或点在中心后、仍在板内 | `peak` | 0 | true |
| 板尾经过（`s > trail`）且仍在 `aftermath` 55 s 窗内 | `aftermath` | 0 | false |
| 板内但 `local ∈ (0.03, 0.5)` 且尾部靠近 | `clearing` | 0 | true |

> 这就是「预报诚实」的实现：**精确倒计时只在 42 s 内（现有 watch/front 的正当范围）出现**；更远的只给带 σ 的预报（§8.4）。1.4 的 `weatherLabel()`（1192）只需把 `o.in` 的格式改成「`mm:ss ±σ`」，其余分支保留。

### 3.6 兼容性断言（slice）

| 断言 | 方法 | 通过条件 |
|---|---|---|
| slice 行为不变 | 黄金 trace：`seed=12345`，`dt=1/60`，`focus=(0,0)` 沿直线 `(0,0)→(60,40)` 循环，跑 12 000 步，每秒记 `state` + 9 个采样点 `local()` | 与 1.4 基线 fixture 逐位相同（最大绝对差 0，SHA-256 相等） |
| 存档格式不变 | `storeRun()` 在 slice 模式不写 `stormSys` | JSON 键集合与 1.4 完全一致 |
| 现有探针全绿 | `tools/storm-beat-probe.js`、`storm-front-probe.js`、`storm-layer-probe.js`、`storm-aniso-probe.js`、`storm-audio-probe.js` | 各自 PASS 数不变（§16 AC-03） |

---

## 4. 状态方程（可直接抄进 `stormSystem.js`）

### 4.1 单体几何与覆盖函数

世界坐标：`+X 东、+Z 南`（与 `config.js:26` 一致）。单体中心 `c=(cx,cz)`，风向 `θ`，`wx=cosθ, wz=sinθ`：

```
s(x,z) = (x−cx)·wx + (z−cz)·wz        // 沿风向，正 = 下风
q(x,z) = −(z−cz)·wx + (x−cx)·wz       // 横向
edge   = +slab/2 ;  trail = −slab/2    // 板在单体坐标系里的前后沿
lead   = 1 − smoothstep(edge − 0.4B, edge + B, s)
tail   = smoothstep(trail − B, trail + 0.4B, s)
lat    = 1 − smoothstep(HW − 1.5B, HW, |q|)
cov_i  = clamp(lead · tail · lat, 0, 1)
u = (x − cx − wx·slab/2)·0.011 ; v = (z − cz − wz·slab/2)·0.011   // 与 storm.js:339 同构（噪声随墙走；slice 直接走原函数）
fingers = 0.55 + 0.45·fbm(u + tick·0.05, v − tick·0.04, 3)
L_i = clamp(cov_i · I_i · fingers · 1.5, 0, 1)           // 与 storm.js:343 同式
local(x,z) = 1 − Π_i (1 − L_i)                            // 多体合成
```

- `slice` 时 `c=(0,0)`、`HW=∞`（`lat≡1`）、`slab=260`（`SLAB_TAIL`）、`B=46`，且 `edge/trail` 由现有相位机直接给——代数上与 `storm.js:328-348` **逐项相等**（AC-02）。
- **横向裁切是新的**：`HW=0.55·R_WORLD` → 1100 m 世界半宽 605 m；等于现有 `WALL_SPAN/2`（760/2=380）在 slice 的取值，所以 `placeStormWall` 的 760 m 平面刚好覆盖整条墙（`storm.js:390,547`）。
- `fingers` 用每单体自己的 `tick`（出生起累加；slice 用 field.tick）。

### 4.2 运动方程（轨迹 / 转向 / 速度）

```
v_i(t) = V0 · (0.9 + 0.2·I) · (1 − 0.30·R_t) · (1 − 0.12·P)
         V0 = 22 m/s ; clamp(v, 10, 34) ;  slice: V0=21（LEAD_SPEED，保持 1.4）
cx += wx·v·dt ;  cz += wz·v·dt

θ_target(t) = θ0 + 0.35·sin(0.045·t + φ1) + 0.20·sin(0.013·t + φ2) + Δθ_terrain
dθ/dt = damp(θ, θ_target, 0.4, dt) + K_T · g_t
g_t   = clamp( (wx·∂R_t/∂z − wz·∂R_t/∂x) · L_R, −1, 1 )
K_T = 0.02 rad/s ; L_R = 20 m ;  |θ−θ0| ≤ 0.90 rad（0.55 自带 + 0.35 地形）
```

- 第一行就是 `storm.js:305-306` 现有的双正弦（复算最大摆幅 **31.4°**，与源码注释「±31°」一致），所以 1.4 的「风不会绕圈、只会摆」的结论继续成立；`φ1,φ2` 由 `seed` 派生，保证每次事件风向可复现。
- `R_t(x,z) = clamp((heightAt(x,z) − H0)/H_scale, 0, 1)`：地形越高越挡风（绕行），`H0/H_scale` 由地图标定（参考：`H0=2 m, H_scale=20 m`；平坦 slice 上 `R_t≈0`，`K_T` 项为 0）。偏导用 2 m 中心差分（`height.js` 同款）。
- `P = pavedAt(x,z)`（`height.js:670`）：铺装/城区让风暴减速 12%（可选，`P=0` 时关闭）。
- 速度：I=0.8、沙地 → 22×(0.9+0.16)=23.3 m/s；快的单体 ×1.25=29 m/s（仍慢于 RD-06 极速 32、T-8 38，但快于实际均速 ~11–16，所以「必须绕」而不是「一定被追上」——这是可玩性锚点，§9.3 用 ETA 表达）。
- 单体消亡：`sCentre > SPAWN_R`（已穿过世界到另一侧环）或 `I<0.05 && age>30` 或 `age>ttl`（130–210 s）。

**世界尺度换算表（复算）**

| R_WORLD | 面积 | SPAWN_R=R+300 | 横穿距离 | 23.1 m/s 横穿 | 备注 |
|---|---|---|---|---|---|
| 246 m（1.4 切片） | 0.19 km² | 320（现有） | 1 092 m | 47 s | 不用此表，沿用 1.4 相位机 |
| 977 m | 3.00 km² | 1 277 m | 2 554 m | 111 s | 3 km² 下限 |
| **1 100 m（参考）** | **3.80 km²** | **1 400 m** | **2 800 m** | **121 s** | 本规格默认 |
| 1 250 m | 4.91 km² | 1 550 m | 3 100 m | 134 s | 上限附近 |
| 1 262 m | 5.00 km² | 1 562 m | 3 124 m | 135 s | 5 km² 上限 |

### 4.3 强度 ODE（沙源—城区—昼夜）

```
dI/dt = α·A(x,z)·dayF·I·(1−I) − β(dayF)·I − δ·P(x,z)·I
α = 0.035 s⁻¹ ; β(dayF)=0.004·dayF + 0.011·(1−dayF) ; δ = 0.004 s⁻¹
A(x,z) = { sand:0.92, dirt:0.72, rock:0.45, paved:0.38 }[ surfaceType(x,z) ]   // height.js:747
P(x,z) = pavedAt(x,z)                                                         // height.js:670
I(0) = 0.30 + 0.15·u(seed) ∈ [0.30,0.45] ; 积分 Euler dt=0.2（稳定，|dI/dt|<0.02→每步<.004）
```

**平衡点 `I* = 1 − (β+δP)/(α·A·dayF)`（复算）**

| 地表（A,P） | 白天 `dayF=1` | `dayF=.35` 黄昏 | 夜晚 `dayF=0` |
|---|---|---|---|
| 沙地（.92, 0） | **0.88** | 0.24 | 0（衰减，半衰 63 s） |
| 沙丘（.72, .2） | 0.81 | 0.19 | 0 |
| 城区（.38, 1） | **0.40** | 0.09 | 0 |

**时间常数（复算）**：沙丘日间 `I:0.15→0.30` 47 s、`→0.50` 96 s、`→0.70` 164 s；出生 0.35 的单体 60 s 后 0.58、90 s 后 0.67、120 s 后 0.73（在它横穿 1100 m 世界的 121 s 里刚好走完「成形→成熟」）；夜间 0.80→0.40 63 s；城区日间 0.80→0.49 180 s（城市是风暴的减速带）。
**设计后果**：风暴在沙海/残骸场（`surfaceType='sand'`）生成并增强，穿过铺装城区减弱；「城区是避风港」不是文案，是公式。玩家可以在城区等风暴变弱再出发——一个可算的决策。

### 4.4 带电与闪电（electrical）

```
dQ/dt = c1·I·(0.5 + 0.5·gustEnv) − c2·Q
c1 = 0.020 s⁻¹ ; c2 = 0.024 s⁻¹ ; Q ∈ [0,1] ; Q(0)=0
λ = L0 · Q²  (次/秒) ; L0 = 0.05 s⁻¹
每次宏观步（0.2 s）：if rand(seed) < λ·dt → 生成 StrikeEvent{cellId, x, z, dRover}
```

复算：`I=.8, gust=1 → Q_eq=.67, λ=.022/s`（45 s 一次）；`gust=.6 → Q=.53, λ=.014`；成熟单体 60 s 期望 **0.40 次**（含衰减后段）。**打击判定与反挫败**：

- 仅当 `dRover ≤ 150 m` 才产生玩法效果；否则只是视觉/音频闪电（不扣任何东西）。
- 效果：`nav.lock −= 0.18`；若 `grid.battery ≥ 0.15` 则 `−0.03`（**永不把电量打到 15% 以下**）；`audio` 静电爆 1.2 s；toast「⚡ 静电放电 · 信标抖动」；HUD 闪白 80 ms（复用 hemi/amb 强度脉冲，不新增后处理）。
- 冷却：两次**有伤害**的打击至少间隔 20 s；单场最多 2 次有伤害打击。
- 视觉：在板内随机 `(s,q)` 生成一条 60–120 m 的分叉线（便宜做法：LineSegments 16 段 + 一次白闪，或只在音频/后处理上做），1.0 可先做「光脉冲 + 音爆」。

### 4.5 天气导演（spawn director）

| 参数 | 值 | 说明 |
|---|---|---|
| `maxActive` | 幕1=1，幕2=2，幕3=3 | 复用三幕结构 |
| 生成间隔 `T_gap` | `U(240,360) s` × 幕系数 × 夜系数 | 幕1×1.4，幕3×0.7；夜×1.25；`freeSky` 时生效 |
| 首次生成 | 读档后 `U(20,60) s`；`holdSky` 时 `∞` | 保证 15 分钟切片玩家看得到天气（复算脚本用 20–60 s） |
| 出生环 | `SPAWN_R = R_WORLD+300` 的圆上均匀角 `α` | 若世界是多边形，用外接矩形边界 |
| 朝向 | `θ = atan2(−sinα, −cosα) + U(−0.70, 0.70) rad`（朝内 ±40°） | 不是所有单体都正中玩家——有的擦边而过 |
| 横穿时间 | `2·SPAWN_R / v` ≈ 121 s（R=1100） | 之后消亡 |
| 单体性格 | front .65 / electric .20 / fast .10 / dense .05 | electric: c1×1.5, Q 上限 1；fast: V0×1.25、slab 280；dense: `HW×0.65`、I0+0.15 |
| 风暴眼 | 成熟（I≥0.78, age≥60）且 `u(seed)<0.40` | 每 90 s 开一次 14 s 窗（§7 E6） |

**复算节拍（R=1100，5 个种子平均，导演模拟 40 游戏小时）**

| 幕 | 单体/h（日） | 玩家位于中心时「被尘墙命中」/h | 最近一次命中平均间隔 | 地图上有单体的时间占比 | 点被尘覆盖时间占比 |
|---|---|---|---|---|---|
| 幕1 日 | 8.5 | 5.4 | 11.1 min | 0.29 | 3% |
| 幕2 日 | 12.1 | 7.9 | **7.6 min** | 0.42 | 4% |
| 幕3 日 | 17.3 | 11.0 | **5.5 min** | 0.60 | 6% |
| 幕2 夜 | 9.5 | 6.0 | 10.0 min | 0.33 | 3% |

读法：**「风暴是事件，不是背景」**——幕 2 白天平均 7.6 分钟一场打到玩家头上，地图 42% 的时间有至少一个单体在跑（雷达上永远有东西可看）；玩家不在路径上时仍能看到远处墙与预报。若 m5/m12 的日历时长不同，`T_gap` 以「每次自然风暴 + 平静 ≈ 7–9 分钟（幕 2）」为约束按比例调。

**单体交互**：两单体中心距 `d < 0.25·min(HW_i,HW_j)` 且航向差 `<45°` → 合并（保留强者，`I = I_large + 0.35·I_small`，clamp 1；删小的）；`d < 1.2·HW` 时互相施加 `±0.015 rad/s` 的转向排斥（避免两墙重叠成一块糊）。`reserve()` 的单体不受随机 `T_gap` 限制，占一个 `maxActive` 插槽。

### 4.6 主控单体同步与 `timeToClear`

```
priority_i = cov_i(focus) · I_i + (eta_i > 0 ? 20/(eta_i+5) : 0)
dominant = argmax_i priority_i        // 切换需比当前主控高 0.25（滞回），防止 HUD 跳变
每帧：field.applyCell(dominant, dt)
field.sampler = (x,z) => sys.local(x,z)   // full 模式
timeToClear(point) = max over i of max(0, (s_i(point) − (trail_i − BAND_i)) / v_i)   // 只算真的会"罩住"点的单体（横向 d ≤ HW+B）
                    与 reserved 队列的 (arriveAt − now) 取 max
```

- 校验：`launchWindowHold()`（`main.js:1501`）改调 `sys.timeToClear(base.launchPadPos)`；在 slice 模式继续用 `stormField.timeToClear()`（无参）——现有 `tools/storm-beat-probe.js` B4/B5 不破。
- `timeToClear` 仍**不包含** aftermath 55 s（与 1.4 语义一致：清空的是「天空」，积尘由 `local(pad) ≥ LAUNCH_DUST_LIMIT` 单独拦）。
- 复算：R=1100、v=23.1、slab 360、band 64 → 墙前沿到某点后，该点从入尘到出尘约 `(360+64)/23.1 = 18.4 s`；launch 门在风暴中心过境后约 `slab/v + 55 s aftermath` 才净。

---

## 5. 能见度、雾与光学（与现有 FogExp2 对齐）

### 5.1 精确关系（Three.js FogExp2）

`FogExp2` 的透过率是 `T(d) = exp(−(ρ·d)²)`（平方指数），所以「50% 对比度消失距离」：

```
D50 = sqrt(ln 2) / ρ  ≈ 0.8326 / ρ
```

**仓库现值（复算）**：`ρ=0.00475` → D50 **175.3 m**（1.4 晴天）；加夜 `+0.0019` → 125 m；满风暴 `ρ=.00475+.015+.011=.03075` → **27.1 m**。`docs/VERIFICATION.md:190` 的 182 m vs 120 m 各向异性是加 `viewDir` 方向采样后的实测 D50，与这条公式同一把尺子。

### 5.2 3A 世界标定（唯一的「改常数」决定）

3.8 km² 上 D50=175 m 只能看到直径的 16%，看不见 1.1 km 外的墙，「可预报」就无从谈起。**把基线雾按世界尺度重标，风暴增益保持 1.4 的观感：**

```
ρ = FOG_BASE + 0.0012·nightF + 0.0005·duskF + colGain·column + stormGain·stormMix
column = stormMix·0.35 + near·0.25 + mid·0.22 + far·0.18     // 沿用 env.js:189-197（有 viewDir 时）

FOG_BASE   = 0.00475 (slice, 原值) | 0.0018 (3A, R≥977)
colGain    = 0.015   (两档不变)   | stormGain = 0.011 (两档不变)
视线探针   = [40,110,220] m (slice, 原值) | [60,180,420] m (3A, ≈0.055R/0.16R/0.38R)
夜/暮项    = 0.0019·nightF + 0.00075·duskF (slice) | 0.0012·nightF + 0.0005·duskF (3A)
```
（1.4 原文 `ρ=.00475+.0019·nightF+.00075·duskF + column·.015 + stormMix·.011`，见 `environment.js:188-197`；3A 只改 `FOG_BASE`、夜/暮系数、探针距离 3 处，增益与 column 结构不动。）

| 口径 | ρ | D50（复算） | 用途 |
|---|---|---|---|
| 3A 晴天 | 0.0018 | **462 m** | 看清相邻城区与 400 m 地标 |
| 3A 晴夜 | 0.0030 | 278 m | 保留夜间压迫感 |
| 3A watch 薄霾（column≈0.085） | 0.0040 | 208 m | 墙在 300–600 m 外可见 |
| 3A 前沿（column≈0.32） | 0.0100 | 83 m | 需要雷达/地标驾驶 |
| 3A 白化（column≈0.5，另 +0.008） | 0.0220 | **37.8 m** | 12 s 极限；可停车等 |
| 3A 风暴核心（column=1） | 0.0278 | **29.9 m** | 与 1.4 满风暴 27 m 观感一致 |
| 3A 风暴眼（column≈0.14） | 0.0055 | 151 m | 眼内瞬间恢复视野（奖励） |

### 5.3 能见度 → 玩法阈值（把「看不清」变成规则）

| D50 | 允许 | 禁止/惩罚 |
|---|---|---|
| ≥ 250 m | 全速；光学导航满 lock | — |
| 150–250 m | 目标箭头可用 | 地图上远处 pin 变淡（`nav.blind` 已有，阈值 0.34） |
| 90–150 m | 箭头抖动 | `NAV.LOCK` 开始掉（`main.js:1434-1469`：`dust>.30` 时 `−.62·load/s`） |
| ≤ 90 m | 地标驾驶（亮着的光台/观测站） | `nav.blind=true`（lock<0.34）；`#nav-chip` 显示「信标失锁」 |
| ≤ 40 m | 停车/慢行（<6 m/s） | 全地形 `soft≥0.8`；粒子池满负荷；音频低通 11 kHz |

- 与 `NAV.LOSS=0.30` 的对应（复算）：3A 雾公式下，玩家处 `local=0.30` 时 `ρ≈0.0096` → D50 **86.7 m**；与 1.4 的 `local=0.30`（ρ=.01255 → D50 66 m）同数量级。所以 **`NAV.LOSS` 不用改**，只需让 `local` 来自合成场。
- **太阳路径消光**（`environment.js:125-137`）：`sunShade` 的 5 个探针在 3A 也要按世界扩到 `[60,150,280,420,600] m`；`slant` 公式与 damping 3.2 保留。它决定「墙在天上时地面先暗」——这是 1.4 已经调好的「不是贴图」的关键项，**不要动公式只动探针距离**。
- 色调：`fog.color` 只在现有 `_c.fog → DUSK_FOG → NIGHT_FOG → _c.dust` 链上做 `lerp(…, stormMix*0.89)`（`environment.js:181-186`），**不引入新色**；尘墙 `uTint/uGlow` 保持 `storm.js:399-400`。

---

## 6. 驾驶、载具与基地的耦合（沿用 1.4 的物理事实）

### 6.1 风只走「软地」，不吹车——写清楚，避免做错

`physics.js:16-18` 的 `RHO=0.020, CD_A=1.9, MASS=260` 决定 23 m/s 风在 2.2 t 车上的动压加速度 ≈ **0.039 m/s²**（`main.js:2115` 注释亲自算过：`7.3e-5` 的系数 × `v²`）。所以：

- **不要**给车加「横风推力」当作主要手感——物理上不成立，且会被盲测玩家当成 bug。
- 风暴真正的风感来自 `soft`（`main.js:2122-2126`）→ `physics.js:131` 滚动阻力 `drag=.323+.25·soft` 与 `physics.js:152` 抓地 `gripFactor·(1−.30·soft)`。这是「沙埋住轮子」的地表效应，也是唯一在 0.02 kg/m³ 大气下站得住的解释。
- 3A 扩展（**不改 physics.js**）：`soft = clamp(0.80·here + 0.40·dustLoad + 0.35·drift_seg, 0, 1)`。`here=1` 时已 0.8；加 `dustLoad` 常常到 1；沙阻只在 `here` 小时才主导。`gust` 字段继续喂相机抖动（`main.js:2123`）。

### 6.2 电量与太阳（现有 FILM 循环）

- `updateGrid()`（`main.js:1016-1023`）：`air = 1 − max(st.stormF, st.sunShade)·0.8`；`film = 1 − rig.film·0.85`；`sun = dayF·air·film`；`rate = 0.05 + 0.09·sun`（外环）。满风暴 `air=0.2` → 出力掉约一半；一场风暴后 `film` 0.3–0.65 → 再掉 25–55%。**这套 1.4 已在，多单体只需保证 `st.stormF = field.local` 仍是合成场**（sampler 已保证）。
- 3A 新：`film` 的沉积速率按**每阵列自己的 `local(r.x,r.z)`** 积分（`main.js:1371-1373` 原逻辑），多单体合成后自然出现「东边阵列被埋、西边干净」的差异；`storm.js` 侧不需要新代码。

### 6.3 导航（现有 NAV 失锁）

- `updateNav()`（`main.js:1447-1475`）逻辑保留；`dust = max(field.local(phys), st.stormF*0.55)` 自动变合成场。
- 3A 的联动：`outlook().visibilityM` 写进 `#nav-chip-tail` 的「能见度 000m」，但 **`nav.blind` 仍只由 lock 决定**（单一真相，避免两个「看不清」定义打架）。
- 闪电：`nav.lock −= 0.18`（§4.4）。`perks.has('comms')` 仍直接锁 1（`main.js:1469`）——**装了通讯升级的玩家免疫失锁但照样掉电**（`battery −0.03`），保留升级价值。

### 6.4 音频（与 m11 的接口）

现有 `audio.update()`（`audio.js:283-357`）已吃 `stormF/windLoad/windGust`；3A 只加 3 个事件音，不改总线：
- 闪电：复用 `nb` 噪声缓冲的一次短爆（0.15 s bandpass 1.2 kHz）+ `radio('bad')`；新增 `audio.lightning()`（S，0.5 人日）。
- 静电底噪：`Q>0.5` 时在 `windG` 上加 `Q·0.03` 的 50 Hz 嗡鸣（P 级，1.0 可选）。
- 风暴眼：进入 `eye` 时 `lowpass` 目标在 0.5 s 内回到 18 kHz（现有 lowpass 是 `20000−9000·stormF`，只要 `stormF` 由合成场给出就自然发生）。
- 所有新音走现有 `audio.radio('bad'|'good')`（`audio.js:481`），不新增 AudioNode 常驻（m11 实测常驻 ~67 个节点）。

---
## 7. 风暴事件系统（8 类事件，每个至少 2 个消费者）

### 7.1 事件表（触发、量级、玩法、信号、成本）

| ID | 事件 | 触发（确定性） | 时长 | 量级 | 玩法效果 | 视听/接口 | 现有钩子 | 成本 |
|---|---|---|---|---|---|---|---|---|
| E1 | 前沿 `watch/front` | 现有相位机（slice）/ `eta≤42`（full） | 42 s + 板厚/v | 见 §4 | 预警；发射门、任务截止 | `weatherLabel`、toast、`audio.radio('bad')` | `storm.js:95,185,1501` | 已有 |
| E2 | 阵风锋 `gust` | 进入 `front/peak` 且 `local>0.25`，每 30±8 s 开窗 | 10–16 s | `v×1.15`，`soft+0.10`，`gust×1.3` | 抓地瞬降；相机抖动（现有 `gust`）；沙阻加速 +20% | 现有 `gustEnv`→音频 `windG`/相机（`main.js:2123`、`audio.js:352`） | `storm.js:318` | S |
| E3 | 白化 `whiteout` | 单体 `I≥0.60` 且玩家处 `local>0.35`；每 45 s 冷却，10 s 判定一次，50% 触发 | 10±4 s | `local×1.35`（clamp 1）；雾 +0.008（D50 38 m）；`v×1.15` | 能见度骤降；必须靠地标/停车；任务失败率上升（可等待） | 雾密度、粒子池满发、toast「白化」、低通 | `environment.js:197` | M |
| E4 | 静电放电 `lightning` | `λ=0.05·Q²`/s（§4.4），泊松判定 | 瞬时 + 1.2 s 静电爆 | 见 §4.4 | `nav.lock−.18`、电 `−.03`（>15% 才扣）；20 s 冷却、单场≤2 次有伤 | `audio.lightning()`、HUD 闪白 80 ms、toast | `NAV`（1434）、`grid.battery` | M |
| E5 | 尘卷风 `dustDevil` | 平静日间：`h=0.0025·dayF·(1−maxLocal)·sandNear`/s；最多 1 个；冷却 60 s | 14–26 s | R=6–14 m，高 40–90 m，移速 4–8 m/s，转向随机 | 近 2.5R：`soft+0.25`、`roverFilm+0.12/s`；**样本点 `buried−0.08/s`（刮开覆沙）** | 现有 `fx.sandblast` 池或新 2 片交叉平面；`field.local` 叠加 `0.35·exp(−(d/R)²)` | `updateSand`（1308）、`roverFilm` | M |
| E6 | 风暴眼 `eye` | 成熟单体 `I≥0.78 && age≥60` 且 `u(seed)<0.40`；每 90 s 开 14 s 窗 | 14 s / 90 s | 眼内 `local×0.12`；眼半径 `0.16·HW≈97 m` | 眼内能见度回到 ~150 m；样本 `buried−0.10/s`（可冲进去取样）；HUD 倒计时 | 雾/粒子自然衰减；toast「风暴眼 · 14s」；合同模板 `eye` | `local` 合成、`SAND` | M |
| E7 | 沙埋封路 `drift` | 2 Hz 每路段积分（§9.1） | 永久直到清理/慢衰减 | `drift∈[0,1]`；阈值 .25/.75 | 速度/抓地下降；≥.75 进入「沙阻」限速 5 m/s（RD-06）/8 m/s（T-8）；可清 | `soft`、chart 路段着色、toast、合同模板 `drift` | `wind.soft`（2122）、`roadAt` | M |
| E8 | 暴后积尘 `aftermath` | 板尾过后 55 s（现有）+ FILM | 55 s | 现有 | 阵列出力下降（现有 FILM）、车身积尘；`dustLoad` 缓慢下降 | `film-row`、`updateStormPlay`、`weatherLabel` | `main.js:1160,1214` | 已有 |

### 7.2 事件总线格式（`stormSystem.events`，每帧最多 8 条）

```json
{ "t": 41.2, "type": "lightning", "cellId": 3, "severity": 0.8,
  "x": 412.0, "z": -180.5, "meta": { "dist": 96, "damage": true } }
```
`type ∈ {front, gust, whiteout, lightning, dustDevil, eyeStart, eyeEnd, driftBlocked, driftCleared, aftermath}`；`severity∈[0,1]`；同一 `type+cellId` 有冷却去重（`main.js` 侧再按 toast 节流）。

### 7.3 反挫败（Hard rules，必须写进代码注释）

1. **闪电不杀电**：`grid.battery < 0.15` 时只做视听，不扣电；不改变 `grid.dead`（`main.js:1029` 的拖回逻辑只由电量耗尽触发）。
2. **沙阻不封死**：`drift≥0.75` 只限速，永不生成碰撞体；任何车都能以 5–8 m/s 通过；`surfaceType` 为 `paved` 的城区街道 `K_DRIFT×0.25`（城区不易积沙）。
3. **白化可等**：白化只持续 10±4 s，且触发时 `local` 已 >0.35（玩家本来就在风暴里）；不在 `calm` 中突袭。
4. **眼/尘卷风是奖励窗口**：眼内样本 `buried` 必降；尘卷风路径上若 9 m 内有样本点，保证 `buried` 下降至少 0.15（清扫）。
5. **预报不撒谎超过 2σ**：`outlook().in` 精确倒计时只在 `exact=true`（≤42 s）时显示；更远一律带 `±σ`。

### 7.4 事件 × 系统 耦合矩阵（证明「相乘」不是「相加」）

| 事件 | 驾驶/物理 | 资源/电池 | 导航/雷达 | 样本/积尘 | 任务/合同 | 音频/视觉 |
|---|---|---|---|---|---|---|
| E1 前沿 | 风起（gust） | 太阳 `sunShade` | HUD 倒计时 | 开始沉积 | `arm(48)`、发射门 | 风噪爬升、墙可见 |
| E2 阵风锋 | `soft+`、抖动 | — | — | 沉积 ×1.2 | 限时压力 | `windG/windF` |
| E3 白化 | 抓地、限速 | — | `nav.blind` 风险 | 沉积 ×1.35 | 需等待/绕行 | 雾、粒子、低通 |
| E4 闪电 | — | −3% 电 | `nav.lock−.18` | — | 冲刺路线风险 | 爆闪、`radio` |
| E5 尘卷风 | `soft+` | — | 小范围尘 | **刮开样本**、`roverFilm+` | `survey` 合同 | 旋转粒子柱 |
| E6 风暴眼 | 短暂抓地恢复 | — | 能见度恢复 | **刮开样本** | `eye` 模板 | 雾散、低通恢复 |
| E7 沙阻 | 限速/抓地 | — | chart 路段 | — | `drift` 模板、ETA | 车辙、扬尘 |
| E8 积尘 | — | 出力 −25–55% | — | 车身/阵列 | 吹扫任务 | `film-row`、清洗音 |

---

## 8. 预报与无线电（Forecast & Radio）

### 8.1 三条渠道（与 m11 的电台章节直接对接）

| 频道 | 名称 | 数据来源 | 更新 | 特点 |
|---|---|---|---|---|
| WX-1 | 基地气象台 | `StormSystem.forecastAt(focus)`，σ 基准 | 5 s | 默认；只报最近威胁单体 + 地图锥 |
| WX-2 | 外环观测网 | 同上，`stationLevel=1/2` 乘 σ×0.85/0.72 | 5 s | 需扫描 `LANDMARKS[0] 风暴观测阵列`（`frontierPlan.js:14`，坐标 -126,-126）与/或到访 `SITES[0] 深空天文台`（`frontierPlan.js:5`，坐标 0,-175）；`landmarkMask()&1`、`siteMask()&1`（`frontier.js:13-22`） |
| WX-3 | 任务频道 | `reserve()` 的任务预约：`lead` 与目标点 | 事件驱动 | 只报「你的任务窗口」：如「复电四区，然后 100 秒」 |

> 1.4 的 `audio.radio('good'|'bad')`（`audio.js:481`）继续当提示音，不新增语音资产（m11 的 VO 另算）；字幕写进 `#context` / toast，符合「无 3D 角色动画的低成本演出」。

### 8.2 `Forecast` 结构（可存档、可断言）

```json
{ "id": "c3-20261224T061505", "cellId": 3, "issuedAt": 374.5, "target": "focus",
  "lead": 62.0, "eta": 96.4, "bearingDeg": 251.3, "intensity": 0.64,
  "sigmaEta": 9.2, "sigmaBearing": 4.79, "sigmaI": 0.077,
  "coneDeg": 7.9, "pWindow": 0.898, "visibilityM": 96.0,
  "stationLevel": 1, "exact": false, "textKey": "forecast.front.soon" }
```

### 8.3 误差模型（**这是和 1.4 精确倒计时最本质的差别**）

```
k_s = 0.85 ^ stationLevel            // 0,1,2 座站在线
σ_eta(L)     = k_s · (3.0 + 0.10·L)  秒
σ_bearing(L) = k_s · (2.0 + 0.045·L) 度   (下限 1.5°)
σ_I(L)       = k_s · (0.04 + 0.0006·L)
锥半角 coneDeg = 1.645 · σ_bearing(L)       // 90% 置信锥
pWindow      = 2·Φ(15/σ_eta) − 1            // 「ETA ±15 s 内到达」的概率
误差抽样：e_eta = σ_eta·z1, e_bearing=σ_bearing·z2, e_I=σ_I·z3,
z_k = 由 hash(seed_cell, issueTick, targetId, k) 生成的 Box-Muller 正态
```

**复算表（N=20 000/档，`sim_out.txt` F 段）**

| 提前量 L | σ_eta | ETA MAE | 90% 区间覆盖 | σ_bearing | 方位 MAE | σ_I | 强度 MAE |
|---|---|---|---|---|---|---|---|
| 30 s | 6.0 s | 4.8 s | 0.898 | 3.35° | 2.66° | 0.058 | 0.046 |
| 60 s | 9.0 s | **7.2 s** | **0.897** | 4.7° | **3.73°** | 0.076 | 0.061 |
| 90 s | 12.0 s | 9.6 s | 0.903 | 6.05° | 4.85° | 0.094 | 0.075 |
| 120 s | 15.0 s | 11.9 s | 0.903 | 7.4° | 5.86° | 0.112 | 0.089 |
| 180 s | 21.0 s | 16.7 s | 0.896 | 10.1° | 8.05° | 0.148 | 0.117 |

**Brier（事件＝真实到达落在预报窗 ±10 s 内；`μ̂~N(0,25)`，真值 `~N(μ̂,σ_eta)`，30 000 次）**

| L | Brier(概率预报) | Brier(点预报) | Brier(气候态) | 基准率 |
|---|---|---|---|---|
| 30 s | 0.096 | 0.138 | 0.211 | .30 |
| 60 s | **0.134** | 0.203 | 0.207 | .29 |
| 120 s | 0.170 | 0.296 | 0.199 | .27 |
| 180 s | 0.171 | 0.330 | 0.183 | .24 |

读法：概率预报在 ≤120 s 内都优于点预报与气候态；180 s 时已逼近气候态（0.171 vs 0.183，窗口 ±10 s 对 21 s 误差太窄）→ **180 s 以外只报「有风暴」不报概率**，避免假精度。验收线：L=60 s 时 MAE_eta≤8 s、MAE_bearing≤5°、MAE_I≤0.08、cov∈[0.88,0.92]、Brier≤0.18（AC-11/12）。

### 8.4 两层真相：什么时候给精确倒计时

| 距离/状态 | 渠道说法 | `exact` | 例子 |
|---|---|---|---|
| `watch/front` 内（≤42 s） | HUD 精确倒计时（沿用 1.4） | true | `⚠ 沙暴前沿 00:07` |
| 42 s < eta ≤ 180 s | 预报：`ETA ± σ` + 概率 | false | `⚠ 沙暴逼近 01:36 ±9s · 90%` |
| >180 s 或只有天气底噪 | 存在性：「西侧有单体生成」 | false | `西侧单体 · 预计 3 分钟后进入观测圈` |
| 自然 `calm` 倒计时（1.4 1.x 已有） | slice 保持 1.4；full 只显示「下一场（预报）」不给精确 | false | `晴朗 · 下一场沙暴 ~02:40` |

> 实现：`weatherLabel()` 里把 `o.in` 的格式按 `o.exact` 分支：true 用 `mmss(o.in)`（沿用 1.4）；false 在时间后追加 `±{σ}s`。`o.exact` 由 `StormSystem.outlook` 给。1.4 的 `storm-beat-probe` 在 slice 模式仍读 `exact=true`（因为 slice 走相位机），不受影响。

### 8.5 观测站与预报质量

```
stationLevel = (landmarkMask() & 1 ? 1 : 0) + (siteMask() & 1 ? 1 : 0)   // 0..2
k_s = 0.85^stationLevel    // 0: 1.00 ; 1: 0.85 ; 2: 0.7225
```
地图上显示「预报精度 100% / 85% / 72%」；这给 1.4 已有的「扫描地标」（`scanLandmark`）与「四站」增加一个具体玩法回报，同时不新增地图 UI 类型（复用 chart 的 `landmarks` 位）。

### 8.6 电台文案格式与 8 条模板（中英，i18n key）

**格式**：`[通道 时钟] 内容 · 方位/距离/ETA 区间/能见度`。中文标点全角，英文半角；单位统一 m / km / mm:ss。

| key | 中文 | English |
|---|---|---|
| `forecast.watch` | `⚠ {ch} 沙暴前沿 {eta} ±{sig}s · 能见度 {m} m` | `⚠ {ch} front in {eta} ±{sig}s · vis {m} m` |
| `forecast.approach` | `{ch} 单体自{dir}来，预计 {eta} 后到达 · 强度 {i}%` | `{ch} cell from {dir}, ETA {eta} · strength {i}%` |
| `forecast.far` | `{ch} {dir}方出现单体，尚未进入观测圈` | `{ch} cell forming {dir}, outside the ring` |
| `forecast.random` | `{ch} 预计 {eta} 抵达，{p}% 概率落在 ±15 s 内` | `{ch} ETA {eta}, {p}% within ±15 s` |
| `forecast.clear` | `{ch} 未来两分钟无风暴接近` | `{ch} clear for the next two minutes` |
| `forecast.eye` | `{ch} 风暴眼经过 · 窗口 {eta}s` | `{ch} storm eye passing · {eta}s window` |
| `forecast.station` | `观测阵列上线，预报精度 {p}%` | `Weather array online · forecast {p}%` |
| `weather.label.drift` | `沙阻路段 · 车速受限` | `Drifted road · speed limited` |

方位词只用 8 个方位（N/NE/E/SE/S/SW/W/NW → 北/东北/…），与 chart 的指南针一致（`chart.js` 内 `COMPASS` 逻辑；`siteName` 注释 1350 行提醒「chart 与 config 的东南西北不要混」——**所有方位由 `bearingDeg` 转 8 方位，禁止用 x/z 正负口头描述**）。

### 8.7 预报验证（离线全跑，不依赖浏览器）

- 在 `stormSystem` 里 `verifyForecast(2000)`：固定 `seed`，跑 2000 次签发→到点比对，输出 `{maeEta, maeBearing, maeI, coverage, brier}`；阈值见 AC-11/12。
- 结果写进 `window.__RSB.stormSystem().verify`（dev build）供 `tools/storm-sys-probe.mjs` 读取。

---

## 9. 风暴 × 道路 × 任务 × 合同

### 9.1 道路段数据模型（从现有路网派生，不新建地图）

```
RoadSegment = { id, a:[x,z], b:[x,z], len, hw:6, shelter:0..1, paved:0..1, zone }
```

- **切段规则**：所有折线（`plan.js:32-37` 的 4 条街道：西/东大道 x=±30, z∈[-90,90]；南/北街 z=±30, x∈[-90,90]；`frontierPlan.js:2` 的 RING=175 环线与 8 条连接道；3A 地图由 m12 的道路图）在交叉点切开；每段 ≤125 m。1.4：约 20 段（4×180 m 街=8 段取 90 m 切 + 环线 1 100 m≈9 段 + 连接道≈3 段）。3A（12–15 km 路网）：**约 96–120 段**。
- **`shelter`**：由 `gradedAt/h` 与两侧地块覆盖估计：`shelter = clamp(0.5·builtNear + 0.25·canyon, 0, 2/3)`（简化：城区段 0.5，外环空旷段 0）。
- **采样**：每段取中点 `mid=(a+b)/2` 的 `local(mid)`（1 次），2 Hz；`exposure_seg = local(mid)`。
- **累积**：

```
dD/dt = K_DRIFT · max(0, local(mid)) · (1 − 0.5·shelter)        K_DRIFT = 0.006 /s
D 上限 1；干燥慢衰减 −0.0004/s；不在风暴中且 D>0 时也按此衰减
车轮清理： rover 距段 ≤ hw+2 m 且 speed>1.5 时  D −= 0.004·ds_m   （每驶过 125 m 清 0.50）
T-8 清理系数 ×1.5（越野/皮卡任务门槛，与 Rig Lab 对接）
```

**复算数值**（120 s 暴露）：

| 段暴露 `local` | 一场后 D | 速度系数 `1−.45D` | 两场后 |
|---|---|---|---|
| 0.3 | 0.22 | 0.90 | 0.43 |
| 0.5 | 0.36 | 0.84 | 0.72 |
| 0.7 | **0.50** | **0.77** | **1.00**（封顶） |
| 0.9 | 0.65 | 0.71 | 1.00 |

**阈值表**：`D<0.25` 正常；`0.25–0.75` 浮沙（`soft += 0.35·D`）；`D≥0.75` 沙阻（`soft += 0.35·D`；且 RD-06 限速 5 m/s、T-8 8 m/s，由 main 在 `drive()` 前对 `inp.gas` 数值封顶实现，不动 `physics.js`）。**永不生成碰撞体**。

### 9.2 路线 ETA 与限时公式（替代 1.4 手填 `limit`）

```
T_route = Σ_seg L_seg / ( v_ref · (1 − 0.45·D_seg) · (1 − 0.18·soft_seg) ) + 5·N_stops
v_ref = 16 m/s (RD-06) | 19 m/s (T-8)          // ≈0.5·v_max，含转向/起步的保守均速（1.4 实测 10.7–12 m/s 是赛道含弯）
limit  = ceil( Σ L / (v_ref·0.80) · (1 + 0.30·E_route) + 5·N_stops + 18 )
E_route = Σ (L_seg·local(mid)) / Σ L_seg       // 距离加权暴露
```

**代入复算**：`(1200 m, 3 站, E=0.6) → 144 s`；`(2400 m, 4 站, E=0.6) → 260 s`；`(600 m, 2 站, E=0.4) → 81 s`。1.4 的 `stormRelay`（RING=175，周长 1 100 m，4 站，138 s）用旧常数（v_ref≈16，环线 clear 69 s + 4 停 20 s + 风暴余量 ≈ 138）**保持 138 s 不动**；3A 新委托用公式生成。验收：自动跑线（复用 `tools/sol/drive.mjs` 的固定时间步）实测时间在 `limit` 的 [0.85, 1.0] 区间内（AC-15），避免「时间不够」或「白送」。

### 9.3 任务导演 API：`reserve()`

```js
const cellId = stormSys.reserve({ tag:'beat:samples', lead:100, at:{x:0,z:0}, kind:'front', intensity:0.78 })
// 语义：在 now+lead 秒时，该单体的前沿（edge+BAND）正好扫过 at；承诺在 lead 内不随机生成第二场挤占槽位
```
- 实现：`c = at − v̂·(lead·v + slab/2 + band)`，`age=0`，`reservedBy=tag`，`I=I0`；方向 `v̂` 默认由 `at → 世界中心` 反向加 0..±20° 抖动（世界中心在 `at` 下风方向时从外侧来）。
- 与现有语义映射：`stormField.arm(48)`（`main.js:983`）在 full 模式改为 `sys.reserve({tag:'samples', lead:48, at: sampleCentroid})`；`holdSky()` = `reservedOnly=true`（只跑预约、不掷骰子）；`freeSky()` = `reservedOnly=false`。
- `reserve` 必须保证：如果 `lead < 当前已有同目标单体 ETA`，新单体直接替换旧预约（不叠两堵墙压同一个点）；这解决 1.4 `pendingLead`（`storm.js:95-106`）只排队不能取消的局限。

### 9.4 现有钩子改造表 + 4 个新模板

| 钩子 | 现状 | 改造 | 人日 |
|---|---|---|---|
| 样本任务 `arm(48)` | `main.js:983` | full 模式改 `reserve({lead:48, at:SAMPLES_CENTER})`；slice 保持 arm | S |
| 发射窗口 | `main.js:1489-1508` | `timeToClear(pad)` ← `sys.timeToClear`；`exact` 显示 | S |
| 风暴转运 | `deliveries.js:21-24` 138 s | 保留 138 s；3A 同类委托用 §9.2 公式；`packageStep` 增加 `ctx.drift` 修正（在沙阻段停车卸货 +0.4 s 惩罚） | S |
| 风暴压测合同 | `contracts.js:55-62,118` | `ctx.storm` 已有；改由 `ctx.storm = local≥0.35`，并加 `ctx.eye`、`ctx.drift` | S |
| **新模板 `eye` 风暴眼采样** | — | 目标点必须落在某单体的眼窗内；`stepContract` 读 `ctx.eye && ctx.cellId===target.cellId`；奖励 `reward: 680 + 40·sol` | M |
| **新模板 `drift` 清路** | — | 目标为 3 段 `D≥0.75` 的路段；`ctx.driftAt(seg)`；完成后 `D` 清零 + 奖励 `520 + 30·sol` | M |
| **新模板 `relay`（风暴版）** | — | 3 个观测站/天线，要求在 `whiteout/lightning` 期间保持移动；`ctx.storm && ctx.visibility<120` | M |
| **新模板 `escort` 风暴营救** | — | 在单体路径上生成求救信号（复用 `rescue`/`patrol` 的 4 站框架）；`lead` 预约保证风暴压着时间窗 | L |

**合同奖励公式（供 m7 对齐）**：`reward = base + 40·sol + 60·targets + riskBonus`，`riskBonus = round(120·E_route)`（0–120）；风暴类模板另加 `stormBonus=80` 若在 `local≥0.35` 时完成。所有模板数据进 `contracts.js:25-66` 的 `TEMPLATES`，保持 `data-first` 原则。

### 9.5 内容体量乘数（Living Storm 系统化产出清单，与 m5/m7 合并）

| # | 内容单元 | 类型 | 系统化产出 | 手写量（人日） | 预计玩家分钟 |
|---|---|---|---|---|---|
| 1 | 风墙取晶（现有主线） | 手写 beat | 复用 `arm(48)` | 0（已有） | 2–4 |
| 2 | 发射窗口等待（现有） | 手写 beat | 复用 `timeToClear` | 0（已有） | 0.5–1 |
| 3 | 风暴转运（现有货运） | 手写路线 | 限时公式自动 | 0（已有） | 2–3 |
| 4 | 风暴压测（现有合同） | 模板 | `ctx.storm` | 0.5 | 2–4 / 次 |
| 5 | 风暴眼采样 | 新模板 | 参数化：点×眼窗 | 1 | 3–5 |
| 6 | 沙阻清路 | 新模板 | 参数化：段×D | 1 | 3–6 |
| 7 | 静电盲航回程 | 事件 beat | 雷电+NAV 自动 | 0.5 | 1–3 |
| 8 | 尘卷风样本 | 事件 beat | 尘卷风+updateSand | 1 | 1–2 |
| 9 | 预报改道 / 夜班延误 | 调度修饰 | 预报→任务窗口 | 1 | 1–3 / 班 |
| 10 | 夜间风暴营救 | 救援 beat | rescue 框架 + reserve | 1.5 | 3–5 |
| 11 | 暴后吹扫（现有 film 循环） | 系统循环 | FILM | 0（已有） | 1–2 / 场 |
| 12 | 三幕大风暴节点 | 叙事 beat | 单幕一次性 reserve + 对白 | 1.5 | 4–6 |

合计新增手写约 **8 人日**，激活 12 个内容单元 / 约 25–40 分钟的主线+支线体验；200+ 程序化合同（m7）里的风暴标签由 §9.3/§9.4 的模板与 `ctx` 统一消费。**这是 Living Storm 对「内容体量」支柱的交付方式：1 套系统 × 12 个单元，不是 12 个手写脚本。**

---

## 10. UI / UX（复用 Afterglow 现有 DOM，不复活死 UI）

### 10.1 现状约束（m10 已核实，这里再钉一次）

- `src/afterglow.css:56` 用 `!important` 隐藏了 `#mission-panel,#info-card,#objective-arrow,#mute-fab,#tele-hint,#grid-row,#race-hud,#drone-controls,#tb-quality`。**不要往这些 id 里塞风暴 UI**。
- 实际在用的 HUD 容器：`#brief`（左上层板，index.html:31）、`#topbar`（index.html:63，含 `#tb-time/#tb-weather/#tb-quality/#tb-fps`）、`#toast`（index.html:66）、`#context`（index.html:34）、`#nav-chip`（index.html:69）、`#film-row`（index.html:57）、`#scope`（guidance 罗盘，index.html:33）。
- `UI.setTop(time, weather, quality, fps, surface)` 在 `src/ui.js:146-148`：`$('tb-weather').textContent = tx(weather)`。
- 字号地板 12 px、对比度 below45=0、宽度：`#topbar` max-width 42vw（`afterglow.css:67`）；小屏 `@media(max-width:720px)` 时 `--u:12px`、`#film-row{display:none}`（`afterglow.css:117`）。

### 10.2 关键屏 ASCII 线框

**A. Topbar 天气芯片（`#tb-weather`，单行，≤18 个中文字符或 44 列 ASCII）**

```
晴天      [ LMT 06:42 │ 晴朗 · 下一场沙暴 ~02:40 │ PRD-06 · 60 FPS ]
预报      [ LMT 06:44 │ ⚠ 沙暴逼近 01:36 ±9s · 能见度 310m │ … ]
前沿(42s) [ LMT 06:46 │ ⚠ 沙暴前沿 00:07 │ … ]
过境      [ LMT 06:47 │ ◈ 沙暴过境 · 阵列积尘 35% │ … ]
眼        [ LMT 06:48 │ ◉ 风暴眼 00:12 · 能见度 151m │ … ]
暴后      [ LMT 06:52 │ 暴后降尘 00:48 · 阵列积尘 62% │ … ]
沙阻      [ LMT 06:53 │ 晴朗 │ ⚠ 2 段沙阻 │ … ]  → 并入 #nav-chip 尾部
```
- 实现：`weatherLabel()` 返回纯字符串 + `UI.setTop` 追加 `$('tb-weather').dataset = {phase, eta, sigma, vis, exact}`（AC-21 用 CDP 读 dataset，不读颜色）。
- 文案长度超限时截断到 `·` 前，完整内容在 `#context`/地图面板（防止 42vw 溢出）。

**B. 预报/电台面板（点击 `#tb-weather` 或 `#context` 展开，`#sheet` 样式复用，无需新 overlay）**

```
┌─ 气象台 · WX-1 ───────────────────────── 精度 85% ─┐
│ 现在   晴朗 · 能见度 462 m · 风 偏西 6 m/s          │
│ 单体 A 自 西南 来 · 强度 64% · 预计 01:36 ±9 s      │
│        到达 中央广场 · 90% 概率 ±15 s 内 · 锥 ±7.9° │
│ 观测   风暴观测阵列 已上线 · 深空天文台 未到访       │
│ 道路   沙阻 0 段 · 浮沙 2 段（外环东）               │
│ 提示   进入沙暴后信标会失锁；亮着的光台是地标         │
└─────────────────────────────────────────────────┘
```
- 电台日志：`#context` 一次只留最新一条（现有单行样式）；`#toast` 3.4 s 弹事件（现有 `announce`）；完整日志进暂停/地图 sheet（复用 `#sheet`，不新增常驻 DOM）。

**C. 地图风暴层（`chart.js:384 draw(st)`，400 px 画布；开图时每帧画缓存）**

```
┌──────────── MAP 400×400 ──────────────────────┐
│        ·· 预报锥 ······                         │
│     ╱  (虚线 ±7.9°)                            │
│   ▒▒▒▒▒ 墙体：前缘弧线 + 移动箭头 →              │
│  ▒ A  ▒  单体盘：内圈=核心 I，外圈=halfWidth     │
│   ▒▒▒▒▒  标签 "A · 64% · 01:36"                 │
│      · 预报锥 ··          ⌂ 中央广场            │
│    ▓▓▓▓ 沙阻路段（琥珀）  · 你 ▲                │
│    ▒ B ▒ 第二单体（幕2+）                        │
│  图例: ━ 铺装路  ▓ 沙阻  ▒ 尘墙  风车=观测阵列    │
└────────────────────────────────────────────────┘
```
- 接口：`drawTeleMap()`（`main.js:260-273`）在 `chart.draw({...})` 里加 `storm: stormSys.chartState(phys)`；`chart.js` live 层在道路后、rover 前绘制：
  - 每个单体：按 `x,z` 映射 `P()`；画 `halfWidth` 椭圆（风轴对齐，用两条贝塞尔或旋转 ellipse）、前缘弧、箭头；`alpha=0.18+0.35·I`；
  - 预报锥：从单体中心沿 `bearing` 画 ±`coneDeg` 虚线扇形，长度 `min(v·pWindow, R_WORLD)`；
  - 沙阻段：`D≥0.75` 用琥珀粗线 + 斑点；`0.25–0.75` 细琥珀；
  - 观测站覆盖：WX 站（-126,-126）画 400 m 虚线圈（可选）。
- 色弱约束：**形状 + 文字**为主，颜色为辅：单体=圆盘+条纹，沙阻=点线，锥=虚线；`CYAN/#5fd4e8` 与 `AMBER/#ffbe5c` 在 chart 现有 `INK` 底上对比度均 >4.5:1（沿用 m10 的 hud 审计口径）。

**D. 事件 toast / 导航条**

```
#toast      ⚡ 静电放电 · 信标抖动 12%        （1.8 s）
#nav-chip   信标失锁 34% · 能见度 88m · 地标 1
#film-row   阵列积尘 62% ██████░░░░  车身 41% ████░░░░░░
#context    ⚠ 白化 — 靠地标驾驶，或停车等 10 秒
```
- `#nav-chip` 现有 `tag/val/tail` 三 span（index.html:69）；把 `tail` 从「地标 N」改成「地标 N · 能见度 000m」（`#nav-chip` 在 index.html:69；`updateNav` 在 main.js:1447-1475；`__RSB.nav` 在 main.js:2992-2997 读 chip）。slice 里 `#nav-chip` 只在 `nav.blind` 出现（现有 CSS 控制）。

### 10.3 交互与可达性

- **不新增按键**：`M` 开地图（现有）；点击 `#tb-weather` 展开预报面板（触屏可达，`pointer-events:auto`）；暂停 sheet 里读电台日志。键盘已有键位表（m11 核实 W/A/S/D/Space/Shift/E/G/M/Tab/1-7/P/C/H/V/T/N/R/L/方向/Esc 占用）→ 风暴全被动 + 地图/点击，**不抢键**。
- 手柄：不承诺（与 `docs/Afterglow-release.md` 一致；input.js 仅驾驶轴）。
- Steam Deck 800p：`--u:12px` 时 topbar ≤42vw；天气芯片只保留「状态+主时间」，`±σ` 在 tooltip/面板；地图面板在 `@media(max-width:720px)` 已是 36vw（`afterglow.css:117`），风暴层沿用同一画布。
- 色弱：状态不只靠颜色：`⚠/◈/◉` 三种图标 + 文案 + `dataset.phase`；沙阻用点线纹理；眼用双圈。
- 动效：toast 用现有 `show` 类，不新增 keyframes（m10 的 `prefers-reduced-motion` 审计通过）。

### 10.4 新增 i18n key（zh/en，可直接进 `src/i18n.js` / `common.js` 现有 tr 机制）

| key | 中文 | English |
|---|---|---|
| `tb.calm.next` | `下一场沙暴 ~{t}` | `next storm ~{t}` |
| `tb.watch` | `沙暴逼近 {t} ±{s}s` | `storm in {t} ±{s}s` |
| `tb.front` | `沙暴前沿 {t}` | `front {t}` |
| `tb.peak` | `沙暴过境` | `storm passing` |
| `tb.eye` | `风暴眼 {t}` | `eye {t}` |
| `tb.after` | `暴后降尘 {t}` | `dust settling {t}` |
| `tb.drift` | `{n} 段沙阻` | `{n} drifted` |
| `toast.lightning` | `⚡ 静电放电 · 信标抖动` | `⚡ Static discharge · beacon shaken` |
| `toast.whiteout` | `⚠ 白化 — 靠地标驾驶或停车` | `⚠ Whiteout — drive by landmarks or stop` |
| `toast.eye` | `◉ 风暴眼 · {t}s — 样本点露出来了` | `◉ Eye · {t}s — sample sites exposed` |
| `toast.drift` | `沙阻路段 · 车速受限` | `Drifted road · speed limited` |
| `toast.devils` | `尘卷风 · 样本被刮开` | `Dust devil · sample uncovered` |

---

## 11. 数据模型与存档 schema

### 11.1 存档（localStorage，沿用 `saveGame/restoreRun` 的 JSON）

```jsonc
// save.weather  —— 1.4 原样保留（local 主控 StormField 的快照；slice 模式唯一写入）
"weather": { "gust":0.2, "gustEnv":0.12, "tick":128.4, "veer":128.4, "scheduled":false,
  "pendingLead":0, "dustLoad":0.18, "phase":"watch", "t":11.2, "hold":42,
  "edge":-210.4, "trail":-470.4, "amplitude":0.2, "speed":9.0,
  "heading":2.41, "h0":2.41, "wx":-0.75, "wz":0.67 },

// save.stormSys —— 3A full 模式新增；1.4 读档没有此键 → 走 legacy 路径（见 11.2）
"stormSys": {
  "v": 1,
  "sol": 12, "seed": 15934, "spawnIx": 7, "nextSpawnAt": 421.0, "maxActive": 2,
  "reservedOnly": false,
  "cells": [
    // 紧凑数组：[id, kind, x, z, heading, speed, I, Q, age, ttl, eyeFlags, reservedTag?]
    [ 3, 0, 412.5, -180.2, 2.41, 22.8, 0.64, 0.38, 48.2, 180, 1, null ],
    [ 4, 1, -1260.0, 410.0, 0.62, 28.9, 0.42, 0.21, 12.0, 150, 0, null ]
  ],
  "roadDrift": [ [ "ring-3", 0.52 ], [ "east-2", 0.31 ] ],   // 稀疏：只存 >0.01
  "forecast": { "cellId":3, "issuedAt":374.5, "eta":96.4, "sigmaEta":9.2,
                "bearingDeg":251.3, "intensity":0.64, "issueTick":749 },
  "stats": { "strikes": 1, "devils": 2, "eyes": 0, "driftCleared": 1 }
}
```

**体积预算**：未压缩 JSON 典型 < **1.2 KB**（3 cells ≈ 330 B，roadDrift 稀疏 ≤20 对 ≈ 260 B，forecast ≈ 140 B，头 ≈ 200 B，stats ≈ 60 B）；相对 1.4 存档增量 <2.5 KB 上限（AC-22）。

**确定性**：`seed` 在 `StormSystem` 构造时由 `(save.sol, save.seed)` 固定；所有 `Math.random` 替换为 `seeded()` 抽取；恢复时直接载入 cells 状态（不靠重放），但重放同样结果（AC-05 用同 seed 两次 run 的 SHA 比较）。

### 11.2 迁移与兼容

| 场景 | 行为 |
|---|---|
| 1.4 旧档载入 3A | 无 `save.stormSys` → `StormSystem.restoreLegacy(save.weather)`：`mode` 保持 'slice' 单场，`StormField` 原样 `Object.assign`（`main.js:565-566` 保留）；玩家继续当前风暴相位，不丢档 |
| 3A 存档载入 1.4 | 旧代码忽略 `stormSys` 键；`save.weather` 仍完整 → 可回退 |
| `slice` 模式 `storeRun` | 不写 `stormSys`（JSON 键集与 1.4 完全一致，AC-02） |
| 未来改公式 | `stormSys.v` 版本号；读档时若 `v` 不匹配，cells 重新用 `seed+spawnIx` 生成（不崩） |

### 11.3 `window.__RSB` 新增测试钩子（dev build，`main.js:2891` 块）

```js
stormSystem: () => ({
  mode, cells: cells.map(compact), roadDrift: [...], forecast: lastForecast,
  outlook: stormSys.outlook(phys), visibility: stormSys.visibilityAt(phys),
  verify: stormSys.verify, events: lastEvents
}),
stormStepSys: (n=600, dt=0.2) => { for (...) stormSys.step(dt, phys, envState); return ... },
stormReserve: (opts) => stormSys.reserve(opts),
stormDrift: (segId) => stormSys.roadDrift.get(segId) ?? 0,
```
**保留**现有 `storm/outlook/armStorm/clearSky/pinStorm/unpinStorm/stormRef/stormWallRef/stormLayers/stormStep/stormBeats/film`（`main.js:2931-3020,3150,3224`）不动——现有 6 个探针继续用它们。

---

## 12. 文件映射与改造点清单（主程可直接拆任务）

> 只列需要动或必须了解的文件；**行号基于 commit fe0115e**。S ≤0.5 人日，M 1–2 人日，L 3–5 人日。

| 文件 | 现有行号（证据） | 现状 | 改造（增量、可回归） | 大小 |
|---|---|---|---|---|
| `src/world/stormSystem.js` | **新增** | — | `StormSystem` + `StormCell` + director + forecast + roadDrift + events + serialize（~550 行，含注释） | L |
| `src/world/storm.js` | 23–37,41–388,328–348,337,390–551 | 单场相位机 + 墙 | ① `constructor` 加 `this.sampler=null`；② `local()` 首行 `if(this.sampler) return this.sampler(x,z)`；③ 新增 `applyCell(cell,dt)`（full 驱动）；④ 抽取 `coverage/local` 纯函数供双向调用（保持 slice 等价）；**不改常量、不改墙 shader** | M |
| `src/world/forecast.js` | **新增** | — | σ 公式、Box-Muller 种子误差、`pWindow/cone`、`verifyForecast()` 纯函数（无 THREE 依赖，node/python 均可测） | S |
| `src/world/stormConfig.js`（或并入 config.js） | `config.js:20-24,54-71` | `QUALITIES`/`ZONES` | `STORM_SLICE`/`STORM3A` 常量、`ZONE_STORM`（每区 `shelter/sand`）、`FOG_BASE` 两档 | S |
| `src/world/environment.js` | 17,109,131,137,188–197,203,216–220 | 雾/太阳/状态 | `FOG_BASE` 可配；3A 探针 `[60,180,420]` 与 `SUN_PATH` 扩；`state.visibility` 输出；其余公式不动 | S |
| `src/main.js` | 408–409;532–534;565–566;976–983;1160–1216;1242–1261;1308–1428;1434–1475;1489–1508;2120–2127;2109;2891+;2931–3020;3150;3224 | 单场接线 | 建 `stormSys`；weatherLabel 用 `outlook` + ±σ；`launchWindowHold` 用 `timeToClear(pad)`；`exposure()` 改 `sys.exposureAt`；`soft` 加 `0.35·drift`；`storeRun/restoreRun` 写/读 `stormSys`；`drawTeleMap` 传 `storm`；`__RSB` 加钩子 | M |
| `src/ui/chart.js` | 159,384,549 | 地图无风暴 | `draw(st)` 加 `st.storm`：单体椭圆/锥/沙阻段/观测圈（~70 行）；`toWorld` 不变 | M |
| `src/ui/radar.js` | 1–168，`RADAR_R=70`，无 import | **死代码** | **切片不动**；若 1.0 要常驻小雷达：新建 `#radar` 画布并 import `createRadar`，把 `RADAR_R` 做成参数（zoom 70/400/1800），顺带删死代码风险 | S（可选） |
| `src/ui.js` | 146–148 `setTop` | 只写 textContent | 追加 `#tb-weather.dataset.{phase,eta,sigma,vis,exact}`；`setWeatherDetail`；不改签名（可选第 6 参） | S |
| `src/afterglow.css` | 56 隐藏表;67 topbar;82 context;93 nav-chip;117 小屏 | HUD 样式 | 只加：`.tb-weather` 状态色变量（不新增高对比度风险）、预报 sheet 行、沙阻图例；不复活 56 行隐藏项 | S |
| `src/fx/particles.js` | 464–476,487,495–535 | 三层粒子 | 无需改（`field.local` 已是 sampler）；尘卷风复用 `fx.sandblast` 或新 120 精灵池（P1） | S |
| `src/audio/audio.js` | 283,352–357,481 | 风噪/低通/radio | 新增 `lightning()`（噪声短爆，复用 `nb`）；`Q` 静电嗡鸣（P2）；其余靠 `stormF` 自动 | S |
| `src/vehicle/physics.js` | 4,16–18,97,104–105,131,152 | 物理 | **不改**；沙阻通过 `wind.soft` 与 main 侧限速实现 | 0 |
| `src/contracts.js` | 25–66,107–128（118） | 4 模板 | 加 `eye/drift/relay/escort` 模板；`stepContract` 读 `ctx.eye/ctx.driftAt`；奖励公式 | M |
| `src/deliveries.js` | 21–24,30–46,48–63 | stormRelay 138 s | 保留 138；`ctx.drift` 停车惩罚；3A 用 §9.2 公式 | S |
| `src/dispatch.js` | 14–15,44 | 120 s 夜班 | 可选：夜班 25% 概率插入一场 `reserve` 预报窗（P2） | S |
| `src/world/height.js` | 646,670,687,739,747 | `heightAt/pavedAt/roadAt/surfaceSlope/surfaceType` | **只读复用**（`A`/`P`/`R_t` 数据源），不改 | 0 |
| `src/world/frontierPlan.js` | 2,4–9,10,13–17 | RING/SITES/LANDMARKS | 只读：`LANDMARKS[0]` = 风暴观测阵列，`SITES[0]` = 深空天文台（观测站 0/1） | 0 |
| `src/frontier.js` | 13–22 | `siteMask/landmarkMask` | 只读：`stationLevel` 数据源 | 0 |
| `src/utils/noise.js` | 15,34–38 | fbm/smoothstep/clamp/lerp | 只读复用；`seeded` 可复用 `contracts.js:10` 或 `mulberry32`（noise.js:29） | 0 |
| 测试工具（新） | `tools/storm-*.js` 现有 | 6 个 storm 探针 + `cdp-frame-cost.mjs` | 新增 `tools/storm-sys-probe.mjs`（确定性/边界/预报/存档/切片等价），扩展 `storm-front-probe` 的 AB 对照（双单体） | M |

**明确不碰**：`src/world/storm.js` 的墙 shader 与几何（390–551）、`src/world/terrain.js`、`src/world/props.js`、`src/world/plan.js`、`docs/*`、`public/*`。

## 13. 性能预算与测量协议

### 13.1 基线（真实测量，非本环境）

| 场景 | 条件 | 帧回调均值 | 来源 |
|---|---|---|---|
| 起点 300 帧 | 1920×1080 高质量，RTX 5060 Laptop，Chromium | ≈130 fps | `docs/Afterglow-release.md` 性能抽样行 |
| 接近发射台 180 帧 | 同上 | ≈151 fps | 同上 |
| 沙暴 300 帧 | 同上 | **≈75 fps** | 同上 |
| 帧成本尺 | `tools/cdp-frame-cost.mjs`（pin 太阳 el=18°、1080p、shadow 预算） | 47.1→53.4 fps（阴影预算开/关） | `src/config.js:15-19` 注释 |
| 1.4 满风暴雾 | `ρ=.03075` | D50 27.1 m | §5 复算 |

> 本 VM 无 `node`/`node_modules`（`node --version` → command not found），**未运行任何 CDP 探针**；下表预算是从源码调用点与 1.4 实测推出来的目标，验收时必须用 AC-28/29 的协议在开发机复测。

### 13.2 CPU 预算

| 项 | 1.4 现状（静态点数） | 3A 目标 | 预算 | 说明 |
|---|---|---|---|---|
| `StormSystem.step` | — | 5 Hz 固定步 | ≤0.30 ms / tick（=0.025 ms/帧均值） | 3 单体 ODE + 合并 + 生成；JS 纯算术 |
| `local()` 总调用 | 固定 ~27/帧（env 9、rigs 7、samples 9、nav/launch 2）+ 粒子最坏 ~127（hi，`sim_out` I 段） | +~8/帧（24 阵列、12 样本、道路 240/s、区域 28/s） | **≤220 次/帧**，单次 ≤0.5 µs（早退 + 包围圆剔除） | `coverage<=0` 早退已在 `storm.js:339`；多体先算 `lat` 再 fbm |
| 预报签发 | — | 5 s 一次 × 3 目标 | ≤0.05 ms / 次 | 标量算术 |
| 道路沙阻 | — | 2 Hz × 120 段 | 240 次 `local`/s ≈ 4/帧 | 中点采样 |
| 地图风暴层 | 0 | 开图时 10 Hz | ≤0.3 ms / 帧（Canvas2D，400 px） | 只画椭圆/线/字 |
| 存档 | 每 4 s（`main.js:2109`） | +≤1.2 KB JSON | ≤0.1 ms / 次 | 稀疏数组 |
| **CPU 总计** | — | — | **新增 ≤0.4 ms/帧（hi，60 fps 的 2.4%）** | 超线先砍次级单体墙/粒子再砍采样率 |

### 13.3 GPU / 内存 / 加载预算

| 项 | 预算 | 做法 |
|---|---|---|
| 主控尘墙 | 沿用现有 `88×22` 平面（`storm.js:390`），**不加新 pass** | 只在 `amplitude>0.02` 时可见（现有） |
| 次单体墙 | **最多 1 面**；距离 >900 m 或 `I<0.15` 不画；用 16×1 的简化平面 + 同一 shader（降低顶点但不降 overdraw） | 若实测超 0.5 ms → 降级为「雷达-only」（见降级梯） |
| 尘卷风 | ≤0.25 ms（2 片交叉 8×8 平面或复用 `fx.sandblast` 120 精灵） | 最多 1 个 |
| 闪电 | 0 新 pass：hemi/amb 强度脉冲 80 ms + 可选的 16 段 `LineSegments` | 不使用 bloom 新阈值动画 |
| 白化/眼 | 0：只改 uniform/密度 | 无几何 |
| 粒子 | 维持 `quality.stormParticles` 现预算（std 2400 / hi 5000 / ultra 8000，`config.js:21-23`） | 尘卷风用独立 ≤120 池或现有池 |
| Draw calls | 新增 **≤6**（主墙已有 + 次墙 1 + 尘卷风 1 + 闪电 1 + 余量） | 报告 `renderer.info.render.calls` |
| 显存/内存 | **≤2 MB 增量**（3 面墙几何预分配、无新贴图/RT） | 启动时预编译 shader（`renderer.compile`）避免首场风暴卡顿 |
| 加载 | ≤150 ms 增量（新增 ~12 KB gzip JS，无异步资产） | 新模块纯 JS + 现有 three |
| 帧率（hi 1080p 参考机） | 晴 ≥120 fps；**满风暴 ≥55 fps**；双单体 ≥52 fps（p95 帧 ≥45） | 1.4 满风暴基线 75 fps，留 20 fps 给次墙/事件 |

### 13.4 降级梯（固定顺序，由自动降级检测触发）

1. 关次单体墙 → 雷达/地图仍显示（视觉损失最小，收益 ~0.5 ms）。
2. 尘卷风改为仅粒子 + 雷达点（省 0.25 ms）。
3. 粒子池上限 ×0.8（`quality.stormParticles` 的运行时系数）。
4. 天气导演 `maxActive=1`（退化为单场，保留预报/事件/沙阻）。
5. 最后才关事件（闪电/白化降为纯视听）。

### 13.5 测量协议（开发机上执行）

```
# 1) 现有帧成本尺（只读工具，不修改）
node tools/cdp-frame-cost.mjs <url> 9333 shadow -94 -34 90
# 2) 场景脚本（新探针）：pin 各相位 + 双单体，每场景 warmup 120 帧、采样 600 帧
#    __RSB.pinStorm('front',150) / __RSB.pinStorm('peak',-60)
#    __RSB.stormReserve({lead:60,at:{x:0,z:0}}) ×2（full 模式）
#    读 __RSB.state().fps、renderer.info.render.calls、performance.memory、__RSB.stormSystem()
# 3) 回归：6 个现有 storm 探针 + storm-sys-probe
node tools/cdp-run.mjs <url> tools/storm-beat-probe.js 9333 120000 420000
node tools/cdp-run.mjs <url> tools/storm-front-probe.js
node tools/cdp-run.mjs <url> tools/storm-layer-probe.js
node tools/cdp-run.mjs <url> tools/storm-aniso-probe.js
node tools/cdp-run.mjs <url> tools/storm-audio-probe.js
node tools/cdp-run.mjs <url> tools/storm-sys-probe.mjs
```
**验收**：AC-28/29/30。

---

## 14. 15 分钟垂直切片的 Living Storm 子集（可直接排 2 周）

> 切片整体 beat sheet 由 m1（方向 14）定义；这里给 **Living Storm 在切片里必须实现的最小集合**，以及它与 15 分钟节奏的嵌入点。切片**不启多单体宏观层**（`STORM_MODE='slice'`），所有工作在现有 246 m 地图与 `StormField` 上叠加——这是 2 周能做完的关键。

### 14.1 切片任务表（P0 = 必须；P1 = 有余量再做）

| ID | 任务 | 文件 / 行号 | 大小 | 人日 | 依赖 | DoD（完成定义） | 测试 |
|---|---|---|---|---|---|---|---|
| **LS-S1** | `StormSystem` 单场壳 + 确定性 + 存档兼容 | 新 `stormSystem.js`；`storm.js:337` 钩子；`main.js:408,532,565` | M | 2.0 | — | slice 模式 sampler=null；`__RSB.stormSystem()` 返回 `{mode,cells?,...}`；同 seed 两次跑 SHA 相同；旧档可读；`storeRun` 不写 `stormSys` | AC-01/02/05；`storm-sys-probe` |
| **LS-S2** | 预报模块 + 电台 + HUD ±σ | 新 `forecast.js`；`ui.js:146`；`main.js:1192` | S | 1.5 | S1 | `σ_eta(L)=3+0.1L` 等实现；WX-1 每 5 s 发布、冻结文本；topbar 在 >42 s 时显示 `mm:ss ±Ns`；`dataset.exact` 正确；§8.6 8 条 + §10.4 12 条文案 zh/en 出齐 | AC-11/12/21；单测 + `forecast.verify` |
| **LS-S3** | 带电 Q + 闪电事件 + 反挫败 | `stormSystem.js`；`main.js:1355-1428`；`audio.js` `lightning()` | M | 2.0 | S1 | `Q`/`λ` 数值与 §4.4 一致；成熟场 60 s 期望 0.30–0.60 次有伤；20 s 冷却、≤2 次、电量 <15% 不扣；toast + 闪白 + 音爆；`nav.lock−.18` | AC-16/17；`storm-sys-probe` 固定 seed 统计 |
| **LS-S5** | 外环沙阻段（1.4 版 8–20 段）+ 清理 + 地图着色 | `stormSystem.js`；`main.js:2120-2127`；`chart.js:384` | M | 2.0 | S1 | 段中点采样 2 Hz；一场 120 s 暴露 0.7 → D 0.45–0.55；车轮 125 m 清 ≥0.45；D≥.75 限速 5 m/s；`soft` 加 `0.35·D`；chart 画琥珀段；存档稀疏 | AC-18/20/22；`storm-sys-probe` + chart 截图 |
| **LS-S6** | 测试探针 + 回归扩展 | 新 `tools/storm-sys-probe.mjs`（dev） | S | 0.5 | S1–S5 | 一键跑确定性/边界/预报/沙阻/存档/切片等价；现有 6 探针仍 PASS | AC-03/04 |
| **LS-S4**（P1） | 尘卷风（平静日间 1 个） | `stormSystem.js`；`fx/particles.js` 复用池 | M | 2.0 | S1 | 生成率 1/5 min 量级；近 2.5R `soft+0.25`、`roverFilm+0.12/s`、样本 `buried−0.08/s`；视觉 1 柱；不新增 draw 超 1 | AC-19；`storm-sys-probe` 统计 + 截图 |
| **LS-S7**（P1） | WX-2 观测站联动（扫描 WX 阵列→σ×0.85） | `forecast.js`；`frontier.js:15` 只读 | S | 0.5 | S2 | 扫描 `LANDMARKS[0]` 后 `stationLevel=1`，预报 σ 缩 0.85，电台提示上线 | AC-13 |

**切片合计**：P0 **8.0 人日**（LS-S1 2 + S2 1.5 + S3 2 + S5 2 + S6 0.5），P1 +2.5 = **10.5 人日**。1 名工程师 + 0.3 测试 ≈ 2 周（10 个工作日）刚好，且与 m1 的 City Pulse/任务/救援切片可并行（文件不重叠：主改 `stormSystem.js/forecast.js`，只在 `main.js` 的 6 个接线点会合）。

### 14.2 嵌入 15 分钟 beat sheet（与 m1 对接的接口点，不替代其脚本）

| 时间 | 风暴状态 | 系统（本规格） | 玩家看见/听到 |
|---|---|---|---|
| 0:00–3:00 | 晴（`holdSky` 或首场 20–60 s 后） | 无风暴；`#tb-weather` 显示「晴朗 · 下一场 ~mm:ss」 | 学会开车/停车 |
| 3:00 | 首条 WX-1 预报（`lead=90 s`） | S2：`eta=90 ±12 s`，90% 概率 | topbar 变 `⚠ 沙暴逼近 01:30 ±12s`；地图锥 |
| 3:48–4:30 | `watch`（42 s） | 现有相位机；墙在 150 m 外可见 | 风起、音频爬升、toast |
| 4:30–6:00 | `front → peak` | S3：脚本保底一次闪电（`scriptedStrikeAt` = front+8 s）；E2 阵风 | 闪白 + 音爆；`nav.lock` 掉到 0.6 左右 |
| 5:00–7:00 | `peak` | 现有 SAND 埋样本、FILM 积尘 | 玩家看到样本被埋、光台变暗 |
| 6:30–7:30 | `clearing` | LS-S5：外环 1 段 D 累到 ~0.5；S3 第二次闪电以概率触发 | chart 变琥珀；HUD「沙阻」 |
| 7:30–9:00 | `aftermath` | 现有 FILM；暴后降尘文案 | 玩家决定：清沙阻 / 吹扫 / 去取样本 |
| 9:00–11:00 | 晴（`freeSky`） | LS-S5 清理反馈；S4（若做）尘卷风 | 车轮刮沙、`buried` 下降 |
| 11:00–12:00 | 第二条预报 | `arm(48)` 或 `reserve({lead:100})` | 「复电四区，然后你有 100 秒」式的任务截止 |
| 12:00–15:00 | 第二场（任务 beat） | 现有 `arm` + 发射/交付门逻辑 | 用风暴做 deadline 收尾（m1 脚本） |

### 14.3 切片成功指标（Living Storm 专属盲测题，2 分钟访谈）

| # | 问题 | 通过阈值 |
|---|---|---|
| Q1 | 刚才那堵墙从哪个方向来？ | ≥8/10 正确（8 方位内） |
| Q2 | 它大概还有多久到？ | ≥7/10 落在真值 ±15 s |
| Q3 | 你从哪知道这些的？（HUD/电台/地图/看） | ≥7/10 指出 ≥1 个渠道 |
| Q4 | 风暴过后你首先想做什么？为什么？ | ≥7/10 说出「清沙/吹扫/取样本」中的一项及理由 |
| Q5 | 沙阻那段路能过吗？怎么过？ | ≥7/10 知道能慢速过 / 可绕 / 已清 |
| Q6 | 有没有哪一刻觉得被游戏坑了？ | ≤2/10 有；且无「风暴把车打死/卡死」 |
| Q7 | 你能给这场风暴打几分（1–5，3A 感觉）？ | 均值 ≥3.8 |
| Q8 | 如果再来一场，你会现在走还是等？ | ≥7/10 能给出带理由的二选一 |

---

## 15. 3A 里程碑与工作分解（6 / 12 周）

### 15.1 工作包与人日

| 工作包 | 内容 | 人日 | 周 |
|---|---|---|---|
| WP1 核心宏观 | `StormSystem`、`StormCell`、运动/强度/带电 ODE、导演、合并、主控同步、`timeToClear` | 7.5 | 1–4 |
| WP2 预报/电台 | `forecast.js`、σ/误差/锥/概率、`verifyForecast`、WX-1/2/3、i18n | 4.0 | 2–5 |
| WP3 渲染/粒子 | 次单体墙 impostor、预分配、粒子 sampler 验证、尘卷风网格、闪电线/闪白 | 4.0 | 3–6 |
| WP4 事件 | E2 阵风、E3 白化、E4 闪电玩法、E5 尘卷风、E6 风眼、事件总线/反挫败 | 5.5 | 5–8 |
| WP5 道路/沙阻 | 道路段图（与 m12）、`roadDrift`、清理、限速、ETA/limit 公式 | 4.0 | 5–7 |
| WP6 任务/合同 | `reserve()`、4 个新模板、现有 4 钩子改造、奖励公式 | 4.0 | 6–9 |
| WP7 UI/地图 | chart 图层、topbar dataset、预报面板、`#nav-chip`、可读性/色弱 | 4.0 | 6–9 |
| WP8 测试/性能 | `storm-sys-probe`、6 探针回归、帧成本协议、盲测、存档回归 | 3.5 | 1–12 |
| WP9 调参/文档 | 三幕节拍、世界标定、平衡、GDD 回填、风险复盘 | 1.5 | 10–12 |
| **合计** | 7.5+4+4+5.5+4+4+4+3.5+1.5 | **38.0 人日**（≈7.6 人周；单系统工程师 8 周，2 人 4 周） | 12 周内可并行进 |

### 15.2 2 周 / 6 周 / 12 周排期

| 阶段 | 周 | 交付 | Gate（可测，不通过不进下一段） |
|---|---|---|---|
| **Sprint 0（2 周）** | 1–2 | 切片 P0：LS-S1/S2/S3/S6（2+1.5+2+0.5=6 人日）+ S5 沙阻 2 人日 + 切片整合 | **ST-G1**：AC-01/02/03（slice 等价 + 6 探针绿）；AC-11（预报数值）；AC-16（闪电统计）；盲测 Q1–Q3 预跑 ≥6/10 |
| **Milestone 1（6 周）** | 3–6 | 宏观多单体 + 预报/电台 + 渲染/事件 P0 + 切片 P1（尘卷风/WX-2） | **ST-G2**：AC-05–10（模型确定性/边界/节拍）；AC-12/13；AC-19/21；晴 ≥120 / 暴 ≥55 fps（参考机）；盲测 Q1–Q8 全过（§14.3） |
| **Milestone 2（12 周）** | 7–12 | 3A 世界标定、道路沙阻全量、4 个合同模板、chart/雷达、音效/美术、性能/稳定性、文档 | **ST-G3**：AC-14/15/18/20/22–30；双单体 p95 ≥45 fps；2000 次预报 verify 全阈值；盲测复跑 10 人 |
| 发布候选 | 13–14（缓冲） | 修 bug、回填 GDD、录制切片 trailer 素材 | 全 AC 通过 |

### 15.3 与其他方向的接口（主协调者拍板用）

| 方向 | 我依赖它 | 它依赖我 |
|---|---|---|
| m12 世界图 | `R_WORLD/道路折线/地标坐标`（本规格以 `R=sqrt(A/π)` 与 `roadSegments()` 适配器解耦） | 城区 `shelter/sand` 属性、3–4 个天气合同点位 |
| m2 City Pulse | 电/水/氧/热/信任的消耗侧；我只发 `events[]`（lightning/whiteout/drift），**不直接写 City Pulse 状态**；由 m2 的 adapter 消费 | 风暴事件作为「外部扰动」输入；城区减弱风暴（A/P）给城市一个正向反馈 |
| m7 合同 | 模板与奖励公式对齐（§9.4） | `ctx.storm/eye/driftAt` 字段、4 个模板 |
| m10 UI | topbar/chart/panel 规格、色弱/对比度口径 | `#tb-weather` dataset、地图图层、8 条 i18n |
| m11 音频 | 电台频道名（WX-1/2/3）、闪电/静电音、风暴眼低通 | `audio.lightning()` 接口、事件时间表 |
| m14 美术 | 次墙 impostor、尘卷风网格、闪电线 | 事件触发频率/位置（视觉预算） |
| m13 技术 | 帧预算与 CDP 协议 | 多单体 `local()` 采样预算、存档 schema |
| m1 切片 | 15 分钟 beat sheet 时间点 | §14.2 嵌入表、切片 P0 8 人日 |
| m16 风险 | gate/回退标准 | §17 风险登记与砍单清单 |

---

## 16. 验收标准（AC，全部可测）

### A. 兼容与回归

- **AC-01 切片黄金 trace**：`seed=12345`、`dt=1/60`、12 000 步，每秒 `state` + 9 点 `local()`；与 1.4 基线 fixture SHA-256 相等；最大绝对差 0。
- **AC-02 存档格式**：slice 模式 `storeRun()` JSON 键集合与 1.4 完全一致；不出现 `stormSys`。
- **AC-03 现有探针**：`storm-beat-probe` 5 链全过；`storm-front-probe` F1–F7 全绿；`storm-layer-probe` 四条序全绿；`storm-aniso-probe` 8 组全绿；`storm-audio-probe` 全过（运行记录与 1.4 末次一致）。
- **AC-04 1.4 存档迁移**：载入无 `stormSys` 的 1.4 存档 → 位置/电量/风暴相位/样本/积尘完全恢复（逐字段比较）；不抛异常。

### B. 宏观模型

- **AC-05 确定性**：同 `seed + sol + 输入序列` 跑 3600 s，两次 `cells` 状态逐位相同；换 `seed` 结果不同（至少 1 个量差 >1e-6）。
- **AC-06 不变量**（10 000 次随机步）：`I∈[0,1]`、`Q∈[0,1]`、`v∈[10,34]`、`D∈[0,1]`、`|θ−θ0|≤0.90 rad`、`cells.length ≤ maxActive`、无细胞活过 `ttl+2 s`、无 NaN。
- **AC-07 节拍**（R=1100，幕 2 日，5 seed 平均，模拟 40 h）：单体 10–14 个/h；中心命中 7–9 个/h（均值间隔 6.5–8.5 min）；地图有单体占比 0.38–0.46；点被尘覆盖 3–5%。
- **AC-08 沙源/城区/夜**：`eqI` 值与 §4.3 表差 ≤0.01（沙地 0.88/城区 0.40/沙丘 0.81）；夜间 0.8→0.4 63±2 s；城区 0.8→0.49 180 s ±10 s。
- **AC-09 地形转向**：沿高程脊走的单体 60 s 内航向偏转 ≥5° 且向低地侧；平地上 `K_T` 项为 0。
- **AC-10 `timeToClear`**：对撞向发射台的单体解析值与逐步模拟「最后一个 local(pad)>0.12 的时刻」误差 ≤1.5 s；reserved 队列的 `lead` 兑现误差 ≤0.5 s。

### C. 预报

- **AC-11 误差统计**（`verifyForecast(2000)`，L=60 s）：ΔETA MAE ≤8 s、Δbearing MAE ≤5°、ΔI MAE ≤0.08；90% 区间经验覆盖 0.88–0.92。
- **AC-12 Brier**：L=60 s、窗口 ±10 s，概率预报 Brier ≤0.18，且 ≤ 点预报 −0.03（复算 0.134 vs 0.203）；L=120 s Brier ≤0.20。
- **AC-13 观测站**：`stationLevel=1/2` 时 σ 乘 0.85/0.7225（±1e-9）；扫描 WX 阵列后 `stationLevel` 从 0→1，`k_s` 生效；电台文案出现「预报精度 85%」。

### D. 玩法与事件

- **AC-14 两层真相**：`outlook().exact === false` 当且仅当 `eta>42 s` 或 calm 无预约；`weatherLabel` 在 `exact=false` 时必带 `±`；`exact=true` 时格式与 1.4 相同。
- **AC-15 限时公式**：对 3 条测试路线（1200/2400/600 m）公式给 144/260/81 s；固定时间步自动驾驶实测完成时间 ∈ [0.85,1.0]×limit（不过松、不过紧）。
- **AC-16 闪电**：固定 seed 20 场成熟风暴，有伤打击均值 ∈ [0.30,0.60] 次/场；同场两次有伤间隔 ≥20 s；有伤 ≤2 次；电量 0.14 时打击不扣电；`nav.lock` 减 0.18±0.001。
- **AC-17 反挫败**：连续 30 min 自动乱开（随机输入）无电量耗尽归因于风暴、无位置卡死、无 `drift` 造成的完全不可通行（任意车 5 m/s 能过 ≥.75 段）。
- **AC-18 沙阻**：暴露 0.7 × 120 s → D∈[0.45,0.55]；D=0.8 时 RD-06 限速 ≤5.2 m/s、T-8 ≤8.2；车轮驶过 125 m 清 ≥0.45；`soft` 增 `0.35·D`±1e-6。
- **AC-19 尘卷风/风暴眼**：尘卷风：2 h 平静日间期望 10–20 个（≥1）；样本点在路径上 9 m 内 10 s 内 `buried` 降 ≥0.15；眼：符合条件单体的 40%±5 有眼，眼内 14 s `local` 中心 ≤0.15×非眼值，样本 `buried` 降 ≥0.10/s。
- **AC-20 四本账**：一场 `local≥0.7` 风暴（120 s）后：`film` 最大值 >0.25；至少 1 个样本 `buried` 变化 |Δ|>0.1；至少 1 段 `drift>0.2`；`sunShade` 峰值 >0.3。四本账在自动跑中各自有非零记录。

### E. UI / 存档 / 性能 / 盲测

- **AC-21 HUD**：`#tb-weather` 六种状态文案（calm/watch/front/peak+eye/aftermath/drift）均可见；`dataset.phase/eta/vis/exact` 与 `outlook` 一致（CDP 读 DOM）；topbar 在 1280×800 不溢出（`scrollWidth≤clientWidth`）；对比度 ≥4.5:1；字号 ≥12 px。
- **AC-22 存档**：3A 存档 roundtrip（存→读→再存）JSON 字节相等；增量 ≤2.5 KB；有单体在场景中读档后 `cells/local/roadDrift` 与存前一致（`|Δlocal|<1e-9`）。
- **AC-23 地图**：`chart.draw` 在传入 `storm` 时绘制所有活动单体的椭圆/箭头/锥、沙阻段（`D≥0.25`）与观测圈；无 `storm` 时不画（旧图一致）；400 px 画布 ≤0.3 ms/帧（performance.now 10 次均值）。
- **AC-24 盲测 Q1–Q3**：Q1 ≥8/10、Q2–Q3 ≥7/10（§14.3）。
- **AC-25 盲测 Q4–Q8**：§14.3 阈值；含 3A 感觉均分 ≥3.8。
- **AC-26 可读性**：8 方位词与 chart 一致；色弱模拟（去饱和/红绿）下状态仍可区分（形状+文字）；`prefers-reduced-motion` 下无新增动画。
- **AC-27 i18n**：§8.6 的 8 条 + §10.4 的 12 条，共 20 个新 key 中英齐全；无硬编码中文（grep 新增文件）；中文长度不撑破 topbar。
- **AC-28 帧率**：hi 1080p 参考机：晴 ≥120 fps、满风暴 ≥55 fps、双单体 ≥52 fps（600 帧均值）、p95 帧 ≥45 fps。
- **AC-29 成本**：`StormSystem` CPU ≤0.4 ms/帧；`renderer.info.render.calls` 增量 ≤6；`performance.memory` 增量 ≤2 MB；加载增量 ≤150 ms。
- **AC-30 稳定性**：固定时间步 30 min 自动驾驶 + 6 场风暴 + 40 次读档/存档；0 未捕获异常；0 NaN；0 卡死；GC 后内存不增。

---

## 17. 风险登记与反方（Red Team）

### 17.1 风险登记（L=概率 1–5，I=影响 1–5，R=L·I）

| ID | 风险 | L | I | R | 缓解 / 证据 | 杀单线（Kill） |
|---|---|---|---|---|---|---|
| R1 | **「3A 不是天气」**：38 人日换不来体量；玩家觉得只是雾 | 3 | 5 | 15 | §9.5 的 12 单元/8 人日内容乘数；把事件写进 200+ 合同；每场风暴必须有 1 个正向利用（眼/尘卷风）和 1 个成本（积尘/沙阻）；不是只加 ±% 修饰 | 盲测 Q4/Q8 不达标（<6/10）→ 退回「风暴只做任务 deadline 与视觉」的 1.4 方案 |
| R2 | **多单体掉帧**：墙 shader fill-rate 高（1.4 满风暴已 75 fps） | 3 | 5 | 15 | 只允许 1 面主墙 + 1 面次墙（16×1）；次墙 >900 m 不画；降级梯 5 级；AC-28/29 用测量协议卡；上限 maxActive 3 | 双单体 <45 fps 且优化 3 天无果 → 次单体只留地图/雷达（代码路径为 `cell.radarOnly`，已有降级梯第 1 级） |
| R3 | **预报不可信/不好懂**：±σ、概率、方位词让玩家困惑 | 3 | 4 | 12 | 两层真相（42 s 内精确、以外带 ±）；文案模板只用 8 方位 + 一条主数字；盲测 Q1–Q3；`dataset.exact` 可断言 | 盲测 Q1/Q2 <6/10 → 简化为「只有四档时间窗（马上/1 分钟/3 分钟/远）」不显示 σ 数值 |
| R4 | **不公平/被坑感**：闪电打电、沙阻卡路、白化看不清 | 3 | 4 | 12 | §7.3 五条硬规则（不杀电、不封死、白化可等、眼/尘卷风奖励、预报 ≤2σ）；AC-16/17/18 自动乱开测试 | 盲测 Q6 >2/10 觉得被坑 → 先砍闪电伤害（只留视听）与沙阻限速 |
| R5 | **与 1.4 验证套件冲突**：6 个 storm 探针盯 `StormField` 相位与墙 | 4 | 4 | 16 | 加法式改造：`StormField` 常量/相位/墙 shader 全不动；slice 逐位等价；AC-01/03 先跑 | AC-01/03 不过且 2 天修不平 → `mode='slice'` 永久化，3A 另走新世界分支，旧档不进 full |
| R6 | **世界地图未定**：m12 的 3–5 km² 地形/道路可能非圆形 | 3 | 3 | 9 | 全部常量以 `R_WORLD=sqrt(A/π)`、`SPAWN_R=R+300`、`HW=0.55R` 表示；`stormWorld` 适配器吃 `{R, roadSegments()}`；道路按 125 m 自动切段 | 地图定稿后 1 天内跑「R 换值」参数表重算；误差 >15% 则只调 3 个常数（SPAWN_R/HW/T_gap） |
| R7 | **内容/UI 不消费**：风暴成孤立系统 | 2 | 4 | 8 | 合同模板 4 个 + 现有 4 钩子；UI 直接进 `#tb-weather/#nav-chip/chart`；m7/m10/m11 接口表（§15.3） | 12 周时若 <3 个合同模板接入 → 砍 `escort/relay`，保 `eye/drift` |
| R8 | **存档/确定性 bug**：读档后风暴位置跳、预报变 | 2 | 4 | 8 | 存 cells 全状态；误差由 seed+issueTick 派生；AC-05/22 roundtrip | 任何读档跳变 P0 缺陷，阻断发布 |
| R9 | **音频/美术预算被忽略**：闪电/尘卷风要求新资产 | 2 | 3 | 6 | 所有事件默认走现有 `audio.radio`/`fx` 池/纹理零新增；3A 观感升级（m14 的尘墙 impostor）是 P1 美化不是功能依赖 | 美术排期冲突 → 尘卷风退化为 `sandblast` 粒子柱 + 雷达点（已在降级梯第 2 级） |
| R10 | **范围蔓延**：气象模拟越做越深（湿度/气压/电导） | 3 | 3 | 9 | §2.1 的「不做」清单；只有 4 个可观测答案（when/where/how strong/visibility）；任何新状态量过不了「多一个玩家可做的决定」测试就砍 | 任何 PR 加第 5 个可观测状态即拒 |

### 17.2 P0 / P1 / P2 砍需求清单

| 级别 | 内容 | 说明 |
|---|---|---|
| **P0（切片必须，8 人日）** | LS-S1 单场壳+存档；S2 预报+HUD ±；S3 闪电；S5 外环沙阻；S6 探针；slice 等价 | 不做 P0 = 切片无 Living Storm |
| **P1（1.0 必须，可延期但不可砍）** | 多单体导演/宏观 ODE/地形转向；E2/E3/E6 事件；4 合同模板；chart 风暴层；WX-2；尘卷风；空管静态音；次墙 impostor | 1.0 的「3A 体量」来自这里 |
| **P2（2.0/DLC/有余量）** | 常驻小雷达（复活 `radar.js`）；闪电 3D 线；尘卷风独立网格；三幕大风暴专属演出；夜班天气修饰；多语言电台 VO（m11）；全球尘暴 meta 事件；风暴历史档案 | 砍掉不影响 1.0 的 4 个可观测答案与 4 本账 |
| **永不承诺** | 实时流体/粒子物理；可摧毁建筑；联机同步天气；steam deck 手柄完整支持 | 写进 GDD §2.1 |

### 17.3 最坏情况回落（阶梯）

1. **两周切片失败**：不回炉，只保留 S1（确定性壳）+ S2（预报）+ S3（闪电）+ S6（探针）共 6 人日；沙阻 S5 砍掉。
2. **多单体性能不达标**：`maxActive=1` + 雷达显示「下一场」；保留全部事件/预报/沙阻；叙事上解释为「同一时刻一个主要单体」。
3. **预报误差模型被盲测否定**：退回 1.4 的精确倒计时（`exact` 恒 true）+ 只显示「距离/方向/能见度」，不做概率。
4. **3A 路线整体回撤到 2A**：Living Storm 作为 1.4 的 1.5 免费更新（S1–S6 切片子集 + 尘卷风 + 沙阻），成本 10 人日以内；世界不扩，仅现有 246 m 盘上做「风暴事件与预报」。

### 17.4 反方陈述（必须留在文档里，供评审）

- **反方 A：「3A 玩家要的是内容与场景，天气只是盐。」** 回应：对，所以本规格把 38 人日中的 8 人日花在内容乘数（§9.5 12 个单元）与 4 个合同模板上，其余是系统底座；若 §9.5 的 12 个单元里有 4 个进不了主线/合同，Living Storm 降级为 P1 视觉/压力层（保留预报与积尘，不加新事件）。
- **反方 B：「预报误差是给玩家添乱，不是乐趣。」** 回应：两层真相保证 42 s 内仍精确；误差只在提前量 >42 s 出现，且 90% 区间实测覆盖 0.897（不是拍脑袋）。若盲测 Q2 <6/10，退化为四档时间窗。
- **反方 C：「你们把 1.4 已调好的雾/墙又改坏了。」** 回应：slice 模式 D50 公式、墙 shader、相位机全不动；3A 只改 `FOG_BASE` 与视线探针（2 个常数），且用 AC-01/03 锁死回归；`FOG_BASE` 的表在 §5 给出。
- **反方 D：「多单体在 Three.js + Electron 上撑不住。」** 回应：预算与降级梯（§13）；主墙本来就是 1 个全屏 alpha 面，3 面墙才是问题——我们只允许 2 面（1 主 + 1 次），并把 maxActive 设 3 但次单体可 `radarOnly`。
- **反方 E：「沙阻/闪电惩罚会劝退。」** 回应：5 条反挫败硬规则 + AC-16/17/18 自动乱开测试；上限（≤2 次、不杀电、不封死）写进代码与测试，不靠调参良心。

---

## 18. 附录

### 18.1 证据命令（只读复核，可复制）

```bash
# 关键实现
rg -n "^const HOLD|^const LEAD_SPEED|class StormField|outlook\(|advance\(|coverage\(|local\(|eta\(|get state|createStormWall|placeStormWall" src/world/storm.js
rg -n "stormBeat|arm\(48\)|const FILM|function weatherLabel|const SAND|function updateSand|function updateStormPlay|const NAV|function updateNav|LAUNCH_DUST_LIMIT|function launchWindowHold" src/main.js
rg -n "fog.density|SUN_PATH|stormMix|sunShade|stormState|stormEta" src/world/environment.js
rg -n "STORM_LAYERS|updateStorm|stormParticles" src/fx/particles.js
rg -n "windG.gain|windF.frequency|lowpass.frequency|radio\(kind" src/audio/audio.js
rg -n "createRadar" src            # → 无输出：radar.js 是死代码
rg -n "createMapChart|function draw\(st\)|toWorld" src/ui/chart.js
rg -n "export const ZONES|export const ISLAND|export const RIM" src/config.js
rg -n "RING|SITES|LANDMARKS" src/world/frontierPlan.js
rg -n "siteMask|landmarkMask|scanLandmark" src/frontier.js
rg -n "surfaceType|pavedAt|heightAt|roadAt" src/world/height.js
rg -n "setTop|tb-weather" src/ui.js index.html
rg -n "TEMPLATES|type: 'storm'|mode === 'storm'" src/contracts.js
rg -n "stormRelay|packageStep|hold>=1.4" src/deliveries.js
rg -n "const duration|unload=" src/dispatch.js
```

**复核结果（本机实际输出摘要）**：上述行号全部命中；`createRadar` 在 `src` 下 0 个 import；`afterglow.css:56` 隐藏旧 HUD 清单与 m10 一致；`#tb-weather` 位于 `index.html:64`，`UI.setTop` 位于 `src/ui.js:146-148`。

### 18.2 复算脚本（本目录）

| 文件 | 内容 |
|---|---|
| `storm_sim.py` | §4–§9 每条公式的 Python 复刻：FogExp2 D50、强度 ODE、veer 摆幅、世界几何、导演节拍（5 seed）、预报 20 000 次 MC + Brier、带电/闪电、沙阻/limit 公式、`local()` 调用预算 |
| `sim_out.txt` | 上述脚本运行输出（与正文数字一一对应） |
| `save.example.json` | §11 存档样例（可被 `JSON.parse` 直接读） |

复算方法披露：`storm_sim.py` 是**公式复算**不是游戏运行时；`local()` 的 fbm 未在 Python 里跑（只做计数预算），轨迹/强度/预报统计与 JS 实现同式；游戏内实测由 AC-05–13 的探针补上。**本 VM 无 node，现有 6 个 CDP 探针未在本环境执行**——它们的「绿」是验收条件，不是已发生的测量；1.4 的帧率与 D50 数值来自仓库文档/公式复算，已在表中标注出处。

### 18.3 公式速查卡（贴到 `stormSystem.js` 文件头）

```
s = (p−c)·ŵ ; q = (p−c)·n̂ ; edge=+slab/2 ; trail=−slab/2
cov = (1−ss(edge−.4B, edge+B, s)) · ss(trail−B, trail+.4B, s) · (1−ss(HW−1.5B, HW, |q|))
u=(x−cx−wx·slab/2)·.011 ; v=(z−cz−wz·slab/2)·.011
L_i = clamp(cov·I·(0.55+0.45·fbm(u+tick·.05, v−tick·.04, 3))·1.5, 0, 1)
local = 1 − Π(1 − L_i)

v = 22·(0.9+0.2I)·(1−0.30R_t)·(1−0.12P)        [10,34]
θtarget = θ0 + .35 sin(.045t+φ1) + .20 sin(.013t+φ2) + Δθ_terrain
dθ/dt = damp(θ, θtarget, .4, dt) + .02·clamp((wx Rz − wz Rx)·20, −1, 1)

dI/dt = .035·A·dayF·I(1−I) − (.004·dayF + .011·(1−dayF))·I − .004·P·I
A = {sand:.92, dirt:.72, rock:.45, paved:.38}[surfaceType] ; P = pavedAt

dQ/dt = .020·I·(.5+.5·gustEnv) − .024·Q ; λ = .05·Q²

σ_eta(L) = .85^n·(3+.10L) s ; σ_bearing(L) = .85^n·(2+.045L)° ; σ_I(L) = .85^n·(.04+.0006L)
cone = 1.645·σ_bearing ; pWindow = 2Φ(15/σ_eta)−1

D50 = .8326 / ρ ; ρ3A = .0018 + .0012 nightF + .0005 duskF + .015 column + .011 stormMix
dD/dt = .006·local(mid)·(1−.5·shelter) ; clear: −.004/m ; D≥.75 → cap 5 m/s (RD-06) / 8 (T-8)
limit = ceil( ΣL/(v_ref·0.80)·(1+.30E) + 5·stops + 18 ) ; v_ref = 16 / 19 m/s
soft = clamp(.80·here + .40·dustLoad + .35·D_seg, 0, 1)
```

### 18.4 与主协调者的合并清单

- [ ] §0 七条结论 → GDD 摘要 / pitch 第 2 段
- [ ] §3–§9 → `docs/GDD/02-living-storm.md`（含表/公式/API）
- [ ] §10 ASCII 线框与 i18n → 交给 m10 与 i18n 表合并
- [ ] §11 schema + `save.example.json` → 存档章
- [ ] §12 文件表 → backlog（S/M/L 列已给）
- [ ] §14 切片任务表（LS-S1..S7）→ 2 周切片 backlog（与 m1 对齐）
- [ ] §15 里程碑 → 12 周计划
- [ ] §16 AC → QA 门禁表
- [ ] §17 风险 → m16 风险登记册（R1–R10）
- [ ] 待决：`R_WORLD` 由 m12 定稿后回填 §4 表中的 R；`STORM_MODE` 默认值；`FOG_BASE` 变更是否影响 m14 画面评审

---

*本文件只写入 `.ultramath/smy1hm2bk/m6/`；未改动仓库任何 `src/public/docs/tools` 文件。*
