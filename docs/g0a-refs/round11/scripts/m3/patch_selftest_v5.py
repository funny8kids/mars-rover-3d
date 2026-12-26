#!/usr/bin/env python3
"""Patch m7's R10 post v4 selftest (copied to out/selftest.mjs) into the R11 post v5 selftest.

All edits are exact-anchor replacements; the script asserts each anchor occurs once.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DST = os.path.join(ROOT, 'out', 'selftest.mjs')


def sub_once(t, old, new, label):
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'anchor {label!r} occurs {n} times')
    return t.replace(old, new, 1)


def main():
    t = open(DST, encoding='utf-8').read()

    # ── header ──────────────────────────────────────────────────────────────────────────────────
    old_hdr = '''// m7 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 10 post v4).
//
//   .scratch/node/bin/node .ultramath/smy30sq63/m7/out/selftest.mjs
//
// This is the Round 9 post v3 selftest (182 checks, pass 182 / fail 0 on the R9 v3 file) carried
// forward to the Round 10 post v4: every R9 number (anamorphic 0.48 / threshold 0.95 / blur sigma
// 0.0280 / starburst 0.42 / CA 0.0020 / 28 drops / 7 tDiffuse taps / 7 passes / bloom untouched) is
// kept, the shader-text anchors that moved with the v4 tone closure and rain-layer evolution are
// updated in place, and a Round 10 section appends the white-balance, split-tone closure, toe lift,
// lightning glare and rain-v2 assertions plus a JS numeric mirror of the R10 cyber block.
'''
    new_hdr = '''// m3 selftest — Node-side construction + 120-frame uniform-update run for out/post.js (Round 11 post v5).
//
//   .scratch/node/bin/node .ultramath/smy3piz6g/m3/out/selftest.mjs
//
// This is m7's Round 10 post v4 selftest (240 checks, pass 240 / fail 0 on the R10 v4 file) carried
// forward to the Round 11 post v5: every R10 assertion is kept (all 41 R10 uniforms, the R7/R8/R9/R10
// shader anchors, the 120-frame uniform walk, determinism, setSize, the R10 cyber numeric mirror),
// and a Round 11 section appends the night top-band roll-off: exports, curve, derived uniform, two
// tuners, shader block anchors, 0 new texture taps, and a JS numeric mirror of the R11 block
// (zero change when the gate is 0 -> day/dusk bit-exact; monotone top-band roll-off; highlight
// shoulder; corner vignette; pedestal; maxRoll clamp).
'''
    t = sub_once(t, old_hdr, new_hdr, 'header')

    # ── 44-key uniform block + R10 41-uniform default table ────────────────────────────────────
    old_u = "  check('R10 FINAL uniform block = 41 keys (35 R9 + 6 R10)', Object.keys(fu).length === 41, String(Object.keys(fu).length));\n"
    new_u = '''  check('R11 FINAL uniform block = 44 keys (41 R10 + 3 R11: uTopAmt/uTopW/uTopHiW)', Object.keys(fu).length === 44, String(Object.keys(fu).length));
  // R11 contract superset: the R10 41-key surface is preserved with identical names/types/defaults.
  {
    const R10_DEFAULTS = {
      tDiffuse: null, uTime: 0, uSunUV: [0.5, 0.5], uGodRay: 0, uCA: 0, uGrain: 0.03, uVignette: 0.5,
      uDirt: 0, uDirtTex: 'tex', uFlash: 0, uHeat: 0, uHotspot: [0.5, 0.5], uFlashCol: [1, 0.5, 0.2],
      uStorm: 0, uGrade: 1, uNight: 0, uRes: [1, 1], uExposure: 1, tStreak: 'tex',
      uCyberCA: 0, uCyberAna: 0, uCaAmount: 0, uAnaStrength: 0.1, uCyberTone: 0.12, uScanAmt: 0,
      uAnaThreshold: 2.0, uAnaGate: 1,
      uStarAmt: 0, uStarThr: 3.6, uStarStep: 0.0075, uCyberStar: 0,
      uAnaW: 1, uStarW: 1, uRainLens: 0, uRainLensW: 1,
      uWarmAmt: 0, uWarmW: 1, uToneW: 1, uToeW: 1, uLightning: 0, uLightW: 1,
    };
    const names = Object.keys(R10_DEFAULTS);
    const bad = [];
    for (const k of names) {
      const u = fu[k];
      if (!u) { bad.push(k + ':missing'); continue; }
      const exp = R10_DEFAULTS[k], v = u.value;
      if (exp === null) { if (v !== null) bad.push(k + ':value'); continue; }
      if (exp === 'tex') { if (!(v && v.isTexture === true)) bad.push(k + ':notTexture'); continue; }
      if (Array.isArray(exp)) {
        const got = v && (v.isVector2 || v.isColor) ? [v.x, v.y, ...(v.isColor ? [v.z] : [])] : null;
        if (!got || exp.some((e, i) => !approx(got[i], e, 1e-12))) bad.push(k + ':vec');
      } else if (v !== exp) bad.push(k + ':' + String(v));
    }
    check('R11 superset: all R10 41 uniforms exist with identical defaults (names/types/values)',
      names.length === 41 && bad.length === 0, bad.slice(0, 6).join(',') || '41/41');
  }
'''
    t = sub_once(t, old_u, new_u, 'uniform 44')

    # ── runFrames: track uTopAmt ───────────────────────────────────────────────────────────────
    old = "  let minWarm = Infinity, maxWarm = -Infinity, minLight = Infinity, maxLight = -Infinity;\n"
    new = old + "  let minTop = Infinity, maxTop = -Infinity;\n"
    t = sub_once(t, old, new, 'runFrames decl')
    old = "      uWarmAmt: fu.uWarmAmt.value, uLightning: fu.uLightning.value,\n"
    new = "      uWarmAmt: fu.uWarmAmt.value, uLightning: fu.uLightning.value, uTopAmt: fu.uTopAmt.value,\n"
    t = sub_once(t, old, new, 'runFrames v')
    old = "    if (v.uLightning < 0 || v.uLightning > 1.0000001) problems.push(`frame ${i}: uLightning out of range ${v.uLightning}`);\n"
    new = old + "    if (v.uTopAmt < 0 || v.uTopAmt > 0.6000001) problems.push(`frame ${i}: uTopAmt out of range ${v.uTopAmt}`);\n"
    t = sub_once(t, old, new, 'runFrames range')
    old = "    minLight = Math.min(minLight, v.uLightning); maxLight = Math.max(maxLight, v.uLightning);\n"
    new = old + "    minTop = Math.min(minTop, v.uTopAmt); maxTop = Math.max(maxTop, v.uTopAmt);\n"
    t = sub_once(t, old, new, 'runFrames minmax')
    old = "+v.uRainLens.toFixed(9), +v.uWarmAmt.toFixed(9)]);\n"
    new = "+v.uRainLens.toFixed(9), +v.uWarmAmt.toFixed(9), +v.uTopAmt.toFixed(6)]);\n"
    t = sub_once(t, old, new, 'runFrames log')
    old = "  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr, minRain, maxRain, minWarm, maxWarm, minLight, maxLight };\n"
    new = "  return { log, problems, baseKeys, basePasses, minAna, maxAna, minCA, maxCA, minStar, maxStar, minStarThr, maxStarThr, minRain, maxRain, minWarm, maxWarm, minLight, maxLight, minTop, maxTop };\n"
    t = sub_once(t, old, new, 'runFrames return')

    # ── R11 section 9 appended before the summary ──────────────────────────────────────────────
    old_sum = "// ── summary ─────────────────────────────────────────────────────────────────────────────────────\n"
    sec9 = r'''// ── 9. Round 11: night top-band roll-off ────────────────────────────────────────────────────────
{
  const c = mod;
  // exports superset
  check('R11 export cyberTopRolloffAmount', typeof c.cyberTopRolloffAmount === 'function');
  check('R11 export TOP_ROLLOFF frozen with shape constants',
    !!c.TOP_ROLLOFF && Object.isFrozen(c.TOP_ROLLOFF) &&
    c.TOP_ROLLOFF.y0 === 0.50 && c.TOP_ROLLOFF.y1 === 0.98 && c.TOP_ROLLOFF.corner === 0.22 &&
    c.TOP_ROLLOFF.cornerX === 1.10 && c.TOP_ROLLOFF.cornerY === 0.38 &&
    c.TOP_ROLLOFF.cornerR0 === 0.56 && c.TOP_ROLLOFF.cornerR1 === 0.92 &&
    c.TOP_ROLLOFF.shoulderLo === 0.35 && c.TOP_ROLLOFF.shoulderHi === 1.30 && c.TOP_ROLLOFF.shoulderKeep === 0.85 &&
    c.TOP_ROLLOFF.base === 0.60 && c.TOP_ROLLOFF.maxRoll === 0.90 && c.TOP_ROLLOFF.maxW === 2.5 && c.TOP_ROLLOFF.maxHiW === 2.0,
    JSON.stringify(c.TOP_ROLLOFF));
  check('R11 TOP_ROLLOFF.pedestal = 1.5x the R10 toe floor (palette coherence), frozen',
    Object.isFrozen(c.TOP_ROLLOFF.pedestal) &&
    approx(c.TOP_ROLLOFF.pedestal[0], c.TONE_CLOSURE.toeFloor[0] * 1.5) &&
    approx(c.TOP_ROLLOFF.pedestal[1], c.TONE_CLOSURE.toeFloor[1] * 1.5) &&
    approx(c.TOP_ROLLOFF.pedestal[2], c.TONE_CLOSURE.toeFloor[2] * 1.5),
    c.TOP_ROLLOFF.pedestal.map((v) => v.toFixed(4)).join(','));

  // curve: exactly 0 by day and dusk, 0 in a storm, 0.60 at clear night, monotone, NaN safe
  check('R11 curve top rolloff day (0,0) = 0', c.cyberTopRolloffAmount(0, 0) === 0);
  check('R11 curve top rolloff day-storm (0,1) = 0', c.cyberTopRolloffAmount(0, 1) === 0);
  check('R11 curve top rolloff clear night (1,0) = 0.60', approx(c.cyberTopRolloffAmount(1, 0), 0.60));
  check('R11 curve top rolloff storm night (1,1) = 0', c.cyberTopRolloffAmount(1, 1) === 0);
  check('R11 curve top rolloff storm 0.943 = 0 (real storm shot value)', c.cyberTopRolloffAmount(1, 0.943) === 0);
  check('R11 curve top rolloff storm 0.5 = 0.30 (half-damped)', approx(c.cyberTopRolloffAmount(1, 0.5), 0.30));
  check('R11 curve top rolloff NaN safe = 0', c.cyberTopRolloffAmount(NaN, undefined) === 0);
  let tMin = Infinity, tMax = -Infinity, tMono = true, prevT = -1;
  for (let n = 0; n <= 1.0001; n += 0.05) {
    const v = c.cyberTopRolloffAmount(n, 0);
    tMin = Math.min(tMin, v); tMax = Math.max(tMax, v);
    if (v < prevT - 1e-12) tMono = false;
    prevT = v;
  }
  check('R11 curve top rolloff clear-night ramp monotone 0..0.60', tMin === 0 && approx(tMax, 0.60, 1e-9) && tMono, `${tMin.toFixed(4)}..${tMax.toFixed(4)}`);
  check('R11 curve top rolloff gate is 0 for every night < 0.30 (dusk nightF=0 exact)', c.cyberTopRolloffAmount(0.05, 0) === 0 && c.cyberTopRolloffAmount(0.299, 0) === 0);

  // derived uniform through the real sync hook
  fu.uNight.value = 1; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 clear-night sync: uTopAmt = 0.60', approx(fu.uTopAmt.value, 0.60), String(fu.uTopAmt.value));
  fu.uNight.value = 1; fu.uStorm.value = 0.5;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 half-storm sync: uTopAmt = 0.30', approx(fu.uTopAmt.value, 0.30, 1e-9), String(fu.uTopAmt.value));
  fu.uNight.value = 1; fu.uStorm.value = 0.943;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 storm-night sync (0.943): uTopAmt = 0', fu.uTopAmt.value === 0, String(fu.uTopAmt.value));
  fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 day sync: uTopAmt = 0', fu.uTopAmt.value === 0, String(fu.uTopAmt.value));
  fu.uNight.value = NaN; fu.uStorm.value = NaN;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 NaN night/storm: uTopAmt = 0', fu.uTopAmt.value === 0, String(fu.uTopAmt.value));

  // tuners: survive sync untouched, heal only NaN / negative (same rule as R9/R10 tuners)
  fu.uNight.value = 1; fu.uStorm.value = 0;
  fu.uTopW.value = 0.5; fu.uTopHiW.value = 1.5;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 tuners survive sync untouched (uTopW 0.5 / uTopHiW 1.5)', fu.uTopW.value === 0.5 && fu.uTopHiW.value === 1.5, `${fu.uTopW.value},${fu.uTopHiW.value}`);
  fu.uTopW.value = NaN; fu.uTopHiW.value = undefined;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 NaN tuners heal to 1', fu.uTopW.value === 1 && fu.uTopHiW.value === 1, `${fu.uTopW.value},${fu.uTopHiW.value}`);
  fu.uTopW.value = -2; fu.uTopHiW.value = -0.5;
  post.final.render(r1, { texture: {} }, { texture: {} });
  check('R11 negative tuners heal to 0', fu.uTopW.value === 0 && fu.uTopHiW.value === 0, `${fu.uTopW.value},${fu.uTopHiW.value}`);
  fu.uTopW.value = 1; fu.uTopHiW.value = 1; fu.uNight.value = 0; fu.uStorm.value = 0;
  post.final.render(r1, { texture: {} }, { texture: {} });

  check('120 frames: uTopAmt covers 0 .. 0.60 and stays inside range', run1.minTop === 0 && approx(run1.maxTop, 0.60, 1e-9), `${run1.minTop}..${run1.maxTop.toFixed(4)}`);

  // uniform block + shader block anchors
  check('R11 new uTopAmt default = 0', !!fu.uTopAmt && fu.uTopAmt.value === 0);
  check('R11 new uTopW default = 1', !!fu.uTopW && fu.uTopW.value === 1);
  check('R11 new uTopHiW default = 1', !!fu.uTopHiW && fu.uTopHiW.value === 1);
  const frag = post.final.material.fragmentShader;
  check('R11 FINAL declares the three new uniforms', frag.includes('uniform float uTopAmt, uTopW, uTopHiW;'));
  const tb = frag.indexOf('// R11-TOP-BEGIN');
  const te = frag.indexOf('// R11-TOP-END');
  const topBlock = tb >= 0 && te > tb ? frag.slice(tb, te) : '';
  check('R11 FINAL has the R11-TOP block', topBlock.length > 0, `${topBlock.length} chars`);
  check('R11 top block adds ZERO texture taps; FINAL stays at 11 texture2D calls',
    (topBlock.match(/texture2D\s*\(/g) || []).length === 0 && (frag.match(/texture2D\s*\(/g) || []).length === 11,
    `block=${(topBlock.match(/texture2D\s*\(/g) || []).length} total=${(frag.match(/texture2D\s*\(/g) || []).length}`);
  check('R11 top block is gated on topAmt > 0.0001 (day/dusk and uTopW=0 skip it entirely)', topBlock.includes('if (topAmt > 0.0001){'));
  check('R11 top block consumes uTopAmt * clamp(uTopW, 0..2.5) and clamps uTopHiW 0..2',
    topBlock.includes('float topAmt = uTopAmt * clamp(uTopW, 0.0, 2.5);') &&
    topBlock.includes('clamp(uTopHiW, 0.0, 2.0)'));
  check('R11 top block mirrors TOP_ROLLOFF constants verbatim (vertical ramp 0.50..0.98)',
    topBlock.includes('float topV = smoothstep(0.50, 0.98, uv.y);'));
  check('R11 top block mirrors the top-corner vignette (+22%, ellipse 1.10 / 0.38 / 0.56..0.92)',
    topBlock.includes('vec2 topC2 = vec2((uv.x - 0.5) * 1.10, uv.y - 0.38);') &&
    topBlock.includes('float topCv = smoothstep(0.56, 0.92, length(topC2));') &&
    topBlock.includes('float topMask = topV * (1.0 + 0.22 * topCv);'));
  check('R11 top block mirrors the highlight shoulder (max channel 0.35..1.30, keep 85%)',
    topBlock.includes('float topPeak = max(col.r, max(col.g, col.b));') &&
    topBlock.includes('float topKeep = clamp(smoothstep(0.35, 1.30, topPeak) * clamp(uTopHiW, 0.0, 2.0), 0.0, 1.0);') &&
    topBlock.includes('(1.0 - 0.85 * topKeep)'));
  check('R11 top block mirrors the pedestal (0.0180, 0.0162, 0.0117) and maxRoll 0.90',
    topBlock.includes('clamp(topAmt * topMask, 0.0, 0.90)') &&
    topBlock.includes('vec3(0.0180, 0.0162, 0.0117) * topRoll'));
  check('R11 top block sits after the lightning block and before the vignette',
    tb > frag.indexOf('// R10-LIGHTNING-END') && te < frag.indexOf('// vignette - stronger for more cinematic feel'));
  check('R11 top block has no Math.random / time dependency (pure function of uv, col, uniforms)',
    !/Math\.random|uTime|Date\./.test(topBlock));

  // ── JS numeric mirror of the R11 top-band roll-off block (linear HDR synthetic pixels) ──
  const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  function topJs(col, uvx, uvy, o) {
    const T = c.TOP_ROLLOFF;
    const amt = (o.amt ?? 0) * Math.min(2.5, Math.max(0, o.topW ?? 1));
    if (amt <= 0.0001) return col.slice();
    const vy = ss(T.y0, T.y1, uvy);
    const dx = (uvx - 0.5) * T.cornerX, dy = uvy - T.cornerY;
    const cv = ss(T.cornerR0, T.cornerR1, Math.sqrt(dx * dx + dy * dy));
    const mask = vy * (1 + T.corner * cv);
    const peak = Math.max(col[0], col[1], col[2]);
    const keep = Math.min(1, Math.max(0, ss(T.shoulderLo, T.shoulderHi, peak) * Math.min(2, Math.max(0, o.hiW ?? 1))));
    const roll = Math.min(T.maxRoll, Math.max(0, amt * mask)) * (1 - T.shoulderKeep * keep);
    return col.map((v, i) => v * (1 - roll) + T.pedestal[i] * roll);
  }
  const NIGHT = { amt: c.cyberTopRolloffAmount(1, 0) };        // 0.60 clear night
  const DAY = { amt: c.cyberTopRolloffAmount(0, 0) };          // 0 day/dusk
  const DUSK = { amt: c.cyberTopRolloffAmount(0, 0) };
  const STORM = { amt: c.cyberTopRolloffAmount(1, 0.943) };    // 0 storm

  // (1) day, dusk, storm and uTopW=0 are exact identities (bit-identical R10 path)
  const px = [0.05, 0.08, 0.13];
  const eq = (a, b) => a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) === 0);
  check('R11 numeric: day (uTopAmt=0) is an exact identity', eq(topJs(px, 0.5, 0.98, DAY), px));
  check('R11 numeric: dusk (uTopAmt=0) is an exact identity', eq(topJs(px, 0.5, 0.98, DUSK), px));
  check('R11 numeric: storm (uTopAmt=0) is an exact identity', eq(topJs(px, 0.5, 0.98, STORM), px));
  check('R11 numeric: uTopW=0 at night is an exact identity (off switch)', eq(topJs(px, 0.5, 0.98, { ...NIGHT, topW: 0 }), px));

  // (2) vertical profile: untouched near the bottom, monotone darker toward the top edge
  const y0 = topJs(px, 0.5, 0.20, NIGHT), y5 = topJs(px, 0.5, 0.55, NIGHT), y7 = topJs(px, 0.5, 0.72, NIGHT), y9 = topJs(px, 0.5, 0.96, NIGHT);
  const L = (v) => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  check('R11 numeric: bottom (uv.y 0.20) untouched; top third strictly darker, monotone to the top edge',
    eq(y0, px) && L(y5) > L(y7) && L(y7) > L(y9) && L(y9) < L(px) * 0.60,
    `${L(y0).toFixed(4)} > ${L(y5).toFixed(4)} > ${L(y7).toFixed(4)} > ${L(y9).toFixed(4)} (in ${L(px).toFixed(4)})`);

  // (3) top corner is rolled off harder than top centre (soft vignette)
  const ctr = topJs(px, 0.5, 0.90, NIGHT), crn = topJs(px, 0.02, 0.90, NIGHT);
  check('R11 numeric: upper corner darker than top centre (soft top-corner vignette)',
    L(crn) < L(ctr) && L(ctr) < L(px), `${L(crn).toFixed(4)} < ${L(ctr).toFixed(4)} < ${L(px).toFixed(4)}`);

  // (4) highlight shoulder: a bright neon core at the top keeps >= 90% of its value, a dim pixel loses >= 40%
  const dim = [0.04, 0.05, 0.06], neon = [2.2, 0.15, 1.9], cyan = [0.1, 1.6, 2.0], white = [3.0, 3.0, 3.0];
  const dimO = topJs(dim, 0.5, 0.95, NIGHT), neonO = topJs(neon, 0.5, 0.95, NIGHT), cyanO = topJs(cyan, 0.5, 0.95, NIGHT), whiteO = topJs(white, 0.5, 0.95, NIGHT);
  const ratio = (a, b) => L(a) / L(b);
  check('R11 numeric: dim top pixel loses >= 40% linear luma (roll-off bites fog/towers)',
    ratio(dimO, dim) <= 0.60, `${ratio(dimO, dim).toFixed(3)}`);
  check('R11 numeric: bright neon/cyan/white cores at the top keep >= 90% (highlight shoulder)',
    ratio(neonO, neon) >= 0.90 && ratio(cyanO, cyan) >= 0.90 && ratio(whiteO, white) >= 0.90,
    `neon ${ratio(neonO, neon).toFixed(3)} cyan ${ratio(cyanO, cyan).toFixed(3)} white ${ratio(whiteO, white).toFixed(3)}`);
  check('R11 numeric: uTopHiW=0 removes the shoulder (bright core dims like the rest)',
    ratio(topJs(neon, 0.5, 0.95, { ...NIGHT, hiW: 0 }), neon) < 0.60 &&
    ratio(topJs(neon, 0.5, 0.95, { ...NIGHT, hiW: 0 }), neon) < ratio(neonO, neon));

  // (5) pedestal: a black top pixel is lifted to the pedestal colour, not crushed below zero
  const blk = topJs([0, 0, 0], 0.5, 0.99, NIGHT);
  check('R11 numeric: pedestal blends rolled-off energy toward 1.5x toe floor (black top pixel > 0)',
    blk[0] > 0 && blk[1] > 0 && blk[2] > 0 && approx(blk[0] / blk[1], c.TOP_ROLLOFF.pedestal[0] / c.TOP_ROLLOFF.pedestal[1], 1e-6),
    blk.map((v) => v.toFixed(5)).join(','));

  // (6) uTopW range and maxRoll clamp: stronger weight darkens monotonically, never below 10% + pedestal
  const wA = topJs(dim, 0.5, 0.99, { ...NIGHT, topW: 0.5 }), wB = topJs(dim, 0.5, 0.99, { ...NIGHT, topW: 1.0 }), wC = topJs(dim, 0.5, 0.99, { ...NIGHT, topW: 2.5 }), wD = topJs(dim, 0.5, 0.99, { ...NIGHT, topW: 10 });
  check('R11 numeric: uTopW sensitivity monotone (0.5 > 1.0 > 2.5) and clamps at 2.5 / maxRoll 0.90',
    L(wA) > L(wB) && L(wB) > L(wC) && eq(wC, wD), `${L(wA).toFixed(4)} > ${L(wB).toFixed(4)} > ${L(wC).toFixed(4)}`);

  // (7) synthetic T/B model: top third vs bottom third of a flat dim field (uv.y bands)
  let topMean = 0, botMean = 0, nT = 0, nB = 0;
  for (let iy = 0; iy < 720; iy++) {
    const uvy = 1 - (iy + 0.5) / 720;
    for (let ix = 0; ix < 128; ix++) {
      const uvx = (ix + 0.5) / 128;
      const o = topJs(px, uvx, uvy, NIGHT);
      if (iy < 240) { topMean += L(o); nT++; } else if (iy >= 480) { botMean += L(o); nB++; }
    }
  }
  const TB = (topMean / nT) / (botMean / nB);
  check('R11 numeric: synthetic flat field T/B drops to 0.45..0.70 at default (top third ~-30% linear)',
    TB >= 0.45 && TB <= 0.70, TB.toFixed(3));
}
'''
    t = sub_once(t, old_sum, sec9 + old_sum, 'section 9')

    # ── summary ────────────────────────────────────────────────────────────────────────────────
    old = "console.log(JSON.stringify({ selftest: 'm7 post.js v4', baseline: 182, pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));\n"
    new = "console.log(JSON.stringify({ selftest: 'm3 post.js v5', baseline_r10: 240, pass: passCount, fail: failCount, verdict: failCount === 0 ? 'PASS' : 'FAIL' }));\n"
    t = sub_once(t, old, new, 'summary')

    with open(DST, 'w', encoding='utf-8') as f:
        f.write(t)
    print('patched', DST, 'lines', t.count('\n'))


if __name__ == '__main__':
    main()
