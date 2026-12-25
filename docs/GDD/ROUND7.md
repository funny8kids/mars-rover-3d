# 第七轮 · 「霓虹余晖」—— 赛博朋克 2077 式宏大场景（满编蜂群 · 无头 Blender）

> 用户要求：“场景不够宏大，没有赛博朋克 2077 的感觉，需要宏大恢弘的场景制作。”
> 蜂群 `smy2g33zh`（16 成员 · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人 · 300 分钟）：
> **15/16 验收**（m13 `neon_life.js` 步数耗尽无产物结束，由协调者按同一接口补写并自测）。
> 成员产物在 `.ultramath/smy2g33zh/`（gitignored）；脚本/报告/模块档案已复制到
> `docs/g0a-refs/round7/`（`scripts/m1..m16`、`reports/m*/REPORT.md`、`modules/`、`out/`）。

## 1. 结果一览

| 内容 | 交付 |
|---|---|
| 9 件新 GLB 巨构（`public/assets/mega_*.glb`） | `mega_spire` 轨道电梯通天塔、`mega_arcology_a` 霓虹方舟阶梯巨构、`mega_arcology_b` 双子巨塔、`mega_skyline` 地平线天际线环（28 塔 + 巨蛋/独石/天线塔）、`mega_maglev` 高架磁浮环廊套件、`mega_holo_ads` 全息广告牌套件、`mega_airships` 飞艇编队套件、`mega_gate` 星门巨环门、`mega_refinery` 炼厂烟囱森林 |
| 6 个 JS/着色器模块 | `src/world/sky.js`（带环气态巨行星/银河星云/极光/流星/8 方位城市光穹）、`src/world/environment.js`（夜雾 0.00130/暮 0.00205/昼 0.00300、靛青品红调色、冷青月光 + 品红/青无影补光）、`src/fx/post.js`（半分辨率 anamorphic 光条、青-品红分离、夜间色散、扫描线/全息噪）、`src/fx/neon_weather.js`（雨丝/余烬/贴地雾片）、`src/fx/neon_life.js`（协调者补写：空中车流光轨/航标灯/探照光柱/广告脉冲，3 draws / 840 tris）、`src/world/megacity.js`（98 实例组装/按材质合并静态批次/飞艇巡航） |
| 影像档案 | `docs/g0a-refs/round7/modules/`（6 个模块快照） |
| 布局审计 | `docs/g0a-refs/round7/out/megacity_plan.json`（98 实例 + 6 视点视线审计：6/6 PASS） |
| 验收门 | `docs/g0a-refs/round7/out/verify_round7.py`（集成后 `--src public/assets` → 18/18 PASS） |
| 性能预算 | `docs/g0a-refs/round7/out/PERF-BUDGET.md` |

### 9 件新 GLB（全部 `prop_kit` 预算 PASS、three r169 GLTFLoader ok、visual_audit 全零）

| 资产 | tris | verts | KB | 材质 | 贴图 | 节点 |
|---|---:|---:|---:|---:|---|---|
| mega_spire | 19,104 | 27,330 | 1,107 | 9 | 1024² 窗格 | 7（base/shaft/crown/tether/climber×3） |
| mega_arcology_a | 14,046 | 24,218 | 1,074 | 10 | 1024² | 1（arcology_assembly） |
| mega_arcology_b | 24,724 | 24,480 | 940 | 10 | 1024² | 7（root + podium/twin_a/twin_b/skybridge×3） |
| mega_skyline | 23,296 | 26,079 | 1,065 | 10 | 1024² | 31（sky_tower_00..27 + 3 地标） |
| mega_maglev | 5,964 | 11,694 | 425 | 9 | 512² | 3（span/pylon/station） |
| mega_holo_ads | 10,500 | 14,973 | 735 | 10 | 1024² 广告图集 | 5（billboard_a/b/c, neon_arch, light_pylon） |
| mega_airships | 18,312 | 18,142 | 1,098 | 10 | 1024²+512² | 4（airship_a/b, flyer_a/b） |
| mega_gate | 17,312 | 23,444 | 866 | 10 | 512² | 4（gate_ring/pylon_l/pylon_r/base） |
| mega_refinery | 23,448 | 28,963 | 1,144 | 9 | 512² | 10（stack_1..4, cooling_a/b, furnace, pipe_rack_1/2, refinery_base） |
| **合计** | **156,706** | — | **8,454 KB** | 13 个共享命名 | — | — |

