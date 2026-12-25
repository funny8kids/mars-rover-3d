import * as THREE from 'three';
import { smoothstep } from '../utils/noise.mjs';

// Night City palette (linear RGB working space, as THREE.Color.setRGB expects). The daytime
// martian look is left alone — the new colours only take over as the sun goes down, when the
// neon city the megastructures belong to takes over the air, the fog and the fills.
const COOL_FILL = new THREE.Color(0.20, 0.34, 0.49);
const COOL_GROUND = new THREE.Color(0.24, 0.185, 0.16);
const SUN_THROUGH_DUST = new THREE.Color(0.95, 0.40, 0.15);
// Cold cyan-white moonlight (was a medium blue 0.365 / 0.585 / 0.86).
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
// FogExp2 transmittance is exp(-(d*rho)^2). Anchors (measured table in REPORT.md), R9:
//   night 0.00105 -> 1.3 % at 110 m, 24.1 % at 500 m, 52.4 % at 820 m, 73.7 % at 1100 m
//   dusk  0.00175 -> 53.5 % at 500 m   (unchanged from R8)
//   day   0.00280 -> 9.1 % at 110 m    (unchanged from R8)
// (R8 was night 0.00095 -> 20.2 / 45.5 / 66.4 %.) R9 thickens the night haze inside the WP range
// 0.00105-0.00125 by taking its low end: under the squared FogExp2 law 72 % at 1100 m is exactly
// rho 0.001026, so the low end stays 1.7 pp from that cap while 0.00125 would be 84.9 %;
// tune.fogScale = 0.976 reaches the 72 % cap without editing code.
const FOG_NIGHT = 0.00105, FOG_DUSK = 0.00175, FOG_DAY = 0.00280;
// Metres out along the sun's ground track where the air is probed for dust. The slab a storm drags
// behind its leading edge is ~260 m deep, so the probes straddle it and one beyond.
const SUN_PATH = [45, 110, 190, 285, 400];

// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
// R9: night-light convergence (hemi/amb/fills/NIGHT_SKY pulled down), thicker + deeper night fog
// (FOG_NIGHT 0.00095 -> 0.00105, NIGHT_FOG (0.028,0.034,0.105)), runtime `tune` multipliers and
// an external `flash` input for lightning. Public surface and the 15 state keys are unchanged;
// state / sun / moonDir / sky.setSun(...) stay bit-identical to R8 at the default knobs.
export class Environment {
  constructor(scene, sky, quality, field) {
    this.scene = scene; this.sky = sky; this.q = quality;
    this.field = field;
    this.streetLevel = scene.getObjectByName('terrain')?.userData.streetLevel;
    this.streetLights = scene.getObjectByName('street-lights');
    // 0..1 (0=midnight). el = sin((dayT-0.25)*2pi), so 0.235 booted *below* the horizon at
    // nightF 0.93; 0.30 puts the sun ~18 deg up — real golden hour, full key, long shadows.
    this.dayT = 0.313;
    this.dayLength = 300;           // seconds for full cycle
    this.cycleOn = true;
    // Stop the sun mid-scene without switching the day off. Measured 2026-09-23 by stepping 600
    // fixed 1/60 s frames: the clock moved 14:22 -> 15:10 (0.0333 of the cycle = 48 min of solar
    // time in 10 s of flight) and the key light walked from (165.1, 175.6) to (133.9, 222.5), i.e.
    // 12.2 deg of elevation. Extrapolated, the 46 s from ignition to SECO climbs ~56 deg, so the
    // ascent is lit by a different sun in its own second half — and two captures of the same MET,
    // taken minutes apart in real time, are not comparable at all. That is what this flag exists for:
    // the launch holds the sky it was gated on instead of cycling through a sunrise over the pad.
    this.dayHold = false;

    this.sun = new THREE.DirectionalLight(0xffdcb0, 3.5);
    this.sun.castShadow = true;
    const sm = quality.shadow || 1024;
    this.sun.shadow.mapSize.set(sm, sm);
    // Tighter shadow camera for sharper shadows
    Object.assign(this.sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 0.5, far: 450 });
    this.sun.shadow.camera.updateProjectionMatrix();
    this.sun.shadow.bias = -0.0002;
    this.sun.shadow.normalBias = 0.04;
    scene.add(this.sun, this.sun.target);

    // Hemisphere light with more dramatic contrast
    this.hemi = new THREE.HemisphereLight(0xc98a5a, 0x40251a, 0.35);
    this.hemi.groundColor.copy(COOL_GROUND);
    scene.add(this.hemi);

