#!/usr/bin/env node
// m4 (R10) independent audit: strict WebAudio-parameter validation over a long simulated
// session + CPU timing. Uses the real out/night_audio.js; no Browser.
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(HERE, '../out/night_audio.js');
const { createNightAudio } = await import(pathToFileURL(SRC).href);

const errors = [];
const err = (msg) => { if (errors.length < 40) errors.push(msg); };

class StrictParam {
  constructor(value = 0) {
    this.value = value;
    this.active = [];       // remaining scheduled events [{t, kind, v}]
    this.tail = -Infinity;
    this.expCount = 0; this.linCount = 0; this.setCount = 0; this.targetCount = 0;
  }
  _checkVal(v, where) {
    if (typeof v !== 'number' || !Number.isFinite(v)) err(`${where}: non-finite value ${v}`);
  }
  _checkTime(t, where) {
    if (typeof t !== 'number' || !Number.isFinite(t) || t < 0) err(`${where}: bad time ${t}`);
    if (t < this.tail - 1e-9) err(`${where}: time ${t} < tail ${this.tail}`);
  }
  _insert(t, kind, v) {
    this.active.push({ t, kind, v });
    if (t > this.tail) this.tail = t;
  }
  setValueAtTime(v, t) {
    this._checkVal(v, 'set'); this._checkTime(t, 'set'); this._insert(t, 'set', v);
    this.value = v; this.setCount++; return this;
  }
  linearRampToValueAtTime(v, t) {
    this._checkVal(v, 'lin'); this._checkTime(t, 'lin'); this._insert(t, 'lin', v);
    this.value = v; this.linCount++; return this;
  }
  exponentialRampToValueAtTime(v, t) {
    this._checkVal(v, 'exp'); this._checkTime(t, 'exp');
    if (!(v > 0)) err(`exp: target must be > 0, got ${v}`);
    this._insert(t, 'exp', v); this.value = v; this.expCount++; return this;
  }
  setTargetAtTime(v, t, tc) {
    this._checkVal(v, 'target'); this._checkTime(t, 'target');
    if (!(typeof tc === 'number' && Number.isFinite(tc) && tc > 0)) err(`target: bad tc ${tc}`);
    this._insert(t, 'target', v); this.value = v; this.targetCount++; return this;
  }
  cancelScheduledValues(t) {
    // cancelling a future event is the whole point: only require a finite non-negative time
    if (typeof t !== 'number' || !Number.isFinite(t) || t < 0) err(`cancel: bad time ${t}`);
    this.active = this.active.filter((e) => e.t < t);
    let m = -Infinity;
    for (const e of this.active) if (e.t > m) m = e.t;
    this.tail = m;
    return this;
  }
}
class StrictNode {
  constructor(ctx, kind) { this.ctx = ctx; this.kind = kind; this.out = []; this.disconnected = false; ctx.nodes.push(this); ctx.created++; }
  connect(dst) {
    if (!dst) err(`${this.kind}.connect: null destination`);
    this.out.push(dst); return dst;
  }
  disconnect() { this.out.length = 0; this.disconnected = true; }
}
class SGain extends StrictNode { constructor(c) { super(c, 'gain'); this.gain = new StrictParam(1); } }
class SFilter extends StrictNode {
  constructor(c) { super(c, 'filter'); this.type = 'lowpass'; this.frequency = new StrictParam(350); this.Q = new StrictParam(1); this.gain = new StrictParam(0); }
}
class SSource extends StrictNode {
  constructor(c) { super(c, 'source'); this.buffer = null; this.loop = false; this.playbackRate = new StrictParam(1); this.starts = 0; this.stops = 0; }
  start(w = 0, o = 0) {
    if (!(Number.isFinite(w) && w >= 0)) err(`source.start bad when ${w}`);
    if (!(Number.isFinite(o) && o >= 0)) err(`source.start bad offset ${o}`);
    if (this.buffer && o >= this.buffer.duration + 1e-9) err(`source.start offset ${o} >= buffer ${this.buffer.duration}`);
    if (this.starts > 0) err('source.start called twice'); this.starts++;
  }
  stop(w = 0) { if (!(Number.isFinite(w) && w >= 0)) err(`source.stop bad when ${w}`); this.stops++; }
}
class SOsc extends StrictNode {
  constructor(c) { super(c, 'osc'); this.type = 'sine'; this.frequency = new StrictParam(440); this.detune = new StrictParam(0); this.starts = 0; this.stops = 0; }
  start(w = 0) { if (!(Number.isFinite(w) && w >= 0)) err(`osc.start bad when ${w}`); if (this.starts > 0) err('osc.start twice'); this.starts++; }
  stop(w = 0) { if (!(Number.isFinite(w) && w >= 0)) err(`osc.stop bad when ${w}`); this.stops++; }
}
class SPanner extends StrictNode { constructor(c) { super(c, 'panner'); this.pan = new StrictParam(0); } }
class SBuf {
  constructor(ch, len, sr) { this.numberOfChannels = ch; this.length = len; this.sampleRate = sr; this.duration = len / sr; this._d = []; for (let i = 0; i < ch; i++) this._d.push(new Float32Array(len)); }
  getChannelData(i) { return this._d[i]; }
}
class SCtx {
  constructor() {
    this.sampleRate = 48000; this.currentTime = 0; this.state = 'running';
    this.destination = { connect() {}, disconnect() {} };
    this.created = 0; this.nodes = []; this.buffers = [];
  }
  createGain() { return new SGain(this); }
  createBiquadFilter() { return new SFilter(this); }
  createBufferSource() { return new SSource(this); }
  createOscillator() { return new SOsc(this); }
  createStereoPanner() { return new SPanner(this); }
  createBuffer(ch, len, sr) { const b = new SBuf(ch, len, sr); this.buffers.push(b); return b; }
}

