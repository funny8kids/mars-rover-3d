import math, heapq, json
import numpy as np

# ---------- constants mirrored from repo ----------
RING = 175.0
LANES = [-30.0, 30.0]
STREET_HW = 6.0
PAVEMENT = 1.5
SETBACK = 4.0
INTERCHANGE = math.sqrt(RING*RING - LANES[0]**2)

# ---------- proposed 3A world plan ----------
W_RADIUS = 1140.0
W_RIM = 1180.0
W_TERRAIN = 2304.0
CHUNK = 256.0
DATUM = 0.55

R_C2 = 380.0
R_C3 = 960.0
R_PETAL = 640.0
R_PETAL_DIST = 220.0
R_PETAL_LOOP = 130.0
HW_A, HW_B, HW_C, HW_D = 9.0, 6.0, 4.0, 3.0
SH_A, SH_B, SH_C, SH_D = 3.0, 1.5, 1.0, 0.5
SB_A, SB_B, SB_C, SB_D = 6.0, 4.0, 3.0, 2.0

PETALS = [
  ('N',  -90, 0.0, '静默台地', 'Silent Ridge',      '北', '科研/天文'),
  ('NE', -30, 0.0, '机修谷',   'Rig Hollow',        '东北', '载具/回收'),
  ('SE',  30, 0.0, '东港',     'Eastport',          '东南', '星港/物流'),
  ('S',   90, 0.0, '深井',     'Deepwell',          '南', '采矿/重工'),
  ('SW', 150, 0.0, '霜谷',     'Frostvale',         '西南', '冰矿/农业'),
  ('NW', 210, 0.0, '花城',     'Garden Terrace',    '西北', '居住/市集'),
]
pet = {}
for pid, deg, _, cn, en, cn_dir, theme in PETALS:
    th = math.radians(deg)
    pet[pid] = dict(id=pid, deg=deg, th=th, x=R_PETAL*math.cos(th), z=R_PETAL*math.sin(th),
                    r=R_PETAL_DIST, cn=cn, en=en, dir=cn_dir, theme=theme)

# roads: represent as list of (name, cls, hw, kind, geom)
# kind: 'seg' (ax,az,bx,bz), 'ring' (cx,cz,r)
roads = []
def seg(name, cls, hw, a, b):
    roads.append(dict(name=name, cls=cls, hw=hw, kind='seg', a=a, b=b, len=math.hypot(b[0]-a[0], b[1]-a[1])))
def ring(name, cls, hw, c, r):
    roads.append(dict(name=name, cls=cls, hw=hw, kind='ring', c=c, r=r, len=2*math.pi*r))

# existing core grid (STREETS)
seg('west-avenue', 'B', 6, (-30,-90), (-30,90))
seg('east-avenue', 'B', 6, ( 30,-90), ( 30, 90))
seg('south-street', 'B', 6, (-90,-30), ( 90,-30))
seg('north-street', 'B', 6, (-90, 30), ( 90, 30))
# existing C1 ring
ring('C1-inner', 'B', 6, (0,0), RING)
# existing 8 connectors from grid ends to C1 (lanes +-30)
for s in (-1,1):
    for ax in ('x','z'):
        if ax=='x':
            a=(s*30, -INTERCHANGE) if s<0 else (s*30, INTERCHANGE)
            # connector along x=+-30 from |z|=90 to INTERCHANGE, both ends
            seg(f'conn-x{s}', 'B', 6, (s*30, -90), (s*30, -INTERCHANGE))
            seg(f'conn-x{s}b','B', 6, (s*30,  90), (s*30,  INTERCHANGE))
        else:
            seg(f'conn-z{s}', 'B', 6, (-90, s*30), (-INTERCHANGE, s*30))
            seg(f'conn-z{s}b','B', 6, ( 90, s*30), ( INTERCHANGE, s*30))
# C2 / C3 rings
ring('C2-mid',   'A', HW_A, (0,0), R_C2)
ring('C3-outer', 'A', HW_A, (0,0), R_C3)
# 4 cardinal arterials
# E/W full 175 -> 960
seg('E-arterial-1','A',HW_A,(RING,0),(R_C3,0))
seg('W-arterial-1','A',HW_A,(-RING,0),(-R_C3,0))
# N/S: inner part 175->510 (passes C2 at 380, petal inner gate 420, reaches ring inner point 510)
#      outer part 770->960
seg('N-arterial-in','A',HW_A,(0,-RING),(0,-(R_PETAL-R_PETAL_LOOP)))
seg('N-arterial-out','A',HW_A,(0,-(R_PETAL+R_PETAL_LOOP)),(0,-R_C3))
seg('S-arterial-in','A',HW_A,(0, RING),(0, R_PETAL-R_PETAL_LOOP))
seg('S-arterial-out','A',HW_A,(0, R_PETAL+R_PETAL_LOOP),(0, R_C3))
# 4 diagonal petal blades: C2 (380) -> ring inner point (510) ; ring outer (770) -> C3 (960)
for pid in ('NE','SE','SW','NW'):
    p=pet[pid]; ux,uz=math.cos(p['th']),math.sin(p['th'])
    seg(f'{pid}-blade-in','B',HW_B,(R_C2*ux,R_C2*uz),((R_PETAL-R_PETAL_LOOP)*ux,(R_PETAL-R_PETAL_LOOP)*uz))
    seg(f'{pid}-blade-out','B',HW_B,((R_PETAL+R_PETAL_LOOP)*ux,(R_PETAL+R_PETAL_LOOP)*uz),(R_C3*ux,R_C3*uz))
