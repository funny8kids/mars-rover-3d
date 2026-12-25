# Offline x-plane z-fight solver for overhead_crane end-truck components (exact flat x-face polygons).
import json, collections

XF = json.load(open('.ultramath/smy2cen3n/m13/audits/input/xfaces_overhead_crane.json'))
CP = json.load(open('.ultramath/smy2cen3n/m13/audits/input/comp_overhead_crane.json'))
C = {c['id']: c for c in CP['components']}
X = {c['id']: c for c in XF}
EPS2 = 3.9e-5
SEP = 0.00630

def clip_area(poly1, poly2):
    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5
    def ccw(poly):
        return poly if area2(poly) >= 0 else list(reversed(poly))
    a = ccw(list(poly1)); b = ccw(list(poly2)); out = a
    for i in range(len(b)):
        x1, y1 = b[i]; x2, y2 = b[(i + 1) % len(b)]
        inp = out; out = []
        if not inp: break
        ex, ey = x2 - x1, y2 - y1
        def side(p): return ex * (p[1] - y1) - ey * (p[0] - x1)
        prev = inp[-1]; sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0

frames = [-6.2, -5.2, 5.2, 6.2]
braces = {}; blocks = {}
for c in CP['components']:
    if c['obj'] != 'crane_overhead_crane': continue
    s = c['size']; ctr = c['ctr']; cid = c['id']
    if abs(s[0] - 0.028) < 0.004 and (abs(abs(ctr[0]) - 5.2) < 0.03 or abs(abs(ctr[0]) - 6.2) < 0.03):
        if abs(s[1] - 1.2488) < 0.02 and abs(s[2] - 2.3984) < 0.02:
            braces[cid] = ('longA' if ctr[1] < 0 else 'longB') + ('M' if ctr[0] < 0 else 'P')
        elif abs(s[1] - 1.0599) < 0.02 and abs(s[2] - 1.3602) < 0.02:
            braces[cid] = ('shortC' if ctr[1] < 0 else 'shortD') + ('M' if ctr[0] < 0 else 'P')
    if abs(s[0] - 0.035) < 0.004 and abs(s[1] - 0.2) < 0.01 and abs(s[2] - 0.2) < 0.01 and (abs(abs(ctr[0]) - 5.2) < 0.03 or abs(abs(ctr[0]) - 6.2) < 0.03):
        y, z = ctr[1], ctr[2]
        role = ('b_ym_zp' if z > 0.5 else 'b_ym_zm' if z < -1.4 else 'b_ym_zm2') if y < 0 else ('b_yp_zp' if z > 0.5 else 'b_yp_zm' if z < -1.4 else 'b_yp_zm2')
        blocks[cid] = role + ('M' if ctr[0] < 0 else 'P')

side_posts = {504, 505, 519, 520, 556, 557, 571, 572}
center_posts = {506, 521, 558, 573}
plate_ids = {502, 503, 517, 518, 554, 555, 569, 570}
hub_ids = {537, 539, 589, 591}
top_plates = {532, 584}
beams_negX = {542, 543}
beams_posX = {594, 595}

near_ids = []
for c in CP['components']:
    cid = c['id']
    if cid in X and any(abs(c['min'][0] - f) < 0.06 or abs(c['max'][0] - f) < 0.06 for f in frames):
        near_ids.append(cid)

# which (cid, side) faces exist near which frame
face_meta = []
for cid in near_ids:
    c = C[cid]
    for side, expr, xold in (('L', c['min'][0], X[cid]['Lx']), ('R', c['max'][0], X[cid]['Rx'])):
        if not X[cid][side]:
            continue
        for f in frames:
            if abs(xold - f) < 0.06:
                face_meta.append((cid, side, f))

# precompute potential pairs: same frame, same side, different comp, poly overlap > eps2
pair_records = []
for a in range(len(face_meta)):
    ca, sa, fa = face_meta[a]
    for b in range(a + 1, len(face_meta)):
        cb, sb, fb = face_meta[b]
        if ca == cb or sa != sb or fa != fb:
            continue
        area = clip_area(X[ca][sa], X[cb][sb])
        if area > EPS2:
            pair_records.append((ca, sa, cb, sb, round(area, 5)))

def face_position(cid, side, params, hub_shift, side_half, beam_nx, beam_px, top_shift):
    c = C[cid]
    x0 = round(c['ctr'][0], 1)
    old = X[cid]['Lx'] if side == 'L' else X[cid]['Rx']
    if cid in braces:
        a, h = params[('brace', braces[cid])]
        return x0 + a + (-h if side == 'L' else h)
    if cid in blocks:
        e, g = params[('block', blocks[cid])]
        return x0 + e + (-g if side == 'L' else g)
    if cid in side_posts:
        return x0 + (-side_half if side == 'L' else side_half)
    if cid in hub_ids:
        sgn = 1 if x0 < 0 else -1
        return old + sgn * hub_shift
    if cid in top_plates:
        sgn = -1 if x0 > 0 else 1
        return old + sgn * top_shift
    if cid in beams_negX:
        return old + beam_nx
    if cid in beams_posX:
        return old + beam_px
    return old

def evaluate(params, hub_shift=0.008, side_half=0.033, beam_nx=0.0, beam_px=0.0, top_shift=0.010):
    pos = {}
    for cid, side, f in face_meta:
        pos[(cid, side)] = face_position(cid, side, params, hub_shift, side_half, beam_nx, beam_px, top_shift)
    viol = []
    for ca, sa, cb, sb, area in pair_records:
        sep = abs(pos[(ca, sa)] - pos[(cb, sb)])
        if sep < SEP:
            viol.append((area, ca, cb, sa, round(pos[(ca, sa)], 4), round(pos[(cb, sb)], 4), round(sep * 1000, 2)))
    return viol

def report(viol, top=40):
    agg = collections.defaultdict(float)
    for a, ca, cb, s, xa, xb, sep in viol:
        agg[(ca, cb, s, sep)] += a
    print('violations', len(viol), 'sum area', round(sum(x[0] for x in viol), 4))
    for k, a in sorted(agg.items(), key=lambda kv: -kv[1])[:top]:
        ca, cb, f, sep = k
        print(f'  {a:.5f} #{ca} {C[ca]["size"]}@{C[ca]["ctr"]} <-> #{cb} {C[cb]["size"]}@{C[cb]["ctr"]} face={f} sep={sep}mm')

if __name__ == '__main__':
    p0 = {}
    for _, role in braces.items(): p0[('brace', role)] = (0.0, 0.014)
    for _, role in blocks.items(): p0[('block', role)] = (0.0, 0.0175)
    print('pair_records', len(pair_records))
    v = evaluate(p0, hub_shift=0.0, side_half=0.025, top_shift=0.0)
    report(v, 50)
