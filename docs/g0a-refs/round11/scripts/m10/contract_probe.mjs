#!/usr/bin/env node
// contract_probe.mjs — runtime contract superset probe: out/neon_life.js (v5) vs the Round-10
// reference module docs/g0a-refs/round10/modules/neon_life.js.
// Checks: module exports, return keys, tune keys/values, counts byte-equality, uniform key
// superset + new uniforms 0 at rest, 60 rest + 90 show frames all R10 uniforms bit-identical,
// new v5 state defaults (showBalance all 1, response.level 0, show().burst 0).
// Writes audits/contract_probe.json, prints its verdict JSON, exits 0 iff ok.
import * as THREE from 'three';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = resolve(HERE, '..');
const V5_PATH = resolve(BASE, 'out', 'neon_life.js');
const R10_PATH = resolve(BASE, '..', '..', '..', 'docs', 'g0a-refs', 'round10', 'modules', 'neon_life.js');
const AUD = resolve(BASE, 'audits');

const v5mod = await import(pathToFileURL(V5_PATH).href);
const r10mod = await import(pathToFileURL(R10_PATH).href);
const mkCam = () => {
  const c = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
  c.position.set(-22, 6, -33.6); c.updateMatrixWorld(); c.updateProjectionMatrix();
  return c;
};
const cam = mkCam();
const mkOpts = () => ({ density: 0.8, pixelRatio: 1.5 });
const base = r10mod.createNeonLife(new THREE.Scene(), mkOpts());
const v5 = v5mod.createNeonLife(new THREE.Scene(), mkOpts());
const out = { probe: 'neon_life_v5_contract', v5: V5_PATH, r10: R10_PATH, checks: [] };
let ok = true;
const chk = (cond, name, detail) => { out.checks.push({ name, ok: !!cond, detail }); if (!cond) ok = false; };

const v5Exports = Object.keys(v5mod).sort();
const r10Exports = Object.keys(r10mod).sort();
out.exports = { v5: v5Exports, r10: r10Exports };
chk(r10Exports.every((k) => v5Exports.includes(k)), 'exports.superset', v5Exports.join(','));
chk(['SHOW_PROGRAMS', 'SHADERS', 'createNeonLife', 'default', 'LOD_LEVELS', 'BURST_SCHEDULE', 'BURST_AUTO_TIMING'].every((k) => v5Exports.includes(k)), 'exports.v5', v5Exports.join(','));

const r10Keys = Object.keys(base).sort();
const v5Keys = Object.keys(v5).sort();
out.returnKeys = { v5: v5Keys, r10: r10Keys };
chk(r10Keys.every((k) => v5Keys.includes(k)), 'returnKeys.superset', v5Keys.join(','));
const newKeys = v5Keys.filter((k) => !r10Keys.includes(k)).sort();
chk(newKeys.join(',') === 'pulseBurst,response,setBurst,setBurstAuto,setBurstSchedule,setLODLevel,setShowResponse,setTrisBudget,showBalance', 'returnKeys.new', newKeys.join(','));

out.tune = { ...v5.tune };
chk(JSON.stringify(Object.keys(v5.tune)) === JSON.stringify(['beam', 'pillar', 'traffic', 'beacon']), 'tune.keys', Object.keys(v5.tune).join(','));
chk(v5.tune.beam === 1 && v5.tune.pillar === 1 && v5.tune.traffic === 1 && v5.tune.beacon === 1, 'tune.defaults', JSON.stringify(v5.tune));

chk(JSON.stringify(base.counts) === JSON.stringify(v5.counts), 'counts.byteEqual', JSON.stringify({ draws: v5.counts.draws, tris: v5.counts.tris, cars: v5.counts.cars, beams: v5.counts.beams, beacons: v5.counts.beacons }));
chk(v5.counts.draws === 4 && v5.counts.tris <= 3000, 'counts.budget', v5.counts.draws + ' draws / ' + v5.counts.tris + ' tris');

const V5_UNIFORMS = {
  NeonTraffic: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
  NeonBeacons: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
  NeonSearchlights: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
  NeonSkyPillar: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
};
const perMat = [];
let missing = 0, newNonZero = 0;
for (let i = 0; i < 4; i++) {
  const mb = base.materials[i], ma = v5.materials[i];
  const keys = Object.keys(mb.uniforms).sort();
  const newU = Object.keys(ma.uniforms).filter((k) => !(k in mb.uniforms)).sort();
  for (const k of keys) if (!(k in ma.uniforms)) missing++;
  for (const k of V5_UNIFORMS[mb.name]) {
    if (!(k in ma.uniforms)) missing++;
    else if (ma.uniforms[k].value !== 0) newNonZero++;
  }
  perMat.push({ material: mb.name, r10Uniforms: keys.length, v5Uniforms: Object.keys(ma.uniforms).length, newUniforms: newU });
}
out.uniforms = perMat;
chk(missing === 0, 'uniforms.superset', perMat.map((p) => p.material + ':' + p.r10Uniforms + '->' + p.v5Uniforms).join(' '));
chk(newNonZero === 0, 'uniforms.newZeroAtRest', newNonZero + ' nonzero');

