import * as THREE from 'three';
import { heightAt, installSurfaceGrid, surfaceAt, surfaceSlope, pavedAt, roadAt, gradedAt, paveGeometry, deckAt } from './height.js';
import { groundCoord, groundIndex, INTERCHANGE } from './outerTerrain.js';
import { RING, LANES } from './frontierPlan.js';
import { addEscarpments } from './escarpments.js';
import { TERRAIN, ISLAND } from '../config.js';
import { fbm, vnoise, mulberry32, smoothstep } from '../utils/noise.js';
import { loadModel, cloneModel } from './assets.js';
import { RIM_ROCK } from './rim_rock.js';
import { RIDE, ROOF } from '../vehicle/physics.js';
import { coverPointDiscs, BAND_NY, BAND_STEP } from './plan.js';
import { mergeInto } from './merge.js';

// Dune albedo + normal tile: one 512² tile repeated SAND_TILES times across TERRAIN.size (SAND_TILE_M
// metres per tile, ~2 cm/texel). Both maps derive from one height field so light and colour agree;
// integer wave-vector components make the field exactly periodic (no tile seam).
const SAND_TILES = 26 * TERRAIN.size/300;
// One ripple tile in metres (v runs along -z); anything continuing the desert pattern samples at this spacing.
export const SAND_TILE_M = TERRAIN.size / SAND_TILES;

// ─── the tile is laid down in world space ───
// Sampling the tile at its own uv repeats one 11.5 m pattern ~50× and reads as corduroy; both maps
// are addressed through a world-space frame instead:
//  - rsbSandUv warps placement by up to ~0.5 m on 26/31/53 m waves (breaks seam alignment);
//  - rsbRipEnv thins the grain out over 20-50 m patches (mean ~0.85; ripples terminate/restart).
// Shared with the drift material so storm mounds stay in register with the ground.
const TILE_SCALE = (1 / SAND_TILE_M).toFixed(6);
const SAND_WARP = /* glsl */`
vec2 rsbSandUv( vec2 w ){
  vec2 o = vec2(
    sin( w.y * 0.2013 + 1.7 ) * 0.31 + sin( w.y * 0.1181 - 4.2 ) * 0.19 + sin( w.x * 0.2404 + 2.9 ) * 0.07,
    sin( w.x * 0.1860 - 0.6 ) * 0.27 + sin( w.x * 0.1042 + 3.3 ) * 0.16 + sin( w.y * 0.2233 - 1.1 ) * 0.06 );
  return ( w + o ) * ${TILE_SCALE};
}
float rsbGr( vec2 q ){ return fract( sin( dot( q, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
float rsbGn( vec2 p ){
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( rsbGr( i ), rsbGr( i + vec2( 1.0, 0.0 ) ), f.x ),
              mix( rsbGr( i + vec2( 0.0, 1.0 ) ), rsbGr( i + vec2( 1.0, 1.0 ) ), f.x ), f.y );
}
float rsbRipEnv( vec2 w ){
  return 0.55 + 0.45 * clamp( rsbGn( w * 0.052 + 7.3 ) * 0.9 + rsbGn( w * 0.019 - 3.1 ) * 0.9, 0.0, 1.0 );
}
`;

// ─── ripples only lie on ground that can hold them ───
// Aeolian ripples belong to depositional surface below the ~32-34° angle of repose. Gate on the
// facet's own steepness from dFdx/dFdy of world position (macroscopic slope, not shading normal):
// smoothstep(0.809, 0.883, |n.y|) is 1 on flat sand and 0 past 28-36°, calibrated on mesh facet normals.
const RIP_SLOPE = /* glsl */`
float rsbRipSlope( vec3 p ){
  return smoothstep( 0.809, 0.883, abs( normalize( cross( dFdx( p ), dFdy( p ) ) ).y ) );
}
`;

export function makeSandDetail(size = 1024) {
// Six near-parallel trains (±6°) rather than a crossed lattice (which reads as carpet). Wave-vector
// magnitude k gives wavelength SAND_TILE_M/k: energy peaks at 42 cm, the 1.07 m train stays weak;
// the 1.75 power peaks crests and flattens troughs.
  const WAVES = [[9, 6, 0.22], [17, 12, 0.62], [22, 16, 1.0], [29, 20, 0.80], [37, 25, 0.50], [47, 33, 0.28]];
  const TAU = Math.PI * 2;

// Periodic value noise: lattice hashes wrap at P, so the field tiles by construction.
  const hsh = (a, b, P) => {
    const s = Math.sin((a * 127.1 + b * 311.7) + P * 0.017) * 43758.5453;
    return s - Math.floor(s);
  };
  const pnoise = (x, y, P) => {
    const xi = Math.floor(x), yi = Math.floor(y);
    const sx = x - xi, sy = y - yi;
    const u = sx * sx * (3 - 2 * sx), v = sy * sy * (3 - 2 * sy);
    const w = (i) => (i % P + P) % P;
    const x0 = w(xi), x1 = w(xi + 1), y0 = w(yi), y1 = w(yi + 1);
    const a = hsh(x0, y0, P), b = hsh(x1, y0, P), c = hsh(x0, y1, P), d = hsh(x1, y1, P);
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v;
  };
// x*P/size maps the texel range onto exactly [0,P], so every integer P tiles seamlessly.
  const pn = (x, y, P) => pnoise(x * P / size, y * P / size, P);

  const h = new Float32Array(size * size);    // relief + grain: drives albedo
  const hr = new Float32Array(size * size);   // relief alone: drives the normal map
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const bend = (pn(x, y, 3) - 0.5) * 1.5 + (pn(x, y, 8) - 0.5) * 0.9;
      let v = 0;
      for (const [kx, ky, amp] of WAVES) {
        const kmag = Math.hypot(kx, ky);
// Phase shift capped at min(1.7, kmag*0.16)*bend so crests meander without folding back.
        const s = 0.5 + 0.5 * Math.sin((kx * x + ky * y) * TAU / size + Math.min(1.7, kmag * 0.16) * bend);
        v += amp * Math.pow(s, 1.75);          // peaked crests, flat troughs — aeolian, not sinusoidal
      }
      hr[y * size + x] = v;
      const grain = pn(x, y, 460) * 0.55 + pn(x, y, 120) * 0.45;
      h[y * size + x] = v * 0.66 + (grain - 0.5) * 0.34 + 0.17;
    }
  }
  let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < h.length; i++) { if (h[i] < lo) lo = h[i]; if (h[i] > hi) hi = h[i]; }
  const inv = 1 / (hi - lo);

  const mk = (fill) => {
    const c = document.createElement('canvas'); c.width = c.height = size;
    const g = c.getContext('2d');
    const img = g.createImageData(size, size);
    fill(img.data);
    g.putImageData(img, 0, 0);
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(SAND_TILES, SAND_TILES);
    t.anisotropy = 16;
    return t;
  };

  const wrap = (i) => ((i % size) + size) % size;
  const atR = (x, y) => hr[wrap(y) * size + wrap(x)];

// Normal map is calibrated against its own distribution: pure relief (grain excluded — its 460-cell
// lattice is ~1 texel, under the 2-px differencing baseline), scaled so the 99.5th percentile slope
// is 28° (real stoss faces run to ~30° repose), keeping crests from facing away from the sun.
  const gx = new Float32Array(size * size), gy = new Float32Array(size * size);
  const mag = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
// 2-px taps: wider baseline for ripples; the 1-px gradient is dominated by the finest train.
    const i = y * size + x;
    gx[i] = atR(x - 2, y) - atR(x + 2, y);
    gy[i] = atR(x, y - 2) - atR(x, y + 2);
    mag[i] = Math.hypot(gx[i], gy[i]);
  }
  const p995 = Float32Array.from(mag).sort()[size * size - 1 - Math.floor(size * size * 0.005)];
  const gain = Math.tan(28 * Math.PI / 180) / (p995 || 1);

  const normalMap = mk((d) => {
    for (let i = 0; i < size * size; i++) {
      const nx = gx[i] * gain, ny = gy[i] * gain;
      const len = Math.hypot(nx, ny, 1);
      const k = i * 4;
      d[k] = (nx / len * 0.5 + 0.5) * 255;
      d[k + 1] = (ny / len * 0.5 + 0.5) * 255;
      d[k + 2] = (1 / len * 0.5 + 0.5) * 255;
      d[k + 3] = 255;
    }
  });

  const map = mk((d) => {
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const k = (h[y * size + x] - lo) * inv;
      const i = (y * size + x) * 4;
// Albedo: crest bleached/coarse, trough finer rust. 15% swing centred on the shader's mean
// (ceiling 0.985) so nothing clips to white.
      d[i] = (0.855 + 0.13 * k) * 255;
      d[i + 1] = (0.8275 + 0.135 * k) * 255;
      d[i + 2] = (0.8075 + 0.145 * k) * 255;
      d[i + 3] = 255;
    }
  });
  map.colorSpace = THREE.SRGBColorSpace;
  return { map, normalMap };
}

