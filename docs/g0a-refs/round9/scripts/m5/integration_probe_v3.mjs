#!/usr/bin/env node
// m5 integration probe v3 — night_show driving the real R9 modules from the other members'
// out/ folders (m9 neon_life v3, m11 sky_holo v2, m6 sky v3, m4 night_audio) for 240 s at 60 Hz,
// in the recommended main.js order: nightShow.update → neonLife.update → skyHolo.update.
// Writes out/integration_v3.json; exit 0 when every hand-off check passes.
// Run: .scratch/node/bin/node .ultramath/smy2mscs2/m5/scripts/integration_probe_v3.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const U = path.resolve(HERE, '..', '..');           // .ultramath/smy2mscs2
const OUT = path.resolve(HERE, '..', 'out');
const load = (p) => import(pathToFileURL(p).href);

const { createNightShow } = await load(path.join(OUT, 'night_show.js'));
const { createNeonLife } = await load(path.join(U, 'm9', 'out', 'neon_life.js'));
const { createSkyHolo } = await load(path.join(U, 'm11', 'out', 'sky_holo.js'));
const { createSky } = await load(path.join(U, 'm6', 'out', 'sky.js'));
const { createNightAudio } = await load(path.join(U, 'm4', 'out', 'night_audio.js'));

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
camera.position.set(-22, 6, -33.6);
camera.updateMatrixWorld();
camera.updateProjectionMatrix();

const sky = createSky(scene);
if (!sky.mat.uniforms.uShow) throw new Error('m6 sky v3 missing uShow');
const holo = createSkyHolo(scene, { pixelRatio: 1, height: 900 });
const life = createNeonLife(scene, {});
const audio = createNightAudio({});

const defs = [['neon_cyan', 1.2, 0.75], ['neon_magenta', 1.05, 0.9], ['neon_amber', 0.95, 1.1],
  ['neon_white', 1.3, 0.8], ['neon_red', 0.85, 1.0]];
const mats = [];
for (const [name, a, b] of defs) {
  mats.push(new THREE.MeshStandardMaterial({ name, emissiveIntensity: a }));
  mats.push(new THREE.MeshStandardMaterial({ name, emissiveIntensity: b }));
}
const groups = { cyan: [mats[0], mats[1]], magenta: [mats[2], mats[3]], amber: [mats[4], mats[5]],
  white: [mats[6], mats[7]], red: [mats[8], mats[9]], windows: [], ads: [] };
const base = mats.map((m) => m.emissiveIntensity);
const megacity = { materials: mats, materialGroups: groups };
const env = { state: { nightF: 1, duskF: 0, stormF: 0 }, flash: 0 };

const show = createNightShow({ megacity, sky, skyHolo: holo, neonLife: life, audio, env });
const DT = 1 / 60;
const st = env.state;
const s = {
  frames: 0, badSky: 0, badHolo: 0, badLife: 0, badFinite: 0, badBaseline: 0,
  maxLevel: 0, lifePhaseMask: 0, holoPhaseMask: 0, cues: 0, shows: 0, showFrames: 0, restFrames: 0,
};
let wasActive = false;
const lifeU = life.materials.map((m) => m.uniforms.uShow || null);
for (let f = 0; f < 240 * 60; f++) {
  const t = f * DT;
  show.update(DT, t, st);
  life.update(DT, t, camera, st);
  holo.update(DT, t, camera, st);
  s.frames++;
  const ss = show.state;
  const uShow = sky.mat.uniforms.uShow.value;
  if (Math.abs(uShow - ss.level) > 1e-12) s.badSky++;
  const hu = holo.materials[0].uniforms;
  if (Math.abs(hu.uShow.value - ss.level) > 1e-12) s.badHolo++;
  if (!lifeU.every((u) => u && Math.abs(u.value - ss.level) < 1e-12)) s.badLife++;
  if (!Number.isFinite(uShow) || !Number.isFinite(hu.uShow.value) || !Number.isFinite(hu.uShowPh.value)) s.badFinite++;
  if (ss.active) {
    s.showFrames++;
    if (ss.level > s.maxLevel) s.maxLevel = ss.level;
    s.holoPhaseMask |= 1 << Math.round(hu.uShowPh.value * 4);
    const ls = life.show();
    s.lifePhaseMask |= 1 << Math.round(ls.phase * 4);
    s.lifeLevel = ls.level;
  } else {
    s.restFrames++;
    if (t > 36.05 && (uShow !== 0 || hu.uShow.value !== 0 || hu.uShowPh.value !== 0 || life.show().level !== 0)) s.badBaseline++;
  }
  if (ss.active && !wasActive) s.shows++;
  wasActive = ss.active;
}
s.cues = show.counts.cues;
s.emissiveRestored = mats.every((m, i) => m.emissiveIntensity === base[i]);
s.final = { skyShow: sky.mat.uniforms.uShow.value, holoShow: holo.materials[0].uniforms.uShow.value,
  holoPh: holo.materials[0].uniforms.uShowPh.value, life: life.show(), envShow: env.show };
s.counts = { shows: show.counts.shows, scheduled: show.counts.scheduled, cues: show.counts.cues,
  cuesStart: show.counts.cuesStart, cuesPeak: show.counts.cuesPeak, cuesEnd: show.counts.cuesEnd,
  peakLevel: +show.counts.peakLevel.toFixed(6), peakGain: +show.counts.peakGain.toFixed(6),
  materials: show.counts.materials };
s.audioCounts = audio.counts ? JSON.parse(JSON.stringify(audio.counts)) : null;
s.checks = {
  skyShowTracksLevel: s.badSky === 0,
  holoShowTracksLevel: s.badHolo === 0,
  lifeShowTracksLevel: s.badLife === 0,
  finite: s.badFinite === 0,
  baselineAfterShow: s.badBaseline === 0 && s.emissiveRestored && s.final.skyShow === 0
    && s.final.holoShow === 0 && s.final.holoPh === 0 && s.final.life.level === 0 && s.final.envShow === 0,
  twoShowsTwoCueTriplets: s.shows === 2 && s.counts.cuesStart === 2 && s.counts.cuesPeak === 2 && s.counts.cuesEnd === 2,
  fourStagesBoth: s.holoPhaseMask === 0b1111 && s.lifePhaseMask === 0b1111,
  peakLevelReached: s.maxLevel >= 0.999,
};
s.ok = Object.values(s.checks).every(Boolean);
fs.writeFileSync(path.join(OUT, 'integration_v3.json'), JSON.stringify(s, null, 1));
console.log(JSON.stringify({ ok: s.ok, checks: s.checks, maxLevel: +s.maxLevel.toFixed(4), counts: s.counts,
  holoPhaseMask: s.holoPhaseMask.toString(2), lifePhaseMask: s.lifePhaseMask.toString(2),
  final: s.final, audioCounts: s.audioCounts }, null, 1));
holo.dispose(); life.dispose(); audio.dispose();
process.exit(s.ok ? 0 : 1);
