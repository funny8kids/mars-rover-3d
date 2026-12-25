#!/usr/bin/env python3
"""Deterministic generator: frozen R9 src/world/environment.js -> out/environment.js (v4).

Every replacement must match the baseline exactly once (asserted), so the v4 file is a
provable, minimal edit of the shipped R9 module. Usage:
    PYTHONHASHSEED=0 python3 scripts/build_v4.py
"""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
BASE = os.path.join(HERE, "baseline_r9_environment.js")
OUT = os.path.join(MEMBER, "out", "environment.js")

with open(BASE, "r", encoding="utf-8") as f:
    src = f.read()

EDITS = []


def edit(old, new):
    EDITS.append((old, new))


# ── 1. palette constants + tune defaults ─────────────────────────────────────────────────────
edit(
"""// Cold cyan-white moonlight (was a medium blue 0.365 / 0.585 / 0.86).
const MOONLIGHT = new THREE.Color(0.56, 0.80, 1.0);
// Night hemisphere: cyan-blue sky above, magenta-violet city glow bouncing from below.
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
// Night ambient is pulled from the fog toward this cold blue-violet (R8: slightly deeper blue).
const AMBIENT_COOL = new THREE.Color(0.070, 0.110, 0.250);
const HIGH_SUN = new THREE.Color(1.0, 0.845, 0.68);
const DAY_SKY = new THREE.Color(0.35, 0.56, 0.76);
// Dusk: magenta-amber fog and a matching violet-magenta hemisphere, with a rose-magenta sun.
const DUSK_FOG = new THREE.Color(0.56, 0.16, 0.23);
const DUSK_SKY = new THREE.Color(0.50, 0.19, 0.40);
const DUSK_GROUND = new THREE.Color(0.30, 0.11, 0.14);
const DUSK_SUN = new THREE.Color(1.0, 0.30, 0.48);
// Dust storms at night read smoky violet-magenta instead of cold ochre.
const STORM_NIGHT = new THREE.Color(0.16, 0.065, 0.15);
// Shadowless neon counter-fills: magenta from the afterglow side (opposite the key) and cyan
// 40 degrees off the anti-key, both scaled by nightF. Never cast shadows.
const FILL_MAGENTA = new THREE.Color(1.0, 0.10, 0.62);
const FILL_CYAN = new THREE.Color(0.06, 0.82, 1.0);
// R9 lightning flash: the fog colour is pulled toward this cool white by 0.5*flash (half way at
// flash = 1), applied after tune.fogColorMul. Linear RGB working space.
const FLASH_COOL = new THREE.Color(0.78, 0.84, 1.0);
// R9 runtime tuning defaults (see `this.tune` in the constructor). Frozen fallback used when a
// caller replaces `env.tune` wholesale or a key is missing / not a finite number.
const DEFAULT_TUNE = Object.freeze({ nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1 });
const tuneOr = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : 1);
""",
"""// R9 cold cyan-white moonlight. R10 keeps it as the `nightKeyWarm = 0` cool reference (bit-parity
// for sun/moon/sky.setSun over the 24-point dayT grid); tune.nightKeyWarm blends the night key
// toward MOONLIGHT_WARM. At the night sun the blue channel runs 0.963 -> 0.583 (keyB x0.605,
// B/R 1.65 -> 0.64); nightKeyWarm 0.5 lands on keyB ~0.80 (the m14 `warm1` lever: 0.78),
// 1.0 on keyB ~0.61 (the m14 `warm2` lever: 0.60).
const MOONLIGHT = new THREE.Color(0.56, 0.80, 1.0);
const MOONLIGHT_WARM = new THREE.Color(0.90, 0.80, 0.60);
// Night hemisphere: violet-blue sky above, magenta-violet city glow bouncing from below.
// R9 was (0.07125,0.15375,0.31125): luma 0.14758, B/R 4.37. R10 de-colds the night (WP: B/R
// <= 2.1) by trading red for blue at constant luma: (0.105,0.150,0.250) -> luma 0.14765
// (-0.0 %), B/R 2.38. tune.nightKeyWarm blends further to NIGHT_SKY_WARM: at full night the
// blue channel runs 0.250 -> 0.180 (hemiB x0.72), so 0.5 lands on hemiB ~0.86 (m14 warm1: 0.85).
const NIGHT_SKY = new THREE.Color(0.105, 0.150, 0.250);
const NIGHT_SKY_WARM = new THREE.Color(0.150, 0.150, 0.180);
// R9 was (0.16,0.045,0.155) luma 0.0774 -> R10 lifts the bounce ~22 % ("提底"):
// (0.185,0.062,0.150) luma 0.0945, B/R 0.97 -> 0.81.
const NIGHT_GROUND = new THREE.Color(0.185, 0.062, 0.150);
// Night fog: warm violet indigo. R9 was (0.028,0.034,0.105) luma 0.03785, B/R 3.75; R10 trades
// blue for red at ~constant luma: (0.038,0.036,0.078) luma 0.03952 (+4.4 %), B/R 2.05. The far
// plain / haze that used to pull the whole night frame cold now reads violet instead of cyan-blue.
const NIGHT_FOG = new THREE.Color(0.038, 0.036, 0.078);
// Night ambient is pulled from the fog toward this warm violet (R9: 0.070,0.110,0.250 luma
// 0.1116 B/R 3.57; R10: 0.100,0.110,0.205 luma 0.1147 +2.8 %, B/R 2.05).
const AMBIENT_COOL = new THREE.Color(0.100, 0.110, 0.205);
const HIGH_SUN = new THREE.Color(1.0, 0.845, 0.68);
const DAY_SKY = new THREE.Color(0.35, 0.56, 0.76);
// Dusk: magenta-amber fog and a matching violet-magenta hemisphere, with a rose-magenta sun.
const DUSK_FOG = new THREE.Color(0.56, 0.16, 0.23);
const DUSK_SKY = new THREE.Color(0.50, 0.19, 0.40);
const DUSK_GROUND = new THREE.Color(0.30, 0.11, 0.14);
const DUSK_SUN = new THREE.Color(1.0, 0.30, 0.48);
// Dust storms at night read smoky violet-magenta instead of cold ochre.
const STORM_NIGHT = new THREE.Color(0.16, 0.065, 0.15);
// Shadowless neon counter-fills: magenta from the afterglow side (opposite the key) and cyan
// 40 degrees off the anti-key, both scaled by nightF. Never cast shadows.
// R9 day/dusk reference colours (kept as the nightF = 0 endpoint so day/dusk stay bit-identical).
const FILL_MAGENTA = new THREE.Color(1.0, 0.10, 0.62);
const FILL_CYAN = new THREE.Color(0.06, 0.82, 1.0);
// R10 night base palette: warms both ~10 % in blue while keeping the magenta/cyan identity
// ((1.0,0.14,0.56) B/R 0.56 and (0.10,0.82,0.94) B/R 9.4); blended in by nightF each frame.
// tune.nightFillWarm blends further to FILL_MAGENTA_WARM / FILL_CYAN_WARM AND tilts the fill
// balance warm: magenta x(1+0.30*w) / cyan x(1-0.40*w) -> at 1.0 exactly x1.30 / x0.60
// (the m14 `fillRatio` lever: fillCyan 0.60 / fillMag 1.30).
const FILL_MAGENTA_NIGHT = new THREE.Color(1.0, 0.14, 0.56);
const FILL_MAGENTA_WARM = new THREE.Color(1.0, 0.24, 0.44);
const FILL_CYAN_NIGHT = new THREE.Color(0.10, 0.82, 0.94);
const FILL_CYAN_WARM = new THREE.Color(0.20, 0.82, 0.84);
// R9 lightning flash: the fog colour is pulled toward this cool white by 0.5*flash (half way at
// flash = 1), applied after tune.fogColorMul. Linear RGB working space.
const FLASH_COOL = new THREE.Color(0.78, 0.84, 1.0);
// R10 storm-night compensation (tune.stormLift, default 1). R9 storm night (dayT 0.02,
// pinStorm front -80, stormF 0.9274) measured median 30.4/255 against the R10 target >= 38.
// At nightF = 1 the storm fog colour (rho 0.022 -> ~96 % of the frame past 80 m) is multiplied
// by (1 + 0.62 * stormF) and hemi/amb/plain fill/neon fills by (1 + 0.32 * stormF): at the
// measured stormF 0.9274 -> fog x1.575, lights x1.297 (linear-scale model on the R9 storm
// frame: median 30.4 -> 39.4 full fog, 38.8 at 90 % fog fraction; target >= 38). Gated by
// nightF * stormF, so day and dusk storms stay bit-identical to R9.
const STORM_LIFT_FOG = 0.62;
const STORM_LIFT_LIGHT = 0.32;
// R10 runtime tuning defaults (see `this.tune` in the constructor). Frozen fallback used when a
// caller replaces `env.tune` wholesale or a key is missing / not a finite number. The original
// R9 five keys default to 1 (bit-parity at the defaults); nightKeyWarm / nightFillWarm default
// to 0 (R9 cool key / the v4 fill palette) and stormLift defaults to 1 (nominal compensation).
const DEFAULT_TUNE = Object.freeze({
  nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,
  nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,
});
const tuneOr = (v, d = 1) => (typeof v === 'number' && Number.isFinite(v) ? v : d);
""",
)

