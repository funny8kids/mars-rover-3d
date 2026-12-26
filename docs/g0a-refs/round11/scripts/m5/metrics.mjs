#!/usr/bin/env node
// m5 metrics v3 — measured numbers for out/night_show.js (REPORT.md evidence).
// Run: .scratch/node/bin/node .ultramath/smy3piz6g/m5/scripts/metrics.mjs
// Writes out/show_metrics.json; deterministic (same module, same stubs, no RNG).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const mod = await import(pathToFileURL(path.join(OUT, 'night_show.js')).href);
const { createNightShow, NIGHT_SHOW_TIMING, NIGHT_SHOW_PROGRAMS, NIGHT_SHOW_FIREWORKS } = mod;
const REF = path.resolve(HERE, '..', 'audits', 'r10_night_show_ref.js');
const r10 = fs.existsSync(REF) ? await import(pathToFileURL(REF).href) : null;

const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const VALS = { cyan: [1.2, 0.75], magenta: [1.05, 0.9], amber: [0.95, 1.1], white: [1.3, 0.8], red: [0.85, 1.0] };
const r4 = (v) => +v.toFixed(4);
const DT = 1 / 60;
const FW_COUNTS_KEYS = ['fireworks', 'fwShows', 'fwLaunches', 'fwBursts', 'cuesFirework', 'cuesBurst'];

function world(withFw) {
  const neon = [], base = [];
  for (const g of GROUPS) for (const v of VALS[g]) { neon.push({ name: 'neon_' + g, emissiveIntensity: v }); base.push(v); }
  const other = [{ name: 'mega_windows', emissiveIntensity: 0.66 }, { name: 'mega_ads', emissiveIntensity: 0.77 }];
  const rec = { cues: [], holo: 0, life: 0, beams: 0, wet: 0, fwSetShow: 0, fwLaunch: 0, fwBurst: 0, wetBurst: [] };
  const h = (k) => ({ setShow(l, p, pr) { rec[k]++; } });
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const env = { state: { nightF: 1 }, show: 0 };
  const audio = { showCuePre: true, showCueKinds: ['pre', 'start', 'peak', 'end'], showCue(k, p) { rec.cues.push([k, p, w._t]); } };
  const megacity = { materials: [...neon, ...other] };
  const w = { neon, base, other, rec, sky, env, audio, megacity, _t: 0 };
  const wetGround = { setShow(l, p, pr, pe) { rec.wet++; if (withFw) rec.wetShow = [l, p, pr, pe]; } };
  if (withFw) wetGround.setBurst = (en, x, z, tint) => { rec.wetBurst.push([w._t, en, x, z, tint]); };
  w.opts = { megacity, sky, skyHolo: h('holo'), neonLife: h('life'), showBeams: h('beams'), wetGround, audio, env };
  if (withFw) {
    w.fw = {
      setShow(l, p, pr, pe, t) { rec.fwSetShow++; w.rec.lastShow = [l, p, pr, pe, t]; },
      launch(slot, pr, pw) { rec.fwLaunch++; },
      burst(slot, pr, pw) { rec.fwBurst++; },
    };
    w.opts.fireworks = w.fw;
  }
  return w;
}

const out = {
  module: 'night_show.js v3 (R11 盛典终章 + fireworks)',
  timing: NIGHT_SHOW_TIMING,
  programs: NIGHT_SHOW_PROGRAMS.map((p) => ({
    index: p.index, id: p.id, key: p.key, name: p.name,
    stages: p.stages.map((s) => [s.key, s.start, s.end, !!s.holoAccel, !!s.climax]),
    gains: Object.fromEntries(GROUPS.map((g) => [g, p.gains[g]])),
    hitPeriod: p.hitPeriod, offsets: p.offsets, pulse: p.pulse, level: p.level,
    peakAt: p.stages[3].start * NIGHT_SHOW_TIMING.duration,
  })),
  fireworks: NIGHT_SHOW_FIREWORKS.map((F) => ({
    index: F.index, id: F.id, key: F.key, lead: F.lead, count: F.bursts.length,
    bursts: Array.from(F.bursts), launches: Array.from(F.launches), power: Array.from(F.power),
  })),
};

