// Megacity assembly — round 7 "Neon Afterglow" (WP m15).
//
// createMegacity(scene, opts) loads the nine authored mega-structure GLBs through the existing
// asset registry (assets.js `loadModel`), places them in the standard ring plan around the
// playable crater rim (everything at r >= 300 m, no colliders, no shadow casters, fog on), and
// returns a driver whose update(dt, elapsed, camera, state) flies the four airships.
//
//   import { createMegacity } from './world/megacity.js';
//   megacity = await createMegacity(scene);
//   // once per frame, after env.update() so env.state is fresh:
//   megacity.update(dt, elapsed, camera, env.state);
//
// What it does with the GLBs:
//   * whole-GLB landmarks (spire / arcology_a / arcology_b / skyline / gate / refinery) are placed
//     with their authored internal layout; arco_a gets a second, smaller clone sharing the same
//     heading ("同朝向").
//   * kit GLBs (maglev / holo ads / airships) are addressed by node name; a node is extracted
//     relative to its own origin, so the packed positions the author used in the kit are ignored
//     (same contract as "the coordinator extracts a node by name and clears its position").
//   * kit repeats (maglev_span ×38, maglev_pylon ×19) become InstancedMesh — one draw per material
//     in the node, not one draw per span — and the two airships types are InstancedMesh too so the
//     per-frame flight only rewrites 4 instance matrices.
//   * everything static is baked (placement applied to vertices) and merged by material
//     signature across every asset: the whole static city (landmarks + stations + 28 holo-ad
//     pieces) renders in one mesh per distinct material signature instead of one draw per part.
//     Materials are never mutated; equal-signature materials from different GLBs share the first
//     loaded instance (same authored palette values), and mega_windows/mega_ads keep their own
//     texture per GLB because the texture uuid is part of the signature. The five shared neon_*
//     names merge on name + emissive colour/strength (rule 7) — the authors jittered the
//     near-black base/metal/rough between GLBs, the emission is what defines those strips.
//
// Determinism: no randomness, no Date/performance clocks; every angle/scale comes from the plan
// tables below, so the instance table is reproducible byte for byte.
//
// Plan override: `opts.plan` may carry any of the top-level keys of DEFAULT_PLAN below
// (`landmarks`, `maglev`, `ads`, `skyline`, `airships`); each replaces (arrays) or shallow-merges
// (objects) the default. A bare array is treated as `landmarks`, and `{ instances: [...] }`
// accepts the m16 megacity_plan.json row shape ({ name|asset, x, y, z, ry, scale }) and applies
// those rows to the matching landmark entries (a row's ry equal to faceCentre(x,z) is treated as
// "no heading decision" so arco_a_2 keeps its ryFrom heading).
//
// Quality tier: `opts.quality === 'std'` applies QUALITY_STD before opts.plan (every other
// skyline tower, 8/12 light pylons, 2/4 billboard_b, airship_a only) to stay under the 320k
// resident-triangle budget; undefined / 'hi' / 'ultra' is the untouched standard plan.
//
// Returned: { group, assets, instances, missing, update, stats, materials, plan, dispose }.
//   assets    — keyed by GLB name: { ok, error, instances, tris, nodes, materials }
//   instances — one record per placed piece: { name, asset, node?, kind, x, y, z, ry, scale, ... }
//   missing   — failed GLBs ("mega_gate") and missing kit nodes ("mega_holo_ads#neon_arch")
//   stats     — { assets, instances, draws, tris, verts, drawsByGroup, byAsset, materials, airships }
//
// Deviation from the WP text worth knowing: the WP says "each ring ~36 segments", but a
// maglev_span is 120 m long and the rings are 2π·340 = 2136 m and 2π·372 = 2337 m, i.e. 17.8 and
// 19.5 spans. We close each ring with ceil(2πR / 120) = 18 and 20 spans; each span is scaled
// along X to 2R·tan(π/n)/120 so tangent-placed neighbours meet at their joints exactly
// (340: sx 0.99919, 372: sx 0.98194). 36 spans per ring would overlap 2× (or need scale.x 0.5).
// `plan.maglev.rings[i].segments` overrides the count if a different density is ever wanted.

import * as THREE from 'three';
import { loadModel } from './assets.js';

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;

// Round 7 integration audit (m16): the authored skyline ring runs through the footprints of the
// hero megastructures at eight tower azimuths, and its dome + monolith clip the arco / spire
// podiums. Rather than re-author the GLB, megacity.js drops those eight towers and re-seats the
// dome and monolith into the free north-western window (259°–318°) around the ring.
const SKYLINE_DROP = new Set([
  'sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04',
  'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17',
]);
const SKYLINE_MOVE = { sky_landmark_dome: 288 * DEG, sky_landmark_monolith: 304 * DEG };

export const MEGACITY_ASSETS = [
  'mega_spire', 'mega_arcology_a', 'mega_arcology_b', 'mega_skyline', 'mega_maglev',
  'mega_holo_ads', 'mega_airships', 'mega_gate', 'mega_refinery',
];

// Heading for a model whose +Z face should look at the pit centre from (x, z) — the same
// convention the rest of the repo uses (rotation.y = atan2(-x, -z)).
export function faceCentre(x, z) { return Math.atan2(-x, -z); }

