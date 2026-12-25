#!/usr/bin/env python3
"""m7 (R9) deterministic builder: scripts/baseline_r8_environment.js -> out/environment.js.

Every edit is an exact, once-only string replacement; the script asserts each one applies once
and writes out/environment.js. Re-running is byte-deterministic (sha256 in REPORT.md).

Usage: PYTHONHASHSEED=0 python3 scripts/build_v3.py
"""
import hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'baseline_r8_environment.js')
DST = os.path.join(OUT, 'out', 'environment.js')

text = open(SRC, encoding='utf-8').read()

def sub(old, new):
    global text
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'replacement matched {n} times (want 1):\n{old[:160]}...')
    text = text.replace(old, new)

# ── 1. header constants: NIGHT_SKY x0.75, NIGHT_FOG deepened ────────────────────────────────
sub("""// Night hemisphere: cyan-blue sky above, magenta-violet city glow bouncing from below.
// R8: horizon colour lifted ~11 % (0.085,0.185,0.38 -> 0.095,0.205,0.415) so the sky glow still
// reads above the thinner night fog; hue stays cyan-blue.
const NIGHT_SKY = new THREE.Color(0.095, 0.205, 0.415);
const NIGHT_GROUND = new THREE.Color(0.16, 0.045, 0.155);
// Night fog: deep indigo / blue-violet so the 500-900 m megastructures read as hazy silhouettes.
// R8: still indigo-violet, nudged toward deep blue (G>R so it no longer leans magenta, B +8 %):
// linear (0.040,0.036,0.122) -> (0.035,0.043,0.132), sRGB #383562 -> #353A66.
const NIGHT_FOG = new THREE.Color(0.035, 0.043, 0.132);
""",
"""// Night hemisphere: cyan-blue sky above, magenta-violet city glow bouncing from below.
// R8 lifted the horizon colour ~11 % (0.085,0.185,0.38 -> 0.095,0.205,0.415); the R9 real-display
// screenshots still read too bright and too blue, so the whole colour is pulled back to 0.75x R8:
// (0.095,0.205,0.415) * 0.75 = (0.07125,0.15375,0.31125). Hue stays cyan-blue, luma 0.1968 ->
// 0.1476 (-25 %).
const NIGHT_SKY = new THREE.Color(0.07125, 0.15375, 0.31125);
const NIGHT_GROUND = new THREE.Color(0.16, 0.045, 0.155);
// Night fog: deep indigo / blue-violet so the 500-900 m megastructures read as hazy silhouettes.
// R8 was (0.035,0.043,0.132) (#353A66); R9 deepens the night haze ~20 % in luminance to
// (0.028,0.034,0.105) (#2F345B) so the fog itself stops lifting the night toward blue-grey.
const NIGHT_FOG = new THREE.Color(0.028, 0.034, 0.105);
""")

# ── 2. FOG_NIGHT 0.00095 -> 0.00105 (dusk/day anchors unchanged) ─────────────────────────────
sub("""// FogExp2 transmittance is exp(-(d*rho)^2). Anchors (measured table in REPORT.md), R8:
//   night 0.00095 -> 20.2 % at 500 m, 45.5 % at 820 m, 66.4 % at 1100 m
//   dusk  0.00175 -> 53.5 % at 500 m
//   day   0.00280 -> 9.1 % at 110 m
// (R7 was night 0.00130 / dusk 0.00205 / day 0.00300.)
const FOG_NIGHT = 0.00095, FOG_DUSK = 0.00175, FOG_DAY = 0.00280;
""",
"""// FogExp2 transmittance is exp(-(d*rho)^2). Anchors (measured table in REPORT.md), R9:
//   night 0.00105 -> 1.3 % at 110 m, 24.1 % at 500 m, 52.4 % at 820 m, 73.7 % at 1100 m
//   dusk  0.00175 -> 53.5 % at 500 m   (unchanged from R8)
//   day   0.00280 -> 9.1 % at 110 m    (unchanged from R8)
// (R8 was night 0.00095 -> 20.2 / 45.5 / 66.4 %.) R9 thickens the night haze inside the WP range
// 0.00105-0.00125 by taking its low end: under the squared FogExp2 law 72 % at 1100 m is exactly
// rho 0.001026, so the low end stays 1.7 pp from that cap while 0.00125 would be 84.9 %;
// tune.fogScale = 0.976 reaches the 72 % cap without editing code.
const FOG_NIGHT = 0.00105, FOG_DUSK = 0.00175, FOG_DAY = 0.00280;
""")

