# RED STARBASE · 余晖行动 — 3A 美术与生产管线（GDD 章节 / 方向 12）

> 成员 m14（方向 d13）。只读核对仓库 `src/`、`tools/`、`public/assets/`、`docs/`；未修改仓库任何文件。
> 本文所有"实测"数字均由本目录脚本或仓库内文/注释复算得出：
> - `glb_art_audit.py` → `art_baseline.txt` / `baseline.json`（GLB 逐资产解析：字节、顶点、三角面、嵌入图尺寸、材质名、运行时加载集）
> - `art_budget_check.py` → `art_budget_current.txt`（按本文预算表对 41 个已加载 GLB 的自动判负）
> - `budgets_3a.json`（预算表的机器可读版本，可直接被 CI / 主协调者引用）
>
> **可验证性声明**：本 VM 无 node / Chromium（`which node` 为空），因此仓库文档里记录的 fps / draw call / clip% 等浏览器内实测数字，本文标注为"文档实测（未在本 VM 复跑）"；GLB/纹理/代码常量数字均为本 VM 脚本或源码行号直查。标注 `【提议】` 的是本文新增的目标值，不是现状。

---

## 0. 一页结论（供主协调者直接摘入 GDD 摘要）

1. **1.4.0 美术基线（本 VM 脚本实测）**：`public/assets` 共 142 个 GLB；根目录 51 个 = **86.79 MB / 1,090,319 tris**。运行时真正 `loadModel()` 的根 GLB **41 个 = 81.81 MB / 933,679 tris / 1,261,367 verts / 198 个材质名**，另有 17 个 Kenney（0.24 MB / 3,462 tris）；**10 个根 GLB 从未被加载**（4.98 MB / 156,640 tris：`rover, arch, tank_farm, launch_tower, olm, production_tent, high_bay, solar_array, gate, rock_cluster`）。
2. **纹理是最大的隐性成本**：209 张嵌入贴图展开为 RGBA 是 **192.6 MB，含 mip 256.8 MB**（17 张 1024²，其余 22–1000 px）；无 KTX2 / DRACO（`docs/VERIFICATION.md:251` 明确"刻意未接"）。三项 CC0 hero 就占 71.4 MB（crane 25.2 / pipe_kit 25.2 / generator 21.0），`drum_crate` 一个箱子 16.2 MB。
3. **渲染侧现状**：地形固定 364×364 段（`src/config.js:77`，约 26.5 万三角面）；**除 8,900 颗碎石外没有任何 LOD**（`src/world/terrain.js:1423`，47 m 瓦片 / 45 m LOD / 132 m 剔除）；props 无 InstancedMesh，全靠 `mergeInto` 按材质合并 + 克隆；阴影预算 `big=4, tall=3.5, near=35`（`src/world/shadow_budget.js:44`）。文档实测：hi 档 1080p 满配 **2,265 draw / 1,234 shadow draw → 47.1 fps**；开预算后 **1,673 / 517 → 53.4 fps**（关闭阴影上限 62.6 fps）；RTX 5060 Laptop 高质量 1080p：起点 130 fps / 发射台 151 fps / 风暴 75 fps（`docs/Afterglow-release.md` 性能抽样行）。
4. **面积放大 22.1×**：1.4.0 可驾驶 240 m 半径 = **0.181 km²**；1.0 目标 4.0 km²（3–5 km² 中位值，等价圆半径 1,128 m）。按现状线性外推，纹理 = 4 GB、draw = 5 万，**不可行**。结论：必须先建 **流式（128 m 瓦片）+ LOD/HLOD + 图集/KTX2 + props 实例化** 四件套，再谈内容。
5. **1.0 美术预算【提议】**：唯一资产条目 **231**（kit 156 + 载具 5 + 载具模块 12 + NPC 替身 20 + 地标 20 + VFX/decal 18），唯一 LOD0 三角面 **1.379 M**（含 LOD1/2 共 1.93 M），压缩后盘 **几何 31 MB + KTX2 161 MB = 192 MB**；每帧预算 **std 1,100 draw / 1.0 M tri、hi 1,900 / 2.0 M、ultra 2,600 / 3.2 M**；hi 纹理驻留 **161 MB**（低于现状 257 MB，但资产条目 ×4.5）。
6. **3A 观感定义先落地**：不是写实摄影，而是 **"永恒黄昏（Eternal Dusk）2.0：硬表面风格化 + 电影光 + 高密度城市剪影"**。判据是 6 张目标帧（F1–F6）的 光/色/剪影/密度 与可测阈值（clip ≤ 0.5%、对比度 below45 = 0、车体占屏 12.4%、地平线偏移 ≤ 2%，见 §8）。**先立目标帧，再建 kit**，否则"3A"无法验收。
7. **18 / 41 已加载 GLB 不满足本文的单资产预算**（`art_budget_current.txt`）：`overhead_crane` 89,964 tris + 25.2 MB 纹理、`astronaut` 48,610 tris、`sol_rover` 58,456 tris、`starship_stack` 62,996 tris、`drum_crate` 16.2 MB 纹理……→ 1.4.0 资产**不能直接放大**，需要 Phase 0 级别的 LOD/减面/纹理图集返工（1.0 返工清单；切片只对新增/改造资产硬闸，存量给 6 周豁免）。
8. **15 分钟切片美术子集**：复用 1.4 现有资产约 85%，新增/改造 **8 项 = 15.0 人日**（1 室内 hub、8 个 NPC 替身=4 姿态×2 装、招牌 atlas v1、风暴锋面 VFX、黄昏调色 target frame、货舱+绞盘模块、1 地标升级、LOD 工具 v0）。2 周可交付（1 美术 + 0.5 技术美术）。
9. **生产节奏**：6 周垂直切片 ≈ 60 人日；1.0 美术/技术美术 **489 人日（含 15% 返工）**，4 人 ≈ 5.6 个月、6 人 ≈ 3.7 个月（不含程序/音频/叙事）；2A 回落方案 ≈ 180 人日、3 城区、8 地标。
10. **最该砍的**：不做 4K 贴图、不做逐栋手写模型、不做实时全局光、不做角色骨骼动画（用替身+广播剧，见 d2/d11）；最不该砍的是 **目标帧 + 纹理图集/LOD 管线 + 招牌与灯光这两项"廉价 3A 感"**。

---

## 1. 现状实测基线（1.4.0，HEAD）

### 1.1 资产库盘点（`glb_art_audit.py` 输出，见 `art_baseline.txt`）

| 组 | 文件数 | MB | 三角面 | 顶点 | 嵌入图 | 原始 RGBA MB | 含 mip MB | 几何缓冲 MB | 材质名 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 根 GLB — 运行时加载 | 41 | 81.81 | 933,679 | 1,261,367 | 209 | 192.6 | 256.8 | 39.7 | 198 |
| 根 GLB — 从未加载 | 10 | 4.98 | 156,640 | 139,942 | 0 | 0 | 0 | 4.3 | 44 |
| Kenney — 加载（space） | 17 | 0.24 | 3,462 | 15,566 | 0 | 0 | 0 | 0.2 | 5 |
| Kenney — 未用 | 74 | 0.77 | 9,844 | 42,507 | 0 | 0 | 0 | 0.6 | 12 |

- 根 GLB 合计 51 个 / 86.79 MB / 1,090,319 tris；`public/assets` 全目录 90.25 MB（m16 同口径：166 文件，audio 2.43 MB），`du -sh` 报 87 MiB。
- 纹理分辨率直方图（加载集）：`1024×1024 ×17`、`480 ×18`、`330 ×36`、`240 ×24`、`720 ×6`、`660/640/580 ×3`、`924 ×3`、`1000 ×3`，其余 ≤ 420。格式 PNG 192 / JPG 17（解码后统一 RGBA8）。
- 纹理占用 Top8（原始 RGBA）：`overhead_crane 25.2`、`pipe_kit 25.2`、`portable_generator 21.0`、`drum_crate 16.2`、`spaceport_gate 12.0`、`watch_deck 10.5`、`telemetry_board 9.1`、`lox_stand 8.2` MB。
- 三角面 Top8（加载集）：`overhead_crane 89,964`、`sol_districts 67,460`、`sol_outposts 66,298`、`starship_stack 62,996`、`astronaut 48,610`、`watch_deck 39,746`、`cryo_tank 37,324`、`crew_rover 36,106`。
- 未加载的 10 个根 GLB（可直接删或改作 1.0 素材）：`rover 38,468 tris/1.65 MB`、`arch 49,220/1.63 MB`、`tank_farm 29,432/0.60 MB`、`launch_tower 12,984`、`olm 12,704`、`production_tent 7,600`、`high_bay 5,592`、`solar_array 288`、`gate 252`、`rock_cluster 100`。共 156,640 tris（≈ 库总量 14.4%）。

### 1.2 运行时美术管线（代码直查）

| 机制 | 文件:行 | 实测/说明 |
|---|---|---|
| 资产加载与缓存 | `src/world/assets.js:304 loadModel()` | `GLTFLoader` 直读 `./assets/<name>.glb`，Map 缓存；`cloneModel()` 为 `scene.clone()`（共享 geometry/material） |
| 材质纠偏 `desun` | `src/world/assets.js:42` | 金属 luma>1.35 → roughness 下限 0.62，否则 0.44；`crew_metal/crew_frame` 薄片 ×0.72 压 F0 |
| 透射改混合 | `src/world/assets.js:141 unstub()` | `KHR_materials_transmission>0` 改成 `transparent + opacity=1-0.74t`；注释实测：修前 2,113 draw / 2.32 M tri → 修后 3,100 / 3.47 M（7 个窗格） |
| 背面剔除白名单 | `src/world/assets.js:109 SHEET_MATERIALS` | Blender 给 35 hero + 91 Kenney 都写 `doubleSided:true`；实测 **1,704,062 / 1,862,694 场景三角面（91%）被双面重画**，白名单后 **1,094,620** |
| 重定心 | `src/world/assets.js:197 recentre()`；`NO_RECENTRE :224` | Kenney 以格心为原点；`sol_*`/`rim_rock`/`lox_stand`/`flag_cloth` 豁免 |
| draw call 合并 | `src/world/merge.js:14 mergeInto()` | 按 `material.uuid + cast/receive + 几何签名` 合桶；透明/skinned/有 morph 不并；`props.js:3462 mergeInto(G, true)` |
| 模板烘焙 | `src/world/props.js:309 keepsParts` | 模板先各并成"每材质 1 mesh"，`put()` 克隆后不二次合并（共享 buffer，但**每实例仍是独立 mesh/材质桶 → 独立 draw**） |
| 阴影投射预算 | `src/world/shadow_budget.js:44` | `big=4 m/tall=3.5 m/near=35/far=45/step=2.5`；实测 hi 47.1→53.4 fps、draw 2,265→1,673、shadow 1,234→517；std 47.2→55.2 fps、1,235→286（文档注释实测） |
| 三档画质 | `src/config.js:20 QUALITIES` | `std` 1.0×/1.6 MP/shadow 1024/big6/tall6/near25/particles .70/env 2 Hz/storm 2,400；`hi` 1.5×/3.0 MP/2048/4/3.0/40/1.20/1.5 Hz/5,000；`ultra` 1.75×/4.5 MP/4096/2/2.0/50/1.60/1.0 Hz/8,000 |
| 地形 | `src/world/terrain.js:838 createTerrain`、`config.js:77` | `size 570, seg 364, core 98, step 15/14`；`>282 m` 裁掉角；约 **26.5 万 tri** 单网格；顶点色 + 1024² 程序沙纹（`SAND_TILES = 26×570/300 = 49.4`，`SAND_TILE_M = 11.54 m`） |
| 碎石 | `src/world/terrain.js:1423 createStones(count=8900)` | `STONE_CELL 47 m`、`STONE_LOD_D 45 m`（80→20 tri）、`cull 132 m`；每瓦片 `THREE.LOD` + `InstancedMesh` + 实例色——**全仓唯一的 LOD 范式** |
| 巨石 | `src/world/terrain.js:1107 createRocks` | 64 块（`rim_rock` 6 archetype），权重袋 `cobble×4…mega×2`；`BOULDER_MAX_SLENDER=3` 细高限制 |
| 地表细节 shader | `src/world/surface_detail.js:7 MODULE=2.6`、`:107` | 世界空间 2.6 m 模数板缝/铆钉/积尘，打在合并后所有静态材质上（"不重拓扑，用着色补信息"——已证明可行的廉价细节路线） |
| 街区建筑 | `src/world/districts.js:7 FRONTAGES`、`:16 signMaterial`、`:99 districtBuilding` | 6 个 frontage（cargo/ice/farm/hab/arcade/atrium）来自 `sol_districts.glb`；招牌用 **canvas 1024×160 / 256×160** 动态贴图；窗格 `glaze()` 注入"窗帘+货架+灯带"视差 shader |
| 天空 | `src/world/sky.js:46–83` | 全程序化球幕：zenith `(0.001,0.004,0.013)↔(0.027,0.123,0.208)`，horizon `(0.042,0.076,0.113)→(1.06,0.585,0.318)`，dusk `(1.26,0.306,0.092)`，太阳 disc 0.99°、glow 3 项、银河/月球 maria |
| 光照/雾 | `src/world/environment.js:28–29,40–65,163–188` | `dayT=0.313`（el 22.7°）、`dayLength=300 s`；Sun `0xffdcb0` 强 3.5→`lerp(0.035,4.45,dayF)`；Hemi 1.40–1.53；Amb `0.16+0.08 dayF+0.45 nightF`；Fill `0.37+0.12 dayF`；`FogExp2` 密度 `0.00475+0.0019 nightF+0.00075 duskF`（+风暴项 0.015 column+0.011）；CubeCamera 128² HalfFloat，`envUpdateHz` 1–2 Hz |
| 后期链 | `src/fx/post.js:134 createPost` | `RenderPass → DepthAO(0.5×) → UnrealBloom(0.5×) → FINAL(色散/6 步 godray/分离调色/暗角/颗粒/热浪/风暴脏污) → OutputPass → FXAA`；`antialias:false`（`main.js:51`），无 MSAA |
| 自发光阶梯 | `src/main.js:2366–2368` | `emissiveIntensity = d + night*(e-d)`，`d = dimDay ?? 0.26`、`e = nightCap ?? 1.92`；`light_gate_channel` 上限 0.72；`padGlow` 脉冲随电网进度 `0.34+0.66·online/GRID_COUNT` |
| 涂装 | `src/vehicle/livery.js:3 LIVERIES` | 8 套 sRGB 色板（初航/极冰/绯樱/闪电/日蚀/夜航/极光/搜救队），换材质色/粗糙/金属度，不换模型 |
| 质量事实 | `docs/Afterglow-release.md`、`docs/VERIFICATION.md` | RTX 5060 Laptop 1080p hi：起点 130、发射台 151、风暴 75 fps；Iris Xe 1080p p1：min 60 / 中位 63；Radeon 610M hi 1887×1034：22–27 fps 触发降档；冷启动 10,042 ms（SwiftShader）/ 热 1,204 ms；首包 gzip 169 kB |

