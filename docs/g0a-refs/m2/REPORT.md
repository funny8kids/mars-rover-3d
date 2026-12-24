# A1 室内 hub shell v1 精工包 — 报告（atrium 广场圆厅 · 中继控制室）

> 成员 m2 / 方向 A1。所有产物在 `.ultramath/smy1jjz8j/m2/`（下称 `$M`）。仓库 `src/ public/ docs/ tools/` **零改动**（全部只读）。
> 本报告里的每条数字都出自 $M 下可复跑脚本；`file:line` 指向仓库原文。

## 0. 结论先行

**已交付 12 个 prefab GLB + 1 个 18×12 m 可进入合成场景 GLB，13/13 通过仓库 m14 闸门 `art_budget_check.py`（exit 0）；8 张 700×860 Cycles 预览（4 张室内 + 2 张夜景街面 + 2 张截取自主管线 `preview_cycles.py`）；预算前后审计 JSON；确定性复跑 sha256 一致。**

| 验收条（来源） | 要求 | 实测 | 判定 |
|---|---|---|---|
| 模块数（12-art-pipeline.md:565） | 12 模块 | 12 个 prefab（`out/hub_*.glb`），每个可独立放置 | PASS |
| 每模块 tris（565 / 308） | ≤ 2,500 | 最小 748（floor）… 最大 2,252（console） | PASS |
| 可进入房间（565） | 18×12 m | 净内空 18.00×12.00 m，净高 4.20 m，墙厚 0.30 | PASS |
| 入口门头与暖窗（565） | 有 | `hub_portal`（3.2×2.7 洞口 + 门楣招牌 + 悬挑雨棚 + 2 滑门 + 2 柱灯）；`hub_window` 6.2×1.5 三扇暖窗带 | PASS |
| 从街面可走入（565） | 门洞可通行 | 洞口 3.20×2.70；两片滑门停在两侧（x 0.95..2.25 / −2.25..−0.95），**净通道 1.90 m**；门槛钢板 + 防滑垫 | PASS |
| 总 draw（565） | ≤ 8 | **8**（8 material = 8 mesh = 8 primitive，`hub_audit.py` 实测 `draws==mats==meshnodes==8`） | PASS |
| 贴图（budgets_3a.json:209 / art_budget_check.py:29） | ≤ 2048（m14 最严 1024） | 最大 420 px | PASS |
| m14 `prop_kit` 闸门（art_budget_check.py:29） | tris≤25k, verts≤30k, KB≤3072, res≤1024, mats≤12, imgMB≤6 | **18,052 tris / 23,452 verts / 1,577.5 KB / 420 px / 8 mats / 5.107 MB raw** | PASS |
| 室内帧 below45=0（565 验收） | 引擎目标帧 | **未在引擎验证**；Cycles 预览直方图：console 5.5% / lounge 6.4% / window 4.5%，余下全部是深色钢件阴影（见 §7、§9） | 部分 |

**一句话**：三处「未在引擎验证」的地方（below45、真实 draw、碰撞体）我在 §9 写清了缺口与替代证据，其余逐条有数字。

**第二轮（judge 退回后）**：`hub_screen.png` 的 `sign_header` 分区曾把 `RELAY CONTROL` / `WATER / POWER / OXYGEN` 画出界 17 px / 10 px（门楣灯箱读成 `RELAY CONTR…`）。已加 `text_fit()`（fit-to-width + 左右上下安全边距 6 px）与 26 条字符串断言，重排 `sign_header`，重跑 forge → build → audit → 重渲全部 8 张视角 + 2 张原管线帧；**几何/预算数字零变化**（18,052 tris / 23,452 verts / 8 draw / 13/13 PASS）。证据与断言输出见 **§10**。

## 1. 交付物清单（`$M` = `.ultramath/smy1jjz8j/m2/`）

| 文件 | 内容 |
|---|---|
| `build_hub_shell.py` | 主构建器（Blender 5.2.6 无头）：12 个模块 → 12 个 prefab GLB + 合成 `hub_shell_v1.glb` + `out/hub_layout.json` |
| `forge_hub_tex.py` | 贴图锻造：复用 `tools/blender/rsbtex.py` 的 `panel_maps`（只 import，不改）+ 手绘 384×256 发光图集；写 `out/tex/*.png` + `manifest_hub.json`（含 `text_audit`）；**26 条字符串宽度断言，违规即 `HUB_TEX_TEXT_CLIPPED` + exit 1**。旧版留档 `forge_hub_tex.py.bak_v1` |
| `out/hub_shell_v1.glb` | **合成场景**（1,615,344 B；18,052 tris；8 draw） |
| `out/hub_{floor,walls,ceiling,portal,window,wayfind,console,lounge,storage,planter,lights,duct}.glb` | **12 个 prefab**（各自原点/朝向见 §3、§5） |
| `out/tex/*.png`（10 张）+ `out/tex/manifest_hub.json` | `hub_wall_{col,rgh,nrm}` 420² · `hub_deck_*` 420² · `hub_steel_*` 200² · `hub_screen.png` 384×256（发光图集，6 个分区） |
| `previews/hub_shell_v1_{console,lounge,window,door}.png` | **4 张室内视角** 700×860 / 24 samples / Cycles CPU（`preview_hub.py`，相机在室内 1.62 m 眼高） |
| `previews/hub_shell_v1_{street,frontale}.png` | 2 张夜景街面（3/4 与正立面），同脚本 |
| `previews/hub_shell_v1_close_{header,lightbox}.png` | 2 张招牌特写（门楣灯箱 3.3×0.62 m / 外挂导视灯箱 3.62×0.86 m，22 mm 近拍）——图集可读性证明 |
| `previews/proof_*.png` + `proof_text_fit.txt` + `proof_atlas_sign_header_inkmap.txt` | 放大裁图与墨迹测量（§10）：图集 `sign_header` ×3、整图 ×2、两张特写板面 ×2、26 条字符串审计表、112 列墨迹图 |
| `proof_crops.py` | 生成上述证明文件 + 在渲染图里量墨迹右缘距板右缘的像素/百分比 |
| `previews/hub_shell_v1_{back,threeq}.png` | 2 张由**仓库原样** `.scratch/blender/preview_cycles.py` 出的截帧（`back`/`threeq`，阳光从背面打，仅作对照） |
| `hub_audit.py` → `audit_after.json` / `audit_before.json` | 逐 GLB 闸门审计（before = 仓库 51 个根 GLB 同口径）；after 含 13 个新件 |
| `audit_after_gate.txt` / `audit_before_library.{txt,json}` | **仓库原版** `art_budget_check.py` / `glb_art_audit.py` 的原始输出 |
| `hub_layout_check.py` → `out/layout_check.json` | 世界 AABB 装配检查：包络、落地/吊装、家具两两零重叠、间隙表 |
| `preview_audit.py` → `preview_stats.json` | 预览图数值审计（尺寸/亮度直方图/<45/>250/梯度/主体占比） |
| `out/hub_aabb.json` | 12 模块世界 AABB |

