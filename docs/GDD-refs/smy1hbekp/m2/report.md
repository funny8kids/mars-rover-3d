# RED STARBASE · 赤星基地 / 余晖行动 —— 方向 D3 报告：火星未来城市内容扩展（实施导向）

- 成员：m2（方向 d2）｜只读核查仓库；未改动 `src/`、`public/`、`docs/`、`tools/`。
- 成本口径（1–2 人小组、无外部美术）：**S ≤ 1 周｜M 2–4 周｜L 1–3 个月｜XL > 3 个月**。
- 行号基于当前 HEAD `fe0115e`（1.4.0 余晖行动）。

## 摘要（先给结论）

1. **这个项目当下不是“缺一座城市”，而是“已有城市骨架、缺城市生活与可重复内容”**。现世界半径 240 m（`src/config.js:43-51`），有 6 个分区 + 4 座外环站 + 3 座地标（`src/world/frontierPlan.js:2-17`），但一次性内容≈脚本 280 s 主线 + 3 条计时赛 + 4 条货运 + 1 次救援 + 6 封共约 317 汉字的信；可重复内容只有计时赛/夜班/4 个委托模板，且唯一“货币”远征积分没有消费出口（`src/contracts.js:124` 只加，`:147` 只显示），`src/ui/tutorial.js` 353 行教程系统全仓没有任何 import。
2. **“建立一座火星未来城市”字面执行（扩建街区、居民 NPC、室内、经营）是 L–XL 成本**，与“短篇驾驶”定位和现有性能边界冲突：RTX 5060 笔记本 1080p 高质 130/151/75 fps，AMD 610M 核显高质仅 22–27 fps 并触发自动降档（`docs/Afterglow-release.md:54`；`README.md:196,203`）；`src/config.js:13-14` 记录同机 2,265 draws → 阴影预算后 1,673 draws、关阴影上限 62.6 fps。内容扩张必须走合并/实例化/阴影预算，且没有最低配置实测（`docs/Afterglow-release.md:54,62`）。
3. **建议路线**：先做 **P0“活城市层”**（积分→城市项目、委托 4→8 模板、6→12+ 条城市便笺、接上或删掉教程、修“标题页接受委托被旧存档覆盖”的 bug）→ 用盲测/评价/愿望单数据决定 → **P1**（二选一或先后：**夜班 2.0 生活流** 或 **外环 2 个街区**）→ **P2** 才碰动态居民、3D 室内、经营。**同等 M 成本下，夜班 2.0 的复用率与情绪回报高于外环新城**；城市扩建应定位为“给城市加人、加日常、加变化”，而不是“加面积”。

---

## 一、现状证据（文件路径 / 行号 / 实测数字）

### 1.1 世界的“城市”骨架

| 事实 | 证据 |
| --- | --- |
| 可驾驶圆形场地半径 240 m（碰撞面 `RIM.face`），地形 570 m、364 段 | `src/config.js:43-51,77` |
| 城区为 3×3 的 60 m 街区格，两条大道两条街在 ±30 m 交叉；路宽/路肩/退线/净空规则在 `plan.js` | `src/world/plan.js:13-16,27,32-39` |
| 7 个可传送分区 = 中央广场 + 6 个分区（发射/生活/工业/通讯/科研/整备） | `src/config.js:54-71`；`GRID_COUNT` 由它派生 `src/main.js:90` |
| 外环 R=175 m 环路 + 8 条连接道；四站 N/E/S/W、四个外环舱 PODS（±154,±154）、3 座远景地标（±126,±126） | `src/world/frontierPlan.js:2-17`；路面与场平公式 `src/world/outerTerrain.js:22-48` |
| 6 个街面建筑由 `sol_districts.glb` 提供：cargo / ice / farm / hab / arcade / atrium；前 4 个同时是夜班站点 A–D，后 2 个只是布景 | `src/world/districts.js:7-15`；`src/dispatch.js:5-10` |
| 广场天桥与跨街列车：`transit.js` 的东街高架天轨单程 31 s、两端在 `|z|≈260` 的屏障外，是全场唯一持续运行的轨道交通工具 | `src/world/transit.js:6-10,325,330-356` |
| 居民：全图只有 3 个静止的 `astronaut` 模型（广场/车辆整备场/通讯阵列各 1），无动画、无对话、无行人逻辑（rg 无 NPC/pedestrian 代码） | `src/world/props.js:1550,1964,2160` |
| 三维资产实测：`public/assets` 87 MB，其中 51 个 GLB 共 83 MB，`public/assets/audio` 20 个文件 2.4 MB；`src/` 65 个 JS 共 23,566 行 | `du -sh` / `ls` 实测（本机只读） |
| 文档漂移：README 折叠旧文仍写“13 个 `.glb` 约 550 kB”“零贴图”，与实际 51 GLB / 83 MB 不符 → 两代文档混写 | `README.md:31,152,206` 对照 `public/assets` 实测 |

