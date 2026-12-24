# G0-a 精工资产 · 入库与接线台账（INTEGRATION）

> WP-05 / 成员 m5 · 2026-12-24 · 配套机读清单 [`MANIFEST.json`](MANIFEST.json)（46 个 GLB 逐件：路径 / 来源 WP / sha256 / 字节 / tris / verts / 材质数 / 类别 / 接入方式）
> 口径：tris/verts/材质数全部由 `docs/GDD-refs/m14/glb_art_audit.py::asset_stub` 解析；bbox 由 `build_manifest.py` 按 GLB 节点变换实算（glTF Y-up，米）。
> 复跑：`python3 docs/GDD-assets/build_manifest.py`（重建 MANIFEST）· `python3 docs/GDD-assets/build_manifest.py --check`（校验，rc=0）。
> 范围：`docs/GDD-assets/**/*.glb` 共 46 件。`docs/GDD-assets/README.md` 的「未写入 `public/assets/`」是**第三轮时点**的说明；本文 §1 是 W0 收工时点（WP-04 已覆盖 5 件 drop-in）。

## 0. 结论先行

1. **规模**：`docs/GDD-assets/` 有 **46 个 GLB / 43,507,748 B（43.51 MB）/ 393,545 tris / 554,439 verts / 259 条材质记录**；加上 25 张预览/图集 PNG 与 `README.md`，资产载荷共 **72 文件 / 65,076,479 B（65.08 MB）**（另有本 WP 的 `MANIFEST.json` / `INTEGRATION.md` / `build_manifest.py` 3 个台账文件，不计入载荷统计）。**无单文件 >100 MB**：目录内最大文件 = `signs/signs_kit.glb` 5,281,328 B（5.03 MiB）；`docs/g0a-refs/` 内最大 = `m16/audit/old_overhead_crane.glb` 7,328,244 B。
2. **5 件 drop-in 已入库**（WP-04 覆盖 `public/assets/` 同名文件）：`overhead_crane`、`astronaut`、`sol_rover`、`starship_stack`、`drum_crate`。本文件写入时逐件复核：`public/assets/<n>.glb` 的 sha256 与候选 **5/5 完全一致**（§1.1）。m14 预算闸实跑：**41 件已加载子集 23→28 PASS（fail 18→13）**；**51 件全库 30→35 PASS（fail 21→16）**；修好正好这 5 件、0 回归（入库前数见 `docs/GDD/canon/asset-integration.md` §2.1）。
3. **41 件需接线**：13 hub（1 合成场景 + 12 prefab）、1 crane LOD1、4 车辆、3 模块、16 NPC、4 招牌。**41/41 当前在 `src/` 里 0 引用**（按名字 token 静态 grep）；反过来 5 件 drop-in 的 **5/5** 名字原本就被 `src/` 引用（这正是它们能「不改代码 drop-in」的原因）。
4. **数据可信度**：46/46 的 `docs/GDD-assets` 副本与 `docs/g0a-refs/<member>/out/` 源件 **sha256 逐字节一致**；46/46 的 m14 解析结果（tris/verts/材质数）与成员审计 JSON **完全一致**（0 偏差，字段 `verify.m14_parser_matches_member`）。
5. **接线前必读的三个共性坑**（从 `src/` 现读 + GLB 实测 bbox，详见 §4 / §5）：
   - **`recentre()` 会挪原点**：`src/world/assets.js:304-316` 的 `loadModel()` 会对不在 `NO_RECENTRE`（`assets.js:224`）里的模型调 `recentre()`（`assets.js:197-207`），把**所有子节点** x/z 各减 bbox 中心。实测 30 件新资产的 bbox 中心偏离 >1 cm（最大 `hub_duct` −0.875 m、`hub_shell_v1` −0.810 m、`sign_panel` −0.285 m、`npc_point_*` −0.28 m、`winch_module` +0.224 m）。接入时把对应名字**加进 `NO_RECENTRE`**（或自建加载路径绕过），否则按 `hub_layout.json`/硬点/贴墙面/脚底原点摆好的位置会整体漂移。
   - **`rover.js` 的 truck 分支写死 T-8 节点**：`T8_shell`（`rover.js:195`）、4 轮循环（`rover.js:203`）、`field_case`（`rover.js:213`）。`sol_mule` 是 `M2_shell` + 6 个 `wheelpivot_0..5` + `cargo_pod_0..2`，`sol_kestrel` 是 `KS2_shell` + 4 轮且**没有 `sensor_pan`**——两者都不能只改 `rover.js:187` 的字符串。
   - **材质重涂按名字匹配**：新 hub/npc/sign/module 的材质名（`hub_*`、`npc_*`、`sign_panel`、`a4_*`）不在 `props.js:217-232` 的 `SHELL`、`:150` 的 `/^light_/`、`:290-296` 的 `overhead_crane*` 重染表里（成员有意避免旧规则误改）。是否补规则由接线者显式决定。

## 1. 入库状态（2026-12-24 W0 收工时点）

### 1.1 drop-in 5 件：已入库（`public/assets/` 同名覆盖）

| 资产 | 候选（`docs/GDD-assets/`） | 目标 | sha256 前 16 位（候选 = 目标） | 字节 | 实查 |
|---|---|---|---|---:|---|
| `overhead_crane` | `crane/overhead_crane.glb` | `public/assets/overhead_crane.glb` | `90274fcb8a4c67eb…` | 2,157,616 | sha256 匹配 |
| `astronaut` | `budget-fixes/astronaut.glb` | `public/assets/astronaut.glb` | `d787eb1529103acc…` | 476,952 | sha256 匹配 |
| `sol_rover` | `budget-fixes/sol_rover.glb` | `public/assets/sol_rover.glb` | `d0fd0b47fc7e7a1a…` | 1,425,688 | sha256 匹配 |
| `starship_stack` | `budget-fixes/starship_stack.glb` | `public/assets/starship_stack.glb` | `e3a506cb0d7a28e6…` | 1,557,856 | sha256 匹配 |
| `drum_crate` | `budget-fixes/drum_crate.glb` | `public/assets/drum_crate.glb` | `91fea243f9fd0d7e…` | 1,213,448 | sha256 匹配 |

- 复核方式：`sha256sum public/assets/<n>.glb docs/GDD-assets/<候选>` 逐件相等（5/5，`MANIFEST.json → drop_in_ingest[].target_matches_candidate = true`）；`bytes` 亦相等。
- 入库动作与复制前/后哈希、parity、全库审计前后完整记录见 `docs/GDD/canon/asset-integration.md`（WP-04 / m4）。
- **入库后 m14 预算闸实测**（本文件写入时在仓库根实跑 `python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all`）：
  - 51 件全库：`SUMMARY assets=51 pass=35 fail=16 (exit 1)`（入库前 `pass=30 fail=21`）。
  - 41 件已加载子集（按 `docs/GDD-refs/m14/loaded_files.txt` 41 行显式传参）：`SUMMARY assets=41 pass=28 fail=13 (exit 1)`（入库前 `pass=23 fail=18`）。
  - 修好的 5 件 = `astronaut`、`drum_crate`、`overhead_crane`、`sol_rover`、`starship_stack`；0 回归。
  - 41 子集剩余 13 FAIL（全是未改造旧件）：`greenhouse, hab_link, hazard_sign, lamp, lander, lox_stand, pipe_kit, portable_generator, rim_rock, spaceport_gate, telemetry_board, telescope, watch_deck`；51 全库剩 16 = 这 13 件 + 从未加载的 `arch, rover, tank_farm`。
