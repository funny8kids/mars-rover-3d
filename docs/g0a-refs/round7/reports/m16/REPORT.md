# m16 — 布局审计 + 性能预算 + 验收脚本（RED STARBASE 第七轮「霓虹余晖」）

> 快照说明：本报告的数字由 `scripts/make_plan.py --measure`、`out/verify_round7.py`、`scripts/collect_perf.py`+`scripts/write_perf_budget.py`、
> `scripts/audit_summary.py` 在兄弟产物上实测生成；周期间成员仍可能更新 GLB/JS，复跑下列命令即可刷新（全部确定性、无时间戳）。

## 1. 产物路径（`.ultramath/smy2g33zh/m16/`）

| 文件 | 说明 |
|---|---|
| `out/megacity_plan.json` | 标准布局 98 实例（每实例 `name/x/y/z/ry/scale` + `asset/node/group` 等）、71 个剪影（37 个计数巨构）、6 视点视线审计、布局检查（磁浮环闭合、r≥300、占地 SAT 冲突、r=820 环窗）、7 条 FIX、红标 |
| `out/verify_round7.py` | 验收门。默认 member 模式扫描 `../m*/out/<name>.glb`；`--src public/assets` 为集成模式（追加 `audit_double_sided --check`、`check-js`、`check-imports`、6 个 JS 交付物存在 + `node --check`）；`--js` member 模式附加成员 JS 语法 + selftest；`--glb-dir` 指定目录；`--json` 输出机器报告；exit 0/1 |
| `out/PERF-BUDGET.md` | 预算模型 + 自动生成实测表（每 GLB tris/verts/KB/材质/贴图/节点局部 bbox、m15 绘制模型、常显 tris、std 档估算、显存、std/hi/ultra 降级建议） |
| `audits/GLB-AUDIT.md` | 9 GLB 门禁 + 官方 `visual_audit.py`（m16 代跑，`audits/va/audit_*.json`）+ `audit_double_sided` 预报 汇总 |
| `audits/verify_snapshot.json`、`audits/perf_measured.json/.md`、`audits/va/` | 机器可读快照 |
| `scripts/make_plan.py` | 生成 plan；`--measure` 用兄弟 GLB 的真实节点 bbox（局部/世界）覆盖规格代理 |
| `scripts/collect_perf.py`、`scripts/write_perf_budget.py`、`scripts/audit_summary.py` | 测量 → 预算文档 → 审计汇总 |

复现：
```
cd .ultramath/smy2g33zh/m16
PYTHONHASHSEED=0 python3 scripts/make_plan.py --measure
PYTHONHASHSEED=0 python3 scripts/collect_perf.py && PYTHONHASHSEED=0 python3 scripts/write_perf_budget.py
python3 out/verify_round7.py                       # member 模式
python3 out/verify_round7.py --js                  # + 成员 JS/selftest
python3 out/verify_round7.py --src public/assets   # 集成后（含仓库级门禁）
```

## 2. 布局计划 (`out/megacity_plan.json`)

- 实例 98：7 个巨构放置（spire、arcology_a_1、arcology_a_2、arcology_b、gate、refinery、skyline 环）+ 磁浮 38 跨 + 19 桥墩 + 2 站台 + 28 全息广告件 + 4 飞艇。命名/朝向/缩放与 m15 `megacity.js` 的 `DEFAULT_PLAN` 对齐；airship 的 `ry` = m15 `airshipMatrix(t=0)`。
- 约定：+Y 上、+X 东、+Z 南；`ry` 为 three.js rotation.y（局部 +Z→(sin ry, cos ry)，面向坑心 = atan2(−x,−z)）；az = atan2(dz, dx)。
- 尺寸来源：`sources.measured_glbs` 的 9 个 GLB 均用真实 bbox（`--measure`；skyline 逐塔+3 地标，其余整体或节点局部）；无 spec 代理残留。
- 实测外包尺寸（GLB bbox）：spire 190×190×2648（y −40..2608，含缆索）、arcology_a 374×335×566、arcology_b 392×178×560、skyline 1850×1724×473、maglev 120×116×54、holo_ads 120×95×119、airships 220×172×78、gate 191×70×285、refinery 340×260×298。

