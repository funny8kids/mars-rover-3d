# m16 · R9 真机 QA 回归报告（`qa9.mjs`，协调者补写）

> m16 在步数预算内完成了 `scripts/qa9.mjs`（65 KB）、`qa_stats.py`、`rgba2png.py`、R8 树 smoke/all 运行与
> 预览图（`.ultramath/smy2mscs2/m16/`），未及落盘本报告即结束；本文件由协调者在**集成后的 R9 树**上
> 用 m16 的同一脚本复跑后补写（同 R8 惯例，脚本与数据均在档案中：`out/qa9.mjs`、`audits/qa_all_r9.json`）。

## 1. 工具（m16 `qa9.mjs`）

- 单实例 `chrome-headless-shell 159` + SwiftShader WebGL2（1280×720），CDP 驱动；进程组清理 + 锁文件防并发；
  自起/复用 `tools/serve.py 5173`。
- 冷启动录 `console.error` / `pageerror` / 网络失败；点“开始行动”；冻结 rAF（`renderer.setAnimationLoop(null)`），
  每个镜头 = `setDay / warp / photo（+ storm + pinStorm）→ 6× shootFrame(dt) → 探针 → gl.readPixels 截图`
  （`--cap=cdp` 可切慢速 DOM 截图）；PIL 统计（`qa_stats.py`）。
- 镜头：`night_start`、`night_hub`、`day_start`（0.5）、`dusk_start`（0.74）、`storm_start`（`pinStorm('front',−80)`，stormF≈0.93）。
- 断言：启动 ≤60 s、start-ok、update-faults=0、state 数值有限、`__RSB.neon` 各计数有限、渲染器在出帧、
  photo 机位距离、夜雨开/昼雨关、昼无雷/无演出（R9 树）、R9 核心标记与句柄（`env.tune`、天空 10 uniform、
  post 6 uniform + bloom、`setShow/tune`、megacity show 挂点/锚点/材质组、`counts.splashes`、weather/wet 预算）。

## 2. R8 树基线（m16 原始运行，`audits/qa_all.json` / `qa_all.log`）

- `--all`：**PASS — pass=40 fail=0 skip=2 warn=1**（r9=false；2 skip = 尚无 `sky.uFlash`/`uShow`）。
- 冷启动 5.64 s；pageErrors 0；console.error 0；warn = `/afterglow.png` 404（本机 `tools/serve.py` 未挂载 `public/` 根文件；已修，见 §5）。
- 夜 start lum mean 110.6 / median 100.3 / clip 1.64%；night_hub 89.2/78.6；暴风 73.4/65.3；昼 128.4/133.0；暮 78.6/63.2。

## 3. 集成后 R9 树（协调者复跑，`audits/qa_all_r9.json` / `qa_all_r9.log`）

命令：`.scratch/node/bin/node qa9.mjs --all --with-hub --tag=r9_`（cwd 无关）。

- **PASS — pass=71 fail=0 skip=0 warn=1**（r9=true；warn = `/afterglow.png` 404；pageErrors=[]，consoleErrors=[]，crashed=false）。
- 启动：boot 3.13 s + start 2.61 s = **5.74 s**（限 60 s）；fpsAfterStart 44.4（软件渲染）。
- R9 断言 30 项全过：
  - `r9-core-markers` 9/9、`r9-handle-markers` 5/5；`r9-env-tune {"nightHemi":1,"nightAmb":1,"fillScale":1,"fogScale":0.977,"fogColorMul":0.85}`；`env.state` 15 键；`env.flash=0`。
  - `r9-sky-uniforms` 10/10：`uGlowW=0.85, uShow=0, uFlash=0`；暴风 `uStorm=0.943`。
  - `r9-post-uniforms`：`uAnaW=1, uStarW=1, uRainLensW=1`，夜 `uAnaStrength=0.48`（暴风 0.344）、`uStarAmt=0.42`（暴风 0.262），bloom `0.232 / 0.45`（暴风 threshold 0.259）。
  - `r9-life-show` / `r9-holo-show`：`setShow=true`，`tune` 4 键/1 键；`r9-megacity-show`：`showMounts=21, anchors=65`，7 材质组非空（std 档）；`r9-show-asset missing=[]`。
  - `r9-weather-splashes counts.splashes=480`；`r9-weather-budget draws=4 tris=4164 ≤5/12000`；`r9-wet-ground-budget draws=1 tris=4608`。
  - 昼：`day-rain-off`、`day-no-thunder`（`env.flash=0, uFlash=0`）、`day-no-show`（`uShow=0, nightShow.active=false`）全过。
  - 暴风：`storm-state stormF=0.943`、`storm-rain-active uLevel=0.528`。
- 截图统计（`previews/r9_*.png`，1280×720）：
  - `r9_night_start` mean 59.6 / median 48.8 / clip 0.48% / dark 0.07% / bar 0.11%（4 行）
  - `r9_night_hub` mean 41.4 / median 32.0 / clip 0.12% / dark 7.78% / bar 0
  - `r9_day_start` mean 124.7 / median 131.1 / clip 0.42%（R8 昼 133.0 中位，基本不变）
  - `r9_dusk_start` mean 76.9 / median 62.4 / clip 0.46%（R8 暮 62.2，基本不变）
  - `r9_storm_start` mean 36.8 / median 30.6 / clip 0% / dark 3.46%

## 4. 结论

- 冷启动无未捕获异常、无 JS 报错；白天无雨/雷/演出；夜间雨、湿地面、雷暴（`sky.uFlash`）、天穹演出
  （`uShow`、`showMounts`、`splashes`）全部在线且计数有限；R9 核心/句柄标记全部被探针识别。
- 唯一警告为 `/afterglow.png` 404：资源实际存在于 `public/afterglow.png`，是 `tools/serve.py` 只映射 `assets/` 没把 `public/` 挂到 `/`。协调者已修 `tools/serve.py`（根不存在时回退 `public/`，与 vite 规则一致），修后 `/afterglow.png` 与 `/audio/flight-*.ogg` 均 200，菜单封面恢复（`previews/menu_cover.jpg`）。
- 限制：SwiftShader 软件渲染（std 档）；m16 未能在真机 GPU 上测帧率；音频在静音 headless 下只验证图存在与 no-op 契约。
