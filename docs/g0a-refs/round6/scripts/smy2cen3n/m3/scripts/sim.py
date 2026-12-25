"""Pure-python simulator for sol_tower fix ops (matches Blender build math)."""
import sys, os, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset
from copl_diag import analyze_objs

EPS_WELD = 1e-4

def obj_comps(o, eps=EPS_WELD):
    """Exact coordinate-equality components (matches GLB duplicate-vertex seams)."""
    tris = o['tris']
    pts = tris.reshape(-1, 3)
    key = np.ascontiguousarray(pts, dtype=np.float64).view([('x', '<f8'), ('y', '<f8'), ('z', '<f8')]).reshape(-1)
    _, inv = np.unique(key, return_inverse=True)
    vid = inv.reshape(-1, 3)
    nv = int(vid.max()) + 1
    par = list(range(nv))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in vid:
        ra, rb, rc = find(int(a)), find(int(b)), find(int(c))
        if ra != rb: par[ra] = rb
        ra = find(int(a)); rc = find(int(c))
        if ra != rc: par[ra] = rc
    roots = np.array([find(int(v)) for v in vid[:, 0]])
    comps = []
    for r in np.unique(roots):
        ti = np.where(roots == r)[0]
        t = tris[ti]; p = t.reshape(-1, 3)
        cr = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        comps.append(dict(ti=ti, mn=p.min(0), mx=p.max(0),
                          area=float(0.5 * np.linalg.norm(cr, axis=1).sum()),
                          tris=len(ti)))
    return comps

class Asset:
    def __init__(self, path='.scratch/latest/sol_tower.glb'):
        j, bin_, objs = load_asset(path)
        self.objs = objs
        self.names = [o['name'] for o in objs]
        self.comps = {o['name']: obj_comps(o) for o in objs}
        for o in self.objs:
            o['tris0'] = o['tris'].copy()
            o['alive'] = np.ones(len(o['tris']), dtype=bool)
        self.ops_log = []

    def reset(self):
        for o in self.objs:
            o['tris'] = o['tris0'].copy()
            o['alive'] = np.ones(len(o['tris']), dtype=bool)
            o['normals'] = None
        self.ops_log = []
        # recompute normals from tris
        for o in self.objs:
            t = o['tris']
            e1 = t[:,1]-t[:,0]; e2 = t[:,2]-t[:,0]
            n = np.cross(e1, e2); ln = np.linalg.norm(n, axis=1)
            ok = ln > 1e-12
            n[ok] /= ln[ok][:,None]
            o['normals'] = n

    def _recompute_normals(self, oi):
        o = self.objs[oi]
        t = o['tris']
        e1 = t[:,1]-t[:,0]; e2 = t[:,2]-t[:,0]
        n = np.cross(e1, e2); ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-12
        n[ok] /= ln[ok][:,None]
        o['normals'] = n

    def select(self, objname, pred=None, count=None, label=''):
        oi = self.names.index(objname)
        out = []
        for ci, c in enumerate(self.comps[objname]):
            if pred is None or pred(c):
                out.append((ci, c))
        if count is not None and len(out) != count:
            raise AssertionError(f'{label}: {objname} matched {len(out)} expected {count}')
        return oi, out

    def apply_fn(self, objname, pred, fn, count=None, label=''):
        """fn(tris_of_comp Nx3x3) -> new tris Nx3x3 (in place allowed)"""
        oi, sel = self.select(objname, pred, count, label)
        o = self.objs[oi]
        for ci, c in sel:
            ti = c['ti']
            o['tris'][ti] = fn(o['tris'][ti].copy(), c)
        self._recompute_normals(oi)
        self.ops_log.append(f'{label or objname}: {len(sel)} comps')
        return len(sel)

    def delete(self, objname, pred, count=None, label=''):
        oi, sel = self.select(objname, pred, count, label)
        o = self.objs[oi]
        for ci, c in sel:
            o['alive'][c['ti']] = False
        self.ops_log.append(f'DELETE {label or objname}: {len(sel)} comps')
        return len(sel)

    def analyze(self):
        view = []
        for o in self.objs:
            d = dict(o)
            t = o['tris'][o['alive']]
            d['tris'] = t
            e1 = t[:,1]-t[:,0]; e2 = t[:,2]-t[:,0]
            n = np.cross(e1, e2); ln = np.linalg.norm(n, axis=1)
            ok = ln > 1e-12
            n[ok] /= ln[ok][:,None]
            d['normals'] = n
            view.append(d)
        res = analyze_objs(view)
        return res

def summarize(res, minarea=0.05, top=40, filt=None):
    names = [o['name'] for o in res['objs']]
    faces = res['faces']
    pairs = res['pairs']
    vis = [p for p in pairs if p['visible']]
    allarea = sum(p['area'] for p in pairs); visarea = sum(p['area'] for p in vis)
    print(f'pairs={len(pairs)} all_area={allarea:.3f} visible_pairs={len(vis)} visible_area={visarea:.3f}')
    if top:
        ps = sorted(pairs, key=lambda p: -p['area'])
        shown = 0
        for p in ps:
            if p['area'] < minarea: break
            a = names[p['oi']]; b = names[p['oj']]
            if filt and filt not in a and filt not in b: continue
            oi, ti, vs, n = faces[p['fi']]
            oj, tj, vs2, n2 = faces[p['fj']]
            mn = vs.min(0); mx = vs.max(0); mn2 = vs2.min(0); mx2 = vs2.max(0)
            print(f"  {p['area']:8.3f} vis={int(p['visible'])} {a:20s} [{mn[0]:6.2f},{mn[1]:6.2f},{mn[2]:7.2f}]..[{mx[0]:6.2f},{mx[1]:6.2f},{mx[2]:7.2f}] ~ {b:20s} [{mn2[0]:6.2f},{mn2[1]:6.2f},{mn2[2]:7.2f}]..[{mx2[0]:6.2f},{mx2[1]:6.2f},{mx2[2]:7.2f}] n={np.round(p['normal'],2)}")
            shown += 1
            if shown >= top: break
    return visarea, allarea
