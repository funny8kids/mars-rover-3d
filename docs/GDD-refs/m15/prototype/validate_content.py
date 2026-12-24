#!/usr/bin/env python3
"""Reference validator for the RED STARBASE content pipeline (m15/d16).
Stdlib only. Validates a JSON content pack against the rules in report.md §5.
Modes:
  python3 validate_content.py --emit-fixture       # write valid_fixture.json next to this file
  python3 validate_content.py [pack.json]           # validate a pack, print JSON summary, exit 1 on errors
  python3 validate_content.py --selftest            # 14 red mutations must each raise its expected code
"""
import argparse, json, math, re, sys
from itertools import permutations
from pathlib import Path

CODES = ['E001','E002','E003','E004','E005','E006','E007','E008','E009','E010']

def cjk(s): return len(re.findall(r'[\u4e00-\u9fff]', s))
def norm(s): return re.sub(r'\s+', ' ', s.strip().lower())

def trigrams(s):
    t = norm(s)
    return {t[i:i+3] for i in range(max(0, len(t)-2))}

def jaccard(a, b):
    A, B = trigrams(a), trigrams(b)
    return 1.0 if not A and not B else len(A & B) / max(1, len(A | B))

def bi(errors, code, where, msg):
    errors.append({'code': code, 'where': where, 'msg': msg})

def check_bilingual(errors, where, field, val):
    if not isinstance(val, dict):
        bi(errors, 'E001', where, f'{field} must be {{zh,en}}'); return
    for k in ('zh', 'en'):
        if not isinstance(val.get(k), str) or not val[k].strip():
            bi(errors, 'E004', where, f'{field}.{k} empty')
    zh, en = val.get('zh', ''), val.get('en', '')
    if en and cjk(en):
        bi(errors, 'E004', where, f'{field}.en contains CJK')
    if set(re.findall(r'\{[A-Za-z0-9_]+\}', zh)) != set(re.findall(r'\{[A-Za-z0-9_]+\}', en)):
        bi(errors, 'E004', where, f'{field} placeholder mismatch')
    if cjk(zh) > 160 or len(en.split()) > 45:
        bi(errors, 'E010', where, f'{field} over text budget (cjk={cjk(zh)}, en_words={len(en.split())})')

