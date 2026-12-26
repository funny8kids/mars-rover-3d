// Bit-parity probe: R10 v2 (repo src) vs R11 v3 (out) at R10 defaults over 240 frames.
import * as THREE from 'three';
import { createWetGround as createV2 } from '../../../../src/fx/wet_ground.js';
import { createWetGround as createV3 } from '../out/wet_ground.js';
const ground = (x, z) => 2.2*Math.sin(x*0.031+0.4) + 1.5*Math.cos(z*0.043-0.2);
function mk(create) {
  const sc = new THREE.Scene();
  const cam = new THREE.PerspectiveCamera(55, 16/9, 0.1, 5000);
  cam.position.set(12, 7, -18); cam.updateMatrixWorld();
  const w = create(sc, { groundAt: ground, pixelRatio: 1.5, tune: { wetness: 0.40, refl: 1.25, ripple: 0.40 } });
  return { w, cam };
}
const A = mk(createV2), B = mk(createV3);
const OLD_U = ['uTime','uLevel','uNight','uDusk','uStorm','uDay','uWetness','uRefl','uRipple','uGain','uSpread','uSegment','uGlint','uShow','uShowPhase','uShowTint','uCamPos','uSeed','uSkyCol','uDuskCol','uLightA','uLightC'];
const OLD_C = ['grid','verts','tris','draws','activeDraws','maxDraws','maxTris','radius','lights','ripples','sparkles','resamples','pixelRatio','level','refl','ripple','wet','visible','spread','segment','glint','show','showPhase'];
let diffs = [], n = 0;
for (let f = 0; f < 240; f++) {
  const t = (f + 1) / 60;
  const st = { nightF: f < 120 ? 1 : Math.max(0, 1 - (f - 120) / 90), duskF: f > 150 ? 0.6 : 0, stormF: f > 60 ? 0.5 : 0, dayF: f > 220 ? 0.4 : 0 };
  const cx = 10 + 36 * Math.sin(f * 0.085), cz = 5 + 28 * Math.cos(f * 0.062);
  for (const X of [A, B]) X.cam.position.set(cx, 7.5, cz);
  if (f % 20 === 0) { const lv = (f % 60 === 0) ? 0.0 : 0.85; const prog = (f / 20) % 3; for (const X of [A, B]) X.w.setShow(lv, f * 0.011, prog); }
  for (const X of [A, B]) X.w.update(1 / 60, t, X.cam, st);
  n++;
  for (const k of OLD_U) {
    const va = A.w.uniforms[k].value, vb = B.w.uniforms[k].value;
    const cmp = (x, y) => (typeof x === 'number') ? (Object.is(x, y) || (Number.isNaN(x) && Number.isNaN(y))) : (x.toArray ? x.toArray().every((v, i) => Object.is(v, y.toArray()[i])) : (Array.isArray(x) ? x.every((v, i) => v.toArray ? v.toArray().every((q, j) => Object.is(q, y[i].toArray()[j])) : Object.is(v, y[i])) : true));
    if (!cmp(va, vb)) diffs.push(`f${f} ${k} ${JSON.stringify(va)?.slice(0,60)} vs ${JSON.stringify(vb)?.slice(0,60)}`);
  }
  for (const k of OLD_C) if (!Object.is(A.w.counts[k], B.w.counts[k])) diffs.push(`f${f} counts.${k} ${A.w.counts[k]} vs ${B.w.counts[k]}`);
}
const neutral = B.w.uniforms.uRingGain.value === 1 && B.w.uniforms.uShowRefl.value === 1 && B.w.uniforms.uFireworkGain.value === 1 && B.w.uniforms.uBurst.value === 0;
console.log('frames', n, 'diffs', diffs.length, diffs.slice(0, 12).join('\n'));
console.log('new uniforms neutral at defaults:', neutral);
A.w.dispose(); B.w.dispose();
process.exit(diffs.length === 0 && neutral ? 0 : 1);
