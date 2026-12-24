"""Return Arc. Original 176-second score and sound design for the flight director.

Run python tools/sound/flight.py from the repository root. Uses the synthesis
primitives and dependencies in sol.py, with no sample or network dependencies.
All event markers below are in the director's screen-time clock, not MET.
"""
from functools import lru_cache
import re
import subprocess
import sys
import time

import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile

if __package__:
    from . import sol as s
else:
    import sol as s

SR = s.SR
TAU = s.TAU
DURATION = 176
WAV = s.OUT / 'flight.wav'
OGG = s.ROOT / 'public/audio'
s.init(DURATION, 507414, 90)
rng = s.rng
rng2 = np.random.default_rng(2873)
mel, perc, fx = s.music, s.beats, s.effects
B, G, D, A, E, F, S, T, U = s.B, s.G, s.D, s.A, s.E, s.F, s.S, s.T, s.U
Bm = (35, 47, 54, 59, 62, 69)
Gs = (31, 50, 55, 59, 62, 66)
Da = (33, 50, 54, 57, 62, 64)
As = (33, 45, 52, 57, 62, 64)
Em = (28, 47, 52, 55, 59, 66)
Fs = (30, 49, 54, 57, 61, 64)
Cs = (37, 49, 54, 57, 61, 66)


def curve(t, anchors):
    """Time/value pairs including absolute-time level and pitch envelopes."""
    return np.interp(t, anchors[::2], anchors[1::2])


def breathe(t, rate):
    # Aperiodic modulation for bow pressure, jet turbulence and wind.
    a = rng2.uniform(-1, 1, int(t[-1]*rate)+3)
    return np.interp(t*rate, np.arange(len(a)), a)


@lru_cache(None)
def timbre(note, family):
    """Two dynamic levels of a band-limited string, horn or vocal formant table."""
    fund = s.hz(note)
    phase = np.linspace(0, TAU, 16384, endpoint=False)
    soft, loud = np.zeros_like(phase), np.zeros_like(phase)
    peaks = {
        'bow': [(320, 140, .52), (610, 160, 1), (1520, 400, .63), (2780, 710, 1.6)],
        'horn': [(480, 220, 1.2), (1030, 280, .75), (2160, 580, .36)],
        'vowel': [(445, 96, 2.6), (899, 174, 1), (2660, 340, .78)],
    }
    for k in range(1, min(38, int(13500/fund))+1):
        hz = fund*k
        resonance = sum(amp*np.exp(-.5*((hz-f)/wd)**2) for f, wd, amp in peaks[family])
        level = (.67+resonance) / (k**.89)
        partial = level*np.sin(k*phase+.18*np.sin(k*1.713))
        soft += partial*np.exp(-hz/1150)
        loud += partial*np.exp(-hz/(4700 if family == 'bow' else 3150))
    norm = .43 / np.sqrt(np.mean(loud*loud))
    return (soft*norm).astype('f'), ((loud-soft)*norm).astype('f')


def section(at, note, dur, gain, pan, family='bow', attack=.32, release=.52,
            pressure=.58, players=3):
    # Independent tuning drift, vibrato onset and evolving harmonic spectrum.
    bright, edge = timbre(note, family)
    t = s.axis(dur+release)
    shape = s.env(t, min(attack, .9*dur), release)
    swell = curve(t, [0,.26, .25*dur,.75, .85*dur,1, dur+release,.18])
    for i in range(players):
        detune = (i-(players-1)/2)*.0026 + rng.uniform(-.0009,.0009)
        phase = s.hz(note)*(t*(1+detune) + .00038*breathe(t, 1.5)) + rng.random()
        vibrato = np.sin(TAU*(t*rng.uniform(4.34,5.35)+rng.random()))
        phase += (.000125*s.hz(note))*vibrato*np.minimum(t*2.5,1)
        waveform = s.wave(phase,bright) + s.wave(phase,edge)*swell*pressure
        waveform *= shape * (.8+.2*swell) * (1+.11*breathe(t,3.11))
        x = np.clip(pan+(i-(players-1)/2)*.29,-.92,.92)
        s.lay(mel,at+rng.uniform(0,.018),waveform*gain/np.sqrt(players),x,.73)


