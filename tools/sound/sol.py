"""Afterglow — original score, no samples. Run with Python 3, numpy, scipy, imageio-ffmpeg.
python tools/sound/sol.py trailer|explore|race|all
"""
from pathlib import Path
import re
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'shots'
AUDIO = ROOT/'public/assets/audio'
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000
TAU = np.pi*2
# Close, suspended voicings of B minor. First number in each row is the bass.
B = (35, 54, 57, 61, 62, 66)   # Bm9
G = (31, 55, 59, 62, 66, 69)   # Gmaj9
D = (38, 54, 57, 62, 64, 69)   # Dadd9
A = (33, 52, 57, 59, 61, 64)   # Aadd9
E = (28, 52, 55, 59, 62, 66)   # Em9
F = (30, 52, 54, 57, 61, 64)   # F#m7
S = (33, 52, 57, 59, 62, 64)   # Asus4/9
T = (26, 54, 57, 62, 66, 76)   # Dadd9 / low D
U = (35, 54, 59, 62, 64, 66)   # Bm11
# Wavetables used by small detuned ensembles. Upper partials taper to avoid aliasing.
def table(amount):
    x = np.arange(16384)/16384
    s = sum(np.sin(TAU*x*h)*(1-h/(amount+1))/h**1.1 for h in range(1,amount+1))
    return (s/np.max(abs(s))).astype('f')
WARM, EDGE = table(5), table(20)
def wave(phi, tab=WARM):
    return tab[(phi*16384).astype('i') & 16383]
def hz(n):
    return 440*2**((n-69)/12)
def axis(length):
    return np.arange(round(length*SR))/SR
def env(t, a, r):
    return np.minimum(1,t/a)*np.minimum(1,(t[-1]-t)/r)
def filt(x, band, mode='bandpass', order=2):
    return signal.sosfilt(signal.butter(order,band,mode,fs=SR,output='sos'),x)
def noise(t, band):
    s = filt(rng.standard_normal(len(t)), band)
    return s/max(s.std(),.0001)
def arc(t, f0, f1, bend):
    return TAU*(f1*t+(f0-f1)*bend*(1-np.exp(-t/bend)))
def init(seconds, seed, bpm):
    global rng, music, beats, effects, send, pulse, length
    length = seconds
    rng = np.random.default_rng(seed)
    music, beats, effects, send = np.zeros((4,2,(seconds+6)*SR), dtype='f')
    pulse = 60/bpm
def lay(bus, at, s, pan=0, wet=0):
    i = round(at*SR)
    n = min(len(s),bus.shape[1]-i)
    if n<=0: return
    j = max(0,-i)
    if j>=n: return
    data = s[j:n]
    p = pan if np.isscalar(pan) else pan[j:n]
    for side in range(2):
        tap = np.sqrt(.5+(side-.5)*p)*data
        bus[side,i+j:i+n] += tap
        if wet: send[side,i+j:i+n] += tap*wet

def chord(at, c, duration, level, attack=.24, release=.75, brass=False):
    # Panned pairs with independent phase, vibrato rate and tuning.
    t = axis(duration+release)
    amp = env(t,attack,release)*level
    shade = np.interp(t,[0,attack,duration,t[-1]],[0,.6 if brass else .13,.24 if brass else .06,0])
    for idx,n in enumerate(c[1:]):
        spread = .31 + idx*.10
        for side in (-1,1):
            phi = hz(n)*t*(1+side*.002*rng.uniform(.7,1.2))+rng.random()
            phi += .029*np.sin(TAU*(rng.uniform(3.8,5)*t+rng.random()))
            s = wave(phi)+shade*wave(phi,EDGE)
            lay(music,at,s*amp*(1-idx*.05),spread*side,.42)