### 1.2 可玩内容盘点（全部可由代码/文档核实）

| 内容 | 数量与数字 | 证据 |
| --- | --- | --- |
| 主线 | 4 步：6 桩并网 → 3 道阀门 → 4 份晶体（9 个样本点，6 个初始可见）→ 观礼台发射；自动化脚本 280/279 s（两车） | `src/main.js:94-102,331`；`src/world/props.js:2501-2508`；`docs/Afterglow-release.md:46` |
| 计时赛 | 3 条（06 号脚本 20.5/37.9/42.8 s；T-8 20.1/36.8/42.8 s）+ 外环 32 门赤峡环线；两车成绩/残影分开 | `src/expedition.js:49-57`；`src/frontier.js:27-33`；`docs/Afterglow-release.md:47` |
| 货运 | 3 条委托（3/4/5 站）+ 深井矿石 3 站 + 风暴转运 4 站闭环；脚本 25.5/32.8/56.3 s（06） | `src/deliveries.js:5-31`；`docs/Afterglow-release.md:48` |
| 夜班调度 | 120 s 单局、4 站、每次 3 选 1、连击奖金、首轮四站 +8 s；脚本 128 s 22 单 3799 分 | `src/dispatch.js:5-14,44-80`；`docs/Afterglow-release.md:49` |
| 荒野救援 | 4 架巡检机，8 个路径点（4 修 + 4 护送），起步 150 s、每次护送 +12 s | `src/frontier.js:34-49` |
| 远征委托 | 4 个模板（survey/relay/sample/storm），每 300 s 一个 Sol 轮换 3 个报价，奖励 420–760+ 分 | `src/contracts.js:26-78` |
| 叙事 | 6 封信共约 **317 个汉字**（脚本统计）；13 个区域信息卡 | `src/ui/letters.js:7-21`；`src/world/props.js:1060` 起 13 处 `infoZones.push` |
| 解锁 | 8 套涂装、2 台车、4 枚补给章（`rsb.passport` 4 bit）；6 个一次性升级只在本次行动有效 | `src/vehicle/livery.js:3-48`；`src/ui/garage.js:51`；`src/world/bays.js:7-16`；`src/expedition.js:5-11` |
| 昼/夜与天气 | 300 s 一个昼夜循环；沙暴场 + 积尘账本；委托 Sol 也按 300 s 累计 | `src/world/environment.js:29,99`；`src/contracts.js:9,67` |
| 菜单入口 | 11 个主菜单按钮（开始/救援/夜班/委托/挑战/发射/车库/手册/设置/重开/退出）；模式用数字 index 0–9 分派 `beginTrial` | `index.html:23`；`src/ui/shell.js:21-140`；`src/main.js:609-620` |
| 本地化 | 英文表约 159 条，按中文原句作 key，查不到回退中文 | `src/i18n.js:11,270` |
| 存档 | 14 个 `rsb.*` localStorage key；主线 `rsb.sol.v2` 仅校验 `version===2`，无迁移代码 | 全仓 key 统计；`src/expedition.js:14-29` |

### 1.3 可复用的资产与数据管线（扩容成本依据）

