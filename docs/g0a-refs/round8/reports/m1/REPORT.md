# m1 · `mega_rimwall.glb` 环城巨壁·台地城 — 交付报告（R8 / swarm `smy2ic203`）

**结论：完成并通过全部门禁 —— `out/mega_rimwall.glb` 13,784 tris / 25,728 GLB verts / 1,017.5 KB / 10 共享材质 / 1024² 窗格贴图；art_budget PASS、three_load `ok:true`、visual_audit：inv=0 deg=0 bnd=0 nm=0 inc=0 floating=0 inter=0 copl=0；两次重建 sha256 一致。**

## 1. 产物

| 路径 | 内容 |
|---|---|
| `out/mega_rimwall.glb` | 成品 GLB（1,041,932 B = 1,017.5 KB），2 节点 `rimwall_a` / `rimwall_b` |
| `scripts/make_window_tex.py` | `mega_windows` 1024² 自发光窗格贴图生成器（固定种子 20801，numpy+Pillow） |
| `scripts/tex/mega_windows.png` | 生成的 1024×1024 RGB 贴图，120,307 B，sha256 `9ee6270a…` |
| `scripts/rimwall_geo.py` | 纯 Python 程序化几何（409/457 个闭合实体；逐实体流形/绕向/体积校验；干跑统计 + 共面自检） |
| `scripts/build_rimwall.py` | Blender 5.2 构建脚本（材质、UV、节点平移、GLB 导出；确定性可重跑） |
| `scripts/check_glb.py` | 独立 GLB 空间自检（预算/材质/发光扩展/节点/逐 primitive 闭合壳/属性/bbox） |
| `scripts/preview_rimwall.py` | 自写夜景 6 视角 Cycles CPU 预览（Filmic + OIDN 降噪，深蓝世界 + 冷月光/琥珀轮廓光） |
| `scripts/run_all.sh` | 一键重跑：贴图→干跑→双次构建比对→预算→three_load→check_glb→visual_audit→两套预览 |
| `audits/` | `budget.txt`、`three_load.json`、`check_glb.txt`/`glb_check.json`、`audit_mega_rimwall.json`、`visual_audit.log`、`dryrun.log`、`build_final.log`、`build_run2.log`、`sha_run2.txt`、`preview_std.log`、`preview_custom.log`、`summary.json` |
| `previews/` | 规则脚本 2 张 + 自写夜景 6 张（见 §5） |

重跑：`bash scripts/run_all.sh`（在任意目录执行均可；脚本自行定位 repo）。
确定性：最终 GLB 两次独立构建 sha256 均为 `e8f3f17d0ae24de0cfff9b134eaad80e76d3da8fc8c56095147d7b469e973948`（`cmp` 逐字节一致）；贴图固定种子可复现。

## 2. 节点结构、尺寸与环上斜接（关键集成口径）

- 坐标：glTF Y-up；**局部 +X = 环切线、+Z = 朝坑心（内侧）、+Y = 上**；每节点几何中心在自身原点（底心地面 y=0，底座埋深至 y=−50）。节点无旋转/缩放；`rimwall_a` 平移 `(0,0,0)`，`rimwall_b` 平移 `(240,0,0)`（多节点 kit 只摆开，协调者按节点名取用后清零平移即可，节点网格本身已居中于自身原点）。
- 单节点局部 bbox：X `±118.928`、Y `−50 … 188`（a）/ `184`（b）、Z `−24 … +23.75`（深 47.75 m ≤48）。
- **12 边形环上斜接**：按 m12 的 `R=440` 顶点外接圆、弦心半径 `R_c = 440·cos15° = 425.007`，端面沿径向角平分线 `x = (R_c − d)·tan15°` 斜切（理论半宽：内缘 d=+24 → 107.44，外缘 d=−24 → 120.31；m12 计划 `sx=0.99895` 后相邻模块接缝约 0.25–4 m 的紧缝/退台缝，不再出现 10–30 m 楔形缺口）。为消除共面并保留“段端斜接缝”，各层端面沿法向内退错开：墙身 T1/T2/T3/T4 内退 `0.0/0.6/1.2/1.8 m`，挑檐板 `−0.6/0.0/0.6/1.2 m`，女儿墙环 `1.6/2.2/2.8/3.4 m`；底座 `1.2 m`。外轮廓因此为 `±118.93 m`（比名义弦长 ±114 m 外扩 4.3 m，符合“段端斜接缝”与 m12 板面斜接要求；若按纯直角方头 ±114 摆环会在上层留下 15–30 m 楔形缺口，已实测避免）。
- 两节点合计 13,784 tris（a 6,740 / b 7,044），单段 ≤7,500、合计 ≤14,000；GLB 顶点 25,728 ≤30,000。原始 20 个 material primitive（2 节点 ×10 材质），未合并前约 20 draws；协调者按材质合并后可降至 ≤10 draws。

