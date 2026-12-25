// show_wave_probe.mjs — evaluate the round-9 beacon "synchronised wave" formula (BEACON_VS)
// over the real beacon seats of out/neon_life.js at several show times/phases and write
// audits/show_wave.json. Read-only probe; deterministic.
import * as THREE from 'three';
import { writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createNeonLife, SHADERS } from '../out/neon_life.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = resolve(HERE, '../audits/show_wave.json');
let fails = 0;
const ok = (cond, msg) => { if (!cond) { console.log('FAIL', msg); fails++; } };

const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const life = createNeonLife(scene, { density: 0.8, pixelRatio: 1 });
life.update(1 / 60, 1.0, cam, { nightF: 1, duskF: 0, stormF: 0 });
const beacons = life.group.children[1];
const pos = beacons.geometry.getAttribute('position');
const nB = pos.count;

// formula constants parsed from the shipped BEACON_VS source (not hand-typed)
const vs = SHADERS.BEACON_VS;
const mAz = /atan\(position\.z, position\.x \+ ([0-9eE\.\-]+)\)/.exec(vs);
const mWave = /sin\(az \* ([0-9\.]+) - uTime \* ([0-9\.]+) \+ uShowPhase \* ([0-9\.]+)\)/.exec(vs);
const mPow = /pow\(wave, ([0-9\.]+)\)/.exec(vs);
ok(!!mAz && !!mWave && !!mPow, 'wave formula parsed from BEACON_VS');
const AZ_EPS = +mAz[1], K_AZ = +mWave[1], OMEGA = +mWave[2], PH_K = +mWave[3], W_POW = +mPow[1];
console.log('parsed', JSON.stringify({ AZ_EPS, K_AZ, OMEGA, PH_K, W_POW }));

const az = new Float64Array(nB);
for (let i = 0; i < nB; i++) az[i] = Math.atan2(pos.getZ(i), pos.getX(i) + AZ_EPS);
const waveAt = (i, t, phase) => 0.5 + 0.5 * Math.sin(az[i] * K_AZ - t * OMEGA + phase * PH_K);
const syncAt = (i, t, phase) => Math.pow(waveAt(i, t, phase), W_POW);

const period = 2 * Math.PI / OMEGA;
let periodErr = 0, phaseErr = 0;
for (let i = 0; i < nB; i++) {
  periodErr = Math.max(periodErr, Math.abs(waveAt(i, 1.23, 0.3) - waveAt(i, 1.23 + period, 0.3)));
  phaseErr = Math.max(phaseErr, Math.abs(waveAt(i, 2.0, 0.25) - waveAt(i, 2.0 - period / 4, 0)));
}
ok(periodErr < 1e-12, `wave period ${period.toFixed(4)} s repeats (err ${periodErr})`);
ok(phaseErr < 1e-7, `phase 0.25 == time shift -P/4 (err ${phaseErr}, PH_K is 7-digit 2pi)`);

const samples = [];
for (const t of [0, 0.3, 0.6545, 1.0, 1.309, 1.6, 1.9635, 2.4]) {
  for (const phase of [0, 0.25]) {
    let mn = 1, mx = 0, sum = 0, hi = 0, mid = 0;
    for (let i = 0; i < nB; i++) {
      const s = syncAt(i, t, phase);
      mn = Math.min(mn, s); mx = Math.max(mx, s); sum += s;
      if (s > 0.5) hi++;
      if (s > 0.2) mid++;
    }
    samples.push({
      t, phase, beacons: nB,
      syncMin: +mn.toFixed(4), syncMax: +mx.toFixed(4), syncMean: +(sum / nB).toFixed(4),
      fracSyncGt0_5: +(hi / nB).toFixed(3), fracSyncGt0_2: +(mid / nB).toFixed(3),
    });
  }
}
// every sample must light a substantial share of the ring and never go fully dark
for (const s of samples) {
  ok(s.syncMax >= 0.95, `t=${s.t} p=${s.phase}: wave peak ${s.syncMax} < 0.95`);
  ok(s.syncMean >= 0.15 && s.syncMean <= 0.45, `t=${s.t} p=${s.phase}: mean sync ${s.syncMean} out of 0.15..0.45`);
  ok(s.fracSyncGt0_2 >= 0.2, `t=${s.t} p=${s.phase}: only ${s.fracSyncGt0_2} of beacons have sync>0.2`);
  ok(s.fracSyncGt0_5 >= 0.1, `t=${s.t} p=${s.phase}: only ${s.fracSyncGt0_5} of beacons have sync>0.5`);
}
// R9 shader constants: at uShow=1 a fully blinking beacon reaches 1.45 + 0.18 + 0.95 = 2.58x,
// a dark-phase beacon still gets 1.45 + 0.18 = 1.63x its own base blink.
const boostFloor = 1.45 + 0.18, boostPeak = 1.45 + 0.18 + 0.95;
const out = {
  audit: 'neon_life_v3_beacon_wave',
  beacons: nB,
  formula: { az: `atan(z, x + ${AZ_EPS})`, kAz: K_AZ, omega: OMEGA, phaseK: PH_K, pow: W_POW },
  period_s: +period.toFixed(4),
  periodErr, phaseErr,
  boost_vs_base_uShow1: { floor: boostFloor, peak: boostPeak },
  samples,
  verdict: fails === 0 ? 'PASS' : 'FAIL',
};
writeFileSync(OUT, JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({ audit: out.audit, beacons: nB, period_s: out.period_s, verdict: out.verdict, sample0: samples[0] }));
life.dispose();
process.exit(fails ? 1 : 0);
