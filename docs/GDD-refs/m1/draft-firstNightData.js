// DRAFT DATA for the Night-01 vertical slice — canonical name: SOL 388 · 风墙 / The Wall
// (Act I, D2 of the 3A prequel week; see m8 report §11 and narrative-data.json.slice).
// Lives in the member's ultramath directory only; NOT wired into the repo.
// Copy target once approved: src/slice/firstNightData.js
//
// Conventions copied from the 1.4.0 tree:
//   · bilingual strings are [zh, en] tuples rendered with tr(...) from src/expedition.js:4
//   · coordinates are world metres (+X east, +Z south), exact pad positions from props.js:
//       science teleport pad (4,70)      props.js:2202
//       habitat teleport pad (-44,62)    props.js:1965
//       hub teleport pad (-6.77,9.98)    props.js:1431
//       motor teleport pad (1.5,-51.5)   props.js:2233
//     delivery stops reuse deliveries.js:8 (温室 [-54,64]) and deliveries.js:14 (提纯站 [50,85]);
//     depot A is dispatch.js:6 (16,-34).
//
// Design-pace clock: 0 = loadout page open. Driving starts at T_DRIVE = 60 s.
// All beat `at` values are design-pace targets (for tuning + bot assertions), never hard timers:
// the director advances on triggers, and the deadlines below are the only wall-clock rules.

export const SLICE = {
  id: 'night01',                                  // internal / save-key codename; keep stable
  canon: { sol: 388, act: 1, day: 2, title: ['风墙', 'The Wall'] }, // m8 §11; props.js:2475
  name: ['SOL 388 · 风墙', 'SOL 388 · The Wall'],
  saveKey: 'rsb.slice.night01.v1',
  logKey: 'rsb.slice.night01.log',
  T_DRIVE: 60,               // loadout page auto-picks at 45 s and starts driving at 60 s
  autoPickAt: 45,
  dayT: 0.905,               // 21:43, env.dayHold = true (environment.js:29,38)
  spawn: { x: 1.5, z: -51.5, yaw: 0 },  // motor pad, facing +Z (south, toward hub)
  battery0: 0.72,
  onlineAtStart: ['hub', 'motor', 'comms', 'industry'], // science + habitat are the two dark links
  links: ['science', 'habitat'],
  storm: {
    heading: -Math.PI / 4,   // wind toward NE; wall arrives from SW, habitat hit first
    lead: 90,                // arm(lead, heading): front launches 90 s after delivery completes
  },
  deadlines: {               // absolute slice seconds; catch-up table lives in REPORT.md §2.3
    linksDone: 300,          // 5:00 — auto-link whatever is still dark, trust -4
    iceRunFail: 480,         // 8:00 — mark delivery failed, W +10, trust -4, arm storm anyway
    rescueCall: 430,         // 7:10 — if rescue has not started, raise the call now
    rescueFail: 625,         // 10:25 — drone lost, trust -4, continue to clean/letter
    letter: 760,             // 12:40 — auto-open letter if the player has not parked on the pad
    report: 900,             // 15:00 — design pace end; force report at 1080 (18:00) at the latest
    hardStop: 1080,
  },
};

// ── Rig-Lab slice: two loadout cards, both backed by systems that already exist ──────────────
export const LOADOUTS = [
  {
    id: 'motor', key: 1,
    name: ['涡轮增压', 'Turbine'],
    sub: ['整备场 · MOTOR POOL', 'MOTOR POOL · TURBINE'],
    desc: ['冲刺持续 +50%', 'Boost lasts +50%'],
    detail: ['perks.add("motor") → stats.boost 消耗 1/3 → 1/4.5 per s', 'perks.add("motor") → boost drain 1/3 → 1/4.5 per s'],
    site: 'expedition.js:39 (perks.has("motor"))',
    apply: (perks) => perks.add('motor'),
  },
  {
    id: 'inertial', key: 2,
    name: ['惯性导航', 'Inertial nav'],
    sub: ['通讯阵列 · COMMS ARRAY', 'COMMS ARRAY · INERTIAL'],
    desc: ['沙暴中失锁速度 ×0.45 · 地标识别距离 +25%', 'Nav decay in dust ×0.45 · landmark reach +25%'],
    detail: ['slice 修正：NAV.DECAY ×0.45，NAV.LAND_R ×1.25（不直接给 comms 全免疫）',
             'slice modifier: NAV.DECAY ×0.45, NAV.LAND_R ×1.25 (not the full comms immunity)'],
    site: 'main.js:1452,1462,1469 (NAV / perks.has("comms"))',
    apply: () => {},
  },
];

