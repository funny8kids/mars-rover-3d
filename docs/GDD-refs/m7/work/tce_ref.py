# -*- coding: utf-8 -*-
"""RED STARBASE GDD 06 - Task & Contract Engine (TCE) reference enumerator + simulator.
Pure stdlib. Mirrors the tables specified in GDD-06-task-contract-engine.md.
Outputs JSON metrics used in the report. Not imported by the game (read-only mapping)."""
import json, math, random
from collections import Counter, defaultdict

# ---------------------------------------------------------------- map anchors (read from repo)
POOLS = {
 'D': [  # ZONES / districtPoints (src/config.js ZONES padHeight)
   ('hub',0,0,'中央广场'), ('launch',-60,-60,'星舰发射台'), ('habitat',-60,60,'生活舱区'),
   ('industry',60,60,'工厂储罐区'), ('comms',60,-60,'通讯阵列'), ('science',0,60,'晶体科研区'),
   ('motor',0,-60,'车辆整备场')],
 'L': [('WX',-126,-126,'风暴观测阵列'),('OR',126,-126,'轨道观测台'),('CR',126,126,'货运吊装场')],
 'S': [('s0',86,60,'样本带 A'),('s1',-80,66,'样本带 B'),('s2',95,-30,'样本带 C'),('s3',-30,95,'样本带 D'),
       ('s4',35,-92,'样本带 E'),('s5',-90,-35,'样本带 F'),('s6',-46,-86,'覆沙带 G'),('s7',-100,14,'覆沙带 H'),('s8',44,92,'覆沙带 I')],
 'O': [('N',0,-175,'深空天文台'),('E',175,0,'风力发电站'),('S',0,175,'深井矿场'),('W',-175,0,'救援机库')],
 'P': [('depA',16,-34,'自动物流港'),('depB',34,10,'冰矿提炼厂'),('depC',14,34,'垂直农场'),('depD',-26,0,'中央公寓')],
 'M': [('L1',-37,57,'温室外的小路'),('L2',3,84,'科研区的尽头'),('L3',30,7,'观星丘的路口'),
       ('L4',68,-33,'通信碟旁的弯道'),('L5',-5,-34,'整备场外的直道'),('L6',-72,-34,'发射台的岔路')],
 'B': [('watch',-16,-17,'发射观礼台'),('leak',86,44,'储罐泄漏点'),('night',60,0,'夜空观赏丘'),('wreck',-60,0,'残骸场')],
 'R': [('c0',-33,-27,'环站短道'),('c1',-80,30,'暮色折返'),('c2',28,82,'极夜穿越'),
       ('circuit',0,-175,'赤峡环线'),('rescue',0,-175,'荒野救援线')],
 'U': [('pod1',154,-154,'巡检机坞 1'),('pod2',154,154,'巡检机坞 2'),('pod3',-154,154,'巡检机坞 3'),('pod4',-154,-154,'巡检机坞 4')],
}

