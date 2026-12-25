# m4 — `night_audio.js` v2 (Round 10): multi-form thunder, layered rain + gusts, show-cue 2.0

**STATUS: READY** — deliverable, 316-check selftest, strict WebAudio audit, R9-equivalence audit,
m5 contract probe and microbenchmark all exit 0. No repo file outside `.ultramath/smy30sq63/m4/`
was touched. Real-browser auditioning was not possible for m4 (Chrome launch is restricted to
m13/m14/m16); behaviour is verified in Node against a strict WebAudio stub, a spec-rule parameter
audit, and the actual R9 module. See "Limits / leftovers".

---

## 1. Deliverables

| Path | What it is |
|---|---|
| `out/night_audio.js` | v2 module `createNightAudio(opts = {})` (named + default export), zero deps, zero audio assets, 1204 lines / 52,175 B. Integrated location: `src/audio/night_audio.js` (drop-in replacement). |
| `out/selftest.mjs` | Node selftest: **316 checks, 316 passed, exit 0**, prints one-line JSON. Run: `.scratch/node/bin/node .ultramath/smy30sq63/m4/out/selftest.mjs`. |
| `scripts/audio_graph_audit.mjs` | Independent strict audit: 600 s simulated session (36,000 frames), validates every AudioParam call (finite values, t ≥ 0, exponential targets > 0, cancel/insert ordering), fixed graph, counter invariants. exit 0. |
| `scripts/r9_equivalence_audit.mjs` | Imports the checked-in **R9 module** (`src/audio/night_audio.js`, read-only) and compares buffers, roll-thunder schedules, rain outputs and cue automation: 14/14 checks. exit 0. |
| `scripts/m5_mock_probe.mjs` | Replays m5's night_show v2 cue sequence (`pre`/`start`/`peak`/`end` × programs 0/1/2) against the module. exit 0. |
| `scripts/microbench.mjs` | JS-side scheduling cost (record-free stub): update / thunder / cue. exit 0. |
| `scripts/contract_static.py` | Static contract mirror of m15's `contract_static` (markers/forbidden/imports/random/numbers). |
| `scripts/run_audits.sh` | Re-runs every audit into `audits/`. |
| `audits/*.log`, `audits/sha256.txt` | Logs of all of the above + sha256 of deliverables/scripts. |

No GLB / GLSL / textures / draws / tris apply (pure WebAudio module; ESSL N/A).

---

## 2. API — R9 contract strict superset

```js
createNightAudio(opts = {}) -> {
  update(dt, elapsed, state),   // R9: rain gains + master + flash edges; v2: 4 rain layers + squall
  thunder(strength = 1, form?, pan?),   // R9 call shape unchanged (default = roll); v2 forms/pan
  showCue(kind, program?),      // R9 'start'|'peak'|'end' verbatim; v2 'pre' + program A/B/C
  setEnabled(b), setVolume(v), dispose(),
  counts,                       // 42 keys: R9's 25 (same names/meaning) + 17 v2 keys
  tune,                         // v2: {master,rainHiss,rainLow,rainMid,rainHigh,thunder,cue,pan} = 1
  showCuePre: true,             // v2 capability flags for m5 night_show v2
  showCueKinds: ['pre','start','peak','end','A','B','C'],   // frozen array
}
```

- `opts` (unchanged from R9, all optional): `seed` (uint32, default `0x20770915`), `context`,
  `getContext`, `getFlash`, `isMuted`, `volume`, `enabled`.
- **R9 return keys** `update, thunder, showCue, setEnabled, setVolume, dispose, counts` all kept;
  extras: `tune`, `showCuePre`, `showCueKinds`. Exports: `createNightAudio` named + default.
- **R9 counts keys (all 25, same semantics)**: `available, enabled, muted, running, frames,
  updates, nodes, bufferBytes, sampleRate, volume, thunders, autoThunders, cues, lastCue,
  rainGain, rainLowGain, masterGain, visibility, gust, flash, lastThunderStrength,
  lastThunderDelay, lastThunderDur, lastThunderCutoff, lastThunderCutoffLo` (booleans:
  available/enabled/muted/running).
