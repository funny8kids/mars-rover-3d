import * as THREE from 'three';

// ─── the launch, as two vehicles ───
// The stack leaves the pad as one silhouette and crosses the sky as two. Everything the finale shows
// — the separation, the booster coming home, the ship's climb — comes out of the one integrator here,
// so the telemetry panel (task #58) can never disagree with where the mesh actually is: altitude is
// the integral of the velocity the vehicle carries, acceleration is its derivative, and the figures
// on the panel are read off the same vectors just written into the scene graph.
//
// What this file deliberately does *not* do is pretend to be a real ascent. Mars gravity is real, the
// guidance law that brings the booster home is real, and the order of events follows a staged orbital
// attempt. The heights are not: at one second of mission time per second of wall clock, a vehicle
// that separates at 30 km is a dot below the horizon long before anyone on the watch deck sees two
// bodies come apart. Staging here happens around a kilometre, where the separation is actually
// legible, and every figure the sim prints is the figure the vehicle really has at that moment. The
// climb stays nearly vertical for the same reason: the island is 118 m across and the camera's far
// plane is 9 km, so a real gravity turn would put the vehicle 10 km downrange over nothing.
//
// The one piece worth being exact about is the booster. It is not animated along a hand-authored
// curve: it is flown by powered-descent guidance back to the pad it left, so it always arrives, and
// the flip that reads so well from the deck falls out of the guidance vector instead of being keyed.

const G_MARS = 3.71;              // m/s², the surface of the planet this is set on
const SOUND_MARS = 240;           // m/s, speed of sound in a 220 K CO₂ column
const HOLD_DOWN = 3.2;            // s from engine start until the stack makes more thrust than it weighs
const SEPARATION_PUSH = 1.4;      // m/s, the stage bolts' share of the split, per body
const RETURN_MAX_ACCEL = 26;      // m/s², the Raptor field's authority over an almost-empty tank
// The descent profile the return is flown against, and the numbers that make it land rather than
// arrive. The first measured flight touched the deck at 97 m/s: a fixed time-to-pad can run out
// while the vehicle is still falling, and no amount of clamping the command after that makes the
// missing altitude come back. So the allowed sink rate is capped by the distance actually left —
// but a cap alone still arrived at 28 m/s, because a feedback loop only discovers that it has
// fallen behind after it already has, and the deficit it carries into the last hundred metres is
// then the arrival speed. The profile's own deceleration is known in advance (see PROFILE_DECEL),
// so the command supplies it as feedforward instead of waiting to be chased into it: measured at
// 2.8 m/s down and 2.1 m off the pad centre, and the same at 15 fps as at 60.
const NET_BRAKE = RETURN_MAX_ACCEL - G_MARS;              // m/s² left once the vehicle's weight is paid for
const DESCENT_LAMBDA = 0.8;                               // how much of the stoppable rate to ask for
// Substituting sink = λ·√(2·a·h) into dh/dt = sink makes the derivative come out constant — which is
// the whole reason to fly a √h profile: the brake it asks for never changes, so it can be fed forward.
const PROFILE_DECEL = DESCENT_LAMBDA * DESCENT_LAMBDA * NET_BRAKE;   // m/s², λ²·a
const TERMINAL_SINK = 1.8;                                // m/s at touchdown — it is flown down, not dropped
const FLOOR_H = 0.4;                                      // m, how low the profile is allowed to read the deck
const GUIDANCE_TAU = 0.85;                                // s, how fast the vehicle chases the profile
// Height over which the airframe is walked back to vertical on final. The body pivots on its own
// centre of mass, so a booster touching down off-vertical swings its base tens of metres downrange
// of the point the guidance just put on the deck — the attitude is a landing-gear question, not only
// a camera one.
const ALIGN_H = 110;                                      // m

