# 合并 Backlog（按阶段 · 协调者版）

> 跨章去重后的执行索引。每一行都能在对应章节或 `docs/GDD-refs/<m>/` 里找到完整任务表、DoD 与测试命令。
> 人日均为**估算**（不是实测速率）；阶段总账见 [SLICE-PLAN.md](SLICE-PLAN.md) §2 与 [README.md](README.md) §4。

---

## 阶段 0 · 存量 P0（切片开工前，≈ 10–15 pd；与 m15 Q01–Q05 / m10 W0 有重叠）

| ID | 任务 | 人日 | 来源 / DoD |
|---|---|---:|---|
| B0-1 | 字体子集重建：`python3 tools/build_fonts.py --check` 归零（当前 rc=1，缺 333 汉字），构建步骤进 CI | 1–2 | P0-1；`tools/build_fonts.py`；CI 绿 |
| B0-2 | IP 去品牌化 + 合规：Roadster/Starman 彩蛋、Optimus 机器人、Starship/Flight 5 卖点 → 改名/去品牌或授权；Store-copy 加 SpaceX/Tesla 免责、System Requirements；资产许可/AI 披露台账 | 2–3 | P0-2、P0-3、m16 WP-13；`src/world/props.js:2261,2299,2483–2492`；`docs/Store-copy.md` |
| B0-3 | **WP-01 claim audit**：README/Store-copy/切片宣传每条功能 ↔ 构建可触发点；修正“七套涂装/三条计时路线”与 `VERIFICATION.md` 漏掉的 5 个模式、旧标题 demo | 1–2 | m16 WP-01；CI 输出 `mismatch=0` |
| B0-4 | **WP-03 统一存档 envelope**：14 个 key 注册（当前只有 5 个版本化）、`{v, migrations[], data}`、4 份 fixture（新/中/通关/损坏）、导出/导入、合同单一写入 owner（修 `main.js:531/540` 双写与 `contracts.js:82` 版本重置） | 3–5 | m16 WP-03 + m15 Q07/Q12；fixtures 100% 可读 |
| B0-5 | **WP-04 CI 最小门**：build + 单测 + `tools/sol/drive.mjs` + 切片 smoke + 性能门 <10 min；分支保护 | 3–5 | m16 WP-04；`npm run qa:fast ≤60 s`（m15 Q05）；CI 绿 |
| B0-6 | 死代码 + i18n + 确定性：删/接 `tutorial.js`(353 行) 与 `radar.js`(168 行) 等 4 个孤儿模块（1,059 行）；补齐 20 个缺 EN + 4 个重复 key；`contracts.js:69` 改 Fisher–Yates；21 Sol × 3 seed 黄金快照 | 3（Q02+Q03） | m15 Q02/Q03；缺键 0、重复 0、快照一致 |
| B0-7 | **WP-05 盲测协议** + 本地匿名遥测：8/10/20 人流程、问卷与阈值落盘；`src/analytics.js`（默认关、零网络、13 个切片事件） | 1–2（与 Q04 重叠） | m16 WP-05 + m15 Q04；导出 JSON 可验证 |
| B0-8 | 菜单/窗口/HUD 基线：11 个菜单按钮收敛；默认窗口 ≤1280×800 可玩；`qa_boot.html` 与 `index.html` HUD id 同步；`#brief` 折叠基线 | 1–2（含在 m10 W0） | P0-8/9；`hud-audit` 新基线 |

---

## G0-a · 15 分钟切片硬门（W0–W2 或 W0–W3，≈ 52–56 pd）

### A. 切片主体（m1，S-01..S-20 = 15.5 pd）

