# City Pulse 城市生命维持模拟 · GDD 章节 + 切片实施规格

> 方向 d4 ／ 成员 m2 ／ RED STARBASE · 余晖行动（1.4.0 → 3A 路线）
> 对应四支柱之 Pillar 1「City Pulse」。本文件是可施工规格：数字、公式、数据表、schema、ASCII 线框、文件:行号映射、S/M/L 人日、验收断言与反方。
> **仓库 src/public/docs/tools 全程只读，未改动任何仓库文件。** 本目录附可复现参考实现 `citypulse_ref.py` 与实测输出 `citypulse_ref_output.txt`（`python3 citypulse_ref.py`）。

---

## 0. 结论摘要（给主程 / 主设的一页）

**一句话**：把 1.4 已经在跑的「六区并网 + 车电池 + 每阵列积尘账本 + 移动风暴场」升级成 **5 个量表（电/水/氧/热/信任）· 7 城区状态机 · 12 条故障链 · 每 Sol 一次班次结算**（`dayLength`：切片默认 300 s／战役 1200 s，§3.13）的城市生命维持模拟。玩家不是在看仪表盘，而是在**开车去拧每一个阀门**。

**1.4 已有真系统（不推倒，只接线）**：
- `src/main.js:995-1138` `updateGrid()`：六区光台 `online/power`、`grid.battery`、并网 3.4 s、精准并网、电量耗尽拖回；
- `src/main.js:1160-1177` `FILM` + `1355-1418` `updateStormPlay()`：每座阵列的积尘 `r.film`、`F` 吹扫、出力惩罚 `YIELD 0.85`；
- `src/world/storm.js` `StormField`：移动相位的风暴（watch/front/peak/clearing/aftermath）、`outlook()` 预报、`timeToClear()`、`local()` 局部尘量；
- `src/world/environment.js:28-29, 102-108`：`dayLength = 300 s`、`dayF/nightF/duskF` 的显式公式；
- `src/main.js:524-568` `storeRun()/restoreRun()`：存档 `rsb.sol.v2`（version 2）。

**3A 新增（本规格）**：`src/citypulse.js`（新，约 350 LOC，纯逻辑无 THREE/DOM）、`CityPulse.view()`（= m10 的 `PulseView`，喂 `#pulse` 心电/展开/全屏页）、`pulse` 存档字段、`rsb.pulse.log.v1` 班次日志。**不改任何 1.4 已验证行为**：车电池、并网、积尘、风暴、合同/货运/夜班/救援全部原样保留，City Pulse 只**读**这些既有量并给出后果。

**五个数字（全部由参考实现跑出，见 §4）**：
| 量 | 满值 | 稳态净流 | 危机到阈值 | 关键线 |
|---|---|---|---|---|
| 电（蓄电 `bank`） | 420 pu·s | clean 全日 +57.3 pu·s（+13.7%） | 夜间 0% → L2 限电 34.4% | **黄昏蓄电 ≥ 66% 今夜无限电**（<66% 起限电；64% 即 L2） |
| 水 `water` | 100 | 约 +0.02–0.03/s（产 0.24 vs 耗 ≈0.21，氧封顶后电解间歇；实测 80→100 用 3 Sol） | 工业断电 −0.17~−0.19/s：80→26 用 300 s，100→25 ≈ 400 s | <25 危急（信任 −0.02/s） |
| 氧 `oxy` | 100 | ±0.02/s | 泄漏未修 −0.08/s（电解仍在跑）：100→25 用 937 s；电解同时停 −0.16/s：469 s | <15 危急（信任 −0.04/s） |
| 热 `heat` | 100 | 白天 +0.02/s，夜 ±0.00 | 夜间+风暴 −0.082/s | <25 危急（信任 −0.03/s） |
| 信任 `trust` | 100（初 50） | 健康时 +0.005/s 至 60 封顶 | 多量表危急合计最高 −0.135/s | ≥60 解锁广播「同心」，<40 离心结局 |

**核心回路（四句话）**：
1. **白昼**：太阳给 6 座阵列充电（`g_i = 0.357 + 0.643·sun_i`，`sun_i` 就是 1.4 的 `main.js:1018-1024`）。蓄电到 100%；**黄昏必须 ≥66%**。
2. **风暴**：`StormField` 过境 → 每阵列 `film` 涨到约 0.65（1.4 实测口径）→ 次日出力 −0.55×0.65 → 白昼充不满 → 黄昏 <66% → 夜里按比例限电（merit order）。
3. **限电**：先切「可停负荷」（广场装饰 20%、工业 55%、通讯 30%、科研 20%、整备 20%）→ 再切工业剩余 → 最后才动维生。工业 `pf` 掉 → 冰矿提炼厂出水掉 → **水**开始 −0.19/s 往下走；水 <20 电解停 → **氧**跟着掉；维生降档 → **热**掉；三者任一危急 → **信任**掉。
4. **玩家动词（全部是 1.4 已有的键）**：开车去**洗阵列**（`F`，0.30/s，约 2.2 s 一个）→ 白天多充 ≈9.8% 蓄电/阵列；跑**送水合同**（`deliveries.js:6` 给温室的第一场雨）+25 水；**修泄漏**（`E`×3）；**停在通电光台反向供电**（新，V2G，1.20 pu，耗车电 0.02/s，满车电 ≈ 42.5 s ≈ +51 pu·s）；**选择限电优先级**（P1，全屏页 `Q`）。每 Sol 一次**班次结算**（评分 0–100 + 预报，§3.11）。

**范围边界（明确不做）**：不做 NPC 寻路/人流模拟；不做人口经济；不做逐格流体；不做 5 个以上量表；不做「不管就立刻输」的硬失败（只做可逆的降档与结局差异）；不做新 3D 资产（切片内 0 新模型，复用 rig 材质 `props.js:3032` / `main.js:1106-1129`）。

---

## 1. 设计目标、玩家幻想与五条法则

### 1.1 玩家幻想（逐条，可测）
1. **「基地是一个会坏、会变、需要我维持的机器，而我是它唯一还能动的器官。」** 读表不是目的；每一次读表都要能回答"下一站开去哪"。
2. **「我救的不是数字，是具体的人。」** 每个量表有明确的所有者城区（见 §2.2）；限电切到生活舱 = 有人冻着，通讯阵列掉电 = 电台哑了，这些都要通过现有 `audio.radio()` 与 `UI.toast()` 说出来。
3. **「风暴不是背景，是账单。」** 1.4 的 `film` 只是充电慢；City Pulse 把它接到全城过夜——一场风暴的账单在**下一个夜晚**到期，玩家在白天还它。
4. **「每一班都有新情况，但没有一句是无中生有。」** 21 个 Sol 的变数由 7 城区的物理状态 × 风暴相位 × 既有合同池生成（80% 系统化），手写只写"班次卡 + 12 张事件卡 + 21 句电台"。

### 1.2 五条设计法则（每条附可测约束）
| # | 法则 | 可测约束（验收） |
|---|---|---|
| L1 | **一量表一地点一动词** | 5 量表都能指向 ≥1 个世界坐标与该坐标上的按键；不存在只靠读表就能改善的量表 |
| L2 | **一个主量表 + 三个慢变量 + 一个元变量** | 玩家在引导后 60 s 内能说出"现在最该做的一件事"（盲测 Q1 ≥70% 答对）；HUD 同屏最多 1 条警告 |
| L3 | **可逆、不突死** | 任一量表从 100 掉到 25 至少 300 s（见 §4 表），任意降档有回程；无 reload 需求 |
| L4 | **每个降档都有画面 + 声音 + 一句人话** | 8 个状态迁移（每城区 5 态）各有 ≥1 视觉读法（材质/灯光，复用 1.4 emitter）与 ≥1 音效/电台 |
| L5 | **系统化内容 ≥80%** | 21 Sol 中手写文本 ≤ 60 条（班次卡 21 + 事件卡 12 + 电台 21 + 预报 4 + 引导 2）；其余状态播报由表驱动 |

### 1.3 3A 承诺 vs 1.4（诚实差距）
- 1.4 的"城市"是 7 个静态街区的 diorama；City Pulse 让它**有状态、有记忆（`rsb.pulse.log.v1` 21 条班次历史）、会报复也会恢复**。
- 3A 的观感承诺不靠加面数：复用 1.4 已验证的六座光台材质（`main.js:1106-1129` 的 `clear = 1 − f·0.62` / 10 级调光）、`#film-row`（`ui.js:136-145`）与 `#topbar` 天气行；HUD 新增由 m10 的 `#pulse` 心电（0.33% 常驻）承担，本规格只供数（§5）。
- 不承诺：市民个体 AI、建筑内部可进、动态交通流（世界地图 m12 / 美术 m14 / 技术 m13 的领地）。

---

## 2. 五量表定义（单一数据表）

### 2.1 量表卡
| 量表 | 存档键 | 单位 / 范围 | 初值（新游戏） | 玩家动词（按键/地点） | 失败形态（不硬失败） | 显示形态 |
|---|---|---|---|---|---|---|
| **电** 蓄电 `bank` | `pulse.bank` | pu·s（1 pu=100 kW），0–420 | 210（50%） | 并网 `E`（已有）；洗阵列 `F`（已有）；**反向供电 `E` 长按 1.2 s 于通电光台（新）**；限电优先级 `Q`（新） | 限电 L1→L2→L3（按比例 merit order）→ 依赖它的水/氧/热跟着掉 | 主条 + 趋势 + 距黄昏安全线预测 |
| **水** `water` | `pulse.water` | W 单位，0–100 | 80 | 冰矿提炼厂自动产（工业通电 `pf_ind`）；**送水合同**（`deliveries.js:6`）+25；大气集水器（生活舱 `pf`） | <25 危急；=0 断水：电解停、信任 −0.05/s | 条 + 产/耗分解（±/s） |
| **氧** `oxy` | `pulse.oxy` | O 单位，0–100 | 95 | 电解槽（生活舱 `pf ≥ .5` 且水 >20）；修泄漏 `E`×3（`LEAK_POS` 86,44） | <15 危急：信任 −0.04/s；=0 停摆 | 条 + 产/耗分解 |
| **热** `heat` | `pulse.heat` | 热裕度，0–100 | 80 | 生活舱通电（加热器）；工业废热（`pf_ind`）；日照；**加热器故障抢修（新事件，停稳长按 E 1.8 s）** | <25 危急：信任 −0.03/s；=0 失温停摆 | 条 + 产/耗分解 |
| **信任** `trust` | `pulse.trust` | 0–100，城市 = 7 城区加权均值 | 50（各区 50） | 合同/货运/夜班/救援/修泄漏/首次并网（+）；危急量表与 L2 限电（−） | 不归零；<40 进「离心」结局分支与电台静默，≥60 解锁广播与「同心」分支 | 数字 + 小条 + 分区雷达 |

### 2.2 城区职责与权重（来自 `src/config.js:54-71` 的 7 个 `teleport:true` 城区）
| 城区 key | 坐标 (x,z)，半径 | 主责量表 | 副产 / 副作用 | 信任权重 wᵢ | 1.4 现成视觉锚点 |
|---|---|---|---|---|---|
| `hub` 中央广场 | (0,0) r22 | 信任、电台 | **主电源 1.10 pu 恒供** | 0.15 | `districts.js` hab D / arcade ↗ / atrium ◎；`teleports[0]` |
| `launch` 星舰发射台 | (−60,−60) r26 | 发射门禁（热/氧/信任） | **备用电堆 0.20 pu 恒供**；泄漏点在 (86,44) 归它 | 0.15 | `actions` 发射台 / `launchWindowHold()` `main.js:1501` |
| `habitat` 生活舱区 | (−60,60) r22 | **氧、热** | 大气集水 +0.04/s；电解 +0.08/s（同时耗水 0.08/s） | 0.25 | `gridRigs` 对应 tap；`hab D` 门面 |
| `industry` 工厂储罐区 | (60,60) r22 | **水** | 冰矿提炼 +0.20/s×pf；废热 +0.05/s×pf | 0.15 | `ice B` 门面 / `FRONTAGES` |
| `comms` 通讯阵列 | (60,−60) r20 | 信任、**预报精度** | `pf<0.5` → 预报 ±30 s 不确定度、方位丢失 | 0.10 | 通讯塔 / `outposts.N` |
| `science` 晶体科研区 | (0,60) r20 | 升级 / 样本（1.4 原样） | 垂直农场耗水 0.05/s | 0.10 | `farm C` 门面 |
| `motor` 车辆整备场 | (0,−60) r20 | 车辆充电（1.4 原样） | — | 0.10 | `cargo A` 门面 |

> 未并网的城区 `online=false`：**负荷为 0、产出为 0、状态 `DARK`**——这与 1.4「六区黑着」的设定一致，并带来策略后果：**不要在夜里给生活舱并网**（夜需求 1.20 pu vs 夜发电 0.36 pu，净 −0.84）。

---

## 3. 数学模型（公式 · 常量 · 时间步 · 状态机）

