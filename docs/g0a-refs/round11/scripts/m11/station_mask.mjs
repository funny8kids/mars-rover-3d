// Rasterise the four outpost stations (sol_outposts.glb) from the R10 site cameras into a
// direction-space sky mask, to see where a near bolt would be hidden behind a station.
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis; globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const ROOT = new URL('../../../../', import.meta.url);
const loader = new GLTFLoader();
const buf = fs.readFileSync(new URL('public/assets/sol_outposts.glb', ROOT));
const gltf = await loader.parseAsync(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '');
gltf.scene.updateMatrixWorld(true);
const sites = { N: { x: 0, z: -175, view: 'site_n' }, E: { x: 175, z: 0, view: 'site_e' },
  S: { x: 0, z: 175, view: 'site_s' }, W: { x: -175, z: 0, view: 'site_w' } };
const shots = {};
for (const v of ['site_n', 'site_e', 'site_s', 'site_w']) {
  const j = JSON.parse(fs.readFileSync(new URL(`docs/g0a-refs/round10/audits/final_shots/r10_${v}.json`, ROOT)));
  const cam = new THREE.PerspectiveCamera(j.info.camera.fov, 16 / 9, 0.4, 9000);
  cam.position.fromArray(j.info.camera.pos);
  const st = j.info.state;
  cam.lookAt(st.pos[0], st.pos[1] - 0.459 + 1.3, st.pos[2]);
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  shots[v] = cam;
}
const W = 320, H = 180;
const out = {};
const VIEW_SHOTS = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w', 'chase_start', 'chase_hub'];
const camFor = {};
for (const v of VIEW_SHOTS) {
  const j = JSON.parse(fs.readFileSync(new URL(`docs/g0a-refs/round10/audits/final_shots/r10_${v}.json`, ROOT)));
  const cam = new THREE.PerspectiveCamera(j.info.camera.fov, 16 / 9, 0.4, 9000);
  cam.position.fromArray(j.info.camera.pos);
  const st = j.info.state;
  if (v.startsWith('chase_')) {
    // chase forwards from the view table; pitch -11.67 deg (R10 m3 probe)
    const fw = { chase_start: [-1, 0], chase_hub: [0, 1] }[v];
    const p = -11.667 * Math.PI / 180;
    cam.lookAt(cam.position.x + fw[0] * 100 * Math.cos(p), cam.position.y + 100 * Math.sin(p),
      cam.position.z + fw[1] * 100 * Math.cos(p));
  } else {
    cam.lookAt(st.pos[0], st.pos[1] - 0.459 + 1.3, st.pos[2]);
  }
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  camFor[v] = cam;
}
for (const [k, s] of Object.entries(sites)) {
  const node = gltf.scene.getObjectByName('station_' + k);
  const rad = Math.hypot(s.x, s.z);
  node.position.set(s.x * (1 + 13.5 / rad), 0.55, s.z * (1 + 13.5 / rad));
  node.rotation.y = Math.atan2(-s.x, -s.z);
  node.updateMatrixWorld(true);
}
const scene = new THREE.Scene();
for (const [k] of Object.entries(sites)) scene.add(gltf.scene.getObjectByName('station_' + k));
scene.updateMatrixWorld(true);
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
for (const v of VIEW_SHOTS) {
  const cam = camFor[v];
  const mask = new Uint8Array(W * H);
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const pos = o.geometry.getAttribute('position');
    const idx = o.geometry.index;
    const n = idx ? idx.count : pos.count;
    for (let i = 0; i < n; i += 3) {
      const ia = idx ? idx.getX(i) : i, ib = idx ? idx.getX(i + 1) : i + 1, ic = idx ? idx.getX(i + 2) : i + 2;
      const va = new THREE.Vector3().fromBufferAttribute(pos, ia).applyMatrix4(o.matrixWorld);
      const vb = new THREE.Vector3().fromBufferAttribute(pos, ib).applyMatrix4(o.matrixWorld);
      const vc = new THREE.Vector3().fromBufferAttribute(pos, ic).applyMatrix4(o.matrixWorld);
      const fwd0 = new THREE.Vector3(); cam.getWorldDirection(fwd0);
      const da = va.clone().sub(cam.position).dot(fwd0), db = vb.clone().sub(cam.position).dot(fwd0), dc = vc.clone().sub(cam.position).dot(fwd0);
      if (da < 0.3 || db < 0.3 || dc < 0.3) continue;
      a.copy(va).project(cam); b.copy(vb).project(cam); c.copy(vc).project(cam);
      const ax = (a.x * 0.5 + 0.5) * W, ay = (1 - (a.y * 0.5 + 0.5)) * H;
      const bx = (b.x * 0.5 + 0.5) * W, by = (1 - (b.y * 0.5 + 0.5)) * H;
      const cx = (c.x * 0.5 + 0.5) * W, cy = (1 - (c.y * 0.5 + 0.5)) * H;
      const minx = Math.max(0, Math.floor(Math.min(ax, bx, cx))), maxx = Math.min(W - 1, Math.ceil(Math.max(ax, bx, cx)));
      const miny = Math.max(0, Math.floor(Math.min(ay, by, cy))), maxy = Math.min(H - 1, Math.ceil(Math.max(ay, by, cy)));
      const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
      if (Math.abs(area) < 1e-9) continue;
      for (let y = miny; y <= maxy; y++) for (let x = minx; x <= maxx; x++) {
        const px = x + 0.5, py = y + 0.5;
        const w1 = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / area;
        const w2 = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / area;
        const w3 = 1 - w1 - w2;
        if (w1 >= -0.001 && w2 >= -0.001 && w3 >= -0.001) mask[y * W + x] = 1;
      }
    }
  });
  let total = 0, cover = 0;
  for (let y = 0; y < 62; y++) for (let x = 0; x < W; x++) { total++; cover += mask[y * W + x]; }
  const cols = [];
  for (let x = 0; x < W; x += 16) {
    let csum = 0, n = 0;
    for (let xx = x; xx < Math.min(W, x + 16); xx++) for (let y = 0; y < 62; y++) { csum += mask[y * W + xx]; n++; }
    cols.push(+(csum / n * 100).toFixed(0));
  }
  fs.writeFileSync(new URL(`../audits/station_mask_${v}.pgm`, import.meta.url),
    Buffer.concat([Buffer.from(`P5\n${W} ${H}\n255\n`), Buffer.from(mask.map((val) => val ? 255 : 0))]));
  out[v] = { skyBandCoveredPct: +(cover / total * 100).toFixed(1), colCoveragePct: cols };
  console.log(v.padEnd(12), 'station sky-band covered', String(out[v].skyBandCoveredPct + '%').padStart(6), 'cols', cols.join(','));
}
fs.writeFileSync(new URL('../audits/station_mask.json', import.meta.url), JSON.stringify(out, null, 1));