- **v2 counts keys (+17, total 42, all finite numbers or booleans — probe-safe)**:
  `rainMidGain, rainHighGain, squall, rainLayers (=4), hasPanner, thunderNear, thunderFar,
  thunderRoll, lastThunderForm (0 none / 1 near / 2 far / 3 roll), lastThunderPan,
  cuesStart, cuesPeak, cuesEnd, cuesPre, cuesA, cuesB, cuesC`. `lastCue`: 0 none / 1 start /
  2 peak / 3 end / 4 pre / 11 A / 12 B / 13 C.
- No imports at all (WebAudio globals only — not even `three`); no `Math.random`, `Date.now`,
  `performance.now`; no audio-file extensions; no `new Audio(`.

---

## 3. Fixed node graph & budgets (R9 → R10)

`createNightAudio` builds the graph lazily on the first `update`/event and **never creates another
node** — `update`, `thunder`, `showCue` and `scheduleThunder` only write AudioParams (verified by
static body scan + selftest/stress/audit: `ctx.created` stays 61 across 20,000 frames, 300+
thunders, 60+ cues and the 600 s audit session).

| Group | R9 nodes | v2 nodes | Construction |
|---|---|---|---|
| master gain | 1 | 1 | `0.22 × volume × enabled × !muted × tune.master` (setTargetAtTime tc 0.06 s) |
| rain hiss | 4 | 4 | 2 s loop white noise → HP 650 Hz Q 0.7 → BP 2.2 kHz Q 0.5 → gain |
| rain curtain | 3 | 3 | same buffer @0.83 s offset → LP 420 Hz Q 0.6 → gain |
| **rain patter (v2)** | — | 3 | same buffer @0.31 s → BP 1.05 kHz Q 0.9 → gain |
| **rain sizzle (v2)** | — | 3 | same buffer @1.37 s → HP 3.8 kHz Q 0.7 → gain |
| thunder boom pool | 9 (3×src,LP,gain) | 9 | 4 s looping brown noise → LP Q 0.7 (seeded 120 Hz) → boom gain |
| **thunder crack pool (v2)** | — | 9 (3×src,BP,gain) | 2 s looping white noise → BP Q 0.9 (2200 Hz rest) → crack gain |
| **per-voice StereoPanners (v2)** | — | 3 (0 if unavailable) | each fed by boom+crack gain → master |
| show chord | 13 (6 osc,6 gain,LP) | 17 (8 osc,8 gain,LP) | 1 triangle + 7 sawtooth → shared LP Q 0.8 → master |
| show drums | 6 (3 osc,3 gain) | 6 | 3 sine kicks → master |
| show swell | 3 (src,BP,gain) | 3 | rain buffer → BP 1400 Hz Q 0.7 → gain → master |
| **total** | **39** | **61** (58 without panners) | 23 gain + 13 biquad + 11 buffer source + 11 osc + 3 panner |

- Persistent sources/oscillators: 11 buffer sources (4 rain + 3 boom + 3 crack + 1 swell) + 11
  oscillators (8 chord + 3 drums) = **22**, started once each in `buildGraph()`, stopped once each
  in `dispose()` (R9: 15). Panners + master are disconnected; an owned context is closed, an
  external context (GameAudio) is left open.
- PCM buffers: unchanged — 2 s white (96,000 samples @48 kHz) + 4 s brown (192,000 samples),
  mono Float32 = **1,152,000 B (1.10 MiB)**, zero audio files. Same seed → **byte-identical to
  R9** (FNV hashes for seed `0x1234ABCD`: rain `0x2900386c`, thunder `0xb793db50`; audited).
- StereoPanner fallback: if `ctx.createStereoPanner` is missing or throws, the graph builds
  **58 nodes** (mono, gain 23 / filter 13 / source 11 / osc 11), `counts.hasPanner=false`, pan is
  still clamped/recorded in counts, no throw. `counts.nodes` reports the actual count.
- Zero per-frame allocation: `update`/`thunder`/`showCue`/`scheduleThunder` bodies contain no
  `new`, no arrow, no object/array literal, no template string (static scan in selftest).

---

## 4. Rain: 4 layers + gust + v2 squall

