# A8 车辆 hero：M-2 驮运车（sol_mule）精工建模 + 载货机构功能验证

> 方向 d16 / 成员 m10 / 工作包 A8（功能化载货机构演示口径）
> 结论：**已实建并导出 `sol_mule.glb`（LOD0）与 `sol_mule_lod1.glb`，m14 车辆预算闸 3/3 PASS；吊臂 FK 与 GLB 节点世界坐标残差 0.0000 m；6 个 `wheelpivot`、9 个槽位锚点、7 个 §8.3 硬点、3 只货舱 pod 全部对表 m4；6 张 700×860 Cycles 预览均非空、主体不裁切（`PREVIEW_CHECK PASS`）。**仓库 `src/ public/ docs/ tools/` 未改动。

## 0. 交付物清单（均在本目录 `.ultramath/smy1jjz8j/m10/` 下）

| 路径 | 内容 | 关键数字 |
|---|---|---|
| `out/sol_mule.glb` | 主资产 LOD0（吊臂收拢行车姿态 + 3 货舱满载） | 1,170,196 B（1.143 MB）/ 25,732 mesh-def tris / **40,916 instanced tris** / 13 材质 / 0 贴图 / bbox 2.832×2.299×5.395 m（glTF，宽×高×长） |
| `out/sol_mule_lod1.glb` | LOD1（collapse decimate，m14 目标 12.6k） | 676,500 B / **12,593 tris** / 24,230 verts / 13 材质 / bbox 2.832×2.302×5.396 m |
| `out/sol_mule_deployed.glb` | 吊臂展开工作姿态（36° / −58° / 缆 0.55 m） | 1,170,228 B / 25,732 mesh-def / 40,916 instanced tris / bbox 2.832×3.195×5.469 m |
| `out/sol_mule_build.json`、`out/sol_mule_deployed_build.json` | 构建统计 + 节点/硬点/姿态参数 | 由构建脚本写出 |
| `build_sol_mule.py` | Blender 无头程序化建模脚本（约 28 KB） | `PYTHONHASHSEED=0 RSB_OUT=$PWD/out ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sol_mule.py [-- --deployed]` |
| `make_mule_lod1.py` | 从 LOD0 生成 LOD1（逐 mesh Decimate，保留节点/硬点） | 目标 12,600 tris，实测 12,593 |
| `preview_mule_wide.py` | 3/4 宽幅预览（复用 `.scratch/blender/preview_cycles.py` 的 Cycles 布光/采样/分辨率，仅改相机距与焦距防裁切） | 另 3 个视角直接用仓库 `preview_cycles.py` |
| `previews/sol_mule_{front,back,top}.png` | 仓库 `preview_cycles.py` 渲染 | 700×860，24 samples，Cycles CPU |
| `previews/sol_mule_{threeq,rear34}.png`、`sol_mule_deployed_threeq.png` | 宽幅 3/4 / 后 3/4 / 展开姿态预览 | 700×860，24 samples，Cycles CPU |
| `audit_mule.py` → `audit/sol_mule_before.json`、`audit/sol_mule_after.json` | 等价 m14 审计（before=新增资产/无旧件；after=3 个 GLB）+ 实例加权 tri/vert、世界 bbox、节点契约 | 解析器与 m14 数字交叉验证：sol_truck 32,720、sol_rover 58,456（与 `docs/GDD-refs/m14/REPORT.md` 一致） |
| `audit/budgets_mule.json` + `audit/art_budget_check_after.txt` | 仓库 `art_budget_check.py` 原样运行（仅把新文件名 `sol_mule*` 加入 vehicle 类的 filename regex，限额原样取自 m14/budgets_3a.json） | `SUMMARY assets=3 pass=3 fail=0 (exit 0)` |
| `audit/repo_art_audit_before.txt`、`audit/repo_art_audit_before.json` | `glb_art_audit.py` 全仓基线快照（before） | 仓库只读 |
| `mule_contract.py` → `golden/m2_mule_contract.json` | m4 spec 对表 + 几何/槽位/吊臂 FK/载重轴荷黄金 JSON | `CHECKS PASS fails=0` |
| `check_previews.py` → `audit/preview_check.json` | 6 张 PNG 尺寸/非空/主体 bbox/裁切/色彩校验 | `PREVIEW_CHECK PASS` |
| `audit/build_log.txt`、`audit/preview_log.txt`、`audit/audit_stdout.txt`、`audit/contract_stdout.txt` | 构建/渲染/审计/契约命令输出留痕 | — |

