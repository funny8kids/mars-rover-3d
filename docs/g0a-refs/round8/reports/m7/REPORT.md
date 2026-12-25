# m7 · `mega_flagship.glb` — 母舰「利维坦」+ 护卫艇（Round 8 / 天穹围城）

Round 8 / swarm `smy2ic203` / member **m7**。产物：`out/mega_flagship.glb`（2 节点：420 m 母舰
`mothership_a` + 62 m 护卫艇 `escort_a`），全部由确定性 Blender 脚本生成，自检/审计/预览见下。
**STATUS: READY**。

---

## 1. 产物路径

| 路径 | 说明 |
|---|---|
| `out/mega_flagship.glb` | **交付 GLB**：1,187,512 bytes = **1159.7 KB**，2 节点，20,416 tris，11 材质，2 贴图 |
| `out/tex/tex_ads_1024.png` | `mega_ads` 图集 1024×1024（2 列×4 行 = 8 张 512×256 广告卡；与 R7 `mega_airships` 同一生成器，sha 前缀 `e370fe4e…`） |
| `out/tex/tex_windows_512.png` | `mega_windows` 平铺窗格 512×512（8×8；sha 前缀 `7d533f1a…`，同 R7 m7） |
| `scripts/airkit.py` | 建模工具库（R7 m7 基线 + 新增 `neon_amber` 槽位 → 11 材质；超椭圆 `Profile`、环放样、`hull_fin`、`ring_band`、`ads_panel`、`window_strip` 等） |
| `scripts/make_textures.py` | 两张自发光贴图的确定性生成器（PIL，固定种子/字体） |
| `scripts/build_flagship.py` | **主构建脚本**：生成 2 节点并导出 GLB（Blender 5.x / bpy + bmesh，无外部依赖） |
| `scripts/preview_flagship.py` | 夜景预览脚本（母舰 4 视角 / 护卫艇 2 视角 / 编队 / 7 张局部特写） |
| `scripts/selftest_glb.py` | GLB 结构/尺寸/材质/预算/审计 自检（→ `audits/selftest.txt`，RESULT PASS） |
| `scripts/glb_summary.py` | 逐节点 tris/verts/prims/材质/局部包围盒 → `audits/glb_summary.json` |
| `scripts/run_checks.sh` | 一键：build → art_budget → three_load → visual_audit → selftest → glb_summary |
| `scripts/run_previews.sh` | 预览重跑（带 OOM 重试；4 核共享机器上 Blender/Cycles 偶发被杀） |
| `audits/art_budget.txt` | art_budget_check（prop_kit）**PASS** |
| `audits/three_load_check.json` | three.js GLTFLoader 冒烟 **ok:true**（21 mesh primitives / 20,416 tris / 2 nodes） |
| `audits/audit_mega_flagship.json` | visual_audit 全量 JSON（硬指标全 0） |
| `audits/glb_summary.json` | 逐节点统计 |
| `audits/selftest.txt` | 34 项自检全 PASS（RESULT PASS） |
| `audits/sha256_build.txt` / `sha256_rerun.txt` | 两次独立构建 sha256 完全一致 `c266981e…eafce1d` |
| `previews/*.png` | 16 张：规范 2 视角 (`mega_flagship_threeq/front`) + 夜景 14 张（见 §6） |

复现（在 repo 根目录）：

```bash
PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m7/scripts/make_textures.py
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
    --python .ultramath/smy2ic203/m7/scripts/build_flagship.py
bash .ultramath/smy2ic203/m7/scripts/run_checks.sh      # build+预算+three_load+audit+selftest
bash .ultramath/smy2ic203/m7/scripts/run_previews.sh all # 规范 2 视角 + 夜景 14 张
```

---

## 2. 节点与规格（GLB 实测，`audits/glb_summary.json`）

| 节点名 | 角色 | tris | verts(GLB) | prims | 局部包围盒（glTF x,y,z；m） | 尺寸 X×Y×Z（m） | 节点 translation（套件摆位） |
|---|---|---:|---:|---:|---|---|---|
| `mothership_a` | 420 m 母舰「利维坦」 | **17,924** | 17,669 | 11 | x ±77.6, y ±77.6, z ±210.0 | 155.2 × 155.2 × **420.0** | (0, 0, 0) |
| `escort_a` | 62 m 护卫艇 | **2,492** | 2,379 | 10 | x ±10.89, y −4.85…+6.62, z ±31.0 | 21.8 × 11.5 × **62.0** | (95, 0, 0) |
| **合计** | | **20,416** | 20,048 | 21 | 整体 bbox x −77.6…105.89, y ±77.6, z ±210 | | |

