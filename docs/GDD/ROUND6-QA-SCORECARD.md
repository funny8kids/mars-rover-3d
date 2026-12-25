# QA-SCORECARD · 独立质量闸复验（WP-Q3 / m16）

> 工具：`tools/qa/glb_quality_gate.py <candidate.glb> <baseline.glb>`（纯 Python numpy/scipy 独立解码，不依赖修复成员的脚本）
> 口径：glTF 世界空间 0.1 mm 焊接；up = glTF Y = Blender Z；退化三角面须为 0；其余几何指标不劣化；
> 节点/层级/局部变换/材质名/bbox/原点 parity；m14 `art_budget_check.py` PASS；three r169 GLTFLoader (Node) 载入。
> 最近刷新：2026-12-25 01:27:31；候选 61 件；**PASS 57 / RETURN 4**。

复跑：`python3 .ultramath/smy28e0d8/m16/scripts/run_scorecard.py`；单件：`python3 tools/qa/glb_quality_gate.py <cand.glb> public/assets/<name>.glb`。

## 总表

| member | asset | status | tris b→a | bboxΔ m | deg | bnd | nm | dup | cop | float | budget | 3load | text | 证据 | failed checks |
|---|---|---|---:|---:|---|---|---|---|---|---|---|---|---|---|---|
| m10 | barrier_kit | **PASS** | 3468→3384 | 0.00040 | 0 | 0 | 0 | 0 | 125→0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP14R | (waived) |
| m10 | beacon_kit | **PASS** | 7804→8920 | 0.00000 | 64→0 | 0 | 120→0 | 0 | 29 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP7R |  |
| m10 | drum_crate | **PASS** | 11664→12248 | 0.00000 | 0 | 0 | 4→0 | 0 | 407→16 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP10R |  |
| m10 | site_kit | **PASS** | 20708→20700 | 0.00000 | 288→0 | 0 | 368→0 | 0 | 604→535 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP56R |  |
| m11 | crystal | **PASS** | 798→1766 | 0.00004 | 0 | 42→0 | 0 | 0 | 0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m11 | rim_rock | **PASS** | 9396→16128 | 0.00020 | 0 | 0 | 104→0 | 15→0 | 3160→0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m11 | rock_cluster | **PASS** | 100→2804 | 0.00005 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m12 | comm_dish | **PASS** | 208→12536 | 0.00056 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m12 | hazard_sign | **PASS** | 2548→2548 | 0.00000 | 0 | 0 | 36→0 | 16→0 | 250→80 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m12 | lamp | **PASS** | 9104→9904 | 0.00000 | 0 | 0 | 0 | 0 | 154→10 | 1→0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m12 | telemetry_board | **PASS** | 4148→4596 | 0.00000 | 0 | 0 | 0 | 0 | 145→72 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m12 | telescope | **PASS** | 11812→15580 | 0.06184 | 144→0 | 0 | 176→0 | 0 | 12 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R | (waived) |
| m13 | flag_mast | **PASS** | 4946→4602 | 0.00000 | 0 | 0 | 72→0 | 0 | 0 | 1→0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m13 | teleport_pad | **PASS** | 8660→11972 | 0.00000 | 0 | 32→0 | 202→0 | 0 | 90 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m13 | watch_deck | **PASS** | 39746→43606 | 0.00000 | 0 | 392→0 | 0 | 0 | 1439→132 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP9R |  |
| m14 | cargo_pod | **PASS** | 2440→2432 | 0.00000 | 0 | 8 | 7→0 | 0 | 54 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_ceiling | **PASS** | 1240→1688 | 0.00000 | 0 | 0 | 0 | 0 | 116→88 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_console | **PASS** | 2252→3168 | 0.00000 | 0 | 0 | 0 | 0 | 22→26 | 4→2 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_floor | **PASS** | 748→1068 | 0.00000 | 0 | 0 | 46→44 | 0 | 167→158 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_lounge | **PASS** | 1736→2280 | 0.34000 | 0 | 0 | 0 | 0 | 128→161 | 5→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m14 | hub_portal | **PASS** | 1856→2816 | 0.00000 | 0 | 0 | 0 | 0 | 303→163 | 2→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_shell_v1 | **PASS** | 18052→18592 | 0.00000 | 0 | 0 | 79→43 | 0 | 2296→2117 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_storage | **PASS** | 1832→2896 | 0.05500 | 0 | 0 | 0 | 0 | 52→83 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m14 | hub_wayfind | **PASS** | 876→1644 | 0.00000 | 0 | 0 | 8→4 | 0 | 94→34 | 2 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | hub_window | **PASS** | 1184→2432 | 0.00000 | 0 | 0 | 0 | 0 | 173→124 | 4→1 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m14 | winch_module | **PASS** | 2354→2354 | 0.00000 | 0 | 4 | 0 | 0 | 0→8 | 1→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m15 | arch | **PASS** | 49220→21248 | 0.00000 | 0 | 0 | 6→0 | 0 | 306→220 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m15 | gate | **PASS** | 252→10512 | 0.00000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP8R |  |
| m15 | spaceport_gate | **PASS** | 15660→21572 | 0.00000 | 0 | 0 | 132→0 | 88→0 | 174→138 | 17→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m3 | crew_rover | **RETURN** | 36106→43126 | 0.03497 | 0 | 0 | 4 | 0 | 480→528 | 2→0 | PASS | PASS | NO_IMAGE_CHANGE | SP7- | parity_bbox, parity_origin |
| m3 | roadster | **RETURN** | 10892→10684 | 0.33900 | 0 | 0 | 16→0 | 0 | 80 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6- | parity_bbox, parity_origin |
| m3 | rover | **RETURN** | 38468→24676 | 0.03000 | 32→0 | 68→0 | 975→772 | 504 | 446→245 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP19- | parity_node_transforms, parity_node_mesh_materials, parity_material_usage, parity_materials, parity_bbox, parity_origin |
| m3 | sol_kite | **PASS (近乎未改)** | 10496→10496 | 0.00000 | 0 | 0 | 104 | 48 | 105 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP5- |  |
| m3 | sol_rover | **PASS** | 51956→51852 | 0.00000 | 104→0 | 0 | 100→0 | 0 | 1837 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6- |  |
| m3 | sol_truck | **PASS** | 67700→66396 | 0.00000 | 664→0 | 0 | 2500→1280 | 0 | 4892 | 2→0 | PASS | PASS | NO_IMAGE_CHANGE | SP6- |  |
| m4 | astronaut | **PASS** | 11428→11752 | 0.00253 | 4→0 | 0 | 70→2 | 0 | 36→1 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R | (waived) |
| m4 | drone | **PASS** | 5276→25164 | 0.50500 | 0 | 0 | 96→0 | 0 | 32→0 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R | (waived) |
| m4 | optimus_bot | **PASS** | 10988→11396 | 0.02081 | 0 | 0 | 56→0 | 0 | 6→0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R | (waived) |
| m5 | high_bay | **PASS** | 5592→17808 | 29.88000 | 64→0 | 0 | 170→0 | 0 | 122→241 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m5 | lander | **PASS** | 19564→20292 | 0.03021 | 0 | 0 | 2 | 0 | 315→420 | 11→6 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m5 | launch_tower | **PASS** | 12984→15776 | 138.90007 | 0 | 0 | 2512→0 | 3256→0 | 488→146 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m5 | olm | **PASS** | 12704→21616 | 1.25000 | 256→0 | 0 | 1304→0 | 1600→0 | 336→124 | 36→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m5 | starship_stack | **PASS** | 41700→44580 | 0.00000 | 0 | 5530→4410 | 48 | 0 | 5352 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m6 | greenhouse | **PASS** | 25360→26612 | 0.00000 | 0 | 0 | 0 | 0 | 715→763 | 34→32 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m6 | hab_link | **PASS** | 7124→7172 | 0.00000 | 0 | 0 | 0 | 0 | 390→325 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m6 | habitat_dome | **PASS** | 35376→35376 | 0.00000 | 0 | 0 | 20 | 0 | 506→504 | 1 | PASS | PASS | NO_IMAGE_CHANGE | SP4R |  |
| m6 | hub_plaza | **PASS** | 8224→8184 | 0.12124 | 0 | 0 | 4 | 0 | 282→78 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m6 | production_tent | **PASS** | 7600→10956 | 28.83323 | 0 | 0 | 32→0 | 0 | 36→41 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4R | (waived) |
| m7 | sol_districts | **PASS** | 67460→68480 | 0.01750 | 0 | 812 | 7350→7290 | 8048→7968 | 21472→21420 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R | (waived) |
| m7 | sol_outposts | **PASS** | 66298→65846 | 0.00000 | 84→0 | 0 | 3922→3706 | 7128→7044 | 2655→2408 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP16R |  |
| m7 | sol_tower | **PASS** | 31052→36812 | 0.00000 | 0 | 0 | 0 | 0 | 1828→210 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP10R |  |
| m8 | cryo_tank | **PASS** | 37324→37436 | 0.00022 | 0 | 0 | 0 | 0 | 308→321 | 3→0 | PASS | PASS | NO_IMAGE_CHANGE | SP8R |  |
| m8 | lox_stand | **PASS** | 21064→21228 | 0.00023 | 0 | 0 | 0 | 0 | 126 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP8R |  |
| m8 | pipe_kit | **PASS (未改=基线)** | 12340→12340 | 0.00000 | 0 | 942 | 0 | 0 | 0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP6R |  |
| m8 | portable_generator | **PASS** | 26419→26356 | 0.00000 | 0 | 2943→2963 | 131→75 | 61→0 | 71 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP11R |  |
| m8 | tank_farm | **PASS** | 29432→22940 | 5.50000 | 0 | 0 | 998→0 | 660→0 | 24→0 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP8R | (waived) |
| m9 | feeder_pillar | **PASS** | 3584→3684 | 0.00000 | 0 | 0 | 8→0 | 0 | 60 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP4- |  |
| m9 | gantry_service | **RETURN** | 33712→34048 | 0.25500 | 0 | 0 | 108 | 92 | 2028→1998 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4- | parity_bbox, parity_origin |
| m9 | overhead_crane | **PASS** | 22780→22780 | 0.00000 | 0 | 0 | 1 | 0 | 2397→2153 | 0 | PASS | PASS | NO_IMAGE_CHANGE | SP10- |  |
| m9 | reactor_tap | **PASS** | 8524→9980 | 0.00019 | 0 | 0 | 0 | 0 | 400 | 3→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4- |  |
| m9 | solar_array | **PASS** | 288→8112 | 0.00000 | 0 | 0 | 0 | 0 | 0 | 4→0 | PASS | PASS | NO_IMAGE_CHANGE | SP4- |  |

