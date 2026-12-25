#!/usr/bin/env node
// m4/m5 integration probe: replay m5 night_show v2's audio cue sequence for 3 program cycles
// against out/night_audio.js with a live stub context (no browser).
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
  createGain() { return new G(this); }
  createBiquadFilter() { return new F(this); }
  createBufferSource() { return new S(this); }
  createOscillator() { return new O(this); }
  createStereoPanner() { return new Pan(this); }
  createBuffer(ch, l, sr) { return new B(ch, l, sr); }
}

const ctx = new Ctx();
const audio = createNightAudio({ context: ctx, seed: 0x20770915 });
// m5 capability probe
const canPre = audio.showCuePre === true || (Array.isArray(audio.showCueKinds) && audio.showCueKinds.includes('pre'));
const log = [];
let t = 0;
for (let cycle = 0; cycle < 3; cycle++) {
  const program = cycle; // 0 A / 1 B / 2 C
  ctx.currentTime = t; audio.update(1 / 60, t, { nightF: 1 }); t += 1 / 60;
  // pre window: 3 s before show start
  if (canPre) log.push({ cycle, kind: 'pre', ok: audio.showCue('pre', program), code: audio.counts.lastCue });
  ctx.currentTime = t;
  log.push({ cycle, kind: 'start', ok: audio.showCue('start', program), code: audio.counts.lastCue });
  ctx.currentTime = t + 20;
  log.push({ cycle, kind: 'peak', ok: audio.showCue('peak', program), code: audio.counts.lastCue });
  ctx.currentTime = t + 28;
  log.push({ cycle, kind: 'end', ok: audio.showCue('end', program), code: audio.counts.lastCue });
  t += 120;
}
const expect = [
  ['pre', 4], ['start', 11], ['peak', 2], ['end', 3],
  ['pre', 4], ['start', 12], ['peak', 2], ['end', 3],
  ['pre', 4], ['start', 13], ['peak', 2], ['end', 3],
];
let ok = canPre && log.length === expect.length && ctx.created === 61;
for (let i = 0; i < expect.length && ok; i++) {
  if (!log[i].ok || log[i].kind !== expect[i][0] || log[i].code !== expect[i][1]) ok = false;
}
const out = {
  ok,
  canPre, showCuePre: audio.showCuePre, showCueKinds: audio.showCueKinds,
  nodes: ctx.created,
  counts: { cues: audio.counts.cues, cuesPre: audio.counts.cuesPre, cuesA: audio.counts.cuesA, cuesB: audio.counts.cuesB, cuesC: audio.counts.cuesC, cuesStart: audio.counts.cuesStart, cuesPeak: audio.counts.cuesPeak, cuesEnd: audio.counts.cuesEnd },
  log: log.map((x) => `${x.cycle}:${x.kind}->${x.code}${x.ok ? '' : '(FAIL)'}`),
};
audio.dispose();
console.log(JSON.stringify(out));
process.exit(ok ? 0 : 1);
