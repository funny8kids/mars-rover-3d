#!/usr/bin/env node
// Dumps the public contract of out/post.js (Round 10 post v4) to audits/contract.json:
// returned keys, pass chain, every FINAL uniform + default, exported symbols, day/night/storm
// derived values (incl. uWarmAmt), bloom knobs untouched, R10 tuner defaults and curves.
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
const uniformSpec = Object.fromEntries(Object.keys(fu).map((k) => [k, { kind: valKind(fu[k].value), default: valKind(fu[k].value) === 'number' ? fu[k].value : null }]));

const snapshot = () => ({
  uNight: fu.uNight.value,
  derived: {
    uAnaStrength: fu.uAnaStrength.value, uCaAmount: fu.uCaAmount.value, uCyberTone: fu.uCyberTone.value,
    uScanAmt: fu.uScanAmt.value, uAnaThreshold: fu.uAnaThreshold.value,
    uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value, uRainLens: fu.uRainLens.value,
    uWarmAmt: fu.uWarmAmt.value,
  },
  weights: { uAnaW: fu.uAnaW.value, uStarW: fu.uStarW.value, uRainLensW: fu.uRainLensW.value,
             uWarmW: fu.uWarmW.value, uToneW: fu.uToneW.value, uToeW: fu.uToeW.value, uLightW: fu.uLightW.value },
  uLightning: fu.uLightning.value,
});
const rb = { texture: { name: 'read' } }, wb = { texture: { name: 'write' } };
fu.uTime.value = 1.0; fu.uGodRay.value = 0; fu.uCA.value = 0; fu.uGrain.value = 0.008;
fu.uVignette.value = 0.26; fu.uDirt.value = 0; fu.uFlash.value = 0; fu.uLightning.value = 0;
fu.uNight.value = 1; fu.uStorm.value = 0;
post.final.render(renderer, wb, rb);
const night = snapshot();
fu.uNight.value = 0; fu.uStorm.value = 0;
post.final.render(renderer, wb, rb);
const day = snapshot();
fu.uNight.value = 1; fu.uStorm.value = 1;
post.final.render(renderer, wb, rb);
const stormNight = snapshot();
fu.uNight.value = 1; fu.uStorm.value = 0.943;
post.final.render(renderer, wb, rb);
const storm943 = snapshot();
fu.uNight.value = 1; fu.uStorm.value = 0; fu.uLightning.value = 0.8;
post.final.render(renderer, wb, rb);
const lightning = snapshot();
fu.uNight.value = 0; fu.uStorm.value = 0; fu.uLightning.value = 0;
post.final.render(renderer, wb, rb);

const contract = {
  module: 'src/fx/post.js',
  version: 'v4 (Round 10)',
  exports: Object.keys(mod).sort(),
  returnedKeys: Object.keys(post).sort(),
  passChain: passNames,
  passCount: { ssaoOn: post.composer.passes.length, ssaoOff: off.composer.passes.length },
  uniformCount: Object.keys(fu).length,
  uniforms: uniformSpec,
  bloomKnobsAtCreate: { strength: post.bloom.strength, radius: post.bloom.radius, threshold: post.bloom.threshold },
  derived: { night, day, stormNight, storm943, lightning },
  r9TunerDefaults: { uAnaW: 1.0, uStarW: 1.0, uRainLensW: 1.0 },
  r10TunerDefaults: { uWarmW: 1.0, uToneW: 1.0, uToeW: 1.0, uLightW: 1.0, uLightning: 0 },
  r10UniformDefaults: { uWarmAmt: 0, uWarmW: 1.0, uToneW: 1.0, uToeW: 1.0, uLightning: 0, uLightW: 1.0 },
  curves: {
    anamorphic: { day: mod.cyberAnamorphicStrength(0, 0), night: mod.cyberAnamorphicStrength(1, 0), nightStorm: mod.cyberAnamorphicStrength(1, 1) },
    threshold: { day: mod.cyberAnaThreshold(0, 0), night: mod.cyberAnaThreshold(1, 0), nightStorm: mod.cyberAnaThreshold(1, 1) },
    ca: { day: mod.cyberChromaticAmount(0), night: mod.cyberChromaticAmount(1) },
    star: { day: mod.cyberStarburstAmount(0, 0), night: mod.cyberStarburstAmount(1, 0), nightStorm: mod.cyberStarburstAmount(1, 1) },
    starThreshold: { day: mod.cyberStarburstThreshold(0, 0), night: mod.cyberStarburstThreshold(1, 0) },
    rain: { day: mod.cyberRainLensAmount(0, 0), night: mod.cyberRainLensAmount(1, 0), nightStorm: mod.cyberRainLensAmount(1, 1) },
    warm: { day: mod.cyberWhiteBalanceAmount(0, 0), night: mod.cyberWhiteBalanceAmount(1, 0), nightStorm: mod.cyberWhiteBalanceAmount(1, 1), storm943: mod.cyberWhiteBalanceAmount(1, 0.943) },
    blurSigma: mod.ANA_BLUR_SIGMA,
    starburstStep: mod.STARBURST_STEP,
    lightningStep: mod.LIGHTNING_STEP,
    rainLens: mod.RAIN_LENS,
    toneClosure: mod.TONE_CLOSURE,
    lightningGlare: mod.LIGHTNING_GLARE,
  },
};
const outPath = path.join(ROOT, 'audits', 'contract.json');
fs.writeFileSync(outPath, JSON.stringify(contract, null, 1) + '\n');
console.log('wrote', outPath);
console.log(JSON.stringify({ returnedKeys: contract.returnedKeys, passCount: contract.passCount, uniformCount: contract.uniformCount, exports: contract.exports }));
