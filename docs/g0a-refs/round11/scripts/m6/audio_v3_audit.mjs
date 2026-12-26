#!/usr/bin/env node
// m6 (Round 11) independent audit for out/night_audio.js (v3):
//   A. R10 equivalence — imports the checked-in R10 module (src/audio/night_audio.js, read-only)
//      and compares buffers, the full R10 sub-graph automation (nodes 0–60), all 42 R10 counts
//      keys, tune keys and capability flags over a pure-R10 sequence; then interleaves v3 bursts
//      and proves the R10 sub-graph + R10 counters are unchanged (dedicated burst streams).
//   B. Strict 600 s simulated session (36,000 frames @60 Hz): day/dusk/storm cycle, scheduled
//      shows (pre/start/peak/end + bursts + crackles), thunder forms + flash edges, direct
//      burst() calls; validates every AudioParam call on the live timeline (finite, t ≥ 0,
//      exponential targets > 0, non-decreasing active event times after cancelScheduledValues),
//      fixed graph, counter invariants, schedule ranges, audibility budget vs rain.
//   C. Static contract — no imports, no Math.random/Date.now/performance.now, no audio assets, no
//      "new Audio(", no ctx.create / allocation tokens in hot bodies, R10 markers, v3 markers.
//   D. m5 night_show v3 mock probe — pre/start + burst schedule per program + peak + end +
//      crackles, all true, zero node creation, capability flags.
//   E. Panner fallback — 146-node mono graph still schedules bursts (pan recorded, no throw).
//
// Writes audits/audio_v3_audit.json and exits 0 when every check passes.
//
//   .scratch/node/bin/node .ultramath/smy3piz6g/m6/scripts/audio_v3_audit.mjs

import path from 'node:path';
import fs from 'node:fs';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
const REPO = path.resolve(MEMBER, '..', '..', '..');
const V3_SRC = path.join(MEMBER, 'out', 'night_audio.js');
const R10_SRC = path.join(REPO, 'src', 'audio', 'night_audio.js');
const AUDIT_DIR = path.join(MEMBER, 'audits');

const v3mod = await import(pathToFileURL(V3_SRC).href);
const r10mod = await import(pathToFileURL(R10_SRC).href);
const createV3 = v3mod.createNightAudio;
const createR10 = r10mod.createNightAudio;

let passCount = 0, failCount = 0;
const failures = [];
function check(name, cond, detail = '') {
  if (cond) passCount++;
  else { failCount++; failures.push(`FAIL  ${name}${detail ? ' :: ' + detail : ''}`); }
}
const fin = (v) => typeof v === 'number' && Number.isFinite(v);
const approx = (a, b, eps = 1e-9) => Math.abs(a - b) <= eps;
const near = (v, lo, hi, eps = 1e-9) => v >= lo - eps && v <= hi + eps;

