// m3 — reproducible evidence probe for out/thunder_lightning.js.
// Run:  .scratch/node/bin/node .ultramath/smy2mscs2/m3/scripts/probe.mjs > .ultramath/smy2mscs2/m3/audits/probe_summary.json
// Deterministic (fixed seeds, fixed dt); no WebGL needed.

import * as THREE from 'three';
import { createThunder } from '../out/thunder_lightning.js';

const out = { module: 'thunder_lightning.js', three: THREE.REVISION, deterministic: true };

// ── 1. geometry over 10 seeds × 5 strikes ───────────────────────────────────
{
  const W = 1920, H = 1080;
  const cam = new THREE.PerspectiveCamera(55, W / H, 0.1, 20000);
  cam.position.set(0, 24, 0);
  cam.lookAt(0, 24, -1200);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
  let ribbonsMin = 99, ribbonsMax = 0, trisMin = 1e9, trisMax = 0, vertsMax = 0;
  let rMin = 1e9, rMax = 0, topMin = 1e9, topMax = 0, botMin = 1e9, botMax = 0;
  let yMinV = 1e9, yMaxV = -1e9;
  let inFramePctSum = 0, inFrameCount = 0;
  let failures = 0;
  const ribbonHisto = {};
  const wp = new THREE.Vector3(), side = new THREE.Vector3(), t = new THREE.Vector3(), view = new THREE.Vector3();
  for (let seed = 1; seed <= 10; seed++) {
    const api = createThunder(new THREE.Scene(), { seed, auto: false });
    api.update(1 / 60, 0, cam, st);
    for (let s = 0; s < 5; s++) {
      api.trigger();
      const c = api.counts;
      const rn = c.ribbons;
      ribbonHisto[rn] = (ribbonHisto[rn] || 0) + 1;
      ribbonsMin = Math.min(ribbonsMin, rn); ribbonsMax = Math.max(ribbonsMax, rn);
      trisMin = Math.min(trisMin, c.boltTris); trisMax = Math.max(trisMax, c.boltTris);
      vertsMax = Math.max(vertsMax, c.verts);
      rMin = Math.min(rMin, c.lastRadius); rMax = Math.max(rMax, c.lastRadius);
      topMin = Math.min(topMin, c.lastTopY); topMax = Math.max(topMax, c.lastTopY);
      botMin = Math.min(botMin, c.lastBottomY); botMax = Math.max(botMax, c.lastBottomY);
      if (rn < 3 || rn > 5 || c.boltTris > 320 || c.verts > 330) failures++;
      const geo = api.group.children[0].geometry;
      const pos = geo.attributes.position.array;
      const tan = geo.attributes.aTangent.array;
      const sa = geo.attributes.aSide.array;
      const par = geo.attributes.aParam.array;
      let inFrame = 0;
      for (let k = 0; k < c.verts; k++) {
        const i3 = k * 3;
        const y = pos[i3 + 1];
        if (y < yMinV) yMinV = y;
        if (y > yMaxV) yMaxV = y;
        wp.set(pos[i3], y, pos[i3 + 2]);
        t.set(tan[i3], tan[i3 + 1], tan[i3 + 2]);
        view.copy(cam.position).sub(wp);
        side.crossVectors(t, view).normalize();
        wp.addScaledVector(side, sa[k] * par[k * 4]);
        wp.project(cam);
        if (wp.x >= -1 && wp.x <= 1 && wp.y >= -1 && wp.y <= 1) inFrame++;
      }
      inFramePctSum += 100 * inFrame / c.verts;
      inFrameCount++;
    }
    api.dispose();
  }
  out.geometry = {
    strikes: inFrameCount,
    ribbonHistogram: ribbonHisto,
    ribbons: [ribbonsMin, ribbonsMax],
    boltTris: [trisMin, trisMax],
    maxVerts: vertsMax,
    strikeRadius_m: [+rMin.toFixed(1), +rMax.toFixed(1)],
    topY_m: [+topMin.toFixed(1), +topMax.toFixed(1)],
    bottomY_m: [+botMin.toFixed(1), +botMax.toFixed(1)],
    vertexYRange_m: [+yMinV.toFixed(1), +yMaxV.toFixed(1)],
    inFramePercent_1080p55deg_horizontal: +(inFramePctSum / inFrameCount).toFixed(1),
    failures,
  };
}

