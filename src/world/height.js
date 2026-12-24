import { fbm, vnoise, ridge, mulberry32, smoothstep, lerp, clamp } from '../utils/noise.js';
import { TERRAIN, ZONES, ISLAND } from '../config.js';
import { STREETS, STREET_HW } from './plan.js';
import { badlands, frontierGrade, frontierRoute, groundIndex, onOuterGrade, railPass, stationDeck } from './outerTerrain.js';

// ─── the ground's frame of reference ───
// A dune field answers the *seasonal resultant* of the wind, not the storm you happen to be
// standing in. So the ridge train is laid square to one fixed bearing here, while the dust veil at
// the boundary leans with whatever the weather is doing that minute. Both are correct, and the gap
// between them is what makes the sand look like it has been here longer than the base has.
const WIND_A = 0.42;                                            // radians, +X toward +Z
const WIND = { x: Math.cos(WIND_A), z: Math.sin(WIND_A) };
const alongW = (x, z) => x * WIND.x + z * WIND.z;               // metres downwind
const crossW = (x, z) => x * WIND.z - z * WIND.x;               // metres across it

// fbm's output band is 0..(1 - 2^-octaves), so comparing it against a fixed threshold meant
// re-deriving that band at every call site. `nz` puts it back in 0..1.
const nz = (x, y, oct) => clamp(fbm(x, y, oct) / (1 - Math.pow(0.5, oct)), 0, 1);

// ...and `nz` is only *arithmetically* normalised. fbm's theoretical ceiling needs the lattice to be
// walked to a high cell, and every field below is sampled across a handful of cells, so the values
// actually land in roughly 0.07..0.34 however `nz` scales them. A threshold written against the
// middle of 0..1 therefore reads "off" nearly everywhere: measured over the whole island the
// dominant dune family ran at 2.5% of its own amplitude on 76% of the map, and the yardang spacing
// resolved to 16-18 m while being written as 26. `sand` re-scales one field onto its real span, so
// a threshold can be read as the fraction of the island it lets through.
//
// The band is a measurement, not a derivation — see /tmp/probe_gates.mjs. Re-measure it if the
// frequencies below ever move by an order of magnitude.
const SAND_SPAN = 0.34 - 0.07;
const sand = (x, y, oct) => clamp((nz(x, y, oct) - 0.07) / SAND_SPAN, 0, 1);

// Value noise sampled *on a circle* is periodic in the angle — the only way to give a ring-shaped
// feature an azimuth that does not snap back where it started. `ref` is the circle's ground radius
// and `arc` the wavelength in metres along it, so the result is a function of bearing alone. That
// matters: what varies along a rim is its elevation, not its cross-section, and feeding the *live*
// radius in here made the wall vary radially instead and cancel itself out.
function bearingNoise(th, ref, arc, seed) {
  const k = ref / arc;
  return vnoise(Math.cos(th) * k + seed, Math.sin(th) * k - seed * 0.7);
}
// ...centred and scaled to -1..1, mean 0, so a term written as `base + amp * bn(...)` keeps the
// base where the old flat version had it and only wanders around that.
const bn = (th, ref, arc, seed) => (bearingNoise(th, ref, arc, seed) - 0.5) * 2;

// ─── ring fields, calibrated against their own revolution ───
// `bn` is only true at the *lattice*: a ring feature whose wavelength is a real fraction of the
// rim's 817 m circumference walks a circle of radius ref/arc, and if that is under a cell the walk
// never leaves the bilinear patch it started in. It then neither centres on 0.5 nor swings 0..1, so
// `amp *` is not `amp` metres and a gate written against the middle of the band never fires.
// Measured over 1 440 bearings per field, before this existed:
//
//   breach (arc 420)  0.071 .. 0.196  → smoothstep(0.30, 0.58) sat below its own gate on 720/720
//                                      bearings, so `0.18 + 0.82 * breach` was a constant 0.18
//   tall   (arc 300)  0.117 .. 0.288  → 3.2 m of design amplitude delivered 0.55 m
//   foot   (arc 240)  0.007 .. 0.452  → 6 m of meander delivered 2.7 m, off-centre by −0.34
//
// The rampart is specified at 9.4 m and resolved to 0.98..1.31 m: on 75 % of the compass there was
// no wall at all, and the horizon from driver eye height wandered by sd 0.38° (6 px) around a mean
// of −0.91° — a shallow bowl, not a crater rim. Every azimuthal term in `rimWall` was multiplied by
// a constant, which is why four successive attempts to vary the rim all left it reading as a drum.
//
// `ringWave` therefore surveys its own revolution at load (720 bearings) and re-expresses the field
// onto the span it actually has, so amplitudes are metres and a gate is the fraction of the coastline
// it lets through. Same cure `sand` documents above, but measured by the field itself: move `arc` or
// `seed` and the calibration follows instead of rotting.
function ringWave(ref, arc, seed) {
  const k = ref / arc;
  const at = th => vnoise(Math.cos(th) * k + seed, Math.sin(th) * k - seed * 0.7);
  const N = 720, rev = [];
  for (let i = 0; i < N; i++) rev.push(at((i / N) * Math.PI * 2));
  rev.sort((a, b) => a - b);
  const mid = rev[N >> 1];
  const up = Math.max(1e-4, rev[N - 1] - mid), dn = Math.max(1e-4, mid - rev[0]);
  return th => { const d = at(th) - mid; return d >= 0 ? d / up : d / dn; };
}
// One field per thing the rim has to answer. `arc` is metres of ring the noise walks per wave, but
// the count of lobes that ends up around the island is not 817 / arc: value noise has no single
// wavelength, so a wave is ~3 lattice cells wide, and the measured waves/revolution run near 300/arc
// (66 m -> 4, 33 m -> 8, 8 m -> 27). The numbers on the right below are each one counted by sign
// change off the shipped fields, not derived — which is the whole reason for counting them.
const RIM_MASSIF = ringWave(130, 66, 3.1);     // 4 massifs and 4 saddles: the rim's own chaptering
const RIM_SCARP  = ringWave(130, 33, 8.4);     // 8 secondary peaks inside them
const RIM_SLUMP  = ringWave(130, 8, 5.7);      // 27 slumped blocks around the ring
const RIM_GATE_A = ringWave(130, 57, 11.9);    // wide mouths cut clean through the rampart
const RIM_GATE_B = ringWave(130, 38, 6.3);     // ...with ragged, non-radial edges
const RIM_TOE    = ringWave(130, 76, 2.2);     // where the wall starts, per bearing
const RIM_RUN    = ringWave(130, 49, 6.6);     // crest line meander in plan
const RIM_OUTER  = ringWave(130, 76, 7.1);     // where the far side begins
const RIM_DEEP   = ringWave(130, 76, 1.4);     // how far it falls