### 3.1 时间步与调度（确定性、4 Hz、无随机）
- **固定步长** `H = CP.H = 0.25 s`（4 Hz）。主循环 `tick()` 的 `dt = min(0.05, wall)`（`main.js:2701`），故每帧最多 1 步、最坏 4 步。
- **累加器**：`pulse.acc += dt; while (pulse.acc >= 0.25 && n++ < 4) { stepPulse(pulse, ctx); pulse.acc -= 0.25; }`。
- **调用点**：`src/main.js` `update()` 内、与 `updateGrid(dt, st)`（`main.js:2410`）同一帧，放在其后：`stepCityPulse(dt, st)`。
- **冻结条件**（不推进、不扣时间）：`paused`/`teleOpen`（`tick()` 已在 `main.js:2694` 提前返回）；`launchDeckOn`（`update()` 在 2097 提前返回）；`race.active`（计时赛/货运，`beginTrial` 的沙盒，不惩罚）；`cinematic`/拍照模式（`photo.on`）。`simHold()` 审计冻结同样生效（`main.js:2721`）。
- **Sol 对齐（两层）**：① 1.4 `dayLength = 300`（`environment.js:29`）与 `contracts.js` 的 `SOL = 300`（合同轮换，`main.js:2108`）原样保留；② m8 已验收 canon：3A 主线为前传周 **Sol 387–407**，战役内 `environment.dayLength` 300 → **1200 s**，`contracts.js SOL=300` 不变（每叙事 Sol 轮换 4 次合同）。City Pulse 的 `pulse.sol = Math.floor(campaignTime / dayLength)` 表示**叙事 Sol**；周期归一化与验证见 **§3.13**。班次结算发生在换叙事 Sol 的那一帧。
- **决定论**：`stepPulse` 内无 `Math.random()`、无 `Date`、无 DOM 读取；全部输入来自 `ctx`，可在无头脚本中以 `1/4 s` 步进复现（见 §9 `tools/sol/pulse.mjs`）。
- **性能**：每步约 60 次浮点运算 + 7 次对象查表；4 Hz → 每帧 <0.01 ms。**0 次分配**：`stepPulse` 写回预分配对象；`CityPulse.view()` 只在 HUD 4 Hz 刷新时调用（`main.js:2669-2687` 同一节拍）。

### 3.2 电（Power）——生成、需求、蓄电、限电
**A. 发电（pu）**——`sun_i` 与 1.4 的 `main.js:1018-1024` **逐字一致**：
```
sun_i(t) = max(0, dayF) · (1 − 0.80 · max(stormF, sunShade)) · (1 − 0.85 · film_i)      // main.js:1018-1024
g_i(t)   = 0.357 + 0.643 · sun_i(t)          // = (0.05 + 0.09·sun_i)/0.14，1.4 charge rate 的归一发
G(t)     = 1.10 + 0.20 + Σ_{i∈online, i≠hub} g_i(t)     // 1.10 hub 市电 + 0.20 备用电堆
```
- `hubGen 1.10` 来自 1.4 的 `rate=0.155`（hub）÷ `0.14`（满日照）= 1.107；`rtgBase 0.20` 是为「clean Sol 净 +13.7%」加回的备用电源项（调参见 §4.4）。
- `film_i` 就是 `base.gridRigs[i].film`（`props.js:3032`、`main.js:1373`）；`sunShade`/`stormF`/`dayF` 来自 `env.state`（`environment.js:83-87`）。

**B. 需求（pu）**——按 `nightF` 在昼/夜两档间线性插值，未并网 = 0：
```
D_i(t) = [online_i] · ( day_i + (night_i − day_i) · nightF ) · [× launchArmed 项见下]
D(t)   = Σ_i D_i(t)
```
| 城区 | day (pu) | night (pu) | s1 可停负荷 | s2 工业负荷 | s3 维生降档 | 说明 |
|---|---:|---:|---:|---:|---:|---|
| hub | 0.45 | 0.70 | 0.20 | 0.80 | 0 | 装饰/照明先切 |
| launch | 0.40 | 0.40 | 0 | 0 | 1.00 | 发射门禁时另加 0.40（仅 `mAct()==='watch'` 且 `launchArmed`；切片 P1） |
| habitat | 0.95 | **1.20** | 0 | 0 | 0.40 | 只允许在 L3 降 40% |
| industry | 1.20 | 1.20 | **0.55** | 0.45 | 0 | 冰矿泵+提炼，第一块可停 |
| comms | 0.60 | 0.60 | 0.30 | 0.70 | 0 | 预报降级 |
| science | 0.85 | 0.85 | 0.20 | 0.80 | 0 | 农场同步停 |
| motor | 0.30 | 0.30 | 0.20 | 0.80 | 0 | 整备 |
| **合计（全并网）** | **4.75** | **5.25** | 1.16 / 1.21 | 2.24 / 2.44 | 0.78 / 0.88 | **s1/s2/s3 是各块的增量容量（占 D 的比例）**；每区三块之和 = 最大可切比例（除 habitat 0.40 外均为 1.00）。块容量合计 4.18 / 4.53 pu > 任何现实缺口 |

**C. 蓄电与反向供电（V2G）**：
```
V2G = (pulse.v2g && roverBattery > 0.15 && bank < 0.05·BANK_CAP) ? 1.20 : 0     // 玩家在通电光台主动开启
avail = G + V2G
若 avail ≤ D： discharge = min(D − avail, 2.2, bank/H)；bank ← max(0, bank − discharge·H)；shortfall = D − avail − discharge
否则：        charge = min(avail − D, 3.0)；bank ← min(BANK_CAP, bank + charge·H)；shortfall = 0
```
- `BANK_CAP = 420 pu·s`；充/放上限 3.0 / 2.2 pu（≈ 300/220 kW 逆变器）。
- V2G 期间：`roverBattery ← max(0, roverBattery − 0.02·H)`（`grid.battery`，`main.js:111`）——满车电到 0.15 可撑 **42.5 s**，注入 **+51 pu·s**（≈12% 蓄电）。开启方式：停稳在通电光台（`padHere?.online` 且 `speed<1.4`）长按 `E` 1.2 s 切换；离开光台或车电 ≤0.15 自动断开。

**D. 按比例 merit-order 限电（连续、无跳变）**：
```
rem ← shortfall;  shedLevel ← 0
for k in 1..3:
    cap_k = Σ_i D_i · shedR_{i,k}
    take  = min(rem, cap_k);  f_k = take / cap_k;  if f_k > 0: shedLevel = k
    cut_i += D_i · shedR_{i,k} · f_k;  rem ← rem − take
pf_i = online_i ? clamp(1 − cut_i / D_i, 0, 1) : 0   // 0..1，供电因子（clamp 兜底）
shedFrac = Σ cut_i / D            // HUD 显示 "限电 34.4%"
```
- 三个块依次填满：`s1 可停负荷 → s2 工业剩余 → s3 维生降档`。同块内**按容量比例**分摊 → 越缺越狠、恢复时连续回血，不存在「整块跳闸」的突变。
- 只要 `Σ cap ≥ shortfall`（正常情况恒真），**`P`（供电率）保持 100%**；真正的代价体现在 `pf_i` 与 `shedFrac`。**电的档位（NOMINAL/STRAINED/CRITICAL/FAILED）直接由 `shedLevel` 定义**（0/1/2/3），不按蓄电库存分档——白昼库存低是正常的（见 §3.8）。
- 1.4 既有保护不变：车电池（`grid.battery`）≤0 → `grid.dead` → 3 s 拖回中央广场（`main.js:1028-1046`）；并网 `LINK_RADIUS 11 / LINK_TIME 3.4 / LINK_DRAIN 0.012 / LINK_MIN 0.08`（`main.js:112`）原样。

### 3.3 水（Water）
```
prodW  = 0.20 · pf_industry + 0.04 · pf_habitat
sinkW  = 0.10 (居民，恒)  + 0.05 · [science online]  + 0.08 · [electrolysis_on]
electrolysis_on = (habitat online) ∧ (pf_habitat ≥ 0.5) ∧ (water > 20) ∧ (oxy < 98)
water ← clamp(water + (prodW − sinkW)·H, 0, 100)
```
- 稳态：0.24 产 vs 0.23 耗 → 名义 **+0.01/s**；氧封顶 98 后电解以约 75% 占空比稳压（见 §3.4），水平均耗 ≈0.21/s → 实际 **+0.02–0.03/s**（§4.1 A 实测 80→100 用 3 Sol）。工业断电：产 0.04、耗 ≈0.21 → **−0.17~−0.19/s**（§4.1 D 实测 80→26 / 300 s；100→25 ≈ 400 s；W<20 后电解自动停，耗降到 0.15、净 −0.11/s）。
- 合同/交付注入（直接赋值，不受 §3.1 H 步进）：`给温室的第一场雨` 完成 **+25**；新 3A 合同「冰芯补给」+15；`dispatch` 夜班每完成一单 B（冰矿提炼厂）+0.5（上限 +5/班，P1）。
- 水 <25 进 CRITICAL 带；=0 时 `electrolysis_on = false`（氧进入纯消耗）。

### 3.4 氧（Oxygen）
```
prodO = electrolysis_on ? 0.08 : 0            // 1 水单位 → 1 氧单位（抽象化）
sinkO = 0.06 (居民) + (leak ? 0.10 : 0)       // leak = !leakFixed，1.4 的三道阀门任务 main.js:2219-2232
oxy ← clamp(oxy + (prodO − sinkO)·H, 0, 100)
```
- 名义 +0.02/s 到 98 封顶；到 98 后电解按约 75% 占空比在 98 附近通断（+0.02 / −0.06），等效把氧稳在 98、水平均耗 ≈0.21/s。电解完全停时 −0.06/s（100→25 用 1250 s ≈ 4.2 Sol）；泄漏未修时净 −0.08/s（产 +0.08 − 耗 0.16，100→25 用 937 s ≈ 3.1 Sol；若电解同时停则 −0.16/s、469 s）——**所以 1.4 的「修 3 道阀门」在 3A 里有了直接的量表面孔**。
- 泄漏修复（现有 `stats.fixes>=3` → `leakFixed=true`）时给 `trust += 8`（一次性，`pulse.flags.leakRewarded`）。

### 3.5 热（Heat）
```
gainH = 0.15 · (1 + 0.45·nightF) · max(pf_habitat, 0.35)      // 0.35 = 应急保温（市电底热）
      + 0.05 · pf_industry + 0.02 · dayF
lossH = 0.20 · (1 + 0.35·nightF + 0.40·stormF) · (grace ? 0.5 : 1)
heat ← clamp(heat + (gainH − lossH)·H, 0, 100)
```
- 稳态：白天 +0.02/s；夜晚 −0.00；夜+风暴 −0.08/s；生活舱 pf 掉到 0.6 → 加热 0.13 → 净 −0.09/s。加热器故障（EV-05）：`gainH` 的加热器项 ×0.3，持续 180 s → 夜间 ≈ −0.15/s。
- `max(pf_habitat, 0.35)` 是为了让「还没并网生活舱」的新手不会被冻死（见 §4 场景 E：Sol 0 只并网 hub，热 80→66.8 而不是归零；再加 §3.7 grace Sol0 ×0.5）。

### 3.6 信任（Trust）
```
δ_penalty = −0.020·[water<25] − 0.030·[water≤0] − 0.040·[oxy<15] − 0.030·[heat<25] − 0.015·[shedLevel ≥ 2]
δ_calm    = +0.005 · [water≥50 ∧ oxy≥30 ∧ heat≥50 ∧ shedLevel=0 ∧ trust<60]   // 安定回归，60 封顶
δ_trust   = (grace ? 0 : 1) · (δ_penalty + δ_calm)
trust.city ← clamp(trust.city + δ_trust·H, 0, 100);   trust.zones[k] 同增量（+ 本区局部事件）
```
- **一次性事件**（直接加到 city 与对应 zone，不乘 H）：
  | 事件 | city | 对应城区 zone |
  |---|---:|---:|
  | 首次并网某区（`updateGrid` 里 `tgt.online=true` 处） | +5 | 该区 +10 |
  | 合同完成（`stepContract` → complete） | +4 + reward/200 | 目标区 +8 |
  | 货运送达（`packageStep` 成功；`stormRelay` ×2） | +6 | 目的区 +6 |
  | 夜班每单达标（`advanceShift` → `earned`） | +0.5（≤+10/班） | 目的区 +1 |
  | 救援一段（`stepPatrol` 修复完成）/ 全程 | +3 / +8 | — |
  | 修复泄漏 | +8 | launch +6 |
  | 洗清一个阵列（film 从 ≥0.5 到 <0.1） | 0 | 该区 +3 |
  | 完成「给温室的第一场雨」 | +5 | habitat +8 |
  | 班次结算 score <40 | −10 | — |
  | 班次结算 score ≥80 | +5 | 全区 +3 |
  | 合同超时/放弃（新，P1） | −2 | — |
- `trust.city` 显示 = `Σ wᵢ·trust.zones[i]`（w 表见 §2.2）；一次性事件同时写 city 与 zone，保证一致。
- **信任的后果**（P1，接叙事 m8）：≥60「同心」：电台解锁下一集、限电时居民自愿再让 15% 需求（`D × 0.85` when shedLevel≥1，公式 `shedDiscount = trust≥60 ? 0.15 : 0`）；<40「离心」：合同奖励 −25%、电台静默、结局走「沉默的余晖」；70 以上触发「全员登舰」结局条件。
- **Sol 0 呼吸期（`grace`）**：`campaignTime < dayLength`（新游戏第一个 Sol）→ 信任不变化、热损失 ×0.5。目的：新手第一分钟不被扣分。切片若从 Sol≥1 开始则无 grace。

