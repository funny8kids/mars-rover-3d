# 第六轮 · 建模质量精修（两阶段满编蜂群 · 无头 Blender）

> 用户要求：“充分使用无头 Blender，质量必须精致，不允许出现任何几何体拼接的低质量建模，找出所有存在纰漏的地方并修复、优化。”
> 两阶段蜂群（均 16 成员 · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人）：
> **6a `smy28e0d8`**（审计 + 按资产族修复，14/16 验收；m9 与 m16 产物落盘后复核采用）；
> **6b `smy2cen3n`**（按 m2 终检遗留清单清零，14/16 验收；m3 的 sol_tower 与 m16 的终检报告落盘后复核采用）。
> 修复脚本与全部审计/预览在 `.ultramath/smy28e0d8/`、`.ultramath/smy2cen3n/`（gitignored）；
> 脚本档案已复制到 `docs/g0a-refs/round6/scripts/`；审计台账/终检见 `ROUND6-FLAW-LEDGER.md`、
> `ROUND6-QA-SCORECARD.md`、`ROUND6-FINAL-QA.md`、`ROUND6-INTEGRATION-MANIFEST.tsv`。

## 1. 最终结果（`public/assets` 51 件 · 独立审计 m2 `visual_audit.py` 同口径，本机实测）

| 指标 | 基线（HEAD 预第 6 轮，50 件） | 6a 后 | **最终（51 件）** | 说明 |
|---|---:|---:|---:|---|
| 反转闭合壳 | 1 | 164 | **0** | 6a 重建引入的内翻壳 164 个（tank_farm 52 / solar_array 94 / gate 7 / spaceport_gate 8 / roadster 2 / sol_tower 1）全部翻正 |
| 可见共面 (m²) | 9,937.7 | 2,092.9 | **767.94** | −92.3%；其中 746.56 为 starship_stack 筒段内部端盖（朝向启发式计入、实际隐藏），其余 21.4 m² 分散 20 件（最大 sol_outposts 9.47、sol_districts 2.98、arch 2.68、launch_tower 1.91） |
| 悬空分量 | 244 | 69 | **20** | 仅 lander 11（2 散落罐体 + 9 条 DAWN-7 凸字笔画，运行时半埋 2.19 m 有证据）+ olm 9（静态 remap 前坐标，runtime-sim 实测落地 max gap 0） |
| 退化面 | 128 | 2 | **0** | portable_generator 最后 2 个共线薄片已删 |
| 非流形边 | 1,855 | 1,864 | **1,793** | 残余为贴边蜂窝/闭合壳接触（sol_truck 1,280、sol_outposts 184、sol_districts 120、sol_kite 64、starship 60、habitat_dome 20、crew_rover 4、flag_cloth 6） |
| 边界边 | 10,743 | 9,122 | **9,120** | 残余为有意开壳（starship 喷管内衬 4,521、portable_generator CC0 2,961、pipe_kit 插座口 942、sol_districts 玻璃/冰塔 696 等） |
| 三角数 | 975,170 | 1,058,155 | **1,071,889** | 重建加倒角/法兰/细节；全部资产仍在预算内 |

## 2. 全库闸门（最终 `public/assets` 实测）

- **m14 预算 `--all`：51/51 PASS**（修复前 HEAD 有 3 件 FAIL：arch 49,220→21,248、rover 38,468→24,676、tank_farm 29,432→22,940）。
- **`tools/audit_double_sided.mjs --check`：rc=0**（51 sheet 材质 / 38.3% 三角形保留 DoubleSide；`src/world/assets.js` SHEET_MATERIALS 已按 `--emit` 重新生成）。
- **`verify_asset_code_contracts.py`：PASS=23 WARN=2 INFO=4 FAIL=0**（5 件 drop-in 契约基线已更新为第 6 轮最终字节，`docs/g0a-refs/{m9,m16}/out/` 源件同步；C22/C26 为脚本自身既有 WARN）。
- **Node three r169 GLTFLoader：51/51 ok**（含全部材质/法线/bbox）。
- **`check-js`：0 syntax / 0 missing / 0 bare / 0 cycles**；`check-imports`：0 errors；`build_fonts.py --check` rc=0（963 码点）；`docs/GDD/check-consistency.py` overall=PASS。

