#!/usr/bin/env node
// m4 (R10) audit: prove the v2 module is an exact superset of the R9 module on the R9 surface.
// Compares out/night_audio.js against the R9 source still checked into src/audio/night_audio.js:
//   • buffers (white rain + brown thunder) byte hashes for 3 seeds
//   • roll thunder schedules (delay/dur/cutoff/cutoffLo/strength) across a call sequence
//   • rain / visibility / gust / master gain outputs over a 600-frame weather sweep
//   • cue automation events for start/peak/end (chord filter, 6 chord voices, 3 drums, swell)
// Read-only on src/; writes nothing.
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const R9 = path.resolve(HERE, '../../../../src/audio/night_audio.js');
const V2 = path.resolve(HERE, '../out/night_audio.js');
const m9 = await import(pathToFileURL(R9).href);
const m2 = await import(pathToFileURL(V2).href);

class P {
  constructor(v = 0) { this.value = v; this.events = []; }
  setValueAtTime(v, t) { this.events.push(['set', v, t]); this.value = v; return this; }
  linearRampToValueAtTime(v, t) { this.events.push(['lin', v, t]); this.value = v; return this; }
  exponentialRampToValueAtTime(v, t) { this.events.push(['exp', v, t]); this.value = v; return this; }
  setTargetAtTime(v, t, tc) { this.events.push(['target', v, t, tc]); this.value = v; return this; }
  cancelScheduledValues(t) { this.events.push(['cancel', t]); return this; }
}
class N {
  constructor(ctx, k) { this.ctx = ctx; this.kind = k; this.out = []; ctx.nodes.push(this); ctx.created++; }
  connect(d) { this.out.push(d); return d; }
  disconnect() { this.out.length = 0; }
}
class G extends N { constructor(c) { super(c, 'gain'); this.gain = new P(1); } }
class F extends N { constructor(c) { super(c, 'filter'); this.type = 'lowpass'; this.frequency = new P(350); this.Q = new P(1); this.gain = new P(0); } }
class S extends N { constructor(c) { super(c, 'source'); this.buffer = null; this.loop = false; this.playbackRate = new P(1); } start() {} stop() {} }
class O extends N { constructor(c) { super(c, 'osc'); this.type = 'sine'; this.frequency = new P(440); this.detune = new P(0); } start() {} stop() {} }
class Pan extends N { constructor(c) { super(c, 'panner'); this.pan = new P(0); } }
class B {
  constructor(ch, len, sr) { this.numberOfChannels = ch; this.length = len; this.sampleRate = sr; this._d = []; for (let i = 0; i < ch; i++) this._d.push(new Float32Array(len)); }
  getChannelData(i) { return this._d[i]; }
}
class Ctx {
  constructor() { this.sampleRate = 48000; this.currentTime = 0; this.state = 'running'; this.destination = { connect() {}, disconnect() {} }; this.created = 0; this.nodes = []; this.buffers = []; }
  createGain() { return new G(this); }
  createBiquadFilter() { return new F(this); }
  createBufferSource() { return new S(this); }
  createOscillator() { return new O(this); }
  createStereoPanner() { return new Pan(this); }
  createBuffer(ch, l, sr) { const b = new B(ch, l, sr); this.buffers.push(b); return b; }
}
function fnv32(arr) {
  let h = 0x811c9dc5 >>> 0;
  const u = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  for (let i = 0; i < u.length; i++) { h ^= u[i]; h = Math.imul(h, 0x01000193) >>> 0; }
  return h >>> 0;
}
const failures = [];
const checks = [];
function check(name, cond, detail = '') { checks.push(name); if (!cond) failures.push(`${name}${detail ? ' :: ' + detail : ''}`); }

// 1. buffers
for (const seed of [0x20770915, 0x1234ABCD, 777]) {
  const c1 = new Ctx(), c2 = new Ctx();
  const a1 = m9.createNightAudio({ context: c1, seed });
  const a2 = m2.createNightAudio({ context: c2, seed });
  a1.update(1 / 60, 0, { nightF: 1 }); a2.update(1 / 60, 0, { nightF: 1 });
  check(`buffers: seed ${seed} rain hash identical`, fnv32(c1.buffers[0].getChannelData(0)) === fnv32(c2.buffers[0].getChannelData(0)));
  check(`buffers: seed ${seed} thunder hash identical`, fnv32(c1.buffers[1].getChannelData(0)) === fnv32(c2.buffers[1].getChannelData(0)));
  a1.dispose(); a2.dispose();
}

