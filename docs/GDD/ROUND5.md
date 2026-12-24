# 第五轮 · 好玩优先 + 美术 ＋ 架构 ＋ 瘦身（16/16 验收）

> 蜂群 `smy1rl2b7`（16 成员，模型 deepseek/deepseek-v4.1-flash，reasoning max）于 2026-12-24 16:16–16:57 UTC
> 全部 16 份提交逐份独立复跑后验收（16 accepted / 0 rejected）。本文件记录落地结果、复跑命令与未验证项；
> 每份报告的完整证据在 `.ultramath/smy1rl2b7/<member>/`（不入库）。基线：`fe0115e` + 第四轮 W0 收工改动。

## 1. 验收清单（16/16）

| # | WP | 成员 | 交付 | 关键数字（独立复跑） |
|---|---|---|---|---|
| 1 | F1 合同板 | m1 | `src/contracts.js` + `tools/qa/fun-contracts.mjs` | 78/78 PASS；种子 Fisher–Yates；奖励 `round5(base*Act*mod)+18*min(sol,5)`（Sol 240 最大单 5080→1230）；4 类型×3 变体×4 修饰；storm 合同需 storm&&tap |
| 2 | F2 夜班调度 | m2 | `src/dispatch.js` + `tools/qa/fun-nightshift.mjs` | 23 组 PASS；tour/shuttle 0.965×→1.256×（driver 1.306×，成对胜率 97.5%）；90 条固定路线最优/第二=1.012×（无压倒性循环） |
| 3 | F3 货运/救援 | m3 | `src/deliveries.js`、`src/frontier.js` + `tools/qa/fun-risk.mjs` | 399/399 PASS；完好度/健康 S/A/B/C + 时间三档 + 干净路段 + 连扫/直线/无伤；决策点 货运 3/4/5/3/4→12/14/16/12/14、救援 8→22；修 6 个真 bug（陀螺仪 +300 撞号、最佳分不含追加奖等） |
| 4 | F4 计时赛/解锁 | m4 | `src/expedition.js`、`src/vehicle/livery.js` + `tools/qa/fun-progress.mjs` | 183/183 PASS；新增白金档（3 条 par 20.2/22/26·ace19.6，34/38.5/46·ace32，37/40.5/49·ace35.5，bot 标定）；首次奖牌奖励 1000/600/300/120；8 涂装改进度解锁（前 5 分钟 3→1，全涂装 hasty 25.5 min）；旧档兼容 |
| 5 | F5 菜单/首分钟 | m5 | `src/ui/shell.js`、`src/i18n.js` + `tools/qa/fun-menu.mjs` | 132/132 PASS；主菜单可见 11→8（+「更多…」折叠 4 项，11 个 id 全保留）；start-btn 三态 + 状态行/焦点提示；标题页接委托不再静默（同步 save.contracts 后 `start('play')`）；EN 字典 251(4 dup)→267 唯一 0 缺键 |
| 6 | F6 驾驶手感/镜头 | m6 | `src/camera/chase.js`、`src/fx/feedback.js`、`src/input.js` + `tools/qa/fun-feel.mjs` | 223/223 PASS；冲刺/漂移/受击回弹/风暴/减动效五通道纯参数化；巡航曲线与 1.4.0 逐位一致；dt 不变 <1e-9；GC 36–38→30–32/150k 帧；DroneView 修无人机帧率相关（旧 30 vs 120 Hz 差 315×） |
| 7 | A1 公共建筑 GLB | m7 | `out/{greenhouse,hab_link,spaceport_gate}.glb` → `public/assets/` | 3/3 PASS（greenhouse 材质 20→16 合批；hab_link tex 7.19→5.82 MB；spaceport_gate tex 11.96→7.65 MB）；节点/bbox parity 一致；对照预览 PSNR 50–65 dB |
| 8 | A2 着陆/储罐/望远镜 | m8 | `out/{lander,lox_stand,telescope}.glb` → `public/assets/` | 3/3 PASS（lander 材质 18→16 且三角形汤逐位同；lox_stand tex 8.22→6.45 MB；telescope tex 6.07→5.71 MB）；GLTFLoader Node 实载 PASS |
| 9 | A3 路灯/警示牌/遥测板 | m9 | `out/{lamp,hazard_sign,telemetry_board}.glb` → `public/assets/` | 3/3 PASS（lamp 材质 15→8；hazard_sign tex 7.12→5.84 MB 且字形墨迹掩膜 IoU 1.0 无缺字；telemetry_board tex 9.09→5.58 MB） |
| 10 | A4 管件/发电机/岩石/观礼台 | m10 | `out/{pipe_kit,portable_generator,rim_rock,watch_deck}.glb` → `public/assets/` | 4/4 PASS；零几何改动，仅贴图像素预算重分配（imgMB 25.2→5.5 / 21.0→5.2 / 7.1→4.9 / 10.5→6.8 MB）；非图像字节逐字节同 |
| 11 | C1 main.js 拆分 | m11 | `src/main.js` + `src/core/{dev-api,format,rescue-math,constants}.js` + `tools/qa/check-imports.mjs` | main.js 5,185→2,898 行（−44.1%）；dev-api token parity 23,305=23,305、94 key、9 setter；check-imports 69 文件 0 环 0 错 |
| 12 | C2 资产/风暴/字体构建修复 | m12 | `src/world/assets.js`、`src/world/storm.js`、`tools/build_fonts.py`、`public/assets/LICENSE-overhead_crane.txt` | SHEET_MATERIALS 54→60；storm_patch.diff 应用后 sha256 `a89ac84a…`、`verify_w1_kit --only storm --strict-hashes` 18/18；build_fonts keep oxanium/zcool；C26 stale/missing 0 |
| 13 | C3 CI + 架构文档 + 静态检查 | m13 | `tools/qa/check-js.mjs`、`docs/ARCHITECTURE.md`、`docs/ci/github-workflows-ci.yml`、`package.json` | check-js selftest 15/15；全仓 189 文件 0 syntax/0 missing/0 bare/0 cycles；ARCH 表 69 模块行 `--arch-check` PASS；CI static（零 npm install）+ build 两 job（模板：带 `workflows` 权限的推送/手动复制到 `.github/workflows/ci.yml` 即启用）；scripts 7→13 |
| 14 | S1 props.js 注释 | m14 | `src/world/props.js` | 3,486→2,354 行（注释 1,464→332）；去注释/空白后 26,688 token 完全一致，代码行逐字节未改 |
| 15 | S2 terrain/height | m15 | `src/world/terrain.js`、`src/world/height.js` | terrain 1,544→1,069 行（注释 650→175，token 6,808 一致）；height 773→400 行；355,911 次 Object.is 逐位 parity；微基准 −4.8%…+0.7% |
| 16 | S3 physics/plan | m16 | `src/vehicle/physics.js`、`src/world/plan.js` | physics 306→160、plan 409→193（合计 715→353，−50.6%）；40k 步 Object.is 全等；微基准 −7%…−28% |

