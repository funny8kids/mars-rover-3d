import {createOutposts} from './world/outposts.js';
import {createFrontierLandmarks} from './world/frontierLandmarks.js';
import {SITES,LANDMARKS} from './world/frontierPlan.js';
import {createPatrol} from './world/patrol.js';
import {createMarkers} from './world/markers.js';
import {circuit,rescueRoute,patrolRadius,newPatrol,ping,stepPatrol,patrolText,siteGuide,siteColor,siteMask,visitSite,landmarkMask,scanLandmark} from './frontier.js';
import {board,nightShift,openShift,takeOrder,advanceShift,finishShift,duration,dockRadius,shiftText} from './dispatch.js';
import {createBays,stamp} from './world/bays.js';
import {createTransit} from './world/transit.js';
import { equipped,isTruck,unlock } from './ui/garage.js';
import { freight,mineHaul,stormRelay,freightText,packageStep,cargoCourseBonus,cargoPct,recordFreight,stopRadius } from './deliveries.js';
import * as THREE from 'three';
import { QUALITIES, ZONES, START, RIM } from './config.js';
import { createSky } from './world/sky.js';
import { createTerrain, createRocks, createStones } from './world/terrain.js';
import { Environment } from './world/environment.js';
import { buildBase } from './world/props.js';
import { surfaceAt, surfaceSlope, surfaceType } from './world/height.js';
import { createRover } from './vehicle/rover.js';
import { RoverPhysics, platformAt, BODY_R, RIDE } from './vehicle/physics.js';
import { Drone } from './vehicle/drone.js';
import { ChaseCamera } from './camera/chase.js';
import { createInput } from './input.js';
import { createFX, updateStorm } from './fx/particles.js';
import { createLaunch } from './fx/launch.js';
import {feedbackPool} from './fx/feedback.js';
import {createDirector,dock} from './fx/director.js';
import { createPadBeams } from './fx/beams.js';
import {updateGroundFX,emitLeak} from './fx/ground.js';
import { StormField, createStormWall, placeStormWall } from './world/storm.js';
import { createRimVeil } from './world/rim_veil.js';
import { createShadowBudget } from './world/shadow_budget.js';
import { createPost } from './fx/post.js';
import { createNeonWeather } from './fx/neon_weather.js';
import { createNeonLife } from './fx/neon_life.js';
import { createSkyHolo } from './fx/sky_holo.js';
import { createMegacity } from './world/megacity.js';
import { createWetGround } from './fx/wet_ground.js';
import { createThunder } from './fx/thunder_lightning.js';
import { createNightShow } from './fx/night_show.js';
import { createShowBeams } from './fx/show_beams.js';
import { createFireworks } from './fx/fireworks.js';
import { createSkidMarks } from './fx/skids.js';
import { GameAudio } from './audio/audio.js';
import { createNightAudio } from './audio/night_audio.js';
import { UI, fmtTime } from './ui.js';
import { createMapChart } from './ui/chart.js';
import { makeGuidance,dist } from './ui/guidance.js';
import { radioMail } from './ui/letters.js';
import { createGates } from './ui/gates.js';
import { tr,upgrade,loadGame,saveGame,freshStats,drive,courses,bestLap,medal,recordLap,raceFrame,recordProgress,lapPoints } from './expedition.js';
import { loadContracts, activeContract, acceptContract, abandonContract, stepContract, contractRoute, contractText, createContractBoard } from './contracts.js';
import { prefs,installShell,row } from './ui/shell.js';
import { mountTelemetry } from './ui/telemetry.js';
import { t, getLang, mountLangButton, onChange } from './i18n.js';
import { STREETS, MOUTH } from './world/plan.js';
import { enforceGeometryQuality } from './world/geometryQuality.js';
import {FILM, SAND} from './core/constants.js';
import {mmss, weatherLabel} from './core/format.js';
import {wrapPi, gapFrom, outwardBearing, glideClear} from './core/rescue-math.js';
import {createDevApi} from './core/dev-api.js';

const $ = id => document.getElementById(id);
const canvas = $('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.22;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.4, 9000);

const input = createInput(canvas);
const audio = new GameAudio();

let quality, qKey, post, fx, env, sky, terrain, base, rover, phys, chase, skids;
let drone;
let stormField = null, stormWall = null, lastWind = null, rimVeil = null, shadowBudget = null;
let megacity = null, neonLife = null, neonWeather = null, skyHolo = null;
let wetGround = null, thunder = null, nightShow = null, nightAudio = null, showBeams = null, fireworks = null;
// The exact argument the last frame handed to the audio engine. Instrument surface only: `windLoad`
// is built inline from a value that lives inside the frame closure, so a probe cannot re-derive it
// from `env`/`storm` accessors, and without the input the output ramp is unattributable.
let audioIn = null;
const _viewDir = new THREE.Vector3();
// The wall's own two poles: dust in shadow is a maroon screen, dust backlit by the sun blazes.
// The shadow pole has to be *far* darker than the sky the wall stands against. Measured 2026-09-22:
// at (0.40, 0.20, 0.105) linear the ACES curve put the wall's own tone within a whisker of the
// dust-lit sky behind it, so the front had no silhouette at all — hiding the mesh changed the frame
// by one histogram bin. Unlit dust a kilometre deep is close to soot.
const STORM_TINT = new THREE.Color(0.055, 0.021, 0.010);
// The lit pole sets the hue of the whole front, and it is a *linear* value: after the composer's
// ACES curve (1.0, 0.60, 0.28) lands at about sRGB 232/191/138 — cream. Measured 2026-09-22 on the
// framed 150 m shot, the wall's mid band came out at 151/91/64 with a mean light value of 0.55, and
// a cream-lit dust sheet reads as sunlit cloud, not as a wall of soil crossing the plain. Backlit
// dust is amber and it is *saturated*: the green channel has to fall faster than the red.
const STORM_GLOW = new THREE.Color(1.0, 0.46, 0.15);
let started = false, paused = false;
let geometryReport = { culled: [], warnings: [] };
let startedAt = 0;       // performance.now() at the moment the world became interactive
let elapsed = 0;
const clock = new THREE.Clock();
const tmpV = new THREE.Vector3();

// ───────────────────────── game state ─────────────────────────
// One dark district per teleport pad outside the hub — derived from ZONES so props.js can never
// drift away from the mission text.
const GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1;
// Four steps, one verb each: drive onto a pad, hold E, drive into a glow, drive home. The chain used
// to carry a fifth — 巡检轨道发射台 — which was a drive with no input in it at all, and players read
// the silence as the game having frozen. Every line names the control on its face, and the counter is
// a placeholder inside the sentence rather than a string the code rebuilds, so switching language only
// has to re-render the list.
const missions = [
  { id: 'grid', text: '重启基地电网 {n}/{total} · 开上各区光台并保持', n: 0, total: GRID_COUNT, done: false },
  { id: 'leak', text: '修复储罐区泄漏 · 靠近白雾长按 E', done: false },
  { id: 'samples', text: '采集火星样本 {n}/{total} · 驶近发光晶体，沙暴会改写样本点', n: 0, total: 0, done: false },
  { id: 'watch', text: '返回发射观礼台 · 见证星舰升空', done: false },
];
let activeMission = 0, leakFixed = false, repairHold = 0, samplesTaken = 0;
let launchArmed = false;
const mAct = () => missions[activeMission]?.id;

// ─── rover battery + base grid ───
// bruno-simon.com has no objective beyond driving; this is the loop that has to beat it.
// Five districts are blacked out and the rover is the only mobile relay, so every link costs
// charge, every restored pad becomes both a charger and a jump gate, and the base visibly
// brightens district by district instead of all at once at the end.
const grid = { battery: 1, online: 0, target: null, linkT: 0, dead: false, recover: 0, lowWarned: false };
const LINK_RADIUS = 11, LINK_TIME = 3.4, LINK_DRAIN = 0.012, LINK_MIN = 0.08;
// The dust a front actually leaves behind, per surface — see 沙尘作为账本 below.
let roverFilm = 0;
const stormPlay = { lance: false, events: 0, phase: 'calm' };
// `y`/`t`/`tilt`/`intensity` mirror what the flight module integrates, so everything that already
// reads them keeps reading the same numbers the meshes moved by. `flight` is the module's own object,
// built when the count reaches zero — before that the stack is props.js's, untouched.
const launch = { phase: 'idle', t: 0, cd: 11, y: 0, tilt: 0, intensity: 0, flash: 0,
  // Proximity defaults to standing at the pad, because the countdown returns before the flight
  // branch ever computes it — a zero here would quiet the ignition itself, the loudest beat.
  audioLevel: 0, audioProx: 1, audioAlt: 0, audioThrust: 0,
  doneAt: 0, held: false, flight: null };
let showOn = 0;          // night light-show timer
let demoPin = null;      // demo cinematic: hold the rover parked
const race = { active: false, idx: 0, t: 0, gates: [], rings: [] };
const photo = { on: false, yaw: 0, pitch: 0.25, dist: 14, dragging: false, lx: 0, ly: 0 };
let degradeLevel = 0;

// ───────────────────────── teleport network ─────────────────────────
let padHere = null, teleOpen = false, teleEl = null, chart = null, teleHint = null;
let lastPadShown = false;
function buildTeleportUI() {
  teleEl = document.createElement('div');
  teleEl.id = 'teleport-ui'; teleEl.className = 'hidden';
  teleEl.innerHTML = `
    <div class="tp-head"><span class="tp-title">${t('✦ 传送网络 · TELEPORT NETWORK')}</span>
      <button class="tp-close" aria-label="close">✕</button></div>
    <div class="tp-body"><div class="tp-plate"></div><div class="tp-list"></div></div>
    <div class="tp-tip">${t('数字键 1-7 直接跃迁 · 按 G 在光台上就地开启 · M 全区地图')}</div>`;
  document.body.appendChild(teleEl);
  chart = createMapChart({ side: 400 });
  teleEl.querySelector('.tp-plate').appendChild(chart.canvas);
  teleEl.querySelector('.tp-close').onclick = closeTeleport;
  teleHint = document.createElement('div');
  teleHint.id = 'tele-hint'; teleHint.className = 'hidden';
  document.body.appendChild(teleHint);
  const fab = document.createElement('button');
  fab.id = 'tele-fab'; fab.className = 'hidden'; fab.textContent = t('✦ 传送 · MAP');
  fab.onclick = () => { if (teleOpen) closeTeleport(); else openTeleport(); };
  document.body.appendChild(fab);
  teleHint._fab = fab;
  const mute = document.createElement('button');
  mute.id = 'mute-fab'; mute.className = 'hidden';
  const draw = () => { mute.textContent = t(audio.muted ? '音效 关' : '音效 开'); };
  draw(); mute._draw = draw;
  mute.onclick = () => { audio.setMuted(!audio.muted); draw(); };
  document.body.appendChild(mute);
  teleHint._mute = mute;
  // The chart is square and metric now, so a click resolves in metres instead of on a
  // normalised spoke diagram: nearest pad within 15 m wins, offline or not, and an offline pad
  // answers with the reason rather than nothing happening.
  chart.canvas.addEventListener('click', e => {
    const p = chart.toWorld(e.clientX, e.clientY);
    const site=SITES.findIndex(v=>dist(v,p)<19);
    if(site>=0){targetSite(site);return;}
    let best = null, bd = 15;
    for (const tp of base.teleports) {
      const d = Math.hypot(tp.x - p.x, tp.z - p.z);
      if (d < bd) { bd = d; best = tp; }
    }
    if (!best) return;
    targetPad(best);
  });
}
function openTeleport() {
  if(!teleOpen)mapOuter=fieldPin>=0||Math.hypot(phys.x,phys.z)>120;
  teleOpen = true; input.clear(); document.body.classList.add('mapping'); audio.setPaused?.(true);mapLabels();
  teleEl.classList.remove('hidden');
  const list = teleEl.querySelector('.tp-list');
  list.innerHTML=`<div class="regions"><button data-region="0">${tr('基地','City')}</button><button data-region="1">${tr('荒野外环','Rift road')}</button></div>`;
  list.querySelectorAll('[data-region]').forEach((b,i)=>{
    b.setAttribute('aria-pressed',String(+mapOuter===i));b.onclick=()=>{mapOuter=!!i;openTeleport();};
  });
  if(mapOuter){
    SITES.forEach((site,i)=>{
      const b=document.createElement('button'),live=outside&(1<<i);
      b.className='tp-item field-site';b.style.setProperty('--site',siteColor[i]);
      const here=live&&dist(phys,site)<8;
      const action=here?t('你在这里'):fieldPin===i?tr('取消','Cancel'):live?tr('跃迁','Jump'):tr('导航','Route');
      b.innerHTML=`<kbd>${i+1}</kbd><span class="tp-name">${site.id}　${tr(...site.name)}<small>${tr(...siteGuide[i])}</small></span><span class="tp-dist">${action}　${Math.round(dist(phys,site))} m</span>`;
      b.disabled=!!here;b.onclick=()=>targetSite(i);list.appendChild(b);
    });
    const go=document.createElement('button');
    go.textContent=tr('返回行动路线','Resume expedition route');go.className='tp-item';
    go.onclick=()=>{fieldPin=-1;closeTeleport();};list.appendChild(go);
    drawTeleMap();return;
  }
  base.teleports.forEach((tp, i) => {
    const b = document.createElement('button');
    b.className = 'tp-item';
    const dist = Math.hypot(phys.x - tp.x, phys.z - tp.z);
    const onPad = padHere === tp;
    const live = tp.online !== false;
    b.innerHTML=`<kbd>${i+1}</kbd><span class="tp-name">${t(tp.name)}<small>${upgrade(tp.key)||tr('主电源 · 快速充电','Mains · rapid charge')}</small></span><span class="tp-dist">${onPad&&live?t('你在这里'):live?tr('跃迁','Jump'):tr('导航','Route')}　${Math.round(dist)} m</span>`;
    b.disabled=onPad && live;b.onclick=()=>targetPad(tp);
    list.appendChild(b);
  });
  drawTeleMap();
}
function closeTeleport() { teleOpen = false; document.body.classList.remove('mapping');audio.setPaused?.(false); input.clear(); teleEl?.classList.add('hidden'); }
// Writing phys.x/z by hand is a claim that nothing is standing there, and until now nothing checked
// it. The physics loop pads every collider by the rover's half-width, so an unchecked pose lands the
// rover *inside* a wall and the very next substep fires it out — the hub charger sat 0.87 m buried
// in a service deck, and the battery tow threw the rover 62 m across the plaza on the frame it
// "saved" it. So every pose the game writes now goes through the same body-ring oracle the unstick
// glide already used.
function freeLanding(x, z, maxR = 6) {
  const solids = (base?.colliders || []).filter(c => c.floor === undefined);
  const ok = (px, pz) => gapFrom(solids, px, pz) >= 0.3;
  if (ok(x, z)) return [x, z];
  for (let r = 0.75; r <= maxR; r += 0.75) {
    for (let i = 0; i < 16; i++) {
      const a = i * Math.PI / 8;
      const px = x + Math.sin(a) * r, pz = z + Math.cos(a) * r;
      if (ok(px, pz)) return [px, pz];
    }
  }
  return [x, z];
}
function teleportTo(tp, opt = {}) {
  // atPad ends up standing on the charger (the battery tow has to leave the rover connected to it);
  // a normal warp arrives just off it and faces back, so the node reads as a place you came to.
  pinned=null;selectedSite=null;chase.reset=true;
  const aim = opt.atPad ? [tp.x, tp.z] : [tp.x + 4.6, tp.z + 4.6];
  const [x, z] = freeLanding(aim[0], aim[1], opt.atPad ? 3.4 : 6);
  phys.x = x; phys.z = z; phys.y = platformAt(base.colliders, x, z) + 0.9;
  phys.vx = phys.vy = phys.vz = 0; phys.speed = 0; phys.trauma = 0.3;
  // Standing on the deck is the one arrival with nothing to look at, so the old branch left the
  // heading exactly where the previous stance had it — and the hub deck is ringed by its own three
  // emitter posts. Measured (tools/logs/pad-exit-2026-09-29.log): from the deck centre 13 of 16
  // straight bearings run into an entity within 9 m, 9 of them within 1.5-2 m, and the blockers are
  // `hub:pad0#0/#1/#2`. The spawn and the recovery tow both land there, so "you were delivered"
  // arrived with "you cannot leave". An atPad pose is aimed at the lane with the most daylight.
  if (opt.atPad) {
    const solids = (base?.colliders || []).filter(c => c.floor === undefined);
    phys.yaw = outwardBearing(solids, x, z).a;
  } else if (Math.hypot(tp.x - x, tp.z - z) > 1) phys.yaw = Math.atan2(tp.x - x, tp.z - z);
  demoPin = null;
  closeTeleport();
  const fl = document.createElement('div'); fl.className = 'tp-flash';
  document.body.appendChild(fl);
  setTimeout(() => fl.remove(), 620);
  if (!opt.silent) UI.toast(t('✦ 跃迁完成 — {name}').replace('{name}', t(tp.name)));
  if (opt.silent) audio.radio('bad'); else if (audio.play) audio.play('warp', 0.4); else audio.radio('good');
}
// objectiveTarget() hands back a Vector3 and this runs every frame the panel is open, so the
// map mutates one plain object rather than allocating on the HUD's behalf.
const mapObjective = { x: 0, z: 0 };
function drawTeleMap() {
  const o = objectiveTarget();
  let obj = null;
  if (o && !nav.blind) { obj = mapObjective; obj.x = o.x; obj.z = o.z; }
  // The map is drawn from the same optical fix as the arrow, so a blind rover loses its pins too —
  // but not its plate. The contours, streets, district lettering and the hazard ring are surveyed
  // ground truth, not something the sky can scramble, and dropping them would punish the player with
  // information the fiction says they still have.
  const active = activeContract(contractState);
  chart.draw({
    x: phys.x, z: phys.z, yaw: phys.yaw, time: elapsed,
    outside,fieldPin,teleports: base.teleports, landmarks: landmarkMask(), padHere, objective: obj, samples: nav.blind ? [] : liveSamples(),
    route: nav.blind ? [] : contractRoute(active), routeProgress: active?.progress || 0,
    danger: leakFixed ? null : { x: base.leakPoint.x, z: base.leakPoint.z, r: 15 },
  });
}

// ───────────────────────── loading ─────────────────────────
function setBar(p, text) {
  $('load-bar').style.width = `${p}%`;
  if (text) $('load-text').textContent = t(text);
}
// yield one frame, with a timeout fallback so loading never stalls in hidden/background tabs
const raf = () => Promise.race([
  new Promise(r => requestAnimationFrame(r)),
  new Promise(r => setTimeout(r, 30)),
]);

// Two tiers, so the probe only has one question to answer: does this device have pixels to spare?
// Anything that can drive 1.75× at 3.6 Mpx gets 高质量; a phone or an older laptop gets 标准, and
// the auto-degrade inside that tier does the rest.
function autoDetect() {
  const touch = 'ontouchstart' in window;
  const gl = renderer.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '';
  const cores = navigator.hardwareConcurrency || 4;
  if (touch && cores <= 6) return 'std';
  if (/RTX 4|RTX 5|RX 7[9]|RX 9|Apple M[3-4]/i.test(gpu)) return 'hi';
  if (touch || /AMD Radeon\(TM\) (Graphics|610M)|Intel|SwiftShader/i.test(gpu)) return 'std';
  return cores >= 8 ? 'hi' : 'std';
}

async function boot() {
  setBar(4, '正在展开地形…'); await raf(); await raf();
  sky = createSky(scene);
  setBar(22, '正在展开地形…'); await raf();
  terrain = createTerrain(scene);
  setBar(44, '正在连接地面站…'); await raf();
  setBar(56, '正在连接地面站…'); await raf();
  base = await buildBase(scene, { particles: 1 });
  // The site plan cuts its footings into the analytic ground as props are placed, which happens
  // after the terrain mesh was built. Re-survey the mesh now so what is drawn matches what physics
  // and the props were seated on — otherwise every graded lot shows a slab of dune under it.
  terrain.regrade();
  patrolFleet=await createPatrol(scene,base);
  markers=createMarkers(scene);
  outposts=await createOutposts(scene,base,SITES);
  await createFrontierLandmarks(scene,base);
  // Boulders and gravel come after that survey for the same reason: `pavedAt` and `surfaceAt` only
  // describe the engineered ground once the plan exists, and a rock's seat has to be the ground the
  // player sees. Their measured footprints then join the collision set here — a boulder you can
  // drive through is scenery, not an obstacle.
  base.colliders.push(...await createRocks(scene, base.colliders));
  createStones(scene);
  // the hub tap is the always-live mains feed; every other district starts blacked out
  for (const r of base.gridRigs) { r.online = r.key === 'hub'; r.power = r.online ? 1 : 0; r.tp.online = r.online; }
  // The sample mission's denominator is however many crystals the world actually left above ground at
  // boot — the storm ledger adds to it later. Counting them beats keeping a constant in sync with the
  // site list by hand: nine anchors are authored, three are deliberately buried, and a hard-coded
  // total would go stale the first time a masked site surfaces.
  missions[2].total = 4;
  // A buried site is dressed, not switched off: its sand mound has to be in the very first frame,
  // because the mound is what the player later watches the wind take away.
  base.samples.forEach(dressSample);
  UI.gridInit(base.teleports);
  setBar(74, '漫游车自检…'); await raf();
  transit=createTransit(scene,base);
  bays=createBays(scene,base);
  fleet=await Promise.all([createRover(scene),createRover(scene,true)]);
  setBar(82, '正在同步光照…'); await raf();
  phys = new RoverPhysics(START.pos[0], START.pos[1], START.heading);
  chase = new ChaseCamera(camera);
  selectVehicle(isTruck());
  // the camera needs the same footprint data as physics, plus ground height so it
  // may still fly over a low prop when the terrain lifts it
  chase.setColliders(base.colliders.map(c => ({ x: c.x, z: c.z, r: c.r, y: surfaceAt(c.x, c.z), top: c.top })));
  gates=createGates(scene,base,rover);
  mail=radioMail(scene,base,freeLanding);
  addPadBeams();
  // Remove any accidental proxy that slipped through a prop pass before the first menu frame. The
  // warning list is intentionally visible in the development state contract so a future art pass
  // cannot hide an anonymous primitive behind a green build.
  geometryReport = enforceGeometryQuality(scene);
  if (geometryReport.culled.length) console.warn('GEOMETRY_PROXY_CULLED', geometryReport.culled);
  if (geometryReport.warnings.length) console.info('GEOMETRY_PRIMITIVE_REVIEW', geometryReport.warnings.length);
  // Nothing in the frame may be a dead pixel. An albedo under the Mars sky's luminance renders as
  // a flat black cut-out, which is what turned the industrial frames into silhouettes. Lift every
  // opaque, unlit surface proportionally to how close to black it was, so rubber and soot stay
  // dark but never featureless — and do it scene-wide, because the props that needed it most were
  // never part of the GLB set.
  {
    const basalt = new THREE.Color(0.26, 0.19, 0.155);
    const done = new Set();
    scene.traverse(o => {
      if (!o.isMesh) return;
      // noMerge already means "this branch is authored on purpose" (animated rigs, the telescope's
      // matte lens) — the same escape hatch must exempt it here or every deliberate near-black lifts to brown
      for (let a = o; a; a = a.parent) if (a.userData.rsbNoMerge) return;
      for (const mt of (Array.isArray(o.material) ? o.material : [o.material])) {
        if (!mt || !mt.color || mt.transparent || done.has(mt.uuid)) continue;
        done.add(mt.uuid);
        if (mt.emissive && mt.emissive.getHex()) continue;
        const L = 0.299 * mt.color.r + 0.587 * mt.color.g + 0.114 * mt.color.b;
        if (L < 0.055) {
          mt.color.lerp(basalt, 1 - L / 0.055);
          mt.roughness = Math.max(mt.roughness ?? 0.6, 0.6);
        }
      }
    });
  }
  // Round 7 "Neon Afterglow": the megacity ring beyond the rim — nine authored GLBs placed at r ≥ 300 m
  // with no colliders, merged by material signature and animated by megacity.update() in the
  // loop. Loaded after the dark-albedo lift (its rsbNoMerge group is deliberately exempt) and
  // never fatal: a missing GLB just leaves its slot dark.
  setBar(88, '正在同步光照…'); await raf();
  qKey = prefs.quality || autoDetect();
  try {
    megacity = await createMegacity(scene, qKey === 'std' ? { quality: 'std' } : {});
    console.info('MEGACITY', megacity.stats.draws, megacity.stats.tris, megacity.missing.length ? megacity.missing : 'ok');
  } catch (e) { console.warn('MEGACITY_FAIL', e); }
  buildTeleportUI();
  guidance=makeGuidance(scene,base,$('scope'));
  drone = new Drone(scene, camera);
  if(import.meta.env?.MODE!=='production') window.__drone=drone;
  setBar(92,'等待出发…');await raf();
  $('loader').classList.add('hidden');$('menu').classList.remove('hidden');
  $('start-btn').focus({preventScroll:true});
}

let renderCap = 1;
function solvePixelRatio() {
  const want = Math.min(devicePixelRatio, quality.pixelRatio * renderCap);
  const fit = Math.sqrt(quality.maxPixels * renderCap * renderCap / Math.max(1, innerWidth * innerHeight));
  return THREE.MathUtils.clamp(Math.min(want, fit), 0.55, 2);
}

function applyQuality() {
  quality = QUALITIES[qKey];
  renderCap = 1;
  degradeLevel = 0;
  renderer.setPixelRatio(solvePixelRatio());
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = quality.shadow > 0;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  // The field and its wall are weather, not quality: rebuilding them on a mode switch would drop
  // a storm halfway across the island and start a new one.
  stormField ||= new StormField(surfaceAt);
  stormWall ||= createStormWall(scene);
  // The boundary's visible half, and like the wall it is weather rather than a quality setting: it is
  // lofted from the terrain once, so a mode switch must not rebuild it mid-frame.
  rimVeil ||= createRimVeil(scene, { groundAt: surfaceAt });
  env = new Environment(scene, sky, quality, stormField);
  // Round 11 real-device tuning (docs/GDD/ROUND11.md; m14 TUNING-R11 F3, softened and re-tuned on
  // the integrated tree): the R10 weights stay (fog 0.00105, fogScale 0.977, fogColorMul 0.85,
  // uGlowW 0.70) and the R11 top-band levers stack conservatively on top:
  //   env.tune.nightHeightFog 0.70 / nightTopDark 0.50 (m1 v5 height fog: cools the high-air haze
  //     above 12-110 m only — the bottom band is untouched), nightKeyWarm 0.90 / nightFillWarm 1.0
  //     (de-cooling: B/R), stormLift 2.85 (the 0.37x night exposure drops the storm median;
  //     F = 1 + 0.62*S*stormF; the clamp was relaxed 2 -> 3 in environment v5).
  //   sky: uTopW 0.50 / uCloud 1.10 / uDomeH 0.95 (m7 v5 cloud ceiling + sky-side rolloff + sheet
  //     lightning), uGlowW 0.70, uSheetW 1.
  //   megacity night glow budget 0.90 across the seven palette groups (m2 v6 nightGlowWeight:
  //     night only, day is 1), and wet-ground tune per m9 v3 (ringGain .55 / showRefl 1.6 /
  //     preGlow .4 on top of the R10 film).
  env.tune.fogScale = 0.977;
  env.tune.fogColorMul = 0.85;
  env.tune.nightKeyWarm = 0.90;
  env.tune.nightFillWarm = 1.00;
  env.tune.stormLift = 2.85;
  env.tune.nightHeightFog = 0.70;
  env.tune.nightTopDark = 0.50;
  sky.mat.uniforms.uGlowW.value = 0.70;
  sky.mat.uniforms.uTopW.value = 0.50;  // sky-side rolloff (post FINAL uTopW is 0.75)
  sky.mat.uniforms.uSheetW.value = 1.00;
  sky.mat.uniforms.uCloud.value = 1.10;
  sky.mat.uniforms.uDomeH.value = 0.95;
  if (megacity && megacity.tune) {
    for (const k of ['glow', 'glowWindows', 'glowAds', 'glowCyan', 'glowMagenta', 'glowAmber', 'glowWhite', 'glowRed']) {
      if (k in megacity.tune) megacity.tune[k] = 0.90;
    }
  }
  if (quality.shadow) env.sun.shadow.mapSize.set(quality.shadow, quality.shadow);
  fx = createFX(scene, quality);
  skids ??= createSkidMarks(scene);
  Object.values(fx).forEach(p => p.setPixelRatio(renderer.getPixelRatio()));
  post = createPost(renderer, scene, camera, quality, innerWidth, innerHeight);
  // Round 7/8 neon layer: the rain / embers follow the camera; the traffic trails, crown beacons
  // and searchlights stand on the megacity ring; the sky holograms hang over the spire, the ring
  // and the gate. All three are disposable, zero-allocation per frame.
  // Round 9 rainy-night layer: wet-asphalt reflections + puddle ripples follow the camera, the
  // lightning rig writes sky.uFlash / env.flash, the timed sky show orchestrates megacity emissives
  // / sky / holo / neon life, and a procedural WebAudio bed carries rain, thunder and show cues.
  // The tier is rebuilt here (once at start; selectTier retunes in place), so dispose the previous
  // handles first rather than stacking a second set of groups in the scene.
  nightShow?.dispose?.();
  fireworks?.dispose?.();
  showBeams?.dispose?.();
  wetGround?.dispose?.();
  thunder?.dispose?.();
  neonWeather?.dispose?.();
  neonLife?.dispose?.();
  skyHolo?.dispose?.();
  neonWeather = createNeonWeather(scene, { density: qKey || 'hi', pixelRatio: renderer.getPixelRatio(), groundAt: surfaceAt });
  // Round 9 real-device tuning: at the authored 1.4 m / bright end the geometric splash rings read
  // as soap bubbles across the whole road; they are kept as the near-field hit layer but smaller
  // and quieter (m2 wet_ground owns the world-cell rain ripples on the puddles).
  {
    const sp = neonWeather.uniforms && neonWeather.uniforms.splash;
    if (sp) { sp.uColCold.value.setRGB(0.11, 0.145, 0.17); sp.uR0.value = 0.085; sp.uR1.value = 0.32; sp.uCycle.value = 0.29; }
  }
  neonLife = createNeonLife(scene, {
    density: qKey === 'std' ? 0.55 : qKey === 'ultra' ? 1.0 : 0.8,
    quality: qKey,
    env,
    pixelRatio: renderer.getPixelRatio(),
    billboards: megacity ? megacity.materials.filter(m => m && m.name === 'mega_ads') : [],
    instances: megacity ? megacity.instances : [],
  });
  skyHolo = createSkyHolo(scene, { pixelRatio: renderer.getPixelRatio() });
  // Round 11 m8 v4: program emblems on the two low-altitude holograms (default enhance 0 would be
  // bit-exact R10; the show programmes read much better with the emblem layer enabled).
  if (skyHolo && skyHolo.tune) skyHolo.tune.enhance = 1.0;
  // Wet-asphalt layer: v3 keeps the R10 film and adds the m9 recommended show/firework trims —
  // restrained rain rings (ringGain .55), stronger show colour on the puddles (showRefl 1.6) and
  // the 3 s pre-show glow (preGlow .4); the firework burst reflections ride on setBurst from the
  // night-show director.
  wetGround = createWetGround(scene, { groundAt: surfaceAt, pixelRatio: renderer.getPixelRatio(), tune: { wetness: 0.40, refl: 1.25, ripple: 0.40, ringGain: 0.55, showRefl: 1.60, preGlow: 0.40 } });
  thunder = createThunder(scene, { pixelRatio: renderer.getPixelRatio(), sky, env });
  nightAudio ??= createNightAudio({
    getFlash: () => env?.flash || 0,
    isMuted: () => audio.muted,
    getContext: () => audio.ctx || null,
  });
  // Round 10 show beams: one additive draw over the crown mounts (m10) fed by the night show
  // director; created before the director so its setShow fan-out reaches it from the first frame.
  showBeams = createShowBeams(scene, { megacity, pixelRatio: renderer.getPixelRatio() });
  // Round 11 fireworks: one additive draw, 1 draw / 6,504 tris, 69 deterministic bursts in three
  // program palettes. Created before the director, which feeds setShow(..., showT) each frame and
  // drives the audio burst cues; main.js calls fireworks.update() after nightShow.update().
  fireworks = createFireworks(scene, { megacity, pixelRatio: renderer.getPixelRatio() });
  nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, showBeams, wetGround, fireworks, audio: nightAudio, env });
  // Reflections are owned by Environment.update(): it captures the cube, runs it through
  // PMREMGenerator and publishes the result as scene.environment. Assigning the raw cube render
  // target here was the bug — MeshStandardMaterial has no IBL path for a non-PMREM map and reflects
  // literally nothing from one, so every metal in the base drew as a black silhouette on the sky.
  // The intensity below is split so dielectrics keep a whisper of sky fill and metals get a mirror.
  {
    const seen = new Set();
    scene.traverse(o => {
      if (!o.isMesh) return;
      for (const mt of (Array.isArray(o.material) ? o.material : [o.material])) {
        if (!mt || seen.has(mt.uuid) || mt.envMap) continue;
        seen.add(mt.uuid);
        // A step, not a switch. At a 0.25 cut-off the plaza's 'dark' panels (metalness 0.38) were
        // classed as mirrors and took the whole peach sky at 0.9, so the ground tiles rendered
        // periwinkle with white frames — the single loudest object in the arrival view. A
        // conductor's reflectance scales with its albedo and its metalness, so ramp it with both.
        mt.envMapIntensity = 0.22 + (mt.metalness ?? 0) * 0.7;
        mt.needsUpdate = true;
      }
    });
  }
  // Who is worth a depth-map draw. Rebuilt per tier because the cut is a picture decision, and the
  // std tier buys frame time that the hi tier can afford to spend on shadows instead.
  shadowBudget = createShadowBudget(scene, {
    big: quality.shadowBig, tall: quality.shadowTall,
    near: quality.shadowNear, far: quality.shadowNear + 10, eye: camera.position,
  });
  audio.leakPos = base.leakPoint;
  UI.setTop(env.state.clock, '晴朗', quality.label, 60);
  $('touch-ui').classList.toggle('hidden', !input.isTouch);
  document.body.classList.toggle('touch', input.isTouch);
  if (input.isTouch) input.bindStick();
}

