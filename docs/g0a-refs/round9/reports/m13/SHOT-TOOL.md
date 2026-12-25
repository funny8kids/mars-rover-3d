# SHOT-TOOL.md — R9 real-machine screenshot tool (m13)

Everything here runs in the project VM against the real WebGL2 path:
`chrome-headless-shell 159` + SwiftShader at 1280×720, one shot per Chrome launch.
Nothing in `public/assets`, `src`, `docs`, `tools`, `index.html` or `.scratch/chrome/shoot.mjs`
was modified.

## Files

| path | what |
|---|---|
| `scripts/shot9.mjs` | Chrome+CDP capture tool (derived from `.scratch/chrome/shoot.mjs`; kill process group, `--eval`, full JSON) |
| `scripts/stats.py` | PIL/numpy colourimetric stats for PNG shots (mean/median/p5/p95/p99, clip%, dark%, bands, sat, cyan/magenta/amber, horizontal-bar proxy) |
| `scripts/shoot_base.sh` | the exact R8 baseline run (6 night views + dusk + storm + day) |
| `scripts/base_audit.py` | assembles `audits/base_manifest.json` + `audits/base_stats.json` from `previews/base_*.{png,json}` |
| `previews/base_{start,hub,site_n,site_s,site_e,site_w}.{png,json}` | R8 night baseline, 6 views |
| `previews/base_{dusk,storm,day}_start.{png,json}` | R8 condition references (dusk `--day=0.74`, storm night + pinned front, day noon) |
| `audits/base_manifest.json` | files, sha256, bytes, requested view + effective rover/camera pose, env/render snapshot, timings |
| `audits/base_stats.json` | all per-view stats, per-kind aggregates, R9-target verdicts |

## Requirements / rules

- Node: `.scratch/node/bin/node` (v24, global `WebSocket`), **not** the system node.
- Chrome: only m13/m14/m16 may launch it. **One Chrome at a time per member; WP hard cap 2
  concurrent Chromes across the swarm.** Measured on this 4-core box: a concurrent Chrome
  (m16 + m13 at once) pushed a 1280×720 shot from ~50 s to ~110–160 s and once tripped the old
  60 s capture timeout. Sequential runs are strongly preferred.
- Server: `tools/serve.py <port>` on `127.0.0.1:5173` (the shared server already running was
  reused; `host.serverSpawned=false`). If nothing listens on `PORT`, `shot9.mjs` starts
  `python3 tools/serve.py PORT` in its own process group and kills it on exit. A pre-existing
  server is never touched.
- Cleanup: Chrome is spawned `detached:true`; on success, failure, SIGINT/SIGTERM or watchdog
  timeout the tool sends `SIGKILL` to the whole process group (`process.kill(-pid)`), so
  renderer/gpu/utility helpers do not linger. Check with
  `ps -eo pid,pgid,etime,comm | rg chrome-headless`.
- Do not run `shoot9.mjs` against production builds: `window.__RSB` only exists when
  `import.meta.env?.MODE !== 'production'` (true under `tools/serve.py`).

## Usage

```bash
NODE=.scratch/node/bin/node
SHOT=.ultramath/smy2mscs2/m13/scripts/shot9.mjs

# one night baseline view (the exact baseline command set)
$NODE $SHOT .ultramath/smy2mscs2/m13/previews/base_start \
  --day=0.02 --photo --wait=2500 --warp=-22,-33.6,78,-33.6

# same via the named viewpoint (identical warp)
$NODE $SHOT .ultramath/smy2mscs2/m13/previews/r9_start --view=start --day=0.02 --photo --wait=2500

# storm (night + a front pinned 80 m over the view so stormF ≈ 0.93)
$NODE $SHOT .../r9_storm --view=start --day=0.02 --photo --wait=2500 --storm \
  --eval='window.__RSB.pinStorm("front", -80)'

# tune without editing files (repeatable --eval, or --eval-file=path)
$NODE $SHOT .../r9_tune --view=start --day=0.02 --photo --wait=2500 \
  --eval='(() => { const env = window.__RSB.env(); const orig = env.update.bind(env);
    env.update = function (...a) { const st = orig(...a); env.fog.density *= 0.85; return st; };
    return { wrapped: true }; })()' \
  --eval='window.__RSB.post().final.uniforms.uCyberAna.value = 0.4' \
  --eval-after='({ fog: window.__RSB.env().fog.density, ana: window.__RSB.post().final.uniforms.uCyberAna.value })'
```