### 2.1 六视点视线审计（眼高 3 m；正前 120°；达标 = 顶部仰角≥10° 或 水平视角≥12°；主景 = 6 大巨构/地标/≥300m 塔）

| 视点 | 眼位 (x,z) | 正前方向 | 前 120° 内巨构 | 达标 | 主景达标 | 结论 |
|---|---|---|---|---:|---:|---|
| START | (−22, −33.6) | az 180°（西；`physics.js:40 fwd=(sin yaw,cos yaw)`，`START.heading=−π/2`） | 11 | 11 | 5 | PASS |
| hub | (0, 0) | 无朝向 → 12 个 30° 步进扇区全审；最优扇区 az 300°，最差扇区也 ≥12 达标 | 12 | 12 | 12 | PASS |
| SITE_N | (0, −175) | az −90°（朝外/北） | 9 | 9 | 9 | PASS |
| SITE_E | (175, 0) | az 0°（朝外/东） | 10 | 10 | 7 | PASS |
| SITE_S | (0, 175) | az 90°（朝外/南） | 9 | 9 | 2 | PASS |
| SITE_W | (−175, 0) | az 180°（朝外/西） | 9 | 9 | 4 | PASS |

- 每视点明细：`audit.views.<vp>.qualifying`（达标结构：距离/近距/宽度/顶部仰角/中心仰角）、`structures_in_cone`（前 120° 全部巨构）、`props_in_cone`（达到同一门槛的广告牌/拱门/灯柱/飞艇）、`sectors`（hub 12 扇区）。
- START 面向西：主景 = arcology_b（31.9° 仰角，10.4° 宽）+ 西侧 4 座 skyline 塔（13–26°）；spire 中心在 67.3° 偏轴（锥外），仅轮廓边缘擦入 60° 半锥 0.2°——不计入，已记录。前 120° 内同时有 billboard_a_03、billboard_b_02、neon_arch_01/02、maglev_station_1 等道具达到视觉门槛。
- SITE_S 主景 = gate（33.2° 仰角、30.2° 宽，距 385 m）+ sky_landmark_antenna（az 120° 近旁）。

### 2.2 修正与红标（`fixes` / `layout_checks` / `red_flags`）

| ID | 级别 | 问题 | 修正 / 状态 |
|---|---|---|---|
| FIX-1 | 🔴 | 简报「每圈 ~36 段 120m 跨」在 R340/R372 上重叠 2.02×/1.85×（周长 2136/2337 m） | n=ceil(2πR/120) → R340 18 段（步进 20°，sx=0.999186）、R372 20 段（步进 18°，起始 8°，sx=0.981984），共 38 跨；桥墩隔一 9+10=19。m15 已采用 18/20 ✓ |
| FIX-2 | 🟡 | 灯柱 r290 违反 r≥300；r∈[325,387] 撞磁浮梁 | m15 改 az 15+30k、r 300/480 交替 ✓；本 plan 再推 k=4,10 → 480（FIX-7） |
| FIX-3 | 🟡 | 飞艇无朝向/航迹 | 与 m15 对齐：a_1 轨道 dir+1 4.5 m/s；a_2 静止 bob 1.2 m；b_1 往返 (430,190,320)↔(250,196,600)；b_2 轨道 dir−1 3.5 m/s；r ≤ 660，不穿 820 环 |
| FIX-4 | 🔴 | skyline r=820 与 3 个巨构占地相交（下表） | 环上自由方位窗：20–130°、151–234°、259–318°；建议 m4 移巨蛋（约 288°）与独石（约 285–300°），删/移冲突塔位。**尚未被 m4 采纳** |
| FIX-5 | 🔴 | m15 磁浮跨 `chord=2R·sin(π/n)` 留 1.82/1.45 m 接缝 | 改 `2R·tan(π/n)`；m15 已于 04:02 修（megacity.js:587 已核对）✓ |
| FIX-6 | 🔴 | m15 `ry = th + π/2` 让跨/墩/站台**径向**摆放（three r169 实测：与切线的点积在 45°/135° 为 0.000 / −1.000） | 应为 `ry = −th − π/2`（处处点积 +1.000；局部 +Z 朝内，16 m 托臂仍横跨桥面）。已两次上报 m15；**04:03 源码仍是 `th + π/2`，未修**。plan 用修正值 |
| FIX-7 | 🟡 | light_pylon k=4（az135 r300）与 k=10（az315 r300）压在 neon_arch_01/_03 上（10.7/10.4 m） | k=4,10 推到 r=480 → radii [300,480,300,480,480,480,300,480,300,480,480,480]；SAT 复检与全部实测占地 0 重叠。**m15 04:03 源码未改** |