## 1. 与 m4 spec 的精确对账（源：`docs/GDD-refs/m4/riglab-data.json` → `vehicles.m2`）

| 项 | m4 值 | 模型实测 / 实现 | 判定 |
|---|---|---|---|
| model | `sol_mule` | `out/sol_mule.glb`（文件名与 m4 `model` 一致） | ✅ |
| 六轮 / wheelbase 3.20 / track 2.30 | wheels=6，轴距 3.20，轮距 2.30 | `wheelpivot_0..5` 世界坐标（glTF x,y,z）：(±1.15, 0.54, ±1.60 / 0)，前轴 z=+1.60、中轴 0、后轴 −1.60；前轮距后轮 3.20、左右 2.30 | ✅ 精确相等（0.0 误差） |
| 三围 2.20×5.4×2.10 | dims [2.2, 5.4, 2.1] | 车身设计宽 2.20（驾驶室/货斗箱体 ±1.10，含边梁 2.205）；GLB 外包 bbox（含轮毂/轮罩）**2.832 × 2.2994 × 5.395 m**；最高点含天线 2.2994 ≤ 2.30；车轮最低点 −0.001 m（触地 z=0） | ✅（宽度口径见 §7 说明） |
| 最高点（含天线）≤2.3 | 2.3 m | 2.2994 m（天线顶，构建后 GLB 实测） | ✅ |
| 货舱基座 420 kg + 3 货舱槽 | `cargoBase=420`，`slotCaps.cargo=3` | 3 只 `cargo_pod_0/1/2`（共享一份 1,412-tri mesh，座于货斗 y=0.64/1.42/2.20、z=1.395）；3 只 `hp_slot_cargo0/1/2` | ✅ |
| 9 槽 | `slotCaps` 合计 = 9 | 9 个 `hp_slot_*` 空节点：tyre / susp / batt / light / winch / cargo0 / cargo1 / cargo2 / cabin | ✅ |
| §8.3 通用硬点 7 个 | hp_roof/front/rear/bed/sideL/sideR/dock | 同名 7 个空节点（坐标见 `golden/m2_mule_contract.json`） | ✅ |
| 涂装层材质名 | `sol_ivory/orange/cell/alloy/graphite/tyre/stripe/glass` 等 | 全部 13 个材质均以 `sol_` 开头：`sol_ivory, sol_orange, sol_cell, sol_alloy, sol_graphite, sol_tyre, sol_stripe, sol_glass, sol_case, sol_seal, sol_lamp, sol_brake, sol_nav`（脚本另定义了 `sol_link` 但本资产未使用，不算入 13） | ✅ |
| RigSpec（top 25 / accel 12.2 / boost 11.0 / yaw 1.02 / slide .55 / grip .95 / bodyR 1.48 / spineHalf 1.6 / mass 430 / cdA 3.1 / springK 42 / springC 8.5 / curbMass 430） | 见 `riglab-data.json` spec | `mule_contract.py` 逐字段断言全部相等（车辆物理执行不在本包，未改 `physics.js`） | ✅ 资产侧对表 |
| 目标 tris | m14：LOD0 42,000 / LOD1 12,600；车辆类 ≤45,000 | mesh-def tris 25,732、实例加权 40,916（≤42,000 且 ≤45,000）；LOD1 12,593 | ✅ |

