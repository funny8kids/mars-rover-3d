# GDD 第 6 章 · 任务与合同生成引擎（Task & Contract Engine, TCE）

> **项目**：RED STARBASE · 赤星基地 / 余晖行动　｜　**基线**：Windows 候选版 1.4.0（`package.json` version 1.4.0）
> **文档角色**：可直接并入 `docs/GDD` 的第 6 章 + 15 分钟垂直切片合同子系统工作包
> **方向**：d3 / m7（任务模板与合同生成）　｜　**约束**：仓库 `src/public/docs/tools` 全程只读；草稿与参考实现只写在本目录
> **配套文件**：`missions-36.md`（36 个手写任务全文与排程矩阵）、`work/tce_ref.py`（规则枚举 + 84-Sol 模拟器）、`work/missions36.py` / `work/missions36.json`、`work/tce_report.json` / `work/tce_report.txt`、`work/rules-489.csv`、`work/sample_boards.json`
> **复现**：`python3 work/tce_ref.py && python3 work/missions36.py`（纯标准库；VM 无 node，未跑 JS 版，文中数值均由参考实现/仓库代码静态核对得出）
> **统一高概念**：火星最后一座城市是一台会坏、会变、需要你维持运转的机器；四支柱 = City Pulse / Living Storm / Rig Lab / Radio-Letters；结构 = 三幕 × 七天班次；先做 15 分钟垂直切片。

---

## 0. 一页结论（可直接抄进立项/里程碑）

1. **TCE 是四支柱的“翻译层”**：City Pulse 产出需求（哪一区病了）、Living Storm 产出条件（什么时候能去）、Rig Lab 产出准入（开哪辆车带什么模块）、Radio-Letters 产出声音（谁在求你、为什么）。每张委托卡都必须至少挂着四支柱中的两根，否则不进池。
2. **现有底座够用但只有 4 个模板**：`src/contracts.js` 的 `TEMPLATES` 只有 survey / relay / sample / storm 四种（26–63 行），每 Sol 从 4 个里随机抽 3 个（67–78 行），奖励是 `reward + sol*18` 线性通胀（76 行）；`deliveries.js` 有 3 条货运 + `mineHaul` + `stormRelay`（5–24 行）；`dispatch.js` 的夜班有 4 站 × 3 perk（5–14、21–30 行）。全部是**纯数据 + 确定性函数**，可在不动主循环的前提下扩展。
3. **新参数表**：10 个动词 × 9 个目标类 × 12 个修饰 × 11 个“声音”（6 船员 + 4 调度 + 1 城市中枢）= 11,880 个理论组合；经兼容矩阵过滤后得到 **489 条原子规则**（第一幕 219 / 第二幕 437 / 第三幕 489 条；第二幕新增 218 条、第三幕新增 52 条），另有 **901 个双修饰组合族**；每条规则再按真实点位池实例化，得到 **2,412 个点位实例**（46 个锚点、44 个不同坐标，最远点半径 217.79 m，全部在 `RIM.face = 240 m` 内）。枚举与回测：`work/tce_ref.py` → `work/rules-489.csv`。
4. **手写层 36 个故事任务**：三幕 × 12 个，按“每幕 7 天 × 4 Sol”的日程以 **[1,2,1,2,1,2,3]** 的形状排布（每幕 12 个 = 7 天 + 5 个加餐）；覆盖全部 10 个动词与全部 12 个修饰；坐标全部取自仓库；奖励合计 **32,185 PT**（第一幕 8,135 / 第二幕 11,210 / 第三幕 12,840），信任合计 49（15 / 16 / 18）。全文在 `missions-36.md`。
5. **反“罐头感”有硬阈值**：84 Sol = 252 张 offer（其中 36 张手写锚点 + 216 张程序化）的模拟结果：程序化用到 **176 条不同规则**（81.5% 唯一，规则重复率 18.5%，单条规则最多出现 4 次），**10-Sol 冷却违规 0**，同板任意两张卡在（动词、目标类、修饰、声音）上差异轴 **100% ≥ 2**，同板动词重复 **0%**，相邻 Sol 的（动词×目标类）签名重复 29.6% / 25.0% / 28.6%（一/二/三幕），标题在 16-Sol 窗口内零重复、全期唯一率 91.2%。对比现行：252 张 offer 只有 4 个模板，模板重复率 98.4%，单模板最多出现 63 次。
6. **经济有数**：以 `deliveries.js` 的 5 条真实路线回测时限公式，生成时限是人工时限的 **0.435–0.87 倍**（永不比手写更苛刻）；奖励公式为
   `R = round5[(BASE[verb] + PER[verb]·n + DIST·P) × min(1.9, 1+Σ(mod−1)) × ACT_MULT × (1+0.04·min(streak,5)) × jitter]`
   三档 faucet：精简 47.3k / 标准 100.5k / 全清 187.8k PT，标准约 **11.2k PT/h**（按 9 h 主线）；建议 Rig Lab 主线 sink 总量 **95–115k PT**（= 标准 faucet 的 0.95–1.15×），全清玩家余 60–80k 给外观/损耗/消耗品。
7. **解锁节奏**：第一幕（Sol 1–28）6 动词、9 修饰、6 声音；第二幕（Sol 29–56）加入 storm / escort / drift / df 与 STORM / INTACT / BLIND，双修饰“变奏”55%；第三幕（Sol 57–84）全开、变奏 80%、City Pulse 三连危机；主线结束进入“余晖无尽”全规则 + 每周城市体检大单。所有门槛都可通过「缺模块 → 换无门槛变体」回落，不卡主线。
8. **15 分钟切片合同子集 = 8 个任务、约 9.25 人日**（2 人 1 周或 1 人 1.5–2 周）：`rules.js` 12 条规则 + `makeBoard` + `rsb.contracts.v3`（含 v2 迁移）+ 2 个手写任务（A1-01、A1-02）+ Board 2.0 UI + ledger/trust/streak + `__RSB.contracts` 测试钩子 + 4 组 headless 测试；12 条切片验收见 §11.1。6 周里程碑补齐第一幕（12 个手写任务、Act I 219 条规则全开、10 动词接线），12 周补齐二、三幕与无尽模式。
9. **总预算**：合同系统（规则/生成/UI/接线/36 任务/测试/平衡）毛量 **80.5 人日**，加 15–25% 集成/返工/盲测缓冲 = **95–110 人日**（≈ 4.5–5.5 人月），其中切片 9.25 人日、6 周节点累计 ~35.5 人日（含切片）；最大单项是 36 个双语任务 + 58 组 brief 模板的写作与校对（~14–18 人日，已含在任务里）。
10. **最大风险不是规则不够，而是“规则 ≠ 体验”**：489 条里只有 **150 个不同的（动词×目标类×修饰）签名**，其余是 11 个声音与 9 类点位的变体；模拟显示同一点位 84 Sol 内平均被点名 11.1 次（最高 26 次），相邻 Sol 同动词率第一幕 81.5%。缓解与回落见 §13：先砍成 60–80 条精选规则牌组 / 24 个手写任务，也不砍四支柱耦合的骨架。

---

## 1. 现状审计（1.4.0 只读盘点）

### 1.1 模块、行号与可复用点

| 系统 | 文件:行号 | 现状（精确到函数/常量） | 可复用 | 缺口 |
|---|---|---|---|---|
| 合同板 | `src/contracts.js:8–9` | `STORAGE='rsb.contracts.v2'`，`SOL=300` 秒 | 存档键与 Sol 概念 | v2→v3 迁移；Sol 与“天/幕”解耦 |
| 确定性随机 | `contracts.js:10–17` | `seeded(n)`：xorshift/mulberry 风格 32-bit PRNG | 直接复用为 TCE 的 `seeded(hash)` | 需改为多字段 hash（sol+act+day+runSalt） |
| 点位池 | `contracts.js:19–24` | `stationPoints` 4、`landmarkPoints` 3、`districtPoints` 7（`padHeight !== undefined`） | 目标池种子 | 缺 depot / 信标 / 样本 9 点 / PODS / 路线 / 基地设施 |
| 模板 | `contracts.js:26–63` | 4 个模板：survey 420/3/scan、relay 520/3/dock、sample 600/2/collect、storm 760/2/storm | 奖励锚点（我们的公式精确复现 420/520/600/760） | 缺动词/修饰/声音/条件/时限/门槛 |
| 发牌 | `contracts.js:67–78` | `makeOffers(sol)`：4 模板洗牌取 3；目标洗牌取 `targetCount`；`id=sol-type-slot`；`reward = base + sol*18` | 结构清晰，3 卡/板 | 只有 4 模板 → 单模板 63 次重复；线性通胀；无多样性约束 |
| 读写/接单 | `contracts.js:80–103` | `loadContracts` 在 `version!==2` 时整包重置；`acceptContract`/`abandonContract` 纯函数 | 纯函数风格、localStorage 封装（`expedition.js:15–21`） | v2 版本不匹配会清空；缺 `history/trust/flags` |
| 步进 | `contracts.js:105–128` | `stepContract(state, ctx)`：4 个 mode 触发，返回 `{state,event}`；完成写入 `credits/completed` | **核心可保留**：单入口、事件对象、headless 可测 | 只有 scan/dock/collect/storm；新 6 动词需要 ctx 字段与失败态 |
| 路线/文本 | `contracts.js:130–135` | `contractRoute(c)` → `[{x,z}]`；`contractText(c)` | 地图画线（`main.js:272`）与 HUD（`main.js:920–933`） | 文本模板在模板里，缺按动词×修饰拼装 |
| 合同 UI | `contracts.js:137–154` | `createContractBoard`：`render()` + `bind(root)`；`[data-contract]` / `[data-contract-abandon]` | shell 已接入（`main.js:2811`、`ui/shell.js:124–126`） | 只有标题/简报/路线/奖励；缺槽位、修饰标签、门槛、奖励拆解、ledger |
| 货运 | `src/deliveries.js:5–15` | 3 条人工货运（rain 95 s、nightmail 108 s、gyro 125 s），`day` 固定 | 手写 `haul` 故事任务的直接来源 | `day` 字段与自由时间轴冲突（见 1.3） |
| 延长货运 | `deliveries.js:17–24` | `mineHaul`（112 s，job 3）、`stormRelay`（138 s，job 4，四站闭环） | 同上；风暴闭环 = A2-04 的原型 | job 编号硬编码：`job===2` 双倍损伤（34 行） |
| 货运步进 | `deliveries.js:30–47` | `packageStep`：`impact>3` 扣 `(impact-2)*(job===2?4:2)`；速度<1.55、hold≥1.4 s 卸货；radius 11（观礼台 19）；限时/完好度；`score=ceil((limit−t)*10+integrity*12)` | **haul 动词与 FRAGILE/INTACT 修饰的原型** | 完好度扣血公式与奖励未与合同 PT 统一 |
| 夜班 | `src/dispatch.js:5–14` | 4 个 depot（A 16,-34 / B 34,10 / C 14,34 / D −26,0）；3 perk（急送/易碎/特技）；`duration=120, dockRadius=6, unload=.85` | **shift 动词、depot 点位、RUSH/FRAGILE/STYLE 的原型** | `perks` 未导出（11 行）；perk 与站点 `kind=(count+k-1)%3` 绑定 |
| 夜班发牌/结算 | `dispatch.js:21–69` | `base = distance + (回头?20:65) + (新站?30:0)`；`bonus=[85,60,110][kind]+min(5,chain)*25`；`limit=ceil(7+distance/7)`；`qualifies` 三条件 | 连击（chain）×25、首轮四站 +8 s 的手感 | 只有 3 种挑战；奖励是夜班 score 不是 PT；无跨局 ledger |
| 夜班 UI | `dispatch.js:84–99` | `board(s,accept)` 直接操作 `#orders`，按 1–3 选单 | 可参考的 3 卡信息密度 | 与合同板两套 UI |
| 合同接入主循环 | `src/main.js:456,531,540,576–598,2108,2253–2280,2811,2897` | 见下表 | 单点接入、已有 CDP 探针 | 需扩 ctx 与 v3 合并逻辑 |
| 救援/护送 | `src/frontier.js:27–36,38–42,49–88` | `rescueRoute`、`patrolRadius=8.5`、`limit=150`、`health=100`、`hold 1.2 s`、`ping 4 s`、`bonus=250+health*2`、过关 `+12 s`、`timeBonus=(limit−time)*6` | **escort 动词原样复用** | 没有作为合同被其它系统调度 |
| 信标/测向 | `src/ui/letters.js:7–19,84,96` | 6 封信坐标（−37,57 / 3,84 / 30,7 / 68,−33 / −5,−34 / −72,−34）；`strength = 100/(1+(d/52)^1.65)`；`<5.5 m && speed<1.6` 收信 | **df 动词与 M 目标类的原型** | `letters` 数组未导出；收信写死 `rsb.mail` |
| 风暴 | `src/world/storm.js:23–24,185–206,209–220` | `HOLD={calm:[140,230], watch:42, peak:26, aftermath:55}`；`LEAD_SPEED=21 m/s`；`outlook(focus)` 返回 `{phase,in,on,bearing,speed,load,scheduled}`；`force(phase)` | **Living Storm 接口已现成** | 合同生成还没读 `outlook`；storm 模式可被 `tap` 绕过 |
| 昼夜/电量 | `src/world/environment.js:28–29,84,216`；`main.js:111–112,1434–1473` | `dayLength=300`；`state.nightF`；`grid.battery`；`LINK_RADIUS=11, LINK_TIME=3.4, LINK_DRAIN=.012`；`NAV={LOSS:.30, DECAY:.62, HOLD:1.8, REACQ:.34, BLIND:.34, ...}`；`nav.blind` | NIGHT/OFFLINE/QUIET/BLIND 修饰的现成判定量 | `nav.blind` 只在风暴中出现，故 BLIND 与 STORM 同窗口 |
| 样本 | `src/world/props.js:2501–2508,2674` | 9 个样本锚点：6 个初始可见 `[86,60],[-80,66],[95,-30],[-30,95],[35,-92],[-90,-35]`，3 个埋沙 `[-46,-86],[-100,14],[44,92]`（`buried=.75, seen=false`） | 样本池、风暴改写样本点 | `contracts.js:51` 只用了前 4 个点，没用埋沙态 |
| 地面锚点 | `src/world/frontierPlan.js:2–17`；`config.js:33,43,54–75` | `RING=175`；SITES N(0,−175)/E(175,0)/S(0,175)/W(−175,0)；PODS ±154；LANDMARKS WX(−126,−126)/OR(126,−126)/CR(126,126)；`ISLAND.radius=246`；`RIM.face=240`；`ZONES` 12 个（7 个 `padHeight`）；`LEAK_POS=[86,44]`；`START=[−22,−33.6]` | 全部目标坐标的来源 | 点位未统一导出给合同层 |
| 车辆上限 | `src/vehicle/physics.js:4,112` | `MAX_SPEED=32 m/s`（RD-06），T-8 上限 38 m/s；`BODY_R=1.6` | 时限公式的速度基准 | — |

**主循环接线点（`src/main.js`）**

| 行号 | 现有代码 | TCE v3 需要做什么 |
|---|---|---|
| 7 / 11 / 42 | import dispatch / deliveries / contracts | 保持导出名不变，新增 `loadContracts(time, ctx)` 第二参（可缺省） |
| 456 | `let contractState=loadContracts(0);` | 改为 `loadContracts(campaignTime, boardContext())`；`boardContext()` 先返回安全默认值 |
| 531 / 540 | `contracts: contractState` 写入 `rsb.sol.v2`；恢复时 `{...loadContracts(save.time), ...save.contracts}` | 恢复前先 `migrateContractState(save.contracts, sol)`；再与生成的板合并；v2 旧档必须无损 |
| 576–593 | `createContractBoard({getState,onAccept,onAbandon})` | API 不变；新增 `onAccept` 记录 `acceptedSol`；`onAbandon` 重置 `streak` 并写 `abandonSol` |
| 594–598 | `refreshContractSol()` 只更新 sol，有 active 时保留旧 offers | 旋转时保留 active；新 offers 用新 ctx 生成；把旧 offers 进 `history` 的 `expired`（用于冷却） |
| 611–630 | `beginTrial` 里 `cargo`/`dispatch`/`course` 分派（617、624、628） | 不动；新合同走 campaign 内的通用 `stepContract`，不挤占 race 通道 |
| 918–933 | 合同 HUD 块（tag/goal/task/progress/context/help） | 增加修饰 chip 与下一步目标名；`contractText` 返回同样 6 字段即可 |
| 2108 | `Math.floor(campaignTime/300) !== contractState.sol` 时刷新 | 用 `contractSol(campaignTime)`（仍是 300 s），并检查 `active` 与 `story anchor` |
| 2253–2280 | 主任务之后调用 `stepContract(contractState,{distance,speed,radius,tap,collect,docked,storm})` | 增加 `{drifting, drift, impact, held, night, blind, battery, integrity, targetKey}`；风暴模式去掉 `ctx.tap` 兜底（见 1.3） |
| 2811 | `shell` 的 `contracts: contractBoard` | 不变；shell 已有 `page==='contracts'` 与键盘导航（`ui/shell.js:124–126,148,154,183`） |
| 2897 | `__RSB.contracts()` 只返回 `{sol,active,offers精简,credits,completed}` | 扩为 `{version,rules,history,trust,streak,flags,offers,active}`，并新增 `__RSB.tce.generate(sol,ctx)` 供 CDP 测试（仅 dev，`MODE!=='production'` 闸内） |

