# A4 · 货舱 pod + 绞盘模块 — 交付报告（成员 m3 / swarm smy1jjz8j）

> 工作目录：`.ultramath/smy1jjz8j/m3/`（下文路径均相对本目录；未改动仓库 `src/ public/ docs/ tools/` 任何文件）。
> 参考规格：`docs/GDD/12-art-pipeline.md:570`（P0 第 6 项）、`docs/GDD-refs/m4/GDD-RigLab.md:766-771`（硬点表）、`:781-783`（模块预算）、`src/vehicle/rover.js:213-232`（`field_case` 与 `setCargo`）。
> **第二轮整改（评审退回后）**：decal 字体/排版已重做——CJK 用 `DroidSansFallbackFull.ttf`、拉丁/数字/间隔号用 DejaVu 混合逐字排版，**缺字 0、溢出 0、重叠 0**；绞盘 decal 改为不透明近黑底板 + 高对比英文-only；已重跑 forge_decals + 两个 build + fit + 7 张 Cycles 预览 + 审计。几何、2,440/2,354 tris、硬点零穿插、预算审计结果不变。详见 §5.1。

---

## 0. 结论（TL;DR）

**A4 完成，可验收。** 两个模块都是 Blender 5.2.6 LTS 无头实建、真实导出 GLB：

| 交付物 | 路径 | 关键结果 |
| --- | --- | --- |
| 货舱 pod GLB | `out/cargo_pod.glb` | **2,440 tris** / 3,494 verts / 6 材质 / **792.8 KB**；≤2.5k tris PASS |
| 绞盘模块 GLB | `out/winch_module.glb` | **2,354 tris** / 3,684 verts / 6 材质 / **798.3 KB**；≤2.5k tris PASS |
| T-8 装机示意 GLB（附加） | `out/a4_fit_t8.glb` | T-8（隐藏 `field_case`）+ 两模块按 m4 硬点装配；审计口径 **35,286 tris ≤45,000 PASS**；BVH 穿插 **0** |
| 构建脚本 | `forge_decals.py`、`a4kit.py`、`build_cargo_pod.py`、`build_winch_module.py`、`fit_t8.py` | 全部 rc=0；重复构建 **字节一致**（sha256 相同） |
| 图集/贴图 + 自检 | `tex/a4_decals.png`（1024×256 RGBA 共享图集）、`tex/a4_cargo_decal.png`、`tex/a4_winch_decal.png`、`tex/manifest_a4.json`、`tex/decal_selfcheck.json`、`tex/decal_render_check.json`、`tex/check_*.png` | 混合字体零缺字、自动排版安全区、绞盘高对比不透明底板；放大裁图自检见 §5.1 |
| Cycles 预览 | `previews/` 7 张 700×860 PNG | 货舱 2 视角 + 绞盘 2 视角 + T-8 装机 3 视角；全部非空、无裁剪（`clip250=0`，0 像素触边） |
| 预算审计 | `out/audit_a4_before.json`、`out/audit_a4_after.json`、`out/audit_a4.json`、`out/art_budget_check_a4.txt`、`out/fit_check.json` | 仓库 `art_budget_check.py` + 等价 m14 解析 PASS（exit 0） |
| 本报告 | `REPORT.md` | — |

**三条核心数字**：
1. 货舱 2,440 tris、绞盘 2,354 tris（m14 切片闸门 ≤2,500/件，均通过，余量 60 / 146 tris）。
2. T-8 挂点零穿插：`truck_vs_cargo_pod=0`、`truck_vs_winch_module=0`、`cargo_vs_winch=0` 对相交三角形；最近顶点间隙 5.0 mm / 5.5 mm（`out/fit_check.json`）。
3. 换装甲骨文口径 35,286 tris ≤ 45,000（m14 `vehicle` 上限）；T-8 运行时含 4 个实例化轮子为 70,266 tris（见 §6 口径说明）。

---

## 1. 关键数字表

| 资产 | 尺寸（本模块局部 x×y×z, m） | 原点 / 朝向 | tris | verts | prims=材质 | KB | 贴图原始 RGBA MB | maxRes | 审计 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `cargo_pod.glb` | **1.397 × 1.116 × 0.8645**（x ±0.6985, y −0.562..+0.554, z 0..0.8645） | 底部 4 个锁脚落地面中心（z=0）为 hp_bed 基准；Blender z 上 / −Y 车头；导出 glTF Y 上 / +Z 车头 | **2,440** | 3,494 | 6 | 792.8 | 5.526 | 1024 | PASS |
| `winch_module.glb` | **0.992 × 0.664 × 0.429**（x −0.486..+0.506, y −0.556..+0.108, z −0.169..+0.260） | 原点为 hp_front；+Y 侧安装板背面 y=+0.108 贴向车头保险杠；−Y 为出绳/导绳器方向 | **2,354** | 3,684 | 6 | 798.3 | 5.526 | 1024 | PASS |
| `a4_fit_t8.glb`（示意，不属发货资产类） | T-8 整车 + 两模块 | hp_bed=(0,1.49,1.075) Blender（m4 值 + 15 mm 垫片）；hp_front=(0,−2.50,0.62) Blender | 35,286（审计唯一网格） / 70,266（运行时含轮实例） | 59,602 | 31 prims / 27 材质（导入重名产生 `.001`） | 2,351.4 | 5.526 | 1024 | 零穿插 |
| 基线 `public/assets/sol_truck.glb` | 2.03×4.9×1.91 | — | 32,720（审计唯一网格） / 65,472（运行时 4 轮实例） | — | — | 1,447.0 | — | — | 参考 |

