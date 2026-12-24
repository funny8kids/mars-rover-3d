# A3 招牌 atlas v1 + sign_panel — 交付报告（m6 / smy1jjz8j）

**结论：A3 已实建并全部通过自测。** 单页 2048² 图集（6 个城区招牌 + 风暴 3 级警示，中英同页分条）+ 4 个 Blender 无头导出的 GLB（`sign_panel` / `sign_panel_en` / `storm_panel` / `signs_kit`）+ 13 张 Cycles 700×860 预览（含夜景发光）+ before/after 预算审计 JSON + 可复跑脚本与 207 项自动检查（rc=0）。核心指标：1 材质（`sign_panel`）、1 draw（`signs_kit` 9 块招牌合批为 1 mesh/1 primitive）、单页 2048²（PNG 3.56 MB；BC7 等效 4.19 MB）、中英切换只差 16 字节 UV（V 偏移，0 重载）、夜 clip 0.000%（闸 ≤0.5%）、`sign_panel` 2,520 tris / 3,649.6 KB、`signs_kit` 24,380 tris / 5,157.5 KB。未改仓库任何文件（`git status` 只有本目录在 `.ultramath/` 下，不可见改动）。

---

## 0.5 第 2 轮修复：豆腐块清零（glyph audit）

**问题根因（上一版被退回的原因）**：`DroidSansFallbackFull.ttf` 是 CJK 回退字面，cmap 里只有汉字 + 空格，**没有 Latin 字母、数字、`/`、`-`、`·`**；而 `Lato-*` 没有汉字。上一版对「中文+数字/间隔号」的字符串（副标题 `货运 · 仓储 · 装卸`、风暴 L1 `预计 40 分钟内抵达`、底行 `预警等级 1 · 注意 · …`）只传了单一中文字体，对中文小字（`赤星基地 · 导视`、`气象台 · 沙尘预警`、`预警等级 1 · …`）只传了 Lato → 缺字处渲染成 .notdef 豆腐块。

**修复**：`build_sign_atlas.py` 新增 `font_for()` + `draw_rich()`：对**每一个实际绘制的字符**用 fontTools 读到的真实 cmap 逐字选字体（primary → secondary → DejaVuSans）；三者都没有就直接 `MISSING_GLYPH` 退出（拒绝静默豆腐块）。中文串以 `DroidSansFallbackFull` 为主、`Lato-Semibold/Bold` 兜数字/`·`/Latin；英文与等宽串用 Lato/DejaVuMono，DejaVu 兜底；代码块 `↗`/`◎` 仍为矢量笔画（与 `districts.js:32-41` 同几何），并在审计里核对 DejaVuSans cmap 有对应字形作后备。`glyph_audit()` 在每次构建时强制：
1. 59 条绘制字符串逐字解析 → 130 个唯一字符，`missing = []`；
2. 每个字形渲染 64 px 位图，与该字体自己的缺失字（U+10FFFD）位图比较 → `notdef_collisions = []`（0 个豆腐块/撞 .notdef）；
3. 负向探针：把未分配码位 U+10FFFD 交给 `font_for()` 必须抛 `MISSING_GLYPH` → `negative_probe_raises = true`；
4. 审计落盘 `atlas/glyph_audit.json`，`zero_notdef = true`，构建日志打印 `GLYPH_AUDIT strings=59 unique_chars=130 missing=0 notdef_collisions=0 negative_probe_raises=True zero_notdef=True`。
`test_a3.py` 增加 34 项断言（共 207 项）：`zero_notdef`、`missing==[]`、`notdef_collisions==[]`、负向探针、`·`/`0`/`4`/空格/`↗`/`◎` 均被覆盖、`预计 40 分钟内抵达` 的 `4/0` 走 Lato 回退、`货运 · 仓储 · 装卸` 的 `·` 走 Lato、`赤星基地 · 导视`/`气象台 · 沙尘预警` 的汉字走 CJK 而 `·` 走 Lato、裁图存在。

**放大裁图证明**（`make_crops.py` 由新图集直接裁切 LANCZOS ×4，可点开原图；下方为 markdown 嵌入）：

- 城区招牌右上小字 `赤星基地 · 导视`（cargo zh 条 x 640–1012, y 2–36）：
  ![cargo top-right x4](audit/crops/cargo_topright_x4.png)
- 城区招牌副标题 `货运 · 仓储 · 装卸`（cargo zh 条 x 132–544, y 98–134）：
  ![cargo subtitle x4](audit/crops/cargo_subtitle_x4.png)
- 风暴 L1 中文行 `预计 40 分钟内抵达`（L1 zh 格 x 140–496, y 840+132 … 840+178）：
  ![storm L1 line x4](audit/crops/storm_l1_line_x4.png)
- 风暴 L1 顶部 `气象台 · 沙尘预警`：
  ![storm L1 top x4](audit/crops/storm_l1_top_x4.png)
