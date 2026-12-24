import * as THREE from 'three';

const SKY_VS = `
varying vec3 vDir;
void main(){
  vDir = normalize(position);
  vec4 wp = modelMatrix * vec4(position,1.0);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0);
}`;
const SKY_FS = `
precision highp float;
varying vec3 vDir;
uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform float uMoonF;
uniform float uDay;      // 0 night .. 1 noon, already dimmed by dust
uniform float uDayRaw;   // the sun's true altitude, so the dust can still light the air
uniform float uStorm;
uniform float uTime;

float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){
  vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y);
}
float fbm2(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }
float fbm3(vec2 p){ float s=0.,a=.5; for(int i=0;i<3;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }

// Ridgelines are sampled on a circle in azimuth, so the silhouette closes on itself without a seam.
// smoothstep flattens the summits: Martian horizon features are table mesas, not triangular peaks.
float mesa(float a, float seed, float f){
  vec2 p = vec2(cos(a), sin(a)) * f;
  float h = vn(p + seed) + vn(p * 2.3 + seed + 7.0) * 0.40 + vn(p * 5.7 + seed + 19.0) * 0.13;
  return smoothstep(0.30, 0.78, h / 1.53);
}

void main(){
  vec3 d = normalize(vDir);
  float y = clamp(d.y, -1.0, 1.0);

  // A warm atmospheric band falls off quickly into a blue mineral sky.
  // Ground-level shots usually see just the bottom 20 degrees of the dome.
  float sunHeight = uSunDir.y;
  float dayF = uDay;
  float twilight = smoothstep(-0.17,0.11,sunHeight);
  float duskF = twilight * (1.0 - smoothstep(0.08,0.43,sunHeight));
  vec3 zen = mix(vec3(0.001,0.004,0.013),vec3(0.027,0.123,0.208),dayF);
  vec3 hor = mix(vec3(0.042,0.076,0.113),vec3(1.06,0.585,0.318),twilight);
  hor = mix(hor,vec3(1.26,0.306,0.092),duskF);
  vec3 mid = mix(vec3(0.009,0.024,0.054),vec3(0.223,0.351,0.45),dayF);
  mid = mix(mid,vec3(0.435,0.20,0.16),duskF*0.63);
  vec3 sky = mix(hor,mid,smoothstep(0.038,0.34,y));
  sky = mix(sky,zen,smoothstep(0.185,0.75,y));
  sky = mix(sky,hor*0.48,1.0-smoothstep(-0.16,0.0,y));

  // sun disc + glow
  float sdot = max(dot(d, uSunDir), 0.0);
  // 0.99985/0.99993 puts the disc's hard edge at acos → 0.99°, ramping from 0.68°, instead of the
  // old band's 1.52°→2.14°. The sun on Mars is 0.35–0.7° across; at 4.2° wide the disc was six times
  // its real size and was the frame's biggest emitter by pixels even when it only clipped a corner:
  // raycasting the blown histogram cell by cell (tools/clip-attribution-probe.mjs) puts 49 of 120 and
  // 70 of 119 blown cells of the day/tap:motor clip frame on the sky sphere itself (that pose, sampled
  // twice at HEAD), and that is a lower bound — the dome is drawn with depthWrite off, so a cell where
  // some geometry is nearer gets credited to that geometry even where the sky is what painted it.
  // After the cut the same vantage, re-passed twice on the bytes that ship, holds 18 and 20 of 32 / 34
  // blown cells (tools/logs/cell-attribution-2026-09-27.txt; the pass-to-pass drift is the post chain's
  // grain, which src/fx/post.js:124-125 hashes against elapsed time, not the dome). What is left
  // there is the glow tail below, not the disc. The 66-frame pair
  // (clip-sweep-2026-09-27-baseline-head.log → -working-after.log) takes day/pad:motor 1.5 → 0.2 and
  // day/tap:motor 0.7 → 0.2; day/pad:launch reads 0.3 on both sides of that pair, so whatever it is,
  // it is not the disc, and it is under the 0.5 bar either way.
  float disc = smoothstep(0.99982, 0.999915, sdot);
  // The old corona spread 0.30 out to a 20-degree radius on top of a 0.10 hemisphere-wide wash,
  // so the sun read as a white hole rather than a disc with a rim.
  // 0.9/0.22 → 0.62/0.165. The 66-frame census (clip-sweep-2026-09-28.log) has exactly one red frame,
  // day/pad:launch at clip 0.9 % against the 0.5 % bar, and cdp-clip-owner-probe.mjs says those 138 px
  // are this term, not a mesh: hiding the only 3.2x1.55 panel in frame moves 138 -> 136, and rotating
  // the same pose 90 deg away from the sun moves it to 0. The disc itself stays at 5.0 (it is ~3 px wide
  // and a sun is allowed to be bright) — what was too wide is the halo that reads as a white plate
  // around it. The tail keeps its shape, only the radius where it clears the tone-mapped white point
  // shrinks.
  float glow = pow(sdot, 560.0) * 0.47 + pow(sdot, 44.0) * 0.26 + pow(sdot, 5.0) * 0.17;
  vec3 sunCol = mix(vec3(1.0, 0.55, 0.28), vec3(1.0, 0.87, 0.72), dayF);
  // 5.0, not 22.0. The disc only has to clear the tone-mapped white point (ACES is at 0.99 by 4.0), and
  // UnrealBloomPass puts the *excess* over its threshold into the mip chain — so at 22 the sun painted a
  // third of the frame from a position outside the frame altogether. Measured at the motor-pad vantage
  // (sun 53° off-axis, i.e. not visible), against the bloom that existed then (day threshold 2.9):
  // 12.3 % of the sample blown with the disc at 22, 2.3 % with the pass switched off, 5.2 % at half
  // strength — the disc was the bloom's fuel, not the ground.
  // The 2.9 it was measured against is gone: main.js:2566 now lerps the threshold 6.0 → 0.42 with
  // nightF, so at noon the disc at 5.0 no longer feeds the pass at all. What survives here is the
  // second half of that finding — a disc has to stay near the white point or the *sky* around it is the
  // next thing that gets veiled. The 1.5 % the old note ended on is gone: its 187 pixels were the
  // gantry's sunlit grey metal (fixed in world/assets.js, desun()), and the corona-and-disc remainder
  // is what the smaller disc above is for.
  sky += sunCol * (disc * 5.0 + glow) * (0.47 * twilight + dayF * 0.56) * (1.0 - duskF * 0.15);
  // Forward scattering off suspended fines. Clearing the disc away with the day factor also threw
  // away the only thing that made a dust storm read as *dust* rather than brown fog: the sun still
  // shines through a Martian storm, it just smears into a wide sheath around itself. This is lit by
  // the sun's real altitude, so it survives the dimming rather than going out with it.
  float aureole = pow(sdot, 6.0) * 0.75 + pow(sdot, 1.8) * 0.30;
  sky += vec3(1.0, 0.56, 0.24) * aureole * uStorm * uDayRaw * (1.0 - smoothstep(0.55, 1.0, uStorm) * 0.45);

  // stars + milky way at night
  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);
  if(nightF > 0.01){
    // azimuth cells converge toward the zenith, so thin the field out there instead
    // of painting a bright crowd overhead
    float conv = clamp(sqrt(max(0.0, 1.0 - d.y * d.y)), 0.2, 1.0);
    vec3 mwAxis = normalize(vec3(0.45, 0.7, -0.3));
    float band = exp(-pow(abs(dot(d, mwAxis)) * 3.2, 2.0));
    vec2 sc = vec2(atan(d.z, d.x), acos(clamp(d.y, -1.0, 1.0))) * 140.0;
    vec2 cf = fract(sc) - 0.5;
    float st = h21(floor(sc));
    float mag = fract(st * 91.7);
    // the galactic band is where the dense field lives
    float lit = smoothstep(0.984 - band * 0.024, 0.9997, st) * conv;
    float tw = 0.75 + 0.25 * sin(uTime * 2.8 + st * 71.0);
    float star = lit * tw * (1.0-smoothstep(0.02, 0.28 - mag * 0.12, length(cf)));
    float mw = band * (0.38 + fbm2(sc * 0.05) * 0.7 + fbm3(sc * 0.12 + 3.0) * 0.3) * 0.065;
    sky += (vec3(0.94, 0.96, 1.0) * star * 0.72 + vec3(0.55, 0.58, 0.82) * mw) * nightF * (1.0 - uStorm);
  }

  // the moon: the night key light has a visible source, so the dune shadows
  // actually point away from something in the sky
  if (uMoonF > 0.01){
    float mdot = max(dot(d, uMoonDir), 0.0);
    float halo = pow(mdot, 900.0) * 0.55 + pow(mdot, 60.0) * 0.10 + pow(mdot, 7.0) * 0.022;
    sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;
    // the disc is only ~1.5° wide, so the maria are evaluated inside it — projecting the whole
    // sky through a gnomonic UV would divide by ~0 behind the moon and feed sin() values near
    // 1e10, which is enough to NaN the entire dome white
    if (mdot > 0.9990){
      float disc = smoothstep(0.99930, 0.99958, mdot);
      vec3 ma = normalize(uMoonDir);
      vec3 mt = normalize(cross(vec3(0.0, 1.0, 0.0), ma));
      vec3 mb = cross(ma, mt);
      vec2 mp = vec2(dot(d, mt), dot(d, mb)) / max(mdot, 0.999);
      float r = length(mp) / 0.0265;
      float maria = fbm2(mp * 110.0 + 4.0);
      vec3 moonCol = mix(vec3(0.96, 0.97, 1.0), vec3(0.54, 0.59, 0.74), smoothstep(0.34, 0.74, maria));
      moonCol *= 1.0 - 0.34 * smoothstep(0.45, 1.0, r);   // limb darkening keeps it a sphere
      sky += moonCol * disc * 2.2 * uMoonF;
    }
  }

  // High dust veils. A smooth two-colour gradient is the main reason the dome reads as a flat
  // colour field: wind-sheared cirrus gives the sky structure, and drifting bands give it time.
  // Projected onto a plane at unit height so the pattern stays the same size overhead instead of
  // converging at the zenith.
  if (y > 0.012){
    vec2 cp = d.xz / max(y, 0.05);
    float veil = fbm3(vec2(cp.x * 0.40, cp.y * 1.30) + vec2(uTime * 0.0035, uTime * 0.0012));
    float filament = fbm3(vec2(cp.x * 1.7, cp.y * 5.4) - vec2(uTime * 0.0085, 0.0));
    float cover = smoothstep(0.50, 0.79, veil) * (0.30 + 0.80 * smoothstep(0.30, 0.74, filament));
    // cp = d.xz / y diverges toward the horizon, so the filament field goes far above Nyquist
    // within a few degrees of it and aliased into the flat white scratches that dominated every
    // driving frame. The veils now start well above the horizon line.
    float fade = smoothstep(0.075, 0.34, y) * (1.0 - smoothstep(0.62, 0.98, y));
    // +1e-4 keeps the horizontal normal finite when the view points straight at the zenith
    vec2 sd = normalize(vec2(d.x, d.z) + 1e-4);
    vec2 sdSun = normalize(vec2(uSunDir.x, uSunDir.z) + 1e-4);
    float sunward = pow(max(dot(sd, sdSun), 0.0), 1.6);
    // sunward veils catch the key light; the rest of the field stays a cool, thin grey
    vec3 veilCol = mix(vec3(0.55, 0.56, 0.68), vec3(1.00, 0.83, 0.65), 0.25 + sunward * 0.75);
    // A storm lifts its dust *above* the weather layer, so the high veils thicken rather than
    // being painted out by the ochre below — suppressing them is what turned the old storm sky into
    // one flat brown disc with no structure and no motion overhead.
    veilCol = mix(veilCol, vec3(0.85, 0.52, 0.27), uStorm * 0.8);
    float veilW = (0.032 + 0.72 * dayF + 0.39 * duskF) * (1.0 + uStorm * 1.6);
    sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));
  }

  // Tableland lit along the rim, then a closer escarpment. The extra
  // stepped fissures turn broad silhouettes into distinct rock terraces.
  if (y < 0.31) {
    float az = atan(d.z, d.x);
    vec2 rimDir = normalize(d.xz + 0.00001);
    float crest = mesa(az, 1.7, 3.8);
    float fine = fbm3(rimDir * 41.0);
    float teeth = fbm3(rimDir * 87.0 + 5.4);
    float farLine = 0.103 + crest*0.085 + smoothstep(0.62,0.93,crest)*0.020 + teeth*0.018;
    float nearLine = 0.046 + mesa(az,9.4,6.3)*0.079 + fine*0.021;
    float bed = fbm3(rimDir*27.0 + vec2(y*13.0, y*22.0));
    float scarp = smoothstep(0.32,0.70,bed + 0.06*sin(y*450.0+bed*5.0));
    vec3 farRock = mix(vec3(0.022,0.036,0.070),mix(vec3(0.53,0.24,0.136),vec3(0.65,0.396,0.23),dayF),twilight);
    vec3 nearRock = mix(vec3(0.014,0.02,0.041),vec3(0.35,0.166,0.098),twilight);
    farRock *= 1.0 + (teeth-0.5) * smoothstep(0.06,0.22,y) * 0.12;
    nearRock *= 1.0 + (scarp-0.5) * smoothstep(0.03,0.13,y) * 0.24;
    float ridgeA = 1.0 - uStorm * 0.8;
    sky = mix(sky, mix(farRock,hor,0.34 * (1.0-smoothstep(0.075,0.205,y))), (1.0-smoothstep(farLine-0.0015,farLine+0.0015,y))*ridgeA);
    sky = mix(sky, mix(nearRock,hor,0.34 * (1.0-smoothstep(0.02,0.15,y))), (1.0-smoothstep(nearLine-0.0015,nearLine+0.0015,y))*ridgeA);
  }

  // Dust load by altitude. The column of air you look through is many times longer at the horizon
  // than overhead, so the same suspension paints a bright butterscotch band on the skyline and only
  // a thin maroon wash at the zenith. The old version lerped the whole dome toward one brown at one
  // weight — that flat tint is the other half of why the storm looked like a filter, not weather.
  float am = min(1.0 / (0.20 + max(y, 0.0) * 1.55), 5.0);
  vec3 dustLow  = vec3(0.78, 0.44, 0.19);
  vec3 dustHigh = vec3(0.23, 0.095, 0.055);
  vec3 dustCol = mix(dustLow, dustHigh, smoothstep(0.03, 0.72, y)) * (0.42 + uDayRaw * 0.78);
  sky = mix(sky, dustCol, min(uStorm * am * 0.5, 0.93));
  // Billows blown along the base of the dome. This is the only motion in the storm that is not
  // particle-sized, and it is what tells you the wall out there is travelling.
  if (uStorm > 0.02 && y < 0.34){
    vec2 bp = vec2(atan(d.z, d.x) * 2.6 + uTime * 0.055, y * 7.0 - uTime * 0.022);
    float band = fbm3(bp) * 0.6 + fbm3(bp * 2.7 + 3.1) * 0.4;
    float billow = smoothstep(0.44, 0.88, band) * (1.0-smoothstep(0.01, 0.34, y));
    sky = mix(sky, dustLow * (0.5 + uDayRaw * 0.8), billow * uStorm * 0.55);
  }
  gl_FragColor = vec4(sky, 1.0);
  #include <colorspace_fragment>
}`;

