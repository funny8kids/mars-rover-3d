#!/usr/bin/env python3
"""build_v5.py — deterministic builder: R10 environment.js -> R11 environment.js v5 (m1).

Reads scripts/baseline_r10_environment.js (frozen copy of the integrated R10 src/world/environment.js,
sha256 d93aad149217156f885b217dd3d7c4c82f62e5cd3505167a2dbd40d88c0a24a7) and applies a fixed list
of exact replacements, each asserted to match exactly once, writing out/environment.js. Running it
twice produces byte-identical output (no timestamps / randomness).

Usage: python3 scripts/build_v5.py [--check]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
BASE = os.path.join(HERE, 'baseline_r10_environment.js')
OUT = os.path.join(MEMBER, 'out', 'environment.js')
BASE_SHA = 'd93aad149217156f885b217dd3d7c4c82f62e5cd3505167a2dbd40d88c0a24a7'

R11_BLOCK = r'''
// ── R11 night height fog / top-band fog gradient (m1 environment.js v5) ─────────────────────────
// R10 measured the rain-show top band (rows 0-240) at 83 % megacity towers + fog + bloom; the sky
// dome is only 17 % of it. This module's lever is the air itself: the three.js FogExp2 law is
// extended (installNightFogPatch) with a world-height ramp so the upper air above the street
// carries a denser, darker night haze. FogExp2 grows with depth^2, so the ramp mostly touches the
// mid/far towers and skyline ring (300-1000 m out; ramp 12-110 m of world Y, full above) and leaves
// the street, the ground and the near pads (bottom band) untouched. All parameters ride ONE shared
// vec4 uniform uNightFog:
//   x  height-ramp strength = tune.nightHeightFog * nightF * (1 - TOP_FOG_STORM * stormMix)
//      (TOP_FOG_STORM = 1: the height gradient fades out completely in a full storm)
//      (0 = off: the shader takes the exact R10 branch)
//   y  world Y (m) where the ramp starts        TOP_FOG_LO
//   z  world Y (m) where the ramp is full       TOP_FOG_HI
//   w  upper-haze colour darkening 0..1         = tune.nightTopDark
//      (fog colour -> neutral dark vec3(luma(fogColor) * TOP_FOG_DARK) by clamp(hf * w, 0, 1);
//       the neutral target keeps neon hues intact instead of dragging magenta toward violet)
// The uniform is registered into THREE.UniformsLib.fog and every fog-enabled THREE.ShaderLib entry
// as a plain {x,y,z,w} object: UniformsUtils.clone copies plain-object uniform values by reference,
// so every built-in material shares the SAME object and WebGLUniforms' vec4 setter reads
// .x/.y/.z/.w directly. update() writes two numbers per frame (zero allocation, no scene traversal,
// no new scene object / draw / triangle / texture). With tune.nightHeightFog = 0 (default) x is
// exactly 0 and the shader executes the unmodified R10 fog expression, so the default behaviour,
// the 24-point dayT probe and the day / dusk anchors stay bit-identical to R10.
const TOP_FOG_LO = 12;        // m of world Y where the upper-air haze starts to ramp in
const TOP_FOG_HI = 110;       // m of world Y where the ramp reaches full strength
const TOP_FOG_GAIN = 1.0;     // extra optical depth per unit height-ramp strength (x fogDensity)
const TOP_FOG_DARK = 0.22;    // upper-haze neutral luma factor (x luma(fogColor)) at full height / dark
const TOP_FOG_STORM = 1.0;    // storm damping: the ramp fades fully out at stormF 1 (stormLift median intact)

const NIGHT_FOG_PARS_VERTEX = `#ifdef USE_FOG
	varying float vFogDepth;
	varying vec3 vFogWorldPos;
#endif`;

const NIGHT_FOG_VERTEX = `#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
	vec4 nfWorld = vec4( position, 1.0 );
	#ifdef USE_BATCHING
		nfWorld = batchingMatrix * nfWorld;
	#endif
	#ifdef USE_INSTANCING
		nfWorld = instanceMatrix * nfWorld;
	#endif
	vFogWorldPos = ( modelMatrix * nfWorld ).xyz;
#endif`;

const NIGHT_FOG_PARS_FRAGMENT = `#ifdef USE_FOG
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
#endif`;

const NIGHT_FOG_FRAGMENT = `#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor;
		vec3 fogTarget = fogColor;
		if ( uNightFog.x > 0.0 ) {
			float nfH = smoothstep( uNightFog.y, uNightFog.z, vFogWorldPos.y ) * uNightFog.x;
			float nfD = fogDensity * ( 1.0 + ${TOP_FOG_GAIN.toFixed(1)} * nfH );
			fogFactor = 1.0 - exp( - nfD * nfD * vFogDepth * vFogDepth );
			float nfL = dot( fogColor, vec3( 0.2126, 0.7152, 0.0722 ) );
			fogTarget = mix( fogColor, vec3( nfL * ${TOP_FOG_DARK.toFixed(2)} ), clamp( nfH * uNightFog.w, 0.0, 1.0 ) );
		} else {
			fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
		}
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
		vec3 fogTarget = fogColor;
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogTarget, fogFactor );
#endif`;

// ONE plain {x,y,z,w} object, shared by reference through THREE.UniformsLib.fog and every
// THREE.ShaderLib uniforms clone (see the header note). A second evaluation of this module in the
// same process re-uses the existing owner, so the registered material uniform always points at the
// object update() writes.
const NIGHT_FOG_OWNER = (() => {
  const lib = THREE.UniformsLib && THREE.UniformsLib.fog;
  if (lib) {
    if (!lib.uNightFog) lib.uNightFog = { value: { x: 0, y: TOP_FOG_LO, z: TOP_FOG_HI, w: 0 } };
    return lib.uNightFog.value;
  }
  return { x: 0, y: TOP_FOG_LO, z: TOP_FOG_HI, w: 0 };
})();
const NIGHT_FOG_U = NIGHT_FOG_OWNER;

function installNightFogPatch() {
  const C = THREE.ShaderChunk;
  if (C && typeof C.fog_fragment === 'string' && C.fog_fragment.indexOf('vFogWorldPos') < 0) {
    C.fog_pars_vertex = NIGHT_FOG_PARS_VERTEX;
    C.fog_vertex = NIGHT_FOG_VERTEX;
    C.fog_pars_fragment = NIGHT_FOG_PARS_FRAGMENT;
    C.fog_fragment = NIGHT_FOG_FRAGMENT;
  }
  const S = THREE.ShaderLib;
  if (S) {
    for (const k in S) {
      const u = S[k] && S[k].uniforms;
      if (u && u.fogColor) {
        if (!u.uNightFog) u.uNightFog = { value: NIGHT_FOG_OWNER };
        else if (u.uNightFog.value !== NIGHT_FOG_OWNER) u.uNightFog.value = NIGHT_FOG_OWNER;
      }
    }
  }
}
installNightFogPatch();
'''

REPLACEMENTS = [
    # 1. constants + shared uniform + chunk installer, right after the dayT grid constant
    (
        "const SUN_PATH = [45, 110, 190, 285, 400];\n",
        "const SUN_PATH = [45, 110, 190, 285, 400];\n" + R11_BLOCK,
    ),
    # 2. tune fallback defaults (new keys default 0 = off)
    (
        "const DEFAULT_TUNE = Object.freeze({\n"
        "  nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
        "  nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
        "});\n",
        "const DEFAULT_TUNE = Object.freeze({\n"
        "  nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
        "  nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
        "  nightHeightFog: 0, nightTopDark: 0,\n"
        "});\n",
    ),
    # 3. tune documentation + defaults in the constructor
    (
        "    //   stormLift    0..2 scales the storm-night fog/light lift (1 = nominal: fog x1.575 and\n"
        "    //                lights x1.297 at stormF 0.9274; 0 = R9 storm night).                    default 1\n",
        "    //   stormLift    0..2 scales the storm-night fog/light lift (1 = nominal: fog x1.575 and\n"
        "    //                lights x1.297 at stormF 0.9274; 0 = R9 storm night).                    default 1\n"
        "    //   nightHeightFog 0..2 R11 night height fog / top-band fog gradient strength (0 = off,\n"
        "    //                R10 bit-identical; 1 = upper-air density x(1 + hf) above 110 m).        default 0\n"
        "    //   nightTopDark   0..1 R11 upper-air fog colour darkening (0 = ground fog colour;\n"
        "    //                1 = neutral dark 0.22 x luma(fogColor) at full height and strength).   default 0\n",
    ),
    (
        "    this.tune = {\n"
        "      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
        "      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
        "    };\n",
        "    this.tune = {\n"
        "      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
        "      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
        "      nightHeightFog: 0, nightTopDark: 0,\n"
        "    };\n",
    ),
    # 4. read the two new knobs in update()
    (
        "    const slRaw = tuneOr(tune.stormLift, 1);\n"
        "    const tnStormLift = slRaw <= 0 ? 0 : slRaw >= 2 ? 2 : slRaw;\n",
        "    const slRaw = tuneOr(tune.stormLift, 1);\n"
        "    const tnStormLift = slRaw <= 0 ? 0 : slRaw >= 2 ? 2 : slRaw;\n"
        "    // R11 height-fog knobs (default 0 = off): strength clamps to 0..2, darkening to 0..1.\n"
        "    const hfRaw = tuneOr(tune.nightHeightFog, 0);\n"
        "    const tnHeightFog = hfRaw <= 0 ? 0 : hfRaw >= 2 ? 2 : hfRaw;\n"
        "    const tdRaw = tuneOr(tune.nightTopDark, 0);\n"
        "    const tnTopDark = tdRaw <= 0 ? 0 : tdRaw >= 1 ? 1 : tdRaw;\n",
    ),
    # 5. drive the shared uNightFog vec4 right after the night/storm weights are known
    (
        "    const liftW = nightF * stormMix;\n",
        "    const liftW = nightF * stormMix;\n"
        "    // R11 night height fog: write the shared uNightFog vec4 (two plain number writes, zero\n"
        "    // allocation). x is gated by nightF so day and the dayT 0.74 dusk anchor (nightF = 0)\n"
        "    // never enter the height-fog branch, and damped by stormMix so a storm night keeps the\n"
        "    // median stormLift restores. y/z are the fixed world-Y ramp (m), w the colour darkening.\n"
        "    NIGHT_FOG_U.x = (tnHeightFog > 0 && nightF > 0)\n"
        "      ? tnHeightFog * nightF * (1 - TOP_FOG_STORM * stormMix) : 0;\n"
        "    NIGHT_FOG_U.w = tnTopDark;\n",
    ),
    # 6. class doc comment: R10 -> R11 note
    (
        "// and the 15 state keys are unchanged; at the default tune state / sun / moonDir /\n"
        "// sky.setSun(...) stay bit-identical to R9 over the 24-point dayT grid, and day/dusk stay\n"
        "// bit-identical everywhere (all R10 palette changes weight by nightF / stormF).\n",
        "// and the 15 state keys are unchanged; at the default tune state / sun / moonDir /\n"
        "// sky.setSun(...) stay bit-identical to R9 over the 24-point dayT grid, and day/dusk stay\n"
        "// bit-identical everywhere (all R10 palette changes weight by nightF / stormF).\n"
        "// R11: night height fog / top-band fog gradient via the shared uNightFog vec4 and an\n"
        "// idempotent fog-chunk patch (see TOP_FOG_* above); tune.nightHeightFog (0..2) and\n"
        "// tune.nightTopDark (0..1) default to 0 = off -> every R10 output stays bit-identical.\n",
    ),
]


def build(text):
    for i, (old, new) in enumerate(REPLACEMENTS, 1):
        n = text.count(old)
        if n != 1:
            raise SystemExit('replacement %d matched %d times (expected 1): %r' % (i, n, old[:70]))
        text = text.replace(old, new, 1)
    return text


def main():
    with open(BASE, 'r', encoding='utf-8') as f:
        base = f.read()
    sha = hashlib.sha256(base.encode('utf-8')).hexdigest()
    if sha != BASE_SHA:
        raise SystemExit('baseline sha mismatch: %s != %s' % (sha, BASE_SHA))
    out = build(base)
    if '--check' in sys.argv[1:]:
        with open(OUT, 'r', encoding='utf-8') as f:
            cur = f.read()
        ok = cur == out
        print('CHECK %s sha=%s' % ('OK' if ok else 'DIFF', hashlib.sha256(out.encode()).hexdigest()))
        raise SystemExit(0 if ok else 1)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(out)
    print('wrote %s (%d bytes, sha256 %s)' % (OUT, len(out.encode('utf-8')), hashlib.sha256(out.encode()).hexdigest()))


if __name__ == '__main__':
    main()
