import sys, json, random, math, copy, time
sys.path.insert(0, '.ultramath/smy2cen3n/m13/scripts')
import solve_planes as S
random.seed(2025)

def dev_cost(p, bnx, bpx):
    c = 0.0
    for (kind, role), (a, h) in p.items():
        if kind == 'brace':
            c += abs(a) * 1000 * 1.0 + 2.0 * abs(h * 1000 - 14.0)
        else:
            c += 0.5 * abs(a) * 1000 + 1.5 * abs(h * 1000 - 17.5)
    c += abs(bnx) * 1000 + abs(bpx) * 1000
    return c

def total_cost(p, bnx, bpx):
    viol = S.evaluate(p, hub_shift=0.008, side_half=0.033, beam_nx=bnx, beam_px=bpx, top_shift=0.010)
    a = sum(v[0] for v in viol)
    return 300000.0 * a + dev_cost(p, bnx, bpx), a, len(viol)

roles_b = sorted(set(S.braces.values()))
roles_k = sorted(set(S.blocks.values()))
p0 = {}
for r in roles_b: p0[('brace', r)] = (0.0, 0.014)
for r in roles_k: p0[('block', r)] = (0.0, 0.0175)
print('keys', len(p0))
cur = (copy.deepcopy(p0), 0.0, 0.0)
cur_cost, va, vn = total_cost(*cur)
best = (copy.deepcopy(p0), 0.0, 0.0); best_cost, best_a, best_n = cur_cost, va, vn
print('start', round(cur_cost, 1), round(va, 4), vn)
NIT = 120000
t0 = time.time()
for it in range(NIT):
    T = max(0.02, 120.0 * (1 - it / NIT) ** 2)
    p, bnx, bpx = copy.deepcopy(cur[0]), cur[1], cur[2]
    r = random.random()
    if r < 0.88:
        key = random.choice(list(p.keys()))
        a, h = p[key]
        if random.random() < 0.55:
            step = random.choice([-0.003, -0.002, -0.001, -0.0005, -0.0002, 0.0002, 0.0005, 0.001, 0.002, 0.003])
            a = max(-0.030, min(0.030, a + step))
        else:
            step = random.choice([-0.002, -0.001, -0.0005, -0.0002, 0.0002, 0.0005, 0.001, 0.002])
            lo, hi = (0.007, 0.022) if key[0] == 'brace' else (0.004, 0.030)
            h = max(lo, min(hi, h + step))
        p[key] = (round(a, 5), round(h, 5))
    else:
        if random.random() < 0.5:
            bnx = round(max(-0.022, min(0.022, bnx + random.choice([-0.003, -0.002, -0.001, -0.0005, 0.0005, 0.001, 0.002, 0.003]))), 5)
        else:
            bpx = round(max(-0.022, min(0.022, bpx + random.choice([-0.003, -0.002, -0.001, -0.0005, 0.0005, 0.001, 0.002, 0.003]))), 5)
    c, va, vn = total_cost(p, bnx, bpx)
    if c < cur_cost or random.random() < math.exp(-(c - cur_cost) / T):
        cur = (p, bnx, bpx); cur_cost = c
        if c < best_cost:
            best = (copy.deepcopy(p), bnx, bpx); best_cost, best_a, best_n = c, va, vn
            print('it', it, 'cost', round(best_cost, 2), 'viol_area', round(best_a, 5), 'n', best_n, 'dev', round(dev_cost(*best), 2))
print('elapsed', round(time.time() - t0, 1))
p, bnx, bpx = best
print('BEST cost', round(best_cost, 1), 'dev', round(dev_cost(*best), 1), 'bnx_mm', round(bnx * 1000, 2), 'bpx_mm', round(bpx * 1000, 2))
for k in sorted(p): print(' ', k, [round(x * 1000, 2) for x in p[k]])
json.dump({'params_mm': {f'{k[0]}:{k[1]}': [round(v[0] * 1000, 3), round(v[1] * 1000, 3)] for k, v in p.items()},
           'beam_nx_mm': round(bnx * 1000, 3), 'beam_px_mm': round(bpx * 1000, 3),
           'hub_shift_mm': 8.0, 'side_half_mm': 33.0, 'top_shift_mm': 10.0},
          open('.ultramath/smy2cen3n/m13/audits/out/plane_params.json', 'w'), indent=1)
v = S.evaluate(p, hub_shift=0.008, side_half=0.033, beam_nx=bnx, beam_px=bpx, top_shift=0.010)
S.report(v, 30)
