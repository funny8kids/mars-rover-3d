#!/usr/bin/env python3
"""Build out/post.js (Round 11 post v5) from src/fx/post.js (R10 post v4) with exact anchors.

Every anchor must occur exactly once in the R10 source; the script fails loudly otherwise.
Run from the repo root:  python3 .ultramath/smy3piz6g/m3/scripts/build_v5.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
SRC = os.path.join(REPO, 'src', 'fx', 'post.js')
DST = os.path.join(ROOT, 'out', 'post.js')

R10_SHA = 'a8ed3138634d48e179d5cd5856f5177f21d7b8cf1fd2c98c292f15003b747c3c'


def sub_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'anchor {label!r} occurs {n} times (expected 1)')
    return text.replace(old, new, 1)


def main():
    raw = open(SRC, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != R10_SHA:
        raise SystemExit(f'src/fx/post.js sha {sha} != expected R10 sha {R10_SHA}')
    t = raw.decode('utf-8')

    # ── A. header ───────────────────────────────────────────────────────────────────────────────
    A_OLD = '// RED STARBASE · Round 10 "Rainy Night Showcase" — cyberpunk night-city post chain, v4.\n'
    A_NEW = '''// RED STARBASE · Round 11 "Finale · Skyline Balance" — cyberpunk night-city post chain, v5.
//
// v5 is the R10 chain (pass list, render targets, anamorphic pass, bloom untouched, all 41 R10
// uniforms and their defaults) with ONE new night-only block: the top-band roll-off that trims the
// upper third of the frame to bring T/B down while keeping bright emitters, and leaves day and
// dusk bit-identical (its derived gate is exactly 0 there). The public surface is still
// createPost() -> { composer, bloom, ssao, final, fxaa, setSize }. final.uniforms grows 41 -> 44
// (+3: uTopAmt derived, uTopW and uTopHiW tuners). Zero new passes, zero new render targets, zero
// new texture taps (FINAL stays at 11 texture2D calls).
//
// R11 change (work package m3):
//  6. Night top-band roll-off (R11). Derived uniform uTopAmt = cyberTopRolloffAmount(night, storm):
//     exactly 0 by day and dusk (uNight < 0.30 -> 0) and 0 inside a storm (the dust wall keeps its
//     own height and the storm median is not charged for the clear-night roll-off), 0.60 at clear
//     night (TOP_ROLLOFF.base). Tuner uTopW (default 1, clamp 0..2.5, 0 = off => R10 night
//     bit-exact) scales it. Where active the block multiplies the upper frame by a smooth vertical
//     weight (uv.y 0.50 -> 0.98), adds a soft top-corner vignette (+22%), protects bright emitters
//     through a max-channel highlight shoulder (0.35..1.30 linear, keeps up to 85%, uTopHiW default
//     1 scales it) and blends the rolled-off energy toward 1.5x the R10 toe floor (0.0180, 0.0162,
//     0.0117) instead of zero so the dark upper sky does not crush. Measured on the R10 final
//     frames with the CPU inverse-ACES model (scripts/predict_v5.py): T/B start/hub/site_e
//     1.503/1.556/1.465 -> 1.125/1.116/1.118, six-view mean 50.35 -> 45.62, median mean 43.82 ->
//     41.22, B/R mean 1.817 -> 1.848, dark% max 2.31%; day/dusk delta 0.0000007 (float round-trip).
//
// R10 history kept below.
'''
    t = sub_once(t, A_OLD, A_NEW, 'header')

    # ── B. TOP_ROLLOFF + cyberTopRolloffAmount after LIGHTNING_GLARE ───────────────────────────
    B_OLD = '''export const LIGHTNING_GLARE = Object.freeze({
  haloGain: 0.22, base: 0.005, sky: 0.015, radial: 0.020, lum: 0.010, maxGlare: 2.5,
});
'''
    B_NEW = B_OLD + '''
// ── Round 11 night top-band roll-off ────────────────────────────────────────────────────────────
// The R10 real frames put ~83% of the top third's luminance on towers + fog + bloom, not the sky
// dome, so the post chain gets its own vertical lever. One derived uniform + two tuners:
//  * uTopAmt  derived per frame: exactly 0 by day and dusk (night gate smoothstep(0.30, 0.85)),
//             faded to 0 inside a storm (smoothstep(0.25, 0.75, storm) -> 0) so the dust wall keeps
//             its own height and the storm median is untouched, 0.60 at clear night
//             (TOP_ROLLOFF.base, same "derived weight" convention as cyberAnamorphicStrength).
//  * uTopW    tuner (default 1.0): multiplies uTopAmt; clamp 0..2.5 in the shader. 0 disables the
//             block so the night frame is bit-identical to R10; 2.5 saturates maxRoll (0.90).
//  * uTopHiW  tuner (default 1.0): scales the highlight-shoulder protection of bright emitters
//             (0 = no protection, neon dims with the skyline; 2 = stronger; clamp 0..2).
// Shape constants (mirrored verbatim in the FINAL shader, pinned by the selftest):
//  * vertical weight smoothstep(0.50, 0.98, uv.y): ~0 on the horizon band, ~70% mean over the top
//    third, 1 at the top edge;
//  * soft top-corner ellipse (x*1.10, y-0.38) smoothstep(0.56, 0.92) adds +22% at the corners;
//  * highlight shoulder on the max channel: smoothstep(0.35, 1.30, peak) keeps up to 85% of the
//    pixel (neon signs, stars and firework cores stay lit), so the block touches fog/towers most;
//  * pedestal: rolled-off energy is blended toward 1.5x the R10 toe floor (R10 TONE_CLOSURE.toeFloor
//    (0.0120, 0.0108, 0.0078) -> (0.0180, 0.0162, 0.0117)) instead of black, so the already dark
//    upper sky does not crush (R10 hub dark% 0.7 -> stays at 2.3 at the default).
// No texture tap, no pass, no render target: the mask is analytic in uv and the emitter peak.
export const TOP_ROLLOFF = Object.freeze({
  y0: 0.50, y1: 0.98,
  corner: 0.22, cornerX: 1.10, cornerY: 0.38, cornerR0: 0.56, cornerR1: 0.92,
  shoulderLo: 0.35, shoulderHi: 1.30, shoulderKeep: 0.85,
  pedestal: Object.freeze([0.0180, 0.0162, 0.0117]),
  base: 0.60, maxRoll: 0.90, maxW: 2.5, maxHiW: 2.0,
});

// Derived weight of the R11 top-band roll-off: 0 by day and dusk, 0 in a storm, TOP_ROLLOFF.base at
// clear night. Clamped and NaN-safe like the other cyber curves.
export function cyberTopRolloffAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return TOP_ROLLOFF.base * smooth01(0.30, 0.85, n) * (1 - smooth01(0.25, 0.75, s));
}
'''
    t = sub_once(t, B_OLD, B_NEW, 'TOP_ROLLOFF export')

    # ── C. syncCyber: derived + heal tuners ─────────────────────────────────────────────────────
    C_OLD = '''  u.uLightW.value = finiteWeight(u.uLightW.value);
  // uLightning is caller-owned (main.js writes env.flash): heal NaN/negative only, keep a tuned
'''
    C_NEW = '''  u.uLightW.value = finiteWeight(u.uLightW.value);
  // R11 top-band roll-off: derived gate + two tuner weights (same heal-only rule as R9/R10 tuners).
  u.uTopAmt.value = cyberTopRolloffAmount(night, storm);
  u.uTopW.value = finiteWeight(u.uTopW.value);
  u.uTopHiW.value = finiteWeight(u.uTopHiW.value);
  // uLightning is caller-owned (main.js writes env.flash): heal NaN/negative only, keep a tuned
'''
    t = sub_once(t, C_OLD, C_NEW, 'syncCyber')

    # ── D. FINAL uniform block: +3 keys after uLightW ───────────────────────────────────────────
    D_OLD = '''    uLightW: { value: 1.0 }, // tuner: scales the lightning glare; 0 switches it off
  },'''
    D_NEW = '''    uLightW: { value: 1.0 }, // tuner: scales the lightning glare; 0 switches it off
    // ── Round 11 night top-band roll-off ──
    uTopAmt: { value: 0 }, // derived: 0 by day/dusk/storm, 0.60 clear night (cyberTopRolloffAmount)
    uTopW: { value: 1.0 }, // tuner: scales the roll-off (clamp 0..2.5; 0 = off = R10 night bit-exact)
    uTopHiW: { value: 1.0 }, // tuner: scales the highlight-shoulder protection (clamp 0..2; 0 = none)
  },'''
    t = sub_once(t, D_OLD, D_NEW, 'FINAL uniforms')

    # ── E. shader uniform declaration ───────────────────────────────────────────────────────────
    E_OLD = 'uniform float uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW;\n'
    E_NEW = E_OLD + 'uniform float uTopAmt, uTopW, uTopHiW;\n'
    t = sub_once(t, E_OLD, E_NEW, 'shader uniform decl')

    # ── F. shader block before the vignette ─────────────────────────────────────────────────────
    F_OLD = '''  // R10-LIGHTNING-END
  // vignette - stronger for more cinematic feel
'''
    F_NEW = '''  // R10-LIGHTNING-END
  // R11-TOP-BEGIN  Night top-band roll-off (R11, m3). uTopAmt is derived on the CPU from
  // uNight/uStorm (exactly 0 by day and dusk, 0 in a storm, 0.60 at clear night) and uTopW
  // (default 1, 0 = off) scales it, so the whole block is skipped at topAmt <= 1e-4: day and dusk
  // run the exact R10 arithmetic. Purely procedural, ZERO texture taps (FINAL stays at 11):
  //  1. vertical weight: smooth ramp uv.y 0.50 -> 0.98 (mean ~70% over the top third);
  //  2. soft top-corner vignette: ellipse pinned to the top edge, +22% at the corners;
  //  3. highlight shoulder: max channel above 0.35..1.30 linear keeps up to 85% of its value
  //     (uTopHiW scales the protection) so neon signs, stars and firework cores stay lit;
  //  4. pedestal: the rolled-off energy blends toward 1.5x the R10 toe floor instead of zero,
  //     so the already-dark upper sky does not crush.
  float topAmt = uTopAmt * clamp(uTopW, 0.0, 2.5);
  if (topAmt > 0.0001){
    float topV = smoothstep(0.50, 0.98, uv.y);
    vec2 topC2 = vec2((uv.x - 0.5) * 1.10, uv.y - 0.38);
    float topCv = smoothstep(0.56, 0.92, length(topC2));
    float topMask = topV * (1.0 + 0.22 * topCv);
    float topPeak = max(col.r, max(col.g, col.b));
    float topKeep = clamp(smoothstep(0.35, 1.30, topPeak) * clamp(uTopHiW, 0.0, 2.0), 0.0, 1.0);
    float topRoll = clamp(topAmt * topMask, 0.0, 0.90) * (1.0 - 0.85 * topKeep);
    col = col * (1.0 - topRoll) + vec3(0.0180, 0.0162, 0.0117) * topRoll;
  }
  // R11-TOP-END
  // vignette - stronger for more cinematic feel
'''
    t = sub_once(t, F_OLD, F_NEW, 'FINAL top block')

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, 'wb') as f:
        f.write(t.encode('utf-8'))
    out_sha = hashlib.sha256(t.encode('utf-8')).hexdigest()
    lines = t.count('\n')
    print(f'wrote {DST}')
    print(f'lines={lines} bytes={len(t.encode("utf-8"))} sha256={out_sha}')


if __name__ == '__main__':
    main()