- 风暴 L3 底行 `预警等级 3 · 危险 · 红星基地气象台`：
  ![storm L3 bottom x4](audit/crops/storm_l3_bottom_x4.png)
- 整条 cargo zh（×2，可核对代码块 A、主标、副标题、箭头、右上小字全在）：
  ![cargo zh full x2](audit/crops/cargo_full_zh_x2.png)
- 风暴 L1 整格 zh（×2）：
  ![storm L1 full x2](audit/crops/storm_l1_full_zh_x2.png)

修复后图集重新出图（3,557,571 B，sha256 `74cf67ce…`），4 个 GLB 与 13 张 Cycles 预览全部按新图集重建重渲（体积/几何/UV/预算结论不变，数字已同步更新到本报告与 `audit/*.json`）。

---

## 1. 交付物清单（全部在本目录 `.ultramath/smy1jjz8j/m6/`）

| 类别 | 路径 | 说明 / 大小 |
|---|---|---|
| 图集 PNG | `atlas/signs_atlas_2048.png` | 2048×2048 RGB PNG，3,557,571 B（3.56 MB），sha256 `74cf67ce…`；100% 面积被 9 条内容 + 6 块硬件样片铺满 |
| 发光掩码 | `atlas/signs_emissive_mask.png` | 亮度掩码（硬件区清零），供 KTX2/通道打包规划用 |
| 字形审计 | `atlas/glyph_audit.json` | 59 条绘制字符串 / 130 个唯一字符的 fontTools cmap 覆盖 + 逐字形 bitmap≠.notdef 证明；`missing=0, notdef_collisions=0, zero_notdef=true` |
| 裁图证明 | `audit/crops/*.png` + `crops.json`（由 `make_crops.py` 生成） | 7 张放大裁图：`cargo_topright_x4`、`cargo_subtitle_x4`、`storm_l1_line_x4`、`storm_l1_top_x4`、`storm_l3_bottom_x4`、`cargo_full_zh_x2`、`storm_l1_full_zh_x2` |
| 图集清单 | `atlas/signs_atlas_manifest.json` | 9 entries + 6 hardware：`rect_px` / Blender `uv` / glTF `gltf_uv` / 物理尺寸 / 中英文案 / 色板 / sha |
| 预制体 GLB | `out/sign_panel.glb` | 2,520 tris / 5,092 verts，3,737,168 B（3,649.6 KB），1 mesh·1 prim·1 mat，面 7.831×1.069 m（= `districts.js:117` 运行时门楣槽位），默认中文「自动物流港」 |
| 中英对照 GLB | `out/sign_panel_en.glb` | 与 `sign_panel` 几何/材质/索引逐字节相同，仅 4 个面 UV 的 V 值移动 140/2048 → 英文条；3,737,176 B |
| 风暴警示牌 GLB | `out/storm_panel.glb` | 2,520 tris / 5,096 verts，3,737,300 B（3,649.7 KB）；面 1.2×0.6 m，L3 红色警报（中文条），与 9 条条目共用同一材质/图集 |
| 合批场景 GLB | `out/signs_kit.glb` | 24,380 tris / 49,248 verts，5,281,328 B（5,157.5 KB）；6 块城区门楣（叠 6 层）+ 3 块风暴牌（L1/L2/L3 立柱）+ 龙门架，459 个建模零件 **join 成 1 mesh / 1 材质 / 1 primitive** → 同屏 1 draw |
| 预览 PNG | `previews/*.png`（13 张） | 全部 Cycles CPU 700×860 / 24 samples（见 §4） |
| 预算审计 | `audit/before.json`, `audit/after.json`, `audit/audit_summary.txt` | before = 从 `src/world/districts.js` 现算的旧方案；after = 4 个 GLB 的逐项统计 + 门禁 |
| 预览检查 | `audit/preview_checks.json` | 每张 PNG 的尺寸/亮度/clip/朝向相关性 + 门禁 |
| 回归对照 | `audit/repo_budget_before.txt`, `audit/repo_glb_art_audit_before.txt`, `audit/repo_glb_art_audit_before.json` | 仓库基线：51 个 root GLB 30 PASS / 21 FAIL；已加载 41 个中 18 FAIL（与 m14 REPORT 一致） |
| 可复现性 | `audit/repro_pair_sign_panel.txt`, `audit/test_a3_output.txt`, `audit/verify_all.txt`, `audit/SHA256SUMS.txt` | `glb_repro_pair.py` → `REPRO_PAIR_IDENTICAL` rc=0；207/207 检查 PASS；全部验证命令与 rc 汇总在 `verify_all.txt` |
| 门禁预算 | `budgets_a3.json` | A3 P0 资产类（`sign_prefab` / `sign_kit`）：maxResPx 2048、maxMats 1、maxImgMB 17（raw RGBA 16.78）、prefab ≤4096 KB、kit ≤6144 KB |
| 脚本 | `build_sign_atlas.py`, `build_sign_panel.py`, `render_signs.py`, `audit_a3.py`, `check_previews.py`, `test_a3.py` | 见 §3 命令；`budgets_a3.json` 供 stock `art_budget_check.py --budgets` 直接读取 |
| 日志 | `logs/*.log` | 构建与渲染 Blender 日志（含 `EXPORTED` / `SIGN_BUILT` / `RENDERED`） |