## 退回明细（RETURN）

### crew_rover · `m3/out/crew_rover.glb` — RETURN

- **parity_bbox** (required): world bbox max delta 0.03497 m (tol 0.0010); dmin=[0.03497, 0.01996, 0.0] dmax=[0.0, 0.00048, 0.0]
- **parity_origin** (required): bbox center delta 0.01749 m (tol 0.0010); cand center=[0.037515, 1.741752, 0.0] base center=[0.055, 1.732011, 0.0]
- **parity_z_range** (warn): z_min/z_max delta=[0.01996, -0.00048]
- **geo_coplanar_contact_opp** (warn): OPPOSITE-face contact overlaps>=1cm2 cand=12 (area 0.001) base=0 (area 0.000)

### roadster · `m3/out/roadster.glb` — RETURN

- **parity_bbox** (required): world bbox max delta 0.33900 m (tol 0.0010); dmin=[0.0, 0.0, 0.0] dmax=[0.0, 0.339, 0.0]
- **parity_origin** (required): bbox center delta 0.16950 m (tol 0.0010); cand center=[0.0, 0.628, -0.01176] base center=[0.0, 0.7975, -0.01176]
- **parity_z_range** (warn): z_min/z_max delta=[0.0, -0.339]

### rover · `m3/out/rover.glb` — RETURN

