#version 100
precision highp float;
precision highp int;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;

attribute vec3 aTangent;
attribute float aSide;
attribute vec4 aParam;
uniform float uFlash;
uniform float uTime;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  vec3 wp = position;
  vec3 toCam = cameraPosition - wp;
  vec3 side = cross(aTangent, toCam);
  float sl = length(side);
  side = sl > 0.0001 ? side / sl : vec3(1.0, 0.0, 0.0);
  float along = aParam.y;
  float taper = mix(0.62, 1.12, smoothstep(0.0, 0.10, along)) * (1.0 - 0.58 * smoothstep(0.72, 1.0, along));
  float wob = 1.0 + 0.10 * sin(uTime * 73.0 + along * 41.0 + aParam.w * 7.0);
  float w = aParam.x * taper * wob;
  wp += side * (aSide * w);
  vAcross = aSide;
  vAlong = along;
  vBright = aParam.z;
  vKind = aParam.w;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}

