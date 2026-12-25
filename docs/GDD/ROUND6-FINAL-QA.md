# RED STARBASE · Round 6b 终检回归与终版记分卡（WP-R16 / m16）

> 生成时间：2026-12-25 03:06:39 UTC；只读验收（未修改任何 GLB / src / docs / tools / public/assets / .scratch/latest / smy28e0d8）。
> 被测对象：全库 51 件运行时 GLB（50 件 `.scratch/latest/<name>.glb` + `flag_cloth.glb` 无候选取 `public/assets/flag_cloth.glb`）；每件的验收对象 = 对应 WP 成员 `.ultramath/smy2cen3n/<member>/out/<name>.glb`（存在则用，否则回退输入）。
> 工具口径：m2 `visual_audit.py`（同脚本同参数）、`docs/GDD-refs/m14/art_budget_check.py --repo <stage> --all`、`tools/qa/glb_quality_gate.py <cand> <input>`（29 项检查）、Node 24 + three r169 `GLTFLoader`、`docs/GDD/canon/verify_asset_code_contracts.py --repo <stage>`。

## 0. 结论（先行）

- 51 件运行时 GLB：**22 件有成员 out**（其中 21 件字节发生变化，1 件 `pipe_kit` 为逐字节拷贝），其余 29 件回退输入候选。
- m2 同口径全库合计（输入 → out）：
  - 反转闭合壳 `inverted_closed_shells`：**164 → 0**
  - 可见共面 `coplanar_visible_area`：**2092.92 → 767.94 m²**
  - 悬空 `n_floating`：**69 → 20**
  - 退化面 `degenerate_faces`：**2 → 0**
  - 非流形边 `nonmanifold_edges`：**1870 → 1793**；边界边 `boundary_edges`：**9122 → 9120**；重复面组 `duplicate_face_groups`：**7712 → 7656**
- m14 预算 `--all`：**51/51 PASS**；质量闸：**21/21 PASS**（所有字节变化的修复件；未改动件不适用）；GLTFLoader：**51/51 PASS**；贴图字节/材质参数/节点层级 parity：**21/21 通过**（余 2 件仅 Blender 导出 1e-7 ULP 四元数舍入 <gate 1e-4 容差）。
- 确定性：已有 out 的成员修复脚本从 `.scratch/latest` 重跑到 m16/rerun 后，与交付 out **逐字节 sha256 相同**（见 §6）。

## 1. 全库 51 件逐件指标表（m2 口径，输入候选 → out/chosen）

