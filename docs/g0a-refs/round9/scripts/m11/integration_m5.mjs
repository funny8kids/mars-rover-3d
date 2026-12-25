#!/usr/bin/env node
// integration_m5.mjs — cross-module check: real sky_holo.js v2 driven by m5's night_show.js for
// 240 s at 60 Hz (night, no storm). Verifies the hand-off contract end to end:
//   * night_show calls setShow(level, stage 0..3) -> uShow tracks state.level, uShowPh = stage/4;
//   * all uniforms stay finite; uShowT rate = 1 + 1.8*level;
//   * after every show ends the holograms return to exact baseline (uShow=0, uShowPh=0, rate 1x);
//   * megacity emissive baselines restored, sky.uShow zeroed, 2 scheduled shows in 240 s;
//   * two identical runs produce the same digest.
// Usage: node scripts/integration_m5.mjs [--out ../audits/integration_m5.json]
import * as THREE from 'three';
import { createHash } from 'node:crypto';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createSkyHolo } from '../out/sky_holo.js';
import { createNightShow } from '../../m5/out/night_show.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'integration_m5.json');

const KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh'];

function makeCam() {
  const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
  cam.position.set(-22, 6, -33.6);
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  return cam;
}

function runOnce() {
  const scene = new THREE.Scene();
  const cam = makeCam();
  const holo = createSkyHolo(scene, { pixelRatio: 1.5, height: 720 });
  const mats = [
    { name: 'neon_cyan', emissiveIntensity: 2.0 },
    { name: 'neon_magenta', emissiveIntensity: 1.5 },
    { name: 'neon_amber', emissiveIntensity: 3.0 },
    { name: 'neon_white', emissiveIntensity: 1.0 },
    { name: 'neon_red', emissiveIntensity: 2.5 },
  ];
  const baseEm = mats.map(m => m.emissiveIntensity);
  const megacity = { materials: mats, materialGroups: null };
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  let lifeCalls = 0, lastLife = null;
  const neonLife = { setShow(l, p) { lifeCalls++; lastLife = [l, p]; } };
  const cues = [];
  const audio = { showCue(k) { cues.push(k); } };
  const env = { state: { nightF: 1, duskF: 0, stormF: 0 }, flash: 0 };
  const show = createNightShow({ megacity, sky, skyHolo: holo, neonLife, audio, env });

  const h = createHash('sha256');
  const phasesSeen = new Set();
  const stats = {
    frames: 0, badFinite: 0, badRate: 0, badLevel: 0, badHoloBaseline: 0,
    showFrames: 0, baselineFrames: 0, maxShow: 0, maxShowClockLead: 0,
    shows: 0, cues, phasesSeen: [], afterShowBaselineOK: true, emissiveRestored: true,
  };
  const dt = 1 / 60;
  const st = env.state;
  let wasActive = false;
  let framesSinceShow = 9999;
  let prevShowT = holo.materials[0].uniforms.uShowT.value;
  let prevTime = holo.materials[0].uniforms.uTime.value;

  for (let f = 0; f < 240 * 60; f++) {
    const t = f * dt;
    show.update(dt, t, st);
    holo.update(dt, t, cam, st);
    stats.frames++;
    const ss = show.state;
    const u = holo.materials[0].uniforms;
    if (!Number.isFinite(u.uShow.value) || !Number.isFinite(u.uShowT.value) || !Number.isFinite(u.uShowPh.value)) stats.badFinite++;
    for (const m of holo.materials) for (const k of KEYS) if (!Number.isFinite(m.uniforms[k].value)) stats.badFinite++;
    // uShow tracks night_show's level exactly
    if (Math.abs(u.uShow.value - ss.level) > 1e-12) stats.badLevel++;
    // rate = 1 + 1.8*level over the frame (uShow is constant within a frame)
    const lv = u.uShow.value;
    const dT = u.uTime.value - prevTime;
    const dST = u.uShowT.value - prevShowT;
    if (Math.abs(dST - dT * (1 + 1.8 * lv)) > 1e-9) stats.badRate++;
    prevShowT = u.uShowT.value; prevTime = u.uTime.value;
    const lead = u.uShowT.value - u.uTime.value;
    if (lead > stats.maxShowClockLead) stats.maxShowClockLead = lead;
    if (ss.active) {
      stats.showFrames++;
      if (ss.level > stats.maxShow) stats.maxShow = ss.level;
      phasesSeen.add(Math.round(u.uShowPh.value * 4) / 4);
      framesSinceShow = 0;
    } else {
      stats.baselineFrames++;
      framesSinceShow++;
      // after the release tail (finishShow) the layer must be at exact baseline
      if (framesSinceShow > 1 && (u.uShow.value !== 0 || u.uShowPh.value !== 0)) stats.badHoloBaseline++;
      if (u.uShow.value === 0 && u.uShowPh.value === 0) {
        // rate must be exactly 1x in baseline frames
        if (Math.abs(dST - dT) > 1e-12) stats.badRate++;
      }
    }
    if (wasActive && !ss.active) {
      stats.shows++;
      // right after finishShow the layer is baseline; baseline check above catches the rest
      if (u.uShow.value !== 0 || u.uShowPh.value !== 0) stats.afterShowBaselineOK = false;
    }
    if (f % 5 === 0) h.update(`${t.toFixed(4)}|${u.uShow.value.toFixed(6)}|${u.uShowPh.value.toFixed(6)}|${u.uShowT.value.toFixed(6)}|${sky.mat.uniforms.uShow.value.toFixed(6)}`);
    wasActive = ss.active;
  }
  stats.phasesSeen = [...phasesSeen].sort((a, b) => a - b);
  stats.shows = show.counts.shows;
  stats.counts = { shows: show.counts.shows, scheduled: show.counts.scheduled, cues: show.counts.cues, updates: show.counts.updates, lifeCalls, lastLife };
  stats.cues = cues.slice();
  stats.emissiveRestored = mats.every((m, i) => m.emissiveIntensity === baseEm[i]);
  stats.skyShowAfter = sky.mat.uniforms.uShow.value;
  stats.finalShow = { uShow: holo.materials[0].uniforms.uShow.value, uShowPh: holo.materials[0].uniforms.uShowPh.value, level: holo.counts.level, activeDraws: holo.counts.activeDraws };
  const digest = h.digest('hex');
  holo.dispose();
  return { digest, stats };
}

