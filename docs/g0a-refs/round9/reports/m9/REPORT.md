# m9 — `neon_life.js` v3（RED STARBASE 第九轮「雨夜霓虹 · 天穹演出」）

**结论：交付完成。** `out/neon_life.js` 是 `src/fx/neon_life.js`（R8 v2，sha256 `5fae15b2…7836`）的整文件替换件：
R8 的导出 / 方法 / 字段 / uniform 名 / 赛道·航标·探照光柱布局**逐位保留**（未改动的 R8 selftest 直接通过；
与 `docs/g0a-refs/round8/modules/neon_life.js` 120 帧对拍：几何 buffer 逐字节相等、uniform 零差、counts/lanes/anchors JSON 全等），
新增 `setShow(level, phase)`、`tune = {beam, pillar, traffic, beacon}` 与 5 个 show uniform（uShow ×4、uShowPhase ×1）。
`level = 0` 与 R8 基线逐位一致；`update()` 零分配。10 项审计全部 PASS。

---

## 1. 产物

| 文件 | 说明 | 字节 | sha256 |
|---|---|---|---|
| `out/neon_life.js` | **成品**：替换 `src/fx/neon_life.js`（R8 v2 基线 63,374 B，未改动，sha `5fae15b2…7836`） | 68,000 | `6029df87e19a75d04ad744d025344613bc19ec7badd9e2da0216447b553cb75b` |
| `out/selftest.mjs` | Node + three r169 自测（A–N 共 14 节，**1994 checks**，`--expose-gc` 时 1995）；exit 0 | 48,695 | `95413d9563cc13b5ae465ffd5667a176821b24d3611f2490c4682efb1560f262` |
| `scripts/build_neon_life_v3.py` | 由 R8 基线做 **13 处精确单次替换**生成 `out/neon_life.js`（先校验基线 sha；任一锚点匹配数 ≠ 1 即失败；重跑两次 sha 一致） | 18,178 | `dad81b42c91805762ad4eef02dbba4d0c635be2ff9d3814839f33b8e8c657fb2` |
| `scripts/validate_glsl.py` | 抽取 8 段 GLSL，three r169 前缀 + `#version 100` 交 `/opt/math/bin/glslangValidator`（ESSL 1.00）校验 → `audits/glsl_validate.json/.txt` | 4,409 | `65e53226…239f` |
| `scripts/show_math.py` | **从成品 shader 源码反解** show 增益表达式并在 L=0…1 求值 → `audits/show_gains.json`（18 checks） | 7,248 | `fbfaf91c…7122` |
| `scripts/show_wave_probe.mjs` | 用 54 个真实航标座位评估航标同步波（从 BEACON_VS 解析常数）→ `audits/show_wave.json` | 4,371 | `aab67e1c…0095` |
| `scripts/run_audit.py` | 一键审计（10 步，见 §4）→ `audits/run_audit.json` | 5,876 | `bd309e89…2626` |
| `audits/run_audit.json` `selftest.txt` `selftest_expose_gc.txt` `glsl_validate.json/.txt` `show_gains.json` `show_wave.json` `r8_selftest_on_v3.txt` | 全部审计数据（下文数字均出此） | — | — |

改幅：基线 1310 行 → 成品 1383 行（`+86 / −13` 行，13 处替换，全部是新增语义，未删任何 R8 行为）。
预览：本模块是纯叠加 shader 层（4 draws，无独立场景），m9 WP 不要求预览图；真机观感由 m13/m16 集成后实拍验证（Chrome 本轮仅 m13/m14/m16 可启动）。

---

## 2. 改动（`out/neon_life.js` 相对 R8 基线，13 处）