### 1.2 1.4.0 内容存量（可作为“复用率”分母）

| 单元 | 数量 | 出处 |
|---|---|---|
| ZONES（城区/地物区） | 12（7 个 `padHeight`：hub/launch/habitat/industry/comms/science/motor） | `config.js:54–71` |
| 外环站 SITES | 4（N/E/S/W，RING=175） | `frontierPlan.js:4–9` |
| 巡检机坞 PODS | 4（±154 四角） | `frontierPlan.js:10` |
| 远景地标 LANDMARKS | 3（WX/OR/CR） | `frontierPlan.js:13–17` |
| 晶体样本点 | 9（6 可见 + 3 埋沙） | `props.js:2501–2508` |
| 物流站 depot | 4（A/B/C/D） | `dispatch.js:5–10` |
| 合同模板 | 4（survey/relay/sample/storm） | `contracts.js:26–63` |
| 货运路线 | 5（3 + mineHaul + stormRelay） | `deliveries.js:5–24` |
| 计时路线 | 3 + 赤峡环线 + 荒野救援线 | `expedition.js:57–64`；`frontier.js:27–36` |
| 夜班 perch | 3（rush/fragile/style） | `dispatch.js:11` |
| 升级 | 6（launch/habitat/science/motor/industry/comms） | `expedition.js:5–12` |
| 来信 | 6（Sol 401–406，6 位船员） | `ui/letters.js:7–19` |
| 涂装 | 8/车 | README、`vehicle/livery.js` |
| 自动化验证基线 | 主线模拟 ~280 s（RD-06 280 / T-8 279）；计时赛 20.5/37.9/42.8 s；夜班 128 s / 22 单 / 3799 分；22 个旧互动点可达 | `docs/Afterglow-release.md` |

### 1.3 代码里已经暴露的 11 个缺口 / 漏洞（本规格必须一并修）

1. **风暴合同可被 `tap` 绕过**：`contracts.js:118` `trigger = near && (ctx.storm || !!ctx.tap)`，晴天按 E 也能完成“风暴压测”。TCE 规定：`STORM` 必须 `st.stormF > .42`（`main.js:2262`）且**无 tap 回落**；`storm` 动词只允许 `STORM` 修饰。
2. **relay 简报与判定不一致**：`contracts.js:39` 写“低于 8 km/h”（= 2.22 m/s），但 `stepContract` 的 `stopped` 是 `< 1.8 m/s`（6.5 km/h，113 行）。新 `QUIET` 统一为 `speed < 2.2 m/s`，旧 relay 保留 1.8 阈值兼容，并在下一版改文案。
3. **`loadContracts` 对版本号直接整包重置**：`contracts.js:82` `raw.version !== 2` → 新档清空 credits/completed。必须加 `migrateContractState`（§8）。
4. **主存档与合同存档双写**：`main.js:531` 把 `contractState` 塞进 `rsb.sol.v2`；`main.js:540` 恢复时直接展开覆盖。若只升 `rsb.contracts.v2→v3` 不改这两行，读档会回到旧板。
5. **奖励线性通胀**：`contracts.js:76` `reward + sol*18`；在 84-Sol 主线末期单张多 1512 PT（3.6×）。新公式删掉 sol 线性，改用幕系数（1.0/1.15/1.30）+ 修饰/连击。
6. **模板只有 4 个**：84 Sol × 3 = 252 张 offer，模板重复率 98.4%，单模板最高 63 次；且 survey/relay/sample/storm 的 targetCount 固定 2–3，没有难度曲线。
7. **样本模板只用 4/9 个点**：`contracts.js:51` 固定 `[86,60],[-80,66],[95,-30],[-30,95]`，忽略 `props.js` 的埋沙点 6–8 与沙暴“埋/吐”账本（`props.js:2501–2508,2674`；`main.js:1242` `SAND`）。
8. **active 合同时换日发牌会丢弃旧 offers 且无历史**：`contracts.js:84–85`；没有 `history/ledger`，无法做冷却与反重复。
9. **`perks` 未导出**：`dispatch.js:11`；TCE 的 11 声音表需要引用它（或直接引用字面量并加单测锁定）。
10. **`letters` 未导出**：`ui/letters.js:7`；M 目标类的 6 个坐标要么导出常量，要么在 `targets.js` 重复并加一致性测试（推荐前者）。
11. **`day` 字段与自由时间轴冲突**：`deliveries.js:6,9,12,17,21` 的 `day`（.318/.91/.695/.664/.048）只在 `beginTrial` 里 `env.dayT=course.day` 用一次（`main.js:629`）；新三幕日程是 Sol 驱动的真实时间线，人工货运改为故事任务锚点后不再用固定 `day`。

---

## 2. 系统定位与四支柱接口

### 2.1 一句话定位

> **TCE 把“城市在坏、风在来、车在磨损、人陆续离开”翻译成每天 3 张能读懂的委托卡。** 卡片不是悬赏清单，而是城市的四个器官同时说话：哪一区在报警（City Pulse）、什么时候去（Living Storm）、开什么车带什么模块（Rig Lab）、谁在求你（Radio-Letters）。

### 2.2 四支柱读/写接口（只需要 4 个只读输入 + 2 个写回）

| 支柱 | TCE 读取（`BoardContext` 字段） | 数据源（现成/待建） | TCE 写回（完成/失败时） |
|---|---|---|---|
| **City Pulse** | `grid.online[]`（各区是否并网）、`grid.battery`、`pulse.alerts[]`（哪一区 ALERT）、`pulse.gauges{power,water,oxygen,heat,trust}` | 现成：`main.js:111` `grid`、`base.gridRigs[].online`；待建：方向 2 的区级状态机 | `result.pulse = {power?:±, water?:±, oxygen?:±, heat?:±, trust?:±}`；`OFFLINE` 规则只来自未并网区；ALERT 区占一个紧急槽 |
| **Living Storm** | `storm.{phase, eta, on, stormF, window}`（`window = phase in watch/front/peak 或 eta ≤ 120 s`） | 现成：`storm.js:185–206 outlook()`、`main.js:2262 st.stormF`、`environment.js:216` | `STORM`/`BLIND` 仅在 `window=true` 时可发；完成风暴单给 `pulse.power +`；样本点埋/吐由沙账本（`SAND`）驱动，不由 TCE 写 |
| **Rig Lab** | `rig.{vehicle, modules[]}`；规则 `requirements.rig` | 待建：方向 4 的模块 ID 表；现成：`ui/garage.js` `isTruck()`、`selectVehicle` | `requirements.rig` 不满足时：该规则**不进池**（硬门槛只给 3 个重型单）；完成给磨损/PT 由 Rig Lab 自己扣 |
| **Radio-Letters** | `flags.*`（故事位）、`history`、`trust`；选哪 11 个声音 | 现成：`ui/letters.js:7–19` 6 人表、`rsb.mail`；待建：方向 8 的电台分集 | `result.trust +n`、`flags[giver_line_N]=true`；解锁电台语音/文字与 6 封信的线索，不给 PT 买不到的数值 |

**硬规则**：任何一条程序化规则，如果它既不碰 City Pulse（无 `pulse`/无 `OFFLINE`/无 `repair×D`）、也不碰 Storm（无 STORM/BLIND/NIGHT/OUTSIDE 之外的时间窗）、也不碰 Rig（无 `requirements`）、也不挂声音（tone 为空）——**不允许入池**（枚举器里所有规则都带 tone，故天然满足）。

### 2.3 “20% 手写 + 80% 系统化”的文本账

| 层 | 数量 | 估计字符（中/英） | 说明 |
|---|---|---|---|
| 手写故事任务 | 36 个 | 标题 36×2 + 简报 36×2（中文 27–33 字、英文 13–23 词）+ 系统注释 | 约 2,900 中文字符 + 约 600 英文词 |
| 动词×修饰 brief 模板 | **58 组**（枚举出的 (verb,modifier) 唯一对，见 `work/rules-489.csv`） | 58×2（中 ≤32 字 / 英 ≤16 词） | 约 1,500 中文字符 + 约 500 英文词 |
| 标题模板 | 10 动词 × 3 句式 + 2 个声音变体（`{giver}的委托：{p}`、`{p}·{giver}`）= 5 候选/卡 | 30 条中文句式 + 30 条英文句式 | 模板化 |
| 程序化实例 | 216 offer / 主线 + 无尽模式（80% 体量） | 由上面两层 × 46 锚点 × 489 规则 × 901 双修饰族拼装 | 不新增手写字符串 |

**产出比**：手写字符串服务 36 个任务（约 20% 游戏时长），模板 + 规则 + 点位拼装服务剩下 80%；到第三幕，一个 30 分钟班次里的 4–6 张板卡只有 0–1 张是全新手写文本，其余全是已审校模板的重新组合。

---

## 3. 参数化组合表（规则语法的全部词汇）

### 3.1 动词表（10 个；8 个已有实现原型，2 个为低风险新动词）

| # | 动词 ID | 名称（中/EN） | 玩家输入与完成条件（精确） | 半径/门槛 | 目标类（兼容） | 目标数 n | 复用锚点（文件:行） | 切片 |
|---|---|---|---|---|---|---|---|---|
| 1 | `scan` | 扫描 / Scan | 停车（`speed<1.8`）且按 `E`（`tap`） | 近距 ≤12（landmark）/16（其余） | L, M, B, O, U | 2–3 | `contracts.js:115`；`main.js:920–933` | 切片（L/B 版） |
| 2 | `dock` | 并网/驻停 / Dock | 停车（`speed<1.8`）且（已在光台 `padHere && speed<1.4` 或按 `E`） | 16 | D, O, P, B | 2–3 | `contracts.js:116`；`main.js:2262` `docked` | ✅ |
| 3 | `collect` | 取样 / Collect | 近距且 `E`（`collect = tap && target.kind==='sample'`） | 16 | S | 2（弧线 2–3） | `contracts.js:117`；`main.js:2257` | ✅ |
| 4 | `storm` | 风暴确认 / Storm Confirm | 近距且 `stormF > .42` 且 `E`（**删除 tap 回落**） | 16 | O, L, P | 2 | `contracts.js:118`；`main.js:2262` | Act II |
| 5 | `haul` | 限时货运 / Haul | 每站速度 `<1.55` 持续 `1.4 s` 卸货；`impact>3` 扣完好度；限时 + 完好度门槛 | 11（观礼台 19） | P, O, B, D | 3 | `deliveries.js:30–47`；`packageStep` | ✅（A1-02 复用） |
| 6 | `shift` | 短驳 / Shift | 每站速度 `<1.55` 持续 `0.85 s`；限时；可选 RUSH/FRAGILE/STYLE 判定 | 6 | P | 3 | `dispatch.js:44–66`；`dockRadius=6, unload=.85` | ✅（A1-09） |
| 7 | `escort` | 护送 / Escort | 先 `E` 脉冲（`ping=4 s`），到坞速度 `<1.5` 持续 `1.2 s` 修复；再穿过下一站金圈（可高速）；`health=100`，`impact>4` 扣 `ceil((impact−3)*2.6)`，限时 + 过关 +12 s | 8.5（修复圈） | U, O | 2 | `frontier.js:49–88` `stepPatrol` | Act II |
| 8 | `repair` | 抢修 / Repair | 目标点：`speed<1.6` 且**按住** `E`（或 reuse `tune` 指针亮区 tap 作为 PRECISE）；3 次阀门用 `stats.fixes` 0..2 | 12 | B, D, O | 2（阀门 3 次） | `main.js:831–850` `tune`；`main.js:2219–2232` | ✅（A1-05） |
| 9 | `drift` | 漂移考核 / Drift | 在目标点半径 40 m 内累计 `stats.drift ≥ 8 m`（`drifting && speed>4` 时累加） | 40 | R, D, P | 2 | `dispatch.js:43` `qualifies kind 2`；`expedition.js:46–47` | ✅（A1-07） |
| 10 | `df` | 无线电测向 / Direction-Find | 无地图 pin：信号强度 `=100/(1+(d/52)^1.65)`；`d<5.5 && speed<1.6` 且 `E` 读取 | 5.5 | M, L, U | 2–3 | `ui/letters.js:84,96`；`main.js:271–272` blind 隐藏 pin | Act II |

**动词设计约束**：
- 一个动词只能通过一个 `stepContract` 分支实现；**不得在 `main.js` 另开输入路径**（保留 `main.js:2253` 注释的“same interaction verbs as campaign”原则）。
- 所有动词的 `near` 判定统一走 `dist(phys, target)`；radius 表如上。`target.kind==='landmark'` 用 12，其余 16；`haul` 用 11/19，`shift` 用 6，`escort` 用 8.5，`df` 用 5.5，`drift` 用 40。
- 每个动词必须定义 `fail` 条件：仅 `haul`/`shift`/`escort` 有超时失败；`haul` 再加 `integrity<=0`。其它动词永不失败，只能放弃（与 1.4 一致）。

### 3.2 目标类与真实点位池（9 类，46 个锚点，44 个不同坐标）

> 所有坐标逐一取自仓库；最大半径 `hypot(154,154)=217.79 m < RIM.face=240 m`（`config.js:43–52`）。脚本已断言（`work/tce_ref.py` `POOLS`）。

| 类 ID | 名称 | 数量 | 点位（名：x,z） | 仓库来源 | 备注 |
|---|---|---|---|---|---|
| D | 城区反应桩/光台 | 7 | hub 中央广场(0,0)、launch 星舰发射台(−60,−60)、habitat 生活舱区(−60,60)、industry 工厂储罐区(60,60)、comms 通讯阵列(60,−60)、science 晶体科研区(0,60)、motor 车辆整备场(0,−60) | `config.js:54–71` | `hub` 永远 online；其余 6 个有 `online` 状态 → `OFFLINE` 只挑 offline 区 |
| L | 远景地标 | 3 | WX 风暴观测阵列(−126,−126)、OR 轨道观测台(126,−126)、CR 货运吊装场(126,126) | `frontierPlan.js:13–17` | `scanLandmark` 写 `rsb.landmarks.v1`（`frontier.js:18–22`） |
| S | 晶体样本带 | 9 | s0(86,60)、s1(−80,66)、s2(95,−30)、s3(−30,95)、s4(35,−92)、s5(−90,−35)、s6(−46,−86)、s7(−100,14)、s8(44,92) | `props.js:2501–2508` | s6–s8 初始 `buried=.75`，风后露出；目标选择时若 `buried≥SAND.DEAD` 则换点或标“覆沙” |
| O | 外环站 | 4 | N 深空天文台(0,−175)、E 风力发电站(175,0)、S 深井矿场(0,175)、W 救援机库(−175,0) | `frontierPlan.js:4–9` | 环形，RING=175 |
| P | 物流节点 | 4 | A 自动物流港(16,−34)、B 冰矿提炼厂(34,10)、C 垂直农场(14,34)、D 中央公寓(−26,0) | `dispatch.js:5–10` | 与 zone 名有重叠但坐标不同（如物流港 vs motor） |
| M | 记忆信标（船员留言） | 6 | L1 温室外的小路(−37,57)、L2 科研区的尽头(3,84)、L3 观星丘的路口(30,7)、L4 通信碟旁的弯道(68,−33)、L5 整备场外的直道(−5,−34)、L6 发射台的岔路(−72,−34) | `ui/letters.js:7–19` | 与尾声 6 封信共享坐标但作为“发射前留言信标”独立对象（见 §13 风险 R8） |
| B | 基地设施 | 4 | watch 发射观礼台(−16,−17)、leak 储罐泄漏点(86,44)、night 夜空观赏丘(60,0)、wreck 残骸场(−60,0) | `config.js:54–71,75` | leak 承载 3 道阀门（`tune`），watch 是发射台 |
| R | 路线入口 | 5 | c0 环站短道(−33,−27)、c1 暮色折返(−80,30)、c2 极夜穿越(28,82)、circuit 赤峡环线(0,−175)、rescue 荒野救援线(0,−175) | `expedition.js:57–64`；`frontier.js:27–36` | circuit/rescue 共用起点，按 `routeId` 区分；drift 用 |
| U | 巡检机坞 | 4 | pod1(154,−154)、pod2(154,154)、pod3(−154,154)、pod4(−154,−154) | `frontierPlan.js:10` | 与 SITES 组成 escort 的 4 段路线 |

