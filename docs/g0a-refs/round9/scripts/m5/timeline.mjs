#!/usr/bin/env node
// m5 timeline dumper — prints / writes the deterministic 28 s show curve of out/night_show.js.
// Run: .scratch/node/bin/node .ultramath/smy2mscs2/m5/scripts/timeline.mjs
// Writes out/show_timeline.json: { timing, phases, gains, summary, samples[] } for REPORT.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const mod = await import(pathToFileURL(path.join(OUT, 'night_show.js')).href);
const { createNightShow, NIGHT_SHOW_TIMING, NIGHT_SHOW_PHASES, NIGHT_SHOW_GAINS } = mod;

const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const MATS = GROUPS.map((g) => new THREE.MeshStandardMaterial({ name: 'neon_' + g, emissiveIntensity: 1 }));
const megacity = { materials: MATS };
const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
const holo = { setShow() {} };
const life = { setShow() {} };
const audio = { showCue() {} };
const env = { state: { nightF: 1 } };
const show = createNightShow({ megacity, sky, skyHolo: holo, neonLife: life, audio, env });

const dt = 1 / 120;
const samples = [];
let phaseStats = [0, 1, 2, 3].map(() => ({ levelMin: Infinity, levelMax: -Infinity, gainMax: [0, 0, 0, 0, 0], n: 0 }));
const started = [];
let prevActive = false;
for (let i = 0; i <= Math.round(40 / dt); i++) {
  const el = i * dt;
  show.update(dt, el, { nightF: 1 });
  const st = show.state;
  if (st.active && !prevActive) started.push({ t: +el.toFixed(4), stamp: +st.t.toFixed(4), cycle: st.cycle });
  prevActive = st.active;
  if (st.active) {
    const ps = phaseStats[st.phase];
    ps.n++;
    if (st.level < ps.levelMin) ps.levelMin = st.level;
    if (st.level > ps.levelMax) ps.levelMax = st.level;
    for (let g = 0; g < 5; g++) {
      const gain = MATS[g].emissiveIntensity - 1;
      if (gain > ps.gainMax[g]) ps.gainMax[g] = gain;
    }
  }
  if (i % Math.round(0.25 / dt) === 0 && st.active) {
    samples.push({
      t: +st.t.toFixed(2), phase: st.phase, level: +st.level.toFixed(4),
      uShow: +sky.mat.uniforms.uShow.value.toFixed(4),
      gains: MATS.map((m) => +(m.emissiveIntensity - 1).toFixed(4)),
    });
  }
}
const round = (v) => (Number.isFinite(v) ? +v.toFixed(4) : null);
const summary = {
  timing: NIGHT_SHOW_TIMING,
  phases: NIGHT_SHOW_PHASES,
  gains: NIGHT_SHOW_GAINS,
  starts: started,
  phaseStats: phaseStats.map((p) => ({
    levelMin: round(p.levelMin), levelMax: round(p.levelMax),
    gainMax: p.gainMax.map(round), frames: p.n,
  })),
  countsAt40: { ...show.counts },
  materialsRestored: MATS.map((m) => m.emissiveIntensity === 1),
  sampledSeconds: samples.length,
};
fs.writeFileSync(path.join(OUT, 'show_timeline.json'), JSON.stringify({ summary, samples }, null, 1));
console.log(JSON.stringify(summary, null, 1));
