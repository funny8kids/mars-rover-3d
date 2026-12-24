# RED STARBASE · 赤星基地 / 余晖行动 — GDD §9 玩法创新深挖与新机制候选

> 方向 d7（成员 m9）｜只读核查仓库，未修改 `src/`、`public/`、`docs/`、`tools/`｜行号基于 `fe0115e`（1.4.0 余晖行动）
> 证据与复算脚本：`ref/verify.py`、`ref/RESULTS.md`（本目录）；任务清单：`slice-tasks.csv`（23 条，人日与正文一致：Slice 15 / Launch 54 / 2.0 28）。凡标「实测/复算」的数字均可用该脚本重现。
> 成本口径：**S ≤ 5 人日｜M 6–15 人日｜L 16–40 人日｜XL > 40 人日**（1 人日 = 1 名开发/设计者 6 h 净工时）。
> 本文可直接并入 `docs/GDD` 第 9 章；§9.9 可直接并入 15 分钟切片计划与 2/6/12 周排期。

---

## 9.0 结论摘要（一页纸）

### 9.0.1 现状判断（全部可由仓库代码核实）

1.4.0 的四支柱里，**Living Storm 已经是世界级原型**：移动场（6 相态）、积尘账本、覆沙改写样本点、沙尘导致的导航失锁、任务编排风暴全部落地并有测试钩子；**Rig Lab 只有 2 车 + 6 个一次性升级**；**City Pulse 尚不存在**；**Radio-Letters 有 6 封信 + 明信片卡 + 电台音效**。因此「玩法创新」的最优路径不是再造一套资源条，而是**在已有的风暴/电量/物理/信件账本上长出新动词**，让它们彼此相乘。

| 既有账本/状态 | 位置（文件:行） | 可被新机制读取/写入的点 |
| --- | --- | --- |
| 6 相态移动风暴 `StormField` | `src/world/storm.js:23-40,226-321` | `edge/trail/wx/wz/speed/amplitude/local()/eta()/outlook()/arm()` |
| 风暴相态与 HUD 文案 | `src/main.js:1192-1215`（weatherLabel）、`976-990`（advanceMission 里 `arm(48)`） | 新天气事件直接扩展 `weatherLabel` 分支 |
| 积尘账本（沉积→出力→吹扫） | `src/main.js:1160-1178`（`FILM`）、`1355-1425`（`updateStormPlay`） | 光台 `r.film`、车身 `roverFilm`、`grid.battery` 被 `LANCE_DRAIN` 扣电 |
| 覆沙改写样本点 | `src/main.js:1242-1258`（`SAND`）、`1308-1353`（`updateSand`） | 车轮刮沙 `DRIVE`、`buried`、`fingers`（`stormField.local` 的噪声） |
| 光学导航失锁 | `src/main.js:1434-1445`（`NAV`）、`1447-1476`（`updateNav`） | `nav.lock`、`nav.blind`；读 `stormField.local(phys.x,phys.z)` |
| 车体物理 | `src/vehicle/physics.js:40-305`（`RoverPhysics.step` 81-305） | `MASS=260`(未导出，18)、`drive 13.4/15.9`(119)、`top 32/38`(112)、`impact`(279)、`longAcc`、碰撞环 245-288 |
| 任务/委托 | `src/main.js:96-101`、`src/contracts.js:26-156`、`src/deliveries.js:5-75` | `stepContract(ctx)` 的 `mode` 谓词、`seeded()` 确定性 RNG（`contracts.js:13-20`） |
| 夜班调度 | `src/dispatch.js:5-98` | 4 站 `depots`、120 s、3 选 1、`advanceShift` |
| 测向/脉冲雏形 | `src/frontier.js:43-48`（`ping` 有 `s.lock=8` 的“锁定”概念） | RDF 直接复用「方位/锁定」语汇与 `cue('sonar')` |
| 信件/明信片 | `src/ui/letters.js:7-21`、`36-52`（`letterCard`） | 对话/便笺可复用同一 postcard 卡与 `audio.radio()` |
| 地图/雷达 | `src/ui/chart.js:159,384`；`src/ui/radar.js:9-12,33,127` | **`ui/radar.js` 全仓无 import = 死代码（已核实）**；RDF 方位线画进 `chart.draw(st)` |
| 存档 | `src/main.js:524-535`（`storeRun`）、`src/expedition.js:15-29`（`read/write/loadGame`） | 新 key 一律 `rsb.<name>.v1`，不动 `rsb.sol.v2` 结构 |
| 测试入口 | `src/main.js:2891` `window.__RSB`；`tools/sol/orders.mjs`（纯模块测试先例） | 每个机制加 `__RSB.<mech>()` + `tools/sol/<mech>.mjs` |

> 性能基线（引用文档，不是我测的）：RTX 5060 Laptop 1080p 高质：起点 130 / 发射台 151 / 沙暴 75 fps（`docs/Afterglow-release.md:54`）；AMD 610M 核显高质 22–27 fps（`README.md:196`）。**任何新机制必须默认「零或 1 个 draw call」级开销**。

### 9.0.2 五个新机制候选（+ 两个砍掉备选）

| # | 代号 | 一句话 | 新动词 | 创新增量 I(1-5) | 耦合 C(1-5) | 切片可见 V(1-3) | 人日 E | PI=I·C·V/E | 归属（1.0→2.0） | 砍单序 |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | **Tether 绞盘** | 车不只是载具，是能拉城市的一根绳：自救、拖货、锚定 | 拉/拖/收缆 | 4 | 4.25 | 3 | 15 | **3.40** | 1.0 core → 2.0 全挂车 | 4 |
| M2 | **Eye 风暴眼** | 风暴不是一堵墙，是会呼吸的环；风眼 8 秒是全岛唯一静风窗 | 穿越/抢时机 | 5 | 3.75 | 3 | 20 | **2.81** | 1.0 脚本化眼过境 → 2.0 随机超级单体+闪电 | 3 |
| M3 | **Bearings 测向** | 沙暴失锁时，用三次方位测量把失联信标「算」出来 | 听/三角定位 | 4 | 3.50 | 3 | 12 | **3.50** | 1.0 core → 2.0 多目标/干扰 | 5（最后砍） |
| M4 | **Riders 载客** | 车厢里坐着人，你的驾驶就是对话 | 载/照顾 | 3 | 4.25 | 2 | 14 | **1.82** | 1.0 切片 1 人/上市 3 人 → 2.0 12 人 + 接入 City Pulse 信任 | 2 |
| M5 | **Strand 滞留者** | 昨日的你/陌生人留下的信标与搁浅货舱，离线也可「异步同城」 | 留痕/继承 | 5 | 3.00 | 2 | 18 | **1.67** | 1.0 离线回声-lite → 2.0 快照码/可选联机 | 1（最先砍） |

**两个砍掉备选**（§9.7 有完整理由）：X1 车载风筝发电（与风暴危险叙事相反）、X2 沙地铺路/整平（撞静态地形/性能，且 `updateSand` 的车轮刮沙已覆盖）。
**若只能保 1 个**：保 M3（最便宜、与风暴失锁/信件天然咬合）；**若要一个「预告片镜头」**：M1 或 M2。

### 9.0.3 推荐（直接可排期）

- **15 分钟切片**：只上 **M3 + M1-lite + M2（眼过境天气 beat，不做晶核）**，插在现有切片第 2–10 分钟（§9.9.2），共 **≈ 11 人日**（不包切片本体）。
- **1.0 上市（12 周内）**：五机制均以「可用最小形态」进入（M4 3 名乘客，M5 离线回声-lite）。
- **2.0 / DLC**：M5 快照码与可选联机、M4 12 人+City Pulse 信任、M2 随机超级单体与闪电、M1 全挂车与货柜物理。
- **砍单顺序**（时间不够时从上往下砍）：M5 联机/快照码 → M4 全阵容 → M2 随机化 → M1 挂车 → M3 永不砍（先降级为「E 键三次测向」）。

---

## 9.1 设计律、评分与预算

### 9.1.1 三条设计律（一切新机制的准入条件）

- **R1 账本复用律**：新机制不得新造一个与既有状态同构的计量条；它必须**读**至少 2 个既有账本（`stormField.local()`、`nav.lock`、`grid.battery`、`phys.impact/longAcc`、`r.film`、9 个样本点的 `buried`、`contractState.credits`、`siteMask`）并**写**至少 1 个既有账本。否则不立项。
- **R2 动词正交律**：每个机制必须提供一个**现有按键做不到**的动词（拉/拖、听/算、穿越时机、载/照顾、留痕/继承），并且新增按键 ≤ 1 个（全局预算见 9.1.3）。
- **R3 可脚本可盲测律**：核心规则必须放在不依赖 DOM/Three 的纯模块（如 `contracts.js`、`dispatch.js` 先例），能在 `node tools/sol/<mech>.mjs` 里断言；浏览器侧必须挂到 `window.__RSB.<mech>()`（`main.js:2891` 起的测试接口约定）。

### 9.1.2 优先级公式

对每个候选打分：`PI = (I × C × V) / E`，其中 I=相对 1.4 的创新增量(1–5)、C=与四支柱耦合分（=§9.8.2 四支柱评分之和/4，1–5）、V=切片 60 秒内可演示度(1–3)、E=估算人日。

| 机制 | I | C | V | E(人日) | PI | 排序 |
|---|---|---|---|---|---|---|
| M3 Bearings 测向 | 4 | 3.50 | 3 | 12 | **3.50** | 1（先做） |
| M1 Tether 绞盘 | 4 | 4.25 | 3 | 15 | **3.40** | 2 |
| M2 Eye 风暴眼 | 5 | 3.75 | 3 | 20 | **2.81** | 3 |
| M4 Riders 载客 | 3 | 4.25 | 2 | 14 | **1.82** | 4 |
| M5 Strand 滞留者 | 5 | 3.00 | 2 | 18 | **1.67** | 5 |
| X1 风筝发电 | 2 | 1.50 | 2 | 4 | 1.50 | 砍（见 §9.7） |
| X2 沙地铺路 | 2 | 1.50 | 2 | 10 | 0.60 | 砍（见 §9.7） |

> PI 只决定「切片里先做谁」。砍单序不同：**M5 先砍**（可离线化到 3 人日以内），**M3 最后砍**（最便宜且是导航失锁的兜底体验）。

### 9.1.3 按键与 HUD 槽位预算（已核对 `main.js:2817-2865` 的 keydown 表）

现有占用：`WASD/方向键`、`Space`（手刹/卸货/快进）、`Shift`（冲刺）、`E`（交互/精准并网/收信/ping）、`F`（吹尘/覆沙）、`G M`（地图）、`R`（重试/暂停挑战）、`P`（拍照）、`H`（隐藏）、`V`（无人机）、`C`（快门）、`T`（天气 QA）、`N`（昼夜 QA）、`L`（发射原速）、`1–7`（地图/夜班/发射）、`Tab`（地图外环）、`Esc`。

**新机制只取三个空闲键**（避免与 T/N 冲突）：`Q` = 绞盘（Tether：点按挂钩/脱钩，按住收缆）；`X` = 测向（Bearings：一次方位采样）；`B` = 留信标（Strand，1.0 可不用）。触屏复用 `#t-inter` 交互键旁新增 2 个 40 px 圆钮（`t-tether`、`t-df`），在 `index.html` 的 `#touch-ui` 里加，不改现有 id。

HUD：`#power-hud`（`index.html:54-62`）已有 `#film-row` 的「账本行」先例（`src/ui.js:137-142` 的 `UI.setFilm`）；**新增 `#tether-row` 与 `#df-row` 两个兄弟节点**，复用 `.film-bar` 样式；RDF 方位线画进 `chart.draw(st)`（`src/ui/chart.js:384`）；**不恢复 `ui/radar.js` 死代码**（若要雷达式表盘，另立任务；见 §9.4.5）。

---

## 9.2 M1 绞盘与拖曳 — 代号 **Tether**

### 9.2.1 玩家幻想与动词

- 幻想：**「我的车是这座城市唯一的动力点」**——把陷在沙里的货舱拉回路面、把自己从冲沟里收出来、把岸边搁浅的拖车拖到站里；风越大，绳越紧。
- 新动词：**拉 / 收缆 / 拖 / 锚定**（现有 1.4 只有开、停、按 E、按 F）。
- 3A 观感锚点：绷紧的缆绳在风里抖、拖物在沙上犁出两道沟、收缆时车身被反拽、张力读数在 HUD 上跳到红区（不是血条，是物理）。

### 9.2.2 状态机

```
        Q(tap, valid anchor ≤18m)
 idle ───────────────────────────▶ anchored ──Q(tap)──▶ idle
   │                                  │ ▲
   │ Q(tap, valid body ≤18m)          │ │ Q(hold): reel  L -= 4.5·dt
   ▼                                  ▼ │ (battery drain, T↑)
  towing ──Q(tap)──▶ idle        [anchor/winch]
   │  ▲
   │  └─ rope slack (d<L) → 滑行;  d>L → taut → 质量合并驱动
   └─ d>40m / 张力滑脱 → 断绳（货物变为 stranded，需要重新挂钩）
```

### 9.2.3 规则、常量与公式

**常量表（`src/vehicle/tether.js` 顶部 `export const TETHER`，全部可调、可单测）**

| 常量 | 值 | 依据/说明 |
|---|---|---|
| `RANGE` | 18 m | 挂钩射线半径；锥角 ±75°；取最近合法目标 |
| `MIN_LEN` / `MAX_LEN` | 4 m / 40 m | 收缆止点 / 断绳阈值；与 `SAND.R=9`、`FILM.LANCE_R=9` 同属「车能作用于世界」的触及范围语汇 |
| `REEL` | 4.5 m/s | 收缆线速度；30→6 m 用时 5.44 s（复算） |
| `K` / `C` | 8000 N/m / 800 N·s/m | 缆绳柔度；120 Hz 子步下稳定（复算见 9.2.4） |
| `T_MAX` | 26 kN（RD-06）/ 38 kN（T-8） | 离合器打滑阈值；高于所有正常工况峰值（4.6–8.6 kN） |
| `MASS_R` | RD-06 260 kg（`physics.js:18`）；T-8 420 kg（假设，需与方向 4 对齐） | 质量比 `m_r/(m_r+m_t)` 用于拖曳降速 |
| `MASS_TOW` | pod 220 / trailer 420 / ore 700 kg | 三档拖物 |
| `CRR` | 0.25 m/s² | 拖物滚阻（平路） |
| `DRAIN` | 0.011 /s × (0.4 + 0.6·T/T_MAX) | 与 `FILM.LANCE_DRAIN=0.011`（`main.js:1173`）同量级；收缆耗电 |
| `SLIP_IMPACT` | 0.6 | 离合打滑时给车体 `impact`（与 `physics.js:52` 同单位 m/s）一个 0.6 的冲量 |

**公式（`stepTether(state, rover, dt, input, wind)`，固定 120 Hz 与 `physics.js:67-79` 同步）**