// ─── sand: a transverse dune ridge train ───
// Three families rather than one because one sine is a corrugation, and real crest lines fork,
// bow, pinch out and start again downwind. That needs at least a second wavelength to interfere
// with, and a third long low wave for the ridges to sit on.
//
// The wavelengths are floored by the mesh, not chosen by taste: terrain.js builds its grid at
// TERRAIN.seg over 300 m, i.e. one vertex every 1.36 m, so anything under ~15 m per wavelength
// arrives as a blur with a hard edge on the wrong side of each vertex.
const DUNES = [
  { lam: 34, amp: 1.60, ws: 0.0085, as: 0.0104, seed: 41.3 },   // the dominant ridge
  { lam: 21, amp: 0.75, ws: 0.0125, as: 0.0155, seed: 12.8 },   // short, forks between them
  { lam: 60, amp: 0.90, ws: 0.0052, as: 0.0071, seed: 63.5 },   // the sand wave under them
];
// Fraction of the wavelength owned by the stoss slope; the lee side gets what is left. Calibrated
// against the mesh: at 0.72 the dominant ridge avalanched over 9.5 m for 1.35 m of drop, i.e. a
// 8°lee slope, which is a bump with a direction rather than a dune. 0.80 puts the slip faces at
// 12-15° at full swell — still gentler than the 32° of angle of repose, but a 1.4 m vertex lattice
// cannot hold a steeper facet than this without rounding it back into the bump it was meant to be.
const TC = 0.80;
// Integral of the profile below over one wavelength: stoss ∫(t/TC)^0.8 = TC/1.8, lee = (1−TC)/2.
// The train is subtracted back to zero mean with it, so a dune field mounds the ground where it is
// thick and does not lift the whole island a metre on the strength of a shape function.
const DUNE_MEAN = (TC / 1.8 + (1 - TC) / 2) * DUNES.reduce((s, F) => s + F.amp, 0);
function duneTrain(u, v, F) {
  // Crest lines bow by up to half a wavelength along strike. Written against `nz` this was a
  // constant phase shift instead of a wander, which is half of why the train looked machine-laid.
  const wander = (sand(v * F.ws + F.seed, 3.1, 2) - 0.5) * F.lam;
  const lam = F.lam * (1.02 + 0.22 * (sand(v * 0.0092 + F.seed * 1.7, 8.9, 2) - 0.5) * 2);
  const p = (u + wander) / lam;
  const t = p - Math.floor(p);
  // Sand creeps up a long, gently convex stoss slope, piles to a crest it can no longer hold, then
  // avalanches down a *planar* slip face. The straight facet is the whole read: it is the difference
  // between a dune and a bump, and the mesh's own vertex normals are what shade it.
  const shape = t < TC ? Math.pow(t / TC, 0.8) : 1 - (t - TC) / (1 - TC);
  // ...and the ridge is only there where sand was fed: open over the middle six-tenths of the
  // field, pinching out along strike where the supply runs short.
  return shape * smoothstep(0.08, 0.60, sand(v * F.as + F.seed * 2.3, 9.1, 2));
}

// ─── bedrock the sand has been blown off of ───
// Yardangs are ridges scoured *along* the wind, which is the one thing a dune field and a yardang
// field never agree on: the same air builds cross-wind crests where there is sand to build with and
// carves down-wind grooves where there is not. So both read off one cover survey and trade off.
//
// 26 m spacing, not the 13.5 m this started at: the tighter grooves were the steepest thing on the
// whole island inside the drive band — they stacked onto the rim of the (24,-106) crater and put one
// cell over the 0.70 slope gate, and their narrowest modulation sat under the mesh floor above. The
// measured open-desert relief is unchanged by the widening (1.04 m vs 1.09 m), so the cost was only
// ever the hazard, and real yardangs are tens of metres apart anyway.
//
// That widening did not take effect until `sand` existed: `nz` there resolved to 0.62..0.70 of the
// nominal spacing, so the grooves were actually 16-18 m apart and read as corduroy across the whole
// deflation plain. Two more things it needs, both of the same kind — the spacing must vary along
// strike or the pattern is a comb, and the ridges must snake, because a scour line that is straight
// for 200 m is drawn, not eroded.
function yardangs(u, v) {
  const lam = 26 * (0.86 + 0.28 * (sand(u * 0.0061 + 7.7, 2.2, 2) - 0.5) * 2);
  const p = (v + (sand(u * 0.0105 + 2.6, 5.3, 2) - 0.5) * lam * 1.7) / lam;
  const t = p - Math.floor(p);
  const ridgeShape = 1 - Math.pow(Math.abs(2 * t - 1), 1.7);    // flat crowns, scoured floors
  // Bedrock is exposed only where the winnowing found a weak seam; elsewhere the plain is buried
  // and the ridges die out. Mean of ridgeShape over a period is 1 - 1/2.7 = 0.63, so 0.63 times the
  // mean amplitude is subtracted to keep the field from lowering the whole plain by a third of a
  // metre on the strength of its own shape function.
  const amp = 0.12 + 0.88 * sand(u * 0.0108 + 4.4, 6.1, 2);
  return ridgeShape * amp - 0.63 * (0.12 + 0.44);
}

// How much of a point the drift cover still owns: 1 is sand to the horizon, 0 is deflation plain
// scoured down to bedrock. Slow, tens-of-metres fields — sand sheets do not change their mind.
// 0.57..0.80 of the measured span gives ~58% sand, ~31% pinch-out. Those bounds are the old
// 0.224..0.285 of `nz` restated in `sand` units, so the balance is unchanged; only the fields that
// were still reading against the theoretical middle have moved.
const sandCover = (x, z) => smoothstep(0.57, 0.80, sand(x * 0.013 + 13.7, z * 0.013 + 29.4, 3));

