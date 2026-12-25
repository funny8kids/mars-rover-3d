// m3 — reproducible evidence probe for out/thunder_lightning.js (Round 10 v2).
// Run:  .scratch/node/bin/node .ultramath/smy30sq63/m3/scripts/probe.mjs > .ultramath/smy30sq63/m3/audits/probe_summary.json
// Deterministic (fixed seeds, fixed dt); no WebGL needed.

import * as THREE from 'three';
import { createThunder } from '../out/thunder_lightning.js';

const out = { module: 'thunder_lightning.js', round: 10, three: THREE.REVISION, deterministic: true };
const ST = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };

function photoCamera() {
  const cam = new THREE.PerspectiveCamera(55.05, 16 / 9, 0.4, 9000);
  cam.position.set(-18.193, 3.296, -33.6);
  cam.lookAt(-26, 1.851, -33.6);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  return cam;
}
function chaseCamera(fov = 56) {
  const cam = new THREE.PerspectiveCamera(fov, 16 / 9, 0.4, 9000);
  cam.position.set(0, 5.2, 12.93);
  cam.lookAt(0, 5.2 - 2.67, 0);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  return cam;
}
function frameAngles(cam) {
  const e = cam.matrixWorld.elements;
  const fl = Math.hypot(e[8], e[9], e[10]);
  const pitch = Math.asin(-e[9] / fl);
  const vfov = 2 * Math.atan(1 / cam.projectionMatrix.elements[5]);
  return { pitchDeg: +(pitch * 57.29578).toFixed(2), vfovDeg: +(vfov * 57.29578).toFixed(2),
    topDeg: +((pitch + vfov / 2) * 57.29578).toFixed(2), bottomDeg: +((pitch - vfov / 2) * 57.29578).toFixed(2) };
}
const _p = new THREE.Vector3();
function dirToNdc(cam, az, elev, r) {
  const ce = Math.cos(elev);
  _p.set(cam.position.x + Math.cos(az) * ce * r, cam.position.y + Math.sin(elev) * r,
    cam.position.z + Math.sin(az) * ce * r);
  _p.project(cam);
  return _p.clone();
}
function bandVisible(cam, u) {
  let inside = 0, total = 0;
  for (let j = 0; j < 5; j++) for (let i = 0; i < 11; i++) {
    const az = u.uBearing.value + ((i / 10) * 2 - 1) * u.uAzHalf.value;
    const el = u.uElevLo.value + (j / 4) * (u.uElevHi.value - u.uElevLo.value);
    const n = dirToNdc(cam, az, el, u.uRadius.value);
    total++;
    if (n.x >= -1 && n.x <= 1 && n.y >= -1 && n.y <= 1) inside++;
  }
  return inside / total;
}
function boltInFrame(cam, api) {
  const geo = api.group.children[0].geometry;
  const pos = geo.attributes.position.array;
  const nV = api.counts.verts;
  let inside = 0, total = 0;
  for (let k = 0; k < nV; k += 2) {
    _p.set(pos[k * 3], pos[k * 3 + 1], pos[k * 3 + 2]).project(cam);
    total++;
    if (_p.x >= -1 && _p.x <= 1 && _p.y >= -1 && _p.y <= 1 && _p.z <= 1) inside++;
  }
  return inside / Math.max(1, total);
}

out.cameras = { photo: frameAngles(photoCamera()), chase56: frameAngles(chaseCamera(56)), chase66: frameAngles(chaseCamera(66)) };

