import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const files = process.argv.slice(2);
const out = {};
for (const f of files) {
  const buf = fs.readFileSync(f);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  gltf.scene.updateMatrixWorld(true);
  const recs = [];
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    // find top-level node name: climb until parent is gltf.scene
    let n = o; while (n.parent && n.parent !== gltf.scene) n = n.parent;
    if (!recs.find(r => r.name === n.name)) {
      const inv = new THREE.Matrix4().copy(n.matrixWorld).invert();
      const box = new THREE.Box3();
      n.traverse(m => { if (m.isMesh) { const b = new THREE.Box3().setFromObject(m); box.union(b); } });
      // transform box into node local: approximate by transforming 8 corners
      const mn = [Infinity,Infinity,Infinity], mx = [-Infinity,-Infinity,-Infinity];
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        const v = new THREE.Vector3(x,y,z).applyMatrix4(inv);
        mn[0]=Math.min(mn[0],v.x); mn[1]=Math.min(mn[1],v.y); mn[2]=Math.min(mn[2],v.z);
        mx[0]=Math.max(mx[0],v.x); mx[1]=Math.max(mx[1],v.y); mx[2]=Math.max(mx[2],v.z);
      }
      recs.push({ name: n.name, origin: [n.position.x, n.position.y, n.position.z], min: mn.map(v=>+v.toFixed(1)), max: mx.map(v=>+v.toFixed(1)) });
    }
  });
  out[f] = recs;
}
console.log(JSON.stringify(out, null, 1));
