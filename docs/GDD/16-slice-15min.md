# RED STARBASE 3A · 方向 14 交付

# 《SOL 388 · 风墙 / The Wall》15 分钟垂直切片 —— 可直接开工的实施规格

> 代号 `night01`（沿用登记方向名「第一夜 · 风暴前夜」；叙事 canon 采用 m8 的 Sol 388「风墙」= 前传周 Act I · D2，见 §1.5）。

> 版本：v1.0（2026-12-24）　·　基线：仓库 commit `fe0115e`（1.4.0 候选版）
> 范围：只读核对仓库，不改 `src/ public/ docs/ tools/`；全部草稿在本目录 `.ultramath/smy1hm2bk/m1/`。
> 配套文件：`draft-firstNightData.js`（可直接誊进 `src/slice/firstNightData.js` 的数据表）、`verify_slice.py` / `verify_output.txt`（本报告所有距离/风暴时刻/脉搏黄金表/评分的可复算脚本与输出）。

---

## 0. 一页结论

**切片是什么**：1.4.0 现有代码原样保留，只加一个可独立进入的模式「SOL 388 · 风墙 · 15 分钟试玩」（存档代号 `night01`）。玩家是夜班司机 RD‑06，在 SOL 388（前传周 Act I · D2）/ 21:43 接到一班岗：**恢复生活舱与科研区并网 → 把一车冰芯送进生活舱（4 站）→ 在沙暴前沿到来前找到失联巡检机 K–01、修好并护送回生活舱 → 风暴后用吹扫枪清掉光台积尘 → 在生活舱光台听完林留下的「多出来的短音」→ K1 预演卡 → 结算**。15 分钟内把四根支柱各兑现一次：**City Pulse（5 量表首次亮相 + 信任 40→70）**、**Living Storm（现有移动沙墙 + 积尘账单 + 导航失锁）**、**Rig Lab（值班整备：2 选 1 的真实数值差异）**、**Radio‑Letters（m8 六段 canon 台词 + 林的收班传输 + K1 预演卡）**。

**关键数字（全部可由仓库代码/脚本复算）**

| 指标 | 数值 | 依据 |
| --- | --- | --- |
| 目标时长 | 设计节奏 13:40 主交互，15:00 收尾；盲测中位目标 **12–18 min** | 本报告 §1.3；1.4.0 自动通关主线仅约 280 s（`docs/Afterglow-release.md`） |
| 场景 | 中央广场 / 生活舱区 / 晶体科研区 / 车辆整备场 + 观星丘、物流港 A、提纯站、温室 | 坐标全部取自 `props.js`、`config.js`、`deliveries.js`、`dispatch.js` |
| 玩法和系统 | 2 台并网（科研+生活舱）；4 站冰芯派送（334.6 m）；1 次救援（搜寻→修复→2 点护送）；2 次吹扫 | §2、§3 |
| 风暴 | `arm(90, -π/4)`：前沿 90 s 后启动；前沿→恢复平静共 **131.41 s**；生活舱 7:54.5 起尘、8:48.5 清 | `storm.js:23-28` + `verify_slice.py` |
| City Pulse | 5 量表（电 34 / 水 42 / 氧 86 / 热 62 起）+ 信任 40→70；状态：危殆/告急/维持/安稳；输出 m10 `snapshot()` 0..1 契约 | §3.1，黄金轨迹表见 §3.1.5 |
| Rig Lab 切片 | 涡轮增压（冲刺时长 +50%） vs 惯性导航（失锁 ×0.45、地标识别 +25%） | `expedition.js:9`、`main.js:1452/1462` |
| 新代码量 | 约 1,100 行（新模块 ~940 + 现有文件补丁 ~160 行）、新 DOM 节点 < 40、新 draw call ≤ 2（1 架无人机 + 1 个扫描波） | §6.2 任务表 |
| 工期 | **10 个工作日 / 15.5 人日**（主程 9.0 + UI/技美 2.25 + QA 3.25 + 全员试玩 1.0，双轨并行） | §6 |
| 盲测 | n=10 首次玩家；10 问（6 系统 + 4 叙事，含 m8 §11.3 的 Q1/Q2/Q4/Q5/Q7/Q8）+ 行为遥测；全部 P0 阈值达标才过 Gate G4 | §7.4 |

**一句话判断**：1.4.0 里四根支柱的**零件**几乎都在（会移动的沙墙、积尘账本、导航失锁、并网、货运、救援、来信），但它们是分开的 6 个模式；本切片不是造新系统，而是用**一条 15 分钟的夜班脚本**把它们串成"城市机器"的第一夜，并用**可测的盲测门槛**决定这条路是否值得扩到 21 夜。

---

## 1. 切片定义与边界

### 1.1 定位与体验目标

- **玩家幻想**：*"整座城睡着了，只有我和一辆车还醒着；我能听见它哪里疼。"*
- **一句话玩法**：看表（City Pulse）→ 决定先修哪一处 → 在沙暴的倒计时里开车、搬货、救人 → 风暴过后付清它留下的账单。
- **三根体验支柱（15 分钟里必须被玩家说出来的）**：
  1. **城市会疼**：左上角三条会动的读数；每一次波动都有玩家可执行的原因（并网/送货/扫尘），每一次操作 5 秒内能在读数或画面上看到后果。
  2. **风暴是一个有名有姓的事件**：电台提前 90 秒点名，地平线先出现墙，再把人吞进去，最后留下一层灰。
  3. **夜班有人情**：电台里的夜班调度小满、气象员白、救援调度隼、通讯员林，和结尾林留下的「多出来的短音」（m8 SIX-102）。
- **3A 承诺与边界**：本切片承诺的是**系统质感与节奏**达到可对外展示的垂直切片标准（"2A 呈现、3A 系统骨架"）；不承诺 3A 的美术密度/内容体量（那是 m5/m8/m13/m14 的工作）。切片必须诚实标注 "SLICE BUILD · 15 MIN"。

### 1.2 为什么选这四个街区

1.4.0 的 3×3 网格（`plan.js:32-37`）已经把 60 m 街区做得极紧凑：核心 7 个可传送区半径 ≤ 26 m（`config.js:54-71`），车辆 32 m/s 上限（约 115 km/h，`physics.js:6`）意味着**任何两点 5 秒可到**。所以 15 分钟不可能靠"开得远"，只能靠"事件密度"和"第一次上手的学习曲线"。选 **生活舱 + 科研区 + 中央广场 + 整备场** 这一列（外加观星丘与三个已写好的送货点）的理由：

- 生活舱是唯一在文本里有"人"的地方：`i18n.js:26` 写明"住 here 的有 24 名工程师与植物学家"——City Pulse 的"为谁而战"现成。
- 生活舱、科研区、整备场在 `config.js:54-71` 里都是 `padHeight` 区，`props.js` 已经给它们铺好传送光台（坐标见 §2.1），**并网动词 `updateGrid()/tune()` 零改动可用**。
- 四个派送点全部是 1.4.0 已有地名：科研区冷库用科研区光台 `(4,70)`；自动物流港 A 是 `dispatch.js:6` 的 `(16,-34)`；提纯站 `[50,85]`、温室 `[-54,64]` 是 `deliveries.js:8,14` 已经写死的停靠点。
- 观星丘 `ZONES.night.pos = (60,0)`（`config.js:67`）是 1.4.0 夜景地标，且距温室 130.7 m，刚好够沙暴里"最后一段看不见路"的护送。

**不选外环**：外环站/地标是 1.4.0 新增的荒野内容（`frontierPlan.js`），空旷、无人、与"城市机器"的题眼相反；环线救急更适合做 M2 的"外环变体"（见 §6.5）。

### 1.3 先把"15 分钟"说清楚

1.4.0 的自动通关脚本跑完整主线只要 **约 280 s 模拟时间**（`docs/Afterglow-release.md` 全主线行），也就是说：15 分钟的切片比现有整条主线还长 3 倍，**它不会自然发生，必须被设计出来**。本报告对 15 分钟的定义：

1. **设计节奏（design pace）**：§2.2 表里的时间戳，代表"第一次玩、会读字、会走错一次路"的预期中位玩家；主线交互在 13:40 完成，15:00 收尾。
2. **乐观下限（speedrun floor）**：熟悉地图的老手约 **4:30**（纯驾驶 ~70 s + 交互 ~25 s + 快进电台/结算）。**我们不把下限当失败**，但用来防止"15 分钟"是假的。
3. **硬上限**：18:00 强制结算（§2.3），任何玩家 22 分钟内必须能走完。
4. **验收口径**：盲测（n=10）**中位 12–18 min**；P10 ≥ 7 min；P90 ≤ 20 min。中位 <10 min 触发"加料档"（§6.4），>18 min 触发"减料/降难档"。

### 1.4 四支柱覆盖率与边界（切片做到哪、不做什么）

| 支柱 | 切片里的形态 | 覆盖度 | 明确不做（留给 1.0/GDD） |
| --- | --- | --- | --- |
| City Pulse | 5 量表（电/水/氧/热 + 信任 40–100）+ 4 态状态机；读现有 `gridRig.online` 与 `rig.film`，写"并网/送货/扫尘/救援"四类玩家杠杆；输出 m10 的 `snapshot()` 0..1 契约 | 35% | 长期演化/街区级热传导/故障链（m2 方向） |
| Living Storm | 现成 `StormField` 的 5 相位移动沙墙 + 积尘账本 + 导航失锁；新增 **确定性风向** 与 **到达时刻公式**、切片专用预报文案 | 55% | 会变道/多风暴实体、预报误差模型、电气（m6 方向） |
| Rig Lab | "值班整备"整屏：2 张卡，都是 1.4.0 已有系统（`perks.motor` 与 NAV 修正），实打实改数值 | 10% | 5 车型、9 类模块槽、升级树、磨损（m4 方向） |
| Radio‑Letters | m8 §11 的 6 段 canon 台词（字幕队列，无 VO）+ 8 条系统短提示 + 林的 SIX-102 收班传输（75 s）+ K1 预演卡（只读，m8 §6.1）；版式借 `letters.js` | 25% | 12–20 角色、6 条居民线、分集广播剧、多结局（m8 方向） |
| 其他 | 沿用：驾驶物理、并网、风暴墙/粒子/雾/曝光、HUD brief、地图、音频风暴/电台提示音 | — | 战役 4 步主线、6 区、契约板、外环 8 项、发射 2:56 影片、车库/涂装/无人机/拍照/计时赛全部**不出现在切片里** |

**切片内输入边界**：仅键盘 + 鼠标；触屏/手柄只做回归不新增（1.4.0 的 gamepad 只覆盖驾驶轴，`input.js:14-30`）；中英双语全量。

### 1.5 与 m8 叙事 canon 的对齐（Sol 388「风墙 / The Wall」）

m8（方向 8，已采纳）定了 3A 的硬 canon：前传周 Sol 387–407（21 班 = 3 幕×7 天），1.4 主线整体落在 **Sol 407** 发射日；`props.js:2475` 的「全球性沙尘暴 Sol 388」= Act I D2；24 名居民 = 12 撤离 + 6 登船 + 6 留城；六封信在 Sol 401–406 逐日写下。**本切片取 Sol 388「风墙」**（m8 §11），叙事资源直接使用 m8 的 `narrative-data.json.slice`，不自造角色：

| 项 | 切片采用 | 来源 |
| --- | --- | --- |
| 日期 / 标题 | **SOL 388 · Act I · D2 · 风墙 / The Wall**（内部代号仍 `night01`，存档 key 不变） | m8 §11；`props.js:2475` |
| 说话人 | 回声（PA）、白（气象）、隼（救援调度）、林（通讯）、小满（夜班调度）、老K（黎明号） | m8 §3.1（18 角色表） |
| 主电台脚本 | `PA-102`（B0）、`WX-102`（B1）、`INT-102a`（B6）、`INT-102c`（B9）、`SIX-102`（B12）、`INT-102b`（可选残骸场支线） | m8 `narrative-data.json.slice.scripts`（全文） |
| 系统短提示 | 8 条 ≤20 字 `N01–N08`（小满/白/隼），明确标注"m1 非 canon，待 m8 审改" | 本报告 §2.4b |
| 收班信 | **SIX-102 林「多出来的短音」**（两行，75 s）替代独立的 6 行留信 | m8 §11.2 |
| 选择 | **K1 预演卡**「第一度电」3 选 1（只记录、不写结局、不写 `rsb.story.v1`） | m8 §6.1（真 K1 在 Sol 393） |
| 下一班钩子 | 「下一班 Sol 389 · 六盏灯」 | m8 §11 beat 6 |

**三处需要 m8/协调者拍板的差异（已做最小化处理）**

1. **K–01 的位置**：m8 INT-102a 说「去低洼地找找它」；本切片把 K–01 放在观星丘 `(60,0)`（距温室 130.7 m），这样 90 s 风暴倒计时刚好在修复/护送时咬合。若改回外环低洼地（PODS `(154,154)`，218 m），单程 +20 s、全程 +60~90 s → 归入 §6.4 的「加料档」，不占 15 分钟主路径。
2. **WX-102 的「二十分钟内到」vs 90 s 倒计时**：切片把 WX-102 放在 B1（出车）作远景预报；B5 `delivered` 时用白的一句 N05「它比预报快。九十秒后前沿启动。」把压缩说圆。3A 正式版 `dayLength 300→1200`（m8 §2.1）时 WX-102 原文可保留。
3. **K1 的日期**：真 K1 在 Sol 393；切片是 Sol 388，所以 Q9 只验证"选择是否有犹豫"，不写任何结局旗标。若协调者认为重复，可把 K1 预演卡列为 P1 可砍项（§6.4）。

---

## 2. 场景脚本

### 2.1 地图与坐标表（全部是仓库实测值，不是估的）

| 用途 | 名称 | 坐标 (x, z) | 半径/触发 | 来源（文件:行） |
| --- | --- | --- | --- | --- |
| 出生/整备 | 车辆整备场光台 | (1.5, −51.5) | 光台 3.9 m（`padHere`） | `props.js:2233`（mx+1.5, mz+8.5） |
| 任务 A | 科研区光台 | (4, 70) | 并网半径 11 m | `props.js:2202`（sx+4, sz+10） |
| 任务 A | 生活舱光台 | (−44, 62) | 并网半径 11 m | `props.js:1965`（vx+16, vz+2） |
| 任务 B | 科研区冷库（取货） | (4, 70) | 停车 1.4 s @ ≤1.55 m/s，r=11 | 同上 |
| 任务 B | 自动物流港 A | (16, −34) | 同上 | `dispatch.js:6` |
| 任务 B | 冰矿提炼厂（提纯站） | (50, 85) | 同上，**已有送货点** | `deliveries.js:14`（[50,85]） |
| 任务 B | 温室（终点） | (−54, 64) | 同上，**已有送货点** | `deliveries.js:8`（[-54,64]） |
| 任务 C | 观星丘 · K–01 | (60, 0) | 修复 8.5 m / 1.2 s；锁 34 m | `config.js:67`、`frontier.js:38,62` |
| 任务 C | 广场中继点 | (−6.77, 9.98) | 护送 8.5 m | `props.js:1431`（hub 光台） |
| 任务 C | 生活舱（护送终点） | (−44, 62) | 护送 8.5 m | `props.js:1965` |
| 参照 | 发射观礼台 | (−16, −17) | — | `config.js:66` |
| 参照 | 通讯阵列光台 / 工厂储罐区光台 | (51, −68) / (57, 80) | 起点即在线（见 §3.1） | `props.js:2161,2032` |

> **重要**：`props.js` 的 6 个并网反应桩位置是**运行时选址**出来的（`siteFor()`，`props.js:2916-3032`，`gridRigs.push` 在 3032），不是固定坐标。切片代码里一律 `base.gridRigs.find(r => r.key==='science')` 取 `r.x/r.z`，**绝不要硬编码反应桩坐标**；光台坐标才是上表的固定值。

**关键距离（`verify_output.txt` 第一节）**：整备场→科研区 121.5 m；科研区↔生活舱 48.7 m；科研区→物流港 A 104.7 m；A→提纯站 123.8 m；提纯站→温室 106.1 m（冰芯线路合计 **334.6 m**）；温室→观星丘 130.7 m；观星丘→广场 67.5 m；广场→生活舱 64.0 m。

### 2.2 逐分钟 Beat Sheet（设计节奏，0:00–15:00）

> 时间 = 切片时钟 S（0:00 = 整备页打开）。**该表是设计配速，不是硬定时器**；真正驱动流程的是 §2.3 的触发器和 deadline。HUD 文案给出 5 元组 `stage | goal | task | context | help`（§3.1.6 / 线框 §4）。

