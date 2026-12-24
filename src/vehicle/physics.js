import { surfaceAt, roadAt, surfaceGrip, surfaceDrag } from '../world/height.js';

const G = 3.71;         // Mars gravity
const MAX_SPEED = 32;   // m/s (~115 km/h cinematic)
// The two numbers a collider disc is judged against, held here because this file is the only one
// that *enforces* them. Everything else that needs them imports them: `RIDE` decides whether drawn
// geometry can reach under the hull at all (src/world/props.js `solidify`, tools/disc-audit-probe.js
// band), and `BODY_R` is what a disc actually blocks — physics keeps the hull's *centre* clear, so
// a face the hull's skin could touch is one the player drives through. A hand-copied 0.46 or 1.6
// anywhere else is a second host, and the day one of the three is retuned the other two keep
// measuring the old hull.
export const RIDE = 0.46;       // wheel radius → body ground clearance reference
export const BODY_R = 1.6;      // the hull's own ring radius around the centre of mass
// RD-06's highest part is the 2.69 m whip antenna. Allow for chassis heave.
export const ROOF = 2.72;
const RHO = 0.020;      // kg/m³ — mean Martian surface density, 1.6% of Earth's air
const CD_A = 1.9;       // m²·Cd for the boxy chassis and its mirror-flat solar deck
const MASS = 260;       // kg

// Props may publish a driveable platform as a collider `{x, z, r, floor}`. The last 3 m of
// its radius ramp from terrain up to the deck, so a low pad reads as a curb you roll onto
// instead of a step you pop through.
export function platformAt(colliders, x, z) {
  const terrain = surfaceAt(x, z);
  if (!colliders) return terrain;
  let h = terrain;
  for (let i = 0; i < colliders.length; i++) {
    const c = colliders[i];
    if (c.floor === undefined) continue;
    const d = Math.hypot(x - c.x, z - c.z);
    if (d >= c.r) continue;
    const v = terrain + (c.floor - terrain) * Math.min(1, (c.r - d) / 3);
    if (v > h) h = v;
  }
  return h;
}