- **parity_node_transforms** (required): max local matrix delta 3.00e-02; nodes over tol=6 [('rover/wheelpivot_3', 0.03), ('rover/wheelpivot_4', 0.03), ('rover/wheelpivot_0', 0.03), ('rover/wheelpivot_1', 0.03), ('rover/wheelpivot_2', 0.03)]
- **parity_node_mesh_materials** (required): nodes that lost a baseline material: 5 ['rover/taillight_-1:light_red', 'rover/taillight_1:light_red', 'rover/thring_0:light_red', 'rover/thring_1:light_red']; nodes with added material(s): 5 ['rover/taillight_1', 'rover/taillight_-1', 'rover/thring_0']
- **parity_material_usage** (required): materials referenced by >=1 primitive: cand=12 base=13 unused_cand=[] missing_cand=['light_red']
- **parity_materials** (required): material multiset identical=False (cand 12, base 13, missing ['light_red'], extra [])
- **parity_bbox** (required): world bbox max delta 0.03000 m (tol 0.0010); dmin=[0.0, 0.03, 0.0] dmax=[0.0, 0.015, 0.00295]
- **parity_origin** (required): bbox center delta 0.00750 m (tol 0.0010); cand center=[0.0, 1.5205, 0.056] base center=[0.0, 1.513, 0.054526]
- **parity_z_range** (warn): z_min/z_max delta=[0.03, -0.015]