**9 槽位空节点（glTF 世界坐标）**：
`hp_slot_tyre [1.15,0.54,1.60]`、`hp_slot_susp [0.88,0.68,−0.80]`、`hp_slot_batt [0,0.78,0]`、`hp_slot_light [0,2.11,1.30]`、`hp_slot_winch [0,0.64,2.64]`、`hp_slot_cargo0 [0,1.13,−0.64]`、`hp_slot_cargo1 [0,1.13,−1.42]`、`hp_slot_cargo2 [0,1.13,−2.20]`、`hp_slot_cabin [0,1.30,1.68]`。

## 2. 建模做工（不做“盒子堆”）

- **坐标系/原点**：米制，Blender Z-up，−Y 为车头（glTF 导出后 +Z 为车头；`hp_front` 在 glTF +Z=2.70、`hp_rear` 在 −Z=2.70 验证方向）；原点在底面中心，轮胎触地 z=0。
- **六轮 3 轴底盘**：3 根贯通轴管 + 差速器壳 + 6 根外露减震筒（orange）+ 6 个摆臂/拖曳臂 + 双片钢板弹簧（前/后）+ 贯通梯形大梁 + 6 道横梁 + 滑橇护板 + 轴间设备箱（4 只，带橙色条与锁扣）+ 后挡泥板。
- **车轮（共享 `M2_wheel`，6 个 `wheelpivot_i` 各挂一份）**：半径 0.54 m 胎体、20 边胎壁、橙色 beadlock 圈、6 辐轮辋、橙色轮毂 + 6 颗轮毂螺栓 + 6 颗 beadlock 螺栓、10 组双半块人字胎纹（每轮 20 个花纹块）+ 5 个肩部花纹块。单轮 2,460 tris 左右，6 实例合计 14,760 tris 级别（实测总实例 40,916）。
- **平头驾驶室**：倾斜前风挡（双片 + 中柱 + 雨刮）、A/B/C 柱、车门窗 + 后侧窗、门缝、门把手、两级登车踏板 + 支架、西海岸双杆后视镜（壳体 + 后向玻璃 + 橙色示廓）、车顶盖板 + 5 条加强筋、车顶灯排（4 只矩形灯 + 2 只琥珀信标）、双天线、后窗、腰线橙色饰条、5 道格栅 + 中央橙色徽标、两只带金属护笼的头灯 + 琥珀角标、前保险杠 + 下护杠 + 前滑橇、**前置绞盘（卷筒 + 侧板 + 橙色端盖 + 双导绳滚轮）**、两只橙色拖钩、保险杠雾灯。
- **货斗**：驾驶室后挡板（4 加强筋 + 顶横梁 + 2 只后向作业灯）、3.17 m 货台板 + 18 道防滑筋 + 2 根底纵梁、左右可翻边梁（底梁 + 顶轨 + 橙色腰线 + 5 根立柱 + 螺栓 + 4 个 D 形捆扎点 + 2 个侧标志灯）、尾门（6 条竖筋 + 橙色饰带 + 用 `sol_stripe` 几何拼出的 **M2** 字样 + 两侧尾灯/倒车灯）、后保险杠（9 道橙/黑斜纹警示条 + 拖钩座 + 牵引销 + 两侧踏角）+ 后挡泥板。
- **6 个轮拱**：每个由 8 段 4 点截面放样成真实弧形轮罩（非贴片），顶部橙色示廓块。
- **折臂式液压吊机（层级真实可动）**：底板 + 8 颗地脚螺栓 → 回转支承/齿圈 → `crane_turret` → `crane_boom_pivot`（立柱、机壳、橙色侧板、配重、液压马达、绞盘卷筒、耳板、销轴、随姿态联动的液压缸体 + 活塞杆）→ `crane_jib_pivot`（变截面大臂 + 橙色侧板 + 加强耳板 + 销轴；两节伸缩小臂 + 橙色箍 + 滑轮/耳板）→ `crane_hook`（缆绳 + 橙色滑轮块 + 吊钩 + 防脱舌）。节点父子关系：`crane_turret → crane_boom_pivot → crane_jib_pivot → crane_hook`，网格对象 `M2_crane_turret/boom/jib/hook` 分别挂在其下（`audit_mule.py` 的 `crane_chain_ok=true`）。
- **货舱 pod × 3**：主箱体（倒角）、顶盖 + 3 条压筋、4 角金属护角 + 橙色角标、侧面橙色警示条 + 提手、前后锁扣、标签板、2 条底部滑撬、顶部阀件；每只 1,412 tris。
- **材质**：13 个 Principled PBR 纯参数材质（无贴图，与现有 `sol_truck`/`sol_rover` 的 flat-PBR 做法一致）。

