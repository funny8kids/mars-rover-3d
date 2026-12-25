#!/usr/bin/env python3
"""Derive the Round 9 selftest (out/selftest.mjs) from the Round 8 baseline.

The R8 selftest (146 checks, smy2ic203/m11/out/selftest.mjs) is carried forward verbatim in
structure: every expected number the R9 work package changes is updated in place and a Round 9
section appends the convergence / weight-uniform / wet-glass assertions. Each replacement asserts
that the anchor occurs exactly once, so the script fails loudly if the baseline drifts.

Usage: python3 scripts/update_selftest_r9.py <r8_selftest.mjs> <out_selftest.mjs>
"""
import sys

src_path, dst_path = sys.argv[1], sys.argv[2]
s = open(src_path, encoding="utf-8").read()


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit("anchor occurred %d times:\n%s" % (n, old[:200]))
    s = s.replace(old, new)


# ── header ───────────────────────────────────────────────────────────────────────────────────────
rep(
    """// m11 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 8 post v2).
//
//   .scratch/node/bin/node .ultramath/smy2ic203/m11/scripts/selftest.mjs
//
// This is the Round 7 satelftest baseline (109 checks, pass 109 / fail 0 on the R7 file) carried
// forward to the Round 8 post v2: the expected numbers that the round-8 work package changes
// (anamorphic 0.60 -> 0.80, threshold 0.8 -> 0.55, CA 0.002 -> 0.0026) are updated in place, the
// original check names and structure are kept, and a Round 8 section appends the cross-starburst
// assertions (two vertical taps, > 2.2 linear gate, day weight 0, split-tone constants).""",
    """// m8 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 9 post v3).
//
//   .scratch/node/bin/node .ultramath/smy2mscs2/m8/out/selftest.mjs
//
// This is the Round 8 baseline (146 checks, pass 146 / fail 0 on the R8 v2 file) carried forward
// to the Round 9 post v3: the expected numbers the round-9 work package changes (anamorphic
// 0.80 -> 0.48, threshold 0.55 -> 0.95, blur sigma 0.0501 -> 0.0280, starburst 0.62 -> 0.42, CA
// cap 0.0026 -> 0.0020) are updated in place, the original check names and structure are kept, and
// a Round 9 section appends the convergence / weight-uniform / wet-glass assertions (uAnaW,
// uStarW, uRainLensW, 28 procedural drops = 12 sliding + 16 static, exactly one new tDiffuse tap,
// zero new passes, zero new render targets).""",
)

