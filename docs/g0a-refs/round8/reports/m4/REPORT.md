# m4 — `mega_stadium.glb` 巨蛋体育场（R8 WP m4 / RED STARBASE 第八轮「天穹围城」）

**STATUS: READY** — 单节点 `stadium_assembly` 全部门禁通过：预算 PASS（23,336 tris / 25,618 glTF verts / 968 KB / 9 材质 / 1024px / 4.2 MB）、three_load `ok:true`（nodeCount=1）、visual_audit `bnd=0 nm=0 inconsistent=0 deg=0 inverted=0 float=0 enclosed=0 inter=0 copl=0 dup=0`、两次构建 sha256 一致。

## 1. 产物路径（`$OUT = .ultramath/smy2ic203/m4`）

| 文件 | 说明 |
|---|---|
| `out/mega_stadium.glb` | **交付物**：991,220 B（968 KB），1 节点 `stadium_assembly`，Y-up，原点=布局中心，地面 y=0，埋深 y=−45 |
| `out/stadium_manifest.json` | 清单：footprint / height / dome / podium / towers / **anchors_gltf**（航标·天桥·入口在 glTF 坐标下的锚点）/ sections / totals |
| `out/tex/mega_windows_1024.png` | `mega_windows` 自生成平铺窗格发光贴图 1024² sRGB，22,136 B（8 窗格 × 10 层 / 贴图 = 32 m × 40 m，种子 20840601） |
| `scripts/gen_tex.py` | PIL+numpy 生成窗格贴图（确定性） |
| `scripts/stadium_lib.py` | 确定性网格累加器 MB + lathe / box / prism / octa / ring_solid / **sweep_section**（闭合扫掠管，自动体积翻面）+ 正体积校验 + 审计同款共面预检 + BVH 孤立壳预检 |
| `scripts/build_mega_stadium.py` | Blender 5.2 构建脚本（本体全部几何 + manifest + 导出） |
| `scripts/preview_stadium.py` | 夜景自定机位 Cycles 预览（hero / hero2 / player / close） |
| `scripts/ascii_view.py` | 无图环境 PNG→ASCII/亮度/色相统计自查 |
| `scripts/run_checks.sh` | 一键复现：贴图→构建→预算→three_load→visual_audit→sha256 |
| `audits/audit_mega_stadium.json` | visual_audit 全量结果 |
| `audits/audit_summary.txt`、`audits/sha256_final.txt`、`audits/sha256_run1/2.txt` | 审计摘要与确定性记录 |
| `previews/mega_stadium_{threeq,front}.png` | 官方 `preview_cycles.py` 两视角（700×860，24spp） |
| `previews/mega_stadium_{hero,hero2,player,close}.png` | 自定夜景 4 视角（hero/hero2 800×520 14spp；player/close 700×420/460 12–14spp） |

## 2. 预算门（`art_budget_check.py --repo . out/mega_stadium.glb`）

| 指标 | 实测 | 上限 | 结论 |
|---|---:|---:|---|
| tris | **23,336** | 25,000 | PASS |
| verts（glTF POSITION 合计，three_load） | **25,618** | 30,000 | PASS |
| verts（Blender 创作网格） | 17,930 | — | — |
| GLB 大小 | **968 KB** | 3,072 KB | PASS |
| 材质数 | **9** | 12（约定尽量≤10） | PASS |
| 贴图数 / 分辨率 | 1 / **1024 px** | ≤1024 px | PASS |
| 贴图原始像素×4 | **4.19 MB** | 6 MB | PASS |
| 节点 / primitive | 1 节点 / 9 primitives | 单节点 `stadium_assembly` | PASS |

`art_budget_check.py` 输出：`mega_stadium  prop_kit  23336  25000  968  4.2  1024  9  PASS`（exit 0）。
`three_load_check.mjs`：`ok:true, meshes:9, tris:23336, verts:25618, nodeCount:1, bbox min [-197.5,-45,-197.5] max [197.5,401.2,197.5]`。

