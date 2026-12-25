import * as THREE from 'three';
import { heightAt, claimLot, lotAt, resetLots } from './height.js';
import { ZONES, SHIP_POS, LEAK_POS, RIM } from '../config.js';
import { mulberry32, vnoise } from '../utils/noise.js';
import { loadModel, cloneModel } from './assets.js';
import { mergeInto, noMerge } from './merge.js';
import { FRONTAGES, districtBuilding, connectPlaza } from './districts.js';
import { prepareRing, bindTower, finishFlightMaterials } from './catch.js';
import { applySurfaceDetail } from './surface_detail.js';
import { makeDriftMaterial } from './terrain.js';
import { coverDiscs, discLayout, streetEncroach, STREETS, STREET_HW, CORRIDOR, MOUTH, audit, sealCheck,
  coverPointDiscs, BAND_NY, BAND_STEP, discFamily } from './plan.js';
import { RIDE, BODY_R, ROOF } from '../vehicle/physics.js';
import { UNIT_BEAM, shaftMaterial } from '../fx/beams.js';

// RED STARBASE · compact diorama: one ~110 m island, six readable landmarks; Kenney Space Kit (CC0, 1-unit grid × S=3.5) + own Blender heroes.

const K = (name) => `kenney/space/${name}`;
const S = 3.5; // Kenney grid → diorama scale

const G = new THREE.Group();

// Shadow flags: glazing (rsbPane) never casts; assets.js verdict survives cloneModel().
const shade = (o) => {
  if (o.isMesh) { o.castShadow = !(o.userData.rsbPane || isLightSurface(o)); o.receiveShadow = true; }
};

// Meshes whose material cannot write depth (additive / depthWrite:false) never cast shadows.
const isLightSurface = (o) => {
  const mats = Array.isArray(o.material) ? o.material : [o.material];
  return mats.some(m => m && (m.blending === THREE.AdditiveBlending || m.depthWrite === false));
};

// Shared 128px radial falloff alphaMap for lamp pools; CircleGeometry UVs already map the disc into the unit square.
let poolTex = null;
const lightPool = () => {
  if (poolTex) return poolTex;
  const cv = document.createElement('canvas');
  cv.width = cv.height = 128;
  const g = cv.getContext('2d');
  const rg = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  rg.addColorStop(0.00, '#ffffff');
  rg.addColorStop(0.22, '#d0d0d0');
  rg.addColorStop(0.46, '#5c5c5c');
  rg.addColorStop(0.72, '#171717');
  rg.addColorStop(1.00, '#000000');
  g.fillStyle = rg;
  g.fillRect(0, 0, 128, 128);
  poolTex = new THREE.CanvasTexture(cv);
  return poolTex;
};

// 落位 walk 纯核：失败返回 miss（锚点+可达最优候选），坐标退回锚点；半径步长 0.5、17 方位角、away 取自 escape 与旧实现一致。
// blocked(cx,cz) → null | { escape, violation, rule, by }；违规量顺路采样，不参与取舍。
export function siteWalk(x, z, reach, blocked) {
  const block = blocked(x, z);
  if (!block) return { at: [x, z], miss: null };
  const away = Math.atan2(block.escape[1], block.escape[0]);
  let best = { at: [x, z], violation: block.violation, rule: block.rule, by: block.by };
  for (let r = 0.5; r <= reach; r += 0.5) {
    for (let k = 0; k <= 16; k++) {
      const th = away + (k % 2 ? Math.ceil(k / 2) : -k / 2) * (Math.PI / 8);
      const cx = x + Math.cos(th) * r, cz = z + Math.sin(th) * r;
      const b = blocked(cx, cz);
      if (!b) return { at: [cx, cz], miss: null };
      if (b.violation < best.violation) best = { at: [cx, cz], violation: b.violation, rule: b.rule, by: b.by };
    }
  }
  return { at: [x, z], miss: best };  // 落空：坐标照旧退回锚点，但 miss 带着证据上账
}

// 体检条目：坐标取 0.1 m；含 who/bar/need/reach/anchor/best/violation/rule/by。
export function siteMissEntry(x, z, miss, need, reach, who, bar) {
  if (!miss) return null;
  return {
    who, bar, need: +need.toFixed(2), reach,
    anchor: [+x.toFixed(2), +z.toFixed(2)],
    best: [+miss.at[0].toFixed(2), +miss.at[1].toFixed(2)],
    violation: +miss.violation.toFixed(2), rule: miss.rule, by: miss.by,
  };
}

export async function buildBase(scene, quality) {
  G.clear();
  resetLots();
  const HERO = ['sol_districts', 'habitat_dome', 'hab_link', 'greenhouse', 'sol_tower', 'cryo_tank', 'starship_stack',
    'crew_rover', 'optimus_bot', 'watch_deck', 'spaceport_gate', 'hub_plaza', 'reactor_tap', 'lox_stand', 'roadster', 'lamp',
    'crystal', 'lander', 'teleport_pad', 'gantry_service', 'astronaut', 'barrier_kit', 'flag_mast', 'flag_cloth',
    'hazard_sign', 'telemetry_board', 'feeder_pillar', 'rim_rock', 'beacon_kit', 'telescope', 'site_kit',
    'drum_crate', 'comm_dish'];
// CC0 authored elsewhere, checked against base palette (tools/retint_modular_industrial_pipes_01.py; tools/cc0-conform.mjs).
  const CC0 = ['pipe_kit', 'portable_generator', 'overhead_crane'];
  const KENNEY = ['hangar_roundA', 'hangar_largeA', 'hangar_smallA',
    'platform_low', 'platform_large', 'machine_generator',
    'machine_generatorLarge', 'machine_wireless', 'structure', 'pipe_straight',
    'pipe_corner', 'satelliteDish', 'rover', 'craft_speederA',
    'desk_computer', 'stairs', 'supports_high'];
  const entries = [...HERO, ...CC0, ...KENNEY.map(K)];
  const models = {};
  await Promise.all(entries.map(async (n) => { models[n.split('/').pop()] = await loadModel(n); }));
// One art-direction pass over shared hero materials (emissives; loadModel() repairs stub materials).
  const padGlow = [], heroLights = [];
  for (const root of Object.values(models)) {
    root?.traverse(o => {
// Glazing must not shadow (rsbPane); name test catches plain BLEND glass glass_pane/_glass$.
      if (o.isMesh && /glass_pane|_glass$/.test(o.name)) { o.userData.rsbPane = true; o.castShadow = false; }
      for (const mt of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
        const n = mt.name || '';
        if (n === 'glass_pane') { mt.transparent = true; mt.opacity = 0.30; mt.depthWrite = false; mt.roughness = 0.06; o.userData.rsbPane = true; o.castShadow = false; }
// glass_clear: smoked dark glass (0.16,0.185,0.20, rough 0.1, metal 0.1) instead of a 0.95 white block.
        else if (n === 'glass_clear') { mt.color.setRGB(0.16, 0.185, 0.20); mt.roughness = 0.1; mt.metalness = 0.1; }
        else if (n === 'pad_glow') { mt.emissiveIntensity = 0.12; padGlow.push(mt); }   // daylight: a read-able disc, not a bloom hole
        else if (/^light_/.test(n)) {
// Near-white light strips get 0.34 drive; saturated accents keep 1.45 (bloom flare guard).
          const c = mt.color, wash = (c.r + c.g + c.b) / 3;
          const white = wash > 0.72 && Math.max(c.r, c.g, c.b) - Math.min(c.r, c.g, c.b) < 0.22;
          mt.emissiveIntensity = white ? 0.34 : 1.45;
// Emissive lamps: albedo is the housing, not the bulb (scale colour ×0.3 when emissive > 0.05).
          if (mt.emissive && mt.emissive.r + mt.emissive.g + mt.emissive.b > 0.05) c.multiplyScalar(0.3);
// light_gate_channel (8.1 m/pylon, largest lit surface): userData.nightCap = 0.72 from measured bloom sweep (1.92→0.72, peak holds 224).
          if (/^light_gate_channel$/.test(n)) mt.userData.nightCap = 0.72;
          heroLights.push(mt);
        }
        else if (n === 'plant' || n === 'crystal_mat') mt.emissiveIntensity = 0.7;
        else if (n === 'solar_cell') {
// solar_cell: PV glass over silicon — 0x27395f, metalness 0.62, roughness 0.17.
          mt.color.setHex(0x27395f); mt.metalness = 0.62; mt.roughness = 0.17;
        }
// dark_* pack panel shadows → graphite 0x6e6860 (real shade comes from lighting, not albedo).
        else if (/^dark_/.test(n)) { mt.color.setHex(0x6e6860); mt.roughness = 0.66; mt.metalness = 0.34; }
      }
    });
  }
// teleport_pad: worn ceramic + anodised alloy value band (pad_white/rover_alu/rover_dark/lights); emissive carries lamp colour.
  {
    const pad = models.teleport_pad;
    pad?.traverse(o => {
      for (const mt of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
        switch (mt.name) {
          case 'pad_white': mt.color.setRGB(0.44, 0.415, 0.375); mt.roughness = 0.82; mt.metalness = 0.06; break;
          case 'pad_glow': mt.color.setRGB(0.10, 0.27, 0.28); mt.roughness = 0.6; break;
          case 'rover_alu': mt.color.setRGB(0.46, 0.47, 0.49); mt.metalness = 0.62; mt.roughness = 0.46; break;
          case 'rover_dark': mt.color.setRGB(0.16, 0.155, 0.17); mt.metalness = 0.55; mt.roughness = 0.6; break;
          case 'light_amber': mt.color.setRGB(0.28, 0.15, 0.05); mt.roughness = 0.42; break;
          case 'light_cyan': mt.color.setRGB(0.14, 0.30, 0.34); mt.roughness = 0.42; break;
        }
      }
    });
  }
// SHELL: chalked/grime palette for authored hull_white/hull_warm/cryo_insul/steel/alu_bright/acc_orange/orange; LANDMARKS lift 1.34×.
  const SHELL = {
    hull_white: [[0.455, 0.435, 0.40], 0.62, 0.06],
    hull_warm: [[0.40, 0.36, 0.315], 0.66, 0.06],
    cryo_insul: [[0.46, 0.44, 0.415], 0.8, 0.2],
// steel railings: semi-mirror 0.86 threw clipped streaks; weathered galv 0.30/0.305/0.32, 0.74, 0.42.
    steel: [[0.30, 0.305, 0.32], 0.74, 0.42],
    alu_bright: [[0.335, 0.34, 0.355], 0.68, 0.5],
// acc_orange/orange: >70 % saturation albedos lowered to dust-faded vermilion (rover metalRed hue).
    acc_orange: [[0.468, 0.144, 0.032], 0.62, 0.12],
    orange: [[0.50, 0.155, 0.038], 0.6, 0.14],
  };
  const LANDMARKS = new Set(['habitat_dome', 'lander', 'astronaut']);
  for (const [mname, root] of Object.entries(models)) {
    if (!root || mname === 'rover' || mname === 'crystal') continue;
    const lift = LANDMARKS.has(mname) ? 1.34 : 1;
    root.traverse(o => {
      if (!o.isMesh) return;
      for (const mt of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
        const t = SHELL[mt.name];
        if (!t || !mt.color) continue;
        if (mt.emissive && mt.emissive.r + mt.emissive.g + mt.emissive.b > 0.05) continue;
        mt.color.setRGB(t[0][0] * lift, t[0][1] * lift, t[0][2] * lift);
        mt.roughness = t[1]; mt.metalness = t[2];
      }
    });
  }
// rover materials: metalRed → vermilion, rover_white → tan, solar_cell darker/rougher; deck plating and wings into base value band.
  {
    const r = models.rover;
    r?.traverse(o => {
      for (const mt of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
        switch (mt.name) {
          case 'metalRed': mt.color.setRGB(0.52, 0.135, 0.055); mt.roughness = 0.52; mt.metalness = 0.1; break;
          case 'metal': mt.color.setRGB(0.44, 0.435, 0.43); mt.roughness = 0.44; mt.metalness = 0.72; break;
          case 'metalDark': mt.color.setRGB(0.135, 0.13, 0.135); mt.roughness = 0.62; mt.metalness = 0.6; break;
          case 'rover_white': mt.color.setRGB(0.40, 0.385, 0.355); mt.roughness = 0.56; mt.metalness = 0.08; break;
          case 'rover_alu': mt.color.setRGB(0.395, 0.4, 0.415); mt.roughness = 0.42; mt.metalness = 0.85; break;
          case 'rover_hub': mt.color.setRGB(0.27, 0.255, 0.24); mt.roughness = 0.58; mt.metalness = 0.55; break;
          case 'solar_cell': mt.color.setRGB(0.019, 0.031, 0.072); mt.roughness = 0.34; mt.metalness = 0.3; break;
        }
      }
    });
  }
// overhead_crane: truss 0.26 neutral + trim in rover vermilion for tone separation from portal steel (crane-palette log).
  {
    const c = models.overhead_crane;
    c?.traverse(o => {
      for (const mt of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
        if (mt.name === 'overhead_crane') { mt.color.setRGB(0.26, 0.255, 0.25); mt.roughness = 0.62; mt.metalness = 0.45; }
        else if (mt.name === 'overhead_crane_trim') { mt.color.setRGB(0.468, 0.144, 0.032); mt.roughness = 0.62; mt.metalness = 0.12; }
      }
    });
  }
// Bake each template to one mesh per material (shared buffers), except keepsParts:
// crystal (spins), barrier_kit/beacon_kit/site_kit (child nodes cloned), rim_rock (rim_rock.js discs about node origins),
// starship_stack/sol_tower (bodies/prepareRing), sol_districts, pipe_kit.
  const keepsParts = new Set(['sol_districts', 'crystal', 'barrier_kit', 'rim_rock', 'starship_stack', 'sol_tower', 'beacon_kit', 'site_kit',
    'pipe_kit']);
// beacon_kit keeps its `lens` node (beacons[] clones it); starship_stack keeps `booster`/`ship` nodes (launch flies them apart).
// STACK_ENGINES = count of /^raptor_.+_bell[0-9]*$/ per body before merge (GLTFLoader strips '.', .001 → 001; vents/RCS not *_bell).
  const STACK_ENGINES = { booster: 0, upper: 0 };
  const BELLOF = /^raptor_.+_bell\d*$/;
  for (const [key, slot] of [['booster', 'booster'], ['ship', 'upper']]) {
    const body = models.starship_stack?.getObjectByName(key);
    if (body) {
      if (slot === 'booster') prepareRing(body);
      let bells = 0;
      body.traverse(o => { if (o.isMesh && BELLOF.test(o.name)) bells++; });
      STACK_ENGINES[slot] = bells;
      noMerge(body); mergeInto(body);
    }
  }
  for (const [name, root] of Object.entries(models)) {
    if (root && !keepsParts.has(name)) mergeInto(root);
  }
// Cloned packs already collapsed above; hand-built groups still need their own pass.
  const templateRoots = new Set();
// put uses heightAt (analytic, knows claimed lots/grade), not surfaceAt mesh (sampled before grading).
  const put = (name, x, z, s, ry, dy = -0.05, at) => {
    const o = cloneModel(models[name]);
    templateRoots.add(o);
    o.scale.setScalar(s);
    o.position.set(x, at !== undefined ? at : heightAt(x, z) + dy, z);
    o.rotation.y = ry || 0;
// put stamps rsbScope with placement name so traps are named (not looseN); disc partition unchanged.
    CUR.add(tagScope(o, `${name}@${x.toFixed(1)},${z.toFixed(1)}`)); return o;
  };
  const k = (name, x, z, ry, sc = 1) => put(name, x, z, S * sc, ry);

// site engineering: footprint ≥ GRADE_MIN (4.5) gets a graded footing via claimLot; smaller props are furniture on a deck.
  const GRADE_MIN = 4.5;
  const grade = (id, x, z, w, d, ry) => claimLot({ id: `${ZONE}:${id}`, x, z, w, d, ry });

// padMeshes: pad + marking decal re-site together.
  const padMeshes = [];
// PAD_DECK_Z = 0.30: pad driveable deck height; ring kerb steps up to 0.36.
  const PAD_DECK_Z = 0.30;
  const putDeck = (name, x, z, s, ry, bias = 0) => {
    const b = footOf(name);
// bias: how far the asset plinth is inset below its deck (no longer cancels slope).
    const lid = name === 'teleport_pad' ? `pad${padSeq}` : name;
    const foot = { w: b.w * s, d: b.d * s, ry: ry || 0 };
// Pads lay at deck height (−0.30·s) into a graded footing: plinth buries in apron, 6 cm kerb ring stays,
// 16 teeth (0.32 m, under 0.46 ride height) are driveable; old −0.08 left a 0.22–0.30 m invisible step.
    const seat = name === 'teleport_pad' ? -PAD_DECK_Z * s : bias;
    const y = grade(lid, x, z, foot.w, foot.d, foot.ry) + seat;
    const o = put(name, x, z, s, ry, 0, y);
// Pad discs answer to footing id (e.g. hub:pad0#0) instead of looseN; rsbScope = lid, rsbZone = ZONE.
    o.userData.rsbScope = lid;
    o.userData.rsbZone = ZONE;
    if (name === 'teleport_pad') {
      const d = new THREE.Mesh(padMarkGeo, padMarkMat(PAD_MARKS[padSeq % PAD_MARKS.length], 0x1a2b3d + padSeq * 7919));
      padSeq++;
      d.rotation.x = -Math.PI / 2;
      d.scale.setScalar(s);
      d.position.set(x, o.position.y + 0.366 * s, z);
      noMerge(d);
      G.add(d);
      padMeshes.push({ o, d, s, bias: seat, x, z, foot, zone: ZONE, lotId: `${ZONE}:${lid}` });
    }
    return o;
  };

// PAD_POST_RING = 2.42, PAD_POST_R = 0.11: three 0.16×0.16 m emitter posts (build_showcase.py:990) at −30° + i·120° (world) around each pad;
// siting blockers only, not colliders (solidify measures drawn geometry; a dupe would stop moving with the pad).
  const PAD_POST_RING = 2.42, PAD_POST_R = 0.11;
  const padPost = (p, i) => {
    const a = -Math.PI / 6 - p.foot.ry + i * (Math.PI * 2 / 3);
    return { x: p.x + Math.cos(a) * PAD_POST_RING * p.s, z: p.z + Math.sin(a) * PAD_POST_RING * p.s,
      r: PAD_POST_R, prop: `${p.zone}:pad-post` };
  };
// tightestAgainst: min gap to authored discs + every placed pad's 3 posts; `off` names the object.
  const tightestAgainst = (x, z, r) => {
    let gap = Infinity, off = null;
    for (const q of colliders) {
      if (q.floor !== undefined) continue;
      const g = Math.hypot(q.x - x, q.z - z) - q.r - r;
      if (g < gap) { gap = g; off = q; }
    }
    for (const p of padMeshes)
      for (let i = 0; i < 3; i++) {
        const q = padPost(p, i);
        const g = Math.hypot(q.x - x, q.z - z) - q.r - r;
        if (g < gap) { gap = g; off = q; }
      }
    return { gap, off };
  };

// PAD_MARKS: one static 512px canvas per pad (hazard rim, tyre scuffs, stencil label) at deck + 0.366·s.
  const PAD_MARKS = ['HUB 01', 'PAD ONE 02', 'SETTLE 03', 'INDUSTRY 04', 'COMMS 05', 'SCIENCE 06', 'ROVER 07'];
  let padSeq = 0;
// RETAINED RUNTIME PRIMITIVE — pad stencil decal: CircleGeometry(2.52, 64), flush decal, noMerge, no collider.
  const padMarkGeo = new THREE.CircleGeometry(2.52, 64);
  const padMarkMat = (label, seed) => {
    const cv = document.createElement('canvas');
    cv.width = cv.height = 512;
    const c = cv.getContext('2d');
    const rnd = mulberry32(seed);
    const CX = 256, CY = 256, RIM = 250, IN = 182;
    c.save();
    c.beginPath();
    c.arc(CX, CY, RIM, 0, 6.2832);
    c.arc(CX, CY, IN, 0, 6.2832);
    c.clip('evenodd');
    for (let i = 0; i < 24; i++) {
      const a0 = i / 24 * 6.2832;
      c.beginPath();
      c.arc(CX, CY, (RIM + IN) / 2, a0, a0 + 6.2832 / 24);
      c.lineWidth = RIM - IN;
      c.strokeStyle = i % 2 ? 'rgba(122,80,36,0.50)' : 'rgba(46,42,37,0.34)';
      c.stroke();
    }
    c.strokeStyle = 'rgba(34,30,26,0.30)';
    for (let i = 0; i < 9; i++) {
      const off = (i - 4) * 7;
      c.lineWidth = 3 + rnd() * 4;
      c.beginPath();
      c.moveTo(CX + off, CY + 252);
      c.quadraticCurveTo(CX + off * 1.7, CY + 120, CX + off * 0.4, CY - 252);
      c.stroke();
    }
    c.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 300; i++) {
      const a = rnd() * 6.2832, r = IN + rnd() * (RIM - IN);
      c.beginPath();
      c.arc(CX + Math.cos(a) * r, CY + Math.sin(a) * r, 1.1 + rnd() * 4.4, 0, 6.2832);
      c.fill();
    }
    c.globalCompositeOperation = 'source-over';
    c.strokeStyle = 'rgba(28,26,23,0.46)';
    c.lineWidth = 2.5;
    for (const r of [IN + 4, RIM - 4]) { c.beginPath(); c.arc(CX, CY, r, 0, 6.2832); c.stroke(); }
    c.fillStyle = 'rgba(30,28,25,0.5)';
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * 6.2832 + 0.26;
      c.beginPath();
      c.arc(CX + Math.cos(a) * 216, CY + Math.sin(a) * 216, 4.5, 0, 6.2832);
      c.fill();
    }
    c.font = '700 25px ui-monospace, monospace';
    c.textAlign = 'center';
    c.textBaseline = 'middle';
    c.fillStyle = 'rgba(212,204,186,0.44)';
    for (const k of [0, 3]) {
      c.save();
      c.translate(CX, CY);
      c.rotate(k * Math.PI);
      c.fillText(label, 0, -216);
      c.restore();
    }
    c.restore();
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshStandardMaterial({
      map: tex, transparent: true, depthWrite: false, roughness: 0.88, metalness: 0,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
    });
  };

