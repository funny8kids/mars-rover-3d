import { fbm, vnoise, ridge, mulberry32, smoothstep, lerp, clamp } from '../utils/noise.js';
import { TERRAIN, ZONES, ISLAND } from '../config.js';
import { STREETS, STREET_HW } from './plan.js';
import { badlands, frontierGrade, frontierRoute, groundIndex, onOuterGrade, railPass, stationDeck } from './outerTerrain.js';

// ─── the ground's frame of reference ───
// Dune ridges are laid square to one fixed bearing; alongW/crossW are metres along/across it.
const WIND_A = 0.42, WIND = { x: Math.cos(WIND_A), z: Math.sin(WIND_A) };   // +X toward +Z
const alongW = (x, z) => x * WIND.x + z * WIND.z, crossW = (x, z) => x * WIND.z - z * WIND.x;

// fbm's band is 0..(1 - 2^-oct); nz normalises to 0..1; sand re-scales onto the measured 0.07..0.34 span.
const nz = (x, y, oct) => clamp(fbm(x, y, oct) / (1 - Math.pow(0.5, oct)), 0, 1), SAND_SPAN = 0.34 - 0.07;
const sand = (x, y, oct) => clamp((nz(x, y, oct) - 0.07) / SAND_SPAN, 0, 1);

// Value noise sampled on a circle is periodic in bearing: ref = ground radius, arc = ring wavelength (m).
function bearingNoise(th, ref, arc, seed) {
  const k = ref / arc; return vnoise(Math.cos(th) * k + seed, Math.sin(th) * k - seed * 0.7);
}
// Centred to -1..1, mean 0.
const bn = (th, ref, arc, seed) => (bearingNoise(th, ref, arc, seed) - 0.5) * 2;

// ─── ring fields, calibrated against their own revolution ───
// ringWave samples 720 bearings at load and rescales onto the field's real 0..1 span, so amplitudes
// are metres and gates read as fractions of the coastline regardless of arc/seed.
function ringWave(ref, arc, seed) {
  const k = ref / arc, N = 720, rev = [], at = th => vnoise(Math.cos(th) * k + seed, Math.sin(th) * k - seed * 0.7);
  for (let i = 0; i < N; i++) rev.push(at((i / N) * Math.PI * 2));
  rev.sort((a, b) => a - b);
  const mid = rev[N >> 1], up = Math.max(1e-4, rev[N - 1] - mid), dn = Math.max(1e-4, mid - rev[0]);
  return th => { const d = at(th) - mid; return d >= 0 ? d / up : d / dn; };
}
// One field per rim feature; arc is metres of ring per wave (lobes ≈ 300/arc).
const RIM_MASSIF = ringWave(130, 66, 3.1);     // 4 massifs and 4 saddles
const RIM_SCARP  = ringWave(130, 33, 8.4);     // 8 secondary peaks
const RIM_SLUMP  = ringWave(130, 8, 5.7);      // 27 slumped blocks
const RIM_GATE_A = ringWave(130, 57, 11.9), RIM_GATE_B = ringWave(130, 38, 6.3);   // breached mouths
const RIM_TOE    = ringWave(130, 76, 2.2), RIM_RUN = ringWave(130, 49, 6.6);       // toe / crest meander
const RIM_OUTER  = ringWave(130, 76, 7.1), RIM_DEEP = ringWave(130, 76, 1.4);      // far side / depth

