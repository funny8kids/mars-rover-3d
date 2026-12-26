#!/usr/bin/env python3
"""build_neon_life_v5.py — generate out/neon_life.js (neon_life v5, Round 11 m10) from the
integrated Round-10 v4 module (docs/g0a-refs/round10/modules/neon_life.js, sha256 checked) by
exact single-match replacements. Every anchor must match exactly once or the build fails.

The R10 v4 source (src/fx/neon_life.js @ 4b640dec...) is the baseline; v5 keeps every R10 line and
only appends / adds opt-in v5 state, so the R10 selftest passes unmodified on the output.

Usage: python3 scripts/build_neon_life_v5.py [baseline_path]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
OUT_DIR = os.path.join(MEMBER, "out")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_BASE = os.path.join(REPO, "docs", "g0a-refs", "round10", "modules", "neon_life.js")
BASE_SHA = "4b640deceefe5665433774bf6d94a0737d465e658338b8161164eed5f1a12b4b"

# (label, old, new) — each old must occur exactly once in the baseline text.
EDITS = []

EDITS.append(("header", """// Round 10 "Rain Night Gala" — neon_life v4 (m8). Whole-file superset of the Round-9 v3 module:""", """// Round 11 "Gala Finale · Skyline Balance + Fireworks Gala" — neon_life v5 (m10). Whole-file
// superset of the Round-10 v4 module (docs/g0a-refs/round10/modules/neon_life.js @ 4b640dec):
// every R10 export, method, field, uniform name, tune key, counts key, stats key, lane / anchor
// / mount layout and the R10 baseline look are preserved bit-for-bit at defaults (showResponse 0,
// showBalance all 1, burst 0, R10 LOD tiers 0 / 1 / 2). New uniforms are exactly 0 at rest.
//
// v5 adds four opt-in layers (all default-neutral; R11 contract superset):
//   • finer LOD ladder — export LOD_LEVELS with six rungs 0..5: R10 rungs 0 (hi/ultra) /
//     1 (std) / 2 (low) are unchanged; rung 3 eco = 30 % cars · 6 beams · pillar inner shell
//     only, rung 4 min = 22 % · 4 · inner, rung 5 micro = 15 % · 3 · inner. setLODLevel(level)
//     accepts any number 0..5 (fractional interpolates between adjacent rung car / beam
//     counts; rungs 3..5 use an exact car prefix clamped to the previous rung so cars are
//     monotone non-increasing) or 'eco'/'min'/'micro'; setLOD('eco'|'min'|'micro') works too.
//     From level 3 up the sky pillar's outer halo shell (640 tris) is dropped via drawRange.
//     setTrisBudget(maxTris) picks the finest rung whose drawn tris <= budget; opts.lodLevel /
//     opts.trisBudget apply it at construction. R10 setLOD(0/1/2), setQuality(tier) and the
//     density inference are untouched (R10 selftest passes unmodified).
//   • show balance — return key `showBalance` (default every field 1): per-program per-layer
//     multipliers A/B/C x traffic/beacon/beam/pillar, written as the separate uniform delta
//     uBal = mul - 1 (exact 0 at default, so R10 gains are unchanged). Mutate in place:
//     life.showBalance.B.pillar = 0.7.
//   • program response v5 — return object `response.level` (0..1, default 0; also
//     setShowResponse(v) / opts.showResponse): adds program-distinct spatial motion on top of
//     the R10 show — A travelling tide, B double-time strobe, C slow swell — through the new
//     uniform uResp (0 at rest -> exact R10 look).
//   • firework burst sync — setBurst(level, azimuth, phase), pulseBurst(strength, azimuth)
//     (one-shot 1.0 s deterministic attack/decay curve on clockT) or optional state.burst /
//     env.burst (+ burstPhase / burstAz) scalars: drives the new uniforms uBurst / uBurstPhase
//     / uBurstAz. Beacons sweep an azimuthal ring wave from the burst seat, traffic / beams /
//     pillar flash and mix 30 % toward warm white. Every term is an exact x1 / +0 at uBurst 0.
//     burstAuto (opts.burstAuto / setBurstAuto(true), default off): reads state.clock + state.nightF
//     and replays the R11 director timetable (export BURST_SCHEDULE, 120 s period, 8 s startAt,
//     28 s duration, A/B/C = cycle % 3) as burst envelopes — zero main.js wiring when enabled;
//     opts.burstSchedule = m5.NIGHT_SHOW_FIREWORKS or m4.FIREWORKS_PROGRAMS (or setBurstSchedule)
//     overrides the built-in mirror at construction / runtime.
// New return keys: setLODLevel, setTrisBudget, showBalance, response, setShowResponse, setBurst,
// pulseBurst, setBurstAuto, setBurstSchedule. New exports: LOD_LEVELS, BURST_SCHEDULE,
// BURST_AUTO_TIMING.
// New uniforms (18 floats, all 0 at rest):
//   traffic  uBurst uBurstPhase uBurstAz uResp uBal
//   beacons  uBurst uBurstPhase uBurstAz uResp uBal
//   beams    uBurst uBurstPhase uResp uBal        (+ uShowRate declared in BEAM_FS)
//   pillar   uBurst uBurstPhase uResp uBal
//
// Round 10 "Rain Night Gala" — neon_life v4 (m8). Whole-file superset of the Round-9 v3 module:"""))