1. 绳长与伸长：`d = |p_anchor − p_rover|`（2D），`e = max(0, d − L)`，`L` 仅在 `Q` 按住收缆时按 `L ← max(MIN_LEN, L − REEL·dt)` 缩短；放缆时 `L ← min(MAX_LEN, d)`。
2. 张力（只拉不推）：令 `v_out = d(d)/dt` 为车远离锚点的速率，`T = clamp(K·e + C·v_out, 0, T_MAX)`（收缩时 `v_out<0`，张力回落）。
3. 离合打滑：若 `T_raw > T_MAX`，令 `T = T_MAX`、`L ← d − T_MAX/K`，并触发一次 `impact = max(impact, 0.6)`、`audio.cue('miss')`。
4. 锚定/收缆时车体：`a += (T / MASS_R) · û`（û 指向锚点）；`grid.battery -= DRAIN·(0.4+0.6·T/T_MAX)·dt`；`battery < 0.02` 时 `T=0`（绞盘停转，HUD 闪烁）。
5. **拖曳质量合并**（改 `physics.js:112-121` 的 `drive`/`boost` 两行）：绳绷紧且 `mode==='tow'` 时
   `a_engine_eff = (drive + boost) · max(0.12, 1−v/top) · MASS_R/(MASS_R + m_t)`，
   再减 `CRR · m_t/(MASS_R + m_t)`；松绳时车恢复单车驱动；拖物速度经绳索约束跟随（或用同一 `a_engine_eff` 直接积分拖物，二者在张紧时等价）。
6. 拖物受风：`a_wind = 0.5·RHO·CD_A_tow/MASS_TOW·|v_rel|·v_rel`（直接复用 `main.js:2122-2127` 传给车体的 `wind` 对象，`RHO=0.020, CD_A_tow=2.6`）；风暴 `gust` 时给拖物横向扰动 `±0.15·gust` m/s²，制造「拖货过风暴」的失控边缘。
7. 地形：拖物沿 `surfaceAt(x,z)` 贴地；坡面投影沿用 `physics.js:158-176` 的 `gx,gz` 公式，另乘 `0.85·G`（G=3.71，`physics.js:3`）。
8. 货物完整度：复用 `deliveries.js:30-46` 的公式：`integrity −= (impact−2)·(job===2?4:2)`，`hitDelay=0.55 s`；拖物撞到 `base.colliders` 按同样碰撞环（半径 `1.1 m`）计 `impact`。

### 9.2.4 数值验证（复算，见 `ref/verify.py`、`ref/RESULTS.md`）

按 `physics.js` 同款 120 Hz 纵向模型 + `drag=exp(−0.323·dt)` 积分 90 s 得稳态：

| 车 | 空车 | 拖 220 kg | 拖 420 kg | 拖 700 kg |
|---|---|---|---|---|
| RD-06（260 kg / drive 13.4 / top 32） | 18.05 m/s（65.0 km/h） | 12.98（46.7） | 10.28（37.0） | 7.89（28.4） |
| T-8（420 kg / drive 15.9 / top 38） | 21.43 m/s（77.2 km/h） | 17.30（62.3） | 14.69（52.9） | 12.09（43.5） |

拖 420 kg 后 RD-06 稳态降到 57%，T-8 保留 69% —— **“挑 T-8 拖重货”变成真实选择**（与 Rig Lab 方向 4 的五车定位天然咬合）。

绞盘自拉（30 m → 6 m，`k=8000, c=800`）：RD-06 4.5 m/s 收缆 **5.44 s / 峰值张力 4.58 kN**；T-8 5.44 s / 6.26 kN；拖 700 kg 时 5.45 s / 8.63 kN；收缆 2.5 m/s → 9.71 s / 2.55 kN；6.0 m/s → 4.11 s / 6.11 kN。**所有工况峰值 < 26 kN**，离合器只在撞绳/超重时动作。

### 9.2.5 与仓库现有实现的映射

| 文件:行 | 现有角色 | 改造点（提案） | 量级 |
|---|---|---|---|
| `src/vehicle/physics.js:18` | `const MASS = 260`（未导出） | `export const VEHICLE_MASS = { rd06: 260, t8: 420 }`；导出 `MASS` | S |
| `src/vehicle/physics.js:112-121` | `drive`/`boost` 加速 | 加 `this.towMass` 因子 + `CRR` 项（见公式 5） | S（3 行） |
| `src/vehicle/physics.js:245-288` | 车体圆盘碰撞（`BODY_R=1.6`） | 抽出 `resolveCircle(body, colliders, radius)` 供拖物复用 | S |
| `src/vehicle/physics.js:279` | `impact` 写入 | 拖物碰撞也写 `tether.pod.impact`（同一字段语义） | S |
| `src/vehicle/tether.js`（新） | — | 纯模块：`createTether/hook/release/stepTether/tension/save/load` | M |
| `src/world/tetherPlan.js`（新） | — | 锚点表：直接复用 `frontierPlan.js:4-17` 的 `SITES`（4）+`PODS`（4）+`LANDMARKS`（3）+ 工业区 2 个固定吊点 = 13 个锚点；**不新造地形** | S |
| `src/main.js:2090-2145` | `update()` 主循环 | 在 `phys.update(...)`（约 2141）后调用 `updateTether(dt, inp)`；把 `tether` 传给相机（收缆时机位后拉） | S |
| `src/main.js:2122-2127` | `const wind = {…}` | 不改结构；拖物从同一 `wind` 取风 | 0 |
| `src/main.js:2858-2860` | keydown `E/G/P/T/N/R` | 加 `if(k==='KeyQ') tetherKey()`；移动端加 `#t-tether` | S |
| `src/main.js:2880-2890` | `interactivePoints()` | 追加 `at('anchor', …, r=3)`；让 `tools/cdp-tour-audit.mjs` 的连通性普查覆盖锚点 | S |
| `src/main.js:524-560` | `storeRun/restoreRun` | 增 `tether:{mode,rope,pods:[…]}` 到 `rsb.sol.v2` 或独立 `rsb.tether.v1`（推荐独立 key） | S |
| `src/vehicle/rover.js` | 车体网格 | `setTether(on, fromVec, toVec)`：1 条 `THREE.Line`（12 段）→ **+1 draw call** | S |
| `src/deliveries.js:30-46` | `packageStep` 的 `hitDelay/integrity` | 复用同款受损公式给拖物；`freightText` 加「拖运」文案 | S |
| `src/audio/audio.js:9-20` | `CHIMES` 音效表 | 增 `winch`/`clunk`；收缆循环音用现有 `_burst`/`_sub` 扩展 | S |
| `src/ui/shell.js:88-97`、`src/i18n.js` | 驾驶手册键位表 | 增 `Q` 行 + 中英词条（约 20 条） | S |

### 9.2.6 HUD 线框（新增 `#tether-row`，样式复用 `#film-row`）

```
┌─ 绞盘 TETHER ──────────────────────┐
│ 绳长  12.4 m  ▮▮▮▮▮▯▯▯▯▯  40 m     │
│ 张力   2.8 kN  ▮▮▮▯▯▯▯▯▯▯  26 kN   │
│ ● 已挂 货舱 A-02      [Q] 收缆/脱钩 │
└────────────────────────────────────┘
```
无绳时整行隐藏；接近合法锚点 18 m 内，世界空间锚点外圈亮起（复用 `markers`/`confirmArea` 的环）。张力 > 80% T_MAX 时数字变琥珀色并触发 `audio.radio('bad')` 一次。

### 9.2.7 验收标准（可测）

1. `node tools/sol/tether.mjs`（仿 `tools/sol/orders.mjs` 的纯 Node 断言）：
   - 10,000 组随机 `(d, L, v_close)` 下 `0 ≤ T ≤ T_MAX`，无 NaN；
   - 绳长始终 `∈ [4, 40]`；`hook()` 对 >18 m / 锥外 / 非锚点返回 `false`；
   - 1D 纵向积分稳态与 9.2.4 表一致（±0.3 m/s）：RD-06+220 kg → 12.98±0.3；RD-06+420 kg → 10.28±0.3；T-8+420 → 14.69±0.3；
   - 收缆 30→6 m 用时 ≤ 6.0 s（期望 5.44 s）；电量单调下降；
   - `save/load` 往返一致。
2. `window.__RSB.tether()` 返回 `{mode, rope, tension, hitched, pod, delivered}`；`__RSB.tetherHook(id)` 仅 dev 模式可用。
3. 无头场景（固定 dt=1/60）：在 SITE N 锚点外 30 m 处挂绳收缆 → 6 m 内用时 ≤ 6.0 s；挂 220 kg 货舱全油门 15 s → 车速 13.0 ± 0.4 m/s；120 m 拖运在 45 s 内到站并结算。
4. 物理安全：200 条随机驾驶轨迹中拖物不穿入任一 `base.colliders`；连续 300 s 模拟无 NaN、无 `|v|>45`。
5. 性能：`tools/cdp-frame-cost.mjs` 起点帧耗时增量 ≤ +1.2%，绳可见时 draw calls +≤ 2。
6. 回归：`node tools/sol/orders.mjs`、`tools/sol/drive.mjs`、`motor.mjs`、`pit.mjs`、`flight.mjs`、`extras.mjs` 全绿（现有 1.4 测试不可破坏）。

### 9.2.8 成本、归属与砍单

| 工作项 | 人日 | 级别 |
|---|---|---|
| 纯模块 `tether.js` + 测试 `tools/sol/tether.mjs` | 3 | S |
| `physics.js` 质量合并 / 拖物碰撞 / 导出 MASS | 3 | S |
| 拖物实体（pod 220 / trailer 420 / ore 700）+ 完整度 + 存档 | 3 | S |
| 缆绳 `THREE.Line` + 13 锚点环 + 拖物视觉（优先复用现有 GLB） | 3 | S |
| HUD 行 + 音效 + i18n + 手册 + 触屏按钮 | 2 | S |
| `__RSB` 钩子 + 存档迁移 | 1 | S |
| **合计** | **15** | **M（1 人 3 周）** |

- **切片子集（M1-lite，4 人日）**：只做 `KeyQ` 自救收缆（1 个 SITE 锚点）+ 拖 1 个 220 kg 货舱 20 m 到站；不做挂车、不做 ore、不做拖物受风；缆绳用 `THREE.Line`，货舱复用 `outposts`/`props` 里现有的箱体 GLB 或 `sol_truck` 的简单箱。
- **1.0**：13 锚点 + 3 档拖物 + 受风 + 完整度。
- **2.0**：挂车铰接（yaw 自由度）、双绳、拖物可损毁/维修、Rig Lab 绞盘模块（与方向 4 的 `槽位` 对接）。
- **DLC**：拖船/拖拽式货列（多挂车）。
- **砍单序**：4（先砍挂车 → 只留 pod → 只留自救收缆）。

### 9.2.9 反方（Red Team）

1. **「弹簧绳在街机物理里会抖/炸」**：已用 120 Hz 复算（5.44 s、峰值 4.58 kN，k 从 4000 到 16000 都稳定）；仍保留 `T_MAX` 离合器 + 硬长度上限 + `d>40 m` 断绳三道保险；纯模块 10k 随机断言。
2. **「玩家不会用」**：主线链强制 1 次（把搁浅货舱拖到观景台/发射台，1 个 gate），委托板新增 `haul` 模板（复用 `contracts.js:107-128 stepContract` 的 `docked` 谓词 + 距离判定，不新写状态机），并给 1 封 Radio 来信教它。
3. **「15 人日不如做 10 个关卡」**：拖拽物理会产生免费的「意外内容」（物理喜剧、直播/预告片镜头、玩家自述），这是方向 5 的内容数学买不到的；并且只占一个纯模块 + 3 行物理改动。
4. **「拖物碰撞 O(n)」**：只多 1 个圆盘体，与车体共用同一循环（`physics.js:245-288`）；无新增空间划分需求；预算 < 0.2 ms/帧（由 cdp-frame-cost 复核）。

---

## 9.3 M2 风暴眼 — 代号 **The Eye**

### 9.3.1 玩家幻想与动词

- 幻想：**「风暴不是一堵墙，是一只会呼吸的环」**。整座岛被吞进去的那 20 秒里，只有风眼经过的那 8 秒是静风——那是全岛唯一能重新校准光学导航、也是唯一能取到「风眼晶核」的时刻。
- 新动词：**读风眼倒计时 → 抢进眼内 → 在眼壁合拢前离开或取物**（时机 + 路线选择，不改车控）。
- 与 1.4 的关系：不是替换 `StormField`，而是在它上面加一个**沿风轴移动的圆形静风核**；6 相态、`timeToClear()`、`arm()/holdSky()` 全部不动。

### 9.3.2 几何与常量（`src/world/storm.js` 顶部）

| 常量 | 值 | 说明 |
|---|---|---|
| `EYE_R` | 84 m | 风眼半径（静风核）；直径 168 m，在 21 m/s 前沿下给出 8.0 s 中心停留 |
| `EYE_TRAIL` | 316 m | 风眼中心落后前沿的距离：`eyeS = edge − EYE_TRAIL`（仅 `front`/`peak` 相态激活） |
| `EYE_WALL` | 18 m | 眼壁过渡带宽度（`smoothstep(EYE_R, EYE_R+EYE_WALL, r)` 的斜坡） |
| `EYE_GUST` | +45% | 眼壁处阵风系数 `gustEnv × (1 + 0.45·eyewall)` |
| `EYE_DRAIN` | 0.02 /s | 眼壁内电子设备耗电 `grid.battery −= EYE_DRAIN·chargeAt·dt`（`chargeAt=1` 时 1.8 s 扣 3.6%；以 10 m/s 横穿 18 m 眼壁约扣 2%） |
| `EYE_CORE_R` | 6 m | 风眼晶核拾取半径；拾取要求 `local(phys) < 0.06`（必须在眼内） |
| `EYE_CORE_BATTERY` | +0.15 | 拾取即回 15% 电量；`rsb.eye.v1` 记 `cores` 数（供 Rig Lab 三阶升级，方向 4） |
| `EYE_OFFSET_MAX` | ±60 m | 风眼轴线相对岛心的横风偏移（每次事件由种子在 ±60 m 内抽取，不是每次都过正中心） |

沿用现有：`LEAD_SPEED=21`、`BAND=46`、`SPAWN=320`、`HOLD.peak=26`（`storm.js:23-28`）；`HOLD.peak` **不改**。

### 9.3.3 规则与公式

设风轴坐标 `s = along(x,z) = x·wx + z·wz`，`c = cross(x,z) = −z·wx + x·wz`（沿用 `storm.js:323-324`），风眼中心 `(eyeS, 0)`：