### 2.1 与旧资产（sol_truck / sol_rover）的差异

| 维度 | 新 M-2 `sol_mule` | 旧 T-8 `sol_truck` | 旧 RD-06 `sol_rover` |
|---|---|---|---|
| 定位 | 6×6 重载驮运车 + 折臂吊机 + 3 货舱 | 4 轮电动皮卡 + 单 removable field case | 6 轮探测车 |
| 尺寸（车身 m） | 2.20 × 5.40 × 2.10（bbox 2.832×2.299×5.395） | 2.03 × 4.90 × 1.91（GLB bbox 2.573×1.936×4.87） | 1.63 × 2.95 × 1.94（GLB bbox 2.706×2.686×3.173） |
| 轮/轴 | 6 轮 / 3 轴（y=±1.60, 0；track 2.30；轮心 z=0.54） | 4 轮 / 2 轴（y=±1.49；track 1.94；轮心 z=0.46） | 6 轮 / 3 轴（y=±1.13, 0；track 2.156；轮心 z=0.46） |
| 独有机构 | `crane_turret→crane_boom_pivot→crane_jib_pivot→crane_hook` 折臂吊机；3 只可拆 `cargo_pod_0..2`；9 槽 + 7 硬点空节点；LOD1 | 无吊机/无 LOD1；`field_case` 1 只；无槽位/硬点空节点 | 无吊机/无 LOD1；`sensor_pan` |
| m14 网格定义 tris | 25,732（实例加权 40,916） | 32,720（实例加权 67,700） | 58,456（实例加权 94,596） |
| GLB 体积 / 材质 | 1.14 MB / 13 材质 / 0 贴图 | 1.48 MB / 15 材质 / 0 贴图 | 2.54 MB / 13 材质 / 0 贴图 |
| LOD1 | 有：12,593 tris / 660 KB | 无 | 无 |

> 旧资产数值来自同一解析器对 `public/assets/*.glb` 的复算（`audit/sol_mule_before.json` 与 `audit_mule.py` 的 crosscheck；与 m14 REPORT 的 32,720 / 58,456 一致）。

## 3. 吊臂运动学 / 包络 / 载重验证（`mule_contract.py`，CHECKS PASS）

**FK 模型**（Blender y,z 平面）：`P1=(−0.02,1.72)`；`P2 = P1 + Rz(θ1)·(L1,0.22)`，`P3 = P2 + L2·(cos(θ1+φ), sin(θ1+φ))`，`L1=2.00 m, L2=1.30 m`。与导出的 GLB 节点世界坐标逐项比较（转换 glTF→Blender）：

| 姿态 | θ1 / φ / 缆长 | jib pivot（glTF） | hook（glTF） | 与 FK 残差 | 钩底离地 |
|---|---|---|---|---|---|
| 收拢行车（主 GLB） | 0° / 170° / 0.02 m | [0, 1.940, −1.980] | [0, 2.1657, −0.6997] | **0.0 m** | 1.7857 m（货舱顶 1.735 m，净空 **0.0507 m**） |
| 展开作业（deployed GLB） | 36° / −58° / 0.55 m | [0, 3.0736, −1.4687] | [0, 2.5866, −2.6741] | **0.0 m** | 1.6766 m > 0.30 m |