// ───────────────────────── race gates & cones ─────────────────────────
let guidance, gates, mail, shell, campaignTime=0, lastSave=-1, savedPose=null, stats=freshStats();
let perks=new Set(), pinned=null, campaignActive=false, notice='', noticeT=0;
let contractState=loadContracts(0);
let contractNoticeT=0;
let selectedSite=null, interactDown=false, tap=false, cinematic=false;
let tuneClock=0, tuneLatch=false, tuneTarget=null, tunePrompt='';
let raceReturn=null, resultsShown=false;
let patrolFleet,markers,outposts;
let outside=siteMask(),fieldPin=-1,atSite=-1,siteTime=0,fieldPrompt='',mapOuter=false;
let fleet,transit,bays,pitPrompt='';
function selectVehicle(truck,paint=equipped()){
  const selected=fleet[+!!truck];
  if(rover!==selected){
    if(rover){
      selected.group.position.copy(rover.group.position);
      selected.group.quaternion.copy(rover.group.quaternion);
      rover.setCargo?.(false);
    }
    rover=selected;
    for(const car of fleet)car.group.visible=car===selected;
    phys.truck=!!truck;
    gates?.useVehicle(rover);
    skids?.reset();
    chase.reset=true;
  }
  rover.setLivery(paint);
  rover.setDust(roverFilm);
}
const tracks=Array.from({length:6},()=>new THREE.Vector3());
const lab=()=>import.meta.env?.MODE!=='production' && new URLSearchParams(location.search).has('film');
const truckTracks=tracks.slice(0,4);
const radiusFor=()=>race.active?(race.patrol?patrolRadius:race.dispatch?dockRadius:race.cargo?stopRadius(race.gates[race.idx]):2):fieldPin>=0?8:mAct()==='grid'?LINK_RADIUS:mAct()==='leak'?12:mAct()==='watch'?19:perks.has('science')?8:5;
function targetRig(){
  const available=districtRigs().filter(r=>!r.online);
  if(!available.length) return null;
  const nearest=available.reduce((a,b)=>dist(phys,a)<=dist(phys,b)?a:b);
  if(dist(phys,nearest)<LINK_RADIUS) return nearest;
  let r=available.find(v=>v.key===pinned);
  if(!r){r=grid.online===0?available.find(v=>v.key==='launch'):nearest;pinned=r.key;}
  return r;
}
function targetSample(){
  const open=liveSamples().filter(s=>!s.taken);
  const exposed=open.filter(s=>s.buried<SAND.DEAD);
  const list=exposed.length?exposed:open;
  let current=list.find(s=>s.id===selectedSite);
  const nearest=list.reduce((a,s)=>!a || dist(phys,s)<dist(phys,a)?s:a,null);
  if(!current || (nearest && dist(phys,nearest)+25<dist(phys,current))) current=nearest;
  selectedSite=current?.id;return current;
}
function objectiveTarget(){
  if(race.active) return race.gates[race.idx];
  const contract = activeContract(contractState);
  if (contract?.targets?.[contract.progress]) return contract.targets[contract.progress];
  if(fieldPin>=0)return SITES[fieldPin];
  if(mAct()==='grid') return targetRig();
  if(mAct()==='samples') return targetSample();
  if(mAct()==='leak') return base.leakPoint;
  if(mAct()==='watch') return base.watchPos;
  return null;
}
function moveTo(x,z,yaw){
  const [a,b]=freeLanding(x,z);
  Object.assign(phys,new RoverPhysics(a,b,yaw));
  phys.groundY=platformAt(base.colliders,a,b);phys.y=phys.groundY+RIDE;
  chase.reset=true;demoPin=null;
  rescue.phase='';rescue.stillT=rescue.markT=0;
  input.clear();
}
function announce(msg,sec=3.4){notice=msg;noticeT=sec;}
function storeRun(){
  if(!campaignActive || launchDeckOn || race.active || raceReturn || lab()) return;
  lastSave=campaignTime;
  if(!grid.dead && !rescue.phase) savedPose=[phys.x,phys.z,phys.yaw];
  saveGame({time:campaignTime,pose:savedPose||[START.pos[0],START.pos[1],START.heading],power:Math.max(.15,grid.battery),day:env.dayT,
    rigs:districtRigs().filter(r=>r.online).map(r=>r.key),stats,fieldPin,leak:leakFixed,complete:launch.phase==='done',pinned,
    samples:base.samples.map(s=>[s.taken,s.buried,s.seen]),film:base.gridRigs.map(r=>r.film),dust:roverFilm,
    contracts: contractState,
    weather:{gust:stormField.gust,gustEnv:stormField.gustEnv,tick:stormField.tick,veer:stormField.veer,
      scheduled:stormField.scheduled,pendingLead:stormField.pendingLead,dustLoad:stormField.dustLoad,phase:stormField.phase,t:stormField.t,hold:stormField.hold,edge:stormField.edge,trail:stormField.trail,
      amplitude:stormField.amplitude,speed:stormField.speed,heading:stormField.heading,h0:stormField.h0,wx:stormField.wx,wz:stormField.wz}});
}
function restoreRun(save){
  stormField.holdSky();
  campaignActive=true;
  if(!save){storeRun();return;}
  contractState = save.contracts ? { ...loadContracts(save.time), ...save.contracts } : loadContracts(save.time);
  fieldPin=SITES[save.fieldPin]?save.fieldPin:-1;
  campaignTime=save.time;stats={...freshStats(),...save.stats,burst:0,chain:0,combo:0};
  perks=new Set(save.rigs);pinned=save.pinned;
  base.gridRigs.forEach((r,i)=>{
    r.online=r.tp.online=r.key==='hub'||perks.has(r.key);
    r.power=+r.online;r.film=save.film?.[i]||0;
  });
  roverFilm=save.dust||0;
  grid.online=missions[0].n=districtRigs().filter(r=>r.online).length;
  grid.battery=save.power;missions[0].done=grid.online===GRID_COUNT;
  leakFixed=missions[1].done=!!save.leak;
  base.samples.forEach((s,i)=>{
    if(!save.samples[i]) return;
    [s.taken,s.buried,s.seen]=save.samples[i];s.group.visible=!s.taken;dressSample(s);
  });
  samplesTaken=missions[2].n=base.samples.filter(s=>s.taken).length;
  missions[2].done=samplesTaken>=missions[2].total;
  missions[3].done=!!save.complete;
  activeMission=missions.findIndex(m=>!m.done);
  if(activeMission<0) activeMission=missions.length;
  launchArmed=mAct()==='watch';
  if(save.complete){
    unlock(4);launch.phase='done';resultsShown=true;dock(base.launchRig,true);stormField.freeSky();
  } else if(save.weather) {
    Object.assign(stormField,save.weather);
    stormField.hold=save.weather.hold??Infinity;
  }
  env.dayT=save.day;moveTo(...save.pose);
  announce(tr('行动记录已恢复','Expedition restored'),2);
}
function missionSummary(){
  if(race.active) return row('赛段','Course',tr(...(race.cargo||race.route).name))+row('计时','Time',fmtTime(race.t));
  return row('反应桩','Reactors',grid.online+' / '+GRID_COUNT)+row('样本','Samples',samplesTaken+' / '+missions[2].total)+
    row('里程','Distance',Math.round(stats.distance)+' m')+row('最高速度','Top speed',Math.round(stats.max)+' km/h');
}
const contractBoard = createContractBoard({
  getState: () => contractState,
  onAccept: id => {
    contractState = acceptContract(contractState, id);
    if (contractState.active) {
      const c = contractState.active;
      UI.toast(tr(`委托已接取 · ${c.title[0]}`, `Contract accepted · ${c.title[1]}`), 2400);
      audio.cue('sync');
      shell?.close?.();
      if (started && paused) resume();
    }
  },
  onAbandon: () => {
    contractState = abandonContract(contractState);
    UI.toast(tr('委托已放弃 · 可重新选择路线', 'Contract abandoned · choose a new route'), 2200);
    shell?.refresh?.();
  },
});
function refreshContractSol(){
  const next = loadContracts(campaignTime);
  // Preserve a live contract while rotating the inactive offers at the next Sol.
  contractState = next.active ? { ...contractState, sol: next.sol } : next;
}
function freeze(){
  if(document.pointerLockElement){document.exitPointerLock();drone.mouseEnabled=false;}
  paused=true;input.clear();audio.setPaused?.(true);document.body.classList.add('covered');storeRun();
}
function resume(){
  paused=false;input.clear();audio.setPaused?.(false);document.body.classList.remove('covered');lastTs=performance.now();
}
function returnHome(){
  storeRun();campaignActive=false;location.reload();
}
function beginTrial(index){
  if(!raceReturn){
    storeRun();
    raceReturn={truck:phys.truck,pose:[phys.x,phys.z,phys.yaw],stats,day:env.dayT,hold:env.dayHold,field:{...stormField},perks,nav:{...nav}};
  }
  patrolFleet.reset();
  const patrol=index===7?newPatrol():null;
  const cargo=(index>=3&&index<=7)||index===9;
  const dispatch=index===6?openShift():null;
  const truck=!!dispatch||raceReturn.truck;
  selectVehicle(truck);
  rover.setCargo?.((index>=3&&index<6)||index===9);
  board(dispatch,acceptOrder);
  UI.countdown(null);
  const mineRun=index===5&&atSite===2&&!shell.page;
  const course=patrol?rescueRoute:index===8?circuit:index===9?stormRelay:dispatch?nightShift:index>=3?(mineRun?mineHaul:freight(index-3)):courses[index];
  Object.assign(race,{patrol,route:course,dispatch,truck,num:0,cargo:cargo?course:null,integrity:100,hold:0,hitDelay:0,course:index,active:true,idx:0,t:0,gates:course.path.map(([x,z])=>({x,z})),trace:[],splits:[],best:bestLap(index,truck),ready:dispatch||patrol?0:2.8,split:'',splitT:0});
  stats=freshStats();perks=new Set();gates.apply({...race,active:false},null);
  stormField.holdSky();stormField.amplitude=stormField.speed=stormField.dustLoad=0;
  if(index===5||index===9)stormField.force('front');
  Object.assign(nav,{lock:1,blind:false});env.dayT=course.day;env.dayHold=true;
  const [x,z]=course.start;
  moveTo(x,z,dispatch?Math.PI/2:Math.atan2(race.gates[0].x-x,race.gates[0].z-z));
  document.body.classList.add('racing');
  $('toast').classList.remove('show');noticeT=0;resume();
}
function leaveTrial(){
  if(raceReturn){
    patrolFleet.reset();race.active=false;race.cargo=race.dispatch=race.patrol=null;gates.apply(race,null);
    board(null);rover.setCargo?.(false);
    selectVehicle(raceReturn.truck);
    outside=siteMask();stats=raceReturn.stats;perks=raceReturn.perks;
    env.dayT=raceReturn.day;env.dayHold=raceReturn.hold;
    Object.assign(stormField,raceReturn.field);Object.assign(nav,raceReturn.nav);
    moveTo(...raceReturn.pose);raceReturn=null;noticeT=0;
    document.body.classList.remove('racing');UI.countdown(null);
    if(!campaignActive){returnHome();return;}
  }
  resume();
}
function acceptOrder(index){
  if(!race.active||paused||!race.dispatch)return;
  const to=takeOrder(race.dispatch,index,stats.drift);
  if(!to)return;
  race.gates=[to];
  board(null);input.clear();tap=false;
  audio.cue('sync');rover.setCargo?.(true);
}
onChange(()=>{if(race.active&&race.dispatch)board(race.dispatch,acceptOrder);});
function updateShift(dt){
  const s=race.dispatch;
  if(!s.job)return;
  const step=Math.min(dt,duration+s.extra-race.t);
  race.t+=step;
  env.dayT=nightShift.day+.145*race.t/duration;
  const result=advanceShift(s,phys,stats.drift,step);
  if(result){
    if(result.firstTour)s.extra=8;
    if(s.count===1)s.award=unlock(2);
    // Night-shift depot stops no longer stamp the expedition passport (WP-F4): Aurora
    // requires the four drive-mode bay stamps, so a 2-minute shift cannot bypass them.
    stats.boost=Math.min(1,stats.boost+.5);
    audio.cue(result.earned?'checkpoint':'select');
    race.gates=[];rover.setCargo?.(false);
    input.clear();tap=false;
    if(race.t<duration+s.extra)board(s,acceptOrder);
  }
  if(race.t<duration+s.extra)return;
  race.active=false;
  const pb=finishShift(s);
  recordProgress('night',s.score);
  const nightAward=unlock(2);
  audio.cue(s.count?'win':'miss');
  const bonus=[s.award,nightAward].filter(Boolean).join('　');
  shell.report(`<h2>${s.score} PT　${tr('夜班结束','Shift over')}</h2>`+
    row('完成委托','Orders delivered',s.count)+row('最长达标连击','Longest streak',s.bestChain)+
    row('历史最高分','Personal best',Math.max(s.score,s.best))+
    (pb||bonus?`<p>${pb?tr('刷新纪录','New record'):''}　${bonus}</p>`:'')+
    `<button id="retry">${tr('再来一班','New shift')}</button>`);
  resultActions('cargo');
}
function updatePatrol(dt){
  const s=race.patrol,n=s.count,result=stepPatrol(race,phys,dt,stats,audio);
  if(s.count>n)outside=siteMask();
  env.dayT=rescueRoute.day+Math.min(.166,race.t*.0012);
  patrolFleet.update(dt,elapsed,s,phys);
  if(!result)return;
  outside=siteMask();race.active=false;
  audio.cue(result.won?'win':'miss');
  if(result.won)recordProgress('rescue');
  const award=result.won?unlock(7):'';
  shell.report(`<h2>${tr(...(result.won?['全员返航','All units safe']:['搜救结束','Patrol over']))}</h2>`+
    row('安全返航','Recovered',s.count+' / 4')+row('剩余时间奖励','Time bonus',result.timeBonus+' PT')+
    row('无伤返航','Clean run',result.cleanRun?tr('是 +150 PT','Yes +150 PT'):tr('否','No'))+
    row('得分','Score',s.score+' PT')+row('最佳纪录','Best',Math.max(s.score,s.best)+' PT')+
    (award?`<p>${award}</p>`:'')+
    `<button id="retry">${tr('再次出发','Fly again')}</button>`);
  resultActions('races');
}
function updateRace(dt){
  if(!race.active) return;
  if(race.patrol)return updatePatrol(dt);
  if(race.dispatch)return updateShift(dt);
  if(race.ready>0){
    race.ready-=dt;const n=Math.ceil(race.ready);
    if(n!==race.num){audio.cue();race.num=n;}
    UI.countdown(n>0?n:null);if(!race.cargo)gates.apply(race,null);return;
  }
  race.t+=dt;race.splitT-=dt;
  if(race.cargo){
    const result=packageStep(race,phys,dt,audio);
    if(result){
      race.active=false;
      audio.cue(result.failure?'miss':'win');
      const topUp=cargoCourseBonus(race.cargo,race,result);
      result.score+=topUp;
      if(!result.failure)recordFreight(race.cargo,result.score);
      if(!result.failure)recordProgress('delivery');
      const award=result.failure?'':unlock(2);
      const bonus=topUp===450?tr('风暴无损转运奖励 +450 PT','Storm relay perfect bonus +450 PT'):topUp===300?tr('深井矿石回收奖励 +300 PT','Mine ore recovery bonus +300 PT'):award;
      shell.report(`<h2>${result.failure?tr('配送中断','Delivery failed'):tr('货物已送达','Delivered')}</h2>`+
        row('委托','Job',tr(...race.cargo.name))+row('用时','Time',fmtTime(race.t))+
        row('货物完好度','Integrity',cargoPct(race.integrity)+'%'+(result.title?' '+result.tier+' '+result.title:''))+row('得分','Score',result.score)+
        `<p>${result.failure?(result.reason==='integrity'?tr('货物已损坏 · 转弯前减速','Cargo lost · brake before corners'):tr('已超时 · 用冲刺穿越直道','Out of time · boost on straights')):bonus+'　'+tr('干净路段','Clean legs')+' '+result.cleanLegs+' / '+race.cargo.stops.length}</p><button id="retry">${tr('再跑一次','Try again')}</button>`);
      resultActions('cargo');
    }
    return;
  }
  const ghost=raceFrame(race,phys);
  const target=race.gates[race.idx];
  const prevGate=race.gates[race.idx-1],from=race.route.start;
  const yaw=Math.atan2(target.x-(prevGate?.x??from[0]),target.z-(prevGate?.z??from[1]));
  const dx=phys.x-target.x,dz=phys.z-target.z;
  if(Math.abs(dx*Math.sin(yaw)+dz*Math.cos(yaw))<1.65 && Math.abs(dx*Math.cos(yaw)-dz*Math.sin(yaw))<5.95){
    race.splits.push(race.t);stats.boost=Math.min(1,stats.boost+.21);
    const prev=race.best?.splits?.[race.idx];
    race.split=prev?((race.t>prev?'+':'')+(race.t-prev).toFixed(2)+' s'):fmtTime(race.t);
    race.splitT=1.55;
    race.idx++;if(race.idx<race.gates.length)audio.cue('checkpoint');
    for(let i=0;i<22;i++) fx.spark.emit(phys.x,phys.y+1,phys.z,(Math.random()-.5)*9,Math.random()*6,(Math.random()-.5)*9,.65,1.4);
    if(race.idx===race.gates.length){
      race.active=false;
      const beforePoints=lapPoints();
      const pb=recordLap(race), c=race.route;
      const medalPts=lapPoints()-beforePoints;
      audio.cue('win');
      const award=race.t<=c.par[0]?unlock(3):'';
      shell.report(`<h2>${medal(c,race.t)}　${fmtTime(race.t)}</h2>`+
        row('赛段','Course',tr(...c.name))+row('最佳纪录','Best time',fmtTime(pb?race.t:race.best.time))+
        row('最高速度','Top speed',Math.round(stats.max)+' km/h')+row('漂移里程','Drift distance',Math.round(stats.drift)+' m')+
        (medalPts>0?row('首次奖牌奖励','First medal bonus',medalPts+' PT'):'')+
        (award?`<p>${award}</p>`:'')+(pb?`<p>${tr('新的个人纪录 · 残影已更新','Personal best · ghost updated')}</p>`:'')+
        `<button id="retry">${tr('再跑一次','Race again')}</button>`);
      resultActions('races');
    }
  }
  gates.apply(race,ghost && dist(ghost,phys)>2.6?ghost:null);
}
function resultActions(page){
  $('continue').textContent=campaignActive?tr('返回行动','Return to expedition'):tr('选择挑战','Challenges');
  if(!campaignActive)$('continue').onclick=()=>shell.open(page,'home');
}
function fieldService(dt){
  const i=SITES.findIndex(site=>dist(phys,site)<8);
  fieldPrompt='';
  if(i!==atSite){atSite=i;siteTime=0;}
  if(i<0){
    // Authored landmarks carry a collision ring, so the rover can stop just outside the
    // hardstand without clipping the telescope, dish, or crane. Keep the scan radius wider
    // than that ring so every authored landmark remains reachable in normal driving.
    const li=LANDMARKS.findIndex(lm=>dist(phys,lm)<12);
    if(li<0){siteTime=0;return;}
    if(siteTime<1){
      siteTime=phys.speed<1.55?siteTime+dt:0;
      if(siteTime<1){fieldPrompt=tr(...LANDMARKS[li].name)+tr('　空格停车扫描 ','　Space to stop and scan ')+Math.floor(100*siteTime)+'%';return;}
    }
    const known=landmarkMask()&(1<<li);
    fieldPrompt=known?tr(...LANDMARKS[li].name)+tr('　已记录','　Recorded'):tr('E 扫描 '+LANDMARKS[li].name[0],'E Scan '+LANDMARKS[li].name[1]);
    if(tap&&!shell.page&&!known){
      if(scanLandmark(li)){
        grid.battery=Math.min(1,grid.battery+.08);stats.boost=1;stats.chain++;
        UI.toast(tr('✦ 地标记录完成　+8% 电力','✦ Landmark logged　+8% power'),1800);
        audio.cue('checkpoint');
      }
      tap=false;
    }
    return;
  }
  const site=SITES[i];
  if(siteTime<1){
    siteTime=phys.speed<1.55?siteTime+dt:0;
    if(siteTime<1){
      fieldPrompt=tr(...site.name)+tr('　空格停靠 ','　Space to dock ')+Math.floor(100*siteTime)+'%';
      return;
    }
    outside=visitSite(i);audio.cue('sync');
    stats.boost=1;stats.cooling=false;
    if(i===2)roverFilm=0;
    if(fieldPin===i)fieldPin=-1;
    grid.battery=Math.min(1,i===1?1:grid.battery+.28);
    UI.toast(tr(...site.name)+tr('　跃迁已就绪','　Travel online'),1800);
  }
  grid.battery=Math.min(1,grid.battery+dt*.145);
  fieldPrompt=i===0||i===3?tr('E 荒野救援　M 地图','E Lost signal　M Map'):i===2?tr('E 深井运输　M 地图','E Mine haul　M Map'):tr('E 环线计时　M 地图','E Rift circuit　M Map');
  if(tap&&!shell.page)beginTrial(i===0||i===3?7:i===2?5:8);
}
function targetSite(i){
  if(!SITES[i])return;
  const p=SITES[i];
  if((outside&(1<<i))&&dist(phys,p)<8)return;
  if(!(outside&(1<<i))){
    fieldPin=fieldPin===i?-1:i;
    closeTeleport();noticeT=0;
  }else{
    fieldPin=-1;closeTeleport();
    moveTo(p.x,p.z,Math.atan2(-p.z,p.x));audio.cue('sync');
    announce(tr(...p.name),1.4);
  }
}
function targetPad(tp){
  if(!tp) return;
  fieldPin=-1;
  if(tp.online===false){
    pinned=tp.key;closeTeleport();announce(upgrade(tp.key),2.5);
  }else teleportTo(tp,{atPad:true});
}
function mapLabels(){
  teleEl.querySelector('.tp-title').textContent=tr('地面站　/　路线与跃迁','Stations / navigation');
  teleEl.querySelector('.tp-tip').textContent=mapOuter?tr('按 1–4 选站，停稳后解锁跃迁。Tab 切换区域，Esc 返回。','1–4 select · Park to unlock · Tab region · Esc back'):tr('按 1–7 导航或跃迁。Tab 切换荒野外环，Esc 返回。','1–7 route or jump · Tab for Rift road · Esc back');
}
function tune(dt,key,repair=false){
  if(tuneTarget!==key){tuneTarget=key;tuneClock=0;tuneLatch=false;}
  tuneClock+=dt;if(tuneLatch && !repair){$('sync').hidden=true;return false;}
  const n=repair?stats.fixes:0;
  const mid=repair?[.33,.72,.5][n]:.58;
  const half=repair?.155-n*.018:.155;
  const u=1-Math.abs((tuneClock*(repair?.79+.09*n:.94))%2-1);
  tunePrompt=repair?tr('锁定阀门','Lock valve')+'  '+(n+1)+' / 3':tr('精准并网','Quick sync');
  $('tune').textContent=tunePrompt+'　·　'+tr('亮区按 E','Tap E on mint');
  $('sync').hidden=false;
  const bar=$('sync').querySelector('b');
  bar.style.left=(mid-half)*100+'%';bar.style.width=2*half*100+'%';
  $('sync').querySelector('i').style.left=u*100+'%';
  if(!tap || tuneLatch)return false;
  const hit=Math.abs(mid-u)<=half;
  if(!repair) tuneLatch=true;
  if(!hit){stats.miss++;audio.cue('miss');UI.toast(tr('偏离亮区','Off target'),750);}
  else {audio.cue('sync');tuneClock=0;}
  return hit;
}
function displayFlight(dt){
  const target=objectiveTarget(), d=target?dist(phys,target):0;
  const hide=launchDeckOn||photo.on||drone.active;
  const searching=race.active&&race.patrol?.search&&!race.patrol.lock;
  guidance.update({target:searching?null:target,phys,camera,time:elapsed,hide,racing:race.active,radius:radiusFor(),blind:nav.blind,cargo:!!race.cargo,assist:prefs.assist});
  if(hide) {
    $('controls').textContent=drone.active?tr('WASD 飞行　空格 / Shift 升降　右键转向　C 快门　V 回收','WASD move · Space / Shift altitude · RMB orbit · C shoot · V return'):'';
    return;
  }
  let tag='',goal='',task='',help='',context='',progress=0;
  const km=phys.speed*3.6;
  if(race.active&&race.patrol){
    ({tag,goal,task,help,context,progress}=patrolText(race,phys));
  }else if(race.active&&race.dispatch){
    ({tag,goal,task,help,context,progress}=shiftText(race,phys));
  }else if(race.active && race.cargo){
    ({tag,goal,task,help,context,progress}=freightText(race,phys));
  }else if(race.active){
    const c=race.route;
    tag=tr(...c.name)+'  /  '+race.idx+' · '+race.gates.length;
    goal=fmtTime(race.t);
    task=tr('金牌目标  ','Gold  ')+fmtTime(c.par[0])+(race.splitT>0?'    /    '+race.split:'');
    help=race.ready>0?tr('穿过金色门架 · 过门回充','Hit gold gates to recharge'):tr('Shift 冲刺　空格 漂移　R 重试','Shift boost　Space drift　R retry');
    progress=race.idx/race.gates.length;
  } else if(mAct()==='grid'){
    tag=tr('01　恢复供电','01　RESTORE POWER')+'   '+grid.online+' / '+GRID_COUNT;
    goal=target?t(target.name):tr('全区供电','Power restored');
    task=grid.online===0?tr('驶进青圈刹停，给星舰供电','Stop in the mint circle to restore power'):target?upgrade(target.key):'';
    progress=grid.online/GRID_COUNT;
    if(grid.linkT>0){
      context=tr('保持停车 · 自动并网 ','Stay parked · linking ')+Math.round(100*grid.linkT/LINK_TIME)+'%';
      progress=grid.linkT/LINK_TIME;
    }else if(grid.target && grid.battery<=LINK_MIN) context=tr('电量不足 · 按 M 跃迁补电','Low power · M to recharge');
    else if(d<radiusFor()+Math.max(3,phys.speed*.4)) context=tr('按住空格刹停，连接反应桩','Hold Space to stop and link');
    else if(!stats.started || !grid.online) help=tr('W 前进　A D 转向　空格 刹停','W drive　A D steer　Space stop');
    else if(grid.online<3) help=tr('Shift 冲刺　空格 漂移蓄能','Shift boost　Space drift to recharge');
  }else if(mAct()==='leak'){
    tag=tr('02　推进剂泄漏','02　PROPELLANT LEAK');goal=tr('封闭三道阀门','Seal three valves');
    task=tr('驶近白雾，刹停后按提示校准','Park at the white plume to calibrate');
    progress=stats.fixes/3;
    if(d<12)context=phys.speed>=1.6?tr('空格 刹停','Space to stop'):tr('跟随指针 · 每次锁定保留进度','Time each lock · progress is kept');
  }else if(mAct()==='samples'){
    tag=tr('03　回收晶体','03　COLLECT CRYSTALS')+'   '+samplesTaken+' / '+missions[2].total;
    goal=target?siteName(target):tr('样本入库','Samples aboard');
    task=tr('自选四处 · 连续采集可恢复电量','Choose four · chain pickups to recharge');
    progress=samplesTaken/missions[2].total;
    if(target?.buried>=SAND.DEAD)context=tr('靠近后长按 F 吹开覆沙','Hold F near the site to clear sand');
    else if(stats.combo>0) help=tr('连采','Chain')+' ×'+stats.chain+'　 /　'+Math.ceil(stats.combo)+' s';
  }else if(mAct()==='watch'){
    tag=tr('04　最后的窗口','04　FINAL WINDOW');goal=tr('送达发射观礼台','Return to the deck');
    task=tr('抵达后按 E 快进至发射窗口','Press E at the deck to launch');
    if(d<19)context=tr('E　交付样本并发射','E　Deliver samples & launch');
  }else if(mail.listening){
    ({tag,goal,task,progress,context,help}=mail.hud(phys));
  }else{
    tag=tr('行动完成','EXPEDITION COMPLETE');goal=tr('自由探索','Free drive');
    task=tr('R 计时挑战　V 无人机　P 拍照','R Trials　V Drone　P Photo');progress=1;
  }
  if(!race.active&&fieldPin>=0){
    const site=SITES[fieldPin];
    tag=tr('荒野外环　/　','RIFT　/　')+site.id;
    goal=tr(...site.name);task=tr('停车激活跃迁点','Stop to unlock fast travel');
    help=tr('M 更换路线　空格 刹停','M reroute　Space brake');
    progress=atSite===fieldPin?Math.min(1,siteTime):0;context='';
  }
  const active = activeContract(contractState);
  if (active && !race.active) {
    const ct = contractText(active), target = active.targets[active.progress];
    tag = tr('远征委托　/　', 'CONTRACT　/　') + ct.title;
    goal = target ? tr(...target.name) : ct.title;
    task = ct.brief;
    progress = active.progress / active.targets.length;
    help = target ? tr(`路线目标 ${active.progress + 1}/${active.targets.length}　M 查看地图`, `Route target ${active.progress + 1}/${active.targets.length}　M open map`) : '';
    if (target && dist(phys, target) < (target.kind === 'landmark' ? 12 : 16)) {
      context = active.mode === 'scan' ? tr('停车后按 E 扫描', 'Stop and press E to scan')
        : active.mode === 'collect' ? tr('按 E 确认回收', 'Press E to collect')
          : active.mode === 'storm' ? tr('在风暴中按 E 确认交付', 'Press E to confirm in the storm')
            : tr('停稳后按 E 确认巡检', 'Stop and press E to confirm inspection');
    }
  }
  if(!race.active&&fieldPrompt)context=fieldPrompt;
  if(!race.active && !context && pitPrompt)context=pitPrompt;
  if(!race.active && !context && padHere?.online && km<5)context=tr('正在充电　M 跃迁','Charging　M fast travel');
  if(!race.active && !context && roverFilm>.08) help=tr('长按 F 清除积尘','Hold F to clear dust');
  if(noticeT>0){noticeT-=dt;if(!context)context=notice;}
  if(!help && !context && !race.active && lastInfoZone && km<5 && !grid.target)help=t(lastInfoZone.name)+'　 /　'+tr('P 拍照','P Photo');
  const paint=(id,val)=>{const node=$(id);if(node.textContent!==val)node.textContent=val;};
  paint('stage',tag);paint('goal',goal);paint('task',task);paint('controls',help);paint('context',context);
  $('brief').querySelector('i').style.width=progress*100+'%';
  $('jet').querySelector('i').style.width=stats.boost*100+'%';
  $('jet').querySelector('span').textContent=stats.cooling?'COOL':phys.drifting?'DRIFT':'BOOST';
  $('tele-fab').textContent=tr('M　地图','M　Map');
  $('tele-fab').classList.remove('hidden');
}