// ── 1. 400 s rotation at 60 fps (default: no fireworks) ────────────────────────────────────────
{
  const w = world(false);
  const s = createNightShow(w.opts);
  const runs = [], preWins = [], cues = [];
  let was = false, prevPre = 0, preCount = 0;
  for (let f = 0; f <= 400 * 60; f++) {
    const t = f * DT;
    w._t = t;
    s.update(DT, t, w.env.state);
    const st = s.state;
    if (st.active && !was) runs.push({ start: +t.toFixed(4), prog: st.program, peak: 0 });
    if (st.active && runs.length) runs[runs.length - 1].peak = Math.max(runs[runs.length - 1].peak, st.level);
    if (!st.active && was && runs.length) runs[runs.length - 1].end = +t.toFixed(4);
    was = st.active;
    if (st.pre > 0) { preCount++; if (prevPre <= 0) preWins.push({ t: +t.toFixed(4), prog: st.program, pre: r4(st.pre) }); }
    prevPre = st.pre;
  }
  for (const c of w.rec.cues) cues.push({ kind: c[0], program: c[1], t: +c[2].toFixed(4) });
  out.schedule400 = {
    runs: runs.map((r) => ({ ...r, peak: r4(r.peak) })),
    preWindows: preWins, preFrames: preCount, preSeconds: r4(preCount * DT),
    cues, counts: { ...s.counts },
    r11AllZero: FW_COUNTS_KEYS.every((k) => s.counts[k] === 0),
    finalRestored: w.neon.every((m, i) => m.emissiveIntensity === w.base[i]),
  };
}

// ── 2. per-program single show at 60 fps (pending trigger at t=0), no fireworks ────────────────
out.show60 = [];
for (let prog = 0; prog < 3; prog++) {
  const P = NIGHT_SHOW_PROGRAMS[prog];
  const w = world(false);
  const s = createNightShow(w.opts);
  s.trigger(prog);
  const run = [0, 0, 0, 0, 0], maxRun = [0, 0, 0, 0, 0], zeros = [0, 0, 0, 0, 0];
  const gainMax = [0, 0, 0, 0, 0];
  const phaseFrames = [0, 0, 0, 0];
  let active = 0, lvlMax = 0, lvlMin = 9, tail = 9;
  for (let f = 1; f <= 1681; f++) {
    const t = f * DT;
    w._t = t;
    s.update(DT, t, w.env.state);
    const st = s.state;
    if (!st.active) continue;
    active++;
    phaseFrames[st.phase]++;
    lvlMax = Math.max(lvlMax, st.level);
    lvlMin = Math.min(lvlMin, st.level);
    tail = st.level;
    for (let g = 0; g < 5; g++) {
      const gain = w.neon[g * 2].emissiveIntensity / w.base[g * 2] - 1;
      if (gain > gainMax[g]) gainMax[g] = gain;
      if (gain > 1e-12) { run[g]++; if (run[g] > maxRun[g]) maxRun[g] = run[g]; } else { run[g] = 0; zeros[g]++; }
    }
  }
  out.show60.push({
    program: P.id, key: P.key, activeFrames: active, phaseFrames,
    levelMin: r4(lvlMin), levelMax: r4(lvlMax), releaseTail: r4(tail),
    gainMax: gainMax.map(r4), maxPositiveRunFrames: maxRun,
    maxPositiveRunSeconds: maxRun.map((f) => r4(f / 60)),
    baselineFrames: zeros, baselineFraction: zeros.map((z) => r4(z / active)),
    peakEmissiveRatio: r4(1 + s.counts.peakGain),
    cues: w.rec.cues.map((c) => c[0] + ':' + c[1]),
    restored: w.neon.every((m, i) => m.emissiveIntensity === w.base[i]),
  });
}

