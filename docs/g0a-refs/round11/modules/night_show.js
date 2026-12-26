// src/fx/night_show.js — Round 11 sky-show director v3 (m5). "Rain-night Finale - Show 3.0"
//
// Round 11 additions (strict superset of R10 v2 — with opts.fireworks absent every call, cue,
// uniform and material value is BIT-IDENTICAL to the R10 module, verified against
// audits/r10_night_show_ref.js):
//   fireworks  optional opts.fireworks (m4 fireworks.js handle). When attached the director
//       fans its state out to fireworks.setShow(level, phase, program, pre[, showT]) exactly
//       like the other show consumers (pre-window: setShow(0, 0, upcomingProgram, ramp);
//       show/release: live (level, stage/4, program, 0); finish / forced cut / dispose:
//       setShow(0, 0, p, 0)). On show frames the 5th argument is the exact show clock `tt`
//       (m4 fireworks.js: "when a finite 5th argument is given it is used verbatim as the show
//       clock — exact frame sync"). The director runs the per-program firework timetable
//       NIGHT_SHOW_FIREWORKS (burst times + shell sizes mirrored from m4 FIREWORKS_SCHEDULE):
//         at launch t = burst - rise  -> audio.showCue('firework', program, power*0.25)
//                                        + optional fireworks.launch(slot, program, power)
//         at burst  t                 -> audio.showCue('burst', program, power)
//                                        + optional fireworks.burst(slot, program, power)
//                                        + optional wetGround.setBurst(energy, x, z, program)
//       `rise` is the per-event ascent: when fireworks.events[] is published (m4 does:
//       {program, t, rise, x, z, ...}) the exact event rise / burst x,z are used; otherwise
//       the nominal per-program lead. night_show does NOT call fireworks.update() — main.js
//       calls it once per frame after nightShow.update(dt, elapsed, st). The launch/burst
//       hooks and wetGround.setBurst are optional supersets (typeof === 'function' guards);
//       audio cues are emitted regardless of which cue kinds the audio object advertises
//       (unknown kinds must stay harmless no-ops, as in R10 night_audio).
//   counts   + fireworks (0/1 attached), fwShows, fwLaunches, fwBursts, cuesFirework,
//       cuesBurst. R10 relation cues = cuesStart + cuesPeak + cuesEnd is preserved
//       (burst/firework cues are counted separately and never touch counts.cues).
//   exports  + NIGHT_SHOW_FIREWORKS (frozen 3-program timetable: lead, launches[], bursts[],
//       power[] — burst times and shell sizes identical to m4 FIREWORKS_SCHEDULE /
//       FIREWORKS_PROGRAMS[*].bursts[*].s) and get fireworksState on the returned handle.
//   state    still exactly the R10 7 keys { active, phase, level, t, cycle, program, pre };
//       timing still exactly the R10 9 keys; all R10 exports keep their exact values.
//
// Pure JS: no imports, no DOM, no timers, no RNG — every value is a pure function of the `elapsed`
// seconds the render loop hands in, so the same timeline always produces the same uniforms /
// material values and a Node selftest can walk 360 s of it headlessly.
//
// Round 9 contract kept as a strict superset:
//   exports    NIGHT_SHOW_TIMING / NIGHT_SHOW_PHASES / NIGHT_SHOW_GAINS / createNightShow / default
//   return     { update, trigger, setEnabled, get state, counts, dispose, groups, timing,
//                programKey }   (the last one is the only R10 addition on the returned surface)
//   state      { active, phase, level, t, cycle }  +  { program, pre }
//   timing     { period, duration, startAt, nightMin, hitPeriod, release, maxGain }
//              + { pre, programs }
//   counts     every R9 key (same meaning) + { program, pre, cuesPre, preWindows, programA,
//              programB, programC } — all finite numbers, key set fixed at construction.
//
// Round 10 additions — show 2.0: three programs rotate once per 120 s cycle (one 28 s show every
// 120 s starting 8 s into the cycle), each with its own palette, stage split, pulse rhythm and
// level curve:
//   program 0  A cyan        cyan-led 4-stage tide — R9 waveform bit-for-bit (1.5 s rolling chase)
//   program 1  B magenta     magenta/red storm — 0.9 s double-time pulses, full level from 65 %
//   program 2  C white       slow 2.0 s white swells — white-led, level saturates at ~95 %
// Scheduled show program = cycle % 3 (cycle 0 → A, 1 → B, 2 → C; the cycle walks all three in
// 360 s). 3 s before every scheduled start `state.pre` counts down 3 → 0 and `state.program`
// already reports the upcoming program (so consumers can pre-stage colours). A manual
// trigger(program?) starts at once at night (or arms until the next night frame) with that program
// — 0/1/2 or 'A'/'B'/'C'/'cyan'/'magenta'/'white' — defaulting to the current `state.program`.
//
// What it drives (every handle is optional — a missing one is simply skipped):
//   megacity.materialGroups (megacity v3+) and/or megacity.materials     → neon palette emissives
//       neon_cyan / neon_magenta / neon_amber / neon_white / neon_red `emissiveIntensity`.
//       The first value seen per material is remembered as its baseline; while a show runs the
//       file is written `base * (1 + gain)` with gain ∈ [0, 0.9]. Each palette group fires one
//       pulse hit per program hit-period on a fixed grid (staggered per colour), the stage
//       amplitude crossfades over 0.18 s, and every pulse envelope is exactly 0 for τ ≥ tail1
//       with tail1 ≤ hitPeriod − 0.30 s → every wave sits ≥ 0.30 s exactly on the baseline and no
//       gain stays above the baseline for more than hitPeriod − 0.30 s. The show's last 1.4 s is
//       a release envelope and a forced cut (nightF gate / setEnabled(false)) runs a 1.4 s release
//       tail — every path is back on the baseline within 1.5 s. At rest the original value is
//       written back verbatim and materials are not touched again (baseline never rewritten).
//   sky.mat.uniforms.uShow.value ← level (0..1)                            [sky.js v3/v4]
//   skyHolo.setShow(level, phase, program, pre)                             [sky_holo.js v2/v3]
//   neonLife.setShow(level, phase, program, pre)                            [neon_life.js v3/v4]
//   showBeams.setShow(level, phase, program, pre)                           [show_beams.js] (opts.showBeams, alias opts.beams)
//   wetGround.setShow(level, phase, program, pre)                           [wet_ground.js v2] (level is arg 1; extra args ignored by shorter callees)
//   fireworks.setShow(level, phase, program, pre)                           [fireworks.js]     (opts.fireworks; R11)
//       `phase` is always stage / 4 (0, 0.25, 0.5, 0.75) exactly as in R9; `program` is the third
//       argument (0 A / 1 B / 2 C) and `pre` (4th, R10) is the 0..1 pre-show ramp — 1 − pre/3,
//       nonzero only inside the 3 s pre-show window (0 otherwise, so setShow(level, phase, prog, 0)
//       during the show). R9 two-argument callees simply ignore the extra args. Inside the pre
//       window every handle is fed setShow(0, 0, upcomingProgram, ramp) each frame so pre-aware
//       consumers (neon_life v4 uPre) can stage without any env wiring; level == 0 keeps all R9
//       consumers exactly on their baseline. level == 0 at show end / forced cut / dispose is the
//       documented "show finished" call for every handle.
//       If skyHolo.setShow is missing (R8 sky_holo), every hologram's uLevel uniform is multiplied
//       by (1 + 0.6 · level) for the frame and restored afterwards (R9 fallback, unchanged).
//   audio.showCue('start'|'peak'|'end', program)  once per show [night_audio.js v1/v2]
//       'start' at t = 0; 'peak' on entering the final (climax) stage; 'end' at natural finish or
//       forced cut (a show cancelled before the climax fires only 'start' + 'end'; a natural end
//       that jumps over the climax fires 'peak' then 'end'). `program` is the second argument
//       (ignored by R9 audio). 'pre' cue: only when the audio object advertises support
//       (`showCuePre === true` or `showCueKinds` includes 'pre') — R9 audio never hears 'pre'.
//   env.show = level, env.program, env.pre, env.showPhase   scalar mirrors on the env OBJECT.
//       The 15 keys of env.state are never touched (R9 15-key contract); `env.state.nightF` is
//       still the nightF fallback when the state argument lacks one.
//
// Night gate (unchanged): only shows while nightF > 0.3 (`state.nightF`, else `env.state.nightF`,
// else 0). Integration order (main.js frame loop): megacity.update() → nightShow.update(dt,
// elapsed, st) → neonLife.update() → skyHolo.update() → thunder.update() → post uniforms.
//
// update() allocates nothing: no object/array literals, no closures, no strings; scalar state plus
// flat typed arrays only. Cost per frame is O(neon materials) while a show runs and O(1) at rest.

