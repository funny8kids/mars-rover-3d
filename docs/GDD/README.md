# RED STARBASE · 赤星基地 / 余晖行动 — 3A 路线 GDD 与 15 分钟垂直切片

> 基线：v1.4.0 候选版（commit `fe0115e`）· 合成日期 2026-12-24
> 来源：三轮 Ultramath 蜂群（`smy1hbekp` 8 人 → 4 份验收；`smy1hm2bk` 16 人 → 14 份验收 + 1 份交付未及提交 + 1 份无报告；`smy1jjz8j` 16 人 → **16/16 验收**，G0-a 精工包见 [G0-A-PACK.md](G0-A-PACK.md)），以及协调者对每条数字与脚本的复核。所有报告只读仓库，未改动 `src/ public/ docs/ tools/`。
> 本目录是可施工的 GDD 全稿（01–15）、15 分钟切片实施规格（16）、合并后的切片计划与 Backlog（[SLICE-PLAN.md](SLICE-PLAN.md) / [BACKLOG.md](BACKLOG.md)）。可复跑的参考实现与数据全部归档在 [`docs/GDD-refs/`](../GDD-refs/)。

---

## 0. 一页结论

**定位裁决（m16 红队，协调者采纳）：`3A 方向 · 2AA 执行 · 切片先行`。**

- **不说“3A 体量”**：真实 3A 是 100,000–300,000 人日，本作 21 天模型的 963 人日只占 0.5%。对外可以说“3A 级呈现 / 系统骨架”，不能说“3A 体量”。
- **1.0 默认盘 = P2AA**：3 幕 × 3 天（9 班）；主线 4–6 h / 总量 10–15 h；3 城区 ≤1.5 km²；3 车 × 4 槽；3 个量表；8 角色；3 条居民线；12 个手写任务；60–80 条合同规则；1 个新机制；2 个结局；8–12 FTE × 18–24 个月，$3–8M，定价 $19.99–24.99。
- **P3A 目标盘**（m5/m8/m12/m14 的完整设计，保留为 G2 之后才可启动的上限）：21 班（3 幕 × 7 天）+ 5 书挡；主线 525 min（8.75 h）/ 总量 24.88 h；3 km²、131 锚点、150 合同、54,292 CJK；963 人日 = 6.4 FTE × 40 周；$24.99。只有在 G2 之后、且追加到 60–120 FTE × 30–42 个月（$100M+）才启动。
- **第一硬门是 G0**：15 分钟垂直切片，Sol 388《风墙》。切片不证明四支柱，也不证明 21 天；它只证明“新动词值得做成一款游戏”和“这支队伍能把 1.4 的素材做成立体品质的一段”（[SLICE-GUARDRAILS.md](SLICE-GUARDRAILS.md)）。

### 两根柱子的答案（用户最看重的）

- **内容体量**：m5 把“8–10 h 主线 / 20–30 h 总量”落成可核算的日历——1 班 = 1 个叙事 Sol = 1200 s，1 班 21 min = 17 min 在野 + 4 min 场外（R/B/H/P/W/C/X/T/L/M）；21 班 + 5 个书挡 84 min → 主线 **525 min = 8.75 h**，侧内容 967.8 min → **总量 24.88 h**；手写占比 **19.1% 总量 / 43.0% 主线**；131 个锚点在 3 km²；150 条合同规则（12 家族 × ≥15 变体）；15 条计时路线、8 货运 + 8 站夜班、16 次救援、24 地标、60 张 City Pulse 事件卡、6 条居民线、5 车/40 模块/24 涂装、21 封信；**54,292 CJK + 等量英文**；写作 27 pd，内容包 267 pd；定价锚点 $24.99。
- **玩法创新**：四支柱 + 5 个候选机制（m9）——**City Pulse**（5 量表、7 城区 5 态、12 故障链）、**Living Storm**（≤3 个移动单体、预报误差、电气、8 类事件）、**Rig Lab**（5 车 × 9 槽 × 27 件 + 磨损/故障 + 合同门槛）、**Radio-Letters**（4 频道、77 集 50.8 min、18 角色、5 选择 3 结局）；外加 **Tether 绞盘**（拖 420 kg 从 18.05→10.28 m/s）、**Eye 风暴眼**（dwell 8.0 s）、**Bearings 测向**（60° 三测中位 2.77 m）、**Riders 载客信任**、**Strand 滞留者**（1.0 永不联网）。切片只取最小交集：City Pulse 即时版 + 风暴预报 + 1 趟送货 + 1 次救援 + 2 选 1 整备 + 6 段 canon 电台。

### 切片排期（协调者裁决，详见 [SLICE-PLAN.md](SLICE-PLAN.md)）

- 各章切片范围内的自估直接加总 ≈ **103 pd**（m1 15.5 + m2 11 + m4 15 + m10 15.5 + m14 15 + m11 12 + m15 10 + m7 9.25），再加存量 P0 修复/WP 约 10–14 pd；去重后按 **≈ 110 pd = 5 人 × 6 周** 排期（含 15–20% 缓冲）——**不是 1 个程序 2 周能做出的整包成品**。
- 因此分两段：**G0-a（W0–W2/W3 硬门，≈ 52–56 pd，4 人 × 3 周或 5 人 × 2 周压满）** 按 m16 护栏最小集：m1 beat sheet（15.5）+ m2 City Pulse P0（11）+ m10 UI 子集（8）+ m15 Q01–Q05（7.5）+ 存量 P0/WP（10），复用 1.4 HUD/资产，不做新美术/配音/Rig Lab 屏；**G0-b（W3–W6 呈现版，≈ 61 pd，4 人 × 4 周）** 再加 m14 美术 15 pd、m11 音频 12 pd、m4 Rig 预览 15 pd、m10 完整切片 UI（余下 7.5 pd）、m7 切片 12 规则 9.25 pd、m15 E2E 2.5 pd，第 6 周末过 G1（第一幕 90–120 min）。若硬按 m16 的“第 2 周末 G0”，必须按 [SLICE-PLAN.md](SLICE-PLAN.md) §9 先砍 P2 + P1 的 5–8 项到 10–12 分钟版（方案 B）。
- 预算与 Gate 已预注册：[GATES.md](GATES.md)（G0 10 条 hard、G1 7 条、G2 6 条、G3 5 条、G4 6 条），不过 Gate 的处置与回落写死在 m16 §7 与 GATES.md 末尾。