1. 风眼位置（仅 `front`/`peak`）：`eyeS = edge − EYE_TRAIL`；`front` 进入时 `eyeS≈−512`，`peak` 开始时 `edge=160 → eyeS=−156`，`peak` 结束时 `edge=706 → eyeS=390`。
2. 径向距离 `r = hypot(s − eyeS, c)`；眼内遮罩 `eyeMask = 1 − smoothstep(EYE_R, EYE_R + EYE_WALL, r)`。
3. 覆盖改写（`coverage()` 末尾，`storm.js:328-335`）：`coverage' = clamp(lead·tail·(1 − eyeMask), 0, 1)`。`local()`（`337-348`）无需改——它乘 `coverage`，眼内自然为 0。
4. 眼壁：`eyewall = exp(−((r − EYE_R)/EYE_WALL)²)`；阵风 `gustEnv ← gustEnv·(1 + 0.45·eyewall)`；电荷 `chargeAt = amplitude·eyewall`；闪电率 `λ = 0.9·chargeAt` 次/秒（只做视觉 + 声音，不直接伤害）。
5. 风场（新方法 `windAt(x,z)`）：眼外 = `(wx, wz)·speed`；眼内 = 切向旋风 `t̂ = (−c, s−eyeS)/max(r,1)`，风速 `0.25·speed`；按 `eyeMask` 混合。`main.js:2122-2127` 的 `wind` 对象改为 `const w = stormField.windAt(phys.x, phys.z)`。
6. 光学导航（**零新代码，涌现**）：`updateNav`（`main.js:1447-1476`）读 `stormField.local(phys.x,phys.z)`；眼内 `local=0 → load=0 → nav.wait 累积 1.8 s 后以 REACQ·(0.3+…) 速度恢复`。8 s 眼窗足够从 `lock=0.2` 回到 1.0（复算：1.8 s HOLD + 0.82/0.238≈3.4 s ≈ 5.2 s）。
7. 风眼晶核：每次 `_startEvent()` 时用 `mulberry32`（与 `contracts.js:13-20` 同款）在 `c* ∈ [−60, 60]` 取 `crossOffset`，晶核世界坐标 `= crossOffset·(−wz, wx)`（即岛心沿横风方向偏移，必在风眼中心线上）；眼中心经过该点时 `|s−eyeS|≤EYE_R` 的停留时间 = `2√(R²−c*²)/21` ∈ [5.6, 8.0] s。拾取窗口内 `E` 且 `local<0.06` → 拾取成功；眼过后未拾取则消失，下一个风暴再生成。
8. 预报：`outlook(focus)`（`storm.js:185-207`）追加 `eyeIn`（秒，风眼边缘到 focus 的预计时间：`max(0, (|s_f−eyeS| − EYE_R)/LEAD_SPEED)`，非 front/peak 时为 −1）、`eyeR`、`inEye`；`state` getter（`363-380`）追加 `eyeS, eyeR`。
9. 存档：`storeRun` 的 `weather` 对象（`main.js:532-533`）无需存 eyeS（由 `edge` 推出）；只在新 key `rsb.eye.v1` 存 `{v:1, cores, lastSol}`。

### 9.3.4 数值验证（复算，`ref/verify.py` / `ref/eye_check.py`）

| 量 | 复算结果 |
|---|---|
| `peak` 开始时 eyeS | `160 − 316 = −156 m` |
| 风眼进入岛面 / 过岛心 / 离开岛面 | `peak −4.00 s`（即 front 末段）/ `peak +7.43 s` / `peak +18.86 s`（peak 结束于 +26 s，全部在 peak 内完成） |
| 固定点停留（横风偏移 c） | c=0 → **8.00 s**；c=30 → 7.47 s；c=60 → 5.60 s；c≥84 → 0 s |
| 一次过心风暴中「曾被风眼扫过」的岛面占比 | **42.0%**（241×241 网格 / 岛半径 240 m） |
| `local` 采样 | 眼内 0.000；眼壁外（r=eyeR+21…200 m）稳定 0.750 |
| 眼内 NAV 恢复 | `local=0` ⇒ 走 `updateNav` 恢复分支；8 s 窗内 0.2→1.0（估算 5.2 s） |
| 既有不变量 | `timeToClear()`（`storm.js:152-183`）未读取 eye，不变；`HOLD` 四段不变 |

### 9.3.5 与仓库现有实现的映射

| 文件:行 | 现有角色 | 改造点 | 量级 |
|---|---|---|---|
| `src/world/storm.js:23-28` | `HOLD/LEAD_SPEED/…` 常量 | 追加 6 个 `EYE_*` 常量 | S |
| `src/world/storm.js:41-71` | `StormField` 构造器 | 增 `eyeS, eyeR, eyeCross, spin`（spin 由种子 ±1） | S |
| `src/world/storm.js:218-224` | `_startEvent()` | 抽 `crossOffset ∈ [−60,60]`、`spin ∈ {−1,1}`；记 `eyeCross` | S |
| `src/world/storm.js:226-321` | `advance()` | 在 `front`/`peak` 分支内 `eyeS` 由 `edge−EYE_TRAIL` 得出（或独立推进同速）；`gust` 乘眼壁系数；写入 `chargeAt` | M |
| `src/world/storm.js:328-348` | `coverage()` / `local()` | `coverage` 乘 `(1−eyeMask)`；新增 `eyeMask(x,z)`、`eyewall(x,z)`、`windAt(x,z)` | M |
| `src/world/storm.js:185-207,363-380` | `outlook()` / `state` | `eyeIn/eyeR/inEye/eyeS` 字段 | S |
| `src/world/storm.js:393-576` | `createStormWall` / `placeStormWall` | 第二张同一材质墙（后墙/眼壁）：给 `placeStormWall` 传 `edge = eyeS + EYE_R` 与朝向反转；**+1 mesh/draw call**（仅 `front`/`peak` 可见） | M |
| `src/main.js:1192-1215` | `weatherLabel` | 眼内：`◈ 沙暴过境 · 风眼 0:06`；`eyeIn<12 s`：`⚠ 风眼将至 0:0X`；其余分支不动 | S |
| `src/main.js:2122-2127` | `wind` 对象 | 改用 `stormField.windAt(phys.x, phys.z)`（字段名保持 `vx/vz/soft/gust`，下游零改动） | S |
| `src/main.js:1355-1425` | `updateStormPlay` | 眼壁内 `grid.battery -= EYE_DRAIN·chargeAt·dt`；首次入眼 toast + `audio.radio('good')`；晶核拾取入口（`tap` 复用 `KeyE`，仅 `dist<6 && local<0.06`） | M |
| `src/main.js:1447-1476` | `updateNav` | **不改**；在注释里写明「风眼=自然恢复窗」，测试断言 | 0 |
| `src/main.js:2891` `__RSB` | 测试钩子 | `eye: () => stormField.eyeState()`；`eyePin: () => stormField.force('peak').setEdge(160)`（dev；`setEdge` 是新增的 3 行 dev 方法） | S |
| `src/world/storm.js:73-94` `pin()` | QA 冻结 | `pin('front')` 后 `advance` 可步进到眼；或 `pinEye(standoff)` 专用 | S |
| `src/fx/particles.js:496` | `updateStorm` | 粒子已按 `field.local(cam)` 驱动；眼内自动减尘；只需目视核对 | 0–S |
| `src/ui/chart.js:384` | `draw(st)` | 地图上画 `eye` 圆（仅当 `st.eye` 传入；`main.js:269-273` 传 `eye: stormField.eyeMarker(phys)`） | S |
| `src/audio/audio.js` | 风声/雷电 | 新增 `lightning` chime + 眼壁低频啸叫；沿用 `_burst/_sub` | S |

### 9.3.6 HUD 线框

```
顶栏：◈ 沙暴过境 · 风眼 0:06        （眼内最后 6 秒）
     ⚠ 风眼将至 0:09               （front/peak 且 eyeIn<12）
     ◈ 沙暴过境                     （眼外，原逻辑）
小地图：一个白/青细环，半径 = EYE_R·scale，环心 = (eyeS, 0)
```

### 9.3.7 验收标准（可测）

1. `node tools/sol/storm_eye.mjs`（纯 Node，导入 `StormField` 的副本或通过 vm 注入 `StormField`；不依赖 THREE）：
   - 固定 `peak` 初值 `edge=160,t=0`：`eyeS=160−316=−156`；`coverage(eye centre)=0`、`local(eye centre)=0`；`local(outside, c=120)=0.75±0.05`；
   - 固定点 c=0 的 `local<0.03` 持续 8.0±0.2 s；c=60 → 5.6±0.2 s；c=84 → 0 s；
   - 整场 `timeToClear()` 与 1.4 基线逐秒差 ≤ 0.5 s；`HOLD` 常量未变；
   - 覆盖 1000 个随机点：`local ∈ [0,1]`，无 NaN。
2. `__RSB.eye()` 返回 `{eyeS, eyeR, inEye, eyeIn, chargeAt}`；`__RSB.outlook().eyeIn` 在 `peak` 时刻与解析值一致（±0.1 s）。
3. 无头场景：`__RSB.eyePin()`（把 peak 定在 `edge=160,t=0`）+ 把车放到风眼路径上 → 8 s 内 `__RSB.nav().lock` 从 0.2 升到 ≥0.95；在 `r=EYE_R` 处（`chargeAt≈1`）停 1.8 s，电量下降 3.6%±0.5%。
4. 视觉：`pinStorm('front')` 与第二张墙渲染截图对比（左墙/右墙），沙暴帧耗时增量 ≤ +3%，draw calls +≤1；`tools/cdp-frame-cost.mjs` 复核沙暴场景 ≥ 基线 75 fps − 2 fps。
5. 回归：`tools/sol/field.mjs`（E3 编排风暴）与 `drive.mjs` 全绿；`weatherLabel` 旧分支快照不变。

### 9.3.8 成本、归属与砍单

| 工作项 | 人日 |
|---|---|
| storm 模型（eye 几何/覆盖/windAt/outlook/state）+ 纯测试 | 5 |
| 第二张墙 + shader 参数化 + 粒子/烟雾目视核对 | 6 |
| 风眼晶核实体 + 拾取 + 存档 `rsb.eye.v1` | 4 |
| HUD/weatherLabel + 闪电与眼壁音效 + i18n | 3 |
| QA 钩子 + 截图回归 + 性能复核 | 2 |
| **合计** | **20（M→L）** |

- **切片子集（M2-lite，3 人日）**：只做模型眼的几何（`eyeMask` + `windAt` + `weatherLabel`），不做第二张墙、不做晶核、不做闪电；把切片已有的 armed storm（`stormField.arm()`）在 15 分钟里必然带一次眼过境，让玩家在城市里「被吞进去然后重获导航」。**这是切片最强 20 秒镜头**。
- **1.0**：随机超级单体（每次峰值 35% 抽中带眼 + `crossOffset` 随机 ±60）、风眼晶核、眼壁耗电。
- **2.0**：闪电链（可引爆光台电容/临时断电）、双风眼、眼壁穿行挑战赛。
- **DLC**：「风暴季」——风眼晶核驱动的第三阶 Rig Lab 改装与风暴观测阵列任务线。
- **砍单序**：3（先砍随机化→只留脚本化眼；再砍晶核→只留天气与 NAV 恢复；再砍第二张墙→只用雾/粒子表达）。

### 9.3.9 反方（Red Team）

1. **「改了风暴的调校，HUD 可读性回退」**：眼只是 `coverage` 的乘法洞 + 两个只读字段；`HOLD/LEAD_SPEED/timeToClear` 零改动；`weatherLabel` 旧分支逐字符保留；用 `tools/sol/field.mjs` + `storm-front-probe.js` 做快照对比。
2. **「风眼=安全屋，紧张感被消解」**：停留只有 5.6–8 s；眼壁 `gust +45%` + 耗电；离开即 `local→1`；随机横风偏移 ±60 m 意味着不是每次都过你脚下；晶核只在眼窗内可拿。
3. **「火星尘暴没有风眼，这是地球飓风」**：游戏内命名为「超级单体尘暴/静风核」，由风暴观测阵列（`frontierPlan.js:13`）的对白与 Radio 来信给出伪科学解释；3A 科幻允许风格化。
4. **「第二张墙 = 双倍粒子/绘制」**：同一 ShaderMaterial 复用，只多 1 个 mesh（88×22 段），仅 front/peak 可见；粒子仍由 `local` 抑制而非加量；预算用 `cdp-frame-cost` 复核。
5. **「晶核奖励变成刷子」**：每场风暴最多 1 枚、每 Sol 有效（`rsb.eye.v1.lastSol` 去重）、只用于三阶升级/电量，不换积分。

---

## 9.4 M3 无线电测向 — 代号 **Bearings**

### 9.4.1 玩家幻想与动词

- 幻想：**「沙暴把 GPS 抹掉之后，你像真正的报务员那样听方向」**——开到一个位置，按 `X` 收一条方位线；换个位置再收一条；两条线在地图上交出一个误差椭圆；第三条把它收紧；然后开过去，按 `E` 落锁。1.4 的 `nav.blind`（`main.js:1434-1476`）让箭头消失的那一刻，RDF 就是新的眼睛。
- 新动词：**测向 / 读数 / 三角定位**（现有 `E` 只做点对点交互，`frontier.js:43-48` 的 `ping` 只是「开图」，不是解算）。
- 3A 观感锚点：地图上两条琥珀色测向线 + 一个收缩的置信圈；HUD 的「方位 2/3 · 置信 4.8 m」；电台里 `sonar` 三声。

### 9.4.2 数据模型

```js
// rsb.df.v1
{ v: 1,
  targetId: 'letter-7' | 'pod-a' | null,
  fixes: [ { x, z, bearing, sigmaDeg, d, dust, ok } ],   // 最多保留 4 条
  est: { x, z, radius, cond, ok } | null,                 // 加权最小二乘结果
  locked: ['letter-7'],                                    // 已落锁 id
  lastFixAt: [x, z] | null                                 // 12 m 最小位移校验
}
```

### 9.4.3 规则与公式

**常量（`src/systems/df.js` 顶部 `export const DF`）**

| 常量 | 值 | 说明 |
|---|---|---|
| `SIGMA0` | 2.0° | 晴空基础方位误差 |
| `DUST_K` | 1.2 | 沙尘放大系数：`σ_i = SIGMA0·(1 + 1.2·dust_i)·(1 + d_i/160)`（度） |
| `MAX_FIXES` | 4 | 保留最近 4 条；新替旧 |
| `MIN_SHIFT` | 12 m | 与上一条测点距离 < 12 m 拒绝并提示「驶离后再测」 |
| `COOLDOWN` | 2.0 s | 两次 `X` 的间隔 |
| `GATE_COND` | 60 | 法方程 `A` 的条件数上限（两线近平行的保护） |
| `GATE_R` | 15 m | `√trace(C) ≤ 15 m` 才接受解算 |
| `LOCK_R` | 12 m | 车进入估计点 12 m 内按 `E` 落锁 |
| `TARGET_RANGE` | 150 m | 目标超出此距离无信号（显示「—」） |

**观测模型**：目标 `p* = (x*, z*)`，在 `r_i = (x_i, z_i)` 测得方位
`θ_i = atan2(x* − x_i, z* − z_i) + ε_i`，`ε_i ~ N(0, σ_i²)`，`σ_i` 按上表（角度制）。
`dust_i` 直接取 `updateNav` 同款：`Math.max(stormField.local(phys.x, phys.z), st.stormF * 0.55)`（`main.js:1448`）。

**解算（加权最小二乘，纯函数 `solve(fixes)`）**：令方向 `d_i = (sin θ_i, cos θ_i)`，法向 `n_i = (−cos θ_i, sin θ_i)`，权 `w_i = 1/(d_i·σ_i[rad])²`。

