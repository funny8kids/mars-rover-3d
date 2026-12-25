// src/fx/show_beams.js — Round 10 "Rain-night Finale" sky-show beams & light curtains (WP m11).
//
// A low-camera-visible show layer: 12–20 additive upward beams / fans / light curtains seeded
// from the megacity show hardware (`megacity.anchors` / `megacity.showMounts`), drawn as ONE
// mesh with ONE ShaderMaterial (1 draw, no textures, ~2–3k tris).  Everything that varies per
// frame is a uniform; the geometry is static and world-space, so update() allocates nothing.
//
// Why this layer exists (R9 pain point ④): the R9 sky show only brightened the sky dome because
// every element sat above y ≈ 380–1080 m — the chase camera looks ~17° down and the photo orbit
// ~12.6° down, so the top of a 1280×720 frame is only ~12–15° above the horizon.  This layer
// starts on the low ad ring of megacity.anchors (billboards / neon arches / r≈492 light pylons,
// y ≈ 47–109 m) and either swirls tangentially at 13–17° elevation (pinwheel cones: side-on from
// the pit and inside the horizon band for 380–460 m) or opens as a vertical V-fan facing the pit
// (19–25° lean from vertical, ±17° sweep).  The r≈492 light-pylon ring is the one low family
// that also stays inside the 0–15° band of the four outward-looking site cameras (photo orbit =
// camera ahead of the rover looking back outward), so the selection always includes it.
// CPU projection table: REPORT.md §3 / audits/preview_state.json.
//
// Contract (WP m11):
//   import { createShowBeams } from './fx/show_beams.js';
//   const showBeams = createShowBeams(scene, { megacity, pixelRatio: renderer.getPixelRatio() });
//   // frame loop, with the other night layers (night_show v2 calls setShow on it):
//   showBeams.update(dt, elapsed, camera, env.state);
//   nightShow → showBeams.setShow(level, phase)   (level 0..1, phase 0..1 or stage index 1..3)
//   returns { group, update(dt, elapsed, camera, state), setShow(level, phase), setPixelRatio,
//             resize, dispose, counts, tune }  (+ materials, uniforms, poses, probe)
//
// Sources (deterministic, no RNG; built once in createShowBeams; 12–20 beams, 1 draw):
//   * Round 10 crown kit mounts present (`sky_fan` ×6, `cloud_lens` ×2, `holo_ribbon` ×6, flagged
//     `crown:true` by megacity v5): crown sources are capped at opts.crownCap (default 10: all 6
//     sky_fan → V-fan blades, both cloud_lens → broad cones to the cloud deck, 2 evenly spaced
//     holo_ribbon → vertical light curtains) so half the budget stays low: 4 cardinal V-fans
//     (0/90/180/270°, billboards first) + the 6 outer-ring pylon pinwheel cones → 20 beams.
//     opts.crownCap = 14 uses every crown mount (14 + 4 cardinal fans + 2 pylons = 20).
//   * No crown kit (R9 tree / crown GLB missing): 12 sector beams every 30° (alternating V-fan /
//     pinwheel cone, billboard > arch > pylon) + the 6 outer-ring light pylons (r ≈ 492) as
//     pinwheel cones + 2 skyring pier muzzle cones → 20 beams.
//   * No megacity data at all (tooling / early boot): a deterministic 12-anchor fallback ring +
//     4 high anchors → 16 beams (counts.fallback > 0 says so).
//   Low ad-ring beams use `anchors` of kind billboard / arch / pylon.  Crown mounts use their
//   mount position + a documented lift (SHOW_BEAMS_CROWN_LIFT) unless an anchor named after the
//   mount (`<mount.name>…`) is provided; override per-node lifts with opts.crownLift.  When only
//   showMounts are passed, the measured R9 muzzle offsets in MOUNT_MUZZLE resolve them to anchors.
//
// Shader / look (ESSL 1.00, validated with glslangValidator; see scripts/glsl_validate.mjs):
//   * open truncated cones (12×6 segments, 144 tris), vertical V-fan blades (11×6, 120 tris),
//     vertical curtains (11×7, 140 tris); additive blending, depthWrite:false, depthTest:true,
//     DoubleSide, fog:false, toneMapped:false (linear HDR into the composer, like sky_holo.js).
//   * silhouette thinning `pow(|N·V|, 2)`, axial falloff `exp(-0.85 s)`, value-noise shimmer that
//     closes seamlessly around the cone (sampled on cos/sin of the azimuth), soft head/tail
//     run-out; face-on fans/curtains carry a precomputed u-edge fade in aFade.
//   * uShow (0..1) drives intensity (`boost = uIdle + uShow·(1 + uShowGain)`) and, together with
//     uShowPh, the show palette (cyan → magenta → amber → white, the R9 night_show stage order);
//     `uHueMix · uShow` blends the beam's base colour toward that palette.  A show energy packet
//     rolls up every shaft (`packets = 1 + 0.45·uShow·wave³`, exactly 1 at uShow = 0).
//   * uNight (state.nightF) gates the shader (`nightGuard = mix(0.62, 1, uNight)`), uStorm
//     (state.stormF) gates it through `uLevel = clamp01(nightF + 0.55·duskF) · (1 − stormDim·stormF)`
//     plus an electrical flicker.  Day (nightF = duskF = 0) → uLevel 0 → mesh hidden (draw 0).
//   * setShow(level, phase) never allocates and is safe after dispose; update() writes the
//     uniforms each frame.  Until the first setShow() call, a finite `state.show` /
//     `state.showPhase` (night_show v2 telemetry) is used as a fallback gate.
//
// Determinism: no RNG, no wall-clock reads (elapsed time is handed in by update()); phases come
// from an integer hash; selection is a pure function of the anchor list order and azimuths.  Zero
// per-frame allocation: update() and setShow() use scalars only (no object / array literals, no
// closures).

import * as THREE from 'three';

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;
const HALF_PI = Math.PI / 2;

export const SHOW_BEAMS_BUDGET = Object.freeze({
  minBeams: 12,
  maxBeams: 20,
  maxDraws: 2,
  maxTris: 8000,
});

// Live tuning defaults (tune object returned by createShowBeams; all clamped in update()).
//   intensity  master gain on uLevel (0..4)              — 1 = neutral
//   idle       brightness at uShow = 0 (0..2)             — 0.20 = soft night standby
//   showGain   extra gain at uShow = 1: boost = idle + uShow·(1 + showGain)
//   hueMix     how far uShow pulls base colour to palette (0..1)
//   stormDim   stormF attenuation of uLevel (0..1)        — 0.45 = storm keeps 55 %
export const SHOW_BEAMS_DEFAULTS = Object.freeze({
  intensity: 1,
  idle: 0.20,
  showGain: 2.2,
  hueMix: 0.70,
  stormDim: 0.45,
});