// 2. roll thunder schedules across a call sequence
for (const seed of [0x20770915, 0x1234ABCD, 777]) {
  const c1 = new Ctx(), c2 = new Ctx();
  const a1 = m9.createNightAudio({ context: c1, seed });
  const a2 = m2.createNightAudio({ context: c2, seed });
  a1.update(1 / 60, 0, { nightF: 1 }); a2.update(1 / 60, 0, { nightF: 1 });
  let same = true, detail = '';
  const strengths = [1, 0.5, 1.5, 0.05, 0.8, 1, 0.3, 1.2];
  for (let k = 0; k < strengths.length; k++) {
    c1.currentTime = 5 + k * 1.7; c2.currentTime = 5 + k * 1.7;
    a1.thunder(strengths[k]); a2.thunder(strengths[k]);
    const f = ['lastThunderDelay', 'lastThunderDur', 'lastThunderCutoff', 'lastThunderCutoffLo', 'lastThunderStrength'];
    for (const key of f) {
      if (a1.counts[key] !== a2.counts[key]) { same = false; detail = `call ${k} ${key}: ${a1.counts[key]} vs ${a2.counts[key]}`; break; }
    }
    if (!same) break;
  }
  check(`thunder roll schedule: seed ${seed} identical over ${strengths.length} calls`, same, detail);
  a1.dispose(); a2.dispose();
}

// 3. rain / gust / visibility / master outputs over a weather sweep
{
  const c1 = new Ctx(), c2 = new Ctx();
  const a1 = m9.createNightAudio({ context: c1, seed: 0x1357 });
  const a2 = m2.createNightAudio({ context: c2, seed: 0x1357 });
  let maxDelta = 0, sameVis = true, sameGust = true, sameMaster = true;
  const keys = ['visibility', 'gust', 'rainGain', 'rainLowGain', 'masterGain'];
  for (let i = 0; i < 600; i++) {
    const t = i / 30;
    let st;
    if (i < 100) st = { nightF: 1 };
    else if (i < 200) st = { nightF: 0, duskF: 1 };
    else if (i < 300) st = { dayF: 1, nightF: 0, duskF: 0 };
    else if (i < 400) st = { nightF: 1, stormF: 1 };
    else if (i < 500) st = { nightF: 0.6, duskF: 0.5, stormF: 0.3 };
    else st = { nightF: 1, gust: 0.8 };
    a1.update(1 / 60, t, st); a2.update(1 / 60, t, st);
    for (const k of keys) {
      const d = Math.abs(a1.counts[k] - a2.counts[k]);
      if (d > maxDelta) maxDelta = d;
    }
    if (a1.counts.visibility !== a2.counts.visibility) sameVis = false;
    if (a1.counts.gust !== a2.counts.gust) sameGust = false;
    if (Math.abs(a1.counts.masterGain - a2.counts.masterGain) > 1e-15) sameMaster = false;
  }
  check('rain: visibility/gust/master identical over 600-frame sweep', sameVis && sameGust && sameMaster);
  check('rain: hiss + curtain gains identical to R9 across day/dusk/storm/mixed/state.gust (max Δ ≤ 1e-15)',
    maxDelta <= 1e-15, `maxDelta=${maxDelta}`);
  a1.dispose(); a2.dispose();
}

