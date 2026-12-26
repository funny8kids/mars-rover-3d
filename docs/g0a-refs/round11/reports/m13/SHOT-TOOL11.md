# SHOT-TOOL11.md — R11 real-machine screenshot tool (m13)

`shot11.mjs` is the Round-11 strict superset of `shot10.mjs` (kept verbatim in
`.ultramath/smy30sq63/m13/out/shot10.mjs`): same headless Chrome 159 + SwiftShader WebGL2 + CDP
path, same 1280×720 std baseline, same options/output/exit codes, plus `--shot=fireworks`
(probe + replay burst-peak frame), `--fireworks-window/-metric/-probe`, and a gather superset for
the R11 modules (fireworks, megacity v6 budget/plan, post v5 uniforms, env show scalars, module
keys). Nothing in `src/`, `public/`, `docs/`, `tools/`, `index.html`, `.scratch/chrome/` was
modified; all work lives under `.ultramath/smy3piz6g/m13/`.

## Files

| path | what |
|---|---|
| `out/shot11.mjs` (= `scripts/shot11.mjs`, byte-identical) | Chrome+CDP capture tool (run this) |
| `out/stats11.py` (= `scripts/stats11.py`) | PIL/numpy stats — **stats10/R9 ruler unchanged** + `fireworks` visibility proxy (new keys only) |
| `scripts/shoot_base11.sh` | the exact 14-shot R10-tree baseline run (sequential) |
| `scripts/base11_audit.py` (= `out/base11_audit.py`) | assembles `audits/base11_manifest.json` + `audits/base11_stats.json` + R11-target verdicts |
| `previews/base11_<name>.{png,json,net.json}` | 14 baseline shots: `start hub site_n site_s site_e site_w chase_start chase_hub dusk_start day_start storm_start show_hub bolt_start menu` |
| `audits/base11_manifest.json` | per shot: files, sha256, bytes, command, effective pose, env/render/module/network/console snapshot, timing, tool capabilities, fireworks snapshot |
| `audits/base11_stats.json` | every stats10 stat + `fireworks` block per shot, per-kind aggregates, `derived` (R11-target verdicts on the R10 tree, R10-brief reproduction check, show/bolt/menu/network/console) |
| `out/selftest.mjs` | deliverable self-test (exit 0 = PASS; no Chrome; includes an in-process mock test of the `--shot=fireworks` probe/replay logic extracted from the real tool source); writes `audits/selftest.json` |
| `SHOT-TOOL11.md` (= `out/SHOT-TOOL11.md`) / `REPORT.md` / `out/README.md` | this document / results + integration notes / file map |

## Requirements / rules

- **Node**: `.scratch/node/bin/node` (v24, global `WebSocket`), **not** the system node.
- **Chrome**: only m13/m14/m16 may launch it; **one Chrome at a time per member**. Measured on
  this box with concurrent member Chromes: 1280×720 capture 73–236 s per shot (base11 batch total
  42 min for 14 shots); `--menu` costs 12.7 s because no WebGL frame is rendered. Quiet box:
  33–60 s per shot.
- **Server**: `tools/serve.py <port>` on `127.0.0.1:5173` (the shared server was reused:
  `host.serverSpawned=false`). If nothing listens on `PORT`, `shot11.mjs` spawns
  `python3 tools/serve.py PORT` in its own process group and kills it on exit; a pre-existing
  server is never touched.
- **Cleanup**: Chrome is spawned `detached:true`; on success/failure/signal/watchdog the tool
  sends `SIGKILL` to the whole process group (`process.kill(-pid)`). Check with
  `ps -eo pid,pgid,etime,comm | rg chrome-headless`.
- Do not run against production builds: `window.__RSB` only exists when
  `import.meta.env?.MODE !== 'production'` (true under `tools/serve.py`).

## Usage

