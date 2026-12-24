#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 · self-tests and regression for storm_ref.py (pure Python; no quickjs needed).

Run from this directory:
    python3 test_storm_ref.py -v
Exit 0 = all pass.
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import storm_ref as S  # noqa: E402

REPO = HERE.parents[2]
STORM_JS = REPO / 'src' / 'world' / 'storm.js'
VERIFY_TXT = REPO / 'docs' / 'GDD-refs' / 'm1' / 'verify_output.txt'

_CACHE = {}


def golden():
    if 'g' not in _CACHE:
        _CACHE['g'] = S.build_golden()
    return _CACHE['g']


class TestProvenance(unittest.TestCase):
    def test_constants_exist_in_repo_source(self):
        src = STORM_JS.read_text(encoding='utf-8')
        for needle in [
            'const HOLD = { calm: [140, 230], watch: 42, peak: 26, aftermath: 55 };',
            'const LEAD_SPEED = 21;', 'const TAIL_SPEED = 27;', 'const SPAWN = 320;',
            'const SLAB_TAIL = 260;', 'const BAND = 46;', 'const FACE_AT_LAUNCH = 150;',
            'const WATCH_CREEP = (SPAWN - BAND - FACE_AT_LAUNCH) / HOLD.watch;',
            'if (this.edge > SPAWN * 0.5) { this.phase = \'peak\'; this.t = 0; }',
            'this.edge += WATCH_CREEP * dt;',
            'lerp(...HOLD.calm)',
        ]:
            self.assertIn(needle, src, needle)
        self.assertEqual(S.WATCH_CREEP, (320 - 46 - 150) / 42)
        self.assertAlmostEqual(S.WATCH_CREEP, 2.9523809523809526, places=12)

    def test_m1_draft_constants(self):
        draft = (REPO / 'docs' / 'GDD-refs' / 'm1' / 'draft-firstNightData.js').read_text(encoding='utf-8')
        self.assertIn('heading: -Math.PI / 4', draft)
        self.assertIn('lead: 90', draft)
        self.assertIn('T_DRIVE: 60', draft)
        self.assertIn('report: 900', draft)

    def test_probe_coordinates(self):
        props = (REPO / 'src' / 'world' / 'props.js').read_text(encoding='utf-8')
        self.assertIn("x: hx - 6.77, z: hz + 9.98", props)
        self.assertIn("x: vx + 16, z: vz + 2", props)
        self.assertIn("x: sx + 4, z: sz + 10", props)
        self.assertIn("x: cx2 - 9, z: cz2 - 8", props)
        self.assertIn("x: ix - 3, z: iz + 20", props)


class TestJsMath(unittest.TestCase):
    def test_fbm_reference_values(self):
        # Values captured from the real src/utils/noise.js in QuickJS (see js_parity.py / REPORT).
        self.assertEqual(S.fbm(0.0, 0.0, 3), 0.0)
        self.assertAlmostEqual(S.fbm(1.234, -5.678, 3), 0.30355988622154684, places=15)
        self.assertAlmostEqual(S.fbm(-100.5, 42.25, 3), 0.24960563668535987, places=15)
        self.assertAlmostEqual(S.fbm(0.011, 0.022, 3), 0.0018029102789066747, places=15)

    def test_smoothstep_and_nan(self):
        self.assertEqual(S.smoothstep(-1, 2, -2), 0.0)
        self.assertEqual(S.smoothstep(-1, 2, 3), 1.0)
        self.assertEqual(S.smoothstep(-1, 2, 0.5), 0.5)
        self.assertTrue(math.isnan(S.js_max(0.0, float('nan'))))
        self.assertTrue(math.isnan(S.js_min(1.0, float('nan'))))
        self.assertTrue(math.isnan(S.lerp(140.0, 230.0)))  # lerp(...HOLD.calm) → NaN

    def test_number_is_finite(self):
        self.assertTrue(S.js_is_finite(0))
        self.assertTrue(S.js_is_finite(-math.pi / 4))
        self.assertFalse(S.js_is_finite(None))
        self.assertFalse(S.js_is_finite(float('nan')))
        self.assertFalse(S.js_is_finite(float('inf')))
        self.assertFalse(S.js_is_finite(True))