| ID | 任务 | 角色 | 人日 | 依赖 | 关键 DoD |
|---|---|---|---:|---|---|
| S-01 | 数据表 `src/slice/firstNightData.js`（`SLICE/LOADOUTS/ICE_RUN/RESCUE/PULSE/NUDGES/K1_PREVIEW/BEATS/SCORE` + m8 `CANON_SCRIPTS`；`draft-firstNightData.js` 为蓝本） | DEV | 0.5 | m8 数据 | 所有串 `[zh,en]`；无 logic 内联文本 |
| S-02 | 风暴确定性补丁：`storm.js` 的 `arm(lead, heading)` + `impactIn()` | DEV | 0.25 | — | 固定 `heading=-π/4, lead=90` 误差 ≤0.2 s；`heading=null` 与原版逐帧一致 |
| S-03 | `SlicePulse` 5 量表模型 `src/slice/pulse.js` + `snapshot()`（m10 契约）+ 事件回调 | DEV | 1.0 | S-01 | 7 条单测；黄金表 60–660 s 误差 ≤1.0；`snapshot()` 字段一致 |
| S-04 | 冰芯软任务 `src/slice/delivery.js`（4 站，hold 1.4 / 半径 11 / 限时 210 s / 撞击扣完好度） | DEV | 1.0 | S-01 | 停车 1.4 s 推进；`impact=5` 扣 12；总长 334.6 m |
| S-05 | K–01 无人机 `src/slice/drone.js` + `patrol.js` 导出 `makePulse` | DEV | 1.0 | — | 出现 (60,0)；ping 4 s 冷；修复后跟车 ≤8 m |
| S-06 | 救援状态机 `src/slice/rescue.js`（idle/search/repaired/escort2/home/lost） | DEV | 1.0 | S-05 | 34 m 锁；8.5 m/1.2 s 修复；中继与终点；trust 事件一次 |
| S-07 | 导演 FSM + 兜底 + 评分 + 遥测 `src/slice/firstNight.js`（~260 行） | DEV | 1.5 | S-03/04/06 | 6 条兜底路径单测；评分 85.3/63.3/68.7/31.5；日志 ≤400 |
| S-08 | 切片 UI：`sliceUi.js` + `slice.css` + `index.html`（`#pulse-hud` 并入 `#brief`，≤5% 预算；5 量表/电台/SIX-102/K1/报告） | UI | 1.0 | S-01 | DOM id 对齐 §4.1；1280×800 不溢出；CVD 可辨 |
| S-09 | 电台队列 + SIX-102 翻页 + K1 预演卡 | UI | 0.5 | S-08 | 队列 ≤3 不重叠；2 s 后可跳；SIX-102 两行；K1 只记遥测 |
| S-10 | 入口卡（races 页，不加第 12 个主菜单按钮）+ 切片暂停 + 报告页 | UI | 0.5 | S-08 | `data-slice` 卡进入；`?slice=night01` 直达；无残留 body 类 |
| S-11 | `main.js` 接线：`startSlice()`、update/displayFlight/objectiveTarget/radiusFor/updateNav/weatherLabel/`__RSB.slice` | DEV | 1.0 | S-02/07 | 全程无异常；`updateFaults=0`；console 无 error |
| S-12 | 防线守卫：`onGridComplete`/`fieldService`/键位/地图只读/`campaignActive=false` | DEV | 0.5 | S-11 | 进切片前后 4 个战役 key 逐字节相等；无「全区复电」toast |
| S-13 | 存档 best/重开 `rsb.slice.night01.v1`（+ 迁移与 4 fixture 由 B0-4 提供通用模版） | DEV | 0.25 | S-07 | 写读一致；损坏 JSON 回退；重开清 5 类状态 |
| S-14 | 语言与文案校对（zh/en，EN ≤2 行） | UI | 0.25 | S-01 | 无中英混排漏字 |
| S-15 | CDP 固定步进自动通关 `tools/sol/slice.mjs`（~260 行） | QA | 1.5 | S-11 | exit 0；A1–A17；8 张关键帧；<90 s 墙钟 |
| S-16 | 盲测遥测导出与协议（`__RSB.slice()`、问卷、阈值表） | QA | 0.5 | S-07/15 | JSON 可导出；阈值预注册 |
| S-17 | 性能与画面预算验证（`cdp-frame-cost` 同法；1080p hi/800p） | QA | 0.25 | S-11 | ≥55 fps；p95 ≤25 ms；draw +≤2；DOM +<40；内存 +≤5% |
| S-18 | 调参与三档兜底（Pulse/风暴/评分/字幕；快档 4:30、慢档 22:00） | DEV | 1.0 | S-15 | 黄金表回放；两档都能到结算 |
| S-19 | 内部试玩 3 轮 + 修复 | 全员 | 1.0 | S-18 | P0 清零 |
| S-20 | 缓冲 / 盲测执行（n=10）与 Go/No-Go 报告 | QA+DEV | 1.0 | S-19 | G0 + 8 问全出数；报告落 `docs/slice-blindtest-report.md` |

### B. City Pulse 切片最小集（m2 CP-00..CP-07 = 11.0 pd）