// ── 3. 480 Hz continuity per program (no fireworks) ────────────────────────────────────────────
out.continuity480 = [];
for (let prog = 0; prog < 3; prog++) {
  const w = world(false);
  const s = createNightShow(w.opts);
  const D4 = 1 / 480;
  for (let f = 0; f < 50 * 480; f++) s.update(D4, f * D4, w.env.state);
  s.trigger(prog);
  const prevG = [0, 0, 0, 0, 0];
  let prevL = 0, maxG = 0, maxL = 0, active = 0;
  const zeros = [0, 0, 0, 0, 0];
  for (let f = 1; f <= Math.round(28.4 * 480); f++) {
    s.update(D4, 50 + f * D4, w.env.state);
    const st = s.state;
    if (!st.active) { prevL = st.level; for (let g = 0; g < 5; g++) prevG[g] = 0; continue; }
    active++;
    maxL = Math.max(maxL, Math.abs(st.level - prevL));
    prevL = st.level;
    for (let g = 0; g < 5; g++) {
      const gain = w.neon[g * 2].emissiveIntensity / w.base[g * 2] - 1;
      maxG = Math.max(maxG, Math.abs(gain - prevG[g]));
      prevG[g] = gain;
      if (gain === 0) zeros[g]++;
    }
  }
  out.continuity480.push({ program: NIGHT_SHOW_PROGRAMS[prog].id, maxGainStep: +maxG.toFixed(5),
    maxLevelStep: +maxL.toFixed(5), baselineFraction: zeros.map((z) => r4(z / active)) });
}

// ── 4. forced cuts: setEnabled(false) at t=10, night drop at t=20 ──────────────────────────────
out.releases = {};
{
  const w = world(false);
  const s = createNightShow(w.opts);
  for (let f = 0; f <= 10 * 60; f++) s.update(DT, f * DT, w.env.state);
  s.setEnabled(false);
  let frames = 0;
  for (let f = 1; f <= 150; f++) {
    s.update(DT, 10 + f * DT, w.env.state);
    if (!frames && w.neon.every((m, i) => m.emissiveIntensity === w.base[i]) && w.sky.mat.uniforms.uShow.value === 0) frames = f;
  }
  out.releases.setEnabledFalseAt10 = { frames, seconds: r4(frames * DT), releases: s.counts.releases };
}
{
  const w = world(false);
  const s = createNightShow(w.opts);
  for (let f = 0; f <= 20 * 60; f++) s.update(DT, f * DT, w.env.state);
  let frames = 0;
  for (let f = 1; f <= 150; f++) {
    s.update(DT, 20 + f * DT, { nightF: 0.1 });
    if (!frames && w.neon.every((m, i) => m.emissiveIntensity === w.base[i]) && w.sky.mat.uniforms.uShow.value === 0) frames = f;
  }
  out.releases.nightDropAt20 = { frames, seconds: r4(frames * DT), releases: s.counts.releases };
}