class TestM1Model(unittest.TestCase):
    def test_m1_reproduces_verify_output(self):
        m1 = S.m1_verify_slice_model()
        self.assertAlmostEqual(m1['front_len'], 22.857142857, places=6)
        self.assertAlmostEqual(m1['clear_len'], 27.555555556, places=6)
        self.assertAlmostEqual(m1['front_to_calm'], 131.412698413, places=6)
        self.assertAlmostEqual(m1['from_arm']['peak'], 112.857142857, places=6)
        self.assertAlmostEqual(m1['from_arm']['clearing'], 138.857142857, places=6)
        self.assertAlmostEqual(m1['from_arm']['aftermath'], 166.412698413, places=6)
        self.assertAlmostEqual(m1['from_arm']['calm'], 221.412698413, places=6)
        for name, want in S.M1_PUBLISHED['probe_dust_rel'].items():
            self.assertAlmostEqual(m1['probes'][name]['dust_rel'], want, delta=0.051)
        for name, want in S.M1_PUBLISHED['probe_clear_rel'].items():
            self.assertAlmostEqual(m1['probes'][name]['clear_rel'], want, delta=0.051)
        for name, want in S.M1_PUBLISHED['probe_along'].items():
            self.assertAlmostEqual(m1['probes'][name]['along'], want, delta=0.051)

    def test_verify_output_txt_strings(self):
        txt = VERIFY_TXT.read_text(encoding='utf-8')
        self.assertIn('front->peak 22.857  peak 26  clearing 27.556  aftermath 55', txt)
        self.assertIn('total front->calm 131.413', txt)
        self.assertIn('watch 7:03 front 7:45 peak 8:08 clearing 8:34 aftermath 9:01 calm 9:56', txt)
        self.assertIn('habitat_pad    s=  -75.0  dust +  99.5s @7:54  clear + 153.5s @8:48', txt)

    def test_true_analytic_fixed_axis(self):
        a = S.analytic_true_fixed_axis()
        self.assertEqual(a['edge_at_launch'], -196.0)
        self.assertEqual(a['face_at_launch'], -150.0)
        self.assertAlmostEqual(a['front_len'], 356.0 / 21.0, places=12)
        self.assertAlmostEqual(a['clear_len'], 744.0 / 27.0, places=12)
        self.assertAlmostEqual(a['front_to_calm'], 125.507936508, places=6)
        self.assertAlmostEqual(a['from_arm']['peak'], 90 + 356 / 21, places=9)
        w = (math.cos(S.SLICE_HEADING), math.sin(S.SLICE_HEADING))
        s_hab = -44.0 * w[0] + 62.0 * w[1]
        self.assertAlmostEqual(a['probes']['habitat_pad']['dust_rel'], 90 + (150 + s_hab) / 21, places=9)
        self.assertAlmostEqual(a['probes']['habitat_pad']['along'], s_hab, places=9)