// The pad's flood shafts. `fx/beams.js` poses them off the deck's own ring of lenses; what lives
// here is only the coupling, because whether a beam is lit at all is a weather question and the
// weather is this file's. Clean night air carries a faint column, and a sandstorm is the weather that
// makes a pad's floods actually show — the shafts are scatter, so they have to answer to how much is
// airborne rather than to how clear the air is. (The driver this replaced multiplied by
// `(1 - stormF)`, which snuffed them out during the one weather they exist for.)
const BEAM_CLEAN = new THREE.Color(0x9fc4ff);   // an LED bank's blue-white across clear air
const BEAM_DUST = new THREE.Color(0xffab63);    // the same lamp after the light crossed a dust column
const BEAM_TINT = new THREE.Color();
let beams = null;
function addPadBeams() {
  beams = createPadBeams(scene, base.launchRig);
}

// ───────────────────────── missions UI ─────────────────────────
function renderMissions() {
  const arr = missions.map((m, i) => ({ ...m, active: i === activeMission && !m.done }));
  UI.renderMissions(arr);
}
// ───────────────────────── 沙暴作为任务链的变量 ─────────────────────────
// A front is no longer weather that happens *to* the chain, it is a step *of* it, and there are two
// places it earns its keep. The first is the sample mission: a crossing is the only thing that rewrites
// the sample map, and a mechanic the player might finish the game without ever seeing is a mechanic
// that does not exist. The second is the road home — the launch stack does not light into a dust front,
// so the last beat sends one across the pad and the countdown waits for it.
// `lead` is the seconds of warning the top bar counts down before the wall commits, and it is generous
// on purpose: the player has to be able to *choose* to be somewhere when it arrives.
const stormBeat = { fired: [], at: 0 };
function advanceMission(){
  while(activeMission<missions.length&&missions[activeMission].done)activeMission++;
  renderMissions();
  if(mAct()==='leak') UI.toast(tr('电网恢复 · 储罐区发来泄漏警报','Power restored · leak at the tank farm'));
  if(mAct()==='samples'){
    stormBeat.fired.push('samples');stormBeat.at=elapsed;
    if(stormField.phase==='calm')stormField.arm(48);
    UI.toast(tr('阀门锁定 · 在风暴中取回四份晶体','Valves sealed · retrieve four crystals'));
  }
  if(mAct()==='watch'){
    launchArmed=true;
    UI.toast(tr('载荷齐备 · 返回观礼台交付','Cargo secured · return to the viewing deck'));
  }
  storeRun();
}

function districtRigs() { return base.gridRigs.filter(r => r.key !== 'hub'); }

