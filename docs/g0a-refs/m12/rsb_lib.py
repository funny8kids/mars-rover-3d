#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rsb_lib.py — shared parsers and deterministic recomputations for the G0-a acceptance harness.

Member m12 · direction d15 (B8 acceptance-gate sub-item). Pure Python stdlib, no node.
Repository root is resolved from this file: <repo>/.ultramath/<swarm>/<member>/rsb_lib.py
"""
from __future__ import annotations
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

REL_DRAFT = 'docs/GDD-refs/m1/draft-firstNightData.js'
REL_VERIFY_PY = 'docs/GDD-refs/m1/verify_slice.py'
REL_VERIFY_OUT = 'docs/GDD-refs/m1/verify_output.txt'
REL_M1_REPORT = 'docs/GDD-refs/m1/REPORT.md'
REL_M8 = 'docs/GDD-refs/m8/narrative-data.json'
REL_M2_PY = 'docs/GDD-refs/m2/citypulse_ref.py'
REL_M2_OUT = 'docs/GDD-refs/m2/citypulse_ref_output.txt'
REL_M2_GDD = 'docs/GDD-refs/m2/CITY_PULSE_GDD.md'
REL_M4_JSON = 'docs/GDD-refs/m4/riglab-data.json'
REL_M4_SLICE = 'docs/GDD-refs/m4/slice-riglab.md'
REL_M4_VERIFY = 'docs/GDD-refs/m4/verify_riglab.py'
REL_SLICE = 'docs/GDD/16-slice-15min.md'
REL_PLAN = 'docs/GDD/SLICE-PLAN.md'

CAMPAIGN_KEYS = ['rsb.sol.v2', 'rsb.contracts.v2', 'rsb.passport', 'rsb.frontier.v1', 'rsb.landmarks.v1']


# ─────────────────────────────── text helpers ────────────────────────────────
def read(rel, root=ROOT):
    return (root / rel).read_text(encoding='utf-8')


def lineno(text, pos):
    return text.count('\n', 0, pos) + 1


def find_pos(text, needle, nth=1):
    pos = -1
    for _ in range(nth):
        pos = text.find(needle, pos + 1)
        if pos < 0:
            raise KeyError('needle not found (nth=%d): %r' % (nth, needle))
    return pos


def find_line(text, needle, nth=1):
    return lineno(text, find_pos(text, needle, nth))


def ev(rel, needle, nth=1, root=ROOT):
    """'path:line' evidence for the nth occurrence of needle in a repo file."""
    return '%s:%d' % (rel, find_line(read(rel, root), needle, nth))


def md5_text(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()


def json_dump(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    path.write_text(text, encoding='utf-8')
    return text


# ───────────────────────────── JS literal helpers ─────────────────────────────
def extract_js_block(text, name):
    """Return (source_slice, offset) of the bracketed literal assigned to `export const NAME =`."""
    m = re.search(r'(?:export\s+)?const\s+' + re.escape(name) + r'\s*=\s*', text)
    if not m:
        raise KeyError(name)
    i = m.end()
    opener = text[i]
    assert opener in '[{', (name, opener)
    closer = ']' if opener == '[' else '}'
    depth = 0
    j = i
    quote = None
    esc = False
    lc = False
    bc = False
    while j < len(text):
        c = text[j]
        nxt = text[j + 1] if j + 1 < len(text) else ''
        if lc:
            if c == '\n':
                lc = False
        elif bc:
            if c == '*' and nxt == '/':
                bc = False
                j += 1
        elif quote:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == quote:
                quote = None
        else:
            if c == '/' and nxt == '/':
                lc = True
                j += 1
            elif c == '/' and nxt == '*':
                bc = True
                j += 1
            elif c in "'\"`":
                quote = c
            elif c == opener:
                depth += 1
            elif c == closer:
                depth -= 1
                if depth == 0:
                    return text[i:j + 1], i
        j += 1
    raise ValueError('unclosed block: ' + name)


def _eval_num(expr):
    e = expr.strip().replace('Math.PI', repr(math.pi))
    if not re.fullmatch(r'[-+*/().\d\s]+', e):
        raise ValueError('non-arithmetic numeric expression: %r' % expr)
    return eval(e)  # noqa: S307 — restricted character class above


def _f(blk, key, cast=float):
    m = re.search(r'\b' + re.escape(key) + r'\s*:\s*(-?(?:\d+\.?\d*|\.\d+))', blk)
    if not m:
        raise KeyError(key)
    v = float(m.group(1))
    return int(v) if cast is int else v


def _s(blk, key):
    m = re.search(r'\b' + re.escape(key) + r"\s*:\s*'([^']*)'", blk)
    if not m:
        raise KeyError(key)
    return m.group(1)


def _str_list(srclist):
    return re.findall(r"'([^']*)'", srclist)


# ───────────────────────────── draft data parse ──────────────────────────────
def parse_draft(root=ROOT):
    text = read(REL_DRAFT, root)
    d = {}

    blk, _ = extract_js_block(text, 'SLICE')
    sl = {}
    sl['id'] = _s(blk, 'id')
    m = re.search(r"canon:\s*\{\s*sol:\s*(\d+),\s*act:\s*(\d+),\s*day:\s*(\d+),\s*title:\s*\[\s*'([^']+)',\s*'([^']+)'", blk)
    sl['canon'] = dict(sol=int(m.group(1)), act=int(m.group(2)), day=int(m.group(3)), title=[m.group(4), m.group(5)])
    m = re.search(r"\bname:\s*\[\s*'([^']+)',\s*'([^']+)'", blk)
    sl['name'] = [m.group(1), m.group(2)]
    sl['saveKey'] = _s(blk, 'saveKey')
    sl['logKey'] = _s(blk, 'logKey')
    sl['T_DRIVE'] = _f(blk, 'T_DRIVE')
    sl['autoPickAt'] = _f(blk, 'autoPickAt')
    sl['dayT'] = _f(blk, 'dayT')
    sl['battery0'] = _f(blk, 'battery0')
    m = re.search(r'spawn:\s*\{\s*x:\s*(-?[\d.]+),\s*z:\s*(-?[\d.]+),\s*yaw:\s*(-?[\d.]+)', blk)
    sl['spawn'] = dict(x=float(m.group(1)), z=float(m.group(2)), yaw=float(m.group(3)))
    m = re.search(r'onlineAtStart:\s*\[([^\]]*)\]', blk)
    sl['onlineAtStart'] = _str_list(m.group(1))
    m = re.search(r'\blinks:\s*\[([^\]]*)\]', blk)
    sl['links'] = _str_list(m.group(1))
    m = re.search(r'storm:\s*\{(.*?)\n  \}', blk, re.S)
    sb = m.group(1)
    sl['storm'] = dict(heading=_eval_num(re.search(r'heading:\s*([^,\n]+)', sb).group(1)),
                       lead=int(re.search(r'lead:\s*(\d+)', sb).group(1)))
    m = re.search(r'deadlines:\s*\{(.*?)\n  \}', blk, re.S)
    sl['deadlines'] = {k: int(v) for k, v in re.findall(r'\b([A-Za-z]\w*):\s*(\d+)', m.group(1))}
    d['SLICE'] = sl

    blk, _ = extract_js_block(text, 'LOADOUTS')
    loadouts = []
    for part in re.split(r'\n  \{', blk):
        if 'id:' not in part:
            continue
        mm = re.search(r"id:\s*'([^']+)'", part)
        if not mm:
            continue
        loadouts.append(dict(
            id=mm.group(1),
            key=int(re.search(r'key:\s*(\d+)', part).group(1)),
            name=re.findall(r"'([^']*)'", re.search(r'name:\s*\[([^\]]*)\]', part).group(1)),
            desc=re.findall(r"'([^']*)'", re.search(r'desc:\s*\[([^\]]*)\]', part).group(1)),
            site=_s(part, 'site') if re.search(r"\bsite:\s*'", part) else None,
            has_perks_add_motor=("perks.add('motor')" in part),
            apply_body=(re.search(r'apply:\s*\((?:perks)?\)\s*=>\s*([^,\n]+)', part).group(1).strip()
                        if re.search(r'apply:\s*\(', part) else None),
        ))
    d['LOADOUTS'] = loadouts

    blk, _ = extract_js_block(text, 'ICE_RUN')
    ice = {k: _f(blk, k) for k in ('limit', 'hold', 'radius', 'maxSpeed', 'fragile', 'hitThreshold', 'hitCooldown')}
    ice['stops'] = []
    for m in re.finditer(r"\{\s*id:\s*'(\w+)',\s*x:\s*(-?[\d.]+),\s*z:\s*(-?[\d.]+),\s*kind:\s*'(\w+)',\s*name:\s*\[\s*'([^']+)',\s*'([^']+)'", blk):
        ice['stops'].append(dict(id=m.group(1), x=float(m.group(2)), z=float(m.group(3)), kind=m.group(4), name=[m.group(5), m.group(6)]))
    m = re.search(r'onDeliver:\s*\{\s*addWater:\s*(\d+),\s*trust:\s*([+-]?\d+)', blk)
    ice['onDeliver'] = dict(addWater=int(m.group(1)), trust=int(m.group(2)))
    m = re.search(r'onFail:\s*\{\s*addWater:\s*(\d+),\s*trust:\s*([+-]?\d+)', blk)
    ice['onFail'] = dict(addWater=int(m.group(1)), trust=int(m.group(2)))
    d['ICE_RUN'] = ice

    blk, _ = extract_js_block(text, 'RESCUE')
    res = {}
    res['unit'] = _s(blk, 'unit')
    m = re.search(r'at:\s*\{\s*x:\s*(-?[\d.]+),\s*z:\s*(-?[\d.]+)', blk)
    res['at'] = dict(x=float(m.group(1)), z=float(m.group(2)))
    for k in ('pingCooldown', 'lockWindow', 'lockRange', 'radius', 'repairHold', 'repairSpeed'):
        res[k] = _f(blk, k)
    res['escort'] = []
    _B = chr(92)
    _Q = chr(39)
    _pat = ("{" + _B + "s*x:" + _B + "s*(-?[" + _B + "d.]+)," + _B + "s*z:" + _B + "s*(-?[" + _B + "d.]+)," + _B + "s*radius:" + _B + "s*(-?[" + _B + "d.]+)," + _B + "s*name:" + _B + "s*" + _B + "[" + _B + "s*" + _Q + "([^" + _Q + "]+)" + _Q + "," + _B + "s*" + _Q + "([^" + _Q + "]+)" + _Q + _B + "s*" + _B + "]" + _B + "s*}")
    for m in re.finditer(_pat, blk):
        res['escort'].append(dict(x=float(m.group(1)), z=float(m.group(2)), radius=float(m.group(3)), name=[m.group(4), m.group(5)]))
    m = re.search(r'onHome:\s*\{\s*trust:\s*([+-]?\d+)', blk)
    res['onHome'] = dict(trust=int(m.group(1)))
    m = re.search(r'onLost:\s*\{\s*trust:\s*([+-]?\d+)', blk)
    res['onLost'] = dict(trust=int(m.group(1)))
    d['RESCUE'] = res

    blk, _ = extract_js_block(text, 'PULSE')
    p = {}
    p['tick'] = _f(blk, 'tick')
    p['start'] = {k: _f(blk, k) for k in ('P', 'W', 'O', 'H')}
    p['residents'] = _f(blk, 'residents')
    m = re.search(r'weights:\s*\{\s*P:\s*([\d.]+),\s*W:\s*([\d.]+),\s*O:\s*([\d.]+),\s*H:\s*([\d.]+)', blk)
    p['weights'] = dict(P=float(m.group(1)), W=float(m.group(2)), O=float(m.group(3)), H=float(m.group(4)))
    for sub in ('power', 'water', 'oxygen', 'heat', 'gaugeBands', 'trustEvents'):
        m = re.search(re.escape(sub) + r':\s*\{([^}]*)\}', blk)
        vals = {}
        for k, v in re.findall(r'(\w+):\s*([+-]?\d+\.?\d*)', m.group(1)):
            vals[k] = float(v) if '.' in v else int(v)
        p[sub] = vals
    p['trustStart'] = _f(blk, 'trustStart')
    p['trustMax'] = _f(blk, 'trustMax')
    p['states'] = []
    for m in re.finditer(r"\{\s*id:\s*'(\w+)',\s*zh:\s*'([^']+)',\s*en:\s*'([^']+)',\s*tone:\s*'([^']+)',\s*rule:\s*'([^']+)',\s*hold:\s*(\d+)", blk):
        p['states'].append(dict(id=m.group(1), zh=m.group(2), en=m.group(3), tone=m.group(4), rule=m.group(5), hold=int(m.group(6))))
    d['PULSE'] = p

    blk, _ = extract_js_block(text, 'SPEAKERS')
    sp = {}
    for m in re.finditer(r"(\w+):\s*\[\s*'([^']*)',\s*'([^']*)'", blk):
        sp[m.group(1)] = [m.group(2), m.group(3)]
    d['SPEAKERS'] = sp

    blk, _ = extract_js_block(text, 'CANON_SCRIPTS')
    cs = []
    for m in re.finditer(r"\{\s*id:\s*'([^']+)',\s*when:\s*'(\w+)',\s*dur:\s*(\d+)", blk):
        cs.append(dict(id=m.group(1), when=m.group(2), dur=int(m.group(3))))
    d['CANON_SCRIPTS'] = cs

    blk, _ = extract_js_block(text, 'NUDGES')
    nd = []
    for m in re.finditer(r'''{\s*id:\s*'([^']+)',\s*when:\s*'(\w+)',\s*by:\s*'(\w+)',\s*zh:\s*'([^']*)',\s*en:\s*(?:'([^']*)'|"([^"]*)")''', blk):
        nd.append(dict(id=m.group(1), when=m.group(2), by=m.group(3), zh=m.group(4), en=m.group(5) if m.group(5) is not None else m.group(6)))
    d['NUDGES'] = nd

    blk, _ = extract_js_block(text, 'K1_PREVIEW')
    k1 = dict(id=_s(blk, 'id'), options=[])
    for m in re.finditer(r"\{\s*key:\s*'(\w+)',\s*zh:\s*'([^']+)',\s*en:\s*'([^']+)',\s*note:\s*'([^']+)'", blk):
        k1['options'].append(dict(key=m.group(1), zh=m.group(2), en=m.group(3), note=m.group(4)))
    d['K1_PREVIEW'] = k1

    blk, _ = extract_js_block(text, 'BEATS')
    beats = []
    for m in re.finditer(r"\{\s*id:\s*'([^']+)',\s*act:\s*(\d+),\s*at:\s*(\d+),\s*deadline:\s*(\d+|null),\s*exit:\s*'([^']+)'(?:,\s*auto:\s*(\d+))?", blk):
        beats.append(dict(id=m.group(1), act=int(m.group(2)), at=int(m.group(3)),
                          deadline=(None if m.group(4) == 'null' else int(m.group(4))),
                          exit=m.group(5), auto=(int(m.group(6)) if m.group(6) else None)))
    d['BEATS'] = beats

    blk, _ = extract_js_block(text, 'TELEMETRY')
    d['TELEMETRY'] = _str_list(blk)

    blk, _ = extract_js_block(text, 'SCORE')
    m = re.search(r'weights:\s*\{([^}]*)\}', blk)
    d['SCORE'] = dict(weights={k: float(v) for k, v in re.findall(r'(\w+):\s*([\d.]+)', m.group(1))},
                      grades=[(int(a), b) for a, b in re.findall(r"\[(\d+),\s*'(\w+)'\]", blk)])
    return d


# ───────────────────────────── repo source parse ─────────────────────────────
def parse_zones(root=ROOT):
    text = read('src/config.js', root)
    blk, _ = extract_js_block(text, 'ZONES')
    zones = {}
    for line in blk.splitlines():
        if 'pos:[' not in line:
            continue
        key = line.strip().split(':')[0]
        if not key.isidentifier():
            continue
        a = line.find('pos:[') + 5
        b = line.find(']', a)
        px, pz = [float(v) for v in line[a:b].split(',')]
        r = line.find('radius:') + 7
        j = r
        while j < len(line) and (line[j].isdigit() or line[j] == '.'):
            j += 1
        zones[key] = dict(name=line.split("name:'")[1].split("'")[0], pos=[px, pz],
                          radius=float(line[r:j]), teleport=('teleport:true' in line))
    return zones


def src_num(rel, pattern, root=ROOT):
    text = read(rel, root)
    m = re.search(pattern, text)
    if not m:
        raise KeyError('%s :: %s' % (rel, pattern))
    v = m.group(1)
    return float(v) if '.' in v else int(v)


def parse_storm_constants(root=ROOT):
    text = read('src/world/storm.js', root)
    blk, _ = extract_js_block(text, 'HOLD')
    hold = {k: int(v) for k, v in re.findall(r'(\w+):\s*(\d+)', blk)}
    c = dict(HOLD=hold)
    for name in ('LEAD_SPEED', 'TAIL_SPEED', 'SPAWN', 'SLAB_TAIL', 'BAND', 'FACE_AT_LAUNCH'):
        c[name] = src_num('src/world/storm.js', r'const\s+' + name + r'\s*=\s*([\d.]+)', root)
    return c


def parse_main_constants(root=ROOT):
    text = read('src/main.js', root)
    c = {}
    m = re.search(r'const\s+LINK_RADIUS\s*=\s*([\d.]+),\s*LINK_TIME\s*=\s*([\d.]+),\s*LINK_DRAIN\s*=\s*([\d.]+),\s*LINK_MIN\s*=\s*([\d.]+)', text)
    c.update(LINK_RADIUS=float(m.group(1)), LINK_TIME=float(m.group(2)), LINK_DRAIN=float(m.group(3)), LINK_MIN=float(m.group(4)))
    m = re.search(r'const FILM = \{(.*?)\n\};', text, re.S)
    c['FILM'] = {k: float(v) for k, v in re.findall(r'(\w+):\s*([\d.]+)', m.group(1))}
    m = re.search(r'const NAV = \{(.*?)\n\};', text, re.S)
    c['NAV'] = {k: float(v) for k, v in re.findall(r'(\w+):\s*([\d.]+)', m.group(1))}
    m = re.search(r'const GRID_COUNT = Object\.values\(ZONES\)\.filter\(z => z\.teleport\)\.length - (\d+)', text)
    c['GRID_COUNT_MINUS'] = int(m.group(1))
    return c


# ───────────────────────────── recomputations ────────────────────────────────
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def storm_model(c):
    """Derived storm legs for StormField.arm(lead) (1.4 constants + lead)."""
    LV, TS, SPAWN, SLAB, BAND = c['LEAD_SPEED'], c['TAIL_SPEED'], c['SPAWN'], c['SLAB_TAIL'], c['BAND']
    PEAK, AFTER = c['HOLD']['peak'], c['HOLD']['aftermath']
    front_len = (SPAWN * 0.5 + SPAWN) / LV
    trail_clear = -SPAWN - SLAB + 6 * PEAK
    clear_len = (SPAWN - trail_clear) / TS
    return dict(front_len=front_len, peak_len=PEAK, clear_len=clear_len, aftermath_len=AFTER,
                total=front_len + PEAK + clear_len + AFTER, trail_clear=trail_clear, band=BAND, spawn=SPAWN)


def along(x, z, heading):
    return x * math.cos(heading) + z * math.sin(heading)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def coverage(t, s, m, T_FRONT, T_PEAK, T_CLEAR, T_CALM, c):
    SPAWN, BAND, LV, TS = c['SPAWN'], c['BAND'], c['LEAD_SPEED'], c['TAIL_SPEED']
    AFTER = c['HOLD']['aftermath']
    if t < T_FRONT:
        return 0.0
    if t < T_PEAK:
        edge = -SPAWN + LV * (t - T_FRONT)
        trail = -SPAWN - c['SLAB_TAIL']
    elif t < T_CLEAR:
        edge = -SPAWN + LV * (T_PEAK - T_FRONT) + LV * (t - T_PEAK)
        trail = min(-SPAWN - 40, -SPAWN - c['SLAB_TAIL'] + 6 * (t - T_PEAK))
    elif t < T_CALM - AFTER:
        edge = SPAWN + 240
        trail = m['trail_clear'] + TS * (t - T_CLEAR)
    else:
        edge = SPAWN + 240
        trail = SPAWN + 240
    lead = 1 - smoothstep(edge - BAND * 0.4, edge + BAND, s)
    tail = smoothstep(trail - BAND, trail + BAND * 0.4, s)
    return max(0.0, min(1.0, lead * tail))


def state_of(p, w, o, h):
    pulse = 0.35 * p + 0.25 * w + 0.20 * o + 0.20 * h
    mn = min(p, w, o, h)
    if mn < 15 or pulse < 35:
        return 'CRITICAL'
    if pulse >= 70 and mn >= 50:
        return 'THRIVING'
    if pulse >= 55 and mn >= 35:
        return 'STEADY'
    return 'STRAINED'


def simulate_pulse(pulse_cfg, storm_c, T_ARM=375.0, lead=90.0, heading=-math.pi / 4, dt=0.25,
                   t_end=670.0, along_hab=None, along_sci=None):
    """Independent re-implementation of the m1 verify_slice.py SlicePulse golden run."""
    T_DRIVE = 60.0
    m = storm_model(storm_c)
    T_FRONT = T_ARM + lead
    T_PEAK = T_FRONT + m['front_len']
    T_CLEAR = T_PEAK + m['peak_len']
    T_AFTER = T_CLEAR + m['clear_len']
    T_CALM = T_AFTER + m['aftermath_len']
    p = pulse_cfg['start']['P']
    wtr = pulse_cfg['start']['W']
    o = pulse_cfg['start']['O']
    h = pulse_cfg['start']['H']
    fh = fs = 0.0
    sci = hab = False
    acc = 0.0
    n = 0
    pmin = 100.0
    rows = []
    T = T_DRIVE
    while T <= t_end:
        ch = coverage(T, along_hab, m, T_FRONT, T_PEAK, T_CLEAR, T_CALM, storm_c)
        cs = coverage(T, along_sci, m, T_FRONT, T_PEAK, T_CLEAR, T_CALM, storm_c)
        if ch > 0:
            fh = min(1.0, fh + ch * dt * 0.016)
        if cs > 0:
            fs = min(1.0, fs + cs * dt * 0.016)
        if abs(T - 120) < dt / 2:
            sci = True
        if abs(T - 170) < dt / 2:
            hab = True
        if abs(T - T_ARM) < dt / 2:
            wtr = min(100.0, wtr + 30)
        if 565.0 <= T < 567.8:
            fh = max(0.0, fh - 0.30 * dt)
        if 620.0 <= T < 622.8:
            fs = max(0.0, fs - 0.30 * dt)
        if hab:
            cap = 100 * (1 - 0.85 * fh)
            p = max(0.0, min(100.0, p + max(-2.0, min(1.8, cap - p)) * dt))
        else:
            p = max(0.0, p - 0.13 * dt)
        pump = (1 - 0.85 * fs) if (hab and sci and p >= 30) else 0.0
        wtr = max(0.0, min(100.0, wtr + (-0.05 + 0.035 * pump) * dt))
        o = min(100.0, o + 0.06 * dt) if (hab and p >= 25) else max(0.0, o - 0.08 * dt)
        if hab and p >= 30:
            h = max(0.0, min(100.0, h + 0.10 * dt))
        else:
            h = max(0.0, h - 0.06 * dt)
        pulse = 0.35 * p + 0.25 * wtr + 0.20 * o + 0.20 * h
        acc += pulse * dt
        n += 1
        pmin = min(pmin, pulse)
        if abs(T % 30) < dt / 2:
            rows.append(dict(t=int(T), P=round(p, 1), W=round(wtr, 1), O=round(o, 1), H=round(h, 1),
                             pulse=round(pulse, 1), state=state_of(p, wtr, o, h),
                             filmH=round(fh, 2), filmS=round(fs, 2)))
        T += dt
    return dict(rows=rows, pulseAvg=round(acc / (n * dt), 1), pulseMin=round(pmin, 1), n=n,
                T_FRONT=T_FRONT, T_PEAK=T_PEAK, T_CLEAR=T_CLEAR, T_AFTER=T_AFTER, T_CALM=T_CALM,
                front_len=m['front_len'], clear_len=m['clear_len'])


def score(R, C, D, trust, pa):
    return round(100 * (0.30 * pa / 100 + 0.20 * R + 0.15 * C + 0.15 * D + 0.20 * trust / 100), 1)


def grade_of(s):
    return 'S' if s >= 92 else 'A' if s >= 78 else 'B' if s >= 62 else 'C'


def parse_verify_output(text):
    """Parse verify_output.txt tables into structured rows."""
    out = {'distances': {}, 'rows': [], 'phases': {}, 'dust': {}, 'meta': {}}
    for line in text.splitlines():
        m = re.match(r'^(\w+)\s+->\s+(\w+)\s+([\d.]+)$', line.strip())
        if m:
            out['distances'][m.group(1) + '->' + m.group(2)] = float(m.group(3))
        m = re.match(r'^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\w+)\s+([\d.]+)\s+([\d.]+)$', line)
        if m:
            out['rows'].append(dict(t=int(m.group(1)), P=float(m.group(2)), W=float(m.group(3)), O=float(m.group(4)),
                                    H=float(m.group(5)), pulse=float(m.group(6)), state=m.group(7),
                                    filmH=float(m.group(8)), filmS=float(m.group(9))))
        m = re.search(r'pulseAvg=([\d.]+) pulseMin=([\d.]+)', line)
        if m:
            out['meta']['pulseAvg'] = float(m.group(1))
            out['meta']['pulseMin'] = float(m.group(2))
        m = re.search(r'trust full path = (\d+)', line)
        if m:
            out['meta']['trust_full'] = int(m.group(1))
        m = re.match(r'^(design pace|rescue lost|delivery failed|both, no clean-up)\s+([\d.]+)$', line.strip())
        if m:
            out['meta']['score_' + m.group(1)] = float(m.group(2))
        m = re.search(r'front->peak\s+([\d.]+)\s+peak\s+(\d+)\s+clearing\s+([\d.]+)\s+aftermath\s+(\d+)', line)
        if m:
            out['phases'] = dict(front_len=float(m.group(1)), peak_len=int(m.group(2)),
                                 clear_len=float(m.group(3)), aftermath_len=int(m.group(4)))
        if 'dust +' in line and 'clear +' in line and 's=' in line:
            parts = line.split()
            out['dust'][parts[0]] = dict(s=float(line.split('s=')[1].split()[0]),
                                         dust=float(line.split('dust +')[1].split('s @')[0]),
                                         clear=float(line.split('clear +')[1].split('s @')[0]))
    return out


def mmss(sec):
    sec = int(round(sec))
    return '%d:%02d' % (sec // 60, sec % 60)


def run_py(rel_script, cwd=None, root=ROOT, args=None):
    cmd = [sys.executable, str((root / rel_script).resolve())] + (args or [])
    p = subprocess.run(cmd, cwd=str(cwd or (root / rel_script).resolve().parent),
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout, p.stderr
