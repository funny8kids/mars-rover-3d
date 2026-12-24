import math, heapq
exec(open('verify_plan.py').read().split("print('=== petal centres ===')")[0].replace('W_RADIUS = 1150.0','W_RADIUS = 1140.0'))
SPD={'A':22.0,'B':16.0,'C':10.0,'D':8.0}
HW={'A':9.0,'B':6.0,'C':4.0,'D':3.0}
SH={'A':3.0,'B':1.5,'C':1.0,'D':0.5}
# --- road inventory with 3A adjustments ---
inv=[]
def add(cls,name,length): inv.append((cls,name,length))
# existing core grid B 720
add('B','core grid STREETS',720.0)
# C1 ring B
add('B','C1 inner ring',2*math.pi*RING)
# 8 existing connectors B
add('B','core-C1 connectors x8',8*(INTERCHANGE-90))
# C2 C3 A
add('A','C2 mid ring',2*math.pi*R_C2)
add('A','C3 outer ring',2*math.pi*R_C3)
# additive fork ramps 8 B (around 4 stations)
fork=math.sqrt(175**2+205**2-2*175*205*math.cos(math.radians(8)))
add('B','station Y-fork ramps x8',8*fork)
# E/W arterials from r=205 to 960
add('A','E/W arterials (2x755)',2*(960-205))
# N/S arterials inner 205->510, outer 770->960
add('A','N/S arterials (2x(305+190))',2*((510-205)+(960-770)))
# 4 diagonal blades B: 380->510 and 770->960
add('B','diagonal petal blades x4',4*((510-380)+(960-770)))
# 6 loops C
add('C','petal hub loops x6',6*2*math.pi*R_PETAL_LOOP)
# 6 hub spurs C 84
add('C','hub spurs x6',6*84.0)
# 3 laybys C r=193 +-9deg
add('C','old landmark laybys x3',3*math.radians(18)*193.0)
# 5 D trails
add('D','outer landmark trails x5',120+90+125+80+125)
from collections import defaultdict
byc=defaultdict(float)
for c,n,l in inv: byc[c]+=l
print('=== ROAD INVENTORY ===')
for c in 'ABCD':
    print(c,'km',round(byc[c]/1000,2),'paved/graded area m2',round(byc[c]*2*HW[c]))
print('total km',round(sum(byc.values())/1000,2))
for c,n,l in inv: print(f'  {c} {n:32s} {l:8.1f} m')

# graph
adj={}
def ae(a,b,w,cls): adj.setdefault(a,[]).append((b,w,cls)); adj.setdefault(b,[]).append((a,w,cls))
def c1(a): return f'C1@{a%360:.2f}'
def c2(a): return f'C2@{a%360:.2f}'
def c3(a): return f'C3@{a%360:.2f}'
c1_angles=set([270,0,90,180])
for s in (-1,1):
    for sy in (-1,1): c1_angles.add(math.degrees(math.atan2(sy*INTERCHANGE,s*30))%360)
for a in (-90,0,90,180):
    for d in (-8,8): c1_angles.add((a+d)%360)
c1_angles=sorted(c1_angles)
for i,a in enumerate(c1_angles):
    b=c1_angles[(i+1)%len(c1_angles)]
    ae(c1(a),c1(b),math.radians((b-a)%360)*RING,'B')
angs=sorted(set([0,30,90,150,180,210,270,330]))
for ringr,fn in [(R_C2,c2),(R_C3,c3)]:
    for i,a in enumerate(angs):
        b=angs[(i+1)%len(angs)]
        ae(fn(a),fn(b),math.radians((b-a)%360)*ringr,'A')
# core grid + connectors to C1
for sx in (-1,1):
    for sy in (-1,1):
        c=f'grid({sx*30},{sy*30})'
        ae(f'grid({sx*30},{sy*90})',c,60,'B')
        ae(f'grid({sx*30},{sy*90})',c1(math.degrees(math.atan2(sy*INTERCHANGE,sx*30))),INTERCHANGE-90,'B')
        ae(f'grid({sx*90},{sy*30})',c,60,'B')
        ae(f'grid({sx*90},{sy*30})',c1(math.degrees(math.atan2(sy*30,sx*INTERCHANGE))),INTERCHANGE-90,'B')
# middle street segments between the 4 corners (60 m each)
for sy in (-1,1): ae(f'grid(-30,{sy*30})', f'grid(30,{sy*30})', 60, 'B')
for sx in (-1,1): ae(f'grid({sx*30},-30)', f'grid({sx*30},30)', 60, 'B')
# gateways: Y fork from C1@(a+-8) -> GATE@a (r=205) -> ...
for a in (270,0,90,180):
    g=f'G{a}'
    for d in (-8,8): ae(c1(a+d), g, fork,'B')
# E/W arterial G0 -> C2@0 -> C3@0
ae('G0',c2(0),380-205,'A'); ae(c2(0),c3(0),960-380,'A')
ae('G180',c2(180),380-205,'A'); ae(c2(180),c3(180),960-380,'A')
for pid,p in pet.items():
    th=p['deg']%360
    if pid in ('N','S'):
        ae(f'G{th}',c2(th),380-205,'A')
    inner=f'{pid}-in'; outer=f'{pid}-out'; hub=f'{pid}-hub'
    ae(c2(th),inner,(510-380),'B' if pid not in ('N','S') else 'A')
    ae(outer,c3(th),960-770,'B' if pid not in ('N','S') else 'A')
    ae(inner,outer,math.pi*R_PETAL_LOOP,'C')
    ae(inner,hub,84.0,'C')
START='grid(-30,-30)'
def dij(src,time=False):
    dist={src:0.0}; pq=[(0,src)]
    while pq:
        d,u=heapq.heappop(pq)
        if d>dist.get(u,1e18): continue
        for v,w,cls in adj.get(u,[]):
            nd=d+(w/SPD[cls] if time else w)
            if nd<dist.get(v,1e18): dist[v]=nd; heapq.heappush(pq,(nd,v))
    return dist
D=dij(START); T=dij(START,True)
print('\n=== core spawn -> petal hub forecourt ===')
for pid in pet:
    k=f'{pid}-hub'
    print(pid,'dist',round(D[k]),'m  time',round(T[k],1),'s')
print('\n=== hub->hub (m / s) ===')
ids=list(pet)
for i in ids:
    dd=dij(f'{i}-hub'); tt=dij(f'{i}-hub',True)
    print(i,'  '.join(f'{j}:{dd[f"{j}-hub"]:.0f}m/{tt[f"{j}-hub"]:.0f}s' for j in ids))
print('\n=== core -> C3 via N / E / S / W ===')
for a,k in [(270,'N'),(0,'E'),(90,'S'),(180,'W')]:
    print(k,'dist',round(D[c3(a)]),'time',round(T[c3(a)],1))
print('\nring laps: C1',round(2*math.pi*RING/16,1),'s @16 | C2',round(2*math.pi*R_C2/22,1),'s @22 | C3',round(2*math.pi*R_C3/22,1),'s @22')
