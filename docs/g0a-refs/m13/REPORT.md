# 技术架构与性能预算（补齐 m13 · 方向 B1）

> 成员 **m13**（方向 d2）· RED STARBASE 1.4.0 候选版（commit `fe0115e`）· G0-a 精工包 · 2026-12-24  
> 只读仓库 `src/ public/ docs/ tools/`，**未修改任何仓库文件**；全部产物落盘 `.ultramath/smy1jjz8j/m13/`。  
> 本机无 node / Chromium / Electron：所有运行时实测数字均来自仓库自身记录（`src/config.js` / `src/world/shadow_budget.js` 注释、`tools/logs/*.log`、`docs/Afterglow-release.md`、`docs/VERIFICATION.md`）并逐条标出来源；本文的几何/预算模型是 Python 复算，不冒充实机读数。

## 0. 结论（先给判决）

1. **G0-a 切片：保留 Three.js r169（0.169.0）+ WebGL2 + Electron 45.2.1（Chromium 156 / Node 24.22 / V8 15.6），不换引擎、不换渲染后端、不改后处理链。** 切片落在现有 570 m 地形内，**零流式、零 Worker、零新 render pass**。技术核心改动 = **S-01..S-17 共 12.5 人日**（加 m1 的 S-18..S-20 验证/试玩 3.0 = m1 账本 15.5 pd，已含在 SLICE-PLAN 的 G0-a 52–56 pd 内）。切片硬门：最忙机位总 draw ≤ **1,400**（1.4 基线 2,265）、可见 tri ≤ **1.6 M**、Iris Xe `std` ≥ 55 fps、RTX 3060 级 `hi` ≥ 60 fps、draw 增量 ≤2、DOM 节点 +<40、内存 +≤5%（`docs/GDD/GATES.md` G0-8 + `SLICE-PLAN.md` §8.1）。
2. **1.0（3–5 km² 多城区）：不换引擎，但必须新增「World Kernel」一层——不能沿用 `boot()` 一次性建全图。** 三条硬曲线（§2，全部 Python 复算）：
   - **Draw 提交**：1.4.0 标定 2,265 draw = 47.1 fps / 1,673 draw = 53.4 fps / 1,202 draw = 62.6 fps ⇒ 边际 **4.23–5.84 µs/draw**（最小二乘 4.92 µs，r²=0.9914）。同密度线性外推：3 km² = **27,736 draw**、4.083 km² = **37,749**、5 km² = **46,227**（m16 的 27.7k–46.2k 被复算证实）；按 5 µs/draw 单提交就 **138.7–231.1 ms**（只剩 7.2–4.3 fps）。
   - **地形顶点数 O((size/step)²)**：当前自适应 364 段 = **133,225 顶点 / 228,802 三角**（10.21 MB）。均匀 1.0714 m 铺 4 km² = **3,488,179 顶点 / 6,968,889 三角 / 279.0 MB**（与 m12 R3 的 3.49M/279 MB 一致）；4.083 km² = **3,560,520 / 7,113,493 / 284.8 MB**（26.7× 当前）；5 km² = 4,359,731 顶点 / 348.7 MB。主线程同步建网不可行。
   - **碰撞 O(N)×3 pass×子步**：当前 692–695 枚盘（均值 693.5，3,832.4/km²），3 遍碰撞 + 1 遍平台，60 fps 2 子步 / 20 fps 6 子步；线性外推 4.083 km² = **15,648 枚** → 20 fps 下 **391,195 次/帧**（估 1.96–5.87 ms），5 km² = 479,054 次/帧（2.4–7.2 ms）。必须空间哈希。
   另两条曲线：**阴影**只有单级 120 m 正交（±60 m，`environment.js:45`）；**资产/显存** 41 个已加载根 GLB = 81.81 MB / 933,679 tri / 209 图 192.6 MB（含 mip 256.81 MB），无 KTX2/DRACO。
3. **统一预算（GDD 可直接引用，§4）**：1.0 设计点 **≤600 draw**（硬上限 **≤1,200**）、可见 tri 设计 ≤1.0 M / Gate ≤1.6 M（绝对上限 2.0 M）、常驻地形 ≤64 chunk / ≤500k 顶点、p99 帧 ≤22 ms、无 >50 ms 单帧（除传送）、热启 ≤3 s / 冷启 ≤10 s、进程内存 ≤2.0 GB（G2-4）、JS heap ≤400 MB、VRAM ≤1.2 GB、`dist/` ≤600 MB。Kernel 几何模型在 1.5 / 3.0 / 3.02 / 4.083 / 5.0 km² 五档全部满足硬上限（§3.2）。
4. **引擎边界（§5）**：不换引擎。Three r169 的 `WebGPURenderer` 官方手册明确**不支持 `ShaderMaterial` / `RawShaderMaterial` / `onBeforeCompile()`**；本仓实测有 **21 处 `new ShaderMaterial`（15 个文件）+ 9 处 `onBeforeCompile`（7 个文件）共 20 文件 / 30 处**，WebGPU 迁移 = 渲染层重写（25–40 pd + 视觉重验）；换 Unreal/Unity/Godot = 4–8 人月。**只在 G2 用 WP-09 的 3 km² benchmark 数据按绿/黄/红三档决定**；本报告默认不换。
5. **WP-09 3 km² 流式/渲染 spike（§7）**：**25 人日**（7 阶段 P0–P6 = 22 pd + 3 pd 缓冲），2 名引擎程序 × 3 周 + 0.5 QA；硬阈值 = G2-4（RTX 3060 级 1080p hi ≥60 fps、冷启 ≤10 s、内存 ≤2 GB、60 min soak）+ Kernel spec（busy draw ≤1,200 / 设计 600、visible tri ≤1.6 M、p99 ≤22 ms、热启 ≤3 s、seam ≤0.02 m）。产出绿/黄/红决策矩阵与 3 机 × 12 机位 × 3 档读数表。
6. **对旧稿/他章引用的修正（详见 §9）**：
   - **Kernel 精确模拟**（不是拍脑袋）：4.083 km² 上 997 个合法机位采样，常驻 **p50 27 chunk / 253,347 verts / 496,800 tris**，最坏 **48 chunk / 484,368 verts / 950,400 tris**（原点 = 256 m 网格角点：16 LOD0 + 12 LOD1 + 20 LOD2）。GDD 里 m12 引用的「≈9/12/14 → ~360k verts / ~700k tris / ~35 draw」= **35 chunk / 359,555 verts / 705,600 tris**，正好落在模拟分布 p50–max 之间，是**名义中段值**；硬上限 ≤64 / ≤500k / ≤1.6 M 在 1.5–5 km² 五档全部通过（前提：**强制 LOD2 1400 m 环**，否则 5 km² 会到 514,136 verts 超 500k）。
   - **块格距**：精确 128/256/512 m chunk（对齐 m12 的 256 m 内容块）要求 **1.066667 / 2.133333 / 8.533333 m**（128/120、256/120、512/60），比旧核 15/14=1.0714 m **细 0.44%**（物理保真不降级），而不是 m12 写的 1.0714/2.1429/8.5714；顶点数 14,641 / 14,641 / 3,721 不变。
   - 旧 m13 草稿写「24 文件 / 36 处 shader」——实测应为 **20 文件 / 30 处**（21+9）。
   - `docs/VERIFICATION.md` 有 4 处仍写「250×250 段」（docs/VERIFICATION.md:137, docs/VERIFICATION.md:176, docs/VERIFICATION.md:254, docs/VERIFICATION.md:285）——代码是 `src/config.js:77` 的 `seg 364` 自适应；以代码为准。
   - 高度场 Float32 每块：121² = 58,564 B、61² = 14,884 B；4.083 km² 最坏常驻 1.94 MB（m12 的 2.9 MB 是 64 块上界的粗估）。
   - 空间哈希：32 m 格 × 3×3 在 4 km² 期望 **24.7–35.3 枚**（70–100% 实心），与 m12 的「10–30」同量级；24 m = 13.9–19.9；16 m = 6.2–8.8。裁决：保留 32 m（m12 口径），预算 p99 ≤48 枚；WP-09 实测超线则把单一常量 `CELL` 改 24 m。

---

## 1. 静态审计基线（`audit_src.py` → `audit.json`，可复跑）

### 1.1 版本与代码面

| 项 | 读数 | 出处 |
| --- | --- | --- |
| 引擎 | three **0.169.0**（vendor `REVISION '169'`，1,304,820 B） | `package-lock.json`、`vendor/three/build/three.module.js` |
| 壳 | Electron **45.2.1** → Chromium 156.0.8078.48 / Node 24.22.0 / V8 15.6 | `package-lock.json`；releases.electronjs.org v45.0.0 |
| 构建/测试 | Vite 5.4.21；playwright-core 1.66.0；rcedit 5.0.2 | `package-lock.json` |
| vendor | CSM.js 存在 = True；`three.webgpu*` 构建 = 无 | `vendor/three/examples/jsm/csm/CSM.js` |
| JS 代码面 | `src/**/*.js` **65 文件 / 23,566 行**；CSS 3 / 719 行 | `audit_src.py` |
| 工具 | tools mjs/js 108 个 / 17,056 行；py 70 个 / 22,397 行 | `audit_src.py` |
| 入口 | `index.html` → `/src/main.js`；importmap `three` → `./vendor/three/build/three.module.js`；CSS 3 个；DOM id 94 个 | `index.html` |

按目录：

| 目录 | 文件 | 行数 |
| --- | --- | --- |
| src/ | 10 | 6,468 |
| src/audio | 1 | 531 |
| src/camera | 1 | 147 |
| src/fx | 14 | 3,667 |
| src/ui | 9 | 1,819 |
| src/utils | 1 | 39 |
| src/vehicle | 4 | 1,100 |
| src/world | 25 | 9,795 |

最大文件：

| 文件 | 行数 |
| --- | --- |
| src/main.js | 5,185 |
| src/world/props.js | 3,486 |
| src/world/terrain.js | 1,544 |
| src/world/height.js | 773 |
| src/fx/horizon.js | 763 |
| src/world/storm.js | 576 |
| src/ui/chart.js | 562 |
| src/audio/audio.js | 531 |
| src/fx/particles.js | 530 |
| src/vehicle/drone.js | 415 |
| src/world/plan.js | 409 |
| src/world/transit.js | 357 |

### 1.2 模块依赖图（ES import 静态解析）

- `src/main.js` 内部 import **46 个模块**；外部依赖只有 **three**（`three` / `three/addons/`）。
- 依赖环：**0 个**（Tarjan SCC）。
- 孤儿模块（入度 0 且非入口）：**4 个 / 1,059 行**——`src/ui/tutorial.js`（353 行）、`src/fx/staging.js`（322 行）、`src/fx/plume.js`（216 行）、`src/ui/radar.js`（168 行）。这些文件不会被任何 src 模块 import，**不计入运行时预算**；切片前按 m10/m15 删除或接回。
- 外部 npm 依赖：包清单只有 `three`（dependencies）；Electron/Vite/Playwright/rcedit 都是 devDependencies，浏览器端零 npm 依赖（importmap 直读 vendor）。

### 1.3 启动路径（`index.html` → `boot()`）

`src/main.js:303 async function boot()` 共 87 行，7 次 `await raf()` 让出主线程，7 个进度点（4% → 22% → 44% → 56% → 74% → 82% → 92%）：