协调者集成（验收后统一落地）：
- 应用 m3 `main.patch`（`cargoCourseBonus/cargoPct/recordFreight/stopRadius`、`mineRun && !shell.page`、结算等级称号/干净路段）。
- 应用 m4 跨文件 patch：`src/ui/garage.js` 徽章文案改读 `LIVERY_UNLOCKS`（删无用 `stamps` 导入）；`src/ui/shell.js` 计时赛列表显示 4 档 `goalsFor(c)`、极光引导同步新条件；`src/main.js` 接 `recordProgress('perfect'|'delivery'|'rescue'|'night')`、夜班停靠不再盖章、首次奖牌奖励行。
- 应用 m6 接线：`main.js` 的 `chase.update` 传 `boost/impact/storm/drifting` 显式通道；`src/vehicle/drone.js` 改用 `DroneView`（修帧率相关 + 去每帧分配）。*（该项超出 16 人报告范围，属协调者集成编辑）*
- 13 件返工 GLB 拷入 `public/assets/`：合计 34,695,408 → 22,791,488 B（−11.9 MB）。
- 重新 `python3 tools/build_fonts.py`：Noto Sans SC 子集 950→963 汉字（覆盖 m1–m4 新文案），`--check` rc=0。

## 2. 资产预算闸（m14）