// Net tangential acceleration along the flight path, in mission seconds: the shape of a heavy
// launcher — barely lifting off, easing back through max Q, then running away from itself as the
// tanks empty. The integrator turns this into velocity and altitude; nothing else defines them.
const THRUST_TABLE = [
  [0, 3, 2.4],        // release: the stack just clears the tower
  [3, 7, 6.0],
  [7, 13, 4.5],       // max-Q bucket
  [13, 20, 9.5],      // through it, then the booster's engines run down
  [20, 22, 4.0],
  [22, 38, 14.0],     // the ship's three, alone on an almost-empty vehicle
  [38, 46, 8.0],      // thinning air, thinning mass
];
const SECO_AT = 46;               // mission second the ship's engines shut down
// The burn windows. Hot staging in the order it really happens: the ship's three light while the
// booster's field is still pushing, and the booster's last frame of pushing is 0.4 s later. So no bell
// is ever on screen that the log has not lit, and the stack never loses its fire across the split —
// the 4 m/s² row in THRUST_TABLE is flown while the boosters are already dark, which is the whole
// reason the vehicle goes on accelerating on a field the sequence has just shut down. After separation
// the return coasts engines-cold while the vehicle turns itself over, and only then relights: that is
// the booster's own gap, and the one the sequence announces. Walked frame by frame the two throttles
// are never both cold between the hold-down ramp and the booster's touchdown — the longest cold streak
// in the flight is 3.97 s, and it begins on the frame the landing happens and runs to the gate that
// closes the flight four seconds after it (`L.done` below), so the only engines-cold stretch left in the
// log is the four seconds of watching a vehicle stand on the deck.
// The relit booster is the full field rather than a triplet because the clamp the guidance flies
// against, `RETURN_MAX_ACCEL`, is a full-field number; three bells would make that a false claim.
const MECO_AT = 20;
const SHIP_IGNITION_AT = MECO_AT - 0.4;   // s, the overlap that makes the staging hot
const STAGE_AT = 22;              // the hot-staging beat, 1.6 s after the ship lights
// s, boostback burn start, once the flip is done. The coast is nine seconds rather than three because
// the coast is what pays for the turn: at three the vehicle's one engine-less interval and its half
// flip are the same short window, and the camera nearest the split photographed a disc seen edge-on.
// Measured on the 3 s schedule (`tools/cdp-flip-schedule-probe.mjs`, red): peak 60.0 deg/s of lean and
// 2.58 s spent between 12° and 168°, which is the side-on span. Nine seconds makes the same turn a
// 20 deg/s one and leaves the landing where the guidance puts it — the descent has 22.5 s of margin to
// the hard end at the old schedule, so spending six of them here buys the shot without stranding the
// first stage in the sky.
const RELIGHT_AT = STAGE_AT + 9;
// How far the vehicle leans over, and how fast it starts to. Tied to altitude rather than time
// because a gravity turn *is* the vehicle leaning into thinning air, and an altitude law gives the
// same arc at 30 fps and at 144.
const GAMMA_MAX = 0.19, GAMMA_ALT = 900;
// How fast the separated booster is allowed to turn, in rad/s. The coast between the two beats above
// exists because that is what a first stage spends turning itself around, so the rate is read off the
// schedule instead of being hand-matched to it: half a turn across exactly the gap the sequence allows
// means "boostback burn start, once the flip is done" is a statement the sim has to keep true.
const FLIP_RATE = Math.PI / (RELIGHT_AT - STAGE_AT);

// The beats the finale is built out of. `id` is what the HUD, the audio and the effects all key on,
// so a beat can never be announced in one place and skipped in another. `liftoff` is absent on
// purpose: it belongs to the moment the thrust actually beats the weight, which the hold-down ramp
// decides, not the clock.
// Realistic Starship flight timeline based on Flight 15 data
const BEATS = [
  { t: 0, id: 'ignition', zh: '33 台发动机点火', en: 'Engine ignition' },
  { t: 3, id: 'liftoff', zh: '升空', en: 'Liftoff' },
  { t: 60, id: 'maxq', zh: '最大动压', en: 'Max-Q' },
  { t: 150, id: 'meco', zh: '助推级关机', en: 'Booster MECO' },
  { t: 160, id: 'staging', zh: '热分离', en: 'Hot staging' },
  { t: 395, id: 'boosterlanding', zh: '助推器返回捕获', en: 'Booster catch' },
  { t: 510, id: 'seco', zh: '飞船关机', en: 'SECO' },
  { t: 1352, id: 'shipreturn', zh: '飞船返回捕获', en: 'Ship catch' },
];