### 3.7 常量总表（`CITY_PULSE`，单一来源 `src/citypulse.js`）
| 常量 | 值 | 来源 / 备注 |
|---|---|---|
| `H` | 0.25 s | 新；4 Hz 固定步 |
| `dayLength` / `SLICE_SOL` | 300 s（1.4 与切片默认）；战役 1200 s（m8 canon） | `environment.js:29`；合同 `contracts.js:10` 的 `SOL=300` 不变 |
| `k = 300/dayLength` | 1.0（切片）/ 0.25（战役） | §3.13 周期归一化；全部 /s 速率 ×k，`BANK_CAP` ×1/k |
| `HUB_GEN` | 1.10 pu | 1.4 hub 充电率 0.155 ÷ 0.14（`main.js:1024`） |
| `RTG_BASE` | 0.20 pu | 新增调参项（备用电堆）；见 §4.4 弹性 |
| `RIG_RATED` / `RIG_FLOOR` | 1.00 / 0.357 pu | 0.05 ÷ 0.14 = 0.357；(`0.05+0.09·sun`)/0.14 |
| `FILM_YIELD` | 0.85 | `main.js:1175` `FILM.YIELD` |
| `STORM_SHADE` | 0.80 | `main.js:1018` 的 `0.8` |
| `BANK_CAP` / `CHARGE_MAX` / `DISCHARGE_MAX` | 420 pu·s / 3.0 / 2.2 pu | 新；见 §4 稳态验证 |
| `V2G_PU` / `V2G_DRAIN` / `V2G_MIN` | 1.20 pu / 0.02 /s / 0.15 | 新；满车电 42.5 s → +51 pu·s |
| 需求表 | 见 §3.2 B | 新；合计 4.75 / 5.25 pu |
| `WATER_*` | 见 §3.3 | 0.20 / 0.04 / 0.10 / 0.05 / 0.08 |
| `OXY_*` | 见 §3.4 | 0.06 / 0.10 / 0.08 |
| `HEAT_*` | 见 §3.5 | 0.15 / 0.45 / 0.05 / 0.02 / 0.20 / 0.35 / 0.40 |
| `TRUST_*` | 见 §3.6 | 初 50；权重表；一次性事件表 |
| 阈值 | 见 §3.8 | 水 50/25、氧 30/15、热 50/25、信任 60/40 |
| `GRACE_SOL` | 1（Sol 0 = campaignTime < dayLength） | 新 |

### 3.8 档位与迟滞（band，4 点回差）
水/氧/热/信任用三档 + 4 点回差，避免临界抖动：
```
band(v, prev, lo=25, hi=50, h=4):
  prev=0 (NOMINAL)  : v<lo → 2 ; v<hi → 1 ; 否则 0
  prev=1 (STRAINED) : v<lo → 2 ; v≥hi+h → 0 ; 否则 1
  prev=2 (CRITICAL) : v≥hi+h → 0 ; v≥lo+h → 1 ; 否则 2
```
| 量表 | NOMINAL | STRAINED | CRITICAL | FAILED |
|---|---|---|---|---|
| 电 | shedLevel 0 | 1 | 2 | 3（极端：全切仍不足） |
| 水 | ≥50 | 25–50 | <25 | ≤0（断水） |
| 氧 | ≥30 | 15–30 | <15 | ≤0（停摆） |
| 热 | ≥50 | 25–50 | <25 | ≤0（失温） |
| 信任 | ≥60 同心 | 40–60 沉默 | <40 离心 | —（不归零） |
| **电的黄昏预测** | `duskForecast = clamp((bank + Σ daylightSurplus·dt)/CAP,0,1)`；若 <0.66 → HUD 显示黄条「今夜预计限电 L1/L2」 | 见 §4 表：<66% ⇒ 必限电 | | |

> 为什么电不按库存分档：clean 稳态的蓄电在**黎明 33.9%**、黄昏 100%。若按 40% 分档，玩家每天早上一睁眼就是黄灯，会麻木。**电的档位只回答"此刻在不在限电"，库存只以"黄昏安全线 66%"的前瞻条呈现。**

### 3.9 城区—街区两级状态机
**城区（7 个，`ZONES` 的 teleport 项）**：
```
状态 ∈ { DARK, STABLE, STRAINED, CRITICAL, FAILED }
派生规则（每 4 Hz 步结束后算一次，纯读不写）：
  if (!online_i)                         → DARK
  else if (owns 任一量表 band==2 且值≤0) → FAILED
  else if (pf_i < 0.50 || owns 任一 band==2) → CRITICAL
  else if (pf_i < 0.90 || owns 任一 band==1) → STRAINED
  else                                   → STABLE
状态迟滞：进入/离开 STRAINED 用 pf 0.90/0.95、band 自带 4 点回差；状态变化写 pulse.dState[i] 供 UI 与音效只在边沿触发。
```
| 城区 owns（owns 量表） | DARK | STABLE | STRAINED | CRITICAL | FAILED |
|---|---|---|---|---|---|
| hub | 广场全暗 | 正常广播 | 信任 band 1 | 信任 <40 | — |
| habitat | 无氧无热 | 氧热正常 | 氧/热 band1 或 pf<.9 | 氧/热 band2 或 pf<.5 | 氧=0 或 热=0 |
| industry | 不产水 | 产水 0.20/s | 水 band1 或 pf<.9 | 水 band2 或 pf<.5 | 水=0 |
| comms | 无预报 | 预报 100% | 信任 band1 或 pf<.9 | pf<.5：预报 ±30 s | — |
| science | 农场停 | 正常 | 水 band1 | 水 band2 | 水=0 |
| launch | 发射门禁关 | 正常 | 热/氧 band1 | 热/氧 band2 或泄漏未修 | 门禁锁死 |
| motor | — | 正常 | pf<.9 | pf<.5 | — |

**街区（3×3 格子，`src/world/plan.js:29-39` `CELL_EDGE=30`，中心 x,z ∈ {−60,0,60}）**：不新增模拟状态，**街区状态 = 所在城区的派生状态**，用于视觉/音效/地图着色：
| 格子 (x,z) | 城区 | 视觉读法（全部复用 1.4 现有 emitter/material） |
|---|---|---|
| (0,0) | hub | `padGlow` 亮度 `gp = 0.34 + 0.66·online/6`（`main.js:2372`）；STRAINED 时闪烁 0.5 Hz |
| (−60,−60) | launch | 发射台 flood/`launchRig`；门禁 UI 字符串（§3.10 EV-12） |
| (−60,60) | habitat | `gridRigs` 光柱 `p·(0.10+nightF·2.1)·beat·clear`（`main.js:1123`），CRITICAL 时 `clear` 再 ×(0.5+0.5·sin(6t)) |
| (60,60) | industry | 冰矿泵/废热蒸汽（粒子 `fx.dust` 复用，`spawn rate ∝ pf_ind`）；DARK 停 |
| (60,−60) | comms | 天线灯/雷达扫描（`radar.js`）随 `pf_comms` 亮度 |
| (0,60) | science | 晶体 emissive（`main.js:2320`）× `pf_science` |
| (0,−60) | motor | 车位灯 / `bays` 条纹（`bays.js`） |
| (60,0) night / (−60,0) storm / 其他 | 无 teleport | 只受信任/限电的全局街灯 `streetLevel` 调制（`environment.js:110`） |

**视觉-音频统一色板**：沿用 1.4 `RIG_PLATE #4fe2ff / RIG_DUST #b98a5c`（`main.js:1180-1182`）；**HUD 上不新增常驻框**（m10 契约：`afterglow.css:56,100` 已隐藏 `#grid-row/#info-card/#mission-panel`，不复活）。城区状态走 `PulseView.zones`（§5.1）→ m10 的 `#pulse` 街区脉搏行 + `chart.js` 地图脉搏点（`st.pulse`，m10 §4.2）；形状码 `●▲◆✕`（m10 四重编码，色弱见 §5.6）。

### 3.10 事件与故障链表（EV-01 … EV-12）
> 每条：触发条件（全部是既有量或本规格常量）/ 效果 / 玩家动词 / 反馈（toast/radio/音效）。事件状态机只在**边沿**触发 UI 与音频（带 12 s 冷却）。

| ID | 名称 | 触发条件（公式） | 效果 | 玩家动词 | 反馈（复用 1.4 API） |
|---|---|---|---|---|---|
| EV-01 | 沙暴前沿 | `stormField.phase` 迁到 `front`（`storm.js:265`） | 无直接数值；预告 `outlook()` 的 ETA | 提前洗阵列/充电/选址 | 现有 toast（`main.js:1361-1369`）＋ `audio.radio('bad')` |
| EV-02 | 阵列积尘 | 现有 `r.film` 积分（`main.js:1371-1379`），`film ≥ 0.35` | `sun_i` 线性 −0.85·film；出夜账 | **F 吹扫** 0.30/s（`FILM.LANCE_TAP`），耗车电 0.011/s | 现有 toast + `#film-row`（`ui.js:136`） |
| EV-03 | 储罐泄漏 | `!leakFixed`（`main.js:2220`，`LEAK_POS` 86,44） | 氧 −0.10/s（见 §3.4 `OXY_LEAK`）；修好后信任 +8 | **E 长按 ×3 阀门**（现有 `tune()`） | 现有脉冲/音效 + 氧条黄闪 |
| EV-04 | 冰矿泵降载 | `pf_industry < 0.5` 持续 ≥10 s | 水产出 `0.20·pf` 已由公式给出；冷却期 20 s 才再报 | 洗阵列/减限电/送水 | toast「冰矿提炼厂降载 · 供水 −x/s」；`audio.radio('bad')` |
| EV-05 | 加热器故障 | 新（`pulse.flags.heaterT=180`，随机/剧情表驱动，仅 Act≥I） | `gainH` 项 ×0.3 持续 180 s → −0.15/s | **在生活舱停稳长按 E 1.8 s 抢修**（复用 `tune` 交互） | 热条黄闪 + 蒸汽停（粒子） |
| EV-06 | 电解槽缺水保护 | `water < 20` | `electrolysis_on=false`（自动） | 送水合同/恢复工业 | toast「电解槽缺水保护 — 氧储备开始下降」 |
| EV-07 | 限电 L1/L2/L3 | `shedLevel` 边沿 0→1→2→3 | 按 §3.2D 的 `pf_i`；L2+ 信任 −0.015/s | 洗阵列 / V2G / 修工业 / 降载顺序 `Q` | `weatherLabel` 行追加「· 限电 2 级」；`UI.toast`；`audio.radio('bad')` |
| EV-08 | 通讯阵列降载 | `pf_comms < 0.5` | `outlook()` 预报加 ±(1−pf)·30 s 不确定度，`bearing` 隐藏（信任 −0.005/s 为 P1，未计入参考模型） | 恢复通讯供电/洗 comms 阵列 | `#nav-chip` 与 `weatherLabel` 打码；电台杂音（`audio.radio`） |
| EV-09 | 低温告警 | `heat < 25`（band→2） | 信任 −0.03/s（公式） | 恢复生活舱供电/修加热器/减限电 | 画面冷色 vignette（复用 `post` uniforms）；toast |
| EV-10 | 补水资源交付 | `packageStep` 完成或新合同完成 | 水 +25（`给温室的第一场雨`）/ +15（冰芯补给）；信任 +5 | 既定合同路线 | 现有送货完成音 `audio.cue('checkpoint')` + toast「+25 水」 |
| EV-11 | 班次结算 | `Math.floor(campaignTime / dayLength)` 进位（`main.js:2108` 的 300 s 轮换仍只驱动合同） | 写 `rsb.pulse.log.v1`；score 奖惩（§3.11）；刷新预报 | 查看结算卡 | 结算卡（§5.3）+ `audio.cue('checkpoint')` |
| EV-12 | 发射门禁（City Pulse 门） | `mAct()==='watch' && launchArmed` | 在既有 `launchWindowHold()`（`main.js:1501-1509`）之后追加：`launchArmed ∧ (oxy<40 ∨ heat<40 ∨ pulse.shedLevel≥2)` → 返回原因串；全过才允许倒计时 | 补氧：恢复电解/送氧；补热：恢复生活舱 | `watch` 区 info card（`main.js:2214`）+ toast |

> **故障链示例（一条链，四处落点，1.4 现成）**：`风暴过境`（storm.js）→ `film 0.65`（main.js:1373）→ `次日 sun_i×0.45` → 黄昏 `bank 68%→<66%` → `L2 限电`（新）→ `pf_industry 0.34` → `水 −0.17/s`（新）→ `water<25` → `trust −0.02/s`（新）→ 班次结算 score 掉 → 电台/信件门槛不开（叙事 m8）。

### 3.11 Sol 班次结算（每叙事 Sol 一次；周期长度 = `dayLength`，§3.13）
```
在 Sol 期间以 4 Hz 累计 n = dayLength/0.25 个样本（300→1200；1200→4800），期末：
score = round(100 · mean_t [ 0.30·bank/CAP + 0.20·water/100 + 0.20·oxy/100 + 0.20·heat/100 + 0.10·trust/100 ])
grade = score≥80「卓越」 / 65–79「稳定」 / 50–64「吃紧」 / <50「告急」
```
- 报告字段：`{sol, score, grade, min:{bank,water,oxy,heat}, end:{bank,water,oxy,heat,trust}, trustDelta, shed:{maxLevel, seconds}, events:[ids], next:{stormEta, demandAvg, duskSafe}}`。
- 奖惩：score≥80 → trust +5、`credits += 120`（写入现有 `contractState.credits`，`contracts.js:86`）；score<40 → trust −10、`contractState` 奖励倍率 −20%（P1）。
- **解锁钩子**（交给叙事 m8）：Sol 结算卡是电台分集/来信的自然播放点——`trust ≥ 60` 播下一集广播、`trust ≥ 70` 解锁「同心」信件、`<40` 静默。City Pulse 只暴露 `pulse.trust.city` 与 `pulse.sol`。
- 存档日志 `rsb.pulse.log.v1 = { v:1, sols:[…最多 21 条…] }`（单独 key，避免 `rsb.sol.v2` 膨胀；旧工具不受影响）。

