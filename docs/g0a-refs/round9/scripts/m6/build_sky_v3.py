#!/usr/bin/env python3
"""Build out/sky.js (Round 9 "Rainy Neon Night" sky v3) from the R8 baseline src/world/sky.js.

Every patch is an exact, single-occurrence replacement: the script fails loudly if the baseline
does not match, so it is deterministic and safe to re-run (two runs -> identical sha256).

What changes vs R8 (src/world/sky.js, sha256 0be862ef...aac17):
  1. header comment;
  2. 3 new uniforms declared + initialised: uGlowW (1.0), uShow (0), uFlash (0); the original 7
     uniforms, SKY_VS, setSun(), envScene, the sphere geometry and the material options stay
     byte-identical;
  3. glow dome: 10 lobes re-weighted (primary 17/72/141 deg x0.74, secondary x0.52-0.58, weight
     sum 5.677 -> 3.539 = 0.623x), band top 0.1885 -> 0.172, tail 0.39 -> 0.345, gate y < 0.345,
     multiplied by uGlowW and by a uShow-driven 4-cycle azimuth wave;
  4. uShow: orbital-ring bead pulse wave, station-zone pulse, aurora x(1+0.75*show) + travelling
     brightness ripple, glow dome wave; uShow = 0 leaves every layer at its R9 baseline. Every
     show term is an amplitude/wave multiplier on fixed uTime frequencies, so changing uShow
     never steps an R8 phase;
  5. uFlash: nightF-gated cool-white lift: sky-wide 0.07 + horizon band 0.11*fHor + cloud/haze
     interior 0.15*cloudFlash = 0.33 max scalar add (<= 0.35 cap). No new fbm call.
"""
import os, hashlib, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MYDIR, '..', '..', '..'))
BASE = os.path.join(REPO, 'src', 'world', 'sky.js')
OUT = os.path.join(MYDIR, 'out', 'sky.js')
EXPECT_BASE_SHA = '0be862ef4ee084c5bd75d6ad1344a69809ded4dcafc3ea7e7fb2bd1e133aac17'

PATCHES = []

# ── 1. header comment ────────────────────────────────────────────────────────────────────────────
PATCHES.append((
"""// Round 8 — "Sky Vault Siege" sky. Same uniforms, same interface and the same Mars performance
// (sun disc/glow, lunar maria, wind-sheared dust veils, tableland rim, storm dust and billows)
// as Round 7, now with these night layers:""",
"""// Round 9 — "Rainy Neon Night" sky v3. Same interface, same 7 original uniforms, same Mars
// performance (sun disc/glow, lunar maria, wind-sheared dust veils, tableland rim, storm dust
// and billows) and the same celestial bodies as Round 8 (13° ringed gas giant, 26°-tilted orbital
// arc with 120 beads + 4 station zones, second moon, 3 aurora curtains, brighter Milky Way with
// its two-scale dust lane, three nebulae, sparse meteors). Round 9 adds:
//   * 10-azimuth city-glow dome re-weighted to 0.623× R8 (primary 17°/72°/141° kept as strong
//     peaks at ×0.74; secondary lobes ×0.52–0.58) with a slightly lower vertical extent
//     (band top 0.172, tail 0.345) so the horizon stops washing out;
//   * uGlowW (default 1.0): total glow-dome weight multiplier, tunable at runtime;
//   * uShow (default 0, 0..1 night-show level): orbital-ring bead pulse wave, station-zone
//     pulse, aurora ×(1+0.75·show) + travelling brightness ripple, glow-dome azimuth wave;
//   * uFlash (default 0, 0..1 lightning): night-gated cool-white lift on sky + horizon band +
//     cloud/haze interior, bounded to 0.33 scalar add (<= 0.35 cap).
// The R8 layers follow unchanged:"""))

# ── 2. new uniform declarations ──────────────────────────────────────────────────────────────────
PATCHES.append((
"""uniform float uStorm;
uniform float uTime;

float h21(vec2 p){""",
"""uniform float uStorm;
uniform float uTime;
uniform float uGlowW;    // R9: total city-glow dome weight multiplier (default 1.0)
uniform float uShow;     // R9: night-show level 0..1 (ring/aurora/glow pulses; 0 = baseline)
uniform float uFlash;    // R9: lightning flash 0..1 (sky/cloud/horizon lift, max +0.33)

float h21(vec2 p){"""))