- 法方程 `A = Σ w_i n_i n_iᵀ`（2×2），`b = Σ w_i n_i (n_i·r_i)`；`p̂ = A⁻¹ b`；协方差 `C = A⁻¹`。
- 两方位闭式：`p̂ = r_1 + d_1·t`，`t = ((r_2 − r_1) × d_2)/(d_1 × d_2)`（`|d_1 × d_2| > sin 10°` 时才用，否则走门限拒绝）。
- 置信半径 `r_68 = √trace(C)`；门限 `cond(A) = λ_max/λ_min ≤ 60 且 r_68 ≤ 15 m` 才置 `est.ok=true`；否则返回 `{ok:false, reason:'geometry'}` 并提示换位置/多测一条。
- 地图表现：每条有效方位画一条从测点出发、长 150 m 的射线；`est.ok` 时画半径 `2·r_68` 的 95% 圆；`lock` 后目标永久显示（复用现有 `chart.draw` 的 objective 图层）。
- 落锁：`dist(phys, p̂) ≤ 12 m` 且 `tap`（`E`）→ 目标加入 `locked`；随后走该目标原有结算（信件卡片 / 委托进度 / 巡检机修复）。

**与现有系统的咬合**
- 当 `nav.blind === false`（锁正常）时，指南针箭头照常工作，RDF 只作为「隐藏频段」的入口；当 `nav.blind === true`，`guidance.update(... blind: nav.blind)`（`main.js:858`）已把箭头隐藏，RDF 的估计点通过 `objectiveTarget()` 的扩展重新给 `guidance` 一个目标（`main.js:504-514`）——**失锁 → 测向 → 重获目标** 成为闭环。
- `frontier.js:43-48` 的 `ping` 保留原样（巡检机仍用 `E` 扫描）；RDF 用 `X`，只在非 `race.active` 的自由驾驶/主线/委托中可用（`main.js:2840-2846` 的 `race.active` 分支提前 return，天然隔离）。
- 隐藏频段短笺（1.0 追加 3 条，**不改 m8 已定的 6 封 canon 信**——它们固定 SOL 401–406、原文不动）：新 key `rsb.radio.v1` 存 3 bit；`radioMail.hud(phys)` 对隐藏条目不用距离强度公式（`letters.js:96` 的 `strength=100/(1+(d/52)^1.65)`），而要求 `df.locked` 才显示内容；卡片仍复用 `letterCard` 样式——**这 3 条短笺只能用测向找到**。

### 9.4.4 数值验证（Monte Carlo 20,000 次，`ref/verify.py` / `ref/RESULTS.md`）

目标距三个测点各 60 m（`σ0=2.0°`，`d=60` → 晴空 `σ=2.75°`）：

| 几何 | 中位误差 | p95 | 误差 < 12 m 的比例 |
|---|---|---|---|
| 2 方位、夹角 90° | 3.41 m | 7.00 m | 100.0% |
| 2 方位、夹角 30° | 5.76 m | 16.65 m | 86.3% |
| 3 方位、间隔 60° | **2.77 m** | **5.75 m** | **100.0%** |
| 3 方位、间隔 60°、dust 0.6 | 4.76 m | 9.86 m | 98.8% |
| 3 方位、间隔 60°、dust 1.0 | 6.10 m | 12.72 m | 93.1% |

GDOP 门实测：2 方位 90° → `cond=1.0, r=4.07 m` 通过；30° → `13.9, 8.15 m` 通过；10° → `130.6, 23.45 m` 拒绝；同点两次 → `cond=∞` 拒绝。无噪声两方位交会误差 `1.8e-14 m`。
**设计含义**：`LOCK_R=12 m` 在沙暴全开（dust=1.0）下 3 方位仍有 93% 命中率；2 方位就够但需要好角度（≥30°），这就是「换个位置再测」的教学点。

### 9.4.5 与仓库现有实现的映射

| 文件:行 | 现有角色 | 改造点 | 量级 |
|---|---|---|---|
| `src/systems/df.js`（新） | — | 纯模块：`createDF()`、`measure(state, rover, target, dust, rng)`、`solve(fixes)`、`gate(A)`、`save/load` | M |
| `src/main.js:504-514` | `objectiveTarget()` | 若 `df.est?.ok` 且未锁，返回 `df.est`；锁定后返回目标真实坐标 | S |
| `src/main.js:858` | `guidance.update({…blind:nav.blind})` | 不改；RDF 目标自然经 `objectiveTarget()` 进入箭头 | 0 |
| `src/main.js:2104-2106` | 主循环 `updateStormPlay/updateNav` | 后插 `updateDF(dt)`（冷却/提示/落锁判定），并用 `tap` | S |
| `src/main.js:2858-2860` | keydown 主分支 | 加 `if(k==='KeyX') dfMeasure()`；`E` 仍走原 `tap`（落锁也读 `tap`） | S |
| `src/main.js:269-273` | `chart.draw({…})` | 传 `df: dfView()`（fixes 射线、est 圆、locked 目标） | S |
| `src/ui/chart.js:384-530` | `draw(st)` | 在 `st.route`（457）与 `samples`（413）之后画射线/圆；复用 `P(x,z)` 投影 | S |
| `src/ui/chart.js:491-513` | SITES/LANDMARKS 循环 | 不用改；RDF 层独立 | 0 |
| `src/ui/letters.js:7-21,85-100` | 6 封 canon 信 + `hud()` | **不动 `letters` 的 6 条与 `&63` 掩码**；隐藏短笺走新 key `rsb.radio.v1`，`hud` 对隐藏条目改走 `df.locked` 判定 | S |
| `src/ui/radar.js:9-12,33,127` | **死代码**（全仓无 import，已核实） | 不在 1.0 恢复；若要做雷达表盘，另立「radar 接线」任务（S） | 0 |
| `src/frontier.js:43-48` | `ping()`（E 扫描） | 不动；RDF 的 `X` 是独立通道，避免抢 `E` | 0 |
| `src/audio/audio.js:9-20,481` | `CHIMES.sonar`、`radio()` | 复用 `cue('sonar')`；加 `df` 三声序列与 `lock` 提示 | S |
| `src/ui.js` / `index.html:54-62` | `#power-hud`、`#film-row` | 新增 `#df-row`（同一账本行样式）与 `UI.setDF({fixes, r68, locked})` | S |
| `src/main.js:2891` | `__RSB` | `df: () => dfState()`、`dfMeasure: (targetId)=>…`（dev） | S |

### 9.4.6 HUD 线框

```
#df-row（仅 RDF 激活时显示）
┌─ 测向 BEARINGS ─────────────────────┐
│ 目标  CH-88.1 失联信号  方位 2/4     │
│ 置信  4.8 m       条件 1.0  ✓        │
│ [X] 加测方位   [E] 落锁(≤12m)        │
└──────────────────────────────────────┘
小地图：两条琥珀射线交于一点，周围 9.6 m 青色虚线圆；盲导时该圆是唯一目标。
```

### 9.4.7 验收标准（可测）

1. `node tools/sol/df.mjs`（纯 Node，无 THREE）：
   - 无噪声两方位交会误差 `< 1e-6 m`（在 10 组随机几何上）；
   - 固定种子（mulberry32）复现 9.4.4 表：3 方位 60° 晴空场景 20,000 次中位误差 `2.77 ± 0.25 m`、p95 ≤ 6.5 m；dust=1.0 时 <12 m 命中率 ≥ 90%；
   - `gate()` 拒绝同点两次与 10° 近平行（`ok=false`）；接受 30°/90°；
   - `measure()` 拒绝 `<12 m` 位移 与 `>150 m` 距离；冷却 2 s；
   - `rsb.df.v1` 存/读往返一致。
2. `__RSB.df()` 返回 `{targetId, fixes:n, est:{x,z,radius,ok}, locked}`；`__RSB.outlook()` 之外不新增全局。
3. 无头场景：用 `__RSB.pinStorm('peak', -30)`（现有 QA 钩子，负 standoff = 把车埋进沙暴）使 `nav.blind=true`，在 3 个位置各按一次 `X`（自动用 `dfMeasure` 或合成坐标）→ `est.ok=true` 且 `dist(est,真值) < 8 m` → 驱车进 12 m 内按 `E` → `locked` 含目标，信件/委托状态推进。
4. 地图快照：`openMap()` 时 `chart.draw` 收到 `df.fixes.length` 条射线；无 RDF 时 `chart.draw` 的现有截图逐像素不变（回归）。
5. 回归：`tools/sol/extras.mjs`（6 封 canon 信）全绿；隐藏短笺独立 key `rsb.radio.v1`（3 bit），**不改 `rsb.mail` 与 `letters.js:22` 的 `&63`**，旧存档 0–63 读入语义不变。

### 9.4.8 成本、归属与砍单

| 工作项 | 人日 |
|---|---|
| 纯模块 `df.js`（解算 + 门 + 种子 RNG）+ `tools/sol/df.mjs` | 3 |
| 地图射线/置信圆（`chart.draw` 扩展） | 3 |
| HUD 行 + `X` 键 + 冷却/提示 + `objectiveTarget` 接线 | 3 |
| 隐藏频段短笺 3 条（`rsb.radio.v1` + `radioMail.hud` 分支；不动 6 封 canon 信） | 2 |
| 音频三声 + i18n + 手册行 | 1 |
| **合计** | **12（M）** |

- **切片子集（4 人日）**：1 个隐藏信标（放在 `LANDMARKS[0]` 风暴观测阵列 `(-126,-126)` 的 20 m 内），3 次 `X`、`chart.draw` 射线 + 简单置信圈、`E` 落锁开 1 条隐藏短笺；不做 4 条上限与隐藏短笺系统。
- **1.0**：3 个隐藏频段目标（2 封信 + 1 个委托目标）；`MAX_FIXES=4`、冷却、GDOP 提示。
- **2.0**：移动目标（巡检机/巡逻队）、多目标分频、干扰源（假方位）。
- **DLC**：不需要独立 DLC；它是 Radio-Letters 的常驻玩法。
- **砍单序**：5（最后砍；若砍，退化为 `E` 键三次测向 + 直线交会，人日降到 5）。

### 9.4.9 反方（Red Team）

1. **「玩家可以暴力绕圈找」**：目标只在 `nav.blind` 或隐藏频段出现，且落锁要求 `est` 命中；绕圈本身耗电（`grid.battery` 持续消耗）与风暴耗电叠加；纯暴力找也可以，但 RDF 把 5 分钟变 40 秒。
2. **「学习成本高」**：教学只有一句话「按 X 测方位，换个位置再按一次，去圆圈里按 E」；HUD `方位 2/4 · 置信 4.8 m` 与地图射线是自解释的；失锁 toast（`main.js:1474`）已有「按地标驾驶」的空白，正好换成「按 X 测向」。
3. **「数学解算有奇异点」**：GDOP 门 + 12 m 位移门 + 冷却三件套；`solve()` 返回 `{ok:false}` 而不是 NaN；纯模块随机 10 万组参数组合断言不出 NaN/Infinity。
4. **「为什么不用现有 ping」**：`ping` 是点对点开图（`frontier.js:43-48`），没有「位置」概念；RDF 需要读 3 个位置解 1 个点，是不同动词；保留 `ping` 避免回归。

---

## 9.5 M4 载客与信任 — 代号 **Riders**

### 9.5.1 玩家幻想与动词

- 幻想：**「你的车后座坐着这座城的人」**——夜班工人、地质学家、温室技术员；他们不给你血条，他们跟你说话。你开得稳，他们讲自己的故事；你撞、你漂、你冲进风暴，他们沉默或喊停。
- 新动词：**接 / 载 / 照顾**（现有 1.4 的货物只有「完好度」，没有人格与反馈；`dispatch.js` 的夜班只有货单）。
- 与 City Pulse 的关系：乘客信任是 City Pulse **「信任」量表的一个来源项**（见 §9.8.6 接口契约），不另立第二根信任条。
- 角色 canon：乘客姓名/身份/语气以方向 8（m8）的 18 角色表与 77 集电台为准；本文的「机械师·安」是占位示例（m8 的六封信作者之一，可自然成为首位乘客），最终台词以叙事组定稿覆盖 `src/story/riders.js` 数据即可。

### 9.5.2 状态机与数据模型

```
waiting ──(车停稳 <1.6 m/s, 距 ≤6 m, E)──▶ aboard ──(到站停稳 1.4 s)──▶ arrived(high/ok)
                                               │
                                               └─(trust<25)──▶ asked_off ──(最近亮 pad 停稳)──▶ walked
```

```js
// rsb.riders.v1
{ v:1, trust: { "rider-qiao": 74, "rider-an": 50 }, met: ["…"], done: ["…"], walked: ["…"] }

// src/story/riders.js（新，纯数据，全部 tr(zh,en)）
export const RIDERS = [{
  id: 'rider-an', name: ['机械师·安', 'An · Mechanic'], role: 'mechanic',
  from: [0, -60], to: [-60, 60],          // 复用 ZONES 的 motor → habitat 坐标
  seat: 'cab', fee: 180,
  lines: {
    pickup:  ['坐稳了？我赶时间，但别拿路灯当天线。', "Ready? I'm late, but don't use the lamps as an aerial."],
    drift:   ['……你这是在省时间，还是在省刹车片？', '…saving time, or saving brake pads?'],
    impact:  ['没事，我坐得稳。你顾好车。', "I'm fine. You watch the car."],
    storm:   ['沙来了。关窗，跟着亮着的光台走。', 'Dust is here. Windows up, follow the lit taps.'],
    landmark:['看见那面碟了吗？我修过它的第三根支架。', 'See that dish? I rebuilt its third strut.'],
    arrive_high: ['明天还坐你的车。', "I'll ride with you tomorrow."],
    arrive_low:  ['下次开稳点。', 'Drive steadier next time.'],
  },
}];
```

### 9.5.3 规则与公式（`src/systems/rider.js` 纯模块）

**常量 `RIDER`**：`START_TRUST=50`、`SMOOTH_RATE=+0.45/s`、`JERK_RATE=−1.0/s`、`STORM_RATE=−0.35/s`、`DRIFT_RATE=−0.8/s`、`IMPACT_K=4.5`、`WALK_BELOW=25`、`BONDED=80`、`HIT_DELAY=0.55 s`、`DROP_HOLD=1.4 s`（复用 `deliveries.js:35-42` 的停稳时长）。

每帧（`stepRider(state, phys, dt, stormLocal)`）：
1. `smooth = clamp(1 − |phys.lateral|/6 − max(0, phys.speed − 20)/20, 0, 1)`（`phys.lateral` 见 `physics.js:50`）。
2. `jerk = clamp(|phys.longAcc|/12, 0, 1)`（`physics.js:58`）。
3. `trust ← clamp(trust + 0.45·smooth·dt − 1.0·jerk·dt − 0.35·stormLocal·dt − 0.8·drift·dt, 0, 100)`（`drift = phys.drifting ? 1 : 0`）。
4. 碰撞事件：`phys.impact > 3` 且距上次 > `HIT_DELAY` → `trust ← max(0, trust − (impact−2)·4.5)`，触发 `impact` 台词与 `audio.cue('miss')`（与 `deliveries.js:32-37` 同款节流）。
5. 台词触发：`pickup / drift(首次且 speed>6) / impact / storm(local>0.5 首次) / landmark(距 SITES∪LANDMARKS<26 m 首次) / arrive_high(≥80) / arrive_low(<40)` —— 每位乘客每趟最多 4 句（防话痨），HUD 字幕 3.5 s 自动消失。
6. 结算（到站停稳 1.4 s 后）：`pay = round(fee·(0.6 + 0.4·trust/100) + (trust≥80 ? 0.25·fee : 0))`；`trust≥80` 时额外 `bonded` 标记（解锁该乘客的 1 条 Radio 短笺，写入 `rsb.radio.v1` 高位 bit，不动 `rsb.mail`）。
7. 掉客：`trust < 25` 且尚未到站 → 乘客要求就近停在**已通电 pad**（`tp.online`，`main.js:1072` 同语义）→ 停稳结算 `0.5·fee`，记入 `walked`；不判失败。
8. 跨趟持久：`trust[id]` 存 `rsb.riders.v1`；再次上车从上次值开始（信任是关系，不是单局分数）。
9. **City Pulse 接口**：导出 `export function riderTrustByDistrict()` → `{ hub: avg, launch: avg, … }`（按乘客 `from/to` 所属 ZONE 分桶）；方向 2 的「信任」量表可以直接把它当源项：`dT_district/dt = β·(riderTrustByDistrict()[zone] − T)`；1.0 里先只在结算页显示，不接条。