// ─── shallow craters, outside the playfield, for the silhouette ───
const crater = (x, z, r, depth, seed = 1) => ({ x, z, r, depth: Math.min(depth, r * 0.12), seed });
export const craters = [
  crater(96, 74, 26, 3.2, 2.7),
  crater(-102, -86, 30, 3.6, 8.1),
  crater(24, -106, 22, 2.6, 13.4),
  crater(-72, 98, 24, 3.0, 5.9),
  crater(-18, 128, 17, 2.0, 17.2),
  crater(126, 22, 20, 2.4, 21.8),
];
function craterProfile(dx, dz, c) {
  const th = Math.atan2(dz, dx);
  // No impact bowl is round at this scale, and a perfect circle is the read that gives away a
  // lathe. The rim wanders ±13%, and where the shock loosed a slump block the crest drops out.
  const r = c.r * (1 + 0.13 * bn(th, c.r, 22, c.seed));
  const q = Math.hypot(dx, dz) / r;
  if (q > 2.0) return 0;
  const crest = 1.0 + 0.45 * bn(th, c.r, 15, c.seed + 1.3);
  if (q > 1) {
    const t = (q - 1) / 1.0;
    // ejecta blanket: the rim crest, then a lobe of thrown-out material thinning away downwind
    return c.depth * crest * Math.sin(Math.PI * Math.min(t / 0.9, 1)) * (1 - t * 0.35)
      + c.depth * 0.22 * Math.exp(-(q - 1) * 2.4) * (0.5 + 0.5 * bn(th, c.r, 26, c.seed + 4.1));
  }
  return -c.depth * (1 - q * q) * (1 - q * 0.15);
}

// ─── drainage on the rampart ───
// Every term the rim had until now was azimuthal: massifs, peaks, slump blocks, mouths. Those vary
// the *silhouette* while the section stays the one smoothstep, so from anywhere inside the island the
// flank is one colour at one incidence, and a wall whose slope never changes reads as poured concrete
// however much its skyline wanders. Channels are the term that varies the flank *radially*, and they
// are what a rampart actually does: runoff concentrates, incises the scarp, and drops what it strips
// as a fan at the mouth. Measured over 1 440 bearings against the same section with the cuts removed:
// 34 % of the ring is cut deeper than 0.5 m, 17 channels are still open where the crest passes, 5 of
// them as runs of 16..25 m of strike carrying up to 12.49 m of relief (the other 12 are 0..3 m slivers
// where a braid's head just pokes through the top of the wall), and at the deepest of them the mesh's
// own 1.364 m lattice holds the cut to within 0.13 m of what the field specifies.
//
// A channel is a thing with an index, so it is addressed by an index rather than by a noise field
// asked to invent a wavelength — `ringWave`'s header is what that costs. Widths are fractions of the
// spacing between channels, which at the crest is 2πr/N: 117 m for seven masters, so a half-width of
// 0.10 is a 23 m mouth and 0.17 is a 40 m one. The count around the ring is then exactly `N`, and
// the plan is hierarchic by construction — 7 masters that take the crest, 19 braids that take the
// flank — rather than one wavelength doing both jobs.
//
// `ihash` is the only per-index randomness needed; sin-multiply-fract is good enough to give 26
// things distinct characters and it has no state.
const ihash = n => { const s = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); };

// Metres of elevation change (negative = incision) from the channel that owns this bearing.
//
// The plan-form numbers obey one invariant: |jitter| + |lean| + (hw + flare) = 0.12 + 0.10 + 0.17 of
// a spacing, so a channel's influence never reaches the midpoint between indices. `Math.round` is
// then free to pick the only channel that has a vote at a bearing — its neighbour's influence cannot
// overlap the boundary where the choice flips, which is what keeps the field continuous between
// channels and across the ring seam, where index 0 and index N are the same channel and are hashed
// by `k mod N`. Break the invariant and the seam becomes a hard step in a scarp face; the probe
// measures the largest bearing-to-bearing jump rather than trusting that arithmetic.
function channel(th, s, rise, C) {
  const p = (th + Math.PI) / (Math.PI * 2) * C.N;
  const k = ((Math.round(p) % C.N) + C.N) % C.N;
  const h = k * 2.31 + C.seed;
  // Centres sit off the lattice, and lean as they climb. A perfectly radial channel is the spoke of
  // a wheel, and 26 spokes is the first thing that would read as drawn rather than eroded.
  const c = Math.round(p) + (ihash(h) - 0.5) * 0.24 + (ihash(h * 1.7) - 0.5) * 0.20 * (1 - s);
  const d = Math.abs(p - c) / (C.hw + C.flare * (1 - s));
  if (d >= 1) return 0;
  // Rounded-V plan: `d^1.6` keeps a flat thalweg and steep banks, which is the cross-section wash
  // leaves. A cosine bell makes every channel the same gentle trough, and gentle troughs at 68 m are
  // the flat nothing this is here to remove.
  const shape = 1 - Math.pow(d, 1.6);
  // The cut closes out downslope, so a channel's lowest metres are never at the toe — the first cut
  // anywhere on the ring is at r = 114.70, past where a rover's nose can reach. `head` is
  // per-channel: a braid that runs out of steepness before the crest is left hanging, scars the
  // flank, and leaves the skyline alone, which is why 19 braids do not drill 19 holes in the rim.
  const head = C.head + 0.28 * ihash(k * 7.13 + C.seed * 2.11);
  const cut = smoothstep(0.16, 0.38, s) * (1 - smoothstep(head, head + 0.30, s));
  // ...and what it strips is dumped as a low lobe where the channel loses its slope, just above the
  // toe and well inside the incision's own footprint.
  const fan = 0.18 * smoothstep(0.19, 0.26, s) * (1 - smoothstep(0.34, 0.52, s));
  return rise * C.depth * (fan - cut) * shape;
}
const RIM_MASTER = { N: 7, seed: 4.7, depth: 0.62, hw: 0.100, flare: 0.070, head: 1.35 };
const RIM_BRAID = { N: 19, seed: 9.2, depth: 0.30, hw: 0.055, flare: 0.045, head: 0.62 };

