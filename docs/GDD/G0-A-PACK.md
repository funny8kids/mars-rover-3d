# G0-a 精工包 · 第三轮蜂群 `smy1jjz8j` 验收总结（协调者版）

> 日期：2026-12-24 · 成员 16/16 **全部验收通过**（3 份首轮退回、返工后通过：m2 A1、m3 A4、m6 A3；其余 13 份首轮通过）
> 产物：`docs/GDD-assets/`（精选 GLB + 预览，63 MB）· `docs/g0a-refs/m*/`（完整报告、脚本、审计、黄金 JSON、全部预览，118 MB）· 本文件为索引与裁决记录。
> 规则：所有成员只写自己的 `.ultramath/smy1jjz8j/<member>/`，**未改动仓库 `src/ public/ docs/ tools/`**；下面的 GLB 是**候选替换件**，入库需按 W0 流程拷入 `public/assets/` 并重跑全库闸门与运行时验收。 **收工注记（W0，WP-09 修订）**：上面这句是第三轮验收时点的记录；本轮收尾按 W0 裁决已把 5 件 drop-in GLB 入库 `public/assets/`（§6）、重建字体（`src/fonts/` + `src/styles.css`，见 `docs/GDD/FONTS-FIX.md`）并追加 README 入口（WP-08）；§4 的 13 条冲突已全部裁决（`docs/GDD/W0-DECISIONS.md`）。第三轮历史数字与各成员 REPORT 原文未改动。

---

## 0. 一页结论

1. **8 个三维资产全部实建并过预算闸**（Blender 5.2.6 无头 + 仓库 `rsbkit` 管线；GLB + Cycles 700×860 预览 + 审计 + 重建脚本）：
   - 新增：A1 室内 hub shell（12 prefab + 合成场景，18×12×4.2 m、18,052 tris、8 draw）、A2 NPC 替身 16 件（4 姿态×2 装×2 LOD）、A3 招牌 atlas + 4 GLB（2048² 一页、1 材质/1 draw）、A4 货舱 pod + 绞盘（2,440 / 2,354 tris，T-8 装配零穿插）、A5 overhead_crane 原创返工（LOD0 22,780 / LOD1 5,444 tris，0 开边界）、A7 KS-2 红隼（23,436 tris）、A8 M-2 驮运车（25,732 tris + 吊臂展开变体 + LOD1）。
   - 返工：A6 四件高价值超预算资产保形降预算（astronaut 48,610→11,428、sol_rover 58,456→31,816、starship_stack 62,996→41,700、drum_crate 纹理 16.24→5.73 MB；全库 23→27 PASS）。
2. **8 个系统模型全部落成可执行黄金模型**：B1 补齐了此前缺失的 m13 技术架构与性能预算；B2 City Pulse（453 检查、与 m1/m2 参考逐字节一致）；B3 切片确定性风暴（QuickJS 直接跑真实 `src/world/storm.js`，抓出 m1 漏算 `WATCH_CREEP` 的 5.86 s 重大错误）；B4 Rig Lab/整备（10,000 子步 parity=0）；B5 经济闭环（45/45 + 1,000 局 MC）；B6 UI/音频/叙事接口（89/89、32 条冲突）；B7 世界地图复核（60/61、3 条 high）；B8 G0-a 验收 harness（50 自测、22 条跨表冲突、W0–W3 排期）。
3. **本轮的“精致”门槛真的起了作用**：三份三维资产因贴图文字豆腐块/裁切被退回并返工（m3 decal、m6 招牌 atlas、m2 hub 屏幕图集），修复后逐张放大验收；没有任何未修复的渲染缺陷进入验收。
4. **W0 必须裁决的跨表冲突汇总在 §4**（来自 B2/B4/B7/B8）；其中 B3 的风暴时间线为切片实现权威，m1 的 131.41 s / 8:08 / 8:48.5 等旧表已被修正（见 §3）。

---

## 1. 三维资产验收表（详见 `docs/GDD-assets/` 与 `docs/g0a-refs/m*/REPORT.md`）