def sustain(at,dur,chord,gain,pressure=.57,attack=.62,release=.8):
    for i,n in enumerate(chord[1:]):
        section(at,n,dur,gain*(1-.055*i),(.22,.51,-.12,-.51,-.34)[i],
                attack=attack,release=release,pressure=pressure)
    t = s.axis(dur+.4)
    phi = s.hz(chord[0])*t
    low = np.sin(TAU*phi) + .52*s.wave(2.001*phi) + .21*s.wave(3*phi)
    s.lay(mel,at,low*s.env(t,min(.56,attack),.56)*gain*1.32,0,.14)


def line(sequence,level,bright=.6,horn=False):
    for at,n,d in sequence:
        section(at,n,d,level,-.28,'bow',min(.26,.28*d),min(.57,d*.4),bright,4)
        if horn:
            section(at,n-12,d,level*.84,.23,'horn',min(.34,.31*d),.37,.86)


def pulse(at,n,units,step,gain):
    # Short low string strokes with alternating bow direction. A raised octave
    # answers the downbeat. Timpani are reserved for changes of trajectory.
    for i in range(units):
        offset = i*step
        note = n+(12 if i%6 in (2,5) else 7 if i%6==4 else 0)
        dur = step*(.91 if i%3==0 else .69)
        t = s.axis(dur)
        phi = s.hz(note)*(t + .00017*np.sin(t*31))
        level = gain*(.94 if i%3==0 else .62 if i%3==1 else .8)
        a = s.wave(phi,s.EDGE)+.51*s.wave(phi*1.993+.15)+.2*s.wave(phi*2.012)
        a *= s.env(t,.034,dur*.47)*np.exp(-1.5*t/dur)
        s.lay(mel,at+offset+rng.uniform(0,.009),a*level,.28*(-1)**i,.44)


