import { SITES, LANDMARKS, PODS } from './world/frontierPlan.js';
import { ZONES } from './config.js';
import { read, write, tr } from './expedition.js';

// The campaign used to be a fixed four-step checklist. The checklist is still the clear first run,
// while contracts provide a repeatable endgame loop that reuses the authored map, weather and trials.
// Everything here is data-first so the board can grow without another branch in main.js.
const STORAGE = 'rsb.contracts.v2';
const SOL = 300;
const seeded = n => {
  let x = (n | 0) ^ 0x9e3779b9;
  return () => {
    x = Math.imul(x ^ x >>> 16, 0x45d9f3b) | 0;
    x = Math.imul(x ^ x >>> 16, 0x45d9f3b) | 0;
    return ((x ^ x >>> 16) >>> 0) / 4294967296;
  };
};

const point = (x, z, name, kind = 'station') => ({ x, z, name, kind });
const stationPoints = SITES.map(s => point(s.x, s.z, s.name, 'station'));
const landmarkPoints = LANDMARKS.map(l => point(l.x, l.z, l.name, 'landmark'));
const districtPoints = Object.entries(ZONES)
  .filter(([, z]) => z.padHeight !== undefined)
  .map(([key, z]) => point(z.pos[0], z.pos[1], [z.name, key], 'district'));

export const TEMPLATES = [
  {
    type: 'survey',
    title: ['边缘测绘', 'Rim survey'],
    brief: ['在沙暴边缘记录三处远端地标。停车后按 E 扫描。', 'Log three remote landmarks at the storm rim. Stop and press E to scan.'],
    reward: 420,
    targetCount: 3,
    pool: landmarkPoints,
    mode: 'scan',
  },
  {
    type: 'relay',
    title: ['电网巡回', 'Grid circuit'],
    brief: ['沿服务道路巡检三个反应桩，停稳（低于 6.5 km/h）后按 E 确认。', 'Inspect three relays along the service roads. Stop below 6.5 km/h, then press E.'],
    reward: 520,
    targetCount: 3,
    pool: districtPoints,
    mode: 'dock',
  },
  {
    type: 'sample',
    title: ['晶体取样', 'Crystal run'],
    brief: ['在天气转坏前回收两处晶体样本，连续完成可获得额外电力。', 'Recover two crystal sites before the weather turns. A clean chain restores power.'],
    reward: 600,
    targetCount: 2,
    pool: [point(86, 60, ['样本带 A', 'Sample band A'], 'sample'), point(-80, 66, ['样本带 B', 'Sample band B'], 'sample'), point(95, -30, ['样本带 C', 'Sample band C'], 'sample'), point(-30, 95, ['样本带 D', 'Sample band D'], 'sample')],
    mode: 'collect',
  },
  {
    type: 'storm',
    title: ['风暴压测', 'Storm stress test'],
    brief: ['在风暴天气中绕行两座外环站，保持货物完整度。', 'Run two outer stations during a storm while keeping the cargo intact.'],
    reward: 760,
    targetCount: 2,
    pool: stationPoints,
    mode: 'storm',
  },
];

// Extra authored anchors (no invented coordinates): the four patrol drone docks sit on the outer
// corners (frontierPlan.PODS), and the last two sample bands are the remaining visible sites from
// props.js. Both widen the route pools so the Sol-rotated variants can pick genuinely new routes.
const podPoints = PODS.map((p, i) => point(p.x, p.z, [`巡检机坞 ${i + 1}`, `Patrol dock ${i + 1}`], 'landmark'));
const samplePoints = [
  ...TEMPLATES.find(t => t.type === 'sample').pool,
  point(35, -92, ['样本带 E', 'Sample band E'], 'sample'),
  point(-90, -35, ['样本带 F', 'Sample band F'], 'sample'),
];
const corePoints = ['hub', 'launch', 'motor'].map(key => districtPoints.find(p => p.name[1] === key));

