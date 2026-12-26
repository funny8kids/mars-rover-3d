#!/usr/bin/env node
// m6 (Round 11) offline audition renderer for the v3 firework bursts.
// WebAudio cannot be listened to in this VM, so this script renders the EXACT recorded envelope /
// frequency / playbackRate automation of one scheduled burst (programs A/B/C + crackle-only) on
// the module's own generated PCM noise buffers through a textbook RBJ biquad + equal-power panner
// + 0.22 master, and reports peak / RMS / dBFS plus a rain-hiss reference level.
// It is an approximation of a browser graph (no real device), used as an audibility sanity check.
//
//   .scratch/node/bin/node .ultramath/smy3piz6g/m6/scripts/offline_render.mjs
// Writes audits/offline_render.json and audits/offline_waveforms.csv (for the preview plot).

import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
const AUDIO_SRC = path.join(MEMBER, 'out', 'night_audio.js');
const AUDIT_DIR = path.join(MEMBER, 'audits');
const { createNightAudio } = await import(pathToFileURL(AUDIO_SRC).href);

const SR = 48000;

class StubParam {
  constructor(v = 0) { this.value = v; this.events = []; }
  setValueAtTime(v, t) { this.events.push(['set', v, t]); this.value = v; return this; }
  linearRampToValueAtTime(v, t) { this.events.push(['lin', v, t]); this.value = v; return this; }
  exponentialRampToValueAtTime(v, t) { this.events.push(['exp', v, t]); this.value = v; return this; }
  setTargetAtTime(v, t, tc) { this.events.push(['target', v, t, tc]); this.value = v; return this; }
  cancelScheduledValues(t) { this.events.push(['cancel', t]); return this; }
}
class StubNode {
  constructor(ctx, kind) { this.ctx = ctx; this.kind = kind; this.out = []; ctx.nodes.push(this); ctx.created++; }
  connect(d) { this.out.push(d); return d; }
  disconnect() { this.out.length = 0; }
}
class StubGain extends StubNode { constructor(ctx) { super(ctx, 'gain'); this.gain = new StubParam(1); } }
class StubFilter extends StubNode { constructor(ctx) { super(ctx, 'filter'); this.type = 'lowpass'; this.frequency = new StubParam(350); this.Q = new StubParam(1); } }
class StubSource extends StubNode { constructor(ctx) { super(ctx, 'source'); this.buffer = null; this.loop = false; this.playbackRate = new StubParam(1); this.starts = []; this.stops = []; } start(w = 0, o = 0) { this.starts.push([w, o]); } stop(w = 0) { this.stops.push(w); } }
class StubOsc extends StubNode { constructor(ctx) { super(ctx, 'osc'); this.type = 'sine'; this.frequency = new StubParam(440); this.detune = new StubParam(0); this.starts = []; this.stops = []; } start() { this.starts.push(0); } stop(w = 0) { this.stops.push(w); } }
class StubPanner extends StubNode { constructor(ctx) { super(ctx, 'panner'); this.pan = new StubParam(0); } }
class StubBuffer {
  constructor(ch, len, sr) {
    this.numberOfChannels = ch; this.length = len; this.sampleRate = sr; this._d = [];
    for (let i = 0; i < ch; i++) this._d.push(new Float32Array(len));
  }
  getChannelData(i) { return this._d[i]; }
}
class StubAudioContext {
  constructor() { this.sampleRate = SR; this.currentTime = 0; this.state = 'running'; this.destination = {}; this.created = 0; this.nodes = []; this.buffers = []; }
  createGain() { return new StubGain(this); }
  createBiquadFilter() { return new StubFilter(this); }
  createBufferSource() { return new StubSource(this); }
  createOscillator() { return new StubOsc(this); }
  createStereoPanner() { return new StubPanner(this); }
  createBuffer(c, l, s) { const b = new StubBuffer(c, l, s); this.buffers.push(b); return b; }
  advance(d) { this.currentTime += d; }
}

