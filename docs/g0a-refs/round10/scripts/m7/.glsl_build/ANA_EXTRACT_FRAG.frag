#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
varying vec2 vUv;
uniform sampler2D tInput;
uniform vec2 uTexel;
uniform float uThreshold;
void main() {
  vec2 h = uTexel * 0.5;
  vec3 c = 0.25 * (
    texture2D(tInput, vUv + vec2(-h.x, -h.y)).rgb +
    texture2D(tInput, vUv + vec2( h.x, -h.y)).rgb +
    texture2D(tInput, vUv + vec2(-h.x,  h.y)).rgb +
    texture2D(tInput, vUv + vec2( h.x,  h.y)).rgb
  );
  c = min(max(c, vec3(0.0)), vec3(8.0));
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float k = smoothstep(uThreshold, uThreshold * 1.45 + 0.06, lum);
  vec3 hi = c * k;
  float hl = dot(hi, vec3(0.2126, 0.7152, 0.0722));
  vec3 tinted = vec3(0.32, 0.74, 1.00) * (hl * 0.55) + hi * 0.10;
  gl_FragColor = vec4(tinted, 1.0);
}