- **新增一栋街面建筑 = 改两处**：`tools/blender/sol_districts.py`（592 行，6 个建筑函数 + `skywalk`，每个约 60–100 行程序化建模）→ 重新导出 `sol_districts.glb` → 在 `FRONTAGES` 加一行（`src/world/districts.js:7-15`）；`props.js:1450-1466` 的循环会自动 `grade()`、实例化、`lot()` 生成碰撞、登记灯源。**但 Blender 不在本机/CI**，需按 `docs/SPEC-Sol.md` 的本地 5.2 LTS 命令重烘。
- **数据驱动模式已存在**：`contracts.js`（TEMPLATES 数组 + `seeded(sol)` 轮换）、`deliveries.js`（deliveries 数组）、`dispatch.js`（depots 数组）、`frontierPlan.js`（SITES/PODS/LANDMARKS 数组）；地图 `chart.js:240,491,513` 已经循环画 `ZONES` / `SITES` / `LANDMARKS`，新加站点会自动上图（仍需加对应循环）。
- **落位与碰撞有自动体检**：`lot()` + `coverDiscs`（`src/world/props.js:730-748`；`src/world/plan.js:64-101`）、`tools/disc-audit-probe.js`、primitive census 闸（`docs/VERIFICATION.md:258-282`），新内容的碰撞/穿模违规可量化。
- **纯模块可单测的先例**：`tools/sol/orders.mjs` 用 37 行测夜班 28 单与残影隔离；`contracts.js` 的 `stepContract(ctx)` 同样是纯函数，但**目前没有任何测试**（`rg contracts tools` 只命中 orders.mjs 的日志字符串）。
- **视觉“通电状态机”已有**：`src/world/outposts.js:177-191` 根据 4 bit 的 site mask 平滑改变灯/房间/招牌亮度；`src/world/bays.js:10-16` 用 4 bit 印章；`src/ui/garage.js:14-20` 的 `unlock(i)` 是现成涂装发放口。→ “花积分让城市发生变化”可以完全复用这套 mask→材质/灯光模式。

### 1.4 关键缺口证据（“城市/商业成熟度”层面）

1. **经济断头**：`credits`（远征积分）在 `src/contracts.js:124` 只增；`:147` 只在委托板显示；全 `src` 没有第二处读取（rg 实测；`main.js:2897` 只是调试访问器）。玩家完成 10 个委托（按 420–760+ 分/单估算）拿到约 5,000–10,000 PT 后无任何去处。
2. **无室内**：所有建筑都是外壳（`src/world/districts.js:3-5` 注释：主体 5 m 深；`sol_districts.py` 只有外立面与门厅凹槽）；`interior/室内` 在 `src` 只出现在注释；最接近“室内内容”的是信件明信片 2D 卡（`src/ui/letters.js:36-52`）。
3. **无生活/居民系统**：3 个 static astronaut（1.3 已证）；无日程、对话、乘客、行人、电台人物；叙事 317 汉字。
4. **无新手引导系统**：`src/ui/tutorial.js` 353 行（`TutorialSystem`，7 步 + context hints，含 emoji 图标与独立 CSS）**没有任何 import**（`rg tutorial src index.html qa_boot.html` 只命中文件自身）。实际只有 `shell.js:83-97` 的“驾驶手册”页与 HUD 上下文提示。
5. **委托系统接线浅、且有状态 bug**：
   - 在**标题菜单**（`started=false`）点“远征委托 → 接受委托”，`onAccept` 只 `shell.close()`，不会进入驾驶（`src/main.js:576-592`），玩家回到标题会以为没生效；
   - 委托状态**双写**：`acceptContract` 写 `rsb.contracts.v2`（`src/contracts.js:8,88,92`），而 `storeRun` 又把 `contracts: contractState` 写进 `rsb.sol.v2`（`src/main.js:531`）；读档时 `save.contracts` 覆盖刚从 `rsb.contracts.v2` 读出的状态（`src/main.js:540`）→ **已有存档时，从标题接受的委托会在点“继续行动”时被旧 `rsb.sol.v2` 里的 contracts 覆盖丢失**（代码路径确定，未跑运行验证）。
6. **内容入口碎片化**：主菜单已 11 项（`index.html:23`）；各模式内容量不大但入口多；再加“城市”顶层入口只会继续摊薄，而不是加密度。
7. **没有玩家数据来源**：无遥测/崩溃上报/匿名统计（`docs/Afterglow-release.md:62-64` 只列了盲测待办；`desktop/main.cjs` 无任何上报代码）→ 内容投资只能靠猜。
8. **文档与验证口径漂移**：`README.md:31,152,206` 仍称 13 GLB/550 kB；`docs/Afterglow-release.md:1` 日期 2026-12-13，`RED_STARBASE_COMPLETION_AUDIT.md`/`EVIDENCE_LEDGER.md` 停在 2026-09-29（中间的 1.4.0 内容不在里面）。新内容开发者会被两代文档误导。

### 1.5 内容体量估算（用于回答“离成熟商业级还差多少”）

