#!/usr/bin/env python3
"""City Pulse reference model (v1.0 spec numbers).
Replicates the exact env.state dayF/nightF laws (src/world/environment.js:102-108) and the
1.4 solar-yield law (src/main.js:1018-1024). Fixed 0.25 s tick, deterministic."""
import math

def clamp(v,a,b): return max(a,min(b,v))
def smoothstep(e0,e1,x):
    t=clamp((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)

CP = dict(
  tick=0.25, sol=300.0,
  hubGen=1.10, rtgBase=0.20, rigRated=1.00, rigFloor=0.357, filmYield=0.85, stormShade=0.80,
  bankCap=420.0, bankChargeMax=3.0, bankDischargeMax=2.2,
  v2gPu=1.20, v2gDrain=0.02, v2gMin=0.15,
  waterMax=100.0, waterCrew=0.10, waterFarm=0.05, waterIce=0.20, waterAtm=0.04, electrolysis=0.08,
  oxyMax=100.0, oxyCrew=0.06, oxyLeak=0.10,
  heatMax=100.0, heatBase=0.15, heatNightGain=0.45, heatWaste=0.05, heatSolar=0.02,
  heatLossBase=0.20, heatLossNight=0.35, heatLossStorm=0.40,
  trust0=50.0, trustCalmCap=60.0,
)
# s1/s2/s3 are INCREMENTAL block capacities as a fraction of the district's demand.
# They sum to the maximum cut fraction: 1.00 everywhere except habitat 0.40 (life support floor).
DEMAND = {
  'hub':      dict(day=0.45, night=0.70, s1=0.20, s2=0.80, s3=0.00),
  'launch':   dict(day=0.40, night=0.40, s1=0.00, s2=0.00, s3=1.00),
  'habitat':  dict(day=0.95, night=1.20, s1=0.00, s2=0.00, s3=0.40),
  'industry': dict(day=1.20, night=1.20, s1=0.55, s2=0.45, s3=0.00),
  'comms':    dict(day=0.60, night=0.60, s1=0.30, s2=0.70, s3=0.00),
  'science':  dict(day=0.85, night=0.85, s1=0.20, s2=0.80, s3=0.00),
  'motor':    dict(day=0.30, night=0.30, s1=0.20, s2=0.80, s3=0.00),
}
ZONES = ['hub','launch','habitat','industry','comms','science','motor']

class Pulse:
    def __init__(self, online=None, film=None, dayT=0.313, bank=0.5, water=80.0, oxy=95.0, heat=80.0, trust=50.0, leak=False, grace=False, dayLength=300.0):
        self.online = {z: (z=='hub') for z in ZONES}
        for z in (online or []): self.online[z]=True
        self.film = {z: (film or {}).get(z,0.0) for z in ZONES}
        self.dayT=dayT
        self.dayLength=dayLength; self.k=300.0/dayLength; self.bankCap=CP['bankCap']/self.k
        self.bank=bank*self.bankCap
        self.water=water; self.oxy=oxy; self.heat=heat; self.trust=trust
        self.leak=leak; self.grace=grace; self.rvBattery=1.0
        self.t=0.0; self.hist=[]; self.shed=0

    def env(self, dayT):
        el=math.sin((dayT-0.25)*2*math.pi)
        return smoothstep(-0.02,0.32,el), smoothstep(0.05,-0.12,el)

    def step(self, dt=0.25, stormF=0.0, v2g=False):
        dayF, nightF = self.env(self.dayT)
        dte = dt*self.k                      # cycle-normalised rate clock (k=300/dayLength)
        self.dayT=(self.dayT+dt/self.dayLength)%1.0
        gen = (CP['hubGen']+CP['rtgBase']) if self.online['hub'] else 0.0
        for z in ZONES:
            if z=='hub' or not self.online[z]: continue
            sun = max(0,dayF)*(1-CP['stormShade']*stormF)*(1-CP['filmYield']*self.film[z])
            gen += CP['rigRated']*(CP['rigFloor']+(1-CP['rigFloor'])*sun)
        dem={z:0.0 for z in ZONES}
        for z,d in DEMAND.items():
            if self.online[z]: dem[z]=d['day']+(d['night']-d['day'])*nightF
        D=sum(dem.values())
        v = CP['v2gPu'] if (v2g and self.rvBattery>CP['v2gMin'] and self.bank < CP['bankCap']*0.05) else 0.0
        if v>0: self.rvBattery=max(0,self.rvBattery-CP['v2gDrain']*dte)
        need = D - gen - v
        discharge=0.0
        if need>0 and self.bank>0:
            discharge=min(need,CP['bankDischargeMax'])
        elif need<0:
            self.bank=min(self.bankCap, self.bank+min(-need,CP['bankChargeMax'])*dt)
        self.bank=max(0.0,self.bank-discharge*dt)
        short=max(0.0, need-discharge)
        # ── proportional merit-order shedding over 3 blocks ──
        alloc={z:0.0 for z in ZONES}   # kWh-equivalent reduction pu
        rem=short; lvl=0
        for k in (1,2,3):
            cap=sum(dem[z]*DEMAND[z][f's{k}'] for z in ZONES)
            if rem<=0 or cap<=0: continue
            take=min(rem,cap); frac=take/cap; lvl=k
            for z in ZONES:
                alloc[z]+=dem[z]*DEMAND[z][f's{k}']*frac
            rem-=take
        shedAmount=sum(alloc.values())
        pf={z:(0.0 if (not self.online[z] or dem[z]<=0) else clamp(1.0-alloc[z]/dem[z],0.0,1.0)) for z in ZONES}
        self.shed=lvl; self.shedFrac=(shedAmount/D if D>0 else 0.0)
        P=clamp(1-max(0.0,rem)/D if D>0 else 1.0,0,1)
        # water
        prodW=CP['waterIce']*pf['industry'] + CP['waterAtm']*pf['habitat']
        sinkW=CP['waterCrew'] + CP['waterFarm']*(1.0 if self.online['science'] else 0.0)
        electrolysis_on = self.online['habitat'] and pf['habitat']>=0.5 and self.water>20 and self.oxy<98
        if electrolysis_on: sinkW+=CP['electrolysis']
        self.water=clamp(self.water+(prodW-sinkW)*dte,0,CP['waterMax'])
        # oxygen
        prodO=CP['electrolysis'] if (electrolysis_on and self.water>0) else 0.0
        sinkO=CP['oxyCrew']+(CP['oxyLeak'] if self.leak else 0.0)
        self.oxy=clamp(self.oxy+(prodO-sinkO)*dte,0,CP['oxyMax'])
        # heat
        lossMul = 0.5 if self.grace else 1.0
        gainH=CP['heatBase']*(1+CP['heatNightGain']*nightF)*max(pf['habitat'],0.35)+CP['heatWaste']*pf['industry']+CP['heatSolar']*dayF
        lossH=CP['heatLossBase']*(1+CP['heatLossNight']*nightF+CP['heatLossStorm']*stormF)*lossMul
        self.heat=clamp(self.heat+(gainH-lossH)*dte,0,CP['heatMax'])
        # trust
        dT=0.0
        if not self.grace:
            if self.water<25: dT-=0.02
            if self.water<=0: dT-=0.03
            if self.oxy<15: dT-=0.04
            if self.heat<25: dT-=0.03
            if lvl>=2: dT-=0.015
            if self.water>=50 and self.oxy>=30 and self.heat>=50 and lvl==0 and self.trust<CP['trustCalmCap']: dT+=0.005
        self.trust=clamp(self.trust+dT*dte,0,100)
        self.t+=dt
        self.hist.append(dict(t=self.t,bank=self.bank,bank01=self.bank/self.bankCap,P=P,gen=gen,D=D,lvl=lvl,shedFrac=self.shedFrac,
                              water=self.water,oxy=self.oxy,heat=self.heat,trust=self.trust,nightF=nightF,pf=dict(pf),v=v))

    def run(self, secs, storm=None, v2g=False):
        for i in range(int(round(secs/CP['tick']))):
            sf=storm(self.t) if storm else 0.0
            self.step(CP['tick'],sf,v2g)

def summarize(name,p,t0=0,t1=None):
    h=[x for x in p.hist if x['t']>=t0 and (t1 is None or x['t']<=t1)]
    if not h: return
    bank=[x['bank']/CP['bankCap']*100 for x in h]
    w=[x['water'] for x in h]; o=[x['oxy'] for x in h]; ht=[x['heat'] for x in h]; tr=[x['trust'] for x in h]
    print(f"{name:38s} bank min {min(bank):5.1f} end {bank[-1]:5.1f}%  W {w[0]:5.1f}->{w[-1]:5.1f} (min {min(w):5.1f})  O {o[0]:5.1f}->{o[-1]:5.1f}  H {ht[0]:5.1f}->{ht[-1]:5.1f}  Tr {tr[0]:4.1f}->{tr[-1]:4.1f}  lvl {sorted(set(x['lvl'] for x in h))}  shedMax {max(x['shedFrac'] for x in h)*100:4.1f}%")

def storm_wave(t0):
    def f(t):
        u=t-t0
        if u<0: return 0.0
        if u<42: return 0.2*u/42
        if u<82: return 0.2+0.8*(u-42)/40
        if u<108: return 1.0
        if u<138: return 1.0-0.78*(u-108)/30
        if u<193: return 0.22*(1-(u-138)/55)
        return 0.0
    return f

if __name__=='__main__':
    print('== City Pulse reference runs (0.25 s tick, 300 s = 1 Sol, dayT0 0.313) ==')
    a=Pulse(online=ZONES[1:],dayT=0.313); a.run(900)
    summarize('A clean all-online Sol 1',a,0,300); summarize('A clean all-online Sol 2',a,300,600); summarize('A clean all-online Sol 3',a,600,900)
    b=Pulse(online=ZONES[1:],film={z:0.6 for z in ZONES[1:]},dayT=0.313); b.run(300)
    summarize('B film 0.6, 1 Sol',b)
    c=Pulse(online=ZONES[1:],film={z:0.0 for z in ZONES[1:]},dayT=0.313); c.run(300,storm=storm_wave(60)); summarize('C storm at t=60 (no film left)',c)
    d=Pulse(online=['launch','habitat','comms','science','motor'],dayT=0.313); d.run(300); summarize('D industry offline, 1 Sol',d)
    e=Pulse(online=[],dayT=0.313,grace=True); e.run(300); summarize('E new game hub-only (grace Sol0)',e)
    f=Pulse(online=ZONES[1:],dayT=0.313,leak=True); f.run(300); summarize('F leak unfixed, 1 Sol',f)
    g=Pulse(online=ZONES[1:],dayT=0.72,bank=0.0,film={z:0.3 for z in ZONES[1:]}); g.run(300); summarize('G bank 0 at sunset film .3',g)
    print('   G trace (t, bank%, lvl, shed%, water, oxy, heat):')
    for x in g.hist[::100]: print('   ',int(x['t']),round(x['bank']/CP['bankCap']*100,1),x['lvl'],round(x['shedFrac']*100,1),round(x['water'],1),round(x['oxy'],1),round(x['heat'],1))
    hv=Pulse(online=ZONES[1:],dayT=0.72,bank=0.0,film={z:0.3 for z in ZONES[1:]}); hv.run(300,v2g=True); summarize('H as G + V2G when bank<5%',hv)
    # I: storm at 60 with film deposit applied at t=170 (worst-tap 0.65) -> next 300s
    i=Pulse(online=ZONES[1:],dayT=0.313); i.run(170); i.film={z:0.65 for z in ZONES[1:]}; i.run(430); summarize('I storm then film .65 (Sol+1)',i,170,470)
    print('--- night-safe bank at dusk (all online): max shed level over next 300s ---')
    for f_ in (0.0,0.2,0.4,0.6,0.8):
        row=[]
        for start in (0.0,0.2,0.4,0.5,0.6,0.7,0.8,0.9,1.0):
            p=Pulse(online=ZONES[1:],dayT=0.75,bank=start,film={z:f_ for z in ZONES[1:]})
            p.run(250)
            row.append(f"{int(start*100)}:{max(x['lvl'] for x in p.hist)}")
        print(f" film {f_}: "+' '.join(row))
    print('--- analytic time-to-threshold from 100 / 50 at given net rate ---')
    for label,rate in [('water, industry off (approx)',-0.19),('water, L2 partial (approx)',-0.10),('oxygen, electrolysis off',-0.06),('oxygen, leak + electrolysis on',-0.08),('oxygen, leak + electrolysis off',-0.16),('heat, night clear ok',-0.0025),('heat, night+storm',-0.082),('heat, heater fault',-0.15)]:
        print(f" {label:26s} rate {rate:+.4f}/s -> 100->50 {int(50/abs(rate)):4d}s, 50->25 {int(25/abs(rate)):4d}s, 100->0 {int(100/abs(rate)):4d}s")

# ────────────────── extra tables quoted in CITY_PULSE_GDD.md ──────────────────
def _day_clean(span=60, nclean=6, film=0.65):
    p=Pulse(online=ZONES[1:],dayT=0.25,bank=0.0,film={z:film for z in ZONES[1:]})
    for i in range(int(150/CP['tick'])):
        t=p.t
        if t<span and nclean>0:
            k=int(t/(span/nclean))
            if k<nclean: p.film[ZONES[1:][k]]=0.0
        p.step(CP['tick'],0.0)
    return p.bank/CP['bankCap']*100

def _solscore(h):
    vals=[0.30*x['bank01']+0.20*x['water']/100+0.20*x['oxy']/100+0.20*x['heat']/100+0.10*x['trust']/100 for x in h]
    return round(100*sum(vals)/len(vals))

def _slice_branch(nclean=0, span=60, delivery=True, dayLength=300.0):
    p=Pulse(online=ZONES[1:],dayT=0.25,bank=0.0,water=58,oxy=94,heat=66,trust=55.8,film={z:0.65 for z in ZONES[1:]},dayLength=dayLength)
    for i in range(int(round(2*dayLength/CP['tick']))):
        t=p.t
        if nclean>0 and 5*p.dayLength/300<=t<5*p.dayLength/300+span*p.dayLength/300:
            k=int((t-5*p.dayLength/300)/(span*p.dayLength/300/nclean))
            if k<nclean: p.film[ZONES[1:][k]]=0.0
        if delivery and abs(t-90*p.dayLength/300)<CP['tick']/2: p.water=min(100,p.water+25)
        p.step(CP['tick'],0.0)
    return p

def _clean_integrals():
    import math
    dt=0.25; G=D=0.0
    for i in range(int(300/dt)):
        dayT=(0.313+i*dt/300)%1
        el=math.sin((dayT-0.25)*2*math.pi)
        dayF=smoothstep(-0.02,0.32,el); nightF=smoothstep(0.05,-0.12,el)
        g=(CP['hubGen']+CP['rtgBase'])+6*(CP['rigFloor']+(1-CP['rigFloor'])*max(0,dayF))
        d=sum(v['day']+(v['night']-v['day'])*nightF for v in DEMAND.values())
        G+=g*dt; D+=d*dt
    return G,D

def _extra():
    G,D=_clean_integrals()
    print(f'--- clean Sol integral (all online, film 0, dayT .313 start): gen {G:.1f} demand {D:.1f} net {G-D:.1f} pu.s = {(G-D)/CP["bankCap"]*100:.1f}% of BANK_CAP ---')
    print('--- daytime charge, bank 0 at dawn dayT .25, all online, film .65 ---')
    for n in (0,2,3,4,5,6):
        print(f' clean {n}/6 within 60s -> dusk bank {_day_clean(60,n):5.1f}%')
    for span in (45,60,90,120,150):
        print(f' clean 6/6 spread over {span:3d}s -> dusk bank {_day_clean(span,6):5.1f}%')
    print('--- night-safe dusk bank (all online) ---')
    for start in (0.62,0.63,0.64,0.65,0.66,0.67,0.70):
        p=Pulse(online=ZONES[1:],dayT=0.75,bank=start); p.run(250)
        print(f' dusk bank {int(round(start*100))}% -> max shed level {max(x["lvl"] for x in p.hist)} shedMax {max(x["shedFrac"] for x in p.hist)*100:4.1f}% minbank {min(x["bank"] for x in p.hist)/CP["bankCap"]*100:4.1f}%')
    print('--- 15-min slice branches: start at dawn after the storm night (bank 0, water 58, O 94, heat 66, trust 55.8, film .65) ---')
    for name,kw in [('idle',dict(nclean=0,delivery=False)),('clean3+delivery',dict(nclean=3)),('clean6 only',dict(nclean=6,delivery=False)),('clean6+delivery',dict(nclean=6))]:
        p=_slice_branch(**kw); out=[]
        for k in range(2):
            h=[x for x in p.hist if k*300<=x['t']<(k+1)*300]
            out.append(f"Sol+{k}: score {_solscore(h):3d} bankmin {min(x['bank'] for x in h)/CP['bankCap']*100:5.1f}% duskmax {max(x['bank'] for x in h)/CP['bankCap']*100:5.1f}% W->{h[-1]['water']:5.1f} Tr->{h[-1]['trust']:4.1f} maxlvl {max(x['lvl'] for x in h)}")
        print(f' {name:15s} | '+' | '.join(out))
    print('--- same two Sols at campaign dayLength=1200 s (m8 canon: 1 narrative Sol=1200s; flows x1/4, bank cap x4) ---')
    for name,kw in [('idle',dict(nclean=0,delivery=False)),('clean6+delivery',dict(nclean=6))]:
        p=_slice_branch(dayLength=1200.0,**kw); out=[]
        for k in range(2):
            h=[x for x in p.hist if k*1200<=x['t']<(k+1)*1200]
            out.append(f"day+{k}: score {_solscore(h):3d} bankmin {min(x['bank01'] for x in h)*100:5.1f}% duskmax {max(x['bank01'] for x in h)*100:5.1f}% W->{h[-1]['water']:5.1f} Tr->{h[-1]['trust']:4.1f} maxlvl {max(x['lvl'] for x in h)}")
        print(f' {name:15s} | '+' | '.join(out))

if __name__=='__main__':
    _extra()
