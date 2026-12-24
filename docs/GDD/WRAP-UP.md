# RED STARBASE · 赤星基地 / 余晖行动 — W0 收工总说明（第四轮蜂群 `smy1pw9gt`）

> 日期：2026-12-24 · 基线：`main @ fe0115e`（`fe0115eaab765aa850e36e478238bddfb0306c7b`）
> 本文件是三轮 GDD 蜂群 + 本轮 16 个 W0 收工工作包的**总入口与「声明—证据—状态」台账**：每条「已落地 / 已入库 / 已修」都绑定可复跑的脚本、sha256 或可检索的证据文本；**机器校验**：`python3 docs/GDD/canon/verify_wrapup_claims.py`（校验 §8 证据锚点表、本轮产物是否存在、相对链接、5 件入库 GLB 的 sha256、D1–D13 覆盖）。
> **一句话结论：GDD 01–17 章、切片规格与第三轮 G0-a 精工包（16/16 验收）已收口；W0 的 D1–D13 全部裁决落册；5 件 GLB 已覆盖入库 `public/assets/`；字体 P0-1 已修（`--check` rc=0）。游戏 JS 接线（W1）、运行时验证、IP / Store-copy 签署与 git 推送仍未做 —— 见 §4。**

---

## 0. 一页结论

1. **三轮蜂群 + 本轮收工**：第 1 轮 `smy1hbekp`（8 人 → 4 份验收）→ 第 2 轮 `smy1hm2bk`（16 人 → 14 份验收 + 1 份交付未及提交 + 1 份无报告）→ 第 3 轮 `smy1jjz8j`（**16/16 验收**，3 份首轮退回返工后通过；8 个 3D 资产 A1–A8 + 8 个系统模型 B1–B8）→ 本轮 `smy1pw9gt`（16 个 W0 收工 WP）。文件地图见 §1。
2. **文档已收口**：`docs/GDD/` 01–17 章 + `README.md` / `SLICE-PLAN.md` / `BACKLOG.md` / `GATES.md` / `SLICE-GUARDRAILS.md` / `G0-A-PACK.md`；W0 的 13 条冲突（D1–D13）在 `docs/GDD/W0-DECISIONS.md` 逐条裁决（`unresolved: []`），切片权威口径见 `docs/GDD/canon/slice-spec-v2.md`，地图权威口径见 `docs/GDD/canon/world-map-v2.md`（§3）。
3. **资产已入库**：`public/assets/` 的 5 件 GLB 已用 `docs/g0a-refs` 源文件逐字节覆盖（astronaut / sol_rover / starship_stack / drum_crate / overhead_crane）；41 件已加载预算闸 PASS **23 → 28**、51 件全库 PASS **30 → 35**（0 回归）；几何/节点/材质 parity 与代码契约 PASS（`FAIL=0`，另有 3 条 W1 待办）。见 §2.2。
4. **字体 P0-1 已修**：`python3 tools/build_fonts.py --check` 由 rc=1（缺 333 个汉字）变为 **rc=0**，950/950 界面汉字进入 Noto Sans SC 子集（`docs/GDD/FONTS-FIX.md`）。
5. **未做（红线，别读成已完成）**：游戏 JS 接线未做（`src/slice/*` 未建、`src/world/storm.js` 未打补丁）；无 node / Chromium 运行时验证；IP / Store-copy 待法务 / 主设签署（`W0-CLAIM-AUDIT.md` 只给证据与建议文本，剩余 9 条 P0）；未 git commit / push；无真人盲测。见 §4。
6. **下一步**：W0 = 签署 + 协调者按 `docs/GDD/GIT-PUSH-PLAN.md` 推送；W1 = 按 `docs/GDD/canon/W1-PATCH-KIT.md` / `firstNightData.patch.md` 落地补丁（G0-a 排期 **41.0 pd**、缓冲 **48.3%**，D5）。见 §5。

---

## 1. 三轮蜂群成果与文件地图

### 1.1 轮次总览

| 轮 | 蜂群 | 规模 | 结果（原文口径） | 归档位置 |
|---|---|---|---|---|
| 第 1 轮 | `smy1hbekp` | 8 人 | 4 份验收（m2、m1、m8、m4）；m3 D2′ 平衡审计草稿；m6 仅 `comps.json` | `docs/GDD-refs/smy1hbekp/{m1,m2,m3,m4,m6,m8}/` |
| 第 2 轮 | `smy1hm2bk` | 16 人 | 14 份验收 + 1 份交付未及提交（m11，协调者复跑通过、未走正式验收）+ 1 份无报告（m13 缺席，第三轮 B1 补齐为 `17-tech-architecture.md`）；产出 GDD 01–16 + 计划 / 闸门 | `docs/GDD/` + `docs/GDD-refs/m1…m16/` |
| 第 3 轮 | `smy1jjz8j` | 16 人 | **16/16 验收**（m2 A1、m3 A4、m6 A3 首轮退回、返工后通过；其余 13 份首轮通过）；8 个三维资产（A1–A8）+ 8 个系统模型（B1–B8）；归档 118 MB + 精选资产 63 MB | `docs/g0a-refs/m1…m16/`、`docs/GDD-assets/`、`docs/GDD/G0-A-PACK.md`、`docs/GDD/17-tech-architecture.md` |
| 第 4 轮（本轮收工） | `smy1pw9gt` | 16 人 | W0 D1–D13 裁决落册、canon 权威页、5 件资产入库、字体 P0-1 修复、QA harness、一致性扫描、claim audit、推送计划、W1 补丁包 | `docs/GDD/` 新增文件 + `docs/GDD/canon/` + `docs/GDD-assets/MANIFEST.json` + `public/assets/` 5 件 + `src/fonts` / `src/styles.css` |

### 1.2 文件地图（按目录）