### 分节 tris / build verts（`stadium_manifest.json: sections`）

| 节 | tris | build verts | 内容 |
|---|---:|---:|---|
| podium | 6,832 | 5,030 | Ø360 三级退台裙房（64 段 lathe，窗带/琥珀腰线/青色腰线/檐口/顶台）+ 32 竖向壁肋 + 36 柱环廊（平台环+琥珀栏环）+ 12 泛光灯桅（琥珀航标） |
| dome_shell | 2,496 | 1,455 | Ø320 肋拱穹顶幕墙壳（96 段 × 12 带，mega_windows，暗色竖肋列） |
| ribs | 4,608 | 2,976 | **48 条**六边形截面扫掠肋（6 段+底茎，平滑着色；肋顶面 = neon_cyan 青肋线，肋侧 mega_steel） |
| halo_ring | 1,024 | 520 | 穹顶中段环形挑台（64 段，mega_trim）+ 琥珀发光箍环 |
| lantern | 2,504 | 1,805 | 顶 lantern 鼓（48 段窗带/青环/琥珀环）+ 双冠环 + 16 冠柱 + 8 红航标 + 发光芯筒 + n=12 桅杆/横臂/红航标 |
| towers+bridges | 5,152 | 4,704 | 4 座八边退台巨塔（260/305/345/380 m，青/品红竖槽、斜扶壁、冠环、双天线+红航标）+ 4 座封闭天桥（窗带/桥面/顶盖/发光脊/2 斜撑） |
| entrances | 720 | 1,440 | 4 座正方位入口（门体/琥珀发光门芯/深色门棂/雨棚+青沿/双塔柱+青竖灯带+琥珀顶灯/三级台阶） |
| **合计** | **23,336** | **17,930** | 367 闭合壳，全部正体积 |

### 材质（9 种，全部沿用 R7 共享调色板；`doubleSided=false`；`extensionsUsed=[KHR_materials_emissive_strength]`）

| 名称 | baseColorFactor | metal/rough | emissive / 强度 | 用途 |
|---|---|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 | .35/.55 | – | 基座/台阶/门棂/暗肋/盖板 |
| `mega_steel` | 0.075,0.085,0.11 | .85/.32 | – | 肋体、斜撑、桅杆、塔柱、冠柱、壁肋 |
| `mega_hull` | 0.16,0.17,0.20 | .25/.68 | – | 塔身过渡带、檐口、门体、桥面 |
| `mega_trim` | 0.30,0.32,0.36 | .70/.40 | – | 檐口/环廊平台/冠环/雨棚/桥顶 |
| `mega_glass` | — | — | — | **未使用**（留额度） |
| `mega_windows` | 0.006,0.007,0.012 | .15/.38 | emissiveMap `mega_windows_1024`，强度 2.6 | 穹顶幕墙、裙房窗带、塔身窗带、天桥窗带、顶 lantern 鼓、芯筒 |
| `neon_cyan` | 0.012,0.012,0.014 | 0/.45 | 0.05,0.92,1.0 / 5.0 | 48 肋顶青线、天桥发光脊（青塔）、塔青竖槽/腰环、入口柱灯带、穹顶/裙房青腰线、冠环顶面 |
| `neon_magenta` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.08,0.62 / 5.0 | 塔品红竖槽/腰环、天桥发光脊（品红塔） |
| `neon_amber` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.42,0.05 / 4.5 | 裙房两道琥珀腰线、环廊栏环、顶檐口环、穹顶光环箍、入口门芯/柱顶灯、泛光灯航标 |
| `neon_red` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.05,0.03 / 6.0 | 塔顶/桅顶/横臂/冠环/穹顶桅红航标 |

## 3. 结构与造型（glTF Y-up；原点=体育场中心；base y=0；埋深 −45）

