"""SOL street architecture. Blender metres, frontage faces local -Y.
Run blender -b --python-exit-code 1 --python tools/blender/sol_districts.py
The six building origins are on the centre of the ground footprint. Hanging
canopies leave 4 m of headroom and require no columns in vehicle space.
"""
from pathlib import Path
from math import pi
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sol_flight import start, group, Batch, export, PALETTE, sin, cos, tau

PALETTE.update({
    'stone': ((.594,.544,.427),.08,.69),
    'glass': ((.018,.082,.114),.52,.155),
    'jade': ((.055,.355,.245),.24,.41),
    'leaf': ((.211,.486,.056),.05,.75),
    'vermilion': ((.661,.101,.036),.16,.52),
    'lagoon': ((.034,.333,.526),.33,.4),
    'light_ice': ((.087,.677,.975),.1,.35),
    'light_grow': ((.402,.827,.209),.1,.39),
    'light_room': ((.824,.423,.189),.06,.44),
    'light_amberline': ((1,.304,.043),.13,.34),
    'light_coral': ((.98,.133,.041),.13,.34),
})
start()


def airlock(b,w,accent,lamp):
    """Dust seals, rebated jambs, hatch keys and a vented canopy soffit."""
    for s in (-1,1):
        # Chamfered corners keep the intake clear. The air curtain lives
        # behind the silver collar, with a manually accessible interlock.
        for mat,y,r in [('wire',-2.543,.168),('alloy',-2.62,.094)]:
            a=(s*2.286,y,.34)
            c=(s*2.286,y,2.928)
            d=(s*1.894,y,3.349)
            for p,q in ((a,c),(c,d),(d,(0,y,3.349))):
                b.beam(mat,p,q,r,r)
        b.box(accent,s*2.29,-2.651,.79,.126,.089,.829)
        for k in range(3):
            b.box('wire',s*2.29,-2.694,.519+.203*k,.132,.036,.074)
        b.box('bare',s*2.582,-2.672,1.414,.271,.061,.18,.021)
        for j in range(3):
            for k in range(2):
                b.box('ceramic',s*(2.503+.077*j),-2.713,1.374+.072*k,.047,.022,.041)
        x=s*(w*.5-.264)
        b.box('bare',x,-2.228,1.89,.308,.448,3.174,.087)
        b.box(accent,x,-2.457,1.861,.202,.078,2.945)
        for z in (.756,2.943):
            b.box('alloy',x,-2.368,z,.397,.357,.192,.054)
            b.beam('wire',(x,-2.54,z),(x,-2.573,z),.054,n=6)
        # End plates and two busbars on the stock end of every cantilever.
        for y in (-4.329,-2.66):
            b.box('bare',s*(w*.5+.012),y,4.485,.145,.163,1.158)
        b.box('alloy',s*(w*.5-.104),-3.574,5.132,.198,2.344,.114)
    for j in range(5):
        x=(j-2)*(w-.92)/5
        b.box('bare',x,-3.686,4.012,(w-.92)/5-.18,1.731,.08)
        b.box('wire',x,-3.81,3.951,(w-.92)/5-.415,.493,.089)
        for i in range(3):
            b.box('alloy',x,-3.948+.138*i,3.892,(w-.92)/5-.523,.059,.068)
        b.box(lamp,x,-4.428,3.937,(w-.92)/5-.626,.085,.067)
    # Retaining rails, with the dark gasket left visible behind the sign.
    for z in (3.897,5.075):
        b.box('alloy',0,-4.947,z,7.976,.126,.075)
    b.box('wire',0,-4.919,4.49,7.941,.029,1.117)


def exchanger(b,x,y,z,w):
    """Twin extraction fans, maintenance cover and filter cassette."""
    b.box('bare',x,y,z+.281,w,1.51,.57,.104)
    b.box('stone',x,y,z+.581,w+.05,1.571,.118,.119)
    for i in range(5):
        b.box('alloy',x,y-.781,z+.116+.084*i,w-.447,.123,.036)
    for s in (-1,1):
        u=x+s*w*.242
        b.beam('wire',(u,y,z+.605),(u,y,z+.667),.58,n=20)
        b.ring('alloy',z+.686,.593,.15,.075,20,(u,y))
        for i in range(5):
            a=i*tau/5
            b.beam('bare',(u,y,z+.711),
                   (u+cos(a)*.51,y+sin(a)*.51,z+.711),.177,.022)
        b.beam('stone',(u,y,z+.708),(u,y,z+.766),.172,n=10)
        for k in range(3):
            b.box('alloy',u+.292*(k-1),y,z+.779,.036,1.158-.128*abs(k-1),.027)