---

## 1. 章节目录

| # | 文件 | 内容 | 来源 / 验收 |
|---|---|---|---|
| 01 | [01-high-concept.md](01-high-concept.md) | 高概念与 USP：pitch、30 秒电梯、三根体验支柱 A/B/C、15 条可测承诺 A1–A5/B1–B5/C1–C5、P1–P10、12 个玩家幻想、6×11 差异矩阵、3A 操作定义 L1–L5 与 12 条“不做”、3 personas、Gate C0–C3、12 条反方与 kill 标准 | m3 · 已验收（`verify_claims.py` 110/110 PASS） |
| 02 | [02-living-storm.md](02-living-storm.md) | Living Storm：在现有 576 行 `StormField` 上加宏风暴 `StormSystem`（≤3 单体、5 Hz 固定步、ODE、预报误差 σ_eta/σ_bearing/σ_I、20k MC 读数、8 类事件、4 个新合同模板、5 条反挫败规则、切片 P0 8 pd / 全量 38 pd） | m6 · 已验收（`storm_sim.py` rc=0） |
| 03 | [03-city-pulse.md](03-city-pulse.md) | City Pulse：电/水/氧/热/信任五量表显式公式与常量、4 Hz 步进、`k=300/dayLength` 归一化、merit-order 限电、7 城区 5 态、EV-01..12、Sol 结算、存档 schema、ASCII 线框、切片 P0 11 pd / P1 10 / P2 8 | m2 · 已验收（`citypulse_ref.py` 输出逐字节一致） |
| 04 | [04-task-contract-engine.md](04-task-contract-engine.md) | 任务与合同生成引擎：10 动词 × 9 目标 × 12 修饰 × 11 声线 → 489 条规则、150 骨架、58 简报模板、84-Sol 模拟（252 offer、176 规则、重复 18.5%、cooldown 0）、奖励公式与通胀修复、切片 9.25 pd / 1.0 80.5 pd | m7 · 已验收（`tce_ref.py` rc=0、`rules-489.csv`） |
| 05 | [05-missions-36.md](05-missions-36.md) | 36 个手写故事任务全文（3 幕 × 排程 `[1,2,1,2,1,2,3]`、奖励 32,185 PT、trust 49），与 04 配套 | m7 · 已验收 |
| 06 | [06-world-map.md](06-world-map.md) | 世界地图“一核·六瓣·三荒”：半径 1140 m、**4.083 km²**、7 城区、3 生物群系、6 室内 hub、20 地标、21.12 km 道路、雾改 0.00475→0.00085、256 m 流式分块、旧图兼容（3 地标让位、ZONES 不改）、Phase 0/1/2 = 105 pd | m12 · 已验收（`verify_plan.py`/`verify_plan2.py`/`final_metrics.py` rc=0） |
| 07 | [07-narrative.md](07-narrative.md) | 叙事：前传周 Sol 387–407、18 角色、21 班、77 集电台 50.8 min、6 居民线、5 选择 K1–K5、8 payload、3 结局、21 日志、12 记忆；无 3D 角色动画的演出方案；~44,084 CJK + 31.4k EN；60 pd；切片 Sol 388 7.5–8 pd | m8 · 已验收（`build_data.py` rc=0、`narrative-data.json`） |
| 08 | [08-rig-lab.md](08-rig-lab.md) | Rig Lab：5 车（RD-06/T-8/KS-2/M-2/B-7）× 9 槽 × 27 件；`RigSpec` 公式替换物理 8 个三目；磨损/9 故障/维修；单一钱包与 3 处通胀修复；G1–G8 门槛；存档 `rsb.riglab.v1`；切片预览版 P0 3.5 + P1 11.5 pd | m4 · 已验收（`verify_riglab.py` 全 PASS，794,880 组合、目录 44,400 PT） |
| 09 | [09-new-mechanics.md](09-new-mechanics.md) | 新机制深挖：M1 Tether、M2 Eye、M3 Bearings（最高优先、最后才砍）、M4 Riders、M5 Strand；公式/验证结果、接入点、成本 69 pd（含缓冲 84）、切片 11 pd（+M4-lite 4）、砍单顺序与耦合矩阵 | m9 · 已验收（`ref/verify.py` rc=0） |
| 10 | [10-ui-ux.md](10-ui-ux.md) | UI/UX：1.4 HUD 实测审计（死代码、对比度、色弱 ΔE、HUD 预算超 5%）、呼吸式 HUD、4 个新屏 + 地图 v2、完整手柄映射、8 步上手（4 强制）、12 px 下限、`PulseView` 契约、切片 UI 15.5 pd / 6 周 22 / 12 周 59.5 | m10 · 已验收（`verify_ui_numeric.py` rc=0） |
| 11 | [11-audio.md](11-audio.md) | 音频：1.4 实测审计（2 首 100/48 s + 8.36 MB + 响度）、4 频道、12 cue/17.8 min/62.7 stem-min 的 8 态配乐机、24 事件、77 集 50.83 min、混音总线与响度目标、工具链对比、100 pd（切片 12 / Act1 29 / Act2–3 59）、出厂 ≈101 MB | m11 · **交付完整但成员在提交前耗尽预算（abandoned）**；协调者复跑 `audio_state_ref.py --check` 通过、`--trace` 与 `slice_trace.txt` 一致、`build_spec.py` rc=0，按可用材料收录，未经正式验收 |
| 12 | [12-art-pipeline.md](12-art-pipeline.md) | 美术与生产管线：1.4 实测（41 个已加载 GLB = 81.81 MB / 933,679 tris；1080p hi 2,265 draw → 47.1 fps；18/41 超预算）、永恒黄昏风格规范、6 目标帧 F1–F6、LOD/HLOD/图集/KTX2/实例化、1.0 预算 231 资产 / 1.379M tris / 192 MB / std 1,100·hi 1,900·ultra 2,600 draw、489.4 pd（2A 回落 180）、切片 15 pd | m14 · 已验收（`glb_art_audit.py` rc=0；`art_budget_check.py` 23/41 通过、18 超预算，符合审计预期） |
| 13 | [13-content-volume.md](13-content-volume.md) | 内容体量数学：21 班日历、主线 525 min / 总 24.88 h、手写 19.1%/43.0%、131 锚点、150 合同、54,292 CJK、267 pd 内容包、963 pd 总盘、11 条闸门、定价分析、注水检测阈值 | m5 · 已验收（`content_model.py` rc=0，11 gates PASS） |
| 14 | [14-tooling-qa-telemetry.md](14-tooling-qa-telemetry.md) | 内容生产与 QA/遥测：`src/content/` 单一数据源 + E001–E012 校验器、i18n 门禁（20 缺键 + 4 重复）、确定性快照 21×3、14 key 存档注册表、24 套 QA 矩阵（F/E/P/R/T）、34 个遥测事件、Backlog 26 项 54.5 pd | m15 · 已验收（`validate_content.py --selftest` 16/16 PASS、`baseline_audit.py` rc=0） |
| 15 | [15-risk-gates-redteam.md](15-risk-gates-redteam.md) | 红队：30 条风险登记册 + 热图、4 级回落（P3A / P2AA / P1.5 / P-stop）、P0/P1/P2/X 砍单、15 个缓解工作包 WP-01..15（70–120 pd）、G0–G4 预注册判据、注水检测 9 指标、§11 冲突裁决 | m16 · 已验收（`metrics_collect.py` rc=0、`risk_data.py`/`gate_data.py` 可重建 CSV/JSON/热图） |
| 16 | [16-slice-15min.md](16-slice-15min.md) | 15 分钟切片《SOL 388 · 风墙》实施规格：逐分钟 beat sheet、四街区选取、风暴 `arm(90, -π/4)` 时间线（**以 B3 修正为准：front→calm 125.57 s、peak 8:02**）、City Pulse 黄金表、Rig 2 选 1、救援/派送/吹扫、S-01..S-20 = 15.5 pd、8 盲测问题与阈值、11 条风险 | m1 · 已验收（风暴相位已被 B3 修正，见 [G0-A-PACK.md](G0-A-PACK.md) §3） |
| — | [GATES.md](GATES.md) / [SLICE-GUARDRAILS.md](SLICE-GUARDRAILS.md) | G0–G4 共 35 条判据；切片硬边界、8 问、停止规则 | m16 · 已验收 |
| — | [SLICE-PLAN.md](SLICE-PLAN.md) | **协调者合并的切片计划**：G0-a/G0-b 两段、范围取舍、工作流并行、预算、验收与 2 周排期 | 合成 |
| — | [BACKLOG.md](BACKLOG.md) | **协调者合并的 P0/P1/P2 Backlog**：存量修复 → G0-a → G0-b → G1/G2/G3，逐项人日与来源 | 合成 |