---

## 2. 关键数字表

| 指标 | before（现状：`districts.js` 运行时 canvas） | after：`sign_panel.glb` | after：`signs_kit.glb`（9 招牌） |
|---|---:|---:|---:|
| 贴图 | 12 张 canvas（6×1024×160 + 6×256×160，每楼 1 主 + 1 侧图，2 侧片共享侧材质） | **1 页 2048²** | 同一页 |
| 材质 | 12 × `MeshBasicMaterial`（不受光、无发光、无图集） | **1 × `sign_panel`**（PBR + emissiveMap） | **1 × `sign_panel`** |
| mesh / draw | 18（每楼 1 正 + 2 侧片 × 6 楼） | **1** | **1**（459 零件 join） |
| tris / verts | 12（12 个 `PlaneGeometry` 小三角） | 2,520 / 5,092 | 24,380 / 49,248 |
| GLB 体积 | 0（运行时生成） | 3,737,168 B = 3,649.6 KB（≤4096 KB 闸） | 5,281,328 B = 5,157.5 KB（≤6144 KB 闸） |
| 贴图足迹 | 4.915 MB raw RGBA（1,228,800 px） | 16.78 MB raw RGBA；BC7 等效 **4.19 MB**；GLB 内嵌 PNG **3.56 MB** | 同左（同一页，不重复计数） |
| 最大贴图边 | 1024 | **2048** | 2048 |
| 自发光 | 无 | **有**（emissiveTexture = 同一图集，emissiveFactor [1,1,1]；运行时 `emissiveIntensity` 0.45 日 / 1.92 夜上限） | 有 |
| 中英切换 | 需改 JS 重建 canvas + 新材质（同屏不可能切换） | **只改 UV：与 en 版仅差 16 字节（4 个 V 浮点），POSITION/NORMAL/索引逐字节相同** | manifest 提供 9×2 条 UV 矩形 |
| 夜间 clip（emission 1.92） | — | **0.000%**（闸 ≤0.5%） | **0.000%** |
| 双面 | — | `doubleSided:false`（全封闭实体，不需进 `SHEET_MATERIALS` 白名单） | `doubleSided:false` |

尺寸/原点/朝向（米制、Blender z-up、+Y 面朝 → 导出 glTF −Z，与 `hazard_sign` / `telemetry_board` 同惯例）：

| 资产 | Blender 包围盒 (m) | glTF 包围盒 (m, Y-up) | 原点约定 |
|---|---|---|---|
| `sign_panel` / `_en` | x [−4.0265, 4.0265]，y [0, 0.5704]，z [−0.945, 0.7176] | x ±4.0265，y [−0.945, 0.7176]，z [−0.5704, 0] | **墙面安装平面中心**（y=0 贴墙，z=0 为面板竖向中心）；面板外形 7.997×1.235 m，面 7.831×1.069 m，深 0.57 m（含兜檐/接线盒/线管） |
| `storm_panel` | x ±0.6623，y [0, 0.3204]，z [−0.5304, 0.4028] | x ±0.6623，y [−0.5304, 0.4028]，z [−0.3201, 0] | 同上（墙面平面中心）；面 1.2×0.6 m |
| `signs_kit` | x ±4.4185，y [−0.28, 1.6601]，z [0, 10.60] | x ±4.4185，y [0, 10.60]，z [−1.6601, 0.28] | **地面 z=0**；龙门架 2 立柱 + 6 层门楣（行中心 z=2.6975…9.6725，步距 1.395）+ 前方 3 块风暴牌（x=−1.7/0/+1.7 m，z=1.28） |

图集布局（全部 2048×2048 = 4,194,304 px 铺满、无重叠、无空隙，`test_a3.py` 断言）：