// Rocks/crystals are modelled about their centre: sink by measured Box3 min.y (+ sink·scale).
  const seat = (o, sink = 0) => {
    o.updateMatrixWorld(true);
    o.position.y -= new THREE.Box3().setFromObject(o).min.y + sink * o.scale.x;
    return o;
  };

  const M = {
// M.dark/struct: painted steel 0x767068 / 0x8d867a (old 0x33302c was a hole against the sky).
    dark: new THREE.MeshStandardMaterial({ color: 0x767068, roughness: 0.62, metalness: 0.38 }),
    struct: new THREE.MeshStandardMaterial({ color: 0x8d867a, roughness: 0.5, metalness: 0.72 }),
    white: new THREE.MeshStandardMaterial({ color: 0xb3aa9c, roughness: 0.74, metalness: 0.08 }),
// concrete 0x6b655b: gate legs are cast concrete (white pylons clipped by day, glowed at night).
    concrete: new THREE.MeshStandardMaterial({ color: 0x6b655b, roughness: 0.95, metalness: 0.02 }),
    orange: new THREE.MeshStandardMaterial({ color: 0xe07a2a, roughness: 0.5, metalness: 0.3 }),
    hazard: new THREE.MeshStandardMaterial({ color: 0x9c4226, roughness: 0.78, metalness: 0.18 }),
    warmWin: new THREE.MeshStandardMaterial({ color: 0xffdca0, emissive: 0xffb050, emissiveIntensity: 1.6 }),
    beacon: new THREE.MeshStandardMaterial({ color: 0x3f1712, emissive: 0xff2010, emissiveIntensity: 4 }),
// goldLight/cyanLight: albedo is housing/glass, emissive carries colour; both join heroLights for day/night drive.
    goldLight: new THREE.MeshStandardMaterial({ color: 0x4a3316, emissive: 0xffb040, emissiveIntensity: 1.4 }),
    cyanLight: new THREE.MeshStandardMaterial({ color: 0x2b464e, emissive: 0x35c8e8, emissiveIntensity: 1.0 }),
// crystal: saturated dark teal 0x196766, emissive 0x36d8bd, roughness 0.16, metalness 0.22, flatShading.
    crystal: new THREE.MeshStandardMaterial({ color: 0x196766, emissive: 0x36d8bd, emissiveIntensity: 0.9, roughness: 0.16, metalness: 0.22, flatShading: true }),
// crystalRubble: rust-dark local scree 0x3d2a20 (flatShading).
    crystalRubble: new THREE.MeshStandardMaterial({ color: 0x3d2a20, roughness: 0.9, metalness: 0.16, flatShading: true }),
// drift sand uses terrain.js makeDriftMaterial (world-space ripple maps).
  };
// cyanLight.userData.dimDay = 0.10 (day floor); both materials join heroLights.
  M.cyanLight.userData.dimDay = 0.10;
  heroLights.push(M.goldLight, M.cyanLight);
// crystal onBeforeCompile: emissive ramps by facet-up normal (cross dFdx/dFdy of vViewPosition), not uniform — no UVs for emissiveMap;
// daylit facets get +vec3(0.014,0.204,0.178) and smoothstep(−0.15..0.85, facet·up) multiplier.
  M.crystal.onBeforeCompile = shader => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', `
      #include <emissivemap_fragment>
      vec3 rsbFacet = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));
      rsbFacet *= dot(rsbFacet, vViewPosition) > 0.0 ? -1.0 : 1.0;
      vec3 rsbUp = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
      // Keep daylit facets readable against red dust and paving.
      totalEmissiveRadiance += vec3(0.014,0.204,0.178);
      totalEmissiveRadiance *= 0.27 + 0.73 * smoothstep(-0.15, 0.85, dot(rsbFacet, rsbUp));
    `);
  };
// Crystal scree: 16 noisy icosahedron chips per crystal (chipGeo displaced once), random bearing/radius, Y-scaled 0.6–1.1, seated on heightAt;
// RETAINED RUNTIME PRIMITIVE — a baked pile cannot answer a deck cut after authoring.
  const chipGeo = new THREE.IcosahedronGeometry(1, 0);
  {
    const cp = chipGeo.attributes.position;
    for (let i = 0; i < cp.count; i++) {
      const k = 0.6 + vnoise(cp.getX(i) * 2.3 + 4, cp.getZ(i) * 2.3 + 7) * 0.85;
      cp.setXYZ(i, cp.getX(i) * k, cp.getY(i) * k * 0.62, cp.getZ(i) * k);
    }
    chipGeo.computeVertexNormals();
  }
  const screeRnd = mulberry32(0x5eed);
  const scree = (x, z, s, ry, parent, n = 16, mat = M.crystalRubble) => {
    const grp = new THREE.Group();
    grp.position.set(x, heightAt(x, z), z);
    grp.rotation.y = ry;
// Scree scatter radius (0.30–0.72)·s, densest at source.
    for (let i = 0; i < n; i++) {
      const a = screeRnd() * Math.PI * 2;
      const rad = (0.30 + screeRnd() * 0.42) * s;
      const dx = Math.cos(a) * rad, dz = Math.sin(a) * rad;
      const m = new THREE.Mesh(chipGeo, mat);
      const cs = (0.055 + screeRnd() * 0.10) * s;
      m.position.set(dx, heightAt(x + dx, z + dz) - heightAt(x, z) - cs * 0.35, dz);
      m.scale.set(cs, cs * (0.6 + screeRnd() * 0.5), cs);
      m.rotation.set(screeRnd() * 3, screeRnd() * 6.28, screeRnd() * 3);
      m.castShadow = true; m.receiveShadow = true;
      grp.add(m);
    }
    (parent || CUR).add(grp); return grp;
  };
  const colliders = [];
// oldTownRadius = 115.6: deterministic planning boundary (replaced by RIM ring below).
  const oldTownRadius = 115.6;
  const rimDiscs = radius => {
    const count = Math.ceil(Math.PI * 2 * radius / RIM.arc);
    return Array.from({length: count}, (_, k) => {
      const a = k / count * Math.PI * 2;
      return { x: +(Math.cos(a) * radius).toFixed(2), z: +(Math.sin(a) * radius).toFixed(2),
        r: RIM.disc, prop: `rim:border#${k}`, zone: 'rim' };
    });
  };
  const planningRing = rimDiscs(oldTownRadius);
  colliders.push(...planningRing);
// footprints: collision comes from the lot rectangle measured off geometry (or authored for arch/rotated gantry),
// covered by the fewest discs; props are drawn inside a scope (CUR), then endProp() dissolves it.
  let CUR = G;
  let ZONE = '?';                       // the district being composed; the audit's grouping key
// tagScope: stamps rsbScope/rsbZone at add time; solidify groups discs of one scope as one rigid body.
  const tagScope = (o, placed = null) => {
    if (o.userData.rsbScope === undefined) {
// A structure's own scope (CUR.name) outranks the placement name.
      o.userData.rsbScope = CUR === G ? (placed ?? null) : CUR.name;
      o.userData.rsbZone = ZONE;
    }
    return o;
  };
  const lots = [];
  const isDecal = m => m.isMesh && Math.abs(m.rotation.x + Math.PI / 2) < 0.02;
  const measured = () => {
    CUR.updateMatrixWorld(true);
    const b = new THREE.Box3(), t = new THREE.Box3();
    let n = 0;
    CUR.traverse(m => {
      if (!m.isMesh || isDecal(m) || !m.geometry) return;
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      t.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld);
      b.union(t); n++;
    });
    return n ? b : null;
  };
// lot(): rectangle → covering discs in world space; maxR caps disc radius.
  const lot = (id, cx, cz, w, d, ry = 0, maxR = 9) => {
    const cos = Math.cos(ry), sin = Math.sin(ry);
// lot outline shared on every disc (tools/disc-audit-probe.js reads it); discs carry share{hw,hd}.
    const outline = { cx, cz, hw: w / 2, hd: d / 2, ry };
    for (const p of coverDiscs(w, d, maxR)) {
      colliders.push({ x: cx + p.dx * cos + p.dz * sin, z: cz - p.dx * sin + p.dz * cos,
                       r: p.r, prop: `${ZONE}:${id}`, zone: ZONE, lot: outline,
// share: disc's half-sides along lot axes; bulge allowed is r − min(hw, hd).
                       share: { hw: p.hw, hd: p.hd } });
    }
// lots[] records ry (rotated containment needs it).
    lots.push({ id: `${ZONE}:${id}`, x: cx, z: cz, w: +w.toFixed(1), d: +d.toFixed(1), ry });
    return id;
  };
// tplBox/footOf: template XZ outline measured once per model, reused for every clone.
  const tplBox = new Map();
  const footOf = name => {
    let b = tplBox.get(name);
    if (!b) {
      const root = models[name];
      root.updateMatrixWorld(true);
      const t = new THREE.Box3().setFromObject(root);
      b = { w: t.max.x - t.min.x, d: t.max.z - t.min.z,
            cx: (t.min.x + t.max.x) / 2, cz: (t.min.z + t.max.z) / 2 };
      tplBox.set(name, b);
    }
    return b;
  };
// measuredSlot(name, s): footprint at absolute scale for k/put placements.
  const measuredSlot = (name, s) => {
    const b = footOf(name);
    return [b.w * s, b.d * s];
  };
// kSolid: place model + geometry-derived collision.
  const kSolid = (name, x, z, ry, sc = 1, id) => {
    putSolid(name, x, z, S * sc, ry, id);
  };
  const putSolid = (name, x, z, s, ry, id) => {
    const b = footOf(name);
    const keyed = id || name;
// One footing per collision id (e.g. hab-module); only footprints ≥ GRADE_MIN graded.
    const y = Math.min(b.w, b.d) * s >= GRADE_MIN
      ? grade(keyed, x, z, b.w * s, b.d * s, ry || 0)
      : undefined;
    put(name, x, z, s, ry, 0, y);
    lot(keyed, x, z, b.w * s, b.d * s, ry || 0);
    return id;
  };
// LAMP_BASE = [−0.114, 0.60, 0.61]: lamp.glb collision is its base drum (verts < 0.25 m), not the 2.04 m cross-arm.
  const LAMP_BASE = [-0.114, 0.60, 0.61];
// LAMP_CLEAR = CORRIDOR (2·BODY_R): two discs with no daylight form an inescapable crease.
  const LAMP_CLEAR = CORRIDOR;
// Wider post-vs-post bar (2·(MOUTH+BODY_R)) rejected: dropped ring lights, opened pockets.
  const lampDrum = (x, z, s, ry) => {
    const [ox, w, d] = LAMP_BASE, c = Math.cos(ry), si = Math.sin(ry);
    return discLayout(w * s, d * s, x + ox * s * c, z - ox * s * si, ry);
  };
// lampFits: lamp drawn only if its drum clears streets and tightestAgainst ≥ LAMP_CLEAR.
  const lampFits = (x, z, s, ry) => {
    for (const o of lampDrum(x, z, s, ry)) {
      if (streetEncroach(o.x, o.z, o.r) > 0) return false;
      if (tightestAgainst(o.x, o.z, o.r).gap < LAMP_CLEAR) return false;
    }
    return true;
  };
// putLamp: if blocked, slides ±0.5..2 m along run choosing widest gap; refuses if none.
  const drumGap = (x, z, s, ry) => {
    let worst = Infinity;
    for (const o of lampDrum(x, z, s, ry))
      worst = Math.min(worst, tightestAgainst(o.x, o.z, o.r).gap);
    return worst;
  };
  const lampSources = [];
  const putLamp = (id, x, z, s, ry, along = null) => {
    if (!lampFits(x, z, s, ry)) {
      let found = null, best = -Infinity;
// Slide capped at 2 m (1/8 avenue pitch): 8 m moved a lamp into the gate lane.
      if (along) {
        for (let n = 1; n <= 4; n++)
          for (const t of n % 2 ? [n * 0.5, -n * 0.5] : [-n * 0.5, n * 0.5]) {
            const cx = x + along[0] * t, cz = z + along[1] * t;
            if (!lampFits(cx, cz, s, ry)) continue;
            const g = drumGap(cx, cz, s, ry);
            if (g > best) { best = g; found = [cx, cz]; }
          }
      }
      if (!found) return false;
      x = found[0]; z = found[1];
    }
    const post = put('lamp', x, z, s, ry, 0);
    post.updateMatrixWorld(true);
// lens centre from exported fixture: point.y = lens.min.y − 0.115.
    const lens = new THREE.Box3();
    post.traverse(o => {
      if (o.material?.name === 'light_warm') lens.expandByObject(o);
    });
    if (!lens.isEmpty()) {
      const point = lens.getCenter(new THREE.Vector3());
      point.y = lens.min.y - 0.115;
      lampSources.push(point);
    }
    const [ox, w, d] = LAMP_BASE, c = Math.cos(ry), si = Math.sin(ry);
    lot(id, x + ox * s * c, z - ox * s * si, w * s, d * s, ry);
    return true;
  };
// small furniture sited by siteClear (nearest ground holding CORRIDOR, off carriageway).
  const offStreet = (x, z) => {
    let best = null, bd = Infinity;
    for (const s of STREETS) {
      const ex = s.b[0] - s.a[0], ez = s.b[1] - s.a[1];
      const ll = ex * ex + ez * ez || 1;
      const t = Math.max(0, Math.min(1, ((x - s.a[0]) * ex + (z - s.a[1]) * ez) / ll));
      const qx = s.a[0] + ex * t, qz = s.a[1] + ez * t, d = Math.hypot(x - qx, z - qz);
      if (d < bd) { bd = d; best = d > 1e-6 ? [x - qx, z - qz] : [-ez, ex]; }
    }
    return best;
  };
// corridorBreak: null = clear; else { escape, violation, rule, by }; escape from first offending disc.
  const corridorBreak = (x, z, w, d, ry, need = CORRIDOR) => {
    let escape = null, worst = null;
    const note = (v, rule, by) => { if (!worst || v > worst.violation) worst = { violation: v, rule, by }; };
    for (const p of discLayout(w, d, x, z, ry)) {
      const s = streetEncroach(p.x, p.z, p.r);
      if (s > 0) {
// 第一次违规决定去向，与旧实现一致。
        if (!escape) escape = offStreet(p.x, p.z);
        let sid = '?', bd = Infinity;
        for (const t of STREETS) {
          const ex = t.b[0] - t.a[0], ez = t.b[1] - t.a[1], ll = ex * ex + ez * ez || 1;
          const u = Math.max(0, Math.min(1, ((p.x - t.a[0]) * ex + (p.z - t.a[1]) * ez) / ll));
          const dd = Math.hypot(p.x - (t.a[0] + ex * u), p.z - (t.a[1] + ez * u));
          if (dd < bd) { bd = dd; sid = t.id; }
        }
        note(s, 'street', `street:${sid}`);
        continue;                       // 旧实现在街侵入处也不再看同盘的盘距，照抄
      }
      const { gap, off } = tightestAgainst(p.x, p.z, p.r);
      if (gap < need) {
        if (!escape) escape = [p.x - off.x, p.z - off.z];
        note(need - gap, 'gap', (off && (off.prop || off.name)) || 'disc');
      }
    }
    return escape ? { escape, ...worst } : null;
  };