// ── 1. bolt geometry over 10 seeds × 5 strikes per kind ────────────────────
function geomStats(kind, cam) {
  let ribbonsMin = 99, ribbonsMax = 0, trisMin = 1e9, trisMax = 0, vertsMax = 0;
  let rMin = 1e9, rMax = 0, topMin = 1e9, topMax = 0, botMin = 1e9, botMax = -1e9;
  let yMinV = 1e9, yMaxV = -1e9, inFrameSum = 0, inFrameMin = 1, n = 0, failures = 0;
  const ribbonHisto = {};
  for (let seed = 1; seed <= 10; seed++) {
    const api = createThunder(new THREE.Scene(), { seed, auto: false });
    api.update(1 / 60, 0, cam, ST);
    for (let s = 0; s < 5; s++) {
      api.trigger(1, kind);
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
      const pos = api.group.children[0].geometry.attributes.position.array;
      for (let k = 0; k < c.verts; k++) {
        const y = pos[k * 3 + 1];
        if (y < yMinV) yMinV = y;
        if (y > yMaxV) yMaxV = y;
      }
      const f = boltInFrame(cam, api);
      inFrameSum += f; inFrameMin = Math.min(inFrameMin, f); n++;
    }
    api.dispose();
  }
  return {
    strikes: n, ribbonHistogram: ribbonHisto, ribbons: [ribbonsMin, ribbonsMax],
    boltTris: [trisMin, trisMax], maxVerts: vertsMax,
    radius_m: [+rMin.toFixed(1), +rMax.toFixed(1)],
    topY_m: [+topMin.toFixed(1), +topMax.toFixed(1)],
    bottomY_m: [+botMin.toFixed(1), +botMax.toFixed(1)],
    vertexYRange_m: [+yMinV.toFixed(1), +yMaxV.toFixed(1)],
    inFrameMeanPct: +(inFrameSum / n * 100).toFixed(1),
    inFrameMinPct: +(inFrameMin * 100).toFixed(1),
    failures,
  };
}
out.nearBolt_photo = geomStats('near', photoCamera());
out.nearBolt_chase56 = geomStats('near', chaseCamera(56));
out.farBolt_photo = geomStats('far', photoCamera());
out.farBolt_chase56 = geomStats('far', chaseCamera(56));

// ── 2. sheet placement over 10 seeds × 5 strikes (photo + chase) ────────────
function sheetStats(cam) {
  let rMin = 1e9, rMax = 0, azMin = 9, azMax = 0, loMin = 9, loMax = -9, hiMin = 9, hiMax = -9;
  let visSum = 0, visMin = 1, n = 0;
  const rowsHi = [], rowsLo = [];
  const fa = frameAngles(cam);
  for (let seed = 1; seed <= 10; seed++) {
    const api = createThunder(new THREE.Scene(), { seed, auto: false });
    api.update(1 / 60, 0, cam, ST);
    for (let s = 0; s < 5; s++) {
      api.trigger(1, 'sheet');
      const u = api.uniforms.sheet;
      rMin = Math.min(rMin, u.uRadius.value); rMax = Math.max(rMax, u.uRadius.value);
      azMin = Math.min(azMin, u.uAzHalf.value); azMax = Math.max(azMax, u.uAzHalf.value);
      loMin = Math.min(loMin, u.uElevLo.value); loMax = Math.max(loMax, u.uElevLo.value);
      hiMin = Math.min(hiMin, u.uElevHi.value); hiMax = Math.max(hiMax, u.uElevHi.value);
      const nTop = dirToNdc(cam, u.uBearing.value, u.uElevHi.value, u.uRadius.value);
      const nBot = dirToNdc(cam, u.uBearing.value, u.uElevLo.value, u.uRadius.value);
      rowsHi.push((1 - nTop.y) * 360); rowsLo.push((1 - nBot.y) * 360);
      visSum += bandVisible(cam, u); visMin = Math.min(visMin, bandVisible(cam, u)); n++;
    }
    api.dispose();
  }
  const d = (x) => +(x * 57.29578).toFixed(2);
  return {
    strikes: n,
    radius_m: [+rMin.toFixed(0), +rMax.toFixed(0)],
    azHalf_deg: [d(azMin), d(azMax)],
    elevLo_deg: [d(loMin), d(loMax)],
    elevHi_deg: [d(hiMin), d(hiMax)],
    frameTop_deg: fa.topDeg,
    centreRow_hi: [+Math.min(...rowsHi).toFixed(0), +Math.max(...rowsHi).toFixed(0)],
    centreRow_lo: [+Math.min(...rowsLo).toFixed(0), +Math.max(...rowsLo).toFixed(0)],
    visibleAreaMeanPct: +(visSum / n * 100).toFixed(1),
    visibleAreaMinPct: +(visMin * 100).toFixed(1),
  };
}
out.sheet_photo = sheetStats(photoCamera());
out.sheet_chase56 = sheetStats(chaseCamera(56));
out.sheet_chase66 = sheetStats(chaseCamera(66));

