# m1 · `mega_spire.glb` 轨道电梯「通天塔」 — 交付报告

WP m1（Blender 巨构，swarm `smy2g33zh`）。全部产物仅在本目录 `.ultramath/smy2g33zh/m1/`。

## 1. 产物

| 路径 | 内容 |
|---|---|
| `out/mega_spire.glb` | 成品 GLB（1,133,304 B = 1106.7 KB），7 节点 |
| `scripts/build_spire.py` | Blender 5.2 程序化构建脚本（确定性，可重跑；纯 Python 网格生成，不依赖 bpy.ops 建模） |
| `scripts/make_window_tex.py` | `mega_windows` 1024² 自发光窗格贴图生成器（numpy+PIL，固定种子 20771） |
| `scripts/tex/mega_windows.png` | 生成贴图 1024×1024 RGB，111,701 B，sha256 `bc0a82a7…` |
| `scripts/preview_spire.py` | 夜景 6 视角预览脚本（Cycles CPU 32smp，Filmic） |
| `scripts/run_build.sh` | 一键重跑：贴图→GLB→预算→three_load→visual_audit→sha256 |
| `audits/audit_mega_spire.json` | `visual_audit.py` 正式审计结果 |
| `audits/audit_mega_spire_components.json` | 同次审计的全量连通分量/loose 明细（自留证据） |
| `previews/*.png` | 8 张预览（见 §5） |

重跑命令：`bash scripts/run_build.sh`（内部即 `PYTHONHASHSEED=0 …/AppRun --background --python scripts/build_spire.py`）。
确定性：连续两次构建 sha256 均为 `559c4f6ef4d9679f1544b971550d227ba2714d9bc79c5e9a540f24f25d89fe91`（`cmp` 逐字节一致）；贴图重生成 sha256 不变。

## 2. 节点结构（Y-up；全部节点 transform=identity，几何烘焙在模型空间，原点=塔轴地面中心）

| 节点 | 顶点(网格) | 三角 | y 范围 (m) | 说明 |
|---|---|---|---|---|
| `spire_base` | 5,502 | 6,188 | −40 … 163.6 | 32 边形埋深裙座 r=95（−40…+8，坡面收至 r=90.5）+ 5 级 32 边形退台裙楼（8/42/75/105/133/160m；每级：挑檐唇口、窗带 mega_windows、檐口霓虹腰线青/品红/琥珀交替、顶部露台）；每级 16 根三角扶壁肋（共 80，沿墙面斜切、法线外倾）；T1 四向大拱门（8×24m 门洞+发光门芯+霓虹顶梁 2.7m），T3 斜向四座小拱门；4 层露台机械间/排风筒/发光天窗/天线碟共 32 件 + T5 顶 6 件；裙座广场 16 根发光灯柱（青/琥珀交替）+ 4 座设备井 |
| `spire_shaft` | 5,004 | 5,756 | 160 … 700 | 16 边形 9 段渐收主塔（r 30.0→10.2m，分段处环箍外挑 2.4m+1.3m 霓虹环带，青/品红逐段交替）；每段 16 条三角霓虹立肋（每面 1 条，青/品红交替，绕开配重舱断开）；6 座外挂配重舱（z=250.5/301/437.5m，各 2 座对置；12 边形回转体：安装颈+肩+窗带+霓虹环+锥尾+红色航标），舱底/窗带用 mega_windows |
| `spire_crown` | 3,056 | 4,752 | 700 … 900 | 40 边形轮毂（700→790m：法兰、颈环 neon_magenta、窗鼓、霓虹环 neon_cyan、肩部）；24 边形信标针塔（790→900m：窗带×3、neon_cyan、neon_magenta、顶部 neon_red 航标环）；56 边形轨道冠环（内 r=60 / 外 r=80 → **外径 160m、内径 120m**；截面 12 面：青色外霓虹带 4.5m + 外圈窗带 4m + 品红内发光环 8.5m + 上下倒角/暗面）；8 根辐梁（轮毂 facet→冠环内 facet，**两端棱边精确贴合**，梁顶嵌 neon_cyan 光条 2.3m）；8 块内缘三角托座；14 个外缘夹具（3.2m 凸出）；环顶 8 座红色航标灯桅（z=805→812.4，neon_red 灯段）+ 轮毂肩 4 根细灯桅（neon_red） |
| `spire_tether` | 348 | 692 | 900 … 2608.5 | 12 边形细缆 r 1.90→1.00m；6 道环箍（z=1150/1400/1650/1900/2150/2400，外扩 1.05m，中段 5.5m neon_red 发光带）；顶端信标头（neon_red 段，塔顶 y=2608.5 ≈ 2600m 目标） |
| `spire_climber_1` | 294 | 572 | 1140.6 … 1162.0 | 轿厢 @ y=1150：12 边形抱缆环（内径嵌缆、neon_cyan 环带、倒角上下盖）+ 12 边形舱体（窗带 mega_windows、neon_cyan 腰线、上下锥肩）+ 顶部红色航标 + 2 只侧推舱（贴合舱体 facet 平面） |
| `spire_climber_2` | 294 | 572 | 1640.6 … 1662.0 | 同上 @ y=1650 |
| `spire_climber_3` | 294 | 572 | 2140.6 … 2162.0 | 同上 @ y=2150 |
| **合计** | **14,792** (GLB 拆点后 27,330) | **19,104** | −40 … 2608.5 | bbox X/Y ±95（glTF x∈[−95,95], z∈[−95,95]） |

