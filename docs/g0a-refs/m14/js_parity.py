#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 · JS parity harness — runs the REAL src/world/storm.js (original and P-STORM patched)
inside QuickJS (no node needed) and checks it against storm_ref.py and itself.

Checks
  P1  Python StormField vs real JS original (random heading, arm(48) + queued arm(75) mid-storm):
      every state field at 2 Hz over ~48 s of game time → max |Δ| must be 0 (or <1e-12).
  P2  JS patched (heading=null) vs JS original: bit-for-bit identical trace + identical RNG draws.
  P3  JS patched arm(90, −π/4): phase transitions, probe dust/clear, film deposit vs Python golden.
  P4  Determinism: two different RNG seeds produce the same golden after arm(90, −π/4).
  P5  Edge cases: heading = 0 is finite (not falsy-random); heading=null draws exactly 1 random at
      watch launch; holdSky/freeSky/force clear pendingHeading; a queued beat keeps its heading.
  P6  The NaN calm-hold bug (`lerp(...HOLD.calm)`) in both JS and Python + S-02b one-line fix.

Writes js-parity.json.  Requires `quickjs` (pip install --user quickjs); if missing, exits 2.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
from typing import Dict, List, Optional

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import patch_spec                                    # noqa: E402
import storm_ref as sref                             # noqa: E402

try:
    import quickjs                                   # type: ignore
except Exception as exc:                             # pragma: no cover
    print(f'[js_parity] quickjs unavailable ({exc}); skipping JS parity (rc=2)')
    raise SystemExit(2)

PROBES_JSON = json.dumps([{'name': p['name'], 'x': p['x'], 'z': p['z']} for p in sref.PROBES])

# ── shared JS prelude appended to both bundles ────────────────────────────────────────────────
JS_PRELUDE = r'''
let __seed = 12345, __draws = 0;
Math.random = function () { __seed = (__seed * 1664525 + 1013904223) >>> 0; __draws++; return __seed / 4294967296; };
function __resetRng(s) { __seed = s >>> 0; __draws = 0; }
const __num = v => (typeof v === 'number' && Number.isNaN(v)) ? 'NaN'
  : (v === Infinity ? 'Infinity' : (v === -Infinity ? '-Infinity' : v));
function __snap(f, focus) {
  return {
    phase: f.phase, hold: __num(f.hold), t: f.t, tick: f.tick,
    heading: f.heading, targetHeading: f.targetHeading, h0: f.h0, veer: f.veer,
    wx: f.wx, wz: f.wz, edge: f.edge, trail: f.trail, amplitude: f.amplitude,
    speed: f.speed, gust: f.gust, gustEnv: f.gustEnv, dustLoad: f.dustLoad,
    scheduled: f.scheduled, pendingLead: f.pendingLead,
    enabled: f.enabled, pinned: f.pinned, clearIn: __num(f.timeToClear()),
    outlookIn: __num(f.outlook(focus).in), outlookBearing: f.outlook(focus).bearing,
    covHab: f.coverage(-44, 62), locHab: f.local(-44, 62), locSci: f.local(4, 70),
  };
}
'''

SCENARIO_RANDOM = r'''
function runRandomScenario() {
  __resetRng(424242);
  const f = new StormField(() => 0);
  f.holdSky();
  for (let i = 0; i < 300; i++) f.advance(1 / 60, { x: -44, z: 62 });
  f.arm(48);
  const trace = [];
  for (let i = 0; i < 900; i++) {
    f.advance(1 / 60, { x: i * 0.1 - 30, z: i * 0.05 });
    if (i % 30 === 0) trace.push(__snap(f, { x: -44, z: 62 }));
  }
  f.arm(75);                      // queued behind a slab that is still crossing
  for (let i = 0; i < 1200; i++) {
    f.advance(1 / 60, { x: 2, z: -3 });
    if (i % 30 === 0) trace.push(__snap(f, { x: 0, z: 0 }));
  }
  return { trace, draws: __draws };
}
'''

