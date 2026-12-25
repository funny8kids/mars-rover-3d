#version 100
precision highp float;
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
uniform float uFlash;
uniform vec2 uAz;
varying vec3 vWorld;
varying float vH;
void main(){
  if (uFlash <= 0.002) discard;
  vec3 d = vWorld - cameraPosition;
  vec2 dir = normalize(d.xz + vec2(0.0001, 0.0));
  float azF = 0.30 + 0.70 * smoothstep(-0.4, 0.95, dot(dir, uAz));
  float band = smoothstep(0.0, 0.10, vH) * (1.0 - smoothstep(0.22, 0.92, vH));
  vec3 col = mix(vec3(0.32, 0.36, 0.85), vec3(0.74, 0.88, 1.0), band);
  float a = band * azF * uFlash * 0.62;
  gl_FragColor = vec4(col * a, 1.0);
}

