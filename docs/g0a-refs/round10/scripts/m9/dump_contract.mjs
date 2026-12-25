#!/usr/bin/env node
// dump_contract.mjs — deterministic JSON dump of the v3 export/API/uniform/counts contract.
import * as THREE from 'three';
import { createHash } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import * as M from '../out/sky_holo.js';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const h = M.createSkyHolo(null, { pixelRatio: 1, height: 720 });
const snapU = () => h.materials.map(m => Object.fromEntries(Object.entries(m.uniforms).map(([k, v]) => [k, +v.value.toFixed(6)])));
const counts0 = { ...h.counts };
const uniforms0 = snapU();
h.update(1 / 60, 1.0, cam, { nightF: 1, duskF: 0, stormF: 0 });
const countsNight = { ...h.counts };
const uniformsNight = snapU();
h.setShow(1, 0.5, 'B');
h.update(1 / 60, 1.02, cam, { nightF: 1, duskF: 0, stormF: 0 });
const countsShow = { ...h.counts };
const uniformsShowB = snapU();
const shaderHash = m => createHash('sha256').update(m.vertexShader + '\n---\n' + m.fragmentShader).digest('hex').slice(0, 16);
const out = {
  tool: 'dump_contract.mjs',
  three: THREE.REVISION,
  exports: Object.keys(M).sort(),
  exportsTypes: Object.fromEntries(Object.keys(M).sort().map(k => {
    const v = M[k];
    return [k, Array.isArray(v) ? `array[${v.length}]` : typeof v];
  })),
  skyHoloPoses: M.SKY_HOLO_POSES,
  skyHoloLowPoses: M.SKY_HOLO_LOW_POSES,
  skyHoloPrograms: M.SKY_HOLO_PROGRAMS,
  skyHoloBudget: M.SKY_HOLO_BUDGET,
  returnKeys: Object.keys(h).sort(),
  tune: { ...h.tune },
  poses: h.poses,
  materialNames: h.materials.map(m => m.name),
  childrenNames: h.group.children.map(c => c.name),
  uniformKeys: Object.keys(h.materials[0].uniforms),
  uniforms0, uniformsNight, uniformsShowB,
  counts0, countsNight, countsShow,
  show: h.show(),
  shaderHash: Object.fromEntries(h.materials.map((m, i) => [['halo','sphere','banner','rune','lowring','band'][i], shaderHash(m)])),
  shaderBytes: Object.fromEntries(h.materials.map((m, i) => [['halo','sphere','banner','rune','lowring','band'][i], m.fragmentShader.length])),
  r9UniformSubsetKept: ['uTime','uLevel','uStorm','uNight','uDusk','uFocal','uPR','uDetail','uShow','uShowT','uShowPh'].every(k => k in h.materials[0].uniforms),
  r9ReturnKeysKept: ['group','update','setPixelRatio','setQuality','resize','dispose','counts','materials','uniforms','poses','setShow','tune'].every(k => k in h),
};
h.dispose();
writeFileSync(path.join(ROOT, 'audits', 'contract_v3.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ exports: out.exports.length, returnKeys: out.returnKeys.length, uniformKeys: out.uniformKeys.length, countsShow: out.countsShow.program, ok: out.r9UniformSubsetKept && out.r9ReturnKeysKept }));