SCENARIO_SLICE = r'''
function runSliceScenario(seed) {
  __resetRng(seed);
  const f = new StormField(() => 0);
  f.holdSky();
  for (let i = 0; i < 22500; i++) f.advance(1 / 60, { x: -44, z: 62 });
  f.arm(90, -Math.PI / 4);
  const probes = PROBES_JSON;
  const st = {};
  for (const p of probes) st[p.name] = { dust: null, clear: null, l03: null, l50: null,
    maxLocal: 0, film: 0, filmAtAftermath: null, seen: false, cleared: false, covAtPeak: 0 };
  const phases = { watch: null, front: null, peak: null, clearing: null, aftermath: null, calm_end: null };
  let last = f.phase, T = 375.0;
  for (let i = 1; i <= 260 * 60; i++) {
    f.advance(1 / 60, { x: -44, z: 62 });
    T += 1 / 60;
    const rel = T - 375.0;
    if (f.phase !== last) {
      if (phases[f.phase] === null && f.phase in phases) phases[f.phase] = rel;
      if (f.phase === 'calm' && phases.calm_end === null && rel > 1) phases.calm_end = rel;
      last = f.phase;
    }
    for (const p of probes) {
      const q = st[p.name];
      const c = f.coverage(p.x, p.z), l = f.local(p.x, p.z);
      if (c > 0 && q.dust === null) { q.dust = rel; q.seen = true; }
      if (c > 0) { q.cleared = true; q.covAtPeak = Math.max(q.covAtPeak, c); }
      if (q.cleared && c <= 0 && q.clear === null) q.clear = rel;
      if (l > 0.03 && q.l03 === null) q.l03 = rel;
      if (l > 0.5 && q.l50 === null) q.l50 = rel;
      if (q.seen && q.filmAtAftermath === null && f.phase === 'aftermath') q.filmAtAftermath = q.film;
      q.film = Math.min(1, q.film + l * (1 / 60) * 0.016);
      q.maxLocal = Math.max(q.maxLocal, l);
    }
  }
  return { phases, probes: st, draws: __draws };
}
'''

