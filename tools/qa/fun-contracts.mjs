#!/usr/bin/env node
// WP-F1 · fun-contracts QA — run from the repo root:
//   .scratch/node/bin/node tools/qa/fun-contracts.mjs
// Exercises src/contracts.js headlessly with the same browser mocks used by the swarm runbook.
// Sections: static anchors · determinism · Fisher-Yates fairness · reward cap / 100-Sol curve ·
// 100-Sol offer diversity · accept/step/complete/abandon flows · legacy save compatibility ·
// board render/bind · main.js import compatibility.
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

globalThis.localStorage = { _d: {}, getItem(k) { return this._d[k] ?? null; }, setItem(k, v) { this._d[k] = String(v); }, removeItem(k) { delete this._d[k]; } };
globalThis.document = {
  body: { classList: { add() {}, remove() {}, toggle() {} }, appendChild() {} },
  getElementById() { return null; }, createElement() { return { style: { setProperty() {} }, classList: { add() {} }, append() {} }; },
  addEventListener() {}, querySelectorAll() { return []; },
};
globalThis.window = globalThis;

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const SRC = readFileSync(resolve(ROOT, 'src/contracts.js'), 'utf8');
const MAIN = readFileSync(resolve(ROOT, 'src/main.js'), 'utf8');
const K = await import('../../src/contracts.js');
const K2 = await import('../../src/contracts.js?fresh=1');
const { RIM } = await import('../../src/config.js');

