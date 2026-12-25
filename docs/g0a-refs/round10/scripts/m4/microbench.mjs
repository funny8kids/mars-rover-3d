#!/usr/bin/env node
// m4 (R10) microbenchmark: per-update and per-event JS scheduling cost in Node with a
// record-free WebAudio stub (not a real browser; lower bound on JS-side cost).
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const { createNightAudio } = await import(pathToFileURL(path.resolve(HERE, '../out/night_audio.js')).href);
class P { constructor(v = 0) { this.value = v; } setValueAtTime(v) { this.value = v; return this; } linearRampToValueAtTime(v) { this.value = v; return this; } exponentialRampToValueAtTime(v) { this.value = v; return this; } setTargetAtTime(v) { this.value = v; return this; } cancelScheduledValues() { return this; } }
class N { constructor(c, k) { this.ctx = c; this.kind = k; this.out = []; c.nodes.push(this); c.created++; } connect(d) { this.out.push(d); return d; } disconnect() {} }
class G extends N { constructor(c) { super(c, 'gain'); this.gain = new P(1); } }
class F extends N { constructor(c) { super(c, 'filter'); this.type = 'lowpass'; this.frequency = new P(350); this.Q = new P(1); this.gain = new P(0); } }
class S extends N { constructor(c) { super(c, 'source'); this.buffer = null; this.loop = false; this.playbackRate = new P(1); } start() {} stop() {} }
class O extends N { constructor(c) { super(c, 'osc'); this.type = 'sine'; this.frequency = new P(440); this.detune = new P(0); } start() {} stop() {} }
class Pan extends N { constructor(c) { super(c, 'panner'); this.pan = new P(0); } }
class B { constructor(ch, l, sr) { this.numberOfChannels = ch; this.length = l; this.sampleRate = sr; this._d = [new Float32Array(l)]; } getChannelData() { return this._d[0]; } }
class Ctx {
  constructor() { this.sampleRate = 48000; this.currentTime = 0; this.state = 'running'; this.destination = { connect() {}, disconnect() {} }; this.created = 0; this.nodes = []; }
  createGain() { return new G(this); } createBiquadFilter() { return new F(this); } createBufferSource() { return new S(this); }
  createOscillator() { return new O(this); } createStereoPanner() { return new Pan(this); } createBuffer(ch, l, sr) { return new B(ch, l, sr); }
}
const ctx = new Ctx();
const a = createNightAudio({ context: ctx, seed: 1 });
a.update(1 / 60, 0, { nightF: 1 });
const UPD = 200000;
let t0 = process.hrtime.bigint();
for (let i = 0; i < UPD; i++) { a.update(1 / 60, i / 60, { nightF: 1 }); }
const updMs = Number(process.hrtime.bigint() - t0) / 1e6;
const M = 20000;
const forms = ['roll', 'near', 'far'];
t0 = process.hrtime.bigint();
for (let i = 0; i < M; i++) { ctx.currentTime = 1 + i * 0.01; a.thunder(0.8, forms[i % 3], ((i % 5) - 2) * 0.3); }
const thrMs = Number(process.hrtime.bigint() - t0) / 1e6;
const K = 5000;
const cues = ['start', 'peak', 'end', 'pre', 'A', 'B', 'C'];
t0 = process.hrtime.bigint();
for (let i = 0; i < K; i++) { ctx.currentTime = 1000 + i * 0.01; a.showCue(cues[i % 7]); }
const cueMs = Number(process.hrtime.bigint() - t0) / 1e6;
console.log(JSON.stringify({
  ok: ctx.created === 61,
  update: { calls: UPD, totalMs: +updMs.toFixed(1), nsPerCall: +((updMs * 1e6) / UPD).toFixed(1) },
  thunder: { calls: M, totalMs: +thrMs.toFixed(1), usPerCall: +((thrMs * 1000) / M).toFixed(2) },
  cue: { calls: K, totalMs: +cueMs.toFixed(1), usPerCall: +((cueMs * 1000) / K).toFixed(2) },
  nodes: ctx.created,
}));
a.dispose();
