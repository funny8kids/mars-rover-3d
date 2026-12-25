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

uniform float uBearing;
uniform float uAzHalf;
uniform float uElevLo;
uniform float uElevHi;
uniform float uRadius;
varying vec2 vSheet;
varying vec3 vWorld;
void main(){
  vSheet = position.xy;
  float az = uBearing + (position.x * 2.0 - 1.0) * uAzHalf;
  float el = mix(uElevLo, uElevHi, position.y);
  float ce = cos(el);
  vec3 dir = vec3(cos(az) * ce, sin(el), sin(az) * ce);
  vec3 wp = cameraPosition + dir * uRadius;
  vWorld = wp;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}