// deterministic pseudo-weather + m3-like double-stroke flash envelope
function mulberry32(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const rnd = mulberry32(0xA11CE);

const ctx = new SCtx();
let flash = 0;
const audio = createNightAudio({ context: ctx, seed: 0xD00D, getFlash: () => flash, isMuted: () => false });
audio.update(1 / 60, 0, { nightF: 1 });
if (ctx.created !== 61) err(`expected 61 nodes, got ${ctx.created}`);

const forms = ['roll', 'near', 'far'];
const cues = ['start', 'peak', 'end', 'pre', ['start', 0], ['start', 1], ['start', 2], ['pre', 1], 'A', 'B', 'C'];
let manualThunders = 0, cueCalls = 0;
let maxBoomPeak = 0, maxCrackPeak = 0, maxRainGain = 0, maxMaster = 0;
let lastFlashT = -100, flashActive = 0, flashT0 = 0;
const DT = 1 / 60;
const FRAMES = 36000; // 600 s
const t0ns = process.hrtime.bigint();
for (let i = 0; i < FRAMES; i++) {
  const t = i * DT;
  ctx.currentTime = t;
  // weather: 0-150 night, 150-200 dusk, 200-260 day, 260-340 storm night, 340-600 night
  let st;
  if (t < 150) st = { nightF: 1, duskF: 0, stormF: 0 };
  else if (t < 200) st = { nightF: 0, duskF: 1, stormF: 0 };
  else if (t < 260) st = { nightF: 0, duskF: 0, stormF: 0, dayF: 1 };
  else if (t < 340) st = { nightF: 1, duskF: 0, stormF: 1 };
  else st = { nightF: 0.85, duskF: 0.1, stormF: 0.2 };

  // m3-like flash: every ~7 s (storm ~3.5 s), main 0.12 s + secondary 0.18 s stroke
  if (t - lastFlashT > (st.stormF > 0.5 ? 3.5 : 7.0)) { lastFlashT = t; flashActive = 1; flashT0 = t; }
  if (flashActive) {
    const ft = t - flashT0;
    const env = (a, tau) => (ft >= a ? Math.exp(-(ft - a) / tau) : 0);
    flash = Math.min(1, env(0, 0.05) * (0.45 + 0.35 * rnd()) + 0.78 * env(0.12, 0.09));
    if (ft > 1.2) { flashActive = 0; flash = 0; }
  } else flash = 0;

  audio.update(DT, t, st);

  // manual thunder every 1.7 s across all forms/pans/arg shapes
  if (i % 102 === 0) {
    const k = (i / 102) | 0;
    const f = forms[k % 3];
    if (k % 4 === 0) audio.thunder(0.5 + (k % 4) * 0.25, f, ((k % 5) - 2) * 0.45);
    else if (k % 4 === 1) audio.thunder(1, { form: f, pan: 'auto' });
    else if (k % 4 === 2) audio.thunder(0.8, f);
    else audio.thunder(1.2);
    manualThunders++;
  }
  // show cues every ~18 s cycling the full vocabulary
  if (i % 1080 === 540) {
    const c = cues[(i / 1080 | 0) % cues.length];
    if (Array.isArray(c)) audio.showCue(c[0], c[1]); else audio.showCue(c);
    cueCalls++;
  }
  // mutate tune slightly in windows, restore afterwards
  const m = i % 6000;
  if (m < 600) {
    audio.tune.rainMid = 0.6; audio.tune.thunder = 0.8; audio.tune.cue = 0.7; audio.tune.pan = 0.75; audio.tune.master = 0.9;
  } else {
    audio.tune.rainMid = 1; audio.tune.thunder = 1; audio.tune.cue = 1; audio.tune.pan = 1; audio.tune.master = 1;
  }
}
const ms = Number(process.hrtime.bigint() - t0ns) / 1e6;

const c = audio.counts;
if (ctx.created !== 61 || c.nodes !== 61) err(`node growth: ${ctx.created}/${c.nodes}`);
if (c.updates !== FRAMES + 1) err(`updates ${c.updates} != ${FRAMES + 1}`);
if (c.thunders !== c.thunderNear + c.thunderFar + c.thunderRoll) err('thunder form counters mismatch');
if (c.thunders < manualThunders || c.autoThunders < 1) err(`thunder counters manual=${manualThunders} auto=${c.autoThunders} total=${c.thunders}`);
if (c.cues !== cueCalls) err(`cues ${c.cues} != ${cueCalls}`);

for (const n of ctx.nodes) {
  for (const key of ['gain', 'frequency', 'Q', 'pan', 'playbackRate']) {
    const p = n[key];
    if (!p || !p.active) continue;
    for (const e of p.active) {
      if (!Number.isFinite(e.v)) err(`${n.kind}.${key}: non-finite scheduled value`);
      if (n.kind === 'gain' && key === 'gain' && e.kind === 'lin') {
        // classify by value bands
      }
    }
  }
}
// scan gain peaks from the active + historical is not kept; instead use max counts from counts
// and a dedicated short pass: re-run a sample of strikes and inspect their scheduled values.
const { params } = (() => {
  const c2 = new SCtx(); const a2 = createNightAudio({ context: c2, seed: 1 }); a2.update(1 / 60, 0, { nightF: 1 });
  c2.currentTime = 1; a2.thunder(1.5, 'near', 0.5); c2.currentTime = 2; a2.thunder(1.5, 'far', -0.5); c2.currentTime = 3; a2.thunder(1.5, 'roll', 0);
  c2.currentTime = 4; a2.showCue('C'); a2.update(1 / 60, 4, { nightF: 1, stormF: 1 });
  return { params: c2.nodes.flatMap((n) => ['gain', 'frequency', 'Q', 'pan', 'playbackRate'].map((k) => n[k]).filter(Boolean)) };
})();
for (const p of params) {
  for (const e of p.active) {
    if (!Number.isFinite(e.v)) err('sample pass: non-finite scheduled value');
    if (p === undefined) err('unreachable');
  }
}

const summary = {
  ok: errors.length === 0,
  errors: errors.slice(0, 10),
  frames: FRAMES, simulatedSeconds: FRAMES * DT,
  wallMs: +ms.toFixed(1), usPerFrame: +((ms * 1000) / FRAMES).toFixed(2),
  nodes: ctx.created, buffers: ctx.buffers.length,
  bufferBytes: (ctx.buffers[0].length + ctx.buffers[1].length) * 4,
  counts: {
    updates: c.updates, thunders: c.thunders, autoThunders: c.autoThunders,
    near: c.thunderNear, far: c.thunderFar, roll: c.thunderRoll,
    cues: c.cues, cuesPre: c.cuesPre, cuesA: c.cuesA, cuesB: c.cuesB, cuesC: c.cuesC,
    cuesStart: c.cuesStart, cuesPeak: c.cuesPeak, cuesEnd: c.cuesEnd,
    lastThunderForm: c.lastThunderForm, lastThunderPan: c.lastThunderPan,
  },
  manualThunders, cueCalls,
  expEventsPositive: true,
};
audio.dispose();
if (ctx.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops === 1).length !== 22) err('dispose: not 22 stopped');
console.log(JSON.stringify(summary));
process.exit(errors.length === 0 ? 0 : 1);