| 路径 | 内容 | 权威 / 来源 |
|---|---|---|
| `docs/GDD/01-high-concept.md` … `15-risk-gates-redteam.md` | 15 章 GDD 正稿（章节索引与各章验收见 `docs/GDD/README.md` §1） | 第二轮 `smy1hm2bk` m3/m6/m2/m7/m12/m8/m4/m9/m10/m14/m5/m15/m16/m1 |
| `docs/GDD/16-slice-15min.md` | 15 分钟切片《SOL 388 · 风墙》实施规格（风暴相位以 B3 修正为准，文末 :1112 勘误） | 第二轮 m1；第三轮 B3 勘误 |
| `docs/GDD/17-tech-architecture.md` | 技术架构与性能预算（补 m13 缺口） | 第三轮 B1 m13 |
| `docs/GDD/README.md` | GDD 总入口：章节索引、裁决表 A1–A14、存量 P0、指标速查、复跑命令（WP-08 文末追加「收工状态」） | 协调者 + WP-08 |
| `docs/GDD/SLICE-PLAN.md` | G0-a / G0-b 合并实施计划与排期（文末 :231-232 B3/B2 勘误） | 协调者 |
| `docs/GDD/BACKLOG.md` | 合并 Backlog（阶段 0 + G0-a / G0-b + G1…） | 协调者 |
| `docs/GDD/GATES.md` / `SLICE-GUARDRAILS.md` | G0–G4 共 35 条预注册判据 / 切片硬边界与 8 问 | m16 |
| `docs/GDD/G0-A-PACK.md` | 第三轮 G0-a 精工包验收总结；§4 冲突清单（本轮逐条标注「已裁决（W0-DECISIONS）」）；§5 复跑入口（最终 `docs/g0a-refs/...` 路径）；§6 资产入库状态 / §7 收工验证 / §8 遗留未验证 | 协调者 + WP-09 |
| `docs/GDD-refs/` | 第二轮参考实现 / 数据 / 脚本归档（`m1…m16/`）+ 第 1 轮 `smy1hbekp/` | 第 1–2 轮 |
| `docs/g0a-refs/` | 第三轮 16 成员完整报告 / 脚本 / 审计 / 黄金 JSON / GLB / 预览（118 MB） | 第 3 轮 `smy1jjz8j` |
| `docs/GDD-assets/` | 第三轮精建资产候选 GLB + 精选预览（63 MB）+ `README.md`；本轮新增 `MANIFEST.json` / `INTEGRATION.md` / `build_manifest.py` | 第 3 轮 + WP-05 |
| `public/assets/` | 运行时资产库；本轮覆盖 5 件 GLB | WP-04 |
| `docs/GDD/canon/` | 本轮权威落地：`w0-decisions.json`、`slice-spec-v2.{md,json}`、`world-map-v2.{md,json}`、`final_metrics_fixed.py`、`asset-integration.md`、`asset-code-verify.md` + `verify_asset_code_contracts.py`、`W1-PATCH-KIT.md` + `firstNightData.patch.md` + `verify_w1_kit.py`、`verify_wrapup_claims.py` | 本轮 |
| `docs/GDD/` 新增根文件 | `W0-DECISIONS.md`、`WRAP-UP.md`、`FONTS-FIX.md`、`W0-CLAIM-AUDIT.md`、`PUSH-MANIFEST.md` + `push_manifest_scan.py`、`GIT-PUSH-PLAN.md`、`run-wrapup-checks.sh`、`WRAP-UP-QA.txt`、`check-consistency.py`、`CONSISTENCY-REPORT.md` | 本轮 |

---

## 2. 本轮收工产物 · 状态台账（已落地 / 已入库 / 已修）

### 2.1 已落地（文档与规格）

