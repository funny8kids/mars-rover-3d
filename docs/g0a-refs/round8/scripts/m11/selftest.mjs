#!/usr/bin/env node
// m11 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 8 post v2).
//
//   .scratch/node/bin/node .ultramath/smy2ic203/m11/scripts/selftest.mjs
//
// This is the Round 7 satelftest baseline (109 checks, pass 109 / fail 0 on the R7 file) carried
// forward to the Round 8 post v2: the expected numbers that the round-8 work package changes
// (anamorphic 0.60 -> 0.80, threshold 0.8 -> 0.55, CA 0.002 -> 0.0026) are updated in place, the
// original check names and structure are kept, and a Round 8 section appends the cross-starburst
// assertions (two vertical taps, > 2.2 linear gate, day weight 0, split-tone constants).
//
// WebGL is not available in this VM, so the selftest does what can be verified without a GL context:
//  * copies out/post.js next to src/fx/depth_ao.js in a private .selftest_build dir (the only relative
//    import post.js has), stubs `document` for the deterministic dirt canvas and a fake renderer whose
//    draw calls are no-ops, then calls the real createPost() and walks the real Pass.render() hooks;
//  * pins the public surface: returned keys, every legacy uniform main.js / fx/director.js write, the
//    R7 night-city uniforms, the R8 starburst uniforms and their day defaults, pass order (still 7
//    passes: R8 adds no pass and no render target), bloom knobs left untouched;
//  * runs 120 frames of main.js-shaped writes (uTime / uNight / uStorm / uGodRay / ...) through the
//    AnamorphicPass + FINAL render hooks and asserts every derived uniform stays finite and in range,
//    the uniform set and pass list never grow, tStreak keeps pointing at the same half-res target and
//    renderer.autoClear is restored;
//  * runs the same 120 frames twice and asserts the derived-value log and the dirt-canvas draw ops are
//    bit-identical (deterministic seeded dirt texture, no Math.random);
//  * exercises setSize() at pixelRatio 1.25 (composer buffers, half-res anamorphic targets, uRes,
//    depthTexture images).
// Exit code 0 = all assertions pass, 1 = at least one failed.

import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const SRC_POST = path.resolve(HERE, '..', 'out', 'post.js');
const TMP = path.join(HERE, '.selftest_build');

// ── deterministic canvas stub (records every 2d op so two runs can be compared) ──────────────────
const canvases = [];
function makeCanvas() {
  const ops = [];
  const ctx = {
    set fillStyle(v) { ops.push(['fillStyle', v]); },
    fillRect: (...a) => ops.push(['fillRect', ...a]),
    createRadialGradient: (...a) => { ops.push(['grad', ...a]); return { addColorStop: (t, c) => ops.push(['stop', t, c]) }; },
    beginPath: () => ops.push(['beginPath']),
    arc: (...a) => ops.push(['arc', ...a]),
    fill: () => ops.push(['fill']),
  };
  return { width: 0, height: 0, ops, getContext: (k) => (k === '2d' ? ctx : null) };
}
globalThis.document = { createElement: () => { const c = makeCanvas(); canvases.push(c); return c; } };

// ── build sandbox copy so `./depth_ao.js` resolves exactly as it will under src/fx/ ──────────────
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(SRC_POST, path.join(TMP, 'post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');

const mod = await import(pathToFileURL(path.join(TMP, 'post.js')).href);
const { createPost } = mod;

// ── assertion plumbing ──────────────────────────────────────────────────────────────────────────
let passCount = 0, failCount = 0;
const out = [];
function check(name, cond, detail = '') {
  if (cond) { passCount++; out.push(`PASS  ${name}${detail ? ' :: ' + detail : ''}`); }
  else { failCount++; out.push(`FAIL  ${name}${detail ? ' :: ' + detail : ''}`); }
}
const approx = (a, b, eps = 1e-9) => Math.abs(a - b) <= eps;
const fin = (v) => typeof v === 'number' && Number.isFinite(v);

function makeRenderer(pixelRatio = 1) {
  const r = {
    pixelRatio, autoClear: true, draws: 0,
    state: { buffers: { stencil: { setTest() {}, setFunc() {} } } },
    getPixelRatio() { return r.pixelRatio; },
    getSize(v) { return v.set(1920, 1080); },
    setRenderTarget() {}, getRenderTarget() { return null; },
    render() { r.draws++; }, clear() {},
    setClearColor() {}, getClearColor(c) { return c; }, getClearAlpha() { return 1; },
  };
  return r;
}

function build(renderer, { w = 1920, h = 1080, ssao = true, bloomStrength = 0.4 } = {}) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, w / h, 0.28, 9000);
  const quality = { ssao, bloomStrength, godrays: true };
  const post = createPost(renderer, scene, camera, quality, w, h);
  const anamorphic = post.composer.passes.find((p) => p.isAnamorphicPass);
  return { scene, camera, quality, post, anamorphic };
}