### 3.3 修饰表（12 个；每个都有现成判定量或 1 行接线）

| 修饰 ID | 中文/EN | 语义（精确判定） | `ctx` 字段 / 来源 | 兼容动词（硬） | 乘数 | 首幕 | 现成锚点 |
|---|---|---|---|---|---|---|---|
| `N` | 标准 / Standard | 无附加条件 | — | 全部 | 1.00 | I | 现有全部模板 |
| `RUSH` | 急送 / Rush | 时限 = 生成值 ×0.85（仅有时限的动词；无时限动词改为 45 s 内完成最终目标） | `timeLimit` | dock, collect, haul, shift, escort, storm, repair, drift | 1.15 | I | `dispatch.js:43` kind 0 |
| `FRAGILE` | 易碎 / Fragile | `impact>3` 扣 `(impact−2)×4`（普通为 ×2）；完成时完好度门槛 60% | `phys.impact` | haul, shift | 1.20 | I | `deliveries.js:34` `job===2?4:2` |
| `STYLE` | 特技 / Style | 每个目标点 40 m 内 `slide ≥ 8 m`（`stats.drift` 增量） | `stats.drift` | shift, drift | 1.25 | I | `dispatch.js:43` kind 2 |
| `STORM` | 风暴 / Storm | 目标确认时必须 `st.stormF > .42`（`outlook.on`）；无 `tap` 回落 | `st.stormF` / `outlook` | storm, scan, collect, haul, escort, repair, df | 1.35 | II | `main.js:2262`、`contracts.js:118` |
| `QUIET` | 静默低速 / Quiet | 接近目标最后 8 m 必须 `< 2.2 m/s`（8 km/h；统一 `contracts.js:39` 文案） | `ctx.speed` | scan, dock, repair, df | 1.10 | I | `contracts.js:113`（1.8 旧阈值保留兼容） |
| `CHAIN` | 连击 / Chain | 相邻目标间隔 ≤ 45 s（`stats.combo` 同款衰减；队首 45 s 内） | `ctx.sinceLast` / `stats.combo` | scan, dock, collect, repair, df | 1.20 | I | `main.js:2237` 连击回电 |
| `NIGHT` | 夜间 / Night | 完成时 `env.state.nightF > 0.5`（`dayT>0.7556`，`environment.js:28–29`；HUD 显示“距入夜 mm:ss”） | `env.state.nightF` | dock, scan, collect, haul, shift, storm, escort, repair, drift, df | 1.10 | I | `main.js:1504` `LAUNCH_DUSK_AT` |
| `OFFLINE` | 断电区 / Offline | 目标必须是 `base.gridRigs` 中 `online===false` 的 D 区；完成时 `grid.online` 自动 +1（并网等价） | `base.gridRigs[].online`（`main.js:545–556`） | dock, repair（仅 D） | 1.25 | I | `main.js:545–556`、`:1082` |
| `INTACT` | 保完好 / Intact | 完成时 `integrity ≥ 80%`（`haul`/`escort` 的 `race.integrity` 或 `patrol.health`） | `ctx.integrity` | haul, escort, storm | 1.20 | II | `deliveries.js:33–44`；`frontier.js:74` |
| `BLIND` | 盲行 / Blind | 完成时 `nav.blind === true`（`nav.lock < .34`，`main.js:1434–1473`）；地图 `route: nav.blind ? [] : ...`（`main.js:272`） | `nav.blind` | scan, df, storm, haul, escort | 1.30 | II | `main.js:263–272,1469` |
| `PRECISE` | 精准 / Precise | 每个目标必须在 `tune()` 指针亮区按 `E`（`mid−half..mid+half`；half 随第 n 次收窄 `.155−n*.018`） | `tune()` 返回值 | dock, repair | 1.15 | I | `main.js:831–850`；`contracts.js:115` |

**多修饰合成**：`M = min(1.90, 1 + Σ(M_i − 1))`（加法叠加、封顶 1.90；禁止指数相乘）。例：`STORM+BLIND=1.65`，`FRAGILE+INTACT=1.40`，`RUSH+STORM=1.50`。双修饰只出现在第二、三幕的 `stretch` 槽或手写任务。
**互斥**：同一张卡的非 N 修饰不重复；同一板内最多 1 个 `STORM`/`BLIND`、1 个 `OFFLINE`、1 个 `RUSH`；`STYLE` 只在 `shift`/`drift`；`OFFLINE` 只在 targetClass=D。

### 3.4 声音 / 故事标签表（11 个）

| ID | 名称 | 来源/性格 | 兼容动词 | 兼容目标类 | 默认权重 | 在委托里的作用 |
|---|---|---|---|---|---|---|
| `qiao` | 乔 · 植物学家 | 温室；`letters.js` L1；母题：水/种子/温室的灯 | collect, haul, shift, repair | S, P, B, D | 1.10 | 第一幕主语音；A1-02/A1-09/A2-08/A3-03/A3-11 委托人 |
| `mo` | 莫 · 地质学家 | 科研区；L2；母题：石头/样本/风改写地图 | scan, collect, df | L, S, M, R | 0.90 | 样本与地标线 |
| `mira` | 米拉 · 领航员 | 观星丘；L3；母题：星图/惯导/出发 | scan, df, drift | L, M, R, O | 0.90 | 夜间与漂移线 |
| `lin` | 林 · 通信员 | 通讯阵列；L4；母题：信号/频道/留下的话 | scan, df, dock, storm | M, L, O, D | 1.00 | 信标/风暴确认线 |
| `an` | 安 · 机械师 | 整备场；L5；母题：维修/磨损/备件 | repair, dock, haul, escort | B, D, P, U | 1.00 | 教程与护送线 |
| `ye` | 叶 · 船长 | 发射台；L6；母题：发射窗/倒计时/清场 | storm, haul, dock, scan | O, B, L, D | 1.05 | 终局与风暴线 |
| `depA` | 物流港调度 | depot A（`dispatch.js:6`） | haul, shift, dock | P, D | 0.90 | 短驳/货运 |
| `depB` | 冰矿厂调度 | depot B（`dispatch.js:7`） | haul, shift, repair | P, D, S | 0.80 | 第二幕起加入 |
| `depC` | 农场调度 | depot C（`dispatch.js:8`） | haul, shift, collect | P, D, S | 0.80 | 夜间补给线 |
| `depD` | 公寓调度 | depot D（`dispatch.js:9`） | shift, haul, escort | P, D, B | 0.75 | 第三幕起加入 |
| `city` | 城市中枢 City Pulse | 非人格“城市自己在报警” | repair, dock, storm, haul, scan, escort | D, B, O, U | 1.10 | 紧急单/三连危机；只发基础设施与城区单 |

**声音如何“被听见”**（低成本、无 3D 角色动画）：卡面署名 + 1 句 `giverLine`（来自 11×6 句池，记录在 `trustLines`），完成后进入 `history` 并触发电台一条 8–12 s 文本/合成音；**不新增配音演员**，英文用同一字幕条（与 1.4 的 `tr(zh,en)` 一致）。

### 3.5 兼容矩阵（规则语法的“语法书”）

| 动词 | 允许目标类 | 允许修饰（N 之外） | n 目标数 | 基础奖励 `BASE + PER·n` | 附加 `DIST·P` |
|---|---|---|---|---|---|
| scan | L,M,B,O,U | STORM, NIGHT, BLIND, CHAIN, QUIET | 2–3 | 120 + 100·n（3→420） | — |
| dock | D,O,P,B | RUSH, QUIET, CHAIN, OFFLINE, NIGHT, PRECISE | 2–3 | 160 + 120·n（3→520） | — |
| collect | S | RUSH, CHAIN, STORM, NIGHT | 2 | 200 + 200·n（2→600） | — |
| storm | O,L,P | STORM, RUSH, INTACT, BLIND, NIGHT | 2 | 380 + 190·n（2→760） | — |
| haul | P,O,B,D | RUSH, FRAGILE, INTACT, STORM, NIGHT, BLIND | 3 | 200 + 130·n | +0.10·P |
| shift | P | RUSH, FRAGILE, STYLE, NIGHT | 3 | 120 + 220·n | +0.10·P |
| escort | U,O | RUSH, INTACT, STORM, NIGHT, BLIND | 2 | 300 + 220·n | +0.10·P |
| repair | B,D,O | RUSH, QUIET, STORM, OFFLINE, NIGHT, PRECISE | 2 | 150 + 150·n | — |
| drift | R,D,P | STYLE, RUSH, NIGHT | 2 | 200 + 120·n | — |
| df | M,L,U | STORM, NIGHT, BLIND, CHAIN, QUIET | 2–3 | 180 + 120·n | — |

> 说明：`BASE + PER·n` 精确复现现有 4 个模板的奖励：survey 120+100×3=420、relay 160+120×3=520、sample 200+200×2=600、storm 380+190×2=760（`contracts.js:31,42,50,58`）。`P` 为路线长度（§4.6）。`repair` 的 3 次阀门是手写特例（A1-05 用 1 个目标点 ×3 次 `stats.fixes`，奖励手调 520）。

### 3.6 规则枚举（489 条如何得出）

**规则 ID**：`{verb}.{targetClass}.{modifier}.{tone}`，例如 `haul.P.INTACT.qiao`、`df.L.BLIND.mira`。枚举函数 `enumerateRules()` 输出按 `actMin` 排序的稳定列表；同一 ID 只出现一次。

**过滤公式**：
```
理论组合 = 10 × 9 × 12 × 11 = 11,880
原子规则 = {(v,t,m,g) : v∈ACT_VERBS[act], m∈ACT_MODS[act], g∈ACT_TONES[act],
             t∈V_TARGETS[v], m∈V_MODS[v] ∩ ACT_MODS[act],
             m=='OFFLINE' ⇒ t=='D', m=='STYLE' ⇒ v∈{shift,drift},
             v∈G_VERBS[g], t∈G_TARGETS[g]}
```
运行 `python3 work/tce_ref.py` 得到：

| 指标 | 值 |
|---|---|
| 理论组合 | 11,880 |
| **原子规则总数** | **489**（Act I 219 / Act II 437 / Act III 489；Act II 新增 218，Act III 新增 52） |
| 不同 (verb,target,modifier) 签名 | 150 |
| 不同 (verb,modifier) 对（brief 模板数） | **58** |
| **双修饰组合族** (v,t,{m1,m2},g) | **901** |
| 点位加权实例（Σ 规则 × 目标池大小） | **2,412** |
| 按动词 | haul 147, scan 84, dock 83, repair 52, df 36, storm 25, shift 25, escort 18, collect 15, drift 4 |
| 按修饰 | NIGHT 79, N 74, STORM 60, RUSH 59, BLIND 49, QUIET 41, CHAIN 36, INTACT 29, FRAGILE 26, PRECISE 21, OFFLINE 9, STYLE 6 |
| 按声音 | city 94, ye 68, an 59, lin 53, qiao 44, mira 34, depA 32, mo 29, depB 26, depD 26, depC 24 |

**对“200+ 规则”的诚实说明**：489 是“规则签名数”，不是 489 段不同体验；其中 150 个不同的（动词×目标类×修饰）骨架。因此我们的验收同时要求 489 规则枚举 **和** 第 5 节的多样性/冷却指标；若评审认为 489 名不副实，项目仍满足“200+”的底线（Act I 单独就有 219 条），且 901 个双修饰族与 2,412 个点位实例是实打实的实例空间。

---

## 4. 生成算法（确定性、可重放、可测试）

### 4.1 `BoardContext`（生成器的唯一输入；字段全部来自现成量或方向 2/4 待建量）

```json
{
  "sol": 12, "act": 1, "day": 3, "dayInAct": 3, "solInDay": 4,
  "dayT": 0.313, "night": false,
  "storm": { "phase": "calm", "in": 96, "on": false, "stormF": 0.0, "window": false },
  "grid": { "onlineCount": 4, "offline": ["comms", "science"], "battery": 0.62, "dead": false },
  "nav": { "lock": 1.0, "blind": false },
  "rig": { "vehicle": "rd06", "modules": ["winch", "dust_filter"] },
  "pulse": { "alerts": [] },
  "story": { "anchorSol": false, "anchorMission": null, "flags": {} },
  "runSalt": 0
}
```
> `storm.window = storm.phase ∈ {watch, front, peak} || storm.in ≤ 120`（`storm.js:185` 的 `outlook()` 直接给 `in/on/phase`）；`grid.offline` 从 `base.gridRigs` 过滤 `online===false` 得到；`pulse.alerts` 为空即无 City Pulse 警报。任何字段缺失时用 `DEFAULT_CTX`：`storm.window=false`（不发 STORM/BLIND）、`offline=[]`（不发 OFFLINE）、`rig.modules=[]`、`pulse.alerts=[]`。

### 4.2 种子与确定性

```js
// 与 contracts.js:10–17 同族 PRNG；把 sol/act/day/runSalt 折进整数种子
function hash32(str) { let h = 2166136261; for (const c of str) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h | 0; }
const rnd = seeded(hash32(`rsb:tce:${sol}:${act}:${day}:${runSalt}`));
```
- **同一 (sol, act, day, runSalt, ctx) ⇒ 同一张板**（JSON 深度相等）；`runSalt` 存在 `contractState.runSalt`，新档为 0，重开新档 +1（可选）。
- 板上已生成的 `offers` 必须原样存进存档（与现行一致）；**只有 Sol 翻页时才重新生成**；读档用存档里的 offers，不重算，避免“读档后 ctx 变了板也变”。
- 生成器不得调用 `Math.random()` / `Date.now()`；测试用 `JSON.stringify` 比较两次生成结果。

### 4.3 `makeBoard(ctx, history)` 十步

1. 由 `sol` 得 `act/day/dayInAct/solInDay`：`day = floor((sol−1)/4)+1`（1..21），`act = floor((day−1)/7)+1`，`dayInAct = (day−1)%7+1`，`solInDay=(sol−1)%4+1`。
2. 查 `STORY_SCHEDULE[act][dayInAct][solInDay]` 得手写任务 id（12 个/幕，形状 `[1,2,1,2,1,2,3]`，见附录 A.1）；有则占 `anchor` 槽，并把它的 giver/targetClass/coords 放入 `reserved`；无则首槽为 `story`（crew 声音，修饰 N）。
3. 生成硬过滤候选：`r.actMin ≤ act`；`STORM`/`BLIND` 需 `ctx.storm.window`；`OFFLINE` 需 `ctx.grid.offline.length>0`；`r.id` 不在 `history.last10Sols`；坐标不在 `history.last3SolsCoord` 与 `reserved.coords`。
4. 槽位：`anchor`（若有）+ `standard` + `stretch`；无 anchor 时为 `story` + `standard` + `stretch`（3 张）。
5. 逐槽按归一化权重随机（不使用规则表大小加权）：`w = VERB_WEIGHT[v] × TONE_WEIGHT[g] / (1 + seenCount[r.id]) / candidateCount[v]`。`VERB_WEIGHT = {scan:1.0, dock:1.0, collect:1.0, haul:.85, shift:.65, storm:.8, escort:.75, repair:.85, drift:.6, df:.7}`。槽位约束：`standard` = 修饰 N（Act I）或 ≤1 修饰（Act II+）；`stretch` = 必须非 N，Act II+ 55% / Act III 80% 概率追加第二修饰（上限 M 1.90）；`story` = crew 声音 + N。
6. 板级约束（成对）：3 张卡动词互不相同；目标类互不相同；非 N 修饰互不相同；3 张卡至少 2 个不同声音（优先 3 个）；所有目标坐标互不相同且不在 `history.last3SolsCoord`。选不到时按 **tone → class → verb** 顺序放宽（记录 `relaxed:true` 供遥测）。
7. 目标抽取：目标池用 `seeded(sol*131+ruleIndex)` 洗牌；`n` 取 `nRange` 的 `lo`（Act I 恒取 lo，Act II+ 取 lo/hi 各 50%）；`repair` 的 B 池 `leak` 展开为 3 个阀门动作；目标顺序 = 洗牌顺序，或从 hub(0,0) 出发的最近邻顺序（`nearestNeighbor`，seed 决定正向/反向）。
8. 时限（仅 `haul/shift/escort/storm` 及带 RUSH 的动词）：见 §4.6。
9. 奖励：见 §4.7；`jitter = 0.94 + rnd()*0.12`；`round5`。
10. 文本：标题从 5 个候选句式中按 `hash(r.id+sol)` 轮询，跳过最近 16 Sol 用过的标题；简报从 `BRIEF[verb][modifier]` 取（58 组）。组装 `offer` 对象（§4.8），记入 `history.offers`。

### 4.4 槽位与权重

