# m3 REPORT — `mega_arcology_b.glb` 双子巨塔 (RED STARBASE R7「霓虹余晖」)

`STATUS: READY`

## 1. 产物路径

| 产物 | 路径 | 说明 |
|---|---|---|
| 主 GLB | `out/mega_arcology_b.glb` | 962,300 B，sha256 `cd6f2238ac08e3a725fa13240948a8f9fd7d8979599c8c02bee2cfb9ba667459` |
| 窗格发光贴图 | `out/tex/mega_windows.png` | 1024×1024 RGB，6,195 B，sha256 `81ca33309d730ec3d2d3e0c55bd77f2c6415086e35b320b5afc5cbd3cf9dfcd1` |
| 生成脚本 | `scripts/build_arcology_b.py` | Blender 5.2 bpy+bmesh，零 `bpy.ops` 建模原语，全部 `from_pydata` 自建闭合壳体 |
| 贴图脚本 | `scripts/make_windows_tex.py` | PIL，固定种子 20771，可重跑 |
| 夜间预览脚本 | `scripts/preview_night.py` | Cycles CPU 24 sp，5 个夜景机位（补充预览） |
| 几何审计 | `audits/audit_mega_arcology_b.json` | visual_audit.py 输出（最终 GLB） |
| 预览 | `previews/mega_arcology_b_{threeq,front,back}.png`、`previews/mega_arcology_b_night_{hero,side,pods,crown,hub}.png` | 8 张，700×860 / 800×1000 |

重跑命令（仓库根目录）：
```
PYTHONHASHSEED=0 python3 .ultramath/smy2g33zh/m3/scripts/make_windows_tex.py
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy2g33zh/m3/scripts/build_arcology_b.py
```
（脚本内 `HERE` 相对定位，`RSB_OUT` 可改输出目录；已实测 3 次独立构建 sha256 完全一致：`cd6f2238…`。）

## 2. 预算 / 校验结果

| 项 | 实测 | 限额 | 结果 |
|---|---|---|---|
| tris | 24,724 | 25,000 | PASS（余量 276） |
| GLB verts（POSITION accessor） | 24,480 | 30,000 | PASS（余量 5,520） |
| 文件大小 | 939.7 KB | 3,072 KB | PASS |
| 贴图像素×4 | 4.19 MB | 6 MB | PASS |
| 贴图最大边 | 1024 px | 1024 px | PASS |
| 材质数 | 10 | 12（预算）/10（调色板自限） | PASS |
| 节点数 | 7（1 empty + 6 mesh）/ 51 primitives | — | — |

* `art_budget_check.py --repo . …/out/mega_arcology_b.glb` → **PASS**（prop_kit）。
* `three_load_check.mjs …/out/mega_arcology_b.glb` → `ok:true`，tris 24724，verts 24480，meshes 51，nodeCount 7，bbox `[-196,-40,-89]..[196,520,89]`（glTF Y-up，米）。
* 材质（名称/参数与共享调色板一致，全部 `doubleSided` 缺省 false = 单面剔除，闭合实体安全）：
  `mega_dark`、`mega_steel`、`mega_hull`、`mega_glass`、`mega_trim`、`mega_windows`（emissiveMap 1024² + 强度 2.6）、`neon_cyan`（5.0）、`neon_magenta`（5.0）、`neon_amber`（4.5）、`neon_red`（6.0）。
  10 个材质中 5 个带 `KHR_materials_emissive_strength`（extensionsUsed 已写入）；所有 neon 材质 Base Color=(0.012,0.012,0.016) 近黑。
  未使用 `mega_rust`、`neon_white`、`mega_ads`（`mega_ads` 仅 m6/m7）。