| # | 时间（设计节奏） | Beat | 进入/退出条件 | 玩家在做什么 | 系统/数据 | HUD stage → goal / task | 电台 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 0:00–1:00 | **值班整备**（标题 + Rig Lab 切片） | 打开 `slice-loadout` 页；选择或 45 s 自动选；1:00 回到驾驶 | 读 2 张装备卡，1/2/点击选择 | `LOADOUTS`；`freeze()/resume()`；`expedition.js:39`、`main.js:1452/1462` | （整备页，不显示 brief） | PA-102（m8，18 s） |
| B1 | 1:00–1:35 | **出车**：整备场 → 科研区（121.5 m） | `moveTo(1.5,−51.5, yaw=0)`；到任一光台 14 m 内 | 第一次踩油门，听无线电 | `env.dayT=0.905, dayHold=true`；`holdSky()`；`dayHold` `environment.js:38` | `01 夜班开始` → `科研区 / 生活舱` / `驶上光台，停稳后并网` | WX-102（m8，20 s）；N01 |
| B2 | 1:35–2:50 | **并网两台**（科研区 done 2:00；生活舱 done 2:50，顺序自由） | 每台：在 `LINK_RADIUS=11` 内 `speed<1.6` 停车累计 3.4 s，或 `tune()` 亮区按 E | 学并网；看左上角脉搏第一次抬头 | `updateGrid()` `main.js:995-1135`；`tune()` `834-853`；Pulse 开始（§3.1） | `02 城市脉搏` → `并网生活舱与科研区 1/2` / `停稳 3.4 秒；亮区按 E 瞬间并网` | N02（第一次），N03（两台齐） |
| B3 | 2:50–3:35 | **领冰芯**：生活舱 → 科研区冷库 (4,70) | 进 11 m 且 `speed≤1.55` 累计 1.4 s | 学"停车卸/取货"新动词 | `ICE_RUN`，复用 `deliveries.js:37-40` 的常数 | `03 冰芯派送` → `下一站 科研区冷库` / `货物完好度 100% · 限时 03:30` | N04 |
| B4 | 3:35–6:15 | **冰芯四站**：科研区→A(16,−34)→提纯站(50,85)→温室(−54,64)；3:35 起表，限时 210 s（03:30） | 每站 `dist<11 && speed<1.55` 累积 1.4 s；`impact>3` 扣 `(impact−2)×4`；6:15 送达 | 夜间穿街区送货；学会别撞 | 新 `delivery.js`；`packageStep` 同式；`dispatch.js:6`、`deliveries.js:8,14` | `03 冰芯派送` → 下一站名 / `完好度 xx% · 限时 m:ss`；`context` 刹停百分比 | —（每站 `audio.cue('checkpoint')`） |
| B5 | 6:15–6:50 | **风暴预警**：送达即 `arm(90, −π/4)`；读电台/看地平线 | `ice_done` → `slice.stormArm()`；N05 | 停/慢下来听 90 秒倒计时；决定去高地 | `storm.js:95-104`（补 heading）；`weatherLabel` 切片版（§3.3）；`updateNav()` | `04 风暴预警` → `风暴前沿 1:30 · 生活舱 1:40` / `前往观星丘或先回生活舱` | N05（白，"它比预报快"） |
| B6 | 6:50–7:50 | **搜寻 K–01**：温室→观星丘 130.7 m；E 脉冲 → 锁定 | 进入 34 m `lock`；E `ping()` 4 s 冷/8 s 锁 | 在沙墙前赶到观星丘；开脉冲找信号 | `RESCUE`；复用 `frontier.js:43-48,62`；新 `slice/drone.js`（`sol_kite` 模型） | `05 风暴呼救 · K–01` → `夜空观赏丘 · 巡检机 K–01` / `E 发射脉冲 · 信号 63%` | INT-102a（m8，隼，20 s） |
| B7 | 7:50–8:15 | **修复 K–01**：8.5 m 内 `speed<1.5` 停稳 1.2 s | 状态 `search→repaired`；沙尘 8:00 起到达 | 在沙尘开始落下的同时停稳修无人机 | 复用 `frontier.js:38,65-67`；`audio.cue('sonar'/'sync')` | `context: 刹停修复 62%`；`progress: hold/1.2` | N06（隼，完成后） |
| B8 | 8:15–9:05 | **沙暴护送**：观星丘→广场中继 (67.5 m)→生活舱 (64 m) | 依次穿过两个 8.5 m 圈；7:45 前沿启动，8:00 起尘，8:08–8:34 峰值 | 在失锁的沙暴里靠亮着的反应桩/街灯/记忆找路 | `updateNav()` `main.js:1447-1478`；`NAV` 常数 `1434-1444`；`UI.setNav`；`#nav-chip` | `05 风暴呼救 · 护送` → `带 K–01 回生活舱` / `穿过广场中继点 · 别丢下它` | —（风声；失败走 toast） |
| B9 | 9:05–9:25 | **风暴过去**：8:34 开始退场，8:48–8:53 尘离场，9:01 aftermath | 进入 `aftermath` 相位（9:01）或救援完成 | 喘口气，听下一句 | `storm.js:279-292`；`updateStormPlay` 的 film 账本 `main.js:1355-1423` | `06 风暴之后` → `生活舱区 · 阵列积尘 78%` / `长按 F 吹扫 · 电力上限 33%` | INT-102c（m8，白，15 s） |
| B10 | 9:25–10:40 | **积尘账单**：吹扫生活舱（9:25–10:10）+ 科研区（10:10–10:40） | 距 rig 9 m 内按住 F；`LANCE_TAP=0.30/s`；film≥0.5（见 §3.1.5） | 学会"风暴留下的账单"用吹扫枪付 | `stormPlay`、`FILM` `main.js:1160-1180`、`UI.setFilm` `ui.js:136-145` | `06 风暴之后` → `生活舱 / 科研区` / `按住 F 吹扫积尘 · 电力上限回升` | N07（白） |
| B11 | 10:40–11:10 | **回光台接电台**：生活舱光台停稳 2 s | 光台 3.9 m 内 `speed<1.6` 累积 2.0 s → 开信 | 把车停回生活舱门口 | `shell.open('slice-letter')`；`freeze()`；明信片版式借 `letters.js:36-53` | `07 城市电台` → `生活舱光台` / `停稳 2 秒接入电台` | — |
| B12 | 11:10–12:30 | **林 · 多出来的短音**（m8 SIX-102，75 s，两行字幕；替代 6 行留信） | 自动翻两行；可点击/E 提前；读完按继续 | 停着读信 | 新 `sliceUi.js`；`SIX-102`（m8）；`log-02` 页头 | （信页） | SIX-102（m8，林，75 s） |
| B13 | 12:30–13:40 | **K1 预演卡 → 夜班报告**（评分/评级/指标/值班记录） | K1 三选一（只记录不锁结局）→ `shell.report(html)`（`ui/shell.js:132-134`） | 选一张卡；看成绩；想不想玩下一班 | K1_PREVIEW（m8 §6.1）；评分公式 §3.7；`rsb.slice.night01.v1` | 报告页 | N08（小满） |
| B14 | 13:40–15:00 | **离场**：NEXT SOL 389「六盏灯」卡 / 重开本夜 / 返回标题 | Enter 返回标题；报告页 [R] 重开本夜 | 决定再跑或退出 | `returnHome()`（reload，slice 不写战役存档） | — | — |

**配速甘特（ASCII）**

```
0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15 (min)
|整备|出车|─并网2台─|领冰|────── 冰芯四站 334.6 m ──────|预警|─搜寻K07─|修复|──沙暴护送──|─吹扫─|电台信|─报告─|收尾|
      ↑1:00                                              ↑6:15 arm(90)  ↑7:45 front  ↑8:34 clearing  ↑9:01 aftermath
```

### 2.3 导演状态机、触发与兜底（`src/slice/firstNight.js`）

**状态**：`idle → loadout → play → letter → report → done`。`play` 内部用 `beat` 与 `flags` 推进（触发器驱动，`at` 仅用于遥测偏差统计）。

```
idle ──start('slice')──▶ loadout ──选卡/45s──▶ play ──stopped@habitatPad+2s──▶ letter ──lastLine──▶ report ──Enter──▶ done
                                       │                                   │
                                       └── 任意 deadline 兜底只改 flags ───┴── hardStop 1080s 强制 report
```

**触发器表（`step(dt, ctx)` 每帧读取，全部是现有可观察量）**

| 事件 | 触发条件 | 副作用 |
| --- | --- | --- |
| `loadout_chosen` | 点击/1/2/45 s | 应用 `LOADOUTS[i].apply(perks)`；写 `slice.loadout`；`resume()`；播 WX-102 + N01 |
| `first_link` | `linksOnline >= 1` | N02；`audio.radio('good')` |
| `links_done` | science 与 habitat 均 `online` | N03；`trust += 6` |
| `pickup` | `delivery.idx` 0→1 | N04；`audio.cue('checkpoint')` |
| `delivered` / `ice_failed` | `idx>=4` / `t>limit || integrity<=0` | 成功 `W+=30, trust+=8`；失败 `W+=10, trust−4`；**两者都** `stormArm(90, -π/4)`；成功时播 N05（失败时用 `deadline.iceRunFail=480` 兜底） |
| `storm_armed` | `arm()` 成功调用 | 遥测记录 `t_arm`；开始 `stormPhase` 追踪（白在 `delivered` 的 N05 已报 90 秒） |
| `rescue_call` | `stormArmed && t>=deadline.rescueCall` 或 `delivered` 后 35 s | 生成 K–01 实体（`slice/drone.js`）；INT-102a（m8）；brief 切到 05；指引指向 (60,0) |
| `rescue_locked` | `dist(phys, K01)<34` 且 `ping.lock>0` | 3D guidance 环与 `#beacon` 恢复；指向 K–01 |
| `rescue_repaired` | 8.5 m 内 `speed<1.5` 累计 1.2 s | N06（隼）；K–01 起飞跟随；escort 目标切广场中继 |
| `escort_plaza` | 8.5 m 内穿过广场中继 | 目标切生活舱；`audio.cue('checkpoint')` |
| `rescue_home` | 8.5 m 内抵达生活舱（且已修复） | `trust+=10`；`audio.cue('win')`；K–01 停稳 |
| `rescue_lost` | `t > deadlines.rescueFail (625)` 仍未 home | toast「K–01 失联」；`trust−4`；继续后续 |
| `aftermath` | `stormField.phase==='aftermath'` 首次 | INT-102c（m8，白）；brief 切 06；记录 `film0 = {hab, sci}`；评估"积尘账单" |
| `cleaned` | `hab.film<=0.10 && sci.film<=0.10` | N07 已播；`trust += 6`（一次性）；`audio.radio('good')` |
| `letter_ready` / `letter` | 光台停 2 s 或 `deadline.letter=760` 兜底 | `freeze()`；打开 `slice-letter`（SIX-102）；记录 `pulseAvg`、`filmEnd` 快照 |
| `report` | K1 预演 + 信读完 / `deadline.report=900` / `hardStop=1080` | 计算评分；写 `best`；`shell.report`；N08 |

**兜底表（保证任何玩家都能走到结算，且失败有叙事而不是软锁）**

| 场景 | 默认 | deadline（切片时钟） | 兜底动作 |
| --- | --- | --- | --- |
| 玩家找不到/不并网 | — | `linksDone = 300`（5:00） | 自动把仍暗的一台 `online=true`，`trust−4`，toast「远程合闸 · 迟到」；Pulse 继续 |
| 冰芯超时/损坏 | `ICE_RUN.limit=210 s` | `iceRunFail = 480`（8:00） | 判失败：`W+=10, trust−4`，仍 `arm(90)`；目标切换到救援 |
| 玩家一直不送完也不失败 | — | 同上 480 | 同上（防止用 4 个站把时间拖到 20 分钟） |
| 救援从未开始 | `delivered` 后 35 s 自动呼救 | `rescueCall=430` | 强制 `rescue_call` 事件；K–01 生成（即使玩家在远处） |
| 救援没救回 | — | `rescueFail=625`（10:25） | K–01 失联；`trust−4`；目标切回生活舱/吹扫 |
| 不吹扫 | — | 无硬 deadline；`deadline.letter=760` 兜底开信 | 分数低（尘埃分量 0），但不拦流程 |
| 不回光台/不读信 | — | `letter=760`（12:40）自动开信；`report=900`（15:00）自动结算；`hardStop=1080` | 强制进信/报告 |
| 帧率暴跌 | 现有 auto-degrade `main.js:2729-2745` | — | 沿用；切片不加特效 |

**快速档 / 慢速档规则**：不按真实时间压缩剧情，只压缩"等待"：`min(1, 迟到>90 s ? 0.6 : 1)` 作为 `radio auto-advance` 的速度系数；救援修复 hold 从 1.2 s 降到 0.8 s（仅当超时 >120 s）。这两条是**可选项**，P1 之后再做（S‑19）。

### 2.4 电台脚本（m8 canon 6 段 + 8 条系统短提示；全部字幕，无 VO）

#### 2.4a m8 §11.2 的 6 段 canon 台词（全文引用 `narrative-data.json.slice.scripts`，**不复制文本**）

| ID | 说话人 | 时长 | 触发（切片） | 内容摘要 | 备注 |
| --- | --- | --- | --- | --- | --- |
| PA-102 | 回声（PA） | 18 s | `loadout_open`（0:00） | 红色警报、户外班次暂停、06 留在整备场待命 | 整备页背景播；与"你偏要出车"形成反讽 |
| WX-102 | 白 | 20 s | `sortie`（1:00） | 风墙在西北 40 km、比昨天快一倍、20 分钟内到 | 远景预报；N05 在 B5 解释"它比预报快" |
| INT-102a | 隼 | 20 s | `rescue_call`（6:50） | K–01 失联、去低地找它、它怕黑更怕一个人 | 触发第 05 段目标 |
| INT-102c | 白 | 15 s | `aftermath`（9:01） | 「它没有走。它绕着环线走了一圈，又回来了。……把这句话记下来，06。」 | 承接风墙/风暴回旋 canon |
| SIX-102 | 林 | 75 s | `letter`（11:10） | 「多出来的短音」——校准多回的一声音，是你自己的 | **替代 6 行留信**；停着读（信页），不边开边读 |
| INT-102b | 老K | 20 s | `wreck_optional`（可选） | 黎明号迫降三号残骸带的求救 | **不在 15 分钟主路径**：风暴后残骸场 `(−60,0)` 出现可选 beacon；听不听都不影响评分与结局 |

#### 2.4b m1 系统短提示（N01–N08；≤20 汉字/条；标注"非 canon，待 m8 审改"）

| ID | 触发 | 说话人 | 中文 | English | 停留 |
| --- | --- | --- | --- | --- | --- |
| N01 | `sortie_done` | 小满 | 生活舱和科研区掉线了。先去光台并网。 | Habitat and Science are off the grid. Get to the pads and link them. | 4 s |
| N02 | `first_link` | 小满 | 并上了。左上角——生活舱的脉搏。 | Link's up. Top left — the habitat's pulse. | 3.5 s |
| N03 | `links_done` | 小满 | 电回来了，水还在掉。冷库有冰芯。 | Power is back. Water is still falling. The cold store has ice cores. | 4 s |
| N04 | `pickup` | 小满 | 别急刹，别撞。冰芯经不起。 | Easy on the brakes. The cores won't take a hit. | 3.5 s |
| N05 | `delivered` | 白 | 它比预报快。九十秒后前沿启动。 | It's faster than forecast. Front launches in ninety seconds. | 4 s |
| N06 | `rescue_repaired` | 隼 | 信号回来了。带它回生活舱。 | Signal's back. Take it to the habitat. | 3.5 s |
| N07 | `aftermath`（或 `cleaned` 前） | 白 | 风暴过去了。光台积灰，出力掉了一半——长按 F 吹扫。 | Storm's gone. The arrays are coated — half yield. Hold F and blow them clean. | 5 s |
| N08 | `report` | 小满 | 收班。下一班 Sol 389，六盏灯。 | Shift over. Next: Sol 389, six lamps. | 4 s |

**播放规则（`src/slice/sliceUi.js` 的电台队列）**

- 同一时刻只显示 1 条；队列最多 3 条；新条目在旧条目到期（或跳过）后接上；丢弃最旧记 `radioDrop`。
- **m8 脚本**每条按 `dur` 播完（可按两行断句显示）；2 s 后可 **点击 / E** 跳过——**不抢空格**（空格是手刹/刹停）。**边开边播的只有 ≤20 s 的 WX-102 / INT 短句**；75 s 的 SIX-102 在 `freeze()` 的收班信页读，不占驾驶注意力。
- **短提示** `hold = max(3.5, 0.16×zh字数 + 2)` 秒。
- 音频：`audio.radio('beep')` 开场提示音；`'good'` / `'bad'` 用于正负事件；无人声（§3.6 的无 VO 回退）。EN 模式取 m8 数据里的 `en` 字段或下表 `en` 列。
- 语言：m8 台词双语成对（已在其数据里）；N01–N08 见上表。**不往 `i18n.js` 的 EN 表里加散条**（该表是中文 key 字典，m8 R‑07 已指出不可扩）。

### 2.5 收班传输与 K1 预演卡

**收班信页 = m8 `SIX-102`（林，「多出来的短音」）**，替代独立的 6 行留信。

- 页头：`值班日志 log-02 · 风墙 / The Wall`（m8 `logs[1]`）；署名：`通讯员 · 林`；正文：SIX-102 两行（中文 2 句 / English 2 句）。
- 版式借 `letters.js:36-53` 的明信片构图（SVG 480×136：天空条、邮戳、手写行）与 `ui/shell.js:100-105,149-150` 的翻页机制；在 `sliceUi.js` 内联同款 SVG（约 40 行）。
- 播放：两行按 75 s 的 `dur` 分配（每行 ~37 s，可点击/E 提前）；读完 → **K1 预演卡** → 报告。

**K1 预演卡（m8 §6.1；只记录、不写旗标）**

```
┌──────────── 第一度电 · The First Watt ────────────┐
│ 复电后的第一度电先给谁？                            │
│ [1] 生活舱供暖   热+6 · 信任+2                     │
│ [2] 温室补光     水+4 · 信任+1                     │
│ [3] 通讯阵列     信任+2 · 解锁全图信标              │
│ （预演 · 不写入结局旗标；遥测记 k1_preview）         │
└────────────────────────────────────────────────────┘
```
交互：1/2/3 或点击；3 s 不选默认 1（不影响评分）；写入 `slice.log.events` `{k:'k1_preview', pick}`；不写 `rsb.story.v1`（m8 的正式 key）。卡片样式复用 `.contract-card`（`contracts.js:137-154`，m8 §6.6 已给线框）。

---

## 3. 系统规格

