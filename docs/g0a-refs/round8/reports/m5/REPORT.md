# m5 — `mega_megablocks.glb` 赛博巨楼套件（RED STARBASE 第八轮「天穹围城」）

**STATUS: READY** — 6 节点套件已落盘；预算 PASS、three 载入 ok、visual_audit 全零（bnd/nm/deg/inv/float/enclosed/inter/copl/dup = 0）、两次构建 sha256 一致、预览 9 张。

## 1. 产物路径

| 类型 | 路径 |
|---|---|
| 成品 GLB | `out/mega_megablocks.glb`（1,146.7 KB / 1,174,264 B，sha256 `72b1f1860e8c92d8a7af0b260757dd6176238f24dc140b73942aeae4c5451d60`） |
| 构建脚本（Blender 5.2，可重跑） | `scripts/build_mega_megablocks.py` |
| 贴图脚本（PIL+numpy，确定性） | `scripts/make_windows_tex.py` → `scripts/tex/mega_windows_1024.png`（GLB 唯一内嵌贴图） |
| 一键重跑 | `scripts/run_all.sh`（贴图→构建→sha→预算→three_load→visual_audit） |
| 辅助脚本 | `scripts/glb_inspect.py`（GLB 逐节点/逐材质面积、立面占比）、`scripts/coplanar_probe.py`（共面重叠全量定位，与 visual_audit 同容差）、`scripts/preview_nodes_night.py`（单节点夜景+kit 夜景 Cycles 预览） |
| 审计 | `audits/audit_mega_megablocks.json`（官方 visual_audit）、`audits/glb_inspect.txt`、`audits/budget_check.txt`、`audits/three_load_check.json`、`audits/sha256.txt` |
| 构建摘要 | `scripts/build_report.json` |
| 预览（9 张，Cycles CPU） | `previews/mega_megablocks_{threeq,front}.png`（官方脚本，700×860 24spp）、`previews/night_megablock_{a..f}.png`（单节点 3/4 夜景 520×700 12spp）、`previews/night_kit_hero.png`（整套夜景 760×480） |

重跑（在 `$OUT` 下）：
```bash
PYTHONHASHSEED=0 python3 scripts/make_windows_tex.py
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python scripts/build_mega_megablocks.py
bash scripts/run_all.sh          # 贴图+构建+预算+three_load+audit 全流程
```

## 2. GLB 结构与每节点指标（Y-up，glTF 米）

6 个独立节点，**各自网格以自身原点建模**（底心 `(0,0,0)`，+Y 上，**+Z 正面 = Blender −Y**）。GLB 内仅为套件摆开给了节点平移（3 列×2 行，见 §6；m12 取节点自身原点几何时忽略平移）。

| 节点 | 造型 | 高 (m) | 本地包围盒 x / y / z (m) | 平面 (x×z) | tris | verts | 窗带立面占比* |
|---|---|---|---|---|---|---|---|
| `megablock_a` | 退台板楼（3 级退台 + 冠部灯塔） | **300.0** | ±57.35 / 0..300 / −39.55..40.70 | 112×78 | **1976** | 2842 | 61.1% |
| `megablock_b` | 双塔连体（双塔 + 3 道玻璃天桥） | **360.0** | ±56.35 / 0..360 / −32.55..33.70 | 110×64 | **3628** | 4912 | 60.4% |
| `megablock_c` | 悬挑堆叠（6 块错位堆叠 + 斜撑 + 光环冠） | **420.0** | ±53.35 / 0..420 / −37.55..38.70 | 104×74 | **3372** | 4248 | 63.4% |
| `megablock_d` | 弧面塔（32 段圆角平面 3 段收分 + 尖塔） | **480.0** | ±53.35 / 0..480 / −39.55..40.70 | 104×78 | **3896** | 4458 | 70.7% |
| `megablock_e` | 门洞塔（双腿 32×204m 巨门 + 门楣 + 上部塔身） | **560.0** | ±59.35 / 0..560 / −39.55..40.70 | 116×78 | **3720** | 5044 | 62.6% |
| `megablock_f` | 切角摩天楼（八边大切角 4 级收分 + 尖塔） | **640.0** | ±60.35 / 0..640 / −40.55..41.70 | 118×80 | **3576** | 4894 | 61.3% |
| **合计** | — | — | — | — | **20168** | **26398** | 10 材质 / 1 贴图 |