* `visual_audit.py -- mega_arcology_b`（`audits/audit_mega_arcology_b.json`）：
  * **inverted_closed_shells = 0**，**degenerate_faces = 0**，**boundary_edges = 0**，**nonmanifold_edges = 0**，inconsistent_edges = 0，loose_verts/edges = 0，duplicate_face_groups = 0
  * **floating = 0**，enclosed = 0；`size=560`，ground zmin=-40.0 zmax=520.0（埋深 40 m）
  * **coplanar_overlaps = 0**（总面积 0.0）
  * components 457；smooth_faces 20,386 / flat_faces 4,338；axis_aligned_area_frac 0.71（硬表面正常值）
  * `n_intersecting_object_pairs = 8`：**均为设计内结构插接**——`podium↔twin_a`、`podium↔twin_b`（塔基裙座/塔身沉入裙房）、`skybridge_1/2/3 ↔ twin_a/twin_b`（桥体插入塔身巨柱）。
  * `n_loose_gap = 433`：这是审计脚本对“最近采样点距离 ∈ (0, 1% bbox=5.6 m]”的宽口径观察桶；对相互嵌入的零件（如舱体沉入塔身 5 m、肋柱沉入塔身 1.3 m），靠近交线的采样点距对方表面 0.02–1.1 m 且未触发 >gap_tol(1.12 m) 的穿面测试，故记入该桶。它**不是真实缝隙**：floating=0，且所有部件按构造均为嵌入或落在基座上。审计门槛项（inv/deg/nm/bnd/floating）全部为 0。
  * 逐对象 tris/verts：podium 3252/1866，twin_a 9484/4994，twin_b 9144/4804，skybridge_1 844/464，skybridge_2 1156/618，skybridge_3 844/464。
  * 贴图：`mega_windows` 1024×1024（唯一贴图）。

## 3. 几何构成（“宏大 + 精致”，非盒体堆叠）

**整体**：双子巨塔 + 三廊桥 + 连体裙房，布局中心=原点地面，占地 392×158 m，y∈[-40, 520]。

**twin_a（x=-120，高 520 m）/ twin_b（x=+120，高 460 m）**，各含：
* 塔心：16 边形渐收筒体放样（A 31 环 / B 30 环），半径 45→腰 27.5→顶 34.5/33.5（底径 90、腰径 55 ✓）；逐段赋材质形成 23/21 段水平节奏——`mega_windows` 窗带（约 20–26 m 高，贴图 32×24 m 实尺平铺：4×3 m 窗格）、`mega_hull` 实墙带、`mega_dark` 退台阴影带、`mega_steel` 腰箍带。
* 6 根巨柱肋（8 边倒角截面沿轮廓放样，底部 9.0×8.5 m 渐收至 3.2×4.0 m，嵌入塔身 1.3 m）；每根肋外表面嵌 6 边形截面竖向霓虹导轨（**一塔 magenta / 二塔 cyan**，嵌 0.5 m、凸 0.74 m，通高~400 m）。
* 塔脚 32 段锥形裙座（r 43.5→53.5→47，z 74–98）+ 32 段霓虹环（塔色）。
* 3 道腰箍：16 边 `mega_steel` 环带 + 32 边霓虹环带（A 为 cyan 环 / B 为 magenta 环，与竖轨互补双色）；3 道廊桥插座环箍（16 边，z=h±4.2）。
* **蜂巢胶囊舱群**：A 12 簇 / B 11 簇，每簇 7 只六边形胶囊舱（中心 1 只 R4.6、琥珀发光端盖；外围 6 只 R4.0，窗格发光端盖；舱体 `mega_hull` 套筒 + 外圈 1.25 m 霓虹箍，塔色）共 161 只。舱群分布在 4 个高度带（低/中/高/冠部）的 30°、90°、150°… 柱间开间内，避让廊桥与管线井。
* 2 根外挂管道井（12 边 r2.0，沿轮廓自 78 m 至 402/372 m）+ 每根 5 只 `mega_trim` 抱箍。
* 塔冠：16 边三级灯笼塔（`mega_windows`/`mega_glass` 带）→ 48 段冠环（A R34×a2.6×b2.6 外径 73.2 m；B R32×2.5×2.3 外径 68.8 m，`mega_hull`）→ 48 段下沿霓虹环 → 8 边桅杆 + `mega_trim` 横臂（A 2 层 / B 1 层）+ 8 边双锥 `neon_red` 航标（桅顶 1 + 横臂端 4 + 冠环上 4，共 9 枚/塔；桅顶顶点 A=520.0 / B=460.0 精确）。

