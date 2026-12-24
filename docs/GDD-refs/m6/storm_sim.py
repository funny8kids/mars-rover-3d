"""
Living Storm macro-model validation for RED STARBASE 3A (m6 / d10).
Pure-Python replica of the formulas in REPORT.md. No repo files are modified.
Run: python3 storm_sim.py | tee sim_out.txt
"""
import math, random, statistics as st
LN2 = math.log(2.0)
def d50(rho): return math.sqrt(LN2)/rho
def Phi(z): return 0.5*(1+math.erf(z/math.sqrt(2)))
def seeded(n):
    x=(n|0)^0x9e3779b9
    def nxt():
        nonlocal x
        x=(x^(x>>16))*0x45d9f3b & 0xffffffff
        x=(x^(x>>16))*0x45d9f3b & 0xffffffff
        x=(x^(x>>16))&0xffffffff
        return x/4294967296
    return nxt

print("########## A. FogExp2 visibility  T(d)=exp(-(rho*d)^2)  =>  D50=sqrt(ln2)/rho ##########")
for name, rho in [
    ("1.4 clear day  (env.js:188 rho=0.00475)", 0.00475),
    ("1.4 clear dusk (+0.00075)", 0.0055),
    ("1.4 clear night(+0.0019)", 0.00665),
    ("1.4 full storm (0.00475+0.015+0.011)", 0.03075),
    ("3A clear day  rho=0.0018", 0.0018),
    ("3A clear night rho=0.0030", 0.0030),
    ("3A watch haze rho=0.0040", 0.0040),
    ("3A front rho=0.0100", 0.0100),
    ("3A whiteout rho=0.0220", 0.0220),
    ("3A storm core rho=0.0300", 0.0300),
    ("3A eye rho=0.0055", 0.0055)]:
    print(f"{name:46s} rho={rho:.5f}  D50={d50(rho):6.1f} m")

print("\n########## B. Intensity ODE  dI/dt = alpha*A*dayF*I*(1-I) - beta(dayF)*I - delta*P*I ##########")
ALPHA, BETA_DAY, BETA_NIGHT, DELTA = 0.035, 0.004, 0.011, 0.004
def stepI(I, dt, A, dayF, P):
    beta = BETA_DAY*dayF + BETA_NIGHT*(1-dayF)
    return max(0.0, min(1.0, I + (ALPHA*A*dayF*I*(1-I) - beta*I - DELTA*P*I)*dt))
def eqI(A, dayF, P):
    den = ALPHA*A*dayF
    if den <= 0: return 0.0
    beta = BETA_DAY*dayF + BETA_NIGHT*(1-dayF)
    return max(0.0, 1 - (beta + DELTA*P)/den)
for name,A,dayF,P in [("sand day (A=.92,P=0)",0.92,1.0,0.0),("dune day (A=.72,P=.2)",0.72,1.0,0.2),("city day (A=.38,P=1)",0.38,1.0,1.0),("sand dusk (dayF=.35)",0.92,0.35,0.0)]:
    print(f"{name:26s} I*={eqI(A,dayF,P):.3f}")
def grow(seconds,A=0.72,dayF=1.0,P=0.2,I0=0.15,dt=0.2):
    I=I0; ts=[0]; Is=[I]
    for k in range(int(seconds/dt)):
        I=stepI(I,dt,A,dayF,P); ts.append((k+1)*dt); Is.append(I)
    return ts,Is
def t_at(Is,th,dt=0.2):
    for i,v in enumerate(Is):
        if v>=th: return i*dt
    return None
for label,A,dayF,P,I0 in [("dune day I0=.15",0.72,1,0.2,0.15),("dune day I0=.35",0.72,1,0.2,0.35),("city day I0=.80",0.38,1,1.0,0.80),("night dayF=0 I0=.80",0.92,0,0,0.80),("dusk dayF=.35 I0=.15",0.92,0.35,0,0.15)]:
    ts,Is=grow(180,A,dayF,P,I0)
    marks={t:Is[min(len(Is)-1,int(t/0.2))] for t in (20,40,60,90,120,180)}
    print(f"{label:24s} " + " ".join(f"t{t}={v:.2f}" for t,v in marks.items()) + f" eq={eqI(A,dayF,P):.2f}")
ts,Is=grow(240)
print("dune day growth: t(0.3)=%.0fs t(0.5)=%.0fs t(0.7)=%.0fs" % (t_at(Is,0.3),t_at(Is,0.5),t_at(Is,0.7)))
I=0.8; t=0.0; dt=0.1
while I>0.4: I=stepI(I,dt,0.92,0.0,0.0); t+=dt
print("night 0.8->0.4: %.1fs (half-life ln2/beta_night = %.1fs)" % (t, math.log(2)/BETA_NIGHT))

