#!/usr/bin/env node
// Radial top-surface profile (ray-cast down) at a given azimuth.
// Usage: node probe_radial.mjs <glb> <node> <azDeg> <rMax> <step> [yStart]
import * as THREE from 'three';
import { loadHost } from './ray_footprint.mjs';
const [file, nodeName, azS, rMaxS, stepS, yStartS] = process.argv.slice(2);
const az = +azS * Math.PI / 180, rMax = +rMaxS, step = +stepS;
const host = await loadHost(file, nodeName);
const rc = new THREE.Raycaster(); rc.far = 5000;
const down = new THREE.Vector3(0, -1, 0);
const y0 = yStartS ? +yStartS : host.box.max.y + 100;
let out = '';
for (let r = 0; r <= rMax + 1e-9; r += step) {
  rc.set(new THREE.Vector3(r * Math.cos(az), y0, r * Math.sin(az)), down);
  const hits = rc.intersectObjects(host.meshes, false);
  out += `r=${r.toFixed(1).padStart(5)} y=${hits.length ? hits[0].point.y.toFixed(1).padStart(6) : '  --'}\n`;
}
console.log(out.trimEnd());
