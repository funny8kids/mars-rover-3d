#!/usr/bin/env python3
"""Static verification for the W1 patch kit (WP-16) — pure Python, no node.

Defaults are the W1 targets inside the repository:
    src/slice/firstNightData.js   (copy of docs/GDD-refs/m1/draft-firstNightData.js + firstNightData.patch.md)
    src/world/storm.js            (fe0115e + docs/g0a-refs/m14/storm_patch.diff)

Usage (from repo root):
    python3 verify_w1_kit.py                      # semantic anchors (default targets)
    python3 verify_w1_kit.py --strict-hashes      # also require exact sha256 of the two patched files
    python3 verify_w1_kit.py --first-night PATH --storm PATH --config PATH
"""
from __future__ import annotations
import argparse, hashlib, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent

def _read(p: pathlib.Path) -> str:
    return p.read_text(encoding='utf-8')

def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

class Checker:
    def __init__(self):
        self.passed = 0
        self.failed = []
    def check(self, cond, label, detail=''):
        if cond:
            self.passed += 1
            print(f'PASS  {label}')
        else:
            self.failed.append((label, detail))
            print(f'FAIL  {label}' + (f'  [{detail}]' if detail else ''))
    def eq(self, got, want, label):
        self.check(got == want, label, f'got={got!r} want={want!r}')

def _str_array(text: str, key: str):
    m = re.search(r'\b' + re.escape(key) + r'\s*:\s*\[(.*?)\]', text, re.S)
    if not m:
        return None
    return re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(1)) and [a or b for a, b in re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(1))]

def _parse_zones(cfg: str):
    m = re.search(r'export const ZONES = \{(.*?)\n\};', cfg, re.S)
    if not m:
        return None
    zones = {}
    for line in m.group(1).splitlines():
        mm = re.match(r"\s*(\w+):\s*\{(.*)", line)
        if mm:
            zones[mm.group(1)] = 'teleport:true' in mm.group(2).replace(' ', '')
    return zones