参考实现、数据表、校验脚本与实测输出：`docs/GDD-refs/<m>/`（子目录名对应成员号；与 `.ultramath/smy1hm2bk/<m>/` 内容相同，但放在 `docs/` 下与仓库的相对深度一致，脚本里的 `parents[3]` 直接指向仓库根）。**各章正文中出现的 `.ultramath/smy1hm2bk/<m>/...` 路径，内容已原样归档在 `docs/GDD-refs/<m>/`。** 上一轮的已验收报告（`smy1hbekp` m1/m2/m4/m8）与 m3 草稿归档在 `docs/GDD-refs/smy1hbekp/`（m6 只保留 32 KB 的 `comps.json` 竞品数据，供 m3/m5 定价脚本复跑；脚本已加本地 `comps.json` 回退）。

---

## 2. 协调者裁决（冲突与口径）

写作过程中各方向独立估计，冲突逐条裁决如下；后续引用一律以本表为准。

| # | 冲突/问题 | 裁决 | 依据 |
|---|---|---|---|
| A1 | “3A 体量” vs 可行预算 | 对外 **`3A 方向 · 2AA 执行 · 切片先行`**；1.0 默认 P2AA；21 天/P3A 模型保留为 G2 后选项 | m16 §0/§5/§7，m5 963 pd = 0.5% 真实 3A |
| A2 | 手写占比：m8 19.2% vs m5 43.0% 主线 | **20/80 是总量口径**；对外与 Gate 用 m5：**19.1% 总量 / 43.0% 主线**；m8 的 19.2% 改称“总量手写比例” | m16 §11 裁决 |
| A3 | 风暴“已经会动” | 1.4.0 的 `StormField`（576 行）已是 5 相位移动沙墙；Living Storm 的增量是**多单体宏风暴 + 预报误差 + 电气 + 新合同**，不是“让风暴动起来” | m6 §1；`src/world/storm.js` |
| A4 | radar/tutorial 是否恢复 | **不恢复**；`src/ui/tutorial.js`（353 行）与 `src/ui/radar.js`（168 行）自 `fe0115e` 起成孤儿模块（`2a17b7c` 尚有 import）；用 m10 的 `onboarding.js` 8 步取代 tutorial | m10 §1、m15、m16 |
| A5 | 叙事 canon 与切片占位名 | 采用 m8：前传周 **Sol 387–407**，1.4 主线 = Sol 407 发射日，6 封信 Sol 401–406 原文/坐标不动，切片 = **Sol 388《风墙》**；m1 的“阿岚 / K-01”等占位名在合并时按 m8 角色表替换（不影响逻辑） | m8 `narrative-data.json`；m1 §D |
| A6 | 切片 `dayLength` | 切片回归默认 **300 s**（1 周期 = 一张班次卡），战役 canon **1200 s**；`k = 300/dayLength` 统一缩放所有 /s 速率与 `BANK_CAP=420/k`，两口径同分 | m2 §3.13/§8.1、m8 |
| A7 | 切片是否做 Rig Lab | **G0-a 不做新 Rig 屏**：用 m1 的“值班整备 2 选 1”，只改 1.4 已有 `perks.motor` / NAV 修正；m4 的 9 槽预览 + 3 件可购 + 磨损/维修（3.5 pd P0）放 **G0-b** | m10 §7.1“切片仍用现有车库”、m16 护栏、m1 §3、m4 §2 |
| A8 | 切片存档是否写 `rsb.sol.v2` | **不写**。G0-a 的 City Pulse 切片态只写 1 个新 key `rsb.slice.v1`（带迁移 + 4 份 fixture）；m2 的“可选 `pulse` 字段 + `rsb.pulse.log.v1`”是 1.0 设计，随统一 envelope（WP-03）落地时才进 `rsb.sol.v2` | m16 护栏“不得改 rsb.sol.v2 结构”优先于 m2 §8.1 的 fixture 写法 |
| A9 | 切片音频是否加 `#radio-sub` / VO | **不加**。P0 只用现有 `#toast` + `_chime` + 底噪，`audio:null` 回退；6 段 168 s VO 与 `#radio-sub` 都放 6 周线 | m11 §8.1、m10 §7.1 |
| A10 | 新系统数 ≤2 | 计数：**City Pulse（1）+ 风暴预报（1）= 2**；送货/救援/并网/吹扫都是 1.4 已有系统，不算新系统；Rig 2 选 1 只读现有 `expedition` perks | m16 护栏、m1 §3 |
| A11 | 货币与通胀 | 单一钱包 `contractState.credits`（复用，不新建货币）；合同奖励用 m7 公式（`sol` 封顶 5 + Act ×1.0/1.1/1.2 + 仅 PB 一次性发奖），堵住 `contracts.js:76` 的 `+18×sol` 无上限（20 h 风暴合同 5,080 PT = 6.68×）与夜班 1:1 兑钱（114k PT/h）；Rig Lab 目录 44,400 + 维修 ~9,000 = 53,400 PT sink，主线 16,900 PT = 38.1% | m4 §1.5/§5、m7 §8、m5 §1.13 |
| A12 | 地图规模何时做 | 3A 4.083 km²（m12）只在 **G2 通过 + WP-09 3 km² 流式 spike 成功**后启动；2AA 默认 3 城区 ≤1.5 km²（m16）。若坚持 5–7 城区 1.0，需 3–6 个月技术前置 | m16 §3/§7/§11、m12 §6 |
| A13 | 定价 | P3A（24.88 h）锚 **$24.99**；P2AA（主线 4–6 h / 总量 10–15 h）**$19.99–24.99**（4–6 h 主线区间 $14.99–19.99 为下限）；P1.5 EA 回落 $9.99–14.99 | m5 §9、m16 G4-5/§7 |
| A14 | 3A 美术/音频的“现状修正” | 采用实测口径：1.4 已加载 41 个根 GLB = 81.81 MB / 933,679 tris；两首配乐 100.000 s + 48.000 s（不是“各 176 s”，176 s 是 `public/audio/flight-*.ogg`）；音频总量 8.36 MB（不是 2.4 MB） | m14 §1、m11 §1 |

