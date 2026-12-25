# m16 · R10 真机 QA + 静态 404 门禁（smy30sq63）

## 交付物（均在 `.ultramath/smy30sq63/m16/`）

| 文件 | 说明 |
|---|---|
| `scripts/static_scan.mjs`（=`out/static_scan.mjs`） | 静态资源 / 404 门禁：index.html / CSS / JS 字面量与 ES import、`loadModel` 名单、模板/拼接动态资源（按标识符域展开）、`public/` 全文件 vite URL、HTTP 200 校验、可选 Chrome Network 抓包；确定性 JSON；有缺失或非 200 则 exit 1 |
| `scripts/qa10.mjs`（=`out/qa10.mjs`） | 真机 QA（qa9 超集）：冷启动 + 夜/昼/暮/暴风 + show/bolt + 可选六视点 `--with-sites`；show/bolt/beams 断言 + R10 契约超集骨架（R9 树自动 skip）；fps 采样；`r10_eval` 目标评估 |
| `scripts/qa_stats.py`（=`out/qa_stats.py`） | PIL 统计，新增 `tb_ratio` / `br_ratio` / `bar_thick_px` / `bar_runs` / `mean_r,g,b`（旧键不变） |
| `scripts/rgba2png.py`（=`out/rgba2png.py`） | readPixels RGBA → 直立 PNG |
| `scripts/sync_out.mjs` | `scripts/*` → `out/*` 逐字节同步并校验 sha256 |
| `out/selftest.mjs` | 自检（无 Chrome/无服务，~3 s）：工具语法、static_scan 两次运行逐字节一致、R9 两份 audit 的结构/数字、7 张 preview 的 1280×720 + sha256_16 + 统计复算、show/bolt 断言、R10 骨架 skip 状态、源码标记 |
| `audits/static_scan_r9.json` | R9 树（faf9383）静态+HTTP+Chrome Network 抓包结果 |
| `audits/qa_r10_base.json` + `.log` | R9 树 `qa10 --all --with-hub --tag=r9base_` 完整记录（7 镜头、断言、探针、统计） |
| `previews/r9base_{night_start,night_hub,day_start,dusk_start,bolt_start,show_hub,storm_start}.png` | 7 张 1280×720 std 真机基线图 |
| `QA-REPORT-R10.md` | 基线数据、断言明细、404=0 证据、fps 采样、R10 复验用法与坑 |
| `REPORT.md` | 本文件 |

> 铁律：仅写 `.ultramath/smy30sq63/m16/`；未改 `src/ public/ docs/ tools/ index.html`、未改他人目录；
> 未 git；Chrome 用 `.scratch/chrome/chrome-headless-shell`（同时 1 个，进程组 kill，`--mute-audio`），
> 未触碰 `.scratch/chrome/*`。

## 方法

1. **静态门禁** `static_scan.mjs`（Node 24，无依赖）：
   - `stripComments` 轻量词法（字符串/模板/正则/注释）保留行号；模板与拼接单独提取并收集 `${expr}`；
   - 解析 `const X = [...]` 数组（含 `...SPREAD`、`...KENNEY.map(K)`、模板箭头 `K = n => \`kenney/space/${n}\``）；
   - `loadModel()/loader()` 调用点：字面量 / 三元 / `spec.asset` 对象属性 / `for..of` 与 `.map()` 的数组接收者；
   - 模板占位符按语义定域：`.glb`→loadModel 名单；`sol-*.ogg`→`track()` 曲目；`flight-*.ogg`→`build()` 分段；
     `assets/audio/*.ogg`→`SFX` 表；兜底同文件 const 数组；
   - 解析规则复刻 vite：repo 根优先，`public/` 兜底（`assets -> public/assets` 软链按 realpath 归并）；
   - HTTP：对 270 个唯一 URL 发 HEAD/GET；`--net`：chrome-headless-shell 冷启动→点击开始→等 8 s 抓 Network。
2. **真机 QA** `qa10.mjs`：在 qa9 的 `chrome-headless-shell + CDP + readPixels 分带截图` 框架上增加
   `show_hub`（trigger + update-only 6 s 推进）、`bolt_start`（trigger + 2 ms 步进自适应峰值扫描）、
   `night_site_n/s/e/w`（`--with-sites`）、fps 采样、show/bolt/beams 断言与 R10 骨架、`r10_eval`。
   `--all` 顺序 `night_start [night_hub] [sites] day_start dusk_start bolt_start show_hub storm_start`。
3. **自检** `out/selftest.mjs`：只读产物 + 重跑静态扫描两次比对字节 + `python3 qa_stats.py` 复算一张 PNG。

## 实测（R9 树 faf9383，1280×720 std，SwiftShader）

- `static_scan_r9.json`：**OK** — 引用 279/279 命中、缺失 0；`public/` 187 文件（160 GLB，76 被引用）全部
  按 vite URL 解析；`loadModel` 名单 76/76；4 个动态模板 84 个展开全部存在；HTTP **270/270 = 200**；
  Chrome Network **410 请求 / 0 bad / 0 failed** → **404 = 0**（静态+HTTP+运行时三层）。
- `qa_r10_base.json`：**PASS — pass=100 fail=0 skip=7 warn=0**（r9=true）；启动 menu 8.38 s + start 4.31 s
  = 12.70 s；pageErrors 0、console.error 0、netFailures 0、faults 0；fps 采样（冻结前 4×1 s）
  `[25.45×4]`（本机 SwiftShader 竞争环境，仅作相对信号）；7 张 `r9base_*.png` 1280×720。