| WP | 产物 | 结论 / 关键值 | 证据 |
|---|---|---|---|
| WP-01 | `docs/GDD/W0-DECISIONS.md` + `docs/GDD/canon/w0-decisions.json` | D1–D13 逐条裁决（最终裁决、精确数值/口径、影响文件 file:line、是否需 W1 补丁、验收方式）；`decision_count: 13`、`unresolved: []` | E49–E53 |
| WP-02 | `docs/GDD/canon/slice-spec-v2.md` + `.json` | `firstNightData.js` 字段级 v2 规格（canonical-for-W1）：B3 风暴 / 13 探针 / impactIn、B2 黄金表（21 行，`pulseAvg 71.021` / `pulseMin 42.540`，trust 40→70）与 R05 双口径、B4 LOADOUTS、B6 六段 168 s + 角色映射、D3/D4/D7/D10/D13 | E54–E55 |
| WP-03 | `docs/GDD/canon/world-map-v2.md` + `.json` + `final_metrics_fixed.py` | 补 4 个 E/W 连接角后重算 §3.4 行驶时间表（6 格修正 **16.6–27.7%** 高估，hub↔hub 2 格 0.6%）；2AA **face ≤ 691.0 m**（r=690.988）；980 m 修复版（C2=310、C3=820、face=980、R_PETAL=560、blade-in 120 m、collar +6.6 m、外环 940/910/945/900/945） | E56–E59 |
| WP-04 | `public/assets/` 5 件覆盖 | 见 §2.2（sha256 / 字节 / 预算闸 / parity） | E60–E63 |
| WP-05 | `docs/GDD-assets/MANIFEST.json` + `INTEGRATION.md` | 46 GLB / 43,507,748 B / 393,545 tris / 554,439 verts / 259 材质；46/46 sha256 与 `docs/g0a-refs` 源一致、46/46 m14 解析与成员审计一致；`drop_in: 5` / `needs_wiring: 41`（41/41 在 `src/` 零引用）；无 >100 MB（最大 `signs/signs_kit.glb` 5,281,328 B） | E64–E67 |
| WP-06 | `.gitignore`（+29 行）+ `docs/GDD/PUSH-MANIFEST.md` + `push_manifest_scan.py` | 拟提交集 1,632 文件 / 254,454,161 B（242.67 MiB，15:50Z 快照，最终以该文件为准）；**无 >100 MiB 文件**（最大 `old_overhead_crane.glb` 7,328,244 B）；**密钥 / 敏感文件扫描 0 命中**；`docs/g0a-refs/*/{out,previews}/` 二进制忽略、元数据保留（+ `m11/out/sol_kestrel.glb` 例外） | E68–E69 |
| WP-07 | 字体 P0-1 重建 | 见 §2.3（`--check` rc=1→0；950/950 汉字） | E38–E40, E48 |
| WP-08 | 根 `README.md` 追加「3A 路线 GDD 与 G0-a 精工包」；`docs/GDD/README.md` 追加「收工状态」 | 既有行未动；相对链接全部可达 | E83–E84 |
| WP-09 | `docs/GDD/G0-A-PACK.md` 收尾 | §4 每条冲突标注「已裁决（W0-DECISIONS）」并链接登记册；§5 复跑命令改最终 `docs/g0a-refs/...` 路径；新增「6 资产入库状态」「7 收工验证」「8 遗留未验证」 | E78–E82 |
| WP-11 | `docs/GDD/W0-CLAIM-AUDIT.md` | **10/10 成立**；字体验收后**剩余 9 条 P0**（P0-2×3、P0-3×4、P0-13×2）；逐条 file:line + 建议文本（待法务/主设签署）；未改 Store-copy / 游戏代码 | E70–E71 |
| WP-12 | `docs/GDD/run-wrapup-checks.sh` + `docs/GDD/WRAP-UP-QA.txt` | 一键 QA harness 最终实跑（15:58:25–15:59:02Z）：**LIVE 35 步 30 PASS / 5 FAIL**（白名单 pre-W0 黄金漂移：m13_verify、m8_verify、m8_selftest、**m15_selftest**、m9_audit_pack）+ **FROZEN 9/9 PASS**（HEAD 干净克隆；F01 把 `docs/GDD/README.md` 由 live 38,943 B 还原为 golden 前缀 28,762 B）→ **VERDICT: PASS (known drift)，exit 0**；evidence guard 跑前快照、跑后还原被改写的 `docs/g0a-refs` 证据 | E87–E94 |
| WP-13 | `docs/GDD/check-consistency.py` + `docs/GDD/CONSISTENCY-REPORT.md` | 最终跑（15:57:18Z）**总判定 PASS**：A 旧值残留（55 篇 md，命中 56 行全部白名单/勘误/对照、未登记 0，白名单 7 条）/ B 链接（175 条，0 未登记死链，历史基线死链 11 已登记）/ C 必需文件 25/25、收尾标记 0 失败、D1–D13 13/13、关键值 55/55、资产 sha256 5/5 / D `smy1jjz8j` 旧路径 0 命中 | E85–E86 |
| WP-14 | `docs/GDD/canon/asset-code-verify.md` + `verify_asset_code_contracts.py` | 5/5 硬契约 PASS（**FAIL=0**；PASS 22 / WARN 3 / INFO 4）；3 条待办见 §4.3（`SHEET_MATERIALS` 漂移、LICENSE 溯源、crane 新材质压色） | E72–E74 |
| WP-15 | `docs/GDD/GIT-PUSH-PLAN.md` | 仓库 `funny8kids/mars-rover-3d`（remote 名 `omm`）· `main @ fe0115e`；推荐 5 个提交（C1 忽略规则 → C2 资产 → C3 字体 → C4 docs 四目录 → C5 根 README）+ 中文 conventional 提交信息 + 提交前 / 推送后检查清单；只读规划 | E75 |
| WP-16 | `docs/GDD/canon/W1-PATCH-KIT.md` + `firstNightData.patch.md` + `verify_w1_kit.py` | W1 两文件精确 patch：`src/slice/firstNightData.js`（D3/D9/D4/D2/K–01/D7，6 hunk）+ `src/world/storm.js`（`storm_patch.diff` 8 锚点 / 7 hunk，含 `:289` 排队修复）+ 配套 `main.js` exact old→new；静态断言 **60/60 PASS**（first-night 41/41、storm 17/17），未打补丁基线 30/41 + 2/17 | E76–E77 |
| WP-10 | `docs/GDD/WRAP-UP.md` + `docs/GDD/canon/verify_wrapup_claims.py` | 本文件（声明—证据—状态台账）+ 只读机器校验脚本（`--wrapup` 可指任意 md） | — |

### 2.2 已入库（5 件 drop-in GLB → `public/assets/`）

| 资产 | sha256（`fe0115e` 入库前） | sha256（入库后 = `docs/g0a-refs` 源） | 字节 前 → 后 | tris 前 → 后 |
|---|---|---|---|---:|
| `astronaut.glb` | `4689fb61…` | `d787eb15…` | 2,176,488 → 476,952 | 48,610 → 11,428 |
| `sol_rover.glb` | `5ec6cc2e…` | `d0fd0b47…` | 2,544,820 → 1,425,688 | 58,456 → 31,816 |
| `starship_stack.glb` | `0832f4e3…` | `e3a506cb…` | 2,207,272 → 1,557,856 | 62,996 → 41,700 |
| `drum_crate.glb` | `a28c92f2…` | `91fea243…` | 1,883,108 → 1,213,448 | 11,664（不变）；tex 16.2 → 5.7 MB |
| `overhead_crane.glb` | `a946f899…` | `90274fcb…` | 7,328,244 → 2,157,616 | 89,964 → 22,780（材质 2 → 7） |

- 合计 16,139,932 → 6,831,560 B（−9,308,372 B，−57.7%）；源文件：m9 `docs/g0a-refs/m9/out/{astronaut,sol_rover,starship_stack,drum_crate}.glb`、m16 `docs/g0a-refs/m16/out/overhead_crane.glb`；`cmp` 5/5 逐字节一致。
- 预算闸（`docs/GDD-refs/m14/art_budget_check.py`）：**41 件已加载 PASS 23 → 28**（FAIL 18 → 13）；**51 件全库 PASS 30 → 35**（FAIL 21 → 16）；修好 5 件、0 回归。资产库聚合（`glb_art_audit.py`，已加载 41 件）：81.81 → 72.50 MB（−11.4%）；tris 933,679 → 781,377（−16.3%）；verts 1,261,367 → 1,087,411（−13.8%）；raw RGBA 192.6 → 162.4 MB。
- parity：m9 `verify_glb.py` 4 件 **rc=0 `GEOMETRY_PARITY PASS`**（bbox Δ 0.0 m；材质名 / 参数 / 节点名 / 变换全同）；`overhead_crane` 材质名契约命中（`overhead_crane` / `overhead_crane_trim` / `light_amber`），`carryOnPortal` 吊钩离地 6.8526 → 6.8541 m（+1.5 mm）、冠顶 10.8102 不变。
- 台账：`docs/GDD-assets/MANIFEST.json`（46 GLB 逐件：路径 / 来源 WP / sha256 / 字节 / tris / verts / 材质数 / 类别 / 接入方式）+ `docs/GDD-assets/INTEGRATION.md`（逐资产接线点 file:line、共性坑、未验证项）。注：`docs/GDD-assets/README.md` 的「未写入 `public/assets/`」是第三轮时点说明，W0 收工时点 5 件已入库存档（见 `INTEGRATION.md` §1）。
- 静态代码契约：`docs/GDD/canon/asset-code-verify.md`——**FAIL=0**（PASS 22 / WARN 3 / INFO 4）；3 条待办见 §4.3。

