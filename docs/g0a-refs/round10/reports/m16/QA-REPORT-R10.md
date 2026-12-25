# QA-REPORT-R10 · m16 真机 QA 基线与门禁工具（R9 树 faf9383）

> 产物全部在 `.ultramath/smy30sq63/m16/`：`scripts/static_scan.mjs`、`scripts/qa10.mjs`、
> `scripts/qa_stats.py`、`scripts/rgba2png.py`（`out/` 下为逐字节副本，`scripts/sync_out.mjs` 同步）、
> `audits/static_scan_r9.json`、`audits/qa_r10_base.json`、`audits/qa_r10_base.log`、
> `previews/r9base_*.png`（7 张 1280×720）、`out/selftest.mjs`。
> 本报告所有数字均来自这两份 audit JSON 与对应 PNG（`qa_stats.py` 可逐张复算）。

## 1. 工具

### 1.1 `scripts/static_scan.mjs`（静态资源 / 404 门禁）

纯 Node（无依赖、无时间戳、数组全排序 → 两次运行输出逐字节相同），回答一个问题：**游戏点名的每个资源是否
都能按 vite 规则（repo 根优先，`public/` 兜底；`assets -> public/assets` 软链）落到真实文件，并在
`tools/serve.py` 下返回 200？**

| 采集项 | 说明 |
|---|---|
| `indexHtml` | `<link href>` / `<script src>` / `srcset` / 内联 `url(...)` / `<script type="importmap">`（`three` → `vendor/three/build/three.module.js`；`three/addons/` → `vendor/three/examples/jsm/` 前缀目录存在性） |
| `css` | `src/**/*.css` 的 `url(...)` 与 `@import`，相对 CSS 文件 URL 解析（`fonts/*.woff2` → `/src/fonts/...`；`url('/afterglow.png')` → root 无 → public 兜底） |
| `jsImports` | 静态 `import/export ... from` + 字面量 `import()`；相对说明符按模块 URL 解析，裸说明符走 importmap |
| `jsLiterals` | 运行时字面量资源路径（`fetch` / `new Audio` / `.src` 等；要求含 `/` 且带资源扩展名；import 说明符区间已剔除） |
| `templates` | 模板字符串 + 字符串拼接动态资源：自动从**标识符域**展开（`loadModel` 名单、SFX 音效表、`track()` 曲目名、`build('music'|'effects')` 飞行分段、同文件 const 字符串数组），逐个展开检查存在性；域缺失记 `unresolved` |
| `loadModel` | `loadModel()/loader()` 名单：字面量、三元 `truck?'sol_truck':'sol_rover'`、对象属性 `spec.asset`（frontierPlan `LANDMARKS`）、`for..of` 与 `.map()` 包裹的数组（`const entries = [...HERO, ...CC0, ...KENNEY.map(K)]`，`K = n => \`kenney/space/${n}\``，`MEGACITY_ASSETS`），逐项解析 `assets/<name>.glb` |
| `publicFiles` | `public/` 全文件（187）按 vite URL `/rel` 逐项解析 + `sha256_16` + 是否被任何引用/展开命中（unreferenced GLB 仅作 info，不判失败） |
| `http` | 默认开：对 270 个唯一 URL（public 全文件 + 所有已解析引用）发 HTTP HEAD/GET 到 `127.0.0.1:5173`（不可达则自起 `tools/serve.py` 空闲端口），非 200 → `http.bad` |
| `network`（`--net`） | 可选：`chrome-headless-shell` 冷启动 `index.html` → 点“开始行动” → 等 8 s，抓 `Network.responseReceived` / `loadingFailed`，≥400 或失败即 `bad/failed`；结束后 kill 进程组 |

退出码：`0` 干净；`1` 有缺失/非 200/网络失败；`2` 用法或服务错误。`--no-http` 可离线跑（约 0.7 s）。
`--out=` 相对 `$OUT`。还支持 `--repo=` `--src=` `--public=` `--http-url=` `--no-serve` `--net-wait=` `--net-timeout=` `--net-no-start` `--chrome=` `--quiet`。