| WP | 成员 | 交付 | 关键数字 | 闸门/自检 | 首轮 |
|---|---|---|---|---|---:|
| A1 室内 hub shell | m2 | `hub_shell_v1.glb` + 12 prefab（`docs/GDD-assets/hub/`） | 净内空 18×12×4.2 m；18,052 tris / 23,452 verts / **8 draw** / 8 材质 / 1,578 KB / 5.11 MB raw tex / 420 px；每模块 748–2,252 tris | 13/13 PASS；`hub_layout_check` 零重叠；上轮裁切已修 | 退回 1 次（屏幕图集文字裁切） |
| A2 NPC 替身 | m4 | 16 GLB（站/招手/搬运/指向 × 工程白/矿工橙 × LOD0/LOD1） | LOD0 7,128–7,652 tris；LOD1 1,664–1,852；每件 3 材质；最大 356 KB / 9,842 verts；0 贴图 | 16/16 PASS；16/16 单连通簇；两次构建 SHA 相同 | 一次通过 |
| A3 招牌 atlas + sign_panel | m6 | 2048² 图集（6 城区 + 风暴 3 级）+ `sign_panel.glb` / `sign_panel_en.glb` / `storm_panel.glb` / `signs_kit.glb` | 一页 2048²/3.54 MB；1 材质、1 draw（kit 459 零件合批）；panel 2,520 tris/3.6 MB；中英仅差 UV V 偏移 16 字节；夜 clip 0.000% | 207/207 tests；`glyph_audit zero_notdef=true`；上轮豆腐块已修 | 退回 1 次（·、数字、小字豆腐块） |
| A4 货舱 pod + 绞盘 | m3 | `cargo_pod.glb`、`winch_module.glb`、`a4_fit_t8.glb` | 2,440 / 2,354 tris（≤2.5k）；6 材质/1024 图集；787/793 KB；T-8 装配 BVH 0 相交，间隙 5.0/5.5 mm | 2/2 PASS；2 轮 decal 自检 `GLYPH_MISSING=0` | 退回 1 次（中文豆腐块 + 裁切） |
| A5 overhead_crane 返工 | m16 | `overhead_crane.glb`（LOD0）、`overhead_crane_lod1.glb` | 89,964→**22,780 tris**（−74.7%）；7.33→2.16 MB；tex 25.2→5.50 MB；0 开边界/0 非流形；LOD1 5,444（23.9%） | 2/2 PASS；carryOnPortal 基准差 ≤1.5 mm；777 零件单连通 | 一次通过 |
| A6 资产预算返工包 | m9 | 4 个替换 GLB（`docs/GDD-assets/budget-fixes/`） | astronaut 48,610→11,428；sol_rover 58,456→31,816；starship_stack 62,996→41,700；drum_crate tex 16.24→5.73 MB | 4/4 PASS；全库 23→27 PASS；几何/节点/材质 parity PASS | 一次通过 |
| A7 KS-2 红隼 | m11 | `sol_kestrel.glb` | 23,436 tris（唯一）/43,068（4 轮实例）；12,442 verts；448 KB；14 材质；0 贴图；1.55×2.60×1.50 m | 审计 21/21 PASS；车辆闸 PASS；轴距 1.90/轮距 1.70 | 一次通过 |
| A8 M-2 驮运车 | m10 | `sol_mule.glb`、`sol_mule_lod1.glb`、`sol_mule_deployed.glb` | LOD0 25,732 mesh-def / 40,916 instanced；LOD1 12,593；1.14 MB；13 材质；9 槽 + 7 硬点；FK 残差 0.0 m | 3/3 PASS；满载轴荷 11.41/33.33/55.26%；禁区已写入黄金 JSON | 一次通过 |

**三维质量口径**：全部为程序化硬表面细节（倒角/布尔缝/面板/螺栓/铭牌/胎纹等），不是盒子占位；预览均为 Cycles CPU 700×860/24 spp；主色板与 1.4 既有 `sol_*` 美术一致；未在 Three.js/Electron 运行时加载（VM 无 node/Chromium），运行时 draw/材质名匹配只用静态核对。

---

## 2. 系统模型验收表

| WP | 成员 | 交付（`docs/g0a-refs/<m>/`） | 关键结果 | 复跑 |
|---|---|---|---|---:|
| B1 技术架构（补 m13） | m13 | `REPORT.md` → `docs/GDD/17-tech-architecture.md`；`audit_src.py`/`budget_model.py`/`verify_m13.py` | src 65 文件/23,566 行；main.js 5,185 行；4 孤儿模块 1,059 行；draw 边际 **4.92 µs/draw**（r²=0.9914）→ 3/4.083/5 km² = 27,736/37,749/46,227 draw；Kernel 997 机位 p50 27 chunk/253,347 verts、最坏 48/484,368；预算 draw ≤600 设计/≤1,200 硬、tri ≤1.0M/≤1.6M、p99 ≤22 ms、冷启 ≤10 s、内存 ≤2 GB；WebGPU 边界 20 文件/30 处 shader；WP-09 **25 pd** | ALL PASS（58 锚点、6/6 负向变异） |
| B2 City Pulse | m7 | `model/` + `outputs/slice-pulse-golden.json` + `rsb.slice.v1.schema.json` | m1 黄金表 21 行 max diff **0.0000**；评分 85.3/63.3/68.7/31.5 全中；pulseAvg 71.021/pulseMin 42.540；m2 场景 A–I 逐字节一致；19 条对账（R05 trust 不自洽、R08 SLICE-PLAN 串位） | 453 checks PASS |
| B3 切片确定性风暴 | m14 | `storm_ref.py`、`slice-storm-golden.json`、`slice-forecast-contract.json`、`storm_patch.diff`、`js_parity.py` | **m1 漏算 `WATCH_CREEP`**：权威时间线 watch 423.017 / front 465.033 / peak **482.000（8:02）** / clearing 508.017（8:28）/ aftermath 535.583（8:56）/ calm 590.600（9:51）；front→calm **125.567 s**；生活舱起尘 **94.18 s**、清 147.62；impactIn 最大误差 0.046 s；`heading=null` bit-for-bit；`src/world/storm.js:289` 排队 bug 修复点 | 38 tests + QuickJS parity 全 PASS |
| B4 Rig Lab/整备 | m1 | `rigspec.py`、`physics_port.py`、`slice_model.py`、`out/*.json` | RD-06/T-8 spec parity 12/12；10,000 子步 max|Δ|=0.0；涡轮冲刺 3.008→4.50 s；金路径 48.10→46.23 s（−1.87 s）；评分不变 85.3；惯性失锁 48.36→47.06 s；抓出 C3/C4：`LOADOUTS[1].apply` 空函数、m4 无 `navLandMul`、A10 的 1.8× 计时原点歧义 | 83 checks PASS |
| B5 经济闭环 | m5 | `econ_model.py`、`econ-golden.json`、`econ-ledger.json` | G0-a 评分 85.3/63.3/68.7/31.5；P2AA 9 班主线 273 min（4.55 h）/总 11.46 h；P3A 525 min（8.75 h）/24.88 h；首升级 14.87 min；Act I 解锁 47.5%/49.0%；3 处通胀修复（20h 风暴合同 5,080→1,000 PT；夜班 113,970 PT/h→474 一次性）；sink 53,400 PT；MC 1,000 局 p05–p95 全在 40–70% | 45/45 + ALL PASSED |
| B6 UI/音频/叙事接口 | m8 | `slice-contracts.json`、`conflicts.json`、`interface-table.md`、`verify_slice_contracts.py` | 32 条冲突（major 6）：168 s 为六段唯一口径（`voSeconds=150` 过时）、音频切片刻度按 GDD16 storm.phase remap、切片 beat 以 GDD16 为准、跳过=点击/E（Tab 归 Pulse）、字幕 18 字自动分页不删字；Pulse 阈值 0.60/0.35/0.15、趋势 ±0.021、duck 6 值复算 | 89/89 + 12/12 |
| B7 世界地图复核 | m15 | `verify_world.py`、`golden.json` | 主体数字成立（4.082814 km²、路网 21,124.91 m、D50 815.5 m、77 chunks、rimDiscs 284→240、老图四街区误差 ≤0.04 m）；3 条 high：F01 4.083 km² vs 1.5 km² 冲突（≤691 m face 才装下 3 城区）、F02 m12 980 m 缩尺几何不成立（给出修复版 C2=310/C3=820/face=980/外环 940/910/945/900/945）、F14 `docs/GDD-refs/m12/final_metrics.py` 漏 4 个 E/W 连接角致 6 格行驶时间高估 16.6–27.7% | 61 断言 60 过（1 行号偏移） |
| B8 G0-a 验收 harness | m12 | `g0_check.py`、`crosscheck.py`、`schedule.py`、`out/*.json` | 17 项/69 检查：44 PASS、5 静态 FAIL（A4.2/A6.2/A13.2/A14.3/A15.2）、20 PENDING；22 条跨表发现（high 5：X-01 并网 6/6 缺 launch、X-02 PULSE.states 顺序、X-03 trust 输入、X-04 两套 City Pulse 模型、X-16 m4 钱包/Rig 预览与 G0-a 冲突）；W0–W3 排期 baseline 52.0 pd（缓冲 30%）/采纳 X-04 后 41.0 pd（缓冲 48.3%） | 50 checks PASS |

