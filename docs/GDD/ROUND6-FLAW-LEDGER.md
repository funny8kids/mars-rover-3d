# FLAW-LEDGER — RED STARBASE 第六轮几何质量精修（共享台账）

> 约定：m1 追加「几何指标」节；m2 追加「视觉目检」节。各自只追加自己名下段落、不覆盖对方；修复成员读此台账并在 board 汇报关键发现。
> 数据来源：`public/assets/*.glb`（HEAD=9fac06d，工作树干净）。


## 视觉目检（WP-Q2 · m2 · 初版 00:58 UTC（v1），随迭代追加）

**产物**：162 张 Cycles 预览（51 件 × 3–4 视角，700×860，`PYTHONHASHSEED=0`，seed=0，确定性）在 `.ultramath/smy28e0d8/m2/previews/<asset>_{threeq,left,front,back,top,low34,helm}.png`；数值台账 `m2/data/audit_<asset>.json`、`m2/data/img_audit.json`、`m2/data/flaw_extract.txt`、`m2/data/object_hotspots.txt`。

**方法说明（重要）**：本成员会话的工具集不含 `view_image`（无法直接看图），因此"目检"采用**渲染图仪测 + 几何可见缺陷探测**双通道，预览图已全部落盘供修复成员/协调者直接目检：
1. `scripts/render_batch.py` / `render_fit.py`：逐件 Cycles 渲染并把相机投影 NDC 包围盒写入 `data/frame_*.json`（检出构图裁切；120/162 视角初版被裁切已用自动取景重渲）。
2. `scripts/img_audit.py`：对 162 张 PNG 做前景掩膜分析——前景占比、边界裁切、**前景孤岛数**（悬空件/分离件在剪影上的反映）、亮度/过曝（>0.97 占比）/对比/边缘锐度、剪影行宽变异与多段行。
3. `scripts/visual_audit.py`（Blender/bmesh 世界坐标、按 1e-5·size 焊接后）：世界 bbox/z 落地关系、连通分量与**表面距离**（BVH 最近距离 + 分量间 BVH 相交判定）、**共面重叠面**（同平面同向面积重叠 = z-fight 代理，平面偏差 ≤ max(0.8mm, 0.08%·size)）、重复面、跨对象**穿插**（BVHTree.overlap 三角对）、边界/非流形/绕向不一致/退化面/反转闭合壳、**90° 硬边数**(right edges，80–100° 法线夹角，直角落边=未倒角代理)、轴向对齐面积占比(axis frac=积木感代理)、材质与贴图清单。
4. 严重度：P0=明显悬空/断裂/缺件/大面积 z-fight/扎地；P1=接头悬浮数毫米~数厘米/共面重叠小面积/退化面/硬边积木感/旋转体未倒角；P2=细节与 polish。
5. **文本**：51 件 GLB 内嵌贴图全部为 PBR 贴图，无文字图集；`hazard_sign`/`telemetry_board`/`spaceport_gate` 的招牌字为运行时 canvas 文字（`src/world/props.js:869`），GLB 侧无裁切/豆腐块风险（运行时文字核验归 m12）；`arch` 的 `subtitle_*`/`wordmark_*` 是字母网格（见下）。
6. 局限：暗背景世界光下渲染；`crystal` 材质为 `rover_glass`，Cycles 透射使前景掩膜稀疏（仪测 fg 0.7% 属材质现象，非几何缺失）；`olm`/`tank_farm`/`reactor_tap` 在运行时被 `src/world/assets.js:alignLaunchFurniture()` 改节点位置/缩放（olm 还会删 `water_ring_*`），其静态 GLB 世界坐标审计仅作参考，需运行时变换后复核。

**复跑**：
```
# 审计（约 25 s 全库，4 进程）
PYTHONHASHSEED=0 RSB_REPO=$PWD RSB_DATA_DIR=$PWD/.ultramath/smy28e0d8/m2/data \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- <asset...>
# 预览
PYTHONHASHSEED=0 RSB_REPO=$PWD RSB_PREVIEW_OUT=$PWD/.ultramath/smy28e0d8/m2/previews \
  RSB_DATA_DIR=$PWD/.ultramath/smy28e0d8/m2/data RSB_THREADS=1 \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/render_batch.py -- <asset...>
# 图像仪测
python3 .ultramath/smy28e0d8/m2/scripts/img_audit.py
```

### 全库共性发现（跨资产）
- **材质全部 doubleSided**（Blender glTF 导出器默认）：`assets.js` 有 SHEET_MATERIALS 白名单在运行时关背面剔除，非 GLB 缺陷；但**同向共面重叠面在双面/单面下都会 z-fight**（本台账 coplanar 全部为同向 same-side）。
- **glTF 原始顶点按法线/UV 拆分**：协调者探查的 boundary 大数（astronaut 13,822 / greenhouse 37,208）按位置焊接后大多为 0；本台账 boundary/non-manifold 均为**按 1e-5·size 焊接后**的真拓扑数。真正开口壳见各件（starship_stack 5642、portable_generator 2967、pipe_kit 942、sol_districts 698、watch_deck 392、sol_outposts 0+nm184 等）。
- 原点悬空/居中（非 z=0 落地）需按放置代码判断：`high_bay` z∈[-30,32]、`launch_tower` [-75.25,75.25]、`olm` [-21.5,21.5]、`production_tent` [-28.84,28.84]、`tank_farm` [-35,45]、`overhead_crane` [-3.91,1.22]、`drone` [-0.89,0.89]、`pipe_kit` [-1.00,0.95]、`rock_cluster` [-0.84,3.64]、`flag_cloth` [-1.38,0.025]（flag_cloth 原点在旗头，设计如此，NO_RECENTRE）；其中 high_bay/launch_tower/production_tent/solar_array/rock_cluster 在 `src/` 中无引用（srcrefs=0），落地约定需所有者确认。
- `srcrefs=0`（src 未引用，可能仅文档/预留）：high_bay、launch_tower、production_tent、rock_cluster、solar_array。

### 逐件结论（按严重度）

**P0 悬空/缺件/断裂**
- **solar_array**（P0 缺件+悬空；288 tris/15 obj）：12 个 12-tri 板件（`grid`×8 `dark_panel`、`panel`×2 `solar_blue`、`edge_light`×2）悬空在 y=±2.7/±4.9、z 1.5–3.6，距 `pylon` 表面 **>0.118 m**，无支架/横臂——太阳能阵列实际是"杆+漂浮板条"；`threeq/left/front` 剪影可见孤立碎片。预览 `solar_array_threeq.png`。修法：加桁架/横梁/转轴与压条，把板件接到 pylon/node。
- **comm_dish**（P0 悬空；208 tris/5 obj）：`feed_tip`（80 tris, light_amber, bbox[-0.22..0.22, 1.98..2.42, 5.28..5.72]）与 `feed`/`dish` 表面距离 **>0.083 m**，无支撑杆；`dish` 2.9 m 半径仅 52 tris（16 边以下低模）。预览 `comm_dish_threeq.png`。修法：馈源三撑杆接到 dish，馈源与 dish 加法兰/抱箍。
- **crystal**（P0 悬空+开底；798 tris/1 obj 7 簇）：7 晶体中 6 块 `minz` 0.0665–0.0832（**悬空 6.7–8.3 cm**），分量表面间隙 15–25 mm；`crystal.001` 有 42 条边界边（开底，未见底托/岩座）；材质 `rover_glass` 渲为玻璃（预览稀疏）。预览 `crystal_threeq/left/front.png`。修法：整体下压到 z=0 或加岩座/底托，闭合底面，检查玻璃材质是否应改晶体材质。
- **gate**（P0 悬空；252 tris/7 obj）：3 块 12-tri 横条在 z 6.76–7.38、x ±2.175（门楣/顶饰），距最近分量 **>0.106 m**；另有 28-tri 桩脚间隙 3.5 mm。预览 `gate_threeq/top/low34.png`。修法：把顶饰/门楣与立柱（post_l/post_r）连接或下移贴合。
- **spaceport_gate**（P0 悬空 ×19；15660 tris/191 obj）：x=-9.745 处 y=1.13..1.47 的 44-tri 小件（z=1.26/2.21/3.16/4.11/5.06/6.01/6.96/7.91，共 8 件）距塔柱 **0.080–0.181 m**（爬梯踏棍/灯条悬浮）；x=9.6 的 332-tri 竖条 z 13.08–16.48 距主体 0.06 m。预览 `spaceport_gate_threeq.png`。修法：踏棍/灯条贴回立柱并加抱箍；顶部竖条加连接件。
- **high_bay**（P0 悬空；5400 tris/26 obj）：z=14.6±0.4、x=±20、y=32 两个 220-tri 盒（距 0.210 m）；188-tri 条带 z 15.15、x±7、y 0..18 距 **>0.744 m**（屋盖灯具/吊车梁部件悬空）。另 z∈[-30,32] 原点居中。预览 `high_bay_threeq.png`。修法：悬挂件加吊杆/支架或贴屋面；确认放置 y 偏移。
- **launch_tower**（P0 大面积 z-fight；12984 tris/122 obj）：**重复面 1672 组**、共面重叠 3576 对 / **6733 m²**（如 `arm_beam_0`×`arm_finger_0` 单对 0.232 m² 同向共面，乘数百对）；z∈[-75.25,75.25] 居中。预览 `launch_tower_threeq/left.png`。修法：去掉/错开重叠梁盒，臂梁与夹指改真接头（销轴/耳板）。
- **sol_districts**（P0 z-fight + P1 积木/扎地；67266 tris/79 obj）：共面重叠 **41,564 对 / 14,822 m²**、重复面 4836 组（`arcade_alloy~atrium_alloy~hab_alloy` 同一位置三材质同面 0.0225 m² 重复）；`z min=-0.585`（基础扎地 0.585 m）；右角边 47,978 / 轴对齐面积 0.88（强积木感）；焊接后 bnd 698（`atrium_glass:256`,`ice_lagoon:216`）、nm 120（`arcade_bare:24`…）。预览 `sol_districts_threeq/low34.png`。修法：见 m7；先修窗口/门洞处重叠面（arcade/atrium/hab 三材质共面）、基础抬到 z=0、玻璃开口加框。
- **sol_outposts**（P0 z-fight+扎地；66082 tris/16 obj）：共面 18,048 对 / **9826 m²**、重复面 2432、nm 184（`E_rotor:96`,`N_dish:32`）、`z min=-2.14`（扎地 2.14 m！）、右角边 24,490 / axis 0.844。预览 `sol_outposts_threeq/low34.png`。
- **sol_tower**（P0/P1；31052 tris/29 obj）：共面 5914 对 / 576 m²（`catch_*_bare` 同向共面 0.10 m² ×多处，z≈81.55）、**1 个反转闭合壳**（法线朝内）、右角边 23,572；1289 处间隙（最大 0.068 m @z13.45）。预览 `sol_tower_threeq/left.png`。
- **olm**（P0 z-fight，需按运行时变换复核；12448 tris/56 obj）：共面 3148 对 / 3347 m²、重复面 784；`water_ring_*` 同心共面实心盘（`assets.js` 注释已确认"concentric coplanar solid discs"并在运行时删除）；18 个悬空分量（静态坐标，`alignLaunchFurniture` 会重排 clamp/pad/nozzle）；z∈[-21.5,21.5] 居中。预览 `olm_threeq/low34.png`。
- **lander**（P0/P1 悬空；19564 tris/1 obj）：23 个悬空分量：108-tri 件 z≈1.61（间隙 0.083–>0.10）、92-tri 件 z≈1.887（x/y ±1.1..2.4，间隙 0.086）、100-tri z≈3.668（0.05）、20-tri z≈6.14（0.069）；共面 422/1.25 m²；nm 2。预览 `lander_threeq/low34.png`。修法：着陆腿/姿态喷口/天线等加支架贴合。
- **hab_link**（P0/P1 z-fight；7124 tris/68 obj）：`apron~footing` 在 **z=0 平面同向共面 5.466 m² ×2 + 0.234 m² ×2**（地垫与基础重合，大面积 z-fight）；`rib×strap` 384 对穿插；57 处间隙~0.01；右角边 1208。预览 `hab_link_threeq/low34.png`。修法：apron 抬 2–3 mm 或让基础开孔。
- **production_tent**（P0/P1 z-fight；7600 tris/40 obj）：`ground~end_1/end_-1` 各 **3.89/3.74 m²**、`ground~wall_1` 2.72 m² 同向共面（端墙/墙脚面与地面片共面）；1692-tri 分量 z=-0.15 距 0.35 m（疑似脱离的墙/帘）；85 对 cable×panel/wall 穿插；z∈[-28.84,28.84] 居中。预览 `production_tent_threeq/low34/top.png`。
- **watch_deck**（P0/P1；39746 tris/299 obj）：19 个悬空 108-tri 件（z 1.69–2.17、x ±1.9..4.4、y -3.8..-6.7，间隙 **3.6–5.4 cm**，成排座椅/踏板）＋更多 44-tri 件间隙 0.055–0.09（z 1.48..4.325）；共面 **566 对 / 297.5 m²**（`plate~bollard_collar` 0.018 m² ×多）；bnd 392（`tiers:90`,`footrail_2.5:62`）；右角边 966。预览 `watch_deck_threeq/low34/top.png`。
- **rim_rock**（P0/P1 退化+共面+穿插；9124 tris/6 obj）：**退化面 91**（`cobble:48`,`mega:20`…）；共面 3020 对 / 108.6 m²（`mega~ledge` 0.287 m² 等，多在 z=-0.18 底面平面，扎地 0.18 m）；`mega/ledge/shard/block` 互穿 15 对（`ledge×shard` 651 tri 对）——岩块直接穿模拼接；右角边 794。预览 `rim_rock_threeq/front/left.png`。
- **rock_cluster**（P1/P0 积木+扎地+穿模；仅 100 tris/5 obj）：5 块**二十面体（各 20 tris）**平直着色（92/100 平直）、无层理/断口；整体 z∈[-0.84,3.64]（每块原点在中心→**埋地 0.19–0.84 m**）；`rock_2×rock_3` 互穿 23 tri 对；5 块散布 12×10 m。预览 `rock_cluster_threeq/front/left.png`。修法（m11）：改不规则岩体网格+加大地岩座/碎块，落地 z=0，避免互穿，预算内。

**P1 接头/悬空小件/共面小面积/退化/积木感**
- **drone**（P1；5084 tris/34 obj）：z∈[-0.887,0.887] 居中；4 个悬空分量（172-tri ×2 在 z 0.335、164-tri 在 z 0.2，距 **>0.028 m** — 旋翼护圈/机臂脱开）；共面 32、19 对穿插、右角边 172（`rotor_0/1:40`）。预览 `drone_threeq/left/top.png`。
- **arch**（P1；49180 tris/296 obj）：**退化面 32**（`subtitle_-1:16`,`subtitle_1:16` 字母网格退化！）；3 块悬空翼饰（108-tri @z3.1 x±2.43..3.77 距>0.094；140-tri @z5.05 距 0.059；92-tri @z4.34 距>0.094）；共面 316（小面积 4.4 m²，`conduit~rib` 0.0007）；轴对齐 0.878、右角边 4684（拱肋块状拼装感）；405 处分量间隙 1–7 cm；穿插 547 对（`signback×subtitle 1970` 等）。预览 `arch_threeq/top/low34.png`。
- **greenhouse**（P1；25360 tris/10 obj）：46 个悬空分量：44-tri 条 z3.615（x -4.14..3.26，距 0.119 m）；**20+ 根 28-tri 横杆 z=1.064（x -4.04..3.16，距 0.062 m）**——栽培槽/搁条整排悬空 6 cm；812 处间隙；共面 352/6.52 m²（`greenhouse_body` 自共面 0.057 m²）；`greenhouse_body×greenhouse_glass` 穿插 4310 对；右角边 11,100；轴对齐 0.64。预览 `greenhouse_threeq/top/low34.png`。
- **crew_rover**（P1；36106 tris/311 obj）：17 个悬空 44-tri 小件（z 0.84/1.37/1.44 等，间隙 4.4–>5 cm）；32 个被包裹分量；287 处 1–2.5 cm 间隙（28-tri ×4 @0.0254）；共面 584（`port_*_bolt3~port_flange` 0.00016 ×多）；4 条非流形边（`rib_x-0.42/1.16:1`）；右角边 4730。预览 `crew_rover_threeq/left/back/low34.png`。
- **cryo_tank**（P1；37324 tris/1 obj）：16 个悬空小件（44-tri z7.567 距 0.039；36-tri z9.46 距 0.035 ×2 等）；451 处间隙（12–20 tri 小件 0.075–0.094）；共面 109/0.074 m²（`cryo_body` 自共面）；右角边 5972（阀门/法兰圈未倒角）。预览 `cryo_tank_threeq/left/front.png`。
- **reactor_tap**（P1，运行时变基；8524 tris/102 obj）：12 个悬空（288-tri 环 z5.80 距>0.079；3×188-tri 盒 z1.635 距 0.055；108-tri z0.395 距 0.027）；穿插 318 对；共面 268（`brace*` 自共面 0.00093 ×多）；`alignLaunchFurniture` 会把 leg_* 沿 y 拉伸、deck/flange 换材质 — 静态结果需运行时复核。预览 `reactor_tap_threeq/left/front.png`。
- **gantry_service**（P1；33620 tris/1 obj）：7 个悬空 160-tri 件 z=5.715（距 0.102–0.162）；共面 1880；**nm 40**；右角边 17,146；轴对齐 0.83（格构但全是直角盒）；858 处间隙。预览 `gantry_service_threeq/left.png`。
- **starship_stack**（P1；41544 tris/63 obj）：共面 3102/766.5 m²（`booster_aft_steel~booster_weld` 0.025 m² ×百对）；bnd 5642（`booster_weld:1232`,`booster_alloy:594` — 部分为裙段开壳，需甄别真孔）；nm 60（`ship_weld:60`）；穿插 173（`booster_bare×booster_wire` 4094 对）；右角边 15,222；802 处间隙（0.042–0.05）。预览 `starship_stack_threeq/left/front.png`。
- **sol_truck**（P1；66396 tris/6 obj）：**nm 1280**（`T8_tread_0/1:288`、`T8_tread_2/3`… 胎纹重复壳非流形）；共面 1925/0.87 m²（`field_case` 自共面）；2 个悬空 44-tri z1.221 距 0.014；右角边 16,174；761 处间隙；轴对齐 0.65。预览 `sol_truck_threeq/left/low34.png`。
- **sol_kite**（P1；10448 tris/17 obj）：**nm 64**（`kite_bare:64`）；z min 0.0075（整体离地 7.5 mm）；右角边 5408（`kite_tread:944`,`kite_light_optic:880`）；共面 21/0.067；138 处 0.004 间隙。预览 `sol_kite_threeq/left/back/low34.png`。
- **sol_rover**（P1；51852 tris/8 obj）：共面 1059/0.04 m²（小面片，`sol_chassis` 自共面 ×多处 @y=1.47 等）；439 处 3.7–3.9 mm 间隙（44-tri 螺栓头在 z 1.64–1.81 成列悬浮 4 mm）；`sensor_pan×sol_chassis` 254 对穿插；右角边 11,492；轴对齐 0.747。预览 `sol_rover_threeq/left/back/low34.png`。
- **rover**（P1；38227 tris/295 obj）：重复面 504 组；共面 841/0.56 m²（`bayrim×bayin` 0.0696 m² ×4 同面！）；`sitelugs×wheel` 各 ~850 对穿插（轮毂凸块插进轮子）；bnd 43（`thruster_0/1:12`）；2 个悬空 20-tri z1.624 距 0.014；右角边 4582；504 处间隙；轴对齐 0.571。预览 `rover_threeq/left/back/low34.png`。
- **hub_plaza**（P1；8224 tris/50 obj）：共面 376/36.5 m²（`drain~drain_bar` 0.0325 m² ×多、z=0.075/0.081）；`hazard_ring×paving` 258、`landing_disc×paving` 106 对穿插；34 处间隙（1292-tri 件 0.025）；轴对齐 0.941（几乎全是平面块）、右角边 144。预览 `hub_plaza_threeq/top/low34.png`。
- **habitat_dome**（P1；35376 tris/2 obj）：`habitat_glazing×habitat_shell` 共面 0.00123 m² ×459 对（窗玻璃与壳开口同面 z-fight）；3 个悬空 12/28-tri 件（距 0.028–0.033）；611 处 0.0776 间隙（68-tri ×多）；nm 20（`habitat_shell:20`）；右角边 6288。预览 `habitat_dome_threeq/low34.png`。
- **overhead_crane**（P1；22780 tris/7 obj）：4 个悬空 12-tri 端板 z=0.5、x±5.22..6.2、y±0.51..0.59（距 0.025）；共面 930/2.90 m²（`crane_steel` 自共面 0.0104 ×多 @y0.88）；560 处间隙；右角边 9683；轴对齐 0.901；z∈[-3.91,1.22] 居中。预览 `overhead_crane_threeq/front.png`。
- **lamp**（P1；9104 tris/1 obj）：2 个悬空（212-tri 灯头件 z4.03 距 0.050；28-tri z4.516 距 0.027）；149 处间隙（0.009–0.01）；共面 120/0.046（`lamp_shell` 自共面 0.00087 ×多）；右角边 1648。预览 `lamp_threeq/left/front.png`。
- **barrier_kit**（P1；3468 tris/46 obj）：z min -0.14（护角/路缘埋地 0.14）；12 个悬空：236-tri 横栏（y±1.14, z0.565–0.675，距 4.9 mm）+ 4×52-tri 立柱端件（距 7 mm）；`kerb~chamfer` 共面 69/0.017；91 对穿插（`rail_low×sleeve` 164 等）；39 处间隙；轴对齐 0.607、右角边 256。预览 `barrier_kit_threeq/top/low34.png`。
- **site_kit**（P1；20164 tris/16 obj）：共面 586/1.51 m²（`cradle.001~mast_tall.001` 0.060 m²、`cradle.001` 自共面 0.041×多 @z≈-0.001）；79 处间隙（308-tri @z5.78 距 0.012；276-tri ×4 @z5.83 距 0.0095）；穿插 `cover×cradle` 1342、`mast_ladder×mast` 1056、`cone_body×flood` 686；z min -0.023；右角边 72。预览 `site_kit_threeq/top/low34.png`。
- **teleport_pad**（P1；8469 tris/60 obj）：16 个悬空 36-tri 件（r≈1.8 环上 z=0.37，距 0.022–0.024 — 整圈灯/齿悬浮 2.2 cm）；12 个被包裹；120 处间隙；bnd 17（`deck:9`,`bowl:8`）；右角边 912。预览 `teleport_pad_threeq/top/low34.png`。
- **astronaut**（P1；11316 tris/100 obj）：12 个悬空细节件 4–8 mm（164-tri 16mm 小方盒 ×2 @y=-0.226 z1.293–1.311；88-tri 腰带片 z1.088 x±0.214；44-tri 肩片 ×2 z1.416；44-tri 背包/胸片等）；95 处 1–12 mm 间隙；nm 2（`boot_collar_-1/1:1`）；退化面 3（`mitten_1:2`,`sole_-1:1`）；穿插 163 对（`helmet_shell×visor_gold` 320、`knee×shin` 160、`elbow×elbow_race` 136 — 关节直接硬插无过渡套环）；右角边 1248；轴对齐 0.267。预览 `astronaut_threeq/front/back/helm.png`。
- **hazard_sign**（P1/P2；2548 tris/39 obj）：1 个悬空 44-tri 顶栏 z2.138 x±1.12（距 >0.03）；z min -0.24（腿埋地 0.24）；重复面 16 组；共面 166/0.024（`rail~stile` 0.00032 ×多）；穿插 80（`leg×splice` 74、`cap×leg` 64）；轴对齐 0.801；右角边 96。预览 `hazard_sign_threeq/left/front.png`。
- **beacon_kit**（P1/P2；7644 tris/8 obj）：1 个悬空 476-tri 件 z0.399 距 0.011；28 处间隙（最大 0.0175）；共面 13/0.001；穿插 9（`mount×sink` 445 等）；右角边 0。预览 `beacon_kit_threeq/top/low34.png`。
- **drum_crate**（P1/P2；11664 tris/18 obj）：nm 4（`pallet:4`）；51 处间隙（最大 0.0118）；共面 126/?（`strap_hi/lo` 占右角边 384+384）；右角边 1388；穿插 22。预览 `drum_crate_threeq/top/low34.png`。
- **feeder_pillar**（P2；3568 tris/57 obj）：2 个悬空小件（44-tri z0.197 距 0.004；28-tri z0.613 距 0.004）；共面 22/小；穿插 72；轴对齐 0.68；右角边 88。预览 `feeder_pillar_threeq/left/front.png`。
- **lox_stand**（P1/P2；21064 tris/144 obj）：3 个悬空（160-tri ×2 z0.275 距 0.0246；108-tri z1.125 距 0.085）；75 处间隙；穿插 511（`bund×bund_lip` 588、`clamp×transfer` 162、`downcomer×mana_wheel` 148）；共面 62/0.024（`bund~trestle_foot` 0.0078 @z=0 ×多）。预览 `lox_stand_threeq/top.png`。
- **tank_farm**（P1 需运行时复核；29432 tris/130 obj）：共面 668/209.9 m²（`buffer_0_body~buffer_1_body` 0.211 m² ×多）、重复面 660；20 个被包裹件；z∈[-35,45] 居中；`alignLaunchFurniture` 旋转 ground/buffer/header/pipe 节点 → 静态结果仅参考。预览 `tank_farm_threeq/top/low34.png`。
- **pipe_kit**（P2；12340 tris/8 obj）：bnd 942（管道开口端，CC0 模块化管件，属设计）；160 处 0.5–3.6 mm 间隙；z∈[-1.00,0.95]；右角边 2979；轴对齐 0.156。预览 `pipe_kit_threeq/top/low34.png`。
- **portable_generator**（P1/P2；26358 tris/4 obj）：bnd 2967（`portable_generator:2939`）、**nm 75**、退化面 2、重复面 61（CC0 扫描件去面残留）；194 处间隙（0.002–0.003）；右角边 5497。预览 `portable_generator_threeq/front.png`。
- **telescope**（P2；11556 tris/13 obj）：1 个悬空 284-tri 件 z3.20 距 0.039；5 个被包裹；31 处间隙；右角边 0（旋转体平滑）。预览 `telescope_threeq/front/left.png`。
- **flag_mast**（P2；4850 tris/52 obj）：1 个悬空 284-tri 件 z0.631 距 0.0196（系缆角/环）；z min -0.08（埋地 8 cm）；51 处间隙；穿插 78；右角边 542。预览 `flag_mast_threeq/left/front.png`。
- **flag_cloth**（P2 认证基本无纰漏；13080 tris/1 obj）：z∈[-1.376,0.025]（原点在旗头，设计如此）；nm 6（布料单层边界？）；0 悬空；右角边 1510（褶皱折角）；轴对齐 0.23。预览 `flag_cloth_threeq/left/front.png`。
- **optimus_bot**（P2；10876 tris/61 obj）：1 个悬空 28-tri 件 z1.354（x -0.14..-0.06, y -0.21..-0.16，距 >0.020 — 头部侧件）；57 处 1–2 mm 间隙；共面 6/0.009；穿插 65（pauldron×shoulder 242 等）；右角边 670；轴对齐 0.143。预览 `optimus_bot_threeq/front/back/helm.png`。
- **roadster**（P1；10860 tris/72 obj）：1 个悬空 44-tri 件 z0.215 x±0.71 y-2.45..-2.15（前唇，距 0.041）；共面 83/0.156（`glass~cabin` 0.0596 m² ×2 同面 — 挡风玻璃与座舱共面 z-fight）；穿插 94；右角边 400。预览 `roadster_threeq/left/low34.png`。
- **barrier/hub/etc** done above.

### 视觉目检 · v2 更正与细化（m2，01:15 UTC）

**重要更正：sol_districts / sol_outposts 是"运行时按名字拆件再摆放"的模块套件，跨模块重叠为设计**（`src/world/districts.js: districtBuilding()` 按 `cargo/ice/farm/hab/arcade/atrium/skywalk` 克隆；`src/world/outposts.js` 按 `station_N/E/S/W` 克隆）。因此：
- **sol_districts**：剔除跨模块对后，**模块内**同向共面 **3416 对 / 62.05 m²**（模板墙板 `*_alloy ~ *_lagoon/_vermilion` 每处 0.0038 m²，arcade/atrium/hab 共用模板各一份；`*_wire` 自共面 0.0030）；模块内穿插 267 对（`farm_glass×farm_stone` 6045、`farm_ceramic×farm_jade` 3031、`ice_alloy×ice_ceramic` 2620、`hab_vermilion×hab_wire` 2617、`cargo_alloy×cargo_wire` 2029 等 — 玻璃/饰件嵌入墙体，需分清真接头与穿模）；模块 bbox：6 个建筑 **z min 全为 -0.585**（统一基础埋深）、z max 11.9–20.0（hab 最高 20.03）；skywalk z∈[-0.235,2.984]。→ `-0.585` 判断为**统一基础埋深设计**（不是单件扎地 bug），m7 可确认是否需要；bnd 698（`atrium_glass:256`,`ice_lagoon:216`）、nm 120（`arcade_bare:24`,`atrium_bare:24` 等）仍是真缺陷；轴对齐 0.88、右角边 47,978 积木感成立。重复面 4836 组多为 arcade/atrium/hab 共用模板的跨模块重合（不可见）。
- **sol_outposts**：剔除跨模块对后，**模块内**同向共面 **1520 对 / 246.8 m²**（**`W_hangar` 自共面 2.06 / 1.92 / 0.998 / 0.988 m²** @[-2.228,0.808,0.436]、另有 0.16 m² @[2.228,-2.145,0.436] — 机库屋面/墙板自身共面，真 z-fight）；模块内穿插 14 对（`N_dish×N_turn` 1577、`N_control×N_dish` 625、`S_headframe×S_wheel_left/right` 各 392、`W_aircraft×W_hangar` 374、`E_control×E_rotor` 267、`E_control×E_helix_left` 160）；4 个站 **z min 全为 -2.14**（统一基础埋深）；nm 184（`E_rotor:96`,`N_dish:32`）；轴对齐 0.844、右角边 24,490 积木感成立。
- **运行时改写节点**的资产（静态 GLB 审计仅参考，需运行时变换后复核）：`olm`、`tank_farm`、`reactor_tap`（`src/world/assets.js:alignLaunchFurniture`）；`sol_districts`、`sol_outposts`（按模块拆件）；`starship_stack`（`booster`/`ship`/`hot_ring` 分开用）、`sol_tower`（`catch_plus`/`catch_minus`/`quick_release` 铰接）、`site_kit`/`pipe_kit`/`barrier_kit`（按节点名克隆的套件）。
# RED STARBASE · 第六轮 51 件运行时 GLB 缺陷台账（FLAW-LEDGER）