```bash
cd <repo>
NODE=.scratch/node/bin/node
SHOT=.ultramath/smy3piz6g/m13/out/shot11.mjs
PRE=.ultramath/smy3piz6g/m13/previews

# night photo view (same proven command as R9/R10)
$NODE $SHOT $PRE/base11_hub --view=hub --day=0.02 --photo --wait=2500 --net-log

# chase camera (non-photo): same visible scene as the photo view, rover + HUD in frame
$NODE $SHOT $PRE/base11_chase_hub --view=hub --day=0.02 --chase --wait=2500 --net-log

# show climax (R10 behaviour, unchanged): t = 23.0 s, 690 x 1/30 s frames
$NODE $SHOT $PRE/base11_show_hub --view=hub --day=0.02 --photo --wait=2500 --shot=show --show-t=23 --net-log
# R11: pick the program (forwarded to nightShow.trigger(program), A/B/C or 0/1/2)
$NODE $SHOT $PRE/r11_show_hub_B --view=hub --day=0.02 --photo --wait=2500 --shot=show --show-program=B --show-t=20 --net-log

# R11 firework burst-peak frame (same command base11_show_hub uses):
$NODE $SHOT $PRE/r11_fw_hub_B --view=hub --day=0.02 --photo --wait=2500 --shot=fireworks --show-program=B --show-t=23 --net-log
#   → on the R11 integrated tree: probes fireworks activity over [21.8, 23.0] s in 1/30 s frames,
#     replay-triggers the show and lands on the argmax step (burst peak); info.shot.present=true,
#     bestT/bestStep/bestScore/finalScore/replaySteps recorded.
#   → on the R10 tree (no fireworks): falls back to the exact --shot=show timeline and records
#     info.shot.present=false / fallback='show' (this is what base11_show_hub proves).
# override the score if needed:
$NODE $SHOT ... --shot=fireworks --fireworks-metric=counts.active
$NODE $SHOT ... --shot=fireworks --fireworks-probe='fw.counts.active + ns.state.level'

# lightning peak frame (unchanged, R9 peak 0.786628 at age 12 ms)
$NODE $SHOT $PRE/base11_bolt_start --view=start --day=0.02 --photo --wait=2500 --shot=bolt --net-log

# menu cover: no start click, waits for #menu visible + /afterglow.png decoded + fonts.ready
$NODE $SHOT $PRE/base11_menu --menu --wait=1500 --net-log

# storm (night + front pinned 80 m over the view, stormF ≈ 0.93)
$NODE $SHOT $PRE/base11_storm_start --view=start --day=0.02 --photo --wait=2500 --storm \
  --eval='window.__RSB.pinStorm("front", -80)' --net-log

# full 14-shot baseline (≈42 min with contention) + audit
bash .ultramath/smy3piz6g/m13/scripts/shoot_base11.sh
PYTHONHASHSEED=0 python3 .ultramath/smy3piz6g/m13/scripts/base11_audit.py
```

Fast sweeps (`--w=640 --h=360`) are fine for relative tuning, but hbar thickness is in pixels
and luma statistics shift with resolution — judge thresholds only on 1280×720 shots.

### Options

All `shot10.mjs` / `shot9.mjs` options are kept with the same semantics (`--view`, `--day`,
`--warp`, `--photo`, `--chase`, `--menu`, `--snap`, `--storm`, `--wait`, `--frames`, `--frame-ms`,
`--shot=show|bolt`, `--show-t`, `--show-program`, `--bolt-strength`, `--w/--h`, `--quality`,
`--query`, `--port`, `--serve`, `--repo`, `--chrome`, `--timeout`, `--net-log`, `--eval`,
`--eval-file`, `--eval-after`, `--eval-after-file`, `--lenient-eval`, `--probe`,
`--capture-delay`, `--stop-loop`). New in R11:

