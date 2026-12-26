// m11 (R11) — contract diff: out/thunder_lightning.js v3 vs src/fx/thunder_lightning.js (R10 v2).
// Checks: R10 return/counts/config/uniform/material keys are a strict subset of v3;
// legacy:true reproduces the R10 module bit-for-bit (envelopes, uniforms, buffers).
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { fileURLToPath } from 'node:url';
import { createThunder as createV3 } from '../out/thunder_lightning.js';
import { createThunder as createR10 } from '../../../../src/fx/thunder_lightning.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const sub = (a, b) => a.filter((k) => !b.includes(k));
function makeCam() {
  const cam = new THREE.PerspectiveCamera(55.05, 16 / 9, 0.4, 9000);
  cam.position.set(-18.193, 3.296, -33.6);
  cam.lookAt(-26, 1.851, -33.6);
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  return cam;
}
const ST = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
const STORM = { nightF: 1, duskF: 0, stormF: 1, dayF: 0 };
const out = { r10: 'src/fx/thunder_lightning.js (sha256 75a4d6d7...)', v3: 'out/thunder_lightning.js' };

const a = createR10(new THREE.Scene(), { auto: false });
const b = createV3(new THREE.Scene(), { auto: false });
const bl = createV3(new THREE.Scene(), { auto: false, legacy: true });
out.returnKeys = { r10: Object.keys(a).sort(), v3: Object.keys(b).sort(), missing: sub(Object.keys(a), Object.keys(b)), added: sub(Object.keys(b), Object.keys(a)) };
out.countsKeys = { r10: Object.keys(a.counts).length, v3: Object.keys(b.counts).length,
  missing: sub(Object.keys(a.counts), Object.keys(b.counts)), added: sub(Object.keys(b.counts), Object.keys(a.counts)),
  v3AllFinite: Object.values(b.counts).every((v) => typeof v === 'number' && Number.isFinite(v)) };
out.configKeys = { r10: Object.keys(a.config).length, v3: Object.keys(b.config).length,
  missing: sub(Object.keys(a.config), Object.keys(b.config)), added: sub(Object.keys(b.config), Object.keys(a.config)) };
out.materials = { r10: Object.keys(a.materials).sort(), v3: Object.keys(b.materials).sort() };
out.uniforms = {};
for (const k of Object.keys(a.uniforms)) {
  out.uniforms[k] = { r10: Object.keys(a.uniforms[k] || {}).sort(), v3: Object.keys(b.uniforms[k] || {}).sort(),
    missing: sub(Object.keys(a.uniforms[k] || {}), Object.keys(b.uniforms[k] || {})),
    added: sub(Object.keys(b.uniforms[k] || {}), Object.keys(a.uniforms[k] || {})) };
}
out.materialFlags = {};
for (const k of ['bolt', 'sheet', 'glow']) {
  const x = a.materials[k], y = b.materials[k];
  out.materialFlags[k] = {
    transparent: x.transparent === y.transparent, blending: x.blending === y.blending,
    depthWrite: x.depthWrite === y.depthWrite, depthTest: x.depthTest === y.depthTest,
    fog: x.fog === y.fog, side: x.side === y.side,
  };
}
out.tune = { v3Defaults: { ...b.tune }, legacyDefaults: { ...bl.tune }, v3Only: Object.keys(b.tune).filter((k) => !(k in a)) };