| asset | WP/member | src | tris in→out | inv | coplvis m² | float | deg | nm | bnd | budget | gate | 3load | parity | WP 目标 |
|---|---|---|---:|---|---:|---|---|---|---|---|---|---|---|---|
| arch | - | input | 21232 | 0 | 2.68 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| astronaut | - | input | 11752 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| barrier_kit | - | input | 3384 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| beacon_kit | - | input | 8920 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| comm_dish | - | input | 12536 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| crew_rover | - | input | 43126 | 0 | 0.06 | 0 | 0 | 4 | 0 | PASS | = | PASS | = |  |
| cryo_tank | m14 WP-R14 | out | 37436→37436 | 0→0 | 0.07→0.00 | 2→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK |  |
| crystal | - | input | 1766 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| drone | - | input | 25164 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| drum_crate | - | input | 12248 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| feeder_pillar | m13 WP-R13 | out | 3684→3684 | 0→0 | 0.00→0.00 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | copl<= 0.0 |
| flag_cloth | - | input | 13080 | 0 | 0.00 | 0 | 0 | 6 | 0 | PASS | = | PASS | = |  |
| flag_mast | - | input | 4602 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| gantry_service | m11 WP-R11 | out | 33956→33832 | 0→0 | 11.08→0.59 | 0→0 | 0→0 | 40→0 | 0→0 | PASS | PASS | PASS | OK | nm<= 0 copl<= 0.5891 zmax 12.57 |
| gate | m7 WP-R7 | out | 10512→10512 | 7→0 | 0.00→0.00 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | inv 0 |
| greenhouse | m10 WP-R10 | out | 26612→26648 | 0→0 | 4.27→0.00 | 38→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK |  |
| hab_link | - | input | 7172 | 0 | 0.41 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| habitat_dome | m10 WP-R10 | out | 35376→35376 | 0→0 | 0.82→0.00 | 3→0 | 0→0 | 20→0 | 0→0 | PASS | PASS | PASS | OK |  |
| hazard_sign | - | input | 2548 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| high_bay | m6 WP-R6 | out | 17808→17808 | 0→0 | 8.62→0.01 | 0→0 | 0→0 | 15→0 | 0→0 | PASS | PASS | PASS | OK | nm 0 copl<= 0.0058 zmax<= 33.77 |
| hub_plaza | m9 WP-R9 | out | 8184→8184 | 0→0 | 17.44→0.01 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | copl<= 0.0075 zmin 0.0 zmax 0.2 |
| lamp | - | input | 9904 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| lander | m15 WP-R15 | out | 20292→20292 | 0→0 | 0.11→0.01 | 12→11 | 0→0 | 2→0 | 0→0 | PASS | PASS | PASS | OK | nm 0 |
| launch_tower | m5 WP-R5 | out | 15776→16040 | 0→0 | 140.28→1.91 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | inv 0 nm 0 float 0 copl<= 1.9111 |
| lox_stand | - | input | 21228 | 0 | 0.01 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| olm | m12 WP-R12 | out | 21616→21616 | 0→0 | 2.46→0.00 | 9→9 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK |  |
| optimus_bot | - | input | 11396 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| overhead_crane | m13 WP-R13 | out | 22780→22780 | 0→0 | 2.87→0.38 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | copl<= 0.3787 |
| pipe_kit | m14 WP-R14 | out | 12340 | 0 | 0.00 | 0 | 0 | 0 | 942 | PASS | = | PASS | = |  |
| portable_generator | m14 WP-R14 | out | 26356→26354 | 0→0 | 0.00→0.00 | 0→0 | 2→0 | 75→75 | 2963→2961 | PASS | PASS | PASS | OK | deg 0 |
| production_tent | - | input | 10956 | 0 | 0.83 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| reactor_tap | m12 WP-R12 | out | 9980→9980 | 0→0 | 0.06→0.00 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK |  |
| rim_rock | - | input | 16128 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| roadster | m8 WP-R8 | out | 10684→10684 | 2→0 | 0.16→0.02 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | inv 0 copl<= 0.0184 |
| rock_cluster | - | input | 2804 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| rover | m8 WP-R8 | out | 24676→24676 | 0→0 | 1.20→0.15 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | copl<= 0.148 |
| site_kit | - | input | 20700 | 0 | 0.10 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| sol_districts | m4 WP-R4 | out | 68364→68364 | 0→0 | 103.66→2.98 | 0→0 | 0→0 | 120→120 | 696→696 | PASS | PASS | PASS | OK | nm<= 120 copl<= 2.9795 |
| sol_kite | - | input | 10448 | 0 | 0.00 | 0 | 0 | 64 | 0 | PASS | = | PASS | = |  |
| sol_outposts | - | input | 65846 | 0 | 9.47 | 0 | 0 | 184 | 0 | PASS | = | PASS | = |  |
| sol_rover | - | input | 51852 | 0 | 0.03 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| sol_tower | m3 WP-R3 | out | 36812→36308 | 1→0 | 525.61→0.58 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | inv 0 copl<= 0.582 |
| sol_truck | - | input | 66396 | 0 | 0.84 | 0 | 0 | 1280 | 0 | PASS | = | PASS | = |  |
| solar_array | m2 WP-R2 | out | 8112→9096 | 94→0 | 0.02→0.00 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK(10ULP) | inv 0 nm 0 bnd 0 deg 0 float 0 copl<= 0.0 |
| spaceport_gate | m7 WP-R7 | out | 21572→21572 | 8→0 | 0.30→0.29 | 0→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK | inv 0 |
| starship_stack | - | input | 44425 | 0 | 746.56 | 0 | 0 | 60 | 4521 | PASS | = | PASS | = |  |
| tank_farm | m1 WP-R1 | out | 22940→22940 | 52→0 | 512.86→0.00 | 5→0 | 0→0 | 0→0 | 0→0 | PASS | PASS | PASS | OK(5ULP) | inv 0 float 0 copl<= 0.0 |
| telemetry_board | - | input | 4596 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| teleport_pad | - | input | 11972 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| telescope | - | input | 15580 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |
| watch_deck | - | input | 43606 | 0 | 0.00 | 0 | 0 | 0 | 0 | PASS | = | PASS | = |  |

注：`src=out` 表示使用成员 out；`=` 表示与输入相同（未改动件 / pipe_kit 字节拷贝）。

## 2. 22 件 WP 修复件：缺陷 → 修法 → 残余（摘要）