### 9.5.4 与仓库现有实现的映射

| 文件:行 | 现有角色 | 改造点 | 量级 |
|---|---|---|---|
| `src/story/riders.js`（新） | — | 5 名乘客数据（1.0 上市 3 名 + 2 名 S2），每人 7 句双语；坐标全部复用 `ZONES`（`config.js:54-71`）与 `SITES`（`frontierPlan.js:4-9`） | M |
| `src/systems/rider.js`（新） | — | 纯模块：`stepRider/trustAfter/triggerLine/payout/save/load/riderTrustByDistrict` | M |
| `src/contracts.js:26-66` | `TEMPLATES` | 追加第 5 个模板 `type:'ride'`：`mode:'ride'`、`targetCount:1`、`pool: ZONES 的 teleport 区`；`reward: 480` | S |
| `src/contracts.js:107-128` | `stepContract(state, ctx)` | 加 `else if (c.mode==='ride') trigger = near && stopped && (ctx.docked 或 ctx.tap) && (ctx.riderTrust ?? 0) >= 0`；在结算 event 里带上 `trust`（不改变原有 4 模式的判定） | S |
| `src/dispatch.js:16-30,44-66` | `openShift/offers/advanceShift` | `offers()` 的 kind 扩到 4：`kind===3` 为「乘客单」，`bonus` 按 `trust` 换算；`advanceShift` 成功后调用 `stepRider` 结算；`challenge(job)` 加乘客文案；**120 s 与 4 站不动** | M |
| `src/deliveries.js:30-46` | `packageStep` 的 `hitDelay/integrity` | 信任/受击公式的写法直接搬；不改 `deliveries.js` 本体 | 0 |
| `src/ui/letters.js:36-52` | `letterCard` 明信片 | **到达结算卡**复用 postcard 样式（乘客一句话 + 信任条）；行车中只用 HUD 字幕条，不弹窗 | S |
| `src/world/props.js:1550,1964,2160` | 3 个静止 `astronaut` | 在 pickup 点放 1 个 `astronaut` 克隆作为「等车的人」（无动画；上车即隐藏）；**0 新 GLB** | S |
| `src/main.js:2090-2215` | 主循环 | `updateRiders(dt)`：`tap` 上车/落客（复用 `tap` 语义与 `LINK_RADIUS` 式半径 6 m）、HUD 字幕、`audio.radio('beep')` | S |
| `src/main.js:858-930` | HUD `displayFlight` 拼装 | 在 `mail.listening` 分支旁加 `rider.active` 分支：`tag/goal/task/progress` 直接显示信任条与下一句提示 | S |
| `src/ui/shell.js:88-97` | 驾驶手册 | 加「接客/落客」行；`i18n.js` 约 40 条新词条 | S |
| `src/main.js:2891` | `__RSB` | `rider: () => ({id, trust, state, line})` | S |

### 9.5.5 HUD 线框（行车字幕条 + 结算卡）

```
行车 HUD（#task / #context 之间，不遮挡速度）：
┌ 乘客 机械师·安 ────────────────────────┐
│ 「沙来了。关窗，跟着亮着的光台走。」        │
│ 信任 ▮▮▮▮▮▮▮▯▯▯ 74   [E] 到站落客(停稳)   │
└──────────────────────────────────────────┘

到站结算（postcard 卡，复用 letters.js 样式）：
┌──────────────────────────────────────────┐
│ 机械师·安   SOL 41                         │
│ 「明天还坐你的车。」                          │
│ 信任 82 / 100  ·  +212 PT  ·  已绑定 ★     │
└──────────────────────────────────────────┘
```

### 9.5.6 验收标准（可测）

1. `node tools/sol/rider.mjs`（纯 Node）：
   - 60 s `smooth=1, jerk=0, storm=0` 模拟 → `trust = 50 + 0.45·60 = 77`（±0.1）；`impact=5` 一次 → `−13.5`；`drifting` 1 s → `−0.8`；`stormLocal=1` 10 s → `−3.5`；
   - 阈值：`trust=82` 触发 `arrive_high` 且 `pay = round(fee·0.928 + 0.25·fee) = 212`（fee=180）；`trust=100` 时 `pay=1.25·fee`；`<25` 触发 `asked_off`；停稳 1.4 s 才结算；
   - `rsb.riders.v1` 存读往返；`riderTrustByDistrict()` 分桶求和正确。
2. `__RSB.rider()` 返回 `{id, trust, state, line}`；`__RSB.riderBoard('rider-an')` 仅 dev。
3. 无头场景：`motor` 上客 → 在街区平稳绕行 60 s（≤15 m/s、无碰撞、无漂移）→ 到 `habitat` 停 1.4 s → 结算 `trust≥70`、`pay≥0.9·fee`（trust=77 时 0.908·fee）；另一组全程 3 次 `impact=6` → `trust<30` 且出现 `asked_off` 提示。
4. 文案：每名乘客 7 条 `tr(zh,en)` 全部非空；`i18n` 英文切换后 HUD 不出现中文残留（用现有 `i18n` 测试法）。
5. 性能/资产：0 个新 GLB（复用 `astronaut`）；活动乘客时 draw call 不增（模型本来就存在）；`motor/pit/orders` 测试全绿。

### 9.5.7 成本、归属与砍单

| 工作项 | 人日 |
|---|---|
| 乘客数据（5 人 × 7 句 × 双语，含 3 条 landmark 绑定） | 4 |
| `rider.js` 状态机/公式/结算 + `tools/sol/rider.mjs` | 3 |
| `contracts.js` `ride` 模板 + `dispatch.js` 乘客单 | 2 |
| HUD 字幕条 + 到达明信片 + `astronaut` 站位 + `__RSB` | 2.5 |
| 音频（radio beep/到站 chime）+ i18n + 手册 | 1.5 |
| 存档 + 回归测试 | 1 |
| **合计** | **14（M）** |

- **切片子集（4 人日）**：1 名乘客（占位名 机械师·安，以 m8 角色表为准），1 条路线（motor → habitat，约 120 m），6 句台词（pickup/drift/impact/storm/arrive_high/arrive_low），信任条 + 结算；不做 `ride` 合同、不做夜班乘客单。
- **1.0**：3 名乘客 + 合同模板 + 夜班乘客单 + 1 封绑定信。
- **2.0**：12 名乘客全阵容、信任接入 City Pulse 信任量表、分支请求（「绕路去一趟观星丘」）、车内对话选项（1/2 键）。
- **DLC**：完整广播剧/配音包（VO），多语言配音。
- **砍单序**：2（先砍夜班乘客单→再砍合同模板→再砍到切片 1 人）。

### 9.5.8 反方（Red Team）

1. **「文本是成本黑洞」**：5 人 × 7 句（双语共 ~70 句）；中文约 1,000–1,400 汉字；按 40 汉字/句、1 人日写 20 句 = 4 人日（已在预算里）；2.0 扩 12 人时复用同 7 个 trigger 模板，边际成本下降。
2. **「玩家会跳对话/不看」**：字幕条只有一行，不阻塞驾驶；信任变化是即时的（被撞 −13.5 看得见）；到达卡片才讲故事。**信任必须影响钱与解锁**（pay 公式 + 绑定信），否则拆掉。
3. **「没有 3D 角色表演，出戏」**：1.4 已有 3 个静止 astronaut 与 2D postcard，玩家认知一致；用「车内对讲机」框定，不做嘴唇/身体动画；复用 `audio.radio` 的声音形象（无 VO 时用短促 radio 音）。
4. **「和 City Pulse 的信任重复」**：明确主从：City Pulse 是量表，Rider 是**源项**；接口函数 `riderTrustByDistrict()` 单独导出，方向 2 不接也不会双写（1.0 不接）。
5. **「乘客挡视线/挡物理」**：乘客只在 pickup 点作为现成 `astronaut` 站桩，不参与碰撞体（与现有 3 个静态模型相同）；上车后隐藏，不存在座位上的人体动画。

---

## 9.6 M5 异步「滞留者」 — 代号 **Strand**

### 9.6.1 玩家幻想与动词（以及 1.0 的边界纪律）

- 幻想：**「城市不只是你的」**——昨天的你（或拿着同一串快照码的陌生人）在荒野里留下的信标、没拖走的货舱、没送完的班次，会以「滞留者」的形态留在今天的风里。Death Stranding 式的异步痕迹，但 **1.0 绝对不联网**：1.4 的发行说明写明「没有内购、联机账号或联网服务」（`docs/Afterglow-release.md:36`），不能在商店文案里承诺联机。
- 新动词：**留信标 / 认领滞留货 / 读昨日回声**。
- 1.0 形态：**离线回声-lite** = 每日种子（同一天所有玩家看到同一批滞留物）+ 昨日自己的痕迹回放 + 3 个固定文案信标；**无服务器、无自由文本**。
- 2.0 形态：**快照码**（一串 ≤160 字符的 `base64url`，可粘贴分享）→ 2.0 末端的可选联机（匿名、只上传快照码、无账号）。

### 9.6.2 数据模型（快照位布局，2.0 用；1.0 只存本地）

```js
// rsb.strand.v1（本地）
{ v:1, day:'2026-12-24',
  beacons:[ { x, z, t:0..2, n:0..15 } ],     // 每人每日 ≤3 个，t=类型，n=固定文案 id
  stranded:{ id:'2026-12-24-pod', x, z, kind:0..2, delivered:false },
  scars:[ { x, z, k:0..1 } ],                 // 未认领的滞留物第二天变痕迹（纯视觉）
  echo:{ day:'2026-12-23', x, z, n:0..15 } | null,   // 昨日自己的第 1 个信标回放
  imported: null | { day, beacons:[…], scars:[…] } }

// 快照码载荷（2.0；编码前 88 字节 → base64url 118 字符 / base32 141 字符 ≤160）
偏移  字节  字段
0     1    v=1
1     4    day 的 32-bit 日序号（days since 2026-01-01）
5     4    seed (u32, fnv1a('rsb:'+day))
9     48   8 个信标 × 6 B：x i16(m), z i16(m), t u8, n u8（坐标量化 1 m）
57    16   4 个 scar × 4 B：x i16, z i16
73    2    flags u16（保留）
75    2    crc16-ccitt(payload[0..75))
77    11   保留 = 0（为 2.0 扩展）
```

### 9.6.3 规则与公式

1. **每日种子**：`day = YYYYMMDD`（本地日期）；`seed = fnv1a('rsb:' + day)`；`rng = mulberry32(seed)`（与 `src/contracts.js:13-20` 的 `seeded()` 完全同款，保证可重现、可单测）。
2. **滞留货舱**：每日 `rng` 从 12 个锚点里抽 1 个（`SITES` 4 + `PODS` 4 + `LANDMARKS` 3 + 泄漏点 `LEAK_POS` = 12，全部复用 `frontierPlan.js:4-17`、`config.js:75` 的现成坐标，不新增几何），再抽 `kind ∈ {水, 食, 冷却剂}` 与 1 条固定文案 `n`；货舱质量 220 kg（M1 的 pod 档）。把它拖到任一已通电 `depots`（`dispatch.js:5-10`）或已亮光台 12 m 内停稳 1.4 s → 交付：`credits += 120`（写回 `contracts.js` 的 `credits`），`City Pulse` 对应水/食/冷却 +（2.0 接口，方向 2）；当日未交付 → 第二天变成 `scar`（纯视觉，不惩罚）。
3. **信标**：`B` 键在车旁 4 m 处放置 1 个（每日 ≤3）；类型在暂停菜单里选：`0 充能(经过 +3% 电量，每信标每日一次)` / `1 警示(地图显示，风暴失锁时不消失的静态路标)` / `2 路标(自定固定短句，无自由文本)`。信标写入 `rsb.strand.v1`；下一日第一条自动变成 `echo`（「昨日你的信标」）以给单人玩家连续感。
4. **导入快照（2.0）**：在 Shell 的「滞留者」面板粘贴快照码 → 解码 → 合并 8 个信标上限（去重按 6 m 内）→ 存 `imported`；每 Sol 只能导入 1 次；导入信标首次靠近 5 m 给 `+8%` 电量（一次性）与一条固定文案卡（复用 `letters.js:36-52` postcard）。
5. **防刷**：信标每日 ≤3、导入每日 ≤1、充能效果每信标每日一次、`stranded` 每日 1 个；不引入新货币（奖励走 `contracts.credits` 与 `rsb.eye.v1.cores` 已有/相邻账本）。
6. **无联机 1.0 的硬约束**：`src/systems/strand.js` 内不得出现 `fetch/XMLHttpRequest/WebSocket/navigator.sendBeacon`；用 `rg` 作为验收项。

### 9.6.4 与仓库现有实现的映射

| 文件:行 | 现有角色 | 改造点 | 量级 |
|---|---|---|---|
| `src/systems/strand.js`（新） | — | 纯模块：`dayKey()/seedDay()/planStranded(day)/placeBeacon()/encodeSnapshot()/decodeSnapshot()/mergeSnapshot()` | M |
| `src/contracts.js:13-20` | `seeded()` mulberry32 | 复制同款 `mulberry32`；不修改原函数 | 0 |
| `src/contracts.js:8,88` | `STORAGE='rsb.contracts.v2'`、`saveContracts` | 奖励写入 `credits` 由 `main.js` 调 `saveContracts`；不改 schema | S |
| `src/expedition.js:15-20` | `read/write` | 新 key `rsb.strand.v1` | S |
| `src/world/frontierPlan.js:2-17`、`config.js:75` | `SITES/PODS/LANDMARKS/LEAK_POS` | 12 个滞留锚点全部复用；**零新坐标** | 0 |
| `src/dispatch.js:5-10` | 4 个 `depots` | 作为拖货交付点（与 M1 `tether.js` 的交付判据共用 `dist<12 && speed<1.55`） | S |
| `src/ui/chart.js:384,491-513` | `draw(st)` / 站点循环 | 传 `strand:{beacons,stranded,scars,echo}`；画 3 种小图标 + 一个拖货目标圈 | S |
| `src/ui/shell.js:100-127` | `contracts` 页面 | 页尾加「滞留者：今日货舱 / 快照码」面板（2.0 才有输入框）；1.0 只显示今日货舱与地点 | S |
| `src/ui/letters.js:36-52` | `letterCard` postcard | 固定文案卡（16 条双语）复用 | S |
| `src/world/bays.js:10-16` | `stamp(index, unlock)` 的 mask→视觉先例 | 信标/拖货交付可复用「mask 变化 → 灯光/材质变化」低成本反馈 | 0 |
| `src/main.js:218-230` | `freeLanding(x,z,maxR)` | 滞留货舱落点用 `freeLanding` 合法性校验（现有函数） | 0 |
| `src/main.js:2858-2860` | keydown | 加 `if(k==='KeyB') placeBeacon()`；`interactivePoints()`（2880-2890）追加每日货舱点 | S |
| `src/main.js:2891` | `__RSB` | `strand: () => ({day, beacons:n, stranded, scar:n, imported:!!})` | S |

