#!/usr/bin/env node
// Export the Round 8 megacity instance table without needing the real GLBs: a stub loader returns
// small box trees carrying every asset / kit node name, so createMegacity() produces exactly the
// placement records the real run produces (placement depends only on the plan tables + the R7
// occupancy table, never on GLB geometry).
//
//   node scripts/make_plan.mjs            -> out/round8_plan.json
//
// Fields per instance: { name, asset, node, kind, x, y, z, ry, scale, sx, sy, sz } + extras.
// Also exports droppedSkyline, the occupancy circles (R7 giants / kept skyline towers / ad rings /
// maglev rings + the placed R8 pieces) and the full auto-avoidance log.

import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const TMP = path.resolve(HERE, '..', '.scratch', 'plan_tmp');

fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('make_plan stub'); }\n");
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');

const { createMegacity, MEGACITY_ASSETS, R7_OCCUPANCY, R8_NOMINAL } = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);

// ── stub GLB trees ────────────────────────────────────────────────────────────────────────────
const mats = {};
const mat = (name) => (mats[name] || (mats[name] = new THREE.MeshStandardMaterial({ name })));
const geo = new THREE.BoxGeometry(2, 2, 2);
const mk = (name, m = 'mega_steel') => { const o = new THREE.Mesh(geo, mat(m)); o.name = name; return o; };
const grp = (name, ...kids) => { const g = new THREE.Group(); g.name = name; for (const k of kids) g.add(k); return g; };

const models = new Map();
models.set('mega_spire', grp('spire_root', mk('spire_base', 'mega_steel'), mk('spire_crown', 'neon_cyan')));
models.set('mega_arcology_a', grp('arcology_root', mk('arcology_assembly', 'mega_hull')));
models.set('mega_arcology_b', grp('arcology_b_root', mk('twin_a', 'mega_hull'), mk('twin_b', 'mega_hull')));
{
  const kids = [];
  for (let i = 0; i < 28; i++) kids.push(grp('sky_tower_' + String(i).padStart(2, '0'), mk('t' + i, i % 2 ? 'mega_windows' : 'mega_dark')));
  kids.push(grp('sky_landmark_antenna', mk('a', 'neon_red')));
  kids.push(grp('sky_landmark_dome', mk('d', 'mega_glass')));
  kids.push(grp('sky_landmark_monolith', mk('m', 'neon_cyan')));
  models.set('mega_skyline', grp('skyline_root', ...kids));
}
models.set('mega_maglev', grp('maglev_kit', grp('maglev_span', mk('s', 'mega_steel')), grp('maglev_pylon', mk('p', 'mega_hull')), grp('maglev_station', mk('st', 'mega_windows'))));
models.set('mega_holo_ads', grp('ads_kit', ...['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon'].map((n) => grp(n, mk(n + '_mesh', 'neon_amber')))));
models.set('mega_airships', grp('airships_kit', ...['airship_a', 'airship_b'].map((n) => grp(n, mk(n + '_mesh', 'mega_hull')))));
models.set('mega_gate', grp('gate_root', mk('gate_ring', 'neon_cyan'), mk('pylon_l', 'mega_dark'), mk('pylon_r', 'mega_dark')));
models.set('mega_refinery', grp('refinery_root', mk('stack_1', 'mega_windows'), mk('tank_1', 'mega_rust')));
models.set('mega_rimwall', grp('rimwall_kit', grp('rimwall_a', mk('a', 'mega_windows')), grp('rimwall_b', mk('b', 'mega_windows'))));
models.set('mega_skyring', grp('skyring_kit', grp('skyring_span', mk('s', 'neon_cyan')), grp('skyring_pier', mk('p', 'mega_steel'))));
models.set('mega_pyramid', grp('pyramid_root', mk('pyramid_assembly', 'mega_windows')));
models.set('mega_stadium', grp('stadium_root', mk('stadium_assembly', 'mega_windows')));
models.set('mega_megablocks', grp('megablocks_kit', ...'abcdef'.split('').map((c) => grp('megablock_' + c, mk(c, 'mega_windows')))));
models.set('mega_holotower', grp('holotower_root', mk('holotower_assembly', 'mega_windows')));
models.set('mega_flagship', grp('flagship_kit', grp('mothership_a', mk('m', 'mega_hull')), grp('escort_a', mk('e', 'mega_hull'))));
models.set('mega_arch', grp('arch_root', mk('arch_assembly', 'mega_windows')));