> 共享台账。**m1「几何指标」**（WP-Q1，自动化 Blender/bmesh 度量，只读审计，不改 GLB）与 **m2「视觉目检」**（WP-Q2，Cycles 渲染逐图目检）各自追加自己的段落，互不覆盖。
> 数据源：`public/assets/*.glb`（51 件，HEAD=9fac06d 工作树）；本节目录：`.ultramath/smy28e0d8/m1/`。

---

## 几何指标（m1 · WP-Q1）

### 0. 口径与阈值（修复成员必读）

- 工具：`tools/qa/glb_geo_audit.py` v1.0（Blender 5.2.6 LTS headless + bmesh，确定性排序）。全量 JSON：`.ultramath/smy28e0d8/m1/geo_audit.json`；逐件明细：`.ultramath/smy28e0d8/m1/GEO-AUDIT.md`。
- **必须焊缝后再谈边界边**：glTF 在法线/UV 缝处拆分顶点，preweld boundary 虚高（astronaut 13,822 → 焊缝后 **0**；sol_rover 83,352 → **0**；greenhouse 37,208 → **0**；sol_districts 126,472 → **812**）。所有严重度判定基于 `bmesh.remove_doubles(1e-4m)` 后的 welded 拓扑；JSON 同时保留 preweld 数字。
- **坐标系**：坐标为 Blender 世界坐标（Z-up，米）：`(x, y, z_blender)` = glTF `(x, y_gltf=z_blender, z_gltf=-y_blender)`；竖直轴 = z_blender = glTF Y。
- **悬空岛（detached island）**：同逻辑组内所有连通壳（component）按“表面距离 ≤ 2cm 或嵌入闭合壳内部”连边，连通分量称岛；三角数最大岛为主结构；其余岛若不落地（z_min>0.05m，或资产 origin_centered）判悬空岛。表面距离用 0.5m 均匀网格 + 点到三角形精确距离（顶点 KD 会把“顶点贴在大面内部”误判成悬空）。P0=间隙>5cm，P1=2–5cm；落地岛（z_min≤0.05m）视为独立岩石/套件兄弟件（INFO `separate_grounded_siblings`）。
- **逻辑组**：多根同层独立运行体不互比：`sol_districts` 按 7 个 root（arcade/atrium/cargo/farm/hab/ice/skywalk，`src/world/districts.js` 按名克隆）、`sol_outposts` 按 4 站（station_E/N/S/W，`src/world/outposts.js`）、`pipe_kit` 按 8 个模块（`src/world/props.js` pipeModule 按名取件）。
- **共面重叠（z-fight 代理）**：BVH 自重叠候选 → 法线近平行 |n·n|≥0.9995、平面距≤0.2mm、二维三角形裁剪重叠面积≥1e-5m²；同对象排除共享顶点，跨对象不排除；面积≥0.01m² 记 P0，否则 P1。注：同对象**完全相同顶点集的重复三角面**因共享顶点被此规则排除，另有独立指标 `duplicate_faces`（本库 51 件均为 0；m2 报告的“重复面”是跨对象/不同细分同面，归入跨对象共面或穿插口径）。
- **硬边无倒角代理**：2 面共享边二面角 75°–105° 记 boxy（90° 积木硬边），15°–75° 记 bevel band（真实倒角/过渡带）。boxy 占比>15% 且 boxy 边≥40 记 P1 `boxy_hard_edges`；>8% 记 P2。
- **法线**：2 面共享边绕行一致率 <0.98 或闭合分量符号体积<0 判 `inverted_normals`（P0）。
- **扎地/悬空**：bbox z_min<-0.05m = sunk；>0.05m = floating；|z_min+z_max|≤max(0.02,5%高) 且 z_min<-0.02 = origin_centered（飞行/居中资产不计扎地）。`flag_cloth` 原点在旗首记 origin_anchored；`tank_farm`/`olm` raw 坐标被 `src/world/assets.js alignLaunchFurniture()` 加载时重映射，记 runtime_transformed。
- **轴向装配检测**：ground/base/floor/pad 类板件薄轴必须在 z（水平），roof/ceiling/awning 类薄轴必须在 z；薄轴落在 x/y 且比值超阈值（ground/base 0.45，roof 0.25）记 `axis_misassembly`（排除 lip/rail/trim/beam 等线材名）。`tank_farm`/`olm` 属运行时轴交换（INFO `axis_zup_runtime_swapped`），`reactor_tap` 属运行时改腿（INFO `runtime_patch_caveat`）。
- **instancing**：glTF unique tris（m14 闸口径）与 node-instanced tris 分列。
- **退化面**：焊接后面积<1e-9m²；非流形 >2 面共享边；wire=0 面边。preweld 退化面（面积<1e-9 但顶点间距<1e-4m 可被焊缝折叠）单列在 JSON `raw.degenerate_faces_preweld`；m2 用更紧焊缝（1e-5·size）发现 rim_rock 91 / arch 32 等细缝退化面，属同一类“应清理但焊缝可折叠”的几何，修复时一并删除。
- 严重度：P0=明显穿模/悬空/断裂/缺件/z-fight；P1=接头无过渡/硬插积木感/退化/非流形/可疑扎地/开壳；P2=打磨项。score=1000·P0+100·P1+10·P2。

### 1. 全库评分排名（51 件，按 score 降序；汇总 P0=56 P1=49 P2=18，含 P0 资产 41 件，含 P1 28 件）

| # | asset | P0/P1/P2 | score | tris | objs | bnd(welded) | nonman | deg | 悬空岛 | 共面对/m² | boxy% | 绕行率 | z 范围 | ground | 缺陷码(P0/P1) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | launch_tower | 3/0/0 | 3000 | 12984 | 127 | 0 (0.0%) | 0 | 0 | 54 | 214/1.12899 | 0.0% | 1.000 | [-75.25,75.25] | origin_centered | axis_misassembly,coplanar_overlap,detached_component |
| 2 | sol_districts | 2/3/1 | 2310 | 67380 | 86 | 812 (0.8%) | 120 | 0 | 107 | 40/0.07218 | 48.2% | 1.000 | [-0.58,20.03] | sunk | boxy_hard_edges,coplanar_overlap,detached_component,nonmanifold_edges,sunk_below_ground |
| 3 | sol_outposts | 2/3/0 | 2300 | 66082 | 20 | 0 (0.0%) | 184 | 0 | 74 | 144/0.23211 | 25.7% | 1.000 | [-2.14,29.54] | sunk | boxy_hard_edges,coplanar_overlap,detached_component,nonmanifold_edges,sunk_below_ground |
| 4 | lander | 2/2/1 | 2210 | 19564 | 2 | 0 (0.0%) | 2 | 0 | 31 | 158/0.70153 | 12.6% | 1.000 | [1.61,6.98] | floating | coplanar_overlap,detached_component,floating_above_ground,nonmanifold_edges |
| 5 | starship_stack | 2/2/1 | 2210 | 41700 | 67 | 5762 (8.8%) | 48 | 0 | 50 | 58/0.38154 | 25.6% | 1.000 | [0.00,121.00] | grounded | boxy_hard_edges,coplanar_overlap,detached_component,nonmanifold_edges |
| 6 | habitat_dome | 2/1/1 | 2110 | 35376 | 3 | 0 (0.0%) | 20 | 0 | 28 | 118/2.73268 | 11.9% | 1.000 | [0.00,5.57] | grounded | coplanar_overlap,detached_component,nonmanifold_edges |
| 7 | greenhouse | 2/1/0 | 2100 | 25360 | 11 | 0 (0.0%) | 0 | 0 | 80 | 136/0.30138 | 29.2% | 1.000 | [0.00,4.04] | grounded | boxy_hard_edges,coplanar_overlap,detached_component |
| 8 | sol_tower | 2/1/0 | 2100 | 31052 | 34 | 0 (0.0%) | 0 | 0 | 228 | 0/0.0 | 50.6% | 1.000 | [0.00,146.00] | grounded | boxy_hard_edges,detached_component,inverted_normals |
| 9 | rover | 2/0/1 | 2010 | 38218 | 302 | 34 (0.1%) | 0 | 0 | 15 | 54/0.04561 | 8.0% | 1.000 | [-0.03,3.06] | grounded | coplanar_overlap,detached_component |
| 10 | high_bay | 2/0/0 | 2000 | 5400 | 27 | 0 (0.0%) | 0 | 0 | 7 | 0/0.0 | 0.0% | 1.000 | [-30.00,32.00] | origin_centered | axis_misassembly,detached_component |
| 11 | lox_stand | 2/0/0 | 2000 | 21064 | 145 | 0 (0.0%) | 0 | 0 | 4 | 86/0.02632 | 3.7% | 1.000 | [0.00,4.39] | grounded | coplanar_overlap,detached_component |
| 12 | olm | 2/0/0 | 2000 | 12448 | 61 | 0 (0.0%) | 0 | 0 | 36 | 208/19.15942 | 0.0% | 1.000 | [-21.50,21.50] | runtime_transformed | coplanar_overlap,detached_component |
| 13 | production_tent | 2/0/0 | 2000 | 7600 | 41 | 0 (0.0%) | 0 | 0 | 7 | 0/0.0 | 0.0% | 1.000 | [-28.83,28.83] | origin_centered | axis_misassembly,detached_component |
| 14 | reactor_tap | 2/0/0 | 2000 | 8524 | 103 | 0 (0.0%) | 0 | 0 | 23 | 182/0.06568 | 1.2% | 1.000 | [0.00,6.58] | grounded | coplanar_overlap,detached_component |
| 15 | portable_generator | 1/4/1 | 1410 | 26358 | 4 | 2967 (7.2%) | 75 | 1 | 1 | 36/0.01174 | 15.2% | 1.000 | [0.00,0.58] | grounded | boxy_hard_edges,coplanar_overlap,degenerate_faces,detached_component,nonmanifold_edges |
| 16 | gantry_service | 1/3/0 | 1300 | 33620 | 1 | 0 (0.0%) | 40 | 0 | 38 | 166/0.00495 | 34.3% | 1.000 | [0.00,12.57] | grounded | boxy_hard_edges,coplanar_overlap,detached_component,nonmanifold_edges |
| 17 | overhead_crane | 1/3/0 | 1300 | 22780 | 8 | 0 (0.0%) | 0 | 0 | 5 | 56/0.02885 | 28.4% | 1.000 | [-3.91,1.22] | sunk | boxy_hard_edges,coplanar_overlap,detached_component,sunk_below_ground |
| 18 | astronaut | 1/2/0 | 1200 | 11314 | 101 | 0 (0.0%) | 2 | 2 | 0 | 24/0.02378 | 8.0% | 1.000 | [0.00,1.89] | grounded | coplanar_overlap,degenerate_faces,nonmanifold_edges |
| 19 | gate | 1/2/0 | 1200 | 252 | 8 | 0 (0.0%) | 0 | 0 | 3 | 0/0.0 | 18.0% | 1.000 | [0.00,7.60] | grounded | boxy_hard_edges,detached_component,low_tri_density |
| 20 | hazard_sign | 1/2/0 | 1200 | 2548 | 40 | 0 (0.0%) | 0 | 0 | 1 | 2/2e-05 | 2.5% | 1.000 | [-0.24,2.23] | sunk | coplanar_overlap,detached_component,sunk_below_ground |
| 21 | sol_truck | 1/2/0 | 1200 | 66396 | 10 | 0 (0.0%) | 1280 | 0 | 0 | 1726/0.5696 | 17.1% | 1.000 | [0.00,1.94] | grounded | boxy_hard_edges,coplanar_overlap,nonmanifold_edges |
| 22 | solar_array | 1/2/0 | 1200 | 288 | 16 | 0 (0.0%) | 0 | 0 | 12 | 0/0.0 | 41.7% | 1.000 | [-0.01,3.59] | grounded | boxy_hard_edges,detached_component,low_tri_density |
| 23 | comm_dish | 1/1/1 | 1110 | 208 | 6 | 0 (0.0%) | 0 | 0 | 1 | 0/0.0 | 14.1% | 1.000 | [-0.03,6.88] | grounded | detached_component,low_tri_density |
| 24 | crew_rover | 1/1/1 | 1110 | 36106 | 312 | 0 (0.0%) | 4 | 0 | 10 | 0/0.0 | 9.0% | 1.000 | [-0.02,3.48] | grounded | detached_component,nonmanifold_edges |
| 25 | hab_link | 1/1/1 | 1110 | 7124 | 69 | 0 (0.0%) | 0 | 0 | 1 | 64/0.09173 | 11.3% | 1.000 | [0.00,3.20] | grounded | coplanar_overlap,detached_component |
| 26 | flag_mast | 1/1/0 | 1100 | 4850 | 53 | 0 (0.0%) | 0 | 0 | 1 | 0/0.0 | 7.6% | 1.000 | [-0.08,7.84] | sunk | detached_component,sunk_below_ground |
| 27 | optimus_bot | 1/1/0 | 1100 | 10876 | 62 | 0 (0.0%) | 0 | 0 | 2 | 14/0.01318 | 4.1% | 1.000 | [0.00,1.66] | grounded | coplanar_overlap,detached_component |
| 28 | rim_rock | 1/1/0 | 1100 | 9196 | 7 | 0 (0.0%) | 0 | 0 | 0 | 6/0.14087 | 6.3% | 1.000 | [-0.18,4.59] | sunk | coplanar_overlap,sunk_below_ground |
| 29 | sol_rover | 1/1/0 | 1100 | 51852 | 14 | 0 (0.0%) | 0 | 0 | 0 | 660/0.10445 | 18.2% | 1.000 | [0.00,2.69] | grounded | boxy_hard_edges,coplanar_overlap |
| 30 | crystal | 1/0/2 | 1020 | 798 | 2 | 42 (3.4%) | 0 | 0 | 4 | 0/0.0 | 2.1% | 1.000 | [0.00,1.93] | grounded | detached_component |
| 31 | watch_deck | 1/0/2 | 1020 | 39746 | 300 | 392 (0.7%) | 0 | 0 | 88 | 0/0.0 | 1.6% | 1.000 | [0.00,4.92] | grounded | detached_component |
| 32 | cryo_tank | 1/0/1 | 1010 | 37324 | 2 | 0 (0.0%) | 0 | 0 | 31 | 0/0.0 | 10.7% | 1.000 | [0.00,10.21] | grounded | detached_component |
| 33 | lamp | 1/0/1 | 1010 | 9104 | 2 | 0 (0.0%) | 0 | 0 | 4 | 0/0.0 | 12.1% | 1.000 | [0.00,5.01] | grounded | detached_component |
| 34 | teleport_pad | 1/0/1 | 1010 | 8470 | 61 | 18 (0.1%) | 0 | 0 | 24 | 0/0.0 | 7.2% | 1.000 | [0.00,1.18] | grounded | detached_component |
| 35 | arch | 1/0/0 | 1000 | 49212 | 297 | 0 (0.0%) | 0 | 0 | 5 | 0/0.0 | 6.5% | 1.000 | [0.00,5.22] | grounded | detached_component |
| 36 | beacon_kit | 1/0/0 | 1000 | 7644 | 9 | 0 (0.0%) | 0 | 0 | 1 | 0/0.0 | 0.0% | 1.000 | [0.00,0.50] | grounded | detached_component |
| 37 | drone | 1/0/0 | 1000 | 5084 | 35 | 0 (0.0%) | 0 | 0 | 13 | 0/0.0 | 2.3% | 1.000 | [-0.88,0.88] | origin_centered | detached_component |
| 38 | roadster | 1/0/0 | 1000 | 10860 | 73 | 0 (0.0%) | 0 | 0 | 6 | 0/0.0 | 2.5% | 1.000 | [0.00,1.59] | grounded | detached_component |
| 39 | spaceport_gate | 1/0/0 | 1000 | 15660 | 192 | 0 (0.0%) | 0 | 0 | 31 | 0/0.0 | 5.8% | 1.000 | [0.00,16.48] | grounded | detached_component |
| 40 | tank_farm | 1/0/0 | 1000 | 29432 | 145 | 0 (0.0%) | 0 | 0 | 7 | 0/0.0 | 0.0% | 1.000 | [-35.00,45.00] | runtime_transformed | detached_component |
| 41 | telescope | 1/0/0 | 1000 | 11556 | 14 | 0 (0.0%) | 0 | 0 | 3 | 0/0.0 | 0.0% | 1.000 | [0.00,3.97] | grounded | detached_component |
| 42 | barrier_kit | 0/2/0 | 200 | 3468 | 49 | 0 (0.0%) | 0 | 0 | 0 | 20/0.00877 | 4.9% | 1.000 | [-0.14,1.22] | sunk | coplanar_overlap,sunk_below_ground |
| 43 | rock_cluster | 0/2/0 | 200 | 100 | 6 | 0 (0.0%) | 0 | 0 | 0 | 0/0.0 | 6.7% | 1.000 | [-0.84,3.64] | sunk | low_tri_density,sunk_below_ground |
| 44 | sol_kite | 0/2/0 | 200 | 10448 | 22 | 0 (0.0%) | 64 | 0 | 0 | 0/0.0 | 34.7% | 1.000 | [0.01,1.33] | grounded | boxy_hard_edges,nonmanifold_edges |
| 45 | drum_crate | 0/1/1 | 110 | 11664 | 19 | 0 (0.0%) | 4 | 0 | 0 | 0/0.0 | 8.0% | 1.000 | [-0.00,1.85] | grounded | nonmanifold_edges |
| 46 | pipe_kit | 0/1/1 | 110 | 12340 | 8 | 942 (5.0%) | 0 | 0 | 0 | 0/0.0 | 18.7% | 1.000 | [-1.00,0.95] | origin_centered | boxy_hard_edges |
| 47 | flag_cloth | 0/1/0 | 100 | 13080 | 2 | 0 (0.0%) | 18 | 0 | 0 | 0/0.0 | 7.8% | 1.000 | [-1.38,0.02] | origin_anchored | nonmanifold_edges |
| 48 | feeder_pillar | 0/0/0 | 0 | 3568 | 58 | 0 (0.0%) | 0 | 0 | 0 | 0/0.0 | 1.6% | 1.000 | [0.00,1.05] | grounded | CLEAN |
| 49 | hub_plaza | 0/0/0 | 0 | 8224 | 51 | 0 (0.0%) | 0 | 0 | 0 | 0/0.0 | 1.2% | 1.000 | [0.00,0.32] | grounded | CLEAN |
| 50 | site_kit | 0/0/0 | 0 | 20164 | 24 | 0 (0.0%) | 0 | 0 | 0 | 0/0.0 | 0.2% | 1.000 | [-0.02,5.86] | grounded | CLEAN |
| 51 | telemetry_board | 0/0/0 | 0 | 4148 | 79 | 0 (0.0%) | 0 | 0 | 0 | 0/0.0 | 4.9% | 1.000 | [-0.03,4.10] | grounded | CLEAN |

### 2. 逐件缺陷定位（P0 → P1 → INFO；对象/世界坐标/数值）

#### launch_tower  ·  P0=3 P1=0 P2=0  ·  prop_kit  ·  tris=12984 (gltf unique 12984, instanced 12984)
- 拓扑: preweld bnd=10086 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=122, 悬空岛=54, 共面=214对/1.12899m²; boxy=0.0% bevel=40.9% smoothFaces=93%; bbox z=[-75.25,75.25] ground=origin_centered
- **P0 `axis_misassembly`** obj=`base` loc=(0.00, 4.00, 0.00) — 1 ground-like slab(s) are vertical in Y-up space: [('base', 'ground', [26.0, 8.0, 20.0], 'thin_y')] — whole assembly likely built with height on the wrong axis (re-export orientation / rebuild)
- **P0 `coplanar_overlap`** obj=`beam_left_-2.25_-2.25` loc=(-2.17, 81.56, -48.57) — 214 coplanar overlapping tri pairs, area=1.12899m², worst beam_left_-2.25_-2.25/beam_left_-2.25_2.25 area=0.011252m²
- **P0 `detached_component`** obj=`arm_hyd_0_10.5+arm_hyd_1_10.5+base` loc=(0.00, 4.00, 0.00) — 54 floating island(s) >0.02m from the main structure (P0 gap>0.05: 54, gap unknown: 0, max gap 9.7136); worst arm_hyd_0_10.5+arm_hyd_1_10.5+base comps=3 tris=628 gap=9.7136m size=[26.0, 8.0, 20.0] at [0.0, 4.0, 0.0]; top objects [('arm_beam_0+arm_finger_0_-1.2+arm_finger_0_1.2', 1), ('arm_beam_1+arm_finger_1_-1.2+arm_finger_1_1.2', 1), ('arm_hyd_0_10.5+arm_hyd_1_10.5+base', 1), ('arm_hyd_0_24.5', 1), ('arm_hyd_1_24.5', 1), ('beacon', 1)]
- 悬空岛 Top: `arm_hyd_0_10.5+arm_hyd_1_10.5+base`(3壳/628tri, gap=9.7136m, center=[0.0, 4.0, 0.0], size=[26.0, 8.0, 20.0]); `cross_10`(1壳/188tri, gap=7.5153m, center=[0.0, 134.0, 0.0], size=[18.0, 0.5, 0.5]); `cross_11`(1壳/188tri, gap=7.5153m, center=[0.0, 146.0, 0.0], size=[18.0, 0.5, 0.5]); `cross_2`(1壳/188tri, gap=7.5153m, center=[0.0, 38.0, 0.0], size=[18.0, 0.5, 0.5]); `cross_3`(1壳/188tri, gap=7.5153m, center=[0.0, 50.0, 0.0], size=[18.0, 0.5, 0.5]); `cross_6`(1壳/188tri, gap=7.5153m, center=[0.0, 86.0, 0.0], size=[18.0, 0.5, 0.5])
- 共面重叠 Top: 0.011252m²@(-2.167,81.555,-48.571) beam_left_-2.25_-2.25×beam_left_-2.25_2.25[跨对象]; 0.011252m²@(-2.167,81.555,-48.571) beam_left_-2.25_-2.25×beam_right_-2.25_2.25[跨对象]; 0.011252m²@(-2.167,81.555,-48.571) beam_left_-2.25_-2.25×beam_left_-2.25_2.25[跨对象]; 0.011251m²@(-2.805,81.083,-48.571) beam_left_-2.25_-2.25×beam_left_-2.25_2.25[跨对象]; 0.011251m²@(-2.805,81.083,-48.571) beam_left_-2.25_-2.25×beam_right_-2.25_2.25[跨对象]

#### sol_districts  ·  P0=2 P1=3 P2=1  ·  building_kit  ·  tris=67380 (gltf unique 67460, instanced 67460)
- 拓扑: preweld bnd=126472 deg=0 → welded bnd=812 (0.80%), nonman=120, wire=0, deg=0, loose=0, dupFace=0; comps=3579, 悬空岛=107, 共面=40对/0.07218m²; boxy=48.2% bevel=8.6% smoothFaces=6%; bbox z=[-0.585,20.027] ground=sunk
- **P0 `coplanar_overlap`** obj=`arcade_alloy` loc=(-2.28, -2.59, 2.92) — 40 coplanar overlapping tri pairs, area=0.07218m², worst arcade_alloy/arcade_wire area=0.002542m²
- **P0 `detached_component`** obj=`cargo_alloy+cargo_bare+cargo_light_amberline+2` loc=(0.00, -0.06, 11.06) — 107 floating island(s) >0.02m from the main structure (P0 gap>0.05: 33, gap unknown: 0, max gap 1.4091); worst cargo_alloy+cargo_bare+cargo_light_amberline+2 comps=55 tris=1044 gap=1.4091m size=[13.4, 2.565, 5.85] at [0.0, -0.055, 11.059]; top objects [('atrium_stone', 22), ('ice_weld', 14), ('atrium_light_room', 10), ('arcade_alloy+arcade_wire', 5), ('atrium_alloy+atrium_wire', 5), ('cargo_alloy+cargo_wire', 5)]
- **P1 `boxy_hard_edges`** obj=`farm_stone` loc=- — 90° boxy edges=48429 (48.2% of 2-face edges), bevel-band=8.6%, smooth-face=6%; worst farm_stone
- **P1 `nonmanifold_edges`** obj=`arcade_bare` loc=- — 120 edges with >2 faces in [('arcade_bare', 24), ('atrium_bare', 24), ('hab_bare', 24), ('arcade_alloy', 4), ('arcade_wire', 4), ('atrium_alloy', 4)]
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.585m (depth 0.585m)
- **P2 `open_shell_review`** obj=`ice_ceramic` loc=- — 3 double-sided open shell(s) (intentional thin/open tube likely; verify): [('ice_ceramic', 216), ('ice_lagoon', 216), ('atrium_stone', 96)]
- 悬空岛 Top: `cargo_alloy+cargo_bare+cargo_light_amberline+2`(55壳/1044tri, gap=1.4091m, center=[0.0, -0.055, 11.059], size=[13.4, 2.565, 5.85]); `cargo_wire`(1壳/12tri, gap=0.4301m, center=[-5.42, 0.0, 11.805], size=[0.468, 4.417, 0.379]); `cargo_wire`(1壳/12tri, gap=0.4301m, center=[5.42, 0.0, 11.805], size=[0.468, 4.417, 0.379]); `atrium_glass+atrium_light_room+atrium_stone`(52壳/1592tri, gap=0.3749m, center=[0.0, 0.0, 8.725], size=[8.614, 8.614, 3.291]); `cargo_bare+cargo_glass+cargo_light_amberline+3`(11壳/196tri, gap=0.2595m, center=[-3.183, -0.822, 10.645], size=[2.231, 3.272, 1.962]); `cargo_light_amberline+cargo_safety+cargo_wire`(13壳/236tri, gap=0.243m, center=[0.0, 0.0, 7.84], size=[3.21, 3.562, 0.676])
- 共面重叠 Top: 0.002542m²@(-2.281,-2.588,2.924) arcade_alloy×arcade_wire[跨对象]; 0.002542m²@(-2.281,-2.588,2.924) arcade_alloy×arcade_wire[跨对象]; 0.002542m²@(-2.281,-2.588,2.924) atrium_alloy×atrium_wire[跨对象]; 0.002542m²@(-2.281,-2.588,2.924) atrium_alloy×atrium_wire[跨对象]; 0.002542m²@(-2.281,-2.588,2.924) cargo_alloy×cargo_wire[跨对象]
- kit 根分组（组间运行时分离，不互比）:
  | group | tris | bnd | nonman | comps | 悬空岛 | 共面 | boxy | z范围 |
  |---|---|---|---|---|---|---|---|---|
  | arcade | 6064 | 0 | 32 | 388 | 8 | 16/0.02887 | 56.1% | [-0.585,11.919] |
  | atrium | 9640 | 352 | 32 | 386 | 45 | 16/0.02887 | 43.4% | [-0.585,15.797] |
  | cargo | 8892 | 0 | 8 | 623 | 12 | 8/0.01444 | 58.9% | [-0.585,13.983] |
  | farm | 16656 | 28 | 8 | 934 | 5 | 0/0.0 | 44.8% | [-0.585,12.826] |
  | hab | 10868 | 0 | 32 | 715 | 8 | 0/0.0 | 56.7% | [-0.585,20.027] |
  | ice | 13176 | 432 | 8 | 394 | 29 | 0/0.0 | 36.6% | [-0.585,18.599] |
  | skywalk | 2084 | 0 | 0 | 139 | 0 | 0/0.0 | 57.6% | [-0.234,2.985] |

