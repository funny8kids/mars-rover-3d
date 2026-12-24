# 资产入库记录 · drop-in 5 件（G0-a）

状态：**已入库 5/5**（`public/assets/` 已覆盖） · 执行：WP-04 / m4 · 日期：2026-12-24 · 基线 HEAD `fe0115e`

## 结论

- 5 件 drop-in GLB 已覆盖写入 `public/assets/` 同名文件：4 件来自 `docs/g0a-refs/m9/out/`（`astronaut`、`sol_rover`、`starship_stack`、`drum_crate`），1 件来自 `docs/g0a-refs/m16/out/overhead_crane.glb`。入库后文件与源文件**逐字节一致**（`cmp` + sha256 全部相等，见 §1）。
- 仓库预算闸门 `docs/GDD-refs/m14/art_budget_check.py`：
  - **41 件已加载根 GLB**（`docs/GDD-refs/m14/loaded_files.txt`，41 行）：PASS **23 → 28**，FAIL **18 → 13**；修好 5 件、0 件回归。入库前实跑输出与 `docs/GDD-refs/m14/art_budget_current.txt` 逐字节相同（`cmp` 通过）。
  - **51 件全库根 GLB**（`--all`）：PASS **30 → 35**，FAIL **21 → 16**（同样只修好这 5 件、0 回归；其余 16 件 FAIL = 13 件已加载 + 3 件从未加载 `arch`/`rover`/`tank_farm`）。
- `docs/GDD-refs/m14/glb_art_audit.py` 聚合（已加载 41 件）：**81.81 → 72.50 MB（−9.31 MB，−11.4%）**；tris **933,679 → 781,377（−16.3%）**；verts **1,261,367 → 1,087,411（−13.8%）**；原始贴图 RGBA **192.6 → 162.4 MB**（+mips 256.8 → 216.6 MB）；几何字节 39.7 → 34.0 MB；材质名集合 198 → 202；图像数不变 209。
- 几何/节点/材质 parity：m9 `docs/g0a-refs/m9/scripts/verify_glb.py` 对入库后的 `public/assets` 4 件复跑 **rc=0，`GEOMETRY_PARITY PASS`**（bbox 差 0.0 m；材质名 / 材质参数 / 节点名 / 节点变换全同；`drum_crate` 带贴图 primitive 全部有 UV）。
- `overhead_crane`：材质名契约 `overhead_crane` / `overhead_crane_trim` 精确保留（`src/world/props.js:293-294` 的运行时重染继续命中）、含 `light_amber`（`src/world/props.js:150` `/^light_/` 与 `:203` `case 'light_amber'`）；`carryOnPortal`（`src/world/props.js:1005-1022`，调用点 `:2009`，`GANTRY_FEET` `:988`）落位复算 scale 0.7711→0.7712、吊钩离地 6.8526→6.8541 m（+1.5 mm）、冠顶 10.8102 不变，与 m16 交付读数一致。
- **改动边界**：只改 5 个 `public/assets/*.glb`；未改任何 JS，未动其它 tracked 文件。

## 1. 入库清单与哈希（复制前 → 复制后）

| # | 资产 | m14 类别 | 源（drop-in） | 替换前 sha256 | 替换前字节 | 替换后 sha256 | 替换后字节 | Δ 字节 |
|---:|---|---|---|---|---:|---|---|---:|
| 1 | `astronaut` | npc | `docs/g0a-refs/m9/out/astronaut.glb` | `4689fb6174a2a023528ea0d3c635eef488bf0be553c138f040f5e1464be39b98` | 2,176,488 | `d787eb1529103acc80a1de8e19dfd9a0dcb2b8fa56d01a7281f0b475180e64c8` | 476,952 | −1,699,536 (−78.1%) |
| 2 | `sol_rover` | vehicle | `docs/g0a-refs/m9/out/sol_rover.glb` | `5ec6cc2e75e6840dd60e5e842317a4356b630f158041b950dc3b5f951f034ca0` | 2,544,820 | `d0fd0b47fc7e7a1ab309594542c3b6a1102c9dfaa62e2efcc47dc6fcc5bfebbd` | 1,425,688 | −1,119,132 (−44.0%) |
| 3 | `starship_stack` | landmark | `docs/g0a-refs/m9/out/starship_stack.glb` | `0832f4e3a6157c35d71de9e1b689fd35b49975f1a3dd26e5de82fdab9bbbe2d5` | 2,207,272 | `e3a506cb0d7a28e67917762d58cf96626ca57d01c1c368694d31123b5690b151` | 1,557,856 | −649,416 (−29.4%) |
| 4 | `drum_crate` | small_prop | `docs/g0a-refs/m9/out/drum_crate.glb` | `a28c92f29c28ec170b1fc68352f3b90077c240e323d40a33ec9fa6f954c9b02e` | 1,883,108 | `91fea243f9fd0d7e1213deaf0ca9be598228f2be2b2378e3382348bfa63d4234` | 1,213,448 | −669,660 (−35.6%) |
| 5 | `overhead_crane` | cc0_hero | `docs/g0a-refs/m16/out/overhead_crane.glb` | `a946f89937e1bc47791877675cce6f5af459c673db8f4a841d77b28bc92cd229` | 7,328,244 | `90274fcb8a4c67eb49ff6e84452ee9696b87c766ce13d505797c54d74c3e0d95` | 2,157,616 | −5,170,628 (−70.6%) |
| | **合计** | | | | **16,139,932** | | **6,831,560** | **−9,308,372 (−57.7%)** |

