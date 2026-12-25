// metrics.mjs — deterministic audit dump for neon_life v2 (m13). Writes audits/metrics.json.
import * as THREE from 'three';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createNeonLife } from '../out/neon_life.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = resolve(HERE, '..');
const OUT = resolve(BASE, 'audits');
mkdirSync(OUT, { recursive: true });

function cam() {
  const c = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
  c.position.set(-22, 6, -33.6); c.updateMatrixWorld(); c.updateProjectionMatrix();
  return c;
}
function run(label, opts) {
  const scene = new THREE.Scene();
  const life = createNeonLife(scene, opts);
  const c = life.counts;
  for (let i = 0; i < 60; i++) life.update(1 / 60, i / 60, cam(), { nightF: 1, duskF: 0, stormF: 0 });
  const kinds = {};
  for (const a of life.anchors) kinds[a.kind] = (kinds[a.kind] || 0) + 1;
  const mkinds = {};
  for (const m of life.layout.mounts.slice(0, c.beams)) mkinds[m.kind] = (mkinds[m.kind] || 0) + 1;
  const row = {
    label, planSource: c.planSource, lanes: c.lanes, arcs: c.arcs, cars: c.cars, beacons: c.beacons,
    anchorKinds: kinds, dynamicBeacons: c.dynamicBeacons, beams: c.beams, beamMounts: mkinds,
    pillars: c.pillars, draws: c.draws, tris: c.tris, trafficTris: c.trafficTris, beamTris: c.beamTris, pillarTris: c.pillarTris,
    obstacles: c.obstacles, droppedLanes: c.droppedLanes, fallbackLanes: c.fallbackLanes, lanesInfo: c.laneInfo,
  };
  life.dispose();
  return row;
}

const rows = [];
rows.push(run('default-density1', { density: 1.0, pixelRatio: 1.5 }));
rows.push(run('default-density0.8', { density: 0.8, pixelRatio: 1.5 }));
rows.push(run('default-density0.55-std', { density: 0.55, pixelRatio: 1 }));
const m12 = resolve(BASE, '../m12/out/round8_plan.json');
if (existsSync(m12)) {
  const raw = JSON.parse(readFileSync(m12, 'utf8'));
  rows.push(run('m12-round8-plan', { density: 1.0, plan: raw, pixelRatio: 1.5 }));
}
const jsSha = createHash('sha256').update(readFileSync(resolve(BASE, 'out/neon_life.js'))).digest('hex');
const out = { module: 'neon_life.js', round: 8, member: 'm13', sha256: jsSha, rows };
writeFileSync(resolve(OUT, 'metrics.json'), JSON.stringify(out, null, 1) + '\n');
for (const r of rows) console.log(r.label, JSON.stringify({ lanes: r.lanes, arcs: r.arcs, cars: r.cars, beacons: r.beacons, beams: r.beams, draws: r.draws, tris: r.tris, source: r.planSource }));
console.log('sha256', jsSha);