// ── Ice run: soft delivery in campaign context (NOT beginTrial/race; see REPORT.md §3.2) ─────
export const ICE_RUN = {
  name: ['给生活舱的最后一罐水', 'The last water run'],
  limit: 210,                // s from first pickup (design pace uses 160 s)
  hold: 1.4,                 // deliveries.js:40
  radius: 11,                // deliveries.js:37
  maxSpeed: 1.55,            // deliveries.js:38
  fragile: 4,                // deliveries.js:34 (job===2 multiplier)
  hitThreshold: 3,           // deliveries.js:33 (phys.impact > 3)
  hitCooldown: 0.55,         // deliveries.js:35
  stops: [
    { id: 'pickup',     x: 4,   z: 70,  kind: 'pickup', name: ['科研区冷库', 'Science cold store'] },
    { id: 'portA',      x: 16,  z: -34, kind: 'drop',   name: ['自动物流港', 'Cargo port'] },
    { id: 'refinery',   x: 50,  z: 85,  kind: 'drop',   name: ['冰矿提炼厂', 'Ice refinery'] },
    { id: 'greenhouse', x: -54, z: 64,  kind: 'drop',   name: ['温室', 'Greenhouse'] },
  ],
  onDeliver: { addWater: 30, trust: +8 },
  onFail: { addWater: 10, trust: -4 },
};

// ── Rescue: K–01 (m8 INT-102a), reusing patrol constants (frontier.js:38,65-67,71-79) ───────
// Location note: m8's line says “低洼地”; slice places K–01 at 观星丘 (60,0) so the 130.7 m
// greenhouse→hill leg lands inside the 90 s storm warning. Moving it to the outer PODS corner
// (154,154) is the +90 s “加料档” in REPORT.md §6.4.
export const RESCUE = {
  unit: 'K–01',
  at: { x: 60, z: 0 },        // ZONES.night.pos (config.js:67); m8 writes “低洼地”
  pingCooldown: 4,            // frontier.js:47
  lockWindow: 8,              // frontier.js:47
  lockRange: 34,              // frontier.js:62
  radius: 8.5,                // frontier.js:38 patrolRadius
  repairHold: 1.2,            // frontier.js:67
  repairSpeed: 1.5,           // frontier.js:65
  escort: [
    { x: -6.77, z: 9.98, radius: 8.5, name: ['中央广场中继点', 'Plaza relay'] },
    { x: -44, z: 62, radius: 8.5, name: ['生活舱', 'Habitat'] },
  ],
  onHome: { trust: +10 },
  onLost: { trust: -4 },
};

// ── SlicePulse: the first appearance of the 5-gauge City Pulse (m2/m10 contract, 0..1 out) ───
export const PULSE = {
  tick: 0.25,                 // fixed sub-step
  start: { P: 34, W: 42, O: 86, H: 62 },   // percent 0..100
  residents: 24,              // props.js:1976 / i18n.js:26; m8: 12 撤离 + 6 登船 + 6 留城
  weights: { P: 0.35, W: 0.25, O: 0.20, H: 0.20 },
  power: { offlineDrain: 0.13, charge: 1.8, shed: 2.0, filmYield: 0.85 }, // filmYield = main.js FILM.YIELD
  water: { drain: 0.05, pump: 0.035, pumpMinP: 30 },
  oxygen: { scrubMinP: 25, gain: 0.06, drain: 0.08 },
  heat: { gain: 0.10, drain: 0.06, minP: 30 },
  trustStart: 40, trustMax: 100,       // m8 §6.3 base = 40
  trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,
                 criticalOnce: -4, deliveryFail: -4, rescueLost: -4, linkCatchup: -4 },
  // Per-gauge HUD thresholds follow m10 hmi.js: ok >= 0.60, warn >= 0.35, crit >= 0.15.
  gaugeBands: { ok: 0.60, warn: 0.35, crit: 0.15 },
  // Composite block state. Evaluated top-down; first match wins. Down transitions immediate;
  // up transitions need `hold` s inside the new band (REPORT.md §3.1.3).
  states: [
    { id: 'CRITICAL', zh: '危殆', en: 'CRITICAL', tone: '#ff5a4a', rule: 'min(P,W,O,H) < 15 || pulse < 35', hold: 0 },
    { id: 'STRAINED', zh: '告急', en: 'STRAINED', tone: '#ffb140', rule: 'otherwise', hold: 2 },
    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
  ],
};

// ── Cast (m8 §3.1). No invented names. ───────────────────────────────────────────────────────
export const SPEAKERS = {
  echo:    ['基地自动播音', 'Base PA · Echo'],
  bai:     ['气象台 · 白', 'Storm desk · Bai'],
  sun:     ['救援调度 · 隼', 'SAR dispatch · Sun'],
  lin:     ['通讯员 · 林', 'Radio · Lin'],
  xiaoman: ['夜班调度 · 小满', 'Night dispatch · Xiaoman'],
  oldk:    ['黎明号 · 老K', 'Dawn-7 · Old K'],
};

// ── m8's six canonical scripts (full text lives in m8/narrative-data.json.slice.scripts;
//    do NOT duplicate the text here — import or copy verbatim at integration time). ───────────
export const CANON_SCRIPTS = [
  { id: 'PA-102',    when: 'loadout_open',  dur: 18 },
  { id: 'WX-102',    when: 'sortie',        dur: 20 },
  { id: 'INT-102a',  when: 'rescue_call',   dur: 20 },
  { id: 'INT-102c',  when: 'aftermath',     dur: 15 },
  { id: 'SIX-102',   when: 'letter',        dur: 75 },  // closing transmission; replaces a written letter
  { id: 'INT-102b',  when: 'wreck_optional', dur: 20 }, // optional: wreck field (−60,0) beacon, outside the 15-min path
];