function updateGrid(dt, st) {
  const rigs = districtRigs();
  const online = rigs.filter(r => r.online).length;
  if (online !== grid.online) {
    grid.online = online;
    if (mAct() === 'grid') { missions[0].n = online; renderMissions(); }
  }

  // ── drain: the drivetrain, the lamps and the relay are all the same battery
  let use = (0.00055+0.004*phys.enginePower+0.00009*phys.speed)*(perks.has('industry')?.5:1);
  if (st.nightF > 0.05) use += 0.0006 * st.nightF;
  if (grid.target && grid.linkT > 0) use += LINK_DRAIN;
  if(race.active || launchDeckOn) use=0;
  grid.battery = Math.max(0, grid.battery - use * dt);

  // ── charge: the hub tap is mains power, the outer pads are solar and die with the dust
  const pad = padHere && padHere.online ? padHere : null;
  if (pad && !race.active && phys.speed < 1.4 && !grid.dead) {
    // st.stormF alone was the dust sitting *on top of the panel*, which is zero while a front is
    // still a kilometre out — so an array in full view of a wall of dust kept generating at noon.
    // sunShade is the column between the panel and the sun, which is what actually sets the yield.
    const air = 1 - Math.max(st.stormF, st.sunShade) * 0.8;
    // The film is the term that makes a storm cost something *after* it has gone. Measured before
    // this line existed: the sky cleared, and the array was back at rated output while still drawn
    // ochre — the picture and the rules disagreed, and nothing in the game ever asked the player to
    // do anything about weather. An array coated by a passed front throws away most of its yield
    // under a perfectly blue sky, and only the rover's lance takes it back.
    const rig = pad.key === 'hub' ? null : base.gridRigs.find(r => r.tp === pad);
    const film = 1 - (rig ? rig.film : 0) * FILM.YIELD;
    const sun = Math.max(0, st.dayF) * air * film;
    const rate = pad.key === 'hub' ? 0.155 : 0.05 + 0.09 * sun;
    grid.battery = Math.min(1, grid.battery + rate * dt);
  }

  if (grid.battery <= 0 && !grid.dead) {
    stats.tows++;grid.dead = true; grid.recover = 3; grid.linkT = 0;
    UI.toast('⚡ 电力耗尽 — 自动回收程序已呼叫，3 秒后拖回中央广场');
    audio.radio('bad');
  }
  if (grid.dead) {
    grid.recover -= dt;
    if (grid.recover <= 0) {
      const hub = base.teleports.find(tp => tp.key === 'hub') || base.teleports[0];
      // atPad because a towed rover has to end up *on* the charger, not 6.5 m past it. The pose
      // itself is validated inside teleportTo now, so the old raw phys.x/z write — which dropped
      // the rover blind onto the pad centre, 0.87 m inside a service deck, and let the collision
      // solver evict it 62 m across the plaza on the frame it "saved" it — is gone.
      teleportTo(hub, { silent: true, atPad: true });
      grid.battery = 0.38; grid.dead = false;
      UI.toast('◂ 拖回中央广场 — 光台补电中，电量 38%');
    }
  } else {
    if (!grid.lowWarned && grid.battery < 0.22) {
      grid.lowWarned = true;
      UI.toast('⚠ 电量低于 22% — 返回任一亮起的光台补电');
      audio.radio('bad');
    }
    if (grid.battery > 0.35) grid.lowWarned = false;
  }

  // ── linking: park beside a dark tap and hold; walking away bleeds the progress back
  let tgt = null, bd = LINK_RADIUS;
  for (const r of rigs) {
    if (r.online || race.active || drone.active) continue;
    const d = Math.hypot(phys.x - r.x, phys.z - r.z);
    if (d < bd) { bd = d; tgt = r; }
  }
  grid.target = tgt;
  const canHold = !grid.dead && !!tgt && phys.speed < 1.6 && grid.battery > LINK_MIN;
  if (canHold) {
    if(grid.link!==tgt){grid.link=tgt;grid.linkT=tgt.power*LINK_TIME;}
    const quick=tune(dt,tgt.key);
    grid.linkT=quick?LINK_TIME:Math.min(LINK_TIME,grid.linkT+dt);
    tgt.power=grid.linkT/LINK_TIME;
    if(quick){stats.perfect++;stats.boost=1;recordProgress('perfect',stats.perfect);const award=unlock(1);if(award)announce(award);}
    if (grid.linkT >= LINK_TIME) {
      tgt.online = true; tgt.power = 1; tgt.announced = false; grid.linkT = 0; grid.link = null;
      tgt.tp.online = true;   // the rig lights the district's jump gate — the pad reads its state off tp.online
      const done = rigs.filter(r => r.online).length;
      audio.radio('good');
      for (let i = 0; i < 26; i++) {
        const a = Math.random() * 6.283, s = 3 + Math.random() * 6;
        fx.spark.emit(tgt.x, 0.8, tgt.z, Math.sin(a) * s, 2 + Math.random() * 4, Math.cos(a) * s, 0.9, 2);
      }
      confirmArea(tgt.x, surfaceAt(tgt.x, tgt.z) + 0.5, tgt.z);
      perks.add(tgt.key);pinned=null;
      grid.online=done;tuneTarget=null;$('sync').hidden=true;
      if(perks.has('launch'))grid.battery=Math.min(1,grid.battery+.18);
      UI.toast((quick?tr('精准并网  /  ','Perfect  /  '):tr('已解锁  /  ','Unlocked  /  '))+upgrade(tgt.key));
      storeRun();
      if (mAct() === 'grid') { missions[0].n = done; renderMissions(); }
      if (done >= GRID_COUNT) onGridComplete();
    }
  } else {
    grid.linkT = 0;
    grid.link = null;
    if(mAct()==='grid')tuneTarget=null;
    for (const r of rigs) if (!r.online) { r.power = Math.max(0, r.power - dt * 0.28); if (r.power < 0.05) r.announced = false; }
  }

  // ── rig visuals: dark iron by day, a lit column you can navigate by at night
  // The first day gate (0.45) still failed: a 1.2 m emissive octahedron at ei≈0.4 renders as a
  // flat saturated cyan diamond even below the bloom threshold — pure hue, no glow involved.
  // By day the core has to sit near-black inside its cage (0.10, same floor as the plaza studs),
  // and the additive hex plate under it must stop tinting the pad disc until dusk.
  for (const r of base.gridRigs) {
    const p = r.power, beat = 0.72 + 0.28 * Math.sin(elapsed * 2.6 + r.x * 0.3);
    // A coated installation is a dimmer, browner installation. The deck hex and the night shaft are
    // the two things about a tap you can read from 60 m, so clouding them from cyan to dust-ochre is
    // both the cost of a storm and the feedback for having washed it away — no number needed, and no
    // new geometry to look like programmer art.
    const f = r.film, clear = 1 - f * 0.62;
    r.mats[1].color.copy(RIG_PLATE).lerp(RIG_DUST, f);
    r.mats[2].uniforms.uColor.value.copy(RIG_BEAM).lerp(RIG_DUST, f);
    // The rotor is the one part of a tap that owns its own material, so the coating lands on it
    // too: iron dulled to a matte, dust-brown film. Without this the daytime read of a choked
    // district was nothing at all — the plate and the shaft are both dusk-only by design.
    r.mats[0].color.copy(RIG_CORE).lerp(RIG_DUST, f * 0.62);
    r.mats[0].roughness = 0.2 + f * 0.55;
    // 5.3 at dusk put the rotor's own radiance ~12x over the night bloom gate (0.42), so bloom took
    // the cyan 0x4fe2ff and rendered it as a white disc with six spikes: the lamp lost its colour at
    // exactly the moment it was supposed to be the thing you navigate by. 2.1 still clears the gate
    // by five times, so the shaft keeps blooming, and what comes back through the bloom is the hue.
    r.mats[0].emissiveIntensity = p * (0.10 + st.nightF * 2.1) * beat * clear;
    r.core.rotation.y += dt * (0.4 + p * 2.6) * clear;   // the rotor slows when the array is choked
    r.mats[1].opacity = p * (0.02 + 0.73 * st.nightF) * beat * clear;
    const bu = r.mats[2].uniforms;
    bu.uLevel.value = p * (0.012 + 0.05 * st.nightF) * (1 - st.stormF * 0.6) * clear;
    bu.uTime.value = elapsed;
    bu.uCam.value.copy(camera.position);
    bu.uFogDen.value = scene.fog ? scene.fog.density : 0;
    if (r === grid.target && grid.linkT > 0) {
      // the tap you are currently welding flickers in amber so the hold has a target
      r.mats[1].opacity = 0.25 + 0.6 * Math.abs(Math.sin(elapsed * 7));
    }
  }
  const pct = {}; for (const r of base.gridRigs) pct[r.key] = r.power;
  UI.setBattery(grid.battery);
  UI.setGridStatus(pct);
}

function onGridComplete() {
  missions[0].done = true;
  UI.toast('✦ 全区复电 — 基地电网满载，灯光亮度全开');
  audio.radio('good');
  advanceMission();
}

// ═════════════════════════════ 沙尘作为账本：沉积 → 出力 → 吹扫 ═════════════════════════════
// A front that only changes the fog is a screensaver. What a Martian storm actually does is leave
// its fine fraction settling on every surface it passed over, and that film is what the base keeps
// paying for long after the sky is blue again.
//
// Measured before this block existed, none of that was true in the rules: solar yield lerped on
// *airborne* dust alone (main.js's `st.stormF` term), so the instant the front moved on the array was
// back at rated output while still drawn ochre — the picture said one thing and the simulation
// charged you another, and no weather event in the game ever asked the player to do anything about
// it. `StormField.dustLoad` already integrated an island-wide deposit, but it had exactly one
// consumer (a wind-softness term) and no way to be reduced: its own `wash()` was dead code.
//
// So deposition is now per surface and integrated from the field's reading *at that surface's own
// coordinates*: a tap the fingers reached cakes faster than one the front broke around, the ranking
// survives the storm, and the only thing that clears it is the rover driving there and spending
// charge on its dust-off lance. That is the loop the art direction wanted — weather that writes a
// bill, and a vehicle that pays it.
// The tap's two readouts at distance, and the colour of the dust that buries them — the same ochre
// the particle pools and the rover's paint film use, so one storm cannot tint three ways.
const RIG_PLATE = new THREE.Color(0x4fe2ff), RIG_BEAM = new THREE.Color(0x6fe8ff);
const RIG_CORE = new THREE.Color(0x101a1f);   // the rotor's authored iron, before a front buries it
const RIG_DUST = new THREE.Color(0xb98a5c);

const filmGauge = () => base.gridRigs.reduce((a, r) => Math.max(a, r.film), 0);


// ───────────────────────── 覆沙账本：the storm rewrites the sample map ─────────────────────────
// The second thing a front moves is not dust on a panel, it is the ground itself. A wall of wind
// carrying sand does not drop it evenly. The island is a 240 m dome, and a dome is an obstacle: the
// flow is squeezed against the flank it hits and accelerates there, so that face is stripped
// (deflation); behind the crest the flow separates into a wake and loses its grip, so it lays its
// load down (deposition) — which is why every dune on Mars has a falldeposit on its downwind side.
//
// So one crossing takes sand off the windward flank and piles it on the leeward one, and because
// every event draws a new heading, which flank is which rotates with the weather.
//
// That is the whole mechanic: sample sites the fingers passed over get buried and stop yielding, and
// sites the storm scoured clean come out of the sand — including three that were never on the map at
// all, which is how a front can hand the mission *more* science than it hides. The rover is the only
// thing that can move the sand on purpose, so driving fast around a buried site is the dig.
// The first version of this ledger keyed its transport on the *derivative* of the airborne load —
// rising dust meant scour, falling dust meant settle. A full 125 s crossing measured it as a dead
// mechanism: every site ended at exactly the burial it started with. The two halves could never both
// apply to one site, so each was pinned to whichever direction its own starting value allowed (0 can
// only scour, 1 can only settle) and the clamp held it there. Keying on the load itself, not its
// slope, removes the lock — and one front then buries and exposes at the same time. It did, but only
// in the ledger: the *side* test was a two-point difference of the terrain over 13 m, and measured
// across the nine sites at eight headings that pinned whole sites to one direction for every wind
// there is — six could never be buried, two could never be uncovered. At that range the difference is
// local pits and the cuts under graded pads, not weather; and once the clamp saturates the sign goes
// binary, so a bad reading becomes a permanent sentence.
// Which flank of the island this ground is on, as −1…1 for the way the wind is blowing right now:
// +1 is the face taking the weather, −1 is dead centre of the wake behind it, 0 is the crosswind
// line through the middle where neither applies. One dot product against the storm's own axis, so the
// test is monotone and every heading commits roughly half the island to each direction — which is the
// property the terrain-difference version was measured not to have.
function exposure(x, z) {
  return THREE.MathUtils.clamp(-stormField.along(x, z) / SAND.WAKE, -1, 1);
}
// Is a site's spire standing inside the rover's band right now? The predicate is `base.siteK` and
// `base.siteWallUp`, defined in props.js beside the ledger whose numbers they read. They are reached
// through `base` rather than copied here because tools/offline-world.mjs has to reproduce exactly this
// membership with no browser: a second host of `0.03 / 0.85 / RIDE` in the app would be a wall the
// offline census cannot see, and the page would arm a ring the harness then reports as phantom.
const siteK = s => base.siteK(s);
const siteWallUp = s => base.siteWallUp(s);
const siteSinkY = s => base.siteSinkY(s);
// Put the site's own discs in or out of the list the solver reads, by object identity. Membership
// rather than a flag on the disc: then the physics step, the unstick planner, the tour and seam
// drivers and the audit probe all see the wall that is actually there without any of them having to
// learn a new field, and a forgotten `if` cannot put the invisible ring back.
function syncSiteWall(s) {
  const up = siteWallUp(s);
  if (s.wallUp === up) return;
  s.wallUp = up;
  for (const d of s.discs) {
    const i = base.colliders.indexOf(d);
    if (up && i < 0) base.colliders.push(d);
    else if (!up && i >= 0) base.colliders.splice(i, 1);
  }
}
// Put a site where its ledger says it should be: sunk into its own drift by that drift's height.
function dressSample(s) {
  const k = siteK(s);
  s.crystal.position.y = siteSinkY(s);
  syncSiteWall(s);
  s.ring.material.opacity = 0.10 * (1 - k);
  s.lens.visible = s.buried > SAND.SHOW;
  // The lens mesh is authored at one front's mature deposit — a 4 m cap, 0.47 m of crest over a 0.43 m
  // skirt — so this is only a growth curve. Plan and section do not scale together: a front that is
  // still creeping over a rock veils it wide and low, and only the mature one plumps into a cap.
  const foot = s.spread * (0.45 + 0.55 * k);
  s.lens.scale.set(foot, 0.30 + 0.70 * k, foot);
  // A deposition landform points with its weather: the crown sits downwind of the rock it buries, so
  // the cap turns to whatever heading built it instead of keeping the yaw it was authored with. The
  // ripple on it does not follow — terrain.js samples that in world space, which is the whole point.
  // Until the first front has been drawn there is no wind to point with, and the site keeps the
  // bearing it was built at; the world is dressed at boot, several steps before the weather exists.
  if (stormField) s.lens.rotation.y = -stormField.heading + s.yawJit;
  // Sand covers the rubble before it covers the crystal, so the site's own scree goes under the same
  // front. Left at ground level it survives the burial as a collar of dark boulders on the flank of a
  // mound, which reads as gravel somebody dumped rather than as the foot of a drift.
  s.rubble.position.y = s.footY - 0.30 * k;
}
function updateSand(dt) {
  for (const s of base.samples) {
    if (s.taken) continue;
    let b=s.buried;
    if(input.inp.keys.has('KeyF') && dist(phys,s)<11 && grid.battery>FILM.LANCE_MIN)b-=dt*.7;
    // Wind strong enough to carry sand, at this exact ground: the storm's own finger pattern, so the
    // same crossing scours one site and drops load on the next one hundred metres along.
    const wind = stormField.local(s.x, s.z);
    if (wind > 0.02) {
      // Which side of the island's own wake this ground is on, for the way the wind is blowing right
      // now. The dome shelters its leeward half, so any heading buries some sites and scours others:
      // one front is always both a hiding and a revealing.
      const p = exposure(s.x, s.z);
      b += wind * dt * (p > 0 ? -SAND.DEFLATE * p : SAND.AGGRADE * -p);
    }
    // The wheels are the player's shovel. A rover driving past a lens kicks the loose cover off it,
    // and does it faster the faster it goes — which is why the fix is a lap, not a wait.
    const d = Math.hypot(phys.x - s.x, phys.z - s.z);
    if (d < SAND.R && phys.speed > 1) b -= (1 - d / SAND.R) * phys.speed * dt * SAND.DRIVE;
    s.buried = THREE.MathUtils.clamp(b, 0, 1);
    dressSample(s);
    if (!s.seen) {
      // An emerged site joins the mission rather than the map: the count on the board has to be the
      // number of sites the field can actually yield, or the last leg is unreachable by definition.
      if (s.buried < SAND.DEAD) {
        s.seen = true;
        if (!missions[2].done) renderMissions();
        UI.toast(t('✦ 沙暴刮开了{site}的覆沙 — 新的样本点露头了').replace('{site}', siteName(s)));
        audio.radio('good');
      }
      continue;
    }
    if (s.buried >= SAND.DEAD && !s.buriedWarned) {
      s.buriedWarned = true;
      UI.toast(t('⚠ 沙暴把{site}的样本埋住了 — 驶近绕几圈，用车轮把覆沙刮开').replace('{site}', siteName(s)));
      audio.radio('bad');
    } else if (s.buried < SAND.DEAD * 0.6) s.buriedWarned = false;
  }
}
// Sites the player can see and drive to. An unemerged one is neither, and must not become a
// navigation target or a connectivity obligation.
const liveSamples = () => base.samples.filter(s => s.seen);
// Named for the landmark it sits beside, never a compass word: config.js and the chart disagree about
// which way is north, so "east rim" would be a coin flip. Chinese runs its words together, so only the
// English join gets the space.
const siteName = s => [t(s.near), t('外缘')].join(getLang() === 'zh' ? '' : ' ');

function updateStormPlay(dt, st, inp) {
  // The moment the wall commits to walking is when a warning stops being about someday and starts
  // being about now, and the top bar is a small place to notice it. One line per front, where the
  // player is already looking; the countdown itself stays in the bar. No arrival number here — for a
  // rover parked near the upwind rim the front is already on it, and a toast cannot be wrong about
  // the weather it is announcing.
  const ph = stormField.phase;
  if (ph !== stormPlay.phase) {
    if (ph === 'front') {
      stormPlay.events++;
      UI.toast(t('▸ 沙暴前沿已启动 — 驶近的光台是唯一的参照，信标即将失锁'));
      audio.radio('bad');
    }
    stormPlay.phase = ph;
  }

  for (const r of base.gridRigs) {
    const here = stormField.local(r.x, r.z);
    if (here > 0) r.film = Math.min(1, r.film + here * dt * FILM.DEPOSIT);
    if (r.film > FILM.WARN && !r.filmWarned) {
      r.filmWarned = true;
      UI.toast(t('⚠ {name}：阵列积尘 {pct}% — 出力下降，驶近光台长按 F 吹扫')
        .replace('{name}', t(r.name)).replace('{pct}', Math.round(r.film * 100)));
      audio.radio('bad');
    } else if (r.film < FILM.WARN * 0.3) r.filmWarned = false;
  }
  roverFilm = THREE.MathUtils.clamp(
    roverFilm + st.stormF * dt * FILM.RIDE - phys.speed * dt * FILM.SCOUR, 0, 1);
  updateSand(dt);

  const open = !!inp.keys.has('KeyF') && !photo.on && !paused && grid.battery > FILM.LANCE_MIN;
  stormPlay.lance = open;
  if (!open) { stormPlay.aim = null; return; }

  grid.battery = Math.max(0, grid.battery - FILM.LANCE_DRAIN * dt);
  roverFilm = Math.max(0, roverFilm - FILM.LANCE_SELF * dt);
  let best = null, bd = FILM.LANCE_R;
  for (const r of base.gridRigs) {
    const d = Math.hypot(phys.x - r.x, phys.z - r.z);
    if (d < bd && r.film > 0.001) { bd = d; best = r; }
  }
  stormPlay.aim = best;
  if (best) {
    best.film = Math.max(0, best.film - FILM.LANCE_TAP * dt);
    if (best.film < 0.02 && !best.cleaned) {
      best.cleaned = true;
      UI.toast(t('✔ {name}：阵列已吹净 — 出力恢复，光台重新亮起来').replace('{name}', t(best.name)));
      audio.radio('good');
    } else if (best.film > 0.05) best.cleaned = false;
  }
  // The lance is a jet of gas, so it shows the thing it is doing: the dust coming *off* the target,
  // thrown downwind of the beam. Emitting at the far end rather than the muzzle keeps the plume on
  // the array you are cleaning instead of in your own face.
  const yaw = phys.yaw;
  const mx = phys.x + Math.sin(yaw) * 1.5, mz = phys.z + Math.cos(yaw) * 1.5;
  const tx = best ? best.x : mx + Math.sin(yaw) * 7, tz = best ? best.z : mz + Math.cos(yaw) * 7;
  const ty = best ? surfaceAt(best.x, best.z) + 1.4 : 1.2;
  const dx = tx - mx, dz = tz - mz, dl = Math.max(0.001, Math.hypot(dx, dz));
  for (let i = 0; i < 3; i++) {
    const s = 7 + Math.random() * 5;
    fx.dust.emit(mx + (Math.random() - .5) * .6, 0.9 + Math.random() * .5, mz + (Math.random() - .5) * .6,
      (dx / dl) * s * 0.55, 1.4 + Math.random() * 1.6, (dz / dl) * s * 0.55, 0.55, 2.2);
    if (best && Math.random() < 0.5) {
      const a = Math.random() * 6.283;
      fx.dust.emit(tx + Math.cos(a) * 1.4, ty + Math.random() * 2.2, tz + Math.sin(a) * 1.4,
        Math.cos(a) * 2.6, 0.8 + Math.random() * 1.4, Math.sin(a) * 2.6, 0.9, 3.0);
    }
  }
}

// ═══════════════════════════ 信标失锁：沙尘打回"按地标驾驶" ═══════════════════════════
// The storm's second tax is on the cockpit, not the paint. Suspended fines are what scrambles the
// rover's optical fix, so the objective arrow degrades with the dust *at the rover* rather than with
// a global "storm on" flag — skirt around the leading edge and you keep your navigation, which makes
// reading the front a driving skill instead of a waiting game.
// Re-acquiring is not a timer either: the solution needs fixes, and the only fixes the rover can
// take are the lit tap columns it can actually see. That is what welds this to the dust ledger above —
// let a district's array silt up, its column dims, its landmark range shrinks, and the base stops
// being able to tell you where anything is. Cleaning an array is therefore also restoring your map.
const NAV = {
  LOSS: 0.30,        // local airborne dust above which the fix starts sliding
  DECAY: 0.62,       // lock/s shed at a fully loaded front
  HOLD: 1.8,         // s of breathable air before the solution re-runs at all
  REACQ: 0.34,       // lock/s regained with two or more landmarks in sight…
  LAND_MIN: 0.30,    // …and the fraction of that rate you get with none (you can always crawl back)
  LAND_R: 58,        // m — how far off a tap column still reads as a landmark
  BLIND: 0.34,       // below this the arrow is worse than no arrow, so stop drawing it
};
// One derived flag, three consumers (arrow, map, chip). The threshold is a gameplay decision and
// lives with the rest of them, so no HUD element gets to invent its own idea of "blind".
const nav = { lock: 1, wait: 0, landmarks: 0, homing: 0, blind: false, lost: false };

function updateNav(dt, st) {
  const dust = Math.max(stormField.local(phys.x, phys.z), st.stormF * 0.55);
  let lm = 0;
  // A thicker sky reaches less far, and a silted array is a dimmer column — both shorten the set of
  // things the rover can recognise, with no new geometry and no new number to read.
  const reach = NAV.LAND_R * (1 - Math.min(0.5, st.stormF * 0.45));
  for (const r of base.gridRigs) {
    if (!r.online || r.power < 0.2) continue;
    if (Math.hypot(phys.x - r.x, phys.z - r.z) < reach * (1 - r.film * 0.45)) lm++;
  }
  nav.landmarks = lm;

  const load = THREE.MathUtils.clamp((dust - NAV.LOSS) / (1 - NAV.LOSS), 0, 1);
  if (load > 0.02) {
    nav.wait = 0; nav.homing = 0;
    nav.lock = Math.max(0, nav.lock - dt * NAV.DECAY * load);
  } else {
    nav.wait += dt;
    const rate = NAV.REACQ * (NAV.LAND_MIN + (1 - NAV.LAND_MIN) * Math.min(1, lm / 2));
    if (nav.wait >= NAV.HOLD) nav.lock = Math.min(1, nav.lock + dt * rate);
    nav.homing = nav.lock >= 1 ? 0 : Math.max(0, NAV.HOLD - nav.wait) + (1 - nav.lock) / rate;
  }
  if(perks.has('comms'))nav.lock=1;
  nav.blind = nav.lock < NAV.BLIND;
  // Announce the loss, not the recovery: the recovery is the arrow visibly steadying, which needs no
  // permission slip, while the loss is the one moment the player's whole plan changes.
  if (nav.blind && !nav.lost) {
    nav.lost = true;
    UI.toast(t('⊘ 光学导航失锁 — 按地标驾驶，驶近亮着的光台才能重新定位'));
    audio.radio('bad');
  } else if (nav.lock > NAV.BLIND + 0.18) nav.lost = false;
}


// ───────────────────────── launch sequence ─────────────────────────
// A stack does not light into a dust front, and the chain's last beat now sends one across the pad on
// purpose — so the deck needs to say why nothing is counting down yet, with the same clock the top bar
// carries. Two conditions, because they are two different facts: the sky over the range has to be out
// of the front's way (including a wall the chain armed but has not launched, which is what makes the
// beat a deadline rather than a surprise), and the pad itself has to be free of hanging dust.
// Seconds come from the field analytically, so the number the deck counts cannot disagree with the
// wall on the horizon.
const LAUNCH_DUST_LIMIT = 0.12;
// The window has two conditions, and the second is not a taste preference — it is measured. The pad's
// own rule already treats a launch as a night event (both the 灯光秀 prompt and the pad's interact are
// gated on `nightF > 0.5`), and the deck cloud under each sky is not the same picture: at dayT 0.3072
// (sun 23 deg up, key 3.40) 450 smoke sprites are a tan smear with no edge, lost against a pink sky;
// at dayT 0.76 (nightF 0.736, key 1.28 moonlight, fog 0.00378) 915 of the same sprites read as a lit,
// rolling mass under the gantry with the stack rim-lit against stars. Same camera, same MET 4.02.
//
// `LAUNCH_DUSK_AT` is where the gate's own `nightF` crosses 0.5 on the way down: `nightF` is
// smoothstep(0.05, -0.12, el), which is 0.5 at el = -0.035, and el = sin((dayT - 0.25)·2pi) puts that
// on the descending branch at dayT 0.75 + asin(0.035)/2pi = 0.7556.
const LAUNCH_DUSK_AT = 0.7556;
function launchWindowHold() {
  const pad = base.launchPadPos;
  const clear = stormField.timeToClear();
  if (clear > 0 || stormField.local(pad.x, pad.z) >= LAUNCH_DUST_LIMIT)
    return `⚠ ${t('发射窗口 · 等待沙暴过境')}${clear > 0 ? ' ' + mmss(clear) : ''}`;
  if (env.state.nightF < 0.5)
    return `⚠ ${t('发射窗口 · 等待日落')}${' ' + mmss(((LAUNCH_DUSK_AT - env.dayT + 1) % 1) * env.dayLength)}`;
  return null;
}
// The instrument panel the finale is read from. It mounts its own DOM into the HUD and stays dark
// until the count starts; `launchDeck` is the one thing the game has to do beyond feeding it numbers —
// while a vehicle is flying, the rover's speed and its battery have nothing to contribute to the frame.
const telemetry = mountTelemetry();
let launchDeckOn = false;
let flightDirector=null, previewFlight=false, qaFly=null;
let savedFlight=null;
const camSound=new THREE.Vector3();
function startCountdown(real=false) {
  if(!previewFlight)storeRun();
  savedFlight={day:env.dayT,threshold:post.bloom.threshold};
  stormField.holdSky();stormField.amplitude=0;stormField.edge=stormField.trail=-320;
  env.dayHold=true;env.dayT=.714;
  markers.group.visible=false;if(outposts)outposts.group.visible=false;transit.group.visible=false;launchDeckOn=true;launch.phase='countdown';launch.lastCd=0;
  guidance.layer.visible=false;stormWall.visible=false;
  document.body.classList.add('launching');
  UI.countdown(null);input.clear();tap=false;
  dock(base.launchRig,false);
  flightDirector??=createDirector(scene,base.launchRig,camera,post);
  launch.flight=createLaunch(base.launchRig,launch).start();
  launch.flight.realtime=real;launch.flight.earth=previewFlight;
}
const flightAudio={ignition:'ignition',liftoff:'liftoff',meco:'meco',staging:'staging',boostback:'relight',
  brake:'relight',catch:'landing',seco:'seco',landing:'relight',splash:'landing'};
