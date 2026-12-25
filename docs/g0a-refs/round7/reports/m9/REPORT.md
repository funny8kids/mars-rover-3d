# WP-m9 交付报告 · `mega_refinery.glb` 炼厂烟囱森林（RED STARBASE 第七轮）

**结论：完成并通过全部门禁 —— `out/mega_refinery.glb` 23,448 tris / 28,963 verts / 1,143.5 KB / 9 材质 / 1 张 512² 贴图；art_budget PASS、three_load ok:true、visual_audit：inv=0 deg=0 nm=0 bnd=0 floating=0 copl=0（inter=9 全部为厂区基座与 9 个结构节点的基础嵌入）；两次重建 sha256 一致。**

## 1. 产物路径

| 类别 | 路径（相对仓库根） |
|---|---|
| 成品 GLB | `.ultramath/smy2g33zh/m9/out/mega_refinery.glb` |
| 构建统计 JSON | `.ultramath/smy2g33zh/m9/out/mega_refinery_build.json` |
| 构建脚本（可重跑） | `.ultramath/smy2g33zh/m9/scripts/build.sh`（→ `make_windows_tex.py` + `build_refinery.py`） |
| 夜间预览脚本 | `.ultramath/smy2g33zh/m9/scripts/preview_night.py` |
| 自检脚本 | `.ultramath/smy2g33zh/m9/scripts/selfcheck.py`（17 项 PASS） |
| 审计数据 | `.ultramath/smy2g33zh/m9/audits/{audit_mega_refinery.json, budget.txt, three_load.json, visual_audit.log, selfcheck.txt, determinism.txt, build_final.log, windows_tex_512.png}` |
| 预览（标准 3 张 700×860） | `.ultramath/smy2g33zh/m9/previews/mega_refinery_{front,threeq,low34}.png` |
| 预览（夜景 4 张 960×600） | `.ultramath/smy2g33zh/m9/previews/mega_refinery_night_{front,threeq,aerial,player}.png` |

未改动 `public/assets`、`src`、`docs`、`tools`、`index.html`、`.scratch/latest` 及任何他人目录；全部写入仅在本目录。未执行 git commit/push。

## 2. 预算与审计（prop_kit 上限：25000 tris / 30000 verts / 3072 KB / 12 材质 / 贴图 ≤1024px、≤6MB）

| 指标 | 实测 | 上限 | 判定 |
|---|---:|---:|---|
| tris | **23,448** | 25,000 | PASS |
| verts（GLB POSITION accessor 口径） | **28,963** | 30,000 | PASS |
| 字节 / KB | 1,170,944 B / **1,143.5 KB** | 3,072 KB | PASS |
| 材质数 | **9**（≤10 约定） | 12 | PASS |
| 贴图 | 1 张 PNG 512×512（58.7 KB），raw RGBA 1.049 MB | ≤1024px / ≤6 MB | PASS |
| GLB 扩展 | `KHR_materials_emissive_strength`（唯一） | — | — |
| 节点数 | 10（9 必需 + `refinery_base`） | — | — |

`art_budget_check.py`（`audits/budget.txt`）：`mega_refinery prop_kit 23448 25000 1144 1.0 512 9 PASS`，exit 0。
`three_load_check.mjs`（`audits/three_load.json`）：`ok:true, meshes:63, tris:23448, verts:28963, nodeCount:10`，three r169；bbox（three Y-up）`[-170,-30,-130] .. [170,267.8,130]`；材料 `side=FrontSide`，`emissiveIntensity` 读到 5 / 4.5 / 6 / 2.6，`mega_windows.emissiveMap=true`。
`visual_audit.py`（`audits/audit_mega_refinery.json`）：`obj=10 tris=23448 bnd=0 nm=0 deg=0 inv=0 inconsistent=0 loose_verts=0 loose_edges=0 float=0 enclosed=0 copl=0 copl_area=0.0 inter=9 gap=456 right=11088 sharp=12276 axis=0.68 comps=468 z=[-30.000,267.800]`。
- `inter=9`：全部是 `refinery_base ↔ {stack_1..4, cooling_a/b, furnace, pipe_rack_1/2}` 的基础/管廊墩/风管与厂区基座或结构本体的有意嵌入；**结构节点之间互不相交（0 对）**。
- `gap=456`（非门槛项）：audit 的 loose-gap 是「分量表面采样点到最近他件表面距离 ≤0.68m 且 >0」的统计；本件全部 468 个分量要么落地（minz≤0.51）要么嵌入父体（n_floating=0），没有真实悬空件。若追求 gap=0 只能让顶点严格共面（会触发 nm/copl），故保持现状。
- `copl=0`：设计时刻意做了「深度阶梯」（门洞：墙/腰带 −0.55/面板 −0.95/横栅 −1.35/竖栅 −1.8/门柱 −2.2/门楣 −2.7；基础底部 −0.85/−1.35/−1.8… 错层 ≥0.35m），所有平行面投影重叠间距均 >0.272m（audit 对本件 copl_tol=size×0.0008=0.272m）。

