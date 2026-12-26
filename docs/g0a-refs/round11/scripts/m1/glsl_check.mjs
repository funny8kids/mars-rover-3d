#!/usr/bin/env node
// glsl_check.mjs — ESSL 1.00 syntax/link validation of the patched three fog chunks (m1 v5).
//
// Imports out/environment.js (staged next to src/utils/noise.js), so THREE.ShaderChunk carries the
// exact strings the app will compile, then assembles minimal vertex/fragment harnesses around
// them — FogExp2 (the app's scene.fog) + linear Fog fallback + instancing vertex path — and runs
// glslangValidator on each. Writes scripts/.glsl/*.glsl and audits/glsl_check.json.
//
// Usage: node scripts/glsl_check.mjs [--glslang=/opt/math/bin/glslangValidator]
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.dirname(HERE);
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/utils/noise.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const LOAD = path.join(HERE, '.glsl_load');
mkdirSync(path.join(LOAD, 'world'), { recursive: true });
mkdirSync(path.join(LOAD, 'utils'), { recursive: true });
writeFileSync(path.join(LOAD, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(LOAD, 'world/environment.mjs'),
  readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
await import(pathToFileURL(path.join(LOAD, 'world/environment.mjs')).href);

const arg = process.argv.slice(2).find(a => a.startsWith('--glslang='));
const GLSLANG = arg ? arg.split('=')[1] : '/opt/math/bin/glslangValidator';
const DIR = path.join(HERE, '.glsl');
mkdirSync(DIR, { recursive: true });

const C = THREE.ShaderChunk;
const out = { tool: 'glsl_check.mjs', glslang: GLSLANG, chunks: {}, files: {}, ok: false };

function frag(defines) {
  return `#version 100
precision highp float;
${defines.map(d => '#define ' + d).join('\n')}
${C.fog_pars_fragment}

void main() {
  vec4 c = vec4(0.5, 0.4, 0.3, 1.0);
  gl_FragColor = c;
${C.fog_fragment}
}
`;
}

function vert(defines) {
  return `#version 100
precision highp float;
attribute vec3 position;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
${defines.includes('USE_INSTANCING') ? 'attribute mat4 instanceMatrix;\n' : ''}${C.fog_pars_vertex}

void main() {
  vec3 transformed = vec3(position);
  vec4 mvPosition = vec4(transformed, 1.0);
#ifdef USE_BATCHING
  mat4 batchingMatrix = mat4(1.0);
  mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
  mvPosition = instanceMatrix * mvPosition;
#endif
  mvPosition = modelViewMatrix * mvPosition;
  gl_Position = projectionMatrix * mvPosition;
${C.fog_vertex}
}
`;
}

const CASES = [
  ['frag_exp2', 'frag', frag(['USE_FOG', 'FOG_EXP2'])],
  ['frag_linear', 'frag', frag(['USE_FOG'])],
  ['frag_nofog', 'frag', `#version 100\nprecision highp float;\n${C.fog_pars_fragment}\nvoid main(){ gl_FragColor = vec4(1.0); }`],
  ['vert_plain', 'vert', vert(['USE_FOG'])],
  ['vert_instanced', 'vert', vert(['USE_FOG', 'USE_INSTANCING'])],
  ['vert_batched', 'vert', vert(['USE_FOG', 'USE_BATCHING'])],
  ['vert_nofog', 'vert', vert([])],
];

for (const [name, ext, src] of CASES) {
  const file = path.join(DIR, name + '.' + ext);
  writeFileSync(file, src);
  out.files[name] = { file, bytes: src.length, stage: 'ESSL 1.00' };
  try {
    const r = execFileSync(GLSLANG, ['-S', ext, file], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
    out.files[name].ok = true;
    out.files[name].output = r.trim();
  } catch (e) {
    out.files[name].ok = false;
    out.files[name].output = String((e.stdout || '') + (e.stderr || '')).trim();
  }
}
out.chunks = {
  fog_pars_vertex: C.fog_pars_vertex,
  fog_vertex: C.fog_vertex,
  fog_pars_fragment: C.fog_pars_fragment,
  fog_fragment: C.fog_fragment,
};
out.ok = Object.values(out.files).every(f => f.ok);
writeFileSync(path.join(MEMBER, 'audits', 'glsl_check.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({ ok: out.ok, cases: Object.fromEntries(Object.entries(out.files).map(([k, v]) => [k, v.ok])) }));
if (!out.ok) {
  for (const [k, v] of Object.entries(out.files)) if (!v.ok) console.error('FAIL ' + k + '\n' + v.output);
  process.exit(1);
}