// ─── the crater rim that encloses the island ───
// This used to be `smoothstep(radius, rim, r) * 8.5`: one number, a function of radius alone. Both
// of those are why the horizon read as a drum — a wall of constant height on a constant radius has
// a perfectly straight top edge, and a straight horizontal line at the end of a natural landscape
// is level design, not a planet. Real impact ramps are variable in elevation, breached where wash
// cut through them, and scarred on the inside by slump blocks. All four are azimuthal, so all four
// live here, and none of them cost a vertex.
//
// The four are now actually alive (`ringWave`), which changes what this reads as. Measured over 1 440
// bearings, taking the wall as the crest height above the lowest ground between r = 100 and 108 on the
// same bearing: 82 % of the ring stands over 3 m, the wall runs 0..17.2 m with a 10.0 m median,
// chaptered by 4 massifs carrying 8 secondary peaks and 27 slump blocks each, broken by 5 mouths, and
// topping out anywhere between 108 and 137.5 m instead of at one radius.
//
// That median used to be 5.0 m, which is the number this section exists to argue about: a 236 m bowl
// ringed by a 5 m sill is a tide line, not a rampart, and the raised rim of a simple crater of this
// diameter is ~0.06 D ≈ 14 m. The scale came from measuring what a taller one costs instead of
// guessing it, and measured, it costs nothing the rover can feel. Of the 48 000 samples taken at
// r ≤ 110 every single one moves by exactly 0.000 m; the slope histogram over r 96..110 is bin-for-bin
// identical to the shipped one, right down to its steepest 0.8 m chord being the same 33.1 degrees at
// the same place (bearing 131°, r = 110); and the one band a nose can reach, 110..112.4, moves by at
// most 0.117 m. Continuity is unchanged in kind rather than in number — the largest step between
// bearings 0.05° apart on the flank (7 200 samples at r = 124) goes 0.396 -> 0.433 m, which is still
// the slump's own relief and not a new seam — and the cost is flat: six alternating rounds of 400 k
// `heightAt` samples time at an 860 ms median both before and after, inside an 827..894 ms run-to-run
// spread. What the metres buy is the horizon, which is the only place any of
// this is ever seen: bearings standing over 9 m go 6 % -> 59 %, and the median crest subtends 301 px
// of a 1 080 px frame from r = 100 instead of 163.
function rimWall(th, r) {
  // Section the rim itself: a long chaptering into massifs, a shorter peak line inside each, and the
  // slump detail on top of those. Sum of the amplitudes is the maximum excursion off the base, and the
  // ratio between them is the skyline's own character, so the whole section is scaled as one number
  // rather than by re-guessing each term: 1.9x on the section that measured a 5.0 m median wall.
  const tall = 12.2 + 4.65 * RIM_MASSIF(th) + 2.47 * RIM_SCARP(th) + 0.95 * RIM_SLUMP(th);
  // Gaps where the sand has cut clean through the rampart. Without them the wall is unbroken
  // whatever else it does, and an unbroken wall is the thing being fixed. A mouth opens only where
  // *both* surveys are low: thresholding one field alone makes every gap as wide as half that
  // field's own wavelength, and the first version of this — one weighted gate, bounds read off the
  // sum's own percentiles — left 45..120 degrees, a quarter of the compass, with no rampart at all.
  // OR'ing two "stands" puts the wall back wherever either survey has it, so what stays open is an
  // intersection: 20 % of the ring left open as five mouths, 4..25.8 degrees across, longest 25.8, and
  // no 15-degree sector of the compass is bare.
  const breach = Math.max(smoothstep(-0.35, -0.05, RIM_GATE_A(th)), smoothstep(-0.20, 0.10, RIM_GATE_B(th)));
  // Where the wall starts, per bearing. The toe is held at 110 m because that is where the drive
  // line is: a barrier disc stops a body centre at 110.4, so the first metres of the smoothstep —
  // the part with no slope in it — is all the rover ever stands on, and the scarp lives outside the
  // map edge it can never reach.
  const foot = ISLAND.radius - 5.5 + 2.5 * RIM_TOE(th);        // 110 .. 115
  const rise = Math.max(1.2, tall) * (0.13 + 0.87 * breach);
  // ...and where its crest runs. The run is written *against the height* because that is the one
  // thing that keeps the flank honest: the slope of the rising face is the wall divided by this, so a
  // constant run would leave the low spurs gentle and the massifs near-vertical.
  //
  // Measured on the section as it now stands, over 1 440 bearings: the face's own secant runs 29.5
  // degrees at the median and 39.9 at p95, and its steepest metre-long chord — which is the shortest
  // one the mesh can even draw, at 1.364 m — runs 51 degrees at the median, 65 at p95, 69.5 at worst.
  // Steep, and survivable, because the face is not holding a pile: `rawHeight` cuts the rampart out of
  // the weathered highland, so these are scarps left in bedrock, and the ~32 degrees that bounds a
  // drift is a limit on talus, not on a cliff the sand was winnowed off of. The material agrees —
  // `terrain.js` paints bare basalt above a 24..36 degree facet slope, which is the same claim in a
  // shader, and at this section the band that *is* the climbing face (r 120..128) puts 41 % and 40 %
  // of its 0.8 m samples above 36 degrees where the shipped section put 9 % and 9 %.
  //
  // The ceiling below is the interesting part, because it is neither a slope limit nor the mesh. It is
  // `ISLAND.rim + 2 - foot`, which caps crestR at 134 m on every bearing no matter how tall the wall
  // gets, so height past that point buys slope rather than ground. That is why the section could
  // double without disturbing the horizon the mesh is drawn to: the bench's outer lip still runs out to
  // 138.5 m and the profile still stops changing by 148.0 m — 2.0 m inside the 300 m square's
  // half-width — at every scale measured from 1.25x to 2.3x.
  const run = Math.min(14 + 0.8 * rise * (0.85 + 0.3 * RIM_RUN(th)), ISLAND.rim + 2 - foot);
  const crestR = foot + run;
  let s = smoothstep(foot, crestR, r);
  // Slump scars on the inner flank: five shallow terraces between the desert floor and the crest,
  // which is where a wall this tall has actually failed. Only mid-climb — a smooth foot and a sharp
  // crest are both things real rims keep.
  s += s * 0.075 * Math.sin(s * Math.PI * 5.0) * smoothstep(0.04, 0.30, s) * (1 - smoothstep(0.62, 0.98, s));
  // Wash, both trains. The gate is the flank fraction, not the radius, because that is what makes the
  // cheapest short-circuit also the provably safe one: every term in `channel` is written against `s`,
  // all of them are zero below s = 0.16, and the taller section pushes the s = 0.16 contour outward
  // with everything else, so nothing at all is cut until r = 114.70. Measured over 720 bearings at
  // 0.05 m steps, the channel term is exactly 0.00000 m for every sample out to r = 112.4 — the
  // furthest a rover's nose reaches past the barrier disc at 110.4 — and the ~85 % of samples taken
  // inland pay one comparison.
  let wash = 0;
  if (s > 0.155) {
    wash = channel(th, s, rise, RIM_MASTER) + channel(th, s, rise, RIM_BRAID);
  }
  // ...and the far side is not a floor, it is the next formation down.
  const voidR = crestR + 3 + 2.5 * RIM_OUTER(th);
  const drop = smoothstep(voidR, voidR + 10, r) * (27 + 7 * RIM_DEEP(th));
  return rise * s + wash - drop;
}