# ── 120-frame harness: ranges + rain-lens tracking ───────────────────────────────────────────────
rep(
    """  let minStar = Infinity, maxStar = -Infinity, minStarThr = Infinity, maxStarThr = -Infinity;
""",
    """  let minStar = Infinity, maxStar = -Infinity, minStarThr = Infinity, maxStarThr = -Infinity;
  let minRain = Infinity, maxRain = -Infinity;
""",
)
rep(
    """      uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value,
    };
""",
    """      uStarAmt: fu.uStarAmt.value, uStarThr: fu.uStarThr.value, uRainLens: fu.uRainLens.value,
    };
""",
)
rep(
    """    if (v.uAnaStrength < 0.07 || v.uAnaStrength > 0.8000001) problems.push(`frame ${i}: uAnaStrength out of range ${v.uAnaStrength}`);
    if (v.uCaAmount < 0 || v.uCaAmount > 0.0026001) problems.push(`frame ${i}: uCaAmount out of range ${v.uCaAmount}`);
    if (v.uCyberTone < 0.08 || v.uCyberTone > 1.0000001) problems.push(`frame ${i}: uCyberTone out of range ${v.uCyberTone}`);
    if (v.uScanAmt < 0 || v.uScanAmt > 0.0140001) problems.push(`frame ${i}: uScanAmt out of range ${v.uScanAmt}`);
    if (v.uAnaThreshold < 0.55 || v.uAnaThreshold > 2.5000001) problems.push(`frame ${i}: uAnaThreshold out of range ${v.uAnaThreshold}`);
    if (v.uStarAmt < 0 || v.uStarAmt > 0.6200001) problems.push(`frame ${i}: uStarAmt out of range ${v.uStarAmt}`);
    if (v.uStarThr < 2.2 || v.uStarThr > 4.7000001) problems.push(`frame ${i}: uStarThr out of range ${v.uStarThr}`);
""",
    """    if (v.uAnaStrength < 0.07 || v.uAnaStrength > 0.4800001) problems.push(`frame ${i}: uAnaStrength out of range ${v.uAnaStrength}`);
    if (v.uCaAmount < 0 || v.uCaAmount > 0.0020001) problems.push(`frame ${i}: uCaAmount out of range ${v.uCaAmount}`);
    if (v.uCyberTone < 0.08 || v.uCyberTone > 1.0000001) problems.push(`frame ${i}: uCyberTone out of range ${v.uCyberTone}`);
    if (v.uScanAmt < 0 || v.uScanAmt > 0.0140001) problems.push(`frame ${i}: uScanAmt out of range ${v.uScanAmt}`);
    if (v.uAnaThreshold < 0.95 || v.uAnaThreshold > 2.5000001) problems.push(`frame ${i}: uAnaThreshold out of range ${v.uAnaThreshold}`);
    if (v.uStarAmt < 0 || v.uStarAmt > 0.4200001) problems.push(`frame ${i}: uStarAmt out of range ${v.uStarAmt}`);
    if (v.uStarThr < 2.2 || v.uStarThr > 4.7000001) problems.push(`frame ${i}: uStarThr out of range ${v.uStarThr}`);
    if (v.uRainLens < 0 || v.uRainLens > 1.0000001) problems.push(`frame ${i}: uRainLens out of range ${v.uRainLens}`);
""",
)
rep(
    """    minStar = Math.min(minStar, v.uStarAmt); maxStar = Math.max(maxStar, v.uStarAmt);
    minStarThr = Math.min(minStarThr, v.uStarThr); maxStarThr = Math.max(maxStarThr, v.uStarThr);
    log.push([+night.toFixed(6), +storm.toFixed(6), +v.uAnaStrength.toFixed(9), +v.uCaAmount.toFixed(9), +v.uCyberTone.toFixed(9), +v.uScanAmt.toFixed(9), +v.uAnaThreshold.toFixed(9), +v.uStarAmt.toFixed(9), +v.uStarThr.toFixed(9)]);
  }
  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr };
""",
    """    minStar = Math.min(minStar, v.uStarAmt); maxStar = Math.max(maxStar, v.uStarAmt);
    minStarThr = Math.min(minStarThr, v.uStarThr); maxStarThr = Math.max(maxStarThr, v.uStarThr);
    minRain = Math.min(minRain, v.uRainLens); maxRain = Math.max(maxRain, v.uRainLens);
    log.push([+night.toFixed(6), +storm.toFixed(6), +v.uAnaStrength.toFixed(9), +v.uCaAmount.toFixed(9), +v.uCyberTone.toFixed(9), +v.uScanAmt.toFixed(9), +v.uAnaThreshold.toFixed(9), +v.uStarAmt.toFixed(9), +v.uStarThr.toFixed(9), +v.uRainLens.toFixed(9)]);
  }
  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr, minRain, maxRain };
""",
)

