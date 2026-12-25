#!/usr/bin/env node
// Stress audit for out/night_audio.js beyond the 130-check selftest: 500 thunders, 90 cues,
// 10 000 update frames, throwing callbacks, invalid/garbage contexts. Exits 1 on any violation.
import { createNightAudio } from '../out/night_audio.js';

class P {
  constructor(v = 0) { this.value = v; this.events = []; }
  setValueAtTime(v, t) { this.events.push(['set', v, t]); this.value = v; return this; }
  linearRampToValueAtTime(v, t) { this.events.push(['lin', v, t]); this.value = v; return this; }
  exponentialRampToValueAtTime(v, t) { this.events.push(['exp', v, t]); this.value = v; return this; }
  setTargetAtTime(v, t, tc) { this.events.push(['target', v, t, tc]); this.value = v; return this; }
  cancelScheduledValues(t) { this.events.push(['cancel', t]); return this; }
}
class Ctx {
  constructor() {
    this.sampleRate = 48000; this.currentTime = 0; this.state = 'running';
    this.destination = {}; this.created = 0; this.nodes = []; this.buffers = []; this.resumeCalls = 0; this.closeCalls = 0;
  }
  reg(kind, node) { node.kind = kind; node.out = []; node.connect = (d) => { node.out.push(d); return d; }; node.disconnect = () => { node.disconnected = true; }; this.nodes.push(node); this.created++; return node; }
  createGain() { const n = this.reg('gain', {}); n.gain = new P(1); return n; }
  createBiquadFilter() { const n = this.reg('filter', {}); n.type = 'lowpass'; n.frequency = new P(350); n.Q = new P(1); n.gain = new P(0); return n; }
  createBufferSource() { const n = this.reg('source', {}); n.buffer = null; n.loop = false; n.playbackRate = new P(1); n.start = function (w = 0, o = 0) { this.starts = this.starts || []; this.starts.push([w, o]); }; n.stop = function () {}; return n; }
  createOscillator() { const n = this.reg('osc', {}); n.type = 'sine'; n.frequency = new P(440); n.detune = new P(0); n.start = function () {}; n.stop = function () {}; return n; }
  createBuffer(ch, len, sr) { const b = { numberOfChannels: ch, length: len, sampleRate: sr, getChannelData: () => new Float32Array(len) }; this.buffers.push(b); return b; }
  resume() { this.resumeCalls++; return Promise.resolve(); }
  close() { this.closeCalls++; return Promise.resolve(); }
}

let bad = 0;
const fail = (msg) => { bad++; console.error('FAIL', msg); };
const ok = (cond, msg, detail = '') => { if (!cond) fail(`${msg} ${detail}`); };
const fin = Number.isFinite;

// 1. 10 000 update frames, alternating states, zero node growth, finite counts.
{
  const ctx = new Ctx();
  let flash = 0;
  const a = createNightAudio({ context: ctx, seed: 0xC0FFEE, getFlash: () => flash, isMuted: () => false });
  let t = 0;
  for (let i = 0; i < 10000; i++) {
    const state = {
      nightF: Math.max(0, Math.sin(i * 0.013)), duskF: Math.max(0, Math.cos(i * 0.007)),
      stormF: Math.max(0, Math.sin(i * 0.0031)), dayF: 0.2, gust: (i % 97 === 0) ? 0.9 : undefined,
    };
    if (i % 333 === 0) flash = 1; else flash *= 0.93;
    a.update(1 / 60, t, state); ctx.currentTime += 1 / 60; t += 1 / 60;
    if (i % 500 === 0) {
      for (const k of Object.keys(a.counts)) {
        const v = a.counts[k];
        if (typeof v === 'number' && !fin(v)) fail(`frame ${i} count ${k}=${v}`);
      }
      ok(ctx.created === 39, 'node growth during updates', `frame ${i} created=${ctx.created}`);
      ok(a.counts.rainGain >= 0 && a.counts.rainGain <= 0.15, 'hiss gain bounds', String(a.counts.rainGain));
      ok(a.counts.rainLowGain >= 0 && a.counts.rainLowGain <= 0.09, 'curtain gain bounds', String(a.counts.rainLowGain));
    }
  }
  ok(a.counts.frames === 10000 && a.counts.updates === 10000, 'frame counters', `${a.counts.frames}/${a.counts.updates}`);
  ok(a.counts.autoThunders >= 25, 'auto thunders from flash edges', String(a.counts.autoThunders));
  console.log('update stress:', JSON.stringify({ frames: a.counts.frames, nodes: a.counts.nodes, created: ctx.created, autoThunders: a.counts.autoThunders, thunders: a.counts.thunders }));
  a.dispose();
}