## 3. 阶段 6a `smy28e0d8`（14 份验收；m9/m16 产物复核采用）

- **审计线**：m1 `tools/qa/glb_geo_audit.py`（51 件，56 P0 / 49 P1 / 18 P2，4 件认证干净）；m2 **162 张多视角 Cycles 预览** + 逐件几何仪测 + 视觉红队台账；m16 `tools/qa/glb_quality_gate.py`（候选 vs 基线 29 项检查）+ `QA-SCORECARD.md`。
- **修复 51 件中的 50 件**（13 组）：
  - m4 角色/机器人/无人机：astronaut 悬空件/胸缝(4 壳→1)/法线平滑；optimus_bot 双臂外浮 9–24 mm/双脚 39 mm/指根 7.5 mm/共面；**drone 旧件旋翼/腿轴全错乱→25,164 tris 重建**（40 段涵道）；第二轮修正肩标与胸缝。
  - m15 地标：**gate 252→10,512 tris 重建**（悬空顶梁/灯条）；arch 49k→21k（文字网格重网格化、悬空招牌组支托、檐口错轴）；spaceport_gate 爬梯/灯带/抱箍/天线/chevron（three bbox 修复）。
  - m11 岩体/晶体：crystal 平顶开口管（`_shard` 死代码）→完整晶尖+底托单一水密流形；rim_rock `u` 累积自乘 bug→按原意重建；rock_cluster 100 tris 二十面球+穿模→碎面岩体。
  - m10 套件：barrier_kit/beacon_kit（lens 桶身被布尔删掉→重建）/drum_crate（桶径 0.56 消互穿）/site_kit（锥/柱上下颠倒等）。
  - m13 观礼台：watch_deck 32 座椅朝向错 86°、坐板写反、ring_loft 缺内壁、灯组悬空 29 cm；teleport_pad 车削极点非流形；flag_mast 多处悬空；flag_cloth 认证不改。
  - m6 建筑：production_tent 轴向错乱重建；hub_plaza 地灯被埋/篦子穿插/hazard_ring；greenhouse 山墙玻璃/苗架/吊丝；habitat_dome 冠部被吞/罩帽缝；hab_link foil_band 堵孔/鞍座/绑带。
  - m7 城区：sol_tower X 斜撑 55→0.69 m² + 160 块腮板；sol_outposts 128 退化面/66 反向边/20 悬空岛/轮辐错层；sol_districts 重复面 80→0/共面 51.5→2.65/冰塔法兰/吊柱/露台板。
  - m12 标识仪器：**comm_dish 208→12,536 抛物面重建**；**telescope deg/rad 量纲 bug（15.2° vs 40°）+ 实心筒吞没物镜→重建**；lamp/hazard_sign/telemetry 悬空与共面。
  - m8 储罐管线：tank_farm 埋地球冠 5.5 m/支腿悬空/缓冲区重叠→立罐重建；cryo_tank 笼错向/弧板贴面；lox_stand 阀箱/支管；portable_generator 61 对反向唇片；pipe_kit 认证干净。
  - m14 GDD-assets 源库：46 件体检、11 件修复（见 `docs/g0a-refs/round6/gdd-assets-fixed/README.md`）。
  - m5 发射设施：olm/high_bay/launch_tower 整机轴线错乱→重建（olm 保持 remap 契约）；lander 面板半偏移/共面；starship_stack 焊缝带闭环/唇环。
  - m3 载具：roadster Starman 穿顶 35 cm+实心胎埋轮辐；crew_rover 72 胎块悬空/梯子错向/中轮无悬挂；sol_truck 27 悬空件+664 退化；sol_rover 104 退化；sol_kite 叶尖脱开；rover 预算 FAIL→24,676 tris 重建。
  - m9（耗尽前落盘）：overhead_crane/gantry_service 悬空装配簇清零、solar_array 288→8,112 重建、feeder_pillar、reactor_tap。

## 4. 阶段 6b `smy2cen3n`（14 份验收；m3/m16 落盘复核采用）

