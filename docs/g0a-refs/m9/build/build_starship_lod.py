"""SOL launch stack, a visual interpretation of the fifth Starship test flight.

Run: blender -b -t 4 --python-exit-code 1 --python tools/blender/build_starship.py
The assembly has a common vertical datum at the lowest exhaust lip. The
two stages stay in that frame. The detachable ring owns its own pivot.
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path('/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo/tools/blender')))
import os
from sol_flight_lod import start, group, Batch, export, tau, cos, sin

R = 4.5
SEAM = 71
TIP = 121
COUPLER = 69.9
NOSE = 103.4


def nozzle(b, tag, number, x, y, z, radius, length):
    # One named visible bell per engine. The runtime counts the actual
    # mesh nodes before batching the copper, rim and plumbing details.
    p = (x,y)
    n = 16 if radius < .7 else 24
    skin = [(z+a*length, r*radius) for a,r in
            [(0,1),(.1,.97),(.45,.72),(.73,.455),(.83,.428),(.96,.45)]]
    b.lathe('inconel',skin,n,p,name=f'raptor_{tag}_bell{number:02}')
    b.lathe('wire',[(h,r-.026) for h,r in reversed(skin)],n,p)
    b.lathe('alloy',[(z+.015,radius+.013),(z,radius+.013),(z,radius-.037),
                     (z+.045,radius-.037)],n,p,smooth=False)
    b.lathe('copper',[(z+length*.64,radius*.55),(z+length*.71,radius*.488)],n,p)
    b.beam('wire',(x,y,z+length*.815),(x,y,z+length+.26),radius*.45,n=12)
    for i in (0,1,2):
        a = tau*i/3+.17
        d,e = radius*cos(a),radius*sin(a)
        b.beam('weld',(x+d*.976,y+e*.976,z+length*.1),
               (x+d*.46,y+e*.46,z+length*.78),.026,.026)


def cart(a,r,s,z):
    return (cos(a)*r-sin(a)*s,sin(a)*r+cos(a)*s,z)


def chine(b,a,z1,z2,h,w,m):
    sections = [(z1,.035,.42),(z1+.64,h,.95),(z1+1.16,h,1),
                (z2-2.05,h,1),(z2-.5,.15*h,.75),(z2,.017,.4)]
    sides = [(0,-.5),(.73,-.43),(1,-.26),(1,.26),(.73,.43),(0,.5)]
    verts = [cart(a,R-.022+dr*t,w*s*k,z) for z,t,k in sections for dr,s in sides]
    faces = [(i*6+j,i*6+j+1,i*6+j+7,i*6+j+6) for i in range(5) for j in range(5)]
    b.add(m,verts,faces)
    for z in [z1+1.52,z2-2.22]:
        b.radial('weld',a,R+h-.02,z,.022,w*.49,.052)


def grid_fin(b,a):
    # Open cells, deep edges, a pair of gussets and a turned hub. Through
    # the grids the viewer sees the hull on the way up and sky on return.
    z = 66.04
    b.radial('wire',a,4.61,z-.21,.34,1.65,1.56,.072)
    b.radial('aft_steel',a,4.86,z-.21,.38,1.47,1.37,.08)
    b.beam('inconel',cart(a,4.63,0,z),cart(a,5.79,0,z),.49,n=14)
    for s in (-1,1):
        b.beam('wire',cart(a,4.67,s*.46,z-.48),cart(a,5.81,s*1.52,z),.229,.27)
        b.beam('weld',cart(a,5.15,s*1.58,z),cart(a,8.21,s*1.58,z),.15,.61)
        b.beam('wire',cart(a,5.15,s*1.58,z+.32),cart(a,8.21,s*1.58,z+.32),.2,.08)
    # Clip the diamond-pattern grid to the support frame.
    for sign in (-1,1):
        for row in range(-7,8):
            c = row*.38
            x0,x1 = max(-1.53,c-1.56),min(1.53,c+1.56)
            if x1-x0 < .07:
                continue
            p = cart(a,6.68+x0,(x0-c)*sign,z)
            q = cart(a,6.68+x1,(x1-c)*sign,z)
            b.beam('bare',p,q,.067,.55)
    for r in (5.15,6.68,8.21):
        b.beam('wire',cart(a,r,-1.67,z),cart(a,r,1.67,z),.124,.67)


def build_booster(obj):
    b = Batch(obj)
    b.lathe('inox',[(1.12,4.49),(1.2,R),(68.5,R),(68.8,4.48)],96)
    b.lathe('aft_steel',[(1.14,4.516),(8.98,4.516)],96)
    b.lathe('cryo',[(14.04,4.512),(38.84,4.512)],96)
    b.beam('wire',(0,0,1.31),(0,0,1.73),4.49,n=64)
    for r in [1.36,2.708,4.182]:
        b.ring('weld',1.28,r,.145,.078,64)
    for k in range(20):
        a=tau*(k+.5)/20
        b.beam('inconel',cart(a,2.533,0,1.216),cart(a,4.315,0,1.216),.115,.19)
        b.beam('bare',cart(a,4.294,0,1.055),cart(a,4.294,0,1.317),.097,n=8)
    # The recessed heat shield is exposed after the staging ring leaves.
    # Its three courses and tapered ribs remain visible from both above
    # and between the ring vents while the vehicles are still together.
    b.lathe('weld',[(68.53,R),(68.71,4.46),(68.759,4.24),(68.472,4.198),
                    (68.394,3.852),(68.4,3.76)],96,smooth=False)
    b.lathe('inconel',[(68.4,3.82),(68.57,3.16),(68.70,2.05),(68.817,.97),
                        (68.83,.29),(68.83,0.001)],80)
    b.ring('wire',68.705,4.38,.13,.176,96)
    for z,r in [(68.545,3.31),(68.701,2.1),(68.824,.93)]:
        b.ring('bare',z,r,.07,.106,72)
    for k in range(24):
        a=tau*k/24
        b.beam('weld',cart(a,1.03,0,68.83),cart(a,3.62,0,68.49),.028,.072)
        b.radial('bare',a,4.299,68.761,.218,.107,.071)
    b.beam('wire',(0,0,68.813),(0,0,68.89),.614,n=36)
    b.beam('weld',(0,0,68.887),(0,0,68.961),.327,n=20)
    # Aft stiffeners are individually visible in the camera under the mount.
    b.ring('wire',1.2,4.552,.153,.15)
    for i in range(84):
        b.radial('weld',tau*i/84,4.546,4.24,.112,.059,5.92)
    for h in (1.51,7.2,7.39,8.97,13.95,38.94,44.26,63.09,67.99,68.61):
        b.lathe('weld',[(h-.05,4.546),(h+.05,4.546)],96)
    # Three clusters share the same visual exhaust plane.
    index = 0
    for count,r,size,phase in [(3,.735,.52,.11),(10,2.03,.52,.17),(20,3.53,.51,0)]:
        for i in range(count):
            a = phase+tau*i/count
            p = (cos(a)*r,sin(a)*r)
            nozzle(b,'booster',index,*p,0,size,1.65)
            index+=1
    # Four long fairings and two independent external raceways break
    # the cylindrical silhouette at both tracking-camera angles.
    for i in range(4):
        a = tau*(i+.5)/4
        chine(b,a,1.24,15.36,.815,1.78,'aft_steel')
        grid_fin(b,a)
    for a in (.02,2.98):
        b.radial('weld',a,4.562,34.45,.21,.69,53.46,.084)
        b.radial('inox',a,4.666,34.45,.135,.522,53.37,.058)
        for i in range(17):
            b.radial('wire',a,4.678,8.2+3.21*i,.16,.57,.075)
        for side in (-1,1):
            b.beam('alloy',cart(a,4.56,.52*side,5.44),cart(a,4.56,.52*side,64.33),.065)
    for s in (-1,1):
        # The two lugs have flat undersides at z=63.4. In catch pose
        # these are the only surfaces that rest on the tower rails.
        b.box('weld',0,s*4.53,63.82,1.53,.35,1.68,.14)
        b.box('bare',0,s*4.75,63.77,1.28,.54,.78,.093)
        b.box('alloy',0,s*5.136,63.55,1.09,.939,.30,.09)
        b.box('wire',0,s*5.145,63.76,.958,.925,.123,.066)
        for sign in (-1,1):
            b.beam('aft_steel',(.43*sign,4.65*s,64.45),(.43*sign,5.51*s,63.71),.15,.19)
        b.radial('bare',s*math.pi/2,4.59,56.89,.26,.31,10.18,.07)
    for i in range(12):
        a = tau*(i+.5)/12
        b.radial('weld',a,4.534,67.48,.11,.57,.62,.037)
        b.radial('wire',a,4.547,67.144,.117,.43,.039)
        for j in (-1,1):
            b.beam('alloy',cart(a,4.563,j*.229,67.718),cart(a,4.618,j*.229,67.718),.039,n=6)
        b.beam('wire',cart(a,4.55,0,67.46),cart(a,4.67,0,67.46),.188,n=12)
    b.finish()


def build_ring(obj):
    b = Batch(obj)
    for h in (-.951,.951):
        b.ring('aft_steel',h,4.558,.298,.23,96)
        b.ring('weld',h,4.593,.09,.113,96)
    b.ring('inconel',-.009,4.52,.092,.237,96)
    for i in range(36):
        a=tau*i/36
        b.radial('bare',a,4.399,0,.25,.159,1.72,.018)
        b.radial('inox',a,4.515,0,.064,.118,1.72)
        # A slightly radiused vent opening with gussets at both ends.
        for sign in (-1,1):
            b.radial('weld',a,4.399,.738*sign,.251,.352,.161,.035)
    b.finish()


def ogive(z):
    u = min(1.,max(0.,(z-NOSE)/(TIP-NOSE)))
    return max(.018,R*math.sqrt(1-u*u)*(1-.415*u*u))


def flap(b,side,sections):
    # Lofted foil with a narrow stainless leading edge and a dark tiled
    # windward surface. Root barrels remain visible between hinge bands.
    profile = [(-.28,0),(.31,0),(.36,.08),(.193,.87),(.079,1),
               (-.068,1),(-.151,.89),(-.31,.09)]
    v=[]
    for z,r,t,c in sections:
        for x,w in profile:
            v.append((x-w*c,(r+(t-r)*w)*side,z))
    for j in range(8):
        f=[]
        for i in range(len(sections)-1):
            a,bx=8*i+j,8*i+(j+1)%8
            q=(a,bx,bx+8,a+8)
            f.append(q if side>0 else tuple(reversed(q)))
        b.add('wing_carbon' if 1<=j<=4 else 'aft_steel',v,f)
    top=(len(sections)-1)*8
    lows=tuple(range(7,-1,-1))
    highs=tuple(range(top,top+8))
    b.add('weld',v,[lows[::side],highs[::side]])
    for i in range(len(sections)-1):
        z1,r,_,_ = sections[i]
        z2,r2,_,_ = sections[i+1]
        b.beam('weld',(-.06,side*r,z1),(-.06,side*r2,z2),.411,n=12)
        b.beam('inox',(-.06,side*r,z1),(-.06,side*r,z1+.18),.459,n=12)
    for z,r,t,c in sections[1:-1]:
        if t-r>1:
            b.beam('weld',(-.294,r*side,z),(-.171-c*.85,(r+(t-r)*.85)*side,z),.035,.039)


def build_ship(obj):
    b=Batch(obj)
    stations = [SEAM,NOSE]+[NOSE+(TIP-NOSE)*(1-(1-i/30)**1.4) for i in range(1,31)]
    b.lathe('inox',[(z,ogive(z)) for z in stations],96)
    # A heat-shield blanket that wraps a little farther around the nose.
    b.lathe('ablator',[(z,ogive(z)+.042) for z in stations],56,arc=3.05,a0=-1.525)
    for s in (-1,1):
        b.lathe('weld',[(z,ogive(z)+.046) for z in stations[:-1]],2,arc=.023,a0=1.525*s-.011)
    b.lathe('ablator',[(117.1,ogive(117.1)+.05)]+
            [(z,ogive(z)+.055) for z in stations if 117.1<z<TIP]+[(TIP,.002)],64)
    b.beam('wire',(0,0,73.19),(0,0,73.48),4.47,n=72)
    b.lathe('bare',[(73.49,4.45),(71.002,4.45)],80)
    b.ring('ship_lip',71.09,4.551,.18,.15,80)
    for i in range(3):
        a=tau*i/3
        nozzle(b,'vac',i,2.78*cos(a),2.78*sin(a),71,1.134,2.38)
        a+=math.pi/3
        nozzle(b,'sea',i,.906*cos(a),.906*sin(a),71,.585,2.12)
    for i in range(24):
        a=tau*i/24
        b.beam('weld',cart(a,2.112,0,73.099),cart(a,4.286,0,73.099),.097,.098)
        b.radial('aft_steel',tau*i/24,4.421,72.11,.081,.083,1.9)
    for sign in (-1,1):
        flap(b,sign,[(71.56,4.42,4.97,.15),(72.05,4.45,8.224,.36),
                     (72.56,4.45,8.864,.39),(74.37,4.45,8.87,.41),
                     (77.0,4.45,7.75,.35),(80.13,4.45,6.11,.3),
                     (82.06,4.45,5.08,.19),(82.42,4.42,4.75,.15)])
        flap(b,sign,[(101.11,4.42,4.99,.035),(101.57,4.43,6.57,.11),
                     (102.07,4.44,7.224,.17),(103.41,4.42,7.17,.15),
                     (105.6,4.36,6.39,.14),(108.12,4.16,5.30,.13),
                     (110.19,3.84,4.14,.09)])
    # Flush rectangular payload aperture on the leeward side. Station 5
    # was uncrewed, so the steel side carries no cabin window strip.
    for h in (81.8,95.72,99.07):
        b.lathe('weld',[(h-.041,R+.023),(h+.041,R+.023)],48,arc=3.08,a0=1.6)
    b.lathe('weld',[(96.13,4.534),(98.72,4.534)],36,arc=1.49,a0=math.pi-.745)
    b.lathe('aft_steel',[(96.26,4.561),(98.59,4.561)],36,arc=1.426,a0=math.pi-.713)
    b.lathe('wire',[(98.19,4.575),(98.26,4.575)],36,arc=1.434,a0=math.pi-.717)
    for i in range(11):
        a=math.pi-.658+.132*i
        b.radial('bare',a,4.582,96.49,.066,.139,.13)
    # Service connection on the unshielded side, directly opposite
    # the mast. Two insulated collars receive the swinging coupler.
    for h in (74.801,75.524):
        b.beam('weld',(-4.456,0,h),(-4.568,0,h),.381,n=18)
        b.beam('wire',(-4.568,0,h),(-4.601,0,h),.29,n=14)
    for sign in (-1,1):
        a=math.pi+sign*.91
        b.radial('aft_steel',a,4.59,84.41,.233,.41,21.2,.065)
        for k in range(7):
            b.radial('weld',a,4.63,74.22+k*3.33,.19,.43,.084)
        for z in (77.46,99.94,111.05):
            for k in (-1,1):
                d=a+.055*k
                b.beam('wire',cart(d,ogive(z)-.07,0,z),cart(d,ogive(z)+.109,0,z),.174,n=12)
    b.finish()


def build():
    start()
    root = group('starship')
    root['height']=TIP
    booster = group('booster',root)
    booster['height']=SEAM
    build_booster(booster)
    ring = group('hot_ring',booster,(0,0,COUPLER))
    build_ring(ring)
    ship = group('ship',root)
    ship['height']=TIP-SEAM
    build_ship(ship)
    export('starship_stack')


if __name__ == '__main__':
    build()