共享调色板 `mega_dark/steel/hull/rust/glass/trim/windows/ads` + `neon_cyan/magenta/amber/white/red`，
全部单面闭合实体、带 `KHR_materials_emissive_strength`（窗 2.6、青/品红 5.0、琥珀 4.5、白 4.0、红 6.0、广告 3.5）。
几何审计（`visual_audit.py`）：9 件全部 `inverted=0 / degenerate=0 / nonmanifold=0 / boundary=0 / floating=0 / coplanar=0`
（仅剩设计内节点插接对：spire 6、arcology_b 8、gate 5、refinery 9）。
无头 Blender 脚本确定性可重跑（每件两次构建 sha256 一致；见各 `reports/m*/REPORT.md`）。

## 2. 场景集成（`src/` 改动）

- `src/main.js`：`boot()` 在暗色抬升之后加载 `createMegacity(scene, qKey==='std' ? {quality:'std'} : {})`（try/catch，缺件不致命），`applyQuality()` 创建 `neonWeather`/`neonLife`，`update()` 在 `env.update()` 后调用三者 `update(dt, elapsed, camera, st)`；`resize`/`selectTier`/降采样同步像素比与天气密度；dev-api 暴露 `megacity()/neon()`。
- `src/world/assets.js`：`NO_RECENTRE` 加入 9 个 `mega_*`（按布局原点/节点原点摆放，防 `mega_skyline` 偏心平移）；`SHEET_MATERIALS` 按 `audit_double_sided.mjs --emit` 重出为 61 个材质（新增 `mega_dark/glass/hull/steel/trim/windows` + `neon_amber/cyan/magenta/red` 10 个；闭合壳被 GLB 按材质拆 primitive 后按工具口径记 sheet）。
- `src/world/megacity.js`（协调者按 m16 审计修正 m15 交付件 3 处）：
  1. **磁浮朝向**：`ry = -th - π/2`（局部 +X 对齐切线；原 `th + π/2` 在 45°/135° 变成径向的风车摆放），站台同改；
  2. **灯柱**：k=4/10（135°/315°）从 r=300 推到 r=480，避开 `neon_arch` 01/03；
  3. **天际线冲突**：按 SAT 实测丢弃 8 座落入巨构占地的塔（`sky_tower_00/01/02/04/05/08/16/17`，−5,384 tris），并将 `sky_landmark_dome` 重定位到 288°、`sky_landmark_monolith` 到 304°（259°–318° 空窗），保留各自径向朝向。
- 其余 5 个模块 (`sky.js/environment.js/post.js/neon_weather.js`) 为成员交付件原样落地（`createSky` 接口/uniforms 未变；`Environment` 公开面 15 state 键逐位一致，新增 `fillMagenta/fillCyan` 两盏无影方向光；`createPost` 返回键与全部旧 uniform 名保留）。

**运行时场景实测（Node + 真实 60 件 GLB，three r169）**：98 实例（7 地标放置 / 28 广告件 / 38 磁浮跨 / 19 桥墩 / 2 站台 / 4 飞艇），静态批次 19 draws、磁浮 15、飞艇 20 → **54 draws / 307,836 tris / 434,390 verts / 21 材质签名**；加 `neon_life`（3 draws / 840 tris）与 `neon_weather`（hi：3 draws / 3,846 tris）≈ **60 draws / 312.5k tris**（预算 ≤80 draws / ≤320k）。std 档（`quality:'std'`）进一步降到 ~44 draws / ~278k tris。