// Emitter height above a Round 10 crown-kit mount origin (metres, scaled by mount.scale), used
// only when megacity.anchors carries no anchor named after the mount.  Values are measured from
// m12's delivered mega_sky_crown.glb anchor table (audits/anchors.json): sky_fan lens centres sit
// at local y 14.1–16.0 on the ring truss (lift 15), cloud_lens dish centre at y 129.13 (lift 129;
// node bbox top 141.5), holo_ribbon emitter pods at y 29.9 / muzzle tip 30.1 (lift 30; mast head
// 33.85).  megacity v5's own `<mount>_<kind>` crown anchors take priority when present.
export const SHOW_BEAMS_CROWN_LIFT = Object.freeze({
  sky_fan: 15,
  cloud_lens: 129,
  holo_ribbon: 30,
});
// m12 sky_fan barrel elevations (degrees above horizon, barrels 22.5°+45k).
const SKY_FAN_ELEV = Object.freeze([28, 36, 31, 38, 26, 34, 30, 40]);

// Base palette (linear HDR — matches neon_life.js BEAM_PALETTE for cyan/magenta/amber).
export const SHOW_BEAMS_PALETTE = Object.freeze({
  cyan: Object.freeze([0.55, 0.92, 1.00]),
  magenta: Object.freeze([1.00, 0.35, 0.82]),
  amber: Object.freeze([1.00, 0.62, 0.22]),
  white: Object.freeze([0.88, 0.94, 1.00]),
  red: Object.freeze([1.00, 0.32, 0.26]),
});

const COLORS = SHOW_BEAMS_PALETTE;
const CROWN_NODES = Object.freeze(['sky_fan', 'cloud_lens', 'holo_ribbon']);

// Measured R9 mega_show_arrays muzzle offsets (node-local, see megacity.js SHOW_ANCHORS) — used
// only when a caller passes showMounts without anchors.
const MOUNT_MUZZLE = Object.freeze({
  beam_pod: Object.freeze({ offset: Object.freeze([0, 17.4, 5.8]), kind: 'muzzle' }),
  ring_emitter: Object.freeze({ offset: Object.freeze([0, 4.6, 0]), kind: 'ring' }),
  holo_lens: Object.freeze({ offset: Object.freeze([0, 19.5, 1.2]), kind: 'lens' }),
  laser_mast: Object.freeze({ offset: Object.freeze([0, 58.3, 2.3]), kind: 'muzzle' }),
});
const MOUNT_COLOR = Object.freeze({
  beam_pod: 'cyan', ring_emitter: 'magenta', holo_lens: 'white', laser_mast: 'magenta',
});

// Geometry budget per variant: cone 12·6·2 = 144 tris, fan 10·6·2 = 120, curtain 10·7·2 = 140.
// 20 beams worst case (all cones) = 2,880 tris — well under the 8,000 cap.
const CONE_R = 12;
const CONE_H = 6;
const FAN_C = 11;
const FAN_H = 6;
const CURTAIN_C = 11;
const CURTAIN_H = 7;

const FAN_FADE = 0.66;       // face-on sheets are fully lit by |N·V|; scale them below a cone core
const CURTAIN_FADE = 0.60;

// Deterministic fallback ring used only when no megacity anchors/mounts are passed (tooling,
// early boot).  Same azimuth layout as the R9 ad ring so previews stay representative.
const FALLBACK_ANCHORS = (() => {
  const out = [];
  const kinds = ['billboard', 'arch', 'pylon'];
  const cols = ['cyan', 'magenta', 'amber'];
  for (let i = 0; i < 12; i++) {
    const az = i * 30 * DEG;
    const r = i % 2 === 0 ? 390 : 320;
    out.push({
      name: `fallback_ring_${i}`, kind: kinds[i % 3], color: cols[i % 3],
      x: r * Math.sin(az), y: 62 + (i % 4) * 7, z: r * Math.cos(az), host: 'fallback',
    });
  }
  for (let i = 0; i < 4; i++) {
    const az = (45 + i * 90) * DEG;
    out.push({
      name: `fallback_crown_${i}`, kind: 'tower', color: i % 2 ? 'white' : 'cyan',
      x: 480 * Math.sin(az), y: 300 + i * 20, z: 480 * Math.cos(az), host: 'fallback',
    });
  }
  return Object.freeze(out.map(o => Object.freeze(o)));
})();

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

// Integer hash → [0,1): deterministic across engines (no Math.sin / RNG).
function hash01(i) {
  let x = Math.imul((i + 1) | 0, 0x9E3779B1) >>> 0;
  x ^= x >>> 16;
  x = Math.imul(x, 0x85EBCA6B) >>> 0;
  x ^= x >>> 13;
  x = Math.imul(x, 0xC2B2AE35) >>> 0;
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}

function colorOf(name) {
  const c = typeof name === 'string' ? COLORS[name] : null;
  return c || COLORS.white;
}

function anchorAz(a) { return Math.atan2(a.x, a.z); }

// Shortest angular distance on the circle (radians, result in [0, π]).
function angDist(a, b) {
  let d = a - b;
  d -= TAU * Math.round(d / TAU);
  return d < 0 ? -d : d;
}

const KIND_BONUS = { billboard: 0.07, arch: 0.035, pylon: 0 };
const HARDWARE_KINDS = { muzzle: 1, lens: 1, emitter: 1, ring: 1 };
const AD_KINDS = { billboard: 1, arch: 1, pylon: 1 };

// Greedy azimuth picker: nearest unused anchor to targetAz, with a small bonus so a billboard
// wins a tie over an arch over a pylon, and an optional outer-ring bonus (r >= 450 m: the
// r≈492 light-pylon ring is the only low anchor family that also sits inside the 0–15° sky band
// of the outward-looking site cameras).  Pure, deterministic, O(n); `used` is a Uint8Array.
function pickByAz(pool, used, targetAz, outerBonus) {
  let best = -1;
  let bestScore = Infinity;
  for (let i = 0; i < pool.length; i++) {
    if (used && used[i]) continue;
    const a = pool[i];
    let bonus = KIND_BONUS[a.kind] || 0;
    if (outerBonus && Math.hypot(a.x, a.z) >= 450) bonus += outerBonus;
    const score = angDist(anchorAz(a), targetAz) - bonus;
    if (score < bestScore - 1e-9) { bestScore = score; best = i; }
  }
  return best;
}

