# 一致性扫描报告 · RED STARBASE 3A GDD / G0-a 收工（WP-13 / m13）

> 生成命令：`python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md`  
> 生成时间：2026-12-24T16:13:19Z · 仓库 HEAD：`fe0115e` · 只读扫描，未修改任何被扫描文件  
> **总判定：PASS** — A 旧值残留 PASS · B 链接 PASS · C W0 文件与关键值 PASS · D 路径残留 PASS

## 0. PASS/FAIL 总览

| # | 检查项 | 结果 | 摘要 |
|---|---|---|---|
| A | 旧值残留（仅限历史+勘误+白名单） | **PASS** | 扫描 55 篇 Markdown；旧值命中 56 行（白名单/勘误/对照 56，未登记 0）；白名单 7 条，锚点校验失败 0 |
| B | 相对链接死链 | **PASS** | 扫描 55 篇 Markdown；相对链接 175 条（外链跳过 0）；未登记死链 0；历史基线死链（已登记并核验归档实体）11；白名单归档实体缺失 0 |
| C | W0 必需文件与关键值 | **PASS** | 必需文件 25/25 存在非空（缺 0）；收尾标记失败 0；JSON 失败/缺失 0；W0-DECISIONS D1–D13 覆盖 13/13；关键值 55/55 通过；资产 sha256 5/5 一致 |
| D | docs/GDD-refs/smy1jjz8j 残留路径 | **PASS** | 扫描文本文件 164 个；docs/GDD-refs/smy1jjz8j 命中 0；全局 docs/ 兜底命中 0；docs/GDD-refs/smy1jjz8j 目录存在=False；docs/g0a-refs 存在=True |

## 1. 扫描范围

- Markdown 文档 55 篇：`docs/GDD/**/*.md` + `docs/GDD-assets/*.md` + `docs/g0a-refs/*/*.md`
- 文本文件 164 个（用于 (d) 路径残留）：上述三目录内 `.md/.json/.py/.sh/.txt/.yml/.yaml/.csv`（g0a-refs 仅顶层成员文件）
- 只读：本脚本不写入除 `--out` 指定文件外的任何路径；不运行其他成员脚本。

## 2. A. 旧值残留检查

### 2.1 检测规则

| 规则 | 模式（正则） | 说明 |
|---|---|---|
| OLD-01 | `131\.41(?:3)?` | 旧风暴 front→calm 131.41/131.413 s（权威 125.567 s） |
| OLD-02 | `(?<!\d)8[:：]08(?!\d)` | 旧 peak 8:08（权威 8:02.0） |
| OLD-03 | `(?<!\d)8[:：]34(?!\d)` | 旧 clearing 8:34（权威 8:28.0） |
| OLD-04 | `(?<!\d)9[:：]01(?!\d)` | 旧 aftermath 9:01（权威 8:56.0） |
| OLD-05 | `(?<!\d)9[:：]56(?!\d)` | 旧 calm 9:56（权威 9:51.0） |
| OLD-06 | `8[:：]08\s*[–—~～\-]\s*8[:：]34` | 旧峰值区间 8:08–8:34（权威 8:02.0–8:28.0） |
| OLD-07 | `(?<!\d)7[:：]54\.5(?!\d)` | 旧生活舱起尘 7:54.5（权威 7:49.2） |
| OLD-08 | `(?<!\d)8[:：]48\.5(?!\d)` | 旧生活舱清尘 8:48.5（权威 8:42.6） |
| OLD-09 | `t\s*=\s*60(?!\d)[^\n]{0,40}?49\.4` | 旧黄金轨迹 t=60 pulse 49.4（权威 52.0；49.4 实际在 t=90） |
| OLD-10 | `t\s*=\s*600(?!\d)[^\n]{0,40}?56\.3` | 旧黄金轨迹 t=600 pulse 56.3（权威 86.7） |
| OLD-11 | `t\s*=\s*690(?!\d)` | 旧黄金轨迹 t=690（有效采样止于 670；权威 t=660=89.0） |

> 说明：49.4 / 56.3 / 690 仅在「黄金轨迹上下文」检测（`t=60 … 49.4`、`t=600 … 56.3`、`t=690`），避免误伤合法数值（如 `SAND_TILES = 49.4`、`货运 56.3 s`、任务奖励 `690 PT`、`main.js:690`）。

### 2.2 历史/证据白名单登记（锚点自证）

| 文件 | 类别 | 登记理由 | 锚点校验 | 结论 |
|---|---|---|---|---|
| `docs/GDD/16-slice-15min.md` | 历史章节（m1 验收版原文） | m1 验收版章节正文保留不改行；文件末尾 line 1112 已追加第三轮 B3 勘误注记（权威值见 G0-A-PACK §3） | `第三轮 B3 修正`；`125\.57` | PASS |
| `docs/GDD/SLICE-PLAN.md` | 历史正文 + 末尾修正 | 协调者合并计划正文（line 10/83）保留不改行；line 231 有 B3 权威修正、line 232 有 B2 R08 黄金轨迹修正 | `风暴时间线（B3，权威）`；`R08` | PASS |
| `docs/g0a-refs/m14/REPORT.md` | 第三轮 B3 报告（证据归档） | B3 报告把 m1 旧时间线作为对比基线（误差表 / TestM1Model 回归），属第三轮证据归档而非当前权威规格 | `WATCH_CREEP`；`125\.567` | PASS |
| `docs/g0a-refs/m7/REPORT.md` | 第三轮 B2 报告（证据归档） | B2 黄金模型是按 m1 旧风暴口径复算的历史证据，并在 R08 指出 SLICE-PLAN 黄金轨迹串位；以 W0-DECISIONS D1/D2 与 B3 为准 | `453`；`R08` | PASS |
| `docs/g0a-refs/m8/REPORT.md` | 第三轮 B6 报告（证据归档） | B6 接口合同报告引用旧风暴相位表与旧切片行作为冲突输入证据（32 条冲突台账），非当前权威规格 | `32 条`；`arm\(375` | PASS |
| `docs/g0a-refs/m8/interface-table.md` | 第三轮 B6 接口表（证据归档） | B6 生成物 interface-table.md 记录旧相位输入下的接口快照；当前权威为 B3 时间线（W0-DECISIONS D1） | `B9_aftermath`；`8:08` | PASS |
| `docs/g0a-refs/m12/REPORT.md` | 第三轮 B8 报告（证据归档） | B8 报告 X-07 引用 SLICE-PLAN:94 旧黄金轨迹并给出新值对照；另含旧风暴总长 131.413 的复核记录 | `X-07`；`SLICE-PLAN:94` | PASS |