## 2. 关键数字表（`audit_after.json` 实测）

### 2.1 合成场景 `hub_shell_v1.glb`

| 指标 | 数值 | 闸门 |
|---|---:|---:|
| tris | **18,052** | ≤ 25,000 |
| verts | **23,452** | ≤ 30,000 |
| draw（primitive = mesh×material） | **8** | ≤ 8 |
| materials | 8（`hub_amber, hub_deck, hub_leaf, hub_rubber, hub_screen, hub_steel, hub_wall, hub_warm`） | ≤ 12 |
| 字节 | 1,615,344 B（1,577.5 KB） | ≤ 3,072 KB |
| 嵌入贴图 raw RGBA | **5.107 MB**（10 图：9 张 PBR 图 + 1 张图集） | ≤ 6.0 MB |
| 最大贴图边 | 420 px | ≤ 1,024（m14）/ ≤ 2,048（GDD） |
| 包围盒（Blender 米） | x[−9.30, 9.30] y[−6.30, 8.00] z[−0.14, 4.42] | 房间 18×12×4.2 + 街面门头外伸 |

### 2.2 12 模块（tris/verts/KB 为各自 prefab GLB 实测；anchor/yaw 为装配位姿）

| # | 模块 | anchor (x,y,z) | yaw° | tris | verts | KB | mats | prefab prims | 内容 |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `hub_floor` | (0, 0, 0) | 0 | 748 | 1,296 | 410 | 4 | 41 | 18×12 地台板、钢压边、琥珀导引线（门口→控制台 + 横杆）、门垫、排水格栅、检修舱盖（把手）、4 块螺栓地板、穿线孔、6 颗地脚螺栓、伸缩缝 |
| 2 | `hub_walls` | (0, 0, 0) | 0 | 1,708 | 2,832 | 626 | 4 | 79 | 三面实墙 + 正面 7 段（洞口：门 3.2×2.7、暖窗 6.2×1.5、导视带）、4 角柱、9 根壁柱、0.03 m 凸出钢墙裙 + 琥珀压条、线槽 + 3 接线盒、2 百叶风口、2 根竖向穿线管 + 盒、2 对讲面板、灭火器、2 组吸音格栅、踢脚条 |
| 3 | `hub_ceiling` | (0, 0, 4.2) | 0 | 1,240 | 1,700 | 556 | 4 | 40 | 顶板、3 根横梁 + 2 根纵梁（井字梁）、四周檐口 + 4 条自发光棚带、检修口、**8 盏嵌入筒灯**（发光片）、3 喷淋头、2 烟感 |
| 4 | `hub_portal` | (0, 6.15, 0) | 0 | 1,856 | 2,772 | 632 | 5 | 64 | 门框（2 侧框 + 门楣）、门槛钢板 + 2 琥珀警示条、5 m 滑轨 + 4 吊架 + 2 端挡、**2 片停开的滑门**（立梃/横档/面板/斜撑/吊带/拉手）、3.4×0.66 门楣灯箱招牌（图集）+ 琥珀边框 + 2 支架、4.6×1.55 悬挑雨棚 + 琥珀檐条 + 2 拉杆 + 2 支座、2 盏棚下筒灯、2 只 0.95 m 柱灯（发光环）、2 导向轮、入口立柱键盘（小屏） |
| 5 | `hub_window` | (−5.70, 6.15, 0) | 0 | 1,184 | 1,876 | 576 | 4 | 56 | 暖窗带：内窗台 + 外披水 + 窗楣、4 竖梃 + 窗台/窗楣端帽、**3 扇自发光暖玻** + 6 横档 + 3 竖档、卷帘盒 + 3 支座、外挑眉板 + 琥珀檐 + 2 射灯（发光镜片）、室内卷帘盒、3 幅半降百叶 + 下轨、4 窗台托架 + 4 条窗台底灯带、3 个窗台小罐、3 个执手 |
| 6 | `hub_wayfind` | (5.70, 6.15, 0) | 0 | 876 | 1,568 | 445 | 5 | 49 | 室外 3.62×0.86 灯箱（图集 + 琥珀边框 + 2 臂 + 2 斜撑 + 螺栓）、2 条 LED 洗墙条、室内 2.24×0.86 状态屏（图集）+ 边框、吊挂双面刀旗（图集）、3 块导视牌 + 琥珀箭头、布告板（钢框）、**落地导览图腾**（底座/立柱/斜头/小屏/2 螺栓）、4 块远侧导视牌 |
| 7 | `hub_console` | (0, −4.35, 0) | 0 | **2,252** | 3,034 | 230 | 5 | 59 | City Pulse 中继控制台：踢脚 + 台体 + 台面 + 走线槽 + 线盘 + 挡板 + 2 侧板、**3 台倾角显示器**（中 0.96×0.545 「CITY PULSE 5 量表」图集、两侧 0.70×0.465 各带 0.24 rad 内倾与支臂夹座）、键盘 + 2 轨迹球、斜面按钮排（图集 `pips`）+ 4 旋钮、三色警示灯柱、2 张操作凳（面/柱/盘/脚环）、**吊挂状态屏** 1.86×0.65（图集）+ 2 吊杆 + 框、设备机柜（4 层面板 + 4 LED）、2 条 `limb` 线缆 |
| 8 | `hub_lounge` | (−7.90, 1.00, 0) | −90 | 1,736 | 2,452 | 882 | 7 | 56 | 客厅：2.6 m 沙发（底座 + 座垫 + 后倾靠背 + 3 靠垫 + 2 扶手 + 抱枕）、地毯 + 4 条琥珀边、低桌（顶板 + 2 腿）+ 保温壶 + 杯 + 数据板小屏、边柜（体/顶/2 门/2 拉手/踢脚）+ 盒 + 提灯（发光）、落地灯（盘/杆/锥罩/发光片）、墙上画框 + 板 + 琥珀条、2 个地垫、壁挂搁板 + 4 件摆件、衣帽架 + 3 挂钩 + 挂衣 |
| 9 | `hub_storage` | (−8.35, −4.20, 0) | −90 | 1,832 | 2,796 | 604 | 4 | 55 | 2.4 m 货架（4 立柱、3×2 横梁、3 层板、4 斜撑、3 标签）、3 周转箱（带标签）+ 2 木箱 + 2 高位桶 + 2 低位桶、双门储物柜（门/拉手/3×2 百叶/踢脚/顶盖）、2 叠地箱 + 2 只地箱、16×6 电缆盘、踏步凳、2 只箱 |
| 10 | `hub_planter` | (−5.70, 5.45, 0) | 180 | 1,724 | 2,784 | 615 | 6 | 89 | 2.9 m 水培槽（槽体 + 沿口 + 4 腿 + 基质）、生长灯架（2 立柱 + 横梁 + 发光条 + 2 端帽）、**6 组植株**（茎 + 9 片菱形截面叶 = 54 叶）、2 盆栽（盆 + 5 叶）、灌溉水箱 + 顶盖 + 管线 + 阀 |
| 11 | `hub_lights` | (0, 0, 4.2) | 0 | 1,652 | 2,278 | 186 | 3 | 54 | 4 盏大吊灯（吸顶盘 + 吊索 + 锥罩 + 发光盘 + 3 肋）+ 2 盏控制台上方小吊灯、4 条洗墙灯（后墙 2、侧墙 2，避开壁柱）、琥珀应急信标（底座 + 罩） |
| 12 | `hub_duct` | (0, 0, 4.2) | 0 | 1,244 | 2,048 | 184 | 3 | 59 | 8.4 m 矩形主风管 + 5 法兰 + 2 吊架 4 吊杆、横向支管 + 立管（接前左风口）、2 根圆管（y=0.22/0.54，避开 y=0 梁底）+ 4 管卡、**排风机**（箱/格栅/3 百叶/2 吊杆）、2 只百叶风口、2 阀（手轮/阀杆）、8 m 电缆桥架（底 + 2 侧 + 3 缆 + 4 吊） |
| | **合计** | | | **18,052** | 23,452 | | **8（合成后）** | 8（合成后） | |