// Every template owns three route variants that rotate with the Sol, so the board is not the same
// four cards renamed. `pool` is either a point list or a function(sol) for paired routes; `fixed`
// keeps the authored order instead of shuffling it (used by the opposite-station crosswind run).
export const VARIANTS = {
  survey: [
    { key: 'landmark', name: ['地标线', 'Landmark line'], brief: ['在沙暴边缘记录三处远端地标。停车后按 E 扫描。', 'Log the three remote landmarks at the storm rim. Stop and press E to scan.'], pool: landmarkPoints, count: 3 },
    { key: 'pod', name: ['机坞线', 'Dock line'], brief: ['沿外环扫描三处巡检机坞。停车后按 E 扫描。', 'Scan three patrol docks on the outer ring. Stop and press E to scan.'], pool: podPoints, count: 3 },
    { key: 'wide', name: ['外环长线', 'Outer sweep'], brief: ['在沙暴边缘记录三处外环目标（地标或机坞）。停车后按 E 扫描。', 'Log three outer-ring targets, landmark or dock. Stop and press E to scan.'], pool: [...landmarkPoints, ...podPoints], count: 3 },
  ],
  relay: [
    { key: 'grid', name: ['城区电网', 'City grid'], brief: ['沿服务道路巡检三个反应桩，停稳（低于 6.5 km/h）后按 E 确认。', 'Inspect three relays along the service roads. Stop below 6.5 km/h, then press E.'], pool: districtPoints, count: 3 },
    { key: 'core', name: ['核心三区', 'Core three'], brief: ['巡检中央广场、星舰发射台与车辆整备场三个核心反应桩。停稳后确认。', 'Inspect the hub, launch pad and motor pool relays. Stop to confirm.'], pool: corePoints, count: 3 },
    { key: 'ring', name: ['外环两站', 'Outer pair'], brief: ['巡检两座外环站的反应桩。停稳后按 E 确认。', 'Inspect relays at two outer stations. Stop and press E to confirm.'], pool: stationPoints, count: 2 },
  ],
  sample: [
    { key: 'near', name: ['近带取样', 'Near bands'], brief: ['在天气转坏前回收两处近带晶体样本。靠近后按 E 回收。', 'Recover two near-band crystal sites before the weather turns. Get close and press E.'], pool: samplePoints.slice(0, 4), count: 2 },
    { key: 'far', name: ['远带取样', 'Far bands'], brief: ['前往荒野外圈回收两处晶体样本。靠近后按 E 回收。', 'Head to the outer bands and recover two crystal sites. Get close and press E.'], pool: [samplePoints[4], samplePoints[5], samplePoints[2], samplePoints[3]], count: 2 },
    { key: 'all', name: ['晶体普查', 'Full survey'], brief: ['回收三处晶体样本，覆盖任意样本带。靠近后按 E 回收。', 'Recover three crystal sites from any band. Get close and press E.'], pool: samplePoints, count: 3 },
  ],
  storm: [
    { key: 'pair', name: ['双站压测', 'Two-station test'], brief: ['在风暴中抵达两座外环站，按 E 确认交付。', 'Reach two outer stations in the storm and press E to confirm.'], pool: stationPoints, count: 2 },
    { key: 'ring', name: ['三站环测', 'Three-station ring'], brief: ['在风暴中绕行三座外环站，按 E 确认交付。', 'Run three outer stations in the storm and press E to confirm.'], pool: stationPoints, count: 3 },
    { key: 'cross', name: ['对穿压测', 'Crosswind test'], brief: ['在风暴中依次抵达一对相对的外环站，按 E 确认交付。', 'Reach a pair of opposite outer stations in the storm and press E to confirm.'], fixed: true, count: 2,
      pool: sol => sol % 2 ? [stationPoints[1], stationPoints[3], stationPoints[0], stationPoints[2]] : [stationPoints[0], stationPoints[2], stationPoints[1], stationPoints[3]] },
  ],
};
const TYPE_POOL = {
  survey: [...landmarkPoints, ...podPoints],
  relay: districtPoints,
  sample: samplePoints,
  storm: stationPoints,
};

