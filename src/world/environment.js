import * as THREE from 'three';
import { smoothstep } from '../utils/noise.js';

// Night City palette (linear RGB working space, as THREE.Color.setRGB expects). The daytime
// martian look is left alone — the new colours only take over as the sun goes down, when the
// neon city the megastructures belong to takes over the air, the fog and the fills.
const COOL_FILL = new THREE.Color(0.20, 0.34, 0.49);
const COOL_GROUND = new THREE.Color(0.24, 0.185, 0.16);
const SUN_THROUGH_DUST = new THREE.Color(0.95, 0.40, 0.15);
// R9 cold cyan-white moonlight. R10 keeps it as the `nightKeyWarm = 0` cool reference (bit-parity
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
// R9 was (0.16,0.045,0.155) luma 0.0774 -> R10 lifts the bounce ~22 % (lower-band fill):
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
  nightHeightFog: 0, nightTopDark: 0,
});
const tuneOr = (v, d = 1) => (typeof v === 'number' && Number.isFinite(v) ? v : d);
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

// ── R11 night height fog / top-band fog gradient (m1 environment.js v5) ─────────────────────────
// R10 measured the rain-show top band (rows 0-240) at 83 % megacity towers + fog + bloom; the sky
// dome is only 17 % of it. This module's lever is the air itself: the three.js FogExp2 law is
// extended (installNightFogPatch) with a world-height ramp so the upper air above the street
// carries a denser, darker night haze. FogExp2 grows with depth^2, so the ramp mostly touches the
// mid/far towers and skyline ring (300-1000 m out; ramp 12-110 m of world Y, full above) and leaves
// the street, the ground and the near pads (bottom band) untouched. All parameters ride ONE shared
// vec4 uniform uNightFog:
//   x  height-ramp strength = tune.nightHeightFog * nightF * (1 - TOP_FOG_STORM * stormMix)
//      (TOP_FOG_STORM = 1: the height gradient fades out completely in a full storm)
//      (0 = off: the shader takes the exact R10 branch)
//   y  world Y (m) where the ramp starts        TOP_FOG_LO
//   z  world Y (m) where the ramp is full       TOP_FOG_HI
//   w  upper-haze colour darkening 0..1         = tune.nightTopDark
//      (fog colour -> neutral dark vec3(luma(fogColor) * TOP_FOG_DARK) by clamp(hf * w, 0, 1);
//       the neutral target keeps neon hues intact instead of dragging magenta toward violet)
// The uniform is registered into THREE.UniformsLib.fog and every fog-enabled THREE.ShaderLib entry
// as a plain {x,y,z,w} object: UniformsUtils.clone copies plain-object uniform values by reference,
// so every built-in material shares the SAME object and WebGLUniforms' vec4 setter reads
// .x/.y/.z/.w directly. update() writes two numbers per frame (zero allocation, no scene traversal,
// no new scene object / draw / triangle / texture). With tune.nightHeightFog = 0 (default) x is
// exactly 0 and the shader executes the unmodified R10 fog expression, so the default behaviour,
// the 24-point dayT probe and the day / dusk anchors stay bit-identical to R10.
const TOP_FOG_LO = 12;        // m of world Y where the upper-air haze starts to ramp in
const TOP_FOG_HI = 110;       // m of world Y where the ramp reaches full strength
const TOP_FOG_GAIN = 1.0;     // extra optical depth per unit height-ramp strength (x fogDensity)
const TOP_FOG_DARK = 0.22;    // upper-haze neutral luma factor (x luma(fogColor)) at full height / dark
const TOP_FOG_STORM = 1.0;    // storm damping: the ramp fades fully out at stormF 1 (stormLift median intact)

const NIGHT_FOG_PARS_VERTEX = `#ifdef USE_FOG
	varying float vFogDepth;
	varying vec3 vFogWorldPos;
#endif`;

const NIGHT_FOG_VERTEX = `#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
	vec4 nfWorld = vec4( position, 1.0 );
	#ifdef USE_BATCHING
		nfWorld = batchingMatrix * nfWorld;
	#endif
	#ifdef USE_INSTANCING
		nfWorld = instanceMatrix * nfWorld;
	#endif
	vFogWorldPos = ( modelMatrix * nfWorld ).xyz;
#endif`;

const NIGHT_FOG_PARS_FRAGMENT = `#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	varying vec3 vFogWorldPos;
	uniform vec4 uNightFog;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`;

const NIGHT_FOG_FRAGMENT = `#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor;
		vec3 fogTarget = fogColor;
		if ( uNightFog.x > 0.0 ) {
			float nfH = smoothstep( uNightFog.y, uNightFog.z, vFogWorldPos.y ) * uNightFog.x;
			float nfD = fogDensity * ( 1.0 + ${TOP_FOG_GAIN.toFixed(1)} * nfH );
			fogFactor = 1.0 - exp( - nfD * nfD * vFogDepth * vFogDepth );
			float nfL = dot( fogColor, vec3( 0.2126, 0.7152, 0.0722 ) );
			fogTarget = mix( fogColor, vec3( nfL * ${TOP_FOG_DARK.toFixed(2)} ), clamp( nfH * uNightFog.w, 0.0, 1.0 ) );
		} else {
			fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
		}
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
		vec3 fogTarget = fogColor;
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogTarget, fogFactor );
#endif`;