材质：两模块共用同一套 **6 个材质名**（`a4_crew_paint` / `a4_crew_frame` / `a4_tap_iron` / `a4_drum_yellow` / `a4_emissive_led` / `a4_decal`），每 GLB 内 6 个 primitive。13 张内嵌 PNG（图集字节 69,721；GLB 内 image payload 677,346 B）：4 个 PBR 场各 3 张（basecolor/rough/normal）+ 1 张共享 decal 图集。PBR 场按场自带米制尺度 `uv_cube`：`crew_paint 0.62 m`、`crew_frame 0.60 m`、`tap_iron 0.40 m`、`drum_yellow 0.42 m`；decal 图集 UV 区：cargo `[0,0.125]-[0.625,0.875]`、winch `[0.625,0.3125]-[1.0,0.6875]`（已从 GLB accessor 实测核对）。

---

## 2. 硬点契约、装机对位与零穿插验证

### 2.1 m4 硬点（glTF 坐标 Y 上 / +Z 车头；`docs/GDD-refs/m4/GDD-RigLab.md:766-771`）

| 硬点 | T-8 m4 值（glTF） | Blender 落点 | 模块原点语义 | 模块内锚点 Empty |
| --- | --- | --- | --- | --- |
| `hp_bed` | (0, 1.06, −1.49) | (0, +1.49, 1.06) → 加床板筋高垫片后 **1.075** | 4 锁脚底面中心平面 | `hp_bed_socket`（位于 GLB 根下 (0,0,0)） |
| `hp_front` | (0, 0.62, +2.50) | (0, −2.50, 0.62) | 安装板中心基准；安装板背面在本模块 y=+0.108 | `hp_front_socket` |

Blender→glTF 导出映射：`(x,y,z)_B → (x, z, −y)_glTF`；本模块与车辆同轴（车头 = Blender −Y = glTF +Z），在硬点处**单位旋转**直接挂载。货舱侧面 decal 朝 ±X；前接口面板朝 Blender −Y（车头向、glTF +Z）；后部把手/百叶/铰链朝 +Y（glTF −Z）；绞盘导绳器、品牌铭牌 decal、J 钩全部朝 Blender −Y（车头向）。

### 2.2 床板垫片（15 mm）与实测间隙

- T-8 货斗地板结构（`tools/blender/sol_truck.py:279-283`）：底板顶 z=1.034，密封条 +0.017 → 1.051，模压筋条中心 1.057、高 0.026 → **筋顶 z=1.070**；m4 建议的 hp_bed 高度 1.060 比筋顶低 10 mm，直接放会插筋。因此装机时在 hp_bed 上抬 **+0.015 m → 1.075**，4 个锁脚底面与筋顶留 **5.0 mm** 间隙（`fit_check.json.min_vertex_clearance_m.cargo_pod_to_truck = 0.005`，最近点 (−0.5355, 1.012, 1.075) 即锁脚底面）。建议 m4 回写 `hp_bed` T-8 高度为 1.07–1.075（见 §7）。
- 货舱在 T-8 货斗内的包络：y 0.928..2.044（货斗前隔板面 y≈0.829、尾门前缘 y≈2.055，`sol_truck.py:284,309` → 前端余量约 99 mm、尾端余量 11 mm）；x ±0.6985（货斗最窄内壁在 y≈1.69–1.73 处 x=0.714，`sol_truck.py:288-291` 侧板剖面向内收 → 余量约 15 mm）；顶部世界 z=1.9395（< T-8 2.0 上限与 ROOF 2.72）。
- 绞盘安装板背面世界 y=−2.392；T-8 车头最前外观件是进气格栅斜条 `sol_truck.py:236` 前缘 y=−2.3865（z 0.428..0.590），两者留 **5.5 mm**；`fit_check.json.min_vertex_clearance_m.winch_module_to_truck=0.0055`（最近点 (0.322, −2.392, 0.533) 为安装板背面）。安装板顶 z=0.62+0.105=0.725，低于前灯罩下沿 0.755（`sol_truck.py:232`）30 mm。
- 复现过程中的真实返工（记录在案）：初版货舱半长 0.694 m 撞前隔板+尾门（BVH 243 对相交），初版绞盘安装板 y=+0.118 撞格栅斜条（207 对）；把货舱半长收到 0.555 m、绞盘安装板收至 +0.108 后 **0 对相交**。`fit_t8.py` 每次构建都用 `BVHTree.FromPolygons` 做三角面重叠检测并写 JSON。
- 默认 `field_case`（T-8 自带的 2,228-tri 货箱，`rover.js:213-232` 由 `setCargo` 显隐）占据 `hp_bed`；装货舱 pod 时将其移出装机场景（等同运行时用货舱模块替换默认货箱），`fit_check.json.field_case_displaced=true`。

---

## 3. 做工细节（硬表面清单，非盒子占位）

### 3.1 货舱 pod（`build_cargo_pod.py`，2,440 tris）