export const NIGHT_SHOW_TIMING = Object.freeze({
  period: 120,      // s between scheduled show starts
  duration: 28,     // s one show runs
  startAt: 8,       // s into each cycle the show starts
  nightMin: 0.3,    // nightF gate (strictly greater than)
  hitPeriod: 1.5,   // R9 base pulse period (program A; program B 0.9 s, program C 2.0 s)
  release: 1.4,     // s attack (start) / release (end and forced cut), ≤ 1.5 s budget
  maxGain: 0.9,     // hard cap of `base * (1 + gain)`
  pre: 3,           // R10: pre-show countdown window before each scheduled start (s)
  programs: 3,      // R10: rotating programs A / B / C
});

export const NIGHT_SHOW_PHASES = Object.freeze([
  Object.freeze({ key: 'cyan',    start: 0.00, end: 0.20 }),
  Object.freeze({ key: 'magenta', start: 0.20, end: 0.45 }),
  Object.freeze({ key: 'amber',   start: 0.45, end: 0.70 }),
  Object.freeze({ key: 'white',   start: 0.70, end: 1.00, climax: true }),
]);

// Peak gain multiplier of one pulse hit, per palette group × stage (order: cyan, magenta, amber,
// white, red). 0.90 is the hard cap (NIGHT_SHOW_TIMING.maxGain). These are the R9 tables and are
// program A's tables verbatim.
export const NIGHT_SHOW_GAINS = Object.freeze({
  cyan:    Object.freeze([0.85, 0.18, 0.14, 0.55]),
  magenta: Object.freeze([0.12, 0.88, 0.22, 0.55]),
  amber:   Object.freeze([0.08, 0.10, 0.88, 0.55]),
  white:   Object.freeze([0.15, 0.15, 0.18, 0.90]),
  red:     Object.freeze([0.08, 0.12, 0.15, 0.50]),
});

// Program B — magenta storm: magenta/red lead, fast 0.9 s double-time pulse.
const B_PHASES = Object.freeze([
  Object.freeze({ key: 'magenta', start: 0.00, end: 0.14 }),
  Object.freeze({ key: 'red',     start: 0.14, end: 0.38 }),
  Object.freeze({ key: 'magenta', start: 0.38, end: 0.64, holoAccel: true }),
  Object.freeze({ key: 'white',   start: 0.64, end: 1.00, climax: true }),
]);
const B_GAINS = Object.freeze({
  cyan:    Object.freeze([0.10, 0.08, 0.26, 0.46]),
  magenta: Object.freeze([0.86, 0.70, 0.88, 0.90]),
  amber:   Object.freeze([0.18, 0.22, 0.36, 0.40]),
  white:   Object.freeze([0.14, 0.15, 0.30, 0.75]),
  red:     Object.freeze([0.55, 0.80, 0.62, 0.65]),
});

// Program C — 白热终章 (white-hot finale): white leads, slow 2.0 s swells, late climax.
const C_PHASES = Object.freeze([
  Object.freeze({ key: 'white',   start: 0.00, end: 0.28 }),
  Object.freeze({ key: 'amber',   start: 0.28, end: 0.52 }),
  Object.freeze({ key: 'magenta', start: 0.52, end: 0.80, holoAccel: true }),
  Object.freeze({ key: 'white',   start: 0.80, end: 1.00, climax: true }),
]);
const C_GAINS = Object.freeze({
  cyan:    Object.freeze([0.42, 0.20, 0.28, 0.50]),
  magenta: Object.freeze([0.18, 0.20, 0.55, 0.50]),
  amber:   Object.freeze([0.12, 0.55, 0.22, 0.50]),
  white:   Object.freeze([0.72, 0.82, 0.85, 0.90]),
  red:     Object.freeze([0.15, 0.28, 0.32, 0.50]),
});

// Program descriptors (frozen, exported for consumers / QA / selftest). `gains[colour][stage]`.
// pulse.tail1 ≤ hitPeriod − 0.30 for every program → the baseline-window invariant holds in all 3.
// level = env * (base + span * min(1, (stage + stageFrac) / sat)) * (beatBase + beatAmp * beat)
// beat = 0.5 + 0.5 * sin(2π · t / beatPeriod − beatPhase)
export const NIGHT_SHOW_PROGRAMS = Object.freeze([
  Object.freeze({
    index: 0, id: 'A', key: 'cyan', name: 'Cyan Tide',
    stages: NIGHT_SHOW_PHASES, gains: NIGHT_SHOW_GAINS,
    hitPeriod: 1.5,
    offsets: Object.freeze([0.00, 0.30, 0.60, 0.90, 1.20]),
    pulse: Object.freeze({ attack: 0.09, decay: 0.38, tail0: 0.90, tail1: 1.20 }),
    level: Object.freeze({ base: 0.55, span: 0.45, sat: 3.70, beatPeriod: 1.5, beatPhase: 0.6, beatBase: 0.86, beatAmp: 0.14 }),
  }),
  Object.freeze({
    index: 1, id: 'B', key: 'magenta', name: 'Magenta Storm',
    stages: B_PHASES, gains: B_GAINS,
    hitPeriod: 0.9,
    offsets: Object.freeze([0.60, 0.00, 0.30, 0.45, 0.15]),
    pulse: Object.freeze({ attack: 0.05, decay: 0.18, tail0: 0.44, tail1: 0.60 }),
    level: Object.freeze({ base: 0.48, span: 0.52, sat: 2.60, beatPeriod: 0.9, beatPhase: 0.0, beatBase: 0.78, beatAmp: 0.22 }),
  }),
  Object.freeze({
    index: 2, id: 'C', key: 'white', name: '白热终章',
    stages: C_PHASES, gains: C_GAINS,
    hitPeriod: 2.0,
    offsets: Object.freeze([0.15, 0.45, 0.30, 0.00, 0.60]),
    pulse: Object.freeze({ attack: 0.16, decay: 0.58, tail0: 1.10, tail1: 1.55 }),
    level: Object.freeze({ base: 0.42, span: 0.58, sat: 3.75, beatPeriod: 2.0, beatPhase: 0.0, beatBase: 0.90, beatAmp: 0.10 }),
  }),
]);