#### sol_outposts  ·  P0=2 P1=3 P2=0  ·  building_kit  ·  tris=66082 (gltf unique 66298, instanced 66298)
- 拓扑: preweld bnd=109290 deg=128 → welded bnd=0 (0.00%), nonman=184, wire=0, deg=0, loose=0, dupFace=0; comps=1530, 悬空岛=74, 共面=144对/0.23211m²; boxy=25.7% bevel=23.0% smoothFaces=6%; bbox z=[-2.14,29.538] ground=sunk
- **P0 `coplanar_overlap`** obj=`N_dish` loc=(6.71, -1.69, 11.92) — 144 coplanar overlapping tri pairs, area=0.23211m², worst N_dish/N_dish area=0.007484m²
- **P0 `detached_component`** obj=`E_control+E_rotor` loc=(0.33, -0.63, 21.09) — 74 floating island(s) >0.02m from the main structure (P0 gap>0.05: 29, gap unknown: 0, max gap 0.3693); worst E_control+E_rotor comps=27 tris=2786 gap=0.3693m size=[18.844, 6.056, 16.888] at [0.328, -0.627, 21.094]; top objects [('N_control', 23), ('S_headframe', 20), ('E_control', 15), ('W_hangar', 6), ('E_helix_left', 2), ('E_helix_right', 2)]
- **P1 `boxy_hard_edges`** obj=`S_headframe` loc=- — 90° boxy edges=25353 (25.7% of 2-face edges), bevel-band=23.0%, smooth-face=6%; worst S_headframe
- **P1 `nonmanifold_edges`** obj=`E_rotor` loc=- — 184 edges with >2 faces in [('E_rotor', 96), ('N_dish', 32), ('W_hangar', 24), ('S_wheel_left', 16), ('S_wheel_right', 16)]
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-2.14m (depth 2.14m)
- 悬空岛 Top: `E_control+E_rotor`(27壳/2786tri, gap=0.3693m, center=[0.328, -0.627, 21.094], size=[18.844, 6.056, 16.888]); `S_headframe`(3壳/36tri, gap=0.3088m, center=[0.0, 2.139, 10.484], size=[8.16, 0.473, 3.269]); `E_control`(1壳/284tri, gap=0.183m, center=[0.0, 0.627, 17.706], size=[1.84, 1.84, 0.132]); `S_headframe`(3壳/268tri, gap=0.1669m, center=[-3.586, -1.436, 14.102], size=[0.261, 0.274, 0.739]); `S_headframe`(3壳/268tri, gap=0.1239m, center=[3.586, -1.436, 14.102], size=[0.261, 0.274, 0.739]); `S_headframe`(1壳/112tri, gap=0.1053m, center=[-2.785, -2.13, 11.21], size=[0.922, 0.899, 0.063])
- 共面重叠 Top: 0.007484m²@(6.706,-1.692,11.918) N_dish×N_dish; 0.007134m²@(-6.544,-1.679,10.425) N_dish×N_dish; 0.006448m²@(-6.653,-1.659,11.92) N_dish×N_dish; 0.006135m²@(-6.699,-1.714,11.915) N_dish×N_dish; 0.004435m²@(6.571,-1.69,13.41) N_dish×N_dish
- kit 根分组（组间运行时分离，不互比）:
  | group | tris | bnd | nonman | comps | 悬空岛 | 共面 | boxy | z范围 |
  |---|---|---|---|---|---|---|---|---|
  | station_E | 15666 | 0 | 96 | 295 | 20 | 0/0.0 | 23.2% | [-2.14,29.538] |
  | station_N | 17492 | 0 | 32 | 434 | 24 | 114/0.19798 | 29.0% | [-2.14,18.72] |
  | station_S | 14648 | 0 | 32 | 390 | 23 | 0/0.0 | 27.7% | [-2.14,17.037] |
  | station_W | 18276 | 0 | 24 | 411 | 7 | 30/0.03414 | 22.9% | [-2.14,7.707] |

#### lander  ·  P0=2 P1=2 P2=1  ·  landmark  ·  tris=19564 (gltf unique 19564, instanced 19564)
- 拓扑: preweld bnd=24186 deg=0 → welded bnd=0 (0.00%), nonman=2, wire=0, deg=0, loose=0, dupFace=0; comps=394, 悬空岛=31, 共面=158对/0.70153m²; boxy=12.6% bevel=38.7% smoothFaces=66%; bbox z=[1.6142,6.9772] ground=floating
- **P0 `coplanar_overlap`** obj=`lander_body` loc=(-0.37, -0.50, 3.94) — 158 coplanar overlapping tri pairs, area=0.70153m², worst lander_body/lander_body area=0.001295m²
- **P0 `detached_component`** obj=`lander_body` loc=(0.74, -1.45, 1.72) — 31 floating island(s) >0.02m from the main structure (P0 gap>0.05: 17, gap unknown: 0, max gap 0.2731); worst lander_body comps=1 tris=108 gap=0.2731m size=[0.422, 0.263, 0.21] at [0.74, -1.448, 1.719]; top objects [('lander_body', 31)]
- **P1 `floating_above_ground`** obj=`-` loc=- — z_min=1.6142m
- **P1 `nonmanifold_edges`** obj=`lander_body` loc=- — 2 edges with >2 faces in [('lander_body', 2)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=3691 (12.6%), bevel-band=38.7%
- 悬空岛 Top: `lander_body`(1壳/108tri, gap=0.2731m, center=[0.74, -1.448, 1.719], size=[0.422, 0.263, 0.21]); `lander_body`(1壳/80tri, gap=0.1839m, center=[0.28, 0.832, 6.949], size=[0.056, 0.056, 0.056]); `lander_body`(1壳/80tri, gap=0.178m, center=[1.0, 0.832, 6.949], size=[0.056, 0.056, 0.056]); `lander_body`(1壳/20tri, gap=0.1455m, center=[0.94, 0.772, 6.549], size=[0.261, 0.243, 0.815]); `lander_body`(1壳/108tri, gap=0.0954m, center=[-0.98, -1.768, 1.719], size=[0.205, 0.4, 0.21]); `lander_body`(1壳/92tri, gap=0.0885m, center=[2.393, 2.266, 1.909], size=[0.102, 0.102, 0.045])
- 共面重叠 Top: 0.001295m²@(-0.371,-0.498,3.937) lander_body×lander_body; 0.001295m²@(-0.371,-0.498,3.937) lander_body×lander_body; 0.001295m²@(-0.371,1.523,3.937) lander_body×lander_body; 0.001295m²@(-0.371,1.523,3.937) lander_body×lander_body; 0.001295m²@(1.65,1.523,3.937) lander_body×lander_body

#### starship_stack  ·  P0=2 P1=2 P2=1  ·  landmark  ·  tris=41700 (gltf unique 41700, instanced 41700)
- 拓扑: preweld bnd=47052 deg=0 → welded bnd=5762 (8.81%), nonman=48, wire=0, deg=0, loose=0, dupFace=0; comps=1126, 悬空岛=50, 共面=58对/0.38154m²; boxy=25.6% bevel=12.8% smoothFaces=45%; bbox z=[0.0,121.0] ground=grounded
- **P0 `coplanar_overlap`** obj=`ship_inox` loc=(-0.28, -4.55, 101.57) — 58 coplanar overlapping tri pairs, area=0.38154m², worst ship_inox/ship_weld area=0.019015m²
- **P0 `detached_component`** obj=`booster_bare` loc=(0.00, -4.59, 56.89) — 50 floating island(s) >0.02m from the main structure (P0 gap>0.05: 34, gap unknown: 0, max gap 0.3537); worst booster_bare comps=1 tris=28 gap=0.3537m size=[0.31, 0.26, 10.18] at [0.0, -4.59, 56.89]; top objects [('ship_weld', 26), ('ship_wire', 8), ('booster_weld', 5), ('booster_bare', 3), ('hot_ring_weld', 2), ('booster_inox+booster_weld+booster_wire', 1)]
- **P1 `boxy_hard_edges`** obj=`booster_weld` loc=- — 90° boxy edges=15258 (25.6% of 2-face edges), bevel-band=12.8%, smooth-face=45%; worst booster_weld
- **P1 `nonmanifold_edges`** obj=`ship_weld` loc=- — 48 edges with >2 faces in [('ship_weld', 48)]
- **P2 `open_shell_review`** obj=`booster_weld` loc=- — 56 double-sided open shell(s) (intentional thin/open tube likely; verify): [('booster_weld', 1232), ('booster_alloy', 594), ('booster_copper', 594), ('booster_wire', 594), ('ship_weld', 434), ('ship_ablator', 200), ('booster_aft_steel', 192), ('ship_wire', 182)]
- 悬空岛 Top: `booster_bare`(1壳/28tri, gap=0.3537m, center=[0.0, -4.59, 56.89], size=[0.31, 0.26, 10.18]); `booster_bare`(1壳/28tri, gap=0.3537m, center=[0.0, 4.59, 56.89], size=[0.31, 0.26, 10.18]); `booster_inox+booster_weld+booster_wire`(19壳/260tri, gap=0.2868m, center=[-4.548, 0.734, 34.45], size=[0.388, 0.695, 53.46]); `raptor_sea_bell00+ship_alloy+ship_copper+2`(8壳/308tri, gap=0.1m, center=[0.471, 0.785, 72.19], size=[1.16, 1.178, 2.38]); `raptor_sea_bell01+ship_alloy+ship_copper+2`(8壳/308tri, gap=0.1m, center=[-0.888, 0.0, 72.19], size=[1.16, 1.178, 2.38]); `raptor_sea_bell02+ship_alloy+ship_copper+2`(8壳/308tri, gap=0.1m, center=[0.471, -0.785, 72.19], size=[1.16, 1.178, 2.38])
- 共面重叠 Top: 0.019015m²@(-0.281,-4.549,101.567) ship_inox×ship_weld[跨对象]; 0.019015m²@(-0.281,-4.549,101.567) ship_inox×ship_weld[跨对象]; 0.019015m²@(-0.281,4.311,101.573) ship_inox×ship_weld[跨对象]; 0.016122m²@(0.008,-4.539,103.413) ship_inox×ship_weld[跨对象]; 0.016122m²@(0.008,-4.539,103.413) ship_inox×ship_weld[跨对象]

#### habitat_dome  ·  P0=2 P1=1 P2=1  ·  landmark  ·  tris=35376 (gltf unique 35376, instanced 35376)
- 拓扑: preweld bnd=44832 deg=0 → welded bnd=0 (0.00%), nonman=20, wire=0, deg=0, loose=0, dupFace=0; comps=682, 悬空岛=28, 共面=118对/2.73268m²; boxy=11.9% bevel=40.4% smoothFaces=63%; bbox z=[0.0,5.565] ground=grounded
- **P0 `coplanar_overlap`** obj=`habitat_glazing` loc=(-3.16, 0.62, 2.73) — 118 coplanar overlapping tri pairs, area=2.73268m², worst habitat_glazing/habitat_shell area=0.001025m²
- **P0 `detached_component`** obj=`habitat_shell` loc=(1.43, 4.25, 1.57) — 28 floating island(s) >0.02m from the main structure (P0 gap>0.05: 3, gap unknown: 0, max gap 0.0647); worst habitat_shell comps=1 tris=12 gap=0.0647m size=[0.054, 1.1, 0.07] at [1.432, 4.25, 1.574]; top objects [('habitat_shell', 28)]
- **P1 `nonmanifold_edges`** obj=`habitat_shell` loc=- — 20 edges with >2 faces in [('habitat_shell', 20)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=6288 (11.9%), bevel-band=40.4%
- 悬空岛 Top: `habitat_shell`(1壳/12tri, gap=0.0647m, center=[1.432, 4.25, 1.574], size=[0.054, 1.1, 0.07]); `habitat_shell`(1壳/12tri, gap=0.0508m, center=[1.432, 4.25, 1.202], size=[0.054, 1.1, 0.07]); `habitat_shell`(1壳/20tri, gap=0.0507m, center=[-3.828, -0.0, 0.345], size=[0.069, 0.08, 0.055]); `habitat_shell`(1壳/12tri, gap=0.039m, center=[1.027, 3.562, 0.6], size=[1.681, 0.518, 0.38]); `habitat_shell`(1壳/12tri, gap=0.039m, center=[-2.535, 2.607, 0.6], size=[1.269, 1.269, 0.38]); `habitat_shell`(1壳/12tri, gap=0.039m, center=[-3.49, -0.954, 0.6], size=[0.518, 1.681, 0.38])
- 共面重叠 Top: 0.001025m²@(-3.164,0.623,2.727) habitat_glazing×habitat_shell[跨对象]; 0.001025m²@(-2.782,-0.521,3.328) habitat_glazing×habitat_shell[跨对象]; 0.001025m²@(-2.66,0.976,3.328) habitat_glazing×habitat_shell[跨对象]; 0.001025m²@(-0.903,-2.732,3.328) habitat_glazing×habitat_shell[跨对象]; 0.001025m²@(-0.551,-3.236,2.727) habitat_glazing×habitat_shell[跨对象]

#### greenhouse  ·  P0=2 P1=1 P2=0  ·  landmark  ·  tris=25360 (gltf unique 25360, instanced 25360)
- 拓扑: preweld bnd=37208 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=1017, 悬空岛=80, 共面=136对/0.30138m²; boxy=29.2% bevel=31.7% smoothFaces=47%; bbox z=[0.0,4.0377] ground=grounded
- **P0 `coplanar_overlap`** obj=`greenhouse_body` loc=(-3.54, -4.51, 0.67) — 136 coplanar overlapping tri pairs, area=0.30138m², worst greenhouse_body/greenhouse_body area=0.005127m²
- **P0 `detached_component`** obj=`greenhouse_body` loc=(-4.73, 1.17, 3.21) — 80 floating island(s) >0.02m from the main structure (P0 gap>0.05: 44, gap unknown: 0, max gap 0.3162); worst greenhouse_body comps=1 tris=12 gap=0.3162m size=[0.1, 0.1, 0.1] at [-4.727, 1.174, 3.211]; top objects [('greenhouse_body', 80)]
- **P1 `boxy_hard_edges`** obj=`greenhouse_body` loc=- — 90° boxy edges=11100 (29.2% of 2-face edges), bevel-band=31.7%, smooth-face=47%; worst greenhouse_body
- 悬空岛 Top: `greenhouse_body`(1壳/12tri, gap=0.3162m, center=[-4.727, 1.174, 3.211], size=[0.1, 0.1, 0.1]); `greenhouse_body`(1壳/12tri, gap=0.3162m, center=[3.753, 1.174, 3.211], size=[0.1, 0.1, 0.1]); `greenhouse_body`(1壳/12tri, gap=0.26m, center=[-0.437, -1.719, 0.73], size=[0.8, 0.06, 0.06]); `greenhouse_body`(1壳/12tri, gap=0.26m, center=[-0.437, 2.021, 0.73], size=[0.8, 0.06, 0.06]); `greenhouse_body`(1壳/28tri, gap=0.2073m, center=[1.423, 0.151, 1.05], size=[0.044, 0.66, 0.044]); `greenhouse_body`(37壳/516tri, gap=0.2022m, center=[-1.917, -4.469, 0.445], size=[1.1, 0.62, 0.75])
- 共面重叠 Top: 0.005127m²@(-3.537,-4.509,0.671) greenhouse_body×greenhouse_body; 0.005127m²@(-3.537,-4.509,0.671) greenhouse_body×greenhouse_body; 0.005127m²@(-3.337,-4.349,0.582) greenhouse_body×greenhouse_body; 0.005127m²@(-3.337,-4.349,0.582) greenhouse_body×greenhouse_body; 0.00424m²@(-3.137,-4.509,0.626) greenhouse_body×greenhouse_body

#### sol_tower  ·  P0=2 P1=1 P2=0  ·  landmark  ·  tris=31052 (gltf unique 31052, instanced 31052)
- 拓扑: preweld bnd=56448 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=1619, 悬空岛=228, 共面=0对/0.0m²; boxy=50.6% bevel=7.2% smoothFaces=3%; bbox z=[0.0,146.0] ground=grounded
- **P0 `detached_component`** obj=`tower_fixed_alloy` loc=(-4.37, 0.00, 74.31) — 228 floating island(s) >0.02m from the main structure (P0 gap>0.05: 226, gap unknown: 0, max gap 0.4025); worst tower_fixed_alloy comps=20 tris=240 gap=0.4025m size=[0.055, 5.622, 131.036] at [-4.37, 0.0, 74.31]; top objects [('tower_fixed_alloy', 129), ('tower_fixed_bare', 60), ('tower_fixed_light_flood+tower_fixed_wire', 22), ('catch_minus_light_deck', 5), ('catch_plus_light_deck', 5), ('tower_fixed_weld', 3)]
- **P0 `inverted_normals`** obj=`catch_plus_weld` loc=(13.80, -6.51, 82.31) — 1 closed component(s) with negative signed volume, e.g. catch_plus_weld vol=-2e-05m³
- **P1 `boxy_hard_edges`** obj=`tower_fixed_bare` loc=- — 90° boxy edges=23572 (50.6% of 2-face edges), bevel-band=7.2%, smooth-face=3%; worst tower_fixed_bare
- 悬空岛 Top: `tower_fixed_alloy`(20壳/240tri, gap=0.4025m, center=[-4.37, 0.0, 74.31], size=[0.055, 5.622, 131.036]); `tower_fixed_alloy`(1壳/12tri, gap=0.3893m, center=[-4.927, -1.395, 12.852], size=[1.173, 0.38, 0.079]); `tower_fixed_alloy`(1壳/12tri, gap=0.3893m, center=[-4.927, -1.794, 13.32], size=[1.173, 0.38, 0.079]); `tower_fixed_alloy`(1壳/12tri, gap=0.3893m, center=[-4.927, -2.192, 13.788], size=[1.173, 0.38, 0.079]); `tower_fixed_alloy`(1壳/12tri, gap=0.3893m, center=[-4.927, 0.199, 17.999], size=[1.173, 0.38, 0.079]); `tower_fixed_alloy`(1壳/12tri, gap=0.3893m, center=[-4.927, 0.598, 18.467], size=[1.173, 0.38, 0.079])

#### rover  ·  P0=2 P1=0 P2=1  ·  prop_kit  ·  tris=38218 (gltf unique 38468, instanced 38468)
- 拓扑: preweld bnd=40624 deg=46 → welded bnd=34 (0.06%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=638, 悬空岛=15, 共面=54对/0.04561m²; boxy=8.0% bevel=44.6% smoothFaces=73%; bbox z=[-0.03,3.056] ground=grounded
- **P0 `coplanar_overlap`** obj=`sitelugs_0` loc=(-1.14, -1.82, 0.62) — 54 coplanar overlapping tri pairs, area=0.04561m², worst sitelugs_0/wheel_0 area=0.001788m²
- **P0 `detached_component`** obj=`cambox_-1+cambox_1+camglass_-1+8` loc=(0.58, -1.09, 2.57) — 15 floating island(s) >0.02m from the main structure (P0 gap>0.05: 3, gap unknown: 0, max gap 0.0988); worst cambox_-1+cambox_1+camglass_-1+8 comps=11 tris=796 gap=0.0988m size=[0.52, 0.36, 0.267] at [0.58, -1.09, 2.574]; top objects [('arm_cable+arm_elbow+arm_palm+8', 1), ('buckle_1+cratestrap_1', 1), ('cage_-1+cage_1+cagebar+12', 1), ('cambox_-1+cambox_1+camglass_-1+8', 1), ('cratestrap2_0', 1), ('cratestrap2_1', 1)]
- **P2 `open_shell_review`** obj=`dish` loc=- — 3 double-sided open shell(s) (intentional thin/open tube likely; verify): [('dish', 10), ('thruster_0', 9), ('thruster_1', 9)]
- 悬空岛 Top: `cambox_-1+cambox_1+camglass_-1+8`(11壳/796tri, gap=0.0988m, center=[0.58, -1.09, 2.574], size=[0.52, 0.36, 0.267]); `cratestrap2_1`(1壳/12tri, gap=0.0535m, center=[0.54, 0.32, 1.72], size=[0.4, 0.035, 0.012]); `thring_2+thruster_2`(2壳/374tri, gap=0.0508m, center=[0.0, 1.614, 1.06], size=[0.187, 0.108, 0.184]); `thring_0+thruster_0`(2壳/377tri, gap=0.05m, center=[-0.24, 1.635, 1.24], size=[0.26, 0.15, 0.256]); `thring_1+thruster_1`(2壳/377tri, gap=0.05m, center=[0.24, 1.635, 1.24], size=[0.26, 0.15, 0.256]); `arm_cable+arm_elbow+arm_palm+8`(11壳/588tri, gap=0.0403m, center=[-0.623, -0.363, 1.933], size=[0.246, 0.553, 0.586])
- 共面重叠 Top: 0.001788m²@(-1.14,-1.818,0.621) sitelugs_0×wheel_0[跨对象]; 0.001788m²@(-1.14,-1.818,0.621) sitelugs_0×wheel_0[跨对象]; 0.001788m²@(-1.14,-0.548,0.621) sitelugs_2×wheel_2[跨对象]; 0.001788m²@(-1.14,0.702,0.621) sitelugs_4×wheel_4[跨对象]; 0.001788m²@(1.14,-1.818,0.579) sitelugs_1×wheel_1[跨对象]

#### high_bay  ·  P0=2 P1=0 P2=0  ·  prop_kit  ·  tris=5400 (gltf unique 5592, instanced 5592)
- 拓扑: preweld bnd=3680 deg=192 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=26, 悬空岛=7, 共面=0对/0.0m²; boxy=0.0% bevel=30.2% smoothFaces=99%; bbox z=[-30.0,32.0] ground=origin_centered
- **P0 `axis_misassembly`** obj=`roof` loc=(0.00, 30.75, 0.00) — 1 roof-like slab(s) are vertical in Y-up space: [('roof', 'roof', [42.0, 1.5, 32.0], 'thin_y')] — whole assembly likely built with height on the wrong axis (re-export orientation / rebuild)
- **P0 `detached_component`** obj=`track_-1` loc=(-8.00, 18.50, 15.00) — 7 floating island(s) >0.02m from the main structure (P0 gap>0.05: 7, gap unknown: 0, max gap 16.5466); worst track_-1 comps=1 tris=188 gap=16.5466m size=[0.2, 0.3, 34.0] at [-8.0, 18.5, 15.0]; top objects [('door', 1), ('light_-20.0_-15.0', 1), ('light_-20.0_15.0', 1), ('light_20.0_-15.0', 1), ('light_20.0_15.0', 1), ('track_-1', 1)]
- 悬空岛 Top: `track_-1`(1壳/188tri, gap=16.5466m, center=[-8.0, 18.5, 15.0], size=[0.2, 0.3, 34.0]); `track_1`(1壳/188tri, gap=16.5366m, center=[8.0, 18.5, 15.0], size=[0.2, 0.3, 34.0]); `door`(1壳/188tri, gap=1.0787m, center=[0.0, 9.0, 15.3], size=[14.0, 18.0, 0.3]); `light_-20.0_-15.0`(1壳/220tri, gap=0.4338m, center=[-20.0, 32.0, -15.0], size=[0.579, 0.579, 0.8]); `light_20.0_-15.0`(1壳/220tri, gap=0.4338m, center=[20.0, 32.0, -15.0], size=[0.579, 0.579, 0.8]); `light_-20.0_15.0`(1壳/220tri, gap=0.3822m, center=[-20.0, 32.0, 15.0], size=[0.579, 0.579, 0.8])

#### lox_stand  ·  P0=2 P1=0 P2=0  ·  landmark  ·  tris=21064 (gltf unique 21064, instanced 21064)
- 拓扑: preweld bnd=23560 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=144, 悬空岛=4, 共面=86对/0.02632m²; boxy=3.7% bevel=30.0% smoothFaces=41%; bbox z=[0.0,4.3934] ground=grounded
- **P0 `coplanar_overlap`** obj=`brace_0.3_3_1.62` loc=(-0.71, -1.51, 2.98) — 86 coplanar overlapping tri pairs, area=0.02632m², worst brace_0.3_3_1.62/brace_0.3_3_1.62_b area=0.001035m²
- **P0 `detached_component`** obj=`valve` loc=(1.24, -0.78, 1.20) — 4 floating island(s) >0.02m from the main structure (P0 gap>0.05: 2, gap unknown: 0, max gap 0.0903); worst valve comps=1 tris=108 gap=0.0903m size=[0.463, 0.455, 0.15] at [1.24, -0.78, 1.2]; top objects [('blind_+1', 1), ('blind_-1', 1), ('gauge+glass+manifold', 1), ('valve', 1)]
- INFO `text_texture_present`: text-like textures: []; materials=['stand_hazard'] (cmap/ink check owned by sign/text owners)
- 悬空岛 Top: `valve`(1壳/108tri, gap=0.0903m, center=[1.24, -0.78, 1.2], size=[0.463, 0.455, 0.15]); `gauge+glass+manifold`(3壳/404tri, gap=0.0881m, center=[0.98, -0.645, 0.94], size=[0.651, 0.703, 0.52]); `blind_+1`(1壳/160tri, gap=0.0411m, center=[-1.932, -5.407, 0.45], size=[0.194, 0.313, 0.35]); `blind_-1`(1壳/160tri, gap=0.0361m, center=[-3.166, -4.79, 0.45], size=[0.194, 0.313, 0.35])
- 共面重叠 Top: 0.001035m²@(-0.711,-1.508,2.977) brace_0.3_3_1.62×brace_0.3_3_1.62_b[跨对象]; 0.001035m²@(-0.711,-1.508,2.977) brace_0.3_3_1.62×brace_0.3_3_1.62_b[跨对象]; 0.001035m²@(-0.711,-1.297,2.977) brace_0.3_1_1.62×brace_0.3_1_1.62_b[跨对象]; 0.001035m²@(-0.711,-1.297,2.977) brace_0.3_1_1.62×brace_0.3_1_1.62_b[跨对象]; 0.001035m²@(-0.705,-1.535,2.977) brace_0.3_3_1.62×brace_0.3_3_1.62_b[跨对象]

#### olm  ·  P0=2 P1=0 P2=0  ·  prop_kit  ·  tris=12448 (gltf unique 12704, instanced 12704)
- 拓扑: preweld bnd=6400 deg=256 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=56, 悬空岛=36, 共面=208对/19.15942m²; boxy=0.0% bevel=23.1% smoothFaces=98%; bbox z=[-21.5,21.5] ground=runtime_transformed
- runtime_patch: alignLaunchFurniture: node p.set(x,-z,y) axis swap + clamp_base/arm/hyd remount, water_ring removed, nozzle y
- **P0 `coplanar_overlap`** obj=`clamp_arm_0` loc=(-1.74, 0.86, 0.30) — 208 coplanar overlapping tri pairs, area=19.15942m², worst clamp_arm_0/clamp_arm_2 area=0.157978m²
- **P0 `detached_component`** obj=`nozzle_5` loc=(4.66, 1.90, 17.39) — 36 floating island(s) >0.02m from the main structure (P0 gap>0.05: 36, gap unknown: 0, max gap 3.78); worst nozzle_5 comps=1 tris=220 gap=3.78m size=[0.483, 0.483, 1.2] at [4.659, 1.9, 17.387]; top objects [('bollard_1', 1), ('bollard_10', 1), ('bollard_11', 1), ('bollard_12', 1), ('bollard_13', 1), ('bollard_14', 1)]
- 悬空岛 Top: `nozzle_5`(1壳/220tri, gap=3.78m, center=[4.659, 1.9, 17.387], size=[0.483, 0.483, 1.2]); `nozzle_7`(1壳/220tri, gap=3.78m, center=[-4.659, 1.9, 17.387], size=[0.483, 0.483, 1.2]); `nozzle_4`(1壳/220tri, gap=3.7178m, center=[9.0, 1.9, 15.588], size=[0.483, 0.483, 1.2]); `nozzle_8`(1壳/220tri, gap=3.7178m, center=[-9.0, 1.9, 15.588], size=[0.483, 0.483, 1.2]); `bollard_11`(1壳/220tri, gap=3.6806m, center=[-8.036, 3.0, -19.401], size=[0.579, 0.579, 1.0]); `bollard_13`(1壳/220tri, gap=3.6806m, center=[8.036, 3.0, -19.401], size=[0.579, 0.579, 1.0])
- 共面重叠 Top: 0.157978m²@(-1.736,0.861,0.299) clamp_arm_0×clamp_arm_2[跨对象]; 0.157978m²@(-1.716,0.841,-0.297) clamp_arm_0×clamp_arm_2[跨对象]; 0.157978m²@(-0.861,1.736,-0.299) clamp_arm_0×clamp_arm_2[跨对象]; 0.157978m²@(-0.841,1.716,0.297) clamp_arm_0×clamp_arm_2[跨对象]; 0.111708m²@(-1.656,0.781,-0.184) clamp_arm_0×clamp_arm_2[跨对象]

#### production_tent  ·  P0=2 P1=0 P2=0  ·  prop_kit  ·  tris=7600 (gltf unique 7600, instanced 7600)
- 拓扑: preweld bnd=4920 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=40, 悬空岛=7, 共面=0对/0.0m²; boxy=0.0% bevel=27.9% smoothFaces=100%; bbox z=[-28.8332,28.8332] ground=origin_centered
- **P0 `axis_misassembly`** obj=`ground` loc=(0.00, 0.30, 0.00) — 1 ground-like slab(s) are vertical in Y-up space: [('ground', 'ground', [56.0, 0.6, 41.0], 'thin_y')] — whole assembly likely built with height on the wrong axis (re-export orientation / rebuild)
- **P0 `detached_component`** obj=`cable_0_1` loc=(-22.50, 9.00, 18.50) — 7 floating island(s) >0.02m from the main structure (P0 gap>0.05: 7, gap unknown: 0, max gap 2.8341); worst cable_0_1 comps=1 tris=164 gap=2.8341m size=[6.504, 0.155, 20.666] at [-22.5, 9.0, 18.5]; top objects [('cable_0_-1', 1), ('cable_0_1', 1), ('cable_2_-1', 1), ('cable_4_-1', 1), ('cable_6_-1', 1), ('cable_8_-1', 1)]
- 悬空岛 Top: `cable_0_1`(1壳/164tri, gap=2.8341m, center=[-22.5, 9.0, 18.5], size=[6.504, 0.155, 20.666]); `cable_0_-1`(1壳/164tri, gap=2.8213m, center=[-22.5, 9.0, -18.5], size=[6.504, 0.155, 20.666]); `cable_2_-1`(1壳/164tri, gap=1.5615m, center=[-12.5, 9.0, -18.5], size=[6.504, 0.155, 20.666]); `cable_4_-1`(1壳/164tri, gap=1.5615m, center=[-2.5, 9.0, -18.5], size=[6.504, 0.155, 20.666]); `cable_6_-1`(1壳/164tri, gap=1.5615m, center=[7.5, 9.0, -18.5], size=[6.504, 0.155, 20.666]); `cable_8_-1`(1壳/164tri, gap=1.5615m, center=[17.5, 9.0, -18.5], size=[6.504, 0.155, 20.666])

#### reactor_tap  ·  P0=2 P1=0 P2=0  ·  landmark  ·  tris=8524 (gltf unique 8524, instanced 8524)
- 拓扑: preweld bnd=7712 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=102, 悬空岛=23, 共面=182对/0.06568m²; boxy=1.2% bevel=41.2% smoothFaces=84%; bbox z=[0.0,6.5822] ground=grounded
- runtime_patch: alignLaunchFurniture: leg_* extended to y=4.85/scale.y, tap_iron->tap_enamel material swaps
- **P0 `coplanar_overlap`** obj=`brace0_0_-1` loc=(-0.20, 0.57, 3.03) — 182 coplanar overlapping tri pairs, area=0.06568m², worst brace0_0_-1/brace0_1_1 area=0.00093m²
- **P0 `detached_component`** obj=`guardrail0+guardrail1+guardrail2+1` loc=(0.00, -0.00, 5.22) — 23 floating island(s) >0.02m from the main structure (P0 gap>0.05: 14, gap unknown: 0, max gap 0.2668); worst guardrail0+guardrail1+guardrail2+1 comps=4 tris=176 gap=0.2668m size=[1.445, 1.445, 0.045] at [0.0, -0.0, 5.22]; top objects [('cage0+cage2+cage3+1', 1), ('cage1', 1), ('conservator+drum+fin0+13', 1), ('guardrail0+guardrail1+guardrail2+1', 1), ('hanger', 1), ('key0', 1)]
- 悬空岛 Top: `guardrail0+guardrail1+guardrail2+1`(4壳/176tri, gap=0.2668m, center=[0.0, -0.0, 5.22], size=[1.445, 1.445, 0.045]); `yoke`(1壳/288tri, gap=0.2202m, center=[0.0, 0.0, 5.85], size=[1.95, 1.95, 0.095]); `cage0+cage2+cage3+1`(4壳/332tri, gap=0.1499m, center=[-0.144, 0.0, 5.85], size=[1.557, 1.844, 1.464]); `hanger`(1壳/220tri, gap=0.135m, center=[0.0, 0.0, 5.0], size=[0.275, 0.275, 0.9]); `cage1`(1壳/44tri, gap=0.1256m, center=[0.72, 0.0, 5.85], size=[0.404, 0.055, 1.464]); `shed0_2`(1壳/188tri, gap=0.0728m, center=[0.158, 0.29, 1.92], size=[0.23, 0.23, 0.05])
- 共面重叠 Top: 0.00093m²@(-0.205,0.575,3.029) brace0_0_-1×brace0_1_1[跨对象]; 0.00093m²@(-0.205,0.575,3.029) brace0_0_-1×brace0_1_1[跨对象]; 0.00093m²@(-0.205,0.575,3.863) brace0_1_-1×brace0_2_1[跨对象]; 0.00093m²@(-0.205,0.625,3.037) brace0_0_-1×brace0_1_1[跨对象]; 0.00093m²@(-0.205,0.625,3.037) brace0_0_-1×brace0_1_1[跨对象]

#### portable_generator  ·  P0=1 P1=4 P2=1  ·  cc0_hero  ·  tris=26358 (gltf unique 26419, instanced 26419)
- 拓扑: preweld bnd=19623 deg=1 → welded bnd=2967 (7.24%), nonman=75, wire=0, deg=1, loose=0, dupFace=0; comps=205, 悬空岛=1, 共面=36对/0.01174m²; boxy=15.2% bevel=24.9% smoothFaces=82%; bbox z=[0.0001,0.577] ground=grounded
- **P0 `coplanar_overlap`** obj=`portable_generator` loc=(0.17, -0.24, 0.36) — 36 coplanar overlapping tri pairs, area=0.01174m², worst portable_generator/portable_generator area=0.001702m²
- **P1 `boxy_hard_edges`** obj=`portable_generator` loc=- — 90° boxy edges=5785 (15.2% of 2-face edges), bevel-band=24.9%, smooth-face=82%; worst portable_generator
- **P1 `degenerate_faces`** obj=`portable_generator` loc=- — 1 faces area<1e-09m² in [('portable_generator', 1)]
- **P1 `detached_component`** obj=`portable_generator` loc=(0.24, 0.19, 0.19) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 0, gap unknown: 0, max gap 0.0232); worst portable_generator comps=1 tris=2 gap=0.0232m size=[0.149, 0.0, 0.183] at [0.236, 0.19, 0.186]; top objects [('portable_generator', 1)]
- **P1 `nonmanifold_edges`** obj=`portable_generator` loc=- — 75 edges with >2 faces in [('portable_generator', 75)]
- **P2 `open_shell_review`** obj=`portable_generator` loc=- — 4 double-sided open shell(s) (intentional thin/open tube likely; verify): [('portable_generator', 2939), ('portable_generator_dial', 16), ('portable_generator_switch', 8), ('portable_generator_toggle', 4)]
- 悬空岛 Top: `portable_generator`(1壳/2tri, gap=0.0232m, center=[0.236, 0.19, 0.186], size=[0.149, 0.0, 0.183])
- 共面重叠 Top: 0.001702m²@(0.169,-0.239,0.36) portable_generator×portable_generator; 0.001702m²@(0.169,-0.239,0.36) portable_generator×portable_generator; 0.001407m²@(0.093,-0.234,0.36) portable_generator×portable_generator; 0.001407m²@(0.093,-0.234,0.36) portable_generator×portable_generator; 0.00121m²@(0.145,-0.234,0.36) portable_generator×portable_generator

#### gantry_service  ·  P0=1 P1=3 P2=0  ·  landmark  ·  tris=33620 (gltf unique 33712, instanced 33712)
- 拓扑: preweld bnd=59554 deg=0 → welded bnd=0 (0.00%), nonman=40, wire=0, deg=0, loose=0, dupFace=0; comps=1159, 悬空岛=38, 共面=166对/0.00495m²; boxy=34.3% bevel=24.1% smoothFaces=3%; bbox z=[0.0,12.57] ground=grounded
- **P0 `detached_component`** obj=`gantry_service` loc=(-4.80, 0.00, 6.93) — 38 floating island(s) >0.02m from the main structure (P0 gap>0.05: 37, gap unknown: 0, max gap 1.0668); worst gantry_service comps=4 tris=196 gap=1.0668m size=[0.69, 0.394, 0.805] at [-4.8, 0.0, 6.927]; top objects [('gantry_service', 38)]
- **P1 `boxy_hard_edges`** obj=`gantry_service` loc=- — 90° boxy edges=17274 (34.3% of 2-face edges), bevel-band=24.1%, smooth-face=3%; worst gantry_service
- **P1 `coplanar_overlap`** obj=`gantry_service` loc=(-0.00, -1.87, 5.80) — 166 coplanar overlapping tri pairs, area=0.00495m², worst gantry_service/gantry_service area=4.2e-05m²
- **P1 `nonmanifold_edges`** obj=`gantry_service` loc=- — 40 edges with >2 faces in [('gantry_service', 40)]
- 悬空岛 Top: `gantry_service`(4壳/196tri, gap=1.0668m, center=[-4.8, 0.0, 6.927], size=[0.69, 0.394, 0.805]); `gantry_service`(4壳/196tri, gap=1.0572m, center=[4.8, 0.0, 6.927], size=[0.69, 0.394, 0.805]); `gantry_service`(4壳/196tri, gap=0.5679m, center=[-2.4, 0.0, 6.927], size=[0.69, 0.394, 0.805]); `gantry_service`(4壳/196tri, gap=0.5679m, center=[2.4, 0.0, 6.927], size=[0.69, 0.394, 0.805]); `gantry_service`(8壳/160tri, gap=0.2221m, center=[0.0, 1.85, 5.91], size=[11.507, 0.078, 0.39]); `gantry_service`(8壳/160tri, gap=0.2221m, center=[0.0, -1.85, 5.91], size=[11.507, 0.078, 0.39])
- 共面重叠 Top: 4.2e-05m²@(-0.0,-1.869,5.801) gantry_service×gantry_service; 4.2e-05m²@(-0.0,-1.869,5.801) gantry_service×gantry_service; 4.2e-05m²@(0.0,-1.831,5.801) gantry_service×gantry_service; 4.2e-05m²@(0.0,-1.831,5.801) gantry_service×gantry_service; 4.2e-05m²@(0.0,-1.531,5.801) gantry_service×gantry_service

#### overhead_crane  ·  P0=1 P1=3 P2=0  ·  cc0_hero  ·  tris=22780 (gltf unique 22780, instanced 22780)
- 拓扑: preweld bnd=17172 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=777, 悬空岛=5, 共面=56对/0.02885m²; boxy=28.4% bevel=26.3% smoothFaces=75%; bbox z=[-3.91,1.22] ground=sunk
- **P0 `coplanar_overlap`** obj=`crane_crane_steel` loc=(-0.93, 0.06, -2.79) — 56 coplanar overlapping tri pairs, area=0.02885m², worst crane_crane_steel/crane_crane_steel area=0.00291m²
- **P1 `boxy_hard_edges`** obj=`crane_crane_steel` loc=- — 90° boxy edges=9694 (28.4% of 2-face edges), bevel-band=26.3%, smooth-face=75%; worst crane_crane_steel
- **P1 `detached_component`** obj=`crane_crane_steel` loc=(0.00, -1.56, 0.60) — 5 floating island(s) >0.02m from the main structure (P0 gap>0.05: 0, gap unknown: 0, max gap 0.032); worst crane_crane_steel comps=1 tris=28 gap=0.032m size=[9.7, 0.032, 0.032] at [0.0, -1.56, 0.6]; top objects [('crane_overhead_crane', 4), ('crane_crane_steel', 1)]
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-3.91m (depth 3.91m)
- INFO `text_texture_present`: text-like textures: [('crane_decal', 512, 128)]; materials=['crane_decal', 'crane_hazard'] (cmap/ink check owned by sign/text owners)
- 悬空岛 Top: `crane_crane_steel`(1壳/28tri, gap=0.032m, center=[0.0, -1.56, 0.6], size=[9.7, 0.032, 0.032]); `crane_overhead_crane`(1壳/12tri, gap=0.025m, center=[-5.71, -0.55, 0.55], size=[0.98, 0.08, 0.1]); `crane_overhead_crane`(1壳/12tri, gap=0.025m, center=[-5.71, 0.55, 0.55], size=[0.98, 0.08, 0.1]); `crane_overhead_crane`(1壳/12tri, gap=0.025m, center=[5.71, -0.55, 0.55], size=[0.98, 0.08, 0.1]); `crane_overhead_crane`(1壳/12tri, gap=0.025m, center=[5.71, 0.55, 0.55], size=[0.98, 0.08, 0.1])
- 共面重叠 Top: 0.00291m²@(-0.928,0.055,-2.794) crane_crane_steel×crane_crane_steel; 0.002433m²@(-1.002,-0.055,-2.802) crane_crane_steel×crane_crane_steel; 0.002433m²@(-1.002,-0.055,-2.802) crane_crane_steel×crane_crane_steel; 0.002055m²@(-0.908,-0.055,-2.772) crane_crane_steel×crane_crane_steel; 0.001872m²@(-0.972,0.055,-2.762) crane_crane_steel×crane_crane_steel

#### astronaut  ·  P0=1 P1=2 P2=0  ·  npc  ·  tris=11314 (gltf unique 11428, instanced 11428)
- 拓扑: preweld bnd=13822 deg=111 → welded bnd=0 (0.00%), nonman=2, wire=0, deg=2, loose=0, dupFace=0; comps=104, 悬空岛=0, 共面=24对/0.02378m²; boxy=8.0% bevel=35.5% smoothFaces=68%; bbox z=[0.001,1.8914] ground=grounded
- **P0 `coplanar_overlap`** obj=`forearm_-1` loc=(-0.35, -0.10, 0.91) — 24 coplanar overlapping tri pairs, area=0.02378m², worst forearm_-1/glove_cuff_-1 area=0.003713m²
- **P1 `degenerate_faces`** obj=`mitten_1` loc=- — 2 faces area<1e-09m² in [('mitten_1', 1), ('sole_-1', 1)]
- **P1 `nonmanifold_edges`** obj=`boot_collar_-1` loc=- — 2 edges with >2 faces in [('boot_collar_-1', 1), ('boot_collar_1', 1)]
- 共面重叠 Top: 0.003713m²@(-0.351,-0.103,0.914) forearm_-1×glove_cuff_-1[跨对象]; 0.003713m²@(-0.351,-0.103,0.914) forearm_-1×glove_cuff_-1[跨对象]; 0.003713m²@(0.333,-0.112,0.914) forearm_1×glove_cuff_1[跨对象]; 0.003713m²@(0.333,-0.112,0.914) forearm_1×glove_cuff_1[跨对象]; 0.001348m²@(0.358,-0.083,0.908) forearm_1×glove_cuff_1[跨对象]

#### gate  ·  P0=1 P1=2 P2=0  ·  prop_kit  ·  tris=252 (gltf unique 252, instanced 252)
- 拓扑: preweld bnd=248 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=7, 悬空岛=3, 共面=0对/0.0m²; boxy=18.0% bevel=42.3% smoothFaces=63%; bbox z=[0.0,7.6] ground=grounded
- **P0 `detached_component`** obj=`neon2` loc=(0.00, 0.40, 6.80) — 3 floating island(s) >0.02m from the main structure (P0 gap>0.05: 3, gap unknown: 0, max gap 0.2652); worst neon2 comps=1 tris=12 gap=0.2652m size=[4.35, 0.075, 0.075] at [0.0, 0.4, 6.8]; top objects [('neon', 1), ('neon2', 1), ('top', 1)]
- **P1 `boxy_hard_edges`** obj=`neon` loc=- — 90° boxy edges=68 (18.0% of 2-face edges), bevel-band=42.3%, smooth-face=63%; worst neon
- **P1 `low_tri_density`** obj=`-` loc=- — only 252 tris for bbox [8.8, 0.875, 7.6]m (blocky silhouette risk)
- 悬空岛 Top: `neon2`(1壳/12tri, gap=0.2652m, center=[0.0, 0.4, 6.8], size=[4.35, 0.075, 0.075]); `top`(1壳/12tri, gap=0.2325m, center=[0.0, 0.0, 7.2], size=[4.35, 0.35, 0.35]); `neon`(1壳/12tri, gap=0.1875m, center=[0.0, -0.4, 7.2], size=[4.35, 0.075, 0.075])

#### hazard_sign  ·  P0=1 P1=2 P2=0  ·  small_prop  ·  tris=2548 (gltf unique 2548, instanced 2548)
- 拓扑: preweld bnd=2520 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=39, 悬空岛=1, 共面=2对/2e-05m²; boxy=2.5% bevel=41.1% smoothFaces=83%; bbox z=[-0.24,2.2316] ground=sunk
- **P0 `detached_component`** obj=`visor` loc=(0.00, 0.18, 2.19) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.1464); worst visor comps=1 tris=44 gap=0.1464m size=[2.24, 0.248, 0.093] at [0.0, 0.185, 2.185]; top objects [('visor', 1)]
- **P1 `coplanar_overlap`** obj=`rib.002` loc=(-0.71, 0.00, 0.08) — 2 coplanar overlapping tri pairs, area=2e-05m², worst rib.002/rib.003 area=1.1e-05m²
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.24m (depth 0.24m)
- INFO `text_texture_present`: text-like textures: [('hazard_face_nrm', 800, 400), ('hazard_face_col', 800, 400), ('hazard_face_rgh', 800, 400)]; materials=['hazard_face', 'light_sign_reflector'] (cmap/ink check owned by sign/text owners)
- 悬空岛 Top: `visor`(1壳/44tri, gap=0.1464m, center=[0.0, 0.185, 2.185], size=[2.24, 0.248, 0.093])
- 共面重叠 Top: 1.1e-05m²@(-0.707,0.0,0.078) rib.002×rib.003[跨对象]; 1.1e-05m²@(-0.707,0.0,0.078) rib.002×rib.003[跨对象]

#### sol_truck  ·  P0=1 P1=2 P2=0  ·  vehicle  ·  tris=66396 (gltf unique 32720, instanced 67700)
- 拓扑: preweld bnd=108648 deg=1146 → welded bnd=0 (0.00%), nonman=1280, wire=0, deg=0, loose=0, dupFace=0; comps=1047, 悬空岛=0, 共面=1726对/0.5696m²; boxy=17.1% bevel=30.9% smoothFaces=6%; bbox z=[0.0014,1.937] ground=grounded
- **P0 `coplanar_overlap`** obj=`T8_shell` loc=(0.94, -2.13, 0.76) — 1726 coplanar overlapping tri pairs, area=0.5696m², worst T8_shell/T8_shell area=0.008738m²
- **P1 `boxy_hard_edges`** obj=`T8_shell` loc=- — 90° boxy edges=16556 (17.1% of 2-face edges), bevel-band=30.9%, smooth-face=6%; worst T8_shell
- **P1 `nonmanifold_edges`** obj=`T8_tread_0` loc=- — 1280 edges with >2 faces in [('T8_tread_0', 288), ('T8_tread_1', 288), ('T8_tread_2', 288), ('T8_tread_3', 288), ('T8_shell', 128)]
- 共面重叠 Top: 0.008738m²@(0.942,-2.134,0.757) T8_shell×T8_shell; 0.008738m²@(0.942,-2.134,0.757) T8_shell×T8_shell; 0.008738m²@(0.957,-2.097,0.742) T8_shell×T8_shell; 0.008738m²@(0.957,-2.097,0.742) T8_shell×T8_shell; 0.00843m²@(0.942,-1.862,1.097) T8_shell×T8_shell

#### solar_array  ·  P0=1 P1=2 P2=0  ·  prop_kit  ·  tris=288 (gltf unique 288, instanced 288)
- 拓扑: preweld bnd=436 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=15, 悬空岛=12, 共面=0对/0.0m²; boxy=41.7% bevel=20.8% smoothFaces=29%; bbox z=[-0.005,3.5932] ground=grounded
- **P0 `detached_component`** obj=`edge_light` loc=(0.00, -4.90, 1.75) — 12 floating island(s) >0.02m from the main structure (P0 gap>0.05: 12, gap unknown: 0, max gap 1.7918); worst edge_light comps=1 tris=12 gap=1.7918m size=[1.7, 0.04, 0.04] at [0.0, -4.9, 1.75]; top objects [('edge_light', 1), ('edge_light.001', 1), ('grid', 1), ('grid.001', 1), ('grid.002', 1), ('grid.003', 1)]
- **P1 `boxy_hard_edges`** obj=`edge_light` loc=- — 90° boxy edges=180 (41.7% of 2-face edges), bevel-band=20.8%, smooth-face=29%; worst edge_light
- **P1 `low_tri_density`** obj=`-` loc=- — only 288 tris for bbox [1.725, 9.84, 3.5982]m (blocky silhouette risk)
- 悬空岛 Top: `edge_light`(1壳/12tri, gap=1.7918m, center=[0.0, -4.9, 1.75], size=[1.7, 0.04, 0.04]); `edge_light.001`(1壳/12tri, gap=1.7918m, center=[0.0, 4.9, 1.75], size=[1.7, 0.04, 0.04]); `panel`(1壳/12tri, gap=1.085m, center=[0.0, -2.7, 2.55], size=[1.7, 2.237, 1.429]); `panel.001`(1壳/12tri, gap=1.085m, center=[0.0, 2.7, 2.55], size=[1.7, 2.237, 1.429]); `grid`(1壳/12tri, gap=0.59m, center=[0.0, -2.7, 3.557], size=[1.725, 0.058, 0.073]); `grid.003`(1壳/12tri, gap=0.59m, center=[0.0, -2.7, 1.57], size=[1.725, 0.058, 0.073])

#### comm_dish  ·  P0=1 P1=1 P2=1  ·  small_prop  ·  tris=208 (gltf unique 208, instanced 208)
- 拓扑: preweld bnd=230 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=5, 悬空岛=1, 共面=0对/0.0m²; boxy=14.1% bevel=34.6% smoothFaces=63%; bbox z=[-0.025,6.8775] ground=grounded
- **P0 `detached_component`** obj=`feed_tip` loc=(0.00, 2.20, 5.50) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.5824); worst feed_tip comps=1 tris=80 gap=0.5824m size=[0.44, 0.44, 0.44] at [0.0, 2.2, 5.5]; top objects [('feed_tip', 1)]
- **P1 `low_tri_density`** obj=`-` loc=- — only 208 tris for bbox [5.8496, 3.8465, 6.9025]m (blocky silhouette risk)
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=44 (14.1%), bevel-band=34.6%
- 悬空岛 Top: `feed_tip`(1壳/80tri, gap=0.5824m, center=[0.0, 2.2, 5.5], size=[0.44, 0.44, 0.44])