### 2.3 已修（字体 P0-1）与改动边界

- **P0-1 字体子集**：`python3 tools/build_fonts.py --check` rc=1（950 汉字缺 333）→ **rc=0**（950/950 汉字入子集，cmap 633 → 965 码位）。改动 4 个文件：`src/styles.css`（40,995 → 43,359 B，仅 FONTS 段 2 行，后 sha256 `e58d91c6…`）、`src/fonts/noto-sans-sc-400-700.woff2`（169,800 → 255,124 B）、`src/fonts/ibm-plex-sans-400-700.woff2`（39,704 → 45,712 B）、`src/fonts/LICENSES.md`（27,549 → 14,642 B）。详见 `docs/GDD/FONTS-FIX.md`。
- **重要残留**：`build_fonts.py` 非 `--check` 重建会删除 `src/dispatch.css:1-2` 引用的 `oxanium.woff2` / `zcoolqingkehuangyou.woff2`（本轮已从 HEAD 原字节恢复并补回 OFL 授权）；W1 修 keep 集合前，CI **只跑 `--check`**（FONTS-FIX §4）。
- **5 件 GLB 替换**：见 §2.2。
- **本轮 tracked 文件改动边界**（`git status --porcelain` 应只见这 11 件 M + 4 个未跟踪 docs 目录）：`.gitignore`（WP-06）、`README.md`（WP-08 文末追加）、`public/assets/{astronaut,sol_rover,starship_stack,drum_crate,overhead_crane}.glb`（WP-04）、`src/styles.css` + `src/fonts/{LICENSES.md,ibm-plex-sans-400-700.woff2,noto-sans-sc-400-700.woff2}`（WP-07）。**`src/*.js` 零改动**；`docs/GDD/01–16` 正文、`docs/GDD-refs/`、`docs/g0a-refs/` 不动。

---

## 3. W0 裁决摘要（D1–D13）

> 逐条完整登记（精确数值 / 口径 / 影响 file:line / W1 补丁清单 / 验收命令）见 `docs/GDD/W0-DECISIONS.md` 与 `docs/GDD/canon/w0-decisions.json`；本节为索引，细节以登记册为准。

| # | 最终裁决（结论句） | 关键数值 / 口径 | 需 W1 补丁 |
|---|---|---|---|
| D1 | 风暴时间线**以 B3 为准**（含 `WATCH_CREEP` 真实存在） | watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **125.567 s**；生活舱起尘 7:49.2 / 清 8:42.6；观星丘 7:54.8 / 8:46.8；`impactIn` 用 B3 P-STORM（最大误差 0.046 s）；旧 131.41 s / 8:08 / 9:01 / 9:56 / 7:54.5 / 8:48.5 作废 | 是（`storm.js` 补丁 + B3 重跑黄金表） |
| D2 | trust 评分：G0-a 验收夹具锁定 **85.3 / 63.3 / 68.7 / 31.5**；R05 不一致按 B2 账本口径另记 | 账本：**62.5 / 67.9 / 31.9**（纯算术）、**62.5 / 67.1 / 29.7**（真实动力学）；W1 统一事件表后重算，不得两套并存 | 是（数据 / 验收口径） |
| D3 | 二选一选「**补 launch 使 6/6 可达**」，不改验收文案为 5/5 | `onlineAtStart = ['hub','launch','motor','comms','industry']`，`links = ['science','habitat']` → district 4 + 2 = **6/6**；`GRID_COUNT` = 7 teleport − 1 = 6（`src/main.js:90`）；`districtRigs()` 排除 hub（`:993`）；保留 `onGridComplete` 的 `!slice` 守卫（`:1136-1141`） | 是（`firstNightData.js` + 守卫） |
| D4 | `PULSE.states` 顺序改为 **CRITICAL → THRIVING → STEADY → STRAINED**（首个匹配即命中） | 按 `verify_slice.py:62-68`；hold 0/3/3/2；`STRAINED` 的 `otherwise` 放最后 | 是（数据表重排） |
| D5 | 采纳 X-04：G0-a 只用 m1 SlicePulse；m2 CP-01..07（11.0 pd）移 G0-b W4 | 排期 **52.0 → 41.0 pd**；缓冲 **29.0 pd = 48.3%**（baseline 30% 作废） | 否（范围 / 排期） |
| D6 | 维持 A7：Rig 9 槽预览 + 400 PT 钱包留 G0-b，G0-a 只用 m1 两卡（motor / inertial） | 无钱包 / PT / 9 槽屏；m4 整包 15.0 pd 留 G0-b W4 | 否（范围） |
| D7 | `hardStop` 统一 **1080 s（18:00）**；慢档 ≤18:00；22:00 只作测试会话墙钟 | `draft-firstNightData.js:44` 已是 1080；`report` deadline 900 s（15:00） | 否（文案口径） |
| D8 | m8 `radio.PA-102.dur` 25 → 18，以 `slice.scripts` 合计 **168 s** 为准 | 18/20/20/15/75/20 = 168 s；`slice.voSeconds` 150 → 168；改数据须同步 m8 旧锚点 | 是（m8 数据 / canon 引用） |
| D9 | `LOADOUTS[1].apply` 空函数实现独立 inertial modifier，**禁止 `perks.add('comms')`** | `{navDecayMul: 0.45, navLandMul: 1.25}`（`NAV.DECAY ×0.45`、`NAV.LAND_R ×1.25`）；G0-b 在 RigSpec 增 `navLandMul`（默认 1.0） | 是（切片代码 + 数据） |
| D10 | 二选一选「**从 load > LOSS（dust > 0.30）起 ≥1.8×**」（保留 1.8×，不降 1.5×） | motor 1.550 s / inertial 2.850 s = **1.839×** PASS；首尘口径 2.192 / 3.492 = 1.593× 只作参考、不作判据 | 否（验收文案） |
| D11 | 1.0 默认 2AA 按 m16：3 城区 ≤1.5 km² → **face ≤ 691.0 m**（r=690.988）；4.083 km² 归 P3A/G2 后；980 m 用 B7 修复版 | C2=310、C3=820、face=980、R_PETAL=560、blade-in 120 m、collar +6.6 m、外环地标 r=940/910/945/900/945 | 否（设计范围；WP-03） |
| D12 | `final_metrics.py:50-54` 的 `c1_angles` 补 4 个 E/W 连接角并重发 §3.4 行驶时间表 | 缺角 9.87° / 170.13° / 189.87° / 350.13°；6 格高估 139–215 m（**16.6–27.7%**）修正；hub↔hub NE↔SW、SE↔NW 1622 → 1612.1 m；不改原文件，修复版在 `canon/` | 否（文档 / 脚本；WP-03） |
| D13 | 跳过 = **点击 / E（播放 ≥2 s）**；Tab 归 Pulse 全屏；不抢空格（手刹） | 切片及 1.0 统一；同步 m8 §4.5 / m11 audio-spec 文案 | 是（输入绑定 + 文案） |

