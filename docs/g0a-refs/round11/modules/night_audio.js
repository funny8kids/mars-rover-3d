// night_audio.js — RED STARBASE round 11 ("Finale · Fireworks") — the night soundscape,
// synthesised entirely in WebAudio from zero audio assets. v3 strict superset of the round-10
// module: every R10 export, return key, counts key, tune key and graph node is preserved, and a
// pure R10 call sequence produces bit-identical buffers, schedules and counters. v3 adds a fixed
// 8-voice procedural firework pool played through showCue('burst' | 'firework' | 'crackle', …).
//
// createNightAudio(opts) builds ONE fixed node graph and never creates another node:
//   • update()    only writes AudioParams (4 rain layer gains + master) and reads getFlash() edges;
//   • thunder()   schedules one of three struck-thunder forms on a pre-built 3-voice pool:
//                   near  — sharp close crack (white-noise transient) + fast bright boom
//                   far   — delayed deep distant rumble, slow attack, long tail
//                   roll  — the R9 rolling low-pass burst (exact R9 ranges); the default for
//                           thunder(strength) so every R9 call keeps its R9 schedule
//                 each form also gets a deterministic pan (or an explicit pan argument) on its
//                 per-voice StereoPannerNode when the context provides createStereoPanner();
//   • showCue()   plays the R9 start/peak/end chord swells verbatim, plus v2 pre-show chime and
//                 three program signatures (A cyan tide / B magenta storm / C white-hot finale)
//                 on the same pre-built 8-voice chord + 3 kick + 1 swell synth pool, plus v3
//                 firework burst cues on the 8-voice burst pool (see vocabulary below);
//   • burst()     v3 direct shortcut into the same burst pool (no cues/lastCue counter).
// When no AudioContext exists (Node, headless tests) every entry point is a finite-count no-op.
//
// Graph (all sum into master → destination), 157 nodes when createStereoPanner exists (146 without
// the 11 per-voice panners), built once on the first update/event:
//   rain hiss     2 s loop white noise → highpass 650 Hz → bandpass 2.2 kHz Q 0.5 → gain
//   rain curtain  same 2 s noise (0.83 s offset) → lowpass 420 Hz → gain
//   rain patter   same 2 s noise (0.31 s offset) → bandpass 1.05 kHz Q 0.9 → gain   [v2 layer]
//   rain sizzle   same 2 s noise (1.37 s offset) → highpass 3.8 kHz Q 0.7 → gain   [v2 layer]
//   thunder ×3    each voice = looping 4 s brown noise → lowpass Q 0.7 → boom gain
//                             + looping 2 s white noise → bandpass Q 0.9 → crack gain
//                             → StereoPanner (when available) → master
//   show chord    8 oscillators (voice 0 triangle, 1–7 saw) → shared lowpass → master
//   show drums    3 sine kick voices → master
//   show swell    rain buffer → bandpass Q 0.7 → gain → master
//   firework ×8   [v3] each voice = looping 4 s brown noise → lowpass Q 0.7 → boom gain
//                             + looping 2 s white noise → bandpass Q 0.8 → crack gain
//                             + looping 2 s white noise → highpass Q 0.7 → crackle gain
//                             + sine oscillator → whistle gain
//                             → StereoPanner (when available) → master
//   master gain   0.22 × volume × enabled × !muted × tune.master
//
// Rain level follows env.state exactly (R9 formulas bit-identical at tune defaults = 1):
//   wet  = max(nightF, 0.7 * duskF) * (1 - 0.5 * stormF)
//   gust = state.gust (when finite) else 0.55–1.0 at 0.15 Hz — the exact neon_weather v3
//          envelope (0.6 sin u + 0.4 sin(2u + 1.1), normalised), so rain and audio gust together
//   squall = 0.80–1.00 at 0.047 Hz (v2 slow gust breather applied to the two new layers)
//   hiss gain     = 0.10  * wet * gust                          * tune.rainHiss   (R9 formula)
//   curtain gain  = 0.06  * wet * gust                          * tune.rainLow    (R9 formula)
//   patter gain   = 0.045 * wet * (0.35 + 0.65 * gust) * squall * tune.rainMid
//   sizzle gain   = 0.032 * wet * gust * gust * squall           * tune.rainHigh
//
// Thunder: per-call seeded mulberry32 stream (no runtime RNG calls) — 4 draws per strike in the
// R9 order (delay, duration mix, high cutoff, low cutoff + attack), so roll strikes reproduce the
// R9 schedule for a given seed exactly (verified against a literal R9 schedule table). A separate
// form stream and pan stream pick auto-strike form / pan for flash-driven thunders without
// disturbing the R9 draw order. When opts.getFlash() (or state.flash) rises, update() fires a
// thunder automatically (R9 strength 0.55 + 0.45·flash; form near for strong strokes, far for
// weak strokes, roll otherwise, deterministic by stream). state.thunderForm ('near'|'far'|'roll')
// overrides that pick when the lightning module knows the stroke class.
//
// showCue(kind, program?, extra?, panArg?, delayArg?) vocabulary (unknown kinds return false with
// no side effects):
//   'start'  (code 1)  R9 exact      'peak' (code 2) R9 exact      'end' (code 3) R9 exact
//   'pre'    (code 4)  v2 3-note pre-show chime, no kick (m5 calls showCue('pre', program))
//   'A' / 'B' / 'C' (codes 11 / 12 / 13) v2 program signatures:
//      A cyan tide      D major add9, 7 rising notes, 3 kicks, bright sweep
//      B magenta storm  B minor, 7 rising notes, 4 kicks, dark low sweep
//      C white finale   D major blaze, 8 rising notes, 4 kicks, widest sweep
//   'program' | 'theme' + program → program signature;
//   'start' + program → program signature (m5 passes program = 0|1|2 for A|B|C);
//   'peak' / 'end' / 'pre' ignore the program and stay the R9 peak / R9 end / v2 pre cue.
//   program accepts m5's ints 0/1/2 and the alias set 'A'|'B'|'C'|'cyan'|'magenta'|'white'|…
//   ── v3 firework cues (all new; no R10 kind changes behaviour) ──────────────────────────────
//   'burst' | 'firework' | 'fireworks' | 'fw' | 'shell' | 'salvo'  → full shell (code 21/22/23)
//   'crackle' | 'crack' | 'spark' | 'sparkle'                      → sparkle-only (no boom/whistle)
//   program resolves exactly as above (0|1|2 or alias set; omitted → A). One burst is scheduled
//   on the next of the 8 pooled voices, so several bursts in a row form a salvo. Optional:
//      showCue('burst', program, strength)                  strength 0.05..1.5 (default 1)
//      showCue('burst', program, strength, pan, delay)      pan −1..1 | 'auto', delay 0..8 s
//      showCue('burst', program, { strength|size, pan, delay, kind })
//   Default pan = deterministic auto spread (per-program spread × pan stream); 'auto' keeps it.
//   Unknown program / malformed explicit argument → false, no side effects, no counters moved.
//   A scheduled burst increments counts.cues, counts.cuesBurst, counts.bursts, the program
//   bucket counts.burstsA|B|C (and counts.burstCrackles for the sparkle kind) and sets
//   counts.lastCue = lastBurstCode = 21/22/23 (A/B/C), lastBurst* observability fields.
//   Direct burst(program?, strength?, pan?, delay?) schedules the same shell without touching
//   counts.cues / counts.cuesBurst / counts.lastCue.
//   The returned handle exposes showCuePre=true, showCueBurst=true, version=3 and showCueKinds
//   (for m5's capability probe).
//
// Firework synthesis (v3, per voice; all deterministic from two dedicated streams):
//   boom     brown-noise lowpass sweep fHi → fLo over 1.45–2.45 s, 10–14 ms attack, program
//            decay stages (A light punch, B heavy double rumble, C big double boom)
//   crack    white-noise bandpass sweep hi → lo, 0.20–0.31 s sharp pop
//   crackle  white-noise highpass (swept ×0.72) with a stuttered gain envelope: opening sizzle +
//            14/18/24 shimmering pops (each 3 ms attack, exponential tick) + soft tail
//   whistle  sine sweep f0 → f1 over the lead (0.16–0.22 s) ending exactly at the shell burst
//   The burst pool reuses the existing 2 s white and 4 s brown PCM buffers (bufferBytes stays
//   1,152,000; R9/R10 buffer hashes unchanged) — zero new buffers, zero new nodes after build.
//
// Determinism: two instances with the same seed produce byte-identical noise buffers and the same
// thunder delay / duration / cutoff / form / pan sequence, and the same burst profile / pan
// sequence. Burst draws use their own streams (profile + pan), so bursts never shift the R10
// thunder / auto-form / cue streams. update() allocates nothing; showCue()/burst() write closure
// scalars and AudioParams only (no object/array literals, no closures).
//
// Options (all optional):
//   seed        uint32 seed for noise + thunder + burst schedules   (default 0x20770915)
//   context     an existing BaseAudioContext (e.g. GameAudio's ctx)
//   getContext  () => BaseAudioContext | null — when supplied, the module waits for this context
//               instead of creating its own AudioContext
//   getFlash    () => number 0..1 — rising edges auto-trigger thunder from update()
//   isMuted     () => boolean — master gain goes to 0 while truthy
//   volume      0..1 initial volume multiplier (default 1)
//   enabled     boolean initial switch (default true)

const TAU = Math.PI * 2;

const MASTER_GAIN = 0.22;
const RAIN_HISS_BASE = 0.10;          // hiss gain = 0.10 * wet * gust (R9 exact)
const RAIN_LOW_BASE = 0.06;           // low-pass curtain layer = 0.06 * wet * gust (R9 exact)
const RAIN_MID_BASE = 0.045;          // v2 patter layer = 0.045 * wet * (0.35 + 0.65*gust) * squall
const RAIN_HIGH_BASE = 0.032;         // v2 sizzle layer = 0.032 * wet * gust^2 * squall
const RAIN_BANDPASS_HZ = 2200;
const RAIN_BANDPASS_Q = 0.5;
const RAIN_HIGHPASS_HZ = 650;
const RAIN_HIGHPASS_Q = 0.7;
const RAIN_LOWPASS_HZ = 420;
const RAIN_LOWPASS_Q = 0.6;
const RAIN_MID_BP_HZ = 1050;          // v2 patter band
const RAIN_MID_BP_Q = 0.9;
const RAIN_HIGH_HP_HZ = 3800;         // v2 sizzle high-pass
const RAIN_HIGH_HP_Q = 0.7;
const RAIN_SECONDS = 2.0;             // 2 s looping white-noise buffer (shared by 4 rain layers + crack + swell)
const RAIN_LOW_OFFSET = 0.83;         // s — start offset decorrelating the curtain layer
const RAIN_MID_OFFSET = 0.31;         // s — v2 patter offset
const RAIN_HIGH_OFFSET = 1.37;        // s — v2 sizzle offset
const RAIN_SMOOTH_TC = 0.30;          // s — setTargetAtTime time-constant for the rain gains
const RAIN_LAYERS = 4;
const SQUALL_HZ = 0.047;              // v2 slow gust breather (21.3 s period)
const SQUALL_PHASE = 0.7;
const SQUALL_MIN = 0.80;
const SQUALL_SPAN = 0.20;

const THUNDER_SECONDS = 4.0;          // brown-noise loop buffer (seam crossfaded)
const THUNDER_XFADE = 0.12;           // s — loop-point crossfade
const THUNDER_VOICES = 3;

