"""K-4 search unit. glTF +Z forward. Separate nacelles and ducted fans."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sol_flight import start,group,Batch,PALETTE,export,tau,cos,sin
start()
PALETTE.update({
 'ivory':((.87,.805,.602),.21,.29),'chilli':((.96,.12,.028),.27,.31),
 'tread':((.027,.04,.057),.15,.53),'screen':((.01,.045,.077),.57,.2),
 'light_optic':((.16,.92,1.),.12,.12),'light_rescue':((1.,.24,.04),.29,.28)})
# Capsule shell with axial knee seams, removable inverter and isolation rails.
g=group('kite')
b=Batch(g)
b.box('tread',0,0,.59,1.11,1.23,.53,.179)
b.box('ivory',0,0,.75,1.08,1.31,.5,.192)
b.box('chilli',0,0,.61,1.139,1.346,.133,.056)
b.box('wire',0,-.603,.755,1.032,.26,.406,.11)
b.box('screen',0,-.686,.76,.972,.14,.358,.056)
for s in [-1,1]:
    # Gimballed binocular sensors, each with a separate glass element and eyelight.
    x=s*.219
    for m,y,r in [('bare',-.77,.158),('inox',-.794,.136),('light_optic',-.813,.115),('screen',-.83,.087)]:
        b.beam(m,(x,y+.04,.76),(x,y,.76),r,n=28)
    b.beam('light_optic',(x-.029,-.83,.805),(x-.029,-.843,.805),.026,n=16)
    b.box('bare',s*.385,.536,.68,.16,.29,.36,.046)
    b.box('light_rescue',s*.385,.691,.69,.097,.04,.22,.015)
    b.box('wire',s*.396,.091,.992,.125,.57,.038,.015)
    for k in range(7):
        b.box('inconel',s*.396,.317-.076*k,1.025,.098,.042,.042,.009)
    for k in [-1,1]:
        x,y=s*.407,k*.413
        # Outboard fan duct with replaceable leading edge panels.
        dx,dy=s*1.096,k*.81
        b.beam('tread',(x,y,.66),(dx,dy,.74),.17,.20,bevel=.042)
        b.beam('inox',(x,y,.785),(dx,dy,.85),.107,.064,bevel=.012)
        b.beam('copper',(x+.043*s,y,.56),(dx,dy,.65),.038)
        origin=(dx,dy)
        b.ring('tread',.735,.502,.231,.066,40,origin)
        b.ring('ivory',.823,.515,.094,.068,40,origin)
        b.ring('chilli',.729,.515,.079,.045,40,origin)
        b.ring('light_optic',.640,.505,.033,.044,40,origin)
        for j in range(4):
            a=j*tau/4+.28
            b.beam('bare',(dx,dy,.681),(dx+.46*cos(a),dy+.46*sin(a),.681),.021)
            ax=dx+.48*cos(a);ay=dy+.48*sin(a)
            b.beam('inox',(ax,ay,.863),(ax,ay,.891),.025)
        b.beam('tread',(dx,dy,.626),(dx,dy,.843),.123,n=24)
        b.beam('safety',(dx,dy,.835),(dx,dy,.891),.096,n=16)
        f=Batch(group('impeller_'+str(int(s>0)*2+int(k>0)),g,(dx,dy,.78)))
        for j in range(7):f.radial('alloy',j*tau/7,.267,0,.32,.09,.022,.012)
        f.finish()
        # Twin landing struts, piston rods, pivot covers and replaceable skids.
        b.beam('bare',(x,y,.572),(s*.65,k*.579,.136),.092,.11,bevel=.024)
        b.beam('inox',(s*.398,k*.18,.44),(s*.61,k*.54,.127),.04)
        b.beam('chilli',(s*.614,k*.57,.137),(s*.721,k*.57,.137),.068,n=12)
    b.box('tread',s*.653,0,.064,.164,1.557,.113,.04)
    b.box('ship_lip',s*.65,0,.111,.119,1.377,.048,.014)
    b.box('safety',s*.64,-.709,.145,.131,.151,.065,.021)
b.box('chilli',0,.071,.984,.545,.77,.118,.049)
b.box('ivory',0,.021,1.046,.383,.103,.017,.003)
b.box('ivory',0,.021,1.045,.103,.383,.017,.003)
b.beam('bare',(0,.499,.91),(0,.499,1.151),.087,n=24)
b.beam('light_rescue',(0,.499,1.151),(0,.499,1.293),.064,n=24)
b.beam('bare',(0,.499,1.29),(0,.499,1.327),.078,n=24)
b.box('bare',0,.653,.721,.495,.103,.31,.04)
for i in range(4):
    b.box('light_optic',(i-1.5)*.105,.717,.71,.08,.045,.136,.016)
b.finish()
export('sol_kite')