- **壳体**：上下两段放样夹壳（lofted clamshell）——12 点截面桶体（4 站，端部 x 0.945 / z 0.955 收分）+ 14 点截面上盖（带肩部折面与微拱顶，4 站收分）；两段象牙色 `crew_paint` PBR；中间 12 点深色夹缝腰带（`crew_frame`，外凸 12 mm）真实分隔上下壳。
- **锁扣/挂点**：4 个角部锁脚（0.165×0.165×0.064 m，倒角）+ 4 个穿脚扭转锁销（六边形）+ 4 个黄色扁平锁杆；4 个过中心侧锁扣（镀锌底板 + 黄色扳手 + 6 边枢轴销），位于腰带两侧 y=±0.232。
- **加强结构**：2 条纵向滑橇梁 + 2 条横梁；4 个角部护铁（0.062×0.094×0.40 m）；4 条竖向加强筋（0.026×0.075×0.345 m）；2 条横向防擦轨；2 条顶盖防滑筋。
- **可读细节**：顶部检修盖（0.40×0.26 m）+ 4 颗六角螺栓 + 提手管；2 个焊接吊环；前接口面板（背板 + 2 个 10 边接口 + 2 个沉孔 + 青色 LED 条 + 黄色警示牌 + 4 颗螺栓）；后部 2 个镀锌把手（5 边扫掠）、3 条散热百叶、2 个铰链筒；左右各 1 张 0.50×0.15 m 丝印 decal（混合字体：`RED STARBASE · CARGO POD` / `增压货舱 · 限重 160 kg` / `MODULE C-2 · HP_BED · STORM ARMOR 0.85 · RSB-04`，左端黄黑斜纹警示块）。
- **材质**：`a4_crew_paint`（瓜白 0.62 m 场）、`a4_crew_frame`（深石墨 0.60 m）、`a4_tap_iron`（镀锌 0.40 m，metal 0.86）、`a4_drum_yellow`（安全黄 0.42 m）、`a4_emissive_led`（青色自发光 2.2）、`a4_decal`（共享 1024×256 RGBA alpha blend）。

### 3.2 绞盘模块（`build_winch_module.py`，2,354 tris；按 winch2 32 kN / 20 m 级语义）

- **缆绳卷筒**：Ø0.152×0.44 m 筒芯 + **9 环 12 边肋化绕绳放样**（8 圈凸起，半径 0.080↔0.091 交替，共 212 tris）+ 2 片 Ø0.260 m 象牙色法兰 + 2 个轮毂 + 8 颗法兰螺栓。
- **机架/挂点**：2 块侧颊板、2 个三角撑座、底滑板、**带 4 颗安装螺栓的尾安装板**（背面 y=+0.108）、顶拉杆。
- **驱动**：象牙色电机筒 Ø0.176×0.15 m + 4 片径向散热筋 + 深色端盖 + 接线盒 + 2 个电缆格兰 + 青色状态 LED；深色齿轮箱 + 象牙色圆形端盖 + 4 颗盖螺栓 + 黄色离合旋钮/钢杆。
- **导绳器**：象牙色 4 滚轮导绳框（2 侧颊 + 上下横梁 + 底座 + 2 根支撑臂），**4 个 Ø56 mm 钢滚轮**（2 竖轴 + 2 横轴，12 边）+ 4 个轴销六角头；顶部深色品牌横板 + 0.22×0.055 m decal。
- **缆绳与吊钩**：4 点 6 边扫掠钢缆 + 压接套 + 黄色卸扣块 + **8 点 J 形吊钩扫掠**（84 tris）+ 黄色防脱舌片。
- **decal 第二轮重做**：不透明近黑底板（RGB 8,10,13）+ 黄色 `WINCH W-2`（2× 92 px，自动适配）+ 暖白 `32 kN · 20 m`（2× 70 px）+ 黄色警示三角与分隔条；**英文-only、彻底无 CJK/豆腐块**；对比度 12.95 / 17.73（WCAG）。
- **材质**：与货舱**完全同名 6 材质**，共享同一张 decal 图集；若运行时按材质名合并两模块网格，总 draw = **6**（符合 `GDD-RigLab.md:783` 同材质合并 ≤6 draw/车）。

---

## 4. 构建与复现（命令、cwd、rc 与输出摘要）

所有命令在**本目录** `.ultramath/smy1jjz8j/m3/` 执行（Blender 相对路径 `../../../.scratch/blender/squashfs-root/AppRun`）。仓库 `tools/` 只被 import / sys.path 引用，未修改。

```bash
cd .ultramath/smy1jjz8j/m3
# 1) host 侧 PIL 锻造 decal 图集（混合字体 + 零缺字/安全区/重叠自检）
python3 forge_decals.py
# -> ATLAS .../tex/a4_decals.png (1024, 256) cargo_uv [0.0, 0.125, 0.625, 0.875] winch_uv [0.625, 0.3125, 1.0, 0.6875]
#    CARGO_AUTOFIT {... 'line1_px': 68, 'line2_cjk_px': 84, 'line2_latin_px': 78, 'line3_px': 34}
#    WINCH_AUTOFIT {... 'line1_px': 92, 'line2_px': 70}
#    GLYPH_MISSING [] []; OVERLAPS [] []; CHECKS_PASS True; A4_TEX_DONE

# 2) 两个模块无头构建（RSB_OUT 隔离，绝不写 public/assets）
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build_cargo_pod.py
# -> EXPORTED cargo_pod.glb 811864; CARGO_POD_MESHES 6 MATS 6; CARGO_POD_TRIS 2440;
#    CARGO_POD_BOUNDS [-0.6985,-0.562,0.0] [0.6985,0.554,0.8645]; CARGO_POD_DONE   (rc=0)
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build_winch_module.py
# -> EXPORTED winch_module.glb 817504; WINCH_MESHES 6 MATS 6; WINCH_TRIS 2354;
#    WINCH_BOUNDS [-0.486,-0.5561,-0.1692] [0.506,0.108,0.26]; WINCH_DONE        (rc=0)

# 3) 装到仓库真实 T-8 上并做 BVH 零穿插 + 导出装机示意 GLB
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python fit_t8.py
# -> FIT_T8_TRUCK runtime_tris 65472 audit_unique_tris 32720 field_case_tris 2228
#    FIT_OVERLAP 0 0 0 ; FIT_CLEARANCE 0.005 0.0055
#    FIT_T8_ASSEMBLED_TRIS 35286 runtime 70266 pass45k True ; EXPORTED a4_fit_t8.glb ; FIT_T8_DONE

# 4) 审计（仓库自身解析器 + budgets_3a.json prop_kit + A4 ≤2500 tris 闸门）
python3 audit_a4.py
# -> cargo_pod 2440 tris 3494 verts 6 prims 792.8 KB texRaw 5.53 MB res 1024 mats 6 PASS
#    winch_module 2354 tris 3684 verts 6 prims 798.3 KB texRaw 5.53 MB res 1024 mats 6 PASS
#    art_budget_check exit 0 ; SUMMARY assets=2 pass=2 fail=0
python3 ../../../docs/GDD-refs/m14/art_budget_check.py --budgets budgets_a4.json out/cargo_pod.glb out/winch_module.glb

# 5) 预览（见下方 preview_a4.py 取景说明）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python preview_a4.py -- \
  cargo_pod "$PWD/out/cargo_pod.glb" threeq right
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python preview_a4.py -- \
  winch_module "$PWD/out/winch_module.glb" threeq front
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python preview_a4.py -- \
  a4_fit_t8 "$PWD/out/a4_fit_t8.glb" threeq right back
python3 inspect_previews.py        # previews/preview_audit.json + inspect_log.txt
python3 decal_render_check.py      # tex/decal_render_check.json + tex/check_render_*_x4.png
```