### 1.2 `scripts/qa10.mjs`（真机 QA，qa9 的超集）

单个 `chrome-headless-shell 159` + SwiftShader WebGL2（1280×720，auto→std），单进程组、锁文件
`audits/.qa10.chrome.lock`（同时只允许 1 个 Chrome），CDP 驱动；复用/自起 `tools/serve.py`。
冷启动记录 console error / pageerror / 每条 Network ≥400；点“开始行动”后在**活的 rAF 循环**上采样 fps，
再 `renderer.setAnimationLoop(null)` 冻结，逐镜头 `setDay/warp/photo/photoPose/(show|bolt|storm) →
N×shootFrame(dt) → 探针 → gl.readPixels 分带截图 → rgba2png → qa_stats.py`。

相对 qa9 的新增：
- **镜头**：`show_hub`（`nightShow.trigger()` 后用 update-only `__RSB.frame(1/30)` 推进 6 s，再渲染捕获）、
  `bolt_start`（`thunder.trigger(1)` 后 2 ms 步进自适应找峰值，渲染帧落在主击峰值≈0.67）、
  `night_site_n/s/e/w`（`--with-sites`，六视点 R10 验收口径）。
- `--all` 顺序：`night_start [,night_hub] [,night_site_*] day_start dusk_start bolt_start show_hub storm_start`
  （`--no-show` / `--no-bolt` 可裁掉；风暴镜头始终最后，避免残雾污染 show/bolt）。
- **fps 采样**：冻结前 4×1 s 读 `state.fps` → `boot.fpsSamples`；每镜头另记 `msPerFrame` / `fpsEquiv`。
- **断言**（R9 树 100 pass / 0 fail / 7 skip；R10 集成后骨架自动激活）：
  - show：`show-trigger@show_hub`、`show-uShow@show_hub`、`show-cues@show_hub`；
  - bolt：`bolt-trigger@bolt_start`、`bolt-flash@bolt_start`（env.flash 与 sky.uFlash 同步）、
    `bolt-visible@bolt_start`（同机位亮度提升）；
  - beams：`beams-handle` / `beams-budget` / `beams-show@show_hub` / `beams-day-off@day_start`；
  - R10 契约超集骨架：`r10-show-program@show_hub`（m5 state.program/pre）、`r10-wet-setShow`（m2）、
    `r10-thunder-near@bolt_start`（m3 近景云闪/云地闪）、`r10-megacity-crown`（m10 stats.crown）、
    `r10-contract-env-tune` / `r10-contract-sky-uniforms` / `r10-contract-post-uniforms` / `r10-superset-extras`。
  - R9 旧断言全部保留；`uFlash-range` 上界由 qa9 的 0.36 改为雷暴契约的 `[0, 1]`（旧上界只因从未在闪
    电峰值帧抓图；`bolt_start` 在峰值 0.67 抓图，0.36 会误报）。`network-clean` 不再把 `/afterglow.png`
    404 当 known（R9 faf9383 已修 `serve.py` 挂载 `public/`，任何 4xx 现在都是 fail）。
- **`r10_eval`**（仅信息，不影响退出码）：由 PNG 统计直接评估 R10 数值目标（六视点 median≤50 / 均值≤46 /
  clip<1.2% / T/B≤1.15 / B/R≤2.1 / hbar≤3.5% / 条厚≤10 px / 暴风 median≥38），缺镜头记 `pending`。
- `qa_stats.py` 增量字段（旧键全保留）：`bar_thick_px`（连续亮条行最长游程 = 条厚 px）、`bar_runs`、
  `mean_r/g/b`、`br_ratio = mean_b/mean_r`、`tb_ratio = band_top/band_bottom`。

## 2. R9 树实测（HEAD `faf9383`，工作区干净）

### 2.1 `static_scan.mjs --net --net-wait=8000 --out=audits/static_scan_r9.json`