// One shared modifier is attached to each offer. Slots step through the table, so a board always
// carries three different twists and the missing one rotates in on the next Sol.
export const MODIFIERS = [
  { key: 'standard', name: ['标准', 'Standard'], brief: ['', ''], mult: 1 },
  { key: 'pinpoint', name: ['精准', 'Pinpoint'], brief: ['精准：须进入目标内圈（半径 60%）才算抵达，奖励 +15%。', 'Pinpoint: arrive inside the inner 60% of the ring, +15% reward.'], mult: 1.15, zone: .6 },
  { key: 'steady', name: ['稳停', 'Steady'], brief: ['稳停：抵达时车速须低于 3.6 km/h，奖励 +10%。', 'Steady: arrive below 3.6 km/h, +10% reward.'], mult: 1.1, steady: 1 },
  { key: 'extended', name: ['加长', 'Extended'], brief: ['加长：路线额外增加一个目标，奖励 +25%。', 'Extended: one extra target on the route, +25% reward.'], mult: 1.25, extra: 1 },
];

// Reward curve (docs/GDD/08-rig-lab.md §7.2): the 1.4 rule was reward: t.reward + sol * 18 with
// no ceiling (5,080 PT for one storm contract at Sol 240). The capped form multiplies the base by
// an Act factor (1.0 / 1.1 / 1.2, 28 Sols per Act per docs/GDD/04 §§1.1/3), adds the Sol bonus only
// for the first five Sols, then applies the modifier multiplier; every step is rounded to 5 PT.
const ACT_MUL = [1, 1.1, 1.2];
const SOLS_PER_ACT = 28;
const SOL_BONUS = 18;
const SOL_BONUS_CAP = 5;
const PERFECT_SHARE = .15;
const STREAK_STEP = 10;
const STREAK_CAP = 5;

function solAt(time = 0) { return Math.max(0, Math.floor(Number(time) / SOL)); }
function actAt(sol) { return Math.min(3, Math.floor(Math.max(0, sol) / SOLS_PER_ACT) + 1); }
function round5(x) { return Math.round(x / 5) * 5; }
function clone(v) { return JSON.parse(JSON.stringify(v)); }
function shuffle(list, rnd) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}
export function rewardFor(t, sol, mod = MODIFIERS[0]) {
  return round5(t.reward * ACT_MUL[actAt(sol) - 1] * mod.mult) + SOL_BONUS * Math.min(Math.max(0, sol), SOL_BONUS_CAP);
}
function perfectBonusFor(reward) { return round5(reward * PERFECT_SHARE); }
function joinBrief(a, b) { return [a[0] + (b[0] ? ' ' + b[0] : ''), a[1] + (b[1] ? ' ' + b[1] : '')]; }
const modifierOf = c => MODIFIERS.find(m => m.key === c?.modifier) || MODIFIERS[0];

// Seeded Fisher-Yates replaces the old `.sort(() => rnd() - .5)` comparator shuffle, which was
// neither uniform nor a valid ordering: over Sol 0..99 it dealt relay 93 / survey 68 / sample 72 /
// storm 67 times (75 expected) and put survey in slot 0 36 times vs 16 in slot 2 (25 expected).
export function makeOffers(sol) {
  const rnd = seeded(sol + 17);
  const order = shuffle(TEMPLATES.map((_, i) => i), rnd);
  return order.slice(0, 3).map((idx, slot) => {
    const t = TEMPLATES[idx];
    const list = VARIANTS[t.type];
    const variant = list[(sol + slot * 2 + idx) % list.length];
    const mod = MODIFIERS[(sol + slot) % MODIFIERS.length];
    const basePool = typeof variant.pool === 'function' ? variant.pool(sol) : variant.pool;
    const count = variant.count + (mod.extra || 0);
    let pool = variant.fixed ? basePool.slice() : shuffle(basePool, rnd);
    if (pool.length < count) pool = pool.concat(shuffle(TYPE_POOL[t.type].filter(p => !pool.includes(p)), rnd));
    const targets = pool.slice(0, count).map((p, i) => ({ ...p, index: i, visited: false }));
    const reward = rewardFor(t, sol, mod);
    return { id: `${sol}-${t.type}-${slot}`, type: t.type, title: t.title, brief: joinBrief(variant.brief, mod.brief),
      variant: variant.key, variantName: variant.name, modifier: mod.key, modifierName: mod.name,
      reward, perfectBonus: perfectBonusFor(reward), mode: t.mode, targets, progress: 0, accepted: false, complete: false };
  });
}