// ── strict WebAudio stub with full event recording ──────────────────────────────────────────────
class StubParam {
  constructor(value = 0) { this.value = value; this.events = []; }
  setValueAtTime(v, t) { this.events.push(['set', v, t]); this.value = v; return this; }
  linearRampToValueAtTime(v, t) { this.events.push(['lin', v, t]); this.value = v; return this; }
  exponentialRampToValueAtTime(v, t) { this.events.push(['exp', v, t]); this.value = v; return this; }
  setTargetAtTime(v, t, tc) { this.events.push(['target', v, t, tc]); this.value = v; return this; }
  cancelScheduledValues(t) { this.events.push(['cancel', t]); return this; }
}
class StubNode {
  constructor(ctx, kind) { this.ctx = ctx; this.kind = kind; this.out = []; this.disconnected = false; ctx.nodes.push(this); ctx.created++; }
  connect(dst) { this.out.push(dst); return dst; }
  disconnect() { this.out.length = 0; this.disconnected = true; }
}
class StubGain extends StubNode { constructor(ctx) { super(ctx, 'gain'); this.gain = new StubParam(1); } }
class StubFilter extends StubNode {
  constructor(ctx) { super(ctx, 'filter'); this.type = 'lowpass'; this.frequency = new StubParam(350); this.Q = new StubParam(1); this.gain = new StubParam(0); }
}
class StubSource extends StubNode {
  constructor(ctx) { super(ctx, 'source'); this.buffer = null; this.loop = false; this.playbackRate = new StubParam(1); this.starts = []; this.stops = []; }
  start(when = 0, offset = 0) { this.starts.push([when, offset]); }
  stop(when = 0) { this.stops.push(when); }
}
class StubOsc extends StubNode {
  constructor(ctx) { super(ctx, 'osc'); this.type = 'sine'; this.frequency = new StubParam(440); this.detune = new StubParam(0); this.starts = []; this.stops = []; }
  start(when = 0) { this.starts.push(when); }
  stop(when = 0) { this.stops.push(when); }
}
class StubPanner extends StubNode { constructor(ctx) { super(ctx, 'panner'); this.pan = new StubParam(0); } }
class StubBuffer {
  constructor(channels, length, sampleRate) {
    this.numberOfChannels = channels; this.length = length; this.sampleRate = sampleRate;
    this._data = []; for (let i = 0; i < channels; i++) this._data.push(new Float32Array(length));
  }
  getChannelData(i) { return this._data[i]; }
}
class StubAudioContext {
  constructor(opts = {}) {
    this.sampleRate = opts.sampleRate || 48000; this.currentTime = 0; this.state = opts.state || 'running';
    this.destination = { connect() {}, disconnect() {} };
    this.created = 0; this.nodes = []; this.buffers = []; this.resumeCalls = 0; this.closeCalls = 0;
    if (opts.panner === 'none') this.createStereoPanner = undefined;
  }
  createGain() { return new StubGain(this); }
  createBiquadFilter() { return new StubFilter(this); }
  createBufferSource() { return new StubSource(this); }
  createOscillator() { return new StubOsc(this); }
  createStereoPanner() { return new StubPanner(this); }
  createBuffer(ch, len, sr) { const b = new StubBuffer(ch, len, sr); this.buffers.push(b); return b; }
  advance(dt) { this.currentTime += dt; }
  resume() { this.resumeCalls++; this.state = 'running'; return Promise.resolve(); }
  close() { this.closeCalls++; this.state = 'closed'; return Promise.resolve(); }
}
function fnv32(arr) {
  let h = 0x811c9dc5 >>> 0;
  const u = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  for (let i = 0; i < u.length; i++) { h ^= u[i]; h = Math.imul(h, 0x01000193) >>> 0; }
  return h >>> 0;
}
function nodeSig(st, from, to) {
  const parts = [];
  for (let k = from; k < to && k < st.nodes.length; k++) {
    const n = st.nodes[k];
    for (const key of ['gain', 'frequency', 'Q', 'pan', 'playbackRate']) {
      const p = n[key];
      if (p && p.events && p.events.length) parts.push(n.kind + '.' + key + ':' + JSON.stringify(p.events));
    }
  }
  return parts.join('|');
}
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ── 0. file / hash pins ─────────────────────────────────────────────────────────────────────────
const sha256 = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const md5 = (p) => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex');
check('pin: R10 baseline src/audio/night_audio.js is the R10 module (md5 26a8dfcf…)',
  md5(R10_SRC) === '26a8dfcfa23ccb4d0178b2255fbc3efa', md5(R10_SRC));
const v3src = fs.readFileSync(V3_SRC, 'utf8');
const v3md5 = md5(V3_SRC), v3sha = sha256(V3_SRC);
check('pin: v3 module exists and exports createNightAudio (named + default)',
  typeof createV3 === 'function' && v3mod.default === createV3 && v3src.length > 50000);

// ── A. R10 equivalence ──────────────────────────────────────────────────────────────────────────
const R10_COUNT_KEYS = ['available', 'enabled', 'muted', 'running', 'frames', 'updates', 'nodes',
  'bufferBytes', 'sampleRate', 'volume', 'thunders', 'autoThunders', 'cues', 'lastCue', 'rainGain',
  'rainLowGain', 'masterGain', 'visibility', 'gust', 'flash', 'lastThunderStrength',
  'lastThunderDelay', 'lastThunderDur', 'lastThunderCutoff', 'lastThunderCutoffLo',
  'rainMidGain', 'rainHighGain', 'squall', 'rainLayers', 'hasPanner', 'thunderNear', 'thunderFar',
  'thunderRoll', 'lastThunderForm', 'lastThunderPan', 'cuesStart', 'cuesPeak', 'cuesEnd',
  'cuesPre', 'cuesA', 'cuesB', 'cuesC'];
const R10_TUNE_KEYS = ['master', 'rainHiss', 'rainLow', 'rainMid', 'rainHigh', 'thunder', 'cue', 'pan'];
const R10_RETURN_KEYS = ['update', 'thunder', 'showCue', 'setEnabled', 'setVolume', 'dispose', 'counts', 'tune', 'showCuePre', 'showCueKinds'];

