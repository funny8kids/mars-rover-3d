#!/usr/bin/env node
// glsl_validate.mjs (R10 v3) — compile sky_holo.js v3's six shader pairs as ESSL 1.00 with
// glslangValidator (three r169 ShaderMaterial prefix) + contract lint (uniforms bidirectional,
// varyings, no GLSL3-only syntax, show/program tokens, R9 baseline anchors preserved).
// Usage: node scripts/glsl_validate.mjs [--out ../audits/glsl_validate.json]
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';
import { createSkyHolo, SKY_HOLO_MOTIFS } from '../out/sky_holo.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'glsl_validate.json');
const tmpDir = path.join(HERE, '..', 'audits', 'glsl_tmp');
mkdirSync(path.dirname(outFile), { recursive: true });
mkdirSync(tmpDir, { recursive: true });
const GLSLANG = existsSync('/opt/math/bin/glslangValidator') ? '/opt/math/bin/glslangValidator' : 'glslangValidator';

const VERT_PRELUDE = `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME sky_holo
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
`;
const FRAG_PRELUDE = `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME sky_holo
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
`;
function stripComments(src) {
  return src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');
}
function declared(src, kind) {
  const out = [];
  const re = new RegExp(`^\\s*${kind}\\s+(?:highp\\s+|mediump\\s+|lowp\\s+)?(\\w+)\\s+(\\w+)\\s*;`, 'gm');
  let m; const code = stripComments(src);
  while ((m = re.exec(code))) out.push(m[2]);
  return out;
}
const holo = createSkyHolo(null);
const targets = holo.materials.map((mat, i) => [holo.poses[i].key, mat]);
const results = []; let failed = 0;
for (const [name, mat] of targets) {
  const pair = [];
  for (const [stage, src, prelude] of [['vert', mat.vertexShader, VERT_PRELUDE], ['frag', mat.fragmentShader, FRAG_PRELUDE]]) {
    const file = path.join(tmpDir, `${name}.${stage}`);
    writeFileSync(file, prelude + src);
    const r = spawnSync(GLSLANG, ['-S', stage === 'vert' ? 'vert' : 'frag', file], { encoding: 'utf8' });
    const ok = r.status === 0;
    if (!ok) failed++;
    pair.push({ stage, ok, status: r.status, log: (r.stdout + r.stderr).trim(), bytes: prelude.length + src.length });
  }
  results.push({ name, ok: pair.every(p => p.ok), stages: pair });
}
const lint = [];
const okLint = (cond, msg) => { lint.push({ ok: !!cond, msg }); if (!cond) failed++; };
const mat0 = holo.materials[0];
const vsUniforms = new Set(declared(mat0.vertexShader, 'uniform'));
const vsVarying = declared(mat0.vertexShader, 'varying').slice().sort();
const vsAttribs = declared(mat0.vertexShader, 'attribute');
for (const [name, mat] of targets) {
  const codeV = stripComments(mat.vertexShader);
  const codeF = stripComments(mat.fragmentShader);
  okLint(/gl_Position\s*=/.test(codeV), `${name}: vertex writes gl_Position`);
  okLint(/gl_FragColor\s*=/.test(codeF), `${name}: fragment writes gl_FragColor`);
  okLint(!/(?<![\w.])texture\s*\(/.test(codeV + codeF), `${name}: no GLSL3 texture()`);
  okLint(!/^\s*(in|out)\s+\w/m.test(codeV + codeF), `${name}: no in/out qualifiers`);
  okLint(!/\[/.test(codeV + codeF), `${name}: no arrays`);
  okLint(!/\bfor\s*\(/.test(codeV + codeF) && !/\bwhile\s*\(/.test(codeV + codeF), `${name}: no loops`);
  const fUniforms = declared(mat.fragmentShader, 'uniform');
  const keys = Object.keys(mat.uniforms);
  const all = new Set([...vsUniforms, ...fUniforms]);
  okLint(fUniforms.length === new Set(fUniforms).size, `${name}: no duplicate fragment uniforms`);
  for (const u of all) okLint(keys.includes(u), `${name}: uniform ${u} declared in GLSL and present in material.uniforms`);
  for (const k of keys) okLint(all.has(k), `${name}: material.uniforms.${k} is used by the shader`);
  const fVarying = declared(mat.fragmentShader, 'varying').slice().sort();
  okLint(fVarying.join(',') === vsVarying.join(','), `${name}: FS varyings [${fVarying}] == VS varyings [${vsVarying}]`);
  okLint(vsAttribs.length === 0, `${name}: no custom attributes (uses built-in position only)`);
  for (const v of fVarying) {
    okLint(new RegExp(`\\b${v}\\s*=`).test(codeV), `${name}: VS assigns varying ${v}`);
    okLint(new RegExp(`\\b${v}\\b`).test(codeF), `${name}: FS reads varying ${v}`);
  }
}
okLint(holo.materials.length === 6, 'six hologram materials (4 R9 + 2 low)');
okLint(holo.materials.every(m => m.vertexShader === mat0.vertexShader), 'all six holograms share one vertex shader');
okLint(holo.materials.every(m => Object.keys(m.uniforms).sort().join(',') === Object.keys(mat0.uniforms).sort().join(',')), 'all six materials expose the same uniform set');
okLint(holo.materials.every(m => m.transparent && m.blending === THREE.AdditiveBlending && m.depthWrite === false && m.depthTest === true && m.fog === false && m.side === THREE.DoubleSide), 'material state: transparent+Additive+depthWrite:false+depthTest:true+fog:false+DoubleSide');
const R9_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh'];
for (const [name, mat] of targets) {
  const codeF = stripComments(mat.fragmentShader);
  for (const k of R9_KEYS) okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, k), `${name}: R9 material.uniforms.${k} exists`);
  okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, 'uShowProg'), `${name}: v3 material.uniforms.uShowProg exists`);
  okLint(/\(1\.0\s*\+\s*0\.6\s*\*\s*uShow\)/.test(codeF), `${name}: brightness factor (1.0 + 0.6 * uShow)`);
  okLint(/uShowT\s*\*/.test(codeF), `${name}: motion driven by the show-accelerated clock uShowT`);
  okLint(/\buShow\b/.test(codeF) && /\buShowPh\b/.test(codeF) && /\buShowProg\b/.test(codeF), `${name}: show level + phase + program read`);
  okLint(/showProgMain\s*\(/.test(codeF) && /showProgAccent\s*\(/.test(codeF), `${name}: program palette helpers used`);
}
okLint(holo.materials.every(m => m.uniforms.uShow.value === 0 && m.uniforms.uShowPh.value === 0 && m.uniforms.uShowProg.value === 0 && m.uniforms.uShowT.value === 0), 'initial show uniforms == 0 (baseline)');
okLint(holo.poses.length === 6 && holo.poses[0].x === -300 && holo.poses[0].y === 1080 && holo.poses[1].y === 560 && holo.poses[2].z === 330 && holo.poses[3].x === 170, 'R8/R9 four anchors unchanged');
okLint(holo.poses[4].y >= 180 && holo.poses[4].y <= 360 && holo.poses[5].y >= 180 && holo.poses[5].y <= 360, 'v3 low anchors y in [180, 360]');
const lowR = stripComments(holo.materials[4].fragmentShader);
const bandR = stripComments(holo.materials[5].fragmentShader);
okLint(/uShowProg/.test(lowR) && /showProgMain\s*\(/.test(lowR), 'lowring: program palette wired');
okLint(/uShowProg/.test(bandR) && /showProgMain\s*\(/.test(bandR), 'band: program palette wired');
okLint(/72\.0\s*\+\s*24\.0\s*\*\s*pB\s*\*\s*uShow\s*\+\s*48\.0\s*\*\s*pC\s*\*\s*uShow/.test(lowR), 'lowring: program sector counts 72/96/120');
okLint(/60\.0\s*\+\s*30\.0\s*\*\s*pB\s*\*\s*uShow\s*\+\s*60\.0\s*\*\s*pC\s*\*\s*uShow/.test(bandR), 'band: program column counts 60/90/120');
// ── v4 (Round 11) lint: uEnhance uniform + gated programme emblem blocks + motif table mirror ──
for (const [name, mat] of targets) {
  const codeF = stripComments(mat.fragmentShader);
  okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, 'uEnhance'), `${name}: v4 material.uniforms.uEnhance exists`);
  okLint(mat.uniforms.uEnhance.value === 0, `${name}: initial uEnhance == 0 (R10 default exact)`);
  okLint(/uniform\s+float\s+uEnhance\s*;/.test(codeF), `${name}: FS declares uniform float uEnhance`);
  okLint(/if\s*\(\s*uEnhance\s*>\s*0\.001\s*\)/.test(codeF), `${name}: v4 enhance block gated by if (uEnhance > 0.001)`);
  okLint(/aaBand\s*\(/.test(codeF), `${name}: v4 aaBand motif AA helper available`);
}
const lowV4 = stripComments(holo.materials[4].fragmentShader);
const bandV4 = stripComments(holo.materials[5].fragmentShader);
const haloV4 = stripComments(holo.materials[0].fragmentShader);
const sphereV4 = stripComments(holo.materials[1].fragmentShader);
const bannerV4 = stripComments(holo.materials[2].fragmentShader);
const runeV4 = stripComments(holo.materials[3].fragmentShader);
okLint(/nMot\s*=\s*24\.0\s*-\s*4\.0\s*\*\s*eB\s*-\s*8\.0\s*\*\s*eC/.test(lowV4)
  && /hwF\s*=\s*0\.300\s*-\s*0\.050\s*\*\s*eB\s*-\s*0\.100\s*\*\s*eC/.test(lowV4),
  'lowring: v4 motif counts/halfWidth (24/20/16, 0.300/0.250/0.200) match SKY_HOLO_MOTIFS');
okLint(/nMot\s*=\s*24\.0\s*-\s*4\.0\s*\*\s*eB\s*-\s*8\.0\s*\*\s*eC/.test(bandV4)
  && /hwF\s*=\s*0\.300\s*-\s*0\.050\s*\*\s*eB\s*-\s*0\.100\s*\*\s*eC/.test(bandV4),
  'band: v4 motif counts/halfWidth (24/20/16, 0.300/0.250/0.200) match SKY_HOLO_MOTIFS');
okLint(/crest\s*\*\s*eA\s*\+\s*bolt\s*\*\s*eB\s*\+\s*crown\s*\*\s*eC/.test(lowV4), 'lowring: A crest / B bolt / C crown blend');
okLint(/tide\s*\*\s*eA\s*\+\s*bolt\s*\*\s*eB\s*\+\s*crown\s*\*\s*eC/.test(bandV4), 'band: A tide / B bolt / C crown blend');
okLint(/uEnhance\s*\*\s*uShow/.test(haloV4) && /uEnhance\s*\*\s*uShow/.test(sphereV4)
  && /uEnhance\s*\*\s*uShow/.test(bannerV4) && /uEnhance\s*\*\s*uShow/.test(runeV4),
  'high four: programme seals are uEnhance * uShow (zero at baseline)');
okLint(/eGain\s*=\s*uEnhance\s*\*\s*\(\s*0\.25\s*\+\s*0\.75\s*\*\s*uShow\s*\)/.test(lowV4)
  && /eGain\s*=\s*uEnhance\s*\*\s*\(\s*0\.25\s*\+\s*0\.75\s*\*\s*uShow\s*\)/.test(bandV4),
  'lowring/band: eGain = uEnhance * (0.25 + 0.75*uShow) (subtle night lift, full show weight)');
okLint(/col\s*\*=\s*1\.0\s*-\s*0\.12\s*\*\s*clamp\(uEnhance,\s*0\.0,\s*1\.0\)\s*\*\s*\(\s*1\.0\s*-\s*clamp\(uShow,\s*0\.0,\s*1\.0\)\s*\)/.test(lowV4)
  && /col\s*\*=\s*1\.0\s*-\s*0\.12\s*\*\s*clamp\(uEnhance,\s*0\.0,\s*1\.0\)\s*\*\s*\(\s*1\.0\s*-\s*clamp\(uShow,\s*0\.0,\s*1\.0\)\s*\)/.test(bandV4),
  'lowring/band: contrast rebalance dims diffuse fill 12 % at night, 0 % at full show (net night energy neutral)');
okLint(/emblem\s*\*\s*eGain\s*\*\s*0\.78/.test(lowV4) && /rim\s*\*\s*eGain\s*\*\s*0\.48/.test(lowV4)
  && /emblem\s*\*\s*eGain\s*\*\s*0\.94/.test(bandV4) && /bracket\s*\*\s*mClamp\s*\*\s*eGain\s*\*\s*0\.38/.test(bandV4),
  'lowring/band: emblem/rim/bracket gains match v4 (0.78/0.48, 0.94/0.38)');
okLint(Array.isArray(SKY_HOLO_MOTIFS) && SKY_HOLO_MOTIFS.length === 3
  && JSON.stringify(SKY_HOLO_MOTIFS.map(m => [m.lowring.count, m.lowring.halfWidth])) === JSON.stringify([[24, 0.300], [20, 0.250], [16, 0.200]])
  && JSON.stringify(SKY_HOLO_MOTIFS.map(m => [m.band.count, m.band.halfWidth])) === JSON.stringify([[24, 0.300], [20, 0.250], [16, 0.200]]),
  'SKY_HOLO_MOTIFS table frozen values match shader constants');
holo.dispose();
try { rmSync(tmpDir, { recursive: true, force: true }); } catch { /* ignore */ }
const report = {
  validator: 'glslangValidator (ESSL 1.00 + three r169 ShaderMaterial prefix)',
  ok: failed === 0, failed, shaders: results,
  lint: { ok: lint.every(l => l.ok), total: lint.length, passed: lint.filter(l => l.ok).length, checks: lint },
};
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const r of results) for (const s of r.stages) console.log(`${s.ok ? 'PASS' : 'FAIL'}  ${r.name}.${s.stage} (${s.bytes} B)${s.ok ? '' : '\n' + s.log}`);
for (const l of lint) if (!l.ok) console.log('LINT FAIL:', l.msg);
console.log(`GLSL ${failed === 0 ? 'PASS' : 'FAIL'}: ${results.length} shader pairs, ${lint.filter(l => l.ok).length}/${lint.length} lint checks, ${failed} failures`);
process.exit(failed ? 1 : 0);
