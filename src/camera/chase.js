import * as THREE from 'three';
import { surfaceAt } from '../world/height.js';
import { FeelFeedback } from '../fx/feedback.js';

const { clamp, damp, lerp } = THREE.MathUtils;
const shortest = a => Math.atan2(Math.sin(a), Math.cos(a));
const num = (v, d) => (typeof v === 'number' && Number.isFinite(v)) ? v : d;
const clamp01 = v => v <= 0 ? 0 : v >= 1 ? 1 : v;

// Camera-feel tunables, one table so a tuning pass never hunts through the update body.
// The four extra layers (sprint, drift, impact, storm) are pure functions of what the
// driver already hands `update()`: `speed`, `trauma` and the vehicle's `lateral`/`yaw`
// drive drift and impact on their own, and optional vehicle fields (`boost`, `drifting`,
// `drift`, `impact`, `storm`, `windSoft`) light up the rest when main.js passes them.
// With every extra channel at zero the cruise curve is the exact 1.4.0 one: 56° + 0.42°
// per m/s, arm 8.7 minus 0.045 m per degree opened — the composition invariant survives.
export const FEEL = Object.freeze({
  // cruise (matches 1.4.0)
  baseFov: 56, speedFov: 0.42, calmSpeedFov: 0.12,
  armBase: 8.7, armFovK: 0.045, armMin: 4.6,
  calmScale: 0.3,                 // FOV effects keep 30 % under reduced motion
  // sprint / boost
  boostFov: 6.5,                  // +deg at full boost
  boostTuck: 0.72,                // m of extra boom pull-in (with armFovK keeps subject size)
  boostLead: 0.9,                 // m of look-ahead along the heading
  boostLift: 0.16,                // m camera lift
  // Sprint fallback when main.js passes no `boost`: physics boost is extra acceleration
  // above the stock curve (RD-06 13.4, T-8 15.9 m/s² at rest; both taper with speed), so
  // anything over the T-8 curve plus a margin is a burst. Keeps the layer live unpatched.
  sprintAccelBase: 15.9, sprintAccelInv: 1 / 38, sprintAccelMargin: 1.2, sprintAccelSpan: 5.0,
  // drift — derived from lateral velocity when no explicit drift channel is supplied
  driftEnter: 1.4, driftFull: 5.4, driftMinSpeed: 3.0,
  driftFov: 3.4, driftTuck: 0.55, driftLead: 0.55,
  driftYaw: 0.016, driftYawMax: 0.11,   // rad of look into the slide
  driftSwing: 0.85,               // m shoulder shift toward the slide
  driftRoll: 0.0035, driftRollMax: 0.052, driftShake: 0.10,
  // impact recoil (spike detection on trauma + optional vehicle.impact)
  hitSpikeMin: 0.035, hitSpikeGain: 2.2, hitImpactGain: 0.06,
  hitLookDip: 0.35, hitRollKick: 0.0018, hitRollMax: 0.03,
  // storm — slow sway + lens squeeze; falls back to the capped storm trauma band
  stormLo: 0.05, stormHi: 0.33,
  stormSway: 0.30, stormSwayHz: 1.9, stormSwayMod: 0.61,
  stormRoll: 0.018, stormRollHz: 1.37, stormFov: 2.8, stormLead: 0.35,
  // shake (1.4.0 base amplitudes/frequencies plus a second incommensurate harmonic)
  shakeX: 0.135, shakeY: 0.155, shakeFreqX: 45, shakeFreqY: 58,
  shakeHarmonic: 0.35, shakeFreqX2: 31.3, shakeFreqY2: 43.7,
  shakeRoll: 0.012, shakeRollHz: 37.1,
});