# 6 petal rings
for pid,p in pet.items():
    ring(f'{pid}-loop','C',HW_C,(p['x'],p['z']),R_PETAL_LOOP)

# ---------- geometry helpers ----------
def dist_pt_seg(x,z,a,b):
    dx,dz=b[0]-a[0],b[1]-a[1]
    t=max(0.0,min(1.0,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz or 1)))
    return math.hypot(x-(a[0]+dx*t), z-(a[1]+dz*t))

def road_dist(x,z,road=None):
    def one(r):
        if r['kind']=='seg': return dist_pt_seg(x,z,r['a'],r['b'])
        return abs(math.hypot(x-r['c'][0], z-r['c'][1]) - r['r'])
    if road is not None: return one(road)
    return min(one(r) for r in roads)

def frontierRoute(x,z):
    X,Z=abs(x),abs(z)
    along=max(X,Z); across=abs(min(X,Z)-LANES[1])
    d=min(abs(math.hypot(x,z)-RING), math.hypot(across, max(0.0,90-along, along-INTERCHANGE)))
    # smoothstep(4.98,6.24,d)
    t=max(0.0,min(1.0,(d-4.98)/(6.24-4.98)))
    return 1 - t*t*(3-2*t)

# ---------- landmarks ----------
LANDMARKS = [
 ('L01','WX','风暴观测阵列','Weather array','旧核',-126,-126,6,16,'existing comm_dish'),
 ('L02','OR','轨道观测台','Orbital observatory','旧核',126,-126,7,13,'existing telescope'),
 ('L03','CR','货运吊装场','Cargo gantry','旧核',126,126,8,15,'existing overhead_crane'),
 ('L04','N-A','大静默阵','The Quiet Array','N',170,-640,8,22,'new dish-field'),
 ('L05','N-B','深空钟','Deep Space Clock','N',-170,-640,6,18,'new clock pylon'),
 ('L06','NE-A','千轮冢','Wheel Graveyard','NE',639.3,-172.8,8,14,'new stacked wheels'),
 ('L07','NE-B','总装龙门','Assembly Gantry','NE',469.3,-467.2,8,18,'existing gantry_service'),
 ('L08','SE-A','货柜山','Container Mountain','SE',639.3,172.8,9,16,'new container stack'),
 ('L09','SE-B','风车列','Wind Row','SE',469.3,467.2,8,26,'solar/wind kit'),
 ('L10','S-A','一号井架','Headframe No.1','S',170,640,8,30,'new headframe'),
 ('L11','S-B','尾矿坝','Tailings Dam','S',-170,640,9,12,'terrain feature'),
 ('L12','SW-A','霜谷冰塔','Frost Spire','SW',-639.3,172.8,7,24,'new ice tower'),
 ('L13','SW-B','温室穹顶','Greenhouse Dome','SW',-469.3,467.2,9,16,'existing greenhouse'),
 ('L14','NW-A','余晖钟楼','Afterglow Bell Tower','NW',-639.3,-172.8,6,28,'new tower'),
 ('L15','NW-B','悬空花园','Hanging Garden','NW',-469.3,-467.2,9,14,'new sky garden'),
 ('L16','RF-1','赤峡之眼','Eye of the Rift','rift',1080*math.cos(math.radians(75)),1080*math.sin(math.radians(75)),8,20,'new arch/ring'),
 ('L17','RF-2','风蚀拱门','Wind Arch','rift',1050*math.cos(math.radians(45)),1050*math.sin(math.radians(45)),10,24,'rock arch'),
 ('L18','DS-1','沙海航标','Dune Beacon','dune',1085*math.cos(math.radians(240)),1085*math.sin(math.radians(240)),6,26,'new beacon mast'),
 ('L19','DS-2','坠落的探针','Fallen Probe','dune',1040*math.cos(math.radians(300)),1040*math.sin(math.radians(300)),9,10,'new wreck'),
 ('L20','PL-1','盐壳镜湖','Salt Mirror','playa',1085*math.cos(math.radians(180)),1085*math.sin(math.radians(180)),10,6,'terrain feature'),
]

