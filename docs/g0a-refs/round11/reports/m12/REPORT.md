# m12 · `mega_festival_kit.glb` — 盛典节庆套件 (Festival kit, R11)

**STATUS: READY** — 3 节点套件：`mortar_pod`（发射筒阵）/ `lantern_rig`（灯笼/灯串挂架）/ `stage_sign`（节庆灯牌）。
**7 956 tris**（≤ 8 000；节点上限 2800/3300/2400 全满足）、**12 778 glTF verts**（≤ 30 000）、**465.9 KB**（≤ 3072 KB）、
**8 个共享调色板材质**（≤ 8，0 贴图 / 0 像素）、`KHR_materials_emissive_strength` 齐全（cyan 5.0 / magenta 5.0 / amber 4.5 / white 4.0）；
`art_budget_check` **PASS**、`three_load_check`（three r169）**ok:true**、`visual_audit` **bnd=0 nm=0 deg=0 inv=0 float=0 inter=0 copl=0**（另 inconsistent=0 / loose=0 / duplicate=0 / enclosed=0）；
两次独立重建 sha256 逐字节一致 `ff86e1f5671ed531120e70633f167ef2f2d051028907115b56bb7b6a8d114ef1`；
`out/selftest.mjs` exit 0（46 项全过）；13 张 Cycles 预览；`audits/anchors.json` 含局部锚点 + 推荐挂点表 + 48 个烟花发射点。

## 1. 产物路径（均在 `.ultramath/smy3piz6g/m12/`）

| 文件 | 说明 |
|---|---|
| `out/mega_festival_kit.glb` | 成品 GLB（477 120 B = 465.9 KB，sha256 `ff86e1f5…4ef1`） |
| `out/selftest.mjs` | 独立 Node 自检（仅 node 内置模块；校验 GLB + 锚点 + 审计日志 + 预览数；exit 0 打印 JSON） |
| `scripts/kit_spec.py` | 几何/锚点共享常量（build 与 anchors 唯一来源，杜绝漂移） |
| `scripts/build_mega_festival_kit.py` | Blender 程序化建模/UV/导出脚本（固定常量、无 RNG、可重跑） |
| `scripts/anchors.py` | 由同一组常量 + 实测 GLB bbox 导出局部锚点 → `audits/anchors.json` |
| `scripts/mounts_probe.mjs` | 只读导入 `src/world/megacity.js` / `height.js`：按 megacity 同款 host→world 公式解析推荐挂点、对比 R10 41 个既有 showMount 距离、实测广场地面高、生成 48 个烟花发射点，回写 `anchors.json` 并输出 `audits/mount_probe.json` |
| `scripts/glb_report.py` | 独立 stdlib GLB 盘点：逐节点 tris/verts/本地 bbox/闭合壳/调色板/形状/锚点 + **逐 primitive 开壳预测 vs `SHEET_MATERIALS`** → `audits/glb_report.json` |
| `scripts/art_budget_json.py` | 导入官方 `docs/GDD-refs/m14/art_budget_check.py`（只读）输出机器可读 `audits/art_budget.json` |
| `scripts/preview_kit.py` | 逐节点 昼/三视/夜 + 整列 + 整阵预览（Cycles CPU，自动取景 88% 画面、不裁切） |
| `scripts/preview_stats.py` | 预览亮度/色相统计 → `audits/preview_stats.json` |
| `scripts/run_all.sh` | 一键重跑（两次构建比 sha → 三项门禁 → 锚点/挂点/盘点 → [PREVIEWS=1 渲染] → selftest） |
| `audits/art_budget.json` / `audits/budget_check.txt` | 官方预算门禁 + 机器可读副本（PASS，prop_kit） |
| `audits/three_load.json` / `audits/three_load_mega_festival_kit.json` | r169 GLTFLoader 加载结果（ok:true） |
| `audits/visual_audit.json` / `audits/audit_mega_festival_kit.json` / `audits/visual_audit_log.txt` | 官方 `visual_audit.py` 输出（全零） |
| `audits/anchors.json` | 局部锚点 + `recommended_mounts` + `firework_launch_points` + `avoid` + 清距摘要 |
| `audits/mount_probe.json` / `audits/glb_report.json` / `audits/preview_stats.json` / `audits/selftest_out.json` | 挂点探针 / 盘点 / 预览统计 / 自检结果 |
| `audits/build_log*.txt` / `sha256_run{1,2}.txt` | 两次构建日志与 sha256 |
| `previews/*.png` | 13 张 Cycles 预览（§7） |

重跑：`bash .ultramath/smy3piz6g/m12/scripts/run_all.sh`（`PREVIEWS=1` 追加 13 张渲染，约 2.5–3 min / 4 CPU）。

## 2. 规格 / 预算 / 审计

| 项 | 实测 | 限值 | 判定 |
|---|---|---|---|
| 总 tris | **7 956** | ≤ 8 000 | PASS |
| `mortar_pod` tris | **2 768** | ≤ 2 800 | PASS |
| `lantern_rig` tris | **3 076** | ≤ 3 300 | PASS |
| `stage_sign` tris | **2 112** | ≤ 2 400 | PASS |
| glTF verts（三节点合计） | **12 778** | ≤ 30 000（prop_kit） | PASS |
| 文件大小 | **465.9 KB**（477 120 B） | ≤ 3072 KB | PASS |
| 材质数 | **8** | ≤ 8（WP）/ ≤ 12（prop_kit） | PASS |
| 贴图 | 无（0 张 / 0 texture / 0 px） | ≤ 1024 px / ≤ 6 MB | PASS |
| 节点数 / 名称 | 3：`mortar_pod, lantern_rig, stage_sign` | 3 | PASS |
| 朝向 / 原点 | Y-up、+Z 正面、底部中心（底座埋深 0.85–1.20 m） | Y-up 底部中心 +Z | PASS |