// 4. cue automation events for start/peak/end (R9-shared nodes only)
{
  const c1 = new Ctx(), c2 = new Ctx();
  const a1 = m9.createNightAudio({ context: c1, seed: 0x2468 });
  const a2 = m2.createNightAudio({ context: c2, seed: 0x2468 });
  a1.update(1 / 60, 0, { nightF: 1 }); a2.update(1 / 60, 0, { nightF: 1 });
  function sharedNodes(c) {
    const filters = c.nodes.filter((n) => n.kind === 'filter');
    return {
      chordFilter: filters.find((f) => f.type === 'lowpass' && f.Q.value === 0.8 && f.frequency.value === 320),
      swellF: filters.find((f) => f.type === 'bandpass' && f.frequency.value === 1400),
      chordO: c.nodes.filter((n) => n.kind === 'osc').slice(0, 6),
      chordG: c.nodes.filter((n) => n.kind === 'osc').slice(0, 6).map((o) => o.out[0]),
      drumO: c.nodes.filter((n) => n.kind === 'osc').slice(-3),
      drumG: c.nodes.filter((n) => n.kind === 'osc').slice(-3).map((o) => o.out[0]),
      swellG: filters.find((f) => f.type === 'bandpass' && f.frequency.value === 1400).out[0],
    };
  }
  const n1 = sharedNodes(c1), n2 = sharedNodes(c2);
  const kinds = ['start', 'peak', 'end', 'start', 'peak', 'end'];
  let same = true, detail = '';
  for (let k = 0; k < kinds.length; k++) {
    c1.currentTime = 2 + k * 2.1; c2.currentTime = 2 + k * 2.1;
    const r1 = a1.showCue(kinds[k]), r2 = a2.showCue(kinds[k]);
    if (r1 !== r2) { same = false; detail = `cue ${k} return ${r1} vs ${r2}`; break; }
  }
  const pairs = [
    ['chordFilter.frequency', n1.chordFilter.frequency.events, n2.chordFilter.frequency.events],
    ['swellF.frequency', n1.swellF.frequency.events, n2.swellF.frequency.events],
    ['swellG.gain', n1.swellG.gain.events, n2.swellG.gain.events],
  ];
  for (let i = 0; i < 6; i++) {
    pairs.push([`chordO${i}.frequency`, n1.chordO[i].frequency.events, n2.chordO[i].frequency.events]);
    pairs.push([`chordG${i}.gain`, n1.chordG[i].gain.events, n2.chordG[i].gain.events]);
  }
  for (let i = 0; i < 3; i++) {
    pairs.push([`drumO${i}.frequency`, n1.drumO[i].frequency.events, n2.drumO[i].frequency.events]);
    pairs.push([`drumG${i}.gain`, n1.drumG[i].gain.events, n2.drumG[i].gain.events]);
  }
  for (const [name, e1, e2] of pairs) {
    if (JSON.stringify(e1) !== JSON.stringify(e2)) { same = false; detail = `${name} differs (${e1.length} vs ${e2.length} events)`; break; }
  }
  check('cues: start/peak/end automation events identical to R9 on chord filter, 6 chord voices, 3 drums, swell',
    same, detail);
  check('cues: counts.lastCue sequence identical (2=peak,3=end after 6 cues)',
    a1.counts.lastCue === a2.counts.lastCue && a2.counts.lastCue === 3 && a2.counts.cues === 6);
  a1.dispose(); a2.dispose();
}

// 5. R9 node roles still exist in v2 (same filter params/types, same oscillator types)
{
  const c1 = new Ctx(), c2 = new Ctx();
  const a1 = m9.createNightAudio({ context: c1, seed: 1 });
  const a2 = m2.createNightAudio({ context: c2, seed: 1 });
  a1.update(1 / 60, 0, { nightF: 1 }); a2.update(1 / 60, 0, { nightF: 1 });
  const sig = (c) => c.nodes.map((n) => {
    if (n.kind === 'filter') return `filter:${n.type}:${n.frequency.value}:${n.Q.value}`;
    if (n.kind === 'osc') return `osc:${n.type}`;
    return n.kind;
  }).sort().join('\n');
  const s1 = sig(c1).split('\n').filter((x) => !x.startsWith('panner'));
  const s2 = sig(c2).split('\n');
  const counts = (arr, v) => arr.filter((x) => x === v).length;
  const need = [
    ['filter:highpass:650:0.7', counts(s1, 'filter:highpass:650:0.7')],
    ['filter:bandpass:2200:0.5', counts(s1, 'filter:bandpass:2200:0.5')],
    ['filter:lowpass:420:0.6', counts(s1, 'filter:lowpass:420:0.6')],
    ['filter:lowpass:120:0.7', counts(s1, 'filter:lowpass:120:0.7')],
    ['filter:lowpass:320:0.8', counts(s1, 'filter:lowpass:320:0.8')],
    ['filter:bandpass:1400:0.7', counts(s1, 'filter:bandpass:1400:0.7')],
    ['osc:triangle', counts(s1, 'osc:triangle')],
    ['osc:sawtooth', counts(s1, 'osc:sawtooth')],
    ['osc:sine', counts(s1, 'osc:sine')],
  ];
  let ok = true, detail = '';
  for (const [role, n] of need) {
    if (counts(s2, role) < n) { ok = false; detail = `${role}: R9 ${n}, v2 ${counts(s2, role)}`; break; }
  }
  check('graph roles: every R9 filter/oscillator role still present in v2 (superset)', ok, detail);
  a1.dispose(); a2.dispose();
}

const out = {
  ok: failures.length === 0,
  checks: checks.length, passed: checks.length - failures.length,
  failures,
};
console.log(JSON.stringify(out));
process.exit(failures.length === 0 ? 0 : 1);