**日志与确定性证据**：`out/logs/*.log` 全部 rc=0；`out/logs/hash_final.txt` 与 `out/logs/hash_repro.txt` 显示第二轮整改后两次独立构建 sha256 仍完全相同：
`cargo_pod 15dad8fed417bc47eb2504e315614a97d1b509bf0e09acdfc0ca0d0b663ff1a6`、`winch_module 3c39c4ef41148ff990e8051acde722c8d06eba59df5e55c37ea834b23c44c7ef`、`a4_fit_t8 a1b3911356474e59fae200c17372d0296ee6e7dc64c725fd8a6cdb68bc0dfdab`。

**预览取景说明（披露）**：`.scratch/blender/preview_cycles.py` 用 `dist = size × 1.9`、700×860 竖幅（sensor_fit AUTO 水平 FOV 27.4°），在干净单位变换 GLB 上会横向裁剪（实测 `diagnostics/official_preview_clipping/clipping.json`：`cargo_pod_threeq` 左右各触边 416/422 行、`winch_module_front` 100/77 行）。本目录 `preview_a4.py` 是官方脚本逐字拷贝，**唯一改动是 `dist = size * fd * 1.42`**；交付 7 张 PNG 全部 0 像素触边、`clip250_share=0`。官方原样输出保留在 `diagnostics/official_preview_clipping/`。

---

## 5. 预览逐张说明（700×860 PNG；尺寸/非空 + 亮度/颜色统计 + ASCII 亮度图检查）

`previews/preview_audit.json` 与 `previews/inspect_log.txt` 是客观读数；`clip250` 全部 0，0 像素触边。

| 文件 | 字节 | bbox (x0,y0,x1,y1) | 主体占比 | 象牙/黄/青像素% | 我看到的（像素统计 + ASCII 亮度图） |
| --- | ---: | --- | ---: | --- | --- |
| `cargo_pod_threeq.png` | 713,159 | 31,255,665,701 | 34.0% | 27.27 / 0.67 / 0.126 | 从 −X/−Y/上方 3/4：象牙放样夹壳上下两段与深色夹缝腰带清晰；正面接口面板 2 接口 + 青色 LED 条可辨（青色 0.126%）；−X 侧黄色锁扣扳手 2 个、深色竖向加强筋与角护铁、−X decal；顶部检修盖/提手/2 条防滑筋/2 个吊环。无裁剪。 |
| `cargo_pod_right.png` | 682,341 | 110,263,592,638 | 25.7% | 16.26 / 0.72 / 0 | 正 +X 侧：0.50×0.15 m decal 经投影裁切（[236,474,466,542]，230×68 px）放大核对——`RED STARBASE · CARGO POD`、`增压货舱 · 限重 160 kg`、规格行全部在界内且无重影；渲染内亮度 p5=49.4 / p50=172.2 / p95=178.9、暗墨（<80）占比 11.7%；上下壳、腰带、2 黄锁扣、2 加强筋、防擦轨、滑橇与锁脚齐全。 |
| `winch_module_threeq.png` | 660,104 | 70,316,518,580 | 12.2% | 3.83 / 0.45 / 0.016 | 从 −X/−Y 3/4：象牙导绳框 4 滚轮（2 竖 2 横）+ 顶部深色铭牌板（英文字样可见）；前方钢缆 + 黄色卸扣 + J 钩；后方象牙法兰 + 肋化绕绳卷筒；左侧齿轮箱象牙圆盖 + 黄色离合旋钮；深色底架/侧板/安装板收边。 |
| `winch_module_front.png` | 644,518 | 89,312,611,573 | 12.3% | 4.47 / 0.43 / 0.024 | 正 −Y 出绳方向：铭牌 decal 投影 [282,357,406,388]（124×31 px）放大后 `WINCH W-2` / `32 kN · 20 m` 与左侧警示三角逐字可辨（见 §5.1 ASCII），渲染亮度 p5=43.7 / p50=51.0 / p95=190.4、暗底占比 64.2%、亮字占比 24.0%；下方 4 滚轮导绳器、缆绳、黄色卸扣/J 钩；右（+X）象牙电机筒+散热筋，左齿轮箱；底架与安装板可见。 |
| `a4_fit_t8_threeq.png` | 662,889 | 132,311,560,574 | 12.4% | 4.66 / 0.05 / 0.002 | T-8 整车 3/4：车头保险杠前挂绞盘模块（象牙导绳框 + 黄钩可见），货斗上坐货舱 pod（象牙壳体高出斗沿、深色腰带/角护铁轮廓清楚），无穿模无浮空；车顶/车头/车轮轮廓连续。 |
| `a4_fit_t8_right.png` | 650,669 | 83,336,630,537 | 11.5% | 3.65 / 0.04 / 0.008 | 正 +X 侧视：车头在左、车尾在右；绞盘贴左端保险杠前（黄钩在下），货舱 pod 在右侧车斗内且不越尾门；4 轮、驾驶舱、货斗侧板可辨。 |
| `a4_fit_t8_back.png` | 626,971 | 214,336,484,554 | 7.7% | 2.84 / 0 / 0.11 | 正 +Y 尾视：货舱 pod 后立面占满货斗（2 镀锌把手、3 条散热百叶、2 个铰链筒、圆角护铁与腰带）；T-8 尾灯/扩散器与车顶轮廓在周围。 |