### Options

| option | default | meaning |
|---|---|---|
| `<outPrefix>` | — | required; writes `<outPrefix>.png` + `<outPrefix>.json` |
| `--view=start\|hub\|site_n\|site_s\|site_e\|site_w` | — | standard viewpoint (sets `--warp` if none given) |
| `--day=<0..1>` | — | `__RSB.setDay(v)` (pins clock: 0.02 night, 0.74 dusk, 0.5 noon) |
| `--warp=x,z,tx,tz` | — | `__RSB.warp(x, z, [tx,tz], 4)` (rover face point; see viewpoint note) |
| `--photo[=1]` | off | `__RSB.photo(true)`; hides HUD, orbit camera at rover + dir(face)·cos(0.22)·8, fov 55 |
| `--snap=<n>` | 90 with `--warp`/`--view`, else 0 | after `--photo`, call `__RSB.frame(1/30)` n times (update-only) so the orbit camera converges deterministically; `0` = racy rAF-driven lerp like shoot.mjs |
| `--storm[=1]` | off | `__RSB.startStorm()` (weather `force('watch')`; pair with `pinStorm` eval for a full front) |
| `--wait=<ms>` | 4000 | settle wait after setup/evals before the stabilise frames (WP baseline: 2500) |
| `--frames=<n>` / `--frame-ms=<ms>` | 6 / 120 | `__RSB.shootFrame(1/30)` steps + sleep between (same as shoot.mjs) |
| `--w=<px>` `--h=<px>` | 1280 720 | viewport / deviceScaleFactor 1 |
| `--quality=std\|hi\|ultra` | (game auto) | writes `rsb.settings.quality` via `addScriptToEvaluateOnNewDocument` **before** page scripts load (shoot.mjs wrote it after boot, too late). SwiftShader auto-detects → `std` |
| `--query=<qs>` | — | appended to `index.html?...` |
| `--eval=<js>` (repeatable) | — | evaluate after setup (day/warp/photo/snap/storm), before `--wait`; awaits promises; result captured in JSON `info.evals`; an exception aborts with exit 4 |
| `--eval-file=<path>` (repeatable) | — | file contents as one `--eval` |
| `--eval-after=<js>` / `--eval-after-file=<path>` | — | evaluated after the settle frames, before the frame probe/capture (e.g. read final uniforms) |
| `--lenient-eval` | off | record eval errors instead of aborting |
| `--probe=0` | 1 | skip the one-frame renderer.info accumulation probe |
| `--stop-loop=0` | 1 | before capture, `renderer.setAnimationLoop(null)` so photo-mode ticks stop re-rendering while SwiftShader drains the capture |
| `--capture-delay=<ms>` | 0 | extra sleep before capture |
| `--port=<n>` | 5173 | static server port |
| `--serve=0` | auto | never auto-spawn `tools/serve.py` |
| `--repo=<path>` | `<OUT>/../../..` | repo root override |
| `--chrome=<path>` | `.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell` | Chrome binary |
| `--timeout=<ms>` | 600000 | whole-run watchdog; exit 5 |

Exit codes: `0` ok · `1` setup/server · `2` boot (no `__RSB` / start button) · `3` start click ·
`4` eval failed · `5` timeout · `6` screenshot failed / blank frame · `64` bad usage.

## Standard viewpoints (identical to the R8 Blender preview set)

`.ultramath/smy2ic203/m16/scripts/assemble_preview.py` `DEFAULT_VIEWS` (world +X east, +Z south).
The game's photo camera sits at `rover + dir(face)·cos(pitch)·8` (pitch 0.22) and **looks back at
the rover**, so the scene the picture shows lies opposite `dir(face)`. Therefore `warp face =
pos − forward·100` (a far face point so the ±4 m legal-stance search in `warpTo` cannot tilt the
heading; a 10 m face point gave up to 33° error on `site_e`).