### gantry_service · `m9/out/gantry_service.glb` — RETURN

- **parity_bbox** (required): world bbox max delta 0.25500 m (tol 0.0010); dmin=[0.0, 0.0, 0.255] dmax=[0.0, 0.0, 0.0]
- **parity_origin** (required): bbox center delta 0.12750 m (tol 0.0010); cand center=[0.0, 6.285, 0.0] base center=[0.0, 6.285, -0.1275]

## 未改动 / 近乎未改动的 PASS 候选（闸 PASS 仅代表不劣化，请成员补实际修复或无纰漏证据）

- `sol_kite`（m3）：tris/指标与基线相同或几乎相同，changed metrics=none
- `pipe_kit`（m8）：sha256 与基线逐字节相同，changed metrics=none

## 通过（PASS）

- `barrier_kit`（m10）（waived: parity_node_mesh_materials）
- `beacon_kit`（m10）
- `drum_crate`（m10）
- `site_kit`（m10）
- `crystal`（m11）
- `rim_rock`（m11）
- `rock_cluster`（m11）
- `comm_dish`（m12）
- `hazard_sign`（m12）
- `lamp`（m12）
- `telemetry_board`（m12）
- `telescope`（m12）（waived: parity_bbox, parity_origin）
- `flag_mast`（m13）
- `teleport_pad`（m13）
- `watch_deck`（m13）
- `cargo_pod`（m14）
- `hub_ceiling`（m14）
- `hub_console`（m14）
- `hub_floor`（m14）
- `hub_lounge`（m14）（waived: parity_bbox, parity_origin）
- `hub_portal`（m14）
- `hub_shell_v1`（m14）
- `hub_storage`（m14）（waived: parity_bbox, parity_origin）
- `hub_wayfind`（m14）
- `hub_window`（m14）
- `winch_module`（m14）
- `arch`（m15）
- `gate`（m15）
- `spaceport_gate`（m15）
- `sol_kite`（m3）
- `sol_rover`（m3）
- `sol_truck`（m3）
- `astronaut`（m4）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `drone`（m4）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `optimus_bot`（m4）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `high_bay`（m5）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `lander`（m5）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `launch_tower`（m5）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `olm`（m5）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `starship_stack`（m5）
- `greenhouse`（m6）
- `hab_link`（m6）
- `habitat_dome`（m6）
- `hub_plaza`（m6）（waived: parity_bbox, parity_origin）
- `production_tent`（m6）（waived: parity_node_transforms, parity_bbox, parity_origin）
- `sol_districts`（m7）（waived: parity_bbox, parity_origin）
- `sol_outposts`（m7）
- `sol_tower`（m7）
- `cryo_tank`（m8）
- `lox_stand`（m8）
- `pipe_kit`（m8）
- `portable_generator`（m8）
- `tank_farm`（m8）（waived: parity_bbox, parity_origin）
- `feeder_pillar`（m9）
- `overhead_crane`（m9）
- `reactor_tap`（m9）
- `solar_array`（m9）