---

## 3. 存量 P0（切片开工前必须修，与 3A 内容无关）

这些是上一轮审计（`smy1hbekp` m1/m2/m4/m8）与 m15/m16 复核实过、当前 1.4.0 仓库里真实存在的缺陷；不修就会在 G0 的 claim audit / 回归 / 盲测里直接爆。

| # | 问题 | 证据 | 修法 / 归属 |
|---|---|---|---|
| P0-1 | **字体子集缺 333 个汉字**，界面会出现系统字面（如 余晖/夜班/赤峡/搜救/极光 等） | `python3 tools/build_fonts.py --check` rc=1（本次复核 rc=1，1051 个非 ASCII 字符来自 70 个文件） | 重跑字体子集构建并加进 CI；m15 i18n 门 |
| P0-2 | **IP 风险**：Roadster/Starman 彩蛋、`Optimus 作业机器人`、Starship/Flight 5 作为卖点；Store-copy 无 SpaceX/Tesla 免责声明 | `src/world/props.js:2261, 2299, 2483–2492`；`tools/blender/build_roadster.py`；`docs/Store-copy.md` | 改名/去品牌化或拿授权；Store-copy 加免责声明与 System Requirements；WP-13 资产许可台账 |
| P0-3 | **Store-copy 与构建不一致**：文案说“七套涂装 / 三条计时路线”，代码是 8 套涂装 / 4 条路线；`docs/VERIFICATION.md` 1.4.0 验证表漏掉 5 个新模式；在线 demo 标题是旧名 | `docs/Store-copy.md:24,30`；`src/vehicle/livery.js`（8 palettes）；4 条计时路线 = `src/expedition.js:50–54` 三条 + `src/frontier.js:28` 赤峡环线 | WP-01 claim audit；文案改成构建里可触发的条目 |
| P0-4 | **合同存档双写**：`main.js:531` 把 contracts 写进 `rsb.sol.v2`，`:540` restore 又覆盖回 `rsb.contracts.v2`；`contracts.js:82` 版本不匹配直接 reset | `src/main.js:531,540`；`src/contracts.js:82`；m15 `save_registry.csv`（14 个 key 只有 5 个有版本） | WP-03 统一 envelope + 14 key 注册表 + 4 fixture；单一写入 owner |
| P0-5 | **非确定性/坏随机**：`contracts.js:69` 用 `.sort(()=>rnd()-.5)` 洗牌 | `src/contracts.js:69` | Fisher–Yates + 种子 PRNG + 21×3 黄金快照（m15 Q03） |
| P0-6 | **i18n 缺键**：20 个 `t()` 字面量缺英文（19 个在死文件 `tutorial.js`，1 个 `chart.js:507` 的“当前路线”）；4 个 EN 重复 key | `src/i18n.js`；m15 `baseline.json` | m15 Q02：删死文件 + 补键 + i18n 门（allowlist 只减不增） |
| P0-7 | **死代码/静默删除**：`src/ui/tutorial.js` 353 行、`src/ui/radar.js` 168 行、4 个孤儿模块共 1,059 行（src 的 4.5%） | m10 §1、m15、`git show fe0115e:src/main.js` 无 import | 切片前删除或接入；m10 `onboarding.js` 取代 tutorial |
| P0-8 | **首屏/菜单**：标题页点“接受”在 `started=false` 时只 `shell.close()` 无反馈；主菜单 11 个按钮（留 0.8 个按钮空间）；默认窗口 1440×900 大于 Deck 1280×800 | m8 审计、m10 §1、shell.js:65–144 | m10 §4.1 菜单收敛；切片不做“继续/新游戏”独立入口 |
| P0-9 | **HUD 与可读性**：Afterglow 静息 HUD 名义盒 4.94–7.18%（>5% 预算）；11 px 字号；对比度 `#8a7a63` 4.29 / `#8d7a63` 4.33 / `#7f7159` 3.75；色弱 ΔE ok/warn protan 3.0、site.N/bay.B deutan 0.1 | m10 §1/§2、`verify_ui_numeric.py` | m10 呼吸式 HUD（2.94–3.75%）、12 px 下限、4 重编码 + CVD 模式 |
| P0-10 | **输入**：手柄只覆盖驾驶 6 个量（`input.js:14–30`），菜单/暂停/地图/任务板无手柄路径；触屏无 XX | m8 §3、m10 §5 | m10 §5 完整映射（G0-b 起）；切片只键盘+鼠标，触屏/手柄做回归 |
| P0-11 | **经济通胀**：`contracts.js:76` `reward + sol*18` 无上限；`credits` 无消费点；夜班 128 s 3,799 分按 1:1 兑钱 = 114k PT/h | m4 §1.5、m7 §8、老 swarm m4 | A11 的单一钱包 + 封顶 + m4 Rig sink |
| P0-12 | **性能/资产**：已加载 933,679 tris；无 LOD（除石块 `terrain.js:1524`）、无实例化、无 KTX2/DRACO；1080p hi 2,265 draw → 47.1 fps；18/41 资产超预算（`overhead_crane` 89,964 tris + 25.2 MB 纹理等）；`main.js` 5,185 行（`update(dt)` 602 行）；10 个根 GLB 从未加载（4.98 MB / 156,640 tris）、74/91 Kenney 未用 | m14 §1、m16 R04/R11 | 切片只对新增资产硬闸（存量 6 周豁免）；WP-02 拆 main.js；WP-08 性能门；WP-09 3 km² spike |
| P0-13 | **工程流程**：无 `.github`/CI、无 `release/`/`dist/`、Steamworks = 0、`rcedit` 已弃用、无 EULA/Privacy/CSP/签名、无真人盲测 | m16 §1、老 swarm m8 | WP-04 CI 最小门；WP-05 盲测协议；WP-13 合规台账；G4-3 |