### 1.3 性能与规模基线（汇总）

| 量 | 1.4.0 实测 | 来源 |
|---|---:|---|
| 可驾驶面积 | 0.181 km²（r=240 m） | `config.js:45 RIM.face` / m16 口径 |
| 资产库唯一三角面（加载） | 0.934 M | 本 VM 脚本 |
| 每帧场景三角面（hi，hub 机位） | 1.86 M（剔除后 1.09 M） | `assets.js:109` 注释实测 |
| 每帧 draw（hi，满配 → 预算后） | 2,265 → 1,673（shadow 1,234 → 517） | `config.js:20` 注释 |
| fps（预算尺机位，hi 1080p） | 47.1 → 53.4（无阴影上限 62.6） | 同上 |
| fps（RTX 5060 Laptop，hi 1080p） | 130 起点 / 151 发射台 / 75 风暴 / ~165 发射段 | `Afterglow-release.md` |
| 首包 gzip | 169 kB | `VERIFICATION.md:176` |
| 纹理原始 RGBA | 192.6 MB（+mip 256.8） | 本 VM 脚本 |
| 材质名 | 198（加载集） | 本 VM 脚本 |
| 嵌入图 / 最大分辨率 | 209 张 / 1024² | 本 VM 脚本 |

### 1.4 七条已证实的差距（Gap，按优先级）

| # | 差距 | 证据 | 1.0 后果 |
|---|---|---|---|
| G1 | 无纹理压缩、无图集：209 张 PNG 解码 192.6 MB；未接 KTX2/DRACO | 本 VM 脚本；`VERIFICATION.md:251` | 4 km² 线性外推 ≈ 4 GB 显存 |
| G2 | 除碎石外无 LOD / HLOD / 流式瓦片；`THREE.LOD` 全仓只出现在 `terrain.js:1524` | `grep new THREE.LOD src` | 远景建筑全以 LOD0 提交；draw/面数随城区数线性增长 |
| G3 | props 无 InstancedMesh：每个 `put` 克隆是独立 mesh（每材质 1 draw） | `props.js:3462` 注释"Packs placed with put are skipped" | 60 栋楼 ×8 材质 ≈ 480 draw，仅建筑就吃掉 hi 预算 1/4 |
| G4 | 单资产超标：18/41 加载 GLB 超过本文预算 | `art_budget_current.txt` | 3A 资产库需要减面/LOD/图集返工 |
| G5 | 招牌是运行时 canvas 贴图（1024×160/张，每楼 1 主 + 2 侧） | `districts.js:16` | 无法本地化/批量复用/加发光层次；需 atlas + SDF |
| G6 | 文档与代码漂移：README 画质表写 4 档 0.75/1.0/1.5/2.0（代码 3 档 std/hi/ultra 1.0/1.5/1.75）；VERIFICATION 写地形 250×250（代码 364）；README 技术要点仍写"13 个 GLB 约 550 kB、零贴图"（实际 51 GLB / 86.79 MB / 209 图） | `README.md` 画质表与技术要点、`docs/VERIFICATION.md:251`、`config.js:20,77` | 美术预算必须以脚本为准，不能引用 README |
| G7 | 10 个根 GLB 从未加载（4.98 MB / 156,640 tris）+ 74 个 Kenney 未用 | `glb_art_audit.py` | 库体积虚高 6%；`rover`/`arch`/`tank_farm` 等高面数资产可回收作 1.0 地标 |

---

## 2. 美术方向规范：永恒黄昏 2.0（"3A 观感"的可执行定义）

### 2.1 定位与三条不可违反法则

**一句话**：*一座在永恒黄昏里用灯光呼吸的硬表面城市——紫蓝天顶压进橘红地平线，暖窗与霓虹把工业剪影一层层点亮；风沙来时整座城市被同一柱尘雾吞没，只剩导航青与警示琥珀。*

| 法则 | 内容 | 可测判据 |
|---|---|---|
| **L1 一冷一暖** | 每个画面只有两个主色族：**暖**（陶土/夕照/窗光/琥珀 10–45° 色相）与**冷**（墨蓝天顶/月光/导航青 190–260°）；中性灰（合金/石）只做过渡 | 目标帧色相直方图：暖 ≥ 55%、冷 ≤ 25%、中性余量；高饱和（S>0.75）像素 ≤ 3% |
| **L2 光是主角** | 亮度只由太阳（或月光）+ 自发光 + 雾三件事决定；贴图/albedo 不承载高光戏剧；任何 albedo > 0.62 线性或金属 roughness < 0.44 都要走 `desun()` 豁免 | `assets.js:42` 的 `desun` 规则；目标帧 clip ≤ 0.5%（`cdp-clip-sweep.mjs` 的 CLIP_MAX） |
| **L3 剪影先行** | 每个城区 3–5 个 40 m 外可辨剪影；每个地标 200 m 外 ≥ 24 px 高；建筑立面 30 m 外能读出 3 层（基座/主体/屋顶设备） | 目标帧与 `cdp-tour-audit` 机位抽查；`districts.js` 的 6 类 frontage 保持"一种楼 = 一个轮廓" |

### 2.2 色彩脚本（数值来自代码，线性 RGB；>1 为 HDR，sRGB 仅作美术参考）

| 角色 | 代码来源 | 线性 RGB | sRGB 近似 | 用法/占比【提议】 |
|---|---|---|---|---|
| 天顶·白天 | `sky.js:47` | (0.027, 0.123, 0.208) | #2E627E | 画面上 1/3 中间调 |
| 天顶·夜 | `sky.js:47` | (0.001, 0.004, 0.013) | #030D1E | 夜景底 |
| 地平·黄昏 | `sky.js:48–49` | (1.06, 0.585, 0.318)→(1.26, 0.306, 0.092) | #FFC999→#FF9656 | 画面 60–75% 高度暖带，F1/F2 主色 |
| 中层天·暮 | `sky.js:50–51` | (0.435, 0.20, 0.16) | #B07C6F | 过渡 |
| 沙 A/B/C | `terrain.js:822–824` | (0.38,0.102,0.037) / (0.19,0.051,0.022) / (0.475,0.169,0.057) | #A65A36 / #794029 / #B77244 | 地面 70% 以上；C 只给受光棱线 |
| 砾石 / 岩面 | `terrain.js:828,836` | (0.105,0.043,0.022) / (0.104,0.088,0.080) | #5B3A29 / #5B5450 | 暗部，不抢车 |
| 壳白/暖白/低温罐 | `props.js:217 SHELL` | (0.455,0.435,0.40) / (0.40,0.36,0.315) / (0.46,0.44,0.415) | #B4B0AA / #AAA298 / #B5B1AC | 建筑基色调（已降噪，禁止纯白） |
| 钢 / 亮铝 | `props.js:217` | (0.30,0.305,0.32) / (0.335,0.34,0.355) | #959699 / #9D9EA1 | 结构/栏杆（不再镜面） |
| 安全橙 / 橙 | `props.js:217` | (0.468,0.144,0.032) / (0.50,0.155,0.038) | #B66A32 / #BC6E37 | 基地最响色，占比 ≤ 5% |
| 车身红 | `props.js:268` | (0.52, 0.135, 0.055) | #BF6742 | 车辆识别色，只给玩家车与主角装备 |
| 导航青（发光） | `build_assets.py COL light_cyan` | (0.25, 0.8, 1.0) | #89E7FF | 引导/电力：≤ 2% 像素 |
| 信号琥珀（发光） | `light_amber` | (1.0, 0.55, 0.18) | #FFC476 | 提示/门/危险：≤ 2% 像素 |
| 暖窗（发光） | `light_room` sol_districts.py | (0.824, 0.423, 0.189) | #EBB37D | 夜间城市生命感，窗格 shader 输出 |
| 月光 | `environment.js:8 MOONLIGHT` | (0.365, 0.585, 0.86) | #A3C9EF | 夜班 key 光，强度 +1.62 |
| 暮雾 | `environment.js:14 DUSK_FOG` | (0.59, 0.226, 0.096) | #CA8357 | 远景消隐；密度见 §2.3 |
| 夜雾 | `environment.js:11 NIGHT_FOG` | (0.038, 0.072, 0.102) | #374C5A | 夜景远层 |
| 冷补光 / 冷地面 | `environment.js:5–6` | (0.20,0.34,0.49) / (0.24,0.185,0.16) | #7C9EBA / #86776F | Hemi/Amb 冷端 |

**配色硬规则**：
- 新增材质禁止 `albedo > 0.62`（线性，含贴图平均亮度）与 `saturation > 0.70`（安全橙除外，见 `props.js:232` 的既有降饱和处理）；
- 金属：`metalness > 0.5` 时 `roughness ≥ 0.44`，亮金属（luma>1.35）`≥ 0.62`（沿用 `desun()`）；
- 玻璃统一走 `glass_clear` 配方（albedo 0.16/0.185/0.20, rough 0.10, metal 0.10），透明 ≥ 0.9 不写深度的改用 `rsbPane`；
- 发光只允许材质名 `light_*`、`pad_glow`、`plant`、`crystal_mat`（`cc0-conform.mjs` R3 同规则），新发光体一律以 `light_` 前缀入库。

### 2.3 光照脚本与公式（全部来自 `environment.js` / `sky.js`，改一处必须同步目标帧）

| 量 | 公式/值 | 行号 | 调参含义 |
|---|---|---|---|
| 太阳高度 | `el = sin((dayT−0.25)·2π)`；启动 `dayT=0.313 → el 0.386 → 22.7°`；"黄金 18°" = `dayT 0.30` | `:28,102` | 目标帧 F1 用 22.7°，F2 用 18° |
| 昼/夜/暮权重 | `dayF=smoothstep(-0.02,0.32,el)`；`nightF=smoothstep(0.05,-0.12,el)`；`duskF=smoothstep(-0.14,0.02,el)·(1−smoothstep(0.06,0.34,el))` | `:106–108` | 街灯开：`max(nightF, duskF·0.58, stormMix·0.7)` `:110` |
| 太阳强度 | `lerp(0.035, 4.45, dayF)·(1 − max(stormMix·0.60, sunShade·0.65)) + nightF·1.62` | `:163,167` | 风暴遮蔽按 `SUN_PATH=[45,110,190,285,400] m` 五探针平均 `:17,133–141` |
| 太阳色 | `(1.0,0.51,0.26) → HIGH_SUN(1.0,0.845,0.68)` 按 `smoothstep(0.08,0.74,el)`，再 lerp `MOONLIGHT` / `SUN_THROUGH_DUST(0.95,0.40,0.15)` | `:164–166` | 低角度要偏橘，不要偏白 |
| Hemi / Amb / Fill | Hemi `lerp(1.40,1.53,dayF)·(1+0.18 storm)+0.90 nightF`；Amb `0.16+0.08 dayF+0.45 nightF+0.10 storm`；Fill `0.37+0.12 dayF` | `:169–174` | 黄昏对比来自 Hemi 冷天光 vs 暖 Sun |
| 雾 | `FogExp2` 密度 `0.00475+0.0019 nightF+0.00075 duskF`；风暴 `+column·0.015+stormMix·0.011`；色 `(0.54,0.337,0.242)→DUSK_FOG→NIGHT_FOG` | `:181–197` | 0.00475 ⇒ density·d=1 @ 210 m（≈63% 雾化）；风暴 D50 实测顺风 182 m / 横风 120 m（`storm-aniso-probe` 文档） |
| 阴影相机 | 正交 ±60 m、near 0.5 / far 450；2,048²（hi）/1,024²（std）/4,096²（ultra）；按纹素步长对齐 `stride=120/mapSize` 防抖 | `:44–49,145–152` | 城区放大后每个流式单元需独立 60 m 阴影盒（见 §5.3） |
| 自发光 | 日 `0.26`（青色 studs `0.10`）→ 夜 `1.92`（gate 通道 cap `0.72`）；车灯 `0.18 + max(nightF, stormF·0.7)·1.6` | `main.js:2366–2368,2354` | 夜间不要靠提高 albedo 提亮 |
| 曝光 | ACES Filmic，`toneMappingExposure=1.22` | `main.js:52–53` | 目标帧统一用 1.22 |

### 2.4 材质库规范（把 198 个材质名收敛到 12 个 family【提议】）

现状加载集共 **198 个唯一材质名**；按材质槽计（跨 GLB 累计）：`sol_*` 74 槽、`light_*` 等发光 46、glass 类 14、`post_*` 12、CC0 6、rock 1、其余 189 槽来自 hero/Kenney。**1.0 目标 ≤ 80 个材质名、12 个 family、每 district ≤ 12 个**：