- 入库的 5 件都**沿用旧文件名 / 旧材质名 / 旧节点名**：运行时接线点见 §4.2（crane）、§4.7（其余 4 件）。

### 1.2 需接线 41 件：未入库（候选）

- 41/41 名字在 `src/` 中零引用；当前 `public/assets/` 也没有这些文件（`hub_shell_v1`、`hub_*`、`overhead_crane_lod1`、`sol_mule*`、`sol_kestrel`、`cargo_pod`/`winch_module`/`a4_fit_t8`、16 个 `npc_*`、`sign_panel*`/`storm_panel`/`signs_kit`）。
- 接入步骤 = ① 拷入 `public/assets/`（或按 G0-b 计划合并成新文件）→ ② 按 §4 的 file:line 改代码 → ③ 按 §5 处理 `recentre()` → ④ 过 m14 闸门 + 运行时验收。

## 2. 清单总览（按目录）

| 目录 | GLB | 字节 | MB | tris | verts | 材质条目 | 来源 WP / 成员 | 类别 | drop-in | 需接线 |
|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| `hub/` | 13 | 7,704,356 | 7.70 | 36,104 | 50,888 | 62 | A1 / m2 | hub-shell / hub-prefab | 0 | 13 |
| `crane/` | 2 | 3,678,320 | 3.68 | 28,224 | 29,940 | 13 | A5 / m16 | landmark | 1 | 1 |
| `vehicles/` | 4 | 3,475,220 | 3.48 | 87,493 | 118,872 | 53 | A7/A8 / m10/m11 | vehicle / vehicle-lod1 / vehicle-deployed | 0 | 4 |
| `modules/` | 3 | 4,037,192 | 4.04 | 40,080 | 66,780 | 39 | A4 / m3 | module / assembly-demo | 0 | 3 |
| `npc/` | 16 | 3,445,744 | 3.45 | 73,096 | 92,187 | 48 | A2 / m4 | npc | 0 | 16 |
| `signs/` | 4 | 16,492,972 | 16.49 | 31,940 | 64,528 | 4 | A3 / m6 | sign-prefab / sign-kit | 0 | 4 |
| `budget-fixes/` | 4 | 4,673,944 | 4.67 | 96,608 | 131,244 | 40 | A6 / m9 | budget-fix | 4 | 0 |
| **合计** | **46** | **43,507,748** | **43.51** | **393,545** | **554,439** | **259** | | | **5** | **41** |

> `tris`/`verts` 是 **m14 唯一 mesh 定义口径**（`asset_stub` 对每个 mesh/primitive 的 accessor 计数求和，**不按节点实例重复计数**）：例如 `sol_mule` 25,732 mesh-def / 40,916 instanced（6 轮+3 货舱实例加权）、`sol_kestrel` 23,436 / 43,068（4 轮实例）。引用时别混口径。

## 3. 逐资产台账（46 行）