# ── TRAFFIC_VS: vAz varying ──────────────────────────────────────────────────────────────────
EDITS.append(("traffic_vs_varying", """varying float vFade;
varying float vHero;
void main() {
  float R = aRing.x;""", """varying float vFade;
varying float vHero;
varying float vAz;      // R11 v5: azimuth of the ribbon seat (radians, same frame as beacons)
void main() {
  float R = aRing.x;"""))

EDITS.append(("traffic_vs_assign", """  vHero = aBody.w;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);""", """  vHero = aBody.w;
  vAz = ang;              // R11 v5
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);"""))

# ── TRAFFIC_FS ───────────────────────────────────────────────────────────────────────────────
EDITS.append(("traffic_fs_decl", """uniform float uPre;      // R10: 0..1 pre-show ramp (0 = R9 baseline)
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;""", """uniform float uPre;      // R10: 0..1 pre-show ramp (0 = R9 baseline)
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1 (expanding ring front)
uniform float uBurstAz;  // R11 v5: burst azimuth (radians)
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for traffic (0 at rest)
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
varying float vAz;       // R11 v5"""))

EDITS.append(("traffic_fs_v5", """  vec3 col = mix(vCol, progTint(uProgram) * (0.72 + 0.40 * lum), 0.58 * amt);
  gl_FragColor = vec4(col * (a * uLevel * 1.35 * gain * beat), 1.0);""", """  vec3 col = mix(vCol, progTint(uProgram) * (0.72 + 0.40 * lum), 0.58 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(vAz * 2.0 - uTime * 1.6 * (1.0 + uShowRate) + t * 4.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vAz * 3.0 + t * 6.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vAz * 2.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.40 * (strobe - 0.5) + wC * 0.35 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vAz - uBurstAz - uBurstPhase * 6.2831853);
  gain *= 1.0 + uBurst * (0.15 + 0.50 * pow(burstWave, 6.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 1.35 * gain * beat), 1.0);"""))

# ── BEACON_VS ────────────────────────────────────────────────────────────────────────────────
EDITS.append(("beacon_vs_decl", """uniform float uPre;        // R10: 0..1 pre-show ramp
attribute vec3 aColor;""", """uniform float uPre;        // R10: 0..1 pre-show ramp
uniform float uBurst;      // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1 (expanding ring front)
uniform float uBurstAz;    // R11 v5: burst azimuth (radians)
uniform float uResp;       // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;        // R11 v5: show balance delta for beacons (0 at rest)
attribute vec3 aColor;"""))

EDITS.append(("beacon_vs_v5", """  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vCol = mix(aColor, progTint(uProgram), 0.55 * amt);
}`;""", """  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vCol = mix(aColor, progTint(uProgram), 0.55 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(az * 2.0 - uTime * 1.6 * (1.0 + uShowRate));
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + az * 3.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - az);
  vBlink *= 1.0 + uResp * uShow * (wA * 0.35 * (tide - 0.5) + wB * 0.55 * (strobe - 0.5) + wC * 0.35 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(az - uBurstAz - uBurstPhase * 6.2831853);
  vBlink *= 1.0 + uBurst * (0.30 + 0.85 * pow(burstWave, 6.0));
  vBlink *= 1.0 + uBal;
  vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);
}`;"""))

# ── BEAM_FS ──────────────────────────────────────────────────────────────────────────────────
EDITS.append(("beam_fs_decl", """uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uPre;      // R10: 0..1 pre-show ramp
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;""", """uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uPre;      // R10: 0..1 pre-show ramp
uniform float uShowRate; // R11 v5: rhythm delta (response speed = 1 + uShowRate)
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for beams (0 at rest)
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;"""))

EDITS.append(("beam_fs_v5", """  vec3 col = mix(vCol, progTint(uProgram), 0.60 * amt);
  gl_FragColor = vec4(col * (a * uLevel * 0.62 * gain), 1.0);""", """  vec3 col = mix(vCol, progTint(uProgram), 0.60 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(vPhase * 21.0 - uTime * 1.6 * (1.0 + uShowRate) + vFrac * 5.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vPhase * 17.0 + vFrac * 4.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vFrac * 7.0 + vPhase * 6.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.45 * (strobe - 0.5) + wC * 0.40 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vPhase * 6.2831853 - uBurstPhase * 6.2831853);
  gain *= 1.0 + uBurst * (0.20 + 0.45 * pow(burstWave, 4.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 0.62 * gain), 1.0);"""))

# ── PILLAR_FS ────────────────────────────────────────────────────────────────────────────────
EDITS.append(("pillar_fs_decl", """uniform float uShowRate; // R10: rhythm delta (pulse speed = 1 + uShowRate)
uniform float uPre;      // R10: 0..1 pre-show ramp
varying float vFrac;""", """uniform float uShowRate; // R10: rhythm delta (pulse speed = 1 + uShowRate)
uniform float uPre;      // R10: 0..1 pre-show ramp
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for pillar (0 at rest)
varying float vFrac;"""))

