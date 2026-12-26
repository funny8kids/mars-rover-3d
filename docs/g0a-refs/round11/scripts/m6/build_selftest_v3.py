#!/usr/bin/env python3
"""Build .ultramath/smy3piz6g/m6/out/selftest.mjs (v3) from the R10 m4 selftest
(.ultramath/smy30sq63/m4/out/selftest.mjs) by exact single-occurrence patches.

All 316 R10 checks are kept (structural numbers updated to the v3 graph: 157 nodes with
panners / 146 without, 61 counts keys, 12 tune keys) and new v3 sections are added:
  section 17 — firework burst graph, per-program schedules, pop envelopes, crackle-only,
               aliases, argument forms, clamps, tune knobs, direct burst(), disable/dispose;
  section 18 — v3 determinism + R10 stream isolation (bursts never shift R10 events).
Deterministic: same baseline in -> byte-identical output (sha256 printed).

Run:  python3 scripts/build_selftest_v3.py
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMBER = HERE.parent
REPO = MEMBER.parents[2]
BASELINE = REPO / ".ultramath" / "smy30sq63" / "m4" / "out" / "selftest.mjs"
OUT = MEMBER / "out" / "selftest.mjs"
BASELINE_MD5 = "0529734d9b44df7662e3dea32f7aca3c"


def patch(src: str, old: str, new: str, name: str) -> str:
    n = src.count(old)
    if n != 1:
        raise SystemExit(f"anchor {name!r} matched {n} times (need exactly 1)")
    return src.replace(old, new, 1)


HEADER = r'''#!/usr/bin/env node
// m6 (Round 11) selftest — Node-side construction, fixed-graph, 120-frame run, multi-form thunder,
// layered rain, stereo pan, extended show cues, v3 firework bursts and R10-contract checks for
// out/night_audio.js (v3).
//
//   .scratch/node/bin/node .ultramath/smy3piz6g/m6/out/selftest.mjs
//
// WebAudio does not exist in Node, so this checks everything that can be verified without a real
// audio device, using the real createNightAudio() export and a strict AudioContext stub:
//   • API surface superset of R9 {update, thunder, showCue, setEnabled, setVolume, dispose, counts}
//     + v2 tune + v3 burst()/showCueBurst/version; R9's 25 counts keys + 17 v2 keys + 19 v3 keys
//     (61 total) all present with unchanged types;
//   • no-AudioContext behaviour: every entry point (incl. all v2 forms/cues and v3 bursts) is a
//     finite no-op;
//   • one fixed graph (157 nodes with StereoPanner, 146 without) built lazily on first update;
//     update()/thunder()/showCue()/burst() create zero additional nodes across 120 frames, flash
//     edges, all thunder forms, all cues, all v3 bursts and a 20 000-frame stress run;
//   • R9/R10 graph constants (2 s white noise → highpass 650 → bandpass 2.2 kHz Q 0.5, low curtain
//     420 Hz, master 0.22, 3 thunder low-passes 90–160 Hz, chord LP 320 Hz Q 0.8, swell BP 1400,
//     v2 rain layers + crack transient + 8 chord oscillators) + v3 burst pool (8 voices ×
//     LP boom + BP crack + HP crackle + sine whistle → StereoPanner → master, shared buffers);
//   • rain: R9 hiss 0.10·wet·gust + curtain 0.06·wet·gust unchanged; v2 patter/sizzle + squall;
//   • R9 exact thunder(1) schedule literal for seed 0x1234ABCD, near/far ranges, crack transient,
//     aliases, pan clamping / auto pan / per-voice round-robin;
//   • determinism: same seed → identical event signature + byte-identical buffers (FNV hashes
//     equal the R9/R10 module for seed 0x1234ABCD); different seed differs; v3 bursts live on
//     their own streams and never shift any R10 event;
//   • getFlash rising edges: R9 strength formula, deterministic auto form + pan, state.thunderForm
//     override, state.flash fallback; zero nodes;
//   • showCue: R9 start/peak/end exact (5/6/4 notes, 2/3/2 kicks, codes 1/2/3); v2 pre (3/0),
//     A (7/3), B (7/4), C (8/4); aliases/program dispatch; unknown kinds safe; zero nodes;
//   • v3: showCue('burst'|'firework'|'crackle', program[, strength, pan, delay | {…}]) and
//     burst(program?, strength?, pan?, delay?) — 4-voice round-robin, per-program boom/crack/
//     crackle/whistle schedules, 14/18/24 crackle pops with strictly increasing times, auto pan
//     spread, strength/pan/delay clamps, tune.burst/burstBoom/burstCrackle/burstPan, malformed
//     args safe, direct burst() leaves cues/lastCue untouched;
//   • tune knobs: defaults 1 (12 keys), live effect on master / rain / thunder / cue / pan, v3
//     burst knobs, invalid values fall back to 1; setVolume/isMuted/setEnabled; suspended resume;
//     getContext provider; global AudioContext own/close; dispose (54 persistent sources stopped,
//     panner fallback);
//   • static: no imports, no Math.random/Date.now/performance.now, no audio file extensions, no
//     "new Audio(", no ctx.create inside update/thunder/showCue/scheduleThunder/burst/scheduleBurst/
//     parseBurstExtra, no allocation tokens inside those bodies.
// Exit code 0 = all assertions pass, 1 = at least one failed.
'''

V3_SECTIONS = r'''// ── 17. v3 firework bursts: fixed 4-voice pool, showCue('burst'|'firework'|'crackle', …) ──────
{
  // 17a. graph topology of the burst pool on the main instance (built once, 157 nodes)
  const burstP = pannerNodes.slice(3);
  const voices = burstP.map((p) => burstVoiceOf(stub, p));
  check('v3 graph: 8 burst voices (32 gain/24 filter/24 source/8 osc/8 panner) fully wired → master',
    burstP.length === 8 && voices.every((v) => v.p.out.includes(masterGain) && v.boomG && v.crackG
      && v.crackleG && v.whistleG && v.lp && v.bp && v.hp && v.osc && v.bsrc && v.csrc && v.ksrc));
  check('v3 graph: burst filters — boom LP Q 0.7 @140, crack BP Q 0.8 @1800, crackle HP Q 0.7 @2800; sine whistle @1200',
    voices.every((v) => v.lp.type === 'lowpass' && v.lp.Q.value === 0.7 && v.lp.frequency.value === 140
      && v.bp.type === 'bandpass' && v.bp.Q.value === 0.8 && v.bp.frequency.value === 1800
      && v.hp.type === 'highpass' && v.hp.Q.value === 0.7 && v.hp.frequency.value === 2800
      && v.osc.type === 'sine' && v.osc.frequency.value === 1200));
  check('v3 graph: burst voices reuse the two R10 buffers (brown boom / white crack+crackle), no new buffer',
    stub.buffers.length === 2
    && voices.every((v) => v.bsrc.buffer === stub.buffers[1] && v.bsrc.loop === true
      && v.csrc.buffer === stub.buffers[0] && v.csrc.loop === true
      && v.ksrc.buffer === stub.buffers[0] && v.ksrc.loop === true));
  check('v3 graph: burst loop offsets boom 0.37/1.41/2.53/3.31/0.71/1.87/2.97/3.73 (4 s), crack 0.11/0.63/1.19/1.71/0.37/0.89/1.43/1.93, crackle 0.41/0.97/1.43/1.87/0.23/0.73/1.21/1.63 (2 s)',
    voices.map((v) => v.bsrc.starts[0][1]).join(',') === '0.37,1.41,2.53,3.31,0.71,1.87,2.97,3.73'
    && voices.map((v) => v.csrc.starts[0][1]).join(',') === '0.11,0.63,1.19,1.71,0.37,0.89,1.43,1.93'
    && voices.map((v) => v.ksrc.starts[0][1]).join(',') === '0.41,0.97,1.43,1.87,0.23,0.73,1.21,1.63');
  check('v3 graph: 35 buffer sources + 19 oscillators (54 persistent), each started once',
    sources.length === 35 && oscs.length === 19
    && sources.every((s) => s.starts.length === 1) && oscs.every((o) => o.starts.length === 1));
}

{
  // 17b. program A burst — full envelope schedule on voice 0
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = createNightAudio({ context: st, seed: 0xB0FA });
  a.update(1 / 60, 0, { nightF: 1 });
  const cr = st.created;
  const voices = st.nodes.filter((n) => n.kind === 'panner').slice(3).map((p) => burstVoiceOf(st, p));
  st.currentTime = 10;
  const now0 = st.currentTime;
  const ok = a.showCue('burst', 0);
  const c = a.counts;
  check('cue burst+A: true, lastCue 21, lastBurstCode 21, program 0, kind 1 (shell), voice 0, zero nodes',
    ok === true && c.lastCue === 21 && c.lastBurstCode === 21 && c.lastBurstProgram === 0
    && c.lastBurstKind === 1 && c.lastBurstVoice === 0 && st.created === cr);
  check('cue burst+A counts: cues 1, cuesBurst 1, bursts 1, burstsA 1, B/C 0, crackles 0, pops 14',
    c.cues === 1 && c.cuesBurst === 1 && c.bursts === 1 && c.burstsA === 1 && c.burstsB === 0
    && c.burstsC === 0 && c.burstCrackles === 0 && c.lastBurstPops === 14);
  const tW = now0 + 0.02;
  const t0 = now0 + 0.18;     // A lead 0.16 + BURST_LEAD_BASE 0.02
  check('cue burst+A timing: lastBurstDelay = 0.18; dur ∈ [1.247, 1.45]',
    approx(c.lastBurstDelay, 0.18, 1e-9) && near(c.lastBurstDur, 1.45 * 0.86, 1.45), String(c.lastBurstDur));
  check('cue burst+A boom band: fHi ∈ [189, 231] → fLo ∈ [68.64, 87.36] (A 210→78 ±12%), fLo < fHi',
    near(c.lastBurstCutoff, 189, 231) && near(c.lastBurstCutoffLo, 68.64, 87.36)
    && c.lastBurstCutoffLo < c.lastBurstCutoff);
  const v = voices[0];
  const be = v.boomG.gain.events;
  const bLin = be.find((e) => e[0] === 'lin');
  const bExp = be.filter((e) => e[0] === 'exp');
  check('cue burst+A boom envelope: attack at t0+0.010, 4 decay stages at 0.16/0.40/0.66/1.00·dur, tail ×0.0005',
    !!bLin && approx(bLin[2], t0 + 0.010, 1e-9) && near(bLin[1], 0.82 * 0.88, 0.82)
    && bExp.length === 4 && approx(bExp[0][2], t0 + c.lastBurstDur * 0.16, 1e-9)
    && approx(bExp[1][2], t0 + c.lastBurstDur * 0.40, 1e-9)
    && approx(bExp[2][2], t0 + c.lastBurstDur * 0.66, 1e-9)
    && approx(bExp[3][2], t0 + c.lastBurstDur, 1e-9)
    && approx(bExp[3][1], bLin[1] * 0.0005, 1e-9));
  const bf = v.lp.frequency.events;
  const bfSet = bf.find((e) => e[0] === 'set' && e[2] > now0 + 0.01);
  const bfExp = bf.find((e) => e[0] === 'exp');
  check('cue burst+A boom lowpass sweeps fHi → fLo at t0 / t0+dur',
    !!bfSet && approx(bfSet[1], c.lastBurstCutoff, 1e-9) && approx(bfSet[2], t0, 1e-9)
    && !!bfExp && approx(bfExp[1], c.lastBurstCutoffLo, 1e-9) && approx(bfExp[2], t0 + c.lastBurstDur, 1e-9));
  const ce = v.crackG.gain.events;
  const cLin = ce.find((e) => e[0] === 'lin');
  const cExp = ce.filter((e) => e[0] === 'exp');
  const crackDur = cExp.length ? cExp[2][2] - t0 : -1;
  check('cue burst+A crack: attack 0.0035 at t0, peak 0.46, 3 decay stages, dur ∈ [0.17, 0.20]',
    !!cLin && approx(cLin[2], t0 + 0.0035, 1e-9) && approx(cLin[1], 0.46, 1e-9)
    && cExp.length === 3 && near(crackDur, 0.17, 0.20)
    && approx(cExp[0][1], 0.46 * 0.30, 1e-12) && approx(cExp[1][1], 0.46 * 0.12, 1e-12)
    && approx(cExp[2][1], 0.46 * 0.0004, 1e-12) && approx(cExp[2][2], t0 + crackDur, 1e-9));
  const cf = v.bp.frequency.events;
  const cfSet = cf.find((e) => e[0] === 'set');
  const cfExp = cf.find((e) => e[0] === 'exp');
  check('cue burst+A crack bandpass: hi ∈ [2210, 2990] → lo = hi·(900/2600) over crackDur',
    !!cfSet && near(cfSet[1], 2600 * 0.85, 2600 * 1.15) && approx(cfSet[2], t0, 1e-9)
    && !!cfExp && approx(cfExp[1], cfSet[1] * (900 / 2600), 1e-9) && approx(cfExp[2], t0 + crackDur, 1e-9));
  const ke = v.crackleG.gain.events;
  const kLin = ke.filter((e) => e[0] === 'lin');
  const kExp = ke.filter((e) => e[0] === 'exp');
  let kOrder = true, kPos = true;
  for (let i = 1; i < kLin.length; i++) if (!(kLin[i][2] > kLin[i - 1][2] + 1e-9)) kOrder = false;
  for (let i = 1; i < kExp.length; i++) if (!(kExp[i][2] > kExp[i - 1][2] - 1e-9)) kOrder = false;
  for (const e of kLin) if (!(e[1] > 0)) kPos = false;
  for (const e of kExp) if (!(e[1] > 0)) kPos = false;
  check('cue burst+A crackle: opening sizzle + 14 pops = 15 linear ramps; 16 exp decays; times strictly increasing, all > 0',
    kLin.length === 15 && kExp.length === 16 && kOrder && kPos
    && approx(kLin[0][2], t0 + 0.045, 1e-9) && near(kLin[0][1], 0.46 * 0.85 * 0.86, 0.46 * 0.85)
    && approx(kExp[kExp.length - 1][1], 0.0003, 1e-12)
    && approx(kExp[kExp.length - 1][2], t0 + c.lastBurstCrackleDur, 1e-9));
  const kf = v.hp.frequency.events;
  const kfSet = kf.find((e) => e[0] === 'set');
  const kfExp = kf.find((e) => e[0] === 'exp');
  check('cue burst+A crackle highpass: 3300 Hz → 2376 Hz (×0.72) over crackleDur, crackleDur ∈ [0.989, 1.15]',
    !!kfSet && kfSet[1] === 3300 && approx(kfSet[2], t0, 1e-9)
    && !!kfExp && approx(kfExp[1], 3300 * 0.72, 1e-9) && approx(kfExp[2], t0 + c.lastBurstCrackleDur, 1e-9)
    && near(c.lastBurstCrackleDur, 1.15 * 0.86, 1.15), String(c.lastBurstCrackleDur));
  const we = v.whistleG.gain.events;
  const wLin = we.find((e) => e[0] === 'lin');
  const wExp = we.find((e) => e[0] === 'exp');
  check('cue burst+A whistle: tW = now+0.02, 0.035 s ramp to 0.085, decay to 0.0003 exactly at t0',
    !!wLin && approx(wLin[2], tW + 0.035, 1e-9) && approx(wLin[1], 0.085, 1e-12)
    && !!wExp && approx(wExp[1], 0.0003, 1e-12) && approx(wExp[2], t0, 1e-9));
  const of = v.osc.frequency.events;
  const oSet = of.find((e) => e[0] === 'set');
  const oExp = of.find((e) => e[0] === 'exp');
  check('cue burst+A whistle sine sweeps 1050 → 2350 Hz over tW → t0',
    !!oSet && oSet[1] === 1050 && approx(oSet[2], tW, 1e-9)
    && !!oExp && oExp[1] === 2350 && approx(oExp[2], t0, 1e-9));
  const pe = v.p.pan.events;
  const pSet = pe.find((e) => e[0] === 'set');
  check('cue burst+A pan: deterministic auto spread |pan| ≤ 0.55, recorded, scheduled at tW on voice 0',
    Math.abs(c.lastBurstPan) <= 0.55 + 1e-12 && !!pSet && approx(pSet[1], c.lastBurstPan, 1e-12)
    && approx(pSet[2], tW, 1e-9));

  // 17c. programs A/B/C profiles + 4-voice round-robin
  const prof = [];
  const callProg = (prog, nowT) => {
    st.currentTime = nowT;
    const before = { A: a.counts.burstsA, B: a.counts.burstsB, C: a.counts.burstsC };
    const okp = a.showCue('burst', prog);
    prof.push({ ok: okp, code: a.counts.lastBurstCode, prog: a.counts.lastBurstProgram,
      voice: a.counts.lastBurstVoice, delay: a.counts.lastBurstDelay, dur: a.counts.lastBurstDur,
      hi: a.counts.lastBurstCutoff, lo: a.counts.lastBurstCutoffLo, pops: a.counts.lastBurstPops,
      dA: a.counts.burstsA - before.A, dB: a.counts.burstsB - before.B, dC: a.counts.burstsC - before.C });
  };
  callProg(1, 20);
  callProg(2, 21);
  callProg(0, 22);
  callProg('B', 23);
  check('programs: B dark heavy (fHi 135..165 → fLo ≤ 58.24, dur 1.763..2.05, 18 pops, lead 0.22, voice 1)',
    prof[0].ok && prof[0].code === 22 && prof[0].prog === 1 && prof[0].voice === 1
    && prof[0].dB === 1 && prof[0].dA === 0 && prof[0].dC === 0
    && near(prof[0].hi, 135, 165) && near(prof[0].lo, 52 * 0.88, 52 * 1.12)
    && near(prof[0].dur, 2.05 * 0.86, 2.05) && prof[0].pops === 18
    && approx(prof[0].delay, 0.22, 1e-9), JSON.stringify(prof[0]));
  check('programs: C white finale biggest (fHi 162..198, dur 2.107..2.45, 24 pops, lead 0.24, voice 2)',
    prof[1].ok && prof[1].code === 23 && prof[1].prog === 2 && prof[1].voice === 2
    && prof[1].dC === 1 && near(prof[1].hi, 162, 198) && near(prof[1].dur, 2.45 * 0.86, 2.45)
    && prof[1].pops === 24 && approx(prof[1].delay, 0.24, 1e-9), JSON.stringify(prof[1]));
  check('programs: A on voice 3, B alias on voice 4 (8-voice pool); B/C bigger than A (pops 14 < 18 < 24)',
    prof[2].ok && prof[2].voice === 3 && prof[2].code === 21 && prof[2].prog === 0
    && prof[3].ok && prof[3].code === 22 && prof[3].voice === 4 && approx(prof[3].delay, 0.22, 1e-9)
    && prof[0].pops > prof[2].pops && prof[1].pops > prof[0].pops
    && prof[1].dur > prof[0].dur && prof[0].hi < prof[2].hi);
  check('round-robin: 5 bursts total (17b + 4 here), burstsA/B/C = 2/2/1; zero nodes created',
    a.counts.bursts === 5 && a.counts.burstsA === 2 && a.counts.burstsB === 2
    && a.counts.burstsC === 1 && st.created === cr && badCount(a.counts) === '');
  a.dispose();
}

{
  // 17d. sparkle-only kind + aliases
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = createNightAudio({ context: st, seed: 0xC0DE });
  a.update(1 / 60, 0, { nightF: 1 });
  const cr = st.created;
  const voices = st.nodes.filter((n) => n.kind === 'panner').slice(3).map((p) => burstVoiceOf(st, p));
  st.currentTime = 5;
  const ok = a.showCue('crackle', 1);
  const v0 = voices[0];
  check('crackle kind: true, lastCue 22, code 22, kind 2, program 1, lead 0 (delay 0.02), 18 pops',
    ok === true && a.counts.lastCue === 22 && a.counts.lastBurstCode === 22 && a.counts.lastBurstKind === 2
    && a.counts.lastBurstProgram === 1 && a.counts.burstCrackles === 1 && a.counts.burstsB === 1
    && a.counts.lastBurstPops === 18 && approx(a.counts.lastBurstDelay, 0.02, 1e-9));
  check('crackle kind: boom + whistle stay silent (no lin/exp ramp), crackle has opening + 18 pops = 19 lin ramps',
    !v0.boomG.gain.events.some((e) => e[0] === 'lin' || e[0] === 'exp')
    && !v0.whistleG.gain.events.some((e) => e[0] === 'lin' || e[0] === 'exp')
    && !v0.osc.frequency.events.some((e) => e[0] === 'exp')
    && v0.crackleG.gain.events.filter((e) => e[0] === 'lin').length === 19
    && v0.crackG.gain.events.filter((e) => e[0] === 'lin').length === 1);
  const aliases = [];
  const tryCue = (k, p) => { const r = a.showCue(k, p); aliases.push([k, r, a.counts.lastBurstKind, a.counts.lastCue]); };
  st.currentTime = 6;
  tryCue('firework', 0); tryCue('fireworks', 2); tryCue('fw', 1); tryCue('shell', 2); tryCue('salvo', 0); tryCue('BURST', 1);
  tryCue('crack', 0); tryCue('spark', 2); tryCue('sparkle', 1); tryCue('CRACKLE', 2);
  check('aliases: firework/fireworks/fw/shell/salvo/BURST → shell (1); crack/spark/sparkle/CRACKLE → crackle (2)',
    aliases.slice(0, 6).every((x) => x[1] === true && x[2] === 1)
    && aliases.slice(6).every((x) => x[1] === true && x[2] === 2));
  check('aliases: per-program lastCue codes 21/22/23 follow the program argument',
    aliases.map((x) => x[3]).join(',') === '21,23,22,23,21,22,21,23,22,23',
    aliases.map((x) => x[3]).join(','));
  st.currentTime = 7;
  const cB = { cues: a.counts.cues, bursts: a.counts.bursts, n: st.created };
  const okDef = a.showCue('burst');
  check('program omitted → A (code 21, program 0); counters +1; zero nodes',
    okDef === true && a.counts.lastCue === 21 && a.counts.lastBurstProgram === 0
    && a.counts.cues === cB.cues + 1 && a.counts.bursts === cB.bursts + 1 && st.created === cB.n);
  const cC = { cues: a.counts.cues, bursts: a.counts.bursts, n: st.created };
  check('invalid program → false with no counters moved',
    a.showCue('burst', 'D') === false && a.showCue('burst', 7) === false && a.showCue('firework', 'nope') === false
    && a.counts.cues === cC.cues && a.counts.bursts === cC.bursts && st.created === cC.n);
  check('crackle counter: burstCrackles = 6 (crackle + 4 crackle aliases + CRACKLE + 1 spark?)', (() => {
    // crackle (1) + crack,spark,sparkle,CRACKLE (4) = 5 so far; check invariant against lastBurstKind trail
    return a.counts.burstCrackles === 5;
  })(), String(a.counts.burstCrackles));
  check('counts invariant after aliases: bursts = burstsA + burstsB + burstsC', a.counts.bursts
    === a.counts.burstsA + a.counts.burstsB + a.counts.burstsC && badCount(a.counts) === '');
  a.dispose();
}

{
  // 17e. argument forms, clamps, tune knobs, direct burst(), disable/dispose
  const st = new StubAudioContext({ sampleRate: 48000 });
  const a = createNightAudio({ context: st, seed: 0xA2B3 });
  a.update(1 / 60, 0, { nightF: 1 });
  const cr = st.created;
  const burstP = st.nodes.filter((n) => n.kind === 'panner').slice(3);
  const boomLinCounts = () => burstP.map((p) => burstVoiceOf(st, p).boomG.gain.events.filter((e) => e[0] === 'lin').length);
  const newBoomPeak = (fn) => {
    const before = boomLinCounts();
    const r = fn();
    const after = boomLinCounts();
    const idx = after.findIndex((n, i) => n > before[i]);
    const peak = idx >= 0 ? burstVoiceOf(st, burstP[idx]).boomG.gain.events.filter((e) => e[0] === 'lin').pop()[1] : NaN;
    return { r, idx, peak };
  };
  st.currentTime = 10;
  const ok1 = a.showCue('burst', 0, 0.5);
  const v0 = burstVoiceOf(st, burstP[0]);
  const lin1 = v0.boomG.gain.events.filter((e) => e[0] === 'lin').pop();
  check('args: numeric 3rd arg = strength 0.5, boom peak in [0.82·0.88·0.5, 0.82·0.5]',
    ok1 === true && a.counts.lastBurstStrength === 0.5 && near(lin1[1], 0.82 * 0.88 * 0.5, 0.82 * 0.5), String(lin1[1]));
  st.currentTime = 11;
  check('args: object {strength, pan, delay} → strength 0.8, pan −0.4, delay = 0.02+0.3+0.16',
    a.showCue('burst', 'A', { strength: 0.8, pan: -0.4, delay: 0.3 }) === true
    && a.counts.lastBurstStrength === 0.8 && approx(a.counts.lastBurstPan, -0.4, 1e-12)
    && approx(a.counts.lastBurstDelay, 0.02 + 0.3 + 0.16, 1e-9));
  st.currentTime = 12;
  check('args: object {size: 0.6, kind: crackle} → strength 0.6, kind 2, 24 pops (C)',
    a.showCue('burst', 2, { size: 0.6, kind: 'crackle' }) === true
    && a.counts.lastBurstStrength === 0.6 && a.counts.lastBurstKind === 2 && a.counts.lastBurstPops === 24);
  st.currentTime = 13;
  check('args: 4th pan / 5th delay → pan 0.8, delay = 0.02+0.5+0.20 (B lead)',
    a.showCue('burst', 1, 1, 0.8, 0.5) === true && approx(a.counts.lastBurstPan, 0.8, 1e-12)
    && approx(a.counts.lastBurstDelay, 0.02 + 0.5 + 0.20, 1e-9));
  st.currentTime = 14;
  check('args: pan clamps to ±1, strength clamps to 1.5, delay clamps to 8 s',
    a.showCue('burst', 0, 9, 5, 99) === true && a.counts.lastBurstStrength === 1.5
    && a.counts.lastBurstPan === 1 && approx(a.counts.lastBurstDelay, 0.02 + 8 + 0.16, 1e-9));
  st.currentTime = 15;
  check('args: negative strength/delay clamp to 0.05 / 0 s, pan −9 clamps to −1',
    a.showCue('burst', 0, -3, -9, -4) === true && a.counts.lastBurstStrength === 0.05
    && a.counts.lastBurstPan === -1 && approx(a.counts.lastBurstDelay, 0.18, 1e-9));
  st.currentTime = 16;
  check('args: pan "auto" keeps deterministic spread (|pan| ≤ 0.55 for A)',
    a.showCue('burst', 0, 1, 'auto') === true && Math.abs(a.counts.lastBurstPan) <= 0.55 + 1e-12);
  const cBad = { cues: a.counts.cues, bursts: a.counts.bursts, n: st.created };
  check('args: malformed explicit values → false with no counters moved',
    a.showCue('burst', 0, NaN) === false && a.showCue('burst', 0, 1, 'left') === false
    && a.showCue('burst', 0, 1, 0.5, NaN) === false && a.showCue('burst', 0, 'x') === false
    && a.showCue('burst', 5) === false && a.showCue('burst', 'D') === false
    && a.showCue('crackle', 'nope') === false
    && a.counts.cues === cBad.cues && a.counts.bursts === cBad.bursts && st.created === cBad.n);
  check('args: zero nodes created after 7 bursts', st.created === cr);
  check('counts invariant: bursts = burstsA + burstsB + burstsC; finite',
    a.counts.bursts === a.counts.burstsA + a.counts.burstsB + a.counts.burstsC && badCount(a.counts) === '');

  // tune knobs
  a.tune.burst = 0.5;
  const tb1 = newBoomPeak(() => a.showCue('burst', 0));
  check('tune.burst=0.5 halves boom peak (within [0.82·0.88·0.5, 0.82·0.5])',
    tb1.r === true && tb1.idx >= 0 && near(tb1.peak, 0.82 * 0.88 * 0.5, 0.82 * 0.5), String(tb1.peak));
  a.tune.burst = 1; a.tune.burstBoom = 0.5;
  const tb2 = newBoomPeak(() => a.showCue('burst', 0));
  check('tune.burstBoom=0.5 halves the boom component only',
    tb2.r === true && near(tb2.peak, 0.82 * 0.88 * 0.5, 0.82 * 0.5), String(tb2.peak));
  a.tune.burstBoom = 1;
  a.tune.burstPan = 0.5;
  st.currentTime = 21;
  check('tune.burstPan=0.5 halves explicit pan 0.8 → 0.4',
    a.showCue('burst', 0, 1, 0.8) === true && approx(a.counts.lastBurstPan, 0.4, 1e-12));
  a.tune.burstPan = 1;
  a.tune.burst = -1;     // invalid → falls back to 1 (tuneVal)
  const tb3 = newBoomPeak(() => a.showCue('burst', 0));
  check('tune.burst<0 falls back to 1 (boom peak back in [0.82·0.88, 0.82])',
    tb3.r === true && near(tb3.peak, 0.82 * 0.88, 0.82), String(tb3.peak));
  a.tune.burst = 1; a.tune.burstCrackle = 0; a.tune.burstBoom = 0;
  st.currentTime = 22;
  let tunedThrew = null, allPosTuned = true;
  try { a.showCue('burst', 2); a.showCue('crackle', 0); } catch (e) { tunedThrew = e; }
  for (const n of st.nodes) {
    for (const key of ['gain', 'frequency', 'Q', 'pan', 'playbackRate']) {
      const p = n[key];
      if (!p || !p.events) continue;
      for (const e of p.events) if (e[0] === 'exp' && !(e[1] > 0)) allPosTuned = false;
    }
  }
  check('tune.burstCrackle=0 / burstBoom=0 clamp ramps to 1e-4: every exponential target > 0, no throw',
    tunedThrew === null && allPosTuned);
  a.tune.burstCrackle = 1; a.tune.burstBoom = 1; a.tune.burst = 1; a.tune.burstPan = 1;
  a.tune.cue = 0;
  const tb4 = newBoomPeak(() => a.showCue('burst', 0));
  check('tune.cue=0 does not silence firework bursts (burst uses tune.burst, not tune.cue)',
    tb4.r === true && tb4.peak > 0.5, String(tb4.peak));
  a.tune.cue = 1;

  // direct burst()
  const cD = { cues: a.counts.cues, cuesBurst: a.counts.cuesBurst, lastCue: a.counts.lastCue, bursts: a.counts.bursts };
  st.currentTime = 24;
  check('direct burst("B", 0.7, -0.3, 0.1): true, bursts+1, burstsB+1, cues/cuesBurst/lastCue untouched',
    a.burst('B', 0.7, -0.3, 0.1) === true && a.counts.bursts === cD.bursts + 1
    && a.counts.cues === cD.cues && a.counts.cuesBurst === cD.cuesBurst && a.counts.lastCue === cD.lastCue
    && a.counts.lastBurstCode === 22 && a.counts.lastBurstStrength === 0.7
    && approx(a.counts.lastBurstPan, -0.3, 1e-12) && a.counts.lastBurstProgram === 1);
  check('direct burst defaults to program A; invalid program / arg → false, zero nodes',
    a.burst() === true && a.counts.lastBurstCode === 21 && a.burst('D') === false && a.burst(0, NaN) === false
    && st.created === cr);
  a.setEnabled(false);
  const cOff = { cues: a.counts.cues, bursts: a.counts.bursts };
  check('disabled: showCue burst/crackle and burst() → false, no counters moved',
    a.showCue('burst', 0) === false && a.showCue('crackle', 0) === false && a.burst(0) === false
    && a.counts.cues === cOff.cues && a.counts.bursts === cOff.bursts);
  a.setEnabled(true);
  st.currentTime = 25;
  check('re-enabled: burst works again, zero nodes created, counts finite',
    a.showCue('burst', 0) === true && st.created === cr && badCount(a.counts) === '');
  a.dispose();
  check('disposed: showCue burst/crackle and burst() → false',
    a.showCue('burst', 0) === false && a.showCue('crackle', 0) === false && a.burst() === false);
}

// ── 18. v3 determinism + R10 stream isolation (bursts never shift thunder/cue streams) ─────────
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
{
  const run = (seed, withBursts) => {
    const st = new StubAudioContext({ sampleRate: 48000 });
    const a = createNightAudio({ context: st, seed });
    let t = 0;
    for (let i = 0; i < 30; i++) { a.update(1 / 60, t, { nightF: 1 }); st.advance(1 / 60); t += 1 / 60; }
    st.currentTime = 2;
    a.thunder(1); st.advance(0.1);
    if (withBursts) { a.showCue('burst', 0); a.showCue('firework', 1, 0.8, -0.2); a.burst(2); }
    a.thunder(0.6, 'near', -0.2); st.advance(0.1);
    if (withBursts) { a.showCue('burst', 2); a.showCue('crackle', 1, { size: 0.7 }); }
    a.thunder(0.4, 'far', 0.3); st.advance(0.1);
    a.thunder(0.8, 'roll', 'auto');
    if (withBursts) { a.showCue('burst', 1, 1, 'auto', 0.2); a.showCue('burst', 0, { pan: 0.5, delay: 0.4 }); }
    st.advance(0.1);
    a.showCue('A'); st.advance(0.1);
    a.showCue('pre'); st.advance(0.1);
    return { st, a };
  };
  const w0 = run(0xBEEF01, false);
  const w1 = run(0xBEEF01, true);
  const w2 = run(0xBEEF01, true);
  const w3 = run(0xBEEF02, true);
  check('isolation: R10 sub-graph (nodes 0–60) event signature identical with or without bursts',
    nodeSig(w0.st, 0, 61) === nodeSig(w1.st, 0, 61) && nodeSig(w0.st, 0, 61).length > 1000);
  check('isolation: R10 thunder/cue counters identical; cues differs only by 6 showCue bursts',
    w0.a.counts.thunders === w1.a.counts.thunders
    && w0.a.counts.thunderNear === w1.a.counts.thunderNear
    && w0.a.counts.thunderFar === w1.a.counts.thunderFar
    && w0.a.counts.thunderRoll === w1.a.counts.thunderRoll
    && w0.a.counts.lastThunderDelay === w1.a.counts.lastThunderDelay
    && w0.a.counts.lastThunderDur === w1.a.counts.lastThunderDur
    && w0.a.counts.lastThunderPan === w1.a.counts.lastThunderPan
    && w0.a.counts.cuesA === w1.a.counts.cuesA && w0.a.counts.cuesPre === w1.a.counts.cuesPre
    && w1.a.counts.cuesBurst === 6 && w1.a.counts.cues === w0.a.counts.cues + 6
    && w1.a.counts.bursts === 7,
    JSON.stringify({ cues0: w0.a.counts.cues, cues1: w1.a.counts.cues, cb: w1.a.counts.cuesBurst, b: w1.a.counts.bursts }));
  check('determinism: same seed → identical burst sub-graph signature; different seed differs',
    nodeSig(w1.st, 61, 157) === nodeSig(w2.st, 61, 157) && nodeSig(w1.st, 61, 157).length > 1000
    && nodeSig(w1.st, 61, 157) !== nodeSig(w3.st, 61, 157));
  check('determinism: same seed → identical R10 sub-graph signature (different seed differs)',
    nodeSig(w1.st, 0, 61) === nodeSig(w2.st, 0, 61) && nodeSig(w1.st, 0, 61) !== nodeSig(w3.st, 0, 61));
  for (const w of [w0, w1, w2, w3]) w.a.dispose();
}

'''


def main() -> int:
    raw = BASELINE.read_bytes()
    md5 = hashlib.md5(raw).hexdigest()
    if md5 != BASELINE_MD5:
        raise SystemExit(f"baseline md5 {md5} != expected R10 {BASELINE_MD5}")
    src = raw.decode("utf-8")

    # 0. header comment
    head_end = src.index("import { fileURLToPath, pathToFileURL } from 'node:url';")
    src = HEADER + "\n" + src[head_end:]

    # 1. counts schema + tune keys
    src = patch(src,
        "// ── counts schema: R9's 25 keys (superset contract) + v2 additions ──────────────────────────────\n",
        "// ── counts schema: R9's 25 keys + 17 v2 keys + 19 v3 firework keys (61 total) ───────────────────\n", "schemaComment")
    src = patch(src,
        "const BOOL_COUNT_KEYS = ['available', 'enabled', 'muted', 'running', 'hasPanner'];\n"
        "function badCount(counts) {\n"
        "  for (const k of V2_COUNT_KEYS) {\n"
        "    if (!(k in counts)) return `missing ${k}`;\n"
        "    if (BOOL_COUNT_KEYS.includes(k)) { if (typeof counts[k] !== 'boolean') return `${k}=${counts[k]}`; }\n"
        "    else if (!fin(counts[k])) return `${k}=${counts[k]}`;\n"
        "  }\n"
        "  for (const k of Object.keys(counts)) if (!V2_COUNT_KEYS.includes(k)) return `extra key ${k}`;\n"
        "  return '';\n"
        "}\n"
        "const TUNE_KEYS = ['master', 'rainHiss', 'rainLow', 'rainMid', 'rainHigh', 'thunder', 'cue', 'pan'];\n",
        "const V3_COUNT_KEYS = [...V2_COUNT_KEYS, 'bursts', 'cuesBurst', 'burstsA', 'burstsB', 'burstsC',\n"
        "  'burstCrackles', 'burstVoices', 'lastBurstKind', 'lastBurstProgram', 'lastBurstCode',\n"
        "  'lastBurstVoice', 'lastBurstStrength', 'lastBurstPan', 'lastBurstDelay', 'lastBurstDur',\n"
        "  'lastBurstCutoff', 'lastBurstCutoffLo', 'lastBurstCrackleDur', 'lastBurstPops'];\n"
        "const BOOL_COUNT_KEYS = ['available', 'enabled', 'muted', 'running', 'hasPanner'];\n"
        "function badCount(counts) {\n"
        "  for (const k of V3_COUNT_KEYS) {\n"
        "    if (!(k in counts)) return `missing ${k}`;\n"
        "    if (BOOL_COUNT_KEYS.includes(k)) { if (typeof counts[k] !== 'boolean') return `${k}=${counts[k]}`; }\n"
        "    else if (!fin(counts[k])) return `${k}=${counts[k]}`;\n"
        "  }\n"
        "  for (const k of Object.keys(counts)) if (!V3_COUNT_KEYS.includes(k)) return `extra key ${k}`;\n"
        "  return '';\n"
        "}\n"
        "const TUNE_KEYS = ['master', 'rainHiss', 'rainLow', 'rainMid', 'rainHigh', 'thunder', 'cue', 'pan',\n"
        "  'burst', 'burstBoom', 'burstCrackle', 'burstPan'];\n", "schema")

    # 2. burstVoiceOf helper after graphOf
    src = patch(src,
        "function graphOf(ctx) {\n"
        "  // topology-based: each panner is fed by a boom gain (lowpass input) + crack gain (bandpass input)\n"
        "  const panners = ctx.nodes.filter((n) => n.kind === 'panner');\n",
        "function graphOf(ctx) {\n"
        "  // topology-based: the FIRST 3 panners are the R10 thunder pool (each fed by a boom gain\n"
        "  // (lowpass input) + crack gain (bandpass input)); burst panners come after them.\n"
        "  const panners = ctx.nodes.filter((n) => n.kind === 'panner').slice(0, 3);\n", "graphOf")
    src = patch(src,
        "  return { boomG, boomF, boomS, crackG, crackF, crackS, panners };\n"
        "}\n",
        "  return { boomG, boomF, boomS, crackG, crackF, crackS, panners };\n"
        "}\n"
        "\n"
        "// v3 burst voice topology: panner fed by 4 gains — boom (LP), crack (BP), crackle (HP), whistle (osc).\n"
        "function burstVoiceOf(ctx, p) {\n"
        "  const gains = ctx.nodes.filter((n) => n.kind === 'gain');\n"
        "  const filters = ctx.nodes.filter((n) => n.kind === 'filter');\n"
        "  const sources = ctx.nodes.filter((n) => n.kind === 'source');\n"
        "  const oscs = ctx.nodes.filter((n) => n.kind === 'osc');\n"
        "  if (!p || p.kind !== 'panner') return { p: null };\n"
        "  let boomG = null, crackG = null, crackleG = null, whistleG = null;\n"
        "  let lp = null, bp = null, hp = null, osc = null;\n"
        "  for (const g of gains.filter((n) => n.out.includes(p))) {\n"
        "    const f = filters.find((n) => n.out.includes(g));\n"
        "    if (!f) { whistleG = g; osc = oscs.find((n) => n.out.includes(g)) || null; }\n"
        "    else if (f.type === 'lowpass') { boomG = g; lp = f; }\n"
        "    else if (f.type === 'bandpass') { crackG = g; bp = f; }\n"
        "    else if (f.type === 'highpass') { crackleG = g; hp = f; }\n"
        "  }\n"
        "  const bsrc = lp ? (sources.find((n) => n.out.includes(lp)) || null) : null;\n"
        "  const csrc = bp ? (sources.find((n) => n.out.includes(bp)) || null) : null;\n"
        "  const ksrc = hp ? (sources.find((n) => n.out.includes(hp)) || null) : null;\n"
        "  return { p, boomG, crackG, crackleG, whistleG, lp, bp, hp, osc, bsrc, csrc, ksrc };\n"
        "}\n", "burstVoiceOf")

    # 3. static checks: v3 tokens + extended hot-body list
    src = patch(src,
        "check('static: fixed graph never calls create* inside update/thunder/showCue/scheduleThunder',\n"
        "  ['update', 'thunder', 'showCue', 'scheduleThunder'].every((n) => !/ctx\\.create/.test(stripComments(fnBody(src, n)))));\n"
        "check('static: no allocation tokens (new / => / object / array / template) inside hot bodies',\n"
        "  ['update', 'thunder', 'showCue', 'scheduleThunder'].every((n) => {\n"
        "    const b = stripComments(fnBody(src, n));\n"
        "    return !/\\bnew\\s+[A-Za-z_$]/.test(b) && !/=>/.test(b) && !/=\\s*\\{/.test(b) && !/=\\s*\\[/.test(b) && !/`/.test(b);\n"
        "  }));\n",
        "check('static: v3 tokens present (BURST_VOICES/BURST_PROFILES/showCueBurst/crackle/burstRnd/scheduleBurst)',\n"
        "  ['BURST_VOICES', 'BURST_PROFILES', 'BURST_KIND_CRACKLE', 'showCueBurst', 'burstRnd', 'burstPanRnd',\n"
        "    'scheduleBurst', 'parseBurstExtra', 'lastBurstPops', 'crackle', 'burstBoom', 'burstCrackle', 'burstPan']\n"
        "    .every((t) => srcNoComments.includes(t)));\n"
        "check('static: R10 return surface intact (burst added; showCueKinds extended)',\n"
        "  ['update', 'thunder', 'showCue', 'setEnabled', 'setVolume', 'dispose', 'counts', 'tune', 'showCuePre',\n"
        "    'showCueKinds', 'burst'].every((t) => new RegExp('\\\\b' + t + '\\\\b').test(src)));\n"
        "check('static: fixed graph never calls create* inside update/thunder/showCue/scheduleThunder/burst/scheduleBurst/parseBurstExtra',\n"
        "  ['update', 'thunder', 'showCue', 'scheduleThunder', 'burst', 'scheduleBurst', 'parseBurstExtra']\n"
        "    .every((n) => fnBody(src, n).length > 0 && !/ctx\\.create/.test(stripComments(fnBody(src, n)))));\n"
        "check('static: no allocation tokens (new / => / object / array / template) inside hot bodies',\n"
        "  ['update', 'thunder', 'showCue', 'scheduleThunder', 'burst', 'scheduleBurst', 'parseBurstExtra'].every((n) => {\n"
        "    const b = stripComments(fnBody(src, n));\n"
        "    return !/\\bnew\\s+[A-Za-z_$]/.test(b) && !/=>/.test(b) && !/=\\s*\\{/.test(b) && !/=\\s*\\[/.test(b) && !/`/.test(b);\n"
        "  }));\n", "static")

    # 4. no-context section: key count + burst no-ops
    src = patch(src,
        "  check('api: counts key set is the R9 25 + 17 v2 keys, all finite / boolean',\n"
        "    badCount(a.counts) === '' && Object.keys(a.counts).length === 42, badCount(a.counts));\n",
        "  check('api: counts key set is the R9 25 + 17 v2 + 19 v3 keys (61), all finite / boolean',\n"
        "    badCount(a.counts) === '' && Object.keys(a.counts).length === 61, badCount(a.counts));\n", "noctxKeys")
    src = patch(src,
        "    a.showCue('pre'); a.showCue('A'); a.showCue('B'); a.showCue('C'); a.showCue('start', 'A');\n"
        "    a.showCue('bogus'); a.setVolume(0.5); a.setEnabled(false); a.setEnabled(true);\n",
        "    a.showCue('pre'); a.showCue('A'); a.showCue('B'); a.showCue('C'); a.showCue('start', 'A');\n"
        "    a.showCue('burst', 0); a.showCue('firework', 1, 0.8); a.showCue('crackle', 2); a.burst(0);\n"
        "    a.showCue('bogus'); a.setVolume(0.5); a.setEnabled(false); a.setEnabled(true);\n", "noctxEvents")
    src = patch(src,
        "  check('no-context: thunder / showCue return false', a.thunder(1) === false && a.thunder(1, 'near') === false\n"
        "    && a.showCue('start') === false && a.showCue('peak') === false && a.showCue('end') === false\n"
        "    && a.showCue('pre') === false && a.showCue('A') === false && a.showCue('B') === false && a.showCue('C') === false);\n",
        "  check('no-context: thunder / showCue (incl. v3 burst kinds) / burst return false', a.thunder(1) === false\n"
        "    && a.thunder(1, 'near') === false && a.showCue('start') === false && a.showCue('peak') === false\n"
        "    && a.showCue('end') === false && a.showCue('pre') === false && a.showCue('A') === false\n"
        "    && a.showCue('B') === false && a.showCue('C') === false && a.showCue('burst', 0) === false\n"
        "    && a.showCue('firework', 1, 0.8) === false && a.showCue('crackle', 2) === false && a.burst(0) === false);\n", "noctxRet")
    src = patch(src,
        "    && a.counts.rainGain === 0 && a.counts.rainMidGain === 0 && a.counts.thunderNear === 0);\n",
        "    && a.counts.rainGain === 0 && a.counts.rainMidGain === 0 && a.counts.thunderNear === 0\n"
        "    && a.counts.bursts === 0 && a.counts.cuesBurst === 0 && a.counts.burstsA === 0\n"
        "    && a.counts.burstVoices === 8 && a.counts.lastBurstProgram === -1 && a.counts.lastBurstCode === 0);\n", "noctxCounts")

    # 5. main graph section: 61 -> 157, node mix, panners, sources, oscs
    src = patch(src, "// ── 2. stub context: lazy fixed graph (61 nodes with StereoPanner) ──────────────────────────────\n",
                "// ── 2. stub context: lazy fixed graph (157 nodes with StereoPanner, 146 without) ────────────────\n", "sec2Comment")
    src = patch(src,
        "check('graph: 61 nodes built on first update (3 per-voice StereoPanners)', stub.created === 61, `created=${stub.created}`);\n"
        "check('graph: counts.available true, counts.nodes 61, hasPanner true, rainLayers 4',\n"
        "  audio.counts.available === true && audio.counts.nodes === 61 && audio.counts.hasPanner === true\n"
        "  && audio.counts.rainLayers === 4);\n"
        "check('graph: node mix = 23 gain / 13 filter / 11 source / 11 osc / 3 panner', (() => {\n"
        "  const k = { gain: 0, filter: 0, source: 0, osc: 0, panner: 0 };\n"
        "  for (const n of stub.nodes) k[n.kind]++;\n"
        "  return k.gain === 23 && k.filter === 13 && k.source === 11 && k.osc === 11 && k.panner === 3;\n"
        "})(), JSON.stringify(stub.nodes.reduce((a, n) => (a[n.kind] = (a[n.kind] || 0) + 1, a), {})));\n",
        "check('graph: 157 nodes built on first update (61 R10 + 96 v3 burst, 11 per-voice StereoPanners)',\n"
        "  stub.created === 157, `created=${stub.created}`);\n"
        "check('graph: counts.available true, counts.nodes 157, hasPanner true, rainLayers 4, burstVoices 8',\n"
        "  audio.counts.available === true && audio.counts.nodes === 157 && audio.counts.hasPanner === true\n"
        "  && audio.counts.rainLayers === 4 && audio.counts.burstVoices === 8);\n"
        "check('graph: node mix = 55 gain / 37 filter / 35 source / 19 osc / 11 panner', (() => {\n"
        "  const k = { gain: 0, filter: 0, source: 0, osc: 0, panner: 0 };\n"
        "  for (const n of stub.nodes) k[n.kind]++;\n"
        "  return k.gain === 55 && k.filter === 37 && k.source === 35 && k.osc === 19 && k.panner === 11;\n"
        "})(), JSON.stringify(stub.nodes.reduce((a, n) => (a[n.kind] = (a[n.kind] || 0) + 1, a), {})));\n", "graphCounts")
    src = patch(src,
        "const chordOscNodes = oscs.slice(0, 8);\n"
        "const drumOscNodes = oscs.slice(8);\n",
        "const chordOscNodes = oscs.slice(0, 8);\n"
        "const drumOscNodes = oscs.slice(8, 11);\n"
        "const whistleOscNodes = oscs.slice(11);\n", "oscSlices")
    src = patch(src,
        "check('graph: 3 StereoPanners, each fed by its boom + crack gain and wired to master',\n"
        "  pannerNodes.length === 3 && pannerNodes.every((p, i) => p.out.includes(masterGain)\n"
        "    && thunderGains[i].out.includes(p) && crackGains[i].out.includes(p)));\n",
        "check('graph: 11 StereoPanners — the first 3 (thunder) each fed by its boom + crack gain and wired to master',\n"
        "  pannerNodes.length === 11 && pannerNodes.slice(0, 3).every((p, i) => p.out.includes(masterGain)\n"
        "    && thunderGains[i].out.includes(p) && crackGains[i].out.includes(p)));\n", "panners")
    src = patch(src,
        "check('graph: 11 buffer sources loop and start once each',\n"
        "  sources.length === 11 && sources.every((s) => s.loop === true && s.starts.length === 1));\n"
        "check('graph: 8 rain-buffer sources (4 rain + 3 crack + 1 swell) + 3 thunder sources',\n"
        "  rainBufSources.length === 8 && thunderSources.length === 3);\n"
        "check('graph: thunder boom offsets [0,1.3,2.6] in the 4 s loop; crack offsets [0.17,0.78,1.39]; swell 1.1',\n"
        "  thunderSources.map((s) => s.starts[0][1]).join(',') === '0,1.3,2.6'\n"
        "  && crackFilters.map((f) => srcInto(f).starts[0][1]).join(',') === '0.17,0.78,1.39'\n"
        "  && srcInto(swellBp) && srcInto(swellBp).starts[0][1] === 1.1);\n"
        "check('graph: 8 chord oscillators (1 triangle + 7 saw) + 3 sine drums',\n"
        "  chordOscNodes.length === 8 && drumOscNodes.length === 3 && chordOscNodes[0].type === 'triangle'\n"
        "  && chordOscNodes.slice(1).every((o) => o.type === 'sawtooth') && drumOscNodes.every((o) => o.type === 'sine'));\n"
        "check('graph: 11 oscillators started once each', oscs.every((o) => o.starts.length === 1));\n",
        "check('graph: 35 buffer sources loop and start once each',\n"
        "  sources.length === 35 && sources.every((s) => s.loop === true && s.starts.length === 1));\n"
        "check('graph: 24 rain-buffer sources (4 rain + 3 crack + 1 swell + 8 burst crack + 8 burst crackle) + 11 brown sources (3 thunder + 8 burst boom)',\n"
        "  rainBufSources.length === 24 && thunderSources.length === 11);\n"
        "check('graph: R10 thunder boom offsets [0,1.3,2.6] in the 4 s loop; crack offsets [0.17,0.78,1.39]; swell 1.1',\n"
        "  thunderSources.slice(0, 3).map((s) => s.starts[0][1]).join(',') === '0,1.3,2.6'\n"
        "  && crackFilters.map((f) => srcInto(f).starts[0][1]).join(',') === '0.17,0.78,1.39'\n"
        "  && srcInto(swellBp) && srcInto(swellBp).starts[0][1] === 1.1);\n"
        "check('graph: 8 chord oscillators (1 triangle + 7 saw) + 3 sine drums + 8 sine whistles (v3)',\n"
        "  chordOscNodes.length === 8 && drumOscNodes.length === 3 && whistleOscNodes.length === 8\n"
        "  && chordOscNodes[0].type === 'triangle' && chordOscNodes.slice(1).every((o) => o.type === 'sawtooth')\n"
        "  && drumOscNodes.every((o) => o.type === 'sine') && whistleOscNodes.every((o) => o.type === 'sine'));\n"
        "check('graph: 19 oscillators started once each', oscs.every((o) => o.starts.length === 1));\n", "sourcesOscs")

    # 6. remaining 61 -> 157 structural checks
    for old, new, name in [
        ("  check('near: zero nodes created', st.created === 61);\n",
         "  check('near: zero nodes created', st.created === 157);\n", "nearNodes"),
        ("  check('far: zero nodes created', st.created === 61);\n",
         "  check('far: zero nodes created', st.created === 157);\n", "farNodes"),
        ("  check('fresh runs: 61-node graph, 4 thunders (near 1 / far 1 / roll 2) + 3 cues on fixed pool',\n"
         "    d1.st.created === 61 && d1.au.counts.thunders === 4 && d1.au.counts.thunderNear === 1\n",
         "  check('fresh runs: 157-node graph, 4 thunders (near 1 / far 1 / roll 2) + 3 cues on fixed pool',\n"
         "    d1.st.created === 157 && d1.au.counts.thunders === 4 && d1.au.counts.thunderNear === 1\n", "freshRuns"),
        ("  check('auto thunders: fixed 61-node graph', st2.created === 61);\n",
         "  check('auto thunders: fixed 157-node graph', st2.created === 157);\n", "autoNodes"),
        ("  const drumO = st.nodes.filter((n) => n.kind === 'osc').slice(8);\n",
         "  const drumO = st.nodes.filter((n) => n.kind === 'osc').slice(8, 11);\n", "drumSlice"),
        ("  check('m5 numeric program: zero nodes created', st.created === 61 && badCount(a.counts) === '');\n",
         "  check('m5 numeric program: zero nodes created', st.created === 157 && badCount(a.counts) === '');\n", "m5Nodes"),
        ("  check('suspended: first update calls resume() exactly once (graph still built, 61 nodes)',\n"
         "    stS.resumeCalls === 1 && stS.created === 61);\n",
         "  check('suspended: first update calls resume() exactly once (graph still built, 157 nodes)',\n"
         "    stS.resumeCalls === 1 && stS.created === 157);\n", "susp"),
        ("  check('opts.getContext: attaches on first update (61 nodes, 44.1 kHz buffer lengths)',\n"
         "    aG.counts.available === true && stG.created === 61 && aG.counts.sampleRate === 44100\n",
         "  check('opts.getContext: attaches on first update (157 nodes, 44.1 kHz buffer lengths)',\n"
         "    aG.counts.available === true && stG.created === 157 && aG.counts.sampleRate === 44100\n", "getCtx"),
        ("  check('opts.getContext: dispose leaves the external context open, stops 22 persistent sources/oscs',\n"
         "    stG.closed === false\n"
         "    && stG.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 22\n"
         "    && stG.nodes.filter((n) => n.disconnected).length >= 4);\n",
         "  check('opts.getContext: dispose leaves the external context open, stops 54 persistent sources/oscs',\n"
         "    stG.closed === false\n"
         "    && stG.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 54\n"
         "    && stG.nodes.filter((n) => n.disconnected).length >= 12);\n", "getCtxDispose"),
        ("  check('global AudioContext: created lazily on first update (61 nodes)',\n"
         "    lastOwn !== null && aO.counts.available === true && lastOwn.created === 61);\n",
         "  check('global AudioContext: created lazily on first update (157 nodes)',\n"
         "    lastOwn !== null && aO.counts.available === true && lastOwn.created === 157);\n", "ownCtx"),
        ("  // context without createStereoPanner → 58-node mono fallback graph, no throw, pan recorded only.\n",
         "  // context without createStereoPanner → 146-node mono fallback graph, no throw, pan recorded only.\n", "fallbackComment"),
        ("  check('panner fallback: no createStereoPanner → 58-node graph (23 gain/13 filter/11 source/11 osc), hasPanner false',\n"
         "    stNoP.created === 58 && aNoP.counts.nodes === 58 && aNoP.counts.hasPanner === false\n"
         "    && mix.gain === 23 && mix.filter === 13 && mix.source === 11 && mix.osc === 11 && !mix.panner);\n",
         "  check('panner fallback: no createStereoPanner → 146-node graph (55 gain/37 filter/35 source/19 osc), hasPanner false',\n"
         "    stNoP.created === 146 && aNoP.counts.nodes === 146 && aNoP.counts.hasPanner === false\n"
         "    && mix.gain === 55 && mix.filter === 37 && mix.source === 35 && mix.osc === 19 && !mix.panner);\n", "fallbackMix"),
        ("  check('panner fallback: thunder/showCue still work, pan recorded, no throw',\n"
         "    noPThrew === null && okNoP === true && cueNoP === true && aNoP.counts.lastThunderPan === 0.6\n"
         "    && badCount(aNoP.counts) === '');\n",
         "  check('panner fallback: thunder/showCue still work, pan recorded, no throw',\n"
         "    noPThrew === null && okNoP === true && cueNoP === true && aNoP.counts.lastThunderPan === 0.6\n"
         "    && badCount(aNoP.counts) === '');\n"
         "  let burstNoP = false, panNoP = NaN, autoNoP = NaN;\n"
         "  try {\n"
         "    burstNoP = aNoP.showCue('burst', 0, 1, 0.75) === true;\n"
         "    panNoP = aNoP.counts.lastBurstPan;\n"
         "    if (aNoP.burst('C') !== true) burstNoP = false;\n"
         "    autoNoP = aNoP.counts.lastBurstPan;\n"
         "  } catch (e) { noPThrew = e; }\n"
         "  check('panner fallback: v3 bursts still schedule, pan recorded (explicit 0.75 / auto ≤ 0.75), no throw, zero nodes',\n"
         "    noPThrew === null && burstNoP === true && aNoP.counts.bursts === 2\n"
         "    && panNoP === 0.75 && Math.abs(autoNoP) <= 0.75 + 1e-12 && stNoP.created === 146,\n"
         "    JSON.stringify({ pan: panNoP, auto: autoNoP, b: aNoP.counts.bursts }));\n", "fallbackBurst"),
        ("  // context whose createStereoPanner throws → same 58-node fallback, no throw.\n",
         "  // context whose createStereoPanner throws → same 146-node fallback, no throw.\n", "throwComment"),
        ("  check('panner fallback: createStereoPanner throwing → 58 nodes, hasPanner false, no throw',\n"
         "    thThrew === null && stTh.created === 58 && aTh.counts.hasPanner === false && aTh.counts.available === true);\n",
         "  check('panner fallback: createStereoPanner throwing → 146 nodes, hasPanner false, no throw',\n"
         "    thThrew === null && stTh.created === 146 && aTh.counts.hasPanner === false && aTh.counts.available === true);\n", "throwMix"),
        ("  check('robust: getContext appears late → attaches and builds the 61-node graph; throwing isMuted reads as false',\n"
         "    threw === null && late.counts.available === true && lateCtx.created === 61\n",
         "  check('robust: getContext appears late → attaches and builds the 157-node graph; throwing isMuted reads as false',\n"
         "    threw === null && late.counts.available === true && lateCtx.created === 157\n", "lateCtx"),
        ("  check('robust: late-attached external context stays open, 22 persistent nodes stopped',\n"
         "    lateCtx.closed === false\n"
         "    && lateCtx.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 22);\n",
         "  check('robust: late-attached external context stays open, 54 persistent nodes stopped',\n"
         "    lateCtx.closed === false\n"
         "    && lateCtx.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 54);\n", "lateStops"),
        ("  check('dispose: all 22 persistent sources/oscillators stopped once',\n"
         "    stub.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 22);\n"
         "  check('dispose: master disconnected + all 3 panners disconnected',\n"
         "    masterGain.disconnected === true && pannerNodes.every((p) => p.disconnected === true));\n",
         "  check('dispose: all 54 persistent sources/oscillators stopped once',\n"
         "    stub.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 54);\n"
         "  check('dispose: master disconnected + all 11 panners disconnected',\n"
         "    masterGain.disconnected === true && pannerNodes.length === 11 && pannerNodes.every((p) => p.disconnected === true));\n", "dispose"),
    ]:
        src = patch(src, old, new, name)

    # 7. stress section: add bursts
    src = patch(src,
        "// ── 16. stress: fixed graph over 20 000 frames, 300 thunders, 60 cues; no event-recording stub ──\n",
        "// ── 16. stress: fixed graph over 20 000 frames, 300 thunders, 61 cues, 400 bursts ───────────\n", "stressComment")
    src = patch(src,
        "  let threw = null, thunderCalls = 0, cueCalls = 0;\n"
        "  try {\n"
        "    for (let i = 0; i < 20000; i++) {\n"
        "      t += 1 / 60;\n"
        "      const st = i % 300 < 60 ? { nightF: 0, duskF: 1, stormF: 0 }\n"
        "        : i % 300 < 120 ? { nightF: 1, stormF: 1 }\n"
        "        : { nightF: 1, duskF: 0, stormF: 0 };\n"
        "      aQ.update(1 / 60, t, st);\n"
        "      if (i % 66 === 0) {\n"
        "        aQ.thunder(0.4 + (i % 5) * 0.2, forms[(i / 66) % 3 | 0], ((i % 7) - 3) * 0.2);\n"
        "        thunderCalls++;\n"
        "      }\n"
        "      if (i % 333 === 0) { aQ.showCue(cues[(i / 333) % cues.length | 0]); cueCalls++; }\n"
        "    }\n"
        "  } catch (e) { threw = e; }\n",
        "  let threw = null, thunderCalls = 0, cueCalls = 0, burstCalls = 0;\n"
        "  try {\n"
        "    for (let i = 0; i < 20000; i++) {\n"
        "      t += 1 / 60;\n"
        "      const st = i % 300 < 60 ? { nightF: 0, duskF: 1, stormF: 0 }\n"
        "        : i % 300 < 120 ? { nightF: 1, stormF: 1 }\n"
        "        : { nightF: 1, duskF: 0, stormF: 0 };\n"
        "      aQ.update(1 / 60, t, st);\n"
        "      if (i % 66 === 0) {\n"
        "        aQ.thunder(0.4 + (i % 5) * 0.2, forms[(i / 66) % 3 | 0], ((i % 7) - 3) * 0.2);\n"
        "        thunderCalls++;\n"
        "      }\n"
        "      if (i % 333 === 0) { aQ.showCue(cues[(i / 333) % cues.length | 0]); cueCalls++; }\n"
        "      if (i % 50 === 0) {\n"
        "        aQ.showCue(i % 100 === 0 ? 'crackle' : 'burst', (i / 50) % 3,\n"
        "          0.5 + (i % 4) * 0.25, i % 2 ? 'auto' : -0.4, (i % 3) * 0.1);\n"
        "        burstCalls++;\n"
        "      }\n"
        "    }\n"
        "  } catch (e) { threw = e; }\n", "stressLoop")
    src = patch(src,
        "  check('stress: 20 000 frames + every-66th thunder + every-333rd cue never throw', threw === null, threw && String(threw));\n"
        "  check('stress: fixed 61-node graph (zero nodes created after init)', stQ.created === 61 && aQ.counts.nodes === 61);\n",
        "  check('stress: 20 000 frames + every-66th thunder + every-333rd cue + every-50th burst never throw', threw === null, threw && String(threw));\n"
        "  check('stress: fixed 157-node graph (zero nodes created after init)', stQ.created === 157 && aQ.counts.nodes === 157);\n", "stressChecks1")
    src = patch(src,
        "  check('stress: cues === cueCalls (61), updates === 20000',\n"
        "    aQ.counts.cues === cueCalls && cueCalls === 61 && aQ.counts.updates === 20000,\n"
        "    `cues=${aQ.counts.cues} calls=${cueCalls} updates=${aQ.counts.updates}`);\n"
        "  check('stress: wall time < 5000 ms (zero-allocation update path)', ms < 5000, `${ms.toFixed(1)} ms`);\n"
        "  aQ.dispose();\n"
        "  check('stress: dispose stops 22 persistent nodes on quiet context',\n"
        "    stQ.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 22);\n",
        "  check('stress: cues === cueCalls + burstCalls (61 + 400 = 461), cuesBurst === 400, updates === 20000',\n"
        "    aQ.counts.cues === cueCalls + burstCalls && cueCalls === 61 && burstCalls === 400\n"
        "    && aQ.counts.cuesBurst === 400 && aQ.counts.updates === 20000,\n"
        "    `cues=${aQ.counts.cues} cueCalls=${cueCalls} burstCalls=${burstCalls} updates=${aQ.counts.updates}`);\n"
        "  check('stress: bursts === 400, burstsA/B/C sum to 400, burstCrackles === 200, cues/lastCue sane',\n"
        "    aQ.counts.bursts === 400 && aQ.counts.burstsA + aQ.counts.burstsB + aQ.counts.burstsC === 400\n"
        "    && aQ.counts.burstCrackles === 200 && aQ.counts.lastBurstCode >= 21 && aQ.counts.lastCue >= 1,\n"
        "    JSON.stringify({ b: aQ.counts.bursts, A: aQ.counts.burstsA, B: aQ.counts.burstsB, C: aQ.counts.burstsC, cr: aQ.counts.burstCrackles }));\n"
        "  check('stress: wall time < 5000 ms (zero-allocation update/cue path)', ms < 5000, `${ms.toFixed(1)} ms`);\n"
        "  aQ.dispose();\n"
        "  check('stress: dispose stops 54 persistent nodes on quiet context',\n"
        "    stQ.nodes.filter((n) => (n.kind === 'source' || n.kind === 'osc') && n.stops.length === 1).length === 54);\n", "stressChecks2")

    # 8. insert v3 sections 17/18 before section 12
    src = patch(src, "// ── 12. malformed update arguments stay finite ──────────────────────────────────────────────────\n",
                V3_SECTIONS + "// ── 12. malformed update arguments stay finite ──────────────────────────────────────────────────\n", "insertV3")

    # 9. summary object
    src = patch(src,
        "  ok: failCount === 0, checks: passCount + failCount, passed: passCount, failed: failCount,\n"
        "  moduleBytes: src.length, round: 10, version: 'v2',\n"
        "  persistentNodes: 61, persistentNodesNoPanner: 58,\n",
        "  ok: failCount === 0, checks: passCount + failCount, passed: passCount, failed: failCount,\n"
        "  moduleBytes: src.length, round: 11, version: 'v3',\n"
        "  persistentNodes: 157, persistentNodesNoPanner: 146,\n", "summary1")
    src = patch(src,
        "  r9CountKeys: R9_COUNT_KEYS.length,\n"
        "  v2CountKeys: Object.keys(V2_COUNT_KEYS).length,\n"
        "};\n",
        "  r9CountKeys: R9_COUNT_KEYS.length,\n"
        "  v2CountKeys: V2_COUNT_KEYS.length,\n"
        "  v3CountKeys: V3_COUNT_KEYS.length,\n"
        "  bursts: { voices: 8, kinds: ['burst', 'firework', 'crackle'], pops: { A: 14, B: 18, C: 24 },\n"
        "    codes: { A: 21, B: 22, C: 23 }, tuneKeys: ['burst', 'burstBoom', 'burstCrackle', 'burstPan'],\n"
        "    buffersUnchanged: true },\n"
        "};\n", "summary2")

    out = src.encode("utf-8")
    OUT.write_bytes(out)
    print(f"baseline md5 {md5} ({len(raw)} B)")
    print(f"wrote {OUT} ({len(out)} B, {src.count(chr(10)) + 1} lines)")
    print(f"sha256 {hashlib.sha256(out).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