// roll form — R9 constants kept verbatim (thunder(strength) default and R9 schedule exact)
const THUNDER_DELAY_MIN = 0.3;        // s
const THUNDER_DELAY_SPAN = 1.2;       // → 0.3 .. 1.5 s
const THUNDER_DUR_MIN = 1.4;          // s
const THUNDER_DUR_MAX = 3.2;          // s
const THUNDER_DUR_SPAN = 1.8;         // 1.4 .. 3.2 s
const THUNDER_LP_MIN = 90;            // Hz — low-pass floor
const THUNDER_LP_MAX = 160;           // Hz — low-pass ceiling
const THUNDER_ATTACK_MIN = 0.05;      // s
const THUNDER_ATTACK_SPAN = 0.05;     // → 0.05 .. 0.10 s
const THUNDER_PEAK = 0.95;            // gain at strength 1 (before master 0.22)

// near form — close strike: fast attack, bright boom sweep + white-noise crack transient
const NEAR_DELAY_MIN = 0.04;          // s
const NEAR_DELAY_SPAN = 0.26;         // → 0.04 .. 0.30 s
const NEAR_DUR_MIN = 1.0;             // s
const NEAR_DUR_MAX = 2.4;             // s
const NEAR_LP_HI_MIN = 220;           // Hz
const NEAR_LP_HI_SPAN = 260;          // → 220 .. 480 Hz
const NEAR_LP_FLOOR = 70;             // Hz
const NEAR_LP_CEIL = 180;             // Hz
const NEAR_PEAK = 1.05;               // gain at strength 1
const NEAR_ATTACK_MIN = 0.012;        // s
const NEAR_ATTACK_SPAN = 0.028;       // → 0.012 .. 0.040 s
const NEAR_CRACK_DUR_MIN = 0.16;      // s
const NEAR_CRACK_DUR_SPAN = 0.24;     // → 0.16 .. 0.40 s
const NEAR_CRACK_PEAK = 0.62;         // crack gain at strength 1
const NEAR_CRACK_ATK_MIN = 0.004;     // s
const NEAR_CRACK_ATK_SPAN = 0.008;    // → 0.004 .. 0.012 s
const NEAR_CRACK_BP_REST = 2200;      // Hz — crack bandpass resting centre (Q 0.9)
const NEAR_CRACK_BP_Q = 0.9;

// far form — distant rumble: long delay, slow attack, deep low-pass, long tail
const FAR_DELAY_MIN = 0.8;            // s
const FAR_DELAY_SPAN = 2.2;           // → 0.8 .. 3.0 s
const FAR_DUR_MIN = 2.8;              // s
const FAR_DUR_SPAN = 2.4;             // → 2.8 .. 5.2 s
const FAR_LP_HI_MIN = 70;             // Hz
const FAR_LP_HI_SPAN = 45;            // → 70 .. 115 Hz
const FAR_LP_FLOOR = 42;              // Hz
const FAR_PEAK_MIN = 0.42;            // × strength
const FAR_PEAK_SPAN = 0.20;           // → 0.42 .. 0.62 at strength 1
const FAR_ATTACK_MIN = 0.22;          // s
const FAR_ATTACK_SPAN = 0.38;         // → 0.22 .. 0.60 s

// form codes (counts.lastThunderForm)
const FORM_ROLL = 3;
const FORM_NEAR = 1;
const FORM_FAR = 2;

// deterministic auto-pan spreads (× tune.pan, clamped to −1..1)
const PAN_SPREAD_NEAR = 0.72;
const PAN_SPREAD_ROLL = 0.45;
const PAN_SPREAD_FAR = 0.35;

const GUST_HZ = 0.15;                 // 0.15 Hz gust envelope (matches fx/neon_weather.js v3)
const GUST_MIN = 0.55;
const GUST_SPAN = 0.45;               // → 0.55 .. 1.00
const GUST_RAW_MIN = -0.98793603759;  // min of 0.6 sin u + 0.4 sin(2u + 1.1)
const GUST_RAW_SPAN = 1.62546649425;  // max − min of the same curve

const FLASH_ON = 0.04;                // threshold crossing for a rising edge
const FLASH_JUMP = 0.2;               // secondary-flash jump on top of residual glow
const FLASH_STRENGTH_BASE = 0.55;

const CHORD_VOICES = 8;               // v2: 6 R9 voices + 2 for the 8-note finale chord
const DRUM_VOICES = 3;
const MASTER_SMOOTH_TC = 0.06;

const DEFAULT_SEED = 0x20770915;
const NOOP = () => {};

// ── v3: firework burst pool (fixed 8 voices, built once with the graph) ─────────────────────────
// One scheduled burst = one pooled voice: brown-noise low boom (LP sweep) + white-noise crack pop
// (BP sweep) + white-noise crackle tail (HP + stuttered gain envelope) + sine whistle sweep, all
// summed into one per-voice StereoPanner → master. Idle voices sit at 0.0001 gains.
const BURST_VOICES = 8;
const BURST_LEAD_BASE = 0.02;         // s — scheduling lead from ctx.currentTime (same as showCue)
const BURST_MAX_DELAY = 8;            // s — cap on an explicit delay argument
const BURST_STR_MIN = 0.05;           // strength clamp floor
const BURST_STR_MAX = 1.5;            // strength clamp ceiling
const BURST_POP_ATK = 0.003;          // s — crackle pop attack ramp
const BURST_BOOM_LP_Q = 0.7;
const BURST_CRACK_BP_Q = 0.8;
const BURST_CRACKLE_HP_Q = 0.7;
const BURST_KIND_SHELL = 1;           // full shell: boom + crack + crackle + whistle
const BURST_KIND_CRACKLE = 2;         // sparkle-only: crack + crackle (no boom/whistle)
// Loop offsets (s) inside the shared buffers so concurrent voices are decorrelated.
const BURST_BOOM_OFFSETS = [0.37, 1.41, 2.53, 3.31, 0.71, 1.87, 2.97, 3.73];     // in the 4 s brown buffer
const BURST_CRACK_OFFSETS = [0.11, 0.63, 1.19, 1.71, 0.37, 0.89, 1.43, 1.93];    // in the 2 s white buffer
const BURST_CRACKLE_OFFSETS = [0.41, 0.97, 1.43, 1.87, 0.23, 0.73, 1.21, 1.63];  // in the 2 s white buffer

// Program profiles ("at strength 1, before tune multipliers"; s / Hz).
//   boom    { fHi, fLo, dur, atk, peak, rate, rateSpan }   low-pass sweep fHi → fLo over dur
//   boomStages  [[frac of dur, gain × peak], …]            exponential decay milestones (end 0.0005)
//   crack   { hi, lo, dur, atk, peak, rate, rateSpan }     bandpass sweep hi → lo over dur
//   crackStages [[frac of dur, gain × peak], …]            exponential decay milestones (end 0.0004)
//   crackle { hp, dur, pops, peak, span }                  highpass pops; span = fraction of dur used
//   whistle { f0, f1, peak }                               sine sweep over profile.lead (s)
const BURST_PROFILES = Object.freeze([
  // program A — cyan tide: light airy pop, bright rising whistle, fine fast crackle (14 pops)
  Object.freeze({
    code: 21, name: 'A', panSpread: 0.55, lead: 0.16,
    boom: Object.freeze({ fHi: 210, fLo: 78, dur: 1.45, atk: 0.010, peak: 0.82, rate: 0.98, rateSpan: 0.20 }),
    boomStages: Object.freeze([[0.16, 0.44], [0.40, 0.28], [0.66, 0.14], [1.00, 0.0005]]),
    crack: Object.freeze({ hi: 2600, lo: 900, dur: 0.20, atk: 0.0035, peak: 0.46, rate: 0.92, rateSpan: 0.30 }),
    crackStages: Object.freeze([[0.30, 0.30], [0.62, 0.12], [1.00, 0.0004]]),
    crackle: Object.freeze({ hp: 3300, dur: 1.15, pops: 14, peak: 0.46, span: 0.86 }),
    whistle: Object.freeze({ f0: 1050, f1: 2350, peak: 0.085 }),
  }),
  // program B — magenta storm: dark heavy double rumble, dense gritty crackle (18 pops), falling whistle
  Object.freeze({
    code: 22, name: 'B', panSpread: 0.65, lead: 0.20,
    boom: Object.freeze({ fHi: 150, fLo: 52, dur: 2.05, atk: 0.014, peak: 1.02, rate: 0.92, rateSpan: 0.22 }),
    boomStages: Object.freeze([[0.22, 0.50], [0.44, 0.72], [0.70, 0.34], [1.00, 0.0005]]),
    crack: Object.freeze({ hi: 1900, lo: 520, dur: 0.27, atk: 0.0045, peak: 0.60, rate: 0.86, rateSpan: 0.30 }),
    crackStages: Object.freeze([[0.26, 0.34], [0.58, 0.14], [1.00, 0.0004]]),
    crackle: Object.freeze({ hp: 2400, dur: 1.55, pops: 18, peak: 0.48, span: 0.86 }),
    whistle: Object.freeze({ f0: 1450, f1: 520, peak: 0.095 }),
  }),
  // program C — white-hot finale: biggest double boom, widest bright crackle (24 pops), high whistle
  Object.freeze({
    code: 23, name: 'C', panSpread: 0.75, lead: 0.22,
    boom: Object.freeze({ fHi: 180, fLo: 46, dur: 2.45, atk: 0.012, peak: 1.18, rate: 1.02, rateSpan: 0.18 }),
    boomStages: Object.freeze([[0.12, 0.55], [0.30, 0.40], [0.46, 0.62], [0.72, 0.22], [1.00, 0.0005]]),
    crack: Object.freeze({ hi: 3100, lo: 760, dur: 0.31, atk: 0.004, peak: 0.74, rate: 1.06, rateSpan: 0.32 }),
    crackStages: Object.freeze([[0.28, 0.32], [0.60, 0.13], [1.00, 0.0004]]),
    crackle: Object.freeze({ hp: 3600, dur: 2.05, pops: 24, peak: 0.56, span: 0.86 }),
    whistle: Object.freeze({ f0: 760, f1: 2900, peak: 0.105 }),
  }),
]);