## 3. 布局与视线（m16 审计）

- 6 个视点（START 朝西、hub 12 扇区、SITE N/E/S/W 朝外，眼高 3 m）正前 120° 内：每个视点 ≥9 座达标巨构（仰角 ≥10° 或水平视角 ≥12°），6/6 PASS；START 主景 = 双子巨塔（31.9° 仰角）+ 西侧天际线塔；SITE_S 主景 = 星门（33.2° / 30.2° 宽）。
- 所有摆放 r ≥ 300 m（内缘最小 285 m 来自 r=300 的灯柱光环外挑），无碰撞体、无阴影投射，全部 `rsbNoMerge` 免暗色抬升。
- 航标/探照灯锚点按最终布局（含重定位后的巨蛋 168 m、独石 430 m）对齐。

## 4. 全库闸门（最终树实测）

| 闸门 | 结果 |
|---|---|
| `docs/GDD-refs/m14/art_budget_check.py --repo . --all` | **60/60 PASS**（51 件旧 + 9 件新） |
| `tools/audit_double_sided.mjs --check` | **rc=0**（61 材质，546,348 / 1,188,052 tris 记 DoubleSide；新 `mega_*` 实为单面 GLB） |
| `three_load_check.mjs public/assets/*.glb` | **60/60 ok** |
| `verify_round7.py --src public/assets` | **18/18 PASS**（9 GLB 预算/调色板/节点/加载/闭合 + 仓库级 9 项） |
| `docs/GDD/canon/verify_asset_code_contracts.py` | **PASS=23 WARN=2 INFO=4 FAIL=0**（同第六轮；5 件 drop-in 资产未动） |
| `check-js` / `check-imports` / `--arch-check` | **PASS**（0 syntax/missing/bare/cycles；ARCHITECTURE.md 已 `--arch-write`） |
| `build_fonts.py --check` | **rc=0**（963 码点，未新增字符） |
| `verify_w1_kit.py --only storm --strict-hashes` | **18/18** |
| `docs/GDD/check-consistency.py` | **overall=PASS**（rc=0） |
| `tools/sol/orders.mjs` + 6 个 `fun-*.mjs` | 全 PASS（contracts 78/78、risk 399、progress 183、nightshift、menu i18n 267/0、feel 223） |
| `docs/GDD/push_manifest_scan.py` | 0 secret hits |

## 5. 已知边界 / 调参旋钮

- **无浏览器/WebGL 实机跑图**（本机无 Chromium）：着色器已用 glslangValidator ESSL 1.00 逐段编译（sky/neon_weather/neon_life/post 自检）并用 Node three + 真实 GLB 验证几何/材质/矩阵；实际观感以浏览器为准。
- 可调旋钮：`environment.js` 文件头 `NIGHT_FOG/FOG_*` 常量与 `FILL_MAGENTA/FILL_CYAN`；`sky.js` 巨行星盘色与 8 光穹权重（夜空偏亮时 ×0.8）；`post.js` 的 `uCyberAna`（光条强度 0=自动；真机偏糊可设 0.45）与 main.js `post.bloom.strength` 夜间乘子（m12 建议 `(1−nightF·0.42)`）；`neon_weather` `opts.mist:false` 可关贴地雾片；`neon_life` `opts.density`。
- 天际线环按 m16 SAT 审计丢弃 8 座冲突塔并重定位巨蛋/独石（GLB 本体未改；若后续重出 `mega_skyline.glb` 可把空窗直接烘进资产）。
- 既有非阻塞项（非本轮引入）：`verify_wrapup_claims.py` 2 处已知 fail、`verify_w1_kit --only first-night` 缺 `src/slice/firstNightData.js`、`tools/offline-world.mjs --selfcheck` 的默认 census 文件与当前 HEAD 的 `rim:border`/comms 碰撞盘集合不一致（与 props/terrain 无关，本轮未改这两文件）、CI 仍为模板。