> 非白名单文件中的旧值，仅当所在行命中勘误/作废/修正/对比上下文关键词，或同行给出权威新值（新旧对照）时放行；其余一律判 FAIL。
> 自产报告 `docs/GDD/CONSISTENCY-REPORT.md` 按设计引用旧值字符串，不计入旧值命中统计。

### 2.3 命中统计（按文件）

| 文件 | 命中行 | 允许 | 未登记（FAIL） |
|---|---:|---:|---:|
| `docs/GDD/16-slice-15min.md` | 13 | 13 | 0 |
| `docs/GDD/G0-A-PACK.md` | 3 | 3 | 0 |
| `docs/GDD/README.md` | 1 | 1 | 0 |
| `docs/GDD/SLICE-PLAN.md` | 4 | 4 | 0 |
| `docs/GDD/W0-DECISIONS.md` | 4 | 4 | 0 |
| `docs/GDD/WRAP-UP.md` | 2 | 2 | 0 |
| `docs/GDD/canon/slice-spec-v2.md` | 2 | 2 | 0 |
| `docs/g0a-refs/m12/REPORT.md` | 3 | 3 | 0 |
| `docs/g0a-refs/m14/REPORT.md` | 11 | 11 | 0 |
| `docs/g0a-refs/m7/REPORT.md` | 4 | 4 | 0 |
| `docs/g0a-refs/m8/REPORT.md` | 7 | 7 | 0 |
| `docs/g0a-refs/m8/interface-table.md` | 2 | 2 | 0 |

### 2.4 未登记旧值（FAIL）

无。

### 2.5 全部命中明细（白名单/勘误/对照）