- 只计**一次性内容**：主线（脚本最优 280 s；玩家首次按 2–4× 估约 10–20 min）+ 3 条计时（脚本 ~100 s/车）+ 4 条货运（脚本 ~115 s）+ 夜班 1 局 120 s + 救援 ~150 s + 6 封信 + 4 个委托 ≈ **首轮 20–45 分钟，全收集约 45–90 分钟**（估算，非实测玩家数据）。
- 可重复内容：计时赛残影（3+1 条 × 2 车）、夜班（120 s 无限局）、委托板（每 5 分钟换 3 个）、救援（150 s 限时）。**重复内容存在，但没有跨局的长期目标**：涂装是唯一持久解锁，升级每次行动重置（`src/expedition.js:5-11`），积分无出口。

---

## 二、差距或判断

### 2.1 对问题 (1) 的回答（内容/体验面，发行硬门槛见 D1/D4/D5/D6/D8）

按“成熟商业级 Steam 项目”的内容侧标准，1.4.0 的现状是**“可发售的短篇骨架，但内容厚度和长期目标还差 1–2 个迭代”**：

1. **体量/定价匹配**：首轮 20–45 min、全内容 45–90 min，对 $4.99 可接受、对 $9.99 偏薄；若坚持 $6.99–9.99 或想扩成中体量，必须增加重复玩法深度或 P1 街区（D6 会给价格带对照，这里只给内容侧约束）。
2. **长期目标缺失**：没有跨局成长（涂装只是列表）、没有货币出口（1.4）、没有“今天我为什么再开一局”的城市变化（环境 300 s 循环与天气只是随机，不积累）。→ 留存曲线会在首轮结束后断崖。
3. **“人”的缺失**：317 汉字信件 + 3 个静止宇航员；玩家对“火星城市”的情感锚点只有文字卡，没有可重复遇到的角色/常客/电台——这是“城市感”最便宜也最缺的一环。
4. **承诺与现实的落差**：`docs/Store-copy.md` 写“中央公寓、东街连廊、悬挂列车”，但 `arcade`/`atrium` 是纯布景（`districts.js:11-12` 无交互）、天轨不能乘坐（`transit.js` 只循环 31 s 动画）、公寓/农场/冰矿/物流港只是停靠点（`dispatch.js:4-10`）→ 差评风险点在“看着像城市，进去只有停车圈”。成熟商业作品不会在商店文案里让布景承担“可玩内容”的暗示。
5. **新手引导缺位**：353 行教程未接线；首次并网/阀门提示/沙暴能见度正是发行说明要求盲测观察的点（`docs/Afterglow-release.md:62`）。新内容（城市项目/新委托）如果没有引导框架，学习成本会叠在菜单上。
6. **工程成熟度对内容的掣肘**（详细由 D4/D8）：无 CI/遥测/崩溃上报；`contracts.js` 无测试；14 个存档 key 无迁移；Blender 重烘依赖本地；两代文档混写。这些不阻止做内容，但会让每次内容扩张的回归成本越来越高。

### 2.2 对“火星未来城市”的判断

- **字面意义上的“城市”（扩建街区 + 居民 + 室内 + 经营）是另一款游戏**：世界是一个半径 240 m、边界由环形山/沙尘幕围住的单张 diorama；`outerTerrain.js:60-110` 的 badlands 起伏 0.3–3.8 m，向外填街区必须改地形场平、碰撞、导航、地图、性能预算。现有 51 GLB/83 MB 与核显 22–27 fps（`README.md:196`）意味着任何大规模几何扩张都要先重做性能预算（D4）。**投入 L–XL，回报不确定**。
- **“城市感”真正可感知的三个杠杆都在现有世界内可做**：
  1. **密度**——看得见更多生活痕迹（招牌、窗灯、数列车、路灯变化），成本 S；
  2. **人/日常**——有人在这里生活、有班次和常客、有日常文本，成本 S–M；
  3. **变化**——玩家的行为（积分/完成度/时间）改变城市状态（灯光、站点机构、招牌、解锁），成本 S–M，且已有 outposts 的 mask 视觉先例。
- **缺口排序**：积分无出口（1.4）> 委托模板少（4 个）> 居民/叙事少（317 字）> 教学缺失（tutorial 死代码）> 室内缺失 > 地图面积。**“加面积”排在最后**。

### 2.3 替代方向的比较（同样 M 成本）