- **cryo_tank**（m14 · WP-R14）：out 指标 inv 0→0、coplvis 0.073→0.000 m²、float 2→0、deg 0→0、nm 0→0、bnd 0→0、tris 37436→37436。修法：10 组毫米级错层/沉入/贴座清除 124 对共面（0.073→0.000 m²）与 2 悬空箭头片（float 2→0）；法线/索引字节不变。遗留 inconsistent_edges 32（99.943%，输入即有，第5轮 m8 弧形饰带端盖，未劣化）。
- **feeder_pillar**（m13 · WP-R13）：out 指标 inv 0→0、coplvis 0.003→0.000 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 3684→3684。修法：输入 copl 仅 0.0028 m²；清理后 0.000 m²，其余指标/节点/预算不变。
- **gantry_service**（m11 · WP-R11）：out 指标 inv 0→0、coplvis 11.083→0.589 m²、float 0→0、deg 0→0、nm 40→0、bnd 0→0、tris 33956→33832。修法：扶手立柱-甲板边梁等 1713 对共面按组错层/沉入/去重（>copl_tol），nm 40→0（拆共享焊接边），并删除重复内面。copl 11.08→0.59 m²（≤2），tris 33,956→33,832，bnd 0，y_max/C20 冠高 12.57 不变。
- **gate**（m7 · WP-R7）：out 指标 inv 7→0、coplvis 0.000→0.000 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 10512→10512。修法：7 个 44-tri 内翻倒角盒壳（post_l/post_r）反绕向+取反顶点法线（外科二进制补丁，其余字节不变）。inv 7→0，其余指标全 0 不变。
- **greenhouse**（m10 · WP-R10）：out 指标 inv 0→0、coplvis 4.272→0.000 m²、float 38→0、deg 0→0、nm 0→0、bnd 0→0、tris 26612→26648。修法：压条/框架/步道板按组错层消可见共面；float/nm 处理见 m10 报告。
- **habitat_dome**（m10 · WP-R10）：out 指标 inv 0→0、coplvis 0.825→0.000 m²、float 3→0、deg 0→0、nm 20→0、bnd 0→0、tris 35376→35376。修法：habitat_shell 自共面/玻璃窗错层；nm/float 处理见 m10 报告。
- **high_bay**（m6 · WP-R6）：out 指标 inv 0→0、coplvis 8.620→0.006 m²、float 0→0、deg 0→0、nm 15→0、bnd 0→0、tris 17808→17808。修法：track/wall 共面组按层错层（3–9cm >copl_tol 63mm）；vent 叶片外移 25mm 解开 4-面共边 nm 15→0；wall_w 竖肋移到外侧对齐立面；copl 8.62→0.006 m²。zmin −0.12 保留（11 个柱础/墙脚/导靴有意埋入 4–12cm；抬到 0 会与地面共面并破 bbox parity；闸 PASS）。
- **hub_plaza**（m9 · WP-R9）：out 指标 inv 0→0、coplvis 17.439→0.007 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 8184→8184。修法：铺装外缘内缩 30mm、路缘抬升 10mm、缝/门槛按 >16mm 容差或换 10mm d 桶错层（2–4mm 仍在 m2 容差内故不可行）。copl 17.44→0.0075 m²（≤2）；bbox 0..0.20 不变。
- **lander**（m15 · WP-R15）：out 指标 inv 0→0、coplvis 0.113→0.010 m²、float 12→11、deg 0→0、nm 2→0、bnd 0→0、tris 20292→20292。修法：nm 2→0（两条 44-tri 油箱管壳焊接边：一壳 +1mm 解开）；8 对腿销钉轴向缩 0.34→0.25 清除共面（0.11→0.01 m²）；1 个浮空舱门铰链环 X −55mm 就座（float 12→11）。运行时 dawn7 rotation/dy 复核证明其余 11 个静态悬空分量落地（见 m15 REPORT）；bbox/nodes/TRS 与输入逐位一致。
- **launch_tower**（m5 · WP-R5）：out 指标 inv 0→0、coplvis 140.281→1.911 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 15776→16040。修法：platform_* 自共面与管箍/板件内部重合面按 >copl_tol 错层/搭接并删除完全重复内面；臂梁/夹指等 9 肋并入板体。tris 15,776→16,040；copl 140.28→1.91 m²（≤10）；inv/float/nm/bnd 0。
- **olm**（m12 · WP-R12）：out 指标 inv 0→0、coplvis 2.461→0.000 m²、float 9→9、deg 0→0、nm 0→0、bnd 0→0、tris 21616→21616。修法：water_ring_0 沉 40mm 解除与 clamp 基座顶面 2.22m² 共面；clamp_base_* 销鼓加高/侧块错位等；共面 2.46→0.000 m²。浮空 9（300-tri @z 8.04/14.85/21.0）在运行时 alignLaunchFurniture remap 后落地（成员定量复核，见 m12 REPORT）；static 坐标保持 remap 前坐标系。
- **overhead_crane**（m13 · WP-R13）：out 指标 inv 0→0、coplvis 2.872→0.379 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 22780→22780。修法：自共面 836 对/2.87m² 按组微移/错层，重跑后 0.38m²（≤1）；C21 全闭壳、bbox/parity 与 C20 复算保持。
- **pipe_kit**（m14 · WP-R14）：未改(同输入) 指标 inv 0→0、coplvis 0.000→0.000 m²、float 0→0、deg 0→0、nm 0→0、bnd 942→942、tris 12340→12340。修法：认证干净：deg/nm/inv/float/copl/重复面 0、绕向 100%；bnd 942 = CC0 管件两端插座开口（有意开壳）。输出为输入逐字节拷贝（sha 相同），不改。
- **portable_generator**（m14 · WP-R14）：out 指标 inv 0→0、coplvis 0.000→0.000 m²、float 0→0、deg 2→0、nm 75→75、bnd 2963→2961、tris 26356→26354。修法：仅删除 2 个真实零面积共线薄三角并压缩 2 个孤立顶点：deg 2→0，bnd 2963→2961。CC0 双面开壳 bnd 2961/nm 75 与法线/UV/贴图字节原样保留（豁免）。
- **reactor_tap**（m12 · WP-R12）：out 指标 inv 0→0、coplvis 0.057→0.000 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 9980→9980。修法：brace 自共面 0.057→0.0002 m²；套筒/腿按 outward 方向 5mm 错层；102 节点 TRS/拉伸契约不变。
- **roadster**（m8 · WP-R8）：out 指标 inv 2→0、coplvis 0.156→0.018 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 10684→10684。修法：2 个反转轮辋闭合壳翻正（反绕向+取反法线）；glass~cabin 共面：座舱壳沿法线内沉 4.0mm（玻璃仍为外轮廓，bbox 不变）。inv 2→0，copl 0.156→0.0184 m²（≤0.02）。
- **rover**（m8 · WP-R8）：out 指标 inv 0→0、coplvis 1.200→0.148 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 24676→24676。修法：solar_cells2 整板下移 3.5mm 离 deck 顶 5mm；bayin±1 外侧面外扩 4mm（与 bayrim/louver 各留 4mm 三层错落）。copl 1.20→0.148 m²（≤0.2）；tris/nodes/bbox 不变。
- **sol_districts**（m4 · WP-R4）：out 指标 inv 0→0、coplvis 103.656→2.979 m²、float 0→0、deg 0→0、nm 120→120、bnd 696→696、tris 68364→68364。修法：hab_stone~hab_wire 等 +Z 重合大面饰层/线框错层 2–5mm，完全重复面去重。残余可见共面 2.98 m²（≤5 目标，51 族小搭接缝，成员留证不改）；nm 120（实测为 arcade/atrium/hab 等薄壳相交边）与 bnd 696（atrium_glass 256 + ice_lagoon 216 等有意玻璃/开壳）保持输入同值并给证据。
- **sol_tower**（m3 · WP-R3）：out 指标 inv 1→0、coplvis 525.611→0.582 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 36812→36308。修法：tower_fixed_bare~tower_fixed_alloy 等同面大面饰层错层/内缩，残余共面对错层/去重；catch_plus_weld 反转壳翻正。
- **solar_array**（m2 · WP-R2）：out 指标 inv 94→0、coplvis 0.021→0.000 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 8112→9096。修法：94 反转壳按 flood-fill 分量翻绕向+角点法线；4 根穿插边框盒改为单一闭合斜接倒角框环；横汇流条在竖条处分 6 段留 2mm 净空；pylon 地脚螺栓杆顶内缩 11mm（藏于螺母内）。tris 8,112→9,096（+984），<25k；inv/nmd/bnd/deg/float/copl 全 0。
- **spaceport_gate**（m7 · WP-R7）：out 指标 inv 8→0、coplvis 0.296→0.293 m²、float 0→0、deg 0→0、nm 0→0、bnd 0→0、tris 21572→21572。修法：8 个 68-tri 内翻螺栓壳（chan_brk*）反绕向+取反法线。inv 8→0。残余 m2 可见共面 0.2933 m²/236 对为 m2 16.96mm 大容差命中的 1–5mm 实体错层（非真 z-fight；WP 未设 copl 目标，成员留证不改）。
- **tank_farm**（m1 · WP-R1）：out 指标 inv 52→0、coplvis 512.862→0.000 m²、float 5→0、deg 0→0、nm 0→0、bnd 0→0、tris 22940→22940。修法：52 反转闭合壳按连通壳体积翻正（其中 4 颗微型螺栓为 m2 float32 原点式体积误报，体积展大后转正）；共面按 >copl_tol(64mm) 分离：lox/ch4 管腿/法兰环/手轮环/盖板微移 85–140mm；5 悬空→0（手轮加辐条/栏杆接柱）。残余：n_loose_gap 695（≤14cm 原装配缝，非悬空）；无新开边。