### 9.6.5 验收标准（可测）

1. `node tools/sol/strand.mjs`（纯 Node）：
   - 同一 `day` 调 `planStranded` 1000 次结果完全一致；不同 `day` 至少 90% 不同；
   - `encodeSnapshot/decodeSnapshot` 10,000 次随机快照往返逐字节相等；编码长度 ≤ 160；
   - `decodeSnapshot` 对坏 CRC / 截断 / 越界坐标返回 `null` 不抛异常；
   - `mergeSnapshot` 幂等（同一快照导入两次结果相同）；8 信标上限生效；
   - 源码静态检查：`strand.js` 内无网络 API 字符串。
2. `__RSB.strand()` 返回 `{day, beacons, stranded:{x,z,kind,delivered}, scars, echo, imported}`；同日刷新页面后状态保持；改日期后 `stranded` 换点且前一日未交付变 `scar`。
3. 无头场景：用 `__RSB.strand()` 取滞留货舱坐标，M1 拖到最近 depot 停稳 1.4 s → `credits` +120、`delivered=true`；`chart.draw` 收到 `strand.beacons.length` 个信标。
4. 存档：`rsb.strand.v1` 缺失/损坏（JSON 截断）时回退到当天默认值不崩（与 `read()` 的 try/catch 一致）。
5. 性能：全部为 Canvas 2D 小图标，0 draw call；只增 16 条 i18n 固定文案。

### 9.6.6 成本、归属与砍单

| 工作项 | 人日 |
|---|---|
| 纯模块（日种子/货舱/信标/编解码/合并）+ `tools/sol/strand.mjs` | 3 |
| 滞留货舱生成/交付（接 M1）+ 奖励入账 + `scars/echo` | 2 |
| `B` 键信标 + 地图图标 + 面板 + 16 条固定文案 | 2 |
| 存档/`__RSB`/i18n | 1 |
| **1.0 离线回声-lite 合计** | **8（M）** |
| 2.0 快照码 UI + 导入合并 + 防刷 | +4 |
| 2.0 可选联机（匿名上传/拉取快照、HTTPS、隐私声明、限流、运维） | +20–30（L/XL，不含法务） |
| **2.0 合计增量** | **+24–34** |

- **切片子集（0–1 人日）**：不做；最多在 `chart.draw` 上放 1 个「昨日信标」图标做气氛（0.5 人日）。
- **1.0**：离线回声-lite（8 人日）。
- **2.0**：快照码（+4 人日）→ 可选联机（L/XL）。
- **DLC**：「共享城市季」：社区共同目标（全服拖货总量解锁涂装）、赛季快照。
- **砍单序**：1（最先砍；联机部分永远不进 1.0）。

### 9.6.7 反方（Red Team）

1. **「异步共享没有服务器就是伪共享」**：对。所以 1.0 只卖「每日种子 + 昨日回声」的仪式感，不吹联机；快照码是 2.0 的诚实中间态；在线是 2.0 之后的可选项，且需要后端/隐私/限流预算，不计入 1.0。
2. **「改系统时钟就能刷每日」**：刷的是自己的单机世界，无交易无排行，不构成经济漏洞；`rsb.strand.v1` 记录 `day`，跨日只影响自己。
3. **「自由文本信标会引入审核」**：1.0/2.0 都**只允许 16 条固定文案 id**，不做自由文本，审核成本 = 0。
4. **「和 M1 重复计费」**：M5 的拖货直接调用 M1 的 `tether` pod 档与交付判据，不新写拖拽；M5 自身只有 8 人日且不碰物理。
5. **「玩家不在意别人的痕迹」**：所以 M5 在 PI 排序最后、砍单第一；它的价值是留存仪式（每天打开看一眼今日货舱）而非核心驾驶，先让 M1/M3/M2 站住再谈。

---

## 9.7 砍掉 / 延后的备选（反方清单）

| 代号 | 构想 | 初始诱因 | 为什么砍 | 仓库里已有的替代 |
|---|---|---|---|---|
| X1 | 车载风筝/风帆发电（风暴里充电） | 公式漂亮：`P=½ρCtA·v_rel³`，可直接写成 `grid.battery += k·local(phys)·speed·dt` | **与风暴的危险叙事相反**：现有账本让风暴扣你电（`FILM.LANCE_DRAIN`）、失你导航（`NAV`）、挡你发射（`launchWindowHold` 1489-1514）；给风暴充电会让玩家故意留在风暴里，抵消三套既有设计。且漂移回充已存在（`expedition.js:31-42` 的 `stats.boost` 漂移回充） | 漂移回充、光台太阳能（`updateGrid` 1011-1023）、`launch` 升级 +18% 电量（`main.js:1082`） |
| X2 | 沙地整平 / 铺路（可改地形） | 看似给「驾驶」加建造维度 | 现有地形是静态三角网格（`config.js:77 TERRAIN 570 m/364 段`，`height.js:724 surfaceAt`、`terrain.js`），改地形要动碰撞/高度/存档/流式，成本 L 且性能不可控；而 `updateSand`（`main.js:1308-1353`）已经给了「开车轮把沙刮开/把样本点埋住」的零成本版本 | `SAND.DRIVE=0.10`（1249）、`buried` 覆沙机制、`updateSand` |
| X3 | 手动改天气（把 `KeyT` 从 QA 变玩法） | 现成代码，1 行就能用 | 风暴的可预报性与「任务编排风暴」（`stormField.arm(48)`，`main.js:982`）是 1.4 最值钱的设计，手动开关把它降级为按钮；`KeyT` 保持 QA 专用 | `stormField.arm/holdSky/freeSky`（`storm.js:95-120`） |

> 这三个都写在这里，是为了主协调者看到「我们考虑过并主动砍掉」，而不是漏掉。

---

## 9.8 机制 × 系统耦合矩阵（乘法证明）

### 9.8.1 完整矩阵

| 机制 | City Pulse（电/水/氧/热/信任） | Living Storm | Rig Lab（车型/模块） | Radio-Letters | 任务 / 经济 | 音频 / 视觉 | 存档 / 测试 |
|---|---|---|---|---|---|---|---|
| **M1 Tether** | 耗电与电网同源：`grid.battery −= DRAIN`（`main.js:1173` 同量级）；拖水/食货舱→城市资源（2.0 方向 2） | 拖物受风 `wind`（`main.js:2122-2127`）；风暴 `gust` 横向扰动；风暴里拖货更容易打滑；`stormField.local` 给拖物积尘 | `MASS_R`（260/420）+ `CRR` 决定拖速（9.2.4 表）；T-8 拖重货保留 69% 速度 vs RD-06 57%；`winch` 是方向 4 的一个模块槽 | 拖回搁浅货舱/信箱 → 触发一条固定 Radio 便笺 | 新 `haul` 模板（`contracts.js:107-128`）；拖货交付复用 `deliveries.js` 完整度 | 缆绳 1 draw call；张力条 + 收缆音；拖物犁沙粒子 | `rsb.tether.v1`；`tools/sol/tether.mjs`；`__RSB.tether()` |
| **M2 Eye** | 眼壁耗电 `EYE_DRAIN=0.02/s`（`chargeAt=1` 时 1.8 s −3.6%）；风眼=短暂的生产/补水窗口（2.0） | `coverage` 乘 `(1−eyeMask)`；`windAt` 切向风；`gust×1.45`；`outlook.eyeIn/eyeR`；第二张墙 | 风眼晶核 = 三阶升级货币（方向 4）；风眼边界 21 m/s 的移动速度对车顶速有要求（抢在眼合拢前进出） | 第 9 封信/广播提到「静风核」；观测阵列（`LANDMARKS[0]`）对白 | 带眼风暴成为「限时窗口」任务（委托 `storm` 模式扩展 `ctx.eye`） | 第二张墙 + 眼内 `local=0`（现成粒子抑制）+ 闪电；`weatherLabel` 新分支 | `rsb.eye.v1`；`tools/sol/storm_eye.mjs`；`__RSB.eye()` |
| **M3 Bearings** | 失锁时省电（少绕路）；无直接量表耦合 | **σ ∝ dust**：`stormField.local` 直接进 `σ_i`；`nav.blind` 时它是唯一目标源；`objectiveTarget()` 接管 `guidance.update(blind)` | 天线/传感器模块（2.0）：`comms` 升级（`expedition.js:10`「惯性导航·沙暴中保留路线」）可降 σ 或允许 2 方位 | **隐藏频段短笺 3 条**只能测向找到；`radioMail.hud` 改由 `df.locked` 判定 | 委托 `survey`/`relay` 的 `ctx` 可要求 `df.locked`；奖励走 `contracts.credits` | 地图射线 + 置信圆（`chart.draw` 扩展）；`cue('sonar')` 三声 | `rsb.df.v1`；`tools/sol/df.mjs`；`__RSB.df()` |
| **M4 Riders** | **信任源项**：`riderTrustByDistrict()` 直接喂给 City Pulse 信任量表（2.0）；夜班送达→配送信任 | 风暴里 `trust −0.35/s`；风暴台词；风暴中乘客要求绕开前沿 | 座位/悬挂/载客舱模块（方向 4）；T-8 车厢 vs RD-06 单座；`route` 稳定性读 `phys.lateral/longAcc` | 乘客台词 = 广播剧的「小人物线」；`bonded` 解锁 1 封 Radio 来信 | 新 `ride` 模板（`contracts.js`）；夜班第 4 种 offer（`dispatch.js`）；夜班 120 s 内多目标 | HUD 字幕条 + postcard 结算卡（`letters.js:36-52`）；`astronaut` 站位（0 新 GLB）；`radio('beep')` | `rsb.riders.v1`；`tools/sol/rider.mjs`；`__RSB.rider()` |
| **M5 Strand** | 每日滞留货舱 kind ∈ {水,食,冷却剂} → 交付给城市资源（2.0） | 风暴**不摧毁**滞留货舱但「眼过境」会改变可达路线；`scars` 记录昨日风迹 | 拖货用 M1 的 pod 档；无独立模块 | 16 条固定文案 + 导入信标的第一人称短笺（复用 postcard） | 每日 1 货舱 + 信标 ≤3；奖励写回 `contracts.credits`（+120）；`seeded` 同款 RNG | 地图 3 种小图标；0 draw call | `rsb.strand.v1`；`tools/sol/strand.mjs`；`__RSB.strand()` |

> 读法：行是「谁」，列是「与谁发生关系」，每个非空格都写了一个**具体字段/函数名**，不是形容词。任何一格如果只写得出形容词，就说明这个机制还没有和既有系统咬合。

### 9.8.2 四支柱耦合评分卡（C 的来源）

| 机制 | City Pulse | Living Storm | Rig Lab | Radio-Letters | 合计/4 = C |
|---|---|---|---|---|---|
| M1 Tether | 4 | 5 | 5 | 3 | **4.25** |
| M2 Eye | 4 | 5 | 3 | 3 | **3.75** |
| M3 Bearings | 2 | 5 | 2 | 5 | **3.50** |
| M4 Riders | 5 | 4 | 3 | 5 | **4.25** |
| M5 Strand | 3 | 4 | 2 | 3 | **3.00** |

C 是「与四支柱的耦合分」：3 = 改了它一个字段；4 = 读两个账本并改一个；5 = 让两个既有系统在它身上互相触发（如 M1：风→拖物→电量→完整度）。

### 9.8.3 状态空间乘法（为什么是相乘不是相加）

1.4 已有的「天气-座舱」可区分状态 = 6 风暴相态 × 2 导航状态（`lock≥0.34` / `blind`，`NAV.BLIND=0.34`，`main.js:1445`）= **12**。

| 加入 | 新维度与状态数 | 累计组合（上界） | 加法若只加 1 条并行轨 |
|---|---|---|---|
| 1.4 基线 | 6 phase × 2 nav | 12 | 12 |
| +M1 | tether 4：idle / anchored / winch / tow | 48 | 16 |
| +M2 | eye 3：outside / eyewall / inside | 144 | 19 |
| +M3 | df 4：0 / 1 / 2+valid / locked | 576 | 23 |
| +M4 | rider 6：none / aboard×{ok,bonded,walk} | 3,456 | 29 |
| +M5 | strand 3：none / beacon / pod | **10,368** | 32 |

> 这是「系统可区分情境」的上界，不是内容量。它的意义：**同一个风暴过境，在有眼/无眼、有拖物/无拖物、盲导/正常、有乘客/无乘客时，玩家的目标是完全不同的四组决策**——5 个模块把 12 个既有状态放大到上万个可区分情境；而若每个机制各做一条平行任务线，只多 5 个孤立关卡。方向 5 的内容预算只需为其中 **3–5%（≈ 300–500 个情境）写专门触发**，其余由系统自动组合。

### 9.8.4 五条组合配方（每条都是「无新代码的涌现任务」）

- **A 风眼渡船（M2+M3+M1+M5）**：`arm(48)` 风暴 → `outlook.eyeIn` 倒计时 → `nav.blind` 时 3 次 `X` 测向（σ 被 dust 放大）→ 进眼（`local=0`→`updateNav` 自动恢复）→ 取风眼晶核 → 眼过后拖 M5 滞留货舱到站。*触发字段*：`eyeIn, nav.lock, df.est, tether.mode, strand.stranded`。
- **B 风暴快递（M1+M4+LS）**：载着机械师·安（trust 50）+ 拖 420 kg 货舱 → 拖曳降速 57% → 风暴 `gust` 让拖物横摆 → 乘客 `trust` 掉 → 到达 `arrive_low`（乘客 1 句冷话 + 少拿钱）；改走 T-8 → 保留 69% 速度。
- **C 盲航（M3+LS+Letters）**：dust=0.8 风暴 → `nav.blind=true`，箭头消失（`main.js:858` 的 `blind`）→ 地图无样本/路线（`main.js:271-272`）→ 按 X 三次 → 置信 4.8 m → 落锁 1 条隐藏短笺。
- **D 拾荒者（M5+M1+M2）**：今日滞留货舱刷在 `LANDMARKS[0]`（`(-126,-126)`，`frontierPlan.js:14`）→ 风眼正好经过它 → 进眼拾取/挂钩，眼合拢前拖走。
- **E 电网抢修（M1+M2+City Pulse）**：眼壁 `EYE_DRAIN` 把电量打低 → 用 M1 把 battery trailer 从风站拖到暗区（光台 0.05+0.09·sun，`main.js:1025`）→ 拖运耗电 vs 恢复速率形成资源抉择。

### 9.8.5 耦合循环图（ASCII）