def verify_first_night(text: str, cfg: str, ck: Checker, exp_text: str = ''):
    # ---- D3: onlineAtStart + links cover all 6 district rigs (GRID_COUNT = 6) ----
    zones = _parse_zones(cfg)
    ck.check(zones is not None, 'config.js ZONES parsed')
    teleport = {k for k, v in (zones or {}).items() if v}
    ck.eq(teleport, {'hub', 'launch', 'habitat', 'industry', 'comms', 'science', 'motor'},
          'config.js teleport zones = 7 (hub + 6 districts)')
    districts = teleport - {'hub'}
    ck.eq(len(districts), 6, 'GRID_COUNT equivalent = 7-1 = 6')
    online = _str_array(text, 'onlineAtStart')
    links = _str_array(text, 'links')
    ck.check(online is not None and links is not None, 'onlineAtStart/links parsed')
    online = online or []
    links = links or []
    ck.eq(sorted(online), sorted(['hub', 'launch', 'motor', 'comms', 'industry']),
          'D3 onlineAtStart includes launch (+hub)')
    ck.eq(links, ['science', 'habitat'], 'D3 links = science + habitat (two-link design)')
    online_districts = (set(online) & districts)
    ck.eq(online_districts, {'launch', 'motor', 'comms', 'industry'}, 'D3 4 district rigs online at t=0')
    ck.check(online_districts.isdisjoint(set(links)), 'D3 onlineAtStart and links disjoint')
    ck.eq(online_districts | set(links), districts, 'D3 onlineAtStart|links == all 6 district rigs (6/6)')
    ck.check('hub' in online and 'hub' not in districts, 'D3 hub online but excluded from GRID_COUNT')

    # ---- D7: hardStop = 1080 s (18:00), report auto at 900 ----
    m = re.search(r'\bhardStop\s*:\s*(\d+)', text)
    ck.eq(int(m.group(1)) if m else None, 1080, 'D7 deadlines.hardStop == 1080')
    m = re.search(r'\breport\s*:\s*(\d+)', text)
    ck.eq(int(m.group(1)) if m else None, 900, 'D7 deadlines.report == 900')
    mb = re.search(r"\{\s*id:\s*'B11_report'[^}]*\}", text)
    b11 = mb.group(0) if mb else ''
    ck.eq(re.search(r'deadline:\s*(\d+)', b11).group(1) if 'deadline:' in b11 else None, '1080',
          'D7 B11_report deadline == 1080')
    ck.eq(re.search(r'auto:\s*(\d+)', b11).group(1) if 'auto:' in b11 else None, '900',
          'D7 B11_report auto == 900')
    ck.check('1320' not in text, 'D7 old slow-cap 1320 absent')

    # ---- D2: trust dual-ledger annotation, trustEvents values unchanged ----
    ck.check('85.3/63.3/68.7/31.5' in text and '62.5/67.9/31.9' in text and '62.5/67.1/29.7' in text,
             'D2 dual-ledger annotation present (fixture + R05 arithmetic/dynamics)')
    mte = re.search(r'trustEvents:\s*\{(.*?)\}', text, re.S)
    te = {}
    if mte:
        for k, v in re.findall(r'(\w+):\s*([+-]?\d+)', mte.group(1)):
            te[k] = int(v)
    ck.eq(te, {'links': 6, 'delivery': 8, 'rescueHome': 10, 'cleaned': 6,
               'criticalOnce': -4, 'deliveryFail': -4, 'rescueLost': -4, 'linkCatchup': -4},
          'D2 trustEvents values unchanged (links+delivery+home+cleaned = 70)')

    # ---- D4: PULSE.states order CRITICAL -> THRIVING -> STEADY -> STRAINED ----
    ms = re.search(r'PULSE\s*=\s*\{(.*?)\n\};', text, re.S)
    pulse_block = ms.group(1) if ms else ''
    st_block = re.search(r'states\s*:\s*\[(.*?)\n  \],', pulse_block, re.S)
    lines = [l for l in (st_block.group(1) if st_block else '').splitlines() if 'id:' in l]
    parsed = []
    for l in lines:
        def g(k, pat=r"'([^']*)'"):
            mm = re.search(k + r'\s*:\s*' + pat, l)
            return mm.group(1) if mm else None
        parsed.append({
            'id': g('id'), 'zh': g('zh'), 'en': g('en'), 'tone': g('tone'),
            'rule': g('rule', r"'([^']*)'"), 'hold': g('hold', r'(\d+)'),
        })
    order = [p['id'] for p in parsed]
    ck.eq(order, ['CRITICAL', 'THRIVING', 'STEADY', 'STRAINED'], 'D4 PULSE.states order')
    expected = {
        'CRITICAL': {'zh': '危殆', 'en': 'CRITICAL', 'tone': '#ff5a4a', 'rule': 'min(P,W,O,H) < 15 || pulse < 35', 'hold': '0'},
        'THRIVING': {'zh': '安稳', 'en': 'THRIVING', 'tone': '#71e6c8', 'rule': 'pulse >= 70 && min >= 50', 'hold': '3'},
        'STEADY':   {'zh': '维持', 'en': 'STEADY',   'tone': '#5fd4e8', 'rule': 'pulse >= 55 && min >= 35', 'hold': '3'},
        'STRAINED': {'zh': '告急', 'en': 'STRAINED', 'tone': '#ffb140', 'rule': 'otherwise', 'hold': '2'},
    }
    for p in parsed:
        exp = expected.get(p['id'], {})
        got = {k: p[k] for k in exp}
        ck.eq(got, exp, f"D4 state {p['id']} fields preserved")
    ck.check(parsed and parsed[-1]['rule'] == 'otherwise', 'D4 otherwise is the last (fallback) state')

    # semantic equivalence of parsed order/rules with verify_slice.py:62-68 over a grid
    def eval_parsed(P, W, O, H):
        pulse = .35 * P + .25 * W + .20 * O + .20 * H
        mn = min(P, W, O, H)
        env = {'P': P, 'W': W, 'O': O, 'H': H, 'mn': mn, 'pulse': pulse, 'True': True}
        for p in parsed:
            r = p['rule']
            if r == 'otherwise':
                return p['id']
            py = r.replace('min(P,W,O,H)', 'mn')
            py = re.sub(r'\bmin\b', 'mn', py).replace('&&', ' and ').replace('||', ' or ')
            if eval(py, {'__builtins__': {}}, env):
                return p['id']
        return None
    def eval_verify_slice(P, W, O, H):
        pulse = .35 * P + .25 * W + .20 * O + .20 * H
        mn = min(P, W, O, H)
        if mn < 15 or pulse < 35: return 'CRITICAL'
        if pulse >= 70 and mn >= 50: return 'THRIVING'
        if pulse >= 55 and mn >= 35: return 'STEADY'
        return 'STRAINED'
    bad = None
    for P in range(0, 101, 10):
        for W in range(0, 101, 10):
            for O in range(0, 101, 10):
                for H in range(0, 101, 10):
                    a, b = eval_parsed(P, W, O, H), eval_verify_slice(P, W, O, H)
                    if a != b:
                        bad = (P, W, O, H, a, b); break
                if bad: break
            if bad: break
        if bad: break
    ck.check(bad is None, 'D4 parsed order+rules == verify_slice.py:62-68 over 11^4 grid', str(bad))

    # ---- D9: LOADOUTS[1].apply inertial modifier, never comms ----
    ml = re.search(r'export const LOADOUTS\s*=\s*\[(.*?)\n\];', text, re.S)
    lblock = ml.group(1) if ml else ''
    card_ids = re.findall(r"id:\s*'([^']+)'", lblock)
    ck.eq(card_ids[:2], ['motor', 'inertial'], 'D9 LOADOUTS order = motor, inertial (2 cards, D6)')
    mi = re.search(r"\{\s*id:\s*'inertial'(.*?)\n  \},", lblock, re.S)
    ib = mi.group(1) if mi else ''
    ck.check("apply: () => {}" not in ib, 'D9 LOADOUTS[1].apply is not the empty function')
    mm = re.search(r'modifier:\s*\{\s*navDecayMul:\s*([0-9.]+)\s*,\s*navLandMul:\s*([0-9.]+)\s*\}', ib)
    ck.check(mm is not None and float(mm.group(1)) == 0.45 and float(mm.group(2)) == 1.25,
             'D9 modifier = {navDecayMul: 0.45, navLandMul: 1.25}', mm.group(0) if mm else 'missing')
    ma = re.search(r'apply:\s*\(([^)]*)\)\s*=>\s*(.*)', ib)
    apply_sig = ma.group(1).strip() if ma else ''
    apply_src = ma.group(2).strip() if ma else ''
    code_only = re.sub(r'//.*', '', text)
    ck.check("perks.add('comms')" not in code_only and 'perks.add("comms")' not in code_only,
             "D9 no perks.add('comms') anywhere in code (comms = full immunity at main.js:1469)")
    apply_code = re.sub(r'//.*', '', apply_src)
    ck.check("'comms'" not in apply_code and 'comms' not in apply_code,
             'D9 inertial apply body never touches comms')
    ck.check('perks.add' not in apply_code,
             'D9 inertial apply does not add any perk')
    ck.eq(apply_sig, 'perks, slice',
          'D9 apply signature (perks, slice) matches slice-spec-v2 §6')
    mi2 = re.search(r'slice\.inertial\s*=\s*\{\s*decayMul:\s*([0-9.]+)\s*,\s*landMul:\s*([0-9.]+)\s*\}', apply_code)
    ck.check(mi2 is not None and float(mi2.group(1)) == 0.45 and float(mi2.group(2)) == 1.25,
             'D9 apply sets slice.inertial = {decayMul: 0.45, landMul: 1.25}',
             mi2.group(0) if mi2 else 'missing')
    # 'inertial' must not collide with any campaign perk key or district key (slice state only)
    exp_keys = set(re.findall(r"^\s*(\w+):\s*\[", exp_text, re.M)) if exp_text else set()
    ck.check('inertial' not in exp_keys and 'inertial' not in teleport,
             "D9 'inertial' collides with no campaign upgrade/district key")
    ck.check("perks.has('comms')" not in apply_code and "perks.add('comms')" not in apply_code,
             "D9 inertial apply does not use comms perk")

    # ---- K-01 naming canon (m8: U+2013 EN DASH) ----
    mr = re.search(r'export const RESCUE\s*=\s*\{(.*?)\n\};', text, re.S)
    rblock = mr.group(1) if mr else ''
    mu = re.search(r"unit:\s*'([^']*)'", rblock)
    ck.eq(mu.group(1) if mu else None, 'K\u201301', 'K-01 unit uses U+2013 EN DASH (m8 canon)')
    ck.check('K-01' not in text, 'K-01 ASCII hyphen variant absent')
    ck.check(text.count('K\u201301') >= 3, 'K-01 canon spelling count >= 3', str(text.count('K\u201301')))

    # ---- D8: six canonical scripts, 168 s total, PA-102 = 18 s ----
    mc = re.search(r'export const CANON_SCRIPTS\s*=\s*\[(.*?)\n\];', text, re.S)
    cblock = mc.group(1) if mc else ''
    scripts = {sid: int(dur) for sid, dur in re.findall(r"id:\s*'([^']+)'[^}]*?dur:\s*(\d+)", cblock)}
    ck.eq(scripts, {'PA-102': 18, 'WX-102': 20, 'INT-102a': 20, 'INT-102c': 15, 'SIX-102': 75, 'INT-102b': 20},
          'D8 six canon scripts with canon dur')
    ck.eq(sum(scripts.values()), 168, 'D8 canon script total == 168 s')

    # ---- storm slice constants consumed by the storm.js patch ----
    ck.check(re.search(r'heading:\s*-\s*Math\.PI\s*/\s*4', text) is not None,
             'SLICE.storm.heading == -Math.PI / 4')
    mlead = re.search(r'\blead\s*:\s*(\d+)', text)
    ck.eq(int(mlead.group(1)) if mlead else None, 90, 'SLICE.storm.lead == 90')

