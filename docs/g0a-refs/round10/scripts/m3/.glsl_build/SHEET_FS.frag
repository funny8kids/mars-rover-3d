#version 100
precision highp float;
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
uniform float uPulse;
uniform float uTime;
uniform float uAmp;
uniform float uSeed;
varying vec2 vSheet;
varying vec3 vWorld;

float hash21(vec2 p){
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float vnoise(vec2 p){
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm2(vec2 p){
  return vnoise(p) * 0.62 + vnoise(p * 2.13 + vec2(7.7, 3.1)) * 0.38;
}
void main(){
  if (uPulse <= 0.002) discard;
  vec2 q = vSheet * 2.0 - 1.0;
  float rad = sqrt(q.x * q.x + q.y * q.y * 1.25);
  float mask = 1.0 - smoothstep(0.50, 1.0, rad);
  mask = mask * mask * (3.0 - 2.0 * mask);
  float edge = smoothstep(0.0, 0.08, vSheet.x) * (1.0 - smoothstep(0.92, 1.0, vSheet.x))
             * smoothstep(0.0, 0.10, vSheet.y) * (1.0 - smoothstep(0.90, 1.0, vSheet.y));
  vec2 p = vec2(vSheet.x * 4.6 + uSeed * 3.1 + uTime * 0.085,
                vSheet.y * 2.4 - uSeed * 1.7 - uTime * 0.040);
  float warp = fbm2(p * 1.35 + vec2(3.7, uTime * 0.05));
  float n = fbm2(p + vec2(warp * 0.9, warp * 0.35));
  float vein = smoothstep(0.52, 0.88, n);
  float vein2 = smoothstep(0.44, 0.80, fbm2(p * 2.1 + vec2(11.3, 5.9)));
  float core = exp(-(q.x * q.x * 1.4 + q.y * q.y * 2.2));
  float body = 0.26 + 0.74 * n * n;
  float a = mask * edge * (body * 0.55 + vein * 0.70 + vein2 * 0.22) * (0.52 + 0.48 * core);
  vec3 col = mix(vec3(0.40, 0.52, 0.94), vec3(0.80, 0.90, 1.0), clamp(vein * 0.9 + core * 0.35, 0.0, 1.0));
  col = mix(col, vec3(0.70, 0.56, 1.0), (1.0 - mask) * 0.30 + 0.10 * (1.0 - n));
  gl_FragColor = vec4(col * (a * uPulse * uAmp * 0.55), 1.0);
}