---

## 4. 指标速查

| 领域 | 1.4.0 现状（实测） | 切片 G0 目标 | 1.0 默认 P2AA | P3A 上限（G2 后） |
|---|---|---|---|---|
| 主线时长 | 首通约 60–100 min（自动通关仅 280 s，含 176 s 影片 ⇒ 纯可玩 ~104 s） | 盲测中位 12–18 min | 4–6 h | 525 min（8.75 h） |
| 总量 | ~1.5 h | 15 min | 10–15 h | 24.88 h |
| 地图 | 0.1786 km²（246 m 圆盘） | 不扩（RIM 240） | 3 城区 ≤1.5 km² | 4.083 km² / 7 城区 |
| 车 | 2（RD-06/T-8） | 2（仅整备 2 选 1） | 3 车 × 4 槽 | 5 车 × 9 槽 × 27 件 |
| 量表 | 六区并网 + 电量/积尘 | 5 量表即时版（4 类玩家杠杆，City Pulse lite） | 3 量表 | 5 量表 + 7 城区 |
| 合同 | 4 模板（重复 98.4%，最高 63×） | 1 趟手写送货 + 1 次救援 | 60–80 规则 | 489 规则 / 150 骨架 / 36 手写 |
| 角色/电台 | 6 封信 ~322 CJK | 6 段 canon 台词（168 s） | 8 角色 / 3 居民线 | 18 角色 / 77 集 50.8 min |
| 文本 | 4,742–8,561 CJK（口径不同） | ~1,300–1,600 CJK 新增 | 按 12 手写任务 | 54,292 CJK + 等量英文 |
| 美术 | 81.81 MB / 933,679 tris / 47.1 fps hi | 复用 85%，新增/改造 8 项 15 pd | 2AA 回落 180 pd | 489.4 pd / 231 资产 / 192 MB |
| 音频 | 8.36 MB / 2 首（100+48 s） | P0 无 VO，8 态机 + 6 段文本 | — | 12 cue / 77 集 / ≈101 MB / 100 pd |
| 团队/预算 | 1 人 + Qoder，10 天 282 commits | G0-a 52–56 pd（4 人×3 周或 5 人×2 周）；整包 110 pd = 5 人×6 周 | 8–12 FTE × 18–24 月，$3–8M | 6.4 FTE × 40 周（内容 963 pd）+ 3A 追加 $100M+ |
| 定价 | — | — | $19.99–24.99 | $24.99 |

---

## 5. 复跑验证

以下命令本次均已实际执行通过（工作目录为仓库根；`refs` 即 `docs/GDD-refs/`）：

```bash
cd docs/GDD-refs/m2  && python3 citypulse_ref.py | diff - citypulse_ref_output.txt   # 与存档输出逐字节一致
cd docs/GDD-refs/m3  && python3 verify_claims.py                                      # 110/110 PASS
cd docs/GDD-refs/m4  && python3 verify_riglab.py                                      # 全 PASS
cd docs/GDD-refs/m5  && python3 content_model.py                                      # 11 gates PASS
cd docs/GDD-refs/m6  && python3 storm_sim.py                                          # rc=0，20k MC
cd docs/GDD-refs/m7  && python3 work/tce_ref.py                                       # rc=0（必须从 m7/ 跑）
cd docs/GDD-refs/m8  && python3 build_data.py                                         # 重建 narrative-data.json
cd docs/GDD-refs/m9/ref && python3 verify.py                                          # rc=0
cd docs/GDD-refs/m10 && python3 verify_ui_numeric.py                                  # rc=0
cd docs/GDD-refs/m11 && python3 audio_state_ref.py --check && python3 audio_state_ref.py --trace | diff - slice_trace.txt
cd docs/GDD-refs/m12 && python3 verify_plan.py && python3 verify_plan2.py && python3 final_metrics.py
cd docs/GDD-refs/m14 && python3 glb_art_audit.py                                      # rc=0；art_budget_check.py 预期 rc=1（23/41 过、18 超预算）
cd docs/GDD-refs/m15 && python3 baseline_audit.py && python3 prototype/validate_content.py --selftest   # 16/16
cd docs/GDD-refs/m16 && python3 metrics_collect.py && python3 risk_data.py && python3 gate_data.py
cd docs/GDD-refs/m1  && python3 verify_slice.py | diff - verify_output.txt
```

`python3 tools/build_fonts.py --check` 当前 **rc=1**（P0-1，存量问题，非本 GDD 引入）。

