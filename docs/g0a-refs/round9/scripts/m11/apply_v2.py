#!/usr/bin/env python3
"""Deterministic builder: src/fx/sky_holo.js (R8 baseline) -> out/sky_holo.js (v2, Round 9).

Every replacement must match exactly once (fails loudly otherwise), so re-running against the
same baseline yields a byte-identical output. Run from the repo root or from this member dir:

    python3 scripts/apply_v2.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MEMBER, '..', '..', '..'))
SRC = os.path.join(REPO, 'src', 'fx', 'sky_holo.js')
DST = os.path.join(MEMBER, 'out', 'sky_holo.js')

EDITS = [
    # ── header comment ────────────────────────────────────────────────────────────────────────
    (
        """// Round 8 \"Sky Vault\" — sky holograms.
//
// Four giant, world-anchored holographic projections hover over the pit skyline.""",
        """// Round 8 \"Sky Vault\" — sky holograms. Round 9 v2 adds the night-show layer.
//
// v2 (Round 9) keeps the R8 contract bit-for-bit — same 4 exports, same API members, same
// anchors/geometry/projection/clearance, same 8 R8 uniforms — and adds:
//   * setShow(level, phase): level 0..1 scales brightness x(1 + 0.6*level), all spin/scan/scroll
//     motion x(1 + 1.8*level) (a JS-integrated uShowT clock, so changing level never jumps a
//     phase) and switches show-only pattern layers (halo glyph re-batch, banner scroll/scan,
//     sphere extra data arcs, rune ignition wave). phase is a 0..1 normalized cycle position or
//     a 1..3 integer stage index (night_show.js stage 0..3). level = 0, phase = 0 is exact R8
//     baseline.
//   * tune = { intensity: 1 }: live multiplier applied to uLevel every frame (safe defaults).
// New uniforms: uShow (0..1), uShowT (accelerated clock; == uTime while the show is off),
// uShowPh (0..1 show phase). Everything show-only is multiplied by uShow, so at baseline it is
// exactly zero and the R8 shader math is unchanged.
//
// Four giant, world-anchored holographic projections hover over the pit skyline.""",
    ),
    # ── fragment prelude uniforms ─────────────────────────────────────────────────────────────
    (
        """uniform float uDetail;  // 0.55 std .. 1.0 hi/ultra; dims the finest pattern layers
varying vec3 vLocal;""",
        """uniform float uDetail;  // 0.55 std .. 1.0 hi/ultra; dims the finest pattern layers
uniform float uShow;    // 0..1 night-show level (setShow): brightness x(1+0.6*uShow) + show-only layers
uniform float uShowT;   // show-accelerated clock: d/dt = 1 + 1.8*uShow (== uTime while show is off)
uniform float uShowPh;  // 0..1 show phase => pattern batch / sweep offsets (0 at baseline)
varying vec3 vLocal;""",
    ),
    # ── halo ──────────────────────────────────────────────────────────────────────────────────
    (
        """  float ar = a + uTime * 0.11;   // outer assembly, slow CCW spin (rad)
  float ar2 = a - uTime * 0.17;  // inner glyph band, opposite spin""",
        """  float ar = a + uShowT * 0.11;   // outer assembly spin; uShowT runs x(1+1.8*uShow) faster in a show
  float ar2 = a - uShowT * 0.17;  // inner glyph band, opposite spin""",
    ),
    (
        """  float sweep = pow(0.5 + 0.5 * cos(ar - uTime * 0.45), 22.0);""",
        """  float sweep = pow(0.5 + 0.5 * cos(ar - uShowT * 0.45), 22.0);""",
    ),
    (
        """  float gph = floor(uTime * 0.45);
  float bit = step(0.46, h21(vec2(ci * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));""",
        """  // show (uShow > 0): the symbol band swaps to a fresh batch stream and changes faster
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.45, 1.55, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float bit = step(0.46, h21(vec2(ci * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));""",
    ),
    (
        """  // time-quantised glitch sector + breathing flicker
  float glq = floor(uTime * 2.1);""",
        """  // show-only: a bright wave ring expanding from the inner hole to the outer rim (0 at baseline)
  float wr = fract(uShowT * 0.28 + uShowPh * 0.5);
  float waveR = 132.0 + 148.0 * wr;
  float dwv = (r - waveR) / 5.5;
  float showWave = exp(-dwv * dwv) * (1.0 - wr);
  col += white * showWave * uShow * 1.1;

  // time-quantised glitch sector + breathing flicker
  float glq = floor(uTime * 2.1);""",
    ),
    (
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop), 1.0);
}`;

// ── 2. sphere""",
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 2. sphere""",
    ),
    # ── sphere ────────────────────────────────────────────────────────────────────────────────
    (
        """  float lon = atan(n.z, n.x) + uTime * 0.06;""",
        """  float lon = atan(n.z, n.x) + uShowT * 0.06;""",
    ),
    (
        """  float ca = cos(uTime * 0.11), sa = sin(uTime * 0.11);""",
        """  float ca = cos(uShowT * 0.11), sa = sin(uShowT * 0.11);""",
    ),
    (
        """  float dash1 = 0.55 + 0.45 * sin(a1 * 22.0 - uTime * 2.6);""",
        """  float dash1 = 0.55 + 0.45 * sin(a1 * 22.0 - uShowT * 2.6);""",
    ),
    (
        """  float dash2 = 0.55 + 0.45 * sin(a2 * 19.0 + uTime * 2.1);""",
        """  float dash2 = 0.55 + 0.45 * sin(a2 * 19.0 + uShowT * 2.1);""",
    ),
    (
        """  float dash3 = 0.55 + 0.45 * sin(a3 * 24.0 - uTime * 3.0);
  col += mag * aaLine(d3, 0.85, px) * w3 * dash3 * 1.35 * face;
""",
        """  float dash3 = 0.55 + 0.45 * sin(a3 * 24.0 - uShowT * 3.0);
  col += mag * aaLine(d3, 0.85, px) * w3 * dash3 * 1.35 * face;

  // show-only data arcs: two extra great-circle bands, rotated with uShowT and swept by uShowPh
  // (every term is x uShow, so baseline uShow=0 leaves the R8 image unchanged)
  float cs = cos(uShowT * 0.23 + uShowPh * 6.2831853);
  float ss = sin(uShowT * 0.23 + uShowPh * 6.2831853);
  vec3 nr2 = vec3(cs * n.x + ss * n.z, n.y, -ss * n.x + cs * n.z);
  vec3 k4 = normalize(vec3(0.70, -0.45, 0.55));
  float d4 = abs(dot(nr2, k4)) * 130.0;
  float a4 = dot(nr2, normalize(cross(k4, vec3(0.0, 0.0, 1.0))));
  float w4 = smoothstep(-0.85, -0.70, a4) * (1.0 - smoothstep(0.55, 0.70, a4));
  float dash4 = 0.55 + 0.45 * sin(a4 * 26.0 - uShowT * 4.2);
  col += cyan * aaLine(d4, 0.9, px) * w4 * dash4 * 1.50 * uShow * face;
  vec3 k5 = normalize(vec3(-0.30, -0.60, 0.74));
  float d5 = abs(dot(nr2, k5)) * 130.0;
  float a5 = dot(nr2, normalize(cross(k5, vec3(0.0, 0.0, 1.0))));
  float w5 = smoothstep(-0.45, -0.30, a5) * (1.0 - smoothstep(0.50, 0.65, a5));
  float dash5 = 0.55 + 0.45 * sin(a5 * 21.0 + uShowT * 3.6);
  col += white * aaLine(d5, 0.9, px) * w5 * dash5 * 1.45 * uShow * face;
""",
    ),
    (
        """  col += cyan * nd * 1.5 * face;
  col += white * pow(min(nd, 1.0), 6.0) * 1.6 * face;""",
        """  col += cyan * nd * 1.5 * (1.0 + 0.8 * uShow) * face;
  col += white * pow(min(nd, 1.0), 6.0) * 1.6 * (1.0 + 0.6 * uShow) * face;""",
    ),
    (
        """  float sweep = exp(-pow((fract(uTime * 0.09) * 2.8 - 1.4 - n.y) * 5.5, 2.0));""",
        """  float sweep = exp(-pow((fract(uShowT * 0.09) * 2.8 - 1.4 - n.y) * 5.5, 2.0));""",
    ),
    (
        """  col *= mix(vec3(1.0), vec3(1.12, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl), 1.0);
}`;