# ── 1. pure look curves ──────────────────────────────────────────────────────────────────────────
rep(
    """  check('curve anamorphic night (1,0) = 0.80 (R7: 0.60)', approx(c.cyberAnamorphicStrength(1, 0), 0.80));
  check('curve anamorphic night (0.8,0) = 0.58', approx(c.cyberAnamorphicStrength(0.8, 0), 0.58));
  check('curve anamorphic storm damp (1,1) = 0.56', approx(c.cyberAnamorphicStrength(1, 1), 0.56));
  check('curve anamorphic NaN safe = 0.10', approx(c.cyberAnamorphicStrength(NaN, undefined), 0.10));
  check('curve CA day (0) = 0', approx(c.cyberChromaticAmount(0), 0));
  check('curve CA night (1) = 0.0026 (R7: 0.002)', approx(c.cyberChromaticAmount(1), 0.0026));
  let caNightMin = Infinity, caNightMax = -Infinity;
  for (let n = 0.6; n <= 1.0001; n += 0.05) {
    const v = c.cyberChromaticAmount(n);
    caNightMin = Math.min(caNightMin, v); caNightMax = Math.max(caNightMax, v);
  }
  check('curve CA night band inside [0.0008, 0.0026]', caNightMin >= 0.0008 - 1e-12 && caNightMax <= 0.0026 + 1e-12, `${caNightMin.toFixed(6)}..${caNightMax.toFixed(6)}`);
""",
    """  check('curve anamorphic night (1,0) = 0.48 (R9; R8: 0.80)', approx(c.cyberAnamorphicStrength(1, 0), 0.48));
  check('curve anamorphic night (0.8,0) = 0.3752', approx(c.cyberAnamorphicStrength(0.8, 0), 0.3752));
  check('curve anamorphic storm damp (1,1) = 0.336', approx(c.cyberAnamorphicStrength(1, 1), 0.336));
  check('curve anamorphic NaN safe = 0.10', approx(c.cyberAnamorphicStrength(NaN, undefined), 0.10));
  check('curve CA day (0) = 0', approx(c.cyberChromaticAmount(0), 0));
  check('curve CA night (1) = 0.0020 (R9; R8: 0.0026)', approx(c.cyberChromaticAmount(1), 0.0020));
  let caNightMin = Infinity, caNightMax = -Infinity;
  for (let n = 0.6; n <= 1.0001; n += 0.05) {
    const v = c.cyberChromaticAmount(n);
    caNightMin = Math.min(caNightMin, v); caNightMax = Math.max(caNightMax, v);
  }
  check('curve CA night band inside [0.0008, 0.0020]', caNightMin >= 0.0008 - 1e-12 && caNightMax <= 0.0020 + 1e-12, `${caNightMin.toFixed(6)}..${caNightMax.toFixed(6)}`);
""",
)
rep(
    """  check('curve threshold night = 0.55 (R7: 0.8)', approx(c.cyberAnaThreshold(1, 0), 0.55));
""",
    """  check('curve threshold night = 0.95 (R9; R8: 0.55)', approx(c.cyberAnaThreshold(1, 0), 0.95));
""",
)

# ── 2. construction ──────────────────────────────────────────────────────────────────────────────
rep(
    """  check('initial uAnaGate = 1', fu.uAnaGate.value === 1);
""",
    """  check('initial uAnaGate = 1', fu.uAnaGate.value === 1);
  check('R9 new uAnaW default = 1', !!fu.uAnaW && fu.uAnaW.value === 1);
  check('R9 new uStarW default = 1', !!fu.uStarW && fu.uStarW.value === 1);
  check('R9 new uRainLensW default = 1', !!fu.uRainLensW && fu.uRainLensW.value === 1);
  check('R9 derived uRainLens day-initial = 0', !!fu.uRainLens && fu.uRainLens.value === 0);
""",
)
rep(
    """  check('FINAL consumes uCyberAna override', frag.includes('uCyberAna > 0.0001 ? uCyberAna : uAnaStrength'));
""",
    """  check('FINAL consumes uCyberAna override', frag.includes('(uCyberAna > 0.0001 ? uCyberAna : anaAuto) * uAnaGate'));
""",
)