def biome_of(x,z):
    r=math.hypot(x,z); th=math.degrees(math.atan2(z,x))%360
    if r<=W_RADIUS and any(math.hypot(x-p['x'],z-p['z'])<=p['r'] for p in pet.values()):
        return 'petal'
    if 15<=th<135: return 'rift'
    if 195<=th<315: return 'dune'
    return 'playa'

print('=== petal centres ===')
for p in pet.values():
    print(p['id'], round(p['x'],2), round(p['z'],2), 'r=', round(math.hypot(p['x'],p['z']),2))

print('\n=== landmark clearance to nearest road centreline (road half-width + shoulder) ===')
for row in LANDMARKS:
    lid,sid,cn,en,where,x,z,rr,top,asset=row
    d=road_dist(x,z)
    # find nearest road
    nr=min(roads,key=lambda r: road_dist(x,z,r))
    nd=road_dist(x,z,nr)
    # also existing frontierRoute at old landmarks
    fr = frontierRoute(x,z) if where=='旧核' else None
    print(f"{lid:4s} {sid:5s} ({x:8.1f},{z:8.1f}) r={math.hypot(x,z):7.1f} where={where:6s} dRoad={d:6.1f} hw+sh={nr['hw']+ (SH_A if nr['cls']=='A' else SH_B if nr['cls']=='B' else SH_C):4.1f} nearest={nr['name']:14s} free={d-nr['hw']-(SH_A if nr['cls']=='A' else SH_B if nr['cls']=='B' else SH_C)-rr:6.1f} fr={fr}")

print('\n=== existing frontier facts ===')
for name,(x,z) in [('WX',(-126,-126)),('OR',(126,-126)),('CR',(126,126)),('POD1',(154,-154)),('POD4',(-154,154)),('SITE-N',(0,-175)),('SITE-E',(175,0))]:
    print(name,'r=',round(math.hypot(x,z),2),'frontierRoute=',round(frontierRoute(x,z),3),'distC1=',round(abs(math.hypot(x,z)-175),2))

print('\n=== landmark pairwise nearest neighbour ===')
pts=[(r[0],r[5],r[6]) for r in LANDMARKS]
mins=[]
for i,(a,x,z) in enumerate(pts):
    dmin=min(math.hypot(x-bx,z-bz) for j,(b,bx,bz) in enumerate(pts) if i!=j)
    mins.append((a,round(dmin,1)))
print(mins)

print('\n=== road totals by class ===')
for cls in ('A','B','C'):
    L=sum(r['len'] for r in roads if r['cls']==cls)
    print(cls,'length m=',round(L,1),'km=',round(L/1000,2))
print('total roads km=',round(sum(r['len'] for r in roads)/1000,2))
# area by class (hw*2)
for cls in ('A','B','C'):
    hw={'A':HW_A,'B':HW_B,'C':HW_C}[cls]
    L=sum(r['len'] for r in roads if r['cls']==cls)
    print(cls,'paved area m2=',round(L*2*hw))

# ---------- graph shortest paths from old core north exit to petal loops ----------
# build graph nodes at junctions with arc positions on rings
def ringpts(name, angles_deg):
    r=next(rr for rr in roads if rr['name']==name)
    return [(name,deg) for deg in angles_deg]

# explicit adjacency with metric lengths: we'll build a graph by connecting ring arcs between consecutive sorted junctions
adj={}
def add_edge(a,b,w):
    adj.setdefault(a,[]).append((b,w)); adj.setdefault(b,[]).append((a,w))

# define junction node id -> (x,z) and attach ring nodes with angle
nodes={}
def node(nid,x,z):
    nodes[nid]=(x,z); adj.setdefault(nid,[])

# core: start at north street centre (0,30)? spawn is (-22,-33.6). Use old hub centre via (0,30)? Use (0,-30) south? Let's define start at old plaza north gate (0,-30)? Actually plaza is pedestrian; use intersection (30,-30)? Simpler: start at core centre (0,0)? no road there. Use (0,-30) on north street? STREETS north-street is z=30 from -90..90; south-street z=-30. Spawn at (-22,-33.6) near (-22,-30) south street. Use node core_start=(-22,-30) on south-street.
# We'll simplify: graph nodes at:
#  - grid corner (30,-30) and lane starts (30,-90), (30,-172.4) etc
#  - C1: 8 connector endpoints + 4 stations (angles -90,0,90,180) + 4 cardinal gate starts are those stations (N/E/S/W = -90,0,90,180)
#  - C2: cardinal crossings at 0,90,180,270 and petal bearings -30,30,150,210 (N/S coincide 270/90)
#  - C3: same 8 angles
#  - petal loops: inner point at bearing deg, outer point at bearing deg+180 relative to centre -> on global ring radius 510 and 770 along petal bearing.
# Add C1 ring nodes at angles: connectors at atan2(±INTERCHANGE? ...) ; stations at -90,0,90,180
c1_angles = set([-90,0,90,180])
for s in (-1,1):
    for sy in (-1,1):
        c1_angles.add(math.degrees(math.atan2(sy*INTERCHANGE, s*30))%360)
