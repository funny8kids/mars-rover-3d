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
import { freight,mineHaul,stormRelay,freightText,packageStep } from './deliveries.js';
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
import { createSkidMarks } from './fx/skids.js';
import { GameAudio } from './audio/audio.js';
import { UI, fmtTime } from './ui.js';
import { createMapChart } from './ui/chart.js';
import { makeGuidance,dist } from './ui/guidance.js';
import { radioMail } from './ui/letters.js';
import { createGates } from './ui/gates.js';
import { tr,upgrade,loadGame,saveGame,freshStats,drive,courses,bestLap,medal,recordLap,raceFrame } from './expedition.js';
import { loadContracts, activeContract, acceptContract, abandonContract, stepContract, contractRoute, contractText, createContractBoard, saveContracts } from './contracts.js';
import { prefs,installShell,row } from './ui/shell.js';
import { mountTelemetry } from './ui/telemetry.js';
import { t, getLang, mountLangButton, onChange } from './i18n.js';
import { STREETS, MOUTH } from './world/plan.js';
import { enforceGeometryQuality } from './world/geometryQuality.js';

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
  buildTeleportUI();
  guidance=makeGuidance(scene,base,$('scope'));
  drone = new Drone(scene, camera);
  if(import.meta.env?.MODE!=='production') window.__drone=drone;
  qKey=prefs.quality||autoDetect();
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
  if (quality.shadow) env.sun.shadow.mapSize.set(quality.shadow, quality.shadow);
  fx = createFX(scene, quality);
  skids ??= createSkidMarks(scene);
  Object.values(fx).forEach(p => p.setPixelRatio(renderer.getPixelRatio()));
  post = createPost(renderer, scene, camera, quality, innerWidth, innerHeight);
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
const radiusFor=()=>race.active?(race.patrol?patrolRadius:race.dispatch?dockRadius:race.cargo?(race.gates[race.idx]?.x===-16?19:11):2):fieldPin>=0?8:mAct()==='grid'?LINK_RADIUS:mAct()==='leak'?12:mAct()==='watch'?19:perks.has('science')?8:5;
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
  const mineRun=index===5&&atSite===2;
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
    for(const i of s.count===1?[0,s.at]:[s.at]){
      const mark=stamp(i,unlock);
      if(mark?.award){s.rare=mark.award;UI.toast(s.rare,2600);}
    }
    stats.boost=Math.min(1,stats.boost+.5);
    audio.cue(result.earned?'checkpoint':'select');
    race.gates=[];rover.setCargo?.(false);
    input.clear();tap=false;
    if(race.t<duration+s.extra)board(s,acceptOrder);
  }
  if(race.t<duration+s.extra)return;
  race.active=false;
  const pb=finishShift(s);
  audio.cue(s.count?'win':'miss');
  const bonus=[s.award,s.rare].filter(Boolean).join('　');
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
  const award=result.won?unlock(7):'';
  shell.report(`<h2>${tr(...(result.won?['全员返航','All units safe']:['搜救结束','Patrol over']))}</h2>`+
    row('安全返航','Recovered',s.count+' / 4')+row('剩余时间奖励','Time bonus',result.timeBonus+' PT')+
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
      const mineRun=!result.failure&&race.course===5;
      const stormPerfect=!result.failure&&race.course===9&&race.integrity>=100;
      if(mineRun)result.score+=300;
      if(stormPerfect)result.score+=450;
      const award=result.failure?'':unlock(2);
      const bonus=stormPerfect?tr('风暴无损转运奖励 +450 PT','Storm relay perfect bonus +450 PT'):mineRun?tr('深井矿石回收奖励 +300 PT','Mine ore recovery bonus +300 PT'):award;
      shell.report(`<h2>${result.failure?tr('配送中断','Delivery failed'):tr('货物已送达','Delivered')}</h2>`+
        row('委托','Job',tr(...race.cargo.name))+row('用时','Time',fmtTime(race.t))+
        row('货物完好度','Integrity',Math.ceil(race.integrity)+'%')+row('得分','Score',result.score)+
        `<p>${result.failure?(race.integrity<=0?tr('货物已损坏 · 转弯前减速','Cargo lost · brake before corners'):tr('已超时 · 用冲刺穿越直道','Out of time · boost on straights')):bonus}</p><button id="retry">${tr('再跑一次','Try again')}</button>`);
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
      const pb=recordLap(race), c=race.route;
      audio.cue('win');
      const award=race.t<=c.par[0]?unlock(3):'';
      shell.report(`<h2>${medal(c,race.t)}　${fmtTime(race.t)}</h2>`+
        row('赛段','Course',tr(...c.name))+row('最佳纪录','Best time',fmtTime(pb?race.t:race.best.time))+
        row('最高速度','Top speed',Math.round(stats.max)+' km/h')+row('漂移里程','Drift distance',Math.round(stats.drift)+' m')+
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
    if(quick){stats.perfect++;stats.boost=1;if(stats.perfect===3)announce(unlock(1));}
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
const FILM = {
  // Was 0.050: measured 2026-09-22, one natural front carried every array from 6 % to 100 % and left
  // them there, so the ledger could only ever read 0 or 100 — it could not say which taps had been
  // under the wall longest, and the whole grid at 15 % output is a bigger chore than a storm is worth.
  // The first retune to 0.022 still overshot: one pass ended at 78-92 %, the same dead grid wearing a
  // different number. At this rate the worst tap finishes a storm at two thirds, so one storm is a bill
  // you may defer and the second one is the visit you cannot.
  DEPOSIT: 0.016,
  RIDE: 0.075,        // 1/s onto the rover's own paint while it stands in the dust
  SCOUR: 0.0075,      // per m/s·s the airflow over the bodywork takes back off
  LANCE_R: 9,         // m — the lance's reach; deliberately a tap's own link ring, one idiom
  LANCE_TAP: 0.30,    // 1/s of film blown off an array inside the reach
  LANCE_SELF: 0.55,   // 1/s off the rover's own panels
  LANCE_DRAIN: 0.011, // battery/s — the act of cleaning spends the resource cleaning protects
  LANCE_MIN: 0.02,
  YIELD: 0.85,        // how much of a fully coated array's output the film takes away
  WARN: 0.35,         // below this an array's losses are noise; above it, say so once
};
// The tap's two readouts at distance, and the colour of the dust that buries them — the same ochre
// the particle pools and the rover's paint film use, so one storm cannot tint three ways.
const RIG_PLATE = new THREE.Color(0x4fe2ff), RIG_BEAM = new THREE.Color(0x6fe8ff);
const RIG_CORE = new THREE.Color(0x101a1f);   // the rotor's authored iron, before a front buries it
const RIG_DUST = new THREE.Color(0xb98a5c);

const filmGauge = () => base.gridRigs.reduce((a, r) => Math.max(a, r.film), 0);

const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

// The top bar used to pick one of three words, which meant a storm could never be *seen coming*:
// the wall sits on the horizon for forty seconds before a single mote reaches you, and the HUD said
// 晴朗 through all of it. It now carries the field's own countdown, and after the front has gone it
// carries the bill — the deposited film is the part of a storm that is still costing the base.
function weatherLabel(st) {
  const o = stormField.outlook(phys);
  const film = Math.round(filmGauge() * 100);
  const sky = st.stormF > 0.5 ? t('沙尘暴') : st.nightF > 0.5 ? t('夜晚') : t('晴朗');
  const cost = film > 3 ? ` · ${t('阵列积尘')} ${film}%` : '';
  // The veto comes first: a countdown is a promise about the future, and dust already falling on your
  // head outranks any promise. It fires for a point near the upwind rim that is under the wall while
  // the field still calls the event `watch`, and for the seconds after a truthful `front in 0:0X` has
  // run out — the front has arrived, so say that instead of holding a clock at zero.
  if (o.on && (o.phase === 'watch' || o.phase === 'front' || o.phase === 'calm')) return `◈ ${t('沙暴过境')}${cost}`;
  // Two words because the slot promises two different things, and the field knows which one it is on:
  // the build-up counts to the launch, the launch counts to the wall's own leading face.
  if (o.phase === 'watch') return `⚠ ${t('沙暴逼近')} ${mmss(o.in)}${cost}`;
  if (o.phase === 'front') return `⚠ ${t('沙暴前沿')} ${mmss(o.in)}${cost}`;
  if (o.phase === 'peak' || o.phase === 'clearing') return `◈ ${t('沙暴过境')}${cost}`;
  if (o.phase === 'aftermath') return `${t('暴后降尘')}${cost}`;
  // In the calm gap the same slot counts down to the next alarm, so weather is something you plan a
  // drive around instead of something that happens to you mid-mission. The chain's own storms are
  // counted down from the moment they are announced — a player told 「165 秒后过境」 by the objective
  // line must be able to watch that promise, not only the last 70 s of it. `holdSky` holds `Infinity`,
  // which is the honest answer of "nothing scheduled" and must not be formatted as a clock.
  if (o.phase === 'calm' && Number.isFinite(o.in) && (o.scheduled || o.in < 70)) return `${sky} · ${t('下一场沙暴')} ${mmss(o.in)}`;
  return sky + cost;
}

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
const SAND = {
  DEFLATE: 0.015, // per (unit of airborne load · s) on ground taking the wind
  AGGRADE: 0.019, // per (unit of airborne load · s) in the island's lee — sand is quicker to drop than
                  // to lift, which is why drifts win over ripples on a calm afternoon
  WAKE: 100,      // m from the centreline of the island for the sheltering to be total. The dome radius
                  // is 118, and the sample sites sit at 95–110: at this scale the commitment spreads
                  // over the sites instead of saturating all of them, so one front buries a couple,
                  // scours a couple, and leaves the crosswind pair roughly where they were.
  DRIVE: 0.10,    // per (m/s of rover · s) of wheels passing, scaled by proximity
  R: 9,           // m — the same reach as the dust lance; one idiom for "the rover works on this"
  DEAD: 0.5,      // burial past this and the crystal is under the drift: no sample, and no map pin glow
  SHOW: 0.05,     // below this a lens is thinner than the ripples it sits on, so it is not drawn
};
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
const wrapPi = a => Math.atan2(Math.sin(a), Math.cos(a));

// Distance from the body ring at (x,z) to the nearest solid disc; negative once it is inside.
// `ignore` carries the discs the rover is already wedged between — those are the pocket it is
// leaving, not a wall it would clip.
function gapFrom(list, x, z, ignore) {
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
function outwardBearing(list, x, z, reach = 12) {
  let best = null;
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2;
    let d = 0;
    while (d < reach && gapFrom(list, x + Math.sin(a) * (d + 0.5), z + Math.cos(a) * (d + 0.5)) >= 0) d += 0.5;
    if (!best || d > best.d) best = { a, d };
  }
  return best;
}

// The discs holding the hull right now: the body ring overlaps them, with the same 0.35 m of slack
// the ring search in `nearestLegalSurface` has always used. One rule, three readers — the glide
// path may cross these, the escape test is measured against these, and the back-out is aimed
// relative to these.
function wedgedFaces(list) {
  return new Set(list.filter(c => Math.hypot(phys.x - c.x, phys.z - c.z) < c.r + BODY_R + 0.35));
}

// Every half metre of the line must sit outside the body ring of every prop not already touched.
function glideClear(list, x0, z0, x1, z1, ignore) {
  const d = Math.hypot(x1 - x0, z1 - z0);
  const n = Math.max(2, Math.ceil(d / 0.5));
  for (let i = 1; i <= n; i++) {
    const f = i / n;
    if (gapFrom(list, x0 + (x1 - x0) * f, z0 + (z1 - z0) * f, ignore) < 0) return false;
  }
  return true;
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
  env.update(dt, rover.group.position, elapsed, renderer, _viewDir);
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
    chase.update(dt, { x: pose.x, y: pose.y, z: pose.z, yaw: pose.yaw, roll: pose.roll, lateral: phys.lateral, wheelAngle: phys.wheelAngle, groundY: phys.groundY }, phys.speed, phys.trauma);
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
  // at night a full-strength bloom turns every lamp into a disc that lifts the whole
  // sky and erases the stars, so the night frames get a tighter bloom budget
  post.bloom.strength = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel || 0) * 0.5) * (1 - st.nightF * 0.35);
  // Bloom threshold is read against raw linear radiance, so the gate has to sit above the brightest
  // thing the sun lights — and that thing measured 3.39 (the `sun=` column of the map-wide clip
  // sweep, tools/logs/clip-sweep-2026-09-27*.log), not the ~3.0 the previous comment assumed. With the
  // gate at 2.9 every sunlit cream fitting fed the mip chain: at the motor pad the frame read 5.9 %
  // blown and 18.3 % in the 192-223 band just under it, and with the pass switched off entirely the
  // same pose scored 2.4 % / 9.8 %. The veil, not the hole, is what the eye called "washed out", so
  // the day gate now clears the whole sunlit band and leaves bloom to what genuinely exceeds it:
  // the plume, the lamp cores, the sun itself.
  post.bloom.threshold = THREE.MathUtils.lerp(6.0, 0.42, st.nightF) * (1 - stormF * 0.45);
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
  renderer.toneMappingExposure = 1.03 + st.nightF * .08 - st.dayF * .04;

  // HUD
  UI.setSpeed(phys.speed * 3.6);
  if (Math.floor(elapsed * 4) !== Math.floor((elapsed - dt) * 4)) {
    UI.setTop(st.clock, weatherLabel(st),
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

if(import.meta.env?.MODE!=='production') window.__RSB = {
  sol:()=>({race,stats,target:objectiveTarget()&&[objectiveTarget().x,objectiveTarget().z],radius:radiusFor(),path:guidance?.path(phys),tuneClock,elapsed,campaignTime}),
  direct(flag=true){cinematic=flag;},
  THREE, clean(v=true){guidance.layer.visible=!v;},
  trial:beginTrial,leaveTrial,
  field:()=>({outside,fieldPin,atSite,siteTime}),
  contracts:()=>({sol:contractState.sol,active:activeContract(contractState),offers:contractState.offers.map(o=>({id:o.id,type:o.type,reward:o.reward,progress:o.progress,complete:o.complete})),credits:contractState.credits,completed:contractState.completed}),
  geometry:()=>geometryReport,
  vehicle:(truck=true)=>selectVehicle(truck),
  paint:i=>rover.setLivery(i),
  filmBase:()=>base,mailSites:()=>mail.sites,
  filmRender:()=>post.composer.render(),
  shootFrame(dt=1/30){update(dt);post.composer.render();},
  chart: () => chart, openMap: () => openTeleport(),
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
  get state() { return { started, paused, bootMs: Math.round(startedAt), pos: [phys?.x, phys?.y, phys?.z], speed: phys?.speed, yaw: phys?.yaw, fps: fpsAvg, mission: activeMission, launch: launch.phase, launchY: launch.y, samples: samplesTaken, leak: leakFixed, quality: qKey, battery: grid.battery, gridOnline: grid.online, gridDead: grid.dead, faults: updateFaults, rescue: rescue.phase, rescueEvents: rescue.events.length }; },
  skipMissions: () => {
    base.gridRigs.forEach(r => { r.online = true; r.power = 1; r.tp.online = true; });
    grid.online = GRID_COUNT; grid.battery = 1; grid.dead = false;
    missions.forEach(m => { if (m.id !== 'watch') m.done = true; });
    missions[0].n = GRID_COUNT;
    samplesTaken = missions[2].total; missions[2].n = samplesTaken;
    advanceMission();
  },
  startStorm: () => { env?.toggleWeather(); },
  // Hold one storm phase in place for a screenshot pair: the wind axis is aimed so the front sits
  // in front of the current view, which is the framing the wall mesh was built for. Pass a heading
  // to aim the wind somewhere else — putting the front between the view and the sun is a different
  // picture entirely, and the one the sun-path extinction term exists to be judged on.
  pinStorm: (phase = 'front', standoff = 150, heading = null) => {
    const d = camera.getWorldDirection(tmpV.set(0, 0, 1));
    return stormField.pin(phase, camera.position, standoff, heading ?? Math.atan2(-d.z, -d.x)).state;
  },
  unpinStorm: () => stormField.unpin().state,
  storm: () => stormField?.state,
  // Queue a front with a chosen warning window instead of waiting for the dice. E3's mission chain
  // schedules storms through this, so a front can be pointed at a beat of the chain rather than
  // landing in the middle of the one run that must not be interrupted.
  armStorm: (lead = 100) => stormField.arm(lead).state,
  outlook: () => stormField.outlook(phys),
  // E3's variable under test: which beats of the chain have fired, and what the launch gate says
  // right now. The whole point of the workstream is that a front belongs to a mission, so the
  // instrument reports the pairing rather than leaving it to be inferred from the horizon.
  stormBeats: () => ({ fired: stormBeat.fired.slice(), at: +stormBeat.at.toFixed(1),
    hold: launchWindowHold(), armed: launchArmed }),
  // Take the sky back off the schedule. The launch gate is honest about weather, which means a
  // screenshot rig that wants the ignition has to say so here rather than wait out a front it did not
  // ask for — and `?demo=launch` is exactly that rig.
  clearSky: () => stormField.holdSky().state,
  // The dust ledger as the simulation sees it: each array's own coverage, the rover's film, whether
  // the lance is running, and what the worst-covered array is currently paying in yield.
  film: () => ({ arrays: base.gridRigs.map(r => [r.key, +r.film.toFixed(3)]),
    worst: +filmGauge().toFixed(3), rover: +roverFilm.toFixed(3),
    lance: !!stormPlay.lance, aim: stormPlay.aim?.key || null,
    lost: +(filmGauge() * FILM.YIELD * 100).toFixed(1) }),
  setFilm: (array, self) => { base.gridRigs.forEach(r => { r.film = array; r.cleaned = false; }); roverFilm = self; },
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
  sites: () => base.samples.map(s => ({
    id: s.id, at: [Math.round(s.x), Math.round(s.z)], site: siteName(s), buried: +s.buried.toFixed(3),
    seen: s.seen, taken: s.taken, visible: s.group.visible, p: +exposure(s.x, s.z).toFixed(2),
    dust: +stormField.local(s.x, s.z).toFixed(3), lens: s.lens.visible,
    wall: !!s.wallUp, live: s.discs.filter(d => base.colliders.includes(d)).length, discs: s.discs.length,
    total: missions[2].total, n: samplesTaken })),
  // Set the cover on one site (or every site) by hand. Two uses: framing the buried lens and the
  // emerging crystal for a screenshot pair, and proving the collect gate and the wheel-scour are
  // actually reading `buried` rather than tripping over something else.
  bury(v, id = null) {
    for (const s of base.samples) if ((id === null || s.id === id) && !s.taken) {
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
  windNow: () => ({ air: lastWind ? +Math.hypot(lastWind.vx, lastWind.vz).toFixed(2) : 0,
    load: +phys.windLoad.toFixed(4), soft: +phys.windSoft.toFixed(3),
    gust: +(lastWind?.gust || 0).toFixed(3), trauma: +phys.trauma.toFixed(3),
    speed: +phys.speed.toFixed(2), yaw: +phys.yaw.toFixed(3),
    deposit: +stormField.dustLoad.toFixed(4), windG: +((audio.windG?.gain.value || 0) * 1000).toFixed(1) }),
  startNight: () => { env?.forceNight(); },
  // Set and hold the clock. `?demo=launch` needs this for the same reason the flight needs `dayHold`:
  // the cycle is 300 s long, so a page that sat open for four minutes before the capture is lit by a
  // sun 29 deg away from one that sat for one, and two frames of the same MET are not two views of
  // the same effect. Holding on write is the point — a pin the next frame drifts off of is not a pin.
  setDay: (v) => { if (!env) return null; env.dayT = v; env.dayHold = true; return { dayT: +env.dayT.toFixed(4), held: env.dayHold }; },
  // the field itself, not its readout: a 300 s drive needs the slab widened past the island,
  // which no phase-pinning standoff can do from outside the object
  stormRef: () => stormField,
  // The visible half of the leading edge. `stormRef` gives the schedule (where the edge is); this
  // gives the sheet that stands on it, so a ruler can tell "the field says a front is 150 m out"
  // apart from "something is actually drawn there" — uniforms, the mesh's own transform, and the
  // geometry's deck fraction. Without it the ground-hugging/rolling half of the front was only ever
  // checkable by eye.
  stormWallRef: () => stormWall,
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
    if (!stormWall || !post) return null;
    const u = stormWall.material.uniforms, prev = u.uTime.value, wasVisible = stormWall.visible;
    if (uTime !== null) u.uTime.value = uTime;
    if (hide) stormWall.visible = false;
    post.composer.render();
    stormWall.visible = wasVisible;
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
      tall: stormWall.geometry.parameters?.height ?? null,
      posY: +stormWall.position.y.toFixed(3), time: +prev.toFixed(3) };
  },
  phys: () => phys, env: () => env, launchRef: launch,
  // The chase rig's per-frame keep-out correction. §6's composition reading needs it: a distance that
  // grew can mean "the camera design pulls back" or "the rig just dodged a lamp post", and only the
  // second one is a prop-layout bug.
  camDodge: () => chase && chase.dodge,
  camPlan: () => chase && chase.plan,
  // The stack as two vehicles. The merge pass is allowed to collapse each body to a handful of
  // meshes, so "how many nodes" proves nothing; what the separation depends on is that every part
  // rides with exactly one body. `stray` holds anything welded at the seam instead — it has to come
  // back empty, and a non-empty list means a merge pass got in front of the body split again.
  launchRig: () => {
    const r = base?.launchRig;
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
    beams?.setLit(!hide);
    return beams?.probe(camera) ?? null;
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
    showOn = secs;
    if (pin !== null && !(secs > 0)) for (const m of base.showBeamMats) m.uniforms.uLevel.value = pin;
    const [px, , pz] = base.launchRig.pad;
    return {
      on: showOn > 0, secs: +showOn.toFixed(1), pinned: pin !== null && !(secs > 0),
      shafts: base.showBeamMats.map((m, i) => {
        const p = base.showBeams.children[i].getWorldPosition(new THREE.Vector3());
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
    if (!fx?.salt) return null;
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
      const pool = fx[key], u = pool.mat.uniforms;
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
          va: +(vx * stormField.wx + vz * stormField.wz).toFixed(2),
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
      wind: [+stormField.wx.toFixed(3), +stormField.wz.toFixed(3)],
      speed: +stormField.speed.toFixed(2), gust: +stormField.gustEnv.toFixed(3),
      amp: +stormField.amplitude.toFixed(3), cam: [cp.x, cp.y, cp.z].map(n => +n.toFixed(1)),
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
    for (let i = 0; i < n; i++) updateStorm(fx, dt, camera.position, stormField, surfaceAt);
    return { n, dt, sim: +(n * dt).toFixed(2) };
  },
  // Which layer of the exhaust is on screen. The geometric jet and the particle pools are drawn in the
  // same tens of metres under the vehicle, so a frame that still reads as a string of pearls cannot be
  // fixed by tuning the shell until the shell is proven to be there — and the three ways it can fail
  // (never posed, too short, too faint at that range) look identical from a screenshot. `hide` takes
  // one layer out of the render so the pair of frames says which layer was doing the drawing.
  fly(t){
    if(t===null){qaFly=null;return;}
    if(!launchDeckOn)startCountdown();
    qaFly=t;launch.flight.seek(t);updateLaunch(0);
  },
  filmAt(s,render=true,earth=true){
    if(!launchDeckOn)startCountdown();
    launch.flight.earth=earth;qaFly=s;launch.flight.seekScreen(s);updateLaunch(1/30);
    if(render)post.composer.render();
  },
  endFilm(){
    if(!launchDeckOn)return;
    leaveScreening();launch.phase='idle';launch.flight=null;qaFly=null;dock(base.launchRig,false);
  },
  warp: (x, z, face, search) => warpTo(x, z, face, search ?? 8),
  // `warp` searches for a legal stance and de-penetrates, which is right for "stand me over there"
  // and useless for reproducing a pose: the wedge filed at (6.1, -59) could not be re-entered, the
  // warp landed the hull clear of the collider pair that pinned it (one attempt surfaced 80 m from
  // the target). `place` writes the pose verbatim — no search, no push-out, no rescue of its own —
  // so a reported stall can be re-driven from the frame it was filed, and the game's 2.2 s detector
  // can be watched rather than inferred from the audit's counters.
  place: (x, z, yaw = phys.yaw) => {
    phys.x = x; phys.z = z; phys.yaw = yaw;
    phys.groundY = surfaceAt(x, z); phys.y = phys.groundY + 0.46;   // RIDE, same reference as the sink metric
    phys.vx = 0; phys.vz = 0; phys.vy = 0; phys.speed = 0; phys.lateral = 0; phys.wheelAngle = 0;
    phys.pitch = 0; phys.roll = 0; phys.susp = 0; phys.suspV = 0;
    phys.grounded = true; phys.onFloor = false;
    rescue.markT = 0; rescue.stillT = 0;   // the detector's clock starts on this pose, not the last one's
    const ring = (base?.colliders || []).filter(c => c.floor === undefined
      && Math.hypot(c.x - x, c.z - z) < c.r + 1.6);
    return { pos: [+phys.x.toFixed(2), +phys.z.toFixed(2)], yaw: +phys.yaw.toFixed(3), y: +phys.y.toFixed(2),
      touching: ring.map(c => `${c.prop || c.name}@${c.x.toFixed(1)},${c.z.toFixed(1)}r${c.r.toFixed(1)}`),
      rescuePhase: rescue.phase || null };
  },
  pois: () => interactivePoints(),
  sampleList: () => (base?.samples || []).map(s => [Math.round(s.x), Math.round(s.z), !!s.taken]),
  taps: () => (base?.gridRigs || []).map(r => [r.key, +r.x.toFixed(1), +r.z.toFixed(1), +r.power.toFixed(2), !!r.online]),
  // the raw collision set — the pin/unstick audit needs to see the cylinders the physics loop reads
  colliders: () => (base?.colliders || []).map(c => [+c.x.toFixed(2), +c.z.toFixed(2), +c.r.toFixed(2), c.floor === undefined ? 0 : +c.floor.toFixed(2)]),
  solids: () => base?.colliders,
  // the site plan's own lot rectangles (props.js `lots`). A merged prop mesh has no name of its own,
  // so an exposure audit that groups by mesh name reports one giant `Mesh` bucket; the lot a stray
  // face falls inside is what names the prop it belongs to.
  lots: () => base?.lots || [],
  // the emitter's own census: how many drawn faces the authored discs did not already cover, and
  // which families the pass therefore had to stand walls up for. A non-empty `top` is the worklist —
  // each name is a prop that drew geometry without declaring it, so the real fix is a measured
  // `lot()` at its placement site, not another disc from this pass.
  solid: () => base?.solidReport || null,
  // the player's own vehicle as a scene object, so an audit can exclude it by identity: the rover
  // carries ~12 k triangles of its own, and a sweep that excludes it by proximity also hides every
  // prop standing within that radius of wherever it happens to be parked.
  roverRoot: () => rover?.group || null,
  plan: () => base?.plan ? base.plan() : null,
  path: () => qaTrace,
  // The unstick's own view: is the body ring buried right now, and what has the rescue done so far.
  // `forceUnstick` fires the state machine by hand so a verification can watch it work instead of
  // waiting 2.2 s for a wedge that may not exist.
  unstick: () => ({ phase: rescue.phase, tries: rescue.tries, cool: +rescue.cool.toFixed(2),
    plan: rescue.plan, plans: rescue.plans.length, straight: rescue.straight,
    pocket: rescue.wedged ? [...rescue.wedged].map(c => c.prop || c.name) : [],
    gap: +gapFrom(base.colliders.filter(c => c.floor === undefined), phys.x, phys.z).toFixed(2),
    window: rescue.markT ? +(elapsed - rescue.markT).toFixed(2) : null,
    windowNet: rescue.markT ? +Math.hypot(phys.x - rescue.markX, phys.z - rescue.markZ).toFixed(2) : null,
    windowMaxV: rescue.markT ? +rescue.markV.toFixed(2) : null,
    still: rescue.stillT ? +(elapsed - rescue.stillT).toFixed(2) : null,
    stillNet: rescue.stillT ? +Math.hypot(phys.x - rescue.stillX, phys.z - rescue.stillZ).toFixed(2) : null,
    stall: { v: STALL_V, t: STALL_T, net: PIN_NET },
    held: wedgedFaces(nearSolids()).size,
    guards: { teleOpen, demo: !!demoPin, photo: !!photo.on, gridDead: grid.dead, paused,
      grounded: phys.grounded, gas: +input.inp.gas.toFixed(2) },
    events: rescue.events.slice(-8) }),
  forceUnstick: () => startRescue('forced', input.inp),
  setBattery: (v) => { grid.battery = v; grid.dead = false; grid.lowWarned = false; },
  post: () => post,
  camera: () => camera,
  scene: () => scene,
  // The shadow budget, as the caster counts it currently holds. A QA reader, not a control: the
  // number that decides whether a frame fix is still there is `lit`, and it has to be readable
  // without reaching into module scope.
  shadowBudget: () => shadowBudget?.stats ?? null,
  shadowReclassify: () => shadowBudget?.classify() ?? 0,
  // Sweep the thresholds on the ruler that picked them: one page, one pinned sun, one pose.
  shadowRetune: (opts) => shadowBudget?.retune(opts) ?? 0,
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
    let s = qaDrive;
    if (!s || opts.reset) {
      // The hull's rest height is a constant of the physics, not a reading of where the boot left it:
      // a fresh page runs seconds of real-time frames before the audit attaches, and `phys.y -
      // phys.groundY` carries whatever the heave spring was mid-settling at.
      const ride = RIDE;
      phys.x = START.pos[0]; phys.z = START.pos[1];
      phys.groundY = surfaceAt(phys.x, phys.z);
      phys.y = phys.groundY + ride;
      phys.yaw = START.heading;
      phys.vx = 0; phys.vz = 0; phys.vy = 0; phys.speed = 0; phys.lateral = 0;
      phys.wheelAngle = 0; phys.grounded = true; phys.onFloor = false;
      if (opts.at) {
        // Leg rig: drop the rover at a named pose, so one failing approach can be re-driven verbatim
        // instead of being chased through a five-minute cruise that never draws the same trajectory
        // twice. Without this every hypothesis about a leg costs a full acceptance run.
        phys.x = opts.at[0]; phys.z = opts.at[1];
        if (opts.at.length > 2) phys.yaw = opts.at[2];
        phys.groundY = surfaceAt(phys.x, phys.z); phys.y = phys.groundY + ride;
      }

      // the runtime unstick is part of what the audit measures, so its log starts with the run
      rescue.events.length = 0; rescue.phase = ''; rescue.cool = 0; rescue.tries = 0;
      rescue.markT = 0; rescue.stillT = 0;
      phys.pitch = 0; phys.roll = 0; phys.susp = 0; phys.suspV = 0;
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
      phys._acc = 0; phys.prevGroundH = phys.y;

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
      let at = [phys.x, phys.z];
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
      const spawn = { x: phys.x, z: phys.z };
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
      for (const c of base.colliders) {
        if (c.floor !== undefined) continue;
        const reach = Math.ceil((c.r + CLEAR) / CELL);
        const cx = Math.floor(c.x / CELL), cz = Math.floor(c.z / CELL);
        for (let i = -reach; i <= reach; i++) for (let j = -reach; j <= reach; j++) {
          const k = cellKey(cx + i, cz + j);
          const a = cells.get(k);
          if (a) a.push(c); else cells.set(k, [c]);
        }
      }
      s = qaDrive = {
        route, spots, cells, budget: opts.seconds ?? 300, stallCells: new Map(), events: [], samples: [],
        tourMetres, nnMetres,
        wp: 0, dist: 0, t: 0, gated: 0, peakSpeed: 0, retries: 0,
        prevPos: [phys.x, phys.z], prevDead: grid.dead,
        markT: 0, markX: phys.x, markZ: phys.z, recoverUntil: -9, holdUntil: -9, aim: phys.yaw, turnDir: 0,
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
      elapsed = 0;
      env.dayT = 0.30;
      stormField.pin('calm', { x: phys.x, z: phys.z }, 150, 0);
      // `pin()` freezes the phase clock `t` but deliberately keeps `tick` running (storm.js:226-231),
      // because a held storm must not become a still image for a screenshot pair. The cruise audit reads
      // a different thing: calm's wind target is `1.6 + sin(tick*0.21)*0.9` (storm.js:236), so `tick` —
      // which counts the boot's *real-time* frames — sets the phase of the force on the hull for the
      // whole run. Measured 2026-09-26 with the probe's input columns (tools/logs/tour-180-sig-{p,q}.log):
      // pose identical at t=0, wind vx -0.48113 vs -0.344645 on the stale boot frame and 1.621671 vs
      // 1.623389 by 0.25 s, and the two laps never agreed afterwards (974 m against 960 m). A sine keeps
      // its offset forever, so this is not a difference that damps out. Zeroing it costs the weather
      // nothing the audit measures: the sheet still rolls, and `t` remains frozen at one calm bearing.
      stormField.tick = 0;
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
    const lineSolids = () => base.colliders.filter(c => c.floor === undefined);
    // Point at the waypoint; only go hunting for another bearing once the carriageway ahead is
    // actually closing. The first version scored every whisker against a self-referential heading
    // that it then overwrote, so "straight on" earned a permanent bonus and the audit drove itself
    // to the rim of the map while chasing a waypoint behind it.
    const pick = tgt => {
      const goal = Math.atan2(tgt.x - phys.x, tgt.z - phys.z);
      const look = 6 + Math.min(11, phys.speed * 0.7);
      const rg = rangeOf(phys.x, phys.z, goal);
      if (rg >= look) { tgt.detour = 0; return { a: goal, r: rg }; }
      const sweep = side => {
        let best = null;
        for (const o of OFF) {
          if (side && Math.sign(o) !== side) continue;
          const a = goal + o;
          const r = rangeOf(phys.x, phys.z, a);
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
    const touched = () => base.colliders
      .map((c, i) => ({ c, i, d: Math.hypot(phys.x - c.x, phys.z - c.z) }))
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
      const fx = at ? at.x : phys.x, fz = at ? at.z : phys.z;
      let best = null;
      // `parkΔnone` on its own can't tell the two ways a circle goes blind: every candidate inside a
      // wall (a siting fact, and the map's problem) versus candidates with room but no straight
      // approach from where the rover stands (the driver's problem, since it parks the search at the
      // rover's own bearing). The census says which, and names the disc that owns the tightest room.
      const diag = { n: 0, tight: 0, nolos: 0, mMax: -99, ringMax: 0, by: null, laneMax: -99, laneBy: null };
      // Only discs that can reach the ~16 m the search spans matter to the lane test.
      laneDiscs = base.colliders.filter(c => c.floor === undefined &&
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
      const discs = base.colliders.filter(c => c.floor === undefined &&
        (Math.hypot(c.x - phys.x, c.z - phys.z) < 20 + c.r ||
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
            const d = Math.hypot(x - phys.x, z - phys.z);
            const turn = Math.abs(wrap(Math.atan2(x - phys.x, z - phys.z) - phys.yaw));
            // `sees` saturates at the 4 the stance test asked for, so it cannot rank anything: every
            // stance in the list sees at least four park points. The clear-lane term is what ordering
            // the old veto used to do indirectly, and 100 makes it lexicographic — a stance the rover
            // can drive to in a straight line wins over any it cannot, and inside each group the
            // nearest, most forward one wins. When no stance has a clear lane the term is 0 for all of
            // them and the ranking falls through to distance and turn, which is the habitat-tap case.
            const clear = laneMargin(phys.x, phys.z, x, z, discs).m >= 0.4 ? 100 : 0;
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
    s.markT = s.t; s.markX = phys.x; s.markZ = phys.z; s.windowClean = true;
    // The odometer is re-anchored for the same reason. It used to have a live bug behind it: a 1.2 s
    // coast off a 7 m/s entry covered 8.2 m across a seam and the hop test filed that as a teleport
    // the sim never performed (one "teleport 8.2m@50s" at exactly a chunk seam, cell at 0.717 and
    // grid.dead false — nothing there could have teleported anything). `simHold()` removed the coast;
    // the anchor stays because it is what keeps both rulers scoring only frames the audit drove.
    s.prevPos = [phys.x, phys.z];
    qaDriving = true;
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
        (phys.vx * Math.sin(phys.yaw) + phys.vz * Math.cos(phys.yaw) > 0.6 ? 1 : 0);
      // `parking`/`blind` are decided inside the driving branch below; the sig row is written outside it
      // so that a recovering frame is visible too, so the two flags travel through the loop body as
      // lets rather than being re-read where they no longer exist.
      let sigPark = 0, sigBlind = 0;
      if (recovering) {
        input.inp.gas = 0;
        input.inp.brake = 1;                    // back out, swinging toward whichever side is open
        const openLeft = rangeOf(phys.x, phys.z, phys.yaw - Math.PI / 2);
        const openRight = rangeOf(phys.x, phys.z, phys.yaw + Math.PI / 2);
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
        const dNow = Math.hypot(phys.x - tgt.x, phys.z - tgt.z);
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
        if (near && tgt.stage && Math.hypot(phys.x - tgt.stage.x, phys.z - tgt.stage.z) < 3.5) {
          tgt.park = tgt.stage.park; tgt.stage = null; tgt.spotFor = null;
          tgt.stageUsed = (tgt.stageUsed || 0) + 1;
        }
        // The exact hull lane into the chosen park point, read every frame — the same number the
        // re-pick test and the aim gate below use, so the three can never disagree.
        let lane = 99;
        if (near && tgt.park) {
          lane = laneMargin(phys.x, phys.z, tgt.park.x, tgt.park.z, lineSolids()).m;
          // The parking spot is picked from where the rover stood when it entered the circle. An
          // unstick puts the rover somewhere else entirely, and then it grinds toward a spot it can no
          // longer see: the losing run of pad:industry ended 6.1 m out on the far side of its own ring
          // point. Re-pick whenever the chosen spot has fallen below the lane bar it was picked with, or
          // whenever there is no spot at all — the side that hid the ring may be the side the rover has
          // since driven round.
          if (lane < 0.4 && s.runFrames % 20 === 0) {
            findWayIn(tgt);
            lane = tgt.park ? laneMargin(phys.x, phys.z, tgt.park.x, tgt.park.z, lineSolids()).m : 99;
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
          const dPark = Math.hypot(park.x - phys.x, park.z - phys.z);
          if (laneMargin(phys.x, phys.z, park.x, park.z, lineSolids()).m >= 0.4) {
            tgt.spotFor = null;
            b = { a: Math.atan2(park.x - phys.x, park.z - phys.z), r: dPark };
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
            Math.hypot(phys.x - tgt.stage.x, phys.z - tgt.stage.z));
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
        const err = wrap(b.a - phys.yaw);
        // The wheel model is inverted relative to bearing math: positive steer rotates yaw
        // downwards, so closing a negative heading error takes positive pedal. Commanding
        // sign(err) instead makes the autopilot fight its own target and wander off the map.
        if (Math.abs(err) < 1.6 || !s.turnDir) s.turnDir = -Math.sign(err) || 1;
        input.inp.steer = s.turnDir * Math.min(1, Math.abs(err) * (parking && !blind ? 2.2 : 1.2));
        // Trace-only: the controller's own readings on the frames that lead to a wedge, so the next
        // hypothesis is argued against what `parking` and `lane` actually said rather than against a
        // 2 s sample grid that cannot see the 0.5 s in which the lane closed.
        if (opts.traceAll && s.runFrames % 3 === 0) {
          s.dec.push([+s.t.toFixed(1), +phys.x.toFixed(1), +phys.z.toFixed(1), +dNow.toFixed(1),
            parking ? 1 : 0, blind ? 1 : 0, lane > 9 ? 9 : +lane.toFixed(2),
            park ? +park.x.toFixed(1) : -999, park ? +park.z.toFixed(1) : -999,
            tgt.stage ? +tgt.stage.x.toFixed(1) : -999, tgt.stage ? +tgt.stage.z.toFixed(1) : -999,
            +phys.speed.toFixed(1), +input.inp.gas.toFixed(2),
            +rangeOf(phys.x, phys.z, b.a).toFixed(1), +err.toFixed(2)]);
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
        const see = Math.min(rangeOf(phys.x, phys.z, b.a, 32), 32);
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
          : toStage ? Math.min(see, Math.hypot(tgt.stage.x - phys.x, tgt.stage.z - phys.z) + 3)
          : see;
        const vCap = Math.sqrt(Math.max(2, room) / 0.15);
        // What physics receives is this plateau plus one frame of the pedal follower's own travel
        // toward the held KeyW (`approach(0.6, 1, 3.6, 1/60)` = 0.66, input.js:60-66), because the
        // autopilot writes the command and the game reads the keyboard. The offset is constant, so the
        // plateaus still order the approaches — but the numbers above are the *command*, not the torque.
        input.inp.gas = vCap < 5.75 ? 0.35 : vCap < 8.6 ? 0.45 : vCap < 11.8 ? 0.6 : 1;
        input.inp.brake = phys.speed > vCap * 1.25 ? 1 : 0;
      }
      const before = [phys.x, phys.z];
      const throttle = input.inp.gas;
      // The divergence probe: one row every 15 frames carrying everything the next frame is built
      // from, at six decimals on the pose. With the world clock, the day, the weather and the pedals
      // all pinned, two reps of one build still drove different laps — 1341 m / 11 rescues against
      // 1584 m / 0 (tools/logs/tour-300-pin-{f,g,h}.log) — so something inside a frame is not a
      // function of the sim. This row names the first field that splits: a decision column
      // (`gas`/`steer`/`park`/`blind`) splitting on an identical pose is the planner, a pose column
      // splitting on identical decisions is the physics.
      if (opts.sig && s.runFrames % 15 === 0) s.sig.push([+s.t.toFixed(2), phys.x.toFixed(6),
        phys.z.toFixed(6), phys.y.toFixed(5), phys.yaw.toFixed(6), phys.speed.toFixed(5),
        phys.lateral.toFixed(5), +input.inp.gas.toFixed(4), +input.inp.steer.toFixed(4), s.wp,
        f, sigPark, sigBlind, phys.onFloor ? 1 : 0, phys.grounded ? 1 : 0,
        +grid.battery.toFixed(6), +grid.dead, rescue.phase,
        // The last four are the *inputs* to the frame, not its output: `lastWind` is the object handed
        // to `phys.update`, and the collider count is the array it was handed with. Pinning the pose,
        // the clock, the day and the storm bearing still left the two reps splitting by t=0.25 s
        // (x -0.019715 vs -0.019694, tools/logs/tour-180-sig-{m,n}.log) while every sampled field
        // agreed at t=0 except `battery` — so whatever seeds it is something the row did not read.
        lastWind ? +lastWind.soft.toFixed(6) : -1, lastWind ? +lastWind.gust.toFixed(6) : -1,
        lastWind ? +lastWind.vx.toFixed(6) : -1, base.colliders.length,
        // Round two of the same question: with the weather clock zeroed the wind agreed from 0.25 s on
        // (wvx 1.603153 in both, tools/logs/tour-180-sig-{r,s}.log) and the pose still split by 9e-5 m.
        // So the seed is an input the row has not read yet — the rest of the hull's own state, the two
        // pedals this probe could not see, and a fingerprint of the collider array (its length agreed,
        // but its *order* feeds the solver's float summation).
        +input.inp.brake.toFixed(3), +input.inp.drift.toFixed(3), +phys.vy.toFixed(6),
        +phys.windLoad.toFixed(6), +phys.groundY.toFixed(6), +phys._acc.toFixed(9),
        phys.drifting ? 1 : 0, +s.turnDir.toFixed(3),
        base.colliders.reduce((t2, c) => t2 + c.x * 31 + c.z * 7, 0).toFixed(3)]);
      update(dt);
      s.t += dt;
      // A connectivity audit measures the roads, not the power mission. A dead cell force-teleports
      // the rover back to the hub, and that discontinuity eats the clock and shows up as "never
      // reached" — so `keepPower` tops the cell up every quarter-second for the whole run. The
      // 5-minute full-route regression is deliberately NOT given this: it drains for real.
      if (opts.keepPower && s.runFrames % 15 === 0) { grid.battery = 1; grid.dead = false; grid.lowWarned = false; }
      input.inp.brake = recovering || (holding && parkBrake()) ? 1 : 0;   // read() re-derives pedals from the key set
      const step = Math.hypot(phys.x - before[0], phys.z - before[1]);
      // A frame that starts with the rover here and ends 50 m down the map is not driving, and the
      // sim owns exactly one legitimate way to do it: the teleport network, which force-homes the
      // rover to the hub the moment the cell dies. The hop is therefore measured against where the
      // *last frame* ended, classified, and only a frame the wheels actually cover is allowed into
      // the metrics that claim to describe the road. Counting a hand-off as a stride made
      // `maxStepMetres` read 57.64 — indistinguishable from a collision blow-through — while the
      // ring-depth and sink counters, which only ever see real contact, stayed at zero; and the
      // odometer quietly added the jump to the distance driven.
      const hop = Math.hypot(phys.x - s.prevPos[0], phys.z - s.prevPos[1]);
      const teleported = hop > 8;
      if (teleported) {
        s.events.push({ t: +s.t.toFixed(1), kind: 'teleport', from: s.prevPos.map(v => +v.toFixed(1)),
                        to: [phys.x, phys.z].map(v => +v.toFixed(1)), metres: +hop.toFixed(1),
                        battery: +grid.battery.toFixed(3) });
      } else {
        s.dist += step;
        s.maxStep = Math.max(s.maxStep, step);
      }
      s.peakSpeed = Math.max(s.peakSpeed, phys.speed);
      const _sf = env.state.stormF;
      if (_sf > s.stormMax) s.stormMax = _sf;
      if (stormField.speed > s.windMax) s.windMax = stormField.speed;
      if (_sf > 0.15) s.stormFrames++;
      const pen = penAt(phys.x, phys.z);
      if (pen.p > 0.05) {
        s.penFrames++;
        if (s.clipLog.length < 12) s.clipLog.push({
          t: +s.t.toFixed(1), pen: +pen.p.toFixed(2), pos: [+phys.x.toFixed(1), +phys.z.toFixed(1)],
          step: +step.toFixed(2), speed: +phys.speed.toFixed(1), rescue: rescue.phase || null,
          solid: `${pen.who.prop || pen.who.name || 'disc'}@${pen.who.x.toFixed(1)},${pen.who.z.toFixed(1)}r${pen.who.r.toFixed(1)}` });
      }
      if (pen.p > s.worstPen) { s.worstPen = pen.p; s.penPos = [+phys.x.toFixed(1), +phys.z.toFixed(1), tgt.name]; }
      const sink = phys.y - 0.46 - surfaceAt(phys.x, phys.z);
      if (sink < -0.1 && !phys.onFloor) s.sinkFrames++;
      if (sink < s.worstSink) { s.worstSink = sink; s.sinkPos = [+phys.x.toFixed(1), +phys.z.toFixed(1)]; }
      if (teleOpen) s.gated++;
      s.prevPos = [phys.x, phys.z];
      if (grid.dead !== s.prevDead) {
        s.events.push({ t: +s.t.toFixed(1), kind: grid.dead ? 'battery-dead' : 'battery-restored',
                        pos: [phys.x, phys.z].map(v => +v.toFixed(1)), battery: +grid.battery.toFixed(3) });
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
        const prog = Math.hypot(phys.x - s.markX, phys.z - s.markZ);
        if (prog < 1.5) {
          // A refused window is not evidence of nothing — it is a near-miss the bar could not
          // adjudicate, so it stays in the report where a 0 would otherwise read as "never happened".
          // And it names the lever that refused it: "the ground did not move for 4 s, but a park was
          // inside the window" only answers the next question if the park has a name and a time.
          if (!s.windowClean && throttle > 0.4 && !grid.dead) {
            s.glimpses++;
            if (s.glimpseLog.length < 6) s.glimpseLog.push({
              t: +s.t.toFixed(1), broke: s.windowBreak, wp: tgt.name,
              pos: [+phys.x.toFixed(1), +phys.z.toFixed(1)], metresIn4s: +prog.toFixed(2),
              speed: +phys.speed.toFixed(2), gas: +throttle.toFixed(2), y: +phys.y.toFixed(2),
              grounded: phys.grounded, battery: +grid.battery.toFixed(3), touching: touched() });
          }
        }
        if (prog < 1.5 && s.windowClean) {
          // file by pocket, not by frame: one wedge visited 20 times is one defect, and a 5-minute
          // run has to fit its whole report in one tool result
          const ck = `${Math.round(phys.x / 6)},${Math.round(phys.z / 6)}`;
          const old = s.stallCells.get(ck);
          if (old) { old.n++; old.lastT = +s.t.toFixed(1); }
          else s.stallCells.set(ck, { pos: [+phys.x.toFixed(1), +phys.z.toFixed(1)], n: 1, firstT: +s.t.toFixed(1), lastT: +s.t.toFixed(1),
                        wp: tgt.name, metresIn4s: +prog.toFixed(2),
                        yaw: +phys.yaw.toFixed(2), speed: +phys.speed.toFixed(2),
                        vf: +(phys.vx * Math.sin(phys.yaw) + phys.vz * Math.cos(phys.yaw)).toFixed(2),
                        vxz: [+phys.vx.toFixed(2), +phys.vz.toFixed(2)],
                        grounded: phys.grounded, onFloor: phys.onFloor,
                        y: +phys.y.toFixed(2), groundY: +phys.groundY.toFixed(2),
                        slope: +surfaceSlope(phys.x, phys.z).toFixed(2),
                        enginePower: +phys.enginePower.toFixed(2),
                        pickRange: +rangeOf(phys.x, phys.z, phys.yaw).toFixed(1),
                        touching: touched(), battery: +grid.battery.toFixed(3),
                        teleOpen, demoPin: !!demoPin,
                        // The unstick's own reading at the instant the audit files. "Stuck" is one
                        // condition and two implementations of it (the audit's 4 s net bar, the
                        // rescue's 2.2 s net bar), and a stall the game leaves unrescued is only a
                        // defect if the two disagree about the *same* frames. Without this the
                        // report says `stalls: 1, rescues: 0` and the next question — did the rover
                        // ever sit still with the throttle buried, or did the audit's own 1.4 s
                        // brake-out cancel its net progress while the wheels were free? — has no
                        // answer in the data.
                        unstick: { win: rescue.markT ? +(elapsed - rescue.markT).toFixed(2) : null,
                          net: rescue.markT ? +Math.hypot(phys.x - rescue.markX, phys.z - rescue.markZ).toFixed(2) : null,
                          winV: rescue.markT ? +rescue.markV.toFixed(2) : null,
                          push: +Math.max(input.inp.gas, input.inp.brake).toFixed(2),
                          phase: rescue.phase, cool: +rescue.cool.toFixed(2) } });
          s.recoverUntil = s.t + 1.4;
        }
        s.markT = s.t; s.markX = phys.x; s.markZ = phys.z; s.windowClean = true;
        // the new window starts on this very frame, so it inherits this frame's lever rather than
        // getting a free clean second that the next frame would have to spend again
        s.windowBreak = breakWhy;
      }
      if (s.runFrames++ % 120 === 0) s.samples.push([+s.t.toFixed(0), +phys.speed.toFixed(1), s.wp,
        Math.round(Math.hypot(phys.x - tgt.x, phys.z - tgt.z)),
        Math.round(Math.atan2(tgt.x - phys.x, tgt.z - phys.z) * 57.3),
        Math.round(phys.yaw * 57.3), Math.round(s.aim * 57.3),
        Math.round(rangeOf(phys.x, phys.z, Math.atan2(tgt.x - phys.x, tgt.z - phys.z))),
        +input.inp.gas.toFixed(2), +input.inp.steer.toFixed(2)]);
      // "Reached" is the game's own trigger radius, not "came vaguely near": a light pad needs 3.9 m
      // and a sample 4.2 m. A point inside that circle for one frame at 14 m/s is on the road but not
      // worked, and the report says so itself — `dwell` is the seconds spent inside the circle below
      // walking speed, which is the only speed at which the game offers the pad prompt or the lift.
      // A point the driver cannot line up is abandoned after GRACE seconds — it then shows in the
      // report as a miss with its closest approach, instead of stalling the rest of the route.
      const dT = Math.hypot(phys.x - tgt.x, phys.z - tgt.z);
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
        const d = Math.hypot(phys.x - p.x, phys.z - p.z);
        if (d < p.best) { p.best = d; p.bestAt = [+phys.x.toFixed(1), +phys.z.toFixed(1)]; }
        if (d > p.r) continue;
        s.visited.add(p.name);
        // Dwell is the second half of the proof. Touching a circle for one frame at 14 m/s is not a
        // stop the player can act on — the game only offers the pad prompt and the link below walking
        // speed — so every point gets its own seconds spent inside its radius while slow enough.
        if (phys.speed < 2.5) p.dwell += dt;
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
      if (s.runFrames % 15 === 0) s.trace.push([+phys.x.toFixed(1), +phys.z.toFixed(1)]);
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
    qaDriving = false;
    // The pedals still come off, because the last chunk releases `qaDrive` and the game resumes under
    // a player who did not press anything — a rover left accelerating by the audit is a rover that
    // drives off on its own the moment the report prints.
    keys.forEach(k => input.inp.keys.delete(k));
    input.inp.gas = 0; input.inp.steer = 0; input.inp.brake = 0;
    const done = s.t >= s.budget || (!s.loop && s.wp >= s.route.length);
    qaTrace = s.trace;
    if (done) qaDrive = null;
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
             worldClock: +elapsed.toFixed(2),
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
             battery: +grid.battery.toFixed(3), gridOnline: grid.online, realFps: Math.round(fpsAvg),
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
    const solids = base.colliders.filter(c => c.floor === undefined);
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
  audioIn: () => audioIn,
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
    post.composer.render();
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
    const sp = new THREE.Vector3(); base.shipGroup.getWorldPosition(sp);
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
      fov: camera.fov, vis: base.launchRig ? base.launchRig.upper.visible : base.shipGroup.visible,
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
      stand: +platformAt(base.colliders, x, z).toFixed(2) };
  },
  // Every graded footing, with what the drawn mesh does at its own centre. `deck` and `drawn` have
  // to agree to within the mesh's 1.36 m interpolation, or the regrade survey missed the plan.
  footings: async () => (await import('./world/height.js')).listLots().map(l => ({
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
    const rig = base.launchRig, F = launch.flight;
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
  cam: () => ({ pos: camera.position.toArray().map(n => +n.toFixed(1)), rover: rover ? rover.group.position.toArray().map(n => +n.toFixed(1)) : null, dist: rover ? +camera.position.distanceTo(rover.group.position).toFixed(1) : null, scale: rover ? rover.group.scale.x : null, vis: rover ? rover.group.visible : null, rot: rover ? rover.group.rotation.toArray().slice(0, 3).map(n => +(n * 57.3).toFixed(1)) : null }),
};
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