export function createSky(scene) {
  // RETAINED RUNTIME PRIMITIVE — the sky, not a prop: SKY_VS throws the position away the moment it
  // reads it (`vDir = normalize(position)`, line 6) and SKY_FS colours each fragment from that
  // direction alone — no UV, no vertex data, no light, no fog — so a GLB shell would be this same
  // sphere wearing this same shader, and the shader is live: Environment.update() rewrites its whole
  // uniform block every frame (environment.js:259) and the storm billows are fbm in uTime. Both
  // numbers below are ray-measured, not guessed (tools/dome-direction-error.mjs, output archived in
  // tools/logs/dome-direction-error-2026-09-27.txt): 48 × 32 leaves 0.0036° of chord error on the
  // direction at the rim, under a ninetieth of the sun disc's 0.314° ramp, and going 4 × finer buys back
  // 0.0027° of it; 7000 is a parallax knob instead — the dome never moves and the eye gets up to
  // 132 m off its centre, so the sky lands up to 1.08° off the true view direction (offset/radius).
  const geo = new THREE.SphereGeometry(7000, 48, 32);
  const mat = new THREE.ShaderMaterial({
    vertexShader: SKY_VS, fragmentShader: SKY_FS,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, 0.2) },
      uMoonDir: { value: new THREE.Vector3(0, 1, 0) },
      uMoonF: { value: 0 },
      uDay: { value: 0.8 }, uDayRaw: { value: 0.8 }, uStorm: { value: 0 }, uTime: { value: 0 },
    },
    side: THREE.BackSide, depthWrite: false, fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat);
  // Draw after opaque geometry so the sky's fractal shader runs only in
  // visible gaps. It still sorts ahead of the transparent dust, lights and FX.
  mesh.renderOrder = 999;
  mesh.frustumCulled = false;
  scene.add(mesh);
  // Metals need an irradiance map, and the only honest source for one on Mars is this dome. The
  // mirror shares the material, so it tracks every uniform for free and PMREM can sample the sky
  // without the whole settlement being re-rendered six times per refresh.
  const envScene = new THREE.Scene();
  envScene.add(new THREE.Mesh(geo, mat));
  return {
    mesh, mat, envScene,
    setSun(dir, day, storm, time, moonDir, moonF, dayRaw) {
      mat.uniforms.uSunDir.value.copy(dir);
      mat.uniforms.uDay.value = day;
      mat.uniforms.uDayRaw.value = dayRaw ?? day;
      mat.uniforms.uStorm.value = storm;
      mat.uniforms.uTime.value = time;
      if (moonDir) mat.uniforms.uMoonDir.value.copy(moonDir);
      mat.uniforms.uMoonF.value = moonF || 0;
    },
  };
}