- **约定（重要）**：GLB **Y-up**；每个节点 **+Z = 艇首**、+Y 向上；**节点原点 = 艇身（主放样体）中心**
  （x=z=0，y 为放样体轴线高度；`escort_a` 的 y 包围盒因背脊/腹舱略偏 −4.85…+6.62，轴线仍为 y=0）。
  GLB 内 `escort_a` 的 translation (95,0,0) 只是“零件摆开”的展示位（两者不相交），
  **协调者取件后把 translation 清零即可**：mesh 局部坐标本身围绕节点原点建模。
- `mothership_a` 主船体放样：**32 段**超椭圆（指数 2.25，rxs 1.0 / rzs 0.93）、29 站位，
  最大 **Ø108 m**（y=0 处 r=54）；含 8 尾翼/4 前掠鸭翼后全展 155.2 m。
- 每个节点 = 1 个 glTF mesh（多 primitive，按材质分）；`getObjectByName('mothership_a')`
  得到同名 Group（子 Mesh `mothership_a`、`mothership_a_1`…）。

---

## 3. 设计说明（“精致、宏大、有层次”落点）

### `mothership_a` — 420 m 母舰「利维坦」（17,924 tris，逐段账本）

| 分段 | tris | 内容 |
|---|---:|---|
| 主船体放样 | 1,852 | 29 站位 × 32 段超椭圆（2.25），钝首/长尾，最大 Ø108 m |
| 装甲环箍 ×6 | 2,304 | 6 道 32 段倒角装甲箍（mega_trim/mega_steel 交替，外凸 1.5–2.0 m，y −150/−108/−55/0/+62/+122） |
| 背脊/光带/桅杆 | 732 | 16 站位梯形脊梁（埋深 1.6 m）；y −76…+136 **neon_cyan 顶光带**；8 个 trim 设备箱；2 个 mega_glass 传感穹；前/后天线桅 + 横桁 + 红航标 |
| 舰桥塔 + 玻璃穹 | 872 | 3 层退台舰桥（30×40→16.5×19，顶高 ~68 m）；塔顶 **24 段 × 7 环 mega_glass 玻璃穹**（r 9.5，沿 y 1.15 拉长）+ 24 段 trim 穹座环 + 16 段青环；4 面 mega_windows 舰桥窗带；前伸传感臂 + 红航标；2 个侧面玻璃传感器 |
| 侧舷窗带/霓虹 | 996 | 上甲板窗带（z 11.4–20.6，两舷，右舷绕开副屏）、高甲板窗带（z 28–31.6）、首部舱窗带、下甲板窗带（z −21.4…−14.6）；品红腰线（绕开 3 屏分段）、青色低位线、琥珀饰线 |
| mega_ads 巨幕 ×3 | 756 | 弧面贴合船体（外凸 1.4 m、内嵌 1.0 m 闭壳）：**右舷主屏 72×34 m `RED STARBASE`、左舷主屏 72×34 m `ARCO`、右舷副屏 60×24 m `2077`**（11×6 / 10×6 网格贴合曲率） |
| 腹舱窗带/霓虹 | 1,340 | 主腹舱（超椭圆 3.0，24 段×12 站位，宽 32 m、下凸 16 m）两舷：上窗带 2.4 m、下窗带 1.65 m、cyan 腰线、amber 饰线（均按“距舱底绝对偏移”布置，错位站位避免共面） |
| 腹下双吊舱 | 904 | 2 条 16 段长吊舱（r 7.2 m，y −108…+110，半埋入腹舱）：外侧 mega_windows 窗带 + 低位 cyan 灯线 |
| 龙骨脊 + 灯排 | 312 | 中央 trim 龙骨脊（y ±138）；底部 **cyan 连续灯带** + **14 颗 neon_white 龙骨灯**（每 19 m） |
| 首部机库口 | 96 | 30×18×13 m 机库舱体 + 26×9 m **mega_windows 亮门芯**（外凸 0.7 m）+ 青/品红霓虹门框 + 2 条琥珀引导条 |
| 侧机库口 ×4 | 240 | 两舷各 2 个 44×8 m mega_windows 舱门 + 青/品红霓虹门框（灯条外凸 1.1–1.9 m） |
| 引擎舱 ×6 + 挂架 | 4,512 | **6 座巨型引擎舱**（20 段放样，r 9.6 m，y 136→207，位于方位 22.5°/67.5°/112.5°/157.5°/202.5°/337.5°，径向 R=44 m）：**20 段 cyan 尾环** + **琥珀焰芯**（y 203→209.6）+ trim 箍带 + 白航灯；每舱 2 片后掠挂架刀翼（埋入船体/伸入引擎） |
| 尾翼 ×8 | 832 | 45° 均布 8 片后掠尾翼（4 主翼尖 r 76 m + 4 斜翼尖 r 70 m，根埋入船体）；每翼一片**霓虹边条翼**（主翼青 / 斜翼品红，翼尖外露 1.6 m）+ **翼尖 neon_red 航标**（r 2.0） |
| 后部工程塔 | 384 | 第二轮廓峰（y 60，顶高 ~67 m）：2 层退台 + mega_glass 穹（r 4.2）+ trim 穹座环 + 2 面侧窗 + 2 颗红航标 |
| 侧舷传感荚舱 ×6 | 480 | 两舷各 3 个菱形装甲荚舱（外凸 5.2 m）+ mega_glass 透镜球（r 2.4） |
| 首部环箍/颏脊/传感眼 | 628 | 首部 trim 倒角环箍（y −201…−189.5，32 段）+ 4 颗玻璃传感眼 + 首底 trim 颏脊（y −206…−156，接机库舱） |
| 前掠鸭翼 ×4 | 272 | 2 上 2 下小鸭翼（外露 ~6 m，根埋入）+ 4 颗 neon_red 翼尖灯 |
| 背脊雷达盘 ×2 | 160 | y −154 / +110 两个 14 段截锥雷达盘 |
| 屏幕 trim 导轨 ×6 | 216 | 3 块巨幕上下沿的贴体 trim 弧形导轨（外凸 1.55 m） |
| 机库门竖肋 ×3 | 36 | 首部机库亮门 3 根 trim 分隔肋（读作 4 扇门） |