// siteMisses ledger → auditPlan().misses (exposed via main.js plan).
  const siteMisses = [];
// who 仅用于点名，不参与判据；缺省为当前区。
  const siteClear = (x, z, w, d, ry = 0, reach = 9, need = CORRIDOR, who = null) => {
    const { at, miss } = siteWalk(x, z, reach, (cx, cz) => corridorBreak(cx, cz, w, d, ry, need));
    if (miss) siteMisses.push(siteMissEntry(x, z, miss, need, reach,
      who || ZONE, need === MOUTH_GAP ? 'MOUTH_GAP' : need === CORRIDOR ? 'CORRIDOR' : 'custom'));
    return at;
  };
// putClear: same for real-metre hero assets (s = absolute scale).
  const putClear = (name, x, z, ry, s = 1, id, reach = 9) => {
    const b = footOf(name);
    const [cx, cz] = siteClear(x, z, b.w * s, b.d * s, ry || 0, reach);
    putSolid(name, cx, cz, s, ry, id);
    return id;
  };
// pipeRun: touching segments (k = max(1, round(dist/len))), all sharing host id.
  const pipeRun = (id, x0, z0, x1, z1, sc, from = 0) => {
    const b = footOf('pipe_straight'), s = S * sc, len = b.d * s;
    const dx = x1 - x0, dz = z1 - z0, dist = Math.hypot(dx, dz);
    const k = Math.max(1, Math.round(dist / len));
    const ry = Math.atan2(dx, dz);
    for (let i = 0; i < k; i++) {
      const t = (i + 0.5) / k;
      kSolid('pipe_straight', x0 + dx * t, z0 + dz * t, ry, sc, `${id}#${from + i}`);
    }
    return k;
  };
// kClear: k-scale variant of putClear.
  const kClear = (name, x, z, ry, sc = 1, id, reach = 9) => {
    const b = footOf(name), s = S * sc;
    const [cx, cz] = siteClear(x, z, b.w * s, b.d * s, ry || 0, reach);
    putSolid(name, cx, cz, s, ry, id);
    return id;
  };
// MOUTH_GAP = 2·(MOUTH + BODY_R): thin furniture walked to ground holding MOUTH hull daylight;
// moved rather than refused (refusal leaves a hole in a run).
  const MOUTH_GAP = 2 * (MOUTH + BODY_R);
  const putMouth = (name, x, z, s, ry, dy = -0.05, reach = 14) => {
    const b = footOf(name);
    const [cx, cz] = siteClear(x, z, b.w * s, b.d * s, ry || 0, reach, MOUTH_GAP);
    put(name, cx, cz, s, ry, dy);
    return [cx, cz];
  };
  const kMouth = (name, x, z, ry, sc = 1, dy = -0.05) =>
    putMouth(name, x, z, S * sc, ry, dy);
// GANTRY_FEET: portal bay is driveable; collision only at 4 feet.
  const GANTRY_FEET = [[-5.6, -1.9], [5.6, -1.9], [-5.6, 1.9], [5.6, 1.9]];
// GANTRY_ENDS [[±5.89, 0, 1.72, 6.10]]: end racks measured from export (y up to 0.99); middle stays open.
  const GANTRY_ENDS = [[5.89, 0, 1.72, 6.10], [-5.89, 0, 1.72, 6.10]];
  const portal = (id, x, z, s, ry) => {
    beginProp(id);
    put('gantry_service', x, z, s, ry, 0);
    endProp({ legs: GANTRY_ENDS.map(([a, b, w, d]) => [a * s, b * s, w * s, d * s]), at: [x, z], ry });
  };
// carryOnPortal: scale from portal column line, elevation from host box top (no typed dy).
  const carryOnPortal = (id, name, hostName, x, z, s, ry) => {
    const host = new THREE.Box3().setFromObject(models[hostName]);
    const cr = new THREE.Box3().setFromObject(models[name]);
    const columnLine = Math.max(...GANTRY_FEET.map(([fx]) => Math.abs(fx)));
    const cs = (columnLine * s) / ((cr.max.x - cr.min.x) / 2);
    const top = heightAt(x, z) + host.max.y * s;
    beginProp(id);
    put(name, x, z, cs, ry, 0, top - cr.max.y * cs);
// carryOnPortal legs: [] — hook stays above rover roof; portal owns the feet.
    endProp({ legs: [], at: [x, z], ry });
  };
  const beginProp = id => { CUR = new THREE.Group(); CUR.name = id; G.add(CUR); return CUR; };