# ── 3. aurora curtain: uShow adds a travelling brightness ripple ─────────────────────────────────
PATCHES.append((
"""  // R8: the ray field drifts sideways with uTime so the curtain reads as flowing.
  float ray = 0.40 + 0.60 * vn(vec2(az * 11.5 + seed + uTime * 0.055, uTime * 0.040 + seed + y * 1.4));
  return aw * body * ray;
}""",
"""  // R8: the ray field drifts sideways with uTime so the curtain reads as flowing.
  float ray = 0.40 + 0.60 * vn(vec2(az * 11.5 + seed + uTime * 0.055, uTime * 0.040 + seed + y * 1.4));
  // R9: uShow (0..1) adds a travelling brightness ripple along the curtain (x1.0..1.25); the
  // R8 drift phase above is untouched, so changing uShow never steps the pattern.
  float ash = clamp(uShow, 0.0, 1.0);
  return aw * body * ray * (1.0 + 0.25 * ash * sin(az * 6.0 - uTime * 2.2 + seed));
}"""))

# ── 4. show / flash drivers in main ──────────────────────────────────────────────────────────────
PATCHES.append((
"""  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);
  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);
""",
"""  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);
  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);
  // R9 show / flash drivers. At uShow = 0 and uFlash = 0 every layer is at its R9 baseline.
  float showL = clamp(uShow, 0.0, 1.0);
  float flashL = clamp(uFlash, 0.0, 1.0);
"""))

# ── 5. orbital ring: bead pulse wave ────────────────────────────────────────────────────────────
PATCHES.append((
"""    float bTw = 0.45 + 0.55 * (0.5 + 0.5 * sin(uTime * (1.2 + bH * 2.6) + bH * 47.0));
    vec3 bCol = mix(vec3(0.45, 0.90, 1.00), vec3(1.00, 0.68, 0.30), step(0.55, fract(bH * 3.7)));
    oCol += bCol * bead * bTw * 1.05;""",
"""    float bTw = 0.45 + 0.55 * (0.5 + 0.5 * sin(uTime * (1.2 + bH * 2.6) + bH * 47.0));
    vec3 bCol = mix(vec3(0.45, 0.90, 1.00), vec3(1.00, 0.68, 0.30), step(0.55, fract(bH * 3.7)));
    // R9 show: a pulse wave runs around the 120 beads (10 cycles per revolution, bCell*pi/6),
    // x1.0..1.95 at uShow = 1 and exactly 1 at uShow = 0 (R9 baseline). bTw is R8's untouched.
    float bShow = 1.0 + 0.95 * showL * (0.5 + 0.5 * sin(uTime * 3.4 - bCell * 0.5235988));
    oCol += bCol * bead * bTw * 1.05 * bShow;"""))

# ── 6. orbital ring: station zone pulse ──────────────────────────────────────────────────────────
PATCHES.append((
"""    float oSeg = 0.62 + 0.38 * sin(oS * 150.0);       // window columns inside a station
    oCol += vec3(0.66, 0.90, 1.00) * osta * (0.34 + 0.34 * oSeg) * (0.75 + 0.25 * abs(ou));
    oCol += vec3(1.00, 0.66, 0.26) * osta * smoothstep(0.30, 0.62, abs(ou)) * 0.42;
    oCol += vec3(0.35, 0.62, 0.95) * ostaH * 0.20 * (0.40 + 0.60 * oa);""",
"""    float oSeg = 0.62 + 0.38 * sin(oS * 150.0);       // window columns inside a station
    // R9 show: the four station zones breathe in sequence and their halo lifts with uShow.
    float oShow = 1.0 + 0.85 * showL * (0.55 + 0.45 * sin(uTime * 2.6 + oS * 6.0));
    oCol += vec3(0.66, 0.90, 1.00) * osta * (0.34 + 0.34 * oSeg) * (0.75 + 0.25 * abs(ou)) * oShow;
    oCol += vec3(1.00, 0.66, 0.26) * osta * smoothstep(0.30, 0.62, abs(ou)) * 0.42 * oShow;
    oCol += vec3(0.35, 0.62, 0.95) * ostaH * 0.20 * (0.40 + 0.60 * oa) * (1.0 + 0.70 * showL);"""))