EDITS.append(("pillar_fs_v5", """  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.15 * uPre) * (1.0 + 0.35 * hot * uShow);
  gl_FragColor = vec4(col * (a * uLevel * 1.20 * gain), 1.0);""", """  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.15 * uPre) * (1.0 + 0.35 * hot * uShow);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(uTime * 1.6 * (1.0 + uShowRate) - vFrac * 9.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vFrac * 12.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vFrac * 14.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.40 * (strobe - 0.5) + wC * 0.45 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vFrac * 18.0 - uBurstPhase * 12.566371);
  gain *= 1.0 + uBurst * (0.25 + 0.40 * pow(burstWave, 4.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 1.20 * gain), 1.0);"""))

# ── LOD_LEVELS export ────────────────────────────────────────────────────────────────────────
EDITS.append(("lod_levels_export", """  Object.freeze({ id: 'C', key: 'white_finale', label: 'White Finale', primary: Object.freeze([1.00, 0.93, 0.80]), secondary: Object.freeze([1.00, 0.62, 0.26]), rate: 0.75 }),
]);""", """  Object.freeze({ id: 'C', key: 'white_finale', label: 'White Finale', primary: Object.freeze([1.00, 0.93, 0.80]), secondary: Object.freeze([1.00, 0.62, 0.26]), rate: 0.75 }),
]);

// ───────────────────────────── R11 v5 graded LOD ladder ─────────────────────────────
// Six rungs 0..5 (superset of the R10 three-tier LOD). Rungs 0 / 1 / 2 are the R10 ultra-hi /
// std / low budgets verbatim; rungs 3 / 4 / 5 add eco / min / micro and drop the sky-pillar
// outer halo shell (one shell = PSLICE * PSEG * 2 = 640 tris; drawRange keeps the inner column).
// beams 999 means "all beams". Frozen: never mutated at runtime.
export const LOD_LEVELS = Object.freeze([
  Object.freeze({ level: 0, tier: 'hi', carFrac: 1.00, beams: 999, pillarShells: 2 }),
  Object.freeze({ level: 1, tier: 'std', carFrac: 0.62, beams: 12, pillarShells: 2 }),
  Object.freeze({ level: 2, tier: 'low', carFrac: 0.38, beams: 8, pillarShells: 2 }),
  Object.freeze({ level: 3, tier: 'eco', carFrac: 0.30, beams: 6, pillarShells: 1 }),
  Object.freeze({ level: 4, tier: 'min', carFrac: 0.22, beams: 4, pillarShells: 1 }),
  Object.freeze({ level: 5, tier: 'micro', carFrac: 0.15, beams: 3, pillarShells: 1 }),
]);"""))