| 方向 | 成本 | 复用度 | 情绪/留存回报 | 风险 |
| --- | --- | --- | --- | --- |
| **夜班 2.0 生活流**（常客/班次职业/电台文本） | M | 100%（dispatch/letters/audio/世界不动） | 高：给城市“人”和“日常”，直接强化现有 120 s 单局 | 文本质量即产品；不爱玩夜班的玩家看不到 |
| **外环新城**（2 个街区簇） | M–L | 中高（frontierLandmarks/outposts 模式 + 新 GLB + 地形/碰撞/性能） | 中高：可换新截图/商店素材、加 2–3 h 体量 | Blender 重烘、地形/碰撞审计、性能预算、与短篇定位冲突 |
| **城市经营**（建造/资源链） | XL | 低 | 未知 | 变成另一个游戏，分散驾驶核心 |
| **动态居民 NPC** | L | 中 | 高（若做得好） | 动画/避让/性能/碰撞，独立游戏最容易翻车的一项 |
| **风暴资源压力** | S–M | 高（stormField/积尘账本已有） | 中 | 与“黄昏放松驾驶”的基调冲突 |

**结论**：优先做“夜班 2.0 生活流”（M），把“外环新城”作为有数据后的 P1/DLC 候选；若目标是 **$9.99 中体量**而不是 $4.99 短篇，则外环新城提前并与夜班 2.0 一起作为 1.5 内容更新。

---

## 三、可执行建议（P0 / P1 / P2，标注 S/M/L 与依赖）

### P0（上市前 / 立即；合计约 3–5 周单人；全部不改世界几何）

**P0-1 把远征积分变成“城市账户”（S）——最高 ROI**
- 做什么：新增 `rsb.city.v1`（或并入 contracts 状态）与一个“城市项目 / City projects”面板（挂在现有 `contracts` 页下方或 `pause` 页，**不新增顶层菜单**，遵守 `index.html:23` 已有 11 项）；首批 3 个 sink：
  1. **涂装**：用 `garage.js:14-21` 的 `unlock(i)` 发放 1–2 套涂装（例如把“极光/搜救队”保留条件解锁，新增第 9 套只有积分购买，或允许“条件 OR 积分”双路径）；
  2. **四站设施升级**：花分升级 N/E/S/W 站，视觉复用 `outposts.js:177-191` 的 `power` 插值与 `lights.room/power` 颜色（不新增几何、不加 draw call）；
  3. **城市灯串/招牌**：复用 `props.js` 的 `lampSources` 与既有材质切换，完成项目后夜间多亮一组灯（S）。
- 依赖：`contracts.js`（credits 状态单一来源）、`garage.js`、`world/outposts.js`、`world/bays.js`、`ui/shell.js` 页面；i18n 双语；**先修 P0-5 的双写 bug**。
- 验收：花费积分后刷新/重启仍保留；清档不崩；中英文字符串齐全；不新增顶层按钮；`tools/sol/*.mjs` 风格纯函数测试覆盖 `spend`。

**P0-2 委托模板 4 → 8（S，数据为主）**
- 做什么：在 `src/contracts.js:26-67` 的 `TEMPLATES` 追加 4 个模板；`stepContract(ctx)` 已支持 `distance/speed/tap/collect/docked/storm`（`src/contracts.js:107-128`），新增变体最多加一个谓词：
  - `deliver`：在某个 depot 刹停 1.2 s（复用 `docked`）；
  - `night`：只在 `dayT` 夜间/沙暴窗口可完成（给 `ctx` 传 `env.dayT` 或 `st.stormF`，`src/main.js:2253-2276` 处已有 `storm: st.stormF > .42`）；
  - `landmark`：三处地标扫描（`scan` 已有，`scanLandmark` 在 `frontier.js:17-22`）；
  - `rescue`：到某个外环站/救援机库（`docked`/`distance`）。
- 同时把 `makeOffers` 从 4 选 3 变成 8 选 3（`src/contracts.js:67-78`），每日组合从 4 种变成 56 种。
- 加一个 37 行级别的纯模块测试（仿 `tools/sol/orders.mjs`），因为 `contracts.js` 目前零测试。
- 依赖：`contracts.js`、`main.js` ctx 传入、`i18n.js`；不改世界、不加资产。

**P0-3 “轻量居民”：6 → 12–18 条城市便笺 / 常客电台（S–M，纯文本）**
- 做什么：复用 `letters.js:36-53` 明信片卡（6 套配色模板可扩成 8–12 套）与 `audio.radio`（`src/audio/audio.js:481`）；
  - 保留 6 封“留给 06 号”主线信，再加 6–12 封“城市便笺”（每条约 60–120 汉字），分别绑定夜班、印章、委托、外环站/地标解锁；发信人覆盖四站/四车间：调度员、冰矿工、农场技术员、公寓厨师、风站值守、天文台观测员；
  - 内容写“城市日常”，不做配音、不做 NPC 模型——用 `postcard` 卡 + HUD 电台提示即可。
