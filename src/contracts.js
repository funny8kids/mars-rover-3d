import { SITES, LANDMARKS } from './world/frontierPlan.js';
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

const TEMPLATES = [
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
    brief: ['沿服务道路巡检三个已通电的反应桩，保持车速低于 8 km/h。', 'Inspect three powered relays along the service roads below 8 km/h.'],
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

function solAt(time = 0) { return Math.max(0, Math.floor(Number(time) / SOL)); }
function clone(v) { return JSON.parse(JSON.stringify(v)); }
function makeOffers(sol) {
  const rnd = seeded(sol + 17);
  const order = TEMPLATES.map((_, i) => i).sort(() => rnd() - .5);
  return order.slice(0, 3).map((idx, slot) => {
    const t = TEMPLATES[idx];
    const pool = t.pool.slice();
    for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
    const targets = pool.slice(0, t.targetCount).map((p, i) => ({ ...p, index: i, visited: false }));
    return { id: `${sol}-${t.type}-${slot}`, type: t.type, title: t.title, brief: t.brief,
      reward: t.reward + sol * 18, mode: t.mode, targets, progress: 0, accepted: false, complete: false };
  });
}

export function loadContracts(time = 0) {
  const raw = read(STORAGE, null), sol = solAt(time);
  if (!raw || raw.version !== 2 || !Array.isArray(raw.offers)) return { version: 2, sol, offers: makeOffers(sol), active: null, credits: 0, completed: 0 };
  // A new Sol rotates the board, but an accepted contract survives until finished or abandoned.
  if (raw.sol !== sol && !raw.active) return { ...raw, sol, offers: makeOffers(sol) };
  return { ...raw, sol, offers: raw.sol === sol ? raw.offers : makeOffers(sol) };
}

export function saveContracts(state) { write(STORAGE, { ...clone(state), version: 2 }); return state; }

export function contractOffers(state) { return state?.offers || []; }
export function activeContract(state) { return state?.active || null; }
export function acceptContract(state, id) {
  if (state.active) return state;
  const offer = state.offers.find(o => o.id === id);
  if (!offer) return state;
  const next = { ...state, active: { ...clone(offer), accepted: true }, offers: state.offers.map(o => ({ ...o, accepted: o.id === id })) };
  return saveContracts(next);
}
export function abandonContract(state) {
  if (!state.active) return state;
  const next = { ...state, active: null, offers: state.offers.map(o => ({ ...o, accepted: false })) };
  return saveContracts(next);
}

// Returns a new state and a small event object. The caller owns feedback, sound and rewards so this
// module stays deterministic and is safe to exercise in a headless playtest.
export function stepContract(state, ctx = {}) {
  const c = state?.active;
  if (!c || c.complete) return { state, event: null };
  const target = c.targets[c.progress];
  if (!target) return { state, event: null };
  const near = Number.isFinite(ctx.distance) ? ctx.distance <= (ctx.radius || 10) : false;
  const stopped = (ctx.speed || 0) < 1.8;
  let trigger = false;
  if (c.mode === 'scan') trigger = near && stopped && !!ctx.tap;
  else if (c.mode === 'dock') trigger = near && stopped && (ctx.docked || !!ctx.tap);
  else if (c.mode === 'collect') trigger = near && !!ctx.collect;
  else if (c.mode === 'storm') trigger = near && (ctx.storm || !!ctx.tap);
  if (!trigger) return { state, event: null };
  const progress = c.progress + 1;
  const complete = progress >= c.targets.length;
  const active = { ...c, progress, complete, targets: c.targets.map((p, i) => i < progress ? { ...p, visited: true } : p) };
  const next = complete
    ? { ...state, active: null, credits: state.credits + c.reward, completed: state.completed + 1, offers: state.offers.map(o => o.id === c.id ? { ...o, complete: true, accepted: false } : { ...o, accepted: false }) }
    : { ...state, active };
  saveContracts(next);
  return { state: next, event: { type: complete ? 'complete' : 'progress', target, progress, total: c.targets.length, reward: complete ? c.reward : 0 } };
}

export function contractRoute(c) { return c?.targets?.map(p => ({ x: p.x, z: p.z })) || []; }
export function contractText(c) {
  if (!c) return null;
  const template = TEMPLATES.find(t => t.type === c.type);
  return { title: tr(...c.title), brief: tr(...(template?.brief || c.brief)), progress: `${c.progress}/${c.targets.length}` };
}

export function createContractBoard({ getState, onAccept, onAbandon }) {
  const state = () => getState();
  const row = (c, active) => {
    const title = tr(...c.title), desc = tr(...c.brief);
    const badge = active ? tr(`进行中 ${c.progress}/${c.targets.length}`, `ACTIVE ${c.progress}/${c.targets.length}`) : `${c.reward} PT`;
    return `<article class="contract-card ${active ? 'active' : ''}"><div class="contract-code">${c.type.toUpperCase()}　/　${badge}</div><h3>${title}</h3><p>${desc}</p><div class="contract-route">${c.targets.map((p, i) => `<span class="${p.visited ? 'done' : ''}">${i + 1} · ${tr(...p.name)}</span>`).join('')}</div>${active ? '<button data-contract-abandon>放弃委托</button>' : `<button data-contract="${c.id}" ${state().active ? 'disabled' : ''}>接受委托</button>`}</article>`;
  };
  return {
    render() {
      const s = state(), active = s.active;
      return `<p class="contract-intro">${tr('委托板每个 Sol 更新一次。选择一条路线，地图会显示目标顺序。完成后获得积分，天气与驾驶表现会改变难度。', 'The board rotates each Sol. Pick one route and the map will show its target order. Credits reward clean driving, weather and route choices change the difficulty.')}</p>${active ? `<section class="contract-active"><div class="section-id">ACTIVE CONTRACT　/　${s.credits} PT</div>${row(active, true)}</section>` : ''}<div class="contract-list">${s.offers.map(c => row(c, false)).join('')}</div><p class="contract-foot">${tr('已完成', 'Completed')} ${s.completed}　·　${tr('远征积分', 'Expedition credits')} ${s.credits}</p>`;
    },
    bind(root) {
      root.querySelectorAll('[data-contract]').forEach(b => b.onclick = () => onAccept(b.dataset.contract));
      root.querySelector('[data-contract-abandon]')?.addEventListener('click', onAbandon);
    },
  };
}

export const contractSol = solAt;