```
[static_scan] OK — refs=279 ok=279 missing=0 | public=187 files (160 glb: 76 referenced, 84 pack/unreferenced)
  | roster=76 (missing 0) | templates=4 expansions=84 unresolved=0 | http=270/270 ok, bad 0 | net=410 req, bad=0
```

| 项 | 数值 |
|---|---|
| 总引用 | 279 全部命中（html-attr 4 / importmap 1 / css-url 7 / js-import 182 / js-import-dynamic 1 / template 84） |
| ES import | 182 相对 + 60 裸（`three` 46 处、`three/addons/*` 等）全部解析成功 |
| 模板动态资源 | 4 条 / 84 展开全部存在：`./assets/${name}.glb`（loadModel 名单 76）、`./assets/audio/sol-${name}.ogg`（explore/race）、`./assets/audio/${file}.ogg`（SFX 4）、`./audio/flight-${part}.ogg`（music/effects） |
| `loadModel` 名单 | **76** 个唯一名字，76/76 落在 `public/assets/*.glb`（props 53 = HERO 33 + CC0 3 + KENNEY.map 17；megacity 18；outposts/terrain/patrol/drone/rover/frontier 7） |
| `public/` | 187 文件 / 96,930,294 B（.glb 160、.ogg 21、.png 1、.txt 5）；被引用 85（76 GLB + 8 音频 + afterglow.png）；未引用 102（kenney 包 74 GLB + 10 个旧 GLB + 18 杂项/许可/未用音效）；无 root/public 遮蔽冲突 |
| HTTP（serve.py 5173） | **270/270 → 200，bad 0**（187 public URL + 83 个 root 引用 URL） |
| Chrome Network（`--net`） | 冷启动+开始行动 410 个请求：`/src` 82、`/assets` 82、`/vendor` 16、`/index.html` 1、`/afterglow.png` 1、`blob:` 228；**bad 0 / failed 0**；`state={started:true, quality:"std", faults:0}` |

→ **R9 基线 404 = 0**（静态路径解析 + HTTP 270 条 + 运行时 Network 410 条三层一致；`/afterglow.png` 现为 200）。

### 2.2 `qa10.mjs --all --with-hub --tag=r9base_ --json-out=audits/qa_r10_base.json`

```
[qa10] PASS — pass=100 fail=0 skip=7 warn=0 | r9=true | 374680ms
```

- 启动：menu 8.38 s + start 4.31 s = **12.70 s**（限 60 s；`state.bootMs=12474`），quality=**std**，
  `pageErrors=0`、`console.error=0`、`netFailures=0`、`state.faults=0`、`update-faults=0`。
- fps 采样（冻结前 4×1 s）：`[25.45, 25.45, 25.45, 25.45]`，mean 25.45（SwiftShader 软件渲染、本轮与
  m13/m14 Chrome 竞争 4 核；另一轮竞争更重时为 `[22.19, 7.04, 7.04, 7.04]` → fps 只作相对信号）。
- 每镜头 msPerFrame（update+render，不含 readPixels）：night_start 3788 ms/frame（首帧夜间着色器编译），
  其余 20–153 ms/frame；readPixels 分带截图 14–118 s（竞争敏感）。
- 7 张 `previews/r9base_*.png`（1280×720，sha256_16 与 JSON 一致）：

