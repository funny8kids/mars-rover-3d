#!/usr/bin/env node
// m12 (R11) -- recommended-mount probe for mega_festival_kit.glb.
// Reads audits/anchors.json (local anchors written by anchors.py), resolves recommended seats
// against the shipped R10 layout (src/world/megacity.js, read-only import) with the same host-local
// transform rules as computeShowMounts/computeCrownMounts, checks clearance to all 41 existing
// R9/R10 show mounts, measures plaza ground height (src/world/height.js), and appends
// `recommended_mounts`, `firework_launch_points`, `avoid` to audits/anchors.json; also writes
// audits/mount_probe.json.  No files outside .ultramath/smy3piz6g/m12/ are touched.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  computeRound8Layout, DEFAULT_PLAN, computeShowMounts, computeCrownMounts,
} from '../../../../src/world/megacity.js';
import { heightAt } from '../../../../src/world/height.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const AUD = path.join(HERE, '..', 'audits');
const ANCH = path.join(AUD, 'anchors.json');
const A = JSON.parse(fs.readFileSync(ANCH, 'utf8'));
const D2R = Math.PI / 180, R2D = 180 / Math.PI;

const L = computeRound8Layout(DEFAULT_PLAN);
const existing = [...computeShowMounts(DEFAULT_PLAN, L), ...computeCrownMounts(DEFAULT_PLAN, L)];

// host-local -> world, identical to megacity.js computeShowMounts / computeCrownMounts
function hostWorld(h, lx, ly, lz, lryDeg, scale) {
  const hsx = h.sx ?? h.scale ?? 1, hsy = h.sy ?? h.scale ?? 1, hsz = h.sz ?? h.scale ?? 1;
  const hry = h.ry || 0, hc = Math.cos(hry), hs = Math.sin(hry);
  const x = (h.x || 0) + hsx * lx * hc + hsz * lz * hs;
  const y = (h.y || 0) + hsy * ly;
  const z = (h.z || 0) - hsx * lx * hs + hsz * lz * hc;
  return { x, y, z, ry: hry + lryDeg * D2R, scale };
}

function nearestExisting(x, z) {
  let best = 1e9, who = '';
  for (const m of existing) {
    const d = Math.hypot(m.x - x, m.z - z);
    if (d < best) { best = d; who = m.name; }
  }
  return { dist_m: +best.toFixed(2), nearest: who };
}

function round3(v) { return Math.round(v * 1e3) / 1e3; }
function round4(v) { return Math.round(v * 1e4) / 1e4; }

const mounts = [];

// ── 1) lantern_rig x6 on the FREE second tower (tower_b) of every kept rimwall chord ──────────
//    Measured tower_b tops (megacity.js HOST_ANCHORS): rimwall_a (+76, 179.2, 16),
//    rimwall_b (-80, 178.9, 16).  R10 seats laser_mast / holo_ribbon on the OTHER tower (tower_a:
//    rimwall_a -76 / rimwall_b +80).  Origin y = top + 0.15 so the 0.65 m base collar sits on the
//    measured tower top while the 1.2 m base embed stays >= 0.99 m inside the tower at scale 0.95-1.05.
const RW_MULT = [0.95, 1.0, 1.05];
let ri = 0;
for (const rec of L.rimwall) {
  const isA = rec.node === 'rimwall_a';
  const lx = isA ? 76.0 : -80.0;
  const top = isA ? 179.2 : 178.9;
  const ly = round4(top + 0.15);
  const lz = 16.0;
  const scale = round4(1.0 * RW_MULT[ri % 3]);
  const w = hostWorld(rec, lx, ly, lz, 0, scale);
  mounts.push({
    id: `lantern_${rec.name}_tower_b`, node: 'lantern_rig', space: 'host-local',
    host: rec.name, host_node: rec.node, host_anchor: 'tower_b',
    lx, ly, lz, lry_deg: 0.0, scale,
    x: round3(w.x), y: round3(w.y), z: round3(w.z), ry_deg: round4(w.ry * R2D),
    seat_basis: `measured tower_b top y=${top} (megacity.js HOST_ANCHORS) + 0.15 m; base spans y -1.2..0.65 locals -> bottom ${(ly - 1.2 * scale).toFixed(2)} (>=0.99 m inside the tower), base collar top ${(ly + 0.65 * scale).toFixed(2)} sits on the tower top`,
    clearance: nearestExisting(w.x, w.z),
    note: 'free second tower of a kept rimwall chord; R9/R10 hardware sits on tower_a (opposite end of the chord). lry=0 keeps the 12.4 m lantern span tangent to the ring.',
  });
  ri++;
}