清零 m2 终检确认的遗留（前 → 后，m2 口径）：
- m7 gate inv 7→0、spaceport_gate inv 8→0（字节级反绕索引+NORMAL）。
- m9 hub_plaza 可见共面 17.44→0.0075 m²。
- m8 roadster inv 2→0 / 共面 0.156→0.018；rover 1.20→0.148 m²。
- m2 solar_array inv 94→0 / 共面 0.021→0（边框改斜接环、汇流条分段）。
- m1 tank_farm inv 52→0 / 共面 512.86→0 / float 5→0。
- m14 portable_generator deg 2→0；cryo_tank 共面 0.073→0 / float 2→0；pipe_kit 不改。
- m4 sol_districts 共面 103.66→2.98 m²。
- m6 high_bay 共面 8.62→0.006 m² / nm 15→0。
- m5 launch_tower 共面 140.28→1.91 m²。
- m12 olm 共面 2.46→0（runtime-sim 0）；reactor_tap 0.057→0。
- m11 gantry_service 共面 11.08→0.59 m² / nm 40→0 / dup 56→0。
- m13 overhead_crane 2.87→0.38 m²；feeder_pillar 0.003→0。
- m15 lander 共面 0.113→0.010 / nm 2→0 / float 12→11（运行时半埋 2.19 m 证明）；runtime 接地证据。
- m10 greenhouse 4.27→0 / float 38→0 / inc 16→0；habitat_dome 0.82→0 / nm 20→0 / float 3→0。
- m3 sol_tower 可见共面 525.61→0.58 m² / inv 1→0（逐层错开 73 mm 桶，删 40 块隐藏衬板，重建反转立杆）。
- m16 `ROUND6-FINAL-QA.md` + `ROUND6-INTEGRATION-MANIFEST.tsv`（51 件逐项指标、预算/质量闸/GLTFLoader/parity/确定性汇总）。

## 5. 声明性例外 / 豁免（协调者已复核并记录）

1. **整机轴向错乱重建**（bbox/TRS 变更，均属 P0 修复且无运行时契约冲突）：production_tent（srcrefs=0）、high_bay/launch_tower/olm（olm 保持 remap 前坐标与单材质；three 实测 runtime x±22 / y0..4.64 / z±22）。
2. **bbox 变更**：hub_plaza y 0.3212→0.200（移除 22 cm 半埋 hazard_ring）；telescope z_max +6.18 cm（修正 40° 仰角，props.js 40° baked、脚印不变）；tank_farm y_min −5.5→0（删埋地球冠）；sol_districts Zmax −17.5 mm（灯条回贴）；rover y_min −0.03→0（落地）；roadster y_max 1.595→1.256（Starman 收进座舱）；crew_rover x_min −3.5 cm / y_min +2 cm（梯轨改正/胎块落地）；lander_body 烘入网格 +3 cm bbox；gantry_service y_max 3.305→3.05（21 个错位 0.5 m 管卡环归位；C20 冠高 12.57 不变）；hub_lounge x_max −0.34 / hub_storage z_max −0.055（GDD-assets 预制件）。
3. **材质**：barrier_kit `bay/chamfer` 节点 bar_cast→bar_soot（钢护角，材质名集合不变）；rover `light_red` 5 槽并入 `light_amber`（prop_kit maxMats=12 硬限；src 重染仅用 rover_white/alu/hub/solar_cell）；SHEET_MATERIALS 重新生成（51 项）。
4. **刻意保留**：flag_cloth/pipe_kit 不改；CC0 双面开壳（portable_generator bnd 2,961、pipe_kit 942）；starship_stack 喷管内衬开边与内部端盖共面；glass/冰塔开壳（sol_districts bnd 696）；lander 11 + olm 9 floating 均为设计/坐标契约（证据见各报告）；非流形残余为闭合壳接触/贴边（列于 §1）。

## 6. 未验证项

- 无浏览器/WebGL 实机运行（VM 无 Chromium）：全部验证为无头 Blender Cycles 预览（人工目检 30+ 关键 before/after）、bmesh 几何审计、GLTFLoader r169 Node 载入、预算/契约/静态门。主观观感与运行时 draw/fps 仍需真机确认。
- m2 的 `coplanar_visible` 为“同向面 + 法线朝向”启发式（不做遮挡剔除），故内部端盖（starship_stack 746 m²）被计入；`floating` 为焊接连通+近距启发式，对齐/坐标契约件按报告豁免。
- 修复脚本完整档案在 `docs/g0a-refs/round6/scripts/`（只读存档，不参与运行时）；构建期中间件在 `.ultramath/`（不入库）。