// One shared tile for everything made of the same sand (terrain + drifts): a second 512² pair
// would upload twice and fall out of register.
let sandTile;
export function sandDetail() { return sandTile || (sandTile = makeSandDetail()); }

// ─── a drift is the desert's own sand, moved ───
// Drifts sample the terrain tile in WORLD space (mesh scaling would stretch a baked uv) and reuse
// the same warp, Nyquist fade and slope gate so grain continues across the mound/desert junction.
export function makeDriftMaterial() {
  const { map, normalMap } = sandDetail();
  const mat = new THREE.MeshStandardMaterial({
// Fresh dust volume stays in the ground's brightness range (not brighter than the desert).
    color: SAND_C.clone().multiplyScalar(1.06),
    roughness: 0.97, metalness: 0.0, map, normalMap,
  });
  mat.name = 'drift_sand';   // surface_detail.js: no panel seams and no rivets on a sandpile
  mat.normalScale.set(1, 1);
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 rsbDriftF;\n' + SAND_WARP)
// uv_vertex runs before begin_vertex: use position (drifts are never instanced).
      .replace('#include <uv_vertex>', `#include <uv_vertex>
  vec3 rsbDrift = ( modelMatrix * vec4( position, 1.0 ) ).xyz;
  rsbDriftF = rsbDrift;
  #ifdef USE_MAP
    vMapUv = rsbSandUv( vec2( rsbDrift.x, -rsbDrift.z ) );
  #endif
  #ifdef USE_NORMALMAP
    vNormalMapUv = rsbSandUv( vec2( rsbDrift.x, -rsbDrift.z ) );
  #endif`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 rsbDriftF;\n' + SAND_WARP + RIP_SLOPE + '\nfloat gDrift = 1.0;')
      .replace('#include <map_fragment>', `vec3 rsbDriftBase = diffuseColor.rgb;
  #include <map_fragment>
// Same Nyquist window, world envelope and slope gate as the terrain, or the seam shows.
  gDrift = ( 1.0 - smoothstep( 0.0028, 0.0095, fwidth( vMapUv.x ) + fwidth( vMapUv.y ) ) )
         * rsbRipEnv( rsbDriftF.xz ) * rsbRipSlope( rsbDriftF );
  diffuseColor.rgb = mix( rsbDriftBase * vec3( 0.92, 0.895, 0.88 ), diffuseColor.rgb, gDrift );`)
      .replace('#include <normal_fragment_maps>', `#ifdef USE_NORMALMAP_TANGENTSPACE
  vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
  mapN.xy *= normalScale * gDrift;
  normal = normalize( tbn * mapN );
#endif`);
  };
  mat.customProgramCacheKey = () => 'rsb-drift-sand-2';
  return mat;
}

// ─── paved ground: pads and roads are engineering surfaces, not sand with a tint ───
// Shader recomputes height.js' pad/road falloff in world space: ripples off, 2.6 m deck slabs
// with joints on, lower roughness.
const PARS = /* glsl */`
uniform vec4 uPads[10];
uniform vec4 uRoads[6];
uniform float uRoadW[6];
uniform int uPadN;
uniform int uRoadN;
varying float vPave;
varying float vTrack;
varying vec3 vWP;
// Paint is resolved per pixel (the ~1.4 m vertex lattice cannot hold a 0.5 m taxi line or joint).
// rsbDeckPad is the deck edge only (pads to rim, roads to shoulder); gradedAt in height.js owns
// the wider earthwork blend.
float rsbDeckPad(vec2 p, vec4 pd){
  return 1.0 - smoothstep( pd.z * 0.78, pd.z * 1.06, distance( p, pd.xy ) );
}
// Street frame at a point: .xy unit vector along the winning street, .z signed metres across,
// .w metres along from its start. best/other = deck weight of winning/every other street, hw =
// winning half-width. A distance field alone cannot key ruts/washboards along the street axis.
vec4 rsbRoadFrame(vec2 p, out float best, out float other, out float hw){
  best = 0.0;
  other = 0.0;
  hw = 6.0;
  vec4 fr = vec4( 1.0, 0.0, 0.0, 0.0 );
  vec2 a = abs(p);
  float span = max(a.x,a.y);
  if (span > 90.0) {
// Quadrant folding keeps the perimeter + 8 radial feeders at constant cost; preserve dash phase.
    bool east = a.x > a.y;
    vec2 dir = east ? vec2(1.,0.) : vec2(0.,1.);
    float lateral = east ? p.y : p.x;
    float crossLane = (lateral - (lateral<0. ? ${LANES[0].toFixed(4)} : ${LANES[1].toFixed(4)})) * (east?1.:-1.);
    float hwSide = mix(6.,5.5,smoothstep(90.,105.,span));
    float ds = length(vec2(crossLane, max(0.,span-${INTERCHANGE.toFixed(5)})));
    float feeder = 1. - smoothstep(hwSide*.9,hwSide*1.14,ds);
    float radius = length(p);
    float toRing = radius - ${RING.toFixed(4)};
    float ring = 1.-smoothstep(4.98,6.24,abs(toRing));
    best = max(ring,feeder);
    other = min(ring,feeder);
    if (ring>feeder) {
      hw=5.5;
      float arc=atan(p.y,p.x)*${(Math.round(2*Math.PI*RING/6)*6/(Math.PI*2)).toFixed(7)};
      fr=vec4(vec2(-p.y,p.x)/radius,-toRing,arc);
    } else {
      hw = hwSide;
      fr=vec4(dir,crossLane,dot(dir,p)+90.);
    }
  } else {
    for ( int i = 0; i < 6; i++ ) {
      if ( i >= uRoadN ) break;
      vec4 rd = uRoads[ i ];
      vec2 ab = rd.zw - rd.xy;
      float ll = max( dot( ab, ab ), 1e-4 );
      vec2 dir = ab / sqrt( ll );
      vec2 c = rd.xy + ab * clamp( dot( p - rd.xy, ab ) / ll, 0.0, 1.0 );
      float k = 1.0 - smoothstep( uRoadW[ i ] * 0.90, uRoadW[ i ] * 1.14, distance( p, c ) );
      if ( k > best ) { other = max( other, best ); best = k; hw = uRoadW[ i ]; fr = vec4( dir, dot( p - c, vec2( -dir.y, dir.x ) ), dot( p - rd.xy, dir ) ); }
      else if ( k > other ) other = k;
    }
  }
  return fr;
}
void rsbMark(vec2 p, out float line, out float edge){
  line = 0.0;
  edge = 0.0;
  for ( int i = 0; i < 10; i++ ) {
    if ( i >= uPadN ) break;
    vec4 pd = uPads[ i ];
    float d = distance( p, pd.xy );
    float k = rsbDeckPad( p, pd );
// Painted border just inside the pad rim: 0.88..0.94 r band.
    float rr = d / pd.z;
    float band = smoothstep( 0.880, 0.902, rr ) * ( 1.0 - smoothstep( 0.940, 0.962, rr ) );
    edge = max( edge, band * smoothstep( 0.20, 0.45, k ) );
  }
// Streets carry no thermoplastic paint: ruts (TRACK) are the route cue.
}
float rsbMask(vec2 p){
  float w = 0.0;
  for ( int i = 0; i < 10; i++ ) {
    if ( i >= uPadN ) break;
    w = max( w, rsbDeckPad( p, uPads[ i ] ) );
  }
  return w;
}
float rsbHash(vec2 q){ return fract( sin( dot( q, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
float rsbNoise(vec2 p){
  vec2 i = floor( p ), f = fract( p );
  vec2 u = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( rsbHash( i ), rsbHash( i + vec2( 1.0, 0.0 ) ), u.x ),
              mix( rsbHash( i + vec2( 0.0, 1.0 ) ), rsbHash( i + vec2( 1.0, 1.0 ) ), u.x ), u.y );
}
// Unit-height bump profile from signed offset and half-width (metres); exp has no flat bottom/shoulder.
float rsbBump( float off, float halfW ){ float t = off / max( halfW, 1e-4 ); return exp( -t * t ); }
float gPave;
vec2 gPaveN = vec2( 0.0 );
float gPaveR = 0.0;
// Carriageway kept separate from plate: streets are pressed regolith, only pads get deck plate.
float gTrack;
vec2 gTrackN = vec2( 0.0 );
float gTrackR = 0.0;
// Ripple survival factor: 1 under the lens, 0 once the tile is denser than pixels.
float gRipple = 1.0;
// Sand blows across deck edges: drift noise removes plate in the outer band (no perfect circle).
float rsbPave(vec2 p, float v){
  float fringe = smoothstep( 0.02, 0.40, v ) * ( 1.0 - smoothstep( 0.52, 0.99, v ) );
  float drift = smoothstep( 0.40, 0.72, rsbNoise( p * 0.34 ) );
  return clamp( v - drift * fringe * 1.2, 0.0, 1.0 );
}
// Sin-free hash (runs 5× per fragment over the horizon).
float rsbHash12(vec2 q){
  vec3 p3 = fract( vec3( q.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) );
  p3 += dot( p3, p3.yzx + 33.33 );
  return fract( ( p3.x + p3.y ) * p3.z );
}
float rsbVnoise(vec2 p){
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( rsbHash12( i ), rsbHash12( i + vec2( 1.0, 0.0 ) ), f.x ),
              mix( rsbHash12( i + vec2( 0.0, 1.0 ) ), rsbHash12( i + vec2( 1.0, 1.0 ) ), f.x ), f.y );
}
// Mid-frequency ground sweep (rsbSweep), 0..1 mean 0.5 at every scale: four octaves, each alive
// while its wavelength spans a few pixels, so detail fades with distance instead of dropping off.
// Mean-preserved (caller modulates by s - 0.5). Streaked 3.6:1 along one bearing off the street grid
// so it reads as wind-laid ground, not a square noise lattice or more road.
vec2 rsbStreak(vec2 w, float f){
  vec2 ax = vec2( 0.9063, 0.4226 );
  return vec2( dot( w, ax ), dot( w, vec2( -ax.y, ax.x ) ) ) * vec2( f, f * 3.6 );
}
float rsbSweep(vec2 w, float px){
  float wx = rsbVnoise( rsbStreak( w, 0.062 ) );
  float wy = rsbVnoise( rsbStreak( w + 31.0, 0.045 ) );
// Warp coarse octaves before reading fine ones (or the square lattice shows through).
  vec2 q = w + vec2( wx, wy ) * 6.0;
  vec4 n = vec4( rsbVnoise( rsbStreak( q, 1.818 ) + 3.0 ),
                 rsbVnoise( rsbStreak( q, 0.5714 ) - 7.0 ),
                 rsbVnoise( rsbStreak( q, 0.1852 ) + 17.0 ),
                 wx );
  vec4 g = 1.0 - smoothstep( vec4( 0.110, 0.350, 1.080, 3.300 ),
                             vec4( 0.468, 1.488, 4.590, 14.025 ), vec4( px ) );
  vec4 wa = g * vec4( 0.34, 0.28, 0.22, 0.16 );
  float t = wa.x + wa.y + wa.z + wa.w;
  return mix( 0.5, dot( wa, n ) / max( t, 1e-4 ), smoothstep( 0.0, 0.10, t ) );
}
`;

