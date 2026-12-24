// Garage swatches in sRGB. Index zero uses the original, full-precision GLB
// material values at render time. Indices are also stored in player saves.
export const LIVERIES = [
  {
    zh: '初航', en: 'First Light', body: '#F5EEDC', accent: '#FF6D1E',
  },
  {
    zh: '极冰', en: 'Polar Ice', body: '#8CF5E7', accent: '#135ACB',
    alloy: '#BEDDEA', graphite: '#223B53', cell: '#17335B',
    roughness: .24, metalness: .18,
  },
  {
    zh: '绯樱', en: 'Sakura', body: '#FFD3DE', accent: '#C71F59',
    alloy: '#E7AB9D', graphite: '#422839', cell: '#462C50',
    roughness: .27, metalness: .12,
  },
  {
    zh: '闪电', en: 'Voltage', body: '#E0FC48', accent: '#176553',
    alloy: '#BFD4BF', graphite: '#152E31', cell: '#114341',
    roughness: .44, metalness: .06,
  },
  {
    zh: '日蚀', en: 'Eclipse', body: '#FFD16A', accent: '#242039',
    alloy: '#EAC178', graphite: '#484356', cell: '#30274C',
    roughness: .30, metalness: .42,
  },
  {
    zh:'夜航', en:'Nightfall', body:'#4436A8', accent:'#5DFFDF',
    graphite:'#15182E', alloy:'#88BADD', cell:'#202951',
    roughness:.22, metalness:.32,
  },
  {
    zh:'极光', en:'Aurora', body:'#31C8BB', accent:'#FD6744',
    graphite:'#1A1740', alloy:'#D4BBFF', cell:'#28244B',
    roughness:.21, metalness:.57,
  },
  {
    zh:'搜救队',en:'Lifeline',body:'#EF3E25',accent:'#FFF1CD',alloy:'#F2AB45',
    graphite:'#1F2A39',cell:'#184551',roughness:.24,metalness:.29,
  },
];

// Unlock pacing for the eight swatches (WP-F4). The old garage condition list was
// hard-coded in ui/garage.js and four of the seven awards could be farmed from the title
// screen in ~5 minutes (audit m3 §1.3): one night-shift order unlocked Sakura, that same
// 2-minute shift stamped all four pit bays for Aurora, and the old gold pars let a
// no-boost bot take Voltage on trial 1 in 30 s. Each entry below is the single source
// of truth for its swatch; expedition.js reads it from `liveryReady` whenever an award
// is written, so an older save keeps every boolean it already earned.
//   kind 'always'  -> owned from the first run
//   kind 'perfect' -> cumulative perfect links across runs (missable same-run goal retired)
//   kind 'service' -> 3 distinct delivery routes OR one 1,800 PT night shift
//   kind 'golds'   -> gold (or platinum) on all three time-trial courses
//   kind 'campaign'-> launch + booster recovery
//   kind 'letters' -> all six Afterglow letters
//   kind 'stamps'  -> campaign + four pit-bay stamps + silver on all three trials
//   kind 'rescue'  -> campaign + gold on all three trials + any platinum + four-drone win
export const LIVERY_UNLOCKS = [
  { id: 'first-light', kind: 'always', goal: ['初始涂装', 'Standard paint'], need: 0 },
  { id: 'polar-ice', kind: 'perfect', goal: ['累计精准并网 5 次', '5 perfect links total'], need: 5 },
  { id: 'sakura', kind: 'service', goal: ['完成 3 条不同货运路线，或单班夜班 ≥ 1800 PT', '3 delivery routes, or a 1800 PT night shift'], need: 3 },
  { id: 'voltage', kind: 'golds', goal: ['三条计时赛全部夺得金牌', 'Gold on all three time trials'], need: 3 },
  { id: 'eclipse', kind: 'campaign', goal: ['完成发射与回收', 'Launch the ship and recover the booster'], need: 1 },
  { id: 'nightfall', kind: 'letters', goal: ['找齐留给 06 号的六封信', 'Find all six letters for RD–06'], need: 6 },
  { id: 'aurora', kind: 'stamps', goal: ['三条计时赛全银 + 四站补给位盖章 + 完成主线（夜班不计）', 'Silver on all 3 trials, 4 pit-bay stamps and the campaign (no night-shift stamps)'], need: 4 },
  { id: 'lifeline', kind: 'rescue', goal: ['完成主线、三条计时赛全金、任意计时赛白金并护送四架巡检机返航', 'Finish the campaign, gold all three trials, take a time-trial platinum and return all four drones'], need: 1 },
];

// Progress is a plain snapshot built by expedition.js `progressState()`; livery.js has
// no imports so it can also be unit-tested standalone (and so the garage order stays a
// one-way edge: expedition -> livery, never back).
const n = v => Number.isFinite(Number(v)) ? Number(v) : 0;

export function liveryProgress(i, prog = {}) {
  const u = LIVERY_UNLOCKS[i] || LIVERY_UNLOCKS[0];
  const campaign = prog.campaign === true || prog.campaign === 1;
  let have = 0, done = false;
  switch (u.kind) {
    case 'always': have = 1; done = true; break;
    case 'perfect': have = n(prog.perfect); done = have >= u.need; break;
    case 'service': {
      const deliveries = n(prog.deliveries), nightBest = n(prog.nightBest);
      have = Math.max(deliveries, nightBest >= 1800 ? u.need : 0);
      done = deliveries >= u.need || nightBest >= 1800;
      break;
    }
    case 'golds': {
      const tiers = Array.isArray(prog.trialTiers) ? prog.trialTiers : [4, 4, 4];
      have = tiers.slice(0, 3).filter(t => t <= 1).length;
      done = have >= u.need;
      break;
    }
    case 'campaign': have = campaign ? 1 : 0; done = campaign; break;
    case 'letters': have = n(prog.letters); done = have >= u.need; break;
    case 'stamps': {
      const tiers = Array.isArray(prog.trialTiers) ? prog.trialTiers : [4, 4, 4];
      const silverAll = tiers.length >= 3 && tiers.slice(0, 3).every(t => t <= 2);
      have = n(prog.stamps);
      done = campaign && have >= u.need && silverAll;
      break;
    }
    case 'rescue': {
      const rescues = n(prog.rescues);
      const tiers = Array.isArray(prog.trialTiers) ? prog.trialTiers : [4, 4, 4];
      const goldsOk = tiers.slice(0, 3).filter(t => t <= 1).length >= 3;
      const platinumOk = tiers.slice(0, 3).some(t => t === 0);
      have = rescues >= 1 ? 1 : 0;
      done = campaign && goldsOk && platinumOk && rescues >= 1;
      break;
    }
  }
  return { have, need: u.need, done, goal: u.goal, kind: u.kind };
}

export function liveryReady(i, prog = {}, legacy = null) {
  if (i === 0) return true;
  // Old saves keep every award they already own; requirements only gate new awards.
  if (legacy && legacy[i] === true) return true;
  return liveryProgress(i, prog).done;
}

export function liveryStatus(prog = {}, legacy = null) {
  return LIVERIES.map((l, i) => {
    const p = liveryProgress(i, prog);
    return { index: i, zh: l.zh, en: l.en, ...p, ready: liveryReady(i, prog, legacy) };
  });
}