    // Ambient light - reduced for more contrast
    this.amb = new THREE.AmbientLight(0x554433, 0.08);
    scene.add(this.amb);

    // Add subtle fill light from opposite side for better shadow detail
    this.fill = new THREE.DirectionalLight(0x8899bb, 0.3);
    this.fill.position.set(-100, 50, -100);
    scene.add(this.fill);

    // Neon City counter-fills: shadowless magenta + cyan directionals from the dark side of the
    // key so the faces the moon does not reach pick up the city's colour split. They share the
    // sun's focus target and are added AFTER the sun, so dev-api's light search still finds the
    // key light first in traversal order. Kept visible at all times (intensity 0 by day) so the
    // directional-light count — and therefore the shader variants — never changes across dusk.
    this.fillMagenta = new THREE.DirectionalLight(0xffffff, 0);
    this.fillMagenta.name = 'fill_magenta';
    this.fillMagenta.color.copy(FILL_MAGENTA);
    this.fillMagenta.castShadow = false;
    this.fillMagenta.target = this.sun.target;
    this.fillCyan = new THREE.DirectionalLight(0xffffff, 0);
    this.fillCyan.name = 'fill_cyan';
    this.fillCyan.color.copy(FILL_CYAN);
    this.fillCyan.castShadow = false;
    this.fillCyan.target = this.sun.target;
    scene.add(this.fillMagenta, this.fillCyan);

    // Night City starts from the thin daytime density (~0.003: 10 % haze at 110 m), replacing the
    // heavy 0.00475 baseline that used to swallow the whole horizon (63 % at 210 m).
    scene.fog = new THREE.FogExp2(0x9a5a32, FOG_DAY);
    this.fog = scene.fog;

    // Reflections come from the sky dome. A live cube capture of the whole scene was the original
    // source and it failed twice over: MeshStandardMaterial has no IBL path for a raw cube map, so
    // the metals reflected nothing at all, and re-rendering 1 500 meshes six times a face at 4 Hz
    // cost more than the frame it was supposed to improve. PMREM of the dome is one sphere.
    this.pmrem = null;      // needs the renderer, so it is built on the first update
    this.envRT = null;
    this.envTimer = 0;