SCENARIO_EDGE = r'''
const __edge = {};
{
  // E1: heading = 0 must be treated as finite, not falsy-random (Number.isFinite(0) === true)
  __resetRng(7);
  const f = new StormField(() => 0); f.holdSky();
  for (let i = 0; i < 30; i++) f.advance(1 / 60, { x: 0, z: 0 });
  f.arm(90, 0);
  __edge.headingZero = { h0: f.h0, heading: f.heading, wx: f.wx, wz: f.wz, pending: f.pendingHeading };
  // E2: heading = null draws exactly one random at watch launch
  __resetRng(7);
  const g = new StormField(() => 0); g.holdSky();
  for (let i = 0; i < 30; i++) g.advance(1 / 60, { x: 0, z: 0 });
  g.arm(90, null);
  const d0 = __draws;
  for (let i = 0; i < 48 * 60 + 3; i++) g.advance(1 / 60, { x: 0, z: 0 });
  __edge.headingNullDraws = { before: d0, after: __draws, phase: g.phase, h0: g.h0 };
  // E3: holdSky clears pendingHeading
  __resetRng(7);
  const h = new StormField(() => 0); h.holdSky();
  h.arm(90, 1.234); h.holdSky();
  __edge.holdSkyClears = { pending: h.pendingHeading === undefined ? 'undefined' : h.pendingHeading };
  // E4: freeSky clears pendingHeading
  __resetRng(7);
  const k = new StormField(() => 0); k.holdSky();
  k.arm(90, 1.234); k.freeSky();
  __edge.freeSkyClears = { pending: k.pendingHeading === undefined ? 'undefined' : k.pendingHeading,
                           holdIsNaN: Number.isNaN(k.hold) };
  // E5: force('watch') clears pendingHeading so a QA force cannot inherit a slice bearing
  __resetRng(7);
  const q = new StormField(() => 0); q.holdSky();
  q.arm(90, 1.234); q.force('watch');
  __edge.forceClears = { pending: q.pendingHeading === undefined ? 'undefined' : q.pendingHeading,
                         h0Is1234: Math.abs(q.h0 - 1.234) < 1e-12, h0: q.h0 };
  // E6: a beat queued behind a crossing slab keeps the heading it was queued with
  __resetRng(7);
  const r = new StormField(() => 0); r.holdSky();
  for (let i = 0; i < 10; i++) r.advance(1 / 60, { x: 0, z: 0 });
  r.arm(48, 0.5);
  // run until watch (48 s), heading must be 0.5 (veer starts from there)
  let sawWatch = false;
  for (let i = 0; i < 60 * 60 && !sawWatch; i++) { r.advance(1 / 60, { x: 0, z: 0 }); if (r.phase === 'watch') sawWatch = true; }
  const h0first = r.h0;
  r.arm(60, -0.7);                       // queued mid-event
  const queued = { pendingLead: r.pendingLead, pendingHeading: r.pendingHeading, phase: r.phase };
  // run through the rest of the event and into the next watch
  let sawNextWatch = false, h0second = null, guard = 0;
  let prevPhase = r.phase;
  while (guard++ < 60 * 400 && !sawNextWatch) {
    r.advance(1 / 60, { x: 0, z: 0 });
    if (r.phase === 'watch' && prevPhase !== 'watch') { sawNextWatch = true; h0second = r.h0; }
    prevPhase = r.phase;
  }
  __edge.queuedHeading = { h0first, queued, h0second, sawNextWatch };
  // E7: NaN calm-hold bug in the real JS
  __resetRng(7);
  const z = new StormField(() => 0);
  const ctorHoldNaN = Number.isNaN(z.hold);
  z.holdSky(); z.freeSky();
  const freeHoldNaN = Number.isNaN(z.hold);
  let entered = false;
  for (let i = 0; i < 500 * 60; i++) { z.advance(1 / 60, { x: 0, z: 0 }); if (z.phase !== 'calm') { entered = true; break; } }
  __edge.nanCalmHold = { ctorHoldNaN, freeHoldNaN, sandboxEntersStorm: entered };
  // E8: timeToClear at arm
  __resetRng(7);
  const w = new StormField(() => 0); w.holdSky();
  for (let i = 0; i < 22500; i++) w.advance(1 / 60, { x: -44, z: 62 });
  w.arm(90, -Math.PI / 4);
  __edge.timeToClearAtArm = w.timeToClear();
  __edge.clearInState = w.state.clearIn;
  // E9: impactIn at arm for habitat / night watch
  __edge.impactAtArm = { hab: w.impactIn(-44, 62), watch: w.impactIn(60, 0), origin: w.impactIn(0, 0) };
  // E10: impactIn unscheduled calm = -1 (holdSky)
  __resetRng(7);
  const u = new StormField(() => 0); u.holdSky();
  __edge.impactUnscheduled = u.impactIn(0, 0);
}
'''


def _load_bundle(storm_src: str, noise_src: str, extra: str = '') -> str:
    return patch_spec.make_js_bundle(storm_src, noise_src) + '\n' + JS_PRELUDE + '\n' + extra


def _eval_json(ctx, code: str):
    return json.loads(ctx.eval(code))


def _compare_traces(py_trace: List[Dict], js_trace: List[Dict], fields: Optional[List[str]] = None):
    """Return (max_abs_diff, mismatches). Handles 'NaN'/'Infinity' string sentinels."""
    max_diff = 0.0
    mismatches = []
    if len(py_trace) != len(js_trace):
        return float('inf'), [f'length {len(py_trace)} vs {len(js_trace)}']
    for i, (a, b) in enumerate(zip(py_trace, js_trace)):
        keys = fields if fields is not None else sorted(set(a) & set(b))
        for k in keys:
            va, vb = a.get(k), b.get(k)
            if isinstance(va, str) or isinstance(vb, str):
                if str(va) != str(vb):
                    mismatches.append((i, k, va, vb))
                continue
            if isinstance(va, bool) or isinstance(vb, bool):
                if va != vb:
                    mismatches.append((i, k, va, vb))
                continue
            if va is None or vb is None:
                if va != vb:
                    mismatches.append((i, k, va, vb))
                continue
            d = abs(float(va) - float(vb))
            if d > max_diff:
                max_diff = d
            if d > 1e-9:
                mismatches.append((i, k, va, vb, d))
    return max_diff, mismatches[:10]