| family | 代表名 | 金属/粗糙 | 备注 |
|---|---|---|---|
| M1 结构钢 | `steel, sol_alloy, sol_weld, alu_bright` | 0.6–0.8 / 0.42–0.5 | 板缝由 `surface_detail` 2.6 m 模数 shader 给 |
| M2 壳体涂装 | `hull_white, hull_warm, sol_stone, sol_concrete` | 0.06 / 0.62–0.69 | albedo 0.40–0.46 线性，禁纯白 |
| M3 隔热/低温 | `cryo_insul, sol_insul` | 0.2 / 0.8 | 球罐、Lox |
| M4 石墨/暗件 | `rover_dark, dark_panel, sol_bare, sol_wire` | 0.3–0.6 / 0.6 | 不用纯黑 |
| M5 安全色 | `acc_orange, orange, sol_safety, metalRed` | 0.1 / 0.52 | 基地 ≤5% 面积 |
| M6 玻璃 | `glass_clear, sol_glass, sol_hothouse, rover_glass` | 0.1 / 0.08–0.2 | `transparent`+`rsbPane`，不投影 |
| M7 太阳能 | `solar_cell` | 0.3–0.62 / 0.17–0.34 | 深蓝反天 |
| M8 岩/土 | `rock_basalt, rockTrack, dust_mars` | 0 / 0.9+ | 只吃 dust 补丁，不吃板缝 |
| M9 发光 | `light_cyan/amber/warm/red/grow/room/gate_channel, pad_glow, plant, crystal_mat` | — | 走 `heroLights`/`nightCap` 白名单 |
| M10 招牌/decal | 新 `sign_*` atlas | 0 / 0.45 | SDF 或 atlas，alpha blend |
| M11 载具专用 | `rover_alu, rover_white, sol_rover_*` | 按 livery | 8 涂装只换色/rough/metal |
| M12 特效 | 粒子/beams/残影 | — | 不写深度、不投影（`isLightSurface` 规则 `props.js:36`） |

**规则**：每新增一个材质名必须归入上面 12 个 family 之一并写进 `MATERIAL_FAMILIES`（新建 `src/world/materials.js` 或 `tools/art_materials.json`）；`art_budget_check.py` 的 `mats` 上限按 family 计数。

### 2.5 尺度与剪影规则

- **1 unit = 1 m**（`tools/gltf_to_glb.mjs:12` 约定；Kenney 网格 ×3.5，`props.js:23`）；车辆 `BODY_R=1.6`、`RIDE=0.46`、`ROOF=2.72`（`physics.js`，由 `props.js:9` 导入）。
- 街宽：车道半宽 `STREET_HW=6`、路肩 `PAVEMENT=1.5`、后退 `SETBACK=4`、街区格 `CELL_EDGE=30`（`plan.js:11–26`）——1.0 的街廓模块 **必须以这组数为模数**，否则 1.4 的碰撞/贴合规则全部失效。
- 建筑高度带：单层 frontage 6–9 m；主楼 12–24 m；地标剪影 30–60 m（塔/吊机）；星舰 121 m 级（现状）。
- 灯柱净高 6.3 m（`shadow_budget.js` 注释实测 `lamp_shell 6.32 m`）——新路灯保持 6.0–6.5 m，投影预算的 `tall=3.5` 才会自动收录。
- 玩家车在静止时的屏幕高度 **12.4%**（`docs/FRONTEND_BRUNO_SIMON_GAP.md` 读数；修复后 `totalPctLost ≤ 15` 目标降到 ≤5%【提议】；地平线偏移 ≤ 2%）。
- 剪影三件套：**基座**（0–1.5 m 混凝土/护柱/管线）→ **主体**（窗带/招牌/外挂设备）→ **屋顶冠**（天线/风轮/储罐/吊臂）。每个 frontage 必须至少有一个 40 m 外能认出的屋顶冠。

### 2.6 六张目标帧（Target Frames，3A 观感的验收载体）

统一 1920×1080、`hi` 档、`toneMappingExposure=1.22`，从**发布构建**的拍照模式（`P` 键）或 CDP `Page.captureScreenshot` 产出。每帧过 §8.2 的视觉闸门。

| ID | 机位（仓库坐标/状态） | 状态 | 画面必须读出 | 数值线 |
|---|---|---|---|---|
| **F1 抵达** | `START [-22,-33.6,0.6] heading −π/2`（`config.js:73`）望广场 | `dayT=0.313`（el 22.7°） | 车占下 1/4、广场栅格、6 楼剪影、紫蓝天+橘地平 | 车高 12.4%±1；地平线偏移 Δ ≤2%；clip ≤0.5% |
| **F2 黄金大道** | 东大道 `x=30`，由 `z=-60→+60` 驶过；`?auto=hi` | `dayT=0.30`（el 18.0°） | 长影条纹、路灯 6.3 m、路面标线、远处塔冠 | 阴影条纹可见（`shadow_budget` 的 ±12 灰阶有向帧差法）；fps ≥ std 线 |
| **F3 暮色城区** | 广场圆厅 / 东街连廊前 | `dayT=0.76`（`emissive-ladder` 的 dusk） | 窗带/招牌/路灯亮起、暖窗不爆、青/琥珀点缀 ≤2% 像素 | clip ≤0.5%；below45=0；发光材质不超 `nightCap` |
| **F4 夜班** | 仓库→中央公寓 | `dayT=0.90` 或 `forceNight()`（`:90`，0.02） | 银河、月光冷影、城市灯点、车灯体积 | 夜间 emissive ladder 顶点无 clip；对比度 below45=0 |
| **F5 风暴锋面** | 外环站回望基地 | `stormMix 0.6–0.8` | 三层尘幕（前/中/远）、闪电一闪、能见度各向异性 | D50 顺风/横风 ≈182/120 m（已有探针）；fps ≥ 0.75× 晴天 |
| **F6 发射** | 观礼台机位（`watch_deck`）| `launch` 段 | 121 m 全箭、烟柱、尾焰、塔架回收 | 参考 ~165 fps（RTX 5060 Laptop）；clip ≤0.5% |

> 说明：**现状参考图**见 `docs/screenshots/01-launch-pad.png`（F6 类）、`03-night-lightshow.png`（F4 类）、`04-storm.png`（F5 类）（1062×1106，0.95–1.40 MB）；1.0 的 F1–F6 需在 1920×1080 重拍并附直方图 JSON。

### 2.7 3A 观感边界（做 / 不做）

| 做（Do） | 不做（Don't） |
|---|---|
| 硬表面风格化 + 电影级黄昏光/雾 + 高密度 kit 城市 | 写实照片材质 / 4K 扫描贴图 |
| 2.6 m 模数板缝/铆钉/积尘 shader（已有）+ atlas decal | 为每个建筑做独立 UV/独立贴图 |
| 6 个主题 frontage、20 个剪影地标、6 个室内 hub、5 车、20 NPC 替身 | 全城逐栋手写模型、角色骨骼动画、面部表情 |
| 发光阶梯：日 0.26 / 夜 1.92 / 按面积 cap | 靠 albedo 提亮 / 满屏 bloom |
| 目标帧驱动的灯光-调色-剪影验收 | "看起来差不多"的主观验收 |
| KTX2 + 图集 + LOD/HLOD + instancing | 无压缩 GLB、无 LOD 放大 |

---

## 3. 城市 Kit 模块清单（3–5 km² / 4.0 km² 中位值）

**总纲**：用 **231 个唯一资产条目**（其中 156 个 3D kit 模块）拼出 6 城区、60 栋建筑、6 个室内 hub、20 个地标、8,474 个放置实例。以下数量/预算为【提议】，需与 d9（世界坐标）与 d12（技术预算）核对后锁版。

### 3.1 总表（唯一模块 / LOD0 三角面 / 实例数）

| 族 | 唯一模块 | 单件 LOD0 tris（均值） | 族 LOD0 tris | 放置实例 | 每实例槽位/规则 |
|---|---:|---:|---:|---:|---|
| 建筑外墙/结构模块 | 24 | 8,000 | 192,000 | 900 | 6 主题 × 4 模块（墙/窗/转角/阳台） |
| 屋顶/檐口/设备帽 | 10 | 4,000 | 40,000 | 220 | 每栋主楼 2–4 件；含天线/风轮/储罐/吊臂剪影 |
| 气闸/雨棚/连廊 | 10 | 6,000 | 60,000 | 120 | 门头与跨街连廊（`connectPlaza` 现有 1 条） |
| 室内 kit 模块 | 36 | 2,500 | 90,000 | 600 | 6 hub × 20–30 件（见 §3.7） |
| 街道 kit 模块 | 24 | 2,000 | 48,000 | 2,400 | 16 m 模数；实例化（见 §4.4） |
| 招牌/导视面板 | 12（atlas） | 60（quad） | 720 | 260 | 2 页 2048² atlas + SDF（§3.4） |
| 道具/杂物 | 40 | 1,200 | 48,000 | 3,500 | 实例化；碰撞盘由 lot 派生（沿用 `plan.js`） |
| 载具 | 5 | 36,000 | 180,000 | 14（含 8 辆交通车） | RD-06/T-8/3 新车型（§3.5） |
| 载具模块 | 12 | 2,500 | 30,000 | 60 | 货舱/绞盘/灯/无人机坞（d1 定槽位） |
| NPC 替身 | 20 | 8,000 | 160,000 | 80 | 4 姿态 × 3 装 + 4 职业 + 4 变体（§3.6） |
| 地标 | 20 | 25,000 | 523,100 | 20 | 剪影优先（§3.8；个体预算合计 523k） |
| VFX/decal/卡片 | 18 | 400 | 7,200 | 300 | 尘幕/闪电/光束/胎痕/窗带（§3.9） |
| **合计** | **231** | — | **1,379,020** | **8,474** | 含 LOD1/2（×1.4）共 **1.93 M tris** |

**容量折算**（几何压缩 14 B/tri【提议】，量化 + meshopt/draco）：LOD0 1.379 M ×14 B = 19.3 MB；LOD1/2 增量 0.55 M = 7.7 MB；231 个文件头/属性 ~4.4 MB → **几何 31 MB**。与现 41 个加载 GLB 的几何缓冲 39.7 MB 相比**更小**，但内容条目 ×4.5——这就是量化+压缩+LOD 的收益。

### 3.2 建筑 kit（24 外墙 + 10 屋顶 + 10 气闸；6 个主题沿用 1.4 的 frontage）

现有 6 frontage（`districts.js:7`，全在 `sol_districts.glb` 67,460 tris）是 1.0 的"锚点楼"，保留不动，只在其周围用 kit 拼 54 栋：

| 主题（1.4 已有代码） | 建筑语汇 | 外墙模块 | 屋顶冠 | 气闸/雨棚 | 1.0 新增栋数 |
|---|---|---|---:|---:|---:|
| cargo 自动物流港（`#ffb63a`） | 仓储、传送带、集装箱、黄黑警示 | 4 | 2 | 2 | 10 |
| ice 冰矿提炼厂（`#54d1ff`） | 冷库、白色低温管、蓝白发光 | 4 | 2 | 1 | 9 |
| farm 垂直农场（`#99e568`） | 玻璃温室、种植架、绿光、湿气 | 4 | 1 | 2 | 9 |
| hab 中央公寓（`#ff7751`） | 暖窗、阳台、信箱、圆形雨棚 | 4 | 2 | 2 | 10 |
| arcade 东街连廊（`#54d1ff`） | 跨街天桥、店铺、霓虹、脚手架 | 4 | 1 | 2 | 8 |
| atrium 广场圆厅（`#ffb63a`） | 圆形大厅、穹顶、中继天线 | 4 | 2 | 1 | 8 |
| 合计 | — | 24 | 10 | 10 | 54 + 6 锚点 = **60 栋** |

**组合规则（写进 `src/world/district_layout.js` 的 JSON schema）**：
- 一栋楼 = `base(wall_a, wall_b, corner, height 1–3) + roof_a/b + optional airlock/canopy + sign_slot`；高度 1 层 7.8 m、2 层 15.6 m、3 层 20.8 m（2.6 m 模数的 3/6/8 倍）。
- **禁止**：同一条街连续 3 栋同主题同高度；每街区至少 1 个 2 层 + 1 个屋顶冠（否则剪影平）。
- 碰撞盘由 footprint 自动派生（`plan.js coverDiscs`），美术不手写碰撞；`GRADE_MIN=4.5`（`props.js:387`）保持。

**单资产预算**：外墙模块 ≤ 8k tris（LOD0）/2.4k（LOD1）/0.6k（LOD2）；屋顶 ≤ 4k；气闸 ≤ 6k；单栋装配后 ≤ 22k LOD0。

### 3.3 街道 kit（24 模块，16 m 模数，实例化）

| 组 | 模块 | 单件 LOD0 tris | 备注 |
|---|---|---:|---|
| 路面 6 | 直路 tile（16×16 m，两向）、十字口、T 口、环岛 1/4、路肩/路基、斑马线 decal | 1.2–2.5k | 路面由 `terrain` shader 的 `SLABS/gTrack`（`terrain.js:508,635`）承担，模块只补细节与边缘 |
| 路缘/护栏 5 | 路缘石段、防撞柱、护栏组（`barrier_kit` 派生）、挡轮块、排水格栅 | 0.4–1.5k | 碰撞盘外扩 `RIM.disc=3.6` 规则不变 |
| 灯/信号 4 | 路灯（`lamp.glb` 9,104→2,500 tris 减面版）、双头灯、信号灯柱、地面导引灯 | 1.2–2.5k | 净高 6.0–6.5 m（阴影 `tall=3.5` 自动收录） |
| 管线/轨 4 | 管桥跨、电缆跨、轨道直/弯（`transit.js` 的跨街货运列车）、检修井 | 1.0–2.0k | 电缆跨可复用 `staging/cc0` 的 modular cables 思路（未入库） |
| 标牌/家具 5 | 街名牌、方向牌、风暴警示牌（共享 §3.4 atlas）、长椅/贩卖机、垃圾桶 | 0.3–0.8k | 招牌 quad 用 atlas，不单独贴图 |