- **行车包络**：主 GLB bbox 2.832×2.2994×5.395 m → 高 ≤2.30（含天线）、长 ≤5.40、轮胎触地 −0.001 m；吊机收拢不超天线高度。
- **作业包络扫描**（θ1∈[12°,48°]、φ∈[−58°,0°]、缆 0.55 m）：钩底最低 0.5059 m > 0.30；最大后伸 **3.162 m**（θ1=12°, φ=0°）；最大钩高 4.320 m（θ1=48°, φ=0°）。
- **控制器禁区**：θ1=0° 且 φ=−85° → 钩底 −0.265 m（撞地）；θ1=0°, φ=−58° → −0.073 m。已写入黄金 JSON `forbidden_kinematics_ground_strike`，运行时必须限制 θ1≥12°（或更高）且 φ≥−58°。
- **满载轴荷（静力，等刚度 k=42 假设）**：整备 430 kg（质心 y=0）+ 3×140 kg 货舱（y=0.64/1.42/2.20 m，后置）→ 总 850 kg，质心后移 y=+0.702 m。前轴 96.96 kgf（11.41%，单轮 48.48）、中轴 283.33 kgf（33.33%）、后轴 469.71 kgf（55.26%，单轮 234.85）——三轴全部受正压，无翘头；质心高 1.069 m，静态侧翻角 47.1°。

## 4. 预算审计（before / after）

**仓库闸门**（`python3 docs/GDD-refs/m14/art_budget_check.py --repo ../../../ --budgets audit/budgets_mule.json out/sol_mule.glb out/sol_mule_lod1.glb out/sol_mule_deployed.glb`，输出已存 `audit/art_budget_check_after.txt`）：

```
asset                 class            tris   limit     KB  texMB   res mats  verdict
sol_mule              vehicle         25732   45000   1143    0.0     0   13  PASS
sol_mule_lod1         vehicle         12593   45000    661    0.0     0   13  PASS
sol_mule_deployed     vehicle         25732   45000   1143    0.0     0   13  PASS
SUMMARY assets=3 pass=3 fail=0  (exit 0)
```

- **Before**：`public/assets/sol_mule.glb` 不存在（`audit/sol_mule_before.json` 记录 exists=false）；同口径参考件：`sol_truck` 32,720 tris / 1.48 MB（本解析器复算一致）、`sol_rover` 58,456 tris（一致）。
- **After / 自审（`audit/sol_mule_after.json`）**：
  - LOD0：25,732 mesh-def tris（m14 口径，`≤42,000` 目标/`≤45,000` 闸门）；**实例加权 40,916 tris**（6 轮 + 3 货舱多实例，仍 ≤42,000/45,000）；mesh-def verts 41,100（≤55,000）；实例加权 verts 65,784（见 §7 风险）；bytes 1,170,196（1,143 KB ≤4096）；materials 13 ≤16；images 0 / texMB 0（≤6）。
  - LOD1：12,593 tris（目标 12,600）、24,230 verts、676,500 B（660.6 KB）、13 材质，PASS。
  - Deployed 变体：25,732/40,916 tris、1,142.8 KB，PASS。
- **实例加权说明**：m14 的 `art_budget_check.py` / `glb_art_audit.py` 按“网格定义”累计 tri（共享 mesh 只算一次），本报告额外给出实例加权 tri 以证明即使按 GPU 实际绘制也不超 42k/45k；唯一的超限项是按实例重复的 verts（65,784 > 55,000），但网格定义 verts 41,100 PASS，且 6 个轮子共享同一 `M2_wheel` mesh，引擎可共用顶点缓冲。

## 5. 预览逐条说明（均由 `.scratch/blender/preview_cycles.py` 或同参数宽幅脚本渲染，Cycles CPU 24 samples，700×860）

