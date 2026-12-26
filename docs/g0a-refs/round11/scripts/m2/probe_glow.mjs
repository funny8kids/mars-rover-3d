#!/usr/bin/env node
// Real-GLB probe of the v6 night glow budget: materials, weights, hue, day/dusk restore, tune API.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const cand = process.argv[2] || path.join(OUT, 'out', 'megacity.js');
const M = await loadCandidate(cand);
const mg = await M.createMegacity(new THREE.Scene(), {});
const mats = mg.materials.filter(m => /^(neon_|mega_windows|mega_ads)/.test(m.name || ''));
const base = mats.map(m => ({ n: m.name, e: m.emissive.toArray(), i: m.emissiveIntensity }));
console.log('glow materials', mats.length, 'groups', JSON.stringify(mg.nightGlow.groups), 'tune', JSON.stringify(mg.tune));
console.log('stats.glow', JSON.stringify(mg.stats.glow));
const state = (nightF, duskF, stormF = 0) => ({ nightF, duskF, stormF });
// default tune = 1: night should NOT change anything
mg.update(0, 0, null, state(1, 0));
const afterNightDefault = mats.some((m, i) => m.emissive.toArray().some((v, k) => v !== base[i].e[k]));
console.log('default tune at night -> emissive changed?', afterNightDefault, 'writes', mg.nightGlow.writes);
// enable budget
mg.tune.glowWindows = 0.7; mg.tune.glowAds = 0.8; mg.tune.glowCyan = 0.6; mg.tune.glowMagenta = 0.85; mg.tune.glowAmber = 0.9; mg.tune.glowWhite = 0.75; mg.tune.glowRed = 0.9;
mg.update(0, 0, null, state(1, 0));
console.log('night weight', mg.nightGlow.weight, 'scale', JSON.stringify(mg.nightGlow.scale));
let hueOk = true, maxErr = 0;
for (let i = 0; i < mats.length; i++) {
  const g = mats[i].name === 'mega_windows' ? 'windows' : mats[i].name === 'mega_ads' ? 'ads' : mats[i].name.replace('neon_', '');
  const k = mg.nightGlow.scale[g];
  const e = mats[i].emissive.toArray();
  for (let c = 0; c < 3; c++) maxErr = Math.max(maxErr, Math.abs(e[c] - base[i].e[c] * k));
  // hue ratio
  if (base[i].e[0] > 0.01) hueOk = hueOk && Math.abs(e[1] / e[0] - base[i].e[1] / base[i].e[0]) < 1e-4;
}
console.log('apply err', maxErr.toExponential(2), 'hue preserved', hueOk);
// dusk: must restore EXACTLY
mg.update(0, 0, null, state(0.502, 0.72));
let exact = true;
for (let i = 0; i < mats.length; i++) for (let c = 0; c < 3; c++) if (mats[i].emissive.toArray()[c] !== base[i].e[c]) exact = false;
console.log('dusk weight', mg.nightGlow.weight, 'exact restore', exact);
// day
mg.update(0, 0, null, state(0, 0));
console.log('day weight', mg.nightGlow.weight, 'exact', mats.every((m, i) => m.emissive.toArray().every((v, k) => v === base[i].e[k])));
// null state
mg.update(0, 0, null, null);
console.log('null-state weight', mg.nightGlow.weight);
// setNightGlow by group name
mg.setNightGlow({ cyan: 0.5, glow: 0.5 });
mg.update(0, 0, null, state(1, 0));
console.log('after setNightGlow cyan scale', mg.nightGlow.scale.cyan, 'weight', mg.nightGlow.weight, 'effective cyan', mg.nightGlow.effective.cyan);
mg.dispose();
console.log('dispose exact restore', mats.every((m, i) => m.emissive.toArray().every((v, k) => v === base[i].e[k])));