// A deck is laid plate, not a printed grid (2.6 m slabs): running bond, variable seams/tones,
// slab tilt, bevelled joint normals, silt/oil/wear patches.
const SLABS = /* glsl */`
if ( gPave > 0.004 ) {
  vec2 g = vWP.xz / 2.6;
  g.x += floor( g.y ) * 0.5;                       // running bond
  vec2 id = floor( g );
  vec2 f = fract( g ) - 0.5;
  vec2 a = abs( f );
// Sawn joint half-width ~2.4..4.2 mm: w is a half-width in 2.6 m cell units (0.0024..0.0042).
  float w = 0.0024 + 0.0018 * rsbHash( id + 3.7 );    // no two seams are the same width
// Window grows with fwidth so sub-pixel joints report coverage instead of collapsing to a line.
  vec2 d = fwidth( vWP.xz ) / 2.6;                    // one pixel, in slab units
  vec2 hw = max( vec2( 0.0012 ), d * 0.9 );
// Coverage compensation: amplitude falls as w/(w+hw) as the screen window widens.
  vec2 jAmp = w / ( w + hw );
  float jx = ( 1.0 - smoothstep( w - hw.x, w + hw.x, a.x ) ) * jAmp.x;
  float jy = ( 1.0 - smoothstep( w - hw.y, w + hw.y, a.y ) ) * jAmp.y;
  float joint = max( jx, jy );
// gSeam: joint contrast eases to a floor past 0.02..0.16 slab/pixel (5..42 cm pixels).
  float gSeam = 1.0 - smoothstep( 0.02, 0.16, max( d.x, d.y ) );

// plate faces: two-tone sintered grey with occasional darker repair stock
  float tone = rsbHash( id );
  float repair = step( 0.86, rsbHash( id + 11.3 ) );
  vec3 slabCell = mix( vec3( 0.86, 0.88, 0.96 ), vec3( 1.10, 1.05, 0.99 ), tone );
  slabCell *= mix( 1.0, 0.72, repair );
// Mosaic converges to its mean (0.941) as gSeam closes, so distant deck keeps one tone.
  slabCell = mix( vec3( 0.941 ), slabCell, gSeam );
  vec3 slab = slabCell;
// Diamond tread on 0.76 m lattice, anti-aliased by te and switched off past half a plate per pixel.
  float te = clamp( max( hw.x, hw.y ) * 3.4, 0.02, 0.5 );
  float tread = smoothstep( 0.5 - te, 0.5 + te, fract( ( g.x + g.y ) * 3.4 ) )
              * smoothstep( 0.5 - te, 0.5 + te, fract( ( g.x - g.y ) * 3.4 ) );
  slab *= 0.97 + tread * 0.05 * gSeam;
  float grit = rsbNoise( vWP.xz * 2.9 );
  float drift = rsbNoise( vWP.xz * 0.13 );
  slab *= 0.90 + 0.18 * grit;
  slab *= 0.92 + 0.16 * drift;
// oil and coolant: dark, glossier than the plate
  float stain = smoothstep( 0.60, 0.86, rsbNoise( vWP.xz * 0.30 + 4.0 ) ) * ( 1.0 - joint );
  slab *= 1.0 - stain * 0.34;
  slab *= 1.0 - joint * 0.30;
  diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * slab, gPave );

// Silt filler: warm dark regolith packed into grooves; below plate brightness.
  float silt = smoothstep( 0.30, 0.62, rsbNoise( vWP.xz * 1.1 ) );
  vec3 siltC = vec3( 0.072, 0.046, 0.032 );
  diffuseColor.rgb = mix( diffuseColor.rgb, siltC, joint * gPave * ( 0.42 + silt * 0.34 ) * mix( 0.16, 1.0, gSeam ) );
// Pale dust lies along each plate's downwind edge, cell-keyed so it fades with gSeam.
  float edge = smoothstep( 0.30, 0.47, f.y * 0.7 + f.x * 0.3 + 0.35 ) * ( 1.0 - joint ) * gSeam;
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.26, 0.185, 0.125 ), edge * gPave * silt * 0.34 );

// Painted deck furniture: taxi centreline/shoulder stripes on roads, hazard border inside pad rims.
  float vLine, vEdge;
  rsbMark( vWP.xz, vLine, vEdge );
  float de = clamp( fwidth( vWP.x + vWP.z ) * 0.55 * 0.9, 0.01, 0.5 );
  float dash = smoothstep( 0.5 - de, 0.5 + de, fract( ( vWP.x + vWP.z ) * 0.55 ) );
  float wear = 0.70 + 0.30 * rsbNoise( vWP.xz * 2.6 );
  float paint = clamp( max( vLine, vEdge ) * ( 1.0 - joint * 0.8 ) * gPave * wear * 1.7, 0.0, 1.0 );
  vec3 markC = mix( vec3( 0.52, 0.465, 0.345), vec3( 0.045, 0.034, 0.028 ), 1.0 - dash );
  markC = mix( markC, vec3( 0.52, 0.465, 0.345 ), 1.0 - clamp( vEdge * 9.0, 0.0, 1.0 ) );
  diffuseColor.rgb = mix( diffuseColor.rgb, markC, paint * 0.92 );

// Relief: slab tilt + bevelled groove walls folded into the normal; t peaks mid-bevel.
  float tx = clamp( ( a.x - ( w - hw.x ) ) / ( 0.005 + 2.0 * hw.x ), 0.0, 1.0 );
  float ty = clamp( ( a.y - ( w - hw.y ) ) / ( 0.005 + 2.0 * hw.y ), 0.0, 1.0 );
  vec2 wall = vec2( 6.0 * tx * ( 1.0 - tx ) * sign( f.x ) * jAmp.x, 6.0 * ty * ( 1.0 - ty ) * sign( f.y ) * jAmp.y );
  vec2 tilt = vec2( rsbHash( id + 1.7 ), rsbHash( id + 8.3 ) ) - 0.5;
// Groove-wall normal keeps a 30% floor at range; slab tilt fades out with gSeam².
  gPaveN = ( wall * 0.62 * mix( 0.30, 1.0, gSeam ) + tilt * 0.055 * gSeam * gSeam ) * gPave;
  gPaveR = clamp( ( joint * 0.55 + stain * -0.45 + grit * 0.10 ) * gPave - paint * 0.34, -0.5, 0.6 );
}
`;

