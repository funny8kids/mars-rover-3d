#!/usr/bin/env node
// WP-F2 · 夜班调度好玩化 QA —— 真模块 + 确定性 bot 模拟（旧规则作为对照内嵌）。
//
//   .scratch/node/bin/node tools/qa/fun-nightshift.mjs          # 人读表格 + 断言
//   .scratch/node/bin/node tools/qa/fun-nightshift.mjs --json   # 机器可读 JSON
//
// 口径
//   1. 直接 import ../../src/dispatch.js，套 main.js updateShift 的时钟语义驱动真模块：
//      开车段 advanceShift(..., travel) → 进金圈刹车 advanceShift(..., 0.85) → 结算 → 下一单。
//   2. “旧”规则只替换 offers() 生成器（1.4.0 原式：distance + (回头?20:65) + (首访?30:0)，
//      limit = ceil(7 + d/7)）；takeOrder / advanceShift / 资格判定 / 连击 / 存档全部复用真模块。
//      所以前后对比只差报价公式这一件事。
//   3. 确定性基线（9.3 m/s、全部达标）须复现审计数字：旧 shuttle 28 单 / 7050 PT、
//      旧固定环线 22 单 / 6769 PT、旧 tour 21 单 / 6875 PT。
//   4. 2000 个确定种子（seed = 1..2000）的司机模型：
//        pace  ：每单均速 9.3 × U(0.85, 1.15) m/s；
//        driver：再叠加易碎 8% 碰撞、特技 15% 漂移失误（每单固定消耗 3 个抽签，策略无关 → 成对比较）。
//   5. 90 条固定周期路线（2–4 站，无原地/无连续同站）全量普查“有没有单一压倒性循环”。

import assert from 'node:assert/strict';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

// ── 浏览器全局最小 mock（localStorage / board 的 DOM）────────────────────────────────────
const store = new Map();
globalThis.localStorage = {
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
};
const boardHost = {
  hidden: false, children: [], replaced: 0, innerHTML: '',
  replaceChildren() { this.children = []; this.replaced++; },
  append(b) { this.children.push(b); },
};
globalThis.document = {
  getElementById: id => (id === 'orders' ? boardHost : null),
  createElement: () => ({style: {props: {}, setProperty(k, v) { this.props[k] = v; }}, innerHTML: '', onclick: null}),
  body: {classList: {add() {}, remove() {}, toggle() {}}, appendChild() {}},
  documentElement: {style: {setProperty() {}}, lang: 'zh-CN'},
  querySelector: () => null, querySelectorAll: () => [], addEventListener() {},
};
globalThis.window = globalThis;

const D = await import('../../src/dispatch.js');
const I = await import('../../src/i18n.js');
const {
  bayColors, depots, shiftBest, duration, dockRadius, unload, nightShift,
  openShift, takeOrder, challenge, advanceShift, finishShift, shiftText, board,
} = D;

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SAVE_KEY = 'rsb.nightshift.v1';
const SPEED = 9.3;   // 审计 nightsim.py 同口径：QA 128 s / 22 单反推的均速
const HOLD = unload; // 0.85 s
const SEEDS = 2000;
const BONUS = [85, 60, 110];

function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

// ── 1.4.0 旧报价（对照用，唯一一处旧逻辑；其余全部走真模块）─────────────────────────────
function legacyOffers(s) {
  const out = [];
  for (let k = 1; k <= 3; k++) {
    const to = (s.at + k) % 4, src = depots[s.at], p = depots[to];
    const distance = Math.round(Math.hypot(p.x - src.x, p.z - src.z)), kind = (s.count + k - 1) % 3;
    const base = distance + (to === s.previous ? 20 : 65) + (s.visited & (1 << to) ? 0 : 30);
    out.push({to, distance, kind, base, bonus: BONUS[kind] + Math.min(5, s.chain) * 25, limit: Math.ceil(7 + distance / 7)});
  }
  return out;
}

