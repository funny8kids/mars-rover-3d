// src/core/dev-api.js — QA / dev instrumentation surface (`window.__RSB`), extracted verbatim
// from main.js by WP-C1. main.js owns every piece of live state; this module owns only the object
// literal. It is handed a context object by main.js:
//   • const / function / import bindings arrive as direct references in `ctx` and are destructured
//     below (58 names);
//   • the 46 `let` bindings main.js reassigns at runtime arrive as accessors and are read
//     as `ctx.<name>` (writes: 9 bindings) so every probe sees the live module binding.
// No method body, key or comment changed in the move beyond those `ctx.` qualifiers.
export function createDevApi(ctx) {
  const {FILM, GRID_COUNT, MOUTH, PIN_NET, RIDE, SAND, STALL_T, STALL_V, START, STREETS, THREE, ZONES, activeContract, advanceMission, audio, beginTrial, camera, dock, dressSample, exposure, filmGauge, gapFrom, grid, input, interactivePoints, launch, launchWindowHold, leaveScreening, leaveTrial, missions, nav, nearSolids, objectiveTarget, openTeleport, photo, platformAt, race, radiusFor, renderer, rescue, scene, selectVehicle, siteName, startCountdown, startRescue, stormBeat, stormPlay, surfaceAt, surfaceSlope, t, tmpV, togglePhoto, tr, update, updateLaunch, updateStorm, warpTo, wedgedFaces} = ctx;

  const api = {
    sol:()=>({race,stats: ctx.stats,target:objectiveTarget()&&[objectiveTarget().x,objectiveTarget().z],radius:radiusFor(),path:ctx.guidance?.path(ctx.phys),tuneClock: ctx.tuneClock,elapsed: ctx.elapsed,campaignTime: ctx.campaignTime}),
    direct(flag=true){ctx.cinematic=flag;},
    THREE, clean(v=true){ctx.guidance.layer.visible=!v;},
    trial:beginTrial,leaveTrial,
    field:()=>({outside: ctx.outside,fieldPin: ctx.fieldPin,atSite: ctx.atSite,siteTime: ctx.siteTime}),
    contracts:()=>({sol:ctx.contractState.sol,active:activeContract(ctx.contractState),offers:ctx.contractState.offers.map(o=>({id:o.id,type:o.type,reward:o.reward,progress:o.progress,complete:o.complete})),credits:ctx.contractState.credits,completed:ctx.contractState.completed}),
    geometry:()=>ctx.geometryReport,
    megacity:()=>(ctx.megacity?{stats:ctx.megacity.stats,missing:ctx.megacity.missing,showMounts:ctx.megacity.showMounts,anchors:ctx.megacity.anchors,materialGroups:ctx.megacity.materialGroups}:null),
    neon:()=>({life:ctx.neonLife?ctx.neonLife.counts:null,weather:ctx.neonWeather?ctx.neonWeather.counts:null,holo:ctx.skyHolo?ctx.skyHolo.counts:null,wet:ctx.wetGround?ctx.wetGround.counts:null,thunder:ctx.thunder?ctx.thunder.counts:null,beams:ctx.showBeams?ctx.showBeams.counts:null,fireworks:ctx.fireworks?ctx.fireworks.counts:null,show:ctx.nightShow?{state:ctx.nightShow.state,counts:ctx.nightShow.counts}:null,audio:ctx.nightAudio?ctx.nightAudio.counts:null}),
    // Round 9 module handles for the QA harness (counts / state / tune / trigger / setShow).
    get wetGround() { return ctx.wetGround; },
    get thunder() { return ctx.thunder; },
    get nightShow() { return ctx.nightShow; },
    get nightAudio() { return ctx.nightAudio; },
    get neonLife() { return ctx.neonLife; },
    get neonWeather() { return ctx.neonWeather; },
    get skyHolo() { return ctx.skyHolo; },
    get showBeams() { return ctx.showBeams; },
    get fireworks() { return ctx.fireworks; },
    vehicle:(truck=true)=>selectVehicle(truck),
    paint:i=>ctx.rover.setLivery(i),
    filmBase:()=>ctx.base,mailSites:()=>ctx.mail.sites,
    filmRender:()=>ctx.post.composer.render(),
    shootFrame(dt=1/30){update(dt);ctx.post.composer.render();},
    chart: () => ctx.chart, openMap: () => openTeleport(),
    // A launch rumble is a filter cutoff and a gain, not a sprite anyone can photograph, so judging it
    // means reading the AudioParams the flight wrote last frame. Without this the voicing is unfalsifiable.
    filmAudio:()=>audio.film?.map(({media})=>[media.readyState,media.currentTime,media.paused]),
    sound: () => audio.ready && {
      rumbleLowpass: +audio.rumbleF.frequency.value.toFixed(1),
      rumbleTone: +audio.rumbleTone.frequency.value.toFixed(2),
      rumbleGain: +audio.rumbleG.gain.value.toFixed(4),
      toneGain: +audio.rumbleToneG.gain.value.toFixed(4),
      prox: audio._launchProx, eventAlt: Math.round(audio._lastEventAlt || 0), lastEvent: audio._lastEvent,
      channel: { level: launch.audioLevel, thrust: launch.audioThrust, alt: launch.audioAlt },
      phase: launch.phase, muted: audio.muted,
    },
    get state() { return { started: ctx.started, paused: ctx.paused, bootMs: Math.round(ctx.startedAt), pos: [ctx.phys?.x, ctx.phys?.y, ctx.phys?.z], speed: ctx.phys?.speed, yaw: ctx.phys?.yaw, fps: ctx.fpsAvg, mission: ctx.activeMission, launch: launch.phase, launchY: launch.y, samples: ctx.samplesTaken, leak: ctx.leakFixed, quality: ctx.qKey, battery: grid.battery, gridOnline: grid.online, gridDead: grid.dead, faults: ctx.updateFaults, rescue: rescue.phase, rescueEvents: rescue.events.length }; },
    skipMissions: () => {
      ctx.base.gridRigs.forEach(r => { r.online = true; r.power = 1; r.tp.online = true; });
      grid.online = GRID_COUNT; grid.battery = 1; grid.dead = false;
      missions.forEach(m => { if (m.id !== 'watch') m.done = true; });
      missions[0].n = GRID_COUNT;
      ctx.samplesTaken = missions[2].total; missions[2].n = ctx.samplesTaken;
      advanceMission();
    },
    startStorm: () => { ctx.env?.toggleWeather(); },
    // Hold one storm phase in place for a screenshot pair: the wind axis is aimed so the front sits
    // in front of the current view, which is the framing the wall mesh was built for. Pass a heading
    // to aim the wind somewhere else — putting the front between the view and the sun is a different
    // picture entirely, and the one the sun-path extinction term exists to be judged on.
    pinStorm: (phase = 'front', standoff = 150, heading = null) => {
      const d = camera.getWorldDirection(tmpV.set(0, 0, 1));
      return ctx.stormField.pin(phase, camera.position, standoff, heading ?? Math.atan2(-d.z, -d.x)).state;
    },
    unpinStorm: () => ctx.stormField.unpin().state,
    storm: () => ctx.stormField?.state,
    // Queue a front with a chosen warning window instead of waiting for the dice. E3's mission chain
    // schedules storms through this, so a front can be pointed at a beat of the chain rather than
    // landing in the middle of the one run that must not be interrupted.
    armStorm: (lead = 100) => ctx.stormField.arm(lead).state,
    outlook: () => ctx.stormField.outlook(ctx.phys),
    // E3's variable under test: which beats of the chain have fired, and what the launch gate says
    // right now. The whole point of the workstream is that a front belongs to a mission, so the
    // instrument reports the pairing rather than leaving it to be inferred from the horizon.
    stormBeats: () => ({ fired: stormBeat.fired.slice(), at: +stormBeat.at.toFixed(1),
      hold: launchWindowHold(), armed: ctx.launchArmed }),
    // Take the sky back off the schedule. The launch gate is honest about weather, which means a
    // screenshot rig that wants the ignition has to say so here rather than wait out a front it did not
    // ask for — and `?demo=launch` is exactly that rig.
    clearSky: () => ctx.stormField.holdSky().state,
    // The dust ledger as the simulation sees it: each array's own coverage, the rover's film, whether
    // the lance is running, and what the worst-covered array is currently paying in yield.
    film: () => ({ arrays: ctx.base.gridRigs.map(r => [r.key, +r.film.toFixed(3)]),
      worst: +filmGauge().toFixed(3), rover: +ctx.roverFilm.toFixed(3),
      lance: !!stormPlay.lance, aim: stormPlay.aim?.key || null,
      lost: +(filmGauge() * FILM.YIELD * 100).toFixed(1) }),
    setFilm: (array, self) => { ctx.base.gridRigs.forEach(r => { r.film = array; r.cleaned = false; }); ctx.roverFilm = self; },
    // The other half of the bill. Cleaning an array is only a decision if the act of cleaning costs
    // something, and the thing it costs is the charge the arrays are there to protect — so a reader has
    // to be able to see the battery move while `lance` is held. Without this line the loop could be
    // asserted but not checked.
    grid: () => ({ battery: +grid.battery.toFixed(4), online: grid.online, of: GRID_COUNT,
      dead: !!grid.dead, output: +(grid.online / GRID_COUNT).toFixed(3) }),
    // The sample map as the storm is rewriting it. `p` is which side of the island's wake the site sits
    // on for the current heading — the number that decides whether the front scours there or drops its
    // load — and `dust` is what the air currently holds over it. Together they are the whole ledger:
    // with `buried` beside them, a verification can tell whether a site went under because the physics
    // said so or in spite of it. `total` is the mission denominator, so growth is visible in the same
    // read. `wall`/`live` are the collider half of that sentence: the discs the site owns, and how many
    // of them are in the list the solver reads right now. A buried site with `live > 0` is an invisible
    // wall; an emerged one with `live < discs` is a rock you drive through.
    sites: () => ctx.base.samples.map(s => ({
      id: s.id, at: [Math.round(s.x), Math.round(s.z)], site: siteName(s), buried: +s.buried.toFixed(3),
      seen: s.seen, taken: s.taken, visible: s.group.visible, p: +exposure(s.x, s.z).toFixed(2),
      dust: +ctx.stormField.local(s.x, s.z).toFixed(3), lens: s.lens.visible,
      wall: !!s.wallUp, live: s.discs.filter(d => ctx.base.colliders.includes(d)).length, discs: s.discs.length,
      total: missions[2].total, n: ctx.samplesTaken })),
    // Set the cover on one site (or every site) by hand. Two uses: framing the buried lens and the
    // emerging crystal for a screenshot pair, and proving the collect gate and the wheel-scour are
    // actually reading `buried` rather than tripping over something else.
    bury(v, id = null) {
      for (const s of ctx.base.samples) if ((id === null || s.id === id) && !s.taken) {
        s.buried = THREE.MathUtils.clamp(v, 0, 1);
        if (s.buried < SAND.DEAD) s.seen = true;
        dressSample(s);
      }
      return this.sites();
    },
    // The optical fix as the cockpit sees it *and* as the HUD says it: the chip's own text is the only
    // proof that a state reached the player rather than only the simulation, and the arrow's opacity is
    // the difference between "locked out" and "the arrow simply has no target yet".
    nav: () => {
      const chip = document.getElementById('nav-chip'), arrow = document.getElementById('objective-arrow');
      return { lock: +nav.lock.toFixed(3), landmarks: nav.landmarks, homing: +nav.homing.toFixed(2),
        blind: nav.blind, chip: chip.classList.contains('show') ? chip.textContent.trim() : null,
        unstable: arrow.classList.contains('unstable'), opacity: +getComputedStyle(arrow).opacity };
    },
    lance: (v) => { input.inp.keys[v ? 'add' : 'delete']('KeyF'); },
    // What the weather is actually paying the rover this frame: the air speed out there, the tiny
    // force it buys on a 260 kg chassis, the dust read through the tyres, the deposited film on the
    // paint, and the wind band's live gain. A wind effect you cannot read a number off is a wind
    // effect you cannot prove is not moving the rover into a wall.
    windNow: () => ({ air: ctx.lastWind ? +Math.hypot(ctx.lastWind.vx, ctx.lastWind.vz).toFixed(2) : 0,
      load: +ctx.phys.windLoad.toFixed(4), soft: +ctx.phys.windSoft.toFixed(3),
      gust: +(ctx.lastWind?.gust || 0).toFixed(3), trauma: +ctx.phys.trauma.toFixed(3),
      speed: +ctx.phys.speed.toFixed(2), yaw: +ctx.phys.yaw.toFixed(3),
      deposit: +ctx.stormField.dustLoad.toFixed(4), windG: +((audio.windG?.gain.value || 0) * 1000).toFixed(1) }),
    startNight: () => { ctx.env?.forceNight(); },
    // Set and hold the clock. `?demo=launch` needs this for the same reason the flight needs `dayHold`:
    // the cycle is 300 s long, so a page that sat open for four minutes before the capture is lit by a
    // sun 29 deg away from one that sat for one, and two frames of the same MET are not two views of
    // the same effect. Holding on write is the point — a pin the next frame drifts off of is not a pin.
    setDay: (v) => { if (!ctx.env) return null; ctx.env.dayT = v; ctx.env.dayHold = true; return { dayT: +ctx.env.dayT.toFixed(4), held: ctx.env.dayHold }; },
    // the field itself, not its readout: a 300 s drive needs the slab widened past the island,
    // which no phase-pinning standoff can do from outside the object
    stormRef: () => ctx.stormField,
    // The visible half of the leading edge. `stormRef` gives the schedule (where the edge is); this
    // gives the sheet that stands on it, so a ruler can tell "the field says a front is 150 m out"
    // apart from "something is actually drawn there" — uniforms, the mesh's own transform, and the
    // geometry's deck fraction. Without it the ground-hugging/rolling half of the front was only ever
    // checkable by eye.
    stormWallRef: () => ctx.stormWall,
    // The front's rolling half, in pixels, with the clock handed in from outside. Renders the frame once
    // under the given `uTime` (and optionally with the sheet hidden) and returns the per-row mean
    // luminance of that render. Everything happens in this one synchronous call on purpose: `uTime` is
    // advanced by the game loop (`placeStormWall` does `uTime += dt`), so if the probe had to await a
    // frame between two captures it would be comparing two different times by an unknown amount, and
    // the row difference would mix "the cells rolled" with "the world moved". Writing the uniform and
    // rendering in the same JS task is the only way to make the pair a controlled A/B of one frame.
    // Returning 100 row means rather than three fixed bands is also deliberate — whether the movement
    // lives where the wall stands is the question, and the answer's row is not known in advance.
    wallFrame: ({ uTime = null, hide = false } = {}) => {
      if (!ctx.stormWall || !ctx.post) return null;
      const u = ctx.stormWall.material.uniforms, prev = u.uTime.value, wasVisible = ctx.stormWall.visible;
      if (uTime !== null) u.uTime.value = uTime;
      if (hide) ctx.stormWall.visible = false;
      ctx.post.composer.render();
      ctx.stormWall.visible = wasVisible;
      u.uTime.value = prev;
      const cv = renderer.domElement, c2 = document.createElement('canvas');
      c2.width = 160; c2.height = 100;
      const g2 = c2.getContext('2d');
      g2.drawImage(cv, 0, 0, 160, 100);
      const q = g2.getImageData(0, 0, 160, 100).data;
      const rows = [];
      for (let y = 0; y < 100; y++) {
        let s = 0;
        for (let x = 0; x < 160; x++) {
          const i = (y * 160 + x) * 4;
          s += 0.2126 * q[i] + 0.7152 * q[i + 1] + 0.0722 * q[i + 2];
        }
        rows.push(+(s / 160).toFixed(3));
      }
      return { rows, amt: +u.uAmt.value.toFixed(3), deck: u.uDeck.value,
        tall: ctx.stormWall.geometry.parameters?.height ?? null,
        posY: +ctx.stormWall.position.y.toFixed(3), time: +prev.toFixed(3) };
    },
    phys: () => ctx.phys, env: () => ctx.env, launchRef: launch,
    // The chase rig's per-frame keep-out correction. §6's composition reading needs it: a distance that
    // grew can mean "the camera design pulls back" or "the rig just dodged a lamp post", and only the
    // second one is a prop-layout bug.
    camDodge: () => ctx.chase && ctx.chase.dodge,
    camPlan: () => ctx.chase && ctx.chase.plan,
    // The stack as two vehicles. The merge pass is allowed to collapse each body to a handful of
    // meshes, so "how many nodes" proves nothing; what the separation depends on is that every part
    // rides with exactly one body. `stray` holds anything welded at the seam instead — it has to come
    // back empty, and a non-empty list means a merge pass got in front of the body split again.
    launchRig: () => {
      const r = ctx.base?.launchRig;
      if (!r) return null;
      const body = (o) => {
        const b = new THREE.Box3().setFromObject(o);
        const v = new THREE.Vector3(); o.getWorldPosition(v);
        let m = 0, verts = 0;
        o.traverse(x => { if (x.isMesh) { m++; verts += x.geometry.attributes.position.count; } });
        // All three of these are world metres. `off` is the exception and has to say so: it is the node's
        // own position, which `fx/launch.js` writes in *stack* space, so it reads (0,0,0)-ish while the
        // mount it hangs off sits 60 m out at the pad. Comparing one against the other without that label
        // is how a correct scene got reported as a 60 m offset.
        return { y: [+b.min.y.toFixed(1), +b.max.y.toFixed(1)],
          world: v.toArray().map(n => +n.toFixed(1)),
          meshes: m, verts, off: o.position.toArray().map(n => +n.toFixed(2)), offFrame: 'stack' };
      };
      // The invariant is not "two nodes exist", it is "no visible thing is left outside them": a mesh
      // under the shared trunk is welded across the seam and will shear or hang in mid-air at staging.
      // Measured from the bodies' own parent, because the instance's outer node is the glTF wrapper.
      const trunk = r.booster.parent;
      const stray = [];
      trunk.traverse(o => {
        if (!o.isMesh) return;
        for (let p = o; p && p !== trunk; p = p.parent) if (p === r.booster || p === r.upper) return;
        stray.push(`${o.name || 'mesh'}:${o.geometry.attributes.position.count}v`);
      });
      return { seam: r.seam, pad: r.pad.map(v => +v.toFixed(2)), engines: r.engines,
        floods: r.floods.length, booster: body(r.booster), upper: body(r.upper), stray };
    },
    // The pad's flood shafts and what each one is bolted to. A beam is only believable if its foot is a
    // lamp, so the falsifiable claim is right here: every `axisR` has to read the ring radius the floods
    // were cast at, and every `foot` y has to be the lens height above the pad deck. The three cones
    // this replaced were a hand-typed coordinate list and could not answer the question at all.
    // `hide` takes the shafts out of the render so the same framing can be shot with and without them —
    // which is how much of a night frame they are actually carrying. It has to be the module's own
    // `lit` flag rather than a write to `mesh.visible`: `update` derives visibility from the weather
    // every frame, so writing the mesh is undone by the very step meant to photograph the difference,
    // and the pair then compares one render against itself.
    beams: (hide = false) => {
      ctx.beams?.setLit(!hide);
      return ctx.beams?.probe(camera) ?? null;
    },
    // The light show is a 14-second timer that only a rover parked at the pad can start, so a screenshot
    // rig cannot wait for it: pass seconds to open the show and read back the five searchlight shafts.
    // `foot`/`axisR` are the claim #104 made — every shaft stands on the pad's own wash ring, not on a
    // hand-typed radius — and `level` is what the frame loop last wrote to `uLevel`.
    // `pin` writes a rung of brightness by hand so the ceiling can be measured one level at a time, the
    // way `emissive-ladder` pins a material's `emissiveIntensity`. It only holds while the show is closed
    // (`secs: 0`): while it runs the frame loop overwrites `uLevel` every tick, exactly as the pulse does
    // to the crystal, and the ladder would be photographing the strobe rather than the rung. `id` is the
    // material's own uuid, so the probe addresses these five and not the thirteen other `uLevel` shaders
    // in the scene (the pad's six flood shafts and the grid rigs' seven answer to the same name).
    show: (secs = 14, pin = null) => {
      ctx.showOn = secs;
      if (pin !== null && !(secs > 0)) for (const m of ctx.base.showBeamMats) m.uniforms.uLevel.value = pin;
      const [px, , pz] = ctx.base.launchRig.pad;
      return {
        on: ctx.showOn > 0, secs: +ctx.showOn.toFixed(1), pinned: pin !== null && !(secs > 0),
        shafts: ctx.base.showBeamMats.map((m, i) => {
          const p = ctx.base.showBeams.children[i].getWorldPosition(new THREE.Vector3());
          return { id: m.uuid, hue: '#' + m.uniforms.uColor.value.getHexString(),
            level: +m.uniforms.uLevel.value.toFixed(4),
            foot: p.toArray().map(n => +n.toFixed(2)), axisR: +Math.hypot(p.x - px, p.z - pz).toFixed(2) };
        }),
      };
    },
    // The flight, as the integrator sees it. `log` is the same record the telemetry panel will render
    // and `touch` is what the booster's return actually cost, so a claim about the sequence can be
    // checked against numbers the sim produced rather than against the code that was meant to produce them.
    flight: () => {
      const f=launch.flight;
      return f&&{done:f.done,separated:f.separated,landed:f.landed,phase:launch.phase,tel:f.tel,log:f.log,mode:f.mode,lens:f.lens};
    },
    // E1's 「分层密度与视差」 as the frame actually holds it. The seeding table in fx/particles.js cannot
    // prove that clause: between birth and the photographed frame the sprites advect, fall, bounce off
    // the deck and die, so what a layer *is* is the distribution of its live sprites. This walks the
    // three storm pools' buffers and reports per live sprite — height above the deck it is over,
    // along-wind m/s, drawn device px, and the px/s it sweeps across the lens (projected at the
    // sprite's own velocity over 0.05 s, which is the instantaneous angular rate without the arc a
    // whole second of wind would bend it through). Deliberately no verdict here:
    // tools/storm-layer-probe.js judges these against a permutation null, which is exactly the
    // "one sheet of static" hypothesis the three layers were built to refute.
    stormLayers: (want = 200) => {
      if (!ctx.fx?.salt) return null;
      const cp = camera.position, dev = renderer.domElement;
      camera.updateMatrixWorld();
      const inv = camera.matrixWorldInverse, proj = camera.projectionMatrix;
      const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
      // Camera space first, because that is where the shader does its arithmetic: `gl_PointSize` uses
      // the depth along the view axis (`max(-mv.z, 1)`), not the range to the lens, and a point behind
      // the camera has a negative one. Projecting such a point and differencing the pair would report
      // the sprite's own position reflected through the lens as a "drift".
      const cam = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(inv);
      const scr = v => {
        const p = v.clone().applyMatrix4(proj);
        return [(p.x * 0.5 + 0.5) * dev.width, (-p.y * 0.5 + 0.5) * dev.height];
      };
      const rows = {};
      for (const key of ['salt', 'susp', 'haze']) {
        const pool = ctx.fx[key], u = pool.mat.uniforms;
        const focal = u.uFocal.value, capPx = u.uMaxSize.value, pr = u.uPixelRatio.value, op = u.uOpacity.value;
        const nearFade = u.uNearFade.value, fadeIn = u.uFadeIn.value;
        const live = [];
        for (let i = 0; i < pool.count; i++) if (pool.life[i] < 1) live.push(i);
        // Fixed stride, not a random pick: the same frame read twice must give the same samples, or a
        // regression in the probe is indistinguishable from a regression in the storm.
        const stride = Math.max(1, Math.ceil(live.length / want));
        const m = [];
        for (let j = 0; j < live.length; j += stride) {
          const i = live[j], i3 = i * 3;
          const x = pool.pos[i3], y = pool.pos[i3 + 1], z = pool.pos[i3 + 2];
          const vx = pool.vel[i3], vy = pool.vel[i3 + 1], vz = pool.vel[i3 + 2];
          const c = cam(x, y, z), zc = -c.z;
          const d = Math.hypot(x - cp.x, y - cp.y, z - cp.z);
          const px = Math.min(pool.sizeArr[i] * focal / Math.max(zc, 1), capPx) * pr;
          const t = pool.life[i];
          // The fragment shader's own alpha at the centre of the disc, so a sprite the pass is about to
          // dissolve costs the census nothing. All three storm pools share `inner` 0.14, so the ratio
          // between their covers is exact even though this is the peak rather than the profile integral.
          const a = op * ss(nearFade * 0.3, nearFade, Math.max(zc, 1)) * (1 - t) * ss(0, fadeIn, t);
          const onLens = zc > 0;
          const p0 = onLens && scr(c), p1 = onLens && scr(cam(x + vx * 0.05, y + vy * 0.05, z + vz * 0.05));
          m.push({
            h: +(y - surfaceAt(x, z)).toFixed(3),
            va: +(vx * ctx.stormField.wx + vz * ctx.stormField.wz).toFixed(2),
            s: +pool.sizeArr[i].toFixed(2),
            px: +px.toFixed(1), a: +a.toFixed(4),
            cw: +(0.25 * Math.PI * px * px * a).toFixed(1),
            dps: p0 ? +(Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 0.05).toFixed(1) : null,
            d: +d.toFixed(1), zc: +zc.toFixed(1), t: +t.toFixed(3),
          });
        }
        rows[key] = {
          alive: live.length, drawn: m.length, stride, cap: pool.count, op, focal, capPx, pr,
          nearFade, fadeIn,
          // The pool's own integration constants, printed beside the census they produced: a distribution
          // of sprite speeds only means something if the reader knows which skid law made it.
          physics: { advect: pool.advect, drag: pool.drag, grav: pool.grav, bounce: pool.bounce, skid: pool.skid, floor: !!pool.floorAt },
          m,
        };
      }
      return {
        wind: [+ctx.stormField.wx.toFixed(3), +ctx.stormField.wz.toFixed(3)],
        speed: +ctx.stormField.speed.toFixed(2), gust: +ctx.stormField.gustEnv.toFixed(3),
        amp: +ctx.stormField.amplitude.toFixed(3), cam: [cp.x, cp.y, cp.z].map(n => +n.toFixed(1)),
        frame: [dev.width, dev.height], rows,
      };
    },
    // Fills the storm's particle buffers without rendering a single frame. `__QA.step()` hands out
    // real rAF slices, so warming the pools past the longest sprite life costs one full render per
    // 1/60 s — 800 of them is minutes, and the QA rig patches `performance.now` onto its virtual
    // clock, so a probe cannot even see that coming. The dust simulation itself is plain JS
    // (`updateStorm` → `ParticlePool.update`), and this drives exactly the line the frame loop drives
    // (main.js's `updateStorm(fx, dt, camera.position, stormField, surfaceAt)`) with the field left
    // where `pinStorm` put it: the emitter's `field.local()` therefore sees one fixed finger pattern,
    // which is the steady state a layer census is supposed to describe.
    stormStep: (n = 600, dt = 1 / 60) => {
      for (let i = 0; i < n; i++) updateStorm(ctx.fx, dt, camera.position, ctx.stormField, surfaceAt);
      return { n, dt, sim: +(n * dt).toFixed(2) };
    },
    // Which layer of the exhaust is on screen. The geometric jet and the particle pools are drawn in the
    // same tens of metres under the vehicle, so a frame that still reads as a string of pearls cannot be
    // fixed by tuning the shell until the shell is proven to be there — and the three ways it can fail
    // (never posed, too short, too faint at that range) look identical from a screenshot. `hide` takes
    // one layer out of the render so the pair of frames says which layer was doing the drawing.
    fly(t){
      if(t===null){ctx.qaFly=null;return;}
      if(!ctx.launchDeckOn)startCountdown();
      ctx.qaFly=t;launch.flight.seek(t);updateLaunch(0);
    },
    filmAt(s,render=true,earth=true){
      if(!ctx.launchDeckOn)startCountdown();
      launch.flight.earth=earth;ctx.qaFly=s;launch.flight.seekScreen(s);updateLaunch(1/30);
      if(render)ctx.post.composer.render();
    },
    endFilm(){
      if(!ctx.launchDeckOn)return;
      leaveScreening();launch.phase='idle';launch.flight=null;ctx.qaFly=null;dock(ctx.base.launchRig,false);
    },
    warp: (x, z, face, search) => warpTo(x, z, face, search ?? 8),
    // `warp` searches for a legal stance and de-penetrates, which is right for "stand me over there"
    // and useless for reproducing a pose: the wedge filed at (6.1, -59) could not be re-entered, the
    // warp landed the hull clear of the collider pair that pinned it (one attempt surfaced 80 m from
    // the target). `place` writes the pose verbatim — no search, no push-out, no rescue of its own —
    // so a reported stall can be re-driven from the frame it was filed, and the game's 2.2 s detector
    // can be watched rather than inferred from the audit's counters.
    place: (x, z, yaw = ctx.phys.yaw) => {
      ctx.phys.x = x; ctx.phys.z = z; ctx.phys.yaw = yaw;
      ctx.phys.groundY = surfaceAt(x, z); ctx.phys.y = ctx.phys.groundY + 0.46;   // RIDE, same reference as the sink metric
      ctx.phys.vx = 0; ctx.phys.vz = 0; ctx.phys.vy = 0; ctx.phys.speed = 0; ctx.phys.lateral = 0; ctx.phys.wheelAngle = 0;
      ctx.phys.pitch = 0; ctx.phys.roll = 0; ctx.phys.susp = 0; ctx.phys.suspV = 0;
      ctx.phys.grounded = true; ctx.phys.onFloor = false;
      rescue.markT = 0; rescue.stillT = 0;   // the detector's clock starts on this pose, not the last one's
      const ring = (ctx.base?.colliders || []).filter(c => c.floor === undefined
        && Math.hypot(c.x - x, c.z - z) < c.r + 1.6);
      return { pos: [+ctx.phys.x.toFixed(2), +ctx.phys.z.toFixed(2)], yaw: +ctx.phys.yaw.toFixed(3), y: +ctx.phys.y.toFixed(2),
        touching: ring.map(c => `${c.prop || c.name}@${c.x.toFixed(1)},${c.z.toFixed(1)}r${c.r.toFixed(1)}`),
        rescuePhase: rescue.phase || null };
    },
    pois: () => interactivePoints(),
    sampleList: () => (ctx.base?.samples || []).map(s => [Math.round(s.x), Math.round(s.z), !!s.taken]),
    taps: () => (ctx.base?.gridRigs || []).map(r => [r.key, +r.x.toFixed(1), +r.z.toFixed(1), +r.power.toFixed(2), !!r.online]),
    // the raw collision set — the pin/unstick audit needs to see the cylinders the physics loop reads
    colliders: () => (ctx.base?.colliders || []).map(c => [+c.x.toFixed(2), +c.z.toFixed(2), +c.r.toFixed(2), c.floor === undefined ? 0 : +c.floor.toFixed(2)]),
    solids: () => ctx.base?.colliders,
    // the site plan's own lot rectangles (props.js `lots`). A merged prop mesh has no name of its own,
    // so an exposure audit that groups by mesh name reports one giant `Mesh` bucket; the lot a stray
    // face falls inside is what names the prop it belongs to.
    lots: () => ctx.base?.lots || [],
    // the emitter's own census: how many drawn faces the authored discs did not already cover, and
    // which families the pass therefore had to stand walls up for. A non-empty `top` is the worklist —
    // each name is a prop that drew geometry without declaring it, so the real fix is a measured
    // `lot()` at its placement site, not another disc from this pass.
    solid: () => ctx.base?.solidReport || null,
    // the player's own vehicle as a scene object, so an audit can exclude it by identity: the rover
    // carries ~12 k triangles of its own, and a sweep that excludes it by proximity also hides every
    // prop standing within that radius of wherever it happens to be parked.
    roverRoot: () => ctx.rover?.group || null,
    plan: () => ctx.base?.plan ? ctx.base.plan() : null,
    path: () => ctx.qaTrace,
    // The unstick's own view: is the body ring buried right now, and what has the rescue done so far.
    // `forceUnstick` fires the state machine by hand so a verification can watch it work instead of
    // waiting 2.2 s for a wedge that may not exist.
    unstick: () => ({ phase: rescue.phase, tries: rescue.tries, cool: +rescue.cool.toFixed(2),
      plan: rescue.plan, plans: rescue.plans.length, straight: rescue.straight,
      pocket: rescue.wedged ? [...rescue.wedged].map(c => c.prop || c.name) : [],
      gap: +gapFrom(ctx.base.colliders.filter(c => c.floor === undefined), ctx.phys.x, ctx.phys.z).toFixed(2),
      window: rescue.markT ? +(ctx.elapsed - rescue.markT).toFixed(2) : null,
      windowNet: rescue.markT ? +Math.hypot(ctx.phys.x - rescue.markX, ctx.phys.z - rescue.markZ).toFixed(2) : null,
      windowMaxV: rescue.markT ? +rescue.markV.toFixed(2) : null,
      still: rescue.stillT ? +(ctx.elapsed - rescue.stillT).toFixed(2) : null,
      stillNet: rescue.stillT ? +Math.hypot(ctx.phys.x - rescue.stillX, ctx.phys.z - rescue.stillZ).toFixed(2) : null,
      stall: { v: STALL_V, t: STALL_T, net: PIN_NET },
      held: wedgedFaces(nearSolids()).size,
      guards: { teleOpen: ctx.teleOpen, demo: !!ctx.demoPin, photo: !!photo.on, gridDead: grid.dead, paused: ctx.paused,
        grounded: ctx.phys.grounded, gas: +input.inp.gas.toFixed(2) },
      events: rescue.events.slice(-8) }),
    forceUnstick: () => startRescue('forced', input.inp),
    setBattery: (v) => { grid.battery = v; grid.dead = false; grid.lowWarned = false; },
    post: () => ctx.post,
    camera: () => camera,
    scene: () => scene,
    // The shadow budget, as the caster counts it currently holds. A QA reader, not a control: the
    // number that decides whether a frame fix is still there is `lit`, and it has to be readable
    // without reaching into module scope.
    shadowBudget: () => ctx.shadowBudget?.stats ?? null,
    shadowReclassify: () => ctx.shadowBudget?.classify() ?? 0,
    // Sweep the thresholds on the ruler that picked them: one page, one pinned sun, one pose.
    shadowRetune: (opts) => ctx.shadowBudget?.retune(opts) ?? 0,
    // run one full game frame by hand — lets QA drive the sim while the tab is hidden
    frame: (dt = 1 / 60) => update(dt),
    input: () => input.inp,
    // Autopilot audit. The drive-through that decides whether the base is actually playable cannot be
    // done by eye: a rover that wedges itself at 03:47 in a corner nobody thought to try is exactly
    // the report a player gives, and no screenshot of a parked rover catches it. So QA holds the real
    // controls down, steps the real game loop by hand, and files every stretch where throttle was in
    // and the ground did not move — plus every discontinuity the sim teleports the rover through.
    // A stall is NET progress over a window, not distance from an anchor. The first version of this
    // detector re-armed itself every time the rover moved 2.5 m away — which a rover pinning itself
    // against a collider does in its sleep, thrashing back and forth at 0 m/s average. The audit has
    // to be stricter than the player's patience, so the bar is "did not get anywhere in 4 seconds".
    // The driver is also given the collision map: an autopilot that steers into every wall would
    // report the base as unnavigable when the only thing wedged is the test itself.
    // Resumable by design. A 5-minute audit cannot be one function call — the harness caps a call at
    // 15 s but the page carries on looping after the timeout, so a second call would inherit a rover
    // the first one left face-down in a collider and the trace would be nonsense. So the session lives
    // in qaDrive: each call advances it, and a fresh session parks the rover back at spawn first.
    drive: (opts = {}) => {
      const dt = 1 / 60;
      const CLEAR = 1.6 + 0.4, CELL = 24;   // body clearance + a little respect, and the hash cell size
      const cellKey = (cx, cz) => cx * 8192 + cz;
      const keys = ['KeyW'];
      // Two kinds of per-point state, deliberately split. `best`, `bestAt`, `dwell` and `retried` are
      // the run's evidence — the closest the wheel ever came, which the acceptance bar reads — so they
      // only ever improve. `lapBest`, `since`, `held` and `park` are the *current lap's* arrival state
      // and must be re-armed when the loop recycles. They used to be one field, so from lap 2 on every
      // point was already "arrived" the frame it became the target: `s.wp++` then fired once per frame,
      // burning all 46 waypoint indices in 0.77 s. A run that reported `laps: 175` had not driven 175
      // laps — it had stopped driving and kept counting.
      const armLap = p => { p.lapBest = 1e9; p.since = null; p.held = 0; p.park = undefined;
        p.stage = null; p.wayT = -9; p.parkArmed = null; };
      let s = ctx.qaDrive;
      if (!s || opts.reset) {
        // The hull's rest height is a constant of the physics, not a reading of where the boot left it:
        // a fresh page runs seconds of real-time frames before the audit attaches, and `phys.y -
        // phys.groundY` carries whatever the heave spring was mid-settling at.
        const ride = RIDE;
        ctx.phys.x = START.pos[0]; ctx.phys.z = START.pos[1];
        ctx.phys.groundY = surfaceAt(ctx.phys.x, ctx.phys.z);
        ctx.phys.y = ctx.phys.groundY + ride;
        ctx.phys.yaw = START.heading;
        ctx.phys.vx = 0; ctx.phys.vz = 0; ctx.phys.vy = 0; ctx.phys.speed = 0; ctx.phys.lateral = 0;
        ctx.phys.wheelAngle = 0; ctx.phys.grounded = true; ctx.phys.onFloor = false;
        if (opts.at) {
          // Leg rig: drop the rover at a named pose, so one failing approach can be re-driven verbatim
          // instead of being chased through a five-minute cruise that never draws the same trajectory
          // twice. Without this every hypothesis about a leg costs a full acceptance run.
          ctx.phys.x = opts.at[0]; ctx.phys.z = opts.at[1];
          if (opts.at.length > 2) ctx.phys.yaw = opts.at[2];
          ctx.phys.groundY = surfaceAt(ctx.phys.x, ctx.phys.z); ctx.phys.y = ctx.phys.groundY + ride;
        }

        // the runtime unstick is part of what the audit measures, so its log starts with the run
        rescue.events.length = 0; rescue.phase = ''; rescue.cool = 0; rescue.tries = 0;
        rescue.markT = 0; rescue.stillT = 0;
        ctx.phys.pitch = 0; ctx.phys.roll = 0; ctx.phys.susp = 0; ctx.phys.suspV = 0;
        // The two inputs the pose columns cannot see. `update()` integrates at a fixed 1/120 through
        // `this._acc` (physics.js:80-85), and the audit hands it exactly 1/60, so a clean run does two
        // substeps every frame — but the boot's real-time frames leave a remainder, and then some frames
        // do two and some three. `prevGroundH` is the other: step() turns `(groundH - prevGroundH)/dt`
        // into vertical velocity (physics.js:201), so the first audit frame inherits the terrain rate of
        // wherever the page had been settling. Measured 2026-09-26 with the divergence probe on two reps
        // of one build (tools/logs/tour-180-sig-{k,l}.log): row 0 agreed on every column except
        // `battery` (0.998773 vs 0.998714 — the same boot-duration difference, visible because the cell
        // drains in real time), and by 0.25 s the pose had split (x -0.019631 vs -0.019655). The pose at
        // t=0 was pinned; only the state the pin did not reach could have differed.
        ctx.phys._acc = 0; ctx.phys.prevGroundH = ctx.phys.y;

        // every waypoint a player is ever asked to steer to, plus the carriageway itself walked end
        // to end: covering the districts proves the shortcuts work, covering the streets proves the
        // grid has no pinch points between the landmarks. `poisOnly` drops the street nodes so a run
        // can spend its whole budget pressing on the interactive points instead.
        const spots = interactivePoints();
        if (!opts.poisOnly) {
          for (const st of STREETS) {
            const n = Math.round(Math.hypot(st.b[0] - st.a[0], st.b[1] - st.a[1]) / 40);
            for (let i = 0; i <= n; i++) {
              const f = i / n;
              spots.push({ kind: 'street', name: `${st.id}:${i}`, x: st.a[0] + (st.b[0] - st.a[0]) * f,
                           z: st.a[1] + (st.b[1] - st.a[1]) * f, r: 11 });
            }
          }
        }
        // `only` narrows the route to the waypoints a regex names. Paired with `at` it turns the
        // acceptance cruise into a single re-drivable leg: the five-minute run cannot reproduce a
        // trajectory (the wind moves the rover between chunks), so a leg hypothesis has to be testable
        // without one.
        const visible = opts.only ? new RegExp(opts.only) : null;
        if (visible) {
          for (let i = spots.length - 1; i >= 0; i--) if (!visible.test(spots[i].name)) spots.splice(i, 1);
          if (!spots.length) {
            // An `only` that matches nothing drives an empty route and reports 0/0, which reads as a
            // clean run. Name the option that was mistyped instead.
            throw new Error(`DRIVE_ONLY_NOMATCH ${opts.only} — no waypoint is named by it`);
          }
        }
        // `best` is the closest the hull ever came to this point while the audit drove anywhere;
        // `aimBest` is the closest it came while this point was the one being steered at, and `aimed`
        // says whether that ever happened at all. The pair is what separates the two ways a point can
        // be missing from the map: a road that stops short of it (`aimed`, big `aimBest`) and a clock
        // that ran out before the tour got there (`!aimed`). Collapsing them into one number made a
        // five-minute run report 43/46 with no way to tell which of the three were walls.
        for (const p of spots) {
          p.best = 1e9; p.bestAt = null; p.aimBest = 1e9; p.aimed = false;
          p.dwell = 0; p.retried = false; p.handed = 0; p.parkT = 0; p.legT = 0; armLap(p);
        }
        const route = [];
        let at = [ctx.phys.x, ctx.phys.z];
        const pending = spots.slice();
        while (pending.length) {
          pending.sort((a, b) => Math.hypot(a.x - at[0], a.z - at[1]) - Math.hypot(b.x - at[0], b.z - at[1]));
          const nxt = pending.shift();
          route.push(nxt); at = [nxt.x, nxt.z];
        }
        // Greedy nearest-neighbour leaves crossings in the walk, and on a fixed five-minute budget a
        // crossing is not a rounding error — it is a waypoint the clock never reaches. The run this was
        // written for drove 1677 m and covered 43 of 46 points; the three it did not are named by
        // `coverage.*Missing` below, with `never aimed at` on each one that the tour never even steered
        // for. Untangling the walk (2-opt over the open path, start pinned to the spawn) is the
        // difference between the audit proving the map is covered and it running out of clock.
        const seg = (p, q) => Math.hypot(p.x - q.x, p.z - q.z);
        const spawn = { x: ctx.phys.x, z: ctx.phys.z };
        const tourLen = list => list.reduce((m, p, i) => m + seg(i ? list[i - 1] : spawn, p), 0);
        const nnMetres = tourLen(route);
        for (let swept = true, pass = 0; swept && pass < 30; pass++) {
          swept = false;
          for (let i = -1; i + 2 < route.length; i++) {
            for (let j = i + 2; j + 1 < route.length; j++) {
              const a = i < 0 ? spawn : route[i], b = route[i + 1], c = route[j], d = route[j + 1];
              if (seg(a, c) + seg(b, d) + 1e-6 >= seg(a, b) + seg(c, d)) continue;
              const turn = route.slice(i + 1, j + 1).reverse();
              route.splice(i + 1, turn.length, ...turn);
              swept = true;
            }
          }
        }
        const tourMetres = tourLen(route);

        // clearance oracle over the solid discs, hashed so 18k frames of raycast stays cheap
        const cells = new Map();
        for (const c of ctx.base.colliders) {
          if (c.floor !== undefined) continue;
          const reach = Math.ceil((c.r + CLEAR) / CELL);
          const cx = Math.floor(c.x / CELL), cz = Math.floor(c.z / CELL);
          for (let i = -reach; i <= reach; i++) for (let j = -reach; j <= reach; j++) {
            const k = cellKey(cx + i, cz + j);
            const a = cells.get(k);
            if (a) a.push(c); else cells.set(k, [c]);
          }
        }
        s = ctx.qaDrive = {
          route, spots, cells, budget: opts.seconds ?? 300, stallCells: new Map(), events: [], samples: [],
          tourMetres, nnMetres,
          wp: 0, dist: 0, t: 0, gated: 0, peakSpeed: 0, retries: 0,
          prevPos: [ctx.phys.x, ctx.phys.z], prevDead: grid.dead,
          markT: 0, markX: ctx.phys.x, markZ: ctx.phys.z, recoverUntil: -9, holdUntil: -9, aim: ctx.phys.yaw, turnDir: 0,
          // Is the *current* 4 s window still a window in which the throttle never lifted? See the
          // stall bar below. `glimpses` counts the near-misses the bar refused to file, and
          // `glimpseLog` names the lever that refused them — a count alone is a reading with no address.
          windowClean: true, glimpses: 0, windowBreak: null, glimpseLog: [],
          runFrames: 0,
          // the acceptance bar wants "zero clipping" measured, not eyeballed: how deep the body ring
          // ever sat inside a solid, and how far the hull ever sank under its own surface
          loop: !!opts.loop, laps: 1, worstPen: 0, penPos: null, penFrames: 0,
          worstSink: 0, sinkPos: null, sinkFrames: 0, maxStep: 0, visited: new Set(),
          clipLog: [], trace: [],
          // The last 4 s of the parking controller's own answers, dumped on the frame a rescue fires.
          // `s.samples` is a 2 s grid and `legTraces` only copies out when a leg *misses*; a lap that
          // reaches the point, drives off and then wedges on the way back in files neither, so the run
          // reports `rescues=2` with no statement anywhere of what `parking`/`lane` read on the frames
          // that led there. Rows: [t, x, z, dNow, parking, blind, lane, parkX, parkZ, stageX, stageZ,
          // speed, gas, range, aimErr].
          dec: [], wedgeTrails: [], nRes: 0,
          sig: [],
          // The wind pushes the rover, so two runs of the same route are not the same drive. That was
          // written down as a reason not to touch the weather, and it turned the ruler into a ruler
          // that cannot sign off anything: `stormField`'s heading is drawn with `Math.random()` when
          // the page boots (storm.js:48), so every rep drove a different wind, and three reps of one
          // build read 1617 m / zones 6-7 / 4 rescues, 1559 m / 5-7 / 1, 1424 m / 5-7 / 4
          // (tools/logs/tour-300-hold-{c,d,e}.log). Coverage is a claim about the map and the driver,
          // so the map and the driver are what the run measures: the weather is held at one calm
          // bearing, the world clock starts at zero, and the day goes back on its boot value. The held
          // state is printed in `weather.held`, and a coverage run that wants a front on top of it is
          // a separate measurement made with the pin that already exists.
          stormMax: 0, windMax: 0, stormFrames: 0,
        };
        ctx.elapsed = 0;
        ctx.env.dayT = 0.30;
        ctx.stormField.pin('calm', { x: ctx.phys.x, z: ctx.phys.z }, 150, 0);
        // `pin()` freezes the phase clock `t` but deliberately keeps `tick` running (storm.js:226-231),
        // because a held storm must not become a still image for a screenshot pair. The cruise audit reads
        // a different thing: calm's wind target is `1.6 + sin(tick*0.21)*0.9` (storm.js:236), so `tick` —
        // which counts the boot's *real-time* frames — sets the phase of the force on the hull for the
        // whole run. Measured 2026-09-26 with the probe's input columns (tools/logs/tour-180-sig-{p,q}.log):
        // pose identical at t=0, wind vx -0.48113 vs -0.344645 on the stale boot frame and 1.621671 vs
        // 1.623389 by 0.25 s, and the two laps never agreed afterwards (974 m against 960 m). A sine keeps
        // its offset forever, so this is not a difference that damps out. Zeroing it costs the weather
        // nothing the audit measures: the sheet still rolls, and `t` remains frozen at one calm bearing.
        ctx.stormField.tick = 0;
        s.weatherHeld = 'calm@0rad,tick0';
      }
      const NONE = [];
      const blockedAt = (x, z) => {
        const list = s.cells.get(cellKey(Math.floor(x / CELL), Math.floor(z / CELL))) || NONE;
        for (const c of list) if (Math.hypot(x - c.x, z - c.z) < c.r + CLEAR) return true;
        return false;
      };
      // How far the 1.6 m body ring is buried in a solid right now — 0 means clean contact. This is
      // the "穿模" the acceptance bar forbids, so it has to be sampled every frame, not guessed from
      // a screenshot taken after the rover has already been pushed out.
      const penAt = (x, z) => {
        const list = s.cells.get(cellKey(Math.floor(x / CELL), Math.floor(z / CELL))) || NONE;
        let p = 0, who = null;
        for (const c of list) {
          const v = c.r + 1.6 - Math.hypot(x - c.x, z - c.z);
          if (v > p) { p = v; who = c; }
        }
        return { p, who };
      };
      const rangeOf = (x, z, a, max = 18) => {
        const sx = Math.sin(a), sz = Math.cos(a);
        for (let d = 1.5; d <= max; d += 1.5) if (blockedAt(x + sx * d, z + sz * d)) return d - 1.5;
        return max;
      };
      const wrap = v => Math.atan2(Math.sin(v), Math.cos(v));
      // Bearings the planner may steer to, relative to the waypoint. Half-circle at most: the run of
      // evidence against the wider fan is in the abandon traces, where the aim sits 100-135° off its own
      // target (`tap:habitat aim -136 against brg -1`, `east-avenue:0` aimed for 25 s without coming
      // inside 60 m of the point it was steered at). A 180° whisker out-scores a forward one whenever the
      // goal ray is short, because the range term is worth up to `look` and the bearing penalty only 3.5
      // — so the planner turned around, found the goal behind it, turned around again, and the leg spent
      // its grace window on a circle. Turning round is the rescue state machine's job, not the aim's.
      const OFF = [24, -24, 48, -48, 72, -72, 100, -100].map(d => d * Math.PI / 180);
      let laneDiscs = [];
      // Exact hull margin along the straight the parking controller is about to drive: the true
      // point-to-segment distance to every solid, minus the disc, minus the 1.6 m ring. `rangeOf` cannot
      // answer this — it samples every 1.5 m, so it reports a line as clear when its closest true
      // approach slips between two samples. Measured 2026-09-26 on pad:motor: the stance the run filed at
      // (6.9,-59.3) had `motor:optimus-02` (r 0.44, envelope 2.04) 2.0 m ahead and 8° off the line to the
      // pad, and the rescue records show the hull came to rest at gap -0.01 against it with the only free
      // bearing at 95-110°, i.e. away from the target. The step ray called that approach visible.
      const laneMargin = (x0, z0, x1, z1, discs) => {
        const dx = x1 - x0, dz = z1 - z0, len2 = dx * dx + dz * dz || 1;
        let m = 99, by = null;
        for (const c of discs || laneDiscs) {
          let t = ((c.x - x0) * dx + (c.z - z0) * dz) / len2;
          t = Math.max(0, Math.min(1, t));
          const v = Math.hypot(x0 + dx * t - c.x, z0 + dz * t - c.z) - c.r - 1.6;
          if (v < m) { m = v; by = c; }
        }
        return { m, by };
      };
      // Every disc the solver can stop the hull on, taken fresh at the moment a line is measured. The
      // parking controller's three lane tests must use this rather than `laneDiscs`: that list is a
      // snapshot of the discs within 20 m of *the origin of the last `parkSpot` call*, and `parkSpot` is
      // not called again once a waypoint holds a park point — the re-pick below cannot fire either,
      // because its bar is measured with the same blind list. Measured 2026-09-29 at the stance the A4 lap filed
      // (`tools/cdp-pad-post-lane-probe.mjs`, readings archived in
      // `tools/logs/pad-post-lane-2026-09-29.log`): the hull margin on the committed line
      // (48.1,-70.7) → park (53.6,-66.5) is -1.02 m against the pad's own post `comms:pad4#2` under every
      // list derived from `base.colliders` (all discs, the `floor === undefined` solids, and the 20 m
      // filter from that stance), while the decision trace printed the clamped sentinel (`lane 9`) for
      // every frame of the 4 s grind, the hull resting on the pin at +0.03 m penetration with gas held at
      // 0.41. A 0.11 m post is exactly what a stale snapshot loses and exactly what wedges a hull.
      const lineSolids = () => ctx.base.colliders.filter(c => c.floor === undefined);
      // Point at the waypoint; only go hunting for another bearing once the carriageway ahead is
      // actually closing. The first version scored every whisker against a self-referential heading
      // that it then overwrote, so "straight on" earned a permanent bonus and the audit drove itself
      // to the rim of the map while chasing a waypoint behind it.
      const pick = tgt => {
        const goal = Math.atan2(tgt.x - ctx.phys.x, tgt.z - ctx.phys.z);
        const look = 6 + Math.min(11, ctx.phys.speed * 0.7);
        const rg = rangeOf(ctx.phys.x, ctx.phys.z, goal);
        if (rg >= look) { tgt.detour = 0; return { a: goal, r: rg }; }
        const sweep = side => {
          let best = null;
          for (const o of OFF) {
            if (side && Math.sign(o) !== side) continue;
            const a = goal + o;
            const r = rangeOf(ctx.phys.x, ctx.phys.z, a);
            // Extra ray beyond the sight line is worth nothing: `look` is already "the ground I can
            // actually stop on at this speed", so scoring raw range let a whisker one 1.5 m step longer
            // than the goal-ward one outvote a 135° bearing penalty (the |o| term tops out at 3.5, the
            // raw range term at 14). Measured on tap:habitat: aim 135° off its own target at 12.4 m/s
            // with full pedal, and the leg spent the next 20 s describing a circle around the pad.
            // Capping at `look` makes every whisker that reaches tie, and the tie breaks on goal bearing.
            // The score is a function of *where the rover is*, never of which way it faces. The heading
            // term this replaced (`- |wrap(a - yaw)| * 0.3`) made the winning whisker slide around the fan
            // as the yaw swept, so the aim kept sitting ahead of the nose: a permanent tangent, and a
            // closed 10 m loop. Measured 2026-09-26 on sample:0 (grace=9, `/tmp` leg run): the goal ray
            // closed to 2 m, the aim sat at the fan's cap with `o=+100`, and over the next 6 s the yaw
            // wound 109° → 216° → 355° while `dist` went 24 → 30 → 36 and the leg's own position trace
            // came back to where it started — [[51.6,36.1] … [60.4,43.4]] round (63,40) on ground the
            // hull-margin map measures at 5 m of room or better. Turning is the wheel's job; the bearing
            // may only be a property of the ground.
            const score = Math.min(r, look) - Math.abs(o) * 1.1;
            if (!best || score > best.score) best = { a, r, o, score };
          }
          return best;
        };
        // Whichever side was chosen to pass an obstruction is held until the goal line is clear again.
        // Re-deciding every frame cannot work: the score rewards the shallowest deflection, so against
        // a 4.8 m disc standing between the rover and its target the planner picked +24°, slid back
        // toward the wall one frame later, and repeated until every whisker read 0 m. Measured 2026-09-26
        // on tap:habitat, whose circle has 16-64 standable points but is walled on the east by
        // `habitat:hab-domeB` 3 m ahead of the stance it gave up at — the leg stopped at 15.4 m of a
        // 9 m circle without ever arming parking. That is Bug-2's tangent step, not a new planner.
        let best = tgt.detour ? sweep(tgt.detour) : null;
        if (!best || best.r <= rg) best = sweep(0);
        if (!best || best.r <= rg) return { a: goal, r: rg };
        tgt.detour = Math.sign(best.o);
        return best;
      };
      const touched = () => ctx.base.colliders
        .map((c, i) => ({ c, i, d: Math.hypot(ctx.phys.x - c.x, ctx.phys.z - c.z) }))
        .filter(o => o.c.floor === undefined && o.d < o.c.r + 1.75)
        .sort((a, b) => a.d - b.d).slice(0, 4)
        .map(o => `${o.c.prop || o.i}@${o.c.x.toFixed(1)},${o.c.z.toFixed(1)},r${o.c.r.toFixed(1)} gap${(o.d - o.c.r - 1.6).toFixed(2)}`);

      // How much room the body ring has at a spot: distance to the nearest solid disc, minus that
      // disc's radius, minus the 1.6 m hull. Negative means the spot is inside a wall.
      const marginAt = (x, z) => {
        const list = s.cells.get(cellKey(Math.floor(x / CELL), Math.floor(z / CELL))) || NONE;
        let m = 99, by = null;
        for (const c of list) {
          const v = Math.hypot(x - c.x, z - c.z) - c.r - 1.6;
          if (v < m) { m = v; by = c; }
        }
        return { m, by };
      };
      // The trigger circle is a working area, not a pin. Every light pad has its reactor rig standing
      // on the 3.9 m ring itself (measured: grid:grid-rig at 3.90 m, 6 cm of body clearance), so the
      // centre is only worth driving at from the side that is open. A player reads the pad and stops
      // in the gap they can see; the audit does the same — it takes, once per waypoint, the standable
      // point inside the circle that has the most clearance and a straight approach from where the
      // rover is, and falls back to the centre if the whole circle is walled in.
      // `at` re-runs the same search from another stance, and `count` answers only "does this stance see
      // the circle at all" — it stops at the Nth lane-clear candidate and returns a number instead of a
      // spot. One owner of the criteria on purpose: a second sampler for the stance test would drift from
      // the tier the real pick uses, and the whole point of the stage search is that both agree.
      const parkSpot = (tgt, at, count) => {
        const fx = at ? at.x : ctx.phys.x, fz = at ? at.z : ctx.phys.z;
        let best = null;
        // `parkΔnone` on its own can't tell the two ways a circle goes blind: every candidate inside a
        // wall (a siting fact, and the map's problem) versus candidates with room but no straight
        // approach from where the rover stands (the driver's problem, since it parks the search at the
        // rover's own bearing). The census says which, and names the disc that owns the tightest room.
        const diag = { n: 0, tight: 0, nolos: 0, mMax: -99, ringMax: 0, by: null, laneMax: -99, laneBy: null };
        // Only discs that can reach the ~16 m the search spans matter to the lane test.
        laneDiscs = ctx.base.colliders.filter(c => c.floor === undefined &&
          Math.hypot(c.x - fx, c.z - fz) < 20 + c.r);
        const cand = [];
        let nClear = 0;
        for (let ring = 0; ring <= Math.max(0.1, tgt.r - 0.5); ring += 0.5) {
          const n = ring < 0.1 ? 1 : Math.max(12, Math.round(ring * 8));
          for (let i = 0; i < n; i++) {
            const a = (i / n) * Math.PI * 2;
            const x = tgt.x + Math.sin(a) * ring, z = tgt.z + Math.cos(a) * ring;
            const { m, by } = marginAt(x, z);
            diag.n++;
            if (m > diag.mMax) { diag.mMax = m; diag.ringMax = ring; diag.by = by; }
            // 0.4 m of hull clearance is what a driver actually settles for on a pad half-occupied by
            // its own reactor rig; demanding a full metre instead leaves no legal point inside the
            // circle, and then the audit aims straight through the rig and earns an unstick.
            if (m < 0.4) { diag.tight++; continue; }
            const d = Math.hypot(x - fx, z - fz);
            const lane = laneMargin(fx, fz, x, z);
            if (lane.m > diag.laneMax) { diag.laneMax = lane.m; diag.laneBy = lane.by; }
            if (lane.m >= 0.4 && ++nClear >= count) return nClear;
            // Refuted term, kept out on purpose: `- d * 0.5` here (stop at the near rim, clearance as
            // tie-break) is the obvious answer to the far-rim pick described at `findWayIn`, and on the
            // 300 s lap it made everything worse — rescues 0→4, districts 6/7→4/7, points 18/22→14/22,
            // `tap:habitat` still 25 s (tools/logs/tour-300-near.log). The near rim of these pads is
            // where their own props stand. The defect is the distance the search is run from, not the
            // ranking inside it.
            cand.push({ x, z, d, m, lane: lane.m, score: m - ring * 0.25 });
          }
        }
        // Count mode answers the stance question with the strict tier only: a lane that clears by 0.0 m is
        // a line the hull grazes, which is fine as a last resort inside the circle and useless as the
        // reason to route a rover to an apron point.
        if (count) return nClear;
        // Two tiers, widest-first: take the candidates whose whole approach line clears the hull by the
        // same 0.4 m the spot itself must clear, and only fall back to "the line at least does not cross
        // a solid" when no candidate has such a lane. Falling back is what keeps a genuinely walled pad
        // from going blind and handing the aim back to the whisker planner, which orbits the rig instead
        // of parking (the `tap:habitat` 25 s + 25 s circle measured before the parking controller).
        const pooled = cand.filter(c => c.lane >= 0.4);
        const pool = pooled.length ? pooled : cand.filter(c => c.lane >= 0);
        if (!pool.length) diag.nolos = cand.length;
        for (const c of pool) if (!best || c.score > best.score) best = c;
        tgt.parkDiag = best ? null : diag;
        return best ? { x: best.x, z: best.z } : null;
      };
      // A blind pad must not be aimed at from wherever the rover happened to arrive.
      // `parkSpot`'s whole search is *inside* the trigger circle and its lane test starts at the rover's
      // own stance, so one unlucky entry arc reads the circle as blind — and blind hands the aim back to
      // the centre ray, which is the wall the parking controller exists to avoid. Measured 2026-09-26 on
      // pad:motor (decision trace `v=trace3`): from t 5.4 s to the rescue at t 12.0 s every row read
      // parking=1 with parkX/parkZ equal to the pad centre (1.5,-51.5) — blind for the entire approach —
      // while the range to that aim fell 18 → 1.5 → 0 m at gas 0.35 and the heading error closed to 0.02
      // rad, i.e. the hull aligned itself onto a blocked ray and crawled into the crease at (6.9,-59.3).
      // The stance replay (/tmp/rsb_stances.js) then found lane4=0 lane0=0 at every one of the seven
      // stances on that approach, each blocked by a different disc (pit-desk r0.75, lubricant-drums r0.93,
      // optimus-02 r0.44, loose86#0 r0.11), with free escape bearings falling 39 → 20 → 5 → 1 → 0 as it
      // went in. But the apron census (/tmp/rsb_parkreach.js) says pad:motor is parkable from 14 of its 61
      // apron stances, and that *no* pad or tap in the map is blind from every stance (launch 47/70,
      // habitat 43/49, science 42/72, comms 32/72, industry 16/62, hub 12/44, motor 14/61 — all of them
      // ≥9). So the defect is the stance the driver stood on, not the props: the fix is to go and look for
      // a better one instead of moving the map.
      const stageSpot = tgt => {
        // Discs that can reach either line this search spans: rover→stance and stance→pad. `laneDiscs` is
        // saved around the loop because the nested stance searches re-point it at the stance, while the
        // driver's own per-frame lane test reads it relative to the rover.
        const held = laneDiscs;
        // `parkDiag` for the same reason: the outer read has already concluded the circle is blind *from
        // the rover*, and the search below re-runs `parkSpot` from a dozen apron stances. Leaving the
        // clobber in place made `BLIND` print bare in the report (the last stance read succeeded, so its
        // diag was null) — exactly the case the census exists to name.
        const heldDiag = tgt.parkDiag;
        const discs = ctx.base.colliders.filter(c => c.floor === undefined &&
          (Math.hypot(c.x - ctx.phys.x, c.z - ctx.phys.z) < 20 + c.r ||
           Math.hypot(c.x - tgt.x, c.z - tgt.z) < tgt.r + 15 + c.r));
        // A straight lane from the rover is a preference, not a qualification. Probe
        // (/tmp/rsb_stagewhy.js) at the habitat tap (-53.9,63.7 r9) from the stance that blinded the leg
        // (-38.9,67.4): 120 stances in the band, 28 with hull room, 11 of those seeing ≥4 park points
        // inside the circle, and 0 of the 11 with a clear straight line from the rover — habitat:hab-domeB
        // on 6 of them (worst −6.05 m), grid:grid-rig on 5 (−3.32 m). Demanding that lane as a veto threw
        // away every stance the map had and left the pad centre, i.e. the rig disc, as the fallback aim;
        // the leg ground four laps at 15.4 m against a 9 m circle and filed `no-net-progress`. The rover
        // is driven with whiskers and can go round a dome, so such a stance is still worth routing to —
        // just not before one it can reach straight ahead, which is why the test ranks rather than vetoes:
        // the same ruler measured pad:motor arriving in 11.6 s with the lane as a veto and 25.0 s with it
        // dropped, while the habitat tap went from four blind laps and one rescue to arriving clean.
        const onStage = (x, z) => {
          if (marginAt(x, z).m < 0.4) return 0;
          return parkSpot(tgt, { x, z }, 4);
        };
        let best = null;
        // Keep the stance already being driven at unless it has stopped paying: re-picking from scratch on
        // every tick let two symmetric apron points out-vote each other and the rover wove between them.
        let cand = [];
        const k = tgt.stage;
        if (k && onStage(k.x, k.z)) cand = [k];
        else {
          for (let ring = tgt.r + 2; ring <= tgt.r + 11.5; ring += 2) {
            for (let i = 0; i < 24; i++) {
              const a = (i / 24) * Math.PI * 2;
              const x = tgt.x + Math.sin(a) * ring, z = tgt.z + Math.cos(a) * ring;
              const sees = onStage(x, z);
              if (!sees) continue;
              const d = Math.hypot(x - ctx.phys.x, z - ctx.phys.z);
              const turn = Math.abs(wrap(Math.atan2(x - ctx.phys.x, z - ctx.phys.z) - ctx.phys.yaw));
              // `sees` saturates at the 4 the stance test asked for, so it cannot rank anything: every
              // stance in the list sees at least four park points. The clear-lane term is what ordering
              // the old veto used to do indirectly, and 100 makes it lexicographic — a stance the rover
              // can drive to in a straight line wins over any it cannot, and inside each group the
              // nearest, most forward one wins. When no stance has a clear lane the term is 0 for all of
              // them and the ranking falls through to distance and turn, which is the habitat-tap case.
              const clear = laneMargin(ctx.phys.x, ctx.phys.z, x, z, discs).m >= 0.4 ? 100 : 0;
              cand.push({ x, z, sees, d,
                score: Math.min(sees, 4) * 1.5 + clear - d * 0.25 - turn * 2.2 });
            }
          }
        }
        for (const c of cand) if (!best || c.score > best.score) best = c;
        if (!best) { laneDiscs = held; tgt.parkDiag = heldDiag; return null; }
        // The stage carries the park point it can see, so arriving there is not a dead end: `parking`
        // adopts `stage.park` at 3.5 m and drives the line in from a stance whose lane was measured.
        // Both the disc set and the blind-census slot are released only after that read: the last `parkSpot`
        // re-points `laneDiscs` at the stance, and the driver's own per-frame lane test into the adopted
        // park point reads the slot relative to the rover.
        const park = parkSpot(tgt, { x: best.x, z: best.z });
        laneDiscs = held;
        tgt.parkDiag = heldDiag;
        return { x: best.x, z: best.z, sees: best.sees, park, detour: 0 };
      };
      // One question per waypoint, with a clock of its own: can this circle be entered from where the
      // rover stands now, and if not, from where could it be?
      const findWayIn = tgt => {
        const prevStage = tgt.stage;
        tgt.park = parkSpot(tgt);
        tgt.stage = tgt.park ? null : stageSpot(tgt);
        if (tgt.stage && !tgt.stage.park) tgt.stage = null;
        // A branch that never fires on the real map is not a fix, it is a hypothesis — so the leg keeps
        // its own count of stances found, and the report prints it next to the parking clock.
        if (tgt.stage) tgt.stageN = (tgt.stageN || 0) + 1;
        // Where the stance sits, measured off the pad: `near` wants `min(16, r+7)`, so a stance ring
        // further out than that is one the driver can aim at all leg and never be allowed to use.
        if (tgt.stage) tgt.stageD = Math.hypot(tgt.stage.x - tgt.x, tgt.stage.z - tgt.z);
        // `stageN` counts searches, not changes of mind, so this is the second half of the reading: a
        // leg that re-reads the apron every 0.34 s and gets the *same* stance back is steady, and one
        // that gets a different coordinate each time has its aim turned by the search rather than by
        // the road. The counter costs nothing and the whole lap measured zero (no `f` column in
        // tools/logs/tour-300-slowlegs.log), so the slow legs are not hunting for a stance.
        if (tgt.stage && prevStage && (prevStage.x !== tgt.stage.x || prevStage.z !== tgt.stage.z))
          tgt.stageFlip = (tgt.stageFlip || 0) + 1;
      };

      input.inp.keys.add('KeyW');
      const wall = performance.now();
      const frames = Math.round(Math.min(s.budget - s.t, opts.chunk ?? 100) / dt);
      // The stall window and the odometer restart at every chunk. `simHold()` means nothing moves in the
      // gap any more, so this is no longer a correction for coasting — it is the policy that a chunk
      // scores only the frames it drove, and it inherits the old seam's cost: a wedge that straddles a
      // boundary loses up to 4 s of its window and files on the next chunk instead.
      s.markT = s.t; s.markX = ctx.phys.x; s.markZ = ctx.phys.z; s.windowClean = true;
      // The odometer is re-anchored for the same reason. It used to have a live bug behind it: a 1.2 s
      // coast off a 7 m/s entry covered 8.2 m across a seam and the hop test filed that as a teleport
      // the sim never performed (one "teleport 8.2m@50s" at exactly a chunk seam, cell at 0.717 and
      // grid.dead false — nothing there could have teleported anything). `simHold()` removed the coast;
      // the anchor stays because it is what keeps both rulers scoring only frames the audit drove.
      s.prevPos = [ctx.phys.x, ctx.phys.z];
      ctx.qaDriving = true;
      let f = 0;
      for (; f < frames && (s.loop || s.wp < s.route.length); f++) {
        const tgt = s.route[s.wp];
        const recovering = s.t < s.recoverUntil;
        const holding = s.t < s.holdUntil;
        // A park is a stop, not a direction. `physics.js` reads the brake as a service brake only
        // while the hull still rolls forward (`inp.brake > 0.05 && vf > 0.6`); below that line the same
        // pedal is reverse thrust, so a "parked" rover holding a buried brake is a rover driving
        // backwards into whatever stands behind it. Measured 2026-09-26 at `pad:launch`: 89.4 s of
        // dwell at 0.1-0.4 m/s against the pad's own discs, 17 rescues in 120 s (`no-net-progress`,
        // every one of them blaming `launch:pad1#0` / `#1`), and the point sampled 4.4 m off its
        // 3.9 m circle — the rover the audit scored as parked was never parked. So the pedal is
        // lifted at the same line physics lifts it, and from there the static hold
        // (`!gas && !brake && speed < 1.4`, physics.js) owns the standstill. The watchdog keeps
        // counting a held brake as a push: for a player, brake-down-and-not-moving IS the wedge.
        const parkBrake = () =>
          (ctx.phys.vx * Math.sin(ctx.phys.yaw) + ctx.phys.vz * Math.cos(ctx.phys.yaw) > 0.6 ? 1 : 0);
        // `parking`/`blind` are decided inside the driving branch below; the sig row is written outside it
        // so that a recovering frame is visible too, so the two flags travel through the loop body as
        // lets rather than being re-read where they no longer exist.
        let sigPark = 0, sigBlind = 0;
        if (recovering) {
          input.inp.gas = 0;
          input.inp.brake = 1;                    // back out, swinging toward whichever side is open
          const openLeft = rangeOf(ctx.phys.x, ctx.phys.z, ctx.phys.yaw - Math.PI / 2);
          const openRight = rangeOf(ctx.phys.x, ctx.phys.z, ctx.phys.yaw + Math.PI / 2);
          s.turnDir = openLeft >= openRight ? 1 : -1;
          input.inp.steer = s.turnDir;
        } else if (holding) {                     // parked: service brake to a standstill, then no pedal
          input.inp.gas = 0; input.inp.brake = parkBrake(); input.inp.steer = 0;
        } else {
          input.inp.brake = 0;
          // The last approach is a parking manoeuvre, not an avoidance problem. Every pad and every
          // grid tap has its reactor rig standing on its own trigger circle's centre (measured 2026-09-26:
          // `grid:grid-rig` r1.84 centred on all seven taps, so its rim reaches 3.44 m off centre with
          // the hull's 1.6 m on top of it). Aiming the whisker planner at the centre therefore aims at a
          // disc, and the planner spends the whole approach swerving around the object that marks the
          // target. That is not a story: `tap:habitat` burned 25 s + a 25 s retry at 14.1 m against a
          // 9 m circle on the last run, and the flood fill says every cell inside that circle is
          // reachable from the apron (7/7 taps, `reachedIn == freeIn`), so the map was never the defect.
          // Hand over on distance, and aim at the nearest standable point of the ring rather than the
          // centre. If the ring has no visible point (a genuinely walled pad) the waypoint goes back to
          // the whisker planner instead of grinding into the wall, and the ring is re-read from the new
          // side below. The old "only hand over once progress stalls" rule could not fix this: an orbit
          // tightens its own best distance on every swing, so the stall never registered and the
          // planner kept dodging the rig for the whole grace window.
          const dNow = Math.hypot(ctx.phys.x - tgt.x, ctx.phys.z - tgt.z);
          const reach = Math.min(16, tgt.r + 7);
          const near = dNow < reach;
          // Ask the pad how it can be entered *before* committing to a line into it. The old rule only
          // ran the search on the frame the handover fired (`tgt.park === undefined`), and `parkSpot`
          // answers a blind circle with null — not undefined — so one failed read pinned the waypoint to
          // the centre for the rest of its life: the pad:motor trace held that aim from 5.4 s to the
          // unstick at 12.0 s. This fires from 17 m out, i.e. ahead of the handover circle, so the rover
          // is already aimed at an entry stance when the circle opens.
          if (!tgt.park && dNow < 17 && s.t - tgt.wayT > 0.34) { tgt.wayT = s.t; findWayIn(tgt); }
          // The stance is a means, not a destination: on reaching it, the park point it measured — a line
          // whose hull margin was read from that stance — becomes the aim.
          if (near && tgt.stage && Math.hypot(ctx.phys.x - tgt.stage.x, ctx.phys.z - tgt.stage.z) < 3.5) {
            tgt.park = tgt.stage.park; tgt.stage = null; tgt.spotFor = null;
            tgt.stageUsed = (tgt.stageUsed || 0) + 1;
          }
          // The exact hull lane into the chosen park point, read every frame — the same number the
          // re-pick test and the aim gate below use, so the three can never disagree.
          let lane = 99;
          if (near && tgt.park) {
            lane = laneMargin(ctx.phys.x, ctx.phys.z, tgt.park.x, tgt.park.z, lineSolids()).m;
            // The parking spot is picked from where the rover stood when it entered the circle. An
            // unstick puts the rover somewhere else entirely, and then it grinds toward a spot it can no
            // longer see: the losing run of pad:industry ended 6.1 m out on the far side of its own ring
            // point. Re-pick whenever the chosen spot has fallen below the lane bar it was picked with, or
            // whenever there is no spot at all — the side that hid the ring may be the side the rover has
            // since driven round.
            if (lane < 0.4 && s.runFrames % 20 === 0) {
              findWayIn(tgt);
              lane = tgt.park ? laneMargin(ctx.phys.x, ctx.phys.z, tgt.park.x, tgt.park.z, lineSolids()).m : 99;
            }
          }
          // Parking is a commitment to a straight line, so it may only be made while that line is open.
          // Distance alone handed over at 10.9 m and then drove the line regardless. Measured 2026-09-26
          // on pad:motor: the stance replay (/tmp/rsb_stances.js) read lane4=0 lane0=0 at every one of the
          // seven stances on that approach — including the one 10.2 m out in the open, where 39 of 72
          // escape bearings were still free — and the blockers were four different discs on four different
          // stances (`motor:pit-desk` r0.75, `motor:lubricant-drums` r0.93, `motor:optimus-02` r0.44,
          // `motor:loose86#0` r0.11), with the free bearings falling 39 → 20 → 5 → 1 → 0 as the rover
          // entered. So the lane does close on the way in, and a line committed at the handover cannot be
          // driven. When it closes the waypoint falls back to the cruise planner — aimed at the entry
          // stance if one has been found, at the pad centre otherwise — and the lane re-opens as soon as
          // the hull is past the obstruction.
          // The bar has to be one-way, though: measured 2026-09-27 on the whole 4 s run-up of
          // pad:industry's failed leg (240-frame decision trace, tools/logs/tour-130-decwin.log), `lane`
          // crossed 0.4 seven times in 240 frames (0.31 → 1.08 → 0.26 → 1.00 …) and every frame below the
          // bar handed the waypoint to the cruise planner — which reads a clear 18 m ray over the pad,
          // commands gas 1 at 8-11 m/s, and carries the hull past the circle it was entering. The pad's
          // own legs stand inside that circle (`industry:pad3#0/#1/#2` at 2.5 m off centre), so on the
          // last metres the line always grazes something: an entry bar of 0.4 m is reachable, a *held* bar
          // of 0.4 m is not, and a rule that needs both disarms exactly where slowing down was the point.
          // So the commit is made at 0.4 and kept until the line actually crosses a solid (lane < 0),
          // which is what the driving in this branch does with a grazing line anyway: the detour aim at
          // `tgt.spot` stays bounded by the distance to the spot, so the rover creeps around the leg
          // instead of being released back onto the road.
          const heldLine = tgt.parkArmed === tgt.park;
          const parking = near && (!tgt.park || lane >= (heldLine ? 0 : 0.4));
          if (parking && tgt.park && lane >= 0.4) tgt.parkArmed = tgt.park;
          // What the clock is actually spent on. `parkT` is seconds this waypoint was steered by the
          // parking controller rather than the whisker planner; `handed` counts the frames the handover
          // fired while the rover was still outside the clean 9 m circle.
          if (parking) { tgt.parkT += dt; if (dNow >= 9) tgt.handed++; }
          const blind = parking && !tgt.park;
          sigPark = parking ? 1 : 0; sigBlind = blind ? 1 : 0;
          const park = blind ? { x: tgt.x, z: tgt.z } : tgt.park;
          // Straight in only while the lane is clear at hull resolution. The moment it is not, the last
          // approach is an avoidance problem like any other and the whisker planner takes the park point as
          // its goal. Measured 2026-09-26 on pad:motor: the run filed `no-net-progress` 9.5 m out, *outside*
          // the 3.9 m circle it was parking into, with the hull at gap -0.01 against `motor:optimus-02` and 4
          // of 72 escape bearings free — all of them pointing away from the pad. A spot inside the circle does
          // exist on parkSpot's own sampler (33 of its 125 points stand at the 0.4 m bar), so the defect was
          // never the spot: a rover enters on an arc, and the parking aim had no whiskers to follow that arc
          // around an obstruction that stands between the stance and the circle.
          // The three aims are mutually exclusive, and the pedal needs to know which one is live.
          const toStage = !(parking && !blind) && tgt.stage;
          let b;
          if (parking && !blind) {
            const dPark = Math.hypot(park.x - ctx.phys.x, park.z - ctx.phys.z);
            if (laneMargin(ctx.phys.x, ctx.phys.z, park.x, park.z, lineSolids()).m >= 0.4) {
              tgt.spotFor = null;
              b = { a: Math.atan2(park.x - ctx.phys.x, park.z - ctx.phys.z), r: dPark };
            } else {
              if (tgt.spotFor !== park) tgt.spotFor = park, tgt.spot = { x: park.x, z: park.z, detour: 0 };
              b = pick(tgt.spot);
              b.r = Math.min(b.r, dPark);   // the room to stop in is still bounded by the spot, not the ray
            }
          } else if (toStage) {
            tgt.stageAim = (tgt.stageAim || 0) + 1;
            // Whether the rover got anywhere near the stance it was aimed at for those 609 frames. Without
            // this the column cannot tell "the adoption gate refused a reached stance" from "the stance was
            // never reached" — and the two have opposite fixes (`near` in the gate vs the approach line).
            tgt.stageBest = Math.min(tgt.stageBest === undefined ? 99 : tgt.stageBest,
              Math.hypot(ctx.phys.x - tgt.stage.x, ctx.phys.z - tgt.stage.z));
            // Driven like any other cruise point, whiskers and all: the apron it crosses is the cluttered
            // part of the map, and an aim with no way round an obstacle is the aim that wedges.
            b = pick(tgt.stage);
          } else if (!parking && tgt.park) {
            // The band between the 17 m search ring and the handover circle used to be steered at the
            // waypoint's own centre even after `parkSpot` had answered with a standable point on the open
            // side of it. Measured 2026-09-26 on pad:motor (full-route decision trace, `v=tourtrace1`): a
            // park point at (-1.1,-50) sat in `tgt.park` for all 240 traced frames of the leg while
            // `parking` read 0 on every one of them — `near` wants 10.9 m and the whisker planner, aimed
            // at the centre straight through the pad's own props, held the hull at 12-26 m for 12 s and
            // then led it down the crease at (-9.6,-56.7) into three `no-net-progress` rescues without
            // ever sampling the line it had already chosen. The entry point the search picked *is* the
            // goal out there; the handover circle only decides who does the steering inside it. The
            // detour side has to live on a stable object (`pick` writes it onto its argument), so the
            // point is mirrored once per park pick rather than rebuilt every frame.
            if (tgt.approachFor !== tgt.park) {
              tgt.approachFor = tgt.park;
              tgt.approach = { x: tgt.park.x, z: tgt.park.z, detour: 0 };
            }
            b = pick(tgt.approach);
          } else b = pick(tgt);
          s.aim = b.a;
          const err = wrap(b.a - ctx.phys.yaw);
          // The wheel model is inverted relative to bearing math: positive steer rotates yaw
          // downwards, so closing a negative heading error takes positive pedal. Commanding
          // sign(err) instead makes the autopilot fight its own target and wander off the map.
          if (Math.abs(err) < 1.6 || !s.turnDir) s.turnDir = -Math.sign(err) || 1;
          input.inp.steer = s.turnDir * Math.min(1, Math.abs(err) * (parking && !blind ? 2.2 : 1.2));
          // Trace-only: the controller's own readings on the frames that lead to a wedge, so the next
          // hypothesis is argued against what `parking` and `lane` actually said rather than against a
          // 2 s sample grid that cannot see the 0.5 s in which the lane closed.
          if (opts.traceAll && s.runFrames % 3 === 0) {
            s.dec.push([+s.t.toFixed(1), +ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1), +dNow.toFixed(1),
              parking ? 1 : 0, blind ? 1 : 0, lane > 9 ? 9 : +lane.toFixed(2),
              park ? +park.x.toFixed(1) : -999, park ? +park.z.toFixed(1) : -999,
              tgt.stage ? +tgt.stage.x.toFixed(1) : -999, tgt.stage ? +tgt.stage.z.toFixed(1) : -999,
              +ctx.phys.speed.toFixed(1), +input.inp.gas.toFixed(2),
              +rangeOf(ctx.phys.x, ctx.phys.z, b.a).toFixed(1), +err.toFixed(2)]);
            if (s.dec.length > 240) s.dec.shift();
          }
          // Speed limit from the room the aim actually has. Pedal curve measured on this build, settled
          // on open ground (`/tmp/rsb_gascurve.js`): 0.2-0.25 does not move the rover at all, 0.35 →
          // 4.3 m/s, 0.45 → 7.7, 0.6 → 9.6, 0.85 → 13.5, 1 → 14.4. Braking covers ≈0.15·v² metres
          // (7.7 → 6.6 m, 11.9 → 24.6, 14.4 → 30.8), so stopping inside `r` metres of clear ground takes
          // v ≤ r/0.15. The whisker planner's look-ahead is 6 + 0.7v, i.e. 15.8 m at full speed — half
          // the distance to a stop — so the rule this replaces (full pedal unless the heading error is
          // over 69°) sent the audit into a pad apron at 12-14 m/s with 0-3 m of free range in front of
          // it, which it could neither stop inside nor turn inside. It swung out onto a 15-25 m arc
          // around the pad instead: `tap:habitat` circled for 25 s + a 25 s retry at 18-30 m of a 9 m
          // circle, every sample row reading gas 1 at 13 m/s. The pedal now comes from the measured
          // plateaus (cut at the geometric mean of adjacent ones) and heading error only steers.
          // `room` is the smaller of the clear ground ahead and the distance to the point it means to
          // stop at; the ray runs to 32 m because the whisker ray's own 18 m ceiling would cap the
          // rover below its top speed on open road, where the limit is sight, not clutter.
          // Tried and withdrawn the same day: capping by the *worst* ray over the headings between the
          // current yaw and the aim, on the argument that a turning vehicle occupies the whole sweep and
          // `pad:motor`'s crease was entered at `winV 11.96`. Measured on the five legs it was worse on
          // every one — motor 2 rescues → 3, tap:habitat 0 → 2, and the motor lap count fell 20 → 6. The
          // reason is the `Math.max(2, room)` floor below: a blocked sweep cannot stop the rover, it can
          // only make it crawl into the same pocket, where `no-net-progress` then files it. So the
          // clearance the turn needs belongs in the bearing the planner picks, not in the pedal.
          const see = Math.min(rangeOf(ctx.phys.x, ctx.phys.z, b.a, 32), 32);
          // An entry stance bounds the pedal the same way a park point does: it is a point to arrive at,
          // not a point to drive through at 13 m/s, and the apron past it is the clutter the last section
          // is about.
          // The parking leg's room is measured *along the heading*, not to the point. Measured 2026-09-27
          // on the last 3 s of pad:industry's failed leg (240-frame decision trace with the yaw and the
          // raw bearing to the spot added, tools/logs/tour-130-yawprobe.log): the spot stood 2.8 m off the
          // bow, `steer` held at full lock for the whole window, and the bearing error to that spot grew
          // from 1.20 to 1.94 rad anyway — the hull only swung 0.36 rad in 0.6 s at 5.0 m/s, i.e. an ~8 m
          // turning circle against a 2.8 m offset. The rover drove the arc past its own parking spot, the
          // lane then read negative on the way out, and the next re-pick handed it a spot on the far side,
          // which it also sailed past: `best 4.1 m / r 3.9 m, dwell 0.0 s` on both laps of both reps.
          // Projecting the room onto the heading is what closes that loop: an unaligned spot is a spot to
          // stop at and turn into, and the crawl speed is measured to be enough (the same trace turns 1.15
          // rad in 1.2 s at 0.4-2.2 m/s). Cosine, clamped at a right angle, so an approach that already
          // aims at its spot pays nothing for the change: measured on the whole lap
          // (tools/logs/tour-300-align.log) the six other pad legs kept their dwell and the route closed
          // a full circle for the first time — districts 7/7, streets 23/24, points 21/22.
          const align = Math.cos(Math.min(Math.abs(err), Math.PI / 2));
          // Tried and withdrawn on the same day as the census that motivated it: capping the cruise
          // branch by `dNow` as well, on the argument that the hand-over at `min(16, r+7)` = 10.9 m
          // arrives before the 18 m a 11 m/s stop needs. Measured on the whole lap
          // (tools/logs/tour-300-brakecap.log) it is a *worse* lap: `pad:motor` 14.4 → 24.7 s,
          // `tap:habitat` 14.8 → 22.7 s, districts 7/7 → 6/7, and the first `no-net-progress` wedge of
          // the run at the motor pad. That is the same failure the worst-ray cap above died of: arriving
          // slower does not avoid the pocket, it lets the rover crawl into it. The overshoot is real but
          // it is a bearing problem, not a pedal problem.
          const room = parking && !blind ? Math.min(see, b.r * align)
            : toStage ? Math.min(see, Math.hypot(tgt.stage.x - ctx.phys.x, tgt.stage.z - ctx.phys.z) + 3)
            : see;
          const vCap = Math.sqrt(Math.max(2, room) / 0.15);
          // What physics receives is this plateau plus one frame of the pedal follower's own travel
          // toward the held KeyW (`approach(0.6, 1, 3.6, 1/60)` = 0.66, input.js:60-66), because the
          // autopilot writes the command and the game reads the keyboard. The offset is constant, so the
          // plateaus still order the approaches — but the numbers above are the *command*, not the torque.
          input.inp.gas = vCap < 5.75 ? 0.35 : vCap < 8.6 ? 0.45 : vCap < 11.8 ? 0.6 : 1;
          input.inp.brake = ctx.phys.speed > vCap * 1.25 ? 1 : 0;
        }
        const before = [ctx.phys.x, ctx.phys.z];
        const throttle = input.inp.gas;
        // The divergence probe: one row every 15 frames carrying everything the next frame is built
        // from, at six decimals on the pose. With the world clock, the day, the weather and the pedals
        // all pinned, two reps of one build still drove different laps — 1341 m / 11 rescues against
        // 1584 m / 0 (tools/logs/tour-300-pin-{f,g,h}.log) — so something inside a frame is not a
        // function of the sim. This row names the first field that splits: a decision column
        // (`gas`/`steer`/`park`/`blind`) splitting on an identical pose is the planner, a pose column
        // splitting on identical decisions is the physics.
        if (opts.sig && s.runFrames % 15 === 0) s.sig.push([+s.t.toFixed(2), ctx.phys.x.toFixed(6),
          ctx.phys.z.toFixed(6), ctx.phys.y.toFixed(5), ctx.phys.yaw.toFixed(6), ctx.phys.speed.toFixed(5),
          ctx.phys.lateral.toFixed(5), +input.inp.gas.toFixed(4), +input.inp.steer.toFixed(4), s.wp,
          f, sigPark, sigBlind, ctx.phys.onFloor ? 1 : 0, ctx.phys.grounded ? 1 : 0,
          +grid.battery.toFixed(6), +grid.dead, rescue.phase,
          // The last four are the *inputs* to the frame, not its output: `lastWind` is the object handed
          // to `phys.update`, and the collider count is the array it was handed with. Pinning the pose,
          // the clock, the day and the storm bearing still left the two reps splitting by t=0.25 s
          // (x -0.019715 vs -0.019694, tools/logs/tour-180-sig-{m,n}.log) while every sampled field
          // agreed at t=0 except `battery` — so whatever seeds it is something the row did not read.
          ctx.lastWind ? +ctx.lastWind.soft.toFixed(6) : -1, ctx.lastWind ? +ctx.lastWind.gust.toFixed(6) : -1,
          ctx.lastWind ? +ctx.lastWind.vx.toFixed(6) : -1, ctx.base.colliders.length,
          // Round two of the same question: with the weather clock zeroed the wind agreed from 0.25 s on
          // (wvx 1.603153 in both, tools/logs/tour-180-sig-{r,s}.log) and the pose still split by 9e-5 m.
          // So the seed is an input the row has not read yet — the rest of the hull's own state, the two
          // pedals this probe could not see, and a fingerprint of the collider array (its length agreed,
          // but its *order* feeds the solver's float summation).
          +input.inp.brake.toFixed(3), +input.inp.drift.toFixed(3), +ctx.phys.vy.toFixed(6),
          +ctx.phys.windLoad.toFixed(6), +ctx.phys.groundY.toFixed(6), +ctx.phys._acc.toFixed(9),
          ctx.phys.drifting ? 1 : 0, +s.turnDir.toFixed(3),
          ctx.base.colliders.reduce((t2, c) => t2 + c.x * 31 + c.z * 7, 0).toFixed(3)]);
        update(dt);
        s.t += dt;
        // A connectivity audit measures the roads, not the power mission. A dead cell force-teleports
        // the rover back to the hub, and that discontinuity eats the clock and shows up as "never
        // reached" — so `keepPower` tops the cell up every quarter-second for the whole run. The
        // 5-minute full-route regression is deliberately NOT given this: it drains for real.
        if (opts.keepPower && s.runFrames % 15 === 0) { grid.battery = 1; grid.dead = false; grid.lowWarned = false; }
        input.inp.brake = recovering || (holding && parkBrake()) ? 1 : 0;   // read() re-derives pedals from the key set
        const step = Math.hypot(ctx.phys.x - before[0], ctx.phys.z - before[1]);
        // A frame that starts with the rover here and ends 50 m down the map is not driving, and the
        // sim owns exactly one legitimate way to do it: the teleport network, which force-homes the
        // rover to the hub the moment the cell dies. The hop is therefore measured against where the
        // *last frame* ended, classified, and only a frame the wheels actually cover is allowed into
        // the metrics that claim to describe the road. Counting a hand-off as a stride made
        // `maxStepMetres` read 57.64 — indistinguishable from a collision blow-through — while the
        // ring-depth and sink counters, which only ever see real contact, stayed at zero; and the
        // odometer quietly added the jump to the distance driven.
        const hop = Math.hypot(ctx.phys.x - s.prevPos[0], ctx.phys.z - s.prevPos[1]);
        const teleported = hop > 8;
        if (teleported) {
          s.events.push({ t: +s.t.toFixed(1), kind: 'teleport', from: s.prevPos.map(v => +v.toFixed(1)),
                          to: [ctx.phys.x, ctx.phys.z].map(v => +v.toFixed(1)), metres: +hop.toFixed(1),
                          battery: +grid.battery.toFixed(3) });
        } else {
          s.dist += step;
          s.maxStep = Math.max(s.maxStep, step);
        }
        s.peakSpeed = Math.max(s.peakSpeed, ctx.phys.speed);
        const _sf = ctx.env.state.stormF;
        if (_sf > s.stormMax) s.stormMax = _sf;
        if (ctx.stormField.speed > s.windMax) s.windMax = ctx.stormField.speed;
        if (_sf > 0.15) s.stormFrames++;
        const pen = penAt(ctx.phys.x, ctx.phys.z);
        if (pen.p > 0.05) {
          s.penFrames++;
          if (s.clipLog.length < 12) s.clipLog.push({
            t: +s.t.toFixed(1), pen: +pen.p.toFixed(2), pos: [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)],
            step: +step.toFixed(2), speed: +ctx.phys.speed.toFixed(1), rescue: rescue.phase || null,
            solid: `${pen.who.prop || pen.who.name || 'disc'}@${pen.who.x.toFixed(1)},${pen.who.z.toFixed(1)}r${pen.who.r.toFixed(1)}` });
        }
        if (pen.p > s.worstPen) { s.worstPen = pen.p; s.penPos = [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1), tgt.name]; }
        const sink = ctx.phys.y - 0.46 - surfaceAt(ctx.phys.x, ctx.phys.z);
        if (sink < -0.1 && !ctx.phys.onFloor) s.sinkFrames++;
        if (sink < s.worstSink) { s.worstSink = sink; s.sinkPos = [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)]; }
        if (ctx.teleOpen) s.gated++;
        s.prevPos = [ctx.phys.x, ctx.phys.z];
        if (grid.dead !== s.prevDead) {
          s.events.push({ t: +s.t.toFixed(1), kind: grid.dead ? 'battery-dead' : 'battery-restored',
                          pos: [ctx.phys.x, ctx.phys.z].map(v => +v.toFixed(1)), battery: +grid.battery.toFixed(3) });
          s.prevDead = grid.dead;
        }
        // A stall is a *continuous* condition, so the window that measures one has to be continuous
        // too. The bar used to test the throttle on the filing frame alone, and every other lever the
        // audit owns moves that frame: the whisker planner creeps a final approach at gas 0.35, the
        // audit's own 1.4 s back-out (`recovering`) and its parks (`holding`) take the foot off the
        // pedal, and the pedals are released outright between chunks. The detector the player actually
        // depends on, `rescueWatch`, erases its clock whenever push < 0.15 — so a window threaded
        // through a recovery files `stalls: 1, rescues: 0`, a reading that cannot tell a broken unstick
        // from a test that measured its own brake lights. Now only an unbroken window files, and the
        // near-misses it refuses are counted, so tightening the bar cannot hide anything.
        const breakWhy = throttle <= 0.4 ? `gas ${throttle.toFixed(2)}`
                       : recovering ? 'audit back-out' : holding ? 'audit park'
                       : grid.dead ? 'battery dead' : null;
        if (breakWhy) { s.windowClean = false; if (s.windowBreak === null) s.windowBreak = breakWhy; }
        if (s.t - s.markT >= 4) {
          const prog = Math.hypot(ctx.phys.x - s.markX, ctx.phys.z - s.markZ);
          if (prog < 1.5) {
            // A refused window is not evidence of nothing — it is a near-miss the bar could not
            // adjudicate, so it stays in the report where a 0 would otherwise read as "never happened".
            // And it names the lever that refused it: "the ground did not move for 4 s, but a park was
            // inside the window" only answers the next question if the park has a name and a time.
            if (!s.windowClean && throttle > 0.4 && !grid.dead) {
              s.glimpses++;
              if (s.glimpseLog.length < 6) s.glimpseLog.push({
                t: +s.t.toFixed(1), broke: s.windowBreak, wp: tgt.name,
                pos: [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)], metresIn4s: +prog.toFixed(2),
                speed: +ctx.phys.speed.toFixed(2), gas: +throttle.toFixed(2), y: +ctx.phys.y.toFixed(2),
                grounded: ctx.phys.grounded, battery: +grid.battery.toFixed(3), touching: touched() });
            }
          }
          if (prog < 1.5 && s.windowClean) {
            // file by pocket, not by frame: one wedge visited 20 times is one defect, and a 5-minute
            // run has to fit its whole report in one tool result
            const ck = `${Math.round(ctx.phys.x / 6)},${Math.round(ctx.phys.z / 6)}`;
            const old = s.stallCells.get(ck);
            if (old) { old.n++; old.lastT = +s.t.toFixed(1); }
            else s.stallCells.set(ck, { pos: [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)], n: 1, firstT: +s.t.toFixed(1), lastT: +s.t.toFixed(1),
                          wp: tgt.name, metresIn4s: +prog.toFixed(2),
                          yaw: +ctx.phys.yaw.toFixed(2), speed: +ctx.phys.speed.toFixed(2),
                          vf: +(ctx.phys.vx * Math.sin(ctx.phys.yaw) + ctx.phys.vz * Math.cos(ctx.phys.yaw)).toFixed(2),
                          vxz: [+ctx.phys.vx.toFixed(2), +ctx.phys.vz.toFixed(2)],
                          grounded: ctx.phys.grounded, onFloor: ctx.phys.onFloor,
                          y: +ctx.phys.y.toFixed(2), groundY: +ctx.phys.groundY.toFixed(2),
                          slope: +surfaceSlope(ctx.phys.x, ctx.phys.z).toFixed(2),
                          enginePower: +ctx.phys.enginePower.toFixed(2),
                          pickRange: +rangeOf(ctx.phys.x, ctx.phys.z, ctx.phys.yaw).toFixed(1),
                          touching: touched(), battery: +grid.battery.toFixed(3),
                          teleOpen: ctx.teleOpen, demoPin: !!ctx.demoPin,
                          // The unstick's own reading at the instant the audit files. "Stuck" is one
                          // condition and two implementations of it (the audit's 4 s net bar, the
                          // rescue's 2.2 s net bar), and a stall the game leaves unrescued is only a
                          // defect if the two disagree about the *same* frames. Without this the
                          // report says `stalls: 1, rescues: 0` and the next question — did the rover
                          // ever sit still with the throttle buried, or did the audit's own 1.4 s
                          // brake-out cancel its net progress while the wheels were free? — has no
                          // answer in the data.
                          unstick: { win: rescue.markT ? +(ctx.elapsed - rescue.markT).toFixed(2) : null,
                            net: rescue.markT ? +Math.hypot(ctx.phys.x - rescue.markX, ctx.phys.z - rescue.markZ).toFixed(2) : null,
                            winV: rescue.markT ? +rescue.markV.toFixed(2) : null,
                            push: +Math.max(input.inp.gas, input.inp.brake).toFixed(2),
                            phase: rescue.phase, cool: +rescue.cool.toFixed(2) } });
            s.recoverUntil = s.t + 1.4;
          }
          s.markT = s.t; s.markX = ctx.phys.x; s.markZ = ctx.phys.z; s.windowClean = true;
          // the new window starts on this very frame, so it inherits this frame's lever rather than
          // getting a free clean second that the next frame would have to spend again
          s.windowBreak = breakWhy;
        }
        if (s.runFrames++ % 120 === 0) s.samples.push([+s.t.toFixed(0), +ctx.phys.speed.toFixed(1), s.wp,
          Math.round(Math.hypot(ctx.phys.x - tgt.x, ctx.phys.z - tgt.z)),
          Math.round(Math.atan2(tgt.x - ctx.phys.x, tgt.z - ctx.phys.z) * 57.3),
          Math.round(ctx.phys.yaw * 57.3), Math.round(s.aim * 57.3),
          Math.round(rangeOf(ctx.phys.x, ctx.phys.z, Math.atan2(tgt.x - ctx.phys.x, tgt.z - ctx.phys.z))),
          +input.inp.gas.toFixed(2), +input.inp.steer.toFixed(2)]);
        // "Reached" is the game's own trigger radius, not "came vaguely near": a light pad needs 3.9 m
        // and a sample 4.2 m. A point inside that circle for one frame at 14 m/s is on the road but not
        // worked, and the report says so itself — `dwell` is the seconds spent inside the circle below
        // walking speed, which is the only speed at which the game offers the pad prompt or the lift.
        // A point the driver cannot line up is abandoned after GRACE seconds — it then shows in the
        // report as a miss with its closest approach, instead of stalling the rest of the route.
        const dT = Math.hypot(ctx.phys.x - tgt.x, ctx.phys.z - tgt.z);
        tgt.aimed = true;
        // The lap's best distance, kept at 25 cm so circling at a constant radius does not count as
        // progress. This is the arrival claim: the run has to have *reached* the circle at some point,
        // not merely be inside it on the frame the grace fires.
        if (dT < tgt.lapBest - 0.25) tgt.lapBest = dT;
        if (dT < tgt.aimBest) tgt.aimBest = dT;
        if (tgt.since === null) tgt.since = s.t;
        // Every point is measured on every frame, not only the one being steered at: the hull coming
        // within a pad's own circle is the physical fact the acceptance bar is made of, and it happens
        // whether or not the tour happened to name that point next. `aimed`/`aimBest` above hold the
        // separate, stronger claim that the audit drove to it on purpose.
        for (const p of s.spots) {
          const d = Math.hypot(ctx.phys.x - p.x, ctx.phys.z - p.z);
          if (d < p.best) { p.best = d; p.bestAt = [+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)]; }
          if (d > p.r) continue;
          s.visited.add(p.name);
          // Dwell is the second half of the proof. Touching a circle for one frame at 14 m/s is not a
          // stop the player can act on — the game only offers the pad prompt and the link below walking
          // speed — so every point gets its own seconds spent inside its radius while slow enough.
          if (ctx.phys.speed < 2.5) p.dwell += dt;
        }
        // A fly-through only proves the road exists. `pause` parks the rover inside the trigger circle
        // — braked to a standstill, then off both pedals, which is the state a player is actually in
        // when the pad prompt or the sample lift is offered — and it turns the dwell column into
        // measured standing time instead of one frame of a pass.
        const arrived = tgt.lapBest <= tgt.r || s.t - tgt.since > (opts.grace ?? 25);
        if (arrived && tgt.legT === 0) tgt.legT = s.t - (tgt.since ?? s.t);
        // A leg that *arrives* after ten seconds is where the lap's clock actually goes, and the capture
        // below cannot see it because it triggers on a miss. Same window, same columns, filed under its
        // own name so a slow leg and a failed leg can never be read as each other. It is anchored to the
        // frame `legT` is written: `arrived` stays true through the 1.5 s hold, so testing the live
        // elapsed time instead let an 8.7 s leg cross the ten-second threshold at the end of its own stop
        // and file itself as slow — the hold is not driving.
        if (arrived && opts.traceAll && !tgt.slowTrail && tgt.legT >= 10) {
          const legBack = Math.round(tgt.legT / 0.25);
          tgt.slowTrail = s.dec.map(r => r.join(','));
          tgt.slowXZ = s.trace.slice(Math.max(0, s.trace.length - legBack))
            .filter((_, i) => i % 4 === 0);
        }
        // A leg that ends on the clock instead of on the trigger circle needs its steering history in
        // the report, not only its closest approach: `pad:hub 12.8m aimed` says the road stopped short
        // but not whether the planner was blind, grinding against a wall, or re-routing. `s.samples`
        // already files [t, speed, wp, dist, bearing, yaw, aim, range-to-target, gas, steer] every 2 s,
        // so the leg's own rows are copied out on the frame the grace fires.
        if (arrived && tgt.lapBest > tgt.r && (tgt.legTraces || []).length <= (tgt.retried ? 1 : 0)) {
          tgt.legTraces = (tgt.legTraces || []).concat([s.samples.filter(x => x[2] === s.wp)]);
          // A 2 s sample grid cannot see a leg that ends by the clock without ever stopping: the rows
          // below are the controller's own readings, and `s.dec` is a rolling 12 s window, so this is the
          // run-up to the miss rather than the whole leg. Filed on the grace frame, not on a rescue,
          // because the legs worth asking about (`tap:habitat` burned 25 s at gas 1 and 0 rescues) are
          // precisely the ones that never look like a wedge to the watchdog.
          tgt.decTrails = (tgt.decTrails || []).concat([s.dec.slice(-90).map(r => r.join(','))]);
          // The bearing/range rows say the planner refused the last metres; the ground it refused to
          // cross is only readable off the positions. `s.trace` files one [x,z] every 15 frames
          // (~0.25 s of sim), so the leg's own slice is taken by its elapsed seconds and thinned to
          // roughly one point a second, which is enough to name the disc the approach bends around.
          const back = Math.round((s.t - (tgt.since ?? s.t)) / 0.25);
          tgt.legXZ = s.trace.slice(Math.max(0, s.trace.length - back)).filter((_, i) => i % 4 === 0);
        }
        // The 1.5 s standstill buys a park reading, and a street node has nothing to park at: it is a
        // point on a carriageway centreline, not a place an action happens. Its coverage claim is
        // `best <= r` — the closest the leg came, sampled every frame whether or not the audit stops —
        // so holding here cannot make that claim stronger, it only spends lap budget. Measured on the
        // committed build (tools/logs/tour-300-slowlegs.log: `driven 44/46` at 300 s): the route carries
        // 24 street nodes out of 46 waypoints, so 24 x 1.5 = 36 s of the 300 s run is the audit standing
        // still on tarmac, and the two points that missed are both at the tail of the lap
        // (`south-street:5 36.0/11m aimed` — reached as the target, never closed before the clock ran
        // out — and `sample:2 44.7/4.2m never aimed at` — never even became the target). The pads, taps
        // and samples keep their dwell; that is where `parkΔ` and `dwell` are read from.
        const pause = tgt.kind === 'street' ? 0 : (+opts.pause || 0);
        if (arrived && !tgt.held) { tgt.held = pause; s.holdUntil = s.t + pause; }
        if (arrived && s.t >= s.holdUntil) {
          // Running out of patience on a point is not evidence that the map is broken: an unstick can
          // carry the rover off-route and spend the whole grace window on the detour. So a missed point
          // goes back on the tail of the route once, aimed at from wherever the rover now stands. Two
          // misses is a real defect, and the report labels which points needed the second try.
          if (tgt.lapBest > tgt.r && !tgt.retried && s.t < s.budget - 90) {
            tgt.retried = true; tgt.since = null; tgt.held = 0; tgt.park = undefined;
            tgt.stage = null; tgt.wayT = -9; tgt.parkArmed = null;
            s.route.push(tgt); s.retries++;
          }
          s.wp++;
        }
        if (s.runFrames % 15 === 0) s.trace.push([+ctx.phys.x.toFixed(1), +ctx.phys.z.toFixed(1)]);
        // A rescue is the one event whose approach is worth the bytes: dump what the controller saw in
        // the 4 s before it, then clear the buffer so the next wedge reports its own run-up instead of
        // the previous one's tail.
        if (opts.traceAll && rescue.events.length !== s.nRes) {
          s.nRes = rescue.events.length;
          const ev = rescue.events[rescue.events.length - 1];
          if (s.wedgeTrails.length < 6)
            s.wedgeTrails.push({ t: ev.t, cause: ev.cause, at: ev.pos, wp: tgt.name, n: s.dec.length,
              pocket: ev.pocket || [], trail: s.dec.map(r => r.join(',')).join(' ; ') });
          s.dec.length = 0;
        }
        // A five-minute run is longer than one lap of the map. Recycling the waypoint list keeps the
        // rover rolling instead of parking it at the finish line, and it never teleports: the next lap
        // starts from wherever the last one ended. Re-arming the arrival state is what makes the next
        // lap an actual lap; `retried` is deliberately not cleared, so a point that needed a second try
        // once is a defect named in the report, not one charged again against every later lap.
        if (s.loop && s.wp >= s.route.length) { s.wp = 0; s.laps++; s.spots.forEach(armLap); }
        if (f % 900 === 899 && performance.now() - wall > 9000) break;  // never outlive the call budget
      }
      // The chunk is over: from here the audit thinks, and `simHold()` stops the page advancing at all.
      ctx.qaDriving = false;
      // The pedals still come off, because the last chunk releases `qaDrive` and the game resumes under
      // a player who did not press anything — a rover left accelerating by the audit is a rover that
      // drives off on its own the moment the report prints.
      keys.forEach(k => input.inp.keys.delete(k));
      input.inp.gas = 0; input.inp.steer = 0; input.inp.brake = 0;
      const done = s.t >= s.budget || (!s.loop && s.wp >= s.route.length);
      ctx.qaTrace = s.trace;
      if (done) ctx.qaDrive = null;
      const stalls = [...s.stallCells.values()].sort((a, b) => b.n - a.n);
      // D1's acceptance bar reads this block: every interactive point, the closest the hull ever came,
      // against the radius that point actually needs. `laps` counts *driven* laps: the arrival state is
      // re-armed at every recycle, so a lap is 46 points steered to, not 46 indices skipped.
      //
      // A4's line is "covers all six districts and every street", and a bare fraction cannot be signed
      // off — the bar needs the names, and it needs the reason. A district counts as covered when the
      // run stood on both its light pad and its grid tap. A missing point is labelled `aimed, closest
      // X` when the tour really did steer at it and the road stopped short, and `never aimed` when the
      // clock ran out first. Those two read the same in a count and are entirely different defects.
      const pois = s.spots.filter(p => p.kind !== 'street');
      const streets = s.spots.filter(p => p.kind === 'street');
      const inReach = p => p.best <= p.r;
      const hit = pois.filter(inReach).length;
      const why = p => `${p.name} ${p.best === 1e9 ? 'never-driven' : p.best.toFixed(1) + '/' + p.r + 'm'}` +
                       (p.aimed ? ` aimed, closest-while-aimed ${p.aimBest === 1e9 ? '–' : p.aimBest.toFixed(1)}m`
                                : ' never aimed at');
      const zoneKeys = pois.filter(p => p.kind === 'pad').map(p => p.name.slice(4));
      const zoneOff = zoneKeys.filter(k => !(s.visited.has(`pad:${k}`) && s.visited.has(`tap:${k}`)));
      return { done, simSeconds: +s.t.toFixed(1), metres: Math.round(s.dist), laps: s.laps,
               // `worldClock` is the read that says the run held still: with the page's `update()` held
               // between chunks and the clock pinned at session start, it is `simSeconds` to the frame,
               // in any rep, at any chunk size. When it drifts, a seam leaked and nothing else in this
               // object can be trusted.
               worldClock: +ctx.elapsed.toFixed(2),
               sig: s.sig.map(r => r.join(',')),
               frames: s.runFrames, retries: s.retries,
               coverage: {
                 zones: `${zoneKeys.length - zoneOff.length}/${zoneKeys.length}`, zonesMissing: zoneOff,
                 streets: `${streets.filter(inReach).length}/${streets.length}`,
                 streetsMissing: streets.filter(p => !inReach(p)).map(why),
                 points: `${hit}/${pois.length}`,
                 pointsMissing: pois.filter(p => !inReach(p)).map(why),
                 tourMetres: Math.round(s.tourMetres), greedyMetres: Math.round(s.nnMetres),
                 driven: s.wp, of: s.route.length },
               connectivity: { points: pois.length, touched: hit,
                 trace: s.trace.length,
                 detail: pois.map(p => `${p.name} ${p.best === 1e9 ? 'never' : p.best.toFixed(1)}/${p.r}m` +
                   ` dwell${(p.dwell || 0).toFixed(1)}s${p.retried ? ' retried' : ''} parkΔ` +
                   (p.park ? Math.hypot(p.park.x - p.x, p.park.z - p.z).toFixed(1) : 'none') +
                   // `BLIND` separates two failures that both print parkΔnone: the controller never
                   // armed, versus it armed and finding no point of the trigger circle that a straight
                   // line reaches. The second is a siting fact — the pad is shadowed by its own ring.
                   (p.park === null && p.parkT ? ' BLIND' +
                     (p.parkDiag ? `[cand${p.parkDiag.n} tight${p.parkDiag.tight} nolos${p.parkDiag.nolos}` +
                       ` mMax${p.parkDiag.mMax.toFixed(2)}@r${p.parkDiag.ringMax.toFixed(1)}` +
                       ` laneMax${p.parkDiag.laneMax.toFixed(2)}` +
                       ` by:${p.parkDiag.by ? p.parkDiag.by.prop || 'disc' : 'open'}` +
                       ` laneBy:${p.parkDiag.laneBy ? p.parkDiag.laneBy.prop || 'disc' : 'open'}]` : '') : '') +
                   `${inReach(p) ? '' : ' ✕@' + (p.bestAt || []).join(',') + '→park' + Object.values(p.park || []).join(',')}`),
                 // `traceAll` keeps a leg's steering history even once a later lap reached the point. A
                // leg rig asks "why did the first approach fail", and a run that eventually got there on
                // a second lap is exactly the case where the answer is "the clock, not the map".
                abandon: s.spots.filter(p => p.legTraces && (!inReach(p) || opts.traceAll))
                   .map(p => `${p.name} @${p.x},${p.z} r${p.r} [t,spd,wp,dist,brg,yaw,aim,range,gas,steer] ` +
                     p.legTraces.map(tr => tr.map(r => r.join(',')).join(' ; ')).join(' || ') +
                     ` xz ${JSON.stringify(p.legXZ || [])}` +
                     (p.decTrails && opts.traceAll
                       ? ` [t,x,z,dNow,parking,blind,lane,parkX,parkZ,stageX,stageZ,spd,gas,range,err] ` +
                         p.decTrails.map(tr => tr.join(' ; ')).join(' || ')
                       : '')),
                // `slow` is the same window for the legs that *arrived* late. `abandon` cannot answer
                // where the lap's clock went when the answer is "nowhere, it just took 14 s to get
                // there", and at 300 s for 47 waypoints that tail of ten-seconds-per-leg is what keeps
                // the last two street nodes out of the coverage count.
                slow: s.spots.filter(p => p.slowTrail)
                  .map(p => `${p.name} ${p.legT.toFixed(1)}s @${p.x},${p.z} r${p.r} xz ${JSON.stringify(p.slowXZ || [])}` +
                    ` [t,x,z,dNow,parking,blind,lane,parkX,parkZ,stageX,stageZ,spd,gas,range,err] ` +
                    p.slowTrail.join(' ; ')),
                 // The clock ledger, in the order the tour drove it: seconds spent on each leg, then the
                 // share of that leg the parking controller held, then how many frames the handover fired
                 // outside the clean circle. A coverage miss with no clock against it is only half a
                 // reading — 42 points in 300 s says the map is drivable and the route does not fit, and
                 // which of the two is the defect is the question this column answers. `st N/M aF` is the
                 // entry-stance search: N searches that returned a stance, M times the rover reached one
                 // and took its park line over, F frames the aim was a stance rather than the pad centre.
                 legs: s.route.map(p => `${p.name} ${p.legT ? p.legT.toFixed(1) : '–'}` +
                   `${p.parkT ? 's' + p.parkT.toFixed(1) : ''}${p.handed ? 'h' + p.handed : ''}` +
                   `${p.stageN ? ' st' + p.stageN + (p.stageUsed ? '/' + p.stageUsed : '') +
                     'a' + (p.stageAim || 0) +
                     // `g` = how close the rover came to the stance it was aimed at, `s` = how far that
                     // stance stands off the pad centre (the last one found). Together they say whether
                     // the hand-over was reached and whether `near` could ever have permitted it.
                     (p.stageBest === undefined ? '' : 'g' + p.stageBest.toFixed(1)) +
                     (p.stageD === undefined ? '' : 's' + p.stageD.toFixed(1)) +
                     (p.stageFlip ? 'f' + p.stageFlip : '') : ''}`).join(' '),
                 // [t,x,z,dNow,parking,blind,lane,parkX,parkZ,stageX,stageZ,speed,gas,range,aimErr] every
                 // other frame for the 4 s before each rescue. Only filled on a leg run (`traceAll`),
                 // which is the only run that asks the question.
                 wedges: s.wedgeTrails },
               mps: s.t > 0 ? +(s.dist / s.t).toFixed(2) : 0, peakSpeed: +s.peakSpeed.toFixed(1),
               weather: { stormMax: +s.stormMax.toFixed(2), windMax: +s.windMax.toFixed(1),
                 held: s.weatherHeld,
                 stormPct: Math.round(100 * s.stormFrames / Math.max(1, s.runFrames)) },
               reached: [...s.visited], of: s.route.length,
               stuckPockets: stalls.length,
               stuckFrames: stalls.reduce((a, b) => a + b.n, 0),
               // Near-misses the continuous-window bar refused: the ground did not move for 4 s, but a
               // crawl, a park or one of the audit's own brake-outs was inside the window, so it proves
               // nothing about a wedge. Non-zero with zero pockets is the honest "look here next" flag.
               stallGlimpses: s.glimpses,
               glimpseDetail: s.glimpseLog,
               inputGatedFrames: s.gated,
               // zero clipping means both halves of it: never inside a wall, never under the ground.
               // `maxStepMetres` is the largest ground span the *wheels* covered in one frame — at
               // 15.2 m/s peak that is well under 30 cm — with teleport hand-offs excluded, so a jump
               // here now means the solver moved the rover, not the game.
               clip: { bodyPenMax: +s.worstPen.toFixed(2), bodyPenAt: s.penPos, bodyClipFrames: s.penFrames,
                 sinkMax: +s.worstSink.toFixed(2), sinkAt: s.sinkPos, sinkFrames: s.sinkFrames,
                 maxStepMetres: +s.maxStep.toFixed(2), events: s.clipLog },
               teleports: s.events.filter(e => e.kind === 'teleport').map(e => `${e.metres}m@${e.t}s batt${e.battery}`),
               batteryEvents: s.events.filter(e => /battery/.test(e.kind)).length,
               battery: +grid.battery.toFixed(3), gridOnline: grid.online, realFps: Math.round(ctx.fpsAvg),
               stalls: stalls.slice(0, 8), events: s.events.slice(0, 12),
               rescues: rescue.events.length, rescueLog: rescue.events.slice(-6),
               samples: s.samples.slice(-40) };
    },
    // Deadlock scan. The autopilot only reports the wedges it happens to drive into; this one is
    // exhaustive over the collision map, so a pocket nobody aimed at still shows up. The model is
    // RoverPhysics.step's own: every solid disc is inflated by the 1.6 m body radius, and the tightest
    // arc the rover can steer is WHEELBASE/tan(lock) = 4.24 m.
    // So a slot between two solids is judged twice: wide enough that the body fits (gap >= 2*1.6), too
    // tight to turn inside (gap < 2*1.6 + 2*4.24). Walking such a pinch from the mouth in both
    // directions separates the two real cases — a lane that opens up at both ends, which you drive
    // through, and a slot that closes into a wall, which swallows the rover and gives it back only in
    // reverse, straight out the way it came. Those are the "跑了一会就卡住" spots.
    // The (x, z, heading) BFS below is deliberately symmetric, because reverse gear follows the same
    // arcs: pure geometry can never make a cell "in but not out", and a flood fill that claims
    // otherwise is measuring the wrong thing. The BFS answers the other question — can the rover drive
    // from spawn to every interactive point without ever clipping (goal D3).
    scan: (opts = {}) => {
      const CLEAR = 1.6, TURN = 2.9 / Math.tan(0.60), CELL = 2, NH = 16, STEP = Math.PI * 2 / NH;
      const solids = ctx.base.colliders.filter(c => c.floor === undefined);
      const cname = c => c.prop || c.name || `${Math.round(c.x)},${Math.round(c.z)}r${c.r}`;
      const pois = interactivePoints();
      const wrapA = v => Math.atan2(Math.sin(v), Math.cos(v));

      // ── clearance oracle: metres between the body's skin and the nearest solid (>0 free, <0 buried)
      const B = 32, buckets = new Map();
      const bkey = (i, j) => i * 4096 + j;
      let maxR = 0;
      for (const c of solids) {
        maxR = Math.max(maxR, c.r);
        const k = bkey(Math.floor(c.x / B), Math.floor(c.z / B));
        const a = buckets.get(k); if (a) a.push(c); else buckets.set(k, [c]);
      }
      const scanDiscs = (x, z, range, cb) => {
        const bi = Math.floor(x / B), bj = Math.floor(z / B);
        const reach = Math.ceil((range + Math.max(0, maxR)) / B);
        for (let i = -reach; i <= reach; i++) for (let j = -reach; j <= reach; j++) {
          const list = buckets.get(bkey(bi + i, bj + j));
          if (list) for (const c of list) cb(c);
        }
      };
      const clearAt = (x, z) => {
        let best = 99;
        scanDiscs(x, z, CLEAR + TURN, c => {
          const d = Math.hypot(x - c.x, z - c.z) - c.r - CLEAR;
          if (d < best) best = d;
        });
        return best;
      };

      // ── pinch wedges: solid pairs whose slot admits the body but not a turn
      const SLOT = 2 * CLEAR + 2 * TURN;
      // How much hull daylight makes a mouth driveable is `MOUTH`, in src/world/plan.js — the file that
      // also owns `CORRIDOR`, because the two have to be read against each other: CORRIDOR is 2*BODY_R,
      // so a pair that merely clears it leaves the hull no daylight at all, and the placement rules that
      // lay runs of posts need the same number this scan judges seams by. A second copy here would be a
      // second host for a number whose whole job is to be agreed about.
      // A seam is a joint between two *different* structures that is too narrow to drive through and
      // too wide to read as a wall. The body's stances against such a pair touch both faces at once,
      // so the only way out of the bay is a reverse along the mouth's axis — which a driver arriving
      // crooked does not have. The bar used to stop at 2*CLEAR of raw gap, and that is the exact
      // arithmetic the leak cordon slipped through: ten hazard stakes 3.39 m apart each got an emitted
      // r 0.05 disc, every pair read `gap 3.29 ≥ CORRIDOR` and so was legal ground to the placement
      // rules, while 3.29/2 − 1.6 = 0.045 m of daylight made the ring a closed invisible fence. Under
      // the old bar the pair was excluded from the seam list *because* it passed the corridor, which
      // is how a scan reads green and a soak spends 56 s pinned in one place.
      const seamCand = new Map();
      const found = new Map();
      for (let i = 0; i < solids.length; i++) {
        const a = solids[i];
        for (let j = i + 1; j < solids.length; j++) {
          const b = solids[j];
          const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz);
          if (d > a.r + b.r + SLOT) continue;
          const gap = d - a.r - b.r;
          if (gap >= SLOT) continue;
          const mx = (a.x + b.x) / 2, mz = (a.z + b.z) / 2;
          const ux = -dz / d, uz = dx / d;
          // Whether a pair admits the hull is settled by geometry, not by the width measured along the
          // line of centres. A gap under 2*CLEAR still leaves crescents *beside* the axis where a body
          // touches both faces, and the acceptance soak used one at 03:21: 3.15 m between the spaceport
          // gate and ring-315, nose in, reverse blocked because the arrival heading was 76° off the
          // mouth's axis, and only the rescue's carry got it out. The old `gap < 2*CLEAR ⇒ the rover
          // cannot get in, so it cannot be a pocket` inference missed exactly that stance — and the
          // first fix for it, sampling probes along the perpendicular, over-reported, because a probe
          // 3 m off the axis finds daylight in open ground that has nothing to do with the pinch. The
          // exact statement: the hull's centre must clear each face by CLEAR, so it must lie outside
          // both inflated circles (r + CLEAR each). Those cross iff |ra−rb| ≤ d ≤ ra+rb, and where
          // they cross is precisely the stance that touches both faces.
          const ra = a.r + CLEAR, rb = b.r + CLEAR;
          const mouth = gap / 2 - CLEAR;      // hull daylight along the line of centres
          // The crossing test the paragraph above states, written out as the predicate both consumers
          // need. `pinch` is only a joint if a hull position exists that touches both faces at once.
          const bothBind = d >= Math.abs(ra - rb) && d <= ra + rb;
          let stance = null, pinch = 0;
          if (!bothBind) {
            // No stance touches both faces. Either one disc shadows the other (|ra−rb| > d) or the two
            // inflated circles miss each other entirely (d > ra + rb), and the old code answered that
            // second case by adopting the midpoint of the centres as a "stance where both faces bind
            // equally". That is only true for equal radii: the midpoint is d/2 from each *centre*, so
            // its slack against the two faces is d/2 − ra and d/2 − rb, and with an asymmetric pair the
            // bigger disc swallows it. Measured on the hub drive of 2026-09-26: six of its seven
            // PINNED rows began from such a stance, each one already inside a disc's padded ring by up
            // to 1.47 m (`hub:lamp-ring-2 | hub:loose0#11`, raw gap 5.44, midpoint 0.84 m from a third
            // disc `hub:loose0#1` r0.67). The drive `place()`s the body, which bypasses the solver, so
            // the rig started a *wall contact* and reported the solver's shove as a trap. A stance the
            // physics cannot hold is not a defect to re-site; it is a ruler lying.
            // The pair can still bound a lane, which is what the dead-end analysis below reads, so the
            // midpoint is kept for that — but only where a hull can actually sit.
            if (d > ra + rb && Math.min(d / 2 - ra, d / 2 - rb) >= 0 && clearAt(mx, mz) >= 0) {
              stance = [mx, mz]; pinch = d - ra - rb;
            }
          } else {
            // The pair's cusp: where the hull touches both faces at once. It is where the pocket is,
            // but a third solid can cover it — which is exactly why this joint resisted two rounds of
            // analysis. So the stance kept is the nearest *standable* point that still has both faces
            // binding, chosen by minimising the two slacks over a 1.5 m neighbourhood of the cusp.
            const t = (d * d + ra * ra - rb * rb) / (2 * d);
            const h = Math.sqrt(Math.max(0, ra * ra - t * t));
            const cx = a.x + dx * (t / d), cz = a.z + dz * (t / d);
            for (const sgn of [1, -1]) for (let rr = 0; rr <= 1.5; rr += 0.3) {
              for (let k = 0; k < (rr ? 8 : 1); k++) {
                const px = cx + (ux * h + Math.cos(k * Math.PI / 4) * rr) * sgn;
                const pz = cz + (uz * h + Math.sin(k * Math.PI / 4) * rr) * sgn;
                const fa = Math.hypot(px - a.x, pz - a.z) - a.r - CLEAR;
                const fb = Math.hypot(px - b.x, pz - b.z) - b.r - CLEAR;
                if (fa < 0 || fb < 0 || clearAt(px, pz) < 0) continue;
                if (!stance || fa + fb < pinch) { stance = [px, pz]; pinch = fa + fb; }
              }
            }
          }
          if (!stance) continue;
          // Two discs of ONE structure is a corner, not a joint — the `#n` suffix counts the footprint
          // discs a sign board or a substation is laid out with. A seam is where two *structures* meet.
          const root = c => cname(c).replace(/#\d+$/, '');
          if (gap > 0 && bothBind && mouth < MOUTH && root(a) !== root(b)) {
            const key = root(a) + '|' + root(b) + '|' + Math.round(mx / 4) + ':' + Math.round(mz / 4);
            const prev = seamCand.get(key);
            const e = { a: cname(a), b: cname(b), gap: +gap.toFixed(2),
              daylight: +mouth.toFixed(2),
              slack: +pinch.toFixed(2),
              at: [Math.round(stance[0] * 10) / 10, Math.round(stance[1] * 10) / 10],
              axis: [+ux.toFixed(3), +uz.toFixed(3)] };
            if (!prev || e.gap < prev.gap) seamCand.set(key, e);
          }
          const key = Math.round(mx / 4) + ':' + Math.round(mz / 4);
          const prev = found.get(key);
          if (prev && gap >= prev.gap) continue;
          // naming what closes the end is the difference between re-siting one prop and guessing at three
          const capAt = (x, z) => { let best = 1e9, hit = null; scanDiscs(x, z, CLEAR + TURN, c => {
            const dd = Math.hypot(x - c.x, z - c.z) - c.r - CLEAR; if (dd < best) { best = dd; hit = c; } });
            return hit ? `${cname(hit)} r${hit.r.toFixed(1)}` : null; };
          const run = (sgn) => {
            for (let k = 1; k <= 40; k++) {
              const px = stance[0] + ux * sgn * k, pz = stance[1] + uz * sgn * k;
              const c = clearAt(px, pz);
              if (c < 0) return { len: k - 1, open: false, cap: capAt(px, pz) };   // dead-end slot
              if (c >= TURN) return { len: k, open: true };     // room to pivot: a lane, not a trap
            }
            return { len: 40, open: true };
          };
          const fwd = run(1), back = run(-1);
          const dead = Math.max(fwd.open ? 0 : fwd.len, back.open ? 0 : back.len);
          // under 3 m of dead-end there is no slot to swallow the rover, the two discs are merely
          // neighbours along the same wall; with both ends open it is an ordinary aisle
          if (dead < 3 || (fwd.open && back.open)) continue;
          found.set(key, { a: cname(a), b: cname(b), gap: +gap.toFixed(2),
            margin: +(gap / 2 - CLEAR).toFixed(2),
            at: [Math.round(stance[0] * 10) / 10, Math.round(stance[1] * 10) / 10],
            axis: [+ux.toFixed(4), +uz.toFixed(4)],
            runs: [fwd.len, back.len], dead, caps: [fwd.cap, back.cap] });
        }
      }
      const wedges = [...found.values()].sort((x, y) => x.gap - y.gap);

      // ── grid over the built area (open desert outside it can never trap a rover)
      let x0 = START.pos[0], x1 = x0, z0 = START.pos[1], z1 = z0;
      const grow = (x, z, r) => { x0 = Math.min(x0, x - r); x1 = Math.max(x1, x + r); z0 = Math.min(z0, z - r); z1 = Math.max(z1, z + r); };
      for (const c of solids) grow(c.x, c.z, c.r);
      for (const p of pois) grow(p.x, p.z, 8);
      x0 -= TURN + 6; x1 += TURN + 6; z0 -= TURN + 6; z1 += TURN + 6;
      const W = Math.ceil((x1 - x0) / CELL) + 1, H = Math.ceil((z1 - z0) / CELL) + 1;
      const GX = i => x0 + i * CELL, GZ = j => z0 + j * CELL;
      const slack = new Float32Array(W * H);
      const free = new Uint8Array(W * H);
      for (let i = 0; i < W; i++) for (let j = 0; j < H; j++) {
        const c = clearAt(GX(i), GZ(j));
        slack[i * H + j] = c;
        free[i * H + j] = c >= 0 ? 1 : 0;
      }

      // ── configuration-space BFS: one node per (cell, heading), edges are arcs the rover can steer
      const OFF = [];
      for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) {
        if (di || dj) OFF.push([di, dj, Math.atan2(di, dj)]);
      }
      const EDGES = [];
      for (let h = 0; h < NH; h++) {
        const list = [];
        for (let dh = -1; dh <= 1; dh++) {
          const h2 = (h + dh + NH) % NH;
          // a steered step follows the arc's chord, which points halfway between the two headings.
          // One 22.5° kink over a 2 m step is a 5.1 m radius — wider than the 4.24 m the rover can
          // actually hold, so the model never promises a turn the physics would refuse.
          const chord = (h + dh * 0.5) * STEP;
          for (const [di, dj, b] of OFF) {
            if (Math.abs(wrapA(b - chord)) <= STEP / 2 + 1e-6) list.push([di, dj, h2]);
          }
        }
        EDGES.push(list);
      }
      const seen = new Uint8Array(W * H * NH);
      const queue = new Int32Array(W * H * NH);
      let qh = 0, qt = 0;
      const si = Math.round((START.pos[0] - x0) / CELL), sj = Math.round((START.pos[1] - z0) / CELL);
      if (free[si * H + sj]) for (let h = 0; h < NH; h++) {
        const c = (si * H + sj) * NH + h; seen[c] = 1; queue[qt++] = c;
      }
      while (qh < qt) {
        const c = queue[qh++], h = c % NH, cell = (c - h) / NH;
        const i = (cell / H) | 0, j = cell % H;
        for (const [di, dj, h2] of EDGES[h]) {
          const ni = i + di, nj = j + dj;
          if (ni < 0 || nj < 0 || ni >= W || nj >= H) continue;
          const ncell = ni * H + nj;
          if (!free[ncell]) continue;
          const n = ncell * NH + h2;
          if (!seen[n]) { seen[n] = 1; queue[qt++] = n; }
        }
      }
      const reached = new Uint8Array(W * H);
      for (let c = 0; c < seen.length; c++) if (seen[c]) reached[(c / NH) | 0] = 1;
      const verdicts = pois.map(p => {
        const pi = Math.round((p.x - x0) / CELL), pj = Math.round((p.z - z0) / CELL);
        let best = null, bd = 13;
        for (let di = -6; di <= 6; di++) for (let dj = -6; dj <= 6; dj++) {
          const i = pi + di, j = pj + dj;
          if (i < 0 || j < 0 || i >= W || j >= H) continue;
          const d = Math.hypot(GX(i) - p.x, GZ(j) - p.z);
          if (d < bd && free[i * H + j] && reached[i * H + j]) { bd = d; best = [Math.round(GX(i)), Math.round(GZ(j))]; }
        }
        return { poi: p.name, at: [Math.round(p.x), Math.round(p.z)], r: p.r,
          slack: +slack[pi * H + pj].toFixed(2), park: best ? Math.round(bd) : null };
      });

      // ── terrain: the grade the wheels have to hold, and dune crests that would hang them.
      // Beyond r=105 the world is the boundary dune ring: too steep to climb is the point of it, so it
      // is not a defect and is kept out of the report.
      let maxSlope = 0, maxAt = null, steep = 0;
      const steepList = [], bumpSeen = new Map();
      for (let i = 1; i < W - 1; i++) for (let j = 1; j < H - 1; j++) {
        const cell = i * H + j;
        if (!free[cell] || !reached[cell]) continue;
        const x = GX(i), z = GZ(j);
        if (Math.hypot(x, z) > 105) continue;
        const s = surfaceSlope(x, z);
        if (s > maxSlope) { maxSlope = s; maxAt = [Math.round(x), Math.round(z)]; }
        if (s > 0.70) { steep++; if (steepList.length < 8) steepList.push({ at: [Math.round(x), Math.round(z)], deg: Math.round(Math.atan(s) * 180 / Math.PI) }); }
        const h0 = surfaceAt(x, z);
        let ring = -1e9;
        for (const [ox, oz] of [[1.45, 0], [-1.45, 0], [0, 1.45], [0, -1.45]]) ring = Math.max(ring, surfaceAt(x + ox, z + oz));
        const crest = h0 - ring;
        if (crest > 0.2) {
          const k = Math.round(x / 6) + ':' + Math.round(z / 6);
          const prev = bumpSeen.get(k);
          if (!prev || crest > prev.lift) { bumpSeen.set(k, { at: [Math.round(x), Math.round(z)], lift: +crest.toFixed(2) }); }
        }
      }
      const bumpList = [...bumpSeen.values()].sort((a, b) => b.lift - a.lift);

      // A pocket is a defect by how far it makes you back out, not by how tight it is. Reverse gear
      // works out of every wedge in this world *that the rover is lined up with* — all 17 were driven
      // into and out of with the real physics on 2026-09-21, and the tightest of them (0.28 m of side
      // slack, both faces touching) still walked out under power at 9.6 m/s. The rule this replaced —
      // "tight enough that both push-out normals cancel ⇒ throttle buys nothing" — was a guess that
      // measurement falsified, so it is gone. What is left is the thing a player actually reports as
      // stuck: a long blind alley. Measured reverse speed is 3–6 m/s, so under ALLEY metres of dead
      // run the escape is a one-second tap on the brake pedal and not worth re-siting a landmark for.
      // The same 2026-09-21 experiment is what the `seams` report below exists to catch, though: its
      // premise ("reverse works out of every wedge") held for all 17 samples and did not hold for a
      // seam entered 76° off its axis, where the back-out phase failed and only the rescue's carry
      // cleared it. Length is the right bar for alleys; it is silently the wrong bar for seams.
      const ALLEY = 15;
      // And an alley has to be walked, not extrapolated. The axis probe above flies straight out of
      // the pinch, so on a bending aisle it wanders into a wall a driver never touches: three hub
      // wedges reported 16–19 m of dead run that way, and driving a rover into all three with the
      // real physics cleared two of them outright — it coasted through into open ground without
      // ever jamming. So a candidate over the threshold is re-measured along the aisle's spine: step
      // a metre, then keep whichever of straight-on, left-of-it or right-of-it has the most
      // daylight, which is what a driver does. Only that number is allowed to call a trap.
      const spineBlind = (w) => {
        let worst = 0;
        for (const sgn of [1, -1]) {
          let px = w.at[0], pz = w.at[1], ax = w.axis[0] * sgn, az = w.axis[1] * sgn;
          let len = 0, open = false;
          while (len <= 40) {
            let bx = px + ax, bz = pz + az, bc = clearAt(bx, bz);
            for (const [nx, nz] of [[-az, ax], [az, -ax]]) for (const f of [0.6, 1.2]) {
              const cx = px + ax + nx * f, cz = pz + az + nz * f, c = clearAt(cx, cz);
              if (c > bc + 0.05) { bc = c; bx = cx; bz = cz; }
            }
            if (bc >= TURN) { open = true; break; }        // room to pivot: the aisle let out
            if (bc < 0) break;                             // this step is the wall; stop short of it
            const st = Math.hypot(bx - px, bz - pz);
            if (st < 0.25) break;                          // no way forward on any bearing
            ax = (bx - px) / st; az = (bz - pz) / st; px = bx; pz = bz; len += st;
          }
          if (!open) worst = Math.max(worst, Math.round(len));
        }
        return worst;
      };
      // A pocket you can never drive into is scenery, not a defect — so every candidate is tested
      // against the configuration-space BFS before it may be reported. Five cells of slack either way,
      // because the BFS quantises headings to 22.5° and positions to 2 m.
      const nearReach = (x, z) => {
        const ci = Math.round((x - x0) / CELL), cj = Math.round((z - z0) / CELL);
        for (let di = -2; di <= 2; di++) for (let dj = -2; dj <= 2; dj++) {
          const i = ci + di, j = cj + dj;
          if (i < 0 || j < 0 || i >= W || j >= H) continue;
          if (reached[i * H + j]) return true;
        }
        return false;
      };
      for (const w of wedges) {
        w.entered = nearReach(w.at[0], w.at[1]);
        w.blind = w.dead >= ALLEY ? spineBlind(w) : w.dead;
        w.trap = w.entered && w.blind >= ALLEY;
      }
      const traps = wedges.filter(w => w.trap);
      // Reachability here is the loose test on purpose. The BFS quantises positions to 2 m cells, and
      // a seam's standable crescent is narrower than a cell — the gate↔ring-315 joint that pinned the
      // soak's rover was invisible to `reached`, so a bar built on it filters out the defect class it
      // is meant to catch. What the analytic list can promise is that ground this tight exists next to
      // a drive-reached cell; whether a driver actually gets caught in it is the driven test's job.
      const seamList = [...seamCand.values()].filter(s => nearReach(s.at[0], s.at[1]))
        .sort((x, y) => y.daylight - x.daylight);
      const slivers = [];
      for (let c = 0; c < free.length; c++) if (free[c] && !reached[c]) {
        const i = (c / H) | 0, j = c % H;
        slivers.push([Math.round(GX(i)), Math.round(GZ(j))]);
      }

      // ── enclosure census: every rule above blames one mouth at a time, but a cordon is a compound
      // object — ten stakes that each pass their neighbour can still shut a room, and the room is the
      // defect. So the built area is flooded at a resolution finer than the hull (0.5 m against the 2 m
      // the reachability BFS quantises to; a 4.5 cm slit is invisible at 2 m, which is how the leak
      // ring stayed off every list while a soak rover lost 56 s inside it), using physics' own keep-out
      // — a disc's r plus CLEAR, and CLEAR is BODY_R, so this is the same wall the collision resolves
      // against rather than a second opinion of it. Any connected ground the hull may stand on but
      // nowhere pivot is a cup: you leave along the axis you arrived on, or not at all.
      const EC = 0.5;
      const EW = Math.ceil((x1 - x0) / EC) + 1, EH = Math.ceil((z1 - z0) / EC) + 1;
      const esc = new Float32Array(EW * EH);
      for (let i = 0; i < EW; i++) for (let j = 0; j < EH; j++) esc[i * EH + j] = clearAt(x0 + i * EC, z0 + j * EC);
      const cid = new Int32Array(EW * EH).fill(-1);
      const comps = [];
      // 4-neighbour, not 8: a diagonal hop would clear a corner the hull cannot pass. What the
      // orthogonal fill can still miss is the sagitta of a 0.5 m chord across a 1.6 m keep-out — under
      // 2 cm — and every pocket this reports is driven before it is called a defect.
      for (let s = 0; s < esc.length; s++) {
        if (esc[s] < 0 || cid[s] >= 0) continue;
        const id = comps.length, st = [s];
        const rec = { cells: 0, pivot: 0, maxClear: -99, at: [0, 0], wx: 1e9, ex: -1e9, wz: 1e9, ez: -1e9, edge: false, pois: [] };
        cid[s] = id;
        while (st.length) {
          const c = st.pop(), i = (c / EH) | 0, j = c % EH;
          const px = x0 + i * EC, pz = z0 + j * EC;
          rec.cells++;
          if (esc[c] >= TURN) rec.pivot++;
          if (esc[c] > rec.maxClear) { rec.maxClear = esc[c]; rec.at = [px, pz]; }
          if (px < rec.wx) rec.wx = px; if (px > rec.ex) rec.ex = px;
          if (pz < rec.wz) rec.wz = pz; if (pz > rec.ez) rec.ez = pz;
          if (i === 0 || j === 0 || i === EW - 1 || j === EH - 1) rec.edge = true;
          for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
            const ni = i + di, nj = j + dj;
            if (ni < 0 || nj < 0 || ni >= EW || nj >= EH) continue;
            const n = ni * EH + nj;
            if (esc[n] >= 0 && cid[n] < 0) { cid[n] = id; st.push(n); }
          }
        }
        comps.push(rec);
      }
      for (const p of pois) {
        const i = Math.round((p.x - x0) / EC), j = Math.round((p.z - z0) / EC);
        if (i < 0 || j < 0 || i >= EW || j >= EH) continue;
        const c = i * EH + j;
        if (cid[c] >= 0) comps[cid[c]].pois.push(p.name);
      }
      // 10 m² is two hull lengths of standing room. Below that a no-pivot patch is the gap between a
      // prop's own foot discs, and no rover fits inside one to get stuck in. A patch holding a point of
      // interest is reported however small: the mission must not be the thing that traps you.
      const pockets = comps.filter(r => !r.edge && r.pivot === 0 && (r.cells * EC * EC >= 10 || r.pois.length))
        .map(r => ({ at: [Math.round(r.at[0] * 10) / 10, Math.round(r.at[1] * 10) / 10],
          area: Math.round(r.cells * EC * EC), maxClear: +r.maxClear.toFixed(2),
          span: [Math.round(r.ex - r.wx), Math.round(r.ez - r.wz)],
          pois: r.pois, entered: nearReach(r.at[0], r.at[1]) }))
        .sort((a, b) => b.area - a.area);

      return { cell: CELL, turn: +TURN.toFixed(2), solids: solids.length, pois: pois.length,
        grid: [W, H], configs: qt, reachedCells: reached.reduce((a, v) => a + v, 0),
        freeCells: free.reduce((a, v) => a + v, 0),
        slotCount: wedges.length, trapCount: traps.length, traps,
        slots: wedges.filter(w => !w.trap && w.entered).slice(0, 12),
        // The acceptance bar for seams is 0. Unlike traps these are not long blind alleys — the
        // gate↔ring-315 joint that swallowed the soak's rover had under 3 m of dead run either way
        // and would have passed the ALLEY bar comfortably. What made it a defect is that its only
        // exit is a reverse along an axis the arriving driver did not choose to be on.
        // Every seam is handed over, not a window of the widest ones: the driven test is the consumer
        // now, and a census truncated at 12 silently excuses the 20 joints nobody got to check.
        seamCount: seamList.length, seams: seamList,
        // Enclosed ground with nowhere to pivot, from the 0.5 m census. This is the field the leak
        // cordon would have failed at even if every one of its pairs had passed the mouth bar, because
        // a loop of legal gaps is still a room — the acceptance bar is 0 here too.
        pocketCount: pockets.length, pockets: pockets.slice(0, 12),
        census: { cell: EC, grid: [EW, EH], regions: comps.length },
        // "Too far to touch" is the only reachability defect a point of interest can have: the nearest
        // legal parking cell sits outside the radius the game itself needs. A marker whose centre is
        // buried in its own prop — every reactor tap IS a solid rig, and the pads carry a pedestal —
        // is not a defect, you park beside those, so `slack` is reported per verdict and not judged.
        unreachable: verdicts.filter(v => v.park === null),
        tight: verdicts.filter(v => v.park && v.park > v.r + 2),
        slivers: slivers.slice(0, 10),
        terrain: { maxSlopeDeg: Math.round(Math.atan(maxSlope) * 180 / Math.PI), maxAt,
          steepCells: steep, steepList, bumpCount: bumpList.length, bumps: bumpList.slice(0, 12) } };
    },
    audio: () => ({ ready: audio.ready, state: audio.ctx?.state || 'none', lp: Math.round(audio.lowpass?.frequency.value || 0), lvl: +(audio.level?.() || 0).toFixed(3), eng: +(audio.engineG?.gain.value || 0).toFixed(3),
      // The wind voice's own knobs, as the audio graph currently holds them (not the target it was
      // handed) — `.value` is the proof the ramp actually ran, which requires a *running* context.
      wg: +(audio.windG?.gain.value || 0).toFixed(5), wf: Math.round(audio.windF?.frequency.value || 0), wq: +(audio.windF?.Q.value || 0).toFixed(3), pad: +(audio.padG?.gain.value || 0).toFixed(5), muted: !!audio.muted }),
    audioIn: () => ctx.audioIn,
    audioCtx: () => audio.ctx,
    hold: (v) => { input.inp.keys[v ? 'add' : 'delete']('KeyE'); },
    photo: (v) => togglePhoto(v),
    // QA frame capture. A hidden tab never runs Environment.update, so the sun stays parked straight
    // overhead and every vertical face in the base reads black — the shot has to place the sun itself
    // before it means anything. The histogram comes back with the frame so a blown highlight is
    // visible in numbers instead of only in taste.
    shot: async (name, at, look, sunAt = [-150, 120, 95]) => {
      // A null `at`/`look` leaves the camera to the game: some framings are the camera rig's own work,
      // and the only way to check whether the launch sequence keeps the ship in frame is to shoot it
      // the way the player sees it. Same for the sun — pass null to keep whatever the sky is doing.
      let sun = null;
      if (sunAt) scene.traverse(o => { if (!sun && o.isDirectionalLight) sun = o; });
      if (sun) { sun.position.set(...sunAt); sun.target.position.set(0, 0, 0); sun.target.updateMatrixWorld(); }
      if (at) camera.position.set(...at);
      if (look) camera.lookAt(...look);
      ctx.post.composer.render();
      // Which key actually lit the frame, read off the light itself rather than from the argument list.
      // This was missing, and it cost an afternoon: the plaza's night `bin0` was filed as a regression
      // from 1 ‰ (recorded in `8d610a2`) to 23 ‰, and the two numbers are not the same sky. `shot()`
      // parks a directional light at [-150, 120, 95] aimed at the origin unless handed null, so every
      // reading taken through the default argument is a *sunlit* frame — and the vantage under test was
      // chosen for night. Measured tonight at one vantage with one set of bytes: real moon 22 ‰, forced
      // key 6 ‰, and the un-graded render underneath both 496 ‰. So the 1 ‰ baseline was never the
      // night the player sees, and the "23 ‰ of dead black" it was being compared against is sand at
      // luminance 28–31 with RGB [41.7, 28.4, 23.9] — dark and warm and lit by a gate flood 1.4 m away,
      // not black. A histogram row that cannot say which lamp produced it will keep producing findings
      // like that, so the ruler now ships its own lighting conditions with every frame.
      let key = null;
      scene.traverse(o => { if (!key && o.isDirectionalLight) key = o; });
      const keyState = key ? {
        forced: !!sunAt,
        pos: [+key.position.x.toFixed(0), +key.position.y.toFixed(0), +key.position.z.toFixed(0)],
        tgt: [+key.target.position.x.toFixed(0), +key.target.position.y.toFixed(0), +key.target.position.z.toFixed(0)],
        i: +key.intensity.toFixed(2),
      } : null;
      const cv = renderer.domElement;
      const c2 = document.createElement('canvas');
      c2.width = 160; c2.height = 100;
      const g2 = c2.getContext('2d');
      g2.drawImage(cv, 0, 0, 160, 100);
      const q = g2.getImageData(0, 0, 160, 100).data;
      // Eight buckets of 32, not ten: `>> 5` on a 0–255 luminance tops out at index 7, so a ten-wide
      // array shipped two permanent zeros and the old `clip` read exactly those. Length now says what the
      // resolution is, and `bins[7]` is the blown band.
      const bins = new Array(8).fill(0);
      for (let i = 0; i < q.length; i += 4)
        bins[(0.2126 * q[i] + 0.7152 * q[i + 1] + 0.0722 * q[i + 2]) >> 5]++;
      // `clip` used to be `bins[8]/16 + bins[9]/16`, and that was dead on arrival: the histogram above
      // buckets with `>> 5`, so the highest reachable index is 7 (224–255) and bins[8] and bins[9] are
      // empty by construction. Every frame ever accepted on "clip=0" was accepted by a ruler that cannot
      // read nonzero — including the gate close-up that this very change then measured at 3.4 % of pixels
      // blown. Count the blown band directly against a stated threshold instead of against a slot in an
      // array whose length lies about its resolution. Percent, one decimal, so it reads next to `burn`.
      let blown = 0;
      // `bins` is a luminance histogram, so a uniformly violet frame and a neutral one can score
      // identically — the "no single-hue cast" half of the acceptance check had no ruler at all and was
      // being settled by taste. This is it: mean channel values per luminance band, each divided by the
      // mean of the three, so a neutral band reads [1,1,1] and a cast one pushes its dominant channel
      // past 1.15. Banding is the point, not polish — a night frame is *supposed* to hold saturated
      // colour in the lamps, and the defect lives in the shadow band, where every fill source in
      // `world/environment.js` was independently picking a near-identical blue-violet.
      // The mean alone cannot tell two frames apart: one where every pixel in the band is a single
      // hue, and one where two opposing populations cancel in the average. Measured 2026-09-24 on the
      // dune vantage, split by rows and labelled by what the centre column raycasts there: the sky
      // rows read [1.006, 0.901, 1.093] and the regolith rows [1.269 → 1.323, 0.89, 0.83 → 0.79] —
      // cool above, warm below — and the whole-frame average came out [1.169, 0.896, 0.935], a number
      // belonging to neither surface. Averaging them even *understates* both, so the frame-average
      // goes softest exactly when a picture holds the most colour separation.
      // So the band also reports how many of its pixels are warm-dominant and how many cool-dominant.
      // A band with one hue has one share near 1; a band holding both has two, and its mean chroma
      // must not be read as "neutral" — nor, on the other side, is a warm share a cast when the warm
      // thing filling it is the ground. `8d610a2` named the defect as the base having no second hue;
      // this is the half of that check the mean could not make.
      //
      // Two controls, so the shares are known to answer rather than to sit at a half: a night frame
      // aimed straight up reads warm 0.005 / cool 0.995 (one surface, one hue, not flagged), and the
      // settlement plaza reads 0.53 / 0.47. The dune reads 0.646 / 0.353 — and its chroma holds at
      // 1.164–1.168 across a 2.4× change in the key-to-fill ratio, with the whole night fill zeroed
      // moving the ground 2.5 of its 50 levels. So the dune's red is the regolith's own albedo, which
      // no light setting can cancel, and the frame's 1.169 was the sky's cool and the sand's warm
      // averaging each other out. That is the second hue the grade was asked for, not its absence.
      const band = (lo, hi) => {
        let r = 0, g = 0, b = 0, n = 0, warm = 0, cool = 0;
        for (let i = 0; i < q.length; i += 4) {
          const y = 0.2126 * q[i] + 0.7152 * q[i + 1] + 0.0722 * q[i + 2];
          if (y < lo || y >= hi) continue;
          r += q[i]; g += q[i + 1]; b += q[i + 2]; n++;
          if (q[i] >= q[i + 1] && q[i] >= q[i + 2]) warm++;
          else if (q[i + 2] >= q[i + 1]) cool++;
        }
        // 2 % of the sample. A band thinner than that is a couple of lamp filaments, and averaging its
        // chromaticity says nothing about the frame — report the share so a reader sees what was measured.
        if (n < 160) return null;
        const m = (r + g + b) / (3 * n);
        return [+(r / n / m).toFixed(3), +(g / n / m).toFixed(3), +(b / n / m).toFixed(3),
          +(n / (q.length / 4)).toFixed(3), +(warm / n).toFixed(3), +(cool / n).toFixed(3)];
      };
      const cast = { shadow: band(40, 104), mid: band(104, 176), lamp: band(176, 256) };
      // 【E】1 的「色偏随高度」这一条一直没有尺子：`cast` 按**亮度**分带，而沙暴的着色器分支按**画面高度**
      // 分带（`src/fx/post.js:106-109` 的 `low` 项：贴地暖 `vec3(1.22,0.80,0.44)`、高处灰 `vec3(0.86,0.74,0.72)`），
      // 两者不是同一个轴——暖色贴近地面时恰好也偏暗，于是它被记进了 shadow 带，读数看起来像"暗部色偏"，
      // 而不是"低空色偏"。所以这里按**行**切三带，用同一份 q，不额外渲染。
      // 必须在 `shot()` 内部做：`composer.render()` 之后一旦让出 JS task，drawing buffer 就空了，
      // 外部探针再 `drawImage` 只能拿到黑帧——那会把"没有色偏"读成一次真读数。
      const CW = c2.width, CH = c2.height;
      const rowBand = (y0, y1) => {
        let r = 0, g = 0, b = 0, n = 0;
        for (let y = y0; y < y1; y++) for (let x = 0; x < CW; x++) {
          const i = (y * CW + x) * 4; r += q[i]; g += q[i + 1]; b += q[i + 2]; n++;
        }
        const m = (r + g + b) / (3 * n);
        return [+(r / n / m).toFixed(3), +(g / n / m).toFixed(3), +(b / n / m).toFixed(3)];
      };
      const heights = { sky: rowBand(0, Math.round(CH * 0.2)), mid: rowBand(Math.round(CH * 0.4), Math.round(CH * 0.6)), ground: rowBand(Math.round(CH * 0.8), CH) };
      // A lamp band can average neutral for two opposite reasons: the frame genuinely holds cyan *and*
      // amber lights that cancel out, or every one of them has been bleached to white. `cast` cannot
      // tell those apart, so this counts the second case directly — blown pixels that carry no hue at
      // all. A fitting that still reads as a fitting contributes a chromatic core; one sitting far over
      // the bloom gate contributes a white disc, and the lamp stops being the thing you navigate by at
      // exactly the moment it is the only thing lit.
      // The threshold has to be the blown band, not merely "bright". The first version of this cut at
      // 200 and was proven to be measuring the wrong thing: zeroing every emissive material in the scene
      // left the count unmoved (3.4 % of the gate frame in the top bin before and after) because at 200
      // the population is the sky — a broad, dim, near-neutral surface that has no emissive in it at all.
      // A ruler that answers to the sky is worse than none, because it looks like a reading.
      let burn = 0;
      for (let i = 0; i < q.length; i += 4) {
        const r = q[i], g = q[i + 1], b = q[i + 2];
        if (0.2126 * r + 0.7152 * g + 0.0722 * b < 224) continue;
        blown++;
        if (Math.max(r, g, b) - Math.min(r, g, b) <= 12) burn++;
      }
      const clip = +(blown / (q.length / 4) * 100).toFixed(1);
      const burnPct = blown ? Math.round(burn / blown * 100) : null;
      // Lossless, deliberately. The old `toDataURL('image/jpeg', 0.85)` put an 8 px lattice in the
      // frames the acceptance check is supposed to read: measured 2026-09-24 with
      // tools/codec_control.py, the same sky straight off the canvas scores blockiness 1.00 in
      // luminance and 1.00 in R-B, and once re-encoded at that quality it scores 1.34 and 1.89 — the
      // chroma axis is where 4:2:0 does its worst damage. That lattice is what looked like programmed
      // art in the storm sky, and it tracked the codec, not the weather: the *calm* frame carried the
      // strongest version of it (1.82). A capture that manufactures a weave cannot be used to clear a
      // shader of one, so the QA rig writes PNG and the check measures the render.
      const r = await fetch('http://127.0.0.1:8123/' + name, { method: 'POST', body: cv.toDataURL('image/png') });
      return { name, status: r.status, key: keyState, bins: bins.map(b => Math.round(b / 1600 * 100)), clip, burn: +(burn / (q.length / 4) * 100).toFixed(1), burnPct, cast, heights };
    },
    // what is actually in front of the lens — finds blown-out emitters by screen position
    nearby: (r = 60) => {
      const w = new THREE.Vector3(), out = [];
      const q = camera.quaternion, right = new THREE.Vector3(1, 0, 0).applyQuaternion(q), up = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
      scene.traverse(o => {
        if (!o.visible || !(o.isMesh || o.isPoints || o.isSprite) || !o.material) return;
        o.getWorldPosition(w);
        const d = w.clone().sub(camera.position); const dist = d.length();
        if (dist > r || dist < 0.2) return;
        const m = Array.isArray(o.material) ? o.material[0] : o.material;
        const em = m.emissive ? m.emissive.r + m.emissive.g + m.emissive.b : 0;
        const col = m.color ? m.color.r + m.color.g + m.color.b : 0;
        const lum = (col / 3) * (1 + (m.emissiveIntensity || 0) * (em / 3 > 0.05 ? 1 : 0));
        if (lum < 0.12) return;
        const dn = d.clone().normalize(), cl = x => THREE.MathUtils.clamp(x, -1, 1);
        const p = w.clone().project(camera);
        out.push({
          n: o.name || (o.geometry ? `${o.geometry.type}:${JSON.stringify(o.geometry.parameters || {}).slice(0, 46)}` : o.type),
          mat: `${(m.color ? m.color.getHexString() : '?')}/${m.emissive ? m.emissive.getHexString() : '-'}/e${m.emissiveIntensity ?? ''}${m.transparent ? `/a${m.opacity.toFixed(2)}` : ''}`,
          wp: [Math.round(w.x), Math.round(w.y), Math.round(w.z)],
          lum: +lum.toFixed(2), dist: +dist.toFixed(1),
          px: [Math.round((p.x * .5 + .5) * 1280), Math.round((-p.y * .5 + .5) * 720)],
          inFrame: p.z < 1 && Math.abs(p.x) < 1 && Math.abs(p.y) < 1,
          azDeg: +(Math.asin(cl(dn.dot(right))) * 57.3).toFixed(0), elDeg: +(Math.asin(cl(dn.dot(up))) * 57.3).toFixed(0),
        });
      });
      return out.sort((a, b) => b.lum - a.lum).slice(0, 14);
    },
    // where is the ship on screen? az/el are signed angles from the camera's view axis (deg)
    diag: () => {
      const v = o => o.toArray().map(n => +n.toFixed(1));
      const sp = new THREE.Vector3(); ctx.base.shipGroup.getWorldPosition(sp);
      const d = sp.clone().sub(camera.position);
      const dn = d.clone().normalize();
      const q = camera.quaternion;
      const right = new THREE.Vector3(1, 0, 0).applyQuaternion(q);
      const up = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
      const cl = x => THREE.MathUtils.clamp(x, -1, 1);
      return {
        ship: v(sp), shipH: +sp.y.toFixed(1), camPos: v(camera.position), dist: +d.length().toFixed(1),
        azDeg: +(Math.asin(cl(dn.dot(right))) * 57.3).toFixed(1),
        elDeg: +(Math.asin(cl(dn.dot(up))) * 57.3).toFixed(1),
        fov: camera.fov, vis: ctx.base.launchRig ? ctx.base.launchRig.upper.visible : ctx.base.shipGroup.visible,
        phase: launch.phase,
        ly: +launch.y.toFixed(1), lt: +launch.t.toFixed(1),
        tel: launch.flight ? launch.flight.tel : null,
      };
    },
    // ground truth for the no-clipping check: the height the drawn mesh actually puts
    // under a point, versus the height the rover and camera are standing on
    ground: (x, z) => {
      const t = scene.getObjectByName('terrain');
      const rc = new THREE.Raycaster(new THREE.Vector3(x, 500, z), new THREE.Vector3(0, -1, 0), 0, 1000);
      const hit = t && rc.intersectObject(t, false)[0];
      return { drawn: hit ? +hit.point.y.toFixed(2) : null, surface: +surfaceAt(x, z).toFixed(2),
        stand: +platformAt(ctx.base.colliders, x, z).toFixed(2) };
    },
    // Every graded footing, with what the drawn mesh does at its own centre. `deck` and `drawn` have
    // to agree to within the mesh's 1.36 m interpolation, or the regrade survey missed the plan.
    footings: async () => (await import('../world/height.js')).listLots().map(l => ({
      id: l.id, x: +l.x.toFixed(1), z: +l.z.toFixed(1), w: +(l.hw * 2).toFixed(1),
      d: +(l.hd * 2).toFixed(1), deck: +l.h.toFixed(2), skirt: +l.skirt.toFixed(1),
      drawn: +surfaceAt(l.x, l.z).toFixed(2),
    })),
    // name whatever the camera is actually drawing at a screen pixel (px,py in 1280x720 space)
    pick: (px = 640, py = 360) => {
      const rc = new THREE.Raycaster();
      rc.setFromCamera(new THREE.Vector2((px / 1280) * 2 - 1, -(py / 720) * 2 + 1), camera);
      return rc.intersectObjects(scene.children, true).filter(h => h.object.visible).slice(0, 3).map(h => ({
        n: h.object.name || h.object.type,
        g: JSON.stringify(h.object.geometry?.parameters || {}).slice(0, 70),
        col: h.object.material?.color ? h.object.material.color.getHexString() : '?',
        d: +h.distance.toFixed(1),
        at: [Math.round(h.point.x), Math.round(h.point.y), Math.round(h.point.z)],
      }));
    },
    // line-of-sight probe: which ship heights are on screen, and what blocks them
    los: () => {
      const rc = new THREE.Raycaster();
      const out = [];
      // Fractions of the stack that is actually there, not metres typed in for the rocket this
      // replaced — two of those probes used to sit above the nose entirely. Each one asks the flight
      // where that point on the vehicle is, so after staging the high probes track the ship away and
      // the low ones track the booster coming home.
      const rig = ctx.base.launchRig, F = launch.flight;
      for (const f of [0.05, 0.35, 0.65, 0.95]) {
        const h = f * rig.h;
        const target = F && launch.phase !== 'countdown' ? F.point(new THREE.Vector3(), h)
          : new THREE.Vector3(ZONES.launch.pos[0], rig.y + 2.9 + h, ZONES.launch.pos[1]);
        const dir = target.clone().sub(camera.position);
        const dist = dir.length();
        rc.set(camera.position, dir.normalize());
        rc.far = dist - 1;
        const hits = rc.intersectObjects(scene.children, true).filter(x => x.object.visible);
        const p = target.clone().project(camera);
        out.push({
          h: +h.toFixed(1),
          px: [Math.round((p.x * 0.5 + 0.5) * 1280), Math.round((-p.y * 0.5 + 0.5) * 720)], onScreen: p.z < 1 && Math.abs(p.x) < 1 && Math.abs(p.y) < 1,
          blocked: hits.length ? (hits[0].object.name || `${hits[0].object.type}/${hits[0].object.material?.name || '?'}`) : null,
          bd: hits.length ? +hits[0].distance.toFixed(1) : null,
        });
      }
      return out;
    },
    cam: () => ({ pos: camera.position.toArray().map(n => +n.toFixed(1)), rover: ctx.rover ? ctx.rover.group.position.toArray().map(n => +n.toFixed(1)) : null, dist: ctx.rover ? +camera.position.distanceTo(ctx.rover.group.position).toFixed(1) : null, scale: ctx.rover ? ctx.rover.group.scale.x : null, vis: ctx.rover ? ctx.rover.group.visible : null, rot: ctx.rover ? ctx.rover.group.rotation.toArray().slice(0, 3).map(n => +(n * 57.3).toFixed(1)) : null }),
  };
  return api;
}
