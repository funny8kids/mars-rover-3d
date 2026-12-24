"""Direction 9 numeric checks — run: python3 verify.py
All formulas are the ones written into report.md §9.2–§9.4.
"""
import math, numpy as np

print("### 1) TETHER — longitudinal steady speed using physics.js constants (120 Hz substep, drag 0.323/s)")
SPEC = {'RD-06': dict(mass=260, drive=13.4, boost=13.5, top=32),
        'T-8'  : dict(mass=420, drive=15.9, boost=16.0, top=38)}
H = 1/120
def top_speed(name, m_tow=0, boost=False, crr=0.25):
    s=SPEC[name]; v=0.0; m=s['mass']; k=m/(m+m_tow) if m_tow else 1.0
    for _ in range(120*90):
        a=s['drive']*max(.12,1-v/s['top'])*k + (s['boost']*(1-v/45)*k if boost else 0)
        a -= crr*m_tow/(m+m_tow) if m_tow else 0
        v=(v+a*H)*math.exp(-0.323*H)
    return v
for name in SPEC:
    print(f"{name}: solo {top_speed(name):.2f} m/s ({top_speed(name)*3.6:.1f} km/h), boost {top_speed(name,0,True):.2f}")
    for mt in (220,420,700):
        v=top_speed(name,mt); print(f"   tow {mt:3d} kg: {v:.2f} m/s ({v*3.6:.1f} km/h) ratio {v/top_speed(name):.2f}, boost {top_speed(name,mt,True):.2f}")

def winch(mass=260, d0=30.0, reel=4.5, k=8000.0, c=800.0, Tmax=26000.0, stop=6.0):
    d=d0; L=d0; v=0.0; t=0.0; Tp=0.0; slip=False
    while t<30:
        if d>stop: L=max(stop*0.5, L-reel*H)
        e=d-L; T=max(0.0, k*e-c*v) if e>0 else 0.0
        if T>Tmax: slip=True; T=Tmax; L=d-Tmax/k
        v=(v+T/mass*H)*math.exp(-0.323*H); d-=v*H; Tp=max(Tp,T); t+=H
        if d<=stop: return t,Tp,slip
    return None,Tp,slip
for label,kw in [('RD-06 30m->6m reel4.5',dict()),('T-8 (420kg)',dict(mass=420)),('700kg pod',dict(mass=700)),
                 ('reel 2.5',dict(reel=2.5)),('reel 6.0',dict(reel=6.0)),('k4000 c400',dict(k=4000,c=400))]:
    ts,Tp,sl=winch(**kw); print(f"winch {label:24s}: t={ts:.2f}s Tpeak={Tp:6.0f} N slip={sl}")

print()
print("### 2) STORM EYE — constants R=84 m, TRAIL=316 m, LEAD=21 m/s (peak 26 s)")
R=84.0; LEAD=21.0; BAND=46.0; ISLAND=240.0; PEAK_START_EDGE=160.0; TRAIL=316.0
eyeS0=PEAK_START_EDGE-TRAIL
print(f"eyeS at peak start = {eyeS0:.0f}; enters island {( -ISLAND-eyeS0)/LEAD:.2f}s into peak? -> t_enter={(-ISLAND-eyeS0)/LEAD:+.2f}s, t_centre={(0-eyeS0)/LEAD:.2f}s, t_exit={(ISLAND-eyeS0)/LEAD:.2f}s")
for c in (0,30,60,84):
    print(f"dwell at cross-track {c:2d} m: {2*math.sqrt(max(0,R*R-c*c))/LEAD:.2f} s")
g=np.linspace(-ISLAND,ISLAND,241); X,Z=np.meshgrid(g,g); mask=X*X+Z*Z<=ISLAND*ISLAND
ever=np.zeros_like(mask)
for i in range(int(PEAK_START_EDGE:=26*30)):
    t=i/30; eS=eyeS0+LEAD*t
    ever |= ((X-eS)**2+Z*Z < R*R) & mask
print(f"island area inside eye at some point during peak: {ever.sum()/mask.sum()*100:.1f}%")

print()
print("### 3) RDF — Monte Carlo 20k draws, sigma=sigma0(1+1.2*dust)(1+d/160), sigma0=2.0 deg, target 60 m away")
rng=np.random.default_rng(20261007)
def sig(d,dust,s0=2.0): return s0*(1+1.2*dust)*(1+d/160.0)
def solve(rp,th,w):
    A=np.zeros((2,2)); b=np.zeros(2)
    for r,t,wi in zip(rp,th,w):
        n=np.array([-math.cos(t), math.sin(t)]); A+=wi*np.outer(n,n); b+=wi*n*(n@np.asarray(r))
    ev=np.linalg.eigvalsh(A)
    if ev[0] <= ev[-1]*1e-6: return None
    C=np.linalg.inv(A); return C@b, C
p=np.array([40.,-25.]); p0=np.array([0.,0.])
def ring(deg):
    a=math.radians(deg); return p+60*np.array([math.sin(a), math.cos(a)])
for name,dust,R in [('2 bearings 90deg',0,[ring(0),ring(90)]),('2 bearings 30deg',0,[ring(0),ring(30)]),
                    ('3 bearings 60deg',0,[ring(0),ring(60),ring(120)]),('3 bearings 60deg dust0.6',.6,[ring(0),ring(60),ring(120)]),
                    ('3 bearings 60deg dust1.0',1.0,[ring(0),ring(60),ring(120)])]:
    errs=[]
    for _ in range(20000):
        th=[]; w=[]
        for r in R:
            d=np.hypot(*(p-r)); s=sig(d,dust)
            th.append(math.atan2(p[0]-r[0],p[1]-r[1])+math.radians(rng.normal(0,s)))
            w.append(1.0/(d*math.radians(s))**2)
        out=solve(R,th,w)
        if out is not None: errs.append(np.hypot(*(out[0]-p)))
    e=np.array(errs); print(f"{name:26s} med={np.median(e):5.2f} m p95={np.percentile(e,95):5.2f} m <12m={np.mean(e<12)*100:5.1f}% n={len(e)}")
# GDOP gate
for name,R in [('2 bearings 90deg',[ring(0),ring(90)]),('2 bearings 30deg',[ring(0),ring(30)]),('2 bearings 10deg',[ring(0),ring(10)]),('same point x2',[ring(0),ring(0)])]:
    A=np.zeros((2,2))
    for r in R:
        d=np.hypot(*(p-r)); s=sig(d,0)
        t=math.atan2(p[0]-r[0],p[1]-r[1]); n=np.array([-math.cos(t), math.sin(t)])
        A+=(1/(d*math.radians(s))**2)*np.outer(n,n)
    ev=np.linalg.eigvalsh(A); cond=ev[-1]/ev[0] if ev[0]>0 else float('inf')
    rs=math.sqrt(np.trace(np.linalg.inv(A))) if ev[0]>ev[-1]*1e-6 else float('inf')
    print(f"GDOP {name:16s} cond={cond:8.1f} radius_1sig={rs:6.2f} m gate={cond<=60 and rs<=15}")