// 2. 500 thunder calls: ranges, event time ordering, finite params, fixed node count.
{
  const ctx = new Ctx();
  const a = createNightAudio({ context: ctx, seed: 12345 });
  a.update(1 / 60, 0, { nightF: 1 }); ctx.currentTime = 3.0;
  const strengths = [1, 0.5, 0.05, 1.5, 0, -3, NaN, undefined, 'x', 7];
  for (let i = 0; i < 500; i++) {
    const before = ctx.created;
    const st = strengths[i % strengths.length];
    const r = a.thunder(st);
    ok(r === true && ctx.created === before, 'thunder returns true / no nodes', `i=${i}`);
    const c = a.counts;
    ok(fin(c.lastThunderDelay) && c.lastThunderDelay >= 0.3 && c.lastThunderDelay <= 1.5, 'delay range', `${i} ${c.lastThunderDelay}`);
    ok(fin(c.lastThunderDur) && c.lastThunderDur >= 1.4 && c.lastThunderDur <= 3.2, 'dur range', `${i} ${c.lastThunderDur}`);
    ok(fin(c.lastThunderCutoff) && c.lastThunderCutoff >= 90 && c.lastThunderCutoff <= 160, 'fHi range', `${i} ${c.lastThunderCutoff}`);
    ok(fin(c.lastThunderCutoffLo) && c.lastThunderCutoffLo >= 90 && c.lastThunderCutoffLo <= 160 && c.lastThunderCutoffLo <= c.lastThunderCutoff, 'fLo range', `${i} ${c.lastThunderCutoffLo}`);
    ok(c.lastThunderStrength >= 0.05 && c.lastThunderStrength <= 1.5, 'strength clamp', `${i} ${c.lastThunderStrength}`);
    ctx.currentTime += 0.37;
  }
  // per-param event sanity on every param carrying events
  for (const n of ctx.nodes) {
    for (const key of ['gain', 'frequency', 'Q', 'playbackRate']) {
      const p = n[key];
      if (!p || !p.events) continue;
      for (const e of p.events) {
        if (!fin(e[1] === undefined ? 0 : e[1]) || !fin(e[e.length - 1])) fail(`non-finite event on ${n.kind}.${key}: ${e}`);
      }
    }
  }
  ok(ctx.created === 39, 'thunder node count fixed', String(ctx.created));
  console.log('thunder stress:', JSON.stringify({ calls: a.counts.thunders, nodes: ctx.created, last: [a.counts.lastThunderDelay, a.counts.lastThunderDur, a.counts.lastThunderCutoff, a.counts.lastThunderCutoffLo] }));
  a.dispose();
}

// 3. 90 cues cycling start/peak/end: ascending notes, 2/3/2 beats, event times increasing per call.
{
  const ctx = new Ctx();
  const a = createNightAudio({ context: ctx, seed: 777 });
  a.update(1 / 60, 0, { nightF: 1 });
  const oscs = ctx.nodes.filter((n) => n.kind === 'osc');
  const chord = oscs.slice(0, 6), drums = oscs.slice(6);
  const kinds = ['start', 'peak', 'end'];
  const expectedNotes = [5, 6, 4], expectedBeats = [2, 3, 2];
  for (let k = 0; k < 90; k++) {
    const kind = kinds[k % 3];
    const cLens = chord.map((o) => o.frequency.events.length);
    const bLens = drums.map((o) => o.frequency.events.length);
    const before = ctx.created, cues = a.counts.cues;
    ok(a.showCue(kind) === true && a.counts.cues === cues + 1 && a.counts.lastCue === k % 3 + 1, 'cue result', `${k} ${kind}`);
    ok(ctx.created === before, 'cue nodes fixed', `${k}`);
    const notes = [];
    chord.forEach((o, i) => {
      for (const e of o.frequency.events.slice(cLens[i])) if (e[0] === 'set') notes.push([e[1], e[2], i]);
    });
    notes.sort((p, q) => p[2] - q[2]);
    ok(notes.length === expectedNotes[k % 3], 'cue note count', `${kind}: ${notes.length}`);
    for (let i = 1; i < notes.length; i++) {
      ok(notes[i][0] > notes[i - 1][0], 'cue ascending frequency', `${kind} ${notes[i - 1][0]} -> ${notes[i][0]}`);
      ok(notes[i][1] >= notes[i - 1][1], 'cue start times non-decreasing', `${kind}`);
    }
    let beats = 0;
    drums.forEach((o, i) => { for (const e of o.frequency.events.slice(bLens[i])) if (e[0] === 'set' && e[1] === 104) beats++; });
    ok(beats === expectedBeats[k % 3], 'cue beat count', `${kind}: ${beats}`);
    ctx.currentTime += 2.5;
  }
  ok(ctx.created === 39, 'cue node count fixed', String(ctx.created));
  console.log('cue stress:', JSON.stringify({ cues: a.counts.cues, nodes: ctx.created }));
  a.dispose();
}

