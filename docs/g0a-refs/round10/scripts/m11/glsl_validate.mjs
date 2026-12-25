#!/usr/bin/env node
// scripts/glsl_validate.mjs — compile show_beams.js's shader pair as ESSL 1.00 with
// glslangValidator (wrapped in the same prefix three.js r169 prepends to a non-raw
// ShaderMaterial) and lint the module contract:
//   * uniforms declared in GLSL <-> material.uniforms (bidirectional)
//   * varyings declared in the vertex shader == varyings declared in the fragment shader
//   * custom vertex attributes exist on the geometry (aColor, aCoord, aPhase, aFade)
//   * no GLSL3-only syntax (texture(), in/out qualifiers, arrays, loops)
//   * required show/gate uniforms present: uShow, uShowPh, uNight, uStorm, uTime, uLevel
//   * material state: transparent + AdditiveBlending + depthWrite:false + depthTest:true +
//     fog:false + DoubleSide + toneMapped:false; 1 material / 1 draw / <= 8000 tris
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

const { createShowBeams, SHOW_BEAMS_BUDGET } = await import(pathToFileURL(path.join(HERE, '..', 'out', 'show_beams.js')).href);

const GLSLANG = existsSync('/opt/math/bin/glslangValidator') ? '/opt/math/bin/glslangValidator' : 'glslangValidator';

const VERT_PRELUDE = `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME ShowBeams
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
#define SHADER_NAME ShowBeams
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

const sb = createShowBeams(null, { pixelRatio: 1 });
const mat = sb.materials[0];
const targets = [['show_beams', mat]];
const results = [];
let failed = 0;

for (const [name, material] of targets) {
  const pair = [];
  for (const [stage, src, prelude] of [
    ['vert', material.vertexShader, VERT_PRELUDE],
    ['frag', material.fragmentShader, FRAG_PRELUDE],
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
  && mat.toneMapped === false, 'material state: transparent+Additive+depthWrite:false+depthTest:true+fog:false+DoubleSide+toneMapped:false');
okLint(sb.materials.length === 1 && sb.counts.draws === 1 && sb.counts.maxDraws <= SHOW_BEAMS_BUDGET.maxDraws,
  `single material / 1 draw (counts.draws=${sb.counts.draws} <= ${SHOW_BEAMS_BUDGET.maxDraws})`);
okLint(sb.counts.tris <= SHOW_BEAMS_BUDGET.maxTris, `tris ${sb.counts.tris} <= ${SHOW_BEAMS_BUDGET.maxTris}`);
okLint(sb.counts.beams >= SHOW_BEAMS_BUDGET.minBeams && sb.counts.beams <= SHOW_BEAMS_BUDGET.maxBeams,
  `beams ${sb.counts.beams} in [${SHOW_BEAMS_BUDGET.minBeams}, ${SHOW_BEAMS_BUDGET.maxBeams}]`);

okLint(/gl_Position\s*=/.test(codeV), 'vertex writes gl_Position');
okLint(/gl_FragColor\s*=/.test(codeF), 'fragment writes gl_FragColor');
okLint(!/(?<![\w.])texture\s*\(/.test(codeV + codeF), 'no GLSL3 texture()');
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

// custom attributes: declared in VS and present on the geometry
const geom = sb.group.children[0].geometry;
const geoAttrs = Object.keys(geom.attributes).sort();
for (const a of vsAttribs) {
  okLint(geoAttrs.includes(a), `custom attribute ${a} declared in VS and present on geometry`);
  okLint(new RegExp(`\\b${a}\\b`).test(codeV), `VS reads attribute ${a}`);
}

// WP uniform contract: uShow (intensity/hue), uNight/uStorm gate, uTime, uShowPh, uLevel...
const REQUIRED = ['uTime', 'uShow', 'uShowPh', 'uNight', 'uStorm', 'uLevel', 'uIdle', 'uShowGain', 'uHueMix'];
for (const k of REQUIRED) okLint(uniKeys.includes(k), `uniform ${k} exists in material.uniforms`);
okLint(/uShow\s*\*/.test(codeF) && /showHue\s*\(\s*uShowPh\s*\)/.test(codeF), 'uShow drives intensity and uShowPh drives showHue()');
okLint(/uNight/.test(codeF) && /uStorm/.test(codeF), 'uNight and uStorm are read by the fragment shader');
okLint(/uShowGain/.test(codeF) && /uHueMix/.test(codeF), 'tune uniforms uShowGain / uHueMix are read by the fragment shader');
okLint(/if\s*\(\s*a\s*<\s*0\.0012\s*\)\s*discard/, 'fragment discards sub-threshold alpha');
for (const k of REQUIRED) {
  okLint(Object.prototype.hasOwnProperty.call(mat.uniforms, k) && Number.isFinite(mat.uniforms[k].value),
    `initial ${k} finite`);
}

sb.dispose();
try { rmSync(tmpDir, { recursive: true, force: true }); } catch { /* ignore */ }

const report = {
  validator: 'glslangValidator (ESSL 1.00 + three r169 ShaderMaterial prefix)',
  ok: failed === 0,
  failed,
  shaders: results,
  lint: {
    ok: lint.every(l => l.ok),
    total: lint.length,
    passed: lint.filter(l => l.ok).length,
    checks: lint,
  },
  counts: sb.counts,
};
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const r of results) {
  for (const s of r.stages) console.log(`${s.ok ? 'PASS' : 'FAIL'}  ${r.name}.${s.stage}${s.ok ? '' : '\n' + s.log}`);
}
for (const l of lint) if (!l.ok) console.log('LINT FAIL:', l.msg);
console.log(`GLSL ${failed === 0 ? 'PASS' : 'FAIL'}: ${results.length} shader pairs, ${lint.filter(l => l.ok).length}/${lint.length} lint checks, ${failed} failures`);
process.exit(failed ? 1 : 0);