# ── 3. new module constants: flash target + tune fallback ────────────────────────────────────
sub("""const FILL_MAGENTA = new THREE.Color(1.0, 0.10, 0.62);
const FILL_CYAN = new THREE.Color(0.06, 0.82, 1.0);
""",
"""const FILL_MAGENTA = new THREE.Color(1.0, 0.10, 0.62);
const FILL_CYAN = new THREE.Color(0.06, 0.82, 1.0);
// R9 lightning flash: the fog colour is pulled toward this cool white by 0.5*flash (half way at
// flash = 1), applied after tune.fogColorMul. Linear RGB working space.
const FLASH_COOL = new THREE.Color(0.78, 0.84, 1.0);
// R9 runtime tuning defaults (see `this.tune` in the constructor). Frozen fallback used when a
// caller replaces `env.tune` wholesale or a key is missing / not a finite number.
const DEFAULT_TUNE = Object.freeze({ nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1 });
const tuneOr = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : 1);
""")

# ── 4. class doc note + constructor fields ───────────────────────────────────────────────────
sub("""// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
export class Environment {
""",
"""// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
// R9: night-light convergence (hemi/amb/fills/NIGHT_SKY pulled down), thicker + deeper night fog
// (FOG_NIGHT 0.00095 -> 0.00105, NIGHT_FOG (0.028,0.034,0.105)), runtime `tune` multipliers and
// an external `flash` input for lightning. Public surface and the 15 state keys are unchanged;
// state / sun / moonDir / sky.setSun(...) stay bit-identical to R8 at the default knobs.
export class Environment {
""")

sub("""    this.sunShade = 0;
    this.moonDir = new THREE.Vector3(0, 1, 0);
    this.state = {
""",
"""    this.sunShade = 0;
    this.moonDir = new THREE.Vector3(0, 1, 0);
    // R9 runtime tune knobs, read every frame (mutate in place; zero allocation):
    //   nightHemi  scales the night hemisphere term  (nightF * 0.55 * nightHemi)
    //   nightAmb   scales the night ambient term     (nightF * 0.28 * nightAmb)
    //   fillScale  scales both neon counter-fills    (0.55 / 0.42 * rimF * fillScale)
    //   fogScale   scales the final fog density      (clear schedule + storm additive)
    //   fogColorMul scales the fog colour            (also clear colour + storm-tinted light colours)
    // All default to 1 = the shipped R9 night; the knobs are applied fresh each frame (never
    // accumulated), so resetting them restores the baseline bit for bit.
    this.tune = { nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1 };
    // R9 lightning input: external systems (m3 thunder_lightning) write `env.flash = 0..1` each
    // frame; update() reads it and never writes it back. hemi/amb/fills are multiplied by
    // (1 + 0.8*flash) and the fog colour is lerped 0.5*flash toward cool white. 0 = no flash.
    this.flash = 0;
    this.state = {
""")

# ── 5. update(): read tune/flash (plain number reads, zero allocation) ───────────────────────
sub("""  update(dt, focus, elapsed, renderer, viewDir) {
    if (this.cycleOn && !this.dayHold) this.dayT = (this.dayT + dt / this.dayLength) % 1;
""",
"""  update(dt, focus, elapsed, renderer, viewDir) {
    if (this.cycleOn && !this.dayHold) this.dayT = (this.dayT + dt / this.dayLength) % 1;
    // R9 tune/flash inputs: plain number reads, no allocation, nothing added to `state`.
    // tuneOr() falls back to 1 for a missing / non-finite key; flash is clamped to [0, 1].
    const tune = this.tune || DEFAULT_TUNE;
    const tnHemi = tuneOr(tune.nightHemi), tnAmb = tuneOr(tune.nightAmb);
    const tnFill = tuneOr(tune.fillScale), tnFog = tuneOr(tune.fogScale);
    const tnFogCol = tuneOr(tune.fogColorMul);
    const fRaw = this.flash;
    const flash = typeof fRaw === 'number' && Number.isFinite(fRaw) ? (fRaw <= 0 ? 0 : fRaw >= 1 ? 1 : fRaw) : 0;
""")

# ── 6. neon fills: 0.95/0.72 -> 0.55/0.42, scaled by tune.fillScale ─────────────────────────
sub("""    this.fillMagenta.intensity = 0.95 * rimF;   // 0.95 at full night (R8: was 0.80; spec 0.8-1.0)
    this.fillCyan.intensity = 0.72 * rimF;      // 0.72 at full night (R8: was 0.60; spec 0.65-0.85)
""",
"""    // R9 night-light convergence: real-display night frames read too bright / too blue, so the
    // two rim fills come down to 0.55 / 0.42 at full night (R8: 0.95 / 0.72); tune.fillScale
    // scales both together.
    this.fillMagenta.intensity = 0.55 * rimF * tnFill;   // 0.55 at full night
    this.fillCyan.intensity = 0.42 * rimF * tnFill;      // 0.42 at full night
""")