- 基线数字（median / clip% / T-B / B-R / hbar%）：
  night_start 49.48 / 0.504 / 1.612 / 2.411 / 0.144%(3 px)；night_hub 33.04 / 0.130 / 1.770 / 2.374 / 0%；
  day_start 132.16 / 0.459；dusk_start 63.23 / 0.470；bolt_start 60.76 / 0.464（峰值帧 env.flash=sky.uFlash=0.6703，
  同机位 lum mean 59.98→70.85 ×1.165）；show_hub 31.46 / 0.162（t=6.35 s，sky.uShow=0.6732，cues 1/0/0）；
  storm_start 33.23 / 0.000（stormF=0.903）。
- `r10_eval`（仅信息）：`storm-median>=38` = fail（33.23，R9 痛点②）；六视点/T-B/B-R 因缺 site 镜头 pending
  （已拍的 start/hub 仍超 R10 目标，符合 R9 遗留）；`clip<1.2%(all)` pass。
- 7 个 skip 都是 R10 才有的面（R9 树按设计跳过）：`r10-show-program@show_hub`、`r10-wet-setShow`、
  `r10-thunder-near@bolt_start`、`beams-handle`、`beams-budget`、`r10-megacity-crown`、`r10-superset-extras`。
  在 R10 集成树上这些会自动激活为 pass/fail；`beams-*` 认 `__RSB.showBeams`（getter/handle）优先，其次
  动态 import `src/fx/show_beams.js` 给出 warn“模块在但 dev-api 未暴露”。

## 集成说明（给协调者 / m15）

- 目录约定：脚本规范位置 `scripts/`，`out/` 为逐字节副本（`scripts/sync_out.mjs` 同步；两处运行都解析
  `OUT = script所在目录/..` = m16 目录，行为一致）。`audits/`、`previews/` 是本次实跑产物，请勿覆盖成空。
- R10 集成后一键复验：
  ```bash
  .scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/static_scan.mjs --net --net-wait=8000 --out=audits/static_scan_r10.json
  .scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/qa10.mjs --all --with-hub --with-sites --tag=r10_ --json-out=audits/qa_r10.json
  .scratch/node/bin/node .ultramath/smy30sq63/m16/out/selftest.mjs
  ```
- `static_scan` 在 R10 会自动吸收新 `loadModel` 目标（如 `mega_sky_crown` → roster 76→77、public 187→188）：
  **m12 的 GLB 必须落到 `public/assets/`**，否则静态门禁 fail（这是有意的：R10 应把资产真正接入）。
  新模块 `src/fx/show_beams.js` 会被 import 扫描；CSS/字体/importmap 规则不变。
- `qa10` 在 R10 树：`r10-wet-setShow`（m2）、`r10-show-program`（m5）、`r10-thunder-near`（m3）、
  `r10-megacity-crown`（m10，`stats.crown.ok===true && placed>=14`）、`beams-*`（m11，counts.draws≤2、
  tris≤8000、`uShow>0.02` at show_hub、白天 `uNight≤0.05`）自动判定；`r10-contract-sky-uniforms` 要求
  m6 新 uniform 后 numericKeys ≥8 且 `uGlowW/uShow/uFlash` 均在；post `uniformKeys ≥20`。
- m15 `verify_round10.py` 可断言：`scripts/qa10.mjs`、`scripts/static_scan.mjs`、`out/selftest.mjs` exit 0、
  `audits/static_scan_r9.json`（summary.ok=true / missingCount=0 / http.bad=0 / network.bad=0）、
  `audits/qa_r10_base.json`（ok=true / counts.fail=0 / 7 shots）、`previews/r9base_*.png` ×7、`QA-REPORT-R10.md`。
- 没有改任何 `src/`；m16 自身不需要 m15 的 `--src` 接线检查。

## 遗留 / 边界

- 真机 GPU 帧率未测（SwiftShader 软件渲染；`fps` 只在同机竞争条件下相对可比）；音频未试听
  （headless `--mute-audio`，仅记录 AudioContext autoplay 警告 20 条，无 error）。
- `--all` 的 7 镜头约 6–9 分钟（共享 4 核 + 同时有 Chrome 竞争时）；`--with-sites` 再加 4 张约 +4 分钟。
- `qa10` 的 `uFlash-range` 由 qa9 的 `≤0.36` 放宽为契约 `[0,1]`（`bolt_start` 在峰值 0.67 抓图）；其余 R9
  断言阈值未动。`network-clean` 不再豁免 `/afterglow.png` 404（R9 已修 serve.py）。
- `static_scan` 的 `--net` 需要 Chrome（`--net-timeout` 默认 180 s；JSON 带 `readyInfo/startInfo/exceptions/consoleErrors` 取证）；默认静态+HTTP 模式完全无浏览器（~0.7 s），适合快速门禁。
- `qa10.mjs` 交付版在基线跑完后仅增强 R10 形状探针（`show_beams.uniforms` 是 `[U]` 数组、调用其 `probe()`；
  `beams-day-off` 看 `counts.activeDraws`），R9 树断言结果不变（交付版在 R9 树上仍为 100/0/7/0）。
- `out/selftest.mjs` 的 R9 快照断言绑定本目录交付的 `audits/*_r9.json` / `qa_r10_base.json`（R9 基线）；
  R10 集成后重跑 `qa10 --tag=r10_` 产生新文件，不改写这两个 R9 基线。

STATUS: READY