def instruments():
    # I  | Last ten seconds on the ground. Motors take the foreground at seven.
    sustain(0,5,Bm,.071,.21,1.23,1.3)
    sustain(5,6.7,As,.068,.39,1.65,.29)
    for at,n in [(0,66),(1.5,69),(2.1,74),(4.2,61),(6.12,62)]:
        s.glass(at,n,.121,.21,3.31)
    for i in range(6):
        s.drum(5+i,.105+i*.019,35,-.22+i*.05)
    # II | Broad climbing gesture. The bowed figure answers the electronic
    #      three-note motif from the ground campaign, one octave above the horn.
    for i,c in enumerate([T,G,U,A,D,E,G,S]):
        at = 12+4*i
        dur = 4 if at<40 else 2
        sustain(at,dur,c,.111 if i<4 else .123,.65,.26,.74)
        if i>1: pulse(at,c[0]+12,3*dur,1/3,.134)
        s.drum(at,.24,c[0]+12,.28)
        if i in (3,4,6): s.drum(at+2.66,.19,c[0]+19,-.32)
    line([(12,66,2.62),(14.74,69,1.06),(16,74,3.58),(20,73,1.91),(22,71,1.7),
          (24,69,2.63),(26.73,64,1.02),(28,66,1.24),(29.32,69,1.18),(30.66,74,1.2),
          (32,76,2.37),(34.64,74,1.06),(36,78,3.81),(40,76,1.83)],.145,.85,True)
    # III | Cutoff, stage ignition, separation and the turn.
    for at,n in [(42.38,74),(43.02,69),(44.04,66),(44.67,61)]:
        s.glass(at,n,.19,-.23,2.49)
    for at,dur,c in [(46,5,U),(51,5,G),(56,5,Da)]:
        sustain(at,dur,c,.11,.88,.18,.63)
        pulse(at,c[0]+12,15,1/3,.192)
        for k in (0,2,3.34):
            s.drum(at+k,.28 if not k else .16,c[0]+12,-.31+.17*k)
    line([(46,71,3.21),(49.32,69,1.47),(51,74,1.93),(53,78,2.66),(56,76,3.19),(59.33,73,1.36)],.129,.65,True)
    # IV | Jettison and fall. Leave space after the ring releases.
    sustain(61,5.4,Fs,.049,.19,1.8,.9)
    section(63.47,69,3.81,.092,-.14,'vowel',.85,1.42,.29)
    for at,n in [(62.1,69),(64,66),(66.45,61)]:
        s.glass(at,n,.142,.1,3.3)
    for i,c in enumerate((Em,Bm,Gs,Fs)):
        at = 67+3*i
        sustain(at,3,c,.063+.012*i,.31+.18*i,.51,.4)
        pulse(at,c[0]+12,9,1/3,.083+.024*i)
        for off in [0,1.5,2]:
            s.drum(at+off,.115+.025*i,35 if off else 42,.25 if off else -.21)
    # V  | Catch. An accelerating ostinato gives way to the tower ring-down.
    for i,c in enumerate([B,A,G,E,G,As]):
        at = 79+3*i
        sustain(at,3,c,.106,.81,.31,.47)
        pulse(at,c[0]+12,12,.25,.183)
        for off in [0,1.5,2.25]:
            s.drum(at+off,.229 if off==0 else .156,c[0]+12,-.29+.13*off)
    line([(79,66,1.93),(81,69,.85),(82,73,2.71),(85,74,1.77),(87,78,.86),
          (88,76,2.87),(91,71,1.82),(93,69,.83),(94,74,1.84),(96,76,.76)],.131,.85,True)
    section(96.87,57,1.76,.18,.1,'horn',1.57,.12,.95)
    for i in range(7):
        s.drum(97+i*.25,.12+i*.017,38+i%3,-.08)
    for at,n in [(99.85,66),(100.97,69),(101.64,74),(103.22,81)]:
        s.glass(at,n,.198,-.33,3.75)
    # VI | Weightless. A lower register choir and suspended harmonics.
    for at,dur,c in [(100.1,4.9,T),(105,6,G),(111,6,B),(117,6,A)]:
        sustain(at,dur,c,.096 if at<111 else .061,.35,.91,1.29)
        for i,n in enumerate(c[2:5]):
            section(at+.12,n,dur,.068,i*.39-.35,'vowel',1.22,1.72,.7)
    line([(105,74,3.21),(108.3,71,2.45)],.108,.32)
    for i,(at,n) in enumerate([(111.42,71),(113.32,78),(114.31,74),(116.19,66),(117.75,69),(119,73),(121.12,76)]):
        s.glass(at,n,.107,(-1)**i*.46,3.88)
    # VII | Plasma. Low strings build under the sizzling heat layer.
    for i,c in enumerate((Bm,Gs,Em,Fs,As)):
        at = 123+4*i
        sustain(at,4,c,.083+.007*i,.64,.49,.61)
        pulse(at,c[0]+12,12,1/3,.127+i*.016)
        for k in (0,1.34,3.34):
            s.drum(at+k,.198,c[0]+12,.22)
    line([(123,66,2.47),(125.63,62,1.13),(127,59,3.64),(131,64,2.53),
          (133.66,66,1.07),(135,69,2.61),(137.66,73,1.1),(139,74,3.64)],.129,.78,True)
    # VIII | The flip, final burn and soft resolution at sea.
    sustain(143,7,E,.071,.34,1.74,.74)
    section(144,71,4,.097,-.16,'vowel',1.1,1.8,.49)
    for i,c in enumerate([G,A,B,S]):
        at = 150+5*i
        dur = 5 if at<165 else 3.73
        sustain(at,dur,c,.116,.86,.47,.63)
        pulse(at,c[0]+12,15 if at<165 else 11,1/3,.15)
        for off in (0,1.67,2.99):
            s.drum(at+off,.214,c[0]+12,.13)
    line([(150,66,3.14),(153.34,69,1.47),(155,74,3.11),(158.33,76,1.43),
          (160,78,2.79),(163,81,1.81),(165,76,1.87),(167,73,1.68)],.147,.93,True)
    sustain(169.22,3.57,T,.091,.39,.77,2.03)
    section(169.44,74,3.81,.131,-.26,'vowel',.72,1.73,.59)
    for at,n in [(170.2,66),(170.9,69),(171.5,74),(172.8,78)]:
        s.glass(at,n,.138,-.12,2.83)


