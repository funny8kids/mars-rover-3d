#version 100
precision highp float;
#define USE_FOG
#define FOG_EXP2
#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	varying vec3 vFogWorldPos;
	uniform vec4 uNightFog;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif

void main() {
  vec4 c = vec4(0.5, 0.4, 0.3, 1.0);
  gl_FragColor = c;
#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor;
		vec3 fogTarget = fogColor;
		if ( uNightFog.x > 0.0 ) {
			float nfH = smoothstep( uNightFog.y, uNightFog.z, vFogWorldPos.y ) * uNightFog.x;
			float nfD = fogDensity * ( 1.0 + 1.0 * nfH );
			fogFactor = 1.0 - exp( - nfD * nfD * vFogDepth * vFogDepth );
			float nfL = dot( fogColor, vec3( 0.2126, 0.7152, 0.0722 ) );
			fogTarget = mix( fogColor, vec3( nfL * 0.22 ), clamp( nfH * uNightFog.w, 0.0, 1.0 ) );
		} else {
			fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
		}
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
		vec3 fogTarget = fogColor;
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogTarget, fogFactor );
#endif
}