## 3. 逐节点几何（Blender Z-up，转 glTF 后 y=z_blender；原点 = 厂区底心，地面 z=0，埋深 −30m）

| 节点 | tris / verts | 内容 |
|---|---:|---|
| `stack_1` | 2,196 / 2,560 | 位置 (−126,−72)，高 **110m**，底径 12.0m→顶径 7.2m；20 段锥形塔身；3 层检修平台（34/68/102m，平台盘+栏杆带，16 段）；爬梯+6 道弧形护笼；3 根随锥度上升的侧管束+6 个抱箍；暗/锈环箍 2 道；上部+底部 neon_amber 环带；neon_red 航标（桅杆至 H+7.8m） |
| `stack_2` | 2,452 / 2,860 | 位置 (−138,30)，高 **160m**，底径 13.6m→顶径 8.0m；4 层平台（38/76/114/152m）；其余同上 |
| `stack_3` | 3,092 / 3,628 | 位置 (−88,88)，高 **210m**，底径 15.2m→顶径 8.8m；5 层平台（40..200m）；**neon_amber 火炬冠**：外扩冠环+发光环+6 个火舌锥+中心火柱；冠缘桅杆+neon_red 灯 |
| `stack_4` | 3,348 / 3,934 | 位置 (−32,98)，高 **260m**，底径 18.0m→顶径 10.0m；6 层平台（40..240m）；火炬冠同 stack_3（第 2 座） |
| `cooling_a` | 3,404 / 3,653 | 中心 (58,72)，高 **90m** 双曲线冷却塔：r(z)=21+(13/54²)(z−54)²；底径 68m、喉径 42m@z54、顶径 53.6m；**44 段**外壳（壁厚 1.5m，内外壁封闭实体）；顶内缘/顶环/外挑檐口 neon_cyan；顶内壁上部 18m neon_cyan 光带；12 条随曲面竖向肋（6 环剖面）；2 道环梁（28 段）；16 根斜撑；底部 neon_amber 环带；r=37.2m 基础盘 |
| `cooling_b` | 3,404 / 3,650 | 中心 (122,16)，同 cooling_a |
| `furnace` | 928 / 1,592 | 中心 (−25,−55)：68×48 基础盘；主体 **60×40m** 切角 3m（z −2.1..22）；裙座 62×42→60.5×40.5（至 5.2m）；二级体块 50×30→44×25（20.4..30.2m）；三级 32×18→25×13（28.6..34.2m）；屋顶机组 14×8（至 36.6m）；2 根屋面排风筒；15 根壁柱（长边 10 + 短边 5）；四面 **neon_amber 窗缝** 两排（8.0–9.1 / 15.6–16.5m，由壁柱分割）；**炉门格栅**：15.6×10.8m 发光炉口 + 6 竖 2 横 mega_dark 栅条 + 钢门柱/门楣；东侧控制附楼 16.5×20.5×11.75m（正面/东面两条 **mega_windows** 12×4m 亮窗带、挑檐、天线+neon_red 灯）；北墙 3 根汇管（12 段） |
| `pipe_rack_1` | 1,188 / 1,936 | 起点 (−100,−92)，沿 X 长 **120m**：11 榀门式刚架（每 12m，高 16.5m，8 点 U 形截面挤出，柱脚 −0.45m）；每榀 2 层托梁（z=10.2/13.9m，宽 8.1m、厚 1.5m）；**3 层管束共 11 根 121.8m 管**（12 段，r 0.45–0.75：4+4+3，材质 rust/steel/trim/hull 交替）；5 开间×2 侧斜撑；基础盘 |
| `pipe_rack_2` | 1,188 / 1,936 | 起点 (34,−86)，沿 Y 长 120m，结构同上 |
| `refinery_base` | 2,248 / 3,214 | **340×260m 切角 26m 厂区基座**（z −30..0，mega_dark）+ 1.3m 周界围堰；3 条抬高道路；6 块设备基础盘；2 座立式储罐（r 8.2/7.2，h 13.5/12.0，锥顶+放空管）；1 座 r8.6 球形罐（6 腿）；控制楼 24×14×8.4（两条 mega_windows 16×4 / 10×4 亮窗带、挑檐、天线+neon_red 灯）；2 台静电除尘器（阶梯方锥体+料斗+4 腿+出口箱+排风筒）；3 条单元间风管；地埋/落地管网 13 条（炉→管廊 1×2、炉→管廊 2×2、管廊 2→冷却塔 a、北侧 170m 长输管+stack_4 接驳、stack_2↔3、stack_3↔4、stack_1↔2 102.7m、stack_4→冷却塔 a、ESP1→管廊 1 高位干管+支柱），20 个落地管墩（z −2.7 起） |