| 区域 | 像素矩形 | 物理尺寸 / 说明 |
|---|---|---|
| 6 × 城区招牌 | y 0–840，2 列 × 3 行，每条 1024×280 = zh 1024×140 + en 1024×140 | 与运行时门楣面 **7.831×1.069 m（7.3255:1）** 对齐（1024×140 = 7.314:1，误差 0.15%）；130.8 px/m；文案/代码/颜色全部取自 `districts.js:7-14 FRONTAGES`（A/B/C/D 与手绘 ↗/◎ 两个符号） |
| 3 × 风暴警示 | y 840–1352，x 0–1536，每格 512×512 = zh 512×256 + en 512×256 | 1.2×0.6 m（2:1）；426.7 px/m；L1 `沙尘注意/DUST ADVISORY`（#ffbe5c，m10 AMBER）、L2 `沙暴警戒/STORM WARNING`（#ff8a3c）、L3 `红色警报/RED ALERT`（#ff7a62，m10 RED；文案取 m8 PA-102 canon `07-narrative.md:910`） |
| 6 × 硬件样片 | `metal_dark` 1024×348、`paint_warm` 1024×348、`steel_trim` 1024×348、`hazard` 512×348、`gasket` 512×348、`back_plate` 512×512 | 供框体/兜檐/螺栓/垫圈/危险标签/背板在同一页采样——这是「1 材质」能成立的关键；平均 sRGB ≤ [69,75,82]，压低共享 emissiveMap 的硬件发光 |

---

## 3. 构建与验证命令（cwd = `.ultramath/smy1jjz8j/m6`）

```bash
# 1) 图集锻造（host python3 + PIL/numpy；约 4.5 s；重复运行 sha256 不变）
python3 build_sign_atlas.py
# -> ATLAS_OK …/atlas/signs_atlas_2048.png 3557571 bytes sha256 74cf67ceea8e0252
#    GLYPH_AUDIT strings=59 unique_chars=130 missing=0 notdef_collisions=0 negative_probe_raises=True zero_notdef=True
#    MANIFEST … entries 9 hardware 6

# 2) Blender 5.2.6 无头建模 + 导出（4 个 GLB，约 20 s，rc=0）
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun \
  --background --python build_sign_panel.py
# -> EXPORTED sign_panel.glb 3737168 / sign_panel_en.glb 3737176 / storm_panel.glb 3737300 / signs_kit.glb 5281328
#    SIGN_BUILT sign_panel.glb parts=48 tris=2520 bounds_x=[-4.027,4.026] y=[0.000,0.570] z=[-0.945,0.718] mats=1
#    SIGN_BUILT storm_panel.glb parts=48 tris=2520 bounds_x=[-0.662,0.662] y=[0.000,0.320] z=[-0.530,0.403] mats=1
#    SIGN_BUILT signs_kit.glb parts=459 tris=24380 bounds_x=[-4.418,4.419] y=[-0.280,1.660] z=[0.000,10.600] mats=1
#    SIGN_PANEL_DONE

# 3) Cycles 预览（自写 render_signs.py：同 preview_cycles.py 的 Filmic/24 samples/700×860，
#    相机与太阳放到 +Y 面侧；每张约 2–10 s）
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python render_signs.py -- \
  out/sign_panel.glb previews/sign_panel 0 face:day threeq:day rear:day closeup:day detail:day face:night
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python render_signs.py -- \
  out/sign_panel_en.glb previews/sign_panel_en 0 face:day
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python render_signs.py -- \
  out/signs_kit.glb previews/signs_kit 1 kit34:day kitface:day kit34:night
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python render_signs.py -- \
  out/storm_panel.glb previews/storm_panel 0 face:day face:night
# 4) 同仓库 preview_cycles.py 实跑一次（验证 stock 脚本能吃本 GLB；`back` 视角=相机在 +Y 看招牌正面）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun \
  --background --python ../../../.scratch/blender/preview_cycles.py -- sign_panel "$PWD/out/sign_panel.glb" back
# -> RENDERED previews/sign_panel_back.png ; PREVIEW_DONE sign_panel meshes 1 tris 2520

# 5) 审计 / 预览检查 / 回归
python3 audit_a3.py          # rc=0  OVERALL PASS（before→after 表 + zh/en UV 证明）
python3 check_previews.py    # PREVIEW_GATES all true：700x860、非空、night clip 0.000%、朝向正常
python3 test_a3.py           # rc=0  SUMMARY checks=207 pass=207 fail=0  A3_TESTS_PASS
# 6) 仓库 stock 工具（用 A3 的 P0 类）
python3 ../../../docs/GDD-refs/m14/art_budget_check.py --budgets budgets_a3.json \
  out/sign_panel.glb out/sign_panel_en.glb out/storm_panel.glb out/signs_kit.glb
# -> 4/4 PASS, SUMMARY assets=4 pass=4 fail=0 (exit 0)
# 7) 可复现性（重跑 builder 两次，逐字节相同；约 35–80 s/次，视 CPU 共享而定）
python3 ../../../tools/glb_repro_pair.py "$PWD/.repro_out/sign_panel.glb" -- \
  bash -c 'PYTHONHASHSEED=0 RSB_OUT="$PWD/.repro_out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sign_panel.py'
# -> REPRO_PAIR_IDENTICAL run1.glb (rc=0；两次 3737168 B，sha256 1955fec2… 相同，= out/sign_panel.glb)
```