| ID | 任务 | 人日 | 依赖 | 关键 DoD |
|---|---|---:|---|---|
| CP-00 | 常量表 + 纯函数 `stepPulse` + `src/citypulse.js` 骨架 | 2.0 | — | `pulse.mjs` A/B/D/F/G/H/I 场景 ±0.5 |
| CP-01 | 4 Hz 累加器 + 冻结规则 + Sol 进位结算 | 0.5 | CP-00 | `__RSB.pulseStep(1200)` 得 §4.5 数值；`race` 不推进 |
| CP-02 | 存档：**切片改存 `rsb.slice.v1`**（README A8）；1.0 的 `rsb.sol.v2` pulse 字段随 WP-03 落地 | 1.0 | CP-00 | 旧 v2 夹具 load 成功；存读 `deepEqual` |
| CP-03 | `CityPulse.view()` → m10 `PulseView` + `#pulse` 心电/展开（10 s 环、cause 表、电特判） | 2.0 | CP-00 | `__RSB.pulse()` 5 键 0..1；跨档 `body.pulse-alert`；折叠 156×22 |
| CP-04 | 城区 5 态 → zones + 地图脉搏点 + 全屏页数据行 | 2.0 | CP-03 | `zones` 7 键；7 脉搏点；边沿写 `at` |
| CP-05 | 现有动词挂钩：送水 +25 / 泄漏 +8 / 并网 +5,+10 / 合同信任 | 1.5 | CP-00 | 每次触发差值与表一致 |
| CP-06 | 班次结算卡 + `rsb.pulse.log.v1` | 1.0 | CP-01 | 900 s 脚本 2 条日志；字段齐全 |
| CP-07 | `tools/sol/pulse.mjs` 数值回归 + `__RSB.pulse*` dev API | 1.0 | CP-00 | 退码 0；改常量会红 |

> m2 的 P1（CP-08..13 = 10 pd）与 P2（CP-14..16 = 8 pd）分别排 G1 与 1.0。

### C. UI 切片子集（m10 §7，G0-a 取 8.0 pd）

| 工作包 | 内容 | 人日 | 来源 |
|---|---|---:|---|
| W0 量具与基线 | `qa_boot` 同步 → `hud-audit` 基线 → 记录 Afterglow 真实数字 | 2.5 | m10 §7.5（与 B0-8 重叠） |
| W1 呼吸 HUD | `#brief` 折叠 + `#pulse` 心电/展开 + `#forecast` ribbon（预算 2.94–3.75%） | 3.5 | m10 §4.2–4.3 |
| W2 教学 | `src/ui/onboarding.js` 8 步（4 强制）+ obs 接线 + i18n 教学 8×2 | 2.0 | m10 §6.3 |
| W4 可读性 | 对比度 3 处 + 12 px 地板 + 切片宽度修复（设置 v2/手柄焦点延到 G0-b） | 0（G0-b） | m10 §7.3 第 15 项 |
| W5 测试 | `cdp-ui-gdd.mjs` 最小步骤 + 触屏回归 + 修红 | 0（G0-b） | m10 §7.4 |

### D. 内容工具链（m15 Q01–Q05 = 7.5 pd）

| ID | 任务 | 人日 | 依赖 | DoD |
|---|---|---:|---|---|
| Q01 | `src/content/` schema v1 + 静态校验器（ids/refs/bilingual/budget/similarity/telemetry allowlist） | 2.0 | — | 切片包 0 error；16/16 注入故障被拒 |
| Q02 | i18n 门：`tr()/t()` 字面量 vs EN 表、重复、占位符、CJK-in-EN；归零 20 缺键 + 4 重复 | 1.5 | — | missing=0、dup=0；注入未知 key 会红 |
| Q03 | 确定性：导出 `makeOffers/TEMPLATES/solAt`；`contracts.js:69` 改 Fisher–Yates；21 Sol × 3 seed 黄金快照 | 1.5 | Q01 | Node 与 Chromium 快照一致；改奖励 hash 变 |
| Q04 | 本地优先遥测：512 环、30 s 聚合、opt-in、导出/清除、13 个切片事件 | 2.0 | Q01 | 默认关；≤200 KB；零网络请求；13 事件触发 |
| Q05 | `qa:fast` 编排 + npm scripts + pre-commit 安装 + JSON 摘要 | 0.5 | Q01–Q04 | ≤60 s exit 0；注入故障 exit 1 |