def base(tag,w,m,lamp):
    b=Batch(group(tag))
    h=w*.5
    box,beam=b.box,b.beam
    box('concrete',0,0,-.13,w,5,.91,.29)
    box('wire',0,0,1.99,w-.17,4.69,3.38,.39)
    visitor = tag in ('hab','arcade','atrium')
    # Each destination has a different intake: roller shutter, paired
    # coolant manifolds, seed-lockers or the glazed pedestrian lobby.
    glass = visitor or tag=='farm'
    for s in (-1,1):
        if tag=='cargo':
            for k in range(12):
                box('alloy' if k>1 else 'safety',s*1.136,-2.418,.472+.238*k,2.265,.176,.218)
            box('wire',s*1.925,-2.521,1.104,.172,.083,1.57,.031)
            box('safety',s*.588,-2.551,1.117,.814,.111,.093)
        elif tag=='ice':
            box('bare',s*1.123,-2.39,1.917,2.228,.231,2.971)
            for j in range(2):
                x=s*(.58+j*1.032)
                beam('alloy',(x,-2.51,.437),(x,-2.51,3.126),.21,n=12)
                beam('lagoon',(x,-2.498,1.87),(x,-2.792,1.87),.359,n=20)
                beam('stone',(x,-2.791,1.87),(x,-2.88,1.87),.283,n=16)
                beam('wire',(x,-2.88,1.87),(x,-2.918,1.87),.198,n=16)
                for z in (1.21,2.44):
                    beam('lagoon',(x,-2.51,z),(x,-2.51,z+.193),.268,n=12)
        elif tag=='farm':
            box('jade',s*1.15,-2.4,1.849,2.225,.188,3.079,.06)
            for i in range(2):
                for j in range(4):
                    x=s*(.621+i*1.075)
                    box('stone',x,-2.506,.788+j*.708,1.006,.115,.634,.044)
                    box('wire',x+.25,-2.573,.971+j*.708,.3,.059,.087)
                    box(lamp,x-.292,-2.576,.971+j*.708,.126,.054,.055)
        else:
            box('stone',s*1.139,-2.381,1.851,2.212,.227,3.164,.063)
            box('glass',s*1.129,-2.506,1.885,2.049,.067,2.692,.031)
            box(m,s*1.118,-2.544,1.291,2.153,.046,.085)
            box('alloy',s*.245,-2.601,1.527,.06,.161,.75)
            box('bare',s*1.156,-2.559,.63,2.075,.069,.317)
        box('weld',s*2.57,-2.274,1.873,.395,.413,3.144,.075)
        box(lamp,s*2.59,-2.499,2.32,.092,.04,1.67)
        box('wire',s*2.58,-2.57,1.52,.36,.175,.553,.04)
        box(lamp,s*2.58,-2.672,1.602,.234,.051,.103)
        tw=(h-3.17)*.5
        for k in range(2):
            x=s*(2.846+tw*(k+.5))
            box('concrete',x,-2.327,1.944,tw-.056,.181,3.21,.036)
            if glass:
                box('glass',x,-2.448,2,tw-.094,.09,2.434)
                box('bare',x,-2.507,1.53,tw-.092,.104,.068)
                box('bare',x,-2.507,2.91,tw-.093,.104,.068)
                box('alloy',x,-2.507,2.01,.057,.085,2.433)
                if tag=='hab' or (k==0 and tag=='atrium'):
                    box('light_room',x,-2.498,2.21,tw-.21,.027,1.342)
            else:
                box('glass',x,-2.448,2.13,tw-.12,.09,1.29)
                for i in range(4):
                    box('alloy',x,-2.531,1.632+i*.326,tw-.09,.126,.046)
                box('bare',x,-2.436,1.057,tw-.29,.089,.53)
                box('stone',x,-2.495,1.059,tw-.34,.068,.436,.016)
                box(m,x,-2.535,1.09,tw-.536,.061,.129)
        box(m if not visitor else 'stone',s*(h-.22),0,2,.36,4.25,3.442,.12)
        for n in range(3):
            y=1.26-1.26*n
            box('glass' if glass else 'wire',s*(h-.034),y,1.96,.073,1.15,2.461)
            if glass:
                for v in (-1,1):
                    box('stone',s*(h+.041),y+v*.529,1.941,.203,.087,2.572)
                box('bare',s*(h+.048),y,1.51,.125,1.081,.07)
            else:
                for j in range(7):
                    box('alloy',s*(h+.02),y,1.15+j*.263,.077,.885,.065)
        box('glass',s*w*.206,2.346,2.18,w*.39,.086,1.98)
        for j in (-1,0,1):
            box('alloy',s*w*.206+j*1.28,2.395,2.16,.064,.144,2)
    # The plaza-facing side is also a front, with a sheltered pedestrian
    # door and horizontal louvers behind the standing seams.
    if visitor:
        box('alloy',0,2.417,1.935,w-.577,.132,3.256,.06)
        for s in (-1,1):
            box('glass',s*.738,2.514,1.801,1.397,.074,2.808)
            box(m,s*.738,2.562,1.545,1.404,.044,.075)
            box('stone',s*.167,2.593,1.489,.074,.101,.683)
            tw=(h-2.07)/4
            for i in range(4):
                x=s*(1.736+(i+.5)*tw)
                box('light_room' if i%3==0 else 'glass',x,2.53,2,tw-.053,.147,2.211)
                box('stone',x-s*.48*tw,2.597,1.936,.133,.274,2.629)
                box('bare',x,2.619,1.5,tw,.139,.064)
            box('stone',s*1.588,2.586,1.903,.17,.302,3.274,.054)
        box('bare',0,3.096,3.456,w-.528,1.632,.192,.162)
        box(m,0,3.89,3.502,w-.572,.091,.189)
        box(lamp,0,3.864,3.374,w-.984,.067,.062)
        for i in range(9):
            x=(i-4)*(w-1)/8
            beam('alloy',(x,2.41,3.895),(x,3.871,3.53),.047,n=6)
    # Contrasting sill and recessed transom in the door opening.
    box('wire',0,-2.417,3.496,5.312,.186,.255)
    box(lamp,0,-2.549,3.466,3.117,.084,.057)
    box(m,0,-2.55,.244,4.777,.346,.157,.063)
    box('ceramic',0,0,3.857,w+.2,5.3,.411,.31)
    box(m,0,0,4.16,w+.26,5.36,.216,.34)
    # Chamfered cantilever on inclined stays. The long lit fascia
    # receives the destination sign in the game.
    box('wire',0,-3.46,4.14,w-.13,2.52,.196,.25)
    for j in range(6):
        x=(j-2.5)*(w-.92)/5
        beam('alloy',(x,-2.27,5.562),(x,-4.564,4.22),.072,n=6)
        box('alloy',x,-3.4,4.02,.109,2.53,.125)
        box(lamp,x,-3.411,3.96,.055,1.53,.05)
    box('wire',0,-4.77,4.485,w,.299,1.316,.104)
    for s in (-1,1):
        box('bare',s*(w+7.85)*.25,-4.892,4.478,(w-7.94)*.5,.11,.876)
        box(m,s*(w+7.85)*.25,-4.942,4.865,(w-7.94)*.5,.071,.167)
        for k in range(3):
            x=s*((w+7.85)*.25-.273+k*.282)
            beam(lamp,(x+.179*s,-4.994,4.286),(x,-4.994,4.562),.067,.133)
        box('wire',s*(h-.085),-3.498,4.487,.179,2.461,1.282,.053)
    airlock(b,w,m,lamp)
    return b


