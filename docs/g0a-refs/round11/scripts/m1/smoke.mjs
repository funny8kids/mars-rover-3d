import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const HERE = path.dirname(new URL(import.meta.url).pathname);
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const LOAD = path.join(HERE, '.smoke_load');
mkdirSync(path.join(LOAD, 'world'), { recursive: true });
mkdirSync(path.join(LOAD, 'utils'), { recursive: true });
writeFileSync(path.join(LOAD, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(LOAD, 'world/environment.mjs'),
  readFileSync(path.join(HERE, '..', 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
const m = await import(pathToFileURL(path.join(LOAD, 'world/environment.mjs')).href);
console.log('export keys', Object.keys(m));
console.log('chunk has vFogWorldPos', THREE.ShaderChunk.fog_pars_vertex.includes('vFogWorldPos'),
  THREE.ShaderChunk.fog_vertex.includes('vFogWorldPos'), THREE.ShaderChunk.fog_pars_fragment.includes('uNightFog'),
  THREE.ShaderChunk.fog_fragment.includes('uNightFog'));
const stdU = THREE.ShaderLib.standard.uniforms.uNightFog;
const libU = THREE.UniformsLib.fog.uNightFog;
console.log('std uNightFog', !!stdU, 'lib', !!libU, 'same object', stdU.value === libU.value, 'value', JSON.stringify(stdU.value));
// check all fog-enabled shaderlib entries got it and share
let bad = [];
for (const [k, s] of Object.entries(THREE.ShaderLib)) {
  const fog = !!(s.uniforms && s.uniforms.fogColor);
  const has = !!(s.uniforms && s.uniforms.uNightFog);
  if (fog !== has) bad.push([k, fog, has]);
  if (has && s.uniforms.uNightFog.value !== libU.value) bad.push([k, 'not-shared']);
}
console.log('fog shaderlib entries bad:', JSON.stringify(bad));
// simulate cloneUniforms sharing: emulate UniformsUtils.clone
const clone = THREE.UniformsUtils.clone(THREE.ShaderLib.standard.uniforms);
console.log('clone shares owner:', clone.uNightFog.value === libU.value, 'fogColor cloned:', clone.fogColor.value !== THREE.ShaderLib.standard.uniforms.fogColor.value);