def lead(at, n, dur, level, pan=0, soft=False):
    t = axis(dur+.23)
    for side in (-1,0,1):
        phi = hz(n)*(t*(1+side*.0028)+.00008*np.sin(t*31+side)*np.minimum(t*2,1))
        phi -= .13*(1-np.exp(-42*t))
        body = wave(phi+side*.17) + (.11 if soft else .47)*wave(phi+side*.17,EDGE)
        amp = env(t,min(dur*.32,.07 if soft else .032),.23)*(.7+.3*np.exp(-t*3))
        lay(music,at,level*amp*body,pan+.34*side,.60)

def glass(at, n, level, pan=0, span=1.3):
    t = axis(span)
    phase = TAU*hz(n)*t
    env0 = env(t,.003,span*.33)
    shape = np.sin(phase+.77*np.exp(-t*25)*np.sin(phase*2.006))
    shape += .23*np.sin(phase*2.014)*np.exp(-t*11)
    shape += .18*np.sin(phase*3.982+.1)*np.exp(-t*18)
    shape *= env0*level*np.exp(-4*t/span)
    lay(music,at,shape,pan,.77)
    lay(music,at+pulse*.75,shape*.23,-pan,.25)
    lay(music,at+pulse*1.5,shape*.098,pan,.15)

def bass(at, n, dur, level, drive=.2):
    t = axis(dur)
    phi = hz(n)*t+.04*(1-np.exp(-t*90))
    s = np.sin(TAU*phi)+.35*wave(2*phi)+(drive*.82*np.exp(-t*5))*wave(2.003*phi,EDGE)
    s += drive*.24*wave(4*phi)
    lay(music,at,np.tanh(s*1.1)*env(t,.008,min(.10,dur*.32))*level)

def kick(at, level, f=49):
    t = axis(.53)
    s = np.sin(arc(t,204,f,.016))+.16*np.sin(arc(t,390,f*2,.023))
    s += noise(t,(1300,5990))*.15*np.exp(-t*210)
    lay(beats,at,level*env(t,.0015,.09)*np.exp(-t*8)*np.tanh(s*1.6),0,.08)
def rim(at, level, size=1):
    t = axis(.39*size)
    wood = np.sin(arc(t,329,163,.009))*.89*np.exp(-t*32)
    air = noise(t,(730,7100))*.54*np.exp(-t*19/size)
    claps = sum(np.exp(-np.abs(t-off)*250) for off in (.003,.015,.028))
    clap = noise(t,(650,2180))*.5*claps
    lay(beats,at,level*env(t,.0015,.04)*(wood+air+clap),.07,.55)
def hat(at, level, pan, span=.072):
    t = axis(span)
    s = noise(t,(6220,12500))*.68 + noise(t,(3110,5600))*.18
    lay(beats,at,level*s*env(t,.001,.015)*np.exp(-t*4/span),pan,.19)
def drum(at, level, n, pan):
    t = axis(.82)
    f = hz(n)
    tone = np.sin(arc(t,1.86*f,f,.025))+.47*np.sin(arc(t,3*f,1.58*f,.01))*np.exp(-t*11)
    s = tone*np.exp(-t*6)+.27*noise(t,(130,4100))*np.exp(-t*34)
    lay(beats,at,level*env(t,.002,.14)*s,pan,.48)