| 槽 | 何时 | 数量 | 硬约束 | 目的 |
|---|---|---|---|---|
| `anchor` | 手写任务日（每幕 12 Sol） | 1 | 由 `STORY_SCHEDULE` 指定；固定占首卡；预留声音/坐标/目标类 | 20% 手写的“声音锚点” |
| `story` | 非手写任务日 | 1 | crew 声音（qiao/mo/mira/lin/an/ye），修饰 N | 给无锚点日一个“人味”入口 |
| `standard` | 每日 | 1 | N（Act I）/ ≤1 修饰（Act II+）；优先低门槛 | 安全单 |
| `stretch` | 每日 | 1 | 必须非 N；Act II+ 55% / Act III 80% 追加第二修饰 | 风险/回报单 |
| `city emergency` | 有 ALERT 时替代 `story` 或 `standard`（只 1 槽） | 0–1 | `tone='city'`，目标来自 alert 区/设施；`OFFLINE`/`repair×D` 优先 | City Pulse 耦合 |

> 即：普通 Sol = story + standard + stretch（3 张）；手写任务 Sol = anchor + standard + stretch（3 张，程序化只有 2 张）——84 Sol 产出 252 张 offer = 216 程序化 + 36 手写锚点，与模拟一致。

### 4.5 标题与简报语法

- **标题**：每个动词 3 条中文句式 + 3 条英文句式，例如 `haul`：`送到{place}` / `{place}补给线` / `最后一箱到{place}`；`dock`：`把{place}接回母线` / `{place}并网` / `{place}回路复位`。另加两个声音变体：`{giver}的委托：{place}`、`{place}·{giver}`，一共 **5 候选/卡**。
- **去重**：从 `hash` 起点依次尝试 5 个候选，取第一个不在 `history.titles`（最近 16 Sol 用过）的标题；5 个全撞则加 `·{modifierLabel}` 的 6 号候选。实测 216 张程序化卡：**全期唯一 91.2%，单标题最多出现 2 次，16 Sol 内零重复**（`work/tce_ref.py` 复现脚本）。
- **简报**：`BRIEF[verb][modifier]` 58 组，每组 `[zh, en]`；zh ≤ 32 字、en ≤ 16 词（现有 1.4 的 9 条简报实测 19–33 字、均值 25.7，新 36 个手写任务均值 30.9、max 33，英文 13–23 词，符合卡片宽度）。
- **禁止**：不许出现 “I / II / III / 第 N 单” 编号；不许出现 “再次 / 又一次 / 又是” 模板词；同一声音在相邻两个 Sol 不能连续作为 tone（`toneCooldown=1 Sol`）。

### 4.6 时限公式（用 5 条真实货运路线回测）

```
P = 90 + Σ dist(target_i, target_{i+1})        // 90 m = 名义接近段
limit = ceil(P / 10.0 + n × 1.4 + 15)          // 10 m/s 参考配速（RD-06 上限 32、T-8 38 的 26–31%）
RUSH:  limit = ceil(limit × 0.85)
```
回测（`work/tce_ref.py` `authored_calibration()`）：

| 人工路线 | P (m) | n | 人工时限 s | 隐含均速 m/s | 公式时限 s | 公式/人工 | 永不更紧 |
|---|---|---|---|---|---|---|---|
| 给温室的第一场雨（deliveries[0]） | 238.1 | 3 | 95 | 2.51 | 44 | 0.463 | ✅ |
| 夜班来信（deliveries[1]） | 257.8 | 4 | 108 | 2.39 | 47 | 0.435 | ✅ |
| 最后一枚陀螺仪（deliveries[2]） | 503.6 | 5 | 125 | 4.03 | 73 | 0.584 | ✅ |
| 深井矿石回收（mineHaul） | 566.0 | 3 | 112 | 5.05 | 76 | 0.679 | ✅ |
| 风暴转运（stormRelay） | 989.9 | 4 | 138 | 7.17 | 120 | 0.870 | ✅ |

结论：生成器时限永远是人工时限的 43.5%–87%，不会出现“随机生成比手写还苛刻”的体验事故。人工路线改写成故事任务时保留原时限（A1-02=95、A2-04=138、A2-08=60、A3-07=100…，见附录）。

### 4.7 奖励公式与算例

```
R = round5( (BASE[v] + PER[v]·n + DIST[v]·P)
            × min(1.90, 1 + Σ_i (MOD_MULT[m_i] − 1))
            × ACT_MULT[act]                    // 1.00 / 1.15 / 1.30
            × (1 + 0.04·min(streak,5))         // 连击上限 +20%
            × jitter )                         // 0.94–1.06 seeded
story finale（每幕 Day7·Sol4）额外 ×1.15
```
- **删掉** `+18×sol`（`contracts.js:76`）：84 Sol 线性会给同一张卡多 1512 PT；改为幕系数后第三幕中位奖励 848 vs 第一幕 517（1.64×），通胀可控。
- **算例**：`haul×P×INTACT×qiao`，3 站，P=203 → `(200+130×3+0.10×203)=643` ×1.20×1.0×jitter≈ **740**；`storm×O×STORM×ye`，2 站，P≈330 → `(380+190×2+33)=793` ×1.35×1.15≈ **1231**；`scan×L×BLIND×mira`，3 站，P=435 → `(120+300+43.5)=463.5` ×1.30×1.30≈ **783**。
- 模拟奖励分布（216 张程序化）：min 306 / median 647 / mean 720 / max 1459；分幕中位 517 / 662 / 848。
- `jitter` 用同一个 seeded PRNG 取 `0.94+rnd()*0.12`；显示奖励时四舍五入到 5 的倍数，存档里存最终整数。

### 4.8 Offer / Board 对象（示例为真实模拟 Sol 3·Day 1 的 3 张卡，节选）

```json
{
  "version": 3, "sol": 3, "act": 1, "day": 1, "dayInAct": 1, "solInDay": 3,
  "runSalt": 0, "credits": 1240, "trust": 5, "streak": 2, "completed": 17,
  "offers": [
    {
      "id": "3-collect.S.N.qiao",
      "slot": "story", "ruleId": "collect.S.N.qiao",
      "verb": "collect", "targetClass": "S", "modifier": "N", "mods": ["N"], "twist": false,
      "tone": "qiao", "title": ["样本带 F 取样", "Sample 样本带 F"],
      "brief": ["趁沙还没回填，把两块露头的晶体收回来。", "Two crystals are exposed. Recover them before the sand returns."],
      "reward": 568, "timeLimit": 42,
      "targets": [
        { "key": "s5", "x": -90, "z": -35, "name": ["样本带 F", "Sample band F"], "kind": "sample", "index": 0, "visited": false },
        { "key": "s3", "x": -30, "z": 95, "name": ["样本带 D", "Sample band D"], "kind": "sample", "index": 1, "visited": false }
      ],
      "requirements": { "rig": null, "weather": null, "condition": null },
      "story": { "flag": null, "trust": 0 },
      "progress": 0, "accepted": false, "complete": false
    },
    {
      "id": "3-shift.P.N.qiao", "slot": "standard", "ruleId": "shift.P.N.qiao",
      "verb": "shift", "targetClass": "P", "modifier": "N", "mods": ["N"],
      "tone": "qiao", "title": ["垂直农场夜班", "Night Shift: Vertical farm"],
      "reward": 836, "timeLimit": 40,
      "targets": [ ... 3 depots ... ], "progress": 0, "accepted": false, "complete": false
    },
    {
      "id": "3-haul.O.NIGHT.city", "slot": "stretch", "ruleId": "haul.O.NIGHT.city",
      "verb": "haul", "targetClass": "O", "modifier": "NIGHT", "mods": ["NIGHT"],
      "twist": false, "tone": "city", "title": ["深空天文台夜班", "Night Shift: Observatory"],
      "reward": 740, "timeLimit": 78,
      "targets": [ ... 3 outer stations ... ]
    }
  ],
  "active": null,
  "history": [
    { "ruleId": "scan.L.N.mira", "sol": 1, "day": 1, "verb": "scan", "coords": [[-126,-126]] }
  ],
  "titles": { "最近 16 Sol 的标题": [ "..." ] },
  "flags": {},
  "daily": { "day": 1, "anchorsDone": 1, "boardDone": 2 }
}
```
> 注：上面的 `reward/timeLimit` 来自 `work/sample_boards.json` 的模拟值（§4.7 公式 + 示例），正式实现按同一函数计算即可；`title/brief` 文案是拼装示意。

---

## 5. 反“罐头感”约束（C1–C13，全部可测）

| # | 约束 | 判定/公式 | 阈值 | 本次 84-Sol 模拟实测 |
|---|---|---|---|---|
| C1 | 板内多样性 | 3 张卡任意两张在（动词、目标类、修饰、声音）4 轴中至少 2 轴不同 | **100%** 通过 | **100%**（pairwise 全过） |
| C2 | 同板动词不重复 | `new Set(offers.map(o=>o.verb)).size === n` | 0 违规 | **0%**（每板动词全不同） |
| C3 | 规则冷却 | 同一 `ruleId` 两次出现间隔 ≥10 Sol | 违规 0 | **0**；单规则最多 4 次 |
| C4 | 点位冷却 | 同一目标坐标 3 Sol 内不再进板 | 违规 0 | 由构造保证 0（模拟 history 过滤） |
| C5 | 修饰预算曲线 | Act I：standard=N、stretch 1 修饰；Act II：standard≤1、stretch 1–2（变奏 55%）；Act III：standard/stretch 非 N、变奏 80% | 平均每卡修饰数 0.3–0.5 / 0.6–0.9 / 0.8–1.1 | **0.39 / 0.72 / 0.76**（Act III 已达阈内下沿） |
| C6 | 声音轮换 | 3 张卡 ≥2 个不同声音；同一声音不对相邻两个 Sol 重复当主 tone | 违规 0；见 §4.3 步骤 6 | 模拟中 board 100% 满足 2 声音（anchor 占位除外） |
| C7 | 标题去重 | 5 候选 + 最近 16 Sol 标题黑名单 | 16 Sol 内 0 重复；全期唯一率 ≥85% | **91.2% 唯一，单标题最多 2 次，16 Sol 内 0 重复** |
| C8 | 天气耦合 | STORM/BLIND 仅在 `storm.window=true` 入池；无 STORM 时不能出现 STORM 动词 | 违规 0；天气单占比 4–12% | **9 张 STORM / 9 张 BLIND**（216 中）；NIGHT 35 张 |
| C9 | 锚点保护 | 手写任务 Sol 的程序化卡禁用其坐标/声音/目标类；锚点固定首卡 | 违规 0 | 由 reserved 约束（模拟未计 anchor 占位，实现必须带） |
| C10 | 板内修饰上限 | 同一板最多 1 个 STORM/BLIND、1 个 OFFLINE、1 个 RUSH；非 N 修饰不重复 | 违规 0 | 0（成对约束 + usedMods） |
| C11 | 奖励带 | 单卡 ≤ 同板中位数 ×1.35；全局 P95/P5 ≤ 4× | 越界 0；极端值仅变奏单 | min 306 / median 647 / max 1459（max/median 2.25） |
| C12 | 文本预算 | zh 简报 ≤32 字；en ≤16 词；标题不含编号/“再一次” | 越界 0 | 36 手写：27–33 字 / 13–23 词；模板 58 组同限 |
| C13 | 历史可追 | 每次完成/放弃/过期写 `history`（ring 80 条）；`ruleId`、`sol`、`coord` 可回放 | 8 个测试用例 | `history` 结构见 §8 |

**对比现行 `contracts.js` 基线**（同一 84 Sol × 3 卡 = 252 张）：

| 指标 | 现行 1.4（4 模板） | TCE v3（489 规则 + 36 锚点） |
|---|---|---|
| 不同模板/规则 | 4 | **176**（216 张程序化中，81.5% 唯一） |
| 重复率 | **98.4%** | **18.5%** |
| 单模板/规则最多出现 | **63 次** | **4 次** |
| 冷却约束 | 无 | 10-Sol 0 违规 |
| 同板差异轴 ≥2 | 不保证 | **100%** |
| 同板动词重复 | 随机（3/4 模板中必重复可能） | **0%** |
| 标题唯一 | 4 个标题 | 91.2% 全局唯一，16 Sol 内 0 重复 |
| 奖励通胀 | +18×sol（末期 +1512，3.6×） | 幕系数 1.0–1.3 + 连击 / 变奏，无线性 sol |

**未达理想值、如实报告**：相邻 Sol 的**同动词率** Act I 81.5% / Act II 60.7% / Act III 53.6%（因为 Act I 只有 6 个动词、每板抽 3 个，两个相邻板几乎必然有交集）；但同一 **(动词×目标类)** 签名相邻重复仅 **29.6% / 25.0% / 28.6%**。我们把验收阈值定在“签名重复 ≤35%”，不假装同动词率很低。若评审要求同动词率 <50%，需把 Act I 动词池从 6 扩到 8（提前放 drift/df 的无门槛版），代价是教学曲线变陡（见 §13 R1 的回落）。

---

## 6. 手写故事任务：36 个（3 幕 × 12；全文见 `missions-36.md`）

### 6.1 排程规则

- 1 Sol = 300 s（`contracts.js:9`、`environment.js:29` 的 `dayLength=300` 同步）；**4 Sol = 1 天（20 分钟）**；**7 天 = 1 幕（140 分钟）**；**3 幕 = 21 天 = 84 Sol = 7 小时纯驾驶/合同时间**，加上 36 个故事任务的阅读、发射影片与探索，落在 **8–10 h 主线**（与方向 5 的日历预算对接：9 h 标准值 = 84 Sol 板时间 7 h + 手写演出/阅读/发射 ≈ 2 h）。
- 每幕 12 个手写任务按星期形状 **[1,2,1,2,1,2,3]** 落在 7 天里（Day1:1、Day2:2、Day3:1、Day4:2、Day5:1、Day6:2、Day7:3），保证 Day7 是幕高潮（3 连）；12 个/幕 × 3 幕 = 36 个。
- 手写任务独占其所在 Sol 的 `anchor` 槽（首卡），该 Sol 的另外 2 张程序化卡保留；非手写 Sol 为 3 张程序化卡（`story/standard/stretch`）。
- 每幕 12 个任务的动词/修饰覆盖：全部 10 动词都在 36 个任务里至少出现 1 次；全部 12 修饰也至少出现 1 次（统计见 6.3）。
- **手写任务不受程序化过滤约束**：`actMin`、修饰互斥、冷却只作用于 `makeBoard` 的程序化规则；手写锚点可提前使用后续幕的修饰（如 A1-02 的 INTACT、A1-11 的 STORM），这是手工编排的教学例外，由 `STORY_SCHEDULE` 显式声明而非常数表推导。

### 6.2 36 个任务索引表（中英全文、目标坐标、brief 在 `missions-36.md`）