def cargo():
    b=base('cargo',11,'safety','light_amberline')
    # Standardised interlocking cargo pods in steel transfer racks.
    for i,x in enumerate((-3.62,0,3.62)):
        for j in range((2,1,3)[i]):
            y=.119
            z=5.32+j*2.12
            colour=('vermilion','stone','lagoon','safety')[(j+i)%4]
            b.box('wire',x,y,z,3.472,4.085,2.063,.13)
            b.box(colour,x,y,z,3.303,4.256,1.869,.075)
            for s in (-1,1):
                for u in range(9):
                    b.box(colour,x-1.44+u*.36,y+s*2.143,z,.17,.074,1.601)
                    b.box('bare',x+s*1.73,y-1.718+u*.425,z,.084,.106,1.75)
                for v in (-1,1):
                    b.box('alloy',x+s*1.6,-2.014,z+v*.877,.21,.136,.14)
            b.box('wire',x-.903,-2.082,z+.301,1.003,.125,.602)
            for k in range(4):
                b.box('ceramic',x-1.186+.177*k,-2.15,z+.34,.072,.056,.379)
    # Yellow travelling bridge, rails, trolley and suspended spreader.
    for s in (-1,1):
        x=5.42*s
        for y in (-2.08,2.1):
            b.beam('safety',(x,y,4.27),(x,y*.754,11.815),.318,.373)
            b.box('inconel',x,y,4.678,.502,.536,.81,.086)
        b.box('wire',x,0,11.805,.468,4.417,.379)
    for z in (12.004,12.992):
        b.box('safety',0,0,z,13.4,1.511,.237,.101)
    for s in (-1,1):
        for i in range(12):
            x=-6.48+i*1.08
            b.beam('safety',(x,.67*s,12.042+i%2*.909),(x+1.08,.67*s,12.951-i%2*.909),.122,.147)
        b.box('light_amberline',s*6.427,0,13.311,.195,.189,.392)
    b.box('wire',0,0,11.819,1.837,1.967,.742,.114)
    for x in (-.54,.54):
        for y in (-.62,.62):
            b.beam('wire',(x,y,11.52),(x,y*1.92,8.14),.043,n=6)
    b.box('safety',0,0,8.044,3.21,3.373,.268,.117)
    # Winch drum, motor package, jaw housings and a glazed control cabin
    # over the short stack. The hoist cables terminate on the drum rims.
    b.beam('bare',(-.954,-.96,11.778),(.954,-.96,11.778),.341,n=16)
    for s in (-1,1):
        for i in range(4):
            x=s*(.34+i*.131)
            b.beam('alloy',(x,-.96,11.778),(x+.054,-.96,11.778),.378,n=12)
        for v in (-1,1):
            b.box('wire',1.318*s,1.49*v,7.864,.475,.466,.351,.073)
            b.box('safety',1.358*s,1.49*v,7.65,.19,.398,.296)
            b.box('light_amberline',1.317*s,1.74*v,7.86,.277,.082,.102)
    b.box('wire',-3.183,-.539,11.311,2.231,2.706,.63,.128)
    b.box('glass',-3.183,-1.158,10.435,1.964,1.967,1.402,.229)
    for z in (9.774,11.089):
        b.box('safety',-3.183,-1.16,z,2.194,2.184,.219,.165)
    for i in range(3):
        x=-4.035+.854*i
        b.box('bare',x,-2.117,10.423,.107,.156,1.311)
        if i<2:
            b.box('light_room',x+.422,-2.15,10.693,.741,.026,.387)
    b.box('wire',-3.183,-2.259,11.019,2.059,.308,.153)
    b.box('light_amberline',-3.183,-2.427,11.019,1.633,.062,.074)
    b.bridge('bare',(-6.23,.7,13.112),(6.23,.7,13.112),10)
    b.finish()