// The uniforms src/main.js writes every frame (2534–2578) plus the ones fx/director.js writes.
const LEGACY_NUM = ['uTime', 'uGodRay', 'uCA', 'uGrain', 'uVignette', 'uDirt', 'uFlash', 'uHeat', 'uStorm', 'uGrade', 'uNight', 'uExposure'];
const LEGACY_V2 = ['uSunUV', 'uHotspot', 'uRes'];
const MAIN_WRITES_NUM = ['uTime', 'uStorm', 'uGodRay', 'uCA', 'uNight', 'uGrain', 'uVignette', 'uDirt', 'uFlash'];
const DIRECTOR_WRITES = ['uTime', 'uGodRay', 'uFlash', 'uCA', 'uGrain', 'uStorm', 'uDirt', 'uNight', 'uVignette', 'uHeat'];

function writeMainFrame(fu, i) {
  const t = i / 60;
  const phase = (i / 120) * Math.PI * 2;
  const night = 0.5 - 0.5 * Math.cos(phase);           // 0 → 1 → 0 over the 120 frames
  const storm = Math.max(0, Math.sin(phase) * 0.8);     // a front rises and falls
  fu.uTime.value = t;
  fu.uSunUV.value.set(0.5 + 0.1 * Math.sin(t), 0.55);
  fu.uStorm.value = storm;
  fu.uGodRay.value = 0.3 * Math.max(0, Math.cos(phase));
  fu.uCA.value = 0;
  fu.uNight.value = night;
  fu.uGrain.value = 0.008;
  fu.uVignette.value = 0.26 + storm * 0.22;
  fu.uDirt.value = Math.min(1, storm * 0.62);
  fu.uFlash.value = 0;
  return { night, storm };
}