// ── legacy bit-equality trace (R10 module vs v3 legacy:true) ─────────────────
function trace(make, opts) {
  const api = make(new THREE.Scene(), opts);
  const cam = makeCam();
  const fl = [], pu = [], hit = [], on = [], boost = [], halo = [];
  const dt = 1 / 30;
  let t = 0;
  for (let i = 0; i < 900; i++) {
    t += dt;
    if (i === 30) api.trigger(1);
    if (i === 120) api.trigger(0.8, 'far');
    if (i === 200) api.trigger(1, 'sheet');
    if (i === 400) api.trigger(0.6, 'near');
    api.update(dt, t, i % 11 === 0 ? null : cam, (t > 12 && t < 20) ? STORM : ST);
    fl.push(api.flash); pu.push(api.counts.sheetPulse);
    on.push(api.counts.sheetOn);
    boost.push(api.uniforms.bolt.uBoost ? api.uniforms.bolt.uBoost.value : 1);
    halo.push(api.uniforms.bolt.uHalo ? api.uniforms.bolt.uHalo.value : 1);
    hit.push(api.uniforms.sheet.uHit ? api.uniforms.sheet.uHit.value : 0);
  }
  const g = api.group.children[0].geometry;
  const res = {
    fl, pu, on, boost, halo, hit,
    pos: Array.from(g.attributes.position.array), tan: Array.from(g.attributes.aTangent.array),
    side: Array.from(g.attributes.aSide.array), par: Array.from(g.attributes.aParam.array),
    idx: Array.from(g.index.array),
    su: [api.uniforms.sheet.uBearing.value, api.uniforms.sheet.uAzHalf.value, api.uniforms.sheet.uElevLo.value,
      api.uniforms.sheet.uElevHi.value, api.uniforms.sheet.uRadius.value, api.uniforms.sheet.uSeed.value,
      api.uniforms.sheet.uAmp.value],
    counts: { strikes: api.counts.strikes, lastRadius: api.counts.lastRadius, lastTopY: api.counts.lastTopY,
      lastBottomY: api.counts.lastBottomY, ribbons: api.counts.ribbons, boltTris: api.counts.boltTris,
      sheetRadius: api.counts.sheetRadius, nearStrikes: api.counts.nearStrikes, farStrikes: api.counts.farStrikes,
      sheetStrikes: api.counts.sheetStrikes, lastKind: api.counts.lastKind },
  };
  api.dispose();
  return res;
}
const eq = (x, y) => x.length === y.length && x.every((v, i) => v === y[i]);
const tr = trace(createR10, { seed: 20261011, auto: false });
const tl = trace(createV3, { seed: 20261011, auto: false, legacy: true });
out.legacyTrace = {
  frames: tr.fl.length,
  flash: eq(tr.fl, tl.fl), sheetPulse: eq(tr.pu, tl.pu), sheetOn: eq(tr.on, tl.on),
  uBoost: eq(tr.boost, tl.boost), uHalo: eq(tr.halo, tl.halo), sheetUHitZero: tl.hit.every((v) => v === 0),
  boltPos: eq(tr.pos, tl.pos), boltTan: eq(tr.tan, tl.tan), boltSide: eq(tr.side, tl.side),
  boltParam: eq(tr.par, tl.par), boltIndex: eq(tr.idx, tl.idx), sheetUniforms: eq(tr.su, tl.su),
  counts: JSON.stringify(tr.counts) === JSON.stringify(tl.counts),
  maxFlash: Math.max(...tr.fl), maxPulse: Math.max(...tr.pu),
  r10Counts: tr.counts, legacyCounts: tl.counts,
};
// default first-trigger (seed 0x52A3D19E) geometry equality in legacy mode
function first(make, opts) {
  const api = make(new THREE.Scene(), opts);
  const cam = makeCam();
  api.update(1 / 60, 0, cam, ST);
  api.trigger(1);
  api.update(1 / 60, 0.012, cam, ST);
  const g = api.group.children[0].geometry;
  const out2 = {
    r: api.counts.lastRadius, topY: api.counts.lastTopY, botY: api.counts.lastBottomY,
    az: api.counts.lastAzimuth, flash: api.flash, pulse: api.counts.sheetPulse,
    pos: Array.from(g.attributes.position.array), par: Array.from(g.attributes.aParam.array),
    sheet: [api.uniforms.sheet.uBearing.value, api.uniforms.sheet.uAzHalf.value,
      api.uniforms.sheet.uElevLo.value, api.uniforms.sheet.uElevHi.value,
      api.uniforms.sheet.uRadius.value, api.uniforms.sheet.uSeed.value, api.uniforms.sheet.uAmp.value],
  };
  api.dispose();
  return out2;
}
const f10 = first(createR10, {});
const fl3 = first(createV3, { legacy: true });
const fv3 = first(createV3, {});
out.firstTrigger = {
  legacyEqualsR10: f10.r === fl3.r && f10.topY === fl3.topY && f10.botY === fl3.botY && f10.az === fl3.az
    && f10.flash === fl3.flash && f10.pulse === fl3.pulse && eq(f10.pos, fl3.pos) && eq(f10.par, fl3.par)
    && eq(f10.sheet, fl3.sheet),
  r10: { r: f10.r, topY: f10.topY, botY: f10.botY, az: f10.az, flash: f10.flash, pulse: f10.pulse },
  v3: { r: fv3.r, topY: fv3.topY, botY: fv3.botY, az: fv3.az, flash: fv3.flash, pulse: fv3.pulse,
    uBoost: undefined },
};
const ok = out.returnKeys.missing.length === 0 && out.countsKeys.missing.length === 0 && out.countsKeys.v3AllFinite
  && out.configKeys.missing.length === 0 && Object.values(out.uniforms).every((u) => u.missing.length === 0)
  && out.legacyTrace.flash && out.legacyTrace.sheetPulse && out.legacyTrace.boltPos && out.legacyTrace.boltParam
  && out.legacyTrace.boltIndex && out.legacyTrace.sheetUniforms && out.legacyTrace.counts
  && out.legacyTrace.uBoost && out.legacyTrace.uHalo && out.legacyTrace.sheetUHitZero && out.firstTrigger.legacyEqualsR10;
out.ok = ok;
fs.writeFileSync(path.resolve(__dirname, '../audits/contract_diff.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok, returnMissing: out.returnKeys.missing, countsAdded: out.countsKeys.added.length,
  configAdded: out.configKeys.added.length, legacy: out.legacyTrace, firstLegacyEq: out.firstTrigger.legacyEqualsR10 }, null, 1));
process.exit(ok ? 0 : 1);