| 节点 | 组成 | 三角 | 部件 | 最高点 |
|---|---|---|---|---|
| `rimwall_a` | 3 座扶壁巨塔（x=−76, 0, +76；顶高 188/188/181 m）+ 4 层退台城郭 + 顶部高架平台 | 6,740 | 409 | y=188 |
| `rimwall_b` | 2 座扶壁巨塔（x=±78；顶高 182 m）+ 中轴 26.4 m 宽光瀑竖槽（5 条青棱柱+琥珀节点/溢流槽/冠塔至 184 m）+ 4 层退台 + 顶部高架平台 | 7,044 | 457 | y=184 |

## 3. 造型与改动

- **台地城郭（T1–T4 + 埋深底座）**：底座 z=−50…+5（mega_dark，前缘分段女儿墙 + 琥珀霓虹压顶、地面青/琥珀灯带、钢腰线）；4 层退台城墙 z=4–48 / 46.4–86.5 / 84.9–120.5 / 118.9–150（外轮廓逐层收进，进深从 37.5 m 收到 15.6 m）；每层有：亮灰挑檐板（mega_trim，外挑 1.5 m）、连续八边形女儿墙环 + 宽 2.4 m 悬挑霓虹压顶（青/品红/琥珀分层）、檐口霓虹腰线（主段+两端异色段）、两道通长 `mega_windows` 窗带（含钢窗台/亮灰窗楣，UV 64 m 平铺，1024² 16×16 窗格）、8 根深挑壁柱、6–8 片斜向扶壁肋、端部斜接缝竖鳍 + 分段霓虹条、外立面竖肋/窗带/霓虹线，T1 外立面另有 2 根锈色管井（10 边圆柱+箍环）。T1 与 T3 前立面各加 1 道带实心栏板+霓虹条的检修廊（跨塔处自动断开，b 段在光瀑处断开）。
- **扶壁巨塔（a×3，b×2）**：每塔 4 段 8 边形收分塔身（底宽 28–29 m，自 y=−12 伸至冠部，底座后侧埋入城台），3 道亮灰环箍+琥珀标灯，前立面 6 组双联窗带（避让中轴竖槽），青/品红中轴竖向光槽分段贴合收分斜面，顶部大挑帽 + 基座 + 12 边红航标灯 + 8 边钢桅杆 + 红环；基座两侧 4.5 m 外扩斜扶壁翼（d=13→22.2，与墙面错层）与底部门廊（暗门芯 + 钢门柱 + 亮灰过梁 + 青/品红/琥珀霓虹额条，门洞 5.4×12.2 m）。
- **`rimwall_b` 光瀑竖槽（26.4 m 净宽）**：每层沿退台斜切的深色底板 + 两侧 3 m 深钢闸柱；槽内 5 条青色棱柱（宽 3.4–5.2 m，底/顶错落、前凸 1.45/1.80/2.20 m 形成阶梯渐变）；外柱琥珀节点；每层檐口跨槽钢溢流槽 + 3 块琥珀出口块 + 青色溢流唇（前挑 4.72 m）；顶部冠塔（基座/中段窗带/青芯/琥珀带/挑帽/红信标/钢桅至 184 m）。
- **顶部 10 m 高架平台**：192×9.5 m 架空甲板（顶 y=160，距屋面约 9.4 m）+ 9 组墩柱 + 前挑霓虹檐口 + 前后实心栏板与霓虹压顶；甲板上 2 座设备塔（窗带/竖槽/红航标/琥珀冠灯，顶约 181 m）与 4 根 8 边灯桅（顶 178.3 m）；前缘 5 座走道灯柱 + 两端 2 座锈色排风筒；屋面女儿墙环连续封闭。
- **退台设备**：T1 平台 8 件 / T2 6 件 / T3 6 件（机械间+琥珀灯、锈色排风筒+钢帽、发光天窗、变压器+双风扇、标杆灯、卧式管汇+阀），全部坐在/嵌入退台板，确定性错位，不悬空。
- **材质（10 个，全部沿用 R7 共享名，无自创、无 `mega_ads`）**：`mega_dark`、`mega_steel`、`mega_hull`、`mega_rust`、`mega_trim`、`mega_windows`（近黑底 + 1024² 自发光窗格贴图，强 2.6）、`neon_cyan`(5.0)、`neon_magenta`(5.0)、`neon_amber`(4.5)、`neon_red`(6.0)。发光材质均为近黑底 + Principled Emission Color/Strength（GLB 带 `KHR_materials_emissive_strength`）；全部 `use_backface_culling=True`（`doubleSided` 全 false）。
- **闭合实体/UV/平滑**：每个零件都是独立单材质闭合实体（由 `MB.emit` 逐件验证边流形、一致绕向、正体积）；圆件全部 8–12 边、平滑侧面/平面盖；全部面含盒投影 UV（窗 64 m、其余 24 m，按 tag 哈希偏移避免复读）。整套 866 个连通块、无 sheet、无退化面。