```
                     ┌──────────── stormField.local(x,z) ─────────────┐
                     │                    │                          │
                     ▼                    ▼                          ▼
        [NAV.lock ↓ → nav.blind]   [r.film ↑ / roverFilm ↑]   [EYE: local=0 (eyeMask)]
                     │                    │                          │
              M3: X 测向(σ∝dust)     F: 吹扫(耗电)              nav 自动恢复 + 风眼晶核
                     │                    │                          │
                     ▼                    ▼                          ▼
        [df.est → objectiveTarget]  [grid.battery ↓/↑] ──── M1 收缆/拖曳耗电
                     │                    ▲                          │
              E 落锁 → 隐藏频段短笺   光台太阳能(updateGrid)    拖 220/420/700 kg → 降速
                     │                    ▲                          │
                     ▼                    │                          ▼
        [Radio-Letters / 广播剧]     [City Pulse 五量表] ◀── 拖货交付 / 乘客信任(M4) / 滞留者(M5)
```

### 9.8.6 与其他方向负责人的接口契约（主协调者可直接裁决）

| 对方 | 我提供（可直接写进其文档） | 我需要对方提供/确认 | 冲突点与裁决建议 |
|---|---|---|---|
| 方向 2 City Pulse（m2） | `riderTrustByDistrict()` 作「信任」源项；`EYE_DRAIN` 作「电」的负项；拖货交付事件作水/食/热源项 | 五量表 `add(source, delta)` 的调用名；1.0 里 City Pulse 未接线时我只写 `grid.battery` | 「信任」只保留一根：City Pulse 是条，Rider 是源；M5/M2 不新造量表 |
| 方向 4 Rig Lab（m4） | winch 模块槽（`slot:'winch'`，3 档：4.5/6.0/8.0 m/s、T_MAX 26/32/38 kN）；风眼晶核为三阶货币；质量/驱动基线 | T-8 的 `MASS_R`（我按 420 kg 假设）；五车定位对 `MASS/DRIVE/TOP` 的数值 | 拖曳速度表按 `VEHICLE_MASS` 重算（§9.2.4 公式不变） |
| 方向 10 Living Storm（m6） | `EYE_R=84, EYE_TRAIL=316, EYE_WALL=18`；`eyeMask/eyewall/windAt` 公式；`outlook.eyeIn`；`timeToClear` 零改动 | 超级单体事件类型进 `HOLD`/事件表；预报误差模型是否直接给 `eyeIn` 加噪 | 眼是覆盖乘法洞，不是第 7 相态（不碰 `timeToClear`） |
| 方向 8 叙事（m8） | 隐藏频段短笺 3 条、5 名乘客 ×7 句、16 条信标固定文案的槽位与触发器（均不改 6 封 canon 信） | 乘客身份/语气对齐 m8 的 18 角色表与 77 集电台（Sol 387–407，切片 Sol 388）；「静风核」伪科学解释的一句话出处 | 文本由叙事组最终定稿，我保留 trigger 接口与 `rsb.radio.v1` 槽位 |
| 方向 6 合同（m7） | `mode:'haul'`（拖到站）、`mode:'ride'`（载客信任）、`ctx.eye`（眼窗内完成）三个谓词接口 | 奖励曲线与 Sol 轮换（`contracts.js:67-78`） | 新模板只追加 `TEMPLATES` 数组，不改 `stepContract` 旧分支行为 |
| 方向 7 世界（m12） | 锚点表 `tetherPlan.js`：复用 `SITES/PODS/LANDMARKS` 的 11+2 个坐标；3–5 km² 扩图时按同 schema 追加 | 新图 12 个锚点坐标（米）与 `freeLanding` 校验 | 1.0 只在现有 246 m 圆盘内落锚点，不等新图 |
| 方向 11 音频（m11） | `winch`（0.3–1.5 kHz 带通 + 收缆节拍）、`eye`（低频啸叫 + 雷电）、`df`（三声 `sonar` 变体） | 与现有 `CHIMES`/`_burst/_sub` 的命名和响度预算 | 全部走 `audio.cue()` / `radio()` 已有入口 |
| 方向 13 技术（m13） | 增量预算：+1 mesh（眼壁墙）、+1 Line（缆绳）、+1 圆盘体碰撞（拖物）、0 新 GLB、0 网络（1.0） | `cdp-frame-cost` 的回归门槛（我写 ±3% / +1.2%） | 超预算先砍第二张墙与缆绳曲线细分 |
| 方向 16 风险（m16） | 砍单序 §9.9.4、触发阈值 §9.11 | gate 放行标准并入其风险表 | M5 联机不进 1.0；M3 为不可砍底线 |

---

## 9.9 归属（1.0 / 2.0 / DLC）、切片子集与 2/6/12 周计划

### 9.9.1 归属总表

| 机制 | 15 分钟切片（2 周） | 1.0 上市（≤12 周） | 2.0 | DLC |
|---|---|---|---|---|
| M1 Tether | **M1-lite 4 人日**：1 锚点自救收缆 + 拖 1 个 220 kg 货舱 20 m | 完整 15：13 锚点 + 3 档拖物 + 受风 + 完整度 | 挂车铰接、双绳、可损拖物 | 多挂车货列 |
| M2 Eye | **M2-lite 3 人日**：眼几何 + `windAt` + `weatherLabel` + 粒子/雾自动清空；**不做第二张墙/晶核** | 完整 20：随机超级单体（35% 峰值带眼 + 横风偏移 ±60）+ 风眼晶核 + 眼壁耗电 + 第二张墙 | 闪电链、双风眼、眼壁计时赛 | 「风暴季」+ 三阶风眼改装 |
| M3 Bearings | **M3-lite 4 人日**：1 个隐藏信标 + 3 次 `X` + 简单置信圆 + `E` 落锁 | 完整 12：隐藏频段短笺 3 条、GDOP 提示、冷却、4 条上限 | 移动目标、分频、干扰 | 无 |
| M4 Riders | **M4-lite 4 人日（可选）**：1 名乘客、1 条 120 m 路线、6 句 | 3 名乘客 + `ride` 模板 + 夜班乘客单 | 12 名乘客 + City Pulse 信任接入 + 分支请求 | 配音全量包 |
| M5 Strand | 不做（0–0.5：只画昨日信标） | 离线回声-lite 8 人日：每日种子 + 1 滞留货舱 + 3 信标 + 16 固定文案 | 快照码 +4；可选联机 +24–34（需服务器与隐私预算） | 「共享城市季」社区目标 |

**总账（我的 5 机制本体，不含其它支柱/切片本体/内容制作）**：完整 1.0 = 15+20+12+14+8 = **69 人日**；加集成/回归/盲测缓冲 15 人日 = **84 人日 ≈ 2 人 × 8.5 周**。切片子集（M3-lite + M1-lite + M2-lite）= **11 人日**；加 M4-lite = 15 人日。

### 9.9.2 15 分钟切片：插入点与最小子集（与方向 14 的 beat sheet 合并）

> 方向 8（m8）已把切片定为 **Sol 388「风墙」暴风夜**（`props.js:2475` canon：全球性沙尘暴 Sol 388）；下表是「可插入窗口」，按其 beat sheet 平移即可。场地只要求有：1 个可测向目标、1 个固定锚点 + 1 个 220 kg 货舱、1 次 `stormField.arm()` 的风暴。

| 分钟窗 | 建议 beat | 机制 | 最小实现（文件） | 脚本数据 | 验收信号（测试） |
|---|---|---|---|---|---|
| 0:00–2:00 | 现有开场驾驶与城市灯光 | — | — | — | 现有切片 |
| 2:00–4:30 | **「信号断了」**：`holdSky` 结束/风暴逼近 → `nav.blind` 箭头消失 → 提示「按 X 测向」→ 3 个位置各一次 → 地图射线 + 置信圈 → 进圈按 E 落锁 → 打开 1 条隐藏短笺（城市记忆/电台） | M3-lite | `src/systems/df.js`、`chart.draw`、`KeyX`、`#df-row`、`rsb.radio.v1` 1 条 | 目标固定（如 `LANDMARKS[0] (-126,-126)` 或切片街区旁 60 m），`SIGMA0=2.0`，无隐藏短笺系统，仅 1 条 | `__RSB.df()`：3 次 X 后 `est.ok===true`、`dist(est,真值)<8 m`；`locked` 含目标 |
| 4:30–6:30 | **「陷住的车」**：街区外 1 个陷沙货舱（220 kg）+ 1 个锚环；`Q` 挂绳、自拉 20 m；再挂货舱拖到站台停稳结算 | M1-lite | `src/vehicle/tether.js`、`physics.js:112-121` 3 行、`KeyQ`、`#tether-row`、`THREE.Line` | 锚点取 `PODS[i]` 或 `SITES[i]`（现成坐标）；`pod 220 kg` | 收缆 30→6 m ≤ 6.0 s；拖 220 kg 稳态 13.0±0.4 m/s；交付事件触发 |
| 6:30–9:30 | **「风眼」**：风暴 `peak` 开始 → 顶栏 `风眼 0:08` → `local→0`，雾散、粒子停、`nav.lock` 在眼内自动恢复 → 眼壁合拢 `gust×1.45` | M2-lite | `storm.js` 的 `eyeMask/windAt/outlook`、`weatherLabel`、`main.js:2122-2127` | `arm(lead)` 使 peak 落在 6:30；`crossOffset=0` 固定过岛心；`EYE_R=84, EYE_TRAIL=316` | 眼内 `local<0.03` 持续 8.0±0.2 s；`nav.lock` 0.2→≥0.95；`timeToClear` 不变 |
| 9:30–12:00 | （可选）**「顺路的人」**：站台 1 名乘客（现成 `astronaut`）→ 目的地；6 句台词 + 信任条 + 结算卡 | M4-lite | `src/systems/rider.js`、`src/story/riders.js`（1 人）、HUD 字幕条 | `from/to` 取切片街区相邻 `ZONES`（约 130 m）；`fee 180` | 平稳到站 `trust 55±3`、`pay≈0.82·fee`；中途漂移/撞击则 `trust` 下降 ≥13 |
| 12:00–15:00 | 收束：把货舱/信任奖励交给当前切片主线，切回现有结算/发射 | — | — | — | 现有切片 |

**若只有 1 人 × 2 周（10 人日）**：按 M3-lite 4 → M1-lite 4 → M2-lite 3（若只剩 2 人日：只做 `eyeMask + weatherLabel`，不做 `windAt` 切向风）→ M4-lite 砍掉。M3 与 M1 为切片必做；M2-lite 是 stretch。

### 9.9.3 2 周 / 6 周 / 12 周排期（只列本方向 5 个机制）

| 阶段 | 周 | 交付内容 | 人日 | 容量假设 |
|---|---|---|---|---|
| **P0 切片** | W1–2 | M3-lite 4 + M1-lite 4 + M2-lite 3 + `__RSB`/纯测试 1 | **12** | 2 人 × 2 周（20 人日容量，余量给切片本体） |
| **P1 Alpha** | W3–6 | M1 full 剩余 11 + M2 full 剩余 17 + M3 full 剩余 8 = 36；每周一次 `cdp-frame-cost` + 纯测试 | **36** | 2 人 × 4 周（40 人日） |
| **P2 Beta** | W7–10 | M4 full 14 + M5 echo-lite 8 + 性能/存档回归 6 | **28** | 2 人 × 4 周（40 人日，余量给内容/QA） |
| **P3 收尾** | W11–12 | 盲测修复、文案本地化、切分支、验收清单逐项打勾 | **8** | 2 人 × 2 周（20 人日） |
| **合计** | | 5 机制本体 69 + 缓冲 15 | **84 人日** | ≈ 2 人 × 8.5 周；剩余容量 36 人日可回收给其它方向 |

> 每个阶段的放行标准（gate）见 §9.11 的「触发阈值」列与 §9.10 的测试表；**没通过纯模块测试 + 无头场景的机制不得进下一阶段**。

### 9.9.4 砍单顺序决策树（按本方向剩余人日 R）

```
R >= 69：全量 1.0（15+20+12+14+8 = 69 人日）
61 <= R < 69：砍 M5 echo-lite（−8）                → 61
51 <= R < 61：再砍 M4 full→M4-lite（−10）           → 51
36 <= R < 51：再砍 M2 full→脚本化（−15）            → 36
25 <= R < 36：再砍 M1 full→M1-lite（−11）           → 25
17 <= R < 25：再砍 M3 full→M3-lite（−8）→ 17；再砍 M4-lite（−4）→ 13
11 <= R < 17：只留切片三件套 M3-lite + M1-lite + M2-lite = 11
 8 <= R < 11：砍 M2-lite（−3）→ M3-lite(4) + M1-lite(4) = 8
 R <  8 人日：只留 M3-lite（3～4）                  → 不可再低（NAV 失锁的兜底体验）
```
外部触发阈值（任一命中就自动往下一档砍）：
- 切片盲测中「新动词认知率」< 60%（5 个盲测问题见方向 14）→ 砍 M4-lite 与 M5；
- 沙暴场景帧耗时回归 > 3%（`cdp-frame-cost`）→ 砍第二张墙（M2）；仍超 → 砍缆绳曲线；
- 英文本地化预算 < 2 人日 → M4 台词减半、M5 文案 16→8 条；
- 无后端/隐私/运维预算 → M5 联机永久移出 2.0，只保留快照码。

---

## 9.10 验收与测试计划（汇总）

### 9.10.1 纯模块测试（Node，仿 `tools/sol/orders.mjs` 的 37 行风格）

| 测试文件（新） | 断言数（建议） | 关键断言 |
|---|---|---|
| `tools/sol/tether.mjs` | ≥ 12 | 10k 随机张力 ∈ [0,T_MAX]；绳长 ∈ [4,40]；稳态拖速表 ±0.3 m/s；收缆 30→6 ≤ 6.0 s；存读往返 |
| `tools/sol/df.mjs` | ≥ 10 | 无噪声交会 <1e-6 m；固定种子统计与 9.4.4 表一致；GDOP 拒绝同点/10°；`measure` 位移/距离/冷却门；存读往返 |
| `tools/sol/storm_eye.mjs` | ≥ 9 | `eyeS` 时刻表；`local(eye)=0`、`local(out)=0.75±0.05`；驻留 8.0±0.2 s；`timeToClear` 与 1.4 基线差 ≤0.5 s；1000 随机点无 NaN |
| `tools/sol/rider.mjs` | ≥ 8 | 60 s 平稳 trust=77±0.1；impact=5 → −13.5；drift 1 s → −0.8；阈值触发 `arrive_high/asked_off`；pay 公式；存读往返 |
| `tools/sol/strand.mjs` | ≥ 9 | 同日种子一致；encode/decode 10k 往返；长度 ≤160；坏 CRC 返回 null；merge 幂等；无网络 API |

### 9.10.2 `window.__RSB` 新增访问器（`main.js:2891` 起，dev 模式）