| 资产（`docs/GDD-assets/` 下） | 来源 | sha256 前 12 | bytes | tris | verts | mats | 类别 | 接入方式 | 入库状态 | 接线/未验证 |
|---|---|---|---:|---:|---:|---:|---|---|---|---|---|
| `hub/hub_ceiling.glb` | A1/m2 | `0b663f20575c` | 569,284 | 1,240 | 1,700 | 4 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_console.glb` | A1/m2 | `06453b3a03db` | 235,520 | 2,252 | 3,034 | 5 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_duct.glb` | A1/m2 | `cf4268e4bfd2` | 187,936 | 1,244 | 2,048 | 3 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_floor.glb` | A1/m2 | `eb263e7dc846` | 420,264 | 748 | 1,296 | 4 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_lights.glb` | A1/m2 | `df7e4aeded57` | 190,788 | 1,652 | 2,278 | 3 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_lounge.glb` | A1/m2 | `8e4c3a9659ff` | 903,528 | 1,736 | 2,452 | 7 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_planter.glb` | A1/m2 | `7b147935eb68` | 629,824 | 1,724 | 2,784 | 6 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_portal.glb` | A1/m2 | `9f0b5e6047b4` | 647,064 | 1,856 | 2,772 | 5 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_shell_v1.glb` | A1/m2 | `efffd7e285b2` | 1,615,508 | 18,052 | 23,452 | 8 | hub-shell | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_storage.glb` | A1/m2 | `a81d36e4d0fd` | 618,372 | 1,832 | 2,796 | 4 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_walls.glb` | A1/m2 | `7c00797aded7` | 641,220 | 1,708 | 2,832 | 4 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_wayfind.glb` | A1/m2 | `8f47595d988a` | 455,420 | 876 | 1,568 | 5 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `hub/hub_window.glb` | A1/m2 | `9cfa4384b9b7` | 589,628 | 1,184 | 1,876 | 4 | hub-prefab | needs-wiring | 未入库（候选） | §4.1 |
| `crane/overhead_crane.glb` | A5/m16 | `90274fcb8a4c` | 2,157,616 | 22,780 | 23,472 | 7 | landmark | drop-in | **已入库**（`public/assets` 同名，sha 匹配） | §4.2 |
| `crane/overhead_crane_lod1.glb` | A5/m16 | `c6a78a0aaaa4` | 1,520,704 | 5,444 | 6,468 | 6 | landmark | needs-wiring | 未入库（候选） | §4.2 |
| `vehicles/sol_kestrel.glb` | A7/m11 | `971e916a0506` | 458,296 | 23,436 | 12,442 | 14 | vehicle | needs-wiring | 未入库（候选） | §4.3 |
| `vehicles/sol_mule.glb` | A8/m10 | `67e970422a36` | 1,170,196 | 25,732 | 41,100 | 13 | vehicle | needs-wiring | 未入库（候选） | §4.3 |
| `vehicles/sol_mule_deployed.glb` | A8/m10 | `91d7cfed21fe` | 1,170,228 | 25,732 | 41,100 | 13 | vehicle-deployed | needs-wiring | 未入库（候选） | §4.3 |
| `vehicles/sol_mule_lod1.glb` | A8/m10 | `490422dca1da` | 676,500 | 12,593 | 24,230 | 13 | vehicle-lod1 | needs-wiring | 未入库（候选） | §4.3 |
| `modules/a4_fit_t8.glb` | A4/m3 | `a1b391135647` | 2,407,824 | 35,286 | 59,602 | 27 | assembly-demo | needs-wiring | 未入库（候选） | §4.4 |
| `modules/cargo_pod.glb` | A4/m3 | `15dad8fed417` | 811,864 | 2,440 | 3,494 | 6 | module | needs-wiring | 未入库（候选） | §4.4 |
| `modules/winch_module.glb` | A4/m3 | `3c39c4ef4114` | 817,504 | 2,354 | 3,684 | 6 | module | needs-wiring | 未入库（候选） | §4.4 |
| `npc/npc_carry_engineer_lod0.glb` | A2/m4 | `3e315a8391f0` | 345,164 | 7,436 | 9,278 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_carry_engineer_lod1.glb` | A2/m4 | `dbe68ee534e5` | 76,908 | 1,708 | 1,974 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_carry_miner_lod0.glb` | A2/m4 | `c65d01ed2ae5` | 364,488 | 7,652 | 9,842 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_carry_miner_lod1.glb` | A2/m4 | `6e68ad592a32` | 92,340 | 1,852 | 2,428 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_point_engineer_lod0.glb` | A2/m4 | `b2ec7ff19147` | 329,552 | 7,128 | 8,848 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_point_engineer_lod1.glb` | A2/m4 | `87fdeeb2a19b` | 76,640 | 1,664 | 1,974 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_point_miner_lod0.glb` | A2/m4 | `49f27a8faec1` | 351,952 | 7,344 | 9,508 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_point_miner_lod1.glb` | A2/m4 | `10eaf1c51197` | 90,536 | 1,808 | 2,380 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_stand_engineer_lod0.glb` | A2/m4 | `49a3a3a5a20e` | 337,288 | 7,392 | 9,040 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_stand_engineer_lod1.glb` | A2/m4 | `72c4ae8cb985` | 76,904 | 1,708 | 1,974 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_stand_miner_lod0.glb` | A2/m4 | `44f34566ee67` | 362,944 | 7,608 | 9,802 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_stand_miner_lod1.glb` | A2/m4 | `0b5ac2a66a7e` | 92,276 | 1,852 | 2,426 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_wave_engineer_lod0.glb` | A2/m4 | `93dc860ef801` | 329,548 | 7,128 | 8,848 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_wave_engineer_lod1.glb` | A2/m4 | `78bb9cec2ba8` | 76,632 | 1,664 | 1,974 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_wave_miner_lod0.glb` | A2/m4 | `1fe7bbeea21c` | 352,040 | 7,344 | 9,511 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `npc/npc_wave_miner_lod1.glb` | A2/m4 | `2df3b6e7f26b` | 90,532 | 1,808 | 2,380 | 3 | npc | needs-wiring | 未入库（候选） | §4.5 |
| `signs/sign_panel.glb` | A3/m6 | `1955fec29496` | 3,737,168 | 2,520 | 5,092 | 1 | sign-prefab | needs-wiring | 未入库（候选） | §4.6 |
| `signs/sign_panel_en.glb` | A3/m6 | `b49d292b4c84` | 3,737,176 | 2,520 | 5,092 | 1 | sign-prefab | needs-wiring | 未入库（候选） | §4.6 |
| `signs/signs_kit.glb` | A3/m6 | `f3e393b465cb` | 5,281,328 | 24,380 | 49,248 | 1 | sign-kit | needs-wiring | 未入库（候选） | §4.6 |
| `signs/storm_panel.glb` | A3/m6 | `84b00122effe` | 3,737,300 | 2,520 | 5,096 | 1 | sign-prefab | needs-wiring | 未入库（候选） | §4.6 |
| `budget-fixes/astronaut.glb` | A6/m9 | `d787eb152910` | 476,952 | 11,428 | 14,984 | 8 | budget-fix | drop-in | **已入库**（`public/assets` 同名，sha 匹配） | §4.7 |
| `budget-fixes/drum_crate.glb` | A6/m9 | `91fea243f9fd` | 1,213,448 | 11,664 | 11,826 | 7 | budget-fix | drop-in | **已入库**（`public/assets` 同名，sha 匹配） | §4.7 |
| `budget-fixes/sol_rover.glb` | A6/m9 | `d0fd0b47fc7e` | 1,425,688 | 31,816 | 50,772 | 13 | budget-fix | drop-in | **已入库**（`public/assets` 同名，sha 匹配） | §4.7 |
| `budget-fixes/starship_stack.glb` | A6/m9 | `e3a506cb0d7a` | 1,557,856 | 41,700 | 53,662 | 12 | budget-fix | drop-in | **已入库**（`public/assets` 同名，sha 匹配） | §4.7 |

> 表中只显示 sha256 前 12 位；完整 64 位 sha256、材质名列表（`material_names`）、`prims/images/img_bytes/max_res/geo_bytes`、`bbox_gltf_min/max`、`recentre_shift_xz`、成员审计对账（`verify.*`）都在 [`MANIFEST.json`](MANIFEST.json)。
> `source_path` 是 `docs/g0a-refs/<member>/out/` 下的同 sha 副本；WP-06 已在 `.gitignore` 忽略 `docs/g0a-refs/*/out/` 与 `previews/`（例外 `m1/out`、`m11/out`），因此提交后以 `docs/GDD-assets/` 里的副本 + sha256 为可追踪证据（源件仍留在工作区可复跑）。

## 4. 逐组代码接线点与已知未验证项

> 线号基于当前 HEAD `fe0115e` 的 `src/` 实读核对；括号里注明的「报告记」是成员报告原文行号（若与现码差 1–4 行，以现码行号为准）。成员报告被引用处均为 `docs/g0a-refs/<m>/REPORT.md`。

### 4.1 `hub/` — A1 / m2（13 件，需接线）

**现状（src 事实）**
- 城市街区楼体来自 `sol_districts` 套件：`src/world/districts.js:99` `districtBuilding(kit, spec)` → `kit.getObjectByName(spec.name)?.clone()`；6 个 frontage 表在 `src/world/districts.js:7-14`，其中 `:13` 是 `atrium`（`zone:'hub', x:8, z:17, width:14, yaw:0, code:'◎', label:'PLAZA', sub:'中央广场', color:'#ffb63a'`）。
- `src/world/props.js:109-113` 的 `HERO` 列表里只有旧 `hub_plaza`（不是 hub shell）；`:125` 一次性 `loadModel`；`:1200` 用 `models.hub_plaza` 铺广场地台；`:1450-1454` 遍历 `FRONTAGES`。
- `hub_shell_v1` / 12 个 prefab 在 `src/` 零引用（静态 grep）。

**接线点（file:line）**

| 位置 | 说明 |
|---|---|
| `src/world/districts.js:3-5` | frontage 约定「front of each building points down local +Z」；本资产正面在 glTF 是 −Z → 放置需 `rotation.y = π`（m2 REPORT §3、§9.2） |
| `src/world/districts.js:7-14`（`:13` atrium） | 要替换/接入的 frontage 行；atrium 主题色 `#ffb63a` 与 hub 图集一致（m2 §8） |
| `src/world/districts.js:99-108` | `districtBuilding(kit,spec)` 只从 `sol_districts` 取子节点；hub shell 需新的加载/克隆分支（prefab 按 m2 `out/hub_layout.json` 的 anchor/yaw 摆，`out/hub_aabb.json` 可作碰撞壳） |
| `src/world/props.js:1450-1454` | FRONTAGES 循环建街区/街具 |
| `src/world/props.js:109-113, 125` | HERO 列表 + `loadModel` 入口；新资产需进表或单独加载 |
| `src/world/assets.js:304-316`（`:310`）、`:197-207`、`:224` | **`recentre()` 坑**：hub 13 件里 10 件 bbox 中心 x/z ≠ 0（最大 `hub_duct` −0.875 m、`hub_shell_v1` −0.810 m、`hub_portal` −0.765 m）→ 入库前把 `hub_shell_v1` + 12 prefab 加进 `assets.js:224` 的 `NO_RECENTRE`（表见 §5） |
| `src/world/districts.js:117-118, 120-124` | 旧 canvas 招牌/侧片槽位（若 hub 替换 atrium，门楣招牌仍按此槽位；见 §4.6） |
| `src/world/props.js:217-232`（`SHELL`）、`:150`（`/^light_/`） | 材质重涂按名字：hub 用 `hub_*` 8 材质（`hub_steel/hub_wall/hub_warm/hub_screen/...`），不在重涂表（有意独立）；是否加规则由接入者定 |
| draw 预算 | `hub_shell_v1` 8 primitive = 8 主 pass draw 下界；建议 `hub_warm`/`hub_screen` 设 `castShadow=false`（m2 §9.1：阴影 6 + 主 8） |
| 切片落点 | `docs/GDD/16-slice-15min.md:115` 广场中继点 `(−6.77, 9.98)`（hub 光台现坐标）可作切片站位的参照 |

**已知未验证项（m2 REPORT §9）**
- 引擎内 below45=0 / 真实 draw / 帧时间未测（本 VM 无 node/Chromium）；8 draw 是结构下界（1 材质 1 mesh 无实例化）。
- 朝向 180° 未在引擎里验证（需 `rotation.y = π`）。
- 无碰撞体（建议按 `out/hub_aabb.json` 的模块盒生成）。
- LOD1/LOD2 未做；`hub_screen` 图集在导视灯箱上被横向拉伸 1.25×；UV 纹素密度上限 350–560 px/m（约 2.9 mm/px）。
- `hub_wayfind` 复用 `hub_deck` 材质、`hub_lounge` 地毯用 `hub_rubber`（材质预算 8 的取舍）。

### 4.2 `crane/` — A5 / m16（2 件：1 件 drop-in 已入库 + 1 件 LOD1 需接线）

**已入库：`overhead_crane.glb`**（`public/assets/overhead_crane.glb`，sha256 `90274fcb…`，2,157,616 B，22,780 tris / 23,472 verts / 7 材质 / 0 开边界）

运行时接线**全部沿用旧路径，不需要改代码**：

| 位置 | 说明 |
|---|---|
| `src/world/props.js:117` | `CC0` 列表含 `overhead_crane`；`:125` 统一 `loadModel` |
| `src/world/props.js:290-296` | 按材质名重染 `overhead_crane` / `overhead_crane_trim`——新件 7 材质里这两个名字精确保留（m16 §7），继续命中 |
| `src/world/props.js:1005-1022` | `carryOnPortal()` 用 `Box3` 现推 host/自身尺寸落位；调用点 `:2009`（`fab-crane`, host `gantry_service`, s=.86, ry=1.1）；`GANTRY_FEET` 在 `:988`（column_line 5.6） |
| `src/world/props.js:150`（报告记 `:154`） | `/^light_/` 命中 `light_amber` → emissive；`:203` 另有 `case 'light_amber'` 底色覆写 |
| `src/world/frontierPlan.js:16` | LANDMARKS `CR`：`asset:'overhead_crane', scale:.56, heading:-.78`（货运吊装场） |
| `src/world/frontierLandmarks.js:12` | `loadModel(spec.asset)`；`:15` 直接 `node.rotation.y = spec.heading` |
| `src/world/assets.js:138` | `SHEET_MATERIALS` 里的旧 `overhead_crane`/`overhead_crane_trim` 现已过时（新件全闭壳 0 边界边），保留无害、可删（m16 §8.1） |
| `src/world/assets.js:197, 224, 310` | 新件 bbox z 居中（`±2.000`）→ `recentre()` 平移 0（旧件 −1.0448 m）；`carryOnPortal` 用 Box3 现推 → scale 0.7711→0.7712、冠顶 10.8102 不变、吊钩离地 +1.5 mm（m16 §6；WP-04 已复核） |

**需接线：`overhead_crane_lod1.glb`**（1,520,704 B，5,444 tris / 6,468 verts / 6 材质，= LOD0 的 23.9%，同 bbox）
- `src/world/frontierLandmarks.js:12` 当前只 `loadModel(spec.asset)` 一份；G0-b 需按距离带切 `overhead_crane_lod1`：`docs/GDD-refs/m14/budgets_3a.json` 的 `lod.bands_m` = `[0,35] LOD0 / [35,100] LOD1 / [100,250] LOD2 / [250,520] HLOD`，`lod.switch_hysteresis_m = 5.0`（m16 §8.2）。
- 同基准同包络，可直接按节点替换；`light_amber` 在 LOD1 保留。

**已知未验证项（m16 §8）**
- 未在 Three.js/Electron 实机加载；`audit_double_sided.mjs --check`（node 工具）未跑（`audit_crane.py` 用同判定测得 0 边界边）。
- LOD 切换未接；KTX2 未压（PNG 内嵌 1.36 MB）；纹理 raw 5.505 MB 接近 6.0 上限。
- 节点名与旧件不同（`crane_overhead_crane` 等）——游戏只按材质名 + Box3 落位，不依赖节点名。

### 4.3 `vehicles/` — A8 / m10（M-2 三件）+ A7 / m11（KS-2 一件）：4 件均需接线

**现状（src 事实）**
- `src/vehicle/rover.js:187` 只有 `loadModel(truck ? 'sol_truck' : 'sol_rover')`；`sol_mule*` / `sol_kestrel` 在 `src/` 零引用。
- 车库与开局：`src/ui/garage.js:33` `Promise.all([createRover(scene), createRover(scene, true)])`；`:37` 只有 RD-06 / T-8 两个按钮（`:84-85` 绑定）；`src/main.js:339` 开局建 2 辆；`src/vehicle/livery.js:3` 8 套 `LIVERIES`；`src/vehicle/physics.js:12` `RIDE=0.46`。

**接线点（file:line）**

| 位置 | 说明 |
|---|---|
| `src/vehicle/rover.js:195` | truck 分支 `findByName(inner,'T8_shell').position`；**`sol_mule` 根是 `M2_shell`、`sol_kestrel` 是 `KS2_shell` → 直接改 `:187` 的字符串会 TypeError** |
| `src/vehicle/rover.js:203-208` | 轮循环写死 `truck ? 4 : 6`：`sol_mule` 有 **6 个** `wheelpivot_0..5`（M-2 6×6），`sol_kestrel` 有 **4 个** `wheelpivot_0..3`（KS-2 4 轮）→ 需按车型分支/轮数 |
| `src/vehicle/rover.js:204` | `findByName(inner,'wheelpivot_'+i)` 契约：m10 6/6 命中（`wheelpivot_0 [-1.15,.54,1.6]` … `wheelpivot_5 [1.15,.54,-1.6]`）；m11 4/4 命中 |
| `src/vehicle/rover.js:212` | `sensor_pan` 头节点：`sol_rover` 有；**`sol_kestrel` / `sol_mule` 没有（`head=null`，`:281` 的 `if (head)` 兜住不崩，但没有转头动画）** |
| `src/vehicle/rover.js:213-232` | `field_case` + `setCargo()`：`sol_mule` 用 3 只 `cargo_pod_0..2`（`src/main.js:470/620/638/655/674` 调 `rover.setCargo?.()`）→ 需按 `cargo_pod_*` 显隐/吊装改造 |
| `src/vehicle/rover.js:245-252` | `paintKeys` + `layers`（材质名去 `sol_` 前缀）：KS-2 的 14 材质去前缀 = `alloy, graphite, seal, boost, orange, ivory, nav, lamp, stripe, cell, link, glass, brake, tyre`，layers 所需 `ivory/orange/cell/alloy/graphite/tyre`（+`glass/stripe` T-8 同款）全在（m11 §3.5 audit PASS）；M-2 的 13 材质含 `case/glass/stripe` 等 |
| `src/vehicle/rover.js:264-280` | `setLivery()`（`id===0` 用 GLB 原值）；`src/ui/garage.js:56` `rover.setLivery(i)` |
| `src/world/assets.js:338` | `findByName()` 递归按名查找（m10/m11 硬点/槽位命名契约） |
| M-2 节点/硬点 | `cargo_pod_0..2`、9 个 `hp_slot_*`（batt/cabin/cargo0..2/light/susp/tyre/winch）、7 个 `hp_*`（bed/dock/front/rear/roof/sideL/sideR）、吊臂链 `crane_turret → crane_boom_pivot → crane_jib_pivot → crane_hook`（m10 `audit/sol_mule_after.json`）；bbox 宽 2.832 m（车身 2.20 m，m10 §7.2）；`sol_mule_deployed` 高 3.195 m 仅作业姿态 |
| KS-2 节点/硬点 | 9 个 `hp_*`（batt/bed/dock/front/light/rear/roof/sideL/sideR）+ 4 个 `hp_susp_0..3`（m11 §3.4）；bbox 2.016×2.862×1.626 m（三围 1.55×2.60×1.50 只指 `KS2_shell`） |
| `src/world/assets.js:224` | `NO_RECENTRE` 不含 `sol_kestrel`（bbox z 中心 −0.0054 → recentre 偏 5 mm）；`sol_mule` 中心 0（无偏移）→ 接 KS-2 建议入 `NO_RECENTRE` |

**M-2 变体两件**
- `sol_mule_lod1.glb`：同 `overhead_crane_lod1`，`src/` 无 LOD 切换逻辑；接入时按 `budgets_3a.json` 的 `lod.bands_m`（35 m 起 LOD1、5 m 迟滞）切件（m10 §7.4；LOD1 12,593 mesh-def tris / 24,230 verts / 1 材质数 13）。
- `sol_mule_deployed.glb`：吊臂展开作业姿态（高 3.195 m、长 5.469 m，超行车包络）——**不用于行车**；运行时若要展开动画可绕 `crane_boom_pivot/crane_jib_pivot/crane_hook` 做 FK 或切换整件（无 GLB 动画 clip）。

**已知未验证项（m10 §7 / m11 §7）**
- 未在 Three.js/浏览器实机加载；未验证 `setLivery(1..7)` 改色观感；`tailLights/powerWake/contactPatch` 仍是 T-8/RD-06 三围硬编码（`docs/GDD/08-rig-lab.md:793` 的 R-19/R-23 是后续工作）。
- M-2：吊臂无 GLB 动画 clip（`export_animations=False`；可绕 `crane_boom_pivot/crane_jib_pivot/crane_hook` 做 FK）；θ1<12° 且 φ<−25° 会把吊钩压入地面（运行时需限位）；轴荷是静力模型；LOD1 高 +1.7 mm；`sol_mule_deployed` 只演示；实例加权 verts 65,784（按 mesh-def 为 41,100 PASS）。
- KS-2：LOD1/LOD2 未做；轮胎接地 0.8 mm 误差；前后悬超车鼻 0.11–0.13 m；`hp_sideL/R` 按 glTF +X=车左取 ±0.815（若 UI 约定相反需两行互换）；座舱下空腔；轴距 1.90 / 轮距 1.70。

### 4.4 `modules/` — A4 / m3（3 件，需接线）

**现状**：`cargo_pod` / `winch_module` / `a4_fit_t8` 在 `src/` 零引用；T-8 现有 2,228-tri `field_case` 由 `rover.js:213-232` 的 `setCargo()` 显隐（`src/main.js:470,620,638,655,674` 调用）。

**接线点（file:line）**

| 位置 | 说明 |
|---|---|
| `src/vehicle/rover.js:213-232` | `field_case` / `setCargo()`：装货舱 pod 时移出默认 `field_case`（m3 `out/fit_check.json` 的 `field_case_displaced=true`） |
| `src/vehicle/rover.js:245-262` | `layers` 按材质名染色；`a4_*` 不在表里 → 按 m3 §7.3 映射：`a4_crew_paint→ivory(body)`、`a4_crew_frame→graphite`、`a4_tap_iron→alloy`、`a4_drum_yellow→stripe`、`a4_decal`/`a4_emissive_led` 不染色 |
| `src/world/assets.js:224`（+`:197,310`） | **`recentre()` 坑**：`winch_module` bbox 中心 z +0.2241 → recentre 会偏 224 mm；`cargo_pod` +0.004（4 mm）→ 接入前必须进 `NO_RECENTRE` 或预补偿 |
| `docs/GDD-refs/m4/GDD-RigLab.md:766-771` | 硬点表（`hp_bed` 等）；m3 实测 T-8 床板筋顶 1.070 m > 表值 1.06 → 用 +15 mm 垫片（间隙 5.0/5.5 mm），建议把 `hp_bed` y 改 1.07–1.075（m3 §7.2） |
| `docs/GDD-refs/m4/GDD-RigLab.md:773` | 建议模块材质用 `sol_*` 便于 `paintLayers`；G0-b 整合 `sol_modules.glb` 时统一改名（网格/UV 不动） |
| `docs/GDD-refs/m4/GDD-RigLab.md:782-783` | 模块预算：`sol_modules.glb` ≤1.5 MB、≤30k tris、同材质合并 ≤6 draw/车 |
| draw | 两模块各 6 材质/6 prim；共享 decal 图集合并后 6 draw/车，分开挂 12 draw（与 m14 另一处「+≤4」差 2，需裁决，m3 §7.4） |
| `a4_fit_t8.glb` | 装机示意（35,286 tris / 27 材质）——**仅参考/演示，不入运行时** |

**已知未验证项（m3 §8）**
- 未在 Three.js/Electron 实机加载；LOD1 未做；只验证 T-8 装机（RD-06 `hp_bed` (0,1.66,−0.60) 宽 1.63 m，本 pod 宽 1.397 m 很可能需缩宽/短版变体；M-2/B-7 未网格碰撞）；只做 cargo2 尺寸与 winch2 变体；`a4_*` 未接涂装/尘膜；两文件各自内嵌同一套 13 图（合计 1.63 MB，合并后估 0.97 MB ≤1.5 MB）；T-8 三角面两口径（32,720 唯一 mesh vs 65,472 runtime）；朝向：车辆挂载按车辆轴系，独立展台需绕 Z 转 180°。

### 4.5 `npc/` — A2 / m4（16 件，需接线）

**现状**：`src/` 用旧 `astronaut`（`props.js:109-113` HERO；`:237` `LANDMARKS` 含 `astronaut`；`:1550` `putMouth('astronaut',...)`；`:1964`、`:2160` `put('astronaut',...)`）与 `optimus_bot`；`npc_*` 在 `src/` 零引用。

**接线点（file:line）**

| 位置 | 说明 |
|---|---|
| `src/world/props.js:109-113, 125` | 16 GLB 需加进加载表或单独 `loadModel('npc_stand_engineer_lod0')` 等 |
| `src/world/props.js:1550, 1964, 2160` | 现有 astronaut 摆点（可换 `npc_*` 姿态件；`putMouth`/`put` 接口） |
| `src/world/props.js:237` | `LANDMARKS` 集合含 `astronaut`（`lift=1.34`）；新 `npc_*` 是否进此集合需决定 |
| `src/world/props.js:217-232`（`SHELL`）| `npc_*` 材质（`npc_eng_*`/`npc_min_*` 3 个/件）不在重涂表（有意独立、避免旧规则误改；m4 §9.3） |
| `src/world/assets.js:224` | **`recentre()` 坑**：`NO_RECENTRE` 不含 `npc_*`；**point 姿态 bbox z 中心 −0.28 m、carry −0.10 m**，`recentre()` 会把脚底原点挪走 → 必须加进 `NO_RECENTRE`（或按名前缀跳过） |
| 朝向/原点 | 米制，原点双脚地面（glTF `y_min=0`），+Y 面朝 → glTF −Z（m4 §3.1） |
| LOD | 35 m 外切 LOD1 是 P0 #2 验收（`docs/GDD/12-art-pipeline.md:566`：LOD0 ≤8k / LOD1 ≤2k、「35 m 外切 LOD1 无 pop」）；`src/` 无 NPC LOD 逻辑，需在放置处按相机距离切换 |
| 合批 | 每件 root + 3 mesh/3 材质（按材质合并）；同姿态同装多实例可用 InstancedMesh×3 |

**已知未验证项（m4 §9）**
- 未在 Three.js/Electron 实测 35 m LOD 切换与 InstancedMesh 批处理（同机位轮廓 IoU 0.868–0.939 仅静态支持）。
- 0 贴图纯 PBR 因子；`npc_*` 材质未写进 `props.js` 重涂；无骨骼/蒙皮（刚性静态换件）；官方 `preview_cycles.py` 灯光按旧 −Y 面朝（本资产 +Y 面朝）。
- 16 GLB 原始合计 3.45 MB（`gzip -9` 0.90 MB）——P0 验收 #10 按压缩后达标、按未压缩略超（16 件都未 KTX2/meshopt）。

### 4.6 `signs/` — A3 / m6（4 件，需接线）

**现状（src 事实）**：`src/world/districts.js:7-14` FRONTAGES 6 条；`:16-58` `signMaterial(spec, side)` 运行时 canvas（正 1024×160 + 侧 256×160 → 每楼 2 画布/2 材质，6 楼 = 12 贴图/12 材质/18 mesh）；`:117` 门楣 `PlaneGeometry(7.831, 1.069)`；`:118` 位置 `(0, 4.485, 4.935)`；`:123` 侧片 `PlaneGeometry(1.776, 1.036)`（`:120-124` 两侧共享侧材质）；`:99` `districtBuilding`。`sign_panel*` / `storm_panel` / `signs_kit` 在 `src/` 零引用。

**接线点（file:line）**

| 位置 | 说明 |
|---|---|
| `src/world/districts.js:117-118` | `sign_panel.glb` 面 7.831×1.069 m 与门楣 1:1；根节点放 `(0, 4.485, 4.935)`，背面安装平面贴墙、+Y（导出 −Z）朝外即可换装（m6 §5） |
| `src/world/districts.js:120-124` | 侧招 1.776×1.036 m **不在 atlas v1**（G0-b atlas v2）；仍走旧 canvas |
| `src/world/districts.js:16-58` | `signMaterial()` 改造点：按 manifest UV 查表 + `MeshStandardMaterial` + `emissiveMap`（同 atlas）+ `emissiveIntensity` 接 heroLights（m6 §7 下一步） |
| `src/world/districts.js:7-14` | 6 组 name/label/sub/color/code 与 m6 `atlas/signs_atlas_manifest.json` 对账（207 tests 已断言） |
| `src/world/assets.js:224` | **`recentre()` 坑**：`NO_RECENTRE` 不含 `sign_panel*`/`storm_panel`；bbox z 中心 −0.285 / −0.160 m（`signs_kit` −0.69）→ recentre 会把贴墙面 z=0 移走 → 必须加进 `NO_RECENTRE` |
| `src/world/assets.js:109-142` | 新材质名 `sign_panel` 不在 `SHEET_MATERIALS`；全封闭且 `doubleSided:false`，无需加入（也不依赖 `audit_double_sided` 豁免） |
| 中英切换 | `sign_panel_en.glb` 与 `sign_panel.glb` 仅 16 字节（4 个 UV 的 V 浮点）；运行时只改 4 个 UV 或按 manifest 矩形偏移 → 0 贴图重载（m6 §2/§5） |
| `storm_panel` | 1.2×0.6 m 立牌（`docs/GDD/12-art-pipeline.md:264` 的「风暴警示牌」共享 atlas） |
| `signs_kit` | 459 零件合批 1 mesh/1 draw 的展示/验收件——**不可逐块摆放**；运行时用 `sign_panel`/`storm_panel` + manifest UV 矩形（m6 §7） |
| 文档冲突 | `docs/GDD/12-art-pipeline.md:413`（一页 2048² BC7 ≈4 MB）vs `:567` / `:646`（新增/改造合计 ≤3 MB）——m6 §6 已提裁决建议（资产级规格优先 / 第 10 条改口径） |
| 预算类 | m14 `art_budget_check.py:22-30` 没有 sign 类 → 落 `prop_kit` 必 FAIL；建议加 `sign_atlas` 类（`docs/g0a-refs/m6/budgets_a3.json` 是可用草案） |

**已知未验证项（m6 §7）**
- 未在真实运行时验证 GLTFLoader 加载、`audit_double_sided.mjs --check`、`primitive_census.mjs --check`、F3 夜帧直方图。
- KTX2/BC7 未落地（PNG 3.56 MB；raw RGBA 16.78 MB / 含 mip 22.4 MB）。
- mip 串色风险（9 条带+硬件样片边对边铺满、每格仅 6–10 px 安全边、无 gutter）；预览为棚拍近似（非引擎 heroLights）；`storm_panel` 英文条未单独渲染；尺寸取舍 7.831×1.069 m（非 2.4×0.6 小牌）；`signs_kit` 与 prefab 同时加载会各带一份 3.56 MB 图集（只应二选一或共享贴图）。

### 4.7 `budget-fixes/` — A6 / m9（4 件，**已入库 drop-in**）

入库后保持原有代码接线（无需改代码）：

| 资产 | 运行时接线点（file:line） | 材质/节点契约（m9 `audits/geometry_compare.json` + 本次 GLB 实读） |
|---|---|---|
| `astronaut` | `props.js:109-113` HERO；`:1550` `putMouth('astronaut',...)`；`:1964`、`:2160` `put('astronaut',...)`；`:237` LANDMARKS；`assets.js:116-125` `SHEET_MATERIALS` 含 `hull_white/hull_warm/steel/light_cyan/acc_orange` | 8 材质名不变（`dark_panel, steel, light_cyan, hull_warm, hull_white, glass_pane, acc_orange, visor_gold`）；101 节点名/变换不变；bbox Δ 0.0045 m |
| `sol_rover` | `rover.js:187` `loadModel('sol_rover')`；`:203-208` 6 个 `wheelpivot_0..5`；`:212` `sensor_pan`；`:245-252` layers；`:264-280` `setLivery` | 13 材质名不变（`sol_ivory…sol_tyre`）；14 节点不变；bbox Δ 0 |
| `starship_stack` | `props.js:109-113` HERO；`:1783` `cloneModel(models['starship_stack'])`；`:1626` 跳过合并正则含 `starship_stack`；`assets.js:224` `NO_RECENTRE` 已含 `starship_stack`；`catch.js:8` 断言 `hot_ring` 节点存在（保留） | 12 材质名不变；67 节点不变；`hot_ring` 在（本次实读节点表）；bbox Δ 0 |
| `drum_crate` | `props.js:113` HERO；`:1881` `putClear('drum_crate',...)`；`:2028` `putSolid('drum_crate',...)`；`:2283` `putClear('drum_crate',...)` | 7 材质名不变；19 节点不变；bbox Δ 0；贴图 16.24→5.73 MB raw、1000→512 px、仍 15 图 |

**已知未验证项（m9 §4）**
- 未在 Three.js/浏览器实机加载 / draw / 显存 / F1/F3/F5；材质名虽同，调色/发光只静态核对。
- 减面是保形降细分：<35 m 极近景可能见轻微折线（starship 圆周 56 段、rover 轮/杆 16 边、astronaut 臂/腿 7–8 边）；`drum_crate` steel 512 px → 4.9 mm/px；未做 LOD1/LOD2。
- 构建链版本差异：纯色（不采样贴图）primitive 缺 UV 的计数变化（astronaut 42→94、drum_crate 0→2）；所有带贴图 primitive 均有 UV。

## 5. `recentre()` 坐标垫片风险表（实测）

`src/world/assets.js:304-316` 的 `loadModel(name)`：不在 `NO_RECENTRE`（`:224`）的模型会在 `:310` 调 `recentre()`；`assets.js:197-207` 把**所有子节点** x/z 各减 bbox 中心 `(bmin+bmax)/2`（y 不动；|dx|,|dz|<1e-4 时直接 return）。新资产都是按自身原点建模的（墙角/地面、贴墙面、脚底、硬点），很多 bbox 中心 ≠ 原点。

下表 = `MANIFEST.json → recentre_shift_xz` 中 |x| 或 |z| ≥ 0.01 m 的 **30 件（其余 16 件 <1 cm）**（按最大偏移排序；完整 46 件数值都在 MANIFEST 里）：

| 资产 | bbox 中心 x（m） | bbox 中心 z（m） | 状态 |
|---|---:|---:|---|
| `hub/hub_duct.glb` | +0 | -0.875 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_shell_v1.glb` | +0 | -0.81 | 需接线：入 `NO_RECENTRE`（合成场景） |
| `hub/hub_portal.glb` | +0.09 | -0.765 | 需接线：入 `NO_RECENTRE` |
| `signs/signs_kit.glb` | +0 | -0.69 | 需接线：入 `NO_RECENTRE` |
| `modules/a4_fit_t8.glb` | +0 | +0.299 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_wayfind.glb` | +0 | +0.296 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_lights.glb` | +0.005 | +0.2959 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_point_engineer_lod0.glb` | -0.0166 | -0.2869 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_point_engineer_lod1.glb` | -0.0166 | -0.2859 | 需接线：入 `NO_RECENTRE` |
| `signs/sign_panel.glb` | +0 | -0.2852 | 需接线：入 `NO_RECENTRE` |
| `signs/sign_panel_en.glb` | +0 | -0.2852 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_point_miner_lod1.glb` | -0.0166 | -0.2791 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_point_miner_lod0.glb` | -0.0166 | -0.2751 | 需接线：入 `NO_RECENTRE` |
| `modules/winch_module.glb` | +0.01 | +0.2241 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_storage.glb` | -0.0125 | -0.22 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_window.glb` | +0 | -0.205 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_lounge.glb` | +0.195 | -0.0765 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_console.glb` | +0 | -0.17 | 需接线：入 `NO_RECENTRE` |
| `signs/storm_panel.glb` | +0 | -0.16 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_carry_engineer_lod0.glb` | +0 | -0.1055 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_carry_engineer_lod1.glb` | +0 | -0.1045 | 需接线：入 `NO_RECENTRE` |
| `budget-fixes/astronaut.glb` | -0.0023 | -0.0961 | 已入库 drop-in（与旧件同值，行为不变） |
| `npc/npc_carry_miner_lod1.glb` | +0 | -0.0875 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_carry_miner_lod0.glb` | +0 | -0.0855 | 需接线：入 `NO_RECENTRE` |
| `hub/hub_planter.glb` | -0.005 | -0.0491 | 需接线：入 `NO_RECENTRE` |
| `vehicles/sol_mule_deployed.glb` | +0 | -0.0374 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_wave_engineer_lod1.glb` | +0.0113 | -0.0169 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_wave_engineer_lod0.glb` | +0.0091 | -0.0149 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_stand_miner_lod0.glb` | +0.0047 | +0.0123 | 需接线：入 `NO_RECENTRE` |
| `npc/npc_wave_miner_lod1.glb` | +0.0113 | +0.0001 | 需接线：入 `NO_RECENTRE` |

- 其余 16 件（`recentre()` 实际为 no-op，≤1 cm）：`hub/hub_ceiling.glb`、`hub/hub_floor.glb`、`hub/hub_walls.glb`、`crane/overhead_crane.glb`、`crane/overhead_crane_lod1.glb`、`vehicles/sol_kestrel.glb`、`vehicles/sol_mule.glb`、`vehicles/sol_mule_lod1.glb`、`modules/cargo_pod.glb`、`npc/npc_stand_engineer_lod0.glb`、`npc/npc_stand_engineer_lod1.glb`、`npc/npc_stand_miner_lod1.glb`、`npc/npc_wave_miner_lod0.glb`、`budget-fixes/drum_crate.glb`、`budget-fixes/sol_rover.glb`、`budget-fixes/starship_stack.glb`。
- 说明：4 件已入库 drop-in 里 `sol_rover`/`starship_stack`/`drum_crate` 为 0（旧件也如此）；`astronaut` 的 −0.096 m 与旧件同值（m9 parity：bbox Δ ≤0.0045、节点变换不变）→ **既有行为不变**；`overhead_crane` 新件 z 居中 → 0（旧件 −1.0448 m，`carryOnPortal` 用 Box3 现推，读数已复核一致）。
- 接入动作：把 §4 中要接入的名字（`hub_shell_v1` + 12 prefab、`overhead_crane_lod1`、`sol_kestrel`、`cargo_pod`/`winch_module`、16 个 `npc_*`、`sign_panel*`/`storm_panel`）加入 `assets.js:224` 的 `NO_RECENTRE` 集合（该集合是**名字精确匹配**，`loadModel` 用 `name.split('/').pop()` 比较）。

## 6. 未验证项汇总（全局）

- **没有 node / Chromium 运行时**：46 件都没有在 Three.js r169 / WebGL2 / Electron 45 的 `GLTFLoader` 里实际加载、渲染、计 `renderer.info.render.calls` 或帧时间；所有 draw 数都是结构下界（材质/primitive 数）。
- `audit_double_sided.mjs --check`、`primitive_census.mjs --check`（node 工具）未实跑。
- 预览只有 Cycles CPU 700×860 PNG（`docs/GDD-assets/*/*.png`）；无引擎内截图；引擎内 F1/F3/F5 直方图未测。
- 41 件需接线资产的 `loadModel` 接入尚未发生（W1 / G0-b）；`hub` 朝向 180°、NPC LOD、crane LOD1、车辆新分支、招牌 atlas 化都未在引擎里验证。
- 未做 KTX2/meshopt（signs/crane/hub 带 PNG 内嵌）；未做 LOD1（除 `overhead_crane_lod1` 与 `sol_mule_lod1`）。
- 剪影/审美判断仍建议人工过一眼 `docs/GDD-assets/*/*.png` 原图（本环境无 GUI）。

## 7. 来源、复跑与改动边界

**本 WP 产物**（只新建 3 个文件，未改 `docs/GDD-assets/README.md` 与任何 `src/`/`public/`/其它文档）：
- `docs/GDD-assets/MANIFEST.json` — 机读台账（46 件）
- `docs/GDD-assets/INTEGRATION.md` — 本文件
- `docs/GDD-assets/build_manifest.py` — 生成/校验脚本

**复跑命令（cwd = 仓库根）**

```bash
# 重建 + 校验 MANIFEST（确定性：无时间戳，重跑逐字节相同）
python3 docs/GDD-assets/build_manifest.py
python3 docs/GDD-assets/build_manifest.py --check
# 期望：MANIFEST_CHECK PASS files=46 drop_in=5/46 parser_match=46/46

# 入库后预算闸（51 全库）
python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all | tail -1
# 期望：SUMMARY assets=51 pass=35 fail=16  (exit 1)
```

**来源报告 / 审计 JSON（本台账引用的数字与接线点出处）**

| 组 | 报告 | 审计/黄金数据 |
|---|---|---|
| hub (A1) | `docs/g0a-refs/m2/REPORT.md` | `docs/g0a-refs/m2/audit_after.json`、`out/hub_layout.json`、`out/hub_aabb.json` |
| crane (A5) | `docs/g0a-refs/m16/REPORT.md` | `docs/g0a-refs/m16/audit/after_lod0.json`、`after_lod1.json`、`build_manifest.json` |
| vehicles M-2 (A8) | `docs/g0a-refs/m10/REPORT.md` | `docs/g0a-refs/m10/audit/sol_mule_after.json`、`audit/budgets_mule.json` |
| vehicles KS-2 (A7) | `docs/g0a-refs/m11/REPORT.md` | `docs/g0a-refs/m11/audit/kestrel_audit.json`、`audit/budgets_3a_with_kestrel.json` |
| modules (A4) | `docs/g0a-refs/m3/REPORT.md` | `docs/g0a-refs/m3/out/audit_a4_after.json`、`out/fit_check.json`、`budgets_a4.json` |
| npc (A2) | `docs/g0a-refs/m4/REPORT.md` | `docs/g0a-refs/m4/audit/npc_audit.json`、`audit/budgets_slice_npc.json` |
| signs (A3) | `docs/g0a-refs/m6/REPORT.md` | `docs/g0a-refs/m6/audit/after.json`、`atlas/signs_atlas_manifest.json`、`budgets_a3.json` |
| budget-fixes (A6) | `docs/g0a-refs/m9/REPORT.md` | `docs/g0a-refs/m9/audits/after_four.json`、`audits/geometry_compare.json`、`audits/budget_after.txt` |
| 入库 (WP-04) | `docs/GDD/canon/asset-integration.md` | 复制前后 sha256、parity、审计前后 |

> 并发备注：WP-12 的 QA harness 在 15:33 重跑过部分成员的审计脚本，会改写 `docs/g0a-refs/m9/audits/a6_before_after.json` 等「before/after 投影」文件（after==before 口径）；本台账只引用**成员 `out/` 交付件的 after 值**（`after_four.json` 等未被改写）与 `docs/GDD/canon/asset-integration.md` 里保存的入库前/后基线。