// ─── sand: a transverse dune ridge train ───
// Three interfering families (one sine is a corrugation); wavelengths floored by the mesh spacing.
const DUNES = [
  { lam: 34, amp: 1.60, ws: 0.0085, as: 0.0104, seed: 41.3 },   // dominant ridge
  { lam: 21, amp: 0.75, ws: 0.0125, as: 0.0155, seed: 12.8 },   // short, forks between them
  { lam: 60, amp: 0.90, ws: 0.0052, as: 0.0071, seed: 63.5 },   // sand wave under them
];
// Fraction of wavelength on the stoss slope; the lee gets the rest. DUNE_MEAN subtracts the
// profile's integral over one wavelength so dunes mound locally.
const TC = 0.80, DUNE_MEAN = (TC / 1.8 + (1 - TC) / 2) * DUNES.reduce((s, F) => s + F.amp, 0);
function duneTrain(u, v, F) {
  // Crests wander and spacing varies along strike; shape is convex stoss + planar slip face.
  const wander = (sand(v * F.ws + F.seed, 3.1, 2) - 0.5) * F.lam;
  const lam = F.lam * (1.02 + 0.22 * (sand(v * 0.0092 + F.seed * 1.7, 8.9, 2) - 0.5) * 2);
  const p = (u + wander) / lam, t = p - Math.floor(p);
  return (t < TC ? Math.pow(t / TC, 0.8) : 1 - (t - TC) / (1 - TC)) * smoothstep(0.08, 0.60, sand(v * F.as + F.seed * 2.3, 9.1, 2));
}

// ─── bedrock the sand has been blown off of ───
// Yardangs scour along the wind: 26 m spacing, varying along strike, snaking crests, flat crowns.
function yardangs(u, v) {
  const lam = 26 * (0.86 + 0.28 * (sand(u * 0.0061 + 7.7, 2.2, 2) - 0.5) * 2);
  const p = (v + (sand(u * 0.0105 + 2.6, 5.3, 2) - 0.5) * lam * 1.7) / lam, t = p - Math.floor(p);
  const amp = 0.12 + 0.88 * sand(u * 0.0108 + 4.4, 6.1, 2);
  return (1 - Math.pow(Math.abs(2 * t - 1), 1.7)) * amp - 0.63 * (0.12 + 0.44);   // mean 0.63
}

// 0..1 drift cover (1 = sand to the horizon, 0 = scoured bedrock); ~58% sand, ~31% pinch-out.
const sandCover = (x, z) => smoothstep(0.57, 0.80, sand(x * 0.013 + 13.7, z * 0.013 + 29.4, 3));

// ─── shallow craters, outside the playfield, for the silhouette ───
const crater = (x, z, r, depth, seed = 1) => ({ x, z, r, depth: Math.min(depth, r * 0.12), seed });
export const craters = [
  crater(96, 74, 26, 3.2, 2.7),
  crater(-102, -86, 30, 3.6, 8.1),
  crater(24, -106, 22, 2.6, 13.4),
  crater(-72, 98, 24, 3.0, 5.9),
  crater(-18, 128, 17, 2.0, 17.2),
  crater(126, 22, 20, 2.4, 21.8),
];
function craterProfile(dx, dz, c) {
  // Rim wanders ±13%; the crest drops where a slump block loosed.
  const th = Math.atan2(dz, dx), r = c.r * (1 + 0.13 * bn(th, c.r, 22, c.seed));
  const q = Math.hypot(dx, dz) / r;
  if (q > 2.0) return 0;
  const crest = 1.0 + 0.45 * bn(th, c.r, 15, c.seed + 1.3);
  if (q > 1) {
    const t = (q - 1) / 1.0;
    // ejecta blanket: rim crest then a lobe of thrown-out material thinning downwind
    return c.depth * crest * Math.sin(Math.PI * Math.min(t / 0.9, 1)) * (1 - t * 0.35)
      + c.depth * 0.22 * Math.exp(-(q - 1) * 2.4) * (0.5 + 0.5 * bn(th, c.r, 26, c.seed + 4.1));
  }
  return -c.depth * (1 - q * q) * (1 - q * 0.15);
}