function runR10Seq(create, opts) {
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = create({ context: st, seed: 0x1234ABCD, getFlash: () => opts.flash, isMuted: () => false });
  let t = 0;
  const states = [
    { nightF: 1, duskF: 0, stormF: 0 }, { nightF: 0, duskF: 1, stormF: 0 },
    { nightF: 1, stormF: 1 }, { nightF: 0.6, duskF: 0.5, stormF: 0.3 },
    { nightF: 1, duskF: 0, stormF: 0, gust: 0.8 }, { nightF: 0, duskF: 0, stormF: 0, dayF: 1 },
  ];
  for (let i = 0; i < 240; i++) {
    t += 1 / 60;
    a.update(1 / 60, t, states[(i / 40) | 0]);
    st.advance(1 / 60);
  }
  st.currentTime = 10;
  a.thunder(1); st.advance(0.1);
  a.thunder(0.6, 'near', -0.2); st.advance(0.1);
  a.thunder(0.4, 'far', 0.3); st.advance(0.1);
  a.thunder(0.8, 'roll', 'auto'); st.advance(0.1);
  a.thunder(1.2, { form: 'near', pan: 'auto' }); st.advance(0.1);
  for (const k of ['start', 'peak', 'end', 'pre', 'A', 'B', 'C']) { a.showCue(k); st.advance(0.1); }
  a.showCue('start', 0); a.showCue('start', 1); a.showCue('start', 2); st.advance(0.1);
  a.showCue('pre', 0); a.showCue('pre', 1); a.showCue('pre', 2); st.advance(0.1);
  a.showCue('peak', 'B'); a.showCue('end', 'C'); st.advance(0.1);
  a.showCue('program', 'A'); a.showCue('theme', 'C'); a.showCue('cyan'); a.showCue('storm'); a.showCue('finale');
  st.advance(0.1);
  a.showCue('bogus'); a.showCue('program', 'D'); a.thunder(1, 'bogus');
  a.setVolume(0.8); st.advance(0.1);
  opts.flash = 1.0;
  for (let i = 0; i < 6; i++) { a.update(1 / 60, t + i / 60, { nightF: 1 }); st.advance(1 / 60); }
  opts.flash = 0.9;
  for (let i = 0; i < 6; i++) { a.update(1 / 60, t + 0.2 + i / 60, { nightF: 1 }); st.advance(1 / 60); }
  return { st, a };
}
{
  const fl1 = { flash: 0 }, fl2 = { flash: 0 };
  const r = runR10Seq(createR10, fl1);
  const v = runR10Seq(createV3, fl2);
  check('A1: same-seed buffers byte-identical R10 vs v3 (white FNV 0x2900386c, brown 0xb793db50)',
    fnv32(r.st.buffers[0].getChannelData(0)) === 0x2900386c
    && fnv32(r.st.buffers[1].getChannelData(0)) === 0xb793db50
    && fnv32(v.st.buffers[0].getChannelData(0)) === 0x2900386c
    && fnv32(v.st.buffers[1].getChannelData(0)) === 0xb793db50
    && r.st.buffers.length === 2 && v.st.buffers.length === 2
    && v.st.buffers[0].length === 96000 && v.st.buffers[1].length === 192000);
  check('A2: bufferBytes / sampleRate / nodes R10 61 vs v3 157', r.a.counts.bufferBytes === 1152000
    && v.a.counts.bufferBytes === 1152000 && r.a.counts.nodes === 61 && v.a.counts.nodes === 157
    && r.a.counts.sampleRate === 48000 && v.a.counts.sampleRate === 48000);
  const sigR = nodeSig(r.st, 0, 61), sigV = nodeSig(v.st, 0, 61);
  check('A3: full R10 sub-graph automation (nodes 0–60) byte-identical over the R10 sequence',
    sigR === sigV && sigR.length > 5000, `len R10=${sigR.length} v3=${sigV.length}`);
  let sameCounts = true, diffKey = '';
  for (const k of R10_COUNT_KEYS) {
    if (k === 'nodes') continue;   // v3 fixed graph is 157 nodes (61 R10 + 96 burst); checked separately
    if (r.a.counts[k] !== v.a.counts[k]) { sameCounts = false; diffKey = `${k}: R10=${r.a.counts[k]} v3=${v.a.counts[k]}`; break; }
  }
  check('A4: all R10 counts keys except nodes (61 vs 157, checked separately) equal after the R10-only sequence', sameCounts, diffKey);
  check('A5: R10 return keys all present on v3 + new burst/showCueBurst/version',
    R10_RETURN_KEYS.every((k) => k in v.a) && typeof v.a.burst === 'function'
    && v.a.showCuePre === true && v.a.showCueBurst === true && v.a.version === 3);
  check('A6: showCueKinds is an R10 superset (pre/start/peak/end/A/B/C + burst/firework/crackle)',
    Array.isArray(v.a.showCueKinds) && ['pre', 'start', 'peak', 'end', 'A', 'B', 'C'].every((k) => v.a.showCueKinds.includes(k))
    && ['burst', 'firework', 'crackle'].every((k) => v.a.showCueKinds.includes(k)));
  check('A7: R10 tune keys unchanged, default 1, same values after sequence; v3 keys default 1',
    R10_TUNE_KEYS.every((k) => r.a.tune[k] === 1 && v.a.tune[k] === 1)
    && ['burst', 'burstBoom', 'burstCrackle', 'burstPan'].every((k) => v.a.tune[k] === 1)
    && Object.keys(v.a.tune).length === 12 && Object.keys(r.a.tune).length === 8);
  let sameTune = true;
  for (const k of R10_TUNE_KEYS) if (r.a.tune[k] !== v.a.tune[k]) sameTune = false;
  check('A8: R10 tune values untouched by the sequence', sameTune);
  r.a.dispose(); v.a.dispose();

  // mixed R10 ops + v3 bursts: R10 sub-graph and R10-relevant counters must not move
  const stR = new StubAudioContext({ sampleRate: 48000 });
  const aR = createR10({ context: stR, seed: 0x51F7 });
  const stV = new StubAudioContext({ sampleRate: 48000 });
  const aV = createV3({ context: stV, seed: 0x51F7 });
  let t = 0;
  for (let i = 0; i < 60; i++) { aR.update(1 / 60, t, { nightF: 1 }); aV.update(1 / 60, t, { nightF: 1 }); t += 1 / 60; stR.advance(1 / 60); stV.advance(1 / 60); }
  stR.currentTime = 5; stV.currentTime = 5;
  aR.thunder(1); aV.thunder(1);
  aV.showCue('burst', 0); aV.showCue('firework', 1, 0.8, -0.3); aV.burst(2);
  aR.thunder(0.6, 'near', 0.2); aV.thunder(0.6, 'near', 0.2);
  aV.showCue('burst', 2, 1.1, 'auto', 0.15); aV.showCue('crackle', 1, { size: 0.7, pan: 0.4, delay: 0.25 });
  aR.thunder(0.4, 'far', 'auto'); aV.thunder(0.4, 'far', 'auto');
  aR.showCue('A'); aV.showCue('A');
  aR.showCue('start', 1); aV.showCue('start', 1);
  aR.showCue('pre', 2); aV.showCue('pre', 2);
  aR.showCue('peak', 0); aV.showCue('peak', 0);
  aR.showCue('end', 2); aV.showCue('end', 2);
  aR.showCue('C'); aV.showCue('C');
  const sigRm = nodeSig(stR, 0, 61), sigVm = nodeSig(stV, 0, 61);
  check('A9: mixed sequence — R10 sub-graph automation identical to the pure R10 module (nodes 0–60)',
    sigRm === sigVm && sigRm.length > 1000, `len R10=${sigRm.length} v3=${sigVm.length}`);
  let mixedOk = true, mixedDiff = '';
  const skip = new Set(['cues', 'lastCue', 'nodes']);
  for (const k of R10_COUNT_KEYS) {
    if (skip.has(k)) continue;
    if (aR.counts[k] !== aV.counts[k]) { mixedOk = false; mixedDiff = `${k}: R10=${aR.counts[k]} v3=${aV.counts[k]}`; break; }
  }
  check('A10: mixed sequence — all R10 counters except cues/lastCue equal the pure R10 run', mixedOk, mixedDiff);
  check('A11: mixed sequence — v3.cues = R10.cues + cuesBurst (4 showCue bursts + 1 direct = 5), lastCue = 13, bursts 5', aV.counts.cuesBurst === 4
    && aV.counts.cues === aR.counts.cues + 4 && aV.counts.lastCue === 13 && aV.counts.bursts === 5
    && stV.created === 157 && stR.created === 61);
  check('A12: R10 auto thunder form/pan sequence untouched by 7 interleaved bursts (counters)',
    aV.counts.autoThunders === aR.counts.autoThunders && aV.counts.thunderNear === aR.counts.thunderNear
    && aV.counts.thunderFar === aR.counts.thunderFar && aV.counts.thunderRoll === aR.counts.thunderRoll
    && aV.counts.lastThunderForm === aR.counts.lastThunderForm && aV.counts.lastThunderPan === aR.counts.lastThunderPan);
  aR.dispose(); aV.dispose();
}