// Free-flight camera tunables. `DroneView` replaces the old per-frame lerp (0.12 on
// position, 0.05 on FOV — both frame-rate dependent) with exact exponential followers.
export const DRONE_FEEL = Object.freeze({
  fovBase: 60, fovSpeed: 15, fovRate: 4.2,
  distBase: 12, distTuck: 2.2, followRate: 7.5,
  altOffset: 2, lookLift: 1,
  bank: 0.018, bankMax: 0.085, pitch: 0.016, pitchMax: 0.07, tiltRate: 8,
  kickFov: 4.5, kickDecay: 3.2, kickShake: 0.022, kickMax: 1,
  shakeAmp: 0.045, shakeHz: 23,
});

const EMPTY = Object.freeze({ x: 0, y: 0, z: 0 });

// Pure drone camera rig: `step()` only writes numbers onto `this`, `apply()` poses the
// THREE camera. No per-frame object allocation; frame-rate independent (every follower is
// `1 - exp(-k dt)`; the hover flutter is a function of elapsed time, not of frame count).
export class DroneView {
  constructor() {
    this.fov = DRONE_FEEL.fovBase;
    this.dist = DRONE_FEEL.distBase;
    this.kick = 0;
    this.bank = 0; this.pitch = 0;
    this.time = 0;
    this.camX = 0; this.camY = 0; this.camZ = 0;
    this.x = 0; this.y = 0; this.z = 0;
    this.lookX = 0; this.lookY = 0; this.lookZ = 0;
    this.upX = 0; this.upZ = 0;
    this.reset = true;
  }
  resetView() { this.reset = true; return this; }
  kickShot(strength = 1) {
    this.kick = Math.min(DRONE_FEEL.kickMax, this.kick + Math.max(0, num(strength, 0)));
    return this;
  }
  step(dt, s) {
    dt = num(dt, 0);
    if (dt < 0) dt = 0;
    if (dt > 0.25) dt = 0.25;
    this.time += dt;
    if (!s) s = EMPTY;
    const x = num(s.x, 0), y = num(s.y, 0), z = num(s.z, 0);
    const yaw = num(s.cameraYaw, 0);
    const pitch = clamp(num(s.cameraPitch, 0), -1.47, 1.47);
    const speed = Math.max(0, num(s.speed, 0));
    const maxSpeed = Math.max(1, num(s.maxSpeed, 80));
    const sp01 = clamp(speed / maxSpeed, 0, 1);
    this.kick *= Math.exp(-DRONE_FEEL.kickDecay * dt);
    if (this.kick < 1e-4) this.kick = 0;
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const dist = DRONE_FEEL.distBase - DRONE_FEEL.distTuck * sp01;
    this.dist = dist;
    const tx = x + Math.sin(yaw) * cp * dist;
    const ty = y + sp * dist + DRONE_FEEL.altOffset;
    const tz = z + Math.cos(yaw) * cp * dist;
    if (this.reset) {
      this.camX = tx; this.camY = ty; this.camZ = tz;
      this.fov = DRONE_FEEL.fovBase; this.bank = 0; this.pitch = 0;
    } else {
      const k = 1 - Math.exp(-DRONE_FEEL.followRate * dt);
      this.camX += (tx - this.camX) * k;
      this.camY += (ty - this.camY) * k;
      this.camZ += (tz - this.camZ) * k;
    }
    this.reset = false;
    // Velocity in the camera's horizontal frame: strafe banks, forward speed pitches.
    const rx = Math.cos(yaw), rz = -Math.sin(yaw);
    const fx = -Math.sin(yaw), fz = -Math.cos(yaw);
    const vx = num(s.vx, 0), vz = num(s.vz, 0);
    const latV = vx * rx + vz * rz, fwdV = vx * fx + vz * fz;
    const bankT = clamp(latV * DRONE_FEEL.bank, -DRONE_FEEL.bankMax, DRONE_FEEL.bankMax);
    const pitchT = clamp(fwdV * DRONE_FEEL.pitch, -DRONE_FEEL.pitchMax, DRONE_FEEL.pitchMax);
    const kt = 1 - Math.exp(-DRONE_FEEL.tiltRate * dt);
    this.bank += (bankT - this.bank) * kt;
    this.pitch += (pitchT - this.pitch) * kt;
    const fovT = DRONE_FEEL.fovBase + sp01 * DRONE_FEEL.fovSpeed + this.kick * DRONE_FEEL.kickFov;
    this.fov += (fovT - this.fov) * (1 - Math.exp(-DRONE_FEEL.fovRate * dt));
    const motion = s.reducedMotion ? 0 : 1;
    const amp = (sp01 * sp01 * DRONE_FEEL.shakeAmp + this.kick * DRONE_FEEL.kickShake) * motion;
    const shx = Math.sin(this.time * DRONE_FEEL.shakeHz) * amp;
    const shy = Math.sin(this.time * DRONE_FEEL.shakeHz * 1.31 + 0.7) * amp;
    this.x = this.camX + shx; this.y = this.camY + shy; this.z = this.camZ;
    this.lookX = x; this.lookY = y + DRONE_FEEL.lookLift; this.lookZ = z;
    this.upX = fz * this.bank; this.upZ = -fx * this.bank;
    return this;
  }
  apply(camera) {
    camera.position.set(this.x, this.y, this.z);
    camera.up.set(this.upX, 1, this.upZ).normalize();
    camera.lookAt(this.lookX, this.lookY, this.lookZ);
    if (Math.abs(camera.fov - this.fov) > 0.01) {
      camera.fov = this.fov;
      camera.updateProjectionMatrix();
    }
    return camera;
  }
}