// ─── drainage on the rampart ───
// Radial channels incise the scarp and drop a fan at the mouth. Channels are indexed, not noise:
// N channels with half-widths as fractions of 2πr/N, so only the rounded channel votes and the seam stays continuous.
const ihash = n => { const s = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); };
// Metres of elevation change (negative = incision) from the channel that owns this bearing.
// Invariant |jitter| + |lean| + (hw + flare) = 0.29 spacing keeps neighbours disjoint and the seam continuous.
function channel(th, s, rise, C) {
  // centres sit off-lattice and lean as they climb
  const p = (th + Math.PI) / (Math.PI * 2) * C.N, k = ((Math.round(p) % C.N) + C.N) % C.N, h = k * 2.31 + C.seed;
  const c = Math.round(p) + (ihash(h) - 0.5) * 0.24 + (ihash(h * 1.7) - 0.5) * 0.20 * (1 - s);
  const d = Math.abs(p - c) / (C.hw + C.flare * (1 - s));
  if (d >= 1) return 0;
  // cut closes out downslope; per-channel head keeps braids out of the crest. Fan dumps above the toe.
  const head = C.head + 0.28 * ihash(k * 7.13 + C.seed * 2.11);
  const cut = smoothstep(0.16, 0.38, s) * (1 - smoothstep(head, head + 0.30, s));
  const fan = 0.18 * smoothstep(0.19, 0.26, s) * (1 - smoothstep(0.34, 0.52, s));
  return rise * C.depth * (fan - cut) * (1 - Math.pow(d, 1.6));   // rounded-V plan
}
const RIM_MASTER = { N: 7, seed: 4.7, depth: 0.62, hw: 0.100, flare: 0.070, head: 1.35 };
const RIM_BRAID = { N: 19, seed: 9.2, depth: 0.30, hw: 0.055, flare: 0.045, head: 0.62 };

// ─── the crater rim that encloses the island ───
// Rampart: azimuthal massifs/peaks/slumps + breached mouths (two gates intersect) + per-bearing
// toe/run + slump terraces + radial wash + far-side drop. The cap ISLAND.rim + 2 - foot fixes the
// crest radius so height buys slope, not horizon; all wash sits above s = 0.16 (past rover reach).
function rimWall(th, r) {
  const tall = 12.2 + 4.65 * RIM_MASSIF(th) + 2.47 * RIM_SCARP(th) + 0.95 * RIM_SLUMP(th);
  // A mouth opens only where both surveys are low (OR of "stands" = AND of gaps).
  const breach = Math.max(smoothstep(-0.35, -0.05, RIM_GATE_A(th)), smoothstep(-0.20, 0.10, RIM_GATE_B(th)));
  // Toe per bearing; crest run written against height keeps flank slope honest.
  const foot = ISLAND.radius - 5.5 + 2.5 * RIM_TOE(th), rise = Math.max(1.2, tall) * (0.13 + 0.87 * breach),
    run = Math.min(14 + 0.8 * rise * (0.85 + 0.3 * RIM_RUN(th)), ISLAND.rim + 2 - foot), crestR = foot + run;
  let s = smoothstep(foot, crestR, r);
  // slump scars: shallow terraces only mid-climb
  s += s * 0.075 * Math.sin(s * Math.PI * 5.0) * smoothstep(0.04, 0.30, s) * (1 - smoothstep(0.62, 0.98, s));
  // Wash: every channel term is zero below s = 0.16; far side drops to the next formation down.
  let wash = 0;
  if (s > 0.155) wash = channel(th, s, rise, RIM_MASTER) + channel(th, s, rise, RIM_BRAID);
  const voidR = crestR + 3 + 2.5 * RIM_OUTER(th), drop = smoothstep(voidR, voidR + 10, r) * (27 + 7 * RIM_DEEP(th));
  return rise * s + wash - drop;
}