export function loadContracts(time = 0) {
  const raw = read(STORAGE, null), sol = solAt(time);
  if (!raw || raw.version !== 2 || !Array.isArray(raw.offers)) return { version: 2, sol, offers: makeOffers(sol), active: null, credits: 0, completed: 0, streak: 0, best: 0 };
  // A new Sol rotates the board, but an accepted contract survives until finished or abandoned.
  return { ...raw, sol, offers: raw.sol === sol ? raw.offers : makeOffers(sol), streak: raw.streak || 0, best: raw.best || 0 };
}

export function saveContracts(state) { write(STORAGE, { ...clone(state), version: 2 }); return state; }

export function contractOffers(state) { return state?.offers || []; }
export function activeContract(state) { return state?.active || null; }
export function acceptContract(state, id) {
  if (state.active) return state;
  const offer = state.offers.find(o => o.id === id);
  if (!offer || offer.complete) return state;
  const next = { ...state, active: { ...clone(offer), accepted: true, perfect: true }, offers: state.offers.map(o => ({ ...o, accepted: o.id === id })) };
  return saveContracts(next);
}
export function abandonContract(state) {
  if (!state.active) return state;
  const next = { ...state, active: null, streak: 0, offers: state.offers.map(o => ({ ...o, accepted: false })) };
  return saveContracts(next);
}

// Returns a new state and a small event object. The caller owns feedback, sound and rewards so this
// module stays deterministic and is safe to exercise in a headless playtest.
// Mode verbs (docs/GDD/04 §3.1): storm requires the storm AND the E confirm (no clear-sky tap
// fallback); dock/scan still accept the pad or E. The active contract tracks `perfect`: a clean
// run stays perfect only while every target is reached in the inner half of its ring at < 3.6 km/h.
export function stepContract(state, ctx = {}) {
  const c = state?.active;
  if (!c || c.complete) return { state, event: null };
  const target = c.targets[c.progress];
  if (!target) return { state, event: null };
  const mod = modifierOf(c);
  const radius = ctx.radius || 10;
  const near = Number.isFinite(ctx.distance) ? ctx.distance <= radius * (mod.zone || 1) : false;
  const speed = Number.isFinite(ctx.speed) ? ctx.speed : 0;
  const stopped = speed < 1.8;
  let trigger = false;
  if (c.mode === 'scan') trigger = near && stopped && !!ctx.tap;
  else if (c.mode === 'dock') trigger = near && stopped && (ctx.docked || !!ctx.tap);
  else if (c.mode === 'collect') trigger = near && !!ctx.collect;
  else if (c.mode === 'storm') trigger = near && !!ctx.storm && !!ctx.tap;
  if (trigger && mod.steady && speed >= mod.steady) trigger = false;
  if (!trigger) return { state, event: null };
  const perfect = c.perfect !== false && Number.isFinite(ctx.distance) && ctx.distance <= radius * 0.5 && speed < 1.0;
  const progress = c.progress + 1;
  const complete = progress >= c.targets.length;
  const active = { ...c, progress, complete, perfect, targets: c.targets.map((p, i) => i < progress ? { ...p, visited: true } : p) };
  const streakBonus = complete ? Math.min(state.streak || 0, STREAK_CAP) * STREAK_STEP : 0;
  const bonus = complete ? (perfect ? (c.perfectBonus || 0) : 0) + streakBonus : 0;
  const streak = complete ? (state.streak || 0) + 1 : (state.streak || 0);
  const next = complete
    ? { ...state, active: null, credits: state.credits + c.reward + bonus, completed: state.completed + 1, streak, best: Math.max(state.best || 0, streak), offers: (state.offers || []).map(o => o.id === c.id ? { ...o, complete: true, accepted: false } : { ...o, accepted: false }) }
    : { ...state, active };
  saveContracts(next);
  return { state: next, event: { type: complete ? 'complete' : 'progress', target, progress, total: c.targets.length, reward: complete ? c.reward + bonus : 0, bonus, perfect } };
}