export const NIGHT_SHOW_PROGRAM_KEYS = Object.freeze(['cyan', 'magenta', 'white']);
export const NIGHT_SHOW_PROGRAM_IDS = Object.freeze(['A', 'B', 'C']);

// ── Round 11 fireworks timetable (m5 director → m4 fireworks.js / m6 night_audio.js) ──────────
// The burst times and shell sizes mirror m4 fireworks.js FIREWORKS_SCHEDULE / FIREWORKS_PROGRAMS
// (burst times t and shell sizes s, re-synced with scripts/sync_m4_schedule.mjs) so every audio cue and wet-ground burst lands on
// the exact frame a shell detonates. Per program: `lead` = nominal ascent (s) used when the
// fireworks handle does not publish events[]; `launches[i] = bursts[i] − lead` (ms-rounded);
// `power[i]` = shell size multiplier from m4's table (0.95..1.35; passed as the audio strength
// and to the optional hooks). Runtime ascent: when fireworks.events[] is available the exact
// per-event rise is used for the launch cue (m4 rockets are born burst − rise).
export const NIGHT_SHOW_FIREWORKS = Object.freeze([
  Object.freeze({                                   // A cyan tide
    index: 0, id: 'A', key: 'cyan', lead: 1.1,
    bursts: Object.freeze([1.25, 2.85, 4.45, 5.7, 8.05, 9.95, 11.75, 13.55, 15.25, 16.95,
      18.55, 19.95, 21.2, 22.05, 22.55, 22.8, 23.6, 24.7, 25.85, 26.95]),
    launches: Object.freeze([0.15, 1.75, 3.35, 4.6, 6.95, 8.85, 10.65, 12.45, 14.15, 15.85,
      17.45, 18.85, 20.1, 20.95, 21.45, 21.7, 22.5, 23.6, 24.75, 25.85]),
    power: Object.freeze([1.0, 0.95, 1.0, 1.05, 1.0, 1.05, 1.0, 1.0, 0.95, 1.0,
      1.0, 1.25, 1.15, 1.15, 1.25, 1.15, 1.15, 1.15, 1.2, 1.3]),
  }),
  Object.freeze({                                   // B magenta storm
    index: 1, id: 'B', key: 'magenta', lead: 0.8,
    bursts: Object.freeze([0.9, 1.75, 2.6, 3.45, 4.3, 5.15, 5.8, 6.55, 7.15, 7.9,
      8.75, 9.65, 10.55, 11.45, 12.35, 13.25, 14.15, 15.05, 15.95, 16.85,
      17.95, 19.0, 20.05, 21.05, 22.05, 22.3, 22.65, 22.82, 23.65, 24.65,
      25.6, 26.5, 27.15]),
    launches: Object.freeze([0.1, 0.95, 1.8, 2.65, 3.5, 4.35, 5.0, 5.75, 6.35, 7.1,
      7.95, 8.85, 9.75, 10.65, 11.55, 12.45, 13.35, 14.25, 15.15, 16.05,
      17.15, 18.2, 19.25, 20.25, 21.25, 21.5, 21.85, 22.02, 22.85, 23.85,
      24.8, 25.7, 26.35]),
    power: Object.freeze([1.0, 0.95, 1.0, 1.0, 0.95, 1.05, 1.05, 1.0, 1.0, 1.0,
      1.05, 1.0, 1.0, 1.0, 1.0, 1.0, 1.05, 1.05, 1.0, 1.0,
      1.25, 1.15, 1.2, 1.15, 1.25, 1.15, 1.25, 1.15, 1.2, 1.2,
      1.25, 1.3, 1.35]),
  }),
  Object.freeze({                                   // C 白热终章 — white-hot finale
    index: 2, id: 'C', key: 'white', lead: 1.2,
    bursts: Object.freeze([1.6, 4.0, 5.7, 8.9, 11.4, 13.8, 16.2, 18.6, 20.6, 22.45,
      22.72, 22.84, 22.95, 24.6, 25.95, 27.0]),
    launches: Object.freeze([0.4, 2.8, 4.5, 7.7, 10.2, 12.6, 15.0, 17.4, 19.4, 21.25,
      21.52, 21.64, 21.75, 23.4, 24.75, 25.8]),
    power: Object.freeze([1.0, 1.05, 1.1, 1.0, 1.05, 1.05, 1.1, 1.1, 1.15, 1.25,
      1.25, 1.25, 1.25, 1.25, 1.3, 1.35]),
  }),
]);

const GROUP_KEYS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const GROUP_MAT = ['neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red'];
const N_PROGRAMS = 3;
const PHASE_U = new Float64Array([0.00, 0.20, 0.45, 0.70, 1.00]);   // R9 program A boundaries
const HIT_PERIOD = NIGHT_SHOW_TIMING.hitPeriod;
const PULSE_ATTACK = 0.09;
const PULSE_DECAY = 0.38;
const PULSE_TAIL0 = 0.90;
const PULSE_TAIL1 = 1.20;    // pulse() === 0 for τ ≥ 1.2 s → ≥ 0.3 s at baseline per 1.5 s wave
const AMP_BLEND = 0.18;      // s crossfade of one stage's amplitude table into the next
const MAX_GAIN = NIGHT_SHOW_TIMING.maxGain;
const RELEASE_TIME = NIGHT_SHOW_TIMING.release;
const ATTACK_TIME = 0.9;
const HOLO_GAIN = 0.6;
const TAU = 6.283185307179586;

