// m11 (R11) — dump the first near strike (seed 777) for all 8 R10 photo/chase cameras, for both
// the v3 default module and its legacy:true R10 mode, so composite_sim.py can rasterise the exact
// BOLT/SHEET shader output over the R10 preview frames (CPU, no Chrome).
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { fileURLToPath } from 'node:url';
import { createThunder } from '../out/thunder_lightning.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../../../..');
const SHOTS = path.join(ROOT, 'docs/g0a-refs/round10/audits/final_shots');
const FORWARD = { start: [-1, 0], hub: [0, 1], site_n: [0, -1], site_s: [0, 1], site_e: [1, 0], site_w: [-1, 0] };
const DEFS = [
  ['start', 'r10_start', true], ['hub', 'r10_hub', true], ['site_n', 'r10_site_n', true],
  ['site_s', 'r10_site_s', true], ['site_e', 'r10_site_e', true], ['site_w', 'r10_site_w', true],
  ['chase_start', 'r10_chase_start', false], ['chase_hub', 'r10_chase_hub', false],
];
const ST = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
const DEG = Math.PI / 180;
const out = {};
for (const [name, shot, photo] of DEFS) {
  const j = JSON.parse(fs.readFileSync(path.join(SHOTS, shot + '.json'), 'utf8'));
  const camData = j.info.camera, st = j.info.state;
  const cam = new THREE.PerspectiveCamera(camData.fov, 16 / 9, 0.4, 9000);
  cam.position.fromArray(camData.pos);
  if (photo) {
    cam.lookAt(st.pos[0], st.pos[1] - 0.459 + 1.3, st.pos[2]);
  } else {
    const fw = FORWARD[name.replace('chase_', '')];
    const p = -11.667 * DEG;
    cam.lookAt(cam.position.x + fw[0] * 100 * Math.cos(p), cam.position.y + 100 * Math.sin(p),
      cam.position.z + fw[1] * 100 * Math.cos(p));
  }
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  const fwd = new THREE.Vector3(); cam.getWorldDirection(fwd);
  const target = cam.position.clone().addScaledVector(fwd, 100).toArray();
  out[name] = { camera: { pos: cam.position.toArray(), target, fov: camData.fov }, modes: {} };
  for (const mode of ['v3', 'r10']) {
    const api = createThunder(new THREE.Scene(), mode === 'r10'
      ? { seed: 777, auto: false, legacy: true } : { seed: 777, auto: false });
    api.update(1 / 60, 0, cam, ST);
    api.trigger(1, 'near');
    api.update(1 / 60, 0.012, cam, ST);
    const c = api.counts;
    const g = api.group.children[0].geometry;
    const u = api.uniforms.sheet;
    out[name].modes[mode] = {
      bolt: {
        verts: c.verts, tris: c.boltTris,
        pos: Array.from(g.attributes.position.array.slice(0, c.verts * 3)).map((x) => +x.toFixed(3)),
        tan: Array.from(g.attributes.aTangent.array.slice(0, c.verts * 3)).map((x) => +x.toFixed(5)),
        side: Array.from(g.attributes.aSide.array.slice(0, c.verts)),
        par: Array.from(g.attributes.aParam.array.slice(0, c.verts * 4)).map((x) => +x.toFixed(4)),
        idx: Array.from(g.index.array.slice(0, c.boltTris * 3)),
        uFlash: api.uniforms.bolt.uFlash.value, uBoost: api.uniforms.bolt.uBoost.value,
        uHalo: api.uniforms.bolt.uHalo.value,
      },
      sheet: {
        bearing: u.uBearing.value, azHalf: u.uAzHalf.value, elevLo: u.uElevLo.value,
        elevHi: u.uElevHi.value, radius: u.uRadius.value, seed: u.uSeed.value, amp: u.uAmp.value,
        pulse: u.uPulse.value, hit: u.uHit.value,
      },
      counts: { r: c.lastRadius, topY: c.lastTopY, bottomY: c.lastBottomY, az: c.lastAzimuth,
        sheetRadius: c.sheetRadius, mainInFrame: c.nearMainInFrame, flash: c.flash },
    };
    api.dispose();
  }
}
fs.writeFileSync(path.resolve(__dirname, '../audits/strike_dump.json'), JSON.stringify(out));
console.log('wrote strike_dump.json', Object.keys(out).join(','));