chk(v5.showBalance && ['A', 'B', 'C'].every((id) => ['traffic', 'beacon', 'beam', 'pillar'].every((k) => v5.showBalance[id][k] === 1)), 'showBalance.defaults', JSON.stringify(v5.showBalance));
chk(v5.response && v5.response.level === 0, 'response.default', JSON.stringify(v5.response));
chk(JSON.stringify(v5.show()) === JSON.stringify({ level: 0, phase: 0, program: 0, pre: 0, burst: 0 }), 'show.default', JSON.stringify(v5.show()));

const diffAll = () => {
  let bad = 0;
  for (let i = 0; i < 4; i++) {
    const mb = base.materials[i], ma = v5.materials[i];
    for (const k of Object.keys(mb.uniforms)) {
      const va = ma.uniforms[k].value, vb = mb.uniforms[k].value;
      if (typeof vb === 'number') { if (va !== vb) bad++; }
      else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) bad++; }
    }
    for (const k of V5_UNIFORMS[mb.name]) if (ma.uniforms[k].value !== 0) bad++;
  }
  return bad;
};
let restBad = 0, showBad = 0;
for (let i = 0; i < 60; i++) {
  const st = { nightF: 0.2 + 0.8 * (i / 60), duskF: i < 10 ? 0.5 : 0, stormF: i % 9 === 0 ? 0.6 : 0 };
  base.update(1 / 60, i / 60, cam, st); v5.update(1 / 60, i / 60, cam, st);
  restBad += diffAll();
}
for (let i = 0; i < 90; i++) {
  const L = 0.25 + 0.75 * Math.abs(Math.sin(i * 0.23));
  base.setShow(L, (i * 0.07) % 1, i % 3, i % 4 === 0 ? 0.35 : 0);
  v5.setShow(L, (i * 0.07) % 1, i % 3, i % 4 === 0 ? 0.35 : 0);
  const st = { nightF: 1, duskF: 0, stormF: 0 };
  base.update(1 / 60, 2 + i / 60, cam, st); v5.update(1 / 60, 2 + i / 60, cam, st);
  showBad += diffAll();
}
chk(restBad === 0, 'frames.rest', restBad + ' mismatches over 60 frames');
chk(showBad === 0, 'frames.show', showBad + ' mismatches over 90 frames');
chk(JSON.stringify(base.stats) === JSON.stringify(v5.stats), 'stats.byteEqual', JSON.stringify(v5.stats).slice(0, 140));

// R10 std LOD purity via legacy setLOD / setQuality
base.setQuality('std'); v5.setQuality('std');
chk(JSON.stringify(base.stats) === JSON.stringify(v5.stats), 'lod.std.byteEqual', JSON.stringify({ carDrawn: v5.stats.carsDrawn, beams: v5.stats.beamsDrawn, tris: v5.stats.trisDrawn }));
base.setQuality('low'); v5.setQuality('low');
chk(JSON.stringify(base.stats) === JSON.stringify(v5.stats), 'lod.low.byteEqual', JSON.stringify({ carDrawn: v5.stats.carsDrawn, beams: v5.stats.beamsDrawn, tris: v5.stats.trisDrawn }));
base.setQuality('hi'); v5.setQuality('hi');
chk(JSON.stringify(base.stats) === JSON.stringify(v5.stats), 'lod.hi.byteEqual', JSON.stringify({ carDrawn: v5.stats.carsDrawn, beams: v5.stats.beamsDrawn, tris: v5.stats.trisDrawn }));

out.lodLevels = v5mod.LOD_LEVELS ? JSON.parse(JSON.stringify(v5mod.LOD_LEVELS)) : null;
chk(Array.isArray(out.lodLevels) && out.lodLevels.length === 6, 'lod.levels', out.lodLevels ? out.lodLevels.map((r) => r.tier).join(',') : 'missing');

base.dispose(); v5.dispose();
out.ok = ok;
mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'contract_probe.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({ probe: out.probe, ok, checks: out.checks.length, failed: out.checks.filter((c) => !c.ok).map((c) => c.name) }));
process.exit(ok ? 0 : 1);