主轮廓圆件段数：冠环 56、轮毂 40、裙座/退台 32、针塔 24、主塔/配重舱/缆/轿厢 12、小件 6–8；圆柱/锥面平滑着色（壁面 smooth，平台/倒角 flat），全部有 UV（lathe 圆柱投影按周长取整重复 + z/24；盒/梁/肋按主法线平面投影）。

## 3. 材质与贴图（9 种，全部为共享调色板名；单面渲染 doubleSided=false，无 sheet）

| 材质 | 值 | 用于 |
|---|---|---|
| `mega_dark` | (0.015,0.016,0.022) m.35 r.55 | 退台暗墙、内部面、盖板 |
| `mega_steel` | (0.075,0.085,0.11) m.85 r.32 | 塔身、环箍、扶壁、辐梁、抱缆环 |
| `mega_hull` | (0.16,0.17,0.20) m.25 r.68 | 配重舱体、露台机房、广场地面、针塔腰 |
| `mega_trim` | (0.30,0.32,0.36) m.70 r.40 | 挑檐、倒角、法兰、夹具 |
| `mega_windows` | base≈黑 + emissiveMap 1024²，Strength **2.6** | 退台窗带、主塔/轮毂/针塔/配重舱/冠环/轿厢窗带、露台天窗、门芯 |
| `neon_cyan` | (0.05,0.92,1.0) Strength **5.0** | T1/T4 腰线、主塔立肋与环箍、冠环外带、辐梁光条、轿厢腰带 |
| `neon_magenta` | (1.0,0.08,0.62) Strength **5.0** | T2/T5 腰线、主塔立肋与环箍、轮毂/针塔环带、冠环内环、T3 门梁 |
| `neon_amber` | (1.0,0.42,0.05) Strength **4.5** | T3 腰线、广场灯柱交替 |
| `neon_red` | (1.0,0.05,0.03) Strength **6.0** | 塔顶/针塔航标环、冠环 8 灯桅+4 细桅、配重舱鼻灯、缆环箍带、轿厢顶灯 |

- 发光全部用 Principled `Emission Color + Emission Strength`（base 近黑），GLB 内全部带 `KHR_materials_emissive_strength` 扩展（2.6 / 5 / 5 / 4.5 / 6）。
- `mega_windows`：唯一贴图（`images`=1），1024×1024 PNG（111.7 KB，原始 RGBA 4.19 MB ≤ 6 MB），16×16 窗格单元（每格 64px：47×36px 窗芯；亮窗率 62%；青 30%/琥珀 22%/品红 15%/白 17%/深蓝 8%/浅琥珀 8%；亮度 0.42–1.5×，随机百叶/室内剪影/窗框高光）；UV_M=24m → 1.5m 窗格；lathe 周向重复取整（1–21 次/圈），v=z/24+确定性偏移，避免复读。sampler 默认 REPEAT。
- 未使用 `mega_glass`/`mega_rust`/`mega_ads`（mega_ads 按规则仅 m6/m7）；材质数 9 ≤ 10。

## 4. 自检结果