- 成本：文字 1,500–3,000 汉字 + UI 复用；质量是产品本身，需要一位能写中文的文案（英文同步进 `i18n.js` 表）。
- 依赖：`letters.js`、`i18n.js`、`ui/shell.js` inbox 页（已存在，`shell.js:100-105`）；与 P0-2 的 `night` 模板配合。

**P0-4 接上或删掉 `src/ui/tutorial.js`（S）**
- 证据：353 行 `TutorialSystem`（7 步 + context hints + 独立 CSS）全仓无 import。
- 做什么：要么在 `startGame` 首次进入时接入（`main.js:2777-2803`），要么删掉以免误导；接上时注意它的 7 步含 emoji 图标（🚀🎮🚁📷）——文档记录 63 个界面符号不在字体子集，建议改文字/已有 SVG；同时给 P0-1/P0-2 的新系统各加一条 `contextHint`。
- 依赖：`main.js`、`i18n.js`、字体子集（D5 范围）。

**P0-5 修委托状态双写与标题页接受委托不生效（S，纯 bug）**
- 证据：`main.js:531` 把 `contracts` 写进 `rsb.sol.v2`；`main.js:540` 读档时 `save.contracts` 覆盖 `rsb.contracts.v2` 的较新状态；`main.js:576-592` 在 `started=false` 时接受委托只 `close()` 不进游戏。
- 做什么：委托状态只留一个来源（建议仅 `rsb.contracts.v2`，`rsb.sol.v2` 不再存 contracts，或反之并删除另一处）；标题页接受委托后直接 `start('play')` 或在 `shell.close()` 前提示“开始行动后生效”；补一条存档/读档回归测试。
- 依赖：`contracts.js`、`main.js`；影响 P0-1 的积分账本，必须先修。

**P0-6（内容编排，与 D2/D5 协同，S）**
- 把 11 个主菜单入口的第一屏顺序按“首次 10 分钟”排序：开始行动 → 夜班 → 委托 → 挑战；`shell.js:24-35` 的 `refresh()` 已集中控制文案，改顺序是纯 UI；把“今日委托/夜班纪录”显示在入口上（已有 `contracts.render`/`shiftBest`）。
- 不在 P0 新增顶层入口。

### P1（上市后 1–3 个月，免费更新；M–L）

**P1-1 夜班 2.0 “夜班司机生活流”（M）— 建议优先于外环新城**
- 做什么：把 120 s 单局扩成“班次职业”：
  - 局外记录：总班次、最佳连击、四站常客名册（新 `rsb.shift.v1`），复用 `dispatch.js:12-13` 的 `shiftBest` 模式；
  - 常客/人物：每站 1–2 个固定发单人，用 P0-3 的便笺卡解锁；电台短句在接单/送达时播放（`audio.radio` 现有 cue）；
  - 无新增世界几何、无 NPC 模型；变体来自 `dispatch.js:21-29` 的 offer 生成（可加种子化每日签约单，复用 `contracts.js:10-16` 的 `seeded`）。
- 成本 M（2–4 周）：90% 是文本与 UI；可复用 `dispatch.css`（已存在）。
- 验收：连续 5 班状态持久化；中英文；`tools/sol/orders.mjs` 扩展纯函数测试。

**P1-2 外环新城（M–L，按数据决定先 1 个街区簇）**
- 做什么：在外环四象限空地（R 100–175；现只有四站、PODS 4 个、LANDMARKS 3 个）加 1–2 个“街区簇”，每簇 3–5 个建筑 + 1 个新交互点 + 1 个地标扫描点：
  - 数据：新建 `src/world/cityPlan.js`（仿 `frontierPlan.js` 的数组导出：`{id,x,z,kind,asset,scale,heading,...}`）；
  - 放置：复用 `createFrontierLandmarks`（`src/world/frontierLandmarks.js:9-32`）或 `createOutposts` 的工厂模式（`src/world/outposts.js:155-207`）；
  - 地形：在 `outerTerrain.js:42-48` 的 `frontierGrade` 增一个 grade 项并入 `height.js` 的 `claimLot` 体系（地形/物理/相机同源，`docs/VERIFICATION.md:283`）——这是最容易被低估的一步；
  - 碰撞：`lot()`/`coverDiscs` + `tools/disc-audit-probe.js`；性能：合并/实例化（`merge.js`）、`shadow_budget.js` 预算；地图：`chart.js:491,513` 的循环各加一个数组；
  - 资产：**最多新增 1 个 kit**（`tools/blender/sol_city.py`，3–4 个模块化建筑，复用 `rsbkit.py`/`rsbtex.py`），需本地 Blender 重烘。
  - 玩法：每个街区 1 个新委托模板（复用 P0-2 的 `docked`/`scan`）+ 1 套涂装/1 条便笺，保持“短篇驾驶”而不是经营。