VERBS = {
 'scan':   {'targets':['L','M','B','O','U'], 'mods':['N','STORM','NIGHT','BLIND','CHAIN','QUIET'], 'n':(2,3)},
 'dock':   {'targets':['D','O','P','B'],      'mods':['N','RUSH','QUIET','CHAIN','OFFLINE','NIGHT','PRECISE'], 'n':(2,3)},
 'collect':{'targets':['S'],                  'mods':['N','RUSH','CHAIN','STORM','NIGHT'], 'n':(2,2)},
 'storm':  {'targets':['O','L','P'],          'mods':['STORM','RUSH','INTACT','BLIND','NIGHT'], 'n':(2,2)},
 'haul':   {'targets':['P','O','B','D'],      'mods':['N','RUSH','FRAGILE','INTACT','STORM','NIGHT','BLIND'], 'n':(3,3)},
 'shift':  {'targets':['P'],                  'mods':['N','RUSH','FRAGILE','STYLE','NIGHT'], 'n':(3,3)},
 'escort': {'targets':['U','O'],              'mods':['N','RUSH','INTACT','STORM','NIGHT','BLIND'], 'n':(2,2)},
 'repair': {'targets':['B','D','O'],          'mods':['N','RUSH','QUIET','STORM','OFFLINE','NIGHT','PRECISE'], 'n':(2,2)},
 'drift':  {'targets':['R','D','P'],          'mods':['N','STYLE','RUSH','NIGHT'], 'n':(2,2)},
 'df':     {'targets':['M','L','U'],          'mods':['N','STORM','NIGHT','BLIND','CHAIN','QUIET'], 'n':(2,3)},
}
TONES = {
 'qiao': {'verbs':['collect','haul','shift','repair'], 'targets':['S','P','B','D']},
 'mo':   {'verbs':['scan','collect','df'],             'targets':['L','S','M','R']},
 'mira': {'verbs':['scan','df','drift'],               'targets':['L','M','R','O']},
 'lin':  {'verbs':['scan','df','dock','storm'],        'targets':['M','L','O','D']},
 'an':   {'verbs':['repair','dock','haul','escort'],   'targets':['B','D','P','U']},
 'ye':   {'verbs':['storm','haul','dock','scan'],      'targets':['O','B','L','D']},
 'depA': {'verbs':['haul','shift','dock'],             'targets':['P','D']},
 'depB': {'verbs':['haul','shift','repair'],           'targets':['P','D','S']},
 'depC': {'verbs':['haul','shift','collect'],          'targets':['P','D','S']},
 'depD': {'verbs':['shift','haul','escort'],           'targets':['P','D','B']},
 'city': {'verbs':['repair','dock','storm','haul','scan','escort'], 'targets':['D','B','O','U']},
}
ACT_VERBS = {1:['scan','dock','collect','haul','shift','repair'],
             2:['scan','dock','collect','haul','shift','repair','storm','escort','drift','df'],
             3:list(VERBS)}
ACT_MODS = {1:['N','RUSH','FRAGILE','STYLE','QUIET','CHAIN','NIGHT','OFFLINE','PRECISE'],
            2:['N','RUSH','FRAGILE','STYLE','QUIET','CHAIN','NIGHT','OFFLINE','PRECISE','STORM','INTACT','BLIND'],
            3:['N','RUSH','FRAGILE','STYLE','QUIET','CHAIN','NIGHT','OFFLINE','PRECISE','STORM','INTACT','BLIND']}
ACT_TONES = {1:['qiao','an','ye','depA','depC','city'],
             2:['qiao','an','ye','depA','depC','city','lin','mo','mira'],
             3:list(TONES)}

BASE = {'scan':(120,100),'dock':(160,120),'collect':(200,200),'storm':(380,190),
        'repair':(150,150),'drift':(200,120),'df':(180,120),'escort':(300,220),
        'shift':(120,220),'haul':(200,130)}
DIST_RATE = {'haul':0.10,'shift':0.10,'escort':0.10}   # + P/10
MOD_MULT = {'N':1.00,'RUSH':1.15,'FRAGILE':1.20,'STYLE':1.25,'STORM':1.35,'QUIET':1.10,
            'CHAIN':1.20,'NIGHT':1.10,'OFFLINE':1.25,'INTACT':1.20,'BLIND':1.30,'PRECISE':1.15}
ACT_MULT = {1:1.00,2:1.15,3:1.30}
VERB_WEIGHT = {'scan':1.0,'dock':1.0,'collect':1.0,'haul':0.85,'shift':0.65,'storm':0.8,
               'escort':0.75,'repair':0.85,'drift':0.6,'df':0.7}
TONE_WEIGHT = {'qiao':1.1,'mo':0.9,'mira':0.9,'lin':1.0,'an':1.0,'ye':1.05,
               'depA':0.9,'depB':0.8,'depC':0.8,'depD':0.75,'city':1.1}
VREF = 10.0          # m/s reference pace for generated time limits
DWELL = 1.4          # s per stop (matches deliveries.js hold 1.4)
BUF = 15.0           # s

