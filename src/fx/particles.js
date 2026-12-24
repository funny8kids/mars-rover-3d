import * as THREE from 'three';

// Both shaders are JS template literals: a backtick inside either one ends the string early, which
// kills the whole module graph with a syntax error the browser only reports when it parses it.
// `node --check src/fx/particles.js` catches it in one second.
const VS = `
attribute float aLife; attribute float aSize;
uniform float uPixelRatio, uMaxSize, uNearFade, uFocal;
varying float vLife;
varying float vNear;
void main(){
  vLife = aLife;
  vec4 mv = modelViewMatrix * vec4(position,1.0);
  float dist = max(-mv.z, 1.0);
  // Uncapped, a mote 1 m from the lens covers the whole screen; the DOF pass then smears it
  // into a flat orange disc that dominates the frame. Clamp the sprite and dissolve it near.
  gl_PointSize = min(aSize * (uFocal / dist), uMaxSize) * uPixelRatio;
  vNear = smoothstep(uNearFade * 0.3, uNearFade, dist);
  gl_Position = projectionMatrix * mv;
}`;
const FS = `
precision mediump float;
varying float vLife;
varying float vNear;
uniform vec3 uColor0, uColor1;
uniform float uOpacity, uFadeIn, uInner;
void main(){
  vec2 uv = gl_PointCoord - 0.5;
  float d = length(uv);
  float a = smoothstep(0.5, uInner, d) * vNear;
  if (a <= 0.001 || vLife >= 1.0 || vLife < 0.0) discard;
  float t = vLife;
  vec3 c = mix(uColor0, uColor1, t);
  float fade = (1.0 - t) * smoothstep(0.0, uFadeIn, t);
  gl_FragColor = vec4(c, a * uOpacity * fade);
}`;

// A shared, periodic four-channel density field. R holds band-limited detail,
// GB displace the edge, A stores a lower-frequency field for the cloud core.
// The field is evaluated once on load. Per-fragment cost is two filtered taps.
let density;
function cloudDensity() {
  if (density) return density;
  const side = 128, n = side * side;
  const pixels = new Uint8Array(n * 4);
  const grid = new Float32Array(n);
  let state = 8406;
  for (let i = 0; i < n; i++) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    grid[i] = state / 4294967296;
  }
  function smooth(x) { return x*x*(3-2*x); }
  function field(x, y, cells, off) {
    const u = x * cells / side, v = y * cells / side;
    const i = u | 0, j = v | 0;
    const a = smooth(u-i), b = smooth(v-j);
    const next = (i+1) % cells;
    const row = off + j * cells, below = off + ((j+1) % cells) * cells;
    return (grid[row+i]*(1-a)+grid[row+next]*a)*(1-b)
      + (grid[below+i]*(1-a)+grid[below+next]*a)*b;
  }
  for (let y = 0; y < side; ++y) for (let x = 0; x < side; ++x) {
    const p = (x+y*side)*4;
    pixels[p] = 255 * (field(x,y,8,0)*.42 + field(x,y,16,110)*.30
      + field(x,y,32,600)*.18 + field(x,y,64,5000)*.10);
    pixels[p+1] = 255 * field(x,y,5,44);
    pixels[p+2] = 255 * field(x,y,6,125);
    pixels[p+3] = 255 * field(x,y,10,1552);
  }
  density = new THREE.DataTexture(pixels, side, side);
  density.wrapS = density.wrapT = THREE.RepeatWrapping;
  density.generateMipmaps = true;
  density.magFilter = THREE.LinearFilter;
  density.minFilter = THREE.LinearMipmapLinearFilter;
  density.needsUpdate = true;
  return density;
}

