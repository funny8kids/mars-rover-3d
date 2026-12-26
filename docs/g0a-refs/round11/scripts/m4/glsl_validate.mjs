#!/usr/bin/env node
// scripts/glsl_validate.mjs — compile fireworks.js's shader pair as ESSL 1.00 with
// glslangValidator (wrapped in the same prefix three.js r169 prepends to a non-raw
// ShaderMaterial) and lint the module contract:
//   * uniforms declared in GLSL <-> material.uniforms (bidirectional)
//   * varyings declared in the vertex shader == varyings declared in the fragment shader
//   * custom vertex attributes exist on the geometry
//   * no GLSL3-only syntax (texture(), in/out qualifiers, arrays, loops)
//   * required uniforms present: uTime uShowT uProgram uShow uLevel uNight uStorm uSize uTrail uGain uHalo
//   * material state: transparent + AdditiveBlending + depthWrite:false + depthTest:true +
//     fog:false + DoubleSide + toneMapped:false; 1 material / 1 draw / <= 8000 tris / 0 textures
// Usage: node scripts/glsl_validate.mjs [--out ../audits/glsl_validate.json]
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'glsl_validate.json');
const tmpDir = path.join(HERE, '..', 'audits', 'glsl_tmp');
mkdirSync(path.dirname(outFile), { recursive: true });
mkdirSync(tmpDir, { recursive: true });

const { createFireworks, FIREWORKS_BUDGET } = await import(pathToFileURL(path.join(HERE, '..', 'out', 'fireworks.js')).href);
const GLSLANG = existsSync('/opt/math/bin/glslangValidator') ? '/opt/math/bin/glslangValidator' : 'glslangValidator';

