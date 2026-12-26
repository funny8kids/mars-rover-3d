#!/usr/bin/env node
// m6 × m5 cross-check: walks the REAL m5 night_show v3 director for 400 s at night with the real
// m6 night_audio v3 attached (opts.audio) + a stub fireworks handle (opts.fireworks), and verifies
// every 'firework' launch cue and 'burst' detonation cue m5 emits is accepted by the audio pool:
//   - all showCue calls return true, zero exceptions, zero node creation (109-node graph);
//   - audio.counts.cuesBurst === m5.counts.cuesFirework + m5.counts.cuesBurst;
//   - audio.counts.cues === m5.cues + m5.cuesPre + m5.cuesFirework + m5.cuesBurst;
//   - strength ranges: 'firework' = power×0.25 ∈ [0.2, 0.4], 'burst' = power ∈ [0.85, 1.5];
//   - all three programs produce bursts; AudioParam timeline valid; counters finite.
// Writes audits/m5_audio_cross.json; exits 0 on pass.
//
//   .scratch/node/bin/node .ultramath/smy3piz6g/m6/scripts/m5_audio_cross.mjs

import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
const SWARM = path.resolve(MEMBER, '..');
const AUDIO_SRC = path.join(MEMBER, 'out', 'night_audio.js');
const SHOW_SRC = path.join(SWARM, 'm5', 'out', 'night_show.js');
const AUDIT_DIR = path.join(MEMBER, 'audits');

let passCount = 0, failCount = 0;
const failures = [];
function check(name, cond, detail = '') {
  if (cond) passCount++;
  else { failCount++; failures.push(`FAIL  ${name}${detail ? ' :: ' + detail : ''}`); }
}
const fin = (v) => typeof v === 'number' && Number.isFinite(v);

if (!fs.existsSync(SHOW_SRC)) {
  console.log(JSON.stringify({ ok: false, skipped: true, reason: `m5 out not found at ${SHOW_SRC}` }));
  process.exit(2);
}
const { createNightAudio } = await import(pathToFileURL(AUDIO_SRC).href);
const showMod = await import(pathToFileURL(SHOW_SRC).href);
const { createNightShow } = showMod;

// minimal strict stub (same shape as the selftest/audit stub)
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
  constructor(ch, len, sr) { this.numberOfChannels = ch; this.length = len; this.sampleRate = sr; this._d = [new Float32Array(len)]; this.getChannelData = (i) => this._d[i]; }
}
class StubAudioContext {
  constructor() { this.sampleRate = 48000; this.currentTime = 0; this.state = 'running'; this.destination = {}; this.created = 0; this.nodes = []; this.buffers = []; }
  createGain() { return new StubGain(this); }
  createBiquadFilter() { return new StubFilter(this); }
  createBufferSource() { return new StubSource(this); }
  createOscillator() { return new StubOsc(this); }
  createStereoPanner() { return new StubPanner(this); }
  createBuffer(c, l, s) { const b = new StubBuffer(c, l, s); this.buffers.push(b); return b; }
  advance(d) { this.currentTime += d; }
}

const st = new StubAudioContext();
const audio = createNightAudio({ context: st, seed: 0x56A0D10 });
const calls = [];
const origShowCue = audio.showCue;
audio.showCue = function (kind, program, ...rest) {
  const ok = origShowCue.call(audio, kind, program, ...rest);
  calls.push([kind, program, rest.length > 0 ? rest[0] : undefined, ok === true, st.currentTime]);
  return ok;
};
const fwStub = { setShow() {}, launch() {}, burst() {} };
const show = createNightShow({ audio, fireworks: fwStub, env: { state: { nightF: 1 } } });
const nightState = { nightF: 1, duskF: 0, stormF: 0 };
let threw = null;
const totalFrames = 24000;   // 400 s @ 60 Hz
let t = 0;
try {
  for (let i = 0; i < totalFrames; i++) {
    t += 1 / 60;
    show.update(1 / 60, t, nightState);
    st.advance(1 / 60);
  }
} catch (e) { threw = e; }

check('m5 cross: 400 s walk (24,000 frames) never throws', threw === null, threw && String(threw));
const sc = show.counts, ac = audio.counts;
const nFW = calls.filter((c) => c[0] === 'firework').length;
const nBU = calls.filter((c) => c[0] === 'burst').length;
const nPre = calls.filter((c) => c[0] === 'pre').length;
const nStart = calls.filter((c) => c[0] === 'start').length;
const nPeak = calls.filter((c) => c[0] === 'peak').length;
const nEnd = calls.filter((c) => c[0] === 'end').length;
check('m5 cross: m5 emitted fireworks cues (firework launches + burst detonations + pre/start/peak/end)',
  nFW > 0 && nBU > 0 && nFW === sc.cuesFirework && nBU === sc.cuesBurst && nFW === nBU
  && nPre === sc.cuesPre && nStart === sc.cuesStart && nPeak === sc.cuesPeak && nEnd === sc.cuesEnd
  && nStart + nPeak + nEnd === sc.cues,
  JSON.stringify({ nFW, nBU, nPre, nStart, nPeak, nEnd, sc }));
check('m5 cross: every audio.showCue call from m5 returned true', calls.every((c) => c[3] === true),
  JSON.stringify(calls.filter((c) => !c[3]).slice(0, 3)));
check('m5 cross: audio.cuesBurst === cuesFirework + cuesBurst (all firework + burst cues hit the pool)',
  ac.cuesBurst === nFW + nBU && ac.bursts === nFW + nBU && ac.cuesBurst === ac.bursts,
  JSON.stringify({ audioCuesBurst: ac.cuesBurst, bursts: ac.bursts, nFW, nBU }));