\* 窗带立面占比 = `mega_windows` 材质在**全部竖直面面积**中的占比（`scripts/glb_inspect.py` 逐三角形统计，保守口径：分母含所有嵌入件隐藏竖面、霓虹、钢材、玻璃；仅可见外立面口径会更高）。全部节点 ≥ 60.4%，六件加权 ≈ 63.9%。
每节点 tris ≤ 4000（最大 d = 3896），合计 20168 ≤ 23000。

### 2.1 立面语言（六件共用，但造型各异）

- **窗带**：核心筒（`mega_dark`）+ 每 18m 周期 `[15m mega_windows 外凸窗带 0.9m（挑檐/窗台水平单条，深色 trim 收边）+ 3m 内凹深缝]`；末段窗带按剩余高度自适应拉伸（`band_fill`），每段塔身顶部保留 **7m 深色设备层 + 2m 压顶**（`louver_bank` 放置 `mega_hull` 百叶箱）。占比 60–71%。
- **角部刀锋**：每段 4 片 `mega_steel` 角鳍，中心落在切角/倒角斜面上（跨在斜面两侧，外凸 1.4–1.9m），随退台逐段内收。
- **霓虹**：每塔 4–8 条竖向霓虹（正面/背面/侧面，跨带外凸 1.7m，青/品红交替 + 琥珀），裙房 2 道环向霓虹腰带（`neon_amber` + `neon_magenta`，外凸 0.55m 的环带），塔冠发光项圈（`crown_lantern` collar），角鳍顶端/桅顶 `neon_red` 航标（8 面光滑双锥）。
- **裙房**：2–3 级退台商业裙房（112×78 ~ 118×80），窗带 + 琥珀腰线（z≈10–12）+ 6 块品红/青招牌条（z≈13–17）+ 暗色入口凹龛 + 发光门框（青或琥珀）+ 两侧琥珀带与 3 组侧招；z=0.8m 起（门槛/台阶）。
- **屋顶冠部**：玻璃灯塔（`mega_glass`，四角钢柱）+ 发光项圈 + 3 级收分压顶 + 4 角小塔（琥珀顶）+ 主桅 + 红色主航标（顶点=标称高度）+ 2–4 根侧天线。
- **设备/退台**：各退台平台（shelf）上放 `mega_hull` 设备箱（≥1.1m 离墙、底贴平台）；c 另有 5 处 5m 高深色核心筒转换层（含 trim+琥珀环）及 10 根斜撑杆、24 段发光光环冠（Ø54m）。

### 2.2 `mega_windows` 贴图（1024×1024，内嵌 PNG 170,115 B）

- 8 开间 × 16 层 / tile；UV 映射 **1 tile = 48m × 48m**（6m 开间 × 3m 层高，窗带高度均为 3m 整数倍，v 连续对齐楼层）。
- 每格深色幕墙底板 + 横向带窗（中竖梃分 2 扇，随机百叶/室内剪影/横梃/过亮核 10%）；20% 熄灯深玻璃+反光条；亮窗配色 青36% / 琥珀29% / 品红17% / 冷白18%（沿用 R7 色板）。亮窗面积 30.8%，均值 0.186，max 1.0。
- 无缝：U/V 环绕边界差 0.0007/0.0034 < 内部相邻差 0.0054/0.0149（`make_windows_tex.py` 自检输出）。`samplers` 默认 REPEAT。
- 材质：`mega_windows` base (0.012,0.013,0.020) / metal .20 / rough .35，emissiveMap=该贴图，**KHR_materials_emissive_strength = 2.6**。

## 3. 预算自检（`docs/GDD-refs/m14/art_budget_check.py` → `audits/budget_check.txt`）

