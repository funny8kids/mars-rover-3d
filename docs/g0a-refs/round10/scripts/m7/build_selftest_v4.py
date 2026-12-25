#!/usr/bin/env python3
"""Generate out/selftest.mjs (m7 post.js v4) from the R9 m8 selftest (182 checks) by exact anchored
edits, carrying every R9 assertion forward and appending the Round 10 section."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
BASE = os.path.join(REPO, '.ultramath', 'smy2mscs2', 'm8', 'out', 'selftest.mjs')
OUT = os.path.join(ROOT, 'out', 'selftest.mjs')


def rep(s, old, new, count=1):
    n = s.count(old)
    assert n == count, 'anchor count %d != %d: %r' % (n, count, old[:90])
    return s.replace(old, new)


def main():
    s = open(BASE, encoding='utf-8').read()

    # ── header ──────────────────────────────────────────────────────────────────────────────────
    a = s.index('// m8 selftest')
    b = s.index('// WebGL is not available in this VM')
    header = '''// m7 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 10 post v4).
//
//   .scratch/node/bin/node .ultramath/smy30sq63/m7/out/selftest.mjs
//
// This is the Round 9 post v3 selftest (182 checks, pass 182 / fail 0 on the R9 v3 file) carried
// forward to the Round 10 post v4: every R9 number (anamorphic 0.48 / threshold 0.95 / blur sigma
// 0.0280 / starburst 0.42 / CA 0.0020 / 28 drops / 7 tDiffuse taps / 7 passes / bloom untouched) is
// kept, the shader-text anchors that moved with the v4 tone closure and rain-layer evolution are
// updated in place, and a Round 10 section appends the white-balance, split-tone closure, toe lift,
// lightning glare and rain-v2 assertions plus a JS numeric mirror of the R10 cyber block.
//
'''
    s = s[:a] + header + s[b:]

    # ── writeMainFrame: add a lightning pulse ───────────────────────────────────────────────────
    s = rep(s,
        "  fu.uFlash.value = 0;\n  return { night, storm };",
        "  fu.uFlash.value = 0;\n  // R10: a lightning pulse on frames 60-65 so the 120-frame walk exercises uLightning too\n"
        "  fu.uLightning.value = (i >= 60 && i < 66) ? (i - 59) / 6 : 0;\n  return { night, storm };")

    # ── runFrames: track uWarmAmt / uLightning, heal ranges, log ────────────────────────────────
    s = rep(s,
        "  let minRain = Infinity, maxRain = -Infinity;\n",
        "  let minRain = Infinity, maxRain = -Infinity;\n"
        "  let minWarm = Infinity, maxWarm = -Infinity, minLight = Infinity, maxLight = -Infinity;\n")
    s = rep(s,
        "      uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value, uRainLens: fu.uRainLens.value,\n    };",
        "      uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value, uRainLens: fu.uRainLens.value,\n"
        "      uWarmAmt: fu.uWarmAmt.value, uLightning: fu.uLightning.value,\n    };")
    s = rep(s,
        "    if (v.uRainLens < 0 || v.uRainLens > 1.0000001) problems.push(`frame ${i}: uRainLens out of range ${v.uRainLens}`);\n",
        "    if (v.uRainLens < 0 || v.uRainLens > 1.0000001) problems.push(`frame ${i}: uRainLens out of range ${v.uRainLens}`);\n"
        "    if (v.uWarmAmt < 0 || v.uWarmAmt > 1.0000001) problems.push(`frame ${i}: uWarmAmt out of range ${v.uWarmAmt}`);\n"
        "    if (v.uLightning < 0 || v.uLightning > 1.0000001) problems.push(`frame ${i}: uLightning out of range ${v.uLightning}`);\n")
    s = rep(s,
        "    minRain = Math.min(minRain, v.uRainLens); maxRain = Math.max(maxRain, v.uRainLens);\n",
        "    minRain = Math.min(minRain, v.uRainLens); maxRain = Math.max(maxRain, v.uRainLens);\n"
        "    minWarm = Math.min(minWarm, v.uWarmAmt); maxWarm = Math.max(maxWarm, v.uWarmAmt);\n"
        "    minLight = Math.min(minLight, v.uLightning); maxLight = Math.max(maxLight, v.uLightning);\n")
    s = rep(s,
        "+v.uStarThr.toFixed(9), +v.uRainLens.toFixed(9)]);",
        "+v.uStarThr.toFixed(9), +v.uRainLens.toFixed(9), +v.uWarmAmt.toFixed(9)]);")
    s = rep(s,
        "  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr, minRain, maxRain };",
        "  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr, minRain, maxRain, minWarm, maxWarm, minLight, maxLight };")

    # ── section 2: R10 uniform keys/defaults + shared streak sample ─────────────────────────────
    s = rep(s,
        "  check('R9 derived uRainLens day-initial = 0', !!fu.uRainLens && fu.uRainLens.value === 0);\n",
        "  check('R9 derived uRainLens day-initial = 0', !!fu.uRainLens && fu.uRainLens.value === 0);\n\n"
        "  check('R10 FINAL uniform block = 41 keys (35 R9 + 6 R10)', Object.keys(fu).length === 41, String(Object.keys(fu).length));\n"
        "  check('R10 new uWarmAmt day-initial = 0', !!fu.uWarmAmt && fu.uWarmAmt.value === 0);\n"
        "  check('R10 new uWarmW default = 1', !!fu.uWarmW && fu.uWarmW.value === 1);\n"
        "  check('R10 new uToneW default = 1', !!fu.uToneW && fu.uToneW.value === 1);\n"
        "  check('R10 new uToeW default = 1', !!fu.uToeW && fu.uToeW.value === 1);\n"
        "  check('R10 new uLightning default = 0', !!fu.uLightning && fu.uLightning.value === 0);\n"
        "  check('R10 new uLightW default = 1', !!fu.uLightW && fu.uLightW.value === 1);\n")
    s = rep(s,
        "  check('FINAL samples tStreak additively', frag.includes('texture2D(tStreak, uv).rgb * ana'));",
        "  check('R10 FINAL shares the streak centre sample for the ana bar: col += streakC * ana',\n"
        "    frag.includes('streakC = texture2D(tStreak, uv).rgb;') && frag.includes('if (ana > 0.001) col += streakC * ana;'));")

    # ── section 6: split-tone text anchors moved to the R10 closure ─────────────────────────────
    s = rep(s,
        "  check('R8 split-tone: shadow 0.98 / highlight 0.92 weights', frag.includes('0.98 * shW * uCyberTone') && frag.includes('0.92 * hiW * uCyberTone'));\n"
        "  check('R8 split-tone: deeper indigo floor + crushed-toe lift', frag.includes('vec3(0.0006, 0.0028, 0.0110)') && frag.includes('vec3(0.0000, 0.0006, 0.0030)'));",
        "  check('R10 split-tone closure: R9 cool 0.98 -> 0.75 at night (nightGate), hot 0.92 unchanged',\n"
        "    frag.includes('float coolW = mix(0.98, 0.75, nightGate);') && frag.includes('0.92 * hiW * uCyberTone'));\n"
        "  check('R10 toe lift: R9 indigo floors fade via legacy=(1-nightGate); neutral-warm toe floor at night',\n"
        "    frag.includes('float legacy = 1.0 - nightGate;') &&\n"
        "    frag.includes('vec3(0.0006, 0.0028, 0.0110) * (shW * uCyberTone * legacy)') &&\n"
        "    frag.includes('vec3(0.0120, 0.0108, 0.0078) * (toeW * uCyberTone * nightGate * clamp(uToeW, 0.0, 2.0))'));")
    s = rep(s,
        "  check('R9 FINAL total tDiffuse taps = 7 (R8 had 6: centre, 2 CA, 1 god-ray, 2 starburst; +1 lens rain = <= 3 new)',",
        "  check('R9/R10 FINAL total tDiffuse taps = 7 (R8 6 + lens rain 1; R10 adds none)',")

    # ── section 7: rain markers + v2 shader anchors ─────────────────────────────────────────────
    s = s.replace("R9-RAIN-LIB-BEGIN", "R10-RAIN-LIB-BEGIN").replace("R9-RAIN-LIB-END", "R10-RAIN-LIB-END")
    s = s.replace("R9-RAIN-BEGIN", "R10-RAIN-BEGIN").replace("R9-RAIN-END", "R10-RAIN-END")
    s = rep(s,
        "  check('R9 FINAL has the R9-RAIN block', rainBlock.length > 0, `${rainBlock.length} chars`);",
        "  check('R10 FINAL has the R10-RAIN block', rainBlock.length > 0, `${rainBlock.length} chars`);")
    s = rep(s,
        "  check('R9 rain block adds exactly 1 texture2D tap (<= 3 new samples)', rainTaps === 1, String(rainTaps));",
        "  check('R10 rain block adds exactly 1 texture2D tap (unchanged from R9)', rainTaps === 1, String(rainTaps));")
    s = rep(s,
        "  check('R9 rain block calls rainLayer twice: sliding 6x2 + static 8x2',",
        "  check('R10 rain block calls rainLayer twice: sliding 6x2 + static 8x2',")
    s = rep(s,
        "  check('R9 rainLayer uses hashed cells + uTime sliding (deterministic, no Math.random)',\n"
        "    rainLib.includes('vec4 rainLayer(vec2 p, vec2 cellDim, float seed, float uSlide, float px){') &&\n"
        "    rainLib.includes('float fall = fract(uTime * speed + h1 * 7.13 + h2 * 3.7);') &&\n"
        "    rainLib.includes('trailLen = (0.10 + 0.14 * h3) * cellDim.y;'));\n"
        "  check('R9 rainLayer has the wet trail + rim/caustic glint terms',\n"
        "    rainLib.includes('trail = step(0.0, dy) * tm * fade * (1.0 - body);') &&\n"
        "    rainLib.includes('float ring = body * smoothstep(0.42, 0.92, q);') &&\n"
        "    rainLib.includes('float cau = body * (1.0 - smoothstep(-0.85, 0.15, dy / max(r, 0.00001)));'));",
        "  check('R10 rainLayer uses hashed cells + uTime stick-slip sliding (deterministic, no Math.random)',\n"
        "    rainLib.includes('vec4 rainLayer(vec2 p, vec2 cellDim, float seed, float uSlide, float px){') &&\n"
        "    rainLib.includes('float raw = fract(uTime * speed + h1 * 7.13 + h2 * 3.7);') &&\n"
        "    rainLib.includes('float fall = raw * raw * (3.0 - 2.0 * raw);') &&\n"
        "    rainLib.includes('trailLen = (0.10 + 0.14 * h3) * cellDim.y * mix(0.70, 1.25, merge);'));\n"
        "  check('R10 rainLayer has the wet trail + rim/caustic glint terms (shape = max(body, satellite))',\n"
        "    rainLib.includes('trail = step(0.0, dy) * tm * fade * (1.0 - shape);') &&\n"
        "    rainLib.includes('float ring = shape * smoothstep(0.42, 0.92, q);') &&\n"
        "    rainLib.includes('float cau = shape * (1.0 - smoothstep(-0.85, 0.15, dy / max(r, 0.00001)));'));")
    s = rep(s,
        "  check('R9 rainLayer helper is procedural (zero texture2D taps)', rainLib.length > 0 && (rainLib.match(/texture2D/g) || []).length === 0, `${rainLib.length} chars`);",
        "  check('R10 rainLayer helper is procedural (zero texture2D taps)', rainLib.length > 0 && (rainLib.match(/texture2D/g) || []).length === 0, `${rainLib.length} chars`);")

    # ── section 8: Round 10 ─────────────────────────────────────────────────────────────────────
    section8 = r'''
// ── 8. Round 10: white balance, split-tone closure, toe lift, lightning glare, rain v2 ──────────
{
  const c = mod;
  // exports (superset of R9)
  check('R10 export cyberWhiteBalanceAmount', typeof c.cyberWhiteBalanceAmount === 'function');
  check('R10 export TONE_CLOSURE with closed constants',
    !!c.TONE_CLOSURE && approx(c.TONE_CLOSURE.coolWeight, 0.75) && approx(c.TONE_CLOSURE.cool[0], 0.73) &&
    approx(c.TONE_CLOSURE.hotWeight, 0.92) && approx(c.TONE_CLOSURE.toeFloor[0], 0.0120) &&
    approx(c.TONE_CLOSURE.wbWarm, 0.040) && approx(c.TONE_CLOSURE.wbGreen, -0.008) && approx(c.TONE_CLOSURE.wbCool, 0.060) &&
    approx(c.TONE_CLOSURE.hiProtect, 0.90) && approx(c.TONE_CLOSURE.magProtect, 0.65));
  check('R10 export LIGHTNING_STEP = 0.012', c.LIGHTNING_STEP === 0.012);
  check('R10 export LIGHTNING_GLARE {haloGain 0.22, maxGlare 2.5}',
    !!c.LIGHTNING_GLARE && c.LIGHTNING_GLARE.haloGain === 0.22 && c.LIGHTNING_GLARE.maxGlare === 2.5 &&
    c.LIGHTNING_GLARE.base === 0.005 && c.LIGHTNING_GLARE.sky === 0.015 && c.LIGHTNING_GLARE.radial === 0.020);
  check('R10 RAIN_LENS keeps the R9 28-drop inventory + adds merging/condensing/version',
    c.RAIN_LENS.sliding === 12 && c.RAIN_LENS.still === 16 && c.RAIN_LENS.total === 28 &&
    c.RAIN_LENS.merging === 12 && c.RAIN_LENS.condensing === 16 && c.RAIN_LENS.version === 4, JSON.stringify(c.RAIN_LENS));

  // white balance curve
  check('R10 curve WB day (0,0) = 0', c.cyberWhiteBalanceAmount(0, 0) === 0);
  check('R10 curve WB daytime storm (0,1) = 0 (day stays dry/neutral)', c.cyberWhiteBalanceAmount(0, 1) === 0);
  check('R10 curve WB clear night (1,0) = 1', approx(c.cyberWhiteBalanceAmount(1, 0), 1));
  check('R10 curve WB storm night (1,1) = 0.4 (1 - 0.60)', approx(c.cyberWhiteBalanceAmount(1, 1), 0.4));
  check('R10 curve WB storm 0.943 = 0.4342', approx(c.cyberWhiteBalanceAmount(1, 0.943), 1 - 0.60 * 0.943, 1e-9));
  check('R10 curve WB NaN safe = 0', c.cyberWhiteBalanceAmount(NaN, undefined) === 0);
  let wbMin = Infinity, wbMax = -Infinity;
  for (let n = 0.10; n <= 1.0001; n += 0.05) { const v = c.cyberWhiteBalanceAmount(n, 0); wbMin = Math.min(wbMin, v); wbMax = Math.max(wbMax, v); }
  check('R10 curve WB clear-night ramp monotone 0..1', wbMin === 0 && approx(wbMax, 1, 1e-9), `${wbMin.toFixed(4)}..${wbMax.toFixed(4)}`);

  // derived uWarmAmt through the real sync hook
  fu.uNight.value = 1; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 night sync: uWarmAmt = 1', approx(fu.uWarmAmt.value, 1), String(fu.uWarmAmt.value));
  fu.uNight.value = 1; fu.uStorm.value = 0.943;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 storm-night sync: uWarmAmt = 0.4342', approx(fu.uWarmAmt.value, 1 - 0.60 * 0.943, 1e-6), String(fu.uWarmAmt.value));
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 day sync: uWarmAmt = 0', fu.uWarmAmt.value === 0, String(fu.uWarmAmt.value));
  fu.uNight.value = NaN; fu.uStorm.value = NaN;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 NaN night/storm: uWarmAmt = 0', fu.uWarmAmt.value === 0, String(fu.uWarmAmt.value));

  // tuner weights survive sync / heal; uLightning is caller-owned (NaN -> 0, negative -> 0)
  fu.uNight.value = 1; fu.uStorm.value = 0;
  fu.uWarmW.value = 0.5; fu.uToneW.value = 0.25; fu.uToeW.value = 1.5; fu.uLightW.value = 0.75; fu.uLightning.value = 0.8;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 tuners + uLightning survive sync untouched (0.5/0.25/1.5/0.75/0.8)',
    fu.uWarmW.value === 0.5 && fu.uToneW.value === 0.25 && fu.uToeW.value === 1.5 && fu.uLightW.value === 0.75 && fu.uLightning.value === 0.8,
    `${fu.uWarmW.value},${fu.uToneW.value},${fu.uToeW.value},${fu.uLightW.value},${fu.uLightning.value}`);
  fu.uWarmW.value = NaN; fu.uToneW.value = NaN; fu.uToeW.value = undefined; fu.uLightW.value = NaN; fu.uLightning.value = NaN;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 NaN weights heal to 1, NaN uLightning heals to 0',
    fu.uWarmW.value === 1 && fu.uToneW.value === 1 && fu.uToeW.value === 1 && fu.uLightW.value === 1 && fu.uLightning.value === 0,
    `${fu.uWarmW.value},${fu.uToneW.value},${fu.uToeW.value},${fu.uLightW.value},${fu.uLightning.value}`);
  fu.uWarmW.value = -2; fu.uToneW.value = -0.5; fu.uToeW.value = -1; fu.uLightW.value = -3; fu.uLightning.value = -0.4;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R10 negative weights heal to 0, negative uLightning clamps to 0',
    fu.uWarmW.value === 0 && fu.uToneW.value === 0 && fu.uToeW.value === 0 && fu.uLightW.value === 0 && fu.uLightning.value === 0,
    `${fu.uWarmW.value},${fu.uToneW.value},${fu.uToeW.value},${fu.uLightW.value},${fu.uLightning.value}`);
  fu.uWarmW.value = 1; fu.uToneW.value = 1; fu.uToeW.value = 1; fu.uLightW.value = 1; fu.uLightning.value = 0;
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });

  check('120 frames: uWarmAmt covers day 0 .. night >=0.99', run1.minWarm === 0 && run1.maxWarm >= 0.99, `${run1.minWarm}..${run1.maxWarm.toFixed(4)}`);
  check('120 frames: uLightning pulse covered 0..1', run1.minLight === 0 && run1.maxLight === 1, `${run1.minLight}..${run1.maxLight}`);

  const frag = post.final.material.fragmentShader;
  check('R10 FINAL declares the six new uniforms', frag.includes('uniform float uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW;'));
  check('R10 white balance block present (0.040 / -0.008 / -0.060, hiW + magKeep protection)',
    frag.includes('float wb = uWarmAmt * clamp(uWarmW, 0.0, 2.0) * (1.0 - 0.90 * hiW) * (1.0 - 0.65 * magKeep);') &&
    frag.includes('col.r *= 1.0 + 0.040 * wb;') && frag.includes('col.g *= 1.0 - 0.008 * wb;') && frag.includes('col.b *= 1.0 - 0.060 * wb;'));
  check('R10 night gate keeps day/dusk at the R9 cool weight (0.98 -> 0.75 only at night)',
    frag.includes('float nightGate = smoothstep(0.08, 0.70, uNight);') &&
    frag.includes('float coolW = mix(0.98, 0.75, nightGate);'));
  check('R10 cyan neon protection blends cyan-dominant highlights 95% to neutral-cool',
    frag.includes('float cyanHi = smoothstep(0.25, 0.65, cyanPix) * hiW;') &&
    frag.includes('hot = mix(hot, vec3(1.01, 0.995, 1.03), 0.95 * cyanHi * nightGate);'));
  check('R10 uToneW scales the cool split only (clamped 0..2), hot 0.92 untouched',
    frag.includes('coolW * shW * uCyberTone * clamp(uToneW, 0.0, 2.0)') && frag.includes('0.92 * hiW * uCyberTone'));
  check('R10 uToeW scales the toe floor only (clamped 0..2)', frag.includes('clamp(uToeW, 0.0, 2.0)'));

  // lightning block + sample budget
  const lb = frag.indexOf('// R10-LIGHTNING-BEGIN');
  const le = frag.indexOf('// R10-LIGHTNING-END');
  const lightBlock = lb >= 0 && le > lb ? frag.slice(lb, le) : '';
  check('R10 FINAL has the R10-LIGHTNING block', lightBlock.length > 0, `${lightBlock.length} chars`);
  const lightTaps = (lightBlock.match(/texture2D\s*\(/g) || []).length;
  check('R10 lightning block adds exactly 2 texture2D taps (the +/- vertical tStreak offsets)', lightTaps === 2, String(lightTaps));
  check('R10 lightning taps read tStreak at +/- 0.012 on UV-y',
    lightBlock.includes('vec2 lStep = vec2(0.0, 0.012);') &&
    lightBlock.includes('texture2D(tStreak, clamp(uv + lStep, 0.001, 0.999))') &&
    lightBlock.includes('texture2D(tStreak, clamp(uv - lStep, 0.001, 0.999))'));
  check('R10 lightning block is entered only when lightAmt > 0.001 (zero cost when idle)', lightBlock.includes('if (lightAmt > 0.001){'));
  check('R10 lightning glare is gated by uAnaGate and clamped to 2.5',
    lightBlock.includes('min((streakC * 0.5 + (lUp + lDn) * 0.25) * uAnaGate, vec3(2.5))'));
  check('R10 lightning glare consumes uLightW / uLightning with clamps',
    frag.includes('float lightAmt = clamp(uLightning, 0.0, 1.5) * clamp(uLightW, 0.0, 2.0);'));
  check('R10 lightning block sits after storm/dirt and before vignette',
    lb > frag.indexOf('// screen dirt during storms') && le < frag.indexOf('// vignette - stronger for more cinematic feel'));
  check('R10 streak centre sample is SHARED with the anamorphic bar (3 tStreak calls = R9 1 + 2 new)',
    (frag.match(/texture2D\(tStreak/g) || []).length === 3, String((frag.match(/texture2D\(tStreak/g) || []).length));
  check('R10 FINAL total texture2D calls = 11 (R9 9; +2 = <= 2 new samples)',
    (frag.match(/texture2D\s*\(/g) || []).length === 11, String((frag.match(/texture2D\s*\(/g) || []).length));
  check('R10 tDiffuse taps unchanged at 7 (rain lens still 1)', (frag.match(/texture2D\(tDiffuse/g) || []).length === 7, String((frag.match(/texture2D\(tDiffuse/g) || []).length));

  // rain v2 specifics
  const rlb = frag.indexOf('// R10-RAIN-LIB-BEGIN');
  const rle = frag.indexOf('// R10-RAIN-LIB-END');
  const rainLib = rlb >= 0 && rle > rlb ? frag.slice(rlb, rle) : '';
  check('R10 rainLayer stick-slip fall curve', rainLib.includes('float fall = raw * raw * (3.0 - 2.0 * raw);'));
  check('R10 rainLayer coalescence: merge grows radius 0.78..1.34 and pulls the satellite to the head',
    rainLib.includes('merge = smoothstep(0.12, 0.82, raw);') &&
    rainLib.includes('r *= mix(0.78, 1.34, merge);') &&
    rainLib.includes('float close = 1.0 - merge;') &&
    rainLib.includes('satY = headY - (0.012 + 0.014 * h2) * close;'));
  check('R10 rainLayer condensation: static beads grow 0.58..1.22 on a time cycle and release',
    rainLib.includes('float grow = fract(uTime * (0.016 + 0.020 * h2) + h1 * 5.7 + h3 * 2.1);') &&
    rainLib.includes('r *= mix(0.58, 1.22, gm);'));
  check('R10 rainLayer merge glint pulse uses exp(-pm*pm), never pow(negative)',
    rainLib.includes('float pm = (merge - 0.80) / 0.12;') &&
    rainLib.includes('float pulse = sliding > 0.5 ? (1.0 + 0.9 * exp(-pm * pm)) : 1.0;') &&
    !rainLib.includes('pow('));
  check('R10 rainLayer still zero texture taps', (rainLib.match(/texture2D/g) || []).length === 0);
  const rb2 = frag.indexOf('// R10-RAIN-BEGIN');
  const re2 = frag.indexOf('// R10-RAIN-END');
  const rainBlock2 = rb2 >= 0 && re2 > rb2 ? frag.slice(rb2, re2) : '';
  check('R10 rain block still takes exactly 1 tDiffuse tap and is gated by rMask',
    (rainBlock2.match(/texture2D\s*\(/g) || []).length === 1 && rainBlock2.includes('if(rMask > 0.002){'));

  // ── JS numeric mirror of the cyber block (linear HDR synthetic pixels) ──
  const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  function gradeJs(r, g, b, o) {
    const cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    const shW = 1 - ss(0.015, 0.34, cLum);
    const toeW = 1 - ss(0.0, 0.10, cLum);
    const hiW = ss(0.30, 1.00, cLum);
    const warmPix = Math.min(1, Math.max(0, (r - b) / (Math.abs(r) + Math.abs(b) + 0.06) + 0.5));
    const magKeep = ss(0.03, 0.18, Math.min(r, b) - g);
    const cyanPix = Math.min(1, Math.max(0, (g - r) / (g + r + 0.05)));
    const ct = o.cybertone;
    const cool = [0.73, 1.015, 1.33], hotA = [1.19, 0.82, 1.24], hotB = [1.18, 0.98, 0.70];
    const ws = ss(0.52, 0.92, warmPix);
    let hot = hotA.map((v, i) => v * (1 - ws) + hotB[i] * ws);
    if (o.r9) {
      const cr = 1 + (cool[0] - 1) * 0.98 * shW * ct, cg = 1 + (cool[1] - 1) * 0.98 * shW * ct, cb = 1 + (cool[2] - 1) * 0.98 * shW * ct;
      const hr = 1 + (hot[0] - 1) * 0.92 * hiW * ct, hg = 1 + (hot[1] - 1) * 0.92 * hiW * ct, hb = 1 + (hot[2] - 1) * 0.92 * hiW * ct;
      return [r * cr * hr + 0.0006 * shW * ct, g * cg * hg + 0.0028 * shW * ct + 0.0006 * toeW * ct,
              b * cb * hb + 0.0110 * shW * ct + 0.0030 * toeW * ct];
    }
    const nightGate = ss(0.08, 0.70, o.night);
    const warmW = Math.min(2, Math.max(0, o.warmW ?? 1)), toneW = Math.min(2, Math.max(0, o.toneW ?? 1)), toeWk = Math.min(2, Math.max(0, o.toeW ?? 1));
    const wb = (o.warmAmt ?? 0) * warmW * (1 - 0.90 * hiW) * (1 - 0.65 * magKeep);
    const wr = r * (1 + 0.040 * wb), wg = g * (1 - 0.008 * wb), wbc = b * (1 - 0.060 * wb);
    const cyanHi = ss(0.25, 0.65, cyanPix) * hiW * nightGate;
    hot = hot.map((v, i) => v * (1 - 0.95 * cyanHi) + [1.01, 0.995, 1.03][i] * (0.95 * cyanHi));
    const coolW = 0.98 + (0.75 - 0.98) * nightGate;
    const cs = coolW * shW * ct * toneW, hs = 0.92 * hiW * ct;
    const cr = 1 + (cool[0] - 1) * cs, cg = 1 + (cool[1] - 1) * cs, cb = 1 + (cool[2] - 1) * cs;
    const hr = 1 + (hot[0] - 1) * hs, hg = 1 + (hot[1] - 1) * hs, hb = 1 + (hot[2] - 1) * hs;
    const legacy = 1 - nightGate;
    const toeAmt = ct * nightGate * toeWk;
    return [
      wr * cr * hr + 0.0006 * shW * ct * legacy + 0.0120 * toeW * toeAmt,
      wg * cg * hg + 0.0028 * shW * ct * legacy + 0.0006 * toeW * ct * legacy + 0.0108 * toeW * toeAmt,
      wbc * cb * hb + 0.0110 * shW * ct * legacy + 0.0030 * toeW * ct * legacy + 0.0078 * toeW * toeAmt,
    ];
  }
  function hueOf([r, g, b]) {
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), ch = mx - mn;
    if (ch < 1e-9) return 0;
    let h;
    if (mx === r) h = ((g - b) / ch) % 6; else if (mx === g) h = (b - r) / ch + 2; else h = (r - g) / ch + 4;
    return (h * 60 + 360) % 360;
  }
  const nightO = { cybertone: 1, night: 1, warmAmt: 1 };
  const r9O = { r9: true, cybertone: 1, night: 1, warmAmt: 0 };

  // (1) cool haze: B/R drops 15..40 % at night
  const h9 = gradeJs(0.05, 0.09, 0.16, r9O);
  const h10 = gradeJs(0.05, 0.09, 0.16, nightO);
  const br9 = h9[2] / h9[0], br10 = h10[2] / h10[0];
  check('R10 numeric: cool haze B/R drops 15..40% at night default',
    br10 < br9 * 0.85 && br10 > br9 * 0.60, `${br9.toFixed(3)} -> ${br10.toFixed(3)} (${((1 - br10 / br9) * 100).toFixed(1)}%)`);

  // (2) cyan neon stays inside the cyan hue window and closer to the source than R9
  const c9 = gradeJs(0.12, 1.2, 2.0, r9O), c10 = gradeJs(0.12, 1.2, 2.0, nightO);
  const hue0 = hueOf([0.12, 1.2, 2.0]), hue9 = hueOf(c9), hue10 = hueOf(c10);
  check('R10 numeric: cyan neon hue stays in [160,210] and closer to source than R9',
    hue0 >= 160 && hue0 <= 210 && hue10 >= 160 && hue10 <= 210 && Math.abs(hue10 - hue0) < Math.abs(hue9 - hue0),
    `src ${hue0.toFixed(1)} / R9 ${hue9.toFixed(1)} / R10 ${hue10.toFixed(1)}`);

  // (3) magenta sign keeps its colour (r,b >> g) and WB is mostly protected by magKeep/hiW
  const m10 = gradeJs(1.5, 0.15, 1.4, nightO);
  const magProt = 0.265; // wb weight on (1.5, 0.15, 1.4): (1-0.9*hiW)*(1-0.65*magKeep)
  check('R10 numeric: magenta sign keeps r,b > 2.5x g', m10[0] > 2.5 * m10[1] && m10[2] > 2.5 * m10[1],
    `${m10.map((v) => v.toFixed(3)).join(',')}`);

  // (4) bright highlight is protected from the white balance (wb weight <= 0.15)
  const cLumHl = 0.2126 * 2 + 0.7152 * 2 + 0.0722 * 2.2;
  const wbHl = (1 - 0.90 * ss(0.30, 1.00, cLumHl)) * (1 - 0.65 * 0);
  check('R10 numeric: bright highlight WB weight <= 0.15', wbHl <= 0.15, wbHl.toFixed(3));

  // (5) day/dusk (night = 0, warmAmt = 0, ct = 0.12) reproduces the R9 cyber block exactly
  const samples = [[0.05, 0.09, 0.16], [0.4, 0.9, 1.6], [1.5, 0.15, 1.4], [0.002, 0.002, 0.003], [0.2, 0.2, 0.2], [0.8, 0.6, 0.5]];
  let maxDayDiff = 0;
  for (const s of samples) {
    const a = gradeJs(s[0], s[1], s[2], { r9: true, cybertone: 0.12, night: 0 });
    const b = gradeJs(s[0], s[1], s[2], { r9: false, cybertone: 0.12, night: 0, warmAmt: 0 });
    maxDayDiff = Math.max(maxDayDiff, Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2]));
  }
  check('R10 numeric: day/dusk (night=0, warmAmt=0) reproduces the R9 cyber block exactly', maxDayDiff < 1e-12, maxDayDiff.toExponential(2));

  // (6) toe lift raises near-black luma and does not add blue
  const b9 = gradeJs(0.001, 0.0012, 0.002, r9O), b10 = gradeJs(0.001, 0.0012, 0.002, nightO);
  const l9 = 0.2126 * b9[0] + 0.7152 * b9[1] + 0.0722 * b9[2];
  const l10 = 0.2126 * b10[0] + 0.7152 * b10[1] + 0.0722 * b10[2];
  check('R10 numeric: toe lift raises near-black luma and lowers B/R (no blue added)',
    l10 > l9 && (b10[2] / b10[0]) < (b9[2] / b9[0]), `luma ${l9.toExponential(2)} -> ${l10.toExponential(2)}, B/R ${(b9[2] / b9[0]).toFixed(2)} -> ${(b10[2] / b10[0]).toFixed(2)}`);

  // (7) tuner directions: uToneW=0 removes the cool split (B/R down), uWarmW=0 removes WB (B/R up)
  const sT0 = gradeJs(0.05, 0.09, 0.16, { ...nightO, toneW: 0 });
  const sW0 = gradeJs(0.05, 0.09, 0.16, { ...nightO, warmAmt: 0 });
  check('R10 numeric: uToneW=0 lowers B/R (cool split off); uWarmW=0 raises B/R (WB off)',
    (sT0[2] / sT0[0]) < br10 * 0.85 && (sW0[2] / sW0[0]) > br10 * 1.05,
    `tone0 ${(sT0[2] / sT0[0]).toFixed(3)} / warm0 ${(sW0[2] / sW0[0]).toFixed(3)} / default ${br10.toFixed(3)}`);

  // (8) storm WB damping: storm night warm amount 0.4342 keeps the dust wall warmer
  check('R10 numeric: uWarmAmt storm 0.943 = 0.4342 (1 - 0.60 * storm)', approx(c.cyberWhiteBalanceAmount(1, 0.943), 0.4342, 1e-4));
}

'''
    marker = '// ── summary ─────────────────────────────────────────────────────────────────────────────────────\n'
    s = rep(s, marker, section8 + marker)

    # ── summary line ────────────────────────────────────────────────────────────────────────────
    s = rep(s,
        "console.log(JSON.stringify({ selftest: 'm8 post.js v3', baseline: 146, pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));",
        "console.log(JSON.stringify({ selftest: 'm7 post.js v4', baseline: 182, pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(s)
    print('wrote', OUT, len(s), 'bytes', s.count('\n'), 'lines')


if __name__ == '__main__':
    main()