for (const n of MEGACITY_ASSETS) if (!models.has(n)) throw new Error('stub missing ' + n);

const scene = new THREE.Scene();
const mg = await createMegacity(scene, { loader: async (n) => {
  const m = models.get(n);
  if (!m) throw new Error('missing ' + n);
  return m;
} });

// ── normalise rows ────────────────────────────────────────────────────────────────────────────
const r4 = (v) => +Number(v || 0).toFixed(4);
const r6 = (v) => +Number(v || 0).toFixed(6);
const r5 = (v) => +Number(v || 0).toFixed(5);
function row(r) {
  const sc = r.scale ?? 1;
  const out = {
    name: r.name, asset: r.asset, node: r.node ?? null, kind: r.kind,
    x: r4(r.x), y: r4(r.y), z: r4(r.z), ry: r6(r.ry), scale: r4(sc),
    sx: r5(r.sx ?? sc), sy: r5(r.sy ?? sc), sz: r5(r.sz ?? sc),
  };
  if (r.ring !== undefined && r.kind === 'maglev') out.ring = r.ring;
  if (r.mode !== undefined) out.mode = r.mode;
  if (r.azDeg !== undefined) out.azDeg = r.azDeg;
  if (r.index !== undefined && (r.kind === 'rimwall' || r.kind === 'skyring')) out.index = r.index;
  if (r.part) out.part = r.part;
  if (r.slot !== undefined) { out.slot = r.slot; out.slotAzDeg = r.slotAzDeg; out.shiftDeg = r.shiftDeg; out.ringR = r.ringR; }
  if (r.designRadius !== undefined) { out.designRadius = r.designRadius; out.minGap = r.minGap; }
  if (r.nudgedFrom !== undefined && r.nudgedFrom !== null) { out.nudgedFrom = r.nudgedFrom; out.nudgeDeg = r.nudgeDeg; }
  if (r.radius !== undefined && r.kind === 'monument') out.radius = r.radius;
  if (r.height !== undefined && r.kind === 'monument') out.height = r.height;
  return out;
}
const instances = mg.instances.map(row);

// ── plan document ─────────────────────────────────────────────────────────────────────────────
const L = mg.layout;
const pad2 = (i) => String(i).padStart(2, '0');
const skylineKept = R7_OCCUPANCY.skyline.filter((t) => !mg.droppedSkyline.includes(t.name)).map((t) => t.name);
const baseDrop = [...new Set(mg.droppedSkyline)].filter((n) => !L.droppedSkyline.some((d) => d.name === n)).sort();