---

## 3. 权威修正（合稿时以本节为准）

1. **切片风暴时间线（B3）**：`arm(90, −π/4)` 在真实 `src/world/storm.js`（含 `WATCH_CREEP = 2.9524 m/s × 42 s = 124 m`）下：
   - 相位：watch 7:03.0 → front 7:45.0 → peak **8:02.0** → clearing **8:28.0** → aftermath **8:56.0** → calm **9:51.0**；front→calm **125.567 s**（不是 131.413 s）。
   - 探针：生活舱起尘 **7:49.2**（+94.18 s）/ 清 **8:42.6**（+147.62 s）；观星丘起尘 **7:54.8**（+99.83 s）/ 清 **8:46.8**（+151.75 s）。
   - `impactIn` 用 B3 的 P-STORM（cover −196 + 确定性 veer + 6 步不动点），整段预警最大误差 0.046 s；`heading=null` 补丁 bit-for-bit 等价。
   - **连带**：m1 `verify_slice.py` 的脉冲黄金表/评分是旧风暴口径，W1 落 `docs/GDD-refs/m1/draft-firstNightData.js` 时须用 B3 时间线重跑 B2 的黄金表；`docs/GDD/16-slice-15min.md` 与 `SLICE-PLAN.md` 已加修正注记，m12 `g0_check.py` 的 A8/A12 期望值按 B3 更新。
2. **SLICE-PLAN 黄金轨迹（B2 R08）**：t=60 pulse 52.0 STRAINED → t=150 44.2 → t=210 68.7 STEADY → t=390 84.1 THRIVING → t=540 63.7 STRAINED（film .82）→ t=600 86.7 THRIVING → t=660 89.0；已修正。
3. **m13 不再是缺口**：完整技术架构章见 `docs/GDD/17-tech-architecture.md`；G0-a 保持 Three.js r169 + WebGL2 + Electron 45.2.1，零渲染管线改动，S-01..S-17 = 12.5 pd 已含在 G0-a 预算内。
4. **`m1` 的 `LOADOUTS[1].apply: () => {}`**：G0-a 必须先补上惯性导航 modifier（`NAV.DECAY ×0.45`、`LAND_R ×1.25`，禁止走 `comms`），否则 A3/A10 不可测（B4 C3/C4）。
5. **排期建议（B8）**：若采纳 X-04（G0-a 只做 m1 的 SlicePulse，m2 的 CP-01..07 11 pd 移到 G0-b），W0–W3 baseline 从 52.0 pd 降到 **41.0 pd**，缓冲从 30% 升到 **48.3%**——推荐采纳。

---

## 4. W0 必须裁决的冲突清单（来自第三轮；D1–D13 已全部裁决，权威见 [docs/GDD/W0-DECISIONS.md](W0-DECISIONS.md)）