// ── flat program tables (update() reads scalars only) ──────────────────────────────────────────
// stages: 3 × 5 boundaries; gains: 3 × 4 stages × 5 colours; pulse: 3 × [attack, decay, tail0, tail1];
// level: 3 × [base, span, sat, beatPeriod, beatPhase, beatBase, beatAmp].
const PROG_STAGES = new Float64Array(N_PROGRAMS * 5);
const PROG_GAINS = new Float64Array(N_PROGRAMS * 20);
const PROG_HIT = new Float64Array(N_PROGRAMS);
const PROG_OFF = new Float64Array(N_PROGRAMS * 5);
const PROG_PULSE = new Float64Array(N_PROGRAMS * 4);
const PROG_LVL = new Float64Array(N_PROGRAMS * 7);
for (let pi = 0; pi < N_PROGRAMS; pi++) {
  const P = NIGHT_SHOW_PROGRAMS[pi];
  for (let k = 0; k < 4; k++) PROG_STAGES[pi * 5 + k] = P.stages[k].start;
  PROG_STAGES[pi * 5 + 4] = 1;
  for (let g = 0; g < 5; g++) {
    PROG_OFF[pi * 5 + g] = P.offsets[g];
    for (let p = 0; p < 4; p++) PROG_GAINS[pi * 20 + p * 5 + g] = P.gains[GROUP_KEYS[g]][p];
  }
  PROG_HIT[pi] = P.hitPeriod;
  PROG_PULSE[pi * 4] = P.pulse.attack;
  PROG_PULSE[pi * 4 + 1] = P.pulse.decay;
  PROG_PULSE[pi * 4 + 2] = P.pulse.tail0;
  PROG_PULSE[pi * 4 + 3] = P.pulse.tail1;
  PROG_LVL[pi * 7] = P.level.base;
  PROG_LVL[pi * 7 + 1] = P.level.span;
  PROG_LVL[pi * 7 + 2] = P.level.sat;
  PROG_LVL[pi * 7 + 3] = P.level.beatPeriod;
  PROG_LVL[pi * 7 + 4] = P.level.beatPhase;
  PROG_LVL[pi * 7 + 5] = P.level.beatBase;
  PROG_LVL[pi * 7 + 6] = P.level.beatAmp;
}

// R9 program A gain table in the update() access order (kept for reference by tests / docs).
const PULSE_AMP = new Float64Array(20);
for (let p = 0; p < 4; p++) {
  for (let g = 0; g < 5; g++) PULSE_AMP[p * 5 + g] = NIGHT_SHOW_GAINS[GROUP_KEYS[g]][p];
}

// ── R11 flat firework timetable (advanceFireworks() reads scalars only) ───────────────────────
// launches / bursts / power are concatenated in program order; FW_LOFF / FW_BOFF = program base.
const FW_LEAD = new Float64Array(N_PROGRAMS);
const FW_N = new Int32Array(N_PROGRAMS);
const FW_LOFF = new Int32Array(N_PROGRAMS);
const FW_BOFF = new Int32Array(N_PROGRAMS);
let FW_TOTAL = 0;
for (let pi = 0; pi < N_PROGRAMS; pi++) FW_TOTAL += NIGHT_SHOW_FIREWORKS[pi].bursts.length;
const FW_LAUNCH = new Float64Array(FW_TOTAL);
const FW_BURST = new Float64Array(FW_TOTAL);
const FW_POWER = new Float64Array(FW_TOTAL);
{
  let o = 0;
  for (let pi = 0; pi < N_PROGRAMS; pi++) {
    const F = NIGHT_SHOW_FIREWORKS[pi];
    const n = F.bursts.length;
    FW_LEAD[pi] = F.lead;
    FW_N[pi] = n;
    FW_LOFF[pi] = o;
    FW_BOFF[pi] = o;
    for (let i = 0; i < n; i++) {
      FW_LAUNCH[o + i] = F.launches[i];
      FW_BURST[o + i] = F.bursts[i];
      FW_POWER[o + i] = F.power[i];
    }
    o += n;
  }
}

function smooth01(e0, e1, x) {
  let t = (x - e0) / (e1 - e0);
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  return t * t * (3 - 2 * t);
}

// One pulse hit: linear attack, e-fold decay, smoothstep tail, hard-zero for τ ≥ tail1.
function pulseAt(tau, attack, decay, tail0, tail1) {
  if (tau <= 0 || tau >= tail1) return 0;
  const a = tau < attack ? tau / attack : 1;
  const d = tau <= attack ? 1 : Math.exp(-(tau - attack) / decay);
  const w = 1 - smooth01(tail0, tail1, tau);
  return a * d * w;
}

// Scheduled program of cycle c: cycle 0 → A (0), 1 → B (1), 2 → C (2), 3 → A … ; c < 0 → A.
function cycleProgram(c) {
  if (c <= 0) return 0;
  const m = c % 3;
  return m < 0 ? m + 3 : m;
}

// trigger(program?) argument parser: 0/1/2 (integers mod 3) or A/B/C / colour / name aliases.
// Returns -1 when the argument is absent or unrecognised (caller then uses state.program).
function parseProgramArg(v) {
  if (typeof v === 'number') {
    if (!Number.isFinite(v)) return -1;
    const n = Math.floor(v);
    return ((n % 3) + 3) % 3;
  }
  if (typeof v === 'string') {
    if (v === 'A') return 0;
    if (v === 'B') return 1;
    if (v === 'C') return 2;
    const s = v.trim().toLowerCase();
    if (s === 'a' || s === 'cyan' || s === 'tide' || s === 'cyan_tide' || s === '0') return 0;
    if (s === 'b' || s === 'magenta' || s === 'storm' || s === 'magenta_storm' || s === '1') return 1;
    if (s === 'c' || s === 'white' || s === 'white_hot' || s === 'finale' || s === '2') return 2;
  }
  return -1;
}