function runFrames(post, anamorphic, renderer, n = 120) {
  const fu = post.final.uniforms;
  const rb = { texture: { name: 'beauty' } };
  const wb = { texture: { name: 'write' } };
  const baseKeys = Object.keys(fu).length;
  const basePasses = post.composer.passes.length;
  const firstStreak = fu.tStreak.value;
  const log = [];
  const problems = [];
  let minAna = Infinity, maxAna = -Infinity, minCA = Infinity, maxCA = -Infinity;
  let minStar = Infinity, maxStar = -Infinity, minStarThr = Infinity, maxStarThr = -Infinity;
  for (let i = 0; i < n; i++) {
    const { night, storm } = writeMainFrame(fu, i);
    anamorphic.render(renderer, wb, rb);
    post.final.render(renderer, wb, rb);
    const v = {
      uAnaStrength: fu.uAnaStrength.value, uCaAmount: fu.uCaAmount.value, uCyberTone: fu.uCyberTone.value,
      uScanAmt: fu.uScanAmt.value, uAnaThreshold: fu.uAnaThreshold.value,
      uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value,
    };
    for (const k of Object.keys(v)) if (!fin(v[k])) problems.push(`frame ${i}: ${k} not finite (${v[k]})`);
    if (v.uAnaStrength < 0.07 || v.uAnaStrength > 0.8000001) problems.push(`frame ${i}: uAnaStrength out of range ${v.uAnaStrength}`);
    if (v.uCaAmount < 0 || v.uCaAmount > 0.0026001) problems.push(`frame ${i}: uCaAmount out of range ${v.uCaAmount}`);
    if (v.uCyberTone < 0.08 || v.uCyberTone > 1.0000001) problems.push(`frame ${i}: uCyberTone out of range ${v.uCyberTone}`);
    if (v.uScanAmt < 0 || v.uScanAmt > 0.0140001) problems.push(`frame ${i}: uScanAmt out of range ${v.uScanAmt}`);
    if (v.uAnaThreshold < 0.55 || v.uAnaThreshold > 2.5000001) problems.push(`frame ${i}: uAnaThreshold out of range ${v.uAnaThreshold}`);
    if (v.uStarAmt < 0 || v.uStarAmt > 0.6200001) problems.push(`frame ${i}: uStarAmt out of range ${v.uStarAmt}`);
    if (v.uStarThr < 2.2 || v.uStarThr > 4.7000001) problems.push(`frame ${i}: uStarThr out of range ${v.uStarThr}`);
    if (anamorphic.extractMaterial.uniforms.uThreshold.value !== fu.uAnaThreshold.value) problems.push(`frame ${i}: extract threshold not synced`);
    if (fu.tStreak.value !== anamorphic.output.texture) problems.push(`frame ${i}: tStreak != output texture`);
    if (anamorphic.output !== anamorphic.rtA) problems.push(`frame ${i}: output target drifted`);
    if (renderer.autoClear !== true) problems.push(`frame ${i}: renderer.autoClear not restored`);
    if (Object.keys(fu).length !== baseKeys) problems.push(`frame ${i}: uniform key count changed`);
    if (post.composer.passes.length !== basePasses) problems.push(`frame ${i}: pass list changed`);
    if (i === 0 && fu.tStreak.value !== firstStreak) problems.push('tStreak identity changed on first frame');
    if (fu.tStreak.value !== firstStreak) problems.push(`frame ${i}: tStreak identity changed`);
    minAna = Math.min(minAna, v.uAnaStrength); maxAna = Math.max(maxAna, v.uAnaStrength);
    minCA = Math.min(minCA, v.uCaAmount); maxCA = Math.max(maxCA, v.uCaAmount);
    minStar = Math.min(minStar, v.uStarAmt); maxStar = Math.max(maxStar, v.uStarAmt);
    minStarThr = Math.min(minStarThr, v.uStarThr); maxStarThr = Math.max(maxStarThr, v.uStarThr);
    log.push([+night.toFixed(6), +storm.toFixed(6), +v.uAnaStrength.toFixed(9), +v.uCaAmount.toFixed(9), +v.uCyberTone.toFixed(9), +v.uScanAmt.toFixed(9), +v.uAnaThreshold.toFixed(9), +v.uStarAmt.toFixed(9), +v.uStarThr.toFixed(9)]);
  }
  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr };
}

// ── 1. pure look curves: day / night / storm ranges (R7 checks updated to the R8 numbers) ────────
{
  const c = mod;
  check('curve anamorphic day (0,0) = 0.10', approx(c.cyberAnamorphicStrength(0, 0), 0.10));
  check('curve anamorphic night (1,0) = 0.80 (R7: 0.60)', approx(c.cyberAnamorphicStrength(1, 0), 0.80));
  check('curve anamorphic night (0.8,0) = 0.58', approx(c.cyberAnamorphicStrength(0.8, 0), 0.58));
  check('curve anamorphic storm damp (1,1) = 0.56', approx(c.cyberAnamorphicStrength(1, 1), 0.56));
  check('curve anamorphic NaN safe = 0.10', approx(c.cyberAnamorphicStrength(NaN, undefined), 0.10));
  check('curve CA day (0) = 0', approx(c.cyberChromaticAmount(0), 0));
  check('curve CA night (1) = 0.0026 (R7: 0.002)', approx(c.cyberChromaticAmount(1), 0.0026));
  let caNightMin = Infinity, caNightMax = -Infinity;
  for (let n = 0.6; n <= 1.0001; n += 0.05) {
    const v = c.cyberChromaticAmount(n);
    caNightMin = Math.min(caNightMin, v); caNightMax = Math.max(caNightMax, v);
  }
  check('curve CA night band inside [0.0008, 0.0026]', caNightMin >= 0.0008 - 1e-12 && caNightMax <= 0.0026 + 1e-12, `${caNightMin.toFixed(6)}..${caNightMax.toFixed(6)}`);
  check('curve tone day (0,0) = 0.12', approx(c.cyberToneWeight(0, 0), 0.12));
  check('curve tone night (1,0) = 1.0', approx(c.cyberToneWeight(1, 0), 1.0));
  check('curve scan day = 0', approx(c.cyberScanAmount(0, 0), 0));
  check('curve scan night = 0.014', approx(c.cyberScanAmount(1, 0), 0.014));
  check('curve scan worst-case spend <= 0.015', c.cyberScanAmount(1, 0) * 0.86 <= 0.015, `${(c.cyberScanAmount(1, 0) * 0.86).toFixed(4)}`);
  check('curve threshold day = 2.0', approx(c.cyberAnaThreshold(0, 0), 2.0));
  check('curve threshold night = 0.55 (R7: 0.8)', approx(c.cyberAnaThreshold(1, 0), 0.55));
}

