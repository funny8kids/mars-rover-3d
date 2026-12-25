// src/core/rescue-math.js — pure rescue geometry helpers extracted unchanged from main.js.
// They depend only on the collider list / coordinates they are given plus physics.js's BODY_R,
// so the unstick planner and the probes share one implementation with no scene state.

import { BODY_R } from '../vehicle/physics.js';

export const wrapPi = a => Math.atan2(Math.sin(a), Math.cos(a));

// Distance from the body ring at (x,z) to the nearest solid disc; negative once it is inside.
// `ignore` carries the discs the rover is already wedged between — those are the pocket it is
// leaving, not a wall it would clip.
export function gapFrom(list, x, z, ignore) {
  let gap = 99;
  for (const c of list) {
    if (ignore && ignore.has(c)) continue;
    const d = Math.hypot(x - c.x, z - c.z) - c.r - BODY_R;
    if (d < gap) gap = d;
  }
  return gap;
}

// The bearing with the most straight daylight from a stance, and how much of it there is. `gapFrom`
// already pads by BODY_R, so a lane counts only if the hull's centre can actually walk it. This is
// the same first-contact march `rescuePlans` uses once the rover is stuck; running it before the
// player touches a key is what turns "delivered" into "still drivable".
export function outwardBearing(list, x, z, reach = 12) {
  let best = null;
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2;
    let d = 0;
    while (d < reach && gapFrom(list, x + Math.sin(a) * (d + 0.5), z + Math.cos(a) * (d + 0.5)) >= 0) d += 0.5;
    if (!best || d > best.d) best = { a, d };
  }
  return best;
}

// Every half metre of the line must sit outside the body ring of every prop not already touched.
export function glideClear(list, x0, z0, x1, z1, ignore) {
  const d = Math.hypot(x1 - x0, z1 - z0);
  const n = Math.max(2, Math.ceil(d / 0.5));
  for (let i = 1; i <= n; i++) {
    const f = i / n;
    if (gapFrom(list, x0 + (x1 - x0) * f, z0 + (z1 - z0) * f, ignore) < 0) return false;
  }
  return true;
}