### 3.1 SlicePulse —— City Pulse 的 5 量表最小即时版（`src/slice/pulse.js`，~160 行）

#### 3.1.1 定位与设计律

- 只盯 **生活舱区 A–D 舱（24 人）** 的四条资源读数 + 一条信任：**电 P、水 W、氧 O、热 H**（0–100）+ **信任 T（40–100，m8 §6.3 的 base = 40）**。这是 3A 版 **City Pulse 五量表的首次亮相**（m8 §11 beat 5），但只实现最小即时版。
- **两条铁律**（写进 code review 清单）：
  1. **每个读数必须有杠杆**：P ← 并网/积尘；W ← 冰芯派送/水泵；O ← 电力（洗涤塔）；H ← 电力（供暖）；T ← 并网/送货/救援/清扫。切片里没有随机波动。
  2. **每次操作 5 秒内必须被看到**：并网后 P 立刻 +1.8/s 上升、光台/街灯变亮（`updateGrid` 的 `emissiveIntensity` 与 `r.power`）；送货后 W 跳 +30；吹扫后 P 上限回升；H 在电 ≥30 后 +0.10/s 抬头。
- **接口 = m10 的 HMI 契约**：`pulse.snapshot()` 输出 `{power, water, oxygen, heat, trust}`（全部 0..1）+ `delta10` + `causeKey` + `zoneStates`（1.0 由 `src/ui/hmi.js` 按 ok≥0.60 / warn≥0.35 / crit≥0.15 上色）。切片自己的 5 条 HUD 读的就是 snapshot，不另定义阈值。
- **不做**：长期演化、街区级热传导、故障链（m2 的完整 GDD 规格）。日/夜与 1200 s Sol 迁移按 m8 §2.1，切片 `env.dayHold` 停在 21:43。

#### 3.1.2 状态与输入

```js
SlicePulse.state = {
  P: 34, W: 42, O: 86, H: 62, T: 40,  // 0..100; trust 40..100 (m8 §6.3 base 40)
  pulse: 52.0,                        // .35P + .25W + .20O + .20H
  state: 'STRAINED',                  // CRITICAL | STRAINED | STEADY | THRIVING
  since: 0, acc: 0, t: 0,
};
```
输入（每帧由 main.js 传入的只读句柄）：
```js
{ habOnline: !!habRig.online, sciOnline: !!sciRig.online,
  habFilm: habRig.film, sciFilm: sciRig.film,   // 0..1，main.js:1372-1376 每帧写入
  frozen: paused || loadoutOpen || letterOpen }
```

#### 3.1.3 时间步与公式（固定 0.25 s 子步，与帧率无关）

```
acc += min(dt, 0.25); while (acc >= 0.25) { step(0.25); acc -= 0.25; }

// (1) 电：并网后才有上限；上限被积尘压低 —— FILM.YIELD 0.85 (main.js:1175)
if (habOnline) {
  cap = 100 * (1 - 0.85 * habFilm);
  P  += clamp(cap - P, -2.0, +1.8) * h;      // 升 1.8/s；被积尘压上限时最快 2.0/s 跌
} else P -= 0.13 * h;                         // 掉线：34 → 0 约 262 s
P = clamp(P, 0, 100);

// (2) 水：24 人消耗 0.05/s；水泵要 电>=30 且 两台都并网；科研区积尘降低泵效
pump = (habOnline && sciOnline && P >= 30) ? (1 - 0.85 * sciFilm) : 0;
W += (-0.05 + 0.035 * pump) * h;              // 净 -0.05 ~ -0.015 /s
W = clamp(W, 0, 100);

// (3) 氧：洗涤塔要 电>=25
O += (habOnline && P >= 25 ? +0.06 : -0.08) * h;
O = clamp(O, 0, 100);

// (4) 热：供暖要 电>=30
H += (habOnline && P >= 30 ? +0.10 : -0.06) * h;
H = clamp(H, 0, 100);

// (5) 脉搏与状态
pulse = 0.35*P + 0.25*W + 0.20*O + 0.20*H;
mn = min(P, W, O, H);
raw = (mn < 15 || pulse < 35) ? 'CRITICAL'
    : (pulse >= 70 && mn >= 50) ? 'THRIVING'
    : (pulse >= 55 && mn >= 35) ? 'STEADY'
    : 'STRAINED';
// 恶化立即；好转需在新状态条件内连续 hold 秒（STEADY/THRIVING 3 s，STRAINED 2 s）
```

**事件 → 信任 T（40–100，m8 §6.3 base 40）**：两台并网 `+6`；冰芯送达 `+8`；K–01 返航 `+10`；两台光台都吹净（film≤0.10）`+6`（全成 = 70）。惩罚：任一量表首次 `<15` 扣 `−4`（每夜一次）；兜底/失败（并网迟到、冰芯失败、救援失联）各 `−4`，下限 0，同一事件不重复扣。

**与现有系统的耦合（全部读现有量，零新物理）**

| Pulse 量 | 读/写 | 现有来源 |
| --- | --- | --- |
| `habOnline/sciOnline` | 读 `base.gridRigs` 的 `online`；写由 `updateGrid()` 完成 | `main.js:995-1135`，`props.js:3032` |
| `habFilm/sciFilm` | 读 `rig.film`（`updateStormPlay` 每帧按 `stormField.local(r.x,r.z)*dt*0.016` 累积） | `main.js:1372-1376`，`FILM.DEPOSIT=0.016` `1168` |
| 吹扫 | 按住 F，`LANCE_TAP=0.30/s`，半径 9 m，耗电 0.011/s | `main.js:1394-1421`，`FILM.LANCE_*` `1170-1176` |
| 电力上限 | `1 - 0.85*film` 与 `updateGrid` 里太阳能 `film` 项同式 | `main.js:1024` |
| 视觉 | 并网 → `r.mats[0/2]` 发光、街灯、光柱；积尘 → `RIG_DUST` 混色 | `main.js:1095-1134` |

#### 3.1.4 状态阈值与语义（色弱友好：符号 + 文字 + 条长 + 颜色四重）

| 状态 | 规则 | 颜色 | 图标/文案 | 玩家含义 |
| --- | --- | --- | --- | --- |
| `CRITICAL 危殆` | `min(P,W,O,H)<15 ‖ pulse<35` | `#ff5a4a` | `▲` 闪烁 2 Hz +「危殆」 | 有人会出事：立刻处理最低那项；信任 −4（一次） |
| `STRAINED 告急` | 未达下面两条 | `#ffb140` | `◆` +「告急」 | 有一项在掉；读条找最低 |
| `STEADY 维持` | `pulse≥55 && min≥35` | `#5fd4e8` | `●` +「维持」 | 撑得住，但不是满分 |
| `THRIVING 安稳` | `pulse≥70 && min≥50` | `#71e6c8` | `✦` +「安稳」 | 24 个人睡得很沉 |

- 单条读数的 ok/warn/crit 颜色与 m10 `hmi.js` 一致（0.60 / 0.35 / 0.15）；状态徽章 = 复合脉冲阈值（上表）。颜色取自 `docs/SPEC-Sol.md` 的既有语义（青=电力/导航，琥珀=信号/警告）；另加 **前缀汉字 + 箭头方向（▲/▼）**，不靠颜色单独传意。
- 主色弱风险（m10 实测）：默认 ok `#8ee06a` vs warn `#ffd264` 在 protan 下 ΔE=3.0；切片改用 m10 建议的 CVD 三色 `#56b4e9 / #f0e442 / #d55e00` 作为 5 条读数的告警色，并始终带符号/文字。

#### 3.1.5 黄金轨迹表（5 量表，设计节奏；`verify_output.txt` 可复算）

| 切片时刻 | 事件 | P | W | O | H | pulse | 状态 | filmH | filmS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1:00 | 出车（初始） | 34.0 | 42.0 | 86.0 | 62.0 | 52.0 | STRAINED | 0 | 0 |
| 2:30 | 并网前最低段 | 22.3 | 37.5 | 78.8 | 56.6 | 44.2 | STRAINED | 0 | 0 |
| 3:30 | 科研+生活舱并网后 | 92.2 | 35.7 | 79.2 | 58.5 | 68.7 | STEADY | 0 | 0 |
| 4:30 | 水跌到 35 以下（催送货） | 100.0 | 34.8 | 82.8 | 64.5 | 73.2 | STRAINED | 0 | 0 |
| 6:30 | 冰芯送达 +30 水 | 100.0 | 63.0 | 90.0 | 76.5 | 84.1 | THRIVING | 0 | 0 |
| 8:00 | 前沿已启动 15 s，尘刚到生活舱 | 95.4 | 61.7 | 95.4 | 85.5 | 85.0 | THRIVING | 0.07 | 0.04 |
| 8:30 | 峰值中段，积尘上来了 | 54.6 | 60.9 | 97.2 | 88.5 | 71.5 | THRIVING | 0.55 | 0.52 |
| 9:00 | 尘落定（峰值已过） | 30.3 | 59.8 | 99.0 | 91.5 | 63.7 | STRAINED | 0.82 | 0.82 |
| 9:30 | 正在吹扫生活舱（9:25 起 F 2.8 s） | 39.7 | 58.7 | 100.0 | 94.5 | 67.5 | STEADY | 0 | 0.82 |
| 10:00 | 电力回升中 | 93.7 | 57.5 | 100.0 | 97.5 | 86.7 | THRIVING | 0 | 0.82 |
| 10:30 | 吹扫科研区（10:20 起 F 2.8 s） | 100.0 | 56.5 | 100.0 | 100.0 | 89.1 | THRIVING | 0 | 0 |
| 11:00 | 两光台吹净 | 100.0 | 56.1 | 100.0 | 100.0 | 89.0 | THRIVING | 0 | 0 |

> 说明：`film` 是**上界参考**（用 `coverage` 直接积分；实际 `StormField.local()` 含 amplitude×fingers 噪声，实测预计 0.6–0.85）。CDP 断言用「风暴后 `hab.film ≥ 0.5` 且 `P 上限 ≤ 60`」这种稳健不等式。设计节奏下 `pulseAvg = 71.0`、`pulseMin = 42.5`、`trust = 70`。

#### 3.1.6 Pulse HUD 读数规则（写进 `displayFlight` 的 slice 分支）

- **位置**：并入 `#brief` 面板（`index.html:31`）下方，不新增独立面板——m10 实测 1280×800 下 `#brief` 已占 3.05%、HUD 面板总预算 5%；把 5 条读数作为 `#brief` 内的紧凑附加块（`#pulse-hud`），并使 `body.slice-night #power-hud{display:none}`（切片里 P 与车电池是两件事，避免两条电条打架）。`#brief` 在 1.4 的 afterglow 主题里位于**左上**（`afterglow.css:57`），不是"顶部中央"。
- 每 0.25 s 更新一次（不每帧写 DOM；`sliceUi.paintPulse()` 比对文本）。
- 每行：`标签(电/水/氧/热) + 12 格条 + 百分数 + 趋势箭头`；趋势 = 最近 2 s 的符号（±0.5 内显示 `·`，对齐 m10 的死区思路）。
- 底部：`信任 ▓▓▓▓▓▓▓░░ 70 / 100` + `24 人 · 生活舱 A–D`；状态徽章在右上。
- 无障碍：`role="status" aria-live="polite"`，只在状态切换时播报，不每帧播报。

#### 3.1.7 存档

SlicePulse 本身**不单独存档**（一次 15 分钟，中途退出重来）；只把 `best` 与最近一次遥测写 `rsb.slice.night01.v1` / `rsb.slice.night01.log`（schema 见 §3.7）。重开本夜 = `slice.reset()` + 重置 5 类对象（见 A14）。

---

### 3.2 冰芯派送 —— 战役态软任务（`src/slice/delivery.js`，~120 行）

#### 3.2.1 为什么不能直接用 `beginTrial` + `packageStep`

1.4.0 的货运是 `race` 模式：`beginTrial()`（`main.js:609-634`）把 `race.active=true`，而 `update()` 里只有 `if(!race.active && !locked)` 才跑 `updateStormPlay/updateNav/campaignTime`（`main.js:2106-2109`）。也就是说**送货期间风暴不会动、City Pulse 不会动、积尘不会记**——这和切片"风暴在送货后立刻来"的设定冲突。`packageStep()`（`deliveries.js:30-47`）也依赖 `race.cargo/gates/idx/integrity/hitDelay/hold` 这一组 race 字段。所以切片写一个**战役态软任务**，数值全部与 `packageStep` 对齐，1.0 再把两者合并（见 §6.5）。

#### 3.2.2 数据（`ICE_RUN`）

停在四处，顺序固定：**科研区冷库 (4,70) → 自动物流港 A (16,−34) → 冰矿提炼厂 (50,85) → 温室 (−54,64)**。合计 334.6 m。
`limit = 210 s`（设计节奏 3:35 起表 → 6:15 完成 = 160 s；留有 50 s 余量给迷路/碰撞修复）。
`hold = 1.4 s`，`radius = 11 m`，`maxSpeed = 1.55 m/s`，`fragile = 4`，`hitThreshold = 3`，`hitCooldown = 0.55 s` —— 全部照抄 `deliveries.js:33-40`。

#### 3.2.3 公式

```
step(h, phys):
  if (idx >= stops.length || failed) return
  t += h
  hitDelay = max(0, hitDelay - h)
  if (phys.impact > 3 && hitDelay == 0):
      integrity = max(0, integrity - (phys.impact - 2) * 4)   // 易碎 ×4（deliveries.js:34）
      hitDelay = 0.55
      emit 'damage' { impact: phys.impact, integrity }
  s = stops[idx]; near = hypot(phys.x - s.x, phys.z - s.z) < 11
  hold = (near && phys.speed < 1.55) ? hold + h : 0
  if (hold >= 1.4):
      hold = 0; idx++
      emit 'stop' { id: s.id, idx }
      if (idx == stops.length):
          success = true
          score = ceil((limit - t)*10 + integrity*12)        // 与 deliveries.js:44 同式
  if (integrity <= 0 || t > limit):
      failed = true
```

**事件**：`pickup`（idx 0→1）、`stop`（每一站）、`deliver`（成功）、`damage`（每次撞击）、`failed`。
**失败**：`integrity<=0` 或 `t>210` → `W += 10, trust −4`，失败时不播 N05（由 toast 提示），剧情继续走风暴。
**UI**：复用 `#brief`（stage/goal/task）与 `#context`（刹停百分比）与 `#taskbar`（progress = idx/stops）；`goal` 显示下一站名，`task` 显示 `货物完好度 xx% · 限时 m:ss`；`context` 在 11 m 内显示 `刹停卸货 xx%`；每站 `audio.cue('checkpoint')`，撞击 `audio.cue('miss')`。核对 `freightText()`（`deliveries.js:48-63`）的文案风格即可直接借。

---

### 3.3 风暴排程 —— 让现有的 StormField 变成一个可排期的事件

#### 3.3.1 现有事实（`src/world/storm.js`）

- 相位机：`calm → watch(42 s) → front → peak(26 s) → clearing → aftermath(55 s) → calm`（`HOLD` `storm.js:23`）。
- `LEAD_SPEED=21`、`TAIL_SPEED=27`、`SPAWN=320`、`SLAB_TAIL=260`、`BAND=46`（`storm.js:24-28`）；`WATCH_CREEP=2.95`（`37`）。
- 前沿行进 22.857 s 进入 peak：`(SPAWN*0.5 − (−SPAWN)) / 21 = 480/21`；peak 内 trail 以 6 m/s 从 −580 到 −424；clearing 从 −424 到 +320 需 744/27 = 27.556 s；加 aftermath 55 s → **front→calm 共 131.41 s**（`verify_output.txt`）。
- 缺陷 1：`_startEvent()` 随机抽风向（`storm.js:219-224`）→ 切片/盲测不可复现。
- 缺陷 2：`arm(lead)` 的语义是"前沿启动前还有 lead 秒"（`storm.js:90-104`；`hold = max(4, lead − 42)` 再走 42 s watch）。而 `weatherLabel` 在 calm 里显示的 `in = hold − t` 是**距 watch 启动**的时间，不是距前沿启动/抵达的时间（`main.js:185-199, 1192-1215`）——玩家会读到 0:48 而电台说 90 秒。切片必须单算。

#### 3.3.2 补丁 P‑STORM（`storm.js` 约 +12 行）

```js
// 1) arm 接受可选风向
arm(lead = 100, heading = null) {
  ... existing ...
  this.pendingHeading = heading;            // null = 保持随机（战役不变）
  return this;
}
_startEvent() {
  const fixed = this.pendingHeading; this.pendingHeading = null;
  this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;
  ... existing ...
}
// 2) 解析式：从现在起，(x,z) 何时第一次吃到尘（-1 = 当前没有排期）
impactIn(x, z) {
  const s = this.along(x, z);
  if (this.phase === 'calm') {
    if (!this.scheduled || !Number.isFinite(this.hold)) return -1;
    return (this.hold - this.t) + HOLD.watch + (s - BAND + SPAWN) / LEAD_SPEED;
  }
  if (this.phase === 'watch') return (HOLD.watch - this.t) + (s - BAND + SPAWN) / LEAD_SPEED;
  if (this.phase === 'front') return Math.max(0, (s - (this.edge + BAND)) / LEAD_SPEED);
  return 0;
}
```

#### 3.3.3 切片排程与时刻表