// ── 5. R10 bit-equivalence: default (no opts.fireworks) vs audits/r10_night_show_ref.js ─────────
if (r10) {
  const w1 = world(false), w2 = world(false);
  const s1 = r10.createNightShow(w1.opts), s2 = createNightShow(w2.opts);
  let diff = 0, cueDiff = 0, showDiff = 0;
  const frames = 400 * 60;
  for (let f = 0; f <= frames; f++) {
    const t = f * DT;
    w1._t = t; w2._t = t;
    s1.update(DT, t, w1.env.state); s2.update(DT, t, w2.env.state);
    const a = s1.state, b = s2.state;
    if (a.active !== b.active || a.phase !== b.phase || a.level !== b.level || a.t !== b.t
        || a.cycle !== b.cycle || a.program !== b.program || a.pre !== b.pre) diff++;
    for (let i = 0; i < w1.neon.length; i++) if (w1.neon[i].emissiveIntensity !== w2.neon[i].emissiveIntensity) diff++;
    if (w1.sky.mat.uniforms.uShow.value !== w2.sky.mat.uniforms.uShow.value) diff++;
    if (w1.env.show !== w2.env.show || w1.env.program !== w2.env.program
        || w1.env.pre !== w2.env.pre || w1.env.showPhase !== w2.env.showPhase) diff++;
    if (w1.rec.holo !== w2.rec.holo || w1.rec.life !== w2.rec.life || w1.rec.beams !== w2.rec.beams || w1.rec.wet !== w2.rec.wet) showDiff++;
  }
  if (JSON.stringify(w1.rec.cues) !== JSON.stringify(w2.rec.cues)) cueDiff = 1;
  const ck = [];
  for (const k of Object.keys(s1.counts)) if (s1.counts[k] !== s2.counts[k]) ck.push(k);
  out.r10Equivalence400s = {
    frameOrCountDiffs: diff + cueDiff + showDiff + ck.length,
    cueDiffs: cueDiff, handleCallDiffs: showDiff, countDiffs: ck,
    r10RefSha: crypto.createHash('sha256').update(fs.readFileSync(REF)).digest('hex').slice(0, 16),
  };
}

// ── 6. determinism: 380 s run signature (default) ─────────────────────────────────────────────
{
  function sig() {
    const w = world(false);
    const s = createNightShow(w.opts);
    const h = crypto.createHash('sha256');
    const buf = [];
    for (let f = 0; f <= 380 * 60; f++) {
      const t = f * DT;
      w._t = t;
      s.update(DT, t, w.env.state);
      const st = s.state;
      if (f % 5 === 0 || st.active) {
        buf.push(st.active ? 1 : 0, st.phase, st.program, st.level.toFixed(12), w.sky.mat.uniforms.uShow.value.toFixed(12));
        if (buf.length > 8000) { h.update(buf.join('|')); buf.length = 0; }
      }
    }
    h.update(buf.join('|'));
    h.update(JSON.stringify(s.counts));
    return h.digest('hex');
  }
  const a = sig(), b = sig();
  out.determinism = { sha256Run1: a, sha256Run2: b, identical: a === b };
}

// ── 7. R11 fireworks run: 400 s with opts.fireworks + mock audio + wetGround.setBurst ───────────
{
  const w = world(true);
  const s = createNightShow(w.opts);
  let maxShowT = 0, fiveErr = 0, active = 0, preFrames = 0;
  for (let f = 0; f <= 400 * 60; f++) {
    const t = f * DT;
    w._t = t;
    s.update(DT, t, w.env.state);
    const st = s.state;
    if (st.active) { active++; if (w.rec.lastShow && w.rec.lastShow[4] !== st.t) fiveErr++; }
    if (st.pre > 0) preFrames++;
  }
  const cues = w.rec.cues;
  const perShow = [];
  let cur = null, shows = 0;
  for (const c of cues) {
    if (c[0] === 'start') { cur = { prog: c[1], start: +c[2].toFixed(4), firework: 0, burst: 0, first: 9e9, last: -1 }; shows++; perShow.push(cur); }
    if (cur && (c[0] === 'firework' || c[0] === 'burst')) {
      cur[c[0]]++;
      const rel = c[2] - cur.start;
      if (rel < cur.first) cur.first = rel;
      if (rel > cur.last) cur.last = rel;
    }
  }
  out.fireworks400 = {
    shows: perShow.map((p) => ({ prog: p.prog, start: p.start, firework: p.firework, burst: p.burst,
      firstRel: +p.first.toFixed(4), lastRel: +p.last.toFixed(4) })),
    counts: { ...s.counts },
    fiveArgClockErr: fiveErr, activeFrames: active, preFrames,
    hooks: { launch: w.rec.fwLaunch, burst: w.rec.fwBurst },
    wetBurstCalls: w.rec.wetBurst.length,
    wetBurstMaxEnergy: r4(Math.max(...w.rec.wetBurst.map((b) => b[1]))),
    wetBurstSample: w.rec.wetBurst.slice(0, 3).map((b) => [r4(b[0]), r4(b[1]), b[2], b[3], b[4]]),
    finalShow: w.rec.lastShow,
    finalRestored: w.neon.every((m, i) => m.emissiveIntensity === w.base[i]),
    cuesTotal: cues.length,
  };
}