| # | 阶段（调用） | 行号 |
| --- | --- | --- |
| 1 | `createSky(scene)` | 305 |
| 2 | `createTerrain(scene)` | 307 |
| 3 | `buildBase(scene` | 310 |
| 4 | `terrain.regrade()` | 314 |
| 5 | `createPatrol(scene,base)` | 315 |
| 6 | `createMarkers(scene)` | 316 |
| 7 | `createOutposts(scene,base,SITES)` | 317 |
| 8 | `createFrontierLandmarks(scene,base)` | 318 |
| 9 | `createRocks(scene, base.colliders)` | 323 |
| 10 | `createStones(scene)` | 324 |
| 11 | `createTransit(scene,base)` | 337 |
| 12 | `createBays(scene,base)` | 338 |
| 13 | `createRover(scene)` | 339 |
| 14 | `createGates(scene,base,rover)` | 347 |
| 15 | `radioMail(scene,base,freeLanding)` | 348 |
| 16 | `addPadBeams()` | 349 |
| 17 | `enforceGeometryQuality(scene)` | 353 |
| 18 | `makeGuidance(scene,base` | 382 |
| 19 | `new Drone(scene, camera)` | 383 |

- 渲染器：`src/main.js:51` `new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true })`；另有第二个 WebGL 上下文在 `src/ui/garage.js:23`（车库预览 912×420，独立 GL）。
- 启动量：`createTerrain` 先对 133,225 顶点做一次 `heightAt` 采样，`buildBase` 后 `terrain.regrade()` 再对 r≤140 m 的 **45,921 顶点**复测 → 合计 **179,146 次**解析高度/着色求值；41 个根 GLB = 81.81 MB 在 `buildBase` 里 `Promise.all` 并发加载。
- 文档实测启动（未在本机复跑）：冷启 **10,042 ms**（SwiftShader 全新 profile，含 250×250 旧文口径，主要是地形+全基地几何构建，不是下载——首包 gzip 169 kB）/ 热启 **1,204 ms**（`docs/VERIFICATION.md:176`）。

### 1.4 每帧循环与渲染（`tick()`）

```
tick()                       src/main.js:2692   (→ 函数结束 2746)
 ├ photo 分支 render          src/main.js:2697
 ├ dt = min(0.05 | 0.25, wall) src/main.js:2701
 ├ update(dt)                 src/main.js:2090  (函数体 599 行，至 2688)
 ├ auto-degrade: 8 s 窗口 (:2728) / fps<30 (:2730) / 2 级 / renderCap 0.72 (:2733) / 关 SSAO+bloom×0.7 (:2739)
 └ post.composer.render()     src/main.js:2745
主循环挂载：renderer.setAnimationLoop(tick)  src/main.js:2867
4 Hz HUD 节流：Math.floor(elapsed * 4)       src/main.js:2669
```

三档画质（`src/config.js:20` `QUALITIES`，代码直读）：

| 档 | pixelRatio | maxPixels | shadow map | shadow big/tall/near | particles | stormParticles | envUpdateHz |
| --- | --- | --- | --- | --- | --- | --- | --- |
| std | 1.0 | 1,600,000 | 1024 | 6 / 6 / 25 | 0.7 | 2400 | 2.0 |
| hi | 1.5 | 3,000,000 | 2048 | 4 / 3.0 / 40 | 1.2 | 5000 | 1.5 |
| ultra | 1.75 | 4,500,000 | 4096 | 2 / 2.0 / 50 | 1.6 | 8000 | 1.0 |

后处理链（`src/fx/post.js:134 createPost`）6 pass：

| pass | 行号 |
| --- | --- |
| `RenderPass` | 140 |
| `DepthAOpass` | 154 |
| `UnrealBloomPass` | 166 |
| `ShaderPass(FINAL)` | 168 |
| `OutputPass` | 172 |
| `FXAAShader` | 174 |

- 渲染目标：`src/fx/post.js:138` `WebGLRenderTarget(w, h, { type: HalfFloatType })`，MSAA 关（`antialias:false`）。
- 阴影：单张正交 ±60 m（`src/world/environment.js:45`，near 0.5 / far 450），1024/2048/4096 → 纹素 11.7/5.9/2.9 cm；投射体预算 `shadow_budget.js:44`（big/tall/near/far/step = 4 / 3.5 / 35 / 45 / 2.5）。
- 标定（`shadow_budget.js` 注释：1920×1080 `hi`、钉太阳 el=18°、同一机位、交错三轮）：完全武装 **47.1 fps / 2,265 draw / 1,234 shadow draw** → 预算后 **53.4 fps / 1,673 draw / 517 shadow draw** → 完全关阴影上限 **62.6 fps / 1,202 draw**；意图投影体 1,506 个。
- LOD 现状：全仓只有 **1 处 `THREE.LOD`**（`src/world/terrain.js:1524`，8,900 颗碎石 47 m 瓦片 / 45 m 切 LOD / 132 m 剔除）；`InstancedMesh` 仅 5 行（`terrain.js:1404,1408,1528`、`markers.js:30`、`guidance.js:110`）；没有建筑 LOD、没有流式、没有 Worker。
- 合批：`mergeInto()`（`src/world/merge.js:14`）按 `material.uuid|cast|receive|几何签名` 合并；全局一次 **`mergeInto(G, true)` 在 `src/world/props.js:3462`**（全岛同材质并成 1 个 Mesh，包围球=全岛 → 视锥剔除失效的根源）。
- 场景普查（`tools/logs/*.log` 428 条 census，开发机 CDP 记录）：draws **p50 226 / p90 866 / max 1304**；tris **p50 395,952 / p90 1,075,331 / max 1,523,458**；meshes 1716–1743（p50 1735）；cast 200–440（p50 319）；prog 65–69；tex 148–259（p50 248）；粒子 7,930 点 / 11 池。

### 1.5 物理与碰撞

- `src/vehicle/physics.js:67 update()`：固定 **120 Hz**（`:70` `const h = 1 / 120`），`dt` 累加钳 0.25 s（`:69`），每帧最多 **8 子步**（`:72` `n < 8`）→ 60 fps 2 步、20 fps 6 步。
- 每子步：`platformAt()`（`:23`，1 遍全盘）+ 碰撞 **3 遍**（`:247` `for (let pass = 0; pass < 3; pass++)`，`:249` `for (const c of colliders)`）；相机 `ChaseCamera.clearance()`（`src/camera/chase.js:40`，`:45` `for (const c of this.cols)` 每帧再扫一遍）；`main.js:1725 gapFrom` / `:1828 nearSolids` 等还有全表 filter。
- 碰撞盘数（`tools/logs/clip-*.log` 的 `WALLS` 行，18 条）：**692–695 枚**（直方图 692×10 / 693×7 / 695×1），均值 693.5 → 密度 **3,832.4 枚/km²**。
- 世界边界解析守卫已在 `physics.js:290` 起（`SOFT_R = 1140, HARD_R = 1180`）——正好是 m12 `WORLD.face = 1140`，可复用，0 盘。

### 1.6 存档键（localStorage）

- 源码里 `rsb.*` / `rsb_*` 字面量 **14 个键**（与 m15 `save_registry.csv` 的 14 个存量键一致；m15 另列 1 个新键 `rsb.telemetry.v1 (new)`，共 15 行）：

| key | 出现次数 | file:line（前 4 处） |
| --- | --- | --- |
| `rsb.cargo.` | 2 | src/deliveries.js:25、src/deliveries.js:45 |
| `rsb.contracts.v2` | 1 | src/contracts.js:8 |
| `rsb.frontier.v1` | 1 | src/frontier.js:11 |
| `rsb.hangar` | 3 | src/ui/garage.js:8、src/ui/garage.js:18、src/ui/garage.js:88 |
| `rsb.landmarks.v1` | 1 | src/frontier.js:15 |
| `rsb.lap.` | 1 | src/expedition.js:57 |
| `rsb.lap.t8.` | 1 | src/expedition.js:57 |
| `rsb.mail` | 1 | src/ui/letters.js:21 |
| `rsb.nightshift.v1` | 1 | src/dispatch.js:12 |
| `rsb.passport` | 1 | src/world/bays.js:7 |
| `rsb.settings` | 4 | src/ui/shell.js:14、src/ui/shell.js:163、src/ui/shell.js:167、src/ui/shell.js:172 |
| `rsb.sol.v2` | 1 | src/expedition.js:14 |
| `rsb_lang` | 2 | src/i18n.js:266、src/i18n.js:323 |
| `rsb_muted` | 3 | src/audio/audio.js:61、src/audio/audio.js:529、src/main.js:2789 |

- 版本检查：`src/expedition.js:24` `if(!data || data.version!==2 || ...) return null` → **改 schema 即清档**；`saveGame` 写 `version:2`（`expedition.js:29`）；`storeRun` 在 `main.js:524`、`restoreRun` 在 `main.js:536`。1.0 必须上 v3 envelope + 迁移链（§3.6）；切片只写独立键 `rsb.slice.night01.v1`，不碰 `rsb.sol.v2`。

### 1.7 音频节点图（`src/audio/audio.js`，531 行）

| 构造 | 次数 |
| --- | --- |
| `createAnalyser` | 1 |
| `createBiquadFilter` | 10 |
| `createBufferSource` | 8 |
| `createDynamicsCompressor` | 2 |
| `createGain` | 15 |
| `createOscillator` | 9 |
| `createPanner` | 3 |
| `createWaveShaper` | 1 |

- 主链：`master` Gain（`:79`）→ `DynamicsCompressor`（`:67`）→ `DynamicsCompressor` limiter（`:70`）→ `WaveShaper` output（`:73`）→ `ctx.destination`（`:81`）；`sfx` 总线（`:82`）与 `musicBus`（`:85`）挂在 master 下；`AnalyserNode` fftSize 128（`:91`）；主低通 20 kHz（`:80`，风暴闷音用）；3 个 HRTF `PannerNode`（rail / hiss / rumble）。
- 音效：`CHIMES` **6 个 cue id**（sonar, select, checkpoint, sync, miss, win）；`cue()` 在 `:503`、`radio()` 在 `:481`、`setMuted()` 在 `:526`；`new Audio()`（`:27`）用于 flight-*.ogg。
- 资产：`public/assets/audio` **19 个 .ogg**（2,434,003 B）+ LICENSE.txt 482 B = 2,434,485 B（2.43 MB）。无 Convolver / Delay 节点；每帧不新建节点（除 cue/burst 的短命 voice）。

### 1.8 GLB 资产普查（独立解析 GLB JSON+BIN chunk，与 m14 对账）

| 组 | 文件 | MB | tri | verts | 嵌入图 | 原始 RGBA MB | 含 mip MB | 材质名 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 根 GLB — 运行时加载 | 41 | 81.81 | 933,679 | 1,261,367 | 209 | 192.6 | 256.81 | 198 |
| 根 GLB — 从未加载 | 10 | 4.98 | 156,640 | 139,942 | 0 | 0 | 0 | 44 |
| Kenney — 全部 | 91 | 1.01 | 13,306 | 58,073 | 0 | 0 | 0 | 12 |
| 根 GLB — 全部 | 51 | 86.79 | 1,090,319 | 1,401,309 | 209 | 192.6 | 256.81 | 229 |