// ── 3. banner""",
        """  col *= mix(vec3(1.0), vec3(1.12, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 3. banner""",
    ),
    # ── banner ────────────────────────────────────────────────────────────────────────────────
    (
        """                        vec2(hcol, 71.0 + floor(uTime * 0.7)),""",
        """                        vec2(hcol, 71.0 + floor(uShowT * mix(0.7, 1.9, uShow) + step(0.001, uShow) * 13.0)),""",
    ),
    (
        """  float yb = y - uTime * 11.0;""",
        """  float yb = y - uShowT * 11.0;   // scroll: x(1+1.8*uShow) faster during a show""",
    ),
    (
        """  float prog = fract(uTime * 0.043 + 0.08);""",
        """  float prog = fract(uShowT * 0.043 + 0.08 + uShowPh * 0.25);""",
    ),
    (
        """  float bh = 10.0 + 66.0 * pow(abs(sin(uTime * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(vec2(bi, floor(uTime * 2.5))));""",
        """  float bh = 10.0 + 66.0 * pow(abs(sin(uShowT * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(vec2(bi, floor(uShowT * 2.5))));""",
    ),
    (
        """  // footer line
  col += cyan * aaLine(abs(y + 181.4), 0.6, px) * (1.0 - smoothstep(70.0, 72.0, abs(x))) * 1.0;""",
        """  // show-only: a bright scan line sweeping down the board (0 at baseline)
  float showY = fract(uShowT * 0.17 + uShowPh) * 420.0 - 210.0;
  float dsy = (y - showY) * 0.15;
  float showBand = exp(-dsy * dsy) * (1.0 - smoothstep(72.0, 75.0, abs(x)));
  col += cyan * showBand * uShow * 0.55;

  // footer line
  col += cyan * aaLine(abs(y + 181.4), 0.6, px) * (1.0 - smoothstep(70.0, 72.0, abs(x))) * 1.0;""",
    ),
    (
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl), 1.0);
}`;

// ── 4. rune""",
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 4. rune""",
    ),
    # ── rune ──────────────────────────────────────────────────────────────────────────────────
    (
        """  float ar = a + uTime * 0.12;
  float ar2 = a - uTime * 0.19;""",
        """  float ar = a + uShowT * 0.12;
  float ar2 = a - uShowT * 0.19;""",
    ),
    (
        """  float gph = floor(uTime * 0.40);
  float bit = step(0.46, h21(vec2(ci * 5.73 + qi.x + gph * 1.11, ri * 3.31 + qi.y + 0.7)));""",
        """  // show: the rune band swaps batch stream and runes ignite in a rotating wave (lit threshold
  // 0.46 -> 0.16..0.35). uShow=0 keeps threshold exactly 0.46 (baseline).
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.40, 1.50, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float hb = h21(vec2(ci * 5.73 + qi.x + gph * 1.11, ri * 3.31 + qi.y + 0.7));
  float ignite = 0.5 + 0.5 * sin(ar2 * 3.0 + uShowPh * 6.2831853 - uShowT * 1.4);
  float bit = step(0.46 - 0.30 * uShow * (0.35 + 0.65 * ignite), hb);""",
    ),
    (
        """  col += mix(mag, cyan, step(0.5, h21(vec2(ci * 2.1 + 4.0, ri + 2.0)))) * rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * sin(uTime * 2.0 + ci * 0.5 + ri * 1.7));""",
        """  vec3 runeCol = mix(mag, cyan, step(0.5, h21(vec2(ci * 2.1 + 4.0, ri + 2.0))));
  runeCol = mix(runeCol, white, 0.35 * uShow * (0.4 + 0.6 * ignite));
  col += runeCol * rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * sin(uTime * 2.0 + ci * 0.5 + ri * 1.7));""",
    ),
    (
        """  float rot = uTime * 0.22;
  float rot2 = -uTime * 0.22 + 1.0471976;""",
        """  float rot = uShowT * 0.22;
  float rot2 = -uShowT * 0.22 + 1.0471976;""",
    ),
    (
        """  col += mix(amber, white, 0.40) * hex * 1.15;""",
        """  col += mix(amber, white, 0.40) * hex * 1.15 * (1.0 + 0.5 * uShow);""",
    ),
    (
        """  col += white * exp(-r * r / 70.0) * 1.25;
  col += cyan * exp(-r * r / 900.0) * 0.40;""",
        """  col += white * exp(-r * r / 70.0) * (1.25 + 0.50 * uShow);
  col += cyan * exp(-r * r / 900.0) * (0.40 + 0.20 * uShow);""",
    ),
    (
        """  float pulse = pow(max(0.0, sin((r - uTime * 14.0) * 0.28)), 12.0);
  col += cyan * pulse * 0.30 * (1.0 - smoothstep(90.0, 96.0, r));""",
        """  float pulse = pow(max(0.0, sin((r - uShowT * 14.0) * 0.28)), 12.0);
  col += cyan * pulse * 0.30 * (1.0 - smoothstep(90.0, 96.0, r));
  // show-only second pulse wave, white and faster (0 at baseline)
  float pulse2 = pow(max(0.0, sin((r - uShowT * 24.0) * 0.24)), 16.0);
  col += white * pulse2 * 0.40 * uShow * (1.0 - smoothstep(90.0, 96.0, r));""",
    ),
    (
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop), 1.0);
}`;