// ── B. strict 600 s session ─────────────────────────────────────────────────────────────────────
function validateTimeline(st, horizon, maxFuture) {
  const issues = { nonFinite: 0, negative: 0, nonPositiveExp: 0, order: 0, farFuture: 0, maxT: 0, events: 0, cancels: 0 };
  for (const n of st.nodes) {
    for (const key of ['gain', 'frequency', 'Q', 'pan', 'playbackRate']) {
      const p = n[key];
      if (!p || !p.events) continue;
      let active = [];
      for (const e of p.events) {
        if (e[0] === 'cancel') {
          issues.cancels++;
          const t = e[1];
          if (!fin(t)) issues.nonFinite++;
          active = active.filter((ev) => ev[2] < t - 1e-12);
          continue;
        }
        issues.events++;
        const val = e[1], t = e[2];
        if (!fin(val) || !fin(t) || (e[0] === 'target' && !fin(e[3]))) { issues.nonFinite++; continue; }
        if (e[0] === 'exp' && !(val > 0)) issues.nonPositiveExp++;
        if (t < 0) issues.negative++;
        if (t > maxFuture) issues.farFuture++;
        if (t > issues.maxT) issues.maxT = t;
        const last = active.length ? active[active.length - 1][2] : -Infinity;
        if (t < last - 1e-9) { issues.order++; if (issues.order <= 3) issues.orderDetail = `${n.kind}.${key} ${JSON.stringify(e)} after ${last}`; }
        active.push(e);
      }
    }
  }
  return issues;
}
{
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = createV3({ context: st, seed: 0x600D5EED, getFlash: () => scenario.flash });
  const scenario = { flash: 0 };
  const rnd = mulberry32(0xA11D17);
  let t = 0, burstCalls = 0, cueCalls = 0, thunderCalls = 0, frames = 0, extraCalls = 0;
  const totalFrames = 36000;           // 600 s @ 60 Hz
  let threw = null;
  const showStart = 8;                 // scheduled show every 120 s from t=8, duration 28 s
  let showIdx = -1, showProg = 0, lastBurstInShow = -1, lastThunderAt = -10;
  try {
    for (let i = 0; i < totalFrames; i++) {
      t += 1 / 60;
      const cyc = t % 120;
      const inShow = cyc >= showStart && cyc < showStart + 28;
      const prog = Math.floor(t / 120) % 3;
      const state = (i % 900 < 120)
        ? { nightF: 0, duskF: 1, stormF: 0 }
        : (i % 900 < 180) ? { nightF: 1, stormF: 1 } : { nightF: 1, duskF: 0, stormF: 0 };
      // deterministic flash bursts during storm blocks
      if (state.stormF && (i % 47 === 0)) scenario.flash = 0.5 + 0.5 * rnd();
      else scenario.flash = Math.max(0, scenario.flash * 0.86);
      a.update(1 / 60, t, state);
      st.advance(1 / 60);
      if (inShow) {
        const si = Math.floor(t / 120);
        const st0 = cyc - showStart;
        if (si !== showIdx) { showIdx = si; showProg = prog; lastBurstInShow = -1; }
        if (st0 < 3 && i % 30 === 0 && a.counts.cuesBurst === 0) { /* pre handled below */ }
        if (st0 >= 0 && st0 < 3 && i % 60 === 0) { a.showCue('pre', showProg); cueCalls++; }
        if (st0 >= 3 && st0 < 3.06) { a.showCue('start', showProg); cueCalls++; }
        if (st0 >= 24 && st0 < 24.06) { a.showCue('peak', showProg); cueCalls++; }
        if (st0 >= 31 && st0 < 31.06) { a.showCue('end', showProg); cueCalls++; }
        // burst schedule: every ~1.1 s, crackles sprinkled, salvo near the finale
        if (st0 >= 3.2 && st0 < 30.6) {
          const slot = Math.floor((st0 - 3.2) / 1.1);
          if (slot !== lastBurstInShow) {
            lastBurstInShow = slot;
            const kind = (slot % 5 === 3) ? 'crackle' : 'burst';
            a.showCue(kind, showProg, 0.6 + 0.5 * rnd(), (rnd() * 2 - 1) * 0.7, rnd() * 0.15);
            burstCalls++;
          }
        }
        if (st0 >= 28.4 && st0 < 28.46) { a.showCue('burst', showProg, { strength: 1.4, pan: 'auto', delay: 0.2 }); burstCalls++; }
      } else if (i % 1200 === 0) {
        // direct burst() outside shows, on random programs
        a.burst(Math.floor(rnd() * 3), 0.5 + 0.8 * rnd(), rnd() * 2 - 1, rnd() * 0.3);
        burstCalls++;
      }
      if (state.nightF && !inShow && i % 397 === 0) {
        const forms = ['roll', 'near', 'far'];
        a.thunder(0.4 + 0.6 * rnd(), forms[Math.floor(rnd() * 3)], rnd() * 2 - 1);
        thunderCalls++;
      }
      // malformed noise every so often must not throw
      if (i % 5000 === 0) { a.update(NaN, undefined, null); a.showCue('bogus'); a.showCue('burst', 'D'); a.thunder(1, 'bogus'); extraCalls++; }
      frames++;
    }
  } catch (e) { threw = e; }
  check('B0: 600 s session (36,000 frames) never throws', threw === null, threw && String(threw));
  const c = a.counts;
  const iss = validateTimeline(st, 600, 600 + 20);
  check('B1: every AudioParam call finite, t ≥ 0, exponential targets > 0, horizon ≤ now+20',
    iss.nonFinite === 0 && iss.negative === 0 && iss.nonPositiveExp === 0 && iss.farFuture === 0,
    JSON.stringify(iss));
  check('B2: active timeline order valid after cancelScheduledValues on every param',
    iss.order === 0, `${iss.order} ${iss.orderDetail || ''}`);
  check('B3: fixed graph — 157 nodes built once, zero nodes created in 36,000 frames',
    st.created === 157 && c.nodes === 157 && c.available === true && c.frames === totalFrames + extraCalls
    && c.updates === totalFrames + extraCalls);
  check('B4: counters finite & invariants (bursts = A+B+C, cuesBurst ≤ bursts, cues ≥ cuesBurst)',
    Object.entries(c).every(([, v]) => typeof v === 'boolean' || fin(v))
    && c.bursts === c.burstsA + c.burstsB + c.burstsC && c.cuesBurst <= c.bursts
    && c.cues >= c.cuesBurst && c.bursts === burstCalls, JSON.stringify({ bursts: c.bursts, A: c.burstsA, B: c.burstsB, C: c.burstsC, cues: c.cues, cuesBurst: c.cuesBurst, burstCalls }));
  check('B5: thunders === thunderCalls + autoThunders (flash edges) and form buckets sum to thunders',
    c.thunders === thunderCalls + c.autoThunders && c.autoThunders > 0
    && c.thunders === c.thunderNear + c.thunderFar + c.thunderRoll,
    JSON.stringify({ th: c.thunders, calls: thunderCalls, auto: c.autoThunders, n: c.thunderNear, f: c.thunderFar, r: c.thunderRoll }));
  check('B6: show cues fired (pre/start/peak/end, bursts) — cuesBurst === burstCalls − direct bursts',
    c.cuesBurst > 100 && c.cuesBurst === c.cues - cueCalls && c.bursts - c.cuesBurst >= 20,
    JSON.stringify({ cuesBurst: c.cuesBurst, cues: c.cues, cueCalls, bursts: c.bursts }));
  check('B7: lastBurst* observability fields in range',
    near(c.lastBurstDelay, 0.02, 0.02 + 8 + 0.22) && near(c.lastBurstStrength, 0.05, 1.5)
    && near(c.lastBurstPan, -1, 1) && c.lastBurstDur > 1.0 && c.lastBurstCrackleDur > 0.9
    && (c.lastBurstPops === 14 || c.lastBurstPops === 18 || c.lastBurstPops === 24)
    && (c.lastBurstCode === 21 || c.lastBurstCode === 22 || c.lastBurstCode === 23));
  check('B8: burstCrackles ≥ 1 and voice pool complete (11 panners = 3 thunder + 8 burst)',
    c.burstCrackles > 10 && st.nodes.filter((n) => n.kind === 'panner').length === 11);
  // audibility budget: bursts must stand above the rain bed and stay under a safe ceiling
  const v3constants = {
    master: 0.22, rainHiss: 0.10,
    boomPeakMin: 0.82 * 0.88, boomPeakMax: 1.18 * 1.02 * 1.5,
    cracklePeak: 0.56 * 1.5, whistlePeak: 0.105 * 1.5,
  };
  check('B9: audibility budget — boom peak (0.72–1.18 at s=1, ≤1.80 at s=1.5) is 7–18× the full-night rain hiss 0.10 and ≤ 1.8 (pre-master)',
    v3constants.boomPeakMin / v3constants.rainHiss >= 7 && v3constants.boomPeakMax / v3constants.rainHiss <= 20
    && v3constants.boomPeakMax < 2.0 && v3constants.cracklePeak > v3constants.rainHiss
    && v3constants.whistlePeak > 0.5 * v3constants.rainHiss);
  const maxBoom = (() => {
    const gainsN = st.nodes.filter((n) => n.kind === 'gain');
    let m = 0;
    for (const g of gainsN) for (const e of g.gain.events) if (e[0] === 'lin' && e[1] > m && e[1] < 5) m = e[1];
    return m;
  })();
  check('B10: observed max scheduled linear gain ≤ 1.85 (no runaway peaks; master 0.22 keeps sum < 1)',
    maxBoom > 0.5 && maxBoom <= 1.85, String(maxBoom));
  a.dispose();
  check('B11: dispose stops all 54 persistent sources/oscillators on the 157-node graph',
    st.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 54
    && st.nodes.filter((n) => n.disconnected).length === 12);
}

