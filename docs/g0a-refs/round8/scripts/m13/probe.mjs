import * as THREE from 'three';
import { createNeonLife } from '../out/neon_life.js';
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(60, 16/9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const life = createNeonLife(scene, { density: 1.0, pixelRatio: 1.5 });
const c = life.counts;
console.log('lanes', c.lanes, 'arcs', c.arcs, 'cars', c.cars, 'beacons', c.beacons, 'beams', c.beams, 'draws', c.draws, 'tris', c.tris, 'source', c.planSource);
console.log('dropped', JSON.stringify(c.droppedLanes));
console.log('fallback', JSON.stringify(c.fallbackLanes));
for (const l of c.laneInfo) console.log(JSON.stringify(l));
// anchor kinds summary
const byKind = {};
for (const a of life.anchors) byKind[a.kind] = (byKind[a.kind]||0)+1;
console.log('anchors', JSON.stringify(byKind));
console.log('mounts by kind', JSON.stringify(life.layout.mounts.slice(0,18).reduce((m,x)=>{m[x.kind]=(m[x.kind]||0)+1;return m;},{})));
console.log('materials', life.materials.map(m=>m.name));
let mun = 0;
for (let i=0;i<120;i++) life.update(1/60, i/60, cam, { nightF: Math.min(1,i/60), duskF: i<20?0.5:0, stormF: 0.1 });
for (const m of life.materials) for (const k of Object.keys(m.uniforms)) { const v = m.uniforms[k].value; if (typeof v === 'number' && !Number.isFinite(v)) { console.log('NONFINITE', m.name, k); mun++; } }
console.log('nonfinite uniforms', mun);
let meshes=0, pts=0, tris=0, attrsOk=true;
life.group.traverse(o => { if (o.isMesh) { meshes++; const idx=o.geometry.getIndex(); if (idx) tris += idx.count/3; } if (o.isPoints) pts++; });
console.log('meshes', meshes, 'points', pts, 'tris(real)', tris);
life.dispose();