const GROUND_VS = `
  attribute float aLife, aSize, aSeed;
  uniform float uPixelRatio, uMaxSize, uNearFade, uFocal, uScale;
  uniform vec3 uSun;
  varying vec3 vPart;
  #if defined(STREAK) || defined(WIND)
    attribute vec3 aVelocity;
    varying vec3 vAxis;
  #endif
  #ifndef STREAK
    #ifdef GROUND
      attribute float aClearance;
      varying vec3 vGround;
    #endif
    varying vec3 vKey;
  #endif
  void main(){
    if(aLife>=1. || aSize<=0.){
      gl_PointSize=1.; gl_Position=vec4(2.,2.,2.,1.); return;
    }
    vec4 eye = modelViewMatrix * vec4(position, 1.);
    float dist = max(.01, -eye.z);
    float px = aSize*uScale*uFocal/dist;
    float nearMask = smoothstep(.42*uNearFade, uNearFade, dist);
    #if defined(STREAK) || defined(WIND)
      vec3 vel = mat3(modelViewMatrix) * aVelocity;
      vec2 motion = vel.xy + eye.xy*vel.z/dist;
      float len = length(motion);
      vAxis = vec3(len>.001 ? motion/len : vec2(1.,0.), min(1.,len*.20));
    #endif
    #ifdef STREAK
      px *= .79 + .64*vAxis.z;
      #ifdef SPARK
        px *= .55 + .68*aSeed;
      #endif
    #else
      vec3 light = mat3(viewMatrix)*uSun;
      vKey = vec3(light.xy, max(0.,dot(-uSun, normalize(cameraPosition-position))));
      #ifdef GROUND
        float radius = min(px,uMaxSize)*dist/(2.*uFocal);
        vGround = vec3(viewMatrix[1].xy, aClearance / max(.01,radius));
      #endif
    #endif
    gl_PointSize = max(1.,min(px,uMaxSize)*uPixelRatio);
    vPart = vec3(aLife, aSeed, nearMask*smoothstep(.22,1.8,px));
    gl_Position = projectionMatrix * eye;
  }`;

const GROUND_FS = `
  uniform vec3 uColor0, uColor1;
  uniform float uOpacity, uFadeIn, uNight, uAspect;
  varying vec3 vPart;
  #if defined(STREAK) || defined(WIND)
    varying vec3 vAxis;
  #endif
  #ifndef STREAK
    uniform sampler2D uNoise;
    varying vec3 vKey;
    #ifdef GROUND
      varying vec3 vGround;
    #endif
  #endif
  void main(){
    float t = vPart.x, seed = vPart.y;
    vec2 uv = vec2(gl_PointCoord.x-.5, .5-gl_PointCoord.y)*2.;
    float fade = vPart.z * smoothstep(0.,uFadeIn,t) * (1.-t);
    vec3 c = mix(uColor0,uColor1,t);
    float alpha;
    #ifdef STREAK
      float x = dot(uv,vAxis.xy), y = dot(uv,vec2(-vAxis.y,vAxis.x));
      #ifdef SPARK
        // A hot, narrow tip and a short exposure tail along the projected velocity.
        float tip = smoothstep(-.98,.51,x) * (1.-smoothstep(.48,.76,x));
        float crossSection = abs(y) * (8.+vAxis.z*6.);
        float arc = exp(-crossSection*crossSection);
        float bloom = exp(-crossSection*.74)*.20;
        alpha = tip * (arc+bloom) * (.73+seed*.48);
        c *= (1.12 + 1.92*arc) * (1.-t*.3);
      #else
        // Small angular fragments change aspect as they tumble. Salt stretches
        // downwind while gravel tumbles through a much shorter trajectory.
        float w = uAspect * (1.+vAxis.z*1.2);
        float edge = abs(y+.078*x*sin(13.*t+seed*50.)) * w + abs(x)*.49;
        alpha = (1.-smoothstep(.40,.89,edge)) * (1.-smoothstep(.47,.93,abs(x)));
        c *= (.64+seed*.43) * (1.+.5*sign(y-.15*x));
      #endif
    #else
      vec2 offset = fract(vec2(seed*31.,seed*19.));
      vec2 param = uv;
      #ifdef WIND
        // Project the wind into this camera. A sheet sliding across the road
        // becomes a broad curl when it turns toward the lens.
        param = vec2(dot(uv,vAxis.xy),dot(uv,vec2(-vAxis.y,vAxis.x)));
        param.y *= .6+.4*vAxis.z;
      #endif
      param.y *= uAspect * (.87 + seed*.29);
      vec4 rough = texture2D(uNoise, param*.26 + offset + vec2(t*.19,-t*.14));
      vec2 p = param + (rough.gb-.5)*.47;
      vec4 billow = texture2D(uNoise, p*.47 + offset.yx + vec2(-t*.10,t*.07));
      float turbulence = (billow.r-.50)*1.91 + (rough.a-.5)*.46;
      float core = max(0., 1.-dot(p,p)*1.12 + turbulence*.56);
      float envelope = 1.-smoothstep(.50,1.,dot(uv,uv));
      #ifdef GROUND
        // Fade before the depth test intersects the ground. The camera can
        // bank, so project its local up vector instead of clipping screen Y.
        envelope *= smoothstep(.02,.51/uAspect,dot(uv,vGround.xy)+vGround.z);
      #endif
      alpha = envelope * smoothstep(.04,1.24,core) * (.82 + turbulence*.55);
      float light = dot(p,vKey.xy)*.36 + vKey.z*.24 + turbulence*.24;
      c *= mix(vec3(.92+light),vec3(.48,.60,.78),uNight);
    #endif
    #ifndef SPARK
      c *= mix(vec3(1.),vec3(.16,.21,.32),uNight);
    #endif
    alpha *= uOpacity * fade;
    if(alpha<.001) discard;
    gl_FragColor = vec4(c, min(1.,alpha));
  }`;