### 3.12 与 Living Storm / 任务 / 视觉 / 音频的接口（给其他方向的对接口）
| 来源 | 字段/函数（Living Storm m6 的可替换实现，接口不变） | City Pulse 消费点 |
|---|---|---|
| `StormField` | `outlook(focus)` → `{phase,in,on,bearing,speed,load,scheduled}`（`storm.js:191-209`） | HUD 预报行；EV-08 不确定度 |
| `StormField` | `local(x,z)`（`storm.js:340`） | 只经 1.4 既有 `film` 积分间接进入（不新增二次采样） |
| `StormField` | `phase`, `timeToClear()`（`storm.js:149`） | EV-01 边沿；EV-12 门禁沿用 `launchWindowHold` |
| `Environment.state` | `dayF, nightF, stormF, sunShade, clock`（`environment.js:83-87`） | §3.2–3.5 全部日/夜/风暴系数 |
| 1.4 任务 | `leakFixed`（`main.js:102`）、`launchArmed`（`main.js:103`） | EV-03/EV-12 |
| 1.4 合同/货运/夜班/救援 | `stepContract`（`contracts.js:118`）、`packageStep`（`deliveries.js:30`）、`advanceShift`（`dispatch.js:44`）、`stepPatrol`（`frontier.js:49`） | §3.6 一次性 trust 事件；EV-10 水资源注入 |
| 1.4 `footprint`/`bays` | `stamp()` 盖章（`bays.js:8`） | 在已盖章车位额外 `trust.zone += 1`（P1） |
| 音频 | `audio.radio('bad'/'good'/'beep')`（`audio.js:481`）、`audio.cue('sync'/'checkpoint'/'miss'/'win')`（`audio.js:503`、`CHIMES` `audio.js:8-15`） | 全部警报/确认音；新增 3 个合成音（限电嗡鸣、低温心跳、电解泵）放 `CHIMES` 表 |
| UI | `UI.toast`（`ui.js:152`）、`UI.setTop`/`setFilm`/`setNav`（`ui.js:136/146/186`）；m10 新 `src/ui/hmi.js` 的 `PulseView` 契约（§5.1） | City Pulse 只产 `CityPulse.view()`；HUD 视觉/阈值由 m10 消费 |

### 3.13 与叙事 canon 的对齐：1 叙事 Sol = 1200 s（m8 已验收）
- **canon**：3A 主线为前传周 **Sol 387–407**（21 班 = 3 幕 × 7 天）；战役内 `environment.dayLength` 300 → **1200 s**（`dayLength` 只管昼夜曲线），`contracts.js SOL=300` **不变**（合同每叙事 Sol 轮换 4 次）。`pulse.sol = Math.floor(campaignTime / dayLength)` 表示叙事 Sol（0..20 对应 387..407；切片 = Sol 388）。
- **周期归一化**：令 `k = 300 / dayLength`（切片 1.0；战役 0.25）。`stepPulse` 内**所有 "/s 速率"**（水/氧/热/信任的产销与 δ、电解、V2G 耗车电 `V2G_DRAIN`）乘 k；**`BANK_CAP = 420 / k`**（战役 1680 pu·s）；**瞬时 pu 量不变**（需求表、`g_i`、`V2G_PU=1.20`、充放上限 3.0/2.2、`BANK_CAP` 换算后安全线仍 66%）。一句话：**所有流量都以"每 1/300 周期"为单位**。
- **验证（`citypulse_ref.py` 的 `dayLength` 参数；输出见 `citypulse_ref_output.txt`）**：
  - A clean 稳态：`dayLength=300` → bank min 33.9% / end 39.6%，W 86→95，H 82.3→84.7，Trust +1.5/Sol；`dayLength=1200` → bank min 33.9% / end 39.7%，W/H/Trust 逐位相同；`shedLevel 0`。
  - G 场景（黄昏 bank 0、film .3）：300 与 1200 均为 W min **61.3**、末值 **65.4**、Trust **48.4**、`shedLevel [0,1,2]`。
  - 黄昏安全线：1200 下 66% → 0 shed、65% → L1（11.4%）、64% → L2（29.1%）——与 300 的 66%/65%/64% 同。
  - §4.5 两分支在 1200 s 下按 k 缩放动作时刻（洗阵列 5–65 s → 20–260 s；送水 90 s → 360 s）：**idle 51→48、clean6+送水 64→72、W 96.4、dusk 68.6%** —— 与 300 s 表完全一致（输出末两行）。
- **不缩放的量（真实秒，1.4 既有不动）**：风暴相位（`storm.js:18-27`：watch 42 / peak 26 / aftermath 55 …，一场 ≈163 s）、film 沉积 `0.016/s` 与 `F` 吹扫 `0.30/s`（`main.js:1160-1177`）、并网 3.4 s。→ 在 1200 s 战役 Sol 里一场风暴只占 13.6% 周期，**洗 6 个阵列（~60 s）只占白昼（600 s）的 10%**，比 300 s 口径更宽裕；§4.3 的 9.8%/阵列是 300 s 口径，战役请用 `_day_clean(..., )` 在 1200 s 下重跑（工具已支持 `dayLength`）。
- **班次结算**：每个叙事 Sol 边界 1 张卡（全程 21 张）；`solAcc.n = dayLength / 0.25`（300→1200；1200→4800）——score 用均值，与周期长度无关。
- **切片（m8：Sol 388 风墙夜，15 min = 900 s）**：若切片跑 1200 s 口径，900 s = 0.75 周期（白昼 600 s + 前半夜 300 s），§4.5 的「黎明→黄昏→夜」结构成立；若切片跑 300 s 口径（本文件默认测试口径），900 s = 3 个完整周期，§4.5 的四分支表直接适用。

---

## 4. 数值验证（参考实现实测，可复现）

参考实现：本目录 `citypulse_ref.py`（235 行，纯 Python 标准库；复刻 `environment.js:102-108` 的 `dayF/nightF` 与 `main.js:1018-1024` 的日照/积尘公式），输出 `citypulse_ref_output.txt`。
命令：`python3 citypulse_ref.py`。**下表每一个数字都是它的输出**；实现者可直接把它们写成 `tools/sol/pulse.mjs` 的断言（容差 ±0.5）。

### 4.1 场景表（除非注明，初始：六区全并网，dayT=0.313（与 `environment.js:28` 启动同刻），bank 50%，W 80，O 95，H 80，Trust 50，film 0；跑 1 个昼夜周期 = 300 s @dayLength 300；**@1200 s 同值，见 §3.13**）
| # | 场景 | 实测结果（`citypulse_ref_output.txt`） | 说明了什么 |
|---|---|---|---|
| A | clean 全日，3 个 Sol | `bank min 33.9% → end 39.6%`（每 Sol 相同）；W 80→86→95→100；O→98；H 80→82.3→84.7→87；Trust +1.5/Sol；`shedLevel 0` | **clean 稳态：黄昏 100%、黎明 33.9%，净 +57.3 pu·s（+13.7%）**；无纪律惩罚 |
| B | 6 阵列 film 0.6，1 Sol | bank min 0%，end 1.0%，`shedLevel [0,1]`，`shedMax 21.9%`；W 80→85.7 | 积尘的账在**当天夜里**到期：不洗就进 L1 |
| C | t=60 起一场风暴（film 不残留） | bank min 33.2%，end 38.9%；H 80→76.1；无 shed | 风暴的**遮光**本身只扣 ~1%/Sol；真正的账是 film |
| D | 工业区未并网，1 Sol | W 80→**26.0**；H 80→67.3；bank 50→72.5% | 限电/断电 → 水线性掉：**−0.17~−0.19/s**，一 Sol 见底 |
| E | 新游戏只有 hub 并网、不并网 300 s（grace Sol0） | bank 50→100%；W 80→50；O 95→77；H 80→**66.8**；Trust 50→50.0（冻结） | 新手第一班有压力不死：**无信任惩罚、热损减半** |
| F | 泄漏未修，1 Sol | O 95→**71.0**（净 −0.08/s）；其余同 A | 1.4 的 3 阀任务有了 City Pulse 后果 |
| G | 黄昏时 bank=0、film 0.3、dayT=0.72，1 Sol | 前 150 s `shedLevel 2`、`shed 34.4%`：W 80→**65.4（min 61.3）**；Trust 50→**48.4**；日出后 bank 回 48.3% | **一夜 L2 的代价 ≈ −19 水、−1.6 信任**，可逆 |
| H | 同 G + V2G（bank<5% 时反向供电） | W 最低 **64.9**（vs 61.3）；末值 69.0；Trust 49.0（vs 48.4）；`maxlvl` 仍 2 | V2G 是**战术小补丁**：满车电只把 L2 窗口砍掉约 42.5 s（+51 pu·s），水少掉 3.6 点；救不了整个夜晚 |
| I | 风暴后 film=0.65，跑到下一 Sol | bank min 27.4% end 27.4% | 不洗阵列 → 次日只充到 ~27%，次夜必限电 |

**逐 25 s 轨迹（G 场景，供 UI 设计动画节奏）**：t=0 bank 0% → t=25 `shedLevel 2, shed 34.4%, W 77.8` → t=150 `W 62.5` → t=175 日出 `lvl 0, bank 2.3%` → t=275 bank 39.6%、W 64.6（开始回血）。**「一夜限电」的可见窗口约 150–175 s，正好是一个 HUD 教学镜头。**

### 4.2 关键阈值表（黄昏蓄电 → 今夜限电档）
| 黄昏蓄电 | max shedLevel | shedMax | 黎明最低 |
|---:|---:|---:|---:|
| 62% | 2 | 34.4% | 0.0% |
| 63% | 2 | 32.8% | 0.0% |
| 64% | 2 | 28.9% | 0.0% |
| 65% | 1 | 11.0% | 0.0% |
| **66%** | **0** | 0.0% | 0.8% |
| 67% | 0 | 0.0% | 1.8% |
| 70% | 0 | 0.0% | 4.8% |

> **HUD 安全线 66% 的来历**：夜间净缺口 ≈ 270 pu·s = 64.3% CAP，取整 + 余量 = 66%。夜里 `film` 不影响发电（`sun_i` 被 `max(0,dayF)` 归零，只剩 `RIG_FLOOR 0.357`），所以**这张表与 film 无关**；film 决定的是「你白天能不能充到 66%」。

### 4.3 白昼清洗的边际收益（bank 0 于黎明 dayT=0.25、film .65、六区在线）
| 动作 | 黄昏蓄电 | 结论 |
|---|---:|---|
| 不洗（0/6） | 10.8% | 夜 L2 必到 |
| 洗 2/6（60 s 内） | 31.6% | 仍 L2 |
| 洗 3/6 | 41.1% | 仍 L2（部分） |
| 洗 4/6 | 50.7% | L1–L2 |
| 洗 5/6 | 60.2% | 进 L1 |
| **洗 6/6（60 s 内完成）** | **69.7%** | **过线 66% → 夜无限电** |
| 洗 6/6（45 s 完成） | 72.8% | 富余 |
| 洗 6/6（90 s） | 63.4% | 差 2.6 点 → L2（惩罚拖延） |
| 洗 6/6（150 s） | 50.7% | 白天全耗在清洁上 |

**每洗一个阵列 ≈ +9.8 个百分点黄昏蓄电**（≈ +41 pu·s；0/6→6/6：10.8%→69.7%）。这条曲线就是「风暴后白昼竞速」关卡的数值骨架：**6 个点 × 9.8 点，66 点及格线**。

### 4.4 调参旋钮（主设改这里就够；其余按表锁死）
| 旋钮 | 现值 | 改动的实测影响（用 `citypulse_ref.py` 复跑） |
|---|---:|---|
| `RTG_BASE` | 0.20 pu | ±0.10 → clean 每 Sol 净 ±30 pu·s（±7.1% CAP）；0.00 时 clean 净 −2.7 pu·s（转为微负），必须每周洗 |
| `BANK_CAP` | 420 pu·s | 安全线 = 夜间缺口 277 pu·s ÷ CAP：360 → ≈77%，480 → ≈58%（改后重跑 `_extra()` 求准值） |
| `habitat.night` | 1.20 pu | −0.10 → 夜缺口 −~12 pu·s → 安全线 66%→~63% |
| `WATER_ICE` | 0.20/s | ±0.05 → 稳态净 ±0.05/s（±15/Sol） |
| `OXY_LEAK` | 0.10/s | 净值 = 0.08 产 −（0.06+leak）耗：0.06 → 1 Sol 只扣 12 点（不痛）；0.15 → 扣 39 点（95→56），3 阀必做 |
| `HEAT_LOSS_STORM` | 0.40 | 0.60 → 风暴夜热 −0.13/s，成为第二主压力 |
| 黄昏安全线 | 66% | 由仿真反解，不要手改显示，改 `BANK_CAP`/需求后重跑 `_extra()` 求新的线 |

### 4.5 15 分钟切片的两周期分支（用于 §8 验收；起点 = 风暴过后的黎明：bank 0，W 58，O 94，H 66，Trust 55.8，film .65；1 周期 = 1 张班次卡，300 s @dayLength 300；@1200 同分，§3.13）
| 分支 | Sol+0 score | Sol+0 黄昏max | Sol+0 末 W | Sol+1 score | Sol+1 末 W | Sol+1 maxlvl |
|---|---:|---:|---:|---:|---:|---:|
| **idle**（什么都不做） | 51 | 12.5% | 45.9 | **48** | **37.8** | 2 |
| clean 3 + 送水 | 58 | 41.5% | 80.1 | **61** | 82.6 | 2 |
| clean 6（不送水） | 60 | 68.6% | 62.4 | **67** | 71.4 | 0 |
| **clean 6 + 送水（满分路径）** | 64 | 68.6% | 87.4 | **72** | **96.4** | **0** |

> 注：Sol+0 的 `maxlvl 2` 只出现在分支起点的黎明首 ~9 s（t=0.25–8.75 s，bank=0 且 `dayF` 还没爬升，见 §4.1 G 的 t=0 段）；「clean 6 + 送水」在 t≈65 s 洗完后黄昏 68.6% 过线，Sol+0 的夜里不再限电（实测 night `lvl>0` 样本数 = 0）。
> **Skill gradient 48 → 61 → 67 → 72**（idle / clean3+送水 / clean6 / clean6+送水）：这就是切片「可被玩好」的证明，也是 §8 的通过阈值依据。

---

## 5. UI / UX 规格（与 UI/UX 方向 m10 已验收契约对齐）