let checks = 0, fails = 0;
const check = (name, cond, detail = '') => { checks++; if (!cond) fails++; console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail !== '' ? `  [${detail}]` : ''}`); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const numbersFinite = (v, path = '') => {
  if (typeof v === 'number') return Number.isFinite(v) ? null : path;
  if (Array.isArray(v)) { for (let i = 0; i < v.length; i++) { const r = numbersFinite(v[i], `${path}[${i}]`); if (r) return r; } }
  else if (v && typeof v === 'object') { for (const k of Object.keys(v)) { const r = numbersFinite(v[k], `${path}.${k}`); if (r) return r; } }
  return null;
};
const freshStorage = () => { globalThis.localStorage._d = {}; };
const fresh = (sol = 0) => { freshStorage(); return K.loadContracts(sol * 300); };
const radiusOf = t => t.kind === 'landmark' ? 12 : 16;
const idealCtx = (c, target, extra = {}) => ({
  distance: 1, speed: 0.5, radius: radiusOf(target), tap: true,
  collect: c.mode === 'collect', docked: c.mode === 'dock', storm: c.mode === 'storm', ...extra,
});
const completeAll = (state, extra = {}) => {
  let s = state, events = [];
  while (s.active) {
    const c = s.active, target = c.targets[c.progress];
    const res = K.stepContract(s, idealCtx(c, target, extra));
    events.push(res.event);
    if (!res.event) break;
    s = res.state;
  }
  return { state: s, events };
};

// ── 0. static surface + legacy anchors ────────────────────────────────────────────────
console.log('\n== 0. static API surface / anchors ==');
const legacyExports = ['loadContracts', 'saveContracts', 'contractOffers', 'activeContract', 'acceptContract', 'abandonContract', 'stepContract', 'contractRoute', 'contractText', 'createContractBoard', 'contractSol'];
check('legacy exports all present', legacyExports.every(k => typeof K[k] === 'function'), legacyExports.filter(k => typeof K[k] !== 'function').join(',') || '11/11');
check('additive QA exports present', ['makeOffers', 'rewardFor', 'TEMPLATES', 'VARIANTS', 'MODIFIERS'].every(k => K[k] !== undefined));
check('save key unchanged', SRC.includes("const STORAGE = 'rsb.contracts.v2';"));
check('SOL=300 unchanged', SRC.includes('const SOL = 300;') && K.contractSol(299) === 0 && K.contractSol(300) === 1);
const CODE = SRC.replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '');
const srcNoRng = !/Math\.random|Date\.now|new Date\b/.test(CODE);
check('no wall-clock / Math.random in contracts.js', srcNoRng);
check('no comparator shuffle left in code', !/\.sort\(\s*\(\s*\)\s*=>/.test(CODE));
check('seeded Fisher-Yates present', /Math\.floor\(rnd\(\) \* \(i \+ 1\)\)/.test(SRC));
check('legacy template bases 420/520/600/760 intact', eq((SRC.match(/reward: (\d+),/g) || []).map(x => Number(x.match(/\d+/)[0])), [420, 520, 600, 760]), (SRC.match(/reward: (\d+),/g) || []).join(' '));
check('legacy m4/m5 static anchor strings preserved', SRC.includes('t.reward + sol * 18') && SRC.includes('export function saveContracts(state)') && SRC.includes('credits: state.credits + c.reward') && SRC.includes('${s.credits} PT'));
check('main.js import names all exported', (() => {
  const m = MAIN.match(/^import\s*\{([^}]*)\}\s*from\s*['"]\.\/contracts\.js['"]/m);
  if (!m) return false;
  const names = m[1].split(',').map(s => s.trim()).filter(Boolean);
  return names.length > 0 && names.every(n => typeof K[n] === 'function');
})());

// ── 1. determinism ─────────────────────────────────────────────────────────────────────
console.log('\n== 1. determinism ==');
const keySols = [0, 1, 2, 5, 17, 27, 28, 55, 56, 99, 240, 1000];
check('makeOffers(sol) stable across calls', keySols.every(s => eq(K.makeOffers(s), K.makeOffers(s))));
check('fresh module instance matches (no hidden state)', keySols.every(s => eq(K.makeOffers(s), K2.makeOffers(s))));
check('loadContracts(sol*300) equals makeOffers(sol)', Array.from({ length: 31 }, (_, s) => s).every(s => { const st = fresh(s); return eq(st.offers, K.makeOffers(s)); }));
const boardSigsAll = new Set(Array.from({ length: 100 }, (_, s) => JSON.stringify(K.makeOffers(s).map(o => [o.id, o.type, o.variant, o.modifier, o.targets.map(t => t.name[0])]))));
check('100 Sols produce 100 distinct boards', boardSigsAll.size === 100, boardSigsAll.size);

// ── 2. Fisher-Yates fairness (100 Sols = 300 offers) ─────────────────────────────────
console.log('\n== 2. shuffle fairness, Sol 0..99 ==');
const typeCount = {}, slotCount = [0, 1, 2].map(() => ({}));
const boardTypeSeq = new Set();
let eachBoardThreeDistinctTypes = true;
for (let sol = 0; sol < 100; sol++) {
  const offers = K.makeOffers(sol);
  boardTypeSeq.add(offers.map(o => o.type).join('>'));
  if (new Set(offers.map(o => o.type)).size !== 3) eachBoardThreeDistinctTypes = false;
  offers.forEach((o, slot) => { typeCount[o.type] = (typeCount[o.type] || 0) + 1; slotCount[slot][o.type] = (slotCount[slot][o.type] || 0) + 1; });
}
const fairTotals = ['survey', 'relay', 'sample', 'storm'].map(t => typeCount[t] || 0);
const fairSlots = ['survey', 'relay', 'sample', 'storm'].flatMap(t => [0, 1, 2].map(s => slotCount[s][t] || 0));
check('each template dealt 60..90 times of 300 (75 expected)', fairTotals.every(n => n >= 60 && n <= 90), fairTotals.join('/'));
check('each template in each slot 15..35 times (25 expected)', fairSlots.every(n => n >= 15 && n <= 35), fairSlots.join('/'));
check('every board has 3 distinct template types', eachBoardThreeDistinctTypes);
check('board type permutations >= 22 of 24', boardTypeSeq.size >= 22, boardTypeSeq.size);

// Reproduce the 1.4 comparator shuffle on the same V8 to show the before numbers
// (same algorithm as HEAD fe0115e; engine-dependent by nature, which was part of the bug).
const oldSeeded = n => { let x = (n | 0) ^ 0x9e3779b9; return () => { x = Math.imul(x ^ x >>> 16, 0x45d9f3b) | 0; x = Math.imul(x ^ x >>> 16, 0x45d9f3b) | 0; return ((x ^ x >>> 16) >>> 0) / 4294967296; }; };
const oldBases = [['survey', 420], ['relay', 520], ['sample', 600], ['storm', 760]];
const oldTypeCount = {}, oldSlotCount = [0, 1, 2].map(() => ({}));
let oldSumAll3 = 0, oldSumAll3_240 = 0;
for (let sol = 0; sol < 240; sol++) {
  const rnd = oldSeeded(sol + 17);
  const order = oldBases.map((_, i) => i).sort(() => rnd() - .5);
  const offers = order.slice(0, 3).map(i => oldBases[i]);
  if (sol < 100) offers.forEach(([type], slot) => { oldTypeCount[type] = (oldTypeCount[type] || 0) + 1; oldSlotCount[slot][type] = (oldSlotCount[slot][type] || 0) + 1; });
  const sum = offers.reduce((a, [, b]) => a + b + sol * 18, 0);
  if (sol < 100) oldSumAll3 += sum;
  oldSumAll3_240 += sum;
}
console.log(`      before 1.4: types ${JSON.stringify(oldTypeCount)}`);
console.log(`      after  F1: types ${JSON.stringify(typeCount)}`);
console.log(`      before slot0 ${JSON.stringify(oldSlotCount[0])} slot1 ${JSON.stringify(oldSlotCount[1])} slot2 ${JSON.stringify(oldSlotCount[2])}`);
console.log(`      after  slot0 ${JSON.stringify(slotCount[0])} slot1 ${JSON.stringify(slotCount[1])} slot2 ${JSON.stringify(slotCount[2])}`);
check('reproduces HEAD baseline (relay 93, survey 68, sample 72, storm 67; 100-Sol sum 438,340)',
  oldTypeCount.relay === 93 && oldTypeCount.survey === 68 && oldTypeCount.sample === 72 && oldTypeCount.storm === 67 && oldSumAll3 === 438340,
  `${oldTypeCount.relay}/${oldTypeCount.survey}/${oldTypeCount.sample}/${oldTypeCount.storm} sum=${oldSumAll3}`);
check('new shuffle is fairer than 1.4 (type spread <= 30, slot spread <= 16 vs old 24)',
  (Math.max(...fairTotals) - Math.min(...fairTotals)) <= 30 && (Math.max(...fairSlots) - Math.min(...fairSlots)) <= 16,
  `type spread ${Math.max(...fairTotals) - Math.min(...fairTotals)}, slot spread ${Math.max(...fairSlots) - Math.min(...fairSlots)}, old slot spread ${Math.max(...['survey', 'relay', 'sample', 'storm'].flatMap(t => [0, 1, 2].map(s => oldSlotCount[s][t] || 0))) - Math.min(...['survey', 'relay', 'sample', 'storm'].flatMap(t => [0, 1, 2].map(s => oldSlotCount[s][t] || 0)))}`);

// ── 3. reward curve & cap ──────────────────────────────────────────────────────────────
console.log('\n== 3. reward cap / curve ==');
const tplByType = Object.fromEntries(K.TEMPLATES.map(t => [t.type, t]));
const modByKey = Object.fromEntries(K.MODIFIERS.map(m => [m.key, m]));
check('standard modifier at Sol 0 equals 1.4 bases', eq(['survey', 'relay', 'sample', 'storm'].map(t => K.rewardFor(tplByType[t], 0, modByKey.standard)), [420, 520, 600, 760]));
check('GDD08 §7.2 capped formula for standard storm @ Sol 240 = 1000 PT', K.rewardFor(tplByType.storm, 240, modByKey.standard) === 1000, K.rewardFor(tplByType.storm, 240, modByKey.standard));
check('old formula would pay 5,080 PT @ Sol 240 (5.08x new standard)', 760 + 240 * 18 === 5080 && K.rewardFor(tplByType.storm, 240, modByKey.standard) * 5 < 5080);
const capSols = [0, 5, 27, 28, 55, 56, 99, 240, 1000];
let monotone = true, cappedAfter56 = true, maxReward = 0, maxPerfect = 0, minReward = Infinity;
for (const t of K.TEMPLATES) for (const m of K.MODIFIERS) {
  let prev = -Infinity;
  for (const s of capSols) {
    const r = K.rewardFor(t, s, m);
    if (r < prev) monotone = false;
    prev = r;
    if (s >= 56 && r !== K.rewardFor(t, 56, m)) cappedAfter56 = false;
    maxReward = Math.max(maxReward, r);
    const pb = K.makeOffers(s).find(o => o.type === t.type && o.modifier === m.key)?.perfectBonus;
    if (pb !== undefined) maxPerfect = Math.max(maxPerfect, pb);
  }
}
for (let sol = 0; sol <= 1000; sol++) for (const o of K.makeOffers(sol)) {
  if (!Number.isInteger(o.reward) || o.reward <= 0) monotone = false;
  if (!Number.isInteger(o.perfectBonus) || o.perfectBonus % 5 !== 0 || o.perfectBonus !== Math.round(o.reward * 0.15 / 5) * 5) monotone = false;
  minReward = Math.min(minReward, o.reward);
  maxReward = Math.max(maxReward, o.reward);
  maxPerfect = Math.max(maxPerfect, o.perfectBonus);
}
check('reward monotone in Sol and frozen after Sol 56 (sol cap 5 + act 3)', monotone && cappedAfter56);
check('max offer reward over Sol 0..1000 = 1230 PT (<= 1250 hard ceiling)', maxReward === 1230 && maxReward <= 1250, maxReward);
check('min offer reward = 420 PT; perfectBonus = round5(15%) <= 185', minReward === 420 && maxPerfect === 185, `min ${minReward} maxPerf ${maxPerfect}`);
check('new storm ceiling <= 1.65x Sol-0 base (old = 6.68x at Sol 240)', maxReward <= 1.65 * 760, `${(maxReward / 760).toFixed(2)}x`);
let newSumAll3_100 = 0, newPerfect_100 = 0, newStreak_100 = 0, st = 0;
for (let sol = 0; sol < 100; sol++) for (const o of K.makeOffers(sol)) {
  newSumAll3_100 += o.reward; newPerfect_100 += o.perfectBonus; newStreak_100 += Math.min(st, 5) * 10; st++;
}
const newAllPerfect = newSumAll3_100 + newPerfect_100 + newStreak_100;
console.log(`      income curve (3 offers/Sol, Sol 0..99): 1.4 = ${oldSumAll3} PT; F1 base = ${newSumAll3_100} PT; F1 + perfect + streak = ${newAllPerfect} PT`);
console.log(`      income curve (3 offers/Sol, Sol 0..239): 1.4 = ${oldSumAll3_240} PT vs F1 4x 100-Sol ≈ ${newSumAll3_100 * 2.4} PT (unclamped old grows quadratically)`);
check('100-Sol base faucet < 0.7x 1.4 (cap + act curve slows inflation)', newSumAll3_100 < oldSumAll3 * 0.7, `${newSumAll3_100} vs ${oldSumAll3}`);
check('100-Sol base faucet > 150,000 PT (rewards still meaningful)', newSumAll3_100 > 150000, newSumAll3_100);
check('100-Sol perfect+streak faucet bounded (< 350,000 PT)', newAllPerfect < 350000, newAllPerfect);

// ── 4. 100-Sol offer diversity ───────────────────────────────────────────────────────
console.log('\n== 4. 100-Sol offer diversity ==');
const variantCount = {}, modCount = {}, triple = new Set(), ruleSig = new Set(), briefs = new Set();
const targetSets = {};
let maxTargets = 0, minTargets = Infinity, threeModsPerBoard = 0, bonusTags = 0;
const legalKinds = new Set(['station', 'landmark', 'district', 'sample']);
let targetShapeBad = 0;
for (let sol = 0; sol < 100; sol++) {
  const offers = K.makeOffers(sol);
  if (new Set(offers.map(o => o.modifier)).size === 3) threeModsPerBoard++;
  for (const o of offers) {
    variantCount[`${o.type}:${o.variant}`] = (variantCount[`${o.type}:${o.variant}`] || 0) + 1;
    modCount[o.modifier] = (modCount[o.modifier] || 0) + 1;
    triple.add(`${o.type}:${o.variant}:${o.modifier}`);
    briefs.add(o.brief.join('\u0000'));
    const names = o.targets.map(t => t.name[0]);
    ruleSig.add(`${o.type}|${o.variant}|${o.modifier}|${[...names].sort().join(',')}`);
    (targetSets[o.type] ||= new Set()).add([...names].sort().join(','));
    maxTargets = Math.max(maxTargets, o.targets.length); minTargets = Math.min(minTargets, o.targets.length);
    if (o.perfectBonus > 0) bonusTags++;
    const want = K.VARIANTS[o.type].find(v => v.key === o.variant).count + (o.modifier === 'extended' ? 1 : 0);
    if (o.targets.length !== want) targetShapeBad++;
    if (new Set(o.targets.map(t => `${t.x},${t.z}`)).size !== o.targets.length) targetShapeBad++;
    for (const t of o.targets) {
      if (!legalKinds.has(t.kind) || !Number.isFinite(t.x) || !Number.isFinite(t.z) || Math.hypot(t.x, t.z) > RIM.face || !Array.isArray(t.name) || t.name.length !== 2 || !t.name[0] || !t.name[1]) targetShapeBad++;
    }
    if (!o.brief[0] || !o.brief[1]) targetShapeBad++;
  }
}
check('all 12 type:variant combos appear, each >= 10 times', Object.keys(variantCount).length === 12 && Object.values(variantCount).every(n => n >= 10), Object.values(variantCount).sort((a, b) => a - b).join('/'));
check('modifier rotation deals all 4 evenly (75 each) and 3 distinct per board', Object.keys(modCount).length === 4 && Object.values(modCount).every(n => n === 75) && threeModsPerBoard === 100, JSON.stringify(modCount));
check('all 48 (type, variant, modifier) triples appear in 100 Sols', triple.size === 48, `${triple.size}/48`);
check('distinct rule signatures >= 120 of 300 (vs 4 fixed 1.4 templates)', ruleSig.size >= 120, ruleSig.size);
check('target sets per type expanded', targetSets.survey.size >= 15 && targetSets.relay.size >= 20 && targetSets.sample.size >= 20 && targetSets.storm.size >= 8,
  Object.fromEntries(Object.entries(targetSets).map(([k, v]) => [k, v.size])).constructor === Object ? ['survey', 'relay', 'sample', 'storm'].map(t => `${t}:${targetSets[t].size}`).join(' ') : '');
check('targets 2..4 per offer, valid kind/coords/names, no duplicates, within RIM.face', targetShapeBad === 0 && minTargets >= 2 && maxTargets === 4, `bad=${targetShapeBad} min=${minTargets} max=${maxTargets}`);
check('every offer carries perfectBonus and bilingual variant/modifier names', bonusTags === 300 && K.MODIFIERS.every(m => m.name?.[0] && m.name?.[1] && m.brief?.[0] !== undefined && m.brief?.[1] !== undefined));
check('offer briefs distinct >= 15 (variant+modifier text rotates)', briefs.size >= 15, briefs.size);
check('modifier requirement text present', K.MODIFIERS.filter(m => m.key !== 'standard').every(m => (m.key === 'pinpoint' && m.brief[0].includes('60%')) || (m.key === 'steady' && m.brief[0].includes('3.6 km/h')) || (m.key === 'extended' && m.brief[0].includes('额外增加一个目标'))));

// ── 5. full flow: accept / step / complete / abandon ────────────────────────────────
console.log('\n== 5. accept / step / complete / abandon ==');
let s = fresh(0);
check('fresh state shape', s.version === 2 && s.sol === 0 && s.credits === 0 && s.completed === 0 && s.streak === 0 && s.best === 0 && s.active === null && s.offers.length === 3);
const offerA = s.offers[0];
s = K.acceptContract(s, offerA.id);
check('acceptContract activates offer and flags accepted', s.active.id === offerA.id && s.active.accepted === true && s.active.perfect === true && s.offers.find(o => o.id === offerA.id).accepted === true && s.offers.filter(o => o.accepted).length === 1);
const saved = JSON.parse(globalThis.localStorage._d['rsb.contracts.v2']);
check('save key rsb.contracts.v2 written with version 2', saved.version === 2 && saved.active.id === offerA.id && saved.sol === 0);
check('acceptContract ignores second accept while active', K.acceptContract(s, s.offers[1].id) === s);
// wrong / missing triggers
const cA = s.active, tA = cA.targets[0], rA = radiusOf(tA);
const wrongCtxs = [{ distance: 999, speed: 0, radius: rA, tap: true, collect: true, docked: true, storm: true }, { distance: 1, speed: 5, radius: rA, tap: true, collect: true, docked: false, storm: true }];
if (cA.mode === 'scan') wrongCtxs.push({ distance: 1, speed: 0.5, radius: rA, tap: false });
if (cA.mode === 'dock') wrongCtxs.push({ distance: 1, speed: 0.5, radius: rA, tap: false, docked: false });
if (cA.mode === 'collect') wrongCtxs.push({ distance: 1, speed: 0.5, radius: rA, collect: false });
if (cA.mode === 'storm') wrongCtxs.push({ distance: 1, speed: 0.5, radius: rA, tap: false, storm: true }, { distance: 1, speed: 0.5, radius: rA, tap: true, storm: false });
let wrongOk = true;
for (const w of wrongCtxs) { const r = K.stepContract(s, w); if (r.event !== null || r.state !== s) wrongOk = false; }
check(`wrong / missing trigger (${cA.mode}) is inert`, wrongOk, `cases=${wrongCtxs.length}`);
// perfect completion of offer A
const rewardA = cA.reward, perfA = cA.perfectBonus;
const runA = completeAll(s);
s = runA.state;
check('perfect completion: every target yields progress then complete event', runA.events.length === cA.targets.length && runA.events.slice(0, -1).every(e => e.type === 'progress') && runA.events.at(-1).type === 'complete' && runA.events.every(e => e.perfect === true));
check('perfect payout = reward + perfectBonus + streak(0)', runA.events.at(-1).reward === rewardA + perfA && s.credits === rewardA + perfA && s.completed === 1 && s.streak === 1 && s.best === 1 && s.active === null,
  `reward ${rewardA} + perfect ${perfA} = credits ${s.credits}`);
check('completed offer marked complete and locked from re-accept', s.offers.find(o => o.id === offerA.id).complete === true && eq(K.acceptContract(s, offerA.id), s));
// second contract in the same Sol → streak +10
const offerB = s.offers.find(o => !o.complete);
s = K.acceptContract(s, offerB.id);
const runB = completeAll(s);
s = runB.state;
check('second perfect completion adds streak bonus +10', runB.events.at(-1).bonus === offerB.perfectBonus + 10 && runB.events.at(-1).reward === offerB.reward + offerB.perfectBonus + 10 && s.streak === 2 && s.best === 2, `bonus=${runB.events.at(-1).bonus}`);
// third offer, then rotate Sols to reach streak > 5 and check 50 PT cap
const offerC = s.offers.find(o => !o.complete);
s = K.acceptContract(s, offerC.id); s = completeAll(s).state;
check('third perfect completion streak=3 bonus +20', s.streak === 3 && s.completed === 3 && s.active === null);
let streakCapOk = true, lastBonus = null;
for (let sol = 1; sol <= 3; sol++) {
  freshStorage();
  globalThis.localStorage._d['rsb.contracts.v2'] = JSON.stringify(s);
  s = K.loadContracts(sol * 300);
  if (s.sol !== sol || s.streak !== s.completed) streakCapOk = false;
  const o = s.offers[0];
  const before = s.streak;
  s = K.acceptContract(s, o.id);
  const res = completeAll(s);
  s = res.state;
  const expectStreakBonus = Math.min(before, 5) * 10;
  lastBonus = res.events.at(-1).bonus;
  if (lastBonus !== o.perfectBonus + expectStreakBonus) streakCapOk = false;
  if (s.streak !== before + 1 || s.best < s.streak) streakCapOk = false;
}
check('streak bonus caps at 50 PT (Sol rotation keeps streak; best tracks max)', streakCapOk && s.streak === 6 && s.best === 6 && lastBonus !== null && lastBonus % 5 === 0, `streak=${s.streak} lastBonus=${lastBonus}`);
// abandon resets streak, drops active, contract re-acceptable
let sa = fresh(2);
sa = K.acceptContract(sa, sa.offers[0].id);
const firstTarget = sa.active.targets[0];
sa = K.stepContract(sa, idealCtx(sa.active, firstTarget)).state;
check('mid-contract progress stored on active only', sa.active.progress === 1 && sa.offers[0].progress === 0);
sa = K.abandonContract(sa);
check('abandonContract clears active + accepted flags + streak', sa.active === null && sa.offers.every(o => !o.accepted) && sa.streak === 0 && K.stepContract(sa, idealCtx({ mode: 'scan' }, firstTarget)).event === null);
sa = K.acceptContract(sa, sa.offers[0].id);
check('abandoned contract can be re-accepted from 0', sa.active.id === sa.offers[0].id && sa.active.progress === 0);
// non-perfect run on a standard offer
let sn = fresh(0);
const stdOffer = sn.offers.find(o => o.modifier === 'standard' && o.mode === 'scan') || sn.offers.find(o => o.modifier === 'standard');
sn = K.acceptContract(sn, stdOffer.id);
const t0 = sn.active.targets[0], r0 = radiusOf(t0);
const first = K.stepContract(sn, { distance: r0 * 0.9, speed: 0.5, radius: r0, tap: true, collect: sn.active.mode === 'collect', docked: true, storm: true });
check('valid trigger outside inner half loses perfect flag', first.event?.type === 'progress' && first.event.perfect === false && first.state.active.perfect === false);
sn = completeAll(first.state).state;
check('non-perfect completion pays reward only (no perfectBonus)', sn.credits === stdOffer.reward && sn.streak === 1, `credits ${sn.credits} vs reward ${stdOffer.reward}`);
// steady / pinpoint / extended modifiers
let ss = fresh(0);
const steadyOffer = ss.offers.find(o => o.modifier === 'steady') || K.makeOffers(1).find(o => o.modifier === 'steady');
ss = fresh(0);
ss = K.acceptContract(ss, ss.offers.find(o => o.modifier === 'steady')?.id || ss.offers[0].id);
if (ss.active.modifier === 'steady') {
  const t = ss.active.targets[0], r = radiusOf(t);
  const base = { distance: 1, radius: r, tap: true, collect: true, docked: true, storm: true };
  const reject = K.stepContract(ss, { ...base, speed: 1.5 });
  const accept = K.stepContract(ss, { ...base, speed: 0.5 });
  check('steady modifier rejects 5.4 km/h and accepts 1.8 km/h', reject.event === null && accept.event?.type === 'progress');
} else {
  // rotate until a steady offer is on the board (deterministic)
  let found = false;
  for (let sol = 0; sol < 8 && !found; sol++) {
    let sx = fresh(sol);
    const o = sx.offers.find(x => x.modifier === 'steady');
    if (!o) continue;
    sx = K.acceptContract(sx, o.id);
    const t = sx.active.targets[0], r = radiusOf(t);
    const base = { distance: 1, radius: r, tap: true, collect: true, docked: true, storm: true };
    found = K.stepContract(sx, { ...base, speed: 1.5 }).event === null && K.stepContract(sx, { ...base, speed: 0.5 }).event?.type === 'progress';
  }
  check('steady modifier rejects 5.4 km/h and accepts 1.8 km/h', found);
}
let sp = fresh(0);
const pinOffer = sp.offers.find(o => o.modifier === 'pinpoint');
if (pinOffer) {
  sp = K.acceptContract(sp, pinOffer.id);
  const t = sp.active.targets[0], r = radiusOf(t);
  const base = { speed: 0.5, radius: r, tap: true, collect: true, docked: true, storm: true };
  const reject = K.stepContract(sp, { ...base, distance: r * 0.7 });
  const accept = K.stepContract(sp, { ...base, distance: r * 0.55 });
  check('pinpoint modifier rejects 70% radius and accepts 55% radius (not perfect)', pinOffer && reject.event === null && accept.event?.type === 'progress' && accept.event.perfect === false);
} else check('pinpoint modifier rejects 70% radius and accepts 55% radius (not perfect)', false);
let sx = fresh(0), extOffer = null, extSol = -1;
for (let sol = 0; sol < 12 && !extOffer; sol++) { const o = K.makeOffers(sol).find(x => x.modifier === 'extended'); if (o) { extOffer = o; extSol = sol; } }
check('extended modifier exists and adds exactly one target', !!extOffer && extOffer.targets.length === K.VARIANTS[extOffer.type].find(v => v.key === extOffer.variant).count + 1, extOffer ? `${extOffer.type}/${extOffer.variant} targets=${extOffer.targets.length}` : 'missing');
let se = fresh(extSol);
se = K.acceptContract(se, extOffer.id);
const runE = completeAll(se);
check('extended contract completes with reward + perfectBonus', runE.events.at(-1).type === 'complete' && runE.state.credits === extOffer.reward + extOffer.perfectBonus, runE.state.credits);
// storm requires BOTH storm and E tap (1.4 allowed clear-sky tap)
let sst = fresh(0);
const stormOffer = sst.offers.find(o => o.mode === 'storm');
if (stormOffer) {
  sst = K.acceptContract(sst, stormOffer.id);
  const t = sst.active.targets[0], r = radiusOf(t);
  const base = { distance: 1, speed: 0.5, radius: r };
  const clearTap = K.stepContract(sst, { ...base, tap: true, storm: false });
  const stormOnly = K.stepContract(sst, { ...base, tap: false, storm: true });
  const stormTap = K.stepContract(sst, { ...base, tap: true, storm: true });
  check('storm mode needs storm + E (no clear-sky tap bypass, no auto-trigger)', clearTap.event === null && stormOnly.event === null && stormTap.event?.type === 'progress');
} else check('storm mode needs storm + E (no clear-sky tap bypass, no auto-trigger)', false);
// no NaN anywhere in live states
check('no NaN / Infinity in serialized state after flows', numbersFinite(s) === null && numbersFinite(sa) === null && numbersFinite(sn) === null && numbersFinite(runE.state) === null);

// ── 6. legacy 1.4 save compatibility ────────────────────────────────────────────────
console.log('\n== 6. legacy 1.4 save compatibility ==');
const oldTitles = Object.fromEntries(K.TEMPLATES.map(t => [t.type, t.title]));
const oldBrief = Object.fromEntries(K.TEMPLATES.map(t => [t.type, t.brief]));
const legacyOffer = (sol, type, slot, reward, mode, targets) => ({
  id: `${sol}-${type}-${slot}`, type, title: oldTitles[type], brief: oldBrief[type], reward, mode,
  targets: targets.map((p, i) => ({ ...p, index: i, visited: false })), progress: 0, accepted: false, complete: false,
});
const legacyTargets = [
  { x: 0, z: 0, name: ['中央广场', 'hub'], kind: 'district' },
  { x: -60, z: -60, name: ['星舰发射台', 'launch'], kind: 'district' },
];
const legacyOfferRelay = legacyOffer(3, 'relay', 0, 520 + 3 * 18, 'dock', legacyTargets);
const legacyOfferStorm = legacyOffer(3, 'storm', 1, 760 + 3 * 18, 'storm', [{ x: 0, z: -175, name: ['深空天文台', 'Observatory'], kind: 'station' }, { x: 0, z: 175, name: ['深井矿场', 'Mine lift'], kind: 'station' }]);
const legacyOfferSurvey = legacyOffer(3, 'survey', 2, 420 + 3 * 18, 'scan', [{ x: -126, z: -126, name: ['风暴观测阵列', 'Weather array'], kind: 'landmark' }, { x: 126, z: -126, name: ['轨道观测台', 'Orbital observatory'], kind: 'landmark' }]);
const legacyState = { version: 2, sol: 3, offers: [legacyOfferRelay, legacyOfferStorm, legacyOfferSurvey], active: null, credits: 1234, completed: 7 };
const writeLegacy = (obj, raw = false) => { freshStorage(); globalThis.localStorage._d['rsb.contracts.v2'] = raw ? obj : JSON.stringify(obj); };
writeLegacy(legacyState);
let sl = K.loadContracts(3 * 300 + 10);
check('legacy v2 save loads same Sol with offers/credits/completed intact', sl.sol === 3 && eq(sl.offers, legacyState.offers) && sl.credits === 1234 && sl.completed === 7 && sl.streak === 0 && sl.best === 0 && sl.active === null);
const boardLegacy = K.createContractBoard({ getState: () => sl, onAccept() {}, onAbandon() {} }).render();
check('legacy board renders old reward text and title without new fields', boardLegacy.includes('574 PT') && boardLegacy.includes('电网巡回') && boardLegacy.includes('data-contract="3-relay-0"'));
sl = K.acceptContract(sl, '3-relay-0');
sl = completeAll(sl).state;
check('legacy offer accept+complete pays old reward exactly (no NaN, no phantom perfect bonus)', sl.credits === 1234 + 574 && sl.completed === 8 && sl.streak === 1 && sl.active === null && sl.offers.find(o => o.id === '3-relay-0').complete === true, sl.credits);
// legacy active mid-progress (no perfect/perfectBonus fields)
const legacyActive = { ...legacyOfferRelay, accepted: true, progress: 1, targets: legacyOfferRelay.targets.map((t, i) => i < 1 ? { ...t, visited: true } : t) };
writeLegacy({ ...legacyState, active: legacyActive });
let sla = K.loadContracts(3 * 300);
check('legacy active mid-progress loads', sla.active.id === '3-relay-0' && sla.active.progress === 1 && sla.active.modifier === undefined);
const resLegacy = K.stepContract(sla, { distance: 1, speed: 0.5, radius: 16, tap: true, docked: false });
check('legacy active completes with event.reward = old reward, bonus 0, no NaN', resLegacy.event?.type === 'complete' && resLegacy.event.reward === 574 && resLegacy.event.bonus === 0 && resLegacy.state.credits === 1234 + 574 && numbersFinite(resLegacy.state) === null, resLegacy.event?.reward);
// legacy save crossing a Sol boundary rotates offers but keeps wallet / active
writeLegacy(legacyState);
let slc = K.loadContracts(4 * 300);
check('legacy save crossing Sol rotates to new-format offers, keeps credits/completed', slc.sol === 4 && slc.credits === 1234 && slc.completed === 7 && eq(slc.offers, K.makeOffers(4)) && slc.offers.every(o => o.variant && o.modifier && o.perfectBonus > 0));
writeLegacy({ ...legacyState, active: legacyActive });
slc = K.loadContracts(4 * 300);
check('legacy active survives Sol rotation while offers rotate', slc.sol === 4 && slc.active.id === '3-relay-0' && eq(slc.offers, K.makeOffers(4)));
const legacyFinish = K.stepContract(slc, { distance: 1, speed: 0.5, radius: 16, tap: true });
check('legacy active can still complete after rotation', legacyFinish.event?.type === 'complete' && legacyFinish.state.credits === 1234 + 574);
// bad version / corrupt JSON fall back to a fresh board without throwing
writeLegacy({ ...legacyState, version: 1 });
const sbad = K.loadContracts(3 * 300);
check('version 1 save resets cleanly (compat behavior)', sbad.version === 2 && sbad.credits === 0 && sbad.completed === 0 && sbad.offers.length === 3);
writeLegacy('{not json', true);
const scorr = K.loadContracts(0);
check('corrupt JSON storage falls back to fresh board', scorr.version === 2 && scorr.credits === 0 && scorr.offers.length === 3);

// ── 7. board render / bind / text helpers ───────────────────────────────────────────
console.log('\n== 7. board render / bind / helpers ==');
const freshBoardState = fresh(0);
const board = K.createContractBoard({ getState: () => freshBoardState, onAccept() {}, onAbandon() {} });
const html0 = board.render();
check('fresh board: 3 accept buttons, no abandon, intro/foot, tags + perfect bonus', (html0.match(/data-contract="/g) || []).length === 3 && !html0.includes('data-contract-abandon') && html0.includes('contract-intro') && html0.includes('连胜 0') && html0.includes('下一单 +0 PT') && html0.includes('完美 +'));
const activeState = K.acceptContract(freshBoardState, freshBoardState.offers[0].id);
const boardActive = K.createContractBoard({ getState: () => activeState, onAccept() {}, onAbandon() {} }).render();
check('active board: active section, abandon button, 3 disabled offer buttons, perfect-alive line', boardActive.includes('contract-active') && boardActive.includes('data-contract-abandon') && (boardActive.match(/disabled/g) || []).length === 3 && boardActive.includes('完美路线保持中'));
const ct = K.contractText(activeState.active);
check('contractText returns title/brief/progress and prefers offer brief', ct && ct.title === activeState.active.title[0] && ct.brief === activeState.active.brief[0] && ct.progress === `0/${activeState.active.targets.length}`);
check('contractText falls back to template brief for missing brief', K.contractText({ type: 'survey', title: ['x', 'y'], progress: 0, targets: [1, 2, 3] }).brief === K.TEMPLATES.find(t => t.type === 'survey').brief[0]);
const route = K.contractRoute(activeState.active);
check('contractRoute maps targets to {x,z} and is null-safe', route.length === activeState.active.targets.length && route.every((p, i) => p.x === activeState.active.targets[i].x && p.z === activeState.active.targets[i].z && Object.keys(p).length === 2) && eq(K.contractRoute(null), []));
check('contractOffers/activeContract helpers', K.contractOffers(freshBoardState).length === 3 && K.activeContract(freshBoardState) === null && K.activeContract(activeState)?.id === activeState.active.id);
// bind() callbacks
let boundAccept = null, boundAbandon = 0;
const fakeButtons = [{ dataset: { contract: 'id-1' }, onclick: null }, { dataset: { contract: 'id-2' }, onclick: null }];
const abandonEl = { addEventListener(ev, fn) { this[ev] = fn; } };
const fakeRoot = { querySelectorAll(sel) { return sel === '[data-contract]' ? fakeButtons : []; }, querySelector(sel) { return sel === '[data-contract-abandon]' ? abandonEl : null; } };
const bindBoard = K.createContractBoard({ getState: () => freshBoardState, onAccept: id => { boundAccept = id; }, onAbandon: () => { boundAbandon++; } });
bindBoard.bind(fakeRoot);
fakeButtons[1].onclick();
abandonEl.click();
check('bind() wires data-contract and data-contract-abandon callbacks', boundAccept === 'id-2' && boundAbandon === 1);

// ── summary ─────────────────────────────────────────────────────────────────────────
console.log(`\n${fails === 0 ? 'ALL PASS' : 'FAILED'}: ${checks - fails}/${checks} checks passed`);
if (fails) process.exitCode = 1;