def event(at, level, span=1.1, f1=37, rattle=.25, pan=0):
    """A pressure pulse with a broad onset, a compact low-end fall and a delayed return."""
    t = s.axis(span)
    phase = s.arc(t, f1*3.9, f1, .047)
    sub = np.sin(phase) + .33*np.sin(phase*1.97)
    wide = s.noise(t,(63,812)) + .42*s.noise(t,(660,5410))
    air = wide*np.exp(-t*28/span)
    body = .95*sub*np.exp(-t*4/span)
    body += .67*s.noise(t,(49,216))*np.exp(-t*7/span)
    y = (np.tanh(body)+air*rattle)*s.env(t,.003,.087)*level
    s.lay(fx,at,y,pan,.28)
    for echo,p,a in [(.081,-.42,.24),(.178,.52,.14),(.352,.18,.09)]:
        s.lay(fx,at+echo,s.filt(y,490,'lowpass')*a,p,.1)


def steel(at,level,f0,pan):
    """Inharmonic plate vibrations and a hydraulic stop, small enough for close cuts."""
    t = s.axis(1.52)
    ring = np.zeros_like(t)
    for i,ratio in enumerate((1.,1.72,2.37,3.06,4.75,6.72,8.03,11.7,15.3)):
        phase = TAU*f0*ratio*t*(1+rng.uniform(-.008,.008))
        ring += np.sin(phase+rng.random())*np.exp(-t*(3.+i*1.2))/(1+i*.33)
    tick = s.noise(t,(210,4460))*np.exp(-t*78)
    shape = (.48*ring+.67*tick)*level*s.env(t,.00075,.28)
    s.lay(fx,at,shape,pan,.6)
    s.lay(fx,at+.045,shape*.22,-pan,.35)


def plume(at, dur, levels, brightness, pitch):
    """Hot exhaust in stereo. A shared core carries the weight in mono. Each
    jet edge has its own irregular low-mid modulation and pressure crackle."""
    t = s.axis(dur)
    amp = curve(t,levels)*s.env(t,.015,.049)
    heat = curve(t,brightness)
    f = curve(t,pitch) + 1.45*breathe(t,8)+.75*breathe(t,19)
    p = np.cumsum(f)*TAU/SR
    tone = .43*np.sin(p) + .127*np.sin(1.949*p)+.081*np.sin(3.13*p)
    wave = s.noise(t,(27,105))*.88 + .57*s.noise(t,(83,282)) + tone
    wave *= 1+.26*breathe(t,28)+.12*breathe(t,4.8)
    core = np.tanh(wave*1.8)*.75 + wave*.28
    s.lay(fx,at,core*amp,0,.18)
    for side in [-1,1]:
        edge = s.noise(t,(90,416))*.66 + .52*s.noise(t,(355,1980))
        crackle = s.noise(t,(513,6470))*np.maximum(0,breathe(t,92))**1.31
        # Aperiodic shock fronts ride on the jet. Their polarity changes
        # independently on each flank; the bass stays centred at all times.
        shocks = np.zeros_like(t)
        onset = np.cumsum(rng2.exponential(1/49, int(70*dur+100)))
        for pos in onset:
            if pos>=dur-.053: break
            w = rng2.uniform(.001,.008)
            k = int(SR*pos)
            v = np.arange(int(5*w*SR))/(w*SR)
            shocks[k:k+len(v)] += (1-v)*np.exp(-v)*rng2.uniform(-2.5,2.5)
        shocks = s.filt(shocks,(84,5400))
        hot = .52*edge + crackle*.66 + shocks*2.27
        hot *= .99+.21*breathe(t,9)+.18*breathe(t,51)
        s.lay(fx,at,(np.tanh(hot)*.72+hot*.36)*amp*heat,.85*side,.22)
    # Turbopump harmonics spin up and fade with the surrounding air.
    motor = np.sin(6.13*p)+.52*np.sin(10.12*p)
    s.lay(fx,at,motor*amp*heat*.064,.18,.12)


def air(at,dur,level,band,shape,pan=.63):
    t = s.axis(dur)
    envelope = curve(t,shape)*s.env(t,.037,.13)*level
    for side in (-1,1):
        sweep = s.noise(t,band)*(.93+.20*breathe(t,3)+.08*breathe(t,13))
        s.lay(fx,at,sweep*envelope,side*pan,.23)