- 与 m14 `baseline.json` 逐字段一致：loaded 集合相等 = True，41 文件 / 933,679 tri / 81,812,412 B / 209 图；根总计 51 文件 / 1,090,319 tri / 86,793,208 B。运行时加载集由源码独立推导（`props.js:109` HERO 33 + `:117` CC0 3 + `loadModel('…')` 字面量 6 + frontierPlan `asset:` 去重后），与 m14 的 41 个 loaded 名字**完全相同**。
- 从未加载的 10 个根 GLB：`arch`、`gate`、`high_bay`、`launch_tower`、`olm`、`production_tent`、`rock_cluster`、`rover`、`solar_array`、`tank_farm`（4.98 MB / 156,640 tri，可直接删或改作 1.0 素材）。
- 三角面 Top：`overhead_crane` 89,964；`sol_districts` 67,460；`sol_outposts` 66,298；`starship_stack` 62,996；`sol_rover` 58,456。
- 贴图显存 Top：`overhead_crane` 25.17 MB（6 图）；`pipe_kit` 25.17 MB（6 图）；`portable_generator` 20.97 MB（5 图）；`drum_crate` 16.24 MB（15 图）；`spaceport_gate` 11.96 MB（9 图）。

### 1.9 文档漂移（先对表，GDD 只引本报告基线）

- `docs/VERIFICATION.md` 的 4 处（docs/VERIFICATION.md:137, docs/VERIFICATION.md:176, docs/VERIFICATION.md:254, docs/VERIFICATION.md:285）仍写「250×250 段」；实际 `src/config.js:77 TERRAIN.seg=364` → 以代码为准：364 段自适应 = 133,225 verts / 228,802 tris。
- 旧 m13 草稿的 shader 计数（24 文件/36 处）与实测不符，已按 §1.4/§9 修正为 20 文件/30 处。
- `config.js:11-18` 注释里的 47.1/53.4/62.6 fps 标定是 1920×1080 `hi`、钉太阳 el=18°、同一机位；不可与 tour 的 `std` 63 fps 直接比较（分辨率/档位/机位不同）。

---

## 2. 规模化硬约束：五条曲线（246 m 圆盘 → 1.5 / 3 / 4.083 / 5 km²）

### 2.1 地形：顶点、三角、GPU 字节

当前 `src/config.js:77` `TERRAIN {size:570, seg:364, core:98, step:15/14}`；`terrain.js:844` `PlaneGeometry(570,570,364,364)` 后按 `groundCoord()` 把 ±105 m 内压到 1.0714286 m 格、外圈 2.142857 m 格；`terrain.js:855-858` 丢弃首顶点 r>282 m 的 4 格 → Python 精确复算：**133,225 顶点 / 228,802 三角**（114,401 四边形保留，总 132,496）；顶点属性 7 项 = **56 B/顶点**（position3+normal3+uv2+color3+aDeck+aRock+aLamp），索引 Uint32 = 12 B/tri → **10,206,224 B = 10.21 MB**；CPU 高度网格 Float32 532,900 B。启动高度求值：133,225 + regrade 45,921 = **179,146 次**。

均匀 1.0714 m 网格（方阵面积 A，56 B/vert + 12 B/tri）：

| 档 | 半径 m | 边长 m | 顶点 | 三角 | GPU MB | 相对当前顶点 |
| --- | --- | --- | --- | --- | --- | --- |
| 1.4.0 disc (r=240) | 240.0 | 425.39 | 158,428 | 315,266 | 12.7 | 1.19× |
| 2AA 3 districts | 690.99 | 1224.74 | 1,308,954 | 2,613,333 | 104.7 | 9.83× |
| WP-09 spike | 977.21 | 1732.05 | 2,616,567 | 5,226,667 | 209.2 | 19.64× |
| 2AA scaled (m16) | 980.46 | 1737.81 | 2,634,000 | 5,261,511 | 210.6 | 19.77× |
| m12 3A world | 1140.03 | 2020.64 | 3,560,520 | 7,113,493 | 284.8 | 26.73× |
| 3–5 km² upper | 1261.57 | 2236.07 | 4,359,731 | 8,711,111 | 348.7 | 32.72× |

> 注：第一行「1.4.0 disc (r=240)」是**同面积（0.181 km²）方阵按均匀 1.0714 m** 的假想值（158,428 顶点 / 315,266 三角），用于与当前自适应网格（133,225 / 228,802）区分；当前自适应网格只覆盖 570 m 方阵、外圈 2.14 m 格，所以更省。

→ **4 km² 均匀 1.0714 m = 3,488,179 顶点 / 6,968,889 三角 / 279.0 MB**（复算 m12 R3 的「3.49M 顶点 / 279 MB」）；4.083 km² = 3,560,520 / 7,113,493 / 284.8 MB。若索引可降 Uint16（分块后每块 14,641 < 65,536 顶点），GPU 字节可再省 6 B/tri（4.083 km² 从 284.8 → 242.3 MB），但**仍不可行**；必须分块 + 3 级 LOD（§3）。

### 2.2 Draw 提交：最贵的一项

标定三点（`config.js:11-18` / `shadow_budget.js:1-80`，1920×1080 hi，钉太阳 el=18° 同机位）：

| 状态 | draw | fps | frame ms | 说明 |
| --- | --- | --- | --- | --- |
| 完全武装 | 2265 | 47.1 | 21.23 | shadow draw 1234 |
| 阴影预算开 | 1673 | 53.4 | 18.73 | shadow draw 517 |
| 完全关阴影 | 1202 | 62.6 | 15.97 | 上限 |

边际：Δ(2265→1673) = 4.23 µs/draw；Δ(1673→1202) = 5.84 µs/draw；最小二乘 **4.92 µs/draw**（截距 10.222 ms，r²=0.9914）。规划用 **5 µs/draw**（±25%）。

同密度线性外推（1.4.0 0.180956 km² 的 1,673 draw ⇒ **9,245.4 draw/km²**；武装 12,516.9/km²）：

| 面积 km² | 线性 draw（预算后） | 线性 draw（武装） | @5µs 提交 ms（预算后） | 仅提交上限 fps |
| --- | --- | --- | --- | --- |
| 1.5 | 13,868 | 18,775 | 69.3 | 14.4 |
| 3.0 | 27,736 | 37,551 | 138.7 | 7.2 |
| 4.083 | 37,749 | 51,106 | 188.7 | 5.3 |
| 5.0 | 46,227 | 62,584 | 231.1 | 4.3 |

→ **不能把 1.4 的「全岛合并」放大**：`props.js:3462 mergeInto(G,true)` 让同一材质的全岛静态件并成 1 个 Mesh，包围球覆盖全岛，视锥剔除失效；必须改成 **chunk 级合批 + 材质图集 + InstancedMesh**（§3.3）。

### 2.3 阴影

单级 ±60 m 正交（120 m × 120 m，`environment.js:45`）只覆盖玩家周围 ±60 m；三档 shadow map 1024/2048/4096 → 纹素 11.7/5.9/2.9 cm。远处街区无日照阴影。CSM 估 +300–500 depth draw（+1.5–2.5 ms）→ 只在 G1 用 `cdp-frame-cost shadow` 实测通过才上（§3.5）。

### 2.4 碰撞与物理：O(N) × 3 pass × 子步

当前密度 3,832.4 枚/km²；每帧测试数 = 子步 ×（3×N 碰撞 + 1×N 平台）+ 1×N 相机避让 → 60 fps：9N；20 fps（dt 钳 0.05 → 6 步）：25N。

| 面积 km² | 盘数（线性） | 测试/帧 @60fps | 测试/帧 @20fps | 20fps 估时 ms（5–15 ns/次） |
| --- | --- | --- | --- | --- |
| 1.5 | 5,749 | 51,738 | 143,716 | 0.72–2.16 |
| 3.0 | 11,497 | 103,476 | 287,432 | 1.44–4.31 |
| 4.083 | 15,648 | 140,830 | 391,195 | 1.96–5.87 |
| 5.0 | 19,162 | 172,459 | 479,054 | 2.4–7.19 |

空间哈希（32 m 格，3×3 查询）在 4 km² 的期望候选盘数（实心比例 70%–100%）：

| 格距 m | 3×3 候选（70% 实心） | 3×3 候选（全部盘） |
| --- | --- | --- |
| 16 | 6.2 | 8.8 |
| 24 | 13.9 | 19.9 |
| 32 | 24.7 | 35.3 |

裁决：保留 m12 的 **32 m 格**，p99 ≤ 48 枚/查询的预算；实测超线把 `CELL` 改 24 m（单一常量）。查询 O(1) 后物理预算 ≤0.5 ms/帧。

### 2.5 资产、显存、内存

- 当前已加载：41 根 GLB = 81.81 MB 文件 / 933,679 tri / 1,261,367 verts / 209 图 / 原始 RGBA **192.6 MB** / 含 mip **256.81 MB** / 198 个材质名；KTX2 BC7（8 bpp，×4/3 mips）≈ **64.2 MB**（raw 的 0.333），BC5 ≈ 32.1 MB。
- 渲染目标显存估算（公式：2×RGBA16F + 2×Depth24 + 0.25×DepthAO + 0.333×Bloom + shadow²×4 + 128² Cube + PMREM）：`std` **52.9 MB**（1,600,000 px / 1024 shadow）、`hi` **105.7 MB**（3.0 Mpx / 2048）、`ultra` **199.0 MB**（4.5 Mpx / 4096）。
- 当前 `hi` 估算占用：贴图 256.81 + 几何 79.9 + RT 105.7 ≈ **442 MB**（< 1.2 GB 上限）。m14 的 1.0 目标：textures 161 + geometry 120 + RT 120 = 401 MB（< 1,200 MB）。
- **内存口径裁决**：G2-4 硬门写「内存 ≤2 GB」（`docs/GDD/GATES.md`），m14 `budgets_3a.json` 的 `memory_budget_mb.hi.rss = 2200` —— 以 **G2-4 的 2,000 MB 进程 RSS 为硬门**，m14 的 2,200 只是设计上限，不得用来过门；另设 JS heap ≤400 MB、VRAM ≤1.2 GB。

### 2.6 加载与帧时间

- 当前启动：19 个阶段 / 7 次 raf / 179,146 次高度求值 / 41 GLB 81.81 MB → 冷 10,042 ms（SwiftShader 软渲染）/ 热 1,204 ms；首包 gzip 169 kB。
- Kernel 首帧：只等 **LOD0 3×3 = 9 块 = 131,769 顶点**（当前 133,225 的 0.9891×）→ **首帧时间不随面积增长**；冷启 ≤10 s（G2-4 硬门，m14 设计 8 s）、热启 ≤3 s（m16/m13）。
- 60 fps = 16.67 ms 预算（设计点 600 draw）：

| 项 | ms |
| --- | --- |
| draw_submit_600 | 3.0 |
| physics_120hz_spatial_hash | 0.5 |
| sim_pulse_weather_contracts | 1.0 |
| presentation_js_particles_rover_ui4hz | 1.5 |
| gpu_beauty_shadow_post | 8.0 |
| headroom | 2.5 |
| **合计** | **16.5** |

硬上限 1,200 draw → 提交 6.0 ms；1,200 draw 是绝对上限：6.0 ms 提交只留下约 10.7 ms 给物理+sim+JS+GPU；任何机位超过 1,200 必须在发布前降档/降质。

---

## 3. World Kernel 规格（1.0 · 3–5 km²）

### 3.0 分层与单一写者