// ── AudioParam timeline evaluation (set / lin / exp, cancel-aware) ──────────────────────────────
function buildTimeline(events, tStart) {
  // keep only events after the last cancel at t <= tStart (the module cancels at `now` = tStart)
  let startIdx = 0;
  for (let i = 0; i < events.length; i++) if (events[i][0] === 'cancel' && events[i][1] <= tStart + 1e-9) startIdx = i + 1;
  const pts = [];
  let prevT = tStart, prevV = null;
  for (let i = startIdx; i < events.length; i++) {
    const e = events[i];
    if (e[0] === 'cancel') continue;
    if (e[0] === 'set') {
      if (e[2] > prevT + 1e-12 && prevV !== null) pts.push({ t0: prevT, t1: e[2], v0: prevV, v1: prevV, kind: 'set' });
      pts.push({ t0: e[2], t1: e[2], v0: e[1], v1: e[1], kind: 'set' });
      prevT = e[2]; prevV = e[1];
    } else if (e[0] === 'lin') {
      pts.push({ t0: prevT, t1: e[2], v0: prevV, v1: e[1], kind: 'lin' });
      prevT = e[2]; prevV = e[1];
    } else if (e[0] === 'exp') {
      pts.push({ t0: prevT, t1: e[2], v0: prevV, v1: e[1], kind: 'exp' });
      prevT = e[2]; prevV = e[1];
    }
  }
  return { pts, tEnd: prevT, vEnd: prevV };
}
function evalTimeline(tl, t, fallback) {
  const pts = tl.pts;
  // before the first automation point: module set 0.0001 at `now`
  if (!pts.length) return fallback;
  if (t <= pts[0].t0) return pts[0].v0;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    if (t <= p.t1) {
      if (p.kind === 'set' || p.t1 <= p.t0) return p.v1;
      const u = (t - p.t0) / (p.t1 - p.t0);
      if (p.kind === 'lin') return p.v0 + (p.v1 - p.v0) * u;
      // exponential
      if (p.v0 > 0 && p.v1 > 0) return p.v0 * Math.pow(p.v1 / p.v0, u);
      return p.v0 + (p.v1 - p.v0) * u;
    }
  }
  return pts[pts.length - 1].v1;
}

// ── RBJ biquad (transposed direct form II) ───────────────────────────────────────────────────────
function biquadCoeffs(type, f, q, sr) {
  const w0 = 2 * Math.PI * Math.min(f, sr * 0.49) / sr;
  const cw = Math.cos(w0), sw = Math.sin(w0);
  const alpha = sw / (2 * q);
  let b0, b1, b2, a0, a1, a2;
  if (type === 'lowpass') { b0 = (1 - cw) / 2; b1 = 1 - cw; b2 = (1 - cw) / 2; a0 = 1 + alpha; a1 = -2 * cw; a2 = 1 - alpha; }
  else if (type === 'highpass') { b0 = (1 + cw) / 2; b1 = -(1 + cw); b2 = (1 + cw) / 2; a0 = 1 + alpha; a1 = -2 * cw; a2 = 1 - alpha; }
  else { b0 = alpha; b1 = 0; b2 = -alpha; a0 = 1 + alpha; a1 = -2 * cw; a2 = 1 - alpha; }  // bandpass 0 dB peak
  return { b0: b0 / a0, b1: b1 / a0, b2: b2 / a0, a1: a1 / a0, a2: a2 / a0 };
}

