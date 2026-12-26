#!/usr/bin/env python3
"""build_v4.py — deterministic builder for sky_holo.js v4 (RED STARBASE R11, m8).

Reads the R10 v3 baseline src/fx/sky_holo.js, verifies its sha256, applies exact single-match
replacements, and writes out/sky_holo.js.  Fails loudly if any anchor is missing/ambiguous.
Run twice to prove byte-identical output.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
SRC = os.path.join(REPO, 'src', 'fx', 'sky_holo.js')
DST = os.path.join(ROOT, 'out', 'sky_holo.js')
BASE_SHA = '2c3114f1e55f6eb9a42da43bdc1eeffe0a0473e6077c3e516ef6d2c861a5cf73'

text = open(SRC, encoding='utf-8').read()
sha = hashlib.sha256(text.encode('utf-8')).hexdigest()
if sha != BASE_SHA:
    sys.exit(f'baseline sha mismatch: {sha} != {BASE_SHA}')


def sub(old, new, label):
    global text
    n = text.count(old)
    if n != 1:
        sys.exit(f'anchor {label!r}: expected 1 match, got {n}')
    text = text.replace(old, new, 1)


# ── 1. header ────────────────────────────────────────────────────────────────────────────────
sub(
    "// Round 10 v3 adds two low-altitude, photo/chase-visible bodies + program-switching show batches.\n",
    "// Round 10 v3 adds two low-altitude, photo/chase-visible bodies + program-switching show batches.\n"
    "// Round 11 v4 adds the opt-in `enhance` layer (tune.enhance / opts.enhance, default 0 = R10\n"
    "// bit-exact): large, readable per-program emblems on the two low-altitude bodies (10/8/6 wave\n"
    "// crests / storm bolts / solar crowns on lowring, 12/8/6 on band) plus matching programme seals\n"
    "// on the four high bodies, and a modest low-body contrast lift.  With uEnhance=0 every v4\n"
    "// fragment block is skipped and the R10 shader math runs unchanged; same 6 draws / 1,954 tris,\n"
    "// same 4+2 anchors.  New uniform uEnhance (0..2); new frozen export SKY_HOLO_MOTIFS.\n",
    'header',
)

# ── 2. SKY_HOLO_MOTIFS export ───────────────────────────────────────────────────────────────
sub(
    "// The banner faces the pit centre: three.js rotation.y so local +Z points at (0, 0) from (x, z)\n",
    "// v4 program emblems (uEnhance > 0): counts + half-width (fraction of a sector) match the GLSL\n"
    "// constants in LOWRING_FS / BAND_FS, so the CPU audit and the shader cannot drift apart.\n"
    "export const SKY_HOLO_MOTIFS = Object.freeze([\n"
    "  Object.freeze({ key: 'A', program: 0, name: 'tide-crest', lowring: Object.freeze({ count: 24, halfWidth: 0.300, motif: 'wave' }), band: Object.freeze({ count: 24, halfWidth: 0.300, motif: 'wave' }) }),\n"
    "  Object.freeze({ key: 'B', program: 1, name: 'storm-bolt', lowring: Object.freeze({ count: 20, halfWidth: 0.250, motif: 'bolt' }), band: Object.freeze({ count: 20, halfWidth: 0.250, motif: 'bolt' }) }),\n"
    "  Object.freeze({ key: 'C', program: 2, name: 'solar-crown', lowring: Object.freeze({ count: 16, halfWidth: 0.200, motif: 'crown' }), band: Object.freeze({ count: 16, halfWidth: 0.200, motif: 'crown' }) }),\n"
    "]);\n\n"
    "// The banner faces the pit centre: three.js rotation.y so local +Z points at (0, 0) from (x, z)\n",
    'motifs export',
)

# ── 3. shared fragment prelude: uEnhance + aaBand ──────────────────────────────────────────
sub(
    "uniform float uShowProg; // 0..2 show program: 0 = A cyan tide, 1 = B magenta storm, 2 = C white-hot\n",
    "uniform float uShowProg; // 0..2 show program: 0 = A cyan tide, 1 = B magenta storm, 2 = C white-hot\n"
    "uniform float uEnhance;  // v4: 0 = R10 bit-exact; 1..2 = large programme emblems + low-body lift\n",
    'uEnhance declaration',
)
sub(
    "float aaLine(float d, float hw, float px) {\n"
    "  float w = max(hw, px * 0.72);\n"
    "  return 1.0 - smoothstep(w - px, w + px, d);\n"
    "}\n",
    "float aaLine(float d, float hw, float px) {\n"
    "  float w = max(hw, px * 0.72);\n"
    "  return 1.0 - smoothstep(w - px, w + px, d);\n"
    "}\n"
    "// v4 motif band AA, in motif-local units (same footprint convention as aaLine).\n"
    "float aaBand(float d, float hw, float px) {\n"
    "  float w = max(hw, px * 0.72);\n"
    "  return 1.0 - smoothstep(w - px, w + px, d);\n"
    "}\n",
    'aaBand helper',
)

# ── 4. high-body programme seals (show-only, gated by uEnhance*uShow) ───────────────────────
sub(
    "  // time-quantised glitch sector + breathing flicker\n"
    "  float glq = floor(uTime * 2.1);\n",
    "  // v4 programme seals (uEnhance > 0, show only; skipped at uEnhance=0 => R10 exact)\n"
    "  if (uEnhance > 0.001) {\n"
    "    float eS = uEnhance * uShow;\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    float pb = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));\n"
    "    float pc = step(1.5, uShowProg);\n"
    "    float nSeal = 3.0 + pb + 2.0 * pc;                    // 3 / 4 / 6\n"
    "    float sa = (a - uShowT * 0.05 + 3.14159265) / 6.2831853 * nSeal;\n"
    "    float sf = fract(sa) - 0.5;\n"
    "    float spoke = aaLine(abs(sf) * 6.2831853 * r / nSeal, 2.4, px);\n"
    "    float sealBand = smoothstep(156.0, 164.0, r) * (1.0 - smoothstep(190.0, 198.0, r));\n"
    "    float ringSeal = aaLine(abs(r - 177.0) - 14.0, 2.2, px);\n"
    "    col += pMain * (spoke * 0.95 + ringSeal * 0.75) * sealBand * eS * 1.05;\n"
    "    col += pAcc * aaLine(abs(r - 177.0), 1.5, px) * sealBand * (1.0 - smoothstep(0.12, 0.30, abs(sf))) * eS * 0.85;\n"
    "  }\n\n"
    "  // time-quantised glitch sector + breathing flicker\n"
    "  float glq = floor(uTime * 2.1);\n",
    'halo enhance',
)

sub(
    "  float fl = (0.88 + 0.12 * sin(uTime * 2.1) * sin(uTime * 0.57 + 2.2)) * (1.0 - 0.25 * uStorm);\n",
    "  // v4 programme crown: three large orbiting node seals + inclined white-hot band (show only)\n"
    "  if (uEnhance > 0.001) {\n"
    "    float eS = uEnhance * uShow;\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    vec3 kr = normalize(vec3(0.0, 0.88, 0.48));\n"
    "    float bandCrown = aaLine(abs(dot(n, kr)) * 130.0, 2.0, px);\n"
    "    col += mix(pAcc, white, 0.35) * bandCrown * eS * 1.20 * face;\n"
    "    float ang0 = uShowT * 0.42 + uShowProg * 1.0471976;\n"
    "    vec3 d1 = normalize(vec3(cos(ang0) * 0.82, 0.56, sin(ang0) * 0.82));\n"
    "    vec3 d2 = normalize(vec3(cos(ang0 + 2.0943951) * 0.82, -0.34, sin(ang0 + 2.0943951) * 0.82));\n"
    "    vec3 d3 = normalize(vec3(cos(ang0 + 4.1887902) * 0.82, 0.56, sin(ang0 + 4.1887902) * 0.82));\n"
    "    float seal = nodeGlow(n, d1, 15.0) + nodeGlow(n, d2, 14.0) + nodeGlow(n, d3, 13.0);\n"
    "    col += pMain * seal * eS * 2.15 * face;\n"
    "    col += pAcc * pow(min(seal, 1.0), 4.0) * eS * 1.35 * face;\n"
    "  }\n\n"
    "  float fl = (0.88 + 0.12 * sin(uTime * 2.1) * sin(uTime * 0.57 + 2.2)) * (1.0 - 0.25 * uStorm);\n",
    'sphere enhance',
)

sub(
    "  // glitch band mix + flicker + signal dropout\n",
    "  // v4 programme wheel: large ring + 3/4/6 spokes on the upper board (show only)\n"
    "  if (uEnhance > 0.001) {\n"
    "    float eS = uEnhance * uShow;\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    float pb = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));\n"
    "    float pc = step(1.5, uShowProg);\n"
    "    float nSp = 3.0 + pb + 3.0 * pc;                      // 3 / 4 / 6\n"
    "    vec2 ec = vec2(x, y - 44.0);\n"
    "    float er = length(ec);\n"
    "    float ea = atan(ec.y, ec.x) + uShowT * 0.16;\n"
    "    float sp = aaLine(abs(fract(ea * nSp / 6.2831853 + 0.5) - 0.5) * 6.2831853 * er / nSp, 1.7, px);\n"
    "    col += pMain * aaLine(abs(er - 44.0), 2.4, px) * eS * 1.15;\n"
    "    col += pMain * sp * smoothstep(14.0, 18.0, er) * (1.0 - smoothstep(42.0, 46.0, er)) * eS * 0.95;\n"
    "    col += pAcc * aaLine(abs(er - 14.0), 2.0, px) * eS * 0.85;\n"
    "  }\n\n"
    "  // glitch band mix + flicker + signal dropout\n",
    'banner enhance',
)

sub(
    "  // glitch sector + flicker\n"
    "  float glq = floor(uTime * 1.9);\n",
    "  // v4 programme spokes + seal rings inside the hexagram (show only)\n"
    "  if (uEnhance > 0.001) {\n"
    "    float eS = uEnhance * uShow;\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    float pb = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));\n"
    "    float pc = step(1.5, uShowProg);\n"
    "    float nSp = 3.0 + pb + 3.0 * pc;                      // 3 / 4 / 6\n"
    "    float ea = atan(vLocal.z, vLocal.x) + uShowT * 0.16;\n"
    "    float sp = aaLine(abs(fract(ea * nSp / 6.2831853 + 0.5) - 0.5) * 6.2831853 * r / nSp, 1.1, px);\n"
    "    col += pMain * sp * smoothstep(8.0, 12.0, r) * (1.0 - smoothstep(52.0, 56.0, r)) * eS * 1.10;\n"
    "    col += pAcc * aaLine(abs(r - 50.0), 1.6, px) * eS * 1.15;\n"
    "    col += pAcc * aaLine(abs(r - 16.0), 1.4, px) * eS * 0.85;\n"
    "  }\n\n"
    "  // glitch sector + flicker\n"
    "  float glq = floor(uTime * 1.9);\n",
    'rune enhance',
)

# ── 5. lowring v4 emblems ───────────────────────────────────────────────────────────────────
sub(
    "  // time-quantised glitch sector + breathing flicker (same convention as halo)\n",
    "  // ── v4 (tune.enhance / uEnhance): large readable programme emblems on the low ring ──────\n"
    "  // uEnhance=0 skips this block entirely, so the R10 fragment math is byte-for-byte unchanged.\n"
    "  if (uEnhance > 0.001) {\n"
    "    col *= 1.0 - 0.12 * clamp(uEnhance, 0.0, 1.0) * (1.0 - clamp(uShow, 0.0, 1.0));\n"
    "    float eGain = uEnhance * (0.25 + 0.75 * uShow);\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    float eB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));\n"
    "    float eC = step(1.5, uShowProg);\n"
    "    float eA = 1.0 - eB - eC;\n"
    "    // 24 (A) / 20 (B) / 16 (C) emblems around the ring, each ~9 deg wide (~135 px at the pit);\n"
    "    // constants mirror SKY_HOLO_MOTIFS: nMot = 24 - 4*B - 8*C, hwF = 0.300 - 0.050*B - 0.100*C.\n"
    "    float nMot = 24.0 - 4.0 * eB - 8.0 * eC;\n"
    "    float hwF = 0.300 - 0.050 * eB - 0.100 * eC;\n"
    "    float ma = (a - uShowT * 0.032 + 3.14159265) / 6.2831853 * nMot;\n"
    "    float mi = floor(ma);\n"
    "    float mf = fract(ma) - 0.5;\n"
    "    float mu = mf / hwF;                              // -1..1 across one emblem\n"
    "    float mv = (r - 900.0) / 56.0;                    // -1..1 across the ring band\n"
    "    float mPanel = 1.0 - smoothstep(hwF * 0.86, hwF, abs(mf));\n"
    "    float arcW = hwF * (6.2831853 / nMot) * r;\n"
    "    float pux = px / max(arcW, 1.0);\n"
    "    float pvy = px / 56.0;\n"
    "    float pe = max(pux, pvy);\n"
    "    float mClamp = mPanel * step(846.0, r) * step(r, 956.0);\n"
    "    // A: three flowing tide crests.\n"
    "    float wave = 0.36 * sin(mu * 8.5 + 0.6);\n"
    "    float crest = aaBand(abs(mv - wave), 0.17, pe * 2.4)\n"
    "                + aaBand(abs(mv - wave * 0.55 + 0.46), 0.10, pe * 2.0) * 0.75\n"
    "                + aaBand(abs(mv - wave * 0.55 - 0.44), 0.075, pe * 1.8) * 0.55;\n"
    "    // B: double storm bolt (zigzag through the band).\n"
    "    float zig = (abs(fract(mu * 1.9 + 0.30) - 0.5) * 2.0 - 0.5) * 1.25;\n"
    "    float bolt = aaBand(abs(mv - zig), 0.17, pe * 2.6)\n"
    "               + aaBand(abs(mv + zig * 0.72 - 0.10), 0.085, pe * 2.1) * 0.65;\n"
    "    // C: solar crown — diamond seal + solid core + radial rays.\n"
    "    float dia = abs(mu) * 0.78 + abs(mv) * 0.95;\n"
    "    float crown = aaBand(abs(dia - 0.62), 0.13, pe * 2.4)\n"
    "                + (1.0 - smoothstep(0.22, 0.34, dia)) * 0.75\n"
    "                + aaBand(abs(mu), 0.13, pe * 2.2) * smoothstep(0.48, 0.58, abs(mv)) * step(abs(mv), 0.94) * 0.85;\n"
    "    float emblem = (crest * eA + bolt * eB + crown * eC) * mClamp;\n"
    "    vec3 embCol = mix(pMain, pAcc, 0.25 + 0.20 * sin(mi * 1.9 + uShowT * 0.7));\n"
    "    col += embCol * emblem * eGain * 0.78;\n"
    "    // framed double rim on each emblem (segmented, so it never becomes a continuous hbar).\n"
    "    float rim = (aaLine(abs(r - 953.0), 2.2, px) + aaLine(abs(r - 847.0), 1.8, px)) * mPanel;\n"
    "    col += mix(pAcc, white, 0.25) * rim * eGain * 0.48;\n"
    "  }\n\n"
    "  // time-quantised glitch sector + breathing flicker (same convention as halo)\n",
    'lowring enhance',
)

# ── 6. band v4 emblems ──────────────────────────────────────────────────────────────────────
sub(
    "  // glitch band + flicker (same convention as halo)\n",
    "  // ── v4 (tune.enhance / uEnhance): big readable programme emblems on the horizon curtain ──\n"
    "  if (uEnhance > 0.001) {\n"
    "    col *= 1.0 - 0.12 * clamp(uEnhance, 0.0, 1.0) * (1.0 - clamp(uShow, 0.0, 1.0));\n"
    "    float eGain = uEnhance * (0.25 + 0.75 * uShow);\n"
    "    vec3 pMain = showProgMain();\n"
    "    vec3 pAcc = showProgAccent();\n"
    "    float eB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));\n"
    "    float eC = step(1.5, uShowProg);\n"
    "    float eA = 1.0 - eB - eC;\n"
    "    // 24 (A) / 20 (B) / 16 (C) emblems around the curtain, each ~9 deg wide; constants mirror\n"
    "    // SKY_HOLO_MOTIFS: nMot = 24 - 4*B - 8*C, hwF = 0.300 - 0.050*B - 0.100*C.\n"
    "    float nMot = 24.0 - 4.0 * eB - 8.0 * eC;\n"
    "    float hwF = 0.300 - 0.050 * eB - 0.100 * eC;\n"
    "    float ma = (a - uShowT * 0.022 + 3.14159265) / 6.2831853 * nMot;\n"
    "    float mi = floor(ma);\n"
    "    float mf = fract(ma) - 0.5;\n"
    "    float mu = mf / hwF;                              // -1..1 across one emblem\n"
    "    float mv = yl / 70.0;                             // -1..1 up the 140 m curtain\n"
    "    float mPanel = 1.0 - smoothstep(hwF * 0.86, hwF, abs(mf));\n"
    "    float arcW = hwF * (6.2831853 / nMot) * 1400.0;\n"
    "    float pux = px / max(arcW, 1.0);\n"
    "    float pvy = px / 70.0;\n"
    "    float pe = max(pux, pvy);\n"
    "    float mClamp = mPanel * step(-69.0, yl) * step(yl, 69.0);\n"
    "    // A: stacked tide crests.\n"
    "    float waveA = 0.42 * sin(mu * 8.0 + 0.8);\n"
    "    float tide = aaBand(abs(mv - waveA), 0.085, pe * 2.4)\n"
    "               + aaBand(abs(mv - waveA * 0.5 - 0.48), 0.065, pe * 2.0) * 0.80\n"
    "               + aaBand(abs(mv - waveA * 0.5 + 0.48), 0.065, pe * 2.0) * 0.80;\n"
    "    // B: vertical storm bolt + return stroke.\n"
    "    float zb = (abs(fract(mv * 0.95 + 0.25) - 0.5) * 2.0 - 0.5) * 1.25;\n"
    "    float bolt = aaBand(abs(mu - zb), 0.095, pe * 2.8)\n"
    "               + aaBand(abs(mu + zb * 0.65 - 0.12), 0.055, pe * 2.2) * 0.65;\n"
    "    // C: solar crown — diamond + core + four rays.\n"
    "    float dia = abs(mu) * 0.85 + abs(mv) * 0.80;\n"
    "    float crown = aaBand(abs(dia - 0.52), 0.085, pe * 2.6)\n"
    "                + (1.0 - smoothstep(0.16, 0.26, dia)) * 0.70\n"
    "                + aaBand(abs(abs(mu) - 0.52), 0.045, pe * 2.0) * step(abs(mv), 0.62) * 0.70\n"
    "                + aaBand(abs(mv), 0.045, pe * 1.8) * step(0.32, abs(mu)) * step(abs(mu), 0.86) * 0.55;\n"
    "    float emblem = (tide * eA + bolt * eB + crown * eC) * mClamp;\n"
    "    vec3 embCol = mix(pMain, pAcc, 0.20 + 0.20 * sin(mi * 1.7 + uShowT * 0.6));\n"
    "    col += embCol * emblem * eGain * 0.94;\n"
    "    // slim side brackets frame each emblem.\n"
    "    float bracket = aaBand(abs(abs(mu) - 0.94), 0.035, pe * 1.6) * step(abs(mv), 0.86);\n"
    "    col += pAcc * bracket * mClamp * eGain * 0.38;\n"
    "  }\n\n"
    "  // glitch band + flicker (same convention as halo)\n",
    'band enhance',
)

# ── 7. uniform keys / defaults ──────────────────────────────────────────────────────────────
sub(
    "const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh', 'uShowProg'];\n",
    "const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh', 'uShowProg', 'uEnhance'];\n",
    'UNIFORM_KEYS',
)
sub(
    "    uShowProg: { value: 0 },\n",
    "    uShowProg: { value: 0 },\n"
    "    uEnhance: { value: 0 },\n",
    'makeUniforms',
)

# ── 8. tune + opts.enhance ──────────────────────────────────────────────────────────────────
sub(
    "  // Live tuning knobs (v2 -> v3): tune.intensity multiplies uLevel of all six bodies;\n"
    "  // tune.low (new) multiplies uLevel of the two low-altitude bodies only. 1 = neutral.\n"
    "  const tune = { intensity: 1, low: 1 };\n"
    "  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.intensity)) {\n"
    "    tune.intensity = Math.min(4, Math.max(0, opts.tune.intensity));\n"
    "  }\n"
    "  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.low)) {\n"
    "    tune.low = Math.min(4, Math.max(0, opts.tune.low));\n"
    "  }\n",
    "  // Live tuning knobs (v2 -> v3 -> v4): tune.intensity multiplies uLevel of all six bodies;\n"
    "  // tune.low multiplies uLevel of the two low-altitude bodies only; tune.enhance (v4, default 0)\n"
    "  // enables the large programme emblems + low-body lift (0 = exact R10 behaviour, clamped 0..2).\n"
    "  const tune = { intensity: 1, low: 1, enhance: 0 };\n"
    "  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.intensity)) {\n"
    "    tune.intensity = Math.min(4, Math.max(0, opts.tune.intensity));\n"
    "  }\n"
    "  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.low)) {\n"
    "    tune.low = Math.min(4, Math.max(0, opts.tune.low));\n"
    "  }\n"
    "  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.enhance)) {\n"
    "    tune.enhance = Math.min(2, Math.max(0, opts.tune.enhance));\n"
    "  }\n"
    "  if (Number.isFinite(opts.enhance)) {\n"
    "    tune.enhance = Math.min(2, Math.max(0, opts.enhance));\n"
    "  }\n",
    'tune block',
)

# ── 9. counts + update ──────────────────────────────────────────────────────────────────────
sub(
    "    showClock: 0,\n"
    "    program: 0,\n"
    "  };\n",
    "    showClock: 0,\n"
    "    program: 0,\n"
    "    enhance: 0,\n"
    "  };\n",
    'counts enhance',
)
sub(
    "    const lvT = tune.low;\n"
    "    const tl = Number.isFinite(lvT) ? Math.min(4, Math.max(0, lvT)) : 1;\n",
    "    const lvT = tune.low;\n"
    "    const tl = Number.isFinite(lvT) ? Math.min(4, Math.max(0, lvT)) : 1;\n"
    "    const evT = tune.enhance;\n"
    "    const te = Number.isFinite(evT) ? Math.min(2, Math.max(0, evT)) : 0;\n",
    'update tune.enhance read',
)
sub(
    "      u.uShowProg.value = pg;\n"
    "    }\n\n"
    "    const on = lvl > 0.004;\n",
    "      u.uShowProg.value = pg;\n"
    "      u.uEnhance.value = te;\n"
    "    }\n\n"
    "    const on = lvl > 0.004;\n",
    'update uEnhance write',
)
sub(
    "    counts.program = pg;\n"
    "  }\n\n"
    "  // Program argument parser (v3, setShow v2)",
    "    counts.program = pg;\n"
    "    counts.enhance = te;\n"
    "  }\n\n"
    "  // Program argument parser (v3, setShow v2)",
    'counts.enhance update',
)

# ── 10. setEnhance helper + dispose reset + return keys ─────────────────────────────────────
sub(
    "  function setPixelRatio(pr) {\n",
    "  // setEnhance(v) — v4 convenience setter for tune.enhance (clamped 0..2; zero allocation).\n"
    "  // Writes uEnhance immediately; update() also re-syncs from tune.enhance every frame.\n"
    "  function setEnhance(v) {\n"
    "    if (disposed) return;\n"
    "    if (Number.isFinite(v)) tune.enhance = Math.min(2, Math.max(0, v));\n"
    "    const e = Number.isFinite(tune.enhance) ? Math.min(2, Math.max(0, tune.enhance)) : 0;\n"
    "    for (let i = 0; i < 6; i++) materials[i].uniforms.uEnhance.value = e;\n"
    "    counts.enhance = e;\n"
    "  }\n\n"
    "  function setPixelRatio(pr) {\n",
    'setEnhance helper',
)
sub(
    "    counts.level = 0;\n"
    "    counts.lowLevel = 0;\n"
    "  }\n\n"
    "  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, setProgram, show, tune, lowPoses: SKY_HOLO_LOW_POSES };\n",
    "    counts.level = 0;\n"
    "    counts.lowLevel = 0;\n"
    "    counts.enhance = 0;\n"
    "  }\n\n"
    "  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, setProgram, setEnhance, show, tune, lowPoses: SKY_HOLO_LOW_POSES, motifs: SKY_HOLO_MOTIFS, version: 4 };\n",
    'return keys + dispose',
)

open(DST, 'w', encoding='utf-8').write(text)
out_sha = hashlib.sha256(text.encode('utf-8')).hexdigest()
print(f'wrote {DST} ({len(text)} bytes, {text.count(chr(10)) + 1} lines, sha256 {out_sha})')