# ── 2. class summary comment + instance doc ────────────────────────────────────────────────
edit(
"""// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
// R9: night-light convergence (hemi/amb/fills/NIGHT_SKY pulled down), thicker + deeper night fog
// (FOG_NIGHT 0.00095 -> 0.00105, NIGHT_FOG (0.028,0.034,0.105)), runtime `tune` multipliers and
// an external `flash` input for lightning. Public surface and the 15 state keys are unchanged;
// state / sun / moonDir / sky.setSun(...) stay bit-identical to R8 at the default knobs.
""",
"""// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
// R9: night-light convergence (hemi/amb/fills/NIGHT_SKY pulled down), thicker + deeper night fog
// (FOG_NIGHT 0.00095 -> 0.00105, NIGHT_FOG (0.028,0.034,0.105)), runtime `tune` multipliers and
// an external `flash` input for lightning.
// R10: night de-cold (warm NIGHT_SKY / NIGHT_FOG / AMBIENT_COOL / NIGHT_GROUND / FILL_* at
// ~constant luma, B/R down 12-15 % in the upward light basis), color-temperature knobs
// tune.nightKeyWarm / tune.nightFillWarm, storm-night fog+light lift tune.stormLift (median
// 30.4 -> >= 38), and the fog density/colour recommendation table in REPORT.md. Public surface
// and the 15 state keys are unchanged; at the default tune state / sun / moonDir /
// sky.setSun(...) stay bit-identical to R9 over the 24-point dayT grid, and day/dusk stay
// bit-identical everywhere (all R10 palette changes weight by nightF / stormF).
""",
)

