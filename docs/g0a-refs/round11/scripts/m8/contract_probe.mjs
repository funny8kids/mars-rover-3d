#!/usr/bin/env node
// contract_probe.mjs (R11 m8) — runtime contract snapshot + R10 superset comparison
// for sky_holo.js v4 vs docs/g0a-refs/round10/modules/sky_holo.js. Writes audits/contract_v4.json.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';
import * as v4 from '../out/sky_holo.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const REPO = path.resolve(ROOT, '..', '..', '..');
const R10_PATH = path.join(REPO, 'docs', 'g0a-refs', 'round10', 'modules', 'sky_holo.js');
const r10 = await import(pathToFileURL(R10_PATH).href);
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();

function snapshot(mod) {
  const h = mod.createSkyHolo(null, { pixelRatio: 1, height: 720 });
  const out = {
    exports: Object.keys(mod).sort(),
    returnKeys: Object.keys(h).sort(),
    tune: { ...h.tune },
    poses: h.poses,
    counts0: JSON.parse(JSON.stringify(h.counts)),
    materialNames: h.materials.map(m => m.name),
    childrenNames: h.group.children.map(c => c.name),
    uniformKeys: Object.keys(h.materials[0].uniforms).sort(),
    uniforms0: h.materials.map(m => Object.fromEntries(Object.keys(m.uniforms).sort().map(k => [k, m.uniforms[k].value]))),
    shaderBytes: h.materials.map(m => m.fragmentShader.length),
    shaderHashes: h.materials.map(m => Buffer.from(m.fragmentShader).toString('base64').slice(0, 16)),
  };
  h.setShow(1, 0.5, 'B');
  h.update(1 / 60, 12.5, cam, { nightF: 1, duskF: 0, stormF: 0 });
  out.countsShowB = JSON.parse(JSON.stringify(h.counts));
  out.uniformsShowB = h.materials.map(m => Object.fromEntries(Object.keys(m.uniforms).sort().map(k => [k, m.uniforms[k].value])));
  h.dispose();
  return out;
}
const s4 = snapshot(v4), s10 = snapshot(r10);
const missingExports = s10.exports.filter(k => !s4.exports.includes(k));
const missingReturn = s10.returnKeys.filter(k => !s4.returnKeys.includes(k));
const missingUniforms = s10.uniformKeys.filter(k => !s4.uniformKeys.includes(k));
const tuneDefaultsKept = Object.entries(s10.tune).every(([k, v]) => s4.tune[k] === v);
const tuneNew = Object.keys(s4.tune).filter(k => !(k in s10.tune));
const uniformDefaultsBitExact = s10.uniformKeys.every(k => s4.uniforms0.every((m, i) => m[k] === s10.uniforms0[i][k]));
const posesEqual = JSON.stringify(s4.poses) === JSON.stringify(s10.poses);
const countsR10KeysKept = Object.keys(s10.counts0).every(k => s4.counts0[k] === s10.counts0[k])
  && Object.keys(s10.countsShowB).every(k => s4.countsShowB[k] === s10.countsShowB[k]);
const report = {
  tool: 'contract_probe.mjs', v4Exports: s4.exports, r10Exports: s10.exports,
  v4ReturnKeys: s4.returnKeys, r10ReturnKeys: s10.returnKeys,
  tuneV4: s4.tune, tuneR10: s10.tune, tuneNew,
  uniformKeysV4: s4.uniformKeys, uniformKeysR10: s10.uniformKeys,
  counts0: s4.counts0, countsShowB: s4.countsShowB,
  posesEqual, posesCount: s4.poses.length,
  checks: {
    r10ExportsKept: missingExports.length === 0,
    r10ReturnKeysKept: missingReturn.length === 0,
    r10UniformKeysKept: missingUniforms.length === 0,
    tuneDefaultsKept,
    uniformDefaultsBitExact,
    posesEqual,
    countsR10KeysKept,
  },
  missing: { exports: missingExports, returnKeys: missingReturn, uniforms: missingUniforms },
  snapshotV4: s4,
};
report.ok = Object.values(report.checks).every(Boolean);
fs.writeFileSync(path.join(ROOT, 'audits', 'contract_v4.json'), JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ ok: report.ok, checks: report.checks, tuneNew, uniformKeysV4: s4.uniformKeys.length, returnKeys: s4.returnKeys.length }));
process.exit(report.ok ? 0 : 1);
