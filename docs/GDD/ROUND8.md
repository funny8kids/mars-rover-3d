# 第八轮 · 「天穹围城」—— 继续推高场景恢弘度（满编蜂群 · 无头 Blender）

> 用户要求：“继续优化，尤其是场景恢弘度。”
> 蜂群 `smy2ic203`（16 成员 · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人 · 300 分钟）：
> **14/16 验收**；m15（验收门/记分卡/性能预算）步数耗尽结束但产物完整，经协调者复跑后采用；
> m16（Blender 合景预览）交付 R8 六视点与 R7 基线合成图。
> 成员产物在 `.ultramath/smy2ic203/`（gitignored）；档案已复制到 `docs/g0a-refs/round8/`
> （`scripts/m1..m16`、`reports/m*/REPORT.md`、`modules/`、`out/`、`previews/`）。

## 1. 结果一览

| 类别 | 新增/升级 |
|---|---|
| **8 件新巨构 GLB**（`public/assets/mega_*.glb`） | `mega_rimwall` 环城巨壁·台地城（228 m 退台城郭模块 ×6）、`mega_skyring` 环坑光环高架（136 m 跨 ×12 + 96 m 巨墩 ×6）、`mega_pyramid` 840 m 阶梯金字塔、`mega_stadium` Ø320 m 巨蛋体育场、`mega_megablocks` 6 型赛博巨楼（300–640 m，×10）、`mega_holotower` 430 m 全息广播塔、`mega_flagship` 420 m 母舰「利维坦」+护卫艇、`mega_arch` 520 m 跨天穹巨拱 |
| **天穹/环境/后期 v2** | `sky.js`：巨行星 9°→12.95°（大风暴椭圆+双环缝）、**横跨夜空的轨道环弧**（倾斜 26°、青白/琥珀双轨+120 灯珠+4 站区）、第二小卫星、3 条极光、更亮银河/尘带、10 方位光穹（8×1.3 + 105°/285°）；`environment.js`：夜雾 0.00130→**0.00095**（500 m 20%/820 m 45%/1100 m 66%）、暮 0.00175、昼 0.00280，夜雾偏深蓝、NIGHT_SKY +11%、补光 0.95/0.72；`post.js`：anamorphic 0.60→0.80 / 阈值 0.8→0.55、**十字星芒**（>2.2 线性极亮核，+2 次全屏采样）、分离调色/色散加强（0.0026） |
| **动态 v2** | `neon_life.js`：8 环道 26 弧 / 480 车（低空环缘 r=250 y=62 英雄环 + 双环）、54 航标（按新巨构实测锚点+随行母舰）、18 道探照光柱、**通天塔 1700 m 天柱**（4 draws / ≤60k tris，按障碍自动断开弧段）；`sky_holo.js`（新）：4 个程序化巨型全息投影——Ø560 m 通天光环、r=130 m 线框能量球、150×380 m 垂幅、Ø200 m 星门法阵（4 draws / 1506 tris，净空审计 0 穿入） |
| **组装 v2** | `megacity.js`：17 资产 **140 实例**（R7 98 + R8 42），自动避让布局（新巨构压到的 13 座天际线塔自动让位：R7 8 + 新 10/11/19/20/21），flagship 编队巡航；`round8_plan.json` 导出实例/占位圆/避让日志 |
| **档案** | `docs/g0a-refs/round8/`：脚本 160 files / 11 MiB、合景预览 6+2 张、评分门/记分卡/性能预算、模块快照 |

### 8 件新 GLB（全部 `prop_kit` 预算 PASS、three r169 GLTFLoader ok、visual_audit 全零）

| 资产 | tris | verts | KB | 材质 | 贴图 | 节点 |
|---|---:|---:|---:|---:|---|---|
| mega_rimwall | 13,784 | 25,728 | 1,018 | 10 | 1024² | rimwall_a 6 740 / rimwall_b 7 044 |
| mega_skyring | 4,092 | 7,244 | 272 | 9 | 512² | skyring_span 2 292 / skyring_pier 1 800 |
| mega_pyramid | 21,130 | 29,900 | 1,074 | 10 | 1024² | pyramid_assembly（8 级退台至 840 m） |
| mega_stadium | 23,336 | 25,618 | 968 | 9 | 1024² | stadium_assembly（48 肋穹顶+4 塔 401 m） |
| mega_megablocks | 20,168 | 26,398 | 1,147 | 10 | 1024² | megablock_a..f（300/360/420/480/560/640 m） |
| mega_holotower | 17,914 | 27,082 | 1,319 | 12 | 640²+1024² | holotower_assembly（3 发射环+大碟，430 m） |
| mega_flagship | 20,416 | 20,048 | 1,160 | 11 | 1024²+512² | mothership_a 17 924 / escort_a 2 492 |
| mega_arch | 13,628 | 24,320 | 857 | 11 | 512² | arch_assembly（双 460 m 塔+520 m 拱） |
| **合计** | **134,468** | — | **7,815 KB** | 13 个共享命名 | — | — |