def _py_random_scenario():
    """Mirror runRandomScenario in Python (patched StormField with heading=None)."""
    rng = sref.LCG(424242)
    f = sref.StormField(rand=rng)
    f.holdSky()
    for _ in range(300):
        f.advance(1 / 60, {'x': -44, 'z': 62})
    f.arm(48)
    trace = []
    for i in range(900):
        f.advance(1 / 60, {'x': i * 0.1 - 30, 'z': i * 0.05})
        if i % 30 == 0:
            trace.append(_py_snap(f, {'x': -44, 'z': 62}))
    f.arm(75)
    for i in range(1200):
        f.advance(1 / 60, {'x': 2, 'z': -3})
        if i % 30 == 0:
            trace.append(_py_snap(f, {'x': 0, 'z': 0}))
    return trace, rng.draws


def _num_js(v):
    if isinstance(v, float):
        if math.isnan(v):
            return 'NaN'
        if math.isinf(v):
            return 'Infinity' if v > 0 else '-Infinity'
    return v


def _py_snap(f, focus):
    o = f.outlook(focus)
    return {
        'phase': f.phase, 'hold': _num_js(f.hold), 't': f.t, 'tick': f.tick,
        'heading': f.heading, 'targetHeading': f.targetHeading, 'h0': f.h0, 'veer': f.veer,
        'wx': f.wx, 'wz': f.wz, 'edge': f.edge, 'trail': f.trail, 'amplitude': f.amplitude,
        'speed': f.speed, 'gust': f.gust, 'gustEnv': f.gustEnv, 'dustLoad': f.dustLoad,
        'scheduled': f.scheduled, 'pendingLead': f.pendingLead,
        'enabled': f.enabled, 'pinned': f.pinned, 'clearIn': _num_js(f.timeToClear()),
        'outlookIn': _num_js(o['in']), 'outlookBearing': o['bearing'],
        'covHab': f.coverage(-44, 62), 'locHab': f.local(-44, 62), 'locSci': f.local(4, 70),
    }