export function createNightShow(opts = {}) {
  opts = opts || {};
  const period = Number.isFinite(opts.period) && opts.period > 0 ? opts.period : NIGHT_SHOW_TIMING.period;
  const duration = Number.isFinite(opts.duration) && opts.duration > 0 ? opts.duration : NIGHT_SHOW_TIMING.duration;
  const startAt = Number.isFinite(opts.startAt) ? opts.startAt : NIGHT_SHOW_TIMING.startAt;
  const nightMin = Number.isFinite(opts.nightMin) ? opts.nightMin : NIGHT_SHOW_TIMING.nightMin;
  const preWindow = Number.isFinite(opts.pre) && opts.pre >= 0 ? opts.pre : NIGHT_SHOW_TIMING.pre;

  const megacity = opts.megacity || null;
  const sky = opts.sky || null;
  const skyHolo = opts.skyHolo || null;
  const neonLife = opts.neonLife || null;
  const showBeams = opts.showBeams || opts.beams || null;
  const wetGround = opts.wetGround || null;
  const audio = opts.audio || null;
  const env = opts.env || null;
  const fireworks = opts.fireworks || null;      // R11: optional m4 fireworks.js handle

  // ── optional introspection of fireworks.events[] ({program, t, rise, x, z, ...} — m4 publishes
  // it): the exact per-event rocket rise (launch = burst − rise) and burst world x,z for the
  // launch cue and the optional wetGround.setBurst() anchor. Falls back to the nominal lead and
  // no anchor when events[] is absent / does not match the timetable. Init-only allocation.
  let fwRise = null, fwAx = null, fwAz = null;
  if (fireworks && Array.isArray(fireworks.events)) {
    const evs = fireworks.events;
    let have = false;
    for (let k = 0; k < evs.length; k++) {
      const ev = evs[k];
      if (!ev || typeof ev !== 'object') continue;
      const ep = ev.program;
      if (typeof ep !== 'number' || !(ep >= 0 && ep < N_PROGRAMS) || ep !== Math.floor(ep)) continue;
      const et = ev.t;
      if (typeof et !== 'number' || !Number.isFinite(et)) continue;
      const bo = FW_BOFF[ep];
      const n = FW_N[ep];
      for (let i = 0; i < n; i++) {
        if (Math.abs(FW_BURST[bo + i] - et) > 1e-6) continue;
        if (!have) {
          fwRise = new Float64Array(FW_TOTAL);
          fwAx = new Float64Array(FW_TOTAL);
          fwAz = new Float64Array(FW_TOTAL);
          for (let q = 0; q < N_PROGRAMS; q++) {
            for (let j = 0; j < FW_N[q]; j++) {
              fwRise[FW_BOFF[q] + j] = FW_LEAD[q];
              fwAx[FW_BOFF[q] + j] = NaN;
              fwAz[FW_BOFF[q] + j] = NaN;
            }
          }
          have = true;
        }
        if (typeof ev.rise === 'number' && Number.isFinite(ev.rise) && ev.rise > 0) fwRise[bo + i] = ev.rise;
        if (typeof ev.x === 'number' && Number.isFinite(ev.x)
            && typeof ev.z === 'number' && Number.isFinite(ev.z)) {
          fwAx[bo + i] = ev.x;
          fwAz[bo + i] = ev.z;
        }
        break;
      }
    }
    if (!have) { fwRise = null; fwAx = null; fwAz = null; }
  }

  // ── collect neon palette materials: megacity.materialGroups (v3) + megacity.materials (by name) ──
  const groups = [[], [], [], [], []];     // material objects per palette group
  const seenMat = new Set();               // init-only dedup (identity)
  const addMat = (m, g) => {
    if (!m || seenMat.has(m)) return;
    seenMat.add(m);
    groups[g].push(m);
  };
  if (megacity) {
    const mg = megacity.materialGroups;
    if (mg && typeof mg === 'object') {
      for (let g = 0; g < 5; g++) {
        const arr = mg[GROUP_KEYS[g]];
        if (Array.isArray(arr)) for (let i = 0; i < arr.length; i++) addMat(arr[i], g);
      }
    }
    const list = megacity.materials;
    if (Array.isArray(list)) {
      for (let i = 0; i < list.length; i++) {
        const m = list[i];
        if (!m) continue;
        const nm = typeof m.name === 'string' ? m.name : '';
        let g = -1;
        for (let k = 0; k < 5; k++) {
          const p = GROUP_MAT[k];
          if (nm === p || nm.startsWith(p + '_') || nm.startsWith(p + '.')) { g = k; break; }
        }
        if (g >= 0) addMat(m, g);
      }
    }
  }

  // flat per-material records (parallel arrays — update() never allocates)
  let matCount = 0;
  for (let g = 0; g < 5; g++) matCount += groups[g].length;
  const matObj = new Array(matCount);
  const matRaw = new Array(matCount);
  const matBase = new Float64Array(matCount);
  const matG = new Uint8Array(matCount);
  for (let g = 0, i = 0; g < 5; g++) {
    const arr = groups[g];
    for (let k = 0; k < arr.length; k++, i++) {
      const m = arr[k];
      const raw = m.emissiveIntensity;
      matObj[i] = m;
      matRaw[i] = raw;
      matBase[i] = (typeof raw === 'number' && Number.isFinite(raw)) ? raw : 1;
      matG[i] = g;
    }
  }

  // ── sky uShow uniform (optional) ──────────────────────────────────────────────────────────────
  let skyShowU = null;
  if (sky && sky.mat && sky.mat.uniforms && sky.mat.uniforms.uShow) skyShowU = sky.mat.uniforms.uShow;
  else if (sky && sky.uniforms && sky.uniforms.uShow) skyShowU = sky.uniforms.uShow;

  // ── skyHolo uLevel fallback (only used when setShow is absent, e.g. R8 sky_holo.js) ──────────
  let holoU = null, holoRaw = null, holoDisp = null, holoOn = null;
  if (skyHolo && typeof skyHolo.setShow !== 'function') {
    const found = [];
    const grab = (u) => { if (u && u.uLevel && typeof u.uLevel.value === 'number' && found.indexOf(u.uLevel) < 0) found.push(u.uLevel); };
    if (Array.isArray(skyHolo.uniforms)) for (let i = 0; i < skyHolo.uniforms.length; i++) grab(skyHolo.uniforms[i]);
    else if (skyHolo.uniforms) grab(skyHolo.uniforms);
    if (!found.length && Array.isArray(skyHolo.materials)) for (let i = 0; i < skyHolo.materials.length; i++) grab(skyHolo.materials[i]);
    if (found.length) {
      holoU = found;
      holoRaw = new Float64Array(found.length);
      holoDisp = new Float64Array(found.length);
      holoOn = new Uint8Array(found.length);
    }
  }

  function applyHoloFallback(levelV, on) {
    if (!holoU) return;
    const n = holoU.length;
    if (on) {
      const factor = 1 + HOLO_GAIN * levelV;
      for (let i = 0; i < n; i++) {
        const u = holoU[i];
        const cur = u.value;
        // If the value is still the one we wrote last frame, undo our factor first; if
        // skyHolo.update() overwrote it in between, `cur` is the fresh base value already.
        const raw = (holoOn[i] && cur === holoDisp[i]) ? holoRaw[i] : cur;
        holoRaw[i] = raw;
        holoDisp[i] = raw * factor;
        holoOn[i] = 1;
        u.value = holoDisp[i];
      }
    } else {
      for (let i = 0; i < n; i++) {
        if (!holoOn[i]) continue;
        const u = holoU[i];
        if (u.value === holoDisp[i]) u.value = holoRaw[i];
        holoOn[i] = 0;
      }
    }
  }

  // ── audio pre-cue capability (R9 audio never hears 'pre') ────────────────────────────────────
  let canCuePre = false;
  if (audio && typeof audio.showCue === 'function') {
    if (audio.showCuePre === true) canCuePre = true;
    else if (audio.showCueKinds && typeof audio.showCueKinds.indexOf === 'function'
             && audio.showCueKinds.indexOf('pre') >= 0) canCuePre = true;
  }

  // ── counters / state ──────────────────────────────────────────────────────────────────────────
  const counts = {
    enabled: 1, active: 0, phase: -1,
    level: 0, peakLevel: 0, peakGain: 0,
    shows: 0, scheduled: 0, triggered: 0, completed: 0, releases: 0,
    cues: 0, cuesStart: 0, cuesPeak: 0, cuesEnd: 0,
    updates: 0,
    materials: matCount,
    cyan: groups[0].length, magenta: groups[1].length, amber: groups[2].length,
    white: groups[3].length, red: groups[4].length,
    period, duration, startAt, nightMin,
    // ── R10 additions (all finite numbers, fixed key set) ──
    program: 0, pre: 0, cuesPre: 0, preWindows: 0,
    programA: 0, programB: 0, programC: 0,
    // ── R11 additions (all finite numbers, fixed key set) ──
    fireworks: fireworks ? 1 : 0, fwShows: 0, fwLaunches: 0, fwBursts: 0,
    cuesFirework: 0, cuesBurst: 0,
  };

  let enabled = true;
  let active = false;
  let phase = -1;
  let level = 0;
  let t = 0;
  let cycle = 0;
  let clock = 0;
  let hasClock = false;
  let lastNightF = 0;
  let pending = false;        // trigger() armed while the night gate was unknown / still day
  let pendingProgram = -1;    // program requested with the pending trigger (-1 = state.program)
  let mode = 0;               // 1 = scheduled, 2 = manual trigger
  let manualStart = 0;
  let schedConsumed = NaN;    // cycle whose scheduled slot is used up (NaN = none)
  let peakCued = false;
  let release = 0;            // seconds left in the forced-cut release tail
  let cutLevel = 0;
  let cutPhase = 0;
  let activeProgram = 0;      // program of the running / releasing show (R10)
  let program = 0;            // state.program: active → activeProgram; pre → upcoming; else cycle
  let pre = 0;                // state.pre: s countdown inside the 3 s pre-show window (0 outside)
  let prevPre = 0;            // previous frame's pre (edge detect for the 'pre' cue / window count)
  let fwLi = 0;               // R11: index of the next launch event in the running show's table
  let fwBi = 0;               // R11: index of the next burst event in the running show's table
  const cutGain = new Float64Array(5);
  const gainNow = new Float64Array(5);   // gains written by the current frame (for the cut snapshot)

  function fireCue(kind, prog) {
    counts.cues++;
    if (kind === 'start') counts.cuesStart++;
    else if (kind === 'peak') counts.cuesPeak++;
    else counts.cuesEnd++;
    if (audio && typeof audio.showCue === 'function') {
      try { audio.showCue(kind, prog); } catch (e) { /* audio is optional; never break the frame */ }
    }
  }

  function firePreCue(prog) {
    counts.cuesPre++;
    if (audio && typeof audio.showCue === 'function') {
      try { audio.showCue('pre', prog); } catch (e) { /* optional */ }
    }
  }

  // R11 firework cues: 'firework' at shell launch (ascent), 'burst' at detonation. Counted in
  // cuesFirework / cuesBurst (never in counts.cues — the R10 relation cues = start+peak+end holds).
  // Optional fireworks.launch / fireworks.burst hooks are called only when they are functions.
  function fireworkLaunch(slot, pi, power) {
    counts.cuesFirework++;
    counts.fwLaunches++;
    if (audio && typeof audio.showCue === 'function') {
      // 'firework' = ascent / launch cue, a quiet pop: night_audio v3 takes an optional 3rd arg
      // strength (0.05..1.5, default 1) so the launch cue is ~0.25x the detonation shell; R10
      // audio ignores the extra arg and returns false for the unknown kind (harmless no-op).
      try { audio.showCue('firework', pi, power * 0.25); } catch (e) { /* optional */ }
    }
    if (fireworks && typeof fireworks.launch === 'function') {
      try { fireworks.launch(slot, pi, power); } catch (e) { /* optional */ }
    }
  }

  function fireworkBurst(slot, pi, power) {
    counts.cuesBurst++;
    counts.fwBursts++;
    if (audio && typeof audio.showCue === 'function') {
      // 'burst' = detonation cue; strength = shell power (0.95..1.35), the primary m6 cue kind.
      try { audio.showCue('burst', pi, power); } catch (e) { /* optional */ }
    }
    if (fireworks && typeof fireworks.burst === 'function') {
      try { fireworks.burst(slot, pi, power); } catch (e) { /* optional */ }
    }
    // Optional m9 wet_ground v3 burst reflection: energy from shell size, world anchor from the
    // fireworks event when published, tint = active program. R10 wet_ground has no setBurst.
    if (wetGround && typeof wetGround.setBurst === 'function') {
      let en = power * 0.75;
      if (en > 1) en = 1;
      const idx = FW_BOFF[pi] + slot;
      try {
        if (fwAx) wetGround.setBurst(en, fwAx[idx], fwAz[idx], pi);
        else wetGround.setBurst(en, undefined, undefined, pi);
      } catch (e) { /* optional */ }
    }
  }

  // Emit every scheduled launch / burst event whose show-local time is ≤ tt (chronological merge;
  // launch wins an exact tie). Runs once per applyShow() frame — zero allocation, O(1) at rest.
  function advanceFireworks(tt) {
    if (!fireworks) return;
    const pi = activeProgram;
    const bo = FW_BOFF[pi];
    const lo = FW_LOFF[pi];
    const n = FW_N[pi];
    while (fwLi < n || fwBi < n) {
      const tl = fwLi < n ? (fwRise ? FW_BURST[lo + fwLi] - fwRise[lo + fwLi] : FW_LAUNCH[lo + fwLi]) : 1e9;
      const tb = fwBi < n ? FW_BURST[bo + fwBi] : 1e9;
      if (tl <= tb) {
        if (tl > tt) break;
        fireworkLaunch(fwLi, pi, FW_POWER[lo + fwLi]);
        fwLi++;
      } else {
        if (tb > tt) break;
        fireworkBurst(fwBi, pi, FW_POWER[bo + fwBi]);
        fwBi++;
      }
    }
  }

  // Arm the timetable for the next show (called at every show start: scheduled, pending, trigger()).
  function armFireworksShow() {
    fwLi = 0;
    fwBi = 0;
    if (fireworks) counts.fwShows++;
  }

  function driveHolo(levelV, phaseV, progV, preV, on) {
    if (!skyHolo) return;
    if (typeof skyHolo.setShow === 'function') {
      try { skyHolo.setShow(levelV, phaseV, progV, preV); } catch (e) { /* optional */ }
    } else {
      applyHoloFallback(levelV, on);
    }
  }

  function driveLife(levelV, phaseV, progV, preV) {
    if (neonLife && typeof neonLife.setShow === 'function') {
      try { neonLife.setShow(levelV, phaseV, progV, preV); } catch (e) { /* optional */ }
    }
  }

  function driveBeams(levelV, phaseV, progV, preV) {
    if (showBeams && typeof showBeams.setShow === 'function') {
      try { showBeams.setShow(levelV, phaseV, progV, preV); } catch (e) { /* optional */ }
    }
  }

  function driveWet(levelV, phaseV, progV, preV) {
    if (wetGround && typeof wetGround.setShow === 'function') {
      try { wetGround.setShow(levelV, phaseV, progV, preV); } catch (e) { /* optional */ }
    }
  }

  // m4 fireworks.js setShow(level, phase, program, pre[, showT]): the 5th argument is the exact
  // show clock — passed on show frames only (pre-window / release / finish call the 4-arg form).
  function driveFireworks(levelV, phaseV, progV, preV, showT) {
    if (!fireworks || typeof fireworks.setShow !== 'function') return;
    try {
      if (typeof showT === 'number' && Number.isFinite(showT)) fireworks.setShow(levelV, phaseV, progV, preV, showT);
      else fireworks.setShow(levelV, phaseV, progV, preV);
    } catch (e) { /* optional */ }
  }

  // Every show consumer gets (level, phase, program, pre): level 0 / phase 0 is the "show finished"
  // call; pre is the 0..1 pre-show ramp (nonzero only in the 3 s pre-show window).
  function driveAll(levelV, phaseV, progV, preV, on, showT) {
    driveHolo(levelV, phaseV, progV, preV, on);
    driveLife(levelV, phaseV, progV, preV);
    driveBeams(levelV, phaseV, progV, preV);
    driveWet(levelV, phaseV, progV, preV);
    driveFireworks(levelV, phaseV, progV, preV, showT);
  }

  function restoreMaterials() {
    for (let i = 0; i < matCount; i++) matObj[i].emissiveIntensity = matRaw[i];
  }

  // Scalar mirrors on the env object (never touches env.state's 15 keys).
  function writeEnv(levelV, progV, preV, phaseV) {
    if (!env) return;
    try {
      env.show = levelV;
      env.program = progV;
      env.pre = preV;
      env.showPhase = phaseV;
    } catch (e) { /* frozen env is tolerated */ }
  }

  // Back to rest: exact baselines, every driven uniform zeroed, materials untouched from now on.
  function finishShow() {
    restoreMaterials();
    if (skyShowU) skyShowU.value = 0;
    driveAll(0, 0, activeProgram, 0, false);
    writeEnv(0, program, 0, 0);
    for (let g = 0; g < 5; g++) gainNow[g] = 0;
    release = 0;
    active = false;
    phase = -1;
    level = 0;
    t = 0;
    counts.active = 0;
    counts.phase = -1;
    counts.level = 0;
  }

  function beginRelease() {
    for (let g = 0; g < 5; g++) cutGain[g] = gainNow[g];
    cutLevel = level;
    cutPhase = (phase >= 0 ? phase : 0) * 0.25;   // normalized stage position (stage / 4)
    release = RELEASE_TIME;
    active = false;
    phase = -1;
    counts.active = 0;
    counts.phase = -1;
    counts.releases++;
    fireCue('end', activeProgram);
  }

  function advanceRelease(step) {
    release -= step;
    if (release <= 0) { finishShow(); return; }
    let k = release / RELEASE_TIME;
    k = k < 0 ? 0 : k > 1 ? 1 : k;
    k = k * k * (3 - 2 * k);
    const lvl = cutLevel * k;
    for (let g = 0; g < 5; g++) gainNow[g] = cutGain[g] * k;
    for (let i = 0; i < matCount; i++) {
      const gn = gainNow[matG[i]];
      matObj[i].emissiveIntensity = gn > 0 ? matBase[i] * (1 + gn) : matRaw[i];
    }
    level = lvl;
    counts.level = lvl;
    if (skyShowU) skyShowU.value = lvl;
    driveAll(lvl, cutPhase, activeProgram, 0, true);
    writeEnv(lvl, activeProgram, 0, cutPhase);
  }

  function applyShow(tt) {
    const pi = activeProgram;
    const pbase = pi * 5;
    const u = tt / duration;
    const b0 = PROG_STAGES[pbase + 1];
    const b1 = PROG_STAGES[pbase + 2];
    const b2 = PROG_STAGES[pbase + 3];
    const p = u < b0 ? 0 : u < b1 ? 1 : u < b2 ? 2 : 3;
    if (p === 3 && !peakCued) { peakCued = true; fireCue('peak', pi); }
    const tp = tt - PROG_STAGES[pbase + p] * duration;
    const envIn = smooth01(0, ATTACK_TIME, tt);
    const envOut = 1 - smooth01(duration - RELEASE_TIME, duration, tt);
    const env = envIn * envOut;

    // ── 1. per-colour pulse gains (fixed hit grid, colour stagger, 0.18 s stage amp crossfade) ──
    const hitP = PROG_HIT[pi];
    const pAtt = PROG_PULSE[pi * 4];
    const pDec = PROG_PULSE[pi * 4 + 1];
    const pT0 = PROG_PULSE[pi * 4 + 2];
    const pT1 = PROG_PULSE[pi * 4 + 3];
    const gbase = pi * 20;
    let pk = 0;
    const aBlend = p > 0 ? smooth01(0, AMP_BLEND, tp) : 1;
    for (let g = 0; g < 5; g++) {
      const off = PROG_OFF[pbase + g];
      let hit = 0;
      const lc = tt - off;
      if (lc >= 0) {
        const tau = lc - Math.floor(lc / hitP) * hitP;
        hit = pulseAt(tau, pAtt, pDec, pT0, pT1);
      }
      let amp = PROG_GAINS[gbase + p * 5 + g];
      if (aBlend < 1) {
        const prevAmp = PROG_GAINS[gbase + (p - 1) * 5 + g];
        amp = prevAmp + (amp - prevAmp) * aBlend;
      }
      let gain = amp * hit * env;
      if (gain > MAX_GAIN) gain = MAX_GAIN; else if (gain < 0) gain = 0;
      gainNow[g] = gain;
      if (gain > pk) pk = gain;
    }
    if (pk > counts.peakGain) counts.peakGain = pk;

    // ── 2. whole-show level (0..1): attack → stage ramp → climax → release ─────────────────────
    const s0 = PROG_STAGES[pbase + p];
    let sf = (u - s0) / (PROG_STAGES[pbase + p + 1] - s0);
    sf = sf < 0 ? 0 : sf > 1 ? 1 : sf;
    const lbase = PROG_LVL[pi * 7];
    const lspan = PROG_LVL[pi * 7 + 1];
    const lsat = PROG_LVL[pi * 7 + 2];
    const bper = PROG_LVL[pi * 7 + 3];
    const bph = PROG_LVL[pi * 7 + 4];
    const bbase = PROG_LVL[pi * 7 + 5];
    const bamp = PROG_LVL[pi * 7 + 6];
    const sg = (p + sf) / lsat;
    const ramp = lbase + lspan * (sg < 1 ? sg : 1);
    const beat = 0.5 + 0.5 * Math.sin(TAU * tt / bper - bph);
    let lvl = env * ramp * (bbase + bamp * beat);
    if (lvl < 0) lvl = 0; else if (lvl > 1) lvl = 1;
    if (lvl > counts.peakLevel) counts.peakLevel = lvl;

    // ── 3. write everything (O(neon materials), zero allocation) ───────────────────────────────
    for (let i = 0; i < matCount; i++) {
      const gn = gainNow[matG[i]];
      matObj[i].emissiveIntensity = gn > 0 ? matBase[i] * (1 + gn) : matRaw[i];
    }
    if (!skyShowU && sky && sky.mat && sky.mat.uniforms && sky.mat.uniforms.uShow) skyShowU = sky.mat.uniforms.uShow;
    if (skyShowU) skyShowU.value = lvl;
    const phOut = p * 0.25;                       // normalized stage position (0, .25, .5, .75)
    driveAll(lvl, phOut, pi, 0, true, tt);        // tt = exact show clock for fireworks.setShow
    writeEnv(lvl, pi, 0, phOut);

    phase = p;
    level = lvl;
    t = tt;
    program = pi;
    counts.active = 1;
    counts.phase = p;
    counts.level = lvl;
    counts.program = pi;

    // ── 4. R11 fireworks timetable: chronological 'firework' (launch) / 'burst' cues + hooks ───
    advanceFireworks(tt);
  }

  function update(dt, elapsed, state) {
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    const now = Number.isFinite(elapsed) ? elapsed : clock + step;
    clock = now;
    hasClock = true;

    let nf = 0;
    if (state && typeof state.nightF === 'number' && Number.isFinite(state.nightF)) nf = state.nightF;
    else if (env && env.state && typeof env.state.nightF === 'number' && Number.isFinite(env.state.nightF)) nf = env.state.nightF;
    if (nf < 0) nf = 0; else if (nf > 1) nf = 1;
    lastNightF = nf;

    const cyc = Math.floor((now - startAt) / period);
    const tSched = now - (startAt + cyc * period);   // [0, period)
    cycle = cyc > 0 ? cyc : 0;                      // 120 s slot index, never negative for telemetry
    counts.updates++;

    // ── R10 pre-show window (3 s before each scheduled start; only when the show would run) ─────
    let preNow = 0;
    let dispProg = cycleProgram(cyc);
    if (!active && release <= 0 && enabled && nf > nightMin) {
      const rem = period - tSched;
      if (rem > 0 && rem <= preWindow) {
        preNow = rem;
        dispProg = cycleProgram(cyc + 1);
      }
    }
    if (preNow > 0 && prevPre <= 0) {
      counts.preWindows++;
      if (canCuePre) firePreCue(dispProg);
    }
    prevPre = preNow;
    pre = preNow;
    counts.pre = preNow;
    if (!active) program = dispProg;
    counts.program = program;

    // R10 pre-show staging feed: setShow(0, 0, upcomingProgram, ramp) — idle baseline stays exact.
    if (preNow > 0) {
      let pr = preWindow > 0 ? 1 - preNow / preWindow : 0;
      if (pr < 0) pr = 0; else if (pr > 1) pr = 1;
      driveAll(0, 0, dispProg, pr, true);
    }

    if (active) {
      program = activeProgram;
      counts.program = activeProgram;
      let tt;
      if (mode === 1) tt = tSched; else tt = now - manualStart;
      // a manual show running through a scheduled slot consumes that slot
      if (mode === 2 && cyc !== schedConsumed && tSched >= 0 && tSched < duration) schedConsumed = cyc;
      if (!enabled || nf <= nightMin) { beginRelease(); return; }
      if (tt >= duration) {
        if (!peakCued) { peakCued = true; fireCue('peak', activeProgram); }
        fireCue('end', activeProgram);
        counts.completed++;
        finishShow();
        program = dispProg;
        counts.program = dispProg;
        writeEnv(0, dispProg, 0, 0);
        return;
      }
      applyShow(tt);
      return;
    }

    if (release > 0) {
      advanceRelease(step);
      if (!(release > 0)) { program = dispProg; counts.program = dispProg; writeEnv(0, dispProg, preNow, 0); }
      return;
    }

    if (enabled && nf > nightMin) {
      if (pending) {
        pending = false;
        const prog = pendingProgram >= 0 ? pendingProgram : dispProg;
        pendingProgram = -1;
        active = true; mode = 2; manualStart = now; t = 0; phase = 0; level = 0;
        activeProgram = prog; program = prog; counts.program = prog;
        peakCued = false;
        counts.shows++; counts.triggered++;
        if (prog === 0) counts.programA++; else if (prog === 1) counts.programB++; else counts.programC++;
        counts.active = 1; counts.phase = 0;
        armFireworksShow();
        fireCue('start', prog);
        applyShow(0);
        return;
      }
      if (cyc !== schedConsumed && tSched >= 0 && tSched < duration) {
        schedConsumed = cyc;
        const prog = cycleProgram(cyc);
        active = true; mode = 1; t = tSched; phase = 0;
        activeProgram = prog; program = prog; counts.program = prog;
        peakCued = false;
        counts.shows++; counts.scheduled++;
        if (prog === 0) counts.programA++; else if (prog === 1) counts.programB++; else counts.programC++;
        armFireworksShow();
        fireCue('start', prog);
        applyShow(tSched);
        return;
      }
    } else {
      pending = false;
      pendingProgram = -1;
    }
    writeEnv(0, dispProg, preNow, 0);
  }

  function trigger(programArg) {
    if (!enabled || active || release > 0) return false;
    const parsed = parseProgramArg(programArg);
    if (hasClock && lastNightF > nightMin) {
      pending = false;
      pendingProgram = -1;
      const prog = parsed >= 0 ? parsed : program;
      active = true; mode = 2; manualStart = clock; t = 0; phase = 0; level = 0;
      activeProgram = prog; program = prog; counts.program = prog;
      peakCued = false;
      counts.shows++; counts.triggered++;
      if (prog === 0) counts.programA++; else if (prog === 1) counts.programB++; else counts.programC++;
      counts.active = 1; counts.phase = 0;
      armFireworksShow();
      fireCue('start', prog);
      return true;
    }
    pending = true;
    pendingProgram = parsed;
    return true;
  }

  function setEnabled(v) {
    const on = !!v;
    if (on === enabled) return enabled;
    enabled = on;
    counts.enabled = on ? 1 : 0;
    if (!on) {
      pending = false;
      pendingProgram = -1;
      if (active) beginRelease();
    }
    return enabled;
  }

  function dispose() {
    enabled = false;
    pending = false;
    pendingProgram = -1;
    active = false;
    release = 0;
    restoreMaterials();
    if (skyShowU) skyShowU.value = 0;
    driveAll(0, 0, activeProgram, 0, false);
    writeEnv(0, program, 0, 0);
    for (let g = 0; g < 5; g++) { gainNow[g] = 0; cutGain[g] = 0; }
    phase = -1; level = 0; t = 0;
    counts.enabled = 0; counts.active = 0; counts.phase = -1; counts.level = 0;
  }

  return {
    update, trigger, setEnabled, dispose, groups,
    get state() { return { active, phase, level, t, cycle, program, pre }; },
    get programKey() { return NIGHT_SHOW_PROGRAM_KEYS[program]; },
    get fireworksState() {
      const pi = active ? activeProgram : program;
      const n = FW_N[pi];
      return {
        attached: fireworks ? 1 : 0,
        active: active ? 1 : 0,
        program: pi,
        table: n,
        launches: fwLi,
        bursts: fwBi,
        nextLaunch: fwLi < n ? (fwRise ? FW_BURST[FW_LOFF[pi] + fwLi] - fwRise[FW_LOFF[pi] + fwLi]
          : FW_LAUNCH[FW_LOFF[pi] + fwLi]) : -1,
        nextBurst: fwBi < n ? FW_BURST[FW_BOFF[pi] + fwBi] : -1,
      };
    },
    counts,
    timing: Object.freeze({
      period, duration, startAt, nightMin,
      hitPeriod: HIT_PERIOD, release: RELEASE_TIME, maxGain: MAX_GAIN,
      pre: preWindow, programs: N_PROGRAMS,
    }),
  };
}

export default createNightShow;