| view | request x,z | forward | warp face | R8 effective rover | R8 effective camera |
|---|---|---|---|---|---|
| start | −22, −33.6 | (−1, 0) | 78, −33.6 | −26, −33.6 | −18.19, 3.30, −33.60 |
| hub | 0, 0 | (0, 1) | 0, −100 | −4, −4 | −3.67, 3.30, −11.80 |
| site_n | 0, −175 | (0, −1) | 0, −75 | −4, −179 | −3.70, 4.20, −171.20 |
| site_s | 0, 175 | (0, 1) | 0, 75 | −4, 171 | −3.67, 3.30, 163.20 |
| site_e | 175, 0 | (1, 0) | 75, 0 | 171, −4 | 163.20, 3.30, −3.67 |
| site_w | −175, 0 | (−1, 0) | −75, 0 | −179, −4 | −171.20, 3.30, −3.70 |

R8 effective orbit distance is 7.81 m on every view; heading error vs the intended forward is
0.0–2.4°. Exact poses are in `audits/base_manifest.json` (`effective`).

### Two traps this tool handles (learned the hard way, 2026‑12‑25)

1. **Photo orbit convergence is racy without `--snap`.** `updatePhotoCam` lerps the camera at
   `dt·5` per rAF tick, and in photo mode `tick()` does *not* call `update()`. During a 2.5 s
   `--wait` SwiftShader only fires a handful of rAF ticks, so the camera stopped 28 m short on
   `site_e` (rover teleported 175 m) and 5–6 m short on other far views — different every run.
   `--snap=90` runs `__RSB.frame(1/30)` (update only, no render) 90 times right after `--photo`:
   `(5/6)^90 < 1e-7` of any starting offset remains, so every view lands on the exact 7.81 m orbit.
2. **The raw START heading puts the exact photo orbit inside geometry.**
   `--photo` with no `--warp`/`--view` (START pose −22, −33.6, yaw −π/2) targets the camera at
   (−29.8, 3.3, −33.6) — inside the gate — and the frame is black (PNG ≈ 45 KB, mean luma ≈ 3.5).
   `shoot.mjs`'s unconverged camera stopped ~4 m short and happened to look clear. `shot9.mjs`
   therefore defaults `--snap` to 0 when no viewpoint is asked for, and treats a capture below
   `0.12·W·H` bytes as a hard failure (exit 6, no PNG, `<prefix>.json` with `ok:false`, hint
   `--view=start`) instead of shipping a black baseline.

## Output JSON (`<prefix>.json`)

One-line summary on stdout (file, bytes, ms, bootMs, fps, calls, tris, quality, nightF, duskF,
stormF, fogDensity, eval statuses, console counts). Full record in `<prefix>.json`:

- `tool`, `version`, `ok`, `prefix`, `png`, `json`, `bytes`, `captures` (bytes/ms per attempt),
  `width`, `height`, `url`, `argv`, `options`
- `timing`: `totalMs`, `chromeStartMs` (spawn→ready), `bootMs` (navigate→start button ready),
  `startMs` (click→`state.started`), `waitMs`, `framesMs`, `prepMs` (evals-after + frame probe +
  gather), `shotMs` (capture), `captures`
