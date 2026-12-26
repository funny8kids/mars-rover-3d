# m16 · R11 QA 门禁（qa11 真机断言 + static_scan 404 门禁 + R10 树基线 + 临时 R11 树探针）

## 交付物（均在 `.ultramath/smy3piz6g/m16/`）

| 文件 | 说明 |
|---|---|
| `scripts/qa11.mjs`（=`out/qa11.mjs`，sha256_16 `f6822959d3ef082a`） | R11 真机 QA（qa10 严格超集）：R10 全部镜头/CLI/探针/断言 id/JSON 键保留；新增 fireworks 模块探针 + `__RSB.fireworks` 句柄、预算（≤2 draws / ≤8000 tris）、show 帧因果像素差（隐藏 `group.visible=false` 重渲染差分）、白昼隐藏 + 白昼像素差、镜头后 B/C 节目切换探针、`--with-programs`（`show_hub_b/c`）、`r11-contract-*`、`r11_eval`；`schema=rsb-qa11/1` |
| `scripts/static_scan.mjs`（=`out/static_scan.mjs`，sha `c200cc215e046d23`） | R10 原样复用（逐字节）：index/CSS/JS import/字面量/模板域展开/`loadModel` 名单/`public/` 全文件/HTTP 200/`--net` Chrome 抓包；确定性 JSON |
| `scripts/qa_stats.py`、`scripts/rgba2png.py` | R10 原样复用（逐字节） |
| `scripts/sync_out.mjs` | `scripts/*` → `out/*` 逐字节同步并校验 sha256 |
| `out/selftest.mjs` | 自检（无 Chrome/无服务，~2.6 s，35 项）：`scripts/`↔`out/` 字节一致、语法、qa11 超集标记（25 R11 + 22 R10）、static_scan 两次逐字节一致、三份 audit 结构/数字、11 张 preview 1280×720 + sha256_16 + qa_stats 复算、合成烟花证据、B/C 节目镜头记录、临时树真实模块探针 |
| `audits/static_scan_r11.json` | R10 树（0924dca）静态+HTTP+Chrome Network：**404=0** |
| `audits/qa_r11_base.json` + `.log` | R10 树 `qa11 --all --with-hub --with-sites --tag=r11base_` 完整基线（11 镜头，150 pass/0 fail/7 skip/0 warn） |
| `audits/qa_r11_programs.json` + `.log` | R10 树真实 B/C 节目帧（`--shots=show_hub_b,show_hub_c`；55 pass/0 fail/8 skip/1 warn） |
| `audits/qa_r11_fake_fireworks.json` + `.log` | R11 烟花断言路径合成验证（`--boot-eval` 假 `__RSB.fireworks`；70 pass/0 fail/1 skip/1 warn） |
| `audits/tmp_integration_probe{, _bc}.json` + `.log` | 真实 R11 成员模块在**临时树**上的 qa11 探针（非最终集成；70/0/0/1 与 64/0/3/1） |
| `audits/fake_fireworks_booteval.js` | 合成验证夹具（非运行时模块，不被 src 引用） |
| `previews/r11base_*.png` ×11 | R10 树 1280×720 std 基线图（sha256_16 见 QA-REPORT §2.2） |
| `previews/r11prog_show_hub_{b,c}.png` | R10 树真实 B/C 节目帧（sha256_16 见 QA-REPORT §2.4） |
| `previews/tmpint_*.png` ×4 | 临时 R11 树渲染帧（day_start / show_hub A,B,C） |
| `QA-REPORT-R11.md` | 完整实测报告（工具、基线数字、断言明细、404=0 证据、合成验证、临时树真实模块探针、复验用法、限制） |
| `REPORT.md` | 本文件 |

> 铁律：仅写 `.ultramath/smy3piz6g/m16/`；未改 `src/ public/ docs/ tools/ index.html`、未改他人目录；未 git；
> Chrome 用完即杀（进程组、`--mute-audio`），未触碰 `.scratch/chrome/*`；复用 `serve.py 5173`（未停/未重启）。
> 临时树 `tmp_r11` 仅用于本目录内探针，跑完已删除。

## 实测（R10 树 HEAD `0924dca`，1280×720 std，SwiftShader）

- **静态门禁** `static_scan_r11.json`：**OK** — refs 281/281、missing 0、`public/` 188 文件（161 GLB / 77 引用）、
  `loadModel` 77/77、模板 4→85 展开 0 unresolved、HTTP **272/272=200**、Chrome Network **412 请求 / bad 0 / failed 0** → **404=0**。
- **真机 QA** `qa_r11_base.json`：**PASS — pass=150 fail=0 skip=7 warn=0**（157 条断言，11 镜头，234.3 s）；
  启动 menu 3.23 s + start 2.66 s = **5.89 s**，quality std，pageErrors 0 / console.error 0 / netFailures 0 / faults 0。
  7 个 skip = R11 才有的 `r11-fireworks-*`（R10 树无 `src/fx/fireworks.js`）。