def rule_id(r): return '%s.%s.%s.%s' % r

def enumerate_rules():
    out = {}
    for act in (1,2,3):
        for v in ACT_VERBS[act]:
            vd = VERBS[v]
            for t in vd['targets']:
                for m in vd['mods']:
                    if m not in ACT_MODS[act]: continue
                    if m == 'OFFLINE' and t != 'D': continue
                    if m == 'STYLE' and v not in ('shift','drift'): continue
                    for g in ACT_TONES[act]:
                        gd = TONES[g]
                        if v in gd['verbs'] and t in gd['targets']:
                            rid = rule_id((v,t,m,g))
                            if rid not in out: out[rid] = {'id':rid,'verb':v,'targetClass':t,'modifier':m,'tone':g,'actMin':act}
    return list(out.values())

def path_len(pts):
    return sum(math.dist(pts[i], pts[i+1]) for i in range(len(pts)-1))

def gen_limit(pts, n):
    # nominal approach 90 m + legs between targets; never tighter than authored (checked separately)
    P = 90.0 + path_len([(p[1],p[2]) for p in pts])
    return math.ceil(P / VREF + n * DWELL + BUF)

def gen_reward(verb, n, P, mods, act, jitter, streak=0):
    b, per = BASE[verb]
    r = b + per * n + DIST_RATE.get(verb, 0.0) * P
    mm = min(1.90, 1.0 + sum(MOD_MULT[m] - 1 for m in mods))
    r *= mm * ACT_MULT[act] * jitter
    r *= 1 + 0.04 * min(streak, 5)
    return int(round(r))

# ---------------------------------------------------------------- authored calibration checks
def authored_calibration():
    deliv = {
     '给温室的第一场雨':([-67,30],[[8,79],[50,85],[-54,64]],95),
     '夜班来信':([28,-82],[[53,-76],[-2,-44],[-64,-42],[-54,64]],108),
     '最后一枚陀螺仪':([-75,30],[[-64,-42],[53,-76],[86,44],[8,79],[-16,-17]],125),
     '深井矿石回收':([0,-175],[[0,175],[34,10],[16,-34]],112),
     '风暴转运':([0,-175],[[175,0],[0,175],[-175,0],[0,-175]],138),
    }
    rows=[]
    for name,(start,stops,limit) in deliv.items():
        pts=[tuple(start)]+[tuple(s) for s in stops]
        P=path_len(pts); n=len(stops)
        gen=math.ceil(P/VREF + n*DWELL + BUF)
        rows.append({'name':name,'P':round(P,1),'n':n,'authored':limit,
                     'implied_avg_ms':round(P/limit,2),'gen_limit':gen,'ratio_gen_authored':round(gen/limit,3),
                     'never_tighter':gen<=limit})
    return rows

# ---------------------------------------------------------------- board simulation
SOL=300; SOLS_PER_DAY=4; DAYS_PER_ACT=7; ACTS=3
TOTAL_SOLS=SOLS_PER_DAY*DAYS_PER_ACT*ACTS   # 84

def act_day(sol):  # sol 1..84
    idx=sol-1
    day=idx//SOLS_PER_DAY+1            # 1..21
    act=(day-1)//DAYS_PER_ACT+1        # 1..3
    day_in_act=(day-1)%DAYS_PER_ACT+1  # 1..7
    sol_in_day=idx%SOLS_PER_DAY+1      # 1..4
    return act, day, day_in_act, sol_in_day

def story_anchor_slots():
    # per act 12 missions: day->sol indices [1,2,1,2,1,2,3] distribution
    pattern={1:[1],2:[1,3],3:[2],4:[1,4],5:[3],6:[1,4],7:[1,3,4]}
    s=set()
    for act in (1,2,3):
        for d,sols in pattern.items():
            for si in sols:
                day=(act-1)*DAYS_PER_ACT+d
                sol=(day-1)*SOLS_PER_DAY+si
                s.add(sol)
    return s