def ice():
    b=base('ice',12,'lagoon','light_ice')
    for i,(x,r,h) in enumerate([(-3.8,1.6,10.77),(.094,2.014,16.104),(4.1,1.467,12.76)]):
        c=x,.375
        profile=[(4.25,r*.69),(4.936,r),(h,r)]
        for k in range(1,9):
            t=pi*k/16
            profile.append((h+r*sin(t),max(.001,r*cos(t))))
        b.lathe('ceramic',profile,36,c)
        b.lathe('lagoon',[(h-1.461,r+.026),(h-.485,r+.026)],36,c)
        for z in (5.133,7.04,h-.39):
            b.ring('alloy',z,r+.098,.145,.113,32,c)
        b.ring('light_ice',h-.679,r+.088,.103,.141,32,c)
        b.box('bare',x,.375,h+r,.58,.58,.237,.161)
        b.beam('light_ice',(x,.375,h+r+.104),(x,.375,h+r+.481),.111,n=10)
        for j in (-1,1):
            a=x+r*.48*j
            e=.282-.903*r
            b.beam('bare',(a,e,4.278),(a,e,h-.485),.113,n=10)
            b.beam('light_ice',(a,e-.11,5),(a,e-.11,h-2.311),.04,n=6)
        b.beam('lagoon',(x,-1.29,4.292),(x,-1.29,h-2.656),.43,n=12)
        # Return into the vessel above the radiator. The large insulated
        # riser is legible from the crossing, including the pipe collars.
        b.beam('lagoon',(x,-1.29,h-2.693),(x,-.392,h-2.693),.43,n=12)
        for t in (.0,.52):
            b.beam('alloy',(x,-1.29,h-3.59+t),(x,-1.29,h-3.44+t),.478,n=16)
        for k in range(5):
            b.box('weld',x,-1.821,k*.423+5.43,1.173,.747,.182,.06)
        b.box('bare',x,-1.859,6.291,1.041,.522,2.069)
        for k in range(4):
            xval=x-.457+k*.306
            b.box('alloy',xval,-2.183,6.282,.059,.114,1.961)
    for s in (-1,1):
        for j in range(2):
            x=s*(.58+j*1.032)
            for i in range(3):
                a=i*tau/3
                b.beam('stone',(x,-2.958,1.87),
                       (x+.209*cos(a),-2.958,1.87+.209*sin(a)),.04,.058)
            b.beam('lagoon',(x,-2.894,1.87),(x,-2.995,1.87),.095,n=8)
            b.beam('wire',(x,-2.69,2.877),(x,-2.784,2.877),.19,n=16)
            b.beam('ceramic',(x,-2.784,2.877),(x,-2.805,2.877),.144,n=16)
            b.beam('lagoon',(x,-2.818,2.877),(x+s*.083,-2.818,2.964),.031,.023)
    for s in (-1,1):
        for y in (-1.438,-2.414):
            b.beam('bare',(5.59*s,y,4.244),(5.59*s,y,8.94),.129,.129)
        b.beam('alloy',(5.59*s,-1.336,7.226),(5.59*s,-2.721,8.904),.12,.139)
        b.beam('lagoon',(4.72*s,-1.814,4.253),(4.72*s,-1.814,8.649),.191,n=10)
    for z in (8.05,8.57):
        b.beam('alloy',(-4.951,-1.81,z),(4.932,-1.81,z),.163,n=10)
    b.box('wire',0,-2.218,8.948,12.431,1.441,.189,.097)
    b.bridge('bare',(-6.12,-2.854,9.058),(6.12,-2.854,9.058),10,'lagoon')
    for i in range(2):
        b.box('weld',-5.781+i*.568,-2.787,6.707,.065,.112,4.87)
    for i in range(12):
        b.box('alloy',-5.498,-2.79,4.528+i*.374,.594,.095,.069)
    b.finish()