def turn(at,dur,level,pitch,pan=.76):
    t = s.axis(dur)
    path = np.tanh((t/dur-.51)*7)
    phase = np.cumsum(pitch*(1-path*.46)+2*breathe(t,3))*TAU/SR
    body = (.52*np.sin(phase)+.21*np.sin(phase*2.003)+.61*s.noise(t,(85,483)))
    body += .24*s.noise(t,(430,2410))
    s.lay(fx,at,level*body*s.env(t,.19,.23)*np.exp(-abs(t/dur-.5)*5),pan*path,.39)


def water(at,level,dur=6.89):
    # Breaking crest and sustained broad spray. Bubble radii imply a wide
    # spread of pitches; smaller drops arrive later and decay more quickly.
    event(at,level*.87,1.33,40,.47)
    air(at,dur,level*.28,(61,620),[0,.7,.25,1,.8,.86,1.6,.37,3.2,.28,6.8,0])
    air(at,dur,level*.19,(642,7490),[0,.1,.44,1,1.3,.64,2.4,.21,6.8,0])
    air(at+.24,dur-.24,level*.082,(5100,11900),[0,.1,.6,1,1.1,.47,2.6,.23,5.8,0])
    bubbles = np.zeros((2,int(dur*SR)),dtype='f')
    for i in range(1420):
        pos = .12+rng2.gamma(2.8,.54)
        if pos>dur-.25: continue
        f0 = np.exp(rng2.uniform(np.log(215),np.log(3220)))
        span = .035+.127*np.sqrt(215/f0)
        t = s.axis(span)
        phase = TAU*f0*(t+.21*t*t/span)
        k = round(pos*SR)
        env = s.env(t,.0015,span*.18)*np.exp(-6*t/span)
        a = level*.055*rng2.random()*(1.17-.15*pos)
        bubbles[i%2,k:k+len(t)] += a*env*np.sin(phase)
    for side in (0,1):
        s.lay(fx,at,bubbles[side],side*1.66-.83,.27)