// Show-cue score table. notes = [Hz, start s, length s, gain], sorted upward (ascending chord);
// beats = kick-drum onset times; hp = chord low-pass [start, peak, end] Hz.
// R9 tables (start/peak/end) are byte-identical to round 9.
const CUE_START = {
  code: 1, dur: 1.70, swell: 0.050,
  hp: [320, 2400, 700],
  notes: [
    [146.83, 0.00, 1.35, 0.16],   // D3
    [293.66, 0.02, 1.20, 0.16],   // D4
    [349.23, 0.11, 1.15, 0.15],   // F4
    [440.00, 0.21, 1.15, 0.15],   // A4
    [587.33, 0.33, 1.25, 0.16],   // D5
  ],
  beats: [0.00, 0.34],
};
const CUE_PEAK = {
  code: 2, dur: 1.80, swell: 0.065,
  hp: [420, 3200, 900],
  notes: [
    [146.83, 0.00, 1.45, 0.15],   // D3
    [293.66, 0.00, 1.30, 0.16],   // D4
    [440.00, 0.07, 1.25, 0.16],   // A4
    [587.33, 0.14, 1.25, 0.16],   // D5
    [698.46, 0.22, 1.20, 0.14],   // F5
    [880.00, 0.30, 1.30, 0.15],   // A5
  ],
  beats: [0.00, 0.26, 0.52],
};
const CUE_END = {
  code: 3, dur: 1.90, swell: 0.050,
  hp: [300, 1800, 520],
  notes: [
    [146.83, 0.00, 1.50, 0.15],   // D3
    [293.66, 0.02, 1.40, 0.15],   // D4
    [440.00, 0.13, 1.35, 0.14],   // A4
    [587.33, 0.26, 1.50, 0.16],   // D5
  ],
  beats: [0.00, 0.46],
};
// v2 pre-show chime (fired ~3 s before a show): three rising bell notes, no kick.
const CUE_PRE = {
  code: 4, dur: 1.15, swell: 0.030,
  hp: [700, 2100, 620],
  notes: [
    [587.33, 0.00, 0.85, 0.075],  // D5
    [880.00, 0.10, 0.80, 0.070],  // A5
    [1174.66, 0.22, 0.85, 0.075], // D6
  ],
  beats: [],
};
// v2 program A — cyan tide: D major add9 arpeggio, airy bright sweep, 3 kicks.
const CUE_A = {
  code: 11, dur: 2.05, swell: 0.060,
  hp: [480, 3600, 1100],
  notes: [
    [293.66, 0.00, 1.60, 0.14],   // D4
    [440.00, 0.05, 1.50, 0.14],   // A4
    [587.33, 0.11, 1.45, 0.15],   // D5
    [659.25, 0.18, 1.40, 0.14],   // E5
    [739.99, 0.26, 1.45, 0.14],   // F#5
    [880.00, 0.35, 1.50, 0.15],   // A5
    [1174.66, 0.46, 1.55, 0.14],  // D6
  ],
  beats: [0.00, 0.28, 0.56],
};
// v2 program B — magenta storm: B minor, dark low sweep, 4 kicks.
const CUE_B = {
  code: 12, dur: 2.15, swell: 0.075,
  hp: [260, 2200, 420],
  notes: [
    [123.47, 0.00, 1.70, 0.16],   // B2
    [246.94, 0.00, 1.55, 0.15],   // B3
    [293.66, 0.09, 1.45, 0.14],   // D4
    [369.99, 0.17, 1.40, 0.13],   // F#4
    [493.88, 0.25, 1.45, 0.15],   // B4
    [587.33, 0.32, 1.40, 0.14],   // D5
    [698.46, 0.40, 1.45, 0.15],   // F5
  ],
  beats: [0.00, 0.22, 0.44, 0.66],
};
// v2 program C — white-hot finale: D major blaze, 8 rising notes, widest sweep, 4 kicks.
const CUE_C = {
  code: 13, dur: 2.20, swell: 0.085,
  hp: [380, 4600, 900],
  notes: [
    [146.83, 0.00, 1.80, 0.15],   // D3
    [293.66, 0.00, 1.65, 0.15],   // D4
    [440.00, 0.05, 1.55, 0.14],   // A4
    [587.33, 0.11, 1.50, 0.15],   // D5
    [739.99, 0.18, 1.50, 0.14],   // F#5
    [880.00, 0.25, 1.50, 0.15],   // A5
    [1174.66, 0.33, 1.55, 0.15],  // D6
    [1760.00, 0.42, 1.60, 0.13],  // A6
  ],
  beats: [0.00, 0.20, 0.40, 0.60],
};

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

// tune read: finite, non-negative, capped at 4×; anything else falls back to 1 (R9 default).
function tuneVal(v) {
  return (typeof v === 'number' && Number.isFinite(v) && v >= 0) ? (v > 4 ? 4 : v) : 1;
}

// Deterministic PRNG (mulberry32). Every buffer and thunder choice is a pure function of the
// seed, so two builds with the same opts are identical.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function isAudioContext(c) {
  return !!c && typeof c.createGain === 'function' && typeof c.createBufferSource === 'function'
    && typeof c.createBiquadFilter === 'function' && typeof c.createOscillator === 'function'
    && typeof c.createBuffer === 'function';
}

// 2 s of white noise, uniform in [-1, 1]. White noise has no loop seam to hide: every sample is
// an independent draw, so the wrap point is just another sample step.
function makeRainBuffer(ctx, sr, stream) {
  const len = Math.max(1, Math.round(sr * RAIN_SECONDS));
  const buf = ctx.createBuffer(1, len, sr);
  const data = buf.getChannelData(0);
  for (let i = 0; i < len; i++) data[i] = stream() * 2 - 1;
  return buf;
}

// 4 s of leaky-integrator brown noise, low-heavy so the 90–160 Hz thunder low-pass still has
// body. The loop point is crossfaded (tail continues from raw[len], blended into raw[0..xf]) so
// the continuously-looping voice pool never clicks. Peak-normalised to 0.85.
function makeThunderBuffer(ctx, sr, stream) {
  const len = Math.max(2, Math.round(sr * THUNDER_SECONDS));
  const xf = Math.min(len >> 1, Math.max(1, Math.round(sr * THUNDER_XFADE)));
  const buf = ctx.createBuffer(1, len, sr);
  const data = buf.getChannelData(0);
  const raw = new Float32Array(len + xf);
  let b = 0, peak = 0;
  for (let i = 0; i < len + xf; i++) {
    b = 0.992 * b + 0.16 * (stream() * 2 - 1);
    raw[i] = b;
    const a = b < 0 ? -b : b;
    if (a > peak) peak = a;
  }
  const norm = peak > 1e-6 ? 0.85 / peak : 0;
  for (let i = 0; i < len; i++) data[i] = raw[i] * norm;
  for (let i = 0; i < xf; i++) {
    const w = i / xf;
    data[i] = (raw[len + i] * (1 - w) + raw[i] * w) * norm;
  }
  return buf;
}

function tryStop(node) {
  try { if (node && typeof node.stop === 'function') node.stop(); } catch (e) { /* never started */ }
}

// Form string → code. Returns 0 for unknown forms (caller returns false with no side effects).
function parseForm(f) {
  if (f === FORM_NEAR || f === FORM_FAR || f === FORM_ROLL) return f;
  if (typeof f !== 'string') return 0;
  if (f === 'near' || f === 'close' || f === 'crack' || f === 'n') return FORM_NEAR;
  if (f === 'far' || f === 'distant' || f === 'remote' || f === 'f') return FORM_FAR;
  if (f === 'roll' || f === 'rolling' || f === 'rumble' || f === 'long' || f === 'r') return FORM_ROLL;
  return 0;
}

// Program alias set → cue code 11/12/13. Accepts m5's numeric program ints (0=A, 1=B, 2=C)
// and the string alias set. Returns 0 when not a program name.
function parseProgram(p) {
  if (p === 0) return 11;
  if (p === 1) return 12;
  if (p === 2) return 13;
  if (typeof p !== 'string') return 0;
  if (p === 'A' || p === 'a' || p === 'cyan' || p === 'tide' || p === 'programA' || p === 'program-a'
    || p === 'showA' || p === 'startA' || p === 'Acyan') return 11;
  if (p === 'B' || p === 'b' || p === 'magenta' || p === 'storm' || p === 'programB' || p === 'program-b'
    || p === 'showB' || p === 'startB' || p === 'Bmagenta') return 12;
  if (p === 'C' || p === 'c' || p === 'white' || p === 'whitehot' || p === 'finale' || p === 'programC'
    || p === 'program-c' || p === 'showC' || p === 'startC') return 13;
  return 0;
}

// Cue kind → resolution: 1/2/3 = R9 start/peak/end, 4 = pre, 11/12/13 = program, −1 = "needs a
// program argument" ('program' | 'theme'), 0 = unknown. Kinds are strings (R9 contract) plus
// m5's numeric program ints 0/1/2 (-> 11/12/13); anything else returns 0 (caller returns false).
function parseKind(kind) {
  if (kind === 'start') return 1;
  if (kind === 'peak') return 2;
  if (kind === 'end') return 3;
  if (kind === 'pre' || kind === 'preA' || kind === 'preB' || kind === 'preC' || kind === 'tick') return 4;
  // v3 firework kinds: 20 = full shell, 21 = sparkle-only crackle (never collide with R10 kinds)
  if (kind === 'burst' || kind === 'BURST' || kind === 'firework' || kind === 'fireworks'
    || kind === 'fw' || kind === 'shell' || kind === 'salvo') return 20;
  if (kind === 'crackle' || kind === 'CRACKLE' || kind === 'crack' || kind === 'spark'
    || kind === 'sparkle') return 21;
  if (kind === 'program' || kind === 'theme' || kind === 'show') return -1;
  const p = parseProgram(kind);
  if (p) return p;
  return 0;
}

function cueForProgram(code) {
  if (code === 11) return CUE_A;
  if (code === 12) return CUE_B;
  return CUE_C;
}

function burstProfileForProgram(code) {
  if (code === 11) return BURST_PROFILES[0];
  if (code === 12) return BURST_PROFILES[1];
  return BURST_PROFILES[2];
}