## 3. 剩余遗留与理由（诚实清单）

### 3.1 本轮 WP 修复件内的残余（均低于各自 WP 目标或已量化豁免）

- `cryo_tank`: inconsistent_edges=32
- `gantry_service`: coplvis=0.589 m²
- `high_bay`: coplvis=0.006 m²
- `hub_plaza`: coplvis=0.007 m²
- `lander`: coplvis=0.010 m², float=11
- `launch_tower`: coplvis=1.911 m²
- `olm`: float=9
- `overhead_crane`: coplvis=0.379 m²
- `pipe_kit`: bnd=942
- `portable_generator`: nm=75, bnd=2961
- `roadster`: coplvis=0.018 m²
- `rover`: coplvis=0.148 m², dupg=504
- `sol_districts`: coplvis=2.979 m², nm=120, bnd=696, dupg=4756
- `sol_tower`: coplvis=0.582 m²
- `spaceport_gate`: coplvis=0.293 m²

### 3.2 非本轮 WP 指派的 29 件（沿用输入候选，未改动）的既有残余

未列入本轮 16 个 WP，输入候选（smy28e0d8 第5轮已验收版）原样保留，本次未改动；下列残余为第5轮验收后独立审计已记录但未指派本轮的既有项。

| asset | inv | coplvis m² | float | deg | nm | bnd | dupg | 主要可见共面对（输入/未改） |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| arch | 0 | 2.683 | 0 | 0 | 0 | 0 | 0 | flange2_1~seg2_1 0.34; flange2_-1~seg2_-1 0.34 |
| crew_rover | 0 | 0.063 | 0 | 0 | 4 | 0 | 0 | wh-1.45_p_drum~wh-1.45_p_cleat1 0.00; wh1.45_n_drum~wh1.45_n_cleat5 0.00 |
| flag_cloth | 0 | 0.000 | 0 | 0 | 6 | 0 | 0 | — |
| hab_link | 0 | 0.405 | 0 | 0 | 0 | 0 | 0 | collar.001~shell 0.01; shell~collar.001 0.01 |
| lox_stand | 0 | 0.006 | 0 | 0 | 0 | 0 | 0 | brace_0.3_1_1.62~brace_0.3_1_1.62_b 0.00; brace_0.3_1_1.62~brace_0.3_1_1.62_b 0.00 |
| production_tent | 0 | 0.832 | 0 | 0 | 0 | 0 | 0 | wall_-1~wall_-1 0.17; wall_-1~wall_-1 0.17 |
| site_kit | 0 | 0.104 | 0 | 0 | 0 | 0 | 0 | cover.001~stake_body 0.02; cover.001~stake_body 0.02 |
| sol_kite | 0 | 0.000 | 0 | 0 | 64 | 0 | 48 | — |
| sol_outposts | 0 | 9.473 | 0 | 0 | 184 | 0 | 2348 | W_hangar~W_hangar 1.67; W_hangar~W_hangar 0.63 |
| sol_rover | 0 | 0.033 | 0 | 0 | 0 | 0 | 0 | sol_chassis~sol_chassis 0.00; sol_chassis~sol_chassis 0.00 |
| sol_truck | 0 | 0.843 | 0 | 0 | 1280 | 0 | 0 | T8_tread_0~T8_tread_0 0.06; T8_tread_3~T8_tread_3 0.06 |
| starship_stack | 0 | 746.562 | 0 | 0 | 60 | 4521 | 0 | booster_inox~booster_cryo 5.89; booster_inox~booster_cryo 5.89 |