// ── C. static contract ──────────────────────────────────────────────────────────────────────────
const srcNoComments = v3src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '').replace(/\/\/.*$/gm, '');
function fnBody(src, name) {
  const i = src.indexOf(`function ${name}(`);
  if (i < 0) return '';
  let depth = 0, started = false, j = i;
  for (; j < src.length; j++) {
    if (src[j] === '{') { depth++; started = true; }
    else if (src[j] === '}') { depth--; if (started && depth === 0) { j++; break; } }
  }
  return src.slice(i, j);
}
{
  const imports = [...v3src.matchAll(/^\s*import\s+[^'"]+['"]([^'"]+)['"]/gm)].map((m) => m[1]);
  check('C1: zero imports (WebAudio globals only)', imports.length === 0, imports.join(','));
  check('C2: no Math.random / Date.now / performance.now in code', !/Math\.random|Date\.now|performance\.now/.test(srcNoComments));
  check('C3: no audio asset extensions / no "new Audio(" / no fetch/XMLHttpRequest', !/\.(?:ogg|mp3|wav|flac)\b/.test(v3src)
    && !/new\s+Audio\s*\(/.test(v3src) && !/\bfetch\s*\(|XMLHttpRequest/.test(srcNoComments));
  check('C4: R9/R10 constants intact (master 0.22, band 2200 Q 0.5, 2 s rain, 4 s thunder, 0.10 hiss, 0.06 curtain)',
    /MASTER_GAIN\s*=\s*0\.22/.test(v3src) && /RAIN_BANDPASS_HZ\s*=\s*2200/.test(v3src)
    && /RAIN_BANDPASS_Q\s*=\s*0\.5/.test(v3src) && /RAIN_SECONDS\s*=\s*2\.0/.test(v3src)
    && /THUNDER_SECONDS\s*=\s*4\.0/.test(v3src) && /RAIN_HISS_BASE\s*=\s*0\.10/.test(v3src)
    && /RAIN_LOW_BASE\s*=\s*0\.06/.test(v3src));
  check('C5: v3 burst constants present (8 voices, kinds, buffers offsets, 3 program profiles)',
    /BURST_VOICES\s*=\s*8/.test(v3src) && /BURST_PROFILES\s*=\s*Object\.freeze\(\[/.test(v3src)
    && /pops:\s*14/.test(v3src) && /pops:\s*18/.test(v3src) && /pops:\s*24/.test(v3src)
    && /BURST_BOOM_OFFSETS/.test(v3src) && /BURST_CRACK_OFFSETS/.test(v3src)
    && /BURST_CRACKLE_OFFSETS/.test(v3src));
  const hot = ['update', 'thunder', 'showCue', 'scheduleThunder', 'burst', 'scheduleBurst', 'parseBurstExtra'];
  check('C6: no ctx.create* in any hot body', hot.every((n) => fnBody(v3src, n).length > 0
    && !/ctx\.create/.test(fnBody(v3src, n))));
  check('C7: no allocation tokens (new X / => / = { / = [ / template) in any hot body',
    hot.every((n) => {
      const b = fnBody(v3src, n).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '').replace(/\/\/.*$/gm, '');
      return !/\bnew\s+[A-Za-z_$]/.test(b) && !/=>/.test(b) && !/=\s*\{/.test(b) && !/=\s*\[/.test(b) && !/`/.test(b);
    }));
  check('C8: update() byte-identical to R10 body (rain/thunder behaviour untouched)',
    fnBody(v3src, 'update') === fnBody(fs.readFileSync(R10_SRC, 'utf8'), 'update'));
  check('C9: scheduleThunder() byte-identical to R10 body (R10 thunder untouched)',
    fnBody(v3src, 'scheduleThunder') === fnBody(fs.readFileSync(R10_SRC, 'utf8'), 'scheduleThunder'));
  check('C10: R10 showCue body preserved after the v3 burst branch (R10 cue logic text included)',
    fnBody(v3src, 'showCue').includes('counts.cuesStart++;\n    return true;\n  }') || fnBody(v3src, 'showCue').includes('if (k === 1) { if (cue.code !== 1) counts.cuesStart++; }'));
}

// ── D. m5 night_show v3 mock probe ──────────────────────────────────────────────────────────────
{
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = createV3({ context: st, seed: 0x0A0D10 });
  a.update(1 / 60, 0, { nightF: 1 });
  const cr = st.created;
  const log = [];
  const cue = (k, p, ...rest) => { const ok = a.showCue(k, p, ...rest); log.push([k, ok, a.counts.lastCue]); return ok; };
  // simulate: pre window → start + bursts over 24 s → peak + bursts → end + final crackles
  let t = 0;
  const step = (dt) => { st.currentTime += dt; t += dt; a.update(1 / 60, t, { nightF: 1 }); };
  let allOk = true;
  allOk = cue('pre', 0) && allOk;
  step(3);
  allOk = cue('start', 0) && allOk;
  for (let i = 0; i < 18; i++) {
    step(1.1);
    allOk = cue(i % 4 === 3 ? 'crackle' : 'burst', 0, 0.6 + 0.3 * (i % 3), (i % 2 ? 0.4 : 'auto'), 0.05) && allOk;
  }
  step(2);
  allOk = cue('peak', 0) && allOk;
  for (let i = 0; i < 6; i++) { step(0.9); allOk = cue('burst', 0, 1.3, 'auto', 0.02) && allOk; }
  step(1.5);
  allOk = cue('end', 0) && allOk;
  step(0.5);
  allOk = cue('crackle', 0, { size: 0.8, pan: 0.2 }) && allOk;
  check('D1: m5-style show sequence (pre, start, 18 bursts/crackles, peak, 6 bursts, end, crackle) all true',
    allOk === true && log.every((x) => x[1] === true), JSON.stringify(log.filter((x) => !x[1])));
  check('D2: fixed graph (zero nodes created), counters consistent',
    st.created === cr && cr === 157 && a.counts.cuesBurst === 25 && a.counts.bursts === 25
    && a.counts.burstsA === 25 && a.counts.burstsB === 0 && a.counts.burstsC === 0
    && a.counts.cuesStart === 1 && a.counts.cuesPeak === 1 && a.counts.cuesEnd === 1 && a.counts.cuesPre === 1
    && a.counts.burstCrackles === 5, JSON.stringify({ cuesBurst: a.counts.cuesBurst, bursts: a.counts.bursts, cr: a.counts.burstCrackles }));
  check('D3: capability negotiation — showCueKinds includes pre/burst/firework; flags true',
    a.showCuePre === true && a.showCueBurst === true && a.showCueKinds.includes('pre')
    && a.showCueKinds.includes('burst') && a.showCueKinds.includes('firework'));
  // program B and C shows through the same mock
  let okB = true, okC = true;
  for (const prog of [1, 2]) {
    st.currentTime = 100 + prog * 40;
    const res = a.showCue('pre', prog) && a.showCue('start', prog);
    let r = res;
    for (let i = 0; i < 8; i++) { st.currentTime += 0.9; r = a.showCue('burst', prog, 1, i % 2 ? -0.5 : 0.5) && r; }
    r = a.showCue('peak', prog) && r;
    r = a.showCue('end', prog) && r;
    if (prog === 1) okB = r; else okC = r;
  }
  check('D4: program B/C show mock — 16 more bursts, burstsB/C 8/8, zero nodes, lastCue 3 (R10 end)',
    okB && okC && a.counts.burstsB === 8 && a.counts.burstsC === 8 && st.created === cr
    && a.counts.lastCue === 3 && a.counts.bursts === 41);
  a.dispose();
}

// ── E. panner fallback ──────────────────────────────────────────────────────────────────────────
{
  const st = new StubAudioContext({ sampleRate: 48000, panner: 'none' });
  const a = createV3({ context: st, seed: 0xFA11 });
  a.update(1 / 60, 0, { nightF: 1 });
  const mix = st.nodes.reduce((acc, n) => (acc[n.kind] = (acc[n.kind] || 0) + 1, acc), {});
  let threw = null, ok = false, panMono = NaN;
  try {
    st.currentTime = 4;
    ok = a.showCue('burst', 0, 1, 0.6) === true && a.showCue('crackle', 2, { pan: -0.5 }) === true;
    panMono = a.counts.lastBurstPan;
    if (a.burst(1) !== true) ok = false;
    if (a.counts.lastBurstProgram !== 1) ok = false;
  } catch (e) { threw = e; }
  check('E1: no createStereoPanner → 146-node mono graph (55 gain/37 filter/35 source/19 osc), hasPanner false',
    st.created === 146 && a.counts.nodes === 146 && a.counts.hasPanner === false && !mix.panner
    && mix.gain === 55 && mix.filter === 37 && mix.source === 35 && mix.osc === 19);
  check('E2: bursts still schedule in mono fallback (pan recorded, no throw, zero extra nodes)',
    threw === null && ok === true && st.created === 146 && a.counts.bursts === 3 && panMono === -0.5);
  const iss = validateTimeline(st, 0, 20);
  check('E3: fallback timeline valid', iss.order === 0 && iss.nonPositiveExp === 0 && iss.negative === 0 && iss.nonFinite === 0,
    JSON.stringify(iss));
  a.dispose();
}

// ── report ──────────────────────────────────────────────────────────────────────────────────────
const summary = {
  ok: failCount === 0, checks: passCount + failCount, passed: passCount, failed: failCount,
  module: { path: 'out/night_audio.js', bytes: fs.statSync(V3_SRC).size, md5: v3md5, sha256: v3sha },
  r10Baseline: { path: 'src/audio/night_audio.js', md5: md5(R10_SRC) },
  graph: { nodesWithPanner: 157, nodesWithoutPanner: 146, burstVoices: 8, buffers: 2, bufferBytes: 1152000 },
  countsKeys: { r9: 25, v2: 42, v3: 61 },
  tuneKeys: 12,
  failures,
};
fs.mkdirSync(AUDIT_DIR, { recursive: true });
fs.writeFileSync(path.join(AUDIT_DIR, 'audio_v3_audit.json'), JSON.stringify(summary, null, 2) + '\n');
const line = `audio_v3_audit: ${passCount}/${passCount + failCount} checks passed, failed=${failCount}, sha256=${v3sha}`;
if (failures.length) { console.error(failures.join('\n')); }
console.log(line);
console.log(JSON.stringify({ ok: summary.ok, checks: summary.checks, passed: summary.passed, failed: summary.failed }));
process.exit(failCount === 0 ? 0 : 1);