- `host`: node version, platform, `serverSpawned`, `port`, `devPort`
- `info`:
  - headline: `fps` (`__RSB.state.fps`), `calls` / `tris` (`frameStats` of one whole composer
    frame), `quality`, `nightF`, `duskF`, `dayF`, `stormF`, `fogDensity`, `pixelRatio`, `drawSize`
  - `frameStats`: `{calls, triangles, points, lines, frame, geometries, textures, programs}` —
    measured with `renderer.info.autoReset=false` around one `post.composer.render()`, so it
    covers **all** passes (scene + shadow map + SSAO + bloom + anamorphic + FINAL + FXAA), not
    just the last fullscreen quad. (shoot.mjs read `r.renderer.info`, but `__RSB.renderer` is not
    exposed — that is the `TypeError` in `.scratch/chrome/night_photo.json`.)
  - `state`: full `__RSB.state`; `envState`: full `env.state` (sunDir as array, 4-dp numbers)
  - `fogColor`: `{hex, linear}`; `lights`: hemi/amb/fill/fillMagenta/fillCyan/sun intensities
  - `envTune`, `envFlash`: present only when the R9 `environment.js` v3 exposes them
  - `skyUniforms`: whichever of `uDay,uDayRaw,uStorm,uTime,uMoonF,uGlowW,uShow,uFlash,uGlow,
    uAuroraW,uSunDirY` exist (R8: 7 uniforms, no R9 keys)
  - `post`: `{bloom:{strength,threshold,radius}, final:{uNight,uStorm,uCyberAna,uCyberCA,
    uCaAmount,uAnaStrength,uAnaThreshold,uAnaGate,uStarAmt,uStarThr,uStarStep,uCyberStar,uFlash,
    uExposure,uGrade,uVignette,uGrain,uAnaW,uStarW,uRainLensW}}` (R9-only keys appear when present)
  - `camera`: `{pos, fov, near, far}`; `rover`: `{pos, yaw, speed}`
  - `neon`: `__RSB.neon()` (`life`, `weather`, `holo` counts); `megacity`: `{missing, stats}`
  - `showOn`, `loopStopped`, `modules`, `setup`, `evals`
  - `console`: `{exceptions, errors, warnings}` captured from `Runtime.exceptionThrown`,
    `Runtime.consoleAPICalled` (error/warning/assert), `Log.entryAdded` (≤40 each, 400 chars)
- `consoleTail`: last 1200 chars of Chrome stderr

R8 baseline console: 0 exceptions, 1 error (a `404` resource fetch — a favicon-class miss, not a
script error), 26 warnings (AudioContext autoplay ×N, same on every shot).

## Timing (measured on the shared 4-core VM, m13 + other members' work running)

| phase | 1280×720 | 640×360 |
|---|---|---|
| Chrome start → page ready | 3–6 s | 4.5 s |
| boot (navigate → start button) | 3.0–5.4 s | 4.2 s |
| click start → `state.started` | 2.6–4.7 s | 3.1 s |
| `--wait` (baseline 2500) + 6 frames | 3.3–4.0 s (wait 2.5) | 0.7 s (wait 0.5) |
| frame probe + gather | 0.3–10 s | 0.3 s |
| **`Page.captureScreenshot`** | **33–93 s** | **16–19 s** |
| total per shot | 44–164 s (median ≈ 75 s) | 22–30 s |

`captureScreenshot` is the whole cost and scales with pixel count; it is CPU-bound in
SwiftShader and roughly doubles when another member's Chrome is running. It is not the JS
render (`__RSB.shootFrame` costs ~20 ms; 6 steps + sleeps = 0.8 s). Plan 1.5 min per 1280×720
shot on a quiet box, 2.5 min under contention.

## stats.py

```bash
python3 scripts/stats.py previews/base_*.png --pretty            # prints JSON
python3 scripts/stats.py img.png --out=one.json                   # writes JSON
# import: from stats import image_stats, aggregate_stats
```

Definitions (mirrored in every output under `params`):

- `mean`, `median`, `std`, `min`, `max`, `p5`, `p95`, `p99` — Rec.709 luma on 8-bit sRGB
  (`0.2126R + 0.7152G + 0.0722B`, 0..255)
- `clip_pct` luma ≥ 250 · `clip_any_pct` any channel ≥ 250 · `dark_pct` luma ≤ 10
- `bands.{top,mid,bottom}.{mean,median,p95}` — row thirds; `band_ratios.{top_over_bottom,
  top_over_mid,mid_over_bottom}`