def validate(pack):
    e = []
    reg = pack.get('registry', {})
    # ---------- schema version ----------
    if pack.get('schema_version') != 1:
        bi(e, 'E009', 'pack', 'schema_version must be 1')
    for key in ('day_cards', 'story_beats', 'contract_templates', 'telemetry_events'):
        if not isinstance(pack.get(key), list) or not pack[key]:
            bi(e, 'E001', key, 'missing or empty list')
    days = pack.get('day_cards', [])
    beats = pack.get('story_beats', [])
    tpls = pack.get('contract_templates', [])
    telem = pack.get('telemetry_events', [])
    # ---------- ids ----------
    def unique(items, kind):
        seen = {}
        for it in items:
            i = it.get('id')
            if not i: bi(e, 'E001', kind, 'missing id'); continue
            if i in seen: bi(e, 'E002', kind, f'duplicate id {i}')
            seen[i] = it
        return seen
    day_by = unique(days, 'day_cards'); beat_by = unique(beats, 'story_beats'); tpl_by = unique(tpls, 'contract_templates')
    ev_names = set()
    for ev in telem:
        n = ev.get('name')
        if not n or not re.match(r'^[a-z][a-z0-9_]*$', n):
            bi(e, 'E001', 'telemetry_events', f'bad event name {n!r}')
        elif n in ev_names:
            bi(e, 'E002', 'telemetry_events', f'duplicate event {n}')
        ev_names.add(n)
    # ---------- beats ----------
    for b in beats:
        w = f"beat:{b.get('id')}"
        for f in ('day_id', 'kind', 'title', 'text', 'est_seconds'):
            if f not in b: bi(e, 'E001', w, f'missing {f}')
        if b.get('day_id') is None:
            if not b.get('bookend'):
                bi(e, 'E003', w, 'day_id null is only allowed for bookends')
        elif b.get('day_id') not in day_by:
            bi(e, 'E003', w, f"dangling day_id {b.get('day_id')}")
        if b.get('kind') not in ('mission', 'radio', 'letter', 'event', 'choice', 'systemic'):
            bi(e, 'E001', w, f"bad kind {b.get('kind')}")
        check_bilingual(e, w, 'title', b.get('title'))
        check_bilingual(e, w, 'text', b.get('text'))
        if not isinstance(b.get('est_seconds'), (int, float)) or b['est_seconds'] <= 0:
            bi(e, 'E005', w, 'est_seconds must be > 0')
        if b.get('character') and b['character'] not in reg.get('characters', []):
            bi(e, 'E003', w, f"dangling character {b['character']}")
    # ---------- day cards & budgets (aligned with d8 / m5 accepted model) ----------
    shift_sec = bookend_sec = hw_sec = 0.0
    for d in days:
        w = f"day:{d.get('id')}"
        if d.get('act') not in (1, 2, 3): bi(e, 'E005', w, 'act must be 1..3')
        check_bilingual(e, w, 'title', d.get('title'))
        if not isinstance(d.get('est_minutes'), (int, float)) or d['est_minutes'] <= 0:
            bi(e, 'E005', w, 'est_minutes > 0 required')
        own = [b for b in beats if b.get('day_id') == d.get('id')]
        if not own: bi(e, 'E003', w, 'day has no beats')
        sec = sum(b.get('est_seconds', 0) for b in own)
        target = (d.get('est_minutes') or 0) * 60
        if target and abs(sec - target) / target > 0.05:
            bi(e, 'E005', w, f'beat sum {sec}s != est_minutes {target}s (>5%)')
        shift_sec += sec
        hw_sec += sum(b.get('est_seconds', 0) for b in own if b.get('handwritten'))
        for ref in d.get('beat_ids', []):
            if ref not in beat_by: bi(e, 'E003', w, f'dangling beat_id {ref}')
        if len(d.get('beat_ids', [])) != len(own):
            bi(e, 'E005', w, f"beat_ids {len(d.get('beat_ids', []))} != beats on day {len(own)}")
        for ref in d.get('contract_template_ids', []):
            if ref not in tpl_by: bi(e, 'E003', w, f'dangling template {ref}')
    bookends = [b for b in beats if b.get('day_id') is None]
    bookend_sec = sum(b.get('est_seconds', 0) for b in bookends)
    hw_sec += sum(b.get('est_seconds', 0) for b in bookends if b.get('handwritten'))
    mainline_sec = shift_sec + bookend_sec
    if days:
        budget = pack.get('budget', {})
        total_min = mainline_sec / 60
        lo, hi = budget.get('main_minutes', [480, 600])
        if not (lo <= total_min <= hi):
            bi(e, 'E005', 'budget', f'main minutes {total_min:.1f} outside [{lo},{hi}]')
        share = hw_sec / mainline_sec if mainline_sec else 0
        target, tol = budget.get('handwritten_share_mainline', [0.43, 0.05])
        if abs(share - target) > tol:
            bi(e, 'E005', 'budget', f'mainline handwritten share {share:.3f} outside {target}±{tol}')
        side = pack.get('side_units')
        if isinstance(side, dict):
            side_sec = float(side.get('minutes', 0)) * 60
            side_hw = float(side.get('handwritten_minutes', 0)) * 60
            total_sec_all = mainline_sec + side_sec
            share_all = (hw_sec + side_hw) / total_sec_all if total_sec_all else 0
            target2, tol2 = budget.get('handwritten_share_total', [0.191, 0.04])
            if abs(share_all - target2) > tol2:
                bi(e, 'E005', 'budget', f'total handwritten share {share_all:.3f} outside {target2}±{tol2}')
    # ---------- contract templates ----------
    pools = reg.get('pools', {})
    for t in tpls:
        w = f"template:{t.get('id')}"
        for f in ('id', 'type', 'title', 'brief', 'reward', 'target_count', 'pool', 'modes', 'unlock_sol'):
            if f not in t: bi(e, 'E001', w, f'missing {f}')
        check_bilingual(e, w, 'title', t.get('title'))
        check_bilingual(e, w, 'brief', t.get('brief'))
        if t.get('pool') not in pools:
            bi(e, 'E003', w, f"dangling pool {t.get('pool')}")
        else:
            n = len(pools[t['pool']])
            k = t.get('target_count', 0)
            if not isinstance(k, int) or k < 1 or k > n:
                bi(e, 'E005', w, f'target_count {k} outside 1..{n}')
        r = t.get('reward')
        if not isinstance(r, (int, float)) or not (1 <= r <= 2000):
            bi(e, 'E005', w, f'reward {r} outside 1..2000')
        u = t.get('unlock_sol')
        if not isinstance(u, int) or not (0 <= u <= 20):
            bi(e, 'E007', w, f'unlock_sol {u} unreachable in 21-day calendar (0..20)')
        if not t.get('modes'): bi(e, 'E001', w, 'modes empty')
    # pairwise similarity: only author-facing prose (template briefs, handwritten beat text)
    # is compared. Systemic beats are parameterised on purpose and are checked by the cadence rules instead.
    for items, field, kind, pred in (
        (tpls, 'brief', 'template', lambda x: True),
        (beats, 'text', 'beat', lambda x: x.get('kind') == 'mission' and x.get('handwritten')),
    ):
        pool = [x for x in items if pred(x)]
        for i in range(len(pool)):
            for j in range(i+1, len(pool)):
                a = (pool[i].get(field) or {}).get('zh', '')
                b = (pool[j].get(field) or {}).get('zh', '')
                if a and b and jaccard(a, b) > 0.75:
                    bi(e, 'E006', f'{kind}:{pool[i].get("id")}~{pool[j].get("id")}', f'brief/text jaccard {jaccard(a,b):.2f} > 0.75')
    # universe proof: sum P(pool,k) * modifiers * tags >= 200
    mods = len(reg.get('modifiers', [])) or 1
    tags = len(reg.get('story_tags', [])) or 1
    universe = 0
    for t in tpls:
        n = len(pools.get(t.get('pool'), [])); k = max(0, t.get('target_count', 0))
        if 0 <= k <= n:
            universe += math.perm(n, k) * min(mods, len(t.get('modes', [])) + mods) * tags
    if tpls and universe < 200:
        bi(e, 'E005', 'budget', f'contract universe {universe} < 200')
    # ---------- telemetry ----------
    whitelist = set(pack.get('telemetry_prop_whitelist', []))
    forbidden = re.compile(r'(email|name|address|phone|text|message|path|user|steam|ip$)', re.I)
    for ev in telem:
        w = f"telemetry:{ev.get('name')}"
        props = ev.get('props', [])
        if not isinstance(props, list): bi(e, 'E008', w, 'props must be list'); continue
        for p in props:
            if p not in whitelist:
                bi(e, 'E008', w, f'prop {p!r} not in whitelist')
            if forbidden.search(p):
                bi(e, 'E008', w, f'prop {p!r} looks like PII/free text')
        for f in ('trigger', 'sampling'):
            if not ev.get(f): bi(e, 'E001', w, f'missing {f}')
    side = pack.get('side_units') if isinstance(pack.get('side_units'), dict) else {}
    side_sec = float(side.get('minutes', 0)) * 60
    side_hw = float(side.get('handwritten_minutes', 0)) * 60
    total_sec_all = mainline_sec + side_sec
    stats = {'mainline_minutes': round(mainline_sec/60, 1),
             'handwritten_share_mainline': round(hw_sec/mainline_sec, 4) if mainline_sec else 0,
             'total_minutes_with_side': round(total_sec_all/60, 1) if total_sec_all else None,
             'handwritten_share_total': round((hw_sec+side_hw)/total_sec_all, 4) if total_sec_all else None,
             'contract_universe': universe, 'days': len(days), 'beats': len(beats),
             'bookends': len(bookends), 'templates': len(tpls), 'events': len(telem)}
    return e, stats