```
src/sim/*          纯逻辑（不 import three / 不碰 DOM / 可 headless）
  pulse.js · weather.js · contracts.js · dispatch.js · frontier.js · traffic.js · npc.js · schedule.js
src/world/kernel/* 世界内核（新）
  chunks.js · terrainChunks.js + terrainWorker.js · batch.js · spatial.js · shadow.js · manifest.js
src/world/* src/fx/* src/vehicle/*   渲染与表现（按 chunk 改造）
src/main.js        编排层（tick/update/boot/存档；只剩状态机与胶水）
src/ui/*           读模型 → DOM（4 Hz 节流）
```

规则：① `src/sim/*` 唯一可写状态；渲染层只读，UI 只吃 readModel；② `main.js update(dt)` 只做顺序调用（现状 599 行 → 1.0 目标 ≤300 行）；③ 每个 sim 导出 `create*/step*/read*/serialize/deserialize`，同 seed + 同 dt 序列 → 逐位相同；④ 世界内容 = 纯函数 `(seed, chunkId, lod) → manifest`，无运行时随机落位。

### 3.1 分块表（`src/world/kernel/chunks.js` 的 `KERNEL`）

| LOD | chunk m | 格数/边 | 格距 m | 顶点/块 | 三角/块 | 常驻环（中心距） | 高度字节/块 | GPU 字节/块（Uint16 索引） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LOD0 | 128 | 120 | 1.066667 | 14,641 | 28,800 | ≤192 m | 58,564 | 992,696 |
| LOD1 | 256 | 120 | 2.133333 | 14,641 | 28,800 | ≤448 m | 58,564 | 992,696 |
| LOD2 | 512 | 60 | 8.533333 | 3,721 | 7,200 | ≤1400 m | 14,884 | 251,576 |

- 规则：LOD2 512 m 块**中心**距玩家 ≤448 m 拆成 4 个 LOD1；LOD1 256 m 块中心距玩家 ≤192 m 拆成 4 个 LOD0；只生成与半径 R 世界圆盘相交的块；LOD2 只保留中心距 ≤1400 m 的块（**必须强制执行**，否则 5 km² 会到 514,136 verts 超 500k）。
- 接缝：每块 6 m 垂直裙边；相邻 LOD 边界高度差 ≤1 texel；验收 `__RSB.ground(x,z)` 对 8 个边界采样点 drawn vs surface ≤0.02 m。
- 物理：`surfaceAt` 先查常驻块 `surface: Float32Array`（LOD0/1 121²、LOD2 61²），未常驻回退解析 `heightAt`；轮子永远在 LOD0 内（物理精度 1.0667 m，比今天 1.0714 m 细 0.44%）。
- 状态机：`unloaded → queued → building(worker) → ready → resident(≤1 upload/帧, ≤2 ms) → evicted`（不在 desired+1 圈或 LRU 超 64 块）；每 250 ms 或每 4 m 位移重算 desired 集，优先级 `d² − k·dot(v, dir)`；预取提前 1 圈 +150 m；`warpTo` 清空队列按新位置重排（目标块未 ready → 0.8–1.5 s 过场）。
- Worker 池 `clamp(hardwareConcurrency-1, 1, 4)`；单块生成目标 ≤400 ms；主线程 `buildBudgetMsPerFrame = 4.0`、`uploadBudgetMs = 2.0`、`framesPerUpload = 1`。

### 3.2 常驻量精确模拟（64 m 采样网格；按面积升序 365 / 741 / 749 / 997 / 1217 个合法机位 + 原点必采）

| 面积 km² | 采样 | chunks p50/max | verts p50/max | tris p50/max | 原点（最坏）LOD 配置 | ≤64 / ≤500k / ≤1.6M |
| --- | --- | --- | --- | --- | --- | --- |
| 1.5（R=691.0） | 365 | 24 / 36 | 242,184 / 439,716 | 475,200 / 864,000 | [16, 12, 8] | ✅ |
| 3.0（R=977.2） | 741 | 24 / 40 | 242,184 / 454,600 | 475,200 / 892,800 | [16, 12, 12] | ✅ |
| 3.02（R=980.4） | 749 | 24 / 40 | 242,184 / 454,600 | 475,200 / 892,800 | [16, 12, 12] | ✅ |
| 4.083（R=1140.0） | 997 | 27 / 48 | 253,347 / 484,368 | 496,800 / 950,400 | [16, 12, 20] | ✅ |
| 5.0（R=1261.6） | 1217 | 29 / 48 | 264,510 / 484,368 | 518,400 / 950,400 | [16, 12, 20] | ✅ |

- **名义对账**：m12 §6.1 引用的「LOD0 9 + LOD1 12 + LOD2 14 = 35 块 → ~360k verts / ~700k tris / ~35 draw」精确值 = **35 块 / 359,555 verts / 705,600 tris**；4.083 km² 模拟 p50 = 27 块 / 253,347 / 496,800，max = 48 块 / 484,368 / 950,400（原点 = 256 m 角点 16/12/20）。名义值落在 p50–max 内；**硬上限在 1.5–5 km² 五档全部通过**（max 484,368 < 500k、max 950,400 < 1.6M、max 48 < 64）。
- 4.083 km² 最坏常驻：GPU 顶点缓冲 32.83 MB（Uint16 索引）/ 高度场 1.94 MB / 地形 draw = chunk 数 ≤ 48。
- 首帧：LOD0 3×3 = 9 块 = 131,769 verts / 259,200 tris（当前 133,225 的 0.9891×）。
- 半径对应（采纳 B7/m15 复核）：**1.5 km² = m16 P2AA（face 690.99 m）**；**3.02 km² = B7 修复版 WP-09（face 980 m，C2=310 / C3=820 / 外环地标 r=940,910,945,900,945）**；4.083 km²（face 1140 m）只在 G2 + WP-09 通过后启动。

### 3.3 渲染合批：chunk 级图集批 + 实例

1. **材质图集**：把 198 个加载材质名归并到 ≤12 张图集材质（不透明主图集 4×2048²、玻璃 1、自发光 2、招牌 2、地形 1、碎石 1、动态 1）；只有白名单材质进图集，`noMerge`/透明/动画保持独立（沿用 `merge.js:50 noMerge` 规则）。
2. **按 chunk 合并**：每个 LOD0/LOD1 chunk × 每图集 1 个 Mesh（`matrixAutoUpdate=false`）→ 包围球 = 128/256 m，视锥剔除恢复；9–16 LOD0 + 6–13 LOD1 × ≤3 图集 → ≤63 draw。
3. **实例化**：路灯、护栏、招牌、太阳能板、crate、巡检机、碎石 → `InstancedMesh`（现有碎石 47 m 瓦片 + 45 m LOD 是范例，`terrain.js:1420-1530`）。
4. **动态对象**：玩家车 ≤12、第二辆车 12、车流 2 InstancedMesh、巡检机 4×2、NPC 2–4、标志/箭头 4、粒子 11。
5. **远场**：LOD2 不摆 prop；地平线 1–2 个 billboard 环/天空层（复用 `fx/horizon.js`、`sky.js`）。

Draw 自下而上（1.0 4 km² 设计点）：

| 来源 | beauty draw min | max | 备注 |
| --- | --- | --- | --- |
| terrain_chunks | 27 | 48 | 4.083 km² 模拟：LOD0 4–16 + LOD1 0–14 + LOD2 8–21（p50 27 / max 48 块） |
| static_props_chunk_x_atlas | 45 | 63 | LOD0/LOD1 块 × ≤3 张图集材质 |
| instanced_sets | 12 | 20 | 灯/护栏/招牌/碎石/植被 InstancedMesh |
| sky_storm_rim_horizon | 5 | 5 | 天空穹顶、风暴墙、边环幕、地平线层 |
| player_plus_second_vehicle | 20 | 24 | 每辆合并后 ~10–12 draw |
| traffic_patrol_npc | 10 | 20 | 车流 2 实例 + 4 巡检机×2 + NPC 2–4 |
| interactive_beacons_gates | 15 | 25 | 信标、光束、门、标记 |
| particles_points | 11 | 11 | 11 个 CPU 点池（std 7,930 点） |
| transparent_decals | 15 | 25 | 玻璃 + 贴花，需排序 |

小计 beauty 160–241，最忙 ×1.3 = **313**；shadow pass ≤ 200；后处理 6 pass → **设计点 ≤600 / 硬上限 ≤1200**。

### 3.4 空间哈希（`src/world/kernel/spatial.js`）

- `SolidIndex`（只收 `floor === undefined` 的实心盘）与 `FloorIndex`（`platformAt` 专用，`floor !== undefined`）各建 `Map<cell, disc[]>`，查询 3×3 格；替换点：`physics.js:23 platformAt`、`:249` 碰撞循环、`chase.js:45 clearance`、`main.js:1725 gapFrom` / `:1828 nearSolids` / `:3582 lineSolids` 等（全部只换查询、不改语义）。
- 验收：20,000 随机点 `query()` ≡ 暴力扫描逐盘一致；`tools/offline-world.mjs --selfcheck` 0 差异；`cdp-drive-test soak` 0 穿模；物理 ≤0.4–0.5 ms/帧。

### 3.5 阴影策略（M0 → M1 → 备选）

| 阶段 | 方案 | 成本 | 条件 |
| --- | --- | --- | --- |
| M0 切片 | 保持现状：单级 120 m 正交 + `shadow_budget.js` | 0 新代码 | 不动 |
| M1 试验 | 2 级 CSM（近 1024/60 m + 远 2048/200 m，vendor 已有 `examples/jsm/csm/CSM.js`）+ chunk 级 caster 清单 | 估 +300–500 depth draw（+1.5–2.5 ms），3–5 pd | `cdp-frame-cost shadow` 实测：hi 最忙总 draw ≤1,200 且 RTX 5060 ≥90 fps / Iris Xe ≥55 fps 才保留，否则回退 |
| 备选 | 单级近景 + 静态楼接触阴影贴花/顶点 AO | 2–3 pd | CSM 超预算时 |
| 不做 | 4096×3 级联、全动态 4 级 CSM | 打穿 60 fps 预算 | 2.0/高配专属 |

### 3.6 存档 v3 envelope 与迁移（切片不启用，G0-b/G1 落地）

```js
// localStorage 'rsb.save.v3'（若单档 >32 KB 或需 2 槽 → IndexedDB 'rsb.saves'）
{
  v: 3, ts: 1790000000000, seed: 20261213,
  clock:  { simTime, day, shift, dayT },
  player: { x, z, yaw, truck, paint, battery, cargo },
  pulse:  { /* m2 定义：5 量表 + district 状态 + 事件队列 + nextTick */ },
  weather:{ phase, t, edge, trail, heading, amplitude, speed, dustLoad, gustEnv, tick, scheduled, veer, h0 },
  contracts: { sol, active, offers, credits, completed },
  frontier: { sitesMask, landmarks, patrol, signalBest },
  mail: { read, unlocked }, garage: { paint, truck, awards }, stats: { ... },
}
```

- 约束：单档 ≤32 KB（切片 ≤8 KB）；写频 = 事件驱动 + 每 4 s（沿用 `main.js:2109` 的 `campaignTime-lastSave>=4`）；原子写（`rsb.save.v3.tmp` → 覆盖）；`migrate(v2→v3)` 保留 `rsb.sol.v2` 只读副本，版本不识别时回退旧键而不是清空；残影 10 Hz 上限 600 s → Int16 量化 ≈24 KB/圈。
- 切片只写 `rsb.slice.night01.v1 = { v:1, beat, simTime, pulse, contract, patrol }`；战役 4 个 key 切片前后逐字节相等（A2 守卫）。