export const DEFAULT_PLAN = {
  // Whole-GLB landmarks. ry omitted => faceCentre(x, z); ryOffset adds; ryFrom copies another entry.
  landmarks: [
    { name: 'spire', asset: 'mega_spire', x: -300, y: 0, z: -700, ry: 0, scale: 1 },
    { name: 'arcology_a_1', asset: 'mega_arcology_a', x: 720, y: 0, z: -320, scale: 1 },
    { name: 'arcology_a_2', asset: 'mega_arcology_a', x: 980, y: 0, z: 240, scale: 0.72, ryFrom: 'arcology_a_1' },
    { name: 'arcology_b', asset: 'mega_arcology_b', x: -640, y: 0, z: 520, ryOffset: Math.PI / 2, scale: 1 },
    { name: 'gate', asset: 'mega_gate', x: 170, y: 0, z: 520, scale: 1 },
    { name: 'refinery', asset: 'mega_refinery', x: 520, y: 0, z: 160, scale: 1 },
    { name: 'skyline', asset: 'mega_skyline', x: 0, y: 0, z: 0, ry: 0, scale: 1 },
  ],
  maglev: {
    spanLength: 120,           // maglev_span geometry is authored x ∈ [-60, 60]
    rings: [
      { radius: 340, y: 24, startAngle: 0, segments: 0, pylonEvery: 2, pylonScaleY: 1 },
      { radius: 372, y: 32, startAngle: 8 * DEG, segments: 0, pylonEvery: 2, pylonScaleY: 32 / 24 },
    ],
    // y: null => the ring deck height (24 m) minus the station node's measured deck height.
    stations: [
      { angle: 30 * DEG, radius: 340, y: null },
      { angle: 210 * DEG, radius: 340, y: null },
    ],
    stationDeckY: null,        // explicit local deck height override (m above node origin)
  },
  // holo-ad kit: azimuths in the xz-plane, r from the origin, facing the pit centre.
  ads: {
    billboard_a: { node: 'billboard_a', count: 6, radius: 315, startAngle: 0, step: 60 * DEG, scale: [1.00, 1.08, 0.94, 1.12, 1.04, 0.97] },
    billboard_b: { node: 'billboard_b', count: 4, radius: 400, startAngle: 30 * DEG, step: 90 * DEG, scale: [1.05, 0.92, 1.10, 0.98] },
    billboard_c: { node: 'billboard_c', count: 2, radius: 455, angles: [100 * DEG, 280 * DEG], scale: [1.00, 1.06] },
    neon_arch: { node: 'neon_arch', count: 4, radius: 300, startAngle: 45 * DEG, step: 90 * DEG, scale: [1.00, 1.08, 0.95, 1.05] },
    // 12 light pylons on the 300 / 480 m rings, arranged so none of them lands on a neon_arch
    // (arch angles 45/135/225/315 at r=300): k=4 (135°) and k=10 (315°) are pushed out to 480 m.
    light_pylon: { node: 'light_pylon', count: 12, radii: [300, 480, 300, 480, 480, 480, 300, 480, 300, 480, 480, 480], startAngle: 15 * DEG, step: 30 * DEG, scale: [0.90, 1.10, 0.96, 1.14, 1.02, 0.92, 1.12, 0.98, 1.06, 0.90, 1.15, 1.00] },
  },
  // mega_skyline ring: towerStride 1 = every authored tower; 2 = every other sky_tower_XX
  // (the std quality preset, ~-10k tris; the 3 ring landmarks are never skipped).
  skyline: { towerStride: 1 },
  // Airship fleet. mode: 'orbit' (circle through the placement point, tangent heading),
  // 'pingpong' (straight A->B->A, 3–6 m/s) or 'static' (hover + bob). Bob 1–2 m at 0.1 Hz.
  airships: [
    { name: 'airship_a_1', node: 'airship_a', mode: 'orbit', x: 120, y: 250, z: -420, speed: 4.5, direction: 1, bob: 1.5, bobHz: 0.1, phase: 0, headingOffset: 0 },
    { name: 'airship_a_2', node: 'airship_a', mode: 'static', x: -430, y: 310, z: 180, bob: 1.2, bobHz: 0.1, phase: 1.1, headingOffset: 0 },
    { name: 'airship_b_1', node: 'airship_b', mode: 'pingpong', x: 430, y: 190, z: 320, tx: 250, ty: 196, tz: 600, speed: 5.0, bob: 1.2, bobHz: 0.1, phase: 0.7, headingOffset: 0 },
    { name: 'airship_b_2', node: 'airship_b', mode: 'orbit', x: -150, y: 280, z: 520, speed: 3.5, direction: -1, bob: 1.6, bobHz: 0.1, phase: 2.1, headingOffset: 0 },
  ],
};

// ───────────────────────── plan plumbing ─────────────────────────

function clonePlan(src) {
  const ads = {};
  for (const [k, v] of Object.entries(src.ads)) {
    const c = { ...v };
    if (Array.isArray(v.angles)) c.angles = v.angles.slice();
    if (Array.isArray(v.scale)) c.scale = v.scale.slice();
    if (Array.isArray(v.radii)) c.radii = v.radii.slice();
    ads[k] = c;
  }
  return {
    landmarks: src.landmarks.map((o) => ({ ...o })),
    maglev: { ...src.maglev, rings: src.maglev.rings.map((o) => ({ ...o })), stations: src.maglev.stations.map((o) => ({ ...o })) },
    ads,
    skyline: { ...src.skyline },
    airships: src.airships.map((o) => ({ ...o })),
  };
}

const stripMega = (s) => String(s || '').replace(/^mega_/, '');