- **触发**：冰芯送达（或失败兜底）那一刻 `stormField.arm(90, -Math.PI/4)`（`holdSky()` 在切片开始；`scheduled=true` 后不会再掷骰子）。
- **风向 `heading = -π/4`**：`wx=cos=+0.707, wz=sin=−0.707`，表示风从 **西南**吹向东北；`along(x,z)=0.707(x−z)`。于是沙墙先吞西南的生活舱/温室（s=−75/−83），再吞科研区（−47）、广场（−12），最后扫过北边的整备场和东边的观星丘（+37/+42）——**玩家从温室往观星丘开时，墙在后面追**。
- **时刻公式（T_arm 起算）**：
  - watch 开始 `48 s`；front 启动 `90 s`；peak 开始 `90 + 22.857 = 112.857 s`；clearing 开始 `138.857 s`；aftermath 开始 `166.413 s`；calm `221.413 s`。
  - 任意点 `(x,z)` 起尘：`90 + (along(x,z) − 46 + 320) / 21`（`edge + BAND = s`，`edge = −320 + 21·t`）；尘离场：`90 + 48.857 + (along(x,z) + 470) / 27`。
- **设计节奏（T_arm = 6:15 = 375 s）绝对时刻表**（`verify_output.txt`）：

| 点 | along | 起尘（+s） | 起尘时刻 | 尘离场时刻 |
| --- | --- | --- | --- | --- |
| 温室 (−54,64) | −83.4 | +99.1 | 7:54 | 8:48 |
| 生活舱 (−44,62) | −75.0 | +99.5 | 7:54.5 | 8:48.5 |
| 科研区 (4,70) | −46.7 | +100.8 | 7:56 | 8:50 |
| 广场 (−6.77,9.98) | −11.8 | +102.5 | 7:57 | 8:51 |
| 整备场 (1.5,−51.5) | +37.5 | +104.8 | 8:00 | 8:53 |
| 观星丘 (60,0) | +42.4 | +105.1 | 8:00 | 8:53 |

  相位：watch 7:03 → front 7:45 → peak 8:08 → clearing 8:34 → aftermath 9:01 → calm 9:56。

#### 3.3.4 切片专用天气预报文案（替换 `main.js:2670` 的 `weatherLabel(st)`）

只在 `sliceActive` 时生效（`slice.weatherLabel(st)`），单位 `m:ss`，以**前沿启动**与**生活舱起尘**为准（不再出现"0:48"的歧义）：

| 相位 | 文案（zh / en） | 备注 |
| --- | --- | --- |
| calm 未排期 | `晴朗` / `Clear` | 切片开头 `holdSky()` → `hold=∞` |
| calm 已排期 | `⚠ 风暴前沿 m:ss · 生活舱 m:ss` | `frontIn = (hold−t)+42`；`impactHab = frontIn + (alongHab−46+320)/21`（设计节奏= +9.5 s） |
| watch | 同上，`frontIn = 42−t` | 地平线可见沙墙；N05 在 B5 已报 90 秒 |
| front | `⚠ 沙暴前沿 · 生活舱 m:ss` | `impactIn(hab)`；`o.on` 时优先显示 `◈ 沙暴过境` |
| peak / clearing | `◈ 沙暴过境 · 生活舱阵列积尘 xx%` | 与现有 `weatherLabel` 一致 |
| aftermath | `暴后降尘 · 生活舱阵列积尘 xx%` | 驱动 B10 吹扫 |

> 现有 `weatherLabel`（`main.js:1192-1215`）保留给战役模式，不改；切片只换调用点的一行三元式。

#### 3.3.5 风暴与 Pulse / 导航的耦合（全部走现有代码）

- **积尘 → P 上限**：`updateStormPlay()` 已经按 `stormField.local(r.x,r.z)*dt*0.016` 写 `rig.film`（`main.js:1372-1376`）；Pulse 只读 `habFilm/sciFilm`（§3.1.3）。
- **导航失锁**：`updateNav()` 已有 `dust = max(stormField.local(phys), st.stormF*0.55)`，`load = clamp((dust−0.30)/0.70)`，`nav.lock −= dt*0.62*load`，`lock<0.34` 即 `blind`（`main.js:1447-1478`）。在满尘下 **约 1.1 s 失锁**；尘散后 `HOLD=1.8 s` + `rate = 0.34*(0.30+0.70*min(1,lm/2))` 重新锁定（附近有 2 个亮着的光台 ≈ 0.34/s → 约 3–5 s）。这天然就是"沙暴里看不见箭头，靠亮着的反应桩/街灯开"的机制，无需新写一行。
- **失锁时的可读线索**（必须保证）：亮着的反应桩（`updateGrid` 的发光核心/光柱，`main.js:1095-1134`）、街灯（`environment.js` streetLights）、被护送无人机自身的 `0x60ffde` 光（`patrol.js` 的 glow 逻辑，切片 drone 复用）、以及 `#nav-chip` 的「信标失锁 xx% · 地标 n」。
- **性能**：风暴墙/粒子/曝光/泛光全是现成的（`storm.js:390-576`、`main.js:2426-2440, 2620-2660`），切片不新增任何后处理或粒子池。

---

### 3.4 核心救援 K–01（`src/slice/rescue.js` ~120 行 + `src/slice/drone.js` ~110 行）

#### 3.4.1 阶段机

```
idle ──rescue_call──▶ search ──E ping & dist<34──▶ locked(仍 search)
search/locked ──dist<8.5 & speed<1.5 累计 1.2 s──▶ repaired
repaired ──抵达广场中继 8.5 m──▶ escort2 ──抵达生活舱 8.5 m──▶ home
search…escort2 ──t > deadline.rescueFail(625)──▶ lost
```

#### 3.4.2 常数（全部与 1.4 外环救援同值，玩家在 1.0 里学一次就够）

| 常数 | 值 | 来源 |
| --- | --- | --- |
| 修复半径 `patrolRadius` | 8.5 m | `frontier.js:38` |
| 修复停车阈值 / 时长 | `speed<1.5`，`hold 1.2 s` | `frontier.js:65-67` |
| 脉冲冷却 / 锁定时长 / 锁定显示距离 | `4 s / 8 s / 34 m` | `frontier.js:47,62` |
| 护送判定 | 进入 8.5 m 即过（无需停车） | `frontier.js:71-79` |
| 位置 | 观星丘 (60,0) → 广场 (−6.77,9.98) → 生活舱 (−44,62) | `config.js:67`、`props.js:1431,1965` |

#### 3.4.3 无人机表现（新资产 0；复用 1.4 的 `sol_kite`）

- `src/slice/drone.js`：`loadModel('sol_kite')` + `cloneModel` + `cloneMaterials`（`world/assets.js` 已有），定位 `(60, surfaceAt(60,0)+0.03, 0)`，朝向玩家；状态灯 `light_rescue` 自发光 `1.4 + 7*max(0,cos(t*5))^6`；修复时旋翼转速跟 `hold/1.2`；修复后跟飞（复用 `patrol.js:84-136` 的跟随弹簧与 `0x60ffde` 点光，半径/高度参数照抄）。
- 脉冲波：把 `patrol.js:8-35` 的 `makePulse()` 加一个 `export`（1 个词），切片直接 import，避免复制第二份 shader。
- 性能：1 个 GLB clone + 1 张 428 m 高度场 decal（仅 ping 后 2.35 s 内可见）→ 增量 ≤ 2 draw call（A16）。

#### 3.4.4 与沙暴的咬合（为什么这个救援值得写进切片）

- 设计节奏：7:50 开修 → 8:00 观星丘起尘（**修的时候尘刚到**）→ 8:08 peak → 8:15 出发 → 8:34 clearing → 8:53 观星丘尘清 → 9:05 抵达生活舱（尘已散一半）。
- 护送 131.5 m 里，`nav.lock` 会在起尘后约 1.1 s 掉到 blind（`main.js:1462,1470`）；箭头消失，玩家必须靠**亮着的科研/生活舱反应桩光柱、街灯、以及跟在身后的 K–01 光点**把车开回生活舱。这就是 Living Storm 的"眼睛被拿掉"体验，也是惯性导航 loadout 的用武之地（失锁速度 ×0.45 → 约 2.5 s，且地标识别 58→72.5 m）。
- 失败也有戏：`rescue_lost` 走 toast「K–01 失联」，信任 −4，结算里显示「K–01 未返航」，不拦流程。

---

### 3.5 值班整备 —— Rig Lab 的 10% 切片（`slice-loadout` 页）

| 选项 | 名称 | 效果（必须可测） | 现有接入点 | 为什么这样切 |
| --- | --- | --- | --- | --- |
| 1 | 涡轮增压 `Turbine` | `perks.add('motor')` → 冲刺消耗 `1/3 → 1/4.5` per s（**冲刺持续 +50%**，`expedition.js:39`） | `expedition.js:9` 既有升级文案；`main.js` `drive()` 读 `perks` | 零新代码；把 1.4 的"整备场升级"提前成开局面板 |
| 2 | 惯性导航 `Inertial` | 切片修正：`NAV.DECAY × 0.45`（失锁更慢）且 `NAV.LAND_R × 1.25`（地标识别 58→72.5 m） | `main.js:1452`（reach）、`1462`（lock）；**不要**直接 `perks.add('comms')`，那会 `nav.lock=1` 全免疫（`main.js:1469`），拆掉沙暴教学 | 直接复用 1.4 通讯阵列升级的题眼（`expedition.js:11`），但把它调成"韧"不是"免" |

- 选择写入 `rsb.slice.night01.v1.lastLoadout` 与本次遥测 `loadout`；两选项的差异由 CDP 对照验证：同一沙暴、同一位置，`inertial` 首次失锁时间 ≥ `motor` 的 1.8 倍；`motor` 冲刺持续时长 ≥ +40%。
- 45 秒不选默认选项 1（提示音 + 自动出发）。整备页是本切片**唯一**的模态界面；没有教学关、没有强制弹窗。
- 边界：**这不是 Rig Lab 系统**。它只证明"开局一个数值选择 → 10 分钟后被风暴兑现"的 Rig‑Lab 语法成立；真正的 5 车型/9 槽/升级树由 m4 出规格，在 1.0 替换本页。

---

### 3.6 电台字幕、收班传输与 K1 预演卡（`src/slice/sliceUi.js` 内，~160 行）

- **字幕队列**：`queue.push({id, by, text, hold})`；同一时刻一条；新条目在旧条目到期（或跳过）后接上；队列长度 3；丢弃最旧（记 `radioDrop`）。m8 的 6 段脚本按 `dur` 播（18/20/20/15/75/20 s），N 系列短提示按 `hold = max(3.5, 0.16×zh字数 + 2)` s。
- **DOM**：`<div id="radio-line" hidden><span id="radio-speaker"></span><span id="radio-text"></span></div>`，底部居中（`#context/#controls` 上方 ~3.2em，不遮住它们）；`pointer-events:none`；`#radio-line` 使用 `.subtitle` 样式（2 行 max，`text-wrap:balance`）。
- **跳过**：2 s 后可 **点击 / E** 跳过；**不抢空格**（空格是手刹/刹停）。`radioSkip` / `radioDrop` 进遥测（盲测 Q10 用）。
- **收班传输页（`page='slice-letter'`）**：`shell.open('slice-letter')` + `freeze()`；页头 `值班日志 log-02 · 风墙 / The Wall`；正文 = m8 `SIX-102` 两行（林，中文 2 句 / English 2 句，按 75 s 的 `dur` 分配，可点击/E 提前）；版式借 `letters.js:36-53` 的 `.postcard`（SVG 480×136：天空色、太阳、山脊、小车、邮戳）——切片在 `sliceUi.js` 里内联同一套 SVG 结构（约 40 行）；把 `letters.js` 的 `letterCard(i)` 重构成 `letterCardFrom(data)` 是 1.0 的事。
- **K1 预演卡（`page='slice-letter'` 的第二屏，或报告前）**：3 张卡（m8 §6.1 文案与 `contracts.js:137-154` 的 `.contract-card` 样式），1/2/3 或点击；3 s 不选默认 1；**只记 `k1_preview` 遥测，不写 `rsb.story.v1` 或任何结局旗标**。
- **无 VO 方案**：`audio.radio('beep')` 作开场提示，信页打开时 `audio.cue('sync')`，无人声。**已知边界**：盲测 Q10 会问"出戏点"；m11 的 VO 方案负责 1.0 是否补（m8 §11.2 建议切片可先录 6 段作 A/B，见其 R‑10）。
- **末页**：`shell.report(html)`（`ui/shell.js:132-134`）；提供 `[R] 重开本夜`、`[Enter] 返回标题`。

---

### 3.7 结算、评分、评级与遥测 schema

#### 3.7.1 评分（0–100；在 `letter` 打开瞬间取快照；K1 预演不计分）

```
pulseAvg = (∫ pulse dt) / T_play        // 从 T_DRIVE 到 letter 打开；frozen 段不计
R   = rescue==='home' ? 1 : 0
C   = delivery.success ? integrity/100 : 0
D   = 1 - clamp(max(hab.film, sci.film), 0, 1)   // 尘埃账单
T   = trust / 100                                 // trust 40..70 in this slice

score = round(100 * (0.30*(pulseAvg/100) + 0.20*R + 0.15*C + 0.15*D + 0.20*T))
grade = score>=92 ? 'S' : score>=78 ? 'A' : score>=62 ? 'B' : 'C'
```

**校准**（`verify_slice.py` 输出，设计节奏 `pulseAvg = 71.0`）：

| 场景 | R | C | D | trust | score | 评级 |
| --- | --- | --- | --- | --- | --- | --- |
| 设计节奏（都做成） | 1 | 1.0 | 1.0 | 70 | 85.3 | A |
| 救援失败，其余做成 | 0 | 1.0 | 1.0 | 60 | 63.3 | B |
| 冰芯失败，其余做成 | 1 | 0.0 | 1.0 | 62 | 68.7 | B |
| 双失败且不吹扫 | 0 | 0.0 | 0.2 | 36 | 31.5 | C |

#### 3.7.2 报告页指标（8 项 + 值班记录）

`评级 / 综合分`；`用时`；`脉搏均值`；`最低脉搏`；`冰芯完整度`；`信任 70 / 100`（进度条 + 数字）；`K–01 返航 / 失联`；`阵列积尘终值%`；下方按时间倒序列 `广播/并网/送达/风暴/救援/吹扫/SIX-102/K1 预演` 的 `mm:ss` 值班记录（取自遥测 `events`，最多 8 行）。

#### 3.7.3 存档 schema（`rsb.slice.night01.v1`，走 `expedition.js:15-21` 的 `read/write`）

```json
{
  "v": 1,
  "runs": 3,
  "lastLoadout": "motor",
  "best": {
    "score": 85.3, "grade": "A", "time": 812.4,
    "pulseAvg": 71.0, "pulseMin": 42.5, "integrity": 100,
    "rescue": "home", "filmEnd": 0.0, "trust": 70,
    "loadout": "motor", "k1": "heat", "at": "2026-12-24T12:00:00.000Z"
  }
}
```
（只存 best 与 runs；损坏 JSON 由 `read()` 的 try/catch 兜底成 `null` → 新档。`k1` 是预演选择，仅作兴趣统计，不参与结局。）

#### 3.7.4 遥测 schema（`rsb.slice.night01.log`，同时由 `__RSB.slice()` 暴露给 CDP）

```json
{
  "v": 1, "seed": 1,
  "loadout": "motor",
  "events": [
    {"t": 60.0, "k": "beat", "id": "B1_sortie"},
    {"t": 119.8, "k": "link", "rig": "science", "quick": false, "hold": 3.4},
    {"t": 170.2, "k": "link", "rig": "habitat", "quick": true, "hold": 3.4},
    {"t": 375.0, "k": "storm_arm", "lead": 90, "heading": -0.7854},
    {"t": 465.1, "k": "storm_phase", "phase": "front"},
    {"t": 545.0, "k": "rescue", "status": "home", "health": 100},
    {"t": 754.0, "k": "k1_preview", "pick": "heat"},
    {"t": 812.4, "k": "report", "score": 85.3, "grade": "A"}
  ],
  "pulseSamples": [[60, 34.0, 42.0, 86.0, 62.0, 52.0, "STRAINED"], [65, "..."]],
  "counters": {"pings": 2, "quickHits": 1, "collisions": 0, "lanceSeconds": 5.6, "radioSkip": 0, "radioDrop": 0},
  "stuck": [[412.0, 466.5]],
  "fps": {"median": 61.2, "p95ms": 18.4}
}
```
`pulseSamples` 每 5 s 一条（t, P, W, O, H, pulse, state）；`events` 上限 400 条（环形丢弃最旧）；`stuck` 定义：连续 ≥45 s `speed<0.5` 且 `beat` 未变、无按键输入（诊断用，不是惩罚）。

#### 3.7.5 `__RSB` 扩展（仅 dev build，`main.js:2891` 同一处）

```js
slice: () => slice ? { ...slice.state(), pulse: pulse.snapshot(), log: slice.log } : null,
startSlice: () => start('slice'),          // CDP 用
sliceJump: (beatId) => slice?.debugJump(beatId),  // 仅 QA：把导演跳到某 beat 并保留状态
```
`tools/sol/slice.mjs` 的固定步进沿用 `__RSB.frame(1/30)`（`main.js:3318`）与 `__RSB.sol()`（`2892`）。

---

## 4. UI 规格与 ASCII 线框

> 先读 m10 的 4 条实测（已核对源码）：(a) `afterglow.css:56` 已经把 `#mission-panel/#info-card/#objective-arrow/#grid-row/#race-hud` 等用 `display:none!important` 隐藏——1.4 发行版的导航是 3D guidance 环/箭头 + `#beacon`，**不是** `#objective-arrow`；(b) `#brief` 在**左上**（`afterglow.css:57`），不是顶部中央；(c) 主菜单 11 个按钮在 1280×800 与 1920×1080 都只剩 ~0.8 个按钮的余量 → **切片不能加第 12 个主菜单按钮**；(d) `src/ui/radar.js` 与 `src/ui/tutorial.js` 是死代码（全仓无 import），不复活。

