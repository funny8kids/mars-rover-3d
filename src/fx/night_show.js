// src/fx/night_show.js — Round 9 sky-show director (m5).
//
// One deterministic 28 s sky show every 120 s (starting 8 s into each 120 s cycle), plus an
// immediate manual trigger. Pure JS: no imports, no DOM, no timers, no RNG — every value is a
// pure function of the `elapsed` seconds the render loop hands in, so the same timeline always
// produces the same uniforms / material values and a Node selftest can walk 240 s of it
// headlessly. (The "new modules depend only on three" rule is met trivially: this module has no
// dependencies at all — it only mutates handles owned by megacity / sky / skyHolo / neonLife /
// audio / env.)
//
// Show structure (fractions of the 28 s duration, phase = stage index 0..3):
//   0 – 20 %   CYAN    ( 0.0 –  5.6 s)  cyan lead 0.85 + rolling secondary pulses
//   20 – 45 %  MAGENTA ( 5.6 – 12.6 s)  magenta lead 0.88
//   45 – 70 %  AMBER   (12.6 – 19.6 s)  amber lead 0.88   — skyHolo / neonLife get phase 2
//   70 – 100 % WHITE   (19.6 – 28.0 s)  white lead 0.90   — every palette group ≥ 0.50 (climax)
//
// What it drives (every handle is optional — a missing one is simply skipped):
//   megacity.materials (and/or megacity.materialGroups from megacity v3) →
//       neon_cyan / neon_magenta / neon_amber / neon_white / neon_red `emissiveIntensity`.
//       The first value seen per material is remembered as its baseline; while a show is on the
//       file it is written `base * (1 + gain)` with gain ∈ [0, 0.9]. Each palette group fires one
//       pulse hit per 1.5 s on a fixed grid, staggered 0.3 s per colour (a rolling
//       cyan→magenta→amber→white→red chase); the hit envelope is exactly 0 for τ ≥ 1.2 s, so at
//       least 0.3 s of every 1.5 s wave sits exactly on the baseline and no gain stays above the
//       baseline for more than 1.2 s. Stage amplitudes crossfade over 0.18 s. The show's last
//       1.4 s is a release envelope and a forced cut (nightF gate / setEnabled(false)) runs a
//       1.4 s release tail — every path is back on the baseline within 1.5 s. At rest the
//       original value is written back verbatim and the materials are not touched again — the
//       baseline is never permanently rewritten.
//   sky.mat.uniforms.uShow.value ← level (0..1)                 [sky.js v3]
//   skyHolo.setShow(level, phase)                               [sky_holo.js v2]
//       phase = stage / 4 (0, 0.25, 0.5, 0.75 — sky_holo v2's normalized cycle position; its
//       integer stage-index branch 1..3 produces the same uShowPh quarters, and neon_life v3
//       wraps phase into [0,1) for its beacon wave).  If setShow is missing (R8 sky_holo), every
//       hologram's uLevel uniform is multiplied by (1 + 0.6 · level) for the frame and restored
//       afterwards (also restores the stale value when skyHolo.update() is not called in
//       between).  In that R8 fallback only, call nightShow.update() AFTER skyHolo.update().
//   neonLife.setShow(level, phase)                              [neon_life.js v3]
//       setShow(0, 0) is called at show end / forced cut / dispose for both handles.
//   audio.showCue('start' | 'peak' | 'end')                     once per show [night_audio.js]
//       'start' at t = 0, 'peak' on entering the white climax (t ≥ 19.6 s), 'end' when the show
//       finishes (a show cancelled before the climax fires only 'start' + 'end').
//   env.show = level  (telemetry readout; `env.state.nightF` is the fallback night gate)
//
// Night gate: only shows while nightF > 0.3 (`state.nightF`, else `env.state.nightF`, else 0).
// Integration order (main.js frame loop): megacity.update() → nightShow.update(dt, elapsed, st) →
// neonLife.update() → skyHolo.update() → thunder.update() → post uniforms. Putting nightShow
// before neonLife/skyHolo lets their setShow() state apply in the same frame (the order m11's
// integration_m5.mjs probe uses); either order works with sky_holo v2 / neon_life v3 because
// setShow stores the state. Only the R8 sky_holo uLevel fallback (no setShow) needs
// nightShow.update AFTER skyHolo.update so the multiply survives to that frame's render.
//
// Returned surface: { update, trigger, setEnabled, get state, counts, dispose, groups, timing }
//   state  = { active, phase, level, t, cycle }
//            active: show running; phase: −1 idle / 0..3 stage; level: 0..1; t: show-local seconds
//            (0 when idle); cycle: max(0, floor((elapsed − startAt) / period)) — 120 s slot index.
//   counts = counters / telemetry (all finite numbers, key set never changes):
//            enabled, active, phase, level, peakLevel, peakGain, shows, scheduled, triggered,
//            completed, releases, cues, cuesStart, cuesPeak, cuesEnd, updates, materials,
//            cyan, magenta, amber, white, red, period, duration, startAt, nightMin.
//
// update() allocates nothing: no object/array literals, no closures, no strings; scalar state plus
// flat typed arrays only. Cost per frame is O(neon materials) while a show runs and O(1) at rest.