const occupancy = L.occupancy.map((o) => {
  const rec = { kind: o.kind, name: o.name, shape: o.shape };
  if (o.azDeg !== undefined) rec.azDeg = o.azDeg;
  if (o.scale !== undefined) rec.scale = o.scale;
  if (o.y !== undefined) rec.y = o.y;
  if (o.segments !== undefined) rec.segments = o.segments;
  return rec;
});
// placed R8 circles/rects (what a future piece would have to avoid)
for (const r of L.rimwall) occupancy.push({ kind: 'r8_rimwall', name: r.name, shape: { kind: 'rect', x: r4(r.x), z: r4(r.z), az: r6(r.azDeg * Math.PI / 180), hw: 113.8804, hd: 24 }, azDeg: r.azDeg, ring: r.ring, placedRadius: r.placedRadius });
for (const r of L.skyring) occupancy.push({ kind: 'r8_skyring', name: r.name, part: r.part, shape: { kind: 'circle', x: r4(r.x), z: r4(r.z), r: r.part === 'pier' ? 14.5 : 68.4 }, y: r.y, azDeg: r.azDeg });
for (const k of ['pyramid', 'stadium', 'arch', 'holotower']) {
  const m = L.monuments[k];
  if (!m) continue;
  const shape = k === 'arch'
    ? { kind: 'rect', x: r4(m.x), z: r4(m.z), az: r6(m.azDeg * Math.PI / 180), hw: 270, hd: 45 }
    : { kind: 'circle', x: r4(m.x), z: r4(m.z), r: m.radius };
  occupancy.push({ kind: 'r8_monument', name: k, shape, azDeg: m.azDeg, ring: m.ring, height: m.height });
}
for (const b of L.megablocks) occupancy.push({ kind: 'r8_megablock', name: b.name, shape: { kind: 'circle', x: r4(b.x), z: r4(b.z), r: b.designRadius }, azDeg: b.azDeg, ring: b.ringR });

const doc = {
  schema: 'rsb.round8-plan/v1',
  round: 'RED STARBASE Round 8 — Sky Dome Siege megacity',
  generated_by: '.ultramath/smy2ic203/m12/scripts/make_plan.mjs',
  source: 'out/megacity.js createMegacity() with stub loader (placements identical to the real run)',
  coordinate_system: {
    up: '+Y', east: '+X', south: '+Z', units: 'm',
    yaw: 'three.js rotation.y: local +X -> (cos ry, -sin ry) [x,z], local +Z -> (sin ry, cos ry); ring pieces ry = -az - pi/2 (local +X = CCW tangent, local +Z = inward)',
    az_deg: 'atan2(dz, dx): 0=+X(east), 90=+Z(south)',
  },
  counts: {
    instances: instances.length,
    byKind: instances.reduce((m, r) => { m[r.kind] = (m[r.kind] || 0) + 1; return m; }, {}),
    droppedSkyline: mg.droppedSkyline.length,
    skylineKept: skylineKept.length,
    r8: {
      rimwall: L.rimwall.length, rimwallDropped: L.rimwallDropped.length,
      skyring: L.skyring.length, megablocks: L.megablocks.length, megablocksSkipped: L.megablocksSkipped.length,
      monuments: Object.values(L.monuments).filter(Boolean).length, flagship: L.flagship.length,
    },
  },
  missing: mg.missing,
  statsStub: {
    note: 'stub loader: 1 box mesh per node, not representative of real GLB tris/draws',
    draws: mg.stats.draws, tris: mg.stats.tris, verts: mg.stats.verts, materials: mg.stats.materials,
    drawsByGroup: mg.stats.drawsByGroup,
  },
  droppedSkyline: mg.droppedSkyline,
  skyline: {
    baseDrop,
    collisionDrop: L.droppedSkyline,
    kept: skylineKept,
    moved: { sky_landmark_dome: 288, sky_landmark_monolith: 304 },
    note: 'mega_skyline.glb carries the 28 towers + 3 landmarks internally; skip nodes listed in droppedSkyline and re-seat dome/monolith at 288/304 deg (R7 fix, unchanged)',
  },
  round8: {
    rimwall: {
      radius: 440, segments: 12, startAngleDeg: 15, stepDeg: 30,
      placedRadius: L.rimwall.length ? L.rimwall[0].placedRadius : +(440 * Math.cos(15 * Math.PI / 180)).toFixed(4),
      sx: L.rimwall.length ? L.rimwall[0].sx : +(2 * 440 * Math.sin(15 * Math.PI / 180) / 228).toFixed(6),
      length: 228, halfDepth: 24,
      kept: L.rimwall.map((r) => ({ index: r.index, azDeg: r.azDeg, node: r.node })),
      dropped: L.rimwallDropped,
      note: 'chord modules: ends lie on r=440 (centre at 440*cos(15 deg)); radial band r 401..463 at the module centre, outer corners 463.2',
    },
    skyring: {
      radius: 264, y: 96, segments: 12, startAngleDeg: 15, stepDeg: 30,
      placedRadius: L.skyring.length ? L.skyring[0].placedRadius : +(264 * Math.cos(15 * Math.PI / 180)).toFixed(4),
      sx: L.skyring.length ? L.skyring[0].sx : +(2 * 264 * Math.sin(15 * Math.PI / 180) / 136).toFixed(6),
      spanLength: 136, piers: L.skyring.filter((r) => r.part === 'pier').map((r) => r.index),
      note: 'span ends lie on r=264 (centre 255.004), y=96..105; piers at the span centres y=0..96',
    },
    monuments: ['pyramid', 'stadium', 'arch', 'holotower'].map((k) => {
      const m = L.monuments[k];
      return m ? { key: k, asset: m.asset, node: m.node, x: r4(m.x), y: r4(m.y), z: r4(m.z), ry: r6(m.ry), ring: m.ring, azDeg: m.azDeg, radius: m.radius, height: m.height, nudgedFrom: m.nudgedFrom, nudgeDeg: m.nudgeDeg } : { key: k, placed: false };
    }),
    megablocks: L.megablocks.map((b) => ({ name: b.name, node: b.node, slot: b.slot, slotAzDeg: b.slotAzDeg, azDeg: b.azDeg, shiftDeg: b.shiftDeg, ringR: b.ringR, x: r4(b.x), z: r4(b.z), designRadius: b.designRadius, minGap: b.minGap })),
    megablocksSkipped: L.megablocksSkipped,
    flagship: L.flagship,
  },
  occupancy,
  nominalRadii: R8_NOMINAL,
  occupancyNote: 'shape frame for every rect: centre (x,z), az = position azimuth in radians; local +X = CCW tangent (-sin az, cos az), local +Z = inward (-cos az, -sin az); hw = half-extent along +X, hd = half-extent along +Z. r7_ad = measured mega_holo_ads.glb local extents (billboard_a 81x9, billboard_b 36x12, billboard_c 120x12, neon_arch 72x10, light_pylon r=13). r8_rimwall chords 227.8x48, r8_skyring span r=68.4 / pier r=14.5, monuments = the WP agreed radii: pyramid r=180, stadium r=185, arch rect 540x90 (R=260), holotower r=80; megablocks = measured half-diagonal per design (55..70 m).',
  autoAvoidanceLog: L.log,
  instances,
};