| # | 位置 | 改动 |
|---|---|---|
| 1 | 文件头注释 | 追加 R9 v3 说明（保留原 R8 注释） |
| 2 | `TRAFFIC_FS` | `+uniform float uShow;` `float gain = 1.0 + 0.35 * uShow;` 乘在 R8 `1.35` 项上 |
| 3 | `BEACON_VS` | `+uniform float uShow; +uniform float uShowPhase;` `base = R8 闪烁式`；`az = atan(z, x + 1e-5)`；`wave = 0.5 + 0.5*sin(2az − 2.4·t + 6.2831853·phase)`；`vBlink = base·(1+0.45·uShow) + uShow·(0.18 + 0.95·pow(wave,4))` |
| 4 | `BEAM_VS` | `+uniform float uShow;` `float swing = 0.44 * (1.0 + 0.8 * uShow);`（替代两处 `0.44`） |
| 5 | `BEAM_FS` | `+uniform float uShow;` `float gain = 1.0 + 0.9 * uShow;` 乘在 R8 `0.62` 项上 |
| 6 | `PILLAR_FS` | `+uniform float uShow;` `pulse = 0.5 + 0.5*sin(uTime·18.8495559)`（**3 Hz**）；`gain = (1+1.2·uShow)·(1 + 0.6·uShow·(pulse−0.5))` 乘在 R8 `1.20` 项上 |
| 7–10 | 4 个 `ShaderMaterial.uniforms` | traffic `+uShow`；beacon `+uShow, +uShowPhase`；beam `+uShow`；pillar `+uShow`（**旧 uniform 名全保留**） |
| 11 | 构造尾部（`clockT` 后） | `let showLevel = 0, showPhase = 0;` `const tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 };` `tuneOf(v)`、`setShow(level, phase)`、`getShow()` |
| 12 | `update()` | 读 `tune.*`（每帧、无分配）乘到 4 个 `uLevel`；写 `uShow`（×4）与 `uShowPhase`（beacon） |
| 13 | 返回对象 | `+setShow, +tune, +show: getShow`（其余 R8 键不变；字面量 `return { … }` 形式保留，便于静态契约提取） |

**未改**：所有 R8 既有代码（赛道候选/障碍/航标与炮位布局、车辆/光束/天柱几何与缓冲、动态母舰/静态母舰、holo 广告牌呼吸、`setQuality/setPixelRatio/resize/dispose`、`SHADERS` 导出、`counts` 键与数值、`group.userData.round = 8`）。`v3` 的 `counts` 与 R8 **逐字节相同**（未加键）。

### 2.1 show 增益表（`audits/show_gains.json`，由成品 shader 表达式反解求值）

| level L | 光轨亮度 | 探照光柱亮度 | 摆幅倍率（偏移 0.44→） | 天柱均值增益 | 天柱脉冲区间 | 航标 base 倍率 | 航标同步波加项 |
|---|---|---|---|---|---|---|---|
| 0.00 | **1.000** | **1.000** | **1.000**（0.440） | **1.000** | 1.000–1.000 | **1.000** | 0.000 |
| 0.25 | 1.0875 | 1.225 | 1.20（0.528） | 1.30 | 1.2025–1.3975 | 1.1125 | 0.045–0.2825 |
| 0.50 | 1.175 | 1.45 | 1.40（0.616） | 1.60 | 1.36–1.84 | 1.225 | 0.090–0.565 |
| 0.75 | 1.2625 | 1.675 | 1.60（0.704） | 1.90 | 1.4725–2.3275 | 1.3375 | 0.135–0.8475 |
| 1.00 | **1.35** | **1.90** | **1.80**（0.792） | **2.20** | 1.54–2.86 | **1.45** | 0.18–1.13 |

- 探照光柱：亮度 ×(1+0.9L)、摆幅 ×(1+0.8L) — WP 命中。
- 天柱：亮度 ×(1+1.2L)，叠加 3 Hz 脉冲（2–4 Hz 带内；L=1 时 ±30 % → 1.54–2.86），线性 `sin` 相位随 `uTime`。
- 光轨：×(1+0.35L)。航标：base ×(1+0.45L) **+** 同步行波 L·(0.18+0.95·wave⁴)。
- L=0 时每个表达式都是 `×1.0` / `+0.0`（selftest M 用 `new Function` 对成品表达式求值断言：`gain(0) === 1`、`swing(0) === 0.44`、`vBlink(uShow=0) === base` 精确成立）。

### 2.2 航标同步波（`audits/show_wave.json`，54 个 R8 默认航标座位）