材质用量（tris/verts）：mega_steel 9336/13488、mega_hull 3116/2548、mega_dark 3032/3575、mega_trim 2832/3304、neon_amber 2348/2768、mega_rust 1416/1744、neon_cyan 1056/1104、neon_red 264/336、mega_windows 48/96。

共享材质（严格按调色板名/值，单面；自发光 Base 近黑 + Principled Emission + Strength）：
`mega_dark (0.015,0.016,0.022) m.35 r.55`；`mega_steel (0.075,0.085,0.11) m.85 r.32`；`mega_hull (0.16,0.17,0.20) m.25 r.68`；`mega_rust (0.21,0.10,0.055) m.40 r.80`；`mega_trim (0.30,0.32,0.36) m.70 r.40`；`neon_cyan (0.05,0.92,1.0)×5`；`neon_amber (1.0,0.42,0.05)×4.5`；`neon_red (1.0,0.05,0.03)×6`；`mega_windows` Base (0.006,0.007,0.010)、emissiveMap=自生成 512² PNG（8×8 窗格 = 16m 平铺，2m/格，青/琥珀/品红/白 + 约 23% 暗窗）、Strength 2.6。全部带 `KHR_materials_emissive_strength`；无 doubleSided。

## 4. 确定性

- 构建：`bash .ultramath/smy2g33zh/m9/scripts/build.sh`（`PYTHONHASHSEED=0`；仅 `python3+PIL` 生成贴图 + Blender 5.2.6 `--background --python` 建 GLB，无外部输入）。
- 连续两次构建：GLB sha256 `63ba0b20050d89ca9bea7e79343ba1b583d8756d54c54841880681cc0522119c` 完全一致；`windows_tex.png` sha256 `9f8005d9118d0ada0bacc60b0d62c26fa8f84d0e7b8314d5403bf6f2fe8f65f8` 一致；`mega_refinery_build.json` 逐字节一致（`audits/determinism.txt`）。
- 几何全部由解析公式/固定参数生成（无随机数）；贴图用固定种子 `random.Random(2077000 + r*97 + c*53)`。

## 5. 校验命令（本次实际执行）

```bash
# 预算
python3 docs/GDD-refs/m14/art_budget_check.py --repo . .ultramath/smy2g33zh/m9/out/mega_refinery.glb   # PASS, exit 0
# three.js 装载
.scratch/node/bin/node .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs .ultramath/smy2g33zh/m9/out/mega_refinery.glb  # ok:true
# 几何审计
PYTHONHASHSEED=0 RSB_REPO=$PWD RSB_DATA_DIR=$PWD/.ultramath/smy2g33zh/m9/audits RSB_ASSET_DIR=$PWD/.ultramath/smy2g33zh/m9/out \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_refinery
# 标准预览（3 视角）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/.ultramath/smy2g33zh/m9/previews \
  .scratch/blender/squashfs-root/AppRun --background --python .scratch/blender/preview_cycles.py -- mega_refinery $PWD/.ultramath/smy2g33zh/m9/out/mega_refinery.glb threeq front low34
# 夜景预览（4 视角，深靛青世界+冷青月光+品红补光，含 3m 眼高 player 视角）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/.ultramath/smy2g33zh/m9/previews \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy2g33zh/m9/scripts/preview_night.py -- out/mega_refinery.glb front threeq aerial player
# 汇总自检（预算/调色板/节点/审计/扩展/单面）
python3 .ultramath/smy2g33zh/m9/scripts/selfcheck.py   # SELFCHECK PASS checks=17
```