class TestSliceSimulation(unittest.TestCase):
    def test_phase_times_canonical(self):
        sim = golden()['simulation']
        rel = sim['phase_times_rel_from_arm']
        self.assertAlmostEqual(rel['watch'], 48.016667, delta=0.02)
        self.assertAlmostEqual(rel['front'], 90.033333, delta=0.02)
        self.assertAlmostEqual(rel['peak'], 107.0, delta=0.02)
        self.assertAlmostEqual(rel['clearing'], 133.016667, delta=0.02)
        self.assertAlmostEqual(rel['aftermath'], 160.583333, delta=0.02)
        self.assertAlmostEqual(rel['calm_end'], 215.6, delta=0.02)
        self.assertAlmostEqual(sim['front_to_calm_sim_s'], 125.5667, delta=0.01)
        self.assertAlmostEqual(sim['front_to_peak_sim_s'], 16.9667, delta=0.01)
        self.assertAlmostEqual(sim['clearing_len_sim_s'], 27.5667, delta=0.01)

    def test_phase_delta_vs_m1_is_the_creep(self):
        sim = golden()['simulation']
        d = sim['phase_delta_vs_m1_spec_s']
        self.assertAlmostEqual(d['watch'], 0.0167, delta=0.02)
        self.assertAlmostEqual(d['front'], 0.0333, delta=0.02)
        for k in ('peak', 'clearing', 'aftermath', 'calm'):
            self.assertAlmostEqual(d[k], -5.857, delta=0.06)
        # the shift is the watch creep priced at LEAD_SPEED (124/21 = 5.9048 s) minus the one
        # discrete front frame the m1 model did not pay:
        self.assertAlmostEqual(abs(d['peak']), 124.0 / 21.0 - 1.0 / 30.0, delta=0.02)
        a = golden()['analytic_true_fixed_axis']
        self.assertAlmostEqual(a['edge_at_launch'], -320 + S.WATCH_CREEP * 42, places=12)
        self.assertAlmostEqual(480 / 21 - a['front_len'], 124 / 21, places=12)

    def test_m1_dust_and_clear_deltas(self):
        sim = golden()['simulation']
        d = sim['delta_vs_m1_table']
        self.assertAlmostEqual(d['habitat_pad']['delta_dust_s'], -5.295, delta=0.2)
        self.assertAlmostEqual(d['habitat_pad']['delta_clear_s'], -5.87, delta=0.1)
        self.assertAlmostEqual(d['night_watch']['delta_clear_s'], -6.09, delta=0.1)
        for v in d.values():
            self.assertLess(v['delta_dust_s'], -4.0)
            self.assertLess(v['delta_clear_s'], -5.0)

    def test_all_probes_resolved(self):
        sim = golden()['simulation']
        for p in S.PROBES:
            q = sim['probes'][p['name']]
            self.assertIsNotNone(q['dust_rel'], p['name'])
            self.assertIsNotNone(q['clear_rel'], p['name'])
            self.assertLess(q['dust_rel'], q['clear_rel'], p['name'])
            self.assertGreater(q['max_local'], 0.9, p['name'])
            self.assertGreater(q['film_016'], 0.5, p['name'])

    def test_habitat_film_matches_m1_scale(self):
        # m1 golden table: filmH ≈ 0.82 at 540 s (verify_output.txt). Our local() integral matches.
        sim = golden()['simulation']
        f540 = sim['probes']['habitat_pad']['film_016']
        self.assertGreater(f540, 0.6)
        self.assertLess(f540, 0.95)

    def test_quoted_probe_numbers(self):
        sim = golden()['simulation']['probes']
        self.assertAlmostEqual(sim['habitat_pad']['dust_rel'], 94.1833, delta=0.01)
        self.assertAlmostEqual(sim['habitat_pad']['clear_rel'], 147.6167, delta=0.01)
        self.assertAlmostEqual(sim['night_watch']['dust_rel'], 99.8333, delta=0.01)
        self.assertAlmostEqual(sim['night_watch']['clear_rel'], 151.75, delta=0.01)
        self.assertAlmostEqual(sim['greenhouse']['dust_rel'], 93.7167, delta=0.01)
        self.assertAlmostEqual(sim['science_pad']['dust_rel'], 96.1667, delta=0.01)

    def test_fixed_axis_sim_matches_closed_form(self):
        fixed = golden()['simulation_fixed_axis_no_veer']
        a = golden()['analytic_true_fixed_axis']
        for k in ('watch', 'front', 'peak', 'clearing', 'aftermath'):
            self.assertAlmostEqual(fixed['phase_times_rel_from_arm'][k], a['from_arm'][k], delta=0.12)
        self.assertAlmostEqual(fixed['phase_times_rel_from_arm']['calm_end'], a['from_arm']['calm'], delta=0.12)
        for name in ('habitat_pad', 'science_pad', 'night_watch', 'motor_pad'):
            self.assertAlmostEqual(fixed['probes'][name]['dust_rel'], a['probes'][name]['dust_rel'], delta=0.06)
            self.assertAlmostEqual(fixed['probes'][name]['clear_rel'], a['probes'][name]['clear_rel'], delta=0.09)

    def test_dt_sensitivity(self):
        ds = golden()['dt_sensitivity']
        vals = [ds[k]['phase_times_rel_from_arm']['peak'] for k in ('1/60', '1/30', '0.05')]
        self.assertLess(max(vals) - min(vals), 0.1)
        vals = [ds[k]['habitat_dust_rel'] for k in ('1/60', '1/30', '0.05')]
        self.assertLess(max(vals) - min(vals), 0.1)

    def test_determinism_digest(self):
        a = S.simulate_slice(with_adapters=False)
        b = S.simulate_slice(with_adapters=False)
        self.assertEqual(a['meta']['trace_digest_sha256'], b['meta']['trace_digest_sha256'])