### 4.1 新增 DOM / CSS 清单（id 级）

| 位置 | id / class | 作用 | 备注 |
| --- | --- | --- | --- |
| `page='races'`（`ui/shell.js:116-123`，挂在 `lost`/`shift` 同类 `course shift-entry` 卡旁） | `[data-slice="night01"]` | 入口卡「SOL 388 · 风墙 · 15 分钟试玩」 | **不加主菜单按钮**（m10 容量实测）；主菜单 → 驾驶挑战 → 首张卡；另支持 `?slice=night01` 直达（QA/盲测） |
| `#brief` 内追加（`index.html:31` 之后，同一面板） | `#pulse-hud` | 5 条读数 + 信任 + 状态徽章 | 与 `#brief` 共用容器，HUD 面板面积 ≤ 5%（m10 线）；`body.slice-night #power-hud{display:none}` 避免两条电条打架 |
| 同上 | `#pulse-state` `#pulse-pwr` `#pulse-wat` `#pulse-oxy` `#pulse-heat` `#pulse-trust` + `*-val` | 5 条读数 + 状态 + 信任 | 每 0.25 s 由 `sliceUi.paintPulse()` 比对文本后写 DOM |
| `index.html` `#hud` 内（`index.html:30-69`） | `#radio-line` > `#radio-speaker` + `#radio-text` | 电台字幕（m8 6 段 + N 短提示） | 底部居中，`#context/#controls` 上方 ~3.2em；`pointer-events:none` |
| `#sheet-content`（`index.html:27`） | 页 `slice-loadout`、`slice-letter` | 整备页 / 收班传输（SIX-102）+ K1 预演卡 | 由 `shell.js` 新分支渲染；`role=dialog` 沿用 |
| `src/slice/slice.css`（新） | `.slice-*` | 仅切片样式 | `index.html` `<link>` 或 `startSlice()` 动态 `import('./slice/slice.css')` |

**复用而不新加的 DOM**：`#brief`（`index.html:31`）、`#tb-weather`（`64`）、`#film-row`（`57-62`）、`#nav-chip`（`69`）、`#beacon`、`#toast`、`#countdown`、`#sync`（精准并网条）、`#controls`、`#context`。`#mission-panel` / `#objective-arrow` / `#grid-row` 在 1.4 afterglow 主题里**已经隐藏**（`afterglow.css:56`），切片无需再处理。总新增节点 **< 40**。

### 4.2 线框 1 · 值班整备（`page='slice-loadout'`，0:00–1:00）

```
┌──────────────────────── 值班整备 · SOL 388 / 21:43 ────────────────────────┐
│  夜班只有你一辆车。选一件今晚要带的东西。                                   │
│  背景音（PA-102 回声）：「全体注意：今日沙暴等级上调为红色……」              │
│                                                                            │
│   ┌──────────────────────────┐   ┌──────────────────────────┐              │
│   │ [1] 涡轮增压             │   │ [2] 惯性导航             │              │
│   │  MOTOR POOL · TURBINE    │   │  COMMS ARRAY · INERTIAL  │              │
│   │  冲刺持续 +50%           │   │  沙暴失锁速度 ×0.45      │              │
│   │  ▓▓▓▓▓▓▓▓▓░░  加速      │   │  地标识别距离 +25%       │              │
│   │  改 stats.boost 消耗      │   │  改 NAV.DECAY / LAND_R   │              │
│   └──────────────────────────┘   └──────────────────────────┘              │
│  ▸ 提示：试玩仅开放 2 件装备，只改数值不改车。45 秒后自动选 [1]。  [Enter] 出发 │
└────────────────────────────────────────────────────────────────────────────┘
```
交互：`1`/`2`/点击卡片 = 选中并立即出发；焦点默认在卡 1；`aria-label` 含全部效果文本；**唯一模态界面**；期间 `freeze()` 世界静止（`main.js:599-605`），载入即显示 PA-102（m8，18 s）字幕。

### 4.3 线框 2 · 驾驶 HUD（常态；左上面板 = `#brief` + `#pulse-hud` 一体）

```
┌ #brief + #pulse-hud · 左上（afterglow.css:57 的 --edge）───────────────┐   ┌ #tb-weather（#topbar）────────────┐
│ SOL 388 · ACT I · D2 · 21:43                          ● 维持 72        │   │ 风暴前沿 1:12 · 生活舱 1:22       │
│ 02 城市脉搏                             [任务] 并网生活舱与科研区 1 / 2 │   └────────────────────────────────────┘
│ 驶上生活舱光台，停稳 3.4 秒；指针进亮区按 E 瞬间并网                    │   ┌ #nav-chip（沿用）──────────────────┐
│ ▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  50%                │   │ 信标不稳 74% · 地标 2             │
│ ───────────────────────────────────────────────────────────────────── │   └────────────────────────────────────┘
│ 电  ▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░  61% ▲                              │
│ 水  ▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░  34% ▼                              │
│ 氧  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░  96% ·                              │
│ 热  ▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░  68% ▲                              │
│ 信任 ▓▓▓▓▓▓▓░░░░░ 52 / 100   ·   24 人 · 生活舱 A–D                   │
└────────────────────────────────────────────────────────────────────────┘
                    ┌ #radio-line · 底部居中（新）──────────────────────────┐
                    │ 夜班调度 · 小满 「并上了。左上角——生活舱的脉搏。」     │
                    └────────────────────────────────────────────────────────┘
```
状态徽章：`▲危殆`（红，`#ff5a4a`，2 Hz 脉冲）/ `◆告急`（琥珀 `#ffb140`）/ `●维持`（青 `#5fd4e8`）/ `✦安稳`（薄荷 `#71e6c8`）。单条读数颜色按 m10 `hmi.js` 的 ok/warn/crit（0.60/0.35/0.15，CVD 三色 `#56b4e9 / #f0e442 / #d55e00`）；条形 12 格 + 数字 + 箭头，**不依赖颜色**。

### 4.4 线框 3 · 风暴 / 救援时刻（B7–B8）

```
#brief:               05 风暴呼救 · 护送            [2/2] 带 K–01 回生活舱
                      穿过广场中继点 · 别丢下它
                      ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░  64%
#pulse-hud:           电 88% ▼   水 60% ·   氧 99% ·   热 94% ▲   ● 维持 84   信任 60 / 100
#tb-weather:          ◈ 沙暴过境 · 生活舱阵列积尘 63%
#nav-chip:            ⚠ 信标失锁 12% · 地标 1
#context:             刹停修复 62%        （修复阶段；#controls 隐藏，#context 显示）
#radio-line:          救援调度 · 隼 「K–01 失联了。风把它的信号吹成了雪花。」
```
关键可读性：失锁时 **3D guidance 层与 `#beacon` 由现有逻辑隐藏**（`guidance.js:164-165`；`#objective-arrow` 本就被 `afterglow.css:56` 隐藏），玩家视线里只剩：亮着的反应桩光柱、街灯、K–01 的青色跟随光点、`#nav-chip` 的「地标 n」与 `#beacon` 的上一帧方向记忆。这是**有意为之**的玩法，不是 UI 缺失。

### 4.5 线框 4 · 夜班报告（`shell.report`，12:30–13:40）

```
┌──────────────── 夜班报告 · SOL 388 风墙 ─────────────┐
│   评级   A              综合  85 / 100               │
│   用时 13:30            脉搏均值 71   最低 43        │
│   冰芯完整度 100%        信任 70 / 100                │
│   K–01 返航             阵列积尘 0%（已吹扫）         │
│   K1 预演：生活舱供暖（不计入结局）                    │
│   ── 值班记录 ───────────────────────────────────    │
│   21:43 出车   21:45 科研区并网   21:46 生活舱并网    │
│   21:49 冰芯送达 21:49 风暴前沿启动 21:52 K–01 返航    │
│   21:53 光台吹净 21:54 SIX-102 · 多出来的短音          │
│   [R] 重开本夜        [Enter] 返回标题                │
└──────────────────────────────────────────────────────┘
```
表格样式复用 `shell.js:13` 的 `row()`；`#sheet-content` 的既有 `<h2>`/`<footer>` 结构不动（`shell.js:144`）。报告前先出 **K1 预演卡**（3 选 1，只记录）。

### 4.6 可读性 / 色弱 / 键位 / 语言

- **色弱**：状态 = 颜色 + 符号 + 中文词 + 条长；5 条读数固定顺序（电/水/氧/热/信任）；趋势用 ▲▼·；告警色用 m10 的 CVD 三色并始终带文字/符号（默认 ok/warn 在 protan 下 ΔE=3.0 不可单靠颜色）。
- **字号**：Pulse 数值 ≥ 14 px，标签 ≥ 12 px（m10 的 12 px 地板）；`#pulse-hud` 作为 `#brief` 附加块，1280×800 下面板总面积 ≤ 5%（m10 的 panelPct 线；`#brief` 3.05% + 附加 ≈ 1.4%）；`body.slice-night #power-hud` 隐藏。
- **Steam Deck 800p**：`#pulse-hud` 尺寸 `clamp(208px, 22vw, 248px)`；字号 `clamp(11px, 1.3vw, 14px)`；不新增 hover-only 交互。
- **键位**：W/A/S/D/方向键、空格、Shift、E、F、M、P、Esc 沿用；切片内**驾驶中禁用** T（切天气）、N（跳夜）、R（开计时赛/挑战菜单）、V（无人机）——避免破坏排程（报告页的 [R] 重开由 shell 处理）；键位处理在 `main.js:2817-2866`。M 地图在切片里**只看不跳**（`targetPad/targetSite` 加 `if (slice) return;`，`main.js:810-830`）。
- **双语**：新文案走 `tr(zh, en)`（`expedition.js:4`）；m8 脚本自带 zh/en；`N01–N08` 成对；不往 `i18n.js` 的 EN 表里加散条（m8 R‑07）。抽查 `#radio-line`、`#pulse-hud`、报告页无中文残留。

---

## 5. 与仓库 1.4.0 的映射（只读核对，含行号）

### 5.1 逐 Beat 复用矩阵

| Beat | 直接复用（文件:行） | 新写 | 改动 |
| --- | --- | --- | --- |
| B0 整备 | `expedition.js:39`（`perks.motor`）；`main.js:599-605`（`freeze`）`606-608`（`resume`）；`ui/shell.js:59-64,144`（sheet）；m8 `PA-102` | `slice/firstNightData.js` `LOADOUTS`/`CANON_SCRIPTS`；`sliceUi.loadoutHTML/bind` | `shell.js` 加页；`main.js:1452/1462` 惯性导航修正 |
| B1 出车 | `config.js:73` START；`props.js:2233` 光台；`main.js:515-522` `moveTo`；`environment.js:29,38` `dayT/dayHold`；`input.js:32-63` | 无 | `startSlice()` 设 `dayT=0.905, dayHold=true`、`holdSky()` |
| B2 并网 | `main.js:995-1135` `updateGrid`；`834-853` `tune`；`112` `LINK_RADIUS/TIME/MIN/DRAIN`；`props.js:3032` `gridRigs`；`expedition.js:5-13` `upgrades` | `slice/pulse.js` 读 `online` | `main.js:1136` `onGridComplete` 加 `!slice` 守卫；`objectiveTarget` 加 slice 分支 |
| B3/B4 冰芯 | `deliveries.js:30-47`（公式/常数）`48-63`（文案风格）；`dispatch.js:6`；`deliveries.js:8,14` | `slice/delivery.js`（战役态，~120 行） | 不改 `deliveries.js`（1.0 再合并） |
| B5 预警 | `storm.js:95-104` `arm`；`23-28` 常数；`main.js:1192-1215` `weatherLabel` 结构；m8 `WX-102`/`INT-102c` | `storm.js` +12 行（heading/impactIn，**默认 null 时与 m6 StormSystem slice 逐位等价**）；`slice.weatherLabel()` | `main.js:2670` 三元式 |
| B6/B7 搜寻修复 | `frontier.js:38,43-48,62,65-67`；`world/patrol.js:8-35`（脉冲 shader）、`84-136`（跟随逻辑）；`world/assets.js` `loadModel/cloneModel`；m8 `INT-102a` | `slice/rescue.js`、`slice/drone.js` | `patrol.js:8` 导出 `makePulse` |
| B8 护送 | `frontier.js:71-79`；`main.js:1434-1478` `NAV/updateNav`；`ui.js:167-202` `setNav`；`guidance.js:162-165`（失锁隐藏 3D 层与 beacon） | 无（切片新目标点） | `updateNav` 两行 loadout 修正 |
| B9 尘埃 | `main.js:1355-1423` `updateStormPlay`（film 累积 + F 吹扫 + fx 粒子）；`1160-1180` `FILM`；`ui.js:136-145` `setFilm`；`ui.js:130-135` 注释 | Pulse 读 `film` | 无 |
| B10 吹扫 | 同 B9 | 无 | 无 |
| B11/B12 收班 | `ui/letters.js:36-53`（明信片 SVG 版式）；`ui/shell.js:59-64,144`；`main.js:599-605`；m8 `SIX-102`、`log-02`、`K1` | `sliceUi.letterHTML/letterBind/k1HTML` | `shell.js` 加页 |
| B13/B14 结算 | `ui/shell.js:132-134` `report()`；`row()` `shell.js:13`；`expedition.js:15-21` `read/write`；m8 `K1` 卡样式 `contracts.js:137-154` | `firstNight.score()/reportHTML()`；`sliceUi.k1HTML` | 无 |
| 电台字幕 | `audio.js:481-486` `radio()`；`audio.js:9-20` `CHIMES`；m8 `slice.scripts` | `sliceUi` 队列 + `#radio-line` | `index.html` 加 DOM |

### 5.2 关键现有行号索引（核对用）

| 事实 | 文件:行 |
| --- | --- |
| ZONES 关键坐标（含 habitat/science/motor/night） | `src/config.js:54-71`（hub 56、launch 58、habitat 59、industry 60、comms 61、science 62、motor 64、watch 66、night 67） |
| 3×3 路网 / 60 m 块 | `src/world/plan.js:13-39`（`STREETS` 32-37） |
| 四座外环站（切片不用） | `src/world/frontierPlan.js:4-9`，PODS `10`，LANDMARKS `13-17` |
| 并网常量 | `src/main.js:112`（`LINK_RADIUS 11, LINK_TIME 3.4, LINK_DRAIN 0.012, LINK_MIN 0.08`） |
| 并网主循环 | `src/main.js:995-1135`；快捷 `tune()` `834-853` |
| 6 区光台/光柱/积尘着色 | `src/main.js:1095-1134`；`gridRigs` 生成 `src/world/props.js:3032`，选址 `2916-3031` |
| 积尘账本常量 | `src/main.js:1160-1180`（`DEPOSIT 0.016, LANCE_R 9, LANCE_TAP 0.30, LANCE_DRAIN 0.011, YIELD 0.85, WARN 0.35`） |
| 积尘累积 + F 吹扫 | `src/main.js:1372-1376`（film），`1394-1421`（lance 粒子） |
| 风暴相位机 | `src/world/storm.js:23-37`（`HOLD`, `LEAD_SPEED 21`, `TAIL_SPEED 27`, `SPAWN 320`, `SLAB_TAIL 260`, `BAND 46`, `FACE_AT_LAUNCH 150`, `WATCH_CREEP 2.95`）；`226-321` `advance`；`185-199` `outlook`；`350-362` `eta` |
| 风暴墙 | `src/world/storm.js:390-576`（`WALL_SPAN 760, WALL_TALL 88, WALL_DECK 0.30`） |
| 预报文案 | `src/main.js:1192-1215`；顶部写入 `2670` |
| 风暴在任务链里的用法 | `src/main.js:976-992`（`stormBeat`/`advanceMission` 里 `arm(48)`） |
| 导航失锁 | `src/main.js:1434-1478`（`LOSS .30, DECAY .62, HOLD 1.8, REACQ .34, LAND_MIN .30, LAND_R 58, BLIND .34`） |
| 货运公式 | `src/deliveries.js:5-15`（三条委托+坐标）、`30-47`（`packageStep`，hold 1.4 @`40`，半径 `37`，撞击 `33-35`，评分 `44`） |
| 夜班调度 | `src/dispatch.js:5-10`（`depots` A–D）、`14`（`duration 120, dockRadius 6, unload .85`）、`44-66` `advanceShift` |
| 契约板 | `src/contracts.js:8,26-63,107-128`（切片不用） |
| 救援常数/函数 | `src/frontier.js:38-48,49-83`；`90-108` `patrolText` |
| 无人机模型与脉冲 | `src/world/patrol.js:8-35`（`makePulse`）、`43-60`、`84-136` |
| 来信 | `src/ui/letters.js:7-20`（6 封坐标）、`36-53`（`letterCard`）、`70-99`（拾取触发 5.5 m / 停稳 1.6 m/s） |
| 战役信件的门槛 | `src/main.js:2405`（`mail.update(!raceReturn && campaignActive && launch.phase==='done' ...)`） |
| 主菜单 / 暂停面板 | `src/ui/shell.js:21-45`（refresh）、`59-64`（open）、`65-143`（render）、`176-185`（绑定）、`116-123`（`races` 页的 `shift-entry` 卡，可挂切片入口）；`index.html:19-25` |
| Afterglow HUD 隐藏清单 | `src/afterglow.css:56`（mission-panel/info-card/objective-arrow/grid-row/race-hud/tb-quality 等 display:none!important）、`57`（`#brief` 左上）、`79`（`#film-row` 右下） |
| m8 叙事 canon | `props.js:2475`（Sol 388 全球性沙尘暴）、`letters.js:52`（SOL 40${i+1}）；m8 `report.md §11` / `narrative-data.json.slice.scripts` |
| m10 HUD 实测 | 主菜单 11 按钮 = 0.8 按钮余量；`#brief` 1280×800 占 3.05%；HUD 面板 5% 线；12 px 字号地板；CVD 三色 | m10 `ui-numeric.txt`、`report.md` |
| m6 风暴接口 | `StormSystem`（5 Hz）×`StormCell`[≤3]，`StormField` 作局地执行器；slice 逐位等价；radar.js 勿复活 | m6 `REPORT.md` |
| HUD 文案字段 | `src/main.js:854-952`（`displayFlight`）；`index.html:31`（`#brief`） |
| 存档读写 | `src/expedition.js:15-21`（`read/write`）；`main.js:524-535` `storeRun`（`campaignActive` 守卫）、`536-570` `restoreRun` |
| 昼夜 | `src/world/environment.js:28-29`（`dayT 0.313, dayLength 300`）、`38` `dayHold`、`99` 更新、`206-213` 时钟 |
| 物理 | `src/vehicle/physics.js:6-8`（`MAX_SPEED 32, RIDE .46, BODY_R 1.6`）、`40-65`（RoverPhysics）、`120Hz` 固定步 |
| 音频提示 | `src/audio/audio.js:4-7`（`good/bad/pep/warp`）、`9-20`（`CHIMES`）、`481-486` `radio()`、`503` `cue()` |
| dev 测试钩子 | `src/main.js:2891-3320`（`__RSB`；`sol()` 2892、`state` 2917、`storm` 2936、`armStorm` 2940、`film` 2952、`grid` 2959、`nav` 2978、`lance` 2992、`phys` 3058、`frame` 3318） |
| 自动帧率降档 | `src/main.js:2729-2745` |
| 固定步进测试范式 | `tools/sol/drive.mjs:1-70`（`__RSB.frame(1/30)` + 自动踏板） |