- **Ø360 环形基座**（r=188 埋深裙至 −45；地面处 r=180）：三级退台 —— T1（z 5.8–20.6）、T2（27.8–40.3）、T3（46.6–58.0），每级 mega_windows 窗带 + 琥珀腰线（T1/T2）+ 青腰线（T3）+ 挑檐；T2 外圈 **36 柱环廊**（平台环 r 166–177.6 @ z 42.2–44.9 + 琥珀发光栏环 z 44.2–46.4，跳过 4 座塔对角线 12 柱）；32 条 T1 竖向壁肋；顶檐口（r 166.6）+ 琥珀环 + 顶台 z=62。
- **Ø320 肋拱穹顶**：53° 半径 R0=160 @ z=60，超椭圆轮廓 r=160·cos^0.92θ、z=60+195·sin^0.94θ（θmax=77°，oculus r=40.7 @ z=250.3）；96 段 × 12 带 mega_windows 幕墙；**48 条扫掠肋**（6 段+0.8 m 底茎，六边形 3.0×3.2 m 截面，肋顶 1.6 m 宽 neon_cyan 青肋线，嵌入壳内 1.25 m / 外凸 1.95 m）；中段 **琥珀光环**（z 198.45–203.45，r 110–121.8，外贴 neon_amber 箍环 z 202.65–204.25 r 111–122.8）。
- **顶 lantern 环**：鼓身 48 段（z 241–265，r 48–50.6：hull / trim / 青环 / 窗带 / trim）+ 下冠环（r 37–46 @ 264.3–267.9）+ 琥珀箍（45.2–47.4）+ 16 冠柱 + 上冠环（r 37.5–45.8 @ 277.2–280.4，顶面隔段青灯）+ 8 颗红航标 + 芯筒（窗带+琥珀/青环）至 z 298 + n=12 桅杆至 319（两道横臂+4 红航标）+ 桅顶红航标 → **顶 323.3 m**。
- **4 座支撑巨塔**（r=172，八边形 n=8，顶点半径 21 m = 38.8 m 对边宽；基座 44.4 m 对边宽，埋深 −44）：
  - 结构顶 H：**380 / 305 / 345 / 260 m**（Blender 方位 45°/135°/225°/315°；对应 **glTF 方位 315°/225°/135°/45°**），桅顶/航标顶 **401.2 / 326.2 / 366.2 / 281.2 m** → **总高 401.2 m（~400 m）**。
  - 每塔：三级退台塔身（窗带 + 2 道发光腰环 + 钢腰廊 + 檐口/平台）、观景舱（窗带+发光环）、冠环（隔段发光）、4 条斜扶壁（下段，n=4 方柱）、**每级 3 条青/品红竖槽**（外立面 + 两切面，共 12 条/塔，嵌入 0.8 m / 外凸 0.6 m）、2 根 n=12 天线桅 + 横臂 + 4 颗红航标。
  - **4 座封闭天桥**连穹顶：桥中线位于各自穹顶 θ=52°/40°/46°/40°（y=215.9 / 188.7 / 203.1 / 188.7），内端嵌塔 3 m、外端嵌穹顶 4 m；桥体 = mega_windows 窗带芯（6.4 宽×3.2 高）+ 桥面（8.6 宽）+ 顶盖（9.4 宽）+ 顶面发光脊（2.8 宽）+ 2 根斜撑（n=4 方管）。
- **4 座入口**（glTF 方位 0°/90°/180°/270°，r 175–197.5）：门体 32×26 m、琥珀发光门芯 22×18 m、2 条深色门棂、雨棚 38 m 宽 + 青色发光沿、两侧塔柱（31 m 高，青竖灯带 + 琥珀顶灯）、三级台阶（前伸至 r=197.5）。
- **12 座泛光灯桅**（顶檐口 r=164.4，z 60→74.2，n=6 杆 + 琥珀航标 @75，避开 4 座塔对角线）。