def verify_storm(text: str, ck: Checker):
    checks = [
        ('arm(lead = 100, heading = null) {', 1, 'storm arm(lead, heading) signature'),
        ('this.pendingHeading = Number.isFinite(heading) ? heading : null;', 1, 'storm pendingHeading assignment'),
        ('holdSky() {\n    this.enabled = true; this.pinned = false; this.scheduled = true; this.pendingLead = 0;\n    this.pendingHeading = null;',
         1, 'storm holdSky clears pendingHeading'),
        ('freeSky() {\n    this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null;',
         1, 'storm freeSky clears pendingHeading'),
        ('force(phase) {\n    this.pendingHeading = null;', 1, 'storm force clears pendingHeading'),
        ('const fixed = this.pendingHeading; this.pendingHeading = null;', 1, '_startEvent consumes pendingHeading'),
        ('this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;',
         1, '_startEvent finite-or-dice expression'),
        ('if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }',
         1, 'storm.js:289 queue fix propagates pendingHeading'),
        ("if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {",
         1, 'advance() calm veer freeze while heading pending'),
        ('_headingAt(v) {', 1, 'impactIn helper _headingAt'),
        ('_alongAt(x, z, v) {', 1, 'impactIn helper _alongAt'),
        ('impactIn(x, z) {', 1, 'impactIn(x, z) method'),
    ]
    for needle, want, label in checks:
        n = text.count(needle)
        ck.eq(n, want, label + ' (anchor count)')
    ck.check('if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); }' not in text,
             'old storm.js:289 arm(lead) without heading absent')
    ck.check(text.count('for (let i = 0; i < 6; i++)') >= 2, 'impactIn uses 6 fixed-point iterations in both branches')
    ck.check('this._alongAt(v, z' not in text, 'typo guard')
    ck.check(text.count('impactIn(x, z) {') == 1 and '_alongAt(x, z, tw)' in text and '_alongAt(x, z, v0 + tau)' in text,
             'impactIn calls _alongAt with veer clock in calm and active phases')
    # state shape unchanged: pendingHeading must not leak into get state()
    m = re.search(r'get state\(\)\s*\{(.*?)\n  \}\n\}', text, re.S)
    ck.check(m is not None and 'pendingHeading' not in m.group(1), 'get state() shape unchanged (no pendingHeading)')

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--first-night', default=None)
    ap.add_argument('--storm', default=None)
    ap.add_argument('--config', default=None)
    ap.add_argument('--only', choices=['both', 'first-night', 'storm'], default='both',
                    help='staged verification: check one target after its patch is applied')
    ap.add_argument('--strict-hashes', action='store_true')
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    fn = pathlib.Path(a.first_night) if a.first_night else root / 'src/slice/firstNightData.js'
    st = pathlib.Path(a.storm) if a.storm else root / 'src/world/storm.js'
    cfg = pathlib.Path(a.config) if a.config else root / 'src/config.js'
    need_fn = a.only in ('both', 'first-night')
    need_st = a.only in ('both', 'storm')
    needed = ([fn, cfg] if need_fn else []) + ([st] if need_st else [])
    for p in needed:
        if not p.exists():
            print(f'FAIL  missing file {p}')
            return 1
    ck = Checker()
    if need_fn:
        exp = root / 'src/expedition.js'
        exp_text = _read(exp) if exp.exists() else ''
        print(f'firstNightData: {fn}')
        verify_first_night(_read(fn), _read(cfg), ck, exp_text)
    if need_st:
        print(f'storm.js: {st}')
        verify_storm(_read(st), ck)
    if a.strict_hashes:
        if need_fn:
            ck.eq(_sha(fn), '59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9',
                  'strict sha256 firstNightData.js == 6-hunk patched draft')
        if need_st:
            ck.eq(_sha(st), 'a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37',
                  'strict sha256 storm.js == storm_patch.diff applied to fe0115e')
    else:
        if need_fn: print(f'INFO  sha256 firstNightData = {_sha(fn)}')
        if need_st: print(f'INFO  sha256 storm.js       = {_sha(st)}')
    total = ck.passed + len(ck.failed)
    print(f'\nRESULT: {ck.passed}/{total} checks passed' + ('' if not ck.failed else ' — FAILURES:'))
    for label, detail in ck.failed:
        print(f'  - {label}  {detail}')
    return 0 if not ck.failed else 1

if __name__ == '__main__':
    raise SystemExit(main())
