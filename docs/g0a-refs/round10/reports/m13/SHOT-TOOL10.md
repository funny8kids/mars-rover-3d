# SHOT-TOOL10.md — R10 real-machine screenshot tool (m13)

`shot10.mjs` is the Round-10 superset of `shot9.mjs` (kept verbatim in
`.ultramath/smy2mscs2/m13/scripts/shot9.mjs`): same headless Chrome 159 + SwiftShader WebGL2 + CDP
path, same 1280×720 std baseline, plus `--menu`, `--chase`, `--shot=show`, `--shot=bolt` and
`--net-log`. Nothing in `src/`, `public/`, `docs/`, `tools/`, `index.html` or `.scratch/chrome/`
was modified.

## Files

| path | what |
|---|---|
| `out/shot10.mjs` (= `scripts/shot10.mjs`, byte-identical) | Chrome+CDP capture tool (run this) |
| `out/stats10.py` (= `scripts/stats10.py`) | PIL/numpy colourimetric stats — **R9 ruler, definitions unchanged** (mean/median/p5/p95/p99, clip%, dark%, bands, sat, cyan/magenta/amber, hbar/hbar_bright) |
| `scripts/shoot_base10.sh` | the exact 14-shot R9-tree baseline run (sequential) |
| `scripts/base10_audit.py` (= `out/base10_audit.py`) | assembles `audits/base10_manifest.json` + `audits/base10_stats.json` + R10-target verdicts |
| `previews/base10_<name>.{png,json,net.json}` | 14 baseline shots: `start hub site_n site_s site_e site_w chase_start chase_hub dusk_start day_start storm_start show_hub bolt_start menu` |
| `previews/extra10_{chase_bolt,chase_show}.{png,json,net.json}` | 2 extra evidence shots: `--chase --shot=bolt` / `--chase --shot=show` (chase visibility of lightning / show) |
| `audits/base10_manifest.json` | per shot: files, sha256, bytes, command, effective pose, env/render/module/network/console snapshot, timing |
| `audits/base10_stats.json` | every stat per shot, per-kind aggregates, `derived` R10-target verdicts |
| `out/selftest.mjs` | deliverable self-test (exit 0 = PASS; prints JSON; writes `audits/selftest.json`) |
| `SHOT-TOOL10.md` / `REPORT.md` | this document / results + integration notes |

## Requirements / rules

- **Node**: `.scratch/node/bin/node` (v24, global `WebSocket`), **not** the system node.
- **Chrome**: only m13/m14/m16 may launch it; **one Chrome at a time per member**. Measured on
  this 4-core box with a concurrent member Chrome running: 1280×720 capture 37–144 s (baseline
  batch total 23 min for 14 shots); on a quiet box capture is 33–60 s. `--menu` costs ~1.4 s
  because the WebGL frame is never rendered.
- **Server**: `tools/serve.py <port>` on `127.0.0.1:5173` (the shared server was reused:
  `host.serverSpawned=false`). The R9 fix mounts `public/` under `/`, so `/afterglow.png` is 200.
  If nothing listens on `PORT`, `shot10.mjs` spawns `python3 tools/serve.py PORT` in its own
  process group and kills it on exit; a pre-existing server is never touched.
- **Cleanup**: Chrome is spawned `detached:true`; on success/failure/signal/watchdog the tool
  sends `SIGKILL` to the whole process group (`process.kill(-pid)`). Check with
  `ps -eo pid,pgid,etime,comm | rg chrome-headless`.
- Do not run against production builds: `window.__RSB` only exists when
  `import.meta.env?.MODE !== 'production'` (true under `tools/serve.py`).

## Usage