### 几何规则落实
- **全封闭实体**：367 个闭合壳（lathe/box/prism/octa/ring_solid/sweep_section），每个壳 `signed_volumes` 正体积（min=2.166）；无 sheet、无单面。
- **法线朝外**：解析绕序生成；`sweep_section` 自动体积翻面；审计 `inverted_closed_shells=0`。
- **无共面重叠**：平行面错开 ≥0.5 m / 嵌入或外凸 ≥0.55–0.8 m（构建期用审计同款容差 `size=446.2 → tol=0.357` 预检 → **0**；官方审计 `n_coplanar_pairs=0, coplanar_area_total=0`）。
- **无悬空件**：构建期 BVH 逐壳求交 `isolated=0/367`；审计 `floating=0, enclosed=0`。
- **主轮廓圆件段数**：穹顶壳 96 段、裙房 64 段、环廊/光环 64 段、lantern 鼓 48 段、冠环 32 段、天线桅 n=12、泛光灯杆 n=6；平滑着色（lathe / 桅 / 肋），盖板平面着色。
- **UV**：全部面有 UV；lathe 按弧长米制（utile 24–32 / vtile 32–40）；盒体按面投影；天桥窗带 utile=16 / vtile=16。
- **贴图**：单一 `mega_windows_1024` 1024²，sRGB，tile 32×40 m（窗格 4 m × 4 m），PNG 22 KB；无外部依赖。

## 4. 审计结果（`audits/audit_mega_stadium.json`，visual_audit.py）

```
AUDIT_DONE mega_stadium  obj=1 tris=23336 bnd=0 nm=0 deg=0 right=7160 sharp=10684 axis=0.45 comps=367 float=0 gap=321 inter=0 copl=0 z=[-45.000,401.200]
```

| 项 | 值 | 门 |
|---|---:|---|
| objects / tris / welded verts | 1 / 23,336 / 12,380 | – |
| boundary_edges / nonmanifold_edges / inconsistent_edges | **0 / 0 / 0** | ✓ |
| degenerate_faces | **0** | =0 ✓ |
| **inverted_closed_shells** | **0** | =0 ✓ |
| **floating_components / enclosed_components** | **0 / 0** | ✓ |
| **object_intersections**（单对象） | **0** | ✓ |
| **coplanar_overlaps**（pairs / area） | **0 / 0.0000** | ✓ |
| duplicate_face_groups | **0** | ✓ |
| loose_verts / loose_edges | 0 / 0 | ✓ |
| ground z | −45.000 … 401.200（below_zero_depth 45.0） | ✓ |
| materials | 9 个，全部 `doubleSided=false` | ✓ |
| images | `mega_windows_1024` 1024×1024 | ✓ |
| loose_gap_components | 321 | 非闸门（见下） |

**关于 `loose_gap=321`（非缺陷，审计顶点距容差伪影）**：审计对每个连通壳取顶点（抽样）到最近其他壳面的距离；只要 `0 < best ≤ gap_tol(=size×0.002=0.892 m)` 且未超过 gap_tol 就不做穿透判定，因此所有「嵌入深度 0.2–0.9 m」的附件（肋/灯槽/栏环/冠柱/航标等）都会被计入 loose_gap。它们全部与宿主实壳相交（构建期 BVH `isolated=0`，审计 `floating=0`），不是悬空件。官方审计的 `n_floating=0` 已证明。

## 5. 确定性

- `PYTHONHASHSEED=0`；无随机数（全部常量），无 set/dict 顺序驱动几何；浮点为确定性 double → f32。
- 连续两次运行 `scripts/build_mega_stadium.py`（中间间隔其他改动，仅 manifest 字段变化）：
  - `out/mega_stadium.glb` sha256 = `1d9ce95ac5a2d40062eb69e4dd38b048d46276ca00b972ccd87a420643fe5e58`（两次一致）
  - `out/tex/mega_windows_1024.png` sha256 = `3e0553844167882cd682854b5b727c2c394cfd3496ce99b7424148c5eccda81c`
  - `out/stadium_manifest.json` sha256 = `2680fa942add77845a3827af3ccde0ab9a6976043f6fd4def2766ee6418672a3`