### 2.3 贴图预算（`out/tex/manifest_hub.json` + `forge_hub_tex.py` 输出）

| 场 / 图集 | 生成器 | 像素 | PNG 字节 | 用途 |
|---|---|---:|---:|---|
| `hub_wall` ×3 | `rsbtex.panel_maps(tag, pm=350, tile=1.20, tint=(.80,.815,.76), base=226, rough_base=142, rivet=0.20)` | 420×420 | 107,358 + 50,611 + 208,939 = 366,908 | 墙面/顶板（1.2 m 板缝 + 铆钉） |
| `hub_deck` ×3 | `rsbtex.panel_maps(tag, pm=560, tile=0.75, tint=(.315,.305,.29), base=232, rough_base=112, rivet=0.375)` | 420×420 | 50,594 + 38,629 + 148,244 = 237,467 | 地台板（0.75 m 板 + 0.375 m 螺栓） |
| `hub_steel` ×3 | `rsbtex.panel_maps(tag, pm=400, tile=0.50, tint=(.205,.215,.23), base=232, rough_base=150, rivet=0)` | 200×200 | 12,127 + 10,860 + 43,408 = 66,395 | 梁柱/框架/风管/机柜/凳（深色粉末钢） |
| `hub_screen.png` | 手绘 PIL（384×256，6 分区：`screen_main` 176×100 / `screen_side` 96×64 / `pips` 96×32 / `screen_status` 240×84 / `sign_header` 336×64 / `blade` 144×48）；**所有文字经 `text_fit()`：26 条全部 ≤ 分区宽−6 px 且在分区内（`text_audit_ok=true`）** | 384×256 | 20,591 | 自发光图集（baseColor + emission 共图，`KHR_materials_emissive_strength=2.4`） |
| **合计** | | **1,276,704 px** | **691 KB** | **raw RGBA = 5.107 MB（闸门 6.0）** |

材质（8）：`hub_wall`(metal 0) `hub_deck`(metal .18) `hub_steel`(metal .55) 三张 PBR；`hub_amber`（#ffb63a 线性 (1,.47,.045), rough .42, metal .12）`hub_rubber`（(0.030,0.029,0.028), rough .86）`hub_warm`（自发光暖白 emission (1,.70,.36)×2.8）`hub_leaf`（(0.115,0.27,0.075), rough .58）`hub_screen`（图集自发 emission×2.4）。
导出格式实测（probe 阶段）：emissive 平材质 → `emissiveFactor` + `KHR_materials_emissive_strength`；图集材质 → `baseColorTexture` + `emissiveTexture` 共用 1 张 image；`mat_pbr` → nrm/col/rgh 各 1 张原尺寸图（与仓库既有资产一致）。

## 3. 尺寸 / 原点 / 朝向（仓库惯例）