# ── 3. constructor scratch + tune + fill-warm latch ─────────────────────────────────────────
edit(
"""    this._c = { sky: new THREE.Color(), fog: new THREE.Color(), sun: new THREE.Color(), dust: new THREE.Color() };
""",
"""    this._c = {
      sky: new THREE.Color(), skyWarm: new THREE.Color(), fog: new THREE.Color(), sun: new THREE.Color(),
      moon: new THREE.Color(), dust: new THREE.Color(),
    };
""",
)

edit(
"""    // R9 runtime tune knobs, read every frame (mutate in place; zero allocation):
    //   nightHemi  scales the night hemisphere term  (nightF * 0.55 * nightHemi)
    //   nightAmb   scales the night ambient term     (nightF * 0.28 * nightAmb)
    //   fillScale  scales both neon counter-fills    (0.55 / 0.42 * rimF * fillScale)
    //   fogScale   scales the final fog density      (clear schedule + storm additive)
    //   fogColorMul scales the fog colour            (also clear colour + storm-tinted light colours)
    // All default to 1 = the shipped R9 night; the knobs are applied fresh each frame (never
    // accumulated), so resetting them restores the baseline bit for bit.
    this.tune = { nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1 };
""",
"""    // R10 runtime tune knobs, read every frame (mutate in place; zero allocation):
    //   nightHemi    scales the night hemisphere term  (nightF * 0.55 * nightHemi)        default 1
    //   nightAmb     scales the night ambient term     (nightF * 0.28 * nightAmb)         default 1
    //   fillScale    scales both neon counter-fills    (0.55 / 0.42 * rimF * fillScale)  default 1
    //   fogScale     scales the final fog density      (clear schedule + storm additive) default 1
    //   fogColorMul  scales the fog colour             (clear colour + storm-tinted lights) default 1
    //   nightKeyWarm 0..1 blends the night key + night hemi sky from the R9 cool palette to
    //                MOONLIGHT_WARM / NIGHT_SKY_WARM. 0 keeps sun/moon/sky.setSun bit-identical
    //                to R9; recommended 0.35-0.55 (see REPORT.md tuning table).              default 0
    //   nightFillWarm 0..1 warms fillMagenta/fillCyan: colours -> *_WARM and balance
    //                x(1+0.30w) magenta / x(1-0.40w) cyan (1 = m14 fillRatio 1.30/0.60).    default 0
    //   stormLift    0..2 scales the storm-night fog/light lift (1 = nominal: fog x1.575 and
    //                lights x1.297 at stormF 0.9274; 0 = R9 storm night).                    default 1
    // The original five keys default to 1 = the shipped R9 night; all knobs are applied fresh
    // each frame (never accumulated), so resetting them restores the baseline bit for bit.
    this.tune = {
      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,
      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,
    };
    // Latched so a nightFillWarm return to 0 restores the v4 fill colours exactly (no alloc).
    this._fillWarmOn = false;
""",
)