function applyInstanceList(plan, list) {
  const used = new Set();
  for (const e of list) {
    if (!e || typeof e !== 'object') continue;
    const en = e.name != null ? String(e.name) : '';
    const ea = e.asset != null ? String(e.asset) : '';
    let hit = null;
    for (const lm of plan.landmarks) {
      if (used.has(lm)) continue;
      if (en && (en === lm.name || en === lm.asset || stripMega(en) === stripMega(lm.name) || stripMega(en) === stripMega(lm.asset))) { hit = lm; break; }
      if (!hit && ea && (ea === lm.asset || stripMega(ea) === stripMega(lm.asset))) hit = lm;
    }
    if (!hit) continue;
    used.add(hit);
    if (Number.isFinite(e.x)) hit.x = e.x;
    if (Number.isFinite(e.y)) hit.y = e.y;
    if (Number.isFinite(e.z)) hit.z = e.z;
    if (Number.isFinite(e.scale)) hit.scale = e.scale;
    if (Number.isFinite(e.s)) hit.scale = e.s;
    if (Number.isFinite(e.ry)) {
      // A row whose ry is just faceCentre(x,z) carries no heading decision: leave the default
      // resolution alone so a ryFrom landmark (arcology_a_2 "同朝向") keeps its copied heading
      // when the whole m16 megacity_plan.json is passed through. Any non-default ry is applied.
      const fc = faceCentre(hit.x || 0, hit.z || 0);
      let d = Math.abs(e.ry - fc) % (Math.PI * 2);
      if (d > Math.PI) d = Math.PI * 2 - d;
      // ryOffset is still added afterwards in the landmark loop, so store the base heading here.
      if (d > 1e-5) { hit.ry = e.ry - (Number.isFinite(hit.ryOffset) ? hit.ryOffset : 0); delete hit.ryFrom; }
    }
  }
}

function applyPlanOverride(plan, override) {
  if (!override || typeof override !== 'object') return plan;
  if (Array.isArray(override)) { plan.landmarks = override.map((o) => ({ ...o })); return plan; }
  if (Array.isArray(override.landmarks)) plan.landmarks = override.landmarks.map((o) => ({ ...o }));
  if (override.maglev && typeof override.maglev === 'object') {
    const mg = override.maglev;
    plan.maglev = { ...plan.maglev, ...mg };
    if (Array.isArray(mg.rings)) plan.maglev.rings = mg.rings.map((o) => ({ ...o }));
    else plan.maglev.rings = plan.maglev.rings.map((o) => ({ ...o }));
    if (Array.isArray(mg.stations)) plan.maglev.stations = mg.stations.map((o) => ({ ...o }));
    else plan.maglev.stations = plan.maglev.stations.map((o) => ({ ...o }));
  }
  if (override.ads && typeof override.ads === 'object') {
    for (const [k, v] of Object.entries(override.ads)) {
      if (!v || typeof v !== 'object') continue;
      const base = plan.ads[k] || { node: k };
      const merged = { ...base, ...v };
      if (Array.isArray(merged.angles)) merged.angles = merged.angles.slice();
      if (Array.isArray(merged.scale)) merged.scale = merged.scale.slice();
      if (Array.isArray(merged.radii)) merged.radii = merged.radii.slice();
      plan.ads[k] = merged;
    }
  }
  if (override.skyline && typeof override.skyline === 'object') plan.skyline = { ...plan.skyline, ...override.skyline };
  if (Array.isArray(override.airships)) plan.airships = override.airships.map((o) => ({ ...o }));
  if (Array.isArray(override.instances)) applyInstanceList(plan, override.instances);
  return plan;
}

// Optional quality tier on top of the standard plan (opts.quality). Default (undefined / 'hi' /
// 'ultra') is the untouched standard plan; 'std' trims the repeat-heavy / least load-bearing
// pieces so the resident triangle total stays under the 320k Round-7 budget when every GLB is
// authored near its 25k ceiling: every other non-hero skyline tower, 8 of 12 light pylons,
// 2 of 4 billboard_b, and the two airship_a ships only (drops airship_b's 10 draw calls).
const QUALITY_STD = {
  skyline: { towerStride: 2 },
  ads: {
    light_pylon: { count: 8, startAngle: 15 * DEG, step: 45 * DEG, radii: [300, 480] },
    billboard_b: { count: 2, startAngle: 30 * DEG, step: 180 * DEG },
  },
  airships: [DEFAULT_PLAN.airships[0], DEFAULT_PLAN.airships[1]],
};


// ───────────────────────── geometry batching ─────────────────────────

// Two materials merge only when every render-relevant authored value matches; texture maps are
// identified by uuid so each GLB's generated mega_windows / mega_ads atlas keeps its own draw.
// The five shared neon_* palette names are the exception: rule 7 fixes their name and emission,
// and the authors jittered the (near-black) base colour / metalness / roughness slightly between
// GLBs (measured: mega_skyline neon_cyan m0 r.45 vs mega_maglev m.2 r.30 vs mega_gate r.35). The
// emission carries the look, so neon_* merge on name + emissive colour/strength alone — one draw
// per neon colour for the whole city instead of one per (GLB, colour).
const NEON_PALETTE = new Set(['neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red']);
function materialSignature(m) {
  if (!m) return 'null';
  const c = m.color, e = m.emissive;
  const em = e ? `${e.r.toFixed(3)},${e.g.toFixed(3)},${e.b.toFixed(3)}` : '';
  if (NEON_PALETTE.has(m.name)) {
    return `neon|${m.name}|e${em}|ei${(m.emissiveIntensity ?? 1).toFixed(3)}|o${(m.opacity ?? 1).toFixed(2)}|t${m.transparent ? 1 : 0}|s${m.side ?? 0}`;
  }
  let s = `${m.type || ''}|${m.name || ''}`;
  s += '|' + (c ? `${c.r.toFixed(3)},${c.g.toFixed(3)},${c.b.toFixed(3)}` : '');
  s += '|' + em;
  s += `|${(m.emissiveIntensity ?? 1).toFixed(3)}|${(m.metalness ?? 0).toFixed(3)}|${(m.roughness ?? 0).toFixed(3)}`;
  s += `|${(m.opacity ?? 1).toFixed(2)}|${m.transparent ? 1 : 0}|${m.side ?? 0}|${m.vertexColors ? 1 : 0}`;
  for (const k of ['map', 'emissiveMap', 'normalMap', 'metalnessMap', 'roughnessMap', 'aoMap', 'alphaMap']) {
    if (m[k]) s += `|${k}:${m[k].uuid}`;
  }
  return s;
}