### 5.1 贴花字体/排版整改自检（第二轮评审退回项，已修复）

**问题根因（已核实）**：`/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf` 只含 CJK 字形，`·`、数字 `160`/`32`/`20`、拉丁 `kg`/`kN`/`m` 与 `A` 在该字体中全部落 `.notdef` 豆腐块（实测：Droid 的 `A` 与 U+E000 位图逐像素相同、ink=794 px）；第一版把整行交给 Droid 且标题 78 px 未自适应，导致 `CARGO P` 裁切与 `RSB-04` 叠字；绞盘旧版浅色字在灰底上对比度不足。

**修复做法（`forge_decals.py`，可复跑）**：
1. **按字符选择字体**：CJK/全角标点走 DroidSansFallbackFull；拉丁/数字/间隔号 `·` 走 DejaVuSansCondensed-Bold 或 DejaVuSansMono-Bold；逐字符以 `anchor='ls'` 共用基线绘制（`draw_mixed` / `fit_mixed`）。
2. **豆腐块门禁**：每个非空格字符渲染后与同字体的 U+E000 `.notdef` 位图比较，相同或 ink=0 即判缺字并 assert；本轮 `GLYPH_MISSING [] []`（0 缺字）。
3. **自动适配 + 安全边距 + 不重叠**：每行字号从上限逐 2 px 试排直到墨迹 bbox 落在 `max_right` 内；cargo 安全区 2×[36,32,1240,352]，winch 2×[16,12,752,180]；`inside()` 与两两 `overlap()` 断言通过（`overlaps=[]`, `inside_safe=true`）。去掉右上角独立 `RSB-04`，并入底部等宽规格行；最终布局（2× 画布坐标）：
   - cargo：标题 68 px bbox [176,53,1218,105]；中文混合行 84/78 px bbox [176,173,1092,259]；黄/黑斜纹块 [36,36,144,348]；横线 [176,294,1232,301]；规格行 34 px bbox [176,313,1162,346]。
   - winch：警示三角 [20,20,128,160]；黄分隔条 [136,26,142,166]；`WINCH W-2` 92 px bbox [160,19,717,90]；`32 kN · 20 m` 70 px bbox [160,104,631,159]。
4. **绞盘高对比重做**：整块 0.22×0.055 m decal 改为不透明近黑底板 RGB(8,10,13)，亮黄 `WINCH W-2` RGB(255,202,28) 与暖白 `32 kN · 20 m` RGB(246,242,232)，英文-only（无 CJK 风险）；WCAG 对比度 12.95 / 17.73；货舱标题墨色 vs 象牙底 10.34、正文 6.93。
5. **自检产物**（`tex/decal_selfcheck.json` 记录全部 bbox/字号/缺字/重叠/对比度）：
   - 放大图集裁图：`tex/check_cargo_decal_x3.png`（1920×576，叠在 crew_paint 均值底色 RGB 207,201,186 上）、`tex/check_winch_decal_x3.png`（1152×288）、`tex/check_atlas_x2.png`（2048×512，灰底显透明区）。
   - 预览内 decal 投影裁切 ×4 放大：`tex/check_render_cargo_decal_x4.png`（920×272）、`tex/check_render_winch_decal_x4.png`（496×124）。
   - 完整 ASCII 自检：`tex/decal_selfcheck_ascii.txt`（含图集与渲染 5 段）；以下贴出关键 3 段：

![cargo decal x3](tex/check_cargo_decal_x3.png)
![winch decal x3](tex/check_winch_decal_x3.png)