def main() -> int:
    storm, noise = patch_spec.load_sources()
    patched = patch_spec.apply_patch(storm)
    orig_js = _load_bundle(storm, noise, SCENARIO_RANDOM)
    patched_js = _load_bundle(patched, noise, SCENARIO_RANDOM)
    slice_js = _load_bundle(patched, noise, 'const PROBES_JSON = ' + PROBES_JSON + ';\n' + SCENARIO_SLICE)
    edge_js = _load_bundle(patched, noise, SCENARIO_EDGE)
    # optional S-02b demo bundle: fix lerp(...HOLD.calm) → lerp(HOLD.calm[0], HOLD.calm[1], Math.random())
    fixed_calm = storm.replace('lerp(...HOLD.calm)', 'lerp(HOLD.calm[0], HOLD.calm[1], Math.random())')
    fixed_calm_js = patch_spec.make_js_bundle(fixed_calm, noise) + '\n' + JS_PRELUDE + r'''
function __calmFixProbe() {
  __resetRng(7);
  const f = new StormField(() => 0);
  const ctorHold = f.hold;
  let entered = false, at = null;
  for (let i = 0; i < 500 * 60; i++) { f.advance(1 / 60, { x: 0, z: 0 }); if (f.phase !== 'calm') { entered = true; at = (i + 1) / 60; break; } }
  return { ctorHold, inRange: ctorHold >= 140 && ctorHold <= 230, entered, at };
}
'''

    results: Dict = {'status': 'ok', 'checks': {}}
    ok = True

    # ── P1: Python port vs real JS original ────────────────────────────────────────────────
    ctx = quickjs.Context()
    ctx.eval(orig_js)
    orig_rand = _eval_json(ctx, 'JSON.stringify(runRandomScenario())')
    py_trace, py_draws = _py_random_scenario()
    md, mm = _compare_traces(py_trace, orig_rand['trace'])
    p1 = {'max_abs_diff': md, 'mismatches': mm, 'py_draws': py_draws,
          'js_draws': orig_rand['draws'], 'samples': len(py_trace),
          'pass': (md <= 1e-12 and not mm and py_draws == orig_rand['draws'])}
    results['checks']['P1_python_vs_js_original_random'] = p1
    ok &= p1['pass']

    # ── P2: JS patched heading=null vs JS original, bit-for-bit ────────────────────────────
    ctx2 = quickjs.Context()
    ctx2.eval(patched_js)
    patched_null = _eval_json(ctx2, 'JSON.stringify(runRandomScenario())')
    md2, mm2 = _compare_traces(orig_rand['trace'], patched_null['trace'])
    p2 = {'max_abs_diff': md2, 'mismatches': mm2,
          'orig_draws': orig_rand['draws'], 'patched_null_draws': patched_null['draws'],
          'identical': (md2 == 0.0 and not mm2 and orig_rand['draws'] == patched_null['draws']),
          'pass': (md2 == 0.0 and not mm2 and orig_rand['draws'] == patched_null['draws'])}
    results['checks']['P2_js_patched_null_vs_original'] = p2
    ok &= p2['pass']

    # ── P3: JS patched arm(90, −π/4) slice vs Python golden ────────────────────────────────
    golden_path = HERE / 'slice-storm-golden.json'
    golden = json.loads(golden_path.read_text(encoding='utf-8')) if golden_path.exists() else sref.build_golden()
    sim = golden['simulation']
    ctxs = quickjs.Context()
    ctxs.eval(slice_js)
    js_slice = _eval_json(ctxs, 'JSON.stringify(runSliceScenario(12345))')
    # also a different seed (P4)
    js_slice_2 = _eval_json(ctxs, 'JSON.stringify(runSliceScenario(987654321))')
    phase_diffs = {}
    for k, pyv in sim['phase_times_rel_from_arm'].items():
        jsv = js_slice['phases'].get(k)
        phase_diffs[k] = None if (pyv is None or jsv is None) else abs(pyv - jsv)
    probe_diffs = {}
    max_probe_diff = 0.0
    for p in sref.PROBES:
        n = p['name']
        a = sim['probes'][n]
        b = js_slice['probes'][n]
        d = {'dust': abs(a['dust_rel'] - b['dust']) if b['dust'] is not None else None,
             'clear': abs(a['clear_rel'] - b['clear']) if b['clear'] is not None else None,
             'film': abs(a['film_016'] - b['film'])}
        probe_diffs[n] = d
        for v in d.values():
            if v is not None:
                max_probe_diff = max(max_probe_diff, v)
    p3 = {'phase_abs_diff_s': phase_diffs, 'probe_abs_diff': probe_diffs,
          'max_probe_abs_diff': max_probe_diff,
          'pass': (all(v is not None and v < 1e-6 for v in phase_diffs.values())
                   and max_probe_diff < 1e-6)}
    results['checks']['P3_js_patched_slice_vs_python_golden'] = p3
    ok &= p3['pass']

    p4 = {'same_after_arm': js_slice['phases'] == js_slice_2['phases']
          and js_slice['probes'] == js_slice_2['probes'],
          'pass': js_slice['phases'] == js_slice_2['phases'] and js_slice['probes'] == js_slice_2['probes']}
    results['checks']['P4_determinism_two_seeds'] = p4
    ok &= p4['pass']

    # ── P5/P6: edge cases and NaN bug ──────────────────────────────────────────────────────
    ctxe = quickjs.Context()
    ctxe.eval(edge_js)
    edge = _eval_json(ctxe, 'JSON.stringify(__edge)')
    h0z = edge['headingZero']
    p5 = {
        'heading_zero': {'h0': h0z['h0'], 'ok': abs(h0z['h0']) < 1e-12 and abs(h0z['wx'] - 1) < 1e-12
                         and abs(h0z['wz']) < 1e-12 and h0z['pending'] == 0},
        'heading_null_draws': edge['headingNullDraws'],
        'holdSky_clears': edge['holdSkyClears']['pending'] is None,
        'freeSky_clears': edge['freeSkyClears']['pending'] is None and edge['freeSkyClears']['holdIsNaN'],
        'force_clears': edge['forceClears']['pending'] is None and not edge['forceClears']['h0Is1234'],
        'queued_heading': edge['queuedHeading'],
        'impact_unscheduled': edge['impactUnscheduled'],
    }
    qh = edge['queuedHeading']
    p5_ok = (p5['heading_zero']['ok']
             and edge['headingNullDraws']['after'] - edge['headingNullDraws']['before'] == 1
             and p5['holdSky_clears'] and p5['freeSky_clears'] and p5['force_clears']
             and abs(qh['h0first'] - 0.5) < 1e-12 and abs((qh['h0second'] if qh['h0second'] is not None else 99) + 0.7) < 1e-12
             and qh['queued']['pendingHeading'] == -0.7
             and p5['impact_unscheduled'] == -1)
    p5['pass'] = bool(p5_ok)
    results['checks']['P5_edge_cases'] = p5
    ok &= p5['pass']

    p6 = {'js_nan_calm_hold': edge['nanCalmHold'],
          'python_nan_calm_hold': _python_nan_probe(),
          'timeToClear_at_arm_js': edge['timeToClearAtArm'],
          'timeToClear_at_arm_py': golden['time_to_clear_audit']['timeToClear_at_arm'],
          'impactAtArm_js': edge['impactAtArm']}
    ctxf = quickjs.Context()
    ctxf.eval(fixed_calm_js)
    p6['s02b_calm_fix'] = _eval_json(ctxf, 'JSON.stringify(__calmFixProbe())')
    p6['pass'] = (edge['nanCalmHold']['ctorHoldNaN'] and edge['nanCalmHold']['freeHoldNaN']
                  and not edge['nanCalmHold']['sandboxEntersStorm']
                  and p6['python_nan_calm_hold']['ctorHoldNaN']
                  and p6['s02b_calm_fix']['inRange'] and p6['s02b_calm_fix']['entered'])
    results['checks']['P6_nan_calm_hold_bug_and_fix'] = p6
    ok &= p6['pass']

    # timeToClear JS ≈ Python
    if abs(edge['timeToClearAtArm'] - golden['time_to_clear_audit']['timeToClear_at_arm']) > 1e-3:
        results['checks']['P6_nan_calm_hold_bug_and_fix']['timeToClear_match'] = False
        ok = False
    else:
        results['checks']['P6_nan_calm_hold_bug_and_fix']['timeToClear_match'] = True

    results['status'] = 'ok' if ok else 'FAIL'
    (HERE / 'js-parity.json').write_text(json.dumps(results, ensure_ascii=False, indent=1),
                                         encoding='utf-8')
    print(f"[js_parity] status={results['status']}")
    for k, v in results['checks'].items():
        print(f"  {k}: {'PASS' if v.get('pass') else 'FAIL'}")
    print(f"[js_parity] P1 max|Δ|={p1['max_abs_diff']:.3g} samples={p1['samples']} draws={p1['py_draws']}/{p1['js_draws']}")
    print(f"[js_parity] P2 max|Δ|={p2['max_abs_diff']:.3g} identical={p2['identical']}")
    print(f"[js_parity] P3 phaseDiffs={phase_diffs} maxProbeDiff={max_probe_diff:.3g}")
    print(f"[js_parity] P5 heading0 h0={h0z['h0']} nullDraws={edge['headingNullDraws']}")
    print(f"[js_parity] P6 nan={edge['nanCalmHold']} fix={p6['s02b_calm_fix']}")
    return 0 if ok else 1


def _python_nan_probe():
    f = sref.StormField(rand=sref.LCG(7))
    ctor = math.isnan(f.hold)
    f.holdSky()
    f.freeSky()
    free = math.isnan(f.hold)
    entered = False
    for _ in range(500 * 60):
        f.advance(1 / 60, {'x': 0.0, 'z': 0.0})
        if f.phase != 'calm':
            entered = True
            break
    return {'ctorHoldNaN': ctor, 'freeHoldNaN': free, 'sandboxEntersStorm': entered}


if __name__ == '__main__':
    raise SystemExit(main())