// Street = graded, not paved: multipliers on the sand in diffuseColor (same Martian ground pressed
// denser/coarser/darker), keyed to the street's own axis for ruts, washboards, berms and drift.
const TRACKSURF = /* glsl */`
if ( gTrack > 0.004 ) {
  float trkW, jctW, hw;
  vec4 fr = rsbRoadFrame( vWP.xz, trkW, jctW, hw );
// On wide desert cells the interpolated shoulder can drift ~1 m: re-derive from analytic track distance.
  gTrack = mix(gTrack,trkW*(1.-gPave),.913*desert);
  vec2 dir = fr.xy;
  vec2 perp = vec2( -dir.y, dir.x );
  float across = fr.z;
  float along = fr.w;
  float px = fwidth( vWP.x ) + fwidth( vWP.z );          // metres of ground behind one pixel
// Anything narrower than a few pixels cannot be shaded, only averaged: gate relief on reslv.
  float reslv = 1.0 - smoothstep( 0.012, 0.055, px );
// Wheel gauge 1.10 m either side of centreline (shipped rig), so ruts match the actual axle.
  float gauge = 1.10;
  float rw = 0.30 + px * 0.8;
  float bA = rsbBump( across - gauge, rw );
  float bB = rsbBump( across + gauge, rw );
  float ruts = clamp( bA + bB, 0.0, 1.0 );
// Spoil berms outside the ruts and a dust crown between them.
  float berms = rsbBump( abs( across ) - ( gauge + rw * 1.8 ), 0.40 + px );
  float crown = rsbBump( across, gauge * 0.58 );
// Travelled band tapers into the graded shoulder.
  float band = 1.0 - smoothstep( hw * 0.42, hw * 1.02, abs( across ) );
// Junction: ruts hand over to churned, coarser, darker noise.
  float jct = smoothstep( 0.22, 0.70, jctW );
  float churn = rsbNoise( vWP.xz * 1.35 + 7.0 ) * 0.55 + rsbNoise( vWP.xz * 4.6 ) * 0.45;
// Coarse aggregate worked to the surface only while a pixel is finer than the clasts.
  float agg = smoothstep( 0.44, 0.84, rsbNoise( vWP.xz * 3.6 ) ) * reslv;
// Pale dust patches at dune scale.
  float fines = smoothstep( 0.50, 0.86, rsbNoise( vWP.xz * 0.38 + 12.0 ) );

// Compacted regolith is cooler/coarser (fines stripped): chromatic separation, not just darkening.
// Wheel tracks cut a darker pair of ruts; linework hugs the same triangles as the vehicle.
  float tread = 0.5 + 0.5 * cos(along*19.0 + 13.0 * abs(abs(across)-gauge));
  float closeTrack = reslv * ruts * (1.0-jct);
  vec3 compressed = vec3(0.147,0.103,0.083) * (0.80 + 0.33*churn + 0.13*sweepT);
  compressed *= 1.0 - ruts * (1.0-jct*0.8) * 0.20;
  compressed *= 1.0 + berms * 0.19 + crown * 0.045 - closeTrack * tread * 0.105;
  compressed *= 1.0 - agg * (0.16 + jct * 0.15) - jct * churn * 0.12;
  compressed = mix(compressed,vec3(0.31,0.101,0.043),fines*(1.0-band*0.85)*0.57);

// Worn mineral-white edge strips + staggered hazard tabs at junctions.
  float side = abs(across);
  float aa = clamp(0.5*dot(fwidth(vWP.xz),abs(perp)),0.008,0.35);
  float hem = abs(side-(hw-1.06));
  float stripe = (1.0-smoothstep(0.086-aa,0.086+aa,hem)) * min(1.0,0.115/aa);
  float dash = abs(mod(along+3.0,6.0)-3.0);
  float da = clamp(0.6*dot(fwidth(vWP.xz),abs(dir)),0.01,0.85);
  float centre = (1.0-smoothstep(0.085-aa,0.085+aa,side)) * (1.0-smoothstep(1.07-da,1.07+da,dash)) * min(1.0,0.10/aa);
  float tape = (1.0-smoothstep(0.14-aa,0.14+aa,abs(side-(hw-1.49)))) * (1.0-smoothstep(0.32-da,0.32+da,dash));
  float wear = (0.42+churn*0.58)*(1.0-fines*0.52) * (1.0-smoothstep(0.07,0.61,jctW));
  compressed = mix(compressed,vec3(0.69,0.64,0.51),max(stripe,centre*0.58) * wear);
  compressed = mix(compressed,vec3(0.84,0.37,0.072),tape * wear);
  diffuseColor.rgb = mix(diffuseColor.rgb,compressed,gTrack);
  float rutSlope = ( bA * ( across - gauge ) + bB * ( across + gauge ) ) * ( 0.11 / ( rw * rw ) );
// Washboard: ~0.42 m ridges across travel (shading only).
  float wash = cos( along * 14.96 ) * 0.075 * band * ( 1.0 - jct ) * reslv;
  gTrackN += ( -perp * rutSlope - dir * wash ) * gTrack * reslv;
// Packed ground smoother, ruts most; worked aggregate rougher.
  gTrackR = ( -0.11 * band - 0.07 * ruts + 0.06 * agg ) * gTrack;
}
`;