`wave = 0.5 + 0.5·sin(2·az − 2.4·t + 2π·phase)`，`sync = wave⁴`：
- 周期 **2.618 s**（`2π/2.4`，两瓣绕环扫一圈）；`phase +0.25` ≡ 时间前移 P/4（误差 9e-10 rad，因 `6.2831853` 为 7 位 2π）。
- L=1 时单航标 `vBlink = 1.45·base + 0.18…1.13`：相对自身 base 的增益 **1.63×（谷）…2.58×（峰，base=1）**。
- 16 组 (t, phase) 采样：sync 峰值 ≥ **0.978**（始终有航标被点亮）；均值 0.183–0.365；**15–37 %** 的航标 sync>0.5、**26–56 %** sync>0.2（波带随 uTime/phase 绕城移动）。
- `atan(position.z, position.x + 1e-5)`：世界坐标方位角（动态母舰航标随轨道位置自动进入波场）；`+1e-5` 避免 (0,0) 处 atan 未定义（未初始化的轨道点为 (0,−1000,0)）。

---

## 3. 接口与语义

### 3.1 R8 保留面（全部保留，selftest A–G + R8 原版 selftest 验证）
`createNeonLife(scene, opts)`、`default`、`SHADERS`；返回 `{group, update, setQuality, setPixelRatio, resize, dispose, counts, materials[4], holo, anchors, lanes, layout, obstacles, planSource}`；
`opts`：`seed, density, beams, obstacles, instances, plan, megacity, anchors, billboards, pixelRatio, height, lanes, trackOrbit`（键集与 R8 完全一致）；
材质名 `NeonTraffic / NeonBeacons / NeonSearchlights / NeonSkyPillar`、绘制顺序 `group.children = [neon-traffic, neon-beacons, neon-searchlights, neon-sky-pillar]`、`counts` 键集与数值均未变。

### 3.2 R9 新增
- **`setShow(level, phase)`**
  - `level`：`Number()` 后 `clamp01`；非有限（`NaN/Infinity/undefined`）→ **0**。
  - `level === 0`：清 `showPhase = 0` 并返回；下一次 `update()` 写 `uShow = 0, uShowPhase = 0` → **与 R8 基线逐位一致**（见 §4 J / I）。
  - `phase`：`p − floor(p)` 折到 [0,1)；省略 / 非有限时**保持上一次** phase（`setShow(0.5)` 不丢波相位）。
  - 字符串数字（`'0.5'`）可被 `Number()` 接受。
- **`tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 }`**（原地修改字段，例如 `neonLife.tune.beam = 0.8`；每帧 `update()` 读取）
  - `× uLevel` 乘到对应层（同时缩放该层基线与 show 增益）；默认 1 为逐位无损。
  - 非法值（非 number、`NaN`、负数、字段被 delete）→ **1**；`0` 有效（该层 uLevel=0）。
  - `setShow`/`update` 不重建 `tune` 对象（身份稳定）；不要整体替换 `life.tune` 引用（字段修改才生效）。
- **`show()`** → `{ level, phase }` 快照（只在调用时分配；`update()` 内不分配）。
- **新 uniform**：`uShow`（4 个材质各 1）、`uShowPhase`（仅 NeonBeacons）。
- `materials[0..3]` 顺序不变；`counts` 不变（无新键）。

---

## 4. 审计结果（`PYTHONHASHSEED=0 python3 scripts/run_audit.py` → 10/10 PASS，exit 0）

| 步骤 | 结果 |
|---|---|
| baseline `src/fx/neon_life.js` sha256 | PASS `5fae15b2…7836`（R8 基线未改动） |
| build ×2 确定性 | PASS `6029df87e19a75d0… == …`（两次字节一致） |
| `node --check out/neon_life.js` / `out/selftest.mjs` | PASS |
| `node out/selftest.mjs` | PASS `{"ok":true,"fails":0,"checks":1994}` |
| `node --expose-gc out/selftest.mjs` | PASS `checks:1995`（堆探针：20 000 帧保留增长 **+21,552 B**，限 400 KiB） |
| `validate_glsl.py`（glslangValidator ESSL 1.00） | PASS **8/8**（TRAFFIC_VS 1351 / TRAFFIC_FS 558 / BEACON_VS 1193 / BEACON_FS 336 / BEAM_VS 1131 / BEAM_FS 498 / PILLAR_VS 616 / PILLAR_FS 974 字节；无 GLSL3 构造；R9 uniform 均在对应 shader 声明） |
| `show_math.py` | PASS 18/18 checks（§2.1 表） |
| `show_wave_probe.mjs` | PASS（54 航标 × 16 采样，§2.2） |
| **未改动的 R8 selftest（m13 v2）跑在 v3 上** | PASS `{"selftest":"neon_life_v2","ok":true,"fails":0}` → drop-in 兼容 |