- 单位米、z 向上、**+Y = 模块正面（街面/入口侧）**，glTF 导出器 `export_yup=True` 后变成 app 的 **−Z**——与 `tools/blender/build_crate.py:24`（"face Blender +Y (which exports to the app's -Z, the same convention every other hero carries)"）一致。
- 注意：`src/world/districts.js:3-5` 说 frontage 的"正面朝 local +Z"；本资产正面在 glTF 里是 −Z，所以引擎里放置时要 yaw=π（或按现有 frontage yaw 约定补 180°）。这是与 repo 约定一致但接入时需要注意的一条，写进 §9。
- 房间坐标系：原点 = 完成地面中心 z=0；净内空 x∈[−9,9]、y∈[−6,6]、顶棚底 z=4.2；墙厚 0.30（外墙皮 ±9.30 / ±6.30）；地台板 z∈[−0.14,0]。
- 洞口：门洞 x∈[−1.6,1.6] z∈[0,2.70]（**净通道 1.90 m**，滑门停在 x 0.95..2.25 与 −2.25..−0.95）；暖窗洞 x∈[−8.8,−2.6] z∈[1.55,3.05]；导视带在 x∈[2.6,8.8] 的墙面（无洞，外挂灯箱 + 内衬屏）。
- 各 prefab 的本地原点：`floor/walls` = 房间地面中心；`ceiling/lights/duct` = 顶棚底中心（几何在 z<0 悬下）；`portal` = 门槛中心（本地 y=0 为墙中线）；`window/wayfind` = 所在开间地面中心（本地 y=0 为墙中线）；`console/lounge/storage/planter` = 各自足迹中心地面、+Y 为正面。
- 装配位姿（anchor, yaw°）已列在 §2.2，也与 `out/hub_layout.json` 一致；`hub_layout_check.py` 用 GLB 节点变换重算世界 AABB 复核（包络内、落地 z=0、吊装 z_min 3.15/3.42/3.92、家具两两 AABB 零重叠；间隙：lounge↔storage 1.295 m、planter↔window 0.063 m、console↔storage 5.76 m、wayfind↔portal 0.17 m、lounge↔左墙 0.103 m、storage↔左墙 0.32 m、duct↔console 2.15 m）。

## 4. 设计说明：为什么这是「精工」而不是盒子堆

- **不是占位体**：每个模块由 40–89 个独立硬表面件组成（倒角盒 `rbox segs=1` 44 tris、无倒角板 12 tris、12–20 边圆柱、锥罩、16×6 圆环、`limb` 线缆），有真实层次：地面导引线/地板拼缝/排水格栅/检修口 → 墙裙 + 压条 + 线槽 + 壁柱 + 角柱 + 隔音格栅 → 井字梁 + 檐口 + 8 筒灯 + 4 棚带 → 家具/设备（控制台三屏、沙发、货架、水培槽、吊灯、风管）。
- **控制台是场景焦点**（GDD 3.7 #6「中继控制室：City Pulse 总控台」）：三块不同倾角/内倾的显示器（图集三区各有真实可读英文 UI：CITY PULSE 五量表条、SECTOR B、RELAY STATUS 四行状态）、键盘、双轨迹球、斜面按钮排 + 旋钮、三色灯柱、吊挂状态屏、机柜、两条线缆。
- **材质分层**：三个 metre-authored PBR 场（墙 1.2 m 板缝/铆钉 0.2 m、地台 0.75 m 板/0.375 m 螺栓、钢 0.5 m）+ 4 个平涂（琥珀/橡胶/暖光/叶绿）+ 1 张自发光图集 → 8 材质 = 8 draw；琥珀 `#ffb63a` 就是 `districts.js:13` 的 atrium frontage 主题色（`12-art-pipeline.md:246,310`）。
- **发光通道**：暖窗 3 扇、8 筒灯、4 棚带、4 洗墙条 + 2 吊灯发光盘 + 2 棚下筒灯 + 2 柱灯环 + 8 窗台底灯 + 状态灯柱 + 图集屏（全用 `hub_warm`/`hub_screen` 两个材质承载，不发散 draw）。

## 5. 与旧资产的差异 / 对账

- **仓库此前没有任何室内 hub GLB**：`public/assets/*.glb` 51 件里 `hub_plaza.glb` 是室外广场地标（8,224 tris / 5 材质 / 2,433 KB / tex 5.8 MB），没有可进入室内。本包新增 13 个 GLB（51 → 64 件）。
- **同量级对照**：`hab_link`（最接近的「建筑连接件」）7,124 tris / 6 材质 / tex 7.2 MB → 在 prop_kit 闸门 **FAIL(tex 7.2>6)**；本包 `hub_lounge` 7 材质但 raw 5.1 MB，**PASS**——差别就在于像素预算（§2.3 的 1.28 Mpx 上限）。
- 仓库基线（全 51 根 GLB，`audit_before.json`，与 `art_budget_check.py` 默认口径一致）：30 pass / 21 fail；`docs/GDD-refs/m14/art_budget_current.txt` 只算 41 个 loaded：23 pass / 18 fail（= m14 REPORT 的「18/41」）。本包 13 件并入后：**+13 pass，0 新 fail**。
- 相对 GDD 目标：`12-art-pipeline.md:306` 给 atrium hub 的 LOD0 总量是 **42k tris / 24 模块**；本包 12 模块合成 **18.05k tris**（约 1.5k/模块），低于 GDD 总量，同时给出 12 个模块中的 8 个可见 home 区（控制台/客厅/储物/植物/导视/门头/暖窗/照明）。

## 6. 复跑命令（cwd = `$M`）