print("\n########## C. Veer amplitude (storm.js:317 existing formula) ##########")
mx=0
for k in range(0,12000):
    t=k*0.05; v=math.sin(t*0.045)*0.35+math.sin(t*0.013)*0.2
    mx=max(mx,abs(v))
print(f"max |theta-theta0| = {mx:.3f} rad = {math.degrees(mx):.1f} deg (code comment claims ±31deg)")

print("\n########## D. World-scale geometry & travel ##########")
def geom(R):
    return math.pi*(R/1000)**2, 2*R+600, (2*R+600)/23.1
for R in (246, 977, 1100, 1250, 1262):
    a,traverse,tt=geom(R)
    print(f"R={R:4d} m area={a:5.2f} km2  spawn@R+300 traverse={traverse:4d} m @23.1 m/s = {tt:5.0f}s")
print("reference R=1100: halfWidth=0.55R=605 m; slab=360 m -> point crossing 360/23.1=15.6 s (+band 64 -> 18.4s)")
print("1.4 event legs: watch42 + (160+320)/21 + peak26 + (640+260)/27 = %.0fs; +aftermath 55 = %.0fs; calm mean 185 -> cycle %.0fs" % (42+(160+320)/21+26+(640+260)/27, 42+(160+320)/21+26+(640+260)/27+55, 42+(160+320)/21+26+(640+260)/27+55+185))

print("\n########## E. Storm director cadence (seeded; R=1100, halfWidth=605, aim ±40deg) ##########")
def geo(act=2, T=144000, seed=7, night=False):
    rnd=seeded(seed+act*13+(1 if night else 0))
    maxactive={1:1,2:2,3:3}[act]; gscale={1:1.4,2:1.0,3:0.7}[act]*(1.25 if night else 1.0)
    W=1100; HW=605; SLAB=360; V=23.1; SPAWN=W+300
    cells=[]; t=0.0; next_spawn=20+rnd()*40
    t_under=0; samples=0; spawns=0; in_cell=0; hits=0; seen=False
    while t<T:
        for c in cells:
            c['x']+=c['wx']*V; c['z']+=c['wz']*V; c['age']+=1
        cells=[c for c in cells if c['age']< 2*SPAWN/V + 2]
        if t>=next_spawn and len(cells)<maxactive:
            ang=rnd()*2*math.pi; th=ang+math.pi+(rnd()*2-1)*0.70
            cells.append({'x':math.cos(ang)*SPAWN,'z':math.sin(ang)*SPAWN,'wx':math.cos(th),'wz':math.sin(th),'age':0})
            spawns+=1; next_spawn=t+(240+120*rnd())*gscale
        def cov(x,z,c):
            al=(x-c['x'])*c['wx']+(z-c['z'])*c['wz']; cr=-(z-c['z'])*c['wx']+(x-c['x'])*c['wz']
            return abs(al)<SLAB/2+40 and abs(cr)<HW
        under=any(cov(0,0,c) for c in cells)
        if under and not seen: hits+=1
        seen=under
        t_under+=1 if under else 0; in_cell+=1 if cells else 0; samples+=1; t+=1
    return spawns/T*3600, t_under/samples, hits/T*3600, in_cell/samples
for act in (1,2,3):
    r=[geo(act) for _ in range(5)]; avg=lambda i: sum(x[i] for x in r)/len(r)
    print(f"act {act} day  : cells/h={avg(0):4.1f}  under-dust@centre={avg(1):.2f}  hits/h@centre={avg(2):4.1f}  map-has-cell={avg(3):.2f}")
for act in (1,2,3):
    r=[geo(act,night=True) for _ in range(5)]; avg=lambda i: sum(x[i] for x in r)/len(r)
    print(f"act {act} night: cells/h={avg(0):4.1f}  under-dust@centre={avg(1):.2f}  hits/h@centre={avg(2):4.1f}  map-has-cell={avg(3):.2f}")

print("\n########## F. Forecast error Monte Carlo (N=20000 per lead) ##########")
random.seed(20261213)
def s_eta(L): return 3.0+0.10*L
def s_brg(L): return 2.0+0.045*L
def s_I(L): return 0.04+0.0006*L
N=20000
print(f"{'lead':>5} {'sEta':>5} {'MAE_eta':>7} {'cov90':>6} {'sBrg':>5} {'MAE_brg':>7} {'sI':>6} {'MAE_I':>6}")
for L in (30,60,90,120,180):
    e=[abs(random.gauss(0,s_eta(L))) for _ in range(N)]
    b=[abs(random.gauss(0,s_brg(L))) for _ in range(N)]
    i=[abs(random.gauss(0,s_I(L))) for _ in range(N)]
    cov=sum(1 for x in e if x<=1.645*s_eta(L))/N
    print(f"{L:5d} {s_eta(L):5.1f} {st.mean(e):7.1f} {cov:6.3f} {s_brg(L):5.1f} {st.mean(b):7.2f} {s_I(L):6.3f} {st.mean(i):6.3f}")