export const NIGHT_SHOW_TIMING = Object.freeze({
  period: 120,      // s between scheduled show starts
  duration: 28,     // s one show runs
  startAt: 8,       // s into each cycle the show starts
  nightMin: 0.3,    // nightF gate (strictly greater than)
  hitPeriod: 1.5,   // s per pulse wave; a pulse is exactly 0 for τ ≥ 1.2 s
  release: 1.4,     // s attack (start) / release (end and forced cut), ≤ 1.5 s budget
  maxGain: 0.9,     // hard cap of `base * (1 + gain)`
});

export const NIGHT_SHOW_PHASES = Object.freeze([
  Object.freeze({ key: 'cyan',    start: 0.00, end: 0.20 }),
  Object.freeze({ key: 'magenta', start: 0.20, end: 0.45 }),
  Object.freeze({ key: 'amber',   start: 0.45, end: 0.70, holoAccel: true }),
  Object.freeze({ key: 'white',   start: 0.70, end: 1.00, climax: true }),
]);

// Peak gain multiplier of one pulse hit, per palette group × phase (order: cyan, magenta, amber,
// white, red). 0.90 is the hard cap (NIGHT_SHOW_TIMING.maxGain).
export const NIGHT_SHOW_GAINS = Object.freeze({
  cyan:    Object.freeze([0.85, 0.18, 0.14, 0.55]),
  magenta: Object.freeze([0.12, 0.88, 0.22, 0.55]),
  amber:   Object.freeze([0.08, 0.10, 0.88, 0.55]),
  white:   Object.freeze([0.15, 0.15, 0.18, 0.90]),
  red:     Object.freeze([0.08, 0.12, 0.15, 0.50]),
});

const GROUP_KEYS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const GROUP_MAT = ['neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red'];
const PHASE_U = new Float64Array([0.00, 0.20, 0.45, 0.70, 1.00]);
// 1.5 s between hits per group, each group staggered 0.3 s → cyan→magenta→amber→white→red wave.
const GROUP_OFFSET = new Float64Array([0.00, 0.30, 0.60, 0.90, 1.20]);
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

// ── fixed 4 × 5 gain table in the update() access order ────────────────────────────────────────
const PULSE_AMP = new Float64Array(20);
for (let p = 0; p < 4; p++) {
  for (let g = 0; g < 5; g++) PULSE_AMP[p * 5 + g] = NIGHT_SHOW_GAINS[GROUP_KEYS[g]][p];
}

function smooth01(e0, e1, x) {
  let t = (x - e0) / (e1 - e0);
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  return t * t * (3 - 2 * t);
}

// One pulse hit: linear 90 ms attack, 0.38 s e-fold decay, hard-zero tail by 1.20 s.
function pulse(tau) {
  if (tau <= 0 || tau >= PULSE_TAIL1) return 0;
  const a = tau < PULSE_ATTACK ? tau / PULSE_ATTACK : 1;
  const d = tau <= PULSE_ATTACK ? 1 : Math.exp(-(tau - PULSE_ATTACK) / PULSE_DECAY);
  const w = 1 - smooth01(PULSE_TAIL0, PULSE_TAIL1, tau);
  return a * d * w;
}

