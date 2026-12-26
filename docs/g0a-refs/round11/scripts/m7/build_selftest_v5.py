#!/usr/bin/env python3
"""Build out/selftest.mjs (R11 sky v5) from the R10 m6 selftest by exact-anchor patches:
keeps every R10 check and appends the v5 contract/feature checks + extends the 120-frame drive
to the two new uniforms (uTopW, uSheetW)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, '..', '..', 'smy30sq63', 'm6', 'out', 'selftest.mjs')
OUT = os.path.join(ROOT, 'out', 'selftest.mjs')


def rep(s, a, b):
    n = s.count(a)
    if n != 1:
        raise SystemExit('anchor count %d: %r' % (n, a[:80]))
    return s.replace(a, b, 1)


s = open(SRC, encoding='utf-8').read()

s = rep(s,
        "// m6 (Round 10) selftest — Node + three: static contract, R9-superset checks and a 120-frame\n"
        "// uniform-update run for out/sky.js (sky v4, whole-file replacement for src/world/sky.js).\n",
        "// m7 (Round 11) selftest — Node + three: static contract, R10-superset checks and a 120-frame\n"
        "// uniform-update run for out/sky.js (sky v5, whole-file replacement for src/world/sky.js).\n"
        "//\n"
        "// Round 11 keeps every R10 check below and adds: 17-uniform superset (R10's 15 + uTopW=1,\n"
        "// uSheetW=1), cloud ceiling (cf3 fbm3 +1 site, ceilY/ceilA/ceilCol, uTopW-gated),\n"
        "// distant in-cloud sheet lightning (sheetFlash helper, 5.3 s + 8.9 s cycles, uSheetW-gated,\n"
        "// uTime only), halo v2 (skirt + inner rim + wash + uHaloW-scaled silver rim), night top-band\n"
        "// rolloff (topK = uTopW * rainNight * storm gate, y <= 0.06 untouched), and the extended\n"
        "// 120-frame drive for the two new uniforms.\n")

s = rep(s,
        "const V4_UNIFORMS = [...R9_UNIFORMS, 'uRain', 'uCloud', 'uDomeH', 'uShowProg', 'uHaloW'];\n"
        "check('uniform declarations = 15 in superset order', decls.length === 15 && decls.every((n, i) => n === V4_UNIFORMS[i]), decls.join(','));\n",
        "const R10_UNIFORMS = [...R9_UNIFORMS, 'uRain', 'uCloud', 'uDomeH', 'uShowProg', 'uHaloW'];\n"
        "const V5_UNIFORMS = [...R10_UNIFORMS, 'uTopW', 'uSheetW'];\n"
        "const V4_UNIFORMS = V5_UNIFORMS;   // R10 checks below iterate the full v5 uniform list\n"
        "check('uniform declarations = 17 in superset order (R10 15 + uTopW + uSheetW)', decls.length === 17 && decls.every((n, i) => n === V5_UNIFORMS[i]), decls.join(','));\n"
        "check('R10 15 uniform declarations kept as exact prefix', decls.slice(0, 15).every((n, i) => n === R10_UNIFORMS[i]));\n")

s = rep(s,
        "check('new uniform defaults uRain/uCloud/uDomeH/uShowProg/uHaloW = 1/1/1/0/1',\n"
        "  defs.uRain === '1.0' && defs.uCloud === '1.0' && defs.uDomeH === '1.0' && defs.uShowProg === '0.0' && defs.uHaloW === '1.0');\n",
        "check('new uniform defaults uRain/uCloud/uDomeH/uShowProg/uHaloW = 1/1/1/0/1',\n"
        "  defs.uRain === '1.0' && defs.uCloud === '1.0' && defs.uDomeH === '1.0' && defs.uShowProg === '0.0' && defs.uHaloW === '1.0');\n"
        "check('R11 uniform defaults uTopW=1.0, uSheetW=1.0', defs.uTopW === '1.0' && defs.uSheetW === '1.0');\n")

s = rep(s,
        "check('fbm call sites = 15 (R9 14, delta +1 <= 2)', fbmCalls === 15, String(fbmCalls));\n",
        "check('fbm call sites = 16 (R10 15, delta +1 <= 2)', fbmCalls === 16, String(fbmCalls));\n"
        "\n"
        "// ── 1b. v5 (R11) features ────────────────────────────────────────────────────────────────────\n"
        "check('sheetFlash helper defined with t/cyc/seed/azr/y/dsh', /float sheetFlash\\(float t, float cyc, float seed, float azr, float y, float dsh\\)\\{/.test(FS));\n"
        "check('sheetFlash active window 0.85 s (early return)', FS.includes('if (lt > 0.85) return 0.0;'));\n"
        "check('sheetFlash hashed azimuth/altitude from cycle index k', FS.includes('float az0 = (r1 * 2.0 - 1.0) * 3.14159265;') && FS.includes('float y0 = 0.115 + 0.150 * r2;'));\n"
        "check('sheetFlash spatial lobe glowLobe + gaussian band', FS.includes('float lobe = glowLobe(azr, az0, 0.36 + 0.22 * r2);') && FS.includes('float band = exp(-dy * dy);'));\n"
        "check('sheetFlash double pulse (re-strike at 0.18 s) + attack', FS.includes('float p1 = exp(-lt * 6.5) + 0.70 * exp(-max(lt - 0.18, 0.0) * 8.0) * step(0.18, lt);') && FS.includes('float att = smoothstep(0.0, 0.035, lt);'));\n"
        "check('sheetFlash dense-cloud weighting (0.35 + 0.65*dsh)', FS.includes('return (0.45 + 0.55 * r3) * lobe * band * p1 * att * (0.35 + 0.65 * dsh);'));\n"
        "check('two staggered sheet cycles 5.3 s seed 11 / 8.9 s seed 23 (uTime only)', FS.includes('sheetFlash(uTime, 5.3, 11.0, azr, y, dsh) + 0.80 * sheetFlash(uTime + 2.7, 8.9, 23.0, azr, y, dsh)'));\n"
        "check('sheetA gated by cloudW and clamp(uSheetW,0,2)', FS.includes('* cloudW * clamp(uSheetW, 0.0, 2.0);'));\n"
        "check('sheet composite: pale blue, program tint, show lift, 0.100 amp', FS.includes('sky += vec3(0.52, 0.66, 0.96) * mix(vec3(1.0), showPal(uShowProg), 0.35 * showL)') && FS.includes('* (sheetA * 0.100) * (1.0 + 0.30 * showL);'));\n"
        "check('sheet composite gated sheetA > 0.0005 and placed after cloud deck composite', FS.includes('if (sheetA > 0.0005) {') && FS.indexOf('if (sheetA > 0.0005) {') > FS.indexOf('cloudFlash = max(cloudFlash, cCover);'));\n"
        "check('ceiling cf3 = second fbm3 call site (+1 fbm)', FS.includes('float cf3 = fbm3(vec2(cbase.x * 0.24 + 3.7, cbase.y * 0.66 + 1.9) + vec2(-uTime * 0.007, uTime * 0.0025));  // +1 fbm'));\n"
        "check('ceiling billow = 0.58 cf3 + 0.42 dens', FS.includes('float bill = cf3 * 0.58 + dens * 0.42;'));\n"
        "check('ceiling starts above y=0.06 exactly (smoothstep 0.092..0.250 with 0.060*(cf3-0.5))', FS.includes('float ceilY = smoothstep(0.092, 0.250, y + 0.060 * (cf3 - 0.5));'));\n"
        "check('ceilA = uTopW(clamp 0..2) * cloudW gated ceiling opacity cap 0.90', FS.includes('float ceilK = clamp(uTopW, 0.0, 2.0);') && FS.includes('ceilA = clamp(ceilY * (0.40 + 0.60 * smoothstep(0.30, 0.66, bill)) * cloudW * ceilK, 0.0, 0.90);'));\n"
        "check('ceilCol deep warm-grey body (R/B ~ 1.5) + glow underside + halo-scaled moon rim', FS.includes('ceilCol = mix(vec3(0.009, 0.007, 0.0055), vec3(0.036, 0.028, 0.021), smoothstep(0.32, 0.72, bill)) * (0.62 + 0.38 * cf2);') && FS.includes('ceilCol += glowWarm * vec3(1.0, 0.97, 0.82) * 0.085 * (1.0 - smoothstep(0.11, 0.26, y)) * showTint * showLit;') && FS.includes('ceilCol += vec3(0.10, 0.13, 0.20) * (mbrk * (1.0 - mbrk) * 1.4) * clamp(uHaloW, 0.0, 2.0) * (0.4 + 0.6 * cf2);'));\n"
        "check('ceiling composite after R10 deck, cloudFlash max keeps <= R10 bound', FS.includes('if (ceilA > 0.002) {') && FS.includes('sky = mix(sky, ceilCol, ceilA);') && FS.includes('cloudFlash = max(cloudFlash, ceilA);'));\n"
        "check('ceiling composite before tableland block', FS.indexOf('sky = mix(sky, ceilCol, ceilA);') < FS.indexOf('Tableland lit along the rim'));\n"
        "check('halo v2: haloWk + h22b skirt 0.026 + hRim inner rim + hWash disc mask', FS.includes('float haloWk = clamp(uHaloW, 0.0, 2.0);') && FS.includes('float h22b = exp(-h22r * h22r * 0.16);') && FS.includes('float hRim = exp(-(mdot - 0.9410) * (mdot - 0.9410) / 0.000016);') && FS.includes('float hWash = (1.0 - smoothstep(0.9988, 0.9995, mdot));'));\n"
        "check('halo v2 terms all carry uMoonF * haloWk * storm gate', FS.includes('sky += hCol * (h22 * 0.130 + hcor + h22b * 0.026) * uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));') && FS.includes('* uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));'));\n"
        "check('R10 cloud silver rim now scaled by clamp(uHaloW,0,2) (exact x1 at uHaloW=1)', FS.includes('cCol += vec3(0.16, 0.20, 0.32) * (mbrk * (1.0 - mbrk) * 1.8) * (0.4 + 0.6 * cf2) * clamp(uHaloW, 0.0, 2.0);'));\n"
        "check('top rolloff: topK = uTopW * rainNight * storm gate', FS.includes('float topK = clamp(uTopW, 0.0, 2.0) * rainNight * (1.0 - smoothstep(0.05, 0.65, uStorm));'));\n"
        "check('top rolloff: dk smoothstep(0.060, 0.300, y) -> zero below y=0.06', FS.includes('float dk = smoothstep(0.060, 0.300, y);'));\n"
        "check('top rolloff: dkAmt = topK * (0.20 dk + 0.06 upper) clamp 0.68, warm-grey vec3 multiply', FS.includes('float dkAmt = clamp(topK * (0.20 * dk + 0.06 * smoothstep(0.20, 0.60, y)), 0.0, 0.68);') && FS.includes('sky *= vec3(1.0 - 0.60 * dkAmt, 1.0 - 0.86 * dkAmt, 1.0 - 1.00 * dkAmt);'));\n"
        "check('top rolloff placed after dust/billows and before the uFlash block', FS.indexOf('R11 night top-band rolloff') > FS.indexOf('Billows blown along the base') && FS.indexOf('R11 night top-band rolloff') < FS.indexOf('── 9. Lightning flash (R9 uFlash)'));\n"
        "check('top rolloff factor is skipped when topK <= 0.001 (uTopW=0 -> R10 night factor 1.0)', FS.includes('if (topK > 0.001) {'));\n"
        "check('v5 keys are new (R10 source has no uTopW/uSheetW, if the R10 archive is present)', (() => { const R10F = path.join(HERE, '..', '..', '..', 'smy30sq63', 'm6', 'out', 'sky.js'); return !fs.existsSync(R10F) || !/uTopW|uSheetW/.test(fs.readFileSync(R10F, 'utf8')); })());\n")

# 120-frame drive: extend with uTopW / uSheetW
s = rep(s,
        "    s.mat.uniforms.uHaloW.value = 1;\n",
        "    s.mat.uniforms.uHaloW.value = 1;\n"
        "    s.mat.uniforms.uTopW.value = 0.5 + 1.5 * ((i % 4) / 3);\n"
        "    s.mat.uniforms.uSheetW.value = (i % 3) / 2;\n")

s = rep(s,
        "check('show/flash/weather values stay in caller bounds', bounds.every(f => f[0] >= 0.7 && f[0] <= 1 && f[1] >= 0 && f[1] <= 1 && f[2] >= 0 && f[2] <= 1 && f[3] === 1 && f[4] >= 0 && f[4] <= 1 && f[5] >= 0.85 && f[5] <= 1.15 && f[6] >= 0 && f[6] <= 2 && f[7] === 1));\n",
        "check('show/flash/weather values stay in caller bounds', bounds.every(f => f[0] >= 0.7 && f[0] <= 1 && f[1] >= 0 && f[1] <= 1 && f[2] >= 0 && f[2] <= 1 && f[3] === 1 && f[4] >= 0 && f[4] <= 1 && f[5] >= 0.85 && f[5] <= 1.15 && f[6] >= 0 && f[6] <= 2 && f[7] === 1 && f[8] >= 0.5 && f[8] <= 2 && f[9] >= 0 && f[9] <= 1));\n")

s = rep(s,
        "u.uDomeH.value = 1.0; u.uShowProg.value = 0.0; u.uHaloW.value = 1.0;\n",
        "u.uDomeH.value = 1.0; u.uShowProg.value = 0.0; u.uHaloW.value = 1.0; u.uTopW.value = 1.0; u.uSheetW.value = 1.0;\n")
s = rep(s,
        "check('baseline restore equals fresh sky (8 show/weather/glow uniforms)', V4_UNIFORMS.slice(7).every(k => u[k].value === fresh.mat.uniforms[k].value));\n",
        "check('baseline restore equals fresh sky (10 show/weather/glow/ceiling/sheet uniforms)', V4_UNIFORMS.slice(7).every(k => u[k].value === fresh.mat.uniforms[k].value));\n")

s = rep(s,
        "check('uniform objects = 15 keys', Object.keys(u).length === 15 && V4_UNIFORMS.every(k => u[k] && typeof u[k].value !== 'undefined'));\n",
        "check('uniform objects = 17 keys (R10 15 + uTopW + uSheetW)', Object.keys(u).length === 17 && V5_UNIFORMS.every(k => u[k] && typeof u[k].value !== 'undefined'));\n"
        "check('material defaults include uTopW=1, uSheetW=1 (R11)', u.uTopW.value === 1.0 && u.uSheetW.value === 1.0);\n")

s = rep(s,
        "check('default values in material', u.uGlowW.value === 1.0 && u.uShow.value === 0 && u.uFlash.value === 0 && u.uRain.value === 1.0 &&\n"
        "  u.uCloud.value === 1.0 && u.uDomeH.value === 1.0 && u.uShowProg.value === 0.0 && u.uHaloW.value === 1.0 && u.uMoonF.value === 0 && u.uStorm.value === 0);\n",
        "check('default values in material', u.uGlowW.value === 1.0 && u.uShow.value === 0 && u.uFlash.value === 0 && u.uRain.value === 1.0 &&\n"
        "  u.uCloud.value === 1.0 && u.uDomeH.value === 1.0 && u.uShowProg.value === 0.0 && u.uHaloW.value === 1.0 && u.uMoonF.value === 0 && u.uStorm.value === 0 && u.uTopW.value === 1.0 && u.uSheetW.value === 1.0);\n")

s = rep(s,
        "check('setSun leaves 8 show/weather/glow uniforms untouched', u.uGlowW.value === 1.0 && u.uShow.value === 0 && u.uFlash.value === 0 &&\n"
        "  u.uRain.value === 1.0 && u.uCloud.value === 1.0 && u.uDomeH.value === 1.0 && u.uShowProg.value === 0 && u.uHaloW.value === 1.0);\n",
        "check('setSun leaves 10 show/weather/glow/ceiling/sheet uniforms untouched', u.uGlowW.value === 1.0 && u.uShow.value === 0 && u.uFlash.value === 0 &&\n"
        "  u.uRain.value === 1.0 && u.uCloud.value === 1.0 && u.uDomeH.value === 1.0 && u.uShowProg.value === 0 && u.uHaloW.value === 1.0 && u.uTopW.value === 1.0 && u.uSheetW.value === 1.0);\n")

s = rep(s,
        "  module: 'sky.js v4 (R10)', checks: passCount + failCount, pass: passCount, fail: failCount,\n",
        "  module: 'sky.js v5 (R11)', checks: passCount + failCount, pass: passCount, fail: failCount,\n")

open(OUT, 'w', encoding='utf-8').write(s)
print('wrote', OUT, len(s), 'bytes')
