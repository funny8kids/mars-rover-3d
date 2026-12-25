#!/usr/bin/env node
// contract_probe.mjs — runtime contract-superset probe for neon_life v4 vs the Round-9
// reference module (docs/g0a-refs/round9/modules/neon_life.js). Loads both, instantiates under
// identical opts and reports exports / return keys / tune / counts / uniforms / group layout.
// Deterministic JSON on stdout (and audits/contract_probe.json). Exit 0 iff every superset check
// holds (R9 keys all present, new uniforms exactly 0 at rest, counts identical).
import * as THREE from 'three';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = resolve(HERE, '../out/neon_life.js');
const R9 = resolve(HERE, '../../../../docs/g0a-refs/round9/modules/neon_life.js');
const AUD = resolve(HERE, '../audits');

const v4 = await import(pathToFileURL(OUT).href);
const r9 = await import(pathToFileURL(R9).href);

const mkOpts = () => ({ density: 0.8, pixelRatio: 1.25 });
const mkV4 = () => v4.createNeonLife(new THREE.Scene(), mkOpts());
const mkR9 = () => r9.createNeonLife(new THREE.Scene(), mkOpts());

const a = mkV4();
const b = mkR9();

const sub = (sup, base) => ({ ok: base.every((k) => sup.includes(k)), missing: base.filter((k) => !sup.includes(k)) });

const rec = { probe: 'neon_life_contract_v4', ok: true };
const fail = (m) => { rec.ok = false; rec.failures = rec.failures || []; rec.failures.push(m); };

rec.exports = {
  v4: Object.keys(v4).sort(),
  r9: Object.keys(r9).sort(),
  superset: sub(Object.keys(v4), Object.keys(r9)),
};
if (!rec.exports.superset.ok) fail('exports not superset');

rec.returnKeys = {
  v4: Object.keys(a).sort(),
  r9: Object.keys(b).sort(),
  superset: sub(Object.keys(a), Object.keys(b)),
  added: Object.keys(a).filter((k) => !(k in b)).sort(),
};
if (!rec.returnKeys.superset.ok) fail('return keys not superset');

rec.tune = {
  v4Keys: Object.keys(a.tune),
  r9Keys: Object.keys(b.tune),
  defaultsV4: { ...a.tune },
  defaultsR9: { ...b.tune },
  sameKeys: JSON.stringify(Object.keys(a.tune)) === JSON.stringify(Object.keys(b.tune)),
};
if (!rec.tune.sameKeys) fail('tune keys differ from R9');
for (const k of ['beam', 'pillar', 'traffic', 'beacon']) if (a.tune[k] !== 1) fail('tune default ' + k + ' != 1');

rec.counts = {
  keysV4: Object.keys(a.counts).sort(),
  keysR9: Object.keys(b.counts).sort(),
  keysSame: JSON.stringify(Object.keys(a.counts).sort()) === JSON.stringify(Object.keys(b.counts).sort()),
  jsonSame: JSON.stringify(a.counts) === JSON.stringify(b.counts),
  v4: JSON.parse(JSON.stringify(a.counts)),
};
if (!rec.counts.keysSame) fail('counts keys differ');
if (!rec.counts.jsonSame) fail('counts values differ');

rec.materials = [];
for (let i = 0; i < a.materials.length; i++) {
  const ma = a.materials[i], mb = b.materials[i];
  const ka = Object.keys(ma.uniforms), kb = Object.keys(mb.uniforms);
  const added = ka.filter((k) => !kb.includes(k)).sort();
  const rest = {};
  for (const k of added) rest[k] = typeof ma.uniforms[k].value === 'number' ? ma.uniforms[k].value : 'non-number';
  const r = {
    name: ma.name, sameName: ma.name === mb.name,
    keysV4: ka, keysR9: kb, superset: sub(ka, kb), added, restValues: rest,
    sharedValuesEqualAtRest: kb.every((k) => {
      const va = ma.uniforms[k].value, vb = mb.uniforms[k].value;
      if (typeof vb === 'number') return va === vb;
      return va.x === vb.x && va.y === vb.y && va.z === vb.z;
    }),
  };
  rec.materials.push(r);
  if (!r.sameName || !r.superset.ok) fail('material ' + i + ' uniforms not superset');
  if (!r.sharedValuesEqualAtRest) fail('material ' + i + ' shared uniforms differ at rest');
  for (const k of added) if (rest[k] !== 0) fail('material ' + i + ' new uniform ' + k + ' != 0 at rest');
}

rec.shaders = {
  keysV4: Object.keys(v4.SHADERS).sort(),
  keysR9: Object.keys(r9.SHADERS).sort(),
  superset: sub(Object.keys(v4.SHADERS), Object.keys(r9.SHADERS)),
  changed: Object.keys(v4.SHADERS).filter((k) => v4.SHADERS[k] !== r9.SHADERS[k]),
};
if (!rec.shaders.superset.ok) fail('SHADERS keys not superset');

// show() snapshot superset (R9 level/phase preserved, program/pre added)
const sh = a.show(), shR9 = b.show();
rec.show = {
  v4: sh, r9: shR9,
  superset: { ok: sh.level === shR9.level && sh.phase === shR9.phase && 'program' in sh && 'pre' in sh },
};
if (!rec.show.superset.ok) fail('show() snapshot');

rec.programs = {
  exported: Array.isArray(v4.SHOW_PROGRAMS),
  ids: (v4.SHOW_PROGRAMS || []).map((p) => p.id),
  rates: (v4.SHOW_PROGRAMS || []).map((p) => p.rate),
  frozen: !!(v4.SHOW_PROGRAMS && Object.isFrozen(v4.SHOW_PROGRAMS)),
};
if (!rec.programs.exported || rec.programs.ids.join('') !== 'ABC') fail('SHOW_PROGRAMS');

rec.group = {
  childrenV4: a.group.children.map((c) => c.name),
  childrenR9: b.group.children.map((c) => c.name),
  sameOrder: JSON.stringify(a.group.children.map((c) => c.name)) === JSON.stringify(b.group.children.map((c) => c.name)),
  rsbNoMerge: a.group.userData.rsbNoMerge === true,
  round: a.group.userData.round,
};
if (!rec.group.sameOrder || !rec.group.rsbNoMerge) fail('group children / rsbNoMerge');

// new API surface
rec.newApi = {
  setProgram: typeof a.setProgram,
  setLOD: typeof a.setLOD,
  stats: typeof a.stats === 'object' && a.stats !== null,
  statsKeys: Object.keys(a.stats || {}).sort(),
  statsRest: JSON.parse(JSON.stringify(a.stats || {})),
};
if (rec.newApi.setProgram !== 'function' || rec.newApi.setLOD !== 'function' || !rec.newApi.stats) fail('new API missing');

a.dispose(); b.dispose();

mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'contract_probe.json'), JSON.stringify(rec, null, 1) + '\n');
console.log(JSON.stringify({
  probe: rec.probe, ok: rec.ok,
  addedReturnKeys: rec.returnKeys.added,
  addedUniforms: rec.materials.map((m) => m.added),
  addedExports: rec.exports.v4.filter((k) => !rec.exports.r9.includes(k)),
  failures: rec.failures || [],
}));
process.exit(rec.ok ? 0 : 1);