def drive(at,c,level=1,dense=False):
    # Small time and velocity variations on sixteenths, anchored kick transients.
    for i in range(16):
        off = i*.125
        if i in (0,4,8,12) or (dense and i==14):
            kick(at+off,level*(.52 if i!=14 else .28))
        if i in (4,12):
            rim(at+off+.008,.264*level)
        if i%2 or dense or i in (2,6,10,14):
            hat(at+off+rng.uniform(.001,.006),level*(.037 if i%2 else .077),
                -.4 if i%2 else .25,.18 if i in (6,14) else .061)
        if i in [1,2,3,5,6,7,9,10,11,13,14]:
            bass(at+off,c[0]+(12 if i in (3,7,11) else 0),.123,.28*level,1)
        if i%2==0 or (dense and i%4==3):
            glass(at+off+.003,c[(1,3,5,2,4,3,5,3)[i//2]]+(12 if i%2 else 0),
                  .14*level*(.6 if i%2 else 1),np.sin(i*1.3)*.53,.48)

def lift(at, dur, level, pan=.45, reverse=False):
    t = axis(dur)
    amp = np.exp(-t*5.4/dur)*env(t,.016,.08)
    s = .48*noise(t,(190,1600))+.27*noise(t,(4200,12200))+.55*noise(t,(70,420))
    s *= level*amp
    lay(effects,at,s[::-1] if reverse else s,np.linspace(-pan,pan,len(t)),.39)
def hit(at, level):
    t = axis(2.67)
    s = np.sin(arc(t,114,36.71,.06))+.38*np.sin(arc(t,207,73.41,.06))
    s = (np.tanh(s)*np.exp(-t*2.2)+.31*noise(t,(49,285))*np.exp(-t*5))*env(t,.008,.2)
    lay(effects,at,s*level,0,.34)
    lift(at,1.83,level*.48)
def flyby(at,dur,level):
    t = axis(dur)
    curve = np.tanh((t-.53*dur)*9/dur)
    phase = np.cumsum(120+28*t/dur-53*curve)*TAU/SR
    motor = .49*np.sin(phase)+.18*np.sin(phase*3)+.11*np.sin(phase*5.03)
    ground = .58*noise(t,(70,360))+.23*noise(t,(245,3000))+.079*noise(t,(3670,5300))
    s = (motor+ground)*np.exp(-abs(t-.535*dur)*5/dur)*level*env(t,.12,.16)
    lay(effects,at,s,.88*curve,.22)
def ping(at, n, level, span=.33):
    t = axis(span)
    phi = TAU*hz(n)*t
    s = np.sin(phi)+.17*np.sin(2*phi)+.13*np.sin(3*phi)*np.exp(-t*15)
    lay(effects,at,s*env(t,.004,.056)*np.exp(-t*4/span)*level,0,.30)
def sand(at,dur,level,launch=False):
    t = axis(dur)
    for side in (1,-1):
        lfo = .76+.16*np.sin(9.2*t+side)+.07*np.sin(27.4*t)
        low = noise(t,(32,136))+.55*noise(t,(140,490))
        air = noise(t,(550,2800))
        s = (low+air*.32)*lfo
        if launch:
            s = np.tanh((s+.2*noise(t,(70,6000)))*1.36)
            s *= np.interp(t,[0,.27,1.2,dur],[.5,1,.85,.07])
        else:
            s += .26*noise(t,(240,331))*np.sin(t*5)
            s += .067*noise(t,(2450,5980))*(1+np.sin(94*t))
        lay(effects,at,s*level*env(t,.025 if launch else .16,.52),side*.66,.14)


def trailer():
    init(36, 606, 120)
    hit(0,.47)
    flyby(.01,1.6,.41)
    flyby(2.06,1.87,.33)
    for at,c in enumerate((B,G)):
        chord(2*at,c,1.73,.089,brass=True)
        drive(2*at,c,.86)
    for at,n,d in [(0,66,.64),(.75,69,.22),(1,74,.82),(2,73,.37),(2.5,69,.60),(3.25,66,.6)]:
        lead(at,n,d,.129)
    lift(2.7,1.30,.132,reverse=True)
    # A half-time revoicing, with a bare sky over the middle two bars.
    for i,c in enumerate((D,A,E)):
        at = 4+2*i
        chord(at,c,1.86,.082,.22,1.35)
        bass(at,c[0],1.88,.193)
        glass(at,c[1],.227,-.23,2.5)
        glass(at+.5,c[3],.122,.30,1.97)
    for at,n in [(4,78),(4.75,81),(5,76),(6,73),(6.75,71),(7.5,69),(8,71),(9,74),(9.5,76)]:
        glass(at,n,.235,.11,1.87)
    drum(4,.31,43,-.12)
    for at,n in [(8,40),(8.75,47),(9.25,43),(9.5,40),(9.75,35)]:
        drum(at,.24,n,np.sin(at*15)*.26)
    lift(8.24,1.76,.206,reverse=True)
    hit(10,.42)
    flyby(10.15,2.2,.221)
    for i,c in enumerate((U,G,A)):
        at = 10+2*i
        chord(at,c,1.91,.078,.14,.62,True)
        drive(at,c,.86,i==2)
    for at,n,d in [(10,66,.58),(10.75,69,.21),(11,74,.78),(12,78,1.09),
                   (13.25,76,.2),(13.50,74,.32),(14,73,.52)]:
        lead(at,n,d,.124)
    for i,n in enumerate((69,73,76,81)):
        ping(14.75+.126*i,n,.341,.54)
    lift(14.75,1.25,.17,reverse=True)
    # Storm moment, radio relative to the wind. A brief vacuum at 19.62.
    hit(16,.58)
    chord(16,E,1.9,.048,.13)
    sand(16,3.69,.198)
    ping(16.69,71,.165)
    ping(16.92,66,.21,.53)
    chord(18,F,1.44,.079,.93,.15,True)
    for i,off in enumerate([0,.48,.74,.97,1.125,1.25,1.375,1.50]):
        drum(18+off,.21+i*.024,(42,45,49,42)[i%4],.2*np.sin(i))
    lift(18.15,1.50,.23,reverse=True)
    # Rally and countdown. Leave room for the three two-tone pips before ignition.
    hit(20,.57)
    for i,c in enumerate((B,G)):
        at = 20+2*i
        chord(at,c,1.83,.084,.091,.48,True)
        drive(at,c,1.08,True)
    flyby(20.29,1.31,.24)
    flyby(22.29,1.47,.26)
    for at,n,d in [(20,66,.58),(20.75,69,.18),(21,74,.69),(22,78,.60),
                   (22.75,81,.21),(23,83,.71)]:
        lead(at,n,d,.133)
    kick(24,.53)
    chord(24,S,.41,.091,.053,.22,True)
    bass(24,S[0],.54,.28)
    for i in range(3):
        at = 24.5+.5*i
        ping(at,78,.222,.20)
        ping(at,66,.129,.29)
    lift(25.20,.8,.197,reverse=True)
    # Main engines and ascending theme. Shift from B minor to its relative major.
    hit(26,.64)
    ping(26,86,.276,.46)
    sand(26.02,5.88,.228,True)
    for i,c in enumerate((T,G,S)):
        at = 26+2*i
        chord(at,c,1.92,.108,.092,.7,True)
        bass(at,c[0],1.91,.21)
        for off in (.0,.75,1.5):
            kick(at+off,.41)
            drum(at+off,.226,c[0]+12,-.34)
        for j in range(8):
            glass(at+j*.25,c[(2,3,5,4)[j%4]]+12,.129,-.33 if j%2 else .33,.66)
    for at,n,d in [(26,74,1.19),(27.25,76,.56),(28,78,.69),(28.75,79,.19),
                   (29,81,1.50),(30.75,76,.21),(31,73,.55)]:
        lead(at,n,d,.14)
        lead(at,n-12,d,.081,-.22,True)
    lift(30.53,1.47,.177,reverse=True)
    # The last note is allowed to decay before the file ends.
    hit(32,.62)
    chord(32,T,1.4,.102,.099,1.96,True)
    bass(32,38,1.69,.193)
    lead(32,74,1.04,.147,.1,True)
    for i,n in enumerate((66,69,74,78)):
        glass(32+i*.25,n,.278,-.3+i*.2,2.75)
    glass(33.5,86,.130,.06,2.42)

def explore():
    # 40 bars, five phrases: widely spaced Rhodes and bowed synth, more rhythmic
    # as the vehicle reaches the caldera. Reverb tails fold over bar one.
    init(100, 962, 96)
    sections = [
        [B,G,D,A,E,G,S,A],
        [D,F,G,E,U,A,G,G],
        [E,G,B,A,D,D,G,S],
        [G,A,U,F,E,G,D,A],
        [B,B,G,G,D,A,E,S],
    ]
    for ix,section in enumerate(sections):
        for i,c in enumerate(section):
            at = (ix*8+i)*4*pulse
            chord(at,c,2.46,.053,.86,1.33)
            bass(at,c[0],2.49,.113)
            if ix in (1,3,4):
                glass(at,c[1],.103,-.45,2.71)
                glass(at+.31,c[4],.086,.35,2.75)
            if ix in (2,3):
                for j in range(8):
                    n = c[(1,3,4,2,5,2,4,3)[j]]
                    glass(at+j*pulse*.5,n,.065*(.7+rng.random()*.44),np.sin(j)*.46,.94)
                kick(at,.112)
                if i%2==0: drum(at+pulse*2.5,.071,c[0]+12,-.18)
                if ix==3:
                    rim(at+pulse*2,.064)
                    for j in range(8): hat(at+j*.5*pulse,.021,.35 if j%2 else -.40)
            if ix in (0,4) or i in (1,4):
                glass(at+pulse*.25,c[5],.12,.28,3.49)
                glass(at+pulse*2.5,c[3]+12,.06,-.27,2.80)
    for ix,notes in enumerate([
        [(0,66),(1.5,69),(2,74),(4,73),(5,69),(6.5,66),(10,64),(15,61),
         (16,59),(21,62),(22,66),(24,69),(28,64)],
        [(1,74),(3,76),(5,69),(9,71),(11,74),(12,67),(13.5,66),(20,64),(27,62)],
        [(2,71),(5,74),(9,78),(14,76),(21,69),(24,71),(27,74)],
        [(2,74),(4,76),(8,78),(11,71),(13,69),(16,67),(19,66),(24,62),(28,64)],
        [(0,66),(1.5,69),(2,74),(4,73),(5,69),(6.5,66),(9,62),(16,54),(18,62),(22,61)],
    ]):
        for i,(offset,n) in enumerate(notes):
            at = ix*20+offset*pulse
            glass(at,n,.12 if ix!=2 else .07,.13,2.61)
            if ix in (2,3) and (i+1<len(notes)):
                lead(at,n-12,min(1.28,pulse*(notes[i+1][0]-offset)*.79),.046,.05,True)

def race():
    init(48,120,120)
    for i,c in enumerate([B,G,D,A,U,G,E,S, E,G,B,A,E,G,D,A, U,G,D,A,E,G,S,A]):
        at = i*2
        chord(at,c,1.85,.067,.16,.62,i>=16)
        if i not in (14,15):
            drive(at,c,.86,i%4==3 or i>=16)
        else:
            bass(at,c[0],1.93,.21)
            glass(at,c[3]+12,.18,.12,2)
            for j in range(2+6*(i-14)):
                drum(at+j/(1 if i==14 else 4),.21+j*.014,c[0]+12,np.sin(j)*.22)
        if i%4==0:
            lift(at,1.74,.132)
        if i%8==7:
            lift(at+.1,1.90,.13,reverse=True)
    for offset,theme in [
        (0,[(0,66,.58),(.75,69,.19),(1,74,.76),(2,73,.38),(2.5,69,.51),(3.25,66,.55),
            (4,62,1.1),(5.5,64,.3),(6,61,1.15)]),
        (8,[(0,66,.61),(.75,69,.18),(1,74,.63),(2,78,.74),(3,74,.51),(4,71,1.3),(6,69,.58)]),
        (32,[(0,74,.91),(1,78,.66),(2,79,.59),(2.75,78,.15),(3,74,1),(4,69,.61),(4.75,74,.21),
             (5,76,1.11),(6.5,73,.7)]),
        (40,[(0,71,.80),(1,66,.57),(2,62,1),(3.25,66,.55),(4,69,.60),(5,74,.70),(6,73,.91)]),
    ]:
        for off,n,d in theme:
            lead(offset+off,n,d,.086)

def measure(path):
    result = subprocess.run([FF,'-hide_banner','-nostats','-i',str(path),'-af',
                             'ebur128=peak=true','-f','null','-'],capture_output=True,check=True)
    log = result.stderr.decode(errors='replace').split('Summary:')[-1]
    return [float(re.search(key+r'\s*(-?\d+\.\d+)',log)[1]) for key in ('I:', 'Peak:', 'LRA:')]

def render(name):
    # A filtered stereo room, plus three discrete reflections off the walls.
    for side in range(2):
        t = axis(2.87)
        ir = noise(t,(210,6800))*np.exp(-2.71*t)*env(t,.062,.24)
        ir[:int(SR*.023)]=0
        ir *= .23/np.linalg.norm(ir)
        for ts,g in ((.042,.17),(.073,.107),(.133,.08)):
            ir[round((ts+.011*side)*SR)] += g
        tail = signal.oaconvolve(send[side]*.74+send[1-side]*.26,ir.astype('f'))
        music[side] += tail[:music.shape[1]]
    total = length*SR
    if name=='trailer':
        timeline = np.arange(total)/SR
        music[:,:total] *= np.interp(timeline,[0,4,4.3,9.4,10,14.7,14.8,15.44,16,19.53,19.73,19.96,20,
                                        24.27,24.47,25.82,26,31.68,31.88,32,36],
                                       [1,1,1.1,.96,1,1,.71,.73,1,1,.09,.09,1,1,.1,.1,1,1,.36,1,1])
        beats[:,:total] *= np.interp(timeline,[19.53,19.65,19.99,20],[1,.04,.04,1])
        effects[:,:total] *= np.interp(timeline,[16,16.5,19.50,19.65,19.99,20],[1,.76,.86,.04,.04,1])
    else:
        for bus in (music,beats,effects):
            bus[:,:6*SR] += bus[:,total:]
    mix = music[:,:total]+beats[:,:total]+effects[:,:total]
    for side in range(2):
        x = filt(mix[side],27,'highpass')
        # Broad presence shelf and a cut where the low strings meet the motor.
        x += .84*filt(x,1200,'highpass',1)
        x -= .19*filt(x,(160,410),order=1)
        mix[side] = x
    if name=='trailer':
        mix[:,-SR:] *= np.linspace(1,0,SR)**1.37
    else:
        mix[:,:240] *= np.linspace(0,1,240)
        mix[:,-240:] *= np.linspace(1,0,240)
    # Stereo-linked compression; short lookahead limiter protects transients.
    def control(threshold,ratio,size,release):
        peak = ndimage.maximum_filter1d(np.max(np.abs(mix),axis=0),size,origin=-size//3)
        gain = np.maximum(1,peak/threshold)**(1/ratio-1)
        a = 1-np.exp(-1/(SR*release))
        slow = signal.lfilter([a],[1,a-1],gain,zi=[1-a])[0]
        return np.minimum(slow,gain)
    mix *= control(.78,2.25,1300,.13)
    mix *= control(1.07,8,430,.065)
    raw = OUT/f'sound-{name}.wav'
    wavfile.write(raw,SR,mix.T.copy())
    lufs,peak,_ = measure(raw)
    target = -14 if name=='trailer' else -19
    gain = 10**((target-lufs)/20)
    mix *= gain
    ceiling = .76 if name=='trailer' else .48
    mix *= control(ceiling,90,366,.06)
    assert np.isfinite(mix).all() and np.max(np.abs(mix))<.90
    dst = OUT/'score.wav' if name=='trailer' else AUDIO/f'sol-{name}.ogg'
    if name=='trailer':
        wavfile.write(dst,SR,np.rint(mix.T*32767).astype('int16'))
    else:
        wavfile.write(raw,SR,mix.T.copy())
        subprocess.run([FF,'-y','-loglevel','error','-i',str(raw),'-c:a','libvorbis','-q:a','5',str(dst)],check=True)
    print(dst.name,'integrated, peak, range',measure(dst),'section rms', np.round(
          20*np.log10(np.sqrt(np.mean(mix.reshape(2,-1,2*SR)**2,axis=(0,2)))),1),flush=True)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    mode = sys.argv[1] if len(sys.argv)>1 else 'all'
    for key,fn in [('trailer',trailer),('explore',explore),('race',race)]:
        if mode in ('all',key):
            fn()
            render(key)