// ── 2. envelope timeline (240 Hz sampling after trigger) ────────────────────
{
  const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 20000);
  cam.position.set(0, 24, 0); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  const api = createThunder(new THREE.Scene(), { seed: 7 });
  const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
  api.update(1 / 240, 0, cam, st);
  api.trigger();
  const dt = 1 / 240;
  let mainPeak = 0, secPeak = 0, f012 = 0, f018 = 0, f025 = 0, f050 = 0, lastNonZero = 0, maxSeen = 0;
  let secAt = 0;
  const samples = [];
  for (let i = 1; i <= 240 * 1.0; i++) {
    const tt = i * dt;
    api.update(dt, tt, cam, st);
    const f = api.flash;
    if (f > maxSeen) maxSeen = f;
    if (tt <= 0.1 && f > mainPeak) mainPeak = f;
    if (tt >= 0.17 && tt <= 0.4 && f > secPeak) { secPeak = f; secAt = tt; }
    if (Math.abs(tt - 0.12) < dt * 0.51) f012 = f;
    if (Math.abs(tt - 0.18) < dt * 0.51) f018 = f;
    if (Math.abs(tt - 0.25) < dt * 0.51) f025 = f;
    if (Math.abs(tt - 0.50) < dt * 0.51) f050 = f;
    if (f > 0) lastNonZero = tt;
    if (i <= 240 * 0.30) samples.push(+f.toFixed(4));
  }
  out.envelope = {
    mainPeak: +mainPeak.toFixed(4),
    f_at_0_12s: +f012.toFixed(4),
    secondPeak: +secPeak.toFixed(4),
    secondPeakAt_s: +secAt.toFixed(4),
    f_at_0_18s: +f018.toFixed(4),
    f_at_0_25s: +f025.toFixed(4),
    f_at_0_50s: +f050.toFixed(4),
    lastNonZero_s: +lastNonZero.toFixed(4),
    maxSeen: +maxSeen.toFixed(4),
    first30_samples_240Hz: samples,
  };
  api.dispose();
}

// ── 3. schedule statistics over long deterministic runs ────────────────────
function schedule(seed, seconds, stateFor, dt = 1 / 30) {
  const api = createThunder(new THREE.Scene(), { seed });
  const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 20000);
  cam.position.set(0, 24, 0); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  const times = [];
  let prev = 0, maxF = 0;
  const frames = Math.round(seconds / dt);
  for (let i = 0; i < frames; i++) {
    const tt = (i + 1) * dt;
    api.update(dt, tt, cam, stateFor(tt));
    if (api.counts.strikes > prev) { prev = api.counts.strikes; times.push(+tt.toFixed(3)); }
    if (api.flash > maxF) maxF = api.flash;
  }
  const diffs = [];
  for (let i = 1; i < times.length; i++) diffs.push(+(times[i] - times[i - 1]).toFixed(3));
  api.dispose();
  return { strikes: times.length, first: times[0] ?? null, intervals: diffs, maxFlash: +maxF.toFixed(4) };
}
{
  const clear = schedule(4242, 600, () => ({ nightF: 1, duskF: 0, stormF: 0, dayF: 0 }));
  const storm = schedule(4242, 300, () => ({ nightF: 1, duskF: 0, stormF: 1, dayF: 0 }));
  const day = schedule(777, 120, () => ({ nightF: 0, duskF: 1, stormF: 1, dayF: 0 }));
  const edge = schedule(777, 120, () => ({ nightF: 0.3, duskF: 0, stormF: 1, dayF: 0 }));
  out.schedule = {
    clear_600s: {
      strikes: clear.strikes, first_s: clear.first,
      minInterval_s: Math.min(...clear.intervals), maxInterval_s: Math.max(...clear.intervals),
      meanInterval_s: +(clear.intervals.reduce((a, b) => a + b, 0) / clear.intervals.length).toFixed(3),
    },
    storm_300s: {
      strikes: storm.strikes, first_s: storm.first,
      minInterval_s: Math.min(...storm.intervals), maxInterval_s: Math.max(...storm.intervals),
      meanInterval_s: +(storm.intervals.reduce((a, b) => a + b, 0) / storm.intervals.length).toFixed(3),
    },
    day_dusk_only_120s: { strikes: day.strikes, maxFlash: day.maxFlash },
    nightF_0_30_120s: { strikes: edge.strikes, maxFlash: edge.maxFlash },
  };
}

// ── 4. budgets / config / counts snapshot ──────────────────────────────────
{
  const api = createThunder(new THREE.Scene(), { seed: 20260925 });
  out.budget = {
    draws: api.counts.draws,
    maxDraws: api.counts.maxDraws,
    maxTris: api.counts.maxTris,
    maxBoltTris: api.counts.maxBoltTris,
    glowTris: api.counts.glowTris,
    maxVerts: api.counts.maxVerts,
    buffers: {
      position: 330 * 3, aTangent: 330 * 3, aSide: 330, aParam: 330 * 4, index: 960,
    },
    textures: 0,
    config: api.config,
  };
  for (let i = 0; i < 120; i++) api.update(1 / 60, i / 60, null, { nightF: 1, stormF: 0 });
  out.countsAtRest = JSON.parse(JSON.stringify(api.counts));
  api.dispose();
}

console.log(JSON.stringify(out, null, 1));
