// Analog control layer. Every axis is a rate-limited scalar in [-1, 1]: keys ramp instead of
// snapping, and steering springs back to centre, which is what makes the rover feel driven
// rather than switched.
const STEER_RATE = 5.2;   // rad/s of pedal travel
const STEER_BACK = 7.5;   // spring-back rate when the key is released
const PEDAL_RATE = 3.6;
const PEDAL_BACK = 5.2;

const lerp = (a, b, k) => a + (b - a) * k;
const approach = (v, target, up, down, dt) =>
  target > v ? Math.min(target, v + up * dt) : Math.max(target, v - down * dt);
const ramp = (v, target, rate, dt) => lerp(v, target, 1 - Math.exp(-rate * dt));

// W3C standard-mapping data (https://w3c.github.io/gamepad/#remapping). Kept as
// plain frozen tables and pure functions so the menu / photo mapping can be unit
// tested in Node without a browser and without touching main.js.
export const PAD_BUTTON = Object.freeze({
  A: 0, B: 1, X: 2, Y: 3,
  DRIFT: 0, BOOST: 1, INTERACT: 2, SHOOT: 3,
  BACK: 8, PHOTO: 8, START: 9, PAUSE: 9,
  UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15, MENU: 16,
});
export const PAD_AXIS = Object.freeze({ LEFT_X: 0, LEFT_Y: 1, RIGHT_X: 2, RIGHT_Y: 3, LT: 6, RT: 7 });
export const PAD_INTENT = Object.freeze({ NONE: 0, PAUSE: 1, PHOTO: 2, CONFIRM: 4, BACK: 8 });

// Smooth deadzone: a cubic ramp from 0.1 to 1.0, so the stick has a neutral centre
// but full range is still reachable. Without this the first 12% of stick travel is dead.
const padDeadzone = v => { const a = Math.abs(v); return a < 0.1 ? 0 : Math.sign(v) * ((a - 0.1) / 0.9) ** 1.4; };

// Pure: turn one standard-mapping gamepad into the drive axes, or null when it is
// parked inside the neutral band. Pass `out` to reuse an object (no per-frame alloc).
export function gamepadState(gp, out) {
  if (!gp || gp.mapping !== 'standard') return null;
  const axes = gp.axes, a = gp.buttons;
  if (!axes || !a) return null;
  const lx = axes[PAD_AXIS.LEFT_X] || 0, ly = axes[PAD_AXIS.LEFT_Y] || 0;
  const pressed = i => (a[i]?.pressed ? 1 : 0);
  const sx = -padDeadzone(lx), rt = a[PAD_AXIS.RT]?.value || 0, lt = a[PAD_AXIS.LT]?.value || 0;
  if (Math.abs(lx) > 0.12 || Math.abs(ly) > 0.12 || rt > 0.05 || lt > 0.05
    || pressed(PAD_BUTTON.DRIFT) || pressed(PAD_BUTTON.BOOST)
    || pressed(PAD_BUTTON.INTERACT) || pressed(PAD_BUTTON.SHOOT)) {
    const st = out || {};
    st.steer = sx; st.gas = rt; st.brake = lt;
    st.drift = pressed(PAD_BUTTON.DRIFT);
    st.boost = pressed(PAD_BUTTON.BOOST);
    st.interact = pressed(PAD_BUTTON.INTERACT);
    return st;
  }
  return null;
}

// Pure menu intent bitmask: Start pauses, Back/Select opens photo mode, A confirms,
// B backs out. main.js can read the rising edge with gamepadMenuEdges().
export function gamepadMenuMask(gp) {
  if (!gp || gp.mapping !== 'standard' || !gp.buttons) return 0;
  const a = gp.buttons, p = i => !!a[i]?.pressed;
  let m = 0;
  if (p(PAD_BUTTON.PAUSE)) m |= PAD_INTENT.PAUSE;
  if (p(PAD_BUTTON.PHOTO)) m |= PAD_INTENT.PHOTO;
  if (p(PAD_BUTTON.A)) m |= PAD_INTENT.CONFIRM;
  if (p(PAD_BUTTON.B)) m |= PAD_INTENT.BACK;
  return m;
}
export const gamepadMenuEdges = (mask, prevMask) => ((mask & ~prevMask) | 0);

// Pure right-stick look delta for photo / drone orbit: returns [dx, dy] in the
// same sense as mouse movement (`inp.mouseX += movementX * sens`). Pass `out`
// array to avoid allocating on the (per-frame) look path.
export function gamepadLook(gp, sens = 0.003, out) {
  if (!gp || gp.mapping !== 'standard' || !gp.axes) return null;
  const rx = padDeadzone(gp.axes[PAD_AXIS.RIGHT_X] || 0);
  const ry = padDeadzone(gp.axes[PAD_AXIS.RIGHT_Y] || 0);
  if (rx === 0 && ry === 0) return null;
  const o = out || [0, 0];
  o[0] = rx * sens; o[1] = ry * sens;
  return o;
}

const _pad = { steer: 0, gas: 0, brake: 0, drift: 0, boost: 0, interact: 0 };
function pollGamepad() {
  for (const gp of (navigator.getGamepads?.() || [])) {
    if (gamepadState(gp, _pad)) return _pad;
  }
  return null;
}