### 4.1 `out/selftest.mjs` 分节（A–N）
- **A** 默认 R8 快照布局：接口/uniform/counts，120 帧（含空 camera 帧），dispose + 广告牌恢复。`lanes 8, arcs 26, cars 480, beacons 54, beams 18, draws 4, tris 2960`（同 R8）。未调用 `setShow` 时 show uniform 恒 0。
- **B** density：0.55→264 / 0.8→384 / 1.0→480 / 0.2→120，车道数不随 density 变。
- **C** 合成 R8 计划（m12 风格 instances）：障碍 >60，锚点/炮位/动态轨道数值断言。
- **D** R7 兼容自定义 anchors（20 beacons / 16–20 beams）。
- **E** `round8_plan.json`（存在则跑：本次用 `docs/g0a-refs/round8/out/round8_plan.json`）。
- **F** 确定性（digest `625466820`，与 R8 相同）+ scene 自探测 + `opts.megacity`。
- **G** shader wiring：attribute/uniform/varying 逐名核对；R9 新 uniform 存在且初始为 0。
- **H** **setShow 120 帧**：L 0→1→0 斜坡 + 保持 + 随机 phase（含 >1、负值、省略 phase）；每帧 `uShow===level`、beacon `uShowPhase===phase`、全 uniform finite；level 0 清 phase；api/tune/counts/materials/children/anchors/lanes 身份与键集稳定。
- **I** **与 R8 模块基线等价**：同 opts 实例两枚（R8 `docs/g0a-refs/round8/modules/neon_life.js` vs v3），120 帧混合昼夜/风暴/空 camera 状态，v3 每帧显式 `setShow(0, …)`；结果：counts/lanes/anchors JSON 相等、几何 buffer 逐字节相等（前后各一次）、**uniform 差异 0**、广告牌 emissive 差异 0。
- **J** **基线恢复**：120 帧 show（L∈[0.35,1]，phase 变化）+ 每帧 `setShow(0, 0.9)`（带杂散 phase）再步进，共 240 次 update，对照 v3 控制实例：show 期间 R8 旧 uniform 差异 **0**；level 0 后全部 uniform（含 uShow/uShowPhase）差异 **0**。
- **K** **tune**：四层独立缩放（uLevel 精确 ×0.25/0.5/1.5/0.75）、show×tune 叠加、非法值→1、`0`→0（可见性规则不变）、delete 字段→1、多余键忽略、还原→基线。
- **L** **缺省安全**：`createNeonLife(scene)` 无 opts；null camera / undefined state / `dt=NaN`；`setShow()` / `setShow(NaN,NaN)` / `setShow(Infinity)` / `setShow(-3)` → level 0；`setShow(1.5,-0.25)` → level 1 / phase 0.75；垃圾 tune 值；`setPixelRatio(NaN)` / `resize(undefined)`；`dispose()` 两次 — 全程不抛异常且 uniform finite。
- **M** **shader 公式审计**（从成品源码正则取表达式再 `new Function` 求值）：traffic gain(0)=1 / (1)=1.35；beam gain(0)=1 / (1)=1.9；swing(0)=0.44 / (1)=0.792；pillar gain(0)=1（任意 pulse）/ 均值(1)=2.2 / 峰 2.86 / 谷 1.54，频率 3.000 Hz∈[2,4]；beacon `vBlink(0)===base`、`vBlink(1, base .4, wave 1)=1.71`、波谷 0.18。
- **N** show 确定性（两实例 120 帧全等）+ 20 000 帧 show 驱动零分配结构/堆探针。

---

## 5. 预算 / 性能（相对 R8 的增量）