## 6. 集成注意点（给 m15/m16/协调者）

1. **整件摆放**：10 个节点均为布局烘焙坐标（对象位置 (0,0,0)，无平移/旋转/缩放），原点 = 厂区底心，地面 y=0，基础埋深 −30m；整体 bbox（three Y-up）`x∈[−170,170], y∈[−30,267.8], z∈[−130,130]`。按 m15 计划 `mega_refinery(520,0,160) ry=atan2(-x,-z)` 放即可；**Blender −Y 侧（炉门格栅/控制附楼正面）导出后是 glTF +Z**，经该 ry 后正对坑心。
2. **节点名**：根节点 10 个 = `stack_1..4, cooling_a, cooling_b, furnace, pipe_rack_1, pipe_rack_2, refinery_base`（three 中根 children 同名 Group，每个 Group 下按材质拆成 `<node>_<i>` 网格）；无嵌套层级。
3. **与 m13 航标对齐**：烟囱塔身顶严格为 110/160/210/260m，neon_red 航标灯顶在本地 H+7.3~7.8m；航标灯位置（Blender 站点坐标 → glTF 本地 x,z）：stack_1 (−126, 72) H110、stack_2 (−138, −30) H160、stack_3 (−88, −88) H210、stack_4 (−32, −98) H260（glTF 本地 = Blender (x, −y)）。m13 缺省锚点 (520,160) y110–260 与四塔高度一致（水平误差 ≤15m，可忽略；若需精确可从 `out/mega_refinery_build.json` 或上表换算）。
4. **材质联动**：`neon_amber` 同时用于火炬冠、炉体窗缝、烟囱/冷却塔底环（可作为「炼厂琥珀脉冲」统一调 `emissiveIntensity`）；`neon_cyan` 只用于冷却塔顶环/顶内壁；`neon_red` 只用于 6 个航标灯（4 烟囱顶 + 炉体附楼天线 + 控制楼天线，6 个 primitive）。`mega_windows` 需 `RepeatWrapping`（sampler 默认 REPEAT），UV 每 16m 重复；贴图已内嵌 GLB。
5. **阴影/雾**：按 m15 约定 traverse 设 `castShadow=false, receiveShadow=false`（厂区 340×260m 大平板若投影会遮挡坑内光照）；全部材质为实心面，`fog=true` 正常受雾；不要对 `refinery_base` 做 Y 偏移（埋深已含）。
6. **性能**：63 primitives / 10 nodes（每节点 5–8 个 primitive）；three 会按材质拆成 63 个 Mesh（合计 23,448 tris）；本件为单次摆放布局件，如协调者需要压 draw call，可在加载后按节点合并同材质或接受 63 draws（m16 预算内）。
7. **碰撞**：无碰撞体，整件位于 r≥300m 外，不进入可行驶区。

## 7. 遗留与说明

- 冷却塔顶径实测 53.6m（标称 54m；由底 68m / 喉 42m@54m 的严格双曲线拟合得出，误差 0.8%）。
- 烟囱塔身为 20 段（底半径 6–9m 的细长件，多边形偏差 ≤0.17m）；平台环/护栏/环箍 16 段；冷却塔主轮廓 44 段（≥40 要求）、环梁 28 段、底盘 32 段；小管全部 12 段。
- 本件未使用 mega_glass / neon_magenta / neon_white / mega_ads（m9 规格只要求红/琥珀/青，控制材质数 9 ≤10）。
- GLB 内无动画/无 LOD；霓虹闪烁、探照灯、光轨由 m12/m13 运行时叠加。
- 预览图：标准 3 张用于看几何；夜景 4 张用于看霓虹（其中 `*_night_player.png` 为坑内 3m 眼高朝南望向炼厂的 24mm 广角模拟）。`audits/windows_tex_512.png` 为 mega_windows 自发光贴图原件。
- 无阻塞项。

STATUS: READY
