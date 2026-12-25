import * as THREE from '../../../../node_modules/three/build/three.module.js';
const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0.25, 0.6, 1.45, 'XYZ'));
console.log(m.elements.map(x=>+x.toFixed(4)).join(','));
const e = new THREE.Euler(0.25, 0.6, 1.45, 'XYZ');
const v = new THREE.Vector3(0, 1, 0).applyEuler(e);
console.log('up ->', v.toArray().map(x=>+x.toFixed(4)));
const v2 = new THREE.Vector3(1, 0, 0).applyEuler(e);
console.log('x ->', v2.toArray().map(x=>+x.toFixed(4)));