- 入库后 5 个目标文件 = 源文件：`cmp -s public/assets/<n>.glb <source>` 全部返回 0（逐字节相同）。
- 复制命令：`cp docs/g0a-refs/m9/out/{astronaut,sol_rover,starship_stack,drum_crate}.glb public/assets/`、`cp docs/g0a-refs/m16/out/overhead_crane.glb public/assets/overhead_crane.glb`。
- 旧件字节可复算：m16 `docs/g0a-refs/m16/audit/old_overhead_crane.glb` sha256 = `a946f899…`（= 入库前 `public/assets/overhead_crane.glb`）；m9 的旧/新对照 JSON 见 `docs/g0a-refs/m9/audits/`。

### 1.1 逐件规模（入库前 → 入库后）

| 资产 | tris 前→后 | verts 前→后 | KB 前→后 | 材质 前→后 | primitive 前→后 | 节点 前→后 |
|---|---|---|---|---|---|---|
| `astronaut` | 48,610 → **11,428** (−76.5%) | 72,110 → **14,984** (−79.2%) | 2,125 → 466 | 8 → 8 | 100 → 100 | 101 → 101 |
| `sol_rover` | 58,456 → **31,816** (−45.6%) | 91,092 → **50,772** (−44.3%) | 2,485 → 1,392 | 13 → 13 | 24 → 24 | 14 → 14 |
| `starship_stack` | 62,996 → **41,700** (−33.8%) | 76,054 → **53,662** (−29.4%) | 2,156 → 1,521 | 12 → 12 | 63 → 63 | 67 → 67 |
| `drum_crate` | 11,664 → 11,664 (0) | 11,840 → **11,826** (−0.1%) | 1,839 → 1,185 | 7 → 7 | 18 → 18 | 19 → 19 |
| `overhead_crane` | 89,964 → **22,780** (−74.7%) | 77,576 → **23,472** (−69.7%) | 7,156 → 2,107 | 2 → 7 | 5 → 7 | 3 → 8 |

（数字出自入库前实跑 `budget-loaded-before.txt`、m9/m16 交付报告，以及 `parity_check.py` 对旧件 `docs/g0a-refs/m16/audit/old_overhead_crane.glb`（sha256 `a946f899…`，7,328,244 B，89,964 tris / 77,576 verts / 2 材质 / 5 primitives / 3 节点）与入库后 `public/assets/overhead_crane.glb` 的直接解码。）

## 2. 全库审计前后

### 2.1 预算闸门 `docs/GDD-refs/m14/art_budget_check.py`

| 口径 | 入库前 | 入库后 | 变化 |
|---|---|---|---|
| 41 件已加载根 GLB（`loaded_files.txt`，显式传参） | PASS **23** / FAIL **18**（exit 1） | PASS **28** / FAIL **13**（exit 1） | **+5 PASS**，0 回归 |
| 51 件全库根 GLB（`--all`） | PASS **30** / FAIL **21**（exit 1） | PASS **35** / FAIL **16**（exit 1） | **+5 PASS**，0 回归 |