**实例化**：24 模块 × 平均 100 实例 = 2,400 实例，**每模块 1–2 个 InstancedMesh（按材质桶）→ 目标 ≤ 48 draw**（现状若克隆则 2,400×材质 ≈ 5,000 draw）。

### 3.4 招牌与导视（12 族，2 页 2048² atlas + SDF【提议】）

- **现状**：`districts.js:16 signMaterial()` 每个 frontage 现场 canvas 1024×160 + 两侧 256×160，`MeshBasicMaterial`（不参与光照/不发光）；只有 6 个 frontage 招牌，无风暴警示/街区方向/室内导视。
- **1.0**：`signs_atlas_zh.png` / `signs_atlas_en.png`（或 1 页 + SDF），2048² BC7 ≈ 4 MB/页；材质 `sign_panel`（`MeshStandardMaterial` + `emissiveMap` 同 atlas 的发光通道）；语言切换只换 UV 偏移/图集，不重建贴图。
- **12 族**：① 区域招牌（现有 6 类文案）② 街名 ③ 方向箭头/里程 ④ 风暴/沙尘警示（三级）⑤ 危险条纹/禁入 ⑥ 闸口/检查站 ⑦ 气闸门牌 ⑧ 车体涂装贴花 ⑨ 电台频率/频道 ⑩ 室内地标/箭头 ⑪ 状态 LED/遥测屏（`telemetry_board` 已有 12 图）⑫ 排行榜/计时牌。
- **验收**：同屏招牌 ≤ 2 draw（按 atlas 页）；中英切换 0 重载；`emissiveIntensity` 走 `heroLights` 阶梯（夜 1.92 上限）。

### 3.5 车辆（5 车型）与载具模块（12）

| 车型 | 1.4 资产 | LOD0 tris | LOD1 | LOD2 | 说明 |
|---|---|---:|---:|---:|---|
| RD-06 六轮探测车 | `sol_rover` 58,456（超预算） | 45,000 | 13,500 | 3,600 | 需减面 23% + 现有 295 节点合并 |
| T-8 电动皮卡 | `sol_truck` 32,720 | 32,720 | 9,800 | 2,600 | 通过 |
| 重载货运车 Hauler（新） | — | 42,000 | 12,600 | 3,400 | 6×6 平板/货柜，3 货舱槽位 |
| 轻型侦察车 Scout（新） | — | 34,000 | 10,200 | 2,700 | 2 座 + 无人机坞；200–260 m 望远镜/雷达玩法 |
| 救援牵引车 Recovery（新） | — | 40,000 | 12,000 | 3,200 | 绞盘/吊臂；救援线（`src/frontier.js`）主角 |
| 其他（交通/群演） | `crew_rover 36,106`, `roadster 10,892`, `drone 5,276`, `sol_kite 10,496` | 保留 | — | — | 可作为远景车流/NPC 载具 |

- **共享规范**：轴距/轮位以 `physics.js` 的 `RIDE=0.46, BODY_R=1.6` 为准；命名 `wheel_0..5`（现有 `build_assets.py:335` 约定，`rover.js` 按名驱动）；`livery.js` 8 涂装槽位不变，材质名必须落在 `metalRed/rover_white/rover_alu/rover_dark/solar_cell` 五件套（`props.js:268–274`）。
- **载具模块 12**：货舱（3 尺寸）、绞盘+缆绳、探照灯组、无人机坞、乘客舱、维修臂、电池包、备胎架、雷达罩、推雪铲/清沙犁、水罐、货柜锁。每件 ≤ 2.5k tris LOD0；挂点由 d1 Rig Lab 的槽位表定义。
- **涂装/可视改装**：8 套现有 + 1.0 目标 12 套（每套 4 色 + rough/metal 两数，全部 sRGB 写进 `livery.js` 风格表）；**禁止**用贴图换装（改色只走材质参数，0 额外贴图）。

### 3.6 NPC 替身（20 个，针对"无 3D 角色动画"的 d2 低成本演出）

- **现状**：`astronaut.glb` 48,610 tris / 8 材质（单姿态），`optimus_bot.glb` 10,988 tris——前者是 NPC 预算（12k）的 4 倍。
- **1.0 规划 20 个替身**：4 姿态（站立/招手/搬运/指向）× 3 服装（工程白/矿工橙/调度蓝）= 12；4 职业变体（医护、驾驶员、科学家、访客/儿童）= 4；4 群演变体（两两换头/背包/配色，共享骨骼与顶点）= 4。
- **预算**：LOD0 8,000 tris / 3 材质；LOD1 2,000；LOD2 500 或 billboard（>35 m 切 impostor）。**不带骨骼动画**；演出用"整体位移 + 摆动 + 灯光/对白/广播"（与 d2 一致）；如需 4 个关键姿态，使用刚性换件（头/臂）而非蒙皮。
- **用法**：每 hub 4–8 个（共 80 实例），群演用 InstancedMesh（同姿态同材质可合批）；静止 + 小范围 idle bob，耗 0 额外 draw。

### 3.7 6 个室内 hub（对应 `districts.js:7 FRONTAGES` 的 6 个 frontage）

| # | hub（现有 frontage） | 建议室内主题 | 放置模块数 | 目标 tris（LOD0 总量） | 入口 |
|---|---|---|---:|---:|---|
| 1 | cargo 自动物流港（motor 区） | 转运仓库：货架/传送带/叉车/发货台 | 28 | 45k | 街面卷帘门 |
| 2 | ice 冰矿提炼厂（night 区） | 冷库：霜管/气闸/样本柜 | 24 | 40k | 侧门 + 气闸 |
| 3 | farm 垂直农场（science 区） | 种植塔：苗床/喷淋/补光/环形坡道 | 26 | 48k | 温室门 |
| 4 | hab 中央公寓（hub 区） | 大厅：信箱/电梯/公告屏（来信墙） | 22 | 40k | 正门 |
| 5 | arcade 东街连廊（hub 区） | 连廊店铺 + 电台小屋（广播剧/来信） | 24 | 44k | 天桥两端 |
| 6 | atrium 广场圆厅（hub 区） | 中继控制室：City Pulse 总控台（d4 仪表在此） | 24 | 42k | 圆厅正门 |

- 共享 36 个室内 kit 模块（地板/墙板/天花/梁柱/门框/窗舱/楼梯/护栏/货架/柜/椅/桌/屏/灯带/管/风扇/管线/管线接头），单件 ≤ 2.5k tris，纹理进 district atlas。
- **流式**：室内为独立 40–60 m 单元，入口 15 m 内预载；进入后关闭室外远景 HLOD 层；目标 loading ≤ 150 ms（异步）或门帘淡入 0.4 s 遮罩。
- 6 个 hub 的主题色直接复用 frontage 颜色（`#ffb63a #54d1ff #99e568 #ff7751`），保持 1.4 `districts.js` 的识别系统。

### 3.8 3 个外环地貌与 20 个地标槽位（坐标/拓扑由 d9 定，这里给资产规格）

**3 外环地貌**（`outerTerrain.js` 已有 4 省过渡 `badlands()`：东沙丘/南盆地/西断崖 + 北道）：
| 地貌 | 现有代码 | 1.0 美术语汇 | 专属 kit |
|---|---|---|---|
| E 红沙横纹沙丘（风电场） | `badlands()` 的 `crests` 项 | 大尺度风纹、孤立风轮、电缆塔 | 风轮 3 件套 + 电缆塔 ×6 |
| S 古盆深井（矿场） | `basin/hollow` 项 | 阶梯矿坑、井架、传送斜廊、矿灯 | 井架 + 矿车轨 + 探照灯 |
| W 倾斜断崖（救援机库） | `escarpments.js` / `folds` | 层状断崖、垭口、机库半埋 | 断崖岩 + 半埋机库 + 风向袋 |
| N 深空天文台（现有 `SITES.N`） | `frontierPlan.js RING=175` | 山脊天文台、圆顶阵列 | 望远镜穹顶 + 天线阵 |

**20 地标槽位（LOD0 预算）**：
| # | 地标 | 来源 | LOD0 tris | # | 地标 | 来源 | LOD0 tris |
|---:|---|---|---:|---:|---|---|---:|
| 1 | 星舰+助推器 | `starship_stack`（现 62,996） | 63,000 | 11 | 通讯主碟 | `comm_dish`（现 208 → 升级） | 8,000 |
| 2 | 发射塔/夹臂 | `sol_tower` | 31,000 | 12 | 轨道观测台 | `telescope` | 12,000 |
| 3 | 龙门服务塔 | `gantry_service` | 33,700 | 13 | 货运吊装场 | `overhead_crane`（现 89,964 → 减面） | 42,000 |
| 4 | 观礼台 | `watch_deck` | 39,700 | 14 | 深井井架（新） | 新建 | 25,000 |
| 5 | 太空港门 | `spaceport_gate` | 15,700 | 15 | 风轮群（新，3 座） | 新建 | 22,000 |
| 6 | 生活穹顶群 | `habitat_dome` | 35,400 | 16 | 救援机库（新） | 新建（`sol_outposts` 派生） | 24,000 |
| 7 | 温室 | `greenhouse` | 25,400 | 17 | 深空天文台穹顶（新） | 新建 | 20,000 |
| 8 | 低温球罐列 | `cryo_tank` | 37,300 | 18 | 水冰塔（新） | 新建 | 22,000 |
| 9 | 中央广场 | `hub_plaza` | 8,200 | 19 | 风暴观测阵列（新） | 新建（`comm_dish` 升级） | 18,000 |
| 10 | LOX 站 | `lox_stand` | 21,100 | 20 | 残骸/坠毁着陆器 | `lander` | 19,600 |

- 1.0 地标 20 件合计 **523k tris**（其中现有/减面复用 392k，新建 6 件 131k）。
- **LOD**：地标 LOD0 ≤45k（#1 星舰例外 63k，远景必须切 LOD1 31k/LOD2 6k）；200 m 外 ≥24 px 高（L3 判据）。
- **剪影灯**：每个地标至少 1 条 `light_*` 发光带/信标（`heroLights` 阶梯），夜班 800 m 外可定位。

### 3.9 VFX / decal / 地形（18 套）

| 组 | 项 | 预算/说明 |
|---|---|---|
| 风暴 3 层 | 近层贴地沙幕、中层滚尘、远层沙墙（现状 `storm.js` 已有三层，见 `storm-layer-probe.js` 文档：高度/尺寸/顺风速度升序 + 视差） | CPU 粒子预算 2,400/5,000/8,000（`QUALITIES.stormParticles`），新层用纹理卡，≤ 12 张贴图（512²） |
| 天气 4 | 闪电（全屏闪白+电光）、日晕/沙暴 aureole（`sky.js:98` 已有）、尘卷风、尘暴前沿光柱 | 闪白 ≤ 2 帧、不超 clip 闸 |
| 尾迹 4 | 车辙/胎痕（`skids.js`）、扬尘、推进器烟柱、焊花 | 全部不写深度、不投影（`isLightSurface`）；注意 `src/fx/plume.js` 在 1.4.0 无 import（m16 审计），如复用需重新接入 |
| 发光 4 | 传送盘环（`pad_glow`）、赛门环、信标脉冲、晶体地环 | 走 `heroLights`/`padGlow` 阶梯 |
| 贴花 3 | 地面标识 decal（停车位/斑马线/引导箭头）、墙面编号、世界 UI 图标 | 1 页 2048² atlas |

**地形**：1.0 必须从单张 570 m 网格扩为 **clip-map 环**（建议 5 环：0–64 m @0.7 m、64–160 m @1.4 m、160–360 m @2.8 m、360–760 m @5.6 m、760–1,600 m @11.2 m）→ 可见三角面约 30 万（与现状 26.5 万同量级）；沙纹 1024² 程序纹理（现有 `makeSandDetail(1024)`，`terrain.js:113`）保留。碎石场按 `128 m` 流式瓦片 + 47 m 子瓦片 LOD（现有范式外推；4 km² 约 40,000 颗，剔除 132 m 后同屏 ≤ 3,000）。

---

## 4. LOD / 实例化 / 材质图集策略

### 4.1 现状 vs 目标（一张表看清要建什么）

| 能力 | 1.4.0 现状 | 1.0 目标【提议】 |
|---|---|---|
| LOD | 仅碎石（`THREE.LOD`，`terrain.js:1524`）；建筑/地标/车辆全 LOD0 | 全静态资产 3 级 LOD + HLOD；切距 35 / 100 / 250 m（滞回 5 m） |
| 实例化 | 仅碎石 `InstancedMesh`（8,900）与 markers/guidance（22 marks） | 街道/道具/窗格/标牌/群演全部 InstancedMesh；按"模块×材质桶"合批 |
| 流式 | 无：启动时 `buildBase` 一次加载 65 个模型（`props.js:125`） | 128 m 瓦片，常驻 5×5、预取 7×7；异步 fetch + 分帧 upload |
| 纹理 | 209 张 PNG/JPG 直读，190+ MB raw RGBA | per-district atlas + KTX2（BC7/BC5 或 ASTC 4×4）→ 161 MB 含 mip |
| 材质名 | 198 | ≤ 80（12 family，§2.4） |
| 合并 | `mergeInto` 每模板按材质合并；实例仍独立 draw | 模板 + LOD 共享 buffer；实例 `InstancedMesh`；每瓦片 HLOD 1–2 材质 |
| 自带压缩 | 无（`VERIFICATION.md:251` 明确未接） | `gltfpack`/`gltf-transform`（meshopt + KTX2）进构建 |

### 4.2 LOD 规则（写入 `src/world/lod.js`【提议】，参照 `createStones` 范式）

