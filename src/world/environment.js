import * as THREE from 'three';
import { smoothstep } from '../utils/noise.js';

// A copper sun and cool sky bounce give the pale alloy a distinct dark side.
const COOL_FILL = new THREE.Color(0.20, 0.34, 0.49);
const COOL_GROUND = new THREE.Color(0.24, 0.185, 0.16);
const SUN_THROUGH_DUST = new THREE.Color(0.95, 0.40, 0.15);
const MOONLIGHT = new THREE.Color(0.365, 0.585, 0.86);
const NIGHT_SKY = new THREE.Color(0.165, 0.244, 0.33);
const NIGHT_GROUND = new THREE.Color(0.105, 0.10, 0.110);
const NIGHT_FOG = new THREE.Color(0.038, 0.072, 0.102);
const HIGH_SUN = new THREE.Color(1.0, 0.845, 0.68);
const DAY_SKY = new THREE.Color(0.35, 0.56, 0.76);
const DUSK_FOG = new THREE.Color(0.59, 0.226, 0.096);
// Metres out along the sun's ground track where the air is probed for dust. The slab a storm drags
// behind its leading edge is ~260 m deep, so the probes straddle it and one beyond.
const SUN_PATH = [45, 110, 190, 285, 400];

// Sun path, ambient/fog moods, the travelling storm field, real-time env cube camera.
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

    scene.fog = new THREE.FogExp2(0x9a5a32, 0.00042);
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
    // max(), not a product: when the rover is buried the whole sky around it is dust, so the local
    // term and the sun-path term are measuring two halves of the same column and must not stack.
    this.sun.intensity = THREE.MathUtils.lerp(0.035, 4.45, dayF) * (1 - Math.max(stormMix * 0.60, this.sunShade * 0.65));
    this._c.sun.setRGB(1.0, 0.51, 0.26).lerp(HIGH_SUN, smoothstep(0.08, 0.74, el));
    this.sun.color.copy(this._c.sun).lerp(MOONLIGHT, nightF * 0.95);
    this.sun.color.lerp(SUN_THROUGH_DUST, this.sunShade * 0.7);
    this.sun.intensity += nightF * 1.62; // moonlight key: strong enough to throw real shadows

    this.hemi.intensity = THREE.MathUtils.lerp(1.40, 1.53, dayF) * (1 + stormMix * 0.18) + nightF * 0.90;
    this._c.sky.setRGB(0.28, 0.33, 0.48).lerp(DAY_SKY, dayF);
    this._c.sky.lerp(NIGHT_SKY, nightF);
    this.hemi.groundColor.copy(COOL_GROUND).lerp(NIGHT_GROUND, nightF);
    this.amb.intensity = 0.16 + dayF * 0.08 + nightF * 0.45 + stormMix * 0.1;
    this.fill.intensity = 0.37 + 0.12 * dayF;
    this.hemi.intensity += this.sunShade * dayF * 0.18;
    this.amb.intensity += this.sunShade * dayF * 0.04;

    // Thin dust separates the near equipment from the ochre rim at 110 m.
    // In the storm, mix in optical depth from the player's line of sight.
    const shift = 0.5 + 0.5 * Math.sin(elapsed * 0.07 + this.field.tick * 0.13);
    const fogC = this._c.fog.setRGB(0.54, 0.337, 0.242).lerp(DUSK_FOG, duskF).lerp(NIGHT_FOG, nightF);
    this._c.dust.setRGB(0.38 + shift * 0.06, 0.164 + shift * 0.04, 0.052 + shift * 0.018);
    this._c.dust.multiplyScalar(1 - 0.72 * nightF);
    fogC.lerp(this._c.dust, stormMix * 0.89);
    this.fog.color.copy(fogC);
    this.hemi.color.copy(this._c.sky).lerp(fogC, stormMix * 0.58);
    this.amb.color.copy(fogC).lerp(COOL_FILL, 0.85 * dayF);
    this.fog.density = 0.00475 + 0.0019 * nightF + 0.00075 * duskF;
    let column = stormMix;
    if (viewDir) {
      const lx = focus.x + viewDir.x, lz = focus.z + viewDir.z;
      const near = this.field.local(lx + viewDir.x * 40, lz + viewDir.z * 40);
      const mid = this.field.local(lx + viewDir.x * 110, lz + viewDir.z * 110);
      const far = this.field.local(lx + viewDir.x * 220, lz + viewDir.z * 220);
      column = stormMix * 0.35 + near * 0.25 + mid * 0.22 + far * 0.18;
    }
    this.fog.density += column * 0.015 + stormMix * 0.011;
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
