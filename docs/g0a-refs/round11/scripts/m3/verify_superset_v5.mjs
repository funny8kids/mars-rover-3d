#!/usr/bin/env node
// Verifies out/post.js (R11 v5) is a strict superset of src/fx/post.js (R10 v4):
// exports, returned keys, all 41 R10 uniform keys + kinds/defaults, pass chain, bloom knobs,
// all R10 curve functions and constants, and the R11 additions (3 uniforms, 2 exports, 0 taps).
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
fs.copyFileSync(path.join(ROOT, 'out', 'post.js'), path.join(TMP, 'v5_post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');
globalThis.document = { createElement: () => ({ width: 0, height: 0, getContext: () => new Proxy({}, { get: (t, k) => (k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: () => true }) }) };
const base = await import(pathToFileURL(path.join(TMP, 'base_post.js')).href);
const v5 = await import(pathToFileURL(path.join(TMP, 'v5_post.js')).href);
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
const b = contractOf(base), v = contractOf(v5);
const checks = [];
const ck = (name, ok, detail) => checks.push({ name, ok: !!ok, detail: detail || '' });
const bExp = Object.keys(base).sort(), vExp = Object.keys(v5).sort();
ck('exports superset', bExp.every((k) => vExp.includes(k)), `${bExp.length} -> ${vExp.length}; added: ${vExp.filter((k) => !bExp.includes(k)).join(',')}`);
ck('returned keys equal', JSON.stringify(b.keys) === JSON.stringify(v.keys), v.keys.join(','));
const bKeys = Object.keys(b.uniforms), vKeys = Object.keys(v.uniforms);
const missing = bKeys.filter((k) => !vKeys.includes(k));
ck('41 R10 uniform keys all present', missing.length === 0 && bKeys.length === 41 && vKeys.length === 44, `base ${bKeys.length} -> v5 ${vKeys.length}; missing: ${missing.join(',') || 'none'}`);
const kindMismatch = bKeys.filter((k) => v.uniforms[k] && v.uniforms[k].kind !== b.uniforms[k].kind);
ck('R10 uniform kinds unchanged', kindMismatch.length === 0, kindMismatch.join(',') || 'none');
const defMismatch = bKeys.filter((k) => b.uniforms[k].def !== null && v.uniforms[k].def !== b.uniforms[k].def);
ck('R10 uniform numeric defaults unchanged', defMismatch.length === 0, defMismatch.join(',') || 'none');
ck('three new R11 uniforms are the only additions', vKeys.filter((k) => !bKeys.includes(k)).sort().join(',') === 'uTopAmt,uTopHiW,uTopW', vKeys.filter((k) => !bKeys.includes(k)).join(','));
ck('pass chain identical (7 with ssao)', JSON.stringify(b.passes) === JSON.stringify(v.passes), v.passes.join(' > '));
ck('bloom knobs identical at create', JSON.stringify(b.bloom) === JSON.stringify(v.bloom), JSON.stringify(v.bloom));

// every R10 exported function that takes (night, storm) must be bit-identical on the grid
const curveFns = bExp.filter((k) => typeof base[k] === 'function' && k !== 'createPost');
let curveDiff = 0, curvePoints = 0;
for (const fn of curveFns) {
  for (const n of [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]) for (const s of [0, 0.5, 1]) {
    const a = base[fn](n, s), c = v5[fn](n, s);
    curvePoints++;
    if (!(Object.is(a, c) || Math.abs(a - c) < 1e-15)) curveDiff++;
  }
}
ck(`all ${curveFns.length} R10 curve exports bit-identical on ${curvePoints} points`, curveDiff === 0, `${curveDiff} mismatches`);
ck('R10 constants preserved (STARBURST_STEP/ANA_BLUR_SIGMA/RAIN_LENS/TONE_CLOSURE/LIGHTNING_STEP/LIGHTNING_GLARE)',
  base.STARBURST_STEP === v5.STARBURST_STEP && Math.abs(base.ANA_BLUR_SIGMA - v5.ANA_BLUR_SIGMA) < 1e-15 &&
  JSON.stringify(base.RAIN_LENS) === JSON.stringify(v5.RAIN_LENS) &&
  JSON.stringify(base.TONE_CLOSURE) === JSON.stringify(v5.TONE_CLOSURE) &&
  base.LIGHTNING_STEP === v5.LIGHTNING_STEP && JSON.stringify(base.LIGHTNING_GLARE) === JSON.stringify(v5.LIGHTNING_GLARE),
  'all equal');
ck('R11 exports added (cyberTopRolloffAmount, TOP_ROLLOFF)',
  typeof v5.cyberTopRolloffAmount === 'function' && !!v5.TOP_ROLLOFF && Object.isFrozen(v5.TOP_ROLLOFF));
ck('R11 curve: day/dusk (night 0) exactly 0, clear night 0.60, storm 0',
  v5.cyberTopRolloffAmount(0, 0) === 0 && v5.cyberTopRolloffAmount(1, 0) === 0.60 && v5.cyberTopRolloffAmount(1, 0.943) === 0,
  `${v5.cyberTopRolloffAmount(0, 0)},${v5.cyberTopRolloffAmount(1, 0)},${v5.cyberTopRolloffAmount(1, 0.943)}`);
const bf = b.post.final.material.fragmentShader, vf = v.post.final.material.fragmentShader;
const bTaps = (bf.match(/texture2D\s*\(/g) || []).length, vTaps = (vf.match(/texture2D\s*\(/g) || []).length;
ck('FINAL texture2D taps unchanged (11 -> 11; <= +2)', bTaps === 11 && vTaps === 11, `${bTaps} -> ${vTaps}`);
ck('R11 shader adds the three uniform declarations and the R11-TOP block',
  vf.includes('uniform float uTopAmt, uTopW, uTopHiW;') && vf.includes('// R11-TOP-BEGIN') && vf.includes('// R11-TOP-END'));
// sync hook: day/dusk/storm -> uTopAmt 0; clear night -> 0.60
const p = v.post, fu = v.fu, rb = { texture: {} };
fu.uNight.value = 0; fu.uStorm.value = 0; p.final.render(mk().renderer, rb, rb);
const dayAmt = fu.uTopAmt.value;
fu.uNight.value = 0; fu.uStorm.value = 0.9; p.final.render(mk().renderer, rb, rb);
const duskAmt = fu.uTopAmt.value;
fu.uNight.value = 1; fu.uStorm.value = 0; p.final.render(mk().renderer, rb, rb);
const nightAmt = fu.uTopAmt.value;
fu.uNight.value = 1; fu.uStorm.value = 0.943; p.final.render(mk().renderer, rb, rb);
const stormAmt = fu.uTopAmt.value;
ck('sync hook: uTopAmt = 0 at day/dusk/storm, 0.60 at clear night', dayAmt === 0 && duskAmt === 0 && Math.abs(nightAmt - 0.60) < 1e-12 && stormAmt === 0, `${dayAmt},${duskAmt},${nightAmt},${stormAmt}`);

const ok = checks.every((c) => c.ok);
const outPath = path.join(ROOT, 'audits', 'superset_vs_r10.json');
fs.writeFileSync(outPath, JSON.stringify({ ok, baseline: 'src/fx/post.js (R10 v4)', candidate: 'out/post.js (R11 v5)', checks }, null, 1) + '\n');
for (const c of checks) console.log((c.ok ? 'PASS ' : 'FAIL ') + c.name + ' :: ' + c.detail);
console.log(JSON.stringify({ superset: ok, checks: checks.length }));
process.exit(ok ? 0 : 1);