> **优先级约定**：视觉/线框/DOM id/键位/档位色**以 m10 的已验收 `report.md §4.1.3` 与 `src/ui/hmi.js` 为准**；本规格负责**产出 `PulseView` 的数值**（`CityPulse.view()`）与 City Pulse 全屏页的**数据行**（状态机/负载/事件/恢复 ETA）。两边的接口字段一一对应，见 §5.1。

### 5.1 数据契约：`CityPulse.view()` → m10 的 `PulseView`
```js
// src/citypulse.js 导出（纯函数，无 DOM；可 node 单测）
/** @typedef {'power'|'water'|'oxygen'|'heat'|'trust'} GaugeId */
/** @typedef {'ok'|'warn'|'crit'|'dead'} GaugeState */
export function view(pulse, ctx) { /* 返回 m10 §7.2 的 PulseView：
  { worst, gauges: { power|water|oxygen|heat|trust: { v, d, st, cause, src } },
    zones: { hub|launch|habitat|industry|comms|science|motor: { st, v } },
    sig, at }  */ }
```
| `PulseView` 字段 | 来源（本文 §3 的内部量） | 说明 |
|---|---|---|
| `gauges.power.v` | `bank / bankCap`（0..1） | 条长 |
| `gauges.power.st` | **`shedLevel` 0/1/2/3 → ok/warn/crit/dead**（**不走通用阈值**） | 见 §5.3 为什么必须特判 |
| `gauges.water.v` | `water/100` | |
| `gauges.oxygen.v` | `oxy/100` | |
| `gauges.heat.v` | `heat/100` | |
| `gauges.trust.v` | `trust.city/100` | |
| `gauges.*.st` | 水/氧/热/信任走 m10 通用阈值 `ok≥.60 / warn .35–.60 / crit .15–.35 / dead<.15`（`src/ui/hmi.js` `PULSE.state`） | 与机制惩罚线**不同**，见 §5.3 |
| `gauges.*.d` | 过去 10 s 的 Δv（40 个 0.25 s 采样环形缓冲；`pulse.ring` 5×40 float） | m10 趋势死区 ±0.02/10 s |
| `gauges.*.cause` | 表 §5.2 的 key（≤6 汉字 i18n） | |
| `zones[zone].st` | 城区 5 态映射：`DARK→dead, STABLE→ok, STRAINED→warn, CRITICAL→crit, FAILED→dead` | `v` = 该区主责量表的值（无主责 → 取最低量表） |
| `worst` | 5 个 `st` 里最差的 | |
| `sig` | 仅含离散 `st` 的字符串（展开动画只看它） | 沿用 m10 契约 |
| `at` | 最近一次跨档的 `elapsed`（秒） | |
| 附加（可选，向后兼容） | `shedLevel`, `shedFrac`, `duskSafe:0.66`, `duskForecast`, `order`, `v2g`, `sol` | City Pulse 全屏页/调试用 |

- `src/ui/hmi.js`（m10 新建）的 `pulseFromSlice()` **在 CP-00 落地后整体替换为 `CityPulse.view()`**，UI 契约不变（m10 §7.2 原文）。
- `__RSB.pulse()` 返回同一个 `PulseView`（dev 构建）——m10 的 `__RSB.pulse/onboarding` 只读口。

### 5.2 `cause` 键表（i18n key → 显示 ≤6 汉字）
| key | 触发（§3） | 中文 | EN |
|---|---|---|---|
| `shed_L1` / `shed_L2` / `shed_L3` | `shedLevel` | 限电 1/2/3 级 | Shed L1/L2/L3 |
| `film_high` | `filmGauge() ≥ 0.35`（1.4 既有 `FILM.WARN`） | 阵列积尘 | Array dust |
| `industry_cut` | `pf_industry < 0.5` | 工业降载 | Industry cut |
| `water_low` | `water < 25` | 水危急 | Water critical |
| `oxy_low` | `oxy < 15` | 氧危急 | O₂ critical |
| `heat_low` | `heat < 25` | 低温告警 | Heating low |
| `leak` | `!leakFixed` | 储罐泄漏 | Tank leak |
| `water_inflow` | 上次事件为送水 +25 | 送水抵达 | Water delivery |
| `calm` | 其他 | 稳态 | Steady |

### 5.3 两套阈值：显示线（m10）vs 机制惩罚线（本规格）——"黄灯先亮，惩罚后到"
| 量表 | m10 HMI 档位（`ok≥.60 / warn .35–.60 / crit .15–.35 / dead<.15`） | 本规格机制惩罚线（§3.6 δ_trust） | 说明 |
|---|---|---|---|
| 水 | 通用阈值 | `<25` → −0.02/s；`=0` → 断水（−0.03/s、电解停） | `warn` 在 .35 提醒，`<25` 才真扣信任（约 10 点缓冲） |
| 氧 | 通用阈值 | `<15` → −0.04/s；`=0` 停摆 | |
| 热 | 通用阈值 | `<25` → −0.03/s；`=0` 失温 | |
| 信任 | 通用阈值 | ≥60 同心 / <40 离心 | m10 的 warn 区正好覆盖 40–60「沉默」 |
| **电** | **特判**：`st ← shedLevel`（0→ok, 1→warn, 2→crit, 3→dead）；`v = bank01` 只作条长 | L2+ → −0.015/s | **必须特判**：clean 稳态黎明蓄电 33.9%，若用通用阈值每天早上一睁眼就是 `crit` 红闪（R1 风险）。这是 m10 明文允许的"d4 可在 `hmi.js` 顶部改阈值"处。 |

### 5.4 三态界面（线框以 m10 §4.1.3 为准，下图为**数据填充示例**）
**态 A · 心电（常驻 0.33%，m10 画）**：5 根 6×14 px 竖条，`●/▲/◆/✕` 外框=状态；`body.pulse-alert`（任一 warn/crit/dead 或跨档）→ 展开为态 B 6 s。
**态 B · 展开（250×150 = 3.65%，6 s 或按住 `Tab` / 手柄 D-pad↓ / 点击心电）**：
```
┌─ CITY PULSE · SOL 03 06:42 ──────────── 全区：警戒 ▲ ─┐
│ ϟ 电  ████████░░  78%   ↘ −0.4/s   限电 1 级        ⚠ │   ← v=bank01; st=shedLevel→warn
│ ≋ 水  █████████▊  96%   → 稳态     送水抵达        ● │
│ O₂氧 █████████░  98%   → 稳态     电解稳压        ● │
│ △ 热  ███████░░░  73%   ↗ +0.1/s   外环夜间 −42°C  ● │
│ ✉ 信  ████████▌░  58%   → 稳态     6 封来信 · 1 未读 ● │   ← <60 回到 60 封顶
│ 街区 广场● 生活▲ 工业▲ 通讯● 科研▲ 残骸○    [M] 地图 │
└───────────────────────────────────────────────────────┘
```
**态 C · 全屏（P1，6 周；m10 的 `PULSE` sheet，本规格提供每行数据）**：5 量表大图（24h 迷你折线 = `pulse.ring` 的 40 点+`solAcc` 历史）+ 街区 7 行（状态 / 负载 / 正在执行的事件 / 恢复 ETA）+ 事件日志（近 5 条）。**City Pulse 全屏页只读**（m10 §4.1.3：3A 1.0 不允许在这里改政策）；`Q` 限电顺序切换是 P1 的扩展，若 UI 不接收就按 §10.2 砍掉，默认始终「均摊」。
**Gamepad/触屏**：全部沿用 m10 的 `PULSE_OVERLAY`（按住 `Tab` / D-pad↓ / 点心电；`Esc/B` 返回）。

### 5.5 班次结算卡（每个 Sol 周期边界；`#sheet` result 页，m10 样式）
```
┌─ 班次结算 · SOL 03 / 21 ────────────────────────────────────────────────┐
│   城市脉搏  72 / 100   ★★★☆   「稳定」                                    │
│   电 均值 48% · 最低 0%  │ 水 最低 72% · 末值 96%                       │
│   氧 末值 98%            │ 热 最低 61% · 末值 66%                       │
│   信任 55.8 → 58.7  (+2.9)                                              │
│   事件: 沙暴过境 ×1 · L2 限电 43 s · 送水 +25 · 洗阵列 ×6               │
│   下一班预报: 晴 · 平均需求 4.79 pu · 黄昏安全线 66% · 沙暴 ETA —        │
│   [继续]                                                                │
└─────────────────────────────────────────────────────────────────────────┘
```
- 触发：`pulse.sol` 进位（Sol 边界，`dayLength` 见 §3.13）——**不打断驾驶**：先 `UI.toast('▸ 班次结算 · 72 分')`，卡片存 `pulse.pendingReport`，下次暂停/打开 `#pulse` 全屏页时展示；切片强制展示一次。

### 5.6 可读性 / 色弱 / 预算（全部沿用 m10 的实测口径）
| 约束 | 规格 | 验收 |
|---|---|---|
| 预算 | `hud-audit-probe` 的 `textPct ≤5 / panelPct ≤5 / cardedBox ≤3`（1280×800）；`#pulse` 折叠 0.33%、展开 3.65%/6 s（m10 §3 实测） | 不加新常驻框；**不在 `#power-hud` 里塞 5 行**（原方案超预算，已按 m10 契约改为心电） |
| 色弱 | m10 CVD 调色板（`#56b4e9/#f0e442/#d55e00`）+ 形状码 `●▲◆✕` + 数字，三重编码 | 去色截屏仍可读；`data-cvd` 切换 |
| 字号 | 地板 12 px（m10 实测）；`#pulse` 展开行等宽数字 | `getComputedStyle ≥12px` |
| 800p | m10 `max-height:550px` 规则；`#pulse` 折叠 156×22 px | `boundingBox ≤ 156×22`（折叠态） |
| 隐藏项 | Afterglow `afterglow.css:56,100` 以 `display:none!important` 隐藏 `#grid-row`/`#info-card`/`#mission-panel` → **City Pulse 不依赖 `setGridStatus` 的 pip**；城区状态走 `chart.js` 地图脉搏点（m10 §4.2 `st.pulse`）与 `PulseView.zones` | 不复活被隐藏的旧 HUD |
| 前置 | m10 指出 `qa_boot.html` 与 `index.html` HUD id 集不一致 → 切片前先同步（m10 施工项，不属 City Pulse 人日） | `hud-audit-probe` 能量到 Afterglow HUD |

---

## 6. 存档 schema 与迁移

### 6.1 策略：**不升 version、不换 key、不加必填字段**
现有 `rsb.sol.v2`（`expedition.js:14-29`）与旧夹具（`tools/sol/extras.mjs:25` 手工 `{version:2,…}`、`tools/sol/field.mjs:40`、`tools/sol/windows.mjs:42/69/113` 直接读 `localStorage['rsb.sol.v2']`）**必须继续能读**。做法：
- `saveGame(data)` = `write('rsb.sol.v2', {...data, version:2})`（不改）；`storeRun()`（`main.js:524-535`）往对象里**多塞一个 `pulse`**字段。
- `loadGame()`（`expedition.js:22-28`）的校验只检查既有字段 → 多出的 `pulse` 天然通过；旧存档没有 `pulse` → `restoreRun()` 用 `hydratePulse(save)` 补默认值（**不写回磁盘也可，下一次 storeRun 自动带上**）。
- 班次历史另存 `rsb.pulse.log.v1`（独立 key，最多 21 条，~4 KB），不碰 `rsb.sol.v2` 大小。
- `loadGame()` 里加一行防御：`if (data.pulse && (typeof data.pulse !== 'object' || !Number.isFinite(data.pulse.bank))) data.pulse = undefined;`（坏数据降级为 hydrate，不拒整档）。

### 6.2 `pulse` 对象 schema（`v:1`）
```jsonc
"pulse": {
  "v": 1,
  "acc": 0.25,                 // 累加器余数 (0..0.25)
  "sol": 2,                    // 叙事 Sol 序号 = floor(campaignTime/dayLength)（§3.13）；进 Sol 时与班次结算对齐
  "bank": 279.4,               // 0..420 pu·s
  "water": 62.0,               // 0..100
  "oxy": 88.0,                 // 0..100
  "heat": 70.0,                // 0..100
  "trust": {                   // 城市 = 加权均值；下面 7 个是分区值（键同 ZONES 的 teleport 键）
    "city": 55.0, "hub": 55, "launch": 52, "habitat": 61,
    "industry": 57, "comms": 54, "science": 55, "motor": 55
  },
  "band": { "water": 0, "oxy": 0, "heat": 0, "trust": 0 },   // 0/1/2 迟滞状态
  "dState": { "hub": 1, "launch": 1, "habitat": 1, "industry": 1, "comms": 1, "science": 1, "motor": 1 },
                              // 0 DARK, 1 STABLE, 2 STRAINED, 3 CRITICAL, 4 FAILED（纯派生，可省）
  "flags": { "leakRewarded": true, "heaterT": 0, "iceNotice": 0, "commsNotice": 0 },
  "v2g": false,                // 玩家是否在通电光台开启反向供电
  "order": 0,                  // 0 均摊 / 1 生活优先 / 2 工业优先（P1）
  "shedLevel": 0,              // 0..3（派生，可省）
  "solAcc": { "n": 4800, "e": 0.517, "w": 0.62, "o": 0.88, "h": 0.70, "t": 0.55 }
                              // 当前 Sol 的 4 Hz 累加器：n = dayLength/0.25（300→1200；1200→4800），e/w/o/h/t = 归一值均值（§3.11）
}
```
- **不变量**：`0 ≤ bank ≤ BANK_CAP`（`420/k`：300→420；1200→1680）；`0 ≤ water,oxy,heat,trust.* ≤ 100`；`sol === floor(save.time / dayLength)`（若不等，`restoreRun` 以 `sol` 为准重算 `solAcc.n=0`）；`pulse` 整体缺省 = 新建默认（`sol` 用 `save.time` 与 `env.dayLength` 推）。
- **体积**：`pulse` ≈ 600–800 字节；`rsb.sol.v2` 现约 2–4 KB → 不触及任何 localStorage 配额（5 MB）。
- **旧档 hydrate 默认**（`hydratePulse(save)`）：`bank = 0.5·BANK_CAP`；`water = 80`；`oxy = 95`；`heat = 80`；`trust = 50` 全分区；`band` 全 0；`acc = 0`；`sol = floor(save.time/dayLength)`；`v2g=false`；`order=0`。
  - 特殊情况：如果 `save.rigs.length === 0`（新游戏/旧档刚开），仍按上表（Sol0 grace 生效）。
  - 如果 `save.complete === true`（1.4 通关旧档）：只做展示，不推进任何负面（`pulse.frozen = true`，见 §10 风险 R7）。