# ── 3. 120 frames ────────────────────────────────────────────────────────────────────────────────
rep(
    """check('120 frames: derived values cover day→night→day', run1.minAna <= 0.10 + 1e-9 && run1.maxAna >= 0.75, `ana ${run1.minAna.toFixed(4)}..${run1.maxAna.toFixed(4)}; CA ${run1.minCA.toFixed(6)}..${run1.maxCA.toFixed(6)}`);
""",
    """check('120 frames: derived values cover day→night→day', run1.minAna <= 0.10 + 1e-9 && run1.maxAna >= 0.47, `ana ${run1.minAna.toFixed(4)}..${run1.maxAna.toFixed(4)}; CA ${run1.minCA.toFixed(6)}..${run1.maxCA.toFixed(6)}`);
""",
)
rep(
    """  check('night sync: uCaAmount=0.0026, uCyberTone=1, uScanAmt=0.014, uAnaStrength=0.8, uAnaThreshold=0.55 (R8 values)',
    approx(fu.uCaAmount.value, 0.0026) && approx(fu.uCyberTone.value, 1) && approx(fu.uScanAmt.value, 0.014) && approx(fu.uAnaStrength.value, 0.8) && approx(fu.uAnaThreshold.value, 0.55),
    `${fu.uCaAmount.value},${fu.uCyberTone.value},${fu.uScanAmt.value},${fu.uAnaStrength.value},${fu.uAnaThreshold.value}`);
""",
    """  check('night sync: uCaAmount=0.0020, uCyberTone=1, uScanAmt=0.014, uAnaStrength=0.48, uAnaThreshold=0.95 (R9 values)',
    approx(fu.uCaAmount.value, 0.0020) && approx(fu.uCyberTone.value, 1) && approx(fu.uScanAmt.value, 0.014) && approx(fu.uAnaStrength.value, 0.48) && approx(fu.uAnaThreshold.value, 0.95),
    `${fu.uCaAmount.value},${fu.uCyberTone.value},${fu.uScanAmt.value},${fu.uAnaStrength.value},${fu.uAnaThreshold.value}`);
""",
)
rep(
    """  check('anamorphic disabled => uAnaGate = 0', fu.uAnaGate.value === 0 && fu.uAnaStrength.value === 0.8);
""",
    """  check('anamorphic disabled => uAnaGate = 0', fu.uAnaGate.value === 0 && fu.uAnaStrength.value === 0.48);
""",
)

# ── 6. R8 additions section → R9 numbers ─────────────────────────────────────────────────────────
rep(
    """// ── 6. Round 8 additions: cross starburst + stronger split-tone + CA cap ─────────────────────────
""",
    """// ── 6. Round 8 additions carried into R9: cross starburst + split-tone + CA cap ─────────────────
""",
)
rep(
    """  check('R8 curve starburst night (1,0) = 0.62', approx(c.cyberStarburstAmount(1, 0), 0.62));
  check('R8 curve starburst (0.8,0) = 0.59', approx(c.cyberStarburstAmount(0.8, 0), 0.62 * 0.9514074074, 1e-6), String(c.cyberStarburstAmount(0.8, 0)));
  check('R8 curve starburst storm damp (1,1) = 0.372', approx(c.cyberStarburstAmount(1, 1), 0.372));
""",
    """  check('R9 curve starburst night (1,0) = 0.42 (R8: 0.62)', approx(c.cyberStarburstAmount(1, 0), 0.42));
  check('R9 curve starburst (0.8,0) = 0.3996', approx(c.cyberStarburstAmount(0.8, 0), 0.42 * 0.9514074074, 1e-6), String(c.cyberStarburstAmount(0.8, 0)));
  check('R9 curve starburst storm damp (1,1) = 0.252', approx(c.cyberStarburstAmount(1, 1), 0.252));
""",
)
rep(
    """  check('R8 anamorphic night band 0.6–1.0 inside [0.40, 0.80]', anMin >= 0.40 - 1e-9 && anMax <= 0.80 + 1e-9, `${anMin.toFixed(4)}..${anMax.toFixed(4)}`);
  check('R8 threshold night band reaches 0.55 at n=1', approx(c.cyberAnaThreshold(1, 0), 0.55));
""",
    """  check('R9 anamorphic night band 0.6–1.0 inside [0.28, 0.48]', anMin >= 0.28 - 1e-9 && anMax <= 0.48 + 1e-9, `${anMin.toFixed(4)}..${anMax.toFixed(4)}`);
  check('R9 threshold night band reaches 0.95 at n=1', approx(c.cyberAnaThreshold(1, 0), 0.95));
""",
)
rep(
    """  check('R8 starburst consumes uCyberStar override (0 auto / >0 pin / <0 off)',
    frag.includes('uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt)'));
""",
    """  check('R8 starburst consumes uCyberStar override (0 auto / >0 pin / <0 off)',
    frag.includes('uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt * uStarW)'));
""",
)
rep(
    """  check('R8 FINAL total tDiffuse taps = 6 (R7 had 4: centre, 2 CA, 1 god-ray; +2 starburst)',
    (frag.match(/texture2D\\(tDiffuse/g) || []).length === 6, String((frag.match(/texture2D\\(tDiffuse/g) || []).length));
""",
    """  check('R9 FINAL total tDiffuse taps = 7 (R8 had 6: centre, 2 CA, 1 god-ray, 2 starburst; +1 lens rain = <= 3 new)',
    (frag.match(/texture2D\\(tDiffuse/g) || []).length === 7, String((frag.match(/texture2D\\(tDiffuse/g) || []).length));
""",
)
rep(
    """  check('120 frames: starburst amount covers 0..0.62', run1.minStar === 0 && run1.maxStar >= 0.61, `${run1.minStar}..${run1.maxStar.toFixed(4)}`);
""",
    """  check('120 frames: starburst amount covers 0..0.42', run1.minStar === 0 && run1.maxStar >= 0.41, `${run1.minStar}..${run1.maxStar.toFixed(4)}`);
""",
)
rep(
    """  check('R8 night sync: uStarAmt=0.62, uStarThr=2.2', approx(fu.uStarAmt.value, 0.62) && approx(fu.uStarThr.value, 2.2), `${fu.uStarAmt.value},${fu.uStarThr.value}`);
""",
    """  check('R9 night sync: uStarAmt=0.42, uStarThr=2.2', approx(fu.uStarAmt.value, 0.42) && approx(fu.uStarThr.value, 2.2), `${fu.uStarAmt.value},${fu.uStarThr.value}`);
""",
)