| # | 来源 | 冲突 | W0 最终裁决（已裁决：W0-DECISIONS） |
|---|---|---|---|
| D1 | B3 | m1/16/SLICE-PLAN 旧风暴时间线（131.41 s、8:08、8:48.5）vs 真实 `src/world/storm.js`（125.57 s、8:02、8:42.6） | **已裁决（W0-DECISIONS）** · [D1](W0-DECISIONS.md)：以 B3 为唯一权威（`WATCH_CREEP` 真实存在）：watch 7:03.0 → front 7:45.0 → peak **8:02.0** → clearing **8:28.0** → aftermath **8:56.0** → calm **9:51.0**；front→calm **125.567 s**；生活舱起尘 **7:49.2** / 清 **8:42.6**；观星丘 **7:54.8** / **8:46.8**；`impactIn` 用 B3 的 P-STORM；旧 131.41 s / 8:08 / 9:01 / 9:56 / 7:54.5 / 8:48.5 作废；W1 用 B3 重跑脉冲黄金表与 `docs/g0a-refs/m12/g0_check.py` 的 A8/A12 期望值 |
| D2 | B2 R05 / B8 X-03 | m1 §3.7.1 评分场景 trust 输入 70/60/62/36 与 `trustEvents` 推导（60/62 少扣 −4，36 不可达）不一致 | **已裁决（W0-DECISIONS）** · [D2](W0-DECISIONS.md)：G0-a 验收夹具暂保留 **85.3 / 63.3 / 68.7 / 31.5**（70/60/62/36 为校准夹具参数，非账本求和）；R05 按 B2 账本口径登记 **62.5 / 67.9 / 31.9（纯算术）** 与 **62.5 / 67.1 / 29.7（真实动力学）**；W1 统一事件表后重算并写明单一权威口径 |
| D3 | B8 X-01 / A4.2 | 并网 6/6 不可达：`GRID_COUNT=6`（`src/main.js:90`）、`districtRigs()`（`src/main.js:993`）排除 hub、切片起点 3 district+2 links=5/6，缺 launch | **已裁决（W0-DECISIONS）** · [D3](W0-DECISIONS.md)：选「**补 launch 使 6/6 可达**」：`onlineAtStart = ['hub','launch','motor','comms','industry']`、`links = ['science','habitat']`；`src/config.js:54-65` 共 7 个 teleport 区，`GRID_COUNT = 7 − 1 = 6`，起点 4 台 district 在线（launch/motor/comms/industry）＋并网 2 台 = **6/6**；不把验收文案改成 5/5；保留 `src/main.js:1136-1141` `onGridComplete()` 的 `!slice` 守卫 |
| D4 | B8 X-02 / A6.2 | `PULSE.states` 把 STRAINED 排 index 1，与“自上而下首个匹配”矛盾 | **已裁决（W0-DECISIONS）** · [D4](W0-DECISIONS.md)：按 `docs/GDD-refs/m1/verify_slice.py:62-68` 的判定顺序重排为 **[CRITICAL, THRIVING, STEADY, STRAINED]**（hold 0/3/3/2；`STRAINED` 的 `otherwise` 放最后），改 `docs/GDD-refs/m1/draft-firstNightData.js:129-134` |
| D5 | B8 X-04 | m2 §8 的 City Pulse 切片子集（bank 420/2 Sol/score 51→72）与 m1 SlicePulse（P34…/15 min/score 85.3）是两套模型；SLICE-PLAN 同时列了 m2 P0 11 pd 与 m1 SlicePulse | **已裁决（W0-DECISIONS）** · [D5](W0-DECISIONS.md)：采纳 X-04——G0-a 只用 **m1 SlicePulse**；m2 的 **CP-01..07（11.0 pd）移到 G0-b W4**；W0–W3 排期 **52.0 → 41.0 pd**、缓冲 **48.3%**（29.0 pd） |
| D6 | B8 X-16 | m4 的 400 PT 钱包 + 9 槽 Rig 预览在切片 0:00–1:30，与 SLICE-PLAN“G0-a 不做新 Rig 屏”冲突，且 m1 无 wallet 字段 | **已裁决（W0-DECISIONS）** · [D6](W0-DECISIONS.md)：G0-a 只用 m1 两卡（`motor` / `inertial`），无钱包/PT/新 Rig 屏；m4 的 **400 PT 钱包 + 9 槽 Rig 预览（15.0 pd）整包留 G0-b W4** |
| D7 | B8 X-09 | 慢档 ≤22:00（1320 s）vs `hardStop=1080`（18:00）vs 文档 18:00 | **已裁决（W0-DECISIONS）** · [D7](W0-DECISIONS.md)：`hardStop = 1080 s`（18:00）为切片唯一硬上限（`docs/GDD-refs/m1/draft-firstNightData.js:37-45`），`report` deadline 900 s（15:00）；慢档 ≤1080 s（18:00）；22:00 仅作测试会话墙钟上限 |
| D8 | B8 X-10 | m8 `radio.PA-102.dur=25` vs `slice.scripts.PA-102.dur=18`（m1/16 都按 18） | **已裁决（W0-DECISIONS）** · [D8](W0-DECISIONS.md)：`radio.PA-102.dur` **25 → 18**；六段以 `slice.scripts` 合计 **168 s** 为唯一口径（PA-102 18 / WX-102 20 / INT-102a 20 / INT-102c 15 / SIX-102 75 / INT-102b 20 可选）；`slice.voSeconds` 150 → 168；若改 `docs/GDD-refs/m8/narrative-data.json` 须同步 `docs/g0a-refs/m8/verify_slice_contracts.py:529` 等旧锚点 |
| D9 | B4 C3/C4 | `LOADOUTS[1].apply` 空函数；m4 RigSpec 无 `navLandMul` 字段 | **已裁决（W0-DECISIONS）** · [D9](W0-DECISIONS.md)：W1 必须把 `docs/GDD-refs/m1/draft-firstNightData.js:67` 的 `apply: () => {}` 实现为独立 inertial modifier `{navDecayMul: 0.45, navLandMul: 1.25}`（`NAV.DECAY×0.45`、`NAV.LAND_R×1.25`），**禁止** `perks.add('comms')`（`src/main.js:1469` 会 `nav.lock=1` 全免疫）；G0-b 在 RigSpec 增 `navLandMul`（默认 1.0，用于 `src/main.js:1452`） |
| D10 | B4 A10 | “惯性导航首失锁 ≥1.8×” 计时原点歧义：首尘 1.593× / load>LOSS 1.839× / 纯衰减 2.222× | **已裁决（W0-DECISIONS）** · [D10](W0-DECISIONS.md)：选「**从 load>LOSS（dust>0.30）起 ≥1.8×**」，保留 1.8×、不降 1.5×：motor 1.550 s / inertial 2.850 s = **1.839×** PASS；首尘口径 1.593× 不用；16-slice:543/933/940 文案加注「从 load>LOSS 起算」 |
| D11 | B7 F01/F02 | m12 4.083 km² / 980 m 缩尺（3.02 km²）均超过 m16 1.0 默认 3 城区 ≤1.5 km²；980 m 缩尺几何本身不成立 | **已裁决（W0-DECISIONS）** · [D11](W0-DECISIONS.md)：1.0 默认按 m16 P2AA（3 城区 ≤1.5 km² → **face ≤ 691.0 m**，精确 690.99 m）；**4.083 km² 归 P3A/G2 后**；980 m 用 B7 修复版 **C2=310、C3=820、face=980、R_PETAL=560、blade-in 120 m、c2 collar +6.6 m、外环地标 r=940/910/945/900/945**（见 `docs/GDD/canon/world-map-v2.md`） |
| D12 | B7 F14 | `docs/GDD-refs/m12/final_metrics.py` 的 `c1_angles` 漏 4 个 E/W 连接角 → 6 格行驶时间高估 16.6–27.7% | **已裁决（W0-DECISIONS）** · [D12](W0-DECISIONS.md)：补 4 个 E/W 连接角 `atan2(sy*30, sx*INTERCHANGE) mod 360 = 9.87 / 170.13 / 189.87 / 350.13`（INTERCHANGE=172.409）并重发 §3.4 行驶时间表；**不改历史 `docs/GDD-refs/m12/final_metrics.py:50-54`**，修复脚本与重发表由 WP-03 输出到 `docs/GDD/canon/final_metrics_fixed.py`、`docs/GDD/canon/world-map-v2.md` |
| D13 | B6 CF-30 | 跳过键：m8/m11 用 Tab vs m10 把 Tab 给 Pulse 全屏 | **已裁决（W0-DECISIONS）** · [D13](W0-DECISIONS.md)：切片及 1.0：跳过 = **点击 / E（播放 ≥2 s）**，不抢 Space（手刹）、不用 Tab；**Tab 保留 Pulse 全屏**；同步改 `07-narrative` / `11-audio` 等文案（W1） |