| option | default | meaning |
|---|---|---|
| `--shot=fireworks` | — | Execute after the settle frames (eval-after slot), like `show`/`bolt`. Requires a night frame and a live night-show (same `trigger` gate as `--shot=show`). See below. `--shot=fireworks` + `--menu` → exit 64. |
| `--fireworks-window=<s>` | 1.2 | Probe window in **show-local seconds** ending at `--show-t`: every 1/30 s frame with `t ∈ [show-t − window, show-t]` is scored; the argmax step is replayed. Range 0.05–15 (else exit 64). |
| `--fireworks-metric=<path>` | (auto) | Dotted path into the fireworks handle (or `nightShow`) used as the activity score, e.g. `counts.active`, `counts.particles`, `state.live`, `showState.particles`. `counts` resolves both an object and a `counts()` function; `state` resolves `nightShow.state`. Bad path syntax → exit 64. |
| `--fireworks-probe='<js>'` | (auto) | Raw JS expression evaluated per probed frame with `(r, fw, ns, t)` in scope; must return a number. Overrides `--fireworks-metric` and the heuristic. Bad syntax → `shot=fireworks` eval fails with `ok:false` / exit 4. |

Exit codes unchanged: `0` ok · `1` setup/server · `2` boot · `3` start · `4` eval / shot-mode
failure · `5` timeout · `6` screenshot failed / blank frame · `64` bad usage.

## How `--shot=fireworks` works (and why)

Capture is **not** a live screenshot of a running game: before `Page.captureScreenshot`,
`--stop-loop` kills the rAF loop and the canvas keeps the frame of the last explicit
`composer.render()` — which is the probe render (`renderer.info.autoReset=false` around one
whole composer pass). Therefore the fireworks shot must leave the game state at the target frame
*before* the probe, and must not rely on rAF timing (same reasoning as `--shot=bolt`).

1. **Handle discovery** (`findFw`, in the page): looks for the m4 fireworks handle at
   `__RSB.fireworks`, `__RSB.fireworksRig`, `__RSB.fx.fireworks`, `__RSB.nightShow.fireworks`,
   `__RSB.env.fireworks`, `__RSB.show.fireworks`, `__RSB.festival.fireworks`,
   `__RSB.neon().fireworks`, then `nightShow.fireworksState` (m5 v3 getter; only when
   `attached !== 0`), then a `fireworks*` own key on `nightShow`. Functions are called
   (twice if the first call returns a function). A `fireworksState`-like object with
   `attached === 0` is treated as absent.
2. **Fallback (R10 tree / no handle)**: `nightShow.trigger(program)` then the exact
   `--shot=show` loop (1/30 s `__RSB.frame(dt)` steps until `state.t >= --show-t`, bail-out if
   the show goes inactive). Returns `{ok, present:false, fallback:'show', triggered, program,
   target, window, steps, state, counts, uShow, envShow, fireworks:null}`.
3. **Probe pass (R11 tree)**: `trigger(program)`, then 1/30 s `__RSB.frame(dt)` steps from
   `t=0` to `--show-t`. A per-frame **score** is computed (priority):
   `--fireworks-probe` expression → `--fireworks-metric` path → `nightShow.state.burst*` →
   `nightShow.counts.{burst,burstLevel,burstEnv,burstAmp,activeBursts,burstsActive,fireworksActive,bursts}`
   → `fw.showState()`/`fw.state` (`active` number/boolean, then burst/live/particles/intensity/level/flash)
   → `fw.counts` **instantaneous activity fields** (`/active|live|alive|current|now|visible|instant|on$/`,
   skipping static keys) → burst-envelope-ish field names → sum of non-static numeric counts →
   `0.001 * nightShow.state.level`. Every probed frame in `[target−window, target]` is scored;
   the max is kept (`bestStep`, `bestT`, `bestScore`).
   Independently, the director's shell timetable is tracked: `nightShow.fireworksState.bursts`
   (or `counts.fwBursts`) increments are recorded (`burstEvents`, `lastBurstT`).
4. **Flat-score fallback**: if the window score never changes (e.g. the m4 `counts` object is a
   static capacity record, or the director is not driving the handle), the shot picks the frame
   closest to **`lastBurstT + 0.30 s`** clamped to `--show-t` (`flat:true, flatPick:'burst+0.30'`
   / `'target'`). m5 v3's `NIGHT_SHOW_FIREWORKS` timetable guarantees a burst at t=21.518 s
   (A) / 22.725 s (B) / 22.5 s (C) inside the default window, so A/B/C all get a fresh burst.