```js
tether: () => ({ mode, rope, tension, hitched, pod:{id,delivered}, integrity }),
tetherHook: (anchorOrPod) => ...,        // 仅 dev：确定性挂载
df: () => ({ targetId, fixes: fixes.length, est:{x,z,radius,ok}, locked }),
dfMeasure: (targetId) => ...,            // 仅 dev：一次合成测量（用真实车位置）
eye: () => ({ eyeS, eyeR, inEye, eyeIn, chargeAt }),
eyePin: (crossOffset = 0) => ...,        // 仅 dev：把 peak 定在 edge=160
rider: () => ({ id, trust, state, line }),
riderBoard: (id) => ...,                 // 仅 dev
strand: () => ({ day, beacons, stranded:{x,z,kind,delivered}, scars, echo, imported }),
strandAdvanceDay: () => ...              // 仅 dev：换日回放
```
每个访问器都是只读快照（返回新对象），不改变游戏状态；`*Hook/*Pin/*Advance` 只在 `import.meta.env?.MODE!=='production'` 下存在（与现有 `__RSB` 同条件，`main.js:2891`）。

### 9.10.3 无头 / 浏览器验收矩阵

| 场景 | 步骤 | 通过阈值 |
|---|---|---|
| M1 收缆 | `tetherHook('anchor:site-N')` → 30 m 外 → 按住 Q（`__RSB` 注入按键 `KeyQ`） | 到 6 m ≤ 6.0 s；`tension ≤ T_MAX`；电量下降 |
| M1 拖运 | 挂 `pod:220` → 全油门 15 s；再拖到站停 1.4 s | 15 s 车速 13.0±0.4 m/s；交付事件 1 次；完整度按公式下降 |
| M2 风眼 | `eyePin(0)` → 步进 26 s（1/60 固定步） | `local(0,0)<0.03` 持续 8.0±0.2 s；`nav.lock` 0.2→≥0.95；`timeToClear` 逐秒 diff ≤0.5 s |
| M2 眼壁 | 车停在 r=EYE_R 处 1.8 s（`chargeAt≈1`） | `grid.battery` 下降 3.6%±0.5%；`gustEnv` ×1.45±0.05 |
| M3 测向 | `pinStorm('peak')` 或 `arm()` 等 `nav.blind` → 停在 3 个 60 m 外的点各按 `X` → 进圈按 `E` | `est.ok` 在第 2 次后为真；`dist(est,真值)<8 m`；`locked` 含目标；信件/委托推进 |
| M3 坏几何 | 同点连按 2 次 X（绕过位移门用 dev hook） | `est.ok===false`；HUD 提示换位置；无 NaN |
| M4 乘客 | 拾取 `rider-an` → ≤15 m/s 60 s → 到站停 1.4 s；另一组撞 3 次 `impact=6` | 第一组 trust≥70 且 pay≥fee；第二组 trust<30 触发 `asked_off` |
| M5 滞留 | `strand()` 取货舱 → M1 拖到最近 depot 停 1.4 s；再 `strandAdvanceDay()` | `credits` +120；`delivered=true`；次日原货舱变 `scar`；无网络请求 |
| 性能 | `node tools/cdp-frame-cost.mjs <url> 9334 storm …`（沙暴固定机位）与起点机位 | 沙暴帧耗时增量 ≤ +3%；起点 ≤ +1.2%；draw calls +≤2 |
| 截图 | `pinStorm('front')` 与 `pinStorm('peak')`/`eyePin` 各一张沙暴对比 | 第二张墙可见；无 z-fighting；`docs/screenshots` 留存 |
| 本地化 | 现有 `i18n` 切换至 EN | 新 HUD / 台词 / 手册无中文残留 |
| 回归 | `node tools/sol/orders.mjs`、`drive.mjs`、`motor.mjs`、`pit.mjs`、`flight.mjs`、`extras.mjs`、`tools/sol/field.mjs` | 全部继续 PASS |

### 9.10.4 验收口径说明

- 所有「±」阈值是**验收门**，不是最终手感调参；调参只允许改常量表（`TETHER/DF/EYE_*/RIDER/STRAND`），不允许改公式与状态机。
- 浏览器验收统一在 `?qa=1`/`__RSB` 存在的非生产构建下做（与现有 `main.js:2891` 同条件），生产包不包含 `__RSB`（现有构建已按 `MODE!=='production'` 剥离）。
- 测试脚本风格与现有 `tools/sol/*.mjs` 相同：`import assert from 'node:assert/strict'`、`console.log('PASS …')`、无第三方测试框架。

---

## 9.11 风险登记与反方（Red Team）

| ID | 风险 | 概率 | 影响 | 触发信号 | 缓解/验收 | 砍单/回落 |
|---|---|---|---|---|---|---|
| R1 | 5 个新动词 + 3 个新键造成认知过载 | 中 | 高 | 切片盲测「新动词认知率」<60% | 切片只上 3 个（M3/M1/M2-lite）；每个只在「失锁/靠近锚点/眼将至」时显示 1 行 HUD；手册 3 行；首次上下文提示 | 砍 M4-lite → M5 → M2 随机化 |
| R2 | 绳约束在 120 Hz 街机物理里抖动/穿模 | 低–中 | 高 | `tether.mjs` 随机断言失败或 200 轨迹穿模 | `T_MAX` 离合 + 硬长度 [4,40] + 120 Hz + 复用圆盘碰撞环；复算 k∈[4000,16000] 稳定 | 降级为「离散绞盘进度 + 位置插值」版本（1 人日，无弹簧） |
| R3 | 风眼破坏 1.4 已调好的风暴/HUD/`timeToClear` | 中 | 高 | `field.mjs` / 沙暴截图对比 / `timeToClear` diff >0.5 s | 眼是 `coverage` 乘法洞不是第 7 相态；`HOLD/LEAD_SPEED/timeToClear` 零改动；旧 `weatherLabel` 分支逐字符保留 | 只在脚本化风暴（`arm`）启用眼；随机带眼推迟 2.0 |
| R4 | 拖曳与现有救援系统（`rescue` 1710-2088）打架 | 中 | 中 | 拖曳中被 `rescueWatch` 接管 / 二次弹射 | `tether.mode!=='idle'` 时 `rescueWatch` 跳过（或在 `startRescue` 前先脱钩）；收缆自救本身就是救援替代 | 拖曳时禁用自动救援；手动 `M` 仍可用 |
| R5 | 存档兼容：`rsb.mail` 6 封 canon 信（`&63`）、`rsb.sol.v2` 结构 | 中 | 高 | `extras.mjs` 旧存档读信失败 | 新状态一律独立 key（`rsb.radio.v1`/`rsb.riders.v1`/`rsb.eye.v1`/`rsb.tether.v1`/`rsb.strand.v1`），**`rsb.mail` 与 `letters.js:22` 的 `&63` 完全不动**；`rsb.sol.v2` 不改 | 若必须复用 `rsb.mail` 高位 bit：扩 `&511` 并做旧档 0–63 兼容测试（不推荐） |
| R6 | 文案/本地化成本超支 | 高 | 中 | 文案人日 > 4（切片）或 > 12（1.0） | 5 人 × 7 固定 trigger；双语同写；`i18n.js` 现有 `t()` 回退 | M4 台词减半；M5 文案 16→8；砍夜班乘客单 |
| R7 | 性能回归（第二张墙/缆绳/拖物/粒子） | 中 | 中 | `cdp-frame-cost` > +3%（沙暴）/ +1.2%（起点） | 复用同一 ShaderMaterial、1 `Line`、1 圆盘体；不新增 GLB；`QUALITIES` 不动 | 砍第二张墙 → 砍缆绳细分 → 眼仅用雾 |
| R8 | 1.0 被误宣传为联机（1.4 明确无联机服务，`docs/Afterglow-release.md:36`） | 低 | 高 | 商店文案/README 出现 online/共享城市 | 1.0 只做离线回声；快照码也放 2.0；`strand.js` 静态检查无 `fetch/XHR/WebSocket/sendBeacon` | 砍 M5（最先） |
| R9 | 四支柱负责人数值/接口与本表不一致 | 中 | 中 | 方向 2/4/10 定稿与 `VEHICLE_MASS/trust/EYE_*` 冲突 | 默认值集中在 3 个常量导出（`TETHER.MASS_R`、`riderTrustByDistrict()`、`EYE_*`）；表格是按公式自动算的，重算即可 | 以对方数值重算 §9.2.4 / §9.3.4 表（模板不变） |
| R10 | 新键不可发现 | 中 | 中 | 盲测没人按 `X` | `nav.blind` 的 toast（`main.js:1474` 文案）改为「按 X 测向」；锚点 18 m 内自动显示 `[Q]` 提示；手册 3 行 | `X` 并入 `E` 的上下文模式（blind 时 E=测向，3 人日） |
| R11 | 经济膨胀（credits/风眼晶核/乘客费） | 中 | 中 | 每小时 credits 增速 > 1.4 的 2 倍 | 每日上限：风眼晶核 1/Sol、滞留货舱 1/Sol、信标 3/日；晶核不进 credits；乘客费 = 0.6–1.25×fee 有上限 | 下调奖励常量表 |
| R12 | 「3A 观感」不足：机制偏系统，缺镜头/演出/配音 | 中 | 高 | 预告片新记忆点 <2 个 | M1 拖拽、M2 风眼各 1 个 5–8 s 镜头；用现有 chase 相机做收缆拉近；与方向 11/12 联合排期 | **反方结论：只靠本方向 5 个机制不可能达成 3A**；必须叠加方向 5 内容体量 + 方向 7 地图 + 方向 12 美术 + 方向 11 音频 |

**反方总陈述（给主协调者）**：玩法创新只能把 1.4 的「可玩时长/记忆点」放大，不能替代内容体量、美术、音频、世界扩张与叙事。本方向的价值在于用 **69 人日（含缓冲 84 人日，≈2 人 × 8.5 周）** 换来 5 个与四支柱互相咬合的动词和 5 条涌现配方——尤其切片里 **11 人日的 3 个动词 + 20 秒风眼镜头** 是单位成本最低的「3A 感」投资。若必须砍，按 §9.9.4 决策树执行，**不要砍到 M3-lite 以下**。

---

## 9.12 合并清单（主协调者可直接使用）

| 本文档章节 | 合并目标 | 动作 |
|---|---|---|
| §9.0–§9.8 | `docs/GDD` 第 9 章「玩法创新深挖与新机制」 | 整段粘贴；表格保留；行号引用保留（可随合并更新） |
| §9.9.1–§9.9.2 | 15 分钟垂直切片计划（方向 14 的 beat sheet） | 把「分钟窗」并入其时间轴；若场景不同按比例平移；只取 M3-lite + M1-lite + M2-lite，M4-lite 标可选 |
| §9.9.3 | 实施 backlog（方向 15） | 转成任务条目：每条带 S/M/L + DoD（= §9.10 对应断言）+ 依赖（文件映射 §9.2.5/9.3.5/9.4.5/9.5.4/9.6.4） |
| §9.9.4 | backlog 的「砍单/回落」规则 | 与方向 16 的 P0/P1/P2 砍需求清单合并；以「剩余人日 R」与 4 条外部触发阈值为准 |
| §9.10 | `docs/VERIFICATION.md` | 增加「§9 新机制测试」小节：5 个 `tools/sol/*.mjs`、`__RSB` 访问器、验收矩阵 |
| §9.11 | 风险登记册（方向 16） | 12 条并入；R8/R12 为其高优项 |
| §9.8.6 | 各方向接口页 | 发给 m2/m4/m6/m7/m8/m11/m12/m13/m16 的接口契约，逐条确认 |
| 附录 A（本目录 `ref/`） | `docs/VERIFICATION.md` 或随报告 | 复算脚本与 `RESULTS.md`；任何人可 `python3 verify.py` 重现 |
| `slice-tasks.csv`（本目录） | backlog（方向 15） | 23 条任务：id/机制/范围/里程碑/人日/S-M-L/依赖/文件/DoD 测试；Slice 15（含 M4 可选 4）、Launch 54、1.0=69、2.0=28 |

---

## 附录 A：数值验证可复现记录

命令：`cd .ultramath/smy1hm2bk/m9/ref && python3 verify.py`（Python3 + numpy；种子 20261007）。完整输出见 `ref/RESULTS.txt` / `ref/RESULTS.md`。

| 复算项 | 关键输出 |
|---|---|
| M1 稳态/拖速 | RD-06 空车 18.05 m/s；拖 220/420/700 → 12.98 / 10.28 / 7.89 m/s；T-8 空车 21.43；拖 420 → 14.69 m/s |
| M1 绞盘自拉 30→6 m | RD-06 5.44 s / 峰值 4.58 kN；T-8 5.44 s / 6.26 kN；700 kg 5.45 s / 8.63 kN；2.5 m/s 收缆 9.71 s；6.0 m/s 4.11 s |
| M2 风眼几何 | `eyeS(peak 起点)=−156`；进岛 −4.00 s、过心 +7.43 s、离岛 +18.86 s（peak 26 s）；驻留 8.00 / 7.47 / 5.60 / 0 s（c=0/30/60/≥84）；岛面覆盖 42.0%；眼内 local=0、眼外 0.75 |
| M3 测向 Monte Carlo（20k） | 2×90° 中位 3.41 m / p95 7.00；2×30° 5.76 / 16.65（86.3% <12 m）；3×60° 2.77 / 5.75（100%）；dust0.6 4.76 / 9.86（98.8%）；dust1.0 6.10 / 12.72（93.1%） |
| M3 GDOP 门 | 90° cond 1.0/r 4.07 通过；30° 13.9/8.15 通过；10° 130.6/23.45 拒绝；同点 ∞ 拒绝；无噪声交会误差 1.8e-14 m |

## 附录 B：新代码/新常量速查（供主程建里程碑）

| 新文件 | 导出/职责 | 依赖的既有模块 |
|---|---|---|
| `src/vehicle/tether.js` | `TETHER` 常量、`createTether/hook/release/stepTether/tension/save/load` | `physics.js`（MASS/impact/surfaceAt） |
| `src/world/tetherPlan.js` | `ANCHORS`（13 个，复用 SITES/PODS/LANDMARKS + 2 吊点）、`PODS`（3 档质量） | `frontierPlan.js` |
| `src/systems/df.js` | `DF` 常量、`createDF/measure/solve/gate/save/load` | `contracts.js` 同款 mulberry32 |
| `src/systems/rider.js` | `RIDER` 常量、`createRider/stepRider/settle/payout/riderTrustByDistrict/save/load` | `story/riders.js`、`physics.js` 字段 |
| `src/story/riders.js` | `RIDERS`（5 名乘客 × 7 句双语） | `ZONES`/`SITES` 坐标 |
| `src/systems/strand.js` | `STRAND` 常量、`dayKey/seedDay/planStranded/placeBeacon/encodeSnapshot/decodeSnapshot/mergeSnapshot` | `frontierPlan.js`、`config.js` |
| `src/world/storm.js`（改） | `EYE_R/EYE_TRAIL/EYE_WALL/EYE_GUST/EYE_DRAIN/EYE_CORE_*`、`eyeMask/eyewall/windAt/eyeState`、`outlook.eyeIn` | 原 `StormField` 全部 |
| `src/main.js`（改） | `updateTether/updateDF/updateRiders`、`KeyQ/KeyX/KeyB`、`__RSB.*` | `update()` 主循环、`storeRun/restoreRun` |
| `tools/sol/{tether,df,storm_eye,rider,strand}.mjs` | 5 个纯 Node 测试 | `tools/sol/orders.mjs` 风格 |