**实测占地冲突（SAT，`layout_checks.footprint_overlaps`，全部来自 m4 skyline 与 m15 固定点位）**：
- `sky_tower_00` az340（92.5 m）、`sky_tower_01` az330（82.3 m）、`sky_tower_02` az320（0.03 m 擦边） vs arcology_a_1 底座；
- `sky_tower_08` az250（60.3 m） vs spire 裙座；`sky_landmark_monolith` az240（40.4 m） vs spire；
- `sky_tower_17` az140（71.2 m）、`sky_tower_16` az150（2.6 m） vs arcology_b 裙房/双塔；
- `sky_landmark_dome` az0 r150 vs arcology_a_1（88.5 m）、arcology_a_2（97.1 m）、refinery 角（51.8 m）。
m15 把静态几何按材质合并，冲突是视觉穿插（无碰撞体），但塔会从 spire 裙座 / arcology_a 底座 / arcology_b 裙房里长出来——协调者需在 m4 重出或 m15 放置时跳过这些节点（plan `layout_checks.ring_conflicting_towers` 给出名单）。

**其它检查**：全部实例 r ≥ 300.0 m ✓（最小 300.0，neon_arch）；skyline 内缘 720.6 m / 外缘 926.9 m；r=820 环窗（按实测塔半径上限）：spire 234.5–259.0°、arcology_a_1 318.0–354.0°、arcology_a_2 7.75–20.0°（宽塔半径提示）、arcology_b 130.75–151.0°。

## 3. 验收门结果（最新快照见 `audits/GLB-AUDIT.md` / `audits/verify_snapshot.json`）

**9/9 GLB PASS**（全部检查项）：

| GLB | tris | verts | KB | mats | 贴图 | 节点 | visual_audit bnd/nm/deg/inverted/floating | 备注 |
|---|---:|---:|---:|---:|---|---|---|---|---|
| mega_spire (m1) | 19104 | 27330 | 1107 | 9 | 1024² | 7/7 | 0/0/0/0/0 | 逐 primitive 预报：8 材质 |
| mega_arcology_a (m2) | 14046 | 24218 | 1074 | 10 | 1024² | 1/1 | 0/0/0/0/0 | 单节点 arcology_assembly；逐 primitive 闭合 ✓ |
| mega_arcology_b (m3) | 24724 | 24480 | 940 | 10 | 1024² | 6/6 | 0/0/0/0/0 | 逐 primitive 预报：7 材质 |
| mega_skyline (m4) | 23296 | 26079 | 1065 | 10 | 1024² | 31/31 | 0/0/0/0/0 | 28 塔 + 3 地标 |
| mega_maglev (m5) | 5964 | 11694 | 425 | 9 | 512² | 3/3 | 0/0/0/0/0 | 已去掉 mega_ads（改霓虹站名）✓ 逐 primitive 闭合 ✓ |
| mega_holo_ads (m6) | 10500 | 14973 | 735 | 10 | 1024² | 5/5 | 0/0/0/0/0 | mega_ads 128 tris 薄片（规则 8 允许）；逐 primitive 闭合 ✓ |
| mega_airships (m7) | 18312 | 18142 | 1098 | 10 | 2×1024² | 4/4 | 0/0/0/0/0 | 节点局部 bbox 对称于原点（艇身中心）✓ |
| mega_gate (m8) | 17312 | 23444 | 866 | 10 | 512² | 4/4 | 0/0/0/0/0 | 逐 primitive 闭合 ✓ |
| mega_refinery (m9) | 23448 | 28963 | 1144 | 9 | 512² | 10/10 | 0/0/0/0/0 | nm/coplanar 已清零 |