// ── 3. envelope timeline (240 Hz sampling after trigger) ────────────────────
{
  const cam = photoCamera();
  const api = createThunder(new THREE.Scene(), { seed: 7 });
  api.update(1 / 240, 0, cam, ST);
  api.trigger(1, 'near');
  const dt = 1 / 240;
  let mainPeak = 0, secPeak = 0, f012 = 0, f018 = 0, f025 = 0, f050 = 0, lastNonZero = 0, maxSeen = 0;
  let pMainPeak = 0, pLast = 0, pMax = 0, secAt = 0;
  let pAt = { 0.02: 0, 0.06: 0, 0.10: 0, 0.15: 0, 0.17: 0, 0.22: 0, 0.30: 0, 0.40: 0, 0.50: 0, 0.60: 0, 0.70: 0 };
  const pKeys = Object.keys(pAt).map(Number);
  for (let i = 1; i <= 240 * 1.0; i++) {
    const tt = i * dt;
    api.update(dt, tt, cam, ST);
    const f = api.flash, p = api.counts.sheetPulse;
    if (f > maxSeen) maxSeen = f;
    if (p > pMax) pMax = p;
    if (tt <= 0.1 && f > mainPeak) mainPeak = f;
    if (tt <= 0.1 && p > pMainPeak) pMainPeak = p;
    if (tt >= 0.17 && tt <= 0.4 && f > secPeak) { secPeak = f; secAt = tt; }
    if (Math.abs(tt - 0.12) < dt * 0.51) f012 = f;
    if (Math.abs(tt - 0.18) < dt * 0.51) f018 = f;
    if (Math.abs(tt - 0.25) < dt * 0.51) f025 = f;
    if (Math.abs(tt - 0.50) < dt * 0.51) f050 = f;
    if (f > 0) lastNonZero = tt;
    if (p > 0) pLast = tt;
    for (const k of pKeys) if (Math.abs(tt - k) < dt * 0.51) pAt[k] = +p.toFixed(4);
  }
  out.envelope = {
    flash: {
      mainPeak: +mainPeak.toFixed(4), f_at_0_12s: +f012.toFixed(4), secondPeak: +secPeak.toFixed(4),
      secondPeakAt_s: +secAt.toFixed(4), f_at_0_18s: +f018.toFixed(4), f_at_0_25s: +f025.toFixed(4),
      f_at_0_50s: +f050.toFixed(4), lastNonZero_s: +lastNonZero.toFixed(4), maxSeen: +maxSeen.toFixed(4),
    },
    sheet: {
      mainPeak: +pMainPeak.toFixed(4), maxSeen: +pMax.toFixed(4), lastNonZero_s: +pLast.toFixed(4),
      samples: pAt,
    },
  };
  api.dispose();
}