`python3 docs/GDD-refs/m14/art_budget_check.py --repo . .ultramath/smy3piz6g/m12/out/mega_festival_kit.glb`（`audits/budget_check.txt`）：

```
asset                 class            tris   limit     KB  texMB   res mats  verdict
mega_festival_kit     prop_kit         7956   25000    466    0.0     0    8  PASS

SUMMARY assets=1 pass=1 fail=0  (exit 0)
```

`three_load_check.mjs`（three r169）→ `ok:true`：`meshes:24`（primitive 数，每节点 8 个）、`tris:7956`、`verts:12778`、
`nodeCount:3`、8 个材质名齐全、整阵 bbox（glTF 空间，+X 摆开）`min [0, −1.2, −4.56] max [42.36, 13.852, 4.9]`。

`visual_audit.py` 日志（`audits/visual_audit_log.txt`）：

```
AUDIT_DONE mega_festival_kit    obj=3 tris=7956 bnd=0 nm=0 deg=0 right=3938 sharp=5396 axis=0.78 comps=360 float=0 gap=337 inter=0 copl=0 z=[-1.200,13.852]
```

- boundary=0、nonmanifold=0、inconsistent=0、degenerate=0、loose verts/edges=0、**inverted_closed_shells=0**、floating=0、enclosed=0、inter=0、**coplanar=0 / 0.0 m²**、duplicate faces=0（详见 `audits/audit_mega_festival_kit.json`）。
- `gap=337`（n_loose_gap）为“表面采样最近距离 ≤ gap_tol 但非 0”的统计（多数是实体内部顶点/近贴面），**不是**悬空；`float=0` 表示每个部件都接地或与主体穿插连通。
- 逐节点闭合壳（`glb_report.py` 按 Q=1e4 焊接）：3 节点 `boundary_edges` 全 0 → **closed=true**。
- **逐 primitive 开壳预测（对齐 `tools/audit_double_sided.mjs`，SHEET=0）**：有边界边的 primitive 只落在
  `mega_dark / mega_hull / mega_steel / mega_trim / neon_cyan / neon_magenta / neon_amber`（全部已在 `src/world/assets.js` 的 `SHEET_MATERIALS` 白名单内）；`neon_white` 全部为闭合 primitive（烟花弹白壳做了独立闭合 6 边短柱）→ **集成无需改 `SHEET_MATERIALS`**（`glb_report.checks.sheet_forecast_ok=true`、`sheet_materials_missing=[]`）。
- `out/selftest.mjs`（`node out/selftest.mjs` → exit 0）：46 项全 true（节点/预算/调色板/发光强度/无贴图/闭合/原点/尺寸/锚点/推荐挂点/48 发射点/审计全零/three_load/budget/两次 sha/预览数）。
- `glb_report.json` → `all_checks_ok: true`。

## 3. 节点尺寸 / 本地包围盒（glTF 空间：Y 上，+Z 正面；节点 TRS 清零后的本地坐标）

| 节点 | tris | glTF verts | prims | 本地 bbox min | 本地 bbox max | 尺寸 (X×Y×Z) | 埋深 | GLB 内 translation.x |
|---|---|---|---|---|---|---|---|---|
| `mortar_pod` | 2 768 | 4 044 | 8 | `[-4.91, -0.85, -4.56]` | `[4.91, 7.285, 4.90]` | 9.82 × 8.14 × 9.46 | 0.85 m | 4.9100 |
| `lantern_rig` | 3 076 | 4 718 | 8 | `[-6.395, -1.20, -2.375]` | `[6.395, 13.852, 2.48]` | 12.79 × 15.05 × 4.86 | 1.20 m | 19.2150 |
| `stage_sign` | 2 112 | 4 016 | 8 | `[-6.875, -1.10, -1.775]` | `[6.875, 10.15, 4.45]` | 13.75 × 11.25 × 6.23 | 1.10 m | 35.4850 |

- 每节点**原点 = 底部中心 (0,0,0)**（底座/承台占地中心），y=0 为地面基准，+Y 上，+Z 正面（Blender −Y 建模 → glTF +Z）。
- 三节点在 GLB 内仅沿 +X 摆开（4 m 间隔，`translation.x = 4.91 / 19.215 / 35.485`）；取用时**清零 position（rotation 保持 0）**即可，本地几何已围绕各自原点建模。
- `mortar_pod`：炮口最高点 y=7.285；`lantern_rig`：顶灯尖 y=13.66、灯罩顶 y=13.852；`stage_sign`：冠饰顶 y=10.15。

## 4. 几何构成（Blender 程序化建模；glTF 正面 = Blender −Y）