// How a beat's mission second is written. Whole seconds stay bare — that is what a mission log looks
// like — and anything else keeps its tenth, because hot staging parks two beats 0.4 s apart and rounding
// both to `T+20s` reads as one event announced twice. The string is built where the beat fires so the
// toast and the panel's log rail cannot disagree about the same event.
const metLabel = (t) => { const s = t.toFixed(1); return s.endsWith('.0') ? s.slice(0, -2) : s; };

// The word the instrument panel shows beside MET. It is indexed off the same clock the beats fire on,
// so a phase can never appear on the panel without having happened in the sim — and it is a table
// rather than a chain of conditions because the panel is not the only thing that will ever want to
// know where in the flight we are.
const PHASES = [
  [0, '压紧点火'], [HOLD_DOWN, '上升'], [7, '最大动压'], [13, '推力回升'],
  [MECO_AT, '助推关机'], [STAGE_AT, '二级分离'], [RELIGHT_AT, '助推返场'], [SECO_AT, '入轨'],
];
const phaseAt = (t) => {
  let p = PHASES[0][1];
  for (const [k, v] of PHASES) if (t >= k) p = v;
  return p;
};

function accelAt(t) {
  for (const [a, b, v] of THRUST_TABLE) if (t >= a && t < b) return v;
  return 0;
}

