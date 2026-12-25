# m15 REPORT — 审计 + 验收 v2（RED STARBASE R8「天穹围城」）

角色：m15 不改任何资产；交付验收门、宏伟度记分卡、性能预算实测、m12 布局冲突清单。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/verify_round8.py` | 验收门：8 新 GLB（存在/预算/调色板/节点/brief 尺寸/three_load/闭合壳/审计 json）+ 6 JS（存在/node --check/selftest）+ m12 round8_plan.json；`--src public/assets` 集成模式追加 audit_double_sided --check / check-js / check-imports / src 接线检查；exit 0/1 |
| `out/grandeur_scorecard.py` | R7 基线 vs R8 plan：6 视点 + hub 4 向的轮廓角面积 / 最大仰角 / 层次带数 / 仰角≥15° 数 |
| `out/collect_perf_r8.py` | 8 GLB 实测 + R8 常显 tris/draws 估算 + std 裁剪 + 显存 → `out/PERF-BUDGET-R8.md` |
| `out/conflicts_r8.py` | R7 占位圆 × 新环（brief 层）+ m12 plan 校验与残余重叠 → `out/m12-plan-conflicts.md` |
| `out/GRANDEUR-SCORECARD.md` | 宏伟度记分卡（R7 vs R8，含目标判定与缺口） |
| `out/PERF-BUDGET-R8.md` | 性能/预算实测报告 |
| `out/m12-plan-conflicts.md` | m12 布局冲突清单 |
| `audits/*.json` | verify_member / verify_src / perf_r8 / scorecard_r8 / m12_conflicts |

重跑（确定性，PYTHONHASHSEED=0）：

```bash
cd .ultramath/smy2ic203/m15
PYTHONHASHSEED=0 python3 out/conflicts_r8.py
PYTHONHASHSEED=0 python3 out/grandeur_scorecard.py
PYTHONHASHSEED=0 python3 out/collect_perf_r8.py
PYTHONHASHSEED=0 python3 out/verify_round8.py --json audits/verify_member.json
PYTHONHASHSEED=0 python3 out/verify_round8.py --src public/assets --json audits/verify_src.json
PYTHONHASHSEED=0 python3 out/write_report.py --status READY
```

## 2. 验收门状态（verify_round8.py 成员模式）

| asset | mem | tris | verts | KB | mats | budget | palette | nodes | brief | load | shell | audit | verdict |
|---|---|---:|---:|---:|---:|---|---|---|---|---|---|---|---|
| mega_rimwall | m1 | 13784 | 25728 | 1018 | 10 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_skyring | m2 | 4092 | 7244 | 272 | 9 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_pyramid | m3 | 21130 | 29900 | 1074 | 10 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_stadium | m4 | 23336 | 25618 | 968 | 9 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_megablocks | m5 | 20168 | 26398 | 1147 | 10 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_holotower | m6 | 17914 | 27082 | 1319 | 12 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_flagship | m7 | 20416 | 20048 | 1160 | 11 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| mega_arch | m8 | 13628 | 24320 | 857 | 11 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

节点 tris：

- **mega_rimwall**: rimwall_a=6740, rimwall_b=7044
- **mega_skyring**: skyring_pier=1800, skyring_span=2292
- **mega_pyramid**: pyramid_assembly=21130
- **mega_stadium**: stadium_assembly=23336
- **mega_megablocks**: megablock_a=1976, megablock_b=3628, megablock_c=3372, megablock_d=3896, megablock_e=3720, megablock_f=3576
- **mega_holotower**: holotower_assembly=17914
- **mega_flagship**: escort_a=2492, mothership_a=17924
- **mega_arch**: arch_assembly=13628

非致命告警：

- mega_rimwall: audit loose_gap=763
- mega_skyring: audit loose_gap=248
- mega_pyramid: audit loose_gap=421
- mega_stadium: audit loose_gap=321
- mega_megablocks: audit loose_gap=377
- mega_holotower: materials 12 > 10 (brief rule 7 '尽量<=10')
- mega_holotower: audit loose_gap=749
- mega_flagship: materials 11 > 10 (brief rule 7 '尽量<=10')
- mega_flagship: audit loose_gap=197
- mega_arch: materials 11 > 10 (brief rule 7 '尽量<=10')
- mega_arch: arch top 627.6 m is +21% over the brief's ~520 m crown (crown / beacon / antenna)
- mega_arch: audit loose_gap=481

### JS 交付物 + m12 plan

| gate | verdict | detail |
|---|---|---|
| js m9/sky.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m9/out/selftest.mjs) {"ok":true,"checks":300,"passed":300,"failed":0,"fbmSites":{"old":15,"new":16,"delta":1},"uniforms":["uDay","uDayRaw","u |
| js m10/environment.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m10/out/selftest.mjs) {"ok":true,"module":"environment.js R8 v2","checks":83,"failures":[],"baselineCompared":true,"determinismSha256":"ee90a3 |
| js m11/post.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m11/out/selftest.mjs) {"selftest":"m11 post.js v2","pass":146,"fail":0,"verdict":"PASS"} |
| js m12/megacity.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m12/out/selftest.mjs) SELFTEST OK — 125 passed, 0 failed |
| js m13/neon_life.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m13/out/selftest.mjs) {"selftest":"neon_life_v2","ok":true,"fails":0} |
| js m14/sky_holo.js | PASS | node --check ok / selftest exit 0 (.ultramath/smy2ic203/m14/out/selftest.mjs) {"selftest":"sky_holo","ok":true,"passed":228,"total":228,"fails":0,"tris":1506,"verts":989,"digest":"c24c2562b2f4119d"} |
| m12 round8_plan.json | PASS | instances=140 droppedSkyline=13 assets: rimwall×6, skyring×18, pyramid×1, stadium×1, megablocks×10, holotower×1, flagship×4, arch×1 |

## 3. 每 GLB 指标 / 预算 / 审计 / 预览

| asset | 预算 | 闭合节点 | 审计 inverted/deg | nm | bnd | floating | 审计文件 | 预览 |
|---|---|---|---:|---:|---:|---:|---|---|
| mega_rimwall | PASS | 2/2 | 0/0 | 0 | 0 | 0 | audit_mega_rimwall.json | 5: mega_rimwall_front.png, mega_rimwall_threeq.png, rimwall_close_a.png |
| mega_skyring | PASS | 2/2 | 0/0 | 0 | 0 | 0 | audit_mega_skyring.json | 11: mega_skyring_front.png, mega_skyring_pier_a.png, mega_skyring_pier_b.png |
| mega_pyramid | PASS | 1/1 | 0/0 | 0 | 0 | 0 | audit_mega_pyramid.json | 8: mega_pyramid_front.png, mega_pyramid_night_crown.png, mega_pyramid_night_front.png |
| mega_stadium | PASS | 1/1 | 0/0 | 0 | 0 | 0 | audit_mega_stadium.json | 6: mega_stadium_close.png, mega_stadium_front.png, mega_stadium_hero.png |
| mega_megablocks | PASS | 6/6 | 0/0 | 0 | 0 | 0 | audit_mega_megablocks.json | 2: mega_megablocks_front.png, mega_megablocks_threeq.png |
| mega_holotower | PASS | 1/1 | 0/0 | 0 | 0 | 0 | audit_mega_holotower.json | 7: holotower_ads.png, holotower_base.png, holotower_crown.png |
| mega_flagship | PASS | 2/2 | 0/0 | 0 | 0 | 0 | audit_mega_flagship.json | 2: mega_flagship_front.png, mega_flagship_threeq.png |
| mega_arch | PASS | 1/1 | 0/0 | 0 | 0 | 0 | audit_mega_arch.json | 13: mega_arch_base.png, mega_arch_corridor.png, mega_arch_crown.png |

m16 合景预览（8 张）：view_hub_r8.png, view_site_e_r8.png, view_site_n_r8.png, view_site_s_r7.png, view_site_s_r8.png, view_site_w_r8.png, view_start_r7.png, view_start_r8.png

## 4. 性能 / 预算（详见 `out/PERF-BUDGET-R8.md`）

- GLB 实测：**8/8** 在预算内，预算失败 **0**
- R8 新增常显 tris：**229536 / 180 000**；R7 基线 resident：**304600**；hi 总 resident：**534136 / 500 000**
- 新增 draws（静态合并模型）：**10 / 24**（新增材质签名：mega_ads@mega_flagship, mega_ads@mega_holotower, mega_windows@mega_arch, mega_windows@mega_flagship, mega_windows@mega_holotower, mega_windows@mega_megablocks, mega_windows@mega_pyramid, mega_windows@mega_rimwall, mega_windows@mega_skyring, mega_windows@mega_stadium）；hi 总 draws：**64 / 85**
- 方案来源：`.ultramath/smy2ic203/m12/out/round8_plan.json`
- std 裁剪：megablocks 10 -> 6 (one per a..f) −12872；escort_a 2 -> 0 −4984；skyring_pier 6 -> 3 −5400；skyline towerStride 2 (non-hero, 14 towers) −9124
- 显存：GLB 7.63 MB + 贴图(含 mip) 39.91 MB ≈ **47.5 MB**（R8 新增）
- **预算判定**：新增常显 tris 229536 / 180 000 → **OVER (+49536)**；hi 总 534136 / 500 000 → **OVER (+34136)**
- hi-fit（实测杠杆，F4: F1 + 1 rimwall chord + 1 megablock node）：新增 179640、hi 总 484240 → PASS
- 天花板（实测 GLB × brief 满配数量）：**270888** tris 新增；情景：
  - S0 brief max (12 rimwall, 12 span, 6 pier, 2 mothership, 2 escort, 10 megablocks) → 270888（超 90888）
  - S1 m12 avoidance: 4 conflict rimwall segments dropped (8 instead of 12) → 243320（超 63320）
  - S2 hi-fit A: S1 + 1 mothership (static dropped) + 0 escorts + 3 piers + 6 megablocks → 202140（超 22140）
  - S3 hi-fit B: S1 + 1 mothership (static dropped) + 2 escorts + 3 piers + 6 megablocks → 207124（超 27124）

| asset | tris | verts | KB | mats | texMB | 预算 |
|---|---:|---:|---:|---:|---:|---|
| mega_rimwall | 13784 | 25728 | 1018 | 10 | 4.19 | PASS |
| mega_skyring | 4092 | 7244 | 272 | 9 | 1.05 | PASS |
| mega_pyramid | 21130 | 29900 | 1074 | 10 | 4.19 | PASS |
| mega_stadium | 23336 | 25618 | 968 | 9 | 4.19 | PASS |
| mega_megablocks | 20168 | 26398 | 1147 | 10 | 4.19 | PASS |
| mega_holotower | 17914 | 27082 | 1319 | 12 | 5.83 | PASS |
| mega_flagship | 20416 | 20048 | 1160 | 11 | 5.24 | PASS |
| mega_arch | 13628 | 24320 | 857 | 11 | 1.05 | PASS |

## 5. 宏伟度记分卡（详见 `out/GRANDEUR-SCORECARD.md`）

| 指标 | R7 基线 | R8 | 目标 | 判定 |
|---|---:|---:|---|---|
| 角面积均值（10 行） | 3182.4 | 16634.6 (×5.23) | ≥1.8×R7 = 5728.3 | PASS |
| 最大仰角 | 76.9° (SITE_N) | 76.9° (SITE_N) | ≥45° | PASS |
| 层次带数（最佳视点） | 3 (hub) | 4 (hub) | ≥4 | PASS |

R8 来源：`.ultramath/smy2ic203/m12/out/round8_plan.json`

## 6. m12 plan 冲突（详见 `out/m12-plan-conflicts.md`）

- brief 级：rimwall r=440 与 R7 占位圆冲突段 az = [15, 45, 75, 345]；可用段 8/12（105, 135, 165, 195, 225, 255, 285, 315）；skyring 冲突 0
- m12 plan：instances=140，droppedSkyline=13（sky_tower_00, sky_tower_01, sky_tower_02, sky_tower_04, sky_tower_05, sky_tower_08, sky_tower_10, sky_tower_11, sky_tower_16, sky_tower_17, sky_tower_19, sky_tower_20, sky_tower_21），rimwall 段 az=105.0, 135.0, 165.0, 255.0, 285.0, 315.0
- 残余重叠：8；一致性检查 9/10 通过
  - FAIL residual 3D overlaps: 8 height-overlapping bbox overlaps (>0.05 m; >0.5 m for props); 21 ground-projection only (vertically clear)
  - 重叠 stadium[mega_stadium] × light_pylon_07[prop] (r8-r7prop) 22.3 m
  - 重叠 mothership_a_1[mega_flagship] × escort_a_1[mega_flagship] (r8-r8) 21.8 m
  - 重叠 mothership_a_2[mega_flagship] × escort_a_2[mega_flagship] (r8-r8) 21.8 m
  - 重叠 holotower[mega_holotower] × light_pylon_05[prop] (r8-r7prop) 12.5 m
  - 重叠 holotower[mega_holotower] × mothership_a_2[mega_flagship] (r8-r8) 10.5 m
  - 重叠 pyramid[mega_pyramid] × light_pylon_03[prop] (r8-r7prop) 9.8 m
  - 重叠 stadium[mega_stadium] × arch[mega_arch] (r8-r8) 8.3 m
  - 重叠 megablock_03_d[mega_megablocks] × mothership_a_2[mega_flagship] (r8-r8) 2.9 m

## 7. 改动（全部新增于 `.ultramath/smy2ic203/m15/`，未改仓库/他人目录）

- 新增 `out/verify_round8.py`、`out/grandeur_scorecard.py`、`out/collect_perf_r8.py`、`out/conflicts_r8.py`、`out/write_report.py`。
- 新增 `out/GRANDEUR-SCORECARD.md`、`out/PERF-BUDGET-R8.md`、`out/m12-plan-conflicts.md`、本 REPORT.md。
- 新增 `audits/*.json`（verify_member / verify_src / perf_r8 / scorecard_r8 / m12_conflicts）。

## 8. 集成注意点（协调者）

- 8 个 GLB 从 `../m1..m8/out/` 复制到 `public/assets/`；6 个 JS：`sky.js→src/world/`、`environment.js→src/world/`、`post.js→src/fx/`、`megacity.js→src/world/`、`neon_life.js→src/fx/`、`sky_holo.js` 放 `src/world/`（或 `src/fx/`）并在 `main.js` import + 每帧调用 `createSkyHolo(...)` 的 `update(dt, elapsed, camera, state)`。
- 集成后跑 `python3 .ultramath/smy2ic203/m15/out/verify_round8.py --src public/assets`：其中 `audit_double_sided --check` 要求 `src/world/assets.js` 的 SHEET_MATERIALS 与 `public/assets` 全部 GLB 同步（新 8 件中若有开放 sheet 材质，用 `node tools/audit_double_sided.mjs --emit` 重新生成；我的 closed_shells 检查已限制 mega_ads/mega_windows 之外无开放边）。实测各件 `sheet_forecast` 见 verify 的 INFO 输出。
- `megacity.js` 需引用全部 8 个新资产名并 try/catch 记 missing；`round8_plan.json` 为 m12 布局真值（含 droppedSkyline）。
- m16 合景预览在 `round8_plan.json` 出现后需用新 plan 重渲（当前首版为 R7 9 件基线）。

## 9. 遗留 / 未验证

- 成员模式验收门：全部通过（8/8 GLB、6/6 JS、m12 plan）。
- **性能帽未达（hi 档）**：新增常显 tris 229536 > 180 000（+49536）、hi 总 534136 > 500 000（+34136）。实测可裁剪杠杆与情景见 `out/PERF-BUDGET-R8.md` §2c（F4 → 新增 179640 PASS）；需协调者决定采用 hi-fit 裁剪或让成员降 tris。
- **m12 plan 残余 bbox 级重叠 8 处**（实测节点局部 bbox 代理、含高度判定；详见 `out/m12-plan-conflicts.md`）：stadium×light_pylon_07 22.3m；mothership_a_1×escort_a_1 21.8m；mothership_a_2×escort_a_2 21.8m；holotower×light_pylon_05 12.5m；holotower×mothership_a_2 10.5m；pyramid×light_pylon_03 9.8m；stadium×arch 8.3m
  其中明星项：护卫艇位于母舰 420m 船体投影内（14°@r335≈82m、150m < 半长 210m）；stadium 实测 bbox Ø395 > 名义 Ø370 导致 vs light_pylon_07 22.3m。属「复核/微调」级，不是验收门失败。
- m16 合景预览当前 manifest 的 r8 plan = `.ultramath/smy2ic203/m12/out/round8_plan.json`
- 无 Chromium/WebGL：运行时帧率、真实 draw call 未实测；draws 为静态合并模型的源级估算（与 m12 `stats.draws` 应对齐）。
- 视觉观感（预览图）只做了存在性登记，未做像素级审美判定。

STATUS: PARTIAL