| 镜头 | lum mean | median | clip% | dark% | T/B | B/R | hbar% (行/厚px) | 备注 |
|---|---|---|---|---|---|---|---|---|
| `r9base_night_start` | 60.69 | **49.48** | 0.504 | 0.054 | 1.612 | 2.411 | 0.144 (5r/3px) | R9 报告 48.8 |
| `r9base_night_hub` | 42.58 | **33.04** | 0.130 | 6.804 | 1.770 | 2.374 | 0 (0r/0px) | R9 报告 32.0 |
| `r9base_day_start` | 126.18 | **132.16** | 0.459 | 0.198 | 0.948 | 0.679 | 4.350 (112r/102px) | 昼不变（R9 131.1） |
| `r9base_dusk_start` | 77.93 | **63.23** | 0.470 | 0.030 | 1.672 | 0.882 | 2.002 (57r/40px) | 暮不变（R9 62.4） |
| `r9base_bolt_start` | 70.85 | **60.76** | 0.464 | 0.000 | 1.488 | 1.927 | 0.147 (5r/4px) | 雷电峰值帧，见下 |
| `r9base_show_hub` | 42.32 | **31.46** | 0.162 | 7.863 | 2.030 | 2.162 | 0 (0r/0px) | 演出 t≈6.35 s，uShow=0.673 |
| `r9base_storm_start` | 36.88 | **33.23** | 0.000 | 1.840 | 0.827 | 1.029 | 0 (0r/0px) | stormF=0.903，R9 报告 30.6 |

（日/暮的 hbar 条厚 102/40 px 是白日天际线亮带，R10 的 ≤10 px 验收只针对夜景 hbar。）

**show / bolt 断言实测（R9 树即通过）**
- `show-trigger@show_hub`：`trigger()→true`，6 s 推进后 `t=6.000, active=true, phase=1, level=0.604`；
  `show-uShow@show_hub`：捕获帧 `sky.uShow=0.6732 == state.level`（t=6.35 s，R9 的 MAGENTA 段）；
  `show-cues@show_hub`：`shows=1 triggered=1 cues=1 cuesStart=1 cuesPeak=0 cuesEnd=0`。
- `bolt-trigger@bolt_start`：自适应扫描 7 步（age 0.014 s）峰值 `0.7866`；`strikes=1 ribbons=5 activeDraws=1 tris=176`；
  `bolt-flash@bolt_start`：捕获帧 `env.flash = sky.uFlash = counts.flash = 0.6703`（完全同步，∈[0,1]）；
  `bolt-visible@bolt_start`：同一 START 机位 lum mean 59.98→70.85（×1.165）、dark 0.075%→0.000% → R9 的
  `sky.uFlash` 天穹闪在 photo 机位确实可见（亮度层面）；闪电本体 ribbon 仍只在 r 900–1500 m 高空（R10 m3
  近景云闪是后续升级项，见 skip 列表）。
- 7 个 skip 全部是 **R10 才有的面**（R9 树自动跳过、R10 集成后自动激活）：`r10-show-program@show_hub`、
  `r10-wet-setShow`、`r10-thunder-near@bolt_start`、`beams-handle`、`beams-budget`、
  `r10-megacity-crown`、`r10-superset-extras`。
- R9 契约：`r9-core-markers 9/9`、`r9-handle-markers 5/5`、`r9-env-tune`（`{nightHemi:1,nightAmb:1,fillScale:1,
  fogScale:0.977,fogColorMul:0.85}`）、`env.state 15 键`、`r9-sky-uniforms 10/10`（`uGlowW=0.85`）、
  `r9-post-uniforms`（final uniform 35 键）、`r9-life-show`/`r9-holo-show`、`r9-megacity-show`
  （showMounts=21 anchors=65）、`r9-weather-budget 4 draws/4164 tris`、`r9-wet-ground-budget 1 draw/4608 tris`、
  昼 `day-rain-off` / `day-no-thunder` / `day-no-show`、暮 `duskF=0.9997`、暴风 `stormF=0.903`。
- `r10_eval`（基线，仅信息）：`storm-median>=38` = **fail（33.23）**——R9 痛点②；六视点/`T/B≤1.15`/`B/R≤2.1`
  在只拍 start+hub 时 `pending`（`T/B` 1.612 / 1.770、B/R 2.411 / 2.374 全部超 R10 目标，符合 R9 报告）；
  `clip<1.2%(all shots)` = pass。

## 3. R10 集成后的复验用法