### 3.7 状态同步、读模型、4 Hz HUD

① 双时钟：渲染/输入用真实 dt（钳 0.05），sim 用固定步累加器（物理 1/120，pulse 1/4 Hz/切片 4 Hz，traffic/npc 4–10 Hz）；排 beat 用 `campaignTime` 仿真秒，不用 wall clock。② `readPulse(state) → { power, water, oxygen, heat, trust, districts[], alerts[] }`；`readForecast(field,pos) → { phase, etaSec, intensity, headingDeg, windMs, visibilityM, on }`。③ HUD 4 Hz（`main.js:2669` 现成节流），只写变化节点（签名比较）。④ 插值：NPC/车流 4 Hz 状态 → 渲染 lerp；玩家车 120 Hz 直接写 pose；存档只存 sim 状态。⑤ 可重放：seed + 输入日志 → 同一状态（bug 复现 / CDP 断言）。

### 3.8 交通 / NPC / 室内预算（1.0）

| 系统 | 设计 | 预算（hi） | 接入 |
| --- | --- | --- | --- |
| 环线车流 | 12–24 辆，1D 样条跟随（4 Hz sim） | 2 InstancedMesh = 2 draw / ~60k tri / CPU ≤0.2 ms | `transit.js` → `sim/traffic.js` |
| 行人/工人替身 | 40–60 个，实例化 6–10 帧 sprite 或 8 帧网格 | 2–4 draw / ≤80k tri，仅 LOD0 9 块内 | 新 `sim/npc.js` |
| 室内 hub（6） | 独立小场景按需加载；进入淡出 0.6 s + 卸载非必要 chunk | 每间 ≤150k tri / ≤40 draw / 加载 ≤1.5 s | 新 `kernel/interiors.js` |
| 100+ 骨骼动画人群 | **不做**（1.0） | — | 写进 GDD 不做清单 |
| 内容块激活（m12） | 5×5 × 256 m 内容块 = 25 块激活（不是地形 48 块） | 与地形 chunk 层分离计账 | `worldPlan.CHUNKS` 77 块 |

---

## 4. 预算总表（GDD 可直接引用）

### 4.1 硬件档位与实测锚点

| 档 | 代表硬件 | 1.4.0 实测锚点（仓库记录） | 1.0 目标 |
| --- | --- | --- | --- |
| `std` 1.6 Mpx | Iris Xe / Radeon 610M 级核显 | Iris Xe 1.6 Mpx：63 fps（帧距中位 16 ms，60 Hz 刷新封顶）；Radeon 610M hi 22–27 fps 自动降档 | ≥55 fps，p99 ≤22 ms |
| `hi` 3.0 Mpx | RTX 3060 / 5060 Laptop 级 | RTX 5060 Laptop 1080p hi：起点 130 / 发射台 151 / 沙暴 75 / 发射段 ~165 fps；标定机 47.1→53.4 fps | ≥60 fps（目标 90），沙暴 ≥60 |
| `ultra` 4.5 Mpx | RTX 4070+ | 未测（按像素面积 1.5× 推算） | 60 fps |
| `deck` 1.28 Mpx | Steam Deck OLED | 未测（需 G1 实机） | 40–60 fps（新增第 4 档：pixelRatio 1.0 / maxPixels 1.28e6 / shadow 1024 / particles .55 / stormParticles 1800） |

### 4.2 硬闸门总表

| 指标 | G0-a 切片 | 1.0 设计点 | 硬上限 / Gate | 测量 |
| --- | --- | --- | --- | --- |
| 最忙机位总 draw | ≤1,400（基线 2,265） | ≤600 | ≤1,200 | `cdp-frame-cost shadow` + census |
| 可见三角 | ≤1.6 M | ≤1.0 M | Gate ≤1.6 M / 绝对 2.0 M | 同上 |
| shadow depth draw/tick | — | ≤400 | ≤500 | `__RSB.shadowBudget().lit` |
| 着色器程序 / 纹理 | ≤80 / ≤300 | ≤90 / ≤350 | ≤110 / ≤420 | tour census |
| 粒子点 | ≤9,000 | ≤10,000 | ≤14,000 | `parts` |
| 前向灯数 | ≤6 | ≤6 | ≤8 | 代码审查 + traverse |
| 常驻地形顶点 | 133k（现状） | ≤500k | ≤500k（硬） | `__RSB.kernel.stats()` |
| 常驻 chunk | — | ≤64 | ≤64 | 同上 |
| JS heap（60 s 后） | ≤300 MB | ≤400 MB | ≤512 MB | CDP `Performance.getMetrics` |
| 进程内存 RSS | 基线 +≤5% | ≤2.0 GB | ≤2.0 GB（G2-4） | 进程 RSS / G2-4 |
| 显存（GL 估算） | ≤250 MB | ≤1.2 GB | ≤2 GB | `renderer.info.memory` + RT 公式 |
| `dist/` 体积 | ≤130 MB | ≤600 MB | ≤1.5 GB | `du -sb dist` |
| 冷启 / 热启 | Δ ≤+15% | 冷 ≤10 s / 热 ≤3 s | 冷 15 s / 热 5 s | `state.bootMs` |
| 驾驶帧距 | std p95 ≤20 ms（≥55 fps） | p99 ≤22 ms / 0 帧 >50 ms | 33 ms | `cdp-live-cadence` / `sol/perf` |
| 更新异常 | faults 0 | faults 0 | 0 | `__RSB.state.faults` |

### 4.3 m14 每档预算与冲突裁决

| 档 | total draw（m14） | shadow draw | tris M | fps min |
| --- | --- | --- | --- | --- |
| std | 1100 | 250 | 1.0 | 50 |
| hi | 1900 | 450 | 2.0 | 60 |
| ultra | 2600 | 650 | 3.2 | 60 |

- 冲突：m14 hi=1,900 draw 超出 m13 硬上限 1,200 达 1.58×；按 4.2–5.9 µs/draw 单提交就要 8.0–11.2 ms（标定机上约 50–52 fps）。
- **裁决**：硬门保持 1,200 总 draw（hi，1080p）与 1.6 M 可见三角；m14 的 1,900/2.0 M 作为「ultra/美术愿望上限」，只有 G2 的 12 机位 benchmark 在目标硬件上证明 ≥60 fps 才允许；std 1,100 ≤1,200 直接接受。
- G2-4 与 WP-09：G2-4 硬门（docs/GDD/GATES.md:41）：3 km² 原型 RTX 3060 级 1080p hi ≥60 fps、冷启 ≤10 s、内存 ≤2 GB、60 min soak；m13 追加 draw ≤1,200、tris ≤1.6 M、p99 ≤22 ms、热启 ≤3 s。

### 4.4 跨章对齐（GDD 引用的 m13 数字）

- `docs/GDD/06-world-map.md` 引用「≤64 chunk / ~360k verts / ~700k tris / ~35 draw / ≤500k / ≤1,200 / p99 ≤22 ms / 32 m 格」——除「~360k/~700k/~35 为名义中段值、9 LOD0 只在非角点成立」与「格距 1.0667 代替 1.0714」外全部成立（§3.2/§9）。
- `docs/GDD/15-risk-gates-redteam.md:832` 引用「World Kernel（≤1,200 draw、≤1.6M tri、p99 ≤22 ms、热启 ≤3 s）」——与本文一致；2.0 M 为绝对上限而非 Gate。
- `docs/GDD/12-art-pipeline.md` 的 231 资产 / 1.379 M LOD0 tri / 192 MB 盘 / 161 MB KTX2 / 40 图集页 / 80 材质名 与本文显存模型一致（§2.5）。

---

## 5. 引擎边界：保留 Three.js / WebGPU / 换引擎

### 5.1 能力矩阵（Three r169 WebGL2 + Electron 45 / Chromium 156）

| 能力 | 现状（1.4.0） | 3–5 km² 需要 | 结论 |
| --- | --- | --- | --- |
| 前向渲染 + 自定义 GLSL | 21 处 ShaderMaterial + 9 处 onBeforeCompile（20 文件/30 处）+ 6-pass post | 保留全部观感 | 保留 WebGL2；WebGPURenderer 不支持这些（官方手册） |
| 视锥剔除 | 逐对象；全岛合并导致包围球过大 | chunk 级剔除 | 自建 chunk 合批（§3.3） |
| LOD | 仅碎石 1 处 THREE.LOD（terrain.js:1524） | 地形 3 级 + 建筑/道具 LOD | 自建 kernel LOD |
| 流式/Worker | 无（boot 一次建全图） | 128 m chunk 流式 + Worker | 自建 World Kernel |
| 阴影 | 单级 120 m 正交 + caster 预算 | 远景有影或折中 | CSM 可选，G1 实测裁决 |
| 全局光照/骨骼 | 无 GI；无 SkinnedMesh | 3A 观感 / 40–60 NPC 替身 | 烘焙 AO/顶点色/贴花；实例化替身；100+ 骨骼不做 |
| 物理 | 自写 120 Hz 表面锁定 + 全盘盘碰撞 | 同量级 + 空间索引 | 保留，不换 Rapier（手感已调） |
| 音频/部署 | WebAudio 合成 + 19 ogg（2.43 MB）；Electron `starbase://sol` 沙箱协议 | 广播剧/VO/动态音乐 | 现有 `audio.js` 531 行够用；资源走 Ogg/Opus 流式 |

### 5.2 三条路线成本

| 路线 | 做什么 | 估算 | 结论 |
| --- | --- | --- | --- |
| A 保留 WebGL2 + World Kernel（推荐） | §3 全部：chunk/LOD/Worker/合批/实例/空间哈希/存档 v3/CSM 试验 | 50–60 pd（K1–K10，见 G1 路线图；M1 6 周 × 2–3 人） | draw ≤600、物理精度保留、现有 25 步点击/66 帧 clip/300 s tour 尺子全部复用 |
| B 升 WebGPURenderer（r169） | vendor `three.webgpu.js`；21 处 ShaderMaterial + 9 处 onBeforeCompile → TSL node material；后处理改 TSL | 25–40 pd + 视觉重验 3–5 pd | 官方手册明确不支持三类自定义 GLSL；合批后提交已 ≤3 ms，收益不成立 → 仅作 G2 备选 |
| C 换引擎（Unreal 5 / Unity 6 / Godot 4） | 全部渲染/场景/物理/UI 重写，51 GLB 重导，80 个 tools 脚本重写 | 4–8 人月 | 只在 2–3 年全量 3A 立项（100+ 动画 NPC、写实密集城市）才划算；sim 层纯逻辑/存档可带走 60% |

### 5.3 Gate G2 判定（数）

- **绿（留 WebGL2）**：hi 3.0 Mpx 最忙机位总 draw ≤1,200、RTX 3060/5060 ≥60 fps、Iris Xe std ≥55 fps、p99 ≤22 ms、热启 ≤3 s、常驻顶点 ≤500k、JS heap ≤400 MB、RSS ≤2 GB。
- **黄（先缩世界）**：超线 ≤1.2× → 降 2.5 km² / 城区密度 −30%，或走 2AA 3 城区 ≤1.5 km²（m16 §7）。
- **红（换路线）**：超线 >1.2× 且 chunk 合批已做满（draw ≤1,200、瓶颈转 GPU 填充或 CPU 逻辑）→ 触发路线 B（WebGPU 25–40 pd）或路线 C（4–8 人月，若同期已决定 3 年 3A 立项）。判定表（3 机型 × 12 机位 × draws/tris/fps/p99）进 GDD 附录，禁止口头结论。