function updateLaunch(dt){
  const f=launch.flight;
  f.fast=input.inp.keys.has('Space');
  if(qaFly===null)f.update(dt);
  launch.phase=f.met<0?'countdown':'flight';
  launch.cd=Math.ceil(-f.met);
  const mix=!cinematic&&started&&audio.syncFilm(f);
  if(!mix&&launch.cd>0&&launch.lastCd!==launch.cd&&qaFly===null){audio.cue();launch.lastCd=launch.cd;}
  for(const e of f.drain())if(!mix&&flightAudio[e.id])audio.launchEvent(flightAudio[e.id],0);
  if(!f.earth&&(f.met<21||(f.met>=400&&f.met<422))){
    env.update(dt,rover.group.position,elapsed,renderer,camera.getWorldDirection(_viewDir));
    if(scene.fog)scene.fog.density=f.met>=400?.00037:.00165;
  }
  flightDirector.show(f,dt,prefs.motion);
  if(!f.earth&&f.mode==='pad')shadowBudget?.update(camera.position);
  telemetry.update(f);
  const r=f.met<422?f.bThr:f.uThr;
  const air=f.heat*.98+(f.mode==='ocean'?.38:f.compression*.6);
  const power=Math.min(1,r+(f.met>=159.5&&f.met<165?.55:0)+.55*air);
  const dir=camera.getWorldDirection(_viewDir);
  audio.update(dt,(audioIn={
    drift:false,boost:0,brake:0,race:false,surfaceType:'paved',impact:0,
    speed01:0,rpm:0,power:0,stormF:0,windLoad:air,windGust:0,wind01:air,dustHere:0,nightF:.4,
    camPos:camera.position,camFwd:dir,camUp:camera.up,roverPos:rover.group.position,leakActive:false,
    launchIntensity:power,launchThrust:power,launchAlt:0,launchProx:1,
    padPos:camSound.copy(camera.position).addScaledVector(dir,10),blast:0,
  }));
  if(f.done&&qaFly===null)finishLaunch();
}
function leaveScreening(){
  audio.syncFilm(null);flightDirector.exit();telemetry.hide();input.clear();tap=false;
  markers.group.visible=true;if(outposts)outposts.group.visible=true;transit.group.visible=true;launchDeckOn=false;env.dayHold=false;stormField.freeSky();chase.reset=true;
  env.dayT=savedFlight.day;post.bloom.threshold=savedFlight.threshold;
  if(post.ssao)post.ssao.enabled=!!quality.ssao&&degradeLevel<2;
  document.body.classList.remove('launching','clean-flight');
}
function finishLaunch(){
  leaveScreening();launch.phase='done';launch.doneAt=elapsed;audio.cue('win');
  const title=`<h2>${tr('飞行任务完成','Flight complete')}</h2><p>${tr('塔臂捕获助推器 · 星舰基地回收','Booster caught · Ship recovered at pad')}</p>`;
  if(previewFlight){
    shell.report(title+row('捕获','Capture','T+ 00:06:54')+row('基地回收','Pad recovery','T+ 01:05:40'));
    $('continue').textContent=tr('再次观看','Watch again');
    $('continue').onclick=()=>{shell.close();resume();startCountdown();};
    return;
  }
  resultsShown=true;missions[3].done=true;activeMission=4;renderMissions();storeRun();
  const award=unlock(4);
  shell.report(title+`<p>${tr('收到你的信号了，06 号。我们在基地留了六封信。跟着信号找找看。','Signal received, Six. Follow the radio signals to find six letters we left for you.')}</p>`+missionSummary()+(award?`<p>${award}</p>`:'')+
    row('行动用时','Duration',fmtTime(campaignTime))+row('精准并网','Perfect links',stats.perfect+' / '+GRID_COUNT)+row('最佳连采','Best chain','× '+stats.best)+row('救援','Recoveries',stats.tows));
}

let feedback;
function confirmArea(x,y,z,color=0x6efbe0,r=5){
  feedback??=feedbackPool(scene);
  feedback.fire(x,y,z,color,r);
}
let launchCamW = 0;                       // 0..1 blend into the launch framing
const launchAim = new THREE.Vector3();
const launchAir = { x: 0, y: 0, z: 0, w: 0 };   // held camera station for the ascent tracking shot
const DUST_SCALE_HEIGHT=900;
function warpTo(wx, wz, facePad = false, search = 8) {
  let bx = wx, bz = wz, bs = Infinity;
  const solids = (base?.colliders || []).filter(c => c.floor === undefined);
  for (let dx = -search; dx <= search; dx += 2) for (let dz = -search; dz <= search; dz += 2) {
    // Flatness alone used to pick the pose: a demo URL asking for the launch apron could be parked
    // inside a gantry, and the rover then had no controls left to push itself out with.
    const s = surfaceSlope(wx + dx, wz + dz) + (gapFrom(solids, wx + dx, wz + dz) >= 0.3 ? 0 : 9);
    if (s < bs) { bs = s; bx = wx + dx; bz = wz + dz; }
  }
  [bx, bz] = freeLanding(bx, bz);
  phys.x = bx; phys.z = bz; phys.y = platformAt(base.colliders, bx, bz) + 0.8;
  phys.vx = phys.vz = phys.vy = 0;
  // facePad: true → look at the launch pad, [x,z] → look at that landmark,
  // 'out' → aim down the bearing with the most straight daylight (the atPad arrival's rule)
  const out = facePad === 'out' ? outwardBearing(solids, bx, bz) : null;
  const ft = facePad === true ? ZONES.launch.pos : Array.isArray(facePad) ? facePad : null;
  if (out) phys.yaw = out.a;
  else if (ft) phys.yaw = Math.atan2(ft[0] - bx, ft[1] - bz);
  demoPin = { x: bx, z: bz, yaw: phys.yaw };
}

// ───────────────────────── photo mode ─────────────────────────
function togglePhoto(on) {
  photo.on = on ?? !photo.on;
  $('photo-ui').classList.toggle('hidden', !photo.on);
  UI.setHudVisible(!photo.on);
  document.body.classList.toggle('camera-mode',photo.on);document.body.classList.remove('photo-clean');
  audio.setPaused?.(photo.on);
  if(window.desktop)$('photo-share').textContent=tr('保存照片','Save photo');
  if (photo.on) { photo.yaw = phys.yaw; photo.pitch = 0.22; photo.dist = 8; }
}
addEventListener('pointerdown', e => { if (photo.on) { photo.dragging = true; photo.lx = e.clientX; photo.ly = e.clientY; } });
addEventListener('pointerup', () => photo.dragging = false);
addEventListener('pointermove', e => {
  if (photo.on && photo.dragging) {
    photo.yaw -= (e.clientX - photo.lx) * 0.005;
    photo.pitch = THREE.MathUtils.clamp(photo.pitch + (e.clientY - photo.ly) * 0.004, -0.35, 1.35);
    photo.lx = e.clientX; photo.ly = e.clientY;
  }
});
addEventListener('wheel', e => { if (photo.on) photo.dist = THREE.MathUtils.clamp(photo.dist + e.deltaY * 0.02, 4, 120); });
function updatePhotoCam(dt) {
  const t = phys.pose();
  const cx = t.x + Math.sin(photo.yaw) * Math.cos(photo.pitch) * photo.dist;
  const cz = t.z + Math.cos(photo.yaw) * Math.cos(photo.pitch) * photo.dist;
  const cy = Math.max(surfaceAt(cx, cz) + 1.2, t.y + 1 + Math.sin(photo.pitch) * photo.dist);
  camera.position.lerp(tmpV.set(cx, cy, cz), Math.min(1, dt * 5));
  camera.lookAt(t.x, t.y + 1.3, t.z);
  if (Math.abs(camera.fov - 55) > 0.05) { camera.fov += (55 - camera.fov) * dt * 4; camera.updateProjectionMatrix(); }
}
let photoTimer;
function shotNotice(msg){
  const note=$('capture-note');
  note.textContent=msg;
  clearTimeout(photoTimer);photoTimer=setTimeout(()=>note.textContent='',3100);
}
function shoot() {
  const fl = document.createElement('div');
  fl.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:99;transition:opacity .4s';
  document.body.appendChild(fl);
  requestAnimationFrame(() => { fl.style.opacity = 0; setTimeout(() => fl.remove(), 450); });
  post.composer.render();
  if(window.desktop){
    renderer.domElement.toBlob(async blob=>{
      try{
        await window.desktop.photo(new Uint8Array(await blob.arrayBuffer()));
        shotNotice(tr('照片已存入「图片」/ Red Starbase','Saved to Pictures / Red Starbase'));
      }catch{shotNotice(tr('未能保存照片，请检查图片目录','Could not write to Pictures'));}
    },'image/png');
    return;
  }
  const url = renderer.domElement.toDataURL('image/png');
  const a = document.createElement('a');
  a.href = url; a.download = `RED-STARBASE-${Date.now()}.png`; a.click();
  photo.lastShot = url;
  shotNotice(tr('已下载照片','Photo downloaded'));
}
$('photo-share').onclick = async () => {
  if(window.desktop){shoot();return;}
  if (!photo.lastShot) { shoot(); }
  try {
    const blob = await (await fetch(photo.lastShot)).blob();
    if (navigator.canShare && navigator.canShare({ files: [new File([blob], 'shot.png', { type: 'image/png' })] })) {
      await navigator.share({ files: [new File([blob], 'shot.png', { type: 'image/png' })], title: 'RED STARBASE', text: '我在火星开漫游车' });
    } else { UI.toast('当前浏览器不支持直接分享 · 已下载图片'); }
  } catch { /* user cancelled */ }
};

// ───────────────────────── leaderboard ─────────────────────────
// ───────────────────────── runtime unstick ─────────────────────────
// A2's scan says the base has no wedges left in it, so whatever still pins a rover is a case the
// scan cannot see: a prop moved by a later commit, a slope that grabs the wheels, two discs whose
// push-out normals cancel between substeps. The player must never be left holding keys against
// static geometry — that is the exact report this replaces ("WASD 失效") — so `update` watches for
// the state and drives the rover out of it itself:
//   detect    a pedal buried and the hull going nowhere for 2.2 s — see the measurements behind
//             `STALL_V`. Net ground alone is not the state: a brake-and-reverse shuffle ends where it
//             started with 7 m/s on the speedometer, and taking the wheel from a rover that is
//             driving is the same lost-control report in a different costume.
//   back-out  real throttle, away from the deepest contact. Same grip, same slope, same collision
//             response: it is a drive, not a rescue. Which heading, in what order, is decided by what
//             a wedged hull can actually execute — see `rescuePlans`. It is done when the faces that
//             held it have let go, not when the odometer has ticked over — see `outOfPocket`.
//   jack      once the ranked headings have each had their 1.8 s and none of them released the
//             pocket, raise the chassis on its recovery rams and glide to the nearest legal surface.
//             The collider discs are 2D, so lifting alone frees
//             nothing — the horizontal glide is the escape and the lift is what stops the wheels
//             dragging through the ground on the way.
// Nothing teleports and nothing clips: `jack` interpolates over 1.15 s with a smoothstep, so
// velocity starts and ends at zero and the rover never moves further in a frame than it drives,
// and a glide path is rejected unless every half metre of it is clear of props the rover was not
// ALREADY touching. Control is never taken away either — the raw key set is watched separately
// from the synthesised pedals, so tapping S or Space hands the rover straight back.
// BODY_R is imported from physics.js: the rescue planner and the physics solver must agree on how
// far a disc reaches, and a locally-typed 1.6 would silently let the planner park the rover inside
// a collider it thought it was avoiding.
const rescue = {
  phase: '', t0: 0, cool: 0, tries: 0, markT: 0, markX: 0, markZ: 0, markV: 0,
  stillT: 0, stillX: 0, stillZ: 0,
  ax: 0, az: 0, heading: 0, reverse: false, from: null, to: null, near: [], maxStep: 0,
  heldBrake: false, heldDrift: false, events: [],
  // The back-out is aimed at one entry from `rescue.plans` at a time. A heading that has already
  // had its 1.8 s and bought nothing is not retried — the next one is — so a pocket with three
  // plausible corridors gets three drives before anything is lifted.
  plans: [], plan: 0, planX: 0, planZ: 0, straight: false, wedged: null,
};
// The discs holding the hull right now: the body ring overlaps them, with the same 0.35 m of slack
// the ring search in `nearestLegalSurface` has always used. One rule, three readers — the glide
// path may cross these, the escape test is measured against these, and the back-out is aimed
// relative to these.
function wedgedFaces(list) {
  return new Set(list.filter(c => Math.hypot(phys.x - c.x, phys.z - c.z) < c.r + BODY_R + 0.35));
}

// The nearest point the rover could legally be parked: outside every body ring, on ground it can
// actually sit on, and reachable along such a line. Rings grow outward, so the first ring with any
// answer holds the nearest one; onward daylight breaks ties.
//
// `PLAYFIELD_R` is the same test seen from the other side. The island is a disc: past its radius the
// ground climbs the crater wall and then drops 30 m into a void the terrain mesh does not even cover,
// so a legal surface out there is a lie the rescue can keep acting on — carrying the rover onto flat
// nothing, which is precisely how A5's permanent stuck read. It reads `RIM.face` rather than deriving
// its own margin, because that is the radius the barrier's discs actually stop a rover's skin at and
// the radius the dust veil draws on: three consumers, one circle, so the rescue can never park a
// rover past the wall the player can see.
const PLAYFIELD_R = RIM.face;
function nearestLegalSurface(list, maxR = 13) {
  const wedged = wedgedFaces(list);
  for (let r = 2.5; r <= maxR; r += 1.25) {
    let best = null;
    for (let k = 0; k < 24; k++) {
      const a = ((k + (Math.round(r / 1.25) % 2)) / 24) * Math.PI * 2;
      const x = phys.x + Math.sin(a) * r, z = phys.z + Math.cos(a) * r;
      if (Math.hypot(x, z) > PLAYFIELD_R || surfaceSlope(x, z) > 0.55) continue;
      if (gapFrom(list, x, z) < 0.3) continue;
      if (!glideClear(list, phys.x, phys.z, x, z, wedged)) continue;
      const onward = Math.min(3, Math.max(0, gapFrom(list, x + Math.sin(a) * 3, z + Math.cos(a) * 3)));
      const score = r - onward;
      if (!best || score < best.score) best = { x, z, r, a, score };
    }
    if (best) return best;
  }
  return null;
}

// The headings a back-out can try, best first.
//
// Ranking by straight-line daylight alone was the bug. At the chopstick-tower/cargo-booster joint the
// widest corridor (10 m of daylight) runs 90° off the hull; the rescue steered toward it, and a hull
// already jammed between two discs cannot pivot — physics.js's turn authority is scaled by speed,
// and the speed is zero — so the drive scraped 1.1 m and called it done. Reversing with no steering
// from the identical stance walked 41.6 m out and never tripped the detector at all. So an
// along-the-hull heading (fore or aft, either executes as a straight line) beats any amount of
// daylight off the axis, and daylight only breaks ties among equals.
function rescuePlans() {
  const list = [];
  for (let k = 0; k < 16; k++) {
    const a = phys.yaw + (k / 16) * Math.PI * 2;
    let d = 0;
    while (d < 10 && gapFrom(rescue.near, phys.x + Math.sin(a) * (d + 0.5), phys.z + Math.cos(a) * (d + 0.5)) >= 0) d += 0.5;
    const off = Math.abs(wrapPi(a - phys.yaw));
    list.push({ a, d, straight: Math.min(off, Math.PI - off) < 0.25 });
  }
  // zero daylight is never executable, whatever the alignment — an entry that cannot leave the spot
  // it stands on ranks below one that can, so `!pick.d` below means "no heading works", not
  // "the best-aligned heading happens to be a wall".
  const rank = p => (p.d > 0 ? 2 : 0) + (p.straight ? 1 : 0);
  return list.sort((x, y) => (rank(y) - rank(x)) || (y.d - x.d));
}

// The solids that could be holding the hull: every non-floor disc within one survey sweep. Both the
// detector's contact test and `startRescue`'s back-out survey read this, so the two cannot disagree
// about what is around the rover.
const nearSolids = () => base.colliders.filter(c => c.floor === undefined &&
  Math.hypot(phys.x - c.x, phys.z - c.z) < c.r + BODY_R + 26);

// Out of the pocket, which is not the same as out in the open. The old exit test was "1.9 m of
// movement", and a rover nose-down on one wall clears that by lurching sideways off it — the rescue
// then stood down, the player pressed W again, and the wedge caught it again. That loop, repeated at
// 2.2 s intervals, is what reads as "WASD 失效". The escape is measured against the specific faces
// that were holding the hull: every one of them must be released.
function outOfPocket() {
  if (!rescue.wedged) return true;
  for (const c of rescue.wedged)
    if (Math.hypot(phys.x - c.x, phys.z - c.z) - c.r - BODY_R < 0.25) return false;
  return true;
}

// "Stuck" is the report's own sentence, measured in one window: the hull sits still for over two
// seconds while a pedal is buried. Anything looser has been falsified by measurement.
//
// Net ground alone filed brake-and-reverse shuffles as deadlocks (three spots, hull touching
// nothing, every heading with 10 m of daylight, 1.6-7.2 m/s at the instant the rescue took the
// wheel; re-driven from the same pose they covered 18-40 m). Requiring contact instead let a
// driving rover arm the rescue the moment one disc entered the body ring: (-8.6, 10.4) in a 420 s
// soak, a 6.5 s window that wandered at up to 14.7 m/s and came back inside a metre of its own
// anchor, armed with one bearing face at 3.5 m/s and released itself after 1.9 m of a loop. A wall
// brush is not a wedge. What separates the two is not what the hull touches but what it does — a
// real wedge is a hull the throttle cannot move, so the detector now measures exactly that, and
// `held`/`pocket` stay in the record as diagnosis rather than gate.
//
// The anchor slides: any excursion to `STALL_V`, or a metre of ground covered, restarts the count
// (`rescueWatch`). That is what keeps a rover grinding up a steep slope (0.5 m/s, and climbing) out
// of it, and why no separate speed maximum over a wider window is needed — a terrain pin with no
// discs in reach arms on the same rule as a prop wedge, which was the only case the old contact test
// could not see at all.
const STALL_V = 1.0;   // m/s — the speedometer's own rounding floor: below this the hull reads 0
const STALL_T = 2.2;   // s   — "持续 >2s", the same bar the audit files a stall with
const PIN_NET = 0.9;   // m   — the same "less than a metre of ground" the audit measures a window by

// One line in the audit trail. `out: ''` marks a still-running attempt, which is how `escalate` and
// `returnToPlateau` know which record their phase change belongs to.
function rescueRec(cause) {
  const vf = phys.vx * Math.sin(phys.yaw) + phys.vz * Math.cos(phys.yaw);
  const rec = { t: +elapsed.toFixed(1), cause, pos: [+phys.x.toFixed(1), +phys.z.toFixed(1)],
    yaw: +phys.yaw.toFixed(2), vf: +vf.toFixed(2), slope: +surfaceSlope(phys.x, phys.z).toFixed(2),
    grounded: phys.grounded, onFloor: phys.onFloor, discs: rescue.near.length,
    winV: rescue.markT ? +rescue.markV.toFixed(2) : null, held: wedgedFaces(nearSolids()).size,
    // what the gate actually saw: how long the hull has been neither moving nor covering ground
    still: rescue.stillT ? +(elapsed - rescue.stillT).toFixed(2) : null,
    stillNet: rescue.stillT ? +Math.hypot(phys.x - rescue.stillX, phys.z - rescue.stillZ).toFixed(2) : null,
    out: '' };
  rescue.events.push(rec);
  if (rescue.events.length > 24) rescue.events.shift();
  return rec;
}

// How many of the ranked headings get driven before the chassis is lifted. Each costs 1.8 s, so three
// is already 5.4 s of the player's time; a pocket that will not release down any of them is not a
// survey problem but a real wedge, and `escalate`'s ring search is wider than the heading set.
const PLAN_TRIES = 3;

// Arm the back-out on `rescue.plans[rescue.plan]` — the heading, whether it runs along the hull, and
// the faces the body ring has to release before the attempt counts as an escape.
function usePlan(rec) {
  const p = rescue.plans[Math.min(rescue.plan, rescue.plans.length - 1)];
  rescue.phase = 'back-out';
  rescue.t0 = elapsed;
  rescue.ax = phys.x; rescue.az = phys.z;
  rescue.heading = p.a;
  rescue.straight = p.straight;
  rescue.reverse = Math.abs(wrapPi(p.a - phys.yaw)) > Math.PI / 2;
  rescue.wedged = wedgedFaces(rescue.near);
  rescue.maxStep = 0;
  Object.assign(rec, { open: +p.d.toFixed(1), plan: rescue.plan, straight: p.straight,
    reverse: rescue.reverse, heading: +p.a.toFixed(2),
    pocket: [...rescue.wedged].map(c => c.prop || c.name).slice(0, 4) });
  return p;
}

function startRescue(cause, inp) {
  rescue.near = nearSolids();
  // a pedal already down when the rescue fires is the player's own attempt, not a takeover
  rescue.heldBrake = inp.brake > 0.5;
  rescue.heldDrift = inp.drift > 0.5;
  rescue.tries++;
  // Outside the playfield there is nothing to back out of, and the back-out cannot even fail: it
  // calls itself done after 1.9 m of movement, which a rover leaning on the rampart gets for free
  // every time it is nudged off the wall. Measured — seven rescues in 60 s at r=118.4, each recorded
  // as "drove out" with 10 m of daylight behind it, and the carry never once being asked for. The
  // only exit from out there is the one a ring search can't answer, so go straight to it.
  if (Math.hypot(phys.x, phys.z) > PLAYFIELD_R) {
    rescueRec(cause).open = null;
    return escalate('outside-playfield');
  }
  if (!rescue.near.length) {
    // no prop within 26 m: this is terrain holding the wheels, so skip the drive-out
    rescueRec(cause).open = null;
    return escalate('terrain');
  }
  // Plan once, then walk the list. The detector can re-fire on the same pocket after a back-out that
  // released the hull only to catch it on the next prop over, so the cache is keyed to where it was
  // measured — more than 4 m on and the corridor it ranked is not the corridor in front of the nose.
  if (!rescue.plans.length || Math.hypot(phys.x - rescue.planX, phys.z - rescue.planZ) > 4) {
    rescue.plans = rescuePlans();
    rescue.plan = 0;
    rescue.planX = phys.x; rescue.planZ = phys.z;
  }
  const pick = usePlan(rescueRec(cause));
  // No heading has half a metre of daylight: the body ring is inside overlapping props, so there is
  // nothing to drive toward and throttle only leans on the pile. A carry is the only exit — going
  // through the back-out first just lets the collision solver throw the rover out blind.
  if (!pick.d) return escalate('buried');
  // Say what the rescue is about to do. "探测到卡死" alone is what made players report dead keys:
  // the wedge has a direction it can leave in, and the one thing that does not work is pushing
  // forward — so the correction is the message, not just the animation.
  UI.toast(pick.straight && rescue.reverse
    ? '⟲ 车头被顶死在夹缝里 — 自动倒车驶出，按 S 自己倒出来也行'
    : '⟲ 探测到卡死 — 自动脱困程序介入，倒出夹缝');
  audio.radio('beep');
}