const VERT_PRELUDE = `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME Fireworks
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
#define SHADER_NAME Fireworks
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
  let m;
  const code = stripComments(src);
  while ((m = re.exec(code))) out.push(m[2]);
  return out;
}

const fw = createFireworks(null, { pixelRatio: 1 });
const mat = fw.materials[0];
const results = [];
let failed = 0;

for (const [stage, src, prelude] of [
  ['vert', mat.vertexShader, VERT_PRELUDE],
  ['frag', mat.fragmentShader, FRAG_PRELUDE],
]) {
  const file = path.join(tmpDir, `fireworks.${stage}`);
  writeFileSync(file, prelude + src);
  const r = spawnSync(GLSLANG, ['-S', stage, file], { encoding: 'utf8' });
  const ok = r.status === 0;
  if (!ok) failed++;
  results.push({ stage, ok, status: r.status, log: ((r.stdout || '') + (r.stderr || '')).trim() });
}

// ── contract lint ─────────────────────────────────────────────────────────────────────────────
const lint = [];
const okLint = (cond, msg) => { lint.push({ ok: !!cond, msg }); if (!cond) failed++; };

const codeV = stripComments(mat.vertexShader);
const codeF = stripComments(mat.fragmentShader);
const vsUniforms = declared(mat.vertexShader, 'uniform');
const fsUniforms = declared(mat.fragmentShader, 'uniform');
const vsVarying = declared(mat.vertexShader, 'varying').slice().sort();
const fsVarying = declared(mat.fragmentShader, 'varying').slice().sort();
const vsAttribs = declared(mat.vertexShader, 'attribute').slice().sort();
const uniKeys = Object.keys(mat.uniforms).slice().sort();
const allUniforms = Array.from(new Set([...vsUniforms, ...fsUniforms])).sort();

okLint(mat instanceof THREE.ShaderMaterial, 'material is a THREE.ShaderMaterial');
okLint(mat.transparent === true && mat.blending === THREE.AdditiveBlending && mat.depthWrite === false
  && mat.depthTest === true && mat.fog === false && mat.side === THREE.DoubleSide
  && mat.toneMapped === false,
  'material state: transparent+Additive+depthWrite:false+depthTest:true+fog:false+DoubleSide+toneMapped:false');
okLint(fw.materials.length === 1 && fw.counts.draws === 1 && fw.counts.maxDraws <= FIREWORKS_BUDGET.maxDraws,
  `single material / 1 draw (counts.draws=${fw.counts.draws} <= ${FIREWORKS_BUDGET.maxDraws})`);
okLint(fw.counts.tris <= FIREWORKS_BUDGET.maxTris && fw.counts.tris > 0,
  `tris ${fw.counts.tris} <= ${FIREWORKS_BUDGET.maxTris}`);
okLint(!Object.keys(mat).includes('map') && mat.map === undefined, 'material has no map');
okLint(!/sampler2D|samplerCube|\btexture\s*\(/.test(codeV + codeF), 'GLSL: no texture / sampler');
okLint(/gl_Position\s*=/.test(codeV), 'vertex writes gl_Position');
okLint(/gl_FragColor\s*=/.test(codeF), 'fragment writes gl_FragColor');
okLint(!/^\s*(in|out)\s+\w/m.test(codeV + codeF), 'no in/out qualifiers');
okLint(!/\[/.test(codeV + codeF), 'no arrays');
okLint(!/\bfor\s*\(/.test(codeV + codeF) && !/\bwhile\s*\(/.test(codeV + codeF), 'no loops');

okLint(fsUniforms.length === new Set(fsUniforms).size, 'no duplicate fragment uniforms');
for (const u of allUniforms) okLint(uniKeys.includes(u), `uniform ${u} declared in GLSL and present in material.uniforms`);
for (const k of uniKeys) okLint(allUniforms.includes(k), `material.uniforms.${k} is used by the shader`);

okLint(fsVarying.join(',') === vsVarying.join(','), `FS varyings [${fsVarying}] == VS varyings [${vsVarying}]`);
for (const v of fsVarying) {
  okLint(new RegExp(`\\b${v}\\s*=`).test(codeV), `VS assigns varying ${v}`);
  okLint(new RegExp(`\\b${v}\\b`).test(codeF), `FS reads varying ${v}`);
}

const geom = fw.group.children[0].geometry;
const geoAttrs = Object.keys(geom.attributes).sort();
for (const a of vsAttribs) {
  okLint(geoAttrs.includes(a), `custom attribute ${a} declared in VS and present on geometry`);
  okLint(new RegExp(`\\b${a}\\b`).test(codeV), `VS reads attribute ${a}`);
}

const REQUIRED = ['uTime', 'uShowT', 'uProgram', 'uShow', 'uSize', 'uTrail', 'uHalo',
  'uLevel', 'uNight', 'uStorm', 'uGain'];
for (const k of REQUIRED) okLint(uniKeys.includes(k), `uniform ${k} exists in material.uniforms`);
for (const k of REQUIRED) {
  okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, k) && Number.isFinite(mat.uniforms[k].value),
    `initial ${k} finite`);
}
okLint(/if\s*\(\s*a\s*<\s*0\.0015\s*\)\s*discard/.test(codeF), 'fragment discards sub-threshold alpha');
okLint(/abs\(\s*aPhys\.y\s*-\s*uProgram\s*\)/.test(codeV), 'vertex shader selects the active programme via uProgram');
okLint(/uHalo/.test(codeV) && /uSize/.test(codeV) && /uTrail/.test(codeV), 'tune uniforms uHalo/uSize/uTrail read in VS');
okLint(/uGain/.test(codeF) && /uLevel/.test(codeF) && /uNight/.test(codeF) && /uStorm/.test(codeF),
  'gate uniforms uGain/uLevel/uNight/uStorm read in FS');

fw.dispose();
try { rmSync(tmpDir, { recursive: true, force: true }); } catch { /* ignore */ }

const report = {
  validator: 'glslangValidator (ESSL 1.00 + three r169 ShaderMaterial prefix)',
  ok: failed === 0,
  failed,
  shaders: results,
  lint: {
    ok: lint.every((l) => l.ok),
    total: lint.length,
    passed: lint.filter((l) => l.ok).length,
    checks: lint,
  },
  counts: fw.counts,
};
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  fireworks.${r.stage}${r.ok ? '' : '\n' + r.log}`);
for (const l of lint) if (!l.ok) console.log('LINT FAIL:', l.msg);
console.log(`GLSL ${failed === 0 ? 'PASS' : 'FAIL'}: ${results.length} shader stages, ${lint.filter((l) => l.ok).length}/${lint.length} lint checks, ${failed} failures`);
process.exit(failed ? 1 : 0);