**自检 A：货舱第 2 行（CJK + 拉丁/数字混合）放大 ASCII**（取自 `tex/a4_cargo_decal.png` 最终 640×192 的 y84..132 / x84..560，叠象牙底色；150 列）：
```
###*###**##+*###***********#####*##*#########+*####+##################******++++*####*********########################################################
###=+#=====-=+##+=****+****###*==**-=+++*##*=-==##===#################==*-=-=+++-###+====-=++++*######*+=+#####*===+###+==+*######*-+#################
##+-=+-+=-+==+##=+###*-######*+-+*+-=+**=##*=++-+=+#+=+###############=++=#-=++=-###*====:====+#######*+-:*###=:=+**##=:+*--*#####*:=#*+*##*++*+*#####
###=*#=======+##=+*++=-+++#####=+**+===+*##=-==-*==+==*######+=*######=+*=*-===+=###*-===:===-+#########-:*##*::==-+##::##=:+#####*:-=-+##+:=+=:=#####
###=+*+=++++-*##=+###*-#++#####-**+=**=+###+==+-*=+*==#######*=*######=+*=+-+*-+=*##*-===:====*#########-:*###::*#-:*#-:*#=:+#####*:::-*##-:+#+:=#####
##++*#+-++++-*##-*###+-**+*####=**=+**=+###+++*-*=+***+###############=+**#=+*=-+###+====:====+#######+=::=+##+-==-=##+--=-=######*:=*--+#*--=-:=#####
######+=***+=##*+*+++++++++###+++*##**++*##+**+=#+++++*###############+*###+=+**++##+++++=+++++*#######*****####***#####***########*###**##+++=:+#####
###########################################################################################################################################+===*######
```
（可辨 `增压货舱 · 限重 160 kg`：CJK 为 Droid 真字形、`·`/`160`/`kg` 为 DejaVu 字形，无方框。）

**自检 B：绞盘 decal 整块（384×96 最终图，110 列，亮字/暗底）**：
```
                                                                                                              
          .        ..  :-:  :-:  :-: :-:  :--.  --   .:-==-. .--   :-:      --.  --.  --.      :-==-:         
         .*-       --  :#+ .*#*..*#: =#+  +##+..*#. :*#=--=: :#*.  +#=      =#= :##= :#*.      --:-*#-        
        .+#*:      =-  .*#:-*-#-:#+  =#+  +#+*=.*#. +#=      :##+==*#=      :#*.+*=*.=#=  ...     :**:        
        =#=**.     =-   -#+*+ +++#-  =#+  +#-:*+##. +#=      :##-:-*#=       +#=#-.*+*#. .+++:  .=*=.         
       -#+.-#+     =-   .*##: -##*.  =#+  +#- :###. :+#+--=: :#*.  +#=       -##*. +##+   ...  -*#+==:        
      :**-*==#-    =-    :--   --:   :-:  :-.  :--    :-=--. .--   :-:        --:  .--.        :-----:        
     .**:-#+.+#:   =-   :::.  .:::.     :-    .:.  :.            .:::   .::.                                  
     =#- :+= .**.  =-  .==*%: ===%*     *#.:: -%%-.%+            ==+%+ :#++#-    .::-:.-:                     
    -#+. -*=. -#+  =-   :+##.  .-#=     *%**- -@+#=%+     +=      .=#- +%..%*    -@++%*=%=                    
   :##****##***##= =-  .::+@- -##=:     *%**: -@--%@+     :.     =##-: =%--%=    -@-:%=.%+                    
   =++++++++++++++.=-  :===-. -+===     -=.-=.:=. -+:            =+==-  -==-     .=..=: =-                    
                   ..                                                                                         
```
**自检 C：渲染后 `winch_module_front.png` decal 投影 [282,357,406,388] 放大（110 列）**——`WINCH W-2` / `32 kN · 20 m` 在 Cycles 图内清晰可读，暗底/亮字对比保持（p5=43.7 → p95=190.4）：
```
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
:::::....:::......:::::-=-::-=-::-=-:-=-::-==:.:-=-:.::-===-::-=-..-=-:....:-=-.:-=-:.-=-:.....:-===-:........
:..::::.:-+=:.....:=+::=#*--*##-:*#+:=#*-:+##*-:*#=::+**++++::*#+::=#*:.....=**:-*#*-:*#+:.....-+++*#*:.......
::..:..:-*#*=:....:=+::-*#+=**#+=#*=:+#*-:+#*#*-*#=:=#*=:.::.:*#*==*##-.....:*#+=***+=**-.::::..:.:+#*:.......
::.....:+#***-:...:=+:.:+#***=***#+:.=#*-:+#*+***#=:+#*-.....-*#*++*##-......+#***=***#+::+**+:.:-+*+-........
:.....:=#*=+#*-...:=+:..-###+:=###=::+#*-:+#*-=*##=:-*#+====::*#+::=##-......-*##+-=###=.:----:-+**+==:.......
::...:-**+*+*#+:..:=+:..:=++-::+++-..=++::=++::=++-:::=++++=::++=..-++:......:+++-.-+++:.......-++++++-.......
:...:-+#+=#*+*#=:.:=+:.:----:.:---::..::--:::.:--:::::..:::....:::---:..:---:.:....................::.........
:...:+#*-=**-=**-.:=+:.:**##=:+**#*-:..:*#=:-:-##+=*#-..........:+**##-:*#*#+:...:----:--:....................
:..:=**=:=*+-:+#*::=+:.:-+##+:::=##-...:*%***-=%##*##-...:=+:....::=##-+%*=*%=...-##*##*#*-...................
:.:-*#**+*##*+*##+-=+:.:-=*%*:-*#*=:...:*%##=:=%#+#%#-...:==-...:-*#*=:+%*=*#=...-##=##=*#=...................
:.:+**************=++:.=****=:+****-...:+*++*==*+:+**:..........:+****-:+***=:...-*+-**-+*-...................
:.:::::::::::::::::--:.:::::..:::::.....:::::::::.:::............:::::...:::......::.::.::....................
:.............................................................................................................
```
**渲染级量化（`tex/decal_render_check.json`）**：cargo decal 投影区 p5=49.4 / p50=172.2 / p95=178.9、暗墨占比 11.7%、亮区 67.9%；winch decal 投影区 p5=43.7 / p50=51.0 / p95=190.4、暗底 64.2%、亮字 24.0%、分位对比 4.01。