### 6.3 班次日志 `rsb.pulse.log.v1`
```jsonc
{ "v": 1, "sols": [
  { "sol": 2, "score": 72, "grade": "稳定",
    "min": { "bank": 0, "water": 72.0, "oxy": 94.0, "heat": 61.0 },
    "end": { "bank": 14.2, "water": 96.4, "oxy": 98.0, "heat": 66.0, "trust": 58.7 },
    "trustDelta": 2.9, "shed": { "maxLevel": 2, "seconds": 43 },
    "events": ["EV-01", "EV-02", "EV-07:L2", "EV-10:water+25"], "next": { "stormEta": null, "demandAvg": 4.79, "duskSafe": 66 } }
] }
```
写日志用 `write('rsb.pulse.log.v1', log)`（`expedition.js:18` 的 `write`，已带 `storage-error` 兜底）。超过 21 条丢弃最旧（三幕 21 Sol 正好一个循环）。

---

## 7. 与仓库现有实现的映射（文件:行号 → 复用 / 改造 / 新增）

> 行号以当前工作树为准（1.4.0）。**“复用”= 一行不改直接读；“改造”= 在原处加 3–15 行；“新增”= 新文件**。

### 7.1 新增文件
| 文件 | 内容 | 规模 |
|---|---|---|
| `src/citypulse.js`（新） | `CITY_PULSE` 常量表、`createPulse()`、`hydratePulse()`、`stepPulse(p, ctx)`（纯逻辑，无 THREE/DOM/随机）、`view(p, ctx)`（= m10 的 `PulseView`，§5.1）、`solReport(p)`、`SHED` 权重表 | ~350 LOC |
| `src/citypulse.data.js`（新，P1） | 12 张事件卡（`EV-*` 文案 zh/en）、21 张班次卡、4 条预报模板、7 城区 × 3 状态电台句 | ~200 行数据 |
| `tools/sol/pulse.mjs`（新） | 无头数值回归：载入 `src/citypulse.js`（node ESM import）跑 §4 场景并断言（容差 ±0.5） | ~120 LOC |
| `docs/GDD/CITY_PULSE.md`（合并产物） | 本文件 §0–§7 + §10 | — |

### 7.2 改造点（逐行）
| 文件:行号 | 现内容 | 改法 | 风险 |
|---|---|---|---|
| `src/main.js:111` | `const grid = {…}`（车电池，1.4 原样） | **不改**；`pulse` 新对象另立 `let pulse = createPulse()`（放在 `stormPlay` 附近 115 行后） | 无 |
| `src/main.js:524-535` `storeRun()` | `saveGame({...})` 无 `pulse` | 在对象字面量里加 `pulse:pulseSave(pulse)`（一行）；其余字段原样 | 低：只增字段 |
| `src/main.js:536-569` `restoreRun(save)` | 读 `save.rigs/power/day/...` | 在 `env.dayT=save.day`（568）前加 `pulse = hydratePulse(save)`；`save.complete` 时 `pulse.frozen=true` | 低 |
| `src/main.js:995-1138` `updateGrid()` | 车电池充放、并网、rig 材质、`UI.setBattery/setGridStatus` | **不改其逻辑**；在函数末尾（1134 后）读 `grid.online`/`rig.online`/`rig.film` 供 `pulse`（`ctx` 在 `update` 里组装） | 低 |
| `src/main.js:2090-2110` `update()` | `updateStormPlay(); updateNav(); campaignTime += dt;` / Sol 换班 2108 | 在 2108 后插入 `stepCityPulse(dt, st)`（含 4 Hz 累加器、Sol 进位结算、`gate` 冻结判断） | 中：顺序在 `campaignTime` 之后 |
| `src/main.js:2669-2687` HUD 4 Hz 节拍 | `setTop / setFilm / setNav` | 加 `CityPulse.view(pulse, ctx)` 生成 m10 的 `PulseView` 并调 m10 的 `UI.setPulse(view)`（一次/0.25 s，复用 view 对象，0 分配） | 低 |
| `src/main.js:1501-1509` `launchWindowHold()` | 只查风暴与日落 | 在 `return null` 前加 EV-12：`if (launchArmed && (pulse.oxy<40 ∨ pulse.heat<40 ∨ pulse.shedLevel>=2)) return '⚠ 发射窗口 · 生命维持未就绪…'` | 中：不要挡住 `?demo=launch`（demo 时 `skipMissions` 后 pulse 默认应达标；或在 `?demo=launch` 强制 `pulse` 满） |
| `src/main.js:2219-2232` 泄漏 3 阀 | `stats.fixes>=3 → leakFixed=true` | 完成处 `pulse.trust.city += 8; zone(launch)+=6; flags.leakRewarded=true` | 低 |
| `src/main.js:1069-1086` 并网完成 | `tgt.online=true` | 首次并网：`trust += 5 / 该区 +10`（首次判定用 `pulse.flags.joined` 位掩码） | 低 |
| `src/main.js:2256-2285` `stepContract` 完成回调（`event.type==='complete'`） | 现有 toast/credits | 加 `trust += 4 + reward/200`、目标区 +8 | 低 |
| `src/deliveries.js:30-48` `packageStep()` | 返回 `{score,failure}` 在 `main.js` 里被消费 | 不需要改函数签名：在 `main.js` 消费完成事件处，若 `c.job===0`（给温室的第一场雨）→ `pulse.water=min(100,pulse.water+25)`、`trust+=5` | 低 |
| `src/main.js:2413-2420` `bays.step` 盖章 | `grid.battery += .16; roverFilm=0` | 加 `trust.zone[depot] += 1`（P1） | 低 |
| `src/ui.js:102-131` `gridInit/setGridStatus` | 2 态 pip（on/link） | **不改**（`#grid-row` 已被 `afterglow.css:56` 隐藏）；城区状态走 `PulseView.zones` + `chart.js` `st.pulse`（m10 §4.2） | 无 |
| m10 的 `src/ui/hmi.js`（新）、`index.html` 的 `#pulse`、`afterglow.css` | — | **不是 City Pulse 人日**：UI 侧由 m10 施工（其报告 §7.3 已列 15.5 人日）；本规格只替换其 `pulseFromSlice()` 适配器为 `CityPulse.view()` | — |
| `src/main.js:2891-5138` `window.__RSB` | dev API | 加 `pulse: () => CityPulse.view(pulse, pulseCtx())`, `setPulse: (patch)=>{Object.assign(pulse,patch); return CityPulse.view(pulse,pulseCtx());}`, `pulseStep: (n=1)=>{for(let i=0;i<n;i++)stepPulse(pulse,pulseCtx()); return CityPulse.view(pulse,pulseCtx());}` | 低；仅 dev 构建（`import.meta.env.MODE!=='production'`） |
| `src/input.js` | 按键集合 | 无需改：`inp.keys` 已收 `Tab/KeyQ`（`input.js:36` `inp.keys.add(e.code)`；`Tab` 现仅在 `openTeleport` 的 `main.js:2821` 分支里被用，驾驶中空闲；`KeyQ` 仅 `drone.js:318` 无人机时用） | 无 |
| `src/expedition.js:22-28` `loadGame()` | 校验 version 2 | 加 1 行 `pulse` 形状防御（§6.1）；`saveGame` 不动 | 低 |
| `src/audio/audio.js:8-15` `CHIMES` | 6 个 chime | 加 3 个合成音（`gridAlarm`、`coldPulse`、`pumpLoop` 走 `_chime`/`_sub`，P1） | 低 |
| `src/world/props.js:3032` `gridRigs.push({...})` | rig 对象含 `film` | **不改**；状态视觉只用既有 `r.mats[0..2]`、`r.film`（`main.js:1106-1129` 已按 `power/film` 调） | 无 |
| `src/world/storm.js` | `StormField` 接口 | **不改**；City Pulse 只读 `outlook/local/phase/timeToClear`（`storm.js:191/340/362-368/149`） | 无（Living Storm m6 若替换实现，保持这 4 个签名即可） |

### 7.3 复用的现有常量/公式（不要重复定义，直接 import 或引用）
| 量 | 定义处 | 用法 |
|---|---|---|
| `ZONES`（7 teleport 城区的坐标/半径） | `config.js:54-71` | 城区表、3×3 街区、距离判定 |
| `STREETS` / `CELL_EDGE` | `plan.js:32-39` | 3×3 街区格 |
| `SITES` / `LANDMARKS` / `RING` | `frontierPlan.js:2-16` | 外环任务站与地标（与 City Pulse 无直接数值耦合，地图可标） |
| `dayLength`（1.4=300；战役 1200，m8 canon）、`dayF/nightF/duskF` | `environment.js:29, 106-108` | Sol 长度、所有日夜系数；§3.13 的 `k=300/dayLength` |
| `FILM.YIELD 0.85`、`FILM.DEPOSIT 0.016`、`LANCE_TAP 0.30` | `main.js:1160-1177` | `sun_i`、film 沉积/吹扫（City Pulse 不重复积分） |
| `LINK_RADIUS 11 / LINK_TIME 3.4 / LINK_DRAIN 0.012 / LINK_MIN 0.08` | `main.js:112` | 并网（1.4 原样） |
| `GRID_COUNT` | `main.js:90` | 6 |
| `SOL 300`、`solAt`、`contractState.credits` | `contracts.js:10, 68-69, 86` | 班次结算、奖励入账 |
| `depots` A–D（4 车位/门面） | `dispatch.js:5-11`、`districts.js:7-16` | 视觉锚点；`bays.js:8 stamp()` |
| `grid.battery` | `main.js:111` | V2G 的“车电池”来源（`grid.battery` 即 1.4 的 `power` 存档字段） |
| `leakFixed` / `launchArmed` / `mAct()` | `main.js:102-104` | EV-03 / EV-12 |

---

## 8. 15 分钟垂直切片：City Pulse 最小子集（P0 / P1 / P2）

> 切片的总场景、逐分钟 beat sheet、盲测问题归切片 m1。**本节只定 City Pulse 在切片里必须存在的那一块**，以及可独立验收的数字。

### 8.1 切片开场存档（确定性 fixture，一行 `localStorage.setItem('rsb.sol.v2', …)` 可复现）
```
time = 300            // 直接进 Sol 1（跳过 Sol 0 呼吸期），contracts/job 归切片 m1
day  = 0.25           // 黎明：与 §4.5 的起点一致（dayF=0→爬升，nightF≈0.21）
rigs = 六区全部 online   // 跳过并网教学（切片若要包含并网，把 rigs 减到 3 个即可，数值另跑）
film = 0.65 全 6 阵列   // 一场刚走的风暴
pulse = { bank: 0, water: 58, oxy: 94, heat: 66, trust: 55.8 全分区, sol: 1, acc: 0, v2g: false, order: 0 }
leak = false          // 切片不叠 3 阀（若叠：O 95→71/Sol，见 §4.1 F）
```
- **口径**：本 fixture 按 **`dayLength = 300`** 上机（回归基准，1 周期 = 1 张班次卡）。若切片采用 m8 的 **1200 s 战役口径**：`time` 取 1200 的整数倍、昼夜与所有 /s 流量按 §3.13 的 k=0.25 缩放、洗阵列/送水的动作时刻 ×4；**数值结果同分**（§3.13 已验证 64→72 / W 96.4），`contracts.js` 的 `SOL=300` 轮换不受影响。
- **为什么是这组数**：它正好落在「风暴后的黎明」——上一夜 bank 打空、水被限电啃掉 22 点、信任 −1.6。玩家一睁眼就面对一个**可读懂、可赢回**的残局。

### 8.2 P0（切片必须，2 周内完成，11.0 人日）
| # | 交付 | 内容 | 文件 | 验收 |
|---|---|---|---|---|
| P0-1 | 常量与纯函数 | `CP` 表（§3.7）、`createPulse/hydratePulse/stepPulse/view/solReport` | `src/citypulse.js`（新） | §4 五场景数值 ±0.5 |
| P0-2 | 主循环接线 | 4 Hz 累加器、冻结规则、Sol 进位结算 | `main.js:2090-2110` 插入 | `__RSB.pulseStep(1200)` 从 fixture 跑到 dusk=69.7%（clean6 路径） |
| P0-3 | 五量表全公式 | 电（G/D/bank/merit-order 限电）、水、氧、热、信任 + 迟滞 band | `src/citypulse.js` | 场景 A/B/D/F/G/H/I 全过（§4.1） |
| P0-4 | 存档 | `pulse` 字段进 `rsb.sol.v2`（version 仍 2）+ hydrate | `main.js:524-568`、`expedition.js:22-28` | 旧 v2 夹具（`tools/sol/extras.mjs:25`）照常 load；往返一致 |
| P0-5 | `PulseView` 产出与 m10 的 `#pulse` 接线 | `CityPulse.view()`：5×`{v,d,st,cause}` + `zones` + `worst/sig/at`；10 s 环形缓冲；电的 `st←shedLevel` 特判；接 m10 `hmi.js` 的 `UI.setPulse`（心电/展开 6 s/`body.pulse-alert`） | `src/citypulse.js`、`src/ui/hmi.js`（m10）、`main.js:2669-2687` | CDP：`__RSB.pulse().gauges` 5 键 0..1；跨档后 `body.pulse-alert`=true；`#pulse` 折叠 156×22、展开 250×150 |
| P0-6 | 城区 5 态 → `zones` + 地图脉搏点 | 派生 §3.9；`PulseView.zones` 7 区 `{st,v}`；`chart.js` 的 `st.pulse`（m10 §4.2）；全屏页街区表数据行（P1 版式归 m10） | `src/citypulse.js`、`main.js:260-275` `drawTeleMap`、`chart.js` | CDP：`__RSB.pulse().zones` 7 键；地图 7 个脉搏点（m10 断言） |
| P0-7 | 既有动词挂钩 | 洗阵列（已有，自动）；`给温室的第一场雨` 完成 +25 水 +5 信任；修泄漏 +8 信任；首次并网 +5/+10 | `main.js:2256-2285` / `deliveries` 消费处 / `main.js:1069-1086` | 跑一次 `deliveries[0]` → `pulse.water` 恰好 +25 |
| P0-8 | 班次结算卡 | Sol 边界 toast + 卡片（score/grade/min/end/trustΔ） | `ui.js` + `main.js:2108` | 900 s 脚本后出现 2 次结算；`rsb.pulse.log.v1` 2 条 |
| P0-9 | 回归脚本与 dev API | `__RSB.pulse()`（返回 `PulseView`）、`__RSB.pulseStep(n)`、`__RSB.setPulse(patch)`；`tools/sol/pulse.mjs` | `main.js:2891+`、`tools/sol/pulse.mjs` | 脚本输出 §4.5 四分支表并断言 |