| 检查 | 结果 |
|---|---|
| `art_budget_check.py --repo … out/mega_spire.glb` | **PASS**：tris 19,104 ≤ 25,000；verts(GL访问器) 27,330 ≤ 30,000；KB 1106.7 ≤ 3072；texMB 4.2 ≤ 6；res 1024；mats 9 ≤ 12 |
| `three_load_check.mjs` | `ok:true`，meshes 49（7 节点 × 4–8 材质分组），tris 19,104，verts 27,330，nodeCount 7，materials 9，bbox min[−95,−40,−95] max[95,2608.5,95] |
| `visual_audit.py -- mega_spire` | `obj=7 tris=19104 bnd=0 nm=0 deg=0 right=3348 sharp=7236 axis=0.36 comps=395 float=0 gap=121 inter=6 copl=0 z=[−40.000, 2608.500]` |
| 关键门槛 | `inverted_closed_shells=0`、`degenerate_faces=0`、`boundary_edges=0`、`nonmanifold_edges=0`、`inconsistent_edges=0`、`loose_verts/edges=0`、`n_floating=0`、`n_coplanar_pairs=0`（面积 0.0） |
| `n_intersecting_object_pairs = 6` | 全部为**设计节点接口**：`base↔shaft`（z=160 塔底盖落在 T5 顶盖）、`shaft↔crown`（z=700 轮毂底盖落在塔顶盖）、`crown↔tether`（z=900 缆底盖落在针塔顶盖）、`climber_1/2/3↔tether`（抱缆环内径嵌入缆体）。同对象内部的壳按贴合/嵌合连接（全模型焊接后 395 个连通分量，无 floating）。 |
| `n_loose_gap = 121` | 其中 119 个的实测最近距离 < 0.1 mm（审计 JSON 记 `0.0000`，是"精确贴合"顶点的浮点余差，非真实缝）；真实间隙仅 2 个：冠环 1.38 m（被 8 根辐梁穿透连接，gap<5.2 m 判为已连接）、裙座+16 灯柱簇 0.071 m。全部 ≤ gap_tol，无 floating。 |
| 确定性 | 两次构建 GLB sha256 相同 `559c4f6e…`；贴图 sha256 `bc0a82a7…` |

**审计口径备忘（对 2600 m 级资产，`visual_audit.py` 的容差按 size 缩放，实测自 probe 得出，供其他巨构成员参考）**：
- `size = 2648.5` → `weld_eps=0.053 m`、`gap_tol=5.30 m`、`copl_tol=2.12 m`、`d` 分桶 1.32 m、共面面积阈值 `eps2=1.75 m²`。
- 子件只要有一个顶点**恰好落在**父件表面上（flush 贴合）→ 该分量 best=0 → `gap=0`、不计 loose/floating；浅嵌 1–5 m 反而常被记 loose（因为 best≤gap_tol 时跳过相交检测）；深嵌 >5.3 m 才会触发 overlap 判定。
- 同法向、间距 < 2.12 m 且投影重叠 > 1.75 m² 的平行面会记共面（例如 0.6 m 凸出的招牌、1.2 m 高的霓虹条压在檐顶）；对向法向不记。解决：凸出 >2.2 m、做成斜脊/三角截面，或让两者 z 区间不重叠。
- 不同对象间任何接触（含精确贴合）都会记 1 个 inter pair；同一对象内的壳才会走组件间隙逻辑。
- glTF 节点平移在 `visual_audit` 的 Blender 导入后 `o.matrix_world` 未刷新（仍为单位阵）→ 带 translation 的节点会被错误地按原点审计（本次 climber 因此改为几何烘焙、transform=identity）。

## 5. 预览（`previews/`，全部 Cycles CPU + Filmic）

- 规则指定脚本（`.scratch/blender/preview_cycles.py`，threeq / front，700×860，整模 bbox 取景 → 2600 m 缆索使塔体只占下部约 1/4）：`mega_spire_threeq.png`、`mega_spire_front.png`
- 自写夜景定框（`scripts/preview_spire.py`，暗蓝世界 + 冷青月光 + 品红/青/琥珀补光；Cycles 32smp+denoise）：
  - `spire_hero.png` 760×1140：3/4 全景（裙座→冠环+信标塔，仰角构图）
  - `spire_full.png` 720×1200：含缆索全高（至 y=2608）
  - `spire_base.png` 900×900：退台裙楼近景（扶壁/窗带/腰线/拱门/露台设备/广场灯柱）
  - `spire_crown.png` 900×800：冠环近景（56 边环、窗带、cyan 外带、magenta 内环、辐梁、夹具、红航标、针塔）
  - `spire_climber.png` 800×800：y=1650 轿厢近景（抱缆环+舱体+顶灯）
  - `spire_street.png` 760×1140：地面仰视（游戏内视角意象）