// Surface-locked arcade-sim vehicle: it rides the exact triangles the terrain mesh draws, so
// the wheels can never sink under the visible ground or float above it.
export class RoverPhysics {
  constructor(x, z, heading) {
    this.x = x; this.z = z;
    this.y = surfaceAt(x, z) + RIDE;
    this.vy = 0;
    this.yaw = heading;
    this.vx = 0; this.vz = 0;              // world-space horizontal velocity
    this.grounded = true;
    this.susp = 0; this.suspV = 0;         // body heave spring
    this.pitch = 0; this.roll = 0;
    this.speed = 0; this.lateral = 0; this.drifting = false;
    this.trauma = 0;
    this.impact = 0; // peak inward contact velocity across this frame, m/s
    this.enginePower = 0;
    this.groundY = this.y - RIDE;
    this.prevGroundH = this.y;
    this.onFloor = false;
    this.wheelAngle = 0;      // realised front-wheel angle (rad), driven toward a speed-scaled target
    this.longAcc = 0;         // m/s², feeds the visual nose dive/squat
    this.windLoad = 0;        // m/s² the air is actually paying the chassis this substep
    this.windSoft = 0;        // 0..1 dust under the wheels — the term the storm drives through
    this.bodyRoll = 0; this.bodyPitch = 0;   // chassis lean from lateral / longitudinal G
    this._acc = 0;            // fixed-step accumulator
  }
  // Fixed 120 Hz integration: the feel must not change between a 60 Hz laptop and a stuttering
  // frame, and a surface-locked rig that is stepped with a variable dt is exactly what makes an
  // arcade car twitch.
  update(dt, inp, colliders, wind, surfGrip, surfDrag) {
    this.impact = 0;
    this._acc += Math.min(dt, 0.25);
    const h = 1 / 120;
    let n = 0;
    while (this._acc >= h - 1e-10 && n < 8) {
      this.step(h, inp, colliders, wind, surfGrip, surfDrag);
      this._acc -= h;
      n++;
    }
    this._acc = Math.max(0, this._acc % h);
    this.trauma = Math.max(0, this.trauma - Math.min(dt, 0.25) * 1.4);
    return this;
  }
  step(dt, inp, colliders, wind, surfGrip, surfDrag) {
    // Paved routes keep their grip. Off a road, use the same cover field
    // as the terrain so a sand shortcut carries a real steering cost.
    if (surfGrip == null || surfDrag == null) {
      const road = roadAt(this.x, this.z) > .5 || this.onFloor;
      surfGrip ??= road ? 1 : surfaceGrip(this.x, this.z);
      surfDrag ??= road ? 1 : surfaceDrag(this.x, this.z);
    }
    const fwdX = Math.sin(this.yaw), fwdZ = Math.cos(this.yaw);
    const rgtX = Math.cos(this.yaw), rgtZ = -Math.sin(this.yaw);
    let vf = this.vx * fwdX + this.vz * fwdZ;
    let vl = this.vx * rgtX + this.vz * rgtZ;

    // The weather hands the vehicle two things: the air load carried on the chassis, and the dust
    // bedded down under the wheels. The first is a force, so it is built from the *relative* air
    // velocity — which is why the mass, area and density live here and not in the caller.
    const soft = wind ? wind.soft : 0;
    let ax = 0, az = 0;
    if (wind) {
      const rx = wind.vx - this.vx, rz = wind.vz - this.vz;
      const q = 0.5 * RHO * CD_A / MASS * Math.hypot(rx, rz);   // ½ρ|v|CdA/m, ×v gives m/s²
      ax = q * rx; az = q * rz;
    }
    this.windLoad = Math.hypot(ax, az);
    this.windSoft = soft;

    // The two pedals share reverse and the service brake. Space alone holds
    // the car at rest; combining it with steering releases the rear tyres.
    const hand = Math.max(0, Math.min(1, inp.drift || 0));
    const slide = hand * Math.min(1, Math.abs(inp.steer) * 2.6);
    const boost = Math.max(0, Math.min(1, inp.boost || 0));
    const topSpeed = this.truck ? 38 : MAX_SPEED;
    const brake = inp.brake > .04 && vf > .3;
    const reverse = !brake && inp.brake > .05 && inp.gas < .05;
    const before = vf;
    if (brake) {
      vf = Math.max(0, vf - (8 + inp.brake * 16) * dt);
    } else if (inp.gas > 0) {
      const drive = (this.truck ? 15.9 : 13.4) * Math.max(.12, 1 - vf / topSpeed);
      vf += inp.gas * (drive + boost * (this.truck ? 16 : 13.5) * (1 - vf / 45)) * dt;
    } else if (reverse) {
      vf -= inp.brake * 7.7 * Math.max(0, 1 + vf / 11) * dt;
    }
    const lockBrake = hand * (1 - slide);
    vf = Math.sign(vf) * Math.max(0, Math.abs(vf) - (lockBrake * 32 + slide * 2.6) * dt);
    const accel = (vf - before) / dt;
    this.enginePower = brake ? 0 : (reverse ? inp.brake * .64 : inp.gas * (1 - lockBrake));
    this.longAcc = accel;
    // Rolling drag slows coasting more than driving, so a short pedal tap
    // can still put the centre of a vehicle on a small charging station.
    const drag = .323 + .25 * soft + (!inp.gas && !reverse ? .45 : 0);
    vf *= Math.exp(-drag * surfDrag * dt);
    if (Math.abs(vf) < .02 && !accel) vf = 0;
    vf = Math.max(-10, Math.min(topSpeed, vf));

    // Three's chase view looks along +Z: positive yaw turns screen left.
    // All-wheel steering gives the same sense of turn down to zero speed.
    const sp = Math.abs(vf);
    const pivot = 1 - Math.min(1, sp / 4);
    const direction = reverse || (vf < -.2 && !inp.gas) ? -1 : 1;
    const lock = .57 / (1 + sp * .063);
    const target = inp.steer * lock;
    this.wheelAngle += (target - this.wheelAngle) * (1 - Math.exp(-18 * dt));
    const steer = Math.max(-1, Math.min(1, this.wheelAngle / lock));
    const roadRate = (1.43 + .50 * Math.min(1, sp / 9)) / (1 + Math.max(0, sp - 14) * .028);
    const yawRate = direction * steer * ((this.truck ? 1.25 : 1.56) * pivot + (roadRate + (this.truck ? .9 : .68) * slide) * (1 - pivot));
    this.yaw += yawRate * dt;

    // Positive damping at any speed. The old drift branch tested > 0, so
    // a decaying analogue handbrake permanently selected the low-grip mode.
    const latG = yawRate * vf;
    const gripFactor = (this.truck ? .86 : 1) * surfGrip * (1 - .30 * soft);
    const grip = (10.8 - 8.9 * slide + 2.5 * lockBrake) * gripFactor;
    vl *= Math.exp(-Math.max(.75, grip) * dt);
    this.drifting = hand > .2 && Math.abs(vl) > 2 && sp > 3.5;
    this.lateral = vl;

    // Apply dynamic pressure directly. The rougher, dust-covered road
    // accounts for most of the storm's effect in the thin atmosphere.
    vf += (ax * fwdX + az * fwdZ) * dt;
    vl += (ax * rgtX + az * rgtZ) * dt;

    // slope gravity projection
    const e = 0.8;
    const sl = this.onFloor ? 0 : 1;   // a flat deck must not make the rover slide off itself
    const gx = ((surfaceAt(this.x + e, this.z) - surfaceAt(this.x - e, this.z)) / (2 * e)) * sl;
    const gz = ((surfaceAt(this.x, this.z + e) - surfaceAt(this.x, this.z - e)) / (2 * e)) * sl;
    // Static friction lets the driver rotate on the spot without drifting
    // off ramps. A station stays usable even if a gust crosses it.
    const hold = this.grounded && ((!inp.gas && !inp.brake) || lockBrake > .65) &&
      Math.hypot(vf, vl) < 1.4 && Math.hypot(gx, gz) < .6;
    if (hold) {
      vf *= Math.exp(-10 * dt); vl *= Math.exp(-10 * dt);
      if (Math.hypot(vf, vl) < .03) vf = vl = 0;
    } else {
      vf -= (gx * fwdX + gz * fwdZ) * G * .85 * dt;
      vl -= (gx * rgtX + gz * rgtZ) * G * .85 * dt;
    }

    // world velocity + integrate
    this.vx = vf * fwdX + vl * rgtX;
    this.vz = vf * fwdZ + vl * rgtZ;
    this.x += this.vx * dt; this.z += this.vz * dt;

    // vertical: grounded spring or ballistic
    this.groundY = platformAt(colliders, this.x, this.z);
    this.onFloor = this.groundY > surfaceAt(this.x, this.z) + 0.05;
    const groundH = this.groundY + RIDE;
    if (this.grounded) {
      if (this.y - groundH > 0.30 && this.vy <= 0) { this.grounded = false; }
      else {
        const k = 46, c = 8.5;
        // Damp the *relative* vertical velocity. Against a fixed target this spring feels the same,
        // but the ground under a moving rover is a ramp, and a spring tracking a ramp keeps a
        // steady-state lag of 2ζ·v/ω ≈ 0.19·v: at 14 m/s up a 15° crater wall (v≈3.6 m/s) that is
        // 0.6 m of chassis below the triangles the terrain actually draws.
        const gvy = Math.max(-8, Math.min(8, (groundH - this.prevGroundH) / dt));
        this.vy += (groundH - this.y) * k * dt - (this.vy - gvy) * c * dt;
        this.y += this.vy * dt;
        // hard guarantee, whatever the input does: the reference may chase the ground but never
        // cross it, because the wheels hang below this origin by exactly their own radius.
        if (this.y < groundH) { this.y = groundH; this.vy = Math.max(this.vy, gvy); }
        if (Math.abs(this.vy - gvy) > 2.2) this.trauma = Math.min(1, this.trauma + Math.abs(this.vy - gvy) * 0.04);
      }
    }
    this.prevGroundH = groundH;
    if (!this.grounded) {
      this.vy -= G * dt;
      this.y += this.vy * dt;
      if (this.y <= groundH) {
        this.y = groundH; this.grounded = true;
        if (this.vy < -4) {
          this.impact = Math.max(this.impact, -this.vy);
          this.trauma = Math.min(1, this.trauma + -this.vy * .06);
        }
        this.vy = 0;
      }
    }
    // body heave visual wobble from terrain bumps
    this.suspV += ((-this.vy * .018) - this.susp) * 40 * dt - this.suspV * 6 * dt;
    this.susp += this.suspV * dt;

    // orientation follows terrain normal (pitch/roll), smoothed and clamped — a steep
    // dune wall must not tip the rover into a 40° lean that reads as a rollover
    // The renderer uses YXZ and negates roll. Pitch therefore follows
    // minus the slope below the front axle, roll minus the lateral slope.
    const cosY = Math.cos(this.yaw), sinY = Math.sin(this.yaw);
    const limb = a => Math.max(-.40, Math.min(.40, Math.atan(a)));
    const targetPitch = limb(-gx * sinY - gz * cosY);
    const targetRoll = limb(-gx * cosY + gz * sinY);
    this.pitch += (targetPitch - this.pitch) * Math.min(1, dt * 7);
    this.roll += (targetRoll - this.roll) * Math.min(1, dt * 7);
    // Chassis lean that a surface normal alone cannot give: inside wheels unload in a corner,
    // the nose dives under braking and squats under throttle.
    const lean = Math.max(-.066, Math.min(.066, -latG * .0024));
    const dive = Math.max(-.048, Math.min(.057, -accel * .0035));
    this.bodyRoll += (lean - this.bodyRoll) * (1 - Math.exp(-9 * dt));
    this.bodyPitch += (dive - this.bodyPitch) * (1 - Math.exp(-8 * dt));

    // collisions (cylinders {x,z,r}); platforms are driveable, so they never shove you aside.
    // Two props standing closer than the rover's clearance leave overlapping clearance rings, and a
    // rover caught in that band used to be thrown from one ring to the other every substep — 1.3 m
    // of jitter with the speedometer pinned at zero, which is exactly what reads to the player as
    // "WASD stopped working". So each pass sums every violated normal into a single correction the
    // rover can follow, and hands the leftover penetration back as push-out velocity: a nose-in
    // rover in a crease squeezes itself out under throttle instead of standing still inside it.
    for (let pass = 0; pass < 3; pass++) {
      let mx = 0, mz = 0, deep = null;
      for (const c of colliders) {
        if (c.floor !== undefined) continue;
        let dx = this.x - c.x, dz = this.z - c.z;
        const min = c.r + (this.truck ? 1.24 : BODY_R);
        // Measure to the nearest point of the pickup's spine so the bumpers
        // cannot enter walls, without losing clearance along the doors.
        if (this.truck) {
          if (Math.abs(dx)>min+1.2 || Math.abs(dz)>min+1.2) continue;
          const near = Math.max(-1.2,Math.min(1.2,-dx*sinY-dz*cosY));
          dx += near*sinY; dz += near*cosY;
        }
        if (Math.abs(dx) >= min || Math.abs(dz) >= min) continue;
        const d2 = dx * dx + dz * dz;
        if (d2 >= min * min) continue;
        const d = Math.sqrt(d2);
        if (d <= 0.001) { mx += min; continue; }
        const push = min - d, nx = dx / d, nz = dz / d;
        mx += nx * push; mz += nz * push;
        if (!deep || push > deep.push) deep = { push, nx, nz };
      }
      if (!deep && mx === 0) break;
      this.x += mx; this.z += mz;
      if (pass > 0) continue;
      if (deep) {
        const vn2 = this.vx * deep.nx + this.vz * deep.nz;
        // Restitution 0.18, not 0.6: the old factor handed back more speed than the rover brought,
        // so every contact fired it backwards at 1.6× impact — straight into the slide the
        // throttle then had to recover from. A thud and a slide along the tangent is what reads as
        // solid steel, and it keeps the rover under the player instead of launching it.
        if (vn2 < 0) {
          this.impact = Math.max(this.impact, -vn2);
          this.vx -= deep.nx * vn2 * 1.18;
          this.vz -= deep.nz * vn2 * 1.18;
          this.trauma = Math.min(1, this.trauma + Math.abs(vn2) * .04);
        }
        const l = Math.hypot(mx, mz);
        if (l > 0.02) { const s = Math.min(3.2, deep.push * 9) / l; this.vx += mx * s; this.vz += mz * s; }
      }
    }
    // Emergency guard for out-of-world debug coordinates; normal play uses the rim colliders.
    const rr = Math.hypot(this.x, this.z);
    const SOFT_R = 1140, HARD_R = 1180;
    if (rr > SOFT_R) {
      const nx = this.x / rr, nz = this.z / rr;
      const push = rr < HARD_R ? (rr - SOFT_R) / (HARD_R - SOFT_R) * 12 : 50;
      this.vx -= nx * push * dt;
      this.vz -= nz * push * dt;
      if (rr > HARD_R) { const s = HARD_R / rr; this.x *= s; this.z *= s; this.vx *= 0.3; this.vz *= 0.3; }
    }

    // One rescue controller lives in main.js. Do not mutate the user's
    // input a second time inside the physics integrator.
    this.speed = Math.hypot(this.vx, this.vz);
  }
  // The mesh root sits at the contact point (wheel centres hang exactly one radius above it), so
  // the heave term may lift the body but must never drop the reference under the drawn ground.
  pose() { return { x: this.x, y: Math.max(this.y - RIDE + this.susp, this.groundY), z: this.z, yaw: this.yaw, pitch: this.pitch + this.bodyPitch, roll: this.roll + this.bodyRoll }; }
}