def effects():
    # Director 01/02: pad ambience, countdown relay and deluge.
    air(0,13,.033,(53,580),[0,.64,4,1,7,.58,13,.04])
    air(.05,7.3,.013,(820,3450),[0,.03,2,.72,3.7,.37,5,1,7.3,.18])
    for i in range(10):
        s.ping(i+.01,66 if i<5 else 78,.134+.009*i,.14 if i<7 else .21)
        steel(i+.06,.043,166,-.42)
    s.ping(10,81,.26,.49)
    steel(4.96,.18,139,.33)
    air(5,8.7,.112,(160,1820),[0,0,.18,1,2,.83,4,.59,8,.08])
    air(5.09,6.4,.046,(1930,7690),[0,.08,.16,.82,.55,1,2,.65,5,.31,6.4,0])
    # Startup sequence, locks release, trench roar, ascent and max Q.
    for i,(at,vol) in enumerate([(7,.28),(7.24,.30),(7.48,.34),(7.85,.36),(8.52,.39)]):
        event(at,vol,.67,43+i,.47,(-1)**i*.23)
    for i in range(3):
        steel(10+.074*i,.22,121+i*23,.41*(-1)**i)
    event(10,.43,.92,43,.27)
    event(12,.66,2.98,32,.31)
    plume(7,35.18,
          [0,.12,.51,.27,1.8,.40,3.3,.46,4.5,.40,5,.51,9,.45,12.3,.32,16,.25,19,.20,
           22,.18,25,.17,26.2,.22,29,.164,33,.13,34.93,.125,35,.034,35.18,0],
          [0,1.4,2,1.21,4,1.28,5,.95,12,.81,17,.72,25,.53,32,.31,35,.21],
          [0,29,.9,41,3,51,5,47,12,39,16,41,25,39,28,43,35,40])
    turn(18.23,2.31,.112,169)
    air(24.2,10.89,.153,(108,877),[0,0,3,.29,6,.59,7.81,1,8.34,.73,9.42,.31,10.89,0])
    air(28.4,6.2,.067,(825,4360),[0,0,2,.34,3.57,1,4.27,.64,6.1,0])
    event(32,.41,1.51,36,.18)
    # 07/08/09: main cutoff, hot staging flash, boostback, ring drifting away.
    event(42,.41,.63,28,.27)
    air(42.02,2.4,.073,(165,1080),[0,.18,.12,.93,.71,.49,1.72,.16,2.4,0])
    s.lift(44.6,1.4,.146,reverse=True)
    steel(45.96,.27,198,-.34)
    event(46,.83,1.87,33,.58)
    steel(46.12,.29,129,.42)
    air(45.95,2.8,.131,(266,3350),[0,0,.12,1,.55,.79,2.14,.15,2.8,0])
    plume(45.52,15.55,[0,.03,.46,.29,1.1,.23,3.39,.16,5.34,.09,5.51,.27,8.9,.21,15.4,.157,15.53,0],
          [0,1.1,.61,.89,3,.38,5.49,.76,11,.35,15.5,.21],[0,31,.61,52,4,43,5.5,55,13,48,15.5,41])
    turn(47.15,4.22,.23,137,-.79)
    event(51,.61,1.37,41,.31)
    event(61,.37,.77,29,.15)
    steel(63,.44,163,-.43)
    steel(63.11,.21,241,.43)
    turn(62.99,2.52,.116,241)
    # 10–15: supersonic descent, two pressure fronts and repeated motor starts.
    air(66.23,16.12,.177,(57,397),[0,.04,4,.19,6,.57,8.67,.98,11,.78,12.7,1,16.1,.01])
    air(68.7,14,.076,(409,3619),[0,.01,3,.24,5.9,.81,6.4,1,12,.49,14,.03])
    turn(72.05,5.67,.195,139)
    event(75,.79,1.47,34,.56)
    event(75.229,.52,1.22,48,.43,.19)
    event(79,.69,2.31,33,.41)
    plume(79,20.04,[0,.18,.12,.41,2.55,.34,3.14,.23,5.8,.21,6.15,.143,10,.218,14,.284,17.8,.33,
                    19.7,.28,19.94,.23,20.01,.01,20.04,0],
          [0,1.02,3,.78,6,.49,11,.68,18,1.07,20,.84],[0,31,.28,51,3,46,4,40,13,43,19,49,20,36])
    air(89,10.7,.099,(253,1983),[0,.04,4,.52,8,1,10,.64,10.7,0])
    # Shoulder-to-arm contact. The empty space after the clank is deliberate.
    event(99,.63,1.11,46,.29)
    for at,vol,p,pan in [(99,.61,116,-.42),(99.052,.48,124,.38),(99.19,.29,219,.16),(99.59,.11,186,-.42)]:
        steel(at,vol,p,pan)
    air(99.19,4.9,.064,(138,2870),[0,.12,.42,1,1.73,.47,3.33,.17,4.9,0])
    # 16/17: engine in the vehicle structure, then a long coast.
    plume(105,6.02,[0,.11,.32,.149,3.7,.13,5.87,.125,6.02,0],[0,.29,6,.15],[0,46,6,43])
    event(111,.31,1.53,27,.11)
    s.ping(112.23,78,.083,.34)
    s.ping(112.58,74,.062,.32)
    # 18–20: entry. Airflow rises in register with heat, then falls sharply.
    air(122.2,22.5,.214,(51,318),[0,.012,2,.18,5.8,.72,9.3,1,14,.76,17.8,.85,18.4,.48,22.5,0])
    air(123,19,.135,(257,1970),[0,.02,3,.36,6.7,1,9.9,.81,13,.58,17,.28,19,0])
    air(124.37,15.11,.067,(2290,8780),[0,.02,2,.34,5,.91,7.7,1,11,.44,14,.09,15,0])
    turn(129.63,6.16,.123,208,-.76)
    event(140,.52,1.37,38,.53)
    event(140.183,.41,1.08,41,.32)
    air(140,16,.109,(165,1400),[0,.81,3,.55,7,.36,10,.73,13,1,16,0])
    # 21/22: final flip, three engines down to one, wash and spray.
    air(145,30,.034,(717,5820),[0,.1,6,.33,12,.28,17,1,22,.85,27,.23,30,0])
    turn(148.4,4.67,.259,153,-.83)
    steel(150,.157,139,.17)
    s.lift(153.22,1.78,.154,reverse=True)
    event(155,.68,1.88,37,.41)
    plume(155,14.051,[0,.16,.21,.35,3,.306,7,.262,8.93,.274,9.22,.157,12,.21,13.83,.235,14.05,0],
          [0,.73,3,.86,7,.46,13,.98,14,.84],[0,34,.56,54,4,45,9,41,13,46,14,34])
    air(162.17,8,.087,(150,2840),[0,.02,3,.18,5,.51,6.83,1,8,.11])
    water(169,.82)