```
wet    = max(nightF, 0.7·duskF) · (1 − 0.5·stormF)                         (R9 exact)
gust   = state.gust if finite, else 0.55–1.00 @ 0.15 Hz                     (R9 exact envelope)
         raw = 0.6 sin u + 0.4 sin(2u + 1.1), u = 2π·0.15·t, normalised to GUST_RAW_MIN/SPAN
squall = 0.80–1.00 @ 0.047 Hz: 0.80 + 0.20·(0.5 + 0.5·sin(2π·0.047·t + 0.7))  (v2)

hiss    gain = 0.10  · wet · gust                          · tune.rainHiss   (R9 formula, exact)
curtain gain = 0.06  · wet · gust                          · tune.rainLow    (R9 formula, exact)
patter  gain = 0.045 · wet · (0.35 + 0.65·gust) · squall    · tune.rainMid    (v2 mid body)
sizzle  gain = 0.032 · wet · gust² · squall                 · tune.rainHigh   (v2 gust-sensitive top)
```

- R9's `rainGain` and `rainLowGain` outputs are bit-identical to R9 over a 600-frame
  day/dusk/storm/mixed/`state.gust` sweep (audited: max Δ ≤ 1e-15). New layers are reported in
  `counts.rainMidGain`, `counts.rainHighGain`, `counts.squall`.
- Full-night ranges (pre-master; ×0.22 master): hiss 0.055–0.100, curtain 0.033–0.060,
  patter 0.0255–0.045, sizzle 0.0077–0.032. Day = 0 exactly. Dusk (wet 0.7) and storm night
  (wet 0.5) scale all four layers by `wet`.
- Smoothing: `setTargetAtTime` tc 0.30 s with a 4e-4 dead-band on all four gains (no automation
  spam, constant graph). `state.gust` overrides the internal gust envelope when provided.
- Gust design effect: the two new layers carry the "阵风" character — the mid layer breathes
  with `0.35+0.65·gust`, the high sizzle layer with `gust²` (so a gust swings the top end ×3.3),
  and the 0.047 Hz squall adds a slow 21 s swell on top of the 0.15 Hz gust.

---

## 5. Thunder v2 — near / far / roll + optional stereo pan

`thunder(strength = 1, form?, pan?)`; also accepts `thunder(strength, {form, pan})` and
`thunder(strength, pan)` (numeric 2nd arg = pan). Unknown form string / bad arg → `false`, no
side effects, no counters/nodes moved. Strength clamped 0.05–1.5, non-number/NaN → 1 (R9).

| form (code) | delay | dur | low-pass fHi → fLo | attack | peak (s=1) | crack transient | envelope | rate |
|---|---|---|---|---|---|---|---|---|
| **near** (1) | 0.04–0.30 s | 1.0–2.4 s | 220–480 → 70–180 Hz | 0.012–0.040 s | 1.05·s | 0.16–0.40 s, BP 1900–2800 → 420–720 Hz, peak 0.62·s, atk 0.004–0.012 s | 5 exp stages (fast decay + secondary burst) | 1.05–1.30 |
| **far** (2) | 0.8–3.0 s | 2.8–5.2 s | 70–115 → 42–81 Hz | 0.22–0.60 s | (0.42–0.62)·s | none | 4 exp stages (slow rolling swells) | 0.62–0.88 |
| **roll** (3, default) | 0.3–1.5 s | 1.4–3.2 s | 110–160 → 90–131 Hz | 0.05–0.10 s | 0.95·s | none | 4 exp stages @ 0.34/0.48/0.74/1.00·dur | 0.82–1.18 |

- **R9 exactness**: roll uses the R9 formulas and the same 4 mulberry32 draws in the same order
  (`delay, dur, fHi, fLo+attack`) on the same pool (round-robin 3 voices). Verified against the
  actual R9 module: 8-call schedules identical for 3 seeds (exact `===`), and the selftest embeds
  the R9 literal for seed `0x1234ABCD` (first: delay 1.1480874842964113, dur 2.5329509320924988,
  cutoff 145.88449384551495, cutoffLo 97.14506428887697; second: 0.7901240039616824,
  2.5360495447949507, 126.48697191849351, 97.83229685217451).