```
asset              class     tris  limit     KB  texMB  res mats  verdict
mega_megablocks    prop_kit 20168  25000   1147    4.2 1024   10  PASS
```
| 项 | 实测 | 限值（规则 5 / WP m5） |
|---|---|---|
| tris | 20168（单节点最大 3896） | ≤25000（WP: 单节点 ≤4000、合计 ≤23000） |
| verts | 26398 | ≤30000 |
| 文件 | 1146.7 KB | ≤3072 KB |
| 贴图 | 1 张 1024×1024 → 4.19MB raw RGBA | ≤1024px，总像素×4≤6MB |
| 材质 | 10（全部 R7 调色板名，无自创） | ≤12（目标 ≤10） |
| 扩展 | `KHR_materials_emissive_strength` | 规则 7 |

材质清单（与 R7 完全一致，导出 JSON 已核对）：`mega_dark` (.015,.016,.022 m.35 r.55) `mega_steel` (.075,.085,.11 m.85 r.32) `mega_hull` (.16,.17,.20 m.25 r.68) `mega_glass` (.01,.02,.045 m.10 r.12) `mega_trim` (.30,.32,.36 m.70 r.40) `mega_windows`（近黑底+贴图 2.6）`neon_cyan` (0.05,0.92,1.0 ×5) `neon_magenta` (1.0,0.08,0.62 ×5) `neon_amber` (1.0,0.42,0.05 ×4.5) `neon_red` (1.0,0.05,0.03 ×6)。未用 `mega_rust` / `neon_white` / `mega_ads`（规则 7：ads 仅 m6/m7）。全部 `doubleSided:false`。

## 4. 审计与校验

| 检查 | 结果 |
|---|---|
| `three_load_check.mjs` → `audits/three_load_check.json` | **ok:true**；nodeCount=6，meshes=60（6 节点×10 材质 primitive），tris=20168，verts=26398，整包 bbox `[-192.35,0,-98.55]..[195.35,640,98.7]` |
| `visual_audit.py` → `audits/audit_mega_megablocks.json` | `AUDIT_DONE mega_megablocks obj=6 tris=20168 bnd=0 nm=0 deg=0 right=12152 sharp=13292 axis=0.87 comps=520 float=0 gap=377 inter=0 copl=0 z=[0.000,640.000]` |
| audit 关键字段 | `boundary_edges=0, nonmanifold_edges=0, inconsistent_edges=0, degenerate_faces=0, inverted_closed_shells=0, loose_verts=0, loose_edges=0, n_floating=0, n_enclosed=0, n_intersecting_object_pairs=0, n_coplanar_pairs=0 (area 0), duplicate_face_groups=0`；6 个对象逐对象 bnd/nm/inc/deg 全 0；10 材质 `double_sided=false`；`n_images=1 (mega_windows_1024 1024×1024)` |
| 共面专项 | `coplanar_probe.py`（同容差 q=0.32m、copl_tol=0.512m）：`COPLANAR_PAIRS 0` |
| 确定性 | 两次独立构建 sha256 相同：`72b1f186…51d60`（`audits/sha_run1.txt` / `sha_run2.txt` / `sha256.txt`） |
| 预览 | 官方 `preview_cycles.py` 两视角 `threeq`、`front`（700×860，24spp，Cycles CPU）+ 自写夜景 7 张（`scripts/preview_nodes_night.py`，520×700 单节点 3/4 视角 12spp，760×480 套件夜景；深蓝 World + 冷月光 + 弱补光，**无辉光/后处理**） |

**关于 `gap=377`（loose_gap，信息项）**：同 R7 m5，审计对 gap ∈ (0, 6.4m] 的组件一律计入 loose_gap（且 `best ≤ gap_tol=1.28m` 时跳过 BVH 穿透判定）；本套件所有附件或**精确贴合**（基准面共点，best=0）或嵌入 0.25–1.4m（采样最近距离 0.02–1.28m），`n_floating=0 / n_enclosed=0` 佐证全部连通/落地；JSON 截断的 15 条最大 gap ≤ 0.6m。`right_edges/narrow_faces` 同为硬边钢构+薄板造型的信息项。

## 5. 迭代记录（关键修复）