> 状态：D1–D13 已由 W0 全部裁决，权威原文见 [docs/GDD/W0-DECISIONS.md](W0-DECISIONS.md)（机读版 `docs/GDD/canon/w0-decisions.json`，`unresolved: []`）。下表末列为最终裁决；每条均标注「已裁决（W0-DECISIONS）」并链接到登记册。

---

## 5. 复跑入口（均在仓库根；最终归档路径 `docs/g0a-refs/...`）

```bash
# 三维（示例）
RSB_OUT="$PWD/out" PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python docs/g0a-refs/m10/build_sol_mule.py
# 系统
cd docs/g0a-refs/m13 && python3 verify_m13.py
cd docs/g0a-refs/m7  && python3 model/run_golden.py && python3 model/selftest.py
cd docs/g0a-refs/m14 && python3 run_b3.py
cd docs/g0a-refs/m1  && python3 build_golden.py && python3 selftest.py
cd docs/g0a-refs/m5  && python3 econ_model.py --selftest && python3 test_econ.py
cd docs/g0a-refs/m8  && python3 verify_slice_contracts.py && python3 selftest_verifier.py
cd docs/g0a-refs/m15 && python3 verify_world.py && python3 selftest.py
cd docs/g0a-refs/m12 && python3 recompute.py && python3 crosscheck.py && python3 g0_check.py && python3 schedule.py && python3 selftest.py
# 最终树一键验收（WP-12；含预期 FAIL 的基线断言说明，见 WRAP-UP-QA.txt）
bash docs/GDD/run-wrapup-checks.sh
```