全封闭实体、单面导出、带 `KHR_materials_emissive_strength`；几何审计（`visual_audit.py`）全部
`inverted=0 / degenerate=0 / nonmanifold=0 / boundary=0 / floating=0 / coplanar=0 / inter=0`；
无头 Blender 脚本确定性可重跑（各件两次构建 sha256 一致，见 `reports/m*/REPORT.md`）。

## 2. 弘度记分卡（R7 基线 vs R8，m15 `GRANDEUR-SCORECARD.md`）

模型：眼高 3 m；正前 ±60° 内计入巨构剪影；**轮廓角面积** = Σ 水平视角宽 × 顶部仰角（deg²）。

| 指标 | R7 | R8 | 目标 | 判定 |
|---|---:|---:|---|---|
| 10 行平均轮廓角面积（6 视点 + hub 4 向） | 3,182.4 deg² | **18,867.3 deg²** | ≥1.8×R7 | **PASS（×5.93）** |
| 6 规范视点平均 | 3,439.8 deg² | **21,427.9 deg²** | — | **×6.23** |
| 最大仰角 | 76.9°（SITE_N） | 76.9°（SITE_N） | ≥45° | PASS |
| 深度层次带数（250–350/400–470/500–720/780–950/1100+） | 3 | **4**（hub 等） | ≥4 | PASS |
| 计入剪影数 | 37 | **64 / 66** | — | — |

逐视点：START ×7.9→（最终 plan）更高、SITE_W ×12+、SITE_N ×8+、SITE_S ×6+、hub ×3.9+，六视点最大仰角均 ≥46°（SITE_E 46.4°、其余 52.9–76.9°）。

## 3. 场景集成（`src/` 改动）

- `src/main.js`：import/`applyQuality()`/`update()`/`resize`/`selectTier`/自动降采样接入 `createSkyHolo` 与 `createNeonLife(…instances: megacity.instances)`；夜间 bloom 采纳 m11 建议：`strength × (1 − nightF·0.40)`、`threshold = lerp(6.0, 0.45, nightF)`；dev-api `neon()` 增 `holo`。
- `src/world/assets.js`：`NO_RECENTRE` 追加 8 个 R8 `mega_*`；`SHEET_MATERIALS` 无需改动（R8 沿用同一调色板名，`--check` 61 材质 rc=0，DoubleSide 51.2% 记名但新 GLB 本身单面）。
- `src/world/megacity.js`（协调者按 m15/实测审计修正 m12 交付件 3 处）：
  1. **light_pylon**：改为显式 `angles`/`radii` 12 槽——105°、165° 由 492 m 收到 300 m（让开金字塔/全息塔），225° 外圈挪到 250°（让开体育场），其余槽位保持 R7；
  2. **arch**：`scale 1→0.98` 并把 255° 加入候选 → 自动落到 az 255° r600（实测与尖塔 +5.4 m、巨蛋 +5.8 m、体育场 +7.5 m，全部让开）；
  3. **flagship 编队**：护卫 1 滞后角 14°→46°（弧距 82→269 m，不再插进母舰 420 m 艇身内）；静态母舰挪到 (−160, 470, 60)、静态护卫 (90, 462, 170)（让开全息塔与 `megablock_d`）。
- `src/fx/sky_holo.js` 注释里 4 个未入字体子集的汉字改为 ASCII（`build_fonts.py --check` 保持 963 码点 rc=0）。
- `sky.js / environment.js / post.js / neon_life.js` 为成员交付件原样落地（接口/uniform/state 键保持兼容）。