- 复现：`bash .ultramath/smy2ic203/m4/scripts/run_checks.sh`（贴图→构建→预算→three_load→visual_audit→sha256）。

## 6. 预览（`previews/`，Cycles CPU；预览灯光/地面均不进 GLB，无后处理合成）

| 文件 | 机位 / 说明 | 分辨率·spp |
|---|---|---|
| `mega_stadium_threeq.png` | 官方 `preview_cycles.py` threeq（−0.75,−0.9,0.30 方向，60mm，自动 1.9× 包围盒框景） | 700×860 · 24 |
| `mega_stadium_front.png` | 官方 `preview_cycles.py` front（−Y 正视，60mm） | 700×860 · 24 |
| `mega_stadium_hero.png` | 自定夜景 3/4 俯瞰：cam (470,−610,285) → (0,0,175)，lens 30；双塔夹穹顶全景 | 800×520 · 14 |
| `mega_stadium_hero2.png` | 自定夜景反侧 3/4：cam (−430,−450,200) → (0,0,195)，lens 30 | 800×520 · 14 |
| `mega_stadium_player.png` | 玩家眼高（z=3 m）正对 270° 入口：cam (0,−315,3) → (0,0,130)，lens 22；门芯/环廊/48 肋/双塔 | 700×420 · 12 |
| `mega_stadium_close.png` | 塔+天桥+穹顶近景：cam (−150,−215,105) → (−35,−35,165)，lens 30 | 700×460 · 14 |

- 自定夜景世界：深靛蓝 (0.010,0.016,0.040)×0.55 + 冷月光 key + 品红 rim + 青 fill + 深色地面圆盘（仅预览）；官方两图由 `preview_cycles.py` 自带 3 Sun/暖世界渲染。模型自发光材质（窗/霓虹）在 Cycles 中真实照亮周围。
- 渲染耗时（共享 4 核、当时 load≈60–70）：官方 threeq≈3 min 50 s、front≈3 min 05 s；自定 4 视角合计≈3 min（hero ~45 s/张、player/close ~30 s/张）。
- 无图环境自查：`ascii_view.py` 亮度/色相统计 + 12 项关键点投影核对（灯桅顶/穹顶/裙房/4 塔顶均在框内、地平线连续）；`hero/player/threeq/front` 轮廓完整、无破面/掉块/悬空，青/品红/琥珀自发光点清晰，穹顶 48 肋呈放射亮线。

## 7. 集成注意点（给协调者 / m12 / m13 / m15 / m16）