// ── m1 system nudges: short, non-canonical, flagged for m8 review. Speaker ids above. ────────
export const NUDGES = [
  { id: 'N01', when: 'sortie_done',   by: 'xiaoman', zh: '生活舱和科研区掉线了。先去光台并网。', en: 'Habitat and Science are off the grid. Get to the pads and link them.' },
  { id: 'N02', when: 'first_link',    by: 'xiaoman', zh: '并上了。左上角——生活舱的脉搏。', en: "Link's up. Top left — the habitat's pulse." },
  { id: 'N03', when: 'links_done',    by: 'xiaoman', zh: '电回来了，水还在掉。冷库有冰芯。', en: 'Power is back. Water is still falling. The cold store has ice cores.' },
  { id: 'N04', when: 'pickup',        by: 'xiaoman', zh: '别急刹，别撞。冰芯经不起。', en: "Easy on the brakes. The cores won't take a hit." },
  { id: 'N05', when: 'delivered',     by: 'bai',     zh: '它比预报快。九十秒后前沿启动。', en: "It's faster than forecast. Front launches in ninety seconds." },
  { id: 'N06', when: 'rescue_repaired', by: 'sun',   zh: '信号回来了。带它回生活舱。', en: "Signal's back. Take it to the habitat." },
  { id: 'N07', when: 'aftermath',     by: 'bai',     zh: '风暴过去了。光台积灰，出力掉了一半——长按 F 吹扫。', en: 'Storm’s gone. The arrays are coated — half yield. Hold F and blow them clean.' },
  { id: 'N08', when: 'report',        by: 'xiaoman', zh: '收班。下一班 Sol 389，六盏灯。', en: 'Shift over. Next: Sol 389, six lamps.' },
];

// ── K1 preview card (m8 §6.1; real K1 is Sol 393 — slice shows it read-only, writes nothing) ──
export const K1_PREVIEW = {
  id: 'K1', title: ['第一度电', 'The First Watt'],
  prompt: ['复电后的第一度电先给谁？', 'Where does the first restored kilowatt go?'],
  options: [
    { key: 'heat',       zh: '生活舱供暖', en: 'Heat the habitat',    note: '热 +6 · 信任 +2' },
    { key: 'greenhouse', zh: '温室补光',   en: 'Light the greenhouse', note: '水 +4 · 信任 +1' },
    { key: 'comms',      zh: '通讯阵列',   en: 'Power the comms array', note: '信任 +2 · 解锁全图信标' },
  ],
};

// ── Director beats. `at` = design-pace target (s); `deadline` = wall-clock catch-up (s or null). ─
export const BEATS = [
  { id: 'B0_loadout',   act: 0, at: 0,   deadline: 45,   exit: 'loadout_chosen' },
  { id: 'B1_sortie',    act: 0, at: 60,  deadline: null, exit: 'reached(science|habitat, 14)' },
  { id: 'B2_link',      act: 1, at: 95,  deadline: 300,  exit: 'links_done' },
  { id: 'B3_ice',       act: 1, at: 170, deadline: 480,  exit: 'ice_done|ice_failed' },
  { id: 'B4_warning',   act: 2, at: 375, deadline: null, exit: 'storm_armed' },
  { id: 'B5_search',    act: 2, at: 410, deadline: 430,  exit: 'rescue_locked' },
  { id: 'B6_repair',    act: 2, at: 470, deadline: null, exit: 'rescue_repaired' },
  { id: 'B7_escort',    act: 2, at: 495, deadline: 625,  exit: 'rescue_home|rescue_lost' },
  { id: 'B8_aftermath', act: 3, at: 541, deadline: null, exit: 'aftermath_event' },
  { id: 'B9_clean',     act: 3, at: 565, deadline: null, exit: 'films_low|report' },
  { id: 'B10_letter',   act: 3, at: 670, deadline: 760,  exit: 'letter_done' },
  { id: 'B11_report',   act: 3, at: 750, deadline: 1080, exit: 'closed', auto: 900 },
];

// ── Telemetry event names (rsb.slice.night01.log) ────────────────────────────────────────────
export const TELEMETRY = [
  'beat', 'loadout', 'radio', 'link', 'pulse_state', 'pickup', 'stop', 'deliver', 'damage',
  'storm_arm', 'storm_phase', 'ping', 'repair', 'escort', 'rescue', 'film_warn', 'lance_start',
  'lance_end', 'clean', 'letter', 'k1_preview', 'report', 'stuck', 'fps',
];

// ── Score weights (REPORT.md §3.7.1). 100-point scale; grades S>=92, A>=78, B>=62, C<62. ─────
export const SCORE = {
  weights: { pulseAvg: 0.30, rescue: 0.20, integrity: 0.15, dust: 0.15, trust: 0.20 },
  grades: [[92, 'S'], [78, 'A'], [62, 'B'], [0, 'C']],
  // trust term = trust/100; dust = 1 − max(habitat.film, science.film) at the moment the letter opens
};