// endProp opts: w/d/ry override measurement; legs [[dx,dz,w,d],...] replaces it; platform = driveable deck.
  const endProp = (opts = {}) => {
    const id = CUR.name;
    const b = measured();
    if (opts.platform) {
      const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2;
      for (const p of coverDiscs(b.max.x - b.min.x, b.max.z - b.min.z)) {
        colliders.push({ x: cx + p.dx, z: cz + p.dz, r: p.r, prop: `${ZONE}:${id}`, zone: ZONE,
                         floor: opts.platform, top: opts.deck });
      }
      lots.push({ id: `${ZONE}:${id}`, x: cx, z: cz, w: +(b.max.x - b.min.x).toFixed(1), d: +(b.max.z - b.min.z).toFixed(1) });
    } else if (opts.legs) {
// legs are in prop-local metres, rotated by opts.ry around opts.at.
      const ox = opts.at ? opts.at[0] : 0, oz = opts.at ? opts.at[1] : 0;
      const c = Math.cos(opts.ry || 0), si = Math.sin(opts.ry || 0);
      for (const [i, [dx, dz, w, d]] of opts.legs.entries())
        lot(`${id}#${i}`, ox + dx * c + dz * si, oz - dx * si + dz * c, w, d, opts.ry);
    } else if (opts.w) {
      lot(id, opts.x ?? (b.min.x + b.max.x) / 2, opts.z ?? (b.min.z + b.max.z) / 2, opts.w, opts.d ?? opts.w, opts.ry);
    } else if (b) {
      lot(id, (b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2, b.max.x - b.min.x, b.max.z - b.min.z);
    }
    if (opts.expose) lots[lots.length - 1] = { ...lots[lots.length - 1], ...opts.expose };
    for (const c of [...CUR.children]) { tagScope(c); CUR.remove(c); G.add(c); }
    G.remove(CUR);
    CUR = G;
    return id;
  };
// auditPlan(): audit() + counts, zones, rimReport, padAudit, siteMisses.
  let rimReport = null;
  const auditPlan = () => {
    const a = audit(colliders.filter(c => c.floor === undefined)
      .map(c => ({ x: c.x, z: c.z, r: c.r, zone: c.zone, prop: c.prop, id: c.prop })));
    return { ...a, discs: colliders.length, lots: lots.length, zones: [...new Set(lots.map(l => l.id.split(':')[0]))],
             rim: rimReport, pads: padAudit.filter(p => p.room < 0 || p.rimRoom < 0 || p.road > 0).length, padItems: padAudit,
             misses: siteMisses };
  };
  const infoZones = [];
  const sparkPoints = [];
  const beacons = [];
// beaconAt: clone beacon_kit (scale s, sink 0.31·s), tagScope, push lens node to beacons.
  const beaconAt = (x, y, z, s) => {
    const kit = models.beacon_kit;
// Missing beacon_kit returns silently (prefer empty site over unfinished cylinder).
    if (!kit) return;
    const g = cloneModel(kit);
    g.position.set(x, y - 0.31 * s, z);
    g.scale.setScalar(s);
    G.add(tagScope(g, `beacon@${x.toFixed(1)},${z.toFixed(1)}`));
    const lens = g.getObjectByName('lens');
    if (lens) return beacons.push(lens);
    g.traverse(o => { if (o.isMesh && /beacon_lens/.test(o.material?.name || '')) beacons.push(o); });
  };
// kitAt/kitNode: clone named site_kit node by yaw; tagScope kit:<name>@x,z.
  const kitNode = (name) => models.site_kit?.getObjectByName(name);
  const kitAt = (name, x, y, z, ry = 0) => {
    const src = kitNode(name);
    if (!src) return null;
    const g = cloneModel(src);
    g.position.set(x, y, z);
    g.rotation.y = ry;
// Same reason as put: tagScope names the clone for the audit.
    G.add(tagScope(g, `kit:${name}@${x.toFixed(1)},${z.toFixed(1)}`));
    return g;
  };
// CC0 pipe kit (Poly Haven modular_industrial_pipes_01, 12 340 tris, real metres; retint via tools/retint_modular_industrial_pipes_01.py).
// pipeModule strips packing-sheet slot offsets; PIPE_K 1.55 puts ⌀0.32 m pipe (pipe02 authored ⌀0.208) per ground sample.
  const PIPE_K = 1.55;
  const pipeModule = short => {
    const src = models.pipe_kit?.getObjectByName(`modular_industrial_pipes_01_${short}`);
    if (!src?.isMesh) return null;
    const m = cloneModel(src);
    m.position.set(0, 0, 0);
    m.geometry.computeBoundingBox();
    const bb = m.geometry.boundingBox;
    return { m, len: bb.max.y - bb.min.y };   // every module is authored along its own +Y
  };
// ductRun: lay sections along host local +Z from `from` to `to`, one ground sample per end.
  const ductRun = (host, from, to) => {
    const capA = pipeModule('pipe05'), capB = pipeModule('pipe07'), straight = pipeModule('pipe02');
    if (!straight) return 0;
    const yaw = host.rotation.y, ground = lz =>
      heightAt(host.position.x + Math.sin(yaw) * lz, host.position.z + Math.cos(yaw) * lz);
    const seg = (mod, z0, z1) => {
      const h0 = ground(z0), h1 = ground(z1), dz = z1 - z0, dy = h1 - h0;
      const o = mod.m;
      o.position.set(0, (h0 + h1) / 2 - host.position.y, (z0 + z1) / 2);
// three T·R·S: rotation.x = atan2(dz, dy) carries module +Y onto chord; flat → π/2.
      o.rotation.x = Math.atan2(dz, dy);
      o.scale.set(PIPE_K, Math.hypot(dz, dy) / mod.len, PIPE_K);
      o.traverse(shade);
      host.add(o);
    };
    const la = capA ? capA.len * PIPE_K : 0, lb = capB ? capB.len * PIPE_K : 0;
    const inner = (to - from) - la - lb;
    if (!capA || !capB || inner <= 0.1) { seg(straight, from, to); return 1; }
// n = max(1, round(inner/(straight.len·PIPE_K))); each straight stretches ≤ half its length.
    const n = Math.max(1, Math.round(inner / (straight.len * PIPE_K))), each = inner / n;
    let z = from;
    seg(capA, z, z + la); z += la;
    for (let i = 0; i < n; i++) { seg(straight, z, z + each); z += each; }
    seg(capB, z, z + lb);
    return n + 2;
  };
  const lightStrips = [];
  const lightRings = [];
  const showBeamMats = [];
  const teleports = [];
  const padAudit = [];
  let showBeams = null;
// launchRig/shipGroup filled by LAUNCH district.
  let launchRig = null;
  let shipGroup = null;

  const zoneY = (zz) => heightAt(zz.pos[0], zz.pos[1]);

// ══════════ HUB — plaza, arch gate, flagpole, teleport ══════════
  {
    const [hx, hz] = ZONES.hub.pos;
    ZONE = 'hub';
    const deckBox = (o) => { o.updateMatrixWorld(true); return new THREE.Box3().setFromObject(o); };
    {
// Plaza slab gets a graded footing, lid on deck (old dais measured y 1.21 vs 0.60); flush paving skipped by solidify.
      const slab = k('platform_large', hx, hz, 0, 1.9);
      const laid = deckBox(slab);
      const thick = laid.max.y - laid.min.y;
      const deck = grade('plaza', hx, hz, laid.max.x - laid.min.x, laid.max.z - laid.min.z, 0);
      slab.position.y = deck - thick;
      const bb = deckBox(slab);
      const top = bb.max.y, x0 = bb.min.x + 0.55, x1 = bb.max.x - 0.55;
      const z0 = bb.min.z + 0.55, z1 = bb.max.z - 0.55;
      const cw = (x1 - x0) / 6, cd = (z1 - z0) / 6;
// One authored 20 m hub_plaza plate instead of 36 boxes; scaled to slab width + 1.1.
      const pave = cloneModel(models.hub_plaza);
      pave.scale.setScalar((x1 - x0 + 1.1) / 20);
      pave.position.set(hx, top, hz);
      pave.traverse(shade);
      G.add(pave);
// Landing disc: canvas ring + "H" + corner marks, CircleGeometry(3.48, 48) at top + 0.196.
      {
        const mark = new THREE.MeshStandardMaterial({
          map: (() => {
            const cv = document.createElement('canvas');
            cv.width = cv.height = 512;
            const c = cv.getContext('2d');
            c.clearRect(0, 0, 512, 512);
            c.strokeStyle = 'rgba(214,206,190,0.5)';
            c.lineWidth = 16;
            c.beginPath(); c.arc(256, 256, 176, 0, 6.2832); c.stroke();
            c.lineWidth = 26;
            c.strokeStyle = 'rgba(226,218,200,0.62)';
            c.beginPath(); c.arc(256, 256, 118, 0, 6.2832); c.stroke();
            c.font = '700 168px ui-sans-serif, sans-serif';
            c.textAlign = 'center'; c.textBaseline = 'middle';
            c.fillStyle = 'rgba(226,218,200,0.58)';
            c.fillText('H', 256, 262);
            const t = new THREE.CanvasTexture(cv);
            t.colorSpace = THREE.SRGBColorSpace;
            return t;
          })(),
          transparent: true, depthWrite: false, roughness: 0.88, metalness: 0,
          polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
        });
// RETAINED RUNTIME PRIMITIVE — deck stamp decal (canvas ring/H): polygonOffset −3, noMerge, no collider.
        const disc = new THREE.Mesh(new THREE.CircleGeometry(3.48, 48), mark);
        disc.rotation.x = -Math.PI / 2;
        disc.position.set(hx, top + 0.196, hz);
        noMerge(disc);
        G.add(disc);
      }
    }
// Service quad removed (no legal bay on plaza ring; 12 collider overlaps) — built at launch instead.
// Spaceport Gate 01: spaceport_gate.glb (pylons, box girder, catwalk) + canvas lettering on both faces (FrontSide, never mirrored).
    {
      beginProp('spaceport-gate');
      const gx = hx, gz = hz - 13.5;
      const gy = heightAt(gx, gz);
      const beamY = gy + 0.78 + 4 * 2.35;
      const gate = cloneModel(models.spaceport_gate);
      gate.position.set(gx, gy, gz);
      gate.traverse(shade);
      G.add(gate);
      {
        const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 200;
        const g = cv.getContext('2d');
        g.fillStyle = '#26241f'; g.fillRect(0, 0, 1024, 200);
        g.fillStyle = '#5c564c'; for (let i = 64; i < 1024; i += 128) g.fillRect(i, 0, 3, 200);
        g.strokeStyle = '#7d7365'; g.lineWidth = 6; g.strokeRect(3, 3, 1018, 194);
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillStyle = '#d8f6ff'; g.font = '700 88px ui-sans-serif, system-ui, sans-serif';
        g.fillText('RED STARBASE', 512, 74);
        g.fillStyle = '#f0a94f'; g.font = '600 40px ui-sans-serif, system-ui, sans-serif';
        g.fillText('星港一号 · SPACEPORT GATE 01', 512, 150);
        const tex = new THREE.CanvasTexture(cv);
        tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
        const face = new THREE.MeshStandardMaterial({
          map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.42,
          roughness: 0.52, metalness: 0.08, side: THREE.FrontSide,
        });
        for (const sgn of [-1, 1]) {
// RETAINED RUNTIME PRIMITIVE — lettering planes (12.6×1.86 m, emissiveMap 0.42), one per face; text stays canvas.
          const p = new THREE.Mesh(new THREE.PlaneGeometry(12.6, 1.86), face);
          p.position.set(gx, beamY + 1.4, gz + sgn * 1.34);
          p.rotation.y = sgn > 0 ? 0 : Math.PI;
          p.castShadow = false; p.receiveShadow = true; G.add(p);
        }
      }
// beaconAt(gx+9.6, beamY+6.4, gz, 1.3): lens ⌀0.39 matches old red ball ⌀0.42; only optic blinks.
      beaconAt(gx + 9.6, beamY + 6.4, gz, 1.3);
    }
    endProp({ legs: [[hx - 8.1, hz - 13.5, 4.3, 3.6], [hx + 8.1, hz - 13.5, 4.3, 3.6]] });
// gate-barrier-run: 18 barrier_kit post/bay clones (tools/blender/build_barriers.py) in one group (merged to one batch/material), seated per post height.
    const barRun = new THREE.Group();
    barRun.name = 'gate-barrier-run';
    G.add(barRun);
    const barPost = models.barrier_kit?.getObjectByName('post');
    const barBay = models.barrier_kit?.getObjectByName('bay');
    const barrier = (bx) => {
      const zs = [], ys = [];
      for (let i = 0; i <= 4; i++) { const z = hz - 21.0 + i * 2.16; zs.push(z); ys.push(heightAt(bx, z)); }
      for (let i = 0; i < zs.length; i++) {
        const p = cloneModel(barPost);
        p.position.set(bx, ys[i], zs[i]);
        p.traverse(shade);
        barRun.add(p);
      }
      for (let i = 0; i < zs.length - 1; i++) {
        const len = zs[i + 1] - zs[i];
        const z = (zs[i] + zs[i + 1]) * 0.5;
// each bay tilted between its two posts (atan2(dy, len)); no dune float/bury.
        const tilt = Math.atan2(ys[i] - ys[i + 1], len);
        const b = cloneModel(barBay);
        b.position.set(bx, (ys[i] + ys[i + 1]) * 0.5, z);
        b.rotation.x = tilt;
        b.traverse(shade);
        barRun.add(b);
      }
    };
    barrier(hx - 5.2); barrier(hx + 5.2);
// barriers carry gate leg ids spaceport-gate#0/#1 (own-structure crease is not a trap).
    lot('spaceport-gate#0', hx - 5.2, hz - 16.68, 0.36, 8.7);
    lot('spaceport-gate#1', hx + 5.2, hz - 16.68, 0.36, 8.7);
// flag_mast — one Blender asset (tools/blender/build_flagmast.py); 8 m, tallest plaza silhouette.
    const mastY = heightAt(hx + 5.5, hz + 4);
    put('flag_mast', hx + 5.5, hz + 4, 1, 0, 0);
    {
// Flag cloth solved in tools/blender/build_flag_cloth.py (gravity+wind frozen frame: droop/creases/wavelength);
// face texture (insignia, hem, hoist sleeve, sun-bleach) applied to loaded material; weave under a pixel, omitted.
      const flagTex = (() => {
        const cv = document.createElement('canvas');
        cv.width = 460; cv.height = 270;
        const c = cv.getContext('2d');
        const rnd = mulberry32(0xf1a9);
        c.fillStyle = '#a8391f';
        c.fillRect(0, 0, 460, 270);
        const gr = c.createLinearGradient(0, 0, 460, 0);
        gr.addColorStop(0, 'rgba(40,18,10,0.42)');
        gr.addColorStop(0.34, 'rgba(255,190,150,0.05)');
        gr.addColorStop(1, 'rgba(228,170,140,0.17)');
        c.fillStyle = gr;
        c.fillRect(0, 0, 460, 270);
        for (let x = 0; x < 460; x += 4) {
          c.fillStyle = `rgba(255,255,255,${(0.018 + rnd() * 0.02).toFixed(3)})`;
          c.fillRect(x, 0, 2, 270);
        }
        c.strokeStyle = 'rgba(228,214,190,0.32)';
        c.lineWidth = 3;
        c.setLineDash([9, 7]);
        c.strokeRect(30, 8, 422, 254);
        c.setLineDash([]);
        c.fillStyle = 'rgba(30,24,20,0.52)';
        c.fillRect(0, 0, 26, 270);
        c.save();
        c.translate(198, 135);
        c.fillStyle = 'rgba(232,222,204,0.90)';
        c.beginPath(); c.arc(0, 0, 62, 0, 6.2832); c.fill();
        c.fillStyle = '#6d2413';
        c.beginPath(); c.arc(6, -4, 46, 0, 6.2832); c.fill();
        c.strokeStyle = 'rgba(232,222,204,0.88)';
        c.lineWidth = 7;
        c.beginPath(); c.arc(0, 0, 84, -0.55, 2.1); c.stroke();
        c.fillStyle = 'rgba(232,222,204,0.88)';
        c.beginPath(); c.arc(Math.cos(2.1) * 84, Math.sin(2.1) * 84, 8, 0, 6.2832); c.fill();
        c.restore();
        for (let i = 0; i < 240; i++) {
          c.fillStyle = `rgba(214,176,132,${(0.05 + rnd() * 0.13).toFixed(3)})`;
          c.beginPath();
          c.arc(120 + rnd() * 340, rnd() * 270, 1 + rnd() * 5, 0, 6.2832);
          c.fill();
        }
        const t = new THREE.CanvasTexture(cv);
        t.colorSpace = THREE.SRGBColorSpace;
        return t;
      })();
// flag_cloth origin = halyard corner (opts out of recentring); hoist-top (hx+5.70, mastY+7.025), 0.20 m off pole axis.
// Solved sheet hangs 6.02°, leech 1.879 m, farthest hem 2.089 m (CLOTH run 10).
      const flag = put('flag_cloth', hx + 5.70, hz + 4, 1, 0, 0, mastY + 7.025);
      flag.traverse((o) => {
        if (!o.isMesh) return;
        for (const mt of (Array.isArray(o.material) ? o.material : [o.material])) {
          mt.map = flagTex;
          mt.needsUpdate = true;
        }
      });
    }
// hub pad authored at siting-pass spot (−6.77, +9.98, s 1.25): ring bearings measured against its keep-out first.
    putDeck('teleport_pad', hx - 6.77, hz + 9.98, 1.25, 0, -0.08);
    teleports.push({ key: 'hub', name: ZONES.hub.name, x: hx - 6.77, z: hz + 9.98 });
// service quad removed (no corridor legal); flagmast lot = measured ground extent 0.55×0.49 centred 30 mm off 16 cm pole axis.
    lot('flagmast', hx + 5.53, hz + 4, 0.55, 0.49);
    {
// FRONTAGES street fronts graded & placed before furniture (later lamps yield to storefronts).
      const levels = {};
      for (const spec of FRONTAGES) {
        ZONE = spec.zone;
        const { name, x, z, width, yaw } = spec;
        const y = grade(name, x, z, width, 5, yaw);
        levels[name] = y;
        const building = districtBuilding(models.sol_districts, spec);
        building.position.set(x,y,z);
        building.rotation.y = yaw;
        G.add(tagScope(building,name));
// include recessed airlocks/coolant sockets in footprint (depth 5.85 ice / 5.46 others; awnings clear).
        const depth = name === 'ice' ? 5.85 : 5.46;
        const dx = Math.sin(yaw), dz = Math.cos(yaw);
        const nose = name === 'ice' ? .16 : 0;
        lot(name,x+nose*dx,z+nose*dz,width+.09,depth,yaw,depth/2+.14);
// pool of light under transom
        lampSources.push(new THREE.Vector3(x+dx*2.65,y+3.46,z+dz*2.65));
      }
      ZONE = 'hub';
      const skywalk = connectPlaza(models.sol_districts, levels);
      G.add(tagScope(skywalk, 'skywalk'));
// underside passage light
      lampSources.push(skywalk.localToWorld(new THREE.Vector3(0,-.07,.84)));
// Hub lamp ring: arc BRIM 7 m, ARC 0.03π–0.97π, 4 posts at PITCH = 2·(MOUTH+BODY_R)+2·LAMP_R;
// bearings chosen greedily against taken drum centres (order-independent), pad keep-out PAD_KEEP = 3.15+0.43+2·BODY_R+LAMP_R;
// gate lamps outboard at ±10.5, z −19.5; no lamp in south lane.
      const LAMP_R = Math.hypot(LAMP_BASE[1], LAMP_BASE[2]) / 2 * 1.25;
      const BRIM = 7, ARC0 = 0.03 * Math.PI, ARC1 = 0.97 * Math.PI;
      const PITCH = 2 * (MOUTH + BODY_R) + 2 * LAMP_R;
// Pad rim measured 3.00/3.03 m (PAD_POST_RING·s); PAD_RIM 3.15, PAD_POST 0.43 from built scene.
      const hubPad = teleports.find(t => t.key === 'hub');
      const PAD_RIM = 3.15, PAD_POST = 0.43;
      const PAD_KEEP = PAD_RIM + PAD_POST + 2 * BODY_R + LAMP_R;
      const chosen = [];
      for (let i = 0; i < 4; i++) {
        let pick = null;
// ±0.035 rad steps out to ±13 (≈±27° / 3.3 m) around ideal bearing.
        for (let n = 0; n <= 13 && pick === null; n++)
          for (const sgn of n ? [1, -1] : [0]) {
            const a = ARC0 + i * (ARC1 - ARC0) / 3 + sgn * n * 0.035;
            if (a < ARC0 - 1e-9 || a > ARC1 + 1e-9) continue;
            const lx = hx + Math.cos(a) * BRIM, lz = hz + Math.sin(a) * BRIM;
// fast-travel keep-out: no drum within PAD_KEEP of hub pad.
            if (hubPad && Math.hypot(lx - hubPad.x, lz - hubPad.z) < PAD_KEEP) continue;
// beat checked between drum centres (0.114·s offset makes a 6.67 m site chord a 6.48 m drum pair).
            const here = lampDrum(lx, lz, 1.25, a)[0];
            if (chosen.some(c => Math.hypot(c.x - here.x, c.z - here.z) + 1e-9 < PITCH)) continue;
            if (!lampFits(lx, lz, 1.25, a)) continue;
            pick = [lx, lz, a, here]; break;
          }
        if (!pick) continue;
        chosen.push(pick[3]);
        putLamp(`lamp-ring-${i}`, pick[0], pick[1], 1.25, pick[2], null);
      }
      for (const sgn of [-1, 1]) {
// gate lamps outboard of pylons (x ±10.5, z −19.5).
        putLamp(`gate-lamp-${sgn}`, hx + sgn * 10.5, hz - 19.5, 1.15, sgn > 0 ? -1.57 : 1.57, [sgn, 0]);
      }
// pedestrian astronaut near pad (Mouth clear).
      putMouth('astronaut', hx + 3, hz + 6, 1, 2.4, -0.02);   // the Blender EMU: 1.85 m, real metres
    }
    infoZones.push({
      key: 'hub', pos: [hx, hz], r: 22, tag: 'RED STARBASE · CENTRAL PLAZA',
      name: '中央广场', params: ['基地心脏 · 六条路线在此交汇', '传送平台：驶上光圈即可跃迁', '按 M 打开全区地图'],
      fact: '每一个火星基地都从一块平地开始。这块平地是用 240 台自动推土机铺出来的。',
    });
  }

// ══════════ LAUNCH — pad, tower, starship & rocket stack ══════════
  {
    const [px, pz] = ZONES.launch.pos;
    const [ox, oz] = ZONES.hub.pos;                // the plaza the pad's feeder pillar feeds
    ZONE = 'launch';
// GLB launch mount is the only deck beneath the booster.
    {
// feeder-stand: platform_low (s 0.8) at (px+18, pz+7), deckTopY raycast; nearest spot clearing umbilical north foot 3.8 m.
      const [sx, sz] = [px + 18, pz + 7], ss = 0.8;
// deckTopY: raycast from above centre down (Box3 max.y is railing top).
      const deckTopY = (o) => {
        o.updateMatrixWorld(true);
        const b = new THREE.Box3().setFromObject(o);
        const rc = new THREE.Raycaster(
          new THREE.Vector3((b.min.x + b.max.x) / 2, b.max.y + 0.5, (b.min.z + b.max.z) / 2),
          new THREE.Vector3(0, -1, 0), 0, b.max.y - b.min.y + 1);
        const hit = rc.intersectObject(o, true)[0];
        return hit ? hit.point.y : b.max.y;
      };
      const dr = 0.4;
      beginProp('feeder-stand');
      const pl = k('platform_low', sx, sz, dr, ss);
      const floorY = deckTopY(pl);
      const onDeck = (name, dx, dz, s, ry) => {
// onDeck seats on surveyed floorY, not dy.
        const x = sx + dx * Math.cos(dr) + dz * Math.sin(dr);
        const z = sz - dx * Math.sin(dr) + dz * Math.cos(dr);
        return put(name, x, z, s, ry, floorY - heightAt(x, z));
      };
      onDeck('machine_wireless', -0.4, 0.25, S * 0.45, dr - 0.4);
// feeder_pillar cloned onto floorY, yawed at plaza (+π for exporter +Y→−Z).
      const [plx, plz] = [sx + 0.85 * Math.cos(dr) - 0.65 * Math.sin(dr),
                          sz - 0.85 * Math.sin(dr) - 0.65 * Math.cos(dr)];
      const pillar = cloneModel(models.feeder_pillar);
      pillar.position.set(plx, floorY, plz);              // its datum is the deck it grouts onto
// +π: exporter turns authored +Y face into app −Z (same as hazard_sign).
      pillar.rotation.y = Math.atan2(ox - plx, oz - plz) + Math.PI;
      pillar.traverse(shade);
      CUR.add(pillar);
      const df = footOf('platform_low');
      endProp({ w: df.w * S * ss, d: df.d * S * ss, x: sx, z: sz, ry: dr });
    }
// Pack colour pass: yellow → ochre 0.21/0.152/0.078; white/plastic → dusty grey-brown (deck darker); emissives untouched.
    for (const [mname, root] of Object.entries(models)) {
      if (!root || /^(starship_stack|sol_tower|sol_districts|crew_rover|optimus_bot|watch_deck|spaceport_gate|hub_plaza|reactor_tap|lox_stand|roadster|crystal|rover|lamp|habitat_dome|greenhouse|cryo_tank|lander|teleport_pad|beacon_kit)$/.test(mname)) continue;
      const deck = /^platform_/.test(mname);
// pipes: enamel steel 0.235/0.232/0.222, roughness 0.44, metalness 0.58.
      const pipe = /^pipe_/.test(mname);
      root.traverse(o => {
        if (!o.isMesh) return;
        for (const m of (Array.isArray(o.material) ? o.material : [o.material])) {
          if (!m.color || m.emissive && m.emissive.r + m.emissive.g + m.emissive.b > 0.05) continue;
          if (pipe) { m.color.setRGB(0.235, 0.232, 0.222); m.roughness = 0.44; m.metalness = 0.58; continue; }
          const { r, g, b } = m.color;
          if (r > 0.55 && g > 0.36 && b < 0.34 && r - b > 0.28) {
            m.color.setRGB(0.21, 0.152, 0.078);
            m.roughness = 0.86; m.metalness = 0.06;
          } else if (r > 0.58 && g > 0.55 && b > 0.5) {
            m.color.setRGB(deck ? 0.225 : 0.30, deck ? 0.198 : 0.275, deck ? 0.174 : 0.245);
            m.roughness = 0.9; m.metalness = deck ? 0.05 : 0.16;
          }
        }
      });
    }
// Launch mount perimeter marker: channel cast into deck (RingGeometry arcs trimmed to footing clear arcs).
    const py = zoneY(ZONES.launch);
// Strongback footing TW=11.40, TD=3.81 at (px−11, pz), RING_R=9.5; declared before furniture.
    const TW = 11.40, TD = 3.81, tx = px - 11, tz = pz;
    const RING_R = 9.5;
// Ring: cast frame 0.20 m wide at py+0.010 (flat RingGeometry arcs) + 0.060 m emitter kerb (CylinderGeometry arc)
// at py+0.040; arcs cut where strongback footing crosses (ARC_INSET 0.10/RING_R).
    const ringClearArcs = () => {
      const N = 2880;
      const inside = i => {
        const a = i / N * Math.PI * 2;
        return Math.abs(px + Math.cos(a) * RING_R - tx) < TW / 2 &&
               Math.abs(pz + Math.sin(a) * RING_R - tz) < TD / 2;
      };
// scan starts on a transition so a footing straddling 0 rad resolves as one gap.
      let from = -1;
      for (let i = 0; i < N; i++) if (inside(i) !== inside(i - 1)) { from = i; break; }
      if (from < 0) return inside(0) ? [] : [{ a0: 0, a1: Math.PI * 2 }];
      const arcs = [];
      let run = null;
      for (let k = 0; k <= N; k++) {
        const a = (from + k) / N * Math.PI * 2;
        if (!inside((from + k) % N)) (run ||= { a0: a, a1: a }).a1 = a;
        else if (run) { arcs.push(run); run = null; }
      }
      if (run) arcs.push(run);
      return arcs;
    };
// ARC_INSET = 0.10/RING_R trims half frame width from each arc end.
    const ARC_INSET = 0.10 / RING_R;
    const arcs = ringClearArcs()
      .map(({ a0, a1 }) => ({ a0: a0 + ARC_INSET, a1: a1 - ARC_INSET }))
      .filter(({ a0, a1 }) => a1 - a0 > 0);
    const channelMat = M.dark.clone();
    const lensMat = M.cyanLight.clone();
// lensMat clone: color 0x8b938e, emissive 0x4a8ba1; keeps dimDay 0.10; DoubleSide (inside view); heroLights + lightStrips.
    lensMat.color.setHex(0x8b938e); lensMat.emissive.setHex(0x4a8ba1);
    lensMat.side = THREE.DoubleSide;
    heroLights.push(lensMat);   // a clone escapes the deck-lamp registration; put it back
    lightStrips.push(lensMat);  // and keep it in the ship's light show, which strobes the pad's strips
    for (const { a0, a1 } of arcs) {
      const span = a1 - a0;
// one segment per 0.5 m of arc (min 6).
      const segs = Math.max(6, Math.round(span * RING_R / 0.5));
// RingGeometry fans from +x toward +y; rotation.x=π/2 maps theta to atan2(z, x).
      const band = (width, y, mat) => {
// RETAINED RUNTIME PRIMITIVE — painted arc band (RingGeometry, 200 mm wide, 10 mm above deck, segs runtime-derived); coplanar, no volume.
        const b = new THREE.Mesh(new THREE.RingGeometry(RING_R - width / 2, RING_R + width / 2, segs, 1, a0, span), mat);
        b.rotation.x = Math.PI / 2; b.position.set(px, y, pz); G.add(b);
      };
// Frame 10 mm proud + emitter face 60 mm (grazing sight line 5.7°: flat ribbon at 9.5 m is 0.39 px);
// RETAINED RUNTIME PRIMITIVE — kerb CylinderGeometry open arc (segs runtime, θ mirrored).
      band(0.20, py + 0.010, channelMat);
// CylinderGeometry angle is (sinθ, cosθ), bearings are (cos a, sin a): θ = π/2 − a (a0..a1 → π/2−a1..π/2−a0).
      const kerb = new THREE.Mesh(
        new THREE.CylinderGeometry(RING_R, RING_R, 0.060, segs, 1, true, Math.PI / 2 - a1, span), lensMat);
      kerb.position.set(px, py + 0.040, pz); G.add(kerb);
    }
// Flood lens positions from cloned flood_lens nodes (fallback [rx, py+0.18, rz]) feed beams.js.
    const floods = [];
// FLOOD_PITCH = 2π·RING_R/24 = 2.49 m; n = max(1, round(span·R/FLOOD_PITCH)); inset half pitch.
    const FLOOD_PITCH = 2 * Math.PI * RING_R / 24;
    for (const { a0, a1 } of arcs) {
      const span = a1 - a0;
      const n = Math.max(1, Math.round(span * RING_R / FLOOD_PITCH));
      for (let i = 0; i < n; i++) {
        const a = a0 + (i + 0.5) / n * span;
        const rx = px + Math.cos(a) * RING_R, rz = pz + Math.sin(a) * RING_R;
// kit lens faces local +z; aiming at pad axis takes ry = π/2 − a.
        const ry = Math.PI / 2 - a;
// lamp = kitAt('flood', rx, py, rz, ry); beam anchor from flood_lens node (fallback py+0.18).
        const fl = kitAt('flood', rx, py, rz, ry);
        const lens = fl?.getObjectByName('flood_lens');
        if (lens) {
          lens.updateWorldMatrix(true, false);
          const lv = new THREE.Vector3();
          lens.getWorldPosition(lv);
          floods.push([lv.x, lv.y, lv.z]);
        } else {
          floods.push([rx, py + 0.18, rz]);
        }
      }
    }

// SHIP_H=121, SHIP_R=4.5, STAGE_H=71; flight origin = underside of lowest bell; concrete datum 13 m below vehicle.
    const SHIP_H = 121, SHIP_R = 4.5, STAGE_H = 71;
    const ship = new THREE.Group();
    const stack = cloneModel(models['starship_stack']);
    stack.traverse(shade);
// stack nodes booster/ship must exist (throw otherwise); `upper` = node 'ship'; base.shipGroup is the pad mount.
    const booster = stack.getObjectByName('booster');
    const upper = stack.getObjectByName('ship');
    if (!booster || !upper) {
      throw new Error('starship_stack has no booster/ship nodes — rebuild tools/blender/build_starship.py');
    }
    ship.position.set(px, py + 13, pz);
    ship.add(stack);
    templateRoots.add(ship);
    launchRig = { stack, mount: ship, booster, upper,
      pad: [px, py, pz], y: py, h: SHIP_H, r: SHIP_R, seam: STAGE_H, engines: STACK_ENGINES, floods,
// rest: booster/upper rest offsets cloned before any animation.
      rest: { booster: booster.position.clone(), upper: upper.position.clone() } };
    G.add(ship); shipGroup = ship;
// rover-height swept outline = launch table base r 4.52; piers flare above.
    colliders.push({ x: px, z: pz, r: 4.52, prop: `${ZONE}:starship`, zone: ZONE });
    lots.push({ id: `${ZONE}:starship`, x: px, z: pz, w: 9.04, d: 9.04 });
    grade('chopstick-tower', tx, tz, TW, TD);
    const tower = put('sol_tower', tx, tz, 1, 0, 0, py);
    lot('chopstick-tower', tx - 0.572, tz - 0.168, 10.14, 3.48, 0, 2);
    bindTower(launchRig, tower);

// support gantries + FATO tanks around the pad
    {
      const sx = px + 6, sz = pz - 12, sy = heightAt(sx, sz);
// lox_stand at (px+6, pz−12): cryo drum in 4-leg cage, bund, transfer line with 2 trestles + terminal manifold.
      put('lox_stand', sx, sz, 1, 0, 0);
// lox-stand lot 2.45²: coverDiscs circumscribes to half-diagonal → 1.732 m holds bund 1.715 m / relief valve 1.729 m (was 3.5²).
      lot('lox-stand', sx, sz, 2.45, 2.45);
// lox drum_crate (putClear s=1, reach 4): measured drum_crate.glb (tools/blender/build_crate.py) footprint; 3 trestle feet + terminal discs (0.34²→r0.24, pad 1.15→r0.813).
// transfer line lowest vertex 3.945 m > rover 2.72 m mast ceiling, so ground under span stays open (no disc).
// lot ids keep lox-stand#n (same prop as stand).
      for (const [n, dx, dz, side] of [[1, -0.71, 1.42, 0.34], [2, -1.42, 2.83, 0.34],
                                       [3, -2.55, 5.10, 1.15]])
        lot(`lox-stand#${n}`, sx + dx, sz + dz, side, side);
// crate sited after trestle feet exist (placement order = clearance order).
      putClear('drum_crate', sx - 3.5, sz + 0.9, 0.5, 1, 'lox-drums', 4);
      sparkPoints.push({ x: sx, y: sy + 2.4, z: sz, rate: 0.22 });
    }
    kSolid('machine_generatorLarge', px - 8, pz - 10, 1.9, 0.35, 'pad-diesel');
// pad show beams (5 × 56 m)
    showBeams = new THREE.Group();
    showBeams.position.set(px, py, pz);
    for (let i = 0; i < 5; i++) {
      const a = i / 5 * Math.PI * 2 + 0.6;
      const bm = new THREE.Mesh(UNIT_BEAM, shaftMaterial([0x8fd4ff, 0xffb066, 0xc79cff, 0x8fffe0, 0xff9ab0][i], 0, 0.15));
// UNIT_BEAM unit shaft: scale (tipR, length, tipR).
      bm.scale.set(3.9, 56, 3.9);
      bm.position.set(Math.cos(a) * 13.5, 0.72, Math.sin(a) * 13.5);
      bm.rotation.z = -Math.cos(a) * 0.14;
      bm.rotation.x = Math.sin(a) * 0.14;
// frustumCulled=false: VS bends shaft past bounding sphere.
      bm.frustumCulled = false;
      showBeams.add(bm); showBeamMats.push(bm.material);
    }
    G.add(showBeams);
// teleport pad clear of blast ring
    putDeck('teleport_pad', px + 4, pz + 17, 1.1, 0, -0.08);
    teleports.push({ key: 'launch', name: ZONES.launch.name, x: px + 4, z: pz + 17 });

    infoZones.push({
      key: 'launch', pos: [px, pz], r: 34, tag: 'PAD ONE · ORBITAL LAUNCH MOUNT',
      name: '轨道发射台', params: ['星舰总高 121 m（不锈钢筒身 + 超重型一级）', '筷子塔高 146 m', '任务代号：RED STARBASE'],
      fact: '在火星，这座塔不只是点火台——它是回家的门票。完成任务链后回到观礼台看它喷火。',
      objective: '星舰总装塔 · 任务链终点的发射场',
    });
  }

// ══════════ HABITAT — two dwelling domes, a glasshouse, one real corridor ══════════
  {
    const [vx, vz] = ZONES.habitat.pos;
    ZONE = 'habitat';
// DOOR { dome:{ax:0,face:4.84}, glass:{ax:π/2,face:5.46} } from shipped GLB (tools/door_bearing.py):
// hatch at ry = β − ax, origin dropped back face·s so flange lands on corridor cap. CAP = 2.75, SPINE = vz − 8.
    const DOOR = {
// face re-measured on rebuilt asset: porch frame +Z 4.890, door leaf 4.700 (50 mm inset); old 5.07 was previous shell.
      dome:  { ax: 0,           face: 4.84 },   // airlock porch: yellow door and steps, on +Z
      glass: { ax: Math.PI / 2, face: 5.46 },   // people door in the +X gable; -X is the air handler
    };
    const CAP = 2.75;                            // corridor flange, measured from the link's origin
    const SPINE = vz - 8;                        // the pressure run, on the avenue side of the block
    const hatch = (key, name, cx, cz, β, s, id) => {
      const d = DOOR[key];
      putSolid(name, cx - Math.sin(β) * d.face * s, cz - Math.cos(β) * d.face * s, s, β - d.ax, id);
    };
// hab-module: hab_link + greenhouse + dome A share one collider id (joints are same-structure seams).
    putSolid('hab_link', vx, SPINE, 1, Math.PI / 2, 'hab-module');
    hatch('glass', 'greenhouse', vx - CAP, SPINE, Math.PI / 2, 1.25, 'hab-module');
    hatch('dome', 'habitat_dome', vx + CAP, SPINE, -Math.PI / 2, 1.1, 'hab-module');
// dome B: own airlock, faces south (π) toward avenue.
    putSolid('habitat_dome', vx + 13.5, vz + 14, 0.9, Math.PI, 'hab-domeB');
// hangar_roundA (no hatch, 15 m drum) = dry store/LOX drum at back of block, s = S·1.3.
    const drum = { x: vx - 8, z: vz + 14, s: S * 1.3 };
// drum sited by siteClear (reach 5) — nearest legal ground.
    {
      const b = footOf('hangar_roundA'), s = drum.s;
      const [hx2, hz2] = siteClear(drum.x, drum.z, b.w * s, b.d * s, 0, 5);
      drum.x = hx2; drum.z = hz2;
      putSolid('hangar_roundA', hx2, hz2, s, 0, 'hab-drum');
      drum.top = new THREE.Box3().setFromObject(CUR.children.at(-1)).max.y;
    }
// yard life: stairs (roof hatch), astronaut, pad — clear of colliders.
    k('stairs', drum.x + 5.2, drum.z - 4.2, Math.PI / 2);   // the drum's only way to its roof hatch
    put('astronaut', vx + 6, vz + 3, 1, -0.9, -0.02);
    putDeck('teleport_pad', vx + 16, vz + 2, 1.05, 0, -0.08);
    teleports.push({ key: 'habitat', name: ZONES.habitat.name, x: vx + 16, z: vz + 2 });

// beaconAt drum roof (s 1.6, Ø0.70 m) — night-side autopilot marker.
    beaconAt(drum.x, drum.top + 0.31 * 1.6, drum.z, 1.6);
    infoZones.push({
      key: 'habitat', pos: [vx, vz], r: 28, tag: 'SETTLEMENT · MODULE A-D',
      name: '火星生活舱区', params: ['加压体积 3×920 m³ · 连通走廊 5.5 m · 气闸 ×2', '干燥储存鼓 Ø15 m · LOX 转注 12 m³/h', '常驻 24 名工程师与植物学家'],
      fact: '暖光从舷窗透出来的时候，四亿公里外的家也不过如此。',
    });
  }

// ══════════ INDUSTRY — fab, cryo tanks, pipe racks + the leak skid ══════════
  {
    const [ix, iz] = ZONES.industry.pos;
    ZONE = 'industry';
// industry: heavy end (fab hangar, generator) off frontages; light masts/crates on street side.
    kSolid('hangar_largeA', ix - 6, iz + 6, 0.35, 0.35, 'fab-hall');
// machine_generatorLarge geometry ~10 m off its origin: placed by measured discs.
    kSolid('machine_generatorLarge', ix - 4.2, iz - 10.5, 1.0, 1.2, 'genset-a');
    kSolid('machine_generator', ix + 12, iz + 7, 2.6, 1.4, 'genset-b');
// portable_generator.glb disc r 0.50 (0.818×0.564 footprint); sited 7.98 m clear, yaw −1.57 faces dials to avenue.
    putSolid('portable_generator', ix - 15, iz - 6, 1.0, -1.57, 'portable-genset');
    kSolid('machine_wireless', ix - 14, iz + 14, 0.9, 1.1, 'yard-mast');
    portal('fab-substation', ix + 2, iz + 16, 0.86, 1.1);   // fab substation gantry, an open portal
// fab-crane: overhead_crane (12.49×4.00 m, hook y −3.91; tools/logs/scratch-crane-survey.mjs) rides gantry_service portal at (ix+2, iz+16) s 0.86.
    carryOnPortal('fab-crane', 'overhead_crane', 'gantry_service', ix + 2, iz + 16, 0.86, 1.1);
// cryo row: 3 cryo_tank at (ix+17, iz−14+6.5i), s 0.95, one id `cryo-farm`.
    for (let i = 0; i < 3; i++) {
      const tx = ix + 17, tz = iz - 14 + i * 6.5;
      putSolid('cryo_tank', tx, tz, 0.95, 0.5 + i, 'cryo-farm');
      sparkPoints.push({ x: tx, y: heightAt(tx, tz) + 1.8, z: tz - 1.6, rate: 0.45 + i * 0.1 });
    }
// cryo-farm pipeRun (ix+15,iz−7.5)→(ix+8.5,iz−7.5) s 0.9 (stops 2.87 m from genset).
    pipeRun('cryo-farm', ix + 15, iz - 7.5, ix + 8.5, iz - 7.5, 0.9);
    putSolid('drum_crate', ix - 13, iz + 6, 1.1, 2.0, 'drum-crate');   // crate of drums by the rail
// work rover kClear (reach 12) — measured collision.
    kClear('rover', ix - 1, iz + 3, 1.8, 1, 'work-rover', 12);
    putDeck('teleport_pad', ix - 3, iz + 20, 1.05, 0, -0.08);
    teleports.push({ key: 'industry', name: ZONES.industry.name, x: ix - 3, z: iz + 20 });
    infoZones.push({
      key: 'highbay', pos: [ix, iz], r: 26, tag: 'INDUSTRY · FAB & CRYO FARM',
      name: '工厂储罐区', params: ['总装车间净高 18 m', 'LOX/LCH4 低温储罐 ×3', '焊接机器人 96 台'],
      fact: '火星版的“工厂在门口”：推进剂在这里灌装，坏了的零件在这里重焊。',
    });
  }

// ── leak skid at LEAK_POS — the repair mission's focal point ──
  {
    const [mx, mz] = LEAK_POS;
    ZONE = 'leak';
// valve-housing at (mx+1, mz+6) s 0.8: 6 m up-slope holds ≥ 1.2 m daylight (solved on 0.5 m grid; tools/cdp-seam-drive.mjs).
    kSolid('machine_generator', mx + 1, mz + 6, 1.4, 0.8, 'valve-housing');
// bog-line pipeRun south-west (mx−4,mz−1.7)→(mx+1.5,mz−2.1) s 1 + pipe_corner; no stake cordon (2 posts need 6.5 m pitch,
// old 10-stake ring left a 3.04 m hole/fence trap). Warning carried by placard + hooded beacon at (mx+3.5, mz+7.5).
    pipeRun('bog-line', mx - 4, mz - 1.7, mx + 1.5, mz - 2.1, 1);
    k('pipe_corner', mx + 4.5, mz - 2.5, 2.4);
// hooded mast kitAt('mast') at (mx+3.5, mz+7.5) instead of 830 mm pin in apron.
    const bx2 = mx + 3.5, bz2 = mz + 7.5, by2 = heightAt(bx2, bz2);
    kitAt('mast', bx2, by2, bz2);
    beaconAt(bx2, by2 + 1.85, bz2, 1.8);
// placard at (mx+0.5, mz−5.4), aimed at nearest street centreline, +π so printed side faces road.
    const px0 = mx + 0.5, pz0 = mz - 5.4;
    let roadDist = 1e9, aimX = 20, aimZ = 6;
    for (const s of STREETS) {
      const ex = s.b[0] - s.a[0], ez = s.b[1] - s.a[1];
      const t = Math.max(0, Math.min(1, ((px0 - s.a[0]) * ex + (pz0 - s.a[1]) * ez) / (ex * ex + ez * ez)));
      const d = Math.hypot(px0 - (s.a[0] + ex * t), pz0 - (s.a[1] + ez * t));
      if (d < roadDist) { roadDist = d; aimX = s.a[0] + ex * t; aimZ = s.a[1] + ez * t; }
    }
    const bRy = Math.atan2(aimX - px0, aimZ - pz0) + Math.PI;
// board sited after aim (siteClear 2.24 span, 0.55 depth).
    const [bx, bz] = siteClear(px0, pz0, 2.24, 0.55, bRy);
    beginProp('leak-board');
    put('hazard_sign', bx, bz, 1, bRy, 0);
// leak-board legs: 3 discs of 0.62 m across 2.24 m (foot r must reach 0.438 to cover plate rim ±1.12; old 0.55 was 1 cm short → r 1.12 blanket).
    endProp({ legs: [[-0.72, 0, 0.62, 0.62], [0, 0, 0.62, 0.62], [0.72, 0, 0.62, 0.62]],
              at: [bx, bz], ry: bRy });
    infoZones.push({
      key: 'tanks', pos: [mx, mz], r: 12, tag: 'ALERT · PROPULSION LEAK',
      name: '推进剂泄漏点', params: ['BOG 回收管线 3 路 · 真空夹套', '按住交互键（键盘 E / 触屏「交互」）约 3 秒'],
      fact: '萨巴蒂尔反应器把 CO₂ 变成甲烷——泄漏的每一口都是回家的燃料。',
      objective: '靠近红色警报阀门组 · 按住交互键约 3 秒',
    });
  }

// ══════════ COMMS — dish knoll ══════════
  {
    const [cx2, cz2] = ZONES.comms.pos;
    ZONE = 'comms';
// comms: main ear (comm_dish s 1.24) centre; satelliteDish b/c/d, array-mast, portal, listening-post, astronaut, pad.
    putSolid('comm_dish', cx2 - 1, cz2 - 1, 1.24, 2.25, 'main-ear');
    kSolid('satelliteDish', cx2 + 10, cz2 - 9, 1.2, 0.85, 'dish-b');
    kSolid('satelliteDish', cx2 + 2, cz2 + 13, 2.9, 0.7, 'dish-c');
// dish-d moved from plaza to (cx2−15, cz2−5) s 0.9, bearing WSW; 15.8 m from zone centre.
    kSolid('satelliteDish', cx2 - 15, cz2 - 5, 2.6, 0.9, 'dish-d');
    kSolid('machine_wireless', cx2 - 12, cz2 + 4, 0.5, 1.1, 'array-mast');
    portal('array-feed', cx2 + 17, cz2 - 3, 0.78, 0.9);   // array feed portal, clear of the dish rim
    kSolid('hangar_smallA', cx2 - 12, cz2 + 14, 2.4, 0.9, 'listening-post');
    put('astronaut', cx2 - 4, cz2 + 7, 1, 2.6, -0.02);       // whoever is on shift, listening to Earth
    putDeck('teleport_pad', cx2 - 9, cz2 - 8, 1.0, 0, -0.08);
    teleports.push({ key: 'comms', name: ZONES.comms.name, x: cx2 - 9, z: cz2 - 8 });
    const mast = kitAt('mast', cx2 - 6.0, heightAt(cx2-6,cz2-1), cz2-1);
    const mastTop = new THREE.Box3().setFromObject(mast).max.y;
    beaconAt(cx2-6, mastTop + 0.31 * 1.25, cz2-1, 1.25);
    infoZones.push({
      key: 'comms', pos: [cx2, cz2], r: 22, tag: 'DEEP SPACE NETWORK · NODE M1',
      name: '通讯阵列', params: ['主碟 7.3 m · X 波段', '与地球单程时延 4–24 分钟', '日出日落各一次全星通联'],
      fact: '和地球说话要等二十分钟回音。所以基地里的人，早就学会了自己解决问题。',
    });
  }

// ══════════ SCIENCE — crystal grove & field lab ══════════
  {
    const [sx, sz] = ZONES.science.pos;
    ZONE = 'science';
// anomaly-07 crystal grove (s 2.6) + scree
    const big = seat(put('crystal', sx - 2, sz - 3, 2.6, 0.5, 0.6), 0.5);
    big.traverse(o => { if (o.isMesh) o.material = M.crystal; });
    scree(sx - 2, sz - 3, 6.2, 0.7);
// crystal lot measuredSlot (s 2.6); scree is drive-over.
    {
      const [aw, ad] = measuredSlot('crystal', 2.6);
      lot('anomaly-07', sx - 2, sz - 3, aw, ad);
    }
    for (const [dx, dz, cs] of [[7, 4, 1.05], [-9, 5, 0.8], [3, 9, 0.62], [-5, -9, 0.9]]) {
// shards: siteClear each, measuredSlot, seat, scree, lot.
      const [sw2, sd2] = measuredSlot('crystal', cs);
      const [pxx, pzz] = siteClear(sx + dx, sz + dz, sw2, sd2, dx * dz, 6);
      const c = seat(put('crystal', pxx, pzz, cs, dx * dz, cs * 0.34), 0.22);
      c.traverse(o => { if (o.isMesh) o.material = M.crystal; });
      scree(pxx, pzz, cs * 2.0, dx + dz);
      lot(`shard-${dx}${dz}`, pxx, pzz, sw2, sd2, dx * dz);
    }
    kClear('craft_speederA', sx - 11, sz - 2, 1.1, 0.5, 'field-speeder');
    putDeck('teleport_pad', sx + 4, sz + 10, 1.0, 0, -0.08);
    teleports.push({ key: 'science', name: ZONES.science.name, x: sx + 4, z: sz + 10 });
    infoZones.push({
      key: 'science', pos: [sx, sz], r: 20, tag: 'FIELD SCIENCE · ANOMALY 07',
      name: '晶体科研区', params: ['撞击玻璃 / 层状硅酸盐 / 橄榄石', '大晶体形成年代：约 37 亿年前', '样本驾驶驶近即可自动采集'],
      fact: '每块岩石都是一页未读的书。好奇号在盖尔坑读了十年。',
    });
  }

// ══════════ MOTOR POOL — the crew-rover bay and the robots that service it ══════════
  {
    const [mx, mz] = ZONES.motor.pos;
    ZONE = 'motor';
// motor pool: portal 'rover-bay' (s 0.92, ry π/2); apron ground = heightAt.
    portal('rover-bay', mx - 0.6, mz - 5.2, 0.92, Math.PI / 2);
    const pit = (x, z) => heightAt(x, z);

// pad laid FIRST: putDeck registers padMeshes immediately (posts on 2.42·s ring are siting blockers);
// otherwise posts invisible to earlier siting → two motor-pool creases (rescued 2/56).
    putDeck('teleport_pad', mx + 1.5, mz + 8.5, 1.05, 0, -0.08);
    const motorPad = padMeshes[padMeshes.length - 1];
    teleports.push({ key: 'motor', name: ZONES.motor.name, x: motorPad.x, z: motorPad.z });

// crew rover parked outside portal on platform_low cradle (lot 4.1×2.44, ry0 = π/2); bay posts only 3.4 m apart.
    const ry0 = Math.PI / 2;
    const [rx, rz] = siteClear(mx - 0.6, mz + 3.4, 4.1, 2.44, ry0, 7);
    const cradle = putDeck('platform_low', rx, rz, 1.4, ry0, -0.1);
    const cradleTop = new THREE.Box3().setFromObject(cradle).max.y;
    const rover = cloneModel(models.crew_rover);
    rover.position.set(rx, cradleTop + 0.02, rz);
    rover.rotation.y = ry0;
    rover.traverse(shade);
    G.add(rover);
// crew-rover lot: 4.1 (local X length) × 2.44, ry0 = π/2; swapping strung discs across hull.
    lot('crew-rover', rx, rz, 4.1, 2.44, ry0);
// cradle kitAt ×2 on cradleTop.
    for (const dx of [-1.2, 1.2]) kitAt('cradle', rx + dx, cradleTop, rz, ry0);

// two optimus bots: sited via siteClear, kitAt cover ring, sparkPoint.
    for (const [i, [bx0, bz0, turn]] of [[mx - 3.9, mz - 3.4, 2.3], [mx + 4.2, mz + 1.6, -1.1]].entries()) {
      const [bx, bz] = siteClear(bx0, bz0, 0.62, 0.62);
      const bot = cloneModel(models.optimus_bot);
      bot.position.set(bx, pit(bx, bz), bz);
      bot.rotation.y = turn;
      bot.traverse(shade);
      G.add(bot);
      lot(`optimus-0${i + 1}`, bx, bz, 0.62, 0.62);
// kitAt cover ring + sparkPoint under bot.
      kitAt('cover', bx, pit(bx, bz), bz);
      sparkPoints.push({ x: bx, y: pit(bx, bz) + 0.9, z: bz - 0.2, rate: 0.12 });
    }

// pit: charge-mast, pit-desk, lubricant-drums sited by kClear/putClear.
    kClear('machine_wireless', mx + 6.5, mz - 2.5, 0, 1.15, 'charge-mast');
    kClear('desk_computer', mx + 1.6, mz + 6.8, 0.6, 1.5, 'pit-desk');
    putClear('drum_crate', mx + 5.6, mz + 4.2, 1.2, 1.28, 'lubricant-drums');
// craft_speederA utility: S·0.45 (model 2.0×2.1 × 3.5·0.45 ≈ 3.2 m), measuredSlot + siteClear + lot.
    const [usw, usd] = measuredSlot('craft_speederA', S * 0.45);
    const [ux2, uz2] = siteClear(mx - 6.4, mz + 1.4, usw, usd, 1.1);
    k('craft_speederA', ux2, uz2, 1.1, 0.45);
    lot('utility-speeder', ux2, uz2, usw, usd, 1.1);
    for (const [dx, dz] of [[-2.5, 0.5], [-1, 1.5], [0.5, 2.5]]) {
      const cx2 = mx + dx, cz2 = mz + dz;
      kitAt('cone', cx2, pit(cx2, cz2), cz2);
    }
    infoZones.push({
      key: 'motor', pos: [mx, mz], r: 22, tag: 'MOTOR POOL · CREW ROVER BAY',
      name: '载人车车库', params: ['载人火星车 ×1（加压舱 2.4 m³）', 'Optimus 作业机器人 ×2', '舱外活动最远行程 12 km'],
      fact: '车轮能到的地方不需要火箭。一辆载人火星车就是一座会移动的加压舱。',
    });
  }

// ══════════ WATCH DECK — the grandstand for the launch ══════════
  {
    const [wx, wz] = ZONES.watch.pos;
    ZONE = 'watch';
    const [lpx, lpz] = ZONES.launch.pos;
// face = atan2(lpx − wx, lpz − wz); back = face + π.
    const face = Math.atan2(lpx - wx, lpz - wz);
    const back = face + Math.PI;
// plinth circular radius 8.56 m × deckScale 0.615 = 5.263; grade lot is square 2r.
    const deckScale = 0.615;
    const radius = 8.56 * deckScale;
    const wy = grade('watch-deck', wx, wz, radius * 2, radius * 2, 0);
    const deckTop = wy + 1.08 * deckScale;
// watch_deck: one Blender asset (270 parts, 11 buffers), scale 0.615, datum = pad under drum.
    const deck = cloneModel(models.watch_deck);
    deck.position.set(wx, wy, wz);          // the asset's own datum is the pad under the drum
    deck.scale.setScalar(deckScale);
    deck.rotation.y = face;                 // its local +Y is the pad
// rsbScope = 'watch-deck' so audit names it; collider r = radius; lots 2r².
    deck.userData.rsbScope = 'watch-deck';
    deck.userData.rsbZone = ZONE;
    deck.traverse(shade);
    G.add(deck);
    colliders.push({ x: wx, z: wz, r: radius, prop: 'watch:watch-deck', zone: 'watch' });
    lots.push({ id: 'watch:watch-deck', x: wx, z: wz, w: radius*2, d: radius*2 });
    const boardX = wx + Math.sin(back - 1.28) * 5.4 * deckScale;
    const boardZ = wz + Math.cos(back - 1.28) * 5.4 * deckScale;
// telemetry_board clone at local (5.4·deckScale off back−1.28), rotation faces deck centre (+π).
    const board = cloneModel(models.telemetry_board);
    board.scale.setScalar(deckScale);
    board.position.set(boardX, deckTop, boardZ);   // its own datum is the deck surface it bolts to
// +π: exporter +Y face → app −Z (same as hazard_sign).
    board.rotation.y = Math.atan2(wx - boardX, wz - boardZ) + Math.PI;
    board.traverse(shade);
// RETAINED RUNTIME PRIMITIVE — flight display screenTex (live CanvasTexture, aperture cut at z 2.69, floor y 0.02 → app z −0.02;
// glass 15 mm proud); screenMesh 3.2×1.55 m at (0, 2.69, −0.035), ry π.
    const screenTex = (() => {
      const cv = document.createElement('canvas'); cv.width = 512; cv.height = 288;
      const c = cv.getContext('2d');
      c.fillStyle = '#071019'; c.fillRect(0, 0, 512, 288);
      c.strokeStyle = 'rgba(88,180,214,0.15)'; c.lineWidth = 1;
      for (let x = 0; x <= 512; x += 32) { c.beginPath(); c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, 288); c.stroke(); }
      for (let y = 0; y <= 288; y += 32) { c.beginPath(); c.moveTo(0, y + 0.5); c.lineTo(512, y + 0.5); c.stroke(); }
      c.strokeStyle = '#ffb04a'; c.lineWidth = 4; c.beginPath();
      for (let i = 0; i <= 64; i++) {
        const t = i / 64, x = 34 + t * 250, y = 252 - Math.pow(t, 1.6) * 196;
        i ? c.lineTo(x, y) : c.moveTo(x, y);
      }
      c.stroke();
      c.fillStyle = '#7fe3ff'; c.beginPath(); c.arc(284, 60, 6, 0, 7); c.fill();
      c.strokeStyle = 'rgba(127,227,255,0.35)'; c.lineWidth = 2;
      c.beginPath(); c.moveTo(34, 252); c.lineTo(300, 252); c.stroke();
      c.font = 'bold 52px ui-monospace, monospace'; c.fillStyle = '#e9f6ff';
      c.fillText('T-00:04:12', 34, 58);
      c.font = 'bold 19px ui-monospace, monospace'; c.fillStyle = '#69c8e6';
      c.fillText('PAD ONE  ·  WINDOW NOMINAL', 34, 88);
      [0.72, 0.44, 0.88, 0.31, 0.63, 0.52].forEach((v, i) => {
        const x = 322 + i * 29;
        c.fillStyle = v > 0.8 ? '#ff7a5c' : '#3fd9ff';
        c.fillRect(x, 252 - v * 132, 17, v * 132);
        c.fillStyle = 'rgba(159,182,196,0.9)';
        c.fillRect(x, 256, 17, 3);
      });
      c.fillStyle = '#8fa8b6'; c.font = '15px ui-monospace, monospace';
      c.fillText('Δv  PWR  LOX  RP   ATT  RNG', 320, 278);
      const t = new THREE.CanvasTexture(cv);
      t.colorSpace = THREE.SRGBColorSpace;
      return t;
    })();
    const screenMat = new THREE.MeshStandardMaterial({
      map: screenTex, emissiveMap: screenTex, emissive: 0xffffff, emissiveIntensity: 1.05,
      roughness: 0.34, metalness: 0,
    });
// RETAINED RUNTIME PRIMITIVE — display aperture plane (screenMesh); live texture, cannot bake (tools/primitive_census.mjs marker).
    const screenMesh = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 1.55), screenMat);
    screenMesh.position.set(0, 2.69, -0.035);
    screenMesh.rotation.y = Math.PI;
    board.add(screenMesh);
    G.add(board);

    infoZones.push({
      key: 'watch', pos: [wx, wz], r: 20, tag: 'VIEWING DECK · SAFE DIST 60 m',
      name: '发射观礼台', params: ['视角方位直指 PAD ONE', '点火后 60 m 处会感到大气的轻推'],
      fact: '任务完成后回到这里——星舰点火时，火星的大气会把你轻轻推回座椅。',
      objective: '等待发射窗口 · 完成任务线后自动点火',
    });
  }

