import math
H = 1/120
DRAG = 0.323

def tow(m_tow=420, m_r=260, gap0=3.2, k=8000.0, c=800.0, Tmax=26000.0, gas_rate=3.6, drive=13.4, top=32.0, tmax=25.0):
    xr, xp, vr, vp = 0.0, -gap0, 0.0, 0.0
    L0 = gap0
    t = 0.0; Tpeak = 0.0; slip = False; gas = 0.0; v_at_5 = None
    while t < tmax:
        gas = min(1.0, gas + gas_rate*H)        # input.js pedal ramp PEDAL_RATE = 3.6
        d = xr - xp
        T = 0.0
        if d > L0:
            T = k*(d-L0) + c*(vr - vp)
            T = max(0.0, T)
            if T > Tmax: slip = True; T = Tmax
        a_r = gas*drive*max(.12, 1 - vr/top) - T/m_r
        a_p = T/m_tow - (0.25 if (vp > 0.01 or T > 0) else 0.0)
        vr += a_r*H; vp += a_p*H
        vr *= math.exp(-DRAG*H); vp *= math.exp(-0.03*H)
        xr += vr*H; xp += vp*H
        Tpeak = max(Tpeak, T); t += H
        if v_at_5 is None and t >= 5: v_at_5 = vr
    return vr, vp, xr-xp, Tpeak, slip, v_at_5

for mt in (220, 420, 700):
    for k,c in ((8000,800),(4000,600)):
        vr, vp, d, Tp, slip, v5 = tow(m_tow=mt, k=k, c=c)
        print(f"tow {mt:3d} kg k={k:5d} c={c:4d}: v_end={vr:4.2f} m/s ({vr*3.6:4.1f} km/h) v@5s={v5:4.2f} rope_stretch={d-3.2:4.2f} m Tpeak={Tp/1000:5.1f} kN slip={slip}")

# rope snap after slack: rover coasts 6 m ahead while pod held by brake, then slam at 8 m/s
def snap(v_rel=8.0, k=8000.0, c=800.0, m_tow=420, Tmax=26000.0):
    # 1D relative velocity closing rope extension rate = v_rel
    e = 0.0; relv = v_rel; Tpeak=0.0
    for i in range(int(1.5/H)):
        T = k*e + c*relv
        if T > Tmax: T = Tmax
        Tpeak = max(Tpeak, T); e += relv*H
        relv -= T*(1/420 + 1/260)*H  # reduced mass accel: dv_rel = -T(1/m1+1/m2)dt
        relv *= math.exp(-1.0*H)
    return Tpeak
print("snap at 8 m/s relative (uncapped 8000/800):", round(snap()/1000,1), "kN -> exceeds 26 kN clutch, so a slack rope whips to Tmax then slips")