- **Near crack**: a second pre-built chain per voice (white noise → bandpass Q 0.9 → gain, 3
  nodes × 3 voices) is scheduled only for near strikes; non-near strikes cancel and silence it so
  a reused voice never leaks a tail.
- **Auto form (flash edges in update)**: same rising-edge rule as R9 (`>0.04` threshold crossing or
  jump `> 0.2` on residual glow), R9 strength `0.55 + 0.45·flash`. Form is deterministic from a
  dedicated stream: `flash ≥ 0.7` → near 55% / roll 45%; `0.35 ≤ flash < 0.7` → roll 65% / far
  20% / near 15%; `flash < 0.35` → far 55% / roll 45%. Optional `state.thunderForm`
  (`'near'|'far'|'roll'`) overrides the pick (hook for m3 v2 lightning classes). No plateau or
  decay retrigger; zero nodes created inside update.
- **Stereo pan (optional)**: each voice has its own `StereoPannerNode` (when the context provides
  `createStereoPanner`). Explicit pan = finite number clamped to [−1, 1] (× `tune.pan`); `'auto'`
  draws a deterministic pan from a dedicated stream with form spread: near ±0.72, roll ±0.45,
  far ±0.35. `thunder(strength)` without pan stays centred (pan 0, R9 mono-compatible); flash
  auto-thunders always use auto pan. Pan is scheduled with `cancelScheduledValues(now)` +
  `setValueAtTime(pan, t0)` on the strike's voice (so overlapping strikes on different voices
  keep independent pans). `counts.lastThunderPan` records the applied pan.
- Counters: `thunders` = all strikes; `autoThunders` = flash-driven; `thunderNear/Far/Roll`
  partition `thunders` (invariant checked); `lastThunderForm`, `lastThunderPan`.

---

## 6. Show cues 2.0 (R9 verbatim + pre + program signatures)

`showCue(kind, program?)` — unknown kinds return `false` with no counters/nodes moved. All cues
play on the same fixed synth pool (8 chord voices + 3 kick drums + 1 swell); one cue ≈ 1.15–2.20 s.

| kind | code | notes (Hz, ascending) | kicks (s) | chord LP sweep (Hz) | swell | dur |
|---|---|---|---|---|---|---|
| `start` (R9) | 1 | D3 146.83, D4 293.66, F4 349.23, A4 440, D5 587.33 (5) | 0.00, 0.34 (2) | 320 → 2400 → 700 | 0.050 | 1.70 |
| `peak` (R9) | 2 | D3, D4, A4, D5 587.33, F5 698.46, A5 880 (6) | 0.00, 0.26, 0.52 (3) | 420 → 3200 → 900 | 0.065 | 1.80 |
| `end` (R9) | 3 | D3, D4, A4, D5 (4) | 0.00, 0.46 (2) | 300 → 1800 → 520 | 0.050 | 1.90 |
| `pre` (v2) | 4 | D5 587.33, A5 880, D6 1174.66 (3) | — (0) | 700 → 2100 → 620 | 0.030 | 1.15 |
| `A` cyan tide (v2) | 11 | D4 293.66, A4 440, D5 587.33, E5 659.25, F#5 739.99, A5 880, D6 1174.66 (7) | 0.00, 0.28, 0.56 (3) | 480 → 3600 → 1100 | 0.060 | 2.05 |
| `B` magenta storm (v2) | 12 | B2 123.47, B3 246.94, D4 293.66, F#4 369.99, B4 493.88, D5 587.33, F5 698.46 (7) | 0.00, 0.22, 0.44, 0.66 (4) | 260 → 2200 → 420 | 0.075 | 2.15 |
| `C` white-hot finale (v2) | 13 | D3 146.83, D4 293.66, A4 440, D5 587.33, F#5 739.99, A5 880, D6 1174.66, A6 1760 (8) | 0.00, 0.20, 0.40, 0.60 (4) | 380 → 4600 → 900 | 0.085 | 2.20 |