function applyPaving(mat, lightLevel) {
  const { pads, roads } = paveGeometry();
  const P = new Array(10).fill(null).map(() => new THREE.Vector4());
  for (let i = 0; i < P.length; i++) if (pads[i]) P[i].set(pads[i][0], pads[i][1], pads[i][2], 0);
  const R = new Array(6).fill(null).map(() => new THREE.Vector4());
  const RW = new Array(6).fill(0);
  roads.forEach((r, i) => { R[i].set(r[0], r[1], r[2], r[3]); RW[i] = r[4]; });
  const u = { uStreet: lightLevel, uPads: { value: P }, uRoads: { value: R }, uRoadW: { value: RW }, uPadN: { value: pads.length }, uRoadN: { value: roads.length } };
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aLamp;\nvarying float vLamp;\nattribute float aDeck;\nvarying float vDeck;\nattribute float aRock;\nvarying float vRock;\n' + PARS + SAND_WARP)
      .replace('#include <uv_vertex>', `#include <uv_vertex>
// Mesh uv is the world frame: a TERRAIN.size plane over SAND_TILES puts the middle tile at
// x=z=0, so re-deriving from position lands on the same grid; only the warp is new.
  vec3 rsbVW = ( modelMatrix * vec4( position, 1.0 ) ).xyz;
  #ifdef USE_MAP
    vMapUv = rsbSandUv( vec2( rsbVW.x, -rsbVW.z ) );
  #endif
  #ifdef USE_NORMALMAP
    vNormalMapUv = rsbSandUv( vec2( rsbVW.x, -rsbVW.z ) );
  #endif`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
  vWP = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;
  vPave = rsbMask( vWP.xz );
  { float trk, jct, hw; rsbRoadFrame( vWP.xz, trk, jct, hw ); vTrack = trk; }
// Graded building deck is per-vertex data (not a per-frame rect-SDF loop at 48k vertices).
  vLamp = aLamp;
  vDeck = aDeck;
// One scalar aRock drives both CPU tint and shader ripple gate.
  vRock = aRock;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uStreet;\nvarying float vLamp;\nvarying float vDeck;\nvarying float vRock;\n' + PARS + SAND_WARP + RIP_SLOPE)
      .replace('#include <map_fragment>', `#include <map_fragment>
// Ripple map fades to its mean with texture density (Nyquist window 3.2..11 cm/pixel) so dune
// faces don't moiré into stripes; gRipple is also gated by ripEnv and (1 - vRock).
  gRipple = ( 1.0 - smoothstep( 0.0028, 0.0095, fwidth( vMapUv.x ) + fwidth( vMapUv.y ) ) )
          * rsbRipEnv( vWP.xz ) * rsbRipSlope( vWP ) * ( 1.0 - vRock );
  gPave = rsbPave( vWP.xz, max( vPave, vDeck ) );
// At an avenue/apron meeting the plate wins, ending grading at the pad rim.
  float desert = smoothstep(90.,106.,max(abs(vWP.x),abs(vWP.z)));
  gTrack = mix(rsbPave(vWP.xz,vTrack),vTrack,desert*.76) * (1.-gPave);
// (no vColor here: color_fragment multiplies the vertex tint after this chunk)
  diffuseColor.rgb = mix( vec3( 0.92, 0.895, 0.88 ), diffuseColor.rgb, gRipple * ( 1.0 - gTrack * 0.66 ) );
// rsbSweep drives scoured lag gravel (darker, cooler) and pale dust skin as multiplicative tints;
// per-channel so hue separates basalt from dust. Vertex tint multiplies in afterwards.
  float sweepPx = fwidth( vWP.x ) + fwidth( vWP.z );
  float sweepT = ( rsbSweep( vWP.xz, sweepPx ) - 0.5 ) * 2.0;
// Deck and street drop most mid-frequency tone (street keeps ~a quarter).
  float sweepOpen = ( 1.0 - gPave ) * ( 1.0 - gTrack * 0.72 );
  float lag = clamp( -sweepT, 0.0, 1.0 );  lag = lag * lag * ( 3.0 - 2.0 * lag );
  float pale = clamp( sweepT, 0.0, 1.0 );  pale = pale * pale * ( 3.0 - 2.0 * pale );
// Lag loses red, pallings keep it (hue, not just brightness).
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.845, 0.880, 0.950 ), lag * sweepOpen );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 1.140, 1.095, 0.980 ), pale * sweepOpen );
  float sweepLum = dot( diffuseColor.rgb, vec3( 0.333 ) );
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( sweepLum ), lag * sweepOpen * 0.16 );
// Mineral base colour only on unpaved ground, before paving/paint.
`)
      .replace('#include <color_fragment>', `#include <color_fragment>
  diffuseColor.rgb = mix(diffuseColor.rgb,vec3(0.175,0.156,0.139),gPave*0.94);` + SLABS + TRACKSURF)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
  totalEmissiveRadiance += uStreet * diffuseColor.rgb * (vec3(1.04,0.89,0.58) * vLamp +
    vec3(0.19,0.32,0.43) * gTrack * smoothstep(0.18,0.45,diffuseColor.g));`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
  roughnessFactor = mix( roughnessFactor, roughnessFactor * 0.80, gPave );
// Sintered dust is matte (roughness floor 0.58, no sky-mirror pads).
  roughnessFactor = clamp( roughnessFactor + gPaveR + gTrackR, 0.58, 1.0 );`)
      .replace('#include <normal_fragment_maps>', `#ifdef USE_NORMALMAP_TANGENTSPACE
  vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
  mapN.xy *= normalScale * ( 1.0 - gPave * 0.95 ) * ( 1.0 - gTrack * 0.72 ) * gRipple;
  mapN.xy += gPaveN + gTrackN;
  normal = normalize( tbn * mapN );
#endif`);
  };
// three keys program cache on shader source; patched material needs its own key.
  mat.customProgramCacheKey = () => 'rsb-paved-terrain-outer-3';
  return u;
}

// Linear albedo palette: dark saturated iron-oxide rust (bright values blow out under the key sun).
// SAND_A/B/C dune field, PAVE/TRACK/SPECK/GRAVEL engineered surfaces.
const SAND_A = new THREE.Color(0.38, 0.102, 0.037);  // rust dune field
const SAND_B = new THREE.Color(0.19, 0.051, 0.022);  // deeper terracotta in troughs
const SAND_C = new THREE.Color(0.475, 0.169, 0.057);  // sun-lit crest
const PAVE   = new THREE.Color(0.150, 0.112, 0.090);  // dust-covered pads & roads
const TRACK  = new THREE.Color(0.085, 0.046, 0.028);  // compacted wheel lanes
const SPECK  = new THREE.Color(0.060, 0.026, 0.016);  // grit crust
const GRAVEL = new THREE.Color(0.105, 0.043, 0.022);  // dark scree drifts
// Bedrock (rampart): cool desaturated basalt/rockface — the mantle's oxide hue is lost with it;
// value held near GRAVEL because hue, not lightness, survives to the horizon.
const BASALT   = new THREE.Color(0.050, 0.043, 0.045);  // fresh face, shade-cool
const ROCKFACE = new THREE.Color(0.104, 0.088, 0.080);  // ledge dusted by the same fines as everything else

export function createTerrain(scene) {
  const { size, seg } = TERRAIN;
// RETAINED RUNTIME PRIMITIVE: this is the planet — seg² lattice displaced from heightAt and
// painted per vertex (colours/decks/rocks), re-surveyed after the site plan cuts footings.
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i=0;i<pos.count;i++) {
    pos.setXYZ(i,groundCoord(i%(seg+1)),0,groundCoord(Math.floor(i/(seg+1))));
  }
// Keep corner vertices for surfaceAt indexing but drop triangles beyond r=282 from the draw.
  const indices = geo.index.array;
  let count=0;
  for (let i=0;i<indices.length;i+=6) {
    const n=indices[i];
    if (pos.getX(n)**2 + pos.getZ(n)**2 > 282*282) continue;
    for(let j=0;j<6;j++) indices[count++]=indices[i+j];
  }
  geo.setIndex(new THREE.BufferAttribute(indices.slice(0,count),1));
  const colors = new Float32Array(pos.count * 3);
  const decks = new Float32Array(pos.count);
  const rocks = new Float32Array(pos.count);
  const nodes = new Float32Array(pos.count);
  const col = new THREE.Color();
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geo.setAttribute('aDeck', new THREE.BufferAttribute(decks, 1));
  geo.setAttribute('aRock', new THREE.BufferAttribute(rocks, 1));