// A rover outside the playfield has an answer a ring search can never produce, because it is not
// nearby — it is inward. Same `jack` glide as an ordinary carry, so it still comes down on its own
// rams onto ground `surfaceAt` covers, at a bearing it can drive away from; only the destination
// rule differs. The radii step inboard until the landing is clear of every prop's body ring.
function returnToPlateau() {
  const a = Math.atan2(phys.x, phys.z);                 // the rover's own bearing out from the hub
  let to = null;
  for (let k = 0; k < 4 && !to; k++) {
    const r = PLAYFIELD_R - 10 - k * 11;
    const p = { x: Math.sin(a) * r, z: Math.cos(a) * r };
    if (gapFrom(base.colliders, p.x, p.z) > 0.6) to = { ...p, r, a };
  }
  if (!to) return false;
  to.slip = Math.hypot(to.x - phys.x, to.z - phys.z);
  rescue.phase = 'jack'; rescue.t0 = elapsed; rescue.maxStep = 0;
  rescue.from = { x: phys.x, z: phys.z }; rescue.to = to;
  const rec = rescue.events[rescue.events.length - 1];
  if (rec && rec.out === '') Object.assign(rec, { out: 'returned', slip: +to.slip.toFixed(1), cause: 'outside-playfield' });
  UI.toast('⟲ 已越出环形山壁 — 回收程序把漫游车送回台地');
  audio.radio('beep');
  return true;
}

function escalate(cause) {
  // Each failed attempt looks wider: a pocket the first 13 m cannot answer is a deep one.
  const outside = Math.hypot(phys.x, phys.z) > PLAYFIELD_R;
  const to = outside ? null : nearestLegalSurface(rescue.near, Math.min(25, 13 + 4 * (rescue.tries - 1)));
  if (!to) {
    if (outside && returnToPlateau()) return;
    const rec = rescue.events[rescue.events.length - 1];
    if (rec && rec.out === '') rec.out = 'unresolved';
    rescue.phase = ''; rescue.cool = 4;
    UI.toast('⚠ 自动脱困找不到落点 — 请按 S 倒车离开这里');
    return;
  }
  rescue.phase = 'jack'; rescue.t0 = elapsed; rescue.maxStep = 0;
  rescue.from = { x: phys.x, z: phys.z }; rescue.to = to;
  const rec = rescue.events[rescue.events.length - 1];
  if (rec && rec.out === '') Object.assign(rec, { out: 'jack', slip: +to.r.toFixed(1), cause });
  UI.toast('⟲ 自动脱困 — 抬升车体，滑向最近净空路面');
}

function endRescue(out) {
  const rec = rescue.events[rescue.events.length - 1];
  if (rec) Object.assign(rec, { out, gotOut: +Math.hypot(phys.x - rec.pos[0], phys.z - rec.pos[1]).toFixed(1),
    at: +elapsed.toFixed(1), maxStep: +rescue.maxStep.toFixed(2) });
  rescue.phase = ''; rescue.cool = 3;
  // The survey belongs to the pocket, not to the run. Once the hull is free, the next wedge is a
  // different geometry and gets its own ranking.
  rescue.plans = []; rescue.plan = 0; rescue.wedged = null; rescue.straight = false;
  if (out === 'drove out' || out === 'carried') rescue.tries = 0;
  rescue.markT = 0; rescue.stillT = 0;
}

// The pedals the physics receives. Outside a rescue these are exactly the player's.
function rescuePedals(inp) {
  const cmd = { gas: inp.gas, brake: inp.brake, steer: inp.steer, drift: inp.drift };
  if (rescue.phase !== 'back-out') return cmd;
  const nose = rescue.reverse ? wrapPi(rescue.heading + Math.PI) : rescue.heading;
  const err = wrapPi(nose - phys.yaw);
  cmd.gas = rescue.reverse ? 0 : 0.8;
  cmd.brake = rescue.reverse ? 1 : 0;
  cmd.drift = 0;
  // positive steer increases yaw in forward gear.
  // Except on an along-the-hull plan: steering there is the failure. A wedge pins the hull so hard
  // that physics.js's speed-scaled turn authority cannot rotate it, so the steer pedal buys scrub
  // instead of heading — the drive grinds sideways against the faces it is trying to leave.
  cmd.steer = rescue.straight ? 0
    : Math.abs(inp.steer) > 0.25 ? inp.steer : (rescue.reverse ? -1 : 1)*Math.sign(err) * Math.min(1, Math.abs(err) * 1.6);
  return cmd;
}

// The recovery carry itself: a smoothstep slide, lifted clear of the surface it leaves.
function rescueGlide(dt) {
  const T = 1.15;
  const f = Math.min(1, (elapsed - rescue.t0) / T);
  const e = f * f * (3 - 2 * f);
  const x = THREE.MathUtils.lerp(rescue.from.x, rescue.to.x, e);
  const z = THREE.MathUtils.lerp(rescue.from.z, rescue.to.z, e);
  rescue.maxStep = Math.max(rescue.maxStep, Math.hypot(x - phys.x, z - phys.z));
  const gy = platformAt(base.colliders, x, z);
  phys.x = x; phys.z = z;
  phys.groundY = gy; phys.onFloor = gy > surfaceAt(x, z) + 0.05;
  phys.prevGroundH = gy + 0.46;
  phys.y = gy + 0.46 + 0.55 * Math.sin(Math.PI * e);   // up on the rams, down onto the new surface
  phys.vx = 0; phys.vy = 0; phys.vz = 0; phys.speed = 0; phys.lateral = 0; phys.grounded = true;
  phys.pitch += (0 - phys.pitch) * Math.min(1, dt * 4);
  phys.roll += (0 - phys.roll) * Math.min(1, dt * 4);
  if (f >= 1) endRescue('carried');
}

// The detector's bar is the report's own sentence — throttle buried, the hull going nowhere, for over
// two seconds — so the game can never claim it recovered something the audit would not still file as
// a deadlock, and never steal the wheel from a rover that is driving. See `STALL_V` for the
// measurements that retired both the net-only rule and the contact rule.
function rescueWatch(inp, dt) {
  if (rescue.cool > 0) rescue.cool = Math.max(0, rescue.cool - dt);
  const push = Math.max(inp.gas, inp.brake);
  if (rescue.phase === 'back-out') {
    const moved = Math.hypot(phys.x - rescue.ax, phys.z - rescue.az);
    // An escape is the pocket letting go, not the odometer ticking over: see `outOfPocket`.
    if (moved > 1.9 && outOfPocket()) return endRescue('drove out');
    // S / Space is the "I will get out myself" gesture, and the rescue never uses either pedal,
    // so a fresh press hands the rover back inside the same frame
    if ((inp.brake > 0.5 && !rescue.heldBrake) || (inp.drift > 0.5 && !rescue.heldDrift)) {
      return endRescue('player took over');
    }
    if (elapsed - rescue.t0 > 1.8) {
      // The hull did not move, so this heading is spent — but the survey found up to sixteen of
      // them, and a wedge usually has one working exit the daylight ranking did not put first.
      // Walk the list before anything is lifted; each entry is its own line in the audit trail.
      if (rescue.plan + 1 < Math.min(PLAN_TRIES, rescue.plans.length)) {
        rescue.plan++;
        usePlan(rescueRec('next-heading'));
        return;
      }
      return escalate('back-out failed');
    }
    return;
  }
  if (rescue.phase || rescue.cool > 0 || teleOpen || demoPin || photo.on || grid.dead || paused) {
    rescue.markT = 0; rescue.stillT = 0;
    return;
  }
  if (push < 0.15) { rescue.markT = 0; rescue.stillT = 0; return; }
  if (push < 0.35) return;
  // the wider window is what the record reports (`winV`, `windowNet`): how long the pedal has been
  // buried, how much ground it bought, and how fast the hull was going while it did
  if (!rescue.markT) { rescue.markT = elapsed; rescue.markX = phys.x; rescue.markZ = phys.z; rescue.markV = 0; }
  if (phys.speed > rescue.markV) rescue.markV = phys.speed;
  if (elapsed - rescue.markT >= STALL_T) { rescue.markT = elapsed; rescue.markX = phys.x; rescue.markZ = phys.z; }
  // The anchor is one sliding mark, not a tally: walking speed or a metre of ground restarts the
  // count, so what survives to `STALL_T` is a hull a buried throttle cannot move — the wedge, the
  // wall that has it nose-down, and the wheels in a hollow all read the same way, discs or no discs.
  if (!rescue.stillT || phys.speed >= STALL_V ||
      Math.hypot(phys.x - rescue.stillX, phys.z - rescue.stillZ) >= PIN_NET) {
    rescue.stillT = elapsed; rescue.stillX = phys.x; rescue.stillZ = phys.z;
  }
  if (elapsed - rescue.stillT >= STALL_T && phys.grounded) startRescue('no-net-progress', inp);
}