// ══════════ NIGHT HILL — scope + lantern ring on the rim ══════════
  {
    const [nx, nz] = ZONES.night.pos;
    ZONE = 'night';
    putSolid('habitat_dome', nx + 6, nz - 4, 0.7, 1.7, 'dome');
// telescope lot 1.0² (was r 1.6 armour); registered before lanterns (placement order = clearance order).
    lot('telescope', nx - 7, nz - 6, 1.0, 1.0);
// 6 lanterns on r 11.5 arc angle 2.4..5.0, skip within 5.4 m of telescope.
    for (let i = 0; i < 6; i++) {
      const a = i / 5 * 2.6 + 2.4;
      const lx = nx + Math.cos(a) * 11.5, lz = nz + Math.sin(a) * 11.5;
      if (Math.hypot(lx - (nx - 7), lz - (nz - 6)) < 5.4) continue;
      putLamp(`lantern-${i}`, lx, lz, 1.3, a, [-Math.sin(a), Math.cos(a)]);
    }
// telescope.glb clone at (nx−7, nz−6), elevation 40° baked, faces app −Z (no rotation).
    const tel = cloneModel(models.telescope);
    if (tel) {
      tel.position.set(nx - 7, heightAt(nx - 7, nz - 6), nz - 6);
      G.add(tel);
    }
    infoZones.push({
      key: 'night', pos: [nx, nz], r: 18, tag: 'OBSERVATION HILL',
      name: '夜空观赏丘', params: ['夜晚：按 N 快进到午夜', '灯光秀：夜晚靠近星舰按 E'],
      fact: '火星的夜晚没有光污染。银河像一道旧伤疤横贯天顶，地球只是其中一颗不特别亮的星。',
    });
  }

