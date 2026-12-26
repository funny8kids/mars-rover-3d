#!/usr/bin/env python3
"""Build .ultramath/smy3piz6g/m6/out/night_audio.js (v3) from the R10 baseline
src/audio/night_audio.js by exact, single-occurrence text patches.

Deterministic: same baseline in -> byte-identical output (sha256 printed).
Fails loudly when an anchor is missing or not unique, so a drifted baseline cannot
silently produce a half-patched module.

Run:  python3 scripts/build_night_audio_v3.py
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMBER = HERE.parent
REPO = MEMBER.parents[2]
BASELINE = REPO / "src" / "audio" / "night_audio.js"
OUT = MEMBER / "out" / "night_audio.js"
BASELINE_MD5 = "26a8dfcfa23ccb4d0178b2255fbc3efa"


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def patch(src: str, old: str, new: str, name: str) -> str:
    n = src.count(old)
    if n != 1:
        raise SystemExit(f"anchor {name!r} matched {n} times (need exactly 1)")
    return src.replace(old, new, 1)


HEADER = r'''// night_audio.js — RED STARBASE round 11 ("Finale · Fireworks") — the night soundscape,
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
'''

CONSTANTS = r'''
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
'''

PARSE_HELPER = r'''
function burstProfileForProgram(code) {
  if (code === 11) return BURST_PROFILES[0];
  if (code === 12) return BURST_PROFILES[1];
  return BURST_PROFILES[2];
}
'''

BURST_GRAPH = r'''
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
'''

BURST_START = r'''    for (let i = 0; i < BURST_VOICES; i++) {
      burstBoomSrcs[i].start(0, BURST_BOOM_OFFSETS[i]);
      burstCrackSrcs[i].start(0, BURST_CRACK_OFFSETS[i]);
      burstCrackleSrcs[i].start(0, BURST_CRACKLE_OFFSETS[i]);
      burstWhistleOscs[i].start(0);
    }
'''

SCHEDULE_BURST = r'''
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
'''

BURST_METHOD = r'''  // burst(program?, strength?, pan?, delay?) — v3 direct firework burst. Same pool, draw order and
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

'''


def main() -> int:
    raw = BASELINE.read_bytes()
    md5 = hashlib.md5(raw).hexdigest()
    if md5 != BASELINE_MD5:
        raise SystemExit(f"baseline md5 {md5} != expected R10 {BASELINE_MD5}")
    src = raw.decode("utf-8")

    # 1. header comment block (everything before `const TAU = Math.PI * 2;`)
    head_end = src.index("const TAU = Math.PI * 2;")
    src = HEADER + "\n" + src[head_end:]

    # 2. v3 constants after NOOP
    src = patch(src, "const NOOP = () => {};\n\n// Show-cue score table.",
                "const NOOP = () => {};\n" + CONSTANTS + "\n// Show-cue score table.", "constants")

    # 3. parseKind: burst kinds
    src = patch(src,
        "  if (kind === 'pre' || kind === 'preA' || kind === 'preB' || kind === 'preC' || kind === 'tick') return 4;\n"
        "  if (kind === 'program' || kind === 'theme' || kind === 'show') return -1;\n",
        "  if (kind === 'pre' || kind === 'preA' || kind === 'preB' || kind === 'preC' || kind === 'tick') return 4;\n"
        "  // v3 firework kinds: 20 = full shell, 21 = sparkle-only crackle (never collide with R10 kinds)\n"
        "  if (kind === 'burst' || kind === 'BURST' || kind === 'firework' || kind === 'fireworks'\n"
        "    || kind === 'fw' || kind === 'shell' || kind === 'salvo') return 20;\n"
        "  if (kind === 'crackle' || kind === 'CRACKLE' || kind === 'crack' || kind === 'spark'\n"
        "    || kind === 'sparkle') return 21;\n"
        "  if (kind === 'program' || kind === 'theme' || kind === 'show') return -1;\n", "parseKind")

    # 4. burstProfileForProgram helper after cueForProgram
    src = patch(src,
        "function cueForProgram(code) {\n"
        "  if (code === 11) return CUE_A;\n"
        "  if (code === 12) return CUE_B;\n"
        "  return CUE_C;\n"
        "}\n",
        "function cueForProgram(code) {\n"
        "  if (code === 11) return CUE_A;\n"
        "  if (code === 12) return CUE_B;\n"
        "  return CUE_C;\n"
        "}\n" + PARSE_HELPER, "cueForProgram")

    # 5. state: burstNext + dedicated burst streams
    src = patch(src,
        "  let thunderNext = 0;\n"
        "  // Separate streams: schedule (R9 draw order), auto-form, auto-pan. Fixed buffer streams are\n"
        "  // derived from the seed exactly as in R9 so the PCM buffers stay byte-identical.\n"
        "  const thunderRnd = mulberry32((seed ^ 0x51ED270B) >>> 0);\n"
        "  const formRnd = mulberry32((seed ^ 0x3C7A19D5) >>> 0);\n"
        "  const panRnd = mulberry32((seed ^ 0x6D1F0C4B) >>> 0);\n",
        "  let thunderNext = 0;\n"
        "  let burstNext = 0;\n"
        "  // Separate streams: schedule (R9 draw order), auto-form, auto-pan. Fixed buffer streams are\n"
        "  // derived from the seed exactly as in R9 so the PCM buffers stay byte-identical.\n"
        "  const thunderRnd = mulberry32((seed ^ 0x51ED270B) >>> 0);\n"
        "  const formRnd = mulberry32((seed ^ 0x3C7A19D5) >>> 0);\n"
        "  const panRnd = mulberry32((seed ^ 0x6D1F0C4B) >>> 0);\n"
        "  // v3 firework streams: profile variation + pan. Disjoint from every R10 stream, so burst calls\n"
        "  // never shift the R9/R10 thunder schedule or its auto form/pan sequence.\n"
        "  const burstRnd = mulberry32((seed ^ 0x1F7A3C95) >>> 0);\n"
        "  const burstPanRnd = mulberry32((seed ^ 0x4B8E2D61) >>> 0);\n", "streams")

    # 6. tune keys
    src = patch(src,
        "    cue: 1,\n"
        "    pan: 1,\n"
        "  };\n",
        "    cue: 1,\n"
        "    pan: 1,\n"
        "    // v3 firework burst knobs (defaults 1; never read by any R10 code path)\n"
        "    burst: 1,\n"
        "    burstBoom: 1,\n"
        "    burstCrackle: 1,\n"
        "    burstPan: 1,\n"
        "  };\n", "tune")

    # 7. graph handles + argument scratch
    src = patch(src,
        "  let swellSrc = null, swellBp = null, swellGain = null;\n"
        "  let rainBuf = null, thunderBuf = null;\n",
        "  let swellSrc = null, swellBp = null, swellGain = null;\n"
        "  let rainBuf = null, thunderBuf = null;\n"
        "  // v3 firework burst voice pool handles (arrays of length BURST_VOICES, built once)\n"
        "  let burstPanners = null;\n"
        "  let burstBoomSrcs = null, burstBoomLps = null, burstBoomGains = null;\n"
        "  let burstCrackSrcs = null, burstCrackBps = null, burstCrackGains = null;\n"
        "  let burstCrackleSrcs = null, burstCrackleHps = null, burstCrackleGains = null;\n"
        "  let burstWhistleOscs = null, burstWhistleGains = null;\n"
        "  // v3 burst-argument scratch (parseBurstExtra writes, showCue/burst read) — no per-call objects\n"
        "  let burstArgStrength = 1;\n"
        "  let burstArgPan = 0;\n"
        "  let burstArgAuto = true;\n"
        "  let burstArgDelay = 0;\n"
        "  let burstArgKind = BURST_KIND_SHELL;\n", "handles")

    # 8. counts keys
    src = patch(src,
        "    cuesA: 0,\n"
        "    cuesB: 0,\n"
        "    cuesC: 0,\n"
        "  };\n",
        "    cuesA: 0,\n"
        "    cuesB: 0,\n"
        "    cuesC: 0,\n"
        "    // ── v3 additions (all finite numbers; fixed key set) ─────────────────────────────────────\n"
        "    bursts: 0,\n"
        "    cuesBurst: 0,\n"
        "    burstsA: 0,\n"
        "    burstsB: 0,\n"
        "    burstsC: 0,\n"
        "    burstCrackles: 0,\n"
        "    burstVoices: BURST_VOICES,\n"
        "    lastBurstKind: 0,\n"
        "    lastBurstProgram: -1,\n"
        "    lastBurstCode: 0,\n"
        "    lastBurstVoice: 0,\n"
        "    lastBurstStrength: 0,\n"
        "    lastBurstPan: 0,\n"
        "    lastBurstDelay: 0,\n"
        "    lastBurstDur: 0,\n"
        "    lastBurstCutoff: 0,\n"
        "    lastBurstCutoffLo: 0,\n"
        "    lastBurstCrackleDur: 0,\n"
        "    lastBurstPops: 0,\n"
        "  };\n", "counts")

    # 9. buildGraph: burst pool before the start block
    src = patch(src,
        "    swellSrc.connect(swellBp); swellBp.connect(swellGain); swellGain.connect(master);\n"
        "\n"
        "    // One start per persistent source; they run silently behind their gain envelopes.\n",
        "    swellSrc.connect(swellBp); swellBp.connect(swellGain); swellGain.connect(master);\n"
        + BURST_GRAPH +
        "\n    // One start per persistent source; they run silently behind their gain envelopes.\n", "burstGraph")

    # 10. start burst sources
    src = patch(src,
        "    swellSrc.start(0, 1.1);\n"
        "    for (let i = 0; i < CHORD_VOICES; i++) chordOscs[i].start(0);\n",
        "    swellSrc.start(0, 1.1);\n" + BURST_START +
        "    for (let i = 0; i < CHORD_VOICES; i++) chordOscs[i].start(0);\n", "burstStart")

    # 11. scheduleBurst + parseBurstExtra before update()
    src = patch(src, "  function update(dt, elapsed, state) {\n",
                SCHEDULE_BURST + "\n  function update(dt, elapsed, state) {\n", "scheduleBurst")

    # 12. showCue: signature + v3 burst branch
    src = patch(src,
        "  function showCue(kind, program) {\n"
        "    if (disposed || !enabled) return false;\n"
        "    const k = parseKind(kind);\n"
        "    if (k === 0) return false;\n"
        "    const pcode = parseProgram(program);\n",
        "  function showCue(kind, program, extra, panArg, delayArg) {\n"
        "    if (disposed || !enabled) return false;\n"
        "    const k = parseKind(kind);\n"
        "    if (k === 0) return false;\n"
        "    // v3: firework burst family (codes 20 full shell / 21 sparkle-only). Resolved before the\n"
        "    // R10 cue body below so every R10 kind keeps its exact R10 behaviour.\n"
        "    if (k === 20 || k === 21) {\n"
        "      let bpcode;\n"
        "      if (program === undefined || program === null) bpcode = 11;\n"
        "      else {\n"
        "        bpcode = parseProgram(program);\n"
        "        if (!bpcode) return false;\n"
        "      }\n"
        "      const bkind = k === 21 ? BURST_KIND_CRACKLE : BURST_KIND_SHELL;\n"
        "      if (!parseBurstExtra(extra, panArg, delayArg, bkind)) return false;\n"
        "      if (!ensureContext()) return false;\n"
        "      pokeResume();\n"
        "      scheduleBurst(burstArgKind, bpcode, burstArgStrength, burstArgPan, burstArgAuto, burstArgDelay);\n"
        "      counts.cues++;\n"
        "      counts.cuesBurst++;\n"
        "      counts.lastCue = bpcode + 10;\n"
        "      return true;\n"
        "    }\n"
        "    const pcode = parseProgram(program);\n", "showCue")

    # 13. burst() method before setEnabled
    src = patch(src, "  function setEnabled(b) {\n", BURST_METHOD + "  function setEnabled(b) {\n", "burstMethod")

    # 14. dispose: stop burst sources/oscs, disconnect burst panners, null handles
    src = patch(src,
        "      // Stop every persistent source/oscillator (22 nodes: 11 buffer sources + 11 oscillators)\n"
        "      // and sever the master bus so nothing keeps playing on an externally owned context.\n"
        "      tryStop(hissSrc); tryStop(lowSrc); tryStop(midSrc); tryStop(highSrc); tryStop(swellSrc);\n"
        "      if (thunderSources) for (let i = 0; i < thunderSources.length; i++) tryStop(thunderSources[i]);\n"
        "      if (crackSources) for (let i = 0; i < crackSources.length; i++) tryStop(crackSources[i]);\n"
        "      if (chordOscs) for (let i = 0; i < chordOscs.length; i++) tryStop(chordOscs[i]);\n"
        "      if (drumOscs) for (let i = 0; i < drumOscs.length; i++) tryStop(drumOscs[i]);\n"
        "      if (panners) for (let i = 0; i < panners.length; i++) { try { panners[i].disconnect(); } catch (e) { /* ignore */ } }\n"
        "      if (master) { try { master.disconnect(); } catch (e) { /* ignore */ } }\n",
        "      // Stop every persistent source/oscillator (54 nodes: 35 buffer sources + 19 oscillators)\n"
        "      // and sever the master bus so nothing keeps playing on an externally owned context.\n"
        "      tryStop(hissSrc); tryStop(lowSrc); tryStop(midSrc); tryStop(highSrc); tryStop(swellSrc);\n"
        "      if (thunderSources) for (let i = 0; i < thunderSources.length; i++) tryStop(thunderSources[i]);\n"
        "      if (crackSources) for (let i = 0; i < crackSources.length; i++) tryStop(crackSources[i]);\n"
        "      if (chordOscs) for (let i = 0; i < chordOscs.length; i++) tryStop(chordOscs[i]);\n"
        "      if (drumOscs) for (let i = 0; i < drumOscs.length; i++) tryStop(drumOscs[i]);\n"
        "      if (burstBoomSrcs) for (let i = 0; i < burstBoomSrcs.length; i++) tryStop(burstBoomSrcs[i]);\n"
        "      if (burstCrackSrcs) for (let i = 0; i < burstCrackSrcs.length; i++) tryStop(burstCrackSrcs[i]);\n"
        "      if (burstCrackleSrcs) for (let i = 0; i < burstCrackleSrcs.length; i++) tryStop(burstCrackleSrcs[i]);\n"
        "      if (burstWhistleOscs) for (let i = 0; i < burstWhistleOscs.length; i++) tryStop(burstWhistleOscs[i]);\n"
        "      if (panners) for (let i = 0; i < panners.length; i++) { try { panners[i].disconnect(); } catch (e) { /* ignore */ } }\n"
        "      if (burstPanners) for (let i = 0; i < burstPanners.length; i++) { try { burstPanners[i].disconnect(); } catch (e) { /* ignore */ } }\n"
        "      if (master) { try { master.disconnect(); } catch (e) { /* ignore */ } }\n", "disposeStops")
    src = patch(src,
        "    swellSrc = swellBp = swellGain = null;\n"
        "    rainBuf = thunderBuf = null;\n",
        "    swellSrc = swellBp = swellGain = null;\n"
        "    rainBuf = thunderBuf = null;\n"
        "    burstPanners = null;\n"
        "    burstBoomSrcs = burstBoomLps = burstBoomGains = null;\n"
        "    burstCrackSrcs = burstCrackBps = burstCrackGains = null;\n"
        "    burstCrackleSrcs = burstCrackleHps = burstCrackleGains = null;\n"
        "    burstWhistleOscs = burstWhistleGains = null;\n", "disposeNulls")

    # 15. return surface
    src = patch(src,
        "    // Capability flags read by m5's night_show v2: 'pre' cue is supported, and the full cue\n"
        "    // vocabulary. Extra R9 return-key superset surface.\n"
        "    showCuePre: true,\n"
        "    showCueKinds: Object.freeze(['pre', 'start', 'peak', 'end', 'A', 'B', 'C']),\n",
        "    burst,\n"
        "    // Capability flags read by m5's night_show v2/v3: 'pre' and v3 'burst' cues are\n"
        "    // supported, and the full cue vocabulary. Extra R9/R10 return-key superset surface.\n"
        "    showCuePre: true,\n"
        "    showCueBurst: true,\n"
        "    version: 3,\n"
        "    showCueKinds: Object.freeze(['pre', 'start', 'peak', 'end', 'A', 'B', 'C',\n"
        "      'burst', 'firework', 'crackle']),\n", "return")

    out = src.encode("utf-8")
    OUT.write_bytes(out)
    print(f"baseline md5 {md5} ({len(raw)} B)")
    print(f"wrote {OUT} ({len(out)} B, {src.count(chr(10)) + 1} lines)")
    print(f"sha256 {sha256(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