---

## 4. 明确未做与未验证

### 4.1 未做（本轮授权外，归 W1 或协调者）

- **游戏 JS 接线未做**：`src/slice/` 尚未创建（`src/slice/firstNightData.js`、`pulse.js`、`firstNight.js`… 均未建）；`src/world/storm.js` 未应用 `docs/g0a-refs/m14/storm_patch.diff`；`src/main.js` 未改。补丁文本见 `docs/GDD/canon/W1-PATCH-KIT.md` / `firstNightData.patch.md`。
- **IP / Store-copy 未改**：`docs/Store-copy.md`、`docs/VERIFICATION.md`、根 `README.md` 既有行、在线 demo 标题等仍带 P0-2 / P0-3 问题；`docs/GDD/W0-CLAIM-AUDIT.md` 只给证据与建议文本，待法务 / 主设签署。
- **未 git commit / git push**：协调者统一执行（见 `docs/GDD/GIT-PUSH-PLAN.md`、`docs/GDD/PUSH-MANIFEST.md`）。
- **无真人盲测**：G0 的 8 问阈值仍是预注册标准，尚未采集。
- **未改历史章节与参考归档**：`docs/GDD/01–16` 正文（除已登记的文末勘误）、`docs/GDD-refs/`、`docs/g0a-refs/` 不动；新口径只写 `canon/` / 新文件 / 文末勘误（一致性扫描白名单见 `docs/GDD/CONSISTENCY-REPORT.md`）。
- **地图大版本未落地**：4.083 km² 归 P3A/G2 后；980 m 缩尺仅给修复版参数（`docs/GDD/canon/world-map-v2.md`），未改 `src/`。
- **G0-b 项未做**：m4 Rig 9 槽预览 + 400 PT 钱包、m2 CP-01..07、m14 美术 P0、m11 音频、m7 切片合同规则等（按 `SLICE-PLAN.md` §2 留 G0-b）；`docs/GDD-assets/` 其余 41 件候选资产（hub / NPC / 招牌 / 货舱 / 绞盘 / KS-2 / M-2 / crane LOD1）未接线。

### 4.2 未验证（本 VM 无法验证 / 只有静态证据）

- **无 node / node_modules / Chromium / Blender**：未运行游戏、未做 CDP / 构建 / 真实帧率与内存测量；数值由 Python 参考实现与静态审计复算（见 `docs/GDD/README.md` §6）。
- **资产未在 Three.js / Electron 运行时加载**：draw call、LOD 切换、材质名重染只做静态核对；静态契约 5/5 通过（FAIL=0）但仍有 §4.3 的 3 条待办。引擎内观感、贴图极近景锐度、LOD 盲测未验证。
- **字体未做浏览器渲染复测**：`wght-probe` / `hud-audit-probe` 需要 Chromium（FONTS-FIX §7）；`IBM Plex Sans` 上游字节变化未逐字形比对。
- **外部价格锚点**来自 2026-12 网页检索，采购前需复核；**人日**均为估算，不是实测速率。
- **授权改动后的历史基线脚本预期 FAIL（非回归，只在 `fe0115e` 干净基线成立）**（`docs/GDD/WRAP-UP-QA.txt` 实测：LIVE 5 FAIL = m13_verify / m8_verify / m8_selftest / m15_selftest / m9_audit_pack，均白名单；FROZEN 9/9 PASS；VERDICT PASS (known drift)，exit 0；m15 `selftest.py` 因 golden 记录 `docs/GDD/README.md` 追加前 sha256 而漂移）：`docs/g0a-refs/m13/verify_m13.py:334-344` 的 `check_repo_clean()`（工作树已按授权变脏）、`audit_src.py --check` / `budget_model.py --check`（`audit.json` 固化入库前资产总量 933,679 tris / 81,812,412 B）、`docs/g0a-refs/m8/verify_slice_contracts.py:618-625` 的 V-REPO-01（要求 `git diff HEAD` 为空）、`docs/GDD-refs/m3/verify_claims.py:288` 的 C24b（顶层 51 GLB 86.0–87.5 MB → 入库后 77.48 MB）。最终树以 `docs/GDD/WRAP-UP-QA.txt`（LIVE + FROZEN 干净克隆回归）、`check-consistency.py` 与 `build_fonts.py --check` 为准。

### 4.3 已知待办（WP-14 代码契约核对发现，未改 `src/`，需 W1 / W0 处理）

1. **[HIGH] `SHEET_MATERIALS` 白名单漂移**：全库仿真 142 件 / 3,592 prim / 951,323 tris → `missing=15`（`sol_*`）、`stale=9`（7 个 `rocket_*` 既有 + 本轮新增 2 个 `overhead_crane*`）；预测 `node tools/audit_double_sided.mjs --check` exit 1。W1 用 `--emit` 重生成整张表（`src/world/assets.js:109-139`）。
2. **[HIGH] `public/assets/LICENSE-overhead_crane.txt` 溯源记录与入库件不符**：仍写旧 CC0 件 7,328,244 B / 89,964 tris / 2 材质 / 开壳；实际入库为 m16 原创返工件（2,157,616 B / 22,780 tris / 7 材质 / 闭壳）。WP-04 未授权改它 → 需 W0/W1 更新来源与授权记录。
3. **[MEDIUM] 新 crane 3 个材质会被现有全局 pass 在运行期改写**（视觉未实机验证）：`crane_hazard`（`props.js:1638` 黄→赭）、`crane_decal`（`props.js:1641` 白→灰，贴图整体压暗约 70%）、`crane_steel`（`assets.js:42-48 desun()` rough 0.36→0.63）。旧件 2 材质先被 `props.js:293-294` 重染，不会落入这些 pass。

