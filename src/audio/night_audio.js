// night_audio.js — RED STARBASE round 9 ("Rain-night Neon · Sky Show") — the night soundscape,
// synthesised entirely in WebAudio from zero audio assets.
//
// createNightAudio(opts) builds ONE fixed node graph and never creates another node:
//   • update()    only writes AudioParams (rain gains + master) and reads getFlash() edges;
//   • thunder()   schedules a rolling low-pass noise burst on a pre-built voice pool;
//   • showCue()   plays an ascending chord swell + 2–3 low drum beats on a pre-built synth pool.
// When no AudioContext exists (Node, headless tests) every entry point is a finite-count no-op.
//
// Graph (all sum into master → destination), 39 nodes total:
//   rain hiss   2 s loop white noise → highpass 650 Hz → bandpass 2.2 kHz Q 0.5 → gain
//   rain curtain same 2 s noise (0.83 s offset) → lowpass 420 Hz → gain
//   thunder ×3  looping 4 s brown noise → lowpass Q 0.7 → gain   (voice pool, 90–160 Hz)
//   show cue    6 chord oscillators → lowpass → master; 3 sine kick drums; 1 noise swell
//   master gain 0.22 × volume × enabled × !muted
//
// Rain level follows env.state exactly:
//   wet  = max(nightF, 0.7 * duskF) * (1 - 0.5 * stormF)
//   gust = state.gust (when finite) else 0.55–1.0 at 0.15 Hz — the exact neon_weather v3
//          envelope (0.6 sin u + 0.4 sin(2u + 1.1), normalised), so rain and audio gust together
//   hiss gain     = 0.10 * wet * gust        (work-package formula)
//   curtain gain  = 0.06 * wet * gust        (second low-pass rain curtain)
//
// Thunder: per-call seeded mulberry32 stream (no runtime RNG calls), delay 0.3–1.5 s, duration 1.4–3.2 s,
// low-pass sweeping inside 90–160 Hz. When opts.getFlash() (or state.flash) rises, update() fires
// a thunder automatically. showCue('start'|'peak'|'end') scores a rising D-minor swell with
// 2 / 3 / 2 kick beats.
//
// Determinism: two instances with the same seed produce byte-identical noise buffers and the same
// thunder delay / duration / cutoff sequence. update() allocates nothing.
//
// Options (all optional):
//   seed        uint32 seed for noise + thunder schedule      (default 0x20770915)
//   context     an existing BaseAudioContext (e.g. GameAudio's ctx)
//   getContext  () => BaseAudioContext | null — when supplied, the module waits for this context
//               instead of creating its own AudioContext
//   getFlash    () => number 0..1 — rising edges auto-trigger thunder from update()
//   isMuted     () => boolean — master gain goes to 0 while truthy
//   volume      0..1 initial volume multiplier (default 1)
//   enabled     boolean initial switch (default true)

const TAU = Math.PI * 2;

const MASTER_GAIN = 0.22;
const RAIN_HISS_BASE = 0.10;          // hiss gain = 0.10 * wet * gust
const RAIN_LOW_BASE = 0.06;           // low-pass curtain layer = 0.06 * wet * gust
const RAIN_BANDPASS_HZ = 2200;
const RAIN_BANDPASS_Q = 0.5;
const RAIN_HIGHPASS_HZ = 650;
const RAIN_HIGHPASS_Q = 0.7;
const RAIN_LOWPASS_HZ = 420;
const RAIN_LOWPASS_Q = 0.6;
const RAIN_SECONDS = 2.0;             // 2 s looping white-noise buffer
const RAIN_LOW_OFFSET = 0.83;         // s — start offset decorrelating the curtain layer
const RAIN_SMOOTH_TC = 0.30;          // s — setTargetAtTime time-constant for the rain gains

const THUNDER_SECONDS = 4.0;          // brown-noise loop buffer (seam crossfaded)
const THUNDER_XFADE = 0.12;           // s — loop-point crossfade
const THUNDER_VOICES = 3;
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

const GUST_HZ = 0.15;                 // 0.15 Hz gust envelope (matches fx/neon_weather.js v3)
const GUST_MIN = 0.55;
const GUST_SPAN = 0.45;               // → 0.55 .. 1.00
const GUST_RAW_MIN = -0.98793603759;  // min of 0.6 sin u + 0.4 sin(2u + 1.1)
const GUST_RAW_SPAN = 1.62546649425;  // max − min of the same curve