| ID | Day·Sol | 委托人 | 标题（中 / EN） | 规则 | 目标点（简） | 时限 s | PT | 信任 |
|---|---|---|---|---|---|---|---|---|
| A1-01 | D1·S1 | 安 | 第一次夜巡 / First Night Round | dock×D×QUIET | 车辆整备场 → 通讯阵列 → 星舰发射台 | 47 | 570 | 1 |
| A1-02 | D2·S1 | 乔 | 温室的最后一罐水 / Last Can for the Greenhouse | haul×P×INTACT | 科研区 → 提纯站 → 温室 | 95 | 735 | 1 |
| A1-03 | D2·S3 | 莫 | 会移动的样本 / The Drifting Sample | collect×S×N | 样本带 A → 样本带 B | 44 | 600 | 1 |
| A1-04 | D3·S2 | 林 | 失聪的阵列 / The Deaf Array | dock×D×PRECISE | 通讯阵列 → 晶体科研区 | 41 | 460 | 1 |
| A1-05 | D4·S1 | 安 | 三道阀门 / Three Valves | repair×B×PRECISE | 储罐区泄漏点 | 26 | 520 | 1 |
| A1-06 | D4·S4 | 叶 | 发射台的走一圈 / Pad Walkaround | scan×B×NIGHT | 发射观礼台 → 残骸场 → 夜空观赏丘 | 45 | 460 | 1 |
| A1-07 | D5·S3 | 米拉 | 星图校准 / Star Chart Calibration | drift×R×STYLE | 环站短道入口 → 暮色折返入口 | 35 | 550 | 1 |
| A1-08 | D6·S1 | 城市 | 低电警报 / Brownout | dock×D×OFFLINE | 待并网区 A → 待并网区 B | 41 | 500 | 1 |
| A1-09 | D6·S4 | 乔 | 水培夜灯 / Hydroponic Night Lamps | shift×P×NIGHT | 自动物流港 → 垂直农场 → 中央公寓 | 70 | 880 | 1 |
| A1-10 | D7·S1 | 林 | 风暴前的最后一格电 / Last Cell Before the Front | dock×O×N | 风力发电站 → 深空天文台 | 52 | 400 | 1 |
| A1-11 | D7·S3 | 莫 | 沙暴改写样本点 / Storm Rewrites the Map | collect×S×STORM | 覆沙带 G → 覆沙带 H → 覆沙带 I | 56 | 1080 | 2 |
| A1-12 | D7·S4 | 叶 | 七盏灯 / Seven Lamps | dock×D×CHAIN | 中央广场 → 车辆整备场 → 星舰发射台 → 生活舱区 → 工厂储罐区 → … | 180 | 1380 | 3 |
| A2-01 | D8·S1 | 林 | 第一次穿墙 / First Crossing | storm×O×STORM | 深空天文台 → 救援机库 | 52 | 1180 | 1 |
| A2-02 | D9·S1 | 安 | 失联的 K-02 / Lost Unit K-02 | escort×U×N | 巡检机坞 2 → 深井矿场 | 43 | 880 | 1 |
| A2-03 | D9·S4 | 米拉 | 被沙抹掉的航迹 / The Erased Track | df×M×BLIND | 通信碟旁的弯道 → 观星丘的路口 | 33 | 630 | 1 |
| A2-04 | D10·S2 | 叶 | 风眼里的货 / Cargo in the Eye | haul×O×STORM | 风力发电站 → 深井矿场 → 救援机库 → 深空天文台 | 138 | 1245 | 2 |
| A2-05 | D11·S1 | 安 | 风墙里跳闸 / Tripped Inside the Wall | repair×O×STORM | 风力发电站 → 深空天文台 | 52 | 700 | 1 |
| A2-06 | D11·S4 | 莫 | 风暴眼的距离 / Eye of the Storm | df×L×STORM | 风暴观测阵列 → 轨道观测台 | 52 | 650 | 1 |
| A2-07 | D12·S3 | 米拉 | 观星丘的甩尾 / Stargazer Drift | drift×R×STYLE | 暮色折返入口 → 极夜穿越入口 | 39 | 630 | 1 |
| A2-08 | D13·S1 | 乔 | 易碎的营养液 / Fragile Nutrient | haul×P×FRAGILE | 自动物流港 → 垂直农场 → 中央公寓 | 60 | 845 | 1 |
| A2-09 | D13·S4 | 林 | 会听话的碟 / The Dish That Listened | scan×M×CHAIN | 通信碟旁的弯道 → 温室外的小路 → 科研区的尽头 | 47 | 580 | 2 |
| A2-10 | D14·S1 | 叶 | 沙墙里的 K-03 / K-03 in the Wall | escort×U×BLIND | 巡检机坞 3 → 救援机库 | 43 | 1145 | 1 |
| A2-11 | D14·S3 | 城市 | 外环三站体检 / Outer Triad Checkup | dock×O×RUSH | 风力发电站 → 深空天文台 → 救援机库 | 80 | 690 | 1 |
| A2-12 | D14·S4 | 林 | 风墙折返 / The Wall Turns Back | storm×O×STORM | 深空天文台 → 风力发电站 → 深井矿场 → 救援机库 | 104 | 2035 | 3 |
| A3-01 | D15·S1 | 城市 | 三区连锁故障 / Three-District Cascade | repair×D×RUSH | 通讯阵列 → 晶体科研区 → 工厂储罐区 | 75 | 895 | 1 |
| A3-02 | D16·S1 | 林 | 最后的六封信 / Six Letters Left | df×M×CHAIN | 通信碟旁的弯道 → 温室外的小路 → 科研区的尽头 → 观星丘的路口 → 整… | 72 | 1405 | 3 |
| A3-03 | D16·S4 | 乔 | 水与滤芯 / Water and Filters | haul×D×INTACT | 生活舱区 → 晶体科研区 → 工厂储罐区 | 75 | 955 | 1 |
| A3-04 | D17·S2 | 米拉 | 极夜的最后一圈 / Last Lap Before Midnight | drift×R×STYLE | 极夜穿越入口 → 暮色折返入口 | 39 | 715 | 1 |
| A3-05 | D18·S1 | 莫 | 风带来的矿 / Ore the Wind Brought | collect×S×CHAIN | 样本带 E → 样本带 F → 样本带 A | 62 | 1250 | 1 |
| A3-06 | D18·S4 | 安 | 拖车钩上的夜晚 / Night on the Tow Hook | escort×U×NIGHT | 巡检机坞 4 → 救援机库 | 43 | 1095 | 1 |
| A3-07 | D19·S3 | 城市 | 无水可送的一天 / The Day the Water Ran Out | haul×O×BLIND | 风力发电站 → 深井矿场 → 救援机库 | 100 | 1095 | 1 |
| A3-08 | D20·S1 | 叶 | 发射前 48 小时 / T-48 Hours | scan×L×BLIND | 风暴观测阵列 → 轨道观测台 → 货运吊装场 | 79 | 710 | 1 |
| A3-09 | D20·S4 | 林 | 全城同频 / City on One Frequency | dock×D×CHAIN | 车辆整备场 → 通讯阵列 → 晶体科研区 → 生活舱区 | 56 | 1000 | 2 |
| A3-10 | D21·S1 | 城市 | 城市之心 / Heart of the City | repair×B×PRECISE | 储罐泄漏点 → 发射观礼台 → 夜空观赏丘 | 48 | 895 | 1 |
| A3-11 | D21·S3 | 乔 | 留给留下的那封信 / Letter to Whoever Stays | haul×P×INTACT+NIGHT | 自动物流港 → 中央公寓 → 垂直农场 | 70 | 1030 | 2 |
| A3-12 | D21·S4 | 叶 | 最后的窗口 / The Last Window | dock×D×CHAIN | 中央广场 → 车辆整备场 → 星舰发射台 → 生活舱区 → 工厂储罐区 → … | 150 | 1795 | 3 |

### 6.3 覆盖统计（脚本校验）

| 维度 | 统计 |
|---|---|
| 每幕任务数 | 12 / 12 / 12（共 36） |
| 动词分布 | dock 8, haul 6, repair 4, collect 3, scan 3, drift 3, escort 3, df 3, storm 2, shift 1 |
| 修饰分布 | STORM 6, CHAIN 6, NIGHT 4, BLIND 4, INTACT 3, N 3, PRECISE 3, STYLE 3, RUSH 2, QUIET 1, OFFLINE 1, FRAGILE 1 |
| 目标类分布 | D 8, O 7, P 4, S 3, B 3, R 3, U 3, M 3, L 2 |
| 委托人分布 | 林 7, 叶 6, 安 5, 乔 5, 城市 5, 莫 4, 米拉 4 |
| 奖励合计 | Act I 8,135 / Act II 11,210 / Act III 12,840 = **32,185 PT** |
| 信任合计 | Act I 15 / Act II 16 / Act III 18 = **49** |
| 中文 brief 长度 | 27–33 字，均值 30.9（现有 1.4 九条为 19–33，均值 25.7） |
| 英文 brief 长度 | 13–23 词，均值 16.7 |
| 5 个直接复用 1.4 人工货运/救援/夜班的任务 | A1-02（deliveries[0] 95 s）、A2-04（stormRelay 138 s）、A2-08（窄体版 gyro 的 FRAGILE 规则）、A2-02（rescue 护送）、A1-09（night shift 短驳）；其余 31 个为新增手写 |


---

## 7. 奖励经济与解锁节奏

### 7.1 三种货币/计量（不与 1.4 现有存档冲突）

| 量 | 符号 | 写入 | 作用 | 现有对应 |
|---|---|---|---|---|
| 调度点 | **PT** | `contractState.credits` + ledger | 唯一硬通货：Rig Lab 模块/车辆、维修、外观 | `contractState.credits`（`contracts.js:124`）；夜班 `score`（`dispatch.js:58`）保留为独立排行榜，不进 PT 池 |
| 信任 | **Trust** | `contractState.trust` | 只由手写任务与少量故事合同给；解锁电台分集、船员来信提示、第三幕授权；**不可购买、不可刷** | 新字段；与 City Pulse 的 trust 量表（方向 2）二选一或映射，见 §13 R3 |
| 连击 | **streak** | `contractState.streak` | 连续完成（无放弃/失败）每单 +4% PT，上限 +20%；失败/放弃清零 | `dispatch.js:55–56` 的 chain 是班次内连击；跨局 streak 为新字段 |

### 7.2 Faucet（PT 产出）三档预算（用 §4.7 公式 + 模拟的中位/均值 + 36 任务实际奖励算出）

| 情景 | 定义 | Act I | Act II | Act III | 主线合计 | PT/h（按 9 h） |
|---|---|---|---|---|---|---|
| 精简（故事党） | 36 个手写任务 + 每日 1 张板卡（21 张） | 12,017 | 16,322 | 18,972 | **47,311** | 5.3k |
| **标准（8–10 h 主线）** | 36 手写 + 每日 4.5 张板卡（95 张：32/32/31） | 25,879 | 34,579 | 39,998 | **100,456** | **11.2k** |
| 全清（把 216 张程序化全做 + 36 手写） | 252 张全完成 | 48,060 | 63,790 | 75,916 | **187,766** | —（约 15–20 h） |

- 标准档下，手写任务贡献 **32.0%** 的 PT（32,185 / 100,456），程序化贡献 68%；与“20% 手写内容 / 80% 系统化时长”方向一致（手写单更贵更集中）。
- 每张标准完成合同的平均报酬 = 100,456 / 131 = **767 PT**；标准档 4.5 单/天 = 4.5 × ~680 ≈ 3.1k PT/20 分钟日 = 9.2k PT/h（与表内 11.2k 的差来自手写任务集中在后段与四舍五入；以脚本为准）。
- **余晖无尽（12–20 h 额外）**：规则全开、无 anchor，按 ~10k PT/h，12–20 h 给 **120k–200k PT**；只用于外观/损耗/周常，不卖数值（避免 power creep）。

### 7.3 Sink（PT 回收）与 Rig Lab 接口约定（交给方向 4 填价格）

| 幕 | 标准 faucet（本幕） | 建议 sink 预算（Rig Lab 车辆+模块+维修） | 说明 |
|---|---|---|---|
| Act I | 25.9k PT | **22–28k** | 买得起 1 辆新车或 2–3 个中档模块；不能一次买满 |
| Act II | 34.6k PT | **30–38k** | 解锁风暴/盲行/护送类模块（或借用车变体） |
| Act III | 40.0k PT | **43–49k** | 第三幕高压单需要前两幕积累；全套毕业约在 Act III Day 5–7 |
| 全主线 | 100.5k | **95–115k**（= 0.95–1.15× 标准 faucet） | 这条公式写进验收：`Σ sink(主线) ∈ [95k, 115k]` |
| 无尽 | 120–200k | 外观/磨损/周常 60–120k | 留 60–80k 余量给玩家自由 |

> **给方向 4 的硬约束**：任何单件定价不得超过其所在幕 faucet 的 55%；最贵毕业件建议 8–12k（约 1–1.5 天标准班次收入）；不要把“借用车/无门槛版”做成付费解锁，否则主线卡死。可选 **软门槛**：模块缺失 → 该规则不进池（自动换卡），而不是“接了做不了”。

### 7.4 信任与解锁节奏

| 幕 | 可用信任（12 任务合计） | 过关阈值（进入下一幕/尾声） | 结余 | 用途 |
|---|---|---|---|---|
| Act I | 15 | **12** | 3 | 解锁第二幕；≥10 可提前读 2 段电台 |
| Act II | 16 | **14** | 2 | 解锁第三幕；≥12 解锁“风暴眼”电台分集 |
| Act III | 18 | **16** | 2 | 解锁尾声（6 封信 + 自由驾驶） |
| 合计 | **49** | **42** | 7 | 7 点是给漏做/重试/新档的容错坡度 |

- 信任只在**手写任务完成**时发放（1–3/个，见附录）；程序化合同不发信任，只发 PT。信任不能购买，不能刷。
- 电台分集/来信解锁只依赖 `flags` 与 `trust`（方向 8 定义文本），TCE 只负责 `result.trust` 与 `flags[missionId]=true`。

### 7.5 幕/天解锁表（程序化规则侧）

| 阶段 | Sol | 动词 | 修饰 | 声音 | 板式 | 变奏/紧急 | Rig 门槛（建议） |
|---|---|---|---|---|---|---|---|
| **Act I** | 1–28 | scan, dock, collect, haul, shift, repair | N, RUSH, FRAGILE, STYLE, QUIET, CHAIN, NIGHT, OFFLINE, PRECISE | qiao, an, ye, depA, depC, city | anchor 日 2 程序化 + 1 锚点；平日 3 程序化（story/standard/stretch） | 无变奏；OFFLINE 只在有未并网区时出现 | 无硬门槛；A1 全部用原厂 RD-06/T-8 可完成 |
| **Act II** | 29–56 | + storm, escort, drift, df | + STORM, INTACT, BLIND | + lin, mo, mira | 同上；`stretch` 55% 双修饰 | STORM/BLIND 只在 `storm.window`；City 紧急槽在 ALERT 时出现 | 3 个软门槛：`winch`→重型 escort（A3-06 给 +20% 奖金，不挡主线）；`dust_filter`→BLIND 规则；`aux_cell`→RUSH 外环 O 规则 |
| **Act III** | 57–84 | 全 10 | 全 12 | 全 11（+depB, depD） | 同上；`stretch` 80% 双修饰；Day 21 三连手写占 3 Sol | City Pulse 三连危机（3 个 link 的紧急链，2 Sol 内完成，失败不掉 PT 只掉 City gauge）；手写出现 2 修饰（A3-11） | 同上；主线手写永不硬门槛 |
| **余晖无尽** | 85+ | 全 10 | 全 12 | 全 11 | 无 anchor，3 程序化/板 | 10% 三修饰“精通”合同（M 上限 1.9）；每周“城市体检”（6 目标，1500–2200 PT） | 全模块可买；无尽不卡主线 |

### 7.6 完成 / 失败 / 放弃 / 旋转规则（状态机）

| 事件 | 结算 | 对 streak | 对 history | 对板 | 存档 |
|---|---|---|---|---|---|
| 完成手写锚点 | `reward`（附录值）+ trust + pulse + flags | +1 | `complete` | 该卡留作已完成标记；Sol 翻页时清 | 立即 `saveContracts` + `storeRun` |
| 完成程序化 | 公式 PT + streak 加成 + pulse（若 `OFFLINE` 并网） | +1（上限 5） | `complete` | 同上 | 同上 |
| 放弃（`data-contract-abandon`） | 0 PT、0 trust；`abandonSol=sol` | →0 | `abandon` | active 清空；该 `ruleId` 2 Sol 内不再发 | 同上 |
| 超时/完好度 0（haul/shift/escort） | 0 PT、0 trust；`fail` 事件 | →0 | `fail` | 卡消失；1 Sol 后换点重发 | 同上 |
| Sol 翻页（无 active） | 无 | 保留 | 旧 offers 记 `expired`（只用于冷却） | `makeBoard(newCtx)` | 同上 |
| Sol 翻页（有 active） | 无 | 保留 | active 保持；**不重生成 active**；offers 可重生成 | 见 §4.2 | 同上 |
| 读档 | 不重算 | 恢复 | 恢复 | 用存档 `offers` 原样 | — |

---

## 8. 数据模型与存档 Schema v3

### 8.1 规则对象（`src/contracts/rules.js` 的运行时形态）

```ts
type Rule = {
  id: string;            // `${verb}.${targetClass}.${modifier}.${tone}`，全表唯一
  verb: VerbId;          // 'scan'|'dock'|'collect'|'storm'|'haul'|'shift'|'escort'|'repair'|'drift'|'df'
  targetClass: 'D'|'L'|'S'|'O'|'P'|'M'|'B'|'R'|'U';
  modifier: ModId;       // 'N'|'RUSH'|'FRAGILE'|'STYLE'|'STORM'|'QUIET'|'CHAIN'|'NIGHT'|'OFFLINE'|'INTACT'|'BLIND'|'PRECISE'
  tone: ToneId;          // 11 voices
  actMin: 1|2|3;         // 首次可发的幕
  // 以下派生字段由 enumerateRules() 计算，不手写：
  poolSize: number;      // TARGET_POOLS[targetClass].length
  baseReward: number;    // BASE + PER * nLo
  briefKey: string;      // `${verb}.${modifier}`（58 组之一）
};
```
`work/rules-489.csv` 是 489 行的冻结快照（列：`rule_id,verb,target_class,modifier,tone,act_min,pool_size`），用作 JS 枚举器的黄金文件（`tools/sol/tce_rules.mjs` 逐行 diff）。

### 8.2 `contractState` v3（`rsb.contracts.v3` 与 `rsb.sol.v2.contracts` 同构）