### 8.3 P1（切片打磨 / Act I，第 3–6 周，10 人日 = CP-08…13）
- **V2G**：通电光台长按 `E` 1.2 s 开关（`pulse.v2g`，离开断开）→ 验收：同 G 场景 `water min` 64.9 vs 61.3（§4.1 H）。
- **限电顺序 `Q`**（3 预设）→ 验收：`order=1` 时 habitat s3 系数 0、水下降提前但热不掉。
- **EV-05 加热器故障**（180 s，−0.15/s）与 **EV-08 通讯降载**（预报 ±30 s）。
- **城区状态机 5 态** 上屏/上街区：`PulseView.zones` → m10 的 `#pulse` 街区行 + 地图脉搏点；rig 材质脉冲（复用 `main.js:1106-1129`）、3 个新音效（`audio.js:8-15`）。
- **City Pulse 全屏页**（m10 的 P1，6 周）：5 量表 24h 折线、街区 7 行（状态/负载/事件/恢复 ETA）、最近 5 条事件日志；只读。
- **7 张 Act I 班次卡** + 4 条预报模板 + 7 城区×3 态电台句（`citypulse.data.js`）。
- **信任阈值钩子**：≥60 广播/电台、<40 静默（与叙事 m8 对接，接口只暴露 `trust.city`/`sol`）。

### 8.4 P2（Act II–III，第 7–12 周，8 人日 = CP-14…16）
- 21 Sol 全量班次卡与事件表；三幕乘数（Act II 风暴频率 ×1.5、工业需求 +10%；Act III `launch` 门禁 +0.40 pu 预备负荷）；三结局判定（信任/氧/热门槛）；
- 分区 trust 驱动来信/广播解锁；`rsb.pulse.log.v1` 21 条进「城市记忆」页；
- 性能与平衡回归：全 21 Sol 自动跑（`tools/sol/pulse.mjs --sols 21`）无 `shedLevel 3`、无 `water=0` 的不可胜局。

### 8.5 切片验收阈值（City Pulse 侧，可直接写进总切片关卡）
**A. 数值断言（`tools/sol/pulse.mjs`，容差 ±1 分 / ±0.5 点）**
| 断言 | 期望 |
|---|---|
| idle 两 Sol score | 51 → 48（§4.5） |
| clean3+送水 | 58 → 61，且 Sol+1 `maxlvl 2` |
| clean6 only | 60 → 67，Sol+1 `maxlvl 0` |
| **clean6+送水（满分路径）** | **64 → 72，Sol+1 `maxlvl 0`，water 96.4** |
| clean 稳态 | bank min 33.9% / 黄昏 100%，`shedLevel 0`，净 +57.3 pu·s/Sol |
| 安全线 | dusk 66% → 无 shed；65% → L1；64% → L2（§4.2） |
| 洗阵列边际 | 每洗 1 个 +9.8 pp 黄昏蓄电（§4.3） |

**B. 浏览器断言（CDP，`__RSB.pulse()` + DOM）**
1. `fixture → pulseStep(1200)`（`dayLength=300` 口径）：`pulse.bank/BANK_CAP = 0.697 ± 0.005`（洗 6 个 60 s 路径），`pulse.water` 在送水前为 62.4、送水后 87.4；
2. `__RSB.pulse()` 返回 m10 的 `PulseView`（`gauges` 5 键、`zones` 7 键、`worst/sig/at`）；跨档后 `body.pulse-alert`=true；`#pulse` 折叠 156×22、展开 250×150（m10 验收脚本）；
3. 按住 `Tab` → m10 的 `PULSE_OVERLAY`（只读）；`Esc/B` 返回；打开时 `campaignTime` 不推进；电行 `st` 在 `shedLevel 0` 时恒为 `ok`（clean 稳态黎明 33.9% 不红闪）；
4. 回归：`tools/sol/drive.mjs`（主线）、`tools/sol/extras.mjs`（v2 旧档）、`tools/sol/windows.mjs`（存档往返）**全过**。

**C. 人（5–8 人盲测，切片 m1 主持；City Pulse 只占 3 题）**
- Q1「现在最该做的一件事是什么？」→ 说出「洗阵列 / 送水 / 恢复工业」之一 **≥70%**；
- Q2「刚发生了什么、你从哪看出来的？」→ 至少说出 1 个 UI/音频信号 **≥70%**；
- Q3「这城市像活着吗（1–5）」→ 均分 **≥3.8**；若 <3.2，砍到 3 量表（见 §10 回落）。

---

## 9. 分阶段交付与任务清单（S/M/L + 人日 + DoD + 测试）

> 规模：S ≤ 1 人日；M = 2–3 人日；L = 4–8 人日。**人日 = 1 名熟悉本仓库的工程师 1 个工作日**。依赖列写任务 ID。

### 9.1 任务表
| ID | 任务 | 主要文件（只读→改造/新增） | 规模 | 人日 | 依赖 | DoD / 测试方式 |
|---|---|---|---|---:|---|---|
| CP-00 | 常量表 + 纯函数 `stepPulse` + `citypulse.js` 骨架 | 新增 `src/citypulse.js` | M | 2.0 | — | `node tools/sol/pulse.mjs` 的 A/B/D/F/G/H/I 场景 ±0.5 |
| CP-01 | 4 Hz 累加器 + 冻结规则 + Sol 进位结算 | `main.js:2090-2110` | S | 0.5 | CP-00 | `__RSB.pulseStep(1200)` 得 §4.5 数值；`race` 中不推进 |
| CP-02 | 存档 `pulse` 字段 + `hydratePulse` + 旧档兼容 | `main.js:524-568`、`expedition.js:22-28` | S | 1.0 | CP-00 | `extras.mjs` 旧 v2 夹具 load 成功；存读往返 `deepEqual` |
| CP-03 | `CityPulse.view()` → m10 `PulseView` + `#pulse` 心电/展开接线（含 10 s 环、cause 表、电特判） | `src/citypulse.js`、`src/ui/hmi.js`（m10）、`main.js:2669-2687` | M | 2.0 | CP-00 | CDP：`__RSB.pulse()` 5 键 0..1；跨档 `body.pulse-alert`；展开 6 s；`#pulse` 折叠 156×22 |
| CP-04 | 城区 5 态 → `zones` + 地图脉搏点 + 全屏页数据行 | `src/citypulse.js`、`main.js:260-275` `drawTeleMap`、`chart.js`（m10 `st.pulse`）、全屏页（m10 版式） | M | 2.0 | CP-03 | CDP：`__RSB.pulse().zones` 7 键；地图 7 脉搏点；状态迁移只在边沿写 `at` |
| CP-05 | 既有动词挂钩：送水 +25 / 泄漏 +8 / 并网 +5,+10 / 合同信任 | `main.js:1069-1086, 2219-2232, 2256-2285`、`deliveries` 消费点 | M | 1.5 | CP-00 | 每触发一次 → `__RSB.pulse()` 差值与表一致 |
| CP-06 | 班次结算卡 + `rsb.pulse.log.v1` | `ui.js`、`main.js:2108` | S | 1.0 | CP-01 | 900 s 脚本 → 2 条日志；卡片字段齐全 |
| CP-07 | `tools/sol/pulse.mjs` 数值回归 + `__RSB.pulse*` dev API | `tools/sol/pulse.mjs`、`main.js:2891+` | S | 1.0 | CP-00 | 脚本退码 0；改一个常量会红 |
| CP-08 | 城区 5 态派生 + 街区视觉（rig 材质脉冲/暗灯）+ 3 音效 | `citypulse.js`、`main.js:1106-1129`、`audio.js:8-15` | M | 2.0 | CP-03 | 截 5 态对照帧；`audio` 监听断言 |
| CP-09 | V2G（通电光台长按 E 1.2 s）+ `__RSB` 断言 | `main.js` 交互段、`citypulse.js` | S | 1.0 | CP-00, CP-05 | H 场景：water min 64.9 vs 61.3 |
| CP-10 | 限电优先级 `Q`（3 预设，P1 全屏页内） | `citypulse.js`、m10 全屏页 | S | 1.0 | CP-04 | `order=1` 时 habitat s3=0，水更早降、热不降 |
| CP-11 | EV-05 加热器故障 + EV-08 通讯降载（含抢修 E 动作） | `citypulse.js`、`main.js` 交互段 | M | 2.0 | CP-08 | 注入事件 → 热 −0.15/s ±0.005；预报不确定度 ±30 s |
| CP-12 | 7 张 Act I 班次卡 + 4 预报模板 + 城区电台句（中英） | 新增 `src/citypulse.data.js`、`i18n` | M | 3.0 | CP-06 | 7 Sol 自动跑；所有串中英非空、无截断（hud-audit-probe） |
| CP-13 | 信任阈值钩子（≥60 广播 / <40 静默 / ≥70 结局） | `citypulse.js` 导出、叙事 m8 消费 | S | 1.0 | CP-06 | 单元测试：trust=59/60/39/70 四边界 |
| CP-14 | Act II–III 21 Sol 数据 + 三幕乘数 + 结局三变体判定 | `citypulse.data.js`、`citypulse.js` | L | 6.0 | CP-12, CP-13 | `pulse.mjs --sols 21`：无 `shedLevel 3`、无 `water=0` 死局；三结局皆可达 |
| CP-15 | 平衡与性能回归（4 Hz 成本、HUD 4 Hz、蒙太奇 60 s 长跑） | 测试 | S | 1.5 | CP-14 | 帧成本 delta <0.2 ms；无 GC 尖峰（allocation 0）；`cdp-frame-cost` 对比 |
| CP-16 | 文档与交接（合并进 `docs/GDD`、`docs/SLICE`） | docs | S | 0.5 | 全部 | 本文件 §0–§7 合入 GDD；§8 合入切片计划 |

**人日汇总**：P0（CP-00…07 + 03/04/05 属于 P0 的核心）= 2+0.5+1+2+2+1.5+1+1 = **11.0 人日**（1 名程序 2 周多一点；若 2 人并行可压到 1 周：CP-03/04 给前端、CP-00/01/02/05 给主程）。
P1 = CP-08…13 = **10.0 人日**；P2 = CP-14…16 = **8.0 人日**；总计 **29 人日**（不含叙事 m8 / Living Storm m6 / UI m10 / 切片 m1 的配套）。

### 9.2 2 周 / 6 周 / 12 周排期
| 周 | 目标（gate） | 任务 | Gate 放行标准（可测） |
|---|---|---|---|
| **W1** | 模型 + 接线 | CP-00, CP-01, CP-02, CP-07 | `pulse.mjs` 全场景绿；旧存档夹具全过；`__RSB.pulse()` 可读 |
| **W2** | 切片可玩 | CP-03, CP-04, CP-05, CP-06 | §8.5 A + B 全绿；盲测 Q1 ≥70% |
| **W3–4** | 状态机 + 反馈 | CP-08, CP-09 | 5 态对照帧；V2G 数值符合 H；无新 draw call |
| **W5–6** | Act I 内容 | CP-10, CP-11, CP-12 | 7 Sol 自动跑通；中英无截断；电台句播报不刷屏 |
| **W7–9** | Act II | CP-13 + CP-14 前半 | 14 Sol 自动跑通；信任阈值 4 边界单测绿 |
| **W10–12** | Act III + 结局 + 回归 | CP-14 后半, CP-15, CP-16 | 21 Sol 三结局皆可达；`drive.mjs/extras.mjs/windows.mjs` 全绿；帧成本 delta <0.2 ms |