- `extra_bands.{top20,horizon,bottom20}` — rows 0–20 %, 35–50 %, 80–100 %
- `channel_mean.{r,g,b}`, `blue_red_ratio` (B̄/R̄), `blue_green_ratio`
- `sat_mean`, `sat_p95` — HSV saturation (max−min)/max
- `cyan` / `magenta` / `amber` `{pct, lum_pct, pixels}`: hue windows
  cyan [160,210)·sat≥0.22·val≥0.12; magenta [275,335)·sat≥0.22·val≥0.12;
  amber [15,60)·sat≥0.28·val≥0.12 (`pct` = % of frame; `lum_pct` = share of total luma)
- `neon` — sat ≥ 0.45 and val ≥ 0.55
- `hbar` — **horizontal bright-bar proxy for the anamorphic streaks**: pixels with luma ≥ 150
  whose contiguous horizontal run ≥ 24 px and ≥ 2.5× their vertical run. Fields:
  `share_pct` (% of frame), `lum_share_pct` (% of total luma), `mean_thick_px`,
  `p95_thick_px`, `max_thick_px` (vertical thickness = "过粗" in pixels), `mean_len_px`,
  `p95_len_px`, `mean_sat`, `blue_red_ratio`.
  `hbar_bright` repeats it at luma ≥ 200 (the hot cores).
- `aggregate` = mean of every scalar across the listed images (`--out` runs include
  `aggregate.metric_means`).

## Reproducing / extending the baseline

```bash
cd <repo>
bash .ultramath/smy2mscs2/m13/scripts/shoot_base.sh          # 9 shots, sequential, ~12 min
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m13/scripts/base_audit.py
```

`shoot_base.sh` overwrites `previews/base_*.png`. **Keep those as the frozen R8 baseline**;
for R9 after integration write to new prefixes, e.g.

```bash
.scratch/node/bin/node .ultramath/smy2mscs2/m13/scripts/shot9.mjs \
  .ultramath/smy2mscs2/m13/previews/r9_start \
  --view=start --day=0.02 --photo --wait=2500
python3 .ultramath/smy2mscs2/m13/scripts/stats.py \
  .ultramath/smy2mscs2/m13/previews/r9_start.png --pretty
```

Note: PNGs are not bit-reproducible across runs because rain/light animation is driven by wall
clock; the sha256 in `base_manifest.json` identifies the exact baseline artifacts. Expect
few-frame rain/light drift between re-runs of the same view (same camera, same env); compare
aggregates and thresholds, not individual pixels. `--day=...` pins the clock (`dayHold`) so
lighting itself does not drift.

## Notes for m14 tuning sweeps (runtime injection, no file edits)

- `--eval` runs after day/warp/photo/snap/storm and before `--wait`; wrapper installs survive
  because `update()` calls `env.update(...)` as a method.
- Environment wrapper (verified: JSON `fogDensity` 0.00095 → 0.000807 with ×0.85):
  ```js
  (() => { const env = window.__RSB.env(); const o = env.update.bind(env);
    env.update = function (...a) { const st = o(...a);
      env.fog.density *= 0.85; env.fog.color.multiplyScalar(0.7);
      env.hemi.intensity *= 0.8; env.amb.intensity *= 0.8;
      env.fillMagenta.intensity *= 0.75; env.fillCyan.intensity *= 0.75; return st; };
    return { ok: true }; })()
  ```
- Anamorphic pin: `window.__RSB.post().final.uniforms.uCyberAna.value = 0.4` (0 restores auto;
  R8 auto at night is `uAnaStrength=0.8`, `uAnaThreshold=0.55`). `uStarAmt` is derived every
  frame by `syncCyber`; `uCyberStar` pins it (`>1e-4` weight, `< -1e-4` off).
- Bloom: `Object.defineProperty(__RSB.post().bloom, 'strength', { get(){ return this._s ?? 0.24; },
  set(v){ this._s = v; } })` — install wrapper then write `strength` after each `env.update` or
  simply set it inside the env.update wrapper (main.js writes bloom strength, so wrapping the
  update that runs before render is the reliable hook).
- R9 sky `uGlowW`/`uShow`/`uFlash` do not exist on R8; `info.skyUniforms` lists only what exists.
- All chosen values can be read back in `info.envState`, `info.fogDensity`, `info.fogColor`,
  `info.lights`, `info.post.final`, `info.skyUniforms`, and eval results in `info.evals`.