```bash
cd <repo>
NODE=.scratch/node/bin/node
SHOT=.ultramath/smy30sq63/m13/out/shot10.mjs
PRE=.ultramath/smy30sq63/m13/previews

# night photo view (same proven command as R9)
$NODE $SHOT $PRE/base10_hub --view=hub --day=0.02 --photo --wait=2500 --net-log

# chase camera (non-photo): same visible scene as the photo view, rover + HUD in frame
$NODE $SHOT $PRE/base10_chase_hub --view=hub --day=0.02 --chase --wait=2500 --net-log

# show climax: trigger + advance 690 frames (t = 23.0 s, stage 3 WHITE) then capture that frame
$NODE $SHOT $PRE/base10_show_hub --view=hub --day=0.02 --photo --wait=2500 --shot=show --show-t=23 --net-log
# R10 m5 v2: pick the program (forwarded to nightShow.trigger(program)):
#   ... --shot=show --show-t=20 --show-program=B

# lightning peak frame: adaptive envelope probe + replay to argmax (R9 peak 0.786628 at age 12 ms)
$NODE $SHOT $PRE/base10_bolt_start --view=start --day=0.02 --photo --wait=2500 --shot=bolt --net-log

# menu cover: no start click, waits for #menu visible + /afterglow.png decoded + fonts.ready
$NODE $SHOT $PRE/base10_menu --menu --wait=1500 --net-log

# chase + show / chase + bolt (extra evidence that the show and the lightning read in the normal
# chase camera; same modes compose directly):
$NODE $SHOT $PRE/extra10_chase_bolt --view=start --day=0.02 --chase --wait=1500 --shot=bolt --net-log
$NODE $SHOT $PRE/extra10_chase_show --view=hub   --day=0.02 --chase --wait=1500 --shot=show --show-t=23 --net-log

# storm (night + front pinned 80 m over the view, stormF ≈ 0.93)
$NODE $SHOT $PRE/base10_storm_start --view=start --day=0.02 --photo --wait=2500 --storm \
  --eval='window.__RSB.pinStorm("front", -80)' --net-log

# full 14-shot baseline (≈23 min with contention) + audit
bash .ultramath/smy30sq63/m13/scripts/shoot_base10.sh
PYTHONHASHSEED=0 python3 .ultramath/smy30sq63/m13/scripts/base10_audit.py
```

Fast sweeps (`--w=640 --h=360`, capture 15–40 s) are fine for relative tuning, but **hbar
thickness is in pixels and luma statistics shift with resolution** — judge thresholds only on
1280×720 shots. `--menu` always captures at the requested `--w/--h` (default 1280×720).

### Options

All `shot9.mjs` options are kept with the same semantics (`--view`, `--day`, `--warp`, `--photo`,
`--snap`, `--storm`, `--wait`, `--frames`, `--frame-ms`, `--w/--h`, `--quality`, `--query`,
`--port`, `--serve`, `--repo`, `--chrome`, `--timeout`, `--eval`, `--eval-file`, `--eval-after`,
`--eval-after-file`, `--lenient-eval`, `--probe`, `--capture-delay`, `--stop-loop`). New:

