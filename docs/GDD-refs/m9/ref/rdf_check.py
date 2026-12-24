import numpy as np
rng = np.random.default_rng(20261007)

def bearing(r, p, sigma_deg):
    th = np.arctan2(p[0]-r[0], p[1]-r[1])
    return th + np.deg2rad(rng.normal(0, sigma_deg))

def solve(rp, th, w):
    A = np.zeros((2,2)); b = np.zeros(2)
    for r, t, wi in zip(rp, th, w):
        n = np.array([-np.cos(t), np.sin(t)])
        A += wi*np.outer(n, n)
        b += wi * n * (n @ np.asarray(r))
    if abs(np.linalg.det(A)) < 1e-12:
        return None, None
    C = np.linalg.inv(A)
    return C @ b, C

def sigma_of(d, dust, s0=2.0):
    return s0 * (1 + 1.2*dust) * (1 + d/160.0)

p = np.array([40.0, -25.0])
def ring(deg):
    a = np.deg2rad(deg); return p + 60*np.array([np.sin(a), np.cos(a)])

scenarios = {
 'clean 2 bearing 90deg apart':  [ring(0), ring(90)],
 'clean 2 bearing 30deg apart':  [ring(0), ring(30)],
 'clean 3 bearing 60deg apart':  [ring(0), ring(60), ring(120)],
 'clean 3 bearing 120 apart':    [ring(0), ring(80), ring(190)],
 'dust0.6 3 bearing 60 apart':   [ring(0), ring(60), ring(120)],
 'dust1.0 3 bearing 60 apart':   [ring(0), ring(60), ring(120)],
}
for name, rp in scenarios.items():
    dust = 0.6 if 'dust0.6' in name else 1.0 if 'dust1.0' in name else 0.0
    N = 20000; errs = []; ok = 0
    rp_ = [np.asarray(r, float) for r in rp]
    sig_nom = [sigma_of(np.hypot(*(p-r)), dust) for r in rp_]
    for _ in range(N):
        th = [bearing(r, p, s) for r, s in zip(rp_, sig_nom)]
        w = [1.0/(np.hypot(*(p-r))*np.deg2rad(s))**2 for r, s in zip(rp_, sig_nom)]
        est, C = solve(rp_, th, w)
        if est is None: continue
        ok += 1
        errs.append(np.hypot(*(est-p)))
    errs = np.array(errs)
    th0 = [np.arctan2(p[0]-r[0], p[1]-r[1]) for r in rp_]
    w = [1.0/(np.hypot(*(p-r))*np.deg2rad(s))**2 for r, s in zip(rp_, sig_nom)]
    _, C = solve(rp_, th0, w)
    ev = np.sqrt(np.linalg.eigvalsh(C)) if C is not None else np.array([np.nan,np.nan])
    print(f"{name:30s} sig={[round(float(s),2) for s in sig_nom]} d={[round(float(np.hypot(*(p-r))),1) for r in rp_]} "
          f"1sig_axes={ev.round(2)} m  med={np.median(errs):.2f}  p95={np.percentile(errs,95):.2f}  <12m={np.mean(errs<12):.3f}  solvable={ok}/{N}")

# same-point 2 readings
th = [bearing((0,0), p, 2.0), bearing((0,0), p, 2.0)]
est, C = solve([(0,0),(0,0)], th, [1,1])
print("same-point 2 bearings solvable:", est is not None)
# 3 bearings from the SAME point (all parallel lines)
th = [bearing((0,0), p, 2.0) for _ in range(3)]
est, C = solve([(0,0)]*3, th, [1,1,1])
print("same-point 3 bearings solvable:", est is not None)
# pure bearing intersection of 2 lines (no noise)
p1, p2 = ring(0), ring(90)
t1 = np.arctan2(p[0]-p1[0], p[1]-p1[1]); t2 = np.arctan2(p[0]-p2[0], p[1]-p2[1])
est, C = solve([p1,p2],[t1,t2],[1,1])
print("noise-free 2-bearing intersection error:", float(np.hypot(*(est-p))))

# --- GDOP gate: condition number of A and predicted 1-sigma radius ---
def gate(R):
    rp_ = [np.asarray(r, float) for r in R]
    sig_nom = [sigma_of(np.hypot(*(p-r)), 0.0) for r in rp_]
    w = [1.0/(np.hypot(*(p-r))*np.deg2rad(s))**2 for r, s in zip(rp_, sig_nom)]
    th0 = [np.arctan2(p[0]-r[0], p[1]-r[1]) for r in rp_]
    A = np.zeros((2,2))
    for r, t, wi in zip(rp_, th0, w):
        n = np.array([-np.cos(t), np.sin(t)]); A += wi*np.outer(n,n)
    ev = np.linalg.eigvalsh(A)
    cond = ev[-1]/max(ev[0], 1e-30)
    C = np.linalg.inv(A)
    return cond, np.sqrt(np.trace(C))
for label, R in [('2 bearings 90deg',[ring(0),ring(90)]), ('2 bearings 30deg',[ring(0),ring(30)]),
                 ('2 bearings 10deg',[ring(0),ring(10)]), ('3 bearings 60deg',[ring(0),ring(60),ring(120)]),
                 ('same point x2',[ring(0),ring(0)])]:
    cond, rsig = gate(R)
    print(f"GDOP {label:20s} cond={cond:10.1f}  radius_1sig={rsig:7.2f} m  gate(cond<=60 & r<=15): {cond<=60 and rsig<=15}")