// ── 2) mortar_pod x4 on the pyramid outer merlon ring (az 0/90/180/270, r=27.5) ──────────────
//    R9 beam_pod (r 23.5) and R10 sky_fan (r 24) occupy the DIAGONAL azimuths 45+90k; the
//    outer merlon ring is measured 808.8-809.4 over r 27.0-28.5.  Scale 0.72 keeps the tube tops
//    (7.19 m + embed) below the sky_fan ring bottom (810 + 4.8 = 814.8): 808.8 + 0.72*7.19 = 813.98.
const pyr = L.monuments.pyramid;
const pyrPods = [];
for (let i = 0; i < 4; i++) {
  const az = 90 * i;
  const lx = 27.5 * Math.cos(az * D2R);
  const lz = 27.5 * Math.sin(az * D2R);
  const ly = 808.8;
  const lry = 90 - az;
  const scale = 0.72;
  const w = hostWorld(pyr, lx, ly, lz, lry, scale);
  const rec = {
    id: `mortar_pyramid_${az}`, node: 'mortar_pod', space: 'host-local',
    host: 'pyramid', host_node: pyr.node, host_anchor: 'outer_merlon_ring',
    lx: round4(lx), ly, lz: round4(lz), lry_deg: lry, scale,
    x: round3(w.x), y: round3(w.y), z: round3(w.z), ry_deg: round4(w.ry * R2D),
    seat_basis: 'outer merlon ring r 27-28.5, top 808.8-809.4 (R9/R10 ray casts); azimuths 0/90/180/270 clear of the diagonal R9 beam_pod (r 23.5) and R10 sky_fan (r 24) mounts by 45 deg / 19.9 m',
    clearance: nearestExisting(w.x, w.z),
    note: 'scale 0.72: tube top 808.8 + 0.72*7.19 = 813.98 < sky_fan ring underside 814.8; base bottom 808.8 - 0.72*0.85 = 808.19 sits 0.6-1.2 m inside the merlon tops. Verify visible seating against mega_pyramid.glb before enabling.',
  };
  mounts.push(rec);
  pyrPods.push({ rec, w });
}

// ── 3) stage_sign at the hub plaza (world seat, ground measured 0.60) ─────────────────────────
//    Clear of R10 plaza furniture (props.js): FRONTAGES atrium x 1..15 @ z 14.27..19.73,
//    hab x -19.8..-14.3, arcade x 14.3..19.8 @ z -9.5..3.5; lamp ring r 7; teleport pad
//    (-6.77, 9.98) r 3.15; flagmast (5.53, 4); astronaut (3, 6); gate z -13.5.
const plazaGround = (x, z) => +heightAt(x, z).toFixed(3);
const stage = { x: -5.4, y: 0.60, z: 15.3, ry_deg: 180.0, scale: 0.78 };
stage.y = plazaGround(stage.x, stage.z);
mounts.push({
  id: 'stage_sign_hub_plaza_north', node: 'stage_sign', space: 'world',
  x: stage.x, y: stage.y, z: stage.z, ry_deg: stage.ry_deg, scale: stage.scale,
  ground_y_measured: plazaGround(stage.x, stage.z),
  seat_basis: 'hub plaza flat (heightAt = 0.60 m); base embed 1.10 m x 0.78 = 0.86 m -> origin at ground 0.60 sinks the plinth bottom to -0.26; deck embed 0.55 x 0.78 = 0.43 m',
  clearance: { width_m: +(13.76 * stage.scale).toFixed(2), height_m: +(11.25 * stage.scale).toFixed(2), depth_m: +(6.22 * stage.scale).toFixed(2) },
  note: 'faces -Z (yaw 180) toward the hub/start camera. Footprint x [-10.77,-0.03], z [14.72,15.88]: 1.0 m clear of the atrium frontage (x>=1 @ z 14.27..19.73), 5.3 m from the teleport pad centre (>3.58 rim), 10 m from the lamp ring. At 0.78 it fills a large part of the 1280x720 hub frame at 23 m - re-check show-frame metrics (median/clip) or move off the six scored photo viewpoints.',
});