---

## 6. 验收状态与未验证项

**第二轮蜂群（`smy1hm2bk`，16 人，deepseek-v4.1-flash，reasoning max，150 步，240 min）——已结束，状态 solved**
- **已验收 14 份**：m3（高概念）、m6（Living Storm）、m2（City Pulse）、m7（合同引擎 + 36 任务）、m12（世界地图）、m8（叙事）、m4（Rig Lab）、m9（新机制）、m10（UI/UX）、m14（美术）、m5（内容体量）、m15（工具链）、m16（红队）、m1（15 分钟切片）。
- **m11（音频）**：文件完整且协调者复跑通过，但成员在提交报告前耗尽步数/时间（状态 `abandoned`），**未走正式验收**；引用其数字时按“可用但未验收”对待。
- **m13（技术架构与性能预算）**：第二轮缺席，**第三轮 B1 已补齐并验收** → [17-tech-architecture.md](17-tech-architecture.md)；结论：切片不换引擎，1.0 不换引擎但需 World Kernel；WP-09 的 3 km² spike（25 pd）仍须在 G2 前实跑。
- **上一轮蜂群（`smy1hbekp`，8 人）**：已验收 4 份（m2 城市扩展与时间预算、m1 证据审计、m8 Steam 商业门槛、m4 经济与产能）；m3 的 D2′ 平衡审计有完整草稿与抽查证据（`docs` 旧交付未改）；m5/m6/m7 无可用正式报告。

**统一未验证项（写入任何对外材料前必须保留）**
1. 本 VM 无 `node` / `node_modules` / Chromium / Blender：**没有运行游戏、CDP、构建或真实帧率测量**。所有运行时数字来自 `docs/Afterglow-release.md`、`docs/VERIFICATION.md` 或各报告的 Python 参考实现（它们复算了公式/数值，但没跑 JS 引擎）。
2. 没有真人盲测；G0 的 8 问阈值是预注册标准，尚未采集。
3. 所有人日为估算，不是实测速率；m5 的 963 pd 基于“AI 辅助 5.51 min/人周 × 1.06 外推”，m16 明确建议再加 WP-01..15 的 70–120 pd 与 1.3–1.8× 协作/缓冲 → Lean 2AA 1,350–1,950 pd。
4. 外部价格锚点（音频 §9.2 的 UK Equity、GameSoundCon、FMOD/Wwise 等）来自 2026-12 网页检索，采购前需复核。
5. 所有新资产（3 辆新车、12 视觉族模块、8 个 NPC 替身等）**尚未生成**，只有硬点/三围/预算。

---

## 7. 下一步（建议直接照此开工）

1. **W0 先修存量 P0**：P0-1 字体、P0-2 IP 去品牌化/免责声明、P0-3 文案与构建对齐、P0-4/5/6 存档/随机/i18n、P0-7 删死代码。产出：WP-01 claim audit（1–2 pd）+ WP-03 存档 envelope（3–5 pd）+ WP-04 CI（3–5 pd）+ m15 Q01–Q05。
2. **W1–W2 做 G0-a**：按 [SLICE-PLAN.md](SLICE-PLAN.md) 的 2 周排期跑 m1 beat sheet 的最小可玩版（City Pulse 即时版 + 风暴预报 + 冰芯派送 + K-01 救援 + 2 选 1 整备 + 6 段电台文本），W1 结束前必须有可玩版本；已拍板走**方案 A**：G0 评审在第 3 周末（G0-b W4–W7、G1 第 7 周末），见 [SLICE-PLAN.md](SLICE-PLAN.md) §0，内容为 [GATES.md](GATES.md) 的 G0 10 条 + 8 问盲测。
3. **G0 不过**：按 SLICE-GUARDRAILS §5 只给 2 周纯修复重测，不加功能；二连败 → 转 P1.5 或 P-stop。
4. **G0 过**：W3–W6 做 G0-b 呈现版（m14 15 pd / m11 12 pd / m4 Rig 预览 / m10 完整 UI），第 6 周末过 G1（第一幕 90–120 min），再决定走 P2AA 还是 P3A。
5. 任何对外文案先过 WP-01 claim audit；任何 Gate 结论先跑对应脚本并落 JSON。

---

## 附：第三轮 G0-a 精工包（`smy1jjz8j`，16/16 验收）

- 8 个三维资产实建（A1 室内 hub、A2 NPC 16 件、A3 招牌 atlas、A4 货舱+绞盘、A5 overhead_crane 返工、A6 四件预算返工、A7 KS-2、A8 M-2）＋ 8 个系统模型（B1 技术架构与性能预算、B2 City Pulse、B3 切片风暴、B4 Rig、B5 经济、B6 接口、B7 世界地图、B8 验收 harness）。
- 3 份因贴图文字豆腐块/裁切被退回（m2 A1、m3 A4、m6 A3），返工后逐张放大复核通过；其余 13 份首轮通过。
- 完整验收表、关键数字、权威修正（B3 风暴 5.86 s、R05/R08 等）与 W0 必须裁决的 13 条冲突见 [G0-A-PACK.md](G0-A-PACK.md)；实建 GLB 与预览见 [`docs/GDD-assets/`](../GDD-assets/)；完整报告与参考实现见 `docs/g0a-refs/<m>/`；技术架构章见 [17-tech-architecture.md](17-tech-architecture.md)。
- 结论：切片与 1.0 均保留 Three.js r169 + WebGL2 + Electron 45.2.1；1.0 需新增 World Kernel（256 m 分块流式 + LOD/HLOD + 空间哈希），G2 前必须实跑 3 km² spike（25 pd）；G0-a 最小技术改动 S-01..S-17 = 12.5 pd。

---

## 8. 收工状态（第四轮 W0 收尾，2026-12-24）

> 本节只追加在文末：前 181 行逐字节未动，上文 `docs/GDD/README.md:<行>` 的证据锚点继续有效。第四轮蜂群 `smy1pw9gt`（16 成员）落地：D1–D13 裁决登记、canon 权威页、5 件资产入库、字体 P0-1 修复、一致性扫描、一键 QA 与推送清单；逐条「声明—证据—状态」见 [WRAP-UP.md](WRAP-UP.md)。

### 8.1 三轮总览（+ 第四轮收尾）