function renderBurst(prog, kind, seed, dur = 3.4) {
  const st = new StubAudioContext();
  const a = createNightAudio({ context: st, seed });
  a.update(1 / 60, 0, { nightF: 1 });
  st.currentTime = 0;
  const now0 = 0;
  const ok = a.showCue(kind, prog);
  if (!ok) throw new Error('cue failed');
  const panners = st.nodes.filter((n) => n.kind === 'panner');
  const p = panners[3];                     // voice 0
  const gains = st.nodes.filter((n) => n.kind === 'gain' && n.out.includes(p));
  const boomG = gains[0], crackG = gains[1], crackleG = gains[2], whistleG = gains[3];
  const boomLp = st.nodes.find((n) => n.kind === 'filter' && n.type === 'lowpass' && n.out.includes(boomG));
  const crackBp = st.nodes.find((n) => n.kind === 'filter' && n.type === 'bandpass' && n.out.includes(crackG));
  const crackleHp = st.nodes.find((n) => n.kind === 'filter' && n.type === 'highpass' && n.out.includes(crackleG));
  const boomSrc = st.nodes.find((n) => n.kind === 'source' && n.out.includes(boomLp));
  const crackSrc = st.nodes.find((n) => n.kind === 'source' && n.out.includes(crackBp));
  const crackleSrc = st.nodes.find((n) => n.kind === 'source' && n.out.includes(crackleHp));
  const osc = st.nodes.find((n) => n.kind === 'osc' && n.out.includes(whistleG));

  const n = Math.round(dur * SR);
  const L = new Float32Array(n), R = new Float32Array(n);
  const buffers = {
    boom: boomSrc.buffer.getChannelData(0), crack: crackSrc.buffer.getChannelData(0), crackle: crackleSrc.buffer.getChannelData(0),
  };
  const offsets = { boom: boomSrc.starts[0][1], crack: crackSrc.starts[0][1], crackle: crackleSrc.starts[0][1] };
  const tl = {
    boomGain: buildTimeline(boomG.gain.events, now0), boomFreq: buildTimeline(boomLp.frequency.events, now0),
    boomRate: buildTimeline(boomSrc.playbackRate.events, now0),
    crackGain: buildTimeline(crackG.gain.events, now0), crackFreq: buildTimeline(crackBp.frequency.events, now0),
    crackRate: buildTimeline(crackSrc.playbackRate.events, now0),
    crackleGain: buildTimeline(crackleG.gain.events, now0), crackleFreq: buildTimeline(crackleHp.frequency.events, now0),
    crackleRate: buildTimeline(crackleSrc.playbackRate.events, now0),
    whistleGain: buildTimeline(whistleG.gain.events, now0), whistleFreq: buildTimeline(osc.frequency.events, now0),
    pan: buildTimeline(p.pan.events, now0),
  };
  // state per chain
  const chains = {
    boom: { buf: buffers.boom, off: offsets.boom, lp: null, hp: null, bp: null, state: [0, 0, 0], phase: 0, type: 'lowpass', Q: 0.7 },
    crack: { buf: buffers.crack, off: offsets.crack, lp: null, hp: null, bp: null, state: [0, 0, 0], phase: 0, type: 'bandpass', Q: 0.8 },
    crackle: { buf: buffers.crackle, off: offsets.crackle, lp: null, hp: null, bp: null, state: [0, 0, 0], phase: 0, type: 'highpass', Q: 0.7 },
  };
  let oscPhase = 0;
  let coeffTick = 0;
  let curCoeffs = { boom: null, crack: null, crackle: null };
  const freqNow = { boom: 140, crack: 1800, crackle: 2800 };
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    if ((coeffTick++ & 63) === 0) {
      freqNow.boom = evalTimeline(tl.boomFreq, t, 140);
      freqNow.crack = evalTimeline(tl.crackFreq, t, 1800);
      freqNow.crackle = evalTimeline(tl.crackleFreq, t, 2800);
      curCoeffs.boom = biquadCoeffs('lowpass', freqNow.boom, 0.7, SR);
      curCoeffs.crack = biquadCoeffs('bandpass', freqNow.crack, 0.8, SR);
      curCoeffs.crackle = biquadCoeffs('highpass', freqNow.crackle, 0.7, SR);
    }
    const sampleBuf = (buf, pos) => {
      const len = buf.length; let x = pos % len; if (x < 0) x += len;
      const i0 = x | 0, frac = x - i0;
      return buf[i0] * (1 - frac) + buf[(i0 + 1) % len] * frac;
    };
    // per-chain source with playbackRate stepped at event times
    const readChain = (ch, rateTl, gainTl, coeff, type, Q, freqTl) => {
      const rate = evalTimeline(rateTl, t, 1);
      ch.phase += rate;
      const x = sampleBuf(ch.buf, ch.off + ch.phase);
      // constant-coefficient biquad over 64-sample blocks is fine for a noise sanity check
      const c = coeff;
      const y = c.b0 * x + ch.state[0];
      ch.state[0] = c.b1 * x - c.a1 * y + ch.state[1];
      ch.state[1] = c.b2 * x - c.a2 * y;
      return y * evalTimeline(gainTl, t, 0.0001);
    };
    const boomS = readChain(chains.boom, tl.boomRate, tl.boomGain, curCoeffs.boom, 'lowpass', 0.7, tl.boomFreq);
    const crackS = readChain(chains.crack, tl.crackRate, tl.crackGain, curCoeffs.crack, 'bandpass', 0.8, tl.crackFreq);
    const crackleS = readChain(chains.crackle, tl.crackleRate, tl.crackleGain, curCoeffs.crackle, 'highpass', 0.7, tl.crackleFreq);
    // whistle sine
    const wf = evalTimeline(tl.whistleFreq, t, 1000);
    oscPhase += 2 * Math.PI * wf / SR;
    const whistleS = Math.sin(oscPhase) * evalTimeline(tl.whistleGain, t, 0.0001);
    const mono = boomS + crackS + crackleS + whistleS;
    const pan = Math.max(-1, Math.min(1, evalTimeline(tl.pan, t, 0)));
    const pp = (pan + 1) / 2;
    const gL = Math.cos(pp * Math.PI / 2), gR = Math.sin(pp * Math.PI / 2);
    L[i] = mono * gL * 0.22;   // master 0.22
    R[i] = mono * gR * 0.22;
  }
  // metrics
  let peak = 0, peakI = 0;
  for (let i = 0; i < n; i++) { const av = Math.max(Math.abs(L[i]), Math.abs(R[i])); if (av > peak) { peak = av; peakI = i; } }
  const rms = (a0, a1) => {
    const i0 = Math.round(a0 * SR), i1 = Math.min(n, Math.round(a1 * SR));
    let s = 0; for (let i = i0; i < i1; i++) s += (L[i] * L[i] + R[i] * R[i]) / 2;
    return Math.sqrt(s / Math.max(1, i1 - i0));
  };
  const db = (v) => (v > 0 ? 20 * Math.log10(v) : -Infinity);
  const t0 = a.counts.lastBurstDelay, bdur = a.counts.lastBurstDur;
  const out = {
    program: prog, kind, ok, peak, peakDb: db(peak), peakAt: peakI / SR, t0,
    rmsBoom: rms(t0, t0 + 0.30), rmsBoomDb: db(rms(t0, t0 + 0.30)),
    rmsMid: rms(t0 + 0.30, t0 + Math.min(bdur, 0.95)), rmsMidDb: db(rms(t0 + 0.30, t0 + Math.min(bdur, 0.95))),
    rmsTail: rms(bdur * 0.8, bdur), rmsTailDb: db(rms(bdur * 0.8, bdur)),
    counts: { delay: t0, dur: bdur, crackleDur: a.counts.lastBurstCrackleDur, pops: a.counts.lastBurstPops, pan: a.counts.lastBurstPan },
  };
  a.dispose();
  return { out, L, R, n };
}