class TestImpactIn(unittest.TestCase):
    def test_impactIn_error_below_0_1s(self):
        sim = golden()['simulation']
        for name, v in sim['impactIn_validation'].items():
            self.assertLessEqual(v['max_abs_err'], 0.1, (name, v['max_abs_err']))
            self.assertLessEqual(abs(v['at_arm_err']), 0.1, name)

    def test_fixed_axis_closed_form_exact_to_step(self):
        # with the wind axis frozen, first-dust = 90 + (along + 150)/21 must match the simulated
        # first-positive frame to within one fixed step (the analytic form the patch uses).
        fixed = golden()['simulation_fixed_axis_no_veer']
        w = (math.cos(S.SLICE_HEADING), math.sin(S.SLICE_HEADING))
        for p in S.PROBES:
            along = p['x'] * w[0] + p['z'] * w[1]
            want = S.SLICE_LEAD + (along + S.FACE_AT_LAUNCH) / S.LEAD_SPEED
            got = fixed['probes'][p['name']]['dust_rel']
            self.assertAlmostEqual(got, want, delta=3.0 / 60.0 + 0.005, msg=p['name'])
            want_c = (S.SLICE_LEAD + 356.0 / 21.0 + 26.0
                      + (along + S.BAND + 424.0) / S.TAIL_SPEED)
            got_c = fixed['probes'][p['name']]['clear_rel']
            self.assertAlmostEqual(got_c, want_c, delta=5.5 / 60.0, msg=p['name'])

    def test_m16_literal_formula_is_late(self):
        sim = golden()['simulation']
        for name in ('habitat_pad', 'science_pad', 'hub_pad', 'motor_pad', 'night_watch'):
            v = sim['m16_literal_impact_at_arm'][name]
            # m16's (s - BAND + SPAWN)/21 ignores the 124 m watch creep → ~5.9 s late; the real
            # veer (±0.44 rad) moves each probe's along by ±10 m, so the total is -4.6…-6.7 s.
            self.assertLess(v['delta_s'], -4.0, name)
            self.assertGreater(v['delta_s'], -7.0, name)

    def test_impactIn_phase_contract(self):
        f = S.StormField(rand=S.LCG(1))
        f.holdSky()
        self.assertEqual(f.impactIn(0, 0), -1.0)
        f.arm(90, S.SLICE_HEADING)
        self.assertAlmostEqual(f.impactIn(-44, 62), 94.148, delta=0.05)
        self.assertEqual(S.fmt_mmss_floor(f.impactIn(-44, 62)), '1:34')
        self.assertAlmostEqual(f.outlook({'x': 0, 'z': 0})['bearing'], 135.0, places=9)
        # during watch/front/peak impactIn is non-negative and decreases to 0
        prev = None
        for _ in range(60 * 130):
            f.advance(1 / 60, {'x': -44, 'z': 62})
            if f.phase in ('watch', 'front'):
                v = f.impactIn(-44, 62)
                if prev is not None and f.phase == 'watch':
                    self.assertLessEqual(v, prev + 1e-6)
                prev = v
        self.assertEqual(f.impactIn(-44, 62), 0.0)