// ───────────────────────── main update ─────────────────────────
let lastInfoZone = null;
function update(dt) {
  elapsed += dt;
  // Read once at the top: the HUD, the lamps and the post pass all need the day/night state, and
  // an info-zone line that used `st` before its old declaration point threw straight out of
  // tick() — which skipped the render call and froze the canvas for the rest of the session.
  const st = env.state;
  const inp = input.read(dt);
  if(launchDeckOn){updateLaunch(dt);return;}
  transit.update(dt,elapsed,st.nightF);
  markers.update(st.nightF);
  outposts?.update(dt,elapsed,st.nightF,outside);
  $('sync').hidden=true;
  tap=tap || (!!inp.interact && !interactDown);
  interactDown=!!inp.interact;
  const locked=drone.active||launchDeckOn||(race.active&&(race.ready>0||(race.dispatch&&!race.dispatch.job)));
  if(locked) inp.gas=inp.brake=inp.steer=inp.drift=inp.interact=0;
  if(!race.active&&!locked){
    updateStormPlay(dt,st,inp);updateNav(dt,st);campaignTime+=dt;
    if (!contractState.active && Math.floor(campaignTime / 300) !== contractState.sol) refreshContractSol();
    if(campaignTime-lastSave>=4)storeRun();
  }
  if(!locked)drive(dt,inp,phys,stats,perks,!grid.dead,audio);
  else stats.burst=0;
  const sag = race.active ? 1 : grid.dead ? 0 : THREE.MathUtils.clamp((grid.battery - 0.06) / 0.16, 0.42, 1);
  // What the weather hands the vehicle. The air velocity is passed as velocity, never as a force:
  // ½ρCdA/m on a 260 kg boxy chassis in 0.020 kg/m³ air is 7.3e-5, so the force is the physics
  // module's own arithmetic and the mass and area stay next to the wheels that pay them. The storm
  // reaches the driver through `soft` — dust bedded under the tyres, which is a surface effect on
  // Mars and the only place a 0.02 kg/m³ atmosphere can legally be felt. The gust term doubles as
  // the camera buffeting amplitude a frame later, so nothing has to agree with the weather by hand.
  const _wHere = st.stormF;
  const _wGust = 0.55 + 0.45 * (st.stormGust || 0);
  const wind = {
    vx: stormField.wx * stormField.speed, vz: stormField.wz * stormField.speed,
    soft: THREE.MathUtils.clamp(0.8 * _wHere + 0.4 * stormField.dustLoad, 0, 1),
    gust: _wGust * _wHere,
  };
  lastWind = wind;
  if (locked) {
    phys.vx=phys.vz=phys.vy=phys.speed=phys.enginePower=phys.lateral=0;phys.drifting=false;
  } else if (rescue.phase === 'jack') {
    rescueGlide(dt);
  } else {
    const cmd = rescuePedals(inp);
    phys.update(dt, { boost:stats.burst,gas: cmd.gas * sag, brake: cmd.brake, steer: cmd.steer, drift: cmd.drift * (grid.dead ? 0 : 1) }, base.colliders, wind);
  }
  if(!locked)rescueWatch(inp,dt);
  // a demo warp parks the rover for the cinematic shot; the moment someone touches the
  // controls they own it again, otherwise ?demo=… leaves a player with a dead throttle
  if (demoPin && (inp.gas || inp.brake || inp.steer || inp.drift)) demoPin = null;
  if (demoPin) {
    // pin at the exact settled ride height — any higher and a demo shot shows the rover hovering
    phys.x = demoPin.x; phys.z = demoPin.z; phys.y = platformAt(base.colliders, phys.x, phys.z) + 0.46;
    phys.vx = phys.vy = phys.vz = 0; phys.speed = 0; phys.yaw = demoPin.yaw;
  }
  const pose = phys.pose();
  rover.group.position.set(pose.x, pose.y + 0.12, pose.z);
  rover.group.rotation.order = 'YXZ';
  rover.group.rotation.set(pose.pitch, pose.yaw, -pose.roll);
  // A storm's deposit is only believable if it lands on the thing you are sitting in. Driving
  // scours the windward body panels, so the film climbs with deposition load but is rubbed back
  // down by ground speed — the same balance that leaves the panels clean after a run and filthy
  // after an hour parked in the front. It is now its own accumulator rather than a copy of the
  // island-wide load, which is what lets the lance take it off and the paint stay clean afterwards.
  rover.setDust(roverFilm);
  // wheels
  const omega = (phys.speed * Math.sign(phys.vx * Math.sin(pose.yaw) + phys.vz * Math.cos(pose.yaw) || 1)) / 0.46;
  // the modelled wheels show the angle the physics is actually using, so the tyres and the
  // arc through the corner agree instead of the wheels lagging a smoothed copy of the key
  const wa = phys.wheelAngle;
  rover.update?.(dt,{time:elapsed,speed:phys.speed,brake:inp.brake,drift:inp.drift,boost:stats.burst,colliders:base.colliders});
  const track=rover.wheels.length===4?truckTracks:tracks;
  let wi=0;
  for (const w of rover.wheels) {
    const d = w.userData;
    w.rotation.y = d.row === 0 ? wa : (d.row === 2 ? -wa * 0.45 : 0);
    d.spin.rotation.x += omega * dt;
    w.getWorldPosition(track[wi++]);
  }
  updateGroundFX(dt,fx,skids,track,phys,inp,stats.burst,st,base.colliders);
  const aLvl = audio.level();

  // info zones
  let zone = null, bestD = 1e9, nearSite = null;
  for (const z of base.infoZones) {
    if (z.r > 9000) continue;
    const d = Math.hypot(phys.x - z.pos[0], phys.z - z.pos[1]);
    if (d < z.r && d < bestD) { bestD = d; zone = z; }
  }
  const samplesZone = liveSamples().length ? base.infoZones.find(z => z.key === 'samples') : null;
  for (const s of liveSamples()) {
    const d = Math.hypot(phys.x - s.x, phys.z - s.z);
    if (!s.taken && d < 10 && (!nearSite || d < nearSite.d)) nearSite = { s, d };
  }
  // A site under a drift outranks whatever pad it happens to stand beside. Six of the nine sit on a
  // zone's outer edge, and the launch mount's circle swallows one of them: measured 2026-09-22, parked
  // 5.2 m from a 70 %-buried crystal the card read 「星舰总装塔」 and said nothing about the refusal —
  // which is the exact silence this slot exists to prevent. Nothing else may steal the panel, because
  // an unburied site yields on contact and never needed the card at all.
  if (nearSite && samplesZone) {
    if (nearSite.s.buried >= SAND.DEAD) zone = samplesZone;
    else if (!zone) zone = samplesZone;
  }
  // The action slot is written *before* the card is painted. `showInfo` caches the card body by zone
  // key and only repaints when the zone changes, so a hudAction assigned after that call lands a frame
  // late — which is to say never, for a player who stands still. Measured 2026-09-22: the 修复 prompt at
  // the tanks and the 灯光秀 prompt at the pad were both invisible while parked inside their own zones.
  if (zone?.key === 'tanks' && !leakFixed) zone.hudAction = `${t('靠近白色雾流，按住')} ${input.isTouch ? t('「交互」') : 'E'} ${t('修复')}`;
  // The light show was a discoverable-by-accident feature; it is the one thing to do at the pad
  // after dark, so the panel says so in the same slot the repair instruction uses.
  if (zone?.key === 'launch' && st.nightF > 0.5 && showOn <= 0 && launch.phase === 'idle')
    zone.hudAction = `${t('按住')} ${input.isTouch ? t('「交互」') : 'E'} ${t('点亮星舰灯光秀')}`;
  if (zone !== lastInfoZone) { lastInfoZone = zone; UI.showInfo(zone); }
  // Two slots hold a number that changes while the player does not move, so they cannot ride the
  // cached paint and hand `showInfo` a fresh object instead.
  //
  // The buried site is the one case where nothing is supposed to happen on contact: it reports the
  // cover depth rather than the reward, and names the verb that fixes it, so the mechanic reads as
  // weather and not as a broken trigger.
  if (zone?.key === 'samples' && nearSite && nearSite.s.buried >= SAND.DEAD) {
    UI.showInfo({ ...zone, key: 'samples', hudAction: `${t('覆沙')} ${Math.round(nearSite.s.buried * 100)}% · ${siteName(nearSite.s)} — ${t('绕圈开快些，用车轮把沙刮开')}` });
  }
  // The deck is where the chain's weather has to be legible: parked inside the countdown ring with
  // nothing happening, the player must be able to read the reason and its clock.
  if (zone?.key === 'watch' && launchArmed && launch.phase === 'idle') {
    UI.showInfo({ ...zone, key: 'watch', hudAction: launchWindowHold() || t('★ 已抵达观礼台 — 发射程序即将启动') });
  }

  // missions
  const nearLeak = Math.hypot(phys.x - base.leakPoint.x, phys.z - base.leakPoint.z) < 12;
  if(!race.active&&!drone.active&&mAct()==='leak'&&!leakFixed){
    if(nearLeak&&phys.speed<1.6){
      if(tune(dt,'valve',true)){
        stats.fixes++;
        confirmArea(phys.x,phys.y,phys.z,0x5affa8,1.5);
        if(stats.fixes>=3){
          leakFixed=missions[1].done=true;
          $('sync').hidden=true;audio.radio('good');advanceMission();
        }
        storeRun();
      }
    }else tuneTarget=null;
  }
  if(!race.active&&!drone.active&&mAct()==='samples'){
    for(const s of liveSamples()){
      if(s.taken||s.buried>=SAND.DEAD||dist(phys,s)>=radiusFor())continue;
      stats.chain++;stats.combo=18;stats.best=Math.max(stats.best,stats.chain);
      if(stats.chain>1)grid.battery=Math.min(1,grid.battery+.15);
      stats.boost=1;audio.cue('checkpoint');
      s.taken = true; s.group.visible = false; syncSiteWall(s); samplesTaken++;
      missions[2].n = samplesTaken;
      renderMissions(); audio.radio('beep');
      UI.toast(t('✦ 样本 {n}/{total} 已入库').replace('{n}', samplesTaken).replace('{total}', missions[2].total));
      const sampleY=surfaceAt(s.x,s.z)+.23;
      confirmArea(s.x,sampleY,s.z,0xffb958,3.4);
      for(let i=0;i<19;i++){
        const a=i*2.4,r=1+Math.random()*2;
        fx.spark.emit(s.x,sampleY+.4,s.z,Math.sin(a)*r,1.2+Math.random()*3,Math.cos(a)*r,.3+Math.random()*.4,.72);
      }
      if (samplesTaken >= missions[2].total) { missions[2].done = true; advanceMission(); break; }
      storeRun();
    }
  }
  // Optional contracts reuse the same interaction verbs as the campaign. They are evaluated after
  // the main mission so a single key press can finish a crystal or landmark and also advance the
  // selected commission without creating a second input path.
  if (campaignActive && !race.active && !drone.active && !paused) {
    const cc = activeContract(contractState), ct = cc?.targets?.[cc.progress];
    if (ct) {
      const distance = Math.hypot(phys.x - ct.x, phys.z - ct.z);
      const result = stepContract(contractState, {
        distance, speed: phys.speed, radius: ct.kind === 'landmark' ? 12 : 16,
        tap, collect: tap && ct.kind === 'sample', docked: !!(padHere && phys.speed < 1.4), storm: st.stormF > .42,
      });
      if (result.event) {
        contractState = result.state;
        const ev = result.event;
        if (ev.type === 'complete') {
          stats.boost = 1; grid.battery = Math.min(1, grid.battery + .20);
          UI.toast(tr(`委托完成 · +${ev.reward} PT`, `Contract complete · +${ev.reward} PT`), 2800);
          audio.cue('win');
        } else {
          stats.chain++; stats.boost = 1;
          if (cc.mode === 'storm') grid.battery = Math.min(1, grid.battery + .08);
          UI.toast(tr(`委托进度 ${ev.progress}/${ev.total}`, `Contract progress ${ev.progress}/${ev.total}`), 1400);
          audio.cue('checkpoint');
        }
        storeRun();
      }
    }
  }
  if(!race.active&&!drone.active&&launchArmed&&launch.phase==='idle'&&mAct()==='watch'&&dist(phys,base.watchPos)<19 && (tap || demoPin)){
    stormField.holdSky();stormField.amplitude=0;stormField.edge=stormField.trail=-320;
    env.dayT=.758;startCountdown();input.clear();
  }
  if(launchDeckOn){updateLaunch(dt);return;}
  updateRace(dt);


  if(!leakFixed)emitLeak(fx,dt,base.leakPoint);
  // welding sparks
  for (const sp of base.sparkPoints) {
    if (Math.random() < 0.016 * sp.rate * 60 * dt) {
      for (let i = 0; i < 22; i++) {
        fx.spark.emit(sp.x, sp.y, sp.z, (Math.random() - .5) * 9, -2 + Math.random() * 3, (Math.random() - .5) * 9, 0.55 + Math.random() * 0.5, 1.1);
      }
    }
  }
  // A mineral outcrop does not spin in place or hover a metre off the deck — that levitating loot-gem
  // animation was the most obviously "gamey" thing on the island, and it unseated every crystal from
  // the scree ring built around it. They stay put and breathe with light instead; the halo beam does
  // the long-range signalling.
  const cnight = Math.max(env.state.nightF, env.state.stormF * 0.6);
  // By day the glow has to stay under the sun, not over it: the sun highlight across the prisms is
  // what carries the stone, and #36d8bd above ~0.1 competes with it and flattens the cluster. So day
  // sits at 0.04 and dusk restores the light inside.
  // Night peak 1.19 → 0.92, and the number is the smaller half of the fix. The clip gate samples one
  // phase of this pulse, so a clean reading can just mean the sine was on its way down;
  // tools/emissive-ladder.mjs pins the material rung by rung at the vantage that reports red
  // (night / sample:4) and reads the shipped gate back off each rung. On the uniform emissive the
  // ladder said: 1.19 → clip 0.8 %, 131 blown cells, peak rgb (212,243,240) — white; 0.70 → clip 0 %,
  // 0 blown, (148,222,215) — mint. Gate green, and the frame was still wrong: a flat mint cutout. A
  // uniform emissive adds the same value to all 798 triangles, so no facet differed from any other and
  // the cluster had no summit, no flank, no body — dimming it to 0.70 only made a smaller flat cutout.
  // The facet gradient on M.crystal (props.js) is what fixes the picture, and once the facets differ
  // again the ceiling moves back up: the same ladder re-run on the patched material reads clip 0 % at
  // every rung from 0.64 through 1.48 — 0 blown cells at 1.19 and below, 3 at 1.48 — so 0.5 was never
  // the real limit, and neither was the old 1.05.
  // 0.92 is picked off the pinned rung frames, not off the gate — at 1.48 the summits bloom far enough
  // to smear into the ground ring, at 0.90 each prism still reads as its own stone.
  base.crystalMat.emissiveIntensity = 0.04 + cnight * 0.74 + Math.sin(elapsed * 1.9) * (0.02 + cnight * 0.12);
  // beacon blink + night lamps (the pad's flood shafts are driven below, with the exhaust shells)
  // `st` was hoisted to the top of update(); re-declaring it here is what froze the canvas.
  // An aviation beacon exists to be seen against darkness, so its drive belongs to the night: at a
  // flat 1.5–4.0 it was a hot pink blob on every mast in the day views, the single brightest
  // saturated object in the industry zone. Full blink after dusk, a faint confirmation by day.
  // The blink is shaped (0.5+0.5·sin) so the value never dips below its floor — the old ± form went
  // NEGATIVE at the trough (0.06+1.28 − 1.89 < 0) and the lamp drew as a black square in the sky (X3).
  const bnight = Math.max(st.nightF, st.stormF * 0.7);
  const blink = 0.5 + 0.5 * Math.sin(elapsed * 5);
  for (const b of base.beacons) b.material.emissiveIntensity = 0.06 + bnight * (0.22 + 1.55 * blink);
  const spots = rover.group.userData.spots;
  // 46 → 90 is not a brightness change — with the decay fix in rover.js the beam got *dimmer*. The
  // spots used to run at decay 1.05, which barely dims with distance, so a parked rover washed the
  // whole plaza: measured 16 m down the beam at the gate channel, 3.4 % of the frame sat at 224–255
  // with 100 % of it hueless, and the paving's seams, colour and texture were gone under a flat white
  // sheet. Widening the cone made it worse (3.8 %, more area lit), softening the penumbra did nothing
  // (3.2 %); only the falloff law moved it — at decay 1.05 this intensity blows 7.7 % of the channel
  // and empties the bottom two histogram buckets entirely, at decay 2 the same frame is 0.4 %.
  // The constants are the old ones times 90/46, so the night/storm mix ratio is untouched.
  // The 90 is now settled off the driving vantage in the night the player sees (nightF=1, storm
  // cleared, moon key i=1.7, sunAt:null — the old chase pair "0.8 % vs 1.0 %" was a pre-scale A/B
  // at unknown sky and is void). Chase cam off the game's own rig at spawn: clip 0.1 %, burn 0
  // (the blown pixels are the red tail lamps, hue-carrying). Worst case — eye 1.55 m, 3 m ahead
  // of the nose looking down the beam — reads clip 0.3–0.5 %, and tools/clip-attribution-probe.mjs
  // names 56/56 blown cells `light_gate_channel` at 12 m, none of them the beam. The falsification
  // that closes it: the same pose driven through spots 0 / 90 / 135 / 180 (2× the shipped value)
  // reads clip 0.3 / 0.4 / 0.3 / 0.4 — the blown band is invariant in this constant, so the beam
  // owns zero pure-white pixels with at least 2× margin — while bin1 moves 526 → 580 ‰ as the
  // spots go to zero, i.e. the beam is what lifts the near ground out of black and 90 is not
  // decoration. Frames opened and read: n75_drive_chase / n75_drive_road / n75_lad_0 / n75_lad_180.
  if (spots) for (const sp of spots) sp.intensity = st.nightF * 90 + st.stormF * 43;
  // the lens quads must follow the beam: at full emissive in clear daylight they bloom the whole deck
  rover.lampMat.emissiveIntensity = 0.18 + Math.max(st.nightF, st.stormF * 0.7) * 1.6;
  const night = Math.max(st.nightF, st.stormF * 0.6);
  // The assets' authored emissive strips are thin tubes; at full strength under the sun they
  // alias into bright scribbles. They read as painted trim by day and only become lamps after dusk.
  // 0.42 by day still tripped the bloom threshold on the cyan fittings — a vertical flare off every
  // deck lamp in the noon frames — so the daytime drive comes down to a glow that reads as lit
  // glass without feeding the bloom; the night term rises to keep the after-dark levels identical.
  // A material may ask for a lower daytime floor via userData.dimDay (the saturated cyan studs);
  // the night end stays at the same 1.92 either way — unless it declares a ceiling of its own.
  // The shared 1.92 was tuned against the thin authored tubes in the asset packs; a wide emitter
  // (the gate's leg channels) carries a far larger solid angle at the same drive and has to be
  // capped by area, not by taste. See props.js for the measurement behind `nightCap`.
  for (const m of base.heroLights) {
    const d = m.userData?.dimDay ?? 0.26;
    const e = m.userData?.nightCap ?? 1.92;
    m.emissiveIntensity = d + night * (e - d);
  }
  // pad discs: a flat read-able ring by day, an armed portal at night. The whole base is dimmer
  // until the rover re-links the districts, so progress is legible from anywhere on the map.
  const gp = 0.34 + 0.66 * (grid.online / GRID_COUNT);
  const padPulse = (0.12 + night * (1.05 + Math.sin(elapsed * 2.2) * 0.35)) * gp;
  for (const m of base.padGlow) m.emissiveIntensity = padPulse;
  // night light show on ship rings
  if (showOn > 0) {
    showOn -= dt;
    const fade=Math.min(1,(14-showOn)*1.5,Math.max(0,showOn));
    base.lightStrips.forEach((m,i)=>{
      const p=.5+.5*Math.cos(elapsed*1.72-i*.6);
      m.emissiveIntensity=gp*(2.5+fade*(p*p*3.2-1.2));
    });
    base.showBeams.rotation.y+=dt*.26;
    const beamA=(.26+.05*Math.cos(elapsed*1.16))*fade*st.nightF;
    base.showBeamMats.forEach((m, i) => {
      const u = m.uniforms;
      u.uLevel.value = beamA * (0.75 + 0.25 * Math.sin(elapsed * 1.7 + i * 1.4));
      u.uTime.value = elapsed;
      u.uCam.value.copy(camera.position);
      u.uFogDen.value = scene.fog ? scene.fog.density : 0;
    });
    if (showOn <= 0) {
      base.lightStrips.forEach(m => m.emissiveIntensity = 2.5 * gp);
      base.lightRings.forEach(r => r.visible = false);
      base.showBeamMats.forEach(m => { m.uniforms.uLevel.value = 0; });
    }
  }
  // E at ship at night = light show
  if (!race.active && !grid.target && inp.interact > 0 && st.nightF > 0.5 && Math.hypot(phys.x - ZONES.launch.pos[0], phys.z - ZONES.launch.pos[1]) < 42 && showOn <= 0 && launch.phase === 'idle' && !padHere) {
    if (!photo.on) { showOn = 14; UI.toast('✦ 星舰灯光秀开始'); audio.radio('good'); }
  }

  // teleport pad presence — the pads are the map's fast-travel skeleton
  padHere = base.teleports.find(tp => Math.hypot(phys.x - tp.x, phys.z - tp.z) < 3.9) || null;
  mail.update(!raceReturn && campaignActive && launch.phase==='done' && !launchDeckOn && !drone.active && !photo.on,phys,elapsed,tap,(id,all)=>{
    audio.cue(all?'win':'sync');
    const award=all?unlock(5):'';
    shell.letter(id,award);
  });
  updateGrid(dt, st);
  if(!raceReturn&&!drone.active&&!grid.dead)fieldService(dt);
  tap=false;
  pitPrompt=bays.step(dt,phys,campaignActive&&!raceReturn&&!drone.active&&!grid.dead&&!photo.on,i=>{
    const mark=stamp(i,unlock);
    stats.boost=1;stats.cooling=false;
    grid.battery=Math.min(1,grid.battery+.16);
    roverFilm=0;
    audio.cue('sync');
    announce(tr('补给完成　','Resupplied　')+(mark?.award||mark?.progress||''),3);
  });
  teleHint.classList.add('hidden');
  teleHint._fab.classList.toggle('hidden',photo.on||drone.active);
  camera.getWorldDirection(_viewDir);
  // Thunder first: it writes sky.uFlash / env.flash for this frame, so Environment.update() below
  // reads the same strike (its nightF/stormF come from the previous frame — they drift slowly).
  thunder?.update(dt, elapsed, camera, st);
  env.update(dt, rover.group.position, elapsed, renderer, _viewDir);
  // Round 9 night look: the colourimetric pass on the real frame asks for a deeper night — the
  // moon key, hemisphere, ambient and fill terms come down only as nightF rises (day and dusk keep
  // their exact R8 values), and the exposure term below lands the night frame in the 25–50 median
  // band. The tune.fogScale / fogColorMul / uGlowW weights are set in applyQuality().
  {
    const n = st.nightF;
    env.sun.intensity *= 1 - n * 0.45;
    env.hemi.intensity *= 1 - n * 0.40;
    env.amb.intensity *= 1 - n * 0.25;
    env.fillMagenta.intensity *= 1 - n * 0.15;
    env.fillCyan.intensity *= 1 - n * 0.15;
  }
  megacity?.update(dt, elapsed, camera, st);
  nightShow?.update(dt, elapsed, st);
  fireworks?.update(dt, elapsed, camera, st);
  neonLife?.update(dt, elapsed, camera, st);
  showBeams?.update(dt, elapsed, camera, st);
  neonWeather?.update(dt, elapsed, camera, st);
  skyHolo?.update(dt, elapsed, camera, st);
  wetGround?.update(dt, elapsed, camera, st);
  nightAudio?.update(dt, elapsed, st);
  const stormF = st.stormF;
  placeStormWall(stormWall, stormField, camera.position, dt, st.sunDir, STORM_TINT, STORM_GLOW, camera.position, env.fog);
  // The boundary haze rides the same wind the storm does — same vector, same gust envelope — so the
  // ring cannot be calm while the weather blowing across it is not. Its colour comes from `env.fog`,
  // which is where the storm's own tint already landed.
  rimVeil.advance(dt, {
    windX: stormField.wx, windZ: stormField.wz,
    shear: Math.min(1, stormField.gustEnv * 0.6 + stormF * 0.5),
    night: st.nightF, storm: stormF,
    camPos: camera.position, fog: env.fog, sunDir: st.sunDir,
  });
  // particles
  updateStorm(fx, dt, camera.position, stormField, surfaceAt);
  // Ambient smoke and steam now lean down the actual wind vector instead of a sine, so a plume
  // and a storm cannot disagree about which way the weather is blowing.
  const breezeX = stormField.wx * stormField.speed * 0.13, breezeZ = stormField.wz * stormField.speed * 0.13;
  fx.dust.update(dt, breezeX, breezeZ, aLvl * 0.4);
  fx.driftSmoke.update(dt, breezeX, breezeZ, aLvl * 0.5);
  fx.spark.update(dt, 0, 0, 0);
  fx.flame.update(dt, 0, 0, aLvl);
  // A pool that draws in its own metres has to be told what the camera's focal length is, and the
  // driving fov animates (55 cruise, `chase.fovAdd` up to +26 on the launch track), so it is a
  // per-frame float rather than a resize-time constant. CSS px here: the shader multiplies its own
  // result by `uPixelRatio` to reach the framebuffer, so feeding it device px would double-count.
  for (const k in fx) if (fx[k].phys) fx[k].mat.uniforms.uFocal.value = camera.projectionMatrix.elements[5] * (innerHeight / 2);
  fx.smoke.update(dt, breezeX * 6, breezeZ * 6, 0);
  fx.steam.update(dt, breezeX * 8, breezeZ * 8, 0);
  // Both deck pools ride the weather too, but a third of the smoke's coupling: the deluge steam is
  // rising under its own buoyancy and the sand is a ground current, so neither gets carried as far as
  // a puff that is already aloft.
  fx.deluge.update(dt, breezeX * 2, breezeZ * 2, 0);
  fx.sandblast.update(dt, breezeX * 2, breezeZ * 2, 0);

  feedback?.step(dt);

  // camera
  if(drone.active) drone.update(dt,inp);
  else if (!photo.on) {
    chase.reducedMotion=!prefs.motion;
    chase.inspectMix=THREE.MathUtils.damp(chase.inspectMix||0,chase.inspect?1:0,6,dt);
    const shift=race.dispatch;
    const pod=race.active&&race.patrol?.search&&race.gates[race.idx];
    const fixing=pod&&dist(phys,pod)<10&&phys.speed<3;
    chase.dockYaw=shift&&!shift.job?[2.44,1.8,-.53,1.31][shift.at]:null;
    if(fixing){
      const rel=Math.atan2(pod.x-phys.x,pod.z-phys.z)-pose.yaw;
      chase.dockYaw=pose.yaw+(Math.sin(rel)>0?-.68:.68);
    }
    chase.inspect=fixing?pod:null;
    const launching = launch.phase !== 'idle' && launch.phase !== 'done';
    // Standing at the pad for the light show has the same framing problem as the launch: the
    // chase cam looks at the rover and the 121 m stack leaves the top of the frame.
    const showFraming = !launching && showOn > 0;
    launchCamW = THREE.MathUtils.clamp(launchCamW + ((launching || showFraming) ? dt * 0.9 : -dt * 1.6), 0, 1);
    chase.aimW = launchCamW;
    chase.raise = 5 * launchCamW+chase.inspectMix*1.68;
    // Give the timing window a slow push-in, then gently release on sync.
    const syncing=prefs.motion && !$('sync').hidden && !raceReturn && !launchDeckOn;
    chase.linkFocus=THREE.MathUtils.damp(chase.linkFocus||0,syncing?1:0,syncing?.85:3.6,dt);
    chase.fovAdd = 14 * launchCamW - 5.4 * chase.linkFocus;
    if (showFraming) {
      // aim at the lit booster section: high enough that the stack reads as the subject,
      // low enough that the rover still sits at the bottom of the frame
      const sp = base.shipGroup.position;
      launchAim.set(sp.x, sp.y + 15, sp.z);
      chase.aim = launchAim;
      chase.aimW = 0.82 * launchCamW;
      launchAir.w = Math.max(0, launchAir.w - dt * 1.1);
    } else {
      chase.aim = null;
      // hold the station while its weight ramps out, or the camera crash-dives back to the rover
      launchAir.w = Math.max(0, launchAir.w - dt * 1.1);
    }
    chase.air = launchAir.w > 0.001 ? launchAir : null;
    // Chassis buffeting. A rover in a front is hammered by a gust envelope that repeats on no
    // period the eye can lock onto, so the shake rides the weather's own two incommensurate
    // sines (φ = 2.3T and 0.7T) instead of the frame timer — the noise `physics` just spent on
    // the body, handed straight to the camera. Bounded to 0.34: a frame that shakes harder than
    // a kerb strike stops reading as wind and starts reading as a broken rig.
    if (wind.gust > 0.02 && phys.grounded) {
      const buff = 0.20 * wind.gust * (0.45 + 0.30 * Math.sin(elapsed * 2.3) + 0.25 * Math.sin(elapsed * 0.7 + 1.9));
      phys.trauma = Math.min(0.34, Math.max(phys.trauma, buff));
    }
    chase.update(dt, { x: pose.x, y: pose.y, z: pose.z, yaw: pose.yaw, roll: pose.roll, lateral: phys.lateral, wheelAngle: phys.wheelAngle, groundY: phys.groundY, boost: stats.burst, impact: phys.impact, storm: stormF, drifting: phys.drifting }, phys.speed, phys.trauma);
    // The dust is a column a few hundred metres thick sitting on the surface, but `FogExp2` charges
    // for it at one rate no matter where the camera is. So the last beat of the launch — a spectator
    // on the pad looking up at a vehicle 8 km gone — came back as a flat field of sky colour, because
    // the model said 8 km of ground-density air was between them. Attenuate by how much column is
    // actually *under* the lens. Measured on the surface it changes nothing: AGL is ~0 and the factor
    // is 1. It has to run after `chase.update`, since the height that matters is the one the camera
    // ended the frame at, and `Environment` rewrites the density from scratch every frame anyway.
    if (launchCamW > 0.001 && scene.fog) {
      const agl = camera.position.y - surfaceAt(camera.position.x, camera.position.z);
      if (agl > 0) scene.fog.density *= Math.exp(-(agl * agl) / (DUST_SCALE_HEIGHT * DUST_SCALE_HEIGHT));
    }
  } else updatePhotoCam(dt);
  camera.updateMatrixWorld();
  displayFlight(dt);
  // Pad illumination follows the visible air mass: a beam is extinguished by the air it is crossing, so it
  // has to read the density the frame actually renders with, not the ground value. `beams.js` poses
  // the shafts off the pad's own flood lenses; the only number here is how much light is in them.
  // 0.165 is measured, not chosen by eye. Two framings, each a paused frame with only this level
  // varying, and the layer's light read as a delta against the same frame with the shafts hidden:
  //   a third (0.055) — +0.27/255 of whole-frame light looking at the stack from the plaza 99 m off
  //     the pad axis, peak pixel +31. The shafts are simply not there.
  //   shipped (0.165) — that same view touches 4.1 % of its pixels at a mean +16.5/255 and +0.71
  //     whole-frame; from the deck 22 m out it lifts the frame by 7.3/255 with the booster's own
  //     panel lines still readable through the nearest shaft. Neither clips.
  //   double (0.33) — the long view survives it (peak +102, clip 0), but from the deck the shafts
  //     merge into one blue-grey veil over the vehicle's lower third, brighter than the sky behind
  //     it. The ceiling is set by standing next to the pad, not by the view across the base.
  // The dust term is deliberately smaller than the clear-air one:
  // a beam does brighten as the air carries more to scatter, but the same air is also taking the
  // light back off, and the shader's own extinction grows with the fog the storm writes.
  if (beams) {
    BEAM_TINT.copy(BEAM_CLEAN).lerp(BEAM_DUST, Math.min(1, st.stormF * 1.4));
    beams.update(elapsed, camera, scene.fog, st.nightF * (0.165 + 0.10 * st.stormF), BEAM_TINT);
  }

  // Slender masts and lamp posts are not colliders, so the rig still parks behind them and the
  // whole frame turns into a black slab. Ghost anything sitting on the camera→rover line.
  {
    const cp = camera.position, dx = pose.x - cp.x, dz = pose.z - cp.z;
    const len2 = dx * dx + dz * dz;
    for (const oc of base.occluders) {
      let want = 1;
      if (len2 > 1) {
        const t = THREE.MathUtils.clamp(((oc.x - cp.x) * dx + (oc.z - cp.z) * dz) / len2, 0, 1);
        const d = Math.hypot(cp.x + dx * t - oc.x, cp.z + dz * t - oc.z);
        const camD = Math.hypot(oc.x - cp.x, oc.z - cp.z);
        if (t > 0.03 && t < 0.97 && camD < 26 && d < oc.r * 2.6) {
          want = THREE.MathUtils.smoothstep(d, oc.r * 0.5, oc.r * 2.6);
        }
      }
      oc.f += (want - oc.f) * Math.min(1, dt * 7);
      if (Math.abs(oc.f - (oc.shown ?? 2)) < 0.004) continue;
      oc.shown = oc.f;
      oc.inst.visible = oc.f > 0.03;
      for (const m of oc.mats) {
        m.transparent = oc.f < 0.995;
        m.opacity = oc.f;
        m.depthWrite = oc.f > 0.5;
      }
    }
  }

  // Shadow casters are budgeted against the lens, not the rover: the picture is what has to pay.
  if (shadowBudget) shadowBudget.update(camera.position);

  // audio — `windLoad` is the dynamic pressure the air is standing on the rover: (v/26)², with up to
  // +33 % when dust is actually on it. So a clean-sky `watch` (9 m/s) and the arriving `front` (23 m/s)
  // both roar above calm before a single mote arrives, which is the warning you hear with the radio
  // off. It used to be `wind speed × stormF` — structurally 0 while the sky is clear, i.e. the exact
  // opposite of this promise. The reading that caught it: wind01 0.346/0.885 with wg pinned at the
  // idle 0.012 (tools/logs/storm-audio-2026-09-29-005906.raw, row A5).
  const wPress = Math.min(1, stormField.speed / 26);
  audio.update(dt, (audioIn = {
    train:transit.voice,truck:phys.truck,drift:phys.drifting,boost:stats.burst,brake:inp.brake,race:race.active,surfaceType:surfaceType(phys.x,phys.z),impact:phys.impact,
    speed01: Math.min(1, phys.speed / 28), rpm: 0.3 + phys.enginePower * 0.7, power: phys.enginePower,
    stormF, windLoad: wPress * wPress * (0.75 + 0.25 * _wHere), windGust: wind.gust,
    // Two terms the audio driver never used to separate: the air's own pressure and the dust that
    // was standing on the rover. Kept as instrument fields so a probe can tell "wind rose" from
    // "dust arrived" instead of reading them as one number.
    wind01: wPress, dustHere: _wHere,
    nightF: st.nightF, camPos: camera.position,
    camFwd: camera.getWorldDirection(tmpV.set(0, 0, 1)), camUp: camera.up,
    roverPos: rover.group.position, leakActive: !leakFixed,
    // Every launch channel is gated on the flight actually running. `updateLaunch` returns early
    // outside it, so the numbers left in `launch` are whatever SECO's last frame happened to write,
    // and a drone that outlives the engine is not a quiet bug — it is the pad rumbling forever.
    launchIntensity: launch.phase === 'flight' ? launch.audioLevel : 0,
    launchThrust: launch.phase === 'flight' ? launch.audioThrust : 0,
    launchAlt: launch.phase === 'flight' ? launch.audioAlt : 0,
    launchProx: launch.audioProx,
    padPos: base.launchPadPos, blast: stormPlay.lance ? 1 : 0,
  }));

  // post uniforms
  const fu = post.final.uniforms;
  fu.uTime.value = elapsed;
  const sunWorld = tmpV.copy(st.sunDir).multiplyScalar(2000).add(camera.position);
  const camDir = camera.getWorldDirection(new THREE.Vector3());
  // `camDir.dot(sunDir) > 0.08` is an 85° cone, but a 60° camera only sees ~43° horizontally, so
  // the sun was routinely being projected far outside the frame. The march then clamped every tap
  // onto one edge pixel — see the guard in the FINAL shader — so gate on the screen position too.
  let sunOnFrame = false;
  if (camDir.dot(st.sunDir) > 0.08 && st.sunDir.y > -0.02) {
    const p = sunWorld.clone().project(camera);
    sunOnFrame = Math.abs(p.x) < 1.25 && Math.abs(p.y) < 1.25;
    if (sunOnFrame) fu.uSunUV.value.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5);
  }
  fu.uStorm.value = stormF;
  // Suspended dust is the *medium* god rays need — a clear sky has no volume to light up. The old
  // `(1 - stormF)` deleted the one thing a low sun through a storm should do, so storms lost their
  // shafts entirely and the frame went flat. They now fade to a third instead of to zero.
  fu.uGodRay.value = quality.godrays && sunOnFrame ? (1 - stormF * 0.66) * st.dayF * THREE.MathUtils.clamp(camDir.dot(st.sunDir) * 2.2, 0, 1) : 0;
  fu.uCA.value=0;
  fu.uNight.value=st.nightF;
  fu.uGrain.value=.008;
  fu.uVignette.value = 0.26 + stormF * 0.22;
  // Lens grit reads as the storm passing *over* you, and the film that survives is the deposition
  // the array and the paint are wearing — a clear sky after a peak should still be dirty.
  fu.uDirt.value = Math.min(1, stormF * 0.62 + roverFilm * 0.55);
  fu.uFlash.value = launch.flash;
  // m7 lightning glare: the same strike waveform Environment.update() read this frame, so the
  // lens streaks flash on the bolt instead of only the sky dome.
  fu.uLightning.value = env.flash || 0;
  // m7 toe floor: a small lift (1.15) keeps the hub plaza out of dead black without flattening the
  // night (dark% is already 0 at uToeW 1.0; m7's knee sits at 1.0 and 2.0 adds +0.54 median).
  fu.uToeW.value = 1.75;
  // R11 night-grade tuners: uWarmW scales the night white balance and uToneWN the night-only cool
  // shadow split (both gated by the night channels in the shader, so day and dusk are untouched).
  fu.uWarmW.value = 1.45;
  fu.uTopW.value = 0.75;
  fu.uToneWN.value = 0.10;
  // at night a full-strength bloom turns every lamp into a disc that lifts the whole
  // sky and erases the stars, so the night frames get a tighter bloom budget
  post.bloom.strength = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel || 0) * 0.5) * (1 - st.nightF * 0.50);
  // Bloom threshold is read against raw linear radiance, so the gate has to sit above the brightest
  // thing the sun lights — and that thing measured 3.39 (the `sun=` column of the map-wide clip
  // sweep, tools/logs/clip-sweep-2026-09-27*.log), not the ~3.0 the previous comment assumed. With the
  // gate at 2.9 every sunlit cream fitting fed the mip chain: at the motor pad the frame read 5.9 %
  // blown and 18.3 % in the 192-223 band just under it, and with the pass switched off entirely the
  // same pose scored 2.4 % / 9.8 %. The veil, not the hole, is what the eye called "washed out", so
  // the day gate now clears the whole sunlit band and leaves bloom to what genuinely exceeds it:
  // the plume, the lamp cores, the sun itself.
  post.bloom.threshold = THREE.MathUtils.lerp(6.0, 0.45, st.nightF) * (1 - stormF * 0.45);
  // The spread has to follow the same clock. At 0.62 a mip pyramid wide enough to soften a night lamp
  // smears a day specular across a third of the frame, and the two knobs are not interchangeable:
  // measured at one pinned pose, threshold alone took 5.9 % -> 5.5 %, threshold + radius 0.30 took it
  // to 4.5 %, and all three gates together landed on 2.5 % — which is the bloom-off number (2.4 %).
  // Night keeps its 0.62; that softening is what the lamp rework bought.
  post.bloom.radius = THREE.MathUtils.lerp(0.28, 0.62, st.nightF);
  // Daylight frames were crushing to 43% near-black silhouette; night was already balanced
  // at 0.97 by the lamp pass, so the lift tracks the sun rather than the whole clock.
  // The storm's own lift is small and deliberate: the key is down 68%, so the exposure opens up
  // for the midtones, but the wall and the sun aureole are already near clipping and a wide
  // exposure there reintroduces the flat orange field the layering was meant to replace.
  // The night term used to be −0.20, i.e. the grade got *darker* exactly when the scene's whole
  // dynamic range had moved into the shadows. Measured 2026-09-24 at four night vantages: 40.6 % and
  // 50.7 % of the plaza and street frames sat in the bottom histogram bin, and the lamp band of the
  // `cast` ruler came back null at three of the four — there was nothing bright enough in frame to
  // be the reason for the restraint. The lamps are already held by the bloom gate above, which is
  // night-aware on its own, so the exposure now gives back most of that dip.
  // The cut is on the DAY end only, and the two followers are subtracted separately rather than
  // folded into one constant so the dusk and night grades keep the exact numbers the lamp rework
  // tuned them to: at dayF 0 the expression is byte-for-byte the old one, and only a sun that is
  // actually up pays for it. Why the day end had to come down at all: with both bloom gates already
  // fixed, the sunlit band still sat over the tone curve's white point — measured clip 2.4 % at the
  // motor pad and 0.7 % on the open dunes, of which the ground half was 0.51 % and 0.00 %. At 0.88
  // those become 1.7 % and 0.3 %, and the 192-223 band under the blow point halves (9.8 % -> 7.7 %).
  // Round 11 night tuning (docs/GDD/ROUND11.md; m14 TUNING-R11 option A softened by the m1/m2/m7
  // combined rolloffs and re-tuned on the integrated tree): the night exposure factor drops from
  // R10's 0.44x to 0.37x (uExposure 0.841; written here as 1 - nightF*0.63). Day and the sunlit
  // dusk end keep the R8 expression exactly (nightF = 0 there). The storm median is restored by
  // environment v5's stormLift 2.85 (clamp relaxed 2 -> 3), not by a brighter night.
  renderer.toneMappingExposure = (1.03 + st.nightF * .08 - st.dayF * .04) * (1 - st.nightF * .63);

  // HUD
  UI.setSpeed(phys.speed * 3.6);
  if (Math.floor(elapsed * 4) !== Math.floor((elapsed - dt) * 4)) {
    UI.setTop(st.clock, weatherLabel(st, stormField.outlook(phys), Math.round(filmGauge() * 100), t),
      // A tier name that no longer describes what is on screen is a lie in the corner of the HUD,
      // so the auto-degrade says so where the player chose the tier.
      quality.label + (degradeLevel ? ' · 已降档' : ''), Math.round(fpsAvg));
    // The gauge is the base's own bill for the last front: the dirtiest array out of the six. While
    // the lance is on a target the bar narrows to *that* array and names it, because a gauge pinned
    // at the fleet maximum reports nothing at the one moment it is being watched.
    const aim = stormPlay.aim;
    UI.setFilm({
      value: aim ? aim.film : filmGauge(),
      self: roverFilm,
      worst: filmGauge(),
      lancing: stormPlay.lance,
      warn: filmGauge() >= FILM.WARN,
      tag: aim ? `${t('阵列积尘')} · ${t(aim.name)}` : t('阵列积尘'),
    });
    UI.setNav(nav);
  }
}

