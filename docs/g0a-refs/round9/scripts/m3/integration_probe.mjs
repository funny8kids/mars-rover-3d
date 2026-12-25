// m3 — integration probe: wire out/thunder_lightning.js to the actual R9 sky v3 deliverable
// (m6 out/sky.js when present) and to a stub Environment-like env, then walk one strike.
// Run:  .scratch/node/bin/node .ultramath/smy2mscs2/m3/scripts/integration_probe.mjs > audits/integration_probe.json

import * as THREE from 'three';
import { createThunder } from '../out/thunder_lightning.js';

const out = { probe: 'm3 thunder x m6 sky v3 (optional) + env.flash stub', ok: false };
try {
  const { createSky } = await import('../../m6/out/sky.js');
  const scene = new THREE.Scene();
  const sky = createSky(scene);
  out.skyUniforms = Object.keys(sky.mat.uniforms).sort();
  out.hasUFlash = !!(sky.mat.uniforms && sky.mat.uniforms.uFlash);
  const env = { flash: 0 };
  const th = createThunder(scene, { seed: 7, sky, env });
  const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 20000);
  cam.position.set(0, 24, 0);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
  th.update(1 / 60, 0, cam, st);
  th.trigger();
  let maxFlash = 0, wired = true, glowSeen = false, maxActiveDraws = 0;
  for (let i = 1; i <= 100; i++) {
    th.update(1 / 120, i / 120, cam, st);
    if (sky.mat.uniforms.uFlash.value !== th.flash) wired = false;
    if (env.flash !== th.flash) wired = false;
    if (th.flash > maxFlash) maxFlash = th.flash;
    if (th.group.children[1].visible) glowSeen = true;
    if (th.counts.activeDraws > maxActiveDraws) maxActiveDraws = th.counts.activeDraws;
  }
  const idle = { skyFlash: sky.mat.uniforms.uFlash.value, envFlash: env.flash, activeDraws: th.counts.activeDraws };
  th.dispose();
  out.result = {
    skyFlashWired: wired,
    maxFlash: +maxFlash.toFixed(4),
    fallbackGlowVisibleWithSky: glowSeen,
    maxActiveDraws,
    idleAfterFlash: idle,
    afterDispose: { skyFlash: sky.mat.uniforms.uFlash.value, envFlash: env.flash },
    counts: { draws: th.counts.draws, maxTris: th.counts.maxTris, ribbons: th.counts.ribbons },
  };
  out.ok = wired && !glowSeen && maxActiveDraws === 1 && maxFlash > 0.6
    && idle.skyFlash === 0 && idle.envFlash === 0
    && out.result.afterDispose.skyFlash === 0 && out.result.afterDispose.envFlash === 0;
} catch (e) {
  out.error = String((e && e.message) || e);
  out.ok = false;
}
console.log(JSON.stringify(out, null, 1));
process.exit(out.ok ? 0 : 1);