// ── 4) optional plaza lantern ring (4 x lantern_rig) ─────────────────────────────────────────
for (const [x, z] of [[-12.0, 4.5], [12.0, 4.5], [-12.0, -6.0], [12.0, -6.0]]) {
  const gy = plazaGround(x, z);
  const ry = Math.atan2(-x, -z) * R2D;   // node +Z faces the hub centre
  mounts.push({
    id: `lantern_plaza_${x}_${z}`, node: 'lantern_rig', space: 'world',
    x, y: gy, z, ry_deg: round3(ry), scale: 0.62,
    ground_y_measured: gy,
    seat_basis: 'hub plaza flat (heightAt = 0.60); base embed 1.2 x 0.62 = 0.74 m; footprint 3.2 x 2.9 m',
    clearance: { clear_of: ['hab x<=-14.25', 'arcade x>=14.25', 'lamp ring r 7', 'teleport pad (-6.77,9.98) r 3.58', 'flagmast (5.53,4)'], margin_m: 0.65 },
    note: 'optional festival dressing (4 posts around the hub lamp ring); span 12.8*0.62 = 7.9 m, mast top 14.3*0.62 = 8.9 m. Verify against housekeeping props before enabling.',
  });
}

// ── firework launch points: muzzles of the 4 pyramid mortar pods in world space ──────────────
const muzzleLocal = A.mortar_pod.muzzles || [];
const launch = [];
for (const { rec, w } of pyrPods) {
  const c = Math.cos(w.ry), s = Math.sin(w.ry);
  for (const m of muzzleLocal) {
    const [mx, my, mz] = m.muzzle_center;
    const [dx, dy, dz] = m.dir;
    launch.push({
      pod: rec.id, muzzle: m.index, row: m.row, col: m.col, accent: m.accent,
      x: round3(w.x + w.scale * (mx * c + mz * s)),
      y: round3(w.y + w.scale * my),
      z: round3(w.z + w.scale * (-mx * s + mz * c)),
      dx: round4(dx * c + dz * s), dy: round4(dy), dz: round4(-dx * s + dz * c),
    });
  }
}

A.recommended_mounts = mounts;
A.firework_launch_points = launch;
A.firework_launch_note = [
  'firework_launch_points = the 48 world-space muzzles of the 4 recommended pyramid mortar_pod mounts (y ~ 814).',
  'm4 fireworks.js currently only relocates rocket launch pads for anchors with y <= 140 and keeps its own burst site table (r 372-450, y 44-74), so these high muzzle points are visual launch sources unless m4 opts in OR mortar_pod is mounted at a low site (the transform is the same host->world rule as recommended_mounts; anchors.json carries the 12 local muzzle_center/dir per pod).',
];
A.recommended_summary = {
  lantern_rig_host_local: 6,
  mortar_pod_host_local: 4,
  stage_sign_world: 1,
  lantern_rig_world_optional: 4,
  existing_r9_r10_show_mounts: existing.length,
  host_local_transform: 'identical to megacity.js computeShowMounts: x=h.x+hsx*lx*cos(hry)+hsz*lz*sin(hry); y=h.y+hsy*ly; z=h.z-hsx*lx*sin(hry)+hsz*lz*cos(hry); ry=hry+lry; world_scale=host_scale*mount_scale',
  min_clearance_host_local_m: Math.min(...mounts.filter(m => m.space === 'host-local').map(m => m.clearance.dist_m)),
};
A.avoid = [
  'skyring_pier: only 6 piers exist (00,02,04,06,08,10) and all carry R9 beam_pod at y=94.0 / yaw 180 / scale 0.9',
  'pyramid azimuths 45+90k (r 23.5-24): R9 beam_pod + R10 sky_fan',
  'rimwall tower_a seats: R9 laser_mast + R10 holo_ribbon (rimwall_a x=-76, rimwall_b x=+80, z=16)',
  'stadium hub (y 320-323): R9 ring_emitter + R10 cloud_lens; stadium towers: R9 beam_pod; arch crown/towers: R9 + R10 mounts; holotower crown: R9 beam_pod + holo_lens',
  'hub plaza furniture (R10 props.js): FRONTAGES atrium x 1..15 z 14.27..19.73, hab x -19.8..-14.3, arcade x 14.3..19.8 z -9.5..3.5; lamp ring r 7; teleport pad (-6.77, 9.98, rim 3.15); flagmast (5.53, 4); astronaut (3, 6); spaceport gate z -13.5',
];

fs.writeFileSync(ANCH, JSON.stringify(A, null, 1) + '\n');
fs.writeFileSync(path.join(AUD, 'mount_probe.json'), JSON.stringify({
  note: 'R10 layout probe for mega_festival_kit recommended mounts (read-only import of src/world/megacity.js + height.js)',
  existing_show_mounts: existing.length,
  recommended_mounts: mounts,
  firework_launch_points: launch.length,
  summary: A.recommended_summary,
}, null, 1) + '\n');
console.log('MOUNTS_PROBE_DONE', JSON.stringify({
  total: mounts.length,
  host_local: mounts.filter(m => m.space === 'host-local').length,
  launch_points: launch.length,
  min_clearance_host_local_m: A.recommended_summary.min_clearance_host_local_m,
}));