**skybridge_1/2/3（y=180 / 300 / 390）**：跨距 153.5 / 179.7 / 175.7 m（两端插入巨柱肋面 0.8 m）。每道：
* 主桥面 10×2.6 m 倒角八边形放样，两侧立面嵌 `mega_windows` 观景长窗（贴图第 6 行列，u 沿跨 32 m 重复）、顶/底 `mega_hull`/`mega_dark`、两端 `mega_steel` 段。
* 屋面设备脊梁（倒角八边，4.4×1.8 m）+ 顶部中央 cyan 霓虹轨 + 两侧 cyan 边轨 + 桥腹 amber 灯带（全部 4 边闭合实体，嵌入 0.35 m）。
* 桥下桁架：2 根 8 边下弦（z=-5.35）+ 20 根 4 边斜撑之字腹杆 + 5 根横系杆；两端 4.6 m 钢插座套箍（外扩 0.6 m 入肋）。
* 1、3 号桥跨中 2 根天线桅 + 红航标；**2 号桥跨中 16 边换乘鼓舱**（r13.5，z 292–309，窗带 + `mega_hull`），外绕 16 边 amber 霓虹腰带 + 桅杆 + 红航标。

**podium（连体裙房，y -40 → +80，屋顶设备/天线至 ~120 m）**：
* 埋深基座：392×178 倒角 44（z -40..-18，`mega_dark`）→ 378×166 倒角 40（z -19..0，`mega_steel`）。
* 一层 362×152 倒角 38（z -1..40）：`mega_dark`/`mega_steel`/`mega_windows`×2/`mega_hull` 6 段；22 根收分壁柱（6 边，嵌入墙 0.8 m）；12 条琥珀霓虹竖缝。
* 露台檐口腰线：`mega_steel` 368×158（37.5–43.5）+ `neon_amber` 霓虹带 371×161（40.5–43.0）。
* 二层 348×132 倒角 34（z 39..80，**完整覆盖双塔 45 m 基底与 53.5 m 裙座**）：`mega_dark`/`mega_windows`×2/`mega_hull`/`mega_steel` 5 段；16 根壁柱；16 片斜向扶壁鳍（16 边斜撑，从檐口顶到二层墙面）。
* 屋顶檐口：`mega_steel` 354×138（77–82.4）+ `neon_cyan` 女儿墙霓虹带 357×141（79.6–81.8）。
* 立面：两条 8 边检修管廊 + 10 只 `mega_trim` 卡箍。
* 屋顶（全部 |x|≤65，避开双塔裙座）：中央设备脊 44×36→100（`mega_dark`/`mega_windows`/`mega_glass`/`mega_steel` + `neon_magenta` 腰带）+ 3 根天线桅（顶 112/120/115，红航标）；2 座直升机坪（R12，16 边，amber 环 + `mega_trim` H 标）；4 根排气筒（12 边 + amber 环）；4 台 AC 鼓（6 边）；2 条屋面管 + 6 支架；2 座机房小体块。

三处颜色身份：塔 A 竖轨 magenta / 腰环 cyan，塔 B 竖轨 cyan / 腰环 magenta；裙房下腰线 amber、上腰线 cyan、设备脊 magenta；通道桥 cyan 边轨 + amber 腹灯；航标统一 `neon_red`。

## 4. 节点 / 坐标（集成注意点）

* glTF 节点树：`arcology_b_root`（empty，无位移）→ 子节点：
  * `podium`：平移 (0,0,0)，几何=布局坐标（y -40..+120）。
  * `twin_a`：平移 (-120,0,0)，局部原点=塔底中心，局部 y 0..520。**520 m 塔**。
  * `twin_b`：平移 (+120,0,0)，局部原点=塔底中心，局部 y 0..460。**460 m 塔**。
  * `skybridge_1/2/3`：平移 (0, 180/300/390, 0)，局部原点=跨中桥面高度；桥面局部 x 范围分别为 [-75.94, 77.60]、[-89.80, 89.94]、[-88.75, 86.92]（因双塔同高截面半径不同而非对称，属正常）。