# ── BURST_SCHEDULE export (R11 m5 timetable mirror) ──────────────────────────────────────────
EDITS.append(("burst_schedule_export", """  Object.freeze({ level: 5, tier: 'micro', carFrac: 0.15, beams: 3, pillarShells: 1 }),
]);""", """  Object.freeze({ level: 5, tier: 'micro', carFrac: 0.15, beams: 3, pillarShells: 1 }),
]);

// ───────────────────────────── R11 v5 firework burst schedule ─────────────────────────────
// Mirror of the delivered Round-11 night_show v3 NIGHT_SHOW_FIREWORKS timetable (m5): show-local
// burst times (s from show start) + shell power per program A/B/C. Only read when burstAuto is
// enabled (opts.burstAuto / setBurstAuto(true)); default off -> exact R10 behaviour.
// The audit script cross-checks these arrays against .ultramath/smy3piz6g/m5/out/night_show.js.
const BURST_SCHED = [
  { times: [1.25, 2.85, 4.45, 5.70, 8.05, 9.95, 11.75, 13.55, 15.25, 16.95, 18.55, 19.95, 21.20, 22.05, 22.55, 22.80, 23.60, 24.70, 25.85, 26.95],
    power: [1.00, 0.95, 1.00, 1.05, 1.00, 1.05, 1.00, 1.00, 0.95, 1.00, 1.00, 1.25, 1.15, 1.15, 1.25, 1.15, 1.15, 1.15, 1.20, 1.30] },
  { times: [0.90, 1.75, 2.60, 3.45, 4.30, 5.15, 5.80, 6.55, 7.15, 7.90, 8.75, 9.65, 10.55, 11.45, 12.35, 13.25, 14.15, 15.05, 15.95, 16.85, 17.95, 19.00, 20.05, 21.05, 22.05, 22.30, 22.65, 22.82, 23.65, 24.65, 25.60, 26.50, 27.15],
    power: [1.00, 0.95, 1.00, 1.00, 0.95, 1.05, 1.05, 1.00, 1.00, 1.00, 1.05, 1.00, 1.00, 1.00, 1.00, 1.00, 1.05, 1.05, 1.00, 1.00, 1.25, 1.15, 1.20, 1.15, 1.25, 1.15, 1.25, 1.15, 1.20, 1.20, 1.25, 1.30, 1.35] },
  { times: [1.60, 4.00, 5.70, 8.90, 11.40, 13.80, 16.20, 18.6, 20.60, 22.45, 22.72, 22.84, 22.95, 24.60, 25.95, 27.00],
    power: [1.00, 1.05, 1.1, 1.00, 1.05, 1.05, 1.1, 1.1, 1.15, 1.25, 1.25, 1.25, 1.25, 1.25, 1.30, 1.35] },
];
export const BURST_SCHEDULE = Object.freeze(BURST_SCHED.map((p) => Object.freeze({
  times: Object.freeze(p.times.slice()),
  power: Object.freeze(p.power.slice()),
})));
export const BURST_AUTO_TIMING = Object.freeze({ period: 120, duration: 28, startAt: 8, nightMin: 0.3, attack: 0.06, life: 1.0, powerScale: 0.75, azStep: 2.399963229728653 });
// Optional override: createNeonLife({ burstSchedule: m5.NIGHT_SHOW_FIREWORKS }) accepts any
// 3-entry array of { bursts | times, power } so the caller can pass the director's own table
// instead of the built-in mirror. Normalised once at construction.
function resolveBurstSchedule(src) {
  if (!Array.isArray(src) || src.length < 3) return BURST_SCHED;
  const out = [];
  for (let p = 0; p < 3; p++) {
    const e = src[p] && typeof src[p] === 'object' ? src[p] : {};
    const tt = [], ww = [];
    if (Array.isArray(e.bursts) && e.bursts.length && typeof e.bursts[0] === 'object') {
      // m4 FIREWORKS_PROGRAMS shape: bursts = [{ t, s, ... }]
      for (let i = 0; i < e.bursts.length; i++) {
        const b = e.bursts[i] || {};
        const a = Number(b.t);
        const s = b.s !== undefined ? Number(b.s) : (Array.isArray(e.power) ? Number(e.power[i]) : 1);
        if (Number.isFinite(a)) { tt.push(a); ww.push(Number.isFinite(s) ? s : 1); }
      }
    } else {
      // m5 NIGHT_SHOW_FIREWORKS shape: bursts = [t...], power = [s...]; or { times, power }
      const t = Array.isArray(e.bursts) ? e.bursts : (Array.isArray(e.times) ? e.times : null);
      const w = Array.isArray(e.power) ? e.power : null;
      if (t && w) {
        for (let i = 0; i < t.length; i++) {
          const a = Number(t[i]);
          const s = Number(w[i]);
          if (Number.isFinite(a)) { tt.push(a); ww.push(Number.isFinite(s) ? s : 1); }
        }
      }
    }
    if (!tt.length) { for (let i = 0; i < BURST_SCHED[p].times.length; i++) { tt.push(BURST_SCHED[p].times[i]); ww.push(BURST_SCHED[p].power[i]); } }
    out.push({ times: tt, power: ww });
  }
  return out;
}"""))

# ── material uniforms (new floats, all 0 at rest) ────────────────────────────────────────────
EDITS.append(("traffic_uniforms", """    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },""", """    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 }, uBurstAz: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },"""))

EDITS.append(("beacon_uniforms", """    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },""", """    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 }, uBurstAz: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },"""))

EDITS.append(("beam_uniforms", """    name: 'NeonSearchlights',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },""", """    name: 'NeonSearchlights',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },"""))

EDITS.append(("pillar_uniforms", """    name: 'NeonSkyPillar',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },""", """    name: 'NeonSkyPillar',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },"""))