export class ParticlePool {
  constructor(scene, count, opts = {}) {
    this.count = count;
    const pos = new Float32Array(count * 3);
    const life = new Float32Array(count).fill(1);
    const size = new Float32Array(count);
    // RETAINED RUNTIME PRIMITIVE — an attribute carrier, not a shape: no faces at all, just `position`
    // +`aLife`+`aSize` written by the pool every frame and drawn as points by the vertex shader.
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('aLife', new THREE.BufferAttribute(life, 1));
    geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 4000);
    const style = opts.style;
    this.trim = !!style;
    if (this.trim) geo.setDrawRange(0,0);
    const streak = style === 'spark' || style === 'chip';
    const velocity = new Float32Array(count * 3);
    if (style) {
      const seed = Float32Array.from({length:count}, (_,i) => ((i+1) * .61803398875) % 1);
      geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
      if (streak || opts.wind) geo.setAttribute('aVelocity', new THREE.BufferAttribute(velocity, 3));
      if (opts.ground) {
        this.clearance = new Float32Array(count).fill(8);
        geo.setAttribute('aClearance', new THREE.BufferAttribute(this.clearance, 1));
      }
    }
    for (const [key, attr] of Object.entries(geo.attributes)) {
      if (key !== 'aSeed') attr.setUsage(THREE.DynamicDrawUsage);
    }
    const mat = new THREE.ShaderMaterial({
      defines: {
        ...(style === 'spark' && {SPARK:1}),
        ...(streak && {STREAK:1}),
        ...(opts.ground && {GROUND:1}),
        ...(opts.wind && {WIND:1}),
      },
      vertexShader: style ? GROUND_VS : VS, fragmentShader: style ? GROUND_FS : FS,
      uniforms: {
        ...(style ? {
          uNoise: {value: streak ? null : cloudDensity()},
          uSun: {value:new THREE.Vector3(.6,.8,0)},
          uNight: {value:0},
          uScale: {value: opts.scale ?? 1},
          uAspect: {value: opts.aspect ?? 1},
        } : {}),
        uColor0: { value: new THREE.Color(opts.color0 || 0xffffff) },
        uColor1: { value: new THREE.Color(opts.color1 || 0x222222) },
        uOpacity: { value: opts.opacity ?? 0.8 },
        // A puff is brightest while it is still at its birth size, so a pool of growing sprites
        // draws as bright dots with the dim giants nobody notices between them. `fadeIn` holds a
        // puff invisible until it has grown that share of its life. Measured on the MET 8 ascent
        // frame: the smoke pool's default 0.05 leaves the exhaust trail a dotted line (37 of 102
        // rows along it carry no smoke at all), 0.14 makes it continuous (5 of 102). It does not,
        // on its own, stop the trail reading as separate puffs — see the note on the wake in
        // main.js's seedPlumes. 0.05 is the historical constant for every other pool.
        uFadeIn: { value: opts.fadeIn ?? 0.05 },
        uPixelRatio: { value: 1 },
        uMaxSize: { value: opts.maxSize ?? 52 },
        // Where the sprite's alpha stops being flat and starts ramping to the rim, in point-coord
        // units. 0.14 is the historical shape: a disc is solid out to 28 % of its radius, so a pile
        // of overlapping discs prints one crisp circle per puff — which is what made the launch cloud
        // read as balloons rather than smoke. Measured, not tasted: halving uOpacity left every
        // outline exactly as sharp (band contrast 21.5 against 33.0, correlation 0.956), so the
        // defect lives in the profile, not in the amplitude. A pool whose sprites are a *volume*
        // wants the ramp to start at the centre; a mote wants the flat dot.
        uInner: { value: opts.inner ?? 0.14 },
        uNearFade: { value: opts.nearFade ?? 2.6 },
        // Pixels-per-metre over focal length, in CSS pixels: `aSize * uFocal / dist` is a pinhole
        // camera, so a pool whose `aSize` really is metres draws at its real angular size. 160 is the
        // historical literal and it is *not* a focal length — this rig's is 837 at the driving fov —
        // so every pool left on the default draws each sprite 5.2x narrower than the metres it was
        // seeded with. For a mote that is a deliberate cheat (a 0.35 m grain of salt has to be visible
        // at 30 m or the storm is empty), and the sizes were frame-tuned under it, so it stays. For a
        // pool whose sprites are a volume it is the whole defect: a 4.5-10 m puff of exhaust drawn as a
        // 2 m dot over a 150 m pad is a scatter of specks, not a cloud, and no amount of re-seeding or
        // opacity fixes a size error by changing the count. `phys` opts the pool in; main.js then
        // writes the camera's actual focal every frame, because the fov animates.
        uFocal: { value: opts.focal ?? 160 },
      },
      transparent: true, depthWrite: false,
      blending: opts.additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    });
    this.points = new THREE.Points(geo, mat);
    this.points.frustumCulled = false;
    this.points.renderOrder = opts.renderOrder || 5;
    scene.add(this.points);
    this.pos = pos; this.life = life; this.sizeArr = size;
    this.size0 = new Float32Array(count);
    this.vel = velocity;
    this.ttl = new Float32Array(count);
    this.age = new Float32Array(count);
    this.grav = opts.gravity ?? -3.0;
    this.drag = opts.drag ?? 0.98;
    this.sizeGrow = opts.sizeGrow ?? 1;
    // Opted into a per-frame `uFocal` from the live camera — see the uniform's note.
    this.phys = opts.phys ?? false;
    // `advect` treats the wind argument as a target velocity in m/s rather than an
    // acceleration, which is what airborne dust actually does: it is carried, not pushed.
    this.advect = opts.advect ?? 0;
    this.floorAt = opts.floorAt || null;
    this.bounce = opts.bounce ?? 0;
    // Horizontal speed retained per 1/60 s of contact, integrated like drag.
    this.skid = opts.skid ?? 1;
    this.head = 0;
    this.geo = geo; this.mat = mat;
  }
  emit(x, y, z, vx, vy, vz, ttl, size) {
    const i = this.head; this.head = (this.head + 1) % this.count;
    this.pos[i * 3] = x; this.pos[i * 3 + 1] = y; this.pos[i * 3 + 2] = z;
    this.vel[i * 3] = vx; this.vel[i * 3 + 1] = vy; this.vel[i * 3 + 2] = vz;
    this.ttl[i] = ttl; this.age[i] = 0; this.sizeArr[i] = size; this.size0[i] = size; this.life[i] = 0;
  }
  update(dt, windX = 0, windZ = 0, audioBoost = 0) {
    const { pos, vel, life, age, ttl, sizeArr, size0, grav, drag, count, sizeGrow, advect, floorAt, bounce, skid } = this;
    const d = Math.pow(drag, dt * 60);
    const keep = floorAt ? Math.pow(skid, dt * 60) : 0;
    let first = count, last = -1;
    for (let i = 0; i < count; i++) {
      if (life[i] >= 1) continue;
      age[i] += dt;
      const t = age[i] / ttl[i];
      if (t >= 1) { life[i] = 1; continue; }
      life[i] = t;
      first = Math.min(first,i);
      last = i;
      const i3 = i * 3;
      vel[i3 + 1] += grav * dt * (1 + audioBoost);
      if (advect) {
        vel[i3] += (windX - vel[i3]) * advect * dt;
        vel[i3 + 2] += (windZ - vel[i3 + 2]) * advect * dt;
      } else {
        vel[i3] += windX * dt; vel[i3 + 2] += windZ * dt;
      }
      vel[i3] *= d; vel[i3 + 1] *= d; vel[i3 + 2] *= d;
      pos[i3] += vel[i3] * dt; pos[i3 + 1] += vel[i3 + 1] * dt; pos[i3 + 2] += vel[i3 + 2] * dt;
      if (floorAt) {
        const gy = floorAt(pos[i3], pos[i3 + 2]);
        if (this.clearance) this.clearance[i] = Math.max(0,pos[i3+1]-gy);
        if (pos[i3 + 1] < gy) {
          pos[i3 + 1] = gy;
          if (vel[i3 + 1] < 0) vel[i3 + 1] = -vel[i3 + 1] * bounce;
          vel[i3] *= keep; vel[i3 + 2] *= keep;
        }
      }
      // Growth is a share of the puff's own life, not of wall-clock seconds. The old line was
      // `sizeArr[i] *= 1 + (sizeGrow - 1) * dt`, which compounds once per *frame*, so a puff ended
      // at e^((sizeGrow-1)·ttl) times its birth size — and `ttl` spans 300× across the pools
      // (0.16 s for a spark, 10 s for the pad cloud). Measured live on the frame that reported this:
      // a 2.6 m cryo-steam puff (`sizeGrow: 2.9`, ttl 2.2-3.2 s) drew at up to 817 m across, and a
      // 4.5-10 m pad puff reached 14,857 m. Nothing looks like that; the vertex shader's pixel cap
      // clamps every one of them to exactly `uMaxSize`, so a cloud of long-lived sprites renders as
      // a set of identical discs — which is the string of pearls the MET 8 ascent frame showed under
      // the booster, and why no amount of re-seeding the trail removed it.
      sizeArr[i] = size0[i] * (1 + (sizeGrow - 1) * t);
    }
    // A calm frame has no storm. Avoid sending thousands of idle entries
    // and drawing their points. Wrapped live ranges still use a single draw.
    if (this.trim) {
      if (last < 0) { this.geo.setDrawRange(0,0); return; }
      this.geo.setDrawRange(first,last-first+1);
    }
    for (const name in this.geo.attributes) {
      if (name === 'aSeed') continue;
      const attr = this.geo.attributes[name];
      if (this.trim) {
        attr.clearUpdateRanges();
        attr.addUpdateRange(first*attr.itemSize, (last-first+1)*attr.itemSize);
      }
      attr.needsUpdate = true;
    }
  }
  setPixelRatio(r) { this.mat.uniforms.uPixelRatio.value = r; }
}

