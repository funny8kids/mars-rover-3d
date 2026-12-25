
import sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim, fixops
cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audits', 'sim_cache.pkl')
key = str(os.path.getmtime(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixops.py'))) + str(os.path.getmtime(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sim.py')))
if os.path.exists(cache):
    d = pickle.load(open(cache, 'rb'))
else:
    d = None
if d is None or d.get('key') != key:
    A = fixops.make_asset()
    res = A.analyze()
    d = {'key': key, 'res': res, 'ops': A.ops_log}
    pickle.dump(d, open(cache, 'wb'))
res = d['res']; names = [o['name'] for o in res['objs']]; faces = res['faces']
def show(oa, ob, minarea=0.02, maxn=40):
    rows = []
    for p in res['pairs']:
        oi, ti, vs, n = faces[p['fi']]; oj, tj, vs2, n2 = faces[p['fj']]
        na, nb = names[oi], names[oj]
        if not ((na == oa and nb == ob) or (na == ob and nb == oa)): continue
        if p['area'] < minarea: continue
        rows.append((p, na, nb, vs, n, vs2, n2))
    rows.sort(key=lambda r: -r[0]['area'])
    print('PAIRS', oa, ob, len(rows), 'area', round(sum(r[0]['area'] for r in rows), 3))
    for p, na, nb, vs, n, vs2, n2 in rows[:maxn]:
        mn = vs.min(0); mx = vs.max(0); mn2 = vs2.min(0); mx2 = vs2.max(0)
        print(f"{p['area']:8.3f} vis={int(p['visible'])} {na:18s} n={np.round(n,2)} d={float(n@vs[0]):7.3f} b={round(float(n@vs[0])/0.073):4d} bbox[{mn[0]:6.2f},{mn[1]:6.2f},{mn[2]:7.2f}]..[{mx[0]:6.2f},{mx[1]:6.2f},{mx[2]:7.2f}]")
        print(f"                    {nb:18s} n={np.round(n2,2)} d={float(n2@vs2[0]):7.3f} b={round(float(n2@vs2[0])/0.073):4d} bbox[{mn2[0]:6.2f},{mn2[1]:6.2f},{mn2[2]:7.2f}]..[{mx2[0]:6.2f},{mx2[1]:6.2f},{mx2[2]:7.2f}]")
if __name__ == '__main__':
    show(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.02, int(sys.argv[4]) if len(sys.argv) > 4 else 40)

def planes(objname, cond=None, limit=14):
    from collections import defaultdict
    agg = defaultdict(lambda: [0, 0.0, np.array([1e9]*3), np.array([-1e9]*3)])
    for (oi, ti, vs, n) in faces:
        if names[oi] != objname: continue
        a = 0.5 * np.linalg.norm(np.cross(vs[1]-vs[0], vs[2]-vs[0]))
        d = float(n @ vs[0])
        if cond is not None and not cond(n, d, vs): continue
        k = (round(float(n[0]),2), round(float(n[1]),2), round(float(n[2]),2), round(d,3))
        s = agg[k]; s[0] += 1; s[1] += a
        s[2] = np.minimum(s[2], vs.min(0)); s[3] = np.maximum(s[3], vs.max(0))
    print('--- planes', objname, len(agg))
    for k, s in sorted(agg.items(), key=lambda kv: -kv[1][1])[:limit]:
        print(f"  n={k[:3]} d={k[3]:8.3f} b={round(k[3]/0.073):5d} nf={s[0]:4d} area={s[1]:8.2f} bbox={np.round(s[2],2)}..{np.round(s[3],2)}")
