#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

precision highp float;
varying vec2 vUv;
uniform sampler2D tInput;
uniform float uStep;
void main() {
  vec3 acc = vec3(0.0);
  float wsum = 0.0;
  for (int i = -4; i <= 4; i++) {
    float fi = float(i);
    float w = exp(-fi * fi * 0.125);
    acc += texture2D(tInput, vec2(vUv.x + fi * uStep, vUv.y)).rgb * w;
    wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, 1.0);
}
