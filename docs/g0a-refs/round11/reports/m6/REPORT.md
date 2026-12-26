# m6 — `night_audio.js` v3 (Round 11 「盛典终章 · 烟花音频」)

**STATUS: READY.** `out/night_audio.js` is a strict superset of the R10 `src/audio/night_audio.js`
(md5 `26a8dfcfa23ccb4d0178b2255fbc3efa`): every R10 export, return key, counts key, tune key, graph
node and scheduled event is preserved (a pure-R10 call sequence is byte-identical to the R10 module),
and v3 adds a fixed **8-voice procedural firework burst pool** played through
`showCue('burst' | 'firework' | 'crackle', program[, …])` for m5's night_show v3.

- `out/selftest.mjs` (Node, no Chrome): **375 / 375 PASS**, exit 0 (316 R10 checks carried over + 59 v3 checks).
- `scripts/audio_v3_audit.mjs`: **43 / 43 PASS** (R10-module equivalence, 600 s strict session, static contract, m5 mock, panner fallback).
- `scripts/m5_audio_cross.mjs`: **12 / 12 PASS** against the real m5 `out/night_show.js` over 400 s.
- `scripts/offline_render.mjs`: 15 / 15 checks, audibility render written to `audits/offline_render.json`.
- No file outside `.ultramath/smy3piz6g/m6/` was touched. Real-browser / real-speaker audition was
  not possible for this member (no audio device; Chrome is m13/m14/m16's budget) — see "Limits".

---

## 1. Deliverables

| Path | What |
|---|---|
| `out/night_audio.js` | **deliverable**: v3 module, 78,118 B / 1,685 lines, sha256 `4decbcb86ba2663b099c071811459d6384b5d8b7840d902b82b5a57d4867ee1c`, md5 `5da12d3bb0ec5a8b9e0d66458e635f50` (drop-in for `src/audio/night_audio.js`) |
| `out/selftest.mjs` | Node selftest, 112,587 B, sha256 `63ad4c15e6359cf86850da2b504ef54a3499a32e30e379844fe01e3366be24d7` — 375 checks, exit 0 |
| `scripts/build_night_audio_v3.py` | deterministic generator: R10 `src/audio/night_audio.js` → `out/night_audio.js` by exact single-match patches (pins baseline md5; **two builds → identical sha256**) |
| `scripts/build_selftest_v3.py` | deterministic generator: R10 m4 selftest (`smy30sq63/m4/out/selftest.mjs`, md5 `0529734d…`) → `out/selftest.mjs` (all 316 R10 checks kept, 59 v3 checks added; two builds identical) |
| `scripts/audio_v3_audit.mjs` | independent audit → `audits/audio_v3_audit.json` |
| `scripts/m5_audio_cross.mjs` | 400 s walk of the real m5 `out/night_show.js` director with this module attached → `audits/m5_audio_cross.json` |
| `scripts/offline_render.mjs` | offline audition (recorded automation × module's own noise buffers, RBJ biquads) → `audits/offline_render.json` + `audits/offline_waveforms.csv` |
| `scripts/run_audits.sh` | one command: builds ×2 (sha equal), `node --check`, selftest, audit, offline render, m5 cross, `audits/sha256.txt` |
| `previews/offline_waveforms.png` | A/B/C/crackle waveform preview of the offline render |
| `audits/` | `selftest.log`, `audio_v3_audit.{json,log}`, `m5_audio_cross.json/log`, `offline_render.{json,log}`, `offline_waveforms.csv`, `build_*.log`, `sha256.txt` |

### Reproduce

```bash
cd .ultramath/smy3piz6g/m6
bash scripts/run_audits.sh                                   # everything below, one shot, exit 0
# or individually:
python3 scripts/build_night_audio_v3.py                      # twice → sha256 4decbcb8… identical
python3 scripts/build_selftest_v3.py                         # twice → sha256 63ad4c15… identical
../../../.scratch/node/bin/node --check out/night_audio.js
../../../.scratch/node/bin/node out/selftest.mjs             # 375/375, exit 0
../../../.scratch/node/bin/node scripts/audio_v3_audit.mjs   # 43/43, exit 0
../../../.scratch/node/bin/node scripts/offline_render.mjs   # 15/15, exit 0
../../../.scratch/node/bin/node scripts/m5_audio_cross.mjs   # 12/12, exit 0 (needs ../m5/out/night_show.js)
```

---

## 2. API — R10 contract strict superset

```js
createNightAudio(opts = {}) -> {
  update(dt, elapsed, state),                    // R10 exact (audit C8: byte-identical body)
  thunder(strength = 1, form?, pan?),            // R10 exact (audit C9: byte-identical body)
  showCue(kind, program?, extra?, panArg?, delayArg?),   // R10 kinds unchanged + v3 firework kinds
  burst(program?, strength?, pan?, delay?),      // NEW: direct burst, no cues/lastCue counter
  setEnabled(b), setVolume(v), dispose(),
  counts,   // 61 keys: R9 25 + v2 17 + v3 19 (all finite numbers; fixed key set)
  tune,     // 12 keys: R10 8 + v3 4 (burst, burstBoom, burstCrackle, burstPan; all default 1)
  showCuePre: true,
  showCueBurst: true,                            // NEW capability flag
  version: 3,                                    // NEW
  showCueKinds: Object.freeze(['pre','start','peak','end','A','B','C','burst','firework','crackle']),
}
```

Exports: `createNightAudio` named + default (unchanged). **Zero imports** (WebAudio globals only);
no `Math.random` / `Date.now` / `performance.now`; no audio assets, no `new Audio(`.

### v3 `showCue` firework vocabulary

| kind | resolution | result |
|---|---|---|
| `'burst'`, `'firework'`, `'fireworks'`, `'fw'`, `'shell'`, `'salvo'`, `'BURST'` | code 20 | full shell: boom + crack + crackle + whistle |
| `'crackle'`, `'crack'`, `'spark'`, `'sparkle'`, `'CRACKLE'` | code 21 | sparkle-only: crack + crackle, boom/whistle silent |

- `program`: identical alias set to R10 (`0/1/2`, `'A'/'B'/'C'`, `'cyan'/'magenta'/'white'`, …);
  omitted/null → A. Unknown program → `false`, no counters/nodes moved.
- Optional args: `showCue(kind, program, strength)` (0.05..1.5, default 1),
  `showCue(kind, program, strength, pan, delay)` (`pan` −1..1 or `'auto'`; `delay` 0..8 s), or
  `showCue(kind, program, { strength|size, pan, delay, kind })`. Malformed explicit value → `false`.
- Default pan = deterministic auto spread (A 0.55 / B 0.65 / C 0.75 × pan stream).
- A scheduled burst: `counts.cues++`, `counts.cuesBurst++`, `counts.bursts++`, `burstsA|B|C++`
  (`burstCrackles++` for sparkle), `counts.lastCue = lastBurstCode = 21/22/23 (A/B/C)`, plus
  `lastBurst{Kind,Program,Code,Voice,Strength,Pan,Delay,Dur,Cutoff,CutoffLo,CrackleDur,Pops}`.
- Direct `burst(program?, strength?, pan?, delay?)`: same pool/schedule, **does not** touch
  `counts.cues / cuesBurst / lastCue`.
- **m5 alignment** (board f6/f10/f12): m5 calls `showCue('firework', program, power*0.25)` at
  launch and `showCue('burst', program, power)` at detonation — both hit the same full-shell pool;
  strength 0.25 is a quiet launch pop and 0.9..1.5 the full boom. No m5-side change required.

### New counts keys (19, total 61)

`bursts, cuesBurst, burstsA, burstsB, burstsC, burstCrackles, burstVoices (=8),
lastBurstKind, lastBurstProgram (-1 before any burst), lastBurstCode, lastBurstVoice,
lastBurstStrength, lastBurstPan, lastBurstDelay, lastBurstDur, lastBurstCutoff,
lastBurstCutoffLo, lastBurstCrackleDur, lastBurstPops`

Invariants audited over 600 s: `bursts === burstsA + burstsB + burstsC`, `cuesBurst ≤ bursts`,
`cues = all successful showCue calls` (R10 quirk `start+program` still increments `cuesStart` as in R10).

### New tune keys (default 1, never read by any R10 path)

`burst` (overall firework gain), `burstBoom` (boom only), `burstCrackle` (crackle only),
`burstPan` (pan spread). All `tuneVal`-sanitised (finite ≥ 0, capped 4×, invalid → 1).
`tune.cue` does **not** scale bursts (dedicated `tune.burst`) — verified.

---

## 3. Fixed node graph & budgets

Built once lazily on first `update`/event; **no `ctx.create*` in `update`, `thunder`, `showCue`,
`scheduleThunder`, `burst`, `scheduleBurst`, `parseBurstExtra`** and no allocation tokens
(`new`, `=>`, object/array literal, template) in those bodies (static scan in selftest + audit).

| Group | R10 | v3 | Construction |
|---|---:|---:|---|
| master gain | 1 | 1 | `0.22 × volume × enabled × !muted × tune.master` |
| 4 rain layers | 13 | 13 | R10 unchanged |
| thunder boom pool | 9 | 9 | R10 unchanged |
| thunder crack pool | 9 | 9 | R10 unchanged |
| thunder panners | 3 | 3 | when `createStereoPanner` exists |
| show chord | 17 | 17 | R10 unchanged |
| show drums | 6 | 6 | R10 unchanged |
| show swell | 3 | 3 | R10 unchanged |
| **firework ×8 (v3)** | — | **96** | per voice (12 nodes): brown loop→LP Q 0.7→boom gain + white loop→BP Q 0.8→crack gain + white loop→HP Q 0.7→crackle gain + sine osc→whistle gain → StereoPanner → master |
| **total** | **61** (58 mono) | **157** (146 mono) | gain 55 / filter 37 / source 35 / osc 19 / panner 11 (mono: no panner) |

- Persistent sources/oscillators: R10 22 → v3 **54** (35 buffer sources + 19 oscillators), each
  `start()`ed once in `buildGraph()`, `stop()`ed once in `dispose()`; 11 panners + master disconnected.
- **Buffers unchanged**: still only the 2 s white + 4 s brown PCM buffers — `counts.bufferBytes =
  1,152,000`, FNV hashes equal R9/R10 (`0x2900386c` / `0xb793db50` for seed 0x1234ABCD). Burst
  voices reuse both buffers with 8 distinct loop offsets (boom 0.37/1.41/2.53/3.31/0.71/1.87/2.97/3.73
  in 4 s; crack 0.11/0.63/1.19/1.71/0.37/0.89/1.43/1.93; crackle 0.41/0.97/1.43/1.87/0.23/0.73/1.21/1.63 in 2 s).
- 8 voices (not 4): m5's current timetable peaks at **8 concurrent shells** (program B double-time,
  measured from the real director), and with 8 voices the minimum voice-reuse interval over 400 s is
  **2.6 s ≥ 2.45 s** (max C shell tail) → no tail is ever cut (audited in `m5_audio_cross.mjs`).

---

## 4. Firework synthesis (deterministic, 2 dedicated streams)

Per scheduled burst (one voice): 8 profile draws (`burstRnd`), then **2 draws per crackle pop**,
plus 1 pan draw (`burstPanRnd`, always drawn so explicit pans never shift the stream). Streams are
disjoint from thunder/auto-form/pan streams → **bursts never shift any R10 event** (audit A9–A12).

| Program | lead (s) | boom: LP fHi→fLo / dur / attack / peak / stages | crack: BP hi→lo / dur / peak | crackle: HP / dur / pops / peak / span | whistle: f0→f1 |
|---|---:|---|---|---|---|
| **A** cyan tide | 0.16 | 210→78 Hz ×[0.9,1.1]/[0.88,1.12], 1.45 s ×[0.86,1], 10 ms, 0.82 ×[0.88,1], 4 stages | 2600→900 ×[0.85,1.15], 0.20 s ×[0.85,1], 0.46 | 3300 Hz (→×0.72), 1.15 s ×[0.86,1], **14** pops, 0.46 ×[0.86,1], span 0.86 | 1050→2350 Hz, 0.085 |
| **B** magenta storm | 0.20 | 150→52, 2.05 s, 14 ms, 1.02, 4 stages (double rumble 0.50→0.72) | 1900→520, 0.27 s, 0.60 | 2400 Hz, 1.55 s, **18** pops, 0.48 | 1450→520 Hz, 0.095 |
| **C** white-hot finale | 0.22 | 180→46, 2.45 s, 12 ms, 1.18, 5 stages (0.55→0.40→0.62→0.22→0.0005) | 3100→760, 0.31 s, 0.74 | 3600 Hz, 2.05 s, **24** pops, 0.56 | 760→2900 Hz, 0.105 |
| `crackle` kind | 0 (no lead) | silent | ×0.55 peak, ×0.6 dur | full program crackle | silent |

- Timing: `tW = ctx.currentTime + 0.02 + delay` (cue onset), `t0 = tW + lead` (shell burst).
  Whistle ramps over `[tW, t0]`; boom/crack/crackle start at `t0`.
- Crackle = opening sizzle (linear 0.85·peak over 45 ms, exp to 0.16·peak at 0.11·dur) + `pops`
  stutter ticks: strictly increasing times (jitter < 0.5 slot), 3 ms linear attack, exponential
  decay to 4 % of the pop peak over `0.44·span/pops`, next pop cuts it; final 0.0003 tail at
  `t0 + crackleDur`.
- All AudioParam automation is cancel-aware valid: finite, `t ≥ 0`, every exponential target `> 0`,
  non-decreasing active event times after `cancelScheduledValues` (600 s audit B1/B2: 0 issues).
- Strength/size clamps [0.05, 1.5], pan clamps ±1 (× `tune.pan` × `tune.burstPan`), delay clamps
  [0, 8] s; zero-tune values clamp ramps to 1e-4 (no 0-target exponential ramp, no throw).

---

## 5. Measured audit results

### 5.1 R10 equivalence (audit A, vs the checked-in R10 module)

| Check | Result |
|---|---|
| A1 same-seed buffers identical R10 vs v3 (FNV `0x2900386c` / `0xb793db50`) | PASS |
| A2 `bufferBytes` 1,152,000 both; `nodes` 61 (R10) vs 157 (v3) | PASS |
| A3 full R10 sub-graph automation (nodes 0–60, 240 update frames + 5 thunders + 26 cues + flash edges) **byte-identical** | PASS (`len 12,642`-class signature equal) |
| A4 all 42 R10 counts keys equal after the R10-only sequence (except `nodes`) | PASS |
| A5 R10 return keys all present + `burst/showCueBurst/version` | PASS |
| A6 `showCueKinds` R10 superset (+ burst/firework/crackle) | PASS |
| A7/A8 R10 tune keys default 1 and unchanged; 4 v3 keys default 1 (12 total) | PASS |
| A9 mixed R10 ops + 4 showCue bursts + 1 direct burst: R10 sub-graph automation identical to the pure R10 run | PASS |
| A10/A11 R10 counters unchanged (except `cues = R10.cues + 4`, `lastCue = 13`), `bursts = 5`, zero nodes | PASS |
| A12 R10 auto-thunder counters identical | PASS |

### 5.2 Strict 600 s session (audit B, 36,000 frames @ 60 Hz, 157-node stub, full event recording)

Day/dusk/storm cycle + 5 scheduled shows (pre/start/peak/end + bursts every 1.1 s + crackles +
finale burst), flash edges, manual thunders, direct bursts, malformed calls every 5,000 frames:
**0 throws**, 0 non-finite / negative / non-positive-exp / out-of-order events, 0 far-future times,
fixed 157-node graph (zero creation), `bursts = burstsA+B+C`, `thunders = manual + autoThunders`,
`cuesBurst = cues − cueCalls`, all `lastBurst*` in range, dispose stops 54 persistent nodes.
Audibility budget checks: boom peak (0.72–1.18 at s=1, ≤ 1.8 at s=1.5) is 7–18× the full-night rain
hiss 0.10 pre-master and < 2.0; observed max scheduled linear gain ≤ 1.85.

### 5.3 Real m5 director × this module (`m5_audio_cross.mjs`, 400 s at night, `opts.fireworks` attached)

- m5 emitted **83 launch cues** (`showCue('firework', pi, power×0.25)`) + **83 detonation cues**
  (`showCue('burst', pi, power)`) + 4 pre + 4 start + 4 peak + 4 end over 24,000 frames.
- All 166 firework/burst calls returned `true`; `audio.cuesBurst = bursts = 166`;
  `audio.cues = 24 R10 cues + 8 pre + 166 = 198`; strengths: launch 0.225–0.375, detonation 0.9–1.5;
  all 3 programs produced bursts (A 76, B 62, C 28 cues); 0 crackles (m5 never sends the kind).
- 157-node graph unchanged (0 nodes created); timeline valid; 54 persistent nodes stopped on dispose;
  **min 8-voice reuse interval 2.6 s ≥ 2.45 s**.

### 5.4 Offline audition (`offline_render.mjs`; approximation, not a device)

Recorded AudioParam automation driven through textbook RBJ biquads + equal-power panner + 0.22
master on the module's own PCM buffers (48 kHz, seed 0x1234ABCD, voice 0). Rain-hiss reference
(full night, gust 1, HP 650 → BP 2200 → 0.10 × 0.22): RMS **−44.6 dBFS**, peak −32.6 dBFS.

| Program | peak dBFS @ time | boom RMS (t0..t0+0.3) | mid RMS | tail RMS | pops |
|---|---:|---:|---:|---:|---:|
| A shell | **−19.8** @ t0+0.04 | −36.2 | −42.7 | −46.4 | 14 |
| B shell | **−16.6** @ t0+0.04 | −33.2 | −36.1 | −45.8 | 18 |
| C shell | **−15.8** @ t0+0.02 | −31.7 | −36.7 | −44.3 | 24 |
| A crackle-only | −20.8 | −40.3 | −44.6 | −91.8 | 14 |

Peaks are +25…+29 dB above the rain-hiss RMS and every shell has a clear boom→mid→tail decay;
C ≥ B ≥ A in peak and duration (finale hierarchy). Same seed → bit-identical render.
Waveform preview: `previews/offline_waveforms.png`.

### 5.5 m15 member gate (`../m15/out/verify_round11.py` member mode)

Run on the final tree (`--allow-missing-audit --allow-missing-preview`, m6 row saved in
`audits/m15_gate_m6.json`): **m6 `pass_ = true`, 14/14 checks green** — exists, node --check,
selftest exit 0 (375/375), exports `createNightAudio,default`, 16 contract markers (incl. `burst`,
`crackle`/`pop`), no forbidden patterns (`new Audio(`, audio extensions), zero imports, no
`Math.random`, no wall clock, no GLSL literals, 13 returned keys with all 10 R10 baseline keys
present, runtime no-AudioContext no-op (`counts.nodes = 0`, `hasAudioContext = false`).

### 5.6 Selftest (375 checks) coverage highlights

- All 316 R10 checks kept: R9 literal thunder schedule (seed 0x1234ABCD), near/far/roll ranges,
  rain formulas (day/dusk/storm/gust), master 0.22 / setVolume / isMuted / setEnabled, R9/v2 cue
  tables (notes, kicks, swell, hp), 26-cue dispatch matrix, determinism, flash edges, suspended
  resume, getContext, global AudioContext own/close, panner fallback, dispose, 20,000-frame stress.
- 59 v3 checks: 157-node graph topology (8 burst voices: LP/BP/HP/sine, buffer reuse, offsets),
  program A full envelope schedule (boom attack/stages/LP sweep, crack attack/stages/BP sweep,
  crackle 15 lin + 16 exp ramps strictly increasing, HP sweep, whistle gain/sweep, auto pan),
  A/B/C profile ranges + 8-voice round-robin, crackle-only silence of boom/whistle, 10 kind aliases,
  omitted/invalid program, numeric/object/4th/5th arg forms, clamps (strength/pan/delay),
  malformed args no-op, `tune.burst / burstBoom / burstPan` effects + invalid fallback +
  zero-tune no-throw + `tune.cue` independence, direct `burst()` counters, disabled/disposed,
  stream isolation & determinism (bidirectional: R10 sub-graph signature unchanged with bursts).

---

## 6. Limits / not done

- **No real audio device / real browser audition.** Everything is verified in Node against a
  strict WebAudio stub + parameter-timeline audit + an offline RBJ-biquad render. Actual speaker
  loudness/mix balance under Chrome's WebAudio rendering may differ (filter/pan details are
  approximated in the offline render). The module is plain WebAudio (no imports), and the only
  browser-specific path not exercised here is `ctx.resume()` on a suspended real AudioContext
  (same code path as R10, unchanged) and `createStereoPanner` in Chrome (standard).
- Integration into `src/audio/night_audio.js`, wiring in `main.js`, and the final real-machine
  capture are the coordinator's / m13,m15,m16's work; nothing outside `m6/` was modified.
- `m5_audio_cross.mjs` depends on the current `../m5/out/night_show.js`; m5's timetable may still
  change (it moved from 62→83 shells during this run). The audio contract tolerates any cadence;
  the 8-voice reuse check is the only cadence-sensitive assertion.