`test_a3.py` 覆盖 207 项断言（含 §0.5 的字形零 notdef 审计与裁图存在性）：图集 2048²/RGB8/sha/确定性重建；manifest↔`districts.js` FRONTAGES 的 6 组 name/label/sub/color 对账；zh/en 条同尺寸且 en 仅 y+h；所有矩形在图内、无重叠、面积恰为 2048²；硬件样片亮度上限；4 个 GLB 的 1 mesh/1 prim/1 材质名 `sign_panel`/1 张 2048 PNG/emissive 与 base 同源/doubleSided false/预算；**所有 UV loop 都落在 manifest 矩形内**（`sign_panel` 5,092 loops：面 4 + 硬件 5,088；`signs_kit` 49,248 loops：9 条面 ×4 = 36 + 硬件 49,212）；面法线朝 glTF −Z 且竖向居中；`signs_kit` 9 条面在设计的行中心；zh→en 仅 4 个 V 浮点变化；预览门禁；`repro_pair` 文本。

---

## 4. 预览逐张说明（700×860，Cycles CPU，24 samples，Filmic/Medium High Contrast）

数值来自 `audit/preview_checks.json`（clip = 任一通道 ≥250/255 的像素占比；"朝向 corr" = 渲染面与图集条带灰度相关，正常/镜像/上下翻转）：

| 文件 | 平均亮度 | clip≥250 | 我看到了什么（像素级核对 + ASCII 降采样检查） |
|---|---:|---:|---|
| `sign_panel_face_day.png` | 62.7 | 0.000% | 正面全幅 7.83×1.07 m 灯箱：左侧琥珀色代码块 **A**，右接中文主标「自动物流港」与副行「货运 · 仓储 · 装卸」，顶部微字 `01 / 06` 与「赤星基地 · 导视」，右端三枚引路箭头；四周暖灰边框、四角机加工角盖与 6 角螺栓、上方兜檐、右下接线盒+线管垂出。**朝向 corr 正常 0.519 / 镜像 −0.213** → 文字正向不镜像。 |
| `sign_panel_en_face_day.png` | 62.3 | 0.000% | 同一几何/材质，面 UV 移到英文条：**CARGO** + `FREIGHT · STORAGE · LOADING` + `RED STARBASE · WAYFINDING`。corr 正常 0.357 / 镜像 −0.171。 |
| `sign_panel_threeq_day.png` | 62.7 | 0.000% | 右前 3/4：能看到机壳厚度（0.16 m）、兜檐在 3 个挂耳上向外出挑并下俯、右端盖+2 颗螺钉、角盖+六角螺栓、下沿滴水唇、接线盒/格兰头/线管。 |
| `sign_panel_rear_day.png` | 57.4 | 0.000% | 背面 3/4：两条竖向墙面立柱（standoff，墙面 y=0 起）、两条横向加强背轨、机壳背面、接线盒与线管；确认原点在墙面安装平面（glTF z max = 0）。 |
| `sign_panel_closeup_day.png` | 61.1 | 0.000% | 左端近景（154 px/m）：代码块 A、中文标签前几字、边框、暗色密封条线、角盖+2 颗六角螺栓、兜檐挂耳。 |
| `sign_panel_detail_day.png` | 57.5 | 0.000% | 左端硬件特写：端盖与螺钉、角盖/螺栓、兜檐侧颊与折边、顶面危险条纹标、线管；暗色阳极氧化金属的拉丝纹理可辨。 |
| `sign_panel_face_night.png` | 19.6 | **0.000%** | 夜景（`Emission Strength` 调到 1.92 上限）：画面大部分压暗（79% 像素 lum<12），灯箱文字/代码块/边框自发光，硬件保持暗；无过曝（max=234）。 |
| `storm_panel_face_day.png` | 64.7 | 0.000% | 1.2×0.6 m 红色 L3 风暴牌：红色重框、左侧警告三角图标块（内含 `!`）、3 格等级条（3/3 亮）、`WX-03`、主标「红色警报」副行「户外班次暂停」、底微字「预警等级 3 · 危险 · 红星基地气象台」。corr 正常 0.351 / 镜像 0.188。 |
| `storm_panel_face_night.png` | 33.6 | **0.000%** | 夜：红框、三角图标、文字发光，max 234 不爆。 |
| `signs_kit_kitface_day.png` | 76.3 | 0.000% | 正面全览：6 层门楣自上而下 cargo/ice/farm/hab/arcade/atrium（中文条，代码块 A/B/C/D/↗/◎ + 各自主题色）叠在龙门架上，底部前方 3 块风暴牌 L1 琥珀 / L2 橙 / L3 红；文字与图标可辨，布局整齐。 |
| `signs_kit_kit34_day.png` | 78.4 | 0.000% | 右前 3/4 全塔（8.4 m 宽 × 10.6 m 高）：立柱、横梁、底座、9 块招牌、兜檐与阴影片；地台（渲染棚拍地板，不在 GLB 内）。 |
| `signs_kit_kit34_night.png` | 42.0 | **0.000%** | 同角度夜景：只有 9 块招牌面发光（3% 像素 >200），龙门架与地板保持暗；无 clip。 |
| `sign_panel_back.png` | 62.0 | 0.000% | 用仓库 `.scratch/blender/preview_cycles.py`（`back` 视角 = 相机在 +Y）实跑：完整灯箱正面可见、文字可读；日志 `PREVIEW_DONE sign_panel meshes 1 tris 2520`，证明 stock 预览脚本兼容本 GLB。 |