**层次**：首部环箍/传感眼 → 舰桥塔+玻璃穹（前峰 ~76 m）→ 背脊光带+雷达盘+后部工程塔（后峰 ~67 m）→
6 道装甲环箍（ circumferential 分层）→ 3 层窗带/腰线（纵向分层）→ 腹舱/双吊舱/龙骨（下三层）→
6 引擎+8 尾翼+4 鸭翼（尾部星芒轮廓）。侧舷 3 块巨幕 + 6 荚舱破开大平面，避免“低质拼接”。

### `escort_a` — 62 m 护卫艇（2,492 tris）

- 流线主艇体：15 站位 × 20 段超椭圆（2.5，rz 0.62 压扁，最大 12.8 × 7.9 m，长 62 m）。
- 背脊 + cyan 光条（y −20…+20）；14 段 × 5 环 **mega_glass 水滴座舱泡**（沿 y 2 倍拉长）+ trim 舱框环。
- 两舷 mega_windows 舱窗带 + 品红腰线 + 青色腹线。
- **双引擎舱**（x=±5.6，r 2.3 m，y 8→28，16 段）：**cyan 尾环**（14 段）+ **琥珀焰芯**（y 27.4→31）+ 白航灯 + 红航标。
- 2 片后掠翼（翼尖外露 cyan 霓虹边条）+ 4 颗红翼尖灯；2 上反 V 尾 + 2 下腹鳍（4 颗红航标）。
- 腹部传感器舱 + cyan 龙骨灯带；鼻灯（白）+ 背脊红信标。

---

## 4. 共享材质与贴图（11 种，全部来自 R7 调色板，无自创）

| # | 材质 | 用途 | 参数 |
|---|---|---|---|
| 0 | `mega_hull` | 主船体/吊舱/护卫艇壳体 | (0.16,0.17,0.20) m .25 r .68 |
| 1 | `mega_steel` | 结构/环箍/引擎/尾翼/腹舱 | (0.075,0.085,0.11) m .85 r .32 |
| 2 | `mega_trim` | 环箍/导轨/龙骨/穹座/雷达盘/门肋 | (0.30,0.32,0.36) m .70 r .40 |
| 3 | `mega_glass` | 舰桥玻璃穹/传感穹/荚舱透镜/座舱 | (0.01,0.02,0.045) m .10 r .12 |
| 4 | `mega_windows` | 全部窗带/机库亮门（emissiveMap 512²，强 2.6） | base 近黑 + tex_windows_512 |
| 5 | `mega_ads` | 3 块巨幕（emissiveMap 1024²，强 3.5） | base 近黑 + tex_ads_1024 |
| 6 | `neon_cyan` | 背脊光带/尾环/腹线/龙骨/机库框/边条 | (0.05,0.92,1.0) × 5.0 |
| 7 | `neon_magenta` | 腰线/斜翼边条/机库框 | (1.0,0.08,0.62) × 5.0 |
| 8 | `neon_amber` | 焰芯/腹舱饰线/机库引导条 | (1.0,0.42,0.05) × 4.5 |
| 9 | `neon_red` | 尾翼/鸭翼/桅顶/翼尖航标 | (1.0,0.05,0.03) × 6.0 |
| 10 | `neon_white` | 龙骨灯排/航灯 | (0.85,0.95,1.0) × 4.0 |

