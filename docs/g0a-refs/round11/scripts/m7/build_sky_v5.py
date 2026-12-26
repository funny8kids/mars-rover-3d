#!/usr/bin/env python3
"""Round 11 sky v5 builder.

Generates out/sky.js from the R10 baseline src/world/sky.js by exact single-occurrence
replacements (every anchor asserted to occur exactly once). Deterministic: running twice
produces a byte-identical file.

R11 additions (all night-gated; day / dusk / full sandstorm stay bit-identical to R10):
  * uTopW (default 1.0): night cloud-ceiling curtain (fbm3 #2, +1 fbm call site) + night
    top-band rolloff factor (warm-grey multiplicative trim above el ~3.5 deg). uTopW=0
    removes both -> R10 night exact.
  * uSheetW (default 1.0): distant in-cloud sheet lightning (two deterministic uTime
    cycles, hashed azimuth/altitude, fast attack + re-strike, additive on the cloud deck).
  * uHaloW semantics extended (same 0..2 linear weight): 22 deg halo core + broad cool
    skirt + crisp inner rim + faint 20 deg forward-scatter wash + the R10 cloud silver rim
    now also scales with uHaloW (uHaloW=0 = all lunar halo off; uHaloW=1 keeps the R10
    silver rim coefficient).
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
SRC = os.path.join(REPO, 'src', 'world', 'sky.js')
OUT = os.path.join(ROOT, 'out', 'sky.js')

BASE_SHA = '33f4ca058d628f09731b5fe529ca93f46a750fd887dc53e1161ffd02bf88e069'


def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit('anchor %s occurs %d times (want 1)' % (label, n))
    return text.replace(old, new, 1)


def main():
    src = open(SRC, encoding='utf-8').read()
    sha = hashlib.sha256(src.encode()).hexdigest()
    if sha != BASE_SHA:
        raise SystemExit('baseline src/world/sky.js sha %s != R10 %s' % (sha, BASE_SHA))
    t = src

    # ── 1. header: R11 block after SKY_VS ────────────────────────────────────────────────────────
    t = replace_once(
        t,
        "// Round 10 — \"Rainy Neon Night\" sky v4 = R9 sky v3 + rain-night weather, lower dome top, halo.\n",
        "// Round 11 — \"盛典终章\" sky v5 = R10 sky v4 + cloud ceiling curtain, distant in-cloud sheet\n"
        "// lightning, halo v2 and a sky-side night top-band rolloff. v5 adds on top of every R10\n"
        "// layer documented below (all night-gated by rainNight, storm-gated by (1-smoothstep(0.05,\n"
        "// 0.65,uStorm)) and reduced to R10 exactly by the new keys):\n"
        "//   * cloud ceiling (云幕): a second larger billow field (+1 fbm3 call site) thickens the\n"
        "//     overcast above el ~5 deg with a deep warm-grey body (R/B ~ 1.5) and a faint city-glow\n"
        "//     underside; scaled by uTopW (default 1; 0 removes every uTopW term -> R10 night);\n"
        "//   * night top-band rolloff: multiplicative upper-dome trim above el ~3.5 deg with a\n"
        "//     warm-grey tint (blue dimmed slightly more) — horizon slot (y < 0.06) and city-glow\n"
        "//     band keep R10 values; scaled by uTopW;\n"
        "//   * distant in-cloud sheet lightning (远处云内闪电): two deterministic uTime cycles\n"
        "//     (5.3 s / 8.9 s) fire wide pale-blue sheets inside the cloud deck with a fast attack\n"
        "//     and a re-strike; hashed azimuth/altitude, show-program tinted, scaled by uSheetW\n"
        "//     (default 1; 0 = off);\n"
        "//   * halo v2 under the existing uHaloW weight (0..2, still linear): 22 deg ring core + broad\n"
        "//     cool skirt + crisp inner rim + faint 20 deg forward-scatter wash, and the cloud silver\n"
        "//     rim now also scales with uHaloW (uHaloW=0 = all lunar halo off).\n"
        "// R10's 15 uniforms keep their names, order and defaults; uTopW/uSheetW are appended.\n"
        "//\n"
        "// Round 10 — \"Rainy Neon Night\" sky v4 = R9 sky v3 + rain-night weather, lower dome top, halo.\n",
        'header r11',
    )

    # ── 2. uniform declarations ─────────────────────────────────────────────────────────────────
    t = replace_once(
        t,
        "uniform float uHaloW;    // R10: moon halo weight (22° ice ring + corona; 1 = authored, 0 = off)\n",
        "uniform float uHaloW;    // R10: moon halo weight (22° ice ring + corona; 1 = authored, 0 = off)\n"
        "uniform float uTopW;     // R11: night cloud-ceiling + top-band rolloff weight (1 = authored, 0 = R10 night)\n"
        "uniform float uSheetW;   // R11: distant in-cloud sheet-lightning weight (1 = authored, 0 = off)\n",
        'uniform decls',
    )

    # ── 3. sheetFlash helper after orbZone ──────────────────────────────────────────────────────
    t = replace_once(
        t,
        "float orbZone(float a, float a0, float hw){\n"
        "  float da = mod(a - a0 + 3.14159265, 6.2831853) - 3.14159265;\n"
        "  return 1.0 - smoothstep(hw * 0.72, hw, abs(da));\n"
        "}\n",
        "float orbZone(float a, float a0, float hw){\n"
        "  float da = mod(a - a0 + 3.14159265, 6.2831853) - 3.14159265;\n"
        "  return 1.0 - smoothstep(hw * 0.72, hw, abs(da));\n"
        "}\n"
        "\n"
        "// R11 distant in-cloud sheet lightning: one deterministic cycle (period cyc seconds). Each\n"
        "// window hashes an azimuth and an altitude inside the cloud deck and fires a wide pale sheet\n"
        "// with a fast attack, a re-strike at ~0.18 s and an exponential decay (active 0.85 s).\n"
        "// Returns 0..1 envelope x spatial lobe; uTime is the only time source (no random, no Date).\n"
        "float sheetFlash(float t, float cyc, float seed, float azr, float y, float dsh){\n"
        "  float tc = t / cyc;\n"
        "  float k = floor(tc);\n"
        "  float lt = (tc - k) * cyc;\n"
        "  if (lt > 0.85) return 0.0;\n"
        "  float r1 = h21(vec2(k, seed + 1.7));\n"
        "  float r2 = h21(vec2(k, seed + 5.3));\n"
        "  float r3 = h21(vec2(k, seed + 9.1));\n"
        "  float az0 = (r1 * 2.0 - 1.0) * 3.14159265;\n"
        "  float y0 = 0.115 + 0.150 * r2;\n"
        "  float lobe = glowLobe(azr, az0, 0.36 + 0.22 * r2);\n"
        "  float dy = (y - y0) / 0.090;\n"
        "  float band = exp(-dy * dy);\n"
        "  float p1 = exp(-lt * 6.5) + 0.70 * exp(-max(lt - 0.18, 0.0) * 8.0) * step(0.18, lt);\n"
        "  float att = smoothstep(0.0, 0.035, lt);\n"
        "  return (0.45 + 0.55 * r3) * lobe * band * p1 * att * (0.35 + 0.65 * dsh);\n"
        "}\n",
        'sheetFlash helper',
    )

    # ── 4. cloud branch: declare ceiling/sheet accumulators ─────────────────────────────────────
    t = replace_once(
        t,
        "  float cCover = 0.0;                                       // 0..1 cloud opacity at this pixel\n"
        "  vec3 cCol = vec3(0.0);\n"
        "  if (cloudW > 0.002 && y > 0.028) {\n",
        "  float cCover = 0.0;                                       // 0..1 cloud opacity at this pixel\n"
        "  vec3 cCol = vec3(0.0);\n"
        "  float ceilA = 0.0;                                        // R11 cloud-ceiling opacity\n"
        "  vec3 ceilCol = vec3(0.0);                                 // R11 cloud-ceiling radiance\n"
        "  float sheetA = 0.0;                                       // R11 sheet-lightning envelope\n"
        "  if (cloudW > 0.002 && y > 0.028) {\n",
        'ceiling accumulators',
    )

    # ── 5. cloud branch: ceiling billow (fbm3 #2, +1 fbm site) after `float dens` ───────────────
    t = replace_once(
        t,
        "    float dens = cf1 * 0.70 + cf2 * 0.30;\n",
        "    float dens = cf1 * 0.70 + cf2 * 0.30;\n"
        "    // R11 cloud ceiling (云幕): a second, larger slow billow field (+1 fbm3) that closes\n"
        "    // the upper dome and gives the overcast readable structure above the R10 deck.\n"
        "    float cf3 = fbm3(vec2(cbase.x * 0.24 + 3.7, cbase.y * 0.66 + 1.9) + vec2(-uTime * 0.007, uTime * 0.0025));  // +1 fbm\n"
        "    float bill = cf3 * 0.58 + dens * 0.42;\n",
        'ceiling cf3',
    )

    # ── 6. cloud branch: R10 silver rim now scales with uHaloW (exactly 1.0 at uHaloW=1) ────────
    t = replace_once(
        t,
        "    cCol += vec3(0.16, 0.20, 0.32) * (mbrk * (1.0 - mbrk) * 1.8) * (0.4 + 0.6 * cf2);\n",
        "    cCol += vec3(0.16, 0.20, 0.32) * (mbrk * (1.0 - mbrk) * 1.8) * (0.4 + 0.6 * cf2) * clamp(uHaloW, 0.0, 2.0);\n",
        'silver rim halo weight',
    )

    # ── 7. cloud branch: ceiling colour + sheet envelope after `cCover = clamp(...)` ────────────
    t = replace_once(
        t,
        "    cCover = clamp(cov * cloudW, 0.0, 0.96);\n"
        "  }\n",
        "    cCover = clamp(cov * cloudW, 0.0, 0.96);\n"
        "    // R11 cloud ceiling: billows thicken with elevation (el > ~5 deg), keeping the low\n"
        "    // horizon slot (y < 0.05) and the R10 deck untouched. The body is a deep warm grey\n"
        "    // (R/B ~ 1.5) so the darkened top stays in the R10 cloud hue, never drifting blue.\n"
        "    float ceilK = clamp(uTopW, 0.0, 2.0);\n"
        "    float ceilY = smoothstep(0.092, 0.250, y + 0.060 * (cf3 - 0.5));\n"
        "    ceilA = clamp(ceilY * (0.40 + 0.60 * smoothstep(0.30, 0.66, bill)) * cloudW * ceilK, 0.0, 0.90);\n"
        "    ceilCol = mix(vec3(0.009, 0.007, 0.0055), vec3(0.036, 0.028, 0.021), smoothstep(0.32, 0.72, bill)) * (0.62 + 0.38 * cf2);\n"
        "    ceilCol += glowWarm * vec3(1.0, 0.97, 0.82) * 0.085 * (1.0 - smoothstep(0.11, 0.26, y)) * showTint * showLit;\n"
        "    ceilCol += vec3(0.10, 0.13, 0.20) * (mbrk * (1.0 - mbrk) * 1.4) * clamp(uHaloW, 0.0, 2.0) * (0.4 + 0.6 * cf2);\n"
        "    // R11 distant in-cloud sheet lightning: two staggered deterministic cycles.\n"
        "    sheetA = (sheetFlash(uTime, 5.3, 11.0, azr, y, dsh) + 0.80 * sheetFlash(uTime + 2.7, 8.9, 23.0, azr, y, dsh))\n"
        "           * cloudW * clamp(uSheetW, 0.0, 2.0);\n"
        "  }\n",
        'ceiling + sheet computation',
    )

    # ── 8. composites right after the R10 cloud deck composite ──────────────────────────────────
    t = replace_once(
        t,
        "  // R10: the rain-cloud deck sits over the celestial layers and is lit from inside by lightning.\n"
        "  if (cCover > 0.002) {\n"
        "    sky = mix(sky, cCol, cCover);\n"
        "    cloudFlash = max(cloudFlash, cCover);\n"
        "  }\n",
        "  // R10: the rain-cloud deck sits over the celestial layers and is lit from inside by lightning.\n"
        "  if (cCover > 0.002) {\n"
        "    sky = mix(sky, cCol, cCover);\n"
        "    cloudFlash = max(cloudFlash, cCover);\n"
        "  }\n"
        "  // R11: the cloud ceiling composites over the deck (denser and darker overhead) and the\n"
        "  // distant sheet lightning lights it from inside. Both are rainNight + storm gated upstream\n"
        "  // through cloudW; uTopW / uSheetW = 0 skip them and restore the R10 night exactly.\n"
        "  if (ceilA > 0.002) {\n"
        "    sky = mix(sky, ceilCol, ceilA);\n"
        "    cloudFlash = max(cloudFlash, ceilA);\n"
        "  }\n"
        "  if (sheetA > 0.0005) {\n"
        "    sky += vec3(0.52, 0.66, 0.96) * mix(vec3(1.0), showPal(uShowProg), 0.35 * showL)\n"
        "         * (sheetA * 0.100) * (1.0 + 0.30 * showL);\n"
        "  }\n",
        'ceiling + sheet composite',
    )

    # ── 9. moon halo v2 ─────────────────────────────────────────────────────────────────────────
    t = replace_once(
        t,
        "    float h22r = (mdot - 0.9272) / 0.0135;\n"
        "    float h22 = exp(-h22r * h22r);\n"
        "    float hcor = pow(mdot, 480.0) * 0.28;\n"
        "    vec3 hCol = mix(vec3(0.52, 0.64, 0.94), vec3(0.95, 0.88, 0.78), smoothstep(0.9272, 0.9480, mdot) * 0.55);\n"
        "    sky += hCol * (h22 * 0.130 + hcor) * uMoonF * clamp(uHaloW, 0.0, 2.0) * (1.0 - smoothstep(0.05, 0.70, uStorm));\n",
        "    float h22r = (mdot - 0.9272) / 0.0135;\n"
        "    float h22 = exp(-h22r * h22r);\n"
        "    float hcor = pow(mdot, 480.0) * 0.28;\n"
        "    vec3 hCol = mix(vec3(0.52, 0.64, 0.94), vec3(0.95, 0.88, 0.78), smoothstep(0.9272, 0.9480, mdot) * 0.55);\n"
        "    // R11 halo v2: a broad cool skirt around the 22° ring, a crisp inner rim on the ring's\n"
        "    // moonward edge and a faint 20° forward-scatter wash on the overcast. Every term still\n"
        "    // carries clamp(uHaloW, 0, 2), so the R10 linear halo weight holds exactly.\n"
        "    float haloWk = clamp(uHaloW, 0.0, 2.0);\n"
        "    float h22b = exp(-h22r * h22r * 0.16);\n"
        "    float hRim = exp(-(mdot - 0.9410) * (mdot - 0.9410) / 0.000016);\n"
        "    sky += hCol * (h22 * 0.130 + hcor + h22b * 0.026) * uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));\n"
        "    float hWash = (1.0 - smoothstep(0.9988, 0.9995, mdot));   // keep the R10 moon disc untouched\n"
        "    sky += (vec3(0.30, 0.40, 0.66) * hRim * 0.055 + vec3(0.34, 0.44, 0.70) * pow(mdot, 18.0) * 0.016 * hWash)\n"
        "         * uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));\n",
        'halo v2',
    )

    # ── 10. night top-band rolloff before the uFlash section ────────────────────────────────────
    t = replace_once(
        t,
        "  // ── 9. Lightning flash (R9 uFlash) ─────────────────────────────────────────────────────────\n",
        "  // ── R11 night top-band rolloff (sky side) ───────────────────────────────────────────────────\n"
        "  // v4 reshaped the light dome and covered the dome in rain cloud; what is left of a low\n"
        "  // camera's top third is the dome's own upper sky. v5 darkens the night dome above el ~3.5°\n"
        "  // with a smooth night-only, storm-gated weight; the tint is warm grey (blue dimmed a bit\n"
        "  // more than red) so the dimmed dome keeps the R10 cloud hue. The horizon slot (y < 0.06,\n"
        "  // el < 3.4°) and the city-glow band keep their R10 values. uTopW = 0 -> factor exactly 1.0\n"
        "  // (R10 night); rainNight + storm gate keep day, dusk and the full sandstorm bit-identical.\n"
        "  float topK = clamp(uTopW, 0.0, 2.0) * rainNight * (1.0 - smoothstep(0.05, 0.65, uStorm));\n"
        "  if (topK > 0.001) {\n"
        "    float dk = smoothstep(0.060, 0.300, y);\n"
        "    float dkAmt = clamp(topK * (0.20 * dk + 0.06 * smoothstep(0.20, 0.60, y)), 0.0, 0.68);\n"
        "    sky *= vec3(1.0 - 0.60 * dkAmt, 1.0 - 0.86 * dkAmt, 1.0 - 1.00 * dkAmt);\n"
        "  }\n"
        "\n"
        "  // ── 9. Lightning flash (R9 uFlash) ─────────────────────────────────────────────────────────\n",
        'top-band rolloff',
    )

    # ── 11. createSky uniforms: append uTopW/uSheetW after uHaloW ───────────────────────────────
    t = replace_once(
        t,
        "      uShowProg: { value: 0.0 }, uHaloW: { value: 1.0 },\n"
        "    },\n",
        "      uShowProg: { value: 0.0 }, uHaloW: { value: 1.0 },\n"
        "      uTopW: { value: 1.0 }, uSheetW: { value: 1.0 },\n"
        "    },\n",
        'createSky uniforms',
    )

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(t)
    out_sha = hashlib.sha256(t.encode()).hexdigest()
    print('wrote %s  %d bytes  sha256 %s' % (OUT, len(t.encode()), out_sha))


if __name__ == '__main__':
    main()