// ── 策略（只看 s.offers / s.at / s.previous / s.visited / s.chain）────────────────────────
const policies = {
  // 纯 shuttle：永远取最短距离的一张单（旧规则下会掉进 B↔C 31 m 往返）
  shuttle: s => {
    let b = s.offers[0];
    for (const o of s.offers) if (o.distance < b.distance) b = o;
    return b;
  },
  // 跑遍四站：先去没访问过的站；都去过了就绝不原路回头；同池里取单面 base+bonus 最高
  tour: s => {
    const unvisited = s.offers.filter(o => !(s.visited & (1 << o.to)));
    const fresh = s.offers.filter(o => o.to !== s.previous);
    const pool = unvisited.length ? unvisited : fresh.length ? fresh : s.offers;
    let b = pool[0];
    for (const o of pool) {
      const v = o.base + o.bonus, bv = b.base + b.bonus;
      if (v > bv || (v === bv && o.distance < b.distance)) b = o;
    }
    return b;
  },
  random: (s, rnd) => s.offers[Math.floor(rnd() * s.offers.length) % s.offers.length],
  // 固定顺时针环线：offers[0] 永远是在前 1 站（drive.mjs 的 Digit1 bot 就是这个策略）
  ring: s => s.offers[0],
  // 固定逆时针环线
  ccw: s => s.offers[2],
  // 每分钟收益贪心（base+bonus）/（distance/9.3+0.85）
  rate: s => {
    let b = s.offers[0], br = -Infinity;
    for (const o of s.offers) {
      const r = (o.base + o.bonus) / (o.distance / SPEED + HOLD);
      if (r > br) { br = r; b = o; }
    }
    return b;
  },
};

// ── 报价不变量（新旧各自公式 + 共享契约）──────────────────────────────────────────────
function checkOffers(s, rule) {
  const offers = s.offers;
  assert.equal(offers.length, 3, `${rule}: 3 offers`);
  assert.equal(new Set(offers.map(o => o.to)).size, 3, `${rule}: distinct destinations`);
  assert(!offers.some(o => o.to === s.at), `${rule}: never the current station`);
  offers.forEach((o, k) => {
    assert.equal(o.to, (s.at + k + 1) % 4, `${rule}: k-th offer is k-th ahead`);
    const p = depots[o.to], src = depots[s.at];
    assert.equal(o.distance, Math.round(Math.hypot(p.x - src.x, p.z - src.z)), `${rule}: distance`);
    assert.equal(o.kind, (s.count + k) % 3, `${rule}: kind rotation`);
    assert.equal(o.bonus, BONUS[o.kind] + Math.min(5, s.chain) * 25, `${rule}: bonus formula (orders.mjs lock)`);
    assert(Number.isInteger(o.base) && o.base > 0, `${rule}: positive integer base`);
    assert(Number.isInteger(o.limit) && o.limit >= 2, `${rule}: limit`);
    const back = o.to === s.previous, first = !(s.visited & (1 << o.to));
    if (rule === 'old') {
      assert.equal(o.base, o.distance + (back ? 20 : 65) + (first ? 30 : 0), 'old base');
      assert.equal(o.limit, Math.ceil(7 + o.distance / 7), 'old limit');
    } else {
      assert.equal(o.back, back, 'new back flag');
      assert.equal(o.first, first, 'new first flag');
      assert.equal(o.base, o.distance + (back ? -30 : 85) + (first ? 40 : 0), 'new base');
      assert.equal(o.limit, Math.ceil(4 + o.distance / 9), 'new limit');
    }
  });
}

// ── 一局夜班（真模块驱动）──────────────────────────────────────────────────────────────
function runPolicy(rules, policy, seed, mode) {
  const s = openShift();
  if (rules === 'old') s.offers = legacyOffers(s);
  checkOffers(s, rules);
  const routeRnd = mulberry32(((seed * 0x9e3779b1) ^ 0x51ed270b) >>> 0);
  const paceRnd = mulberry32((seed * 0x85ebca6b + 0x9e3779b9) >>> 0);
  let t = 0, drift = 0;
  for (let guard = 0; guard < 200; guard++) {
    const offer = policy(s, routeRnd);
    const idx = s.offers.indexOf(offer);
    assert(idx >= 0, 'policy picked a live offer');
    const r0 = paceRnd(), r1 = paceRnd(), r2 = paceRnd();
    let speed = SPEED, hit = 0, styleOk = true;
    if (mode !== 'clean') {
      speed = SPEED * (0.85 + 0.30 * r0);
      if (mode === 'driver') { hit = r1 < 0.08 ? 5 : 0; styleOk = r2 >= 0.15; }
    }
    const src = depots[s.at], drift0 = drift;
    const dest = takeOrder(s, idx, drift);
    assert(dest && s.job, 'takeOrder accepted');
    const job = s.job;
    const travel = job.distance / speed;
    const deadline = duration + s.extra;
    if (t + travel >= deadline) break;
    advanceShift(s, {x: src.x, z: src.z, speed, impact: hit}, drift, travel);
    t += travel;
    assert(s.job === job, 'travel leg did not complete the job');
    if (job.kind === 2 && styleOk) drift = drift0 + (mode === 'clean' ? 8 : 9);
    if (t + HOLD > deadline) break;
    const result = advanceShift(s, {x: dest.x, z: dest.z, speed: 0, impact: 0}, drift, HOLD);
    t += HOLD;
    assert(result, 'unload completed the job');
    if (result.firstTour) s.extra = 8; // main.js updateShift 的同一行
    for (const v of [s.score, s.count, s.chain, s.extra, s.visited]) assert(Number.isFinite(v), 'finite state');
    if (rules === 'old') s.offers = legacyOffers(s);
    checkOffers(s, rules);
  }
  return {score: s.score, count: s.count, visited: s.visited, extra: s.extra, bestChain: s.bestChain,
    allFour: s.visited === 15};
}
const runEpisode = (rules, name, seed, mode) => runPolicy(rules, policies[name], seed, mode);

