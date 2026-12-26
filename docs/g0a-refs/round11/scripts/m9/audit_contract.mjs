// m9 contract audit — R10 v2 (repo src/fx/wet_ground.js) vs R11 v3 (out/wet_ground.js).
// Writes audits/contract_v3.json; exit 0 iff every superset invariant holds.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as V2 from '../../../../src/fx/wet_ground.js';
import * as V3 from '../out/wet_ground.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const AUD = path.join(ROOT, 'audits');
fs.mkdirSync(AUD, { recursive: true });

const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 5000);
cam.position.set(12, 7, -18); cam.updateMatrixWorld();
const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };

function build(mod, opts = {}) {
  const sc = new THREE.Scene();
  const w = mod.createWetGround(sc, { pixelRatio: 1, ...opts });
  return { sc, w };
}

const a = build(V2);
const b = build(V3);
for (const X of [a, b]) {
  X.w.update(1 / 60, 1.0, cam, st);
  X.w.setShow(0.75, 0.25, 1, 0.4);
  X.w.update(1 / 60, 1.0167, cam, st);
  X.w.setShow(0, 0);
  X.w.update(1 / 60, 1.0333, cam, st);
}

const exportsV2 = Object.keys(V2).sort();
const exportsV3 = Object.keys(V3).sort();
const returnV2 = Object.keys(a.w).sort();
const returnV3 = Object.keys(b.w).sort();
const uniformsV2 = Object.keys(a.w.uniforms).sort();
const uniformsV3 = Object.keys(b.w.uniforms).sort();
const tuneV2 = Object.keys(a.w.tune);
const tuneV3 = Object.keys(b.w.tune);
const countsV2 = Object.keys(a.w.counts);
const countsV3 = Object.keys(b.w.counts);
const miss = (base, cur) => base.filter(k => !cur.includes(k));

// R10 default values of the R10 tune keys must be unchanged (all 1)
const r10TuneDefaults = ['wetness', 'refl', 'ripple', 'spread', 'segment', 'glint', 'showGain']
  .every(k => b.w.tune[k] === 1);
// new tune keys neutral / off
const newTuneNeutral = b.w.tune.ringGain === 1 && b.w.tune.showRefl === 1 && b.w.tune.fireworkGain === 1 &&
  b.w.tune.autoBurst === 0 && b.w.tune.preGlow === 0;
// new uniforms neutral after a plain night update
b.w.update(1 / 60, 2, cam, st);
const newUniformsNeutral = b.w.uniforms.uRingGain.value === 1 && b.w.uniforms.uShowRefl.value === 1 &&
  b.w.uniforms.uFireworkGain.value === 1 && b.w.uniforms.uBurst.value === 0;
// budget
const budget = { draws: b.w.counts.draws, tris: b.w.counts.tris, maxTris: b.w.counts.maxTris, textures: V3.WET_GROUND_BUDGET.textures };
const budgetOk = budget.draws === 1 && budget.tris === 4608 && budget.tris <= 5000 && budget.textures === 0;
// anchors
const anchorsSame = V3.WET_GROUND_LIGHTS.length === V2.WET_GROUND_LIGHTS.length &&
  V2.WET_GROUND_LIGHTS.every((L, i) => {
    const M = V3.WET_GROUND_LIGHTS[i];
    return M.name === L.name && M.x === L.x && M.z === L.z && M.strength === L.strength && M.width === L.width &&
      M.color.join(',') === L.color.join(',');
  });
const showTintsSame = V3.WET_GROUND_SHOW_TINTS.length === V2.WET_GROUND_SHOW_TINTS.length &&
  V2.WET_GROUND_SHOW_TINTS.every((t, i) => t.join(',') === V3.WET_GROUND_SHOW_TINTS[i].join(','));
// runtime probe parity on R10 surface (same calls)
const probe = [(w) => { w.setShow(1, 0.25); return [w.uniforms.uShow.value, w.uniforms.uShowPhase.value]; },
  (w) => { w.setShow(0.5); return [w.uniforms.uShow.value, w.uniforms.uShowPhase.value]; },
  (w) => { w.setShow(0, 0); return [w.uniforms.uShow.value, w.uniforms.uShowPhase.value]; }];
const probeSame = probe.every(fn => JSON.stringify(fn(a.w)) === JSON.stringify(fn(b.w)));

const report = {
  module: 'wet_ground.js v3', round: 11,
  baseline: { path: 'src/fx/wet_ground.js (R10 v2)', exports: exportsV2, returnKeys: returnV2,
              uniforms: uniformsV2, tuneKeys: tuneV2, countsKeys: countsV2 },
  candidate: { exports: exportsV3, returnKeys: returnV3, uniforms: uniformsV3, tuneKeys: tuneV3, countsKeys: countsV3 },
  superset: {
    exports_missing: miss(exportsV2, exportsV3),
    exports_added: miss(exportsV3, exportsV2),
    returnKeys_missing: miss(returnV2, returnV3),
    returnKeys_added: miss(returnV3, returnV2),
    uniforms_missing: miss(uniformsV2, uniformsV3),
    uniforms_added: miss(uniformsV3, uniformsV2),
    tuneKeys_missing: miss(tuneV2, tuneV3),
    tuneKeys_added: miss(tuneV3, tuneV2),
    countsKeys_missing: miss(countsV2, countsV3),
    countsKeys_added: miss(countsV3, countsV2),
  },
  invariants: {
    r10_tune_defaults_all_1: r10TuneDefaults,
    new_tune_neutral_by_default: newTuneNeutral,
    new_uniforms_neutral_by_default: newUniformsNeutral,
    budget: budget, budget_ok: budgetOk,
    lights_table_identical_to_r10: anchorsSame,
    show_tints_identical_to_r10: showTintsSame,
    r10_setShow_probe_parity: probeSame,
    math_random_or_date_absent: !/Math\.random\s*\(|Date\.now\s*\(|new\s+Date\s*\(/.test(fs.readFileSync(path.join(ROOT, 'out', 'wet_ground.js'), 'utf8')),
  },
};
const invariantsOk = Object.entries(report.invariants).every(([k, v]) => typeof v === 'object' ? true : v === true) &&
  Object.values(report.superset).every(arr => arr.length === 0 || /added/.test(Object.keys(report.superset).find(k => report.superset[k] === arr)));
// stricter: only *_missing must be empty
const missingOk = ['exports_missing', 'returnKeys_missing', 'uniforms_missing', 'tuneKeys_missing', 'countsKeys_missing']
  .every(k => report.superset[k].length === 0);
report.pass = missingOk && report.invariants.r10_tune_defaults_all_1 && newTuneNeutral && newUniformsNeutral &&
  budgetOk && anchorsSame && showTintsSame && probeSame && report.invariants.math_random_or_date_absent;
fs.writeFileSync(path.join(AUD, 'contract_v3.json'), JSON.stringify(report, null, 1) + '\n');
console.log(JSON.stringify({ pass: report.pass, missing: Object.fromEntries(['exports_missing','returnKeys_missing','uniforms_missing','tuneKeys_missing','countsKeys_missing'].map(k => [k, report.superset[k]])), added: report.superset.tuneKeys_added, invariants: report.invariants }));
a.w.dispose(); b.w.dispose();
process.exit(report.pass ? 0 : 1);