### 4.1 `mortar_pod`（2 768 tris，8 材质全用）
- **承台**（埋深 0.85）：9.2×7.8 倒角八边底板（mega_hull）+ 9.8×8.4 深色裙边（mega_dark，−0.60..−0.10）+ 9.6×8.2 mega_trim 装甲腰带（0.18..0.62）；4 个 1.7×1.7 倒角钢角墩（0..1.50）+ 4 颗 neon_amber 角灯（八面体，z 1.64）；前面检修盖（mega_dark）+ neon_amber 条；两侧 neon_cyan 状态条；前伸斜坡踏板（mega_hull）；后部动力舱（mega_steel）+ 2 条 mega_dark 散热槽 + 排气筒（6 边钢 + neon_amber 口环）。
- **回转台**：12 边 mega_steel 转鼓（r 3.00，0.72..1.45）+ mega_trim 法兰（r 3.35，0.95..1.25）+ neon_amber 状态环（r 3.30，1.22..1.36）；4 个钢制制动夹块。
- **摇架**：3 根梯级钢轨（6.6×0.62×0.55，分别托住 back/mid/front 三排）+ 两块 9 边阶梯形侧颊板（2.95..3.35 / −3.35..−2.95，含前斜坡、双台阶）+ 2 个 10 边耳轴盘（megasteel + trim 盖）+ 2 根横向拉杆（6 边）+ 2 根俯仰作动筒（6 边）；后部护栏（2 横杆 + 2 端柱）。
- **12 根发射筒**（3 排 × 4 列，仰角 80/74/68°，方位 −19/−6.5/+6.5/+19°，筒长 3.62 m，绕 Z 扇形展开并向前倾）：
  10 边筒身（mega_hull 两段 + 筒口发光带 neon_cyan/neon_magenta 按列交替，内列品红/外列青）、底盖 mega_dark、顶盖 mega_trim；
  **独立闭合 6 边 neon_white 弹头短柱**（d 3.56..3.72，r 0.415，凸出筒口 0.10 m，作为“已装弹”白热芯）；
  8 边 mega_trim 筒口箍（r 0.55，d 3.20..3.48）+ 8 边 mega_trim 基座套（r 0.53，d 0.30..0.58）。
- **附件**：2 只带 mega_trim 箍带的弹药箱（后甲板）、控制台（mega_steel + neon_cyan 屏 + 6 边天线 + neon_amber 顶灯）。

### 4.2 `lantern_rig`（3 076 tris，8 材质全用）
- **承台**（埋深 1.20）：4.6×4.2 倒角底板（mega_hull）+ 5.0×4.6 mega_trim 腰带 + 5.15×4.75 深色裙边；4 个 1.1×1.1 倒角钢角墩 + 4 颗 neon_amber 角灯；检修盖 + neon_amber 条 + 两侧 neon_cyan 条。
- **13.5 m 锥形四弦格构塔**：4 根 6 边锥形主弦（半宽 0.92→0.52，z 0.55→10.45，r 0.17→0.11）；4 道方环框（z 2.20/4.50/6.80/9.10）+ 顶部框（10.05..10.32）；5 跨 ×4 面 4 边斜撑（相位 45°，端部在框内收 0.09 m 防相邻跨共面）；2 道箍带（z 3.00 neon_cyan / z 7.60 neon_magenta：mega_trim 方环 + 霓虹方环）；正面 8 根 4 边爬梯横档。
- **顶盘/顶灯**：12 边 mega_steel 顶鼓（r 1.05，10.12..10.90）+ mega_trim 法兰（r 1.20，10.70..11.00）+ 8 边颈柱；**顶部大灯笼**（8 边 4 段琥珀灯体 r 0.52，中心 y 11.98）+ mega_trim 顶环 + 6 边尖顶（至 13.58）+ neon_amber 顶珠（13.66）。
- **两层上翘悬臂**（左右镜像）：上层 6 控制点至 ±6.15 m（尖端上翘至 11.15），截面 w 0.52→0.26 / h 0.46→0.22 的 6 边倒角扫掠；下层 5 控制点至 ±3.20 m（尖端 8.30），w 0.44→0.22 / h 0.38→0.18；4 根 6 边尖顶 + amber 顶珠；4 根 4 边斜拉杆（塔身→悬臂）。
- **12 盏灯笼**（上层 4/侧，x=3.55/4.40/5.15/5.75；下层 2/侧，x=1.75/2.65；下垂 0.55–1.15 m）：8 边 4 段琥珀灯体（r 0.40，半高 0.52）+ mega_trim 上下盖 + 4 边吊杆（入臂 0.10 m、入灯顶 0.06 m）+ 4 边收尖流苏（0.26 m）。
- **4 条弧垂灯串**：塔头/箍带前脸 → 上/下悬臂，二次抛物弧垂 0.55/0.35 m，4 段连续 4 边扫掠杆（单壳）+ 3 颗 octa 灯泡（amber/cyan/magenta/white 交替）。