// ── 2000 种子统计 ─────────────────────────────────────────────────────────────────────
function mc(rules, name, mode, n = SEEDS) {
  const scores = [], counts = [];
  let allFour = 0;
  for (let seed = 1; seed <= n; seed++) {
    const r = runEpisode(rules, name, seed, mode);
    scores.push(r.score); counts.push(r.count);
    if (r.allFour) allFour++;
  }
  const sorted = [...scores].sort((a, b) => a - b);
  const mean = scores.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(scores.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
  return {
    mean, sd, min: sorted[0], p10: sorted[Math.floor(n * 0.1)], median: sorted[n >> 1],
    p90: sorted[Math.floor(n * 0.9)], max: sorted[n - 1],
    orders: counts.reduce((a, b) => a + b, 0) / n, allFour: allFour / n, scores,
  };
}

// ── 90 条固定周期路线普查 ──────────────────────────────────────────────────────────────
function loopSequences() {
  const out = [];
  for (let len = 2; len <= 4; len++) {
    const rec = cur => {
      if (cur.length === len) {
        if (cur[0] === 0) return;
        for (let i = 0; i < len; i++) if (cur[i] === cur[(i + 1) % len]) return;
        out.push(cur.join(''));
        return;
      }
      for (let v = 0; v < 4; v++) if (!cur.length || cur[cur.length - 1] !== v) rec([...cur, v]);
    };
    rec([]);
  }
  return out;
}
function loopCensus(rules) {
  const rows = loopSequences().map(seq => {
    let i = 0;
    const pick = s => {
      const to = Number(seq[i++ % seq.length]);
      return s.offers.find(o => o.to === to);
    };
    const r = runPolicy(rules, pick, 1, 'clean');
    return {seq, score: r.score, count: r.count, allFour: r.allFour, distinct: new Set(seq).size};
  }).sort((a, b) => b.score - a.score);
  return rows;
}

// ═══════════════════════════════════════════════════════════════════════════════════════
const out = {deterministic: {}, mc: {}, loops: {}, checks: []};
const ok = msg => { out.checks.push(msg); console.log('  ✓ ' + msg); };

// ── A. 确定性基线（9.3 m/s、全部达标）─────────────────────────────────────────────────
console.log('\n[A] 确定性基线 9.3 m/s / 全达标  (单数 · 分数 · 站点掩码)');
for (const rules of ['old', 'new']) {
  out.deterministic[rules] = {};
  for (const name of Object.keys(policies)) {
    const r = runEpisode(rules, name, 1, 'clean');
    out.deterministic[rules][name] = r;
    console.log(`  ${rules}  ${name.padEnd(8)} ${String(r.count).padStart(2)} 单  ${String(r.score).padStart(5)} PT   visited=${String(r.visited).padStart(2)}  extra=${r.extra}`);
  }
}
const det = out.deterministic;
assert.deepEqual([det.old.shuttle.count, det.old.shuttle.score, det.old.shuttle.visited], [28, 7050, 7], '旧规则复现审计：最近站折返 28 单/7050');
assert.deepEqual([det.old.ring.count, det.old.ring.score], [22, 6769], '旧规则复现审计：固定环线 22 单/6769');
assert.deepEqual([det.old.tour.count, det.old.tour.score], [21, 6875], '旧规则复现审计：最高总价 21 单/6875');
ok('旧规则复现审计三组数字（shuttle 28/7050，ring 22/6769，tour 21/6875）');
assert(det.old.shuttle.score > det.old.ring.score, '旧规则下两站往返 > 四站环线（审计 bug）');
ok('旧规则：两站往返 > 四站环线（bug 复现）');
const detTourVsShuttle = det.new.tour.score / det.new.shuttle.score;
const detRingVsShuttle = det.new.ring.score / det.new.shuttle.score;
assert(detTourVsShuttle >= 1.15, `新规则 tour/shuttle=${detTourVsShuttle.toFixed(3)} < 1.15`);
assert(detRingVsShuttle >= 1.15, `新规则 ring/shuttle=${detRingVsShuttle.toFixed(3)} < 1.15`);
assert.equal(det.new.tour.visited, 15); assert.equal(det.new.ring.visited, 15);
ok(`新规则确定性：tour ${det.new.tour.score} / shuttle ${det.new.shuttle.score} = ${detTourVsShuttle.toFixed(3)}×（≥1.15）；ring = ${detRingVsShuttle.toFixed(3)}×`);
const rateOf = r => r.score / (duration + r.extra);
const detTourRate = rateOf(det.new.tour) / rateOf(det.new.shuttle);
const detRingRate = rateOf(det.new.ring) / rateOf(det.new.shuttle);
assert(detTourRate >= 1.15 && detRingRate >= 1.15, `新规则确定性 PT/s：tour ${detTourRate.toFixed(3)}× / ring ${detRingRate.toFixed(3)}× 需 ≥1.15`);
ok(`新规则确定性 PT/s：tour ${rateOf(det.new.tour).toFixed(1)} / shuttle ${rateOf(det.new.shuttle).toFixed(1)} = ${detTourRate.toFixed(3)}×；ring = ${detRingRate.toFixed(3)}×`);

// ── B. 2000 种子 Monte Carlo ──────────────────────────────────────────────────────────
console.log(`\n[B] 2000 个确定种子 × 6 策略  (mean ± sd · p10/median/p90 · 平均单数)`);
const MC_KEYS = [];
for (const rules of ['old', 'new']) for (const mode of ['pace', 'driver']) {
  const key = `${rules}:${mode}`;
  MC_KEYS.push(key);
  out.mc[key] = {};
  console.log(`  ── ${key}`);
  for (const name of Object.keys(policies)) {
    const r = mc(rules, name, mode);
    out.mc[key][name] = r;
    console.log(`    ${name.padEnd(8)} ${r.mean.toFixed(1).padStart(7)} ± ${r.sd.toFixed(0).padStart(3)}  [${r.p10} / ${r.median} / ${r.p90}]  ${r.orders.toFixed(1)} 单  all4=${(r.allFour * 100).toFixed(0)}%`);
  }
}
const m = out.mc;
const ratio = (k, a, b) => m[k][a].mean / m[k][b].mean;
const winShare = (k, a, b) => m[k][a].scores.reduce((n, v, i) => n + (v > m[k][b].scores[i] ? 1 : 0), 0) / SEEDS;

assert(ratio('old:driver', 'tour', 'shuttle') < 1, '旧规则司机模型：tour 仍不如 shuttle');
ok(`旧规则 driver：tour/shuttle = ${ratio('old:driver', 'tour', 'shuttle').toFixed(3)}×（<1，问题存在）`);
for (const key of ['new:pace', 'new:driver']) {
  const r = ratio(key, 'tour', 'shuttle');
  assert(r >= 1.15, `${key}: tour/shuttle=${r.toFixed(3)} < 1.15`);
  const win = winShare(key, 'tour', 'shuttle');
  assert(win >= 0.9, `${key}: paired win share ${win.toFixed(3)} < 0.90`);
  const ringR = ratio(key, 'ring', 'shuttle');
  assert(ringR >= 1.15, `${key}: ring/shuttle=${ringR.toFixed(3)} < 1.15`);
  // 无单一压倒性策略：均值第一名 / 第二名 ≤ 1.10，且 shuttle 仍是可玩的次优选择（≥ 0.70×best）
  const ranked = Object.keys(policies).map(n => [n, m[key][n].mean]).sort((a, b) => b[1] - a[1]);
  assert(ranked[0][1] / ranked[1][1] <= 1.10, `${key}: best/second=${(ranked[0][1] / ranked[1][1]).toFixed(3)} > 1.10`);
  assert(m[key].shuttle.mean / ranked[0][1] >= 0.70, `${key}: shuttle collapsed`);
  assert(m[key].random.mean < m[key].tour.mean, `${key}: random ≥ tour`);
  ok(`${key}: tour/shuttle=${r.toFixed(3)}×，ring/shuttle=${ringR.toFixed(3)}×，成对胜率=${(win * 100).toFixed(1)}%，best/second=${(ranked[0][1] / ranked[1][1]).toFixed(3)}（${ranked[0][0]}/${ranked[1][0]}），shuttle/best=${(m[key].shuttle.mean / ranked[0][1]).toFixed(3)}`);
}

// ── C. 固定周期路线普查 ────────────────────────────────────────────────────────────────
console.log('\n[C] 90 条固定周期路线（2–4 站）普查 —— 新规则 top 8');
const loops = {old: loopCensus('old'), new: loopCensus('new')};
for (const rules of ['old', 'new']) out.loops[rules] = loops[rules].slice(0, 12);
assert.equal(loops.new.length, 90, 'loop census size');
console.log('  old top 5: ' + loops.old.slice(0, 5).map(r => `${r.seq}:${r.score}${r.allFour ? '★' : ''}`).join('  '));
console.log('  new top 8: ' + loops.new.slice(0, 8).map(r => `${r.seq}:${r.score}${r.allFour ? '★' : ''}`).join('  '));
const nBest = loops.new[0], nSecond = loops.new[1];
const nTwo = loops.new.filter(r => r.distinct <= 2)[0];
const nOldBest = loops.old[0];
const oldBestAll = Math.max(...loops.old.filter(r => r.allFour).map(r => r.score));
assert(nBest.allFour, '新规则最优固定路线必须跑遍四站');
assert(nBest.score / nSecond.score <= 1.10, `新规则 best/second=${(nBest.score / nSecond.score).toFixed(3)} > 1.10`);
assert(nBest.score / nTwo.score >= 1.15, `新规则 best/两站=${(nBest.score / nTwo.score).toFixed(3)} < 1.15`);
const competitive = loops.new.filter(r => r.score >= 0.85 * nBest.score).length;
assert(competitive >= 8, `新规则 85% 线内路线仅 ${competitive} 条`);
assert(!nOldBest.allFour && nOldBest.score > oldBestAll, '旧规则最优固定路线是两站往返');
assert.equal(nTwo.seq, '12');
ok(`旧规则最优固定路线 ${nOldBest.seq}:${nOldBest.score}（两站，visited≠15）> 旧四站最优 ${oldBestAll}`);
ok(`新规则最优 ${nBest.seq}:${nBest.score}（四站） / 第二 ${nSecond.seq}:${nSecond.score} = ${(nBest.score / nSecond.score).toFixed(3)}×（≤1.10）`);
ok(`新规则 四站最优 ${nBest.score} / 两站最优 ${nTwo.seq}:${nTwo.score} = ${(nBest.score / nTwo.score).toFixed(3)}×（≥1.15）；≥85% 最优分的路线 ${competitive}/90 条`);

// ── D. API / 状态 / 存档键 / DOM / 双语文案 / 边界 ─────────────────────────────────────
console.log('\n[D] API · 状态 · 存档键 · 面板 · 双语 · 边界');
assert.deepEqual(Object.keys(D).sort(), ['advanceShift', 'bayColors', 'board', 'challenge', 'depots', 'dockRadius',
  'duration', 'finishShift', 'nightShift', 'openShift', 'shiftBest', 'shiftText', 'takeOrder', 'unload'].sort());
ok('exports 集合与 1.4.0 完全一致（14 个）');
assert.equal(duration, 120); assert.equal(dockRadius, 6); assert.equal(unload, .85);
assert.equal(depots.length, 4); assert.equal(bayColors.length, 4);
assert.deepEqual(depots.map(d => [d.id, d.x, d.z]), [['A', 16, -34], ['B', 34, 10], ['C', 14, 34], ['D', -26, 0]]);
assert.deepEqual(depots.map(d => d.name[0]), ['自动物流港', '冰矿提炼厂', '垂直农场', '中央公寓']);
assert.equal(nightShift.name[0], '夜班调度'); assert.equal(nightShift.day, .762); assert.deepEqual(nightShift.start, [16, -34]); assert.deepEqual(nightShift.path, []);
ok('四站坐标/名称、duration=120、dockRadius=6、unload=.85、bayColors、nightShift 均原样保留');

// 初始状态与首屏报价
store.clear();
let s = openShift();
assert.deepEqual(s, {at: 0, extra: 0, count: 0, score: 0, chain: 0, bestChain: 0, visited: 1, previous: -1, job: null, last: null, best: 0, offers: s.offers});
checkOffers(s, 'new');
assert.deepEqual(s.offers.map(o => o.to), [1, 2, 3]);
assert.deepEqual(s.offers.map(o => o.distance), [48, 68, 54]);
assert.deepEqual(s.offers.map(o => o.base), [48 + 85 + 40, 68 + 85 + 40, 54 + 85 + 40]);
assert.deepEqual(s.offers.map(o => o.bonus), [85, 60, 110]);
assert.deepEqual(s.offers.map(o => o.limit), [10, 12, 10]);
assert.deepEqual(s.offers.map(o => [o.back, o.first]), [[false, true], [false, true], [false, true]]);
ok('openShift 状态形状不变；首屏 3 单 48/68/54 m、base 173/193/179、bonus 85/60/110、limit 10/12/10');

// 非法输入 / 空转
assert.equal(takeOrder(s, -1, 0), undefined); assert.equal(takeOrder(s, 3, 0), undefined); assert.equal(s.job, null);
assert.equal(advanceShift(s, {}, 0, 300), undefined);
assert.equal(finishShift(s), false); // score 0 不大于 best 0
ok('takeOrder 越界忽略、无 job 时 advanceShift 空转、0 分不写 PB');

// 完整接单 → 行驶 → 未停稳不卸货 → 停稳 0.85 s 卸货 → 结算
let dest = takeOrder(s, 0, 0);
assert.equal(dest, depots[1]); assert.equal(s.job.to, 1); assert.equal(s.job.time, 0); assert.equal(s.job.hit, false); assert.equal(s.job.slide, 0); assert.equal(s.job.hold, 0); assert.equal(s.job.driftStart, 0);
assert.equal(takeOrder(s, 1, 0), undefined);     // 已有 job 不能再接
assert.equal(advanceShift(s, {x: 16, z: -34, speed: 9, impact: 0}, 0, 2), undefined); // 行驶 2 s 未到站
assert.equal(s.job.time, 2); assert.equal(s.job.hold, 0);
assert.equal(advanceShift(s, {x: 34, z: 10, speed: 2, impact: 0}, 0, .5), undefined); // 到站但没刹停 → hold 归零
assert.equal(s.job.hold, 0);
assert.equal(advanceShift(s, {x: 34, z: 10, speed: 0, impact: 0}, 0, .5), undefined); // 停稳 0.5 s
assert.equal(s.job.hold, .5);
assert.equal(advanceShift(s, {x: 34, z: 10, speed: 0, impact: 0}, 0, .34), undefined); // 0.84 s < 0.85
assert.equal(s.job.hold, .5 + .34);
const res1 = advanceShift(s, {x: 34, z: 10, speed: 0, impact: 0}, 0, .01); // 0.85 s 完成
assert(res1); assert.deepEqual(s.last, {earned: true, payout: 173 + 85, firstTour: false});
assert.equal(s.score, 258); assert.equal(s.count, 1); assert.equal(s.chain, 1); assert.equal(s.bestChain, 1);
assert.equal(s.at, 1); assert.equal(s.previous, 0); assert.equal(s.visited, 3); assert.equal(s.job, null);
checkOffers(s, 'new');
assert.deepEqual(s.offers.map(o => [o.to, o.back, o.first]), [[2, false, true], [3, false, true], [0, true, false]]);
assert.deepEqual(s.offers.map(o => o.base), [31 + 85 + 40, 61 + 85 + 40, 48 - 30]);
ok('接单→行驶→未停稳不卸货→停稳 0.85 s 结算：+258 PT、连击 1、visited=3；新报价 [C 首访 156, D 首访 186, A 回头 18]');

// 失败只拿底价、断连击
let f = openShift();
takeOrder(f, 0, 0);
f.job.time += f.job.limit; // 模拟急送超时
advanceShift(f, {x: 16, z: -34, speed: 9, impact: 0}, 0, 1);
const fail = advanceShift(f, {x: 34, z: 10, speed: 0, impact: 0}, 0, .85);
assert(fail && fail.earned === false && fail.payout === 173);
assert.equal(f.score, 173); assert.equal(f.chain, 0); assert.equal(f.bestChain, 0); assert.equal(f.job, null);
ok('超时失败：只给 base 173 PT、chain 归零、不抛错');

// 易碎撞车 / 特技漂移不足 也失败（三 kind 都要真咬合）
let g = openShift();
takeOrder(g, 1, 0); // kind 1 = 易碎 (C, 68 m, limit 12)
advanceShift(g, {x: 16, z: -34, speed: 9, impact: 5}, 0, 1);
const frag = advanceShift(g, {x: 14, z: 34, speed: 0, impact: 0}, 0, .85);
assert.equal(frag.earned, false); assert.equal(frag.payout, 193);
let h = openShift();
takeOrder(h, 2, 0); // kind 2 = 特技 (D, 54 m)
h.job.driftStart = 5;
advanceShift(h, {x: 16, z: -34, speed: 9, impact: 0}, 5 + 7.9, 1);
const styleFail = advanceShift(h, {x: -26, z: 0, speed: 0, impact: 0}, 5 + 7.9, .85);
assert.equal(styleFail.earned, false); assert.equal(styleFail.payout, 179);
let k = openShift();
takeOrder(k, 2, 0);
k.job.driftStart = 5;
advanceShift(k, {x: 16, z: -34, speed: 9, impact: 0}, 13, 1);
const styleOk = advanceShift(k, {x: -26, z: 0, speed: 0, impact: 0}, 13, .85); // 8 m 整
assert.equal(styleOk.earned, true); assert.equal(styleOk.payout, 179 + 110);
ok('三档挑战都生效：易碎 impact>3 失败 / 特技 <8 m 失败、=8 m 达标 / 急送超 limit 失败');

// 连击封顶 + 首轮四站只触发一次
let c = openShift();
let tours = 0, bonuses = [], dr = 0;
for (let n = 0; n < 12; n++) {
  const o = c.offers[0];
  bonuses.push(o.bonus);
  assert.equal(o.bonus, BONUS[o.kind] + Math.min(5, c.chain) * 25);
  const dd = takeOrder(c, 0, dr);
  advanceShift(c, {x: 0, z: 0, speed: 9, impact: 0}, dr, .5);
  const r = advanceShift(c, {x: dd.x, z: dd.z, speed: 0, impact: 0}, dr + 9, .85);
  dr += 9;
  assert(r.earned);
  if (r.firstTour) tours++;
}
assert.equal(tours, 1); assert.equal(c.visited, 15);
assert.deepEqual(bonuses.slice(0, 8), [85, 85, 160, 160, 160, 235, 210, 185]);
assert.equal(c.bestChain, 12);
ok('连击 +25/级、5 级封顶（+125）；首轮四站 firstTour 只触发一次；visited 达 15');

// 存档键 rsb.nightshift.v1：只写 PB
store.clear();
let p1 = openShift();
assert.equal(shiftBest(), 0);
for (let i = 0; i < 4; i++) { // 4 单 2 站往返？不，固定取 offers[0] 走环线
  const o = p1.offers[0]; takeOrder(p1, 0, 0);
  advanceShift(p1, {x: 0, z: 0, speed: 9, impact: 0}, 0, .5);
  advanceShift(p1, {x: depots[o.to].x, z: depots[o.to].z, speed: 0, impact: 0}, 8, .85);
}
const firstScore = p1.score;
assert(firstScore > 0);
assert.equal(finishShift(p1), true);
assert(store.has(SAVE_KEY), 'PB key written');
assert.equal(JSON.parse(store.get(SAVE_KEY)), firstScore);
assert.equal(shiftBest(), firstScore);
let p2 = openShift(); assert.equal(p2.best, firstScore);
takeOrder(p2, 0, 0); p2.job.time += 999;
advanceShift(p2, {x: 34, z: 10, speed: 0, impact: 0}, 0, .85); // 失败 173? base depends
assert.equal(finishShift(p2), false);
assert.equal(JSON.parse(store.get(SAVE_KEY)), firstScore);
ok(`存档只写 ${SAVE_KEY} 且只记 PB（首班 ${firstScore} PT 写入，低分不覆盖）`);

// board() DOM：3 按钮、首访/回头标签、onclick 回调索引、accept/board(null)
store.clear();
let b = openShift();
let accepted = [];
board(b, i => accepted.push(i));
assert.equal(boardHost.hidden, false); assert.equal(boardHost.children.length, 3);
assert(boardHost.children[0].innerHTML.includes('首访')); assert(boardHost.children[2].innerHTML.includes('首访'));
assert(boardHost.children[0].style.props['--bay'] === bayColors[1]);
boardHost.children[2].onclick(); assert.deepEqual(accepted, [2]);
takeOrder(b, 0, 0);
advanceShift(b, {x: 16, z: -34, speed: 9, impact: 0}, 0, 1);
advanceShift(b, {x: 34, z: 10, speed: 0, impact: 0}, 0, .85);
board(b, i => accepted.push(i));
assert.equal(boardHost.children.length, 3);
assert(boardHost.children[2].innerHTML.includes('回头'));
assert(boardHost.children[0].innerHTML.includes('首访'));
board(null, () => {});
assert.equal(boardHost.hidden, true);
ok('board：3 张单、首访/回头标签、--bay 着色、按钮回调索引、board(null) 隐藏');

// shiftText 中英对称 & 状态字段
let hx = openShift();
let st = shiftText({dispatch: hx, t: 10}, {x: 0, z: 0});
assert.equal(st.progress, (120 - 10) / 120);
assert(st.task.includes('+8 秒') && st.task.includes('回头单低酬'));
assert(st.tag.includes('0 PT'));
takeOrder(hx, 0, 0);
st = shiftText({dispatch: hx, t: 10}, {x: 16, z: -34});
assert(st.task.includes('急送') && st.task.includes('10.0 s') && st.task.includes('+85 PT'));
assert.equal(st.context, '');
hx.job.time = 3;
st = shiftText({dispatch: hx, t: 10}, {x: 34, z: 10});
assert(st.task.includes('7.0'));
assert.equal(st.context, '刹停卸货  0%');
for (const key of ['tag', 'goal', 'task', 'help', 'context']) assert.equal(typeof st[key], 'string');
assert(Number.isFinite(st.progress));
ok('shiftText：倒计时/进度/挑战文案/刹停百分比/中英字段齐全');
// 切英文
I.setLang('en');
let en = shiftText({dispatch: openShift(), t: 0}, {x: 0, z: 0});
assert(en.task.includes('Visit all four') && en.task.includes('Backtracking pays little'));
let eb = openShift();
board(eb, () => {});
assert(boardHost.children[0].innerHTML.includes('New') && boardHost.innerHTML.includes('NIGHT SHIFT'));
assert(boardHost.children[0].innerHTML.includes('Ice refinery'));
I.setLang('zh');
board(null, () => {});
assert(shiftText({dispatch: openShift(), t: 0}, {x: 0, z: 0}).task.includes('首轮跑遍四站'));
ok('i18n：zh/en 的 shiftText 与 board 文案齐备（Visit all four / Backtracking / New / NIGHT SHIFT）');

// challenge() 三个 kind 的状态显示
const c0 = {kind: 0, limit: 10, time: 3.25, hit: false, slide: 0};
const c1 = {kind: 1, limit: 8, time: 1, hit: false, slide: 0};
const c2 = {kind: 2, limit: 8, time: 1, hit: false, slide: 6.7};
assert.equal(challenge(c0), '急送 · 10 s'); assert.equal(challenge(c0, true), '急送 · 6.8 s');
assert.equal(challenge(c1), '易碎 · 无碰撞'); assert.equal(challenge({...c1, hit: true}), '易碎 · 已碰撞');
assert.equal(challenge(c2), '特技 · 漂移 8 m'); assert.equal(challenge(c2, true), '特技 · 漂移 6/8 m');
ok('challenge() 三档文案（限时/碰撞/漂移）在 status=false/true 下都与阈值一致');
void ROOT;

// ── 汇总 ──────────────────────────────────────────────────────────────────────────────
out.summary = {
  deterministicTourVsShuttle: detTourVsShuttle,
  deterministicRingVsShuttle: detRingVsShuttle,
  deterministicTourRateVsShuttle: detTourRate,
  deterministicRingRateVsShuttle: detRingRate,
  driverTourVsShuttle: ratio('new:driver', 'tour', 'shuttle'),
  paceTourVsShuttle: ratio('new:pace', 'tour', 'shuttle'),
  driverWinShare: winShare('new:driver', 'tour', 'shuttle'),
  paceWinShare: winShare('new:pace', 'tour', 'shuttle'),
  bestLoop: {seq: nBest.seq, score: nBest.score, second: nSecond.score, twoStation: nTwo.score, competitive},
};
if (process.argv.includes('--json')) {
  const slim = JSON.parse(JSON.stringify(out, (k, v) => (k === 'scores' ? undefined : v)));
  console.log('\nJSON ' + JSON.stringify(slim));
}
console.log(`\nPASS WP-F2 夜班调度好玩化：${out.checks.length} 组断言全部通过 · 确定性 tour/shuttle=${detTourVsShuttle.toFixed(3)}× · driver 2000 种子 tour/shuttle=${out.summary.driverTourVsShuttle.toFixed(3)}× · 最优固定路线/第二=${(nBest.score / nSecond.score).toFixed(3)}×`);