- 自发光走 Principled Emission Color + Emission Strength → GLB 带 `KHR_materials_emissive_strength`、base 近黑。
- 所有材质 `use_backface_culling=True` → `doubleSided=false`（逐 primitive 全闭壳，无 sheet 依赖）。
- **贴图预算**：1024² + 512² = 1,310,720 px × 4 = **5.00 MiB（5.24 MB）≤ 6 MB**；≤1024 px ✓；贴图与 R7 m7 逐字节相同
 （`mega_ads`/`mega_windows` 可与 R7 `mega_airships` 共签名合批）。
- 未使用 `mega_dark`/`mega_rust`（WP 未要求，材质数保持 11 ≤ 12）。

---

## 5. 自检结果（全部通过）

### 5.1 art_budget_check（prop_kit）
`mega_flagship  prop_kit  20416 ≤ 25000 tris · 1160 ≤ 3072 KB · texMB 5.2 ≤ 6 · res 1024 ≤ 1024 · mats 11 ≤ 12 → PASS`（`audits/art_budget.txt`）。
子帽：`mothership_a` 17,924 ≤ 22,000 ✓；合计 20,416 ≤ 25,000 ✓。

### 5.2 three_load_check（`.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs`）
`ok: true` · meshes(primitives) 21 · tris 20,416 · verts 20,048 · nodeCount 2 · 11 材质全在调色板内 · bbox min [−77.6,−77.6,−210] max [105.89,77.6,210]。

### 5.3 visual_audit（`.ultramath/smy28e0d8/m2/scripts/visual_audit.py`）
| 指标 | 结果 |
|---|---|
| boundary_edges / nonmanifold_edges / inconsistent_edges | **0 / 0 / 0** |
| degenerate_faces / loose_verts / loose_edges | **0 / 0 / 0** |
| inverted_closed_shells | **0** |
| n_floating / n_enclosed / n_intersecting_object_pairs | **0 / 0 / 0** |
| n_coplanar_pairs / coplanar_area_total / duplicate_face_groups | **0 / 0.0 / 0** |
| n_components | 267（全部嵌入/相接） |
| n_loose_gap | 238（**非悬空**：`n_floating=0`；均为嵌入件顶点到邻面的最近距离 0.02–0.66 m ≤ gap_tol 0.84 m，与 R7 m7 的 193 同类读数） |
| tris / verts（审计口径） | 20,416 / 10,692 |
| size / bbox | 420.0 m；x −77.6…105.89, y −77.6…77.6(→glTF 高度轴), z ±210 |

逐对象：`mothership_a` 17,924 tris（bnd/nm/deg 0）、`escort_a` 2,492（0/0/0）。完整 JSON：`audits/audit_mega_flagship.json`。

### 5.4 selftest_glb.py（34 项，`audits/selftest.txt`）
节点名/长度 420 & 62 m/原点=艇身中心/三角帽/材质⊆调色板/贴图 ≤1024px & ≤6MB/全 primitive POS+NORMAL+UV+index/
`KHR_materials_emissive_strength`/neon 强度 ≥4/审计硬指标全 0 → **RESULT PASS**。

### 5.5 m15 Round-8 验收门（`verify_round8.py --no-js`，glb 模式）
`mega_flagship  m7  1160 KB  20416 tris  20048 verts  11 mats  2 img  budget PASS  palette PASS  nodes PASS  brief PASS  load PASS  shell PASS  audit PASS  verdict PASS`。

### 5.6 确定性
两次独立构建 sha256 完全一致：**`c266981e09454c4010af88c82170e374bfa7ad74565f3bdc239f6fbb9eafce1d`**
（`audits/sha256_build.txt` / `sha256_rerun.txt`，`cmp` 字节一致）。贴图 sha 与 R7 生成器一致
（ads `e370fe4e…`，windows `7d533f1a…`）。脚本无随机、无时钟、无字典序依赖，`PYTHONHASHSEED=0`。