**运行时实测（Node + 真实 17 件 mega GLB，three r169）**：140 实例（7 地标放置 / 28 广告件 / 38 磁浮跨 / 19 桥墩 / 2 站台 / 4 飞艇 + 新 6 巨壁 / 18 光环高架 / 10 巨楼 / 4 旗舰 / 其余巨像 4），
`stats.draws = 83`（static 27 / maglev 15 / airships 20 / flagship 21）、`tris = 534,136`、`verts = 768,455`；
再加 `neon_life` 4 draws、`sky_holo` 4 draws、`neon_weather` 3 draws、天空 1 draw → 约 **95 draws / 56 万 tris**（`std` 预设：119 实例 / ~84 draws / ~43.7 万 tris）。
注：hi 档略超本轮自设的 85 draws / 500k tris 软帽（533k→534k tris、83 draws 主体 + 11 特效 draws），仍在 `docs/GDD-refs/m14/budgets_3a.json` 的 hi 预算内（1900 draws / 2.0M tris）；低端/触屏由 `autoDetect` 走 `std`。

## 4. 全库闸门（最终树实测）

| 闸门 | 结果 |
|---|---|
| `art_budget_check.py --repo . --all` | **68/68 PASS**（51 旧 + 9 R7 + 8 R8） |
| `tools/audit_double_sided.mjs --check` | **rc=0**（61 材质；677,630 / 1,322,520 tris 记名 DoubleSide） |
| `three_load_check.mjs public/assets/*.glb` | **68/68 ok** |
| `verify_round8.py --src public/assets`（m15） | **19/19 PASS**（8 GLB 全套 + 11 仓库/JS 门） |
| `verify_asset_code_contracts.py` | **PASS=23 WARN=2 INFO=4 FAIL=0**（5 件 drop-in 资产未动） |
| `check-js` / `check-imports` / `--arch-check` | **PASS**（ARCHITECTURE.md 已 `--arch-write`） |
| `build_fonts.py --check` | **rc=0**（963 码点） |
| `verify_w1_kit.py --only storm --strict-hashes` | **18/18** |
| `docs/GDD/check-consistency.py` | **overall=PASS** |
| `tools/sol/orders.mjs` + 6 个 `fun-*.mjs` | 全 PASS（78/78、23 组、399、183、i18n 267/0、223） |
| `docs/GDD/push_manifest_scan.py` | 0 secret hits |

## 5. 合景预览（m16，Blender Cycles CPU，无后处理）

`docs/g0a-refs/round8/previews/r8_composite_{start,site_n,site_e,site_s,site_w,hub}_r8.png` 六视点 + `r8_composite_{start,site_s}_r7.png` 对比（眼高 3 m、垂直 FOV 60°、640×360、16 spp，无 bloom/雾/天空着色器，与 R7 基线同机位同灯光）。画面显示：玩家被退台巨壁、光环高架、赛博巨楼、巨蛋、星门、巨拱、母舰与全息投影环抱；游戏内叠加夜雾/天空/雨/后期后层次更足。

## 6. 已知边界 / 调参旋钮

- **无浏览器/WebGL 实机跑图**（本机无 Chromium）：着色器均经 glslangValidator ESSL1.00 逐段编译（sky/neon_life/neon_weather/sky_holo/post 自检），几何/材质/矩阵以 Node three + 真实 GLB 实测；真实观感以浏览器为准。
- 可调旋钮：`environment.js` `FOG_NIGHT/FOG_DUSK/FOG_DAY`、`FILL_*`；`sky.js` 行星/轨道环/光穹权重；`post.js` `uCyberAna`/`uCyberCA`、`uStarAmt`；main.js 夜间 bloom 乘子；`neon_life` `density`/`beams`；`sky_holo` `intensity`/`enable`；megacity `quality:'std'` 预设；flagship 编队、arch 缩放、light_pylon 槽位均在 `DEFAULT_PLAN`。
- m15 冲突清单中最后 3 行（light_pylon_03/05/07）是其脚本仍按旧 492 m 硬编码位置推算的假阳性——最终 plan 中三根灯柱已挪位（实测 0 重叠）；其余 5 条（arch↔stadium、holotower↔mothership、mothership↔escort ×2、megablock_d↔mothership）已由 §3 修正。
- 既有非阻塞项（非本轮引入）：`verify_wrapup_claims.py` 2 处已知 fail、`verify_w1_kit --only first-night` 缺 `src/slice/firstNightData.js`、`tools/offline-world.mjs --selfcheck` 的默认 census 与当前 HEAD 的 rim/comms 碰撞盘集合不一致、CI 仍为模板 `docs/ci/github-workflows-ci.yml`。