export class ChaseCamera {
  constructor(camera) {
    this.cam = camera;
    this.pos = new THREE.Vector3();
    this.look = new THREE.Vector3();
    this.lookV = new THREE.Vector3();
    this.fov = 56;
    this.trauma = 0;
    this.aim = null;
    this.aimW = 0;
    this.air = null;
    this.raise = 0;
    this.fovAdd = 0;
    this.cols = null;
    this.noClip = false;
    this.rollTilt = 0;
    this.dodge = { n: 0, max: 0, r: null, x: null, z: null };
    this.plan = null;
    this._surfaceAt = surfaceAt;
    this.reset = true;
    this.time = 0;
    this.boom = 8.7;
    this.reducedMotion = false;
    // feel layer: pure channels + the 1.4.0 trauma state (kept for API parity)
    this.feel = new FeelFeedback();
    this.prevTrauma = 0;
    this.prevSpeed = 0;
    this.boost = 0;                 // optional external boost channel (vehicle.boost wins)
    this.hardStop = Infinity;       // collider-derived boom cap (1.4.0 field)
    this.wallStop = Infinity;       // same cap, used to keep recoil out of walls
    this._body = { x: 0, y: 0, z: 0 }; // reused vehicle view for clearance(), no per-frame alloc
    const iw = num(globalThis.innerWidth, 1280), ih = num(globalThis.innerHeight, 720);
    camera.aspect = iw / ih;
    camera.updateProjectionMatrix();
  }
  setColliders(list) { this.cols = list; }
  setSurface(fn) { this._surfaceAt = fn; }
  snapTo(p) { this.pos.copy(p); this.reset = true; }

