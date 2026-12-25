import path from 'node:path';
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { pathToFileURL } from 'node:url';
import { REPO, stageSrc } from './stage_mg.mjs';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
globalThis.innerWidth = 1280; globalThis.innerHeight = 720;
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const mgFile = stageSrc(path.join(OUT, 'tmp', 'mgstage'));
const m = await import(pathToFileURL(mgFile).href);
const loader = new GLTFLoader();
const cache = new Map();
const loadOne = async (file) => {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await loader.parseAsync(ab, '');
  const root = gltf.scenes[0]; root.updateMatrixWorld(true); return root;
};
const load = async (name) => {
  if (!cache.has(name)) {
    const file = path.join(REPO, 'public', 'assets', name + '.glb');
    cache.set(name, fs.existsSync(file) ? loadOne(file) : Promise.reject(new Error('missing ' + name)));
  }
  return cache.get(name);
};
const scene = new THREE.Scene();
const mg = await m.createMegacity(scene, { loader: load, quality: 'std' });
scene.updateMatrixWorld(true);
let meshes = 0, instanced = 0, groups = 0, totalInst = 0;
const names = [];
scene.traverse(o => {
  if (o.isInstancedMesh) { instanced++; totalInst += o.count; names.push('IM:' + o.name + ':' + o.count); }
  else if (o.isMesh) meshes++;
  if (o.isGroup) groups++;
});
console.log(JSON.stringify({ meshes, instanced, totalInst, groups, sample: names.slice(0, 10) }));
// photo camera poses
const views = ['start','hub','site_n','site_s','site_e','site_w'];
const out = {};
for (const v of views) {
  const d = JSON.parse(fs.readFileSync(path.join(REPO, 'docs/g0a-refs/round9/audits/final_shots', `final_${v}.json`), 'utf8'));
  const s = d.info.state;
  const [x, y, z] = s.pos; const yaw = s.yaw;
  // main.js photo cam
  const pitch = 0.22, dist = 8;
  const cx = x + Math.sin(yaw) * Math.cos(pitch) * dist;
  const cz = z + Math.cos(yaw) * Math.cos(pitch) * dist;
  const cy = Math.max(y + 1.0 + Math.sin(pitch) * dist, 1.2 + 0.0);
  const pcam = new THREE.PerspectiveCamera(55, 1280 / 720, 0.4, 9000);
  pcam.position.set(cx, cy, cz);
  pcam.lookAt(x, y + 1.3, z);
  pcam.updateMatrixWorld(true); pcam.updateProjectionMatrix();
  // chase
  const { ChaseCamera } = await import(pathToFileURL(path.join(REPO, 'src/camera/chase.js')).href);
  const c3 = new THREE.PerspectiveCamera(60, 1280 / 720, 0.4, 9000);
  const ch = new ChaseCamera(c3);
  ch.setColliders(null);
  ch.boom = 8.7; ch.reset = true;
  for (let i = 0; i < 180; i++) ch.update(1 / 60, { x, y, z, yaw, lateral: 0 }, 0, 0);
  c3.updateMatrixWorld(true);
  out[v] = {
    rover: { x, y, z, yaw },
    photo: { pos: pcam.position.toArray().map(n => +n.toFixed(3)), fov: 55, quat: pcam.quaternion.toArray().map(n => +n.toFixed(5)) },
    chase: { pos: c3.position.toArray().map(n => +n.toFixed(3)), fov: +c3.fov.toFixed(3), quat: c3.quaternion.toArray().map(n => +n.toFixed(5)) },
  };
  // horizon row in photo (row where elevation 0)
  const dir = new THREE.Vector3(); pcam.getWorldDirection(dir);
  const pitchDeg = Math.asin(dir.y) * 180 / Math.PI;
  out[v].photo.pitchDeg = +pitchDeg.toFixed(2);
  const cdir = new THREE.Vector3(); c3.getWorldDirection(cdir);
  out[v].chase.pitchDeg = +(Math.asin(cdir.y) * 180 / Math.PI).toFixed(2);
  const halfFov = 55 / 2; out[v].photo.elevTop = +(pitchDeg + halfFov).toFixed(2);
  out[v].chase.elevTop = +(out[v].chase.pitchDeg + c3.fov / 2).toFixed(2);
  out[v].photo.horizonRow = +(360 - Math.tan(pitchDeg * Math.PI / 180) / Math.tan(halfFov * Math.PI / 180) * 360).toFixed(1);
  const chHalf = c3.fov / 2;
  out[v].chase.horizonRow = +(360 - Math.tan(out[v].chase.pitchDeg * Math.PI / 180) / Math.tan(chHalf * Math.PI / 180) * 360).toFixed(1);
}
console.log(JSON.stringify(out, null, 1));
fs.writeFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), JSON.stringify(out, null, 1));