export function createNightAudio(opts = {}) {
  const options = (opts && typeof opts === 'object') ? opts : {};
  const seed = Number.isFinite(options.seed) ? (options.seed >>> 0) : DEFAULT_SEED;
  const getFlashFn = typeof options.getFlash === 'function' ? options.getFlash : null;
  const getContextFn = typeof options.getContext === 'function' ? options.getContext : null;
  const isMutedFn = typeof options.isMuted === 'function' ? options.isMuted : null;

  let volume = Number.isFinite(options.volume) ? clamp01(options.volume) : 1;
  let enabled = options.enabled !== false;
  let disposed = false;
  let ctx = isAudioContext(options.context) ? options.context : null;
  let ownsContext = false;
  let built = false;
  let buildFailed = false;
  let timeAcc = 0;
  let resumeCooldown = 0;
  let flashPrev = 0;
  let thunderNext = 0;
  let burstNext = 0;
  // Separate streams: schedule (R9 draw order), auto-form, auto-pan. Fixed buffer streams are
  // derived from the seed exactly as in R9 so the PCM buffers stay byte-identical.
  const thunderRnd = mulberry32((seed ^ 0x51ED270B) >>> 0);
  const formRnd = mulberry32((seed ^ 0x3C7A19D5) >>> 0);
  const panRnd = mulberry32((seed ^ 0x6D1F0C4B) >>> 0);
  // v3 firework streams: profile variation + pan. Disjoint from every R10 stream, so burst calls
  // never shift the R9/R10 thunder schedule or its auto form/pan sequence.
  const burstRnd = mulberry32((seed ^ 0x1F7A3C95) >>> 0);
  const burstPanRnd = mulberry32((seed ^ 0x4B8E2D61) >>> 0);

  // Live tuning knobs (defaults 1 = exact R9 levels). Read each update/schedule; safe to mutate.
  const tune = {
    master: 1,
    rainHiss: 1,
    rainLow: 1,
    rainMid: 1,
    rainHigh: 1,
    thunder: 1,
    cue: 1,
    pan: 1,
    // v3 firework burst knobs (defaults 1; never read by any R10 code path)
    burst: 1,
    burstBoom: 1,
    burstCrackle: 1,
    burstPan: 1,
  };

  // Persistent graph handles — created once in buildGraph(), never per frame.
  let master = null;
  let hissSrc = null, hissHp = null, hissBp = null, hissGain = null;
  let lowSrc = null, lowLp = null, lowGain = null;
  let midSrc = null, midBp = null, midGain = null;
  let highSrc = null, highHp = null, highGain = null;
  let thunderSources = null, thunderFilters = null, thunderGains = null;
  let crackSources = null, crackFilters = null, crackGains = null;
  let panners = null;
  let chordFilter = null, chordOscs = null, chordGains = null;
  let drumOscs = null, drumGains = null;
  let swellSrc = null, swellBp = null, swellGain = null;
  let rainBuf = null, thunderBuf = null;
  // v3 firework burst voice pool handles (arrays of length BURST_VOICES, built once)
  let burstPanners = null;
  let burstBoomSrcs = null, burstBoomLps = null, burstBoomGains = null;
  let burstCrackSrcs = null, burstCrackBps = null, burstCrackGains = null;
  let burstCrackleSrcs = null, burstCrackleHps = null, burstCrackleGains = null;
  let burstWhistleOscs = null, burstWhistleGains = null;
  // v3 burst-argument scratch (parseBurstExtra writes, showCue/burst read) — no per-call objects
  let burstArgStrength = 1;
  let burstArgPan = 0;
  let burstArgAuto = true;
  let burstArgDelay = 0;
  let burstArgKind = BURST_KIND_SHELL;

  let lastHissTarget = 0;
  let lastLowTarget = 0;
  let lastMidTarget = 0;
  let lastHighTarget = 0;
  let lastMasterTarget = -1;

  // All counters are finite numbers (or booleans) from construction to dispose; no AudioContext
  // leaves them at their zero defaults so a probe can read "no audio" from counts.available.
  // The first 26 keys are the round-9 contract (same names, same meanings).
  const counts = {
    available: false,
    enabled: enabled,
    muted: false,
    running: false,
    frames: 0,
    updates: 0,
    nodes: 0,
    bufferBytes: 0,
    sampleRate: 0,
    volume: volume,
    thunders: 0,
    autoThunders: 0,
    cues: 0,
    lastCue: 0,
    rainGain: 0,
    rainLowGain: 0,
    masterGain: 0,
    visibility: 0,
    gust: 0,
    flash: 0,
    lastThunderStrength: 0,
    lastThunderDelay: 0,
    lastThunderDur: 0,
    lastThunderCutoff: 0,
    lastThunderCutoffLo: 0,
    // ── v2 additions ─────────────────────────────────────────────────────────────
    rainMidGain: 0,
    rainHighGain: 0,
    squall: 0,
    rainLayers: RAIN_LAYERS,
    hasPanner: false,
    thunderNear: 0,
    thunderFar: 0,
    thunderRoll: 0,
    lastThunderForm: 0,
    lastThunderPan: 0,
    cuesStart: 0,
    cuesPeak: 0,
    cuesEnd: 0,
    cuesPre: 0,
    cuesA: 0,
    cuesB: 0,
    cuesC: 0,
    // ── v3 additions (all finite numbers; fixed key set) ─────────────────────────────────────
    bursts: 0,
    cuesBurst: 0,
    burstsA: 0,
    burstsB: 0,
    burstsC: 0,
    burstCrackles: 0,
    burstVoices: BURST_VOICES,
    lastBurstKind: 0,
    lastBurstProgram: -1,
    lastBurstCode: 0,
    lastBurstVoice: 0,
    lastBurstStrength: 0,
    lastBurstPan: 0,
    lastBurstDelay: 0,
    lastBurstDur: 0,
    lastBurstCutoff: 0,
    lastBurstCutoffLo: 0,
    lastBurstCrackleDur: 0,
    lastBurstPops: 0,
  };

  function readMuted() {
    if (!isMutedFn) return false;
    try { return !!isMutedFn(); } catch (e) { return false; }
  }

  function readFlash(state) {
    if (getFlashFn) {
      try {
        const v = getFlashFn();
        return (typeof v === 'number' && Number.isFinite(v)) ? clamp01(v) : 0;
      } catch (e) { return 0; }
    }
    if (state && Number.isFinite(state.flash)) return clamp01(state.flash);
    return 0;
  }

  function targetMaster() {
    if (!enabled || readMuted()) return 0;
    return MASTER_GAIN * volume * tuneVal(tune.master);
  }

  function buildGraph() {
    const sr = (typeof ctx.sampleRate === 'number' && ctx.sampleRate > 0) ? ctx.sampleRate : 48000;
    let n = 0;

    rainBuf = makeRainBuffer(ctx, sr, mulberry32((seed ^ 0xA53C9E1D) >>> 0));
    thunderBuf = makeThunderBuffer(ctx, sr, mulberry32((seed ^ 0x02F6E2B1) >>> 0));
    counts.sampleRate = sr;
    counts.bufferBytes = (rainBuf.length + thunderBuf.length) * 4;

    // master → destination
    master = ctx.createGain(); n++;
    master.gain.value = targetMaster();
    master.connect(ctx.destination);

    // rain layer A — hiss: 2 s loop white noise → highpass → bandpass 2.2 kHz Q 0.5 → gain (R9)
    hissSrc = ctx.createBufferSource(); n++;
    hissSrc.buffer = rainBuf; hissSrc.loop = true;
    hissHp = ctx.createBiquadFilter(); n++;
    hissHp.type = 'highpass'; hissHp.frequency.value = RAIN_HIGHPASS_HZ; hissHp.Q.value = RAIN_HIGHPASS_Q;
    hissBp = ctx.createBiquadFilter(); n++;
    hissBp.type = 'bandpass'; hissBp.frequency.value = RAIN_BANDPASS_HZ; hissBp.Q.value = RAIN_BANDPASS_Q;
    hissGain = ctx.createGain(); n++;
    hissGain.gain.value = 0;
    hissSrc.connect(hissHp); hissHp.connect(hissBp); hissBp.connect(hissGain); hissGain.connect(master);

    // rain layer B — low-pass rain curtain, offset into the same loop to decorrelate (R9)
    lowSrc = ctx.createBufferSource(); n++;
    lowSrc.buffer = rainBuf; lowSrc.loop = true;
    lowLp = ctx.createBiquadFilter(); n++;
    lowLp.type = 'lowpass'; lowLp.frequency.value = RAIN_LOWPASS_HZ; lowLp.Q.value = RAIN_LOWPASS_Q;
    lowGain = ctx.createGain(); n++;
    lowGain.gain.value = 0;
    lowSrc.connect(lowLp); lowLp.connect(lowGain); lowGain.connect(master);

    // rain layer C — v2 mid patter: bandpass ~1.05 kHz Q 0.9 (body of rain on hard surfaces)
    midSrc = ctx.createBufferSource(); n++;
    midSrc.buffer = rainBuf; midSrc.loop = true;
    midBp = ctx.createBiquadFilter(); n++;
    midBp.type = 'bandpass'; midBp.frequency.value = RAIN_MID_BP_HZ; midBp.Q.value = RAIN_MID_BP_Q;
    midGain = ctx.createGain(); n++;
    midGain.gain.value = 0;
    midSrc.connect(midBp); midBp.connect(midGain); midGain.connect(master);

    // rain layer D — v2 high sizzle: highpass 3.8 kHz Q 0.7 (droplet hiss that gusts hardest)
    highSrc = ctx.createBufferSource(); n++;
    highSrc.buffer = rainBuf; highSrc.loop = true;
    highHp = ctx.createBiquadFilter(); n++;
    highHp.type = 'highpass'; highHp.frequency.value = RAIN_HIGH_HP_HZ; highHp.Q.value = RAIN_HIGH_HP_Q;
    highGain = ctx.createGain(); n++;
    highGain.gain.value = 0;
    highSrc.connect(highHp); highHp.connect(highGain); highGain.connect(master);

    // per-voice stereo panners for the thunder pool, when the context supports them
    const stereo = typeof ctx.createStereoPanner === 'function';
    if (stereo) {
      try {
        panners = new Array(THUNDER_VOICES);
        for (let i = 0; i < THUNDER_VOICES; i++) { panners[i] = ctx.createStereoPanner(); n++; }
      } catch (e) {
        panners = null;
      }
    }
    counts.hasPanner = !!panners;

    // thunder voice pool: 3 × (brown-noise boom + white-noise crack transient) → panner → master
    thunderSources = new Array(THUNDER_VOICES);
    thunderFilters = new Array(THUNDER_VOICES);
    thunderGains = new Array(THUNDER_VOICES);
    crackSources = new Array(THUNDER_VOICES);
    crackFilters = new Array(THUNDER_VOICES);
    crackGains = new Array(THUNDER_VOICES);
    for (let i = 0; i < THUNDER_VOICES; i++) {
      const out = panners ? panners[i] : master;
      if (panners) { panners[i].connect(master); }

      const s = ctx.createBufferSource(); n++;
      s.buffer = thunderBuf; s.loop = true;
      const f = ctx.createBiquadFilter(); n++;
      f.type = 'lowpass'; f.frequency.value = 120; f.Q.value = 0.7;
      const g = ctx.createGain(); n++;
      g.gain.value = 0;
      s.connect(f); f.connect(g); g.connect(out);
      thunderSources[i] = s; thunderFilters[i] = f; thunderGains[i] = g;

      const cs = ctx.createBufferSource(); n++;
      cs.buffer = rainBuf; cs.loop = true;
      const cf = ctx.createBiquadFilter(); n++;
      cf.type = 'bandpass'; cf.frequency.value = NEAR_CRACK_BP_REST; cf.Q.value = NEAR_CRACK_BP_Q;
      const cg = ctx.createGain(); n++;
      cg.gain.value = 0;
      cs.connect(cf); cf.connect(cg); cg.connect(out);
      crackSources[i] = cs; crackFilters[i] = cf; crackGains[i] = cg;
    }

    // show-cue chord pool: 8 oscillators → shared lowpass sweep → master (voice 0 = root triangle)
    chordFilter = ctx.createBiquadFilter(); n++;
    chordFilter.type = 'lowpass'; chordFilter.frequency.value = 320; chordFilter.Q.value = 0.8;
    chordFilter.connect(master);
    chordOscs = new Array(CHORD_VOICES);
    chordGains = new Array(CHORD_VOICES);
    for (let i = 0; i < CHORD_VOICES; i++) {
      const o = ctx.createOscillator(); n++;
      o.type = i === 0 ? 'triangle' : 'sawtooth';
      o.frequency.value = 220;
      const g = ctx.createGain(); n++;
      g.gain.value = 0;
      o.connect(g); g.connect(chordFilter);
      chordOscs[i] = o; chordGains[i] = g;
    }

    // show-cue kick drums: 3 sine voices
    drumOscs = new Array(DRUM_VOICES);
    drumGains = new Array(DRUM_VOICES);
    for (let i = 0; i < DRUM_VOICES; i++) {
      const o = ctx.createOscillator(); n++;
      o.type = 'sine'; o.frequency.value = 60;
      const g = ctx.createGain(); n++;
      g.gain.value = 0;
      o.connect(g); g.connect(master);
      drumOscs[i] = o; drumGains[i] = g;
    }

    // show-cue noise swell: rain buffer → bandpass → gain
    swellSrc = ctx.createBufferSource(); n++;
    swellSrc.buffer = rainBuf; swellSrc.loop = true;
    swellBp = ctx.createBiquadFilter(); n++;
    swellBp.type = 'bandpass'; swellBp.frequency.value = 1400; swellBp.Q.value = 0.7;
    swellGain = ctx.createGain(); n++;
    swellGain.gain.value = 0;
    swellSrc.connect(swellBp); swellBp.connect(swellGain); swellGain.connect(master);

    // ── v3 firework burst pool: 8 fixed voices, silent until a cue schedules them ──────────────
    // per voice: boom (4 s brown loop → LP Q 0.7 → gain) + crack (2 s white loop → BP Q 0.8 →
    // gain) + crackle (2 s white loop → HP Q 0.7 → gain) + whistle (sine osc → gain)
    // → per-voice StereoPanner (when available) → master. 11 nodes per voice (+1 panner).
    if (stereo) {
      try {
        burstPanners = new Array(BURST_VOICES);
        for (let i = 0; i < BURST_VOICES; i++) { burstPanners[i] = ctx.createStereoPanner(); n++; }
      } catch (e) {
        burstPanners = null;
      }
    }
    burstBoomSrcs = new Array(BURST_VOICES);
    burstBoomLps = new Array(BURST_VOICES);
    burstBoomGains = new Array(BURST_VOICES);
    burstCrackSrcs = new Array(BURST_VOICES);
    burstCrackBps = new Array(BURST_VOICES);
    burstCrackGains = new Array(BURST_VOICES);
    burstCrackleSrcs = new Array(BURST_VOICES);
    burstCrackleHps = new Array(BURST_VOICES);
    burstCrackleGains = new Array(BURST_VOICES);
    burstWhistleOscs = new Array(BURST_VOICES);
    burstWhistleGains = new Array(BURST_VOICES);
    for (let i = 0; i < BURST_VOICES; i++) {
      const out = burstPanners ? burstPanners[i] : master;
      if (burstPanners) { burstPanners[i].connect(master); }

      const bs = ctx.createBufferSource(); n++;
      bs.buffer = thunderBuf; bs.loop = true;
      const bf = ctx.createBiquadFilter(); n++;
      bf.type = 'lowpass'; bf.frequency.value = 140; bf.Q.value = BURST_BOOM_LP_Q;
      const bg = ctx.createGain(); n++;
      bg.gain.value = 0;
      bs.connect(bf); bf.connect(bg); bg.connect(out);
      burstBoomSrcs[i] = bs; burstBoomLps[i] = bf; burstBoomGains[i] = bg;

      const cs = ctx.createBufferSource(); n++;
      cs.buffer = rainBuf; cs.loop = true;
      const cf = ctx.createBiquadFilter(); n++;
      cf.type = 'bandpass'; cf.frequency.value = 1800; cf.Q.value = BURST_CRACK_BP_Q;
      const cg = ctx.createGain(); n++;
      cg.gain.value = 0;
      cs.connect(cf); cf.connect(cg); cg.connect(out);
      burstCrackSrcs[i] = cs; burstCrackBps[i] = cf; burstCrackGains[i] = cg;

      const ks = ctx.createBufferSource(); n++;
      ks.buffer = rainBuf; ks.loop = true;
      const kf = ctx.createBiquadFilter(); n++;
      kf.type = 'highpass'; kf.frequency.value = 2800; kf.Q.value = BURST_CRACKLE_HP_Q;
      const kg = ctx.createGain(); n++;
      kg.gain.value = 0;
      ks.connect(kf); kf.connect(kg); kg.connect(out);
      burstCrackleSrcs[i] = ks; burstCrackleHps[i] = kf; burstCrackleGains[i] = kg;

      const wo = ctx.createOscillator(); n++;
      wo.type = 'sine'; wo.frequency.value = 1200;
      const wg = ctx.createGain(); n++;
      wg.gain.value = 0;
      wo.connect(wg); wg.connect(out);
      burstWhistleOscs[i] = wo; burstWhistleGains[i] = wg;
    }

    // One start per persistent source; they run silently behind their gain envelopes.
    hissSrc.start(0);
    lowSrc.start(0, RAIN_LOW_OFFSET);
    midSrc.start(0, RAIN_MID_OFFSET);
    highSrc.start(0, RAIN_HIGH_OFFSET);
    for (let i = 0; i < THUNDER_VOICES; i++) {
      thunderSources[i].start(0, i * 1.3);
      crackSources[i].start(0, 0.17 + i * 0.61);
    }
    swellSrc.start(0, 1.1);
    for (let i = 0; i < BURST_VOICES; i++) {
      burstBoomSrcs[i].start(0, BURST_BOOM_OFFSETS[i]);
      burstCrackSrcs[i].start(0, BURST_CRACK_OFFSETS[i]);
      burstCrackleSrcs[i].start(0, BURST_CRACKLE_OFFSETS[i]);
      burstWhistleOscs[i].start(0);
    }
    for (let i = 0; i < CHORD_VOICES; i++) chordOscs[i].start(0);
    for (let i = 0; i < DRUM_VOICES; i++) drumOscs[i].start(0);

    counts.nodes = n;
    counts.available = true;
    counts.running = ctx.state === 'running';
    lastHissTarget = 0;
    lastLowTarget = 0;
    lastMidTarget = 0;
    lastHighTarget = 0;
    lastMasterTarget = master.gain.value;
    counts.masterGain = lastMasterTarget;
  }

  function ensureContext() {
    if (disposed || buildFailed) return false;
    if (!ctx) {
      if (getContextFn) {
        // A provider was supplied: wait for that context (e.g. GameAudio's ctx after its
        // resume-on-gesture init) instead of creating a second AudioContext.
        let c = null;
        try { c = getContextFn(); } catch (e) { c = null; }
        if (!isAudioContext(c)) return false;
        ctx = c;
        ownsContext = false;
      } else {
        const g = typeof globalThis !== 'undefined' ? globalThis : null;
        const AC = g && (g.AudioContext || g.webkitAudioContext);
        if (typeof AC !== 'function') return false;
        let c = null;
        try { c = new AC(); ownsContext = true; } catch (e) { return false; }
        if (!isAudioContext(c)) return false;
        ctx = c;
        ownsContext = true;
      }
    }
    if (built) return true;
    try {
      buildGraph();
      built = true;
    } catch (e) {
      if (ownsContext && ctx && typeof ctx.close === 'function') {
        try { const p = ctx.close(); if (p && typeof p.catch === 'function') p.catch(NOOP); } catch (e2) { /* ignore */ }
      }
      ctx = null;
      ownsContext = false;
      buildFailed = true;
      counts.available = false;
      counts.nodes = 0;
      return false;
    }
    return true;
  }

  // Throttled resume for a suspended context (autoplay policy). Steady-state when running: one
  // state comparison. The retry cadence is frame-based (every 120 calls ≈ 2 s) so it works even
  // when a caller passes a frozen elapsed. No JS allocation: the catch handler is module NOOP.
  function pokeResume() {
    if (!ctx || ctx.state !== 'suspended') { resumeCooldown = 0; return; }
    if (typeof ctx.resume !== 'function') return;
    if (resumeCooldown > 0) { resumeCooldown--; return; }
    resumeCooldown = 120;
    try {
      const p = ctx.resume();
      if (p && typeof p.catch === 'function') p.catch(NOOP);
    } catch (e) { /* ignore */ }
  }

  function applyMasterNow() {
    if (disposed || !ctx || !master) return;
    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const muted = readMuted();
    const target = (!enabled || muted) ? 0 : MASTER_GAIN * volume * tuneVal(tune.master);
    counts.muted = muted;
    counts.masterGain = target;
    if (Math.abs(target - lastMasterTarget) > 1e-4) {
      master.gain.setTargetAtTime(target, now, MASTER_SMOOTH_TC);
      lastMasterTarget = target;
    }
  }

  // Auto form pick for a flash-driven strike: strong strokes close, weak strokes distant.
  // Deterministic via the dedicated form stream (never touches the R9 schedule stream).
  function pickAutoForm(flash) {
    const f = formRnd();
    if (flash >= 0.7) return f < 0.55 ? FORM_NEAR : FORM_ROLL;
    if (flash >= 0.35) return f < 0.65 ? FORM_ROLL : (f < 0.85 ? FORM_FAR : FORM_NEAR);
    return f < 0.55 ? FORM_FAR : FORM_ROLL;
  }

  function autoPanFor(form) {
    const spread = form === FORM_NEAR ? PAN_SPREAD_NEAR : form === FORM_FAR ? PAN_SPREAD_FAR : PAN_SPREAD_ROLL;
    return (panRnd() * 2 - 1) * spread;
  }

  // Schedule one thunder strike on the next pooled voice. Node count is constant.
  // form = FORM_ROLL | FORM_NEAR | FORM_FAR; pan = −1..1 (pre tune.pan); auto = flash-triggered.
  function scheduleThunder(strength, form, pan, auto) {
    const s = clamp(strength, 0.05, 1.5);
    const s01 = clamp01(s / 1.5);
    // Exactly 4 draws in the R9 order — roll strikes reproduce the R9 schedule for the seed.
    const r1 = thunderRnd(), r2 = thunderRnd(), r3 = thunderRnd(), r4 = thunderRnd();
    let delay, dur, fHi, fLo, peak, atk, prRate;
    if (form === FORM_NEAR) {
      delay = NEAR_DELAY_MIN + NEAR_DELAY_SPAN * r1;                                  // 0.04 .. 0.30 s
      dur = clamp(NEAR_DUR_MIN + (NEAR_DUR_MAX - NEAR_DUR_MIN) * (0.45 * s01 + 0.55 * r2),
        NEAR_DUR_MIN, NEAR_DUR_MAX);                                                   // 1.0 .. 2.4 s
      fHi = NEAR_LP_HI_MIN + NEAR_LP_HI_SPAN * r3;                                     // 220 .. 480 Hz
      fLo = clamp(fHi * (0.38 + 0.14 * r4), NEAR_LP_FLOOR, NEAR_LP_CEIL);              // 70 .. 180 Hz
      peak = NEAR_PEAK * s;
      atk = NEAR_ATTACK_MIN + NEAR_ATTACK_SPAN * r4;                                   // 0.012 .. 0.040 s
      prRate = 1.05 + 0.25 * r2;
    } else if (form === FORM_FAR) {
      delay = FAR_DELAY_MIN + FAR_DELAY_SPAN * r1;                                     // 0.8 .. 3.0 s
      dur = clamp(FAR_DUR_MIN + FAR_DUR_SPAN * (0.40 * s01 + 0.60 * r2),
        FAR_DUR_MIN, FAR_DUR_MIN + FAR_DUR_SPAN);                                      // 2.8 .. 5.2 s
      fHi = FAR_LP_HI_MIN + FAR_LP_HI_SPAN * r3;                                       // 70 .. 115 Hz
      fLo = Math.max(FAR_LP_FLOOR, fHi * (0.58 + 0.18 * r4));                          // 42 .. ~81 Hz
      peak = (FAR_PEAK_MIN + FAR_PEAK_SPAN * r2) * s;                                  // 0.42..0.62 × s
      atk = FAR_ATTACK_MIN + FAR_ATTACK_SPAN * r4;                                     // 0.22 .. 0.60 s
      prRate = 0.62 + 0.26 * r2;
    } else {
      // roll — R9 verbatim (same formulas, same ranges, same draw usage)
      form = FORM_ROLL;
      delay = THUNDER_DELAY_MIN + THUNDER_DELAY_SPAN * r1;                             // 0.3 .. 1.5 s
      dur = clamp(THUNDER_DUR_MIN + THUNDER_DUR_SPAN * (0.45 * s01 + 0.55 * r2),
        THUNDER_DUR_MIN, THUNDER_DUR_MAX);                                             // 1.4 .. 3.2 s
      fHi = (THUNDER_LP_MIN + 20) + (THUNDER_LP_MAX - THUNDER_LP_MIN - 20) * r3;       // 110 .. 160 Hz
      fLo = Math.max(THUNDER_LP_MIN, fHi * (0.62 + 0.20 * r4));                        // 90 .. ~131 Hz
      peak = THUNDER_PEAK * s;
      atk = THUNDER_ATTACK_MIN + THUNDER_ATTACK_SPAN * r4;                             // 0.05 .. 0.10 s
      prRate = 0.82 + 0.36 * r2;
    }
    const tt = tuneVal(tune.thunder);
    peak *= tt;
    if (peak < 1e-4) peak = 1e-4;   // exponential ramps need a strictly positive target
    let crackDur = 0, crackHi = 0, crackLo = 0, crackAtk = 0, crackPeak = 0;
    if (form === FORM_NEAR) {
      crackDur = NEAR_CRACK_DUR_MIN + NEAR_CRACK_DUR_SPAN * r3;                        // 0.16 .. 0.40 s
      crackHi = 1900 + 900 * r1;                                                       // 1900 .. 2800 Hz
      crackLo = 420 + 300 * r4;                                                        // 420 .. 720 Hz
      crackAtk = NEAR_CRACK_ATK_MIN + NEAR_CRACK_ATK_SPAN * r2;                        // 0.004 .. 0.012 s
      crackPeak = NEAR_CRACK_PEAK * s * tt;
      if (crackPeak < 1e-4) crackPeak = 1e-4;
    }
    pan = clamp(pan * tuneVal(tune.pan), -1, 1);
    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const t0 = now + delay;

    const idx = thunderNext;
    thunderNext = (thunderNext + 1) % THUNDER_VOICES;
    const src = thunderSources[idx];
    const f = thunderFilters[idx].frequency;
    const g = thunderGains[idx].gain;

    // Boom gain: quick attack, decay, rolling swells, tail. All targets > 0 for exp ramps.
    g.cancelScheduledValues(now);
    g.setValueAtTime(0.0001, now);
    g.setValueAtTime(0.0001, t0);
    g.linearRampToValueAtTime(peak, t0 + atk);
    if (form === FORM_NEAR) {
      g.exponentialRampToValueAtTime(peak * 0.42, t0 + dur * 0.09);
      g.exponentialRampToValueAtTime(peak * 0.66, t0 + dur * 0.21);
      g.exponentialRampToValueAtTime(peak * 0.28, t0 + dur * 0.46);
      g.exponentialRampToValueAtTime(peak * 0.50, t0 + dur * 0.58);
      g.exponentialRampToValueAtTime(0.0005, t0 + dur);
    } else if (form === FORM_FAR) {
      g.exponentialRampToValueAtTime(peak * 0.62, t0 + dur * 0.28);
      g.exponentialRampToValueAtTime(peak * 0.80, t0 + dur * 0.50);
      g.exponentialRampToValueAtTime(peak * 0.36, t0 + dur * 0.76);
      g.exponentialRampToValueAtTime(0.0004, t0 + dur);
    } else {
      g.exponentialRampToValueAtTime(peak * 0.30, t0 + dur * 0.34);
      g.exponentialRampToValueAtTime(peak * 0.52, t0 + dur * 0.48);
      g.exponentialRampToValueAtTime(peak * 0.12, t0 + dur * 0.74);
      g.exponentialRampToValueAtTime(0.0005, t0 + dur);
    }

    // Low-pass sweeps inside the form's band.
    f.cancelScheduledValues(now);
    f.setValueAtTime(fHi, t0);
    f.exponentialRampToValueAtTime(fLo, t0 + dur);

    // Slight per-strike playback-rate variation on the looping brown buffer.
    const pr = src.playbackRate;
    if (pr) {
      pr.cancelScheduledValues(now);
      pr.setValueAtTime(prRate, t0);
    }

    // Crack transient (white noise → bandpass): near strikes only; silenced otherwise so a
    // reused voice never leaks an old crack tail.
    const cg = crackGains[idx].gain;
    cg.cancelScheduledValues(now);
    cg.setValueAtTime(0.0001, now);
    const cf = crackFilters[idx].frequency;
    cf.cancelScheduledValues(now);
    cf.setValueAtTime(NEAR_CRACK_BP_REST, now);
    if (form === FORM_NEAR) {
      cg.setValueAtTime(0.0001, t0);
      cg.linearRampToValueAtTime(crackPeak, t0 + crackAtk);
      cg.exponentialRampToValueAtTime(crackPeak * 0.24, t0 + crackDur * 0.35);
      cg.exponentialRampToValueAtTime(crackPeak * 0.08, t0 + crackDur * 0.65);
      cg.exponentialRampToValueAtTime(0.0004, t0 + crackDur);
      cf.setValueAtTime(crackHi, t0);
      cf.exponentialRampToValueAtTime(crackLo, t0 + crackDur);
      const cpr = crackSources[idx].playbackRate;
      if (cpr) {
        cpr.cancelScheduledValues(now);
        cpr.setValueAtTime(0.90 + 0.25 * r2, t0);
      }
    }

    // Optional stereo placement: one panner per voice, scheduled at the strike onset.
    if (panners) {
      const pp = panners[idx].pan;
      pp.cancelScheduledValues(now);
      pp.setValueAtTime(pan, t0);
    }

    counts.thunders++;
    if (auto) counts.autoThunders++;
    if (form === FORM_NEAR) counts.thunderNear++;
    else if (form === FORM_FAR) counts.thunderFar++;
    else counts.thunderRoll++;
    counts.lastThunderForm = form;
    counts.lastThunderPan = pan;
    counts.lastThunderStrength = s;
    counts.lastThunderDelay = delay;
    counts.lastThunderDur = dur;
    counts.lastThunderCutoff = fHi;
    counts.lastThunderCutoffLo = fLo;
  }


  // Parse v3 burst modifiers into the closure scratch scalars (zero allocation).
  //   extra: number = strength, or object { strength|size, pan, delay, kind }.
  //   panArg: number | 'auto'; delayArg: number (s). Returns false on a malformed explicit value.
  function parseBurstExtra(extra, panArg, delayArg, kindIn) {
    burstArgStrength = 1;
    burstArgPan = 0;
    burstArgAuto = true;
    burstArgDelay = 0;
    burstArgKind = kindIn;
    if (extra !== undefined && extra !== null) {
      if (typeof extra === 'number') {
        if (!Number.isFinite(extra)) return false;
        burstArgStrength = extra;
      } else if (typeof extra === 'object') {
        if (Number.isFinite(extra.strength)) burstArgStrength = extra.strength;
        else if (Number.isFinite(extra.size)) burstArgStrength = extra.size;
        if (extra.kind === 'crackle' || extra.kind === 'crack' || extra.kind === 'spark'
          || extra.kind === 'sparkle') burstArgKind = BURST_KIND_CRACKLE;
        else if (extra.kind === 'burst' || extra.kind === 'shell' || extra.kind === 'firework'
          || extra.kind === 'salvo') burstArgKind = BURST_KIND_SHELL;
        if (extra.pan === 'auto') burstArgAuto = true;
        else if (Number.isFinite(extra.pan)) { burstArgPan = extra.pan; burstArgAuto = false; }
        if (Number.isFinite(extra.delay)) burstArgDelay = extra.delay;
      } else {
        return false;
      }
    }
    if (panArg !== undefined && panArg !== null) {
      if (panArg === 'auto') burstArgAuto = true;
      else if (Number.isFinite(panArg)) { burstArgPan = panArg; burstArgAuto = false; }
      else return false;
    }
    if (delayArg !== undefined && delayArg !== null) {
      if (!Number.isFinite(delayArg)) return false;
      burstArgDelay = delayArg;
    }
    return true;
  }

  // Schedule one v3 firework burst on the next pooled voice. Node count is constant.
  //   kind     BURST_KIND_SHELL (boom + crack + crackle + whistle) | BURST_KIND_CRACKLE (no boom/whistle)
  //   pcode    11 / 12 / 13 = program A / B / C
  //   strength 0.05..1.5 (clamped); pan = −1..1, or autoPan=true → (burstPanRnd·2−1)·profile spread;
  //   delay    0..8 s (clamped). Draw order per call: 8 profile draws, 2 per crackle pop
  //   (burstRnd), 1 pan draw (burstPanRnd — always drawn so explicit pans never shift the stream).
  function scheduleBurst(kind, pcode, strength, pan, autoPan, delay) {
    const s = clamp(strength, BURST_STR_MIN, BURST_STR_MAX);
    const profile = burstProfileForProgram(pcode);
    const boomP = profile.boom, crackP = profile.crack;
    const crackleP = profile.crackle, whistleP = profile.whistle;
    const r1 = burstRnd(), r2 = burstRnd(), r3 = burstRnd(), r4 = burstRnd();
    const r5 = burstRnd(), r6 = burstRnd(), r7 = burstRnd(), r8 = burstRnd();
    const panDraw = burstPanRnd();
    const bt = tuneVal(tune.burst), tb = tuneVal(tune.burstBoom);
    const tc = tuneVal(tune.burstCrackle);
    const tpan = tuneVal(tune.pan) * tuneVal(tune.burstPan);

    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const lead = kind === BURST_KIND_CRACKLE ? 0 : profile.lead;
    const tW = now + BURST_LEAD_BASE + clamp(delay, 0, BURST_MAX_DELAY);
    const t0 = tW + lead;

    let panEff = autoPan ? (panDraw * 2 - 1) * profile.panSpread : pan;
    panEff = clamp(panEff * tpan, -1, 1);

    const idx = burstNext;
    burstNext = (burstNext + 1) % BURST_VOICES;
    const stereoOut = burstPanners ? burstPanners[idx] : null;

    // ── boom (low thump; silent on the sparkle-only kind) ──────────────────────────────────────
    const boomFHi = boomP.fHi * (0.90 + 0.20 * r1);
    const boomFLo = boomP.fLo * (0.88 + 0.24 * r3);
    const boomDur = boomP.dur * (0.86 + 0.14 * r2);
    let boomPeak = boomP.peak * s * (0.88 + 0.12 * r4) * bt * tb;
    if (boomPeak < 1e-4) boomPeak = 1e-4;
    const bg = burstBoomGains[idx].gain;
    const bf = burstBoomLps[idx].frequency;
    const bpr = burstBoomSrcs[idx].playbackRate;
    bg.cancelScheduledValues(now);
    bg.setValueAtTime(0.0001, now);
    bf.cancelScheduledValues(now);
    bpr.cancelScheduledValues(now);
    if (kind === BURST_KIND_SHELL) {
      bg.setValueAtTime(0.0001, t0);
      bg.linearRampToValueAtTime(boomPeak, t0 + boomP.atk);
      const stages = profile.boomStages;
      for (let i = 0; i < stages.length; i++) {
        let amp = boomPeak * stages[i][1];
        if (amp < 1e-4) amp = 1e-4;
        bg.exponentialRampToValueAtTime(amp, t0 + boomDur * stages[i][0]);
      }
      bf.setValueAtTime(boomFHi, t0);
      bf.exponentialRampToValueAtTime(boomFLo, t0 + boomDur);
      bpr.setValueAtTime(boomP.rate + boomP.rateSpan * r4, t0);
    } else {
      bf.setValueAtTime(boomP.fHi, now);
      bpr.setValueAtTime(1, now);
    }

    // ── crack (shell pop) ───────────────────────────────────────────────────────────────────────
    const crackHi = crackP.hi * (0.85 + 0.30 * r5);
    const crackLo = crackHi * (crackP.lo / crackP.hi);
    let crackDur = crackP.dur * (0.85 + 0.15 * r6);
    if (kind === BURST_KIND_CRACKLE) crackDur *= 0.6;
    let crackPeak = crackP.peak * s * bt;
    if (kind === BURST_KIND_CRACKLE) crackPeak *= 0.55;
    if (crackPeak < 1e-4) crackPeak = 1e-4;
    const cg = burstCrackGains[idx].gain;
    const cf = burstCrackBps[idx].frequency;
    const cpr = burstCrackSrcs[idx].playbackRate;
    cg.cancelScheduledValues(now);
    cg.setValueAtTime(0.0001, now);
    cg.setValueAtTime(0.0001, t0);
    cg.linearRampToValueAtTime(crackPeak, t0 + crackP.atk);
    const cStages = profile.crackStages;
    for (let i = 0; i < cStages.length; i++) {
      let amp = crackPeak * cStages[i][1];
      if (amp < 1e-4) amp = 1e-4;
      cg.exponentialRampToValueAtTime(amp, t0 + crackDur * cStages[i][0]);
    }
    cf.cancelScheduledValues(now);
    cf.setValueAtTime(crackHi, t0);
    cf.exponentialRampToValueAtTime(crackLo, t0 + crackDur);
    cpr.cancelScheduledValues(now);
    cpr.setValueAtTime(crackP.rate + crackP.rateSpan * r6, t0);

    // ── crackle (stuttered sparkle tail) ────────────────────────────────────────────────────────
    const crackleDur = crackleP.dur * (0.86 + 0.14 * r7);
    let cracklePeak = crackleP.peak * s * (0.86 + 0.14 * r8) * bt * tc;
    if (cracklePeak < 1e-4) cracklePeak = 1e-4;
    const pops = crackleP.pops;
    const kg = burstCrackleGains[idx].gain;
    const kf = burstCrackleHps[idx].frequency;
    const kpr = burstCrackleSrcs[idx].playbackRate;
    kg.cancelScheduledValues(now);
    kg.setValueAtTime(0.0001, now);
    kg.setValueAtTime(0.0001, t0);
    kg.linearRampToValueAtTime(cracklePeak * 0.85, t0 + 0.045);
    let openTail = cracklePeak * 0.16;
    if (openTail < 1e-4) openTail = 1e-4;
    kg.exponentialRampToValueAtTime(openTail, t0 + crackleDur * 0.11);
    // Stutter pops: strictly increasing times (jitter < 0.5 of one slot) and each pop's decay
    // ends before the next starts; 2 draws per pop from burstRnd.
    const spanT = crackleDur * crackleP.span;
    const popLen = (spanT / pops) * 0.44;
    for (let k = 0; k < pops; k++) {
      const rj = burstRnd();
      const ra = burstRnd();
      const tk = t0 + crackleDur * 0.11 + spanT * ((k + 0.10 + 0.50 * rj) / pops);
      const amp = cracklePeak * (0.30 + 0.70 * ra);
      let popEnd = amp * 0.04;          // ring to 4 % of the pop peak before the next pop cuts it
      if (popEnd < 1e-4) popEnd = 1e-4;
      kg.setValueAtTime(0.0001, tk);
      kg.linearRampToValueAtTime(amp, tk + BURST_POP_ATK);
      kg.exponentialRampToValueAtTime(popEnd, tk + popLen);
    }
    kg.exponentialRampToValueAtTime(0.0003, t0 + crackleDur);
    kf.cancelScheduledValues(now);
    kf.setValueAtTime(crackleP.hp, t0);
    kf.exponentialRampToValueAtTime(crackleP.hp * 0.72, t0 + crackleDur);
    kpr.cancelScheduledValues(now);
    kpr.setValueAtTime(0.92 + 0.16 * r5, t0);

    // ── whistle (sine trail ending at the shell burst; silent on sparkle-only) ─────────────────
    const wg = burstWhistleGains[idx].gain;
    const wf = burstWhistleOscs[idx].frequency;
    wg.cancelScheduledValues(now);
    wg.setValueAtTime(0.0001, now);
    wf.cancelScheduledValues(now);
    if (kind === BURST_KIND_SHELL) {
      let wPeak = whistleP.peak * s * bt;
      if (wPeak < 1e-4) wPeak = 1e-4;
      wg.setValueAtTime(0.0001, tW);
      wg.linearRampToValueAtTime(wPeak, tW + 0.035);
      wg.exponentialRampToValueAtTime(0.0003, t0);
      wf.setValueAtTime(whistleP.f0, tW);
      wf.exponentialRampToValueAtTime(whistleP.f1, t0);
    } else {
      wf.setValueAtTime(whistleP.f0, now);
    }

    // ── stereo placement at the cue onset ───────────────────────────────────────────────────────
    if (stereoOut) {
      const bp = stereoOut.pan;
      bp.cancelScheduledValues(now);
      bp.setValueAtTime(panEff, tW);
    }

    counts.bursts++;
    if (pcode === 11) counts.burstsA++;
    else if (pcode === 12) counts.burstsB++;
    else counts.burstsC++;
    if (kind === BURST_KIND_CRACKLE) counts.burstCrackles++;
    counts.lastBurstKind = kind;
    counts.lastBurstProgram = pcode === 11 ? 0 : pcode === 12 ? 1 : 2;
    counts.lastBurstCode = profile.code;
    counts.lastBurstVoice = idx;
    counts.lastBurstStrength = s;
    counts.lastBurstPan = panEff;
    counts.lastBurstDelay = t0 - now;
    counts.lastBurstDur = boomDur;
    counts.lastBurstCutoff = boomFHi;
    counts.lastBurstCutoffLo = boomFLo;
    counts.lastBurstCrackleDur = crackleDur;
    counts.lastBurstPops = pops;
  }

  function update(dt, elapsed, state) {
    if (disposed) return;
    counts.frames++;
    const dtc = Number.isFinite(dt) ? clamp(dt, 0, 0.25) : 0;
    let t;
    if (Number.isFinite(elapsed)) { t = elapsed; timeAcc = elapsed; }
    else { timeAcc += dtc; t = timeAcc; }

    if (!ensureContext()) return;
    counts.updates++;
    counts.running = ctx.state === 'running';
    pokeResume();

    let night = 0, dusk = 0, storm = 0;
    if (state) {
      if (Number.isFinite(state.nightF)) night = clamp01(state.nightF);
      if (Number.isFinite(state.duskF)) dusk = clamp01(state.duskF);
      if (Number.isFinite(state.stormF)) storm = clamp01(state.stormF);
    }

    // Gust: honour state.gust when the caller provides one, else the deterministic 0.15 Hz
    // envelope shared verbatim with neon_weather v3 (0.6 sin u + 0.4 sin(2u + 1.1), normalised
    // to exactly 0.55 .. 1.00), so the rain visual and its hiss gust together.
    let gust;
    if (state && Number.isFinite(state.gust)) {
      gust = clamp(state.gust, 0, 1.5);
    } else {
      const u = TAU * GUST_HZ * t;
      const raw = 0.6 * Math.sin(u) + 0.4 * Math.sin(2 * u + 1.1);
      gust = GUST_MIN + GUST_SPAN * clamp01((raw - GUST_RAW_MIN) / GUST_RAW_SPAN);
    }
    counts.gust = gust;
    // Slow v2 gust breather on the two new layers: 0.80 .. 1.00 at 0.047 Hz.
    const squall = SQUALL_MIN + SQUALL_SPAN * (0.5 + 0.5 * Math.sin(TAU * SQUALL_HZ * t + SQUALL_PHASE));
    counts.squall = squall;

    const wet = Math.max(night, 0.7 * dusk);
    const vis = wet * (1 - 0.5 * storm);
    const hissTarget = RAIN_HISS_BASE * vis * gust * tuneVal(tune.rainHiss);
    const lowTarget = RAIN_LOW_BASE * vis * gust * tuneVal(tune.rainLow);
    const midTarget = RAIN_MID_BASE * vis * (0.35 + 0.65 * gust) * squall * tuneVal(tune.rainMid);
    const highTarget = RAIN_HIGH_BASE * vis * gust * gust * squall * tuneVal(tune.rainHigh);
    counts.visibility = vis;
    counts.rainGain = hissTarget;
    counts.rainLowGain = lowTarget;
    counts.rainMidGain = midTarget;
    counts.rainHighGain = highTarget;

    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    if (Math.abs(hissTarget - lastHissTarget) > 4e-4) {
      hissGain.gain.setTargetAtTime(hissTarget, now, RAIN_SMOOTH_TC);
      lastHissTarget = hissTarget;
    }
    if (Math.abs(lowTarget - lastLowTarget) > 4e-4) {
      lowGain.gain.setTargetAtTime(lowTarget, now, RAIN_SMOOTH_TC);
      lastLowTarget = lowTarget;
    }
    if (Math.abs(midTarget - lastMidTarget) > 4e-4) {
      midGain.gain.setTargetAtTime(midTarget, now, RAIN_SMOOTH_TC);
      lastMidTarget = midTarget;
    }
    if (Math.abs(highTarget - lastHighTarget) > 4e-4) {
      highGain.gain.setTargetAtTime(highTarget, now, RAIN_SMOOTH_TC);
      lastHighTarget = highTarget;
    }

    const muted = readMuted();
    counts.muted = muted;
    const mTarget = (!enabled || muted) ? 0 : MASTER_GAIN * volume * tuneVal(tune.master);
    counts.masterGain = mTarget;
    if (Math.abs(mTarget - lastMasterTarget) > 5e-4) {
      master.gain.setTargetAtTime(mTarget, now, MASTER_SMOOTH_TC);
      lastMasterTarget = mTarget;
    }

    // Lightning sync: rising edge on getFlash() (or state.flash) fires one thunder on the
    // pre-built voice pool — no nodes created inside update(). Form is deterministic: an optional
    // state.thunderForm ('near'|'far'|'roll') overrides the flash-strength + stream pick.
    const flash = readFlash(state);
    counts.flash = flash;
    let edge = false;
    if (flash > FLASH_ON) {
      if (flashPrev <= FLASH_ON) edge = true;
      else if (flash - flashPrev > FLASH_JUMP) edge = true;
    }
    flashPrev = flash;
    if (edge && enabled) {
      let form = 0;
      if (state) {
        if (state.thunderForm === 'near') form = FORM_NEAR;
        else if (state.thunderForm === 'far') form = FORM_FAR;
        else if (state.thunderForm === 'roll') form = FORM_ROLL;
      }
      if (form === 0) form = pickAutoForm(flash);
      scheduleThunder(FLASH_STRENGTH_BASE + (1 - FLASH_STRENGTH_BASE) * flash, form, autoPanFor(form), true);
    }
  }

  // thunder(strength = 1, form | options?, pan?)
  //   thunder(1)                      → R9 roll strike, centred (pan 0)
  //   thunder(1, 'near')              → near strike, centred
  //   thunder(1, 'far', 0.4)          → far strike panned right
  //   thunder(1, { form: 'near', pan: -0.5 })
  //   thunder(1, -0.3)                → roll strike panned left (numeric 2nd arg = pan)
  //   pan may be 'auto' for a deterministic stream pick. Unknown form → false, no side effects.
  function thunder(strength, formArg, panArg) {
    if (disposed || !enabled) return false;
    let form = FORM_ROLL;
    let pan = null;
    let wantAutoPan = false;
    if (formArg !== undefined && formArg !== null) {
      if (typeof formArg === 'number') {
        if (!Number.isFinite(formArg)) return false;
        pan = formArg;                                  // thunder(strength, pan)
      } else if (typeof formArg === 'string') {
        form = parseForm(formArg);
        if (form === 0) return false;
      } else if (typeof formArg === 'object') {
        if (formArg.form !== undefined && formArg.form !== null) {
          form = parseForm(formArg.form);
          if (form === 0) return false;
        }
        if (Number.isFinite(formArg.pan)) pan = formArg.pan;
        else if (formArg.pan === 'auto') wantAutoPan = true;
      } else {
        return false;
      }
    }
    if (panArg !== undefined && panArg !== null) {
      if (Number.isFinite(panArg)) pan = panArg;
      else if (panArg === 'auto') wantAutoPan = true;
      else return false;
    }
    if (!ensureContext()) return false;
    pokeResume();
    const s = (typeof strength === 'number' && Number.isFinite(strength)) ? clamp(strength, 0.05, 1.5) : 1;
    if (pan === null) pan = wantAutoPan ? autoPanFor(form) : 0;
    scheduleThunder(s, form, pan, false);
    return true;
  }

  // showCue(kind, program?) — R9 kinds 'start'|'peak'|'end' unchanged; v2 adds 'pre' and the
  // three program signatures (see header). Unknown kinds return false with no side effects.
  function showCue(kind, program, extra, panArg, delayArg) {
    if (disposed || !enabled) return false;
    const k = parseKind(kind);
    if (k === 0) return false;
    // v3: firework burst family (codes 20 full shell / 21 sparkle-only). Resolved before the
    // R10 cue body below so every R10 kind keeps its exact R10 behaviour.
    if (k === 20 || k === 21) {
      let bpcode;
      if (program === undefined || program === null) bpcode = 11;
      else {
        bpcode = parseProgram(program);
        if (!bpcode) return false;
      }
      const bkind = k === 21 ? BURST_KIND_CRACKLE : BURST_KIND_SHELL;
      if (!parseBurstExtra(extra, panArg, delayArg, bkind)) return false;
      if (!ensureContext()) return false;
      pokeResume();
      scheduleBurst(burstArgKind, bpcode, burstArgStrength, burstArgPan, burstArgAuto, burstArgDelay);
      counts.cues++;
      counts.cuesBurst++;
      counts.lastCue = bpcode + 10;
      return true;
    }
    const pcode = parseProgram(program);
    let cue;
    if (k === -1) {
      if (!pcode) return false;
      cue = cueForProgram(pcode);
    } else if (k === 1) {
      cue = pcode ? cueForProgram(pcode) : CUE_START;
    } else if (k === 2) {
      cue = CUE_PEAK;
    } else if (k === 3) {
      cue = CUE_END;
    } else if (k === 4) {
      cue = CUE_PRE;
    } else {
      cue = cueForProgram(k);
    }
    if (!ensureContext()) return false;
    pokeResume();
    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const t0 = now + 0.02;
    const dur = cue.dur;
    const ct = tuneVal(tune.cue);

    // Shared chord low-pass swell: opens toward the middle of the cue, settles dark.
    const cf = chordFilter.frequency;
    cf.cancelScheduledValues(now);
    cf.setValueAtTime(cue.hp[0], t0);
    cf.exponentialRampToValueAtTime(cue.hp[1], t0 + 0.42 * dur);
    cf.exponentialRampToValueAtTime(cue.hp[2], t0 + dur);

    // Drop any previous cue's tails, then schedule the ascending chord notes.
    for (let i = 0; i < CHORD_VOICES; i++) {
      const og = chordGains[i].gain;
      og.cancelScheduledValues(now);
      og.setValueAtTime(0.0001, now);
      chordOscs[i].frequency.cancelScheduledValues(now);
    }
    const notes = cue.notes;
    for (let i = 0; i < notes.length && i < CHORD_VOICES; i++) {
      const note = notes[i];
      const ts = t0 + note[1], ln = note[2];
      const amp = note[3] * ct < 1e-4 ? 1e-4 : note[3] * ct;
      const og = chordGains[i].gain;
      og.setValueAtTime(0.0001, ts);
      og.linearRampToValueAtTime(amp, ts + 0.16 * ln);
      og.exponentialRampToValueAtTime(amp * 0.55, ts + 0.62 * ln);
      og.exponentialRampToValueAtTime(0.0003, ts + ln);
      chordOscs[i].frequency.setValueAtTime(note[0], ts);
    }

    // Low kick drums: pitch drops 104 → 42 Hz; beats reuse the 3 voices round-robin.
    for (let i = 0; i < DRUM_VOICES; i++) {
      const dg = drumGains[i].gain;
      dg.cancelScheduledValues(now);
      dg.setValueAtTime(0.0001, now);
      drumOscs[i].frequency.cancelScheduledValues(now);
    }
    const beats = cue.beats;
    for (let j = 0; j < beats.length; j++) {
      const tb = t0 + beats[j];
      const o = drumOscs[j % DRUM_VOICES];
      const dg = drumGains[j % DRUM_VOICES].gain;
      const df = o.frequency;
      const kickAmp = 0.62 * ct < 1e-4 ? 1e-4 : 0.62 * ct;
      dg.setValueAtTime(0.0001, tb);
      dg.linearRampToValueAtTime(kickAmp, tb + 0.006);
      dg.exponentialRampToValueAtTime(0.0005, tb + 0.44);
      df.setValueAtTime(104, tb);
      df.exponentialRampToValueAtTime(42, tb + 0.17);
    }

    // Airy noise swell under the chord.
    const sg = swellGain.gain, sf = swellBp.frequency;
    const swellAmp = cue.swell * ct < 1e-4 ? 1e-4 : cue.swell * ct;
    sg.cancelScheduledValues(now);
    sg.setValueAtTime(0.0001, now);
    sg.setValueAtTime(0.0001, t0);
    sg.linearRampToValueAtTime(swellAmp, t0 + 0.38 * dur);
    sg.exponentialRampToValueAtTime(0.0004, t0 + dur);
    sf.cancelScheduledValues(now);
    sf.setValueAtTime(900, t0);
    sf.exponentialRampToValueAtTime(2600, t0 + 0.40 * dur);
    sf.exponentialRampToValueAtTime(1000, t0 + dur);

    counts.cues++;
    counts.lastCue = cue.code;
    if (cue.code === CUE_START.code) counts.cuesStart++;
    else if (cue.code === CUE_PEAK.code) counts.cuesPeak++;
    else if (cue.code === CUE_END.code) counts.cuesEnd++;
    else if (cue.code === CUE_PRE.code) counts.cuesPre++;
    else if (cue.code === CUE_A.code) counts.cuesA++;
    else if (cue.code === CUE_B.code) counts.cuesB++;
    else if (cue.code === CUE_C.code) counts.cuesC++;
    if (k === 1) { if (cue.code !== 1) counts.cuesStart++; }
    return true;
  }

  // burst(program?, strength?, pan?, delay?) — v3 direct firework burst. Same pool, draw order and
  // timing as showCue('burst', …) but does not touch counts.cues / counts.cuesBurst / lastCue.
  // Uniform 3rd and 4th args (strength, pan, delay) are showCue's 3rd..5th args; object form
  // { strength|size, pan, delay, kind } is also accepted.
  function burst(program, strengthArg, panArg, delayArg) {
    if (disposed || !enabled) return false;
    let pcode;
    if (program === undefined || program === null) pcode = 11;
    else {
      pcode = parseProgram(program);
      if (!pcode) return false;
    }
    if (!parseBurstExtra(strengthArg, panArg, delayArg, BURST_KIND_SHELL)) return false;
    if (!ensureContext()) return false;
    pokeResume();
    scheduleBurst(burstArgKind, pcode, burstArgStrength, burstArgPan, burstArgAuto, burstArgDelay);
    return true;
  }

  function setEnabled(b) {
    enabled = !!b;
    counts.enabled = enabled && !disposed;
    applyMasterNow();
    return enabled;
  }

  function setVolume(v) {
    if (typeof v === 'number' && Number.isFinite(v)) volume = clamp01(v);
    counts.volume = volume;
    applyMasterNow();
    return volume;
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    const c = ctx;
    if (c) {
      // Stop every persistent source/oscillator (54 nodes: 35 buffer sources + 19 oscillators)
      // and sever the master bus so nothing keeps playing on an externally owned context.
      tryStop(hissSrc); tryStop(lowSrc); tryStop(midSrc); tryStop(highSrc); tryStop(swellSrc);
      if (thunderSources) for (let i = 0; i < thunderSources.length; i++) tryStop(thunderSources[i]);
      if (crackSources) for (let i = 0; i < crackSources.length; i++) tryStop(crackSources[i]);
      if (chordOscs) for (let i = 0; i < chordOscs.length; i++) tryStop(chordOscs[i]);
      if (drumOscs) for (let i = 0; i < drumOscs.length; i++) tryStop(drumOscs[i]);
      if (burstBoomSrcs) for (let i = 0; i < burstBoomSrcs.length; i++) tryStop(burstBoomSrcs[i]);
      if (burstCrackSrcs) for (let i = 0; i < burstCrackSrcs.length; i++) tryStop(burstCrackSrcs[i]);
      if (burstCrackleSrcs) for (let i = 0; i < burstCrackleSrcs.length; i++) tryStop(burstCrackleSrcs[i]);
      if (burstWhistleOscs) for (let i = 0; i < burstWhistleOscs.length; i++) tryStop(burstWhistleOscs[i]);
      if (panners) for (let i = 0; i < panners.length; i++) { try { panners[i].disconnect(); } catch (e) { /* ignore */ } }
      if (burstPanners) for (let i = 0; i < burstPanners.length; i++) { try { burstPanners[i].disconnect(); } catch (e) { /* ignore */ } }
      if (master) { try { master.disconnect(); } catch (e) { /* ignore */ } }
      if (ownsContext && typeof c.close === 'function') {
        try {
          const p = c.close();
          if (p && typeof p.catch === 'function') p.catch(NOOP);
        } catch (e) { /* ignore */ }
      }
    }
    master = hissSrc = hissHp = hissBp = hissGain = null;
    lowSrc = lowLp = lowGain = null;
    midSrc = midBp = midGain = null;
    highSrc = highHp = highGain = null;
    thunderSources = thunderFilters = thunderGains = null;
    crackSources = crackFilters = crackGains = null;
    panners = null;
    chordFilter = chordOscs = chordGains = null;
    drumOscs = drumGains = null;
    swellSrc = swellBp = swellGain = null;
    rainBuf = thunderBuf = null;
    burstPanners = null;
    burstBoomSrcs = burstBoomLps = burstBoomGains = null;
    burstCrackSrcs = burstCrackBps = burstCrackGains = null;
    burstCrackleSrcs = burstCrackleHps = burstCrackleGains = null;
    burstWhistleOscs = burstWhistleGains = null;
    ctx = null;
    built = false;
    counts.available = false;
    counts.running = false;
    counts.enabled = false;
  }

  return {
    update,
    thunder,
    showCue,
    setEnabled,
    setVolume,
    dispose,
    counts,
    tune,
    burst,
    // Capability flags read by m5's night_show v2/v3: 'pre' and v3 'burst' cues are
    // supported, and the full cue vocabulary. Extra R9/R10 return-key superset surface.
    showCuePre: true,
    showCueBurst: true,
    version: 3,
    showCueKinds: Object.freeze(['pre', 'start', 'peak', 'end', 'A', 'B', 'C',
      'burst', 'firework', 'crackle']),
  };
}

export default createNightAudio;