# ── 4. knob reads ───────────────────────────────────────────────────────────────────────────
edit(
"""    const tnFogCol = tuneOr(tune.fogColorMul);
    const fRaw = this.flash;
""",
"""    const tnFogCol = tuneOr(tune.fogColorMul);
    // R10 knobs: warm blends clamp to 0..1, stormLift clamps to 0..2 (non-finite -> defaults).
    const kwRaw = tuneOr(tune.nightKeyWarm, 0);
    const tnKeyWarm = kwRaw <= 0 ? 0 : kwRaw >= 1 ? 1 : kwRaw;
    const fwRaw = tuneOr(tune.nightFillWarm, 0);
    const tnFillWarm = fwRaw <= 0 ? 0 : fwRaw >= 1 ? 1 : fwRaw;
    const slRaw = tuneOr(tune.stormLift, 1);
    const tnStormLift = slRaw <= 0 ? 0 : slRaw >= 2 ? 2 : slRaw;
    const fRaw = this.flash;
""",
)

# ── 5. storm gate after stormMix ────────────────────────────────────────────────────────────
edit(
"""    const stormMix = here;
    const street = Math.max(nightF, duskF * 0.58, stormMix * 0.7);
""",
"""    const stormMix = here;
    // R10 storm-night gate: 0 in daylight / clear air, ->1 under a full storm at night.
    const liftW = nightF * stormMix;
    const street = Math.max(nightF, duskF * 0.58, stormMix * 0.7);
""",
)

# ── 6. fill colour warming (before R9 intensity lines) ─────────────────────────────────────
edit(
"""    // R9 night-light convergence: real-display night frames read too bright / too blue, so the
    // two rim fills come down to 0.55 / 0.42 at full night (R8: 0.95 / 0.72); tune.fillScale
    // scales both together.
    this.fillMagenta.intensity = 0.55 * rimF * tnFill;   // 0.55 at full night
    this.fillCyan.intensity = 0.42 * rimF * tnFill;      // 0.42 at full night
""",
"""    // R10 counter-fill colour: R9 -> night base by nightF -> warm target by nightFillWarm*nightF.
    // At day/dusk (nightF = 0) the exact R9 constants are restored, so day/dusk are bit-identical
    // for any knob value; the latch keeps the daytime frame free of the colour writes.
    const fwI = tnFillWarm * nightF;
    if (nightF > 0) {
      this.fillMagenta.color.copy(FILL_MAGENTA).lerp(FILL_MAGENTA_NIGHT, nightF).lerp(FILL_MAGENTA_WARM, fwI);
      this.fillCyan.color.copy(FILL_CYAN).lerp(FILL_CYAN_NIGHT, nightF).lerp(FILL_CYAN_WARM, fwI);
      this._fillWarmOn = true;
    } else if (this._fillWarmOn) {
      this.fillMagenta.color.copy(FILL_MAGENTA);
      this.fillCyan.color.copy(FILL_CYAN);
      this._fillWarmOn = false;
    }
    // R9 night-light convergence: real-display night frames read too bright / too blue, so the
    // two rim fills come down to 0.55 / 0.42 at full night (R8: 0.95 / 0.72); tune.fillScale
    // scales both together. R10 nightFillWarm tilts the balance warm (x1.30 / x0.60 at 1).
    this.fillMagenta.intensity = 0.55 * rimF * tnFill * (1 + 0.30 * fwI);   // 0.55 -> 0.715 at 1
    this.fillCyan.intensity = 0.42 * rimF * tnFill * (1 - 0.40 * fwI);      // 0.42 -> 0.252 at 1
""",
)