> 路径说明：以上均为归档后的最终路径（`docs/g0a-refs/<m>/...`）。脚本以自身位置解析仓库根，`docs/g0a-refs/mX` 与原成员归档目录同深度，命令可直接复跑；三维成员的构建/审计入口见各 `docs/g0a-refs/<m>/REPORT.md`。Blender 位于 `.scratch/blender/squashfs-root/AppRun`，需 `PYTHONHASHSEED=0` 与 `RSB_OUT` 指到自己的 `out/`。
>
> **基线断言提醒（预期 FAIL，不是回归）**：`docs/g0a-refs/m13/verify_m13.py:334-344` 的 `check_repo_clean()` 要求 `src public tools index.html package.json package-lock.json README.md` 的 `git status` 干净，且其 `audit_src.py --check` 的 `audit.json` 固化入库前资产总量（已加载 41 件 933,679 tris / 81,812,412 B）；`docs/g0a-refs/m8/verify_slice_contracts.py:618-625` 的 V-REPO-01 要求 `git diff HEAD` 为空；`docs/GDD-refs/m3/verify_claims.py:288` 的 C24b 要求顶层 51 个 GLB 为 86.0–87.5 MB。WP-04/07/08 按授权落地后（`public/assets` 5 件替换、`src/fonts` + `src/styles.css`、根 `README.md` 追加）这三条只在 `fe0115e` 干净基线成立；最终树以 `docs/GDD/run-wrapup-checks.sh` 的输出（`docs/GDD/WRAP-UP-QA.txt`）与 §7 为准。

---

## 6. 资产入库状态（W0 收尾 · WP-04 / WP-05 / WP-14）

> 结论：5 件 drop-in GLB 已按 W0 裁决覆盖写入 `public/assets/`，与候选源逐字节一致（sha256 相同）；`docs/GDD-refs/m14/art_budget_check.py` 的 41 件已加载库 PASS **23 → 28**（FAIL 18 → 13），顶层 51 件 PASS **30 → 35**（FAIL 21 → 16）。只改这 5 个同名文件，未改任何 JS。逐项证据见 [docs/GDD/canon/asset-integration.md](canon/asset-integration.md)。

**入库 5 件（复制前 → 复制后）**

| # | 资产 | 来源（drop-in 源） | 前字节 | 后字节 | 前 sha256 | 后 sha256 | 闸门（前 → 后） |
|---:|---|---|---:|---:|---|---|---|
| 1 | `public/assets/astronaut.glb` | `docs/g0a-refs/m9/out/astronaut.glb` | 2,176,488 | 476,952 | `4689fb6174a2a023528ea0d3c635eef488bf0be553c138f040f5e1464be39b98` | `d787eb1529103acc80a1de8e19dfd9a0dcb2b8fa56d01a7281f0b475180e64c8` | FAIL → **PASS**（npc） |
| 2 | `public/assets/sol_rover.glb` | `docs/g0a-refs/m9/out/sol_rover.glb` | 2,544,820 | 1,425,688 | `5ec6cc2e75e6840dd60e5e842317a4356b630f158041b950dc3b5f951f034ca0` | `d0fd0b47fc7e7a1ab309594542c3b6a1102c9dfaa62e2efcc47dc6fcc5bfebbd` | FAIL → **PASS**（vehicle） |
| 3 | `public/assets/starship_stack.glb` | `docs/g0a-refs/m9/out/starship_stack.glb` | 2,207,272 | 1,557,856 | `0832f4e3a6157c35d71de9e1b689fd35b49975f1a3dd26e5de82fdab9bbbe2d5` | `e3a506cb0d7a28e67917762d58cf96626ca57d01c1c368694d31123b5690b151` | FAIL → **PASS**（landmark） |
| 4 | `public/assets/drum_crate.glb` | `docs/g0a-refs/m9/out/drum_crate.glb` | 1,883,108 | 1,213,448 | `a28c92f29c28ec170b1fc68352f3b90077c240e323d40a33ec9fa6f954c9b02e` | `91fea243f9fd0d7e1213deaf0ca9be598228f2be2b2378e3382348bfa63d4234` | FAIL → **PASS**（small_prop） |
| 5 | `public/assets/overhead_crane.glb` | `docs/g0a-refs/m16/out/overhead_crane.glb` | 7,328,244 | 2,157,616 | `a946f89937e1bc47791877675cce6f5af459c673db8f4a841d77b28bc92cd229` | `90274fcb8a4c67eb49ff6e84452ee9696b87c766ce13d505797c54d74c3e0d95` | FAIL → **PASS**（cc0_hero） |
| | **合计** | | **16,139,932** | **6,831,560** | | | −9,308,372 B（−57.7%） |

