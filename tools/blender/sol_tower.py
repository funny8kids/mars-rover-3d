"""SOL catch gantry, service arm, flight mount and independent catch arms.

Run: blender -b -t 4 --python-exit-code 1 --python tools/blender/sol_tower.py
The gantry is registered at its reserved civil footprint. The flight mount
is 11 metres east, with the exhaust plane 13 metres above the concrete.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sol_flight import start, group, Batch, export, tau, cos, sin

AXIS = 11.
CATCH = 82.4
JOINT_X = 2.47
JOINT_Y = 5.12
QD_HEIGHT = 88.
Z0 = 7.6
BAY = 13.1
CAP = Z0+10*BAY
CX = -1.942


def mount(b):
    # The six buttresses flare out above the rover's roof. Below it
    # the widest part of the pier is the existing r=4.52 footprint.
    p=(AXIS,0)
    b.ring('concrete',.22,4.52,.44,1.15,72,p)
    b.ring('bare',.476,4.41,.085,.844,72,p)
    b.beam('wire',(AXIS,0,.022),(AXIS,0,.041),3.41,n=64)
    def at(a,r,z):
        return (AXIS+cos(a)*r,sin(a)*r,z)
    for j in range(6):
        a=tau*j/6
        b.beam('bare',at(a,3.827,.465),at(a,3.827,3.64),.622,n=16)
        b.beam('bare',at(a,3.827,3.32),at(a,5.065,11.62),.635,n=16)
        b.beam('alloy',at(a,3.827,.55),at(a,3.827,.91),.677,n=16)
        b.beam('weld',at(a,3.81,3.23),at(a,3.849,3.731),.675,n=16)
        for side in (-1,1):
            off=side*.075
            b.beam('alloy',at(a+off,4.272,4.43),at(a+off,5.415,11.6),.097,n=8)
            b.beam('weld',at(a,4.70,9.38),at(a+side*.329,5.263,11.68),.183,.221)
        b.beam('bare',at(a,5.,11.),at(a,5.22,11.94),.741,n=16)
    b.lathe('bare',[(11.39,5.67),(11.74,5.98),(13.42,5.98),(13.74,5.76),
                    (13.74,4.394),(11.39,4.394),(11.39,5.67)],96,p,smooth=False)
    b.ring('weld',13.54,6.041,.18,.305,96,p)
    b.ring('inconel',13.845,5.68,.245,1.22,96,p)
    b.ring('weld',11.61,6.01,.115,.38,96,p)
    for j in range(36):
        a=tau*j/36
        b.beam('alloy',at(a,5.99,11.79),at(a,5.99,13.36),.052,.072)
        b.beam('wire',at(a,5.31,13.88),at(a,4.355,14.035),.375,.187,bevel=.054)
        if j%3 == 0:
            b.beam('inconel',at(a,5.784,12.5),at(a,6.201,12.5),.217,n=12)
            b.beam('light_deck',at(a,6.204,12.5),at(a,6.239,12.5),.136,n=10)
        if j%2 == 0:
            b.beam('weld',at(a,4.366,12.07),at(a+.099,4.36,12.21),.14,.092)
    # Short service bridge to the mast, positioned above driving space.
    b.box('bare',3.599,0,11.996,3.88,2.49,.52)
    for side in (-1,1):
        b.bridge('alloy',(1.8,side*1.18,12.27),(5.43,side*1.18,12.27),5)
    for j in range(4):
        b.beam('alloy',(.65,.515*j-.77,11.42),(5.633,.515*j-.77,11.42),.164)


def tower(b):
    # Low-level footprint in the street plan.
    b.box('concrete',-.572,.168,.245,10.14,3.48,.49,.082)
    b.box('bare',-.572,.168,.599,9.971,3.34,.215,.035)
    for sy in (-1,1):
        for i in range(18):
            b.box('safety',i*.546-5.193,.168+sy*1.679,.60,.267,.038,.177)
    for x in (-4.43,.546,3.5):
        b.box('concrete',x,.18,1.327,1.53,2.871,1.29,.105)
        b.box('weld',x,.18,2.027,1.47,2.79,.151)
        for sx in (-1,1):
            for sy in (-1,1):
                b.box('bare',x+sx*.584,.18+sy*1.24,2.15,.105,.105,.179)
    for sx in (-1,1):
        x=CX+sx*3.65
        for sy in (-1,1):
            y=sy*3.752
            p=(-4.43 if sx<0 else .546,.18+sy*.818,2.08)
            q=(p[0],p[1],3.69)
            b.beam('bare',p,q,.925,.919,bevel=.16)
            b.beam('bare',q,(x,y,Z0),.905,.905,bevel=.148)
            b.beam('bare',(x,y,Z0-.548),(x,y,CAP+1.45),.897,.897,bevel=.154)
            b.beam('alloy',(x+sx*.444,y,Z0),(x+sx*.444,y,CAP+1.265),.109,.45)
            for i in range(11):
                h=Z0+i*BAY
                b.box('weld',x,y,h,.986,.986,.788,.111)
                if i<10:
                    b.beam('bare',(x,y,h+.318),(x,-y,h+BAY*.5),.39,.486)
                    b.beam('bare',(x,-y,h+BAY*.5),(x,y,h+BAY-.318),.39,.486)
                    b.beam('bare',(x,y,h+.317),(2*CX-x,y,h+BAY*.5),.39,.486)
                    b.beam('bare',(2*CX-x,y,h+BAY*.5),(x,y,h+BAY-.317),.39,.486)
                    b.box('weld',x,y,h+BAY*.5,.981,.981,.736,.09)
    for i in range(11):
        z=Z0+i*BAY
        b.box('bare',CX,0,z,8.14,8.372,.481)
        b.box('alloy',CX,0,z+.286,8.22,8.5,.138)
        b.bridge('bare',(-5.95,4.15,z+.358),(-5.95,-4.15,z+.358),6,colour='alloy')
        for s in (-1,1):
            b.bridge('bare',(-5.87,s*4.19,z+.358),(2.03,s*4.19,z+.358),6,colour='alloy')
            # Down-facing area lamps and a clamped enclosure under each landing.
            b.box('wire',-.72,s*4.20,z-.205,2.81,.185,.338)
            b.box('light_flood',-.72,s*4.313,z-.247,2.49,.076,.158)
            if not i%2:
                b.box('safety',-5.29,s*4.221,z+.815,.918,.114,.924)
        if i<10:
            # Switchback stair flights inside the truss.
            for k in range(2):
                h=z+.34+k*BAY*.5
                side=1-2*k
                for s in (-1,1):
                    b.beam('bare',(-4.927+s*.557,side*2.79,h),(-4.927+s*.557,-side*2.79,h+BAY*.5),.076,.175)
                    b.beam('alloy',(-4.927+s*.557,side*2.79,h+.87),(-4.927+s*.557,-side*2.79,h+BAY*.5+.87),.055,.055)
                b.box('bare',-4.927,-side*2.861,h+BAY*.5,1.27,1.21,.144)
                for t in range(14):
                    a=(t+.5)/14
                    b.box('alloy',-4.927,(1-2*a)*side*2.79,h+a*BAY*.5,1.173,.38,.079)
    # Vertical insulated lines, flanges and the counterweight race.
    for i,x in enumerate([-2.8,-1.88,-.935,.038]):
        m='alloy' if i%2 else 'weld'
        b.beam(m,(x,2.44,1.127),(x,2.44,CAP+1.582),.323,n=12)
        for j in range(14):
            z=4.57+9.93*j
            b.beam('bare',(x,2.44,z),(x,2.44,z+.154),.374,n=8)
        b.beam(m,(x-.21,1.08,1.61),(x,2.44,1.13),.337,n=12)
    # Ground-level equipment house, wide hoist drums and status stripe.
    b.box('bare',3.31,.15,4.397,2.03,2.406,5.07,.13)
    for x in (2.62,3.32,4.02):
        b.box('alloy',x,-1.092,4.322,.621,.08,3.89)
        for k in range(6):
            b.box('wire',x,-1.144,5.577-.106*k,.474,.068,.045)
    b.box('safety',3.31,-1.13,6.67,2.02,.12,.18)
    # Elevator car and the two projecting guide rails.
    for y in (-1.97,.37):
        b.box('alloy',-6.078,y,(CAP+Z0)*.5,.177,.208,CAP-Z0)
        b.box('bare',-6.20,y,(CAP+Z0)*.5,.142,.29,CAP-Z0)
    b.box('safety',-6.642,-.8,26.147,1.924,2.79,4.326,.181)
    b.box('wire',-6.642,-.8,26.89,1.959,2.829,1.186,.144)
    for k in range(3):
        b.box('bare',-6.642,-.8,24.28+k*1.95,2.09,2.965,.244)
    for s in (-1,1):
        # Hoist tracks and shrouded ropes are integral to the fixed tower.
        b.box('bare',2.24,s*3.78,(CAP+Z0)*.5,.392,.841,CAP-Z0)
        b.box('alloy',2.462,s*3.78,(CAP+Z0)*.5,.111,.53,CAP-Z0)
        for d in (-1,1):
            b.box('wire',2.49,s*3.78+d*.51,(CAP+CATCH)*.5,.093,.093,CAP-CATCH+.65)
        b.beam('bare',(1.22,s*3.88,CAP+.86),(3.13,s*3.88,CAP+.86),.966,n=18)
        b.beam('safety',(3.15,s*3.88,CAP+.86),(3.28,s*3.88,CAP+.86),.67,n=18)
        b.beam('alloy',(-4.63,s*3.39,CAP+.215),(-4.63,s*3.39,145.81),.127,n=12)
        b.beam('light_red',(-4.63,s*3.39,145.81),(-4.63,s*3.39,146.),.166,n=12)
        for k in range(3):
            z=CAP-.531-26.2*k
            b.box('bare',-5.868,4.19*s,z,.81,.36,.97)
            b.box('light_red',-6.30,4.19*s,z,.146,.288,.711)
    b.box('bare',CX,0,CAP+1.94,6.356,6.52,3.195,.16)
    b.box('alloy',CX,0,CAP+3.68,6.982,6.965,.254)
    for j in range(3):
        b.box('wire',CX,-3.34,CAP+2.91-.484*j,4.654,.193,.23)


def carriage(b):
    # The y=0 plane in each arm's own frame is the latch contact plane.
    b.box('bare',2.541,0,CATCH-2.711,1.424,10.491,5.78,.213)
    b.box('alloy',3.262,0,CATCH-2.676,.212,10.43,.543)
    for s in (-1,1):
        y=s*JOINT_Y
        b.beam('bare',(JOINT_X,y,CATCH-5.329),(JOINT_X,y,CATCH+.25),.789,n=14)
        for h in (-4.99,-.15):
            b.beam('safety',(JOINT_X,y,CATCH+h-.27),(JOINT_X,y,CATCH+h+.27),.824,n=14)
        for k in range(3):
            b.box('alloy',2.438,s*4.969,CATCH-1.14-k*1.56,1.584,1.38,.367)


def arm(b,s):
    # s is the outward direction in Blender (+Y maps to glTF -Z).
    # A separate stainless slide rides over the lattice on each arm.
    x = 8.53
    b.box('alloy',x,0,-.116,7.434,.657,.232,.057)
    b.box('wire',x,0,-.302,7.592,.784,.151,.03)
    b.box('bare',9.45,s*.34,-.607,18.088,1.02,.467,.065)
    b.box('weld',9.45,s*1.205,-.632,18.215,.526,.406,.05)
    b.box('bare',8.987,s*.875,-2.971,16.985,.868,.338,.06)
    for side in (-1,1):
        y=s*(.823+side*.405)
        for i in range(8):
            x0=.69+i*2.09
            b.beam('bare',(x0,y,-.74),(x0+2.09,y,-2.958),.185,.215)
            b.beam('bare',(x0,y,-2.958),(x0+2.09,y,-.74),.185,.215)
            b.box('weld',x0,y,-1.825,.228,.279,2.391)
        b.beam('bare',(17.35,y,-2.95),(18.41,y,-.869),.24,.21)
    for k in range(9):
        b.box('bare',.67+k*2.09,s*.803,-.761,.19,1.411,.175)
    b.beam('alloy',(.61,s*1.19,-.877),(18.677,s*1.19,-.877),.096)
    b.bridge('weld',(.77,s*1.387,-.428),(17.926,s*1.387,-.428),13,colour='alloy',h=.68)
    for k in range(5):
        b.box('safety',1.615+3.98*k,s*1.5,-.601,.743,.09,.38)
        b.box('light_deck',1.625+3.98*k,s*1.5,-.93,.36,.09,.103)
    b.box('safety',18.23,s*.704,-.935,.681,1.528,1.104,.073)
    b.box('wire',18.585,s*.704,-.927,.067,.91,.681)
    b.box('light_red',18.633,s*.704,-.977,.095,.603,.127)
    # Short tension struts terminate on the moving spine.
    b.beam('bare',(.4,s*.72,-4.781),(6.92,s*.78,-2.91),.294,.325)
    b.beam('bare',(.35,s*.839,-4.956),(.52,s*.839,-.73),.396,.429)


def quick_release(b):
    b.beam('bare',(0,0,-1.26),(0,0,1.96),.56,n=16)
    for y in (-.65,.65):
        for z in (-.769,1.227):
            b.box('bare',1.84,y,z,3.632,.234,.243)
        b.beam('alloy',(.16,y,1.19),(3.40,y,-.774),.252,.197)
        b.beam('alloy',(.16,y,-.718),(3.40,y,1.17),.126,.125)
        b.beam('weld',(.214,y*.58,.33),(3.7,y*.58,.33),.179,n=12)
    b.box('bare',3.369,0,.19,.545,1.784,2.36,.097)
    b.box('safety',3.723,0,.173,.222,1.69,2.041,.131)
    # Quick-coupling head stops at x=6.5 in the tower's local coordinates.
    for z in (-.199,.524):
        b.beam('weld',(3.71,0,z),(3.879,0,z),.335,n=16)
    b.box('light_flood',3.593,-.902,1.158,.456,.141,.129)


def build():
    start()
    root = group('catch_tower')
    fixed = Batch(group('tower_fixed',root))
    tower(fixed)
    carriage(fixed)
    mount(fixed)
    fixed.box('bare',1.478,0,QD_HEIGHT-.96,2.785,2.59,.663)
    fixed.finish()
    for sign in (-1,1):
        name = 'catch_plus' if sign<0 else 'catch_minus'
        node = group(name,root,(JOINT_X,sign*JOINT_Y,CATCH))
        frame = Batch(node)
        arm(frame,sign)
        frame.finish()
    arm_group = group('quick_release',root,(2.52,0,QD_HEIGHT))
    feed = Batch(arm_group)
    quick_release(feed)
    feed.finish()
    export('sol_tower')


if __name__ == '__main__':
    build()
