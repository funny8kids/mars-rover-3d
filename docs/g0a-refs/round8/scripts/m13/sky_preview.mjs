// sky_preview.mjs — CPU projection audit for neon_life v2: samples the live traffic lanes at
// t=30 s (same analytic formula as TRAFFIC_VS), the beacon anchors, the searchlight cones and the
// sky pillar, projects them through three.js cameras for the pit views, writes point lists to
// previews/sky_points_<view>.json + prints how many of each land inside the 60° frame.
import * as THREE from 'three';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createNeonLife } from '../out/neon_life.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = resolve(HERE, '..');
const PREV = resolve(BASE, 'previews');
mkdirSync(PREV, { recursive: true });
const TAU = Math.PI * 2;

const scene = new THREE.Scene();
const life = createNeonLife(scene, { density: 1.0, pixelRatio: 1 });
const T = 30.0;

// ── sample car head/tail positions from the traffic buffers (shader formula) ──
const traffic = life.group.children[0];
const aLane = traffic.geometry.getAttribute('aRing').array;
const aArc = traffic.geometry.getAttribute('aArc').array;
const aBody = traffic.geometry.getAttribute('aBody').array;
const aHead = traffic.geometry.getAttribute('aHead').array;
const aTail = traffic.geometry.getAttribute('aTail').array;
const cars = [];
for (let c = 0; c < aLane.length / 16; c++) {   // 4 verts per car × 4 floats
  const i = c * 16;                              // vertex 0 of the quad (t=0 tail)
  const R = aLane[i], y = aLane[i + 1], spd = aLane[i + 2], ph = aLane[i + 3];
  const a0 = aArc[i], span = aArc[i + 1], fade = aArc[i + 2];
  const len = aBody[i], hero = aBody[i + 3];
  const arcLen = Math.max(span * R, 1);
  const u = ((ph + spd * T / arcLen) % 1 + 1) % 1;
  const dir = spd < 0 ? -1 : 1;
  const angHead = a0 + u * span;
  const angTail = angHead - dir * len / R;
  const bob = 0.7 * Math.sin(T * 0.23 + aBody[i + 2] * TAU);
  let a = 1;
  if (fade > 0) a = Math.max(0, Math.min(1, u / fade)) * Math.max(0, Math.min(1, (1 - u) / fade));
  cars.push({
    tail: [R * Math.cos(angTail), y + bob, R * Math.sin(angTail)],
    head: [R * Math.cos(angHead), y + bob, R * Math.sin(angHead)],
    col: [aHead[c * 12], aHead[c * 12 + 1], aHead[c * 12 + 2]],
    alpha: a, hero,
  });
}

// ── beacons after one update (dynamic orbit + bob positions) ──
const camTmp = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
camTmp.position.set(-22, 3, -33.6); camTmp.updateMatrixWorld();
life.update(1 / 60, T, camTmp, { nightF: 1, duskF: 0 });
const posAttr = life.group.children[1].geometry.getAttribute('position');
const colAttr = life.group.children[1].geometry.getAttribute('aColor');
const beacons = [];
for (let i = 0; i < posAttr.count; i++) {
  beacons.push({ p: [posAttr.getX(i), posAttr.getY(i), posAttr.getZ(i)], col: [colAttr.getX(i), colAttr.getY(i), colAttr.getZ(i)] });
}

// ── searchlight cones (origin -> head at t=T, same sway as BEAM_VS) ──
const beams = [];
{
  const mesh = life.group.children[2];
  const aOrigin = mesh.geometry.getAttribute('aOrigin').array;
  const aAxis = mesh.geometry.getAttribute('aAxis').array;
  const aColor = mesh.geometry.getAttribute('aColor').array;
  const aPhase = mesh.geometry.getAttribute('aPhase').array;
  const aLen = mesh.geometry.getAttribute('aLen').array;
  const stride = 21 * 2;   // (SEG+1)*2 verts per beam
  for (let b = 0; b * stride * 3 < aOrigin.length; b++) {
    const i = b * stride * 3;
    const len = aLen[b * stride];
    const ph = aPhase[b * stride];
    const sw = T * 0.16 + ph;
    let dx = aAxis[i] + Math.sin(sw) * 0.44;
    const dy = aAxis[i + 1];
    let dz = aAxis[i + 2] + Math.cos(sw * 0.83 + 1.3) * 0.44;
    const l = Math.hypot(dx, dy, dz); dx /= l; dz /= l;
    beams.push({
      o: [aOrigin[i], aOrigin[i + 1], aOrigin[i + 2]],
      h: [aOrigin[i] + dx * len, aOrigin[i + 1] + dy / l * len, aOrigin[i + 2] + dz * len],
      col: [aColor[i], aColor[i + 1], aColor[i + 2]],
      len,
    });
  }
}
const pillar = { base: [-300, 912, -700], top: [-300, 2612, -700] };