- 像素色彩统计（hero）：高亮前景中青相 48%、品红相 36%、琥珀 3%、红 2%、蓝紫 11% → 霓虹配色按调色板落地，非单色白。

## 6. 迭代记录（均已在最终文件中）

1. 初版：18,528 tris；`copl=384`（pod 内盖 vs 肋基面 0.46 m 同向共面；T3 门梁/霓虹条 1.2 m 间距；T3 门槛板 vs T3 底盖；T1 门柱底 vs T1 底盖；辐梁光条 0.55 m）；`inter=9`（climber 节点 translation 被审计按原点算导致假相交）。
2. 修正：climber 几何烘焙（identity 节点）；所有退台改外扩裙脚（底盖半径 r0−0.5，T1 为 r0−2.5）避开门框底盖共面；门梁下沉 0.2 m、霓虹顶梁加高 2.7 m；配重舱所在 facet 的立肋在舱上下断开；辐梁光条加高 2.3 m；广场灯柱外移至 r=89.88 使外顶点与裙座顶环顶点重合（合并连通、消除 loose）；轿厢舱体加 z=0 环（贴合抱缆环 facet）、侧推舱改为贴合舱体 facet；加冠环内缘托座、14 夹具、4 细灯桅。
3. 终版：**copl=0、inter=6（全为设计接口）、floating=0、bnd=nm=deg=inv=0**，loose 由 131 → 121（其中真实间隙仅 2 处 ≤1.38 m）。

## 7. 集成注意点（给协调者 / m15）

- 整件加载即可：`loadModel('mega_spire')` 后放 `(−300, 0, −700)`、`ry=0`、`s=1.0`（标准布局）。底座半径 95 m、埋深 −40 m（y=0 处为裙座中段），塔体最高处 y=2608.5。
- 7 个节点全部 `transform=identity`（**无节点平移**）：`spire_climber_*` 的位置已烘焙在模型空间 y=1150/1650/2150，**不要按节点名清零位置后期待它们落到底座**（清零是空操作，climber 仍在缆上）。若需单独取用轿厢，可按网格局部 bbox（y≈±10.7，水平半径≈0.5–9.3）平移。
- 所有材质 `doubleSided=false`（闭合实体，可直接背面剔除）；`SHEET_MATERIALS` 不受影响（本 GLB 无开放 sheet）。若协调者需要合并静态网格：可按材质合并 49 个 primitive；不改材质名/发光强度即可保留夜景发光。
- 不改共享材质色；发光强度依赖 `material.emissiveIntensity`（GLTFLoader 读 KHR_materials_emissive_strength）：mega_windows 2.6、neon_cyan/magenta 5、neon_amber 4.5、neon_red 6。后处理 bloom 建议阈值 ≥0.65 使窗带微光、霓虹条起辉。
- 无碰撞体；底座在 r≈95 m 内（距塔心），整件位于半径 665–855 m 环带（满足 m15 "全在 r≥300 m"、"不加碰撞体"）；fog 保持默认 true。
- 49 draws（7 节点：base 8 / shaft 8 / crown 8 / tether 4 / climber×3 各 7 材质分组）；19,104 tris、27,330 GLB 顶点。

## 8. 遗留

- 真实 loose 间隙 2 处（冠环 1.38 m、裙座簇 7.1 cm）均为已连接分量、不 floating；如需复核可看 `audits/audit_mega_spire_components.json`。
- `n_loose_gap=121` 中 119 个是 0.0000 级浮点余差（审计按 `0<best` 计数），无法在保持精确贴合的前提下归零；建议 m16 汇总时按 `gap≥0.005` 过滤"真实间隙"（本件为 2）。
- 未做 LOD 版本（单一高模）；若 m15 需要 ultra 降级，可仅加载 base/shaft/crown 三节点（去掉缆索/轿厢）。
- 无透明材质、无动画、无相机/灯光节点。

STATUS: READY
