#!/usr/bin/env node
// scripts/vis_probe.mjs — quick projection table for the FIREWORKS_SITES against the archived
// R10 camera poses (corrected photo lookAt: pose().y + 1.3 = ground + 1.3, chase: ground+1.36).
import * as THREE from 'three';
import { readFileSync, existsSync } from 'node:fs';
import { FIREWORKS_SITES } from '../out/fireworks.js';

const POSE = '.ultramath/smy30sq63/m13/previews';
const RIDE = 0.46;
function camFor(view, chase) {
  const fn = `${POSE}/base10_${view}.json`;
  if (!existsSync(fn)) return null;
  const j = JSON.parse(readFileSync(fn, 'utf8'));
  const c = j.info.camera, rv = j.info.rover;
  const cam = new THREE.PerspectiveCamera(c.fov, 1280 / 720, 0.4, 9000);
  cam.position.set(...c.pos);
  const ground = rv.pos[1] - RIDE;
  if (!chase) {
    cam.lookAt(rv.pos[0], ground + 1.3, rv.pos[2]);
  } else {
    const yaw = rv.yaw, fx = Math.sin(yaw), fz = Math.cos(yaw);
    cam.lookAt(rv.pos[0] + fx * 4.23, ground + 1.36, rv.pos[2] + fz * 4.23);
  }
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  return cam;
}
const views = {};
for (const v of ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']) views[v] = camFor(v, false);
for (const v of ['chase_start', 'chase_hub']) views[v] = camFor(v, true);

for (const s of FIREWORKS_SITES) {
  const az = s.az * Math.PI / 180;
  const p = new THREE.Vector3(s.r * Math.cos(az), s.y, s.r * Math.sin(az));
  const row = [];
  for (const [name, cam] of Object.entries(views)) {
    const q = p.clone().project(cam);
    if (q.z > -1 && q.z < 1 && Math.abs(q.x) <= 1 && Math.abs(q.y) <= 1) {
      row.push(`${name}:(${q.x.toFixed(2)},${q.y.toFixed(2)})`);
    }
  }
  console.log(s.name.padEnd(4), `az${String(s.az).padStart(3)} r${s.r} y${s.y}`.padEnd(22), row.join(' '));
}