// ── views ──
const views = [
  { name: 'start_west', pos: [-22, 3, -33.6], look: [-122, 3, -33.6], fov: 60 },
  { name: 'start_up18', pos: [-22, 3, -33.6], look: [-122, 3 + 100 * Math.tan(18 * Math.PI / 180), -33.6], fov: 60 },
  { name: 'hub_up28_az250', pos: [0, 3, 0], look: [100 * Math.cos(250 * Math.PI / 180), 3 + 100 * Math.tan(28 * Math.PI / 180), 100 * Math.sin(250 * Math.PI / 180)], fov: 60 },
  { name: 'site_s_south', pos: [0, 3, 200], look: [0, 3 + 100 * Math.tan(10 * Math.PI / 180), 300], fov: 60 },
  { name: 'hub_up46_az247_spire', pos: [0, 3, 0], look: [100 * Math.cos(247 * Math.PI / 180), 3 + 100 * Math.tan(46 * Math.PI / 180), 100 * Math.sin(247 * Math.PI / 180)], fov: 60 },
];
const W = 960, H = 540;
const summary = [];
for (const v of views) {
  const cam = new THREE.PerspectiveCamera(v.fov, 16 / 9, 0.4, 9000);
  cam.position.set(...v.pos);
  cam.lookAt(new THREE.Vector3(...v.look));
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  const proj = (p) => {
    const q = new THREE.Vector3(p[0], p[1], p[2]).project(cam);
    return [Math.round((q.x * 0.5 + 0.5) * W), Math.round((1 - (q.y * 0.5 + 0.5)) * H), q.z];
  };
  const out = { view: v.name, W, H, cars: [], beacons: [], beams: [], pillar: null };
  let carIn = 0, carSeen = 0, bIn = 0, beamIn = 0, pillarIn = false;
  for (const c of cars) {
    if (c.alpha <= 0.02) continue;
    carSeen++;
    const a = proj(c.tail), b = proj(c.head);
    if (a[2] < 1 && b[2] < 1 && a[2] > -1 && b[2] > -1
      && a[0] >= -50 && a[0] <= W + 50 && b[0] >= -50 && b[0] <= W + 50
      && a[1] >= -50 && a[1] <= H + 50 && b[1] >= -50 && b[1] <= H + 50) {
      carIn++;
      out.cars.push({ a: [a[0], a[1]], b: [b[0], b[1]], col: c.col, alpha: c.alpha, hero: c.hero });
    }
  }
  for (const b of beacons) {
    const q = new THREE.Vector3(...b.p).project(cam);
    if (q.z > 1 || q.z < -1) continue;
    const x = Math.round((q.x * 0.5 + 0.5) * W), y = Math.round((1 - (q.y * 0.5 + 0.5)) * H);
    if (x < 0 || x > W || y < 0 || y > H) continue;
    bIn++;
    out.beacons.push({ p: [x, y], col: b.col });
  }
  for (const b of beams) {
    const a = proj(b.o), h = proj(b.h);
    // clip the head to a reasonable screen distance (projection of far points can wrap)
    if (a[2] > 1 || a[2] < -1) continue;
    if (h[2] > 1 || h[2] < -1) {
      // sample along the beam, keep the in-frame part
      let last = null;
      for (let s = 0; s <= 20; s++) {
        const p = [0, 1, 2].map((k) => b.o[k] + (b.h[k] - b.o[k]) * (s / 20));
        const q = new THREE.Vector3(...p).project(cam);
        if (q.z > 1 || q.z < -1) break;
        last = [Math.round((q.x * 0.5 + 0.5) * W), Math.round((1 - (q.y * 0.5 + 0.5)) * H)];
      }
      if (last) { beamIn++; out.beams.push({ a: [a[0], a[1]], b: last, col: b.col }); }
    } else {
      let inFrame = false;
      for (let s = 0; s <= 20; s++) {
        const p = [0, 1, 2].map((k) => b.o[k] + (b.h[k] - b.o[k]) * (s / 20));
        const q = new THREE.Vector3(...p).project(cam);
        const x = (q.x * 0.5 + 0.5) * W, y = (1 - (q.y * 0.5 + 0.5)) * H;
        if (q.z < 1 && q.z > -1 && x > -100 && x < W + 100 && y > -100 && y < H + 100) { inFrame = true; break; }
      }
      if (inFrame) { beamIn++; out.beams.push({ a: [a[0], a[1]], b: [h[0], h[1]], col: b.col }); }
    }
  }
  {
    let any = false;
    const pts = [];
    for (let s = 0; s <= 24; s++) {
      const p = [0, 1, 2].map((k) => pillar.base[k] + (pillar.top[k] - pillar.base[k]) * (s / 24));
      const q = new THREE.Vector3(...p).project(cam);
      if (q.z > 1 || q.z < -1) continue;
      const x = (q.x * 0.5 + 0.5) * W, y = (1 - (q.y * 0.5 + 0.5)) * H;
      if (x > -200 && x < W + 200 && y > -200 && y < H + 400) any = true;
      pts.push([Math.round(x), Math.round(y)]);
    }
    if (any) { pillarIn = true; out.pillar = pts; }
  }
  out.stats = { carsSeen: carSeen, carsInFrame: carIn, beaconsTotal: beacons.length, beaconsInFrame: bIn, beamsTotal: beams.length, beamsInFrame: beamIn, pillarInFrame: pillarIn };
  writeFileSync(resolve(PREV, `sky_points_${v.name}.json`), JSON.stringify(out));
  summary.push({ view: v.name, ...out.stats });
}
console.log(JSON.stringify({ sky_preview: 'neon_life_v2', t: T, carsTotal: cars.length, beaconsTotal: beacons.length, beamsTotal: beams.length, views: summary }, null, 0));
life.dispose();
