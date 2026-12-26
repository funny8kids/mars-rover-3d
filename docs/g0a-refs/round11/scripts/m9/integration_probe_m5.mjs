// m9 integration probe #2 — real m5 night_show v3 + real m4 fireworks.js + wet_ground v3.
// Replays the main.js order: nightShow.update(dt, elapsed, st) → fireworks.update() → wetGround.update()
// for a triggered 28 s show of each programme A/B/C, and reports the wet-ground burst telemetry
// (m5 calls wetGround.setBurst(en, x, z, prog) at every scheduled detonation when present).
import * as THREE from 'three';
import fs from 'node:fs';
import { createWetGround } from '../out/wet_ground.js';

const paths = { nightShow: '../../m5/out/night_show.js', fireworks: '../../m4/out/fireworks.js' };
for (const p of Object.values(paths)) {
  if (!fs.existsSync(new URL(p, import.meta.url))) {
    console.log(JSON.stringify({ ok: false, reason: 'companion missing: ' + p }));
    process.exit(0);
  }
}
const { createNightShow } = await import(paths.nightShow);
const { createFireworks } = await import(paths.fireworks);

const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 5000);
cam.position.set(6, 6.5, 0); cam.updateMatrixWorld();
const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };

const sc = new THREE.Scene();
const fw = createFireworks(sc, { pixelRatio: 1 });
const scW = new THREE.Scene();
const wg = createWetGround(scW, { pixelRatio: 1, fireworks: fw, tune: { wetness: 0.40, refl: 1.25, ripple: 0.40, ringGain: 0.55, showRefl: 1.6 } });
const ns = createNightShow({ wetGround: wg, fireworks: fw });

const out = { ok: true, programs: {}, note: 'm5 night_show v3 + m4 fireworks + wet_ground v3 (Node, no WebGL)' };
const KEYS = ['A', 'B', 'C'];
for (let prog = 0; prog < 3; prog++) {
  // settle at night, then trigger the programme
  for (let i = 0; i < 10; i++) { ns.update(1 / 30, i / 30, st); fw.update(1 / 30, i / 30, cam, st); wg.update(1 / 30, i / 30, cam, st); }
  const nightT0 = wg.uniforms.uBurst.value;
  const trig = ns.trigger(KEYS[prog]);
  let burstMax = 0, burstFrames = 0, showFrames = 0, frames = 0, restAfter = 0, burstSum = 0;
  let anchorHits = 0, anchorMiss = 0;
  const t0 = 1.0;
  let elapsed = t0;
  for (let f = 0; f < 34 * 30; f++) {
    elapsed = t0 + f / 30;
    ns.update(1 / 30, elapsed, st);
    fw.update(1 / 30, elapsed, cam, st);
    wg.update(1 / 30, elapsed, cam, st);
    frames++;
    const active = ns.state.active;
    if (active) showFrames++;
    const b = wg.uniforms.uBurst.value;
    if (active) burstSum += b;
    if (b > burstMax) burstMax = b;
    if (b > 0.1) burstFrames++;
    if (b > 0.05) {
      const ax = wg.uniforms.uBurstDir.value.x, az = wg.uniforms.uBurstDir.value.y;
      const hit = fw.events.some(ev => ev.program === prog && Math.abs(ev.x - ax) < 0.01 && Math.abs(ev.z - az) < 0.01);
      if (hit) anchorHits++; else anchorMiss++;
    }
    if (!active && f > 34 * 30 - 60) restAfter = Math.max(restAfter, b);
  }
  out.programs[KEYS[prog]] = {
    trigger: trig, frames, showFrames, nightBurst0: nightT0, burstMax: +burstMax.toFixed(4),
    burstFrames, burstMean: +(burstSum / Math.max(1, showFrames)).toFixed(4), anchorHits, anchorMiss, restAfter: +restAfter.toFixed(4),
    fwBursts: fw.counts.burstsFired, nsFwBursts: ns.counts.fwBursts,
  };
  console.log(KEYS[prog], JSON.stringify(out.programs[KEYS[prog]]));
}
// setBurst-only path (wet_ground NOT bound to fireworks: m5's event calls alone drive it)
{
  const wgB = createWetGround(new THREE.Scene(), { pixelRatio: 1 });
  const nsB = createNightShow({ wetGround: wgB, fireworks: fw });
  nsB.update(1 / 30, 0.5, st);
  nsB.trigger('B');
  let bMax = 0, bFrames = 0, restB = 0;
  for (let f = 0; f < 34 * 30; f++) {
    const tt = 0.5 + f / 30;
    nsB.update(1 / 30, tt, st);
    fw.update(1 / 30, tt, cam, st);
    wgB.update(1 / 30, tt, cam, st);
    const b = wgB.uniforms.uBurst.value;
    if (b > bMax) bMax = b;
    if (b > 0.1) bFrames++;
    if (!nsB.state.active && f > 34 * 30 - 60) restB = Math.max(restB, b);
  }
  out.setBurstOnlyB = { burstMax: +bMax.toFixed(4), burstFrames: bFrames, restAfter: +restB.toFixed(4) };
  wgB.dispose(); nsB.dispose();
}
// no-fireworks default: wet ground in the same director stays exactly R10 (uBurst 0)
const wg2 = createWetGround(new THREE.Scene(), { pixelRatio: 1 });
const ns2 = createNightShow({ wetGround: wg2 });
ns2.update(1 / 30, 0.5, st);
ns2.trigger('A');
let maxDefaultBurst = 0, okDefault = true;
for (let f = 0; f < 10 * 30; f++) {
  ns2.update(1 / 30, 0.5 + f / 30, st);
  wg2.update(1 / 30, 0.5 + f / 30, cam, st);
  if (wg2.uniforms.uBurst.value > maxDefaultBurst) maxDefaultBurst = wg2.uniforms.uBurst.value;
  if (!Number.isFinite(wg2.uniforms.uShow.value)) okDefault = false;
}
out.defaultNoFireworks = { maxBurst: maxDefaultBurst, okDefault, show: wg2.uniforms.uShow.value };
out.pass = out.programs.A.burstMax > 0.3 && out.programs.B.burstMax > 0.3 && out.programs.C.burstMax > 0.3 &&
  out.programs.A.anchorMiss === 0 && out.programs.B.anchorMiss === 0 && out.programs.C.anchorMiss === 0 &&
  out.programs.A.restAfter < 0.02 && out.programs.B.restAfter < 0.02 && out.programs.C.restAfter < 0.02 &&
  out.setBurstOnlyB.burstMax > 0.3 && out.setBurstOnlyB.restAfter < 0.02 &&
  maxDefaultBurst === 0;
console.log(JSON.stringify(out));
fs.writeFileSync(new URL('../audits/integration_m5.json', import.meta.url), JSON.stringify(out, null, 1) + '\n');
fw.dispose(); wg.dispose(); wg2.dispose(); ns.dispose(); ns2.dispose();
process.exit(out.pass ? 0 : 1);