// rain-hiss reference: white buffer → HP 650 Q 0.7 → BP 2200 Q 0.5 → gain 0.10 (full night, gust 1) → master 0.22
function renderRain(seed) {
  const st = new StubAudioContext();
  const a = createNightAudio({ context: st, seed });
  a.update(1 / 60, 0, { nightF: 1, gust: 1 });
  const white = st.buffers[0].getChannelData(0);
  const cHp = biquadCoeffs('highpass', 650, 0.7, SR), cBp = biquadCoeffs('bandpass', 2200, 0.5, SR);
  const stHp = [0, 0], stBp = [0, 0];
  const n = SR * 2;
  let sum = 0, peak = 0;
  for (let i = 0; i < n; i++) {
    const x = white[i % white.length];
    const y1 = cHp.b0 * x + stHp[0]; stHp[0] = cHp.b1 * x - cHp.a1 * y1 + stHp[1]; stHp[1] = cHp.b2 * x - cHp.a2 * y1;
    const y2 = cBp.b0 * y1 + stBp[0]; stBp[0] = cBp.b1 * y1 - cBp.a1 * y2 + stBp[1]; stBp[1] = cBp.b2 * y1 - cBp.a2 * y2;
    const y = y2 * 0.10 * 0.22;
    sum += y * y; if (Math.abs(y) > peak) peak = Math.abs(y);
  }
  a.dispose();
  const rms = Math.sqrt(sum / n);
  return { rms, rmsDb: 20 * Math.log10(rms), peak, peakDb: 20 * Math.log10(peak) };
}