class TestForecastSubset(unittest.TestCase):
    def test_sigma_matches_m6_table(self):
        table = {30: (6.0, 3.35, 0.058), 60: (9.0, 4.7, 0.076), 90: (12.0, 6.05, 0.094),
                 120: (15.0, 7.4, 0.112), 180: (21.0, 10.1, 0.148)}
        for L, (se, sb, si) in table.items():
            s = S.forecast_sigma(float(L), 0)
            self.assertAlmostEqual(s['sigmaEta'], se, places=6)
            self.assertAlmostEqual(s['sigmaBearingDeg'], sb, places=6)
            self.assertAlmostEqual(s['sigmaI'], si, places=6)
            self.assertAlmostEqual(s['maeEta'], se * math.sqrt(2 / math.pi), places=6)

    def test_m6_example_record(self):
        s = S.forecast_sigma(62.0, 0)
        self.assertAlmostEqual(s['sigmaEta'], 9.2, places=6)
        self.assertAlmostEqual(s['sigmaBearingDeg'], 4.79, places=6)
        self.assertAlmostEqual(s['sigmaI'], 0.0772, places=6)
        self.assertAlmostEqual(s['coneDeg'], 7.88, places=2)
        self.assertAlmostEqual(s['pWindow'], 0.898, delta=0.002)

    def test_station_levels(self):
        s0 = S.forecast_sigma(90, 0)
        s1 = S.forecast_sigma(90, 1)
        s2 = S.forecast_sigma(90, 2)
        self.assertAlmostEqual(s1['sigmaEta'], 0.85 * s0['sigmaEta'], places=9)
        self.assertAlmostEqual(s2['sigmaEta'], 0.85 ** 2 * s0['sigmaEta'], places=9)
        self.assertGreaterEqual(S.forecast_sigma(0, 2)['sigmaBearingDeg'], 1.5)

    def test_pWindow_definition(self):
        s = S.forecast_sigma(90, 0)
        self.assertAlmostEqual(s['pWindow'], 2 * S.phi(15 / 12.0) - 1, places=12)
        self.assertAlmostEqual(s['pWindow'], 0.7887, delta=0.001)

    def test_slice_forecast_fields_and_values(self):
        g = golden()
        c = S.forecast_contract()
        names = {f['name'] for f in c['fields']}
        for req in ('phase', 'scheduled', 'on', 'in', 'frontIn', 'frontInMmss', 'impactHab',
                    'impactHabMmss', 'impactFocus', 'bearingDeg', 'speedMs', 'load',
                    'visibilityM', 'visibilityLoS_M', 'progress', 'etaUncertainty',
                    'sigmaBearingDeg', 'sigmaI', 'coneDeg', 'pWindow', 'exact', 'stationLevel'):
            self.assertIn(req, names)
        self.assertEqual(len(c['conflicts']), 6)
        arm = g['simulation']['forecast_first_frame_after_arm']
        self.assertEqual(arm['phase'], 'calm')
        self.assertAlmostEqual(arm['frontIn'], 90.0, delta=0.02)   # one frame after arm
        self.assertIn(arm['frontInMmss'], ('1:29', '1:30'))  # floor countdown, 1 frame after arm
        self.assertAlmostEqual(arm['impactHab'], 94.148, delta=0.15)
        self.assertEqual(arm['impactHabMmss'], '1:34')
        self.assertAlmostEqual(arm['bearingDeg'], 135.0, places=6)
        self.assertAlmostEqual(arm['visibilityM'], 125.2, delta=0.5)
        self.assertTrue(arm['exact'])
        # during watch the ribbon has frontIn <= 42 and bearing still within ±31° of 135
        w = next(s for s in g['simulation']['forecast_samples'] if s['phase'] == 'watch')
        self.assertLessEqual(w['frontIn'], 42.0)
        self.assertLess(abs(w['bearingDeg'] - 135.0), 31.0)
        # visibility collapses at storm peak
        pk = next(s for s in g['simulation']['forecast_samples'] if s['phase'] == 'peak')
        self.assertLess(pk['visibilityM'], 60.0)
        face = next(s for s in g['simulation']['forecast_samples'] if s['phase'] == 'front')
        self.assertLess(face['impactHab'], 6.0)

    def test_visibility_law_at_night_clear(self):
        f = S.StormField(rand=S.LCG(1))
        f.holdSky()
        for _ in range(10):
            f.advance(1 / 60, {'x': 0, 'z': 0})
        v = S.slice_visibility(f, {'x': 0, 'z': 0})
        self.assertAlmostEqual(v, math.sqrt(math.log(2)) / 0.00665, places=6)  # 125.2 m
        self.assertAlmostEqual(v, 125.2, delta=0.1)

    def test_time_series_monotone_frontIn(self):
        ts = golden()['simulation']['time_series_1hz']
        fi = [x for x in ts['frontIn'] if x is not None and x > 0]
        self.assertAlmostEqual(fi[0], 90.0, delta=1.1)
        for a, b in zip(fi, fi[1:]):
            self.assertLessEqual(b, a + 1e-9)

    def test_forecast_contract_json_written(self):
        p = HERE / 'slice-forecast-contract.json'
        if p.exists():
            c = json.loads(p.read_text(encoding='utf-8'))
            self.assertEqual(c['contract'], 'rsb.slice.forecast.v1')
            self.assertIn('sample_snapshots', c)


