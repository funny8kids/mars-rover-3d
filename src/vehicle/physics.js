import { surfaceAt, roadAt, surfaceGrip, surfaceDrag } from '../world/height.js';

const G = 3.71; const MAX_SPEED = 32;   // Mars gravity; m/s (~115 km/h cinematic)
export const RIDE = 0.46; export const BODY_R = 1.6; export const ROOF = 2.72;   // wheel radius; hull keep-out; antenna + heave
const RHO = 0.020; const CD_A = 1.9; const MASS = 260;   // kg/m³; m²·Cd; kg
// Driveable platform {x,z,r,floor}: outer 3 m ramps terrain → deck (curb, not a step).
export function platformAt(colliders, x, z) {
  const terrain = surfaceAt(x, z);
  if (!colliders) return terrain;
  let h = terrain;
  for (let i = 0, n = colliders.length; i < n; i++) {
    const c = colliders[i], floor = c.floor; if (floor === undefined) continue;
    const d = Math.hypot(x - c.x, z - c.z); if (d >= c.r) continue;
    const v = terrain + (floor - terrain) * Math.min(1, (c.r - d) / 3); if (v > h) h = v;
  }
  return h;
}
// Surface-locked arcade-sim rig: rides the exact triangles the terrain mesh draws.
export class RoverPhysics {
  constructor(x, z, heading) {
    this.x = x; this.z = z; this.y = surfaceAt(x, z) + RIDE; this.vy = 0; this.yaw = heading; this.vx = 0; this.vz = 0;
    this.grounded = true; this.susp = 0; this.suspV = 0; this.pitch = 0; this.roll = 0; this.speed = 0; this.lateral = 0; this.drifting = false;
    this.trauma = 0; this.impact = 0; this.enginePower = 0; this.groundY = this.y - RIDE; this.prevGroundH = this.y; this.onFloor = false;
    this.wheelAngle = 0; this.longAcc = 0; this.windLoad = 0; this.windSoft = 0; this.bodyRoll = 0; this.bodyPitch = 0; this._acc = 0;
  }
  // Fixed 120 Hz integration keeps feel identical across frame rates (h substep, max 8).
  update(dt, inp, colliders, wind, surfGrip, surfDrag) {
    this.impact = 0; this._acc += Math.min(dt, 0.25);
    const h = 1 / 120; let n = 0;
    while (this._acc >= h - 1e-10 && n < 8) { this.step(h, inp, colliders, wind, surfGrip, surfDrag); this._acc -= h; n++; }
    this._acc = Math.max(0, this._acc % h); this.trauma = Math.max(0, this.trauma - Math.min(dt, 0.25) * 1.4);
    return this;
  }
  step(dt, inp, colliders, wind, surfGrip, surfDrag) {
    // Paved routes keep grip; off-road uses the same cover field the terrain draws.
    if (surfGrip == null || surfDrag == null) {
      const road = roadAt(this.x, this.z) > .5 || this.onFloor; surfGrip ??= road ? 1 : surfaceGrip(this.x, this.z);
      surfDrag ??= road ? 1 : surfaceDrag(this.x, this.z);
    }
    const fwdX = Math.sin(this.yaw), fwdZ = Math.cos(this.yaw), rgtX = Math.cos(this.yaw), rgtZ = -Math.sin(this.yaw);
    let vf = this.vx * fwdX + this.vz * fwdZ, vl = this.vx * rgtX + this.vz * rgtZ;
    // Weather: air load from relative air velocity (½ρ|v|CdA/m), plus dust under the wheels.
    const soft = wind ? wind.soft : 0; let ax = 0, az = 0;
    if (wind) { const rx = wind.vx - this.vx, rz = wind.vz - this.vz; const q = 0.5 * RHO * CD_A / MASS * Math.hypot(rx, rz); ax = q * rx; az = q * rz; }
    this.windLoad = Math.hypot(ax, az); this.windSoft = soft;
    // Brake/reverse share the pedal; handbrake + steering releases the rear tyres.
    const hand = Math.max(0, Math.min(1, inp.drift || 0)), slide = hand * Math.min(1, Math.abs(inp.steer) * 2.6);
    const boost = Math.max(0, Math.min(1, inp.boost || 0)); const topSpeed = this.truck ? 38 : MAX_SPEED;
    const brake = inp.brake > .04 && vf > .3, reverse = !brake && inp.brake > .05 && inp.gas < .05, before = vf;
    if (brake) vf = Math.max(0, vf - (8 + inp.brake * 16) * dt);
    else if (inp.gas > 0) {
      const drive = (this.truck ? 15.9 : 13.4) * Math.max(.12, 1 - vf / topSpeed);
      vf += inp.gas * (drive + boost * (this.truck ? 16 : 13.5) * (1 - vf / 45)) * dt;
    } else if (reverse) vf -= inp.brake * 7.7 * Math.max(0, 1 + vf / 11) * dt;
    const lockBrake = hand * (1 - slide); vf = Math.sign(vf) * Math.max(0, Math.abs(vf) - (lockBrake * 32 + slide * 2.6) * dt); const accel = (vf - before) / dt;
    this.enginePower = brake ? 0 : (reverse ? inp.brake * .64 : inp.gas * (1 - lockBrake)); this.longAcc = accel;
    // Rolling drag slows coasting more than driving (short pedal taps still reach small stations).
    const drag = .323 + .25 * soft + (!inp.gas && !reverse ? .45 : 0); vf *= Math.exp(-drag * surfDrag * dt);
    if (Math.abs(vf) < .02 && !accel) vf = 0; vf = Math.max(-10, Math.min(topSpeed, vf));
    // Chase view looks along +Z: +yaw turns screen left; all-wheel steering down to zero speed.
    const sp = Math.abs(vf), pivot = 1 - Math.min(1, sp / 4);
    const direction = reverse || (vf < -.2 && !inp.gas) ? -1 : 1, lock = .57 / (1 + sp * .063);
    this.wheelAngle += (inp.steer * lock - this.wheelAngle) * (1 - Math.exp(-18 * dt));
    const steer = Math.max(-1, Math.min(1, this.wheelAngle / lock)), roadRate = (1.43 + .50 * Math.min(1, sp / 9)) / (1 + Math.max(0, sp - 14) * .028);
    const yawRate = direction * steer * ((this.truck ? 1.25 : 1.56) * pivot + (roadRate + (this.truck ? .9 : .68) * slide) * (1 - pivot)); this.yaw += yawRate * dt;
    // Positive damping at any speed: a decaying analogue handbrake must never lock low grip.
    const latG = yawRate * vf; const gripFactor = (this.truck ? .86 : 1) * surfGrip * (1 - .30 * soft);
    const grip = (10.8 - 8.9 * slide + 2.5 * lockBrake) * gripFactor; vl *= Math.exp(-Math.max(.75, grip) * dt);
    this.drifting = hand > .2 && Math.abs(vl) > 2 && sp > 3.5; this.lateral = vl;
    // Dynamic pressure on the chassis; dust-covered road carries most of the storm's effect.
    vf += (ax * fwdX + az * fwdZ) * dt; vl += (ax * rgtX + az * rgtZ) * dt;
    // Slope gravity projection; a flat deck must not make the rover slide off itself.
    const e = 0.8, sl = this.onFloor ? 0 : 1;
    const gx = ((surfaceAt(this.x + e, this.z) - surfaceAt(this.x - e, this.z)) / (2 * e)) * sl;
    const gz = ((surfaceAt(this.x, this.z + e) - surfaceAt(this.x, this.z - e)) / (2 * e)) * sl;
    // Static friction lets the driver rotate on the spot without drifting off ramps.
    const hold = this.grounded && ((!inp.gas && !inp.brake) || lockBrake > .65) && Math.hypot(vf, vl) < 1.4 && Math.hypot(gx, gz) < .6;
    if (hold) { vf *= Math.exp(-10 * dt); vl *= Math.exp(-10 * dt); if (Math.hypot(vf, vl) < .03) vf = vl = 0; }
    else { vf -= (gx * fwdX + gz * fwdZ) * G * .85 * dt; vl -= (gx * rgtX + gz * rgtZ) * G * .85 * dt; }
    this.vx = vf * fwdX + vl * rgtX; this.vz = vf * fwdZ + vl * rgtZ;
    this.x += this.vx * dt; this.z += this.vz * dt;
    // vertical: grounded spring or ballistic (platformAt inlined, one shared terrain sample)
    const terr0 = surfaceAt(this.x, this.z); let gY = terr0;
    if (colliders) for (let i = 0; i < colliders.length; i++) { const c = colliders[i]; if (c.floor === undefined) continue; const d = Math.hypot(this.x - c.x, this.z - c.z); if (d >= c.r) continue; const v = terr0 + (c.floor - terr0) * Math.min(1, (c.r - d) / 3); if (v > gY) gY = v; }
    this.groundY = gY; this.onFloor = gY > terr0 + 0.05;
    const groundH = this.groundY + RIDE;
    if (this.grounded) {
      if (this.y - groundH > 0.30 && this.vy <= 0) this.grounded = false;
      else {
        const k = 46, c = 8.5;   // damp relative vertical velocity: a fixed target lags a ramp by 2ζ·v/ω ≈ 0.19·v
        const gvy = Math.max(-8, Math.min(8, (groundH - this.prevGroundH) / dt));
        this.vy += (groundH - this.y) * k * dt - (this.vy - gvy) * c * dt; this.y += this.vy * dt;
        if (this.y < groundH) { this.y = groundH; this.vy = Math.max(this.vy, gvy); }   // may chase, never cross
        if (Math.abs(this.vy - gvy) > 2.2) this.trauma = Math.min(1, this.trauma + Math.abs(this.vy - gvy) * 0.04);
      }
    }
    this.prevGroundH = groundH;
    if (!this.grounded) {
      this.vy -= G * dt; this.y += this.vy * dt;
      if (this.y <= groundH) {
        this.y = groundH; this.grounded = true;
        if (this.vy < -4) { this.impact = Math.max(this.impact, -this.vy); this.trauma = Math.min(1, this.trauma + -this.vy * .06); }
        this.vy = 0;
      }
    }
    // body heave wobble from terrain bumps
    this.suspV += ((-this.vy * .018) - this.susp) * 40 * dt - this.suspV * 6 * dt; this.susp += this.suspV * dt;
    // orientation follows terrain normal, smoothed and clamped to ±0.40 rad; YXZ renderer negates roll.
    const cosY = Math.cos(this.yaw), sinY = Math.sin(this.yaw), limb = a => Math.max(-.40, Math.min(.40, Math.atan(a)));
    const targetPitch = limb(-gx * sinY - gz * cosY), targetRoll = limb(-gx * cosY + gz * sinY);
    this.pitch += (targetPitch - this.pitch) * Math.min(1, dt * 7); this.roll += (targetRoll - this.roll) * Math.min(1, dt * 7);
    // Chassis lean: cornering unloads inside wheels; braking dives, throttle squats.
    const lean = Math.max(-.066, Math.min(.066, -latG * .0024)), dive = Math.max(-.048, Math.min(.057, -accel * .0035));
    this.bodyRoll += (lean - this.bodyRoll) * (1 - Math.exp(-9 * dt)); this.bodyPitch += (dive - this.bodyPitch) * (1 - Math.exp(-8 * dt));
    // collisions (cylinders {x,z,r}); platforms are driveable. Sum all violated normals per pass and
    // return leftover penetration as push-out: overlapping clearance rings in a crease no longer
    // ping-pong the rover ("WASD stopped working").
    for (let pass = 0; pass < 3; pass++) {
      let mx = 0, mz = 0, deep = null;
      for (const c of colliders) {
        if (c.floor !== undefined) continue;
        let dx = this.x - c.x, dz = this.z - c.z; const min = c.r + (this.truck ? 1.24 : BODY_R);
        // Measure to the pickup's spine so bumpers cannot enter walls.
        if (this.truck) {
          if (Math.abs(dx)>min+1.2 || Math.abs(dz)>min+1.2) continue;
          const near = Math.max(-1.2,Math.min(1.2,-dx*sinY-dz*cosY));
          dx += near*sinY; dz += near*cosY;
        }
        if (Math.abs(dx) >= min || Math.abs(dz) >= min) continue;
        const d2 = dx * dx + dz * dz; if (d2 >= min * min) continue;
        const d = Math.sqrt(d2); if (d <= 0.001) { mx += min; continue; }
        const push = min - d, nx = dx / d, nz = dz / d;
        mx += nx * push; mz += nz * push; if (!deep || push > deep.push) deep = { push, nx, nz };
      }
      if (!deep && mx === 0) break;
      this.x += mx; this.z += mz;
      if (pass > 0) continue;
      if (deep) {
        // Restitution 0.18: a thud and tangent slide, not a 1.6× backward launch.
        const vn2 = this.vx * deep.nx + this.vz * deep.nz;
        if (vn2 < 0) {
          this.impact = Math.max(this.impact, -vn2); this.vx -= deep.nx * vn2 * 1.18; this.vz -= deep.nz * vn2 * 1.18;
          this.trauma = Math.min(1, this.trauma + Math.abs(vn2) * .04);
        }
        const l = Math.hypot(mx, mz);
        if (l > 0.02) { const s = Math.min(3.2, deep.push * 9) / l; this.vx += mx * s; this.vz += mz * s; }
      }
    }
    // Emergency guard for out-of-world debug coordinates; normal play uses rim colliders.
    const rr = Math.hypot(this.x, this.z), SOFT_R = 1140, HARD_R = 1180;
    if (rr > SOFT_R) {
      const nx = this.x / rr, nz = this.z / rr, push = rr < HARD_R ? (rr - SOFT_R) / (HARD_R - SOFT_R) * 12 : 50;
      this.vx -= nx * push * dt; this.vz -= nz * push * dt;
      if (rr > HARD_R) { const s = HARD_R / rr; this.x *= s; this.z *= s; this.vx *= 0.3; this.vz *= 0.3; }
    }
    this.speed = Math.hypot(this.vx, this.vz);   // one rescue controller lives in main.js; never mutate input here
  }
  // Mesh root sits at the contact point; heave may lift but never drop below the drawn ground.
  pose() { return { x: this.x, y: Math.max(this.y - RIDE + this.susp, this.groundY), z: this.z, yaw: this.yaw, pitch: this.pitch + this.bodyPitch, roll: this.roll + this.bodyRoll }; }
}