// ══════════ WRECK FIELD — the Dawn-7 freight lander ══════════
  let wreckPos = null;
  {
    const [yx, yz] = ZONES.storm.pos;
    ZONE = 'storm';
    const wy2 = heightAt(yx, yz);
    wreckPos = new THREE.Vector3(yx, wy2, yz);
    const w = put('lander', yx, yz, 1.15, 0.6, 0.45);
    w.rotation.z = 1.45; w.rotation.x = 0.25;         // down on its side
    lot('dawn7', yx, yz, 10, 10);
    {
// rescue craft_speederA s S·0.55 at siteClear(yx−8, yz+8); lot rescue-speeder.
      const [rsw, rsd] = measuredSlot('craft_speederA', S * 0.55);
      const [rx, rz] = siteClear(yx - 8, yz + 8, rsw, rsd, 0.9);
      k('craft_speederA', rx, rz, 0.9, 0.55);
      lot('rescue-speeder', rx, rz, rsw, rsd, 0.9);
    }
    kitAt('mast_tall', yx - 8, wy2, yz - 7);
// beaconAt on mast_tall flange: wy2 + 5.80 + 0.31·2.2, s 2.2.
    beaconAt(yx - 8, wy2 + 5.80 + 0.31 * 2.2, yz - 7, 2.2);

    infoZones.push({
      key: 'storm', pos: [yx, yz], r: 24, tag: 'HAZARD ZONE · AEOLIS FIELD',
      name: '残骸场 · 货运飞船“黎明号”', params: ['上次事件：全球性沙尘暴 Sol 388', '太阳能板蒙尘之后，机遇号也这样安静下来'],
      fact: '火星的沙尘暴可以持续数月、覆盖整个星球。驶近时按 N 到午夜再来看它，灯笼会替你先亮着。',
    });
  }

// ══════════ ROADSTER easter egg ══════════
  {
    const [rx, rz] = ZONES.roadster.pos;
// roadster easter egg at ZONES.roadster, s 1, ry 2.55; lot 2.4×5.0.
    const car = put('roadster', rx, rz, 1, 2.55, 0);
    lot('roadster', rx, rz, 2.4, 5.0, 2.55);
    infoZones.push({
      key: 'roadster', pos: [rx, rz], r: 12, tag: 'EASTER EGG · DO NOT TOUCH',
      name: '隐藏彩蛋：午夜公路', params: ['2018 年发射 · 飞行 8 年后迫降火星', '乘客：Starman'],
      fact: '“Don’t Panic.” —— 他终于到站了。',
    });
  }