- 已加载 41 件：**41/41 PASS**（第四轮 28 PASS / 13 FAIL）。
- 全库 51 件：48 PASS / 3 FAIL —— 余下 3 件为从未加载的 `arch`、`rover`、`tank_farm`（不在本轮范围）。
- `verify_asset_code_contracts.py`：PASS=23 WARN=2 INFO=4 FAIL=0（VERDICT PASS）。

## 3. 源码规模（HEAD fe0115e → 本轮）

- `src/**/*.js`：65 文件 / 23,566 行 → 69 文件 / 22,463 行（+4 个 `src/core/*`，净 −1,103 行；24 个已跟踪文件 +2,352/−6,290）。
- 主要瘦身：main 5,185→2,903（含集成 +5 行）；props 3,486→2,354；terrain 1,544→1,069；height 773→400；physics 306→160；plan 409→193。

## 4. 全量回归（最终工作树实测）

```
node tools/qa/check-js.mjs --selftest        # 15 passed, 0 failed
node tools/qa/check-js.mjs                   # RESULT: PASS (0 syntax, 0 missing, 0 bare, 0 cycles)
node tools/qa/check-js.mjs --arch-check docs/ARCHITECTURE.md   # PASS (0 arch)
node tools/qa/check-imports.mjs              # PASS — 0 errors
node tools/qa/fun-contracts.mjs              # 78/78 PASS
node tools/qa/fun-nightshift.mjs             # 23 组 PASS
node tools/qa/fun-risk.mjs                   # pass=399 fail=0
node tools/qa/fun-progress.mjs               # PASS 183 assertions
node tools/qa/fun-menu.mjs                   # 132/132 PASS
node tools/qa/fun-feel.mjs                   # FUN_FEEL_PASS 223/223
node tools/sol/orders.mjs                    # PASS 28 contracts
python3 tools/build_fonts.py --check         # rc=0 (963 codepoints)
python3 docs/GDD/check-consistency.py        # overall=PASS
python3 docs/GDD/canon/verify_asset_code_contracts.py   # PASS=23 WARN=2 INFO=4 FAIL=0
python3 docs/GDD/canon/verify_w1_kit.py --only storm --strict-hashes   # 18/18
python3 docs/GDD-refs/m14/art_budget_check.py --repo ./public/assets <41 loaded>  # 41/41 PASS
python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all                       # 48/51 (arch/rover/tank_farm)
```

## 5. 已知漂移 / 未验证项（如实记录）

- **无浏览器实机运行**（本 VM 无 Chromium/Playwright）：全部验证为 Node 模块级/数学测试/静态门 + Python 预算闸与 Cycles 预览；真实 WebGL 观感、手感幅度（`FEEL` 表）、菜单换行与焦点时序需在真机 preview 目测。
- `docs/GDD/canon/verify_wrapup_claims.py`：155 pass / 2 fail —— E47（`storm.js` 已按 m12 应用补丁，旧字符串不再存在，属预期改动）、E93（`WRAP-UP-QA.txt` 的第四轮时间戳）。第四轮快照文档未改写。
- `docs/GDD/canon/verify_w1_kit.py --only first-night` 仍因 `src/slice/firstNightData.js` 尚未创建而失败（W1 补丁包未落地，第四轮既有状态）。
- 第四轮 `docs/GDD/W0-CLAIM-AUDIT.md` 的 9 条 P0（IP：Roadster/Starman、Optimus、Starship/Flight 5；Store-copy；无 CI→本轮已补 CI；Steamworks=0）中，CI 已落地，其余仍为待办，本轮未改。
- `tools/sol/field.mjs:43` 直接去掉 `#exit-game` hidden 的截图步骤因菜单折叠失效（无断言；建议改点 `#more-btn`）。
- `verify_props.py` 报告中 26,688 token 一致（入口行数 3,486→2,354 为实测）。