1. **v1（初版）**：6 件成形，但 d=5848 tris 超 4000；立面窗占比仅 35–51%。→ 改 `band_fill` 自适应窗带排程（15m 窗带+3m 缝、末带拉伸、顶部 7m 设备层+2m 压顶）+ 削减 d 的 32 段环带数（44m 大窗带×8/9m 顶设备层）、8 边形塔冠鼓座、正面/背面双肋；占比升至 60.4–70.7%，d 降至 3896。
2. **审计 v1**：`nm=12`（门框竖梃与门楣共角点焊接）、`copl=144`、fins 悬空（切角平面误用外接盒角）→ 重写 `corner_fins`（中心落在切角斜面上、跨面嵌入）、`portal()`（凹龛/竖梃/门楣三套不同的背面与底面平面，互不共点）、露台设备箱统一规则（底贴平台、离墙 ≥1.1m）、c 核心筒改为 5 段 5m 转换层短芯（消除内部隐藏面）、e 门楣放大到 94.4×66.4 包住腿顶、b 双塔改 42m 宽（离裙房侧墙 2m）、`crown_lantern` 重排（玻璃/柱/项圈/压顶平面两两错开 ≥0.7m）。
3. **审计 v2**：`bnd=0 nm=0 deg=0 inv=0 float=0 inter=0 copl=0 dup=0`，两次构建 sha256 一致。

## 6. 集成注意点（m12）

- **节点名**：`megablock_a` … `megablock_f`；原点=底心、+Y 上、**+Z 正面**（正面=大门/招牌/主霓虹在 +Z 侧；glTF 本地 z 最大值为正面）。
- **GLB 内摆位平移**（仅供预览/审计；套件取节点**自身原点**几何，m12 忽略该平移）：`a(-135,0,58) b(0,0,58) c(135,0,58) d(-135,0,-58) e(0,0,-58) f(135,0,-58)`。
- **避让半径建议**：按本地包围盒最大半宽计 `a 62 / b 62 / c 58 / d 58 / e 65 / f 66`（含招牌/鳍片余量）；高度 300/360/420/480/560/640。
- **材质合并**：10 个材质名与 R7 调色板一致。`neon_*` 4 色（无 neon_white）发射色/强度与 R7 完全相同（5/5/4.5/6）→ 按 m12 的 neon 签名合并；`mega_dark/steel/hull/glass/trim` 参数与 R7 资产逐位一致 → 并入既有静态桶；**`mega_windows` 自带独立 1024² 贴图 uuid → 静态桶 +1（全 6 节点 1 draw）**。未用 `mega_ads`（不产生 ads 桶）。
- **UV**：`mega_windows` UV 为周长 u/48、v=z/48（连续无接缝，环绕 repeat）；其余材质 UV 为位置平面投影（16m 尺度，仅满足全 UV 要求，无贴图不敏感）。法线/切线仅导出 normals（无 tangents）。
- **阴影/合并**：按 WP 由 m12 统一 `castShadow=false`、`matrixAutoUpdate=false`、`rsbNoMerge=true`，静态按材质签名合并；所有节点均为单 mesh 10 primitive（每节点 10 draw 合并后 → 1 窗桶 + 5 共享桶 + 4 霓虹桶）。
- **层次带**：a=300 落 250–350 带；b=360；c=420 落 400–470 带；d=480 / e=560 / f=640 落 500–720 带 → 配合 R7 巨构可同时命中 4 个层次带。

## 7. 遗留 / 未做

- 无 Chromium/WebGL，本件未做浏览器内 three.js 实景截图（已用 GLTFLoader Node 载入校验 + Cycles 实景预览；m12/m16 集成后再确认）。
- 预览为纯 Cycles 直接成像（无 bloom/星芒后处理），实际夜景亮度依赖 m11 后期；窗带发光已按强度 2.6 写入（与原 R7 资产同档）。
- `loose_gap=377` 为审计采样口径信息项（见 §4），非悬空；如需强制为 0 可将全部嵌入件改为精确贴合或 ≥1.3m 深嵌，但会增加共面风险，故保留现状。
- 未改 `public/assets`、`src`、`docs`、`tools`、`index.html` 及他人目录；仅写 `.ultramath/smy2ic203/m5/`。

STATUS: READY