    this._c = { sky: new THREE.Color(), fog: new THREE.Color(), sun: new THREE.Color(), dust: new THREE.Color() };
    this._mh = new THREE.Vector3();
    this._look = new THREE.Vector3();
    // How much of the key the storm is eating, 0..1. Drives the sun light, the solar pads and the
    // HUD, because all three care about the light that actually arrives, not about the weather map.
    this.sunShade = 0;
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
      sunDir: new THREE.Vector3(), dayF: 1, nightF: 0, duskF: 0, stormF: 0, clock: '06:00',
      stormAmp: 0, stormPhase: 'calm', stormSpeed: 0, stormGust: 0, stormLoad: 0,
      stormWindX: 1, stormWindZ: 0, stormEta: -1, sunShade: 0,
    };
  }
  get weather() { return this.field.phase === 'calm' ? 'clear' : 'storm'; }
  forceNight() { this.dayT = 0.02; }
  // The debug key used to flip a boolean. It now pushes the field through its own phases, so a
  // forced storm still has to arrive as a front and leave as one instead of popping into place.
  toggleWeather() {
    if (this.field.phase === 'calm') this.field.force('watch');
    else this.field.force('clearing');
    return this.weather;
  }
  update(dt, focus, elapsed, renderer, viewDir) {
    if (this.cycleOn && !this.dayHold) this.dayT = (this.dayT + dt / this.dayLength) % 1;
    // R9 tune/flash inputs: plain number reads, no allocation, nothing added to `state`.
    // tuneOr() falls back to 1 for a missing / non-finite key; flash is clamped to [0, 1].
    const tune = this.tune || DEFAULT_TUNE;
    const tnHemi = tuneOr(tune.nightHemi), tnAmb = tuneOr(tune.nightAmb);
    const tnFill = tuneOr(tune.fillScale), tnFog = tuneOr(tune.fogScale);
    const tnFogCol = tuneOr(tune.fogColorMul);
    const fRaw = this.flash;
    const flash = typeof fRaw === 'number' && Number.isFinite(fRaw) ? (fRaw <= 0 ? 0 : fRaw >= 1 ? 1 : fRaw) : 0;
    // One call, one truth: the field owns its own timing and reports how much dust is at the rover.
    const here = this.field.advance(dt, focus);
    const ang = (this.dayT - 0.25) * Math.PI * 2;
    const el = Math.sin(ang), az = Math.cos(ang);
    const dir = this.state.sunDir.set(az * 0.75, Math.max(el, -0.4), az * 0.66).normalize();

    const dayF = smoothstep(-0.02, 0.32, el);
    const nightF = smoothstep(0.05, -0.12, el);
    const duskF = smoothstep(-0.14, 0.02, el) * (1 - smoothstep(0.06, 0.34, el));
    const stormMix = here;
    const street = Math.max(nightF, duskF * 0.58, stormMix * 0.7);
    if (this.streetLevel) this.streetLevel.value = street;
    if (this.streetLights) {
      this.streetLights.visible = street > 0.005;
      this.streetLights.material.uniforms.uLight.value = street;
    }

    // Sun-path extinction — the dust between the sun and the rover, which is a different quantity
    // from the dust beside the rover. Measured 2026-09-22 with the front held 150 m upwind: the air
    // at the camera was clean, so `stormMix` was zero, the key stayed at full noon strength and the
    // ground stayed flat saturated red while a wall of soil blazed across the sky. That mismatch is
    // the remaining "painted backdrop" tell — the storm lit the sky and touched nothing else, even
    // though every photon reaching the dunes in that frame has to cross the front to get there.
    // A low sun's ray runs the length of the slab, so it pays almost the whole bill; near noon it
    // clips the top of the wall and is barely touched, which is why the same front at 08:00 and at
    // 13:00 costs different amounts of key.
    const slant = 1 - smoothstep(0.25, 0.85, Math.max(el, 0)) * 0.72;
    let shade = 0;
    if (dayF > 0.01) {
      for (let i = 0; i < SUN_PATH.length; i++) {
        const r = SUN_PATH[i];
        shade += this.field.local(focus.x + dir.x * r, focus.z + dir.z * r);
      }
      shade = THREE.MathUtils.clamp(shade / SUN_PATH.length, 0, 1) * slant * dayF;
    }
    // Damped: the probes land on the field's own fingers, and a key that stuttered with them would
    // read as a flickering lamp rather than as weather moving across the sky.
    this.sunShade = THREE.MathUtils.damp(this.sunShade, shade, 3.2, dt);

    // sun light
    // Keep the light count constant across dusk to avoid rebuilding shader
    // variants on the exact frame the launch sequence starts.
    this.sun.visible = true;
    // The moon rides opposite the sun's longitude and climbs through the night, and the
    // directional key is swung to come from it — otherwise the dune shadows point away from
    // a light source that isn't anywhere in the sky.
    const mh = this._mh.set(-dir.x, 0, -dir.z);
    if (mh.lengthSq() < 1e-6) mh.set(1, 0, 0);
    const tilt = 0.36 + nightF * 0.30;
    this.moonDir.copy(mh.normalize()).multiplyScalar(Math.cos(tilt)).setY(Math.sin(tilt)).normalize();
    // Snap the moving shadow projection in its local axes. Otherwise every
    // centimetre of wheel travel changes the caster samples on the deck.
    const keyDir = nightF > 0.08 ? this.moonDir : dir;
    const stride = 120 / this.sun.shadow.mapSize.x;
    const sx = this._look.crossVectors(this.sun.up, keyDir).normalize();
    const sy = this._mh.crossVectors(keyDir, sx);
    const snap = v => Math.round(v / stride) * stride - v;
    const centre = this.sun.target.position.copy(focus);
    centre.addScaledVector(sx, snap(focus.dot(sx))).addScaledVector(sy, snap(focus.dot(sy)));
    this.sun.position.copy(keyDir).multiplyScalar(300).add(centre);
    this.sun.target.updateMatrixWorld();
    // Neon counter-fills: magenta comes from directly opposite the key's azimuth (the afterglow
    // side once the key swings round to the moon), cyan from 40 deg off that anti-key direction so
    // both lights sit on the dark hemisphere and split it into magenta / cyan rims. Both aim at
    // the same focus target and stay shadowless; intensity follows nightF (dusk gets half rims).
    const rimF = Math.max(nightF, duskF * 0.5);
    const rl = Math.hypot(keyDir.x, keyDir.z) || 1;
    const rx = -keyDir.x / rl, rz = -keyDir.z / rl;
    const ca = Math.cos(0.70), sa = Math.sin(0.70);       // 0.70 rad = 40 deg off the anti-key
    this.fillMagenta.position.set(centre.x + rx * 240, centre.y + 110, centre.z + rz * 240);
    this.fillCyan.position.set(centre.x + (rx * ca - rz * sa) * 240, centre.y + 85, centre.z + (rx * sa + rz * ca) * 240);
    // R9 night-light convergence: real-display night frames read too bright / too blue, so the
    // two rim fills come down to 0.55 / 0.42 at full night (R8: 0.95 / 0.72); tune.fillScale
    // scales both together.
    this.fillMagenta.intensity = 0.55 * rimF * tnFill;   // 0.55 at full night
    this.fillCyan.intensity = 0.42 * rimF * tnFill;      // 0.42 at full night
    // max(), not a product: when the rover is buried the whole sky around it is dust, so the local
    // term and the sun-path term are measuring two halves of the same column and must not stack.
    this.sun.intensity = THREE.MathUtils.lerp(0.035, 4.45, dayF) * (1 - Math.max(stormMix * 0.60, this.sunShade * 0.65));
    this._c.sun.setRGB(1.0, 0.51, 0.26).lerp(HIGH_SUN, smoothstep(0.08, 0.74, el));
    this._c.sun.lerp(DUSK_SUN, duskF * 0.42 * (1 - 0.35 * nightF));
    this.sun.color.copy(this._c.sun).lerp(MOONLIGHT, nightF * 0.95);
    this.sun.color.lerp(SUN_THROUGH_DUST, this.sunShade * 0.7);
    this.sun.intensity += nightF * 1.62; // moonlight key: strong enough to throw real shadows

    // R9: night hemi term 0.96 -> 0.55 (2.36 -> 1.95 at full night, x0.83): with the thinner R8
    // night air the real-display ground was lifted by the blue sky fill; day/dusk/storm formulas
    // untouched; tune.nightHemi scales the night term only.
    this.hemi.intensity = THREE.MathUtils.lerp(1.40, 1.53, dayF) * (1 + stormMix * 0.18) + nightF * 0.55 * tnHemi;
    this._c.sky.setRGB(0.28, 0.33, 0.48).lerp(DAY_SKY, dayF);
    this._c.sky.lerp(DUSK_SKY, duskF * 0.62);
    this._c.sky.lerp(NIGHT_SKY, nightF);
    this.hemi.groundColor.copy(COOL_GROUND).lerp(DUSK_GROUND, duskF * (1 - nightF * 0.5)).lerp(NIGHT_GROUND, nightF);
    // R9: night ambient term 0.50 -> 0.28 (0.66 -> 0.44 at full night, x0.67); day/dusk/storm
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

    // Fog colour and density. Night City: indigo-violet night haze, magenta-amber dusk, the old
    // warm ochre kept for the daytime; the storm's own dust still lerps over the top at 0.89.
    // The clear-air density schedule blends three anchors on dayF/duskF (R9):
    //   day 0.00280, dusk 0.00175, night 0.00105
    // (FogExp2: T = exp(-(d*rho)^2) — at night 1.3 % at 110 m, 24.1 % at 500 m, 52.4 % at 820 m
    // and 73.7 % at 1100 m, so the 500-900 m megastructures stay readable; at day 9.1 % at
    // 110 m; dusk 53.5 % at 500 m. Dusk/day anchors are unchanged from R8.)
    // duskW rounds the dusk shoulder so the whole sunset band (dayT 0.74-0.758) stays inside
    // ~0.0015-0.0018 instead of dropping out as soon as nightF starts to rise.
    const duskW = duskF * (1.35 - 0.35 * duskF);
    const shift = 0.5 + 0.5 * Math.sin(elapsed * 0.07 + this.field.tick * 0.13);
    const fogC = this._c.fog.setRGB(0.54, 0.337, 0.242).lerp(DUSK_FOG, duskF).lerp(NIGHT_FOG, nightF);
    this._c.dust.setRGB(0.38 + shift * 0.06, 0.164 + shift * 0.04, 0.052 + shift * 0.018);
    this._c.dust.multiplyScalar(1 - 0.72 * nightF);
    this._c.dust.lerp(STORM_NIGHT, nightF * 0.55);
    fogC.lerp(this._c.dust, stormMix * 0.89);
    // R9 tune.fogColorMul scales the fog colour (and with it the clear colour and the storm-tinted
    // hemi/ambient colours below); flash then pulls the fog 0.5*flash toward cool white. At the
    // defaults (fogColorMul 1, flash 0) both branches are skipped -> colour bit-identical to R8.
    if (tnFogCol !== 1) fogC.multiplyScalar(tnFogCol);
    if (flash > 0) fogC.lerp(FLASH_COOL, 0.5 * flash);
    this.fog.color.copy(fogC);
    this.hemi.color.copy(this._c.sky).lerp(fogC, stormMix * 0.58);
    this.amb.color.copy(fogC).lerp(AMBIENT_COOL, nightF * 0.55).lerp(COOL_FILL, 0.85 * dayF);
    this.fog.density = FOG_NIGHT + (FOG_DUSK - FOG_NIGHT) * duskW
      + (FOG_DAY - FOG_NIGHT) * dayF * (1 - duskW);
    let column = stormMix;
    if (viewDir) {
      const lx = focus.x + viewDir.x, lz = focus.z + viewDir.z;
      const near = this.field.local(lx + viewDir.x * 40, lz + viewDir.z * 40);
      const mid = this.field.local(lx + viewDir.x * 110, lz + viewDir.z * 110);
      const far = this.field.local(lx + viewDir.x * 220, lz + viewDir.z * 220);
      column = stormMix * 0.35 + near * 0.25 + mid * 0.22 + far * 0.18;
    }
    // Storm additive term kept exactly as shipped: +0.026 at full storm, never below 0.012 once
    // the front is half over the player (column*0.015 + stormMix*0.011).
    this.fog.density += column * 0.015 + stormMix * 0.011;
    // R9 tune.fogScale multiplies the final density (clear schedule + storm additive); at the
    // default 1 the branch is skipped and the dusk / day / storm densities stay bit-identical
    // to R8 (the night storm total shifts only by the night anchor delta, +0.0001).
    if (tnFog !== 1) this.fog.density *= tnFog;
    renderer.setClearColor(fogC, 1);

    // The dome is 20 km out: it reads the slab's whole saturation, not the pocket of dust the rover
    // happens to be standing in, or the sky would snap open the moment a finger of clear air passed
    // over the antenna mast.
    const skyStorm = Math.max(stormMix, this.field.amplitude * 0.62);
    this.sky.setSun(dir, dayF * (1 - skyStorm * 0.75), skyStorm, elapsed, this.moonDir, nightF * (1 - skyStorm * 0.9), dayF);

    // The clock has to be read off the sun the file already owns: `el = sin((dayT-0.25)*2π)` puts
    // sunrise at dayT 0.25, noon at 0.50 and sunset at 0.75, so the solar hour is simply dayT*24.
    // The `+ 6` that was here made the topbar disagree with the sky by six hours — measured at the
    // launch gate's own dusk (dayT 0.7556, nightF 0.502, sun on the horizon) it printed 00:10, and at
    // a 23°-high sun (dayT 0.3072) it printed 13:22. Both readings are now 06:xx / 18:xx where they
    // should be, which matters because the launch window tells the player to wait for a sunset the
    // clock used to date six hours early.
    const hh = Math.floor((this.dayT * 24) % 24), mm = Math.floor((this.dayT * 24 * 60) % 60);
    this.state.clock = `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
    Object.assign(this.state, {
      dayF, nightF, duskF, stormF: stormMix,
      stormAmp: this.field.amplitude, stormPhase: this.field.phase,
      stormSpeed: this.field.speed, stormGust: this.field.gustEnv, stormLoad: this.field.dustLoad,
      stormWindX: this.field.wx, stormWindZ: this.field.wz, stormEta: this.field.eta(focus.x, focus.z),
      sunShade: this.sunShade,
    });

    // refresh environment reflections
    this.envTimer -= dt;
    if (this.envTimer <= 0) {
      this.envTimer = 1 / Math.min(this.q.envUpdateHz || 2, 2);
      if (!this.pmrem) {
        this.pmrem = new THREE.PMREMGenerator(renderer);
        // The sky has no features smaller than the solar disc. Capture it in
        // a compact cube and reuse the convolution target across updates.
        const probe = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, depthBuffer: false });
        this.probe = new THREE.CubeCamera(1, 12000, probe);
      }
      this.probe.update(renderer, this.sky.envScene);
      this.envRT = this.pmrem.fromCubemap(this.probe.renderTarget.texture, this.envRT);
      this.scene.environment = this.envRT.texture;
    }
    return this.state;
  }
}