const _mA = new THREE.Matrix4();
const _mB = new THREE.Matrix4();
const _mInv = new THREE.Matrix4();
const _vA = new THREE.Vector3();
const _vB = new THREE.Vector3();
const _qA = new THREE.Quaternion();
const _pA = new THREE.Vector3();
const _sA = new THREE.Vector3();
const Y_AXIS = new THREE.Vector3(0, 1, 0);

function placementMatrix(p) {
  const sx = p.sx ?? p.scale ?? 1;
  const sy = p.sy ?? p.scale ?? 1;
  const sz = p.sz ?? p.scale ?? 1;
  _qA.setFromAxisAngle(Y_AXIS, p.ry || 0);
  _pA.set(p.x || 0, p.y || 0, p.z || 0);
  _sA.set(sx, sy, sz);
  return new THREE.Matrix4().compose(_pA, _qA, _sA);
}

// Copy one (possibly grouped) geometry range into world space as flat typed arrays. The merge
// keeps only position / normal / uv — every palette material is MeshStandardMaterial and needs
// nothing else; a geometry without normals gets a throwaway clone to compute them, and a
// geometry without uvs samples (0,0) instead of tripping mergeGeometries.
function extractChunk(geo, matrix, rangeStart, rangeCount) {
  let g = geo;
  let temp = null;
  if (!g.getAttribute('normal')) {
    temp = g.clone();
    temp.computeVertexNormals();
    g = temp;
  }
  const pos = g.getAttribute('position');
  if (!pos || pos.count === 0) { if (temp) temp.dispose(); return null; }
  const n = pos.count;
  const nrm = g.getAttribute('normal');
  const uv = g.getAttribute('uv');
  const outPos = new Float32Array(n * 3);
  const outNrm = new Float32Array(n * 3);
  const outUv = new Float32Array(n * 2);
  const nm = new THREE.Matrix3().getNormalMatrix(matrix);
  for (let i = 0; i < n; i++) {
    _vA.fromBufferAttribute(pos, i).applyMatrix4(matrix);
    outPos[i * 3] = _vA.x; outPos[i * 3 + 1] = _vA.y; outPos[i * 3 + 2] = _vA.z;
    _vB.fromBufferAttribute(nrm, i).applyMatrix3(nm);
    if (_vB.lengthSq() > 1e-20) _vB.normalize();
    outNrm[i * 3] = _vB.x; outNrm[i * 3 + 1] = _vB.y; outNrm[i * 3 + 2] = _vB.z;
    if (uv) { outUv[i * 2] = uv.getX(i); outUv[i * 2 + 1] = uv.getY(i); }
  }
  let idx, indexCount;
  if (g.index) {
    const src = g.index;
    const start = rangeStart ?? 0;
    const cnt = Math.max(0, Math.min(rangeCount ?? src.count, src.count - start));
    idx = new Uint32Array(cnt);
    for (let k = 0; k < cnt; k++) idx[k] = src.getX(start + k);
    indexCount = cnt;
  } else {
    const start = rangeStart ?? 0;
    const cnt = Math.max(0, Math.min(rangeCount ?? n, n - start));
    idx = new Uint32Array(cnt);
    for (let k = 0; k < cnt; k++) idx[k] = start + k;
    indexCount = cnt;
  }
  if (temp) temp.dispose();
  return { pos: outPos, nrm: outNrm, uv: outUv, idx, count: n, indexCount };
}

// One mesh -> one or more { material, chunk } pairs (material arrays + draw groups are split).
function meshChunks(mesh, worldMatrix, out) {
  const geo = mesh.geometry;
  if (!geo || !geo.getAttribute('position')) return;
  const mat = mesh.material;
  if (!Array.isArray(mat)) {
    if (!mat) return;
    const chunk = extractChunk(geo, worldMatrix, 0, null);
    if (chunk && chunk.indexCount > 0) out.push({ material: mat, chunk });
    return;
  }
  const groups = geo.groups && geo.groups.length ? geo.groups : [{ start: 0, count: Infinity, materialIndex: 0 }];
  for (const gr of groups) {
    const m = mat[gr.materialIndex] || mat[0];
    if (!m) continue;
    const chunk = extractChunk(geo, worldMatrix, gr.start, gr.count);
    if (chunk && chunk.indexCount > 0) out.push({ material: m, chunk });
  }
}

function bucketAdd(target, canonical, material, chunk) {
  const sig = materialSignature(material);
  let canon = canonical.get(sig);
  if (!canon) { canon = material; canonical.set(sig, canon); }
  let b = target.get(sig);
  if (!b) target.set(sig, b = { sig, material: canon, chunks: [], tris: 0 });
  b.chunks.push(chunk);
  const tris = chunk.indexCount / 3;
  b.tris += tris;
  return tris;
}

function buildBucketGeometry(bucket) {
  const chunks = bucket.chunks;
  let vTotal = 0, iTotal = 0;
  for (const c of chunks) { vTotal += c.count; iTotal += c.indexCount; }
  if (!vTotal || !iTotal) return null;
  const pos = new Float32Array(vTotal * 3);
  const nrm = new Float32Array(vTotal * 3);
  const uv = new Float32Array(vTotal * 2);
  const idx = new Uint32Array(iTotal);
  let vo = 0, io = 0;
  for (const c of chunks) {
    pos.set(c.pos, vo * 3);
    nrm.set(c.nrm, vo * 3);
    uv.set(c.uv, vo * 2);
    const src = c.idx;
    for (let k = 0; k < c.indexCount; k++) idx[io + k] = src[k] + vo;
    vo += c.count; io += c.indexCount;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

function findNode(root, name) {
  let hit = null;
  root.traverse((o) => { if (!hit && o.name === name) hit = o; });
  return hit;
}

function adPlacements(cfg) {
  const out = [];
  const scaleAt = (i) => (Array.isArray(cfg.scale) ? cfg.scale[i % cfg.scale.length] : (Number.isFinite(cfg.scale) ? cfg.scale : 1));
  if (Array.isArray(cfg.angles)) {
    cfg.angles.forEach((a, i) => out.push({ angle: a, radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300), scale: scaleAt(i) }));
    return out;
  }
  const count = Number.isFinite(cfg.count) ? Math.max(0, Math.round(cfg.count)) : 0;
  const step = Number.isFinite(cfg.step) ? cfg.step : (count ? TAU / count : 0);
  for (let i = 0; i < count; i++) {
    out.push({
      angle: (cfg.startAngle || 0) + i * step,
      radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300),
      scale: scaleAt(i),
    });
  }
  return out;
}