def space(send, duration, distance, wet, high):
    # Early reflections are localised around the pad. The score has a longer,
    # independently generated hall whose high harmonics decay first.
    frames = SR*DURATION
    tail = np.empty((2,frames), dtype='f')
    t = s.axis(duration)
    for i in range(2):
        src = send[i,:frames]*.72+send[1-i,:frames]*.28
        ir = s.noise(t,(174,high))*np.exp(-8.3*t/duration)
        ir += s.noise(t,(125,1790))*.92*np.exp(-5.1*t/duration)
        ir *= s.env(t,.082,.17)
        ir[t<distance] = 0
        ir *= wet/np.linalg.norm(ir)
        for offset,gain in [(.0,.51),(.024,.33),(.089,.22),(.245,.16)]:
            ir[round((distance+offset+i*.013)*SR)] += gain*wet
        tail[i] = signal.oaconvolve(src,ir.astype('f'))[:frames]
    return tail


def trim(stem, is_music):
    for channel in range(2):
        x = s.filt(stem[channel], 29 if is_music else 25, 'highpass')
        if is_music:
            x += .39*s.filt(x,1530,'highpass',1)
            x -= .14*s.filt(x,(225,463),order=1)
        else:
            x -= .17*s.filt(x,(1870,3940),order=1)
            x += .13*s.filt(x,(509,1470),order=1)
        stem[channel] = x
    stem[:,:242] *= np.linspace(0,1,242)
    stem[:,-2*SR:] *= np.sin(np.linspace(np.pi/2,0,2*SR))**1.45


def smooth_gain(gain,release):
    a = 1-np.exp(-1/(SR*release))
    tail = signal.lfilter([a],[1,a-1],gain,zi=[1-a])[0]
    return np.minimum(gain,tail).astype('f')


def peak_control(mix, ceiling):
    peak = np.max(np.abs(mix),axis=0)
    lookahead = ndimage.maximum_filter1d(peak,361,origin=-122)
    gain = smooth_gain(1/np.maximum(1,lookahead/ceiling),.075)
    # Shape reduction before the approaching transient to avoid gain steps.
    anticipation = smooth_gain(gain[::-1],.0013)[::-1]
    return anticipation