```bash
# 1) 贴图（系统 python3 + numpy + PIL；~0.3 s）
python3 forge_hub_tex.py
# 2) 建模 + 导出 12 prefab + 合成场景（Blender 5.2.6 无头；~20–120 s，取决于 CPU 竞争）
RSB_OUT="$PWD/out" PYTHONHASHSEED=0 \
  <repo>/.scratch/blender/squashfs-root/AppRun --background --python build_hub_shell.py
# 3) 审计（仓库原版闸门 + 本包审计 + 装配检查）
python3 <repo>/docs/GDD-refs/m14/art_budget_check.py out/hub_*.glb        # 13/13 PASS, exit 0
python3 hub_audit.py --before                                            # 写 audit_after.json + audit_before.json
python3 hub_layout_check.py                                              # exit 0
# 4) 预览（6 台内/外机位，700×860，24 samples，Cycles CPU）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" \
  <repo>/.scratch/blender/squashfs-root/AppRun --background --python preview_hub.py -- \
  "$PWD/out/hub_shell_v1.glb" hub_shell_v1 console lounge window door street frontale
# 5) 仓库原样 preview_cycles.py 对照帧
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" \
  <repo>/.scratch/blender/squashfs-root/AppRun --background --python <repo>/.scratch/blender/preview_cycles.py -- \
  hub_shell_v1 "$PWD/out/hub_shell_v1.glb" back threeq
# 6) 预览数值审计
python3 preview_audit.py
```

### 验证输出摘要（原样）

- `build_hub_shell.py`：`MODULE … tris=748…2252` ×12 → `COMBINED tris=18052 draws=8 materials=[hub_wall, hub_deck, hub_steel, hub_amber, hub_rubber, hub_warm, hub_leaf, hub_screen]` → `HUBSHELL_DONE`（rc=0）。
- `forge_hub_tex.py`：`HUB_TEX_TEXT_FIT_OK strings=26 margin_px=6`（逐条见 §10；任一字符串越界即 `HUB_TEX_TEXT_CLIPPED` + exit 1）。
- 确定性：第二轮重建后再做一次到另一目录，`sha256(hub_shell_v1.glb)` 前 16 位 `efffd7e285b29d53` 两次**相同**（`hub_wayfind.glb` `8f47595d988a6679`、`hub_portal.glb` `9f0b5e6047b4ff93` 同样相同）。
- `art_budget_check.py out/hub_*.glb`：`SUMMARY assets=13 pass=13 fail=0 (exit 0)`；逐行数字见 `audit_after_gate.txt`。
- `hub_audit.py`：`SUMMARY assets=13 all_ok=True combined( tris=18052 verts=23452 draws=8 mats=8 KB=1578 tex=5.11MB res=420 ) checks {'draws<=8': True, 'tex<=2048': True, 'one_material_per_draw': True}`；`BEFORE library: 51 assets, 30 pass, 21 fail`。
- `hub_layout_check.py`：`furniture_overlap_free: True; failures: none`。
- `preview_cycles.py` 原样跑：`PREVIEW_DONE hub_shell_v1 meshes 8 tris 18052`（8 个 mesh = 8 draw 的独立佐证）。

## 7. 预览逐张说明（我实际「看到」什么 + 数值）

> 环境里没有看图窗口，所以每张 PNG 我都用 `preview_audit.py` 做了量化（尺寸/亮度分位/<45 占比/>250 占比/平均梯度/主体占比），并把图降采样成 72×36 色相网格（A=琥珀、C=青、G=绿、#=亮中性、+=中、-=暗）逐格读过。以下「看到」= 网格里识别出的形体 + 数值。

| 视角 | 机位/目标/焦距（Blender 房间坐标） | mean / p05 / p95 | <45 占比 | >250 | 梯度 | 我在图里识别到 |
|---|---|---|---:|---:|---:|---|
| `console`（室内） | (−0.55,5.05,1.68)→(0.15,−4.10,1.72), 20 mm | 151.3 / 43.4 / 227.4 | 5.5% | 0.07% | 7.60 | 画面中部三块亮屏（中屏 176×100 图集 + 两翼内倾侧屏），屏下台面/键盘；琥珀地面导引线从画面底一路斜升到控制台前横杆（色相网格里一条连续的 A 带）；上方井字梁 + 檐口 + 筒灯，左右边缘钢墙裙 + 壁柱；地台 0.75 m 板缝在漫反射里可辨。暗区 5.5% 全部是深色钢（梁底/桌体/墙裙）阴影。 |
| `lounge`（室内） | (1.30,−2.10,1.62)→(−6.90,1.30,1.15), 20 mm | 140.3 / 40.6 / 221.9 | 6.4% | 0.64% | **8.35** | 左侧整面是客厅区：沙发靠背 + 3 靠垫的层叠轮廓（中上 '@' 高亮块 = 落地灯罩与沙发受光面），低桌与壶/杯剪影，右侧边柜 + 搁板摆件，远端墙上的画框；中部地板为地毯 + 琥珀边框，前景可见抱枕与地垫；右上可见窗带百叶的横纹。**细节密度最高的一张（梯度 8.35）**。 |
| `window`（室内） | (1.60,0.60,1.62)→(−5.35,5.90,1.90), 21 mm | 150.3 / 47.3 / 239.9 | 4.5% | 0.98% | 7.37 | 画面中带横贯三扇暖窗（连续 A 块），其间可见 4 竖梃 + 横档十字分格、上方卷帘盒与眉板、半降百叶；窗下是水培槽与 6 组植株——色相网格第 20 行出现 **G（绿色叶簇）**，上方一条 A（生长灯条）；右缘是导视带的内衬状态屏与标牌。>250 的 0.98% 是自发光窗面高光（预览层级）。 |
| `door`（室内机位在门内看门外？不——机位在街面门外） | (0.00,9.20,1.62)→(0.00,−3.60,1.45), 24 mm | 117.8 / 9.0 / 224.8 | 22.7% | 0.02% | 6.43 | 从街面 3 m 外正对门洞：左右两条亮竖带 = 门框/停开滑门，中央洞口内可见屋内（琥珀导引线 A 垂直带、远端控制台屏），门楣上缘压着招牌灯箱；画面下缘是室外铺地。22.7% 的 <45 是夜景外立面的暗墙与天空，属夜景曝光而非资产黑。 |
| `street`（外景 3/4） | (6.60,13.20,2.70)→(0.60,6.40,2.25), 26 mm | 131.9 / 97.2 / 235.8 | 1.3% | 0.05% | 5.06 | 夜景 3/4：立面从左下斜到右上，**三扇暖窗（A 块）**、门头灯箱（A，含 ◎ 环形标志与 PLAZA 字样区）、雨棚与檐口、两盏柱灯亮环、右侧 3.62 m 导视灯箱；主体占宽 93%/高 52%——构图满。 |
| `frontale`（外景正立面） | (0.00,24.00,2.80)→(0.00,6.30,2.40), 21 mm | 113.7 / 103.4 / 221.7 | 0.5% | 0.01% | 2.98 | 正立面：一条横带占宽 76%、高 15%；左＝暖窗带（A 连续块），中＝门楣招牌（A）+ 其下门洞，右＝导视灯箱与内衬屏（A/C）；墙上可见檐口、壁柱、外挑眉板。 |
| `close_header`（特写） | (0,9.40,3.56)→(0,6.478,3.56), 22 mm | 140.9 / 56.4 / 232.8 | 0.8% | 0 | 6.82 | 门楣灯箱板面（投影 593×111 px，板宽占画面 85%）：左端 ◎ 双环标志，其右 `PLAZA`（y 203..222），右列两行 `RELAY CONTROL`（197..210）与 `WATER / POWER / OXYGEN`（225..234）**两行完整、右端收在板内**（墨迹右缘距板右缘 30 px = 5.1%）；板外是受光墙面。 |
| `close_lightbox`（特写） | (5.70,9.20,2.14)→(5.70,6.331,2.14), 22 mm | 199.1 / 58.1 / 241.1 | 0.9% | 0.26% | 8.45 | 外挂导视灯箱板面（投影 663×157 px）：同一 `sign_header` 分区，◎ + PLAZA + 两行 legend 完整；墨迹右缘距板右缘 24 px = 3.6%（测量 inset 切到 ◎ 环，见 proof_text_fit.txt）。 |
| `back`（仓库 `preview_cycles.py` 原样） | 自动取景，dir (0,1,0.1), 60 mm | 74.6 / 32.3 / 174.6 | 6.4% | 0 | 4.21 | 该脚本的太阳在 −Y 侧，拍的是背光立面，且 700×860 竖幅 + 60 mm 把 18.6 m 宽的立面压成画面中 28% 高的一条；能看到暖窗/招牌的琥珀发光块与门洞，其余偏暗——**仅作「原管线能读入本 GLB」的对照帧**（`PREVIEW_DONE meshes 8 tris 18052`）。 |
| `threeq`（仓库 `preview_cycles.py` 原样） | dir (−0.75,−0.9,0.3), 60 mm | 106.7 / 60.1 / 194.0 | 0 | 0 | 2.96 | 同脚本的 3/4 视角，从背面看一个封闭盒子（顶板 + 背墙），画面里是外墙实体，无内部信息；对照用。 |