export function createFX(scene, quality) {
  const P = quality.particles;
  const fx = {};
  // Wheel puffs and the cleaning lance share the original emission units.
  // Scale converts these units to metres. Size growth is relative to birth.
  fx.dust = new ParticlePool(scene, Math.round(700 * P), { style:'cloud', ground:true, aspect:1.19, scale:.37, phys:true, color0:0xaf7659, color1:0xb78263, opacity:.27, gravity:-.42, drag:.967, sizeGrow:2.6, maxSize:188, nearFade:3.3 });
  fx.driftSmoke = new ParticlePool(scene, Math.round(400 * P), { style:'cloud', ground:true, aspect:1.12, scale:.42, phys:true, color0:0x90807a, color1:0xb39583, opacity:.31, gravity:.22, drag:.964, sizeGrow:3.4, maxSize:215, nearFade:3.65 });
  fx.grit = new ParticlePool(scene, Math.round(260 * P), { style:'chip', aspect:1.64, phys:true, color0:0x89523a, color1:0x633826, opacity:.96, gravity:-3.71, drag:.989, sizeGrow:.79, bounce:.28, skid:.91, maxSize:13, nearFade:3.1 });
  fx.spark = new ParticlePool(scene, Math.round(600 * P), { style:'spark', scale:.15, phys:true, color0:0xffc373, color1:0xff4510, opacity:1, gravity:-6.2, drag:.992, additive:true, sizeGrow:.64, maxSize:40 });
  // `phys`, and the reason is a reading off the probe rather than a taste: the launch camera sits
  // 98-130 m from the deck, the exhaust column it films projects 138 px (`plume().sheath[0].colPx`),
  // and this pool's 2.6-5.4 m sprites — sized off `mouth`, so already metres, like every other number
  // on the deck — drew 5-7 px through the 160 px-per-metre mote fudge. Three to five percent of the
  // column they are supposed to be flickering on, i.e. invisible; the identical defect that put
  // `fx.smoke` on `phys` ("11 px against a flame column that projects at 138"). On the real focal the
  // same sprites draw 14-21 px, 10-15 % of the column, which is the band where a puff reads as a
  // livening core rather than as a disc. `maxSize` 40 is above every reading the probe gives at the
  // launch range, so it is a guard for a camera that comes in close, not a clamp on this one, and
  // `nearFade` dissolves a sprite that gets within 2 m of the lens.
  fx.flame = new ParticlePool(scene, Math.round(1400 * P), { color0: 0xfff8e0, color1: 0xff4400, opacity: 1, gravity: 1.0, drag: 0.97, additive: true, sizeGrow: 1.06, phys: true, maxSize: 40, nearFade: 2.0 });
  // The launch spends this pool twice over at once: a wake behind the vehicle and an apron on the
  // deck under it. The old 1200·P cap (840 slots at standard quality) was already 67% consumed by
  // the wake alone — 567 live sprites measured at MET 15 — before the pad cloud asked for anything,
  // and a ring buffer that wraps under live particles strobes rather than dimming. The extra slots
  // cost tens of KB of attributes and one pass over idle entries per frame; nothing but the launch
  // fills them.
  // The one pool that is a *volume* rather than a mote, so it is the one pool whose sprites have to
  // overlap. Two measured numbers say they already do: along the exhaust trail the median gap between
  // neighbouring near-axis puffs is 0.52 m against a 10.8 px (about 9 m) drawn diameter, so 56 of 56
  // adjacent pairs overlap, and the MET 8 band averages 4.65 puffs deep. The cloud therefore was not
  // short of sprites — it was drawing each one as a flat-topped disc. Hence `inner: 0`, which takes
  // the plateau out of the profile, and *not* more opacity: halving `opacity` left every outline just
  // as crisp (band contrast 21.5 against 33.0, correlation 0.956). `fadeIn` 0.14 (against the 0.05
  // every other pool uses) is the other measured fix — at the default the same frame had 37 of 102
  // rows along the trail carrying no smoke at all; at 0.14 it has 5.
  // `phys` because every number this pool is seeded with is metres: a 4.5-10 m pad puff and a
  // mouth-fraction trail puff drawn through the mote fudge came out at 11 px against a flame column
  // that projects at 138, i.e. a 150 m pad carrying ~1,800 specks rather than one rolling mass. The
  // cap goes with it — the historical 52 px is a *mote* cap, and at the focal this pool now uses a
  // 26 m puff at the launch camera's widest measured range (165 m, read off `framing()` at MET 0.3)
  // wants 111 px. Left at 52 it would clamp the
  // whole cloud back to identical discs, which is the string-of-pearls defect the size law was
  // written to kill. 340 device px is half the frame's height: past that a puff is a fade, not a
  // shape, and `nearFade` dissolves what gets closer to the lens than that anyway.
  fx.smoke = new ParticlePool(scene, Math.round(2400 * P), { color0: 0xd8c8bc, color1: 0x5a4a42, opacity: 0.26, gravity: 1.6, drag: 0.975, sizeGrow: 2.6, fadeIn: 0.14, inner: 0, phys: true, maxSize: 340 });
  // The leak starts cool and dense, warms as it picks up dust and rises in the wind.
  fx.steam = new ParticlePool(scene, Math.round(500 * P), { style:'cloud', aspect:.92, phys:true, color0:0xd4e2e6, color1:0x999690, opacity:.135, gravity:.67, drag:.977, sizeGrow:4.25, maxSize:260, nearFade:3.2 });
  // Keep the launch deck on separate pools with emission sizes in metres.
  // Water deluge: the trench is flooded before ignition and the jet turns it to steam, so this is the
  // white mass at the mount while the smoke is the grey mass rolling out past it. It rises (gravity
  // +0.9, the only pool besides `smoke` that is buoyant) and it is the one place a near-white puff is
  // correct, because it really is water vapour rather than soot.
  // Why these pools are multi-scale, stated as the reading that can actually be re-taken:
  // `__RSB.plume().deck.<pool>.size`, which walks the live buffer and returns the alive sprites'
  // `aSize` quantiles — the CPU update rewrites `aSize` every frame, so those are the *current*
  // metres, not the seeded ones. A single-scale fill cannot produce a spread, so p10/p50/p90/max over
  // the live buffer *is* the test. An earlier note here claimed a column-mean of "mean R 167-191
  // across all sixteen columns" and that reading is not reproducible — averaging a horizontal band
  // across the frame pulls the terrain into the same number as the cloud, so it scores a flat sheet
  // and a good one identically. What the buffers hold now (quality 'std', the launch camera at its
  // 98 m closest / 130 m pulled back): deluge 3.76 / 7.38 / 12.14 / 15.37 m over 180 live sprites at
  // MET 4 and 4.08 / 8.74 / 14.88 / 21.83 m over 262 at MET 8; sandblast 3.72 / 6.83 / 10.36 /
  // 13.14 m over 180 and 4.57 / 7.81 / 12.66 / 17.76 m over 221. That is 4.1× → 5.4× of spread on
  // the deluge and 3.5× → 3.9× on the sand, against the ~2:1 band they were first seeded with.
  // Re-sampling the same sequence moves each digit by under a metre and the counts by seven sprites —
  // the claim being made is the ratio, not the digits. The structure a volume needs is *adjacent*
  // puffs differing in optical depth: two same-size puffs overlapping at any offset average to a flat
  // wash, while a 3 m puff inside a 12 m one leaves a visible core.
  // The other half of the contract, and the one that was being violated before these pools were
  // re-sized: the launch camera closes to 98 m at y 6-7 m, so a deck puff that reaches the lens draws
  // as a flat veil over the whole frame. The same probe carries `.nearest`, `.lt60` and `.pxMax` for
  // that — MET 2.5-8, no live sprite of any deck pool is inside 60 m of the lens (`lt60` is 0 in all
  // four, nearest reading 64.7 m) and the largest single sprite is 103 px of a 696 px frame. Treat "a
  // sprite over ~150 px within 60 m of the camera" as the failure this ceiling guards.
  // `flame` was the one deck pool left on the 160 px-per-metre fudge, which put it at 5-7 px against a
  // 138 px exhaust column — the flicker it exists to add was below one pixel of contrast per frame. It
  // is on `phys: true` now, and re-probed at the same MET 4.02 and the same dusk light: `.pxMax` reads
  // 23-24 px, i.e. ~0.13 of the column, so a sprite is a mouthful of the flame it is supposed to be
  // boiling rather than a speck on it.
  fx.deluge = new ParticlePool(scene, Math.round(1200 * P), { color0: 0xf3f1ee, color1: 0x9fa9b0, opacity: 0.33, gravity: 0.9, drag: 0.968, sizeGrow: 2.0, fadeIn: 0.10, inner: 0, phys: true, maxSize: 300, nearFade: 3.0 });
  // Sand swept out by the blast front, not smoke: it is a thin curtain riding *ahead* of the cloud,
  // low over the deck, warm-brown, and short-lived because the sand it is made of runs out. `inner`
  // stays off zero here — a dust curtain is a wall of fine grains, so a flatter profile reads closer
  // than a soft volume does, and at 3-6 m it is smaller than any neighbouring smoke puff anyway.
  // The curtain's colour is a measured choice, not a taste one. In the wide frame the bare sand
  // behind the cloud reads (120, 56, 60) and the sand-lifted deck reads (151, 108, 99): lifted, but
  // only by desaturation, so the curtain printed as "the ground is paler here" instead of as a wall
  // moving across it. Suspended martian dust is *brighter* than the regolith it lifts off (the fine
  // fraction is less iron-stained than the surface), so color0 is now well above the ground's own
  // red and the pair straddles it, which gives the front an edge against both the sand and the smoke.
  fx.sandblast = new ParticlePool(scene, Math.round(700 * P), { color0: 0xe0b489, color1: 0x8a5f3e, opacity: 0.40, gravity: -1.6, drag: 0.962, sizeGrow: 1.9, fadeIn: 0.08, inner: 0.05, phys: true, maxSize: 200, nearFade: 2.2 });
  // Three layers, not one sheet of static. A real dust storm is sorted by grain size: sand hopping
  // centimetres off the deck, silt in suspension, and fines high up moving slowly. Each layer gets
  // its own sprite scale, opacity and life so they separate in the frame instead of averaging into
  // one flat orange wash, and their wind multipliers follow the boundary layer — faster with height.
  const SP = quality.stormParticles;
  // `skid` is the ground-contact drag and `bounce` the rebound share; both were tuned against the
  // boundary-layer reading in tools/storm-layer-probe.js, whose target is the along-wind median as a
  // fraction of storm speed rising salt → susp → haze. Saltation algebra (hop band median 0.24 m at
  // g = 2.4 m/s² ⇒ impact 1.07 m/s) says a share of 0.32 dies out in 0.4 s and the layer settles into
  // skidding, while 0.72 gives a total hop time of 2v/(g(1-b)) ≈ 3.2 s against salt's 3.4 s life, so a
  // grain that is born hopping stays hopping.
  fx.salt = new ParticlePool(scene, Math.round(SP * 0.50), { style:'chip', aspect:3.5, color0:0xc48a65, color1:0x89553e, opacity:.65, gravity:-2.4, drag:.996, sizeGrow:1.04, maxSize:17, nearFade:3.1, advect:1.0, bounce:.72, skid:.98 });
  fx.susp = new ParticlePool(scene, Math.round(SP * 0.34), { style:'cloud', ground:true, wind:true, phys:true, aspect:3.28, color0:0xd59a6d, color1:0xb17655, opacity:.27, gravity:-.3, drag:.998, sizeGrow:1.37, maxSize:196, nearFade:4.5, advect:1.25, skid:.995 });
  fx.haze = new ParticlePool(scene, Math.round(SP * 0.16), { style:'cloud', aspect:1.65, scale:1.47, color0:0xc28968, color1:0xab7154, opacity:.118, gravity:-.02, drag:.999, sizeGrow:3.1, maxSize:232, nearFade:5.4, advect:1.55 });
  Object.values(fx).forEach(p => p.setPixelRatio(1));
  return fx;
}