function localToWorld(m, lx, ly, lz) {
  const sx = Number.isFinite(m.sx) ? m.sx : (Number.isFinite(m.scale) ? m.scale : 1);
  const sy = Number.isFinite(m.sy) ? m.sy : (Number.isFinite(m.scale) ? m.scale : 1);
  const sz = Number.isFinite(m.sz) ? m.sz : (Number.isFinite(m.scale) ? m.scale : 1);
  const ry = Number.isFinite(m.ry) ? m.ry : 0;
  const c = Math.cos(ry), s = Math.sin(ry);
  return [
    (m.x || 0) + sx * lx * c + sz * lz * s,
    (m.y || 0) + sy * ly,
    (m.z || 0) - sx * lx * s + sz * lz * c,
  ];
}

// ── source descriptors (build-time only) ────────────────────────────────────────────────────
// Low ad-ring source.  Two readable shapes from a ground camera near the pit:
//   * 'fan'  — a vertical V-fan blade facing the pit (plane spanned by the radial-up axis and
//              the tangential direction, axis leaning 13–19° outward from vertical): face-on
//              from the pit, its lower rays sit in the 0–15° sky band and the rest climbs up.
//   * 'cone' — a pinwheel shaft: axis turned 80–86° off radial (same rotational sense for every
//              shaft) at 13–17° elevation, so it is seen SIDE-ON from the pit (silhouette shading
//              works) and still stays inside the horizon band over its whole 380–460 m length.
function makeLowSource(a, i, variant) {
  const az0 = Math.atan2(a.x, a.z);
  const w = ((i * 3) % 5) / 4;                      // 0, 0.75, 0.5, 0.25, 1
  let cname = a.color;
  // The pylon ring is all amber; cycle those beams through the show palette so the low ring
  // carries cyan / magenta / amber / white instead of one flat warm tone.
  if (a.kind === 'pylon') cname = ['cyan', 'magenta', 'amber', 'white'][i % 4];
  const c = colorOf(cname);
  if (variant === 'fan') {
    const fanLean = (13 + 6 * w) * DEG;             // lean from vertical (outward)
    const len = 330 + 60 * w + 20 * (((i * 5) % 3) / 2);
    return {
      name: a.name || `low_${i}`, origin: 'low', variant,
      colorName: cname, r: c[0], g: c[1], b: c[2],
      x: a.x, y: a.y, z: a.z, az: az0, elev: HALF_PI - fanLean, len,
      baseR: 0, flare: 0, fanLean, fanHalf: 0.26 + 0.06 * w,
      width: 0, height: 0, curtainTilt: 0,
      fade: FAN_FADE, index: 0, phase: 0,
    };
  }
  const dirSign = -1;                               // consistent pinwheel: every cone turns the same way
  const az = az0 + dirSign * (80 + 6 * w) * DEG;    // tangential, 80–86° off radial
  const elev = (13.4 + 3.0 * w) * DEG;
  const len = 380 + 80 * (((i * 7) % 4) / 3);
  return {
    name: a.name || `low_${i}`, origin: 'low', variant: 'cone',
    colorName: cname, r: c[0], g: c[1], b: c[2],
    x: a.x, y: a.y, z: a.z, az, elev, len,
    baseR: 2.4, flare: 0.030 + 0.010 * (((i * 2) % 4) / 3),
    fanLean: 0, fanHalf: 0, width: 0, height: 0, curtainTilt: 0,
    fade: 1, index: 0, phase: 0,
  };
}

// Hardware muzzle source: low muzzles (skyring piers, y ≈ 109) shoot pinwheel-tangential shafts
// at 14–16° (far-side views see them side-on inside the horizon band); high muzzles / towers
// shoot up-and-out at 55–65° (sky drama).
function makeHardwareSource(a, i) {
  const az0 = Math.atan2(a.x, a.z);
  const low = Number.isFinite(a.y) && a.y < 180;
  const w = ((i * 2) % 3) / 2;
  const cname = a.color || 'cyan';
  const c = colorOf(cname);
  if (low) {
    return {
      name: a.name || `hw_${i}`, origin: 'hardware', variant: 'cone',
      colorName: cname, r: c[0], g: c[1], b: c[2],
      x: a.x, y: a.y, z: a.z,
      az: az0 - (80 + 6 * w) * DEG,          // same pinwheel direction as the low ring cones
      elev: (13.8 + 2.4 * w) * DEG,
      len: 400 + 60 * w,
      baseR: 2.2, flare: 0.026,
      fanLean: 0, fanHalf: 0, width: 0, height: 0, curtainTilt: 0,
      fade: 1, index: 0, phase: 0,
    };
  }
  return {
    name: a.name || `hw_${i}`, origin: 'hardware', variant: 'cone',
    colorName: cname, r: c[0], g: c[1], b: c[2],
    x: a.x, y: a.y, z: a.z,
    az: az0 + ((i % 2) ? 8 : -8) * DEG,
    elev: (55 + 10 * w) * DEG,
    len: 360 + 40 * (i % 3),
    baseR: 2.2, flare: 0.026,
    fanLean: 0, fanHalf: 0, width: 0, height: 0, curtainTilt: 0,
    fade: 1, index: 0, phase: 0,
  };
}

// Round 10 crown kit mount → beam source.
function makeCrownSource(m, anchors, k, lift) {
  const node = typeof m.node === 'string' ? m.node : '';
  const sc = Number.isFinite(m.scale) ? m.scale : 1;
  const liftY = Number.isFinite(lift[node]) ? lift[node] : 20;
  let ox = m.x, oy = m.y + liftY * sc, oz = m.z;
  // Prefer a real megacity anchor belonging to this mount (name prefix match) when one exists.
  if (anchors && anchors.length) {
    const prefix = typeof m.name === 'string' ? m.name : '';
    if (prefix) {
      for (let i = 0; i < anchors.length; i++) {
        const a = anchors[i];
        if (typeof a.name === 'string' && a.name.indexOf(prefix) === 0 && a.y >= m.y - 1) {
          ox = a.x; oy = a.y; oz = a.z;
          break;
        }
      }
    }
  }
  const az = Math.atan2(m.x, m.z);
  let cname = typeof m.color === 'string' && COLORS[m.color] ? m.color : '';
  if (!cname) cname = node === 'holo_ribbon' ? (k % 2 ? 'magenta' : 'cyan')
    : node === 'sky_fan' ? (k % 2 ? 'white' : 'cyan') : 'white';
  const c = colorOf(cname);
  const base = {
    name: m.name || `${node || 'crown'}_${k}`, origin: 'crown', variant: 'cone',
    colorName: cname, r: c[0], g: c[1], b: c[2],
    x: ox, y: oy, z: oz, az, elev: 1.15, len: 420,
    baseR: 4, flare: 0.05, fanLean: 0, fanHalf: 0,
    width: 0, height: 0, curtainTilt: 0,
    fade: 1, index: 0, phase: 0,
  };
  if (node === 'sky_fan') {
    // m12 barrels: 8 tubes at 26–40° elevation pointing radially outward (local +Z = outward).
    // One V-fan blade per mount follows that elevation; it opens in the axis/tangential plane so
    // the sheet still faces the pit.
    base.variant = 'fan';
    const e = SKY_FAN_ELEV[k % SKY_FAN_ELEV.length] * DEG;
    base.fanLean = HALF_PI - e;              // lean from vertical (50–64°)
    base.fanHalf = 0.30 + 0.04 * (k % 2);    // ±17–19.5° V sweep
    base.elev = e;
    base.len = 420 + 12 * (k % 5);
    base.fade = 0.62;
  } else if (node === 'cloud_lens') {
    // m12 dish: pitch 52° toward local +Z (= toward the pit centre), Ø27.3 m dish, lens at 129.1 m.
    base.variant = 'cone';
    base.az = az + Math.PI;                  // inward, over the pit
    base.elev = 0.9076;                      // 52° up (m12 dish_pitch_deg)
    base.len = 560;
    base.baseR = 8;
    base.flare = 0.085;
    base.fade = 1;
  } else if (node === 'holo_ribbon') {
    // m12: 108.1 m span, emitter pods at local y 29.9 shooting straight up (beam_dir 0,1,0).
    base.variant = 'curtain';
    base.width = 108;                        // m12 span_length_m 108.1
    base.height = 330;
    base.curtainTilt = 0;                    // beam_dir (0,1,0)
    base.fade = CURTAIN_FADE;
    base.elev = 0;
  }
  return base;
}