// ── 8. fireworks400 with events[] introspection (rise → launch cue, x/z → wet burst anchor) ────
{
  const w = world(true);
  const F = NIGHT_SHOW_FIREWORKS[0];
  w.fw.events = F.bursts.map((t, i) => ({ program: 0, index: i, t, rise: 0.9, x: 100 + i, z: -200 - i }));
  const s = createNightShow(w.opts);
  let riseErr = 0, maxRiseErr = 0;
  for (let f = 0; f <= 40 * 60; f++) {
    const t = f * DT;
    w._t = t;
    s.update(DT, t, w.env.state);
  }
  const fwCues = w.rec.cues.filter((c) => c[0] === 'firework');
  for (let i = 0; i < F.bursts.length; i++) {
    if (!fwCues[i]) { riseErr++; continue; }
    const e = fwCues[i][2] - (8 + F.bursts[i] - 0.9);
    if (e < -1e-9 || e > DT + 1e-9) riseErr++;
    maxRiseErr = Math.max(maxRiseErr, Math.abs(e));
  }
  let wetErr = 0;
  for (let i = 0; i < F.bursts.length; i++) {
    const b = w.rec.wetBurst[i];
    if (!b || b[2] !== 100 + i || b[3] !== -200 - i || b[4] !== 0) wetErr++;
  }
  out.fireworksEventsMock = { launches: fwCues.length, riseErr, maxRiseErr: +maxRiseErr.toFixed(5),
    wetBurstCalls: w.rec.wetBurst.length, wetAnchorErr: wetErr };
}

// ── 9. real peer integration snapshot (if scripts/integration_probe_v11.mjs has run) ────────────
const integ = path.join(OUT, 'integration_v11.json');
if (fs.existsSync(integ)) {
  const j = JSON.parse(fs.readFileSync(integ, 'utf8'));
  out.integrationV11 = { ok: j.ok, checks: j.checks, peers: j.peers,
    measured: { frames: j.measured.frames, shows: j.measured.shows, cues: j.measured.cues,
      fwCalls: j.measured.fwCalls, fwShowTErr: j.measured.fwShowTErr, fwFiredErr: j.measured.fwFiredErr,
      wetBurstMax: j.measured.wetBurstMax, megacity: j.measured.megacity } };
}

fs.writeFileSync(path.join(OUT, 'show_metrics.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({
  ok: true,
  schedule400: { runs: out.schedule400.runs.map((r) => `${r.start}-${r.end}:p${r.prog}`), preFrames: out.schedule400.preFrames, cues: out.schedule400.cues.length, r11AllZero: out.schedule400.r11AllZero, finalRestored: out.schedule400.finalRestored },
  show60: out.show60.map((x) => ({ p: x.program, levelMax: x.levelMax, gainMax: x.gainMax, maxRunSec: x.maxPositiveRunSeconds, zeroFrac: x.baselineFraction })),
  continuity480: out.continuity480, releases: out.releases,
  r10: out.r10Equivalence400s, det: out.determinism.identical,
  fireworks400: { shows: out.fireworks400.shows, counts: out.fireworks400.counts, hooks: out.fireworks400.hooks, wetBurstCalls: out.fireworks400.wetBurstCalls, fiveArgClockErr: out.fireworks400.fiveArgClockErr, cuesTotal: out.fireworks400.cuesTotal },
  fireworksEventsMock: out.fireworksEventsMock,
  integ: out.integrationV11 ? out.integrationV11.ok : null,
}, null, 1));