- **六视点基线**：median 42.09 / 29.52 / 56.29 / 41.26 / 38.17 / 49.92（均值 42.88，max 56.29）；
  mean 52.84 / 38.33 / 55.32 / 46.79 / 49.90 / 48.01（均值 48.53）；T/B start 1.505 / hub 1.555 / site_e 1.476；
  B/R max 2.628（site_n）、site_w 2.140；clip max 0.531%（site_e）；hbar max 0.486% / 13 px（site_e）；
  storm median **38.71**（mean 42.51）→ 与 R10 遗留一致，R11 目标仍待 R11 集成后达成。
- **节目切换（R10 自带）**：`r11-show-program-bc@show_hub` pass — B `program=1 active level=0.4423 programB=1`，
  C `program=2 level=0.4046 programC=1`；独立 B/C 帧 run（`qa_r11_programs.json`，2 镜头 65.9 s）55 pass/0 fail：
  `r11-show-B@show_hub_b` / `r11-show-C@show_hub_c` pass（B mean 37.75、magenta 2.231%；C mean 39.56、cyan 2.921%、sat 0.402）。
- **R11 烟花路径合成验证**：注入假 `__RSB.fireworks` 后 8 条 R11 断言全 pass —— budget `draws=1/tris=12`、
  handle 齐全、show 帧隐藏差 **9322 px（1.0115%）/ meanAddedLuma 44.92 / maxDiff 204**、白昼隐藏（句柄 + **0 px** 像素差）、
  A/B/C 快照有差异且 `program=1/2`。
- **真实 R11 成员模块临时树探针**（m1/m2/m3/m4/m5/m6/m7/m8/m9/m10/m11 out + m12 GLB，最小烟花接线）：
  `--shots=day_start,show_hub` **70 pass / 0 fail / 0 skip / 1 warn**（96.0 s）——`r11-fireworks-module` 命中、
  budget **1 draw / 6504 tris**、hub 隐藏差 **506 px（0.0549%）/ meanAddedLuma 28.88 / maxDiff 139**、白昼 **0 px**、
  `program=1/2`；`--shots=show_hub_b,show_hub_c` **64 pass / 0 fail / 3 skip / 1 warn**（B 差 280 px、C 差 605 px）。
  R11 契约探针：post 44 键 / sky 15 numeric / env.tune 10 键 / megacity std 56 draws / 419,269 tris。
- 未做/未测：R11 集成后的最终真机复验（协调者）；真机 GPU 帧率；音效试听；hi 画质真机截图。

## 契约（给协调者 / m15）

- qa11 探针按 m4 `out/fireworks.js` 实际返回对齐并在临时树实测：`src/fx/fireworks.js` 导出 `createFireworks`（或 default）；
  dev-api 加 `get fireworks() { return ctx.fireworks; }`；句柄含 `group`（可被 `group.visible=false` 隐藏）、
  `counts{draws,tris,activeDraws,...}`、`tune`、`state{...program}`、`program/programKey`、`uniforms`（对象/数组）、
  5 方法 `setShow/update/dispose/setPixelRatio/resize`。模块在而 getter 缺→warn（不静默过）。
  main.js 需 `createFireworks(scene,{pixelRatio,anchors: megacity?.anchors})` → 传入 `createNightShow({...fireworks})` →
  每帧 `fireworks.update(dt, elapsed, camera, st)` → `dispose/setPixelRatio/resize`。
- qa11 超集：R10 断言 150 条全部保留（相同 id）；旧键 `r10_eval` 保留；新键 `r11_eval`、`fireworksModule`、`programProbe`；
  `r11-contract-post/sky/env-tune/megacity-invariants` 卡 R10 契约不回退。
- 注意：烟花可见阈值 `changed ≥ 150 px`（真实 m4 A/B/C 在 hub t≈6 s 为 506/280/605 px；初版 400 会误杀 B）；
  `--with-programs` 会多做 ~17 s update-only 推进并偏移 storm gust 相位（实测 storm median 32.74 vs 11 镜头 38.26–38.71）；
  验收/基线用 `--all --with-hub --with-sites`，B/C 帧用 `--shots=show_hub_b,show_hub_c` 单独跑。

## 复验命令

```bash
.scratch/node/bin/node .ultramath/smy3piz6g/m16/out/selftest.mjs                      # 无 Chrome，~2.6 s，35 项
.scratch/node/bin/node .ultramath/smy3piz6g/m16/scripts/static_scan.mjs \
    --net --net-wait=8000 --out=audits/static_scan_r11.json                         # R11 树重拍 404=0
.scratch/node/bin/node .ultramath/smy3piz6g/m16/scripts/qa11.mjs --all --with-hub --with-sites \
    --tag=r11_ --json-out=audits/qa_r11.json                                         # R11 集成树真机
```

STATUS: READY
