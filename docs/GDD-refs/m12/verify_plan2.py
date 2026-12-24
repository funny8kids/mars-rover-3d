import math, heapq
import numpy as np
exec(open('verify_plan.py').read().split("print('=== petal centres ===')")[0])

# ---------- areas via 4 m grid ----------
step=4.0
xs=np.arange(-W_RADIUS+step/2, W_RADIUS, step)
X,Z=np.meshgrid(xs,xs)
R=np.hypot(X,Z)
inside=R<=W_RADIUS
cell=step*step
area_world=inside.sum()*cell
print('world area (grid) km2', round(area_world/1e6,3), 'analytic', round(math.pi*W_RADIUS**2/1e6,3))
area_basin=(R<=260).sum()*cell
print('old basin r260 area km2', round(area_basin/1e6,4), ' (r246:', round((R<=246).sum()*cell/1e6,4),')')
petal_mask=np.zeros_like(inside)
for p in pet.values():
    m=np.hypot(X-p['x'],Z-p['z'])<=p['r']
    petal_mask|=m
    print('petal',p['id'],'area km2', round(m.sum()*cell/1e6,4),'overlap with others?', int((m & (petal_mask & ~m)).sum()))
print('petals union km2', round(petal_mask.sum()*cell/1e6,4))
# biome by angle, and exclude petals? report raw sector + net of petals
TH=np.degrees(np.arctan2(Z,X))%360
core = R<=260
rift = (~core) & (TH>=15) & (TH<135)
dune = (~core) & (TH>=195) & (TH<315)
playa = (~core) & (~rift) & (~dune)
for nm,m in [('rift',rift),('dune',dune),('playa',playa)]:
    net=m & ~petal_mask
    print('biome',nm,'raw km2',round(m.sum()*cell/1e6,3),'net of petals',round(net.sum()*cell/1e6,3),'petals inside',round((m&petal_mask).sum()*cell/1e6,3))
print('unclassified (core) km2', round(core.sum()*cell/1e6,3))
print('check sum', round((core|petal_mask|rift|dune|playa).sum()*cell/area_world,4))

# ---------- chunk stats ----------
chunks=[]
for cx in range(-4,5):
    for cz in range(-4,5):
        x0=-1152+cx*256; z0=-1152+cz*256
        # chunk centre & nearest/farthest distance to origin
        # does the chunk intersect disc radius 1150?
        # clamp origin to chunk box
        nx=min(max(0,x0),x0+256); nz=min(max(0,z0),z0+256)
        if math.hypot(nx,nz)<=W_RADIUS:
            chunks.append((cx,cz,round(math.hypot(nx,nz),1)))
print('\nchunks total 9x9=81; intersect world disc:',len(chunks))
# chunk counts by ring distance bands using centre distance
def chunk_band(cx,cz):
    ccx=-1152+cx*256+128; ccz=-1152+cz*256+128
    return math.hypot(ccx,ccz)
bands={'core':0,'inner(<=512)':0,'mid(512-900)':0,'outer(900-1300)':0}
for cx,cz,_ in chunks:
    d=chunk_band(cx,cz)
    if abs(cx+0.5)<=1.5 and abs(cz+0.5)<=1.5: bands['core']+=1
    elif d<=512: bands['inner(<=512)']+=1
    elif d<=900: bands['mid(512-900)']+=1
    else: bands['outer(900-1300)']+=1
print('chunk bands',bands)
# LOD vertex budgets
def verts(seg): return (seg+1)**2
for name,seg in [('L0 1.07m(256 -> 239)',239),('L1 2.14m(120)',120),('L2 4.29m(60)',60),('L3 8.57m(30)',30)]:
    print(name,'verts/chunk',verts(seg),'tris',2*seg*seg)
# resident: core basin uses existing 364-seg 570m sheet: 365^2
print('existing core mesh verts',365**2,'tris',2*364*364,'(clipped visible tris 96800 per comments)')
# assume 3x3 L1 around player (9 chunks), 5x5.. L2
print('3x3 L1 verts', 9*verts(120), 'tris', 9*2*120*120)
print('outer remaining ~', len(chunks)-9, 'chunks')
print('if all remaining L2:', (len(chunks)-9)*verts(60),'verts', (len(chunks)-9)*2*60*60,'tris')
print('if all remaining L3:', (len(chunks)-9)*verts(30),'verts', (len(chunks)-9)*2*30*30,'tris')

# ---------- graph & travel times ----------
adj={}
def ae(a,b,w):
    adj.setdefault(a,[]).append((b,w)); adj.setdefault(b,[]).append((a,w))
def c1id(a): return f'C1@{a%360:.2f}'
def c2id(a): return f'C2@{a%360:.2f}'
def c3id(a): return f'C3@{a%360:.2f}'
# C1 nodes
c1_angles=set([270,0,90,180])
for s in (-1,1):
    for sy in (-1,1):
        c1_angles.add(math.degrees(math.atan2(sy*INTERCHANGE, s*30))%360)
c1_angles=sorted(c1_angles)
for i,a in enumerate(c1_angles):
    b=c1_angles[(i+1)%len(c1_angles)]
    ae(c1id(a),c1id(b),math.radians((b-a)%360)*RING)
# C2 & C3 nodes at 8 angles
angs=sorted(set([0,30,90,150,180,210,270,330]))
for ringr,fn in [(R_C2,c2id),(R_C3,c3id)]:
    for i,a in enumerate(angs):
        b=angs[(i+1)%len(angs)]
        ae(fn(a),fn(b),math.radians((b-a)%360)*ringr)