// Ground survey: height, deck cover, colour terms; run at build and again after lots are claimed.
  function survey(regrade=false) {
// Regrade only the region with building foundations (perimeter already surveyed).
    const w = seg+1;
    for (let i=0;i<pos.count;i++) {
      const x=pos.getX(i), z=pos.getZ(i);
      if (regrade && x*x+z*z>140*140) continue;
      const y=heightAt(x,z);
      nodes[i]=y;
      pos.setY(i,y);
    }
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      if (regrade && x*x+z*z>140*140) continue;
      const y=nodes[i];
      decks[i] = deckAt(x, z);
      const tint = fbm(x * 0.02 + 11, z * 0.02 + 5, 3);
      col.copy(SAND_A).lerp(SAND_B, smoothstep(0.35, 0.95, tint));
      col.lerp(SAND_C, smoothstep(2.2, 7.5, y) * 0.45);           // bright rim crest
      col.lerp(SAND_B, smoothstep(-1, -4, y) * 0.6);              // darker beyond the cliff
      const plate = pavedAt(x, z);
      const road = roadAt(x, z);
      if (plate > 0) col.lerp(PAVE, plate * 0.85);             // cream aprons and building decks
// Carriageway darkens toward TRACK (keeps rust hue); vertex half of shader gTrack.
      if (road > 0) col.lerp(TRACK, road * 0.62);
      const eng = Math.max(plate, road);
// soft dune banding so large flats never read as a dead sheet
      col.multiplyScalar(0.94 + 0.12 * vnoise(x * 0.35, z * 0.35));
// Gravel drifts / wind-scoured bands at mid-scale.
      const gravel = smoothstep(0.58, 0.82, fbm(x * 0.055 + 31, z * 0.055 + 17, 3));
      col.lerp(GRAVEL, gravel * 0.42 * (1 - eng * 0.4));
      col.lerp(SAND_C, Math.pow(smoothstep(0.55, 0.95, vnoise(x * 0.12, z * 0.12 + 40)), 2) * 0.20);
      if (plate > 0.15) {
        const lane = smoothstep(0.62, 0.94, vnoise(x * 0.09 + 3, z * 0.09 + 71));
        col.lerp(TRACK, lane * plate * 0.5);                   // worn, compacted darker strips
        col.lerp(SAND_C, smoothstep(0.7, 0.97, vnoise(x * 0.5, z * 0.5)) * plate * 0.22);
      }
// Neighbour-height slope for the exposed rock mask (handles lattice change at city edge).
      const radial = Math.hypot(x,z);
      const prov = smoothstep(110,140,radial);
      let outcrop=0;
      if (prov>0 && i>w && i<pos.count-w && i%w>0 && i%w<seg) {
        const slope = Math.hypot((nodes[i+1]-nodes[i-1])/(pos.getX(i+1)-pos.getX(i-1)),
          (nodes[i+w]-nodes[i-w])/(pos.getZ(i+w)-pos.getZ(i-w)));
        const west = 1-smoothstep(-90,62,x);
        const shadow = smoothstep(.16,.47,slope) * (.5 + .28*west);
        outcrop=prov*(1-Math.min(1,eng*2))*Math.max(shadow,smoothstep(.53,.85,slope));
        const silt=prov*(1-eng)*smoothstep(-20,139,x)*smoothstep(-113,0,z);
        col.lerp(SAND_C, .48*silt*smoothstep(-1,3,y));
        col.lerp(SAND_B, .32*prov*west*(1-eng));
      }
      rocks[i] = outcrop;
// Outcrop tint last: sand terms above must agree with shader's (1 - vRock) gate.
      if (outcrop > 0.004) {
        const ledge = smoothstep(0.40, 0.74, fbm(x * 0.048 + 7, z * 0.048 - 19, 3));
        col.lerp(BASALT, outcrop * 0.90);
        col.lerp(ROCKFACE, outcrop * ledge * 0.55);
      }
      colors[i * 3] = col.r; colors[i * 3 + 1] = col.g; colors[i * 3 + 2] = col.b;
    }
    installSurfaceGrid(nodes, seg, size);
    geo.attributes.color.needsUpdate = true;
    geo.attributes.aDeck.needsUpdate = true;
    geo.attributes.aRock.needsUpdate = true;
    pos.needsUpdate = true;
    geo.computeVertexNormals();
  }

  survey();
  const mat = new THREE.MeshStandardMaterial({
    vertexColors: true, roughness: 0.94, metalness: 0.0,
  });
  const detail = sandDetail();
  mat.map = detail.map;
  mat.normalMap = detail.normalMap;
// normalScale 1.0: slopes are pre-calibrated, distance fade handles aliasing.
  mat.normalScale.set(1, 1);
  const lightLevel = { value: 0 };
  const lamp = new THREE.BufferAttribute(new Float32Array(pos.count),1);
  geo.setAttribute('aLamp',lamp);
  applyPaving(mat,lightLevel);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.receiveShadow = true;
  mesh.name = 'terrain';
  mesh.userData.streetLevel = lightLevel;
// Bake street fixture light into a per-vertex scalar field; scale at dusk, no per-lamp lights.
  mesh.userData.lightDeck = sources => {
    const cells = 1/TERRAIN.step;
    lamp.array.fill(0);
    for (const p of sources) {
      const cx=groundIndex(p.x), cz=groundIndex(p.z);
      const reach = Math.ceil(cells*10);
      for (let j = Math.max(0,Math.floor(cz-reach)); j<=Math.min(seg,cz+reach); j++)
        for (let i = Math.max(0,Math.floor(cx-reach)); i<=Math.min(seg,cx+reach); i++) {
          const k = j*(seg+1)+i;
          const d2 = (p.x-pos.getX(k))**2 + (p.z-pos.getZ(k))**2;
          lamp.array[k] += Math.exp(-d2/17) * (1-smoothstep(60,100,d2));
        }
    }
    lamp.needsUpdate = true;
  };
  scene.add(mesh);
// props.js claims footings while placing; regrade puts ground/deck mask/surfaceAt back in sync.
  mesh.regrade = () => {
    survey(true);
    geo.computeBoundingSphere();
  };
  return mesh;
}

// Open-desert boulders: built from the same `rim_rock` kit as the rampart.
// Bound: within the mesh's shortest half-extent (no rocks past drawn triangles).
// Solidity: footprints returned for collision (discs measured from the transformed clone).
// Siting: only engineered ground (gradedAt) excluded; runs after buildBase + terrain.regrade().
// Material: rim kit's rock_basalt maps (one merged batch) instead of untextured Kenney rocks.
const SCATTER_R = ISLAND.rim + 12;
// Keep vehicle-sized stones on the drivable side of the wall's lowest toe.
const SAND_R = ISLAND.radius - 8;

// ─── a scatter stone's collision is the geometry the rover's hull actually meets ───
// Scatter discs are measured from the transformed clone (not the authored RIM_ROCK outline):
// wall faces have |n.y| <= BAND_NY and vertical extent >= BAND_STEP overlapping
// [ground+RIDE, ground+ROOF] (RIDE/ROOF from physics.js, BAND_NY/BAND_STEP from plan.js).

// One sweep returns `pts` (flat [x,z,...] wall-face centroids) and `reach` (furthest horizontal
// step from the stone centre to any vertex, i.e. drawn body). Exported for node tests.
export function stoneMeasurement(o, groundAt = surfaceAt) {
  const pts = [];
  let reach = 0;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3(), n = new THREE.Vector3();
  o.updateMatrixWorld(true);
  o.traverse(m => {
    if (!m.isMesh || !m.geometry) return;
    const pos = m.geometry.attributes?.position;
    if (!pos) return;
    const idx = m.geometry.index, tri = idx ? idx.count : pos.count;
    const cx = o.position.x, cz = o.position.z;
    for (let t = 0; t + 2 < tri; t += 3) {
      const i0 = idx ? idx.getX(t) : t, i1 = idx ? idx.getX(t + 1) : t + 1, i2 = idx ? idx.getX(t + 2) : t + 2;
      a.fromBufferAttribute(pos, i0).applyMatrix4(m.matrixWorld);
      b.fromBufferAttribute(pos, i1).applyMatrix4(m.matrixWorld);
      c.fromBufferAttribute(pos, i2).applyMatrix4(m.matrixWorld);
      let d = Math.hypot(a.x - cx, a.z - cz); if (d > reach) reach = d;
      d = Math.hypot(b.x - cx, b.z - cz); if (d > reach) reach = d;
      d = Math.hypot(c.x - cx, c.z - cz); if (d > reach) reach = d;
      const lo = Math.min(a.y, b.y, c.y), hi = Math.max(a.y, b.y, c.y);
      if (hi - lo < BAND_STEP) continue;
      ab.subVectors(b, a); ac.subVectors(c, a);
      n.crossVectors(ab, ac).normalize();
      if (Math.abs(n.y) > BAND_NY) continue;
      const mx = (a.x + b.x + c.x) / 3, mz = (a.z + b.z + c.z) / 3;
      const gy = groundAt(mx, mz);
      if (lo > gy + ROOF || hi < gy + RIDE) continue;
      pts.push(mx, mz);
    }
  });
  return { pts, reach };
}

// coverPointDiscs lives in plan.js beside coverDiscs (imported above).