# ── v5 state after tuneOf ────────────────────────────────────────────────────────────────────
EDITS.append(("v5_state", """  // tune values are read live every frame; null / undefined / non-finite / negative -> 1.
  function tuneOf(v) { return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 1; }
""", """  // tune values are read live every frame; null / undefined / non-finite / negative -> 1.
  function tuneOf(v) { return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 1; }

  // ── R11 v5 show rebalance state (all neutral by default = exact R10 behaviour) ──────────
  // showBalance: per-program per-layer multiplier (default 1 -> uBal = mul - 1 = 0 exact).
  // Mutate in place: life.showBalance.B.pillar = 0.7 (clamped to 0..4; junk -> 1).
  const SHOW_IDS = ['A', 'B', 'C'];
  const showBalance = {
    A: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
    B: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
    C: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
  };
  function balanceOf(group, layer) {
    const v = group ? group[layer] : undefined;
    return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? Math.min(4, v) : 1;
  }
  // response.level: 0..1 v5 program-response blend (0 = R10 look, 1 = full tide / strobe / swell).
  const response = { level: clamp01(Number(opts.showResponse) || 0) };
  function setShowResponse(v) {
    const n = Number(v);
    if (Number.isFinite(n)) response.level = clamp01(n);
    return response.level;
  }
  // Firework burst sync: direct channel (setBurst) + one-shot deterministic envelope
  // (pulseBurst -> 1.0 s attack / decay curve driven by clockT). Both exactly 0 until driven.
  const BURST_DUR = 1.0, BURST_ATTACK = 0.06;
  let burstDirect = 0, burstDirectAz = 0, burstDirectPhase = 0;
  let burstT0 = -1e9, burstAmp = 0, burstPulseAz = 0;
  let burstEnv = 0, burstPhaseNow = 0, burstAzNow = 0, lastBurst = 0;
  function setBurst(level, azimuth, phase) {
    const v = Number(level);
    burstDirect = Number.isFinite(v) ? clamp01(v) : 0;
    if (azimuth !== undefined) { const a = Number(azimuth); if (Number.isFinite(a)) burstDirectAz = a; }
    if (phase !== undefined) { const p = Number(phase); if (Number.isFinite(p)) burstDirectPhase = clamp01(p); }
    return burstDirect;
  }
  function pulseBurst(strength, azimuth) {
    const s = strength === undefined ? 1 : Number(strength);
    burstAmp = Number.isFinite(s) ? clamp01(s) : 1;
    const a = Number(azimuth);
    burstPulseAz = Number.isFinite(a) ? a : 0;
    burstT0 = clockT;
    return burstAmp;
  }
  // burstAuto: replay the R11 director burst timetable from state.clock + state.nightF when on.
  let burstAuto = opts.burstAuto === true || opts.burstAuto === 1;
  let burstSched = resolveBurstSchedule(opts.burstSchedule);
  function setBurstAuto(on) { burstAuto = !!on; return burstAuto; }
  // Runtime override: pass m5 NIGHT_SHOW_FIREWORKS or m4 FIREWORKS_PROGRAMS (or {times,power}[]).
  function setBurstSchedule(sched) {
    burstSched = resolveBurstSchedule(sched);
    return burstSched.length;
  }
"""))

# ── getShow(): burst field ───────────────────────────────────────────────────────────────────
EDITS.append(("getshow", """  // Read-only show state snapshot for QA / dev probes (allocates only when called).
  function getShow() { return { level: showLevel, phase: showPhase, program: showProgram, pre: showPre }; }""", """  // Read-only show state snapshot for QA / dev probes (allocates only when called).
  // R11 v5: + burst (last effective firework burst energy 0..1; 0 at rest).
  function getShow() { return { level: showLevel, phase: showPhase, program: showProgram, pre: showPre, burst: lastBurst }; }"""))

# ── LOD: pillar-shell state + legacy applyLOD reset ──────────────────────────────────────────
EDITS.append(("lod_state", """  let lodLevel = 0;
  let lodTier = 'hi';
  let carsDrawn = nCars, beamsDrawn = nBeams;""", """  let lodLevel = 0;
  let lodTier = 'hi';
  let carsDrawn = nCars, beamsDrawn = nBeams;
  let lodPillarShells = 2;     // R11 v5: pillar halo shell count at the current fine rung
  // R11 v5: drawn car count per ladder rung (computed once). Rungs 0/1/2 = R10 trafficCut
  // (whole-arc tail cut); rungs 3..5 = exact car prefix clamped to the previous rung so the
  // ladder is monotone non-increasing at every density.
  const lodRungCars = new Int32Array(6);
  lodRungCars[0] = nCars;
  lodRungCars[1] = trafficCut(Math.max(1, Math.round(nCars * LOD_LEVELS[1].carFrac)));
  lodRungCars[2] = trafficCut(Math.max(1, Math.round(nCars * LOD_LEVELS[2].carFrac)));
  for (let lv = 3; lv <= 5; lv++) {
    lodRungCars[lv] = Math.min(lodRungCars[lv - 1], Math.max(1, Math.min(nCars, Math.round(nCars * LOD_LEVELS[lv].carFrac))));
  }"""))

EDITS.append(("lod_legacy_reset", """  function applyLOD(level, tier) {
    let l = Number(level);
    if (!Number.isFinite(l)) l = 0;
    lodLevel = l <= 0 ? 0 : l < 1.5 ? 1 : 2;""", """  function applyLOD(level, tier) {
    let l = Number(level);
    if (!Number.isFinite(l)) l = 0;
    lodLevel = l <= 0 ? 0 : l < 1.5 ? 1 : 2;
    if (lodPillarShells !== 2) { lodPillarShells = 2; pillarGeo.setDrawRange(0, Infinity); }"""))

