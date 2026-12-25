#!/usr/bin/env node
// Verifies out/post.js (v4) is a strict superset of src/fx/post.js (R9 v3):
// exports, returned keys, all 35 uniform keys + types/defaults, pass chain, bloom knobs, and the
// R9 derived curves evaluated at sampled day/night/storm points.
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const TMP = path.join(HERE, '.superset_build');
fs.rmSync(TMP, { recursive: true, force: true }); fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'post.js'), path.join(TMP, 'base_post.js'));
fs.copyFileSync(path.join(ROOT, 'out', 'post.js'), path.join(TMP, 'v4_post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');
globalThis.document = { createElement: () => ({ width: 0, height: 0, getContext: () => new Proxy({}, { get: (t, k) => (k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: () => true }) }) };
const base = await import(pathToFileURL(path.join(TMP, 'base_post.js')).href);
const v4 = await import(pathToFileURL(path.join(TMP, 'v4_post.js')).href);
fs.rmSync(TMP, { recursive: true, force: true });

function mk() {
  const renderer = { pixelRatio: 1, autoClear: true, state: { buffers: { stencil: { setTest() {}, setFunc() {} } } },
    getPixelRatio() { return 1; }, getSize(v) { return v.set(1920, 1080); }, setRenderTarget() {}, getRenderTarget() { return null; },
    render() {}, clear() {}, setClearColor() {}, getClearColor(c) { return c; }, getClearAlpha() { return 1; } };
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
  return { renderer, scene, camera };
}
function contractOf(mod) {
  const { renderer, scene, camera } = mk();
  const post = mod.createPost(renderer, scene, camera, { ssao: true, bloomStrength: 0.4, godrays: true }, 1920, 1080);
  const fu = post.final.uniforms;
  return { post, fu,
    keys: Object.keys(post).sort(),
    passes: post.composer.passes.map((p) => (p.isAnamorphicPass ? 'AnamorphicPass' : (p.constructor && p.constructor.name) || 'Pass')),
    uniforms: Object.fromEntries(Object.keys(fu).map((k) => [k, { kind: (fu[k].value && fu[k].value.isVector2) ? 'Vector2' : (fu[k].value && fu[k].value.isColor) ? 'Color' : (fu[k].value && fu[k].value.isTexture) ? 'Texture' : typeof fu[k].value, def: typeof fu[k].value === 'number' ? fu[k].value : null }])),
    bloom: { strength: post.bloom.strength, radius: post.bloom.radius, threshold: post.bloom.threshold } };
}
const b = contractOf(base), v = contractOf(v4);
const checks = [];
const ck = (name, ok, detail) => checks.push({ name, ok: !!ok, detail: detail || '' });
const bExp = Object.keys(base).sort(), vExp = Object.keys(v4).sort();
ck('exports superset', bExp.every((k) => vExp.includes(k)), `${bExp.length} -> ${vExp.length}; added: ${vExp.filter((k) => !bExp.includes(k)).join(',')}`);
ck('returned keys equal', JSON.stringify(b.keys) === JSON.stringify(v.keys), v.keys.join(','));
const bKeys = Object.keys(b.uniforms), vKeys = Object.keys(v.uniforms);
const missing = bKeys.filter((k) => !vKeys.includes(k));
ck('35 baseline uniform keys all present', missing.length === 0 && bKeys.length === 35 && vKeys.length === 41, `base ${bKeys.length} -> v4 ${vKeys.length}; missing: ${missing.join(',') || 'none'}`);
const kindMismatch = bKeys.filter((k) => v.uniforms[k] && v.uniforms[k].kind !== b.uniforms[k].kind);
ck('baseline uniform kinds unchanged', kindMismatch.length === 0, kindMismatch.join(',') || 'none');
const defMismatch = bKeys.filter((k) => b.uniforms[k].def !== null && v.uniforms[k].def !== b.uniforms[k].def);
ck('baseline uniform numeric defaults unchanged', defMismatch.length === 0, defMismatch.join(',') || 'none');
ck('pass chain identical (7 with ssao)', JSON.stringify(b.passes) === JSON.stringify(v.passes), v.passes.join(' > '));
ck('bloom knobs identical at create', JSON.stringify(b.bloom) === JSON.stringify(v.bloom), JSON.stringify(v.bloom));
const curveFns = ['cyberAnamorphicStrength', 'cyberChromaticAmount', 'cyberToneWeight', 'cyberScanAmount', 'cyberAnaThreshold', 'cyberStarburstAmount', 'cyberStarburstThreshold', 'cyberRainLensAmount'];
let curveDiff = 0;
for (const fn of curveFns) {
  for (const n of [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]) for (const s of [0, 0.5, 1]) {
    const a = base[fn](n, s), c = v4[fn](n, s);
    if (!(Math.abs(a - c) < 1e-12)) curveDiff++;
  }
}
ck('all 8 R9 curve exports bit-identical', curveDiff === 0, `${curveDiff} mismatches`);
ck('R9 constants preserved', base.STARBURST_STEP === v4.STARBURST_STEP && Math.abs(base.ANA_BLUR_SIGMA - v4.ANA_BLUR_SIGMA) < 1e-15 && base.RAIN_LENS.total === v4.RAIN_LENS.total && base.RAIN_LENS.sliding === v4.RAIN_LENS.sliding && base.RAIN_LENS.still === v4.RAIN_LENS.still, 'STARBURST_STEP/ANA_BLUR_SIGMA/RAIN_LENS');
const ok = checks.every((c) => c.ok);
const outPath = path.join(ROOT, 'audits', 'superset_vs_r9.json');
fs.writeFileSync(outPath, JSON.stringify({ ok, baseline: 'src/fx/post.js (R9 v3)', candidate: 'out/post.js (v4)', checks }, null, 1) + '\n');
for (const c of checks) console.log((c.ok ? 'PASS ' : 'FAIL ') + c.name + ' :: ' + c.detail);
console.log(JSON.stringify({ superset: ok, checks: checks.length }));
process.exit(ok ? 0 : 1);