### 5.4 技术边界（写进 GDD 的「不做」）

- 这套栈能交付「3–5 km²、60 fps、~600 设计 draw、5–7 城区、单主光 + 烘焙街灯 + 2–3 层粒子沙暴、实例化车流/替身 NPC」的**城市驾驶 3A 下限**；交付不了 Nanite/Lumen 级 GI、100+ 独立骨骼动画角色同屏、无缝多人。
- 反方：63 fps 是 60 Hz rAF 封顶，不是 GPU 上限；RTX 5060 沙暴段 75 fps（13.3 ms）离 60 fps 仅 25% 余量；1.4 最忙机位已 47–53 fps 是在 0.18 km² 上；面积 ×22 + 密度 ×3 不能从 63 fps 起算。

---

## 6. G0-a 最小技术改动集（file / function / line）

共计 **12.5 人日**（S-01..S-17，与 m1/SLICE-PLAN 的 S-01..S-17 完全对齐；加 m1 的 S-18 调参 1.0、S-19 试玩 1.0、S-20 盲测 1.0 = 15.5 pd）。**`main.js` 切片期净增 ≤20 行**（只留 7 个挂钩，其余逻辑全部新文件进 `src/slice/*`）。

| ID | 文件（新/改） | 锚点（函数/行号） | 改动内容 | pd |
| --- | --- | --- | --- | --- |
| S-01 | `src/slice/firstNightData.js` (新建) | `docs/GDD-refs/m1/draft-firstNightData.js` | SLICE / LOADOUTS / ICE_RUN / RESCUE / PULSE / NUDGES / K1_PREVIEW / BEATS / SCORE + m8 CANON_SCRIPTS（中英双语） | 0.5 |
| S-02 | `src/world/storm.js` (修改) | `arm(lead=100):95; eta():350; advance():226` | arm(lead, heading) + impactIn()；heading=null 时与原版逐帧等价 | 0.25 |
| S-03 | `src/slice/pulse.js` (新建) | `纯模块：不 import three/DOM` | SlicePulse 5 量表 + snapshot() 0..1 + 事件回调；4 Hz 累加器；7 条单测 | 1.0 |
| S-04 | `src/slice/delivery.js` (新建) | `复用 deliveries.packageStep（src/deliveries.js:30）` | 冰芯 4 站：hold 1.4 s / 半径 11 m / 限时 210 s / 撞击扣完好度 | 1.0 |
| S-05 | `src/slice/drone.js` (新建) | `src/world/patrol.js:44 / src/frontier.js:39-88` | K–01 无人机状态 + ping 4 s 冷/8 s 锁；修复后跟随 ≤8 m | 1.0 |
| S-06 | `src/slice/rescue.js` (新建) | `src/frontier.js:43,49-88` | 救援 FSM idle/search/repaired/escort2/home/lost；34 m 锁，8.5 m/1.2 s 修复 | 1.0 |
| S-07 | `src/slice/firstNight.js` (新建) | `节拍时刻来自 m1 draft-firstNightData` | 导演 FSM + 6 条兜底路径 + 评分 85.3/63.3/68.7/31.5 + 遥测（≤400 行） | 1.5 |
| S-08 | `src/slice/sliceUi.js + slice.css + index.html` (新建+修改) | `#brief (index.html); UI.setTop (src/ui.js:146); 4 Hz (src/main.js:2669)` | #pulse-hud 并入 #brief + #forecast 条；≤5% HUD 预算；0 新 draw call | 1.0 |
| S-09 | `src/slice/sliceUi.js` (修改) | `队列 ≤3、SIX-102 翻页、K1 预演卡` | 电台队列 ≤3 + SIX-102 翻页 + K1 预演卡（只记遥测） | 0.5 |
| S-10 | `src/ui/shell.js + src/slice/*` (修改) | `shell.open / 切片入口卡；?slice=night01` | 赛道页入口卡、暂停、报告页（不加第 12 个主菜单按钮） | 0.5 |
| S-11 | `src/main.js` (修改) | `imports:1-47; boot():303; update(dt):2090; beginTrial():609; updatePatrol():690; storeRun():524; restoreRun():536; weatherLabel():1192; updateNav():1447; __RSB:2891` | 7 个切片挂钩：startSlice()、update(dt) 内 step、救援呼叫钩子、存档隔离守卫、天气/预报标签、__RSB.slice（dev-only）；main.js 净增 ≤20 行 | 1.0 |
| S-12 | `src/main.js` (修改) | `onGridComplete():1136; fieldService():766; storeRun():524` | 切片守卫：campaignActive=false、不弹「全区复电」toast、4 个战役存档键进入前后逐字节相等 | 0.5 |
| S-13 | `src/slice/firstNight.js` (新建) | `localStorage 键 rsb.slice.night01.v1` | 只存 best/重开；损坏 JSON 回退；不写 rsb.sol.v2 | 0.25 |
| S-14 | `src/slice/firstNightData.js + src/i18n.js` (修改) | `所有字符串 [zh,en]` | 中英文案校对，EN ≤2 行 | 0.25 |
| S-15 | `tools/sol/slice.mjs` (新建) | `CDP 固定步进，~260 行；__RSB.slice dev 钩子` | A1–A17 自动 15 分钟运行、exit 0、8 张关键帧、<90 s 墙钟 | 1.5 |
| S-16 | `tools/sol/slice.mjs + src/slice/firstNight.js` (新建) | `__RSB.slice() + 遥测导出` | 盲测遥测 JSON + 协议（阈值预注册） | 0.5 |
| S-17 | `tools/sol/slice.mjs / perf harness` (修改) | `cdp-frame-cost / sol/perf 方法` | 1080p hi/std 性能：std ≥55 fps、hi ≥60 fps、p95 ≤25 ms、draw +≤2、DOM +<40、内存 +≤5% | 0.25 |

**`main.js` 的 7 个挂钩（当前行号，commit fe0115e）**：

1. `boot()` `main.js:303` → 末尾调用 `startSlice()` 初始化（若 `?slice=night01`）。  
2. `update(dt)` `main.js:2090` → 在 `updateStormPlay/updateNav` 后插入 `slice.step(dt)`；切片态不调用 `storeRun()` 的战役写入（`main.js:524` 早退守卫）。  
3. `beginTrial()` `main.js:609` / `updatePatrol()` `main.js:690` → 抽 `startPatrolCall(siteIndex)`，不切菜单、不走赛季结算；原 `beginTrial(7)` 路径回归不变。  
4. `storeRun()` `main.js:524` / `restoreRun()` `main.js:536` → 切片态守卫：不写 `rsb.sol.v2` / `rsb.contracts.v2`（A2 逐字节相等）。  
5. `weatherLabel()` `main.js:1192` + `updateNav()` `main.js:1447` → 读 `StormField.outlook/eta`（`storm.js:185,350`）给 `#forecast`；不改风暴轨迹。  
6. `__RSB` `main.js:2891` → 增加 dev-only `__RSB.slice`（state/forecast/pulse/beats/seek）；生产构建守卫剔除。  
7. `onGridComplete()` `main.js:1136` / `fieldService()` `main.js:766` → 切片守卫：`campaignActive=false`、不弹「全区复电」toast、键位/地图只读。  

**明确不改（0 渲染管线改动）**：src/fx/post.js（6-pass 链不动）；src/fx/particles.js；src/world/terrain.js；src/world/props.js；src/world/sky.js；src/world/environment.js；src/vehicle/physics.js；src/camera/chase.js；src/ui/garage.js；渲染器选项（main.js:51）。切片新增 draw 仅 K–01 + 扫描波 ≤2，DOM 节点 +<40，内存 +≤5%。

**切片验收（复用现有尺子）**：A1 beat 全触发（误差 ≤0.1 s）；A2 faults=0/无未捕获异常；A3 最忙机位 draw ≤1,400、tris ≤1.6 M、prog ≤80、tex ≤300；A4 Iris Xe std 1213×1319 med ≤18 ms（≥55 fps）、p90 ≤22 ms；A5 RTX 3060/5060 hi ≥60 fps、沙暴 ≥60；A6 冷/热启动相对 1.4 基线 ≤+15%；A7 JS heap ≤300 MB；A8 25 步点击 `FAILED 0` + HUD 密度 text≤5%/box≤5%/carded≤3% + 对比 ≥4.5 + 字号 ≥12 px；A9 clip-sweep 66 帧 0 超线；A10 tour 300 s PASS；A11 headless `stepPulse` 600 s ×2 逐位一致。

---

## 7. WP-09 · 3 km² 流式/渲染 spike 方案

**目标/假设**：Three.js r169 WebGL2 + Electron 45 配 m13 World Kernel 能否承载 3 km²（R=977 m）多城区世界：RTX 3060 级 GPU 1080p hi ≥60 fps、冷启 ≤10 s、进程内存 ≤2 GB、busy draw ≤1,200（设计 ≤600）、visible tris ≤1.6 M、p99 ≤22 ms、热启 ≤3 s。

**规模/来源**：XL · **25 人日**（含 3 pd 缓冲）· 来源：`docs/GDD/15-risk-gates-redteam.md:718（15–25 pd，DoD：能/不能/代价；RTX 3060 1080p hi 60 fps、冷启 ≤10 s、内存 ≤2 GB）`

**范围（in）**：
- 一次性 bench 地图：3 km²（R=977 m），3 级 LOD chunk 地形（128/256/512 m），6 个占位城区，240 栋实例化建筑，环线 + 2 条大道，24 辆实例化车流，40 个 NPC 替身，2 次沙暴过境
- 最小 kernel：ChunkManager + terrainChunks + terrainWorker + chunk 图集合批 + InstancedMesh 注册表 + SolidIndex/FloorIndex 空间哈希
- benchmark 工具：12 个固定机位 × 3 档（std/hi/ultra）× 3 台机器；钉太阳；固定 buffer；冷/热启；60 s 驾驶 p99；60 min soak
**范围（out）**：CSM / 4K 阴影；KTX2/meshopt 管线（只做可选 stub）；存档 v3 envelope；玩法/内容/音频；超出 1D 跟随模型的车流 AI。

**WBS / 排期**（2 名引擎程序 × 3 周 + 0.5 QA；22 pd 工作 + 3 pd 缓冲 = 25 pd）：