// ── 2. construction: returned keys, pass order, uniforms, bloom untouched ───────────────────────
const r1 = makeRenderer(1);
const b1 = build(r1);
const { post, anamorphic } = b1;
const fu = post.final.uniforms;
{
  const keys = Object.keys(post).sort().join(',');
  check('returned keys = bloom,composer,final,fxaa,setSize,ssao', keys === 'bloom,composer,final,fxaa,setSize,ssao', keys);
  check('setSize is a function', typeof post.setSize === 'function');
  check('composer.passes length = 7 (ssao on; R8 adds no pass)', post.composer.passes.length === 7, String(post.composer.passes.length));
  check('pass[0] is the RenderPass scene', post.composer.passes[0].scene === b1.scene);
  check('pass[1] is post.ssao', post.composer.passes[1] === post.ssao && post.ssao !== null);
  check('pass[2] is post.bloom', post.composer.passes[2] === post.bloom);
  check('pass[3] is the AnamorphicPass', post.composer.passes[3] === anamorphic && anamorphic.isPass === true);
  check('pass[4] is post.final', post.composer.passes[4] === post.final);
  check('pass[6] is post.fxaa', post.composer.passes[6] === post.fxaa);
  check('anamorphic needsSwap = false', anamorphic.needsSwap === false);
  check('anamorphic blur passes = 4 (in 4..8)', anamorphic.blurPasses === 4, String(anamorphic.blurPasses));
  check('anamorphic targets are half-res 960x540', anamorphic.rtA.width === 960 && anamorphic.rtA.height === 540, `${anamorphic.rtA.width}x${anamorphic.rtA.height}`);
  check('anamorphic targets are half-float', anamorphic.rtA.texture.type === THREE.HalfFloatType && anamorphic.rtB.texture.type === THREE.HalfFloatType);
  check('bloom strength untouched (0.4)', post.bloom.strength === 0.4, String(post.bloom.strength));
  check('bloom radius untouched (0.55)', post.bloom.radius === 0.55, String(post.bloom.radius));
  check('bloom threshold untouched (1.5)', post.bloom.threshold === 1.5, String(post.bloom.threshold));

  for (const k of LEGACY_NUM) check(`legacy numeric uniform ${k}`, !!fu[k] && typeof fu[k].value === 'number', fu[k] ? String(fu[k].value) : 'missing');
  for (const k of LEGACY_V2) check(`legacy Vector2 uniform ${k}`, !!fu[k] && fu[k].value && fu[k].value.isVector2 === true && typeof fu[k].value.set === 'function');
  check('legacy uFlashCol is a Color', !!fu.uFlashCol && fu.uFlashCol.value.isColor === true);
  check('legacy uDirtTex is a Texture', !!fu.uDirtTex && fu.uDirtTex.value.isTexture === true);
  check('legacy tDiffuse uniform present', 'tDiffuse' in fu);
  for (const k of MAIN_WRITES_NUM) check(`main.js write ${k} present`, !!fu[k]);
  for (const k of DIRECTOR_WRITES) check(`director.js write ${k} present`, !!fu[k]);

  check('new uCyberCA default = 0', fu.uCyberCA && fu.uCyberCA.value === 0);
  check('new uCyberAna default = 0', fu.uCyberAna && fu.uCyberAna.value === 0);
  check('new tStreak points at a Texture', fu.tStreak && fu.tStreak.value && fu.tStreak.value.isTexture === true);
  check('day-initial uCaAmount = 0', fu.uCaAmount.value === 0);
  check('day-initial uAnaStrength = 0.1', fu.uAnaStrength.value === 0.1);
  check('day-initial uCyberTone = 0.12', fu.uCyberTone.value === 0.12);
  check('day-initial uScanAmt = 0', fu.uScanAmt.value === 0);
  check('day-initial uAnaThreshold = 2', fu.uAnaThreshold.value === 2);
  check('initial uAnaGate = 1', fu.uAnaGate.value === 1);

  const frag = post.final.material.fragmentShader;
  // uAnaThreshold is a bridge uniform: the AnamorphicPass reads it from this block each frame and
  // feeds it to its extract material (uThreshold), so FINAL itself does not need to declare it.
  const missing = Object.keys(fu).filter((k) => k !== 'uAnaThreshold' && !new RegExp(`\\b${k}\\b`).test(frag));
  check('every FINAL uniform besides the extract bridge is declared in the fragment shader', missing.length === 0, missing.join(','));
  // Reverse direction: a uniform the shader declares but the block lacks would upload undefined.
  const declared = [];
  for (const dm of frag.matchAll(/uniform\s+(?:sampler2D|float|vec2|vec3|vec4|mat3|mat4|int)\s+([^;]+);/g)) {
    for (const nm of dm[1].split(',')) declared.push(nm.trim());
  }
  const undeclaredInBlock = declared.filter((k) => !(k in fu));
  check('every uniform declared in FINAL exists in the uniform block', declared.length >= 28 && undeclaredInBlock.length === 0, `${declared.length} declared; missing: ${undeclaredInBlock.join(',')}`);
  const anaUni = Object.keys(anamorphic.extractMaterial.uniforms).sort().join(',');
  const blurUni = Object.keys(anamorphic.blurMaterial.uniforms).sort().join(',');
  check('extract material uniforms = tInput,uTexel,uThreshold', anaUni === 'tInput,uTexel,uThreshold', anaUni);
  check('blur material uniforms = tInput,uStep', blurUni === 'tInput,uStep', blurUni);
  check('FINAL consumes uCyberCA override', frag.includes('uCyberCA > 0.00001 ? uCyberCA : uCaAmount'));
  check('FINAL consumes uCyberAna override', frag.includes('uCyberAna > 0.0001 ? uCyberAna : uAnaStrength'));
  check('FINAL samples tStreak additively', frag.includes('texture2D(tStreak, uv).rgb * ana'));
  check('extract shader has soft threshold', anamorphic.extractMaterial.fragmentShader.includes('smoothstep(uThreshold, uThreshold * 1.45 + 0.06, lum)'));
  check('blur shader is 9-tap horizontal', anamorphic.blurMaterial.fragmentShader.includes('for (int i = -4; i <= 4; i++)') && anamorphic.blurMaterial.fragmentShader.includes('vUv.x + fi * uStep'));

  // no-ssao quality path still builds and keeps bloom/final in the same order around the streak pass
  const b0 = build(makeRenderer(1), { ssao: false });
  check('ssao-off: 6 passes, post.ssao null', b0.post.composer.passes.length === 6 && b0.post.ssao === null, String(b0.post.composer.passes.length));
  check('ssao-off: pass[1] is bloom, pass[2] anamorphic, pass[3] final', b0.post.composer.passes[1] === b0.post.bloom && b0.post.composer.passes[2] === b0.anamorphic && b0.post.composer.passes[3] === b0.post.final);
}