// Stylised island: a toy-plateau of dunes ringed by a raised crater rim that drops into the haze —
// the whole world reads as one hand-placed diorama.
function rawHeight(x, z) {
  const r = Math.hypot(x, z);
  if (r >= 128) {
    const terrain = badlands(x,z,r);
    return r < 238 ? terrain : terrain + rimWall(Math.atan2(z,x),r)*railPass(x,z);
  }
  const calm = 1 - smoothstep(118 * .70, 118, r);   // flatten toward the middle
  // The basement swell under everything: not a dune, the weathered highland the sand sheet rests
  // on and the rampart is cut from. It stays at 1.0 m of amplitude across the playfield and only
  // grows outside it, because measured against the wheel it is the worst relief in the world here —
  // pinning the dune train to zero and sweeping the bands still gave 34° slopes at r≈103 from this
  // term alone, and 3.4 m of extra amplitude at the boundary is free: that ground is behind the
  // veil. Landform the player can drive on is shaped by the dunes; the rim is shaped by this.
  let h = (fbm(x * 0.014 + 3, z * 0.014 + 9, 3) - 0.5) * (1.0 + 2.6 * (1 - calm));
  h += (vnoise(x * 0.07, z * 0.07) - 0.5) * 0.35;

  // Drift thickens toward the sand source, which is the boundary: the ridges the rover can put
  // itself between inside the playfield become the ones it cannot climb at the edge of the map.
  // It also puts the relief where the eye actually looks — a ridge line crossing 40 m of desert
  // at the horizon carries the silhouette, the same ridge 12 m in front of the camera is a bump
  // the wheel drives over without comment.
  const u = alongW(x, z), v = crossW(x, z);
  const swell = 0.55 + 0.45 * smoothstep(40, 96, r) + .38 * smoothstep(103, 124, r);
  const cover = sandCover(x, z);
  let dunes = 0;
  for (const F of DUNES) dunes += duneTrain(u, v, F) * F.amp;
  h += (dunes - DUNE_MEAN) * cover * swell;
  h += yardangs(u, v) * (1 - cover) * swell * 1.15;

  for (const c of craters) {
    const depth = craterProfile(x - c.x, z - c.z, c);
    // Loosen the slope of the old impact pit beyond the cryogenic farm.
    h += c === craters[0] ? depth*(1-.37*smoothstep(96,107,r)) : depth;
  }
  return r <= 103 ? h : lerp(h, badlands(x,z,r), smoothstep(103,128,r));
}

