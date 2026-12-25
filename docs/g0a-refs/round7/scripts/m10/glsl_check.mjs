// Extracts SKY_VS / SKY_FS from a sky.js file and validates both with glslangValidator
// using the same prefix three.js r169 prepends to a ShaderMaterial (WebGL2 / GLSL1).
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';

const file = process.argv[2] || 'out/sky.js';
const src = readFileSync(file, 'utf8');
const grab = (name) => {
  const m = src.match(new RegExp('const\\s+' + name + '\\s*=\\s*`([\\s\\S]*?)`;'));
  if (!m) throw new Error('cannot find ' + name);
  return m[1];
};
const vs = grab('SKY_VS');
const fs = grab('SKY_FS');
mkdirSync('.scratch/glsl', { recursive: true });

const vsFull = `#version 100
precision highp float;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
` + vs;

// three's colorspace_fragment chunk (r169), inlined for the standalone validator.
const colorspace = `gl_FragColor = linearToOutputTexel( gl_FragColor );`;
const fsFull = `#version 100
precision highp float;
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
vec4 linearToOutputTexel(vec4 c){ return c; }
` + fs.replace('#include <colorspace_fragment>', colorspace);

writeFileSync('.scratch/glsl/sky.vert', vsFull);
writeFileSync('.scratch/glsl/sky.frag', fsFull);
let ok = true;
for (const [stage, f] of [['vert', '.scratch/glsl/sky.vert'], ['frag', '.scratch/glsl/sky.frag']]) {
  const r = spawnSync('/opt/math/bin/glslangValidator', ['-S', stage, f], { encoding: 'utf8' });
  const out = (r.stdout || '') + (r.stderr || '');
  console.log(`--- ${stage} (${r.status === 0 ? 'OK' : 'FAIL'})`);
  if (out.trim()) console.log(out.trim());
  if (r.status !== 0) ok = false;
}
process.exit(ok ? 0 : 1);