尺寸/非空检查：13/13 张均为 700×860，`std(lum)>2`，`all_non_blank=true`；夜景 clip 最大 **0.000%**（闸 ≤0.5%）；朝向门禁 true。

---

## 5. 设计与仓库惯例对齐

- **为什么是 7.831×1.069 m 的门楣尺寸**：`src/world/districts.js:117` 的运行时主招牌是 `PlaneGeometry(7.831,1.069)`，本预制体面尺寸与之 1:1，图集条带按 7.33:1 出图；把 `sign_panel.glb` 的根节点放到旧平面局部位置 `(0, 4.485, 4.935)`（`districts.js:118`），背面安装平面贴墙、+Y（导出 −Z）朝外即可直接换装。
- **1 材质 / 1 页**：整块招牌（面 + 壳 + 框 + 兜檐 + 螺栓 + 接线盒）全部 UV 进同一张 2048² 页，材质 `sign_panel` 用 Base Color + Emission Color 两张 Image Texture 节点指向**同一 image**（GLB 里 `images:1`，两个 texture 都 `source:0`）。`signs_kit` 459 个零件 join 成 1 个 mesh → 1 primitive → 1 draw（闸 ≤2，`m12:426,567`）。
- **中英同页分条**：每条目 zh/en 两条同尺寸、en 条紧贴 zh 条下方（y+h），切换 = V 偏移；`sign_panel.glb` 与 `sign_panel_en.glb` 的二进制块等长（3,714,576 B），仅 16 字节不同且全部在 TEXCOORD_0 bufferView（4 个面 UV 的 V 从 0.000/0.068 移到 0.068/0.137），POSITION/NORMAL/索引完全相同 → 运行时切换语言只需改 4 个 UV，**0 贴图重载、0 几何重建**。
- **发光**：emissiveMap = 同一 atlas（`m12:271` 要求 `sign_panel` + 发光通道）；硬件样片平均 sRGB 压在 ≤[69,75,82]（最亮的 paint_warm 62,58,52、hazard 66,51,23），保证共享 emissive 不把框体点着；夜测 1.92（`m12:273` 的 `heroLights` 夜上限）clip 0.000%。另交 `signs_emissive_mask.png`（硬件区清零的亮度掩码）给后续 KTX2/双通道打包。
- **文字朝向**：+Y 面 UV U 沿 −X（`uv_face` 里 `0.5 - co.x/face_w`），与 `build_hazard_sign.py:88-92` 实测约定一致；渲染相关性再证一次。
- **硬表面细节**（每个预制体 48 个建模零件，`signs_kit` 459 个）：折弯机壳（bevel 2 段）、四面斜接边框、四角机加工角盖+六角螺栓（六边形柱）、上下长轨中段螺栓、3 挂耳兜檐+折边+端颊、下沿滴水唇、四边密封条（嵌在面板 8 mm 阴影缝里）、两端端盖+侧螺钉、顶面危险条纹标、背面 2 立柱+2 背轨、右下接线盒（含 2 螺钉）+格兰头+线管、底部接地柱。全部落在封闭实体/接触面上，无浮空件（原点平面 y=0 贴墙；kit 落地 y=0）。
- **面片朝向/法线**：面法线 glTF −Z（Blender +Y）>0.99；法线均为单位长；无 NaN；索引不越界；全部 UV ∈ [0,1] 且逐 loop 落进 manifest 矩形（0 个越界）。

---

## 6. 预算审计与对账发现

**Before（由 `audit_a3.py` 从 `src/world/districts.js` 现算，非手填）**：`FRONTAGES` 6 个（第 7–14 行）；`signMaterial()` 第 16–58 行：`canvas.width = side ? 256 : 1024`（18 行）、`canvas.height = 160`（19 行）、`CanvasTexture`（55 行）、`MeshBasicMaterial`（58 行）；每楼 **2 张 canvas**（正 1024×160 + 侧 256×160，侧图由 2 个 blade 共享，120–124 行）→ 6 楼共 **12 张贴图/12 个材质、18 个 mesh（=18 draw）**、raw RGBA **4.915 MB**、GLB 0 B、不可发光、中英切换需重建 canvas。

**After**：见 §2 表。stock `art_budget_check.py --budgets budgets_a3.json` → 4/4 PASS（exit 0）；`glb_art_audit.py` 的字段口径一致（tris/verts/images/raw RGBA/max res/materials）。