// Stylised island: a dune plateau ringed by a crater rim that drops into the haze.
function rawHeight(x, z) {
  const r = Math.hypot(x, z);
  if (r >= 128) {
    const terrain = badlands(x,z,r);
    return r < 238 ? terrain : terrain + rimWall(Math.atan2(z,x),r)*railPass(x,z);
  }
  const calm = 1 - smoothstep(118 * .70, 118, r);   // flatten toward the middle
  // Basement swell under the sand sheet; drift thickens toward the sand source at the boundary.
  let h = (fbm(x * 0.014 + 3, z * 0.014 + 9, 3) - 0.5) * (1.0 + 2.6 * (1 - calm));
  h += (vnoise(x * 0.07, z * 0.07) - 0.5) * 0.35;
  const u = alongW(x, z), v = crossW(x, z), swell = 0.55 + 0.45 * smoothstep(40, 96, r) + .38 * smoothstep(103, 124, r), cover = sandCover(x, z);
  let dunes = 0; for (const F of DUNES) dunes += duneTrain(u, v, F) * F.amp;
  h += (dunes - DUNE_MEAN) * cover * swell;
  h += yardangs(u, v) * (1 - cover) * swell * 1.15;
  // Loosen the slope of the old impact pit beyond the cryogenic farm.
  for (const c of craters) { const depth = craterProfile(x - c.x, z - c.z, c); h += c === craters[0] ? depth*(1-.37*smoothstep(96,107,r)) : depth; }
  return r <= 103 ? h : lerp(h, badlands(x,z,r), smoothstep(103,128,r));
}

// ---- flattened pads & roads ----
// BATTER is the shared cut-and-fill rule: 1 vertical : 3 horizontal, the slope a rover climbs.
const LOT_PAD = 1.2;         // metres of deck beyond the wall line
const BATTER = 3;
const pads = [];
for (const zn of Object.values(ZONES)) if (zn.padHeight !== undefined) pads.push({ x: zn.pos[0], z: zn.pos[1], r: zn.radius, h: zn.padHeight });
// Per-pad batter = worst-bearing ground line outside the rim, clipped to r < 0.82*118.
const PAD_RING = 30;                       // metres beyond the rim to look for the ground line
for (const p of pads) {
  let mx = -Infinity, mn = Infinity;
  for (let th = 0; th < Math.PI * 2; th += 0.05) {
    const ct = Math.cos(th), st = Math.sin(th);
    for (let d = p.r; d <= p.r + PAD_RING; d += 3) {
      const x = p.x + ct * d, z = p.z + st * d;
      if (Math.hypot(x, z) > 118 * 0.82) continue;
      const n = rawHeight(x, z);
      if (n > mx) mx = n; if (n < mn) mn = n;
    }
  }
  p.batter = clamp(Math.max(mx - p.h, p.h - mn) * BATTER + LOT_PAD, 5, 16);
  p.gradeBox = p.r + p.batter; p.deckBox = p.r * 1.06;
}
// Carriageway: street grid from the site plan, flattened to the same engineered level as pads.
// Each entry carries an expanded AABB for an exact early-out (margin > gradeRoad's reach).
const RW_LIM = STREET_HW * 2.6 * 1.001;
const roads = STREETS.map(s => [s.a, s.b, STREET_HW,
  Math.min(s.a[0], s.b[0]) - RW_LIM, Math.max(s.a[0], s.b[0]) + RW_LIM,
  Math.min(s.a[1], s.b[1]) - RW_LIM, Math.max(s.a[1], s.b[1]) + RW_LIM]);