### 9.3 需要主协调者裁决的接口（其他方向的接缝）
1. **Living Storm（m6）**：City Pulse 只依赖 `StormField` 的 4 个签名：`outlook(focus)`、`local(x,z)`、`phase`、`timeToClear()`（`storm.js:191/340/45/149`）。若 Living Storm 改成移动实体，保持这 4 个返回形状即可。
2. **切片（m1）**：切片 fixture 采用 §8.1；beat sheet 中把「黎明 bank=0 → 洗 6 阵列（60 s 竞速）→ 送水 +25 → 黄昏 68.6% → 夜无限电 → Sol 结算 72」作为中段 5 分钟；与 m1 的 0–15 分钟表对齐。
3. **美术 m14 / 技术 m13**：City Pulse 切片内 **0 新模型、0 新 draw call、0 新 render target**；只用 DOM + 现有材质改色。若技术方向决定换渲染架构，`src/citypulse.js` 的纯函数不受影响。
4. **叙事（m8）**：结局/来信/广播只读 `pulse.trust.city`、`pulse.sol`、`rsb.pulse.log.v1`；不反向写 `pulse`（除一次性事件表）。
5. **UI/UX（m10，已验收）**：§5 已按其 `report.md §4.1.3 / §7.2` 契约对齐——DOM `#pulse`、按住 `Tab`、`src/ui/hmi.js` 的 `PulseView` 与 `ok .60 / warn .35 / crit .15 / dead .15` 阈值；**UI 视觉以其为准，量表数值、机制惩罚线与 66% 安全线以本文 §3–§4 为准**（唯一要求的分支：电的 `st ← shedLevel`，见 §5.3）。
6. **已对齐的其它已验收方向**：
   - **m8 叙事**：Sol 387–407（21 班 = 3 幕×7 天）、战役 `dayLength 300→1200`、六封信 SOL 401–406 → 已并入 §3.13 / §3.11（`pulse.sol` = 叙事 Sol；信任阈值 60/40/70 与之挂钩）；切片 = Sol 388。
   - **m5 内容体量**：21 班 × 21 min = 525 min ≈ 8.75 h 主线；把 "CityPulse 长期" 计 **100 min 侧内容** → 本文件不重复计（§11.3-4）。
   - **m14 美术（已验收）**：City Pulse 切片 **0 新模型 / 0 新 draw call**，色板沿用 1.4 `RIG_*`；若其给出新 token 以其为准。
   - **m6 Living Storm**：本规格 §§3.12 的 4 个 `StormField` 签名是唯一耦合面（`outlook/local/phase/timeToClear`），其实现可自由替换。

---

## 10. 风险登记与反方（红队视角）

### 10.1 风险表（P0 = 会毁切片/返工；P1 = 伤体验；P2 = 远期）
| ID | 风险 | 概率 | 影响 | 触发信号（可观测） | 缓解 / 反方回应 | 等级 |
|---|---|---|---|---|---|---:|
| R1 | **五条量表变成「仪表盘保姆」**：玩家盯条不看路 | 中 | 高 | 盲测 Q1 <70%；试玩中 30 s 内看 HUD >4 次 | ① 平时只显示条，不弹字；② 每 Sol 只允许 1 次主动警告；③ 「黄昏安全线 66%」一句话把所有电学问压成 1 个数字；④ 驾驶中只有心电/6 s 展开，分解式只在按住 Tab 的全屏页（m10 契约） | P0 |
| R2 | **碰坏 1.4 已验证行为**：车电池/并网/拖回/`drive.mjs` | 中 | 高 | `drive.mjs`/`extras.mjs`/`windows.mjs` 红 | ① `grid.battery` 原样不动；② `pulse` 是**只增字段**，version 仍 2；③ 全部新逻辑在 `stepCityPulse`，`updateGrid` 一行不改；④ `pulse.frozen` 对 `save.complete` 旧档 | P0 |
| R3 | **数值过紧 → 新手必崩**：film 0.65 要洗满 6 个才过线，路程/操作不熟 | 中 | 高 | 盲测中位玩家 Sol+1 water <40 | ① Sol 0 grace（信任冻结、热损 ×0.5）；② 应急保温 `max(pf_hab,0.35)`；③ 66% 是仿真反解线，改 `RTG_BASE`/`BANK_CAP` 即可回调（§4.4）；④ 送水 +25 是「不洗也能活」的第二条路（clean3+送水 61 分） | P0 |
| R4 | **罐头感**：每天都是「洗 6 个 → 过夜」 | 中 | 中 | 试玩 3 Sol 后能预测下一 Sol | ① 12 张事件卡轮换（EV-05/08 等）；② 三幕乘数（风暴频率/工业需求/发射预备负荷）；③ 风暴风向不同 → 哪些阵列先脏不同（1.4 `stormField.local(x,z)` 自带指状分布）；④ 手写班次卡 21 张 | P1 |
| R5 | **USP 不足**：被说「就是 Frostpunk 资源条」 | 中 | 中 | 评审一句话否掉 | 回应：**你是一辆车，不是上帝**——没有俯视管理屏、没有暂停建造；每个控制点有坐标与按键（洗阵列 F、送水合同、修阀 E、V2G E、限电顺序 Q）；仪表是**后果**，不是玩具。把这一句写进 GDD 卖点 | P1 |
| R6 | **3A 现实性**：City Pulse 吃掉 29 人日却只加"系统"不加"时长" | 高 | 中 | 主协调者合并后总量超预算 | ① City Pulse 是**乘数**不是加法：0 新地图/0 新模型/0 新 draw call，让 1.4 的 246 m 圆盘多出 21 Sol 的系统化内容；② 明确不把它算进 8–10 h 主线时长（时长归内容体量 m5）；③ P2 可整段后置到 2.0 | P1 |
| R7 | **旧档/通关档被倒扣**：1.4 `complete:true` 的存档一进去就限电 | 中 | 中 | 载入通关档 `restoreRun` 后 `shedLevel>0` | `save.complete === true` → `pulse.frozen = true`（只显示不推进），直到「重新开始」 | P0 |
| R8 | **演示/门禁互相挡**：`?demo=launch`、`launchWindowHold` 被 EV-12 卡住 | 低 | 高 | `tools/sol/drive.mjs` 发射段红 / demo 截帧失败 | EV-12 只在 `campaignActive && !previewFlight` 生效；`skipMissions()`/demo 强制把 pulse 填满（`oxy=heat=100, shedLevel=0`）；`launchWindowHold` 原风暴/日落判断顺序不变 | P0 |
| R9 | **性能**：4 Hz 步进 + DOM 刷新拖帧 | 低 | 中 | `cdp-frame-cost` delta >0.2 ms 或 GC 尖峰 | 4 Hz O(60 flops)、零分配（复用 `view` 对象）、HUD 只沿用现有 4 Hz 节拍（`main.js:2669`）；不新增 `requestAnimationFrame`、不新增 3D 对象 | P1 |
| R10 | **无障碍**：色弱 / 800p / 手柄 / 触屏看不到/按不到 | 中 | 中 | hud-audit-probe 字号/溢出红；截屏去色后分不出档 | 按 m10 验收口径：CVD 调色板 `#56b4e9/#f0e442/#d55e00` + 形状码 `●▲◆✕` + 数字；按住 `Tab` / D-pad↓ / 点心电（`PULSE_OVERLAY`）；`#pulse` 折叠 0.33%、展开 3.65%/6 s；预算 `textPct ≤5 / panelPct ≤5 / cardedBox ≤3` | P1 |
| R11 | **信任系统空转**：加了信任但没后果，玩家不疼不痒 | 中 | 中 | 盲测问「信任有什么用」答不出 | P1 必须接 ≥2 条硬后果：≥60 居民自愿限电 −15% 需求、<40 合同奖励 −25% + 电台静默；P2 接结局。**未接后果前，信任条不上屏（P0 切片可只显示不结算）** | P1 |
| R12 | **经济通胀**：每 Sol `credits += 120` 把 1.4 的合同经济冲垮 | 低 | 低 | 合同奖励 < 班次奖励 | 班次奖励改为 **trust 向**为主，credits 只给 `≥80`（120 点）且 21 Sol 上限 2520（≈现有 4 个合同总价）；或走 `unlock()` 涂装（`garage.js:14`） | P2 |

### 10.2 P0 / P1 / P2 砍需求清单（一旦排期爆了，按这个顺序砍）
- **P0（绝不砍，砍了 City Pulse 不成立）**：4 Hz `stepPulse`；电（bank + 66% 安全线 + merit-order 限电）；水（工业掉电 −0.19/s）；送水 +25；HUD 5 条（哪怕只有数字无分解）；存档不破坏 1.4 回归；`tools/sol/pulse.mjs`。
- **P1（切片后砍）**：City Pulse 全屏页（只留 `#pulse` 心电+展开也能玩）；V2G；`Q` 限电顺序；EV-05/EV-08；城区 5 态视觉/音效；Act I 7 张班次卡（先用 1 张通用卡）。
- **P2（可整体后置 2.0/DLC）**：氧/热独立量表（可先折成水的系数、电的系数）；分区 trust 与结局；21 Sol 全量；`rsb.pulse.log.v1` 城市记忆页；班次 credits。

### 10.3 最坏情况回落方案（如果盲测不过 / 2 周做不完）
| 触发 | 回落 | 保留的卖点 |
|---|---|---|
| 切片只有 1 周 | **3 量表版**：电（bank + 66% 安全线 + L1/L2）、水（−0.19/s + 送水 +25）、信任（只做惩罚/奖励）；氧/热写死为「受电/水驱动」的常数项 | 仍满足「风暴 → 账单 → 白天还 → 夜里灯灭/亮」的主回路；1.4 的 F/并网/送水 3 个动词全用上 |
| 盲测 Q1 <70% 或 Q3 <3.2 | 删全屏页与 L3 降档；把 5 条压成 **1 条主数字 + 4 个状态点**（只亮不显示值）；保留 66% 安全线与水条 | 「城市是一台机器」仍看得见：灯、雾、报警、送水 |
| 数值过紧（中位 player 掉到 <25） | `RTG_BASE 0.20→0.30`、`BANK_CAP 420→480`、`WATER_ICE 0.20→0.24`；重跑 §4 表并改 66% 线 | 不改变结构与文档，只换 3 个常量 |
| 主协调者把 3A 缩回 2A/切片优先 | 只交 P0（11 人日）；City Pulse 作为「1.4 → 增强版」卖点写进 1.5，不进 3A 承诺 | 切片独立成篇，零沉没成本 |

### 10.4 反方陈词（先说结论：这些不是小事，必须写进 GDD 而不藏起来）
1. **「5 个量表不是创新，是标准配置。」** 对：Frostpunk/Surviving Mars 都有。差异只能在**控制方式是驾驶，不是俯视面板**，以及**每个数字都有坐标**。若这一点在 15 分钟切片里没被玩家感受到，City Pulse 就不配做支柱，只配做 HUD 细节。
2. **「内容体量不能靠一个模拟系统撑。」** 对：City Pulse 每小时只贡献「班次结算 + 事件插曲」，它把已有 246 m 地图上每一分钟的成本放大，但**不增加地图与任务数**。内容体量必须由内容体量 m5 的日历预算、世界地图 m12、合同生成 m7 共同承担；本文件不把它计入 8–10 h 主线时长。
3. **「29 人日做 Pillar 1 太便宜，说明做得浅。」** 便宜是因为 1.4 已经埋了三套真系统（并网、积尘、风暴场）。便宜不等于浅：只有一个固定步长纯函数、一张常量表、一个 DOM 条和一个结算卡；复杂度都花在**调参和验证**（§4 的 9 个场景、§8.5 的断言），而不是新引擎。
4. **「信任只是一个没有后果的虚荣指标。」** 这是最容易做砸的一处。规格里给了两条硬后果（≥60 削峰 15%、<40 奖励 −25%/电台静默）+ 结局门槛；如果 P1 做不完，按 §10.2 把信任条先藏起来，**不要上一个不痛不痒的条**。
5. **「你验证的都是你自己写的 Python 模型。」** 对：`citypulse_ref.py` 只证明**公式自洽与常量可复现**，不证明 3D 游戏里好玩。因此 §8.5 把「数值断言（脚本）」与「人（盲测）」分成两套阈值——后者没过，前者全绿也不算过。

---

## 11. 附录：交付物清单、复现与未决问题

### 11.1 本目录文件
| 文件 | 用途 |
|---|---|
| `CITY_PULSE_GDD.md` | 本文件（可直接拆：§0–§7、§10 进 `docs/GDD/CITY_PULSE.md`；§8–§9 进 `docs/SLICE/CITY_PULSE_PLAN.md`） |
| `citypulse_ref.py` | 参考实现：复刻 1.4 的 `dayF/nightF` 与日照/积尘公式，跑 §4 全部场景（纯 Python 标准库，确定性） |
| `citypulse_ref_output.txt` | 上述脚本的完整输出（本文所有数字的出处） |

### 11.2 复现
```bash
cd .ultramath/smy1hm2bk/m2
python3 citypulse_ref.py            # 全部场景表
python3 citypulse_ref.py | diff - citypulse_ref_output.txt   # 应无差异
```

### 11.3 仍待确认（交给主协调者 / 相关方向）
1. **键位以 m10 为准**：按住 `Tab` / D-pad↓ / 点心电 = `PULSE_OVERLAY`；`Esc/B` 返回；`Q`（限电顺序）只在 P1 全屏页内，若 UI 不接收则按 §10.2 砍掉（默认始终「均摊」）。
2. **`launch` 在 `launchArmed` 时 +0.40 pu**：本文把它放在 P1（切片不启用）。若切片（m1）要包含发射，请在 Sol 结算后把 `launch` 需求切到 +0.40 并重跑 §4.2 安全线（应上移约 4–6 点）。
3. **Living Storm（m6）移动实体** 若 `outlook()` 的 `in` 语义改变（例如返回不确定区间），EV-08 的 ±30 s 系数改为乘在该区间上；`storm.js:191-209` 的返回字段保持不变。
4. **内容体量（m5）与叙事（m8）**：按 m8 canon，3A 主线 = 前传周 Sol 387–407（21 班 × 1200 s = 7.0 h）；m5 的台账把「CityPulse 长期」计 100 min 侧内容。本文件不重复计这两笔，只声明 City Pulse 的 21 张班次结算卡与 12 张事件卡是其中**系统化**的那部分。
5. **叙事（m8）**：信任阈值 60/40/70 与三结局的具体文本挂钩由叙事 m8 定稿；本文件只固化 `trust.city` 的数值与门槛。
6. **数值首次落地后必须用真人盲测重标 `66%` 与 `WATER_ICE`**：`citypulse_ref.py` 里的 `_extra()` 是重标工具（改常量 → 重跑 → 读新安全线）。