### 4.3 `stage_sign`（2 112 tris，8 材质全用）
- **双塔柱**（x=±5.0，埋深 1.10）：3.2×3.0 倒角底板（mega_hull）+ 3.6×3.4 mega_trim 腰带 + 3.75×3.55 深色裙边；前后各 1 块 1.6×0.85 倒角钢墩；8 边锥形柱（r 0.66→0.46，0.55→8.35）；mega_trim 箍（z 2.35..2.70）；2 道霓虹环（z 3.60..3.86 / 6.55..6.81，左青右品红互换）；柱前 neon_amber 竖光条 + 外侧 neon_cyan 竖光条；4 根 4 边前爬梯横档；mega_trim 柱顶盖 + 6 边尖顶（至 9.82）+ neon_amber 顶珠（9.90）。
- **舞台底槛**：10.4×1.15 倒角横梁（mega_hull，z −1.025..0.125）+ 10.8×0.32 mega_trim 压顶（−0.06..0.26）+ neon_amber 前条 + 2 段 neon_cyan 端条。
- **灯牌主体**（中心 z 5.75）：9.5×4.7 倒角背壳（mega_hull，y 0.10..0.62）+ **9.9×5.1 / 内孔 8.4×3.8 mega_trim 倒角框**（y −0.30..0.20，封闭框体，内凹 0.06）+ 9.0×4.3 mega_dark 面板（y −0.22..0.18）。
- **中心烟花徽标**：8 边 mega_trim 圆章（r 0.46）+ neon_white 芯盘（r 0.29）+ **8 条放射光条**（r 0.62..1.55，宽 0.14；四正向 neon_white，对角青/品红交替）+ 4 颗 neon_amber 菱形铆灯（r 1.70）。
- **左右星纹灯字**（x=±2.95）：各 4 条互不重叠 neon_amber 灯条（上/中短/左竖/下）+ 2 颗菱形灯（左青右品红）。
- **顶部冠饰**（枢轴 z 8.30）：8 边 mega_trim 轮毂（r 0.42）+ neon_white 芯盘（r 0.27）+ **7 片扇叶**（30°..150° 每 20°，r 0.34..1.68，宽 0.11；青/白/琥珀/白/琥珀/白/品红），冠顶 y 9.98。
- **灯牌边框跑马灯**：上/下边框各 11 颗 + 左右边框各 6 颗 = **34 颗 octa 灯泡**（amber/white/cyan/magenta 循环）。
- **结构件**：2 个柱-牌夹块、2 根 6 边斜撑（柱→牌背）、2 根 6 边后斜柱（基座→牌背）、2 条背面 mega_trim 竖筋、1 只背面检修盒。
- **舞台鼓台**（中心 y −1.95 Blender → glTF z +1.95）：12 边 mega_hull 鼓台（r 2.35，顶 +0.38，埋深 0.55）+ mega_trim 环（r 2.50）+ neon_amber 环（r 2.44，顶 +0.28）+ 4 只钢制 uplight 灯箱与 amber 灯珠（45°+90k，r 1.85）。

## 5. 材质（8 种，全部取自共享调色板；无贴图）

| 材质 | 参数 (base RGB / metal / rough) | 发光强度 | 出现节点 tris（mortar_pod / lantern_rig / stage_sign） |
|---|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 / .35 / .55 | — | 446 / 770 / 310 |
| `mega_steel` | 0.075,0.085,0.110 / .85 / .32 | — | 348 / 444 / 352 |
| `mega_hull` | 0.160,0.170,0.200 / .25 / .68 | — | 568 / 264 / 88 |
| `mega_trim` | 0.300,0.320,0.360 / .70 / .40 | — | 774 / 498 / 406 |
| `neon_cyan` | (0.05,0.92,1.00) | **5.0** | 156 / 80 / 220 |
| `neon_magenta` | (1.00,0.08,0.62) | **5.0** | 120 / 56 / 172 |
| `neon_amber` | (1.00,0.42,0.05) | **4.5** | 116 / 940 / 352 |
| `neon_white` | (0.85,0.95,1.00) | **4.0** | 240 / 24 / 212 |
| 合计 | | | **2 768 / 3 076 / 2 112 = 7 956** |

（`mortar_pod` 2 768 = 446+348+568+774+156+120+116+240；`lantern_rig` 3 076；`stage_sign` 2 112。）
`KHR_materials_emissive_strength` 仅写入 4 个 neon 材质（5.0/5.0/4.5/4.0）；4 个 PBR 材质无该扩展。
所有 primitive 均带 `POSITION + NORMAL + TEXCOORD_0`（8 m 盒投影 UV，无贴图）。未使用 `mega_glass` / `neon_red`（esthetic 选择，调色板 ≤8 达标）。

## 6. 锚点（节点本地 glTF 坐标：x, y↑, z+ 正面；完整 JSON 见 `audits/anchors.json`）

### 6.1 `mortar_pod` — 12 炮口（m4 烟花可直接用）
- `slew_center = (0, 1.05, −0.05)`，转鼓半径 3.00，法兰 3.35，琥珀环顶 1.36；承台顶 `plinth_top_y = 0.80`。
- `muzzles[12]`：每条含 `index, row(back/mid/front), col, base, muzzle_center, dir, elev_deg, az_deg, accent, radius 0.42, collar_radius 0.55, length 3.62`。
  - 示例：`index 0`（back 排 col0）`muzzle_center = (−2.748, 6.997, −0.775)`，`dir = (−0.0565, 0.9848, 0.1642)`（仰角 80°，方位 −19°）。
  - `dir` 从 `muzzle_center` 指出筒口，全部 `dir.y ≥ 0.927`（仰角 68–80°）；`muzzle_center` 位于白壳短柱下方 0.10–0.22 m 的发光带处。
  - 角度扇形：仰角 68–80°，方位 −19°..+19°；并列间 `accent`：外列 neon_cyan / 内列 neon_magenta。