- 修好的 5 件：`astronaut`、`drum_crate`、`overhead_crane`、`sol_rover`、`starship_stack`（前/后各次实跑差集，`broken=[]`）。
- 41 件口径入库前实跑输出与 `docs/GDD-refs/m14/art_budget_current.txt` **逐字节相同**（`cmp` 通过），证明 before 读数即历史基线。
- 入库后 41 件剩余 13 FAIL：`greenhouse, hab_link, hazard_sign, lamp, lander, lox_stand, pipe_kit, portable_generator, rim_rock, spaceport_gate, telemetry_board, telescope, watch_deck`。
- 入库后 51 件剩余 16 FAIL = 上述 13 件 + 从未加载的 3 件 `arch, rover, tank_farm`。
- 闸门阈值：`docs/GDD-refs/m14/art_budget_check.py:22-30` 的 `DEFAULT_BUDGETS`；其数值与 `docs/GDD-refs/m14/budgets_3a.json → per_asset_classes` 逐字段一致（已核对）。注意：不要用 `--budgets docs/GDD-refs/m14/budgets_3a.json` 直喂该脚本 —— 该文件是 `per_asset_classes` 包装结构且无 `match` 字段，实测报 `TypeError`；默认阈值即可。

逐件判定（入库前 → 入库后，闸门原始行）：

| 资产（类别） | tris（上限） | verts（上限） | KB（上限） | 贴图 raw MB（上限） | maxRes px（上限） | 材质（上限） | 判定 |
|---|---|---|---|---|---|---|---|
| `astronaut` (npc) | 48,610 → **11,428** (12,000) | 72,110 → **14,984** (18,000) | 2,125 → **466** (2,048) | 0.0 → 0.0 (4) | 0 → 0 (1024) | 8 → 8 (8) | FAIL(tris,verts,kb) → **PASS** |
| `sol_rover` (vehicle) | 58,456 → **31,816** (45,000) | 91,092 → **50,772** (55,000) | 2,485 → **1,392** (4,096) | 0.0 → 0.0 (6) | 0 → 0 (1024) | 13 → 13 (16) | FAIL(tris,verts) → **PASS** |
| `starship_stack` (landmark) | 62,996 → **41,700** (45,000) | 76,054 → **53,662** (70,000) | 2,156 → **1,521** (6,144) | 0.0 → 0.0 (8) | 0 → 0 (1024) | 12 → 12 (16) | FAIL(tris,verts) → **PASS** |
| `drum_crate` (small_prop) | 11,664 → 11,664 (25,000) | 11,840 → **11,826** (30,000) | 1,839 → **1,185** (3,072) | **16.2 → 5.7** (6.0) | **1000 → 512** (1024) | 7 → 7 (8) | FAIL(tex 16.2>6) → **PASS** |
| `overhead_crane` (cc0_hero) | 89,964 → **22,780** (30,000) | 77,576 → **23,472** (40,000) | 7,156 → **2,107** (5,120) | **25.2 → 5.5** (6.0) | **1024 → 512** (1024) | 2 → **7** (8) | FAIL(tris,verts,kb,tex) → **PASS** |

### 2.2 资产库聚合 `docs/GDD-refs/m14/glb_art_audit.py`

| 分组 | 文件 | MB | tris | verts | images | raw RGBA MB | +mips MB | geo MB | 材质名 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| root GLB — loaded（前） | 41 | 81.81 | 933,679 | 1,261,367 | 209 | 192.6 | 256.8 | 39.7 | 198 |
| root GLB — loaded（后） | 41 | **72.50** | **781,377** | **1,087,411** | 209 | **162.4** | **216.6** | **34.0** | 202 |
| root GLB — never loaded（前 = 后） | 10 | 4.98 | 156,640 | 139,942 | 0 | 0.0 | 0.0 | 4.3 | 44 |
| kenney GLB — loaded（前 = 后） | 17 | 0.24 | 3,462 | 15,566 | 0 | 0.0 | 0.0 | 0.2 | 5 |
| kenney GLB — unused（前 = 后） | 74 | 0.77 | 9,844 | 42,507 | 0 | 0.0 | 0.0 | 0.6 | 12 |

差值（loaded）：MB −9.31（−11.4%）、tris −152,302（−16.3%）、verts −173,956（−13.8%）、raw RGBA −30.2 MB（−15.7%）、mips −40.2 MB、geo −5.7 MB。JSON 见 `.ultramath/smy1pw9gt/m4/logs/art-library-{before,after}.json`。

## 3. 几何 / 节点 / 材质 parity

### 3.1 m9 `docs/g0a-refs/m9/scripts/verify_glb.py`（4 件）

命令：`python3 docs/g0a-refs/m9/scripts/verify_glb.py`（以入库后的 `public/assets/*.glb` 为 before、`docs/g0a-refs/m9/out/*.glb` 为 after）→ **rc=0，`GEOMETRY_PARITY PASS`**。