// `r` is the half-extent of the sampling box, `up` how far it is shoved upwind, and `y` gives the
// height above the deck in metres — `h` shapes that band so saltation hugs the ground while haze
// fills the sky. Sizes are in sprite units: the vertex shader divides by distance, so a mote has to
// be scaled for the range it is meant to read at, which is why the old pool's 0.3-0.8 units vanished
// into one or two pixels by the time it was 40 m out.
const STORM_LAYERS = [
  { key: 'salt', r: 34, up: 0.55, ttl: 3.4, size: [0.35, 1.2], y: [0.03, 0.9, 2.2], jit: 0.35, floor: true },
  { key: 'susp', r: 54, up: 0.65, ttl: 5.2, size: [1.4, 4.2], y: [0.9, 7.5, 1.7], jit: 1.4, floor: true },
  { key: 'haze', r: 96, up: 0.5, ttl: 8.0, size: [9.0, 30.0], y: [8.0, 30.0, 1.0], jit: 3.0, floor: false },
];

// Motes are seeded where the storm field actually says there is dust, then advected by its wind.
// The previous emitter drew a ring around the camera at a hard-coded +x velocity, so it painted dust
// across a clear sky, left the front edge bare, and blew every sprite out of frame in one hop.
export function updateStorm(fx, dt, cam, field, floorAt) {
  const gust = 1 + field.gustEnv * 0.55;
  const speed = field.speed * gust;
  const windX = field.wx * speed, windZ = field.wz * speed;
  for (const L of STORM_LAYERS) {
    const pool = fx[L.key];
    pool.floorAt = L.floor ? floorAt : null;
    // Steady state: a pool holds `count` motes of life `ttl`, so it needs count/ttl seeds a second.
    pool.acc = (pool.acc || 0) + (pool.count / L.ttl) * dt;
    let want = Math.floor(pool.acc);
    pool.acc -= want;
    // Rejection sampling wastes attempts in clear air; the cap keeps a bad frame from being long.
    let tries = want * 5 + 10;
    while (want > 0 && tries > 0) {
      tries--;
      // Square in wind-aligned coordinates, slid upwind, so the dust walks into the frame
      // instead of orbiting the lens.
      const along = (Math.random() * (1 + L.up) - L.up) * L.r;
      const cross = (Math.random() * 2 - 1) * L.r * 0.9;
      const x = cam.x + field.wx * along - field.wz * cross;
      const z = cam.z + field.wz * along + field.wx * cross;
      const d = field.local(x, z);
      if (d <= 0.02 || Math.random() > d) continue;
      want--;
      const gy = floorAt ? floorAt(x, z) : 0;
      const h = L.y[0] + Math.random() ** L.y[2] * (L.y[1] - L.y[0]);
      pool.emit(
        x, gy + h + (Math.random() - 0.5) * L.jit, z,
        windX * (0.6 + Math.random() * 0.5), (Math.random() - 0.35) * 1.4, windZ * (0.6 + Math.random() * 0.5),
        L.ttl * (0.6 + Math.random() * 0.7), L.size[0] + Math.random() * (L.size[1] - L.size[0]),
      );
    }
    pool.update(dt, windX, windZ, 0);
  }
}