- **m12 摆放**：`mega_stadium.glb` 为**整体单节点**资产：`stadium_assembly` 原点=布局中心，直接放 `(x, 0, z)`、`scale 1`、`ry` 任意（平面 4 重对称：入口在 glTF 方位 0/90/180/270°，巨塔在 45/135/225/315°）。**实际占位半径 = 197.5 m**（台基裙 r=188、塔基座外沿 r=194.2、入口台阶 r=197.5），比 m12 约定的 R≈185 大 12.5 m —— 碰撞/候选方位判定请用 **R=200**。`castShadow=false; receiveShadow=false; matrixAutoUpdate=false; rsbNoMerge=true`。
- **draw / 性能**：GLB 9 个 primitive（9 材质）→ **9 draw calls/实例、23,336 tris**；未用 `mega_glass/mega_white`；单节点无 LOD。std 档若吃紧：可将 `podium` 的 32 壁肋/36 环廊柱/12 灯桅或 `towers` 的斜扶壁在导出前裁掉（本脚本 `build_*` 函数可直接注释）；或远处整件隐藏（它在 r=620，雾 ρ≈0.00095 下 620 m 透过率≈55%，夜景仍可读）。
- **m13 航标/探照灯锚点**（glTF Y-up，坐标见 `stadium_manifest.json: anchors_gltf`；`xz = [x,z]`；glTF 方位 = atan2(z,x)）：
  - 顶 lantern 桅尖：`(0, 323.3, 0)`；穹顶中段光环：`(0, 198.45, 0)`，r=121.8（可作环向灯珠/光柱锚）。
  - 巨塔（由高到低）：
    - glTF az **315°**：`xz [121.62, −121.62]`，结构顶 380，桅顶 **401.2**，天桥 y=215.87（r 98.4–158.0）
    - glTF az **135°**：`xz [−121.62, 121.62]`，结构顶 345，桅顶 **366.2**，天桥 y=203.07（r 110.4–158.0）
    - glTF az **225°**：`xz [−121.62, −121.62]`，结构顶 305，桅顶 **326.2**，天桥 y=188.71（r 121.2–158.0）
    - glTF az **45°**：`xz [121.62, 121.62]`，结构顶 260，桅顶 **281.2**，天桥 y=188.71（r 121.2–160.2）
  - 入口（灯塔/人群光）：glTF 方位 0/90/180/270°，`xz` 在 r=190，顶 y≈30.5（塔柱顶灯）。
  - 建议：每塔顶 1 颗红航标（桅顶 y=401.2/366.2/326.2/281.2）+ 每塔 1 道探照光柱自结构顶（380/345/305/260）射向天穹；lantern 尖端 1 道光柱（323.3）；入口 4 处低位暖光。
- **m15 评分/占位**：footprint 圆 (x,z,R) 以 m12 落点为圆心 **R=200**；最大仰角（眼高 3 m、r=620 看向体育场中心）：atan((401.2−3)/620) ≈ **32.8°**；轮廓角宽 2·atan(197.5/620) ≈ **35.4°**（放 az 候选时以 m12 最终方位为准）；层次带：裙房 0–62 m、穹顶 62–250 m、lantern 250–323 m、巨塔 260–401 m（≥3 个高度层带）。
- **m16 合景**：按 m12 `round8_plan.json` 的 (x,0,z,ry) 摆放即可；GLB→Blender 导入后自动 (x,−z,y)；包围盒 ±197.5 × z −45…401.2；地面薄片建议 ±700 m 覆盖。
- **材质/贴图**：9 材质全部为 R7 共享调色板成员、单面不透明；贴图 `mega_windows_1024`（1024²，22 KB PNG 内嵌）；若协调者做材质去重/合并，可按 `mega_dark/mega_steel/mega_hull/mega_trim` 非发光结构件合并（省 3–4 draw），不动共享材质名与色值。

## 8. 偏差与遗留

- **占位半径 197.5 m**（非 185）：因「Ø360 基座 + 外围 4 塔 + 入口台阶」的规格决定；已写入 manifest `footprint.overall_r=197.5`，请 m12/m15 用 R=200。
- **塔基座底 y=−44.0**（非 −45）：避免与裙房底面 y=−45 的整幅底盖共面重叠（审计 copl 项）；整体 min y 仍为 −45.0（裙房埋深），满足「埋深 −45 m」。
- **材质 9 种**（`mega_glass` 未用、`neon_white/mega_ads/mega_rust` 未用），在「尽量≤10」内；若后续想加玻璃质感可把天桥窗带或观景舱改 `mega_glass`（需重跑预算/审计）。
- **loose_gap=321**：审计顶点距容差伪影（见 §4），非悬空；floating=0 已证明。
- **right_edges=7,160 / narrow_faces**：大量方盒灯槽/天桥/台阶的 90° 直棱与细长条带导致，非闸门项；圆弧主轮廓均平滑（穹顶 96 段、裙房 64 段、lantern 48 段）。
- 未做节点级 LOD、未做动画（静态布局件；动态光轨/航标由 m13 提供）；预览为 Cycles 夜景示意，非游戏最终调色。

STATUS: READY