ANCHOR_SOLS=story_anchor_slots()

def seeded(sol, salt=0):
    x=((sol*2654435761 + salt*40503) ^ 0x9e3779b9) & 0xffffffff
    def rnd():
        nonlocal x
        x=(x ^ (x>>16))*0x45d9f3b & 0xffffffff
        x=(x ^ (x>>16))*0x45d9f3b & 0xffffffff
        x=(x ^ (x>>16)) & 0xffffffff
        return x/4294967296.0
    return rnd

def eligible(rule, sol, act, ctx, seen, last_rule_sol):
    if rule['actMin']>act: return False
    m=rule['modifier']
    if m in ('STORM','BLIND') and not ctx['stormWindow']: return False
    if m=='OFFLINE' and ctx['offline']==0: return False
    if sol - last_rule_sol.get(rule['id'], -99) < 10: return False
    return True

def pick_rule(rules, sol, act, ctx, seen, last_rule_sol, used_verbs, used_classes, used_mods, used_tones, rnd, max_mods, tone_pool=None):
    cand=[]
    for r in rules:
        if r['verb'] in used_verbs or r['targetClass'] in used_classes: continue
        if r['modifier']!='N' and r['modifier'] in used_mods: continue
        if tone_pool and r['tone'] not in tone_pool: continue
        if not eligible(r, sol, act, ctx, seen, last_rule_sol): continue
        nm=0 if r['modifier']=='N' else 1
        if nm>max_mods: continue
        cand.append(r)
    if not cand: return None
    # normalise by candidate count per verb so VERB_WEIGHT, not rule-table size, sets the verb mix
    vc=Counter(r['verb'] for r in cand)
    weighted=[(r, VERB_WEIGHT[r['verb']]/vc[r['verb']] * TONE_WEIGHT[r['tone']] / (1+seen.get(r['id'],0))) for r in cand]
    tot=sum(w for _,w in weighted)
    x=rnd()*tot
    acc=0
    for r,w in weighted:
        acc+=w
        if x<=acc: return r
    return weighted[-1][0]

def pick_targets(rule, rnd, used_coords, act):
    pool=POOLS[rule['targetClass']][:]
    # seeded shuffle
    for i in range(len(pool)-1,0,-1):
        j=int(rnd()*(i+1)); pool[i],pool[j]=pool[j],pool[i]
    lo,hi=VERBS[rule['verb']]['n']
    n=lo if lo==hi else (lo if rnd()<0.5 else hi)
    if rule['targetClass']=='B' and rule['verb']=='repair' and n>2: n=2
    out=[]
    for p in pool:
        if (p[1],p[2]) in used_coords: continue
        out.append(p)
        if len(out)>=n: break
    if len(out)<lo:
        for p in pool:
            if p not in out: out.append(p)
            if len(out)>=lo: break
    return out