// 4. robustness: throwing callbacks, garbage contexts, missing methods.
{
  const a = createNightAudio({ getContext: () => { throw new Error('boom'); }, getFlash: () => { throw new Error('boom'); }, isMuted: () => { throw new Error('boom'); } });
  let threw = null;
  try { a.update(1 / 60, 0, { nightF: 1 }); a.thunder(1); a.showCue('start'); a.dispose(); } catch (e) { threw = e; }
  ok(threw === null && a.counts.available === false && a.counts.thunders === 0 && a.counts.cues === 0, 'throwing callbacks stay no-op', threw && String(threw));

  const b = createNightAudio({ context: {} });
  ok(b.counts.available === false, 'garbage context ignored');
  b.update(1 / 60, 0, { nightF: 1 }); b.dispose();

  // context that claims create* but throws while building
  const badCtx = new Ctx();
  badCtx.createOscillator = () => { throw new Error('no oscillators'); };
  const c = createNightAudio({ context: badCtx });
  let t2 = null;
  try { c.update(1 / 60, 0, { nightF: 1 }); c.thunder(1); c.showCue('start'); c.dispose(); } catch (e) { t2 = e; }
  ok(t2 === null && c.counts.available === false && c.counts.nodes === 0, 'build failure degrades to no-op', t2 && String(t2));

  // getContext provider arriving late
  const late = new Ctx();
  let ready = false;
  const d = createNightAudio({ getContext: () => (ready ? late : null), seed: 3 });
  d.update(1 / 60, 0, { nightF: 1 });
  ok(d.counts.available === false && late.created === 0, 'late provider: waits');
  ready = true;
  d.update(1 / 60, 0.1, { nightF: 1 });
  ok(d.counts.available === true && late.created === 39, 'late provider: attaches', String(late.created));
  d.dispose();
  ok(late.closeCalls === 0, 'external late context not closed');
  console.log('robustness: ok');
}

// 5. m3 thunder_lightning v3 flash envelope → night_audio auto-thunder count per strike.
//    envelope(age): main stroke 0.12 s (attack 12 ms, τ 0.05 s), second stroke at 0.18 s (amp 0.78,
//    τ 0.09 s), ends at 0.72 s — sampled at 30 / 60 / 120 fps should fire exactly 2 thunders.
{
  const m3Flash = (age) => {
    if (age < 0) return 0;
    if (age < 0.18) { const a = age < 0.012 ? age / 0.012 : 1; return a * Math.exp(-age / 0.05); }
    return 0.78 * Math.exp(-(age - 0.18) / 0.09);
  };
  const fpsList = [30, 60, 120];
  const perStrike = {};
  for (const fps of fpsList) {
    const ctx = new Ctx();
    let strikeT = -1e9;
    const a = createNightAudio({ context: ctx, seed: 2, getFlash: () => m3Flash(ctx.currentTime - strikeT) });
    a.update(1 / fps, 0, { nightF: 1 }); // build
    strikeT = ctx.currentTime; // strike fires at this elapsed
    const dt = 1 / fps;
    for (let i = 0; i < fps * 2; i++) {
      ctx.currentTime += dt;
      a.update(dt, ctx.currentTime, { nightF: 1 });
    }
    perStrike[fps] = a.counts.autoThunders;
    ok(a.counts.autoThunders === 2, `m3 flash @${fps}fps → 2 auto thunders`, String(a.counts.autoThunders));
    a.dispose();
  }
  console.log('m3 flash sync:', JSON.stringify(perStrike));
}

if (bad) { console.error(`STRESS FAILED: ${bad} violations`); process.exit(1); }
console.log(JSON.stringify({ ok: true, suite: 'night_audio stress (10000 updates / 500 thunders / 90 cues)', violations: 0 }));