5. **Deterministic replay**: the show is still active at t≈23 s, and `nightShow.trigger()`
   refuses while `active || release > 0`. So the tool calls `nightShow.setEnabled(false)` →
   the R10 release tail (1.4 s = 42 frames, `timing.release`) is stepped out until
   `level≈0 && phase===-1 && active===false`, then `setEnabled(true)` and `trigger(program)`
   again (replayTrigger; if refused, drains up to 260 more frames), then steps exactly
   `bestStep` frames of 1/30 s. The final state must sit on the argmax: `ok` checks
   `state.active === true && |state.t − bestT| < 0.05`; `finalScore` is recomputed and must
   equal `bestScore` for a deterministic handle. The probe render is then the captured frame.

`info.shot` for `--shot=fireworks` carries the `--shot=show` keys (`ok, triggered, program,
target, steps, dt, state, counts, uShow, envShow`) plus `present, fallback, window,
replayTrigger, drainSteps, replaySteps, bestStep, bestT, bestScore, finalScore, minScore,
maxScore, meanScore, samples, peakSeen, flat, flatPick, burstEvents, lastBurstT, fireworks
{counts, state}`. `record.kind` is `"fireworks"`; `record.capabilities` lists
`['menu','chase','show','bolt','fireworks','net-log']`.

Why this is robust for R11 integration: it does not require a specific handle exposure or a
specific `counts` schema. If the coordinator exposes the m4 handle as `__RSB.fireworks`, m5 v3
drives it through `opts.fireworks` (`launch`/`burst` hooks + `setShow`), and m4 exposes live
counts, step 3 finds the real peak; if only m5's `fireworksState` is exposed, step 4 still lands
0.30 s after a scheduled burst; `--fireworks-metric`/`--fireworks-probe` are explicit escape
hatches for m15/m16.

### `--shot=show` / `--shot=bolt` / `--chase` / `--menu`

Unchanged from `shot10.mjs` (see `.ultramath/smy30sq63/m13/SHOT-TOOL10.md` for the full
semantics and pitfalls). One R11 tightening: `--show-t` range 0–120 is now validated for
`--shot=fireworks` too (it was already validated for `--shot=show`). `--show-program=A|B|C|0|1|2`
is forwarded to `nightShow.trigger(p)` for both show modes. Bolt peak: adaptive 2 ms envelope
probe + replay to argmax (measured on the R10 tree: `peakStep 6`, `finalFlash = peakVal =
0.7866278610664876`, `skyFlash === envFlash`).

## Output JSON (`<prefix>.json`) — R10 keys unchanged + R11 superset

One-line summary on stdout: all R10 keys + `shot.present/fallback/bestT/bestScore`.
Full record: `tool:"shot11.mjs", version:3, kind:"view"|"chase"|"show"|"bolt"|"fireworks"|"menu",
ok, prefix, png, json, netJson, bytes, captures, width, height, url, argv, options{...,
fireworksWindow, fireworksMetric, fireworksProbe}, capabilities, timing{...}, host{...},
info{...}, consoleTail`. `<prefix>.net.json` is stamped `tool:"shot11.mjs", version:3`.

`info` keeps every shot10 key and adds:
- `fireworks`: `{present:false}` on the R10 tree; on R11 `{present:true, keys, methods,
  counts, tune, state, group:{visible,children}, intensity?, neon?}` (counts read from
  `handle.counts` object or function, or numeric own fields of a counts-like object).