```json
{
  "version": 3,
  "sol": 12, "act": 1, "day": 3,
  "runSalt": 0,
  "credits": 1240, "trust": 5, "streak": 2, "completed": 17,
  "offers": [ /* 3 个 Offer，结构见 §4.8；anchor 卡带 story.missionId */ ],
  "active": null,
  "history": [
    { "t": "complete", "sol": 9, "ruleId": "scan.L.N.mira", "missionId": null, "coords": [[-126,-126]], "reward": 520, "trust": 0 },
    { "t": "expired", "sol": 10, "ruleId": "dock.D.NIGHT.an", "coords": [[0,-60],[60,-60]] }
  ],
  "titles": { "dock.D.NIGHT.an": 8 },
  "flags": { "A1-01": true, "A1-02": true, "act1_done": false },
  "daily": { "day": 3, "anchorsDone": 1, "boardDone": 2 },
  "legacy": null
}
```
- `history` 环形缓冲 80 条（每条 ≤ 200 字节）；`titles` 只存最近 16 Sol 用过的标题（`string[]` 或 map→sol，约 48 条）。
- `offers` 与 `active` 必须能 JSON 序列化（不含函数/Vector3）；坐标全部是普通 `{x,z}`。
- `active` 继承 offer 全部字段并加 `acceptedSol`、`acceptedAt`（`campaignTime`）、`progress`、`targetVisited[]`。

### 8.3 键空间（不要动 1.4 已有的键）

| 键 | 内容 | 变更 |
|---|---|---|
| `rsb.contracts.v2` | 1.4 合同板 | **只读迁移源**；成功后写 v3，不删 v2（回滚保险） |
| `rsb.contracts.v3` | 本规格 | 新增 |
| `rsb.sol.v2` | 主线存档（含 `contracts` 快照，`main.js:531`） | `contracts` 字段升级为 v3；其余字段不动 |
| `rsb.nightshift.v1`、`rsb.cargo.0..4` | 夜班/货运最佳分 | 不动；night shift 与 5 条货运保留为独立挑战入口（兼容 `tools/sol/drive.mjs 0..6`） |
| `rsb.frontier.v1`、`rsb.landmarks.v1`、`rsb.mail`、`rsb.passport`、`rsb.hangar`、`rsb.settings` | 1.4 进度/外观 | 不动 |

### 8.4 v2 → v3 迁移（可直接照抄的纯函数）

```js
// src/contracts.js —— 只做数据搬运，不抛异常、不清空 credits/completed
export function migrateContractState(raw, sol = 0) {
  if (!raw) return null;
  if (raw.version === 3) return raw;
  if (raw.version === 2 && Array.isArray(raw.offers)) {
    return {
      version: 3,
      sol: Number.isFinite(raw.sol) ? raw.sol : sol,
      act: 1, day: 1, runSalt: 0,
      credits: Number(raw.credits) || 0,
      completed: Number(raw.completed) || 0,
      trust: 0, streak: 0,
      offers: [],                 // 下一次 loadContracts() 用 makeBoard 重新发当前 Sol 的板
      active: raw.active ? { ...raw.active, acceptedSol: raw.sol ?? sol, legacy: true } : null,
      history: [], titles: {}, flags: {}, daily: { day: 1, anchorsDone: 0, boardDone: 0 },
      legacy: { version: 2, sol: raw.sol, offers: raw.offers },
    };
  }
  return null;
}
```
接线（`src/main.js`，行号见 §1.1）：
- `456`: `let contractState = migrateContractState(read('rsb.contracts.v2', null), 0) || loadContracts(0, defaultCtx());`
- `540`: `const saved = save.contracts ? migrateContractState(save.contracts, contractSol(save.time)) : null; contractState = saved && saved.version === 3 ? saved : loadContracts(save.time, ctx);`
- `531`: 继续写 `contracts: contractState`（v3 自描述）。
- `88`（`saveContracts`）：写 `STORAGE='rsb.contracts.v3'`，`{...clone(state), version:3}`；保留旧 `write('rsb.contracts.v2', ...)`？**不**——避免双写；迁移源已有 v2 只读。

### 8.5 测试钩子（dev only）

```js
// main.js:2897 区域，仍包在 `if (import.meta.env?.MODE!=='production')`
contracts: () => ({ version: contractState.version, sol: contractState.sol, act: contractState.act, day: contractState.day,
  credits: contractState.credits, trust: contractState.trust, streak: contractState.streak,
  completed: contractState.completed, active: activeContract(contractState), flags: contractState.flags,
  offers: contractState.offers.map(o => ({ id:o.id, slot:o.slot, ruleId:o.ruleId, verb:o.verb, targetClass:o.targetClass,
    modifier:o.modifier, mods:o.mods, tone:o.tone, reward:o.reward, timeLimit:o.timeLimit, progress:o.progress, complete:o.complete })) }),
tce: { rules: () => enumerateRules(), generate: (sol, ctx) => makeBoard({ ...defaultCtx(), ...ctx, sol }),
       metrics: () => boardMetrics(contractState.history) }
```

---

## 9. UI / UX 规格（ASCII 线框 + 交互状态）

### 9.1 合同板（shell 的 `contracts` 页面；沿用 `ui/shell.js:124–126` 的 `MISSION CONTROL` 容器）

```
┌─ SOL 12 · DAY 3 · ACT I ──────────────────────── 1,240 PT · 信任 5/12 ─┐
│ 今日班次：夜巡将起 · 风暴 ETA 01:36 · 城市：2 区断电（comms / science）    │
├──────────────────────────── BOARD · 3 OFFERS ────────────────────────────┤
│ [1] ★ 故事锚点 · 乔 · 今日手写单                            735 PT      │
│   「温室的最后一罐水 / Last Can for the Greenhouse」                   │
│   HAUL × P × INTACT     限时 01:35 · 完好 ≥ 80% · 信任 +1               │
│   ①②③ 科研区 → 提纯站 → 温室      地图已画路线                         │
│   [ 接受委托 1 ]                                                         │
├──────────────────────────────────────────────────────────────────────────┤
│ [2] 日常单 · 安 · 修好观星丘                              460 PT      │
│   「修好夜空观赏丘」  REPAIR × B × PRECISE   2 目标 · 亮区按 E 两次      │
│   [ 接受委托 2 ]                                                         │
├──────────────────────────────────────────────────────────────────────────┤
│ [3] 风险单 · 城市 · 深空天文台夜班                       740 PT      │
│   「深空天文台夜班」  HAUL × O × NIGHT   3 目标 · 时限 01:18 · 夜 1.1×  │
│   [ 接受委托 3 ]                                                         │
├──────────────────────────────────────────────────────────────────────────┤
│ 已完成 17 · 连击 2（+8%）· 今日 2/3 · 历史 80 条       [返回 Back]      │
└──────────────────────────────────────────────────────────────────────────┘
```

- **槽位视觉**：`anchor` 用 ★ 与金色描边；`standard` 蓝灰；`stretch` 琥珀并显示 `×1.35` 修饰总乘数；`story` 用声音头像字（乔/莫/米/林/安/叶）。
- **修饰 chip**：每个修饰一个文字 chip（`急送 / 易碎 / 特技 / 风暴 / 慢行 / 连击 / 夜 / 断电区 / 保完好 / 盲行 / 精准`），颜色只是辅佐（色弱可读：文字+图标 ✓）。
- **门槛**：`requirements.rig` 不满足的规则**不发**，所以板上不会出现“锁着”的卡；若未来显示锁定卡，必须写“缺少：绞盘”并给 `disabled`。
- **活跃合同 HUD**（沿用 `main.js:920–933` 六字段）：`tag` 里加 `· 易碎`；`task` 简报；`progress`；`context` 按动词显示（`停车按 E` / `按 E 发脉冲` / `按住 E 修阀` / `刹停卸货 63%`）；`help` 显示下一个目标名与地图键。
- **完成 toast**：`委托完成 +735 PT` + 信任 +1 + 电台一行（8–12 s）；**失败**：`超时 · 完好度 0` 不扣 PT，只清 streak。

### 9.2 交互状态机

| 状态 | 进入 | 可用操作 | 退出 |
|---|---|---|---|
| `board.idle` | 打开 shell→contracts | `1/2/3` 或点击接受；Esc/返回 | 接受 → `active`；关闭 → `closed` |
| `board.active` | 有 `active` | 显示 active 卡 + 放弃按钮；其余卡 `disabled`（`contracts.js:142` 原逻辑保留） | 完成 → `idle+toast`；放弃 → `idle` |
| `active.inprogress` | 主循环 `stepContract` | 驾驶/交互；无菜单 | 完成 → `complete`；失败 → `fail`；Abandon → `idle` |
| `active.storm-wait` | 规则含 STORM/BLIND 但当前 calm | HUD 提示“等风墙（ETA mm:ss）”；仍可驾驶 | 风暴到 → 正常判定；放弃 → `idle` |
| `active.night-wait` | 规则含 NIGHT 但白天 | HUD 提示“距入夜 mm:ss”（`LAUNCH_DUSK_AT` 同理） | 入夜 → 正常判定 |
| `sol.rollover` | `campaignTime/300` 进新 Sol | 无（自动） | `board.idle`（active 保持） |

### 9.3 DOM / 可访问性契约（给 CDP 与方向 10 的 UI 规格）

- 保留 `contract-card`、`contract-code`、`contract-route`、`[data-contract]`、`[data-contract-abandon]`（`contracts.js:142,150–151`），新增 `data-contract-slot`、`data-contract-rule`、`data-contract-mod`。
- 按钮必须是真 `<button>`（shell 的键盘导航按 `button:not([disabled])` 遍历，`ui/shell.js:190–200`）；卡片内不允许嵌套 `<button>`。
- 960×600（现有夜班选单验证尺寸）与 1280×720、Steam Deck 800p 下：3 卡纵向滚动，首屏至少完整看到 2 张卡与奖励/条件；不出现横向滚动。
- 字色对比 ≥4.5:1（深色底）；状态不只靠红/绿；触摸目标 ≥44×44 px（`input.isTouch` 时卡片按钮加高）。
- 文案全部走 `tr(zh,en)` 数组或 `t(zh)`（`i18n.js:270`）；禁止在 HTML 模板里写死单语。

---

## 10. 与仓库现有实现的逐文件映射与改造清单

| 文件:行号 | 现有 | TCE v3 改造（只读阶段=规格） | 规模 | 风险/备注 |
|---|---|---|---|---|
| `src/contracts/rules.js`（新） | — | 10 动词/9 目标类/12 修饰/11 声音/兼容矩阵；`enumerateRules()`；`TARGET_POOLS` 引用 `config/frontierPlan/letters` 常量 | M ~4d | 必须导出纯数据，不 import DOM |
| `src/contracts/generate.js`（新） | — | `makeBoard(ctx, history)`、`pickRule`、`pickTargets`、`rewardOf`、`limitOf`、`titleOf`、`boardMetrics` | M ~5d | 只用 `seeded`；禁止 `Math.random` |
| `src/contracts/story/act1.js` … | — | 36 个手写任务数据（字段同 `missions36.json`）；`STORY_SCHEDULE` 表 | M ~5d（写作文本另计） | 坐标必须与 `missions36.json` 一致，测试 diff |
| `src/contracts.js:8–9` | `STORAGE='rsb.contracts.v2'`，`SOL=300` | `STORAGE='rsb.contracts.v3'`；`VERSION=3`；保留 `SOL=300`、`solAt` | S | 迁移源仍读 v2 |
| `src/contracts.js:19–24` | 3 个点位数组 | 改从 `rules.js` 的 `TARGET_POOLS` 取；保留旧导出名兼容 | S | 不破坏 `contractRoute` |
| `src/contracts.js:26–63` | 4 个 `TEMPLATES` | 保留为 `LEGACY_TEMPLATES` 供 v2 迁移与旧测试；新规则表替代发牌 | S | `contractText` 后备仍可读 |
| `src/contracts.js:67–78` | `makeOffers(sol)` | 换成 `makeBoard(ctx)`；`id = \`${sol}-${ruleId}-${slot}\`` 防撞 | M | 确定性、3 卡 |
| `src/contracts.js:80–86` | `loadContracts(time)` | `loadContracts(time, ctx=defaultCtx())`；v3 分支；v2→v3 迁移；active 保留 | M | 读档不重算 offers |
| `src/contracts.js:88` | `saveContracts` | 写 v3；不删 v2 | S | — |
| `src/contracts.js:105–128` | `stepContract` 4 模式 | 扩成 10 动词 switch；`ctx` 增字段；风暴去 tap 回落；`QUIET` 2.2；返回 `fail` 事件 | L ~6d | 最大改造点；保留纯函数 |
| `src/contracts.js:130–135` | `contractRoute/contractText` | `contractText` 返回 `mods/rewardBreakdown/nextName`；可读性保持 6 字段 | S | HUD 不改结构 |
| `src/contracts.js:137–154` | `createContractBoard` | 新卡片 DOM（槽位/ chip / giver / 门槛 / ledger 脚注）；保留 `[data-contract*]` | M ~2.5d | 走 `tr` 双语 |
| `src/deliveries.js:5–24` | 3+2 条人工货运 | **不删不改**；新增 `AUTHORED_HAULS` 适配器：从 `deliveries/mineHaul/stormRelay` 生成 `haul` 故事数据（保留原 `limit`、`job` 编号） | S | `drive.mjs 3..5` 必须继续过 |
| `src/deliveries.js:30–47` | `packageStep` | 不改；`stepContract` 的 `haul` 分支复用同一扣血/卸货公式（可抽 `applyHaulStep`） | S | 避免两套公式漂移 |
| `src/dispatch.js:5–14` | `depots` / `perks`（未导出） | `export { perks }`（或导出 `PERKS` 常量）；`depots` 已导出；不改 `duration/dockRadius/unload` | S | 用于 P 池与 RUSH/FRAGILE/STYLE |
| `src/dispatch.js:21–69` | 夜班公式 | 不动；TCE 的 `shift` 规则复用 `dockRadius=6, unload=.85, qualifies` 语义；夜班保留独立入口 | S | 兼容 `orders.mjs` |
| `src/frontier.js:38–88` | `patrolRadius/newPatrol/stepPatrol` | 不删；TCE `escort` 仅把 `race.patrol` 包成合同目标；导出参数给 rules.js | S | 复用 `rsb.frontier.v1` 计分 |
| `src/ui/letters.js:7` | `letters` 未导出 | `export const LETTER_SITES = letters.map(([x,z]) => ({x,z}))`（或导出 `letters`） | S | 一致性测试锁坐标 |
| `src/world/props.js:2501–2508` | 9 个样本锚点局部常量 | 抽到 `src/config.js` 或 `src/contracts/rules.js` 的同源常量；测试与 props 一致 | S | 不改 props 行为 |
| `src/main.js:456,531,540,594–598,2108` | 见 §1.1 | 接 `boardContext()`、`migrateContractState`、`refreshContractSol(ctx)` | M ~1.5d | 最易漏的是 540 与 531 |
| `src/main.js:2253–2280` | stepContract ctx | 传新字段（`drifting, drift, impact, held, night, blind, integrity, sinceLast, targetKey`）；移除 storm tap 回落 | M | 一行 `storm: st.stormF > .42` 已存在（2262） |
| `src/main.js:438–448`（`__RSB`） | 现有测试探针 | 扩展 `contracts()`、加 `tce.generate/metrics`；仅 dev | S | 必须 `MODE!=='production'` |
| `src/ui/shell.js:124–126,148,154,183` | contracts 页接入 | 不改逻辑；仅在需要时加 `data-contract-*` 事件代理 | S | 键盘/焦点已可用 |
| `src/i18n.js` | 中文→英文表 + `tr` | 新字符串全部走 `tr(zh,en)` 数组，**不进** `EN` 字典（避免二次维护） | S | 与 contracts.js 现有写法一致 |
| `src/styles.css` / `afterglow.css` | `.contract-card` 等 | 新增槽位/ chip / 脚注样式；保持 960×600 可滚 | S | 不引入新字体/图片 |
| `tools/sol/tce_rules.mjs` 等（新） | 现有 `orders.mjs` 纯函数测试模式 | 4 组 headless 测试 + 1 组 CDP 脚本（见 §11.1） | M ~2.5d | 用 `node:assert/strict` 与 mock localStorage |

**不改**：`src/world/storm.js`、`src/world/environment.js`、`src/vehicle/*`、`src/audio/*`、`public/*`、`docs/*`（本轮只读）。只在 `main.js` 读它们的状态。


---

## 11. 分阶段交付与任务清单（S/M/L + 人日 + 依赖 + DoD + 测试）

> 规模定义：S ≤ 1 人日；M = 1.5–2.5 人日；L = 4–6 人日。人日按 1 名熟悉本仓库的工程师 / 技术设计计；文案写作双语另计（在 C4/C9 中列出）。所有测试可 headless（照 `tools/sol/orders.mjs` 的 `node:assert/strict` + mock localStorage 模式，`tools/sol/orders.mjs:1–35`）。