| option | default | meaning |
|---|---|---|
| `--menu[=1]` | off | capture the boot loader / menu cover instead of starting the game. Never clicks `#start-btn`, never renders WebGL. Waits for `#menu` visible + `#loader` hidden, `/afterglow.png` decode (`Image.naturalWidth>0`), `document.fonts.ready`, then sleeps `--wait` (menu default 1200 ms). Incompatible with `--photo/--chase/--shot`. |
| `--chase[=1]` | off | non-photo chase camera. With `--view`, warps to the **chase face table** (same visible scene as the photo view; see below), stops the rAF loop (`setAnimationLoop(null)`) so the wall clock cannot advance the sim, then runs `--snap` (default **90**) `__RSB.frame(1/30)` steps to converge `chase.update` (heading `1−exp(−8.6·dt)`, boom damp 5, both < 1e-6 after 3 s). `--chase --photo` → exit 64. |
| `--shot=show\|bolt` | `none` | post-process shot executed **after the settle frames and before the frame probe** (so no update runs after it and the probe's single `composer.render()` is exactly the captured frame). See below. |
| `--show-t=<s>` | 23 | show-local time (seconds) `--shot=show` advances to (`nightShow.state.t`). 23 s = white climax / phase 3 in the R9 28 s show; R10 m5 v2 keeps 28 s shows. |
| `--show-program=<p>` | (none) | forwarded to `nightShow.trigger(p)` (R10 m5 v2: A/B/C; numeric strings are passed as numbers, others as strings). Ignored by R9's zero-arg trigger. |
| `--bolt-strength=<0..1>` | 1 | `thunder.trigger(strength)` argument for `--shot=bolt`. |
| `--net-log[=1]` | off | enable the CDP `Network` domain; write `<prefix>.net.json` (every request: url/method/type/status/mime/encodedBytes/failed/errorText/canceled + `summary`) and embed `info.network` (counts + bad list). Only ≥400 / `loadingFailed` are counted as bad; `canceled` (`net::ERR_ABORTED`, e.g. the aborted audio preload `sol-explore.ogg`) is reported separately and is not a failure. |

Exit codes: `0` ok · `1` setup/server · `2` boot · `3` start · `4` eval / shot-mode failure ·
`5` timeout · `6` screenshot failed / blank frame · `64` bad usage.

## How the new shot modes work (and why)

Capture in this tool is **not** a live screenshot of a running game: before
`Page.captureScreenshot`, `--stop-loop` kills the rAF loop and the canvas keeps the frame of the
last explicit `composer.render()` — which is the probe render (`renderer.info.autoReset=false`
around one whole composer pass). Therefore every special shot must leave the game state at the
target frame *before* the probe, and must not rely on rAF timing.

### `--shot=show`
Runs in the eval-after slot (after `--wait` and the 6 settle `shootFrame(1/30)` frames):
1. `nightShow.trigger()` (or `trigger(program)` with `--show-program`);
2. `__RSB.frame(1/30)` repeatedly until `nightShow.state.t >= --show-t` (R9: exactly 690 steps →
   t = 23.000 s). `frame()` is update-only (no render), ~2–4 ms/step; `state.t` is read back every
   step, and the loop bails out if the show is not active (`state.active === false` and no
   `state.pre > 0`) — so an R10 pre-show (`state.pre`) or a renamed timeline still works.
3. The probe renders once; gather reads `state`, `counts`, `skyUniforms.uShow`, `env.show`.

Pitfalls: `trigger()` is only accepted immediately when `hasClock && lastNightF > 0.3`, so the
call **must** come after the settle frames (nightF=1 by then); calling it in `--eval` before
`--wait` also works in R9 but in photo mode `elapsed` does not advance during `--wait` (tick()
returns before `update()`), so `--eval` timings depend on the 6 settle frames — eval-after is
exact. Scheduled shows start at `elapsed = 8 s` in each 120 s cycle; at capture `elapsed ≈ 3.4 s`
(night photo) so no scheduled show interferes. `info.shot` records `{ok,triggered,program,target,
steps,dt,before,state,counts,uShow,envShow}`.

### `--shot=bolt`
Runs in the eval-after slot as well:
1. `thunder.trigger(strength)`;
2. probe the flash envelope in **2 ms** `__RSB.frame(0.002)` steps, reading `thunder.flash`
   (falls back to `env.flash`), until the value decreases; record `peakStep`, `peakVal`;
3. `thunder.trigger(strength)` again and replay exactly `peakStep` steps of 0.002 s →
   the state is the envelope argmax (R9: age 12 ms, `a = age/0.012` saturates and
   `exp(−0.012/0.05) = 0.7866278610664876`; measured `finalFlash === peakVal === 0.786628`,
   `sky.uFlash === env.flash === info.envFlash`).
4. probe renders; `info.shot` records `{ok,trigger,replayTrigger,strength,dt,probeSteps,peakStep,
   peakVal,first,finalFlash,envFlash,skyFlash,counts}`.

Pitfalls: the gate `smoothstep(0.25,0.45,nightF)` must be 1 (nightF=1, photo settle done); the
trigger must not sit in `--eval` (the 6 settle frames would decay the 50 ms flash to ~0). The
replay trigger draws a new bolt geometry from the seeded PRNG (`counts.strikes` becomes 2) — the
envelope timing is identical, the flash value is deterministic. R10 m3 v2 keeps
`trigger(strength)` and `flash`; if its sheet-lightning envelope has a longer attack the 2 ms
probe/replay adapts automatically.

### `--chase`
The chase camera sits **behind** the rover and looks along its heading (fov 56, boom ≈ 8.7 m,
camera height ≈ input y + 4.03, plus HUD). The photo orbit camera sits **in front** and looks
back, i.e. at the same bearing but lower (y ≈ 3.3) and closer (7.81 m, fov 55). So the **same
visible scene** is produced by opposite warp faces:

| view | photo face = pos − forward·100 | chase face = pos + forward·100 |
|---|---|---|
| start | 78, −33.6 | −122, −33.6 |
| hub | 0, −100 | 0, 100 |
| site_n | 0, −75 | 0, −275 |
| site_s | 0, 75 | 0, 275 |
| site_e | 75, 0 | 275, 0 |
| site_w | −75, 0 | −275, 0 |

Measured on the R9 tree: `chase_start` camera (−17.30, 4.58, −33.60) fov 56 vs photo `start`
(−18.19, 3.30, −33.60) fov 55.05; `chase_hub` camera (−4.30, 5.17, −11.80) vs photo hub
(−3.68, 3.35, −11.80). Heading error 0.0° / 2.2° (the ±4 m warp stance search), rover + HUD
visible. The rAF loop is stopped **before** the snap so `elapsed` only advances through explicit
`frame(1/30)` calls: chase shots are deterministic run-to-run (no auto-degrade, no wall-clock
drift during `--wait`, no random lightning during the wait). `waitMs` still sleeps wall time (the
sim is frozen); keep `--wait=2500` for comparable timing logs.

### `--menu`
Boot → waits for `#start-btn` visible (`#menu` un-hidden, `#loader` hidden) → waits for
`/afterglow.png` decode + `document.fonts.ready` → sleep `--wait` (default 1200 ms) → screenshot.
`info.menu = {ready:{coverOk,coverW,coverH,fontsStatus}, state:{menuVisible,loaderHidden,
backgroundImage,coverResource,cover,fonts,startBtn,startLabel,wordmark,title,bodyClass}}`.
The CSS `.splash` background is `url('/afterglow.png')`; with `tools/serve.py`'s R9 public/ mount
the resource entry reads `responseStatus: 200, transferSize: 2407439, decodedBodySize: 2407139`
(natural 1672×941). `--net-log` on the menu shot is the regression guard for that fix (R9 QA had
a `/afterglow.png` 404 before the fix).

## Output JSON (`<prefix>.json`) — R9 keys unchanged + R10 superset

One-line summary on stdout: `ok, kind, png, json, netJson, bytes, ms, bootMs, fps, calls, tris,
quality, nightF, duskF, stormF, fogDensity, shot{...}, menu{...}, network{...}, evals, console`.

Full record: `tool:"shot10.mjs", version:2, kind:"view"|"chase"|"show"|"bolt"|"menu", ok, prefix,
png, json, netJson, bytes, captures, width, height, url, argv, options{view,day,warp,photo,chase,
menu,snap,storm,wait,frames,frameMs,quality,query,shot,showT,showProgram,boltStrength,netLog},
timing{totalMs,chromeStartMs,bootMs,startMs,waitMs,framesMs,prepMs,shotMs,captures}, host{...},
info{...}, consoleTail`.

`info` keeps every shot9 key (`fps, calls, tris, quality, nightF, duskF, dayF, stormF,
fogDensity, pixelRatio, drawSize, frameStats, state, envState, fogColor, lights, envTune,
envFlash, skyUniforms, post, camera, rover, neon, megacity, showOn, loopStopped, modules, setup,
evals, console`) and adds:

- `exposure` (`renderer.toneMappingExposure`), `envShow` (`env.show`)
- `skyUniforms`: the 10 R9 names + **every other numeric uniform** on `sky.mat.uniforms`
  auto-appended (e.g. `uMoonDirY` on R9; R10 sky v4's new keys appear without editing the tool)
- `post.final`: the 20 R9 names + **every other numeric/vec uniform** auto-appended (R10 post v4
  white-balance / split-tone / rain-lens keys appear automatically); `post.bloom{strength,
  threshold,radius}` read-only
- `lights`: + `sunColor`, `hemiSky`, `hemiGround`
- `camera.up`
- `megacity`: `{missing, stats, showMounts:{count,crown}, anchors:{count|keys}, materialGroups}`
  (R10: `stats.crown` / `showMounts.crown` are captured verbatim)
- `nightShow:{state,counts}`, `thunder:{flash,counts}`, `wetGround:{tune,counts,show?}`,
  `skyHolo:{counts,show?}`, `nightAudio:{counts}`, `showBeams:{counts,state,tune}` (if
  `__RSB.showBeams` / `showBeamRig` / `showBeamsRig` exists — function or object), `modules.r10`
  (`showBeams,wetGround,skyHolo` detection)
- `menu` (menu shots), `shot` (show/bolt payload), `network` (net-log brief)
- `setup` steps: adds `chase-freeze`, `chase-snap`, `shot-show`, `shot-bolt`, `menu`

`<prefix>.net.json`: `{tool, version, prefix, url, summary:{total,ge400,failed,canceled,byStatus},
requests:[{id,url,method,type,status,mime,failed,errorText,canceled,encodedBytes,fromDiskCache}]}`.

## Standard viewpoints & traps

Photo view table = R8/R9 Blender preview set (`assemble_preview.py DEFAULT_VIEWS`):
`warp face = pos − forward·100`; photo camera = rover + dir(face)·cos(0.22)·8 looking back at the
rover → orbit 7.807 m, fov 55.05, heading error 0.0–2.4° (measured in
`audits/base10_manifest.json`). Chase face table above → camera ≈ 8.7 m behind, fov 56.

1. **Photo orbit convergence is racy without `--snap`** (rAF dt-dependent lerp): `shot10` still
   defaults `--snap=90` with `--view/--warp` (and for `--chase`), so every run lands on the exact
   orbit (7.807 / 8.7 m).
2. **Raw START heading puts the exact photo orbit inside the gate** → black frame. Use
   `--view=start`; a capture below `0.12·W·H` bytes is a hard failure (exit 6, no PNG, `ok:false`
   JSON with a hint).
3. **Photo mode freezes `elapsed`**: `tick()` in photo mode only runs `updatePhotoCam` + render;
   `--wait` does not advance the game. All simulation progress is the explicit `frame()` steps
   (snap 90 + settle 6 + shot-mode steps).
4. **Chase mode would advance on the wall clock** (tick() runs `update(dt)` + render): `--chase`
   stops the loop first. Without that, show phase/lightning/auto-degrade drift between runs.
5. **`--shot=show|bolt` must be after the settle frames** (eval-after) — see above.
6. **`--quality` must be written before page scripts load** (`addScriptToEvaluateOnNewDocument`);
   writing `rsb.settings` after boot is too late. SwiftShader auto-detects → `std`.
7. **`--net-log` canceled ≠ failed**: an audio preload (`assets/audio/sol-explore.ogg`) is
   recorded with status 200 then `loadingFailed: net::ERR_ABORTED, canceled:true` on some runs
   (media element aborted); it is reported under `canceled` and does not count as a failure.
8. **Concurrency**: another member's Chrome roughly doubles `captureScreenshot` (measured in
   this baseline: 37–144 s per 1280×720 capture vs 33–60 s quiet). Watchdog default 600 s/shot,
   single capture timeout 240 s — enough for 2–3 concurrent Chromes. Prefer serial.

## Timing (R9 tree, 14-shot baseline batch, with a concurrent member Chrome)

| shot | total s | boot s | start s | wait s | frames s | prep s | capture s | png KB | calls | tris |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| start | 68.5 | 4.8 | 6.2 | 2.5 | 0.9 | 0.3 | 52.2 | 919 | 766 | 2165807 |
| hub | 74.5 | 4.5 | 3.6 | 2.5 | 8.4 | 0.3 | 50.6 | 935 | 998 | 2586481 |
| site_n | 81.1 | 4.3 | 3.4 | 2.5 | 0.8 | 0.3 | 69.4 | 811 | 301 | 1509003 |
| site_s | 153.3 | 6.8 | 7.8 | 2.5 | 0.9 | 0.3 | 132.0 | 829 | 314 | 1510981 |
| site_e | 115.0 | 6.6 | 7.8 | 2.5 | 0.8 | 0.3 | 96.5 | 807 | 260 | 1473427 |
| site_w | 177.5 | 6.0 | 5.1 | 2.5 | 0.8 | 0.3 | 143.8 | 782 | 317 | 1508993 |
| chase_start | 146.8 | 6.5 | 4.5 | 2.5 | 6.5 | 0.8 | 125.5 | 957 | 768 | 2175643 |
| chase_hub | 108.0 | 10.5 | 5.8 | 2.5 | 2.2 | 0.0 | 86.2 | 998 | 960 | 2539377 |
| dusk_start | 127.0 | 6.8 | 3.7 | 2.5 | 5.3 | 6.8 | 98.7 | 952 | 772 | 2280263 |
| day_start | 132.2 | 5.9 | 5.9 | 2.5 | 0.8 | 7.8 | 108.8 | 945 | 722 | 2101839 |
| storm_start | 88.3 | 5.9 | 5.8 | 2.5 | 7.3 | 3.5 | 62.7 | 653 | 763 | 2182437 |
| show_hub | 59.3 | 4.6 | 3.0 | 2.5 | 4.9 | 1.3 | 37.0 | 951 | 998 | 2580717 |
| bolt_start | 50.9 | 3.2 | 2.6 | 2.5 | 0.8 | 4.7 | 36.8 | 931 | 763 | 2178725 |
| menu | 7.3 | 4.1 | 0.0 | 1.5 | 0.0 | 0.0 | 1.4 | 1351 | — | — |

`prepMs` on show/bolt is the 690-step / 13-step `frame()` loop + probe + gather. Batch total =
23.2 min. `--menu` is the only cheap shot (7 s); use it to validate any tool change.

## stats10.py + base10_audit.py

```bash
python3 .ultramath/smy30sq63/m13/out/stats10.py previews/base10_*.png --out=/tmp/x.json
PYTHONHASHSEED=0 python3 .ultramath/smy30sq63/m13/scripts/base10_audit.py
```

`stats10.py` is `stats.py` verbatim (only `tool/version` changed) so R8 `base_*`, R9 `r9_*` and
R10 `base10_*` numbers share one ruler (`params` is compared in `out/selftest.mjs`). Definitions:
Rec.709 luma on 8-bit sRGB; `clip_pct` luma≥250; `clip_any_pct` any channel ≥250; `dark_pct`
luma≤10; bands top/mid/bottom thirds + `top20/horizon/bottom20`; `blue_red_ratio` = B̄/R̄;
HSV sat; cyan hue [160,210) sat≥.22 val≥.12; magenta [275,335) same; amber [15,60) sat≥.28;
neon sat≥.45 val≥.55; `hbar` = luma≥150 pixels in horizontal runs ≥24 px and ≥2.5× vertical run
(`share_pct`, `lum_share_pct`, `mean/p95/max_thick_px`, `mean_len_px`); `hbar_bright` same at
luma≥200.

`base10_audit.py` writes `base10_manifest.json` (per-shot record, `command` string =
`node .ultramath/smy30sq63/m13/out/shot10.mjs .ultramath/smy30sq63/m13/previews/base10_<name> <args>`,
sha256 of png/json/net, effective pose, env/render/module snapshots, integrity totals) and
`base10_stats.json` (per-shot stats, per-kind aggregates, `derived` + `verdicts_vs_r10_targets`
for the R10 targets: night median each ≤50 / mean ≤46, mean luma ≤46, clip any <1.2%, T/B
start·hub·site_e ≤1.15, B/R ≤2.1, hbar share ≤3.5% / thickness ≤10 px, storm median ≥38; plus
show/bolt/menu/network/console verdicts).

## Notes for m14 tuning sweeps (runtime injection, no file edits)

- `--eval` runs after day/warp/photo|chase/snap/storm and **before** `--wait`; wrappers survive
  because `update()` calls `env.update(...)` as a method. `--eval-after` runs after the settle
  frames, before the probe; with `--shot=show|bolt` the shot runs first, then your eval-after.
- Environment wrapper (verified R9): wrap `env.update` and post-multiply `env.fog.density`,
  `env.fog.color`, `env.hemi/amb/fillMagenta/fillCyan/sun.intensity`.
  R9-tree `env.tune` = `{nightHemi:1, nightAmb:1, fillScale:1, fogScale:.977, fogColorMul:.85}`;
  `__RSB.env().tune` is live — write `tune.fogScale = 0.90` directly (applyQuality does not re-run
  after boot unless quality changes).
- Sky/materials: `__RSB.env().sky.mat.uniforms.uGlowW.value`, `uShow`, `uFlash`;
  `__RSB.post().final.uniforms.*` (`uCyberAna` 0 = auto in R9, `uStarAmt`, `uExposure`, …);
  `__RSB.post().bloom.strength` is rewritten every frame by main.js — set it inside an
  `env.update` wrapper.
- Wet ground: `__RSB.wetGround.tune.{wetness,refl,ripple}` (R9 `.40/1.25/.30`), or pass
  `tune` at construction in R10; `wetGround.setShow(level)` (R10 m2) is driven by night_show.
- Night show / lightning: `__RSB.nightShow.trigger()`, `__RSB.thunder.trigger(1)`;
  prefer `--shot=show --show-t=<t>` / `--shot=bolt` over hand-rolled eval timing.
- Read-back: `info.envState`, `info.fogDensity`, `info.fogColor`, `info.lights`, `info.envTune`,
  `info.exposure`, `info.post.final`, `info.skyUniforms`, `info.nightShow`, `info.thunder`,
  `info.wetGround`, `info.megacity`, `info.evals`.
- Example: warm key sweep (lower B/R) on the R9 tree with `--eval`:
  ```js
  (() => { const env = window.__RSB.env(); const o = env.update.bind(env);
    env.update = function (...a) { const st = o(...a);
      env.sun.intensity *= 0.85; env.sun.color.setRGB(1.0, 0.86, 0.72);
      env.hemi.intensity *= 0.9; return st; };
    return { wrapped: true }; })()
  ```
  (R10 m1 will expose `tune.nightKeyWarm / nightFillWarm / stormLift` natively; read
  `info.envTune` to confirm.)