- `envShowExtra`: `{program, pre, showPhase, dayT, dayHold, stormLift?}` scalar mirrors from
  the env object (env.state's 15 keys are untouched and still captured as `envState`).
- `megacity`: R10 summary + any extra shallow keys returned by `__RSB.megacity()` (v6
  `tune/plan/emissive/nightBudget/kit/...`).
- `post.extra`: shallow JSON-safe extras on the post handle (tune/rolloff props);
  `post.final` auto-appends numeric uniforms plus **clean vec2 / vec3 / vec4 / Color** values
  (shot10 emitted `[x,y,null]` for vec2 and skipped Colors).
- module snapshots extended: `thunder` (+tune/state/keys), `wetGround` (+state/keys, tune
  deep-copied), `skyHolo` (+tune/state/keys), `nightAudio` (+tune/cueKinds/showCueKinds/keys),
  `showBeams` (+keys); `modules.r11` (`fireworks,fireworksRig,megacity,post,env,sky` presence)
  and `modules.fireworks` boolean.
- `setup` gains `{step:'shot-fireworks', ok, value:{present, fallback, triggered, target,
  steps, replaySteps, bestStep, bestT, bestScore, t, phase, level}}`.

## Standard viewpoints & traps (unchanged from R10)

Photo view table = R8/R9/R10 Blender preview set (`warp face = pos − forward·100`; photo camera =
rover + dir(face)·cos(0.22)·8 looking back; orbit 7.807 m, fov 55.05). Chase face table
(`warp face = pos + forward·100`; camera ≈ 8.7 m behind, fov 56):

| view | photo face | chase face |
|---|---|---|
| start | 78, −33.6 | −122, −33.6 |
| hub | 0, −100 | 0, 100 |
| site_n | 0, −75 | 0, −275 |
| site_s | 0, 75 | 0, 275 |
| site_e | 75, 0 | 275, 0 |
| site_w | −75, 0 | −275, 0 |

1. Photo orbit convergence is racy without `--snap` → default 90 steps with `--view/--warp`.
2. Raw START heading puts the photo orbit inside the gate → always use `--view=start`.
3. Photo mode freezes `elapsed`; all simulation progress is explicit `frame()` steps.
4. `--chase` stops the rAF loop before `--snap` → deterministic.
5. `--shot=show|bolt|fireworks` run in eval-after (after the 6 settle frames); never put them in
   `--eval` (the settle frames would decay the flash / advance the show).
6. `--quality` must be written before page scripts load.
7. `--net-log` `canceled` ≠ failed (an aborted audio preload is reported separately).
8. Concurrency: another Chrome roughly halves SwiftShader speed; base11 ran 73–236 s per
   capture under contention. Prefer serial; watchdog default 600 s/shot.

## Timing (R10 tree, 14-shot base11 batch, 2026-12-26, concurrent member Chromes)

| shot | total s | boot s | start s | wait s | frames s | prep s | capture s | png KB | calls | tris |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| start | 148.4 | 6.1 | 4.6 | 2.5 | 0.9 | 9.4 | 124.4 | 917 | 739 | 2111011 |
| hub | 265.8 | 8.4 | 6.2 | 2.5 | 11.6 | 0.3 | 236.2 | 905 | 977 | 2528764 |
| site_n | 205.3 | 7.5 | 5.9 | 2.5 | 0.9 | 0.3 | 187.8 | 791 | 229 | 1389665 |
| site_s | 170.9 | 14.1 | 9.7 | 2.5 | 0.9 | 0.3 | 142.9 | 815 | 230 | 1388786 |
| site_e | 168.9 | 9.3 | 7.0 | 2.5 | 0.9 | 0.3 | 148.2 | 792 | 237 | 1406037 |
| site_w | 222.6 | 9.4 | 8.3 | 2.5 | 0.9 | 0.3 | 200.3 | 761 | 294 | 1441439 |
| chase_start | 195.5 | 10.0 | 7.5 | 2.5 | 1.0 | 0.0 | 173.9 | 951 | 745 | 2108089 |
| chase_hub | 147.1 | 11.2 | 6.7 | 2.5 | 1.0 | 7.1 | 113.7 | 959 | 937 | 2471942 |
| dusk_start | 203.5 | 9.3 | 7.3 | 2.5 | 0.9 | 15.0 | 167.3 | 977 | 740 | 2218253 |
| day_start | 160.0 | 7.1 | 5.3 | 2.5 | 0.9 | 4.7 | 139.0 | 948 | 696 | 2031285 |
| storm_start | 160.2 | 7.7 | 4.2 | 2.5 | 9.5 | 0.3 | 135.4 | 683 | 740 | 2114883 |
| show_hub | 170.4 | 5.4 | 4.6 | 2.5 | 24.6 | 0.7 | 121.6 | 927 | 975 | 2513282 |
| bolt_start | 106.4 | 6.1 | 3.9 | 2.5 | 4.9 | 13.9 | 72.7 | 906 | 745 | 2099661 |
| menu | 12.7 | 7.6 | 0.0 | 1.5 | 0.0 | 0.0 | 3.3 | 1352 | — | — |

`capture s` is `timing.shotMs` (Page.captureScreenshot). `prep s` is `timing.prepMs` (eval-after
shot-mode frames + probe + gather + stop-loop). `show_hub` on the R10 tree ran the fallback
(690 frames ≈ 0.7 s prep, `present:false`). Batch total = 42.3 min (heavy contention).

## stats11.py + base11_audit.py

```bash
python3 .ultramath/smy3piz6g/m13/out/stats11.py previews/base11_*.png --out=audits/x.json
PYTHONHASHSEED=0 python3 .ultramath/smy3piz6g/m13/scripts/base11_audit.py
```

`stats11.py` is a strict superset of `stats10.py`: `PARAMS` is byte-identical and every stat10
key/value is unchanged (selftest asserts this on `base11_hub.png` against
`.ultramath/smy30sq63/m13/out/stats10.py`). Definitions: Rec.709 luma on 8-bit sRGB; `clip_pct`
luma≥250; `clip_any_pct` any channel ≥250; `dark_pct` luma≤10; bands top/mid/bottom thirds +
`top20/horizon/bottom20`; `blue_red_ratio` = B̄/R̄; HSV sat; cyan/magenta/amber/neon windows;
`hbar` (luma≥150 horizontal runs ≥24 px and ≥2.5× vertical) + `hbar_bright` (luma≥200).

New in R11 (`params_ext.fireworks`, per-image key `fireworks`): a fireworks-visibility proxy over
the **top 60 % rows**:
- `spark_pct` / `spark_roi_pct` / `spark_pixels`: pixels with `luma ≥ 110`, `sat ≥ 0.22`,
  `val ≥ 0.45` and `luma − row-local 31×31 box mean ≥ 30` (small high-contrast saturated
  points against the local background).
- `hot_pct`: pixels with `luma ≥ 200` in the ROI.
- `clusters`, `cluster_max_px`, `cluster_p95_px`, `cluster_big_pixels`: 4-connected components
  of the spark mask, size ≥ 8 px (row-run union-find, deterministic).
The absolute numbers include city neon/windows in the ROI, so the **useful fireworks signal is
the delta against the base11 same-view frame** (R10 tree, no fireworks) plus `info.fireworks`
counts/draws and the `--shot=fireworks` shot payload — R11 show frames should raise `spark_pct`
/`clusters` and show burst clusters where base11 has none.

`base11_audit.py` writes `base11_manifest.json` (per-shot record; `command` =
`node .ultramath/smy3piz6g/m13/out/shot11.mjs .ultramath/smy3piz6g/m13/previews/base11_<name> <args>`;
sha256 of png/json/net; effective pose; env/render/module snapshots incl. `fireworks`,
`envShowExtra`, `post.extra`; tool capabilities; `fireworks_snapshot`; integrity totals) and
`base11_stats.json` (per-shot stats, per-kind aggregates, `derived`: R11-target verdicts on the
R10-tree baseline, `vs_r10_brief_night` reproduction check, `chase`, `storm`, `dusk`, `day`,
`show` (fireworks fallback + image proxy), `bolt`, `menu`, `fireworks_probe`, `network`,
`console`, `integrity`).

R11 targets referenced by the audit (`derived.*.verdicts_vs_r11_targets`): night median each
≤ 50, median mean ≤ 46, mean mean ≤ 46, clip_any max < 1.2 %, T/B start/hub/site_e ≤ 1.25,
chase T/B ≤ 1.15, B/R every view ≤ 2.1, hbar share max ≤ 3.5 % / mean thickness max ≤ 10 px,
storm median ≥ 38.

## Compatibility with the delivered m4 / m5 R11 modules (checked 2026-12-26)

- `m4/out/fireworks.js` exposes `get state()` returning a persistent `{active, level, phase,
  program, t, cycle, pre, burst, bursts, fired, gate, key}` snapshot where `active` is the
  **continuous burst-brightness envelope** ("so a peak-seeking capture lands on the brightest
  shell") and `counts.activeBursts / counts.burstsFired` are live/cumulative. The tool's default
  score therefore picks `fw.state.active` directly (priority 3 in step 3) — no `--fireworks-metric`
  is needed when the handle is exposed; `info.fireworks.state` records the snapshot at the
  captured frame, `info.fireworks.counts` records `draws=1, tris=6504, activeBursts, burstsFired,
  showT, program, ...`.
- `m5/out/night_show.js` v3 passes the exact show clock as the 5th argument
  (`fireworks.setShow(level, phase, program, pre, tt)`), exposes `fireworksState
  {attached, active, program, table, launches, bursts, nextLaunch, nextBurst}` and counts
  `fireworks/fwShows/fwLaunches/fwBursts/cuesFirework/cuesBurst`. The tool's `findFw` accepts
  `__RSB.fireworks` first and falls back to `nightShow.fireworksState` when `attached != 0`;
  the flat-score fallback tracks `fireworksState.bursts` increments. Replay resets both sides
  identically: `setEnabled(false)` → 1.4 s release tail → m5 `driveAll(0,...)` → m4 `setShow(0)`
  resets its show clock (`clockStarted=false`) → `setEnabled(true)` → `trigger(program)` restarts
  at t=0 with the same program, so `finalScore == bestScore` is expected bit-for-bit.

## Notes for m14 / m15 / m16 (R11 integrated tree)

- **Fireworks on the integrated tree**: run
  `shot11.mjs <prefix> --view=hub --day=0.02 --photo --wait=2500 --shot=fireworks --show-program=B --show-t=23 --net-log`
  (also `--view=start`, `--show-program=C`, `--chase`). Check `info.shot.present === true`,
  `info.shot.ok === true`, `info.shot.bestT`, `replaySteps === bestStep`,
  `|finalScore − bestScore| < 1e-6`, `info.fireworks.present === true`, and `info.neon`/
  `info.fireworks.counts` for draw/tris (`info.frameStats` has the whole-composer totals; the
  fireworks module's own budget is in its counts/selftest).
- **If the default score is flat** (handle counts are static): either expose live counts on the
  handle, or pass `--fireworks-metric=<live field>`; both fallback paths still land after a
  scheduled burst (m5 v3 timetable: A 21.518 / B 22.725 / C 22.5 s burst inside the default
  `[21.8, 23.0]` window; use `--show-t=23.6 --fireworks-window=1.5` to catch A's 23.018 shell).
- **Program switch (show, fixed t)**: `--shot=show --show-program=B --show-t=20` (B climax from
  17.92 s; C climax from 22.4 s). `state.program` is 0/1/2 in `info.shot.state`.
- **Day/dusk R11 regression**: compare `base11_day_start` / `base11_dusk_start` (this baseline,
  R10 tree, shot11) with the integrated R11 shots of the same commands: day must be
  bit-identical (or luma Δ = 0), dusk luma Δ ≤ 1.
- **Runtime lever sweeps (m14)**: `--eval` runs after day/warp/photo|chase/snap/storm and before
  `--wait`; `--eval-after` runs after the settle frames, before shot modes. `info.envTune`,
  `info.post.final` (all numeric/vec uniforms), `info.megacity` extras and `info.fireworks`
  expose the R11 keys without editing the tool. Example: mutate
  `__RSB.post().final.uniforms.<newKey>.value` or wrap `env.update`.
- **Metrics for m15/m16**: `python3 out/stats11.py <png>... --out=x.json` gives all base11
  stats + `fireworks.{spark_pct,hot_pct,clusters,...}`; `image_stats(path)` is importable.
