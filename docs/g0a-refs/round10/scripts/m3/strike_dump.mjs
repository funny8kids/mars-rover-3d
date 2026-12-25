// m3 — dump deterministic strike geometry + sheet uniforms for the 6 R9 photo views
// so scripts/composite_sim.py can rasterise the exact bolt/sheet shader output over the R9 PNGs.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { createThunder } from '../out/thunder_lightning.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../../../..');
const SHOTS = path.join(ROOT, 'docs/g0a-refs/round9/audits/final_shots');
const VIEWS = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const out = {};
const ST = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
for (const v of VIEWS) {
  const j = JSON.parse(fs.readFileSync(path.join(SHOTS, `final_${v}.json`), 'utf8'));
  const cam = new THREE.PerspectiveCamera(j.info.camera.fov, 16 / 9, 0.4, 9000);
  cam.position.set(...j.info.camera.pos);
  const r = j.info.rover.pos;
  cam.lookAt(r[0], r[1] - 0.459 + 1.3, r[2]);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  const api = createThunder(new THREE.Scene(), { seed: 777, auto: false });
  api.update(1 / 60, 0, cam, ST);
  api.trigger(1, 'near');
  const c = api.counts;
  const g = api.group.children[0].geometry;
  const pos = g.attributes.position.array, tan = g.attributes.aTangent.array;
  const side = g.attributes.aSide.array, par = g.attributes.aParam.array;
  const idx = g.index.array;
  const u = api.uniforms.sheet;
  out[v] = {
    camera: { pos: j.info.camera.pos, fov: j.info.camera.fov,
      target: [r[0], r[1] - 0.459 + 1.3, r[2]] },
    bolt: {
      verts: c.verts, tris: c.boltTris,
      pos: Array.from(pos.slice(0, c.verts * 3)).map((x) => +x.toFixed(3)),
      tan: Array.from(tan.slice(0, c.verts * 3)).map((x) => +x.toFixed(5)),
      side: Array.from(side.slice(0, c.verts)),
      par: Array.from(par.slice(0, c.verts * 4)).map((x) => +x.toFixed(4)),
      idx: Array.from(idx.slice(0, c.boltTris * 3)),
    },
    sheet: {
      bearing: u.uBearing.value, azHalf: u.uAzHalf.value, elevLo: u.uElevLo.value,
      elevHi: u.uElevHi.value, radius: u.uRadius.value, seed: u.uSeed.value, amp: u.uAmp.value,
    },
    counts: { lastRadius: c.lastRadius, topY: c.lastTopY, bottomY: c.lastBottomY, boltTris: c.boltTris },
  };
  api.dispose();
}
fs.writeFileSync(path.join(__dirname, '../audits/strike_dump.json'), JSON.stringify(out));
console.log('wrote strike_dump.json', Object.keys(out).join(','));
