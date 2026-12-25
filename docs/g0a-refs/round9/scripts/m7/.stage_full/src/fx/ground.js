import { platformAt, RIDE } from '../vehicle/physics.js';
import { roadAt, surfaceType } from '../world/height.js';

const loose = { paved: .06, rock: .38, dirt: .72, sand: 1 };
const saturate = v => Math.min(1, Math.max(0, v));

// Fractional emission keeps the same mass per metre at 30 and 144 Hz.
function seeds(pool, quantity) {
  const total = (pool.carry || 0) + quantity;
  pool.carry = total % 1;
  return Math.floor(total);
}

export function emitLeak(fx, dt, p) {
  const n = seeds(fx.steam, dt * 86 * Math.sqrt(fx.steam.count / 500));
  for (let i = 0; i < n; i++) {
    const jet = Math.random();
    fx.steam.emit(p.x, p.y + (Math.random() - .5) * .16, p.z + (Math.random() - .5) * .18,
      3.5 + jet * 3.2, 1.4 + Math.random() * 2.4, (Math.random() - .5) * 2.3,
      1.32 + Math.random() * 1.24, .51 + Math.random() * .67);
  }
}

const contact = new WeakMap();
export function updateGroundFX(dt, fx, skids, track, car, input, boost, sky, colliders) {
  let floor = contact.get(fx);
  if (!floor || floor.source !== colliders) {
    const ramps = (colliders || []).filter(c => c.floor !== undefined);
    floor = { source: colliders, at: (x, z) => platformAt(ramps, x, z) };
    contact.set(fx, floor);
  }
  const road = car.onFloor || roadAt(car.x, car.z) > .5 ? 'paved' : surfaceType(car.x, car.z);
  const soil = saturate(loose[road] + car.windSoft * .5);
  const slip = Math.abs(car.lateral) + input.drift * 3 + saturate(-car.longAcc / 20) * 1.2;
  const skid = saturate((slip - 1.2) / 5);
  skids.update(dt, track, slip, car.yaw, car.grounded, soil, floor.at);
  fx.dust.floorAt = fx.driftSmoke.floorAt = floor.at;

  for (const pool of [fx.dust, fx.driftSmoke, fx.grit, fx.steam, fx.salt, fx.susp, fx.haze]) {
    if (!pool?.mat.uniforms.uNight) continue;
    pool.mat.uniforms.uNight.value = sky.nightF;
    pool.mat.uniforms.uSun.value.copy(sky.sunDir);
  }
  if (fx.grit) {
    fx.grit.floorAt = floor.at;
    fx.grit.update(dt);
  }
  if (!car.grounded || !track.length) return;
  const speed = car.speed;
  const impact = saturate((car.impact - 3) / 9);
  if (speed < 1.2 && !impact) return;

  const dx = Math.sin(car.yaw), dz = Math.cos(car.yaw);
  const forward = car.vx * dx + car.vz * dz >= 0 ? 1 : -1;
  const scale = Math.sqrt(fx.dust.count / 700);
  const driven = speed * Math.min(dt, .08) * scale;
  const power = saturate(speed / 18);
  const n = seeds(fx.dust, driven * (.55 + soil * 8.8 + 1.4 * boost) + impact * 16);
  const m = seeds(fx.driftSmoke, driven * skid * (7.3 + soil * 2.4));
  const chips = fx.grit ? seeds(fx.grit, driven * (.3 + soil * 5.3 + skid * 3 + boost) + impact * 23) : 0;
  for (let i = 0; i < n + m + chips; i++) {
    const spray = i >= n && i < n + m;
    // Mostly the trailing bogie. The leading tyres lift a smaller shoulder of dust.
    const side = Math.random() < .5 ? 1 : -1;
    const lastAxle = track.length/2-1;
    const row = !spray && lastAxle>1 && Math.random()<.34 ? 1 : forward===1 ? lastAxle : 0;
    const wheel = track[row * 2 + (side > 0 ? 1 : 0)];
    if (!wheel || wheel.y - RIDE > floor.at(wheel.x, wheel.z) + .13) continue;
    const between = Math.random() * Math.min(.065, dt);
    const spread = (Math.random() - .5) * .35;
    const x = wheel.x - car.vx * between + dz * spread - dx * .19 * forward;
    const z = wheel.z - car.vz * between - dx * spread - dz * .19 * forward;
    const y = floor.at(x, z) + .12;
    const out = side * (.31 + Math.random() * (1 + power + skid * 1.8 + impact * 3));
    const kick = .035 + Math.random() * (.14 + skid * .17);
    const vx = dz * out - car.vx * kick, vz = -dx * out - car.vz * kick;
    if (i < n) {
      fx.dust.emit(x, y, z, vx, .48 + Math.random() * (.72 + soil + impact), vz,
        .68 + Math.random() * .64 + soil * .46, 1.5 + Math.random() * (1.3 + soil * 1.9));
    } else if (spray) {
      fx.driftSmoke.emit(x, y, z, vx, 1.19 + Math.random() * 1.71, vz,
        1.25 + Math.random() * .93, 2.2 + Math.random() * 2.1);
    } else {
      fx.grit.emit(x, y, z, vx * 1.4, .36 + Math.random() * (1.3 + impact), vz * 1.4,
        .42 + Math.random() * .66, .045 + Math.random() * .096);
    }
  }
}
