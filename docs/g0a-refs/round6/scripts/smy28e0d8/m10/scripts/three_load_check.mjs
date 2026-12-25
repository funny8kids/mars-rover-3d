// three.js GLTFLoader smoke test for WP-M8 outputs (Node, no browser).
// Usage: node three_load_check.mjs <name> <before.glb> <after.glb> [...]
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const REPO = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..', '..', '..');
const THREE = await import(pathToFileURL(path.join(REPO, 'node_modules/three/build/three.module.js')).href);
const { GLTFLoader } = await import(pathToFileURL(path.join(REPO, 'vendor/three/examples/jsm/loaders/GLTFLoader.js')).href);

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function loadSummary(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  const names = []; const mats = new Set(); let meshes = 0; let tris = 0;
  let missingNormal = 0, missingUV = 0; const matList = [];
  scene.traverse((o) => {
    names.push(o.name);
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    const idx = g.getIndex();
    tris += idx ? idx.count / 3 : (pos ? pos.count / 3 : 0);
    if (!g.getAttribute('normal')) missingNormal++;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of ms) {
      mats.add(m.name);
      matList.push({ obj: o.name, mat: m.name, map: !!m.map, nrm: !!m.normalMap,
        rough: !!m.roughnessMap, side: m.side, transparent: m.transparent,
        emissive: m.emissive ? m.emissive.getHexString() : null, ei: m.emissiveIntensity });
    }
  });
  const box = new THREE.Box3().setFromObject(scene);
  return { file: path.basename(file), root: scene.children.map(c => c.name), nodes: names.length,
           meshes, tris, materials: [...mats].sort(), missingNormal, matList,
           bbox: { min: box.min.toArray().map(x => +x.toFixed(5)), max: box.max.toArray().map(x => +x.toFixed(5)) } };
}

const args = process.argv.slice(2);
const out = {};
for (let i = 0; i < args.length; i += 3) {
  const name = args[i], before = args[i + 1], after = args[i + 2];
  out[name] = { before: await loadSummary(before), after: await loadSummary(after) };
  const b = out[name].before, a = out[name].after;
  console.log(name, 'before tris', b.tris, 'after tris', a.tris,
    'nodes', b.nodes, '->', a.nodes, 'meshes', b.meshes, '->', a.meshes,
    'mats same', JSON.stringify(b.materials) === JSON.stringify(a.materials),
    'missingNormal', a.missingNormal);
  console.log('   bbox before', JSON.stringify(b.bbox));
  console.log('   bbox after ', JSON.stringify(a.bbox));
}
fs.writeFileSync(path.join(REPO, '.ultramath/smy28e0d8/m10/audits/three_load_check.json'), JSON.stringify(out, null, 1));
console.log('THREE_LOAD_OK', Object.keys(out).join(','));