**判定口径**：6.1 的「室内帧 below45=0」是**引擎目标帧**闸（`budgets_3a.json` 的 `acceptance`：`contrast_below_45: 0`）；我给出 Cycles 预览的直方图作参考：三张室内主视角 <45 为 4.5–6.4%，逐带定位到深色 `hub_steel` 阴影，**未达到 0**，真实引擎帧仍未测（§9）。

## 8. `file:line` 依据

- `docs/GDD/12-art-pipeline.md:565` — P0 #1 验收原文（12 模块 ≤2.5k tris 各 / 18×12 m / 入口门头与暖窗 / 可走入 / below45=0 / ≤8 draw）。
- `docs/GDD/12-art-pipeline.md:306` — atrium 广场圆厅 = 中继控制室：City Pulse 总控台，LOD0 42k / 24 模块 / 圆厅正门。
- `docs/GDD/12-art-pipeline.md:308` — 室内 kit 单件 ≤2.5k tris，纹理进 district atlas。
- `docs/GDD/12-art-pipeline.md:222` — 室内 kit 模块 36 × 2,500 tris = 90,000，单件 600 KB 档。
- `docs/GDD/12-art-pipeline.md:246,310` — atrium 主题色 `#ffb63a`；6 hub 主题色复用 frontage 识别色。
- `docs/GDD/12-art-pipeline.md:393` — 「室内道具…静态合并 mesh（每 hub 1–2 材质 = 1–2 draw）」→ 本包用 8 材质合并达成 8 draw（设计预算在 2–8 之间取上限）。
- `docs/GDD-refs/m14/art_budget_check.py:29` — `prop_kit` 兜底类（`match=r'.*'`）及阈值 maxTris 25000 / maxVerts 30000 / maxKB 3072 / maxResPx 1024 / maxMats 12 / maxImgMB 6；`:75-79` classify 返回值。
- `docs/GDD-refs/m14/budgets_3a.json:124-130` — `prop_kit` 同阈值；`:209` — `texture_max_px: 2048`。
- `docs/GDD-refs/m14/REPORT.md:92,740` — 存量 18/41 超标（`art_budget_current.txt` 末行 `SUMMARY assets=41 pass=23 fail=18`）。
- `docs/GDD-refs/m14/art_budget_check.py:60-73` — `glb_stats`：imgMB = Σ w·h·4（raw RGBA），maxResPx = max(w,h)，mats = len(j['materials'])。
- `src/world/districts.js:3-5,13` — frontage 注释（正面朝 local +Z）与 atrium 行（`color:'#ffb63a'`, label PLAZA, sub 中央广场）。
- `tools/blender/build_crate.py:24` — 「face Blender +Y (which exports to the app's -Z …)」朝向惯例。
- `tools/blender/rsbkit.py:520-566` — `export()` 的退出码合约（`RSBKIT_EXPORT_FAILED`），本包复用同一导出路径。
- `docs/GDD/SLICE-PLAN.md:59,157` — P0 美术含「1 室内」，W3 起「室内 hub」；`docs/GDD/16-slice-15min.md:115` — 广场中继点（hub 光台）切片坐标。

## 9. 未验证项 / 风险 / 取舍

1. **引擎内 below45=0、真实 draw、帧时间未测**：无 node/Chromium，跑不了 `src/`。替代证据：GLB 结构实测 `primitive 数 = 8`（等于 three.js 主 pass 的 draw 调用下界，也是 `renderer.info.render.calls` 的静态上界——1 材质 1 mesh 无实例化），以及 Cycles 预览直方图（§7）。风险：three.js 里阴影 pass 会把 8 变最多 16（若全部 castShadow）；建议引擎接线时 `hub_warm/hub_screen`（自发光 2 材质：窗/灯/屏）设 `castShadow=false` → 阴影 6、主 8。
2. **朝向 180°**：本资产 +Y（街面）导出到 glTF −Z；`districts.js:3-5` 的 frontage 约定是「正面朝 local +Z」。引擎放置时实例化需 `rotation.y = π`（或写进加载器的 frontage 基矩阵），否则门/窗朝屋后。**没有改 src 去验证这一点**（只读仓库）。
3. **碰撞体未生成**：门洞净宽 1.90 m、洞口 3.20×2.70 由几何保证，`hub_layout_check.py` 核过 AABB；但 repo 里没有本资产的碰撞体（GDD 16 的「碰撞/门洞」是引擎侧 AABB/胶囊）。墙/门框/柱的碰撞壳建议按 `out/hub_aabb.json` 的模块盒直接生成。
4. **`hub_wayfind` 布告板** 复用了 `hub_deck`（深色板）而非单独软木材质（材质数上限 8 的取舍）；`hub_lounge` 地毯是 `hub_rubber`。如需更细的软表面，需把材质预算从 8 抬到 9–10（仍 < prop_kit 的 12，但会破「≤8 draw」的 6.1 验收）。
5. **UV 是米制 cube 投影 + 图集平面投影**：纹素密度 350 px/m（墙）/ 560（地台）/ 400（钢），贴脸看（<0.5 m）会见到 2.9 mm/px 的细节上限；`hub_screen` 图集在 3.30×0.62 m 的灯箱面上是 336 px / 3.30 m = 102 px/m（近看略软但完整可读，见 §10）。
   **图集分区长宽比 vs 板面长宽比**：`sign_header` 336×64 = 5.25，板面 3.30×0.62 = 5.32（门楣）与 3.62×0.86 = 4.21（导视灯箱）——导视灯箱上文字被横向拉伸 1.25×；这是 v1 既有做法，不影响「完整可读」，如需 1:1 得在引擎里换 UV 矩形（记作已知取舍）。
6. **LOD1/LOD2 未做**（A1 范围外；GDD P0 #8 的 LOD 工具是另一工作包）。当前是 18.05k tris 的 LOD0，12 模块可拆，降 LOD 可直接按模块丢掉小件再合并。
7. **重启/复现环境**：构建依赖 `.scratch/rsb_tex` 存在（`rsbtex` 的 `TEXDIR=/tmp/rsb_tex` 软链）；本包 `forge_hub_tex.py` 自己把 `rsbtex.TEXDIR` 指到 `$M/out/tex`，不写 `/tmp`；`build_hub_shell.py` 只读 `$M/out/tex/manifest_hub.json`。
8. **旧资产未动**：`public/assets/*.glb` 未覆盖（`RSB_OUT` 指到 `$M/out`）；`tools/`、`docs/`、`src/` 零修改；可 `git status` 复核。

## 10. 第二轮：图集文字裁切修复（judge 退回 → 修复与证据）

### 10.1 根因（复测数字）

v1 的 `forge_hub_tex.py` 在 `sign_header` 分区（像素 x 0..336）里按固定字号写字，没有量宽度：

| 字符串 | v1 起点 / 字号 | `textlength` | 右缘 | 分区右缘 | 结论 |
|---|---|---:|---:|---:|---|
| `RELAY CONTROL` | x=196, 17 px | 157.0 | **353.0** | 336 | **越界 17.0 px** → 渲染读成 `RELAY CONTR…` |
| `WATER / POWER / OXYGEN` | x=196, 10 px | 150.0 | **346.0** | 336 | **越界 10.0 px** → 读成 `…OXYGE` |
| `PLAZA` | x=64, 32 px | 116.0 | 180.0 | 336 | ok（但挤占了右列） |
| 其余 23 条（`screen_main/side/status/blade`） | — | — | — | — | ok，最小余量 18 px |

### 10.2 修复

- `forge_hub_tex.py` 新增 `REGIONS`（6 个 UV 矩形）、`MARGIN = 6` px、`text_fit(region, x, y, s, size, fill, anchor, min_size=6)`：先量 `d.textlength(s, font)`，若 `x + w > 分区右缘 − 6` 就逐级降字号（保底 6 px），再画；每次绘制都记入 `TEXT_LOG`（region/text/size/width_px/right_px/bbox）并写入 `out/tex/manifest_hub.json` 的 `text_audit` 与 `text_audit_ok`。
- 全图集 **26 条字符串全部改走 `text_fit()`**（含右对齐的 `SOL 012` / 5 个数值 / `19:40`，它们按 anchor='ra' 检查左缘 ≥ 分区左缘+6）。
- `sign_header` 重排：◎ 双环标志中心移到 x=30（占 9..51）；`PLAZA` 26 px 起 x=54（右缘 149）；右列两行起 x=154，可用到 330（**176 px**）：`RELAY CONTROL` 18 px → 165.0 px 宽、右缘 319；`WATER / POWER / OXYGEN` 11 px → 165.0 px 宽、右缘 319。两行右缘距分区右缘 17 px ≥ 6 px。
- `screen_side` 文本/条从 x=180 挪到 182，满足左安全边距 6 px。
- **断言**（forge 末尾，任何一条不满足即打印 `HUB_TEX_TEXT_CLIPPED` 并 `SystemExit(1)`）：`left ≥ x0+6`、`right ≤ x1−6`、`textbbox` 四边在分区 ±1 px 内、`size ≥ 6`。

### 10.3 断言输出（`python3 forge_hub_tex.py`，原样）

```
TEXT sign_header   'PLAZA'                  size=26 px_w= 95.0 right=149.0 bbox=[54, 203, 149, 222] region_x=0..336 margin=6 OK
TEXT sign_header   'RELAY CONTROL'          size=18 px_w=165.0 right=319.0 bbox=[154, 197, 319, 210] region_x=0..336 margin=6 OK
TEXT sign_header   'WATER / POWER / OXYGEN' size=11 px_w=165.0 right=319.0 bbox=[154, 225, 319, 234] region_x=0..336 margin=6 OK
TEXT blade         'EAST ARCADE >'          size=10 px_w= 89.0 right=339.0 bbox=[250, 131, 339, 138] region_x=240..384 margin=6 OK
…
HUB_TEX_TEXT_FIT_OK strings=26 margin_px=6
```

26 条全表在 `previews/proof_text_fit.txt`（每行 region / text / size / px_w / right / limit=region_x1−6 / ok）。

### 10.4 图集裁图（放大 3×）

`previews/proof_atlas_sign_header_x3.png`（336×64 → 1008×192，最近邻放大；整图 2× 版 `previews/proof_atlas_full_x2.png`）：

![sign_header 分区放大 3 倍](previews/proof_atlas_sign_header_x3.png)

同一分区的墨迹图（112 列 × 16 行，`previews/proof_atlas_sign_header_inkmap.txt` 存全 16 行，下面截取中间 12 行；`#`=墨迹）——可逐行看到 ◎ 标志、`PLAZA`、右列两行，右端离区域边框 1 列以上：

```
.#......++++..................................................................................................#.
.#....########+....................................+###+######...##.##.##..+###+###+##+##########.+###.#+.....#.
.#..+##......+##..+++++..++.....+++..++++++..+++...##+#+######..####.###...##..##.#######.##.####.######.....#.
.#.+#+.........##.######.##....+###..######.+###...####+##..##..####..#+...##.+##.#######.##.####.##+####.....#.
.#.##...+###...+#.###+##.##....####+...###..####+..+#.###########..#+.#....+###.###+##.##.##.##.#++###.###+...#.
.#.#...+#####...#######+.##...+##+##..###..+##+##.............................................................#.
.#.#...+#####...#####....##+++######+###+++######+............................................................#.
.#.#+...####+...#++#+....#######..+##########..+##............................................................#.
.#.+#+.........##..................................####+##+#+#++##..#.+##########++##..#.+#########++#++##....#.
.#..##+......+##...................................+######.#.#++##+.#.####+######++##+.#.######+#+##+#+###....#.
.#...+###++####.....................................++++.+.+.++++++++.++.+++++++++++++++..+++++.+.++++++++....#.
.#.....+####+.................................................................................................#.
```

### 10.5 渲染端证明（特写机位 × 2）

新增两个 22 mm 特写机位（`preview_hub.py` STATION `close_header` / `close_lightbox`），重渲后：
- `previews/hub_shell_v1_close_header.png`（700×860，mean 140.9 / p95 232.8 / <45 0.8%）：门楣灯箱板面按透视投影落在 x[53..646]（593 px 宽）、y[374..485]；板内文字墨迹右缘在 x=616 → **距板右缘 30 px = 5.1%**（`proof_text_fit.txt`）。放大裁图 `previews/proof_close_header_plate_x2.png`。
- `previews/hub_shell_v1_close_lightbox.png`（mean 199.1 / p95 241.1 / >250 0.26%）：外挂导视灯箱板面投影 x[18..681]（663 px 宽）；墨迹右缘 x=657 → **距板右缘 24 px = 3.6%**（该 24 px 是测量 inset 切到 ◎ 环所致，不是文字；图集审计的右缘是 319/336 = 94.9%，17 px）。放大裁图 `previews/proof_close_lightbox_plate_x2.png`。

![门楣灯箱特写板面 ×2](previews/proof_close_header_plate_x2.png)

![导视灯箱特写板面 ×2](previews/proof_close_lightbox_plate_x2.png)

三张街面/室内视角（`street`、`frontale`、`door`、`window`、`console`、`lounge`）也在同一轮用新 GLB 重渲：`street` 画面里的导视灯箱与门头灯箱现在读全 `PLAZA / RELAY CONTROL / WATER / POWER / OXYGEN`；`console`/`window` 的屏幕图集同样来自新版 PNG（`screen_main` 分区未改；`screen_side` 仅左移 2 px 以满足左安全边距，文字内容不变）。

### 10.6 重跑记录与不变式

1. `python3 forge_hub_tex.py` → `HUB_TEX_TEXT_FIT_OK strings=26 margin_px=6`；`hub_screen.png` 20,425 → 20,591 B；raw RGBA 仍 5.107 MB。
2. `RSB_OUT=$PWD/out PYTHONHASHSEED=0 … build_hub_shell.py` → `COMBINED tris=18052 draws=8 materials=[…]`（**与第一轮逐项一致**）→ `HUBSHELL_DONE`。
3. `python3 hub_audit.py` → `all_ok=True combined( tris=18052 verts=23452 draws=8 mats=8 KB=1578 tex=5.11MB res=420 )`；`art_budget_check.py out/hub_*.glb` → `SUMMARY assets=13 pass=13 fail=0 (exit 0)`；`hub_layout_check.py` → exit 0（几何未动）。
4. 确定性：再构建一次对比 `sha256`：`hub_shell_v1.glb` `efffd7e285b29d53`、`hub_wayfind.glb` `8f47595d988a6679`、`hub_portal.glb` `9f0b5e6047b4ff93` 两次相同。
5. 重新渲染：`preview_hub.py` 8 个机位（console/lounge/window/door/street/frontale/close_header/close_lightbox，2m42s）+ 仓库原样 `preview_cycles.py` 的 back/threeq（`PREVIEW_DONE hub_shell_v1 meshes 8 tris 18052`）；`preview_audit.py` 的 10 张统计见 `preview_stats.json`；`proof_crops.py` 生成全部 `proof_*` 文件。