export function createInput(canvasEl) {
  const inp = { gas: 0, brake: 0, steer: 0, drift: 0, interact: 0, keys: new Set(), mouseX: 0, mouseY: 0, mouseLook: false };
  const touch = { steer: 0, gas: 0, brake: 0, drift: 0, interact: 0 };
  addEventListener('keydown', e => {
    inp.keys.add(e.code);
    if (['KeyW', 'KeyS', 'KeyA', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) e.preventDefault();
  });
  addEventListener('keyup', e => inp.keys.delete(e.code));
  addEventListener('blur', () => inp.keys.clear());

  // Mouse look: right-click drag or pointer lock for camera orbit.
  let mouseDown = false;
  canvasEl.addEventListener('contextmenu', e => e.preventDefault());
  canvasEl.addEventListener('mousedown', e => { if (e.button === 2) { mouseDown = true; inp.mouseLook = true; } });
  addEventListener('mouseup', e => { if (e.button === 2) { mouseDown = false; inp.mouseLook = false; } });
  addEventListener('mousemove', e => {
    if (mouseDown || document.pointerLockElement === canvasEl) {
      inp.mouseX += e.movementX * 0.003;
      inp.mouseY += e.movementY * 0.003;
      inp.mouseY = Math.max(-0.8, Math.min(0.8, inp.mouseY));
    }
  });

  function keyAxes() {
    const k = inp.keys;
    const fwd = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0);
    // left = +1 so a positive steer turns the rover left, matching the wheel visuals
    const turn = (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0) - (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0);
    return { fwd, turn, drift: k.has('Space') ? 1 : 0 };
  }

  // The pedals are followers, so their time base has to be the step they are handed to. Measuring a
  // second wall clock here (an anchor set at construction, advanced only when `read()` runs) gave the
  // throttle a dt that nothing else in the frame uses: the autopilot audit writes `inp.gas` and then
  // steps the sim at a fixed 1/60, and the value physics actually got was `approach(0.6, 1, rate, dt)`
  // with `dt` = however long the machine really took. Two reps of one build drove different laps
  // because of it — wind, clock, day and pose all pinned and agreeing to six decimals at t=0, the
  // hull still 9e-5 m apart 0.25 s later and 931 m against 980 m by 180 s
  // (tools/logs/tour-180-sig-{r,s}.log). For a player this changes nothing but the jitter: both
  // numbers are elapsed real seconds per frame, and tick() already clamps to 0.05.
  function read(simDt) {
    const dt = Math.min(0.05, simDt);

    const kb = keyAxes();
    const gp = pollGamepad();
    const turn = gp ? gp.steer : kb.turn;
    const gasT = Math.max(kb.fwd>0?1:0, gp?.gas || 0, touch.gas);
    const brakeT = Math.max(kb.fwd<0?1:0, gp?.brake || 0, touch.brake);
    inp.boost = gp?.boost || touch.boost || 0;
    const steerT = Math.max(-1, Math.min(1, turn || (touch.steer || 0)));

    inp.gas = approach(inp.gas, gasT, PEDAL_RATE, PEDAL_BACK, dt);
    inp.brake = approach(inp.brake, brakeT, PEDAL_RATE, PEDAL_BACK, dt);
    const rate = Math.abs(steerT)>Math.abs(inp.steer)?STEER_RATE:STEER_BACK;
    inp.steer = approach(inp.steer, steerT, rate, rate, dt);
    if (Math.abs(inp.steer) < 0.004) inp.steer = 0;
    inp.drift = ramp(inp.drift, Math.max(kb.drift, gp ? gp.drift : 0, touch.drift), 7, dt);
    inp.interact = Math.max(inp.keys.has('KeyE') ? 1 : 0, touch.interact, gp?.interact || 0);
    return inp;
  }

  // ---- touch stick ----
  function bindStick() {
    const pad = document.getElementById('t-left');
    if (!pad) return;
    const knob = pad.querySelector('.t-stick');
    let active = false, cx = 0;
    const setT = e => {
      const t = e.changedTouches[0];
      const dx = Math.max(-1, Math.min(1, (t.clientX - cx) / 45));
      touch.steer = -dx;
      knob.style.transform = `translate(${dx * 34}px,0)`;
    };
    pad.addEventListener('touchstart', e => { active = true; cx = e.changedTouches[0].clientX; setT(e); });
    pad.addEventListener('touchmove', e => { if (active) setT(e); });
    pad.addEventListener('touchend', () => { active = false; touch.steer = 0; knob.style.transform = ''; });
    const btn = (id, prop) => {
      const b = document.getElementById(id);
      if (!b) return;
      const off = () => touch[prop] = 0;
      b.addEventListener('touchstart', e => { e.preventDefault(); touch[prop] = 1; });
      b.addEventListener('touchend', off);
      // touchend is not guaranteed: an incoming call, a system gesture or the browser stealing the
      // touch fires touchcancel instead and the finger's release never reaches us.
      b.addEventListener('touchcancel', off);
    };
    btn('t-gas', 'gas'); btn('t-brake', 'brake'); btn('t-drift', 'drift'); btn('t-inter', 'interact'); btn('t-boost','boost');
    // The dust lance is a held key rather than an analog axis, so the touch button feeds the same
    // set the keyboard does — one source of truth, and the lance behaves identically on both.
    const lance = document.getElementById('t-lance');
    if (lance) {
      const off = () => inp.keys.delete('KeyF');
      lance.addEventListener('touchstart', e => { e.preventDefault(); inp.keys.add('KeyF'); });
      lance.addEventListener('touchend', off);
      // A stuck lance is not a stuck throttle, it is a slow drain to 0% battery, and the tow-home
      // recovery then respawns the rover with the button still held — a loop the player cannot leave.
      lance.addEventListener('touchcancel', off);
    }
  }
  function clear(){
    inp.keys.clear();
    for(const k of Object.keys(touch)) inp[k]=touch[k]=0;
    mouseDown=inp.mouseLook=false;
  }
  addEventListener('blur',clear);
  return { inp, read, bindStick, clear, isTouch: matchMedia('(pointer:coarse)').matches };
}
