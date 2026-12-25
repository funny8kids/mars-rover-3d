// m3 — integration probe: wire out/thunder_lightning.js to the R9/R10 sky (src/world/sky.js
// createSky) + an Environment-like env stub, walk a near strike from the photo camera, and
// statically verify the storm-wall draw order that lets the additive lightning read over dust.
// Run:  .scratch/node/bin/node .ultramath/smy30sq63/m3/scripts/integration_probe.mjs > audits/integration_probe.json

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { createThunder } from '../out/thunder_lightning.js';
import { createSky } from '../../../../src/world/sky.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../../../..');
const out = { probe: 'm3 thunder v2 x src/world/sky.js + env.flash stub + storm draw-order', ok: false };
try {
  const scene = new THREE.Scene();
  const sky = createSky(scene);
  out.skyUniformKeys = Object.keys(sky.mat.uniforms).sort();
  out.hasUFlash = !!(sky.mat.uniforms && sky.mat.uniforms.uFlash);
  const env = { flash: 0 };
  const th = createThunder(scene, { seed: 7, sky, env });
  const cam = new THREE.PerspectiveCamera(55.05, 16 / 9, 0.4, 9000);
  cam.position.set(-18.193, 3.296, -33.6);
  cam.lookAt(-26, 1.851, -33.6);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
  th.update(1 / 60, 0, cam, st);
  th.trigger(1, 'near');
  let maxFlash = 0, maxPulse = 0, wired = true, glowSeen = false, boltSeen = false, sheetSeen = false;
  let maxActiveDraws = 0, maxTris = 0, maxBoltInFrame = 0;
  for (let i = 1; i <= 110; i++) {
    th.update(1 / 120, i / 120, cam, st);
    if (sky.mat.uniforms.uFlash.value !== th.flash) wired = false;
    if (env.flash !== th.flash) wired = false;
    if (th.uniforms.bolt.uFlash.value !== th.flash) wired = false;
    if (th.flash > maxFlash) maxFlash = th.flash;
    if (th.counts.sheetPulse > maxPulse) maxPulse = th.counts.sheetPulse;
    if (th.group.children[2].visible) glowSeen = true;
    if (th.group.children[0].visible) boltSeen = true;
    if (th.group.children[1].visible) sheetSeen = true;
    if (th.counts.activeDraws > maxActiveDraws) maxActiveDraws = th.counts.activeDraws;
    if (th.counts.tris > maxTris) maxTris = th.counts.tris;
  }
  const idle = { skyFlash: sky.mat.uniforms.uFlash.value, envFlash: env.flash, activeDraws: th.counts.activeDraws,
    sheetVisible: th.group.children[1].visible, boltVisible: th.group.children[0].visible };
  const objs = th.group.children.map((m) => ({ name: m.name, renderOrder: m.renderOrder,
    depthWrite: m.material.depthWrite, depthTest: m.material.depthTest, transparent: m.material.transparent,
    blending: m.material.blending === THREE.AdditiveBlending ? 'additive' : String(m.material.blending) }));
  const counts = { draws: th.counts.draws, maxDraws: th.counts.maxDraws, maxTris: th.counts.maxTris,
    sheetTris: th.counts.sheetTris, lastRadius: +th.counts.lastRadius.toFixed(1),
    boltTopY: +th.counts.boltTopY.toFixed(1), boltBottomY: +th.counts.boltBottomY.toFixed(1) };
  th.dispose();
  const afterDispose = { skyFlash: sky.mat.uniforms.uFlash.value, envFlash: env.flash };

  // storm wall draw-order check (src/world/storm.js): renderOrder 4 + depthWrite false →
  // additive sheet (18) / bolt (20) draw after it and depthTest passes.
  const stormSrc = fs.readFileSync(path.join(ROOT, 'src/world/storm.js'), 'utf8');
  const skySrc = fs.readFileSync(path.join(ROOT, 'src/world/sky.js'), 'utf8');
  const wallOrder = /mesh\.renderOrder\s*=\s*4\b/.test(stormSrc);
  const wallNoDepthWrite = /transparent:\s*true,\s*depthWrite:\s*false/.test(stormSrc);
  const skyOpaque = !/transparent:\s*true/.test(skySrc.slice(skySrc.indexOf('const mat = new THREE.ShaderMaterial')));
  const orderOk = wallOrder && wallNoDepthWrite && objs[1].renderOrder > 4 && objs[0].renderOrder > 4
    && objs[1].depthWrite === false && objs[0].depthWrite === false && objs[1].depthTest === true;

  out.result = {
    skyFlashWired: wired, maxFlash: +maxFlash.toFixed(4), maxPulse: +maxPulse.toFixed(4),
    fallbackGlowVisibleWithSky: glowSeen, boltSeen, sheetSeen,
    maxActiveDraws, maxTris, idleAfterFlash: idle, afterDispose, counts,
    objects: objs,
    stormOrder: { wallOrder, wallNoDepthWrite, skyOpaque, lightningInFrontOfWall: orderOk },
  };
  out.ok = wired && !glowSeen && boltSeen && sheetSeen && maxActiveDraws === 2 && maxTris <= 1664
    && maxFlash > 0.6 && maxPulse > 0.6 && idle.skyFlash === 0 && idle.envFlash === 0
    && idle.activeDraws === 0 && afterDispose.skyFlash === 0 && afterDispose.envFlash === 0 && orderOk;
  // optional: m6 Round-10 sky v4 deliverable (out/sky.js) — must still expose uFlash
  try {
    const m6sky = await import('../../m6/out/sky.js');
    const sc2 = new THREE.Scene();
    const sky4 = m6sky.createSky(sc2);
    const env2 = { flash: 0 };
    const th2 = createThunder(sc2, { seed: 7, sky: sky4, env: env2 });
    const cam2 = new THREE.PerspectiveCamera(55.05, 16 / 9, 0.4, 9000);
    cam2.position.set(-18.193, 3.296, -33.6); cam2.lookAt(-26, 1.851, -33.6);
    cam2.updateMatrixWorld(true); cam2.updateProjectionMatrix();
    const st2 = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
    th2.update(1 / 60, 0, cam2, st2); th2.trigger(1);
    let wired4 = true, maxD4 = 0, mx4 = 0;
    for (let i = 1; i <= 100; i++) {
      th2.update(1 / 120, i / 120, cam2, st2);
      if (sky4.mat.uniforms.uFlash.value !== th2.flash || env2.flash !== th2.flash) wired4 = false;
      maxD4 = Math.max(maxD4, th2.counts.activeDraws);
      mx4 = Math.max(mx4, th2.flash);
    }
    out.m6SkyV4 = { ok: wired4 && maxD4 === 2 && mx4 > 0.6, uniforms: Object.keys(sky4.mat.uniforms).length,
      wired: wired4, maxActiveDraws: maxD4, maxFlash: +mx4.toFixed(4) };
    th2.dispose();
  } catch (e) {
    out.m6SkyV4 = { skipped: String((e && e.message) || e).slice(0, 120) };
  }
} catch (e) {
  out.error = String((e && e.stack) || e);
  out.ok = false;
}
console.log(JSON.stringify(out, null, 1));
process.exit(out.ok ? 0 : 1);