# ── 7. sun colour warming ───────────────────────────────────────────────────────────────────
edit(
"""    this.sun.color.copy(this._c.sun).lerp(MOONLIGHT, nightF * 0.95);
    this.sun.color.lerp(SUN_THROUGH_DUST, this.sunShade * 0.7);
""",
"""    // R10 tune.nightKeyWarm blends the night moonlight toward MOONLIGHT_WARM. At the default 0
    // (or whenever nightF = 0, i.e. day/dusk) the R9 statement runs verbatim -> bit-identical
    // sun colour over the whole 24-point dayT grid.
    if (tnKeyWarm > 0 && nightF > 0) {
      this._c.moon.copy(MOONLIGHT).lerp(MOONLIGHT_WARM, tnKeyWarm);
      this.sun.color.copy(this._c.sun).lerp(this._c.moon, nightF * 0.95);
    } else {
      this.sun.color.copy(this._c.sun).lerp(MOONLIGHT, nightF * 0.95);
    }
    this.sun.color.lerp(SUN_THROUGH_DUST, this.sunShade * 0.7);
""",
)

# ── 8. hemi sky warming ─────────────────────────────────────────────────────────────────────
edit(
"""    this._c.sky.setRGB(0.28, 0.33, 0.48).lerp(DAY_SKY, dayF);
    this._c.sky.lerp(DUSK_SKY, duskF * 0.62);
    this._c.sky.lerp(NIGHT_SKY, nightF);
""",
"""    this._c.sky.setRGB(0.28, 0.33, 0.48).lerp(DAY_SKY, dayF);
    this._c.sky.lerp(DUSK_SKY, duskF * 0.62);
    // R10: night hemisphere uses the warmer NIGHT_SKY; nightKeyWarm blends it to NIGHT_SKY_WARM.
    if (tnKeyWarm > 0 && nightF > 0) {
      this._c.skyWarm.copy(NIGHT_SKY).lerp(NIGHT_SKY_WARM, tnKeyWarm);
      this._c.sky.lerp(this._c.skyWarm, nightF);
    } else {
      this._c.sky.lerp(NIGHT_SKY, nightF);
    }
""",
)

# ── 9. storm-night light lift (before flash block) ──────────────────────────────────────────
edit(
"""    this.hemi.intensity += this.sunShade * dayF * 0.18;
    this.amb.intensity += this.sunShade * dayF * 0.04;
    // R9 lightning flash: external `this.flash` in 0..1 lifts hemi, ambient and the fills (the
""",
"""    this.hemi.intensity += this.sunShade * dayF * 0.18;
    this.amb.intensity += this.sunShade * dayF * 0.04;
    // R10 storm-night light lift (stormLift): hemi / ambient / plain fill / both neon fills get
    // x(1 + 0.32*stormLift*nightF*stormF). The sun key, state and sky.setSun args are untouched
    // so the 24-point parity contract holds even under storm.
    if (tnStormLift > 0 && liftW > 0) {
      const lf = 1 + STORM_LIFT_LIGHT * tnStormLift * liftW;
      this.hemi.intensity *= lf;
      this.amb.intensity *= lf;
      this.fill.intensity *= lf;
      this.fillMagenta.intensity *= lf;
      this.fillCyan.intensity *= lf;
    }
    // R9 lightning flash: external `this.flash` in 0..1 lifts hemi, ambient and the fills (the
""",
)

# ── 10. storm-night fog lift (after fogColorMul, before flash lerp) ─────────────────────────
edit(
"""    if (tnFogCol !== 1) fogC.multiplyScalar(tnFogCol);
    if (flash > 0) fogC.lerp(FLASH_COOL, 0.5 * flash);
""",
"""    if (tnFogCol !== 1) fogC.multiplyScalar(tnFogCol);
    // R10 storm-night fog lift (stormLift): the storm fog colour (and with it clearColor and the
    // hemi/amb colour lerps below) is multiplied by (1 + 0.62*stormLift*nightF*stormF). Gated by
    // nightF*stormF so day / dusk storms keep the exact R9 colour, density and light values.
    if (tnStormLift > 0 && liftW > 0) fogC.multiplyScalar(1 + STORM_LIFT_FOG * tnStormLift * liftW);
    if (flash > 0) fogC.lerp(FLASH_COOL, 0.5 * flash);
""",
)

# ── apply + assert ──────────────────────────────────────────────────────────────────────────
out = src
for i, (old, new) in enumerate(EDITS, 1):
    n = out.count(old)
    assert n == 1, "edit %d matched %d times" % (i, n)
    out = out.replace(old, new, 1)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(out)

h = hashlib.sha256(out.encode("utf-8")).hexdigest()
print("wrote %s (%d bytes, %d lines, sha256 %s, %d edits)" % (
    OUT, len(out.encode("utf-8")), out.count("\n"), h, len(EDITS)))