| 阶段 | 内容 | pd | 依赖 | DoD |
| --- | --- | --- | --- | --- |
| P0 | bench 工具 + 同机重录 1.4 基线 | 2 | WP-08 | cdp-kernel-bench.mjs 跑 12 机位 × 3 档；1.4 基线日志归档 |
| P1 | ChunkManager + 3 级地形 chunk + Worker + ChunkMap surfaceAt + 6 m 裙边 | 5 | P0 | 首帧只等 9 块 LOD0（131,769 verts）；≤64 chunk / ≤500k verts；__RSB.ground 8 个接缝点 ≤0.02 m |
| P2 | chunk 级图集合批 + 240 栋建筑/道具 InstancedMesh 注册表 | 4 | P1 | 12 机位最忙 draw ≤600 设计 / ≤1,200 硬上限；visible tris ≤1.6 M |
| P3 | SolidIndex / FloorIndex 空间哈希 + physics/chase/nearSolids/gapFrom 接线 | 2 | P1 | 20k 随机查询 == 暴力扫描；offline-world --selfcheck 0 差异；物理 ≤0.5 ms；tour PASS |
| P4 | bench 地图内容密度（6 城区、240 楼、24 车流、40 NPC）走 chunk manifest | 4 | P1,P2 | 3 km² 可达；每 chunk manifest 确定性；车流/NPC ≤ 6 draw |
| P5 | 测量：冷/热启、60 s 驾驶 p99、60 min soak、RSS/heap/VRAM、draw/tris/verts | 3 | P2,P3,P4 | 3 机 × 12 机位 × 3 档读数表归档 tools/logs/kernel-bench-*.log |
| P6 | 分析、成本/收益、引擎路线决策报告 | 2 | P5 | pass/fail 矩阵 + 路线 A/B/C 建议；预算常数冻结给 G2 |
| Buffer | 合并冲突 / 性能回退 / 二次测量 | 3 | — | 留 12% 缓冲 |

**硬阈值（任一不过 = 该路线判负）**：

| 指标 | 阈值 | 对应 Gate |
| --- | --- | --- |
| RTX 3060 级 1080p `hi` 帧率 | ≥60 fps（中位） | G2-4 |
| 冷启动 | ≤10 s | G2-4 |
| 进程内存 | ≤2.0 GB | G2-4 |
| 连续 soak | ≥60 min 无异常 / 无卡死 | G2-4 + G1-6 |
| 最忙机位总 draw | ≤1200（设计 ≤600） | m13 / m16 §11 |
| 可见三角 | Gate ≤1,600,000 / 绝对 ≤2,000,000 | m13 / m16 §11 |
| 常驻 chunk / 顶点 | ≤64 / ≤500,000 | m12 §6.4 / m13 |
| p99 帧 | ≤22 ms；单帧 >50 ms 的帧数为 0（除传送） | m13 |
| 热启动 | ≤3 s | m13 / m16 §11 |
| 地形接缝 | `__RSB.ground` 8 点 drawn−surface ≤0.02 m | m12 §6.1 / m13 |
| Worker 单块生成 | ≤400 ms | K2 DoD |

**判定矩阵**：

| 路线 | 条件 | 动作 |
| --- | --- | --- |
| A-green | 全部硬阈值通过 | 保留 Three.js/WebGL2 + World Kernel；G2 可进入 P3A 3 km²（或按范围选择 2AA 1.5 km²）；冻结预算常数 |
| A-yellow | 合批完成后 1–2 项指标超线 ≤1.2× | 缩世界：2.5 km² 或密度 −30%，或采用 2AA 3 城区 ≤1.5 km²（m16 §7）；P5 重跑一次 |
| B-red | 核心指标（fps 或 draw）超线 >1.2× 且 draw ≤1,200 已达成 | 评估 Three r169 WebGPURenderer 移植（25–40 pd + 视觉重验；21 处 ShaderMaterial + 9 处 onBeforeCompile 需改 TSL） |
| C-red | 核心指标超线 >1.2× 且瓶颈在 GPU 填充/逻辑，WebGPU 收益不足 | 只有立项 2–3 年全量 3A 制作才换引擎（4–8 人月）；否则停在 2AA ≤1.5 km² |

**测量协议**：3 台参考机（RTX 3060/5060 Laptop 级 `hi` 1080p；Iris Xe 级 `std` 1.6 Mpx；ultra 可选）× 12 个固定机位 × 3 档；钉太阳 el=18°、同一 buffer 尺寸、交错 3 轮（避免 `shadow_budget.js:74-80` 记录的 1,213→437 漂移）；每行日志带 GPU 字符串/频率/温度；冷启用全新 profile，热启用已加载 profile；60 s 连续驾驶采 p99 与 >50 ms 计数；60 min soak 记 RSS/heap/VRAM/异常；12 机位 census 记 draws/tris/verts/progs/tex。