## 4. 自检与审计（均为最终 GLB `e8f3f17d…` 实测）

| 检查 | 结果 |
|---|---|
| `art_budget_check.py --repo … out/mega_rimwall.glb` | **PASS**：tris 13,784 ≤25,000；verts 25,728 ≤30,000；KB 1,017.5 ≤3,072；tex 4.19 MB ≤6 MB；res 1024；mats 10 ≤12。WP 附加：a 6,740 / b 7,044 皆 ≤7,500，合计 13,784 ≤14,000 |
| `three_load_check.mjs`（Node + three r169） | `ok:true`，`meshes 20`，tris 13,784，verts 25,728，`nodeCount 2`，10 材质，bbox `[-118.93,-50,-24] … [358.93,188,23.75]` |
| `scripts/check_glb.py` | **PASS**：节点=`rimwall_a [0,0,0]` / `rimwall_b [240,0,0]`；20/20 primitive `bnd=0 nm=0 inc=0 deg=0`；全部含 POSITION/NORMAL/TEXCOORD_0；材质全部在调色板内；`KHR_materials_emissive_strength` 在；mega_windows 有 emissiveMap；无 doubleSided；bbox 符合；sha256 `e8f3f17d…` |
| `visual_audit.py -- mega_rimwall` | `AUDIT_DONE mega_rimwall obj=2 tris=13784 bnd=0 nm=0 deg=0 right=11332 sharp=11786 axis=0.93 comps=866 float=0 gap=763 inter=0 copl=0 z=[-50.000,188.000]` |
| 关键门槛 | `inverted_closed_shells=0`、`degenerate_faces=0`、`boundary_edges=0`、`nonmanifold_edges=0`、`inconsistent_edges=0`、`loose_verts/edges=0`、`n_floating=0`、`n_enclosed=0`、`n_intersecting_object_pairs=0`、`n_coplanar_pairs=0`、`coplanar_area_total=0.0`、`duplicate_face_groups=0` |
| 确定性 | 两次 Blender 构建 sha256 同为 `e8f3f17d0ae24de0cfff9b134eaad80e76d3da8fc8c56095147d7b469e973948`；`cmp` 一致 |