- 依赖：Blender、disc-audit、性能预算（先测最低配置）；`afterglow.css`/i18n；**先得到盲测与性能数据**。
- 验收：核显 `std` 档 ≥30 fps（现无记录）；新增 POI 全部可达（`disc-audit`/`cdp-tour-audit`）；存档兼容（新 key + 容错）。

**P1-3 城市日历/事件（S–M）**
- 每 300 s 一个 Sol（`environment.js:29`、`contracts.js:9`）轮换“城市事件”：沙暴预警（复用 `stormField` 排程）、市场日（委托奖励倍率）、发射窗口（观礼台灯光/提示）；用 `seeded(sol)`（`contracts.js:10-16`）保证同一天可复现。
- 复用：`contracts.js`、`environment.js`、`shell.js`；零新几何。

### P2（有数据后 / DLC / 续作；L–XL）

- **P2-1 动态居民/NPC**：需要骨架动画资产、路径避让、碰撞与性能预算；现只有 3 个 static astronaut。L，高风险；只有在 P0/P1 带来留存数据后才做。
- **P2-2 3D 室内**：新场景/光照/相机切换与存档；L。低成本替代：2D 插画卡（`letters.js` 已证明格式可行），或“门口 1.5 m 的玄关贴图 + 文本卡”（S–M）。
- **P2-3 城市经营/建造**：XL；不建议在 1.x 做。P0-1 的“城市项目”已给到约 70% 的“建设感”，且不改变类型。
- **X 替代**：若续作/大版本要真正“火星未来城市”，正确形态是 **“夜班生活流 + 外环新城 + 经营轻量版”三合一的新作**，而不是在 240 m 单图上叠 3 套系统。

### 建议排期与 Go/No-Go

1. **第 0–4 周**：P0-5 → P0-1 → P0-2 → P0-3 → P0-4 → P0-6（全部 S，可并行 1 人）。
2. **第 4–8 周**：外部 Playtest（`docs/Afterglow-release.md:62` 的盲测清单）+ 最小本地统计（无联网可选）→ 看：首轮时长、夜班/委托参与率、次日回访。
3. **Go 条件**：评价 ≥“好评”、首轮 ≥30 min、重复玩法参与率 >30% → 做 **P1-1 夜班 2.0**；若目标是 $9.99 中体量或评价里“内容少”成为主要负评 → P1-2 外环新城与 P1-1 并行。
4. **No-Go**：未完成盲测/未确认性能预算前，不动 P2（居民/室内/经营）。

---

## 四、风险 / 反方意见