- 逐字节一致：`cmp -s public/assets/<n>.glb <源>` 5/5 返回 0；完整哈希表同时见 `docs/GDD/canon/asset-integration.md` §1 与 `docs/GDD-assets/MANIFEST.json`（46 个 GLB：`drop_in=5`、`needs_wiring=41`、`source_copy_sha256_match=46`、最大单文件 5,281,328 B、无 >100 MB 文件）。
- 逐件规模前→后：`astronaut` 48,610→**11,428** tris / 超预算 3 项→PASS；`sol_rover` 58,456→**31,816**；`starship_stack` 62,996→**41,700**；`drum_crate` 11,664 tris 不变、贴图 raw 16.2→**5.7 MB**；`overhead_crane` 89,964→**22,780** tris（材质 2→7，`light_amber` 命中 `src/world/props.js:150` 的 `/^light_/`）。明细见 `docs/GDD/canon/asset-integration.md` §1.1、§2.1。
- 全库聚合（`docs/GDD-refs/m14/glb_art_audit.py`，已加载 41 件）：81.81 → **72.50 MB**；tris 933,679 → **781,377**；verts 1,261,367 → **1,087,411**；raw RGBA 192.6 → **162.4 MB**；图像数不变（209）；材质名集合 198 → 202。
- 入库后 41 件仍 FAIL 的 13 件（不在 G0-a 返工范围）：`greenhouse, hab_link, hazard_sign, lamp, lander, lox_stand, pipe_kit, portable_generator, rim_rock, spaceport_gate, telemetry_board, telescope, watch_deck`；顶层 51 件另加从未加载的 `arch, rover, tank_farm`（共 16 FAIL）。
- 几何/节点/材质 parity：m9 `docs/g0a-refs/m9/scripts/verify_glb.py` 对入库后的 `public/assets` 4 件复跑 rc=0、`GEOMETRY_PARITY PASS`（bbox Δ=0.0 m；材质名/参数、节点名/变换全同；`drum_crate` 带贴图 primitive 全有 UV）；`overhead_crane` 的 `overhead_crane` / `overhead_crane_trim` 材质名命中 `src/world/props.js:293-294`、`light_amber` 命中 `src/world/props.js:150` 的 `/^light_/`，`carryOnPortal` 复算（`src/world/props.js:1005-1022`，调用 `:2009`）scale 0.7711→0.7712、吊钩离地 6.8526→6.8541 m（+1.5 mm）、冠顶 10.8102 不变（`docs/GDD/canon/asset-integration.md` §3.2）。
- 未入库（仍是 `docs/GDD-assets/` 候选，需 W1 接线）：A1 hub shell + 12 prefab、A2 NPC 16 件、A3 招牌面板 / signs_kit、A4 货舱 pod / 绞盘、A5 `overhead_crane_lod1.glb`、A7 KS-2、A8 M-2 系列；逐资产来源 / sha256 / tris / verts / 材质 / 类别 / 接线点见 `docs/GDD-assets/MANIFEST.json`、`docs/GDD-assets/INTEGRATION.md`（WP-05）与 `docs/GDD/canon/asset-code-verify.md`（WP-14）。
- 复跑（仓库根）：`python3 docs/GDD-refs/m14/art_budget_check.py --repo .` → `SUMMARY assets=51 pass=35 fail=16 (exit 1)`（41 件口径 `pass=28 fail=13`）；`python3 docs/GDD-refs/m14/glb_art_audit.py --repo .`。

---

## 7. 收工验证（最终树）

| 检查 | 命令（仓库根） | 结果 | 证据 |
|---|---|---|---|
| 字体 P0-1 | `python3 tools/build_fonts.py --check` | **rc=0**：inventory 1051 非 ASCII / 70 文件；950/950 界面汉字（缺 0）；965 码位 | [docs/GDD/FONTS-FIX.md](FONTS-FIX.md) |
| 资产预算（最终树） | `python3 docs/GDD-refs/m14/art_budget_check.py --repo .` | 顶层 51 件 35 PASS / 16 FAIL；已加载 41 件 **28 PASS / 13 FAIL**（剩余 13 件为既有超预算资产，非回归） | [docs/GDD/canon/asset-integration.md](canon/asset-integration.md) |
| 资产 parity / 代码契约 | m9 `docs/g0a-refs/m9/scripts/verify_glb.py` / m4 parity 对账（`docs/GDD/canon/asset-integration.md` §3.2）/ WP-14 `docs/GDD/canon/verify_asset_code_contracts.py` | `GEOMETRY_PARITY PASS`；WP-14 `PASS=22 / WARN=3 / INFO=4 / FAIL=0`（硬契约 5/5 过，3 条待办见 §8） | `docs/GDD/canon/asset-integration.md`、`docs/GDD/canon/asset-code-verify.md` |
| W0 决策登记 | D1–D13 最终裁决 + 机读 JSON（`unresolved: []`） | 13/13 | `docs/GDD/W0-DECISIONS.md`、`docs/GDD/canon/w0-decisions.json` |
| 切片规格 v2 / 世界地图 v2 | 权威合并 / 重算 §3.4 与 980 m 修复版 / 2AA face≤691.0 m | 见文档 | `docs/GDD/canon/slice-spec-v2.md`、`docs/GDD/canon/world-map-v2.md` |
| 一键 QA harness | `bash docs/GDD/run-wrapup-checks.sh` | 输出见 `docs/GDD/WRAP-UP-QA.txt`（含下注「预期 FAIL」步骤的如实标记） | `docs/GDD/WRAP-UP-QA.txt` |
| 一致性扫描 | `python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md` | 见报告总判定（A 旧值 / B 链接 / C 必需文件与关键值 / D 路径残留） | `docs/GDD/CONSISTENCY-REPORT.md` |
| 文档链接 | 根 `README.md`、`docs/GDD/README.md` 与本文所有相对链接 | 全部可达（0 死链；WP-08 链接检查 + 本文路径检查） | `docs/GDD/README.md`、本文件 |
| `git status` 摘要 | `git status --porcelain` | tracked M：5 个 `public/assets/*.glb`、`.gitignore`、`src/fonts/LICENSES.md`、`src/fonts/ibm-plex-sans-400-700.woff2`、`src/fonts/noto-sans-sc-400-700.woff2`、`src/styles.css`、根 `README.md`（WP-08 追加后）；未跟踪：`docs/GDD/`、`docs/GDD-refs/`、`docs/GDD-assets/`、`docs/g0a-refs/`；`.scratch/`、`.ultramath/` 已由 `.gitignore` 忽略；无 >100 MB 文件、无密钥 | `docs/GDD/PUSH-MANIFEST.md` |