def make_board(sol, rules, history, seen, last_rule_sol, storm_window, offline, rnd):
    act, day, day_in_act, sol_in_day = act_day(sol)
    ctx={'stormWindow':storm_window,'offline':offline}
    blocked_coords=set()
    for h in history:
        if sol - h['sol'] <= 3:
            blocked_coords.add(tuple(h['coord']))
    used_verbs=set(); used_classes=set(); used_mods=set(); used_tones=set(); used_coords=set(blocked_coords)
    offers=[]
    is_anchor = sol in ANCHOR_SOLS
    if is_anchor:
        offers.append({'slot':'anchor','ruleId':None,'story':True})
        slot_names=['standard','stretch']
    else:
        slot_names=['story','standard','stretch']
    for slot in slot_names:
        if slot=='story':
            max_mods, tpool = 0, ('qiao','mo','mira','lin','an','ye')
        elif slot=='standard':
            max_mods, tpool = (0 if act==1 else 1), None
        else:
            max_mods, tpool = 1, None
        r=pick_rule(rules, sol, act, ctx, seen, last_rule_sol, used_verbs, used_classes, used_mods, used_tones, rnd, max_mods, tpool)
        if slot=='stretch' and r is not None and r['modifier']=='N':
            r=None
        if slot=='standard' and act==3 and r is not None and r['modifier']=='N':
            r=None
        if r is None:
            used_tones=set()
            r=pick_rule(rules, sol, act, ctx, seen, last_rule_sol, used_verbs, used_classes, used_mods, used_tones, rnd, max_mods, tpool)
        if r is None and tpool:
            r=pick_rule(rules, sol, act, ctx, seen, last_rule_sol, used_verbs, used_classes, used_mods, used_tones, rnd, max_mods, None)
            if r is not None: tpool=None
        if r is None:
            used_classes=set()
            r=pick_rule(rules, sol, act, ctx, seen, last_rule_sol, used_verbs, used_classes, used_mods, used_tones, rnd, max_mods, tpool)
        if r is None: continue
        used_verbs.add(r['verb']); used_classes.add(r['targetClass']); used_tones.add(r['tone'])
        if r['modifier']!='N': used_mods.add(r['modifier'])
        tg=pick_targets(r, rnd, used_coords, act)
        for p in tg: used_coords.add((p[1],p[2]))
        n=len(tg)
        pts=[(p[1],p[2]) for p in tg]
        P=90.0+path_len(pts)
        jitter=0.94+rnd()*0.12
        mods=[r['modifier']] if r['modifier']!='N' else []
        twist=False
        if slot=='stretch' and act>=2 and rnd()<(0.80 if act==3 else 0.55):
            # second modifier from the same verb's compatibility list, additive multiplier
            primary=mods[0] if mods else None
            alternates=[x for x in VERBS[r['verb']]['mods'] if x!='N' and x!=primary and x not in used_mods
                        and not (x=='OFFLINE' and r['targetClass']!='D')
                        and not (x in ('STORM','BLIND') and not ctx['stormWindow'])
                        and not (x=='STYLE' and r['verb'] not in ('shift','drift'))]
            if alternates:
                m2=alternates[int(rnd()*len(alternates))]
                mods.append(m2); used_mods.add(m2); twist=True
        reward=gen_reward(r['verb'], n, P, mods, act, jitter)
        limit=gen_limit(tg, n)
        if 'RUSH' in mods: limit=math.ceil(limit*0.85)
        offers.append({'slot':slot,'ruleId':r['id'],'verb':r['verb'],'targetClass':r['targetClass'],
                       'modifier':r['modifier'],'mods':mods,'twist':twist,'tone':r['tone'],'targets':[(p[0],p[1],p[2],p[3]) for p in tg],
                       'P':round(P,1),'reward':reward,'timeLimit':limit,'act':act,'day':day})
    return offers