fs.mkdirSync(OUT, { recursive: true });
const outFile = path.join(OUT, 'round8_plan.json');
fs.writeFileSync(outFile, JSON.stringify(doc, null, 1));

const byKind = doc.counts.byKind;
console.log(`wrote ${outFile} — ${instances.length} instances`, JSON.stringify(byKind));
console.log('droppedSkyline', mg.droppedSkyline.length, mg.droppedSkyline.join(' '));
console.log('mis', JSON.stringify(mg.missing));
console.log('monuments', doc.round8.monuments.map((m) => m.key + ':' + (m.azDeg ?? '-') + (m.nudgeDeg ? `(nudge ${m.nudgeDeg})` : '')).join('  '));
console.log('rimwall kept', doc.round8.rimwall.kept.map((r) => r.azDeg).join(','), 'dropped', doc.round8.rimwall.dropped.map((r) => r.azDeg + '(' + r.by + ')').join(','));
console.log('megablocks', doc.round8.megablocks.map((b) => `${b.slot}->${b.azDeg}@${b.ringR}:${b.node}[R${b.designRadius}/gap${b.minGap}]`).join(' '));
console.log('skipped', JSON.stringify(doc.round8.megablocksSkipped));
console.log('stub stats', JSON.stringify(doc.statsStub));
fs.rmSync(TMP, { recursive: true, force: true });