- **R9 exact**: `showCue('start'|'peak'|'end')` with no program produces the identical note
  pitches, starts, lengths, gains, kick times, chord-filter sweep, swell automation and
  `lastCue` codes 1/2/3 as R9 (event-array comparison against the R9 module: identical).
  Notes: 0.0001 → amp at 16% len → 0.55·amp at 62% → 0.0003; kick 104→42 Hz in 0.17 s, gain
  0.0001→0.62 in 6 ms→0.0005 at 0.44 s (all × `tune.cue`).
- **Dispatch** (aligned with m5's published contract):
  - `program` accepts m5's ints `0/1/2` = A/B/C and strings
    `'A'|'B'|'C'|'a'|'b'|'c'|'cyan'|'tide'|'magenta'|'storm'|'white'|'whitehot'|'finale'|'programA'…
    'showA'|'startA'…`.
  - `showCue('start', program)` → program signature cue (codes 11/12/13), i.e. `start+0→A`,
    `start+1→B`, `start+2→C`; `showCue('start')` → R9 start.
  - `showCue('peak'|'end'|'pre', program)` → R9 peak / R9 end / v2 pre (program ignored).
  - `showCue('A'|'B'|'C'|0|1|2)` or `showCue('program'|'theme', program)` → program signature.
  - `showCue('preA'|'preB'|'preC'|'tick')` → pre cue.
- Counters: `cues` (all successful cues), `cuesStart/Peak/End/Pre/A/B/C`, `lastCue` code.

---

## 7. `tune` (v2, defaults 1 → exact R9 levels)

`tune = { master, rainHiss, rainLow, rainMid, rainHigh, thunder, cue, pan }` — all default **1**.
Each knob is read live (every update / schedule): finite ≥ 0, capped at 4×; negative/NaN/other
falls back to 1. `master` multiplies the 0.22 bus; rain knobs multiply their layer formulas;
`thunder` scales scheduled boom/crack peaks (0 is clamped to 1e-4 so exponential-ramp targets stay
> 0); `cue` scales note/kick/swell amplitudes (same 1e-4 floor); `pan` scales pan (0 = mono).
Verified in selftest: values 0.5/2/0/… produce the expected gains, `tune` mutation needs no
re-init, invalid values fall back.

---

## 8. Determinism & robustness

- No `Math.random` / `Date.now` / `performance.now` anywhere (static check on comment-stripped
  code); three independent mulberry32 streams derived from `seed` (schedule `seed^0x51ED270B`
  — R9 stream unchanged; auto-form `seed^0x3C7A19D5`; auto-pan `seed^0x6D1F0C4B`), plus the two
  R9 buffer streams (`seed^0xA53C9E1D`, `seed^0x02F6E2B1`).
- Same seed → identical full event signature (all AudioParam events incl. times/forms/pans/cues)
  and byte-identical buffers; different seed differs (selftest + audit).
- No AudioContext (Node): every entry point (`update`, all thunder forms/pans, all cues,
  `setEnabled`, `setVolume`, `dispose`, `tune` mutation) is a finite-count no-op; `thunder` /
  `showCue` return `false`; event counters stay 0; counts stay finite. `createNightAudio(null)`
  tolerated.
- Throwing `getFlash` / `isMuted` / `getContext` are caught (flash reads 0, mute reads false,
  provider waits); `getContext` returning `null` waits without creating its own context and
  attaches when the provider later returns one; invalid `context` object falls back to
  no-op/global; `globalThis.AudioContext` owned context is created lazily, resumed with
  frame-throttled retries when suspended, and closed exactly once on dispose.
- Malformed `dt`/`elapsed`/`state` (NaN/strings/Infinity) tolerated; counts stay finite.

---

## 9. Audit results (all run from `.ultramath/smy30sq63/m4/`)

| Check | Command | Result |
|---|---|---|
| syntax | `.scratch/node/bin/node --check out/night_audio.js out/selftest.mjs` | PASS (`audits/node_check.log`) |
| selftest | `node out/selftest.mjs` | **316/316 checks, exit 0** (`audits/selftest.log`) |
| strict WebAudio audit | `node scripts/audio_graph_audit.mjs` | ok true, 0 errors — 600 s / 36,000 frames / 547 thunders (168 near, 105 far, 274 roll; 194 auto) / 33 cues, 61 nodes, 121.2 ms wall (`audits/audio_graph_audit.log`) |
| R9 equivalence | `node scripts/r9_equivalence_audit.mjs` | **14/14** — buffers identical (3 seeds), 8-call roll schedules identical (3 seeds), 600-frame weather sweep max Δ ≤ 1e-15, cue automation identical, R9 graph roles all present (`audits/r9_equivalence_audit.log`) |
| m5 mock probe | `node scripts/m5_mock_probe.mjs` | ok true — 3 cycles: `pre→4, start→11/12/13, peak→2, end→3`; cues 12, pre 3, A/B/C 1 each, start/peak/end 3 each; 61 nodes (`audits/m5_mock_probe.log`) |
| microbench (Node, record-free stub) | `node scripts/microbench.mjs` | update 129 ns/call (200k), thunder 0.72 µs/call (20k), cue 1.22 µs/call (5k), 61 nodes (`audits/microbench.log`) |
| static contract | `python3 scripts/contract_static.py` | R9 markers 16/16, v2 markers 20/20 (near/far/roll/pan/stereo/createStereoPanner/squall/pre/program/showCuePre/showCueKinds/thunderForm/tune/…), forbidden 0, imports [], random 0, numbers 0.22/2200/0.10 present (`audits/contract_static_r10.log`) |
| check-js | `tools/qa/check-js.mjs --roots .ultramath/smy30sq63/m4/out --verbose` | PASS 2/2 files, 0 syntax/missing/cycles (`audits/check_js.log`) |
| m15 runtime probe | `.scratch/node/bin/node .ultramath/smy2mscs2/m15/out/runtime_probe.mjs .ultramath/smy30sq63/m4/out/night_audio.js` | `ok:true`, `noopOk:true`, returnKeys = R9 7 + `tune`,`showCuePre`,`showCueKinds`, counts 42 keys finite (`audits/m15_probe_r10.log`) |

Selftest coverage (316 checks): static rules; no-context no-op; lazy 61-node graph + node mix +
buffers + filter/osc constants + topology (4 rain layers/offsets, per-voice boom+crack+panner,
8 chord + 3 drum + swell); 120-frame formulas (R9 hiss/curtain + v2 patter/sizzle + squall) and
AudioParam tracking; day/dusk/storm/mixed/state.gust; master/setVolume/isMuted/setEnabled; all 8
`tune` knobs incl. invalid/0/4× cap; roll R9 ranges + event shape; R9 literal schedule + R9 buffer
hashes; near/far ranges + envelopes + crack sweep + panner time; aliases/object/numeric-pan/auto
pan/clamps/unknown; tuner-scaled thunder peaks; round-robin voice pans; full determinism;
flash edges + strength + auto form/pan + `state.thunderForm` + `state.flash` fallback + 60-edge
auto-form variety; all 7 cue tables with note/count/pitch/beat/sweep/swell checks + dispatch
matrix + 21 alias calls + counters + unknown kinds + `tune.cue`; m5 numeric-program matrix;
malformed args; suspended resume; getContext (late attach, invalid object, throwing callbacks);
global AudioContext own/close; panner fallback (missing + throwing) 58-node graph; dispose
(external open, 22 stopped, panners+master disconnected, post-dispose no-ops); 20,000-frame
stress (`304` thunders / `61` cues, < 5 s).

---

## 10. Budgets

| Resource | R9 | R10 v2 |
|---|---|---|
| draws / tris / textures | 0 / 0 / 0 | 0 / 0 / 0 |
| audio assets | none | none (PCM generated) |
| WebAudio nodes | 39 (16 gain, 8 filter, 6 src, 9 osc) | **61** (23 gain, 13 filter, 11 src, 11 osc, 3 panner) / 58 fallback |
| persistent sources/oscs | 15 | 22 |
| PCM buffers | 1,152,000 B | 1,152,000 B (identical) |
| nodes created after init | 0 | 0 (selftest + 20k stress + 600 s audit) |
| per-frame JS (Node stub) | — | 129 ns/update; 0.72 µs/thunder; 1.22 µs/cue |
| real-browser CPU | — | not measured (Chrome restricted); 11 looping sources + 11 oscs + 13 biquads + 23 gains + 3 panners, all behind zero-gain envelopes |

No quality tiers (audio has no draw budget); `setEnabled(false)` / `setVolume(v)` / `tune.*` can
trim at runtime.

---

## 11. Integration notes (coordinator)

1. **Copy** `out/night_audio.js` → `src/audio/night_audio.js`. `main.js` wiring needs no change:
   `createNightAudio({ getFlash: () => env?.flash || 0, isMuted: () => audio.muted,
   getContext: () => audio.ctx || null })`, `nightAudio?.update(dt, elapsed, st)` already match
   the v2 surface. `nightAudio.counts` is exposed via `__RSB.neon.audio` — all 42 keys finite.
2. **m5 `night_show.js` v2** is already aligned (see m5's board note f1 and my note f5): the
   handle exposes `showCuePre: true` and `showCueKinds: ['pre','start','peak','end','A','B','C']`,
   and `showCue('pre', program)` works for program 0/1/2. `showCue('start', program)` selects the
   program cue (A→11 cyan add9 / B→12 B-minor storm / C→13 D-major finale); `peak` and `end`
   stay the R9 peak/end regardless of program; `showCue('start')` (no program) is the exact R9
   start. m5 can therefore call `audio.showCue(kind, program)` unconditionally.
3. **m3 `thunder_lightning.js` v2**: keep writing `env.flash` (and/or `state.flash`) as in R9 —
   rising edges auto-fire thunders (R9 strength formula). Optional: set `state.thunderForm =
   'near' | 'far' | 'roll'` for the frame where a stroke is classified (near cloud flash vs
   distant CG) and the auto strike takes that form instead of the deterministic flash-strength
   pick.
4. **m14 tuning**: audio has no draw/visual budget; `tune` knobs default 1 (R9 levels). No main.js
   default change is required for the R10 visual targets (exposure/fog/wetness stay in
   main.js/m1/m2/m6/m7).
5. **Teardown**: `dispose()` is idempotent; stops 22 persistent nodes, disconnects master + 3
   panners, closes an owned AudioContext, leaves GameAudio's shared context open.
6. **Health probe** after integration: `__RSB.neon.audio.available/running === true`,
   `rainGain > 0` at night, `thunders/autoThunders` rise on storm flashes, `cues` rises on show
   trigger, `showCuePre === true`, `showCueKinds.includes('pre')`.

---

## 12. Limits / leftovers

- **Not auditioned in a real browser** (Chrome is limited to m13/m14/m16). Everything is
  validated in Node with a strict WebAudio stub (methods, params, event times, node topology,
  spec-valid exponential targets/ordering), a 600 s audit session, and cross-checked against the
  actual R9 module. The graph uses only standard nodes/params plus optional `StereoPannerNode`
  (`createStereoPanner`), with a verified mono fallback. After integration, the quick check is
  `__RSB.neon.audio.available && running && rainGain > 0` at night + a manual listen.
- Node count intentionally grew 39 → 61 for the new features (4th/3rd rain layers, crack
  transients, 3 panners, 8th chord voice). Graph is still fixed, zero per-frame allocation, and
  all new chains sit behind zero-gain envelopes at rest. Per-frame JS cost in Node is 129 ns
  (update) — native AudioParam calls are not included and are not measurable headless here.
- `thunder(strength)` explicit calls default to the R9 **roll** form and pan 0 so R9 calls stay
  byte-compatible; `thunder(strength, 'near'|'far', pan?)` unlocks the new forms. Auto
  flash-thunders pick form/pan deterministically (form stream + pan stream) — same seed always
  gives the same sequence.
- Per-voice panning: overlapping strikes on the same round-robin voice (3-voice pool) cut the
  older strike's tail (same pool semantics as R9); 3 voices is enough for the 4–9 s storm and
  12–26 s calm flash cadence since strikes are scheduled round-robin.
- `state.thunderForm` is an optional integration hook; m3 v2 does not currently emit it, so auto
  form stays flash-strength + stream driven.
- No image/GLSL previews (audio-only WP); `glslangValidator` is not applicable (no shader code).

---

STATUS: READY