const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail'];""",
        """  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh'];""",
    ),
    # ── JS uniforms ───────────────────────────────────────────────────────────────────────────
    (
        """    uPR: { value: pr },
    uDetail: { value: detail },
  };
}""",
        """    uPR: { value: pr },
    uDetail: { value: detail },
    uShow: { value: 0 },
    uShowT: { value: 0 },
    uShowPh: { value: 0 },
  };
}""",
    ),
    # ── JS: createSkyHolo opts + state ────────────────────────────────────────────────────────
    (
        """  const group = new THREE.Group();
  group.name = 'sky-holo';
  group.userData.rsbNoMerge = true;""",
        """  // Live tuning knob (v2): tune.intensity multiplies uLevel every frame. 1 = neutral.
  const tune = { intensity: 1 };
  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.intensity)) {
    tune.intensity = Math.min(4, Math.max(0, opts.tune.intensity));
  }

  const group = new THREE.Group();
  group.name = 'sky-holo';
  group.userData.rsbNoMerge = true;""",
    ),
    (
        """  // ── state ─────────────────────────────────────────────────────────────────────────────────
  let clockT = 0;
  let focalCss = 700;
  let disposed = false;""",
        """  // ── state ─────────────────────────────────────────────────────────────────────────────────
  let clockT = 0;
  let focalCss = 700;
  let disposed = false;
  // Show layer (v2): setShow(level, phase) stores level 0..1 + phase 0..1; update() integrates
  // showClock at d/dt = 1 + 1.8*showLevel (equals clockT exactly whenever the show stays off).
  let showLevel = 0;
  let showPhase = 0;
  let showLead = 0;   // extra rotation time accumulated by the show (0 = bit-exact baseline)
  let showClock = 0;  // clockT + showLead, written to uShowT""",
    ),
    (
        """    maxTris: tris,
    maxDraws: 4,
    level: 0,
  };""",
        """    maxTris: tris,
    maxDraws: 4,
    level: 0,
    show: 0,
    showPhase: 0,
    showClock: 0,
  };""",
    ),
    # ── JS: update() ──────────────────────────────────────────────────────────────────────────
    (
        """  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;
""",
        """  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    const prevClock = clockT;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;
    // show clock: showLead accumulates the extra time (deltaT * 1.8 * showLevel), so
    // showClock = clockT + showLead advances at x(1 + 1.8*showLevel) and is bit-identical to
    // clockT whenever the show has never been on (showLead === 0).
    const deltaT = clockT > prevClock ? clockT - prevClock : 0;
    showLead += deltaT * (1.8 * showLevel);
    showClock = clockT + showLead;
""",
    ),
    (
        """    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    const lvl = clamp01(nf + 0.55 * df) * (1 - 0.70 * sf) * intensity;

    for (let i = 0; i < 4; i++) {
      const u = materials[i].uniforms;
      u.uTime.value = clockT;
      u.uLevel.value = lvl;
      u.uStorm.value = sf;
      u.uNight.value = nf;
      u.uDusk.value = df;
      u.uFocal.value = focalCss;
      u.uPR.value = pixelRatio;
    }
""",
        """    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    // tune.intensity is a live multiplier; non-finite falls back to 1, clamped to [0, 4].
    const tv = tune.intensity;
    const ti = Number.isFinite(tv) ? Math.min(4, Math.max(0, tv)) : 1;
    const lvl = clamp01(nf + 0.55 * df) * (1 - 0.70 * sf) * intensity * ti;
    const ph = showLevel > 0 ? showPhase : 0;

    for (let i = 0; i < 4; i++) {
      const u = materials[i].uniforms;
      u.uTime.value = clockT;
      u.uLevel.value = lvl;
      u.uStorm.value = sf;
      u.uNight.value = nf;
      u.uDusk.value = df;
      u.uFocal.value = focalCss;
      u.uPR.value = pixelRatio;
      u.uShow.value = showLevel;
      u.uShowT.value = showClock;
      u.uShowPh.value = ph;
    }
""",
    ),
    (
        """    counts.level = lvl;
    counts.activeDraws = active;
  }
""",
        """    counts.level = lvl;
    counts.activeDraws = active;
    counts.show = showLevel;
    counts.showPhase = ph;
    counts.showClock = showClock;
  }

  // setShow(level, phase) — night-show entry point (v2). `level` 0..1 scales the brightness
  // (x(1+0.6*level)), the spin/scan/scroll clock (x(1+1.8*level)) and the show-only pattern
  // layers. `phase` picks the pattern batch / sweep offset: 0..1 is a normalized show-cycle
  // position (fract-wrapped), while an integer stage index 1..3 (night_show.js stage 0..3) maps
  // to 0.25 / 0.5 / 0.75 so the four stages get four distinct batches. Missing or non-finite
  // level -> 0; missing/non-finite phase keeps the previous one. level == 0 resets the phase and
  // is exact R8 baseline. The value persists until the next call (call setShow(0) at the end of a
  // show). Zero allocation, safe after dispose.
  function setShow(level, phase) {
    if (disposed) return;
    const lv = Number.isFinite(level) ? clamp01(level) : 0;
    if (Number.isFinite(phase)) {
      let p0;
      if (phase >= 1 && phase <= 3 && phase === Math.floor(phase)) p0 = phase * 0.25;   // stage index
      else p0 = phase - Math.floor(phase);
      if (!(p0 >= 0 && p0 < 1)) p0 = 0;   // guard fract() rounding to 1.0
      showPhase = p0;
    }
    showLevel = lv;
    if (lv <= 0) showPhase = 0;
    const ph = lv > 0 ? showPhase : 0;
    for (let i = 0; i < 4; i++) {
      const u = materials[i].uniforms;
      u.uShow.value = lv;
      u.uShowPh.value = ph;
    }
    counts.show = lv;
    counts.showPhase = ph;
  }
""",
    ),
    # ── return object ─────────────────────────────────────────────────────────────────────────
    (
        """  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses };""",
        """  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, tune };""",
    ),
]


def main():
    with open(SRC, 'r', encoding='utf-8') as f:
        text = f.read()
    for i, (old, new) in enumerate(EDITS):
        n = text.count(old)
        if n != 1:
            sys.stderr.write(f'EDIT {i} matched {n} times (expected 1):\n{old[:120]!r}\n')
            sys.exit(1)
        text = text.replace(old, new)
    with open(DST, 'w', encoding='utf-8') as f:
        f.write(text)
    h = hashlib.sha256(text.encode('utf-8')).hexdigest()
    print(f'wrote {DST}: {len(text)} bytes, {text.count(chr(10))} lines, sha256 {h}')


if __name__ == '__main__':
    main()