// ───────────────────────── loop & degrade ─────────────────────────
let fpsSamples = [], fpsAvg = 60, lastTs = performance.now(), degradeChecked = 0, updateFaults = 0;
function tick() {
  if(cinematic) return;
  if(paused||teleOpen) {lastTs=performance.now();return;}
  if(started&&photo.on){
    const now=performance.now();updatePhotoCam(Math.min(.05,(now-lastTs)/1000));lastTs=now;
    guidance.layer.visible=false;post.composer.render();return;
  }
  const now = performance.now();
  const wall = Math.max(1e-4,(now-lastTs)/1000);
  const dt = Math.min(launchDeckOn ? .25 : .05,wall);
  lastTs = now;
  fpsSamples.push(wall);
  if (fpsSamples.length > 60) fpsSamples.shift();
  fpsAvg = fpsSamples.length / fpsSamples.reduce((a, b) => a + b, 0);
  // A thrown HUD line used to escape from here and skip the render call at the bottom of tick,
  // which froze a perfectly drivable game. The frame is still reported, just never fatal.
  //
  // `simHold` is the audit's clock, not a throttle. Between two chunks the harness needs seconds to
  // think, and every one of those seconds the page spent in `update()` advanced `elapsed` — which is
  // the day cycle, the storm follower, and therefore the wind phase and the dust-under-the-tyres
  // grip the physics reads. Measured 2026-09-26 with the rover's own pose snapshotted and restored
  // across the seam: two reps of one build still disagreed — 1453 m / 5 rescues / 5-of-7 zones
  // against 1653 m / 0 rescues / 6-of-7 (tools/logs/tour-300-seamfix2-{a,b}.log). The hull was held
  // still and the *world* kept moving under it, so the ruler could not repeat its own reading, and a
  // ruler that cannot repeat cannot sign off "zero wedges". Rendering is not held: the composer still
  // runs every frame, which is what the frame-anatomy ruler measures. The tour's own `realFps` was
  // never the fps line — a chunked tour starves rAF during the drive and samples wall clock between
  // chunks; fps is judged by the frame ruler on a quiet box, so holding the sim costs nothing that
  // was being trusted here.
  if (started && !paused && !simHold()) {
    try {
      update(dt);
    }
    catch (e) { if (updateFaults++ === 0) console.error('UPDATE_FAIL', e); }
  } else { elapsed += 0; }
  // auto-degrade after 8s of low fps
  if (started && !paused && now - degradeChecked > 8000) {
    degradeChecked = now;
    if (fpsAvg < 30 && degradeLevel < 2) {
      degradeLevel++;
      if (degradeLevel === 1) {
        renderCap = 0.72;
        renderer.setPixelRatio(solvePixelRatio());
        Object.values(fx).forEach(p => p.setPixelRatio(renderer.getPixelRatio()));
        neonWeather?.setPixelRatio(renderer.getPixelRatio());
        skyHolo?.setPixelRatio(renderer.getPixelRatio());
        neonLife?.setQuality?.('low');
        showBeams?.setPixelRatio?.(renderer.getPixelRatio());
        fireworks?.setPixelRatio?.(renderer.getPixelRatio());
        wetGround?.setPixelRatio?.(renderer.getPixelRatio());
        thunder?.setPixelRatio?.(renderer.getPixelRatio());
        post.setSize(innerWidth, innerHeight);
        UI.toast('⚠ 检测到帧率偏低 — 已自动降采样');
      } else {
        if (post.ssao) post.ssao.enabled = false;
        post.bloom.strength *= 0.7;
        UI.toast('⚠ 已自动关闭部分特效以保证流畅');
      }
    }
  }
  if (started && post) post.composer.render();
}

addEventListener('resize', () => {
  if(!quality) return;
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(solvePixelRatio());
  renderer.setSize(innerWidth, innerHeight);
  post?.setSize(innerWidth, innerHeight);
  Object.values(fx).forEach(p => p.setPixelRatio(renderer.getPixelRatio()));
  neonWeather?.setPixelRatio(renderer.getPixelRatio()); neonWeather?.resize?.(innerWidth, innerHeight);
  neonLife?.setPixelRatio(renderer.getPixelRatio()); neonLife?.resize?.(innerWidth, innerHeight);
  skyHolo?.setPixelRatio(renderer.getPixelRatio()); skyHolo?.resize?.(innerWidth, innerHeight);
  showBeams?.setPixelRatio?.(renderer.getPixelRatio()); showBeams?.resize?.(innerWidth, innerHeight);
  fireworks?.setPixelRatio?.(renderer.getPixelRatio()); fireworks?.resize?.(innerWidth, innerHeight);
  wetGround?.setPixelRatio?.(renderer.getPixelRatio()); wetGround?.resize?.(innerWidth, innerHeight);
  thunder?.setPixelRatio?.(renderer.getPixelRatio()); thunder?.resize?.(innerWidth, innerHeight);
});

function selectTier(k){
  qKey=k;
  if(!post) return;
  quality=QUALITIES[k];renderCap=1;degradeLevel=0;degradeChecked=performance.now();
  renderer.setPixelRatio(solvePixelRatio());
  post.setSize(innerWidth,innerHeight);if(post.ssao)post.ssao.enabled=quality.ssao;
  env.q=quality;
  const sh=env.sun.shadow;
  if(sh.mapSize.x!==quality.shadow){sh.mapSize.setScalar(quality.shadow);sh.map?.dispose();sh.map=null;}
  shadowBudget?.retune?.({big:quality.shadowBig,tall:quality.shadowTall,near:quality.shadowNear,far:quality.shadowNear+10});
  Object.values(fx).forEach(p=>p.setPixelRatio(renderer.getPixelRatio()));
  neonWeather?.setQuality(k); neonWeather?.setPixelRatio(renderer.getPixelRatio());
  neonLife?.setQuality?.(k); neonLife?.setPixelRatio(renderer.getPixelRatio());
  skyHolo?.setQuality?.(k); skyHolo?.setPixelRatio(renderer.getPixelRatio());
  showBeams?.setPixelRatio?.(renderer.getPixelRatio());
  fireworks?.setPixelRatio?.(renderer.getPixelRatio());
  wetGround?.setPixelRatio?.(renderer.getPixelRatio());
  thunder?.setPixelRatio?.(renderer.getPixelRatio());
}
function failBoot(e){
  console.error('BOOT_FAIL',e);
  $('loader').classList.remove('hidden');$('menu').classList.add('hidden');
  $('load-text').textContent=tr('启动失败，请重试。','Unable to start. Try again.');
  $('reload').hidden=false;
}
$('reload').onclick=()=>location.reload();
const startGame=async mode=>{
  if(started){
    if(typeof mode==='number') beginTrial(mode);
    return;
  }
  $('menu').classList.add('hidden');
  $('loader').classList.remove('hidden');
  setBar(94,'正在同步光照…');
  const sound=audio.init().catch(()=>{});
  await raf();
  applyQuality();
  audio.setMix?.(prefs.music,prefs.effects);
  try{if(localStorage.getItem('rsb_muted')==='1') audio.setMuted(true);}catch{}
  teleHint._mute._draw();
  if(typeof mode==='number')beginTrial(mode);
  else if(mode==='flight'){previewFlight=true;startCountdown();}
  else restoreRun(mode==='new'?null:loadGame());
  renderMissions();
  update(.001);
  post.composer.render();
  setBar(100,'等待出发…');
  await Promise.race([sound,new Promise(r=>setTimeout(r,1500))]);
  await raf();
  $('loader').classList.add('hidden');$('hud').classList.remove('hidden');
  document.body.classList.add('live');
  started=true; startedAt=lastTs=degradeChecked=performance.now();fpsSamples=[];
  if(!launchDeckOn)audio.radio('beep');
};
function start(mode){startGame(mode).catch(failBoot);}
function pauseGame(){if(started&&!paused&&!teleOpen&&!photo.on)shell.pause();}
audio.setMix?.(prefs.music,prefs.effects);
shell=installShell({isFlight:()=>launchDeckOn,onEquip:(i,truck)=>selectVehicle(truck,i),audio,start,pause:freeze,resume,quit:returnHome,quality:()=>qKey,onQuality:selectTier,
  retry:{active:()=>!!raceReturn,run:()=>beginTrial(race.course)},leave:leaveTrial,stats:missionSummary,
  canRace:()=>!raceReturn && !launchDeckOn && !drone?.active && !photo.on && !grid.dead,
  contracts: contractBoard,
  tow(){stats.tows++;teleportTo(base.teleports[0],{atPad:true});grid.battery=Math.max(.42,grid.battery);grid.dead=false;resume();}});
$('start-btn').onclick=()=>start('play');
$('pause-btn').onclick=pauseGame;
addEventListener('pagehide',storeRun);
addEventListener('blur',()=>{if(!lab())pauseGame();});
addEventListener('keydown',e=>{
  if(!started||e.repeat||shell.page||paused) return;
  const k=e.code;
  if(teleOpen){
    if(k==='Tab'){e.preventDefault();mapOuter=!mapOuter;openTeleport();}
    if(/^Digit[1-7]$/.test(k)){
      const index=+k.slice(-1)-1;
      if(mapOuter)targetSite(index);else targetPad(base.teleports[index]);
    }
    if(['Escape','KeyG','KeyM'].includes(k))closeTeleport();
    return;
  }
  if(photo.on){
    if(k==='KeyC')shoot();
    if(k==='KeyH')document.body.classList.toggle('photo-clean');
    if(k==='KeyP'||k==='Escape'){togglePhoto(false);chase.reset=true;input.clear();}
    return;
  }
  if(k==='Escape'){pauseGame();return;}
  if(launchDeckOn){
    const f=launch.flight;
    if(k==='KeyH')document.body.classList.toggle('clean-flight');
    if(k==='KeyL')f.realtime=!f.realtime;
    if(k==='ArrowRight'||k==='ArrowLeft'){f.jump(k==='ArrowRight'?1:-1);e.preventDefault();}
    return;
  }
  if(race.active){
    if(k==='KeyE'&&race.patrol)ping(race,phys,audio);
    else if(k==='KeyR')beginTrial(race.course);
    else if(race.dispatch&&!race.dispatch.job){
      if(/^(Digit|Numpad)[123]$/.test(k))acceptOrder(+k.slice(-1)-1);
      else if(k==='KeyE')acceptOrder(0);
    }
    return;
  }
  if(k==='KeyV' && drone.mesh){
    if(drone.active){drone.deactivate();chase.reset=true;input.clear();}
    else drone.activate(new THREE.Vector3(phys.x,phys.y+4,phys.z));
    document.body.classList.toggle('survey',drone.active);
  }
  if(drone.active){if(k==='KeyC')shoot();return;}
  if(k==='KeyE')tap=true;
  if(k==='KeyG'||k==='KeyM')openTeleport();
  if(k==='KeyP'){togglePhoto(true);input.clear();}
  if(k==='KeyT'){env.toggleWeather();announce(env.weather==='storm'?tr('风暴预警','Storm watch'):tr('天空转晴','Clearing'));}
  if(k==='KeyN'){env.dayT=env.state.nightF>.3?.34:.02;}
  if(k==='KeyR'&&!grid.dead){freeze();shell.open('races','pause');}
});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();storeRun();failBoot(new Error('WebGL lost'));});
boot().catch(failBoot);
renderer.setAnimationLoop(tick);

let qaDrive = null;
// True only while the audit's chunk loop is *inside* its synchronous drive. `qaDrive` alone means a
// chunk is paused for the harness to think, which is the window `tick()` must not spend (`simHold`).
let qaDriving = false;
// The page's own clock stands still while the autopilot audit is between chunks.
function simHold() { return !!qaDrive && !qaDriving; }
let qaTrace = [];
// Every place the game ever asks a player to steer, with the exact radius the game itself uses to
// decide "you have arrived" (the pad trigger, the link radius, the sample pickup, the repair range,
// the deck's countdown ring). Both connectivity instruments read this one list, so the driving audit
// and the geometry scan cannot quietly disagree about what "reachable" means.
function interactivePoints() {
  const at = (kind, x, z, r, label) => ({ kind, name: `${kind}:${label}`, x, z, r });
  return [
    ...base.teleports.map(p => at('pad', p.x, p.z, 3.9, p.key)),
    ...(base.gridRigs || []).map(r0 => at('tap', r0.x, r0.z, LINK_RADIUS, r0.key)),
    ...liveSamples().map((s0, i) => at('sample', s0.x, s0.z, 4.2, s0.id ?? i)),
    at('leak', base.leakPoint.x, base.leakPoint.z, 12, 'tanks'),
    at('watch', base.watchPos.x, base.watchPos.z, 26, 'deck'),
  ];
}

// QA / dev instrumentation (`window.__RSB`) lives in src/core/dev-api.js. Const / function /
// import bindings are passed directly; the `let` bindings are passed as accessors so every probe
// reads the live module binding (and the probes that write one update the binding main.js reads).
if(import.meta.env?.MODE!=='production') window.__RSB = createDevApi({
  FILM, GRID_COUNT, MOUTH, PIN_NET, RIDE, SAND, STALL_T, STALL_V, START, STREETS, THREE, ZONES,
  activeContract, advanceMission, audio, beginTrial, camera, dock, dressSample, exposure,
  filmGauge, gapFrom, grid, input, interactivePoints, launch, launchWindowHold, leaveScreening,
  leaveTrial, missions, nav, nearSolids, objectiveTarget, openTeleport, photo, platformAt, race,
  radiusFor, renderer, rescue, scene, selectVehicle, siteName, startCountdown, startRescue,
  stormBeat, stormPlay, surfaceAt, surfaceSlope, t, tmpV, togglePhoto, tr, update, updateLaunch,
  updateStorm, warpTo, wedgedFaces,
  get activeMission() { return activeMission; },
  get atSite() { return atSite; },
  get audioIn() { return audioIn; },
  get base() { return base; },
  get beams() { return beams; },
  get campaignTime() { return campaignTime; },
  get chart() { return chart; },
  get chase() { return chase; },
  get cinematic() { return cinematic; }, set cinematic(v) { cinematic = v; },
  get contractState() { return contractState; },
  get demoPin() { return demoPin; },
  get elapsed() { return elapsed; }, set elapsed(v) { elapsed = v; },
  get env() { return env; },
  get fieldPin() { return fieldPin; },
  get fpsAvg() { return fpsAvg; },
  get fx() { return fx; },
  get geometryReport() { return geometryReport; },
  get guidance() { return guidance; },
  get lastWind() { return lastWind; },
  get launchArmed() { return launchArmed; },
  get launchDeckOn() { return launchDeckOn; },
  get leakFixed() { return leakFixed; },
  get mail() { return mail; },
  get megacity() { return megacity; },
  get neonLife() { return neonLife; },
  get neonWeather() { return neonWeather; },
  get nightAudio() { return nightAudio; },
  get nightShow() { return nightShow; },
  get skyHolo() { return skyHolo; },
  get showBeams() { return showBeams; },
  get fireworks() { return fireworks; },
  get thunder() { return thunder; },
  get wetGround() { return wetGround; },
  get outside() { return outside; },
  get paused() { return paused; },
  get phys() { return phys; },
  get post() { return post; },
  get qKey() { return qKey; },
  get qaDrive() { return qaDrive; }, set qaDrive(v) { qaDrive = v; },
  get qaDriving() { return qaDriving; }, set qaDriving(v) { qaDriving = v; },
  get qaFly() { return qaFly; }, set qaFly(v) { qaFly = v; },
  get qaTrace() { return qaTrace; }, set qaTrace(v) { qaTrace = v; },
  get rover() { return rover; },
  get roverFilm() { return roverFilm; }, set roverFilm(v) { roverFilm = v; },
  get samplesTaken() { return samplesTaken; }, set samplesTaken(v) { samplesTaken = v; },
  get shadowBudget() { return shadowBudget; },
  get showOn() { return showOn; }, set showOn(v) { showOn = v; },
  get siteTime() { return siteTime; },
  get started() { return started; },
  get startedAt() { return startedAt; },
  get stats() { return stats; },
  get stormField() { return stormField; },
  get stormWall() { return stormWall; },
  get teleOpen() { return teleOpen; },
  get tuneClock() { return tuneClock; },
  get updateFaults() { return updateFaults; },
});

// The language control lives outside the scene, so it is reachable on the menu, before the world
// finishes building, and after a boot failure. Everything it changes is re-rendered rather than
// reloaded — the base took sixteen seconds to build and none of it is language-dependent.
mountLangButton();
onChange(() => {
  renderMissions();
  UI.relabel();
  // The teleport panel and the two floating buttons are built once, so a language change has to
  // rewrite them where they stand — and repaint the map canvas, whose labels are drawn, not DOM.
  const q = s => document.querySelector(s);
  if (q('.tp-title')) q('.tp-title').textContent = t('✦ 传送网络 · TELEPORT NETWORK');
  if (q('.tp-tip')) q('.tp-tip').textContent = t('数字键 1-7 直接跃迁 · 按 G 在光台上就地开启 · M 全区地图');
  const fab = q('#tele-fab'); if (fab) fab.textContent = t('✦ 传送 · MAP');
  teleHint?._mute?._draw();
  chart?.invalidate();
  if (teleOpen) { closeTeleport(); openTeleport(); }
});

if(import.meta.env?.MODE!=='production'){
  const qp = new URLSearchParams(location.search);
  if (qp.get('auto')) {
    const tryStart = () => {
      if (document.getElementById('menu').classList.contains('hidden')) { setTimeout(tryStart, 120); return; }
      qKey = QUALITIES[qp.get('auto')] ? qp.get('auto') : autoDetect();
      $('start-btn').onclick();
      const demo = qp.get('demo');
      setTimeout(() => {
        // park the rover on the viewing deck, on the side away from the pad, so the shot reads
        // rover → deck → tower → stack instead of a vehicle hidden behind a concrete lip
        const [dwx, dwz] = ZONES.watch.pos;
        // Pin the sky as well as the schedule. The cycle is 300 s, so a page left open four minutes
        // before the capture is lit by a sun 23 deg away from one opened a minute ago, and two frames
        // of the same MET stop being two views of the same effect — that is how a correct deck cloud
        // was nearly filed as a missing one. 0.76 is the band the launch gate now guarantees (dusk,
        // nightF 0.736, key down to moonlight), which is where the cloud reads as a mass.
        if (demo === 'launch') { window.__RSB.skipMissions(); window.__RSB.clearSky(); window.__RSB.setDay(0.76); warpTo(dwx + 6, dwz - 4, true); }
        // the weather demos have to be standing in their zone or the local storm/night
        // terms never show up in a frame — and the storm one has to face the wreck,
        // otherwise the shot is empty haze with a hull filling the lens from behind
        if (demo === 'storm') { warpTo(base.wreckPos.x + 62, base.wreckPos.z, [base.wreckPos.x, base.wreckPos.z]); window.__RSB.startStorm(); }
        if (demo === 'night') { warpTo(ZONES.night.pos[0] - 12, ZONES.night.pos[1] + 10, [ZONES.night.pos[0], ZONES.night.pos[1]]); window.__RSB.startNight(); }
        if (demo === 'warp') warpTo(dwx + 6, dwz - 4, true);
      }, 3000);
    };
    setTimeout(tryStart, 400);
  }
}