---

## 6. 预览（全部由最终 GLB `c266981e…` 渲出，Cycles CPU 20 spp，Filmic，冷月 + 品红/青轮廓光）

| 文件 | 视角 / 说明 |
|---|---|
| `previews/mega_flagship_threeq.png` | 规范 `preview_cycles.py` 三视角（700×860，两节点摆开） |
| `previews/mega_flagship_front.png` | 规范 `preview_cycles.py` 正视（700×860） |
| `previews/night_mothership_hero.png` | 母舰前侧 3/4 夜景（1024×576） |
| `previews/night_mothership_side.png` | 母舰正侧（1100×470）：环箍/三层窗带/腰线/舰桥塔/巨幕 |
| `previews/night_mothership_under.png` | 仰视腹面（980×552）：腹舱/双吊舱/龙骨灯排/4 侧机库/首机库口 |
| `previews/night_mothership_rear.png` | 尾后视（980×552）：6 引擎青环+琥珀焰芯/8 尾翼霓虹边+红航标 |
| `previews/night_escort_hero.png` / `night_escort_side.png` | 护卫艇 3/4 与正侧夜景（900×520 / 960×440） |
| `previews/night_fleet_hero.png` | 母舰 + 护卫艇编队（1152×600） |
| `previews/night_close_bridge.png` | 舰桥塔 + 玻璃穹 + 前部窗带特写（900×576） |
| `previews/night_close_ads.png` | 右舷主巨幕（`RED STARBASE` 卡）弧面屏特写（900×540） |
| `previews/night_close_engines.png` | 尾部引擎群 + 尾翼特写（900×576） |
| `previews/night_close_hangar.png` | 首部机库口（亮门芯 + 霓虹门框 + 琥珀引导条）（900×556） |
| `previews/night_close_keel.png` | 腹舱下表面：吊舱/龙骨灯排/侧机库口（900×540） |
| `previews/night_close_fins.png` | 尾翼星芒 + 霓虹边条 + 红航标（900×576） |
| `previews/night_close_escort_hero.png` | 护卫艇特写（900×520） |

（渲染在共享 4 核/15 GB 机器上与其他 15 成员并发，Cycles 进程偶发被 OOM 杀，`run_previews.sh` 内建重试。）

---

## 7. 集成注意点（给 m12 / m15 / m16）

1. **取件 & 原点**：`getObjectByName('mothership_a')` / `'escort_a'`。节点原点 = 艇身中心（不是底心/不是艇首）；
   设 `position.set(x, y, z)` 时 **y 即艇身轴线高度**（母舰上下各伸 77.6 m；尾翼/引擎全在 ±77.6 内，z ±210）。
   `escort_a` 的 GLB translation (95,0,0) 是摆位，clone 后请 `position.copy(目标点)`（或先清零 translation）。
2. **朝向**：+Z = 艇首。m12 的 `mothership_a` 绕坑 (150,380,−300) 半径 335.4 m（v3.5）与 static (−260,430,120)：
   用 `ry` 让 +Z 切向即可；母舰绕坑时 420 m 艇身在 r=335 轨道上内缘 ~125 m、外缘 ~545 m，与 r=440 环城（高 150–190 m）
   在 y=380 不冲突；static 实例在 (−260,430,120) 距坑心 511 m、y 430 → 高于环城，安全。
3. **材质共享**：11 个材质名与 R7/R8 调色板一致；`mega_hull/mega_steel/mega_trim/mega_glass/neon_*` 可跨 GLB 合批；
   `mega_windows`/`mega_ads` 与 R7 `mega_airships` 贴图逐字节相同 → 可与 R7 m7 旧资产共用材质签名。
   不要改共享材质颜色，仅可调 `emissiveIntensity`（m13 闪烁接口）。
4. **阴影/雾**：空中巨物，建议 `castShadow=false, receiveShadow=false`；`fog=true` 可留（母舰在 300–500 m 高空）。
5. **性能（m15/m12 口径）**：`mothership_a` 17,924 tris / 11 prims；`escort_a` 2,492 tris / 10 prims。
   m12 标准布局 = `2×mothership_a + 2×escort_a` → **40,832 tris / 42 draws**（若每实例每 primitive 1 draw）。
   std 档裁剪建议：静态 `mothership_a` 可降到 1 艘（−17,924 tris / −11 draws），护卫艇 ×2 → ×1（−2,492 / −10）；
   `hi` 总 8 新 GLB 预算（≤180k tris / ≤24 draws）请以 m15 `PERF-BUDGET-R8.md` 实测为准。