// ---- flattened pads & roads ----
// `BATTER` is the one cut-and-fill rule the whole island shares: a change of level has to be
// spread over three times its height, which is the slope a rover climbs without unlocking a wheel.
// It is declared here rather than down with the footings because the district pads need it too.
const LOT_PAD = 1.2;         // metres of deck beyond the wall line
const BATTER = 3;            // 1 vertical : 3 horizontal — the angle a rover climbs without shifting
const pads = [];
for (const zn of Object.values(ZONES)) {
  if (zn.padHeight !== undefined) pads.push({ x: zn.pos[0], z: zn.pos[1], r: zn.radius, h: zn.padHeight });
}
// How far each district's cut actually has to be batted back into the desert, measured against the
// ground line just outside its own rim.
//
// This used to be a literal: `gradePad` ran to `r + 20` for every pad on the island. Nine pads of
// padHeight 0.4..0.6 m therefore each wore a collar two to three times longer than their own fill
// requires — a 0.6 m drop is 1.8 m of batter at 1:3, not 20 — and because those collars overlap,
// *every* point inside r<40 sat at a grade weight above 0.5. The blend is a lerp onto the pad level,
// so flattening the whole drive band that way is what put the dunes under the rover's wheels, not
// the dune field failing to generate. Measured through the live `heightAt` on one seeded 6 000-point
// set, with all 22 lots claimed: pad-top relief inside r<40 went 0.76 -> 0.90 m and the outer band
// r40-90 went 2.58 -> 2.97 m, and peak slope stayed under the 30 degree gate (28.8 deg at (9,-91),
// which is crater flank, not earthworks).
//
// The width is the *worst* bearing, not the average, because gradePad is radial and one pad cannot
// have nine different edges without becoming the per-bearing rim code. Samples start at the rim and
// are clipped to r < 0.82 * ISLAND.radius: the launch pad sits 85 m out, so an unfiltered ring walks
// off the edge of the world and reads the rim wall's 29 m drop into the void as a neighbour to blend
// with — that is how this measurement first came back asking for 89 m of batter on a 0.6 m pad.
//
// Narrowing the collar is what exposed a second, worse bug, and `gradePad`'s inner stop is the fix,
// so the two have to be reasoned about together. `grade()` cuts a building footing to the highest
// *natural* ground under its own deck, sampled through `baseHeightAt`. While the pad ramp started at
// 0.62r, a district's outer annulus was only ~0.69 level, so 31 % of a dune crest still came through
// underfoot at the plaza edge; a footing out there inherited that crest as its slab level. Measured:
// a habitat-district rim lot came in at 1.53 m on a plaza whose datum is 0.5, i.e. a 1.03 m plinth
// stacked on top of a paved square, and because `baseHeightAt` picks its target level by argmax over
// the fields, the crossover with the neighbouring pad turned that into a 41 deg face at (-42,67)
// where the old fat collar had kept it to 18 deg. Holding the pad dead level to its own rim makes
// every footing read the datum it actually sits in — lot levels came back to 0.4..0.8, all inside
// the padHeight range — and the same point is now 14 deg. It also puts the painted plate and the
// cut ground in the same place: `deckPad` lays plate from 0.78r, and plate over uncut sand was the
// whole complaint in the first place.
const PAD_RING = 30;                       // metres beyond the rim to look for the ground line
for (const p of pads) {
  let mx = -Infinity, mn = Infinity;
  for (let th = 0; th < Math.PI * 2; th += 0.05) {
    const ct = Math.cos(th), st = Math.sin(th);
    for (let d = p.r; d <= p.r + PAD_RING; d += 3) {
      const x = p.x + ct * d, z = p.z + st * d;
      if (Math.hypot(x, z) > 118 * 0.82) continue;
      const n = rawHeight(x, z);
      if (n > mx) mx = n;
      if (n < mn) mn = n;
    }
  }
  p.batter = clamp(Math.max(mx - p.h, p.h - mn) * BATTER + LOT_PAD, 5, 16);
}
// The carriageway the rover actually rolls on: the street grid from the site plan, flattened to the
// same engineered level as the pads. It used to be five spokes from the hub to each district, which
// is why every district ended up with its buildings arranged radially around a centre they shared
// with the plaza — a spoke layout gives you no intersections, no frontage and no block to sit a
// building on.
const roads = STREETS.map(s => [s.a, s.b, STREET_HW]);
function distToSeg(px, pz, a, b) {
  const ax = a[0], az = a[1], bx = b[0], bz = b[1];
  const dx = bx - ax, dz = bz - az;
  const t = clamp(((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz), 0, 1);
  return Math.hypot(px - (ax + dx * t), pz - (az + dz * t));
}

// ---- per-building cut & fill: the graded footings ----
// A pad circle flattens the ground around a district's centre; it has no idea where the buildings
// are. `heightAt` only guarantees flat ground inside r*0.62 of the zone centre, so a hull placed
// outside that core — the habitat's second dome sits 19.4 m out on a 22 m pad — stands on the dune
// blend, and seating its *centre* on that sample leaves the upslope rim in the air. props.js used
// to paper over it two ways: `rimY()` lifted a wide deck to the highest ground under its own
// footprint (which makes the whole thing float), or a hand-tuned `dy` pushed it back into the sand.
// Neither is ground engineering, and both are why the user saw 一个椭圆的房子浮空.
//
// A real site is graded lot by lot: the earthworks for one building are a rectangle around its own
// footprint, cut to the highest natural ground inside it so nothing pokes through the deck, and
// battered back to the surface at 1:3 so there is no step for a wheel to climb. `LOT_PAD` oversails
// the slab past the wall line, because a footing is always larger than what stands on it.
//
// The level is sampled from `baseHeightAt` — dunes, district pads and carriageways, but never other
// footings — so a lot's grade cannot depend on which lot was claimed first. Each claim is then a
// pure function of the site plan, and no convergence pass is needed.
//
// Lots are claimed while props are placed, i.e. after the terrain mesh exists, so `heightAt` is the
// analytic truth and the mesh is rebuilt from it once the plan is complete (terrain `regrade()`).
const lots = [];
const SKIRT_MIN = 5, SKIRT_MAX = 16, SAMPLE = 2, SAMPLE_MAX = 22;

// signed distance to the lot's rectangle, in metres, negative inside the deck
function sdLot(l, x, z) {
  const dx = x - l.x, dz = z - l.z;
  const u = Math.abs(dx * l.cos - dz * l.sin) - l.hw;
  const v = Math.abs(dx * l.sin + dz * l.cos) - l.hd;
  return Math.hypot(Math.max(u, 0), Math.max(v, 0)) + Math.min(Math.max(u, v), 0);
}

export function lotAt(x, z) {
  let best = null, sd = Infinity;
  for (const l of lots) {
    const d = sdLot(l, x, z);
    if (d < sd) { sd = d; best = l; }
  }
  return best ? { id: best.id, h: +best.h.toFixed(2), sd: +sd.toFixed(2), skirt: +best.skirt.toFixed(1),
    w: +(best.hw * 2).toFixed(1), d: +(best.hd * 2).toFixed(1), rot: best.ry } : null;
}

// Cut to the highest natural ground *under the deck*, so nothing pokes through the slab, and read
// how far the surrounding surface falls away to size the batter. Sampled on a 2 m lattice over the
// deck plus its longest possible skirt — finer than the terrain mesh's 1.36 m vertices, far coarser
// than the noise that shapes the dunes.
function grade(l) {
  const r = Math.hypot(l.hw, l.hd) + SKIRT_MAX;
  const n = Math.min(SAMPLE_MAX, Math.max(2, Math.ceil((2 * r) / SAMPLE)));
  let top = -Infinity, low = Infinity;
  for (let i = 0; i <= n; i++) {
    for (let j = 0; j <= n; j++) {
      const u = -r + (2 * r * i) / n, v = -r + (2 * r * j) / n;
      const h = baseHeightAt(l.x + u * l.cos + v * l.sin, l.z - u * l.sin + v * l.cos);
      // Only the ground the deck actually covers has to be beaten by the cut: raising the platform
      // to a crest 16 m outside its own edge would stack fill where there is nothing to support.
      if (Math.abs(u) <= l.hw && Math.abs(v) <= l.hd && h > top) top = h;
      if (h < low) low = h;
    }
  }
  l.h = top;
  const drop = top - low;
  // A 1.2 m shave on a flat lot stays a tidy shoulder; a 4 m cut into a dune flank gets a long
  // slope instead of a cliff.
  l.skirt = clamp(drop * BATTER + LOT_PAD, SKIRT_MIN, SKIRT_MAX);
}

// Four corners of a footprint in world space. The rotation props.js applies is `ry` about +Y,
// which sends a model's local (u,v) to world (u·cos + v·sin, −u·sin + v·cos) — the same algebra
// plan.js `discLayout` uses for its collision discs, so a lot and the collider that guards it
// always turn together.
const corners = (x, z, w, d, ry) => {
  const c = Math.cos(ry), s = Math.sin(ry), hw = w / 2, hd = d / 2;
  return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [
    x + a * hw * c + b * hd * s, z - a * hw * s + b * hd * c]);
};

