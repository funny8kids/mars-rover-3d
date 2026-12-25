#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
varying vec2 vUv;
uniform sampler2D tDiffuse, uDirtTex, tStreak;
uniform float uTime, uGodRay, uCA, uGrain, uVignette, uDirt, uFlash, uGrade, uNight, uStorm, uExposure;
uniform vec2 uSunUV, uRes;
uniform vec3 uFlashCol;
uniform float uHeat;
uniform vec2 uHotspot;
uniform float uCyberCA, uCyberAna, uCaAmount, uAnaStrength, uCyberTone, uScanAmt, uAnaGate;
uniform float uCyberStar, uStarAmt, uStarThr, uStarStep;
uniform float uAnaW, uStarW, uRainLens, uRainLensW;
uniform float uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW;
float h12(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
// R10-RAIN-LIB-BEGIN
// One screen-space layer of water on the lens: a regular grid holding exactly one bead per cell.
// R10 evolution: sliding cells (uSlide > 0.5) use a stick-slip fall curve (ease off the top, run,
// hang, release) and coalesce — the bead grows as it descends while a hashed satellite droplet is
// pulled into its head and absorbed with a short glint pulse. Static cells condense: each bead
// swells slowly, drifts a hair sideways and releases at the end of its cycle. Every length is in
// frame-height units (p = vec2(uv.x * aspect, uv.y)), hashed per cell and animated by uTime only.
// Returns vec4(refractOffset.xy, lensMask, glint). Zero texture taps: the caller takes at most ONE
// tDiffuse tap for both layers.
vec4 rainLayer(vec2 p, vec2 cellDim, float seed, float uSlide, float px){
  vec2 g = p / cellDim;
  vec2 id = floor(g);
  vec2 f = (g - id) * cellDim;
  float h1 = h12(id + vec2(seed, seed * 1.37 + 3.1));
  float h2 = h12(id * 1.7 + vec2(seed + 11.3, seed * 0.71 + 5.7));
  float h3 = h12(id * 2.3 + vec2(seed * 0.53 + 17.9, seed + 23.1));
  float sliding = step(0.5, uSlide);
  float r = mix(0.0045, 0.0095, h3) * mix(0.72, 1.15, sliding);
  float cx = (0.16 + 0.68 * h1) * cellDim.x;
  float headY;
  float trailLen = 0.0;
  float fade = 1.0;
  float merge = 0.0;
  float satX = 0.0;
  float satY = -10.0;
  float satR = 0.0;
  if(sliding > 0.5){
    float speed = 0.017 + 0.032 * h2;
    float raw = fract(uTime * speed + h1 * 7.13 + h2 * 3.7);
    // stick-slip: the bead eases off the top, runs, then hangs before it releases
    float fall = raw * raw * (3.0 - 2.0 * raw);
    // coalescence: the bead grows as it sweeps up smaller droplets on the way down
    merge = smoothstep(0.12, 0.82, raw);
    r *= mix(0.78, 1.34, merge);
    headY = mix(0.60, 0.08, fall) * cellDim.y;
    trailLen = (0.10 + 0.14 * h3) * cellDim.y * mix(0.70, 1.25, merge);
    // satellite droplet: hangs off to the side below the head and is pulled in as merge -> 1
    float close = 1.0 - merge;
    satR = r * (0.30 + 0.10 * h1);
    satX = cx + (h3 - 0.5) * cellDim.x * 0.10 * close;
    satY = headY - (0.012 + 0.014 * h2) * close;
    fade = smoothstep(0.0, 0.10, raw) * (1.0 - smoothstep(0.88, 1.0, raw));
  } else {
    // condensation: beads swell slowly, drift a hair and slide off as they fade
    float grow = fract(uTime * (0.016 + 0.020 * h2) + h1 * 5.7 + h3 * 2.1);
    float gm = smoothstep(0.0, 0.86, grow);
    r *= mix(0.58, 1.22, gm);
    cx += sin(uTime * 0.21 + h1 * 6.2831) * cellDim.x * 0.020 * (0.4 + 0.6 * h2);
    headY = (0.18 + 0.64 * h2) * cellDim.y - smoothstep(0.74, 1.0, grow) * cellDim.y * 0.10;
    fade = smoothstep(0.0, 0.08, grow) * (1.0 - smoothstep(0.90, 1.0, grow));
  }
  float dx = f.x - cx;
  float dy = f.y - headY;
  float q = length(vec2(dx, dy)) / r;
  float aa = clamp(1.6 * px / r, 0.06, 0.5);
  float body = (1.0 - smoothstep(1.0 - aa, 1.0, q)) * fade;
  // Coalescing satellite: a second smaller disc that is absorbed into the head as merge -> 1.
  float sat = 0.0;
  if(sliding > 0.5 && merge < 0.995){
    float sq = length(vec2(f.x - satX, f.y - satY)) / max(satR, 0.00001);
    sat = (1.0 - smoothstep(0.82, 1.0, sq)) * (1.0 - merge) * fade;
  }
  float shape = max(body, sat);
  // Water bead: the sample is flipped in y and pulled outward, so the drop carries an inverted
  // mini-image of the street, strongest at its rim and ~zero in the middle.
  vec2 off = vec2(dx, -dy) * shape * mix(0.85, 1.35, sliding);
  float trail = 0.0;
  if(sliding > 0.5){
    float k = clamp(dy / max(trailLen, 0.0001), 0.0, 1.0);
    float tw = r * mix(0.42, 0.16, k);
    float tm = (1.0 - smoothstep(0.55, 1.0, abs(dx) / max(tw, 0.00001))) * (1.0 - smoothstep(0.80, 1.0, k));
    trail = step(0.0, dy) * tm * fade * (1.0 - shape);
    off.x += dx * 0.9 * trail;
  }
  // Rim ring, lower caustic, one small top-left specular bead and a faint wet-trail glint. As the
  // satellite is absorbed (merge -> 0.80) a short pulse brightens the glint: the wet "blink".
  float ring = shape * smoothstep(0.42, 0.92, q);
  float cau = shape * (1.0 - smoothstep(-0.85, 0.15, dy / max(r, 0.00001)));
  float sd = length(vec2(dx + 0.36 * r, dy - 0.40 * r)) / (r * 0.36);
  float pm = (merge - 0.80) / 0.12;
  float pulse = sliding > 0.5 ? (1.0 + 0.9 * exp(-pm * pm)) : 1.0;
  float glint = (ring * 0.50 + cau * 0.42 + shape * (1.0 - smoothstep(0.35, 1.0, sd)) * 0.85) * pulse + trail * 0.16;
  return vec4(off, max(shape, trail * 0.65), glint);
}
// R10-RAIN-LIB-END
void main(){
  vec2 uv = vUv;
  if(uHeat>0.001){
    vec2 offset=(uv-uHotspot)*vec2(1.8,1.);
    float w=exp(-17.*dot(offset,offset))*uHeat*(1.-smoothstep(-.025,.058,offset.y));
    vec2 roil=sin(uv.yx*vec2(132.,82.)+uTime*vec2(22.,10.)+sin(uv.xy*103.+uTime*8.)*2.5);
    uv+=w*roil*vec2(.00155,.0009);
  }
  vec2 fromCenter = uv - 0.5;
  float r2 = dot(fromCenter, fromCenter);
  vec3 col = texture2D(tDiffuse, uv).rgb;
  // Radial chromatic split. uCA is the legacy knob (main.js keeps it at 0); the night-city lens split is
  // uCaAmount, derived from uNight on the CPU (0 by day, 0.0008–0.0020 at night in R9), and uCyberCA
  // overrides it by hand when non-zero. uStorm eats a little of it because dust is not a lens.
  float caAmt = uCyberCA > 0.00001 ? uCyberCA : uCaAmount;
  float caTot = uCA * r2 * 0.002 + caAmt * (0.5 + r2 * 2.5) * (1.0 - 0.35 * uStorm);
  if(caTot > 0.000001){
    vec2 shift = fromCenter * caTot;
    col.rb = vec2(texture2D(tDiffuse, uv + shift).r, texture2D(tDiffuse, uv - shift).b);
  }
  // R10-RAIN-BEGIN  Wet lens (rain on the glass), v2. Procedural only: 12 stick-slip sliding beads
  // with wet trails that coalesce with a satellite droplet (6x2 cells) + 16 condensing static beads
  // (8x2 cells) = 28 drops, hashed per cell and animated by uTime. Weight uRainLens is derived on
  // the CPU (0 by day, 0.55 clear night, 1.0 storm night) and uRainLensW (default 1, 0 = off)
  // scales it by hand. ONE extra texture2D tap (the inverted refraction inside a bead), taken only
  // where a bead or trail actually covers the pixel: the daylight frame and empty glass pay no
  // sample at all. Glints are cool-white and restrained; the merge pulse is the same tint.
  float rainAmt = uRainLens * clamp(uRainLensW, 0.0, 2.0);
  if(rainAmt > 0.001){
    float asp = uRes.x / max(uRes.y, 1.0);
    vec2 rp = vec2(uv.x * asp, uv.y);
    float rpx = 1.0 / max(uRes.y, 1.0);
    vec4 rSlide = rainLayer(rp, vec2(asp / 6.0, 0.5), 3.7, 1.0, rpx);
    vec4 rStill = rainLayer(rp, vec2(asp / 8.0, 0.5), 9.3, 0.0, rpx);
    float rMask = max(rSlide.z, rStill.z);
    if(rMask > 0.002){
      vec2 rOff = rSlide.xy + rStill.xy;
      vec3 rCol = texture2D(tDiffuse, clamp(uv + vec2(rOff.x / max(asp, 0.1), rOff.y), 0.002, 0.998)).rgb;
      col = mix(col, rCol, clamp(rMask * rainAmt * 0.80, 0.0, 0.72));
      col += vec3(0.60, 0.78, 1.00) * ((rSlide.w + rStill.w) * rainAmt * 0.085);
    }
  }
  // R10-RAIN-END
  // god rays: radial march toward the sun's screen position.
  // The march step has to be bounded and the samples have to stop at the frame edge: with the sun
  // just off-screen the step was larger than the whole frame, so all ten taps clamped onto the same
  // bright sky row and painted solid gold bars across half the image.
  if (uGodRay > 0.001){
    vec3 rays = vec3(0.0);
    vec2 d = clamp((uv - uSunUV) * -0.062, vec2(-0.030), vec2(0.030));
    vec2 p = uv;
    float illum = 1.0;
    for (int i = 0; i < 6; i++){
      p += d;
      float inside = step(0.0, p.x) * step(p.x, 1.0) * step(0.0, p.y) * step(p.y, 1.0);
      vec3 s = texture2D(tDiffuse, clamp(p, 0.001, 0.999)).rgb;
      rays += clamp(s * dot(s, vec3(0.333)) - 0.85, 0.0, 1.75) * illum * inside;
      illum *= 0.84;
    }
    col += rays * 0.055 * uGodRay * vec3(1.0, 0.62, 0.32);
  }
  // Keep light ratios intact. A cool toe and warm shoulder separate the
  // blue steel in shade from the iron oxide in the sun before ACES.
  float lum2 = dot(col, vec3(0.2126, 0.7152, 0.0722));
  float toe = 1.0 - smoothstep(0.02, 0.28, lum2);
  vec3 warm = mix(vec3(1.06,1.0,0.94),vec3(0.98,1.0,1.035),uNight);
  vec3 cold = mix(vec3(0.77,0.975,1.15),vec3(0.9,1.0,1.02),uNight);
  vec3 split = max(mix(vec3(lum2),col,1.065),0.0) * mix(warm,cold,toe);
  split += vec3(0.0018,0.0042,0.0075) * toe;
  col = mix(col,split,uGrade);
  // Night-city split-tone (R10 closure of R8/R9). R9 pushed the shadow side to (0.73, 1.015, 1.33)
  // at 0.98 weight, which is what took night B/R to 2.49 and read cold; v4 closes it out:
  //  1. White balance (uWarmAmt derived: 0 by day, 1 clear night, storm damped): warm the low/mid
  //     tones (fog, steel, sky haze) by (1 + 0.040 wb, 1 - 0.008 wb, 1 - 0.060 wb). Bright neon is
  //     protected 90 % by hiW and magenta signs 65 % by magKeep, so the lift never bleaches a neon
  //     tube or greys out a magenta sign. uWarmW (default 1) scales wb.
  //  2. Split-tone closure: the cool shadow tint keeps its R9 hue but drops to 0.75 weight (uToneW
  //     scales it, 0..2). The 0.92 magenta/amber highlight split is untouched, except cyan-dominant
  //     highlights blend 95 % back to a neutral cool so cyan neon no longer turns blue-violet.
  //  3. Toe lift: the R9 indigo floors (0.0006, 0.0028, 0.0110) / (0.0000, 0.0006, 0.0030) added
  //     blue to every crushed shadow and lifted the broad shadow band; v4 removes them and adds ONE
  //     neutral-warm toe floor (0.0120, 0.0108, 0.0078) on the toe mask (cLum < 0.10), scaled by
  //     uToeW (default 1): crushed blacks lift without blue and without raising the median.
  if (uCyberTone > 0.001){
    float cLum = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float shW = 1.0 - smoothstep(0.015, 0.34, cLum);
    float toeW = 1.0 - smoothstep(0.0, 0.10, cLum);
    float hiW = smoothstep(0.30, 1.00, cLum);
    float warmPix = clamp((col.r - col.b) / (abs(col.r) + abs(col.b) + 0.06) + 0.5, 0.0, 1.0);
    // R10 white balance: warm low/mid tones, protect bright neon (hiW) and magenta signs (magKeep).
    float magKeep = smoothstep(0.03, 0.18, min(col.r, col.b) - col.g);
    float cyanPix = clamp((col.g - col.r) / (col.g + col.r + 0.05), 0.0, 1.0);
    float wb = uWarmAmt * clamp(uWarmW, 0.0, 2.0) * (1.0 - 0.90 * hiW) * (1.0 - 0.65 * magKeep);
    col.r *= 1.0 + 0.040 * wb;
    col.g *= 1.0 - 0.008 * wb;
    col.b *= 1.0 - 0.060 * wb;
    // R10 split-tone closure: R9 cool hue at 0.75 weight (uToneW); hot magenta/amber unchanged;
    // cyan-dominant highlights blend toward neutral so cyan neon stays cyan.
    // Night gate: 0 by day/dusk (R9 cool weight 0.98, no cyan keep, no toe floor -> day and dusk
    // stay the R9 frame), 1 at full night. uNight is the raw caller channel (same as uCyberTone's
    // input); storms keep the closure but uCyberTone already damps it.
    float nightGate = smoothstep(0.08, 0.70, uNight);
    vec3 cool = vec3(0.73, 1.015, 1.33);
    vec3 hot = mix(vec3(1.19, 0.82, 1.24), vec3(1.18, 0.98, 0.70), smoothstep(0.52, 0.92, warmPix));
    float cyanHi = smoothstep(0.25, 0.65, cyanPix) * hiW;
    hot = mix(hot, vec3(1.01, 0.995, 1.03), 0.95 * cyanHi * nightGate);
    float coolW = mix(0.98, 0.75, nightGate);
    vec3 ctint = mix(vec3(1.0), cool, coolW * shW * uCyberTone * clamp(uToneW, 0.0, 2.0));
    ctint *= mix(vec3(1.0), hot, 0.92 * hiW * uCyberTone);
    col *= ctint;
    // R10 toe lift: the R9 indigo floors fade out with nightGate (so day/dusk keep the exact R9
    // frame) and are replaced at night by ONE neutral-warm toe floor that lifts crushed blacks
    // without adding blue or lifting the mid-band median (uToeW scales it).
    float legacy = 1.0 - nightGate;
    col += vec3(0.0006, 0.0028, 0.0110) * (shW * uCyberTone * legacy);
    col += vec3(0.0000, 0.0006, 0.0030) * (toeW * uCyberTone * legacy);
    col += vec3(0.0120, 0.0108, 0.0078) * (toeW * uCyberTone * nightGate * clamp(uToeW, 0.0, 2.0));
  }
  // Anamorphic horizontal streaks: blue-cyan additive bar bled sideways out of the bright neon.
  // uAnaGate is 0 whenever the AnamorphicPass is disabled (perf degrade), so the last rendered
  // streak texture is never re-used frozen on screen. R9: uAnaW (default 1) scales the automatic
  // weight only (a pinned uCyberAna still wins); 0 switches the bar off without touching the pass.
  float anaAuto = uAnaStrength * uAnaW;
  float ana = (uCyberAna > 0.0001 ? uCyberAna : anaAuto) * uAnaGate;
  // R10: the streak centre sample is shared between the anamorphic bar and the lightning glare,
  // so the glare costs exactly TWO new taps (the +/- vertical offsets in the lightning block).
  float lightAmt = clamp(uLightning, 0.0, 1.5) * clamp(uLightW, 0.0, 2.0);
  vec3 streakC = vec3(0.0);
  if (ana > 0.001 || lightAmt > 0.001){
    streakC = texture2D(tStreak, uv).rgb;
    if (ana > 0.001) col += streakC * ana;
  }
  // R8-STAR-BEGIN  Cross starburst: short vertical spikes on very bright cores (> uStarThr = 2.2
  // linear in clear night air). Exactly TWO extra full-frame taps of the bloomed HDR frame at
  // +/- uStarStep on UV-y (the centre sample is the frame sample already in col): no new pass, no new render
  // target, no new draw call. uStarAmt is 0 by day (R9: max 0.42 at midnight), so the branch is
  // skipped and the daylight frame fetches nothing extra. uStarW (R9, default 1) scales the
  // automatic weight. uCyberStar: 0 = auto (uStarAmt * uStarW), > 1e-4 pins the weight, < -1e-4 off.
  float star = uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt * uStarW);
  if (star > 0.0001){
    vec2 sOff = vec2(0.0, uStarStep);
    vec3 sUp = texture2D(tDiffuse, clamp(uv + sOff, 0.001, 0.999)).rgb;
    vec3 sDn = texture2D(tDiffuse, clamp(uv - sOff, 0.001, 0.999)).rgb;
    float lUp = dot(sUp, vec3(0.2126, 0.7152, 0.0722));
    float lDn = dot(sDn, vec3(0.2126, 0.7152, 0.0722));
    float kUp = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lUp);
    float kDn = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lDn);
    float sSum = lUp * kUp + lDn * kDn;
    vec3 sHi = sUp * kUp + sDn * kDn;
    // 58 % emitter hue (magenta / amber stars keep their colour) + 42 % cool-white lens tint.
    col += (sHi * 0.22 + vec3(0.72, 0.88, 1.00) * (sSum * 0.16)) * star;
  }
  // R8-STAR-END
  // Dust stratification. The column of air between you and a pixel near the bottom of the frame is
  // far longer than the one to a pixel near the zenith, so the cast has to fall the same way. One
  // tint multiplied over the whole image is what made the old storm read as a sepia filter rather
  // than weather standing over you.
  if (uStorm > 0.001){
    float low = 1.0 - smoothstep(0.06, 0.82, uv.y);
    col = mix(col, col * vec3(1.22, 0.80, 0.44), uStorm * low * 0.34);
    col = mix(col, col * vec3(0.86, 0.74, 0.72), uStorm * (1.0 - low) * 0.22);
  }
  // screen dirt during storms
  if (uDirt > 0.001){
    vec3 dirt = texture2D(uDirtTex, uv * 1.15 + 0.02).rgb;
    col = mix(col, col * vec3(0.72, 0.55, 0.38) + dirt * 0.06, uDirt * 0.8);
  }
  // R10-LIGHTNING-BEGIN  Lightning glare. uLightning (0..1, main.js writes env.flash) feeds a
  // cool-white wide halo taken from the half-res streak buffer: streakC is the anamorphic centre
  // sample shared above, plus exactly TWO new taps at +/- LIGHTNING_STEP (0.012) on UV-y. The
  // streak part is gated by uAnaGate so a disabled anamorphic pass never supplies a stale texture
  // and clamped to 2.5 so a hot core cannot white out the frame; the analytic radial + upper-frame
  // lift keeps a minimum glare even when the sky flash did not clear the streak threshold (at
  // lightAmt 1: ~0.04 linear at frame centre, ~0.02 at the top edge, ~0.005 at the corners).
  // uLightW scales the whole block (0 = off). Zero cost when uLightning = 0.
  if (lightAmt > 0.001){
    vec2 lStep = vec2(0.0, 0.012);
    vec3 lUp = texture2D(tStreak, clamp(uv + lStep, 0.001, 0.999)).rgb;
    vec3 lDn = texture2D(tStreak, clamp(uv - lStep, 0.001, 0.999)).rgb;
    vec3 lGlare = min((streakC * 0.5 + (lUp + lDn) * 0.25) * uAnaGate, vec3(2.5));
    float lLum = dot(lGlare, vec3(0.2126, 0.7152, 0.0722));
    vec2 lc = (uv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0);
    float lRad = 1.0 - smoothstep(0.18, 1.10, length(lc));
    float lSky = smoothstep(0.20, 0.95, uv.y);
    col += lGlare * (0.22 * lightAmt);
    col += vec3(0.78, 0.90, 1.03) * (lightAmt * (0.005 + 0.015 * lSky + 0.020 * lRad + 0.010 * min(lLum, 1.5)));
  }
  // R10-LIGHTNING-END
  // vignette - stronger for more cinematic feel
  col *= clamp(1.0 - r2 * uVignette * mix(1.45, 0.85, uNight), 0.0, 1.5);
  // launch flash / color bias — a bias, not a whiteout: the frame has to keep its structure
  col = mix(col, col * vec3(1.35, 0.78, 0.58) + uFlashCol * 0.18, uFlash);
  // Night-only holographic scanline + drifting holo noise. uRes.y is the physical row count, so the
  // raster stays one line per four pixels; the rolling envelope hides the pattern in motion and the
  // signed holo noise is banded. Worst case is 0.72 + 0.28*0.5 = 0.86 of uScanAmt <= 0.012 linear.
  if (uScanAmt > 0.0001){
    float sl = 0.5 + 0.5 * sin(uv.y * uRes.y * 1.5708 + uTime * 7.0);
    float roll = 0.62 + 0.38 * sin(uv.y * 17.0 - uTime * 1.6);
    col *= 1.0 - uScanAmt * 0.72 * sl * roll;
    float holo = h12(vec2(floor(uv.y * 240.0), floor((uv.x + uTime * 0.11) * 48.0))) - 0.5;
    col += holo * uScanAmt * 0.28;
  }
  // film grain, scaled by luminance so a night frame never fills with grey snow
  float g = h12(uv * (uRes + uTime * 60.0)) - 0.5;
  col += g * uGrain * (0.06 + 0.54 * clamp(lum2 * 2.4, 0.0, 1.0));
  // exposure adjustment
  col *= uExposure;
  gl_FragColor = vec4(col, 1.0);
}