// ── 3. 120 frames through the real render hooks ─────────────────────────────────────────────────
const run1 = runFrames(post, anamorphic, r1, 120);
check('120 frames: no finite/range/identity problems', run1.problems.length === 0, run1.problems.slice(0, 4).join(' | '));
check('120 frames: derived values cover day→night→day', run1.minAna <= 0.10 + 1e-9 && run1.maxAna >= 0.75, `ana ${run1.minAna.toFixed(4)}..${run1.maxAna.toFixed(4)}; CA ${run1.minCA.toFixed(6)}..${run1.maxCA.toFixed(6)}`);
check('120 frames: uniform key count stable', run1.baseKeys === Object.keys(fu).length, String(run1.baseKeys));
check('120 frames: pass count stable', run1.basePasses === post.composer.passes.length && post.composer.passes.length === 7, String(run1.basePasses));
check('120 frames: fake renderer saw one draw per fullscreen quad (R8 adds none)', r1.draws === 120 * (4 + 1 + 1), `draws=${r1.draws}`);

// exact night / day hand-off through the hook
{
  fu.uNight.value = 1; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('night sync: uCaAmount=0.0026, uCyberTone=1, uScanAmt=0.014, uAnaStrength=0.8, uAnaThreshold=0.55 (R8 values)',
    approx(fu.uCaAmount.value, 0.0026) && approx(fu.uCyberTone.value, 1) && approx(fu.uScanAmt.value, 0.014) && approx(fu.uAnaStrength.value, 0.8) && approx(fu.uAnaThreshold.value, 0.55),
    `${fu.uCaAmount.value},${fu.uCyberTone.value},${fu.uScanAmt.value},${fu.uAnaStrength.value},${fu.uAnaThreshold.value}`);
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('day sync: uCaAmount=0, uScanAmt=0, uAnaStrength=0.1, uCyberTone=0.12, uAnaThreshold=2',
    fu.uCaAmount.value === 0 && fu.uScanAmt.value === 0 && fu.uAnaStrength.value === 0.1 && fu.uCyberTone.value === 0.12 && fu.uAnaThreshold.value === 2,
    `${fu.uCaAmount.value},${fu.uScanAmt.value},${fu.uAnaStrength.value},${fu.uCyberTone.value},${fu.uAnaThreshold.value}`);
  // NaN resilience: a bad caller write must not poison the derived uniforms
  fu.uNight.value = NaN; fu.uStorm.value = NaN;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('NaN night/storm falls back to day values', fu.uAnaStrength.value === 0.1 && fu.uCaAmount.value === 0 && fu.uScanAmt.value === 0 && fu.uCyberTone.value === 0.12);
  // Performance degrade switch: disabling the AnamorphicPass must gate the stored streak to zero.
  fu.uNight.value = 1; fu.uStorm.value = 0;
  anamorphic.enabled = false;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('anamorphic disabled => uAnaGate = 0', fu.uAnaGate.value === 0 && fu.uAnaStrength.value === 0.8);
  anamorphic.enabled = true;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('anamorphic re-enabled => uAnaGate = 1', fu.uAnaGate.value === 1);
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
}