**审计口径备忘**：`visual_audit.py` 的 `size=477.86` → `weld_eps≈0.0096 m`、`gap_tol≈0.956 m`、`copl_tol≈0.382 m`、共面面积阈值 `0.057 m²`。`n_loose_gap=763` 全部是嵌入/贴合件（窗带、壁柱、环箍、设备等）的最近表面距离（0<best≤4.8 m），均 ≤`gap_tol` 或底座落地，**`n_floating=0`**；按 R7 口径不是悬空。`right_edges=11332` 是建筑方盒棱边数（非门禁项），不参与判定。

## 5. 预览（`previews/`，均基于最终 GLB）

规则脚本（`.scratch/blender/preview_cycles.py`，Cycles CPU 24 spp，700×860 竖构图，Filmic Medium High Contrast，无降噪/无后期合成；两次渲染耗时约 6–12 min，受共享 4 核/内存竞争影响）：
- `mega_rimwall_front.png`、`mega_rimwall_threeq.png`（`PREVIEW_DONE mega_rimwall meshes 2 tris 13784`）。

自写夜景（`scripts/preview_rimwall.py`，560×315，Cycles CPU 12 spp + OIDN 降噪，深蓝夜空 + 冷月光主光 + 琥珀轮廓光 + 冷补光，预览地面片仅用于压影、不写入 GLB；无 bloom/glare 合成）：
- `rimwall_hero.png`（46 s）：坑内侧全景，双段并置——a 三塔、b 双塔+中轴光瀑同框；
- `rimwall_front_low.png`（22 s）：低机位广角仰视全景；
- `rimwall_close_a.png`（26 s）：rimwall_a 近景（扶壁塔/退台窗带/腰线/设备/顶平台）；
- `rimwall_close_b.png`（34 s）：rimwall_b 近景（光瀑竖槽/溢流槽/冠塔/双塔）；
- `rimwall_ground.png`（20 s）：地面 3 m 视高（模拟坑内行走仰视）；
- `rimwall_back_high.png`（20 s）：外侧高位俯视（外立面窗带/竖肋/管井/屋面前后关系）。

## 6. 迭代记录

1. 初版（19,104→ 风格）：两段 401/447 件，14,048 tris，共面 1003 处、超总 tris 48——修正了底板/檐板/墙身共面、窗带与窗台/窗楣前后错层、外墙肋/窗带/灯带背面共面、塔环箍与顶帽共面、门柱/过梁共面、管箍同径同相共面等问题。
2. 基座女儿墙从整圈 `ring_prism` 改为按塔翼/门廊/光瀑开口分段的实心栏板+压顶，避免横穿塔门与光瀑，并把总量降到 13,928 tris；随后按 m12 板面《rimwall 端面斜接》把全部墙身/挑檐/女儿墙换成沿 12 边形径向角平分线的斜接平面（沿法向按层错开 0.6 m 级 inset 防共面），三套几何自检与 `visual_audit` 均为 0 共面、0 悬空。
3. 最终微调：光瀑冠塔基座/溢流槽、检修廊霓虹条、塔窗带与塔帽/环箍标灯的端面高度错开；T2–T4 外立面竖肋/灯带外挑加大以避开下一层挑檐外皮（−0.6 m 净距）；去掉 T3 外立面管井以守住 14k tris 上限，最终 13,784 tris / 25,728 verts / cp=0。

## 7. 集成注意点（协调者 / m12 / m13 / m15 / m16）