export function createNightShow(opts = {}) {
  opts = opts || {};
  const period = Number.isFinite(opts.period) && opts.period > 0 ? opts.period : NIGHT_SHOW_TIMING.period;
  const duration = Number.isFinite(opts.duration) && opts.duration > 0 ? opts.duration : NIGHT_SHOW_TIMING.duration;
  const startAt = Number.isFinite(opts.startAt) ? opts.startAt : NIGHT_SHOW_TIMING.startAt;
  const nightMin = Number.isFinite(opts.nightMin) ? opts.nightMin : NIGHT_SHOW_TIMING.nightMin;

  const megacity = opts.megacity || null;
  const sky = opts.sky || null;
  const skyHolo = opts.skyHolo || null;
  const neonLife = opts.neonLife || null;
  const audio = opts.audio || null;
  const env = opts.env || null;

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
  let mode = 0;               // 1 = scheduled, 2 = manual trigger
  let manualStart = 0;
  let schedConsumed = NaN;    // cycle whose scheduled slot is used up (NaN = none)
  let peakCued = false;
  let release = 0;            // seconds left in the forced-cut release tail
  let cutLevel = 0;
  let cutPhase = 0;
  const cutGain = new Float64Array(5);
  const gainNow = new Float64Array(5);   // gains written by the current frame (for the cut snapshot)

  function fireCue(kind) {
    counts.cues++;
    if (kind === 'start') counts.cuesStart++;
    else if (kind === 'peak') counts.cuesPeak++;
    else counts.cuesEnd++;
    if (audio && typeof audio.showCue === 'function') {
      try { audio.showCue(kind); } catch (e) { /* audio is optional; never break the frame */ }
    }
  }

  function driveHolo(levelV, phaseV, on) {
    if (!skyHolo) return;
    if (typeof skyHolo.setShow === 'function') {
      try { skyHolo.setShow(levelV, phaseV); } catch (e) { /* optional */ }
    } else {
      applyHoloFallback(levelV, on);
    }
  }

  function driveLife(levelV, phaseV) {
    if (neonLife && typeof neonLife.setShow === 'function') {
      try { neonLife.setShow(levelV, phaseV); } catch (e) { /* optional */ }
    }
  }

  function restoreMaterials() {
    for (let i = 0; i < matCount; i++) matObj[i].emissiveIntensity = matRaw[i];
  }

  function writeEnv(levelV) {
    if (!env) return;
    try { env.show = levelV; } catch (e) { /* frozen env is tolerated */ }
  }

  // Back to rest: exact baselines, every driven uniform zeroed, materials untouched from now on.
  // setShow(0, 0) is the documented "show finished" call for neon_life v3 and sky_holo v2
  // (both clear their show phase on level 0; passing 0 as well keeps R8-style stubs happy too).
  function finishShow() {
    restoreMaterials();
    if (skyShowU) skyShowU.value = 0;
    driveHolo(0, 0, false);
    driveLife(0, 0);
    writeEnv(0);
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
    fireCue('end');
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
    driveHolo(lvl, cutPhase, true);
    driveLife(lvl, cutPhase);
    writeEnv(lvl);
  }

  function applyShow(tt) {
    const u = tt / duration;
    const p = u < 0.20 ? 0 : u < 0.45 ? 1 : u < 0.70 ? 2 : 3;
    if (p === 3 && !peakCued) { peakCued = true; fireCue('peak'); }
    const tp = tt - PHASE_U[p] * duration;
    const envIn = smooth01(0, ATTACK_TIME, tt);
    const envOut = 1 - smooth01(duration - RELEASE_TIME, duration, tt);
    const env = envIn * envOut;

    // ── 1. per-colour pulse gains (fixed 1.5 s grid, 0.3 s colour stagger, stage amp crossfade) ─
    let pk = 0;
    const aBlend = p > 0 ? smooth01(0, AMP_BLEND, tp) : 1;
    for (let g = 0; g < 5; g++) {
      const off = GROUP_OFFSET[g];
      let hit = 0;
      const lc = tt - off;
      if (lc >= 0) {
        const tau = lc - Math.floor(lc / HIT_PERIOD) * HIT_PERIOD;
        hit = pulse(tau);
      }
      let amp = PULSE_AMP[p * 5 + g];
      if (aBlend < 1) {
        const prevAmp = PULSE_AMP[(p - 1) * 5 + g];
        amp = prevAmp + (amp - prevAmp) * aBlend;
      }
      let gain = amp * hit * env;
      if (gain > MAX_GAIN) gain = MAX_GAIN; else if (gain < 0) gain = 0;
      gainNow[g] = gain;
      if (gain > pk) pk = gain;
    }
    if (pk > counts.peakGain) counts.peakGain = pk;

    // ── 2. whole-show level (0..1): attack → stage ramp 0.55..1.0 → white climax → release ──────
    let sf = (u - PHASE_U[p]) / (PHASE_U[p + 1] - PHASE_U[p]);
    sf = sf < 0 ? 0 : sf > 1 ? 1 : sf;
    const sg = (p + sf) / 3.7;                 // saturates at u = 0.91 (t ≈ 25.5 s) → level 1.0
    const ramp = 0.55 + 0.45 * (sg < 1 ? sg : 1);
    const beat = 0.5 + 0.5 * Math.sin(TAU * tt / HIT_PERIOD - 0.6);
    let lvl = env * ramp * (0.86 + 0.14 * beat);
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
    driveHolo(lvl, phOut, true);
    driveLife(lvl, phOut);
    writeEnv(lvl);

    phase = p;
    level = lvl;
    t = tt;
    counts.active = 1;
    counts.phase = p;
    counts.level = lvl;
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

    if (active) {
      let tt;
      if (mode === 1) tt = tSched; else tt = now - manualStart;
      // a manual show running through a scheduled slot consumes that slot
      if (mode === 2 && cyc !== schedConsumed && tSched >= 0 && tSched < duration) schedConsumed = cyc;
      if (!enabled || nf <= nightMin) { beginRelease(); return; }
      if (tt >= duration) {
        if (!peakCued) { peakCued = true; fireCue('peak'); }
        fireCue('end');
        counts.completed++;
        finishShow();
        return;
      }
      applyShow(tt);
      return;
    }

    if (release > 0) { advanceRelease(step); return; }

    if (enabled && nf > nightMin) {
      if (pending) {
        pending = false;
        active = true; mode = 2; manualStart = now; t = 0; phase = 0; level = 0;
        peakCued = false;
        counts.shows++; counts.triggered++;
        counts.active = 1; counts.phase = 0;
        fireCue('start');
        applyShow(0);
        return;
      }
      if (cyc !== schedConsumed && tSched >= 0 && tSched < duration) {
        schedConsumed = cyc;
        active = true; mode = 1; t = tSched; phase = 0;
        peakCued = false;
        counts.shows++; counts.scheduled++;
        fireCue('start');
        applyShow(tSched);
        return;
      }
    } else {
      pending = false;
    }
  }

  function trigger() {
    if (!enabled || active || release > 0) return false;
    if (hasClock && lastNightF > nightMin) {
      pending = false;
      active = true; mode = 2; manualStart = clock; t = 0; phase = 0; level = 0;
      peakCued = false;
      counts.shows++; counts.triggered++;
      counts.active = 1; counts.phase = 0;
      fireCue('start');
      return true;
    }
    pending = true;
    return true;
  }

  function setEnabled(v) {
    const on = !!v;
    if (on === enabled) return enabled;
    enabled = on;
    counts.enabled = on ? 1 : 0;
    if (!on) {
      pending = false;
      if (active) beginRelease();
    }
    return enabled;
  }

  function dispose() {
    enabled = false;
    pending = false;
    active = false;
    release = 0;
    restoreMaterials();
    if (skyShowU) skyShowU.value = 0;
    driveHolo(0, 0, false);
    driveLife(0, 0);
    writeEnv(0);
    for (let g = 0; g < 5; g++) { gainNow[g] = 0; cutGain[g] = 0; }
    phase = -1; level = 0; t = 0;
    counts.enabled = 0; counts.active = 0; counts.phase = -1; counts.level = 0;
  }

  return {
    update, trigger, setEnabled, dispose, groups,
    get state() { return { active, phase, level, t, cycle }; },
    counts,
    timing: Object.freeze({
      period, duration, startAt, nightMin,
      hitPeriod: HIT_PERIOD, release: RELEASE_TIME, maxGain: MAX_GAIN,
    }),
  };
}

export default createNightShow;