// ── 4. determinism: second build draws the same dirt canvas and the same 120-frame log ──────────
{
  const r2 = makeRenderer(1);
  const b2 = build(r2);
  check('dirt canvas drawn exactly once per createPost', canvases.length === 3, String(canvases.length));
  check('dirt canvas ops bit-identical across createPost calls', JSON.stringify(canvases[0].ops) === JSON.stringify(canvases[2].ops), `${canvases[0].ops.length} ops`);
  check('FINAL shader source identical across builds', b1.post.final.material.fragmentShader === b2.post.final.material.fragmentShader);
  const run2 = runFrames(b2.post, b2.anamorphic, r2, 120);
  check('120-frame derived-value log identical across two builds', JSON.stringify(run1.log) === JSON.stringify(run2.log));
  check('second build 120 frames clean', run2.problems.length === 0, run2.problems.slice(0, 3).join(' | '));
}

// ── 5. setSize at pixelRatio 1.25 ───────────────────────────────────────────────────────────────
{
  const r = makeRenderer(1.25);
  const b = build(r, { w: 1920, h: 1080 });
  const p = b.post, a = b.anamorphic, u = p.final.uniforms;
  check('initial half-res targets follow pixelRatio 1.25', a.rtA.width === Math.round(1920 * 1.25 * 0.5) && a.rtA.height === Math.round(1080 * 1.25 * 0.5), `${a.rtA.width}x${a.rtA.height}`);
  p.setSize(1600, 900);
  check('setSize: composer buffer = 1600*1.25 x 900*1.25', p.composer.renderTarget1.width === 2000 && p.composer.renderTarget1.height === 1125, `${p.composer.renderTarget1.width}x${p.composer.renderTarget1.height}`);
  check('setSize: anamorphic targets = 1000x563', a.rtA.width === 1000 && a.rtA.height === 563 && a.rtB.width === 1000 && a.rtB.height === 563, `${a.rtA.width}x${a.rtA.height}`);
  check('setSize: uRes = physical buffer size', u.uRes.value.x === 2000 && u.uRes.value.y === 1125, `${u.uRes.value.x},${u.uRes.value.y}`);
  check('setSize: extract texel = 1/2000, 1/1125', approx(a.extractMaterial.uniforms.uTexel.value.x, 1 / 2000) && approx(a.extractMaterial.uniforms.uTexel.value.y, 1 / 1125));
  check('setSize: depthTexture images republished to 2000x1125',
    p.composer.renderTarget1.depthTexture.image.width === 2000 && p.composer.renderTarget1.depthTexture.image.height === 1125 &&
    p.composer.renderTarget2.depthTexture.image.width === 2000 && p.composer.renderTarget2.depthTexture.image.height === 1125);
}