**交付物**：tools/cdp-kernel-bench.mjs；spike 分支 src/world/kernel/*（不合并进 main）；tools/logs/kernel-bench-<date>.log；docs/kernel-spike.md（决策报告，3 机 × 12 机位 × 3 档表）；更新 budgets_3a.json 的 draw/tri 常数。
**风险**：接缝裂缝 / surfaceAt 不一致 → 6 m 裙边 + __RSB.ground 8 点 ≤0.02 m 闸门；Worker 卡顿 / 帧尖刺 → 每帧 ≤1 上传、≤2 ms 上传、≤4 ms 构建预算、优先级 d²−k·dot(v,dir)；图集 UV 重写破坏材质观感 → 保留 noMerge/透明白名单；12 机位 A/B 对照；benchmark 噪声（太阳漂移使 shadow draw 1,213→437）→ 钉太阳 el=18°、同 buffer、同机位、3 轮交错；参考机不可用 → P0 之前预订 3 台机器；每条日志带 GPU 字符串 + 频率。

---

## 8. 验证命令与输出摘要

工作目录：`.ultramath/smy1jjz8j/m13/`（仓库根 = `../../../`）。

```bash
cd .ultramath/smy1jjz8j/m13
python3 audit_src.py            # 生成 audit.json（静态审计，确定性）
python3 budget_model.py         # 生成 budget-golden.json（几何/预算黄金模型）
python3 verify_m13.py           # 回归+自测：重跑两生成器 --check、断言黄金数字、58 条 file:line 锚点、负向变异 6/6
python3 build_report.py --check # REPORT.md 与 JSON 一致性
```

最近一次 `verify_m13.py` 输出（落盘 `verify-output.txt`）：

```
== m13 (B1) verification ==
$ python3 audit_src.py --check -> rc=0: AUDIT_CHECK OK: audit.json reproduced byte-for-byte
$ python3 budget_model.py --check -> rc=0: BUDGET_CHECK OK: budget-golden.json reproduced byte-for-byte
PASS audit invariants (src graph / startup / render / physics / save / audio / assets / logs / docs)
PASS budget invariants (terrain / kernel simulation / draw / frame / vram / memory / load / gates / G0-a / WP-09)
PASS file:line anchors (58/58)
PASS repo unchanged (git status clean for src/public/tools/index.html/package*.json/README.md)
PASS negative tests: 6/6 mutations rejected (audit.js_lines, audit.assets.tris, budget.kernel.max_verts, budget.calib.slope, budget.gates.draw_hard, anchor.move)
RESULT: ALL PASS
```

补充：`python3 audit_src.py --check` / `python3 budget_model.py --check` 逐字节复现 JSON；`verify_m13.py` 还跑 `git status --porcelain -- src public tools index.html package.json package-lock.json README.md` 断言空输出（未改仓库）。

---

## 9. 对账、冲突与裁决

| # | 冲突/问题 | 双方数字 | 裁决 |
| --- | --- | --- | --- |
| 1 | m14 per-frame budget vs m13 60 fps 硬闸门 | m14 hi = 1,900 draw / 2.0 M tri / 60 fps；m13 硬上限 1,200 draw / 1.6 M tri | **硬门保持 1,200 draw + 1.6 M tri**（标定机 4.2–5.9 µs/draw：1,900 draw 单提交 8.0–11.2 ms ≈50–52 fps，不是 60）；m14 的 1,900/2.0 M 作为 ultra/美术愿望上限，只有 G2 12 机位实测 ≥60 fps 才成立；std 1,100 ≤1,200 直接接受。 |
| 2 | 内存 | G2-4 硬门 ≤2 GB；m14 `memory_budget_mb.hi.rss = 2200` | **G2-4 的 2,000 MB 进程 RSS 为硬门**；m14 2,200 只是设计上限；另设 JS heap ≤400 MB、VRAM ≤1.2 GB。 |
| 3 | Kernel 常驻量 | GDD 引 m13「9/12/14 → ~360k/~700k/~35」；精确模拟 p50 27/253k/497k、max 48/484k/950k | 名义值落在 p50–max 内，作为**代表性名义值**保留；硬上限 ≤64/≤500k/≤1.6 M 在 1.5–5 km² 全部通过；文档注释改为「名义 35 块 / 360k / 706k；最坏 48 块 / 484k / 950k」；**强制 LOD2 1400 m 环**。 |
| 4 | Kernel 格距 | m12 引 1.0714/2.1429/8.5714 m；精确 128/256/512 m 块 → 1.066667/2.133333/8.533333 m | 采用精确块尺寸的 120/120/60 格（顶点数 14,641/14,641/3,721 不变），比 15/14 细 0.44%，物理保真不降级；内容块 256 m 对齐不被破坏。 |
| 5 | 空间哈希候选数 | m12：32 m 格 3×3 = 10–30 枚/查询；复算 24.7–35.3 枚（70–100% 实心） | 同量级；保留 32 m + 预算 p99 ≤48 枚；WP-09 实测超线则 `CELL=24`（13.9–19.9 枚）。 |
| 6 | 旧 m13 草稿 shader 统计 | 旧稿 24 文件 / 36 处；实测 20 文件 / 30 处（21 ShaderMaterial + 9 onBeforeCompile） | 以实测为准（本报告 §1.4/§5.1）；WebGPU 迁移成本按 20 文件/30 处重估，结论不变（25–40 pd）。 |
| 7 | 文档地形段数 | VERIFICATION 4 处 250×250；代码 364 自适应 | 代码为准（133,225 verts / 228,802 tris）；GDD 引用本报告基线，旧文列为 doc drift。 |
| 8 | 可见三角上限 | m16 §11：≤1.6 M；旧 m13 草稿写硬上限 2.0 M | 口径统一：**设计 ≤1.0 M / Gate 硬 ≤1.6 M / 绝对上限 2.0 M**；Kernel 模型 max 950,400 三线全过。 |
| 9 | 高度场内存 | m12：64 块 ≈2.9 MB；复算 4.083 km² 最坏 1.94 MB（121²=58,564 B、61²=14,884 B；64 块上界 3.75 MB） | 以复算为准；2.9 MB 视为「64 块装 50 块」的中值估算，量级一致。 |
| 10 | 加载目标 | m14 streaming_budget：冷 8 s / 热 2.5 s；G2-4：冷 ≤10 s；m16/m13：热 ≤3 s | 硬门取 G2-4 冷 ≤10 s、热 ≤3 s；m14 的 8 s / 2.5 s 是设计目标（更紧，不冲突）。 |
| 11 | 地形 chunk vs m12 内容块 | m12：9×9 内容块 256 m = 77 个有效；m14：stream_cell 128 m / resident 25 cells；m13 地形常驻 ≤64 块 | **两层分离计账**：地形层 = m13 KERNEL（128/256/512 LOD，常驻 27–48 块 ≤64）；内容层 = m12 256 m 内容块（77 块，5×5=25 激活）；渲染资产按内容块 manifest 挂到地形 chunk 上。不得把 25 与 48 混为同一预算。 |
| 12 | GDD README 的 m13 状态 | 「m13 运行结束无报告（abandoned），唯一缺失章节」 | 本轮 B1 补齐：本报告 + audit.json + budget-golden.json + verify_m13.py（rc=0）可直接并入 `docs/GDD/` 作为技术章；README §6 的 m13 状态与 §1 目录需由协调者更新（本成员不改仓库）。 |
| 13 | B7（m15）复核：2AA 缩尺 3.02 km² 几何不成立 | m12 §9 R1 缩尺（R_PETAL 560、C3 820、face 980）→ π·980²=3.0172 km²，但 C2=380 穿入六瓣 40 m、5 座外环地标越出 face 980；m16 P2AA 要求 3 城区 ≤1.5 km² | **采纳 B7 裁决**：1.0 P2AA = face ≤690.99 m（1.5 km²）；4.083 km² 归 G2+WP-09 之后；3 km² spike 用修复版 face=980（C2=310、C3=820、外环地标 r=940/910/945/900/945）→ 3.017 km²。本文 Kernel 模拟的 1.5 / 3.02 两档半径（691 / 980.4 m）正好覆盖这两个方案，数值不变。 |

---

## 10. 未验证项与风险

**未验证（诚实记账）**
1. 本机无 node / Chromium / Electron：**没有重新跑浏览器**；所有 fps/draw/启动耗时来自仓库日志与注释中的实测记录（标定：`src/config.js:11-18`、`shadow_budget.js:1-80`；tour census：`tools/logs/*.log` 428 条；启动：`docs/VERIFICATION.md:176`；RTX 5060 130/151/75/165 fps：`docs/Afterglow-release.md:54`）。
2. Kernel 常驻量是几何模型（64 m 采样 × 五档半径的确定性模拟），**不是运行时实测**；Worker 单块生成 ≤400 ms、上传 ≤2 ms、接缝 ≤0.02 m、CSM 成本、atlas UV 重写后的画面一致性都要 WP-09 实测。
3. m14 的 1.0 资产/显存（231 条 / 161 MB KTX2 / 192 MB 盘）为美术预算，未生成；本文只做预算对账。
4. 文档里的 `bootMs 10,042 ms` 是 SwiftShader 软渲染数字（不是真机 GPU）；引用时必须带此注记。
5. Electron Chromium 156.0.8078.48 / Node 24.22.0 / V8 15.6 来自 Electron 官方 releases 页面（v45.0.0；本仓锁 45.2.1 同 major）；three WebGPURenderer 限制来自 three.js 官方手册（已核对）。

**风险登记（P0 = 会让 1.0 失败）**

| # | 风险 | 证据 | 缓解 | 检查点 |
| --- | --- | --- | --- | --- |
| R1 P0 | Draw 提交撞墙：4 km² 沿用全岛合并 → 3–4 万 draw → 138–231 ms 提交 | 标定 2,265→47.1 fps；`props.js:3462 mergeInto(G,true)`；§2.2 外推 | chunk 级图集合批 + InstancedMesh（§3.3） | G1/WP-09：12 机位总 draw ≤600；>1,200 即红 |
| R2 P0 | 地形/启动卡死：均匀 4 km² = 356 万顶点 / 285 MB；当前 179,146 次 heightAt 已冷启 10 s | `terrain.js:838-996`；§2.1 表 | Worker 分块 3 级 LOD；首帧只等 9 块 LOD0 | G1/WP-09：热 ≤3 s / 冷 ≤10 s |
| R3 P0 | 阴影：单级 120 m → 150 m 外无影；CSM +300–500 draw | `environment.js:45`；`shadow_budget.js:44-52` | M1 2 级 CSM A/B；备选接触阴影贴花 | CSM 开总 draw ≤1,200 才保留 |
| R4 P0 | 资产膨胀：81.81 MB 里 40.3 MB 是 PNG/JPEG；无 KTX2 | 本审计 §1.8；`VERIFICATION.md:251` | KTX2 BC7（64.2 MB 估算）+ meshopt + 图集 + 流式 | G3：`dist` ≤600 MB |
| R5 P1 | 低端机驱动差异：Radeon 610M hi 22–27 fps | `VERIFICATION.md:225-230`；`main.js:291-300 autoDetect` | 三档 + `deck` 档；`std` 在 610M 补测 | G0/G3：std ≥55 fps 或降 maxPixels |
| R6 P1 | 物理 O(N)：1.56 万盘 × 3 pass × 6 子步 → 39 万次/帧 | §2.4 表；`physics.js:67-78,247-300` | K4 空间哈希；≤0.5 ms/帧 | WP-09：20k 点单测 + soak |
| R7 P1 | `main.js` 5,185 行巨石；并行合并冲突 | §1.1；`update` 599 行 | K6 抽 `src/sim/*`；新功能只进新文件 + SLICE 数据 | G1：main.js ≤3,500 行 |
| R8 P1 | 存档：`version!==2` 直接清档；14 键无统一迁移；残影 3,600 点/圈 | `expedition.js:24`；§1.6 | v3 envelope + 迁移 + 往返测试；切片独立键 | G1：v2→v3 迁移矩阵过 |
| R9 P1 | 尺子漂移：太阳移动让 shadow draw 1,213→437 | `shadow_budget.js:74-80` | 钉太阳 el=18°、同 buffer、同机位、3 轮交错；日志带环境行 | 每次 gate 复核 |
| R10 P2 | 619 个未加载/未用资产 + 第二 WebGL 上下文（garage.js:23） | §1.8；`ui/garage.js:23` | 删 10 个未加载根 GLB 或回收 1.0；Rig 预览复用主 renderer 离屏 RT | G2 前清理 |

---

## 附录 A · file:line 证据索引（`verify_m13.py` 断言 58 条锚点）

| 事实 | 出处 |
| --- | --- |
| 画质档/标定注释 | `src/config.js:11-24` |
| 圆盘/边环常量 246/260/240、ZONES 12 区、START、TERRAIN | `src/config.js:33,42-52,54-75,77` |
| 自适应格 `groundCoord/groundIndex` | `src/world/outerTerrain.js:8-14` |
| 地形 PlaneGeometry、裁 r>282、survey/regrade | `src/world/terrain.js:844,856,872,991` |
| 碎石 InstancedMesh + 47 m 瓦片 + 45 m LOD（唯一 THREE.LOD） | `src/world/terrain.js:1404,1408,1524,1528` |
| `surfaceAt` 烘焙网格插值 / `heightAt` | `src/world/height.js:724` |
| 渲染器选项（antialias:false, preserveDrawingBuffer:true） | `src/main.js:51` |
| boot 19 阶段 / 7 个 setBar 进度点 | `src/main.js:303-386` |
| storeRun / restoreRun | `src/main.js:524,536` |
| beginTrial / updatePatrol | `src/main.js:609,690` |
| updateGrid / onGridComplete / weatherLabel / updateNav | `src/main.js:995,1136,1192,1447` |
| gapFrom / nearSolids（全表 filter） | `src/main.js:1725,1828` |
| update(dt) 599 行 | `src/main.js:2090-2688` |
| 4 Hz HUD 节流 / tick / dt 钳 / 降档 / 主 render / setAnimationLoop / __RSB | `src/main.js:2669,2692,2701,2728-2743,2745,2867,2891` |
| 风暴相位机 / arm / outlook / advance / eta | `src/world/storm.js:95,185,226,350` |
| 物理 120 Hz、最多 8 子步、platformAt、3 遍碰撞 | `src/vehicle/physics.js:23,67-78,186,247-249` |
| 相机避让全盘扫描 | `src/camera/chase.js:40,45` |
| 阴影相机 ±60 m / shadow map / CubeCamera PMREM | `src/world/environment.js:45,222-236` |
| 阴影预算判据与 47.1/53.4/62.6 标定 | `src/world/shadow_budget.js:44`（含 1-80 注释） |
| 后处理 6 pass + HalfFloat RT | `src/fx/post.js:134,138,140,154,166,168,172,174` |
| 全局合并 `mergeInto(G, true)` / 合并实现 | `src/world/props.js:3462` / `src/world/merge.js:14` |
| HERO/CC0/KENNEY 资产清单（41 loaded 推导） | `src/world/props.js:109-124` |
| loadModel / doubleSided 白名单 / 重定心 | `src/world/assets.js:109,304` |
| 存档 v2 版本检查 / saveGame | `src/expedition.js:24,29` |
| 音频主链 / 分析器 / cue / radio / setMuted | `src/audio/audio.js:67-91,481,503,526` |
| 车库第二 WebGLRenderer | `src/ui/garage.js:23` |
| 交付/救援/包裹接口（切片复用点） | `src/deliveries.js:30`；`src/frontier.js:39,49` |
| m12 引用 m13 的 KERNEL 数字 | `docs/GDD/06-world-map.md:340,345,385-393` |
| m16 引用 m13 终稿与 World Kernel 阈值 | `docs/GDD/15-risk-gates-redteam.md:832`；WP-09 在 `:718` |
| m14 每帧/内存预算（冲突源） | `docs/GDD-refs/m14/budgets_3a.json` |
| G0-8 / G2-4 硬门 | `docs/GDD/GATES.md`（G0-8；G2-4 第 41 行） |
| 文档漂移 250×250 四处 | `docs/VERIFICATION.md:137,176,254,285` |

## 附录 B · 公式与常数

```
地形：verts = (seg+1)² = 133,225；tris = 2 × 保留四边形 = 228,802；GPU = verts×56 + tris×12 B（分块后可 Uint16×3 = 6 B/tri）
均匀：verts = (√(A·1e6)/1.0714286 + 1)²；tris = 2(√(A·1e6)/1.0714286)²
Kernel：LOD0 128 m/120 格/1.066667 m/121²=14,641 v/28,800 t；LOD1 256 m/120 格/2.133333 m/121²；LOD2 512 m/60 格/8.533333 m/61²=3,721 v/7,200 t；环 192/448/1400 m
Draw：t_submit ≈ N_draw × 5 µs（实测 4.23–5.84，LSQ 4.92，r²=0.9914）；60 fps 预算 16.67 ms：600 draw=3.0 ms 提交；1,200 draw=6.0 ms 上限
阴影：120 m 正交；纹素 = 120/mapsize（1024→11.72 cm，2048→5.86 cm，4096→2.93 cm）
物理：h=1/120 s；每帧子步 = min(floor(clamped_dt/h), 8)；每子步 3×N 碰撞 + 1×N 平台；每帧 +N 相机
存档：单档 ≤32 KB（切片 ≤8 KB）；写频 = 事件驱动 + 每 4 s；残影 10 Hz，≤600 s → Int16 量化 ≈24 KB/圈
RT 显存 ≈ 2·P·8 + 2·P·4 + 0.25·P·8 + 0.333·P·8 + shadow²·4 + 0.79 + 2.1 MB（P=帧缓冲像素）
```

## 附录 C · 交付物清单（本目录）

| 文件 | 内容 |
| --- | --- |
| `REPORT.md` | 本报告（技术架构与性能预算 · 补齐 m13） |
| `audit_src.py` → `audit.json` | 静态审计：版本/行数/依赖图/孤儿/启动/render loop/物理/存档/音频/GLB 普查/日志 census/GDD 引用命中 |
| `budget_model.py` → `budget-golden.json` | 地形曲线、Kernel 精确模拟、draw/帧时间/VRAM/内存/加载/碰撞预算、Gate、G0-a 改动集、WP-09 计划 |
| `verify_m13.py` → `verify-output.txt` | 可复跑回归 + 黄金断言 + 58 条 file:line 锚点 + 6 个负向变异 + 仓库未改检查（rc=0） |
| `build_report.py` | 从 JSON 渲染 REPORT.md（`--check` 验证一致） |
| `MANIFEST.json` | 产物 sha256 / 字节数清单 |