### 5.3 需要改动的最小补丁清单（总计 ~160 行）

| 编号 | 文件 | 改动 | 行数量级 | 风险 |
| --- | --- | --- | --- | --- |
| P1 | `src/world/storm.js` | `arm(lead, heading=null)` 存 `pendingHeading`；`_startEvent()` 用它；新增 `impactIn(x,z)` | +12 | 低：`heading=null` 时行为与 1.4 完全一致 |
| P2 | `src/main.js` | `import` 切片模块；`let slice=null`；`startSlice()`（设世界初值、`startGame` 加 `'slice'` 分支 `main.js:2777-2805`）；`start('slice')` 入口 | +50 | 中：需检查战役所有入口（见 P4 守卫） |
| P3 | `src/main.js` | `update()` 在 `2107`（`updateStormPlay/updateNav` 之后）调用 `slice.step(dt,{st,inp,tap,audio})`；`locked`（`2104`）并上 `slice?.blocking`（letter 页用 `freeze()` 更简单） | +3 | 低 |
| P4 | `src/main.js` | 守卫与覆盖：`objectiveTarget()` `504` 首行 `if(slice)return slice.target()`；`radiusFor()` `485` 首行；`displayFlight()` `854` 在 `hide` 之后插 slice 分支；`updateGrid()` 的 `onGridComplete()` `1136` 加 `!slice`；`fieldService` `2411` 条件加 `!slice`；`updateNav()` `1452` reach ×loadout、`1462` decay ×loadout；`UI.setTop` `2670` weatherLabel 三元；键位 `2817-2866` 禁 T/N/R/V；`targetPad/targetSite` `810-830` 切片只读地图；`__RSB.slice` | +25 | 中 |
| P5 | `src/ui/shell.js` | `page==='races'` 加切片入口卡（`data-slice="night01"`，**不加主菜单按钮**，见 m10 容量实测）；`installShell` 增 `isSlice/slicePages/isPulse` 选项；`page==='pause'` 的 slice 精简分支（只留 继续/重开本夜/返回标题）；`page==='slice-loadout'`、`'slice-letter'`（SIX-102 + K1 预演）渲染与绑定 | +35 | 中 |
| P6 | `index.html` | `#brief` 内加 `#pulse-hud`（5 条 + 信任 + 状态）；`#hud` 加 `#radio-line`；`<link>` slice.css（**无主菜单按钮**） | +22 | 低 |
| P7 | `src/slice/*.js`（8 个新文件） | `firstNightData.js`、`firstNight.js`、`pulse.js`、`delivery.js`、`rescue.js`、`drone.js`、`sliceUi.js`、`slice.css` | ~940 | 中 |
| P8 | `src/world/patrol.js` | `function makePulse()` → `export function makePulse()`（`patrol.js:8`） | 1 词 | 低 |
| P9 | `src/slice/firstNight.js` 内 | 用 `read/write`（`expedition.js:15-21`）读写 `rsb.slice.night01.v1/.log` | 含在 P7 | 低 |
| P10 | `tools/sol/slice.mjs`（新） | 固定步进自动通关 + 断言 + 截图（参照 `tools/sol/drive.mjs`） | ~260 | 低 |

**明确不改**：`src/deliveries.js`、`src/contracts.js`、`src/dispatch.js`、`src/frontier.js`、`src/ui/letters.js`、`src/ui/chart.js`、`src/vehicle/*`、`src/world/{props,terrain,plan,frontierPlan,environment,sky,outposts}.js`、`tools/*` 现有文件、`docs/*`。切片全部读它们。

### 5.4 核对中发现的 11 个现有事实/坑（主程必读）

1. **`src/ui/radar.js` 与 `src/ui/tutorial.js` 是死代码**：全仓库 `grep` 无任何 import（`radar.js:14 createRadar`、`tutorial.js:5 TutorialSystem`）。切片不依赖它们；radar 画"风暴前沿线"是好点子但**不进 2 周范围**（放到 1.0，S）。
2. **`weatherLabel` 的 calm 倒计时数的是 watch 启动，不是前沿/抵达**（`storm.js:185-199` 的 `outlook.in` 与 `main.js:1192-1215`）：arm(90) 后 HUD 会读 0:48，与电台"90 秒"打架。切片必须用 §3.3.4 的专用文案。
3. **`arm()` 不接风向**（`storm.js:95-104, 219-224`）：不补 `pendingHeading`，切片每次风向随机，盲测不可复现。
4. **`race` 模式冻结风暴/导航/战役时钟**（`main.js:2106-2109`）：所以切片不能借用 `beginTrial()` 跑送货；必须写战役态 `delivery.js`。1.0 值得把"软任务"统一进 `deliveries.js`。
5. **`perks.comms` 是 `nav.lock=1` 全免疫**（`main.js:1469`）：切片不能直接 `perks.add('comms')`，否则沙暴失锁教学消失；用 §3.5 的乘数版。
6. **`onGridComplete()` 在 6/6 上线时触发并 `advanceMission()`**（`main.js:1136-1141`）：切片起点让 4 台在线（hub/motor/comms/industry）+ 并网 2 台 = 6/6，会误触战役提示！必须加 `!slice` 守卫。**如果不加守卫，玩家在切片的第一次并网完成时会看到战役的"全区复电"toast，甚至把 `activeMission` 推进到 leak。**
7. **`gridRigs` 坐标是运行时选址**（`props.js:2916-3032`）：任何按 `(x,z)` 写死反应桩位置的做法都会在别的地图上错位。切片只按 `key` 找。
8. **`storeRun()` 用 `campaignActive` 守卫**（`main.js:524`）：切片设 `campaignActive=false` 即可不污染 `rsb.sol.v2`；但 `returnHome()` 会 `storeRun(); campaignActive=false; location.reload()`（`main.js:606-608`），切片返回标题走同一路径即可干净重载。
9. **Afterglow CSS 已经藏掉了 `#objective-arrow`、`#mission-panel`、`#grid-row`、`#info-card`**（`afterglow.css:56`）；`#brief` 是左上（`afterglow.css:57`）。导航反馈是 3D guidance 层 + `#beacon`（`guidance.js:162-165` 在 `blind` 时一起隐藏）。切片 UI 不要按旧版 `styles.css` 的布局（"顶部中央 brief / 顶部箭头"）去画。
10. **主菜单 11 个按钮已占满 1280×800 与 1920×1080**（m10 实测只剩 0.8 个按钮）：切片入口放 `page='races'` 的 `shift-entry` 卡（`ui/shell.js:67-68,116-123` 已有同类），另留 `?slice=night01` 直达；**不要加第 12 个主菜单按钮**。
11. **`src/ui/radar.js` 168 行是死代码，且 m6 明确"勿复活"**：风暴前沿线如果需要，在 1.0 用 `chart.js` 画；切片不做。**`src/ui/tutorial.js` 353 行也是死代码**（有 `setTimeout` 自动推进，别误用）。

### 5.5 明确不做 / 不动的清单

- 战役 4 步（并网 6 区 → 3 阀门 → 4 晶体 → 观礼台发射）：切片不调用 `advanceMission()`、`activeMission = missions.length`。
- 发射 2:56 影片、`src/fx/launch.js`、`src/ui/telemetry.js`：不碰。
- 契约板/夜班调度/计时赛/车库涂装/无人机/拍照/外环 4 站 8 项/6 封信：不出现；按键禁用。
- 9 个晶体样本的覆沙账本（`updateSand`，`main.js:1308-1348`）：`updateStormPlay` 会顺带跑，切片不读不写，视觉上沙暴仍会改写样本点——可接受（世界在动）；若 QA 觉得干扰可加 `if(!slice)updateSand(dt)`（1 行，P2 可选）。
- 触屏、手柄：不新增；盲测只用键鼠。

---

## 6. 两周实施计划（可直接排期）

### 6.1 规模定义

- **S** = ≤ 0.5 人日（半天，单文件、无跨模块风险）
- **M** = 0.75–1.0 人日（一个模块 + 单测/手测）
- **L** = 1.5–2.0 人日（跨模块/有状态机/需要联调）
- **角色**：DEV = 主程（TypeScript/JS 全栈，熟悉 `main.js`）；UI = 技美/UI（会改 CSS + DOM，能做简单 canvas/SVG）；QA = 测试（会写 Playwright/CDP 脚本）。

### 6.2 任务 Backlog（S‑01 … S‑20，合计 15.5 人日）

| ID | 任务 | 产出 | 角色 | 规模 | 人日 | 依赖 | Definition of Done / 测试 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S‑01 | 数据表落盘 | `src/slice/firstNightData.js`：`SLICE/LOADOUTS/ICE_RUN/RESCUE/PULSE/NUDGES/K1_PREVIEW/BEATS/SCORE` + 引用 m8 `CANON_SCRIPTS`；`draft-firstNightData.js` 为蓝本 | DEV | S | 0.5 | m8 数据 | 所有字符串 `[zh,en]`；m8 6 段原文来自 `narrative-data.json.slice.scripts`（不复制错字）；`node --check`；无 logic 内联文本 |
| S‑02 | 风暴确定性补丁 | `storm.js` P1：`arm(lead, heading)` + `impactIn`；`tools/sol/slice-timing.mjs` 或并入 S‑15 | DEV | S | 0.25 | — | 固定 `heading=-π/4, lead=90` 时，断言 §3.3.3 表误差 ≤0.2 s；`heading=null` 时与原版逐帧一致（A/B 对拍 10 s） |
| S‑03 | SlicePulse 模型（5 量表） | `src/slice/pulse.js`：`createPulse()`，`step(dt, inputs)`，`snapshot()`（m10 契约），事件回调，信任 40–100 | DEV | M | 1.0 | S‑01 | 7 条单测：初值 34/42/86/62/40 /并网充电/离线掉电/积尘压上限/水泵/氧+热/状态滞回；黄金表 60–660 s 误差 ≤1.0；`snapshot()` 字段与 m10 一致 |
| S‑04 | 冰芯软任务 | `src/slice/delivery.js`：4 站 `step()`，hold/impact/limit/score | DEV | M | 1.0 | S‑01 | 单测：停车 1.4 s 才推进；`impact=5` 扣 12；超时失败；四站路径总长 334.6 m（表一致性断言） |
| S‑05 | K–01 无人机 | `src/slice/drone.js` + `patrol.js` 导出 `makePulse` | DEV | M | 1.0 | — | 出现在 (60,0)；ping 4 s 冷/脉冲 2.35 s；修复后跟随（与 rover 距离 ≤ 8 m，帧率不掉）；截图 F5/F6 |
| S‑06 | 救援状态机 | `src/slice/rescue.js`：`idle/search/repaired/escort2/home/lost` | DEV | M | 1.0 | S‑05 | 单测 6 条：ping 锁 34 m；8.5 m/1.2 s 修复；中继与终点；deadline→lost；`trust` 事件一次且仅一次 |
| S‑07 | 导演 FSM + 兜底 + 评分 + 遥测 | `src/slice/firstNight.js`（~260 行） | DEV | L | 1.5 | S‑03/04/06 | 完整跑通；兜底表 6 条路径全部有单测（`debugJump` 驱动）；`score()` 与 §3.7.1 黄金值一致；`log` ≤400 事件 |
| S‑08 | 切片 UI（5 量表并入 #brief/电台/SIX-102/K1/报告） | `src/slice/sliceUi.js` + `slice.css` + `index.html` P6 | UI | M | 1.0 | S‑01 | DOM id 与 §4.1 一致；`#pulse-hud` 并入 `#brief`，1280×800 面板 ≤5%；4 个线框不溢出；中英切换无残字；CVD 三色+符号可辨 |
| S‑09 | 电台队列 + SIX-102 翻页 + K1 预演卡 | `sliceUi.js` 电台部分 + `shell.js` 页 | UI | S | 0.5 | S‑08 | 队列 3 条、不重叠、2 s 后 E/点击可跳、不抢空格；m8 6 段按 dur；SIX-102 两行；K1 3 选 1 只记遥测；Esc 不丢进度 |
| S‑10 | 入口卡（races 页）+ 暂停 + 结算接入 | `shell.js` P5：`data-slice` 卡（**不加第 12 个主菜单按钮**）、slice 精简暂停、报告页 | UI | S | 0.5 | S‑08 | 驾驶挑战页首张卡进入；`?slice=night01` 直达；暂停仅 3 键；结算 `[R]/[Enter]` 可用；返回标题后无残留 `body` 类 |
| S‑11 | main.js 接线（核心） | P2/P3/P4：`startSlice()`、`update/displayFlight/objectiveTarget/radiusFor/updateNav/weatherLabel/__RSB.slice` | DEV | M | 1.0 | S‑02/07 | 从菜单进入→整备→驾驶→结算全程无异常；`updateFaults=0`；控制台无 error/warn |
| S‑12 | 防线守卫（不污染战役） | `onGridComplete`/`fieldService`/键位/地图只读/`campaignActive=false` | DEV | S | 0.5 | S‑11 | CDP：进切片前后 `rsb.sol.v2/rsb.contracts.v2/rsb.passport/rsb.frontier.v1` 字符串逐字节相等；切片中不出现「全区复电」toast（A2/A4） |
| S‑13 | 存档 best / 重开 | `rsb.slice.night01.v1` 读写、菜单显示最佳、`reset()` | DEV | S | 0.25 | S‑07 | 写读一致；损坏 JSON 回退；重开本夜后 5 类状态清空（A14） |
| S‑14 | 语言与文案校对 | 数据表 zh/en 校对 + 截图 | UI | S | 0.25 | S‑01 | 无「中英混排」漏字；`#radio-line` EN 行宽 ≤ 2 行 |
| S‑15 | CDP 固定步进自动通关 | `tools/sol/slice.mjs`（~260 行，照 `drive.mjs` 的踏板机器人） | QA | M | 1.5 | S‑11 | `node tools/sol/slice.mjs` exit 0；打印 beat 时间表；断言 A1–A17；8 张关键帧落盘；总时长 < 90 s 墙钟 |
| S‑16 | 盲测遥测导出与协议 | 遥测 tick、`__RSB.slice()`、盲测脚本/问卷/阈值表 | QA | S | 0.5 | S‑07/15 | JSON 可导出；每问阈值预注册；记录表可用 |
| S‑17 | 性能与画面预算验证 | 用 `tools/cdp-frame-cost.mjs` 同法测切片 1080p hi / 800p；帧截图 F1–F8 | QA | S | 0.25 | S‑11 | 中位 ≥55 fps（测试机）；p95 ≤25 ms；draw call 增量 ≤2；DOM 增量 <40；内存不高于战役基线 +5% |
| S‑18 | 调参与三档兜底 | 数值表微调（Pulse/风暴/评分）、快慢档 | DEV | M | 1.0 | S‑15 | 设计节奏黄金表回放；快档 4:30、慢档 22:00 都到结算（A15） |
| S‑19 | 内部试玩 3 轮 + 修复 | 3 名未参与开发的同事，每人 1 轮 | 全员 | M | 1.0 | S‑18 | 记录问题单；P0 清零 |
| S‑20 | 缓冲 / 盲测执行 | n=10 盲测、汇总、Go/No‑Go 报告 | QA+DEV | M | 1.0 | S‑19 | §7.4 全部阈值出数；报告落盘 `docs/slice-blindtest-report.md`（1.0 时） |
| | **合计** | | | | **15.5 人日** | | |

### 6.3 10 个工作日排程（双轨）

