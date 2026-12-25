# m6 · Round 8 — `mega_holotower.glb` 全息广播塔（holotower_assembly）

**结论**：单节点 `holotower_assembly` 已交付并通过全部自检（预算 / 调色板 / three_load / visual_audit / 确定性 / 预览）。
本目录之外未改动任何文件；未触碰 `public/assets`、`src`、`docs`、`tools`、`index.html`。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/mega_holotower.glb` | 成品 GLB（单节点 `holotower_assembly`，1,350,568 B） |
| `out/tex/mega_windows.png` | 640×640 ×8×8 窗格自发光平铺贴图（16 m UV 瓦片 → 2 m 窗格） |
| `out/tex/mega_ads_atlas.png` | 1024×1024 mega_ads 图集：两块 328×1024 竖屏（A: SKYCAST 天穹广播 青白；B: HOLO-NET 全息信号 品红琥珀） |
| `scripts/gen_textures.py` | 两张贴图生成器（固定种子 / 无时间戳，可重跑） |
| `scripts/build_mega_holotower.py` | Blender 5.2 建模+导出脚本（固定常量，无 RNG） |
| `scripts/check_mega_holotower.py` | 自检脚本（预算/调色板/发光参数/节点/UV/闭合壳/广告 UV） |
| `scripts/preview_holotower_night.py` | 夜景预览机位脚本（Cycles CPU，无后期合成） |
| `scripts/va_dump.py`, `scripts/va_summary.py` | 审计全量 dump + 汇总（coplanar/loose/floating 全量，仅本地用） |
| `audits/audit_mega_holotower.json` | 官方 `visual_audit.py` 输出 |
| `audits/coplanar_all.json` `loose_all.json` `floating_all.json` | 全量 dump（copl=0 / float=0 佐证） |
| `audits/hash_run1.txt` `hash_run2.txt` | 两次构建 sha256（逐位一致） |
| `previews/mega_holotower_threeq.png` `mega_holotower_front.png` | 规则 9 标准预览（`preview_cycles.py`，700×860，24 spp） |
| `previews/holotower_hero.png` `holotower_base.png` `holotower_ring.png` `holotower_crown.png` `holotower_ads.png` | 夜景 5 机位（Cycles CPU，12 spp，0.72 缩放，无后期） |

## 2. 硬指标

| 项 | 实测 | 预算 | 结果 |
|---|---|---|---|
| tris | **17,914** | ≤ 25,000 | PASS |
| verts（GLB 导出后） | **27,082** | ≤ 30,000 | PASS |
| 文件大小 | 1,318.9 KB | ≤ 3,072 KB | PASS |
| 贴图总像素×4 | 5.833 MB（640² + 1024² = 1,458,176 px） | ≤ 6 MB | PASS |
| 贴图最大边 | 1024 | ≤ 1024 | PASS |
| 材质数 | **12** | ≤ 12 | PASS |
| 节点 | `holotower_assembly` ×1（mesh 1，12 primitives） | 单节点 | PASS |

材质（全部沿用 R7 调色板名，未自创）：`mega_dark` 1604 tris、`mega_steel` 3808、`mega_hull` 2096、`mega_rust` 572、`mega_trim` 3924、`mega_windows` 1536、`mega_ads` 24、`neon_cyan` 1172、`neon_magenta` 976、`neon_amber` 1588、`neon_white` 550、`neon_red` 64。
发光强度：`neon_cyan/magenta 5.0`、`neon_amber 4.5`、`neon_white 4.0`、`neon_red 6.0`、`mega_windows 2.6`（emissiveMap）、`mega_ads 3.5`（emissiveMap），全部带 `KHR_materials_emissive_strength`；未使用 `mega_glass`（给 12 材质上限让位，玻璃质感由自发光屏/霓虹承担）。

**闭合壳策略**：每一个实体（box/obb/prism/sweep/dish/lathe…）都是**单材质闭合壳**（有符号体积定绕序），因此 12 个 primitive 各自的边界边均为 0 → 集成时 `tools/audit_double_sided.mjs --check` 不会新增任何 SHEET_MATERIALS 项（`mega_ads` 也是闭合厚板，不是 sheet）。全 UV：所有 primitive 带 `TEXCOORD_0`（ads 前面映射图集子矩形、其余面映射图集暗角 (0.012,0.012)；其余盒投影，16 m/瓦片）。

## 3. 自检证据

- `python3 docs/GDD-refs/m14/art_budget_check.py --repo . $PWD/out/mega_holotower.glb`
  → `mega_holotower  prop_kit  17914  25000  1319  5.8  1024  12  PASS`
- `node .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs $PWD/out/mega_holotower.glb`
  → `ok:true, meshes:12, tris:17914, verts:27082, nodeCount:1, bbox min [-66.0,-45,-69.4] max [66.0,430,69.4]`
- `python3 scripts/check_mega_holotower.py` → 17 项全 PASS（budget / palette / emissive / node / bbox / uv / closed / ads_uv）。
- 官方 `visual_audit.py -- mega_holotower` → `audit_mega_holotower.json`：
  - `tris=17914, boundary_edges=0, nonmanifold_edges=0, degenerate_faces=0, inverted_closed_shells=0`
  - `n_floating=0, n_enclosed=0, n_coplanar_pairs=0 (coplanar_area_total=0.0), n_intersecting_object_pairs=0, duplicate_face_groups=0`
  - `n_loose_gap=749`（全部为“已贴合但顶点间距 0.01–0.60 m”，最大 gap 0.600 m，远小于 gap_tol 0.95 m；与 R7 九件 121–663 同级）
  - `components=853, loose_verts=0, loose_edges=0, z=[-45.000, 430.000], below_zero_depth=45.0`
  - `smooth_faces=6326 / flat_faces=11588, axis_aligned_area_frac=0.737`；`inconsistent_edges=64` 为三角化 n 边盖的统计（R7 同项亦非 0，不影响 winding/法线）
- 确定性：`PYTHONHASHSEED=0` 两次生成贴图 + 两次构建，`sha256` 完全一致：
  - GLB `747891d9c2b085c21f8c66611e082e65f21e8febc7d39cdd93dd03adb4e73596`
  - `mega_ads_atlas.png` `c6205cb4bdba1580a6b43275c5fa5a18b807956b75527ab263c333338586aacc`
  - `mega_windows.png` `7795fc2d6c08f8c367d83c1ac3e8bc37738a6f7973c7d80412beddc22dccad00`
- 预览（见上表；`preview_cycles.py -- mega_holotower … threeq front` 正常输出 `PREVIEW_DONE holotower meshes 1 tris 17914`；夜景机位为自写脚本，均为裸 Cycles 渲染、无合成/后期）。

## 4. 设计（Blender 空间：+Z 上；glTF：+Y 上，原点=底心，基底埋深 −45 m，总高 430.0 m）

分件 tris：**base 2272 / shaft 3816 / rings 8160 / crown 3282 / ads 384**（合计 17,914）。

- **基座 90×90×60（z −45…62.6）**：86² 埋深承台(−45)→102² 裙脚→94² 基座；三级退台 90²(7.8–27.2)/72²(26.6–45.4)/56²(44.6–60.4)，倒角八边、四角壁柱 + 每面 2 根贯通腰线的中柱；1.5 m 挑出的琥珀腰带(11.6–13.5)与钢檐口(25.7–27.9)、三级 1.3 m 挑出的青/琥珀腰带；正面(−Y=glTF +Z)巨门：门框 18×14.8、neon_cyan 门芯 12.6×12.8、双竖梃+横档、琥珀门楣、26 m 雨棚+青色檐灯+斜撑、4 级台阶(宽 20.4→23.4)；屋面 58² 钢板(59.9–62.6) + 前缘琥珀灯条 + 4 座设备塔(窗带+避雷桅+neon_red 航标) + 2 只锈色冷却罐(束带+锥顶) + 2 组风口 + 变压器 + 2 根锈管 + 六边基座箍(30.8/琥珀 31.4)。四角 7×5 m 斜扶壁梁(50→61 m)落地 + 5×5.4 基脚 + 钢/琥珀压顶。
- **六边塔身（z 61.4…392，8 段退台，R 29.0→12.4）**：段间搭接 0.8 m（避免共面）；7 道 trim 环箍(R+1.35, ±1.7) + 7 道霓虹箍(青/品红/琥珀循环)；**6 根通高巨柱肋**(截面 2.0×5.4→2.46 m，R+0.85 起，每段叠接，4 处 mega_dark 箍 + 顶部琥珀刻线)；每段 6 面 ×2 块 mega_windows 窗板（共 96 块，0.9 厚、嵌入 0.3 挑出 0.6）+ 每面 1 条竖向霓虹槽（48 条，青/品红/琥珀按段循环，0.9×0.78 段高）；2 座六边检修廊（z 189.8 / 277.8：R+4.4 板 + 霓虹腰带 + 暗色下带 + 6 根斜撑）；背面 2 根锈色立管 ×4 段 + 管卡。
- **3 道发射环（厚 6 m，z=266/326/386，Ø130/96/64，64/56/48 段）**：倒角主环带(钢) + 12 块装甲板(壳色，19° 弧/30° 节距，外侧挑出 1.1 m，上下各挑 3.6 m) + 12 只卡箍(trim，径向 Rn−4.2…Rn+1.6) + 12 枚琥珀刻线 + 12 段内缘发光弧（青/品红交替 22° 弧） + 6 只外缘发射舱(mega_dark+neon_white 镜头，径向 Rn+0.4…Rn+4.4) + **6 榀桁架辐条**（端柱+上下弦+3 根斜腹杆+2 竖杆，接至塔身肋心）；环间 **12 根张力缆**（A→B、B→C 各 6，r=0.3，12 段，埋入两环环带）。
- **塔冠（390…430）**：六边颈箍(14.4, 390–395.6)+青箍(15.0)；32 边圆盘甲板 R21(394.4–399.8) + 琥珀环带(396–397.6) + 32 边顶板 R18.2(399.2–401.4) + 环形栏板(R20.2, 401.2–403.4, 32 段) + 8 根栏杆柱；24 边棱台基座(12.6→9.6, 400.8–408.2)+暗箍(13.2)；**八边棱镜核心**(neon_white：408.4→415.2 收分 → 415.2–422.4 柱 → 422.4→430.0 尖锥，尖端 430.0 为全模型最高点) + 2 道琥珀笼环(24 段) + 4 根笼柱(半径 9.6, 高 17.6)+上斜撑。
- **36 m 大碟**：真旋转抛物面（32 段 × 6 环，F=16，深 5.06 m，前凹后凸带 0.9 m 厚 + 环缘闭合），轴倾 38° 朝 −X，中心 C=(−24, 0, 405)；neon_white 环缘带(32 段) + 三脚架支撑的琥珀馈源喇叭(r 0.9→2.5)+neon_white 焦点球 + 钢/trim 摇臂(从甲板边 398.6)→枢轴块→轮毂插入碟背。
- **4 根桅杆**（方位 45°/135°/225°/315°，R17.2）：trim 基座(2.6²)+锥形桅(r0.85→0.38, 402.2–423.8, 10 段)+2 道横担+琥珀环+**neon_red 航标八面体**(中心 425.2，顶 427.2)+底部暗色系环。
- **2 块侧挂 mega_ads 竖屏（18×56 m，z 118…174，x=±30.2，面朝局部 ±X）**：mega_ads 单材质闭合厚板(1.0 m 厚)，+X 屏映图集 A（SKYCAST 天穹广播 青白），−X 屏映 B（HOLO-NET 全息信号 品红琥珀），其余面映图集暗角；钢框 4 根(x 29.2–31.15) + 侧缘霓虹条（青/品红）+ 顶/底琥珀/对比色灯条 + 顶部 2 只发射舱 + 背脊梁 + 2 根水平臂(伸入塔身肋) + 2 根斜撑。

## 5. 集成注意点（给 m12 / m13 / m15 / m16）

- **节点名**：`holotower_assembly`（单节点、原点=底心、无缩放/旋转；Blender 底心 z=0 对应 glTF y=0，埋深 −45 m，总高 430.0 m）。整体摆放即可（m12 候选 r=560，方位 [55°,230°,160°,10°,345°]）。
- **占地半径**：环 Ø130 + 发射舱 → 水平包络 X ±66.0 / Z ±69.4（局部）。避让圆建议 **R≈80**（比包络留 10 m 余量）。正面入口在 glTF **+Z**；两块竖屏在局部 ±X 两侧。
- **推荐朝向**：若希望入口与 +X/−X 双屏朝向坑心/主视点，可把 ry 设为使局部 +Z 指向坑心（m12 按其惯例即可，模型旋转对称性较好，任意 ry 均可读）。
- **m13 光轨/航标锚点**（世界 = 布置点 + 局部偏移，若 m12 施加 ry 请按同一 ry 旋转）：冠顶尖 `(0, 430, 0)`；三环外缘可取 (0°, 局部半径 65/48/32, 高度 266/326/386)；ads 顶 176 m；发射舱角度 30°+60k。
- **材质**：12 个共享名，`mega_ads` 为 1024×1024 图集（两块 328×1024 子矩形；`mega_windows` 640×640）。若集成侧对 `mega_ads` 有重复纹理缓存/克隆逻辑，本 GLB 自带上表两张 PNG（GLB 内嵌）。
- **SHEET_MATERIALS**：本 GLB 所有 primitive 闭合 → `node tools/audit_double_sided.mjs --check` 无需为 mega_holotower 追加任何材质名（mega_ads/mega_windows 也不产生边界边）。
- **阴影**：按 m12 的静态合并策略可 `castShadow=false`；若开启阴影，大环/碟为薄壳实心，自阴影正常。

## 6. 改动（相对 R7 基线）

- 本轮为**新增**资产（R7 的 `mega_holo_ads.glb`/其它 R7 文件未改动）。
- 实现要点/踩坑记录（供后续 GLB 复用）：
  1. `visual_audit.py` 的 coplanar 判定使用 `copl_tol = size*0.0008`（本件 size=475 → 0.38 m）+ 平面距离 0.2375 m 分桶 → **叠放实体的平行面需错开 ≥0.45 m 或投影不相交**，否则报共面；0.1–0.3 m 的“防 z-fight 错位”不够。
  2. 同材质/跨材质都一样计；相邻退台圆柱/棱柱若 z 端面同面必报 → 段间搭接 0.8 m 并把环箍盖住接缝。
  3. 嵌套小 box（贴片/灯条）的侧面与母体侧面同轴且距 <0.38 m 必报 → 要么侧向留 ≥0.4 m 台阶，要么投影错开。
  4. 自发光窗板/霓虹槽用**单投影 UV + smooth 着色**：8 角点在 GLB 中保持焊接，每盒 8 verts（否则盒投影 UV 会拆成 24 verts）；mega_windows 1,536 tris 由 3,072 verts 降到 1,152（本件 verts 29,938 → 27,082）。
  5. 环/盘等圆形主轮廓 32–64 段，小管 10–16 段，全部平滑；倒角轮辐/斜撑用 tilted obb，天然无共面。
  6. 11 个材质 + 省掉 mega_glass 才压到 12 个材质上限；两张贴图 640² + 1024² = 5.83 MB 是 6 MB 上限下的最大分辨率组合（窗 8×8 格 → 2 m 窗格在 560 m 视距可读）。

## 7. 遗留 / 风险

- `n_loose_gap=749`（最大 0.600 m）：均为紧贴/嵌入但采样点间距 <gap_tol 的件（如 1.3–1.5 m 挑出腰带、环上与主环带宽 0.3 m 的卡箍/发光弧），非悬空（floating=0）；与 R7 资产同级，可按需再收紧但不影响观感。
- 12 材质为上限（无余量）；若集成侧要求 ≤10 材质，可把 `mega_rust`(572 tris) 并为 `mega_steel`、`neon_white`→`neon_cyan` 即降到 10。
- 未做 LOD / 未做动画；GLB 无相机/灯光。
- 预览为裸 Cycles 夜景（无 bloom/后期），实际游戏内配合 m11 后期与 m10 夜雾更亮；`mega_ads` 在游戏里为自发光 3.5，暗角/屏面亮度以引擎曝光为准。
- 碟面朝向 −X：若某候选方位布点后碟背正好对主视点，可接受（对称骨架）或由 m12 通过 ry 调整。

STATUS: READY