说明：上述 29 件（含 starship_stack 746.56 m² 可见共面、sol_outposts 9.47 m²、arch 2.68 m²、sol_truck nm 1280、production_tent / hab_link / site_kit / sol_rover / crew_rover / lox_stand / sol_kite / flag_cloth 等）均不在本轮 16 个 WP 的指派范围内，本轮未对其做任何修改。它们是第 5 轮已验收候选的既有残余，若协调者要求清零需另开 WP 指派。

## 4. 验收闸结果

### 4.1 m14 预算 `art_budget_check.py --repo <stage> --all`

- 结果：`SUMMARY assets=51 pass=51 fail=0  (exit 0)`（stage/public/assets = 51 件 chosen 文件镜像）。
- 输入基线：51/51 PASS（`.ultramath/smy2cen3n/m16/audits/budget/inputs.txt`）。当前 public/assets（未集成旧版）直接 `--all` 有 3 件旧版 FAIL（arch/rover/tank_farm），集成后应以新版 51 件为准。

### 4.2 质量闸 `tools/qa/glb_quality_gate.py <out> <input>`（29 项）

- 字节变化的修复件：21/21 PASS，failed=[]，无需 waiver。
- 未改动件（29 件 + pipe_kit 字节同输入）：不适用（candidate=baseline）。
- 相对 `public/assets` 的第 5 轮 parity waiver 数值未变；本轮验收基线为 `.scratch/latest`，**无新增 waiver**。

### 4.3 Node 24 + three r169 GLTFLoader

- 51/51 文件 parseAsync 成功、meshes/tris>0、bbox 可计算（`audits/three/three_all.json`，revision=169）。

### 4.4 `verify_asset_code_contracts.py`

- `[FAIL      ] C02 public/assets 5 件 == g0a-refs 源件 == 记录的入库 sha256`
- `[PASS      ] C20 overhead_crane：carryOnPortal 落位复算（columnLine=5.6, s=0.86, host=gantry_service.glb max.y）`
- `[PASS      ] C21 overhead_crane：新件 7 材质全部 0 边界边（闭壳）→ assets.js:178 FrontSide 剔除安全`
- `SUMMARY: PASS=22 WARN=2 INFO=4 FAIL=1`
- `VERDICT: FAIL`
- 说明：staged（把 5 件 drop-in 资产替换为第5/6轮候选）下 C02 失败仅因脚本内 `BASELINE[*].new_sha` 仍记录上一轮入库 sha 与 docs/g0a-refs 源件；C04–C29 全部 PASS（含 C20 carryOnPortal 复算、C21 overhead_crane 7 材质全闭壳）。当前仓库 HEAD（未集成）直接运行：`SUMMARY: PASS=23 WARN=2 INFO=4 FAIL=0 → VERDICT: PASS`。集成时需协调者同步更新 docs/g0a-refs 与 BASELINE 记录（超出本轮只读范围）。

### 4.5 贴图字节 / 材质参数 / 节点 parity（m16 独立 `glb_parity.py`）

