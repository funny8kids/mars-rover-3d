#!/usr/bin/env node
// Dumps the public contract of out/post.js (Round 9 post v3) to audits/contract.json:
// returned keys, pass chain, every FINAL uniform + default, exported symbols, day/night derived
// values, bloom knobs untouched, and the R9 tuner defaults. Deterministic; no GL context needed.
//   .scratch/node/bin/node .ultramath/smy2mscs2/m8/scripts/contract_dump.mjs
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const TMP = path.join(HERE, '.contract_build');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(ROOT, 'out', 'post.js'), path.join(TMP, 'post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');

globalThis.document = {
  createElement: () => {
    const ctx = new Proxy({}, {
      get: (t, k) => (k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}),
      set: () => true,
    });
    return { width: 0, height: 0, getContext: () => ctx };
  },
};

const mod = await import(pathToFileURL(path.join(TMP, 'post.js')).href);
fs.rmSync(TMP, { recursive: true, force: true });

function makeRenderer(pixelRatio = 1) {
  return {
    pixelRatio, autoClear: true,
    state: { buffers: { stencil: { setTest() {}, setFunc() {} } } },
    getPixelRatio() { return pixelRatio; },
    getSize(v) { return v.set(1920, 1080); },
    setRenderTarget() {}, getRenderTarget() { return null; },
    render() {}, clear() {}, setClearColor() {}, getClearColor(c) { return c; }, getClearAlpha() { return 1; },
  };
}

function build(ssao) {
  const renderer = makeRenderer(1);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
  const post = mod.createPost(renderer, scene, camera, { ssao, bloomStrength: 0.4, godrays: true }, 1920, 1080);
  return { renderer, post };
}

function valKind(v) {
  if (v === null || v === undefined) return 'null';
  if (typeof v === 'number') return 'number';
  if (v && v.isVector2) return 'Vector2';
  if (v && v.isColor) return 'Color';
  if (v && v.isTexture) return 'Texture';
  return typeof v;
}

const { renderer, post } = build(true);
const fu = post.final.uniforms;
const passNames = post.composer.passes.map((p) => (p.isAnamorphicPass ? 'AnamorphicPass' : (p.constructor && p.constructor.name) || 'Pass'));
const off = build(false).post;
// captured before any frame is written, so these are the true createPost() defaults
const uniformSpec = Object.fromEntries(Object.keys(fu).map((k) => [k, { kind: valKind(fu[k].value), default: valKind(fu[k].value) === 'number' ? fu[k].value : null }]));

const snapshot = () => ({
  uNight: fu.uNight.value,
  derived: {
    uAnaStrength: fu.uAnaStrength.value, uCaAmount: fu.uCaAmount.value, uCyberTone: fu.uCyberTone.value,
    uScanAmt: fu.uScanAmt.value, uAnaThreshold: fu.uAnaThreshold.value,
    uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value, uRainLens: fu.uRainLens.value,
  },
  weights: { uAnaW: fu.uAnaW.value, uStarW: fu.uStarW.value, uRainLensW: fu.uRainLensW.value },
});
const rb = { texture: { name: 'read' } }, wb = { texture: { name: 'write' } };
fu.uTime.value = 1.0; fu.uGodRay.value = 0; fu.uCA.value = 0; fu.uGrain.value = 0.008;
fu.uVignette.value = 0.26; fu.uDirt.value = 0; fu.uFlash.value = 0;
fu.uNight.value = 1; fu.uStorm.value = 0;
post.final.render(renderer, wb, rb);
const night = snapshot();
fu.uNight.value = 0; fu.uStorm.value = 0;
post.final.render(renderer, wb, rb);
const day = snapshot();
fu.uNight.value = 1; fu.uStorm.value = 1;
post.final.render(renderer, wb, rb);
const stormNight = snapshot();
fu.uNight.value = 0; fu.uStorm.value = 0;
post.final.render(renderer, wb, rb);

const contract = {
  module: 'src/fx/post.js',
  version: 'v3 (Round 9)',
  exports: Object.keys(mod).sort(),
  returnedKeys: Object.keys(post).sort(),
  passChain: passNames,
  passCount: { ssaoOn: post.composer.passes.length, ssaoOff: off.composer.passes.length },
  uniformCount: Object.keys(fu).length,
  uniforms: uniformSpec,
  bloomKnobsAtCreate: { strength: post.bloom.strength, radius: post.bloom.radius, threshold: post.bloom.threshold },
  derived: { night, day, stormNight },
  r9TunerDefaults: { uAnaW: 1.0, uStarW: 1.0, uRainLensW: 1.0 },
  curves: {
    anamorphic: { day: mod.cyberAnamorphicStrength(0, 0), night: mod.cyberAnamorphicStrength(1, 0), nightStorm: mod.cyberAnamorphicStrength(1, 1) },
    threshold: { day: mod.cyberAnaThreshold(0, 0), night: mod.cyberAnaThreshold(1, 0), nightStorm: mod.cyberAnaThreshold(1, 1) },
    ca: { day: mod.cyberChromaticAmount(0), night: mod.cyberChromaticAmount(1) },
    star: { day: mod.cyberStarburstAmount(0, 0), night: mod.cyberStarburstAmount(1, 0), nightStorm: mod.cyberStarburstAmount(1, 1) },
    starThreshold: { day: mod.cyberStarburstThreshold(0, 0), night: mod.cyberStarburstThreshold(1, 0) },
    rain: { day: mod.cyberRainLensAmount(0, 0), night: mod.cyberRainLensAmount(1, 0), nightStorm: mod.cyberRainLensAmount(1, 1) },
    blurSigma: mod.ANA_BLUR_SIGMA,
    starburstStep: mod.STARBURST_STEP,
    rainLens: mod.RAIN_LENS,
  },
};
const outPath = path.join(ROOT, 'audits', 'contract.json');
fs.writeFileSync(outPath, JSON.stringify(contract, null, 1) + '\n');
console.log('wrote', outPath);
console.log(JSON.stringify({ returnedKeys: contract.returnedKeys, passCount: contract.passCount, uniformCount: contract.uniformCount, exports: contract.exports }, null, 0));