// `id` is the collision group: modules bolted into one pressure vessel are one structure, so they
// get one footing. Two hulls on two footings would leave a fold in the ground exactly where their
// shared corridor meets a wall. The merged rect is the AABB of every member's corners, taken in the
// frame of the first member — which is the frame the cluster was laid out in anyway.
export function claimLot({ id, x, z, w, d, ry = 0, move = false }) {
  const member = corners(x, z, w, d, ry);
  let l = lots.find(o => o.id === id);
  if (l) {
    if (move) {
      // An asset re-sited after its footing was cut: the slab follows it, so the rect it used to
      // occupy is let go rather than unioned in — otherwise a moved pad drags a phantom deck.
      l.parts = [member]; l.cos = Math.cos(ry); l.sin = Math.sin(ry); l.ry = ry; l.x = x; l.z = z;
    } else {
      l.parts.push(member);
    }
  } else {
    l = { id, x, z, cos: Math.cos(ry), sin: Math.sin(ry), ry, hw: 0, hd: 0, h: 0, skirt: SKIRT_MIN, parts: [member] };
    lots.push(l);
  }
  let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
  for (const quad of l.parts) {
    for (const [px, pz] of quad) {
      const dx = px - l.x, dz = pz - l.z;
      const u = dx * l.cos - dz * l.sin, v = dx * l.sin + dz * l.cos;
      u0 = Math.min(u0, u); u1 = Math.max(u1, u);
      v0 = Math.min(v0, v); v1 = Math.max(v1, v);
    }
  }
  const cu = (u0 + u1) / 2, cv = (v0 + v1) / 2;      // the deck's centre, in the cluster's own frame
  l.x += cu * l.cos + cv * l.sin;
  l.z += -cu * l.sin + cv * l.cos;
  l.hw = (u1 - u0) / 2 + LOT_PAD;
  l.hd = (v1 - v0) / 2 + LOT_PAD;
  grade(l);
  l.limit = Math.hypot(l.hw,l.hd)+l.skirt;
  return l.h;
}

export const listLots = () => lots;

// The registry is the site plan, not a history: props.js rebuilds the whole base when the quality
// tier changes, and a footing left over from the previous pass would keep its cut in the ground.
export function resetLots() { lots.length = 0; }