- 门禁项：`art_budget_check.py`（prop_kit ≤25k tris/≤30k verts/≤3072 KB/≤1024 px/≤12 mats/≤6 MB，全部 PASS）、材质名 ⊆ 共享调色板且 ≤10 种、必需节点名（mega_skyline 31 个 sky_tower_* 在 28–34 内）、`three_load_check.mjs` ok:true、封闭壳体（节点全部 primitive 焊接后无非法开放边；mega_ads/mega_windows 薄片允许并注明）。
- 官方 `visual_audit.py`（m16 代跑）：9 个全部 bnd=0、nm=0、deg=0、inverted_closed_shells=0、floating=0、coplanar=0；仅剩少量「相邻物体相交对」：spire 6、arcology_b 8、gate 5、refinery 9（堆叠细节，非悬空/翻面/共面）。
- **audit_double_sided 预报（集成必读）**：该工具按「单 primitive」判 sheet。m2/m5/m6/m8 逐 primitive 闭合（0 预报）；m1/m3/m4/m7/m9 的实体跨材质拆分 → 复制进 `public/assets` 后 `node tools/audit_double_sided.mjs --check` 会缺 SHEET_MATERIALS：`mega_dark, mega_glass, mega_hull, mega_steel, mega_trim, neon_amber, neon_cyan, neon_magenta, neon_red`（+ 仍开放的 `mega_ads`/`mega_windows` 图元）。处理：① `node tools/audit_double_sided.mjs --emit` 后更新 `src/world/assets.js` 的 `SHEET_MATERIALS`；或 ② 让 m1/m3/m4/m7/m9 逐 primitive 闭合（像 m5/m8）。渲染不受影响：节点是闭合实体，FrontSide 剔除安全。
- **JS（`--js`）**：m10 `sky.js`(selftest exit 0)、m11 `environment.js`、m12 `post.js`、m14 `neon_weather.js`(selftest exit 0)、m15 `megacity.js`(selftest exit 0) 通过 `node --check`；**m13 `neon_life.js` 缺失**（板面 d1 已 abandoned）。
- 集成模式（`--src`，用 `audits/_stage` 全量拷贝演练）：8/9 GLB PASS（当时 m5 未改，现已 PASS）；仓库门禁 `audit_double_sided --check`、`check-js`、`check-imports` 当前对既有库均 PASS；JS 交付物存在性中 `neon_life.js`/`neon_weather.js`/`megacity.js` 尚未进 `src/`（未集成，符合预期）。

## 4. 性能预算 (`out/PERF-BUDGET.md`)

- **常显 tris = 313,220 / 320,000 → OK（余 6,780，2.1%）**（m15 烘焙合并后无逐塔剔除，常显即顶点处理量）。
- **绘制 = 54 / 80 → OK**：19 个静态材质批次（合并全部地标+广告件+站台）+ instanced：airship_a 10 + airship_b 10 + maglev_span 7 + maglev_pylon 8。若全部克隆不合并 = 1171 draws。加 m14(≤6)（m13 缺失）≈ 60 ≤ 80。
- 场景 tris 明细（最大项，PERF-BUDGET §3 实测）：maglev_span 47,880（38×1260）、light_pylon 40,608（12×3384）、arcology_a 28,092（2×14046）、arcology_b 24,724、refinery 23,448、skyline 23,296、airship_a 20,928（2×10464）、spire 19,104、maglev_pylon 18,620（19×980）、gate 17,312、billboard_a 12,480（6×2080）、airship_b 12,472（2×6236）、neon_arch 8,512、maglev_station 7,448、billboard_b 4,960、billboard_c 3,336。
- **std 档估算（m15 `opts.quality='std'` / `QUALITY_STD`：非主景 skyline 隔一、light_pylon 8、billboard_b 2、仅 airship_a）**：313,220 − 35,144 = **278,076 tris / 44 draws**（宽裕）。hi/ultra = 默认计划。
- 单杠杆余量（若再增 tris 需回压）：light_pylon 3384→≤2719/节点、maglev_span 1260→≤1050/节点、maglev_pylon 980→≤560/节点、airship_a 9988→≤5984/节点（PERF-BUDGET §3 自动计算）。
- 显存：GLB 8.63 MB；贴图未压缩 RGBA+mips 39.12 MB（7×1024² 窗口图集 + 1×1024² ads + 2×1024² 飞艇 + 3×512²）；后处理新增 ~12.4 MB RT；合计 ≈ 60 MB（不含既有场景）。
- 每 GLB 门禁（25k tris/30k verts/3MB/10 mats/1024px/6MB）全部 PASS，单件合计 156,706 tris（9 GLB：19104+14046+24724+23296+5964+10500+18312+17312+23448）。
- 后处理（m12）：新增 ≈ 1.3–2.3 个全屏等量填充（半分辨率 anamorphic 4–8 抽头），≈ 0.4–0.9 ms @1080p 中端 GPU；夜间 bloom 乘子建议 `bloom.strength = QUALITIES[q].bloomStrength * (1 + 0.30*uNight)`（std 0.40→0.52 / hi 0.48→0.62 / ultra 0.55→0.72），main.js 一行（main 每帧覆写 bloom 参数）。
- 降级表见 PERF-BUDGET §6（neon_weather density 0.55/0.8/1.0；anamorphic taps 4/6/8；uCyberCA 0.0008/0.0014/0.002；shadow casters 0）。

