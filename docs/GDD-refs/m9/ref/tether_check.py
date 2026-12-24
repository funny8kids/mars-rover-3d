import math

# Longitudinal model copied in form from src/vehicle/physics.js (120 Hz substeps):
#   drive = base * max(.12, 1 - v/top);  boost adds boostAcc*(1 - v/45)
#   drag: v *= exp(-0.323*dt)
SPEC = {'RD-06': dict(mass=260, drive=13.4, boost=13.5, top=32, impact=1.18),
        'T-8'  : dict(mass=420, drive=15.9, boost=16.0, top=38, impact=1.18)}
H = 1/120

def solo_top(name, boost=False):
    s = SPEC[name]; v = 0.0
    for _ in range(120*120):
        d = s['drive'] * max(.12, 1 - v/s['top'])
        if boost: d += s['boost'] * (1 - v/45)
        v += d*H; v *= math.exp(-0.323*H)
    return v

def tow_top(name, m_tow, boost=False, c_rr=0.25):
    s = SPEC[name]; v = 0.0; m = s['mass']
    for _ in range(120*120):
        d = s['drive'] * max(.12, 1 - v/s['top']) * m/(m+m_tow)
        if boost: d += s['boost'] * (1 - v/45) * m/(m+m_tow)
        d -= c_rr*m_tow/(m+m_tow)
        v += d*H; v *= math.exp(-0.323*H)
    return v

print("== steady speeds (m/s and km/h) from the game's own longitudinal constants ==")
for name in SPEC:
    print(f"{name} solo        : {solo_top(name):5.2f} m/s ({solo_top(name)*3.6:5.1f} km/h)   boost: {solo_top(name,True):5.2f} ({solo_top(name,True)*3.6:5.1f})")
for name in SPEC:
    for mt in (220, 420, 700):
        v = tow_top(name, mt); vb = tow_top(name, mt, True)
        print(f"{name} tow {mt:3d} kg: {v:5.2f} m/s ({v*3.6:5.1f} km/h)   boost: {vb:5.2f} ({vb*3.6:5.1f})  ratio={v/solo_top(name):.2f}")

# --- Winch self-pull: spring rope to a fixed anchor, reel at 4.5 m/s ---
def winch_self_pull(mass=260, d0=30.0, reel=4.5, k=8000.0, c=800.0, Tmax=26000.0, stop=6.0, gas=0.0,
                    drive=13.4, top=32.0):
    d = d0; v = 0.0; L = d0; t = 0.0; Tpeak = 0.0; t_stop = None; minL = L
    while t < 40:
        # reel in while there is slack, else reel against tension
        if d > stop and reel > 0 and gas == 0:
            L = max(stop*0.5, L - reel*H)
        # rope length cannot be shorter than... clamp to stop distance
        gap = d - L
        T = 0.0
        if gap > 0:
            T = min(Tmax, k*gap + c*v)   # v>0 = moving away from anchor (rope paying out)
            T = max(0.0, T)
        a = -T/mass
        if gas:
            a += gas*drive*max(.12, 1 - v/top)
        v += a*H
        v *= math.exp(-0.323*H)   # same rolling drag as the game
        d -= v*H
        Tpeak = max(Tpeak, T)
        t += H
        if d <= stop and t_stop is None:
            t_stop = t
        if t_stop is not None and t > t_stop + 0.5: break
    return t_stop, Tpeak, d, v

for label, kw in [('RD-06 winch, no gas', dict()),
                  ('T-8 winch (420kg)', dict(mass=420, drive=15.9, top=38)),
                  ('RD-06 winch + gas 1', dict(gas=1.0)),
                  ('RD-06 k=4000 (soft)', dict(k=4000.0, c=500.0)),
                  ('RD-06 reel 2.5 m/s', dict(reel=2.5))]:
    ts, Tp, d, v = winch_self_pull(**kw)
    print(f"winch {label:22s}: t_to_6m={ts if ts is None else round(ts,2)} s  Tpeak={Tp:7.0f} N  end_d={d:5.1f} m  end_v={v:5.2f}")

# --- Tow with spring rope: rover + pod, slack then snap ---
def tow_spring(m_tow=420, m_r=260, gap0=8.0, k=8000.0, c=800.0, Tmax=26000.0, L0=3.2, gas=1.0, drive=13.4, top=32.0, tmax=30.0):
    # 1-D: rover at x=0, pod at x=-gap0 (behind). Rope rest length L0.
    xr, xp, vr, vp = 0.0, -gap0, 0.0, 0.0
    t = 0.0; Tpeak = 0.0; peak_jerk = 0.0
    while t < tmax:
        d = xr - xp
        T = 0.0
        if d > L0:
            rel = vr - vp
            T = max(0.0, min(Tmax, k*(d-L0) + c*rel))
        # rover: engine force on its own mass, rope pulls back
        a_r = gas*drive*max(.12, 1 - vr/top) - T/m_r
        # pod: rope pulls forward, rolling resistance 0.25
        a_p = T/m_tow - (0.25 if vp > 0.01 or T > 0 else 0.0)
        vr += a_r*H; vp += a_p*H
        vr *= math.exp(-0.323*H); vp *= math.exp(-0.03*H)
        xr += vr*H; xp += vp*H
        Tpeak = max(Tpeak, T); t += H
    return vr, vp, xr-xp, Tpeak

for mt in (220, 420, 700):
    vr, vp, d, Tp = tow_spring(m_tow=mt)
    print(f"tow spring pod {mt:3d} kg (8 m slack, full gas): end v_rover={vr:4.2f} v_pod={vp:4.2f} m/s  rope={d:4.2f} m  Tpeak={Tp:6.0f} N ({Tp/1000:.1f} kN)")