// The terrain shader has to know exactly where the ground stops being sand and becomes a
// compacted deck — the dune ripples must not run across a landing pad. Mirror of the flattening
// above, deduplicated because several ZONES entries alias the same site.
export function paveGeometry() {
  const seen = new Set(), out = [];
  for (const p of pads) {
    const key = `${Math.round(p.x)},${Math.round(p.z)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push([p.x, p.z, p.r]);
  }
  return {
    pads: out,
    roads: roads.map(([a, b, hw]) => [a[0], a[1], b[0], b[1], hw]),
  };
}

// How much of a graded building deck is under a point, 0..1. Mirrors the lot term of `pavedAt`, and
// sampled per terrain *vertex* rather than in the shader: with dozens of lots a rect-SDF loop would
// run 48 000 times a frame on an iGPU, while the mesh's own 1.36 m lattice is already far finer
// than any batter. It also makes the paving edge land exactly where the ground stops being flat.
export function deckAt(x, z) {
  if (x*x+z*z>140*140) return stationDeck(x,z);
  let w = 0;
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = deckLot(l, sdLot(l, x, z));
    if (k > w) w = k;
  }
  return w;
}

// ─── deck vs grade: two different questions about the same site plan ───
// *Deck* is "is there sintered plate underfoot" — a plaza paved to its rim, a carriageway to its
// shoulder, a footing to its slab line. *Grade* is "has the earth been cut or filled to an engineered
// level", which has to run further out because the cut has to be batted back to the desert at a slope
// a wheel can climb. They are not the same extent, and the terrain shader used to read the grade
// falloff for both — so every district wore a collar of concrete plate as wide as its earthworks and
// every street a paved band 2.6× its carriageway width. Measured against the live fields: 100% of the
// island inside r<40 and 92% inside r<75 carried a deck weight above 0.5, and the "Martian desert"
// the rover drives across was a flat jointed slab with dunes in the remaining 5%.
//
// `terrain.js` rsbDeckPad/rsbDeckRoad are the same two bands written in GLSL; change one, change the
// other, or the vertex tint and the painted plate separate at the deck edge.
const deckPad = (p, d) => 1 - smoothstep(p.r * 0.78, p.r * 1.06, d);
const deckRoad = (hw, d) => 1 - smoothstep(hw * 0.90, hw * 1.14, d);
const deckLot = (l, s) => 1 - smoothstep(0, l.skirt * 0.72, s);
// Level to the rim, then batted back: a district plaza that is only ~0.69 level inside its own edge
// leaks dune crest into `grade()`'s footing cut. See the PAD_RING block above.
const gradePad = (p, d) => 1 - smoothstep(p.r, p.r + p.batter, d);
const gradeRoad = (hw, d) => 1 - smoothstep(hw * 0.8, hw * 2.6, d);
const gradeLot = (l, s) => 1 - smoothstep(0, l.skirt, s);

// Natural ground as the site plan intends it: dunes, district pads, carriageways — and deliberately
// *not* the graded lots, so a footing's cut level is independent of every other footing.
function baseHeightAt(x, z) {
  const h = rawHeight(x,z);
  if (x*x+z*z > 140*140) return onOuterGrade(h,x,z);
  let w = 0, th = 0;
  for (const p of pads) {
    const k = gradePad(p, Math.hypot(x - p.x, z - p.z));
    if (k > w) { w = k; th = p.h; }
  }
  for (const [a, b, hw] of roads) {
    const k = gradeRoad(hw, distToSeg(x, z, a, b));
    if (k > w) { w = k; th = 0.55; }
  }
  const base = lerp(h, th, w);
  return x*x+z*z>90*90 ? onOuterGrade(base,x,z) : base;
}

export function heightAt(x, z) {
  const h = baseHeightAt(x, z);
  if (x*x+z*z > 140*140) return h;
  let w = 0, th = h;
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    // Inside the deck the weight is exactly 1, so the platform is level to the millimetre — which
    // is what lets a hull be seated on `claimLot`'s return value and touch the ground on every rim.
    const k = gradeLot(l, sdLot(l, x, z));
    if (k > w) { w = k; th = l.h; }
  }
  return w > 0 ? lerp(h, th, w) : h;
}

// 0..1 — how much sintered plate is under a point: district aprons and building decks. Used for the
// ground tint, and mirrored in the shader for the painted joints, centreline and hazard chevrons.
//
// Streets are deliberately *not* in here. They were, and it cost the island its desert: four
// carriageways at half-width 6 are 8 640 m² of the playfield's 29 560 m², which made the roads the
// single largest source of plate — more than all nine district pads together (measured 2026-09-22
// over 20 000 uniform points inside r < 0.82·118: pads alone 21.3 %, roads alone 27.9 %, lots alone
// 3.0 %, both 9.9 %, nothing 37.9 %). A 2.6 m saw-joint lattice run down 180 m of every avenue is
// why the rover never crossed a grain of sand. `roadAt` owns that band now, and terrain.js shades it
// as compacted, wheel-rutted regolith instead of a concrete slab.
export function pavedAt(x, z) {
  if (x*x+z*z > 140*140) return stationDeck(x,z);
  let w = 0;
  for (const p of pads) {
    const k = deckPad(p, Math.hypot(x - p.x, z - p.z));
    if (k > w) w = k;
  }
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = deckLot(l, sdLot(l, x, z));
    if (k > w) w = k;
  }
  return w;
}

// 0..1 — how much graded carriageway is under a point. Same footprint the deck used to have, so
// this is a re-treatment of the surface, not a re-drawing of the map.
export function roadAt(x,z) {
  if (Math.max(Math.abs(x),Math.abs(z))>=90) return frontierRoute(x,z);
  let w = 0;
  for (const [a, b, hw] of roads) {
    const k = deckRoad(hw, distToSeg(x, z, a, b));
    if (k > w) w = k;
  }
  return w;
}

// 0..1 — how much of the point has been cut or filled to an engineered level, which reaches further
// out than the deck because of the batter. Scattering must answer *this* one: a loose boulder is
// fine on open sand and absurd halfway down a compacted shoulder, and the two extents are different.
export function gradedAt(x,z) {
  if (x*x+z*z > 140*140) return frontierGrade(x,z);
  let w = frontierGrade(x,z);
  for (const p of pads) {
    const k = gradePad(p, Math.hypot(x - p.x, z - p.z));
    if (k > w) w = k;
  }
  for (const [a, b, hw] of roads) {
    const k = gradeRoad(hw, distToSeg(x, z, a, b));
    if (k > w) w = k;
  }
  for (const l of lots) {
    if (Math.abs(x-l.x)>l.limit || Math.abs(z-l.z)>l.limit) continue;
    const k = gradeLot(l, sdLot(l, x, z));
    if (k > w) w = k;
  }
  return w;
}

// ─── the surface the player actually sees ───
let grid = null, gSeg = 0, gSize = 0;
export function installSurfaceGrid(nodes, seg, size) {
  grid = nodes; gSeg = seg; gSize = size;
}
export function surfaceAt(x, z) {
  if (!grid) return heightAt(x, z);
  const cell = gSize / gSeg;
  const adaptive = gSeg === TERRAIN.seg && gSize === TERRAIN.size;
  const fx = adaptive ? groundIndex(x) : (x + gSize/2)/cell;
  const fz = adaptive ? groundIndex(z) : (z + gSize/2)/cell;
  const i = clamp(Math.floor(fx), 0, gSeg - 1), j = clamp(Math.floor(fz), 0, gSeg - 1);
  const tx = clamp(fx - i, 0, 1), tz = clamp(fz - j, 0, 1);
  const w = gSeg + 1;
  const a = grid[j * w + i], d = grid[j * w + i + 1];
  const b = grid[(j + 1) * w + i], c = grid[(j + 1) * w + i + 1];
  return tx + tz <= 1
    ? a + (d - a) * tx + (b - a) * tz
    : c + (b - c) * (1 - tx) + (d - c) * (1 - tz);
}
export function surfaceSlope(x, z) {
  const e = 0.8;
  const gx = (surfaceAt(x + e, z) - surfaceAt(x - e, z)) / (2 * e);
  const gz = (surfaceAt(x, z + e) - surfaceAt(x, z - e)) / (2 * e);
  return Math.hypot(gx, gz);
}
// Surface type at a point: 'paved' on roads/pads, 'rock' on bedrock yardangs,
// 'sand' on dunes, 'dirt' on the transitional regolith. Used for driving feedback.
export function surfaceType(x, z) {
  if (pavedAt(x,z)>.5 || (Math.max(Math.abs(x),Math.abs(z))>=90 && frontierRoute(x,z)>.5)) return 'paved';
  const cover = sandCover(x, z);
  if (cover > 0.7) return 'sand';
  if (cover < 0.3) return 'rock';
  return 'dirt';
}
// Grip multiplier per surface type. Sand is slippery, rock grips, paved is neutral.
const SURFACE_GRIP = { sand: 0.78, rock: 1.12, paved: 1.0, dirt: 0.92 };
const SURFACE_DRAG = { sand: 1.35, rock: 0.85, paved: 1.0, dirt: 1.1 };
export function surfaceGrip(x, z) { return SURFACE_GRIP[surfaceType(x, z)]; }
export function surfaceDrag(x, z) { return SURFACE_DRAG[surfaceType(x, z)]; }
export function normalAt(x, z, out) {
  const e = 0.6;
  const hL = heightAt(x - e, z), hR = heightAt(x + e, z);
  const hD = heightAt(x, z - e), hU = heightAt(x, z + e);
  const nx = hL - hR, nz = hD - hU, ny = 2 * e;
  const l = Math.hypot(nx, ny, nz);
  out = out || { x: 0, y: 1, z: 0 };
  out.x = nx / l; out.y = ny / l; out.z = nz / l;
  return out;
}
export function slopeAt(x, z) {
  const n = normalAt(x, z);
  return Math.acos(clamp(n.y, -1, 1));
}
export { smoothstep };