// ───────────────────────── main ─────────────────────────

export async function createMegacity(scene, opts = {}) {
  const loader = typeof opts.loader === 'function' ? opts.loader : loadModel;
  let plan = clonePlan(DEFAULT_PLAN);
  if (opts.quality === 'std') plan = applyPlanOverride(plan, QUALITY_STD);
  plan = applyPlanOverride(plan, opts.plan);
  const group = new THREE.Group();
  group.name = 'Megacity ring';
  group.userData.rsbNoMerge = true;

  const missing = [];
  const assets = {};
  const models = {};
  for (const name of MEGACITY_ASSETS) assets[name] = { name, ok: false, error: null, instances: 0, tris: 0, nodes: [], materials: 0 };

  // Per-asset try/catch: one 404 or malformed GLB never takes the rest of the skyline down.
  await Promise.all(MEGACITY_ASSETS.map(async (name) => {
    try {
      const root = await loader(name);
      if (!root || !root.isObject3D) throw new Error('loader returned no Object3D');
      models[name] = root;
      assets[name].ok = true;
    } catch (err) {
      assets[name].error = String((err && err.message) || err || 'load failed');
    }
  }));
  for (const name of MEGACITY_ASSETS) if (!assets[name].ok) missing.push(name);

  const instances = [];
  const trisByAsset = {};
  const matsByAsset = {};
  const canonical = new Map();          // material signature -> shared material instance
  const staticBatch = new Map();        // material signature -> { material, chunks, tris }
  const noteTris = (asset, tris) => { trisByAsset[asset] = (trisByAsset[asset] || 0) + tris; };
  const noteMat = (asset, mat) => {
    let set = matsByAsset[asset];
    if (!set) matsByAsset[asset] = set = new Set();
    set.add(mat.name || mat.type || 'material');
  };

  // Whole model root at `placement`: every mesh becomes static-batch geometry. `skip(o)` is an
  // optional predicate on top-level nodes (the skyline tower stride).
  function addRootStatic(root, placement, asset, skip) {
    root.updateMatrixWorld(true);
    _mInv.copy(root.matrixWorld).invert();
    const walk = (o) => {
      if (skip && skip(o)) return;
      if (o.isMesh) {
        _mA.multiplyMatrices(_mInv, o.matrixWorld);
        _mB.multiplyMatrices(placement, _mA);
        const list = [];
        meshChunks(o, _mB, list);
        for (const e of list) { noteTris(asset, bucketAdd(staticBatch, canonical, e.material, e.chunk)); noteMat(asset, e.material); }
        return;
      }
      for (let i = 0; i < o.children.length; i++) walk(o.children[i]);
    };
    walk(root);
  }

  // One kit node at `placement`: geometry is taken relative to the node's own origin, so the
  // packing position the kit author gave the node is irrelevant.
  function addNodeStatic(node, placement, asset) {
    node.updateWorldMatrix(true, true);
    _mInv.copy(node.matrixWorld).invert();
    node.traverse((o) => {
      if (!o.isMesh) return;
      _mA.multiplyMatrices(_mInv, o.matrixWorld);
      _mB.multiplyMatrices(placement, _mA);
      const list = [];
      meshChunks(o, _mB, list);
      for (const e of list) { noteTris(asset, bucketAdd(staticBatch, canonical, e.material, e.chunk)); noteMat(asset, e.material); }
    });
  }

  function nodeBuckets(node) {
    const buckets = new Map();
    node.updateWorldMatrix(true, true);
    _mInv.copy(node.matrixWorld).invert();
    node.traverse((o) => {
      if (!o.isMesh) return;
      _mA.multiplyMatrices(_mInv, o.matrixWorld);
      const list = [];
      meshChunks(o, _mA, list);
      for (const e of list) bucketAdd(buckets, canonical, e.material, e.chunk);
    });
    return buckets;
  }

  // One InstancedMesh per material of the node; `transforms` are placement matrices that the
  // caller keeps for animated types (airships rewrite them every frame).
  function buildInstanced(buckets, transforms, typeName, asset, dynamic) {
    const meshes = [];
    if (!transforms.length) return meshes;
    for (const b of buckets.values()) {
      const geometry = buildBucketGeometry(b);
      if (!geometry) continue;
      const im = new THREE.InstancedMesh(geometry, b.material, transforms.length);
      for (let i = 0; i < transforms.length; i++) im.setMatrixAt(i, transforms[i]);
      im.count = transforms.length;
      im.instanceMatrix.setUsage(dynamic ? THREE.DynamicDrawUsage : THREE.StaticDrawUsage);
      im.instanceMatrix.needsUpdate = true;
      im.castShadow = false;
      im.receiveShadow = false;
      im.matrixAutoUpdate = false;
      im.name = `${typeName}:${b.material.name || 'mat'}#${meshes.length}`;
      im.userData.megacity = { asset, node: typeName, material: b.material.name || '' };
      if (dynamic) im.frustumCulled = false;
      else if (typeof im.computeBoundingSphere === 'function') im.computeBoundingSphere();
      meshes.push(im);
      noteTris(asset, b.tris * transforms.length);
      noteMat(asset, b.material);
    }
    return meshes;
  }

  // ── 1. landmarks (whole-GLB assets) ────────────────────────────────────────────────────────
  const resolvedRy = new Map();
  for (const spec of plan.landmarks) {
    const model = models[spec.asset];
    if (!model) continue;
    let ry = 0;
    if (spec.ryFrom && resolvedRy.has(spec.ryFrom)) ry = resolvedRy.get(spec.ryFrom);
    else if (Number.isFinite(spec.ry)) ry = spec.ry;
    else ry = faceCentre(spec.x || 0, spec.z || 0);
    if (Number.isFinite(spec.ryOffset)) ry += spec.ryOffset;
    resolvedRy.set(spec.name, ry);
    const rec = {
      name: spec.name, asset: spec.asset, kind: 'landmark',
      x: spec.x || 0, y: spec.y || 0, z: spec.z || 0, ry, scale: spec.scale ?? 1,
    };
    let skip = null;
    if (spec.asset === 'mega_skyline') {
      // Re-seat the dome / monolith around the origin, keeping each node's authored radial facing:
      // azimuth grows from +X toward +Z, which is the opposite sense to three.js rotation.y.
      model.updateMatrixWorld(true);
      for (const child of model.children) {
        const a1 = SKYLINE_MOVE[child.name];
        if (a1 === undefined) continue;
        const x0 = child.position.x, z0 = child.position.z;
        const r = Math.hypot(x0, z0);
        const d = a1 - Math.atan2(z0, x0);
        child.position.x = r * Math.cos(a1);
        child.position.z = r * Math.sin(a1);
        child.rotation.y = (child.rotation.y || 0) - d;
      }
      const stride = Math.max(1, Math.round(Number(plan.skyline && plan.skyline.towerStride) || 1));
      const extraDrop = (plan.skyline && plan.skyline.dropNodes) || null;
      skip = (o) => {
        if (o.parent !== model) return false;
        const name = o.name || '';
        if (SKYLINE_DROP.has(name)) return true;
        if (Array.isArray(extraDrop) && extraDrop.includes(name)) return true;
        if (stride > 1) {
          const m = /^sky_tower_(\d+)$/.exec(name);
          return !!m && (parseInt(m[1], 10) % stride) !== 0;
        }
        return false;
      };
    }
    addRootStatic(model, placementMatrix(rec), spec.asset, skip);
    instances.push(rec);
  }

  // ── 2. holo ads & neon arches (static kit pieces, baked into the static batch) ────────────
  const adsModel = models.mega_holo_ads || null;
  if (adsModel) {
    for (const [key, cfg] of Object.entries(plan.ads)) {
      const nodeName = cfg.node || key;
      const node = findNode(adsModel, nodeName);
      if (!node) { missing.push(`mega_holo_ads#${nodeName}`); continue; }
      const list = adPlacements(cfg);
      list.forEach((pl, i) => {
        const x = pl.radius * Math.cos(pl.angle);
        const z = pl.radius * Math.sin(pl.angle);
        const rec = {
          name: `${key}_${String(i).padStart(2, '0')}`, asset: 'mega_holo_ads', node: nodeName, kind: 'ad',
          x, y: cfg.y || 0, z, ry: faceCentre(x, z) + (cfg.ryOffset || 0), scale: pl.scale,
        };
        addNodeStatic(node, placementMatrix(rec), 'mega_holo_ads');
        instances.push(rec);
      });
    }
  }

  // ── 3. maglev viaducts ────────────────────────────────────────────────────────────────────
  const maglevGroup = new THREE.Group();
  maglevGroup.name = 'Maglev viaducts';
  maglevGroup.userData.rsbNoMerge = true;
  const mgModel = models.mega_maglev || null;
  if (mgModel) {
    const spanNode = findNode(mgModel, 'maglev_span');
    const pylonNode = findNode(mgModel, 'maglev_pylon');
    const stationNode = findNode(mgModel, 'maglev_station');
    if (!spanNode) missing.push('mega_maglev#maglev_span');
    if (!pylonNode) missing.push('mega_maglev#maglev_pylon');
    if (!stationNode) missing.push('mega_maglev#maglev_station');

    const spanLen = Number(plan.maglev.spanLength) > 0 ? Number(plan.maglev.spanLength) : 120;
    const spanTransforms = [];
    const pylonTransforms = [];
    const spanRecs = [];
    const pylonRecs = [];
    plan.maglev.rings.forEach((ring, ri) => {
      const R = Number.isFinite(Number(ring.radius)) ? Number(ring.radius) : 340;
      const y = Number.isFinite(Number(ring.y)) ? Number(ring.y) : 24;
      const n = Number(ring.segments) > 0 ? Math.round(ring.segments) : Math.max(6, Math.ceil(TAU * R / spanLen));
      const start = Number(ring.startAngle) || 0;
      // Straight spans tangent to the circle: the half-length that makes two neighbours meet is
      // R·tan(π/n) (circumscribed polygon side), so spanLen·sx = 2R·tan(π/n) closes the ring exactly.
      // (2R·sin(π/n) is the chord of the *centres* polygon and would leave ~1.7 m gaps per joint.)
      const chord = 2 * R * Math.tan(Math.PI / n);
      const sx = chord / spanLen;
      const every = Math.max(1, Math.round(ring.pylonEvery ?? 2));
      const pylonScaleY = Number.isFinite(ring.pylonScaleY) ? ring.pylonScaleY : y / 24;
      for (let i = 0; i < n; i++) {
        const th = start + i * TAU / n;
        const x = R * Math.cos(th);
        const z = R * Math.sin(th);
        // A span's local +X must lie along the circle tangent (-sin th, 0, cos th). three.js maps
        // local +X to (cos ry, 0, -sin ry), which only equals the tangent when ry = -th - pi/2;
        // the earlier `th + pi/2` produced a pinwheel that alternated radial and tangent around
        // the ring (m16 audit: dot 0 / -1 at 45°/135°). The pylon shares the span heading.
        const ry = -th - Math.PI / 2;
        if (spanNode) {
          const rec = { name: 'maglev_span', asset: 'mega_maglev', node: 'maglev_span', kind: 'maglev', ring: ri, x, y, z, ry, scale: 1, sx, sy: 1, sz: 1 };
          spanRecs.push(rec);
          spanTransforms.push(placementMatrix(rec));
        }
        if (pylonNode && i % every === 0) {
          const rec = { name: 'maglev_pylon', asset: 'mega_maglev', node: 'maglev_pylon', kind: 'maglev', ring: ri, x, y: 0, z, ry, scale: 1, sx: 1, sy: pylonScaleY, sz: 1 };
          pylonRecs.push(rec);
          pylonTransforms.push(placementMatrix(rec));
        }
      }
    });
    if (spanNode) {
      for (const im of buildInstanced(nodeBuckets(spanNode), spanTransforms, 'maglev_span', 'mega_maglev', false)) maglevGroup.add(im);
      for (const rec of spanRecs) instances.push(rec);
    }
    if (pylonNode) {
      for (const im of buildInstanced(nodeBuckets(pylonNode), pylonTransforms, 'maglev_pylon', 'mega_maglev', false)) maglevGroup.add(im);
      for (const rec of pylonRecs) instances.push(rec);
    }
    if (stationNode) {
      // The station's track deck must sit at the ring deck height. Its own tower hangs to
      // y = -24 (origin = deck) unless a child literally named platform/deck/track_bed says
      // otherwise; `plan.maglev.stationDeckY` overrides the measurement.
      let deckLocal = Number.isFinite(plan.maglev.stationDeckY) ? plan.maglev.stationDeckY : null;
      if (deckLocal === null) {
        stationNode.updateWorldMatrix(true, true);
        _mInv.copy(stationNode.matrixWorld).invert();
        const re = /(platform[_-]?deck|track[_-]?bed|rail[_-]?bed|station[_-]?deck|deck)/i;
        stationNode.traverse((o) => {
          if (deckLocal !== null || !o.isMesh || !re.test(o.name || '')) return;
          let bb = o.geometry.boundingBox;
          if (!bb) { o.geometry.computeBoundingBox(); bb = o.geometry.boundingBox; }
          if (!bb) return;
          _mA.multiplyMatrices(_mInv, o.matrixWorld);
          const e = _mA.elements;
          let top = -Infinity;
          for (let k = 0; k < 8; k++) {
            const cx = (k & 1) ? bb.max.x : bb.min.x;
            const cy = (k & 2) ? bb.max.y : bb.min.y;
            const cz = (k & 4) ? bb.max.z : bb.min.z;
            const wy = e[1] * cx + e[5] * cy + e[9] * cz + e[13];
            if (wy > top) top = wy;
          }
          if (Number.isFinite(top)) deckLocal = top;
        });
        if (deckLocal === null) deckLocal = 0;
      }
      for (const st of plan.maglev.stations) {
        const R = Number(st.radius) || 340;
        const ring = plan.maglev.rings.find((r) => Math.abs((Number(r.radius) || 340) - R) < 1) || plan.maglev.rings[0];
        const deckY = ring && Number.isFinite(Number(ring.y)) ? Number(ring.y) : 24;
        const x = R * Math.cos(st.angle);
        const z = R * Math.sin(st.angle);
        const rec = {
          name: 'maglev_station', asset: 'mega_maglev', node: 'maglev_station', kind: 'maglev',
          x, y: Number.isFinite(st.y) ? st.y : deckY - deckLocal, z, ry: -st.angle - Math.PI / 2, scale: 1,
        };
        addNodeStatic(stationNode, placementMatrix(rec), 'mega_maglev');
        instances.push(rec);
      }
    }
  }

  // ── 4. airships (InstancedMesh per type; update() rewrites the matrices) ──────────────────
  const airGroup = new THREE.Group();
  airGroup.name = 'Airship fleet';
  airGroup.userData.rsbNoMerge = true;
  const fleet = [];
  const airModel = models.mega_airships || null;

  function airshipMatrix(s, t, out) {
    const mode = s.mode || 'orbit';
    let x = s.x || 0, y = s.y || 0, z = s.z || 0;
    let ry = faceCentre(x, z);
    const bob = Number.isFinite(s.bob) ? s.bob : 1.5;
    const hz = Number.isFinite(s.bobHz) ? s.bobHz : 0.1;
    const lift = bob * Math.sin(TAU * hz * t + (s.phase || 0));
    if (mode === 'orbit') {
      const r = Math.hypot(x, z) || 1;
      const th0 = Math.atan2(z, x);
      const dir = s.direction ?? 1;
      const th = th0 + dir * ((Number.isFinite(s.speed) ? s.speed : 4) / r) * t;
      x = r * Math.cos(th); z = r * Math.sin(th); y = (s.y || 0) + lift;
      // model +Z is the nose; tangent of the circle at th (scaled by orbit direction)
      ry = Math.atan2(-Math.sin(th) * dir, Math.cos(th) * dir);
    } else if (mode === 'pingpong') {
      const tx = s.tx ?? x, tz = s.tz ?? z, ty = s.ty ?? y;
      const dx = tx - x, dz = tz - z, dy = ty - y;
      const L = Math.hypot(dx, dz) || 1;
      const period = 2 * L;
      const u = (Number.isFinite(s.speed) ? s.speed : 4) * t;
      const m = ((u % period) + period) % period;
      const outbound = m < L;
      const f = (outbound ? m : period - m) / L;
      x += dx * f; z += dz * f; y += dy * f + lift;
      const sgn = outbound ? 1 : -1;
      ry = Math.atan2(dx * sgn, dz * sgn);
    } else {
      y = (s.y || 0) + lift;
    }
    ry += s.headingOffset || 0;
    _pA.set(x, y, z);
    _qA.setFromAxisAngle(Y_AXIS, ry);
    _sA.set(1, 1, 1);
    out.compose(_pA, _qA, _sA);
    return out;
  }

  if (airModel) {
    const byType = new Map();
    for (const spec of plan.airships) {
      const nodeName = spec.node || 'airship_a';
      if (!byType.has(nodeName)) byType.set(nodeName, []);
      byType.get(nodeName).push(spec);
    }
    for (const [nodeName, ships] of byType) {
      const node = findNode(airModel, nodeName);
      if (!node) { missing.push(`mega_airships#${nodeName}`); continue; }
      const transforms = ships.map((s) => airshipMatrix(s, 0, new THREE.Matrix4()));
      const meshes = buildInstanced(nodeBuckets(node), transforms, nodeName, 'mega_airships', true);
      for (const im of meshes) airGroup.add(im);
      fleet.push({ node: nodeName, ships, transforms, meshes });
      for (const s of ships) {
        // heading at t=0 (orbit tangent / ping-pong direction / facing centre for static) — read
        // back from the same pose the instance matrix starts with, so the instance table agrees
        // with what the first frame draws.
        const m0 = airshipMatrix(s, 0, new THREE.Matrix4());
        const e0 = m0.elements;
        const ry0 = Math.atan2(e0[8], e0[10]);
        const rec = {
          name: s.name || nodeName, asset: 'mega_airships', node: nodeName, kind: 'airship',
          x: s.x || 0, y: s.y || 0, z: s.z || 0, ry: ry0, scale: 1, mode: s.mode || 'orbit',
        };
        instances.push(rec);
      }
    }
  }

  // ── 5. bake the static batch ──────────────────────────────────────────────────────────────
  const staticGroup = new THREE.Group();
  staticGroup.name = 'Megacity static';
  staticGroup.userData.rsbNoMerge = true;
  staticGroup.matrixAutoUpdate = false;
  for (const b of staticBatch.values()) {
    const geometry = buildBucketGeometry(b);
    if (!geometry) continue;
    const mesh = new THREE.Mesh(geometry, b.material);
    mesh.name = `mega_static:${b.material.name || 'mat'}`;
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.matrixAutoUpdate = false;
    mesh.userData.megacity = { material: b.material.name || '', tris: Math.round(b.tris) };
    staticGroup.add(mesh);
  }

  group.add(staticGroup, maglevGroup, airGroup);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── 6. driver ─────────────────────────────────────────────────────────────────────────────
  let clock = 0;
  function update(dt, elapsed, camera, state) { // eslint-disable-line no-unused-vars
    const step = Number.isFinite(dt) ? dt : 0;
    clock += step;
    const t = Number.isFinite(elapsed) ? elapsed : clock;
    for (let fi = 0; fi < fleet.length; fi++) {
      const entry = fleet[fi];
      const ships = entry.ships, tr = entry.transforms, meshes = entry.meshes;
      for (let i = 0; i < ships.length; i++) {
        airshipMatrix(ships[i], t, tr[i]);
        for (let m = 0; m < meshes.length; m++) meshes[m].setMatrixAt(i, tr[i]);
      }
      for (let m = 0; m < meshes.length; m++) meshes[m].instanceMatrix.needsUpdate = true;
    }
  }

  // ── 7. stats ──────────────────────────────────────────────────────────────────────────────
  const materialSet = new Map();
  let draws = 0, tris = 0, verts = 0;
  const drawsByGroup = { static: 0, maglev: 0, airships: 0 };
  group.traverse((o) => {
    if (!o.isMesh) return;
    draws++;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m) materialSet.set(m.uuid, m);
    const g = o.geometry;
    const posAttr = g.getAttribute('position');
    const t = g.index ? g.index.count / 3 : (posAttr ? posAttr.count / 3 : 0);
    const v = posAttr ? posAttr.count : 0;
    const mult = o.isInstancedMesh ? o.count : 1;
    tris += t * mult; verts += v * mult;
    let p = o;
    while (p && p.parent !== group) p = p.parent;
    if (p === maglevGroup) drawsByGroup.maglev++;
    else if (p === airGroup) drawsByGroup.airships++;
    else drawsByGroup.static++;
  });
  const materials = [...materialSet.values()];
  for (const name of MEGACITY_ASSETS) {
    const a = assets[name];
    a.instances = instances.reduce((n, r) => n + (r.asset === name ? 1 : 0), 0);
    a.tris = Math.round(trisByAsset[name] || 0);
    a.materials = matsByAsset[name] ? matsByAsset[name].size : 0;
  }
  // kit nodes that actually made it in
  const nodeReport = {
    mega_maglev: ['maglev_span', 'maglev_pylon', 'maglev_station'],
    mega_holo_ads: ['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon'],
    mega_airships: ['airship_a', 'airship_b'],
  };
  for (const [assetName, nodes] of Object.entries(nodeReport)) {
    if (!assets[assetName].ok) continue;
    assets[assetName].nodes = nodes.filter((n) => !missing.includes(`${assetName}#${n}`));
  }

  const stats = {
    assets: { loaded: MEGACITY_ASSETS.filter((n) => assets[n].ok).length, missing: missing.length, total: MEGACITY_ASSETS.length },
    instances: instances.length,
    draws,
    tris: Math.round(tris),
    verts: Math.round(verts),
    drawsByGroup,
    materials: materials.length,
    materialNames: materials.map((m) => m.name || m.type || 'material'),
    airships: fleet.reduce((n, e) => n + e.ships.length, 0),
    byAsset: Object.fromEntries(MEGACITY_ASSETS.map((n) => [n, { ok: assets[n].ok, instances: assets[n].instances, tris: assets[n].tris }])),
  };

  function dispose() {
    group.traverse((o) => { if (o.isMesh && o.geometry) o.geometry.dispose(); });
    if (group.parent) group.parent.remove(group);
  }

  return { group, assets, instances, missing, update, stats, materials, plan, dispose };
}
