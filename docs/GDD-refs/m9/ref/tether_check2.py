import math
H = 1/120
DRAG = 0.323

def winch_self_pull(mass=260, d0=30.0, reel=4.5, k=8000.0, c=800.0, Tmax=26000.0, stop=6.0):
    d = d0; L = d0; v = 0.0; t = 0.0; Tpeak = 0.0; t_stop = None; slip = False
    while t < 30:
        if t > 0 and d > stop:
            L = max(stop*0.5, L - reel*H)
        e = d - L
        T = 0.0
        if e > 0:
            T = k*e - c*v        # v = closing speed, -v = extension rate
            T = max(0.0, T)
            if T > Tmax: slip = True; T = Tmax; L = d - Tmax/k   # clutch pays rope out
        a = T/mass
        v += a*H
        v *= math.exp(-DRAG*H)
        d -= v*H
        Tpeak = max(Tpeak, T); t += H
        if d <= stop:
            t_stop = t; break
    return t_stop, Tpeak, d, v, slip

for label, kw in [('RD-06 reel 4.5 k8000', dict()),
                  ('T-8 (420kg) reel 4.5', dict(mass=420)),
                  ('RD-06 reel 2.5', dict(reel=2.5)),
                  ('RD-06 reel 6.0', dict(reel=6.0)),
                  ('RD-06 soft k4000 c400', dict(k=4000.0, c=400.0)),
                  ('RD-06 stiff k16000 c1200', dict(k=16000.0, c=1200.0)),
                  ('heavy 700kg pod winch', dict(mass=700, d0=30, reel=4.5))]:
    ts, Tp, d, v, slip = winch_self_pull(**kw)
    print(f"winch {label:26s}: t={None if ts is None else round(ts,2)} s  Tpeak={Tp:7.0f} N  v_end={v:4.2f}  clutch_slip={slip}")

# --- Tow with compliant rope: rover (engine) + pod, rope rest L0, clutch caps at Tmax ---
def tow(m_tow=420, m_r=260, gap0=6.0, k=8000.0, c=800.0, Tmax=26000.0, L0=3.2, gas=1.0, drive=13.4, top=32.0, tmax=25.0):
    xr, xp, vr, vp = 0.0, -gap0, 0.0, 0.0
    t = 0.0; Tpeak = 0.0; slip = False; t_taut = None
    while t < tmax:
        d = xr - xp
        T = 0.0
        if d > L0:
            if t_taut is None: t_taut = t
            T = k*(d-L0) + c*(vr - vp)
            T = max(0.0, T)
            if T > Tmax: slip = True; T = Tmax
        a_r = gas*drive*max(.12, 1 - vr/top) - T/m_r
        a_p = T/m_tow - (0.25 if (vp > 0.01 or T > 0) else 0.0)
        vr += a_r*H; vp += a_p*H
        vr *= math.exp(-DRAG*H); vp *= math.exp(-0.03*H)
        xr += vr*H; xp += vp*H
        Tpeak = max(Tpeak, T); t += H
    return vr, vp, xr-xp, Tpeak, slip, t_taut

for mt in (220, 420, 700):
    vr, vp, d, Tp, slip, tt = tow(m_tow=mt)
    print(f"tow {mt:3d} kg (gap 6 m, full gas): v={vr:4.2f} m/s ({vr*3.6:4.1f} km/h) rope={d:4.2f} m  Tpeak={Tp/1000:5.1f} kN  slip={slip}  taut_at={None if tt is None else round(tt,2)} s")

# slower engagement: gas ramp or small gap
for gap in (2.0, 3.0, 6.0):
    vr, vp, d, Tp, slip, tt = tow(m_tow=420, gap0=gap, k=4000, c=600)
    print(f"tow 420 kg gap={gap} k=4000 c=600: v={vr:4.2f}  Tpeak={Tp/1000:5.1f} kN slip={slip}")