// ── 6. Round 8 additions: cross starburst + stronger split-tone + CA cap ─────────────────────────
{
  const c = mod;
  check('R8 curve starburst day (0,0) = 0', c.cyberStarburstAmount(0, 0) === 0);
  check('R8 curve starburst night (1,0) = 0.62', approx(c.cyberStarburstAmount(1, 0), 0.62));
  check('R8 curve starburst (0.8,0) = 0.59', approx(c.cyberStarburstAmount(0.8, 0), 0.62 * 0.9514074074, 1e-6), String(c.cyberStarburstAmount(0.8, 0)));
  check('R8 curve starburst storm damp (1,1) = 0.372', approx(c.cyberStarburstAmount(1, 1), 0.372));
  check('R8 curve starburst NaN safe = 0', c.cyberStarburstAmount(NaN, undefined) === 0);
  check('R8 curve starburst threshold night clear = 2.2 linear', approx(c.cyberStarburstThreshold(1, 0), 2.2));
  check('R8 curve starburst threshold day = 3.6', approx(c.cyberStarburstThreshold(0, 0), 3.6));
  check('R8 curve starburst threshold storm (1,1) = 2.86', approx(c.cyberStarburstThreshold(1, 1), 2.2 * 1.3));
  check('R8 STARBURST_STEP export = 0.0075', c.STARBURST_STEP === 0.0075);
  let anMin = Infinity, anMax = -Infinity;
  for (let n = 0.6; n <= 1.0001; n += 0.05) { const v = c.cyberAnamorphicStrength(n, 0); anMin = Math.min(anMin, v); anMax = Math.max(anMax, v); }
  check('R8 anamorphic night band 0.6–1.0 inside [0.40, 0.80]', anMin >= 0.40 - 1e-9 && anMax <= 0.80 + 1e-9, `${anMin.toFixed(4)}..${anMax.toFixed(4)}`);
  check('R8 threshold night band reaches 0.55 at n=1', approx(c.cyberAnaThreshold(1, 0), 0.55));

  check('R8 new uStarAmt default = 0', fu.uStarAmt && fu.uStarAmt.value === 0);
  check('R8 new uStarThr default = 3.6 (day)', fu.uStarThr && approx(fu.uStarThr.value, 3.6));
  check('R8 new uStarStep default = STARBURST_STEP', fu.uStarStep && approx(fu.uStarStep.value, c.STARBURST_STEP, 0));
  check('R8 new uCyberStar default = 0 (auto)', fu.uCyberStar && fu.uCyberStar.value === 0);

  const frag = post.final.material.fragmentShader;
  const sb = frag.indexOf('// R8-STAR-BEGIN');
  const se = frag.indexOf('// R8-STAR-END');
  const starBlock = sb >= 0 && se > sb ? frag.slice(sb, se) : '';
  check('R8 FINAL has the R8-STAR block', starBlock.length > 0, `${starBlock.length} chars`);
  const starTaps = (starBlock.match(/texture2D\s*\(/g) || []).length;
  check('R8 starburst uses exactly 2 texture2D taps (<= 2 full-frame samples)', starTaps === 2, String(starTaps));
  check('R8 starburst taps both read the bloomed frame tDiffuse', (starBlock.match(/texture2D\(tDiffuse/g) || []).length === 2);
  check('R8 starburst taps are vertical offsets (+/- uStarStep on UV-y)',
    starBlock.includes('vec2 sOff = vec2(0.0, uStarStep);') && starBlock.includes('clamp(uv + sOff, 0.001, 0.999)') && starBlock.includes('clamp(uv - sOff, 0.001, 0.999)'));
  check('R8 starburst is gated on the derived weight (day weight 0 => the taps are not fetched)', starBlock.includes('if (star > 0.0001){'));
  check('R8 starburst consumes uCyberStar override (0 auto / >0 pin / <0 off)',
    frag.includes('uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt)'));
  check('R8 starburst luminance gate smoothstep uses uStarThr', starBlock.includes('smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lUp)') && starBlock.includes('smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lDn)'));
  check('R8 starburst adds emitter hue + cool-white lens tint', starBlock.includes('sHi * 0.22 + vec3(0.72, 0.88, 1.00) * (sSum * 0.16)'));
  check('R8 FINAL total tDiffuse taps = 6 (R7 had 4: centre, 2 CA, 1 god-ray; +2 starburst)',
    (frag.match(/texture2D\(tDiffuse/g) || []).length === 6, String((frag.match(/texture2D\(tDiffuse/g) || []).length));

  check('R8 split-tone: deeper cyan-blue shadows (cool 0.73, 1.015, 1.33)', frag.includes('vec3 cool = vec3(0.73, 1.015, 1.33);'));
  check('R8 split-tone: harder magenta / amber highlights', frag.includes('vec3 hot = mix(vec3(1.19, 0.82, 1.24), vec3(1.18, 0.98, 0.70), smoothstep(0.52, 0.92, warmPix));'));
  check('R8 split-tone: shadow 0.98 / highlight 0.92 weights', frag.includes('0.98 * shW * uCyberTone') && frag.includes('0.92 * hiW * uCyberTone'));
  check('R8 split-tone: deeper indigo floor + crushed-toe lift', frag.includes('vec3(0.0006, 0.0028, 0.0110)') && frag.includes('vec3(0.0000, 0.0006, 0.0030)'));
  check('R8 split-tone: wider shadow mask (0.015, 0.34)', frag.includes('float shW = 1.0 - smoothstep(0.015, 0.34, cLum);'));

  check('R8 CA radial term preserved (0.5 + r2 * 2.5)', frag.includes('caAmt * (0.5 + r2 * 2.5) * (1.0 - 0.35 * uStorm)'));
  check('R7/R8 scanline spend factors unchanged (0.72 darken + 0.28 holo noise)',
    frag.includes('uScanAmt * 0.72 * sl * roll') && frag.includes('holo * uScanAmt * 0.28'));

  // 120-frame ranges for the new uniforms + exact night hand-off
  check('120 frames: starburst amount covers 0..0.62', run1.minStar === 0 && run1.maxStar >= 0.61, `${run1.minStar}..${run1.maxStar.toFixed(4)}`);
  check('120 frames: starburst threshold stays in 2.2..4.1 (day 3.6, storm x1.3)', run1.minStarThr >= 2.2 - 1e-9 && run1.maxStarThr <= 4.1 + 1e-9, `${run1.minStarThr.toFixed(4)}..${run1.maxStarThr.toFixed(4)}`);

  fu.uNight.value = 1; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R8 night sync: uStarAmt=0.62, uStarThr=2.2', approx(fu.uStarAmt.value, 0.62) && approx(fu.uStarThr.value, 2.2), `${fu.uStarAmt.value},${fu.uStarThr.value}`);
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R8 day sync: uStarAmt=0, uStarThr=3.6', fu.uStarAmt.value === 0 && approx(fu.uStarThr.value, 3.6), `${fu.uStarAmt.value},${fu.uStarThr.value}`);
  fu.uNight.value = NaN; fu.uStorm.value = NaN;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R8 NaN night/storm: uStarAmt=0, uStarThr=3.6', fu.uStarAmt.value === 0 && approx(fu.uStarThr.value, 3.6));
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R8 uCyberStar / uStarStep survive a sync frame untouched', fu.uCyberStar.value === 0 && fu.uStarStep.value === c.STARBURST_STEP);
}

// ── summary ─────────────────────────────────────────────────────────────────────────────────────
fs.rmSync(TMP, { recursive: true, force: true });
for (const l of out) console.log(l);
console.log('');
console.log(JSON.stringify({ selftest: 'm11 post.js v2', pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));
process.exit(failCount === 0 ? 0 : 1);