// ONE plain {x,y,z,w} object, shared by reference through THREE.UniformsLib.fog and every
// THREE.ShaderLib uniforms clone (see the header note). A second evaluation of this module in the
// same process re-uses the existing owner, so the registered material uniform always points at the
// object update() writes.
const NIGHT_FOG_OWNER = (() => {
  const lib = THREE.UniformsLib && THREE.UniformsLib.fog;
  if (lib) {
    if (!lib.uNightFog) lib.uNightFog = { value: { x: 0, y: TOP_FOG_LO, z: TOP_FOG_HI, w: 0 } };
    return lib.uNightFog.value;
  }
  return { x: 0, y: TOP_FOG_LO, z: TOP_FOG_HI, w: 0 };
})();
const NIGHT_FOG_U = NIGHT_FOG_OWNER;

function installNightFogPatch() {
  const C = THREE.ShaderChunk;
  if (C && typeof C.fog_fragment === 'string' && C.fog_fragment.indexOf('vFogWorldPos') < 0) {
    C.fog_pars_vertex = NIGHT_FOG_PARS_VERTEX;
    C.fog_vertex = NIGHT_FOG_VERTEX;
    C.fog_pars_fragment = NIGHT_FOG_PARS_FRAGMENT;
    C.fog_fragment = NIGHT_FOG_FRAGMENT;
  }
  const S = THREE.ShaderLib;
  if (S) {
    for (const k in S) {
      const u = S[k] && S[k].uniforms;
      if (u && u.fogColor) {
        if (!u.uNightFog) u.uNightFog = { value: NIGHT_FOG_OWNER };
        else if (u.uNightFog.value !== NIGHT_FOG_OWNER) u.uNightFog.value = NIGHT_FOG_OWNER;
      }
    }
  }
}
installNightFogPatch();

// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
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
// R11: night height fog / top-band fog gradient via the shared uNightFog vec4 and an
// idempotent fog-chunk patch (see TOP_FOG_* above); tune.nightHeightFog (0..2) and
// tune.nightTopDark (0..1) default to 0 = off -> every R10 output stays bit-identical.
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

    this._c = {
      sky: new THREE.Color(), skyWarm: new THREE.Color(), fog: new THREE.Color(), sun: new THREE.Color(),
      moon: new THREE.Color(), dust: new THREE.Color(),
    };
    this._mh = new THREE.Vector3();
    this._look = new THREE.Vector3();
    // How much of the key the storm is eating, 0..1. Drives the sun light, the solar pads and the
    // HUD, because all three care about the light that actually arrives, not about the weather map.
    this.sunShade = 0;
    this.moonDir = new THREE.Vector3(0, 1, 0);
    // R10 runtime tune knobs, read every frame (mutate in place; zero allocation):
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
    //   nightHeightFog 0..2 R11 night height fog / top-band fog gradient strength (0 = off,
    //                R10 bit-identical; 1 = upper-air density x(1 + hf) above 110 m).        default 0
    //   nightTopDark   0..1 R11 upper-air fog colour darkening (0 = ground fog colour;
    //                1 = neutral dark 0.22 x luma(fogColor) at full height and strength).   default 0
    // The original five keys default to 1 = the shipped R9 night; all knobs are applied fresh
    // each frame (never accumulated), so resetting them restores the baseline bit for bit.
    this.tune = {
      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,
      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,
      nightHeightFog: 0, nightTopDark: 0,
    };
    // Latched so a nightFillWarm return to 0 restores the v4 fill colours exactly (no alloc).
    this._fillWarmOn = false;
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
    // R10 knobs: warm blends clamp to 0..1, stormLift clamps to 0..3 (R11 raised the ceiling from
    // 2 so the 0.38x night exposure can be compensated; values <= 2 behave exactly as R10).
    const kwRaw = tuneOr(tune.nightKeyWarm, 0);
    const tnKeyWarm = kwRaw <= 0 ? 0 : kwRaw >= 1 ? 1 : kwRaw;
    const fwRaw = tuneOr(tune.nightFillWarm, 0);
    const tnFillWarm = fwRaw <= 0 ? 0 : fwRaw >= 1 ? 1 : fwRaw;
    const slRaw = tuneOr(tune.stormLift, 1);
    const tnStormLift = slRaw <= 0 ? 0 : slRaw >= 3 ? 3 : slRaw;
    // R11 height-fog knobs (default 0 = off): strength clamps to 0..2, darkening to 0..1.
    const hfRaw = tuneOr(tune.nightHeightFog, 0);
    const tnHeightFog = hfRaw <= 0 ? 0 : hfRaw >= 2 ? 2 : hfRaw;
    const tdRaw = tuneOr(tune.nightTopDark, 0);
    const tnTopDark = tdRaw <= 0 ? 0 : tdRaw >= 1 ? 1 : tdRaw;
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
    // R10 storm-night gate: 0 in daylight / clear air, ->1 under a full storm at night.
    const liftW = nightF * stormMix;
    // R11 night height fog: write the shared uNightFog vec4 (two plain number writes, zero
    // allocation). x is gated by nightF so day and the dayT 0.74 dusk anchor (nightF = 0)
    // never enter the height-fog branch, and damped by stormMix so a storm night keeps the
    // median stormLift restores. y/z are the fixed world-Y ramp (m), w the colour darkening.
    NIGHT_FOG_U.x = (tnHeightFog > 0 && nightF > 0)
      ? tnHeightFog * nightF * (1 - TOP_FOG_STORM * stormMix) : 0;
    NIGHT_FOG_U.w = tnTopDark;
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
    // R10 counter-fill colour: R9 -> night base by nightF -> warm target by nightFillWarm*nightF.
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
    // max(), not a product: when the rover is buried the whole sky around it is dust, so the local
    // term and the sun-path term are measuring two halves of the same column and must not stack.
    this.sun.intensity = THREE.MathUtils.lerp(0.035, 4.45, dayF) * (1 - Math.max(stormMix * 0.60, this.sunShade * 0.65));
    this._c.sun.setRGB(1.0, 0.51, 0.26).lerp(HIGH_SUN, smoothstep(0.08, 0.74, el));
    this._c.sun.lerp(DUSK_SUN, duskF * 0.42 * (1 - 0.35 * nightF));
    // R10 tune.nightKeyWarm blends the night moonlight toward MOONLIGHT_WARM. At the default 0
    // (or whenever nightF = 0, i.e. day/dusk) the R9 statement runs verbatim -> bit-identical
    // sun colour over the whole 24-point dayT grid.
    if (tnKeyWarm > 0 && nightF > 0) {
      this._c.moon.copy(MOONLIGHT).lerp(MOONLIGHT_WARM, tnKeyWarm);
      this.sun.color.copy(this._c.sun).lerp(this._c.moon, nightF * 0.95);
    } else {
      this.sun.color.copy(this._c.sun).lerp(MOONLIGHT, nightF * 0.95);
    }
    this.sun.color.lerp(SUN_THROUGH_DUST, this.sunShade * 0.7);
    this.sun.intensity += nightF * 1.62; // moonlight key: strong enough to throw real shadows

    // R9: night hemi term 0.96 -> 0.55 (2.36 -> 1.95 at full night, x0.83): with the thinner R8
    // night air the real-display ground was lifted by the blue sky fill; day/dusk/storm formulas
    // untouched; tune.nightHemi scales the night term only.
    this.hemi.intensity = THREE.MathUtils.lerp(1.40, 1.53, dayF) * (1 + stormMix * 0.18) + nightF * 0.55 * tnHemi;
    this._c.sky.setRGB(0.28, 0.33, 0.48).lerp(DAY_SKY, dayF);
    this._c.sky.lerp(DUSK_SKY, duskF * 0.62);
    // R10: night hemisphere uses the warmer NIGHT_SKY; nightKeyWarm blends it to NIGHT_SKY_WARM.
    if (tnKeyWarm > 0 && nightF > 0) {
      this._c.skyWarm.copy(NIGHT_SKY).lerp(NIGHT_SKY_WARM, tnKeyWarm);
      this._c.sky.lerp(this._c.skyWarm, nightF);
    } else {
      this._c.sky.lerp(NIGHT_SKY, nightF);
    }
    this.hemi.groundColor.copy(COOL_GROUND).lerp(DUSK_GROUND, duskF * (1 - nightF * 0.5)).lerp(NIGHT_GROUND, nightF);
    // R9: night ambient term 0.50 -> 0.28 (0.66 -> 0.44 at full night, x0.67); day/dusk/storm
    // unchanged; tune.nightAmb scales the night term only.
    this.amb.intensity = 0.16 + dayF * 0.08 + nightF * 0.28 * tnAmb + stormMix * 0.1;
    this.fill.intensity = 0.37 + 0.12 * dayF;
    this.hemi.intensity += this.sunShade * dayF * 0.18;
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
    // R10 storm-night fog lift (stormLift): the storm fog colour (and with it clearColor and the
    // hemi/amb colour lerps below) is multiplied by (1 + 0.62*stormLift*nightF*stormF). Gated by
    // nightF*stormF so day / dusk storms keep the exact R9 colour, density and light values.
    if (tnStormLift > 0 && liftW > 0) fogC.multiplyScalar(1 + STORM_LIFT_FOG * tnStormLift * liftW);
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