```bash
# 1) 静态门禁（0 缺失 / 0 非 200 / 可选运行时抓包）
.scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/static_scan.mjs \
    --net --net-wait=8000 --out=audits/static_scan_r10.json
# 2) 真机 QA（R10 树：show/crown/thunder-v2/beams 断言自动激活，--with-sites 补齐六视点）
.scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/qa10.mjs --all --with-hub --with-sites \
    --tag=r10_ --json-out=audits/qa_r10.json
# 3) 成员自检（无需 Chrome，~3 s）
.scratch/node/bin/node .ultramath/smy30sq63/m16/out/selftest.mjs
```

R10 树预期变化：`static_scan` 的 `loadModel` 名单自动吸收 `mega_sky_crown`（若 m10 写入
`MEGACITY_ASSETS`，则 roster 76→77、public 187→188；缺 GLB 会 fail——集成时必须把 m12 的 GLB 放进
`public/assets/`）；qa10 中 `beams-*` / `r10-show-program` / `r10-wet-setShow` / `r10-thunder-near` /
`r10-megacity-crown` / `r10-superset-extras` 从 skip 变 pass（或 fail 直接指出缺口）；`r10_eval` 在 11 张
（7 + 4 站点）下给出六视点全量判定。

## 4. 限制与坑

- SwiftShader 软件渲染 + 4 核共享（m13/m14 同时跑 Chrome 时）：单张 readPixels 分带截图 14–118 s，
  整轮 7 镜头 6–9 分钟；fps 数字只做相对比较，不代表真机 GPU。
- `--all` 把 `bolt_start` / `show_hub` 排在 `day_start/dusk_start` 之后、`storm_start` 之前：
  保证 `day-no-show` 不被同轮 show 污染、风暴残雾不污染 show/bolt；`--shots=` 自定义顺序时需自行保证。
- `show_hub` 的 6 s 推进走 update-only `frame(1/30)`（不渲染），避免 SwiftShader 渲染 180 帧；
  `--pin-time=2.0` 默认钉住 `sky.uTime` 保证确定性。
- `static_scan` 的“未引用 public 文件”只是 info（`kenney/` 包整包 vendored、若干旧 GLB/许可/未用音效）；
  门禁只对**被引用却缺文件 / 非 200 / 运行时 ≥400** 报错。
- `--net` 里 228 个 `blob:` 请求是页面自己 `URL.createObjectURL` 的图标/blob（status 200），归入
  `byPrefix["blob:"]`，不参与 404 判定。
- `--net` 的点击开始/菜单就绪各给 `--net-timeout`（默认 180 s）预算，并把 `readyInfo` / `startInfo`
  （`reload`、`__BOOT_ERR`）与 `exceptions` / `consoleErrors` 写进 JSON。**踩过的坑**：最初 `--net` 的就绪
  判据只看 `#start-btn` 的 `offsetParent !== null`，在首帧样式表尚未生效（`.hidden` 未应用）时会提前返回
  `ready`（彼时 `__RSB` 还不存在、onclick 未接线），点击落空 → 轮询 180 s 仍 `started=false`；现已与 qa10
  对齐为 `__RSB && state && btn && onclick && !started`，并把 `readyInfo/startInfo/exceptions/consoleErrors`
  落进 JSON 便于取证。修复后 10–16 s 完成起点流程（410 请求 / 0 bad / 0 exception）。
- `qa10.mjs` 在基线跑完后做了两处**仅影响 R10 形状**的探针增强（`show_beams` 的 `uniforms` 是
  `[U]` 数组、调用其 `probe()` 取 uniforms 快照；`beams-day-off` 增看 `counts.activeDraws`）。
  R9 树上 `__RSB.showBeams` 不存在、beams 分支仍是 skip，因此交付版脚本在 R9 树上的断言结果与
  `qa_r10_base.json` 一致（100/0/7/0），只是若重跑可能多出 handle 的 `uniforms` 字段。
- 未做：真机 GPU 帧率、音效试听（headless `--mute-audio`，AudioContext 仅记录 autoplay 警告），
  及 hi 画质档真机截图（qa10 在 SwiftShader 下 auto→std；hi 预算由 m10 的 GLB 探针与 m15 校验）。