# ── 7. Round 9 additions: appended before the summary ────────────────────────────────────────────
R9 = r"""
// ── 7. Round 9: anamorphic convergence, weight uniforms, wet-glass lens rain ────────────────────
{
  const c = mod;
  // blur sigma: sigma = 2 * sqrt(sum(step^2)); R8 0.0501 -> R9 ~0.0280 of the frame width
  check('R9 ANA_BLUR_SIGMA export ~0.0280 (in 0.026..0.030)', c.ANA_BLUR_SIGMA >= 0.026 && c.ANA_BLUR_SIGMA <= 0.030, String(c.ANA_BLUR_SIGMA));
  check('R9 ANA_BLUR_SIGMA < R8 0.0501 * 0.60', c.ANA_BLUR_SIGMA <= 0.0501 * 0.60 + 1e-9, String(c.ANA_BLUR_SIGMA));

  // rain-lens inventory + curve
  check('R9 RAIN_LENS export: 6x2 sliding + 8x2 static = 28 drops in 18..30',
    c.RAIN_LENS && c.RAIN_LENS.slideCols === 6 && c.RAIN_LENS.slideRows === 2 &&
    c.RAIN_LENS.staticCols === 8 && c.RAIN_LENS.staticRows === 2 &&
    c.RAIN_LENS.sliding === 12 && c.RAIN_LENS.still === 16 && c.RAIN_LENS.total === 28 &&
    c.RAIN_LENS.total >= 18 && c.RAIN_LENS.total <= 30, JSON.stringify(c.RAIN_LENS));
  check('R9 curve rain lens day (0,0) = 0', c.cyberRainLensAmount(0, 0) === 0);
  check('R9 curve rain lens daytime storm (0,1) = 0 (no rain by day)', c.cyberRainLensAmount(0, 1) === 0);
  check('R9 curve rain lens clear night (1,0) = 0.55', approx(c.cyberRainLensAmount(1, 0), 0.55));
  check('R9 curve rain lens storm night (1,1) = 1.0', approx(c.cyberRainLensAmount(1, 1), 1.0));
  check('R9 curve rain lens NaN safe = 0', c.cyberRainLensAmount(NaN, undefined) === 0);
  let rainyMin = Infinity, rainyMax = -Infinity;
  for (let n = 0.12; n <= 1.0001; n += 0.04) { const v = c.cyberRainLensAmount(n, 0); rainyMin = Math.min(rainyMin, v); rainyMax = Math.max(rainyMax, v); }
  check('R9 curve rain lens clear-night ramp is monotone 0..0.55', rainyMin === 0 && approx(rainyMax, 0.55, 1e-9), `${rainyMin.toFixed(4)}..${rainyMax.toFixed(4)}`);

  // derived uRainLens through the real sync hook
  fu.uNight.value = 1; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 clear-night sync: uRainLens = 0.55', approx(fu.uRainLens.value, 0.55), String(fu.uRainLens.value));
  fu.uNight.value = 1; fu.uStorm.value = 1;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 storm-night sync: uRainLens = 1.0', approx(fu.uRainLens.value, 1.0), String(fu.uRainLens.value));
  fu.uNight.value = 0; fu.uStorm.value = 1;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 day-storm sync: uRainLens = 0 (day stays dry)', fu.uRainLens.value === 0, String(fu.uRainLens.value));
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 120 frames: uRainLens covers 0..>=0.50', run1.minRain === 0 && run1.maxRain >= 0.50 && run1.maxRain <= 1.0, `${run1.minRain}..${run1.maxRain.toFixed(4)}`);

  // weight uniforms: defaults are 1, survive sync, heal only NaN / negative
  fu.uNight.value = 1; fu.uStorm.value = 0;
  fu.uAnaW.value = 0.5; fu.uStarW.value = 0.25; fu.uRainLensW.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 tuner weights survive sync untouched (0.5 / 0.25 / 0)',
    fu.uAnaW.value === 0.5 && fu.uStarW.value === 0.25 && fu.uRainLensW.value === 0,
    `${fu.uAnaW.value},${fu.uStarW.value},${fu.uRainLensW.value}`);
  check('R9 uRainLensW=0 leaves uRainLens at 0.55 (shader clamp => rainAmt 0)', approx(fu.uRainLens.value, 0.55));
  fu.uAnaW.value = NaN; fu.uStarW.value = NaN; fu.uRainLensW.value = undefined;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 NaN weight uniforms heal to 1', fu.uAnaW.value === 1 && fu.uStarW.value === 1 && fu.uRainLensW.value === 1,
    `${fu.uAnaW.value},${fu.uStarW.value},${fu.uRainLensW.value}`);
  fu.uAnaW.value = -2; fu.uStarW.value = -0.5; fu.uRainLensW.value = -1;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R9 negative weight uniforms heal to 0', fu.uAnaW.value === 0 && fu.uStarW.value === 0 && fu.uRainLensW.value === 0,
    `${fu.uAnaW.value},${fu.uStarW.value},${fu.uRainLensW.value}`);
  fu.uAnaW.value = 1; fu.uStarW.value = 1; fu.uRainLensW.value = 1;
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });

  const frag = post.final.material.fragmentShader;
  check('R9 uAnaW multiplies the automatic weight only (uCyberAna pin still wins)',
    frag.includes('float anaAuto = uAnaStrength * uAnaW;') &&
    frag.includes('float ana = (uCyberAna > 0.0001 ? uCyberAna : anaAuto) * uAnaGate;'));
  check('R9 uStarW multiplies the automatic starburst weight only',
    frag.includes('(uCyberStar > 0.0001 ? uCyberStar : uStarAmt * uStarW)'));
  check('R9 FINAL declares uAnaW, uStarW, uRainLens, uRainLensW',
    frag.includes('uniform float uAnaW, uStarW, uRainLens, uRainLensW;'));

  // wet-glass rain block: procedural, one extra tap, gated off in daylight and at uRainLensW = 0
  const rb = frag.indexOf('// R9-RAIN-BEGIN');
  const re = frag.indexOf('// R9-RAIN-END');
  const rainBlock = rb >= 0 && re > rb ? frag.slice(rb, re) : '';
  check('R9 FINAL has the R9-RAIN block', rainBlock.length > 0, `${rainBlock.length} chars`);
  const rainTaps = (rainBlock.match(/texture2D\s*\(/g) || []).length;
  check('R9 rain block adds exactly 1 texture2D tap (<= 3 new samples)', rainTaps === 1, String(rainTaps));
  check('R9 the new tap reads tDiffuse', (rainBlock.match(/texture2D\(tDiffuse/g) || []).length === 1);
  check('R9 rain block is entered only when rainAmt > 0.001 (day / uRainLensW=0 pay nothing)',
    rainBlock.includes('float rainAmt = uRainLens * clamp(uRainLensW, 0.0, 2.0);') &&
    rainBlock.includes('if(rainAmt > 0.001){'));
  check('R9 the extra tap is guarded by the bead mask (only wet pixels sample)',
    rainBlock.includes('if(rMask > 0.002){'));
  check('R9 rain block calls rainLayer twice: sliding 6x2 + static 8x2',
    rainBlock.includes('rainLayer(rp, vec2(asp / 6.0, 0.5), 3.7, 1.0, rpx)') &&
    rainBlock.includes('rainLayer(rp, vec2(asp / 8.0, 0.5), 9.3, 0.0, rpx)'));
  check('R9 rain block mixes the refracted sample + restrained cool glint',
    rainBlock.includes('col = mix(col, rCol, clamp(rMask * rainAmt * 0.80, 0.0, 0.72));') &&
    rainBlock.includes('col += vec3(0.60, 0.78, 1.00) * ((rSlide.w + rStill.w) * rainAmt * 0.085);'));
  const rlb = frag.indexOf('// R9-RAIN-LIB-BEGIN');
  const rle = frag.indexOf('// R9-RAIN-LIB-END');
  const rainLib = rlb >= 0 && rle > rlb ? frag.slice(rlb, rle) : '';
  check('R9 rainLayer helper is procedural (zero texture2D taps)', rainLib.length > 0 && (rainLib.match(/texture2D/g) || []).length === 0, `${rainLib.length} chars`);
  check('R9 rainLayer uses hashed cells + uTime sliding (deterministic, no Math.random)',
    rainLib.includes('vec4 rainLayer(vec2 p, vec2 cellDim, float seed, float uSlide, float px){') &&
    rainLib.includes('float fall = fract(uTime * speed + h1 * 7.13 + h2 * 3.7);') &&
    rainLib.includes('trailLen = (0.10 + 0.14 * h3) * cellDim.y;'));
  check('R9 rainLayer has the wet trail + rim/caustic glint terms',
    rainLib.includes('trail = step(0.0, dy) * tm * fade * (1.0 - body);') &&
    rainLib.includes('float ring = body * smoothstep(0.42, 0.92, q);') &&
    rainLib.includes('float cau = body * (1.0 - smoothstep(-0.85, 0.15, dy / max(r, 0.00001)));'));
  check('R9 rain block sits before grading/streak/star (refracted pixel gets the night grade)',
    rb > frag.indexOf('if(caTot > 0.000001){') && rb < frag.indexOf('// god rays:'));

  // pure checks that the blur step constants really moved
  const stepSum = (2 / 960) ** 2 + (5 / 960) ** 2 + (12.3 / 960) ** 2 + (0.8 / 960) ** 2;
  check('R9 blur sigma identity 2*sqrt(sum(step^2)) = 0.0280', approx(2 * Math.sqrt(stepSum), c.ANA_BLUR_SIGMA, 1e-12), (2 * Math.sqrt(stepSum)).toFixed(6));
}
"""

rep(
    """// ── summary ─────────────────────────────────────────────────────────────────────────────────────
""",
    R9 + """
// ── summary ─────────────────────────────────────────────────────────────────────────────────────
""",
)
rep(
    """console.log(JSON.stringify({ selftest: 'm11 post.js v2', pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));
""",
    """console.log(JSON.stringify({ selftest: 'm8 post.js v3', baseline: 146, pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));
""",
)

open(dst_path, "w", encoding="utf-8").write(s)
print("wrote", dst_path, len(s), "bytes")