### E. 存量 P0 + WP（G0-a 列 ≈ 10 pd）

B0-1..B0-7 中扣除已计入 m15/m10 的部分（字体、IP、claim audit、存档、CI、盲测协议与 Q04 重叠项）。

---

## G0-b · 呈现版（W3–W6，≈ 61 pd，4 人 × 4 周）

| 工作流 | ID / 任务 | 人日 | 来源 |
|---|---|---:|---|
| 美术 P0 | ① 室内 hub shell v1（12 模块，3.5）② NPC 替身 4 姿态×2 装（2.0）③ 招牌 atlas v1（1.5）④ 风暴锋面 VFX/灯光 pass（2.5）⑤ 目标帧 F1/F3（1.5）⑥ 货舱 pod + 绞盘（1.5）⑦ 1 地标剪影升级（1.5）⑧ LOD/prefab 工具 v0（1.0）；零人日：审计脚本入 `tools/`、`budgets_3a.json` 作闸门、更正 `docs/` 过时数字 | 15.0 | m14 §6.1 |
| 音频切片 | A-01 Director v0（2.5）· A-02 总线/duck（1.5）· A-03 切片音乐重切 stems（2.5）· A-04 电台 v0 `audio:null`（2.5）· A-05 环境声 v0（1.0）· A-06 验收 `check.mjs slice` + `cdp-radio-audit`（1.0）· A-07 听审（1.0） | 12.0 | m11 §8.5 |
| Rig Lab 预览 | m4 P0（3.5）：预览 9 槽（4 亮 5 灰）+ 免费 `tyre1` + 三选一可购（light1 220 / cargo1 280 / batt1 360，零花 400 PT）+ 轮胎/电池磨损 + 10 PT 维修；m4 P1（11.5）：完整预览屏与数据接线 | 15.0 | m4 §2 |
| 合同引擎切片 | 12 条规则 + A1-01/A1-02 手写任务 + Board 2.0 数据契约 | 9.25 | m7 §12 |
| UI 余下 | 地图层（风暴足迹/脉搏点，1.0）· 设置 v2（文字缩放/色弱/闪光，2.5）· 手柄菜单焦点（1.5）· 完整切片 UI 走查与 CDP（2.5） | 7.5 | m10 §7.5 |
| 工具链余下 | Q06 `tools/qa/slice_smoke.mjs` 切片 E2E（1.5）· Q07 存档注册表 + 迁移 fixture（1.0） | 2.5 | m15 |

**G0-b 出口 = G1 入口**：第 6 周末过 G1（[GATES.md](GATES.md)）：第一幕 90–120 min 可通、N≥10 盲测、四支柱最小实现（City Pulse ≥3 量表 / 风暴预警 ≥45 s / Rig 2 车 3 槽 / 电台 ≥3 集）、CI <10 min、经济首升级 10–20 min。

---

## G1 · 第一幕（第 6 周；G0-b 之后的增量）

| 工作流 | 任务 | 人日 | 来源 |
|---|---|---:|---|
| City Pulse P1 | CP-08..CP-13：城区 5 态视觉/3 音效、V2G、限电优先级 Q、EV-05/EV-08 故障、7 张 Act I 班次卡、信任阈值钩子 | 10.0 | m2 §8.3 |
| UI 6 周线 | City Pulse 全屏页（4）· 任务板 v2（4）· Rig Lab 界面接 m4（4）· 地图 v2（1.5）· 三幕教学全量（4）· 手柄全映射 + 设置 v2 完整（1.5）· 全量可读性治理（1.5）· 测试扩容（1.5） | 22.0 | m10 §8 |
| Living Storm 切片 P0 | m6 切片 8 pd（宏观预报钩子/误差带/风暴事件最小子集） | 8.0 | m6 §12 |
| 叙事 Act I | m8 前传周 Act I 角色/电台/6 条居民线开篇（m8 总 60 pd，按幕切分） | 见 m8 §14 | m8 |
| 音频 Act I | m11 第一幕 29 pd（12 cue 的 Act I 部分、电台集、环境声） | 29.0 | m11 §9 |
| Rig Lab 余下 | m4 P1 11.5 已在 G0-b；Act I 只开 T-8（Sol 390）并接 G1 门槛 | — | m4 §2 |
| 工具链 P1 | m15 Q08–Q17（10 项 22 pd：合同模板 schema、cadence、手写占比、locales、v3 合同单一 owner、E2E 扩容、funnel、引用扫描、perf 门、快照规则） | 22.0 | m15 `backlog.csv` |
| 经济模拟 | WP-07 经济模拟器 | 1–2 | m16 WP-07 |