check('m5 cross: audio.cues === start + peak + end + pre + firework + burst calls',
  ac.cues === nStart + nPeak + nEnd + nPre + nFW + nBU && ac.cues === calls.length,
  JSON.stringify({ audioCues: ac.cues, calls: calls.length }));
const sFW = calls.filter((c) => c[0] === 'firework').map((c) => c[2]);
const sBU = calls.filter((c) => c[0] === 'burst').map((c) => c[2]);
check('m5 cross: launch strength = power×0.25 ∈ [0.2, 0.4]; detonation strength = power ∈ [0.85, 1.5]',
  sFW.length > 0 && sFW.every((s) => fin(s) && s >= 0.2 - 1e-9 && s <= 0.375 + 1e-9)
  && sBU.length > 0 && sBU.every((s) => fin(s) && s >= 0.9 - 1e-9 && s <= 1.5 + 1e-9),
  JSON.stringify({ fw: [Math.min(...sFW), Math.max(...sFW)], bu: [Math.min(...sBU), Math.max(...sBU)] }));
check('m5 cross: all three programs (0/1/2) drive bursts; burstsA+B+C === bursts; crackles 0',
  ac.burstsA > 0 && ac.burstsB > 0 && ac.burstsC > 0 && ac.burstsA + ac.burstsB + ac.burstsC === ac.bursts
  && ac.burstCrackles === 0, JSON.stringify({ A: ac.burstsA, B: ac.burstsB, C: ac.burstsC }));
check('m5 cross: fixed 157-node graph (zero nodes created over 400 s), 61 counts keys finite',
  st.created === 157 && ac.nodes === 157 && ac.available === true
  && Object.keys(ac).length === 61 && Object.values(ac).every((v) => typeof v === 'boolean' || fin(v)));
check('m5 cross: R10 show cues intact (peak === cuesPeak, end === cuesEnd, lastCue in R11 vocabulary)',
  nPeak === sc.cuesPeak && nEnd === sc.cuesEnd && [1, 2, 3, 4, 11, 12, 13, 21, 22, 23].includes(ac.lastCue),
  JSON.stringify({ lastCue: ac.lastCue, peak: nPeak, end: nEnd }));
// timeline validity on all params (cancel-aware non-decreasing active times, exp > 0, t ≥ 0)
let order = 0, neg = 0, nonPos = 0, nonFinite = 0, events = 0;
for (const n of st.nodes) {
  for (const key of ['gain', 'frequency', 'Q', 'pan', 'playbackRate']) {
    const p = n[key];
    if (!p || !p.events) continue;
    let active = [];
    for (const e of p.events) {
      if (e[0] === 'cancel') { active = active.filter((ev) => ev[2] < e[1] - 1e-12); continue; }
      events++;
      if (!fin(e[1]) || !fin(e[2])) { nonFinite++; continue; }
      if (e[0] === 'exp' && !(e[1] > 0)) nonPos++;
      if (e[2] < 0) neg++;
      const last = active.length ? active[active.length - 1][2] : -Infinity;
      if (e[2] < last - 1e-9) order++;
      active.push(e);
    }
  }
}
check('m5 cross: AudioParam timeline valid across 400 s (order/negative/nonpos/nonfinite all 0)',
  order === 0 && neg === 0 && nonPos === 0 && nonFinite === 0, JSON.stringify({ order, neg, nonPos, nonFinite, events }));
audio.dispose();
check('m5 cross: dispose stops 54 persistent sources/oscillators, 11 panners disconnected',
  st.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc')).every((n) => n.stops.length === 1)
  && st.nodes.filter((n) => n.kind === 'panner').every((n) => n.out.length === 0));

// voice-pool headroom: burst-family calls take voices round-robin; a voice is reused every 8 calls.
// Check no reuse happens while a shell could still be sounding (max profile dur 2.45 s).
const burstTimes = calls.filter((c) => c[0] === 'firework' || c[0] === 'burst').map((c) => c[4]);
let minReuse = Infinity;
for (let i = 8; i < burstTimes.length; i++) minReuse = Math.min(minReuse, burstTimes[i] - burstTimes[i - 8]);
check('m5 cross: no burst voice reused while a shell tail could sound (min 8-voice reuse interval ≥ 2.45 s)',
  burstTimes.length > 16 && minReuse >= 2.45, `minReuse=${minReuse.toFixed(3)} over ${burstTimes.length} burst cues`);

const summary = {
  ok: failCount === 0, checks: passCount + failCount, passed: passCount, failed: failCount,
  m5: { counts: sc, cues: { firework: nFW, burst: nBU, pre: nPre, start: nStart, peak: nPeak, end: nEnd } },
  audio: { counts: ac, nodes: st.created, events, burstCues: burstTimes.length, minVoiceReuseSec: Number(minReuse.toFixed(4)) },
  failures,
};
fs.mkdirSync(AUDIT_DIR, { recursive: true });
fs.writeFileSync(path.join(AUDIT_DIR, 'm5_audio_cross.json'), JSON.stringify(summary, null, 2) + '\n');
if (failures.length) console.error(failures.join('\n'));
console.log(`m5_audio_cross: ${passCount}/${passCount + failCount} checks passed, failed=${failCount}`);
console.log(JSON.stringify({ ok: summary.ok, checks: summary.checks, passed: summary.passed, failed: summary.failed, firework: nFW, burst: nBU }));
process.exit(failCount === 0 ? 0 : 1);
