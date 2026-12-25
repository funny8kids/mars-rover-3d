# m4 — `night_audio.js` (Round 9 WP m4): procedural WebAudio night soundscape

**STATUS: READY** — deliverable, selftest, stress audit and integration notes are complete; no
repo files outside `.ultramath/smy2mscs2/m4/` were touched. Real Chrome/AudioContext auditioning
was not possible for m4 (Chrome launch is restricted to m13/m14/m16); behaviour was verified
against the real module in Node with a strict WebAudio stub (130 checks + stress run). See
"Limits / leftovers".

---

## 1. Deliverables

| Path | What it is |
|---|---|
| `out/night_audio.js` | New module `createNightAudio(opts = {})` (named + default export), zero assets, WebAudio only (no imports at all — not even `three`). Integrated location: `src/audio/night_audio.js` (beside `src/audio/audio.js`; matches m15's verifier map `src="src/audio/night_audio.js"`). |
| `out/selftest.mjs` | Node selftest: 130 checks, exit 0. Run: `.scratch/node/bin/node .ultramath/smy2mscs2/m4/out/selftest.mjs`. |
| `scripts/stress_check.mjs` | Extra audit: 10 000 update frames, 500 thunder calls, 90 cues, throwing callbacks, invalid/late contexts, m3 flash-envelope sync. Exit 0. |
| `audits/node_check.log` | `node --check` for both out files (PASS). |
| `audits/selftest.log` | selftest JSON summary (`ok:true, checks:130, passed:130, failed:0`). |
| `audits/stress.log` | stress summary (`violations:0`, m3 sync 30/60/120 fps → 2 thunders). |
| `audits/check_js.log` | `tools/qa/check-js.mjs --roots .ultramath/smy2mscs2/m4/out --verbose` → PASS (2 files, 0 syntax/import issues). |
| `audits/sha256.txt` | sha256 of `out/night_audio.js`, `out/selftest.mjs`, `scripts/stress_check.mjs`. |

No GLB / shader / image preview applies to this WP (pure JS audio; GLSL N/A, draws = 0, tris = 0).

### API (exactly the work-package surface)

```js
createNightAudio(opts = {}) -> {
  update(dt, elapsed, state),   // dt, elapsed, state optional/robust; state = env.state (nightF/duskF/stormF[, gust][, flash])
  thunder(strength = 1),        // schedules a rolling low-pass burst on a pooled voice; returns boolean
  showCue(kind),                // 'start' | 'peak' | 'end' → ascending chord swell + 2/3/2 kick beats; returns boolean
  setEnabled(b),                // master → 0 / restore; events return false while disabled
  setVolume(v),                 // 0..1 multiplier on master 0.22 (clamped; NaN ignored)
  dispose(),                    // idempotent: stops 15 persistent sources, disconnects master, closes owned ctx
  counts,                       // all values finite numbers/booleans (keys below)
}
```

`opts` (all optional): `seed` (uint32, default `0x20770915`), `context` (existing
BaseAudioContext), `getContext` (`() => BaseAudioContext|null` — when supplied, the module waits
for it instead of creating its own), `getFlash` (`() => number 0..1`), `isMuted` (`() => bool`),
`volume` (0..1, default 1), `enabled` (default true).

`counts` keys (finite from construction to dispose):
`available, enabled, muted, running` (booleans) and `frames, updates, nodes, bufferBytes,
sampleRate, volume, thunders, autoThunders, cues, lastCue, rainGain, rainLowGain, masterGain,
visibility, gust, flash, lastThunderStrength, lastThunderDelay, lastThunderDur,
lastThunderCutoff, lastThunderCutoffLo` (numbers). `lastCue`: 0 none / 1 start / 2 peak / 3 end.

---

## 2. Behaviour and metrics (vs. the WP)

### 2.1 Fixed node graph — 39 nodes, zero nodes created after init

`createNightAudio` builds the graph lazily on the first `update` / event (`ensureContext`). From
then on **no entry point creates a node** — `update`, `thunder` and `showCue` only write
AudioParams. This is stricter than "update 不新建节点": even flash-edge auto-thunder and cues stay
on the fixed pool (verified: `stub.created === 39` after 120 frames, flash edges, every thunder
call and all 3 cues; 10 000 stress frames, 500 thunders, 90 cues also leave it at 39).

| Group | Nodes | Construction |
|---|---|---|
| master | 1 gain | `0.22 × volume × enabled × !isMuted()` → destination (setTargetAtTime tc 0.06 s) |
| rain hiss | 4 (src, HP, BP, gain) | 2 s loop white noise → highpass **650 Hz** Q 0.7 → bandpass **2.2 kHz Q 0.5** → gain → master |
| rain curtain | 3 (src, LP, gain) | same 2 s noise, start offset 0.83 s → lowpass **420 Hz** Q 0.6 → gain → master |
| thunder pool | 9 (3 × src, LP, gain) | looping 4 s seamless brown noise → lowpass Q 0.7 (seeded 120 Hz) → gain → master |
| show chord | 13 (6 osc, 6 gain, 1 LP) | 1 triangle + 5 sawtooth → shared lowpass sweep Q 0.8 → master |
| show drums | 6 (3 osc, 3 gain) | 3 sine kick voices → master |
| show swell | 3 (src, BP, gain) | rain buffer → bandpass Q 0.7 → gain → master |

Totals: **16 gain + 8 biquad + 6 buffer source + 9 oscillator = 39 nodes**, 15 persistent
sources/oscillators started exactly once; no per-frame GC churn (update uses only scalars, no
object/array/closure literals). Generated buffers are deterministic: 2 s rain (96 000 samples @48 kHz)
+ 4 s thunder (192 000 samples) mono Float32 = **1 152 000 B (1.10 MiB)** — zero audio files.

### 2.2 Rain bed (WP ①)

```
wet  = max(nightF, 0.7·duskF) · (1 − 0.5·stormF)
gust = state.gust if finite, else 0.15 Hz envelope 0.55..1.00
hiss gain    = 0.10 · wet · gust      (exact WP formula)
curtain gain = 0.06 · wet · gust      (second low-pass rain curtain)
```

- Gust is the **exact `neon_weather` v3 envelope** (`0.6 sin u + 0.4 sin(2u + 1.1)` normalised
  with m1's constants `GUST_RAW_MIN=-0.98793603759`, `GUST_RAW_SPAN=1.62546649425`), so the rain
  visuals and the rain hiss breathe together when both use `elapsed`/uTime. `state.gust` overrides
  it if the coordinator wants to feed it explicitly.
- Levels (pre-master · ×0.22 master): full night calm hiss 0.055–0.100 → 0.0121–0.022; curtain
  0.033–0.060 → 0.0073–0.0132. Full dusk (wet 0.7): hiss 0.0385–0.070. Full storm night
  (wet 0.5): hiss 0.0275–0.050. Day (nightF=duskF=0): exactly 0. `state.gust=0.8, nightF=1` →
  hiss 0.080 (tested).
- Smoothing: `setTargetAtTime` tc 0.30 s on both rain gains, re-issued only when the target moved
  > 4e-4 (dead-band) — no automation spam, constant graph.

### 2.3 Thunder (WP ②)

- `thunder(strength)`: strength clamped `0.05..1.5` (default/non-number/NaN → 1). Deterministic
  mulberry32 stream (never RNG calls): **delay 0.3–1.5 s**, **duration 1.4–3.2 s**, attack
  0.05–0.10 s, gain envelope peak `0.95·strength` → 0.30·peak @0.34·dur → 0.52·peak @0.48·dur
  (rolling swell) → 0.12·peak @0.74·dur → 0.0005 @dur. Low-pass sweeps **fHi 110–160 Hz → fLo
  90–~131 Hz** (both strictly inside the WP's 90–160 Hz) over `dur`; playbackRate 0.82–1.18 for
  per-strike colour. Round-robin over 3 voices so a double flash never cuts the main roll.
- Auto trigger (inside `update`): samples `opts.getFlash()` (or `state.flash` when `getFlash` is
  absent). Rising edge = `flash > 0.04 && prev ≤ 0.04` (threshold crossing) or
  `flash − prev > 0.2 && flash > 0.04` (secondary stroke on top of residual glow). Strength
  `0.55 + 0.45·flash`. No plateau retrigger, no decay retrigger.
- Cross-checked against m3 `thunder_lightning.js` v3's actual envelope (0.12 s main τ0.05,
  second stroke 0.18 s amp 0.78 τ0.09): at 30 / 60 / 120 fps a strike fires **exactly 2 auto
  thunders** (main + secondary) — `audits/stress.log` → `m3 flash sync: {"30":2,"60":2,"120":2}`.
  m3 also writes `opts.env.flash`, so `getFlash: () => env.flash` is the simplest wiring.

### 2.4 Show cues (WP ③)

`showCue('start' | 'peak' | 'end')` — ascending chord swell on the pre-built synth pool + low
kick drums; unknown kinds return `false` with no side effects. One cue ≈ 1.7–1.9 s.

| kind | chord notes (ascending, Hz) | kicks | chord LP sweep (Hz) | noise swell |
|---|---|---|---|---|
| `start` | D3 146.83, D4 293.66, F4 349.23, A4 440, D5 587.33 (5) | 2 (0.00, 0.34 s) | 320 → 2400 → 700 | 0.050 |
| `peak` | D3, D4, A4, D5, F5 698.46, A5 880 (6) | 3 (0.00, 0.26, 0.52 s) | 420 → 3200 → 900 | 0.065 |
| `end` | D3, D4, A4, D5 (4) | 2 (0.00, 0.46 s) | 300 → 1800 → 520 | 0.050 |

Notes start in ascending order and pitch increases strictly (tested). Each note: 0.0001 →
amp (0.14–0.16) at 16 % of its length → 0.55·amp at 62 % → 0.0003 at end. Kick: sine 104 → 42 Hz
over 0.17 s, gain 0.0001 → 0.62 in 6 ms → 0.0005 at 0.44 s. Swell: bandpass 900 → 2600 → 1000 Hz.
Verified: 5/6/4 notes, 2/3/2 beats, 7 beats across 3 cues, 0 nodes created.

### 2.5 Master / mute / enable (WP ④)

- Master nominal **0.22**; effective `0.22 × volume × enabled × !isMuted()`. `counts.masterGain`
  reports the commanded target, `counts.muted` the sampled mute.
- `setVolume(v)`: finite v clamped to [0, 1], applied immediately; NaN ignored. `setEnabled(false)`:
  master → 0, `thunder`/`showCue` return `false` and do not move counters; `setEnabled(true)`
  restores.
- Without AudioContext (Node): every entry point is a no-op; `thunder`/`showCue` return `false`,
  `available/updates/nodes/thunders/autoThunders/cues` stay 0, `counts` finite (`frames` still
  counts calls). `createNightAudio(null)` tolerated.
- Suspended contexts (autoplay policy): first update calls `ctx.resume()`; retry every 120
  updates (≈2 s) while still suspended, frame-based so it works even with frozen elapsed; steady
  state when running is one `ctx.state` compare. Own context closed on dispose; external context
  kept open (master disconnected, 15 sources stopped).

### 2.6 Determinism

No `Math.random`, `Date.now`, `performance.now` in code (static check). Separate mulberry32
streams for noise (`seed ^ 0xA53C9E1D`, `seed ^ 0x02F6E2B1`) and thunder (`seed ^ 0x51ED270B`).
Tested: two fresh same-seed instances → identical `lastThunderDelay/Dur/Cutoff/CutoffLo/Strength`
and byte-identical rain + thunder buffers; different seed → different rain buffer.
Thunder buffer loop seam is crossfaded (0.12 s), peak-normalised 0.85.

---

## 3. Audit results

| Check | Command | Result |
|---|---|---|
| syntax | `.scratch/node/bin/node --check out/night_audio.js` | PASS |
| syntax | `.scratch/node/bin/node --check out/selftest.mjs` | PASS |
| selftest | `.scratch/node/bin/node out/selftest.mjs` | **130/130 checks, exit 0** (`ok:true`) |
| static | `tools/qa/check-js.mjs --roots .ultramath/smy2mscs2/m4/out --verbose` | PASS (0 syntax, 0 imports issues) |
| stress | `.scratch/node/bin/node scripts/stress_check.mjs` | 0 violations (10 000 updates / 500 thunders / 90 cues / m3 sync / robustness) |
| m15 probe | `.scratch/node/bin/node .ultramath/smy2mscs2/m15/out/runtime_probe.mjs .ultramath/smy2mscs2/m4/out/night_audio.js` | `ok:true`, `noopOk:true`, `returnKeys` = the 7 API keys, `hasAudioContext:false`, counts all finite |
| m15 static | replica of `contract_static` markers / forbidden / numbers / no_random on comment-stripped code | markers 0 missing, forbidden 0 hits, imports [], Math.random 0, master 0.22 / band 2200 / bed 0.10 found |

Selftest coverage (130 checks): API surface; no-context 120-frame no-op; lazy 39-node graph and
node mix; filter constants (2200/Q0.5, 650 highpass, 420 lowpass, 3× thunder lowpass, 320/Q0.8,
1400/Q0.7); buffers (2 s/4 s lengths, 1 152 000 B); 120 frames finite counts each frame + zero
node growth; gust formula + provable [0.55, 1.0] range; day/dusk/storm/mixed/state.gust rain
formula; master/setVolume/mute/enable; thunder ranges, schedule times (t0 = now+delay, ramp
times, 4 exp stages ending t0+dur, lowpass sweep), strength clamps/defaults, zero nodes;
same-seed determinism (schedule + buffers) and cross-seed difference; flash edges 0→1, plateau,
decay, secondary jump, state.flash fallback; cues start/peak/end note + beat + sweep + unknown
kind; malformed update args; suspended resume; getContext provider (late/null), global
AudioContext own/close; dispose semantics external vs owned, post-dispose no-ops.

---

## 4. Budgets

| Resource | Value |
|---|---|
| draws / tris / textures | 0 / 0 / 0 (pure audio) |
| audio assets | none (0 bytes on disk) |
| WebAudio nodes | 39 persistent (16 gain, 8 biquad, 6 buffer source, 9 oscillator); 0 created after init |
| PCM buffers | 1 152 000 B (1.10 MiB) @48 kHz mono Float32 (2 s rain + 4 s thunder) |
| CPU (est.) | 6 always-looping buffer sources + 9 oscillators + 8 biquads + 16 gains, all silent behind envelopes at rest; expected well under 0.5 ms per frame, not measured in a real browser |
| per-frame JS work in `update` | a handful of scalar reads/Math.sin + ≤2 AudioParam calls when the target moves > dead-band; zero allocations in steady state |
| per-frame node creation | 0 (proved in selftest + stress) |

No quality tiers: the same graph serves all quality levels (audio has no draw budget). If the
coordinator wants a cheaper bed, `setEnabled(false)` / `setVolume(0.5)` is available at runtime.

---

## 5. Integration notes (for the coordinator)

1. Copy `out/night_audio.js` → `src/audio/night_audio.js` (new module, no baseline to preserve;
   m15's `verify_round9.py` maps m4 to this path). Because the module imports nothing, any `src/`
   folder works — only the `import` specifier in `main.js` has to match the chosen path.
   Only web globals are used (`globalThis.AudioContext`, `Float32Array`, `Math.imul`), no imports.
2. `src/main.js` (suggested, near the other fx imports):
   ```js
   import { createNightAudio } from './fx/night_audio.js';
   // after env / audio / thunderLightning exist (or lazily once at boot):
   const nightAudio = createNightAudio({
     getFlash: () => env.flash || 0,          // m3 writes env.flash (or () => thunderLightning?.flash || 0)
     isMuted: () => audio.muted,               // GameAudio mute toggle
     getContext: () => audio.ctx || null,      // share GameAudio's resumed AudioContext (optional)
   });
   ```
   - `getContext` is optional: if omitted, the module lazily creates its own AudioContext on the
     first update and resumes it after the user's Start gesture (frame-throttled retries). If
     `getContext` is supplied it **waits** for that context (no duplicate AudioContext) — with
     GameAudio's `init()` on click the result is a single shared, already-running context.
3. In the frame loop, after `env.update(...)` computes `st = env.state`:
   ```js
   nightAudio.update(dt, elapsed, st);        // reads nightF / duskF / stormF (+ optional gust / flash)
   ```
   Do **not** pass `st.windGust`/`st.stormGust` as `gust` — the WP `gust` is the 0.55–1.0 rain
   breath, which the module already computes identically to `neon_weather.js` v3 when `state.gust`
   is absent.
4. Pass `audio: nightAudio` in the `createNightShow({...})` opts (m5 calls
   `audio.showCue('start'|'peak'|'end')` once per show — signature matches; m5 already wraps the
   call in try/catch).
5. Optional dev-api probe (`src/core/dev-api.js`): add e.g. `nightAudio: () => nightAudio.counts`
   (or merge under `__RSB.neon.audio`); every `counts` value is finite, so m16's finite checks
   pass. Useful keys: `available`, `running`, `thunders`, `autoThunders`, `cues`, `rainGain`,
   `masterGain`, `gust`.
6. Muting: `GameAudio.setMuted` flips `audio.muted`; `isMuted: () => audio.muted` silences the
   night bed to 0 within the master smoothing (0.06 s). `setEnabled(false)` pauses events without
   disposing. Teardown: `nightAudio.dispose()` (safe to call twice; external GameAudio context is
   left open).

---

## 6. Limits / leftovers

- **Not auditioned in a real browser**: Chrome use in this swarm is limited to m13/m14/m16.
  Everything here was validated in Node against a strict WebAudio stub (all methods/params the
  module calls, event times, node counts) and against m3's real flash envelope; the audio graph
  uses only standard nodes/params (`GainNode`, `BiquadFilterNode`, `AudioBufferSourceNode`,
  `OscillatorNode`, `setTargetAtTime`, `linearRampToValueAtTime`, `exponentialRampToValueAtTime`,
  `cancelScheduledValues`). After integration, `__RSB` `available/running === true` and
  `rainGain > 0` at night is the quick health probe.
- Mono bed (all nodes mono); stereo placement was not requested.
- Thunder buffer is 4 s at device sample rate (1.15 MiB @48 kHz; 2.3 MiB @96 kHz); loop seam is
  crossfaded. Could be shortened to ~3.4 s if memory ever mattered.
- `counts.frames` counts `update` calls even while no AudioContext exists (so a no-context run is
  still observable); `counts.updates` counts real graph updates.
- No image previews (audio-only WP); no GLSL (N/A).

---

STATUS: READY