  // Pull in along the sight line rather than shoving the camera to the
  // opposite side of a silo. A shoulder around each obstacle anticipates the
  // contact. Clearing a wall releases the boom more slowly than it closes.
  clearance(vehicle, bx, bz, length) {
    const d = this.dodge;
    d.n = 0; d.max = 0; d.x = null; d.z = null; d.r = null;
    this.hardStop = length;
    this.wallStop = Infinity;
    if (!this.cols || this.noClip) return length;
    let limit = length;
    for (const c of this.cols) {
      if (c.top !== undefined && c.top < vehicle.y + 1.5) continue;
      const dx = vehicle.x - c.x, dz = vehicle.z - c.z;
      const r = c.r + .24;
      const shoulder = c.r < .76 ? .7 : 1.85;
      const reach = length + r + shoulder;
      if (Math.abs(dx) > reach || Math.abs(dz) > reach) continue;
      const along = dx * bx + dz * bz;
      if (along <= 0 || along > reach) continue;
      // Thin posts and low rubble rarely occlude the chase view, so
      // dodge them only when the actual lens would go inside one.
      const lateral = Math.abs(dx * bz - dz * bx);
      if (lateral > r + shoulder) continue;
      if (c.r < .76 && along < length - r - .6) continue;
      const near = along - Math.sqrt(Math.max(0, r * r - lateral * lateral));
      if (lateral < r) {
        this.hardStop = Math.min(this.hardStop, near);
        this.wallStop = Math.min(this.wallStop, near);
      }
      // A tangent to a circle has unbounded slope. Follow a shallower
      // parabolic envelope inside the keep-out disc and ease toward the
      // normal boom length over its shoulder before reaching that tangent.
      const soft = along - r + .29 * Math.min(r, lateral * lateral / r);
      const fade = clamp((lateral - r) / shoulder, 0, 1);
      const candidate = lerp(soft - .22, length, fade * fade * (3 - 2 * fade));
      if (candidate >= limit) continue;
      limit = candidate;
      d.n += 1; d.max = length - limit; d.r = c.r; d.x = c.x; d.z = c.z;
    }
    return Math.max(1.1, limit);
  }

