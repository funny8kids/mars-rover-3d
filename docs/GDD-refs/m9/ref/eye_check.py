import numpy as np
SPAWN=320; LEAD=21; BAND=46; PEAK=26; EYE_R=84.0; EYE_TRAIL=400.0; ISLAND_R=240.0
# At peak start the existing code has edge = SPAWN*0.5 = 160 and eyeS = edge - EYE_TRAIL = -400? recheck
edge0 = SPAWN*0.5
print("peak start edge:", edge0, " eyeS if EYE_TRAIL=400:", edge0-EYE_TRAIL)
# want eye entering island at peak start: eyeS0 - EYE_R = -ISLAND_R -> eyeS0 = -ISLAND_R + EYE_R = -156
# so EYE_TRAIL = edge0 - eyeS0 = 160 + 156 = 316
for EYE_TRAIL in (316.0, 400.0):
    eyeS0 = edge0 - EYE_TRAIL
    # when does eye reach centre s=0
    t_centre = (0 - eyeS0)/LEAD
    t_enter = (-ISLAND_R - eyeS0)/LEAD
    t_exit  = ( ISLAND_R - eyeS0)/LEAD
    print(f"EYE_TRAIL={EYE_TRAIL}: eyeS0={eyeS0}, enter island t={t_enter:.2f}s, centre t={t_centre:.2f}s, exit t={t_exit:.2f}s (peak ends {PEAK}s)")

EYE_TRAIL = 316.0
eyeS0 = edge0 - EYE_TRAIL

def smoothstep(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def local_at(x,z,t,eyeS):
    edge = edge0 + LEAD*t
    s = x*1.0 + z*0.0   # wind along +x
    c = z
    lead = 1 - smoothstep(edge - BAND*0.4, edge + BAND, s)
    tail = 1.0  # inside slab during peak
    r = np.hypot(s-eyeS, c)
    # eye mask: 1 inside eye, fades to 0 at eyeR+EYEWALL
    EW = 18.0
    eye = 1 - smoothstep(EYE_R, EYE_R+EW, r)
    cov = np.clip(lead*tail*(1-eye),0,1)
    # fingers ~ 0.55..1.0 in noise; use 0.75 mean
    return cov*1.0*0.75

# grid over island
g = np.linspace(-ISLAND_R, ISLAND_R, 121)
X,Z = np.meshgrid(g,g); mask = X*X+Z*Z <= ISLAND_R**2
print("island cells", mask.sum())
ever_in_eye = np.zeros_like(mask)
max_local_in_eye = 0.0
t_of_max = None
for i in range(int((PEAK+4)*30)):
    t = i/30
    eyeS = eyeS0 + LEAD*t
    r = np.hypot(X-eyeS, Z)
    ineye = (r < EYE_R) & mask
    ever_in_eye |= ineye
    loc = local_at(X[mask], Z[mask], t, eyeS)
    if ineye.any():
        # local in eye should be ~0 (only noise fingers*1.5? our local ~ cov*0.75=0)
        pass
frac = ever_in_eye.sum()/mask.sum()
print(f"fraction of island that is inside the eye at some time during peak: {frac*100:.1f}%")
# dwell time at fixed points: centre, 60m cross-track, 120m cross-track
for c in (0.0, 60.0, 84.0, 120.0, 180.0):
    if c < EYE_R:
        dur = 2*np.sqrt(EYE_R**2 - c*c)/LEAD
    else: dur = 0.0
    print(f"  dwell at cross-track {c:5.1f} m: {dur:4.2f} s")
# time eye spends inside the island disc (centre path)
print(f"eye centre inside island from t={(-ISLAND_R-eyeS0)/LEAD:.2f} to t={(ISLAND_R-eyeS0)/LEAD:.2f} s ({2*ISLAND_R/LEAD:.2f} s crossing)")
# eyewall peak local: just outside eye radius
for dr in (0, 21, 42, 63, 84, 105, 126, 200):
    r = EYE_R + dr
    t = (0 - eyeS0)/LEAD  # centre at origin; sample along +x
    print(f"  local at r=eyeR+{dr:3d} m when eye on centre: {float(local_at(r,0,t,eyeS0+LEAD*t)):.3f}")