print("Brier (event = true arrival within ±10s of forecast window; mu_hat~N(0,25), truth~N(mu_hat, sEta)):")
for L in (30,60,120,180):
    sig=s_eta(L); w=10; bp=b0=base=0
    for _ in range(30000):
        mu=random.gauss(0,25); true=random.gauss(mu,sig)
        y=1.0 if abs(true)<=w else 0.0
        p=Phi((w-mu)/sig)-Phi((-w-mu)/sig)
        bp+=(p-y)**2; b0+=((1 if abs(mu)<=w else 0)-y)**2; base+=y
    base/=30000
    print(f"  lead {L:3d}s: Brier(prob)={bp/30000:.3f}  Brier(point)={b0/30000:.3f}  Brier(climatology)={base*(1-base):.3f}  base-rate={base:.2f}")

print("\n########## G. Charge & lightning ##########")
C1,C2,L0=0.020,0.024,0.05
for I,g in [(0.8,1.0),(0.8,0.6),(0.5,0.8)]:
    print(f"I={I} gust={g} -> Qeq={min(1,C1*I*(0.5+0.5*g)/C2):.2f}, lambda={L0*min(1,C1*I*(0.5+0.5*g)/C2)**2:.4f}/s")
Q=0.0; strikes=0.0; dt=0.1
for k in range(600):
    t=k*dt; I=0.85 if t<45 else 0.85*math.exp(-(t-45)*0.02)
    Q=max(0,min(1,Q+(C1*I-C2*Q)*dt)); strikes+=L0*Q*Q*dt
print(f"expected strikes in a 60s mature storm (gust=.5 -> c1*I factor): {strikes:.2f}")

print("\n########## H. Road drift & limit formula ##########")
K_DEP=0.006
for e in (0.3,0.5,0.7,0.9):
    d=K_DEP*e*120
    print(f"exposure {e}: drift +{d:.2f} per 120s storm -> speed x{1-0.45*d:.2f}; 2 storms -> {min(1,2*d):.2f}")
print("clearing by wheels: 0.004/m -> 125m pass removes 0.50")
def eta(le,v=16.0,drift=0.0,soft=0.0,stops=0):
    return le/(v*(1-0.45*drift)*(1-0.18*soft))+stops*5.0
print(f"3A ring R=1100 perimeter={2*math.pi*1100:.0f} m: clear={eta(2*math.pi*1100):.0f}s, drift .4+soft .6={eta(2*math.pi*1100,drift=.4,soft=.6):.0f}s, 4 stops +20s")
print(f"1.4 ring R=175 perimeter={2*math.pi*175:.0f} m: clear={eta(2*math.pi*175):.0f}s vs existing stormRelay limit=138 s (4 stops)")
def limit(le,stops,expo=0.5,v=16.0):
    # canonical formula in REPORT.md sec 9.3: L/(v_ref*0.80)*(1+0.30*E) + 5*stops + 18
    return math.ceil(le/(v*0.80)*(1+0.30*expo)+stops*5+18)
for le,stops,e in [(1200,3,0.6),(2400,4,0.6),(600,2,0.4)]:
    print(f"limit(route={le}m, stops={stops}, expo={e}) = {limit(le,stops,e)} s")

print("\n########## I. local() evaluation budget per frame (static arithmetic) ##########")
for name,SP in [("std",2400),("hi",5000),("ultra",8000)]:
    salt=round(SP*.50); susp=round(SP*.34); haze=round(SP*.16)
    seeds_ps=salt/3.4+susp/5.2+haze/8.0
    want=seeds_ps/60; tries=want*5+30
    print(f"{name:5s}: seeds/s={seeds_ps:5.0f} want/frame={want:4.1f} worst particle local()/frame~{tries:5.1f}")
print("fixed 1.4 consumers/frame: env 9 (1 advance +5 sun +3 view), rigs 7, samples 9, nav 1, launch 1 -> ~27; total hi ~154")
print("3A adds: arrays 24/site checks amortised + roads 64x2Hz + zones 7x4x1Hz + storm system ~2 -> ~+8/frame (amortised)")