- **取节点**：`loadModel('mega_rimwall')` 后按名取 `rimwall_a` 或 `rimwall_b`，将节点 `position` 清零（a 本来为 0，b 平移 `(240,0,0)` 仅为 kit 摆开）。节点无旋转/缩放；局部 +Z 朝坑心、+X 切线、+Y 上。
- **m12 摆环**：按 m12 `round8_plan.json` 的 `{x,z,ry,sx=0.99895, node}` 放置即可；弦心半径 `R_c=425.007`（顶点 r=440），端面斜接已按该 R_c 生成；`sx=0.99895` 后相邻模块接缝约 0.25 m（墙身）至 4 m（上层退台/女儿墙），形成紧缝+斜接缝，不会出现 10–30 m 楔形缺口。节点整体外轮廓半径：内缘 r≈401、外角 r≈464.9；均在 m12 的 r=401…463.2 量级内，距外圈灯柱 r=492 有 27 m 余量。**不要再用 ±114 方头假设裁切/缩放**；若协调者严格要 bbox X=±114，需说明会重新出现上层楔形缺口（不建议）。
- **材质**：10 个共享材质名原样带入；不要改 `neon_*` 的 `emissiveIntensity`（cyan 5 / magenta 5 / amber 4.5 / red 6 / windows 2.6）；mega_windows 已内嵌 1024² 贴图，无需外部贴图。全部单面（`doubleSided=false`），可在 `assets.js` 关闭背面剔除剔除表/按材质合并以降低 draws（20 primitive → 合并后 ≤10 draw、2 对象 13,784 tris）。
- **阴影/地面**：底心 y=0 为地面，埋深 −50；`castShadow` 由合景脚本决定，体量大建议 static 合并后 `castShadow=false` 或仅主塔投影；b 光瀑与霓虹为不透明几何自发光，不需透明排序。
- **m13 航标/探照锚点（局部 glTF 坐标，世界坐标请经节点矩阵变换）**：a 塔尖 `(−76,188,15.55)`、`(0,188,15.55)`、`(+76,181,15.55)`；b 塔尖 `(±78,182,15.55)`、光瀑冠塔 `(0,184,−0.4)`；顶部平台灯桅顶约 `(±88,178.3,−15.0)`（甲板在屋面外侧 z=−17.5…−8；+Z 为朝坑心）。局部范围 x±118.93、z −24…23.75，用于航标/探照/障碍包络时以节点旋转后世界包围盒为准。
- **m15 审计**：`audits/dryrun.log` 可复现 13,784/6,740/7,044/共面 0；`audits/audit_mega_rimwall.json` 为官方 `visual_audit.py` 原始 JSON；`audits/summary.json` 汇总全部指标/锚点/环上参数供机器读取。
- **m16 合景预览**：脚本按 `.ultramath/*/m[1-8]/out` 自动搜索到 `out/mega_rimwall.glb`，按 `node` 实例取网格清零平移即可；材质/节点名与 m12 plan 一致（`rimwall_a`/`rimwall_b`）。若需要区分亮点：rimwall_b 可见中轴青色光瀑与冠塔（最高 184 m），rimwall_a 三塔中 x=0 与 x=−76 最高 188 m。

## 8. 遗留 / 说明

- `visual_audit.py` 的 `n_loose_gap=763` 为所有嵌入/贴合零件的最近表面距离（非悬空，`n_floating=0`）；如 m16 汇总按 R7 口径过滤 `gap≥0.005` 仍会有大量嵌入件（因奇偶盒探测距离为嵌入深度），不影响门禁。`n_intersecting_object_pairs=0` 因两个节点在 GLB 内沿 X 摆开 240 m 且自身不与另一对象相交；每个节点内部同材质部件已闭合、逐件流形。
- 高塔/大墙使用方盒+斜切+三角棱柱体系，`right_edges` 较高（11,332）为建筑直棱统计，非缺陷；未做 LOD 版本。若 std 档需要裁剪，可整体隐藏 `rimwall_b` 或只保留 6 个植入段（m12 已选 6 段）。
- 光瀑“青渐变”由 5 条不同高度/前凸深度的青色棱柱 + 琥珀节点/出口块表达，未新增独立渐变材质（遵守共享材质名铁律）。
- 预览中 `neon` 在 Filmic 强高光下偏白（发光强度按规范 5–6），实际 three.js 后处理 bloom 下会呈青/品红/琥珀光晕；自写预览未做合成 glare。
- 预览渲染受共享 4 核负载影响耗时较长（标准 2 张约 6–12 min/张等效；自写 20–46 s/张），结果与最终 GLB sha 对应。

STATUS: READY