**对账发现（给协调者 / 后续对表用）**：

1. **m14 `art_budget_check.py` 没有招牌类**：`DEFAULT_BUDGETS`（22–29 行）只有 7 类，未匹配的会落到 `prop_kit`（29 行：maxKB 3072、maxResPx 1024、maxImgMB 6）→ 对按 P0 规范做的 2048² 图集必然报 `kb 3650>3072; res 2048>1024; tex 16.8>6`（实跑 4/4 FAIL，见 §7 复现）。但 `docs/GDD-refs/m14/budgets_3a.json:209` 的全局验收是 `texture_max_px = 2048`，且 `12-art-pipeline.md:413` 写明「一页 2048² BC7 = 4 MB，默认 1024² 不新增；单资产 hero 例外 ≤2048²」。**裁决建议**：在 `per_asset_classes` 增加 `sign_atlas` 类（maxResPx 2048、maxMats 1、maxDraw 2、maxImgMB 按 raw 16.78→17 或改用 BC7 4.19 口径、maxKB 4096），本目录 `budgets_a3.json` 即该类的可用草案。
2. **`12-art-pipeline.md:567`（P0 第 3 行）与 `:646`（验收第 10 条「切片新增/改造资产全部过预算闸、合计 ≤3 MB（压缩后）」）互相矛盾**：单是一页 2048² BC7 就是 4.19 MB，已超 3 MB。**裁决建议**：第 3 行资产级规格优先；第 10 条改为「除共享 2048² 招牌图集外，切片新增/改造资产合计 ≤3 MB」或把上限提到 4.5 MB。
3. **`12-art-pipeline.md:426` 的「现每楼 3 张动态 canvas 材质 → 18 draw/6 楼」口径偏了**：代码事实是每楼 **3 个 mesh、2 张 canvas/2 个材质**（正 1 + 侧 1 共享），6 楼合计 **12 贴图/12 材质、18 draw**。建议把「18 draw」保留（数 mesh 对），把「3 张 canvas」改成「2 张 canvas」。
4. **风暴三级命名无 canon**：GDD 只在 `07-narrative.md:910`（PA-102）出现「红色」；`12-art-pipeline.md:272` 只写「风暴/沙尘警示（三级）」。本包按 L1 `沙尘注意/DUST ADVISORY`（#ffbe5c，`10-ui-ux.md:189` AMBER）、L2 `沙暴警戒/STORM WARNING`（#ff8a3c）、L3 `红色警报/RED ALERT`（#ff7a62，`10-ui-ux.md:192` RED；副行「户外班次暂停」取 PA-102「所有户外班次暂停」）落文案；请 m8/m10 的接口方向（B6）确认或给出正式词表——改字只需重跑 `build_sign_atlas.py`（4.5 s）。
5. **侧招（1.776×1.036 m，`districts.js:123`）不在 atlas v1**：P0 第 3 行范围是「6 招牌 + 风暴 3 级」，本页已 100% 铺满，放不下 6×2 条 1.714:1 侧条；侧招仍走旧 canvas，建议 G0-b 的 atlas v2（或把某块硬件样片让位）再收编。**风险已在 §7 标明**。
6. **基线对账**：`glb_art_audit.py --repo` 输出与 m14 `budgets_3a.json` 的 `baseline_1_4_0` 完全一致（41 loaded / 81.81 MB / 933,679 tris / 1,261,367 verts / 209 images / 192.6 MB raw RGBA）；`art_budget_check.py --repo` 对 51 个 root GLB 为 30 PASS / 21 FAIL，其中已加载 41 个里 18 FAIL（与 m14 REPORT 的 18/41 一致），另 3 个来自 10 个 never-loaded。

---

## 7. 未验证项 / 风险 / 下一步