- 其他：`service_hatch = (0, 0.10, 4.15)`，`front_ramp_z = 4.90`，`console = (1.90, 1.50, 3.06)`，`exhaust_stack_top = (0.85, 1.95, −4.15)`，4 角灯 `corner_beacons`。

### 6.2 `lantern_rig` — 12 灯笼 / 4 灯串 / 悬臂/塔顶
- 塔身 `base_y 0.55 → top_y 10.45`，半宽 0.92→0.52；框 `frames_y = [2.20,4.50,6.80,9.10]`；箍带 `cyan@3.00, magenta@7.60`；横档 8 根 (1.4..9.8)。
- 顶鼓中心 `(0, 10.51, 0)` r 1.05；法兰 r 1.20 (10.70..11.00)；**顶灯** 中心 `(0, 11.98, 0)` r 0.52 half_h 0.676；尖顶 `(0, 13.58, 0)`；顶珠 `(0, 13.66, 0)`。
- `arm_tiers`：upper `span_half_m 6.15`、`tip_pos_x = (6.15, 11.15, 0)`（镜像 `tip_neg_x`），截面 w 0.52→0.26 / h 0.46→0.22；lower `span_half_m 3.20`、`tip_pos_x = (3.20, 8.30, 0)`，w 0.44→0.22 / h 0.38→0.18。
- `lanterns[12]`：`tier(upper/lower), side(L/R), center, top, hang_from, arm_z, drop, radius 0.40, half_height 0.52, tassel_tip, color neon_amber`。
  - 上层中心 y = 8.343 / 8.752 / 8.789 / 9.444（x = ±3.55 / ±4.40 / ±5.15 / ±5.75）；下层中心 y = 6.442 / 6.357（x = ±1.75 / ±2.65）。
- `light_strings[4]`：upper 2 条（塔头 `(±0.62,10.46,−0.80)` → 悬臂 x=±4.40 `(±4.40,10.22,0)`）、lower 2 条（箍带 `(±0.62,7.60,−0.80)` → 悬臂 x=±2.40），各 5 点 4 段，3 灯泡。

### 6.3 `stage_sign` — 面板/徽标/冠饰/跑马灯/舞台
- 双柱 x=±5.0，柱顶尖 `(±5.0, 9.82, 0)`、顶珠 `(±5.0, 9.90, 0)`。
- 灯牌：中心 `(0, 5.75, −0.16)`；框外 9.9×5.1，**内孔（可视面）8.4×3.8**，框前平面 z=+0.30，面板前 z=+0.22，背壳后 z=−0.62。
- `face = {center (0,5.75,0.22), normal (0,0,1), width 8.4, height 3.8}`。
- `emblem = {center (0,5.75,0.52), medallion_radius 0.46, ray_inner 0.62, ray_outer 1.55, rays 8, ray_colors […]}`。
- `glyphs`: L `(−2.95, 5.75, 0.26)` / R `(+2.95, 5.75, 0.26)`。
- `crest`: `pivot (0, 8.30, −0.14)`，7 叶（30..150° 每 20°），r 0.34..1.68，宽 0.11，hub r 0.42，core r 0.27，`top (0, 9.98, −0.14)`。
- `marquee`: 34 颗灯（上排 y 7.98 / 下排 y 3.52 各 11 颗 |x|≤3.9；左右边框 x=±4.55 各 6 颗 y 4.35..7.15），前平面 z=+0.36，每颗带颜色。
- `stage_deck`: 中心 `(0, 0.38, 1.95)`，r 2.35（顶 +0.38，埋深 0.55），trim r 2.50，amber r 2.44，4 只 uplight `(±1.308, 0.68, 0.642/3.258)`。

### 6.4 推荐挂点表（`anchors.json.recommended_mounts`，共 15 行；`mount_probe.mjs` 实测生成）

**host-local 10 行**（与 megacity `computeShowMounts` 同款变换：`x=h.x+hsx·lx·cos(hry)+hsz·lz·sin(hry); y=h.y+hsy·ly; z=h.z−hsx·lx·sin(hry)+hsz·lz·cos(hry); ry=hry+lry; worldScale=hostScale·scale`）：