# core grid: 4 corners + 8 lane ends
for sx in (-1,1):
    for sy in (-1,1):
        c=f'grid({sx*30},{sy*30})'
        ae(f'grid({sx*30},{sy*90})', c, 60)   # vertical street x=sx*30 from z=sy*30 to sy*90
        ae(f'grid({sx*30},{sy*90})', c1id(math.degrees(math.atan2(sy*INTERCHANGE, sx*30))), INTERCHANGE-90)
        ae(f'grid({sx*90},{sy*30})', c, 60)   # horizontal street z=sy*30 from x=sx*30 to sx*90
        ae(f'grid({sx*90},{sy*30})', c1id(math.degrees(math.atan2(sy*30, sx*INTERCHANGE))), INTERCHANGE-90)
# cardinal arterials
# E/W: C1@0 -> C2@0 -> C3@0 ; C1@180 -> C2@180 -> C3@180
ae(c1id(0), c2id(0), R_C2-RING); ae(c2id(0), c3id(0), R_C3-R_C2)
ae(c1id(180), c2id(180), R_C2-RING); ae(c2id(180), c3id(180), R_C3-R_C2)
# petals: for each petal angle th (deg):
# C1 station at th (only for N/S at 270/90; for diagonals there is no C1 station) -> actually N/S: C1@270->C2@270; diagonals: C2@angle only
for pid,p in pet.items():
    th=p['deg']%360
    if pid in ('N','S'):
        ae(c1id(th), c2id(th), R_C2-RING)
    # inner blade C2@th -> inner point; inner point = global radius 510 along th
    inner_id=f'{pid}-ring-in'; outer_id=f'{pid}-ring-out'
    ae(c2id(th), inner_id, (R_PETAL-R_PETAL_LOOP)-R_C2)
    ae(outer_id, c3id(th), R_C3-(R_PETAL+R_PETAL_LOOP))
    # petal ring splits into two arcs between inner point (bearing th) and outer point (th+180 from centre)
    ae(inner_id, outer_id, math.pi*R_PETAL_LOOP)  # half circumference each way
# start node: old spawn at (-22,-33.6) on south street z=-30; connect to grid(-30,-30)? approximate: attach to grid(-30,-30) with 8 m
START='grid(-30,-30)'
# note grid(-30,-30) reachable along south street from (-90,-30)? connections: grid(-30,-30) to grid(-90,-30) exists via loop sx=-1,sy=-1: grid(-90,-30) -> grid(-30,-30) =60 yes.
def dijkstra(src):
    dist={src:0}; pq=[(0,src)]
    while pq:
        d,u=heapq.heappop(pq)
        if d>dist.get(u,1e18): continue
        for v,w in adj.get(u,[]):
            nd=d+w
            if nd<dist.get(v,1e18):
                dist[v]=nd; heapq.heappush(pq,(nd,v))
    return dist
d=dijkstra(START)
print('\n=== road distances from old core spawn corner (-30,-30) to petal hub aprons (ring inner point) ===')
for pid,p in pet.items():
    k=f'{pid}-ring-in'
    print(pid, 'route m=', round(d.get(k,float("nan")),1), ' cruise@16m/s s=', round(d.get(k,float("nan"))/16,1), ' @22m/s s=', round(d.get(k,float("nan"))/22,1))
for a in (0,30,90,150,180,210,270,330):
    print('C3@',a,'dist',round(d.get(c3id(a)),1))
# petal to petal distances
print('\n=== petal hub apron pair distances (m) ===')
ids=[p['id'] for p in pet.values()]
for i in ids:
    row=[]
    for j in ids:
        # shortest between inner points
        dd=dijkstra(f'{i}-ring-in')
        row.append(round(dd[f'{j}-ring-in']))
    print(i,row)
# full C3 lap length & speed
print('\nC3 lap length', round(2*math.pi*R_C3), 'at 22 m/s', round(2*math.pi*R_C3/22), 's; C2 lap', round(2*math.pi*R_C2), round(2*math.pi*R_C2/20), 's; C1 lap', round(2*math.pi*RING), round(2*math.pi*RING/16),'s')
print('petal loop lap', round(2*math.pi*R_PETAL_LOOP), 'm, at 10 m/s', round(2*math.pi*R_PETAL_LOOP/10),'s')

# ---------- sightlines: hub to landmarks & hubs straight-line ----------
lm=[]
for row in LANDMARKS:
    lid,sid,cn,en,where,x,z,rr,top,asset=row
    lm.append(dict(id=lid,sid=sid,cn=cn,en=en,where=where,x=x,z=z,top=top,r=rr))
print('\n=== from each petal hub centre: landmarks within 500 m / 800 m straight-line ===')
for pid,p in pet.items():
    near500=[]; near800=[]
    for l in lm:
        dd=math.hypot(l['x']-p['x'], l['z']-p['z'])
        if dd<=500: near500.append((l['id'],round(dd)))
        if dd<=800: near800.append((l['id'],round(dd)))
    others=[(q['id'], round(math.hypot(q['x']-p['x'], q['z']-p['z']))) for q in pet.values() if q['id']!=pid]
    print(pid,'<=500:',near500,' <=800:',near800,' hubs:',sorted(others,key=lambda t:t[1])[:2])
# from points on C3 every 30 deg: nearest landmark distance
print('\n=== C3 ring: nearest landmark distance at 30deg samples ===')
for a in range(0,360,30):
    x=R_C3*math.cos(math.radians(a)); z=R_C3*math.sin(math.radians(a))
    dl=min((math.hypot(l['x']-x,l['z']-z),l['id']) for l in lm)
    print(a, round(dl[0]), dl[1])