def ff_bus(mix,options):
    return subprocess.run([s.FF,'-y','-hide_banner','-nostats','-f','f32le','-ar',str(SR),'-ac','2',
                           '-i','pipe:0',*options],input=mix.T.astype('<f4',copy=False).tobytes(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)


def loudness(mix):
    log = ff_bus(mix,['-af','ebur128=peak=true','-f','null','-']).stderr.decode(errors='replace')
    summary = log.split('Summary:')[-1]
    return float(re.search(r'I:\s*(-?\d+\.\d+)',summary)[1])


def master(music,effects_bus):
    trim(music,True)
    trim(effects_bus,False)
    # Leave the chamber-pressure surge up front, then lift the theme as the
    # camera backs out. Airless coasting has an intentionally lower noise floor.
    t = np.arange(SR*DURATION)/SR
    music *= curve(t,[0,1.12,6,1.19,12,1.46,24,1.31,40,1.27,42,1.04,46,1.26,61,1.17,67,1.22,
                     79,1.37,92,1.4,99,1.23,105,1.13,113,1.18,123,1.22,140,1.38,143,1.10,
                     150,1.28,155,1.44,169,1.38,171,1.12,176,1.16])
    effects_bus *= curve(t,[0,1,7,.94,8,.8,14,.80,26,.94,42,1,51,.97,61,.95,66,1.01,79,.91,
                            97,.89,99,1.09,105,.96,111,1,122,1,127,.79,137,.84,140,.92,
                            149,1,155,.89,168,.84,169,1.06,172,.97,176,.94])
    # The cut away from the trench opens a gap for liftoff. Let the continuous
    # exhaust recede just before the arms contact and the splash crest.
    for sec,depth in [(12,.68),(99,.59),(169,.62)]:
        before = slice(round((sec-.62)*SR),sec*SR)
        effects_bus[:,before] *= curve(t[before]-sec,[-.62,1,-.33,depth,-.046,depth,0,1])
    total = music+effects_bus
    # Stereo-linked sidechain. Use exactly the same gain for both stems so an
    # equal-gain sum in the runtime matches the printed film master.
    energy = ndimage.uniform_filter1d(np.mean(total**2,axis=0),int(.142*SR),mode='nearest')
    gain = smooth_gain(np.maximum(1,energy/.0625)**(-.24),.24)
    mix = total*gain
    gain *= 10**((-16.-loudness(mix))/20)
    gain *= peak_control(total*gain,.734)
    music *= gain
    effects_bus *= gain
    return music+effects_bus


def encode(file, mix):
    ff_bus(mix,['-loglevel','error','-c:a','libvorbis','-q:a','5.6','-metadata',
                'title=Return Arc - '+file.stem.split('-')[-1].title(),str(file)])


def render():
    start = time.perf_counter()
    def tick(label):
        print('%5.2fs'%(time.perf_counter()-start),label,flush=True)
    tick('Music')
    instruments()
    frames = DURATION*SR
    music = mel[:,:frames] + perc[:,:frames] + space(s.send,4.7,.039,.44,7150)
    s.send.fill(0)
    tick('Effects')
    effects()
    sound = fx[:,:frames]+space(s.send,2.14,.026,.27,4400)
    tick('Master')
    main = master(music,sound)
    for stem in (music,sound,main):
        assert np.all(np.isfinite(stem)) and np.abs(stem).max()<.97
    tick('Writing film mix')
    WAV.parent.mkdir(exist_ok=True)
    OGG.mkdir(exist_ok=True,parents=True)
    wavfile.write(WAV,SR,np.rint(main.T*32767).astype('<i2'))
    tick('Encoding game stems')
    encode(OGG/'flight-music.ogg',music)
    encode(OGG/'flight-effects.ogg',sound)
    tick('Complete')


def decode(file):
    pcm = subprocess.check_output([s.FF,'-loglevel','error','-i',str(file),'-ac','2','-ar',str(SR),
                                   '-f','f32le','pipe:1'])
    return np.frombuffer(pcm,dtype='<f4').reshape(-1,2).T


def verify():
    print('File / integrated LUFS / dBTP / loudness range', flush=True)
    files = [WAV,OGG/'flight-music.ogg',OGG/'flight-effects.ogg']
    for file in files:
        result = s.measure(file)
        print(file.name,*result,flush=True)
        assert result[1]<-1
        if file==WAV: assert -16.65<=result[0]<=-15.35
    master_pcm,music,sound = map(decode,files)
    for pcm in (master_pcm,music,sound):
        assert pcm.shape==(2,DURATION*SR) and np.isfinite(pcm).all()
    capped = music+sound
    def db(x):
        return 10*np.log10(np.mean(x*x)+1e-16)
    print('Recombined game stems, integrated LUFS and peak dBFS',loudness(capped),
          round(float(20*np.log10(np.max(np.abs(capped)))),2),flush=True)
    assert np.abs(capped).max()<.955
    print('Correlation',np.corrcoef(capped.ravel(),master_pcm.ravel())[0,1])
    print('From / to / music / effects / film (dBFS)')
    cuts = [0,5,7,10,12,19.3,24,32,42,46,51,61,63,67,75,79,85,92,99,105,111,123,132,140,143,150,155,162,169,176]
    for a,b in zip(cuts,cuts[1:]):
        print('%5.1f %5.1f '%(a,b),' '.join('%6.1f'%db(clip[:,round(a*SR):round(b*SR)])
              for clip in (music,sound,master_pcm)))
    for sec in (5,7,10,12,32,42,46,51,61,63,75,79,99,111,140,150,155,169):
        assert db(sound[:,sec*SR:sec*SR+12000])>-38,(sec,'missing event')


if __name__ == '__main__':
    if '--check' not in sys.argv:
        render()
    verify()