* 整体为**布局件**：原点=两塔连线中点地面，base y=0（基座埋深 -40 m）；整件在城市场景中按 m15 标准布局放在 (-640,0,520)、ry=atan2(640,-520)+π/2。该摆放下的塔顶世界坐标：twin_a ≈ (-547, 520, 444)，twin_b ≈ (-733, 460, 596)，与 m13 航标缺省锚点 (-540,520,440)/(-740,460,600) 吻合（差值 <8 m，锚点直接可用）。
* 最近点距城市中心 ~608 m（>300 m 要求），不加碰撞体。
* m15 使用建议：`assets.mega_arcology_b` 整件实例化即可（无需拆节点）；6 个 mesh 节点静态矩阵可冻结，实例 traverse 时设 `castShadow=receiveShadow=false`，`fog=true`，不改材质颜色/强度。Draw 估算：未合并时 51 primitives（podium 10 + twin_a 10 + twin_b 10 + 3×7 桥）；同一份 1024² 贴图 1 张（显存 ~4.2 MB 未压缩 RGBA）。若需压 draw，可按材质合并为 10 draw（单件 24.7k tris 常显，落在 320k 预算内）。
* `mega_windows` 贴图实尺：32 m（宽，8 开间×4 m）× 24 m（高，8 层×3 m）；筒体/裙房/塔冠/换乘鼓的 UV 均在建模时按米制参数化（u=周长/32，v=高度/24）；桥侧长窗与胶囊舱端盖取图集亮窗子块。`mega_windows` 同时用于基色近黑 + emissiveMap（发射强度 2.6，`emissiveFactor [1,1,1]`）。
* 单面导出（`doubleSided` 缺省 false）：所有壳体闭合、法线朝外（已逐岛校验有符号体积，neg=0），three.js 下无需 DoubleSide，`audit_double_sided` 语义下无 sheet 图元（0 boundary edges）。

## 5. 修改/迭代记录

1. 初版 23,396 tris → 审计发现 coplanar 467 对（面积 2105 m²）：根因 5 类——(a) 塔脚霓虹环内壁与裙座内壁同为 r=43.5 的 32 边形重合；(b) 一层/二层壁柱底面与对应层底盖共面；(c) 桥端套箍端盖与桥面端盖共面；(d) 塔身底盖与巨柱肋底盖同在 z=76；(e) 塔顶霓虹轨顶盖与肋顶盖同高、桥脊端盖与桥面端盖、桥桅底盖与屋面霓虹轨底。逐项错开 0.5–1 m（内壁半径 42.7、壁柱 z0=-0.4/39.6、套箍外伸 0.6、塔身起始 z=75、竖轨止于肋顶下 0.6、桥脊端内收 0.5、桥桅起点 2.0）→ **copl=0**。
2. 增加 5 簇蜂巢舱（+35 只，A 3 簇 / B 2 簇）+ 12 条裙房琥珀竖缝 → 24,724 tris。
3. 舱体端盖与桥侧窗改取 `mega_windows` 图集最亮子块（亮窗占比 0.33–0.48）；材质设 `use_backface_culling=True` → GLB 无 `doubleSided` 标记。
4. 确定性：3 次独立构建 sha256 一致；贴图固定种子可重跑一致。

## 6. 遗留 / 说明

* 三角面余量仅 276（24,724/25,000）：后续若再加几何须等量替换。
* 未用 `mega_rust`/`neon_white`（控制在 10 材质）；`mega_ads` 按约定留给 m6/m7。
* 预览：标准 3 视角（threeq/front/back）+ 夜间 5 机位（hero/side/pods/crown/hub，Cycles 24 sp，深蓝夜空 + 冷青月光 + 品红/青补光，供协调者直看霓虹观感）。我无法直接看图，已用像素统计与 ASCII 结构/色相图核对预览：双塔+三桥+裙房构图、青/品红/琥珀/红发光体与窗格均实际出现在渲染中；最终视觉效果仍以协调者看图为准。
* 已知审计噪声：`n_loose_gap=433`（见 §2 说明，非真实缝隙，floating=0）；`inter=8` 为结构插接对。

`STATUS: READY`