| 项 | R8 | R9 v3 | 增量 |
|---|---|---|---|
| draws | 4 | **4** | 0（无新 pass / 新 mesh） |
| tris（density 1.0 / hi 0.8 / std 0.55） | 2960 / 2960 / 1928 | **同左** | 0 |
| 几何/索引/纹理 | — | 完全未变（buffer 逐字节相等） | 0 |
| uniform | 9 个 float + 1×vec3 | +5 个 float（uShow ×4、uShowPhase ×1） | 5 floats |
| 顶点 ALU | — | BEACON_VS（54 点）：+atan/sin/pow；BEAM_VS（756 顶点）：+2 乘 | 可忽略 |
| 片元 ALU | — | TRAFFIC/ BEAM/ PILLAR：各 +1 次乘加；PILLAR +1 次 sin | 可忽略 |
| CPU `update()` | 标量 + uniform 写 + 动态点更新 | +4 次 tune 读取 + 5 次 uniform 写 | ~0（零分配；20k 帧保留堆 +21.5 KiB） |
| 显存 | — | 0 新缓冲 | 0 |
| std / hi 档 | density 0.55 / 0.8 → 264 / 384 车 | 同左；show 增益与档位无关（uniform 驱动） | — |

---

## 6. 集成注意点

1. **替换**：`cp out/neon_life.js src/fx/neon_life.js`（整文件替换）。不接 night_show 时 `main.js` 无需任何改动，画面即 R8 基线（uniform/行为逐位一致）。
2. **接演出**：协调者把 `neonLife` 句柄传给 m5 `createNightShow({ …, neonLife, … })`；m5 的 `opts.neonLife?.setShow?.(level, phase)` 直接生效。
   - ⚠️ 模块**保持最后一次请求的 level**：演出结束或 `nightF ≤ 0.3` 时，调用方必须调 `setShow(0)`（或 `setShow(0, 0)`）——只有 level 0 会清 phase 并回基线。建议 m5 在非演出帧无条件 `setShow(0, 0)`。
   - `neon_life` 按 WP 公式**字面应用** level（不自行按 nightF 门控）；夜间门控由 night_show 负责。
3. **运行时调参**：`__RSB` 目前没有直接暴露 `neonLife` 句柄（dev-api 只给 `__RSB.neon().life` = counts）。两条路：
   - 不改代码：`__RSB.scene().getObjectByName('neon-life')` → `children[0..3]` 依次为 traffic / beacons / searchlights / pillar，可改 `child.material.uniforms.uShow.value`（beacons 另有 `uShowPhase`）做 CDP 注入测试；
   - 或在 `src/core/dev-api.js` 加一行 `neonLife: () => ctx.neonLife,`（非破坏性，协调者决定）后即可 `__RSB.neonLife.setShow(1, 0)`、`__RSB.neonLife.tune.beam = 0.8`、`__RSB.neonLife.show()`。
4. **tune 用法**：原地改字段 `neonLife.tune.beam = 0.8`（下一帧生效）；`0` = 关该层；非法值回 1；不要整体替换 `life.tune` 引用（update 读闭包内对象）。
5. **计数/审计**：`counts` 键与数值未变（`__RSB.neon().life` 输出同 R8）；`group.userData.round` 保留 8（R8 字段不破坏）；`rsbNoMerge = true` 未变。
6. **静态契约**：出口 `return { … }` 为无嵌套花括号字面量；`tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 }`；`function setShow(level, phase)`；导出与 opts 键集是 R8 的严格超集（已用朴素正则提取器自测：exports/opts/return keys/uniform 名/per-shader uniform 全部 ⊇ R8）。

---

## 7. 遗留 / 未做

- **无真机 WebGL 截图**：本轮 Chrome 仅 m13/m14/m16 可启动，m9 未启动浏览器；验证为 Node+three 结构/uniform/确定性 + glslangValidator ESSL 1.00 编译 + 从源码反解的数值表。视觉确认待协调者集成后由 m13/m16 实拍（建议看：夜场 `setShow(1)` 时探照灯摆幅/亮度、天柱 3 Hz 脉冲、航标环扫波）。
- **零分配**：`update()/setShow()` 代码审计（只有标量运算、uniform 数值写入、typed-array `setXYZ/setY`）+ 结构身份断言；`--expose-gc` 堆探针只能证明**保留堆不增长**（20k 帧 +21.5 KiB），不能逐次捕获被 V8 scavenge 掉的瞬时分配（`node` 无分配计数器）。常规 `node out/selftest.mjs` 不依赖 `--expose-gc`。
- `tune` 引用整体替换不生效（只支持字段原地修改，同 environment `this.tune` 约定）。
- `setShow` 未由 `src/main.js` 调用（按铁律不改 src；由 m5 night_show 经协调者集成）。
- `group.userData.round` 保持 8（保留 R8 字段；未新增 round9 标记）。

STATUS: READY