1. **“城市”扩建的物理与性能陷阱**：240 m 环形山边界由 `RIM` 碰撞环 + 沙尘幕共同定义（`config.js:43-51`；`rim_veil.js`），向外扩需要同时改地形高度场、碰撞环、地图、天空/沙尘幕；`outerTerrain.js` 的 badlands 有 0.3–3.8 m 起伏，建筑必须重新 grade，否则会破坏“地形与物理同源”（`docs/VERIFICATION.md:283`）。**这比看代码估的贵**。核显 22–27 fps 的现状（`README.md:196`）意味着新增几何之前先得把性能预算重做（D4）。
2. **加内容 ≠ 加系统**：在 6 个区 + 4 站上再叠经营/建造会让 240 m 的世界变拥挤而空泛；现成先例是 `arcade`/`atrium` 两座“只能看”的建筑（`districts.js:11-12`）——这正是“看起来像城市、玩起来没有”的来源。**任何新建筑/新街区必须带至少 1 个动词（停/扫/送/拍）**，否则只是更贵的布景。
3. **经济系统反方**：给 credits 加 100 件小商品不如 3 个能改变世界的“城市项目”；如果只是加商店/货币，会把短篇体验变成“刷 PT”的苦差，反而伤害口碑（D2 的数值审计也提醒报价/奖励已偏数值化）。P0-1 只做 3 个可见变化 + 1–2 个涂装，先验证。
4. **夜班 2.0 的反方**：如果玩家根本不进夜班（入口在 11 项菜单里、首屏不显眼），文本投入会沉没；先做 P0-6 的入口排序与最小统计，再决定是否投入 M。
5. **外环新城的反方（支持提前）**：商店页承诺的是“火星基地/城市”奇观（`docs/Store-copy.md`），外环新城可直接换成新截图、新胶囊素材和 +1–2 h 内容量；如果定位是 $9.99 中体量而非 $4.99 短篇，P1-2 应提前到 P1-1 之前。**我的反方保留**：在没有盲测与性能数据前，提前做 L 成本几何扩张是“用最贵的方式回答内容不足”。
6. **依赖与文档风险**：两代文档混写（`README.md:31,152,206` vs 实测 51 GLB/83 MB）、`tutorial.js` 死代码、`contracts.js` 零测试、14 个存档 key 无迁移、无遥测（`docs/Afterglow-release.md:62-64`）——这些会让新内容上线后的回归与定位问题成本变高；建议在 P0 同时补最小测试（`contracts` 纯函数测试）与本地统计。
7. **本地化风险**：`i18n.js:11,270` 用中文原句做 key、缺英文回退中文；每加一条城市文本都要同时维护中英两侧，否则英文玩家会看到中文。P0-3 的文案必须双语同批进入。
8. **Blender 依赖**：资产重建依赖本地 Blender 5.2 LTS（`docs/SPEC-Sol.md`，本 VM 无 Blender），`sol_districts.py` 等脚本不在 CI；没有美术轮换时，P1-2 的街区资产是单点依赖。

### 会改变我判断的证据（预先写下）
- 若盲测显示玩家首轮 ≥30 min 且夜班参与率 <15% → 把 P1-1 降级、P1-2 提前。
- 若性能实测显示 `std` 档在 610M 核显可稳 30+ fps 且有 40%+ 余量 → P1-2 的街区成本可下调一档（M）。
- 若商店定位改为 $4.99 纯短篇 → 整个 P1 收缩为“P0 + 夜班 2.0”，把外环新城留给续作。
- 若已有 `release/` 发行包能实测到玩家遥测（当前仓库没有 `release/` 与 `dist/`，`.gitignore` 已忽略）→ 建议直接用真实数据代替第 2 步的盲测假设。

---

## 附：本报告新增的只读核查点（便于复核）

- `public/assets` 实测：`du -sh` 87 MB；`ls public/assets/*.glb | wc -l` = 51；`du -ch public/assets/*.glb` = 83 MB；`public/assets/audio` 20 个文件 2.4 MB。
- `src/` 行数：`wc -l src/*.js src/*/*.js` 合计 23,566 行（65 个 JS 文件）。
- `src/ui/tutorial.js` 无引用：`rg -n "TutorialSystem|tutorial" src index.html qa_boot.html` 只命中 `src/ui/tutorial.js` 自身。
- `contracts` 的 credits 无消费：`rg -n "credits" src` 只命中 `contracts.js` 的 4 处与 `main.js:2897` 调试访问器。
- 6 封信正文约 317 汉字：脚本抽取 `src/ui/letters.js:7-21` 的中文字符串求和。
- 委托与货运站数：`deliveries.js` 3/4/5 站 + 3/4 站；`contracts.js` `targetCount` = 3/3/2/2。
- 菜单 11 项：`index.html:23` 的 `<nav>` 共 11 个 `<button>`。
- localStorage key 共 14 个：`rsb.sol.v2`、`rsb.contracts.v2`、`rsb.frontier.v1`、`rsb.landmarks.v1`、`rsb.nightshift.v1`、`rsb.passport`、`rsb.mail`、`rsb.hangar`、`rsb.settings`、`rsb.cargo.*`、`rsb.lap.*`、`rsb.lap.t8.*`、`rsb_lang`、`rsb_muted`。
- 文档行号：`docs/Afterglow-release.md:46`（主线脚本 280/279 s）、`:47`（计时）、`:48`（货运）、`:49`（夜班 22 单 3799 分）、`:54`（性能抽样）、`:62-64`（盲测/签名/生成式 AI 披露边界）。