## 证据齐套性缺口（不参与 GLB 合格判定，仅提示）

- `crew_rover`（m3）：REPORT 未提该资产
- `roadster`（m3）：REPORT 未提该资产
- `rover`（m3）：REPORT 未提该资产
- `sol_kite`（m3）：REPORT 未提该资产
- `sol_rover`（m3）：REPORT 未提该资产
- `sol_truck`（m3）：脚本未见 bpy/blender；REPORT 未提该资产
- `feeder_pillar`（m9）：REPORT 未提该资产
- `gantry_service`（m9）：REPORT 未提该资产
- `overhead_crane`（m9）：REPORT 未提该资产
- `reactor_tap`（m9）：REPORT 未提该资产
- `solar_array`（m9）：REPORT 未提该资产

## 口径与阈值（与 `tools/qa/glb_quality_gate.py --help` 一致）

- `glb_valid`：GLB 头/块/长度、bufferView/accessor 越界、索引越界、NaN、POSITION min/max 与实际一致、节点/材质/贴图引用合法。
- `budget_m14`：直接运行 `python3 docs/GDD-refs/m14/art_budget_check.py --repo . <candidate>`，rc=0 才 PASS。
- parity：节点路径多重集、局部矩阵（容差 1e-4）、节点→mesh→材质指派、材质名多重集、世界 bbox（容差 1e-3 m）、bbox 中心/原点（1e-3 m）、镜像节点数。
- 几何：退化三角面（面积≤1e-12 m²）必须 **0**；边界边（0.1 mm 焊接，1 面邻接）基线为 0 时必须 0，否则 ≤ 基线×1.02+16；非流形边/重合面/共面重叠对/悬空连通分量/翻转法线/零法线/缺法线/UV 均不得劣化；绕向一致率回退 ≤0.5 个百分点。
- 悬空（hovering）：焊接拓扑连通分量，与所有其他分量 3D bbox（按 gap_tol 膨胀）均不相交，但其 x/z 平面投影 bbox 与另一分量重叠 => 悬在别的部件正上方/正下方而不接触，计悬空；`unattached`（所有 3D 不相交分量，含地面分散件）仅作 WARN 对照。gap_tol=max(0.01, 0.0005×diag)。
- 共面重叠对：非邻接（共享顶点 < 2）的共面三角形，2D 交叠面积 > 1e-7 m² 计 1 对；**gate 判定只看同向（法线点积≥0.5）且≥1 cm² 的对数与面积**（真 z-fight 代理）；反向（背靠背）接触面重叠仅作 WARN（`geo_coplanar_contact_opp`，通常为隐蔽接触面）。
- `three_load`：`.scratch/node/bin/node .ultramath/smy28e0d8/m16/scripts/three_load_check.mjs <candidate>`，GLTFLoader 解析 + 三角形数/bbox 与独立解码交叉核对。
- `text_diff.py`：逐图对比 candidate/baseline 内嵌贴图；文字贴图（hazard_face_col / cryo_placard_col）要求墨迹 IoU≥0.80、宽高比≤2%变化、墨迹不触边、墨迹面积比 0.70–1.40、DejaVuSans-Bold cmap 缺字=0 且 .notdef 碰撞=0，否则 REVIEW。
- 未覆盖（需目检/其它工具）：通用自相交/穿模（非共面）、UV 接缝错位、贴图文字可读性（OCR 级）、法线平滑观感、倒角美观度。这些由 m2 目检与修复成员 before/after 预览补足。