| 轮次 | 规模 | 结果 | 归档 / 权威文档 |
|---|---:|---|---|
| `smy1hbekp` | 8 人 | 4 份验收（m2 / m1 / m8 / m4）+ m3 草稿 | `docs/GDD-refs/smy1hbekp/` |
| `smy1hm2bk` | 16 人 | 14 份验收 + 1 份交付未及提交 + 1 份无报告 | `docs/GDD-refs/<m>/`；m13 由第三轮 B1 补齐 → [17-tech-architecture.md](17-tech-architecture.md) |
| `smy1jjz8j` | 16 人 | **16/16 验收**（G0-a 精工包；3 份首轮退回、返工后通过） | `docs/g0a-refs/<m>/`、`docs/GDD-assets/`、[G0-A-PACK.md](G0-A-PACK.md) |
| `smy1pw9gt` | 16 人 | W0 收尾：D1–D13 裁决、canon 权威页、资产入库、字体修复、QA / 一致性 / 推送清单 | [W0-DECISIONS.md](W0-DECISIONS.md)、[WRAP-UP.md](WRAP-UP.md)、[canon/](canon/) |

### 8.2 W0 已裁决（D1–D13）

D1–D13 **全部已裁决、无遗留待裁决项**；逐条原文、精确数值、影响文件 `file:line`、是否需 W1 补丁与验收方式见 [W0-DECISIONS.md](W0-DECISIONS.md)（机读版 [canon/w0-decisions.json](canon/w0-decisions.json)），[G0-A-PACK.md](G0-A-PACK.md) §4 已逐条标注「已裁决（W0-DECISIONS）」。一页摘要：

- **D1 风暴时间线**：以 B3 为唯一权威——watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **125.567 s**；生活舱起尘 7:49.2 / 清尘 8:42.6；观星丘 7:54.8 / 8:46.8；`impactIn` 用 B3 P-STORM（最大误差 0.046 s）；旧 131.41 s / 8:08 / 9:01 / 9:56 / 7:54.5 / 8:48.5 作废。
- **D2 trust 评分**：G0-a 验收夹具锁定 **85.3 / 63.3 / 68.7 / 31.5**；R05 按 B2 账本口径登记 **62.5 / 67.9 / 31.9**（纯算术）与 **62.5 / 67.1 / 29.7**（真实动力学）；W1 统一事件表后重算。
- **D3 并网 6/6**：选「补 launch 使 6/6 可达」——`onlineAtStart = ['hub','launch','motor','comms','industry']`、`links = ['science','habitat']`；不改成 5/5；保留 `onGridComplete()` 的 `!slice` 守卫。
- **D4 `PULSE.states` 顺序**：按 `verify_slice.py:62-68` 重排 **CRITICAL → THRIVING → STEADY → STRAINED**（hold 0/3/3/2）。
- **D5 两套 City Pulse**：采纳 X-04——G0-a 只落 m1 SlicePulse；m2 的 CP-01..07（11.0 pd）移 G0-b W4；排期 **52.0 → 41.0 pd**、缓冲 **48.3%**。
- **D6 Rig 预览 / 钱包**：G0-a 只用 m1 两卡（`motor` / `inertial`），无钱包 / PT / 9 槽屏；m4 的 400 PT + 9 槽预览（15.0 pd）整包留 G0-b。
- **D7 hardStop**：统一 **1080 s（18:00）**；慢档 ≤18:00；`report = 900 s`。
- **D8 PA-102 时长**：`radio.PA-102.dur` **25 → 18**；六段以 `slice.scripts` **168 s** 为准；`slice.voSeconds` 150 → 168。
- **D9 inertial modifier**：`LOADOUTS[1].apply` 必须实现独立 modifier（`NAV.DECAY×0.45`、`LAND_R×1.25`），禁止走 `comms`；G0-b 在 RigSpec 增 `navLandMul`（默认 1.0）。
- **D10 A10 阈值**：选「从 `load > LOSS` 起 ≥1.8×」（不降 1.5×）：motor 1.550 s / inertial 2.850 s = **1.839×**。
- **D11 地图规模**：1.0 默认 2AA——3 城区 ≤1.5 km² → **face ≤ 691.0 m**（精确 690.99 m）；4.083 km² 归 P3A/G2 后；980 m 缩尺用 B7 修复版（C2=310、C3=820、face=980、外环地标 940/910/945/900/945）。
- **D12 c1_angles 漏角**：补 4 个 E/W 连接角（9.87 / 170.13 / 189.87 / 350.13）并重发 §3.4 行驶时间表（6 格高估 16.6–27.7% 修正）；不改原 `final_metrics.py`，修复版为 [canon/final_metrics_fixed.py](canon/final_metrics_fixed.py) 与 [canon/world-map-v2.md](canon/world-map-v2.md)。
- **D13 跳过键**：跳过 = 点击 / E（≥2 s）；Tab 保留给 Pulse 全屏。

### 8.3 资产入库（5 件 drop-in）

- 5 件 GLB 已覆盖写入 `public/assets/`，与候选源逐字节一致（sha256 5/5 相同、`cmp` 5/5 通过）：`astronaut`、`sol_rover`、`starship_stack`、`drum_crate`（源 `docs/g0a-refs/m9/out/`）与 `overhead_crane`（源 `docs/g0a-refs/m16/out/`）。
- 预算闸门 `docs/GDD-refs/m14/art_budget_check.py`：41 件已加载 **PASS 23 → 28**（FAIL 18 → 13）；51 件全库 **PASS 30 → 35**（FAIL 21 → 16）；0 回归。
- 资产库聚合 `docs/GDD-refs/m14/glb_art_audit.py`（已加载 41 件）：81.81 → **72.50 MB**（−9.31 MB）、tris 933,679 → **781,377**（−16.3%）、verts 1,261,367 → **1,087,411**（−13.8%）；材质名 198 → 202。
- 逐件前后哈希 / 字节 / 规模与 parity：[canon/asset-integration.md](canon/asset-integration.md)；候选件台账（46 个 GLB：5 drop-in + 41 待接线）：[`docs/GDD-assets/MANIFEST.json`](../GDD-assets/MANIFEST.json) 与 [`docs/GDD-assets/INTEGRATION.md`](../GDD-assets/INTEGRATION.md)；入库资产与 `src/` 的代码契约核对：[canon/asset-code-verify.md](canon/asset-code-verify.md)（PASS 22 / WARN 3 / INFO 4 / FAIL 0）。
- 注意：`docs/g0a-refs/m13/audit.json`、`docs/GDD-refs/m14/art_budget_current.txt` 等是入库**前**基线快照；入库 / 字体重建 / 本文件追加之后，依赖旧基线的断言会如实报差值（预期，非回归），最终树验收以 [G0-A-PACK.md](G0-A-PACK.md) §7 与 `docs/GDD/WRAP-UP-QA.txt` 为准。

