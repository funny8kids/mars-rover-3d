#!/usr/bin/env node
// glsl_validate.mjs — compile neon_weather.js's shaders as ESSL 1.00 with
// glslangValidator, wrapped in the same prelude three.js r169 prepends for a
// non-raw ShaderMaterial (minus lighting/fog chunks, which this module never uses).
// Usage: node scripts/glsl_validate.mjs [--out ../audits/glsl_validate.json]
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createNeonWeather } from '../out/neon_weather.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'glsl_validate.json');
const tmpDir = path.join(HERE, '..', 'audits', 'glsl_tmp');
mkdirSync(tmpDir, { recursive: true });

const VERT_PRELUDE = (instancing) => `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME neon_weather
${instancing ? '#define USE_INSTANCING' : ''}
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
#ifdef USE_INSTANCING
attribute mat4 instanceMatrix;
#endif
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
`;

const FRAG_PRELUDE = `#version 100
precision highp float;
precision highp int;
#define SHADER_NAME neon_weather
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
`;

const w = createNeonWeather(null, { density: 'std' });
const targets = [
  ['rain', w.materials.rain, true],
  ['embers', w.materials.embers, false],
  ['mist', w.materials.mist, false],
];
const results = [];
let failed = 0;
for (const [name, mat, instancing] of targets) {
  const pair = [];
  for (const [stage, src, prelude] of [
    ['vert', mat.vertexShader, VERT_PRELUDE(instancing)],
    ['frag', mat.fragmentShader, FRAG_PRELUDE],
  ]) {
    const file = path.join(tmpDir, `${name}.${stage}`);
    writeFileSync(file, prelude + src);
    // glslangValidator picks the stage from -S; no SPIR-V output unless -V/-G is given.
    const r = spawnSync('glslangValidator', ['-S', stage === 'vert' ? 'vert' : 'frag', file], { encoding: 'utf8' });
    const ok = r.status === 0;
    if (!ok) failed++;
    pair.push({ stage, ok, status: r.status, log: (r.stdout + r.stderr).trim() });
  }
  results.push({ name, ok: pair.every(p => p.ok), stages: pair });
}
w.dispose();
try { rmSync(tmpDir, { recursive: true, force: true }); } catch { /* leave it if locked */ }

const report = { validator: 'glslangValidator (ESSL 1.00)', ok: failed === 0, failed, shaders: results };
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const r of results) {
  for (const s of r.stages) console.log(`${s.ok ? 'PASS' : 'FAIL'}  ${r.name}.${s.stage}${s.ok ? '' : '\n' + s.log}`);
}
console.log(`GLSL ${failed === 0 ? 'PASS' : 'FAIL'}: ${results.length} shader pairs, ${failed} stage failures`);
process.exit(failed === 0 ? 0 : 1);