| id | 节点 | host | local (lx, ly, lz) | lry° | scale | 世界 (x, y, z) | ry° | 与既有 41 挂点最近距 |
|---|---|---|---|---|---|---|---|---|
| `lantern_rimwall_03_tower_b` | lantern_rig | rimwall_03 (rimwall_b) | (−80, 179.05, 16) | 0 | 0.95 | (−28.7, 179.1, 415.8) | −195.0 | 159.8 m (`show_rimwall_03_mast`) |
| `lantern_rimwall_04_tower_b` | lantern_rig | rimwall_04 (rimwall_a) | (76, 179.35, 16) | 0 | 1.00 | (−342.9, 179.3, 235.5) | −225.0 | 151.8 m (`show_rimwall_04_mast`) |
| `lantern_rimwall_05_tower_b` | lantern_rig | rimwall_05 (rimwall_b) | (−80, 179.05, 16) | 0 | 1.05 | (−374.4, 179.1, 183.1) | −255.0 | 137.8 m (`show_holotower_beam_0`) |
| `lantern_rimwall_08_tower_b` | lantern_rig | rimwall_08 (rimwall_a) | (76, 179.35, 16) | 0 | 0.95 | (−32.5, 179.3, −414.7) | −345.0 | 151.8 m (`show_rimwall_08_mast`) |
| `lantern_rimwall_09_tower_b` | lantern_rig | rimwall_09 (rimwall_b) | (−80, 179.05, 16) | 0 | 1.00 | (28.7, 179.1, −415.8) | −375.0 | 159.8 m (`show_rimwall_09_mast`) |
| `lantern_rimwall_10_tower_b` | lantern_rig | rimwall_10 (rimwall_a) | (76, 179.35, 16) | 0 | 1.05 | (342.9, 179.3, −235.5) | −405.0 | 151.8 m (`show_rimwall_10_mast`) |
| `mortar_pyramid_0` | mortar_pod | pyramid | (27.5, 808.8, 0) | 90 | 0.72 | (−138.2, 808.8, 625.5) | 260.0 | 19.9 m (`show_pyramid_beam_3`) |
| `mortar_pyramid_90` | mortar_pod | pyramid | (0, 808.8, 27.5) | 0 | 0.72 | (−106.4, 808.8, 603.2) | 170.0 | 19.9 m (`show_pyramid_beam_0`) |
| `mortar_pyramid_180` | mortar_pod | pyramid | (−27.5, 808.8, 0) | −90 | 0.72 | (−84.1, 808.8, 635.1) | 80.0 | 19.9 m (`show_pyramid_beam_1`) |
| `mortar_pyramid_270` | mortar_pod | pyramid | (0, 808.8, −27.5) | −180 | 0.72 | (−115.9, 808.8, 657.4) | −10.0 | 19.9 m (`show_pyramid_beam_2`) |

- **lantern_rig ×6**：选在每道保留 rimwall 弦的**第二座塔 `tower_b`**（`HOST_ANCHORS` 实测塔顶 rimwall_a 179.2 / rimwall_b 178.9，位于 local (+76/−80, 16)，与 R9 `laser_mast` + R10 `holo_ribbon` 占用的 tower_a 相对弦另一端，相距 ~150 m）。取 `ly = top + 0.15`：底座 1.2×scale 埋入塔内 ≥0.99 m，0.65×scale 的 trim 腰圈坐在塔顶之上；`lry=0` 使 12.4 m 灯串跨度沿弦切线方向；scale 0.95/1.00/1.05 沿用 R9/R10 repeat 倍率。
- **mortar_pod ×4**：pyramid 外堆堞环（实测 808.8–809.4，r 27.0–28.5）的 0°/90°/180°/270° 方位（R9 beam_pod r 23.5 与 R10 sky_fan r 24 占 45°+90k 对角方位）；scale 0.72 使筒顶 808.8+0.72×7.285 = **814.05** < sky_fan 环底 810+4.8 = **814.8**；`lry=90−az` 使炮阵正面朝外。**注意**：塔顶堆堞是薄环檐，装好后需目视确认底座没有明显悬出（如需要可降到 0.65 或改挂其他 host）。
- **firework_launch_points**：上表 4 个 pyramid mortar_pod 的 12 炮口 = **48 个世界坐标发射点**（含 `x,y,z,dx,dy,dz,accent,row,col,pod`）。**注意**：m4 `fireworks.js` 目前把 `anchors` 限定为 `y ≤ 140` 的发射台并把爆点放在自带 site 表（r 372–450, y 44–74）；本表炮口在 y≈814，属“视觉发射源”，除非 m4 放开高度限制，或协调者把 mortar_pod 挂到低处（同一 host→world 变换，`anchors.json` 已给每筒本地 `muzzle_center/dir`）。`anchors.json.firework_launch_note` 已写明。

**world 5 行**（地面高度由 `heightAt(x,z)` 实测 = 0.60）：

| id | 节点 | 世界 (x, y, z) | yaw° | scale | 尺寸（宽×高×深） | 说明 |
|---|---|---|---|---|---|---|
| `stage_sign_hub_plaza_north` | stage_sign | (−5.4, 0.60, 15.3) | 180 | 0.78 | 10.73 × 8.78 × 4.85 | 朝 −Z 面向 hub/出生点；底座 1.10×0.78 埋深（底 −0.26）；与 atrium 前脸（x≥1, z 14.27..19.73）清 1.0 m，距传送台中心 5.3 m（>3.58 净空），离灯环 r7 / 旗杆 (5.53,4) 远。**注意**：0.78 倍在 23 m 处占 hub 画面很大（约 45%×34%），会改变六视点 median/clip，建议先评估或改小（0.6–0.65）或移出计分视点。 |
| `lantern_plaza_-12_4.5` | lantern_rig | (−12.0, 0.60, 4.5) | 110.6 | 0.62 | 7.9 × 9.3 | 可选广场灯阵（+Z 朝向中心）；相对 hab（x≤−14.25）/ 灯环 r7 / 传送台净空 ≥0.65 m |
| `lantern_plaza_12_4.5` | lantern_rig | (12.0, 0.60, 4.5) | −110.6 | 0.62 | 同上 | 相对 arcade（x≥14.25）净空 ≥0.65 m |
| `lantern_plaza_-12_-6` | lantern_rig | (−12.0, 0.60, −6.0) | 63.4 | 0.62 | 同上 | 同上 |
| `lantern_plaza_12_-6` | lantern_rig | (12.0, 0.60, −6.0) | −63.4 | 0.62 | 同上 | 同上 |