// ══════════ SAMPLES — mineral sites a front rewrites ══════════
// 9 sites (0..5 visible, 6..8 masked); rand = mulberry32(1234), anchors/order stable.
  const samples = [];
  {
    const rand = mulberry32(1234);
    const SITES = [
      [86, 60], [-80, 66], [95, -30], [-30, 95], [35, -92], [-90, -35],
      [-46, -86], [-100, 14], [44, 92],   // masked: they surface where the wind takes, not where we hid them
    ];
// onVerge keeps site IDs/survey order stable beyond old street ends (|v| > 90).
    const onVerge = v => {
      const offset = Math.abs(v) - 30;
      return Math.abs(offset) < 10 ? Math.sign(v) * (offset < 0 ? 20 : 40) : v;
    };
// nearZone = closest named ZONES entry (no compass bearing).
    const nearZone = (x, z) => Object.values(ZONES).filter(zz => zz.name)
      .reduce((a, zz) => Math.hypot(x - zz.pos[0], z - zz.pos[1]) < Math.hypot(x - a.pos[0], z - a.pos[1]) ? zz : a);
// driftRnd = mulberry32(0xd11f) private stream; drift geo authored in metres for main.js sand ledger growth (not GLB); makeDriftMaterial from terrain.js.
    const driftRnd = mulberry32(0xd11f);   // its own stream: the audited site anchors cannot move
// APRON = 1.34, SKIRT = 0.92: skirt stays buried at every cover level (0.55 gave 2 cm rim on one site).
    const APRON = 1.34, SKIRT = 0.92;      // how far the foot reaches, and how deep it buries itself
// FW = 1.65, SIDE = 1.28, HI = 0.47: mature cap ~4.0 m along wind, ~3.1 m across, 0.45 crest over 0.43 skirt.
    const FW = 1.65, SIDE = 1.28, HI = 0.47;
    function makeDriftGeo() {
      const RINGS = 14, SECT = 44, TAU = Math.PI * 2;
// +x is wind axis (main.js yaws cap to front heading).
      const cx = 0.16 + driftRnd() * 0.10, cz = (driftRnd() - 0.5) * 0.14;
// three low harmonics: lobed, never star-like
      const lobes = [[2, 0.055 + driftRnd() * 0.050, driftRnd() * TAU],
                     [3, 0.034 + driftRnd() * 0.040, driftRnd() * TAU],
                     [5, 0.014 + driftRnd() * 0.026, driftRnd() * TAU]];
      const rho = (a) => 1 + lobes.reduce((m, [k, q, p]) => m + q * Math.sin(k * a + p), 0);
      const pos = [], idx = [];
      for (let j = 0; j <= RINGS + 3; j++) {
        const u = j <= RINGS ? j / RINGS : 1 + (j - RINGS) * (APRON - 1) / 3;
        for (let i = 0; i < SECT; i++) {
          const a = i / SECT * TAU, r = u * rho(a);
          const px = Math.cos(a) * r, pz = Math.sin(a) * r;
          let y;
          if (u <= 1) {
// crown from blown centre, renormalised against lobed rim
            const dx = px - cx, dz = pz - cz;
            const t = Math.min(1, Math.hypot(dx, dz) / rho(Math.atan2(dz, dx)));
// cos^1.55 → horizontal tangent at rim (feathered foot)
            const crest = Math.max(0, Math.cos(t * Math.PI / 2)) ** 1.55;
            y = crest * (0.88 + 0.24 * vnoise(px * 1.7 + 3, pz * 1.7 + 7));
          } else {
            y = -(u - 1) / (APRON - 1) * SKIRT;
          }
          pos.push(px * FW, y * HI, pz * SIDE);        // metres, and the wind axis is the long one
        }
      }
      for (let j = 0; j < RINGS + 3; j++) {
        for (let i = 0; i < SECT; i++) {
          const a = j * SECT + i, b = j * SECT + (i + 1) % SECT;
          const c = (j + 1) * SECT + i, d = (j + 1) * SECT + (i + 1) % SECT;
          idx.push(a, b, c, b, d, c);              // windings face +y, which is up
        }
      }
// RETAINED RUNTIME PRIMITIVE — drift lattice (14 rings × 44 sectors + 3-ring apron skirt); grown/shrunk per frame by main.js.
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      return geo;
    }
    const driftSand = makeDriftMaterial();
    SITES.forEach(([ax2, az2], si) => {
      let x = ax2 + (rand() - 0.5) * 14, z = az2 + (rand() - 0.5) * 14;
      const cs = 0.6 + rand() * 0.35;
// Site settles via siteClear(..., 14, CORRIDOR, samples:siteN); measuredSlot('crystal', cs) footprint;
// strict MOUTH_GAP rejected (all 14 m candidates fail → anchor 1.59 m inside cryo-farm); siteWalk misses now recorded in plan().misses.
      const [cw, cd] = measuredSlot('crystal', cs);
      const settle = (u, v) => siteClear(u, v, cw, cd, 0, 14, CORRIDOR, `samples:site${si}`);
      [x, z] = settle(x, z);
      const nx = Math.abs(z) > 90 ? onVerge(x) : x;
      const nz = Math.abs(x) > 90 ? onVerge(z) : z;
      if (nx !== x || nz !== z) [x, z] = settle(nx, nz);
      const y = heightAt(x, z);
      const masked = si >= 6;
      const g4 = new THREE.Group(); g4.position.set(x, y, z);
// rsbScope = site${si}; rsbZone = 'samples' (audit names site, not looseN).
      g4.userData.rsbScope = `site${si}`;
      g4.userData.rsbZone = 'samples';
      const c = cloneModel(models['crystal']);
      templateRoots.add(c);
      c.scale.setScalar(cs);
      seat(c, 0.1);
      c.traverse(o => { if (o.isMesh) o.material = M.crystal; });
      noMerge(c); g4.add(c);
      const rubble = scree(x, z, c.scale.x * 1.9, rand() * 6.28);
// Scree rubble is rsbNoSolid: chips ≤ 0.18 m under RIDE 0.46 (drive-over); without flag solidify walls them
// and overlapsForeign refuses the spire's own discs (site1 lost 2/4, site2 4/4).
      rubble.userData.rsbNoSolid = true;
// RETAINED RUNTIME PRIMITIVE — ground glow RingGeometry(1.05, 1.42) at y 0.07, additive 0.10, DoubleSide, noMerge; no light beam.
      const pad2 = new THREE.Mesh(new THREE.RingGeometry(1.05, 1.42, 28),
        new THREE.MeshBasicMaterial({ color: 0x8fdccf, transparent: true, opacity: 0.10, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
      pad2.rotation.x = -Math.PI / 2; pad2.position.y = 0.07; noMerge(pad2); g4.add(pad2);
// drift lens sunk −0.10; spin rand()*6.28; cast/receive shadow.
      const lens = new THREE.Mesh(makeDriftGeo(), driftSand);
      const spin = rand() * 6.28;
      lens.scale.setScalar(1); lens.position.y = -0.10;
      lens.rotation.y = spin;
      lens.castShadow = true; lens.receiveShadow = true;
      noMerge(lens); g4.add(lens);
// masked site mound stays visible (lens); crystal hidden by main.js ledger, not group.visible.
      G.add(g4);
// updateMatrixWorld before Box3 read.
      g4.updateMatrixWorld(true);
      const rise = new THREE.Box3().setFromObject(c).max.y - heightAt(x, z);
// buried = masked ? 0.75 : 0; rise = crystal top − heightAt; sink = max(0.9, rise); re-sampled before solidify.
      samples.push({
        id: si, near: nearZone(x, z).name, group: g4, crystal: c, ring: pad2, lens, rubble, x, z,
        taken: false, buried: masked ? 0.75 : 0, seen: !masked, buriedWarned: false,
        seatY: c.position.y, rise, sink: Math.max(0.9, rise), footY: rubble.position.y,
        spread: 0.86 + (spin / 6.28) * 0.3, yawJit: (spin - Math.PI) * 0.14,
      });
    });
    infoZones.push({
      key: 'samples', pos: [0, 0], r: 9999, tag: 'FIELD SCIENCE',
      name: '火星矿物样本', params: ['撞击玻璃 / 层状硅酸盐 / 橄榄石', '驾驶驶近即可自动采集', '沙暴会埋掉一些，也会刮出另一些'],
      fact: '每块岩石都是一页未读的书。风暴翻过一页，就会盖住另一页。',
    });
  }

// ══════════ ROAD SETTING — street furniture on the terrain's own carriageway ══════════
// Slots measured here, placed after solidify (siteStreetLamps) because walls exist only then.
  let siteStreetLamps = null;
  {
// STREETS (height.js/plan.js) drive lamp slots; TILE = S·1.7, lamps every 3rd slot at ±8.2 m shoulder, alternating side every 6.
    const TILE = S * 1.7;                       // spacing of the lamp posts along the lane
    ZONE = 'road';       // the lamps below are the street's own furniture, not any district's
    const slots = [];
    for (const [si, s] of STREETS.entries()) {
      const dx = s.b[0] - s.a[0], dz = s.b[1] - s.a[1], l = Math.hypot(dx, dz);
      const yaw = Math.atan2(dx, dz);
      const n = Math.round(l / TILE);
      for (let i = 0; i <= n; i++) {
        const t = i / n;
        const x = s.a[0] + dx * t, z = s.a[1] + dz * t;
        if (i % 3 === 1) {
          const ox = dz / l * 8.2, oz = -dx / l * 8.2;
          const side = (i % 6 < 3) ? 1 : -1;
// skip east-avenue slot in front of skywalk.
          if (s.id === 'east-avenue' && x + ox * side < x && z > 3 && z < 15) continue;
          slots.push({ id: `lamp-${si}-${i}`, x, z, ox, oz, side,
                       yaw, along: [dx / l, dz / l] });
        }
      }
    }
// Deferred after solidify (before, 2/30 lamps stood 0.44/0.37 m from walls); slot taken → opposite shoulder, else
// holes[] reported in solidReport.lampRun.
    siteStreetLamps = () => {
      ZONE = 'road';
      const holes = [], crossed = [];
      for (const p of slots) {
        const ry = a => p.yaw + (a > 0 ? Math.PI / 2 : -Math.PI / 2);
        if (putLamp(p.id, p.x + p.ox * p.side, p.z + p.oz * p.side, 1.05, ry(p.side), p.along)) continue;
        if (putLamp(p.id, p.x - p.ox * p.side, p.z - p.oz * p.side, 1.05, ry(-p.side), p.along)) {
          crossed.push(p.id);
          continue;
        }
        holes.push(p.id);
      }
      return { slots: slots.length, placed: slots.length - holes.length, crossed, holes };
    };
  }

  G.traverse(shade);

// ══════════ PAD SITING — a charger has to stand on ground the rover can occupy ══════════
// Pads re-sited against physics discs before taps/UI; sitePads() is a function because solidify adds discs later;
// solidify refuses walls inside padKeep (names family in refused).
  const padKeep = [];
  const PAD_MARGIN = 0.35;         // a pad you land on with 5 cm to spare is not a pad
  const sitePads = () => {
    padAudit.length = 0;
    padKeep.length = 0;
    const BODY = BODY_R;           // physics.js: min = c.r + BODY_R, imported not retyped
    const MARGIN = PAD_MARGIN;
    const pf = footOf('teleport_pad');
    const rimOf = Math.max(pf.w, pf.d) / 2;
    const roomAt = (x, z, r) => {
      let m = Infinity;
      for (const c of colliders) {
        if (c.floor !== undefined) continue;      // decks are driveable, they never shove you
        m = Math.min(m, Math.hypot(c.x - x, c.z - z) - c.r - r);
      }
      return m;
    };
// legal(x,z,rim): body room ≥ PAD_MARGIN (0.35), rim room ≥ 0, no street encroach.
    const legal = (x, z, rim) => roomAt(x, z, BODY) >= MARGIN
      && roomAt(x, z, rim) >= 0 && streetEncroach(x, z, rim) <= 0;
// postRoom: gap of 3 emitter posts vs colliders (excluding floors); never tightestAgainst (pad's own posts).
    const postRoom = (x, z, s, ry, zone) => {
      const stand = { x, z, s, foot: { ry }, zone };
      let m = Infinity, who = null;
      for (let i = 0; i < 3; i++) {
        const q = padPost(stand, i);
        for (const c of colliders) {
          if (c.floor !== undefined) continue;
          const g = Math.hypot(c.x - q.x, c.z - q.z) - c.r - PAD_POST_R;
          if (g < m) { m = g; who = c; }
        }
      }
      return { gap: m, who: who && `${who.prop || who.name || 'disc'}@${who.x.toFixed(1)},${who.z.toFixed(1)}r${who.r.toFixed(1)}` };
    };
    for (const tp of teleports) {
      const m = padMeshes.find(p => p.x === tp.x && p.z === tp.z);
      if (!m) continue;
      const ox = tp.x, oz = tp.z, rim = rimOf * m.s;
      let found = null;
// Two bars: legal(centre) + postRoom(posts); if either short, search rings rr 0.5..9 (24 headings) for legal spots
// with post gap ≥ CORRIDOR; else widest post then body (or keep authored spot if legal).
// Ordering note (旧行号 props.js:1900 / :2097 / :1282): yard mast & science shards precede their pad; hub machine ring follows it.
      const authoredLegal = legal(ox, oz, rim);
      const postShort = postRoom(ox, oz, m.s, m.foot.ry, tp.key).gap < CORRIDOR;
      if (!authoredLegal || postShort) {
// nearest ring first (0.5 m steps).
        for (let rr = 0.5; rr <= 9 && !found; rr += 0.5) {
          const cands = [];
          for (let i = 0; i < 24; i++) {
            const a = i * Math.PI / 12;
            const x = ox + Math.sin(a) * rr, z = oz + Math.cos(a) * rr;
            if (!legal(x, z, rim)) continue;
            cands.push({ x, z, body: roomAt(x, z, BODY), post: postRoom(x, z, m.s, m.foot.ry, tp.key).gap });
          }
          const wide = cands.filter(c => c.post >= CORRIDOR);
          const pool = wide.length ? wide : (authoredLegal ? [] : cands);
          if (pool.length) found = pool.sort((p, q) => q.post - p.post || q.body - p.body)[0];
        }
      }
      if (found) {
        m.o.position.x = tp.x = found.x;
        m.o.position.z = tp.z = found.z;
// move carries m.x/m.z, tp.x/tp.z, decal position and regrades footing (claimLot move).
        m.x = tp.x; m.z = tp.z;
        m.o.position.y = claimLot({ id: m.lotId, x: tp.x, z: tp.z,
          w: m.foot.w, d: m.foot.d, ry: m.foot.ry, move: true }) + m.bias;
        m.d.position.set(tp.x, m.o.position.y + 0.366 * m.s, tp.z);
      }
// padKeep: keep = max(BODY + MARGIN, rim); solidify refuses discs within r + keep.
      padKeep.push({ id: tp.key, x: tp.x, z: tp.z, owner: m.o,
        keep: Math.max(BODY + MARGIN, rim) });
      const pr = postRoom(tp.x, tp.z, m.s, m.foot.ry, tp.key);
      padAudit.push({
        id: tp.key,
        room: +roomAt(tp.x, tp.z, BODY).toFixed(2),
        rimRoom: +roomAt(tp.x, tp.z, rim).toFixed(2),
        postRoom: +pr.gap.toFixed(2),
        postVs: pr.who,
        road: +streetEncroach(tp.x, tp.z, rim).toFixed(2),
        moved: +Math.hypot(tp.x - ox, tp.z - oz).toFixed(1),
      });
    }
  };
  sitePads();

// ══════════ BASE GRID — one reactor tap beside every teleport pad ══════════
// five outer districts start blacked out; taps emissive-only (no PointLight — sun/hemi + bloom, avoid shader recompiles).
  const gridRigs = [];
// ductAudit { runs, sections, refused } read live via __RSB.solid().tapDuct.
  const ductAudit = { runs: 0, sections: 0, refused: [] };
  {
    ZONE = 'grid';
// Tap sited by siteFor on rings 3.9..11.5 m × 16 bearings, must clear road, lots/aprons (lotAt sd<0 ranks last), colliders;
// TAP_STANDOFF = 3.9 + 1.84 + 1.6 keeps rig disc outside pad trigger circle (r 3.9).
    const TAP_STANDOFF = 3.9 + 1.84 + 1.6;
    const siteFor = (px, pz, away, w, d, minR = 0) => {
      const legal = [], best = [], apron = [];
      for (const rr of [3.9, 5.0, 6.3, 7.8, 9.5, 11.5]) {
        if (rr < minR) continue;
        for (let i = 0; i < 16; i++) {
          const b = away + i * Math.PI / 8 - Math.PI;
          const x = px + Math.sin(b) * rr, z = pz + Math.cos(b) * rr;
          const ds = discLayout(w, d, x, z, b);
          if (ds.some(o => streetEncroach(o.x, o.z, o.r) > 0)) continue;
// onApron: candidate discs over a claimed lot (lotAt.sd<0) rank last; others need clear ≥ CORRIDOR.
          const onApron = ds.some(o => { const l = lotAt(o.x, o.z); return l && l.sd < 0; });
          let clear = Infinity;
          for (const c of colliders) {
            if (c.floor !== undefined) continue;
            for (const o of ds) clear = Math.min(clear, Math.hypot(c.x - o.x, c.z - o.z) - c.r - o.r);
          }
          (onApron ? apron : clear >= CORRIDOR ? legal : best).push({ x, z, yaw: b, rr, clear });
        }
      }
// pick legal (by rr then clear desc), else best, else apron; fallback pad centre.
      const pick = (legal.length ? legal : best.length ? best : apron).sort((p, q) => p.rr - q.rr || q.clear - p.clear)[0];
      return pick || { x: px, z: pz, yaw: away };
    };
    for (const tp of teleports) {
      const rad = Math.hypot(tp.x, tp.z) || 1;
      const site = siteFor(tp.x, tp.z, Math.atan2(tp.x / rad, tp.z / rad), 2.6, 2.6, TAP_STANDOFF);
      const rx = site.x, rz = site.z;
      const yaw = Math.atan2(tp.x - rx, tp.z - rz);
// tap is a building: grade(...) − 0.06 (plinth embedded).
      const tf = footOf('reactor_tap');
      const tapY = grade(`tap:${tp.key}`, rx, rz, tf.w, tf.d, yaw) - 0.06;
      const rig = new THREE.Group();
      rig.position.set(rx, tapY, rz);
      rig.rotation.y = yaw;
      G.add(rig);

// reactor_tap clone at (rx, tapY, rz), yaw toward pad; templateRoots.add.
      const tap = cloneModel(models.reactor_tap);
      tap.position.copy(rig.position);
      tap.rotation.y = rig.rotation.y;
      tap.traverse(shade);
      templateRoots.add(tap);          // already baked as a template; re-merging would copy it
      G.add(tap);
// ductRun(rig, 1.05, hypot(tp.x−rx, tp.z−rz) − 3.05) feeds pad; local +Z toward pad; witness ductAudit.
      const laid = ductRun(rig, 1.05, Math.hypot(tp.x - rx, tp.z - rz) - 3.05);
      ductAudit.runs++; ductAudit.sections += laid;
      if (!laid) ductAudit.refused.push(tp.key);   // the kit did not load: a bare apron, on the record

      const coreMat = new THREE.MeshStandardMaterial({ color: 0x101a1f, emissive: 0x4fe2ff, emissiveIntensity: 0, roughness: 0.2, metalness: 0.1 });
// RETAINED RUNTIME PRIMITIVE — grid rotor core: OctahedronGeometry(0.62), y 5.85, noMerge; spun/scaled per frame by main.js.
      const core = new THREE.Mesh(new THREE.OctahedronGeometry(0.62, 0), coreMat);
      core.position.y = 5.85; core.castShadow = true; noMerge(core); rig.add(core);
      const plateMat = new THREE.MeshBasicMaterial({ color: 0x4fe2ff, transparent: true, opacity: 0, alphaMap: lightPool(), blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
// RETAINED RUNTIME PRIMITIVE — light pool plate CircleGeometry(1.75, 40; was 1.35, ramp returns most light inward) alphaMap lightPool(), y 0.42, additive, opacity per frame.
      const plate = new THREE.Mesh(new THREE.CircleGeometry(1.75, 40), plateMat);
      plate.rotation.x = -Math.PI / 2; plate.position.y = 0.42; rig.add(plate);
// beam: UNIT_BEAM + shaftMaterial(0x6fe8ff, 0, 0.22), scale (1.05, 15, 1.05), y = core.y; non-beam/plate children cast+receive.
      const beamMat = shaftMaterial(0x6fe8ff, 0, 0.22);
      const beam = new THREE.Mesh(UNIT_BEAM, beamMat);
      beam.scale.set(1.05, 15, 1.05);
      beam.position.y = core.position.y; rig.add(beam);
// halo meshes (beam/plate) cast no shadow.
      for (const o of rig.children) if (o !== beam && o !== plate) { o.castShadow = true; o.receiveShadow = true; }

// film: dust coating readout on gridRigs; main.js storm ledger scales core/plate emissives.
      gridRigs.push({ key: tp.key, name: tp.name, tp, x: rx, z: rz, power: 0, shown: -1, film: 0, filmWarned: false, cleaned: false, core, beam, plate, mats: [coreMat, plateMat, beamMat] });
// grid-rig lot 2.6² (tap plate 1.35 m; old r 2.2 kept rover off pad).
      lot('grid-rig', rx, rz, 2.6, 2.6);
    }
  }

// RIM colliders: replace planningRing with rimDiscs(RIM.discR), same arc spacing in metres.
  {
    ZONE = 'rim';
    const TAU = Math.PI * 2;
    const ring = rimDiscs(RIM.discR);
    colliders.splice(0, planningRing.length, ...ring);
// 8 sparse hazard signs at RIM.face−5, skip within 11 m of samples.
    let boards = 0;
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * TAU + 0.31;
      const bx = Math.cos(a) * (RIM.face - 5), bz = Math.sin(a) * (RIM.face - 5);
      if (samples.some(s => Math.hypot(s.x - bx, s.z - bz) < 11)) continue;
      const bRy = Math.atan2(bx, bz);
      beginProp(`rim-board${boards}`);
      put('hazard_sign', bx, bz, 1, bRy, 0);
// 0.62 leg discs (same measured reason as leak board: r 0.438 covers plate rim ±1.12).
      endProp({ legs: [[-0.72, 0, 0.62, 0.62], [0, 0, 0.62, 0.62], [0.72, 0, 0.62, 0.62]],
                at: [bx, bz], ry: bRy });
      boards++;
    }
// rimReport = sealCheck(ring, r0 RIM.discR−11.6, r1 +14.4, na 480·RIM.discR/oldTownRadius) + disc count + boards.
    rimReport = { ...sealCheck(ring, {
      r0: RIM.discR - 11.6, r1: RIM.discR + 14.4,
      na: Math.ceil(480 * RIM.discR / oldTownRadius),
    }), discs: ring.length, boards };
  }

// ─── solidify(): collision from the geometry actually standing there ───
// First sweep (tools/disc-audit-probe.js, 2026-09-25): 2 248 band faces across 51 drivable cells outside every lot.
// Sweeps leftover drawn geometry (outside helper emitted discs) into measured discs; envelope RIDE..ROOF,
// vertical ≥ BAND_STEP, |normal.y| ≤ BAND_NY; already-shielded points skipped; coverPointDiscs carries lot/share;
// runs before mergeInto (merge destroys grouping).
  const CELL = 5;                     // metres of ground per measurement bucket
  const GD = 12;                      // collider index cell, ≥ the largest authored radius
  const solidIndex = new Map();
  const indexAdd = c => {
    for (let i = Math.floor((c.x - c.r) / GD); i <= Math.floor((c.x + c.r) / GD); i++) {
      for (let j = Math.floor((c.z - c.r) / GD); j <= Math.floor((c.z + c.r) / GD); j++) {
        const k = i + '|' + j;
        let a = solidIndex.get(k);
        if (!a) solidIndex.set(k, a = []);
        a.push(c);
      }
    }
  };
  const shielded = (x, z) => {
    const a = solidIndex.get(Math.floor(x / GD) + '|' + Math.floor(z / GD));
    if (!a) return false;
    for (const c of a) if (Math.hypot(x - c.x, z - c.z) <= c.r) return true;
    return false;
  };
// Three licences before a candidate disc ships: not in street (streetEncroach), no foreign overlap (audit block),
// not in a pad keep-out; refusals counted + named in refused/refusedAt with partner and emitted flag.
  const overlapsForeign = (x, z, r, family) => {
    for (let i = Math.floor((x - r) / GD); i <= Math.floor((x + r) / GD); i++) {
      for (let j = Math.floor((z - r) / GD); j <= Math.floor((z + r) / GD); j++) {
        for (const c of solidIndex.get(i + '|' + j) || []) {
          if (discFamily(c.prop) === family) continue;
          if (Math.hypot(x - c.x, z - c.z) < r + c.r) return c;
        }
      }
    }
    return null;
  };
// pad keep-out exempts the pad's own discs via padOf(owner) → pad key (own); foreign props still refused.
  const padOf = new Map();
  for (const p of padKeep) if (p.owner) padOf.set(p.owner, p.id);
  const sealsPad = (x, z, r, own) =>
    padKeep.find(p => p.id !== own && Math.hypot(p.x - x, p.z - z) < r + p.keep) || null;
// discsByFamily: emitted discs keyed by zone:base for movers (mineral sites) to own.
  const discsByFamily = new Map();
  const solidify = () => {
    const rep = { units: 0, swept: 0, meshes: 0, bandFaces: 0, exposed: 0, discs: 0,
      families: 0, cells: 0, top: [], skipped: { invisible: 0, noSolid: 0, low: 0, high: 0 },
      refused: { road: 0, block: 0, pad: 0 }, refusedNames: [], refusedAt: [],
      blockVsEmitted: 0, blockVsAuthored: 0 };
// refusedNames dedupes per family (worklist); refusedAt locates by same 10 m cell as audit probe;
// partner = hit disc/pad or lane string; blockVsEmitted vs blockVsAuthored split.
    const refuse = (kind, B, d, partner) => {
      rep.refused[kind]++;
      if (kind === 'block') {
        if (partner?.emitted) rep.blockVsEmitted++; else rep.blockVsAuthored++;
      }
      const k = `${kind} ${B.zone}:${B.base}`;
      if (!rep.refusedNames.includes(k)) rep.refusedNames.push(k);
      const ck = `${Math.floor(d.x / 10) * 10},${Math.floor(d.z / 10) * 10}`;
      let row = rep.refusedAt.find(r => r.k === k && r.cell === ck);
      if (!row) rep.refusedAt.push(row = { k, cell: ck, n: 0, x: 0, z: 0, r: 0, mesh: B.u, against: '' });
      row.n++;
      if (d.r > row.r) {
        row.r = +d.r.toFixed(2); row.x = +d.x.toFixed(1); row.z = +d.z.toFixed(1);
        row.against = !partner ? '' : typeof partner === 'string' ? partner
          : (partner.prop || partner.id || '?') + (partner.emitted ? '(new)' : '(authored)');
      }
    };
    G.updateMatrixWorld(true);
    for (const c of colliders) if (c.floor === undefined) indexAdd(c);
// Shape tests restated from tools/disc-audit-probe.js: NY = BAND_NY, STEP = BAND_STEP.
    const NY = BAND_NY, STEP = BAND_STEP;
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
    const ab = new THREE.Vector3(), ac = new THREE.Vector3(), nn = new THREE.Vector3();
    const bb = new THREE.Box3();
    const discOf = new Map();            // family → running disc number, so one prop stays one object
    let loose = 0;
    for (const unit of G.children) {
      rep.units++;
      if (!unit.visible) { rep.skipped.invisible++; continue; }
// rsbNoSolid units skipped (counted separately, not failures).
      if (unit.userData.rsbNoSolid) { rep.skipped.noSolid++; continue; }
      bb.setFromObject(unit);
      if (bb.isEmpty()) continue;
// ground band sampled 3×3 over bbox (heightAt); low/high skips.
      let gmin = Infinity, gmax = -Infinity;
      for (const gx of [bb.min.x, (bb.min.x + bb.max.x) / 2, bb.max.x]) {
        for (const gz of [bb.min.z, (bb.min.z + bb.max.z) / 2, bb.max.z]) {
          const gy = heightAt(gx, gz);
          if (gy < gmin) gmin = gy;
          if (gy > gmax) gmax = gy;
        }
      }
// skip if bbox top < gmin+RIDE or bottom > gmax+ROOF.
      if (bb.max.y - gmin < RIDE) { rep.skipped.low++; continue; }
      if (bb.min.y - gmax > ROOF) { rep.skipped.high++; continue; }
      const slot = `loose${loose++}`;
      const buckets = new Map();
      unit.traverse(m => {
        if (!m.isMesh || !m.visible || !m.geometry) return;
        const pos = m.geometry.attributes?.position;
        if (!pos) return;
        const mats = Array.isArray(m.material) ? m.material : (m.material ? [m.material] : []);
// skip effects: all materials transparent / depthWrite false / non-normal blending.
        if (mats.length && mats.every(mt => mt && (mt.transparent || mt.depthWrite === false ||
            (mt.blending !== undefined && mt.blending !== THREE.NormalBlending)))) return;
        const idx = m.geometry.index, tri = idx ? idx.count : pos.count;
// scope: nearest ancestor with rsbScope; hidden subtree skipped; unstamped mesh gets looseN.
        let scope = slot, zone = 'island', hidden = false, onPad = null;
        for (let o = m; o && o !== G; o = o.parent) {
          if (!o.visible) hidden = true;
// padOf checked before scope break (pad clone root carries both).
          if (!onPad && padOf.has(o)) onPad = padOf.get(o);
          if (o.userData.rsbScope !== undefined) {
            zone = o.userData.rsbZone || 'island';
            if (o.userData.rsbScope) scope = o.userData.rsbScope;
            break;
          }
        }
        if (hidden) return;        // a prop the picture never draws stops nothing
        const base = scope.replace(/#\d+$/g, '');
        rep.meshes++;
        for (let t = 0; t + 2 < tri; t += 3) {
          const i0 = idx ? idx.getX(t) : t, i1 = idx ? idx.getX(t + 1) : t + 1,
                i2 = idx ? idx.getX(t + 2) : t + 2;
          a.fromBufferAttribute(pos, i0).applyMatrix4(m.matrixWorld);
          b.fromBufferAttribute(pos, i1).applyMatrix4(m.matrixWorld);
          c.fromBufferAttribute(pos, i2).applyMatrix4(m.matrixWorld);
          const lo = Math.min(a.y, b.y, c.y), hi = Math.max(a.y, b.y, c.y);
          if (hi - lo < STEP) continue;
          ab.subVectors(b, a); ac.subVectors(c, a);
          nn.crossVectors(ab, ac).normalize();
          if (Math.abs(nn.y) > NY) continue;
          const mx = (a.x + b.x + c.x) / 3, mz = (a.z + b.z + c.z) / 3;
          const gy = heightAt(mx, mz);
          if (lo > gy + ROOF || hi < gy + RIDE) continue;
          rep.bandFaces++;
          if (shielded(mx, mz)) continue;
          rep.exposed++;
          const ck = base + '@' + Math.floor(mx / CELL) + ',' + Math.floor(mz / CELL);
          let B = buckets.get(ck);
// bucket u = mesh name (named in refusal rows).
          if (!B) buckets.set(ck, B = { base, zone, pts: [], u: m.name || unit.name || '', pad: onPad });
          B.pts.push(mx, mz);
        }
      });
      if (!buckets.size) continue;
      rep.swept++;
      for (const B of buckets.values()) {
// family = zone:base via discFamily (strip #n).
        const fam = `${B.zone}:${B.base}`;
        for (const d of coverPointDiscs(B.pts, 3)) {
          const x = +d.x.toFixed(2), z = +d.z.toFixed(2), r = +Math.max(d.r, 0.05).toFixed(2);
// test all three licences before numbering (contiguous indices; refusals keep exposed count).
          const D = { x, z, r };
          const hitRoad = streetEncroach(x, z, r);
          if (hitRoad > 0) { refuse('road', B, D, `lane ${(+hitRoad.toFixed(2))} m`); continue; }
          const hitBlock = overlapsForeign(x, z, r, fam);
          if (hitBlock) { refuse('block', B, D, hitBlock); continue; }
          const hitPad = sealsPad(x, z, r, B.pad);
          if (hitPad) { refuse('pad', B, D, hitPad); continue; }
          const n = discOf.get(fam) || 0;
          discOf.set(fam, n + 1);
          const disc = { x, z, r, emitted: true,
            prop: `${fam}#${n}`, zone: B.zone, mesh: B.u,
            lot: { cx: x, cz: z, hw: +d.hw.toFixed(2), hd: +d.hd.toFixed(2), ry: d.ry },
            share: { hw: +d.hw.toFixed(2), hd: +d.hd.toFixed(2) } };
          colliders.push(disc);
          indexAdd(disc);
          if (!discsByFamily.has(fam)) discsByFamily.set(fam, []);
          discsByFamily.get(fam).push(disc);
          rep.discs++;
        }
        rep.cells++;
      }
    }
    rep.families = discOf.size;
// rep.top = worst families by disc count (worklist).
    rep.top = [...discOf.entries()].sort((x, y) => y[1] - x[1]).slice(0, 14)
      .map(([k, v]) => `${k}:${v}`);
    return rep;
  };
// Re-seat samples from finished heightAt and re-measure rise/sink (site 8 was 0.395 m off; walls must match rock);
// rubble sibling gets same y (s.footY).
  for (const s of samples) {
    const y = heightAt(s.x, s.z);
    s.group.position.y = y;
    s.group.updateMatrixWorld(true);
    s.rubble.position.y = s.footY = y;
    s.rise = new THREE.Box3().setFromObject(s.crystal).max.y - y;
    s.sink = Math.max(0.9, s.rise);
  }
  const solidReport = solidify();

// Street lamps placed after solidify(), before merge (put clones skipped by merge; lamp needs shading pass).
  solidReport.lampRun = siteStreetLamps();
// occluders: slender vertical instances (lamp, or sz.y ≥ 2.2 & max xz ≤ 2.0) get cloned materials for camera fade.
  const occluders = [];
  {
    const box = new THREE.Box3(), sz = new THREE.Vector3(), ctr = new THREE.Vector3();
// skip animated materials (padGlow, beacons, lightStrips, lightRings, showBeamMats).
    const animated = new Set([...padGlow, ...beacons.map(b => b.material), ...lightStrips, ...lightRings.map(r => r.material), ...showBeamMats]);
    G.updateMatrixWorld(true);
    for (const inst of G.children) {
      if (!inst.isGroup || inst.children.length === 0) continue;
      box.setFromObject(inst);
      box.getSize(sz); box.getCenter(ctr);
      const lamp = inst.userData.rsbScope?.startsWith('lamp@');
      if (!lamp && (sz.y < 2.2 || Math.max(sz.x, sz.z) > 2.0)) continue;
      let blocked = false;
      inst.traverse(o => {
        if (!o.isMesh) return;
        for (const m of (Array.isArray(o.material) ? o.material : [o.material])) if (animated.has(m)) blocked = true;
      });
      if (blocked) continue;
      const mats = [];
      inst.traverse(o => {
        if (!o.isMesh) return;
        const list = Array.isArray(o.material) ? o.material : [o.material];
        const cl = list.map(m => {
          const copy = m.clone();
          if (heroLights.includes(m)) heroLights.push(copy);
          return copy;
        });
        o.material = Array.isArray(o.material) ? cl : cl[0];
        mats.push(...cl);
      });
      occluders.push({ inst, mats, x: ctr.x, z: ctr.z, r: lamp ? 0.78 : Math.max(0.9, Math.hypot(sz.x, sz.z) * 0.5), f: 1 });
    }
  }

// RETAINED RUNTIME PRIMITIVE — one additive Points draw batches marker lenses (depth tested), scene 'street-lights' + lightDeck.
  if (lampSources.length) {
    const dots = new THREE.BufferGeometry().setFromPoints(lampSources);
    const material = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uLight: { value: 0 } },
      vertexShader: `
        varying float vFade;
        void main() {
          vec4 p = modelViewMatrix * vec4(position,1.);
          vFade = smoothstep(1.,4.,-p.z)*(1.-smoothstep(47.,115.,-p.z));
          gl_Position = projectionMatrix*p;
          gl_PointSize = clamp(1680.0 / max(1.,-p.z), 4., 82.);
        }`,
      fragmentShader: `
        uniform float uLight;
        varying float vFade;
        void main() {
          float r = length(2.*gl_PointCoord-1.);
          float falloff = exp(-r*r*10.)*0.13 + exp(-r*r*118.)*1.16;
          gl_FragColor = vec4(1.,0.59,0.23,uLight*vFade*falloff);
        }`
    });
    const lights = new THREE.Points(dots,material);
    lights.name = 'street-lights';
    scene.add(lights);
    scene.getObjectByName('terrain')?.userData.lightDeck?.(lampSources);
  }
  solidReport.tapDuct = ductAudit;

// siteK = smoothstep(buried, 0.03, 0.85); siteWallUp = visible && rise − sink·k > RIDE (measured crown, not sink depth).
// Lives here (not main.js) so tools/offline-world.mjs reproduces solver membership; tools/site-wall-probe.js is the ruler.
  const siteK = s => THREE.MathUtils.smoothstep(s.buried, 0.03, 0.85);
  const siteWallUp = s => s.group.visible && s.rise - s.sink * siteK(s) > RIDE;
// siteSinkY = seatY − sink·k: drawn half of the same predicate (harness parity tools/offline-world.mjs).
  const siteSinkY = s => s.seatY - s.sink * siteK(s);
  for (const s of samples) s.discs = discsByFamily.get(`samples:site${s.id}`) || [];

// merge hand-built groups (not templateRoots), then mergeInto(G, true).
  for (const child of G.children) {
    if (child.isGroup && !templateRoots.has(child)) mergeInto(child);
  }
  mergeInto(G, true);

// applySurfaceDetail after merge (patches each surviving material once); finishFlightMaterials(launchRig).
  applySurfaceDetail(G);
  finishFlightMaterials(launchRig);

  scene.add(G);
  const flamePoint = new THREE.Vector3(SHIP_POS[0], 1.6, SHIP_POS[1]);
  return {
    group: G, colliders, infoZones, samples, sparkPoints, beacons, lightStrips, lightRings, showBeams, showBeamMats, shipGroup, launchRig, teleports, padGlow, heroLights, occluders, gridRigs, crystalMat: M.crystal,
    plan: auditPlan, lots, solidReport, siteK, siteWallUp, siteSinkY,
    leakPoint: new THREE.Vector3(LEAK_POS[0], heightAt(LEAK_POS[0], LEAK_POS[1]) + 1.8, LEAK_POS[1]),
    flamePoint,
// launchPadPos = launchRig.pad (Vector3) — ZONES.*.pos is [x,z], spreading would put z in y.
    launchPadPos: new THREE.Vector3(...launchRig.pad),
    wreckPos,
    watchPos: new THREE.Vector3(ZONES.watch.pos[0], heightAt(...ZONES.watch.pos), ZONES.watch.pos[1]),
  };
}