// ── 4. schedule: clear 600 s / storm 300 s + kind mix ───────────────────────
function sched(seed, seconds, stormF, dt = 1 / 30) {
  const api = createThunder(new THREE.Scene(), { seed });
  const cam = photoCamera();
  const times = [];
  let prev = 0, maxF = 0, maxP = 0, bad = 0;
  const frames = Math.round(seconds / dt);
  for (let i = 0; i < frames; i++) {
    const tt = (i + 1) * dt;
    api.update(dt, tt, i % 5 === 0 ? cam : null, { nightF: 1, duskF: 0, stormF, dayF: 0 });
    if (api.counts.strikes > prev) { prev = api.counts.strikes; times.push(tt); }
    if (!(api.flash >= 0 && api.flash <= 1) || !(api.counts.sheetPulse >= 0 && api.counts.sheetPulse <= 1)) bad++;
    maxF = Math.max(maxF, api.flash); maxP = Math.max(maxP, api.counts.sheetPulse);
  }
  const intervals = [];
  for (let i = 1; i < times.length; i++) intervals.push(+(times[i] - times[i - 1]).toFixed(2));
  const c = api.counts;
  const res = {
    seconds, strikes: c.strikes, firstAt_s: +times[0]?.toFixed(2), intervalMin_s: Math.min(...intervals),
    intervalMax_s: Math.max(...intervals), meanInterval_s: +(intervals.reduce((a, b) => a + b, 0) / Math.max(1, intervals.length)).toFixed(2),
    kinds: { sheet: c.sheetStrikes, near: c.nearStrikes, far: c.farStrikes },
    maxFlash: +maxF.toFixed(4), maxSheetPulse: +maxP.toFixed(4), badFrames: bad,
  };
  api.dispose();
  return res;
}
out.schedule = {
  clear600: sched(4242, 600, 0),
  storm300: sched(4242, 300, 1),
};

// ── 5. day gating (nightF 0 / 0.2 / 0.3) ────────────────────────────────────
function gate(seed, nightF, seconds, stormF, dt = 1 / 30) {
  const api = createThunder(new THREE.Scene(), { seed });
  const cam = photoCamera();
  let maxF = 0, maxP = 0, draws = 0;
  const frames = Math.round(seconds / dt);
  for (let i = 0; i < frames; i++) {
    api.update(dt, (i + 1) * dt, i % 5 === 0 ? cam : null, { nightF, duskF: 1 - nightF, stormF, dayF: 0 });
    maxF = Math.max(maxF, api.flash); maxP = Math.max(maxP, api.counts.sheetPulse);
    draws = Math.max(draws, api.counts.activeDraws);
  }
  const res = { nightF, strikes: api.counts.strikes, maxFlash: +maxF.toFixed(4), maxSheetPulse: +maxP.toFixed(4), maxActiveDraws: draws };
  api.dispose();
  return res;
}
out.nightGate = [gate(777, 0, 90, 1), gate(777, 0.2, 60, 1), gate(777, 0.3, 60, 1)];

// ── 6. explicit trigger mix: 500 triggers → per-kind uniform stats ──────────
{
  const cam = photoCamera();
  const api = createThunder(new THREE.Scene(), { seed: 12345 });
  api.update(1 / 60, 0, cam, ST);
  const res = { sheet: 0, near: 0, far: 0, bad: 0 };
  for (let k = 0; k < 300; k++) {
    api.trigger(1, k % 3 === 0 ? 'sheet' : k % 3 === 1 ? 'near' : 'far');
    const c = api.counts;
    if (c.lastKind === 0) res.sheet++; else if (c.lastKind === 1) res.near++; else res.far++;
    if (c.tris > c.maxTris || c.activeDraws > c.maxDraws) res.bad++;
  }
  out.triggerKinds = res;
  api.dispose();
}

// ── 7. budget summary ───────────────────────────────────────────────────────
{
  const api = createThunder(new THREE.Scene(), {});
  out.budget = {
    draws: api.counts.draws, maxDraws: api.counts.maxDraws, maxTris: api.counts.maxTris,
    boltMaxTris: api.counts.maxBoltTris, sheetTris: api.counts.sheetTris, glowTris: api.counts.glowTris,
    sheetVerts: api.counts.sheetVerts, maxVertsBolt: api.counts.maxVerts,
  };
  api.dispose();
}

console.log(JSON.stringify(out, null, 1));