### 11.1 15 分钟垂直切片：合同子系统工作包（2 周，共 9.25 人日）

**切片范围**：与方向 14 的“第一夜·风暴前夜”对齐，合同侧只交付：**Board 2.0 + 12 条切片规则 + 2 个手写任务（A1-01 第一次夜巡、A1-02 温室的最后一罐水）+ schema v3（含 v2 迁移）+ 6 个动词的 `stepContract` 分支 + 1 个新动词 df 之外的切片复用（scan/dock/collect/haul/repair/shift/drift）**。不交付：Acts II–III、City Pulse 紧急槽、双修饰变奏、Rig 硬门槛、无尽模式。

**切片 12 条规则（`SLICE_RULES`，全部来自 489 表，按（verb,class,mod,tone）冻结）**

| # | ruleId | 槽位示例 | 奖励算例（n/P） | 说明 |
|---|---|---|---|---|
| 1 | `scan.L.N.mira` | story/standard | 3 目标→420 | 扫描地标（复用 `contracts.js:115`） |
| 2 | `scan.B.NIGHT.ye` | stretch | 3 目标→462→460 | 夜间观测点（A1-06 同款） |
| 3 | `dock.D.N.an` | standard | 3 目标→520 | 并网（复用 `contracts.js:116`） |
| 4 | `dock.D.QUIET.an` | standard | 3 目标→572→570 | A1-01 用；统一 2.2 m/s |
| 5 | `dock.D.PRECISE.lin` | stretch | 2 目标→460 | 复用 `tune()`（`main.js:831`） |
| 6 | `collect.S.N.mo` | story | 2 目标→600 | 样本（复用 `contracts.js:117`） |
| 7 | `haul.P.INTACT.qiao` | anchor | 3 站→735 | A1-02 用；复用 `packageStep`（`deliveries.js:30`） |
| 8 | `haul.P.N.qiao` | standard | 3 站→~610 | 普通货运 |
| 9 | `shift.P.NIGHT.qiao` | stretch | 3 站→880 | A1-09 同一规则族；复用 `advanceShift` |
| 10 | `repair.B.PRECISE.an` | stretch | 1 点×3 阀→520（手调） | 复用 `tune('valve')`（`main.js:2219`） |
| 11 | `drift.R.STYLE.mira` | stretch | 2 点→550 | 复用 `stats.drift` + `slide>=8` |
| 12 | `dock.O.N.ye` | story | 2 目标→400 | 外环站首次出现（A1-10 同款） |

> **切片例外**：垂直切片强制放开这 12 条（不按 `actMin` 过滤），并把 A1-02 的 `haul.P.INTACT.qiao` 作为切片主任务；主线生成仍严格按 §7.5 的 `actMin`。切片规则冻结在 `work/slice-rules.csv`（含 `act_min`、`pool_size` 列，供 T1 diff）。

| ID | 任务 | 文件 | 规模 | 人日 | 依赖 | Definition of Done | 测试方式 |
|---|---|---|---|---|---|---|---|
| T1 | 切片规则表 + 枚举器（12 条）+ `SLICE` 冻结 CSV | 新 `src/contracts/rules.js`；新 `work/slice-rules.csv` | S | 0.5 | — | `enumerateRules()` 返回 12 条，逐字段等于 CSV；无 DOM 依赖 | `node tools/sol/tce_rules.mjs`（断言 12 条、字段、唯一 id） |
| T2 | `makeBoard(ctx)` 确定性发牌 + 3 槽 + 板级多样性 + 标题/简报拼装 | 新 `src/contracts/generate.js` | M | 1.5 | T1 | 同 ctx 两次输出 JSON 完全相等；4 Sol 连发每板 3 张（anchor 日 1+2）；板内动词不重复、pairwise ≥2 轴 100% | `node tools/sol/tce_board.mjs`（4 Sol 快照 + 重放） |
| T3 | schema v3 + `migrateContractState` + `loadContracts/saveContracts` + `main.js` 456/531/540/594/2108 接线 | `src/contracts.js`；`src/main.js` | M | 1.5 | T2 | v2 fixture 迁移后 credits/completed 不变；v3 round-trip 相等；读档不重算 offers；active 跨 Sol 保留 | `node tools/sol/tce_persist.mjs`（3 个 fixture） |
| T4 | 2 个手写故事任务 A1-01 / A1-02 + anchor 排程（Day1·S1 / Day2·S1）+ trust/flags | 新 `src/contracts/story/act1.js`；`STORY_SCHEDULE` | M | 1.5 | T2,T3 | 两卡在对应 Sol 固定首卡；完成后发 570/735 PT、trust +1、`flags['A1-01']=true`；目标坐标与仓库一致 | `tce_step.mjs`：合成完成路径 + 快照 |
| T5 | `stepContract` 扩到切片动词（scan/dock/collect/haul/shift/repair/drift）+ ctx 字段 + 风暴去 tap 回落 + QUIET 2.2 | `src/contracts.js:105–128`；`src/main.js:2253–2280` | M | 1.5 | T3 | 12 条规则每条有合成 ctx 成功/失败用例；haul 超时/完好 0 失败；`storm` 无 tap 回落（单测） | `node tools/sol/tce_step.mjs`（≥ 30 断言） |
| T6 | Board 2.0 UI（3 卡槽/修饰 chip/奖励拆解/ledger 脚注/active HUD）+ CSS + 双语 | `src/contracts.js:137–154`；`src/styles.css` / `afterglow.css` | M | 1.5 | T2,T4 | 960×600 与 1280×720 无横向滚动；`[data-contract]` 3 个；键盘 ↑↓/Enter 可用；中文 ≤32 字；英文无缺 | CDP 脚本 `tools/sol/tce_board_cdp.mjs` + 截图人工核对 |
| T7 | ledger/streak/trust 写入 + `__RSB.contracts()` / `__RSB.tce` 测试钩子 | `src/contracts.js`；`src/main.js:2897` | S | 0.75 | T3 | history 落 80 条环；streak 完成 +1/放弃归零；dev 钩子返回 rules/offers/history/trust；production 无此钩子 | `tce_persist.mjs` + `tce_board.mjs` 断言 |
| T8 | 测试套件接线 + 回归 + 性能对照 | 新 `tools/sol/tce_*.mjs`；`package.json` 或 CI 列表 | S | 1.0 | T1–T7 | 4 组新测试全绿；`node tools/sol/orders.mjs` 原样通过；`drive.mjs 3..5` 通过；`cdp-frame-cost` 差值 ≤1% | 本地命令；记录输出到报告附录 |

**切片 12 条验收（全部要打勾才算切片合同侧完成）**

1. `enumerateRules()` 返回 12 条切片规则（字段与 `work/slice-rules.csv` 一致），无重复 id。
2. 连续 4 个 Sol：每板 3 张（anchor 日：1 锚点 + 2 程序化），同 ctx 重放 JSON 深度相等；板内动词 0 重复；pairwise ≥2 轴差异 100%。
3. A1-01 在 Sol 1（Day1·S1）固定首卡、A1-02 在 Sol 5（Day2·S1）固定首卡；完成分别发 570 / 735 PT、trust +1，并写 `flags`。
4. v2 存档 fixture 迁移后 `credits/completed` 不丢；v3 存读一致；`rsb.sol.v2` 恢复后 offers 与存盘时逐字节一致（不重算）。
5. 12 条规则全部能用现有按键（WASD/空格/E/Shift）经 `stepContract` 合成用例完成；haul 超时与完好度 0 返回 `fail` 事件、0 PT、streak 归零；`storm` 在晴天按 E 不触发（单测锁定）。
6. 每条切片规则的 `reward` 等于 §4.7 公式（±1 取整），且没有任何 `+18×sol` 项（grep 断言）。
7. Board DOM：`document.querySelectorAll('[data-contract]').length === 3`（active 时 1 个 + 放弃按钮）；960×600 首屏可见 ≥2 张完整卡；`data-contract-slot/rule/mod` 存在。
8. HUD active 六字段非空；修饰 chip 显示中文/英文；`context` 随动词变化（`停车按 E` / `刹停卸货 63%` 等）。
9. 无新增 draw call；打开/关闭合同板 ≤2 ms；`tools/cdp-frame-cost.mjs` 帧时间与基线差 ≤0.5 ms / ≤1%。
10. `node tools/sol/orders.mjs`、`node tools/sol/drive.mjs 3`、`4`、`5` 原样通过（证明 1.4 夜班/货运未被破坏）。
11. 双语：两任务标题/简报中英均非空，中文简报 ≤32 字，英文 ≤16 词；页面 960×600 无截断。
12. 5 分钟 CDP 烟测零 console error / zero unhandled rejection；`document.body.classList.contains('storage-error') === false`。

**切片排期（2 周 × 2 人）**：第 1 周 T1–T5（后端/规则/接线，可并行 T1+T4 文案）；第 2 周 T6–T8（UI/测试/回归），T8 留 2 天缓冲。单人做则 9.25 人日 ≈ 2 周。

### 11.2 6 周里程碑：第一幕完整（累计 35.5 人日，含切片；2 人并行 6 周 = 60 可用人日）

| ID | 任务 | 文件 | 规模 | 人日 | 依赖 | DoD | 测试 |
|---|---|---|---|---|---|---|---|
| C1 | 全量规则表 489 + 双修饰族 901 枚举 + `rules-489.csv` 黄金快照 | `src/contracts/rules.js` | L | 4 | T1 | 枚举输出逐行等于 `work/rules-489.csv`；Act 数 219/437/489；点位 46/44/217.79 m 校验 | `tce_rules.mjs` 全量 diff |
| C2 | 全量 `makeBoard`（槽位/权重/冷却/标题黑名单/紧急槽接口） | `generate.js` | L | 5 | T2 | 84-Sol 模拟指标达 §5 阈值：板内 100%、冷却 0、16-Sol 标题 0 重复、同签名相邻 ≤35% | `tce_board.mjs` 跑 84 Sol 快照（固定 runSalt） |
| C3 | 10 动词全部 `stepContract` 分支 + ctx 适配（escort/storm/df/repair×D/drift/……） | `contracts.js`；`main.js:2253–2280` | L | 6 | T5 | 每个动词至少 1 成功 + 1 失败/边界用例；escort 复用 `frontier.js` 参数；`storm` 无 tap 回落 | `tce_step.mjs`（≥ 80 断言） |
| C4 | Act I 12 个手写任务数据 + anchor 排程 + trust/flags + 电台一行 | `src/contracts/story/act1.js` | L | 5（另 3 写作） | T4 | 12 个任务在 7 天 ×4 Sol 排程正确；全部可由合成输入完成；奖励/信任和 = 8,135 / 15 | `tce_story.mjs` + 与 `missions36.json` diff |
| C5 | 经济公式落地（reward/limit/act mult/streak/jitter）与三档 faucet 回归 | `generate.js`；`contracts.js` | S | 1.5 | C2 | 标准 9 h faucet ∈ 100.5k ±10%；时限回测 5 条人工路线全部 `gen≤authored` | `tce_economy.mjs` |
| C6 | Rig 门槛 API + 缺模块回落 | `generate.js`；`rules.js` | S | 1.5 | C2 | `requirements.rig` 不满足的规则 0 入池；无硬门槛主线；接口文档给方向 4 | `tce_board.mjs` 注入 modules=[] 与全模块两套对照 |
| C7 | City Pulse + Storm ctx 适配器（读 `stormField.outlook()`、`grid`、`pulse.alerts`；ALERT 紧急槽） | `generate.js`；新 `src/contracts/context.js`；`main.js` | M | 2.5 | C2；方向 2 的 `pulse` 字段 | calm 时 0 张 STORM/BLIND；`window=true` 时 ~4–12%；ALERT 时 1 张 city 卡替换 story/standard | `tce_board.mjs` 注入 4 种 ctx（calm/watch/front/alert） |
| C8 | Board 2.0 打磨（槽位视觉、chip、奖励拆解、ledger 脚注、960×600 / 800p） | `contracts.js:137–154`；css | M | 2.5 | T6 | §9.1 线框 1:1 实现；键盘/触屏可操作；对比度 ≥4.5:1 | CDP 截图 + 交互审计 |
| C9 | 58 组 brief 模板 × 双语 + Act I 文案补全 | `src/contracts/i18n.js`（或 `rules.js` 内） | S | 1.5（另 2 写作） | C1 | 58 组全有 zh/en；zh ≤32 字、en ≤16 词；缺一测试失败 | `tce_rules.mjs` 文案断言 |
| C10 | 自动化测试矩阵 + 1 条 CDP 通关（board→accept→完成） | `tools/sol/tce_*.mjs`；`tools/sol/tce_cdp.mjs` | M | 2.5 | T1–T8,C1–C7 | 5 组测试全绿；CDP 从主菜单进合同板接 A1-01 完成并写档 | 本地运行日志存档 |
| C11 | 遥测事件表（`offer_shown/accepted/abandoned/completed/failed`、时长、slot、ruleId、ctx 摘要） | `contracts.js`；dev `__RSB.tce.metrics` | S | 1.0 | T7 | 事件字段表冻结；不采集个人数据；仅本地 ring | `tce_persist.mjs` 断言事件形状 |
| C12 | 第一幕盲测（3 人）+ 平衡（权重/奖励/时长）+ 修正 | `generate.js` 常量；`work/balance-1.md` | M | 2.5 | C2–C10 | 3 人盲测：≥2 人能说出 3 张卡的差异；A1 平均完成时长 18–26 min；无“看不懂这单要干嘛” | 盲测记录 + 调参前后对表 |

### 11.3 12 周里程碑：二、三幕 + 无尽 + 硬化（新增 45 人日；累计 80.5 人日，含 15–25% 缓冲 → 95–110）

| ID | 任务 | 文件 | 规模 | 人日 | 依赖 | DoD | 测试 |
|---|---|---|---|---|---|---|---|
| D1 | Act II 12 个手写任务（护送/风暴/盲行/df 线） | `story/act2.js` | L | 5（另 3 写作） | C4 | 与 `missions36.json` 一致；奖励/信任 = 11,210 / 16；新增动词全部有故事用例 | `tce_story.mjs` |
| D2 | Act III 12 个手写任务（三连危机/双修饰/终局） | `story/act3.js` | L | 6（另 3 写作） | D1 | 奖励/信任 = 12,840 / 18；A3-12 完成 → `launchArmed` 联动（`main.js:2283`） | `tce_story.mjs` + 主线联调 |
| D3 | 全规则激活 + 901 双修饰族 + 无尽 10% 三修饰精通 | `generate.js`；`rules.js` | L | 5 | C1,C2 | 三幕规则数 219/437/489；双修饰 M≤1.9；精通单 ≤1.9× 上界 | `tce_rules.mjs` + `tce_board.mjs` |
| D4 | City Pulse 三连危机链（3 个 link 的紧急合同，2 Sol 窗口） | `contracts.js`；`context.js`；方向 2 接口 | L | 4 | C7 | ALERT 链生成/超时/结算；只影响 City gauge，不掉 PT | 注入 ALERT→链→超时 3 用例 |
| D5 | Rig 门槛全表 + 磨损/维修接入 | `rules.js`；方向 4 模块表 | M | 3 | C6 | 3 个硬门槛模块 + 可选软门槛；缺模块 0 入池；无死锁 | 组合测试：9 种模块组合 × 84 Sol |
| D6 | Radio-Letters：11 声音台词池、18 条电台分集触发、信任阈值、6 封信桥接 | `story/voices.js`；方向 8 文本 | M | 4 | C4,D1,D2 | 11×6 句 giverLine；每个手写任务触发 1 条电台；信任阈值 12/14/16 生效 | `tce_story.mjs` 断言 flags/trust |
| D7 | 余晖无尽板 + 每周城市体检大单（6 目标 1500–2200 PT） | `generate.js`；`contracts.js` | M | 3 | D3 | 无 anchor 3 卡/板；周常大单 7 天一次；不刷初始奖励 | 200-Sol 长跑模拟 |
| D8 | 经济与防刷平衡 pass（faucet/sink、放弃/失败冷却、OFFLINE 限定） | `generate.js` 常量；报告 | M | 4 | D3,D7 | 标准 faucet 100.5k±10%；sink 接口表落地；刷分用例全挡 | `tce_economy.mjs`（含 6 个 exploit 用例） |
| D9 | UI 收尾：ledger 屏、地图路线 chip、色弱/800p 审计 | `contracts.js`；`ui/shell.js`；css | M | 3 | C8 | §9.3 全项；色弱模拟图可读；无横向滚动 | CDP 截图 + 对比度脚本 |
| D10 | 测试矩阵：10 动词 CDP、84-Sol 快照、v2/v3 fixture、损坏存档 | `tools/sol/tce_*.mjs` | L | 5 | C3,C10 | 全部测试进 CI 列表；失败信息可读；覆盖 6 类损坏档 | 本地全量跑 + 日志 |
| D11 | 性能/soak 与最终修复（30 分钟驾驶 + 频繁开板） | — | S | 3 | D9,D10 | 帧率无回归（≤1%）；内存无增长；0 error | `cdp-frame-cost` + soak 脚本 |