| 日 | 轨道 A · DEV（主程） | 轨道 B · UI/QA | 里程碑 / Gate |
| --- | --- | --- | --- |
| D1 | S‑01 数据表；S‑02 风暴补丁；S‑11 的 `startSlice()` 骨架 + 菜单入口 | 读代码；线框核对 §4；S‑08 建 DOM/CSS 空壳 | 黄昏：能在切片里开 10 秒 |
| D2 | S‑03 Pulse（含单测）；S‑04 冰芯 | S‑08 Pulse HUD 接线（先用假数据） | 黄金表首次对齐 |
| D3 | S‑05 K–01；S‑06 救援 | S‑09 电台队列 + SIX-102 页 | **G1 灰盒**：debug 跳转到并网/送货/救援任意段可跑 |
| D4 | S‑07 导演 FSM 主体（beats/兜底/遥测） | S‑10 菜单/暂停/报告页骨架 | 灰盒全流程（无美术）可通 |
| D5 | S‑11 接线 + S‑12 守卫；S‑13 存档 | S‑14 文案；报告页样式联调 | 第一次真人可玩（内部） |
| D6 | 联调 + 修 bug；S‑18 进行中 | S‑15 CDP 脚本头半；S‑17 性能初测 | **G2 功能冻结**：黄金路径无 error、A1–A17 过 |
| D7 | 修 CDP 反出的问题；快/慢档兜底 | S‑15 完成；S‑16 遥测 | CDP 全绿，出 beat 时间表 |
| D8 | S‑18 调参（Pulse/风暴/评分/字幕时长） | S‑17 完；8 张关键帧评审 | **G3 内容冻结**（只修 bug 不改数值） |
| D9 | S‑19 内部 3 轮 | 盲测准备（n=10 招募、设备、脚本） | 内部轮问题清单 |
| D10 | 修 P0；陪测 | S‑20 盲测执行（上/下午两批） | **Gate G4（Go/No‑Go）**：按 §7.5 判定 |

### 6.4 砍单顺序（若某天掉 1 人日，从下往上砍）

**P2（先砍，不影响核心验收）**
1. 科研区吹扫那一站（只留生活舱吹扫；D 用 `hab.film`）——省 0.5 d；A12 改断言单台。
2. 收班信页的明信片 SVG（只留 SIX-102 两行 + 署名）——省 0.25 d。
3. 报告页的「值班记录」时间线——省 0.25 d。
4. 惯性导航的地标距离加成（只留 decay ×0.45）——省 0.1 d。

**P1（再砍，伤一根支柱但不伤流程）**
5. Rig Lab 整备页 → 默认给 `motor`，保留一屏静态说明（Rig Lab 支柱降为 0）——省 0.75 d。
6. K1 预演卡 → 砍掉（只保留报告页）——省 0.25 d。
7. K–01 护送第二段（广场中继）→ 直接到生活舱——省 0.25 d。
8. 报告页评级 S/A/B/C → 只显示 5 个数字——省 0.25 d。

**P0（绝不砍）**
- 5 量表 Pulse（至少 P/W/O 与各自杠杆）；确定性风暴时间表；冰芯 4 站完整性；导航失锁 + K–01 修复/护送；盲测遥测与 A2 存档隔离。

### 6.5 切片 → 1.0 / GDD 章节的接口（给主协调者）

| 切片里的值 | 1.0/GDD 应参数化为 | 负责方向 |
| --- | --- | --- |
| 24 名居民 | 每街区人口（City Pulse 的人口项） | m2 / m5 |
| 5 量表 P/W/O/H + trust 40–100 | m2 的完整 City Pulse（长期演化/热传导/故障链）+ m10 `hmi.js` 渲染 | m2 / m10 |
| 3 态阈值（20/35/55/70） | 统一 City Pulse 阈值表 | m2 |
| `PULSE` 常量集中导出 | 挪到 `src/world/tuning.js`（本报告建议） | m2 / m13 |
| `arm(90, heading)` | `StormField.schedule(event)`（含变道/多实体/预报误差） | m6 |
| 2 张装备卡 | Rig Lab 9 槽 module 实例（`motor`/惯性导航只是其中两件） | m4 |
| m8 6 段 canon + 8 条 N 短提示 + SIX-102 + K1 预演 | 21 夜 × m8 的 77 集电台 + 21 篇日志 + 12 记忆 + 5 个 K 选择 | m8 / m11 |
| 4 站软送货 | 任务模板「动词×目标×修饰×故事标签」的一个实例 | m3 |
| `slice.delivery`（战役态软任务） | 统一进 `deliveries.js`，让 `race` 与战役共用一套 `step()` | m3 / m13 |
| 1 夜 15 min 单元 | 三幕 × 七天 = 21 个同类夜晚单元（内容体量乘数见 m5） | m5 |
| 10 个盲测问题与阈值（含 m8 的 6 问） | 每幕 Gate 的玩家测试模板 | m16 |

**单夜内容单元账本（给 m5 的乘法底稿）**：m8 的切片文本 ≈1,400 CJK（含 6 段台词 234 字、log-02、K1、收班卡、HUD 标签）；m1 新增 N01–N08 约 170 字。系统单元 = 2 并网 + 4 送货站 + 1 救援（3 阶段）+ 2 吹扫 + 2 张装备卡 + 1 个 K 预演。×21 夜的系统账见 m5（主线 525 min / 8.75 h、21 班 × 21 min）；**注意** m5 的"切片=Sol 1"是体量口径（15 min = R1+H5+P3+W2.5+C2.5+T1），本报告按 m8 落到 Sol 388，二者在"1 个 15 min 单元 = 1/21 主线"上一致，但切片夜号以 m8 为准。

---

## 7. 验收标准

### 7.1 功能验收清单（A1–A18；`tools/sol/slice.mjs` 逐条断言）

| ID | 验收项 | 通过标准 | 验证方式 |
| --- | --- | --- | --- |
| A1 | 冷启动入口 | 主菜单 →「驾驶挑战」→ 首张卡「SOL 388 · 风墙 · 15 分钟试玩」；或 `?slice=night01`；点击 ≤ 3 s 出整备页；主菜单按钮数仍为 11；控制台 0 error / 0 warning | CDP 点击 `[data-slice]` + `pageErrors()` |
| A2 | 战役存档隔离 | 进入→暂停→退出→重开，`rsb.sol.v2`/`rsb.contracts.v2`/`rsb.passport`/`rsb.frontier.v1`/`rsb.landmarks.v1` 逐字节不变 | CDP 前后 `localStorage.getItem` 比较 |
| A3 | 整备两卡 | 1/2/点击均可选；45 s 自动选 1；`motor`：冲刺持续实测 +40%~+55%；`inertial`：同一遭遇下首次失锁时间 ≥ `motor` 的 1.8× | CDP `__RSB.input()` 固定步进对照 |
| A4 | 双并网 | 科研/生活舱任意顺序可并；停稳 3.4 s 或 E 亮区；完成后 6/6 且**不出现**「全区复电」等战役文案；不调 `advanceMission` | CDP 文本断言 + `__RSB.state.gridOnline` |
| A5 | Pulse 公式（5 量表） | 初值 34/42/86/62/40；黄金表 60/150/210/270/390/540/600/660 s 的 P/W/O/H/pulse 偏差 ≤ 1.0；并网后 40 s 内 P ≥ 60；风暴后 `hab.film ≥ 0.5` 且 `P ≤ 60`；`snapshot()` 为 0..1 且含 delta10/causeKey | `__RSB.slice().pulse` 固定步进采样 |
| A6 | Pulse 状态机 | 四态阈值/滞回符合 §3.1.4（CRITICAL min<15‖pulse<35；THRIVING ≥70且min≥50；STEADY ≥55且min≥35）；每次切换只播 1 次事件；`#pulse-state` 文案/符号/色与 5 条读数一致；单条读数按 m10 0.60/0.35/0.15 上色 | CDP 读 DOM + 遥测 `pulse_state` 计数 |
| A7 | 冰芯派送 | 四站顺序固定；`dist<11 && speed<1.55` 累积 1.4 s；`impact=5` 扣 12；限时 210 s；成功 W+30/信任 +8；失败 W+10/信任 −4 且继续 | 单测 + CDP 场景（含故意撞一次） |
| A8 | 风暴时间表 | `arm(90,−π/4)` 后：watch +48.0±0.5 s；front +90.0±0.5；peak +112.9±0.6；clearing +138.9±0.6；aftermath +166.4±0.8；calm +221.4±1.0；生活舱起尘 +99.5±0.6；观星丘 +105.1±0.6 | CDP 固定步进，读 `__RSB.storm()` / `slice.log` |
| A9 | 风暴可读性 | `#tb-weather` 切片文案出现「风暴前沿 mm:ss · 生活舱 mm:ss」；front 后显示「沙暴前沿」；`o.on` 时「沙暴过境」；**不出现** calm 的 0:48 误导倒计时 | CDP 每相位读 `#tb-weather.textContent` |
| A10 | 导航失锁 | 满尘后 ≤ 3 s `nav.blind=true` 且 `#nav-chip` 可见；尘散 3–8 s 内重锁；`inertial` 首失锁时间 ≥ 1.8× `motor` | 同 A3/A8 |
| A11 | 救援 K–01 | E ping 4 s 冷/8 s 锁；8.5 m+1.2 s 修复；广场→生活舱两段 8.5 m；`deadline 625 s` 未完成→lost；home 信任 +10 / lost −4；home/lost 都进结算 | 单测 + CDP 两分支 |
| A12 | 尘埃账单与吹扫 | 风暴后 `hab.film ≥ 0.5, sci.film ≥ 0.5`；距 rig 9 m 内按住 F：2.8 s 内（`0.30/s`）film 降 ≥ 0.6；`#film-row` 显示；`P` 上限随之回升；结束时 `P ≥ 80` | CDP `__RSB.lance(true)` + `__RSB.film()` |
| A13 | 电台 / SIX-102 / K1 | m8 6 段按 dur 播放（18/20/20/15/75/20 s）；N 短提示 ≥3.5 s；队列不重叠；2 s 后可跳（E/点击，不抢空格）；EN 模式无中文残字；SIX-102 两行可前进/后退；K1 3 选 1 只写 `k1_preview` 遥测不写 `rsb.story.v1`；结束后报告可见 | CDP DOM 采样 + 截图 + localStorage 比较 |
| A14 | 结算与重开 | 评分公式输出与 §3.7.1 黄金值（85.3/63.3/68.7/31.5）一致；评级阈值正确；重开本夜 1 帧内清空 `pulse/film/storm/drone/radio` 并回到整备页 | 单测 + CDP 重开后再跑 A5 初值 |
| A15 | 兜底无软锁 | bot 快档（跳过所有可跳）≤ 5:30 到报告；慢档（每段拖到 deadline）≤ 22:00 到报告；6 条兜底路径都有遥测事件 | CDP 两条极端脚本 |
| A16 | 性能预算 | 1080p 高质量：中位 ≥ 55 fps；p95 帧时间 ≤ 25 ms；draw call 增量 ≤ 2；DOM 节点增量 < 40；无新增 shader 编译卡顿 > 200 ms | `tools/cdp-frame-cost.mjs` 同法；`renderer.info` |
| A17 | 输入与边界 | WASD/方向/空格/Shift/E/F/M/Esc 正常；驾驶中 T/N/R/V 无效；M 地图可看不可跳；暂停仅 3 项；主菜单按钮数仍 11；`#power-hud` 在切片中隐藏；返回标题后菜单正常 | CDP 键盘事件 + DOM 计数 |
| A18 | 画面关键帧 | F1–F8 八张 1920×1080 截图通过主美/主设评审（见 §7.3） | 人工评审记录 |

### 7.2 自动脚本 `tools/sol/slice.mjs` 断言清单

- 启动 dev server（同 `tools/sol/browser.mjs` 的 `testPage`），或 `npm run build` 后 preview；入口 `start('slice')`。
- **踏板机器人**照抄 `tools/sol/drive.mjs:9-59`：读 `__RSB.sol()`（`objectiveTarget()/radiusFor()/guidance.path()`），写 `pedal('KeyW'/'KeyA'/'KeyD'/'Space'/'KeyE'/'KeyF')`，每次 `__RSB.frame(1/30)`；切片下 `__RSB.sol().target` 自动跟随 `slice.target()`。
- 断言：A5 采样表；A8 相位时刻；A9 文案；A10 失锁；A11 两分支；A12 吹扫；A14 重开；A15 快/慢档；A2 存档。打印 0:00→报告的时间表与 `pulseAvg/pulseMin/score/grade`。墙钟 < 90 s。
- 截图：`F1` 整备页（PA-102）、`F2` 并网瞬间（5 条读数抬头）、`F3` 冰芯派送 + 地平线沙墙（watch 相位）、`F4` 沙墙 150 m 正脸（`pinStorm('front',150)` 可另拍，不占流程）、`F5` 沙暴中 K–01 脉冲（INT-102a）、`F6` 护送失锁（只靠光柱/街灯/K–01 灯）、`F7` 风暴后 `#film-row` + 吹扫粒子（INT-102c）、`F8` SIX-102 页 / K1 预演卡 / 报告页。

### 7.3 性能与画面预算

| 项 | 预算 | 依据 |
| --- | --- | --- |
| 帧率（1080p，hi 档，RTX 3060 Laptop 级） | 中位 ≥ 55 fps，p95 ≤ 25 ms | 1.4.0 在 RTX 5060 Laptop 上起点/沙暴/接近板 130/75/151 fps（`docs/Afterglow-release.md` 性能抽样），切片不新增后处理/粒子 → 余量充足；风暴雨幕时最重（75 fps 基线） |
| draw call 增量 | ≤ 2（K–01 1 + 脉冲 1） | 不新增任何场景 GLB；`sol_kite` 已随包 |
| DOM 增量 | < 40 节点 | §4.1 清单 |
| 内存 | ≤ 战役基线 + 5% | 新模块对象 < 100 KB；遥测环形 ≤ 400 事件 |
| 首屏 | 切片进入 ≤ 3 s（已加载世界后） | 不新增资源 |
| 新 shader | 0 | `slice.css` 无滤镜；`makePulse` 复用 `patrol.js:8-35` 的既有 shader |

### 7.4 盲测协议与 10 个问题（通过阈值；系统 6 + 叙事 4，含 m8 §11.3）

**协议**：n=10 首次接触本作（5 有驾驶游戏习惯 / 5 休闲；7 中文 / 3 英文；年龄 18–45；排除项目组成员；至少 3 人没玩过 1.4，对齐 m8 §11.3）。每人 30 分钟：2 min 知情+前测 → 5 min 主持人读稿（「按你平时买到的样子玩；我不能回答玩法问题；卡住超过 2 分钟我会记时间但先不提示」；入口：主菜单 → 驾驶挑战 → 首张卡，或 `?slice=night01`）→ 玩到报告页或 22 分钟 → 5 min 结构化访谈（下表 10 问）→ 记录。全程录屏 + 输入；遥测从 `__RSB.slice().log` 导出。**阈值在看任何数据前由本表锁定**。10 问中 Q1/Q4/Q7/Q8/Q9/Q10 直接采用 m8 §11.3 的 Q1/Q2/Q3/Q4/Q5/Q7/Q8（措辞按本表合并），Q2/Q3/Q5/Q6 为系统向。

| # | 问题（访谈原文） | 通过定义 | 阈值（n=10） |
| --- | --- | --- | --- |
| Q1 | 不看屏幕：06 号是谁、它在为谁做事？ | 提到「生活舱 / 24 名居民 / 城市」任一 | ≥ 80%（m8 Q1） |
| Q2 | 要让生活舱的脉搏稳下来，可以做哪几件事？ | ≥2 个正确杠杆：并网光台 / 送冰芯补水 / 吹扫积尘 | ≥ 70% |
| Q3 | 电力掉到 25 以下，水、氧气或热会怎样？ | 提到「洗涤塔停 / 氧气下降 / 水泵停 / 供暖掉」任一 | ≥ 50% |
| Q4 | 风墙来的时候，你在哪里看到提示？你知道要做什么吗？ | 提到「顶部预报倒计时 / 电台白或小满 / 地平线沙墙」+「并网 / 找 K–01」任一 | ≥ 80%（m8 Q2） |
| Q5 | 沙暴里方向指引消失后，你靠什么找路？ | 提到「亮着的反应桩光柱 / 街灯 / 地标 / 记住的路线 / K–01 的灯」任一 | ≥ 60% |
| Q6 | 你按住 F 扫掉积尘后，发生了什么？ | 提到「电力/出力回升 / 光台变亮 / 脉搏变好」任一 | ≥ 60% |
| Q7 | 林说的「多出来的短音」是谁的？/ 用 30 秒说这一夜最好的一幕 | 记得「林 / 短音」= 是 06 自己的；或 ≥1 个记忆点（沙墙 / 救 K–01 / SIX-102 / 扫尘 / 生活舱灯亮） | 短音 ≥ 60%（m8 Q3）或 记忆点 ≥ 70% |
| Q8 | K–01 的信号 / 收班传输让你想继续玩吗？下一班 Sol 389 想开吗（1–5）？ | 均值 ≥ 4.0 且 ≥60% 打 4–5；≥70% 想开下一班 | m8 Q4 ≥3.5 且 Q7 ≥70%（取更严者：均值 ≥4.0） |
| Q9 | K1 预演卡你犹豫了吗？你选了谁，为什么？ | 犹豫率 ≥ 50%；能说出选项与理由 | m8 Q5 |
| Q10 | 哪段字幕太长想跳过？现在觉得它像什么级别（独立/2A/3A）？哪里最出戏？ | 想跳过 ≤1 段且 ≤20% 玩家；提「空/假/像 demo/像学生作品」≤30%；每人 ≤3 条出戏点并归类 | m8 Q8 + 3A 感知 |

**行为遥测阈值（自动，不看问卷）**

