import math, itertools, json

# ---- transcribed from src/config.js (ZONES, START) ----
Z = {
 'hub':(0,0),'launch':(-60,-60),'habitat':(-60,60),'industry':(60,60),
 'comms':(60,-60),'science':(0,60),'motor':(0,-60),
 'watch':(-16,-17),'night':(60,0),'storm':(-60,0),'roadster':(100,-8),
}
DISTRICTS = ['launch','habitat','industry','comms','science','motor']
START=(-22,-33.6)
LEAK=(86,44)
# sample anchors [x,z] from props.js:2498-2500 with onVerge (props.js:2611-2612)
def onVerge(v):
    off=abs(v)-30
    return math.copysign(20 if off<0 else 40, v) if abs(off)<10 else v
raw=[[86,60],[-80,66],[95,-30],[-30,95],[35,-92],[-90,-35],[-46,-86],[-100,14],[44,92]]
anchors=[]
for x,z in raw:
    nx = onVerge(x) if abs(z)>90 else x
    nz = onVerge(z) if abs(x)>90 else z
    anchors.append((nx,nz))
SITES=[(0,-175),(175,0),(0,175),(-175,0)]
PODS=[(154,-154),(154,154),(-154,154),(-154,-154)]
LANDMARKS=[(-126,-126),(126,-126),(126,126)]
DEPOTS={'A':(16,-34),'B':(34,10),'C':(14,34),'D':(-26,0)}
def d(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
def pathlen(pts,start=None):
    p = ([start] if start else []) + list(pts)
    return sum(d(p[i],p[i+1]) for i in range(len(p)-1))

print("== sample anchors after onVerge ==", anchors)

# greedy district order (main.js:490 targetRig: first launch, then nearest)
cur=Z['launch']; order=['launch']; dist=d(START,Z['launch'])
rem=set(DISTRICTS)-{'launch'}
while rem:
    nxt=min(rem,key=lambda k:d(cur,Z[k]))
    dist+=d(cur,Z[nxt]); order.append(nxt); cur=Z[nxt]; rem.remove(nxt)
print("greedy district order:",order,"dist=%.1f m"%dist,"legs:",[round(d((Z[order[i-1]] if i else START),Z[k]),1) for i,k in enumerate(order)])

best=(1e9,None)
for perm in itertools.permutations(DISTRICTS):
    L=d(START,Z[perm[0]])+sum(d(Z[perm[i]],Z[perm[i+1]]) for i in range(5))
    if L<best[0]: best=(L,perm)
print("optimal district TSPL dist=%.1f m order=%s"%(best[0],best[1]))
print("min leg / max leg / mean leg:", round(min(d(START,Z[k]) for k in DISTRICTS),1), round(max(d(Z[a],Z[b]) for a in DISTRICTS for b in DISTRICTS if a!=b),1))

# --- post-district: leak, 4 samples (of 6 visible), watch ---
visible=anchors[:6]
def route_len(seq,start):
    return sum(d(start if i==0 else seq[i-1], p) for i,p in enumerate(seq))
bestc=(1e9,None)
for combo in itertools.combinations(range(6),4):
    pts=[visible[i] for i in combo]
    for perm in itertools.permutations(pts):
        # start from whichever district is last in optimal district route, to leak, samples, watch
        seq=[LEAK]+list(perm)+[Z['watch']]
        L=d(Z[best[1][-1]],LEAK)+route_len(seq[1:],LEAK)+sum(0 for _ in [])
        L=d(Z[best[1][-1]],LEAK)+sum(d(a,b) for a,b in zip([LEAK]+list(perm), list(perm)+[Z['watch']]))
        if L<bestc[0]: bestc=(L,combo,perm)
print("after districts (from %s): optimal leak->4 samples->watch = %.1f m"%(best[1][-1],bestc[0]), "samples:",bestc[2])
# optimistic total route
TOT=best[0]+bestc[0]
print("optimistic campaign route total (straight-line; no road/building detour) = %.1f m"%TOT)
print("min standing time at 6 links: %.1f s"%(6*3.4))

# --- courses / par speeds ---
courses=[
 ('station loop',[23,34,50],(-33,-27),[[-33,5],[-31,28],[2,30],[29,28],[30,-6],[28,-32],[3,-34],[-31,-34]]),
 ('sunset sprint',[32,45,68],(-80,30),[[-46,30],[-12,30],[27,30],[30,0],[30,-34],[30,-66],[47,-88],[66,-66],[78,-46],[87,-30],[54,-30],[18,-33],[-24,-34],[-65,-33]]),
 ('midnight run',[46,65,95],(28,82),[[30,50],[30,30],[57,30],[85,25],[78,14],[83,-2],[85,-30],[52,-30],[27,-33],[-2,-34],[-33,-34],[-33,0],[-33,30],[-32,62],[-23,86],[1,84],[28,84]]),
]
for name,par,st,path in courses:
    L=pathlen(path,st)
    print("%-14s gates=%2d path=%6.1f m  par=%s  needed avg speed gold/silver/bronze = %s m/s"%(name,len(path),L,par,[round(L/p,1) for p in par]))
RING=175
Lcirc=2*math.pi*RING
print("circuit: 32 gates on R=175 circle, circumference=%.1f m, par [58,79,115] -> gold %.1f m/s, bronze %.1f m/s"%(Lcirc,Lcirc/58,Lcirc/115))
# rescue route: PODS.flatMap((p,i)=>[p,SITES[(i+1)%4]])
rescue=[]
for i,p in enumerate(PODS):
    rescue += [p, SITES[(i+1)%4]]
Lres=pathlen(rescue,SITES[0])
print("rescue: 8 legs, start at S0, route length=%.1f m; limit 150s +12s x3 = 186s cap; avg speed needed=%.1f m/s"%(Lres,Lres/186))
# freight
freights=[
 ('rain',95,(-67,30),[(8,79),(50,85),(-54,64)]),
 ('night mail',108,(28,-82),[(53,-76),(-2,-44),(-64,-42),(-54,64)]),
 ('gyro',125,(-75,30),[(-64,-42),(53,-76),(86,44),(8,79),(-16,-17)]),
 ('mine haul',112,(0,-175),[(0,175),(34,10),(16,-34)]),
 ('storm relay',138,(0,-175),[(175,0),(0,175),(-175,0),(0,-175)]),
]
for name,lim,st,stops in freights:
    L=pathlen(stops,st)
    print("%-12s stops=%d dist=%6.1f m limit=%3d s (+%.1fs holds) -> %.1f m/s required"%(name,len(stops),L,lim,len(stops)*1.4,L/(lim-len(stops)*1.4)))

# --- nightshift payouts ---
print("\n== nightshift depot matrix (m) ==")
for a in 'ABCD':
    print(a, [round(d(DEPOTS[a],DEPOTS[b]),1) for b in 'ABCD'])
# offer base range at start
print("offer base = distance + (to==previous?20:65) + (new?30:0); bonus=[85,60,110]+min(5,chain)*25")
print("base range: min %d max %d; bonus first chain: 60..110, max chain(>=5): 185..235"%(31+20+0, 68+65+30))
print("QA: 22 orders / 128 s = %.2f s/order; 3799/22=%.1f PT/order; %.1f PT/s"%(128/22,3799/22,3799/128))

# --- freight scores from QA times ---
print("\n== freight score formula: ceil((limit-t)*10 + integrity*12) ==")
for name,t,lim in [('delivery1',25.5,95),('delivery2',32.8,108),('delivery3',56.3,125)]:
    print(name,"t=%.1f -> score at 100%% integrity = %d PT; rate %.1f PT/s"%(t,math.ceil((lim-t)*10+1200),math.ceil((lim-t)*10+1200)/t))
# rescue score max/min
print("rescue per drone = 250 + health*2 (health 100 -> 450; 0 -> 250); plus (limit-time)*6 time bonus at finish")

# ---電池 ---
print("\n== battery economy ==")
for speed,eng,label in [(0,0,'idle'),(15,1,'full throttle 15 m/s'),(28,1,'full throttle 28 m/s'),(32,1,'rover top 32 m/s'),(38,1,'truck top 38 m/s')]:
    use=0.00055+0.004*eng+0.00009*speed
    print("%-22s drain=%.5f/s -> full->0 in %.0f s; with industry x0.5 -> %.0f s"%(label,use,1/use if use else 0, 1/(use*0.5)))
print("hub charge 0.155/s -> 0->100%% in %.1f s; outer pad day 0.14/s -> %.1f s; night 0.05/s -> %.1f s"%(1/0.155,1/0.14,1/0.05))
print("link: 3.4 s hold, drain 0.012/s = %.4f battery; min battery to link %.2f"%(3.4*0.012,0.08))
print("boost: drain 1/3 per s (motor 1/4.5=%.3f); recharge idle .075/s (%.1f s full), drift .30/s (%.1f s full), habitat drift .60/s (%.1f s full)"%(1/4.5,1/.075,1/.3,1/.6))
print("time for 1 s boost recovered: idle %.2f s; drift %.2f s; habitat drift %.2f s; motor boost 1 s costs %.2f s drift"%(0.333/.075,0.333/.3,0.333/.6,0.222/.3))
# storm cycle
print("\n== storm cycle ==")
print("calm 140-230 s, watch 42 s, peak 26 s, aftermath 55 s; lead crosses 300m island in ~14 s")
print("worst wait after campaign for a natural front = 230+42 = %d s (plus crossing)"%(230+42))
# launch
print("\n== launch ==")
print("screen RUN_TIME=176 s; campaign autopilot total 280 s -> launch share %.1f%%, pre-launch playable %.0f s"%(176/280*100,280-176))
print("dusk gate dayT=0.7556; start dayT=0.313; 104 s of play advances 104/300=%.3f -> %.3f; shortfall=%.3f cycle = %.0f s"%(104/300,0.313+104/300,0.7556-(0.313+104/300),(0.7556-(0.313+104/300))*300))