def farm():
    b=base('farm',13,'jade','light_grow')
    # Planted troughs sit behind tinted panes, with grow lamps above.
    for layer in range(3):
        z=4.27+layer*1.96
        b.box('stone',0,0,z,13.11,5.14,.235,.14)
        b.box('jade',0,0,z+.15,13.15,5.177,.091,.136)
        for s in (-1,1):
            b.box('glass',0,1.257*s,z+1,12.746,.14,1.827)
            b.box('bare',0,1.85*s,z+.389,12.771,1.136,.443,.087)
            b.box('light_grow',0,1.989*s,z+1.785,12.753,.141,.109)
            for i in range(21):
                x=-5.98+i*.6
                for j in range(8):
                    a=j*2.4+i*.75+layer*.26
                    p=cos(a)
                    q=sin(a)
                    extent=.132+j*.046
                    u=x+p*extent
                    y=s*1.81+q*extent
                    top=z+1.481+.161*cos(8*a)-j*.086
                    v=[(x,s*1.83,z+.493),(u+p*.121,y+q*.121,top-.134),
                       (u+q*.139-p*.076,y-p*.139-q*.076,top-.188),(u-q*.152-p*.071,y+p*.152-q*.071,top-.188),
                       (u-p*.081,y-q*.081,top-.012)]
                    b.add('leaf' if j%2 else 'jade',v,[(0,2,4),(0,4,3),(1,4,2),(1,3,4),(0,3,2),(1,2,3)])
    for s in (-1,1):
        b.box('hothouse',0,2.466*s,7.275,12.92,.045,5.934)
        b.box('hothouse',6.375*s,0,7.275,.083,4.869,5.934)
    for i in range(9):
        x=-6.4+i*1.6
        for s in (-1,1):
            b.box('ceramic',x,2.548*s,7.33,.137,.169,6.164)
        for j in range(12):
            a,c=pi*j/12,pi*(j+1)/12
            p=(x,2.56*cos(a),10.13+2.57*sin(a))
            q=(x,2.56*cos(c),10.13+2.57*sin(c))
            b.beam('stone',p,q,.161,.156)
            if i<8:
                b.beam('glass',(x+.8,*p[1:]),(x+.8,*q[1:]),1.5,.069)
    for s in (-1,1):
        # Close the semicircular roof with a radially framed fanlight.
        for j in range(12):
            a,c=pi*j/12,pi*(j+1)/12
            x=6.376*s
            p=(x,2.56*cos(a),10.13+2.57*sin(a))
            q=(x,2.56*cos(c),10.13+2.57*sin(c))
            b.add('glass',[(x,0,10.13),p,q],[(0,1,2) if s>0 else (0,2,1)])
            if j%2==0:
                b.beam('jade',(6.454*s,0,10.13),(6.454*s,*p[1:]),.093,.102)
    b.box('jade',0,0,12.712,13.18,.556,.229,.107)
    b.box('light_grow',0,-.272,12.761,12.799,.109,.078)
    # Irrigation feeds run along the end mullions, with one branch
    # manifold per growing tier and a low pressure return at the sill.
    for s in (-1,1):
        # The cut ends of the growing racks face the avenue. Close each
        # service shaft with a central access spine and twin return pipes.
        x=6.391*s
        b.box('bare',x,0,7.302,.286,3.124,5.938,.121)
        b.box('jade',x+.171*s,0,7.302,.17,1.254,5.937,.064)
        for i in range(3):
            z=5.28+1.96*i
            b.box('stone',x+.272*s,0,z,.127,1.147,1.704,.051)
            b.box('wire',x+.353*s,0,z+.486,.077,.951,.307)
            for j in range(i+1):
                b.box('light_grow',x+.391*s,.283-j*.218,z+.486,.047,.122,.123)
            for j in range(5):
                b.box('bare',x+.351*s,0,z-.564+j*.156,.092,.82,.067)
        for side in (-1,1):
            y=side*1.002
            b.beam('ceramic',(s*6.641,y,4.285),(s*6.641,y,10.055),.174,n=12)
            b.beam('alloy',(s*6.641,y,10.039),(s*6.641,side*1.906,10.039),.171,n=10)
            for i in range(4):
                z=4.369+1.88*i
                b.beam('jade',(s*6.641,y,z),(s*6.641,y,z+.166),.215,n=10)
                b.box('alloy',s*6.646,side*1.308,z+.084,.207,.586,.104)
            x,y=6.296*s,2.686*side
            b.beam('jade',(x,y,4.264),(x,y,10.303),.131,n=10)
            for i in range(3):
                z=4.545+1.96*i
                b.beam('alloy',(x,y,z-.121),(x,y,z+.163),.163,n=10)
                if s==1:
                    b.box('jade',0,y,z,12.516,.118,.129)
                b.box('bare',6.546*s,1.981*side,z+.573,.342,.636,.892,.044)
                for j in range(4):
                    b.box('stone',6.711*s,1.989*side,z+.345+j*.151,.126,.576,.063)
        b.beam('alloy',(6.541*s,-2.54,10.231),(6.541*s,2.54,10.231),.105,n=10)
    b.finish()