- 所有字节变化修复件：内嵌 image 字节 sha256 逐一相同、材质名/材质参数 JSON 相同、节点路径/父子/局部 TRS（≤1e-5 数值容差）/节点→材质指派 相同、extensionsUsed 相同。
- 仅有 2 件存在 float32 1-ULP 四元数舍入（Blender 再导出）：solar_array（10 节点，Δq≈6e-8）、tank_farm（5 节点，Δq≈1.2e-7），远低于质量闸 1e-4 容差。

## 5. 可集成清单

集成目标：`public/assets/<name>.glb` ← 下表 chosen 文件（22 件取成员 out；其余 29 件取 `.scratch/latest` 输入候选，因为当前 public/assets 仍是第 5 轮之前旧版）。完整清单与 sha256 见 `INTEGRATION-MANIFEST.tsv`。

| asset | 集成来源 | sha256 | 说明 |
|---|---|---|---|
| arch | input(.scratch/latest) | `f455041dc0131e1f5d8a542f4978ff76c33ad3676a34adaca7eb601d3c3de9e7` | unchanged |
| astronaut | input(.scratch/latest) | `ff5d10ed3eb216459146a37b62bf275f629c891c66082f62eeec9df17db9d61f` | unchanged |
| barrier_kit | input(.scratch/latest) | `25dd1f460ac0a60ad7b0e63c87ebd6a9879919224b8e6febb12c641d44af47fe` | unchanged |
| beacon_kit | input(.scratch/latest) | `9f79a8bffc3107e6dfb737ab89a5116c2131fc6cb6aa64ed6070da3d8a0337e2` | unchanged |
| comm_dish | input(.scratch/latest) | `5bcc77c5ae1d88191bbe3eb351963d0a78a3e1c08d3e192d24a05d427dc84bac` | unchanged |
| crew_rover | input(.scratch/latest) | `029b76e51a4291576e57b32143137c4f581d1d48afdbd7e2045cf414ccb7ad4c` | unchanged |
| cryo_tank | m14/out | `31eb606550f35b8b98373c6bca2237c3a1f393fca2ff494c4e6cf64b29459b5b` | changed |
| crystal | input(.scratch/latest) | `e986f7d5efb2857071db3232abaa393f82ec9c91778bd755a3528842e9e0bc97` | unchanged |
| drone | input(.scratch/latest) | `5360ac6f333f625d67ab90937534611203e659466fca54157953675065b5c5a2` | unchanged |
| drum_crate | input(.scratch/latest) | `14efdb70ccc44c22702676a99a5a880fb2d3e3b2d57ed5495d129f78a1df1985` | unchanged |
| feeder_pillar | m13/out | `5a4bb950004e0e7ab6a28cdf9184c7fbdb701047504a96d5dbecc6b7de0d81b4` | changed |
| flag_cloth | input(.scratch/latest) | `da89e8c0eeceefd7b3d120a16abf17c93aba6562a281f8eda3b7748573c110f6` | unchanged |
| flag_mast | input(.scratch/latest) | `82720b31afa30e1a3bb1b0ac1cad402930e7759fa101df848497a7598c67f7f2` | unchanged |
| gantry_service | m11/out | `21cb973a198d66953f6726efbf4fc54c056eaa94bb298f847d93583fd18323f4` | changed |
| gate | m7/out | `07f34601e8bb859b338588c77ad6a78e25470f455e18a2e5edd64768aabc1234` | changed |
| greenhouse | m10/out | `0b845215fcb82d5b25c5e62862e9c784eac121c2c6bbead1bfdec9f2fcc22f62` | changed |
| hab_link | input(.scratch/latest) | `e9cad85e7c4a51db10a2f19742b8e37a6a42a9001d12e3b482e0d14660518f2d` | unchanged |
| habitat_dome | m10/out | `40bdd9c143f2c8393c928533da6926341a84133d9dc9f33e3e899dc462de48e4` | changed |
| hazard_sign | input(.scratch/latest) | `4b2bfde4092a4440a35eddfa20109173451aff77a587f549434b7ca70e2278db` | unchanged |
| high_bay | m6/out | `9cb4b0ffa21b4145bc2a1a2acdf73734563af4f030dd2ed87d380ef9400fce6e` | changed |
| hub_plaza | m9/out | `a48300d428fb6860142b892038f3111d03c7a02ceb0ea3b6a353a2a425282927` | changed |
| lamp | input(.scratch/latest) | `ba7aea586d208cbad53e1f538f25a97dd22187b70106e2582835ca7bf1cd530a` | unchanged |
| lander | m15/out | `908c4bc8fb43d67492627588ddb83beeec815b93e88bdbff9b1bc2d6babd66a6` | changed |
| launch_tower | m5/out | `fb2aec79ecdd1bb0cad48969453d343cb2a94b5ef7386359395f1cdc443eac20` | changed |
| lox_stand | input(.scratch/latest) | `71c35d2ded51ee8c4d8f68185aa4ae4d671dc54798ab7bcfcaaa4f5b3983fc7d` | unchanged |
| olm | m12/out | `95e0823b425cad21c6c7942109d87ce2df86ab482bed9cb83796bce0df4f23c0` | changed |
| optimus_bot | input(.scratch/latest) | `23745fc5d03c016ec776e1e9cd2d0043ce42c906086c9bec4121b88431e3ca84` | unchanged |
| overhead_crane | m13/out | `d8058937900a8ac40ef15a8a8fa09514799aa617cbd8943bfbae27be6cf0ce31` | changed |
| pipe_kit | m14/out | `bd52b657d420d84764b828132a852d1413645feaa5fccd3808ac80aebfb56548` | unchanged |
| portable_generator | m14/out | `4d578217d03d0af7e28246d387757ac329d7bc2263320412dcde3ad466232c96` | changed |
| production_tent | input(.scratch/latest) | `bc2c4fd76a5a23575373054b6b76dc3fd834c0779137a607941e8582bcdf8e11` | unchanged |
| reactor_tap | m12/out | `b509ff512671cb64b5b4ed63626e5e1a4f36df79cb4944d5dc929fff440113dc` | changed |
| rim_rock | input(.scratch/latest) | `4ef1dd149a536497a47f57a9b3b76df1db4715a03cdfeabc5b59c496ea7c88a2` | unchanged |
| roadster | m8/out | `b7ee2b81af8a91b430e93196d86a97767a8746717739bdc682f752db1fca32f7` | changed |
| rock_cluster | input(.scratch/latest) | `50df74cee4c24b100dc17ff40c1c3599d184f6af153323cd0beaa5e9ffb674dc` | unchanged |
| rover | m8/out | `aea9d087e015aa30ba5a41b8f782d255e4b26f95d0bb552c2c2aeb8fa08f675f` | changed |
| site_kit | input(.scratch/latest) | `5182a58f4b415b6984a8f916a328c0282ff3e5ade7dc39469e20f882e39fd918` | unchanged |
| sol_districts | m4/out | `b7cb5b9d333d018e8335d9816c231ad9033b817d25d91aded5935dc0f0ab2e3c` | changed |
| sol_kite | input(.scratch/latest) | `c22c8a2942083727c1e7bc69c8bee1af8eea7ec4a50037ca25cd4fd2bcf0a3aa` | unchanged |
| sol_outposts | input(.scratch/latest) | `87a00c263e001faec465ed842939e65ffb0d48a3e15609417781f169c34d8d96` | unchanged |
| sol_rover | input(.scratch/latest) | `e6839bbbe94540c2b5b99ae3459774c0d7cc11d03ea5767f5a6c29fb8c5e7f44` | unchanged |
| sol_tower | m3/out | `16e93037904c49690482e357f351bbeb6fe3e745f1891965090faf879d05ea2f` | changed |
| sol_truck | input(.scratch/latest) | `fe5789ccba706c962a87c2b4a52dd0718822f486e693e2236c828cf1984f8ec2` | unchanged |
| solar_array | m2/out | `d99b32f1588a3eaa4bd0c744acb67807930d72e53a613d0d746227009e962096` | changed |
| spaceport_gate | m7/out | `d90d58061df22bf976d795daccb10cf48f105feb04e249a7027119bed2efe2f6` | changed |
| starship_stack | input(.scratch/latest) | `9c07e10a2b26b2bbfa003c92c0bccad2d472b1fb690c07adc182809b29f3eac9` | unchanged |
| tank_farm | m1/out | `f1c9bd65166dc6c7c80d8a80702f63e1fc338940c664aa5a49867e893935b62e` | changed |
| telemetry_board | input(.scratch/latest) | `1a63e5f23b3b6cc288a8bd32def6294d859496a1cde0b5fbb0aefbdcb3531d59` | unchanged |
| teleport_pad | input(.scratch/latest) | `abe98955ceb08d0e935b6db7f6bd0bd8b0049e32c378728269ae602527106bfa` | unchanged |
| telescope | input(.scratch/latest) | `ad7ef0004c4ef35fc4edbf55e95717df28319ecc7e5e842d159a15efd8479212` | unchanged |
| watch_deck | input(.scratch/latest) | `6ce38017b23eb7400c9b121a796d2e4a4e61566d53fa7b338b80186e85f74cc8` | unchanged |