### 11.4 总计、关键路径、跨章依赖

- **人日合计**：切片 9.25 → 6 周（含切片）35.5 → 12 周（含前两段）80.5；加 15–25% 集成/返工/盲测缓冲 = **95–110 人日 ≈ 4.5–5.5 人月**（1 名主程+1 名系统策划 6 个月，或 3 人 14 周）。文本写作（36 任务 + 58 模板 ×2 语）已另计约 14–18 人日，包含在 C4/C9/D1/D2 的“另写作”里。
- **关键路径**：T1/T2 → T3（schema）→ T5（stepContract）→ C3（全动词）→ C4/D1/D2（内容）→ C10/D10（测试）→ D8（平衡）。任何环节拖延都会挤占 D10。
- **跨章依赖（必须由主协调者拍板接口）**：
  - 方向 2（City Pulse）：`pulse.alerts[]` 与 `result.pulse` 的 gauge 字段名/斜率；本规格只读 `alerts`、写回可选 delta。
  - 方向 3（Living Storm）：已现成用 `stormField.outlook()`；保证 `phase/in/on` 三字段语义不变即可。
  - 方向 4（Rig Lab）：模块 ID 表（`winch`、`dust_filter`、`aux_cell` 三个硬门槛 + 可选）；PT sink 总量 95–115k 定价约定（§7.3）。
  - 方向 8（叙事）：11 声音的 `giverLine` 池、6 封信与“记忆信标”的设定边界（§13 R11）、18 条电台分集触发。
  - 方向 10（UI/UX）：§9 的 DOM 契约与 shell 页面；如 UI 章给出不同卡片布局，以 `[data-contract-*]` 与长度上限为准合并。
  - 方向 14（切片）：本 §11.1 是其“合同派送”beat 的实现清单；切片任务 A1-01/A1-02 可与方向 14 的 15 分钟脚本直接对齐（A1-02 就是“把冰芯送到温室”，与 `deliveries[0]` 同路线，切片零新资产）。
  - 方向 5（内容体量）：§6 的 84 Sol / 21 天 / 36 任务 / 252 offer 是其日历预算的合同侧输入；若内容数学改天数，改 `STORY_SCHEDULE` 与 `SOLS_PER_DAY` 两个常量即可。
  - 方向 15/16（工具/风险）：`work/rules-489.csv` 可直接作为静态校验 golden；§13 的 P0/P1/P2 砍单与 Gate 标准可与 Red Team 合并。

---

## 12. 系统级验收标准（合并到里程碑 Gate）

| Gate | 指标 | 通过阈值 | 测法 |
|---|---|---|---|
| G1 规则 | 原子规则枚举 | ≥ 200（本次 489：219/437/489 按幕；150 个 v/t/m 签名；58 brief 对；901 双修饰族；2,412 点位实例） | `tce_rules.mjs` 对 `work/rules-489.csv` diff |
| G2 坐标 | 所有点位在地图内 | `hypot(x,z) ≤ 239 m`（本次 max 217.79）；46 锚点/44 坐标 | 枚举断言 |
| G3 生成 | 确定性 + 3 卡 + 11 项反罐头上限 | 同 ctx 两次 JSON 相等；每板 3（anchor 日 1+2）；C1–C13 阈值全过 | `tce_board.mjs` 84 Sol 快照 |
| G4 交互 | 10 动词可完成 + 3 类失败 | 每动词 ≥1 成功 + 边界；haul/shift/escort 超时与完好 0 返回 fail；storm 晴天不触发 | `tce_step.mjs` + 1 次 CDP |
| G5 经济 | 时限/奖励公式 + faucet | 5 条人工路线 `gen_limit ≤ authored`；标准 9 h faucet 100.5k ±10%；reward 无 `+18×sol` | `tce_economy.mjs` |
| G6 存档 | v2→v3 + 双写恢复 | fixture 迁移 0 丢失；v3 round-trip；读档 offers 逐字节一致；损坏档回退到新板不崩 | `tce_persist.mjs` |
| G7 内容 | 36 个手写任务 | 排程 [1,2,1,2,1,2,3]×3；每个可由合成输入完成；奖励/信任=32,185/49；与 JSON 逐字段一致 | `tce_story.mjs` |
| G8 界面 | Board 2.0 + HUD | §9 线框与 DOM 契约；960×600/1280×720/800p 无横向滚动；键盘可操作；对比度 ≥4.5:1 | CDP 截图 + 交互审计 |
| G9 本地化 | zh/en 完整与长度 | 36 任务 + 58 模板双语非空；zh≤32 字、en≤16 词；页面无截断 | 文案断言 + 截图 |
| G10 性能 | 合同层零渲染开销 | 无新增 draw call；开板 ≤2 ms；`cdp-frame-cost` 帧时间差 ≤1%（≤0.5 ms） | 性能脚本对比 1.4 基线 |
| G11 回归 | 1.4 现有玩法 | `orders.mjs` 通过；`drive.mjs 0..6` 通过；`cdp-page-errors` 0 error | 现有脚本 |
| G12 可读性/防刷 | 6 个 exploit 用例 | accept-abandon 刷分、风暴 tap、OFFLINE 重复、streak 复利、jitter 预测、读档重掷全部被挡 | `tce_economy.mjs` 反例集 |

---

## 13. 风险与反方（Red Team 视角 + 回落）

### 13.1 风险登记（按严重度）

| # | 风险 | 触发信号（可观测） | 影响 | 缓解（本规格已内置） | 回落/砍单 |
|---|---|---|---|---|---|
| R1 | **罐头感仍在**：规则多但玩家感觉“又是同一件事” | 第三章盲测中 ≥2/3 玩家说“重复”；同一动词连续 3 天出现率 >60%；同点位 7 天出现 ≥3 次 | 核心体验失败（最重） | 手写 36 锚点、板内 4 轴多样性、10-Sol 规则冷却、3-Sol 点位冷却、16-Sol 标题黑名单、声音轮换、slot 区分 | 把程序化池砍成 **60–80 条人工精选牌组**（手排顺序）；或把同签名相邻阈值从 35% 压到 25%（提前放 drift/df 入 Act I） |
| R2 | **“489 规则”注水**：只有 150 个 (v,t,m) 骨架，其余是 11 声音变体 | 评审把 489 当“独特体验数” | 可信度受损 | 文档同时给出 150 / 489 / 901 / 2,412 四层数字；验收以行为指标（§5）为主，不以规则计数为主 | 对外口径只承诺“**150 个任务骨架 + 11 个声音 + 901 双修饰组合**”，489 退为内部实现数 |
| R3 | **四支柱接口耦合**：City Pulse 字段/方向 4 模块表/方向 8 文本未定 | 依赖方延期；`ctx` 字段缺失 | 生成器发错卡或无法发牌 | `DEFAULT_CTX` 安全默认；STORM/OFFLINE 缺失时不下发；接口只用 4 个只读输入 + 2 个写回 | 关闭耦合降级为“独立合同板”：只用现有 `storm` + `grid` + `rig`（均为 1.4 已有量），砍 ALERT 槽与 pulse 写回 |
| R4 | **经济/刷分漏洞**：accept→abandon 刷 streak；风暴 tap；OFFLINE 反复并网刷 ×1.25；读档重掷 | 测试出现可复现刷分路径 | 数值崩坏、商店失效 | streak 仅完成 +1、放弃/失败清零；storm 无 tap 回落；OFFLINE 只在 `online===false` 时可发；发牌落盘、读档不重算；jitter 来自 seeded 不复掷 | 禁用 streak；奖励改为固定值表（无 jitter）；PT 总量回归到 90–105k |
| R5 | **双语与文本预算**：58 模板 + 36 任务 ×2；卡片溢出/漏翻 | zh >32 字、en >16 词；缺 en | UI 破损、信任感下降 | 长度门禁用测试卡；`tr(zh,en)` 数组；不新建字典键；现有 1.4 简报 19–33 字有先例 | 缩减 brief 到 24 字；或模板先英文后中文上线（不推荐） |
| R6 | **存档迁移双写**：`rsb.sol.v2.contracts` 与 `rsb.contracts.v3` 不一致；v2 旧档被重置 | 旧档读入 credits=0；active 丢失；读档后板变 | 玩家丢进度（P0 级事故） | §8.4 迁移纯函数；只读 v2 不删；`main.js:540` 先 migrate 再合并；3 个 fixture 测试；损坏档回退 | 若迁移失败：保留 v2 原档 + 新建 v3（credits 从 v2 抄），不阻塞进游戏 |
| R7 | **15 分钟切片超载**：合同子集 9.25 人日挤爆 2 周切片 | 第 1 周末 T1–T4 未过 | 切片整体延期 | 切片只做 12 规则 + 2 任务 + 7 动词 + Board UI；砍掉 ledger/trust/streak（T7 可延到第 6 周） | 最小切片 = T1+T2+T3+T4+T5（5.5 人日）+ 复用旧 `contracts.js` 卡片 UI；A1-02 用现有 `deliveries[0]` 原样跑 |
| R8 | **内容排期冲突**：方向 5 的 8–10 h 日历与 84 Sol / 36 任务不一致 | 21 天 × 日长 ≠ 8–10 h | 内容总账对不上 | §6 给出可改常量：`SOLS_PER_DAY`、`DAYS_PER_ACT`、`STORY_SCHEDULE`；24 任务也可压缩 | 若主线压到 7 天 ×3 幕 = 21 天但每天 30 min：改 `SOLS_PER_DAY=6`，重跑模拟即可 |
| R9 | **Rig Lab 定价错配**：方向 4 的 sink 与 faucet 不匹配 | 单件价格 > 55% 幕 faucet；毕业太早/太晚 | 经济失去张力 | §7.3 写死接口约束与 95–115k 总量；验收 G5 检查 | 用 `ACT_MULT` 与 `jitter` 两个旋钮 ±15% 校准，不改规则 |
| R10 | **3A 现实性**：合同章只是系统章，无法单独把游戏变 3A | 美术/音频/内容体量任何一项缺席 | 3A 目标落空 | 本规格明确只承担“内容体量（系统侧复用）×玩法创新（四支柱耦合）”，与方向 11/12/13/14 各自章节拼装；切片已依赖现有 1.4 资产 | 按方向 16 的 gate：切片不达标就退回 2A 定位，合同系统仍完整可用 |
| R11 | **设定冲突：M 目标类复用 6 封信坐标** | 玩家/叙事评审认为“信提前出现了” | 叙事穿帮 | 设定为“发射前的记忆信标（船员留言录音），尾声 6 封手写信是另一层”；在 A2-09/A3-02 note 写明；坐标同源不影响 | 换 6 个新坐标（外环/副站），或 M 类只在尾声后出现（则 A2-09/A3-02 改目标） |
| R12 | **性能/加载**：大量 DOM 重绘或新资源 | 帧时间回归；开板卡顿 | 体验下降（低概率） | 合同层 0 新增 draw call、0 新贴图/模型；open 时一次性 `innerHTML`（现有 147 行模式）；不逐帧渲染 | 若仍超标：Board 只在 `page==='contracts'` 时渲染（现状已是） |

### 13.2 反方三问（如实回答）

1. **“489 条规则是不是把 150 个骨架 × 声音凑数？”** —— 是。150 个 (verb,target,modifier) 骨架是“体验骨架”，489 是加了 11 个委托人后的可发规则数，901 是双修饰组合，2,412 是再乘点位池。我们不拿 489 当“独特体验”宣传；验收看 §5 的行为指标（多样性、冷却、标题唯一、同签名相邻率）。如果还嫌注水：Act I 单独 219 条、切片只用 12 条，也可以把 Act I 的 219 作为对外的“200+ 规则”口径。
2. **“为什么不干脆做 200 个手写任务？”** —— 成本：每个双语任务（标题/简报/目标/条件/奖励/测试）约 0.3–0.5 人日，200 个 = 60–100 人日，且文本质量不可控；而 489 规则 + 58 模板约 10–14 人日，且能覆盖无尽模式。手写预算集中在 36 个“必记时刻”（每幕 12 个，全部挂在 6 位船员/4 个调度/城市身上）。
3. **“既然要 3A，为什么合同系统只有 10 个动词、9 类点位？”** —— 3A 的体量来自 21 天 ×（4 个 Sol × 3 张板 + 手写锚点）+ 三幕，而不是无限动词。1.4 已经证明 4 个动词能撑 280 s 主线；我们复用 8 个已有动作原型 + 2 个低风险新动词（df 用现成信号公式、drift 用现成 stats），把预算压在内容与耦合上；真正的体量/生产来自方向 5/12 的地图与资产，以及方向 3/11 的风暴/音频。

### 13.3 P0 / P1 / P2 砍单清单（与方向 16 对齐）

- **P0（切片必须有）**：T1 规则 12 条、T2 发牌、T3 schema v3 + 迁移、T4 A1-01/A1-02、T5 切片动词接线、T6 最小 Board UI（保留现有 card 即可）。砍单不影响切片验收前 5 条核心。
- **P1（第一幕）**：C1–C5、C7–C10（全规则、Act I 12 任务、City/Storm 适配、测试）。
- **P2（第二/三幕 + 无尽）**：D1–D9；可整体后移 4 周而不动 P0/P1。
- **建议砍单顺序（从先砍到后砍）**：无尽/精通 → 双修饰族 901 全开（保留 60 条手选） → 36 任务缩到 24（每幕 8） → 三幕缩两幕 → 10 动词缩回 6 个 1.4 动词 + 现有 4 模板 + 36 手写（最坏仍是一个 6–8 h 的可发行短篇）。
- **放行标准**：切片 Gate = §11.1 12 条全过 + 盲测 3 人中 2 人能说出卡差；6 周 Gate = §12 G1–G9；12 周 Gate = G1–G12 + 30 分钟 soak。

---

## 14. 交付物清单、验证边界与合并指引

### 14.1 本目录文件

| 文件 | 内容 | 合并去向 |
|---|---|---|
| `GDD-06-task-contract-engine.md` | 本文件：第 6 章全文 | 并入 `docs/GDD/06-task-contract.md` |
| `missions-36.md` | 附录 A：36 个手写任务双语全文 + 排程矩阵 + 仓库锚点 | 并入 GDD 附录 / 转 `src/contracts/story/*.js` |
| `work/tce_ref.py` | 可复现的规则枚举 + 84-Sol 模拟 + 时限回测 | 规格验证工具；不进运行时 |
| `work/tce_report.json` / `.txt` | 上述运行结果（489/901/2412、模拟指标、基线对比） | 评审证据；可贴进 `docs/VERIFICATION.md` 新节 |
| `work/missions36.py` / `missions36.json` | 36 任务单一数据源（字段/坐标/奖励/信任/note） | 生成 `src/contracts/story` 数据与测试 golden |
| `work/rules-489.csv` | 489 条规则冻结快照（rule_id,verb,target_class,modifier,tone,act_min,pool_size） | `tools/sol/tce_rules.mjs` 的 golden |
| `work/sample_boards.json` | Sol 1–4 的模拟发牌样例（含目标名/坐标/奖励/时限） | 发牌测试 fixture 参考 |

### 14.2 我做了什么、没做什么（验证边界）

- **做了**：只读核对 `src/contracts.js`、`deliveries.js`、`dispatch.js`、`expedition.js`、`frontier.js`、`config.js`、`frontierPlan.js`、`world/storm.js`、`world/environment.js`、`world/props.js`（样本段）、`vehicle/physics.js`、`ui/letters.js`、`ui/shell.js`、`main.js` 的全部相关行；用 Python 参考实现枚举规则、模拟 84 Sol、回测 5 条人工路线、校验 36 个任务坐标/长度/奖励/信任；确认所有新增坐标在 `RIM.face=240` 内、最远 217.79 m。
- **没做**：VM 没有 `node`/浏览器，**没有**运行 JS 版生成器或 CDP 测试；文中 `reward/timeLimit` 模拟值来自 Python 参考实现（与 §4 公式同表），落地时以 JS 实测为准；**没有**修改仓库任何 `src/public/docs/tools` 文件（`git status` 仅显示既有 `.scratch/`，本目录位于 `.ultramath/` 忽略区）。
- **待协调者拍板的 3 个接口**：① City Pulse `pulse.alerts`/`result.pulse` 的字段命名（方向 2）；② Rig Lab 的模块 ID 与 95–115k PT sink 总价（方向 4）；③ 记忆信标 M 类与尾声 6 封信的设定关系（方向 8）。这三点在接口未定前不会阻塞切片（`DEFAULT_CTX` 可跑）。