---

## 5. 下一步：W0 收尾 → W1 开工

### 5.1 W0（签署 / 推送）

1. 协调者：按 `docs/GDD/GIT-PUSH-PLAN.md` 提交并 push（推荐 5 提交：C1 `.gitignore` → C2 `public/assets` 5 件 → C3 字体 → C4 docs 四目录 → C5 根 README）；核对 `docs/GDD/PUSH-MANIFEST.md`（无 >100 MiB、无密钥、`.scratch/` 不提交）。
2. 法务 / 主设：签署 `docs/GDD/W0-CLAIM-AUDIT.md` 的建议文本并改 `docs/Store-copy.md`、`docs/VERIFICATION.md`（或 `docs/Afterglow-release.md` 验证表）、根 `README.md` 既有行、demo 标题（P0-2、P0-3：剩余 9 条 P0）。
3. 签认 `docs/GDD/W0-DECISIONS.md` 的 D1–D13（D3 / D10 的二选一已在登记册中定案）。
4. 修 `public/assets/LICENSE-overhead_crane.txt` 溯源 + `SHEET_MATERIALS`（§4.3 #1/#2，可并入 W1 首个 PR）。
5. CI：挂 `python3 tools/build_fonts.py --check`（只读，防 P0-1 回归）+ `bash docs/GDD/run-wrapup-checks.sh`；**不要**在 CI 跑非 `--check` 的 `build_fonts.py`（会删 dispatch.css 的两个字体，FONTS-FIX §4），直到 W1 修 `keep` 集合。

### 5.2 W1（代码落地，按顺序；全部有现成 patch / spec）

1. **`src/slice/firstNightData.js`**（新建，蓝本 `docs/GDD-refs/m1/draft-firstNightData.js`）：以 `docs/GDD/canon/slice-spec-v2.md` 为字段级规格、`docs/GDD/canon/firstNightData.patch.md` 为 exact old→new：D3 `onlineAtStart` 补 `launch`、D9 `LOADOUTS[1].apply` 惯性 modifier、D4 `PULSE.states` 重排、D2 trust 双口径注释、K–01 命名按 m8 canon、D7 `hardStop=1080` 断言、D8 PA-102 dur=18。
2. **`src/world/storm.js`**：逐字应用 `docs/g0a-refs/m14/storm_patch.diff`（`arm(lead, heading)` + `impactIn` 8 锚点 / 7 hunk，含 `:289` 排队修复 `this.arm(lead, hd)`）；可选 S-02b `:290` `lerp(...HOLD.calm)` NaN 单行修复；验收：`docs/GDD/canon/verify_w1_kit.py --strict-hashes` **60/60 PASS**、B3 黄金 **125.567 s**、`heading=null` bit-for-bit。
3. **配套 `src/main.js` 接线**（W1-PATCH-KIT §4 的 exact old→new）：启动点亮 `onlineAtStart`、`onGridComplete()` 的 `!slice` 守卫（`:1136-1141`）、`updateNav()` 的 inertial 双乘子、`LOADOUTS[i].apply(perks, slice)` 调用。
4. **重跑黄金表**：用 B3 时间线重跑 B2 脉冲黄金表与 m12 的 A8/A12 期望值（D1）；统一 trust 事件表后重算评分（D2）。
5. **范围**：G0-a 只用 m1 SlicePulse（m2 CP-01..07 → G0-b，D5）；Rig 只做 m1 两卡（9 槽预览 + 400 PT 钱包 → G0-b，D6）；排期 41.0 pd / 缓冲 48.3%。
6. **地图**：1.0 默认 2AA 按 `docs/GDD/canon/world-map-v2.md`（face ≤ 691.0 m，D11）；行驶时间表用重算后的 §3.4（D12）。
7. **全量验证**：`python3 docs/GDD/canon/verify_w1_kit.py --strict-hashes` + `bash docs/GDD/run-wrapup-checks.sh` + `docs/GDD/GATES.md` 的 G0-1..G0-10。

---

## 6. 关键数字速查（只引用，不新造）

| 指标 | 权威值 | 出处 |
|---|---|---|
| 风暴相位 | watch 7:03.0 → front 7:45.0 → peak 8:02.0 → clearing 8:28.0 → aftermath 8:56.0 → calm 9:51.0 | `G0-A-PACK.md` §3 / W0-DECISIONS D1 |
| front→calm | **125.567 s**（旧 131.413 s 作废） | 同上 |
| 探针（起尘 / 清） | 生活舱 7:49.2 / 8:42.6；观星丘 7:54.8 / 8:46.8 | 同上 |
| 风暴根因 | m1 漏算 `WATCH_CREEP`（2.9524 m/s × 42 s = 124 m，差 5.86 s） | `G0-A-PACK.md` §0 / §3 |
| impactIn | B3 P-STORM，13 探针最大误差 0.046 s；`heading=null` bit-for-bit | `G0-A-PACK.md` §3 |
| G0-a 验收评分 | 85.3 / 63.3 / 68.7 / 31.5 | `G0-A-PACK.md` B2 / D2 |
| R05 账本口径 | 62.5 / 67.9 / 31.9（纯算术）；62.5 / 67.1 / 29.7（真实动力学） | W0-DECISIONS D2 |
| 排期 | G0-a 52.0 → **41.0 pd**；缓冲 29.0 pd = **48.3%**（采纳 X-04） | `G0-A-PACK.md` §3 / D5 |
| 内容体量（P3A 上限） | 主线 525 min = 8.75 h；总量 24.88 h | `docs/GDD/README.md` §0 |
| 1.0 默认盘（P2AA） | 主线 4–6 h / 总量 10–15 h；3 城区 ≤1.5 km² → face ≤ 691.0 m | `docs/GDD/README.md` §0 / D11 |
| 980 m 修复版 | C2=310、C3=820、face=980、外环地标 r=940/910/945/900/945、blade-in 120 m、collar +6.6 m | `docs/GDD/canon/world-map-v2.md` |
| 第三轮三维资产 | A1 18,052 tris / A5 22,780 / A7 23,436 / A8 25,732；A6 返工后 astronaut 11,428、sol_rover 31,816、starship_stack 41,700、drum_crate tex 5.73 MB | `G0-A-PACK.md` §1 |
| 入库后资产库 | 已加载 41 件：72.50 MB / 781,377 tris；预算闸 28 PASS / 13 FAIL；全库 51 件 35 PASS / 16 FAIL | `docs/GDD/canon/asset-integration.md` §2 |
| 字体 P0-1 | 950/950 汉字；`--check` rc=0；cmap 965 码位 | `docs/GDD/FONTS-FIX.md` |
| W1 静态断言 | 60/60 PASS（first-night 41/41、storm 17/17） | `docs/GDD/canon/W1-PATCH-KIT.md` |
| 三维归档体积 | `docs/g0a-refs/` 118 MB；`docs/GDD-assets/` 63 MB（46 GLB = 43.51 MB） | `G0-A-PACK.md` 头部 / `INTEGRATION.md` §0 |