| 带宽 | 距离（相机→包围球中心） | 三角面比 | 材质 | 说明 |
|---|---|---:|---|---|
| LOD0 | 0–35 m | 1.00 | 完整材质（atlas 页内） | 近景全细节；车/玩家所在瓦片强制 LOD0 |
| LOD1 | 35–100 m | 0.30 | 同 atlas 页 | 去掉铆钉级倒角/内部件，保留轮廓 |
| LOD2 | 100–250 m | 0.08 | 同页 | 剪影 + 大色块；窗格用发光贴图而非 shader |
| HLOD | 250–520 m | 0.01（每 128 m 瓦片 1–2 mesh） | 2 材质（atlas 页） | 整片城区烘焙为 1 个合并 mesh；>520 m 剔除或 billboard 带雾 |
| impostor | >520 m（仅地标） | 12–40 tris | 1 | 星舰/塔/地标用 2.5D 剪影卡片，保持 L3 的 24 px 判据 |

- **滞回**：进/出阈值差 5 m；切换在 `update()` 内按包围球中心（与 `shadow_budget` 同一量法）；每帧最多切换 32 个 LOD 组，避免尖峰。
- **LOD 生成**：Blender 端减面（Decimate collapse 0.3/0.08）后人工校轮廓；或用 `Batch` 以更低 `segs` 重跑（`sol_flight.Batch` 现成）。**禁止**用自动减面生成 HLOD——HLOD 直接按瓦片合并 LOD2 并烘焙顶点色。
- **粒子/草/碎石**：沿用现有 `THREE.LOD` 分瓦片范式；碎石场 `STONE_CELL 47 m` 内 LOD 切 45 m/剔除 132 m 可原样复制到 1.0 瓦片。

### 4.3 流式瓦片（与 d9/d12 对齐）

- **瓦片**：128 m × 128 m（= 现有 `STONE_CELL 47 m` 的 ~2.7 倍、街道模数 16 m 的 8 倍）；4 km² → **244 瓦片**；常驻 5×5=25（0.41 km²，相机 ±320 m）；预取 7×7=49（0.80 km²）。
- **每瓦片内容**：LOD0/1/2 模块实例 + HLOD mesh + 地表装饰 + 碰撞/可放置信息；**不含地形**（地形走独立 clip-map）。
- **每瓦片预算**：压缩后 ≤ 1.2 MB；三角面（LOD0+1 全亮）≤ 90k；HLOD ≤ 2k/瓦片；材质 ≤ 2 页 atlas；加载解码 ≤ 60 ms（Web Worker【提议】，现状未用 Worker）。
- **切换策略**：进入预取环 → 异步 fetch + `createImageBitmap`/GLB 解析 → 下一帧上传 ≤ 1 瓦片 → 新旧交叉淡入 0.25 s（HLOD→LOD 的 pop 遮罩）；任何单帧 hitch ≤ 16 ms。
- **内存回收**：LRU 保留 49 瓦片；离场瓦片 `dispose()` geometry（纹理常驻 atlas 不释放）。

### 4.4 实例化规则（专治 G3）

- **静态 kit 实例**：同一模块（如 `street_lamp_a`）× 近 5×5 瓦片内所有实例 → 每个模块 × 材质桶 1 个 `InstancedMesh`；实例矩阵 + 实例色（`setColorAt`，碎石已在用）。24 街道模块 × 1.5 桶 ≈ **36 draw/帧**（vs 克隆 2,400 draw）。
- **窗格/室内**：窗带统一为建筑 atlas 的发光通道（不额外 mesh）；室内道具按 36 模块建 6 个 hub 的静态合并 mesh（每 hub 1–2 材质 = 1–2 draw）。
- **群演 NPC**：同一替身同姿态合并 InstancedMesh；每 hub 4–8 实例 → ≤ 8 draw。
- **交通车**：8 辆远景车流用 3 个 LOD1 模型 × InstancedMesh（每辆独立矩阵），≤ 6 draw。
- **例外（不实例化）**：玩家用 RD-06/T-8、5 辆可切换载具（细节/涂装/物理独立）、6 个 frontage 锚点楼（各有独立招牌/玻璃 shader）、星舰与发射塔（动画/分离节点）。

### 4.5 材质图集 + KTX2（G1 的解）

**现状事实**：209 张图 192.6 MB raw（+mip 256.8 MB），其中 3 个 CC0 资产占 71.4 MB，17 张 1024² 占 71.3 MB（各自独立、无共享）。**目标**：

| 图集页 | 数量 | 尺寸/格式 | 含 mip 占用 | 服务对象 |
|---|---:|---|---:|---|
| 城区 atlas | 6（每城区 1 对 BC7 基色+AO+粗糙 打包 + BC5 法线） | 2048² | 67.1 MB | 该城区全部建筑/街道/室内/招牌 |
| 共享 kit atlas | 2 对 | 2048² | 22.4 MB | 跨城区道具/街道/车辆模块 |
| hero atlas | 4 对 | 2048² | 44.7 MB | 星舰/塔/车辆/地标（替代现 1024 单图） |
| 招牌/UI decal | 2 页 BC7 | 2048² | 11.2 MB | 中英 atlas + SDF 也可 |
| VFX/noise | 8 张 RGBA | 512² | 11.2 MB | 尘幕/闪电/烟/光斑 |
| 地形 detail | 3 张 BC | 1024² | 4.2 MB | albedo/normal/rough |
| **合计** | **约 40 页** | — | **160.8 MB** | vs 现状 256.8 MB（-37%），资产 ×4.5 |

**规则**：
1. 一页 2048² BC7 = 4 MB，BC5 法线 = 4 MB（含 mip ×1.33）。**默认 1024² 单图不再新增**；单资产 hero 例外需审批（≤ 2048²）。
2. 贴图由 `rsbtex.py` 的 11 个 forge 产出（steel/tps/burnt/panel/concrete/weave/stripe/decal/sign_face/placard/boulder…），**新增 forge 而不是新增手绘图**；同 forge 输出直接分配进 atlas。
3. UV：建筑/街道模块 UV 以米为单位（`mat_pbr` 要求，`rsbkit.py:80` 注释），atlas 打包前统一缩放；每模块 ≤ 2 个材质页。
4. 压缩管线：`gltf-transform` / `gltfpack`（meshopt 量化）+ `toktx --t2`/`basisu` 生成 `.ktx2`，运行时用 `KTX2Loader` + `MeshoptDecoder`（Three 0.169 自带 addons，需在 `assets.js:3` 注册；`VERIFICATION.md:251` 的"刻意未接"在 1.0 必须翻案）。
5. 降级链：WebGL2 无 ASTC → BC7/BC5（桌面）+ fallback RGBA8（≥ 手机/SwiftShader 软渲染只跑 QA）；atlas 页数按档位：std 用同 atlas 的低 mip 截断（只上传 mip≥1，面积 1/4）或独立 1024² 页，hi/ultra 全页。

### 4.6 draw call 预算推导（从现状实测出发）

现状实测（hi 1080p，hub 机位，`config.js:20` 注释）：**2,265 draw = 主 pass ~1,031 + shadow 1,234**；开阴影预算后 **1,673 = 主 ~1,156 + shadow 517**。0.19 km² 的基地在 2,265 draw 下 = 47.1 fps（该尺机器），即**每 100 draw ≈ 2.1 fps** 的粗斜率（该机）；要把 4.0 km² 的 hi 档稳在 60 fps，必须让**每帧可见 draw ≤ 1,900**——与今天开阴影预算后的 1,673 同量级，靠的是：

1. 城区/道具实例化：建筑 6 锚点 → 60 栋；若克隆 60×8=480 draw → 实例化后 ≤ 120 draw（每模块×桶）。
2. 远景 HLOD：250 m 外每 128 m 瓦片 1–2 draw（≈ 12 瓦片 ×2 = 24 draw），而不是每栋楼。
3. 阴影预算按流式单元重算（每 60 m 阴影盒只罩相机周围 2×2 瓦片；`shadow_budget` 的 `big/tall/near` 规则 + 每单元 `always` 集合缓存）→ shadow draw 目标 ≤ 450（hi）。
4. 招牌 atlas 合批：同屏 ≤ 2 draw（现每楼 3 张动态 canvas 材质 → 18 draw/6 楼）。
5. LOD1/2 面数比 0.30/0.08：中景 35–100 m 的 12 栋楼从 12×15k=180k → 54k。

**每帧目标表【提议】**：

| 档 | 分辨率 | 主 pass draw | shadow draw | 总 draw | 三角面 | 目标机器/fps |
|---|---:|---:|---:|---:|---:|---|
| std | 1280×800 / 1920×1080 | ≤ 850 | ≤ 250 | **≤ 1,100** | **≤ 1.0 M** | Steam Deck 800p ≥ 40–50；GTX 1650 1080p ≥ 60 |
| hi | 1920×1080 / 2560×1440 | ≤ 1,450 | ≤ 450 | **≤ 1,900** | **≤ 2.0 M** | RTX 4060 Laptop / RX 7600S ≥ 60 |
| ultra | 3840×2160 | ≤ 1,950 | ≤ 650 | **≤ 2,600** | **≤ 3.2 M** | RTX 4080+ ≥ 60 |

**三角面分解（hi 档 1.53 M 规划值，向下兼容 2.0 M 上限）**：

| 项 | std | hi | ultra | 依据 |
|---|---:|---:|---:|---|
| 地形 clip-map | 0.12 M | 0.30 M | 0.42 M | 5 环，§3.9 |
| 近景建筑/道具（LOD0–1） | 0.28 M | 0.55 M | 0.85 M | 2 城区可见部 |
| 中景 LOD2 + HLOD | 0.12 M | 0.35 M | 0.60 M | 3 城区 |
| 碎石/岩石（实例） | 0.05 M | 0.12 M | 0.22 M | 同屏 ≤3,000 颗、80→20 tri |
| 车辆 + NPC + 模块 | 0.08 M | 0.12 M | 0.18 M | 14 车 + 80 NPC impostor/LOD |
| VFX / 粒子 / 光束 | 0.04 M | 0.08 M | 0.12 M | 粒子池按档 |
| 天空/远景 impostor | 0.01 M | 0.01 M | 0.02 M | 球幕 1 draw + 卡片 |
| **合计** | **0.70 M** | **1.53 M** | **2.41 M** | 均低于上限 1.0/2.0/3.2 M |

### 4.7 VRAM / 内存预算【提议】

| 项 | std | hi | ultra | 说明 |
|---|---:|---:|---:|---|
| 纹理（GPU，含 mip） | 64 MB（atlas 低 mip 截断） | 161 MB | 161 MB | §4.5 |
| 几何缓冲（活跃瓦片 + 共享） | 60 MB | 120 MB | 140 MB | 25 瓦片 ×≤1.2 MB≈30 MB + 共享/车辆/地形 |
| 渲染目标 | 70 MB | 120 MB | 220 MB | 2×RGBA16F + 2×Depth32 @3.0 MP = 72 MB；bloom/ssao 半分辨率 ~24 MB；shadow 2048² = 16.8 MB（ultra 4096² = 67 MB）；env cube+PMREM ~10 MB |
| 估算总 VRAM | ≤ 700 MB | **≤ 1.2 GB** | ≤ 2.0 GB | 含驱动余量 |
| 进程 RSS 上限 | 1.5 GB | 2.2 GB | 2.6 GB | Electron + JS 堆 + 解码缓存 |
| 资产库盘（几何+KTX2） | — | **192 MB** | — | 31（几何）+161（纹理）；音频/视频另计（d11） |

**对照现状**：现 1.4.0 纹理 raw 192.6 MB（+mip 256.8）、几何 39.7 MB、渲染目标（hi 3.0 MP 等效 ~72 MB + shadow 16.8 MB）≈ 385 MB 显存；1.0 在资产 ×4.5 的情况下做到 ≤1.2 GB（+3×）且每帧可见集不随世界面积增长。

### 4.8 加载与流式预算【提议】

| 指标 | 现状 | 1.0 目标 |
|---|---:|---:|
| 冷启动→可交互 | 10.0 s（SwiftShader，几何构建为主）；热 1.2 s | ≤ 8 s 冷 / ≤ 2.5 s 热（参考机 4 核）；首包 ≤ 18 MB 压缩（共享 kit + 1 城区 + 1 邻区） |
| 瓦片加载 | — | ≤ 1.2 MB/瓦片、解码 ≤ 60 ms、单帧 hitch ≤ 16 ms、单帧上传 ≤ 1 瓦片 |
| 进入室内 hub | — | 预载 15 m 触发；切换 ≤ 150 ms 或 0.4 s 遮罩淡入 |
| 首屏可玩距离 | 一次 `Promise.all` 65 个模型 | 菜单 → 驾驶 ≤ 2.5 s（热）；进入新城区无 > 16 ms 卡顿（CDP 长帧采样） |

---

## 5. 批量生产管线（Blender + 程序化）

### 5.1 现有工具清单（本 VM 核对）

