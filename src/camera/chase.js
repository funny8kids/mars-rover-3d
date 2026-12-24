import * as THREE from 'three';
import { surfaceAt } from '../world/height.js';

const { clamp, damp, lerp } = THREE.MathUtils;
const shortest = a => Math.atan2(Math.sin(a), Math.cos(a));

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
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  }
  setColliders(list) { this.cols = list; }
  setSurface(fn) { this._surfaceAt = fn; }
  snapTo(p) { this.pos.copy(p); this.reset = true; }

  // Pull in along the sight line rather than shoving the camera to the
  // opposite side of a silo. A shoulder around each obstacle anticipates the
  // contact. Clearing a wall releases the boom more slowly than it closes.
  clearance(vehicle, bx, bz, length) {
    Object.assign(this.dodge, {n:0, max:0, x:null, z:null, r:null});
    this.hardStop = length;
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
      if (lateral < r) this.hardStop = Math.min(this.hardStop, near);
      // A tangent to a circle has unbounded slope. Follow a shallower
      // parabolic envelope inside the keep-out disc and ease toward the
      // normal boom length over its shoulder before reaching that tangent.
      const soft = along - r + .29 * Math.min(r, lateral * lateral / r);
      const fade = clamp((lateral - r) / shoulder, 0, 1);
      const candidate = lerp(soft - .22, length, fade * fade * (3 - 2 * fade));
      if (candidate >= limit) continue;
      limit = candidate;
      Object.assign(this.dodge, {n:this.dodge.n + 1, max:length-limit, r:c.r, x:c.x, z:c.z});
    }
    return Math.max(1.1, limit);
  }

  update(dt, vehicle, speed, traumaAdd) {
    this.time += dt;
    this.trauma = Math.max(0, Math.max(this.trauma, traumaAdd || 0) - dt * 1.2);
    // Interpolate in the car's frame, never in world space. The old chase
    // filter let the car run away from the lens, then jumped on hard stops.
    const jump = this.reset || Math.hypot(vehicle.x - this.lastX, vehicle.z - this.lastZ) > 4;
    this.lastX = vehicle.x;
    this.lastZ = vehicle.z;
    // A docked pickup settles into a three-quarter view facing its depot.
    const dock = this.dockYaw!=null;
    const adjust = dock ? clamp(shortest(this.dockYaw-vehicle.yaw),-1.06,1.06) : 0;
    const yaw = vehicle.yaw + (this.reducedMotion ? 0 : adjust);
    this.dockMix = jump || this.reducedMotion ? +dock : damp(this.dockMix||0,+dock,dock?4:9,dt);
    const stiff = this.reducedMotion ? 13 : dock ? 3.8 : 8.6;
    if (jump) {
      this.heading = yaw;
      this.height = vehicle.y;
      this.driveFov = 56;
    }
    const lag = shortest(yaw - this.heading);
    this.heading += lag * (1 - Math.exp(-stiff * dt));
    this.height = damp(this.height, vehicle.y, 15, dt);
    const bx = Math.sin(this.heading), bz = Math.cos(this.heading);
    const aimYaw = this.heading + shortest(yaw - this.heading) * .43;
    const travel = clamp(speed, 0, 28);
    const desiredFov = 56 + travel * (this.reducedMotion ? .12 : .42);
    this.driveFov = damp(this.driveFov, desiredFov, this.driveFov > desiredFov ? 7 : 4.5, dt);
    const arm = 8.7 - (this.driveFov - 56) * .045;
    const limit = this.clearance(vehicle, bx, bz, arm);
    this.boom = jump ? limit : damp(this.boom, limit, this.boom > limit ? 26 : 5, dt);
    this.boom = Math.max(1.1, Math.min(this.boom, this.hardStop));
    const back = this.boom, arc = back / arm;
    const la = (4.23 - 3.42*this.dockMix + travel * .067) * arc;
    // As a wall shortens the arm, pitch over the rover instead of zooming
    // into its aerial. This keeps manoeuvring room in the picture.
    const up = 4.03 - .72*this.dockMix + 5.3 * (1 - arc) + this.raise;
    const tx = vehicle.x - bx * back, tz = vehicle.z - bz * back;
    let ty = this.height + up;
    if (this._surfaceAt) {
      ty = Math.max(ty, this._surfaceAt(tx, tz) + 1.35,
        this._surfaceAt((tx + vehicle.x) / 2, (tz + vehicle.z) / 2) + 1.7);
    }
    this.plan = { back, up, la, stiff, lag };
    this.pos.set(tx, ty, tz);
    this.look.set(vehicle.x + Math.sin(aimYaw)*la, this.height + 1.36 - .58*this.dockMix, vehicle.z + Math.cos(aimYaw)*la);
    if(this.inspect){
      this.look.x+=(this.inspect.x-vehicle.x)*.38*this.inspectMix;
      this.look.z+=(this.inspect.z-vehicle.z)*.38*this.inspectMix;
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

    const s = this.reducedMotion ? 0 : this.trauma * this.trauma;
    const sx = Math.sin(this.time * 45) * .135 * s;
    const sy = Math.sin(this.time * 58) * .155 * s;
    this.cam.position.set(this.pos.x + sx, this.pos.y + sy, this.pos.z);
    this.rollTilt = this.reducedMotion || this.air ? 0 : clamp((vehicle.lateral || 0) * .003, -.025, .025);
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