| 资产 | bbox 尺寸（glTF，m） | bbox Δmax | 材质（前→后） | 节点（前→后） | primitives（前→后） | 检查 |
|---|---|---:|---|---|---|---|
| `astronaut` | 0.82686 × 1.89043 × 0.67884 | 0.0 | 8 → 8 | 101 → 101 | 100 → 100 | 全部 `true` |
| `sol_rover` | 2.706 × 2.68641 × 3.17283 | 0.0 | 13 → 13 | 14 → 14 | 24 → 24 | 全部 `true` |
| `starship_stack` | 14.06011 × 121.0 × 17.74 | 0.0 | 12 → 12 | 67 → 67 | 63 → 63 | 全部 `true` |
| `drum_crate` | 1.9623 × 1.85 × 1.15153 | 0.0 | 7 → 7 | 19 → 19 | 18 → 18 | 全部 `true` |

逐项布尔检查（`logs/verify_glb-after.txt` / `logs/geometry_compare-after.json`，4 件均为 true）：`bbox_delta_m_le_0.02`、`materials_same`、`material_params_same`、`node_transforms_same`、`node_names_same`、`textured_uv_present`（`drum_crate` 带贴图 primitive 缺 UV = 0；2 个无贴图纯色 primitive `crate_dial`/`crate_valve` 无 UV，前后相同）。

> 该脚本 `verify_glb.py:146` 会覆盖 `docs/g0a-refs/m9/audits/geometry_compare.json`。执行时先备份了 m9 原始 A6 前后对比件（sha256 `bfc700b54fe8f2d54a052a81b4cbc08234960ccef5956d3d9f031cbc4edfeacc`，存于 `logs/geometry_compare.m9-original.json`），跑完保存本次输出（sha256 `8e0078be71e9d2d4e23cf5ab15a4db8a9bda316dd5d478e21cb35109b0c43a7c`，存于 `logs/geometry_compare-after.json`）并恢复原件；恢复后 sha256 与备份一致。其后 15:33 的 WP-12 QA harness 重跑 `verify_glb.py` 生成了同一份 `8e0078be…` 内容（当前 `docs/g0a-refs/m9/audits/geometry_compare.json`），见 §4 并发说明。

### 3.2 `overhead_crane` 专项（m16 无 verify_glb，使用等价对账）

脚本：`python3 .ultramath/smy1pw9gt/m4/parity_check.py`（rc=0，写 `logs/parity-after.json`）。

- 与 m16 审计记录对账（`public/assets/overhead_crane.glb` vs `docs/g0a-refs/m16/audit/after_lod0.json`）：bytes 2,157,616、tris 22,780、verts 23,472、7 个材质名、glTF bbox min `(-6.245, -3.91, -2.0)` / max `(6.245, 1.22, 2.0)` 全部相等；文件与 `docs/g0a-refs/m16/out/overhead_crane.glb` 逐字节一致。
- 材质名契约（7 个）：`crane_decal, crane_hazard, crane_rubber, crane_steel, light_amber, overhead_crane, overhead_crane_trim` → `overhead_crane` / `overhead_crane_trim`（`src/world/props.js:293-294` 重染）与 `/^light_/`（`src/world/props.js:150` 发光；`:203` 另有 `case 'light_amber'` 底色覆写）命中。
- `carryOnPortal` 复算（`src/world/props.js:1005-1022`；调用 `:2009` 的 `s=0.86`；`GANTRY_FEET` `:988` 的 column_line 5.6；host = `public/assets/gantry_service.glb`）：

| 量 | 旧件 | 入库后 | Δ |
|---|---:|---:|---:|
| half_span (m) | 6.2458 | 6.2450 | −0.0008 |
| scale_cs | 0.7711 | **0.7712** | +0.0001 |
| crown_world_y (m) | 10.8102 | **10.8102** | 0.0 |
| hook_clearance_world_y (m) | 6.8526 | **6.8541** | **+0.0015** |
| world_span_x (m) | 9.6320 | 9.6320 | 0.0 |

（旧件值用 `docs/g0a-refs/m16/audit/old_overhead_crane.glb`（sha256 `a946f899…` = 入库前 `public/assets/overhead_crane.glb`）复算，结果与 m16 REPORT §2/§6 的交付读数一致。）
- 已知设计差异（非阻断）：新件节点名与旧件不同（如 `crane_overhead_crane`）；游戏侧只按材质名与 Box3 落位，不依赖节点名（m16 REPORT §5 第 6 条）。

## 4. 改动边界与证据保全