### 8.4 canon 文档（本轮新增权威页）

| 文件 | 内容 | 对应裁决 |
|---|---|---|
| [W0-DECISIONS.md](W0-DECISIONS.md) + [canon/w0-decisions.json](canon/w0-decisions.json) | D1–D13 最终裁决、精确数值 / 口径、影响文件与验收方式（`unresolved: []`） | D1–D13 |
| [canon/slice-spec-v2.md](canon/slice-spec-v2.md) + [canon/slice-spec-v2.json](canon/slice-spec-v2.json) | 切片规格 v2：B3 时间线 / 13 探针 / impactIn、B2 黄金表与 R05 双口径、B4 LOADOUTS、B6 六段 168 s 脚本与角色映射 | D1 / D2 / D4 / D7 / D8 / D10 / D13 |
| [canon/world-map-v2.md](canon/world-map-v2.md) + [canon/world-map-v2.json](canon/world-map-v2.json) + [canon/final_metrics_fixed.py](canon/final_metrics_fixed.py) | 世界地图 v2：§3.4 行驶时间表重算、2AA face ≤691.0 m 与 3 城区坐标、980 m 修复版完整参数 | D11 / D12 |
| [canon/asset-integration.md](canon/asset-integration.md) | 5 件 drop-in 入库记录（哈希、前后字节、审计前后、parity） | — |
| [canon/asset-code-verify.md](canon/asset-code-verify.md) + [canon/verify_asset_code_contracts.py](canon/verify_asset_code_contracts.py) | 入库资产与 `src/` 静态契约核对 | — |
| [canon/W1-PATCH-KIT.md](canon/W1-PATCH-KIT.md) + [canon/firstNightData.patch.md](canon/firstNightData.patch.md) | W1 要落地的精确 patch 文本与不依赖 node 的静态验证 | D1 / D3 / D4 / D7 / D9 等 |

收尾文档：[W0-CLAIM-AUDIT.md](W0-CLAIM-AUDIT.md)（存量 P0 主张审计，字体验收后剩 9 条 P0）、[FONTS-FIX.md](FONTS-FIX.md)（P0-1 字体修复，`--check` rc=0）、[WRAP-UP.md](WRAP-UP.md)（收工总说明）、[PUSH-MANIFEST.md](PUSH-MANIFEST.md) + [GIT-PUSH-PLAN.md](GIT-PUSH-PLAN.md)（提交卫生与推送计划）、[CONSISTENCY-REPORT.md](CONSISTENCY-REPORT.md) + [check-consistency.py](check-consistency.py)（一致性扫描器）；资产台账在 [`docs/GDD-assets/MANIFEST.json`](../GDD-assets/MANIFEST.json)、[`docs/GDD-assets/INTEGRATION.md`](../GDD-assets/INTEGRATION.md) 与 [`docs/GDD-assets/README.md`](../GDD-assets/README.md)。

### 8.5 验证命令（均在仓库根）

```bash
# 一键收尾 QA：按序复跑归档脚本 + 3D 审计 + 全库资产预算 + 字体 + 文档链接 + git status
bash docs/GDD/run-wrapup-checks.sh          # 输出存档 docs/GDD/WRAP-UP-QA.txt

# 关键系统复跑（最终归档路径 docs/g0a-refs/...）
cd docs/g0a-refs/m13 && python3 verify_m13.py
cd docs/g0a-refs/m7  && python3 model/run_golden.py && python3 model/selftest.py
cd docs/g0a-refs/m14 && python3 run_b3.py
cd docs/g0a-refs/m1  && python3 build_golden.py && python3 selftest.py
cd docs/g0a-refs/m5  && python3 econ_model.py --selftest && python3 test_econ.py
cd docs/g0a-refs/m8  && python3 verify_slice_contracts.py && python3 selftest_verifier.py
cd docs/g0a-refs/m15 && python3 verify_world.py && python3 selftest.py
cd docs/g0a-refs/m12 && python3 recompute.py && python3 crosscheck.py && python3 g0_check.py && python3 schedule.py && python3 selftest.py
cd docs/g0a-refs/m9  && python3 scripts/verify_glb.py
python3 docs/GDD-refs/m14/glb_art_audit.py --repo . && python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all   # 51 件 35 PASS / 16 件既有超预算 → 闸门预期 exit 1（0 回归）

# 收尾专项
python3 tools/build_fonts.py --check                          # 期望 rc=0（P0-1 已修）
python3 docs/GDD/check-consistency.py                         # 一致性扫描（A 旧值 / B 链接 / C 必需文件与关键值 / D 路径残留）
python3 docs/GDD/canon/verify_asset_code_contracts.py         # 入库资产代码契约
python3 docs/GDD/canon/verify_w1_kit.py                       # 仅 W1 落盘后运行；当前树缺 src/slice/firstNightData.js → 预期 FAIL
python3 docs/GDD/canon/verify_wrapup_claims.py                # 收工总说明证据锚点
```

**预期 FAIL（基线断言，不是回归）**：WP-04 / WP-07 / WP-08 的授权改动落盘后，只在 `fe0115e` 干净基线成立的断言会如实报差值——m13 `verify_m13.py` 的 `check_repo_clean()` 与 `audit.json` 快照（入库前 41 件 933,679 tris / 81.81 MB）、m8 `verify_slice_contracts.py` 的 `git diff HEAD` 为空断言、m3 `verify_claims.py:288` 的顶层 51 件 86.0–87.5 MB、m15 golden 的 README sha256。`run-wrapup-checks.sh` 的 LIVE 段把这些记为白名单漂移，FROZEN 段在隔离克隆上证明黄金包自身仍全绿；详见 [G0-A-PACK.md](G0-A-PACK.md) §5 / §7 与 [WRAP-UP-QA.txt](WRAP-UP-QA.txt)。