function distToSeg(px, pz, a, b) {
  const ax = a[0], az = a[1], bx = b[0], bz = b[1], dx = bx - ax, dz = bz - az;
  const t = clamp(((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz), 0, 1);
  return Math.hypot(px - (ax + dx * t), pz - (az + dz * t));
}

// ---- per-building cut & fill: the graded footings ----
// Lots are graded one by one: cut level = highest natural ground under the deck (baseHeightAt,
// never other lots), skirt = 1:3 batter back to the surface. Claim order is irrelevant.
const lots = [];
const SKIRT_MIN = 5, SKIRT_MAX = 16, SAMPLE = 2, SAMPLE_MAX = 22;
// Signed distance to the lot rectangle (metres, negative inside the deck).
function sdLot(l, x, z) {
  const dx = x - l.x, dz = z - l.z, u = Math.abs(dx * l.cos - dz * l.sin) - l.hw, v = Math.abs(dx * l.sin + dz * l.cos) - l.hd;
  return Math.hypot(Math.max(u, 0), Math.max(v, 0)) + Math.min(Math.max(u, v), 0);
}
export function lotAt(x, z) {
  let best = null, sd = Infinity;
  for (const l of lots) { const d = sdLot(l, x, z); if (d < sd) { sd = d; best = l; } }
  return best ? { id: best.id, h: +best.h.toFixed(2), sd: +sd.toFixed(2), skirt: +best.skirt.toFixed(1),
    w: +(best.hw * 2).toFixed(1), d: +(best.hd * 2).toFixed(1), rot: best.ry } : null;
}
// Sample a 2 m lattice over deck + longest skirt; cut to the highest ground under the deck only.
function grade(l) {
  const r = Math.hypot(l.hw, l.hd) + SKIRT_MAX, n = Math.min(SAMPLE_MAX, Math.max(2, Math.ceil((2 * r) / SAMPLE)));
  let top = -Infinity, low = Infinity;
  for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) {
    const u = -r + (2 * r * i) / n, v = -r + (2 * r * j) / n;
    const h = baseHeightAt(l.x + u * l.cos + v * l.sin, l.z - u * l.sin + v * l.cos);
    if (Math.abs(u) <= l.hw && Math.abs(v) <= l.hd && h > top) top = h;
    if (h < low) low = h;
  }
  l.h = top; const drop = top - low;
  l.skirt = clamp(drop * BATTER + LOT_PAD, SKIRT_MIN, SKIRT_MAX);
}
// Four world-space corners; ry matches plan.js discLayout so lot and collider rotate together.
const corners = (x, z, w, d, ry) => {
  const c = Math.cos(ry), s = Math.sin(ry), hw = w / 2, hd = d / 2;
  return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [x + a * hw * c + b * hd * s, z - a * hw * s + b * hd * c]);
};
// `id` is the collision group: members of one vessel get one footing, the AABB of all member
// corners in the cluster's own frame, plus LOT_PAD.
export function claimLot({ id, x, z, w, d, ry = 0, move = false }) {
  const member = corners(x, z, w, d, ry);
  let l = lots.find(o => o.id === id);
  if (l) {
    if (move) {
      // re-sited asset: the slab follows it, old rect released
      l.parts = [member]; l.cos = Math.cos(ry); l.sin = Math.sin(ry); l.ry = ry; l.x = x; l.z = z;
    } else l.parts.push(member);
  } else {
    l = { id, x, z, cos: Math.cos(ry), sin: Math.sin(ry), ry, hw: 0, hd: 0, h: 0, skirt: SKIRT_MIN, parts: [member] }; lots.push(l);
  }
  let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
  for (const quad of l.parts) for (const [px, pz] of quad) {
    const dx = px - l.x, dz = pz - l.z, u = dx * l.cos - dz * l.sin, v = dx * l.sin + dz * l.cos;
    u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v);
  }
  const cu = (u0 + u1) / 2, cv = (v0 + v1) / 2;      // deck centre in the cluster frame
  l.x += cu * l.cos + cv * l.sin; l.z += -cu * l.sin + cv * l.cos;
  l.hw = (u1 - u0) / 2 + LOT_PAD; l.hd = (v1 - v0) / 2 + LOT_PAD;
  grade(l);
  l.limit = Math.hypot(l.hw,l.hd)+l.skirt;
  return l.h;
}
export const listLots = () => lots;
// Registry is the site plan, not history: quality-tier rebuild resets the footings.
export function resetLots() { lots.length = 0; }

// Pad/road geometry for the terrain shader; aliased ZONES entries dedupe on the rounded centre.
export function paveGeometry() {
  const seen = new Set(), out = [];
  for (const p of pads) {
    const key = `${Math.round(p.x)},${Math.round(p.z)}`;
    if (seen.has(key)) continue;
    seen.add(key); out.push([p.x, p.z, p.r]);
  }
  return { pads: out, roads: roads.map(([a, b, hw]) => [a[0], a[1], b[0], b[1], hw]) };
}