**avoid（已占用，不要再叠挂）**：skyring_pier 仅 6 座（00/02/04/06/08/10），全部被 R9 beam_pod 占用（y 94.0, yaw 180, scale 0.9）；pyramid 对角方位 45°+90k 被 R9 beam_pod + R10 sky_fan 占用；rimwall tower_a（rimwall_a x=−76 / rimwall_b x=+80, z=16）被 R9 laser_mast + R10 holo_ribbon 占用；stadium hub（320–323）、stadium towers、arch crown/towers、holotower crown 均已有 R9/R10 挂载；hub 广场家具：FRONTAGES atrium x 1..15 @ z 14.27..19.73、hab x −19.8..−14.3、arcade x 14.3..19.8 @ z −9.5..3.5，灯环 r 7，传送台 (−6.77, 9.98) rim 3.15，旗杆 (5.53, 4)，宇航员 (3, 6)，gate z −13.5。

## 7. 预览（13 张，`previews/`；Cycles CPU 20 spp，自动取景 88% 不裁切；`audits/preview_stats.json`）

- `kit_mortar_pod_{front,threeq,night}.png`（900×620）
- `kit_lantern_rig_{front,threeq,night}.png`（560×900）
- `kit_stage_sign_{front,threeq,night}.png`（920×760）
- `kit_lineup_{day,night}.png`（1280×400，三件整列）
- `kit_all_{front,threeq}.png`（1280×420，整阵）

| 预览 | mean | median | p99 | bright>220 | 高亮色相（amber/white/cyan/magenta） |
|---|---|---|---|---|---|
| mortar_pod front / threeq / night | 68.0 / 60.5 / 26.5 | 59.3 / 55.3 / 16.9 | 243.9 / 235.1 / 243.6 | 2.5% / 1.7% / 1.9% | .04/.57/.20/.01 · .05/.56/.22/.02 · .03/.51/.21/.07 |
| lantern_rig front / threeq / night | 66.1 / 62.1 / 24.1 | 60.2 / 58.3 / 17.2 | 229.1 / 228.9 / 237.9 | 2.4% / 2.2% / 2.3% | .10/.01/.07/0 · .10/.01/.10/0 · .05/.01/.10/.04 |
| stage_sign front / threeq / night | 72.5 / 65.0 / 29.1 | 60.3 / 59.3 / 17.9 | 229.3 / 229.0 / 237.9 | 2.8% / 2.1% / 2.3% | .11/.23/.22/.01 · .11/.26/.21/0 · .05/.22/.19/.12 |
| lineup day / night | 60.5 / 22.6 | 56.3 / 16.9 | 219.2 / 229.8 | 1.0% / 1.1% | .21/.27/.17/.01 · .10/.25/.16/.06 |
| all_front / all_threeq | 65.6 / 60.0 | 59.3 / 56.1 | 228.5 / 222.2 | 1.5% / 1.0% | .18/.25/.17/.01 · .20/.27/.17/.01 |

昼/夜机位与 R10 sky-crown 预览一致（夜：World (0.006,0.010,0.026)×0.38 + 冷月光 SUN 0.88 + exposure +0.7）。因霓虹发光强度大（4.0–5.0），灯体/灯条在 Filmic 下核心趋白、边缘保留琥珀/青/品红（与共享调色板一致；游戏内走 three.js + bloom 时由材质色主导）。

## 8. 确定性

- 固定常量，无 RNG / 无 set/dict 迭代进入几何；`PYTHONHASHSEED=0` 下两次独立重建 GLB 字节级一致：
  `ff86e1f5671ed531120e70633f167ef2f2d051028907115b56bb7b6a8d114ef1`（见 `audits/sha256_run{1,2}.txt`，各 65 B）。
- 构建 ~0.5 s；13 张预览约 2.5 min（4 CPU，20 spp）。

## 9. 集成注意点（m2 / m4 / m5 / m9 / m15 / 协调者）

