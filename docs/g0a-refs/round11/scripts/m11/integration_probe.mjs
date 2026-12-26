// m11 (R11) — 400 s @ 60 Hz deterministic integration probe for thunder_lightning.js v3.
// Drives a night/storm/dusk timeline with auto strikes, a camera orbit and the sky/env stubs
// main.js wires, and records the flash / sheet / uHit traces, draw/tri envelopes, determinism
// and update() CPU cost. Writes audits/integration_probe.json.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import * as THREE from 'three';
import { fileURLToPath } from 'node:url';
import { createThunder } from '../out/thunder_lightning.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DT = 1 / 60;
const FRAMES = 400 * 60;
function run(seed, opts = {}) {
  const scene = new THREE.Scene();
  const sky = { mat: { uniforms: { uFlash: { value: 0 } } } };
  const env = { flash: 0 };
  const api = createThunder(scene, { seed, pixelRatio: 1, sky, env, ...opts });
  const cam = new THREE.PerspectiveCamera(55.05, 16 / 9, 0.4, 9000);
  const hash = crypto.createHash('sha256');
  let maxFlash = 0, maxPulse = 0, maxHit = 0, bad = 0, maxDraws = 0, maxTris = 0;
  let clearStrikes = 0, stormStrikes = 0, dayStrikes = 0, stormFrames = 0, nightFrames = 0;
  let sawNear = 0, sawFar = 0, sawSheet = 0;
  let prevStrikes = 0;
  let t0 = process.hrtime.bigint();
  for (let i = 0; i < FRAMES; i++) {
    const t = (i + 1) * DT;
    // timeline: night 0-140 s clear, storm 140-210, clear 210-280, dusk 280-300 (nightF ramp),
    // day 300-320, night 320-400 clear
    let nightF = 1, stormF = 0;
    if (t >= 140 && t < 210) stormF = 1;
    if (t >= 280 && t < 300) nightF = Math.max(0, 1 - (t - 280) / 20);
    if (t >= 300 && t < 320) { nightF = 0; stormF = 0; }
    if (t >= 320) nightF = 1;
    const state = { nightF, duskF: 0, dayF: 0, stormF };
    const az = t * 0.13;
    cam.position.set(Math.cos(az) * 40, 3.3, Math.sin(az) * 40);
    cam.lookAt(Math.cos(az) * 140, 8, Math.sin(az) * 140);
    cam.updateMatrixWorld(true);
    api.update(DT, t, cam, state);
    if (!Number.isFinite(api.flash) || api.flash < 0 || api.flash > 1
      || !Number.isFinite(api.counts.sheetPulse) || api.counts.sheetPulse < 0 || api.counts.sheetPulse > 1
      || !Number.isFinite(api.uniforms.sheet.uHit.value) || api.uniforms.sheet.uHit.value < 0
      || api.uniforms.sheet.uHit.value > 1 || api.counts.activeDraws > 3 || api.counts.tris > 1664) bad++;
    if (env.flash !== api.flash || sky.mat.uniforms.uFlash.value !== api.flash) bad++;
    maxFlash = Math.max(maxFlash, api.flash);
    maxPulse = Math.max(maxPulse, api.counts.sheetPulse);
    maxHit = Math.max(maxHit, api.uniforms.sheet.uHit.value);
    maxDraws = Math.max(maxDraws, api.counts.activeDraws);
    maxTris = Math.max(maxTris, api.counts.tris);
    if (nightF > 0.45) nightFrames++;
    if (stormF > 0.4 && nightF > 0.45) stormFrames++;
    if (api.counts.strikes > prevStrikes) {
      prevStrikes = api.counts.strikes;
      if (nightF <= 0.25) dayStrikes++;
      else if (stormF > 0.4) stormStrikes++;
      else clearStrikes++;
      if (api.counts.lastKind === 1) sawNear++;
      else if (api.counts.lastKind === 2) sawFar++;
      else sawSheet++;
    }
    hash.update(Float64Array.from([api.flash, api.counts.sheetPulse,
      api.uniforms.sheet.uHit.value, api.counts.lastRadius, api.counts.ribbons]));
  }
  const dtMs = Number(process.hrtime.bigint() - t0) / 1e6 / FRAMES;
  const counts = { ...api.counts };
  api.dispose();
  return { trace: hash.digest('hex'), maxFlash, maxPulse, maxHit, bad, maxDraws, maxTris,
    clearStrikes, stormStrikes, dayStrikes, stormFrames, nightFrames, sawNear, sawFar, sawSheet,
    strikes: counts.strikes, nearStrikes: counts.nearStrikes, farStrikes: counts.farStrikes,
    sheetStrikes: counts.sheetStrikes, updateMsPerFrame: +dtMs.toFixed(4) };
}
const a = run(20261011);
const b = run(20261011);
const leg = run(20261011, { legacy: true });
const out = {
  probe: 'integration_probe', frames: FRAMES, seconds: 400, dt: DT,
  runA: a, runB: b, legacy: { trace: leg.trace, maxFlash: leg.maxFlash, maxPulse: leg.maxPulse, bad: leg.bad },
  ok: a.trace === b.trace && a.bad === 0 && leg.bad === 0 && a.dayStrikes === 0
    && a.clearStrikes > 0 && a.stormStrikes > 0 && a.sawNear > 0 && a.sawFar > 0 && a.sawSheet > 0
    && a.maxDraws <= 3 && a.maxTris <= 1664 && a.maxFlash <= 1 && a.maxPulse <= 1 && a.maxHit <= 1
    && a.updateMsPerFrame < 0.5,
};
fs.writeFileSync(path.resolve(__dirname, '../audits/integration_probe.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
process.exit(out.ok ? 0 : 1);