const a = runOnce();
const b = runOnce();
const s = a.stats;
const checks = [
  ['240 s run: finite uniforms', s.badFinite === 0],
  ['uShow === night_show level every frame', s.badLevel === 0],
  ['uShowT rate = 1 + 1.8*level every frame (and exact 1x at baseline)', s.badRate === 0],
  ['after each show: uShow=0 / uShowPh=0 (no stuck show state)', s.afterShowBaselineOK && s.badHoloBaseline === 0],
  ['2 scheduled shows in 240 s', s.shows === 2],
  ['cues start/peak/end per show', s.cues.filter(c => c === 'start').length === 2 && s.cues.filter(c => c === 'peak').length === 2 && s.cues.filter(c => c === 'end').length === 2],
  ['4 stage phases reach the holograms (0, .25, .5, .75)', s.phasesSeen.length === 4],
  ['show level reached 1.0', s.maxShow >= 0.999],
  ['show frames / baseline frames both exercised', s.showFrames > 2000 && s.baselineFrames > 8000],
  ['megacity emissive baselines restored', s.emissiveRestored],
  ['sky.uShow back to 0', s.skyShowAfter === 0],
  ['final state baseline (uShow 0, level 1 night)', s.finalShow.uShow === 0 && s.finalShow.uShowPh === 0 && s.finalShow.level === 1 && s.finalShow.activeDraws === 4],
  ['two identical runs -> identical digest', a.digest === b.digest],
];
let fails = 0;
for (const [msg, cond] of checks) { if (!cond) { fails++; console.log('FAIL:', msg); } }
const report = {
  integration: 'sky_holo_v2 + m5/night_show',
  ok: fails === 0, fails,
  digest: a.digest,
  showFrames: s.showFrames, baselineFrames: s.baselineFrames, maxShow: s.maxShow,
  maxShowClockLead: s.maxShowClockLead, phasesSeen: s.phasesSeen, cues: s.cues,
  counts: s.counts, finalShow: s.finalShow,
  checks: checks.map(([msg, ok]) => ({ ok: !!ok, msg })),
};
mkdirSync(path.dirname(outFile), { recursive: true });
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ integration: report.integration, ok: report.ok, passes: checks.length - fails, total: checks.length, shows: s.shows, showFrames: s.showFrames, maxShow: s.maxShow, phasesSeen: s.phasesSeen, cues: s.cues, digest: a.digest.slice(0, 16) }));
process.exit(fails ? 1 : 0);