| 指标 | 通过阈值 |
| --- | --- |
| 完成率 | ≥ 8/10 在 22 min 内到报告页（无主持人帮助） |
| 通关中位时长 | 12–18 min；P10 ≥ 7 min；P90 ≤ 20 min |
| 第一次移动 | 整备结束 → 车速 > 2 m/s ≤ 45 s（中位） |
| 首次并网 | 出车 → 第一台并网 ≤ 240 s（中位） |
| 精准并网尝试 | 中位 ≤ 3 次（失败不算错，别劝退） |
| 冰芯成功 | ≥ 70%；成功中位完整度 ≥ 85% |
| 救援成功 | ≥ 70%；`lost` 分支也不影响完成 |
| 失锁时长 | 风暴中 `nav.blind` 累计中位 ≤ 45 s；`inertial` 组比 `motor` 组低 ≥ 20%（组间各 5 人） |
| 卡住检测 | 每人 ≥45 s 的「低速且 beat 不变」事件中位 ≤ 1；无任何人 > 3 |
| 电台跳过 | `radioSkip` 中位 ≤ 2 次；单段跳过率 > 40% 的段落 ≤ 1 段（对齐 m8 Q8） |
| 综合分 | 中位 ≥ 65；至少 1 人 ≥ 78（A）；S 可达性在 bot 里验证（≥92） |
| 帧率 | 中位 ≥ 55 fps；p95 ≤ 25 ms |
| 致命路径 | 0 崩溃；0 次需要重开页面的软锁；控制台 error 0 |

### 7.5 判定：过 / 改 / 不过

- **过（Go）**：§7.4 问卷 (a)(b) + 行为表**全部**达标；A1–A18 全绿；无 P0 缺陷。
- **改（Iterate，一次）**：≤ 2 项未达 → 只改对应模块（例如失锁过狠→调 `NAV.DECAY`；时长偏短→加 K–01 第二台或 B4 加一站），48 小时内复测同一批中的 6 人。
- **不过（No‑Go，回炉）**：完成率 < 70% 或 中位时长 < 8 min（内容太薄）或 > 22 min（读不懂）或 Q8 均值 < 3.5 或 Q10 出戏 ≥ 40%。此时停下来，不要扩 21 夜；先回答"是 City Pulse 不成立，还是风暴/导航不成立"，用 §8.3 的回落方案。

---

## 8. 风险与反方

### 8.1 风险登记（R1–R13）

| ID | 风险 | 概率 | 影响 | 缓解 / 触发信号 | 负责人 |
| --- | --- | --- | --- | --- | --- |
| R1 | 战役/切片状态互相污染（存档、`advanceMission`、键位、地图跳转） | 中 | 高 | A2/A4/A17 三条 CDP 硬断言；`campaignActive=false`、`onGridComplete` 守卫、T/N/R/V 禁用；代码 review 清单 §5.4 | DEV |
| R2 | 沙暴失锁过狠：1 秒看不见箭头 → 迷路、烦躁 | 高 | 高 | 惯性导航 loadout（×0.45）；`inertial` vs `motor` 组间 A/B；盲测"卡住"指标；**回落**：`NAV.DECAY 0.62→0.42`、`BLIND 0.34→0.25`，并在失锁 6 s 后让 `#beacon` 以 40% 透明度闪一次（仅切片） | DEV/设计 |
| R3 | 夜晚 + 沙暴太黑/沙墙看不清，3A 感变"糊" | 中 | 中 | 关键帧 F3–F6 评审；现有 `environment.js` 的月光照明（`nightF*1.62`，`environment.js:167`）与 `padBeams`；回落：切片 `env.dayT=0.885`（21:14，仍夜但月光/暮光更足），或给惯性导航加"探照灯"文案 | 美术 |
| R4 | "15 分钟"不成立：快跑 4:30 / 盲测中位 < 10 min | 中 | 高 | §1.3 的三档口径 + A15 快慢档；加料档（按顺序）：K–01 第二台（残骸场 −60,0）→ 冰芯加第 5 站（广场补给）→ 风暴后"复电巡检"2 站；每档 +1.5–2.5 min | 设计 |
| R5 | City Pulse 被玩成"三条假读数" | 中 | 高 | 两条铁律（§3.1.1）；Q2/Q3/Q6 直接问因果；遥测记录每次状态切换与玩家动作的 5 s 内关联；不达标就砍到 2 条（电/水）也不留摆设 | 设计 |
| R6 | 玩家把"值班整备"误当完整 Rig Lab | 低 | 中 | 按钮文案写「15 分钟试玩」；整备页小字"试玩仅开放 2 件装备"；主菜单不出现"车库/Rig Lab"入口 | UI |
| R7 | 风暴 heading/时间依赖随机噪声导致测试不稳定 | 中 | 中 | P1 的 `pendingHeading`；`dayHold`；固定步进 `frame(1/30)`；`film` 断言用不等式而非小数；黄金表容差 ±0.5~1.0 | DEV/QA |
| R8 | 字幕读不完 / 英文行超 2 行 / 中文里夹英 | 中 | 低 | 单条 ≤26 汉字；`hold` 公式；EN 行宽截图检查；A13 | UI |
| R9 | 性能：新 DOM + 无人机 + 脉冲 + 沙暴同屏 | 低 | 中 | A16 预算；无新 shader；`makePulse` 复用；沙暴本来是最重帧（1.4 实测 75 fps）且余量充足 | QA |
| R10 | 与 m2/m4/m6/m8/m10 的 GDD 口径打架（5 量表阈值、2 卡 vs 9 槽、固定风向 vs StormSystem、切片夜号） | 中 | 中 | 已按 m8 Sol 388 / m10 `snapshot()` + hmi 阈值对齐；常量集中在 `PULSE/LOADOUTS/SLICE.storm` 一个数据文件；m2 的完整 5 量表公式落地时以 m2 为准 | 协调者 |
| R11 | 与 m8 canon 的三处差异：K–01 位置（观星丘 vs 低洼地）、WX-102「20 分钟」vs 90 s、K1 预演日期 | 中 | 低 | 已在 §1.5 逐条写明与最小化处理（N05 把压缩说圆；K1 只读；K–01 位置可改回低洼地=加料档）；m8 台词原文不改，N01–N08 标注非 canon 待审 | 协调者/m8 |
| R12 | 2 周排期无缓冲（15.5 人日已满） | 中 | 高 | S‑20 是缓冲；§6.4 砍单表；D6 功能冻结、D8 内容冻结；任何 P1 超 0.5 d 直接砍 P2 第 1 项 | 主程 |
| R13 | SIX-102 75 s 太长、边开边读会烦 | 中 | 中 | 放在 `freeze()` 的收班信页读（不边开边读）；Q10 专问「想跳过」；若 >40% 想跳过 → 裁成两行 30 s 版（m8 R‑11 同款判负线） | 设计/m8 |

### 8.2 反方（Red Team）：五条最锋利的质疑与回应

**反方 1：15 分钟切片证明不了 3A。**
同意。它证明的是"系统能不能在 15 分钟里被理解并产生情感"，不证明 8–10 小时体量、美术密度、VO、动画。因此本报告把切片定义为 **systems vertical slice（2A 呈现 / 3A 系统骨架）**，并在 GDD 里必须由 m5（体量数学）、m13/m14（技术/美术管线）、m16（风险）各自给 Gate；切片只回答"四支柱串起来是否成立"这一个问题，而且是这三个 Gate 之前最便宜的那一个。

**反方 2：City Pulse 就是一个三行血条，玩家不会觉得"城市是一台机器"。**
有可能，这正是盲测 Q2/Q3/Q6 要证伪的。反制不是加更多条，而是**因果必须显形**：并网 → 光柱亮 + 街区灯亮 + P 以 1.8/s 抬头；送货 → W 跳 +30 + 小满一句「冷库有冰芯」/ 仪表 W 跳变；风暴 → 光台变褐 + 出力上限掉到 33% + 粒子从光台上被吹走；吹扫 → 上限回升。只要有一条读数没有可见因果，就按 §6.4 砍掉它。三条全部肉眼可验，才配叫"城市脉搏"。

**反方 3：沙暴里 1 秒失锁是折磨，不是创新。**
1.4.0 的 `NAV` 参数是为"外环荒野救援"调的（`frontier.js` 的 4 架巡检机），那个模式玩家有大量空旷地标；切片把它搬进 131 m 的城市街道，确实可能过狠。因此切片用 **A/B 组 + `inertial` 卡**先量：若 `motor` 组（无修正）失锁中位 > 60 s 或卡住事件 > 2，则按 R2 回落（DECAY 0.42 / 加一次 beacon 闪烁）。**参数是可调的，机制（"风暴拿走你的眼睛，灯柱成为路标"）才是要验的命题。**

**反方 4：15 分钟是自嗨，玩家 5 分钟就跑完。**
有可能。1.4.0 全主线自动通关 280 s 就是证据：单靠驾驶交互撑不出 15 分钟。本报告把"15 分钟"定义为第一次玩家的中位（12–18 min），并提前写好**加料档**（第二台 K–01、第五站、复电巡检）与**硬上限**（18 min 强制结算）。如果盲测中位 < 10 min，就加料档上；如果仍不行，说明"3 幕 × 7 天 × 15 min"的分集假设在 246 m 圆盘上不成立，需要 m9/m12 先把地图扩到 3–5 km²——这是切片在花 21 夜的钱之前就该告诉我们的坏消息，**这本身就是切片的价值**。

**反方 5：两周做不完，最后会拿一个半成品 demo 去误导盲测。**
排期确实紧（15.5 人日无缓冲），所以 §6.4 明确先砍 P2 再砍 P1，**绝不砍 P0 的脉冲/风暴/送货/救援/导航**；D6 功能冻结、D8 内容冻结；如果 D8 时 A1–A14 仍有未过项，盲测延期而不是带病测——因为带病测出来的数据不能回答任何问题。最坏情况（DEV 病假/引擎级 bug）：回落为 **10 分钟纯驾驶版**（并网 + 冰芯 + 风暴预警，砍救援与留信），仍能在 D10 给出"风暴 + 送货"的数据，但要在报告里明确标注四支柱只验了两根。

### 8.3 停损与回落路径

1. **数据层**：`PULSE`/`SLICE.storm`/`SCORE`/`RADIO` 全在 `firstNightData.js`，改数值不动逻辑。
2. **功能层**：`slice.debugJump(beat)` 允许 QA 单测任意段；`slice.reset()` 保证重开干净。
3. **范围层**：§6.4 的砍单顺序 + 8.2 反方 5 的 10 分钟回落版。
4. **路线层**：若 G4 判 No‑Go，推荐下一步不是继续做切片，而是把问题拆给对应方向：体量/地图 → m5/m12；系统 → m2/m6；表现 → m13/m14；并用 m16 的 Gate 重排 21 天日历。

---

## 9. 附录

### A. 常量速查（本切片用到的仓库既有常数，不要复制两份）

| 名称 | 值 | 出处 |
| --- | --- | --- |
| `LINK_RADIUS / LINK_TIME / LINK_DRAIN / LINK_MIN` | 11 m / 3.4 s / 0.012 /s / 0.08 | `main.js:112` |
| `FILM.DEPOSIT / LANCE_R / LANCE_TAP / LANCE_SELF / LANCE_DRAIN / LANCE_MIN / YIELD / WARN` | 0.016 / 9 m / 0.30 /s / 0.55 /s / 0.011 /s / 0.02 / 0.85 / 0.35 | `main.js:1160-1180` |
| `NAV.LOSS / DECAY / HOLD / REACQ / LAND_MIN / LAND_R / BLIND` | 0.30 / 0.62 /s / 1.8 s / 0.34 /s / 0.30 / 58 m / 0.34 | `main.js:1434-1444` |
| `HOLD.watch / peak / aftermath` | 42 / 26 / 55 s | `storm.js:23` |
| `LEAD_SPEED / TAIL_SPEED / SPAWN / SLAB_TAIL / BAND / FACE_AT_LAUNCH / WATCH_CREEP` | 21 / 27 / 320 / 260 / 46 / 150 / 2.95 | `storm.js:24-37` |
| `WALL_SPAN / WALL_TALL / WALL_DECK` | 760 / 88 / 0.30 | `storm.js:390` |
| 物理 `MAX_SPEED / RIDE / BODY_R` | 32 m/s / 0.46 / 1.6 | `physics.js:6-15` |
| `dayLength / dayT / dayHold` | 300 s / 0.313 / false | `environment.js:28-38` |
| 送货 `hold / radius / fragile / hit` | 1.4 s / 11 m / ×4 / impact>3 | `deliveries.js:33-40` |
| 救援 `patrolRadius / hold / lockR / ping` | 8.5 m / 1.2 s / 34 m / 4 s | `frontier.js:38,47,62,65-67` |
| `expedition.upgrades.motor/comms` | 涡轮增压 +50% 冲刺 / 惯性导航 | `expedition.js:9,11` |
| `perks.motor` 消耗 / `perks.comms` | `1/3 → 1/4.5` per s / `nav.lock=1` | `expedition.js:39` / `main.js:1469` |

### B. 复算输出摘要（`verify_output.txt`）

```
距离: motor→science 121.5 | science↔habitat 48.7 | science→A 104.7 | A→refinery 123.8
      refinery→greenhouse 106.1 (总计 334.6) | greenhouse→night 130.7 | night→hub 67.5 | hub→habitat 64.0
风暴: front→peak 22.857 | peak 26 | clearing 27.556 | aftermath 55 | front→calm 131.413 s
T_arm=6:15: watch 7:03 front 7:45 peak 8:08 clearing 8:34 aftermath 9:01 calm 9:56
生活舱 dust +99.5 s @7:54.5 clear +153.5 s @8:48.5; 观星丘 dust +105.1 s @8:00 clear +157.8 s @8:53
黄金表(5 量表): t=60 34/42/86/62 pulse52.0 STRAINED; t=210 pulse68.7 STEADY;
        t=390 100/63.0/90/76.5 pulse84.1 THRIVING; t=540 P30.3 pulse63.7 STRAINED filmH .82;
        t=600 pulse86.7 THRIVING; t=660 100/56.1/100/100 pulse89.0 THRIVING
pulseAvg 71.0 | pulseMin 42.5 | trust full 70
评分: 设计 85.3 | 救援失败 63.3 | 冰芯失败 68.7 | 双失败未清扫 31.5 (S>=92 A>=78 B>=62)
```

### C. 本目录文件清单

| 文件 | 用途 |
| --- | --- |
| `REPORT.md` | 本报告（可直接并入 `docs/GDD` + 切片计划） |
| `draft-firstNightData.js` | 可直接誊进 `src/slice/firstNightData.js` 的数据表（含双语、beat、rescue、score） |
| `verify_slice.py` / `verify_output.txt` | 距离/风暴/脉搏/评分的可复算脚本与输出 |

### D. 开放问题（交给协调者 / 对应方向裁决）

1. **与 m8 的三处差异**（§1.5）：K–01 位置（观星丘 vs 低洼地）、WX-102 的「20 分钟」vs 90 s 倒计时、K1 预演放在 Sol 388。本报告已给最小化处理；若 m8/协调者要求严格照 §11，则 K–01 移到低洼地 = §6.4 加料档（+90 s），WX-102 留在 B1，K1 预演可砍。
2. **`N01–N08` 系统短提示**：8 条 ≤20 字的非 canon 句，请 m8 审改后并入 `narrative-data.json.slice`；总文本 +170 字。
3. **5 量表口径**：本报告按 m10 的 `snapshot()` 契约（0..1、ok≥0.60/warn≥0.35/crit≥0.15）给出切片 P/W/O/H 的显式速率；m2 的完整 City Pulse 公式（含热传导/故障链/日演化）出来之后，以 m2 为准，只需替换 `src/slice/pulse.js` 的 4 个速率常量。
4. **`comms` 升级**在 1.4 是 `nav.lock=1` 全免疫（`main.js:1469`），对任何风暴导航设计都过强；切片用乘数版（§3.5），建议 m2/m6 在 1.0 统一。
5. **`race` 与战役的软任务分裂**（§5.4 #4）：1.0 建议把「战役态软任务」并回 `deliveries.js`，否则每个非竞速任务都要写第二套 `step()`。
6. **惯性导航的切片修正**是否回流 1.0；**整备页把 1.4 的"并网获得升级"改成"开局选升级"** 与 `perks` 语义双入口，1.0 由 m4 的 Rig Lab 统一。
7. **风暴接口**：m6 的 `StormSystem` 以 sampler 钩子包住现有 `StormField`，要求 slice 逐位等价；本报告 P‑STORM 的 `arm(lead, heading=null)` 在 null 时与现状逐位一致，`impactIn()` 是纯读函数，不产生副作用，符合该约束。
8. **15 分钟口径**：本报告用中位 12–18 min + 硬上限 18 min；若 m5 的内容日历要求每夜 ≤ 12 min，则 §6.4 反向使用（先砍 B4 第 4 站与 B10 科研区）。

---

> **⚠️ 第三轮 B3 修正（2026-12-24，合稿以 B3 为准）**：本报告 §1/§3 的旧风暴时间线（front→calm 131.41 s；peak 8:08、clearing 8:34、aftermath 9:01、calm 9:56；生活舱 7:54.5/8:48.5）**漏算了 `storm.js` 的 `WATCH_CREEP`（2.9524 m/s × 42 s = 124 m）**。用 QuickJS 直接跑真实 `storm.js` 的权威结果：watch 7:03 → front 7:45 → peak **8:02** → clearing **8:28** → aftermath **8:56** → calm **9:51**；front→calm **125.57 s**；生活舱起尘 **7:49.2**、清 **8:42.6**；观星丘起尘 **7:54.8**、清 **8:46.8**；`impactIn` 用 B3 的 P-STORM（最大误差 0.046 s）。详见 `docs/GDD/G0-A-PACK.md` §3 与 `docs/g0a-refs/m14/REPORT.md`。本文件其余内容（beat sheet、Pulse 公式、S-01..S-20、A1–A17）仍为 m1 验收版；W1 落表时用 B3 时间线重跑脉冲黄金表。