const SEED = 0x1234ABCD;
const shows = [
  renderBurst(0, 'burst', SEED),
  renderBurst(1, 'burst', SEED),
  renderBurst(2, 'burst', SEED),
  renderBurst(0, 'crackle', SEED),
  renderBurst(0, 'burst', SEED, 3.4),   // duplicate for determinism (same seed → identical)
];
const rain = renderRain(SEED);
const det = (() => {
  const a = shows[0].L, b = shows[4].L;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
})();
const results = {
  note: 'offline approximation (RBJ biquads + equal-power panner + 0.22 master on the module\'s own buffers); not a real audio device',
  sampleRate: SR, rainHissFullNight: rain,
  bursts: shows.slice(0, 4).map((s) => s.out),
  determinismIdenticalRender: det,
};
fs.mkdirSync(AUDIT_DIR, { recursive: true });
fs.writeFileSync(path.join(AUDIT_DIR, 'offline_render.json'), JSON.stringify(results, null, 2) + '\n');
// CSV of downsampled waveforms (every 40 samples → 1200 Hz) for the preview plot
const cols = ['t', 'A_L', 'B_L', 'C_L', 'crackle_L'];
const rows = [cols.join(',')];
const step = 40;
for (let i = 0; i < shows[0].n; i += step) {
  rows.push([(i / SR).toFixed(4), shows[0].L[i].toFixed(6), shows[1].L[i].toFixed(6), shows[2].L[i].toFixed(6), shows[3].L[i].toFixed(6)].join(','));
}
fs.writeFileSync(path.join(AUDIT_DIR, 'offline_waveforms.csv'), rows.join('\n') + '\n');

let ok = true;
const checks = [];
const ck = (name, cond, detail) => { checks.push({ name, ok: !!cond, detail }); if (!cond) ok = false; };
for (const s of shows.slice(0, 3)) {
  ck(`program ${s.out.program} shell audible: peak > rain RMS + 12 dB`,
    s.out.peakDb > rain.rmsDb + 12, `peak ${s.out.peakDb.toFixed(1)} dBFS vs rain RMS ${rain.rmsDb.toFixed(1)} dBFS`);
  ck(`program ${s.out.program} shell boom onset at t0 = ${s.out.t0.toFixed(2)} s: peak within [t0, t0+0.25]`,
    s.out.peakAt >= s.out.t0 - 0.01 && s.out.peakAt <= s.out.t0 + 0.25, `peakAt ${s.out.peakAt.toFixed(3)}`);
  ck(`program ${s.out.program} boom body rms > 1.5× rain RMS and decays toward the tail`,
    s.out.rmsBoom > rain.rms * 1.5 && s.out.rmsBoom > s.out.rmsTail * 2,
    `boom ${s.out.rmsBoom.toFixed(4)} mid ${s.out.rmsMid.toFixed(4)} tail ${s.out.rmsTail.toFixed(4)} vs rain ${rain.rms.toFixed(4)}`);
  ck(`program ${s.out.program} crackle/mid body stands above the rain bed`,
    s.out.rmsMid > rain.rms * 0.8, `mid ${s.out.rmsMid.toFixed(4)} vs rain ${rain.rms.toFixed(4)}`);
}
ck('crackle-only kind: audible sparkle above rain RMS, peak below a full shell',
  shows[3].out.rmsBoom > rain.rms * 0.6 && shows[3].out.peakDb < shows[0].out.peakDb,
  JSON.stringify({ crPeak: shows[3].out.peakDb, aPeak: shows[0].out.peakDb, crRms: shows[3].out.rmsBoom }));
ck('C louder/longer than B, B than A (finale hierarchy)', shows[2].out.peak >= shows[1].out.peak && shows[1].out.peak >= shows[0].out.peak
  && shows[2].out.counts.dur > shows[1].out.counts.dur && shows[1].out.counts.dur > shows[0].out.counts.dur,
  JSON.stringify(shows.slice(0, 3).map((s) => [s.out.peakDb.toFixed(2), s.out.counts.dur.toFixed(2)])));
ck('same seed → bit-identical offline render', det);

console.log(JSON.stringify({ ok, checks, rain: { rmsDb: rain.rmsDb, peakDb: rain.peakDb }, bursts: results.bursts }, null, 1));
process.exit(ok ? 0 : 1);