#### crew_rover  ·  P0=1 P1=1 P2=1  ·  vehicle  ·  tris=36106 (gltf unique 36106, instanced 36106)
- 拓扑: preweld bnd=44596 deg=0 → welded bnd=0 (0.00%), nonman=4, wire=0, deg=0, loose=0, dupFace=0; comps=311, 悬空岛=10, 共面=0对/0.0m²; boxy=9.0% bevel=16.9% smoothFaces=40%; bbox z=[-0.0198,3.4838] ground=grounded
- **P0 `detached_component`** obj=`whip` loc=(1.05, -0.30, 3.12) — 10 floating island(s) >0.02m from the main structure (P0 gap>0.05: 3, gap unknown: 0, max gap 0.2902); worst whip comps=1 tris=28 gap=0.2902m size=[0.171, 0.018, 0.728] at [1.05, -0.3, 3.12]; top objects [('hazard_bar', 1), ('ladder_rail_y-0.17+ladder_rail_y0.17+rung1', 1), ('rung0', 1), ('rung2', 1), ('rung3', 1), ('wh-1.45_n_cleat6', 1)]
- **P1 `nonmanifold_edges`** obj=`rib_x-0.42` loc=- — 4 edges with >2 faces in [('rib_x-0.42', 1), ('rib_x-1.16', 1), ('rib_x0.34', 1), ('rib_x1.08', 1)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=4850 (9.0%), bevel-band=16.9%
- INFO `text_texture_present`: text-like textures: []; materials=['crew_hazard'] (cmap/ink check owned by sign/text owners)
- 悬空岛 Top: `whip`(1壳/28tri, gap=0.2902m, center=[1.05, -0.3, 3.12], size=[0.171, 0.018, 0.728]); `rung3`(1壳/44tri, gap=0.1354m, center=[-2.005, 0.0, 1.76], size=[0.05, 0.36, 0.042]); `hazard_bar`(1壳/44tri, gap=0.0925m, center=[1.95, 0.0, 1.44], size=[0.06, 0.52, 0.15]); `rung0`(1壳/44tri, gap=0.0475m, center=[-1.87, 0.0, 0.86], size=[0.05, 0.36, 0.042]); `rung2`(1壳/44tri, gap=0.044m, center=[-1.96, 0.0, 1.46], size=[0.05, 0.36, 0.042]); `ladder_rail_y-0.17+ladder_rail_y0.17+rung1`(3壳/116tri, gap=0.0435m, center=[-1.89, 0.0, 1.32], size=[0.267, 0.384, 1.429])

#### hab_link  ·  P0=1 P1=1 P2=1  ·  prop_kit  ·  tris=7124 (gltf unique 7124, instanced 7124)
- 拓扑: preweld bnd=8212 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=68, 悬空岛=1, 共面=64对/0.09173m²; boxy=11.3% bevel=24.1% smoothFaces=59%; bbox z=[0.0,3.2] ground=grounded
- **P0 `coplanar_overlap`** obj=`collar.001` loc=(0.76, 2.80, 1.05) — 64 coplanar overlapping tri pairs, area=0.09173m², worst collar.001/shell area=0.005453m²
- **P1 `detached_component`** obj=`foil_band` loc=(0.00, 0.00, 1.75) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 0, gap unknown: 0, max gap 0.0379); worst foil_band comps=1 tris=332 gap=0.0379m size=[2.2, 0.55, 2.2] at [0.0, 0.0, 1.75]; top objects [('foil_band', 1)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=1208 (11.3%), bevel-band=24.1%
- 悬空岛 Top: `foil_band`(1壳/332tri, gap=0.0379m, center=[0.0, 0.0, 1.75], size=[2.2, 0.55, 2.2])
- 共面重叠 Top: 0.005453m²@(0.758,2.8,1.047) collar.001×shell[跨对象]; 0.004832m²@(1.031,2.8,1.751) collar.001×shell[跨对象]; 0.003547m²@(-1.02,-2.8,1.865) collar×shell[跨对象]; 0.003547m²@(-1.02,-2.8,1.865) collar×shell[跨对象]; 0.002812m²@(-0.387,2.8,2.733) collar.001×shell[跨对象]

#### flag_mast  ·  P0=1 P1=1 P2=0  ·  small_prop  ·  tris=4850 (gltf unique 4946, instanced 4946)
- 拓扑: preweld bnd=4484 deg=92 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=52, 悬空岛=1, 共面=0对/0.0m²; boxy=7.6% bevel=29.0% smoothFaces=69%; bbox z=[-0.08,7.84] ground=sunk
- **P0 `detached_component`** obj=`finial+shoulder+spike` loc=(0.00, 0.00, 7.53) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.0511); worst finial+shoulder+spike comps=3 tris=960 gap=0.0511m size=[0.232, 0.232, 0.615] at [0.0, 0.0, 7.532]; top objects [('finial+shoulder+spike', 1)]
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.08m (depth 0.08m)
- 悬空岛 Top: `finial+shoulder+spike`(3壳/960tri, gap=0.0511m, center=[0.0, 0.0, 7.532], size=[0.232, 0.232, 0.615])

#### optimus_bot  ·  P0=1 P1=1 P2=0  ·  npc  ·  tris=10876 (gltf unique 10988, instanced 10988)
- 拓扑: preweld bnd=13506 deg=110 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=61, 悬空岛=2, 共面=14对/0.01318m²; boxy=4.1% bevel=30.6% smoothFaces=71%; bbox z=[0.001,1.661] ground=grounded
- **P0 `coplanar_overlap`** obj=`chest` loc=(0.14, -0.07, 1.33) — 14 coplanar overlapping tri pairs, area=0.01318m², worst chest/torso_frame area=0.001966m²
- **P1 `detached_component`** obj=`arm_r_elbow+arm_r_finger0+arm_r_finger1+13` loc=(0.43, -0.05, 1.17) — 2 floating island(s) >0.02m from the main structure (P0 gap>0.05: 0, gap unknown: 0, max gap 0.0301); worst arm_r_elbow+arm_r_finger0+arm_r_finger1+13 comps=16 tris=2516 gap=0.0301m size=[0.562, 0.382, 0.499] at [0.432, -0.054, 1.168]; top objects [('arm_r_elbow+arm_r_finger0+arm_r_finger1+13', 1), ('pack_latch', 1)]
- 悬空岛 Top: `arm_r_elbow+arm_r_finger0+arm_r_finger1+13`(16壳/2516tri, gap=0.0301m, center=[0.432, -0.054, 1.168], size=[0.562, 0.382, 0.499]); `pack_latch`(1壳/28tri, gap=0.021m, center=[-0.1, -0.183, 1.4], size=[0.081, 0.054, 0.092])
- 共面重叠 Top: 0.001966m²@(0.145,-0.066,1.329) chest×torso_frame[跨对象]; 0.001966m²@(0.145,-0.066,1.329) chest×torso_frame[跨对象]; 0.001957m²@(-0.134,0.086,1.274) chest×torso_frame[跨对象]; 0.001957m²@(-0.134,0.086,1.274) chest×torso_frame[跨对象]; 0.001403m²@(0.165,-0.028,1.329) chest×torso_frame[跨对象]

#### rim_rock  ·  P0=1 P1=1 P2=0  ·  small_prop  ·  tris=9196 (gltf unique 9396, instanced 9396)
- 拓扑: preweld bnd=18546 deg=1 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=6, 悬空岛=0, 共面=6对/0.14087m²; boxy=6.3% bevel=29.3% smoothFaces=69%; bbox z=[-0.18,4.5942] ground=sunk
- **P0 `coplanar_overlap`** obj=`ledge` loc=(-1.65, -0.61, 0.15) — 6 coplanar overlapping tri pairs, area=0.14087m², worst ledge/shard area=0.041789m²
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.18m (depth 0.18m)
- 共面重叠 Top: 0.041789m²@(-1.645,-0.61,0.149) ledge×shard[跨对象]; 0.041789m²@(-1.645,-0.61,0.149) ledge×shard[跨对象]; 0.025m²@(0.564,-0.0,4.002) mega×shard[跨对象]; 0.025m²@(0.564,-0.0,4.002) mega×shard[跨对象]; 0.003644m²@(-1.638,-0.625,0.306) ledge×shard[跨对象]

#### sol_rover  ·  P0=1 P1=1 P2=0  ·  vehicle  ·  tris=51852 (gltf unique 31816, instanced 51956)
- 拓扑: preweld bnd=83352 deg=104 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=791, 悬空岛=0, 共面=660对/0.10445m²; boxy=18.2% bevel=35.3% smoothFaces=13%; bbox z=[0.0036,2.69] ground=grounded
- **P0 `coplanar_overlap`** obj=`sol_chassis` loc=(-0.86, -0.57, 0.64) — 660 coplanar overlapping tri pairs, area=0.10445m², worst sol_chassis/sol_chassis area=0.001199m²
- **P1 `boxy_hard_edges`** obj=`sol_chassis` loc=- — 90° boxy edges=14148 (18.2% of 2-face edges), bevel-band=35.3%, smooth-face=13%; worst sol_chassis
- 共面重叠 Top: 0.001199m²@(-0.86,-0.567,0.638) sol_chassis×sol_chassis; 0.001199m²@(-0.86,-0.567,0.638) sol_chassis×sol_chassis; 0.001199m²@(-0.86,0.533,0.638) sol_chassis×sol_chassis; 0.001199m²@(-0.86,0.533,0.638) sol_chassis×sol_chassis; 0.001199m²@(0.86,-0.567,0.65) sol_chassis×sol_chassis

