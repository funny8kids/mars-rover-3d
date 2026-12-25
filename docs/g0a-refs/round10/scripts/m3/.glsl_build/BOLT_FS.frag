#version 100
precision highp float;
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
uniform float uFlash;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  if (uFlash <= 0.002) discard;
  float ax = abs(vAcross);
  float core = exp(-ax * ax * 30.0);
  float halo = exp(-ax * ax * 4.5);
  float ends = smoothstep(0.0, 0.035, vAlong) * (1.0 - smoothstep(0.90, 1.0, vAlong));
  vec3 violet = vec3(0.46, 0.22, 1.0);
  vec3 cyan = vec3(0.62, 0.88, 1.0);
  vec3 white = vec3(1.0, 1.0, 1.0);
  vec3 col = mix(violet, cyan, clamp(core * 1.15 + (1.0 - vKind) * 0.20, 0.0, 1.0));
  col = mix(col, white, core * core * 0.75);
  float amp = (core * 1.45 + halo * 0.42) * vBright * ends * uFlash;
  gl_FragColor = vec4(col * amp, 1.0);
}