---

## 6. 预算审计 before/after 与 m14 对照

### 6.1 before（`out/audit_a4_before.json`）

- `public/assets/sol_modules.glb` **不存在**；`public/assets/cargo_pod.glb`、`winch_module.glb` 不存在 → 之前只有文字规格，没有任何货舱/绞盘几何。
- 基线 `sol_truck.glb`：32,720 tris（m14 唯一网格口径）/ 1,447.0 KB；运行时 4 个轮子实例 11,660×4 + 壳体 18,832 = 65,472 tris（+被替换的 `field_case` 2,228）。
- m14 `per_asset_classes.prop_kit` 闸门（`docs/GDD-refs/m14/budgets_3a.json`）：maxTris 25,000 / maxVerts 30,000 / maxKB 3,072 / maxResPx 1,024 / maxMats 12 / maxImgMB 6.0。

### 6.2 after（`out/audit_a4_after.json`）

| 资产 | tris | verts | prims | KB | imgRawMB | maxRes | mats | A4 ≤2.5k 闸门 | m14 prop_kit | 结论 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| `cargo_pod.glb` | 2,440 | 3,494 | 6 | 792.8 | 5.526 | 1,024 | 6 | PASS（−60） | PASS | **PASS** |
| `winch_module.glb` | 2,354 | 3,684 | 6 | 798.3 | 5.526 | 1,024 | 6 | PASS（−146） | PASS | **PASS** |
| `a4_fit_t8.glb` | 35,286 | 59,602 | 31 | 2,351.4 | 5.526 | 1,024 | 27* | 示意非发货件 | 换装 45k 审计口径 **PASS** | 零穿插 |
| `sol_truck.glb`（对照） | 32,720 | — | — | 1,447.0 | — | — | 12 | — | — | — |

\* fit demo 中 Blender 二次导入给第二份模块材质加了 `.001` 后缀，仅预览用；发货 GLB 本身是 6 材质。

- 仓库 `art_budget_check.py --budgets budgets_a4.json` 原样输出（`out/art_budget_check_a4.txt`）：`cargo_pod a4_module 2440 2500 793 5.5 1024 6 PASS`；`winch_module a4_module 2354 2500 798 5.5 1024 6 PASS`；`SUMMARY assets=2 pass=2 fail=0 (exit 0)`。`budgets_a4.json` 除 tris 外所有阈值逐项取自 `budgets_3a.json.per_asset_classes.prop_kit`，tris 收紧为 A4 的 2,500。
- `audit_a4.py` 直接调用仓库 `glb_art_audit.asset_stub()` 与 `art_budget_check.glb_stats()` 并断言两者 tris/verts 一致。
- 换装后审计口径：32,720 − 2,228（field_case 移出）+ 2,440 + 2,354 = **35,286 ≤ 45,000 PASS**（`fit_check.json.tris.assembled_audit_pass_45k=true`；`a4_fit_t8.glb` 重新审计也是 35,286）。运行时含 4 个轮子实例的绘制三角形为 70,266，与 m14 审计口径不同，已单列。

---

## 7. 与旧资产/既有规格的差异、裁决与待回写事项

1. **旧资产**：A4 是新资产，仓库之前没有货舱/绞盘 GLB（连 `sol_modules.glb` 都没有）；“新旧差异”= 从 0 到 6 材质/4,794 tris 的两件真资产；T-8 默认 `field_case`（2,228 tris）在装货舱时被替换，换装净增 **2,566 审计 tris**。
2. **`hp_bed` 高度建议回写 m4**：T-8 床板筋顶 1.070（`sol_truck.py:280-283`），m4 表值 1.06 会插筋 10 mm；本报告用 +15 mm 垫片（间隙 5 mm）。建议把 `GDD-RigLab.md:769` 的 T-8 `hp_bed` y 改为 1.07–1.075，或在模块侧定义 15 mm 锁脚垫高。
3. **材质命名**：`GDD-RigLab.md:773` 建议模块材质用 `sol_*` 便于 `paintLayers` 染色；本交付用 `a4_*` 独立命名，避免与车辆平色材质同名冲突。映射表：`a4_crew_paint→ivory(body)`、`a4_crew_frame→graphite`、`a4_tap_iron→alloy`、`a4_drum_yellow→stripe`、`a4_decal/a4_emissive_led→不染色`。G0-b 整合成 `sol_modules.glb` 时统一改名即可（网格/UV 不需改）。
4. **draw 数**：单 GLB 6 材质=6 primitive（6 draw）；两模块材质名与 decal 图集完全共享，**按材质合并后总 6 draw/车**，满足 `GDD-RigLab.md:783`「同材质合并 ≤6 draw/车」；若引擎不合并、两 GLB 各自挂载则 12 draw。m14 `REPORT.md:642` 另一处写「draw +≤4」，本交付 +6（合并）/12（不合并），差 2 需协调者裁决；下探路径：并掉 `a4_emissive_led` 可到 5，再把 decal 烘进 `crew_paint` atlas 可到 4（牺牲 decal 独立分辨率）。
5. **`sol_modules.glb ≤1.5 MB`（`GDD-RigLab.md:782`）**：两模块各自内嵌同一套 13 张图（image payload 677,346 B），分开存放合计 811,864 + 817,504 = 1.63 MB；合并时图像只留一套，估算 ≈ 677,346 + (811,864−677,346) + (817,504−677,346) + JSON ≈ **0.97 MB ≤ 1.5 MB**；全部模块合计 4,794 tris ≪ 30k。
6. **T-8 三角面口径**：仓库 `glb_art_audit` 唯一网格计数 = 32,720（与 `GDD-RigLab.md:783` 引用一致）；运行时 4 个轮节点共享的 11,660-tri 轮网格会被画 4 次 → 65,472。换装后运行时 70,266；若技术预算按“提交的三角形”算，需在 m13/m14 统一口径（建议沿用 m14 唯一网格口径）。
7. **朝向**：车辆挂载模块按车辆轴系（Blender −Y=车头=glTF +Z）。若车库独立展台要求“正面”朝 Blender +Y（glTF −Z，`build_crate.py` 展示惯例），货舱/绞盘需绕 Z 转 180°，不影响硬点单位旋转挂载——请 m4/m10 确认展示台取景方向。