def simulate():
    rules=enumerate_rules()
    rnd=seeded(7,11)
    history=[]; seen={}; last_rule_sol={}
    all_offers=[]; act_offers=Counter(); act_slot=defaultdict(Counter)
    act_verbs=defaultdict(Counter); act_mods=defaultdict(Counter)
    for sol in range(1,TOTAL_SOLS+1):
        act,day,dia,sid=act_day(sol)
        storm_window = rnd()<0.62
        offline = 1 if sol<=9 else 0
        offers=make_board(sol,rules,history,seen,last_rule_sol,storm_window,offline,rnd)
        for o in offers:
            all_offers.append((sol,o))
            act_offers[act]+=1
            act_slot[act][o.get('slot','?')]+=1
            if o.get('ruleId'):
                seen[o['ruleId']]=seen.get(o['ruleId'],0)+1
                last_rule_sol[o['ruleId']]=sol
                act_verbs[act][o['verb']]+=1
                act_mods[act][o['modifier']]+=1
                for p in o['targets']:
                    history.append({'sol':sol,'coord':[p[1],p[2]],'ruleId':o['ruleId']})
    proc=[o for s,o in all_offers if o.get('ruleId')]
    anchor=[o for s,o in all_offers if o.get('slot')=='anchor']
    counts=Counter(o['ruleId'] for o in proc)
    boards=defaultdict(list)
    for s,o in all_offers: boards[s].append(o)
    div_pass=0; div_total=0; prev_verbs=set(); same_verb_adj=0; same_adj_total=0
    for s in sorted(boards):
        b=[o for o in boards[s] if o.get('ruleId')]
        for i in range(len(b)):
            for j in range(i+1,len(b)):
                axes=0
                if b[i]['verb']!=b[j]['verb']: axes+=1
                if b[i]['targetClass']!=b[j]['targetClass']: axes+=1
                if b[i]['modifier']!=b[j]['modifier']: axes+=1
                if b[i]['tone']!=b[j]['tone']: axes+=1
                div_total+=1
                if axes>=2: div_pass+=1
        vs=set(o['verb'] for o in b)
        if s>1:
            same_adj_total+=1
            if vs & prev_verbs: same_verb_adj+=1
        prev_verbs=vs
    rewards=[o['reward'] for o in proc]
    by_act={}
    for a in (1,2,3):
        rs=sorted([o['reward'] for s,o in all_offers if o.get('ruleId') and o['act']==a])
        ps=[o for s,o in all_offers if o.get('ruleId') and o['act']==a]
        by_act[a]={'offers':act_offers[a],'procedural':len(ps),'anchor':act_slot[a].get('anchor',0),
                   'avg_modifiers':round(sum(0 if o['modifier']=='N' else 1 for o in ps)/max(1,len(ps)),2),
                   'median_reward':rs[len(rs)//2] if rs else 0,
                   'verbs':dict(act_verbs[a]),'mods':dict(act_mods[a]),'slots':dict(act_slot[a])}
    pool_weight=sum(len(POOLS[r['targetClass']]) for r in rules)
    act_rules={a:sum(1 for r in rules if r['actMin']<=a) for a in (1,2,3)}
    viol=0; seen_sol={}
    for s,o in all_offers:
        if not o.get('ruleId'): continue
        if s - seen_sol.get(o['ruleId'],-99) < 6: viol+=1
        seen_sol[o['ruleId']]=s
    # two-modifier combo families
    pair_families=set()
    for a in (1,2,3):
        for v in ACT_VERBS[a]:
            vd=VERBS[v]
            for t in vd['targets']:
                ms=[m for m in vd['mods'] if m in ACT_MODS[a] and m!='N' and (m!='OFFLINE' or t=='D') and (m!='STYLE' or v in ('shift','drift'))]
                for i in range(len(ms)):
                    for j in range(i+1,len(ms)):
                        for g in ACT_TONES[a]:
                            gd=TONES[g]
                            if v in gd['verbs'] and t in gd['targets']:
                                pair_families.add((v,t,tuple(sorted((ms[i],ms[j]))),g))
    # per-act adjacent same-verb and same-(verb,targetClass)
    adj=defaultdict(lambda:[0,0,0,0]); prev=None
    for s in sorted(boards):
        b=[o for o in boards[s] if o.get('ruleId')]
        if b:
            a=b[0]['act']
            vset=set(o['verb'] for o in b); vt=set((o['verb'],o['targetClass']) for o in b)
            if prev:
                adj[a][1]+=1; adj[a][3]+=1
                if vset & prev[0]: adj[a][0]+=1
                if vt & prev[1]: adj[a][2]+=1
            prev=(vset,vt)
        else:
            prev=None
    out={
      'rules_total':len(rules),'rules_by_act':act_rules,
      'pair_modifier_families':len(pair_families),
      'adjacent_same_verb_by_act':{a:round(100*x[0]/max(1,x[1]),1) for a,x in adj.items()},
      'adjacent_same_verb_target_by_act':{a:round(100*x[2]/max(1,x[3]),1) for a,x in adj.items()},
      'rules_by_verb':dict(Counter(r['verb'] for r in rules)),
      'rules_by_mod':dict(Counter(r['modifier'] for r in rules)),
      'rules_by_tone':dict(Counter(r['tone'] for r in rules)),
      'rule_pool_instantiations':pool_weight,
      'sols':TOTAL_SOLS,'offers_total':len(all_offers),'offers_anchor':len(anchor),'offers_procedural':len(proc),
      'distinct_rules_used':len(counts),'max_rule_repeat':max(counts.values()) if counts else 0,
      'rules_used_once_pct':round(100*sum(1 for v in counts.values() if v==1)/max(1,len(counts)),1),
      'rule_repeat_rate_pct':round(100*(1-len(counts)/max(1,len(proc))),1),
      'board_pairwise_diversity_pass_pct':round(100*div_pass/max(1,div_total),1),
      'boards_with_duplicate_verb_pct':round(100*(1-sum(1 for s in boards if len(set(o.get('verb') for o in boards[s] if o.get('ruleId')))==len([o for o in boards[s] if o.get('ruleId')]))/len(boards)),1),
      'same_verb_adjacent_sol_pct':round(100*same_verb_adj/max(1,same_adj_total),1),
      'cooldown_violations':viol,
      'reward_min':min(rewards),'reward_max':max(rewards),'reward_median':sorted(rewards)[len(rewards)//2],
      'reward_mean':round(sum(rewards)/len(rewards),1),
      'by_act':by_act,
      'storm_offers':sum(1 for o in proc if o['modifier']=='STORM'),
      'blind_offers':sum(1 for o in proc if o['modifier']=='BLIND'),
      'night_offers':sum(1 for o in proc if o['modifier']=='NIGHT'),
    }
    return out, rules, all_offers

if __name__=='__main__':
    cal=authored_calibration()
    sim, rules, offers = simulate()
    # baseline: current contracts.js TEMPLATES 4 -> 84 sols x 3 offers
    base = {'templates':4,'offers':252,'distinct_templates_used':4,
            'template_repeat_pct':round(100*(1-4/252),1),'max_template_repeat':63}
    report={'calibration':cal,'simulation':sim,'baseline_current_contracts_js':base}
    with open('work/tce_report.json','w') as f: json.dump(report,f,ensure_ascii=False,indent=1)
    lines=[]
    lines.append('== authored delivery calibration ==')
    for r in cal:
        lines.append(str(r))
    lines.append('== rule enumeration ==')
    lines.append('total=%d by_act=%s' % (sim['rules_total'], sim['rules_by_act']))
    lines.append('by_verb=%s' % sim['rules_by_verb'])
    lines.append('by_mod=%s' % sim['rules_by_mod'])
    lines.append('pool-weighted instantiations=%d' % sim['rule_pool_instantiations'])
    lines.append('== 84-Sol simulation ==')
    for k in ('sols','offers_total','offers_anchor','offers_procedural','distinct_rules_used','max_rule_repeat',
              'rules_used_once_pct','rule_repeat_rate_pct','board_pairwise_diversity_pass_pct',
              'same_verb_adjacent_sol_pct','adjacent_same_verb_by_act','adjacent_same_verb_target_by_act','pair_modifier_families','cooldown_violations','reward_min','reward_max','reward_median',
              'reward_mean','storm_offers','blind_offers','night_offers','rules_by_tone','rules_by_verb','rules_by_mod'):
        lines.append('%s: %s' % (k, sim[k]))
    lines.append('by_act=%s' % json.dumps(sim['by_act'], ensure_ascii=False))
    lines.append('== baseline current contracts.js ==')
    lines.append(json.dumps(base))
    txt='\n'.join(lines)
    open('work/tce_report.txt','w').write(txt+'\n')
    print(txt)
    # dump a sample board for Sol 1-4
    sample={}
    rnd=seeded(7,11)
    # regenerate first 4 sols from the same sim is complex; just show first offers from all_offers
    for s in (1,2,3,4):
        sample[s]=[o for ss,o in offers if ss==s]
    json.dump(sample, open('work/sample_boards.json','w'), ensure_ascii=False, indent=1)