6. **无碰撞体**：纯远景空中装饰；不要在 r<300 m 处放（母舰长 420 m，会扫到内圈）。
7. **m16 合景**：导入 GLB 后按 glTF→Blender (x,−z,y) 摆放：母舰节点中心在目标高度（不是地面），
   m16 的摆位脚本若把节点 y 当 base，请用 `y + 0`（原点居中）而非加半高。

---

## 8. 改动记录（本轮迭代要点）

1. 从 R7 m7（`mega_airships`）复用 `airkit` + 广告/窗格贴图生成器（逐字节同源），调色板加入 `neon_amber` → 11 材质槽。
2. 设计并构建 `mothership_a`：32 段×29 站位超椭圆主船体（Ø108×420 m）；6 道倒角装甲环箍；16 站位背脊+青色顶光带；
   3 层退台舰桥塔 + 24 段玻璃穹 + 穹座环；3 块弧面 mega_ads 巨幕 + 6 条贴体 trim 导轨；3 层侧舷窗带 + 3 色霓虹线；
   腹舱超椭圆体 + 2 吊舱 + 龙骨脊/灯排 + 首机库口 + 4 侧机库口；6 座 20 段引擎舱（青尾环+琥珀焰芯+2 片挂架刀翼）；
   8 尾翼（霓虹边条翼+红航标）；后部工程塔、6 侧舷荚舱、首部环箍/颏脊/4 传感眼、4 前掠鸭翼、2 雷达盘。
3. 构建 `escort_a`：62 m 流线艇体 + 玻璃座舱泡 + 双引擎（青尾环/琥珀焰芯）+ 2 翼/4 尾翼 + 6 红航标 + 窗带/霓虹。
4. 审计修复三轮（每轮均重跑 art_budget / three_load / visual_audit）：
   - v1（18,464 tris）：非流形边 2（腹舱窗带与青条在 y=112 顶点重合被 8 mm 焊点合并）→ 各条带错位站位；
     共面 186（引擎前端盖 y=136 与挂架起始面共面、右舷副屏与窗带重叠、舰桥窗板顶面 z=66.5 与青环顶面重合、
     首机库门框条同面、腹舱窗带端盖同 y、尾翼/腹舱条带越界等）→ 逐项改偏移 ≥0.45 m / 分段绕屏 / 改 z 范围；
   - v2（18,264 tris）：audit 全 0；
   - v3（20,416 tris，加细节后）：3 根机库门竖肋底面与亮门芯底面共面 6 处 → 竖肋缩短 0.55 m → 全 0。
5. 终版：20,416 tris / 1,160 KB / 11 材质 / 2 贴图；审计硬指标全 0；确定性 sha 一致；16 张预览；自检 + m15 门禁 PASS。

---

## 9. 遗留 / 说明

- `n_loose_gap=238`（同 R7 m7 的 193）：均为“嵌入深度 0.3–0.7 m 的条带/小件在顶点+质心采样下到邻面的最近距离”，
  `n_floating=0`、`n_enclosed=0`，并非悬空；要把该读数归零需把嵌入/外凸都加到 >0.84 m（会显著加粗灯带），故保留。
- `mega_windows` 窗带在小尺度（腹舱 2.4 m 高条带）上窗格约 1.5×1.3 m，远看为连续亮带；如需更大窗格可调 `make_textures` 的 8×8 网格。
- 侧舷 3 块巨幕按 WP 为“3 块”：左右舷主屏各 1 + 右舷后部副屏 1（非对称；若需要 4 块对称可加左舷副屏，`ads_panel` 一行即可，+252 tris）。
- 引擎焰芯用 `neon_amber`（青尾环 + 琥珀焰芯），若 m13 想统一冷色可改 `build_flagship.py` 中 6 处 `M_AMBER` 为 `M_CYAN` 重跑。
- 预览渲染在共享机器上并发严重（load avg 80、内存 14/15 GB），出现多次 OOM 重试；所有交付 PNG 均确认由最终 GLB 生成。
- 未改动 `public/assets`、`src`、`docs`、`tools`、`index.html` 及任何他人目录；仅写入 `.ultramath/smy2ic203/m7/`。

**STATUS: READY**