// Build the deterministic source list.  Returns { sources, fallback } — allocation at create.
function buildSources(anchorsIn, mountsIn, opts) {
  const maxBeams = Number.isFinite(opts.maxBeams)
    ? Math.max(SHOW_BEAMS_BUDGET.minBeams, Math.min(SHOW_BEAMS_BUDGET.maxBeams, Math.round(opts.maxBeams)))
    : SHOW_BEAMS_BUDGET.maxBeams;
  const lift = {
    sky_fan: SHOW_BEAMS_CROWN_LIFT.sky_fan,
    cloud_lens: SHOW_BEAMS_CROWN_LIFT.cloud_lens,
    holo_ribbon: SHOW_BEAMS_CROWN_LIFT.holo_ribbon,
  };
  if (opts.crownLift && typeof opts.crownLift === 'object') {
    for (const k of CROWN_NODES) {
      if (Number.isFinite(opts.crownLift[k])) lift[k] = opts.crownLift[k];
    }
  }

  // ── normalize inputs ──────────────────────────────────────────────────────────────────────
  const anchors = [];
  if (Array.isArray(anchorsIn)) {
    for (let i = 0; i < anchorsIn.length; i++) {
      const a = anchorsIn[i];
      if (a && Number.isFinite(a.x) && Number.isFinite(a.y) && Number.isFinite(a.z)) anchors.push(a);
    }
  }
  const mounts = [];
  const crowns = [];
  if (Array.isArray(mountsIn)) {
    for (let i = 0; i < mountsIn.length; i++) {
      const m = mountsIn[i];
      if (!m || !Number.isFinite(m.x) || !Number.isFinite(m.y) || !Number.isFinite(m.z)) continue;
      mounts.push(m);
      const node = typeof m.node === 'string' ? m.node : '';
      if (m.crown === true || CROWN_NODES.indexOf(node) >= 0) crowns.push(m);
    }
  }

  // No anchors but showMounts → resolve the measured muzzle offsets into anchor records.
  if (!anchors.length && mounts.length) {
    for (let i = 0; i < mounts.length; i++) {
      const m = mounts[i];
      const sp = MOUNT_MUZZLE[m.node];
      if (!sp) continue;
      const p = localToWorld(m, sp.offset[0], sp.offset[1], sp.offset[2]);
      anchors.push({
        name: `${m.name || `mount_${i}`}_${sp.kind}`, kind: sp.kind,
        color: m.color || MOUNT_COLOR[m.node] || 'cyan',
        x: p[0], y: p[1], z: p[2], host: m.host || m.name || null,
      });
    }
  }

  let usedFallback = false;
  if (!anchors.length && !crowns.length) {
    usedFallback = true;
    for (let i = 0; i < FALLBACK_ANCHORS.length; i++) anchors.push(FALLBACK_ANCHORS[i]);
  }

  // ── pools ────────────────────────────────────────────────────────────────────────────────
  const lowAd = [], lowHw = [], skyHw = [], hard = [], any = [];
  for (let i = 0; i < anchors.length; i++) {
    const a = anchors[i];
    any.push(a);
    if (AD_KINDS[a.kind]) lowAd.push(a);
    if (HARDWARE_KINDS[a.kind]) hard.push(a);
    if (a.kind === 'muzzle') {
      const host = typeof a.host === 'string' ? a.host : '';
      if (a.y < 140 || host.indexOf('skyring') === 0) skyHw.push(a);
      if (a.y <= 260) lowHw.push(a);
    }
  }

  const sources = [];
  const seen = new Set();
  function push(s) {
    if (!s || sources.length >= maxBeams) return false;
    if (s.name && seen.has(s.name)) return false;
    if (s.name) seen.add(s.name);
    s.index = sources.length;
    s.phase = hash01(s.index * 17 + 5);
    sources.push(s);
    return true;
  }

  const SECTOR8 = [0, 45, 90, 135, 180, 225, 270, 315];
  const SECTOR12 = [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330];
  const OUTER_BONUS = 0.06;                        // radians (≈3.4°) for the r≈492 pylon ring
  const crownCap = Number.isFinite(opts.crownCap)
    ? clamp(Math.round(opts.crownCap), 1, maxBeams) : 10;

  if (crowns.length >= 4) {
    // ── Round 10: crown kit present ─────────────────────────────────────────────────────────
    // The crown kit is capped at `crownCap` (default 10) beams — all sky_fan + cloud_lens, then
    // an evenly spaced subset of holo_ribbon — so at least half of the 20-beam budget stays on
    // the low ring (4 cardinal V-fans + the 6 outer-ring pylon cones) that a ground camera
    // actually sees.  opts.crownCap = 14 uses every crown mount (14 + 6 low).
    const sf = [], cl = [], rib = [], oth = [];
    for (let k = 0; k < crowns.length; k++) {
      const node = typeof crowns[k].node === 'string' ? crowns[k].node : '';
      const src = makeCrownSource(crowns[k], anchors, k, lift);
      if (node === 'sky_fan') sf.push(src);
      else if (node === 'cloud_lens') cl.push(src);
      else if (node === 'holo_ribbon') rib.push(src);
      else oth.push(src);
    }
    rib.sort((a, b) => (a.az - b.az) || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    const ordered = [];
    for (let i = 0; i < sf.length; i++) ordered.push(sf[i]);
    for (let i = 0; i < cl.length; i++) ordered.push(cl[i]);
    for (let i = 0; i < oth.length; i++) ordered.push(oth[i]);
    const ribSlots = Math.max(0, crownCap - ordered.length);
    if (rib.length <= ribSlots) {
      for (let i = 0; i < rib.length; i++) ordered.push(rib[i]);
    } else if (ribSlots > 0) {
      for (let j = 0; j < ribSlots; j++) ordered.push(rib[Math.floor((j * rib.length) / ribSlots)]);
    }
    for (let k = 0; k < ordered.length && sources.length < crownCap && sources.length < maxBeams; k++) push(ordered[k]);

    const pool = lowAd.length ? lowAd : (lowHw.length ? lowHw : any);
    const used = new Uint8Array(pool.length);
    // 4 cardinal V-fans (0/90/180/270°, billboards first)
    for (let k = 0; k < 4 && sources.length < maxBeams; k++) {
      const idx = pickByAz(pool, used, k * 90 * DEG, 0);
      if (idx < 0) continue;
      used[idx] = 1;
      push(makeLowSource(pool[idx], k, 'fan'));
    }
    // the 6 outer-ring pylons (r >= 450) in azimuth order as pinwheel cones
    const outer = [];
    for (let i = 0; i < pool.length; i++) {
      const a = pool[i];
      if (!used[i] && a.kind === 'pylon' && Math.hypot(a.x, a.z) >= 450) outer.push(i);
    }
    outer.sort((ia, ib) => anchorAz(pool[ia]) - anchorAz(pool[ib]) || ia - ib);
    let oi = 4;
    for (let k = 0; k < outer.length && sources.length < maxBeams; k++) {
      used[outer[k]] = 1;
      push(makeLowSource(pool[outer[k]], oi++, 'cone'));
    }
    // If the crown count was partial (< 12), top the low ring up with the remaining 45° sectors.
    for (let s = 0; s < 8 && sources.length < SHOW_BEAMS_BUDGET.minBeams; s++) {
      const idx = pickByAz(pool, used, SECTOR8[s] * DEG, OUTER_BONUS);
      if (idx < 0) continue;
      used[idx] = 1;
      push(makeLowSource(pool[idx], 12 + s, s % 2 ? 'cone' : 'fan'));
    }
  } else {
    // ── R9 tree ─────────────────────────────────────────────────────────────────────────────
    // 12 sector beams every 30° (alternating V-fan / pinwheel cone — all-around coverage from
    // the centre views) + the 6 outer-ring light pylons (r≈492: the only low anchors that also
    // sit in the 0–15° band of the outward-looking site cameras) + 2 skyring pier cones = 20.
    const pool = lowAd.length ? lowAd : (lowHw.length ? lowHw : any);
    const used = new Uint8Array(pool.length);
    for (let k = 0; k < SECTOR12.length && sources.length < maxBeams - 8; k++) {
      const idx = pickByAz(pool, used, SECTOR12[k] * DEG, 0);
      if (idx < 0) continue;
      used[idx] = 1;
      push(makeLowSource(pool[idx], k, k % 2 === 0 ? 'fan' : 'cone'));
    }
    // outer-ring pylons in azimuth order (45, 105, 135, 165, 200, 315 for the R9 plan)
    const outer = [];
    for (let i = 0; i < lowAd.length; i++) {
      const a = lowAd[i];
      if (!used[i] && a.kind === 'pylon' && Math.hypot(a.x, a.z) >= 450) outer.push(i);
    }
    outer.sort((ia, ib) => anchorAz(lowAd[ia]) - anchorAz(lowAd[ib]) || ia - ib);
    let oi = 12;
    for (let k = 0; k < outer.length && sources.length < maxBeams - 2; k++) {
      used[outer[k]] = 1;
      push(makeLowSource(lowAd[outer[k]], oi++, 'cone'));
    }
    // skyring pier muzzle cones (hardware), 2 azimuth targets opposite the pylon gaps
    const skyPool = skyHw.length ? skyHw : hard;
    if (skyPool.length) {
      const usedSky = new Uint8Array(skyPool.length);
      const targets = [105, 285];
      for (let k = 0; k < targets.length && sources.length < maxBeams; k++) {
        const idx = pickByAz(skyPool, usedSky, targets[k] * DEG, 0);
        if (idx < 0) continue;
        usedSky[idx] = 1;
        push(makeHardwareSource(skyPool[idx], k));
      }
    }
  }

  // ── fill: top up to 16 beams from any remaining anchor, then the fallback ring ─────────────
  if (sources.length < 16) {
    for (let i = 0; i < any.length && sources.length < 16; i++) {
      push(makeHardwareSource(any[i], i));
    }
  }
  if (sources.length < 16) {
    for (let i = 0; i < FALLBACK_ANCHORS.length && sources.length < 16; i++) {
      const a = FALLBACK_ANCHORS[i];
      if (a.kind === 'tower') push(makeHardwareSource(a, i));
      else push(makeLowSource(a, i, i % 2 ? 'cone' : 'fan'));
    }
  }

  let fallback = usedFallback ? sources.length : 0;
  if (!fallback) {
    for (let i = 0; i < sources.length; i++) if (sources[i].origin !== 'crown' && sources[i].origin !== 'low' && sources[i].origin !== 'hardware') fallback++;
  }
  return { sources, fallback };
}

// ── geometry builders (append into flat JS arrays; build-time allocation only) ──────────────
function appendCone(src, pos, nor, col, coord, pha, fade, idx, v0) {
  const hx = Math.sin(src.az), hz = Math.cos(src.az);
  const ce = Math.cos(src.elev), se = Math.sin(src.elev);
  const ax = hx * ce, ay = se, az = hz * ce;
  // orthonormal frame around the axis: t tangential (horizontal), b = t × axis
  const tx = hz, ty = 0, tz = -hx;
  const bx = hx * se, by = -ce, bz = hz * se;
  const topR = src.baseR + src.len * Math.tan(src.flare);
  const tanF = Math.tan(src.flare);
  let v = v0;
  for (let i = 0; i <= CONE_H; i++) {
    const s = i / CONE_H;
    const rad = src.baseR + (topR - src.baseR) * s;
    const cx = src.x + ax * src.len * s;
    const cy = src.y + ay * src.len * s;
    const cz = src.z + az * src.len * s;
    for (let j = 0; j <= CONE_R; j++) {
      const th = (j / CONE_R) * TAU;
      const ct = Math.cos(th), st = Math.sin(th);
      // radial normal around the axis
      let nx = tx * ct + bx * st;
      let ny = ty * ct + by * st;
      let nz = tz * ct + bz * st;
      pos.push(cx + nx * rad, cy + ny * rad, cz + nz * rad);
      // cone surface normal (outward): radial - axis·tan(flare)
      let ox = nx - ax * tanF, oy = ny - ay * tanF, oz = nz - az * tanF;
      const oi = 1 / Math.sqrt(ox * ox + oy * oy + oz * oz);
      nor.push(ox * oi, oy * oi, oz * oi);
      col.push(src.r, src.g, src.b);
      coord.push(s, th);
      pha.push(src.phase);
      fade.push(1);
    }
  }
  const row = CONE_R + 1;
  for (let i = 0; i < CONE_H; i++) {
    for (let j = 0; j < CONE_R; j++) {
      const a = v + i * row + j;
      const b = a + 1;
      const c = a + row;
      const d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  return v + (CONE_H + 1) * row;
}

// Fan blade: a vertical V-fan facing the pit.  Axis = up·cos(lean) + radial·sin(lean) (lean from
// vertical), swept in the axis/tangential plane by ±fanHalf: dir(u) = axis·cosβ + t·sinβ.
// Face-on from the pit (normal ≈ inward radial), so the silhouette term is ~1; the u fade gives
// the soft outer rays.
function appendFan(src, pos, nor, col, coord, pha, fade, idx, v0) {
  const sp = Math.sin(src.az), cp = Math.cos(src.az);
  const sl = Math.sin(src.fanLean), cl = Math.cos(src.fanLean);
  const ax = sp * sl, ay = cl, az = cp * sl;      // axis (radial·sin + up·cos)
  const tx = cp, ty = 0, tz = -sp;                // tangential unit
  let v = v0;
  for (let i = 0; i <= FAN_H; i++) {
    const s = i / FAN_H;
    for (let j = 0; j < FAN_C; j++) {
      const u = -1 + (2 * j) / (FAN_C - 1);
      const beta = u * src.fanHalf;
      const cb = Math.cos(beta), sb = Math.sin(beta);
      const dx = ax * cb + tx * sb, dy = ay * cb + ty * sb, dz = az * cb + tz * sb;
      pos.push(src.x + s * src.len * dx, src.y + s * src.len * dy, src.z + s * src.len * dz);
      // ∂P/∂u × ∂P/∂s ∝ (−axis·sinβ + t·cosβ) × dir(u)
      const ux = -ax * sb + tx * cb, uy = -ay * sb + ty * cb, uz = -az * sb + tz * cb;
      const nx = uy * dz - uz * dy, ny = uz * dx - ux * dz, nz = ux * dy - uy * dx;
      const ni = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1);
      nor.push(nx * ni, ny * ni, nz * ni);
      col.push(src.r, src.g, src.b);
      coord.push(s, u);
      pha.push(src.phase);
      const au = u < 0 ? -u : u;
      fade.push(src.fade * (1 - Math.pow(au, 1.6)));
    }
  }
  for (let i = 0; i < FAN_H; i++) {
    for (let j = 0; j < FAN_C - 1; j++) {
      const a = v + i * FAN_C + j;
      const b = a + 1;
      const c = a + FAN_C;
      const d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  return v + (FAN_H + 1) * FAN_C;
}

function appendCurtain(src, pos, nor, col, coord, pha, fade, idx, v0) {
  const sp = Math.sin(src.az), cp = Math.cos(src.az);
  const tx = cp, tz = -sp;                    // tangential (width axis)
  const rx = sp, rz = cp;                     // radial outward
  // normal of the sheet: t × (up + tilt·r) = r - tilt·up, normalised
  const tl = src.curtainTilt;
  const inv = 1 / Math.sqrt(1 + tl * tl);
  const nx = rx * inv, ny = -tl * inv, nz = rz * inv;
  const halfW = src.width * 0.5;
  let v = v0;
  for (let i = 0; i <= CURTAIN_H; i++) {
    const s = i / CURTAIN_H;
    const rise = s * src.height;
    const out = s * tl * src.height;
    for (let j = 0; j < CURTAIN_C; j++) {
      const u = -1 + (2 * j) / (CURTAIN_C - 1);
      pos.push(
        src.x + u * halfW * tx + out * rx,
        src.y + rise,
        src.z + u * halfW * tz + out * rz,
      );
      nor.push(nx, ny, nz);
      col.push(src.r, src.g, src.b);
      coord.push(s, u);
      pha.push(src.phase);
      const au = u < 0 ? -u : u;
      fade.push(src.fade * Math.pow(1 - au * au, 0.8));
    }
  }
  for (let i = 0; i < CURTAIN_H; i++) {
    for (let j = 0; j < CURTAIN_C - 1; j++) {
      const a = v + i * CURTAIN_C + j;
      const b = a + 1;
      const c = a + CURTAIN_C;
      const d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  return v + (CURTAIN_H + 1) * CURTAIN_C;
}

// ── shaders (ESSL 1.00) ─────────────────────────────────────────────────────────────────────
const VS = /* glsl */`
attribute vec3 aColor;
attribute vec2 aCoord;
attribute float aPhase;
attribute float aFade;
varying vec3 vP;
varying vec3 vN;
varying vec3 vColor;
varying vec2 vCoord;
varying float vPhase;
varying float vFade;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vP = mv.xyz;
  vN = normalMatrix * normal;
  vColor = aColor;
  vCoord = aCoord;
  vPhase = aPhase;
  vFade = aFade;
  gl_Position = projectionMatrix * mv;
}`;

const FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uShow;
uniform float uShowPh;
uniform float uNight;
uniform float uStorm;
uniform float uLevel;
uniform float uIdle;
uniform float uShowGain;
uniform float uHueMix;
varying vec3 vP;
varying vec3 vN;
varying vec3 vColor;
varying vec2 vCoord;
varying float vPhase;
varying float vFade;

float h31(vec3 p) {
  return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}
float vn3(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h31(i), h31(i + vec3(1.0, 0.0, 0.0)), f.x),
                 mix(h31(i + vec3(0.0, 1.0, 0.0)), h31(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
             mix(mix(h31(i + vec3(0.0, 0.0, 1.0)), h31(i + vec3(1.0, 0.0, 1.0)), f.x),
                 mix(h31(i + vec3(0.0, 1.0, 1.0)), h31(i + vec3(1.0, 1.0, 1.0)), f.x), f.y), f.z);
}
// Show palette, R9 night_show stage order: cyan → magenta → amber → white (wrap).
vec3 showHue(float ph) {
  float x = fract(ph) * 4.0;
  vec3 c0 = vec3(0.16, 0.78, 1.00);
  vec3 c1 = vec3(1.00, 0.24, 0.86);
  vec3 c2 = vec3(1.00, 0.62, 0.20);
  vec3 c3 = vec3(0.92, 0.95, 1.00);
  vec3 o = mix(c0, c1, smoothstep(0.72, 1.00, x));
  o = mix(o, mix(c1, c2, smoothstep(0.72, 1.00, x - 1.0)), step(1.0, x));
  o = mix(o, mix(c2, c3, smoothstep(0.72, 1.00, x - 2.0)), step(2.0, x));
  o = mix(o, mix(c3, c0, smoothstep(0.72, 1.00, x - 3.0)), step(3.0, x));
  return o;
}
void main() {
  float s = clamp(vCoord.x, 0.0, 1.0);
  float u = vCoord.y;
  vec3 N = normalize(vN);
  vec3 V = normalize(-vP);
  // A grazing section scatters the least light: this is what dissolves the cone silhouette.
  float edge = pow(abs(dot(N, V)), 2.0);
  float dens = exp(-s * 0.85);
  float turb = 0.80 + 0.36 * vn3(vec3(cos(u * 2.0) * 1.65 + vPhase * 9.0, sin(u * 2.0) * 1.65, s * 3.1 - uTime * 0.30 + vPhase * 5.0));
  // Show energy packets rolling up the shaft — exactly zero when uShow = 0 (baseline).
  float wave = 0.5 + 0.5 * sin(s * 7.5 - uTime * 2.3 + vPhase * 6.2831 + uShowPh * 6.2831);
  float packets = 1.0 + uShow * 0.45 * wave * wave * wave;
  // Storm gate: dim electrical flicker driven by state.stormF.
  float flick = 1.0 - uStorm * (0.16 + 0.16 * sin(uTime * 11.0 + vPhase * 37.0));
  // Night gate in-shader (dusk runs at 62 % of the night guard).
  float nightGuard = mix(0.62, 1.0, clamp(uNight, 0.0, 1.0));
  float tail = 1.0 - smoothstep(0.58, 1.0, s);
  float head = smoothstep(0.0, 0.035, s);
  float boost = uIdle + uShow * (1.0 + uShowGain);
  vec3 base = vColor;
  vec3 hue = showHue(uShowPh);
  vec3 col = mix(base, hue, clamp(uHueMix * uShow, 0.0, 1.0));
  float a = edge * dens * turb * tail * head * vFade * packets * flick * nightGuard * boost * uLevel * 0.34;
  if (a < 0.0012) discard;
  gl_FragColor = vec4(col, a);
}`;

// ── factory ─────────────────────────────────────────────────────────────────────────────────
export function createShowBeams(scene, opts = {}) {
  opts = opts || {};
  const mega = opts.megacity && typeof opts.megacity === 'object' ? opts.megacity : null;
  const anchorsIn = Array.isArray(opts.anchors) ? opts.anchors
    : (mega && Array.isArray(mega.anchors) ? mega.anchors : null);
  const mountsIn = Array.isArray(opts.showMounts) ? opts.showMounts
    : (mega && Array.isArray(mega.showMounts) ? mega.showMounts : null);

  const { sources, fallback } = buildSources(anchorsIn, mountsIn, opts);

  let pixelRatio = Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0 ? opts.pixelRatio
    : ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  pixelRatio = clamp(pixelRatio, 0.25, 4);
  let viewW = Number.isFinite(opts.width) && opts.width > 0 ? opts.width : 1280;
  let viewH = Number.isFinite(opts.height) && opts.height > 0 ? opts.height : 720;

  // ── geometry: all beams in one BufferGeometry (world-space positions) ─────────────────────
  const pos = [], nor = [], col = [], coord = [], pha = [], fade = [], index = [];
  const variantCount = { cone: 0, fan: 0, curtain: 0 };
  let vcount = 0;
  for (let i = 0; i < sources.length; i++) {
    const src = sources[i];
    let v1;
    if (src.variant === 'fan') v1 = appendFan(src, pos, nor, col, coord, pha, fade, index, vcount);
    else if (src.variant === 'curtain') v1 = appendCurtain(src, pos, nor, col, coord, pha, fade, index, vcount);
    else v1 = appendCone(src, pos, nor, col, coord, pha, fade, index, vcount);
    variantCount[src.variant] = (variantCount[src.variant] || 0) + 1;
    vcount = v1;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geometry.setAttribute('aColor', new THREE.Float32BufferAttribute(col, 3));
  geometry.setAttribute('aCoord', new THREE.Float32BufferAttribute(coord, 2));
  geometry.setAttribute('aPhase', new THREE.Float32BufferAttribute(pha, 1));
  geometry.setAttribute('aFade', new THREE.Float32BufferAttribute(fade, 1));
  geometry.setIndex(vcount > 65535
    ? new THREE.Uint32BufferAttribute(index, 1)
    : new THREE.Uint16BufferAttribute(index, 1));
  geometry.computeBoundingSphere();
  const tris = index.length / 3;

  // ── material + uniforms ───────────────────────────────────────────────────────────────────
  const tune = {
    intensity: SHOW_BEAMS_DEFAULTS.intensity,
    idle: SHOW_BEAMS_DEFAULTS.idle,
    showGain: SHOW_BEAMS_DEFAULTS.showGain,
    hueMix: SHOW_BEAMS_DEFAULTS.hueMix,
    stormDim: SHOW_BEAMS_DEFAULTS.stormDim,
  };
  if (opts.tune && typeof opts.tune === 'object') {
    if (Number.isFinite(opts.tune.intensity)) tune.intensity = clamp(opts.tune.intensity, 0, 4);
    if (Number.isFinite(opts.tune.idle)) tune.idle = clamp(opts.tune.idle, 0, 2);
    if (Number.isFinite(opts.tune.showGain)) tune.showGain = clamp(opts.tune.showGain, 0, 6);
    if (Number.isFinite(opts.tune.hueMix)) tune.hueMix = clamp01(opts.tune.hueMix);
    if (Number.isFinite(opts.tune.stormDim)) tune.stormDim = clamp01(opts.tune.stormDim);
  }

  const material = new THREE.ShaderMaterial({
    name: 'ShowBeams',
    vertexShader: VS,
    fragmentShader: FS,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    fog: false,
    toneMapped: false,
    uniforms: {
      uTime: { value: 0 },
      uShow: { value: 0 },
      uShowPh: { value: 0 },
      uNight: { value: 0 },
      uStorm: { value: 0 },
      uLevel: { value: 0 },
      uIdle: { value: tune.idle },
      uShowGain: { value: tune.showGain },
      uHueMix: { value: tune.hueMix },
    },
  });
  const U = material.uniforms;

  const group = new THREE.Group();
  group.name = 'show-beams';
  group.userData.rsbNoMerge = true;
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'show-beams-mesh';
  mesh.frustumCulled = false;          // one draw; culling a whole-sky layer never pays
  mesh.renderOrder = 6;
  mesh.matrixAutoUpdate = false;
  mesh.userData.rsbNoMerge = true;
  mesh.visible = false;                // hidden until update() sees a night/dusk gate
  group.add(mesh);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── counts (fixed key set; every value a finite number) ───────────────────────────────────
  let nCrown = 0, nLow = 0, nHard = 0, nFall = 0;
  for (let i = 0; i < sources.length; i++) {
    const o = sources[i].origin;
    if (o === 'crown') nCrown++;
    else if (o === 'low') nLow++;
    else if (o === 'hardware') nHard++;
    else nFall++;
  }
  const counts = {
    beams: sources.length,
    cones: variantCount.cone || 0,
    fans: variantCount.fan || 0,
    curtains: variantCount.curtain || 0,
    crown: nCrown,
    low: nLow,
    hardware: nHard,
    fallback: fallback || nFall,
    draws: 1,
    activeDraws: 0,
    tris,
    verts: vcount,
    maxTris: tris,
    maxDraws: 1,
    level: 0,
    show: 0,
    showPhase: 0,
    updates: 0,
  };

  const poses = sources.map(s => ({
    name: s.name, origin: s.origin, variant: s.variant, color: s.colorName,
    x: +s.x.toFixed(2), y: +s.y.toFixed(2), z: +s.z.toFixed(2),
    azDeg: +(s.az / DEG).toFixed(1), elevDeg: +(s.elev / DEG).toFixed(1),
    len: +s.len.toFixed(1),
  }));

  // ── state ─────────────────────────────────────────────────────────────────────────────────
  let clockT = 0;
  let disposed = false;
  let showLevel = 0;
  let showPhase = 0;
  let showSet = false;                 // a real setShow() call happened (state.show fallback off)

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;

    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;

    // Until setShow() is called, follow night_show v2 telemetry on state if it is present.
    let sl = showLevel;
    let sp = showPhase;
    if (!showSet && state) {
      if (Number.isFinite(state.show)) {
        sl = clamp01(state.show);
        if (sl <= 0) sp = 0;
        else if (Number.isFinite(state.showPhase)) {
          const p = state.showPhase;
          sp = p - Math.floor(p);
          if (!(sp >= 0 && sp < 1)) sp = 0;
        }
      }
    }

    const ti = Number.isFinite(tune.intensity) ? clamp(tune.intensity, 0, 4) : 1;
    const sd = Number.isFinite(tune.stormDim) ? clamp01(tune.stormDim) : SHOW_BEAMS_DEFAULTS.stormDim;
    const idle = Number.isFinite(tune.idle) ? clamp(tune.idle, 0, 2) : SHOW_BEAMS_DEFAULTS.idle;
    const sg = Number.isFinite(tune.showGain) ? clamp(tune.showGain, 0, 6) : SHOW_BEAMS_DEFAULTS.showGain;
    const hm = Number.isFinite(tune.hueMix) ? clamp01(tune.hueMix) : SHOW_BEAMS_DEFAULTS.hueMix;

    const gate = clamp01(nf + 0.55 * df) * (1 - sd * sf) * ti;
    const lvl = gate < 0 ? 0 : gate > 4 ? 4 : gate;

    U.uTime.value = clockT;
    U.uShow.value = sl;
    U.uShowPh.value = sp;
    U.uNight.value = nf;
    U.uStorm.value = sf;
    U.uLevel.value = lvl;
    U.uIdle.value = idle;
    U.uShowGain.value = sg;
    U.uHueMix.value = hm;

    const on = lvl > 0.004;
    mesh.visible = on;
    group.visible = on;
    counts.level = lvl;
    counts.activeDraws = on ? 1 : 0;
    counts.show = sl;
    counts.showPhase = sp;
    counts.updates += 1;
  }

  // setShow(level, phase) — night-show entry point. `level` 0..1 scales the show boost and the
  // palette mix; `phase` 0..1 is a normalized show-cycle position, an integer 1..3 is a stage
  // index (×0.25, night_show's R9 convention).  Missing / non-finite level → 0; missing phase
  // keeps the previous one; level = 0 resets phase.  Persists until the next call; zero alloc.
  function setShow(level, phase) {
    if (disposed) return;
    showSet = true;
    const lv = Number.isFinite(level) ? clamp01(level) : 0;
    if (Number.isFinite(phase)) {
      let p0;
      if (phase >= 1 && phase <= 3 && phase === Math.floor(phase)) p0 = phase * 0.25;
      else p0 = phase - Math.floor(phase);
      if (!(p0 >= 0 && p0 < 1)) p0 = 0;
      showPhase = p0;
    }
    showLevel = lv;
    if (lv <= 0) showPhase = 0;
    const ph = lv > 0 ? showPhase : 0;
    U.uShow.value = lv;
    U.uShowPh.value = ph;
    counts.show = lv;
    counts.showPhase = ph;
  }

  function setPixelRatio(pr) {
    if (Number.isFinite(pr) && pr > 0) pixelRatio = clamp(pr, 0.25, 4);
  }

  function resize(w, h) {
    if (Number.isFinite(w) && w > 0) viewW = w;
    if (Number.isFinite(h) && h > 0) viewH = h;
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (scene && typeof scene.remove === 'function') scene.remove(group);
    mesh.visible = false;
    group.visible = false;
    group.remove(mesh);
    geometry.dispose();
    material.dispose();
    counts.activeDraws = 0;
    counts.level = 0;
    counts.show = 0;
    counts.showPhase = 0;
  }

  // Audit snapshot (allocates; never called from the frame loop).
  function probe() {
    return {
      counts: {
        beams: counts.beams, draws: counts.draws, activeDraws: counts.activeDraws,
        tris: counts.tris, verts: counts.verts, level: counts.level, show: counts.show,
        showPhase: counts.showPhase, crown: counts.crown, low: counts.low,
        hardware: counts.hardware, fallback: counts.fallback,
      },
      uniforms: {
        uTime: U.uTime.value, uShow: U.uShow.value, uShowPh: U.uShowPh.value,
        uNight: U.uNight.value, uStorm: U.uStorm.value, uLevel: U.uLevel.value,
        uIdle: U.uIdle.value, uShowGain: U.uShowGain.value, uHueMix: U.uHueMix.value,
      },
      pixelRatio, viewW, viewH,
      poses,
    };
  }

  return {
    group, update, setShow, setPixelRatio, resize, dispose, counts, tune,
    materials: [material], uniforms: [U], poses, probe,
  };
}

export default createShowBeams;