#### crystal  ·  P0=1 P1=0 P2=2  ·  small_prop  ·  tris=798 (gltf unique 798, instanced 798)
- 拓扑: preweld bnd=1638 deg=0 → welded bnd=42 (3.45%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=7, 悬空岛=4, 共面=0对/0.0m²; boxy=2.1% bevel=47.1% smoothFaces=95%; bbox z=[0.0,1.9251] ground=grounded
- **P0 `detached_component`** obj=`crystal.001` loc=(-0.80, -0.44, 0.35) — 4 floating island(s) >0.02m from the main structure (P0 gap>0.05: 4, gap unknown: 0, max gap 0.3253); worst crystal.001 comps=1 tris=114 gap=0.3253m size=[0.538, 0.469, 0.564] at [-0.798, -0.436, 0.348]; top objects [('crystal.001', 4)]
- **P2 `low_tri_density_polish`** obj=`-` loc=- — 798 tris for bbox [2.109, 2.0194, 1.9251]m
- **P2 `open_shell_review`** obj=`crystal.001` loc=- — 1 double-sided open shell(s) (intentional thin/open tube likely; verify): [('crystal.001', 42)]
- 悬空岛 Top: `crystal.001`(1壳/114tri, gap=0.3253m, center=[-0.798, -0.436, 0.348], size=[0.538, 0.469, 0.564]); `crystal.001`(1壳/114tri, gap=0.2158m, center=[-0.135, -0.811, 0.236], size=[0.301, 0.252, 0.305]); `crystal.001`(1壳/114tri, gap=0.1543m, center=[0.703, 0.506, 0.272], size=[0.4, 0.393, 0.398]); `crystal.001`(1壳/114tri, gap=0.1012m, center=[-0.584, 0.579, 0.604], size=[0.643, 0.748, 1.054])

#### watch_deck  ·  P0=1 P1=0 P2=2  ·  landmark  ·  tris=39746 (gltf unique 39746, instanced 39746)
- 拓扑: preweld bnd=30776 deg=0 → welded bnd=392 (0.66%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=299, 悬空岛=88, 共面=0对/0.0m²; boxy=1.6% bevel=31.9% smoothFaces=80%; bbox z=[0.0,4.923] ground=grounded
- **P0 `detached_component`** obj=`divider_3.9_7` loc=(-2.59, -3.46, 1.82) — 88 floating island(s) >0.02m from the main structure (P0 gap>0.05: 80, gap unknown: 0, max gap 0.145); worst divider_3.9_7 comps=1 tris=44 gap=0.145m size=[0.362, 0.463, 0.24] at [-2.59, -3.458, 1.82]; top objects [('back_2.5_1+divider_2.5_2', 1), ('back_2.5_2+divider_2.5_3', 1), ('back_2.5_3', 1), ('back_3.9_0+cheek_3.9_0_-1+cheek_3.9_0_1+1', 1), ('back_3.9_1', 1), ('back_3.9_2', 1)]
- **P2 `low_res_texture`** obj=`-` loc=- — 3 images with max dimension <64px: [('deck_weave_nrm', 22, 22), ('deck_weave_col', 22, 22), ('deck_weave_rgh', 22, 22)]
- **P2 `open_shell_review`** obj=`tiers` loc=- — 5 double-sided open shell(s) (intentional thin/open tube likely; verify): [('tiers', 90), ('footrail_2.5', 62), ('footrail_3.9', 62), ('footrail_5.3', 62), ('footrail_6.6', 62)]
- 悬空岛 Top: `divider_3.9_7`(1壳/44tri, gap=0.145m, center=[-2.59, -3.458, 1.82], size=[0.362, 0.463, 0.24]); `divider_5.3_4`(1壳/44tri, gap=0.1391m, center=[0.949, -5.641, 2.06], size=[0.146, 0.556, 0.24]); `cheek_3.9_1_-1+cheek_3.9_1_1+divider_3.9_2+1`(4壳/240tri, gap=0.1368m, center=[2.071, -3.791, 1.565], size=[0.837, 0.795, 0.75]); `cheek_3.9_5_-1+cheek_3.9_5_1+divider_3.9_6+1`(4壳/240tri, gap=0.1368m, center=[-2.071, -3.791, 1.565], size=[0.837, 0.795, 0.75]); `back_3.9_4+divider_3.9_5`(2壳/152tri, gap=0.1352m, center=[-1.128, -4.232, 1.9], size=[0.626, 0.573, 0.425]); `divider_3.9_3`(1壳/44tri, gap=0.1352m, center=[0.919, -4.221, 1.82], size=[0.17, 0.552, 0.24])

#### cryo_tank  ·  P0=1 P1=0 P2=1  ·  landmark  ·  tris=37324 (gltf unique 37324, instanced 37324)
- 拓扑: preweld bnd=45876 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=487, 悬空岛=31, 共面=0对/0.0m²; boxy=10.7% bevel=39.4% smoothFaces=73%; bbox z=[0.0,10.21] ground=grounded
- **P0 `detached_component`** obj=`cryo_body` loc=(-0.08, 2.04, 5.66) — 31 floating island(s) >0.02m from the main structure (P0 gap>0.05: 15, gap unknown: 0, max gap 0.1664); worst cryo_body comps=4 tris=292 gap=0.1664m size=[0.264, 1.1, 1.439] at [-0.081, 2.04, 5.659]; top objects [('cryo_body', 31)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=5972 (10.7%), bevel-band=39.4%
- 悬空岛 Top: `cryo_body`(4壳/292tri, gap=0.1664m, center=[-0.081, 2.04, 5.659], size=[0.264, 1.1, 1.439]); `cryo_body`(1壳/44tri, gap=0.1386m, center=[-2.541, -2.4, 0.2], size=[0.38, 0.38, 0.1]); `cryo_body`(1壳/44tri, gap=0.1386m, center=[-2.541, 1.56, 0.2], size=[0.38, 0.38, 0.1]); `cryo_body`(2壳/152tri, gap=0.1072m, center=[2.479, 0.2, 8.98], size=[0.22, 0.28, 0.13]); `cryo_body`(1壳/36tri, gap=0.0986m, center=[0.84, 0.239, 9.509], size=[0.247, 0.177, 0.092]); `cryo_body`(1壳/36tri, gap=0.0986m, center=[-1.112, 0.048, 9.509], size=[0.243, 0.189, 0.092])

#### lamp  ·  P0=1 P1=0 P2=1  ·  small_prop  ·  tris=9104 (gltf unique 9104, instanced 9104)
- 拓扑: preweld bnd=12248 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=171, 悬空岛=4, 共面=0对/0.0m²; boxy=12.1% bevel=41.9% smoothFaces=59%; bbox z=[0.0,5.01] ground=grounded
- **P0 `detached_component`** obj=`lamp_shell` loc=(-0.11, -0.20, 4.16) — 4 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.0579); worst lamp_shell comps=1 tris=212 gap=0.0579m size=[0.148, 0.15, 0.26] at [-0.114, -0.2, 4.16]; top objects [('lamp_shell', 4)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=1648 (12.1%), bevel-band=41.9%
- 悬空岛 Top: `lamp_shell`(1壳/212tri, gap=0.0579m, center=[-0.114, -0.2, 4.16], size=[0.148, 0.15, 0.26]); `lamp_shell`(5壳/124tri, gap=0.0488m, center=[0.186, -0.24, 4.63], size=[0.291, 0.24, 0.12]); `lamp_shell`(1壳/28tri, gap=0.0327m, center=[0.186, -0.3, 4.56], size=[0.02, 0.195, 0.087]); `lamp_shell`(29壳/1344tri, gap=0.0225m, center=[0.413, 0.0, 4.626], size=[1.205, 0.605, 0.767])

#### teleport_pad  ·  P0=1 P1=0 P2=1  ·  small_prop  ·  tris=8470 (gltf unique 8660, instanced 8660)
- 拓扑: preweld bnd=7818 deg=0 → welded bnd=18 (0.14%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=123, 悬空岛=24, 共面=0对/0.0m²; boxy=7.2% bevel=42.2% smoothFaces=70%; bbox z=[0.0,1.175] ground=grounded
- **P0 `detached_component`** obj=`toothglow` loc=(-1.82, 0.36, 0.40) — 24 floating island(s) >0.02m from the main structure (P0 gap>0.05: 2, gap unknown: 0, max gap 0.0519); worst toothglow comps=1 tris=36 gap=0.0519m size=[0.072, 0.076, 0.06] at [-1.824, 0.363, 0.4]; top objects [('toothglow', 16), ('deckbolt', 8)]
- **P2 `open_shell_review`** obj=`bowl` loc=- — 2 double-sided open shell(s) (intentional thin/open tube likely; verify): [('bowl', 9), ('deck', 9)]
- 悬空岛 Top: `toothglow`(1壳/36tri, gap=0.0519m, center=[-1.824, 0.363, 0.4], size=[0.072, 0.076, 0.06]); `toothglow`(1壳/36tri, gap=0.0519m, center=[-1.824, -0.363, 0.4], size=[0.072, 0.076, 0.06]); `toothglow`(1壳/36tri, gap=0.0371m, center=[-1.547, -1.033, 0.4], size=[0.072, 0.076, 0.06]); `toothglow`(1壳/36tri, gap=0.0371m, center=[-1.547, 1.033, 0.4], size=[0.072, 0.076, 0.06]); `toothglow`(1壳/36tri, gap=0.0285m, center=[-1.033, 1.547, 0.4], size=[0.072, 0.076, 0.06]); `toothglow`(1壳/36tri, gap=0.0285m, center=[-1.033, -1.547, 0.4], size=[0.072, 0.076, 0.06])

#### arch  ·  P0=1 P1=0 P2=0  ·  prop_kit  ·  tris=49212 (gltf unique 49220, instanced 49220)
- 拓扑: preweld bnd=28110 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=448, 悬空岛=5, 共面=0对/0.0m²; boxy=6.5% bevel=35.1% smoothFaces=76%; bbox z=[0.0,5.225] ground=grounded
- **P0 `detached_component`** obj=`mastarm_0` loc=(0.00, 0.16, 4.36) — 5 floating island(s) >0.02m from the main structure (P0 gap>0.05: 4, gap unknown: 0, max gap 0.1261); worst mastarm_0 comps=1 tris=92 gap=0.1261m size=[0.34, 0.033, 0.033] at [0.0, 0.16, 4.36]; top objects [('mastarm_0', 1), ('mastarm_1', 1), ('mastarm_2', 1), ('rail_top+railpost_0+railpost_1+7', 1), ('signback_1+signrail_b_1+signrail_t_1+4', 1)]
- 悬空岛 Top: `mastarm_0`(1壳/92tri, gap=0.1261m, center=[0.0, 0.16, 4.36], size=[0.34, 0.033, 0.033]); `mastarm_1`(1壳/92tri, gap=0.1261m, center=[0.0, 0.16, 4.52], size=[0.34, 0.033, 0.033]); `mastarm_2`(1壳/92tri, gap=0.1261m, center=[0.0, 0.16, 4.68], size=[0.34, 0.033, 0.033]); `signback_1+signrail_b_1+signrail_t_1+4`(35壳/19624tri, gap=0.1209m, center=[0.0, 0.453, 3.72], size=[4.86, 0.095, 0.705]); `rail_top+railpost_0+railpost_1+7`(10壳/200tri, gap=0.0224m, center=[0.0, -0.16, 4.139], size=[7.1, 0.047, 0.169])

#### beacon_kit  ·  P0=1 P1=0 P2=0  ·  small_prop  ·  tris=7644 (gltf unique 7804, instanced 7804)
- 拓扑: preweld bnd=4968 deg=160 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=30, 悬空岛=1, 共面=0对/0.0m²; boxy=0.0% bevel=18.8% smoothFaces=89%; bbox z=[0.0,0.504] ground=grounded
- **P0 `detached_component`** obj=`hood+hood_struts+lens` loc=(0.00, 0.00, 0.45) — 1 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.1711); worst hood+hood_struts+lens comps=7 tris=2180 gap=0.1711m size=[0.465, 0.465, 0.105] at [0.0, 0.0, 0.451]; top objects [('hood+hood_struts+lens', 1)]
- 悬空岛 Top: `hood+hood_struts+lens`(7壳/2180tri, gap=0.1711m, center=[0.0, 0.0, 0.451], size=[0.465, 0.465, 0.105])

#### drone  ·  P0=1 P1=0 P2=0  ·  vehicle  ·  tris=5084 (gltf unique 5276, instanced 5276)
- 拓扑: preweld bnd=2744 deg=192 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=34, 悬空岛=13, 共面=0对/0.0m²; boxy=2.3% bevel=28.7% smoothFaces=97%; bbox z=[-0.8831,0.8831] ground=origin_centered
- **P0 `detached_component`** obj=`led_0+motor_0+rotor_0` loc=(0.70, 0.15, 0.70) — 13 floating island(s) >0.02m from the main structure (P0 gap>0.05: 9, gap unknown: 0, max gap 0.1596); worst led_0+motor_0+rotor_0 comps=3 tris=488 gap=0.1596m size=[0.9, 0.9, 0.12] at [0.7, 0.15, 0.7]; top objects [('arm_2', 1), ('foot_0', 1), ('foot_1', 1), ('foot_2', 1), ('foot_3', 1), ('led_0+motor_0+rotor_0', 1)]
- 悬空岛 Top: `led_0+motor_0+rotor_0`(3壳/488tri, gap=0.1596m, center=[0.7, 0.15, 0.7], size=[0.9, 0.9, 0.12]); `led_2+motor_2+rotor_2`(3壳/488tri, gap=0.1596m, center=[0.7, 0.15, -0.7], size=[0.9, 0.9, 0.12]); `led_3+motor_3+rotor_3`(3壳/488tri, gap=0.1261m, center=[-0.7, 0.15, -0.7], size=[0.9, 0.9, 0.12]); `led_1+motor_1+rotor_1`(3壳/488tri, gap=0.1253m, center=[-0.7, 0.15, 0.7], size=[0.9, 0.9, 0.12]); `arm_2`(1壳/108tri, gap=0.125m, center=[0.35, 0.0, -0.35], size=[1.066, 0.08, 1.066]); `leg_0`(1壳/164tri, gap=0.075m, center=[0.35, -0.2, 0.35], size=[0.069, 0.078, 0.3])

#### roadster  ·  P0=1 P1=0 P2=0  ·  vehicle  ·  tris=10860 (gltf unique 10892, instanced 10892)
- 拓扑: preweld bnd=12750 deg=32 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=72, 悬空岛=6, 共面=0对/0.0m²; boxy=2.5% bevel=29.8% smoothFaces=56%; bbox z=[0.0,1.595] ground=grounded
- **P0 `detached_component`** obj=`mirror_stay_x-0.98+mirror_x-0.98` loc=(-0.95, -0.42, 0.96) — 6 floating island(s) >0.02m from the main structure (P0 gap>0.05: 3, gap unknown: 0, max gap 0.1308); worst mirror_stay_x-0.98+mirror_x-0.98 comps=2 tris=136 gap=0.1308m size=[0.219, 0.1, 0.09] at [-0.951, -0.42, 0.96]; top objects [('headlamp_x-0.62', 1), ('mirror_stay_x-0.98+mirror_x-0.98', 1), ('mirror_stay_x0.98+mirror_x0.98', 1), ('splitter', 1), ('star_helm+star_visor', 1), ('tail_x-0.62', 1)]
- 悬空岛 Top: `mirror_stay_x-0.98+mirror_x-0.98`(2壳/136tri, gap=0.1308m, center=[-0.951, -0.42, 0.96], size=[0.219, 0.1, 0.09]); `mirror_stay_x0.98+mirror_x0.98`(2壳/136tri, gap=0.1308m, center=[0.951, -0.42, 0.96], size=[0.219, 0.1, 0.09]); `splitter`(1壳/44tri, gap=0.0964m, center=[0.0, -2.3, 0.24], size=[1.42, 0.3, 0.05]); `star_helm+star_visor`(2壳/968tri, gap=0.0283m, center=[0.42, 0.05, 1.44], size=[0.307, 0.31, 0.31]); `headlamp_x-0.62`(1壳/108tri, gap=0.0058m, center=[-0.62, -2.24, 0.6], size=[0.3, 0.1, 0.13]); `tail_x-0.62`(1壳/108tri, gap=0.0042m, center=[-0.62, 2.26, 0.68], size=[0.34, 0.08, 0.11])

#### spaceport_gate  ·  P0=1 P1=0 P2=0  ·  landmark  ·  tris=15660 (gltf unique 15660, instanced 15660)
- 拓扑: preweld bnd=16632 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=191, 悬空岛=31, 共面=0对/0.0m²; boxy=5.8% bevel=35.6% smoothFaces=75%; bbox z=[0.0,16.48] ground=grounded
- **P0 `detached_component`** obj=`rung-1_4` loc=(-9.72, 1.30, 5.08) — 31 floating island(s) >0.02m from the main structure (P0 gap>0.05: 26, gap unknown: 0, max gap 0.1842); worst rung-1_4 comps=1 tris=44 gap=0.1842m size=[0.05, 0.34, 0.045] at [-9.72, 1.3, 5.08]; top objects [('antenna', 1), ('bolt-1_0_-1-1+bolt-1_0_-11+bolt-1_0_1-1+2', 1), ('bolt1_0_-1-1+bolt1_0_-11+bolt1_0_1-1+2', 1), ('chan_brk1_1', 1), ('chan_brk1_2', 1), ('chevron-1_1', 1)]
- INFO `text_texture_present`: text-like textures: [('gate_metal_nrm', 512, 512), ('gate_metal_col', 512, 512), ('gate_metal_rgh', 512, 512), ('gate_dark_nrm', 360, 360), ('gate_dark_col', 360, 360), ('gate_dark_rgh', 360, 360), ('gate_cast_nrm', 496, 496), ('gate_cast_col', 496, 496), ('gate_cast_rgh', 496, 496)]; materials=['gate_metal', 'gate_dark', 'light_gate_channel', 'gate_hazard', 'gate_cast', 'light_gate_flood', 'gate_rubber', 'gate_panel'] (cmap/ink check owned by sign/text owners)
- 悬空岛 Top: `rung-1_4`(1壳/44tri, gap=0.1842m, center=[-9.72, 1.3, 5.08], size=[0.05, 0.34, 0.045]); `rung-1_5`(1壳/44tri, gap=0.1842m, center=[-9.72, 1.3, 6.03], size=[0.05, 0.34, 0.045]); `rung-1_6`(1壳/44tri, gap=0.1842m, center=[-9.72, 1.3, 6.98], size=[0.05, 0.34, 0.045]); `rung-1_7`(1壳/44tri, gap=0.1842m, center=[-9.72, 1.3, 7.93], size=[0.05, 0.34, 0.045]); `rung1_4`(1壳/44tri, gap=0.1813m, center=[9.72, 1.3, 5.08], size=[0.05, 0.34, 0.045]); `rung1_5`(1壳/44tri, gap=0.1813m, center=[9.72, 1.3, 6.03], size=[0.05, 0.34, 0.045])

#### tank_farm  ·  P0=1 P1=0 P2=0  ·  prop_kit  ·  tris=29432 (gltf unique 29432, instanced 29432)
- 拓扑: preweld bnd=12240 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=130, 悬空岛=7, 共面=0对/0.0m²; boxy=0.0% bevel=26.8% smoothFaces=100%; bbox z=[-35.0,45.0] ground=runtime_transformed
- runtime_patch: alignLaunchFurniture: node p.set(x,-z,y) axis swap + ground/buffer/header/pipe/valve fixes
- **P0 `detached_component`** obj=`ch4_5_body` loc=(10.00, 6.00, 20.00) — 7 floating island(s) >0.02m from the main structure (P0 gap>0.05: 7, gap unknown: 0, max gap 2.7225); worst ch4_5_body comps=1 tris=284 gap=2.7225m size=[7.0, 7.0, 12.0] at [10.0, 6.0, 20.0]; top objects [('ch4_2_cap_12+ch4_2_pipe+ch4_2_valve', 1), ('ch4_5_body', 1), ('ch4_5_cap_12+ch4_5_pipe+ch4_5_valve', 1), ('lox_2_body', 1), ('lox_2_cap_18+lox_2_pipe+lox_2_valve', 1), ('lox_5_body', 1)]
- 悬空岛 Top: `ch4_5_body`(1壳/284tri, gap=2.7225m, center=[10.0, 6.0, 20.0], size=[7.0, 7.0, 12.0]); `lox_2_cap_18+lox_2_pipe+lox_2_valve`(3壳/664tri, gap=2.6634m, center=[-25.0, 18.0, 25.0], size=[11.0, 11.0, 11.0]); `lox_5_cap_18+lox_5_pipe+lox_5_valve`(3壳/664tri, gap=2.6634m, center=[25.0, 18.0, 25.0], size=[11.0, 11.0, 11.0]); `ch4_2_cap_12+ch4_2_pipe+ch4_2_valve`(3壳/664tri, gap=2.072m, center=[-10.0, 12.0, 20.0], size=[7.0, 7.0, 7.0]); `ch4_5_cap_12+ch4_5_pipe+ch4_5_valve`(3壳/664tri, gap=2.072m, center=[10.0, 12.0, 20.0], size=[7.0, 7.0, 7.0]); `lox_2_body`(1壳/284tri, gap=2.0m, center=[-25.0, 9.0, 25.0], size=[11.0, 11.0, 18.0])

#### telescope  ·  P0=1 P1=0 P2=0  ·  small_prop  ·  tris=11556 (gltf unique 11812, instanced 11812)
- 拓扑: preweld bnd=10602 deg=256 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=37, 悬空岛=3, 共面=0对/0.0m²; boxy=0.0% bevel=23.8% smoothFaces=71%; bbox z=[0.0,3.9684] ground=grounded
- **P0 `detached_component`** obj=`aperture+baffles+tube` loc=(0.00, 0.96, 3.68) — 3 floating island(s) >0.02m from the main structure (P0 gap>0.05: 1, gap unknown: 0, max gap 0.1392); worst aperture+baffles+tube comps=5 tris=1800 gap=0.1392m size=[0.49, 0.621, 0.568] at [0.0, 0.961, 3.684]; top objects [('finder', 2), ('aperture+baffles+tube', 1)]
- 悬空岛 Top: `aperture+baffles+tube`(5壳/1800tri, gap=0.1392m, center=[0.0, 0.961, 3.684], size=[0.49, 0.621, 0.568]); `finder`(1壳/284tri, gap=0.0387m, center=[-0.0, 0.463, 3.262], size=[0.035, 0.035, 0.12]); `finder`(1壳/284tri, gap=0.0387m, center=[0.2, 0.463, 3.262], size=[0.035, 0.035, 0.12])

#### barrier_kit  ·  P0=0 P1=2 P2=0  ·  small_prop  ·  tris=3468 (gltf unique 3468, instanced 3468)
- 拓扑: preweld bnd=3004 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=46, 悬空岛=0, 共面=20对/0.00877m²; boxy=4.9% bevel=36.0% smoothFaces=84%; bbox z=[-0.14,1.216] ground=sunk
- **P1 `coplanar_overlap`** obj=`rib1` loc=(0.00, -0.01, 0.12) — 20 coplanar overlapping tri pairs, area=0.00877m², worst rib1/rib3 area=0.001837m²
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.14m (depth 0.14m)
- 共面重叠 Top: 0.001837m²@(0.0,-0.01,0.125) rib1×rib3[跨对象]; 0.001837m²@(0.0,-0.01,0.125) rib1×rib3[跨对象]; 0.001837m²@(0.0,0.01,0.125) rib1×rib3[跨对象]; 0.001837m²@(0.0,0.01,0.125) rib1×rib3[跨对象]; 0.000109m²@(-0.021,-0.01,0.099) rib1×rib3[跨对象]

#### rock_cluster  ·  P0=0 P1=2 P2=0  ·  prop_kit  ·  tris=100 (gltf unique 100, instanced 100)
- 拓扑: preweld bnd=300 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=5, 悬空岛=0, 共面=0对/0.0m²; boxy=6.7% bevel=82.7% smoothFaces=8%; bbox z=[-0.8396,3.6438] ground=sunk
- **P1 `low_tri_density`** obj=`-` loc=- — only 100 tris for bbox [9.2435, 10.7148, 4.4834]m (blocky silhouette risk)
- **P1 `sunk_below_ground`** obj=`-` loc=- — z_min=-0.8396m (depth 0.8396m)

#### sol_kite  ·  P0=0 P1=2 P2=0  ·  vehicle  ·  tris=10448 (gltf unique 10496, instanced 10496)
- 拓扑: preweld bnd=16608 deg=0 → welded bnd=0 (0.00%), nonman=64, wire=0, deg=0, loose=0, dupFace=0; comps=148, 悬空岛=0, 共面=0对/0.0m²; boxy=34.7% bevel=7.5% smoothFaces=5%; bbox z=[0.0075,1.327] ground=grounded
- **P1 `boxy_hard_edges`** obj=`kite_tread` loc=- — 90° boxy edges=5408 (34.7% of 2-face edges), bevel-band=7.5%, smooth-face=5%; worst kite_tread
- **P1 `nonmanifold_edges`** obj=`kite_bare` loc=- — 64 edges with >2 faces in [('kite_bare', 64)]
- INFO `text_texture_present`: text-like textures: []; materials=['sol_screen'] (cmap/ink check owned by sign/text owners)

#### drum_crate  ·  P0=0 P1=1 P2=1  ·  small_prop  ·  tris=11664 (gltf unique 11664, instanced 11664)
- 拓扑: preweld bnd=9580 deg=0 → welded bnd=0 (0.00%), nonman=4, wire=0, deg=0, loose=0, dupFace=0; comps=62, 悬空岛=0, 共面=0对/0.0m²; boxy=8.0% bevel=21.1% smoothFaces=63%; bbox z=[-0.0,1.85] ground=grounded
- **P1 `nonmanifold_edges`** obj=`pallet` loc=- — 4 edges with >2 faces in [('pallet', 4)]
- **P2 `boxy_hard_edges_polish`** obj=`-` loc=- — 90° boxy edges=1404 (8.0%), bevel-band=21.1%
- INFO `text_texture_present`: text-like textures: [('gate_dark_nrm', 300, 300), ('gate_dark_col', 300, 300), ('gate_dark_rgh', 300, 300)]; materials=['gate_dark'] (cmap/ink check owned by sign/text owners)

#### pipe_kit  ·  P0=0 P1=1 P2=1  ·  cc0_hero  ·  tris=12340 (gltf unique 12340, instanced 12340)
- 拓扑: preweld bnd=12658 deg=0 → welded bnd=942 (4.96%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=165, 悬空岛=0, 共面=0对/0.0m²; boxy=18.7% bevel=26.7% smoothFaces=71%; bbox z=[-1.0023,0.9523] ground=origin_centered
- **P1 `boxy_hard_edges`** obj=`modular_industrial_pipes_01_pipe08` loc=- — 90° boxy edges=3379 (18.7% of 2-face edges), bevel-band=26.7%, smooth-face=71%; worst modular_industrial_pipes_01_pipe08
- **P2 `open_shell_review`** obj=`modular_industrial_pipes_01_pipe07` loc=- — 8 double-sided open shell(s) (intentional thin/open tube likely; verify): [('modular_industrial_pipes_01_pipe07', 192), ('modular_industrial_pipes_01_pipe06', 144), ('modular_industrial_pipes_01_pipe08', 126), ('modular_industrial_pipes_01_pipe01', 96), ('modular_industrial_pipes_01_pipe02', 96), ('modular_industrial_pipes_01_pipe03', 96), ('modular_industrial_pipes_01_pipe04', 96), ('modular_industrial_pipes_01_pipe05', 96)]
- kit 根分组（组间运行时分离，不互比）:
  | group | tris | bnd | nonman | comps | 悬空岛 | 共面 | boxy | z范围 |
  |---|---|---|---|---|---|---|---|---|
  | modular_industrial_pipes_01_pipe01 | 600 | 96 | 0 | 17 | 0 | 0/0.0 | 22.5% | [-0.955,-0.096] |
  | modular_industrial_pipes_01_pipe02 | 648 | 96 | 0 | 17 | 0 | 0/0.0 | 20.8% | [-1.002,0.952] |
  | modular_industrial_pipes_01_pipe03 | 984 | 96 | 0 | 17 | 0 | 0/0.0 | 13.5% | [-0.995,0.319] |
  | modular_industrial_pipes_01_pipe04 | 840 | 96 | 0 | 17 | 0 | 0/0.0 | 15.8% | [0.485,0.929] |
  | modular_industrial_pipes_01_pipe05 | 984 | 96 | 0 | 17 | 0 | 0/0.0 | 13.5% | [0.459,0.891] |
  | modular_industrial_pipes_01_pipe06 | 1088 | 144 | 0 | 25 | 0 | 0/0.0 | 18.7% | [-0.004,0.354] |
  | modular_industrial_pipes_01_pipe07 | 1408 | 192 | 0 | 33 | 0 | 0/0.0 | 19.4% | [-0.131,0.28] |
  | modular_industrial_pipes_01_pipe08 | 5788 | 126 | 0 | 22 | 0 | 0/0.0 | 20.1% | [-0.914,-0.535] |

#### flag_cloth  ·  P0=0 P1=1 P2=0  ·  small_prop  ·  tris=13080 (gltf unique 13080, instanced 13080)
- 拓扑: preweld bnd=26148 deg=0 → welded bnd=0 (0.00%), nonman=18, wire=0, deg=0, loose=0, dupFace=0; comps=1, 悬空岛=0, 共面=0对/0.0m²; boxy=7.8% bevel=13.6% smoothFaces=89%; bbox z=[-1.3758,0.0247] ground=origin_anchored
- **P1 `nonmanifold_edges`** obj=`flag_cloth` loc=- — 18 edges with >2 faces in [('flag_cloth', 18)]

#### feeder_pillar  ·  P0=0 P1=0 P2=0  ·  landmark  ·  tris=3568 (gltf unique 3584, instanced 3584)
- 拓扑: preweld bnd=4216 deg=16 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=57, 悬空岛=0, 共面=0对/0.0m²; boxy=1.6% bevel=52.6% smoothFaces=69%; bbox z=[0.0,1.055] ground=grounded

#### hub_plaza  ·  P0=0 P1=0 P2=0  ·  landmark  ·  tris=8224 (gltf unique 8224, instanced 8224)
- 拓扑: preweld bnd=6008 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=50, 悬空岛=0, 共面=0对/0.0m²; boxy=1.2% bevel=28.5% smoothFaces=79%; bbox z=[0.0,0.3212] ground=grounded
- INFO `text_texture_present`: text-like textures: []; materials=['plaza_hazard'] (cmap/ink check owned by sign/text owners)

#### site_kit  ·  P0=0 P1=0 P2=0  ·  small_prop  ·  tris=20164 (gltf unique 20708, instanced 20708)
- 拓扑: preweld bnd=15102 deg=544 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=99, 悬空岛=0, 共面=0对/0.0m²; boxy=0.2% bevel=27.0% smoothFaces=86%; bbox z=[-0.023,5.858] ground=grounded

#### telemetry_board  ·  P0=0 P1=0 P2=0  ·  small_prop  ·  tris=4148 (gltf unique 4148, instanced 4148)
- 拓扑: preweld bnd=5162 deg=0 → welded bnd=0 (0.00%), nonman=0, wire=0, deg=0, loose=0, dupFace=0; comps=78, 悬空岛=0, 共面=0对/0.0m²; boxy=4.9% bevel=50.5% smoothFaces=67%; bbox z=[-0.03,4.0975] ground=grounded
- INFO `text_texture_present`: text-like textures: []; materials=['light_board_beacon'] (cmap/ink check owned by sign/text owners)

### 3. 认证无纰漏资产（有指标证据，0/0/0）

- **feeder_pillar**: tris=3568, boundary=0, nonmanifold=0, degenerate=0, 悬空岛=0, 共面=0, boxy=1.6%, 绕行率=1.0, bbox z=[0.0,1.055] (grounded)。无 P0/P1/P2。注：hub_plaza 有 1 个落地分离岛（pallet 类，INFO）；telemetry_board 文字为材质名 `light_board_beacon`（无独立文字贴图）。
- **hub_plaza**: tris=8224, boundary=0, nonmanifold=0, degenerate=0, 悬空岛=0, 共面=0, boxy=1.2%, 绕行率=1.0, bbox z=[0.0,0.3212] (grounded)。无 P0/P1/P2。注：hub_plaza 有 1 个落地分离岛（pallet 类，INFO）；telemetry_board 文字为材质名 `light_board_beacon`（无独立文字贴图）。
- **site_kit**: tris=20164, boundary=0, nonmanifold=0, degenerate=0, 悬空岛=0, 共面=0, boxy=0.2%, 绕行率=1.0, bbox z=[-0.023,5.858] (grounded)。无 P0/P1/P2。注：hub_plaza 有 1 个落地分离岛（pallet 类，INFO）；telemetry_board 文字为材质名 `light_board_beacon`（无独立文字贴图）。
- **telemetry_board**: tris=4148, boundary=0, nonmanifold=0, degenerate=0, 悬空岛=0, 共面=0, boxy=4.9%, 绕行率=1.0, bbox z=[-0.03,4.0975] (grounded)。无 P0/P1/P2。注：hub_plaza 有 1 个落地分离岛（pallet 类，INFO）；telemetry_board 文字为材质名 `light_board_beacon`（无独立文字贴图）。

### 4. 跨资产系统性问题（修复优先级建议）

1. **悬空岛是全库第一大类（33 件 P0 + 4 件 P1）**：重灾区 sol_tower 228、sol_districts 107（atrium 45 / ice 29 / cargo 12 / arcade 8 / hab 8 / farm 5 / skywalk 0）、watch_deck 88、greenhouse 80、sol_outposts 74（N 24 / S 23 / E 20 / W 7）、launch_tower 54、starship_stack 50、gantry_service 38、cryo_tank 31、lander 31、teleport_pad 24、reactor_tap 23、rover 15、solar_array 12、crew_rover 10、high_bay 7、production_tent 7、tank_farm 7、arch 5、telescope 3、gate 3，以及 beacon_kit/comm_dish/roadster/crystal/lamp/teleport 等。修法：把悬空件沿法线/支撑方向贴合宿主（接触或嵌入宿主闭合壳），补法兰/支架/吊杆/抱箍。
2. **共面重叠 z-fight（19 件 P0 + 3 件 P1）**：olm raw 19.16m²、habitat_dome 2.73m²、launch_tower 1.13m²、lander 0.70m²、sol_truck 0.57m²、starship_stack 0.38m²、greenhouse 0.30m²、sol_outposts 0.23m²、rim_rock 0.14m²、sol_rover 0.104m²、hab_link 0.092m²、sol_districts 0.072m²、astronaut 0.0238m²（forearm_-1×glove_cuff_-1）、portable_generator 0.0117m²、overhead_crane 0.0289m²、lox_stand 0.0263m²、reactor_tap 0.0657m²；P1：gantry_service 166 对、barrier_kit 20 对、hazard_sign 2 对。修法：删重复面/错开 1mm/改单层；注意 m2 v3 的法线朝向分类（朝下底面共面不可见可降级）。
3. **硬插积木感（14 件 P1）**：sol_tower 50.6% boxy、sol_districts 48.2%、solar_array 41.7%、gantry_service 34.3%、greenhouse 29.2%、overhead_crane 28.4%、sol_outposts 25.7%、starship_stack 25.6%、pipe_kit 18.7%、sol_rover 18.2%、gate 18.0%、sol_truck 17.1%、portable_generator 15.2%、gantry 34.3%（bevel band 普遍 <31%）。修法：主轮廓 90° 边加 1–3cm 倒角/压条/法兰过渡。
4. **轴向装配错误（3 件 P0：high_bay / production_tent / launch_tower）**：`tools/blender/build_{high_bay,production_tent,launch_tower}.py` 把“高度”放在 Blender Y（`(x, HEIGHT/2, z)`），而 rsbkit 以 Z 为高且 `export_yup=True` 把 Blender Y 映射到 glTF -Z；导出后地面/屋顶/底板竖立、立柱或横梁沿错轴堆积（high_bay `roof` size=[42,1.5,32] 厚在 y；production_tent `ground` size=[56,0.6,41] 厚在 y；launch_tower `base` size=[26,8,20] 厚在 y 且 `cross_10` 在 Blender y=134 水平飞出 134m）。三者均不在 `alignLaunchFurniture()` 名单，且 src 未引用。修法：按 Y-up 重建/旋转烘焙（地面水平、立柱落地、屋架在顶）；bbox 会变为合理值（high_bay y∈[0,~33]、production_tent y∈[0,~18.6]、launch_tower y∈[0,~150]），需在报告逐项声明 bbox parity 变更理由并确认 src 无引用（`verify_asset_code_contracts.py` 不检查这三件）。
5. **runtime 修补资产（tank_farm / olm / reactor_tap）**：`src/world/assets.js alignLaunchFurniture()`（HEAD 232–300 行）在加载时改节点变换与材质：tank_farm/olm 每个节点 `p.set(p.x,-p.z,p.y)` 轴交换并按名重挂 clamp/ground/pipe/header/nozzle；reactor_tap 拉伸 leg_* 至 y=4.85 并换材质。因此这三件在本审计 raw-GLB 世界空间里的 detached/coplanar/sunk 数字**不是运行时真相**（olm 的 19m² 共面主要是 raw 空间 clamp 全叠在原点所致）。修复成员请勿仅凭 raw 指标改轴向/位置（会与运行时补丁叠加）；需在浏览器或“先应用补丁再量”的运行时空间复验。
6. **预算闸实例化漏算（m14 相关）**：sol_rover unique gltf tris=31,816（≤45,000 过闸）但 `sol_roller` 网格被 6 个节点复用 → 实例化 51,956 tris（>45,000）；sol_truck unique 32,720 → 实例化 67,700 tris（`T8_wheel` 11,660×4，>45,000）。`art_budget_check.py` 只数 unique accessor，建议 m14 补实例化口径；m3 修 sol_rover/sol_truck 时注意场景三角数。
7. **退化/非流形/翻转**：welded degenerate 面 2 件（astronaut 2 面 `mitten_1`/`sole_-1`、portable_generator 1 面）；preweld 可折叠细缝退化面：sol_truck 1146、site_kit 544、olm 256、telescope 256、drone 192、high_bay 192、beacon_kit 160、sol_outposts 128、astronaut 111、optimus_bot 110、sol_rover 104、flag_mast 92、rover 46、roadster 32、feeder_pillar 16、rim_rock 1；nonmanifold 13 件：sol_truck 1280、sol_outposts 184、sol_districts 120、portable_generator 75、sol_kite 64、starship_stack 48、gantry_service 40、habitat_dome 20、flag_cloth 18、crew_rover 4、drum_crate 4、astronaut 2、lander 2；sol_tower `catch_plus_weld` 闭壳符号体积 -2e-5m³ 法线翻转。
8. **扎地/悬空**：sunk 8 件：sol_outposts -2.14m、sol_districts -0.585m（m2 判断为 6 个模块统一基础埋深设计，m7 确认）、overhead_crane -3.91m、hazard_sign -0.24m、rim_rock -0.18m、barrier_kit -0.14m、flag_mast -0.08m、rock_cluster -0.84m（岩石 4.48m 高、露出地面 3.64m，是否保留嵌地由 m11 定）；floating 1 件：lander z_min=+1.61m（着陆腿悬空，必改）。
9. **低模积木风险（P1）**：rock_cluster 仅 100 tris / bbox 9.24×10.71×4.48m；solar_array 288 tris / 1.7×9.8×3.6m（且网格条全部悬空）；comm_dish 208 tris / 5.85×3.85×6.9m（feed_tip 悬空 0.68m）；gate 252 tris / 8.8×0.875×7.6m（neon/neon2/top 悬空 0.27m）。
10. **贴图/UV**：所有带贴图 primitive 均有 TEXCOORD_0（0 缺 UV）；全部 208 张内嵌图可解析分辨率。低清图：watch_deck `deck_weave_{nrm,col,rgh}` 仅 22×22px（P2 建议升到 ≥256）。文字相关材质/贴图清单（交 m12/m15 做 cmap+墨迹对比；m2 指出实际招牌文字为运行时 canvas，arch 为几何字母网格）：hazard_sign `hazard_face`(800×400)+`light_sign_reflector`；spaceport_gate `gate_hazard` 等；overhead_crane `crane_decal`(512×128)+`crane_hazard`；telemetry_board `light_board_beacon`；lox_stand `stand_hazard`；crew_rover `crew_hazard`；sol_kite `sol_screen`；hub_plaza `plaza_hazard`。

### 5. 与 m2「视觉目检」交叉核对

- 口径一致：m2 的 v1→v3 同样确认 (a) preweld boundary 虚高需焊缝，(b) sol_districts/sol_outposts 为按名拆件套件、跨模块重叠为设计，(c) high_bay/production_tent/launch_tower 轴向错误，(d) olm/tank_farm/reactor_tap 为运行时改写资产。本节的 kit 分组、悬空岛、轴向检测独立复现了这些结论。
- 互补：m2 额外给出 (a) 共面重叠法线朝向（朝下底面不可见可降级）、(b) 跨对象穿插对数（m1 未做穿插检测）、(c) 右角边/轴对齐占比积木感代理、(d) Cycles 预览 162 张。m1 额外给出：确定性的每对象/每分量悬空岛间隙、共面重叠精确世界坐标与面积、boxy/bevel 二面角直方图、法线绕行率/闭合壳符号体积、每资产 kit 分组明细、实例化三角数。
- 差异说明：m2 报告 rim_rock 91 / arch 32 退化面，m1 在 1e-4m 焊缝后为 0（m2 用 1e-5·size 更紧焊缝；这些是焊缝可折叠的细缝三角面，两端口径均指向同一修复：删除细缝/退化面）。m2 报告的“重复面”（sol_districts 4836 组等）多为跨模块/不同细分同面，m1 的 `duplicate_faces` 仅统计焊接后顶点集完全相同的三角面（全库 0），跨对象同面已包含在 m1 共面重叠指标中（m1 跨对象阈值更严：平面距 0.2mm、|n·n|≥0.9995、面积≥1e-5m²，且按 kit 组剔除跨模块对）。

### 6. 复跑命令与产出

```bash
# 全量 51 件（约 1.5–2.5 分钟；16 人共享 4 核时可能 5–8 分钟）
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python tools/qa/glb_geo_audit.py -- \
  --repo . --out-dir .ultramath/smy28e0d8/m1
# 单件/子集（修复成员快速自查）
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python tools/qa/glb_geo_audit.py -- \
  --repo . --out-dir .ultramath/smy28e0d8/m1/only --only astronaut,drone
# 也可直接传 GLB 路径（含 out/ 候选件；kit 语义按文件名判断）
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python tools/qa/glb_geo_audit.py -- \
  --repo . --out-dir /tmp/qa .ultramath/smy28e0d8/m3/out/sol_rover.glb
```

- 输出：`geo_audit.json`（全量指标、每对象记录、每分量/悬空岛坐标、共面重叠样例）、`GEO-AUDIT.md`（排名+逐件定位）。
- 确定性：同参数两次运行，JSON 除 `elapsed_s` 外逐字节一致（已实测 7 件子集，含 sol_districts/starship_stack/greenhouse/astronaut/drone/beacon_kit/high_bay）；Markdown 仅页脚复跑命令里的 `--out-dir` 路径随参数变化。

<!-- ===== m1 「几何指标」节结束；以下供 m2「视觉目检」追加 ===== -->



### 视觉目检 · v3 更正（法线朝向分类 + 新 P0 发现；m2，01:05 UTC）

**共面重叠新增法线方向**（`data/audit_*.json` 的 `coplanar_overlaps[].normal`）：朝上(+Z)/侧面(±X/±Y) 共面才在常规视角可见；朝下(-Z) 多为底面/仰面，从上方不可见。据此更正：
- **hab_link** `apron~footing` 5.466 m²×2 的 normal=[0,0,-1]（**底面朝下**，贴地不可见）→ 由 P0 降为 **P2**（仍建议错开）；但 `cradle~collar` 0.037 m²（n=-Y 侧面）、`cradle~collar` 0.025 m² 等侧面共面仍在（P1）。
- **production_tent** 原判 `ground~end/wall` 共面 normal=[0,-1,0]：是模型**被整体绕 X 旋转 90° 后**的竖直面共面（见下 P0 朝向）；**m6 候选已重建为竖直 (Blender z 0..18.54, y±20.5, x±28) 并落地 z=0**，原共面起因消失；m6 候选新增 winding 不一致 172 条 + 共面 408 对/14.9 m²（arch_i~end_1 0.0253 m²，n=-Z 朝下）待修。
- **hub_plaza** 原 top 共面 `drain~drain_bar` n=-Z（底面朝下，不可见）→ 降为 P2；**但 m6 候选新增 `paving~joint` 0.384/0.238/0.168 m² 于 z=0.1, normal=+Z（朝上可见）→ 新 P0/P1 z-fight**。
- **rim_rock** `mega~ledge` 等 0.29/0.15/0.11 m² 在 z=-0.18 且 n=-Z（埋地底面，不可见）；但 `shard~mega` 0.073 m² n=-Y（侧面可见）仍为 P1。
- **sol_outposts** `W_hangar` 2.06/1.92/0.998/0.988 m² 为 n=-Z（顶棚仰面，从下方/内部可见）；**sol_tower** `catch_minus_bare` 0.10 m² n=-Z @z=81.55（吊臂仰面，地面仰视可见，仍 P0/P1）；**watch_deck** `plate~bollard_collar` n=+Z（朝上，真可见 z-fight P1）；**greenhouse_body** 自共面 n=±X（侧面可见 P1）；**starship_stack** `booster_aft_steel~booster_weld` n≈+X（筒身侧面可见 P1）；**sol_districts** `*_alloy~*_lagoon/_vermilion` n=+Y（墙面可见 P1）。

**新 P0（坐标系/朝向/节点变换，经 glTF 原始节点世界包围盒独立复核）**
- **production_tent（m6）**：原 GLB 在 glTF/three.js 坐标为 x±28、**y(up)∈[-28.84,28.84]（57.7 m 高）**、z∈[-18.4,0.25]，`ground` 节点是**竖直平面**（x±28,y±20.5,z -0.6..0）→ 整件绕 X 轴转了 90°（原应为 56×41 占地 × 12.6 m 高 + 缆索至 18.4 m）。m6 候选已修正为 x±28、y(Blender z) 0..18.54、深 ±20.5 并落地（bbox Δ28.8 属合理修复，需在 REPORT 说明）。原 GLB 因 src 未引用而未被发现。
- **launch_tower（m5）**：glTF 原始节点世界坐标错乱（沿用「导出时保留世界坐标」的旧 bug，未在 assets.js alignLaunchFurniture 修复名单）：`beam_left_-2.25_-2.25` 实际在 x=[-2.83,-1.65]、y=[-75.25,70.75]、**z=[-81.6,-80.4]**（按名应在 x,y=±2.25 的立柱位），且 `beam_left_-2.25_-2.25` 与 `beam_right_-2.25_-2.25` **完全重合**（1672 组重复面来源）；`arm_beam_0` 位于 **y≈0（底部）** 而非塔顶（应约 y≈140）。共面 3576 对/6733 m²、臂梁×夹指 0.232 m² 同向共面（n=±Z 朝上/下均可见）。需修节点变换/烘世界坐标（unloaded 资产，src 无引用）。
- **high_bay（m5）**：glTF bbox x±21.18、**y∈[-30,32]（基准面在地下 30 m，需放置偏移或落地）**、z∈[-33.5,0]；`door` 朝向与墙体不一致：门在 glTF y=15.15..15.45（**水平躺着**，0.3 m 厚）、z -18..0，而墙 `wall_e` 竖直 30 m；`light_*` 悬空件位于 z≈-32（后墙外 2 m）。3 个悬空分量（z14.6 两盒 0.21 m、z15.15 条带 >0.744 m）需吊杆/贴墙。
- **tank_farm / olm（m8/m5）**：原 GLB 节点为「运行时 alignLaunchFurniture 改写前」状态（`ground` 静止时为竖直平面、`p.set(p.x,-p.z,p.y)`），静态包围盒不代表运行时；m8 候选（tank_farm）需按运行时等效姿态核对（见修复件复检）。

---

## m15 · WP-M13 地标拱门/巨门/星港门（arch / gate / spaceport_gate）· 修复摘要（01:08 UTC）

**结论：3/3 已修，`out/<name>.glb` 通过 m14 预算闸 + m16 `glb_quality_gate.py`（PASS, failed=[]）+ three GLTFLoader + 确定性；详见 `.ultramath/smy28e0d8/m15/REPORT.md` 与 `audits/summary_before_after.json`。**

- **gate**（252→10,512 tris，全量雕塑化重建；8 节点/7 mesh 名/5 材质名/世界 bbox 全 parity，delta 0）：P0 顶梁 `top` 仅 x±2.175 而立柱在 x=±4（**两端各断 1.475 m**），`neon`/`neon2` 悬空 0.19/0.27 m → 重建 8.40 m 跨箱形梁（伸入柱头）+ 凹槽灯带罩 + 端盖/脊板/底肋/托座/加劲肋/螺栓；立柱改八边形基座+8 地脚栓+锥形 12 边柱身+4 环箍+8 竖肋+钟形柱头+灯笼抱爪环（环咬入灯泡 1.3 cm）；灯泡 8×6→28×16 球。m16 悬空分量 3→0，sharp50 0.180→0.052。
- **arch**（49,220→21,248 tris / 41,328→27,010 verts，**预算 FAIL→PASS**）：P0 预算 79% 来自 4 份 3D 文字网格（39,072 tris）→ 同字符串/字号/厚度重网格化（wordmark ru=3 → 1,840×2；subtitle ru=2/extrude 0.011/无 bevel → 1,056×2，共 5,792 tris）；P0 两面招牌组（7 obj×2）**整组悬空 117.5 mm** → `chord_3.38/4.06` 内加 12 个钢支托（咬入弦杆+牌背）；P1 扶手 `rail_top`+9 `railpost` 悬空 14 mm → 立杆加宽咬入弦杆；P1 `soffit` 15 段绕错轴（偏航替代俯仰）→ 按弧线俯仰+深度弓形（消 84 共面对）；downlight 改镜片圆盘；signback 加宽加高入框、框条/44 kerb 条倒角、footcap 8 锚栓。m16：非流形 6→0、翻转法线 34→0、绕向 99.995→100%、共面 306→220。注：m16 `sharp50_ratio`（非必需信息项）0.090→0.212（绝对锐边 +1.5%，因减面 57%）。
- **spaceport_gate**（15,660→21,572 tris；192 节点/191 mesh 名/8 材质/世界 bbox delta 0；9×512px 贴图 raw 7.653 MB 不变；重建贴图网格按 rsbtex tile 1.10/0.70 m 补米制盒投影 UV）：P0 天线 `antenna` 悬空 60 mm → 法兰埋入甲板 5 cm+4 锚栓+承口+锥杆+3 环箍+顶帽（顶 16.48）；P0 18 踏棍悬空 0.6–12.8 cm 且无梯梁 → `mast±` 加 2 梯梁（底埋入 kerb）+5 横撑，踏棍重建嵌梁，6 个 `hoop` 改 R0.25 半圆笼箍插在梯梁上；P0 灯带 `channel` 下两层埋入混凝土/course3 悬空 10 cm → 4 段随塔柱收分（6.65→6.98）各埋 0.06 凸 0.045；8 个 `chan_brk` 改带 2 螺栓的抱夹；4 个 `clamp`（顶部原悬空 25 mm）+支撑臂咬入塔柱；`feeder` 原埋在 mast 内 → 改沿 mast 外侧波浪管穿 4 抱箍；`sign_bolt` 原穿运行时文字平面(|z|=1.34,x±6.3) → 移到 x=±6.48；`chevron` 3 张牌完全重叠(card0≡card2，88 重复面/132 非流形)→ 展开为 0.50 m 三连人字条并调倒角盒（0.49×0.0826×0.62, bevel 2.8 mm）使 three 旋转 AABB 误差 1.6 mm 且 z_max 保持 2.004332 → **three_load bboxDelta 0.01162(基线 FAIL)→0.00000(PASS)**。m16：悬空 17→0、非流形 132→0、重复面 88→0、共面 174→138、sharp50 0.144→0.127。
- 复跑：`bash .ultramath/smy28e0d8/m15/scripts/run_all.sh`（本次 RUN_ALL_OK；3/3 二次构建 sha256 逐字节相同：arch `f455041d…`、gate `0c204af8…`、spaceport_gate `de95307c…`）。

---

## 修复记录 · m11（WP-M9：rim_rock / rock_cluster / crystal）— 3/3 修复并过 m16 质量闸

> 产出：`.ultramath/smy28e0d8/m11/out/{crystal,rock_cluster,rim_rock}.glb`；脚本 `m11/scripts/build_*.py`；预览 `m11/previews/`（12 张 before/after Cycles）；指标 `m11/audits/{before,after}_geo.json`、`gate_*.txt`、`parity_*.txt`。完整报告 `m11/REPORT.md`。

### 对照 m1「几何指标」/ m2「视觉目检」的关键结论

- **crystal**（m1: P0 detached_component 4 岛 gap≤0.3253 m、open_shell 42 边、P2 low_tri；m2: 6/7 分体 minz 0.0665–0.0832 悬空、无底托）
  - 根因证实：`tools/blender/build_showcase.py::_shard` 的 `return made` 写在 6 个晶尖终止面循环**之前**（死代码）→ 7 根晶体全是平顶开口六棱管，apex 顶点丢失；只有中央大晶根锥达到 z=0，其余 6 根悬空 6.7–8.3 cm；welded 自交 21 对。
  - 修复：恢复 6 折晶尖锥面；新增多面体底托（18 边×5 圈，按晶根方位加权外扩吞没每个根中心 ≥0.08 m）+ 3 中晶 + 10 小晶粒；21 壳 `BOOLEAN UNION (MANIFOLD)` 合成**单一水密流形**（1 分量，0 边界边，0 自交，0 悬空），平面着色，bbox 逐面保持（Δ4e-5）。tris 798→1766，KB 44→117，m14 PASS，m16 gate PASS（boundary 42→0, comps 7→1），确定性 sha `e986f7d5…`。
- **rock_cluster**（m1: P1 low_tri 100 tris、sunk -0.84；m2: 5 个 20 tris 平直着色二十面球、rock_2×rock_3 互穿 23 tri 对）
  - 根因证实：旧 `build_assets.py::build_rocks` 的 5 个位移 icosphere（subdiv 1 = 20 tris），随机平移导致 rock_2/rock_3 世界 bbox 重叠 ≈2.0×2.4×2.6 m；各块埋深 -0.19…-0.84 m 随机。
  - 修复：5 块碎面岩体（subdiv 3 → 3 octave 噪声 → 7–8 断口平面 + 1–2 台面 → 26–42 mm 倒角，flat shading），2804 tris；每块世界 bbox 精确保持；**rock_3 节点 TRS 不变**、把重排烘进其网格局部坐标（移到空象限 (3.35,1.05)，整体 bbox 六面不变）→ 跨对象穿插 23→0。m14 PASS，m16 gate PASS，确定性 sha `50df74ce…`。z_min -0.84 为 rock_0 埋地脚（19%），5 块均穿地无悬空，按 bbox parity 保留。
- **rim_rock**（m1: P0 coplanar 0.14 m²（套件帧跨件）、P1 sunk -0.18、welded nonman 104；m2: 退化 91/共面 3020 对）
  - 根因证实：`tools/blender/build_rimrock.py::clast` 在 112 方位内循环里 `u *= 1.0 - amp*w` **累积**（本意每顶点一次内缩）→ 每个内环沿圆周螺旋塌到中轴。实测 mega：61% 顶点 r<0.3 m、中位 z=3.72（81% 顶点 z>3.5）= 垂直墙 + 平顶台地；welded 非流形 92–104、welded 退化三角 122、最小面面积 0.0。
  - 修复：按原公式正确重建（每顶点一次 `uu = u(1-amp·w)`）+ 加密 8 内站 + 3 octave 起伏 + 肩部断口 + 1–2 台面 + 腰/脚/底 3 圈内收裙墙；底盖浅凹锥（错开各件、抬高 40 mm，消除 6 件共面平底 → m16 coplanar 3160→**0**）；fan 绕向对齐（consistency 94.44%→100%）；`shade_auto_smooth(44°)`、UV cube 3.2 m/repeat（与出厂逐件同 UV 范围）、贴图 PNG **字节相同**。**碰撞契约零漂移**：每件 h 精确 = `src/world/rim_rock.js` 值，bulge_mm/gap_mm/reachT 复算逐项相同；bbox 仅 z_max ≤0.47 mm（出厂网格自身比其 JS 表低 0.5 mm，修后与 JS 表完全一致）。tris 9396→16128（≤25000）、verts 10785（≤30000）、KB 1123（≤3072），m14 PASS，m16 gate PASS（nonmanifold 104→0, duplicate 15→0, consistency 100%），确定性 sha `4ef1dd14…`。

### 台账口径澄清（给 Q1/Q2/Q3）
- rim_rock 六个 clast 挂在**同一节点原点**（`rim_rock_kit`），是**备选套件**（运行时 `loadModel('rim_rock').getObjectByName(name)` 每次只克隆一件；terrain.js:877）。因此套件帧内 mega×ledge、ledge×shard 等跨对象重叠/共面是设计，不是场景穿模；修后同帧跨对象交叠仍在（备选关系）但共面重叠=0。z_min=-0.18 为作者设定埋沙深度（builder 注释），碰撞 discs 以地面为基准，保留。
- crystal 的材质仍是 `rover_glass`（JSON 深相等）；运行时按 `props.js` 换 `M.crystal` 平面着色。修后闭壳，FrontSide 剔除安全。

### 视觉目检 · v4 悬空/缝隙对象名定位（m2，`scripts/locate_floating.py` 复跑；坐标=世界 bbox）

- **watch_deck（m13）**：`back_*`（108 tri 椅背）悬空 3.6–5.4 cm（如 `back_3.9_1` bbox[[1.897,-4.173,1.688],[2.475,-3.83,2.112]] gap 0.036；`back_5.3_7` gap 0.054；`back_6.6_1/8/9` gap 0.036–0.040）；`divider_*`（44 tri 隔板）gap 0.050–0.055（`divider_2.5_0/1`, `divider_3.9_0/1/7`, `divider_5.3_0/1`, `divider_6.6_1/11`）；`house_lamp0/5` gap 0.090。
- **spaceport_gate（m15）**：`rung-1_0..8` 与 `rung1_0..8`（44 tri 踏棍，x=±9.695..9.745, y 1.13..1.47, z 1.26..8.90）离柱 0.080–0.181（z 4.1–7.9 段最大 0.181）；`antenna`（332 tri, x 9.481..9.719, z 13.08..16.48）距 0.060。
- **high_bay（m5）**：`light_-20.0_15.0`、`light_20.0_15.0`（220 tri 盒 z 14.6..15.4 @y31.71..32.29, x±20）gap 0.210；`door`（188 tri, x±7, y 0..18, z 15.15..15.45）**平面悬空且方向与墙不一致** gap>0.744；`vent_0..2` 在 z31.5..33.5（屋顶 z=31.5）落地接触 gap 0。
- **crew_rover（m3）**：`hazard_bar`（44 tri, [1.92..1.98,-0.26..0.26,1.365..1.515]）gap>0.050；`rung0/2/3`（44 tri, x -1.845..-2.03, y ±0.18, z 0.84/1.44/1.74）gap 0.044–>0.05；各轮 `*_cleat*`（28 tri, gap 0.010–0.012）。
- **greenhouse（m6）**：28-tri 横杆 ×8+（z=1.064, x -4.037..3.163，y 每 ~0.7–1.0 m 一排）gap 0.0619；44-tri 件 z3.615 x-4.14..3.26 gap 0.119；12-tri 件 @[-4.777,1.694,2.313] gap 0.123。
- **arch（m15）**：`gusset_-1_-1` 等 4 个节点板（12 tri, z2.874, x±3.47..3.73）gap 0.0123；`mastarm_0/1/2`（92 tri, z 4.343/4.503/4.663）gap 0.0154；`railpost_7` gap 0.0074。
- **teleport_pad（m13）**：16 个 36-tri 件（r≈1.8 环, z 0.370..0.430）gap 0.022–0.024（一圈悬浮 2.2 cm 的齿/灯）。
- **cryo_tank（m8）**：44-tri @[2.33..2.508,0.151..0.269,7.567..8.876] gap 0.039；36-tri ×3 @z9.463 gap 0.035；36-tri ×2 @z6.588 gap 0.051；28-tri @[-0.901..-0.581,1.428..1.444,1.565..1.775] gap 0.053；20/12-tri 小件 gap 0.022–0.036。
- **lander（m5）**：108-tri ×2 @z1.614 gap 0.083–>0.101；92-tri ×4 @z1.887（x/y ±1.06..2.44）gap 0.086；100-tri @[1.505,-0.957,3.668] gap 0.050；80-tri ×2 @z6.921 gap>0.101；68-tri ×6+ @z2.788/3.074 gap 0.056–0.060；20-tri @[0.209,0.651,6.142] gap 0.069。
- **sol_truck（m3）**：44-tri ×2 @[±0.524..0.651, 0.843..0.867, 1.221..1.263] gap 0.014；68-tri 胎纹边件多处 gap 0.0052；44-tri @z0.371 gap 0.0055。
- **gate（m15）/solar_array（m9）/comm_dish（m12）**：见 v1/v2（solar_array 的 12 块板只有 1.72×0.058×0.073 m 细条，需重建面板+桁架）。

## 修复报告摘要（WP-M8 · m10 · barrier_kit / beacon_kit / drum_crate / site_kit）

完整报告 `.ultramath/smy28e0d8/m10/REPORT.md`，数据 `m10/audits/`，预览 `m10/previews/{before,after}`，修复件 `m10/out/*.glb`，脚本 `m10/scripts/fix_*.py`（复跑 `bash .ultramath/smy28e0d8/m10/scripts/run_all.sh`）。
方法补充：raw boundary=法线/UV 分裂，4 件焊接后 boundary 均 0；判据用 `m10/scripts/diag_floating.py`（组级焊接组件 BVH 接触图）。套件内跨节点重叠（site_kit 7 组、barrier post/bay 共享原点）是按名克隆设计。

| 资产 | 关键缺陷（before） | 修复（after） | 数字 |
|---|---|---|---|
| barrier_kit | P0 bay 栏杆整体悬空 10 mm（standoff 底 0.31 vs kerb 顶 0.30）；P1 reflector 悬空 2 mm；4 筋板柱心互穿共面(18 对)；kerb/chamfer 方块硬贴；kerb 2.24 m 吞立柱底板且端头戳穿柱管 5 mm、joint 在柱管内 | standoff 落地入石/入栏；reflector 入柱 2 mm；三角筋板；kerb 一体倒角棱柱 + 钢护角条；kerb 1.84 m 抵立柱基础，joint 移 kerb 顶 | 簇 5→2(各 1)，悬空 3→0，共面 1→0，tris 3468→3384，bbox Δ+0.4 mm |
| beacon_kit | P0 **lens 桶身被布尔整体删掉**（只剩顶/底两环相距 174 mm 悬空）；P1 hood_struts 悬空 11 mm；8 鳍片离芯 11 mm；144 零面积面 | 12 道互不相交切条重建 12 槽 Ø0.300 桶身；撑杆入桶 27 mm + 4 座圈；鳍片入芯 8 mm 并转 22.5° 避开线管臂；清退化 | 簇 3→1，悬空 2→0，退化 144→0，tris 7804→8920 |
| drum_crate | P0 托盘面板悬空 24 mm；4 非流形边(rail 共面端)；3×Ø0.60 桶 @0.58 m 互穿 20 mm、Ø0.646 箍圈切邻桶 43 mm、chime 中空环内桶底悬空；gauge 离总管 5 mm；束带离壳 3 mm；placard 贴合差；阀门上盖共面；吊耳共面 | 横梁 0.092→0.120；rail 加长 0.914 入梁 7 mm；桶 R 0.28（壳隙 20 mm）、实心裙座杯 Ø0.57+滚边(邻隙 2 mm)、入 deck 2 mm；表座颈接总管；束带 ty 0.2785 入壳 1.5 mm + 扣/尾骑带；placard 圆柱层压片切入壳 0.7 mm；bonnet 沉 2 mm；吊耳沉 2 mm | 簇 4→1，悬空 3→0，非流形 4→0，tris 11664→12248，C17/C18 PASS，契约 bbox Δ0 |
| site_kit | P0 cone 与 stake 锥体 r1/r2 写反（上下颠倒；stake 上带埋入、下带悬空 4 mm）；stub mast 顶法兰+4 栓悬空 10 mm；tall mast 4 顶栓悬空 9.5 mm、4 筋板离柱 90 mm、线管离柱 15.8 mm/竖向环箍/刺穿护圈 114 对；flood 背鳍 1 悬空 3 埋入；544 零面积面 | cone 0.125→0.030 + 锥形反光带 + 续接 tip；stake 0.055→0.030 + 两锥形带 + 沉底座 7 mm；上管入法兰 10 mm；顶栓加长入法兰 16.5 mm；筋板 r 0.070..0.225；线管移至 r0.130 落底板+防雨头+4 水平箍+4 支架（离护圈 8.7 mm、overlap 0）；5 片真鳍入背 4 mm；清退化 | 簇 14→7(7 组各 1)，悬空 7→0，退化 544→0，tris 20708→20700，bbox Δ0 |

认证无缺陷：site_kit `cover`（框环裙边 −0.023 m 坐地、单簇）、`cradle`（−0.0005 m、单簇）、`mast_ladder`（横档穿柱/护圈相交）；barrier `sleeve/plug/rail` 接头；drum `manifold/valves/placard` 落点。全部 4 件 after：焊接 boundary 0、非流形 0、零面积面 0、悬空簇 0、共面重叠 0、m14 PASS、three GLTFLoader OK、节点变换 0 diff、字节级确定性。

### 视觉目检 · v5 共面重叠按可见性分层（m2，01:05 UTC；`data/audit_*.json` 新增 `coplanar_visible_area`/`coplanar_down_area`/`n_coplanar_visible_pairs`）

**定义**：同向共面重叠对按法线分：`可见` = 法线 z ≥ -0.5（朝上或侧面）；`朝下` = z < -0.5（多为贴地底面/仰面，常规俯视不可见；仰视/内部仍可能可见）。**更正 v1/v2/v3 中把大量底面算作 z-fight 的表述**：

| 资产 | 基线总 copl m² | 其中可见 m² | 说明 |
|---|---:|---:|---|
| launch_tower | 6733.1 | **6568.6** | beam_left≡beam_right 重合梁（13.08 m²×多，n 侧向）→ 真 P0 |
| olm（运行时前） | 3347.3 | 1742.5 | clamp_arm 等（运行时旋转/删 water_ring） |
| starship_stack | 766.5 | **755.0** | booster_inox~booster_cryo 5.89 m²×多，n 径向（筒身可见）→ 真 P0 |
| sol_tower | 576.4 | **558.9** | tower_fixed_bare~alloy 28.1 m²×多 n=±X（塔身可见）→ 真 P0 |
| tank_farm（运行时前） | 209.9 | 182.4 | buffer_0/1_body 3.95 m² 等（需运行时复核） |
| sol_districts | 62.1 | **56.3** | skywalk_vermilion 4.47 m²×多 n=±X（可见）+ 墙板 0.0038×多 |
| production_tent（原=侧翻） | 29.5 | 29.5 | 旋转前地面/墙共面；m6 重建后可见 0.83 |
| sol_outposts | 246.8 | **11.6** | 朝下 235.2（W_hangar 顶棚仰面等）；可见为 W_hangar 1.67 m²@n=-Y 等 |
| gantry_service | 16.0 | **10.3** | `gantry_service` 自共面 0.2345 m²×多 n=±X/±Y 可见 |
| hub_plaza | 36.5 | 5.3 | 朝下 31.3（paving~kerb 3.59 m² 底面）；可见 5.26 |
| greenhouse | 6.5 | 4.7 | greenhouse_body 自共面 n=±X/±Z 可见 |
| overhead_crane | 2.9 | 2.8 | crane_steel 自共面 0.0104 m² n=-Y 可见 |
| arch | 4.4 | 2.8 | conduit~rib 0.0007×多 n=+Y |
| spaceport_gate | 26.4 | 1.6 | 朝下 24.8（kerb~plinth 6.14×4 底面）；可见 chevron/course 0.13×多 |
| lander | 1.25 | 1.21 | lander_body 自共面 0.0059 m² n=+Y 可见 |
| sol_truck | 0.87 | 0.84 | field_case 自共面 0.0046×多 |
| habitat_dome | 8.41 | 0.82 | 朝下 7.59；glazing~shell 0.00123×多 径向部分可见 |
| hab_link | 12.02 | 0.62 | 朝下 11.40（apron~footing 5.47×2 底面）；可见 cradle~collar 0.037 等 |
| rover | 0.56 | 0.55 | bayrim~bayin 0.0696×4 n=±X 可见 |
| watch_deck | 297.5 | **0.41** | 朝下 297.1（plinth~drum 69.64×2 + 12.92×4 贴地底面）→ **降级 P2**；可见 plate~bollard_collar 0.018×多 |
| rim_rock | 108.6 | **0.17** | 朝下 108.4（z=-0.18 埋地底面）→ **降级 P2**；可见 shard~mega 0.073 等 |
| site_kit | 1.51 | 0.09 | 朝下 1.42（cradle z=-0.001 底面）→ P2 |

**结论**：真正需要修的可见 z-fight 重点是 `launch_tower(已大改) / starship_stack / sol_tower / sol_districts(skywalk+墙板) / tank_farm(运行时复核) / gantry_service / hub_plaza(重建后+paving~joint) / greenhouse / overhead_crane / arch / lander / sol_truck / roadster(glass~cabin 0.060×2) / rover(bayrim~bayin) / cryo_tank(重建后 cryo_body 自共面 0.042×多)`；`watch_deck / rim_rock / hab_link / site_kit / spaceport_gate(可见部分) / habitat_dome` 的大面积共面为朝下底面，按 P2 处理即可（但仍建议错开 1–2 mm 防仰视闪烁）。

---

## 修复报告 · WP-M4 建筑外壳体量与开口精修（m6 · 5/5 交付）

> 详细版与复跑命令：`.ultramath/smy28e0d8/m6/REPORT.md`；修复件 `m6/out/*.glb`；脚本 `m6/scripts/fix_*.py`；数据 `m6/audits/`；预览 `m6/previews/`（before）与 `m6/previews/after/`。
> 结果：m14 预算 5/5 PASS；确定两次重建 sha256 逐字节一致；three GLTFLoader 5/5 PASS；m16 独立闸 `habitat_dome` PASS、其余 4 件仅剩 §4 parity 例外（修复本身必需，已逐项声明）；`verify_asset_code_contracts.py` PASS 不变。

| 资产 | 本轮修复（P0/P1/P2） | tris | bbox 变化 |
|---|---|---:|---|
| production_tent | **P0 轴向错乱重建**：原 GLB 57.7 m 高竖立（builder 把高度写在 Y）；重建 40 节点=拱肋×10/檩条×9/带垂度+搭接棚布×4/褶皱侧墙×2/山墙（−x 开 15×14.75 m 卷帘门洞+门框+卷筒）/屋脊盖梁/拉索×10，地面水平 56×41×0.5 | 7600→10956 | y −28.84..28.84→0..18.54；z →±20.5 |
| hub_plaza | **P0** 12 地灯埋于铺装面下 8 mm 且 2 个落在排水篦内；**P1** 篦框/栅条凸 2.5/4.3 cm、hazard_ring 22 cm 高圆环、disc_collar 离地 4.5 cm、缝/门槛带 15.5/40 mm 过高 → 抬灯+换相位 0.39、平齐格栅、5 mm 平带、落地倒角裙环、缝 2.5 mm/门槛 6.5 mm | 8224→8184 | y max 0.3212→0.200 |
| greenhouse | **P0** 山墙 z>2.12 整片开口+8 悬空方块；**P1** 2 苗架实心盒吞 8 托盘 48 苗、脊压条多 1 块共面重叠 1 m 且悬空 5 cm、冷凝槽悬空 6 cm、4 滴灌线悬空、床腿短 1 cm、8 床沿杆悬空 6.4 cm、2 cross 杆离床 47 cm；**P2** 14 rib_foot 插天沟、手推车把手/屏幕悬空 → 加山墙玻璃/竖梃/弧压条、苗架改框架、压条落梁、吊卡/吊丝、床腿床沿落位、跨床撑、脚座内移、把手斜撑 | 25360→26612 | y max 4.0377→3.9971（压条落梁 −4 cm） |
| habitat_dome | **P1** 冠部甲板/16 螺栓/穹顶底环被壳体吞没、PRV/爆破片/排气管/吊环按旧基准低 6~10 cm、排气罩帽悬 3 cm、plenum 屋顶 2 cm 缝、吊环悬 5 cm → crown 抬 6 cm、crown 全套落甲板、管+0.11、屋顶 −3 cm、吊环落顶 | 35376→35376 | 不变（总高 5.565） |
| hab_link | **P1** foil_band 实心盘堵死 R0.92 通孔、cradle 方盒仅 0.4 m 接触（改 R1.03 鞍座）、straps 与环肋同位穿插（移 y=±2.47+扣块）、port_glass 凸 5 mm（内凹 10 mm）、standoff 外缘离壳 9 mm（加长 12%）；**P2** conduit/trunk_clip 压基础边 | 7124→7172 | 不变 |

**给验收方的口径**：4 件 m16 parity 例外均为修复目标本身（production_tent 轴向重建；hub_plaza 42 节点+高度 0.3212→0.200；greenhouse 压条 −4 cm；hab_link 17 节点平移 ≤3 cm），节点名/材质名/层级/原点/落地与其余几何指标全部一致，详见 `m6/REPORT.md` §4。

---

## 修复报告摘要（WP-M11 · m13 · watch_deck / teleport_pad / flag_mast / flag_cloth）

完整报告 `.ultramath/smy28e0d8/m13/REPORT.md`；数据 `m13/audits/`；预览 `m13/previews/{before,after}`；修复件 `m13/out/{watch_deck,teleport_pad,flag_mast}.glb`；脚本 `m13/scripts/rework_*.py`（复跑 `bash .ultramath/smy28e0d8/m13/scripts/run_all.sh`）。全部节点名/TRS/材质/贴图/bbox parity 0 差异；字节级确定性（同脚本两次 sha256 相同）；m16 闸全项 PASS（含 three r169）。

| 资产 | 关键缺陷（before） | 修复（after） | 数字 |
|---|---|---|---|
| watch_deck | **P0 32 座椅朝向错**：`at(u)=(sin,cos)` 与 `rot=+u` 不一致，弧端偏 86°；32 `seat_*` sy/sz 写反成 0.60×0.055×0.42 竖板；32 `back_*` 绕径向轴横滚 9° 且悬空 3.6–8 cm；6 件 `ring_loft` 未封口 bnd 392（tiers 内壁/4 footrail 内面/gutter）；6 端座 cheek 悬空；2 lantern 整组悬空 29 cm；内 2 柱顶端差 12 cm 够不到斜屋面且穿顶排座椅；8 gusset、36 divider（公式错位穿座位中心）、6 house_lamp 悬空；2 rail 整圆 44 段背面悬空；9 bollard_collar+3 tripod_pad 被埋；相机 7 件朝向偏 63–117°；3 共面 z-fight 面 | 全部按 `Rz(−u)` 正确朝向重建；坐板改水平(0.60×0.42×0.055)、靠背后仰并落到坐板/cheek；`arc_loft(closed)` 封口；看台弧 1.5→1.92；柱按屋面 BVH 量高、移位到座间空档±0.225/±0.675、柱脚上移踏面 1.80；扶手改 n+1 根落踏面（4 根柱位改抱箍）；lantern 立柱入屋面、house_lamp 灯颈入屋面；rail 改 63×8 段弧管收进端柱；collar/pad 抬到板面；相机/腿/填缝重建；隐藏接触面沉入 2–12 mm | bnd 392→0，悬空对象 41→0，分离 35→0，接触图 44→1 簇，共面 1439→132（余=z0 朝下底面），tris 39746→43606/45000，bboxΔ0，PASS |
| teleport_pad | **P0 16 toothglow 悬空 2.2 cm**；P1 deck/bowl 车削极点 0.1 mm 小环（bnd 32 + nm 202）；12 deckbolt 埋进承台(z<0.36)；8 rimglow 浮 6 mm；外圈 12 hex 浮 2.5 mm | 极点改真单点扇面重建；toothglow 改带底座环的灯柱沉入岛面；deckbolt +38 mm、rimglow −9 mm 落 0.36 面；hex 按碗面插值逐颗下沉 8 mm | bnd 32→0，nm 202→0，一致率 99.95→100%，悬空 15→0，接触图 16→1，sharp50 13.8%→7.9%，tris 8660→11972/25000，PASS |
| flag_mast | **P0 crank_grip 离摇臂 18.9 mm + bevel 过宽 48 零面积面/36 nm**；spike 同样 48/36；finial 浮 10 mm；shoulder 悬空 12 mm；两道法兰与上下杆段各 14 mm 缝（法兰组独立簇）；P1 cleat_horn± 浮 11 mm | 握把重建在摇臂外端；spike 重建 14 边 4 mm 倒角并加长顶进球饰；肩锥下延到 7.15；section0/1/2 延端穿过法兰；cleat_horn 下移 29 mm 入底座 | nm 72→0，退化 92→0，共面 54→0，悬空簇 1→0，一致率 99.34→100%，接触图 9→1，tris 4946→4602，PASS |
| flag_cloth | m1 记 nm 18 / m16 记 6（粗焊 1e-4 把 25 µm 邻近顶点合并） | 认证不改：1e-9/1e-6/2e-5 精确焊下 boundary 0 + nm 0 + 19620 边全 2 面共享（闭合 2-流形）；winding 100%；单簇；m16 闸 PASS；预览连续无撕裂 | tris 13080、KB 895、bbox 不变 |

**认证/证据要点**：m1 的 watch_deck「plate~bollard_collar 真可见 z-fight」已随 collar 抬到板面消失；watch_deck 剩余 132 对共面全部是 `drum↔plinth` 在 z=0 朝下的底面（贴地不可见）。watch_deck `deck_weave` 22² 贴图保留（0.024 m 周期→1.09 mm/texel，近景 1:1，3×256² 会超 maxImgMB=8）。测试记录：本会话无 view_image，before/after 用同机位 Cycles 渲染 + ASCII 亮度图 + 像素差统计 + 几何量测复核（详见 REPORT §0/§7）。

### WP-M4（m6）终版补记（替代上节中过期数字）
- 终版 m16 独立闸：**greenhouse / hab_link / habitat_dome = PASS（0 失败）**；hub_plaza 仅 `parity_bbox/origin`（y max 0.3212→0.200，移除 22cm 高 hazard 圆环；42 节点变换已改为 mesh 内烘焙、0 改动）；production_tent 仅 `parity_node_transforms/bbox/origin`（轴向错乱整件重建：y 0..18.54、z ±20.5，节点名 40/材质 4/层级/原点不变）。
- 复核修正：greenhouse 屋脊压条**并非悬空**（底 3.98 与脊梁顶约 4.00 有 2cm 嵌入，初版角点采样误报）；本轮 greenhouse 只修“第 7 块压条与第 6 块共面重叠 1.0m”，故 greenhouse bbox/节点/材质全部保持原值（m16 PASS）。原报告所述“压条落梁 −4cm / bbox y max 3.9971”作废，终版 bbox y max 仍为 4.0377。
- 终版 sha256 与全部数据见 `.ultramath/smy28e0d8/m6/REPORT.md` §2 与 `m6/audits/sha256_out.txt`（5/5 两次重建逐字节一致）。

---

## 修复报告摘要 · WP-M10 标识/路灯/遥测/通讯/望远镜（m12 · hazard_sign / lamp / telemetry_board / comm_dish / telescope）

> 完整版 `.ultramath/smy28e0d8/m12/REPORT.md`；修复件 `m12/out/*.glb`；脚本 `m12/scripts/fix_*.py`（公共 `rsbfix.py`）；数据 `m12/audits/`；预览 `m12/previews/{before,after}`（每件 3 视角，Cycles 700×860）。
> 结果：5/5 有修复件并从 `public/assets` 输入由 Blender 重建；m14 预算 5/5 PASS；three GLTFLoader 5/5 PASS；两次重建 sha256 逐字节一致；m16 独立闸 **4/5 PASS**（hazard_sign / lamp / telemetry_board / comm_dish PASS；`telescope` 仅 `parity_bbox/parity_origin` RETURN，因修正镜筒 40° 仰角必需，申请 waiver）；未改 public/assets、src、docs、tools。
> 口径：焊接(2e-5)后拓扑；悬空=焊接组件 BVH 接触图（重叠或 ≤2mm）非主组 + 射线奇偶区分 embedded/flush/FLOATING；埋没率=面心射线奇偶；共面 z-fight=异组件同向同面 2D 裁剪重叠（面积>1e-4 m² 且短边>4 mm）。本会话无 `view_image`（同 m2），目检用渲染仪测+剪影 ASCII+几何审计三通道，预览已落盘。

| 资产 | 主要缺陷（P0/P1） | 修法 | 关键前后数字 |
|---|---|---|---|
| **hazard_sign** | P0 `visor` 悬在 `visor_tab` 上方 26–54 mm；P1 `drip` 离底梁 3.5 mm；P1 `rail×stile` 角共面 24 对；P1 面板/层压板背面与框背同面 y=0.045；P1 4 脚筋在腿角互穿共面 | tabs 向上加高 z→2.225 咬入 visor（bbox 不变）；drip +12.5 mm 入梁；stile z 0.958–2.042（入梁 6 mm）+y/x 内缩 1.5/2 mm；body+laminate +6 mm 入框槽；脚筋径向截短至 0.058–0.120 | FLOATING 2→0，z-fight 24→0，nm 36→0，dup 16→0（m16），tris 2548 不变，bbox Δ4e-8，m16 PASS，12/12 贴图逐像素同基线（缺字 0、IoU 1.0） |
| **lamp** | P0 顶部总成 27 件/1288 tris 浮在杆顶上方 22.5 mm；P0 电池罐悬 52.3 mm 无支架；P1 PV 框/电池片/撑杆悬 19.6/4.8/31.1 mm；P1 finial 浮 12.6 mm；P1 滴水条 10.2 mm、headB 螺母 5.5 mm；P1 散热片离灯体 5/5.5 mm；P1 z-fight 58 对（banner 框角、压圈角、4 片百叶沿 Y 错叠且伸出盒背 20 mm、双 chevron 共面） | 顶部组下移 32 mm 入杆顶+焊箍；电池罐入杆 6 mm +2 钢箍；PV +y 95 mm 入臂、电池片沉 12 mm、撑杆改水平安装杆；finial 不动加钢制 socket（保 zmax 5.01）；滴水条入基座 4 mm；螺母入耳轴 6 mm；散热片 55→70 mm 桥接体/罩；stile 入梁内缩、压圈杆嵌角、百叶改 Z 向 2.285+40k、chevron 臂 0.145→0.118+下杆减薄 46 mm | FLOATING 9→0，z-fight 58→0，接触组 10→1，tris 9104→9904，bbox Δ0，LAMP_BASE 0.600×0.608/cx −0.114 逐位不变，m16 PASS；prim 15→8（同 8 材质合并） |
| **telemetry_board** | P1 `beacon_lens` 离底座 2.5 mm；P1 gusset×shell 共面 8 对；P1 rail×stile 角共面 8 对；P1 吊环仅擦吊耳板边；P2 visor×lip 端面共面 2 对 | 底座加高 15 mm（顶不动总高）+新增压圈 torus；gusset x/z 内缩 4.5 mm；stile 缩到 z 1.89–3.49 嵌于两梁间；吊环下移 20 mm 穿板 17 mm；lip 内缩 10 mm | FLOATING 1→0，z-fight 16→0，tris 4148→4596，bbox Δ8e-10，m16 PASS；屏幕开孔/11 贴图逐像素不变 |
| **comm_dish** | P0 `feed_tip` 球距 feed 轴 ~0.97 m 完全悬空；整件 208 tris 积木（14 边锥盘、8 边柱/座、6 边棒、无撑杆/无支架） | 整体重建 5 节点：抛物面封闭壳(R2.925,f1.918)+卷边+后毂+8 背筋；4 撑杆馈源锥+座块；发光镜+压圈；阶梯基座+8 筋；钢柱(法兰/12 栓/4 箍/线管+3 箍+盒/门/方位轴承/叉臂/俯仰轴/手轮+3 辐/悬臂)+后配重臂（承接 y_max 2.42 包络） | tris 208→12536，FLOATING 1→0，接触组 2→1，共面 0，z[-0.025,6.8776]，bbox Δ5.6e-4，m16 PASS，节点/材质/TRS 全同 |
| **telescope** | P0 量纲 bug：tube/cell/dew_shield/counterweight 倾 15.2°（应 −40°）、focuser 131.8°、finder −99.4°、aperture 水平；P0 封口实心筒吞没 aperture+3 baffles（埋没 0.53–1.00）；P0 handle 全埋(1.0)；P1 finder 半埋、2 mount 悬空 41.5/49.7 mm、dovetail 埋筒、遮光罩↔筒 32.7 mm 环缝；P1 raw 退化面 256 | 按精确 +40° 管轴重建 8 节点（footing/pier/feed/yoke 原样）：空心 lathe 筒+过渡收口+卷边遮光罩；暗物镜+阶梯压圈；3 道环形光阑外缘入壁 6.5 mm；2 镜箍+燕尾板+锁栓；曲面肩垫提手；径向调焦座（法兰/6 栓/抽管/锁环/目镜杯/双旋钮）；finder 鞍环×2+立柱×2+脚垫；配重杆+2 配重+尾帽 | raw 退化 256→0（m16 144→0），nm 176→0，UV 退化 234→0，法线一致 99.26→100%，FLOATING 3(+4 埋没)→0，接触组 8→1，tris 11812→15580，z_max 3.9684→4.0302（+6.18 cm，遮光罩口回到正确 40°），m16 RETURN 仅 parity_bbox/origin（waiver 申请） |

**跨件结论**：
1. 本轮 5 件共修掉 16 个真实悬空/埋没组（hazard 2、lamp 9、telemetry 1、comm 1、telescope 3+4 埋没）、80 对共面 z-fight（24+58+16→0，其中含 lamp 百叶沿 Y 错叠 4 片这一设计/实现错位、telescope 256 退化面、telescope 整套 15.2° 错倾量纲 bug）。
2. 文本：hazard_sign `hazard_face` 等 12 图、telemetry 11 图、telescope 12 图与基线**逐像素相同**——字形/裁切不变（缺字 0、墨迹 IoU=1.0 由像素恒等传递）；comm_dish/lamp 无贴图。
3. 运行时契约：hazard_sign/lamp/telemetry 世界 bbox Δ=0（lamp 为 LAMP_BASE 与 light_warm 材质集均逐位不变）；comm_dish 保持 x±2.925、y[-1.427,2.420]、z[-0.025,6.8775]；telescope 仅 z_max +6.18 cm / y ±5 cm（镜筒 40° 修正），footprint x 不变、runtime 无旋转。

---

## m5 · WP-M3 星舰/着陆器/发射设施装配精修（olm / high_bay / launch_tower / lander / starship_stack）

**结论：5/5 已修复，m14 预算闸 5/5 PASS、verify_outputs.py PARITY_VERIFY PASS、three r169 GLTFLoader PASS、二次重建 sha256 逐字节一致。** 详见 `.ultramath/smy28e0d8/m5/REPORT.md`（out/、scripts/rework_*.py、previews/、audits/）。

- **olm（P0 整机错轴）**：16 bollard/24 喷嘴在竖直 XZ 环、4 clamp 叠原点（1176 非流形/256 退化/1600 重复/共面 2481.9 m²）。重建 r=22 环形发射台（r=8 火焰孔+暗井+钢包边+警示带+16 甲板板+4 clamp 基座+螺栓）、16 bollard、24 喷嘴（环 18→19 m 相位 +7.5° 避开 runtime clamp r=17.16）、4 组 clamp（基座/铰耳/销/夹臂/夹爪/液压）、3 水环。**保持 remap 前坐标系**（src assets.js `alignLaunchFurniture('olm')` 做 `p.set(x,-z,y)`、clamp×1.43、删 water_ring、nozzle y=2.65）；three r169 实测 runtime bbox x[-22,22] y[0,4.64] z[-22,22]、minY=0。tris 12704→21544，runtime 体检 boundary 1408→24、nonmanifold→0、degen→0、dup→0、coplanar→0、floating 37→0。
- **high_bay（P0 整机错轴）**：墙成水平板、柱/屋面半埋、门/桁架/通风/灯散开、门洞差 2 m、滑轨穿墙。重建 40×30×30 落地厂房（6 分板墙+柱础/压顶/肋/8 高窗、4 角柱、42×32 屋面+封檐/立缝/屋脊通风/落水口、5 榀桁架、3 空调机组、4 航障灯、17×20 滑门+双高架滑轨+门框）。tris 5592→17808、verts→18640、nonmanifold 26→0、degen 192→0、floating 5→0、coplanar 19.9 m²（y=0 隐蔽接触面）、bbox y -0.04..33.77。
- **launch_tower（P0 整机错轴）**：角柱在 z=-81、斜撑散在 z=0、平台变竖墙、夹臂落地（3256 重复/2512 非流形）。重建 151 m 双柱格构塔（26×8×20 基座+楼梯+设备柜、8 圆管角柱+箍、72 根双面斜撑+12 层交叉支撑、6 层平台+12 段栏杆、y=141/126 两副夹臂（抱柱滑车+4 段箱形臂+夹爪+液压缸）、塔顶灯）。tris 12984→15776、verts→22508、nonmanifold→0、dup→0、floating 33→0、coplanar 6742→6.77 m²（隐蔽）、bbox y 0..150.93。
- **lander**：P0 obase 半偏移（24 保温毯只铺半面且悬出 0.32 m、风挡/勤务板/散热板/箱牌半偏、玻璃-框共面 307 对/1.21 m²）+ `lander_body` join 残留 172° 旋移；P1 4 灯悬空 9 cm、2 天线杆离舱顶 20 cm、2 示廓球离杆 24 cm、4 储箱阀埋进球内、3 螺栓悬空、1 线缆悬浮。重建贴合八边形壳体的保温毯 24+束带 24、勤务板 4+16 螺栓、箱牌 4+箱箍 8、斜置风挡 3（框/玻璃/内暖光错面）、散热板 3+21 鳍、灯罩 2、识别带 2、球面外储箱阀 4、舱顶锚固天线 2、灯支架 4、U 形线缆环；节点变换烘平归零。tris 19564→20292、boundary 0、nonmanifold 2=2、floating 16→0、coplanar 1.21→0.159 m²（−87%）、bbox 仅 z_max +0.03 m、mats 16=16。原点保留：raw min-y 1.614/x 中心 0.64 为 snap_datum 错算偏移，但 props.js 固定 `rotation.z=1.45/x=0.25/dy=0.45` 绕原点翻倒，改贴地会平移游戏内残骸数米并改 lot('dawn7') 占地 → 保留世界坐标（REPORT §1.4）。
- **starship_stack**：审计 0 悬空；40 负体积=有意内衬壳；hot_ring y=69.90 跨 68.80..71.00 零间隙；C13–C16 全 True；coplanar 13.5 m²=襟翼根部圆柱内端盖（隐蔽）；nonmanifold 48=相邻段端盖（隐蔽）。修复：10 条悬空开缝焊缝带→44 边闭环嵌入（消 1120 开边界）；尾裙-推力盘透缝→32 边唇环；4 整流罩开口→8 六边形过盈端板。tris 41700→44580（≤45000）、verts 53662→61364、boundary 5530→4410（−20%）、nonmanifold 48=48、floating 0、bbox Δ=0、63 节点名/父级/TRS 全不变、12 材质不变。
- **复跑**：`PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m5/scripts/rework_<name>.py -- .ultramath/smy28e0d8/m5/audits/before/<name>.glb .ultramath/smy28e0d8/m5/out/<name>.glb`；`python3 docs/GDD-refs/m14/art_budget_check.py --repo . .ultramath/smy28e0d8/m5/out/*.glb`（5 pass）；`python3 .ultramath/smy28e0d8/m5/scripts/verify_outputs.py`；`.scratch/node/bin/node .ultramath/smy28e0d8/m5/scripts/three_load_check.mjs`。
- **未验证**：无浏览器实机帧；olm/high_bay/launch_tower 属 10 件未加载库；olm raw bbox 为 remap 前坐标（运行时看 `build/olm_runtime_sim.glb`）。

---

## m8（WP-M6 储罐/管路/发生器）修复摘要（追加；详见 `m8/REPORT.md`、`m8/audits/gate_*.json`）

- **交付**：`m8/out/{pipe_kit,tank_farm,cryo_tank,lox_stand,portable_generator}.glb`。m14 预算 5/5 PASS；m16 闸（含 three r169 载入）**pipe_kit / cryo_tank / lox_stand / portable_generator = PASS**，**tank_farm = RETURN 仅 `parity_bbox,parity_origin`**（删除埋地球冠致 bbox ymin −5.5→0，属 P0 缺陷修复：该件 `tris 29,432>25,000` 原 FAIL → 22,940 PASS，共面 24→0，悬空 7→0；请裁定豁免）。4 条重建脚本两次运行 sha256 逐字节一致。
- **tank_farm**（m1 台账 P1 需运行时复核；原 P0 预算超限）：130 节点/6 材质不变，逐节点重建：立罐=筒体+盘形底/椭球顶封头+加强圈+环形基础+裙座+顶部平台/栏杆+爬梯+人孔；出口法兰+弯头接入移出罐体外的总管（x=−32/−16.5,y=1.40）+支座；每罐阀门带阀杆手轮；卧式缓冲罐改单张闭合回转面并各自归位 z=±25（原 buffer_0/1 完全重叠、共面 209.9 m²）；地面 80×0.5×80。bbox 仅 ymin −5.5→0。
- **cryo_tank**（m1 P0 悬空 31 岛）：修 11 类实测纰漏：爬梯安全笼 7 个竖环错向+3 根立带悬空 0.4 m → 5 道水平整圆箍+立带+连杆；derrick 4 件浮空 6.8 cm → 托架+抱箍+斜撑；PRV 排放口 ×3 下沉 4.8 cm；25 个 LOX-02 字/危险牌/数据牌/仪表列背板由切平面平板改贴合保温套弧板并整列旋到各自方位；6 根浮空桥架横档删→电缆管 4 处径向支架；2 根错向平台斜撑重建；灯座+灯臂延管；2 块阀岛托架加连接板。tris 37,324→37,436，绕序 100%→99.94%（闸容差内），UV 退化 1216→0，共面 308→321（192→204，闸容差内 PASS），bbox 0。
- **lox_stand**（m1 P0 悬空 4 岛）：`valve` 下沉 0.09 m 坐入阀箱并加阀杆手轮；`branch_±` 朝向错（横切）重建为沿 u=(0.894,−0.447) 承插管，`blind_±` 盲板盘+凸台+6 螺栓落位（原浮空 2.5 cm）；重建 5 对象按实测每材质 UV 尺度逐三角盒投影 UV（修 17 个退化 UV）。tris 21,064→21,228，bbox Δ0.0002，闸 PASS。
- **portable_generator**（m1 P0 共面 0.0117 m² + P1 悬空 1 岛）：删 +x 通风板 61 对正反重合细缝唇片的朝内片（精确重复面 61→0，nm 131→75）+ 删后壁内隐藏悬空 2 三角板；法线/UV 字节保留（前后渲染 PSNR 97–99 dB）。残留：控制面板 17 对≥1 cm² 叠板（17→17 不劣化，闸 PASS）。
- **pipe_kit**：**认证无可见纰漏，原字节复制**（boundary 942 = 两端插座开口有意开壳，双面白名单；0 悬空/0 退化/0 重合；闸 PASS）。
- 未改 `public/assets/`、`src/`、`docs/`；未 git 操作。

<!-- m16-start -->

## 独立审计 / 质量闸（WP-Q3 · m16）

**结论（2026-12-25 01:23 UTC）：61 件候选 49 PASS / 12 RETURN；13 件 PASS 带 waiver（详见 m16/REPORT.md 与 QA-SCORECARD.md）。**

- 独立纯 Python 审计（0.1 mm 焊接，glTF 世界空间）基线与 61 件候选：`m16/audits/baseline_51.md`、`baseline_defects.md`、`gate/*.json`。
- 纠偏：协调者 boundary 大数是 glTF 拆点假象（astronaut/greenhouse/sol_rover/drone 焊接后 0）；真问题见 baseline_defects.md（退化/重合/非流形/悬空/同向共面）。
- 质量闸 `tools/qa/glb_quality_gate.py`（正负自检 13/13）：GLB 合法性 + m14 预算 + 节点/材质/bbox/原点/朝向 parity + 几何指标不劣化（退化=0；同向共面≥1cm² 对/面积；悬空分量；边界/非流形/重合/法线/UV） + three r169 GLTFLoader 载入/bbox 交叉核对。
- 独立复验：Blender 第二 oracle 交叉核对全部 PASS 候选逐项一致；Cycles clay before/after 抽检 18 件（`m16/previews/`、`m16/audits/spot_previews.json`）；贴图 61 件全 NO_IMAGE_CHANGE。
- 未决 RETURN：m14/hub_lounge、m14/hub_storage、m3/crew_rover、m3/roadster、m3/rover、m3/sol_kite、m3/sol_truck、m5/high_bay、m5/lander、m5/olm、m9/gantry_service、m9/solar_array。

<!-- m16-end -->

---

## m14 · WP-M12 GDD-assets 源库预制件抽查修复（hub 预制件 ×8 + hub_shell_v1 总装 + cargo_pod + winch_module）· 摘要（d15）

**结论：11 件修复件交付 `m14/out/`（含 1 件总装重装）；m14 预算 11/11 PASS；three r169 GLTFLoader 11/11 PASS；97/97 接触/缺陷断言 PASS；两次独立重建 sha256 逐字节一致；内嵌贴图 11/11 逐字节同基线；m16 独立闸 9/11 PASS，hub_lounge/hub_storage 仅 parity_bbox/origin RETURN（修缺陷必需，申请 waiver）。** 详见 `.ultramath/smy28e0d8/m14/REPORT.md`；脚本 `m14/scripts/{gdd_audit.py,rsb_fix_kit.py,rsb_prefab_fixes.py,fix_*.py,verify_repairs.py,three_load_check.mjs,run_all_repairs.sh}`；数据/表 `m14/audit/{audit_all46.json,out_audit.json,out_metrics.md,AUDIT_SUMMARY.md,budget_out.txt,verify_repairs.json,determinism.txt,m16_gate.txt}`；预览 `m14/previews/{before,after}`（25 对）。

**全库 46 件体检**（`m14/audit/AUDIT_SUMMARY.md`，Blender bmesh 1e-5 焊接；ZF=同向共面且 BVH 双侧未遮挡面积）：除 11 件修复件外，仅 12 件 `npc/*_miner_*`+`*_engineer_lod1` 与 `hub_lights`/`hub_planter` 拓扑干净；其余有明确缺口：
- **P1 待修（他族）**：`crane/overhead_crane` 0.904 m² 可见共面（262 对）、`overhead_crane_lod1` 1.344 m²；`vehicles/sol_mule_lod1` 焊接后 **21,001 条开边界边**（LOD1 抽面后全为开口壳，建议重制）；`modules/a4_fit_t8` 继承 T-8 1,287 非流形 + cargo_pod 7；`signs/sign_panel|_en|storm` 各 4 条框角非流形、`signs_kit` 36 条（且 2048 图集按 prop_kit 预算类别失败，m6 已记录）。
- **P1/P2 本库小缺口（未在 top-10 范围）**：`hub/hub_duct` 0.318 m² 同向共面全在 duct_main×fan_house 顶面 z=−0.30（总装中被告警吊顶遮挡，独立可见，建议顶面下沉 2mm）；`hub/hub_walls` 0.010 m² 腰线压顶角顶面（z=1.38）；`npc/*_engineer_lod0` 4 件各 1 条头盔区非流形边；`hub_lights` 洗墙灯/信标离墙 3.5–5cm；`hub_planter` 罐底离地 2cm/花盆 1cm/灯条 0.5mm。

**修复件（缺陷→修法→前后）**：
- **hub_storage**：P0 3 箱悬空 135mm 且 2 油桶(0.59 底)与箱穿插；2 木箱+2 桶悬空 55mm → 全部落层板，散桶移到机架前地面；P1 交叉斜撑 16 对/0.3148m² 共面 → 错层 26mm + 新增贯穿六角螺栓 ×2；ZF 0.3148→0.3001（余为贴地底面 z=0，总装隐蔽）；bbox z_max 2.23→2.175（waiver）。
- **hub_lounge**：P0 壁架 1.30m 沿 X 错向（横伸至 x=2.27，餐边柜 1.93）+ 5 件架上物/托架悬空 35–57mm、桌上屏 `slate_face` 竖直插穿桌面 16cm → 壁架转 90° 加宽至 0.30m、托架改托块、物落架顶、屏放平嵌石板；ZF 0→0；bbox x_max 2.27→1.93（waiver）；材质 7/节点 56 同。
- **hub_console**：P0 3 台显示器整组悬空 14–16cm（立杆未接桌）+ 2 凳柱悬空 50mm；P1 吊屏 5mm → 立杆延到桌面内 25mm + 新增 3 个穿线法兰；凳柱延入底座；ZF 仅剩贴地 0.1438（隐蔽）；bbox Δ=0；m16 PASS。
- **hub_window**：P1 3 窗闩悬空 25mm、窗棂交叉 24 对/0.0121m² 共面、3 百叶无接触、雨篷离墙 20mm → 窗闩+25mm 贴玻璃、竖棂内缩 4mm、百叶延入窗楣、雨篷后移 22mm 入墙（`eyebrow_f` 加厚保持外沿 0.71、bbox 不变）；ZF 0.0121→0；m16 PASS。
- **hub_wayfind**：P1 灯箱/公告栏框角 63 对/0.0648m² 共面；P0 吊牌悬 5mm、2 斜撑离墙 6.6mm/离臂 1mm、2 洗墙灯离墙 15mm → 竖框内缩 5mm、公告栏竖框对接、吊牌托下移 10mm、斜撑 (0,−40,+10)mm 入墙入臂、洗墙灯入墙；ZF 0.0648→0；bbox Δ=0；m16 PASS。
- **hub_ceiling**：P1 檐口 4 角 0.0272m² + 检修框竖条 0.0013m² 共面、检修板四周 5mm 浮缝 → 侧檐内缩 6mm、竖框内缩 3.5mm、检修板放大 0.95×0.95 搭接 15mm；ZF 0.0285→0；bbox Δ=0；m16 PASS。
- **hub_floor**：P1 琥珀导引嵌条交叉同顶面 14 对/0.020m² → 三层嵌条（0.010/0.008/0.006）；ZF 0.020→0（余 0 面积角点）；bbox Δ=0；m16 PASS。
- **hub_portal**：P1 门扇横档×立梃 + 招牌框 12+ 对共面、4 轨道托架离轨 55mm、2 招牌托架离墙 10mm、2 拉手离门 16.5mm → 横档减薄内缩+端部缩 4mm、竖框内缩、托架加长桥接、拉手后移 23mm、导轮加宽；ZF 0.2668→0.0916（余 4 对为 jamb×threshold 贴地 z=0）；bbox Δ=0；m16 PASS。
- **cargo_pod**：P1 7 条 4 面非流形（筒身顶盖/盖体底盖两张 0.308m² 重合内表面）→ 删两内盖成单一闭合流形；2 顶筋悬 8.4mm → 下移 12mm；贴花 4–7mm→1–3.5mm；nm 7→0、boundary 8（贴花有意）不变、bbox Δ=0；m16 PASS。
- **winch_module**：P0 顶拉杆悬空 39–49mm；P1 4 滚轮在笼内悬 4–11mm、2 上销轴浮 5mm、2 撑脚仅搭 1mm → 拉杆下落 39mm 搭两颊、滚轮加长入杆/入颊 4–6mm、销轴下移 9mm、撑脚内移 10mm；bbox Δ=0、指标不变；m16 PASS。
- **hub_shell_v1**（总装重装，由 12 源模块 + 共用修复函数）：可见 ZF 236/0.3539→48/0.1205（余 0.0896 为贴地底面被地板遮挡、0.017 为未修 duct、0.010 为未修 walls）；非流形 43→39（均 join 贴合点，逐件为 0）；`hub_lounge` 锚点 x −7.90→−8.00 使其背板/挂画贴墙；复刻基线 8 个节点局部变换（含 leaf 四元数）；bbox Δ=0、8 材质/9 节点全同、duplicate faces 0；因 prop_kit 30k 顶点预算未追加倒角（倒角在 8 件预制件 out 交付）；m16 PASS。

**复跑**：`scripts/run_all_repairs.sh`（11 件，约 45 s）；`python3 docs/GDD-refs/m14/art_budget_check.py --repo . m14/out/*.glb`；`.scratch/node/bin/node m14/scripts/three_load_check.mjs`；`PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python m14/scripts/verify_repairs.py`；`python3 tools/qa/glb_quality_gate.py --no-node m14/out/<n>.glb docs/GDD-assets/<dir>/<n>.glb`。
**未验证**：无浏览器实机；本会话无 `view_image`（用渲染仪测+剪影 IoU/ASCII+97 条几何断言，预览落盘）；`hub_lounge`/`hub_storage` bbox waiver 待 m16 登记。

### m5 · 复核补丁（非 parity 几何回归清零，m16 闸 5/5 PASS）
- **lander geo_uv**：3724→**0**（base 372）。`rework_lander.py` 对所有 UV 面积退化面按法线主轴盒式投影（1970 面，原基线 UV 保留）；几何/坐标不变；verts 26267→26688、KB 956→969、tris 20292；gate geo_uv PASS。
- **olm geo_boundary**：24→**0**。火井底 lathe 改 32 段闭合旋转体（外缘嵌入混凝土 6cm）；runtime-sim boundary 0 / nonmanifold 0 / degen 0 / coplanar 0 / floating 0，bbox x±22 y[0,4.64] z±22；three runtimeOlm runtimeOk=true。附：修 `kit.finish` 材质槽 bug（原 `materials.clear()` 在 to_mesh 后把面 material_index 清零 → olm/high_bay/launch_tower 每节点仅首材质）；olm 保持单材质/节点（alignLaunchFurniture 的 startsWith 规则会把多 primitive 的 `_0` 子网格二次变换）；high_bay/launch_tower 已按设计分材质并重建。
- **high_bay geo_coplanar_overlap**：同向共面≥1cm² **240→0 对 / 23.05→0.00 m²**（base 8 对/0.002 m²，gate PASS）。用 2–12cm 错层/沉入消除：四墙柱础 top/bottom (1.50,-0.06)/(1.52,-0.08)/(1.54,-0.10)/(1.56,-0.12)、墙蒙皮顶/底 (29.90,0.80)/(29.88,0.84)/(29.86,0.88)/(29.84,0.92)、压顶逐墙错开、柱础 -0.05..1.80、门颊 -0.03..0.34、屋面 X/Z 封檐 0.32/0.34、立缝肋底 31.485、桁架支座底 31.49、空调座底 31.475/机身底 31.57、滑门 0.10..20.0 + 吊架厚 0.24 + 轮厚 0.18、滑轨 y=20.60 + 下梁顶 20.85、窗玻璃外凸 0.085。tris 17808、verts 18640、boundary 0、nonmanifold 0、degen 0、floating 0、bbox y -0.12..33.77（墙脚/柱础沉入地面 12cm）、KB 525；全量 coplanar 241 对（warn；base 122）、opp-contact 223 对/18.98 m²（面积小于 base 79.05，warn 非必须）。
- **launch_tower** 随 kit 材质修复重建：几何/指标不变（tris 15776、boundary 0、nonmanifold 0、SAME coplanar 132 对/6.77 m² ≤ base 488/3119 PASS），KB 686。
- 最终：m14 5/5 PASS；m16 闸（+waivers.json）5/5 QUALITY GATE PASS（仅剩已接受 parity_* waivers）；verify_outputs PARITY_VERIFY PASS；three r169 THREE_LOAD_CHECK PASS；二次重建 sha256 全同；4 件变化资产 after 预览已重渲。详见 `.ultramath/smy28e0d8/m5/REPORT.md §4`。

---

## m3 · WP-M1 载具硬表面车身缝合与轮拱/座舱过渡（crew_rover / sol_rover / sol_truck / roadster / rover / sol_kite）· 修复摘要（d8）

**结论：6/6 修复件 `m3/out/*.glb`；m14 预算 6/6 PASS（`rover` 由 FAIL→PASS）；m16 独立闸 3/6 完全 PASS（sol_rover/sol_truck/sol_kite），其余 3 件几何/材质/预算/three 载入全 PASS，仅 parity_bbox/origin（+rover 的 6 个 wheelpivot +0.03 与 light_red 并入 light_amber，预算 maxMats=12 必需）申请 waiver；两次重建 sha256 逐字节一致。** 详见 `.ultramath/smy28e0d8/m3/REPORT.md`；脚本 `m3/scripts/{fixlib.py,fix_<asset>.py,geo_audit.py,glb_diff.py,render_views.py}`；数据 `m3/audits/{before,after}_*.json,budget_{before,out}.txt,gate/*.{txt,json},sha256_out.txt`；预览 `m3/previews/{before,after}`（成对同构图 700×860 Cycles）。

**关键发现（可复用的缺陷模式）**：
- **`bolt_ring` 单向偏移**：`c + a*h` 对法向 +y 的螺栓环把 +y 轮毂螺栓整体推到轮毂面外 5 mm、−y 侧埋入 23 mm（crew_rover 24+36 颗；sol_truck 轮辋螺栓浮 10 mm）。修法：按 ±侧分别平移入座。
- **`band()` + solidify 外扩**：`build_vehicles/sol_flight/build_roadster` 的 `band()` 以 R 为内径却 `solidify(offset=+1)` 向外长 → 肋/裙/纵梁/窗棂/花纹块全部比设计半径大一个厚度而悬在壳体/胎冠外（crew_rover 花纹块边缘 25 mm、4 肋 12–20 mm、窗棂端头离穹顶 80 mm）。修法：逐顶点径向重映射到壳体/胎冠/穹顶（嵌 3–4 mm）；花纹块需沿轴向细分 ≥3 段才能贴冠。
- **轮辐/轮辋被埋**：roadster 实心胎+实心辋，5 轮辐全埋在辋体里（轮辐 0 可见）；crew_rover 中轮 `boss_x0` 在摇臂下方 0.48 m 无垂向吊耳（原来只靠花纹块碰巧扎进差速杆）。修法：重建环形胎+碟形辋并外移轮辐；补铸吊耳。
- **`bmesh uv-sphere` 面序不确定**：`bmesh.ops.create_uvsphere` 两次运行面/点序不同 → rover 输出字节不一致；用坐标字典序规范化（canon_mesh）后两次 sha256 相同。
- **m16 口径提醒**：`degenerate_tris` 阈值为 area2≤2e-12（极严，sol_truck 664 个 bevel 细面、roadster 缝线条 12 个）；**0.1 mm 位置网格焊接**会把贴合面/同心顶点跨件合并出 nonmanifold/duplicate（roadster 缝线条 12→bevel 3.5mm 重建成干净盒后 nm 16→0）；螺纹/花瓣等微件不要用 bevel=半厚（clamp 出零面积面）；`bake_auto_smooth` 用「全部 smooth + 按角度标 sharp edge」可复现原法线且不加 modifier（保持 T8_wheel/滑阀等共享网格实例化，避免导出时被复制成 4 份超预算）。
- **数值**：sol_rover 退化 104→0（sensor_pan 8 + sol_chassis 96，薄格栅条/细天线杆 bevel clamp）；sol_truck 27 浮空→0、deg 664→0、nm 2500→1280；crew_rover 浮空 56→0/58 分量→1、扎地 −19.8→+0.2 mm、bbox Δ x −35 mm（梯轨）+y +20 mm（落地）；roadster 分量 9→1、nm 16→0、Starman 穿顶 0.339 m 收进座舱（bbox y_max 1.595→1.256）；rover 38,468→24,676 tris / 43,964→28,555 verts / 13→12 mats、扎地 −30→0 mm、分量 19→1、边界 37→0、可见共面 206→38。
- **未修（有据）**：sol_kite 64 nm（轮毂内交叉辐条端面，被轮毂柱包住）+ 滑橇离地 7.5 mm（保留 bbox 零变化→闸 PASS）；crew_rover 4 肋接缝 nm（基线即有）；sol_rover 1,837 背靠背端盖共面（隐藏内面）；sol_truck 1,280 nm（贴边蜂窝板）；roadster/rover 基线重复面与共面与基线持平（m16 PASS）。
- **待办**：sol_rover 集成时需更新 `verify_asset_code_contracts.py` C02 的 sha256 基线（语义断言 C09–C12/C27/C28 已手工核对全部满足）；`light_red→light_amber` 已在 rover 上记录（pros.js 对 rover 仅重染 rover_white/rover_alu/rover_hub/solar_cell，均保留）。


## 修复回报（WP-M7 · m9 · overhead_crane / gantry_service / solar_array / feeder_pillar / reactor_tap）

**结论**：5/5 修复完成；悬空装配簇 **83 簇/337 分量 → 0/0**；m14 5/5 PASS；m16 独立闸 4 PASS + gantry 仅 parity_bbox/origin（y_max 3.305→3.05，唯一超界来源=21 个错位 0.55 m 的管卡环；详细论证见 `m9/REPORT.md §1.2`）；three 载入 5/5；节点/材质名 5/5 一致；solar/reactor/overhead/feeder 节点局部 TRS Δ=0；两次构建 sha256 相同。

| asset | floating 簇/分量 | tris | bboxΔ | 关键修法 | m16 |
|---|---|---|---|---|---|
| overhead_crane | 8/24→0/0 | 22780→22780 | 0 | 端车盖板/螺栓/加强筋/缓冲件嵌入 6–14 mm；4 根 `et_xbeam` 由空腹移到斜撑交点 z=−0.43 并加长接两端斜撑；8 颗拼接螺栓嵌入拼接板 | PASS |
| gantry_service | 42/249→0/0 | 33712→34048 | y_max −0.255 | §7 全部重造（240 分量删除：12 吊杆悬空、12 串悬空、4 相导线悬空）→6 组横担绝缘子+6 根连续扫掠导线；删 10 根穿柜鸟线→加 52 鸟刺；电缆桥架 10 处 0.15m 断缝补 30 拼接板 + 7 吊架；4 梁下灯具悬空 1.067m→5 根横担梁；6 首瓷裙悬空 2.25cm→基座+芯杆；8 根悬空铜管→24 管+24 法兰座；21 卡环错位 0.55m→按管重造 +7 鞍座；18 加劲肋补焊上下翼缘；梯脚落地（原悬 0.24m 于基础顶）+平台托板；4 标志立柱座板/腹板/横臂/灯座；侧框 60→54mm 消共面 | RETURN：仅 parity_bbox/origin（§1.2） |
| solar_array | 12/12→0/0 | 288→8112 | 0 | 288-tri 占位件整件重建：基座/法兰桅杆/屋脊/4 斜撑/2×60 电池片/边框/汇流条/背梁/接线盒/LED 条；节点 TRS、6 材质、bbox（x±0.8625,y±4.92,z−0.005..3.59315）精确不变；共面 0→0 | PASS |
| feeder_pillar | 3/3→0/0 | 3584→3684 | 0 | 三块门面件 −5mm 嵌入（原 4mm 悬空）；屋顶/箱体楔形缝 0–21mm→加同坡度檐口；线管离地 4–8mm→2 管座落地；`warn` 重建（原 16 零面积三角）；新面 UV 盒投影（uv-degenerate 16→0） | PASS |
| reactor_tap | 18/49→0/0（另主簇 50 分量整体悬空） | 8524→9980 | z_max −0.0002 | 芯杆下延入 conservator；drum 基座环+8 锚栓（20mm 悬空）；8 压块径向嵌法兰（27mm 悬空）；吊环辐条+毂；笼架改竖直落地（原斜 13.75°/悬 30cm）+ 顶箍 R0.60→0.72；护栏立柱移四角（原与笼杆相撞）+落地法兰；下段 4 套筒/底板/顶箍/8 肋（leg_* 不动，运行时拉伸仍落套筒内）；102 节点 TRS Δ=0；新面 UV（uv-degenerate 1944→0）；运行时注意：`alignLaunchFurniture` 拉伸后外观未实机复核 | PASS |

产物：`m9/out/*.glb`、`m9/scripts/{run_builds.sh,build_*.py,blib.py,audit_geo.py,contact_audit.py,final_audit.py,three_load_check_m9.mjs,preview_m9.py}`、`m9/previews/`（20 张）、`m9/audits/`（geo/contact/budget/gate/contracts/final_metrics/preview_diff）。
复跑：`bash .ultramath/smy28e0d8/m9/scripts/run_builds.sh`（全量重建）；详见 `m9/REPORT.md §3`。
提醒：本会话无 `view_image`，目检用 ASCII 仪测 + 像素 diff 热图 + BVH 接触/共面 + m16 闸替代；预览已落盘请协调者目检。`solar_array` 为整件重建（src 无引用）；`gantry` bbox 变更仅由修掉错位管卡环引起，C20/verify 契约不受影响（已复算）。

### 视觉目检 · v6 终检快照（m2，01:52 UTC；50/51 有 out，`flag_cloth` 无 out）

- 全库 50 件合计（基线→终检）：退化面 128→2、悬空 244→69、可见共面 9,937.7→2,092.9 m²（−79%）、朝下共面 2,558.5→678.6 m²、边界 10,743→9,122；新增：绕向不一致 0→48（cryo_tank 32、greenhouse 16）、反转闭合壳 1→164（solar_array 94、tank_farm 52、spaceport_gate 8、gate 7、roadster 2、sol_tower 1）。
- 我的指标无遗留 32/50 件；遗留 18 件按严重度：tank_farm（反转壳52+可见共面512.9 m²+float5）、sol_tower（可见共面525.6 m²+反转壳1）、sol_districts（可见共面103.7 m² vs 56.3 新增 hab_stone~hab_wire +Z 7.68 m²、bnd/nm 未降）、solar_array（反转壳94，m9 abandoned）、lander（整体 zmin=1.614 离地 + float12）、high_bay（nm15+可见共面8.6+zmax33.77）、launch_tower（可见共面 6568.6→140.3 已大改，余 platform 自共面/axis0.81/rightE9496）、olm（float9 运行时复核）、cryo_tank（inc32）、gate（反转壳7）、spaceport_gate（反转壳8）、rover（丢材质 light_red；tris 已回预算）、roadster（反转壳2+zmax 1.595→1.256）、hub_plaza（可见共面17.4 vs 5.3）、gantry_service（可见共面11.1、nm40，m9 abandoned）、greenhouse（float38+inc16）、habitat_dome（float3+nm20 未变）、portable_generator（deg2+nm75 未变）、overhead_crane（可见共面2.87 未降）。
- 逐件表：`m2/data/final_status.md`、`m2/data/after_compare.md`；候选快照副本 `m2/data/after_glb/` + sha16 `m2/data/after_snapshot.json`；修复件预览 `m2/previews_after*/`。