c1_angles=sorted(c1_angles)
print('\nC1 junction angles', [round(a,1) for a in c1_angles])
for a in c1_angles:
    node(f'C1@{a:.2f}', RING*math.cos(math.radians(a)), RING*math.sin(math.radians(a)))
for i,a in enumerate(c1_angles):
    b=c1_angles[(i+1)%len(c1_angles)]
    arc=(b-a)%360
    add_edge_w=math.radians(arc)*RING
    add_edge(f'C1@{a:.2f}', f'C1@{b:.2f}', add_edge_w)

c2_angles=sorted([-90,-30,30,90,150,180,210,0])  # include 0,180 for E/W arterials
c2_angles=sorted(set([a%360 for a in c2_angles]))
print('C2 angles', c2_angles)
for a in c2_angles: node(f'C2@{a}', R_C2*math.cos(math.radians(a)), R_C2*math.sin(math.radians(a)))
for i,a in enumerate(c2_angles):
    b=c2_angles[(i+1)%len(c2_angles)]
    add_edge(f'C2@{a}', f'C2@{b}', math.radians((b-a)%360)*R_C2)
c3_angles=c2_angles[:]
for a in c3_angles: node(f'C3@{a}', R_C3*math.cos(math.radians(a)), R_C3*math.sin(math.radians(a)))
for i,a in enumerate(c3_angles):
    b=c3_angles[(i+1)%len(c3_angles)]
    add_edge(f'C3@{a}', f'C3@{b}', math.radians((b-a)%360)*R_C3)

# core grid nodes and connectors: connect (30,-90) to C1 connector end etc.
# build connector endpoints on C1: angle of (s*30, sy*INTERCHANGE)
for s in (-1,1):
    for sy in (-1,1):
        # point on C1 at (s*30, sy*INTERCHANGE)
        ang=math.degrees(math.atan2(sy*INTERCHANGE, s*30))%360
        # lane end (s*30, sy*90) and grid corner nodes
        node(f'laneN_{s}_{sy}', s*30, sy*90)
        node(f'corner_{s}_{sy}', s*30, sy*30)
        add_edge(f'corner_{s}_{sy}', f'laneN_{s}_{sy}', 60.0)
        add_edge(f'laneN_{s}_{sy}', f'C1@{ang:.2f}', INTERCHANGE-90)
        # horizontal counterpart: (sx*90, s*30) -> (sx*INTERCHANGE, s*30)
        add_edge(f'laneE_{sx}', ...) if False else None
for sx in (-1,1):
    for s in (-1,1):
        ang=math.degrees(math.atan2(s*30, sx*INTERCHANGE))%360
        node(f'laneE_{sx}_{s}', sx*90, s*30)
        node(f'cornerE_{sx}_{s}', sx*30, s*30)  # same as corner_s_sx? careful
        add_edge(f'laneE_{sx}_{s}', f'C1@{ang:.2f}', INTERCHANGE-90)
# grid intersections (sx*30, sy*30) are shared corners: rename carefully
# Actually rebuild simple: grid street z=+-30 and x=+-30 intersections at (+-30,+-30).
# Our corner_{s}_{sy} = (s*30, sy*30) covers all 4. Connect horizontal lane ends to corners.
for sy in (-1,1):
    for sx in (-1,1):
        add_edge(f'corner_{sx}_{sy}', f'laneE_{sx}_{sy}', 60.0) if False else None
# connect laneE nodes to corners:
for sx in (-1,1):
    for sy in (-1,1):
        # laneE_{sx}_{sy} lies at (sx*90, sy*30); nearest corner is (sx*30, sy*30)
        add_edge(f'laneE_{sx}_{sy}', f'corner_{sx}_{sy}', 60.0)
# add core start node on south street z=-30 between x=-90..90: attach to corner(-1,-1)? use interpolation: split edge
# simpler: start node at (-30,-30) corner = corner_-1_-1; but actual spawn -22,-33.6 -> use corner(-1,-1) as proxy
START='corner_-1_-1'

# radial edges C1 station -> C2 -> petal inner point -> ... -> C3
# N: C1@270 (aka -90 -> 270) -> C2@270 -> inner ring point -> petal loop arc -> outer -> C3@270
# Note C2 angles list uses 0..360; C1 uses negative/positive mix. Let's normalize C1 ids? We created C1@a with a values maybe negative. print them.
print('C1 ids', [k for k in adj if k.startswith('C1@')])