| 文件 | 字节 | 主体占比 | 主体 bbox（px） | 裁切 | 看到的要点 |
|---|---:|---:|---|---|---|
| `previews/sol_mule_threeq.png` | 713,487 | 0.1735 | [111,312,639,643] | 否 | 前左 3/4 整车：平头驾驶室（前风挡、A 柱、后视镜、车顶灯排）在左，货斗 + 3 只捆扎货舱在右，折臂吊机收拢在货斗上方，橙色腰线/轮拱示廓、前/中/后轮拱与轮胎清晰，整轮廓完整无裁切 |
| `previews/sol_mule_rear34.png` | 728,557 | 0.1750 | [103,303,640,657] | 否 | 后右 3/4：尾门（M2 几何字样 + 橙色饰带）、后保险杠橙黑警示斜纹、尾灯/倒车灯、3 只货舱尾部锁扣与滑撬、货斗边梁立柱、后轮与挡泥板，右上可见收拢吊臂/小臂折回段 |
| `previews/sol_mule_front.png` | 646,824 | 0.1856 | [109,267,591,646] | 否 | 正前：大面积倾斜前风挡 + 中柱 + 雨刮、车顶 4 灯排 + 2 琥珀信标、五道格栅 + 橙色徽标、左右带护笼头灯 + 琥珀角标、前保险杠/下护杠/雾灯、中央绞盘卷筒 + 橙色端盖 + 双导绳滚轮 + 两只橙色拖钩、左右前轮与轮拱 |
| `previews/sol_mule_back.png` | 647,136 | 0.1881 | [108,269,590,648] | 否 | 正后：尾门 + 橙色横带 + 竖筋、左右尾灯组（红/白）、后保险杠 9 道橙黑斜纹 + 拖钩座/牵引销、后轮 + 橙色条挡泥板；车顶天线/吊机顶部在轮廓上缘 |
| `previews/sol_mule_top.png` | 708,996 | 0.3696 | [149,68,550,816] | 否 | 俯视：驾驶室顶盖 5 条筋 + 灯排 + 双天线；货斗 18 道防滑筋 + 3 只货舱（顶盖压筋、护角、锁扣、橙色警示条）；收拢的吊机大臂/小臂沿车长压在前段货舱上方；左右 6 个弧形轮拱与轮胎外凸可见 |
| `previews/sol_mule_deployed_threeq.png` | 723,902 | 0.1775 | [118,262,635,690] | 否 | 展开工作姿态（`sol_mule_deployed.glb`）：吊机大臂抬起 36°、小臂折角 −58°，滑轮/吊钩与缆绳悬在后段货舱上方；与收拢图相比车高明显升高（bbox 高 3.195 m），驾驶室/货斗/六轮仍完整可辨 |

- 6 张全部 **700×860**、文件 646–729 KB、主体占画面 17.4%–37.0%、主体边界均未触碰画幅（`clipped=false`）；`check_previews.py` 输出 `PREVIEW_CHECK PASS`，明细见 `audit/preview_check.json`。

## 6. 复跑命令（cwd = `.ultramath/smy1jjz8j/m10/`）

```bash
# 1) 重建 GLB（stowed 主件 / deployed 工作姿态 / LOD1）
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sol_mule.py
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sol_mule.py -- --deployed
PYTHONHASHSEED=0 RSB_OUT="$PWD/out" ../../../.scratch/blender/squashfs-root/AppRun --background --python make_mule_lod1.py

# 2) 审计（等价 m14 + 仓库原脚本）
python3 audit_mule.py
python3 ../../../docs/GDD-refs/m14/glb_art_audit.py --repo ../../../ --json audit/repo_art_audit_before.json
python3 ../../../docs/GDD-refs/m14/art_budget_check.py --repo ../../../ --budgets audit/budgets_mule.json "$PWD/out/sol_mule.glb" "$PWD/out/sol_mule_lod1.glb" "$PWD/out/sol_mule_deployed.glb"

# 3) 契约/运动学/载荷黄金 JSON 与预览校验
python3 mule_contract.py      # CHECKS PASS fails=0 → golden/m2_mule_contract.json
python3 check_previews.py     # PREVIEW_CHECK PASS → audit/preview_check.json

# 4) 预览（仓库 preview_cycles.py 三视角 + 宽幅 3/4 补充）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python ../../../.scratch/blender/preview_cycles.py -- sol_mule "$PWD/out/sol_mule.glb" front back top
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python preview_mule_wide.py -- "$PWD/out/sol_mule.glb" sol_mule threeq rear34
PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$PWD/previews" ../../../.scratch/blender/squashfs-root/AppRun --background --python preview_mule_wide.py -- "$PWD/out/sol_mule_deployed.glb" sol_mule_deployed threeq
```