  update(dt, vehicle, speed, traumaAdd) {
    dt = num(dt, 0);
    if (dt < 0) dt = 0;
    if (dt > 0.25) dt = 0.25;
    this.time += dt;
    if (!vehicle) vehicle = EMPTY;
    const vx = num(vehicle.x, 0), vy = num(vehicle.y, 0), vz = num(vehicle.z, 0);
    const yawIn = num(vehicle.yaw, 0);
    const lateral = num(vehicle.lateral, 0);
    const sp = Math.max(0, num(speed, 0));
    const tIn = Math.max(0, num(traumaAdd, 0));
    // Interpolate in the car's frame, never in world space. The old chase
    // filter let the car run away from the lens, then jumped on hard stops.
    const jump = this.reset || !Number.isFinite(this.lastX) || Math.hypot(vx - this.lastX, vz - this.lastZ) > 4;
    this.lastX = vx;
    this.lastZ = vz;
    // Impact spike before the 1.4.0 trauma decay: a real hit is a sudden jump in
    // trauma, while storm buffeting arrives as a slow, capped wobble (≤0.34).
    const spike = Math.max(0, tIn - this.prevTrauma);
    this.prevTrauma = tIn;
    this.trauma = Math.max(0, Math.max(this.trauma, tIn) - dt * 1.2);

    // Feed the pure feel envelopes (exact exponential steps).
    let boostT = clamp01(num(vehicle.boost !== undefined ? vehicle.boost : this.boost, 0));
    if (vehicle.boost === undefined && boostT === 0 && !jump && dt > 0) {
      const accel = (sp - this.prevSpeed) / dt;
      const stock = FEEL.sprintAccelBase * Math.max(0, 1 - sp * FEEL.sprintAccelInv) + FEEL.sprintAccelMargin;
      if (accel > stock) boostT = clamp01((accel - stock) / FEEL.sprintAccelSpan);
    }
    this.prevSpeed = sp;
    let driftT;
    if (vehicle.drift !== undefined) driftT = clamp01(num(vehicle.drift, 0));
    else {
      driftT = clamp01((Math.abs(lateral) - FEEL.driftEnter) / (FEEL.driftFull - FEEL.driftEnter))
        * clamp01((sp - FEEL.driftMinSpeed) / 2.5);
      if (vehicle.drifting === true) driftT = Math.max(driftT, 0.35);
    }
    const stormRaw = vehicle.storm !== undefined ? vehicle.storm
      : vehicle.windSoft !== undefined ? vehicle.windSoft
      : (tIn - FEEL.stormLo) / (FEEL.stormHi - FEEL.stormLo);
    const stormT = clamp01(num(stormRaw, 0));
    let hitIn = 0;
    if (!jump) {
      if (spike > FEEL.hitSpikeMin) hitIn = Math.min(1, (spike - FEEL.hitSpikeMin) * FEEL.hitSpikeGain);
      const imp = num(vehicle.impact, 0);
      if (imp > 0) hitIn = Math.min(1, Math.max(hitIn, imp * FEEL.hitImpactGain));
    }
    if (jump) this.feel.reset();
    else this.feel.step(dt, boostT, driftT, stormT, 0, hitIn);
    const boost = this.feel.boost, drift = this.feel.drift, storm = this.feel.storm;
    const calm = this.reducedMotion;
    const kF = calm ? FEEL.calmScale : 1;   // lens/pose offsets keep a little
    const kM = calm ? 0 : 1;                // shake, sway, recoil and lean vanish

    // A docked pickup settles into a three-quarter view facing its depot.
    const dock = this.dockYaw != null;
    const adjust = dock ? clamp(shortest(this.dockYaw - yawIn), -1.06, 1.06) : 0;
    const yaw = yawIn + (calm ? 0 : adjust);
    this.dockMix = jump || calm ? +dock : damp(this.dockMix || 0, +dock, dock ? 4 : 9, dt);
    const stiff = calm ? 13 : dock ? 3.8 : 8.6;
    if (jump) {
      this.heading = yaw;
      this.height = vy;
      this.driveFov = 56;
    }
    const lag = shortest(yaw - this.heading);
    this.heading += lag * (1 - Math.exp(-stiff * dt));
    this.height = damp(this.height, vy, 15, dt);
    const bx = Math.sin(this.heading), bz = Math.cos(this.heading);
    const aimYaw = this.heading + shortest(yaw - this.heading) * .43;
    const travel = clamp(sp, 0, 28);
    const desiredFov = 56 + travel * (calm ? FEEL.calmSpeedFov : FEEL.speedFov)
      + boost * FEEL.boostFov * kF
      + drift * FEEL.driftFov * kF
      - storm * FEEL.stormFov * kF;
    this.driveFov = damp(this.driveFov, desiredFov, this.driveFov > desiredFov ? 7 : 4.5, dt);
    const arm = Math.max(FEEL.armMin,
      FEEL.armBase - (this.driveFov - 56) * FEEL.armFovK
      - boost * FEEL.boostTuck - drift * FEEL.driftTuck);
    this._body.x = vx; this._body.y = vy; this._body.z = vz;
    const limit = this.clearance(this._body, bx, bz, arm);
    this.boom = jump ? limit : damp(this.boom, limit, this.boom > limit ? 26 : 5, dt);
    this.boom = Math.max(1.1, Math.min(this.boom, this.hardStop));
    // Recoil pushes the lens back along the sight line; a wall still wins.
    const recoil = this.feel.recoil * kM;
    let back = this.boom + recoil;
    if (back > this.wallStop) back = Math.max(this.boom, this.wallStop);
    const arc = this.boom / arm;
    const la = (4.23 - 3.42 * this.dockMix + travel * .067
      + boost * FEEL.boostLead + drift * FEEL.driftLead) * arc;
    // As a wall shortens the arm, pitch over the rover instead of zooming
    // into its aerial. This keeps manoeuvring room in the picture.
    const up = 4.03 - .72 * this.dockMix + 5.3 * (1 - arc) + this.raise
      + boost * FEEL.boostLift * kF;
    // Drift leans the camera into the slide and looks where the rover is going;
    // a front sways the whole rig on two slow incommensurate periods.
    const rightX = Math.cos(this.heading), rightZ = -Math.sin(this.heading);
    const slideSign = lateral > 0 ? 1 : lateral < 0 ? -1 : 0;
    const swayPhase = this.time * FEEL.stormSwayHz + Math.sin(this.time * FEEL.stormSwayMod) * 1.3;
    const sway = Math.sin(swayPhase) * FEEL.stormSway * storm * kM;
    const side = drift * slideSign * FEEL.driftSwing * kM + sway;
    const tx = vx - bx * back + rightX * side;
    const tz = vz - bz * back + rightZ * side;
    let ty = this.height + up;
    if (this._surfaceAt) {
      ty = Math.max(ty, this._surfaceAt(tx, tz) + 1.35,
        this._surfaceAt((tx + vx) / 2, (tz + vz) / 2) + 1.7);
    }
    const plan = this.plan || (this.plan = {
      back: 0, up: 0, la: 0, stiff: 0, lag: 0, boost: 0, drift: 0, storm: 0, recoil: 0,
    });
    plan.back = back; plan.up = up; plan.la = la; plan.stiff = stiff; plan.lag = lag;
    plan.boost = boost; plan.drift = drift; plan.storm = storm; plan.recoil = recoil;
    this.pos.set(tx, ty, tz);
    const slideYaw = clamp(lateral * FEEL.driftYaw, -FEEL.driftYawMax, FEEL.driftYawMax) * drift * kM;
    const aimFinal = aimYaw + slideYaw;
    this.look.set(
      vx + Math.sin(aimFinal) * la + rightX * sway * FEEL.stormLead,
      this.height + 1.36 - .58 * this.dockMix - recoil * FEEL.hitLookDip,
      vz + Math.cos(aimFinal) * la + rightZ * sway * FEEL.stormLead);
    if (this.inspect) {
      this.look.x += (this.inspect.x - vx) * .38 * this.inspectMix;
      this.look.z += (this.inspect.z - vz) * .38 * this.inspectMix;
    }
    if (this.air) {
      const { x, y, z, w } = this.air;
      this.pos.x = lerp(tx, x, w);
      this.pos.y = lerp(ty, y, w);
      this.pos.z = lerp(tz, z, w);
    }
    if (this.aim && this.aimW > .001) this.look.lerp(this.aim, this.aimW);
    if (jump || (!this.air && !this.aim)) this.lookV.copy(this.look);
    else this.lookV.lerp(this.look, 1 - Math.exp(-9 * dt));

    // Trauma shake: 1.4.0's two frequencies plus one incommensurate harmonic,
    // and a skid floor so full lock drift reads through the lens. `s` is squared
    // trauma — small buffets stay calm, real hits shake hard.
    const sBase = Math.max(this.trauma, drift * FEEL.driftShake * kM);
    const s = calm ? 0 : sBase * sBase;
    const sx = (Math.sin(this.time * FEEL.shakeFreqX)
      + FEEL.shakeHarmonic * Math.sin(this.time * FEEL.shakeFreqX2 + 1.1)) * FEEL.shakeX * s;
    const sy = (Math.sin(this.time * FEEL.shakeFreqY)
      + FEEL.shakeHarmonic * Math.sin(this.time * FEEL.shakeFreqY2 + 0.4)) * FEEL.shakeY * s;
    this.cam.position.set(this.pos.x + sx, this.pos.y + sy, this.pos.z);
    const rollBase = clamp(lateral * .003, -.025, .025);
    const rollDrift = clamp(lateral * FEEL.driftRoll, -FEEL.driftRollMax, FEEL.driftRollMax) * drift * kM;
    const rollStorm = Math.sin(this.time * FEEL.stormRollHz + .5) * FEEL.stormRoll * storm * kM;
    const rollShake = Math.sin(this.time * FEEL.shakeRollHz + .8) * FEEL.shakeRoll * s;
    const rollHit = clamp(this.feel.recoilV * FEEL.hitRollKick, -FEEL.hitRollMax, FEEL.hitRollMax) * kM;
    this.rollTilt = calm || this.air ? 0 : clamp(rollBase + rollDrift + rollStorm + rollShake + rollHit, -.09, .09);
    this.cam.up.set(bz * this.rollTilt, 1, -bx * this.rollTilt).normalize();
    this.cam.lookAt(this.lookV.x + sx * .35, this.lookV.y + sy * .35, this.lookV.z);
    this.fov = this.driveFov + this.fovAdd;
    if (Math.abs(this.cam.fov - this.fov) > .01) {
      this.cam.fov = this.fov;
      this.cam.updateProjectionMatrix();
    }
    this.reset = false;
  }
}