| 资产 | 路径 | 规模/能力 | 备注 |
|---|---|---|---|
| Blender 资产脚本 | `tools/blender/*.py` | **46 个文件 / 18,865 行** | 无 "Sculta" 脚本（全仓 grep 无命中）；1.4 的 `sol_*` 是现行代际 |
| 共享建模 kit | `tools/blender/rsbkit.py` | 28 KB，**39 个函数**：`mat/mat_pbr/mat_decal`、`uv_cube/canon_polys`（可复现）、`rbox/ball/cyl/cone/torus/shell/band/limb/ring_set`、`export()`（`rsbkit.py:519`，`PYTHONHASHSEED=0` 重执行守卫） | `RSB_OUT` 可重定向输出（验证跑不覆盖发布 GLB） |
| PBR 贴图锻造 | `tools/blender/rsbtex.py` | 44 KB，**11 个 forge**：`steel_maps:75`、`tps_maps:123`、`burnt_maps:147`、`panel_maps:161`、`concrete_maps:205`、`weave_maps:243`、`stripe_maps:265`、`decal_maps:301`、`sign_face_maps:330`、`oxidiser_placard_maps:449`、`boulder_maps:557` (+ helpers) | 以米为单位、严格周期、像素/米统一光栅；PNG 写 `/tmp/rsb_tex` + manifest；**开发机 host 侧 python3 跑，不进 Blender** |
| 批次网格构建 | `tools/blender/sol_flight.py` | `PALETTE 19` 色、`Batch`（按 (材质,name) 累 verts/faces，`sol_flight.py:69`）、`export(name):162` | 1.4 的 `sol_districts/sol_outposts` 用的就是它 |
| 1.4 街区 | `tools/blender/sol_districts.py` | 6 栋楼 + `skywalk` = **67,460 tris / 127,604 verts**，3.4 MB GLB，**0 贴图** | 每栋 ~11k tris、按 `PALETTE` 上色、窗/灯名走 `light_room`/`sol_glass` 等 |
| 1.4 外环站 | `tools/blender/sol_outposts.py` | 4 站 kit = 66,298 tris / 109,290 verts | 12 材质名 `post_*` |
| 1.4 载具/塔 | `sol_rover.py / sol_truck.py / sol_tower.py / build_starship.py / sol_kite.py` | 58,456 / 32,720 / 31,052 / 62,996 / 10,496 tris | 0 贴图 |
| 首代批量 | `tools/blender/build_assets.py` | 13 个首代资产（`build_habitat_dome/build_greenhouse/build_launch_tower/build_starship/build_rover/build_solar_array/build_comm_dish/build_cryo_tank/build_lamp/build_rocks/build_crystal/build_gate/build_lander`），含 `export()` 退出码契约（`:134`） | `npm run assets` 入口；文档说明不再负责 1.4 新资产 |
| 预览 | `tools/blender/preview.py` | 4 KB | 可扩展为转台/目标帧渲染 |
| 导入闸门 | `tools/cc0-conform.mjs`（R1 尺度/R2 预算/R3 发光白名单/R3b 调色/R4 碰撞派生）、`tools/audit_double_sided.mjs --check`、`tools/primitive_census.mjs --check`、`tools/glb_repro_pair.py`（0/1/3 退出码）、`staging/cc0/INTAKE.md` | 现成的"入口规则" | 1.0 新资产沿用同一哲学 |
| 测试资产 | `tools/logs/`（240 项） | 含 `cc0-conform` 实测、clip 扫描、census 等 | 引用前注意日期（部分早于 1.4） |

> **口径提醒**：`vendor/three`、`dist/`、`node_modules/` 本 VM 不存在（无 node）；本管线所有构建命令需在有 Blender + Node 的机器上跑。本文交付的 Python 审计脚本只用 stdlib，可在任何环境复跑。

### 5.2 目标管线：8 道工序（每道有输入/输出/闸门）【提议】

```
① 概念/目标帧  →  ② 模块定义(spec)  →  ③ Blender 批量生成  →  ④ 贴图 forge + atlas
      ↑                                    │                      │
      └──── ⑧ 目标帧验收 ←— ⑦ 入库闸门 ←— ⑥ LOD/量化/KTX2 ←— ⑤ UV/法线/顶点色
```

| 步 | 工具（新增/改造） | 输入 | 输出 | 闸门（自动） |
|---|---|---|---|---|
| ① 目标帧 | `tools/art_target_frames.mjs`（新，复用 `cdp-phase-shot.mjs`/拍照模式） | 相机装置表（F1–F6） | 1920×1080 PNG + 直方图 JSON | clip ≤ 0.5%、below45=0、色相占比 |
| ② 模块 spec | `tools/art_spec/*.json`（新；每模块 id/尺寸/材质族/tris 预算/atlas/lod） | GDD 表（§3） | spec 文件（single source of truth） | JSON schema 校验；预算字段必填 |
| ③ 批量生成 | `tools/blender/kit_*.py`（新，基于 `rsbkit` + `sol_flight.Batch`）；`tools/blender/kit_common.py`（LOD/命名/导出） | spec | `*.glb`（LOD0/1/2 分文件）+ manifest | `glb_repro_pair.py` rc=0；`audit_double_sided --check`；`art_budget_check.py` 0 fail |
| ④ 贴图 forge + atlas | `rsbtex.py` 扩展 `atlas_pack()`；`tools/blender/bake_atlas.py`（新） | spec 的 UV/材质 slot | `atlas_<district>_{bc,n}.png` + KTX2 | 页数 ≤ 40；单页 ≤ 2048²；每模块 ≤ 2 页；色板规则（L1） |
| ⑤ UV/细节 | `rsbkit.mat_pbr`（米制 UV）、`surface_detail.js`（2.6 m 模数 shader，无需 UV） | 模块 | — | 无 UV 拉伸（每模块 UV 面积检查 > 0.85）；`cc0-conform R3` 发光白名单 |
| ⑥ LOD/量化/KTX2 | `tools/art_lod.py`（新：Blender 减面/低段重跑）；`gltf-transform` / `gltfpack` + `toktx`/`basisu`（新依赖，写入 package.json devDeps 或独立 `tools/art/`） | LOD0 GLB + PNG | `*.lod1.glb`, `*.lod2.glb`, `.glb`(meshopt) + `.ktx2` | LOD 面数比 0.30/0.08 ±10%；量化后视觉 diff（`tools/glb_repro_pair.py` 思路）；KTX2 可解码 |
| ⑦ 入库闸门 | `tools/art_budget_check.py`（本目录交付，移入 `tools/`）、`glb_art_audit.py`、`audit_double_sided.mjs --check`、`primitive_census.mjs --check`、`cc0-conform.mjs` | GLB | PASS/FAIL 行 + 退出码 | 任一 FAIL → 不写入 `public/assets`（仿 `tools/sync_dist.sh` 的拒绝执行模式） |
| ⑧ 目标帧验收 | ① 的脚本 + `hud-audit-probe.js`、`cdp-clip-sweep.mjs`、`cdp-tour-audit.mjs`、`cdp-frame-cost.mjs` | 发布构建 | 报告 | §8 全部阈值 |

**工具改造点（只读映射，见 §9）**：
- `src/world/assets.js`：注册 `KTX2Loader`/`MeshoptDecoder`；`loadModel()` 增加 LOD 选择与 atlas 材质表；`unstub()` 保留。
- 新增 `src/world/lod.js`（`THREE.LOD` 管理器 + 瓦片流式）、`src/world/instancing.js`（按模块×材质桶合批）、`src/world/district_layout.js`（60 栋楼布局数据）。
- `src/world/props.js`：`put()` 的新实例走 instancing 队列而不是 `cloneModel`；`mergeInto` 继续服务锚点楼/模板。
- `src/world/districts.js`：`signMaterial` 改为 atlas UV 查表；`glaze` 发光窗带保留。

### 5.3 命名与目录约定【提议】

- 源文件：`tools/blender/kit_<family>.py`（family ∈ facade/roof/airlock/interior/street/sign/prop/vehicle_mod/npc/landmark/vfx）；每个脚本 `build_variant(i)` + `if __name__ == '__main__'` 循环导出。
- GLB：`public/assets/kit/<family>_<variant>[_lod1|_lod2].glb`；hero 仍在 `public/assets/*.glb`（保持 `loadModel('starship_stack')` 兼容）。
- 图集：`public/assets/atlas/<district>_bc.ktx2`、`<district>_n.ktx2`；manifest `public/assets/atlas/manifest.json`（页→UV 矩形→材质槽）。
- spec：`tools/art_spec/<family>.json`（id、尺寸 m、tris 预算、材质族、atlas 槽、lod 比、碰撞脚印）。
- 旧根 GLB 的 10 个未加载资产：能复用者改名迁移（`arch→landmark_arch`、`tank_farm→landmark_tankfarm`）；不用的从 `public/assets` 移出（不进仓库体积）。

### 5.4 闸门脚本（本目录已交付，可直接 `cp` 到 `tools/`）

```bash
# 1) 资产库基线（只读，stdout 表格）
python3 glb_art_audit.py --json baseline.json > art_baseline.txt

# 2) 单资产预算闸（退出码 1 = 有违规，可直接进 CI）
python3 art_budget_check.py ../../../public/assets/*.glb; echo "rc=$?"     # 1.4.0: 有 FAIL -> rc=1

# 3) 仅加载集（切片/1.0 发布口径）
python3 art_budget_check.py $(cat loaded_files.txt) > art_budget_current.txt; echo "rc=$?"
```

闸门的判负例子（1.4.0 现状，见 `art_budget_current.txt`）：`overhead_crane: tris 89964>30000; verts 77576>40000; kb 7156>5120; tex 25.2>6`、`astronaut: tris 48610>12000`、`sol_rover: tris 58456>45000`、`starship_stack: tris 62996>45000`、`drum_crate: tex 16.2>6`、`spaceport_gate: tex 12.0>8`、`watch_deck: tex 10.5>8`。**这些是 1.0 返工清单，不是切片阻塞项**（切片只对"新增/改造过的资产"执行闸门，存量给 6 周豁免窗口）。

### 5.5 生产速度模型（人日假设，供主协调者复核）

| 项目类别 | 单位人日 | 依据 |
|---|---:|---|
| 已有生成器上的变体模块 | 0.5–0.75 | `sol_districts.py` 27 KB / 6 栋 = ~11k tris/栋，1.4 一周内成建制 |
| 新 family kit 模块 | 1.0–1.5 | 需新几何逻辑 + UV + LOD + 入库 |
| hero 载具（新建） | 8 | 建模 + 内构 + 涂装材质槽 + LOD + 碰撞标定 |
| 地标 | 4 | 剪影 + 细节 + 2 级 LOD + 贴图/顶点色 |
| NPC 替身 | 1 | 共享基底改件 + LOD + 3 材质 |
| VFX/decal | 2 | 贴图/卡片 + shader 参数 + 实测 clip |
| 纹理/图集页 | 1 | forge 复用 + atlas 打包 + KTX2 |
| 管线工具 | 45（一次性） | LOD/atlas/KTX2/预算/预览/清单 |

---

## 6. 分阶段交付与人日

### 6.1 P0 · 15 分钟切片美术子集（2 周，15.0 人日）

对齐 d5 的切片（"第一夜·风暴前夜"，街区以 d5 最终选定为准；下列资产对 6 个候选街区通用，推荐 **hub 中央广场 + 东街连廊**）。

| # | 交付 | 数量/规格 | 人日 | 验收 |
|---:|---|---|---:|---|
| 1 | 室内 hub shell v1（广场圆厅或东街连廊，12 模块） | 12 模块 ≤2.5k tris 各；1 个可进入房间 18×12 m；入口门头与暖窗 | 3.5 | 从街面可走入（碰撞/门洞）；室内帧 below45=0；≤8 draw |
| 2 | NPC 替身 4 姿态 × 2 装 | LOD0 ≤8k / LOD1 ≤2k；站/招手/搬运/指向 | 2.0 | 8k 预算 PASS；35 m 外切 LOD1 无 pop |
| 3 | 招牌 atlas v1（6 招牌 + 风暴 3 级警示） | 1 页 2048² BC7（中英同页分条）；`sign_panel` 材质 + 发光通道 | 1.5 | 同屏 ≤2 draw；中英切换 0 重载；夜 clip ≤0.5% |
| 4 | 风暴锋面 VFX/灯光 pass | 三层尘幕卡片（512²×4）、闪电闪白、雾/曝光目标帧 F5 调参 | 2.5 | F5 达标：D50 各向异性、clip ≤0.5%、fps ≥0.75×晴 |
| 5 | 黄昏灯光/调色目标帧 F1、F3 | 1920×1080 hi；直方图 + 目标帧报告 | 1.5 | 色相/对比/clip 闸全过；F1 车高 12.4%±1 |
| 6 | 载具模块美术：货舱 pod + 绞盘 | 各 ≤2.5k tris，挂点按 d1 槽位；配合一次 Rig Lab 换装 beat | 1.5 | 换装后车辆总 tris ≤45k；挂点零穿插 |
| 7 | 1 个地标剪影升级（风暴观测阵列或货运吊装场） | `comm_dish` 208→8k 或 `overhead_crane` 89,964→42k | 1.5 | 200 m 外 ≥24 px 高；LOD1 达标 |
| 8 | LOD/prefab 工具 v0 | 1 栋参考楼 + 1 组街道道具的 LOD1/2 与 InstancedMesh 合批样例 | 1.0 | 同屏 draw 降 ≥40%；无视觉回归 |
| | **合计** | | **15.0** | 2 周 = 1 美术 ×10 天 + 0.5 技术美术 ×10 天 |

**P0 同时做的"零人日"动作**：把 `glb_art_audit.py` / `art_budget_check.py` 复制进 `tools/`；把本目录 `budgets_3a.json` 的 `per_asset_classes` 作为切片新增/改造资产的闸门阈值；把 `docs/` 里过时的画质/地形数字更正（G6，0.25 人日）。

### 6.2 P1 · 6 周垂直切片美术（≈ 60 人日）

| 交付 | 内容 | 人日 |
|---|---|---:|
| 1 个完整城区 kit（hub 或 launch） | 外墙 12 + 屋顶 5 + 气闸 5 + 街道 12 + 室内 hub 2 个 + 招牌全集 | 12.5 |
| 地标 3 个 | 发射塔/星舰/观测台等（含 LOD + 剪影灯） | 8.0 |
| LOD/HLOD + atlas/KTX2 管线 v1 | 工具：`art_lod.py`、atlas 打包、KTX2 链路、`assets.js` loader 接入、`lod.js`/`instancing.js` 原型 | 12.0 |
| NPC 替身 +5（累计 9） | 复用基底 | 4.0 |
| 载具：1 新车型 + 4 模块 | 如 Recovery 牵引车 + 绞盘/吊臂/电池/货舱 | 7.0 |
| VFX：City Pulse 反馈 + 风暴 2 事件 | 5 量表视觉（电/水/氧/热/信任）与风暴预警/雷击 | 6.0 |
| 目标帧 F2/F4/F5 | 3 张 1920×1080 + 报告 | 4.0 |
| 返工/评审 10% | | 5.5 |
| **合计** | | **~59.0** |

**P1 退出门槛**：1 城区在 hi 档 ≤1,900 draw / ≤2.0 M tri / ≥60 fps（参考 GPU）；atlas+KTX2 后纹理驻留 ≤60 MB（该城区）；LOD 切换无可感知 pop（盲测）；3 张目标帧过闸。

