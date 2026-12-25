import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
for (const f of process.argv.slice(2)) {
  const buf = fs.readFileSync(f);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  gltf.scene.updateMatrixWorld(true);
  const rows = [];
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    let n = o; while (n.parent && n.parent !== gltf.scene) n = n.parent;
    let r = rows.find(x => x.name === n.name);
    if (!r) { r = { name: n.name, min: [1e9,1e9,1e9], max: [-1e9,-1e9,-1e9] }; rows.push(r); }
    const b = new THREE.Box3().setFromObject(o);
    for (let i=0;i<3;i++){ r.min[i]=Math.min(r.min[i], [b.min.x,b.min.y,b.min.z][i]); r.max[i]=Math.max(r.max[i], [b.max.x,b.max.y,b.max.z][i]); }
  });
  console.log('==', f.split('/').pop(), 'nodes', rows.length);
  for (const r of rows) console.log(' ', r.name, 'x', r.min[0].toFixed(0), r.max[0].toFixed(0), 'y', r.min[1].toFixed(0), r.max[1].toFixed(0), 'z', r.min[2].toFixed(0), r.max[2].toFixed(0));
}
