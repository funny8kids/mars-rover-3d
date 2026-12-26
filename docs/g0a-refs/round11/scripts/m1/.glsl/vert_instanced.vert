#version 100
precision highp float;
attribute vec3 position;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
attribute mat4 instanceMatrix;
#ifdef USE_FOG
	varying float vFogDepth;
	varying vec3 vFogWorldPos;
#endif

void main() {
  vec3 transformed = vec3(position);
  vec4 mvPosition = vec4(transformed, 1.0);
#ifdef USE_BATCHING
  mat4 batchingMatrix = mat4(1.0);
  mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
  mvPosition = instanceMatrix * mvPosition;
#endif
  mvPosition = modelViewMatrix * mvPosition;
  gl_Position = projectionMatrix * mvPosition;
#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
	vec4 nfWorld = vec4( position, 1.0 );
	#ifdef USE_BATCHING
		nfWorld = batchingMatrix * nfWorld;
	#endif
	#ifdef USE_INSTANCING
		nfWorld = instanceMatrix * nfWorld;
	#endif
	vFogWorldPos = ( modelMatrix * nfWorld ).xyz;
#endif
}