# ── LOD: fine ladder functions + opts after the R10 init block ───────────────────────────────
EDITS.append(("lod_fine_block", """    if (!initTier) initTier = initLod === 0 ? 'hi' : initLod === 1 ? 'std' : 'low';
    applyLOD(initLod, initTier);
  }

  function update(dt, elapsed, camera, state) {""", """    if (!initTier) initTier = initLod === 0 ? 'hi' : initLod === 1 ? 'std' : 'low';
    applyLOD(initLod, initTier);
  }

  // ── R11 v5 graded LOD (opt-in; R10 tiers 0/1/2 + tier strings stay byte-identical) ───────
  // Rung 0/1/2 go through the legacy applyLOD above (exact R10 arc cut + tris formula); rungs
  // 3..5 and fractional levels interpolate cars / beams continuously (exact car prefix, no
  // arc-boundary snap) and drop the pillar halo shell from rung 3 up (drawRange 640 tris saved).
  const PILLAR_SHELL_TRIS = PSLICE * PSEG * 2;   // one pillar shell = 640 tris
  function lodOf(v) {
    if (typeof v === 'number' && Number.isFinite(v)) return v < 0 ? 0 : v > 5 ? 5 : v;
    if (typeof v === 'string') {
      const s = v.toLowerCase();
      if (s === 'eco') return 3;
      if (s === 'min' || s === 'minimum') return 4;
      if (s === 'micro') return 5;
      if (s === 'std' || s === 'standard') return 1;
      if (s === 'low' || s === 'potato') return 2;
      if (s === 'hi' || s === 'high' || s === 'ultra') return 0;
    }
    return -1;
  }
  function lodRungAt(level) {
    const lv = level < 0 ? 0 : level > 5 ? 5 : level;
    const i0 = Math.floor(lv), f = lv - i0;
    const r0 = LOD_LEVELS[i0], r1 = LOD_LEVELS[f > 0 ? Math.min(5, i0 + 1) : i0];
    const b0 = r0.beams >= 999 ? nBeams : Math.min(nBeams, r0.beams);
    const b1 = r1.beams >= 999 ? nBeams : Math.min(nBeams, r1.beams);
    return {
      frac: r0.carFrac + (r1.carFrac - r0.carFrac) * f,
      beams: Math.max(1, Math.min(nBeams, Math.round(b0 + (b1 - b0) * f))),
      shells: lv < 3 ? 2 : 1,
      tier: r0.tier,
    };
  }
  function applyLODFine(level, tier) {
    let lv = Number(level);
    if (!Number.isFinite(lv)) lv = 0;
    lv = lv < 0 ? 0 : lv > 5 ? 5 : lv;
    if (Number.isInteger(lv) && lv <= 2) {
      return applyLOD(lv, typeof tier === 'string' && tier ? tier : null);   // exact R10 rung
    }
    const q = lodRungAt(lv);
    lodLevel = lv;
    lodTier = typeof tier === 'string' && tier ? tier : q.tier;
    const i0f = Math.floor(lv), ff = lv - i0f;
    const cLo = lodRungCars[i0f], cHi = lodRungCars[Math.min(5, i0f + 1)];
    const cars = ff === 0 ? cLo : Math.max(1, Math.min(nCars, Math.round(cLo + (cHi - cLo) * ff)));
    const beamsN = q.beams;
    let arcsD = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= cars) arcsD = i + 1; else break;
    }
    if (cars > 0 && arcsD === 0) arcsD = 1;
    carsDrawn = cars; beamsDrawn = beamsN;
    trafficGeo.setDrawRange(0, cars * 6);
    beamGeo.setDrawRange(0, beamsN * SEG * 6);
    if (q.shells !== lodPillarShells) {
      lodPillarShells = q.shells;
      if (q.shells >= 2) pillarGeo.setDrawRange(0, Infinity);
      else pillarGeo.setDrawRange(0, q.shells * PSLICE * PSEG * 6);
    }
    stats.tier = lodTier; stats.lod = lodLevel;
    stats.carsDrawn = cars; stats.arcsDrawn = arcsD;
    stats.beamsDrawn = beamsN;
    stats.trafficTrisDrawn = cars * 2;
    stats.beamTrisDrawn = beamsN * SEG * 2;
    stats.trisDrawn = cars * 2 + beamsN * SEG * 2 + q.shells * PILLAR_SHELL_TRIS;
    return lodLevel;
  }
  function trisAtLevel(lv) {
    // deterministic trisDrawn for rung lv without touching state (used by setTrisBudget)
    if (Number.isInteger(lv) && lv <= 2) {
      if (lv <= 0) return nCars * 2 + nBeams * SEG * 2 + pillarTris;
      const cars = trafficCut(Math.max(1, Math.round(nCars * LOD_FRAC[lv])));
      const beamsN = Math.min(nBeams, LOD_BEAMS[lv]);
      return cars * 2 + beamsN * SEG * 2 + pillarTris;
    }
    const q = lodRungAt(lv);
    const i0f = Math.floor(lv), ff = lv - i0f;
    const cLo = lodRungCars[i0f], cHi = lodRungCars[Math.min(5, i0f + 1)];
    const cars = ff === 0 ? cLo : Math.max(1, Math.min(nCars, Math.round(cLo + (cHi - cLo) * ff)));
    return cars * 2 + q.beams * SEG * 2 + q.shells * PILLAR_SHELL_TRIS;
  }
  function setLODLevel(level) {
    const lv = lodOf(level);
    if (lv < 0) return lodLevel;
    applyLODFine(lv, null);
    return lodLevel;
  }
  function setTrisBudget(maxTris) {
    const b = Number(maxTris);
    if (!Number.isFinite(b) || b <= 0) return stats.trisDrawn;
    let chosen = 5;
    for (let lv = 0; lv <= 5; lv++) {
      if (trisAtLevel(lv) <= b) { chosen = lv; break; }
    }
    applyLODFine(chosen, null);
    return stats.trisDrawn;
  }
  // New optional construction options: opts.lodLevel (number 0..5 | 'eco' | 'min' | 'micro')
  // and opts.trisBudget (drawn-triangle ceiling). Absent -> R10 density / quality inference.
  if (opts.lodLevel !== undefined) {
    const lv = lodOf(opts.lodLevel);
    if (lv >= 0) applyLODFine(lv, null);
  } else if (opts.trisBudget !== undefined) {
    setTrisBudget(opts.trisBudget);
  }

  function update(dt, elapsed, camera, state) {"""))