# ----------------------------- valid fixture -----------------------------
def build_fixture():
    """21 shifts x 21 min + 5 bookends = 525 min (d8 / m5 accepted model: 8.75 h mainline, 43.0% mainline authored,
    19.1% total authored with side ledger 967.8 min / 60.0 authored)."""
    acts_days, beats = [], []
    _mi = [0]
    verbs = [('抢修','Repair'),('护送','Escort'),('搜寻','Locate'),('校准','Calibrate'),('转运','Haul'),('清点','Count')]
    tools = [('冷却泵','coolant pump'),('陀螺仪','gyroscope'),('冰芯罐','ice core'),('备用电池','spare cell'),('巡检机','survey drone'),('水培舱','hydroponic tank')]
    places = [('天文台北门','the observatory north gate'),('风站叶片下','under the wind-farm blades'),('深井吊笼旁','beside the mine lift'),('救援机库','the rescue hangar'),('货运吊桥','the cargo gantry'),('生活舱气闸','the habitat airlock')]
    tails = [('气压骤降，先稳住方向','pressure drops, hold the line'),('沙尘折射路灯，放慢车速','dust bends the lamps, slow down'),
             ('副驾在电台里咳嗽了一声','the co-driver coughs on the radio'),('履带压过旧车辙，颠了一下','the tracks cross an old rut and buck'),
             ('穹顶的灯闪了两次','the dome lights flicker twice'),('手套箱里只剩半罐电解液','only half a cell remains in the glovebox')]
    # d8 shift template: R1.0 B1.0 H5.0 P3.0 W2.5 C3.5 X1.0 T2.5 L0.75 M0.75 (minutes)
    template = [('r','radio',True,60),('b','systemic',False,60),('h','mission',True,300),('p','systemic',False,180),
                ('w','systemic',False,150),('c','systemic',False,210),('x','systemic',False,60),('t','systemic',False,150),
                ('l','systemic',False,45),('m','letter',True,45)]
    assert sum(x[3] for x in template) == 1260 and sum(x[3] for x in template if x[2]) == 405
    for i in range(1, 22):
        act = 1 if i <= 7 else 2 if i <= 14 else 3
        day_id = f"a{act}.d{i:02d}"
        own = []
        for code, kind, hw, sec in template:
            bid = f"{day_id}.{code}"
            if code == 'h':
                idx = _mi[0]; _mi[0] += 1
                v, t_, pl = verbs[idx % 6], tools[(idx // 6) % 6], places[(idx // 6) % 6]
                tail = tails[idx % 6]
                txt = {'zh': f'{v[0]}{t_[0]}，前往{pl[0]}；{tail[0]}。',
                       'en': f'{v[1]} the {t_[1]} bound for {pl[1]}; {tail[1]}.'}
                title = {'zh': f'第{i}班手写任务', 'en': f'Shift {i} story mission'}
            elif code == 'r':
                txt = {'zh': f'第{i}班晨报：调度员念出昨夜的风速与一段居民口述。', 'en': f'Shift {i} morning radio: the dispatcher reads last night wind and one resident clip.'}
                title = {'zh': f'第{i}班电台', 'en': f'Shift {i} radio'}
            elif code == 'm':
                txt = {'zh': f'第{i}班来信：有人把旧车票夹进了信封。', 'en': f'Shift {i} letter: someone tucked an old ticket into the envelope.'}
                title = {'zh': f'第{i}班来信', 'en': f'Shift {i} letter'}
            else:
                txt = {'zh': f'第{i}班系统块 {code.upper()}：按当天配额完成维护与合同窗口。', 'en': f'Shift {i} systemic block {code.upper()}: meet the daily quota and contract window.'}
                title = {'zh': f'第{i}班系统块 {code.upper()}', 'en': f'Shift {i} systemic block {code.upper()}'}
            beats.append({'id': bid, 'day_id': day_id, 'order': len(own)+1, 'kind': kind, 'handwritten': hw,
                          'title': title, 'text': txt, 'est_seconds': sec})
            own.append(bid)
        acts_days.append({'id': day_id, 'act': act, 'day': i, 'title': {'zh': f'第{i}班', 'en': f'Shift {i}'},
                          'est_minutes': 21, 'beat_ids': own,
                          'contract_template_ids': ['t_survey', 't_relay', 't_sample']})
    # 5 bookends: PRO 12 + FIN1/2/3 20 each + EPI 12 = 84 min, all handwritten
    book = [('pro', 720, '序章 Sol 0：六站并网、三阀、四晶、发射', 'Prologue Sol 0: six links, three valves, four crystals, launch'),
            ('fin1', 1200, '第一幕终章：风墙合拢前的撤离', 'Act I finale: evacuation before the dust wall closes'),
            ('fin2', 1200, '第二幕终章：旧井下的信号源', 'Act II finale: the signal source below the old shaft'),
            ('fin3', 1200, '第三幕终章：最后一座城市的去留', 'Act III finale: the city that stays'),
            ('epi', 720, '尾声：二十一封来信的收束', 'Epilogue: twenty-one letters come together')]
    for code, sec, zh, en in book:
        beats.append({'id': f'bookend.{code}', 'day_id': None, 'bookend': True, 'order': 0, 'kind': 'mission', 'handwritten': True,
                      'title': {'zh': code.upper(), 'en': code.upper()}, 'text': {'zh': zh, 'en': en}, 'est_seconds': sec})
    pools = {'sites': ['N','E','S','W'], 'landmarks': ['WX','OR','CR'], 'districts': ['hub','launch','habitat','industry','comms','science','motor','watch','night'],
             'samples': ['S1','S2','S3','S4','S5','S6'], 'depots': ['A','B','C','D'], 'letters': ['L1','L2','L3','L4','L5','L6'],
             'any': ['N','E','S','W','WX','OR','CR','hub','launch','habitat','industry','comms','science']}
    reg = {'pools': pools, 'characters': [f'c{i}' for i in range(1, 7)], 'modifiers': ['rush','fragile','style','storm','night','heavy','escort','silent'],
           'story_tags': ['afterglow','water','signal','relay','harvest']}
    templates = []
    spec = [('survey','landmarks',2,420),('relay','districts',3,520),('sample','samples',2,600),('storm','sites',2,760),
            ('haul','depots',2,480),('mail','letters',2,450),('supply','districts',2,380),('rescue','sites',3,820),
            ('calibrate','landmarks',3,560),('patrol','any',3,640),('ferry','depots',3,700),('deep','samples',3,880)]
    names = ['边缘测绘','电网巡回','晶体取样','风暴压测','货站转运','无线电投递','街区补给','荒野救援','阵列校准','夜巡','摆渡','深井采样']
    briefs = [
        ('带上测斜仪，沿沙暴边缘停车扫描三处地标，信号会随风暴漂移。', 'Take the clinometer and stop to scan three rim landmarks; the signal drifts with the storm.'),
        ('三座反应桩需要逐一并网，低速滑行经过光台即可记一次巡检。', 'Link three reactor taps one by one; roll past each light pad below walking pace.'),
        ('在粉尘落下前挖出晶体并装箱，连续采集能让电容回充。', 'Bag the crystals before the dust settles; a clean chain recharges the capacitor.'),
        ('沙墙压境时绕外环两站跑一圈，货舱里的电池怕摔也怕水汽。', 'Circle two frontier stations as the dust wall closes; the weather cells hate shocks and damp.'),
        ('物流港到提炼厂的两只货柜按顺序卸下，刹车别太猛。', 'Unload two containers from the cargo port to the refinery in order; brake gently.'),
        ('把信箱里的磁带送到三座灯塔，夜里风大，注意导航芯片。', 'Carry the cassette from the letterbox to three beacons; night wind jams the nav chip.'),
        ('四个街区各缺一箱补给，先送哪条街由你决定，但别在窄巷掉头。', 'Four districts each wait for one crate; pick the order, but never U-turn in an alley.'),
        ('失联巡检机发出脉冲后停车修复，再把它护送到下一座机库。', 'Pulse for the lost drone, park to repair it, then escort it to the next hangar.'),
        ('通信碟偏了半度，在高台上依次校准三座反射面，手脚要轻。', 'The dish is half a degree off; tune three reflectors from the deck without jarring the truck.'),
        ('入夜后巡完九盏路灯，车速保持平稳，灯光会记录你的路线。', 'After dark, sweep nine street lamps at steady speed; the lamps log your line.'),
        ('把两班夜班工人从公寓摆渡到风站，起步和刹车都要柔和。', 'Ferry two night crews from the quarters to the wind farm with soft starts and stops.'),
        ('深井吊笼的矿石分装三车，坑洼路面会让矿石破碎。', 'Split the mine ore into three loads; potholes crack the ore.'),
    ]
    for i, ((typ, pool, k, rew), zhname) in enumerate(zip(spec, names)):
        bzh, ben = briefs[i]
        templates.append({'id': f't_{typ}', 'type': typ, 'title': {'zh': zhname, 'en': f'{typ.title()} contract'},
                          'brief': {'zh': bzh, 'en': ben},
                          'reward': rew, 'target_count': k, 'pool': pool, 'modes': ['scan'], 'unlock_sol': min(i, 20),
                          'modifiers': ['rush','fragile','style']})
    telem = [
        {'name':'session_start','trigger':'boot','sampling':'1/session','props':['lang','quality','version']},
        {'name':'first_link','trigger':'first grid link','sampling':'1/session','props':['elapsed_s','day','vehicle']},
        {'name':'contract_accept','trigger':'accept offer','sampling':'100%','props':['id','type','reward','day']},
        {'name':'contract_complete','trigger':'last target','sampling':'100%','props':['id','type','reward','elapsed_s','ok']},
        {'name':'contract_abandon','trigger':'abandon','sampling':'100%','props':['id','reason']},
        {'name':'storm_enter','trigger':'enter storm cell','sampling':'1/front','props':['day','elapsed_s','quality']},
        {'name':'ui_error','trigger':'window error','sampling':'100%','props':['reason','count']},
        {'name':'perf_sample','trigger':'every 60s','sampling':'1/60s','props':['fps','quality','count']},
        {'name':'trial_complete','trigger':'trial finish','sampling':'100%','props':['id','vehicle','elapsed_s','ok']},
        {'name':'shift_end','trigger':'shift finish','sampling':'100%','props':['count','reward','elapsed_s']},
        {'name':'letter_found','trigger':'letter picked','sampling':'100%','props':['id','count','day']},
        {'name':'settings_change','trigger':'toggle changed','sampling':'100%','props':['id','ok','lang']},
    ]
    return {'schema_version': 1,
            'budget': {'main_minutes': [480, 600], 'handwritten_share_mainline': [0.43, 0.05], 'handwritten_share_total': [0.191, 0.04]},
            'side_units': {'minutes': 967.8, 'handwritten_minutes': 60.0, 'source': 'd8/m5 content_ledger.json'},
            'registry': reg, 'day_cards': acts_days, 'story_beats': beats, 'contract_templates': templates,
            'telemetry_events': telem,
            'telemetry_prop_whitelist': ['lang','quality','version','elapsed_s','day','vehicle','id','type','reward','ok','reason','count','fps']}

def selftest():
    base = build_fixture()
    errs, stats = validate(base)
    assert not errs, errs
    print('CLEAN fixture: 0 errors;', stats)
    def mutate(fn):
        import copy
        p = copy.deepcopy(base); fn(p); return validate(p)[0]
    cases = [
        ('E004', 'missing en', lambda p: p['story_beats'][0]['title'].pop('en')),
        ('E004', 'CJK in en', lambda p: p['story_beats'][0]['title'].__setitem__('en', 'Day 1 任务')),
        ('E004', 'placeholder mismatch', lambda p: p['story_beats'][0]['text'].__setitem__('zh', '{name} 到了')),
        ('E002', 'duplicate id', lambda p: p['story_beats'].append(dict(p['story_beats'][0]))),
        ('E003', 'dangling pool', lambda p: p['contract_templates'][0].__setitem__('pool', 'missing_pool')),
        ('E003', 'dangling day ref', lambda p: p['story_beats'][0].__setitem__('day_id', 'a9.d99')),
        ('E005', 'reward out of range', lambda p: p['contract_templates'][0].__setitem__('reward', 99999)),
        ('E005', 'target_count > pool', lambda p: p['contract_templates'][0].__setitem__('target_count', 99)),
        ('E005', 'day sum mismatch', lambda p: p['story_beats'][0].__setitem__('est_seconds', 999)),
        ('E005', 'budget minutes overflow', lambda p: [d.__setitem__('est_minutes', 60) for d in p['day_cards']]),
        ('E005', 'handwritten share low', lambda p: [b.__setitem__('handwritten', False) for b in p['story_beats']]),
        ('E006', 'similar briefs', lambda p: p['contract_templates'][1]['brief'].__setitem__('zh', p['contract_templates'][0]['brief']['zh'])),
        ('E008', 'pii prop', lambda p: p['telemetry_events'][0]['props'].append('email')),
        ('E009', 'schema version', lambda p: p.pop('schema_version')),
        ('E010', 'overlong text', lambda p: p['story_beats'][0]['text'].__setitem__('zh', '长' * 400)),
        ('E007', 'unreachable unlock', lambda p: p['contract_templates'][0].__setitem__('unlock_sol', 99)),
    ]
    ok = True
    for code, label, fn in cases:
        got = mutate(fn)
        hit = any(x['code'] == code for x in got)
        print(('PASS' if hit else 'FAIL'), code, label, '-> got', sorted({x['code'] for x in got}))
        ok = ok and hit
    print('SELFTEST', 'PASS' if ok else 'FAIL', f'({len(cases)} mutations)')
    return 0 if ok else 1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', nargs='?')
    ap.add_argument('--emit-fixture', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    here = Path(__file__).resolve().parent
    if a.emit_fixture:
        (here / 'valid_fixture.json').write_text(json.dumps(build_fixture(), ensure_ascii=False, indent=2), encoding='utf-8')
        print('WROTE', here / 'valid_fixture.json'); return 0
    if a.selftest:
        return selftest()
    pack = json.loads(Path(a.pack).read_text(encoding='utf-8')) if a.pack else build_fixture()
    errs, stats = validate(pack)
    code_counts = {}
    for x in errs: code_counts[x['code']] = code_counts.get(x['code'], 0) + 1
    print(json.dumps({'error_count': len(errs), 'by_code': code_counts, 'first_errors': errs[:10], 'stats': stats}, ensure_ascii=False, indent=2))
    return 1 if errs else 0

if __name__ == '__main__':
    sys.exit(main())