// 0..1 graded building deck under a point. Sampled per terrain vertex, not in the shader:
// dozens of rect-SDF loops per frame would cost an iGPU; the mesh lattice is finer than any batter.
export function deckAt(x, z) {
  if (x*x+z*z>140*140) return stationDeck(x,z);
  let w = 0;
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = deckLot(l, sdLot(l, x, z)); if (k > w) w = k;
  }
  return w;
}

// ─── deck vs grade: two different questions about the same site plan ───
// Deck = sintered plate underfoot; grade = cut/filled ground, wider because of the batter.
// terrain.js rsbDeckPad/rsbDeckRoad mirror these two bands in GLSL.
const deckPad = (p, d) => 1 - smoothstep(p.r * 0.78, p.r * 1.06, d);
const deckRoad = (hw, d) => 1 - smoothstep(hw * 0.90, hw * 1.14, d);
const deckLot = (l, s) => 1 - smoothstep(0, l.skirt * 0.72, s);
const gradePad = (p, d) => 1 - smoothstep(p.r, p.r + p.batter, d);
const gradeRoad = (hw, d) => 1 - smoothstep(hw * 0.8, hw * 2.6, d);
const gradeLot = (l, s) => 1 - smoothstep(0, l.skirt, s);

// Natural ground as the site plan intends it: dunes, pads, roads — never graded lots.
function baseHeightAt(x, z, r2 = x*x+z*z) {
  const h = rawHeight(x,z); if (r2 > 140*140) return onOuterGrade(h,x,z);
  let w = 0, th = 0;
  for (const p of pads) {
    const dx = x - p.x, dz = z - p.z;
    if (dx > p.gradeBox || dx < -p.gradeBox || dz > p.gradeBox || dz < -p.gradeBox) continue;
    const k = gradePad(p, Math.hypot(dx, dz)); if (k > w) { w = k; th = p.h; }
  }
  for (const [a, b, hw, x0, x1, z0, z1] of roads) {
    if (x < x0 || x > x1 || z < z0 || z > z1) continue;
    const k = gradeRoad(hw, distToSeg(x, z, a, b)); if (k > w) { w = k; th = 0.55; }
  }
  const base = lerp(h, th, w); return r2>90*90 ? onOuterGrade(base,x,z) : base;
}

export function heightAt(x, z) {
  const r2 = x*x+z*z, h = baseHeightAt(x, z, r2);
  if (r2 > 140*140) return h;
  let w = 0, th = h;
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    // inside the deck the weight is exactly 1, so the platform is level to claimLot's return value
    const k = gradeLot(l, sdLot(l, x, z)); if (k > w) { w = k; th = l.h; }
  }
  return w > 0 ? lerp(h, th, w) : h;
}

// 0..1 sintered plate (district pads + building decks). Streets are roadAt, not plate.
export function pavedAt(x, z) {
  if (x*x+z*z > 140*140) return stationDeck(x,z);
  let w = 0;
  for (const p of pads) {
    const dx = x - p.x, dz = z - p.z;
    if (dx > p.deckBox || dx < -p.deckBox || dz > p.deckBox || dz < -p.deckBox) continue;
    const k = deckPad(p, Math.hypot(dx, dz)); if (k > w) w = k;
  }
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = deckLot(l, sdLot(l, x, z)); if (k > w) w = k;
  }
  return w;
}

// 0..1 graded carriageway.
export function roadAt(x,z) {
  if (Math.max(Math.abs(x),Math.abs(z))>=90) return frontierRoute(x,z);
  let w = 0;
  for (const [a, b, hw, x0, x1, z0, z1] of roads) {
    if (x < x0 || x > x1 || z < z0 || z > z1) continue;
    const k = deckRoad(hw, distToSeg(x, z, a, b)); if (k > w) w = k;
  }
  return w;
}