# ── update(): burst + response + balance uniforms ────────────────────────────────────────────
EDITS.append(("update_v5", """    const rateDelta = showLevel * (SHOW_PROGRAMS[showProgram].rate - 1) + showPre * 0.35 * (1 - showLevel);
    const progU = showLevel > 0 || showPre > 0 ? showProgram : 0;
    trafficMat.uniforms.uTime.value = clockT;""", """    const rateDelta = showLevel * (SHOW_PROGRAMS[showProgram].rate - 1) + showPre * 0.35 * (1 - showLevel);
    const progU = showLevel > 0 || showPre > 0 ? showProgram : 0;
    // R11 v5: firework burst envelope (one-shot pulseBurst curve + direct setBurst + optional
    // state.burst / env.burst feeds). Deterministic function of clockT; exactly 0 undriven.
    let bEnv = 0, bPhase = 0, bAz = 0;
    const bAge = clockT - burstT0;
    if (bAge >= 0 && bAge < BURST_DUR) {
      const atk = bAge < BURST_ATTACK ? bAge / BURST_ATTACK : 1;
      const dec = 1 - (bAge - BURST_ATTACK) / (BURST_DUR - BURST_ATTACK);
      bEnv = burstAmp * atk * dec * dec;
      bPhase = clamp01(bAge / BURST_DUR);
      bAz = burstPulseAz;
    }
    if (burstDirect > bEnv) { bEnv = burstDirect; bPhase = burstDirectPhase; bAz = burstDirectAz; }
    if (state && typeof state === 'object') {
      const sb = state.burst;
      if (typeof sb === 'number' && Number.isFinite(sb) && sb > 0) {
        const v = clamp01(sb);
        if (v >= bEnv) {
          bEnv = v;
          if (typeof state.burstPhase === 'number' && Number.isFinite(state.burstPhase)) bPhase = clamp01(state.burstPhase);
          if (typeof state.burstAz === 'number' && Number.isFinite(state.burstAz)) bAz = state.burstAz;
        }
      }
    }
    if (envRef) {
      const eb = envRef.burst;
      if (typeof eb === 'number' && Number.isFinite(eb) && eb > 0) {
        const v = clamp01(eb);
        if (v >= bEnv) {
          bEnv = v;
          if (typeof envRef.burstPhase === 'number' && Number.isFinite(envRef.burstPhase)) bPhase = clamp01(envRef.burstPhase);
          if (typeof envRef.burstAz === 'number' && Number.isFinite(envRef.burstAz)) bAz = envRef.burstAz;
        }
      }
    }
    // burstAuto (opt-in): scheduled R11 bursts derived from state.clock + state.nightF using the
    // director timetable mirror (period 120, startAt 8, duration 28, program = cycle % 3).
    if (burstAuto && state && Number.isFinite(state.clock) && Number.isFinite(state.nightF) && state.nightF > BURST_AUTO_TIMING.nightMin) {
      const clk = state.clock;
      const cyc = Math.floor((clk - BURST_AUTO_TIMING.startAt) / BURST_AUTO_TIMING.period);
      const tt = clk - (BURST_AUTO_TIMING.startAt + cyc * BURST_AUTO_TIMING.period);
      if (tt >= 0 && tt < BURST_AUTO_TIMING.duration) {
        const pi2 = cyc <= 0 ? 0 : ((cyc % 3) + 3) % 3;
        const S = burstSched[pi2];
        for (let i = 0; i < S.times.length; i++) {
          const age = tt - S.times[i];
          if (age >= 0 && age < BURST_AUTO_TIMING.life) {
            const atk2 = age < BURST_AUTO_TIMING.attack ? age / BURST_AUTO_TIMING.attack : 1;
            const dec2 = 1 - (age - BURST_AUTO_TIMING.attack) / (BURST_AUTO_TIMING.life - BURST_AUTO_TIMING.attack);
            const amp2 = Math.min(1, S.power[i] * BURST_AUTO_TIMING.powerScale);
            const e2 = amp2 * atk2 * dec2 * dec2;
            if (e2 > bEnv) {
              bEnv = e2;
              bPhase = age / BURST_AUTO_TIMING.life;
              bAz = (i * BURST_AUTO_TIMING.azStep) % 6.283185307179586;
            }
          }
        }
      }
    }
    burstEnv = bEnv; burstPhaseNow = bPhase; burstAzNow = bAz; lastBurst = bEnv;
    // R11 v5: program response blend + show balance deltas (0 exact at defaults).
    const respU = clamp01(Number(response.level) || 0);
    const balGate = progU > 0 || showPre > 0;
    const balGroup = showBalance[SHOW_IDS[showProgram]];
    const balTraffic = balGate ? balanceOf(balGroup, 'traffic') - 1 : 0;
    const balBeacon = balGate ? balanceOf(balGroup, 'beacon') - 1 : 0;
    const balBeam = balGate ? balanceOf(balGroup, 'beam') - 1 : 0;
    const balPillar = balGate ? balanceOf(balGroup, 'pillar') - 1 : 0;
    trafficMat.uniforms.uBurst.value = bEnv;
    trafficMat.uniforms.uBurstPhase.value = bPhase;
    trafficMat.uniforms.uBurstAz.value = bAz;
    trafficMat.uniforms.uResp.value = respU;
    trafficMat.uniforms.uBal.value = balTraffic;
    beaconMat.uniforms.uBurst.value = bEnv;
    beaconMat.uniforms.uBurstPhase.value = bPhase;
    beaconMat.uniforms.uBurstAz.value = bAz;
    beaconMat.uniforms.uResp.value = respU;
    beaconMat.uniforms.uBal.value = balBeacon;
    beamMat.uniforms.uBurst.value = bEnv;
    beamMat.uniforms.uBurstPhase.value = bPhase;
    beamMat.uniforms.uResp.value = respU;
    beamMat.uniforms.uBal.value = balBeam;
    pillarMat.uniforms.uBurst.value = bEnv;
    pillarMat.uniforms.uBurstPhase.value = bPhase;
    pillarMat.uniforms.uResp.value = respU;
    pillarMat.uniforms.uBal.value = balPillar;
    trafficMat.uniforms.uTime.value = clockT;"""))