const FLASH_ON = 0.04;                // threshold crossing for a rising edge
const FLASH_JUMP = 0.2;               // secondary-flash jump on top of residual glow
const FLASH_STRENGTH_BASE = 0.55;

const CHORD_VOICES = 6;
const DRUM_VOICES = 3;
const MASTER_SMOOTH_TC = 0.06;

const DEFAULT_SEED = 0x20770915;
const NOOP = () => {};

// Show-cue score table. notes = [Hz, start s, length s, gain], sorted upward (ascending chord);
// beats = kick-drum onset times (2–3 per cue); hp = chord low-pass [start, peak, end] Hz.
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

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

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
  const thunderRnd = mulberry32((seed ^ 0x51ED270B) >>> 0);

  // Persistent graph handles — created once in buildGraph(), never per frame.
  let master = null;
  let hissSrc = null, hissHp = null, hissBp = null, hissGain = null;
  let lowSrc = null, lowLp = null, lowGain = null;
  let thunderSources = null, thunderFilters = null, thunderGains = null;
  let chordFilter = null, chordOscs = null, chordGains = null;
  let drumOscs = null, drumGains = null;
  let swellSrc = null, swellBp = null, swellGain = null;
  let rainBuf = null, thunderBuf = null;

  let lastHissTarget = 0;
  let lastLowTarget = 0;
  let lastMasterTarget = -1;

  // All counters are finite numbers (or booleans) from construction to dispose; no AudioContext
  // leaves them at their zero defaults so a probe can read "no audio" from counts.available.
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
    return MASTER_GAIN * volume;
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

    // rain layer A — hiss: 2 s loop white noise → highpass → bandpass 2.2 kHz Q 0.5 → gain
    hissSrc = ctx.createBufferSource(); n++;
    hissSrc.buffer = rainBuf; hissSrc.loop = true;
    hissHp = ctx.createBiquadFilter(); n++;
    hissHp.type = 'highpass'; hissHp.frequency.value = RAIN_HIGHPASS_HZ; hissHp.Q.value = RAIN_HIGHPASS_Q;
    hissBp = ctx.createBiquadFilter(); n++;
    hissBp.type = 'bandpass'; hissBp.frequency.value = RAIN_BANDPASS_HZ; hissBp.Q.value = RAIN_BANDPASS_Q;
    hissGain = ctx.createGain(); n++;
    hissGain.gain.value = 0;
    hissSrc.connect(hissHp); hissHp.connect(hissBp); hissBp.connect(hissGain); hissGain.connect(master);

    // rain layer B — low-pass rain curtain, offset into the same loop to decorrelate the layers
    lowSrc = ctx.createBufferSource(); n++;
    lowSrc.buffer = rainBuf; lowSrc.loop = true;
    lowLp = ctx.createBiquadFilter(); n++;
    lowLp.type = 'lowpass'; lowLp.frequency.value = RAIN_LOWPASS_HZ; lowLp.Q.value = RAIN_LOWPASS_Q;
    lowGain = ctx.createGain(); n++;
    lowGain.gain.value = 0;
    lowSrc.connect(lowLp); lowLp.connect(lowGain); lowGain.connect(master);

    // thunder voice pool: 3 × (looping brown noise → lowpass → gain)
    thunderSources = new Array(THUNDER_VOICES);
    thunderFilters = new Array(THUNDER_VOICES);
    thunderGains = new Array(THUNDER_VOICES);
    for (let i = 0; i < THUNDER_VOICES; i++) {
      const s = ctx.createBufferSource(); n++;
      s.buffer = thunderBuf; s.loop = true;
      const f = ctx.createBiquadFilter(); n++;
      f.type = 'lowpass'; f.frequency.value = 120; f.Q.value = 0.7;
      const g = ctx.createGain(); n++;
      g.gain.value = 0;
      s.connect(f); f.connect(g); g.connect(master);
      thunderSources[i] = s; thunderFilters[i] = f; thunderGains[i] = g;
    }

    // show-cue chord pool: 6 oscillators → shared lowpass sweep → master (voice 0 = root triangle)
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

    // One start per persistent source; they run silently behind their gain envelopes.
    hissSrc.start(0);
    lowSrc.start(0, RAIN_LOW_OFFSET);
    for (let i = 0; i < THUNDER_VOICES; i++) thunderSources[i].start(0, i * 1.3);
    swellSrc.start(0, 1.1);
    for (let i = 0; i < CHORD_VOICES; i++) chordOscs[i].start(0);
    for (let i = 0; i < DRUM_VOICES; i++) drumOscs[i].start(0);

    counts.nodes = n;
    counts.available = true;
    counts.running = ctx.state === 'running';
    lastHissTarget = 0;
    lastLowTarget = 0;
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
    const target = (!enabled || muted) ? 0 : MASTER_GAIN * volume;
    counts.muted = muted;
    counts.masterGain = target;
    if (Math.abs(target - lastMasterTarget) > 1e-4) {
      master.gain.setTargetAtTime(target, now, MASTER_SMOOTH_TC);
      lastMasterTarget = target;
    }
  }

  // Schedule a rolling thunder burst on the next pooled voice. Node count is constant.
  function scheduleThunder(strength, auto) {
    const s = clamp(strength, 0.05, 1.5);
    const r1 = thunderRnd(), r2 = thunderRnd(), r3 = thunderRnd(), r4 = thunderRnd();
    const delay = THUNDER_DELAY_MIN + THUNDER_DELAY_SPAN * r1;                  // 0.3 .. 1.5 s
    const dur = clamp(THUNDER_DUR_MIN + THUNDER_DUR_SPAN * (0.45 * clamp01(s / 1.5) + 0.55 * r2),
      THUNDER_DUR_MIN, THUNDER_DUR_MAX);                                         // 1.4 .. 3.2 s
    const fHi = (THUNDER_LP_MIN + 20) + (THUNDER_LP_MAX - THUNDER_LP_MIN - 20) * r3; // 110 .. 160 Hz
    const fLo = Math.max(THUNDER_LP_MIN, fHi * (0.62 + 0.20 * r4));             // 90 .. ~131 Hz
    const peak = THUNDER_PEAK * s;
    const atk = THUNDER_ATTACK_MIN + THUNDER_ATTACK_SPAN * r4;                  // 0.05 .. 0.10 s
    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const t0 = now + delay;

    const idx = thunderNext;
    thunderNext = (thunderNext + 1) % THUNDER_VOICES;
    const src = thunderSources[idx];
    const f = thunderFilters[idx].frequency;
    const g = thunderGains[idx].gain;

    // Gain: quick attack, decay, secondary roll swell, tail. All targets > 0 for exponential ramps.
    g.cancelScheduledValues(now);
    g.setValueAtTime(0.0001, now);
    g.setValueAtTime(0.0001, t0);
    g.linearRampToValueAtTime(peak, t0 + atk);
    g.exponentialRampToValueAtTime(peak * 0.30, t0 + dur * 0.34);
    g.exponentialRampToValueAtTime(peak * 0.52, t0 + dur * 0.48);
    g.exponentialRampToValueAtTime(peak * 0.12, t0 + dur * 0.74);
    g.exponentialRampToValueAtTime(0.0005, t0 + dur);

    // Low-pass sweeps between two points inside [90, 160] Hz.
    f.cancelScheduledValues(now);
    f.setValueAtTime(fHi, t0);
    f.exponentialRampToValueAtTime(fLo, t0 + dur);

    // Slight per-strike playback-rate variation on the looping brown buffer.
    const pr = src.playbackRate;
    if (pr) {
      pr.cancelScheduledValues(now);
      pr.setValueAtTime(0.82 + 0.36 * r2, t0);
    }

    counts.thunders++;
    if (auto) counts.autoThunders++;
    counts.lastThunderStrength = s;
    counts.lastThunderDelay = delay;
    counts.lastThunderDur = dur;
    counts.lastThunderCutoff = fHi;
    counts.lastThunderCutoffLo = fLo;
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

    const wet = Math.max(night, 0.7 * dusk);
    const vis = wet * (1 - 0.5 * storm);
    const hissTarget = RAIN_HISS_BASE * vis * gust;
    const lowTarget = RAIN_LOW_BASE * vis * gust;
    counts.visibility = vis;
    counts.rainGain = hissTarget;
    counts.rainLowGain = lowTarget;

    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    if (Math.abs(hissTarget - lastHissTarget) > 4e-4) {
      hissGain.gain.setTargetAtTime(hissTarget, now, RAIN_SMOOTH_TC);
      lastHissTarget = hissTarget;
    }
    if (Math.abs(lowTarget - lastLowTarget) > 4e-4) {
      lowGain.gain.setTargetAtTime(lowTarget, now, RAIN_SMOOTH_TC);
      lastLowTarget = lowTarget;
    }

    const muted = readMuted();
    counts.muted = muted;
    const mTarget = (!enabled || muted) ? 0 : MASTER_GAIN * volume;
    counts.masterGain = mTarget;
    if (Math.abs(mTarget - lastMasterTarget) > 5e-4) {
      master.gain.setTargetAtTime(mTarget, now, MASTER_SMOOTH_TC);
      lastMasterTarget = mTarget;
    }

    // Lightning sync: rising edge on getFlash() (or state.flash) fires one rolling thunder on
    // the pre-built voice pool — no nodes created inside update().
    const flash = readFlash(state);
    counts.flash = flash;
    let edge = false;
    if (flash > FLASH_ON) {
      if (flashPrev <= FLASH_ON) edge = true;
      else if (flash - flashPrev > FLASH_JUMP) edge = true;
    }
    flashPrev = flash;
    if (edge && enabled) scheduleThunder(FLASH_STRENGTH_BASE + (1 - FLASH_STRENGTH_BASE) * flash, true);
  }

  function thunder(strength) {
    if (disposed || !enabled) return false;
    if (!ensureContext()) return false;
    pokeResume();
    const s = (typeof strength === 'number' && Number.isFinite(strength)) ? clamp(strength, 0.05, 1.5) : 1;
    scheduleThunder(s, false);
    return true;
  }

  function showCue(kind) {
    if (disposed || !enabled) return false;
    if (kind !== 'start' && kind !== 'peak' && kind !== 'end') return false;
    if (!ensureContext()) return false;
    pokeResume();
    const cue = kind === 'start' ? CUE_START : kind === 'peak' ? CUE_PEAK : CUE_END;
    const now = Number.isFinite(ctx.currentTime) ? ctx.currentTime : 0;
    const t0 = now + 0.02;
    const dur = cue.dur;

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
      const ts = t0 + note[1], ln = note[2], amp = note[3];
      const og = chordGains[i].gain;
      og.setValueAtTime(0.0001, ts);
      og.linearRampToValueAtTime(amp, ts + 0.16 * ln);
      og.exponentialRampToValueAtTime(amp * 0.55, ts + 0.62 * ln);
      og.exponentialRampToValueAtTime(0.0003, ts + ln);
      chordOscs[i].frequency.setValueAtTime(note[0], ts);
    }

    // Low kick drums: 2–3 beats, pitch drops 104 → 42 Hz.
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
      dg.setValueAtTime(0.0001, tb);
      dg.linearRampToValueAtTime(0.62, tb + 0.006);
      dg.exponentialRampToValueAtTime(0.0005, tb + 0.44);
      df.setValueAtTime(104, tb);
      df.exponentialRampToValueAtTime(42, tb + 0.17);
    }

    // Airy noise swell under the chord.
    const sg = swellGain.gain, sf = swellBp.frequency;
    sg.cancelScheduledValues(now);
    sg.setValueAtTime(0.0001, now);
    sg.setValueAtTime(0.0001, t0);
    sg.linearRampToValueAtTime(cue.swell, t0 + 0.38 * dur);
    sg.exponentialRampToValueAtTime(0.0004, t0 + dur);
    sf.cancelScheduledValues(now);
    sf.setValueAtTime(900, t0);
    sf.exponentialRampToValueAtTime(2600, t0 + 0.40 * dur);
    sf.exponentialRampToValueAtTime(1000, t0 + dur);

    counts.cues++;
    counts.lastCue = cue.code;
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
      // Stop every persistent source/oscillator (15 nodes) and sever the master bus so nothing
      // keeps playing on an externally owned context.
      tryStop(hissSrc); tryStop(lowSrc); tryStop(swellSrc);
      if (thunderSources) for (let i = 0; i < thunderSources.length; i++) tryStop(thunderSources[i]);
      if (chordOscs) for (let i = 0; i < chordOscs.length; i++) tryStop(chordOscs[i]);
      if (drumOscs) for (let i = 0; i < drumOscs.length; i++) tryStop(drumOscs[i]);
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
    thunderSources = thunderFilters = thunderGains = null;
    chordFilter = chordOscs = chordGains = null;
    drumOscs = drumGains = null;
    swellSrc = swellBp = swellGain = null;
    rainBuf = thunderBuf = null;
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
  };
}

export default createNightAudio;
