// ═════════════════════════════════════════════════════════════════════════════
// RED STARBASE 3A — 世界总体规划数据层（草案，只读参考，不写入仓库）
// 位置：src/world/worldPlan.js（新文件）。纯 ESM、无 THREE 依赖，可在 Node 与 Worker 里跑。
//
// 坐标：+X 东，+Z 南，原点 = 旧核中央广场。方位角 deg = atan2(z, x)：
//        东 0° · 南 90° · 西 180° · 北 -90°（或 270°）。
// 依赖：config.js 需新增 `export const WORLD`（见报告 §7.1）；
//       frontierPlan.js / plan.js 保持原样导出（旧核内容零改动）。
// ═════════════════════════════════════════════════════════════════════════════
import { WORLD } from '../config.js';
import { RING, LANES, LANDMARKS as OLD_LANDMARKS } from './frontierPlan.js';
import { STREETS } from './plan.js';

const DEG = Math.PI / 180;
export const polar = (r, deg) => [r * Math.cos(deg * DEG), r * Math.sin(deg * DEG)];
export const ringOf = (x, z) => Math.hypot(x, z);
export const bearingOf = (x, z) => Math.atan2(z, x) / DEG;
const clamp01 = v => (v < 0 ? 0 : v > 1 ? 1 : v);
const smoothstep = (a, b, v) => { const t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const angDiff = (a, b) => { let d = (a - b) % 360; if (d > 180) d -= 360; if (d < -180) d += 360; return d; };

// ─── 1. 道路等级（B = 现有 plan.js STREET_HW 6 / PAVEMENT 1.5 / SETBACK 4，原封不动） ───
export const ROAD_CLASSES = {
  A: { id: 'A', name: ['干道', 'Boulevard'], hw: 9, shoulder: 3, setback: 6, speed: [18, 28], block: 9.0,  grip: 1.0,  drag: 1.0, paved: true },
  B: { id: 'B', name: ['街', 'Avenue'],      hw: 6, shoulder: 1.5, setback: 4, speed: [12, 20], block: 6.0,  grip: 1.0,  drag: 1.0, paved: true },
  C: { id: 'C', name: ['支路', 'Lane'],       hw: 4, shoulder: 1.0, setback: 3, speed: [8, 14],  block: 4.0,  grip: 1.0,  drag: 1.0, paved: true },
  D: { id: 'D', name: ['土路', 'Trail'],      hw: 3, shoulder: 0.5, setback: 2, speed: [6, 12],  block: 3.0,  grip: 0.92, drag: 1.1, paved: false },
};

// ─── 2. 七城区：旧核 D0 + 六瓣（R_D=640, r=220, 每隔 60°） ───
export const CORE = { id: 'D0', name: ['旧核 · 余晖初城', 'Old Basin'], radius: 260, areaKm2: 0.212 };

export const PETALS = [
  { id: 'N',  name: ['静默台地', 'Silent Ridge'],  dir: '北',   bearing: -90, x: 0.0,    z: -640.0, r: 220, biome: 'dune',  theme: '科研/天文', hub: 'HN',
    entry: [0.0, -594.0],    ringIn: [0.0, -510.0],     ringOut: [0.0, -770.0],     reactor: [111.7, -751.7] },
  { id: 'NE', name: ['机修谷', 'Rig Hollow'],      dir: '东北', bearing: -30, x: 554.3,  z: -320.0, r: 220, biome: 'playa', theme: '载具/回收', hub: 'HNE',
    entry: [514.4, -297.0],  ringIn: [441.7, -255.0],  ringOut: [666.8, -385.0],   reactor: [706.9, -279.1] },
  { id: 'SE', name: ['东港', 'Eastport'],          dir: '东南', bearing: 30,  x: 554.3,  z: 320.0,  r: 220, biome: 'rift',  theme: '星港/物流', hub: 'HSE',
    entry: [514.4, 297.0],   ringIn: [441.7, 255.0],   ringOut: [666.8, 385.0],    reactor: [595.1, 472.6] },
  { id: 'S',  name: ['深井', 'Deepwell'],          dir: '南',   bearing: 90,  x: 0.0,    z: 640.0,  r: 220, biome: 'rift',  theme: '采矿/重工', hub: 'HS',
    entry: [0.0, 594.0],     ringIn: [0.0, 510.0],     ringOut: [0.0, 770.0],      reactor: [-111.7, 751.7] },
  { id: 'SW', name: ['霜谷', 'Frostvale'],         dir: '西南', bearing: 150, x: -554.3, z: 320.0,  r: 220, biome: 'playa', theme: '冰矿/农业', hub: 'HSW',
    entry: [-514.4, 297.0],  ringIn: [-441.7, 255.0],  ringOut: [-666.8, 385.0],   reactor: [-706.9, 279.1] },
  { id: 'NW', name: ['花城', 'Garden Terrace'],    dir: '西北', bearing: 210, x: -554.3, z: -320.0, r: 220, biome: 'dune',  theme: '居住/市集', hub: 'HNW',
    entry: [-514.4, -297.0], ringIn: [-441.7, -255.0], ringOut: [-666.8, -385.0],  reactor: [-595.1, -472.6] },
];

// 六室内 hub（车内到达 → 固定机位内景 + 交互面板；不做自由步行）
export const HUBS = [
  { id: 'HN',  district: 'N',  name: ['天文台访客中心', 'Observatory Visitor Centre'], pos: [0.0, -640.0],      entry: [0.0, -594.0],    pad: 46, foot: [44, 28], interior_m2: 536 },
  { id: 'HNE', district: 'NE', name: ['机修谷总装库', 'Rig Lab Workshop'],           pos: [554.3, -320.0],    entry: [514.4, -297.0],  pad: 46, foot: [44, 28], interior_m2: 536 },
  { id: 'HSE', district: 'SE', name: ['东港调度大厅', 'Eastport Dispatch Hall'],     pos: [554.3, 320.0],     entry: [514.4, 297.0],   pad: 46, foot: [44, 28], interior_m2: 536 },
  { id: 'HS',  district: 'S',  name: ['深井换班大厅', 'Deepwell Shift Hall'],        pos: [0.0, 640.0],       entry: [0.0, 594.0],     pad: 46, foot: [44, 28], interior_m2: 536 },
  { id: 'HSW', district: 'SW', name: ['霜谷温室中庭', 'Frostvale Atrium'],           pos: [-554.3, 320.0],    entry: [-514.4, 297.0],  pad: 46, foot: [44, 28], interior_m2: 536 },
  { id: 'HNW', district: 'NW', name: ['花城市集大堂', 'Garden Market Arcade'],      pos: [-554.3, -320.0],   entry: [-514.4, -297.0], pad: 46, foot: [44, 28], interior_m2: 536 },
];
export const HUB_ARRIVE_R = 18;

// ─── 3. 三外环地貌（扇区并集；花瓣区作为“绿洲”盖掉地貌高程） ───
export const BIOMES = [
  { id: 'rift',  name: ['赤峡裂谷带', 'Rift Escarpment'], sectors: [[15, 135]],
    areaRawKm2: 1.289, areaNetKm2: 0.985, petals: ['SE', 'S'],  relief: '±14 m 倾斜断崖 + 18 m 裂谷槽（宽 40 m）', grip: 1.12, drag: 0.85, ground: 'rock/dirt', landmarks: ['L16', 'L17'] },
  { id: 'dune',  name: ['红沙丘海', 'Dune Sea'],          sectors: [[195, 315]],
    areaRawKm2: 1.289, areaNetKm2: 0.985, petals: ['N', 'NW'], relief: '横向沙丘 4–7 m / 波长 90–140 m', grip: 0.78, drag: 1.35, ground: 'sand', landmarks: ['L18', 'L19'] },
  { id: 'playa', name: ['盐壳双廊', 'Salt Playa Corridors'], sectors: [[135, 195], [315, 375]],
    areaRawKm2: 1.293, areaNetKm2: 0.988, petals: ['NE', 'SW'], relief: '0.2–0.8 m 低起伏盐壳 + 风蚀沟', grip: 0.92, drag: 1.10, ground: 'dirt/rock', landmarks: ['L20'] },
];

// ─── 4. 四星门（旧环坑切开 4 口；开口半宽 28 m） ───
export const GATE_HALF = 28;
export const GATE_HALF_DEG = Math.asin(GATE_HALF / 246) / DEG;   // ≈ 6.54°
export const GATES = [
  { id: 'GN', name: ['北星门', 'North Gate'], bearing: -90, at: [0, -247] },
  { id: 'GE', name: ['东星门', 'East Gate'],  bearing: 0,   at: [247, 0] },
  { id: 'GS', name: ['南星门', 'South Gate'], bearing: 90,  at: [0, 247] },
  { id: 'GW', name: ['西星门', 'West Gate'],  bearing: 180, at: [-247, 0] },
];
// 0 = 完全切开星门，1 = 原 rimWall 完整
export function gateMask(deg) {
  let m = 1;
  for (const g of GATES) {
    const a = Math.abs(angDiff(deg, g.bearing));
    m = Math.min(m, smoothstep(GATE_HALF_DEG, GATE_HALF_DEG + 1.5, a));
  }
  return m;
}

// ─── 5. 环线 / 道路清单（程序化生成；与报告 §3.2 长度表逐项同源） ───
export const C2_R = 380, C3_R = 960, PETAL_DIST = 640, PETAL_RAD = 220, PETAL_LOOP = 130, HUB_SPUR = 84;
export const RINGS = [
  { id: 'C1', name: ['余晖内环', 'Afterglow Inner Ring'], r: RING, cls: 'B' },
  { id: 'C2', name: ['环城路', 'Mid Belt'],               r: C2_R, cls: 'A' },
  { id: 'C3', name: ['风暴外环', 'Storm Outer Ring'],     r: C3_R, cls: 'A' },
];

const SEGS = [];
const seg = (id, cls, a, b) => SEGS.push({ id, cls, kind: 'seg', a, b });
const INTERCHANGE = Math.sqrt(RING * RING - LANES[0] * LANES[0]);

// 5.1 旧核 4 条街 + 8 条连接道（现 STREETS/ frontierRoute 的同源副本）
for (const s of STREETS) seg(s.id, 'B', s.a, s.b);
for (const s of [-1, 1]) for (const sy of [-1, 1]) {
  seg(`connN${s}${sy}`, 'B', [s * 30, sy * 90], [s * 30, sy * INTERCHANGE]);
  seg(`connE${s}${sy}`, 'B', [sy * 90, s * 30], [sy * INTERCHANGE, s * 30]);
}

// 5.2 四站 Y 形分叉（绕开 SITES 站台，合流点 r=205）
export const GATE_MERGE_R = 205;
for (const g of GATES) {
  seg(`fork-${g.id}-a`, 'B', polar(RING, g.bearing - 8), polar(GATE_MERGE_R, g.bearing));
  seg(`fork-${g.id}-b`, 'B', polar(RING, g.bearing + 8), polar(GATE_MERGE_R, g.bearing));
}
// 5.3 东西主轴（无花瓣）：r=205 → C3
seg('arterial-E', 'A', polar(GATE_MERGE_R, 0), polar(C3_R, 0));
seg('arterial-W', 'A', polar(GATE_MERGE_R, 180), polar(C3_R, 180));
// 5.4 南北主轴（穿过 N/S 瓣环；在瓣环处断开，由瓣环承担中段）
for (const b of [-90, 90]) {
  seg(`arterial-NS-in-${b}`, 'A', polar(GATE_MERGE_R, b), polar(PETAL_DIST - PETAL_LOOP, b));
  seg(`arterial-NS-out-${b}`, 'A', polar(PETAL_DIST + PETAL_LOOP, b), polar(C3_R, b));
}
// 5.5 四条对角瓣轴（NE/SE/SW/NW）：C2 380 → 瓣环内点 510；瓣环外点 770 → C3 960
for (const b of [-30, 30, 150, 210]) {
  seg(`blade-in-${b}`, 'B', polar(C2_R, b), polar(PETAL_DIST - PETAL_LOOP, b));
  seg(`blade-out-${b}`, 'B', polar(PETAL_DIST + PETAL_LOOP, b), polar(C3_R, b));
}
// 5.6 六条落客支路（瓣环内点 510 → hub 前 594）
for (const p of PETALS) {
  seg(`spur-${p.id}`, 'C', polar(PETAL_DIST - PETAL_LOOP, p.bearing), polar(PETAL_DIST - 46, p.bearing));
}
// 5.7 旧核 3 座地标的 C 级外绕港湾（r=193，±9°，中心角与 old LANDMARKS 同方位）
for (const b of [-135, -45, 45]) {
  let prev = polar(193, b - 9);
  for (let k = 1; k <= 4; k++) {
    const q = polar(193, b - 9 + 4.5 * k);
    seg(`layby-${b}-${k}`, 'C', prev, q); prev = q;
  }
}
// 5.8 五条 D 级地标支路（C3 → 外环地标）
export const TRAILS = [
  { landmark: 'L16', bearing: 75,  from: polar(C3_R, 75),  to: [279.5, 1043.2], len: 120 },
  { landmark: 'L17', bearing: 45,  from: polar(C3_R, 45),  to: [742.5, 742.5],  len: 90 },
  { landmark: 'L18', bearing: -120, from: polar(C3_R, -120), to: [-542.5, -939.6], len: 125 },
  { landmark: 'L19', bearing: -60, from: polar(C3_R, -60), to: [520.0, -900.7], len: 80 },
  { landmark: 'L20', bearing: 180, from: polar(C3_R, 180), to: [-1085.0, 0.0], len: 125 },
];
for (const t of TRAILS) seg(`trail-${t.landmark}`, 'D', t.from, t.to);

export const ROAD_SEGMENTS = SEGS;
export const ROAD_LOOPS = PETALS.map(p => ({ id: `loop-${p.id}`, cls: 'C', kind: 'ring', c: [p.x, p.z], r: PETAL_LOOP }));

// ─── 6. 道路查询（bbox 预筛 + 复用 out 对象；热路径 0 分配） ───
const PAD_PRE = 26; // > A 级 collar: hw*2.6 = 23.4
for (const s of SEGS) {
  s.x0 = Math.min(s.a[0], s.b[0]) - PAD_PRE; s.x1 = Math.max(s.a[0], s.b[0]) + PAD_PRE;
  s.z0 = Math.min(s.a[1], s.b[1]) - PAD_PRE; s.z1 = Math.max(s.a[1], s.b[1]) + PAD_PRE;
  if (s.kind === 'seg') {
    const dx = s.b[0] - s.a[0], dz = s.b[1] - s.a[1];
    s.len2 = dx * dx + dz * dz || 1; s.dx = dx; s.dz = dz;
  } else {
    s.x0 = s.c[0] - s.r - PAD_PRE; s.x1 = s.c[0] + s.r + PAD_PRE;
    s.z0 = s.c[1] - s.r - PAD_PRE; s.z1 = s.c[1] + s.r + PAD_PRE;
  }
}
for (const r of RINGS) {
  r.kind = 'ring'; r.c = [0, 0]; r.hw = ROAD_CLASSES[r.cls].hw;
  r.x0 = -r.r - PAD_PRE; r.x1 = r.r + PAD_PRE; r.z0 = -r.r - PAD_PRE; r.z1 = r.r + PAD_PRE;
}
for (const s of ROAD_LOOPS) {
  s.x0 = s.c[0] - s.r - PAD_PRE; s.x1 = s.c[0] + s.r + PAD_PRE;
  s.z0 = s.c[1] - s.r - PAD_PRE; s.z1 = s.c[1] + s.r + PAD_PRE;
}
const ALL_ITEMS = [...RINGS, ...SEGS, ...ROAD_LOOPS];
for (const s of ALL_ITEMS) {
  const c = ROAD_CLASSES[s.cls]; s.hw = c.hw; s.sh = c.shoulder;
}
function distToItem(x, z, s) {
  if (s.kind === 'ring') return Math.abs(Math.hypot(x - s.c[0], z - s.c[1]) - s.r);
  const t = ((x - s.a[0]) * s.dx + (z - s.a[1]) * s.dz) / s.len2;
  const u = t < 0 ? 0 : t > 1 ? 1 : t;
  return Math.hypot(x - (s.a[0] + s.dx * u), z - (s.a[1] + s.dz * u));
}
// 返回最近中心线所代表的道路场：{ d, cls, hw, sh, deck, grade, trail }
export function roadField(x, z, out = {}) {
  let best = null, bd = 1e9;
  for (const s of ALL_ITEMS) {
    if (x < s.x0 || x > s.x1 || z < s.z0 || z > s.z1) continue;
    const d = distToItem(x, z, s);
    if (d - s.hw < bd) { bd = d - s.hw; best = s; out.d = d; }
  }
  if (!best) { out.d = 99; out.cls = null; out.hw = 0; out.sh = 0; out.deck = 0; out.grade = 0; out.trail = 0; return out; }
  const c = ROAD_CLASSES[best.cls];
  out.cls = best.cls; out.hw = c.hw; out.sh = c.shoulder;
  out.deck = c.paved ? 1 - smoothstep(c.hw * 0.90, c.hw * 1.14, out.d) : 0;
  out.grade = 1 - smoothstep(c.hw * 0.80, c.hw * 2.60, out.d);
  out.trail = best.cls === 'D' ? 1 - smoothstep(c.hw * 0.8, c.hw * 2.4, out.d) : 0;
  return out;
}
export function roadDistance(x, z) {
  let d = 1e9;
  for (const s of ALL_ITEMS) {
    if (x < s.x0 || x > s.x1 || z < s.z0 || z > s.z1) continue;
    const q = distToItem(x, z, s); if (q < d) d = q;
  }
  return d;
}

// ─── 7. 区域判定 & 街道/地块规则 ───
export function districtAt(x, z) {
  if (Math.hypot(x, z) <= CORE.radius) return CORE.id;
  for (const p of PETALS) if (Math.hypot(x - p.x, z - p.z) <= p.r) return p.id;
  return null;
}
export function biomeAt(x, z) {
  if (Math.hypot(x, z) <= CORE.radius) return 'core';
  const th = (bearingOf(x, z) + 360) % 360;
  if (th >= 15 && th < 135) return 'rift';
  if (th >= 195 && th < 315) return 'dune';
  return 'playa';
}

// ─── 8. 20 地标（L01–L03 = 原 frontierPlan.LANDMARKS 原坐标；L04–L20 新增） ───
// role: scan = 停车按 E 扫描（沿用 main.js:774 机制）；photo = 拍照点；job = 合同/货运目标；resource = 资源/升级
const EXT = {
  WX: { role: 'scan', top: 16 }, OR: { role: 'scan', top: 13 }, CR: { role: 'scan', top: 15 },
};
export const LANDMARKS = [
  ...OLD_LANDMARKS.map((l, i) => ({ ...l, id: ['L01','L02','L03'][i], code: l.id, district: 'D0', role: 'scan', top: EXT[l.id].top, scan: true })),
  { id: 'L04', code: 'N-A',  name: ['大静默阵', 'The Quiet Array'],  district: 'N',  x: 170.0,  z: -640.0, r: 8,  top: 22, asset: 'new:dish_field',      role: 'scan+trust' },
  { id: 'L05', code: 'N-B',  name: ['深空钟', 'Deep Space Clock'],   district: 'N',  x: -170.0, z: -640.0, r: 6,  top: 18, asset: 'new:clock_pylon',     role: 'scan+forecast' },
  { id: 'L06', code: 'NE-A', name: ['千轮冢', 'Wheel Graveyard'],    district: 'NE', x: 639.3,  z: -172.8, r: 8,  top: 14, asset: 'new:wheel_stack',     role: 'resource+job' },
  { id: 'L07', code: 'NE-B', name: ['总装龙门', 'Assembly Gantry'],  district: 'NE', x: 469.3,  z: -467.2, r: 8,  top: 18, asset: 'reuse:gantry_service', role: 'scan+job' },
  { id: 'L08', code: 'SE-A', name: ['货柜山', 'Container Mountain'], district: 'SE', x: 639.3,  z: 172.8,  r: 9,  top: 16, asset: 'new:container_stack', role: 'job+scan' },
  { id: 'L09', code: 'SE-B', name: ['风车列', 'Wind Row'],           district: 'SE', x: 469.3,  z: 467.2,  r: 8,  top: 26, asset: 'reuse:solar_wind',    role: 'scan+power' },
  { id: 'L10', code: 'S-A',  name: ['一号井架', 'Headframe No.1'],   district: 'S',  x: 170.0,  z: 640.0,  r: 8,  top: 30, asset: 'new:headframe',       role: 'job+photo' },
  { id: 'L11', code: 'S-B',  name: ['尾矿坝', 'Tailings Dam'],       district: 'S',  x: -170.0, z: 640.0,  r: 9,  top: 12, asset: 'terrain:dam',         role: 'scan+resource' },
  { id: 'L12', code: 'SW-A', name: ['霜谷冰塔', 'Frost Spire'],      district: 'SW', x: -639.3, z: 172.8,  r: 7,  top: 24, asset: 'new:ice_tower',       role: 'scan+water' },
  { id: 'L13', code: 'SW-B', name: ['温室穹顶', 'Greenhouse Dome'],  district: 'SW', x: -469.3, z: 467.2,  r: 9,  top: 16, asset: 'reuse:greenhouse',    role: 'photo+trust' },
  { id: 'L14', code: 'NW-A', name: ['余晖钟楼', 'Afterglow Bell Tower'], district: 'NW', x: -639.3, z: -172.8, r: 6, top: 28, asset: 'new:bell_tower',    role: 'photo+event' },
  { id: 'L15', code: 'NW-B', name: ['悬空花园', 'Hanging Garden'],   district: 'NW', x: -469.3, z: -467.2, r: 9,  top: 14, asset: 'new:sky_garden',      role: 'photo+trust' },
  { id: 'L16', code: 'RF-1', name: ['赤峡之眼', 'Eye of the Rift'],  district: 'rift',  x: 279.5,  z: 1043.2, r: 8,  top: 20, asset: 'new:rift_arch',    role: 'scan+storm' },
  { id: 'L17', code: 'RF-2', name: ['风蚀拱门', 'Wind Arch'],        district: 'rift',  x: 742.5,  z: 742.5,  r: 10, top: 24, asset: 'terrain:arch',     role: 'photo' },
  { id: 'L18', code: 'DS-1', name: ['沙海航标', 'Dune Beacon'],      district: 'dune',  x: -542.5, z: -939.6, r: 6,  top: 26, asset: 'new:beacon_mast',  role: 'scan+nav' },
  { id: 'L19', code: 'DS-2', name: ['坠落的探针', 'Fallen Probe'],   district: 'dune',  x: 520.0,  z: -900.7, r: 9,  top: 10, asset: 'new:probe_wreck',  role: 'scan+salvage' },
  { id: 'L20', code: 'PL-1', name: ['盐壳镜湖', 'Salt Mirror'],      district: 'playa', x: -1085.0, z: 0.0,   r: 10, top: 6,  asset: 'terrain:mirror',   role: 'photo+water' },
];
// 旧 3 座地标坐标内的 collider 仍在 C1 路面上：由 layby 弧（r=193）接管绕行；属性向后兼容：
// contracts.js 读 { x, z, name }；frontier.js 位掩码按 LANDMARKS.length（20 ≤ 31）继续有效。

// ─── 9. 256 m 内容块（9×9；与 m13 128/256/512 m 地形 LOD 嵌套） ───
export const CHUNK = WORLD.chunk; // 256
export function chunkIndex(x, z) {
  return [Math.floor((x + 1152) / CHUNK), Math.floor((z + 1152) / CHUNK)];
}
export const CHUNKS = (() => {
  const out = [];
  for (let cx = 0; cx < 9; cx++) for (let cz = 0; cz < 9; cz++) {
    const x0 = -1152 + cx * CHUNK, z0 = -1152 + cz * CHUNK;
    const nx = Math.min(Math.max(0, x0), x0 + CHUNK), nz = Math.min(Math.max(0, z0), z0 + CHUNK);
    if (Math.hypot(nx, nz) > WORLD.face) continue;   // c00/c08/c80/c88 四角排除 → 77 块
    const cxp = x0 + CHUNK / 2, czp = z0 + CHUNK / 2;
    out.push({
      id: 'c' + cx + cz, cx, cz, x0, z0, size: CHUNK,
      core: cx >= 3 && cx <= 5 && cz >= 3 && cz <= 5,           // 9 块常驻
      biome: biomeAt(cxp, czp),
      petals: PETALS.filter(p => {
        const qx = Math.min(Math.max(p.x, x0), x0 + CHUNK), qz = Math.min(Math.max(p.z, z0), z0 + CHUNK);
        return Math.hypot(p.x - qx, p.z - qz) <= p.r;
      }).map(p => p.id),
    });
  }
  return out;
})();
export const WORLD_SUMMARY = {
  face: WORLD.face, areaKm2: Math.PI * WORLD.face * WORLD.face / 1e6,
  districts: 7, petals: 6, hubs: 6, biomes: 3, landmarks: 20, chunks: CHUNKS.length,
};