1. **节点 TRS**：GLB 内 3 节点 `translation.x = 4.91 / 19.215 / 35.485` 仅用于摆开检查；取用节点时 `position.set(0,0,0)`（rotation 保持 0），本地几何已围绕各自底心建模。建议把 `mega_festival_kit` 加入 `assets.js` 的 `mega_*` no-recentre 名单（与 `mega_show_arrays` / `mega_sky_crown` 同处理）。
2. **SHEET_MATERIALS 无需改动**：逐 primitive 开壳只出现在已白名单材质（mega_dark/steel/hull/trim + neon_cyan/magenta/amber）；`neon_white` 全闭合。集成后 `tools/audit_double_sided.mjs --check` 不会新增缺失项（`audits/glb_report.json.checks.sheet_forecast_ok = true`）。
3. **m2 挂点**：`recommended_mounts` 的 host-local 行可直接写进 megacity 新挂点表（同 `crownSpec` 风格：`host/node/lx/ly/lz/lry/scale`）。最省事的一组是 **6× lantern_rig（rimwall tower_b）+ 4× mortar_pod（pyramid 外堆堞环, scale 0.72）**，与既有 41 个 showMount 最小水平距离 19.9 m；如只取一组，lantern_rig 那组完全无冲突（>137 m）。
4. **m4 烟花**：`anchors.json.firework_launch_points` 是 4 个 pyramid mortar_pod 的 48 个世界坐标炮口（含方向与发光带色）。m4 当前契约里 `anchors` 只接受 `y ≤ 140` 的发射台（爆点走自带 site 表 r 372–450），所以 48 点用作“视觉发射源”或由 m4 放开高度；若 m4 想真正从筒口起飞，可改挂低处或用本地 `muzzles[]`。炮口环半径 0.55、白壳 0.415。
4b. **与 m2 v6 的兼容**：`smy3piz6g/m2/out/megacity.js` v6 已有 `FESTIVAL_MOUNT_TABLE`（14 挂点：6× mortar_pod 在 rimwall tower_b 塔顶 y=179.2/178.9；6× lantern_rig 在 light_pylon 顶 y=52.0；5× stage_sign 在 megablock_a/c/f 屋顶 y=300/420/640，scale 1.0）。它只依赖节点名 `mortar_pod/lantern_rig/stage_sign` 与运行时 GLB bbox，不依赖本 GLB 的固定 tri 数；节点名、原点约定与 8 材质不变，故可直接使用。注意 m2 的 `kit_report.json` 是在 7 740-tri 旧构建（464 816 B）上采集的（当时 mortar_pod 顶 7.19、bbox 464816 B）；最终构建（477 120 B、7 956 tris）mortar_pod 顶 y=7.285，m2 运行时重新读 GLB 即自动更新，无需改表。
5. **m5/m9**：`lantern_rig.lanterns[].center`（12 个霓虹琥珀灯心）与 `stage_sign.marquee.bulbs`（34 颗四色跑马灯）可用于按节目（A 青 / B 品红 / C 白热）做闪烁/脉冲；`stage_sign.pylon_rings` 左青右品红、`crest.colors`、`emblem.ray_colors` 都已给出配色语义。
6. **性能参考**：单件 2 112–3 076 tris、24 primitives（每节点 8 个材质 primitive；8 个材质均为 megacity 静态批次里已有的材质签名，合并后 **不新增 draw**）。按 m2 v6 的 14 挂点全开（6× mortar_pod 2 768 + 6× lantern_rig 3 076 + 5× stage_sign 2 112）毛量 45 624 tris，经 m2 聚类 LOD 后实测套件增量约 19.8k hi / 18.6k std（`m2/audits/festival_tris.txt`，采于 7 740-tri 旧构建；本 7 956-tri 构建约 +2.8%）；m15 实测含套件 megacity hi 65 draws / 511,634 tris、std 56 / 419,046 tris（≤ 预算）。本套件不在 R10 现有 70 GLB 清单内，集成后由 m2/协调者计入 `PERF-BUDGET-R11`。
7. **hub 视点风险**：`stage_sign_hub_plaza_north` 行带 10.7×8.8 m 发光体，位于 hub 视点 23 m 处，会明显改变六视点 median/clip/T-B 统计；若用于计分画面建议缩小（scale ≤0.62）或只在 show 帧启用/移出主视点。行内已标注。

## 10. 遗留 / 说明

- **未做**：未在真机（Chrome/SwiftShader）中截图或接入 `src/`（本 WP 只交付 GLB + 锚点；集成与真机复拍由协调者/m13/m15 完成）；未改动 `src/ public/ docs/ tools/ index.html`，未运行 git/GitHub，未停/重启 `tools/serve.py 5173`，未启动任何 Chrome 进程。
- **挂点清距**：host-local 行对 R10 41 个 showMount 的水平距离由 `mounts_probe.mjs` 实测（pyramid 19.86 m；rimwall tower_b 137.8–159.8 m）；pyramid 外堆堞环的“坐得好看”属目视项，材质/网格层面无穿插（未在场景里实例化验证）。world 行对 hub 家具的净空按 R10 `props.js`/`districts.js` 常量计算，并由 `heightAt` 实测地面 0.60。
- **unused**：未使用 `mega_glass` / `neon_red`（调色板取 8/10 子集，满足 ≤8 材质）。
- `gap=337`（n_loose_gap）非零：为表面采样点到相邻实体表面距离 ≤gap_tol 的统计（含实体内部顶点/近贴面），非悬空；`float=0`、`inter=0`、`copl=0`、`bnd=0`、`nm=0`、`deg=0`、`inv=0`、重复面 0、enclosed 0。
- 预览取景改用 88% 画面（R10 预览脚本的 margin=0.86 语义会把包围盒角点推到 |co−0.5|=0.86 即裁切；本套件用 0.5±0.44 不裁切，见 `preview_kit.py:fit_cam`）。
- Blender 5.2.6 LTS（`--appimage-extract-and-run`，TMPDIR 仅用本目录 `tmp/`，`run_all.sh` 结尾已清理）。

---

**STATUS: READY** — `out/mega_festival_kit.glb`（sha256 `ff86e1f5671ed531120e70633f167ef2f2d051028907115b56bb7b6a8d114ef1`）通过全部三项门禁（art_budget PASS / three_load ok:true / visual_audit 全零）与 `out/selftest.mjs` 46 项检查；13 张 Cycles 预览、局部锚点与推荐挂点表（含 48 个烟花发射点）已就绪。