> **预期 FAIL（基线断言，不是回归）**：`docs/g0a-refs/m13/verify_m13.py:334-344` 的 `check_repo_clean()` 要求 `src public tools index.html package.json package-lock.json README.md` 的 `git status` 干净，且其 `audit_src.py --check` 的 `audit.json` 固化入库前资产总量（已加载 41 件 933,679 tris / 81,812,412 B）；`docs/g0a-refs/m8/verify_slice_contracts.py:618-625` 的 V-REPO-01 要求 `git diff HEAD` 为空；`docs/GDD-refs/m3/verify_claims.py:288` 的 C24b 要求顶层 51 个 GLB 为 86.0–87.5 MB（入库后实测 77.48 MB）。WP-04/07/08 按授权落盘后这些断言**必然不成立**——只在 `fe0115e` 干净基线复跑才 PASS；最终树的无基线假设验收以 `docs/GDD/run-wrapup-checks.sh` 其余步骤、`check-consistency.py`、`build_fonts.py --check` 与本表为准。

---

## 8. 遗留未验证

- **无 node / Chromium 运行时**：未做 Three.js / Electron 实际加载、draw call / 显存 / 帧率、材质重染、UI / 音频 / 切片实机验收；本轮所有 PASS 来自 Python 静态复算、GLB 结构解析或 Blender / Cycles 离线渲染（预览图仅 700×860 / 24 spp）。
- **5 件入库资产**：只验证到字节一致 + 预算闸门 + 几何 / 节点 / 材质 parity；`overhead_crane` 新件节点名与旧件不同（游戏按材质名与 Box3 落位，静态核对通过）；引擎内观感、贴图极近景锐度、低边数圆周近景折线感、LOD 盲测未验证；未跑 node 版 `audit_double_sided.mjs --check`（m16 以等价判据替代）。
- **入库资产契约待办（WP-14）**：5/5 硬契约 PASS（`PASS=22 / WARN=3 / INFO=4 / FAIL=0`），但发现 3 条 W1 待办：① `SHEET_MATERIALS` 白名单漂移（`tools/audit_double_sided.mjs --check` 预测 exit 1；WP-04 新增 2 个 stale `overhead_crane`/`overhead_crane_trim`，另有 7 `rocket_*` + 15 `sol_*` 为 HEAD 既有漂移）；② `public/assets/LICENSE-overhead_crane.txt` 溯源仍写旧 CC0 件（7,328,244 B / 89,964 tris / 2 材质），与入库的 m16 原创返工件不符；③ 新 crane 的 `crane_hazard` / `crane_decal` / `crane_steel` 会被 `src/world/props.js:1638,1641` 与 `src/world/assets.js:42-48` 的全局 pass 运行期改写（观感未实机验证）。均未改 `src/`。
- **未接线资产**：`overhead_crane_lod1.glb` 与 `docs/GDD-assets/` 其余候选（hub / NPC 16 件 / 招牌 / 货舱 / 绞盘 / KS-2 / M-2）未入 `public/assets/`，需 W1 按 `docs/GDD-assets/INTEGRATION.md` 接线；13 件已加载资产仍超预算。
- **W1 代码补丁未落 src**：`src/slice/firstNightData.js` 尚未创建（W1 新建）；D3 并网集合（加 launch）、D4 `PULSE.states` 重排、D7 `hardStop=1080` 口径、D9 `LOADOUTS[1].apply` inertial modifier、B3 `src/world/storm.js` 的 `arm(lead,heading)` / `impactIn` 与 `:289` 排队修复，均只在 `docs/GDD/canon/W1-PATCH-KIT.md` / `docs/GDD/canon/firstNightData.patch.md` / `docs/GDD/canon/slice-spec-v2.md` 中以 patch 文本给出，未改源码。
- **D1 / D2 / D10 后续**：D1 后脉冲黄金表与 m12 `g0_check.py` 的 A8/A12 期望值须用 B3 时间线重跑；D2 trust 统一事件表后按双口径重算（验收夹具暂保留 85.3/63.3/68.7/31.5）；D10 的「从 load>LOSS 起 ≥1.8×」已定口径，对应验收脚本在 W1 落表时同步。
- **字体**：浏览器 `wght-probe` / `hud-audit-probe` 未跑；`tools/build_fonts.py` 非 `--check` 重建会误删 `src/dispatch.css` 引用的 `oxanium.woff2` / `zcoolqingkehuangyou.woff2`（已从 HEAD 原字节恢复）——CI 只能跑 `--check`，W1 修 keep 集合；`IBM Plex Sans` 上游字节变化未逐字形比对。
- **存量 P0 主张**：`docs/GDD/W0-CLAIM-AUDIT.md` 审计范围内字体验收后仍剩 **9 条 P0**（P0-2 ×3：Roadster/Starman、Optimus、Starship/Flight 5 免责；P0-3 ×4：涂装 7→8、计时路线 3→4、验证表缺 5 模式、在线 demo 旧标题；P0-13 ×2：无 CI、Steamworks=0），未改 Store-copy / README / VERIFICATION 与游戏代码，待法务 / 主设签署；IP / Store-copy 未签署。
- **发布**：未执行 `git commit` / `git push`（由协调者按 `docs/GDD/GIT-PUSH-PLAN.md` / `docs/GDD/PUSH-MANIFEST.md` 执行）。
- **历史参考数据未动**：`docs/GDD-refs/` 与 `docs/g0a-refs/` 的源报告 / 黄金快照保持原样；B7 的地图修复以 `docs/GDD/canon/final_metrics_fixed.py` 另存并重算（WP-03），未改 `docs/GDD-refs/m12/final_metrics.py`。
