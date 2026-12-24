# A6 资产预算返工包（高价值 4 件）— 交付报告

**结论：4 / 4 返工完成并通过 m14 切片单资产闸门。** 4 件 GLB 都在 `out/`，未改动仓库 `public/assets/`；按「用 out/*.glb 替换同名资产」投影，m14 已加载库 **41 件 pass 23 / fail 18 → pass 27 / fail 14**（一次修掉 4 件，超过「至少 4 件」的目标）。每件前后各 2 视角共 **16 张 Cycles 预览**、前后审计 JSON、返工构建脚本与 3 项自动校验全部落盘，重复构建字节级一致（sha256 相同）。

- 交付根目录：`.ultramath/smy1jjz8j/m9/`
- 返工 GLB：`out/{astronaut,sol_rover,starship_stack,drum_crate}.glb`
- 构建脚本：`build/build_astronaut_lod.py`、`build/build_rover_lod.py`、`build/build_starship_lod.py`、`build/sol_flight_lod.py`、`build/build_crate_tex.py`、`scripts/make_tex_small.py`
- 审计 JSON：`audits/a6_before_after.json`（含 before/after 与 41 件库投影）、`audits/geometry_compare.json`、`audits/art_library_before.json`、`audits/before_four.json`、`audits/after_four.json`
- 审计文本：`audits/budget_before.txt`、`audits/budget_after.txt`、`audits/art_library_before.txt`
- 预览：`previews/<asset>_{before,after}_{view}.png`（700×860，Cycles CPU 24 samples，2 视角/件）＋ `previews/preview_qc.json`
- 校验脚本：`scripts/audit_pack.py`、`scripts/verify_glb.py`、`scripts/preview_qc.py`、`scripts/run_all.sh`、`scripts/render_previews.sh`

## 1. 关键数字（m14 闸门口径，`art_budget_check.py:32-73,100-111`）

| 资产（类别） | 指标 | before | after | 变化 | 闸门上限 | 判定 |
|---|---|---:|---:|---:|---:|---|
| **astronaut** (npc) | tris | 48,610 | **11,428** | −76.5% | 12,000 | PASS |
| | verts | 72,110 | **14,984** | −79.2% | 18,000 | PASS |
| | KB | 2,125 | **466** | −78.1% | 2,048 | PASS |
| | 材质 / 贴图 | 8 / 0 | 8 / 0 | 同 | 8 / ≤4MB | PASS |
| **sol_rover** (vehicle) | tris | 58,456 | **31,816** | −45.6% | 45,000 | PASS |
| | verts | 91,092 | **50,772** | −44.3% | 55,000 | PASS |
| | KB | 2,485 | **1,392** | −44.0% | 4,096 | PASS |
| | 材质 / 贴图 | 13 / 0 | 13 / 0 | 同 | 16 / ≤6MB | PASS |
| **starship_stack** (landmark) | tris | 62,996 | **41,700** | −33.8% | 45,000 | PASS |
| | verts | 76,054 | **53,662** | −29.4% | 70,000 | PASS |
| | KB | 2,156 | **1,521** | −29.5% | 6,144 | PASS |
| | 材质 / 贴图 | 12 / 0 | 12 / 0 | 同 | 16 / ≤8MB | PASS |
| **drum_crate** (small_prop) | tris | 11,664 | 11,664 | 0 | 25,000 | PASS |
| | verts | 11,840 | **11,826** | −0.1% | 30,000 | PASS |
| | KB | 1,839 | **1,185** | −35.6% | 3,072 | PASS |
| | 贴图 raw RGBA | **16.24 MB** | **5.729 MB** | −64.7% | 6.0 MB | PASS |
| | 贴图 max res / images | 1000 px / 15 | **512 px / 15** | — | 1024 px | PASS |
| | 材质 | 7 | 7 | 同 | 8 | PASS |

before 基线来自 `docs/GDD-refs/m14/art_budget_current.txt:2,10,34,38` 与本次实跑（`audits/budget_before.txt`）；after 由仓库闸门实跑（`audits/budget_after.txt`，rc=0）：

```
astronaut             npc             11428   12000    466    0.0     0    8  PASS
sol_rover             vehicle         31816   45000   1392    0.0     0   13  PASS
starship_stack        landmark        41700   45000   1521    0.0     0   12  PASS
drum_crate            small_prop      11664   25000   1185    5.7   512    7  PASS
SUMMARY assets=4 pass=4 fail=0  (exit 0)
```

库投影（`scripts/audit_pack.py` 复用闸门函数，按 `docs/GDD-refs/m14/loaded_files.txt` 的 41 件）：
`pass 23 fail 18 → pass 27 fail 14 (fixed astronaut, drum_crate, sol_rover, starship_stack)`；剩余 14 件清单见 `audits/a6_before_after.json → library.fail_after_names`。依据：`docs/GDD/12-art-pipeline.md:21`（18/41 fail）、`:540`（判负例子与返工清单）、`:279`（sol_rover 需减面 23%）、`:292`（astronaut 4× 预算）、`:740`（高价值 4–6 件手工返工）；阈值见 `docs/GDD-refs/m14/budgets_3a.json:83-139` 与 `docs/GDD-refs/m14/art_budget_check.py:24-28`。

## 2. 逐件说明（构建命令 / 尺寸 / 材质 / 与旧资产差异 / 预览观察）

统一复跑（在我的目录下）：`bash scripts/run_all.sh`（重建 4 件 → 重建小贴图 → 预算审计 → 几何 parity → 预览 QC，约 7 s，rc=0）。单独构建命令示例：
`PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build/build_astronaut_lod.py`（其余三个把脚本名换掉；`AppRun` 路径相对 repo 根即 `../../../`）。

### 2.1 astronaut（NPC）
- **构建**：`build/build_astronaut_lod.py`（复制仓库 `tools/blender/build_astronaut.py`，只包一层分辨率策略，几何/位置/布尔缝不变）。策略：`RSB_LOD_SCALE=0.32`、`RSB_LOD_BEVEL=1`（`build_astronaut_lod.py:25-26`；包装 `rbox/ball/cyl/torus/band/shell/limb` 见 `:31-59`；主入口 `:321-323`）。日志 `build/log_build_astronaut_lod.txt`：`EXPORTED astronaut.glb 476952`、`ASTRONAUT_DONE`，Blender rc=0。
- **尺寸/原点/朝向**：米制 z-up；包围盒 X 0.827 × Y 0.679 × Z 1.890 m（before 0.831×0.679×1.890；仅手套/臂外侧 −4.5 mm），min z = 0.001 m（脚底在地），原点在脚底中心；正面朝 Blender −Y（`tools/blender/build_astronaut.py:36` FRONT=(0,−1,0)、`:219` 面窗切球 y=−0.200），导出 glTF 后 +Z。节点名/层级/变换 101 个节点完全一致（`audits/geometry_compare.json`）。
- **材质**：8 个，与旧资产完全同名同参数：`dark_panel, steel, light_cyan, hull_warm, hull_white, glass_pane, acc_orange, visor_gold`；无贴图。
- **与旧资产差异**：三角面 −76.5%、顶点 −79.2%、体积 −78.1%；轮廓与所有部件（头盔壳/金面窗/PLSS 背包/软管/DCU/手套/靴底纹/系绳）保留，仅圆周分段与倒角环数降低：`torus maj 24–34→10–11, mino 7–9→4`、`limb steps×0.32 (min3), verts×0.32 (min7)`、`shell 40×24→13×8`、`ball 34→11`、`rbox bevel segs→1`。布尔缝保留（未重拓扑）。
- **预览观察**（`previews/astronaut_after_{threeq,helm}.png`）：threeq 全身立姿居中，头盔圆顶＋面窗、背包、双臂微张、双腿与靴子轮廓清晰，脚落在画面下部；helm 近景可见头盔壳、金色面罩弧面、胸控盒、肩环与软管，无浮空/穿插。before/after 相似度：threeq corr 0.9569 / IoU 0.9502 / PSNR 24.26 dB，helm corr 0.9422 / IoU 0.9623 / PSNR 20.57 dB（差异集中在倒角高光，剪影未变）。

### 2.2 sol_rover（车辆 RD-06 六轮探测车）
- **构建**：`build/build_rover_lod.py`（复制 `tools/blender/sol_rover.py`，仅加预算策略）。策略：`BOX_SEG=3`（原 1–6 环）、`ROD_SIDES=16`（原 8–32 边）、`ROD_BEVEL_SEG=1`（原 2）（`build_rover_lod.py:89-104`）；导出路径改读 `RSB_OUT`（`:299`），避免写仓库 `public/assets`。日志 `build/log_build_rover_lod.txt`：`RD-06 .../out/sol_rover.glb 1425688 bytes`，rc=0。
- **尺寸/原点/朝向**：包围盒 X 2.706 × Y 3.173 × Z 2.686 m，min z = 0.0036 m（轮胎触地）；车头朝 Blender −Y（`tools/blender/sol_rover.py:3`："Local -Y is the nose (+Z after glTF export)"），导出 glTF +Z；14 个节点（6 个 `wheelpivot_*` + `sol_chassis`/`sensor_pan` 等）名与变换逐项一致。
- **材质**：13 个 `sol_*` 与旧资产完全相同（ivory/ivory 白、orange、graphite、alloy、seal、tyre、cell、glass、link、brake、boost、lamp、nav），无贴图。
- **与旧资产差异**：tris −45.6%（超出 23% 要求）、verts −44.3%、KB −44%；轮毂 24 组人字花纹、6 轮、悬挂连杆、挡泥板、顶部太阳能板、后桅杆、传感器转塔均保留；把车轮/杆件圆周从 32/20 边降到 16 边，箱体倒角最多 3 环、杆件倒角 1 环。
- **预览观察**（`sol_rover_after_{threeq,low34}.png`）：threeq 可见低矮六轮车体、前后挡泥板、车顶太阳能阵列、后部双桅杆与传感器头，车辆占据画面下半；low34 低机位可见轮胎花纹/离地间隙、悬挂连杆与底盘，无轮子悬空或穿插。before/after：corr 0.9986 / 0.9984，IoU 0.9817 / 0.9805，PSNR 39.8 / 40.0 dB（肉眼几乎不可分）。

### 2.3 starship_stack（地标：星舰+助推器+热分离环）
- **构建**：`build/build_starship_lod.py`（复制 `tools/blender/build_starship.py`，改从 `build/sol_flight_lod.py` 导入 `Batch`）；策略在 `sol_flight_lod.py:70-77`：`LATHE_SCALE=0.58`、`BEAM_SCALE=0.52`、矩形梁倒角保留（`DROP_RECT_BEVEL=0`）；`lathe` 缩放在 `:138`，圆梁缩放在 `:99`，导出沿用 `sol_flight.export`（`:176`，尊重 `RSB_OUT`）。日志 `build/log_build_starship_lod.txt`：`starship_stack ... 1557856 bytes 41700 triangles`，rc=0。
- **尺寸/原点/朝向**：包围盒 14.060 × 17.740 × 121.000 m（含襟翼/栅格翼最大展宽），min z = 0.0 m；原点在最低喷口唇（`tools/blender/build_starship.py:4-5`："common vertical datum at the lowest exhaust lip"），竖直轴 Blender Z；67 个节点、3 个组件（booster / hot_ring / ship）与父级变换与旧版逐项一致。
- **材质**：12 个 `sol_*` 同名同参数：aft_steel, alloy, bare, copper, cryo, inconel, inox, weld, wire, ablator, ship_lip, wing_carbon；无贴图。
- **与旧资产差异**：tris −33.8%、verts −29.4%、KB −29.5%；39 台 Raptor 喷管（助推器 33 + 船体 6）、栅格翼菱形网格、襟翼、热分离环 36 个通风口、外部管线与焊缝环全部保留；圆周分段 96→56、64→37，圆梁 8→6/12→6 边（大梁 14/18/20/24 边按 0.52 收缩并保底 6 边）；未合并节点，`height` 等 extras 保留。
- **预览观察**（`starship_stack_after_{threeq,mid}.png`）：threeq 为 121 m 细长全箭竖立剪影（助推器+级间环+船体），比例与旧版一致；mid 近景可见不锈钢箭体环缝、栅格翼/翼面、管路与表面高光，没有缺面/破洞。before/after：threeq corr 0.9999 / IoU 0.9947 / PSNR 59.05 dB，mid corr 0.9982 / IoU 0.9905 / PSNR 40.0 dB。

### 2.4 drum_crate（小道具：三低温桶滑橇）
- **构建**：`build/build_crate_tex.py`（复制 `tools/blender/build_crate.py`，唯一改动是纹理清单改读 `tex_small/manifest.json`，见 `:41-50`；几何/材质/UV 代码未动，导出 `:328`）。小贴图由 `scripts/make_tex_small.py` 从只读的 `.scratch/rsb_tex/manifest.json` 用 LANCZOS 降采样生成到 `tex_small/`，**u_m/v_m 不变**（米制 UV 仍 1:1）。日志 `build/log_build_crate_tex.txt`：`EXPORTED drum_crate.glb 1213448`、`CRATE_PARTS 18`、`CRATE_DONE`，rc=0。
- **尺寸/原点/朝向**：包围盒 1.9623 × 1.1515 × 1.850 m（Blender x/y/z；滑橇本体 1.86×1.08，加绑带扣与举升耳外扩），min z = 0；原点在滑橇足印中心地面；警示牌/绑带扣朝 Blender +Y，导出 glTF −Z（`tools/blender/build_crate.py:25-26`，符合仓库 +Y 面朝→−Z 惯例）；19 节点/18 网格 primitive 数不变。
- **材质**：7 个同名同参数：`steel, gate_dark, tap_iron, drum_yellow, cryo_placard`（PBR 贴图 5 材质）＋ `crate_valve, crate_dial`（纯色）；15 张贴图（5×3 maps）全部保留，贴图材质 primitive 全部带 TEXCOORD_0。
- **与旧资产差异**：几何 tris/材质/UV 不变；贴图 raw RGBA 16.24→**5.729 MB**（−64.7%），max res 1000→512，GLB 1,839→1,185 KB。缩放表：`steel 1000→512`（3.146 MB raw，占大头）、`gate_dark 420→300`（1.080 MB）、`tap_iron 240→192`（0.442 MB）、`drum_yellow 218→128`（0.197 MB）、`cryo_placard 240×300 保持原尺寸`（0.864 MB，保留可读危险品卡文字/图形）。选择依据：旧 `steel` 单材质 3×1000²=12.0 MB，占 16.24 MB 的 74%，即使其它全砍不降它也过不了 6 MB，故优先压它。
- **预览观察**（`drum_crate_after_{threeq,top}.png`）：threeq 可见滑橇底座上三只并排立式低温桶、正面警示牌、上下两道绑带与卡扣、顶部歧管/阀门手轮，桶壁钢色拉丝与黄色裙圈仍可辨；top 俯视三桶成行、横跨三桶的顶歧管与接头清晰，无浮空/穿插。before/after：threeq corr 0.9858 / IoU 0.9694 / PSNR 27.33 dB（MAD 5.58，来自贴图重采样），top corr 0.9959 / IoU 0.9921 / PSNR 32.29 dB；边缘密度 before→after 3.2→2.8、2.5→2.4，细节保留。

## 3. 验证记录（命令与输出摘要）

1. **重建 + 全套校验**（cwd=本目录）：`bash scripts/run_all.sh` → rc=0，输出 `A6_ALL_FIXED True`、`GEOMETRY_PARITY PASS`、`QC PASS`；4 个 Blender 进程均 rc=0。
2. **仓库闸门直跑**（cwd=repo 根）：
   `python3 docs/GDD-refs/m14/art_budget_check.py --repo . .ultramath/smy1jjz8j/m9/out/*.glb` → `SUMMARY assets=4 pass=4 fail=0 (exit 0)`（存档 `audits/budget_after.txt`）；替换前 `audits/budget_before.txt` 为 0 pass / 4 fail（exit 1），与 `art_budget_current.txt` 对应行一致。
3. **几何 parity**：`python3 scripts/verify_glb.py` → 4 件 bbox 差 ≤0.005 m（宇航员 4.51 mm，其余 0）、材质名/材质参数一致、节点名与节点变换逐项一致、法线齐全、drum_crate 贴图 primitive 全部有 UV；`audits/geometry_compare.json → pass=true`。
4. **预览 QC**：`python3 scripts/preview_qc.py` → 16 张 PNG 均 700×860、非空、前景覆盖 6.5%–65.9%、对比度正常，`qc_pass=true`（`previews/preview_qc.json`）。
5. **确定性**：同参数重跑 4 件到临时目录，4 个 GLB sha256 与 `out/` 完全相同（astronaut `d787eb15…`、sol_rover `d0fd0b47…`、starship_stack `e3a506cb…`、drum_crate `91fea243…`）。
6. **预览复跑**：`bash scripts/render_previews.sh`（16 次 Cycles 渲染，约 78 s，全部 rc=0）——每张日志见 `build/prev_*.log`。

## 4. 未验证项 / 风险 / 边界

- **未改仓库**：按蜂群规则只写本目录；`out/*.glb` 是候选替换件，入库需协调者拷入 `public/assets/` 后重跑全库闸门与运行时验收。本 VM 无 node/浏览器，**未做** Three.js 实际加载、draw call、GC/显存与 F1/F3/F5 目标帧验证；材质名虽与旧资产逐项一致（`props.js` 的 SHELL/desun/调色按名匹配应继续命中），但运行时调色/发光驱动只做了静态核对。
- **减面是保形降细分而非重拓扑**：所有部件坐标/比例/接缝原样保留，但极近景（<35 m）下低边数圆周会出现轻微折线感：star ship 主体圆周 56 段（原 96）、sol_rover 轮/杆 16 边、astronaut 臂/腿 7–8 边。建议引擎内做一次 LOD 盲测；预算参数均可经环境变量重跑，已实测的更精细档：astronaut `RSB_LOD_SCALE=0.34 RSB_LOD_BEVEL=1`→11,892 tris/15,681 verts/496 KB（仍在 npc 闸门内）；sol_rover `RSB_ROVER_BOXSEG=3 RSB_ROVER_SIDES=18`→30,864 tris/48,672 verts；starship_stack `RSB_STAR_LATHE=0.60 RSB_STAR_BEAM=0.55`→43,654 tris/55,638 verts。
- **drum_crate 贴图**：`steel` 512 px 对应 2.5 m tile（约 4.9 mm/px，原 2.5 mm/px），4K 极近景锐度未验证；`cryo_placard` 未缩放。预览在 700×860 下文字/图形可辨。若后续接 KTX2/atlas，本包 raw RGBA 口径（m14 闸门算法）会变为压缩后口径，预算会更宽。
- **构建链版本差异**：当前 `tools/blender/build_crate.py` + 现版 `rsbkit` 重新构建出的 `crate_dial`/`crate_valve` 两个纯色材质网格不带 TEXCOORD_0（旧入库件由更早版 kit 构建时带模板 UV），两者都不采样贴图，不影响视觉或闸门；所有带贴图 primitive 均有 UV。另 astronaut 重建后纯色网格缺 UV 的 primitive 数由 42→94（同因：无贴图，不参与采样）。
- **未做**：LOD1/LOD2 生成（本包只做 LOD0 预算返工，任务允许「或 LOD1 替代」但本包选择直接达标原 LOD0）；未改 `tools/`、`public/`、`docs/`。