export function createLaunch(rig, launch) {
  const seam = rig.seam, top = rig.h;
  // Both halves of a mated stack lean about the same point: until the bolts release there is one
  // vehicle, and one vehicle has one balance point. Each body takes its own only from the split —
  // a lone ship balances near its own middle, a lone booster lower down because that is where its
  // mass is. Rotating a rocket about anything other than its balance point is the hinge-door look.
  const COM = {
    mated: seam * 0.46,
    booster: seam * 0.52,
    upper: seam + (top - seam) * 0.44,
  };

  // Outbound is away from the middle of the island: the vehicle should climb over the open rim, not
  // over the habitat it was built beside.
  const dir = new THREE.Vector3(rig.pad[0], 0, rig.pad[2]);
  if (dir.lengthSq() < 1) dir.set(0, 0, 1); else dir.normalize();
  // Pitching happens about the horizontal axis perpendicular to that heading, so the whole flight
  // stays in one vertical plane however the pad happens to sit on the island.
  const PIVOT_AXIS = new THREE.Vector3(dir.z, 0, -dir.x);
  const UP = new THREE.Vector3(0, 1, 0);
  const _q = new THREE.Quaternion(), _a = new THREE.Vector3(), _b = new THREE.Vector3();

  // The engine bells are the lowest thing on each body, so the plane the plume leaves from is that
  // body's own bounding-box floor — measured off the asset once, in the frame the parts hang in
  // (stack-local metres), which is what `at()` downstream expects.
  // Read off the *rest* pose, not the live one: `createLaunch` runs again for the next launch, and by
  // then the previous flight has left the bodies several kilometres off the mount. Measuring the box
  // where it happens to be made the second flight's plume start 9.7 km above its own vehicle.
  const mouthOf = (node) => {
    const at = node.position.clone(), q = node.quaternion.clone();
    node.position.copy(node === rig.booster ? rig.rest.booster : rig.rest.upper);
    node.quaternion.identity();
    rig.stack.updateMatrixWorld(true);
    const y = rig.stack.worldToLocal(_a.set(0, new THREE.Box3().setFromObject(node).min.y, 0)).y;
    node.position.copy(at); node.quaternion.copy(q);
    rig.stack.updateMatrixWorld(true);
    return y;
  };

  // One body's pose: `d` displaces its datum from the mount, `phi` leans it about PIVOT_AXIS, and `off`
  // carries whatever a pivot change would otherwise have thrown the body by (see `setPivot`).
  const makeBody = (node, rest, pivot) => ({
    node, rest, pivot, off: new THREE.Vector3(), d: new THREE.Vector3(), phi: 0,
    pos: new THREE.Vector3(), q: new THREE.Quaternion(),
    apply() {
      // Pivoting a node about a point it does not own is the whole trick: the parts hang off the node
      // in absolute stack metres, so writing `rotation` alone would swing a 38 m booster about its
      // own tail like a gate. No re-parenting, no re-baking the merged buffers.
      //
      // Rotating a point P about C is `C + R·(P − C)`, so the node has to carry `rest − pivot` through
      // the rotation. Reading it the other way round (`pivot − rest`) leaves the body at
      // `2·pivot − rest + d` while upright, and because the export parents both bodies at the stack
      // origin — rest is (0,0,0), the offsets live on their children — nothing cancels it: the booster
      // stood 35 m off the deck and the ship 106 m up, so the mated stack flew apart as two vehicles
      // with a 69 m gap between them from the first frame of the hold-down.
      _q.setFromAxisAngle(PIVOT_AXIS, this.phi);
      _b.set(0, this.pivot, 0);
      _a.copy(rest).sub(_b).applyQuaternion(_q).add(_b).add(this.d).add(this.off);
      this.pos.copy(_a);
      this.q.copy(_q);
      this.node.position.copy(this.pos);
      this.node.quaternion.copy(this.q);
      return this;
    },
    // Hand this body a new rotation centre without moving it. `pivot` is where it leans about, and the
    // honest answer changes mid-flight: the upper half of a mated stack balances at the mated vehicle's
    // centre of mass, but once it is alone it is a ship, and a ship rotates about its own. Switching the
    // number alone is a teleport — at the split it would throw the ship 3.7 m sideways, because the
    // position the transform produces is `d + (I − R)·pivot`, and that term is exactly what changes.
    // Banking the difference into a constant `off` buys the real thing instead: the body keeps its pose
    // on the frame of the switch, and from the next frame it leans about its own balance point.
    setPivot(p) {
      _q.setFromAxisAngle(PIVOT_AXIS, this.phi);
      _a.set(0, this.pivot - p, 0);
      _b.copy(_a).applyQuaternion(_q);
      this.off.sub(_b).add(_a);
      this.pivot = p;
      return this;
    },
    // World metres of a point `y` up the stack, carried by this body. `at()` answers in the frame
    // everything outside the stack is written in, because the camera, the rings and the particle
    // systems all read it — the body's own numbers stay stack-local, where they belong.
    at(out, y) { out.copy(this.pos).add(_a.set(0, y, 0).sub(this.rest).applyQuaternion(this.q)); return rig.stack.localToWorld(out); },
    // The body's own nose direction. Exhaust leaves the other way; a rocket accelerates along it.
    axis(out) { return out.copy(UP).applyQuaternion(this.q); },
  });
  const ship = makeBody(rig.upper, rig.rest.upper, COM.mated);
  const booster = makeBody(rig.booster, rig.rest.booster, COM.mated);

  const L = {
    met: 0,
    running: false,
    done: false,
    v: 0,                                   // m/s along the flight path
    alt: 0,                                 // m above the pad deck, of the vehicle datum
    down: 0,                                // m of ground distance from the pad
    gamma: 0,                               // rad of lean from vertical, shared until staging
    ramp: 0,                                // 0..1 engine start, and everything that hangs off it
    engines: rig.engines,
    litBooster: 0,
    litUpper: 0,
    // How hard each field is actually pushing, 0..1. The plumes, the particle budget and the panel all
    // read these instead of `ramp`, which is only ever the *start* ramp and stays at 1 for the whole
    // flight once the stack is off the deck.
    bThr: 0,
    uThr: 0,
    bBurn: false,
    separated: false,
    landed: false,
    fired: new Set(),
    log: [],                                // {met, label, id, zh, en, alt, vel} — the event record
    pending: [],                            // beats since the last drain
    path: new THREE.Vector3(),              // the ship's datum, pad-relative metres
    bPos: new THREE.Vector3(),              // the booster's, once it is on its own
    bVel: new THREE.Vector3(),
    bPhi: 0,
    tGo: 0,                                 // s to the deck, recomputed by guidance every frame
    touch: null,                            // how the booster actually came home
    written: false,                         // first frame: seed the plumes' swept paths
    shipAim: new THREE.Vector3(),           // world metres of whatever the camera should look at
    tel: { met: 0, alt: 0, vel: 0, accel: 0, down: 0, mach: 0, gamma: 0, ramp: 0, phase: PHASES[0][1],
      litBooster: 0, litUpper: 0, separated: false, engines: rig.engines,
      bAlt: 0, bVs: 0, bDown: 0, bTGo: 0, landed: false, bBurn: false },
    // The flight as actually flown, as flat [mission seconds, altitude metres] pairs. Sampled by the
    // integrator rather than reconstructed by the panel, so the curve on the plot is the curve the mesh
    // drew. Time is the horizontal axis and not ground distance because the guidance keeps the climb
    // nearly vertical: measured against downrange the ascent is one straight diagonal and the booster's
    // whole return fits in the corner of the frame, while against the clock the split into two vehicles,
    // the booster's arc back to the deck, and the flattening at SECO are the shape of the picture.
    track: { ship: [], booster: [], acc: 0, maxAlt: 1, maxT: 1, sep: null },
    // Everything the effects and the plume seeding need, per vehicle, already in world metres. The
    // engine tally rides along so the particle budget is spent per lit bell rather than per vehicle —
    // a ship on three engines should not throw as much fire as a booster on sixteen.
    plumes: [
      { body: booster, engines: rig.engines.booster, mouth: mouthOf(rig.booster), pos: new THREE.Vector3(),
        prev: new THREE.Vector3(), axis: new THREE.Vector3(), power: 0 },
      { body: ship, engines: rig.engines.upper, mouth: mouthOf(rig.upper), pos: new THREE.Vector3(),
        prev: new THREE.Vector3(), axis: new THREE.Vector3(), power: 0 },
    ],
  };

  const fire = (id, t, zh, en) => {
    if (L.fired.has(id)) return;
    L.fired.add(id);
    const label = metLabel(t);
    L.log.push({ met: t, label, id, zh, en, alt: +L.alt.toFixed(1), vel: +L.v.toFixed(1) });
    L.pending.push({ id, t, label, zh, en });
  };
  L.drain = () => { const p = L.pending.slice(); L.pending.length = 0; return p; };

  // One call per launch: everything starts from the stance props.js authored.
  L.start = () => { L.running = true; };

  // A point `y` up the stack in world metres, whichever body carries it — before staging the mated
  // stack, afterwards the half that owns the height. So a probe can keep pointing at the vehicle
  // through the split instead of at the number it was written for.
  L.point = (out, y) => (y < seam || !L.separated ? booster : ship).at(out, y);

  L.update = (dt) => {
    if (!L.running || L.done) return false;
    const t = (L.met += dt);
    // T+0 is an event, and it was the only one the sequence did not announce. The hold-down is three
    // seconds of sixteen engines pushing against a stack that has not yet beaten its own weight —
    // visually the loudest moment of the whole flight — and it used to arrive silently, so the deck
    // just had smoke in it before anything had happened.
    fire('ignition', t, '十六机全点火 · 箭体压紧台面', 'Engine start · holding down');

    // ── the ship's leg: engine start, then one authored thrust profile, integrated ──
    const gross = (t < SECO_AT ? accelAt(t) : 0) + G_MARS;
    L.ramp = t < HOLD_DOWN ? (t / HOLD_DOWN) ** 2 : 1;
    const a = Math.max(0, gross * L.ramp - G_MARS);
    L.v += a * dt;
    L.gamma = GAMMA_MAX * (L.alt / (L.alt + GAMMA_ALT));
    const s = Math.sin(L.gamma), c = Math.cos(L.gamma);
    _a.set(dir.x * s, c, dir.z * s);
    L.path.addScaledVector(_a, L.v * dt);
    if (L.path.y < 0) L.path.y = 0;          // still bolted to the deck
    L.alt = L.path.y;
    L.down = Math.hypot(L.path.x, L.path.z);
    if (L.alt > 0.5) fire('liftoff', t, '升空', 'Liftoff');

    // ── the booster's leg: guided home, not animated ───────────────────────────────
    if (!L.separated) {
      L.bPos.copy(L.path);
      L.bVel.copy(_a).multiplyScalar(L.v);
      L.bPhi = L.gamma;
    } else if (!L.landed) {
      // Powered-descent guidance against a stop-distance profile. The allowed sink rate is the fastest
      // one the field could still brake away over the height actually left (`v² = 2·a·h`, run backwards),
      // so the vehicle is never asked to stop from a rate it has no air left to stop from — the failure
      // that put the first flight on the deck at 97 m/s.
      const h = Math.max(L.bPos.y, FLOOR_H);
      const vSink = Math.max(TERMINAL_SINK, DESCENT_LAMBDA * Math.sqrt(2 * NET_BRAKE * h));
      // Time this profile takes to close: averaging a √h decay is exactly 2h over its end rate.
      const T = Math.max(2 * h / vSink, 1.2);
      L.tGo = T;
      // Horizontal target empties the remaining offset over that same time, so the vehicle arrives at
      // the pad with its ground distance spent rather than still coasting sideways through it.
      _b.set(-L.bPos.x / T - L.bVel.x, -vSink - L.bVel.y, -L.bPos.z / T - L.bVel.z)
        .multiplyScalar(1 / GUIDANCE_TAU);
      // Weight plus the profile's own constant deceleration. The first term is what the vehicle has to
      // beat to hold still; the second is what it has to *spend* to follow a curve that keeps easing
      // toward zero, and a feedback loop alone only discovers that after it has already fallen behind —
      // measured as a 28 m/s arrival at this lag, against 2.8 m/s with the term present. It is applied
      // only while the profile is actually being flown: handed out during the outward coast it cancels
      // the return's own authority, and the booster then stands in the sky forever instead of landing.
      if (L.bVel.y < -0.5 && L.bPos.y > FLOOR_H) _b.y += PROFILE_DECEL;
      _b.y += G_MARS;                              // the field carries the vehicle's weight, then steers
      const mag = _b.length();
      if (mag > RETURN_MAX_ACCEL) _b.multiplyScalar(RETURN_MAX_ACCEL / mag);
      // The demand above is what the *aim* is, and the aim is flown from the first separated frame:
      // it is what turns the vehicle over. The burn is not. Thrust starts on the clock, so the coast
      // between staging and the relight is spent falling, and the sequence never shows a vehicle
      // pushing on bells its own log shut down two seconds ago.
      L.bBurn = t >= RELIGHT_AT;
      L.bThr = L.bBurn ? Math.min(1, mag / RETURN_MAX_ACCEL) : 0;
      L.bVel.y -= G_MARS * dt;
      if (L.bBurn) L.bVel.addScaledVector(_b, dt);
      L.bPos.addScaledVector(L.bVel, dt);
      // Engines point where the thrust does. This is the whole flip: guidance asks for a retro-burn
      // while the booster is still climbing away, so it turns itself around on its own.
      const want = _b.lengthSq() > 1 ? _a.copy(_b).normalize() : _a.copy(L.bVel).normalize();
      // Terminal alignment. `want` is where the thrust has to point, and on final that is still canted
      // by whatever lateral the pad-closing term has left to spend — 59° of it at the deck in the first
      // measured arrival. The translation keeps taking the full demand; only the attitude stops going
      // with it, so the vehicle is upright over its own feet by the time the legs are called.
      const align = Math.min(1, h / ALIGN_H);
      const cmd = Math.atan2(want.dot(dir) * align, want.y);
      // What the aim asks for and what a 71 m, hundred-tonne body can be are not the same number. The
      // demand is a direction, so on the frame after the split it already wants the vehicle flying
      // backwards, and writing it straight into `bPhi` turned the flip into a one-frame teleport:
      // measured at +6.0° at MET 22.0 and −176.4° at 22.1, which is 182° in six frames and no thrust
      // or thruster anywhere in the sim that could have asked for it. So the body chases the aim at
      // `FLIP_RATE`, taking the short way round, and the coast between staging and the relight is what
      // spends the half turn.
      let slew = cmd - L.bPhi;
      while (slew > Math.PI) slew -= Math.PI * 2;
      while (slew < -Math.PI) slew += Math.PI * 2;
      const max = FLIP_RATE * dt;
      L.bPhi += Math.max(-max, Math.min(max, slew));
      if (L.bPos.y <= 0) {
        L.bPos.y = 0;
        // What the arrival actually cost, taken before the state is zeroed: the whole point of flying
        // this leg by guidance is that the touch-down speed is an outcome, so it has to be measured.
        L.touch = { t: +t.toFixed(1), offPad: +Math.hypot(L.bPos.x, L.bPos.z).toFixed(1),
          sink: +L.bVel.y.toFixed(1), tGo: +L.tGo.toFixed(1) };
        L.bVel.set(0, 0, 0);
        L.landed = true;
        fire('boosterlanding', t, '助推级回到发射台', 'Booster landed');
      }
    } else {
      // The lean is a thrust decision — `want` above is the direction the guidance is pushing — and
      // after touchdown there is no thrust left to decide anything. Leaving it in place parks the
      // vehicle on the pad at whatever angle the last frame of the flare happened to ask for, which
      // is what the first frame-checked arrival did: it stood on the deck visibly off vertical for
      // the whole rest of the sequence. Engines off, the booster comes back up on its legs.
      L.bPhi *= Math.exp(-dt / 0.5);
      L.bThr = 0; L.bBurn = false;
    }

    // ── the beats ───────────────────────────────────────────────────────────────────
    for (const bt of BEATS) if (t >= bt.t) fire(bt.id, t, bt.zh, bt.en);
    if (L.fired.has('staging') && !L.separated) {
      L.separated = true;
      // Seed the separated state from the mated one, then give each body the bolts' push along the
      // vehicle's own axis. Doing it here rather than in the beat list means the split can never be
      // announced without actually happening.
      L.bPos.copy(L.path);
      L.bVel.copy(_a.set(dir.x * s, c, dir.z * s)).multiplyScalar(L.v - SEPARATION_PUSH);
      L.bPhi = L.gamma;
      L.v += SEPARATION_PUSH;
      // From this frame each half is its own vehicle, so each takes its own balance point — through
      // `setPivot` rather than by writing the number, so the frame of the split is the same pose the
      // frame before it was instead of a sideways jump.
      booster.setPivot(COM.booster);
      ship.setPivot(COM.upper);
      // Where the split happened, on the same [seconds, metres] axes as the rest of the track. The plot
      // marks it because it is the one point on the curve where two vehicles become three lines.
      L.track.sep = [t, L.alt];
    }

    // ── who is lit, and how hard ──────────────────────────────────────────────────────
    // A bell count and a throttle are the same statement read two ways: the count is what the panel
    // ticks up, the fraction is how far those nozzles are open. Up to MECO the booster's throttle *is*
    // the engine-start ramp; from the relight it is whatever the guidance is asking the field for,
    // which is why the column shortens over the landing burn instead of holding take-off power all the
    // way to the deck. The ship lights inside the booster's plume — hot staging — so its own field is
    // online from its ignition beat, not from the split.
    if (!L.separated) L.bThr = t < MECO_AT ? L.ramp : 0;
    L.uThr = t >= SHIP_IGNITION_AT && t < SECO_AT ? L.ramp : 0;
    L.litBooster = L.bThr > 0.02 ? L.engines.booster : 0;
    L.litUpper = L.uThr > 0.02 ? L.engines.upper : 0;

    // ── write the scene ─────────────────────────────────────────────────────────────
    booster.d.copy(L.separated ? L.bPos : L.path);
    booster.phi = L.separated ? L.bPhi : L.gamma;
    ship.d.copy(L.path);
    ship.phi = L.gamma;
    booster.apply();
    ship.apply();
    for (const p of L.plumes) {
      p.prev.copy(p.pos);
      p.body.at(p.pos, p.mouth);
      p.body.axis(p.axis).negate();
      p.power = p.body === booster ? L.bThr : L.uThr;
    }
    if (!L.written) { L.plumes.forEach(p => p.prev.copy(p.pos)); L.written = true; }
    L.point(L.shipAim, L.separated ? (seam + top) / 2 : 20);

    L.tel.met = t; L.tel.alt = L.alt; L.tel.vel = L.v; L.tel.accel = a;
    L.tel.down = L.down; L.tel.mach = L.v / SOUND_MARS; L.tel.gamma = L.gamma;
    L.tel.litBooster = L.litBooster; L.tel.litUpper = L.litUpper; L.tel.separated = L.separated;
    // The ramp is what the thrust is being multiplied by during engine start, so the bell count is
    // read off it and the hold-down ticks sixteen lamps up instead of arriving all at once. Once the
    // stack is flying the ramp is pinned at 1 and the honest answer lives in the two throttles above.
    L.tel.ramp = L.ramp; L.tel.phase = phaseAt(t);
    L.tel.bAlt = L.bPos.y; L.tel.bVs = L.bVel.y; L.tel.bDown = Math.hypot(L.bPos.x, L.bPos.z);
    L.tel.bTGo = L.tGo; L.tel.landed = L.landed; L.tel.bBurn = L.bBurn;

    // One sample per 0.15 s of mission time, not per frame: the plot redraws a dozen times a second,
    // so a 144 fps machine would carry three times the vertices to draw the same line.
    const tr = L.track;
    tr.acc += dt;
    if (tr.acc >= 0.15) {
      tr.acc = 0;
      tr.ship.push(t, L.alt);
      if (L.separated) tr.booster.push(t, L.bPos.y);
      if (L.alt > tr.maxAlt) tr.maxAlt = L.alt;
      tr.maxT = t;
    }

    // The state main.js already reads everywhere. `y` stays the datum height so the camera rig, the
    // line-of-sight probe and the weather gate all keep working off the same number the mesh moved by.
    launch.y = L.alt;
    launch.t = t;
    launch.tilt = L.gamma;
    // The shake and the rumble are driven off what is actually pushing, not off a fade keyed to the
    // clock: the hold-down gets the whole field, the coast between staging and the relight gets the
    // ship alone, and SECO takes the last of it away.
    launch.intensity = Math.max(L.bThr, L.uThr);
    launch.separated = L.separated;
    launch.boosterLanded = L.landed;

    // The ship is out of range and the booster is home: that is the end of what can be watched.
    // The hold after the arrival used to come free. On the 3 s coast the first stage touched down at
    // MET 47.5, inside the `SECO_AT + 4` window, so the closing beat got two and a half seconds of
    // watching a vehicle stand on the deck. Lengthening the coast makes the landing the *last* event of
    // the flight — measured at MET 55.55 — and a gate keyed only to the clock then fires on the same
    // frame the legs arrive, cutting off the shot the re-timing exists to make. So the hold is written
    // as what it always was: four seconds after the arrival, whichever second that turns out to be.
    if (t >= SECO_AT + 4 && (L.landed ? t >= L.touch.t + 4 : t >= SECO_AT + 24)) L.done = true;
    return true;
  };

  return L;
}