## 6. 确定性（m16 独立重跑）

| asset | member | 交付 out sha256 | m16 重跑 sha256 | 结果 |
|---|---|---|---|---|
| cryo_tank | m14 | `31eb606550f35b8b` | `31eb606550f35b8b` | MATCH |
| feeder_pillar | m13 | `5a4bb950004e0e7a` | `5a4bb950004e0e7a` | MATCH |
| gantry_service | m11 | `21cb973a198d6695` | `21cb973a198d6695` | MATCH |
| gate | m7 | `07f34601e8bb859b` | `07f34601e8bb859b` | MATCH |
| greenhouse | m10 | `0b845215fcb82d5b` | `0b845215fcb82d5b` | MATCH |
| habitat_dome | m10 | `40bdd9c143f2c839` | `40bdd9c143f2c839` | MATCH |
| high_bay | m6 | `9cb4b0ffa21b4145` | `9cb4b0ffa21b4145` | MATCH |
| hub_plaza | m9 | `a48300d428fb6860` | `a48300d428fb6860` | MATCH |
| lander | m15 | `908c4bc8fb43d674` | `908c4bc8fb43d674` | MATCH |
| launch_tower | m5 | `fb2aec79ecdd1bb0` | `fb2aec79ecdd1bb0` | MATCH |
| olm | m12 | `95e0823b425cad21` | `95e0823b425cad21` | MATCH |
| overhead_crane | m13 | `d8058937900a8ac4` | `d8058937900a8ac4` | MATCH |
| portable_generator | m14 | `4d578217d03d0af7` | `4d578217d03d0af7` | MATCH |
| reactor_tap | m12 | `b509ff512671cb64` | `b509ff512671cb64` | MATCH |
| roadster | m8 | `b7ee2b81af8a91b4` | `b7ee2b81af8a91b4` | MATCH |
| rover | m8 | `aea9d087e015aa30` | `aea9d087e015aa30` | MATCH |
| sol_districts | m4 | `b7cb5b9d333d018e` | `b7cb5b9d333d018e` | MATCH |
| sol_tower | m3 | `16e93037904c4969` | `16e93037904c4969` | MATCH |
| solar_array | m2 | `d99b32f1588a3eaa` | `d99b32f1588a3eaa` | MATCH |
| spaceport_gate | m7 | `d90d58061df22bf9` | `d90d58061df22bf9` | MATCH |
| tank_farm | m1 | `f1c9bd65166dc6c7` | `f1c9bd65166dc6c7` | MATCH |