# ── 7. aurora amplitude boost with uShow ─────────────────────────────────────────────────────────
PATCHES.append((
"""    sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52) * fadeTop * nightF
         * (1.0 - smoothstep(0.05, 0.65, uStorm)) * (1.0 - occ);""",
"""    // R9 show: aurora brightens ×(1 + 0.75·show) (uShow = 0 -> exactly the R8 amplitude).
    sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52) * fadeTop * nightF
         * (1.0 - smoothstep(0.05, 0.65, uStorm)) * (1.0 - occ) * (1.0 + 0.75 * showL);"""))

# ── 8. high veil block: expose cloudFlash mask for the lightning term ────────────────────────────
PATCHES.append((
"""  if (y > 0.012){
    vec2 cp = d.xz / max(y, 0.05);""",
"""  float cloudFlash = 0.0;          // R9: cirrus/haze mask reused by the uFlash lift below
  if (y > 0.012){
    vec2 cp = d.xz / max(y, 0.05);"""))

PATCHES.append((
"""    float veilW = (0.032 + 0.72 * dayF + 0.39 * duskF) * (1.0 + uStorm * 1.6);
    sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));
  }""",
"""    float veilW = (0.032 + 0.72 * dayF + 0.39 * duskF) * (1.0 + uStorm * 1.6);
    sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));
    cloudFlash = cover * fade;     // R9 flash: the same veil field is lit from inside (max +0.15)
  }"""))

# ── 9. glow dome re-weight, vertical shrink, uGlowW + uShow wave ─────────────────────────────────
PATCHES.append((
"""  // ── 3. Horizon city-glow domes ────────────────────────────────────────────────────────────
  // R8: ten neon light domes ringing the horizon. The R7 eight are 1.3× brighter (weights ×1.3)
  // and ×1.3 taller: main band y ∈ [−0.03, 0.1885] (was 0.145), scatter tail to y 0.39 (was 0.30).
  // New lobes at az 105° (amber) and az 285° (cyan) answer the R8 mid-ring megastructures.
  // Painted after the mesa ridge: light pollution lives in the air in front of the far range, so
  // the ridge keeps its silhouette and the glow reads in its gaps and over its foot. Night + dusk
  // only, and the dust pass below swallows it in a storm.
  if (y < 0.39) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.0585, 0.1885, y));
    float gt = (1.0 - smoothstep(0.156, 0.39, y)) * smoothstep(0.117, 0.1625, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = vec3(0.0);
    gcol += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.715; // amber   · refinery  az  17°
    gcol += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.676; // cyan    · gate      az  72°
    gcol += vec3(1.00, 0.56, 0.16) * glowLobe(azg, 1.83, 0.24) * 0.44;  // amber   · NEW       az 105°
    gcol += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.494; // violet  ·           az 110°
    gcol += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.728; // magenta · twin      az 141°
    gcol += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.572; // violet  ·           az 216°
    gcol += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.520; // blue    ·           az 264°
    gcol += vec3(0.22, 0.86, 1.00) * glowLobe(azg, 4.97, 0.25) * 0.44;  // cyan    · NEW       az 285°
    gcol += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.572; // rose    ·           az 305°
    gcol += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.520; // amber   ·           az 345°
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    sky += gcol * (gy + gt * 0.30) * gsh * gAct;
  }""",
"""  // ── 3. Horizon city-glow domes ────────────────────────────────────────────────────────────
  // R8: ten neon light domes ringing the horizon, weights ×1.3 and ×1.3 taller (band top 0.1885,
  // tail to 0.39). R9 re-weights them for the deep-rain-night look:
  //   * overall amplitude 0.623× R8 (weight sum 3.539 vs 5.677): the three primary clusters —
  //     17° refinery/arco_a2 (0.715→0.529), 72° gate (0.676→0.500), 141° twin arcology
  //     (0.728→0.539) — stay strong peaks at ×0.74, the seven secondary lobes drop to ×0.52–0.58
  //     (105° 0.229, 110° 0.267, 216° 0.332, 264° 0.291, 285° 0.229, 305° 0.332, 345° 0.291);
  //   * vertical extent slightly pulled in: main band y ∈ [−0.03, 0.172] (was 0.1885), scatter
  //     tail to 0.345 (was 0.39), branch gate y < 0.345 (was 0.39) — band profile integral ×0.912,
  //     so integrated dome energy ≈0.57× R8;
  //   * uGlowW (default 1.0) multiplies the whole dome; uShow adds a 4-cycle azimuth wave
  //     ×(1 + 0.55·show·sin(4·az − 2.4·t)) so lobes light up in sequence (show = 0 -> 1.0).
  // Painted after the mesa ridge: light pollution lives in the air in front of the far range, so
  // the ridge keeps its silhouette and the glow reads in its gaps and over its foot. Night + dusk
  // only, and the dust pass below swallows it in a storm.
  if (y < 0.345) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.054, 0.172, y));
    float gt = (1.0 - smoothstep(0.143, 0.345, y)) * smoothstep(0.107, 0.148, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = vec3(0.0);
    gcol += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.529; // amber   · refinery  az  17° · primary ×0.74
    gcol += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.500; // cyan    · gate      az  72° · primary ×0.74
    gcol += vec3(1.00, 0.56, 0.16) * glowLobe(azg, 1.83, 0.24) * 0.229; // amber   ·           az 105° · secondary ×0.52
    gcol += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.267; // violet  ·           az 110° · secondary ×0.54
    gcol += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.539; // magenta · twin      az 141° · primary ×0.74
    gcol += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.332; // violet  ·           az 216° · secondary ×0.58
    gcol += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.291; // blue    ·           az 264° · secondary ×0.56
    gcol += vec3(0.22, 0.86, 1.00) * glowLobe(azg, 4.97, 0.25) * 0.229; // cyan    ·           az 285° · secondary ×0.52
    gcol += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.332; // rose    ·           az 305° · secondary ×0.58
    gcol += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.291; // amber   ·           az 345° · secondary ×0.56
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    float gShow = 1.0 + 0.55 * showL * sin(azg * 4.0 - uTime * 2.4);  // R9 show: azimuth wave
    sky += gcol * (gy + gt * 0.30) * gsh * gAct * max(uGlowW, 0.0) * gShow;
  }"""))