### 6.3 P2 · 1.0 里程碑（美术/技术美术 489.4 人日）

| 工作包 | 数量 | 单位人日 | 小计（人日） |
|---|---:|---:|---:|
| 建筑外墙/结构 kit | 24 | 1.5 | 36.0 |
| 屋顶/檐口/设备帽 | 10 | 0.75 | 7.5 |
| 气闸/雨棚/连廊 | 10 | 1.25 | 12.5 |
| 室内 kit | 36 | 1.0 | 36.0 |
| 街道 kit | 24 | 0.9 | 21.6 |
| 招牌/导视 | 12 | 0.5 | 6.0 |
| 道具/杂物 | 40 | 0.5 | 20.0 |
| 载具 新建 3 | 3 | 8.0 | 24.0 |
| 载具 现有 2 升级（LOD/减面） | 2 | 3.0 | 6.0 |
| 载具模块 | 12 | 0.75 | 9.0 |
| NPC 替身 | 20 | 1.0 | 20.0 |
| 地标 | 20 | 4.0 | 80.0 |
| VFX/decal | 18 | 2.0 | 36.0 |
| 建筑/城区装配（54 新栋 + 6 锚点重排） | 54 | 0.5 | 27.0 |
| 纹理图集 | 24 | 1.0 | 24.0 |
| 管线工具（LOD/atlas/KTX2/预算闸/预览/清单） | 1 | 45.0 | 45.0 |
| 目标帧/调色/灯光（F1–F6 + 迭代） | 6 | 2.5 | 15.0 |
| 小计 | | | **425.6** |
| 返工/法务/入库 QA 15% | | | 63.8 |
| **合计** | | | **489.4 人日** |

- **团队换算**：4 名美术/技术美术 ×22 人日/月 → **5.6 个月**；6 名 → **3.7 个月**。不含程序（d12）、音频（d11）、叙事/文案（d2）、QA 工具（d16）。
- **关键路径**：纹理/图集 + LOD 管线（45+24 人日）必须在第 1–2 个月完成，否则后面 60 栋楼与 20 地标无法入库；地标（80 人日）次之；建筑装配可用程序化布局（`district_layout.js`）压缩。

### 6.4 2A 回落方案（若 3A 门槛/融资未过，180 人日）

| 维度 | 3A 目标 | 2A 回落 | 省下 |
|---|---|---|---|
| 面积/城区 | 4.0 km² / 6 城区 | 1.2 km² / 3 城区（hub、launch、industry） | 城区 6→3（-50%） |
| 模块 | 231 唯一 / 156 kit | 110 唯一 / 70 kit | 约 -55% |
| 地标 / 室内 / 载具 / NPC | 20 / 6 / 5 / 20 | 8 / 2 / 3 / 8 | — |
| 纹理 | 6×2048 atlas + KTX2（161 MB） | 3×1024 atlas + KTX2（≤ 70 MB） | -56% |
| 每帧预算 | hi 1,900 draw / 2.0 M | hi 1,400 draw / 1.4 M | — |
| 人日 | 489.4 | 约 180 | -63% |

---

## 7. 15 分钟切片美术验收清单（可直接贴进切片任务单）

**必须到场（P0 结束时截图/数据）**
1. F1/F3 两张 1920×1080 hi 目标帧（拍照模式或 CDP），附直方图（暖 ≥55%/冷 ≤25%/clip ≤0.5%/below45=0）。
2. 室内 hub：从街面走到室内再出来，全程无穿模、无 >16 ms 卡顿；室内外切换 ≤0.4 s 遮罩。
3. NPC 替身 8 个（4 姿态×2 装）站在 hub 与街口，LOD0→LOD1 在 35 m 切换不可见 pop。
4. 招牌 6+3 种：中英切换、夜间发光不爆（clip ≤0.5%）、同屏 ≤2 draw。
5. 风暴锋面 F5：D50 顺风 ≥180 m / 横风 ≤125 m（各向异性仍在），fps ≥ 0.75× 晴天。
6. 载具换装（货舱/绞盘）一次 beat：换装前后车辆总 tris ≤45k、挂点零穿插、draw +≤4。
7. 1 个地标（comm_dish 或 crane）升级后 200 m 外 ≥24 px 高、LOD1 面数 ≤40%。
8. LOD/实例化样例：同屏 draw 相比克隆方案下降 ≥40%，且 `art_budget_check.py` 对新资产 0 fail。
9. 所有新增/改造资产过 `glb_repro_pair.py`（rc=0）与 `audit_double_sided.mjs --check`（rc=0）。
10. 切片新增/改造资产全部过预算闸、合计 ≤ 3 MB（压缩后）；存量 18 个超标 GLB 不进切片硬闸，但有 6 周整改窗口。

**明确不做（切片期）**
- 不做全城 6 城区 kit、不做 20 地标、不做 5 车、不做 KTX2 全量转换（只做 1 页样例 + 工具骨架）、不做 4K 贴图、不做角色动画。

---

## 8. 验收标准（可测、可判负）

### 8.1 资产级闸门（自动，退出码判负）

| 闸门 | 命令（现有/本目录） | 阈值 | 现状（1.4.0） |
|---|---|---|---|
| 单资产预算 | `python3 art_budget_check.py <glb...>` | 按 §1 / `art_budget_check.py:DEFAULT_BUDGETS`：tris/verts/KB/最大贴图/材质数/纹理 MB 全过 → rc=0 | **23 PASS / 18 FAIL**（`art_budget_current.txt`） |
| 资产库基线 | `python3 glb_art_audit.py` | 加载集：几何 ≤ 35 MB、纹理页 ≤ 40、最大 2048²、材质名 ≤ 80、唯一 LOD0 tris ≤ 1.45 M（含 LOD 全量 ≤ 1.95 M） | 几何 39.7 MB、209 图、198 材质名、0.93 M tris |
| 双面剔除白名单 | `node tools/audit_double_sided.mjs --check` | rc=0（表不漂） | 现有闸（`VERIFICATION.md` 源码闸） |
| 图元普查 | `node tools/primitive_census.mjs --check` | rc=0（无未登记 `new THREE.*Geometry`） | 现有闸 |
| 可复现构建 | `python3 tools/glb_repro_pair.py <glb> -- <builder>` | rc=0（0 逐字节同 / 1 索引漂 / 3 仅 float 漂）；新 builder 必须 0，已知 `launch_tower` 例外可记豁免 | 工具已存在（`VERIFICATION.md` 提到未接入写侧） |
| CC0 入口规则 | `node tools/cc0-conform.mjs <glb...>` | R1 尺度 / R2 预算 / R3 发光白名单 / R3b 调色 / R4 碰撞派生 全 PASS | 现有工具（针对 4 个 CC0 候选） |
| 发光材质 | `art_budget_check.py` 扩展（待加）或 grep | 发光材质名 ∈ {light_*, pad_glow, plant, crystal_mat} | 现有规则在 `props.js:146–172` |
| 命名/spec | `tools/art_spec/*.json` schema | 每模块有 id/tris 预算/材质族/atlas/lod | 新增 |

### 8.2 目标帧 / 视觉闸门（F1–F6 逐帧）

| 指标 | 阈值【提议】 | 量法/现有工具 |
|---|---|---|
| clip（过曝像素占比） | **≤ 0.5%** | `tools/cdp-clip-sweep.mjs` 的 `CLIP_MAX = 0.5`（现成）；66 帧扫描，逐格 raycast 归因 `cdp-clip-owner-probe.mjs` |
| 最暗档像素 | 0（黑位不死黑） | `tools/cdp-camera-hold.mjs` 的直方图读数（现成，判据 clip=0、最暗档 0 像素） |
| 对比度 | 文本/面板 `below45 = 0`；HUD min ≥ 5.5 | `tools/hud-audit-probe.js`（现成） |
| 主体占屏 | 静止时车高 **12.4% ± 1**；加速损失 `totalPctLost ≤ 5`（现标准 15） | `hud-audit-probe.js` drive 档 + `cdp-subject-fraction-probe.mjs`（现成） |
| 地平线 | 静止/加速偏移 ≤ 2% | 同上（现标准） |
| 色相占比 | 暖 10–45° ≥ 55%、冷 190–260° ≤ 25%、高饱和 S>0.75 ≤ 3% | **新脚本** `tools/frame-histogram.mjs`（读到帧后统计 HSV；切色盲模拟另算） |
| 剪影可读 | 200 m 外每个地标投影高度 ≥ 24 px；40 m 外每城区 ≥ 3 个可辨屋顶冠 | 新增 `tools/landmark-readability.mjs`（复用 `__RSB.los()`/投影算术） |
| 发光阶梯 | 夜间 emissive 最高档无 clip（`emissive-ladder.mjs` 读「clip=0 的最高 rung」） | `tools/emissive-ladder.mjs`（现成） |
| 目标帧清单 | F1–F6 六张 1920×1080 hi，存 `docs/screenshots/3a/F*.png`（或切片 `shots/`）并附 JSON 读数 | 新增 `tools/art_target_frames.mjs` |

### 8.3 性能 / 内存 / 流式闸门

| 指标 | std | hi | ultra | 量法 |
|---|---:|---:|---:|---|
| 总 draw（主+shadow） | ≤ 1,100 | ≤ 1,900 | ≤ 2,600 | `renderer.info.render.calls`（在 `?qa` 或 `window.__RSB` 暴露）；`tools/cdp-frame-cost.mjs` |
| shadow draw | ≤ 250 | ≤ 450 | ≤ 650 | `shadow_budget.stats` 现成（`shadow_budget.js` 返回 `stats`） |
| 三角面 | ≤ 1.0 M | ≤ 2.0 M | ≤ 3.2 M | `renderer.info.render.triangles` |
| fps（参考机） | ≥ 50（Steam Deck 800p）/ ≥60（GTX 1650） | ≥ 60（RTX 4060 Laptop） | ≥ 60（RTX 4080） | `cdp-tour-audit.mjs`（真实 GPU 闸门，拒绝 SwiftShader） |
| 纹理驻留 | ≤ 64 MB | ≤ 161 MB | ≤ 161 MB | `renderer.info.memory.textures` + 估算；或 atlas manifest 求和 |
| 总 VRAM | ≤ 700 MB | ≤ 1.2 GB | ≤ 2.0 GB | 估算表 §4.7 + 实测（`performance.memory`/GPU 进程） |
| 冷启动/热启动 | ≤ 8 s / ≤ 2.5 s | 同 | 同 | `window.__RSB.state.bootMs` 现成 |
| 瓦片 hitch | 单帧 ≤ 16 ms | 同 | 同 | 新增 `cdp-stream-probe.mjs`（rAF 间隔 p99） |
| 长稳 | 30 分钟巡航 fps p5 ≥ 55（hi） | — | — | 参考 `cdp-tour-audit.mjs` 300 s 范例 |

### 8.4 阶段 DoD（Definition of Done）

| 阶段 | 硬性 DoD（全过才进下一阶段） |
|---|---|
| **P0 切片（2 周）** | §7 清单一 1–10 全过；新增资产 `art_budget_check` 0 fail；F1/F3/F5 三帧通过；切片内 90 秒可玩（d5 的 beat）无 >16 ms 卡顿；`docs/` 过时数字更正。 |
| **P1 垂直切片（6 周）** | 1 城区 hi ≤1,900 draw/≤2.0 M tri/≥60 fps；KTX2+atlas 链路打通（纹理驻留 ≤60 MB/城区）；LOD 盲测无可感知 pop（≥8/10 观察者）；3 目标帧；`art_lod.py`/`atlas_pack.py`/`lod.js`/`instancing.js` 入库并有测试。 |
| **P2 1.0** | 231 条目全入库、库总量闸全过；6 目标帧；6 城区各跑 `cdp-tour-audit` 300 s；三档预算全过；2A/3A 法务清单（字体/CC0/生成式 AI 声明，见 `Afterglow-release.md`）复核。 |

---

## 9. 与仓库现有实现的映射（只读；改造建议带 文件:行）