class TestTimeToClear(unittest.TestCase):
    def test_overestimate(self):
        t = golden()['time_to_clear_audit']
        self.assertAlmostEqual(t['timeToClear_at_arm'], 172.190476, places=3)
        self.assertAlmostEqual(t['true_arm_to_aftermath'], 160.583333, places=3)
        self.assertAlmostEqual(t['overestimate_at_arm_s'], 11.607143, places=2)


class TestPatchHygienePython(unittest.TestCase):
    def test_heading_zero_is_finite(self):
        f = S.StormField(rand=S.LCG(5))
        f.holdSky()
        f.arm(90, 0.0)
        self.assertEqual(f.pendingHeading, 0.0)
        self.assertEqual(f.h0, 0.0)
        self.assertEqual(f.wx, 1.0)
        self.assertEqual(f.wz, 0.0)

    def test_heading_null_rolls_once_at_watch(self):
        rng = S.LCG(5)
        f = S.StormField(rand=rng)
        f.holdSky()
        f.arm(90, None)
        self.assertIsNone(f.pendingHeading)
        d0 = rng.draws
        for _ in range(48 * 60 + 3):
            f.advance(1 / 60, {'x': 0, 'z': 0})
        self.assertEqual(rng.draws, d0 + 1)
        self.assertEqual(f.phase, 'watch')

    def test_finite_heading_freezes_calm_veer(self):
        f = S.StormField(rand=S.LCG(5))
        f.holdSky()
        f.arm(90, S.SLICE_HEADING)
        for _ in range(47 * 60):
            f.advance(1 / 60, {'x': 0, 'z': 0})
        self.assertAlmostEqual(f.heading, S.SLICE_HEADING, places=12)
        self.assertAlmostEqual(f.veer, 0.0, places=12)
        self.assertAlmostEqual(f.outlook({'x': 0, 'z': 0})['bearing'], 135.0, places=9)

    def test_clear_paths(self):
        f = S.StormField(rand=S.LCG(5))
        f.holdSky()
        f.arm(90, 1.234)
        f.holdSky()
        self.assertIsNone(f.pendingHeading)
        f.arm(90, 1.234)
        f.freeSky()
        self.assertIsNone(f.pendingHeading)
        f.holdSky()
        f.arm(90, 1.234)
        f.force('watch')
        self.assertIsNone(f.pendingHeading)
        self.assertNotAlmostEqual(f.h0, 1.234, places=3)

    def test_queued_beat_keeps_heading(self):
        f = S.StormField(rand=S.LCG(5))
        f.holdSky()
        f.arm(48, 0.5)
        while f.phase != 'watch':
            f.advance(1 / 60, {'x': 0, 'z': 0})
        self.assertAlmostEqual(f.h0, 0.5, places=12)
        f.arm(60, -0.7)
        self.assertEqual(f.pendingLead, 60.0)
        self.assertEqual(f.pendingHeading, -0.7)
        last = f.phase
        seen_next_watch = False
        for _ in range(60 * 500):
            f.advance(1 / 60, {'x': 0, 'z': 0})
            if f.phase == 'watch' and last != 'watch':
                seen_next_watch = True
                break
            last = f.phase
        self.assertTrue(seen_next_watch)
        self.assertAlmostEqual(f.h0, -0.7, places=12)


class TestNanCalmBug(unittest.TestCase):
    def test_nan_hold_in_python_port(self):
        f = S.StormField(rand=S.LCG(5))
        self.assertTrue(math.isnan(f.hold))
        f.holdSky()
        f.freeSky()
        self.assertTrue(math.isnan(f.hold))
        for _ in range(500 * 60):
            f.advance(1 / 60, {'x': 0, 'z': 0})
        self.assertEqual(f.phase, 'calm')

    def test_s02b_fix_restores_natural_calm(self):
        rng = S.LCG(5)
        f = S.StormField(rand=rng)
        f.freeSky()
        f.hold = S.lerp(S.HOLD_CALM[0], S.HOLD_CALM[1], rng())
        self.assertTrue(140.0 <= f.hold <= 230.0)
        for _ in range(int((f.hold + 2) * 60)):
            f.advance(1 / 60, {'x': 0, 'z': 0})
        self.assertIn(f.phase, ('watch', 'front'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