export function contractRoute(c) { return c?.targets?.map(p => ({ x: p.x, z: p.z })) || []; }
export function contractText(c) {
  if (!c) return null;
  const template = TEMPLATES.find(t => t.type === c.type);
  return { title: tr(...c.title), brief: tr(...(c.brief || template?.brief || ['', ''])), progress: `${c.progress}/${c.targets.length}` };
}

export function createContractBoard({ getState, onAccept, onAbandon }) {
  const state = () => getState();
  const tag = c => [c.variantName ? tr(...c.variantName) : '', c.modifierName ? tr(...c.modifierName) : ''].filter(Boolean).join(' · ');
  const row = (c, active) => {
    const title = tr(...c.title), desc = tr(...c.brief);
    const badge = active ? tr(`进行中 ${c.progress}/${c.targets.length}`, `ACTIVE ${c.progress}/${c.targets.length}`) : c.complete ? tr('已完成', 'DONE') : `${c.reward} PT`;
    const bonus = c.complete ? '' : (c.perfectBonus ? `　·　${tr('完美', 'Perfect')} +${c.perfectBonus} PT` : '');
    const keep = active && c.perfectBonus ? (c.perfect === false ? tr('完美路线已失', 'Perfect route lost') : tr('完美路线保持中', 'Perfect route alive')) : '';
    const disabled = state().active || c.complete ? 'disabled' : '';
    return `<article class="contract-card ${active ? 'active' : ''}${c.complete ? ' complete' : ''}"><div class="contract-code">${c.type.toUpperCase()}　/　${badge}${bonus}</div>${tag(c) ? `<div class="contract-code">${tag(c)}</div>` : ''}<h3>${title}</h3><p>${desc}</p><div class="contract-route">${c.targets.map((p, i) => `<span class="${p.visited ? 'done' : ''}">${i + 1} · ${tr(...p.name)}</span>`).join('')}</div>${active ? `${keep ? `<p class="contract-code">${keep}</p>` : ''}<button data-contract-abandon>放弃委托</button>` : `<button data-contract="${c.id}" ${disabled}>接受委托</button>`}</article>`;
  };
  return {
    render() {
      const s = state(), active = s.active, streak = s.streak || 0;
      const nextBonus = Math.min(streak, STREAK_CAP) * STREAK_STEP;
      return `<p class="contract-intro">${tr('委托板每个 Sol 更新一次。路线、变体与修饰每 Sol 轮换；每个目标都停在目标内圈（半径 50%）且低于 3.6 km/h 可拿完美奖励（+15%）；连续完成累积连胜奖励（放弃会清零）。', 'The board rotates each Sol, including route variants and modifiers. Reach every target inside the inner half of its ring below 3.6 km/h to earn the perfect bonus (+15%); consecutive completions build a streak bonus (abandoning resets it).')}</p>${active ? `<section class="contract-active"><div class="section-id">ACTIVE CONTRACT　/　${s.credits} PT</div>${row(active, true)}</section>` : ''}<div class="contract-list">${s.offers.map(c => row(c, false)).join('')}</div><p class="contract-foot">${tr('已完成', 'Completed')} ${s.completed}　·　${tr('远征积分', 'Expedition credits')} ${s.credits} PT　·　${tr('连胜', 'Streak')} ${streak}（${tr('下一单', 'next')} +${nextBonus} PT）</p>`;
    },
    bind(root) {
      root.querySelectorAll('[data-contract]').forEach(b => b.onclick = () => onAccept(b.dataset.contract));
      root.querySelector('[data-contract-abandon]')?.addEventListener('click', onAbandon);
    },
  };
}

export const contractSol = solAt;