def residence():
    b=base('hab',11,'vermilion','light_coral')
    # Staggered terraces, a central lift spine, and little reading
    # lamps break up the silhouette and the pattern of windows at night.
    b.box('stone',.21,.24,10.731,1.377,4.75,12.966,.236)
    b.box('vermilion',.21,-2.217,10.763,1.121,.384,12.876,.097)
    b.box('wire',.21,-2.414,10.15,.721,.078,11.404)
    for x in (-.023,.443):
        b.box('light_coral',x,-2.487,10.21,.055,.076,11.161)
    for j in range(4):
        z=4.3+j*3.02
        b.box('wire',0,.245,z+1.532,9.94 if j<3 else 1.121,3.782,2.835,.58)
        for s in (-1,1):
            if j==3 and s==1:
                b.bridge('alloy',(.97,-2.46,z+.132),(5.227,-2.46,z+.132),5,'vermilion',1)
                b.bridge('alloy',(5.227,-2.46,z+.132),(5.227,2.284,z+.132),5,'vermilion',1)
                b.box('bare',2.355,.661,z+.823,2.91,2.708,1.526,.21)
                for k in range(8):
                    b.box('alloy',2.45,-.704,z+.214+k*.149,1.827,.079,.038)
                continue
            x=.197+s*3.1
            y=.18*(-1)**(j*3+s//2)
            b.box('glass',x,y,z+1.527,4.347,4.427,2.682,.483)
            for dz in (.141,2.863):
                b.box('stone',x,y,z+dz,4.811,5.071,.37,.55)
            for u in (-1,1):
                # The living room has a recessed framed balcony.
                for v in (-1,1):
                    b.box('stone',x+v*2.093,y+u*1.984,z+1.52,.299,.53,2.509,.092)
                for k in range(4):
                    dx=x-1.449+k*.966
                    if (k+3*j+s*u)%5 in (0,2,3):
                        b.box('light_room',dx,y+u*2.217,z+1.568,.897,.032,1.74)
                    b.box('bare',dx-.475,y+u*2.24,z+1.545,.059,.112,2.371)
                    # Venetian shades cast real slivers of shadow, with
                    # opening heights staggered across adjacent homes.
                    if (k+j+s*u)%3==0:
                        for n in range(3):
                            b.box('stone',dx,y+u*2.303,z+2.294-n*.142,.884,.177,.059)
                b.box('wire',x,y+u*2.327,z+2.45,3.912,.318,.18)
                b.box('bare',x,y+u*2.439,z+1.273,3.891,.157,.078)
                b.box('light_room',x+u*1.117,y+u*2.444,z+2.342,.946,.137,.046)
                b.box('stone',x,y+u*2.45,z+.506,3.927,.118,.431)
                b.bridge('wire',(x-1.864,y+u*2.517,z+.689),(x+1.864,y+u*2.517,z+.689),
                         5,'vermilion',.631)
            for k in range(7):
                b.box('vermilion' if j==1 else 'stone',x+s*2.241,y+k*.502-1.51,z+1.486,.302,.139,2.464)
    b.box('wire',.224,.21,17.226,1.737,4.98,.278,.18)
    exchanger(b,-2.901,.22,16.424,3.394)
    for i in range(2):
        h=19.81-i*1.384
        b.beam('alloy',(.224,i-1,17.24),(.224,i-1,h),.061,n=8)
        b.beam('light_coral',(.224,i-1,h),(.224,i-1,h+.217),.096,n=8)
    b.finish()


def arcade():
    b=base('arcade',13,'lagoon','light_ice')
    # The elevated pedestrian gallery looks across the avenue.
    b.box('glass',0,0,5.912,12.558,4.972,3.498,.48)
    for side in (-1,1):
        for j in range(9):
            x=-5.901+j*1.47
            b.box('alloy',x,2.501*side,5.894,.105,.13,3.173)
            b.beam('stone',(x,side*2.642,4.286),(x+.844,side*3.23,7.443),.164,.194)
            if j<8:
                b.box('light_room' if j in (1,2,5) else 'bare',x+.733,2.499*side,5.503,1.318,.037,.845)
                b.box('lagoon',x+.734,2.594*side,6.491,1.39,.314,.113)
        for z in (5.031,5.992):
            b.box('stone',0,side*2.569,z,12.021,.139,.093)
        b.box('light_ice',0,3.263*side,7.329,12.89,.082,.094)
    for z in (7.587,8.097):
        b.box('stone',0,0,z,13.719,6.894,.267,.589)
    b.box('wire',0,0,7.837,13.354,6.575,.318,.436)
    for i in range(14):
        x=-6+i*.939
        b.beam('lagoon',(x,-3.92,8.136),(x,3.2,8.136),.215,.353)
    # Skylit stair core and triangular braces, projecting end bay.
    b.box('glass',3.664,.163,9.425,4.196,4.988,2.643,.498)
    for i in range(9):
        b.box('bare',1.97+i*.418,.164,9.466,.123,5.159,2.531)
    b.box('ceramic',3.664,.163,10.922,4.752,5.573,.412,.588)
    exchanger(b,3.659,.548,11.127,3.62)
    b.bridge('bare',(-6.411,-3.294,8.218),(1.381,-3.294,8.218),7,'lagoon')
    b.bridge('bare',(-6.411,-3.294,8.218),(-6.411,3.294,8.218),5,'lagoon')
    for s in (-1,1):
        b.box('vermilion',s*6.238,0,5.926,.381,3.364,3.161)
        for y in (-1,1):
            b.beam('stone',(s*6.446,.17*y,4.236),(s*6.446,2.921*y,7.425),.199,.353)
    b.finish()


def atrium():
    b=base('atrium',14,'vermilion','light_amberline')
    # A stepped, circular lantern on the south edge of the square.
    for s in (-1,1):
        b.box('concrete',5.01*s,0,5.21,3.766,4.392,1.982,.485)
        for k in range(6):
            b.box('stone',s*(3.997+k*.387),0,5.487,.19,4.654,1.464,.06)
        b.box('vermilion',s*5.201,0,6.29,3.631,4.704,.235,.22)
    b.beam('wire',(0,0,4.247),(0,0,10.769),3.17,n=40)
    for k,r in enumerate((3.917,3.545)):
        z=4.33+k*3.137
        b.lathe('glass',[(z,r-.2),(z+2.886,r-.2)],48)
        for j in range(32):
            a=tau*j/32
            b.radial('stone',a,r-.109,z+1.443,.289,.118,2.921,.036)
            if (j+3*k)%5<3:
                b.radial('light_room',a+tau/64,r-.173,z+1.43,.042,.543,1.921)
        b.ring('stone',z+2.963,r+.39,.428,.939,48)
        b.ring('light_amberline',z+2.836,r+.439,.079,.11,48)
    b.lathe('stone',[(10.426,3.82),(10.753,3.821),(11.537,2.172),(11.537,.001)],48)
    b.ring('wire',11.527,2.22,.37,.78,40)
    for i in range(16):
        a=tau*i/16
        b.beam('alloy',(2.002*cos(a),2.002*sin(a),11.602),
               (3.791*cos(a),3.791*sin(a),10.795),.094,.104)
    b.ring('light_amberline',11.711,2.256,.063,.14,40)
    b.lathe('glass',[(11.543,1.772),(12.011,1.546),(12.31,.729),(12.364,.017)],32)
    for s in (-1,1):
        b.beam('bare',(1.517*s,0,11.784),(0,0,13.392),.083,.123)
        b.beam('bare',(0,1.517*s,11.784),(0,0,13.392),.083,.123)
    b.beam('alloy',(0,0,11.531),(0,0,15.366),.139,n=10)
    b.beam('light_amberline',(0,0,15.366),(0,0,15.797),.161,n=10)
    b.finish()




def skywalk():
    # Clear span of the enclosed footbridge across the plaza cut-through.
    # The game pitches the deck between each end's measured floor height.
    b=Batch(group('skywalk'))
    b.box('wire',0,0,.114,13.55,2.598,.242,.071)
    b.box('stone',0,0,2.703,13.58,2.973,.286,.138)
    b.box('lagoon',0,0,2.898,13.594,2.712,.107,.053)
    for s in (-1,1):
        b.box('glass',0,1.226*s,1.398,13.44,.106,2.393)
        b.box('alloy',0,1.258*s,.391,13.56,.285,.357)
        b.box('light_ice',0,1.413*s,.391,13.511,.061,.049)
        for k in range(11):
            x=-6.55+1.31*k
            b.box('stone',x,1.321*s,1.434,.095,.23,2.361)
            if k<10:
                b.beam('bare',(x,1.372*s,.622+k%2*1.916),(x+1.317,1.372*s,2.538-k%2*1.916),.076,.131)
                b.box('alloy',x+.653,1.302*s,1.115,1.257,.073,.072)
                b.box('light_room' if k%4 in (1,2) else 'bare',
                      x+.65,1.286*s,2.206,1.196,.035,.448)
                b.box('lagoon',x+.652,1.481*s,2.469,1.253,.281,.079)
                if s==1:
                    b.box('bare',x,0,-.047,.138,2.638,.174)
            if k in (0,10):
                b.box('vermilion',x,0,1.44,.371,3.073,3.089,.093)
        b.box('light_room',0,.839*s,-.024,12.91,.183,.094)
        b.beam('alloy',(-6.51,.363*s,-.089),(6.51,.363*s,-.089),.114,n=10)
        for k in range(6):
            x=-6.55+2.62*k
            b.beam('lagoon',(x-.096,.363*s,-.089),(x+.096,.363*s,-.089),.153,n=10)
    b.finish()

PALETTE['hothouse']=((.056,.286,.217),.17,.19)
cargo()
ice()
farm()
residence()
arcade()
atrium()
skywalk()
export('sol_districts')