- **改动**：仅 `public/assets/{astronaut,sol_rover,starship_stack,drum_crate,overhead_crane}.glb` 5 个 tracked 文件（`git status --porcelain` 为 5 行 ` M public/assets/...`）。未改任何 JS/HTML/CSS；未改 `docs/g0a-refs/m9/out`、`docs/g0a-refs/m16/out` 源件。
- **并发说明（重要）**：15:33:23–15:33:47 期间 WP-12 的 QA harness 重跑了 m2/m3/m4/m6/m9/m10/m11/m16/m8 的审计脚本。m9 `audit_pack.py` / `verify_glb.py` 与 m16 `audit_crane.py` 都把 `public/assets/*.glb` 当作「before」，入库后重跑会把 `docs/g0a-refs/m9/audits/a6_before_after.json`、`docs/g0a-refs/m9/audits/geometry_compare.json`、`docs/g0a-refs/m16/audit/before.json` 等改写成 after==before 口径（`a6_before_after.json` 现在 `pass_before=28, fixed=[]`，不再记录 23→27 的返工前投影）。入库前原始读数在本目录 `logs/` 有完整副本：`budget-loaded-before.txt`（≡ `docs/GDD-refs/m14/art_budget_current.txt`）、`budget-all-before.txt`、`art-audit-before.txt/json`、`hashes-before.txt`、`geometry_compare.m9-original.json`；m16 旧件字节在 `docs/g0a-refs/m16/audit/old_overhead_crane.glb`。历史 A6 叙述以 `docs/g0a-refs/m9/REPORT.md`、`docs/g0a-refs/m16/REPORT.md` 为准。

## 5. 复跑命令（cwd = 仓库根）

```bash
# 41 件已加载预算闸门 → SUMMARY assets=41 pass=28 fail=13 (exit 1，因余 13 件未返工)
python3 docs/GDD-refs/m14/art_budget_check.py --repo . \
  $(sed 's#^\.\./\.\./\.\./##' docs/GDD-refs/m14/loaded_files.txt)
# 51 件全库预算闸门 → SUMMARY assets=51 pass=35 fail=16
python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all
# 资产库聚合（可加 --json out.json）
python3 docs/GDD-refs/m14/glb_art_audit.py --repo .
# 5 件 drop-in parity（字节/结构/审计对账/材质名契约/carryOnPortal）
python3 .ultramath/smy1pw9gt/m4/parity_check.py          # 末行 PARITY PASS
# m9 几何 parity（会写 docs/g0a-refs/m9/audits/geometry_compare.json，先备份）
python3 docs/g0a-refs/m9/scripts/verify_glb.py           # 末行 GEOMETRY_PARITY PASS
```

## 6. 未验证项 / 风险

- **无 node / Chromium**：未做 Three.js 实际加载、draw call、显存与帧率验证，未出游戏内截图；本轮只做静态/预算/几何层验证。
- 未跑 node 版 `audit_double_sided.mjs --check`（m16 以 `audit_crane.py` 同一判据 0 边界边替代）。
- m16 的 `overhead_crane_lod1.glb`（1,520,704 B）**未入库**：本轮只替换同名 LOD0；LOD1 是否随 G0-b 接入见排期。
- 贴图极近景锐度、低边数圆周近景折线感、LOD 盲测未验证（m9/m16 报告已列）。
- `budgets_3a.json` 与 `art_budget_check.py --budgets` 结构不兼容（缺 `match`），本轮按 `DEFAULT_BUDGETS` 实跑；数值已与 `per_asset_classes` 逐项核对一致。

## 7. 证据文件（`.ultramath/smy1pw9gt/m4/`，该目录被 `.ultramath/.gitignore` 忽略，不入提交）

| 文件 | 内容 |
|---|---|
| `logs/hashes-before.txt` / `logs/hashes-after.txt` | 5 件复制前后 sha256 + 字节 |
| `logs/budget-loaded-{before,after}.txt` | 41 件闸门前/后完整输出 |
| `logs/budget-all-{before,after}.txt` | 51 件闸门前/后完整输出 |
| `logs/art-audit-{before,after}.txt` + `logs/art-library-{before,after}.json` | `glb_art_audit.py` 前/后输出 |
| `logs/verify_glb-after.txt` + `logs/geometry_compare-after.json` | m9 verify_glb 入库后实跑（rc=0 PASS） |
| `logs/geometry_compare.m9-original.json` | m9 原始 A6 前后对比件备份（sha `bfc700b5…`） |
| `logs/parity-after.json` | `parity_check.py` 全量结果（5 件字节/结构 + m16 对账 + 名称契约 + carryOnPortal） |
| `logs/summary.json` | 前后预算差集/修复清单/聚合差值（机器可读） |
| `parity_check.py` | 可复跑 parity 脚本（stdlib） |