| 文件:行 | 规则 | 判定 | 依据 | 片段 |
|---|---|---|---|---|
| `docs/GDD/16-slice-15min.md:24` | OLD-01, OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| 风暴 \| `arm(90, -π/4)`：前沿 90 s 后启动；前沿→恢复平静共 **131.41 s**；生活舱 7:54.5 起尘、8:48.5 清 \| `storm.js:23-28` + `verify_slice.py` \|` |
| `docs/GDD/16-slice-15min.md:138` | OLD-02, OLD-03, OLD-06 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| B8 \| 8:15–9:05 \| **沙暴护送**：观星丘→广场中继 (67.5 m)→生活舱 (64 m) \| 依次穿过两个 8.5 m 圈；7:45 前沿启动，8:00 起尘，8:08–8:34 峰值 \| 在失锁的沙暴里靠亮着的反应桩/街灯/记忆找路 \| `updateNav()` `main.js:1447…` |
| `docs/GDD/16-slice-15min.md:139` | OLD-03, OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| B9 \| 9:05–9:25 \| **风暴过去**：8:34 开始退场，8:48–8:53 尘离场，9:01 aftermath \| 进入 `aftermath` 相位（9:01）或救援完成 \| 喘口气，听下一句 \| `storm.js:279-292`；`updateStormPlay` 的 film 账本 `…` |
| `docs/GDD/16-slice-15min.md:151` | OLD-03, OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `↑1:00                                              ↑6:15 arm(90)  ↑7:45 front  ↑8:34 clearing  ↑9:01 aftermath` |
| `docs/GDD/16-slice-15min.md:209` | OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| INT-102c \| 白 \| 15 s \| `aftermath`（9:01） \| 「它没有走。它绕着环线走了一圈，又回来了。……把这句话记下来，06。」 \| 承接风墙/风暴回旋 canon \|` |
| `docs/GDD/16-slice-15min.md:426` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- 前沿行进 22.857 s 进入 peak：`(SPAWN*0.5 − (−SPAWN)) / 21 = 480/21`；peak 内 trail 以 6 m/s 从 −580 到 −424；clearing 从 −424 到 +320 需 744/27 = 27.556 s；加 aftermath 55 s →…` |
| `docs/GDD/16-slice-15min.md:469` | OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| 生活舱 (−44,62) \| −75.0 \| +99.5 \| 7:54.5 \| 8:48.5 \|` |
| `docs/GDD/16-slice-15min.md:475` | OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `相位：watch 7:03 → front 7:45 → peak 8:08 → clearing 8:34 → aftermath 9:01 → calm 9:56。` |
| `docs/GDD/16-slice-15min.md:530` | OLD-02, OLD-03 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- 设计节奏：7:50 开修 → 8:00 观星丘起尘（**修的时候尘刚到**）→ 8:08 peak → 8:15 出发 → 8:34 clearing → 8:53 观星丘尘清 → 9:05 抵达生活舱（尘已散一半）。` |
| `docs/GDD/16-slice-15min.md:1081` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `风暴: front→peak 22.857 \| peak 26 \| clearing 27.556 \| aftermath 55 \| front→calm 131.413 s` |
| `docs/GDD/16-slice-15min.md:1082` | OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `T_arm=6:15: watch 7:03 front 7:45 peak 8:08 clearing 8:34 aftermath 9:01 calm 9:56` |
| `docs/GDD/16-slice-15min.md:1083` | OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `生活舱 dust +99.5 s @7:54.5 clear +153.5 s @8:48.5; 观星丘 dust +105.1 s @8:00 clear +157.8 s @8:53` |
| `docs/GDD/16-slice-15min.md:1112` | OLD-01, OLD-02, OLD-03, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `> **⚠️ 第三轮 B3 修正（2026-12-24，合稿以 B3 为准）**：本报告 §1/§3 的旧风暴时间线（front→calm 131.41 s；peak 8:08、clearing 8:34、aftermath 9:01、calm 9:56；生活舱 7:54.5/8:48.5）**漏算了 `storm.…` |
| `docs/GDD/G0-A-PACK.md:16` | OLD-01, OLD-02, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `4. **W0 必须裁决的跨表冲突汇总在 §4**（来自 B2/B4/B7/B8）；其中 B3 的风暴时间线为切片实现权威，m1 的 131.41 s / 8:08 / 8:48.5 等旧表已被修正（见 §3）。` |
| `docs/GDD/G0-A-PACK.md:55` | OLD-01 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `- 相位：watch 7:03.0 → front 7:45.0 → peak **8:02.0** → clearing **8:28.0** → aftermath **8:56.0** → calm **9:51.0**；front→calm **125.567 s**（不是 131.413 s）。` |
| `docs/GDD/G0-A-PACK.md:70` | OLD-01, OLD-02, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| D1 \| B3 \| m1/16/SLICE-PLAN 旧风暴时间线（131.41 s、8:08、8:48.5）vs 真实 `src/world/storm.js`（125.57 s、8:02、8:42.6） \| **已裁决（W0-DECISIONS）** · [D1](W0-DECISIONS.md)：以 B3 …` |
| `docs/GDD/README.md:202` | OLD-01, OLD-02, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `- **D1 风暴时间线**：以 B3 为唯一权威——watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **125.567 s**；生活舱起尘 7:49…` |
| `docs/GDD/SLICE-PLAN.md:10` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `1. **切片是什么**：1.4.0 原样保留，新增一个可独立进入的模式 `night01`（Sol 388《风墙》，代号沿用“第一夜·风暴前夜”）。玩家是夜班司机 RD-06：整备（2 选 1）→ 出车 → 并网科研区 + 生活舱 → 冰芯 4 站派送（334.6 m / 限时 210 s）→ 沙暴前沿启动（90 …` |
| `docs/GDD/SLICE-PLAN.md:83` | OLD-02, OLD-03, OLD-04, OLD-05, OLD-06, OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| B5 \| 6:15–6:50 \| **风暴预警**：送达即 `arm(90, −π/4)` \| 听 90 s 倒计时，决定去观星丘 \| 前沿 7:45、峰值 8:08–8:34、clearing 8:34、aftermath 9:01、calm 9:56；生活舱起尘 7:54.5 / 清 8:48.5 \|` |
| `docs/GDD/SLICE-PLAN.md:94` | OLD-09, OLD-10, OLD-11 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `**黄金轨迹（设计节奏，`verify_slice.py` 可复跑）**：t=60 pulse 49.4 STRAINED → t=210 68.7 STEADY → t=390 84.1 THRIVING（水 63）→ t=600 56.3 STRAINED（film 0.82）→ t=690 86.7 THRIV…` |
| `docs/GDD/SLICE-PLAN.md:231` | OLD-01, OLD-02, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `1. **风暴时间线（B3，权威）**：`src/world/storm.js` 含 `WATCH_CREEP = 2.9524 m/s × 42 s = 124 m`，`arm(90, −π/4)` 的真实时间线为 watch **7:03.0** → front **7:45.0** → peak **8:02.…` |
| `docs/GDD/W0-DECISIONS.md:14` | OLD-01, OLD-02, OLD-03, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| D1 \| 风暴时间线 \| **以 B3 为准**：watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **125.567 s**；生活舱 7:49.2…` |
| `docs/GDD/W0-DECISIONS.md:34` | OLD-01, OLD-02, OLD-03, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `**最终裁决**：以第三轮 B3（m14）为唯一权威。`arm(90, −π/4)` 在真实 `src/world/storm.js`（含 `WATCH_CREEP`）+ P-STORM 补丁、固定 1/60 s 步进、`T_ARM = 375 s`（6:15）下计算。旧值 131.41 s、8:08、8:34、9:…` |
| `docs/GDD/W0-DECISIONS.md:50` | OLD-01 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `- **front→calm = 125.567 s**（解析 125.508 s；不是 131.413 s）。` |
| `docs/GDD/W0-DECISIONS.md:299` | OLD-04 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| INT-102c \| 15 \| `aftermath`（16-slice:209 旧 9:01；B3 aftermath 8:56） \|` |
| `docs/GDD/WRAP-UP.md:106` | OLD-01, OLD-02, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| D1 \| 风暴时间线**以 B3 为准**（含 `WATCH_CREEP` 真实存在） \| watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **1…` |
| `docs/GDD/WRAP-UP.md:177` | OLD-01 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| front→calm \| **125.567 s**（旧 131.413 s 作废） \| 同上 \|` |
| `docs/GDD/canon/slice-spec-v2.md:12` | OLD-01, OLD-02, OLD-04, OLD-05, OLD-07, OLD-08 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `\| D1 \| 风暴时间线 \| B3 为准：watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing **8:28.0** / aftermath **8:56.0** / calm **9:51.0**；front→calm **125.567 s**；生活舱起…` |
| `docs/GDD/canon/slice-spec-v2.md:98` | OLD-01 | ALLOWED-ERRATA | 勘误/修正/作废上下文 | `- `front→peak = 16.967 s`，`clearing = 27.567 s`，`front→calm = 125.567 s`（旧 131.413 作废）。` |
| `docs/g0a-refs/m12/REPORT.md:130` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- front→peak 22.857 s、peak 26 s、clearing 27.556 s、aftermath 55 s、total 131.413 s。` |
| `docs/g0a-refs/m12/REPORT.md:163` | OLD-11 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| X-07 \| medium \| CONFLICT \| SLICE-PLAN:94 黄金轨迹行与 verify_output 不符 \| `SLICE-PLAN.md:94`；`verify_output.txt:43,45` \| 以 verify 为准：t=540 63.7 STRAINED（film .82）、t…` |
| `docs/g0a-refs/m12/REPORT.md:186` | OLD-10, OLD-11 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- **X-07**：SLICE-PLAN:94 写 `t=600 pulse 56.3 STRAINED（film 0.82）→ t=690 86.7 THRIVING`；重算 `t=540 = 63.7 STRAINED filmH .82`、`t=600 = 86.7 THRIVING filmH 0.00 f…` |
| `docs/g0a-refs/m14/REPORT.md:58` | OLD-02 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| peak \| **107.000** \| 482.000 \| **8:02** \| 112.857 / 8:08 \| **−5.857** \|` |
| `docs/g0a-refs/m14/REPORT.md:59` | OLD-03 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| clearing \| **133.017** \| 508.017 \| **8:28** \| 138.857 / 8:34 \| **−5.840** \|` |
| `docs/g0a-refs/m14/REPORT.md:60` | OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| aftermath \| **160.583** \| 535.583 \| **8:56** \| 166.413 / 9:01 \| **−5.829** \|` |
| `docs/g0a-refs/m14/REPORT.md:61` | OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| calm \| **215.600** \| 590.600 \| **9:51** \| 221.413 / 9:56 \| **−5.813** \|` |
| `docs/g0a-refs/m14/REPORT.md:62` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| front→calm \| **125.567** \| — \| — \| 131.413 \| **−5.846** \|` |
| `docs/g0a-refs/m14/REPORT.md:70` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `表格与 A8 期望值。唯一能让 131.41 成立的改法是令 `WATCH_CREEP=0`（watch 不潜行、前沿 42 s` |
| `docs/g0a-refs/m14/REPORT.md:506` | OLD-07 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| FC-2 \| `impactHab` \| m16 `frontIn+(alongHab−46+320)/21` = +9.48 s（→ 7:54.5）；实际 face 在 −150，`(alongHab+150)/21`=+3.57 s，再 +0.6 veer（1/60） \| `storm.js:36-37,21…` |
| `docs/g0a-refs/m14/REPORT.md:523` | OLD-01, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| `TestM1Model` (4) \| 复算 m1 `verify_slice`（22.857 / 27.556 / 131.413 / 7:03…9:56 / 99.5…）与 `verify_output.txt` 原文对齐；真实解析式（edge −196、16.952、125.508） \|` |
| `docs/g0a-refs/m14/REPORT.md:618` | OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| m1 发布的 7:03/7:45/8:08/8:34/9:01/9:56、99.5/105.1… \| `docs/GDD-refs/m1/verify_output.txt:11-21` \|` |
| `docs/g0a-refs/m14/REPORT.md:619` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| m1 报告的 22.857 与 131.41 \| `docs/GDD/16-slice-15min.md:426`；`docs/GDD-refs/m1/REPORT.md:426` \|` |
| `docs/g0a-refs/m14/REPORT.md:624` | OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| SLICE-PLAN B5 7:54.5/8:48.5 等 \| `docs/GDD/SLICE-PLAN.md:83`；`:105`（G0-a 无误差带/G0-b 加） \|` |
| `docs/g0a-refs/m7/REPORT.md:34` | OLD-09 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `2. **R08**：`docs/GDD/SLICE-PLAN.md:94` 的黄金轨迹摘要把时刻/数值串位（如 t=60 写 49.4 实际 52.0；56.3 在整条轨迹从未出现），建议按 m1 verify_output 改一行。` |
| `docs/g0a-refs/m7/REPORT.md:166` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| 风暴 \| `arm(90,−π/4)`，front→calm 131.413 s；film 由 coverage 解析积分 \| 同一 StormField 真实秒常量；`storm_wave` 只是场景 C 测试波形 \|` |
| `docs/g0a-refs/m7/REPORT.md:251` | OLD-01, OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `T_arm=375 s(6:15)：watch 起 423 s(7:03)，front 465 s(7:45)，peak 487.857 s(8:08)，clearing 513.857 s(8:34)，aftermath 541.413 s(9:01)，calm 596.413 s(9:56)；front→calm…` |
| `docs/g0a-refs/m7/REPORT.md:268` | OLD-09, OLD-10, OLD-11 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| **R08** \| ⚠ SLICE-PLAN §3 黄金轨迹摘要串位/串值 \| `docs/GDD/SLICE-PLAN.md:94`（t=60 49.4；t=600 56.3；t=690 86.7） vs `verify_output.txt`（t=60 52.0；49.4 在 t=90；t=540 63.7；…` |
| `docs/g0a-refs/m8/REPORT.md:195` | OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| B9_aftermath \| 541 \| 565 \| 24 \| INT-102c \| 风暴过去（aftermath 9:01） \|` |
| `docs/g0a-refs/m8/REPORT.md:202` | OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | ``arm(375, 90, −π/4)` → 相位（秒/时钟）：**watch** 423 (7:03)、**front** 465 (7:45)、**peak** 487.857 (8:08)、**clearing** 513.857 (8:34)、**aftermath** 541.413 (9:01)、**ca…` |
| `docs/g0a-refs/m8/REPORT.md:203` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | ``FRONT_LEN=22.857143 s`、`CLEAR_LEN=27.555556 s`、`front→calm=131.413 s`（=SLICE-PLAN 131.41）。` |
| `docs/g0a-refs/m8/REPORT.md:276` | OLD-02, OLD-03, OLD-04, OLD-05, OLD-06, OLD-07, OLD-08 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- `docs/GDD/SLICE-PLAN.md:83` — `\| B5 \| 6:15–6:50 \| **风暴预警**：送达即 `arm(90, −π/4)` \| 听 90 s 倒计时，决定去观星丘 \| 前沿 7:45、峰值 8:08–8:34、clearing 8:34、aftermath 9:01、calm 9…` |
| `docs/g0a-refs/m8/REPORT.md:277` | OLD-02, OLD-03, OLD-06 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- `docs/GDD/16-slice-15min.md:138` — `\| B8 \| 8:15–9:05 \| **沙暴护送**：观星丘→广场中继 (67.5 m)→生活舱 (64 m) \| 依次穿过两个 8.5 m 圈；7:45 前沿启动，8:00 起尘，8:08–8:34 峰值 \| 在失锁的沙暴里靠亮着的反应桩…` |
| `docs/g0a-refs/m8/REPORT.md:278` | OLD-03, OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `- `docs/GDD/16-slice-15min.md:139` — `\| B9 \| 9:05–9:25 \| **风暴过去**：8:34 开始退场，8:48–8:53 尘离场，9:01 aftermath \| 进入 `aftermath` 相位（9:01）或救援完成 \| 喘口气，听下一句 \| `storm.js:…` |
| `docs/g0a-refs/m8/REPORT.md:402` | OLD-01 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| KN-26 \| front→calm 总长 \| `131.413` \| s \| (T_CALM - T_FRONT) = 131.413 == SLICE-PLAN 131.41 \|` |
| `docs/g0a-refs/m8/interface-table.md:127` | OLD-04 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `\| B9_aftermath \| 541 \| 565 \| 24 \| INT-102c \| 风暴过去（aftermath 9:01） \|` |
| `docs/g0a-refs/m8/interface-table.md:134` | OLD-02, OLD-03, OLD-04, OLD-05 | ALLOWED-HISTORICAL | 已登记历史/证据白名单 | `风暴相位：{"watch": 423.0, "front": 465.0, "peak": 487.857, "clearing": 513.857, "aftermath": 541.413, "calm": 596.413} → {"watch": "7:03", "front": "7:45", "peak":…` |

## 3. B. 链接检查

- Markdown 文件：55；相对链接：175 条；外链（http/mailto 等）跳过：0 条
- 未登记死链（FAIL）：**0**；历史基线死链（已登记并核验归档实体）：**11**

### 3.1 未登记死链（FAIL）

无。

### 3.2 历史章节既有死链（基线白名单，未修改历史章节）

| 文件:行 | 链接目标 | 归档实体（已核验存在） | 说明 |
|---|---|---|---|
| `docs/GDD/07-narrative.md:3` | `narrative-data.json` | `docs/GDD-refs/m8/narrative-data.json` | m8 配套数据已归档 docs/GDD-refs/m8/；README §1 已说明历史章节路径归档规则 |
| `docs/GDD/08-rig-lab.md:964` | `slice-riglab.md` | `docs/GDD-refs/m4/slice-riglab.md` | m4 切片规格已归档 docs/GDD-refs/m4/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `risk_register.csv` | `docs/GDD-refs/m16/risk_register.csv` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `risk_heatmap.md` | `docs/GDD-refs/m16/risk_heatmap.md` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `gates.csv` | `docs/GDD-refs/m16/gates.csv` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `metrics_baseline.txt` | `docs/GDD-refs/m16/metrics_baseline.txt` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `metrics_collect.py` | `docs/GDD-refs/m16/metrics_collect.py` | m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `risk_data.py` | `docs/GDD-refs/m16/risk_data.py` | m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:4` | `gate_data.py` | `docs/GDD-refs/m16/gate_data.py` | m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:234` | `risk_register.csv` | `docs/GDD-refs/m16/risk_register.csv` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |
| `docs/GDD/15-risk-gates-redteam.md:234` | `risk_register.json` | `docs/GDD-refs/m16/risk_register.json` | m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行 |

## 4. C. W0 必需文件与关键值

### 4.1 必需文件

| 文件 | 负责 | 用途 | 结果 | 字节 | sha256[:16] |
|---|---|---|---|---:|---|
| `docs/GDD/W0-DECISIONS.md` | WP-01 | W0 决策登记册（D1–D13） | PASS | 44411 | `0605a13e4fed8143` |
| `docs/GDD/canon/w0-decisions.json` | WP-01 | W0 决策机读册 | PASS | 65129 | `68bba9bdf8f28288` |
| `docs/GDD/canon/slice-spec-v2.md` | WP-02 | 切片规格 v2 权威合并 | PASS | 38256 | `6d4345d0cd55242b` |
| `docs/GDD/canon/slice-spec-v2.json` | WP-02 | 切片规格 v2 JSON | PASS | 94556 | `5aea93da684b749d` |
| `docs/GDD/canon/world-map-v2.md` | WP-03 | 世界地图 v2 权威页 | PASS | 20788 | `a74116cc252b8b0b` |
| `docs/GDD/canon/final_metrics_fixed.py` | WP-03 | 修复版 final_metrics（补 c1_angles） | PASS | 33592 | `8f92cd3f33d1feb4` |
| `docs/GDD/canon/world-map-v2.json` | WP-03 | 世界地图 v2 输出 JSON | PASS | 26474 | `4bb6fe42b5cff573` |
| `docs/GDD/canon/asset-integration.md` | WP-04 | 资产入库验收报告 | PASS | 17020 | `4a9f3a27905e484d` |
| `docs/GDD-assets/MANIFEST.json` | WP-05 | 资产包台账 | PASS | 66027 | `d88338d5968cb0cd` |
| `docs/GDD-assets/INTEGRATION.md` | WP-05 | 资产接线说明 | PASS | 43488 | `3b7ad734d8dfdfc0` |
| `docs/GDD/PUSH-MANIFEST.md` | WP-06 | 推送清单与仓库卫生 | PASS | 20430 | `cfebdfa4a9f0776f` |
| `docs/GDD/FONTS-FIX.md` | WP-07 | 字体 P0-1 修复报告 | PASS | 11654 | `e0670f0914c5d78c` |
| `docs/GDD/WRAP-UP.md` | WP-10 | 收工总说明 | PASS | 36786 | `92f6a2d91af0064b` |
| `docs/GDD/W0-CLAIM-AUDIT.md` | WP-11 | 存量 P0 主张审计 | PASS | 43034 | `cdcec031efb20771` |
| `docs/GDD/run-wrapup-checks.sh` | WP-12 | 一键 QA harness | PASS | 28017 | `74cc78eebae17ccd` |
| `docs/GDD/WRAP-UP-QA.txt` | WP-12 | harness 运行输出 | PASS | 11580 | `e6bace3098bebcc2` |
| `docs/GDD/check-consistency.py` | WP-13 | 一致性扫描器（本脚本） | PASS | 51848 | `225828bc50ca5392` |
| `docs/GDD/canon/asset-code-verify.md` | WP-14 | 入库资产代码契约核对 | PASS | 19137 | `0ec187fa258f2062` |
| `docs/GDD/canon/verify_asset_code_contracts.py` | WP-14 | 资产契约核对脚本 | PASS | 46682 | `3197e30266eca73d` |
| `docs/GDD/GIT-PUSH-PLAN.md` | WP-15 | Git 推送计划 | PASS | 38311 | `72d4e6c960f0ca92` |
| `docs/GDD/canon/W1-PATCH-KIT.md` | WP-16 | W1 补丁包 | PASS | 49746 | `a4a5f1001f56014a` |
| `docs/GDD/canon/firstNightData.patch.md` | WP-16 | firstNightData patch 文本 | PASS | 24904 | `fd4e026794b2e274` |
| `docs/GDD/G0-A-PACK.md` | baseline+WP-09 | G0-a 验收总结 | PASS | 32514 | `7f387a1768984289` |
| `docs/GDD/README.md` | baseline+WP-08 | GDD 入口 | PASS | 38943 | `79521b4246f7d612` |
| `docs/GDD-assets/README.md` | baseline | 资产包说明 | PASS | 2429 | `ea3ecb57891a8093` |

### 4.2 收尾落地标记（G0-A-PACK / README）

| 文件 | 标记 | 结果 | 行号 | 命中片段 |
|---|---|---|---:|---|
| `docs/GDD/G0-A-PACK.md` | WP-09 §4 每条冲突标注「已裁决（W0-DECISIONS）」 | PASS | 70 | `\| D1 \| B3 \| m1/16/SLICE-PLAN 旧风暴时间线（131.41 s、8:08、8:48.5）vs 真实 `src/world/storm.js`（125.57 s、8:02、8:42.6） \| **已裁决（W0-DE…` |
| `docs/GDD/G0-A-PACK.md` | WP-09 新增「资产入库状态」小节 | PASS | 112 | `## 6. 资产入库状态（W0 收尾 · WP-04 / WP-05 / WP-14）` |
| `docs/GDD/G0-A-PACK.md` | WP-09 新增「收工验证」小节 | PASS | 137 | `## 7. 收工验证（最终树）` |
| `docs/GDD/G0-A-PACK.md` | WP-09 新增「遗留未验证」小节 | PASS | 155 | `## 8. 遗留未验证` |
| `docs/GDD/G0-A-PACK.md` | WP-09 §5 复跑命令改为最终路径 docs/g0a-refs/ | PASS | 94 | `cd docs/g0a-refs/m13 && python3 verify_m13.py` |
| `docs/GDD/README.md` | WP-08 追加「收工状态」小节 | PASS | 185 | `## 8. 收工状态（第四轮 W0 收尾，2026-12-24）` |

### 4.3 JSON 可解析性

| 文件 | 结果 | 详情 |
|---|---|---|
| `docs/GDD/canon/w0-decisions.json` | PASS | 合法 JSON（顶层 dict） |
| `docs/GDD/canon/slice-spec-v2.json` | PASS | 合法 JSON（顶层 dict） |
| `docs/GDD/canon/world-map-v2.json` | PASS | 合法 JSON（顶层 dict） |
| `docs/GDD-assets/MANIFEST.json` | PASS | 合法 JSON（顶层 dict） |

### 4.4 W0-DECISIONS 对 D1–D13 的逐条覆盖

- 覆盖：13/13（D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, D12, D13）
- 缺失：无

### 4.5 关键值断言（W0 决策/权威文档合集）

| 断言 ID | 决策 | 断言 | 作用域 | 结果 | 命中片段 |
|---|---|---|---|---|---|
| KV-D1-01 | D1 | watch 7:03.0 | W0-DECISIONS.md | PASS | `7:03.0` |
| KV-D1-02 | D1 | front 7:45.0 | W0-DECISIONS.md | PASS | `7:45.0` |
| KV-D1-03 | D1 | peak 8:02.0 | W0-DECISIONS.md | PASS | `8:02.0` |
| KV-D1-04 | D1 | clearing 8:28.0 | W0-DECISIONS.md | PASS | `8:28.0` |
| KV-D1-05 | D1 | aftermath 8:56.0 | W0-DECISIONS.md | PASS | `8:56.0` |
| KV-D1-06 | D1 | calm 9:51.0 | W0-DECISIONS.md | PASS | `9:51.0` |
| KV-D1-07 | D1 | front→calm 125.567 s | W0-DECISIONS.md | PASS | `125.567` |
| KV-D1-08 | D1 | 生活舱起尘 7:49.2 | W0 权威合集 | PASS | `7:49.2` |
| KV-D1-09 | D1 | 生活舱清尘 8:42.6 | W0 权威合集 | PASS | `8:42.6` |
| KV-D1-10 | D1 | 观星丘起尘 7:54.8 | W0 权威合集 | PASS | `7:54.8` |
| KV-D1-11 | D1 | 观星丘清尘 8:46.8 | W0 权威合集 | PASS | `8:46.8` |
| KV-D2-01 | D2 | 验收夹具 trust 85.3 | W0-DECISIONS.md | PASS | `85.3` |
| KV-D2-02 | D2 | 验收夹具 trust 63.3 | W0-DECISIONS.md | PASS | `63.3` |
| KV-D2-03 | D2 | 验收夹具 trust 68.7 | W0-DECISIONS.md | PASS | `68.7` |
| KV-D2-04 | D2 | 验收夹具 trust 31.5 | W0-DECISIONS.md | PASS | `31.5` |
| KV-D2-05 | D2 | B2 账本口径 62.5 | W0-DECISIONS.md | PASS | `62.5` |
| KV-D2-06 | D2 | B2 账本口径 67.9 | W0-DECISIONS.md | PASS | `67.9` |
| KV-D2-07 | D2 | B2 账本口径 31.9 | W0-DECISIONS.md | PASS | `31.9` |
| KV-D2-08 | D2 | 真实动力学 67.1 | W0-DECISIONS.md | PASS | `67.1` |
| KV-D2-09 | D2 | 真实动力学 29.7 | W0-DECISIONS.md | PASS | `29.7` |
| KV-D3-01 | D3 | 并网计数依据 GRID_COUNT | W0-DECISIONS.md | PASS | `GRID_COUNT` |
| KV-D3-02 | D3 | 明确选择 6/6 或 5/5 | W0-DECISIONS.md | PASS | `6/6` |
| KV-D3-03 | D3 | 并网证据 launch/onlineAtStart/districtRigs | W0-DECISIONS.md | PASS | `launch` |
| KV-D4-01 | D4 | PULSE.states | W0-DECISIONS.md | PASS | `PULSE.states` |
| KV-D4-02 | D4 | 状态顺序 CRITICAL→THRIVING→STEADY→STRAINED | W0-DECISIONS.md | PASS | `CRITICAL → THRIVING → STEADY → STRAINED` |
| KV-D5-01 | D5 | 采纳 X-04 | W0-DECISIONS.md | PASS | `X-04` |
| KV-D5-02 | D5 | 排期 41 pd | W0-DECISIONS.md | PASS | `41.0 pd` |
| KV-D5-03 | D5 | 缓冲 48.3% | W0-DECISIONS.md | PASS | `48.3%` |
| KV-D6-01 | D6 | 9 槽预览留 G0-b | W0-DECISIONS.md | PASS | `9 槽` |
| KV-D6-02 | D6 | 400 PT 钱包留 G0-b | W0-DECISIONS.md | PASS | `400 PT` |
| KV-D6-03 | D6 | G0-b 归属 | W0-DECISIONS.md | PASS | `G0-b` |
| KV-D7-01 | D7 | hardStop 1080 s | W0-DECISIONS.md | PASS | `1080` |
| KV-D7-02 | D7 | 18:00 | W0-DECISIONS.md | PASS | `18:00` |
| KV-D8-01 | D8 | PA-102 时长 25→18 | W0-DECISIONS.md | PASS | `PA-102 时长 \| 切片六段以 `slice.scripts` 为准：18` |
| KV-D8-02 | D8 | 以 slice.scripts 168 s 为准 | W0-DECISIONS.md | PASS | `168 s` |
| KV-D9-01 | D9 | LOADOUTS[1].apply | W0-DECISIONS.md | PASS | `LOADOUTS[1].apply` |
| KV-D9-02 | D9 | inertial modifier | W0-DECISIONS.md | PASS | `inertial` |
| KV-D9-03 | D9 | NAV.DECAY×0.45 | W0-DECISIONS.md | PASS | `0.45` |
| KV-D9-04 | D9 | LAND_R×1.25 | W0-DECISIONS.md | PASS | `1.25` |
| KV-D9-05 | D9 | 禁止走 comms | W0-DECISIONS.md | PASS | `comms` |
| KV-D9-06 | D9 | G0-b RigSpec navLandMul | W0-DECISIONS.md | PASS | `navLandMul` |
| KV-D10-01 | D10 | A10 口径 | W0-DECISIONS.md | PASS | `A10` |
| KV-D10-02 | D10 | 二选一：从 load>LOSS 起 ≥1.8× 或阈值 ≥1.5× 保留首尘 | W0-DECISIONS.md | PASS | `load > LOSS` 起 ≥1.8×”**（不降 1.5×）：motor 1.550 s / inertial 2…` |
| KV-D11-01 | D11 | 2AA face ≤691.0 m | W0-DECISIONS.md | PASS | `691.0` |
| KV-D11-02 | D11 | 3 城区 ≤1.5 km² | W0-DECISIONS.md | PASS | `1.5 km` |
| KV-D11-03 | D11 | 4.083 km² 归 P3A/G2 后 | W0-DECISIONS.md | PASS | `4.083` |
| KV-D11-04 | D11 | 980 m 修复版 | W0-DECISIONS.md | PASS | `980` |
| KV-D11-05 | D11 | C2=310 | W0 权威合集 | PASS | `C2=310` |
| KV-D11-06 | D11 | C3=820 | W0 权威合集 | PASS | `C3=820` |
| KV-D11-07 | D11 | 外环地标 r=940/910/945/900/945 | W0 权威合集 | PASS | `940/910/945/900/945` |
| KV-D12-01 | D12 | c1_angles | W0-DECISIONS.md | PASS | `c1_angles` |
| KV-D12-02 | D12 | 4 个 E/W 连接角 | W0-DECISIONS.md | PASS | `E/W` |
| KV-D12-03 | D12 | final_metrics_fixed.py | W0 权威合集 | PASS | `final_metrics.py` |
| KV-D13-01 | D13 | Tab 归 Pulse 全屏 | W0-DECISIONS.md | PASS | `Tab 保留给按住 Pulse` |
| KV-D13-02 | D13 | 跳过=点击/E（≥2 s） | W0-DECISIONS.md | PASS | `跳过键 \| 切片及 1.0：**跳过 = 点击 / E（≥2 s` |

> 作用域：`W0-DECISIONS.md` = `docs/GDD/W0-DECISIONS.md`；`W0 权威合集` = W0-DECISIONS.md + docs/GDD/canon/* + G0-A-PACK.md + README + WRAP-UP 等收尾文档。

### 4.6 已完成声明抽查：5 件入库资产 sha256 parity

| public/assets 文件 | 来源归档 | 结果 | 详情 |
|---|---|---|---|
| `public/assets/astronaut.glb` | `docs/g0a-refs/m9/out/astronaut.glb` | PASS | sha256 一致 |
| `public/assets/sol_rover.glb` | `docs/g0a-refs/m9/out/sol_rover.glb` | PASS | sha256 一致 |
| `public/assets/starship_stack.glb` | `docs/g0a-refs/m9/out/starship_stack.glb` | PASS | sha256 一致 |
| `public/assets/drum_crate.glb` | `docs/g0a-refs/m9/out/drum_crate.glb` | PASS | sha256 一致 |
| `public/assets/overhead_crane.glb` | `docs/g0a-refs/m16/out/overhead_crane.glb` | PASS | sha256 一致 |

### 4.7 `.gitignore` 守门

- `已忽略 .scratch/` → **PASS**

### 4.8 缺失项汇总（FAIL）

无。

## 5. D. 路径残留检查（docs/GDD-refs/smy1jjz8j → docs/g0a-refs）

- 扫描文本文件：164 个（docs/GDD、docs/GDD-assets 递归文本；docs/g0a-refs 顶层成员文件）
- `docs/GDD-refs/smy1jjz8j` 命中：**0**（要求 0）
- 全局兜底（`docs/` 全目录文本 + 根 `README.md`）命中：**0**（要求 0）
- 目录检查：`docs/GDD-refs/smy1jjz8j` 存在 = False（要求 False）；`docs/g0a-refs` 存在 = True（要求 True）
- 自身豁免：`docs/GDD/check-consistency.py` 与 `docs/GDD/CONSISTENCY-REPORT.md` 因检测器/报告文本必须引用该路径字面量，不计入残留命中（目录存在性仍检查）
- 信息（不计 FAIL）：`.ultramath/smy1jjz8j/` 历史原始归档路径仍在 29 个文件中出现 82 处（第三轮成员原始工作目录引用，非本次迁移路径 `docs/GDD-refs/smy1jjz8j`）

未发现残留路径。

## 6. 结论与复跑

- **总判定：PASS**
- 复跑：`python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md`（在仓库根执行；退出码 0=PASS，1=FAIL）
- 本扫描只读；不修改 src/、历史章节、docs/g0a-refs 或 docs/GDD-refs。

### 附：扫描的 Markdown 文件清单

- `docs/GDD-assets/INTEGRATION.md`
- `docs/GDD-assets/README.md`
- `docs/GDD/01-high-concept.md`
- `docs/GDD/02-living-storm.md`
- `docs/GDD/03-city-pulse.md`
- `docs/GDD/04-task-contract-engine.md`
- `docs/GDD/05-missions-36.md`
- `docs/GDD/06-world-map.md`
- `docs/GDD/07-narrative.md`
- `docs/GDD/08-rig-lab.md`
- `docs/GDD/09-new-mechanics.md`
- `docs/GDD/10-ui-ux.md`
- `docs/GDD/11-audio.md`
- `docs/GDD/12-art-pipeline.md`
- `docs/GDD/13-content-volume.md`
- `docs/GDD/14-tooling-qa-telemetry.md`
- `docs/GDD/15-risk-gates-redteam.md`
- `docs/GDD/16-slice-15min.md`
- `docs/GDD/17-tech-architecture.md`
- `docs/GDD/BACKLOG.md`
- `docs/GDD/CONSISTENCY-REPORT.md`
- `docs/GDD/FONTS-FIX.md`
- `docs/GDD/G0-A-PACK.md`
- `docs/GDD/GATES.md`
- `docs/GDD/GIT-PUSH-PLAN.md`
- `docs/GDD/PUSH-MANIFEST.md`
- `docs/GDD/README.md`
- `docs/GDD/SLICE-GUARDRAILS.md`
- `docs/GDD/SLICE-PLAN.md`
- `docs/GDD/W0-CLAIM-AUDIT.md`
- `docs/GDD/W0-DECISIONS.md`
- `docs/GDD/WRAP-UP.md`
- `docs/GDD/canon/W1-PATCH-KIT.md`
- `docs/GDD/canon/asset-code-verify.md`
- `docs/GDD/canon/asset-integration.md`
- `docs/GDD/canon/firstNightData.patch.md`
- `docs/GDD/canon/slice-spec-v2.md`
- `docs/GDD/canon/world-map-v2.md`
- `docs/g0a-refs/m1/REPORT.md`
- `docs/g0a-refs/m10/REPORT.md`
- `docs/g0a-refs/m11/REPORT.md`
- `docs/g0a-refs/m12/REPORT.md`
- `docs/g0a-refs/m13/REPORT.md`
- `docs/g0a-refs/m14/REPORT.md`
- `docs/g0a-refs/m15/REPORT.md`
- `docs/g0a-refs/m16/REPORT.md`
- `docs/g0a-refs/m2/REPORT.md`
- `docs/g0a-refs/m3/REPORT.md`
- `docs/g0a-refs/m4/REPORT.md`
- `docs/g0a-refs/m5/REPORT.md`
- `docs/g0a-refs/m6/REPORT.md`
- `docs/g0a-refs/m7/REPORT.md`
- `docs/g0a-refs/m8/REPORT.md`
- `docs/g0a-refs/m8/interface-table.md`
- `docs/g0a-refs/m9/REPORT.md`