## 5. 集成注意点（给协调者）

1. 复制 9 GLB 到 `public/assets/`；JS：m10 `sky.js`→`src/world/sky.js`、m11 `environment.js`→`src/world/environment.js`、m12 `post.js`→`src/fx/post.js`、m14 `neon_weather.js`→`src/world/`（或 `src/fx/`，接好 import）、m15 `megacity.js`→`src/world/megacity.js` 并调用 `createMegacity(scene,{quality})` + 每帧 `megacity.update(dt,elapsed,camera,env.state)`。**m13 `neon_life.js` 缺失**——需协调者补写或接受（动态车流/航标/探照光柱/广告闪烁将缺席）。
2. 运行 `node tools/audit_double_sided.mjs --emit` 并更新 `src/world/assets.js` 的 `SHEET_MATERIALS`（见 §3 预报），否则集成后的 `--check` 失败。
3. 集成后：`python3 .ultramath/smy2g33zh/m16/out/verify_round7.py --src public/assets`（GLB 门 + audit_double_sided --check + check-js + check-imports + JS 语法）。
4. m15 `megacity.js` 仍待修两处（04:03 源码核对）：**FIX-6** `ry = −th − π/2`（否则 38 跨 + 19 墩 + 2 站台呈风车径向摆放）；**FIX-7** 灯柱 k=4/10 推到 r=480（否则与 neon_arch 01/03 穿模）。selftest 的航向断言同步改。FIX-5（tan）已修。
5. m4 skyline 与巨构 10 处占地穿插（§2.2）：视觉硬伤（塔从 spire 裙座、arcology_a 底座、arcology_b 裙房里长出；巨蛋压 arcology_a_1/a_2 与 refinery）。需 m4 重出（移巨蛋/独石、移/删塔 00,01,02,08,16,17）或 m15 在放置时跳过冲突 sky_tower_* 节点。
6. 常显 tris 312k 当前 PASS；若 m1–m9 继续加面逼近 320k：首选 `quality:'std'`（277k/45 draws），或按 PERF-BUDGET §3 单杠杆回压。
7. 视点口径：「正前」= START 真实出生朝向（西，由 `physics.js:40` 推得；`config.js` 注释说 facing the plaza 与代码朝向不符，以代码为准）；SITE 为朝外；hub 无朝向 → 12 扇区全审取最优并给出最差扇区计数（全部 ≥12 达标）。
8. `megacity_plan.json` 的实例名与 m15 `instances[].name` 一致（`spire`、`arcology_a_1`…、`billboard_a_00`…、`airship_a_1`…）；磁浮跨在 m15 中重名 `maglev_span`，本 plan 用 `maglev_span_r1_00` 唯一名并附 `m15_name/ring/index`。

## 6. 遗留 / 未验证

- 未做真实 WebGL/浏览器整景渲染（环境无 Chromium/EEVEE）；各 GLB 的 Cycles 预览由成员产出、协调者亲看；本报告只覆盖几何/预算/视线/审计。
- m13 缺失（abandoned）。
- m4 环冲突、m15 FIX-6/FIX-7 取决于对应成员是否在收尾前更新；本报告与 plan/PERF 脚本可随时复跑得到新快照。
- `audit_double_sided --check` 只有在 GLB 真正复制进 `public/assets` 后才有意义；m16 用 `audits/_stage` 演练了集成模式（通过路径校验）。

STATUS: READY