---

## G2–G4 / 1.0 与 P3A 的总账（不在 G0 内，供排期与砍单）

| 工作流 | 1.0 默认 P2AA | P3A（G2 后另议） | 来源 |
|---|---|---|---|
| 内容体量 | 12 手写任务 / 60–80 合同规则 / 3 居民线 / 8 角色 / 3 量表 | 21 班、150 合同规则、36 手写、6 居民线、18 角色、5 量表、54,292 CJK；内容包 267 pd | m5、m7、m8 |
| 系统 | 1 个新机制、3 车 × 4 槽、3 城区 ≤1.5 km² | City Pulse 全量 29 pd、Living Storm 38 pd、Rig Lab 80.5+ pd、新机制 69–84 pd、地图 Phase 0–2 105 pd | m2/m6/m4/m9/m12 |
| 美术 | 2AA 回落 ≈180 pd | 489.4 pd / 231 资产 / 192 MB / draw std 1,100·hi 1,900·ultra 2,600 | m14 |
| 音频 | 按需（切片 12 + Act I 29 已含） | 100 pd（切片 12 / Act I 29 / Act II–III 59），≈101 MB | m11 |
| UI | 12 周线再 +22 pd（累计 59.5） | 同左 | m10 |
| 工具/QA | Q08–Q17 22 pd（P1）· Q18–Q26 22.5 pd（P2） | 同左 + 34 事件遥测 | m15 |
| 风险缓解 | WP-01..15 70–120 pd（其中 WP-09 3 km² spike 15–25、WP-15 切片 20–40） | 同左；G2 前必须 WP-09 | m16 |
| 总盘 | Lean 2AA ≈ 1,350–1,950 pd（8–12 FTE × 18–24 月，$3–8M） | 3A 观感下限 3,000–5,000 pd（60–120 FTE × 30–42 月，$100M+）；963 pd 模型是“1.4 风格内容量” | m16 §9.1/§9.2 |

---

## 附：各章详细任务表在哪

| 需要什么 | 去哪看 |
|---|---|
| 切片 20 项任务全文 + 10 天排程 + A1–A17 | [16-slice-15min.md](16-slice-15min.md) §6–§7；`docs/GDD-refs/m1/verify_output.txt` |
| City Pulse 16 项任务 + DoD | [03-city-pulse.md](03-city-pulse.md) §8–§9 |
| UI 16 项文件级改动 + 切片 S0–S6 | [10-ui-ux.md](10-ui-ux.md) §7 |
| Rig Lab 全量目录/门槛/经济 | [08-rig-lab.md](08-rig-lab.md) §2–§11；`docs/GDD-refs/m4/riglab-data.json` |
| 合同 489 条规则 + 36 手写任务 + 切片 12 条 | [04-task-contract-engine.md](04-task-contract-engine.md)、[05-missions-36.md](05-missions-36.md)；`docs/GDD-refs/m7/work/rules-489.csv`、`slice-rules.csv` |
| 内容台账 26 项（Q01–Q26）+ QA 矩阵 + 遥测事件 | [14-tooling-qa-telemetry.md](14-tooling-qa-telemetry.md)；`docs/GDD-refs/m15/backlog.csv`、`qa_matrix.csv`、`telemetry_events.csv`、`save_registry.csv` |
| 风险 30 条 + WP-01..15 + G0–G4 | [15-risk-gates-redteam.md](15-risk-gates-redteam.md)、[GATES.md](GATES.md)；`docs/GDD-refs/m16/risk_register.csv`、`gates.csv` |
| 美术 P0/P1/P2 与预算闸 | [12-art-pipeline.md](12-art-pipeline.md) §6；`docs/GDD-refs/m14/budgets_3a.json` |
| 音频 A-01..A-24 与切片 12 pd | [11-audio.md](11-audio.md) §8.5、§9；`docs/GDD-refs/m11/audio-spec.json` |
| 新机制 23 项切片任务与砍单 | [09-new-mechanics.md](09-new-mechanics.md)；`docs/GDD-refs/m9/slice-tasks.csv` |