| 现有实现 | 位置 | 1.0 动作 | 风险 |
|---|---|---|---|
| `loadModel()` / `cloneModel()` | `src/world/assets.js:304` | 注册 `KTX2Loader`+`MeshoptDecoder`；读 atlas 材质表；LOD 选择入口 | 需 Vite 静态资源路径；Electron 离线包需带 `.ktx2` |
| `unstub()` 透射转透明 / 双面剔除 | `src/world/assets.js:141,109` | 保留；新资产仍由 `audit_double_sided --check` 约束 | 新材质名若未入白名单会被误剔 |
| `desun()` 金属粗糙下限 | `src/world/assets.js:42` | 保留；把新材质 family 写进 `BRDF`/`desun` 表 | — |
| `mergeInto()` 按材质合桶 | `src/world/merge.js:14` | 保留给锚点楼/模板；**新增实例路径不做 clone** | `mergeGeometries` 对属性签名敏感（已处理） |
| `put()` / `HERO/CC0/KENNEY` 清单 | `src/world/props.js:109–125,3462` | 模板加载改 manifest；`put()` 入 instancing 队列；`keepsParts` 扩展新 kit 例外 | 65 个模型 `Promise.all` 将改为分片/按需 |
| `SHELL`/rover 调色表 | `src/world/props.js:217,268` | 保留并作为 12 family 的默认值来源；新增 `materials.js` 单一来源 | 现有两处硬编码需合并 |
| 街区 frontage + 招牌 + 窗 shader | `src/world/districts.js:7,16,99` | `signMaterial` 改 atlas；`FRONTAGES` 扩展 60 栋布局数据（`district_layout.js`）；`glaze` 保留 | canvas 贴图需离线生成进 atlas |
| 阴影预算 | `src/world/shadow_budget.js:44` | 保持阈值；按流式单元缓存 `classify()` 结果，避免 4 km² 一次 `traverse` | 新 HLOD mesh 不投影（`rsbCast=false`） |
| 地形/碎石/巨石 | `src/world/terrain.js:838,1423,1107` | 地形换 clip-map 5 环；碎石瓦片 128 m 化；巨石 64 扩到 200+ | 地形与 `surfaceAt` 必须继续同源（文档红线） |
| 地表细节 shader | `src/world/surface_detail.js:7,107` | 保留（2.6 m 模数），新 kit 同网格对齐 | 模块尺寸必须 2.6 m 整数倍 |
| 环境/天空/雾 | `src/world/environment.js:28–65,163–197` | 保留公式；新增 `biome` 参数（3 外环地貌雾色/风） | 改公式=改目标帧，需同步 §2.2 |
| 后期链 | `src/fx/post.js:134` | 保留；新增 `--art-qc` 直方图钩子；可选把 FXAA 提前 | 每 pass 成本需在 4K 下复测 |
| 发光阶梯 | `src/main.js:2366–2368` | 保留；新发光体全部登记 `heroLights`/`nightCap` | 未登记的新发光会白天爆光 |
| 涂装 | `src/vehicle/livery.js:3` | 8→12 套，仍走材质参数 | 涂装名进存档，不能改已有索引 |
| 质量档 | `src/config.js:20 QUALITIES` | 加 `shadow` 分档、`lodBias`、`atlasMip` | `README.md` 画质表需同步（G6） |
| 物理常量 | `src/vehicle/physics.js`（`props.js:9` 导入 `RIDE/BODY_R/ROOF`） | 不变（美术以它为准） | — |
| Blender 工具 | `tools/blender/rsbkit.py:519`、`rsbtex.py`、`sol_flight.py:69,162` | 抽 `kit_common.py`；`rsbtex` 加 atlas；`Batch` 支持 LOD/量化导出 | Blender 版本/依赖（本 VM 无 Blender） |
| 1.4 生成器 | `tools/blender/sol_districts.py:591 export('sol_districts')`、`sol_outposts.py` | 作为 kit 生成器模板复制为 `kit_facade.py` 等 | 复现性守卫必须保留 |
| 首代生成器 | `tools/blender/build_assets.py:134` | 其 13 个资产中未加载的（`arch/tank_farm/launch_tower/olm/production_tent/high_bay/solar_array/gate/rock_cluster/rover`）改作 1.0 地标或下线 | 需先核对碰撞/尺寸 |
| 闸门 | `tools/audit_double_sided.mjs`、`tools/primitive_census.mjs`、`tools/glb_repro_pair.py`、`tools/cc0-conform.mjs` | 新增 `art_budget_check.py`（本目录）并入同一写侧脚本（仿 `tools/sync_dist.sh`） | 无 CI，闸门必须挂在写入口 |
| 未引用死代码（m16 发现） | `src/ui/radar.js`、`src/ui/tutorial.js`、`src/fx/plume.js`、`src/fx/staging.js` | 美术不要假设雷达/教程存在；1.0 若恢复，需重新接入并给 UI 美术预算 | 声明漂移风险 |

---

## 10. 风险与反方（美术/管线侧）

| ID | 风险 | 证据/量化 | 概率 | 影响 | 缓解 | 反方（如果反对我们） |
|---|---|---|---|---|---|---|
| R1 | **纹理显存爆炸** | 0.181 km² 已 192.6 MB raw / 256.8 mip；线性 ×22 = 4 GB | 高 | 致命 | atlas+KTX2（§4.5）→ 161 MB 覆盖 4 km² | "3A 靠光不靠贴图：现有 `surface_detail` 2.6 m 模数 shader + `rsbtex` 11 forge 已证明无须手绘贴图也能出细节"——同意，所以贴图预算压到 161 MB 完全够，不用 4K |
| R2 | **draw/面数随面积线性增长** | 实测 2,265 draw/1.86 M tri @0.19 km²；除碎石无 LOD | 高 | 高 | §4 LOD/HLOD/instancing/流式；每帧预算表 | "先做内容再优化"——不可行：现状 0.19 km² 已 47–53 fps（尺机），4 km² 会掉到 ~3 fps；管线必须先于内容（P0 就带 LOD 样例） |
| R3 | **18/41 现有资产超预算，返工量大** | `art_budget_current.txt`；`overhead_crane` 90k/25 MB 等 | 高 | 中 | 6 周豁免窗口 + 分级返工（先 hero/CC0，后小 prop）；只在切片新增资产上硬闸 | "直接全部减面"——会破坏轮廓；只对 crane/astronaut/sol_rover/starship 等 4–6 个高价值件手工做，其余用 LOD1/2 隐藏 |
| R4 | **3A 产能/融资不现实** | 美术 489 人日 = 2.0 人年；6 人 3.7 个月；另有程序/音频/叙事 | 中 | 高 | 2A 回落（§6.4，180 人日 / 3 城区 / 8 地标）；模块化复用（231 条目拼 8,474 实例） | "3A 只是堆量"——不是：本计划用 156 kit 模块拼 60 栋、6 室内，单位内容成本被复用摊薄；真正不可省的是目标帧与管线 |
| R5 | **"永恒黄昏"审美疲劳/夜景功能** | 1.4 已固定 300 s 昼夜；黄昏/夜各占 25–40% | 中 | 中 | 三幕调色偏移（幕 1 黄金、幕 2 暮、幕 3 夜+风暴）；每幕一组 sky/fog 参数（§2.3） | "一直黄昏会腻"——昼夜 300 s 循环已存在，1.0 只做"每幕锁基准时刻 + 事件驱动天气" |
| R6 | **流式 pop-in / 加载卡顿** | 现状一次 `Promise.all` 65 模型；无 Worker | 中 | 中 | 128 m 瓦片、预取环、单帧上传≤1 瓦片、0.25 s 交叉淡入；CDP hitch 采样 | "无 Worker 也能做"——4 km² 需要 Worker 解码；先量 p99 再决定 |
| R7 | **管线可复现/工具链债** | 1-ULP TEXCOORD 漂移需 `PYTHONHASHSEED=0`；`launch_tower` 仍有 rc=3；无 CI | 中 | 中 | `rsbkit` 守卫保留；`art_budget_check`/`glb_art_audit` 纯 stdlib；写入入口挂闸（仿 `sync_dist.sh`） | "先做资产后补闸"——入库闸是唯一防漂移手段（`VERIFICATION.md` 已吃过假绿） |
| R8 | **法务/许可** | CC0 仅 4 个候选（`staging/cc0/INTAKE.md`）；`tools/glb-library-adjudication.txt` | 低 | 高 | 新资产只走自建 Blender 或 CC0 并入库许可；生成式 AI 需在内容调查声明（`Afterglow-release.md` 已有先例） | "买/下现成美术包"——风格（玩具感硬表面 + 高饱和禁区）与许可都难配 |
| R9 | **文档声明漂移误导决策** | README 画质 4 档 vs 代码 3 档；地形 250 vs 364；"13 GLB 550 kB" vs 51 GLB 86.79 MB | 高 | 中 | 以 `glb_art_audit.py` 为准；合并 GDD 前跑一次"声明→代码"审计（d6 已提同类） | "README 是入口，先改 README"——同意，P0 加 0.25 人日 |
| R10 | **夜间/风暴 VFX 吃帧** | 风暴 75 fps vs 晴 130 fps（RTX 5060 Laptop） | 中 | 中 | stormParticles 分档 2,400/5,000/8,000；尘幕改卡片（少粒子）；F5 目标含 fps 下限 | "风暴是卖点，帧率可以降"——不行，F5 要 ≥0.75× 晴；否则用 0.5× 粒子 + 更强雾遮挡 |

### 10.1 砍单清单（美术侧，按 P0/P1/P2）

| 优先级 | 保留 | 可砍（按顺序） |
|---|---|---|
| **P0（切片必须）** | 目标帧 F1/F3/F5、1 室内、8 NPC、招牌 atlas v1、风暴 VFX、货舱+绞盘、1 地标升级、LOD 工具 v0、预算闸 | 无 |
| **P1（垂直切片）** | 1 城区 kit、2 室内、3 地标、KTX2+atlas 管线、1 车+4 模块、5 NPC、5 量表 VFX | 目标帧 F2/F4 可延至 P1 末 |
| **P2（1.0）** | 6 城区、6 室内、20 地标、5 车、20 NPC、12 招牌、18 VFX、图集 40 页 | ① 18→12 VFX ② 20→14 地标 ③ 20→12 NPC ④ 6→4 室内 ⑤ 5→4 车 ⑥ 12→10 涂装 ⑦ ultra 4K 纹理页 ⑧ 外环 3 地貌细节（留 2） |
| **不做（任何阶段）** | — | 4K 贴图、逐栋手写建筑、角色骨骼/口型、实时全局光/光追、写实材质库、开放世界无缝无加载（用 0.4 s 遮罩）、WebGPU 重写（d12 另判） |

### 10.2 阶段关口（Gate）

| Gate | 时间 | 放行标准（凡有一条不过 → 不得进下一阶段） |
|---|---|---|
| **G0 立项/基线** | 第 0 周 | 本报告被主协调者接受；`budgets_3a.json` 锁版；`glb_art_audit.py`/`art_budget_check.py` 入 `tools/`；过时文档数字更正 |
| **G1 切片** | 第 2 周末 | §8.4 P0 DoD 全过（含 F1/F3/F5 三帧 + 新增资产 0 fail + 15 人日实际消耗偏差 ≤20%） |
| **G2 垂直切片** | 第 8 周末 | P1 DoD（1 城区 hi ≤1,900 draw/2.0 M tri/≥60 fps；纹理驻留 ≤60 MB；3 目标帧；LOD 盲测 ≥8/10 无 pop） |
| **G3 1.0 内容冻结** | P2 第 4 个月 | 231 条目 ≥90% 入库；库闸全过；20 地标/6 室内 LOD 完成；美术 489 人日实际偏差 ≤15% |
| **G4 发布候选** | 上线前 8 周 | 6 目标帧、三档预算、30 分钟长稳、全资产法务清单、2A 回落预案明确（若 G3 未过则切 2A） |

---

## 附录 A · 涂装色板（现有 `src/vehicle/livery.js:3`，1.0 扩到 12 套时保持索引 0–7 不变）

| # | 中文 | English | body | accent | alloy | graphite | cell | rough / metal |
|---:|---|---|---|---|---|---|---|---|
| 0 | 初航 | First Light | `#F5EEDC` | `#FF6D1E` | — | — | — | 原 GLB 值 |
| 1 | 极冰 | Polar Ice | `#8CF5E7` | `#135ACB` | `#BEDDEA` | `#223B53` | `#17335B` | .24 / .18 |
| 2 | 绯樱 | Sakura | `#FFD3DE` | `#C71F59` | `#E7AB9D` | `#422839` | `#462C50` | .27 / .12 |
| 3 | 闪电 | Voltage | `#E0FC48` | `#176553` | `#BFD4BF` | `#152E31` | `#114341` | .44 / .06 |
| 4 | 日蚀 | Eclipse | `#FFD16A` | `#242039` | `#EAC178` | `#484356` | `#30274C` | .30 / .42 |
| 5 | 夜航 | Nightfall | `#4436A8` | `#5DFFDF` | `#88BADD` | `#15182E` | `#202951` | .22 / .32 |
| 6 | 极光 | Aurora | `#31C8BB` | `#FD6744` | `#D4BBFF` | `#1A1740` | `#28244B` | .21 / .57 |
| 7 | 搜救队 | Lifeline | `#EF3E25` | `#FFF1CD` | `#F2AB45` | `#1F2A39` | `#184551` | .24 / .29 |

## 附录 B · 复现命令（本目录）

```bash
# 在 .ultramath/smy1hm2bk/m14/ 下
python3 glb_art_audit.py --json baseline.json | tee art_baseline.txt
python3 - <<'PY' > loaded_files.txt
import json
d=json.load(open('baseline.json'))
print('\n'.join('../../../public/assets/'+r['file'] for r in d['root'] if r['loaded']))
PY
python3 art_budget_check.py $(cat loaded_files.txt) | tee art_budget_current.txt   # exit 1 expected on 1.4.0
python3 art_budget_check.py ../../../public/assets/*.glb | tail -3                  # full root library
```

## 附录 C · 口径、假设与未验证项（诚实边界）

1. **本 VM 无 node / Chromium / Blender**：所有 fps、draw call、clip%、bootMs、240 m 等来自仓库 `docs/` 与源码注释的**文档实测**，未在本 VM 复跑；本文的"实测"若来自脚本会注明 `glb_art_audit.py` / `art_budget_check.py`。
2. **实测数字的时间戳**：`shadow_budget.js` 与 `assets.js` 注释中的 2,265 draw / 47.1 fps / 1,862,694 tri 等是 1.3–1.4 期间某次标定（注释自述"标定格"）；1.4.0 增加了 `sol_*` 城区与外环，当前 HEAD 的精确值需在有 GPU 的机器上用 `tools/cdp-frame-cost.mjs` 复测。本报告的**资产统计**是本 VM 对 HEAD 文件逐一解析的精确值。
3. **1.0 预算均为【提议】**：231 条目、1.379 M LOD0 tris、161 MB 纹理、每帧 1,100/1,900/2,600 draw、489 人日等，基于现有实测与面积比例推导；需与 d9（城区坐标/数量）、d12（引擎/流式预算）、d5（切片街区）、d16（QA 工具）对表后锁版。
4. **"Sculta" 不存在**：仓库中只有 `tools/blender/*.py`（46 个）与 `tools/sol/*` 的 Playwright/CDP 工具；"Sculta" 仅出现在本案提示词与其他成员转录中。
5. **本报告未修改** `src/`、`public/`、`docs/`、`tools/` 任何文件；新增文件仅在 `.ultramath/smy1hm2bk/m14/`：`REPORT.md`、`glb_art_audit.py`、`art_baseline.txt`、`baseline.json`、`art_budget_check.py`、`art_budget_current.txt`、`budgets_3a.json`。
