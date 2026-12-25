// m3 — R9 -> R10 contract superset diff (return keys, counts keys, materials/uniforms/config keys).
import * as THREE from 'three';
import { createThunder as createV1 } from '../../../smy2mscs2/m3/out/thunder_lightning.js';
import { createThunder as createV2 } from '../out/thunder_lightning.js';
const a = createV1(new THREE.Scene(), {});
const b = createV2(new THREE.Scene(), {});
const keys = (o) => Object.keys(o).sort();
const diff = (oldK, newK) => ({ missing: oldK.filter((k) => !newK.includes(k)), added: newK.filter((k) => !oldK.includes(k)) });
const out = {
  returnKeys: { old: keys(a).length, new: keys(b).length, ...diff(keys(a), keys(b)) },
  counts: { old: keys(a.counts).length, new: keys(b.counts).length, ...diff(keys(a.counts), keys(b.counts)) },
  materials: { old: keys(a.materials), new: keys(b.materials), ...diff(keys(a.materials), keys(b.materials)) },
  uniforms: { old: keys(a.uniforms), new: keys(b.uniforms), ...diff(keys(a.uniforms), keys(b.uniforms)) },
  config: { old: keys(a.config).length, new: keys(b.config).length, ...diff(keys(a.config), keys(b.config)) },
  countsAllFiniteNew: Object.values(b.counts).every((v) => typeof v === 'number' && Number.isFinite(v)),
};
a.dispose(); b.dispose();
console.log(JSON.stringify(out, null, 1));
