#!/usr/bin/env node
// m5 metrics — measured numbers for out/night_show.js (REPORT.md evidence).
// Run: .scratch/node/bin/node .ultramath/smy2mscs2/m5/scripts/metrics.mjs
// Writes out/show_metrics.json; deterministic (same module, same stubs, no RNG).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const { createNightShow, NIGHT_SHOW_TIMING, NIGHT_SHOW_PHASES, NIGHT_SHOW_GAINS } =
  await import(pathToFileURL(path.join(OUT, 'night_show.js')).href);

const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const r4 = (v) => +v.toFixed(4);

function makeWorld() {
  const neon = GROUPS.map((g) => new THREE.MeshStandardMaterial({ name: 'neon_' + g, emissiveIntensity: 1.0 }));
  const other = [new THREE.MeshStandardMaterial({ name: 'mega_windows', emissiveIntensity: 0.6 })];
  const rec = { cues: [], holoCalls: 0, lifeCalls: 0, holoLastLevel: -1, lifeLastLevel: -1 };
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const skyHolo = { setShow(l, p) { rec.holoCalls++; rec.holoLastLevel = l; } };
  const neonLife = { setShow(l, p) { rec.lifeCalls++; rec.lifeLastLevel = l; } };
  const audio = { showCue(k) { rec.cues.push(k); } };
  const env = { state: { nightF: 1 }, show: 0 };
  const megacity = { materials: [...neon, ...other] };
  return { neon, other, rec, sky, skyHolo, neonLife, audio, env, megacity, opts: { megacity, sky, skyHolo, neonLife, audio, env } };
}

const out = { timing: NIGHT_SHOW_TIMING, phases: NIGHT_SHOW_PHASES, gains: NIGHT_SHOW_GAINS };

// ── 1. 60 Hz single show (8 → 36 s): phase ranges, pulse runs, dwell, boundary continuity ──────
{
  const DT = 1 / 60;
  const w = makeWorld();
  const show = createNightShow(w.opts);
  const phaseStats = [0, 1, 2, 3].map(() => ({ levelMin: Infinity, levelMax: -Infinity, gainMax: [0, 0, 0, 0, 0], frames: 0 }));
  const run = [0, 0, 0, 0, 0], maxRun = [0, 0, 0, 0, 0], zeroFrames = [0, 0, 0, 0, 0];
  let activeFrames = 0, levelMax = 0, levelMin = 1, gainStepMax = 0;
  const prevG = [0, 0, 0, 0, 0];
  for (let i = 0; i <= Math.round(28.5 / DT); i++) {
    const el = 8 + i * DT;
    show.update(DT, el, { nightF: 1 });
    const st = show.state;
    if (!st.active) continue;
    activeFrames++;
    const ps = phaseStats[st.phase];
    ps.frames++;
    if (st.level < ps.levelMin) ps.levelMin = st.level;
    if (st.level > ps.levelMax) ps.levelMax = st.level;
    if (st.level > levelMax) levelMax = st.level;
    if (st.level < levelMin) levelMin = st.level;
    for (let g = 0; g < 5; g++) {
      const gain = w.neon[g].emissiveIntensity - 1;
      if (gain > ps.gainMax[g]) ps.gainMax[g] = gain;
      const d = Math.abs(gain - prevG[g]);
      if (d > gainStepMax) gainStepMax = d;
      prevG[g] = gain;
      if (gain > 1e-7) { run[g]++; if (run[g] > maxRun[g]) maxRun[g] = run[g]; }
      else { run[g] = 0; zeroFrames[g]++; }
    }
  }
  out.show60 = {
    activeFrames,
    phaseStats: phaseStats.map((p) => ({
      frames: p.frames, levelMin: r4(p.levelMin), levelMax: r4(p.levelMax), gainMax: p.gainMax.map(r4),
    })),
    levelMin: r4(levelMin), levelMax: r4(levelMax),
    maxPositiveRunFrames: maxRun, maxPositiveRunSeconds: maxRun.map((f) => r4(f / 60)),
    baselineFrames: zeroFrames,
    maxGainStepPerFrame: r4(gainStepMax),
    peakEmissiveRatio: r4(1 + show.counts.peakGain),
    counts: { ...show.counts },
  };
}

// ── 2. 240 s schedule at 60 fps: starts, cues, completed, baselines ─────────────────────────────
{
  const DT = 1 / 60;
  const w = makeWorld();
  const show = createNightShow(w.opts);
  const starts = [];
  let was = false, dirtyAtRest = 0;
  for (let i = 0; i <= 14400; i++) {
    const el = i * DT;
    show.update(DT, el, { nightF: 1 });
    const st = show.state;
    if (st.active && !was) starts.push(r4(el));
    was = st.active;
    const inWindow = (el >= 8 - 1e-9 && el <= 36 + 1e-9) || (el >= 128 - 1e-9 && el <= 156 + 1e-9);
    if (!inWindow) for (let g = 0; g < 5; g++) if (w.neon[g].emissiveIntensity !== 1) dirtyAtRest++;
  }
  out.schedule240 = { starts, cues: w.rec.cues, shows: show.counts.shows, completed: show.counts.completed, dirtyAtRest };
}

// ── 3. release measurements: setEnabled(false) at t = 10 s, nightF drop at t = 20 s ────────────
function measureCut(cutAtShowT, mode) {
  const DT = 1 / 60;
  const w = makeWorld();
  const show = createNightShow(w.opts);
  for (let i = 0; i <= Math.round(cutAtShowT / DT); i++) show.update(DT, 8 + i * DT, { nightF: 1 });
  const tCut = 10 + cutAtShowT;
  if (mode === 'disable') show.setEnabled(false);
  let frames = -1;
  for (let i = 1; i <= 180; i++) {
    const el = 8 + cutAtShowT + i * DT;
    show.update(DT, el, { nightF: mode === 'gate' ? 0.1 : 1 });
    if (frames < 0 && w.neon.every((m) => m.emissiveIntensity === 1) && w.sky.mat.uniforms.uShow.value === 0
      && w.env.show === 0 && w.rec.holoLastLevel === 0 && w.rec.lifeLastLevel === 0) frames = i;
  }
  return { mode, cutAtShowT, releaseFrames: frames, releaseSeconds: r4(frames / 60), endCues: w.rec.cues.filter((c) => c === 'end').length };
}
out.releases = [measureCut(10, 'disable'), measureCut(20, 'gate')];

// ── 4. fallback holo multiplier peak ───────────────────────────────────────────────────────────
{
  const DT = 1 / 60;
  const u = { value: 0.5 };
  const show = createNightShow({ skyHolo: { uniforms: [{ uLevel: u }] } });
  let maxMul = 0;
  for (let i = 0; i <= Math.round(28.5 / DT); i++) {
    const el = 8 + i * DT;
    u.value = 0.5;                                  // sky_holo.update() rewrite
    show.update(DT, el, { nightF: 1 });
    const m = u.value / 0.5; if (m > maxMul) maxMul = m;
  }
  out.holoFallback = { maxMultiplier: r4(maxMul), restored: u.value === 0.5, formula: '1 + 0.6*level' };
}

fs.writeFileSync(path.join(OUT, 'show_metrics.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