# ── 10. lightning flash lift (after dust, before output) ─────────────────────────────────────────
PATCHES.append((
"""    sky = mix(sky, dustLow * (0.5 + uDayRaw * 0.8), billow * uStorm * 0.55);
  }
  gl_FragColor = vec4(sky, 1.0);""",
"""    sky = mix(sky, dustLow * (0.5 + uDayRaw * 0.8), billow * uStorm * 0.55);
  }

  // ── 9. Lightning flash (R9 uFlash) ─────────────────────────────────────────────────────────
  // uFlash is driven by thunder_lightning.js (0..1 double-flash envelope). The cool-white lift is
  // gated by nightF (no daytime overexposure is possible) and bounded by construction:
  //   0.07 sky-wide + 0.11 horizon band (fHor) + 0.15 cloud/haze interior (cloudFlash, above)
  //   = 0.33 max scalar add, times max channel 1.00 -> <= 0.35 cap. uFlash = 0 adds nothing.
  if (flashL > 0.001) {
    float fHor = exp(-max(y, 0.0) * 3.6);
    sky += vec3(0.62, 0.76, 1.00) * (flashL * nightF * (0.07 + 0.11 * fHor + 0.15 * cloudFlash));
  }
  gl_FragColor = vec4(sky, 1.0);"""))

# ── 11. createSky(): add the 3 new uniforms with defaults (nothing else changes) ─────────────────
PATCHES.append((
"""      uDay: { value: 0.8 }, uDayRaw: { value: 0.8 }, uStorm: { value: 0 }, uTime: { value: 0 },
    },""",
"""      uDay: { value: 0.8 }, uDayRaw: { value: 0.8 }, uStorm: { value: 0 }, uTime: { value: 0 },
      uGlowW: { value: 1.0 }, uShow: { value: 0 }, uFlash: { value: 0 },
    },"""))


def main():
    base = open(BASE, 'r', encoding='utf-8').read()
    sha = hashlib.sha256(base.encode('utf-8')).hexdigest()
    if sha != EXPECT_BASE_SHA:
        print('FATAL: baseline src/world/sky.js sha256 %s != expected R8 %s' % (sha, EXPECT_BASE_SHA))
        sys.exit(1)
    out = base
    for i, (old, new) in enumerate(PATCHES, 1):
        n = out.count(old)
        if n != 1:
            print('FATAL: patch %d matched %d times (must be exactly 1)' % (i, n))
            sys.exit(1)
        out = out.replace(old, new)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, OUT)
    h = hashlib.sha256(out.encode('utf-8')).hexdigest()
    print('wrote %s (%d bytes, sha256 %s)' % (OUT, len(out.encode('utf-8')), h))


if __name__ == '__main__':
    main()
