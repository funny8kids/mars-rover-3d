import { smoothstep, lerp, vnoise } from '../utils/noise.js';
import { TERRAIN } from '../config.js';
import { RING, LANES, SITES, PODS } from './frontierPlan.js';

// Keep the city's old lattice and share its boundary vertices with the
// coarser desert. The same transform indexes the wheels, lamps and mesh.
const inner = TERRAIN.core * TERRAIN.step;
export function groundCoord(index) {
  const n = index - TERRAIN.seg / 2;
  return (n + Math.sign(n) * Math.max(0, Math.abs(n) - TERRAIN.core)) * TERRAIN.step;
}
export function groundIndex(distance) {
  return TERRAIN.seg / 2 + (distance - Math.sign(distance) * .5 * Math.max(0, Math.abs(distance)-inner)) / TERRAIN.step;
}

export const INTERCHANGE = Math.sqrt(RING*RING - LANES[0]*LANES[0]);
const DATUM = .55;

// Fold four quadrants. A single pair of distances describes all eight
// extensions of the existing avenues. The longer coordinate goes from the
// end of an original street to its intersection with the perimeter track.
export function frontierDistance(x, z) {
  const X = Math.abs(x), Z = Math.abs(z);
  const along = Math.max(X,Z);
  const across = Math.abs(Math.min(X,Z) - LANES[1]);
  return Math.min(Math.abs(Math.hypot(x,z) - RING),
    Math.hypot(across, Math.max(0,90-along,along-INTERCHANGE)));
}

export function frontierRoute(x,z) {
  return 1 - smoothstep(4.98,6.24,frontierDistance(x,z));
}

// The station hardstands are set just beyond the ring. A continuous
// carriageway crosses every arrival rather than stopping at a deck edge.
export function stationDeck(x,z) {
  if (Math.max(Math.abs(x),Math.abs(z))<133) return 0;
  let d = Infinity;
  for (const p of SITES) d=Math.min(d,Math.hypot(x-p.x,z-p.z));
  return (1-smoothstep(18,22,d))*smoothstep(5.25,7.2,Math.abs(Math.hypot(x,z)-RING));
}
export function frontierGrade(x,z) {
  const along = Math.max(Math.abs(x),Math.abs(z));
  if (along < 90) return 0;
  let gap = frontierDistance(x,z)-7.95;
  if (along > 116) {
    for (const p of SITES) gap=Math.min(gap,Math.hypot(x-p.x,z-p.z)-23);
    for (const p of PODS) gap=Math.min(gap,Math.hypot(x-p.x,z-p.z)-13);
  }
  return (1-smoothstep(0,21,gap))*smoothstep(90,95,along);
}

export function onOuterGrade(h,x,z) {
  return lerp(h,DATUM,frontierGrade(x,z));
}

// Four separate geological provinces transition continuously. The south
// mine follows the rim of an ancient basin, the rescue route passes between
// tilted escarpments, and the wind farm looks out on transverse red dunes.
export function badlands(x,z,r) {
  const east=smoothstep(-61,65,x);
  const south=smoothstep(-48,59,z);
  const weather= vnoise(.028*x+14.9,.028*z-41)*2-1;
  const shoulder= vnoise(.013*x+4.67,.013*z-2.81)*2-1;
  const phase=x*.151+z*.048+weather*.65+1.27*Math.sin(z*.058);
  const wave=Math.sin(phase)+.22*Math.sin(phase*2-.52);
  const cross=Math.cos(.077*x-.123*z+weather);
  const crests=1.6*wave+1.3*cross+1.61*shoulder+.8;
  const rib=.5+.5*Math.sin(.108*z-.058*x+Math.sin(x*.068)+1.06*weather);
  const folds=3.85*smoothstep(.1,.95,rib) + shoulder*2.0 - .92;
  const basin=Math.hypot(x+62,(z-139)*1.19);
  const lip=1-smoothstep(0,21,Math.abs(basin-44-weather*3));
  const hollow=lip*2.52 - 3.5*(1-smoothstep(0,45,basin)) + 1.8*shoulder;
  const bench=Math.sin(x*.077+.48*Math.cos(z*.083)+weather*.7);
  const shelves=3.6*smoothstep(-.8,.79,bench)+.64*cross+1.61*shoulder-.31;
  let h=lerp(lerp(folds,hollow,south),lerp(shelves,crests,smoothstep(-127,4,z)),east);
  h += (vnoise(.091*x+5,.082*z+18)-.5)*.31;
  // Hold the railway approach flat as the track clears the north and
  // south walls, and let the weathered scarp take over behind it.
  return lerp(h,DATUM,(1-smoothstep(4,14,Math.abs(x-30)))*smoothstep(216,243,Math.abs(z)));
}

export function railPass(x,z) {
  return smoothstep(4,17,Math.abs(x-30));
}