---

## 7. 复跑入口

```bash
# 本文件证据锚点（只读，stdlib，无 node）
python3 docs/GDD/canon/verify_wrapup_claims.py
# 本轮一键 QA harness（WP-12，输出存档 docs/GDD/WRAP-UP-QA.txt）
bash docs/GDD/run-wrapup-checks.sh
# 字体（只读；不要跑非 --check 的 build_fonts.py）
python3 tools/build_fonts.py --check
# 一致性扫描（只读）
python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md
# W1 补丁静态断言（只读，验证 docs/GDD/canon 的补丁文本）
python3 docs/GDD/canon/verify_w1_kit.py --strict-hashes
```

---

## 8. 证据锚点表（机器可校验：`docs/GDD/canon/verify_wrapup_claims.py`）

<!-- WRAPUP-EVIDENCE:START -->
| ID | 文件 | 必须包含的文本 | 说明 |
|---|---|---|---|
| E01 | docs/GDD/README.md | 8 人 → 4 份验收 | 第 1 轮人数与验收 |
| E02 | docs/GDD/README.md | 16 人 → 14 份验收 | 第 2 轮人数与验收 |
| E03 | docs/GDD/README.md | 16/16 验收 | 第 3 轮 16/16 验收 |
| E04 | docs/GDD/README.md | 3A 方向 · 2AA 执行 · 切片先行 | 定位裁决 |
| E05 | docs/GDD/README.md | 1.0 默认盘 = P2AA | 1.0 默认盘 |
| E06 | docs/GDD/README.md | 主线 525 min | P3A 主线 |
| E07 | docs/GDD/README.md | 24.88 h | P3A 总量 |
| E08 | docs/GDD/G0-A-PACK.md | 16/16 **全部验收通过** | 第三轮 16/16 |
| E09 | docs/GDD/G0-A-PACK.md | front→calm **125.567 s** | B3 权威 front→calm |
| E10 | docs/GDD/G0-A-PACK.md | peak **8:02.0** | 峰值时刻 |
| E11 | docs/GDD/G0-A-PACK.md | 生活舱起尘 **7:49.2** | 探针 1 |
| E12 | docs/GDD/G0-A-PACK.md | 观星丘起尘 **7:54.8** | 探针 2 |
| E13 | docs/GDD/G0-A-PACK.md | WATCH_CREEP | WATCH_CREEP 根因 |
| E14 | docs/GDD/G0-A-PACK.md | 0.046 s | impactIn 最大误差 |
| E15 | docs/GDD/G0-A-PACK.md | 85.3/63.3/68.7/31.5 | G0-a 验收夹具评分 |
| E16 | docs/GDD/G0-A-PACK.md | 62.5 / 67.9 / 31.9 | R05 账本口径 |
| E17 | docs/GDD/G0-A-PACK.md | 41.0 pd | 采纳 X-04 后排期 |
| E18 | docs/GDD/G0-A-PACK.md | 48.3% | 缓冲 |
| E19 | docs/GDD/G0-A-PACK.md | 23→27 PASS | A6 全库 PASS 增量 |
| E20 | docs/GDD/G0-A-PACK.md | 11,428 | astronaut 返工 tris |
| E21 | docs/GDD/G0-A-PACK.md | 31,816 | sol_rover 返工 tris |
| E22 | docs/GDD/G0-A-PACK.md | 41,700 | starship_stack 返工 tris |
| E23 | docs/GDD/G0-A-PACK.md | 5.73 MB | drum_crate 纹理 |
| E24 | docs/GDD/G0-A-PACK.md | 22,780 | overhead_crane tris |
| E25 | docs/GDD/G0-A-PACK.md | 18,052 tris | hub shell tris |
| E26 | docs/GDD/G0-A-PACK.md | 23,436 tris | KS-2 tris |
| E27 | docs/GDD/G0-A-PACK.md | 25,732 | M-2 tris |
| E28 | docs/GDD/G0-A-PACK.md | 118 MB | g0a-refs 归档体积 |
| E29 | docs/GDD/G0-A-PACK.md | 63 MB | GDD-assets 体积 |
| E30 | docs/GDD/G0-A-PACK.md | 691 | D11 face 上限 |
| E31 | docs/GDD/G0-A-PACK.md | hardStop=1080 | D7 |
| E32 | docs/GDD/G0-A-PACK.md | LOADOUTS[1].apply | D9 |
| E33 | docs/GDD/G0-A-PACK.md | c1_angles | D12 |
| E34 | docs/GDD/SLICE-PLAN.md | ≈ 110 pd = 5 人 × 6 周 | 切片总排期 |
| E35 | docs/GDD/SLICE-PLAN.md | ≈ 52–56 | G0-a 预算 |
| E36 | docs/GDD/GATES.md | G0-10 | G0 十条硬判据 |
| E37 | docs/GDD/17-tech-architecture.md | World Kernel | 1.0 技术结论 |
| E38 | docs/GDD/FONTS-FIX.md | 950/950 | 字体覆盖 |
| E39 | docs/GDD/FONTS-FIX.md | rc=1（缺 333 个汉字） | 字体 rc=1 基线 |
| E40 | docs/GDD/FONTS-FIX.md | oxanium.woff2 | dispatch 字体残留风险 |
| E41 | src/main.js | const GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1; | D3 GRID_COUNT |
| E42 | src/main.js | function districtRigs() { return base.gridRigs.filter(r => r.key !== 'hub'); } | D3 districtRigs |
| E43 | docs/GDD-refs/m1/draft-firstNightData.js | hardStop: 1080 | D7 蓝本 |
| E44 | docs/GDD-refs/m1/draft-firstNightData.js | apply: () => {} | D9 空函数 |
| E45 | docs/GDD-refs/m1/draft-firstNightData.js | id: 'STRAINED', zh: '告急' | D4 旧顺序 |
| E46 | docs/g0a-refs/m14/storm_patch.diff | arm(lead = 100, heading = null) | B3 storm patch |
| E47 | src/world/storm.js | if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); } | storm.js:289 排队 |
| E48 | docs/GDD/FONTS-FIX.md | e58d91c6fba74497 | FONTS-FIX styles.css 后 sha256 |
| E49 | docs/GDD/W0-DECISIONS.md | D1–D13 全部已裁决 | W0 裁决登记册 |
| E50 | docs/GDD/W0-DECISIONS.md | onlineAtStart = ['hub','launch','motor','comms','industry'] | D3 选择 |
| E51 | docs/GDD/W0-DECISIONS.md | 1.839× | D10 选择 |
| E52 | docs/GDD/canon/w0-decisions.json | "decision_count": 13 | W0 机读册 13 条 |
| E53 | docs/GDD/W0-DECISIONS.md | 62.5 / 67.9 / 31.9 | D2 账本口径 |
| E54 | docs/GDD/canon/slice-spec-v2.md | canonical-for-W1 | 切片规格 v2 |
| E55 | docs/GDD/canon/slice-spec-v2.md | 168 s | 六段脚本总长 |
| E56 | docs/GDD/canon/world-map-v2.md | face ≤ 691.0 m | D11 |
| E57 | docs/GDD/canon/world-map-v2.md | 16.6–27.7% | D12 修正范围 |
| E58 | docs/GDD/canon/world-map-v2.json | 690.988 | face 精确推导 |
| E59 | docs/GDD/canon/final_metrics_fixed.py | c1_angles | D12 修复脚本 |
| E60 | docs/GDD/canon/asset-integration.md | PASS **23 → 28** | 41 件 PASS 增量 |
| E61 | docs/GDD/canon/asset-integration.md | PASS **30 → 35** | 51 件 PASS 增量 |
| E62 | docs/GDD/canon/asset-integration.md | GEOMETRY_PARITY PASS | m9 parity |
| E63 | docs/GDD/canon/asset-integration.md | 5/5 | 入库 5/5 |
| E64 | docs/GDD-assets/MANIFEST.json | "drop_in": 5 | MANIFEST drop-in 计数 |
| E65 | docs/GDD-assets/MANIFEST.json | "needs_wiring": 41 | MANIFEST 接线计数 |
| E66 | docs/GDD-assets/INTEGRATION.md | 43,507,748 | 46 件 GLB 总字节 |
| E67 | docs/GDD-assets/INTEGRATION.md | 65,076,479 | 资产载荷总字节 |
| E68 | docs/GDD/PUSH-MANIFEST.md | 无 >100 MiB 文件 | 卫生扫描 |
| E69 | docs/GDD/PUSH-MANIFEST.md | 密钥/敏感文件扫描 0 命中 | 密钥扫描 |
| E70 | docs/GDD/W0-CLAIM-AUDIT.md | 10/10 成立 | 主张审计结论 |
| E71 | docs/GDD/W0-CLAIM-AUDIT.md | 剩余 P0 = 9 条 | 剩余 P0 |
| E72 | docs/GDD/canon/asset-code-verify.md | FAIL=0 | 资产契约核对 |
| E73 | docs/GDD/canon/asset-code-verify.md | SHEET_MATERIALS | 高危待办 |
| E74 | docs/GDD/canon/asset-code-verify.md | SUMMARY: PASS=22 WARN=3 INFO=4 FAIL=0 | 契约脚本输出 |
| E75 | docs/GDD/GIT-PUSH-PLAN.md | 推荐 5 个提交 | 推送计划 |
| E76 | docs/GDD/canon/W1-PATCH-KIT.md | 60/60 PASS | W1 静态断言 |
| E77 | docs/GDD/canon/W1-PATCH-KIT.md | verify_w1_kit.py | W1 验证器 |
| E78 | docs/GDD/G0-A-PACK.md | 已裁决（W0-DECISIONS） | WP-09 §4 标注 |
| E79 | docs/GDD/G0-A-PACK.md | ## 6. 资产入库状态 | WP-09 新增小节 |
| E80 | docs/GDD/G0-A-PACK.md | ## 7. 收工验证 | WP-09 新增小节 |
| E81 | docs/GDD/G0-A-PACK.md | ## 8. 遗留未验证 | WP-09 新增小节 |
| E82 | docs/GDD/G0-A-PACK.md | docs/g0a-refs/ | §5 最终复跑路径 |
| E83 | docs/GDD/README.md | 收工状态 | WP-08 追加 |
| E84 | README.md | 3A 路线 GDD 与 G0-a 精工包 | WP-08 根 README 追加 |
| E85 | docs/GDD/check-consistency.py | CONSISTENCY-REPORT.md | 一致性扫描器 |
| E86 | docs/GDD/CONSISTENCY-REPORT.md | 总判定：PASS | 一致性报告 |
| E87 | docs/GDD/run-wrapup-checks.sh | run-wrapup-checks.sh | QA harness |
| E88 | docs/GDD/WRAP-UP-QA.txt | VERDICT: PASS (known drift) | QA 最终判定 |
| E89 | docs/GDD/WRAP-UP-QA.txt | FROZEN : 9 steps, 9 PASS, 0 FAIL | FROZEN 回归 |
| E90 | docs/GDD/WRAP-UP-QA.txt | LIVE   : 35 steps, 30 PASS, 5 FAIL | LIVE 结果（5 白名单） |
| E91 | docs/GDD/WRAP-UP-QA.txt | 已还原为运行前字节 | evidence guard |
| E92 | docs/GDD/WRAP-UP-QA.txt | restored docs/GDD/README.md: live 38943 B -> golden prefix 28762 B | FROZEN README 前缀还原 |
| E93 | docs/GDD/WRAP-UP-QA.txt | finished: 2026-12-24T15:59:02Z | QA 最终跑时间 |
| E94 | docs/GDD/WRAP-UP-QA.txt | exit_code: 0 | QA 退出码 |
<!-- WRAPUP-EVIDENCE:END -->