- **未在真实运行时验证**：本 VM 无 node/Chromium，无法跑 Three.js `GLTFLoader` 加载、`audit_double_sided.mjs --check`、`primitive_census.mjs --check` 或游戏内 F3 夜帧直方图。已用 Python 直接解 GLB 验证结构（1 材质/1 draw/emissive/UV/doubleSided=false）；`doubleSided:false` 的封闭实体不依赖 `SHEET_MATERIALS` 白名单，`audit_double_sided` 预期不漂移，但**未实跑**。
- **KTX2/BC7 未落地**：GLB 内嵌 PNG（3.56 MB）；运行时上传仍按 RGBA8 16.78 MB（含 mip 22.4 MB）计。单页在 m14 hi 纹理预算 161 MB 内可接受，但切 KTX2 前要记入驻留账；`signs_emissive_mask.png` 是给后续通道打包的输入。
- **mip 串色风险**：9 条条带与硬件样片边对边铺满（每格内已留约 6–10 px 深色安全边），远距 mip 级别仍可能轻微串到邻格；G0-b 若要更稳，给每格加 8 px gutter（会把有效分辨率降 ~8%）或走 KTX2。
- **预览是棚拍近似**：`render_signs.py` 用与 `preview_cycles.py` 相同的 Cycles/Filmic/24 spp/700×860，但灯光是自设 3 灯（日）/冷边光（夜），不是引擎内 `heroLights` 阶梯；日景 emissive 用 0.45、夜景用 1.92（cap）两种状态。未测真实 `exposure/tonemap` 组合下的 F3 直方图。
- **`signs_kit` 是合批验证/展示资产**：459 零件 join 为 1 mesh，适合「同屏 ≤2 draw」验收与陈列，不适合逐块摆放；运行时请用 `sign_panel.glb`/`storm_panel.glb` + manifest 的 UV 矩形。若同时加载 prefab 与 kit，会各带一份 3.56 MB 图集（同一页重复），运行时只应二选一或共享贴图。
- **尺寸取舍**：城区招牌按运行时现役门楣槽 7.831×1.069 m 建（7.33:1 条带），不是 2.4×0.6 小牌；风暴牌为新增 1.2×0.6 m 立牌（`12-art-pipeline.md:264` 的「风暴警示牌」共享本图集）。若 G0-a 想用 2.4×0.6 街区小牌，需要按 4:1 重排条带（改 `build_sign_atlas.py` 布局并重跑即可，脚本已参数化文案/矩形）。
- **风暴牌 en 条未出独渲染**：3 级风暴的英文条已进图集并过结构断言（manifest `en` 矩形与 GLB UV 检查），但预览只渲了中文 L3 立牌与中文 3 级 kit；英文展示由 `sign_panel_en` 承担。

**下一步（G0-b 可接）**：① 在 `tools/` 加入 `sign_atlas` 预算类（采用 `budgets_a3.json`）；② `districts.js:16 signMaterial()` 改为按 manifest UV 查表 + `MeshStandardMaterial`（emissiveMap 同 atlas，`emissiveIntensity` 接 `heroLights`）；③ 侧招 1.714:1 条带进 atlas v2；④ 3 km² 流式下把招牌按 atlas 页合批（已在 `signs_kit` 验证 1 draw）。

---

## 8. 证据索引（file:line）

- `docs/GDD/12-art-pipeline.md:268-273`：§3.4 招牌 atlas 规格（2048²、`sign_panel` + emissiveMap、中英换 UV、6 街招 + 风暴 3 级）；`:270` 现状 canvas；`:271` 1.0 方案；`:273` 验收（≤2 draw、0 重载、夜 clip）。
- `docs/GDD/12-art-pipeline.md:413`：一页 2048² BC7 = 4 MB，默认 1024² 不再新增，hero 例外 ≤2048²；`:426` 同屏 ≤2 draw（现 18 draw/6 楼）；`:567` P0 第 3 行；`:640` 验收第 4 条；`:646` 验收第 10 条（合计 ≤3 MB，与 567 冲突）。
- `src/world/districts.js:7-14` FRONTAGES（6 组 name/label/sub/color/code）；`:16-58` `signMaterial()`（canvas 1024/256×160、CanvasTexture、MeshBasicMaterial）；`:117` 门楣 `PlaneGeometry(7.831,1.069)`；`:118` 位置 `(0,4.485,4.935)`；`:120-124` 侧片共享侧材质 `PlaneGeometry(1.776,1.036)`。
- `docs/GDD/07-narrative.md:910` PA-102（红色警报 / 所有户外班次暂停）；`docs/GDD/10-ui-ux.md:189` AMBER `#ffbe5c`；`:192` RED `#ff7a62`。
- `docs/GDD-refs/m14/budgets_3a.json:209` `acceptance.texture_max_px = 2048`；`:83-138` `per_asset_classes`（prop_kit/small_prop 均 maxResPx 1024）；`docs/GDD-refs/m14/art_budget_check.py:22-29` DEFAULT_BUDGETS（无 sign 类，落到 `prop_kit` 第 29 行）；`:75-79` `classify()`。
- `tools/blender/build_hazard_sign.py:80-95` 面 UV 朝向约定（U 沿 −X）；`tools/blender/rsbkit.py:533-558` `export()` 退出码契约；`:40-43` OUT 重定向。
- 字体覆盖证据：`atlas/glyph_audit.json`（59 strings / 130 chars / missing 0 / notdef_collisions 0）、`audit/crops/crops.json`、`logs/` 中 `GLYPH_AUDIT … zero_notdef=True`。
- 本目录产物：`audit/before.json`（源自动实测）、`audit/after.json`（4 GLB + zh/en 证明）、`audit/audit_summary.txt`、`audit/preview_checks.json`、`audit/repro_pair_sign_panel.txt`、`audit/test_a3_output.txt`、`audit/SHA256SUMS.txt`。