关键输出摘要（完整留痕见 `audit/*.txt`）：
- 构建：`MULE_STATS tris_mesh_defs=25732 tris_instanced=40916 verts_defs=13748 verts_inst=21976 mats=13 bbox=[2.832, 5.395, 2.295]`；`LOD1 after_inst_tris 12593`。
- 仓库闸：`SUMMARY assets=3 pass=3 fail=0 (exit 0)`。
- 契约：`CHECKS PASS fails=0`；FK 残差 `{'stowed_jib':0.0,'stowed_hook':0.0,'deployed_jib':0.0,'deployed_hook':0.0}`。
- 预览：`PREVIEW_CHECK PASS`。

## 7. 未验证项 / 风险 / 口径说明

1. **未在 Three.js/浏览器运行时加载**：本机无 node/Chromium；未改 `src/`。节点命名按 `src/vehicle/rover.js:204` 的 `wheelpivot_i` 与 `src/world/assets.js:338 findByName` 递归查找契约产出（6 个 `wheelpivot_0..5` + 硬点空节点），并在 GLB 解析中验证父链与精确坐标；但“装进游戏实际渲染”未验证。
2. **宽度口径**：m4 表 `dims` 的 2.20 m 是车身宽（驾驶室/货斗 ±1.10），不含外凸轮毂/轮罩；GLB 外包 bbox 宽 2.832 m（含轮毂）。这与现有 `sol_truck` 一致：m4 表 2.03 m，而其 GLB 实测 bbox 2.573 m（`audit/sol_mule_before.json` 的参考件数据可复核）。
3. **实例加权 verts**：m14 闸门的 `maxVerts=55,000` 按网格定义计为 41,100 PASS；按 6 轮 + 3 货舱实例重复计为 65,784。由于 6 个轮子共享同一 `M2_wheel` mesh（1 个 mesh、6 个节点），引擎可共用顶点缓冲；若目标平台按每实例展开顶点，需在 LOD 切换/合批时注意（LOD1 实例 verts 24,230 PASS）。
4. **LOD1 高度 2.3017 m**：Decimate 后包围盒比 LOD0 高 1.7 mm（顶点插值导致），对远距 LOD 无实质影响；LOD0 严格 2.2994 m ≤2.30。
5. **展开变体超出行车包络**：`sol_mule_deployed.glb` 高 3.195 m、长 5.469 m 为吊装作业姿态，仅供机构/包络演示；行车请用 `sol_mule.glb`（2.299 m / 5.395 m）。
6. **未导出 GLB 动画 clip**：导出设 `export_animations=False`；吊机以真实父子空节点 + 静态收拢/展开两份 GLB + Python FK 黄金表交付。运行时如需动画，可直接绕 `crane_boom_pivot`(X)、`crane_jib_pivot`(X)、`crane_hook`(X) 旋转；液压缸按每帧姿态重算或改为约束驱动（本包未实现实时 IK/油缸跟随）。
7. **吊机控制器下限**：θ1 < 12° 且 φ < −25° 的构型会把吊钩压入地面（已列 `forbidden_kinematics_ground_strike`）；运行时需限制，否则穿地。
8. **材质/贴图**：沿用现有车辆 flat-PBR 材质（13 个 `sol_*`），未使用 rsbtex 贴图；预算允许 ≤6 MB 纹理但本资产 0 贴图，GLB 1.14 MB 里几乎全是几何；若 1.0 要求车体做旧贴图，需另行走纹理路线（不改变本包几何/预算结论）。
9. **轴荷模型假设**：等刚度线性弹簧 + 货舱均分 420 kg（每舱 140 kg）+ 整备质心 y=0/z=0.75 m 的静力计算，不是多体动力学；用于验证满载不翘头与 9 槽布置合理。真实驾驶动力学由 m4/B4 的 `physics.js` RigSpec 负责。
10. **仓库文件**：本包全部写入仅在 `.ultramath/smy1jjz8j/m10/`；未动 `src/ public/ docs/ tools/`（未覆盖 `public/assets/*.glb`）。