# ── 7. hemi/amb night terms + flash multiplier ──────────────────────────────────────────────
sub("""    // R8: night hemi +0.06 (0.90 -> 0.96, 2.30 -> 2.36 at full night) to keep the near-ground
    // readable with the thinner air; day/dusk/storm formulas untouched.
    this.hemi.intensity = THREE.MathUtils.lerp(1.40, 1.53, dayF) * (1 + stormMix * 0.18) + nightF * 0.96;
""",
"""    // R9: night hemi term 0.96 -> 0.55 (2.36 -> 1.95 at full night, x0.83): with the thinner R8
    // night air the real-display ground was lifted by the blue sky fill; day/dusk/storm formulas
    // untouched; tune.nightHemi scales the night term only.
    this.hemi.intensity = THREE.MathUtils.lerp(1.40, 1.53, dayF) * (1 + stormMix * 0.18) + nightF * 0.55 * tnHemi;
""")

sub("""    // R8: night ambient +0.05 (0.45 -> 0.50, 0.61 -> 0.66 at full night); day/dusk/storm unchanged.
    this.amb.intensity = 0.16 + dayF * 0.08 + nightF * 0.50 + stormMix * 0.1;
    this.fill.intensity = 0.37 + 0.12 * dayF;
    this.hemi.intensity += this.sunShade * dayF * 0.18;
    this.amb.intensity += this.sunShade * dayF * 0.04;
""",
"""    // R9: night ambient term 0.50 -> 0.28 (0.66 -> 0.44 at full night, x0.67); day/dusk/storm
    // unchanged; tune.nightAmb scales the night term only.
    this.amb.intensity = 0.16 + dayF * 0.08 + nightF * 0.28 * tnAmb + stormMix * 0.1;
    this.fill.intensity = 0.37 + 0.12 * dayF;
    this.hemi.intensity += this.sunShade * dayF * 0.18;
    this.amb.intensity += this.sunShade * dayF * 0.04;
    // R9 lightning flash: external `this.flash` in 0..1 lifts hemi, ambient and the fills (the
    // plain fill + both neon rims) by (1 + 0.8*flash); the sun key, `state` and the sky.setSun
    // args stay untouched. The branch is skipped at flash = 0 so the rig stays bit-identical.
    if (flash > 0) {
      const fl = 1 + 0.8 * flash;
      this.hemi.intensity *= fl;
      this.amb.intensity *= fl;
      this.fill.intensity *= fl;
      this.fillMagenta.intensity *= fl;
      this.fillCyan.intensity *= fl;
    }
""")

# ── 8. fog comment + fogColorMul / flash lerp ───────────────────────────────────────────────
sub("""    // The clear-air density schedule blends three anchors on dayF/duskF (R8):
    //   day 0.00280, dusk 0.00175, night 0.00095
    // (FogExp2: T = exp(-(d*rho)^2) — at night 20.2 % at 500 m, 45.5 % at 820 m and 66.4 % at
    // 1100 m, so the 500-900 m megastructures stay readable; at day 9.1 % at 110 m;
    // dusk 53.5 % at 500 m.)
""",
"""    // The clear-air density schedule blends three anchors on dayF/duskF (R9):
    //   day 0.00280, dusk 0.00175, night 0.00105
    // (FogExp2: T = exp(-(d*rho)^2) — at night 1.3 % at 110 m, 24.1 % at 500 m, 52.4 % at 820 m
    // and 73.7 % at 1100 m, so the 500-900 m megastructures stay readable; at day 9.1 % at
    // 110 m; dusk 53.5 % at 500 m. Dusk/day anchors are unchanged from R8.)
""")

sub("""    fogC.lerp(this._c.dust, stormMix * 0.89);
    this.fog.color.copy(fogC);
""",
"""    fogC.lerp(this._c.dust, stormMix * 0.89);
    // R9 tune.fogColorMul scales the fog colour (and with it the clear colour and the storm-tinted
    // hemi/ambient colours below); flash then pulls the fog 0.5*flash toward cool white. At the
    // defaults (fogColorMul 1, flash 0) both branches are skipped -> colour bit-identical to R8.
    if (tnFogCol !== 1) fogC.multiplyScalar(tnFogCol);
    if (flash > 0) fogC.lerp(FLASH_COOL, 0.5 * flash);
    this.fog.color.copy(fogC);
""")

sub("""    this.fog.density += column * 0.015 + stormMix * 0.011;
    renderer.setClearColor(fogC, 1);
""",
"""    this.fog.density += column * 0.015 + stormMix * 0.011;
    // R9 tune.fogScale multiplies the final density (clear schedule + storm additive); at the
    // default 1 the branch is skipped and the dusk / day / storm densities stay bit-identical
    // to R8 (the night storm total shifts only by the night anchor delta, +0.0001).
    if (tnFog !== 1) this.fog.density *= tnFog;
    renderer.setClearColor(fogC, 1);
""")

os.makedirs(os.path.dirname(DST), exist_ok=True)
with open(DST, 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)
print('wrote', DST, len(text.encode('utf-8')), 'bytes')
print('sha256', hashlib.sha256(text.encode('utf-8')).hexdigest())