---

## 8. 未验证项 / 风险

- **未在 Three.js 0.169 / WebGL2 / Electron 45 运行时加载验证**（本 VM 无 node/npm/Chromium）；GLB 已通过 Blender 导出闭环 + 重新导入 + Cycles 渲染 + m14 解析器审计，但运行时 `GLTFLoader` 的 alpha blend 排序、材质名映射、`Box3`、draw call 合并未实测。
- **未做 LOD1**：A4 只要求 LOD0 ≤2.5k tris；LOD1 可按 0.3 比例另出（约 730/700 tris），未交付。
- **仅验证 T-8 装机**；RD-06（`hp_bed` (0,1.66,−0.60)，`GDD-RigLab.md:769`）宽 1.63 m、货舱基座仅 60 kg，本 160 kg 级 pod 宽度 1.397 m 很可能需要缩宽/短版变体；M-2/B-7 模型尚未存在（R-15 另立），只按 m4 §8.3 通用公式核对过 `hp_bed (0, H_body−0.1, −0.30L)`、`hp_front (0,0.55,+L/2+0.05)` 语义一致，未做网格碰撞。
- **只做了一个货舱尺寸档**（约 cargo2 160 kg 级外观）；cargo1/cargo3 三尺寸变体未建。绞盘对应 winch2 语义（32 kN / 20 m）；winch1/winch3 双鼓变体未建。
- **未接入涂装/尘膜**：`a4_*` 材质未接入 `rover.js` 的 `layers` 染色/积尘（`src/vehicle/rover.js:246-262`），需整合时按 §7.3 映射表接。
- **预览检查方式**：PNG 尺寸/非空、主体占比/颜色统计、decal 投影区亮度分位 + 放大 ASCII + 放大裁图 PNG（§5.1）均已核对；本环境无 GUI，最终审美仍建议人工过一眼 `previews/*.png` 与 `tex/check_*.png`。
- **未改仓库**：`public/assets` 保持原 54 个文件不变；所有交付只写在 `.ultramath/smy1jjz8j/m3/`。

---

## 9. 文件清单（本目录）

```
REPORT.md                 本报告
forge_decals.py           贴图图集锻造（PIL, host；混合字体/零缺字/安全区/重叠/对比度自检 + 放大裁图）
decal_render_check.py     在 Cycles 预览里投影 decal、量化亮度对比并输出 ×4 裁图
a4kit.py                  共享建模辅助（rsbkit 包装/材质/合并/数值 UV decal/放样）
build_cargo_pod.py        Blender 无头构建货舱 pod              -> out/cargo_pod.glb
build_winch_module.py     Blender 无头构建绞盘模块              -> out/winch_module.glb
fit_t8.py                 T-8 装机 + BVH 零穿插 + 装机示意       -> out/a4_fit_t8.glb, out/fit_check.json
audit_a4.py               m14 等价审计 + before/after JSON      -> out/audit_a4*.json, out/art_budget_check_a4.txt
budgets_a4.json           art_budget_check 用 A4 闸门（prop_kit + 2500 tris）
preview_a4.py             官方 preview_cycles.py 拷贝，仅 dist×1.42（见 §4）
inspect_previews.py       预览尺寸/主体/过曝/颜色/ASCII 检查     -> previews/preview_audit.json, inspect_log.txt
tex/                      a4_decals.png (1024×256 图集), a4_cargo_decal.png, a4_winch_decal.png, manifest_a4.json,
                          decal_selfcheck.json, decal_render_check.json, decal_selfcheck_ascii.txt,
                          check_cargo_decal_x3.png, check_winch_decal_x3.png, check_atlas_x2.png,
                          check_render_cargo_decal_x4.png, check_render_winch_decal_x4.png
out/                      cargo_pod.glb, winch_module.glb, a4_fit_t8.glb,
                          audit_a4_before.json / audit_a4_after.json / audit_a4.json, fit_check.json,
                          art_budget_check_a4.txt, logs/{forge_decals,build_cargo_pod,build_winch_module,fit_t8,audit_a4,decal_render_check}.log,
                          logs/{hash_before,hash_repro,hash_final}.txt
previews/                 cargo_pod_threeq.png, cargo_pod_right.png, winch_module_threeq.png, winch_module_front.png,
                          a4_fit_t8_threeq.png, a4_fit_t8_right.png, a4_fit_t8_back.png, preview_audit.json, inspect_log.txt
diagnostics/official_preview_clipping/  官方 preview_cycles.py 1.9× 取景裁剪实测证据（3 PNG + clipping.json）
```

**最短验收路径**：`python3 forge_decals.py && python3 audit_a4.py && python3 decal_render_check.py`（贴花自检 + 审计全复现）；重建两模块用 §4 的 Blender 命令（约 1 s/件）；`out/fit_check.json` 的零穿插与 35,286/45k 为最终结论。