// 0..1 cut or filled ground (wider than deck because of the batter); scattering answers this.
export function gradedAt(x,z) {
  if (x*x+z*z > 140*140) return frontierGrade(x,z);
  let w = frontierGrade(x,z);
  for (const p of pads) {
    const dx = x - p.x, dz = z - p.z;
    if (dx > p.gradeBox || dx < -p.gradeBox || dz > p.gradeBox || dz < -p.gradeBox) continue;
    const k = gradePad(p, Math.hypot(dx, dz)); if (k > w) w = k;
  }
  for (const [a, b, hw, x0, x1, z0, z1] of roads) {
    if (x < x0 || x > x1 || z < z0 || z > z1) continue;
    const k = gradeRoad(hw, distToSeg(x, z, a, b)); if (k > w) w = k;
  }
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = gradeLot(l, sdLot(l, x, z)); if (k > w) w = k;
  }
  return w;
}

// ─── the surface the player actually sees ───
let grid = null, gSeg = 0, gSize = 0;
export function installSurfaceGrid(nodes, seg, size) { grid = nodes; gSeg = seg; gSize = size; }
export function surfaceAt(x, z) {
  if (!grid) return heightAt(x, z);
  const cell = gSize / gSeg, adaptive = gSeg === TERRAIN.seg && gSize === TERRAIN.size;
  const fx = adaptive ? groundIndex(x) : (x + gSize/2)/cell, fz = adaptive ? groundIndex(z) : (z + gSize/2)/cell;
  const i = clamp(Math.floor(fx), 0, gSeg - 1), j = clamp(Math.floor(fz), 0, gSeg - 1);
  const tx = clamp(fx - i, 0, 1), tz = clamp(fz - j, 0, 1), w = gSeg + 1;
  const a = grid[j * w + i], d = grid[j * w + i + 1], b = grid[(j + 1) * w + i], c = grid[(j + 1) * w + i + 1];
  return tx + tz <= 1 ? a + (d - a) * tx + (b - a) * tz : c + (b - c) * (1 - tx) + (d - c) * (1 - tz);
}
export function surfaceSlope(x, z) {
  const e = 0.8, gx = (surfaceAt(x + e, z) - surfaceAt(x - e, z)) / (2 * e), gz = (surfaceAt(x, z + e) - surfaceAt(x, z - e)) / (2 * e);
  return Math.hypot(gx, gz);
}
// Surface type at a point: 'paved' on roads/pads, 'rock' on bedrock yardangs, 'sand' on dunes,
// 'dirt' on the transitional regolith. Used for driving feedback.
export function surfaceType(x, z) {
  if (pavedAt(x,z)>.5 || (Math.max(Math.abs(x),Math.abs(z))>=90 && frontierRoute(x,z)>.5)) return 'paved';
  const cover = sandCover(x, z); if (cover > 0.7) return 'sand'; if (cover < 0.3) return 'rock'; return 'dirt';
}
// Grip and drag multipliers per surface type (sand slips, rock grips, paved neutral).
const SURFACE_GRIP = { sand: 0.78, rock: 1.12, paved: 1.0, dirt: 0.92 };
const SURFACE_DRAG = { sand: 1.35, rock: 0.85, paved: 1.0, dirt: 1.1 };
export function surfaceGrip(x, z) { return SURFACE_GRIP[surfaceType(x, z)]; }
export function surfaceDrag(x, z) { return SURFACE_DRAG[surfaceType(x, z)]; }
export function normalAt(x, z, out) {
  const e = 0.6, hL = heightAt(x - e, z), hR = heightAt(x + e, z), hD = heightAt(x, z - e), hU = heightAt(x, z + e);
  const nx = hL - hR, nz = hD - hU, ny = 2 * e;
  const l = Math.hypot(nx, ny, nz);
  out = out || { x: 0, y: 1, z: 0 };
  out.x = nx / l; out.y = ny / l; out.z = nz / l;
  return out;
}
export function slopeAt(x, z) {
  return Math.acos(clamp(normalAt(x, z).y, -1, 1));
}
export { smoothstep };