// Max height / collision-band width; exported so tools/boulder-spire-probe.mjs shares this number.
export const BOULDER_MAX_SLENDER = 3;

export async function createRocks(scene, avoid = []) {
  const kit = await loadModel('rim_rock');   // already fetched by buildBase's hero list
// Weighted archetype bag (6 silhouettes): chips stay most common, but blocky families outnumber
// the flat ones so the mid-field isn't all pancake.
  const BAG = ['cobble', 'cobble', 'cobble', 'cobble', 'slab', 'slab', 'ledge',
    'block', 'block', 'block', 'shard', 'shard', 'shard', 'mega', 'mega'];
  const clast = {};
  for (const name of new Set(BAG)) clast[name] = kit.getObjectByName(name);
  const rand = mulberry32(777);
  const group = new THREE.Group();
  group.name = 'rock-scatter';
  const solids = addEscarpments(scene,surfaceAt,avoid);
  const placed=[], records=[], slumped=[];
  avoid=avoid.concat(solids);
// Furthest wall-band point from the stone's own centre (width in collision band).
  const bandReachOf = (m, cx, cz) => {
    let b = 0;
    for (let k = 0; k + 1 < m.pts.length; k += 2) b = Math.max(b, Math.hypot(m.pts[k] - cx, m.pts[k + 1] - cz));
    return b;
  };
// Visual silhouette widths across the stone at 50% and 85% height (chords from triangle-plane
// intersections, not vertices), maximised over 8 axes (<= ~2% low). Returns widths, chord counts,
// vertex span, so a missed plane is distinguishable from a needle.
  const sectionWidths = (o, gy) => {
    const chords = [[], []];
    let ylo = Infinity, yhi = -Infinity;
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), p = new THREE.Vector3();
    const watch = v => { if (v.y < ylo) ylo = v.y; if (v.y > yhi) yhi = v.y; };
// Height planes come from mesh vertices, not the Box3: a tilted stone's box can be 0.5 m taller
// than its drawn top, aiming the shoulder plane into empty air.
    o.traverse(m => {
      if (!m.isMesh || !m.geometry) return;
      const pos = m.geometry.attributes?.position;
      if (!pos) return;
      for (let i = 0; i < pos.count; i++) { a.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); watch(a); }
    });
    const hEye = yhi - gy;
    const planes = [gy + 0.5 * hEye, gy + 0.85 * hEye];
    const cut = (k, y, u, v) => {
      if (v.y === u.y) return;
      const t = (y - u.y) / (v.y - u.y);
      if (!(t >= 0 && t <= 1)) return;
      p.copy(u).lerp(v, t);
      chords[k].push(p.x, p.z);
    };
    o.traverse(m => {
      if (!m.isMesh || !m.geometry) return;
      const pos = m.geometry.attributes?.position;
      if (!pos) return;
      const idx = m.geometry.index;
      const count = idx ? idx.count : pos.count;
      for (let t = 0; t + 2 < count; t += 3) {
        const i0 = idx ? idx.getX(t) : t;
        const i1 = idx ? idx.getX(t + 1) : t + 1;
        const i2 = idx ? idx.getX(t + 2) : t + 2;
        a.fromBufferAttribute(pos, i0).applyMatrix4(m.matrixWorld);
        b.fromBufferAttribute(pos, i1).applyMatrix4(m.matrixWorld);
        c.fromBufferAttribute(pos, i2).applyMatrix4(m.matrixWorld);
        for (let k = 0; k < 2; k++) { cut(k, planes[k], a, b); cut(k, planes[k], b, c); cut(k, planes[k], c, a); }
      }
    });
    const AX = [];
    for (let k = 0; k < 8; k++) { const t = k * Math.PI / 8; AX.push(Math.cos(t), Math.sin(t)); }
    const width = xs => {
      let w = 0;
      for (let k = 0; k < AX.length; k += 2) {
        let lo = Infinity, hi = -Infinity;
        for (let i = 0; i + 1 < xs.length; i += 2) {
          const q = xs[i] * AX[k] + xs[i + 1] * AX[k + 1];
          if (q < lo) lo = q; if (q > hi) hi = q;
        }
        if (hi - lo > w) w = hi - lo;
      }
      return w;
    };
// Publish chord counts and vertex span: 0 width alone can't distinguish missed plane from needle.
    return { mid: width(chords[0]), top: width(chords[1]), midChords: chords[0].length / 2, topChords: chords[1].length / 2,
      hiM: hEye, loM: ylo - gy };
  };
  const n = new THREE.Vector3();
  const UP = new THREE.Vector3(0, 1, 0);
  const qTilt = new THREE.Quaternion(), qYaw = new THREE.Quaternion();
  let guard = 0;
// Rejection budget (12000) far above the 82 stones placed: paved ground/steep faces are most of the island.
  while (placed.length < 82 && guard++ < 12000) {
    const a = rand() * Math.PI * 2;
    const r = 26 + Math.pow(rand(), 0.62) * (SAND_R - 26);
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (gradedAt(x, z) > 0.02) continue;             // no boulder on engineered ground
    if (surfaceSlope(x, z) > 0.5) continue;          // one clinging to a 27° face reads as a mistake
    const name = BAG[Math.floor(rand() * BAG.length)];
    const spec = RIM_ROCK[name];
// Runtime scale 0.42..1.04 keeps the kit's 0.94..4.4 m spread; size from archetype then draw.
    const s = 0.42 + Math.pow(rand(), 1.6) * 0.62;
// Y drawn independently of s: lets a cobble stand as a chip or a block slump as a slab.
    const sy = s * (0.70 + rand() * 0.75);
// Uniform XZ scale (discs are circles). Transform built before rejection tests, but yaw draw stays
// where it was (after rejection) so every rand() slot is preserved; pre-rejection measurement
// runs at yaw 0 (yaw changes only the seating re-aim; accepted stone measured again in full).
    const e = Math.max(1.2, spec.reachT * s);
    n.set(
      -(surfaceAt(x + e, z) - surfaceAt(x - e, z)) / (2 * e), 1,
      -(surfaceAt(x, z + e) - surfaceAt(x, z - e)) / (2 * e)
    ).normalize();
    const o = cloneModel(clast[name]);
    o.scale.set(s, sy, s);
    o.quaternion.copy(qTilt.setFromUnitVectors(UP, n));
    o.position.set(x, surfaceAt(x, z), z);
    o.updateMatrixWorld(true);
// Seat the lowest transformed vertex 0.045*spec.h*sy under the surveyed surface (measured, not
// a constant) so the sole seals into sand at any tilt; residual is ripple-scale dune flanks.
    {
      const bb = new THREE.Box3().setFromObject(o);
      o.position.y += (surfaceAt(x, z) - 0.045 * spec.h * sy) - bb.min.y;
      o.updateMatrixWorld(true);
    }
    const rad = stoneMeasurement(o).reach;
// Reject if drawn body's measured reach crosses SAND_R (not just the centre).
    if (r + rad > SAND_R) continue;
    let ok = true;
// Space gaps, not centres: discs 2 m apart can still hold a 3.2 m body.
    for (const p of placed) if (Math.hypot(x - p[0], z - p[1]) < p[2] + rad + 3.6) ok = false;
    for (const c of avoid) {
      if (c.floor === undefined && Math.hypot(x - c.x, z - c.z) < c.r + rad + 2.6) { ok = false; break; }
    }
    if (!ok) continue;
// Accepted stone takes yaw here (one draw), then is transformed/seated again for the discs.
    qYaw.setFromAxisAngle(UP, rand() * Math.PI * 2);
// Sole matched to slope at the rock's own width (surface-grid truth = what the rover drives on).
    o.quaternion.copy(qTilt.setFromUnitVectors(UP, n)).multiply(qYaw);
    o.position.set(x, surfaceAt(x, z), z);
    o.updateMatrixWorld(true);
    const bb = new THREE.Box3().setFromObject(o);
    o.position.y += (surfaceAt(x, z) - 0.045 * spec.h * sy) - bb.min.y;
    o.updateMatrixWorld(true);
    let meas = stoneMeasurement(o);
    let bandReach = bandReachOf(meas, x, z);
    let heightM = new THREE.Box3().setFromObject(o).max.y - surfaceAt(x, z);
// Slender stones (> BOULDER_MAX_SLENDER × band width) are obelisks: slump scale.y in up to 4 passes,
// re-measuring the band after each squash (squashing also flattens side faces out of the band
// filter). Decide on the two-decimal published figures (+toFixed(2)) the probe's ruler reads.
    const h0 = heightM, br0 = bandReach;
    for (let pass = 0; pass < 4; pass++) {
      const hRead = +heightM.toFixed(2), bRead = +bandReach.toFixed(2);
      if (!(bRead > 0.05 && hRead > BOULDER_MAX_SLENDER * bRead)) break;
      o.scale.y *= (BOULDER_MAX_SLENDER * bRead) / hRead;
      o.position.set(x, surfaceAt(x, z), z);
      const bbS = new THREE.Box3().setFromObject(o);
      o.position.y += (surfaceAt(x, z) - 0.045 * spec.h * sy) - bbS.min.y;
      o.updateMatrixWorld(true);
      meas = stoneMeasurement(o);
      bandReach = bandReachOf(meas, x, z);
      heightM = new THREE.Box3().setFromObject(o).max.y - surfaceAt(x, z);
    }
    if (Math.abs(h0 - heightM) > 0.005) {
      slumped.push({ name, x: +x.toFixed(2), z: +z.toFixed(2),
        from: `${h0.toFixed(2)} m over ${br0.toFixed(2)} m band`,
        to: `${heightM.toFixed(2)} m over ${bandReach.toFixed(2)} m band` });
    }
    group.add(o);
    placed.push([x, z, rad]);
    const discs = coverPointDiscs(meas.pts);
// Discs are the clone's filtered band geometry; whatever stands into the hull path stops it.
    for (const d of discs) {
      solids.push({ x: +d.x.toFixed(2), z: +d.z.toFixed(2), zone: 'scatter',
        prop: `scatter:rock#${placed.length - 1}`, r: +d.r.toFixed(2),
// Each disc carries its measured box (like lot()) so the audit can tell bulge from invisible wall.
        lot: { cx: +d.x.toFixed(2), cz: +d.z.toFixed(2), hw: +d.hw.toFixed(2),
               hd: +d.hd.toFixed(2), ry: d.ry },
        share: { hw: +d.hw.toFixed(2), hd: +d.hd.toFixed(2) } });
    }
// mergeInto(group) collapses the stones after measurement, so publish height and silhouette
// widths here (the discs are what the solver reads; height/bandReach is what the player judges).
    const sil = sectionWidths(o, surfaceAt(x, z));
    records.push({ prop: `scatter:rock#${placed.length - 1}`, name, x: +x.toFixed(2), z: +z.toFixed(2),
      heightM: +heightM.toFixed(2), reachM: +meas.reach.toFixed(2), bandReachM: +bandReach.toFixed(2),
      midWidthM: +sil.mid.toFixed(2), topWidthM: +sil.top.toFixed(2),
      midChords: sil.midChords, topChords: sil.topChords,
      eyeHiM: +sil.hiM.toFixed(2), eyeLoM: +sil.loM.toFixed(2),
      discRs: discs.map(d => +d.r.toFixed(2)) });
  }
  scene.add(group);
  group.userData.stones = records;
  group.userData.slumped = slumped;