重跑方式：`bash .ultramath/smy2cen3n/m16/scripts/rerun_determinism.sh`（对每个成员修复脚本以 `.scratch/latest/<name>.glb` 为输入，输出到 `.ultramath/smy2cen3n/m16/rerun/<member>/`，再比对 sha256；不写成员目录）。

## 7. 复跑命令（本报告全部数字可复现）

```bash
cd /workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo
# 一键：建 stage 镜像 → m2 审计(增量) → m14 budget --all → GLTFLoader → 质量闸 → contracts → 汇总表
python3 .ultramath/smy2cen3n/m16/scripts/accept.py stage
python3 .ultramath/smy2cen3n/m16/scripts/accept.py audit --only-changed
python3 .ultramath/smy2cen3n/m16/scripts/accept.py budget
python3 .ultramath/smy2cen3n/m16/scripts/accept.py three
python3 .ultramath/smy2cen3n/m16/scripts/accept.py gate
python3 .ultramath/smy2cen3n/m16/scripts/accept.py contracts
python3 .ultramath/smy2cen3n/m16/scripts/accept.py summary
bash .ultramath/smy2cen3n/m16/scripts/rerun_determinism.sh
python3 .ultramath/smy2cen3n/m16/scripts/final_report.py
```

- 输入基线审计（m2 原脚本，全 51 件，约 70 s）见 `audits/input/audit_<asset>.json`；复跑：
  `RSB_REPO=$PWD RSB_ASSET_DIR=$PWD/.scratch/latest RSB_DATA_DIR=$PWD/.ultramath/smy2cen3n/m16/audits/input PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- <assets...>`
- 质量闸单件：`python3 tools/qa/glb_quality_gate.py <out.glb> .scratch/latest/<name>.glb --no-node --json audits/gate/<name>.json`

## 8. 未验证项 / 限制（诚实声明）

- 本成员工具集无 `view_image`，未对成员预览 PNG 做人工目检；仅验收成员落盘的 before/after 预览存在性与我的数值指标。
- 未运行游戏本体/真实 three.js 场景渲染；仅用 Node three r169 GLTFLoader 解析校验 + GLTFLoader 世界 bbox 交叉核对。olm/lander 的运行时 remap/落地结论引用成员 REPORT 的定量推导（olm：alignLaunchFurniture；lander：props.js dawn7 rotation/dy），我未在浏览器中实机复跑场景。
- 质量闸的 `coplanar_visible_area` 以 m2 口径为准；m2 的 `copl_tol=max(0.8mm, size*0.0008)` 对 20m 级资产为 16mm，因此若干「2–4mm 错层」在 m2 口径下仍会被计为共面，个别成员采用 >16mm 或换 d 桶的分离（m9 hub_plaza、m5 launch_tower、m6 high_bay、m1 tank_farm 等已在各自 REPORT 量化）。
- `verify_asset_code_contracts.py` 的 C02 需要集成时更新 docs/g0a-refs 与脚本内 BASELINE sha（本轮只读未改 docs）；其余契约检查 PASS。
- 非本轮 WP 指派的 29 件既有残余（§3.2）未清零，属指派范围外，已如实列出。
- 所有成员均未修改 `.scratch/latest`、`.ultramath/smy28e0d8`、`public/assets`、`src`、`docs`、`tools`；本成员只写入 `.ultramath/smy2cen3n/m16/`。

