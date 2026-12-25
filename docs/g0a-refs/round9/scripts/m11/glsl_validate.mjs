#!/usr/bin/env node
// glsl_validate.mjs (R9 v2) — compile sky_holo.js's shader pairs as ESSL 1.00 with glslangValidator,
// wrapped in the same prefix three.js r169 prepends to a non-raw ShaderMaterial (minus lighting /
// fog chunks, which this module never uses). Also lints the module contract:
//   * uniforms declared in GLSL <-> material.uniforms (bidirectional, no dead/undeclared name)
//   * varyings declared in the vertex shader == varyings declared in the fragment shader
//   * no GLSL3-only syntax (texture(), in/out declarations, arrays, loops)
// v2 additions: the show layer (uShow/uShowT/uShowPh) is declared <-> material.uniforms on all
// four materials, the brightness factor (1.0 + 0.6 * uShow) is present in every fragment shader,
// show-only layers are gated by uShow, and R8 baseline tokens are still intact.
// Usage: node scripts/glsl_validate.mjs [--out ../audits/glsl_validate.json]
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';
import { createSkyHolo } from '../out/sky_holo.js';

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
  // kind: 'uniform' | 'varying' | 'attribute'
  const out = [];
  const re = new RegExp(`^\\s*${kind}\\s+(?:highp\\s+|mediump\\s+|lowp\\s+)?(\\w+)\\s+(\\w+)\\s*;`, 'gm');
  let m;
  const code = stripComments(src);
  while ((m = re.exec(code))) out.push(m[2]);
  return out;
}

const holo = createSkyHolo(null);
const targets = holo.materials.map((mat, i) => [holo.poses[i].key, mat]);
const results = [];
let failed = 0;

for (const [name, mat] of targets) {
  const pair = [];
  for (const [stage, src, prelude] of [
    ['vert', mat.vertexShader, VERT_PRELUDE],
    ['frag', mat.fragmentShader, FRAG_PRELUDE],
  ]) {
    const file = path.join(tmpDir, `${name}.${stage}`);
    writeFileSync(file, prelude + src);
    const r = spawnSync(GLSLANG, ['-S', stage === 'vert' ? 'vert' : 'frag', file], { encoding: 'utf8' });
    const ok = r.status === 0;
    if (!ok) failed++;
    pair.push({ stage, ok, status: r.status, log: (r.stdout + r.stderr).trim() });
  }
  results.push({ name, ok: pair.every(p => p.ok), stages: pair });
}

// ── contract lint ─────────────────────────────────────────────────────────────────────────────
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
  // every non-prelude varying must be written by the vertex shader
  for (const v of fVarying) {
    okLint(new RegExp(`\\b${v}\\s*=`).test(codeV), `${name}: VS assigns varying ${v}`);
    okLint(new RegExp(`\\b${v}\\b`).test(codeF), `${name}: FS reads varying ${v}`);
  }
}

// Every shader pair shares the same vertex shader text and uniform key set.
okLint(holo.materials.every(m => m.vertexShader === mat0.vertexShader), 'all four holograms share one vertex shader');
okLint(holo.materials.every(m => Object.keys(m.uniforms).sort().join(',') === Object.keys(mat0.uniforms).sort().join(',')), 'all four materials expose the same uniform set');
okLint(holo.materials.every(m => m.transparent && m.blending === THREE.AdditiveBlending && m.depthWrite === false && m.depthTest === true && m.fog === false && m.side === THREE.DoubleSide), 'material state: transparent+Additive+depthWrite:false+depthTest:true+fog:false+DoubleSide');

// ── v2 show-layer contract ───────────────────────────────────────────────────────────────────
const SHOW_KEYS = ['uShow', 'uShowT', 'uShowPh'];
for (const [name, mat] of targets) {
  const codeF = stripComments(mat.fragmentShader);
  for (const k of SHOW_KEYS) okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, k), `${name}: material.uniforms.${k} exists`);
  okLint(/\(1\.0\s*\+\s*0\.6\s*\*\s*uShow\)/.test(codeF), `${name}: brightness factor (1.0 + 0.6 * uShow)`);
  okLint(/uShowT\s*\*/.test(codeF), `${name}: motion driven by the show-accelerated clock uShowT`);
  okLint(/\buShow\b/.test(codeF) && /\buShowPh\b/.test(codeF), `${name}: show level + phase read`);
  okLint(!/\bgl_FragColor\s*=\s*vec4\(col\s*\*\s*\(uLevel\s*\*\s*fl\s*\*?\s*[^)]*\)\s*,\s*1\.0\)/.test(codeF) || /\(1\.0\s*\+\s*0\.6\s*\*\s*uShow\)/.test(codeF), `${name}: final output carries the show brightness`);
}
for (const k of SHOW_KEYS) okLint(holo.materials.every(m => m.uniforms[k] && m.uniforms[k].value === 0), `initial ${k} == 0 (baseline)`);
// R8 anchors must survive the v2 edit (geometry/positions untouched)
okLint(holo.poses.length === 4 && holo.poses[0].x === -300 && holo.poses[1].y === 560 && holo.poses[2].z === 330 && holo.poses[3].x === 170, 'R8 anchors unchanged');

holo.dispose();
try { rmSync(tmpDir, { recursive: true, force: true }); } catch { /* ignore */ }

const report = {
  validator: 'glslangValidator (ESSL 1.00 + three r169 ShaderMaterial prefix)',
  ok: failed === 0, failed,
  shaders: results,
  lint: { ok: lint.every(l => l.ok), total: lint.length, passed: lint.filter(l => l.ok).length, checks: lint },
};
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const r of results) {
  for (const s of r.stages) console.log(`${s.ok ? 'PASS' : 'FAIL'}  ${r.name}.${s.stage}${s.ok ? '' : '\n' + s.log}`);
}
for (const l of lint) if (!l.ok) console.log('LINT FAIL:', l.msg);
console.log(`GLSL ${failed === 0 ? 'PASS' : 'FAIL'}: ${results.length} shader pairs, ${lint.filter(l => l.ok).length}/${lint.length} lint checks, ${failed} failures`);
process.exit(failed ? 1 : 0);