# ── setLOD: accept the new rung names ────────────────────────────────────────────────────────
EDITS.append(("setlod_names", """      else if (s === 'std' || s === 'standard') applyLOD(LOD_TIERS.std, 'std');
      else if (s === 'low' || s === 'potato') applyLOD(LOD_TIERS.low, 'low');
    }
    return lodLevel;
  }""", """      else if (s === 'std' || s === 'standard') applyLOD(LOD_TIERS.std, 'std');
      else if (s === 'low' || s === 'potato') applyLOD(LOD_TIERS.low, 'low');
      // R11 v5: new finer rung names (old names above stay R10-exact)
      else if (s === 'eco') applyLODFine(3, 'eco');
      else if (s === 'min' || s === 'minimum') applyLODFine(4, 'min');
      else if (s === 'micro') applyLODFine(5, 'micro');
    }
    return lodLevel;
  }"""))

# ── return object: new keys ──────────────────────────────────────────────────────────────────
EDITS.append(("return_keys", """    // R10 additions (non-breaking): show 2.0 program/pre control, quality LOD + live stats.
    setProgram, setLOD, stats,
  };""", """    // R10 additions (non-breaking): show 2.0 program/pre control, quality LOD + live stats.
    setProgram, setLOD, stats,
    // R11 additions (non-breaking): graded LOD ladder + budget, show balance, response, burst.
    setLODLevel, setTrisBudget, showBalance, response, setShowResponse, setBurst, pulseBurst,
    setBurstAuto, setBurstSchedule,
  };"""))


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main():
    p = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BASE
    with open(p, encoding="utf-8") as f:
        st = f.read()
    got = sha256_text(st)
    if got != BASE_SHA:
        raise SystemExit("FAIL baseline sha %s != %s (%s)" % (got, BASE_SHA, p))
    for label, old, new in EDITS:
        n = st.count(old)
        if n != 1:
            raise SystemExit("FAIL anchor %s matched %d times (want 1)" % (label, n))
        st = st.replace(old, new, 1)
    # sanity: the old R10 blocks that the R10 selftest greps must survive verbatim
    for token in (
        "gain *= 1.0 + 0.10 * uPre + 0.25 * hot * uShow;",
        "gain *= (1.0 + 0.16 * uPre) * (1.0 + 0.25 * hot * uShow);",
        "gain *= (1.0 + 0.15 * uPre) * (1.0 + 0.35 * hot * uShow);",
        "vBlink = vBlink * (1.0 + 0.10 * uPre + 0.25 * hot * uShow) + uPre * 0.22 * pow(preWave, 6.0);",
        "pulse = mix(pulse, pulseR, clamp(abs(uShowRate) * 4.0, 0.0, 1.0));",
        "vec3 progTint(float p) {\n  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));\n  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));\n}",
    ):
        if token not in st:
            raise SystemExit("FAIL R10 token lost: " + token[:60])
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "neon_life.js")
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(st)
    print("neon_life_sha256=%s" % sha256_text(st))
    print("bytes=%d lines=%d" % (len(st.encode("utf-8")), st.count("\n") + 1))


if __name__ == "__main__":
    main()