// Static rocks collapse into one mesh (one submission in main + shadow pass).
  mergeInto(group);
  return solids;
}

// Near-field gravel: instanced, colour/silhouette varied, catching low sun along the dune field.
// Tiled on STONE_CELL because one island-wide InstancedMesh can't be frustum-culled; LOD switches
// to the detail-0 twin past STONE_LOD_D and culls sub-pixel cells at 132 m. Near chips keep detail 1.
const STONE_CELL = 47;
const STONE_LOD_D = 45;

export function createStones(scene, count = 8900) {
  const rand = mulberry32(0x5c0ffee);
// Chip: squash Y (~0.55) and push vertices by position-driven vnoise so both LODs carve the same stone.
  const chip = detail => {
// RETAINED RUNTIME PRIMITIVE — a cut, not a model: chip(1)/chip(0) share the position-driven jitter.
    const g = new THREE.IcosahedronGeometry(1, detail);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const k = 0.55 + vnoise(p.getX(i) * 2.7 + 5, p.getZ(i) * 2.7 + 9) * 0.9;
      p.setXYZ(i, p.getX(i) * k, p.getY(i) * k * 0.55, p.getZ(i) * k);
    }
    g.computeVertexNormals();
    return g;
  };
  const geoHi = chip(1), geoLo = chip(0);
// Smooth-shaded: flat shading on jittered chips reads as cut gems.
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0.04 });

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3();
  const e = new THREE.Euler(), col = new THREE.Color();
// Draw order and rejection unchanged, so the field is the same stones in the same places.
// Seating from the chip's own bounding box after tilt/squash: STONE_SINK (0.34) buried, not 0.67.
  geoHi.computeBoundingBox();
  const bb = geoHi.boundingBox, cornersY = [];
  for (const yy of [bb.min.y, bb.max.y]) for (const xx of [bb.min.x, bb.max.x]) for (const zz of [bb.min.z, bb.max.z])
    cornersY.push([xx, yy, zz]);
  const STONE_SINK = 0.34; // 1/3 of the stone under the sand: enough to seat it, not enough to hide it
  const seat = new THREE.Vector3();
  const placed = [];
// guard sized to the larger gradedAt rejection domain (count*24), else the field ends early.
  let guard = 0;
  while (placed.length < count && guard++ < count * 24) {
    const a = rand() * Math.PI * 2;
    const r = 5 + Math.pow(rand(), 0.6) * (SCATTER_R - 5);
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
// Gravel belongs on open dune, not engineered ground: gradedAt (height.js' scatter predicate) > 0.02
// rejects pads, roads and batters; the analytic field is used because the site plan isn't built yet.
    if (gradedAt(x, z) > 0.02) continue;
    const sc = 0.07 + Math.pow(rand(), 2.3) * 0.5;
    e.set(rand() * 6.283, rand() * 6.283, rand() * 6.283);
    q.setFromEuler(e);
    s.set(sc * (0.75 + rand() * 0.7), sc * (0.7 + rand() * 0.6), sc * (0.75 + rand() * 0.7));
// Tilt after squash: vertical extent is per-stone, so seating uses the transformed box corners.
    let yMin = 1e9, yMax = -1e9;
    for (const c of cornersY) {
      const y = seat.set(c[0] * s.x, c[1] * s.y, c[2] * s.z).applyQuaternion(q).y;
      yMin = Math.min(yMin, y); yMax = Math.max(yMax, y);
    }
    v.set(x, surfaceAt(x, z) - STONE_SINK * (yMax - yMin) - yMin, z);
    col.copy(SPECK).lerp(GRAVEL, rand()).lerp(SAND_C, rand() * 0.5);
    placed.push({ p: v.clone(), q: q.clone(), s: s.clone(), c: col.clone() });
  }

  const cells = new Map();
  for (const it of placed) {
    const key = Math.floor(it.p.x / STONE_CELL) + ':' + Math.floor(it.p.z / STONE_CELL);
    let list = cells.get(key);
    if (!list) cells.set(key, list = []);
    list.push(it);
  }

  const field = new THREE.Group();
  field.name = 'stone-field';
  field.userData.placed = placed.length;
  field.userData.tried = guard;
  const tmp = new THREE.Vector3();
  for (const list of cells.values()) {
// LOD origin at tile centre of mass so distance is to the stones, not a grid corner.
    const lod = new THREE.LOD();
    for (const it of list) lod.position.add(it.p);
    lod.position.divideScalar(list.length);
    for (const [lvl, geo] of [[0, geoHi], [1, geoLo]]) {
      const mesh = new THREE.InstancedMesh(geo, mat, list.length);
      for (let i = 0; i < list.length; i++) {
        const it = list[i];
        mesh.setMatrixAt(i, m4.compose(tmp.copy(it.p).sub(lod.position), it.q, it.s));
        mesh.setColorAt(i, it.c);
      }
      mesh.instanceMatrix.needsUpdate = true;
      mesh.computeBoundingSphere();
      lod.addLevel(mesh, lvl === 0 ? 0 : STONE_LOD_D);
    }
// Fade sub-pixel grit by cell distance culling.
    lod.addLevel(new THREE.Object3D(), 132);
    field.add(lod);
  }
  scene.add(field);
  return field;
}
