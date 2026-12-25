"""Replicate m2 visual_audit.py coplanar-pair detection (full, uncapped) and summarize."""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset

def tri_area(a,b,c):
    return float(np.linalg.norm(np.cross(b-a,c-a))*0.5)

def clip_area(t1, t2):
    def area2(poly):
        s=0.0
        for i in range(len(poly)):
            x1,y1=poly[i]; x2,y2=poly[(i+1)%len(poly)]
            s += x1*y2-x2*y1
        return s*0.5
    def ccw(poly):
        return poly if area2(poly)>=0 else list(reversed(poly))
    a=ccw(list(t1)); b=ccw(list(t2))
    out=a
    for i in range(len(b)):
        x1,y1=b[i]; x2,y2=b[(i+1)%len(b)]
        inp=out; out=[]
        if not inp: break
        ex,ey=x2-x1,y2-y1
        def side(p): return ex*(p[1]-y1)-ey*(p[0]-x1)
        prev=inp[-1]; sp=side(prev)
        for cur in inp:
            sc=side(cur)
            if sc>=0:
                if sp<0:
                    t=sp/(sp-sc)
                    out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
                out.append(cur)
            elif sp>=0:
                t=sp/(sp-sc)
                out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
            prev=cur; sp=sc
    return abs(area2(out)) if len(out)>=3 else 0.0

def analyze(path, verbose=True):
    j, bin_, objs = load_asset(path)
    return analyze_objs(objs, path=path)

def analyze_objs(objs, path=None):
    j=None; bin_=None
    mns=np.array([1e9]*3); mxs=np.array([-1e9]*3)
    for o in objs:
        t=o['tris'].reshape(-1,3)
        mns=np.minimum(mns,t.min(0)); mxs=np.maximum(mxs,t.max(0))
    size = float(max(mxs-mns))
    weld_eps = max(1e-5, size*2e-5)
    # m2 per-object welding changes geometry? m2 copl uses me.polygons (unwelded) directly.
    # Bucket faces exactly like m2.
    buckets={}
    faces=[]  # (objidx, tri_idx, pts, n)
    for oi,o in enumerate(objs):
        for ti in range(len(o['tris'])):
            vs=o['tris'][ti]; n=o['normals'][ti]
            if np.linalg.norm(n)<0.5: continue
            d=float(n @ vs[0])
            key=(round(float(n[0])*50), round(float(n[1])*50), round(float(n[2])*50),
                 round(d/max(1e-3, size*0.0005)))
            buckets.setdefault(key,[]).append((len(faces),vs,n,oi))
            faces.append((oi,ti,vs,n))
    eps2=max(1e-5,(size*0.0005)**2)
    copl_tol=max(0.0008,size*0.0008)
    pairs=[]
    for key, items in buckets.items():
        if len(items)<2 or len(items)>4000: continue
        n=items[0][2]
        ax=np.array([1.0,0,0]) if abs(n[0])<0.9 else np.array([0,1.0,0])
        u=np.cross(n,ax); u/=np.linalg.norm(u)
        v=np.cross(n,u); v/=np.linalg.norm(v)
        proj={}
        for (fi,vs,nn,oi) in items:
            pts2=[(float(p@u), float(p@v)) for p in vs]
            xs=[q[0] for q in pts2]; ys=[q[1] for q in pts2]
            proj[fi]=(min(xs),min(ys),max(xs),max(ys),pts2)
        arr=sorted(items,key=lambda it: proj[it[0]][0])
        for ii in range(len(arr)):
            fi=arr[ii][0]; ab=proj[fi]
            for jj in range(ii+1,len(arr)):
                fj=arr[jj][0]; bb=proj[fj]
                if bb[0]>=ab[2]-1e-9: break
                if bb[1]>=ab[3] or bb[3]<=ab[1]: continue
                n1=arr[ii][2]; n2=arr[jj][2]
                if abs(float(n1@n2))<0.997: continue
                p0=arr[ii][1][0]; pj=arr[jj][1]
                dev=max(abs(float(n1@(p-p0))) for p in pj)
                if dev>copl_tol: continue
                # fan tris
                def tris2(pts2): return [(pts2[0],pts2[i],pts2[i+1]) for i in range(1,len(pts2)-1)]
                t1s=tris2(ab[4]); t2s=tris2(bb[4])
                area=0.0
                for t1 in t1s:
                    ax0=min(p[0] for p in t1); ax1=max(p[0] for p in t1)
                    ay0=min(p[1] for p in t1); ay1=max(p[1] for p in t1)
                    for t2 in t2s:
                        if max(p[0] for p in t2)<=ax0 or min(p[0] for p in t2)>=ax1: continue
                        if max(p[1] for p in t2)<=ay0 or min(p[1] for p in t2)>=ay1: continue
                        area += clip_area(t1,t2)
                if area<=eps2: continue
                same=float(n1@n2)>0
                nrmv = n1 if same else -n1
                visible = nrmv[2] >= -0.5
                pairs.append(dict(fi=fi,fj=fj,area=area,same=bool(same),visible=bool(visible),
                                  normal=[float(x) for x in nrmv],
                                  oi=arr[ii][3],oj=arr[jj][3]))
    return dict(j=j,objs=objs,size=size,pairs=pairs,faces=faces,eps2=eps2,copl_tol=copl_tol)

if __name__=='__main__':
    path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
    r=analyze(path)
    pairs=r['pairs']
    objs=r['objs']
    names=[o['name'] for o in objs]
    print('size',r['size'],'eps2',r['eps2'],'copl_tol',r['copl_tol'],'pairs',len(pairs))
    vis=[p for p in pairs if p['visible']]
    print('visible pairs',len(vis),'area',round(sum(p['area'] for p in vis),4),
          'all area',round(sum(p['area'] for p in pairs),4),
          'down',round(sum(p['area'] for p in pairs if not p['visible']),4))
    from collections import defaultdict
    byop=defaultdict(lambda:[0,0.0])
    for p in pairs:
        k=tuple(sorted((names[p['oi']],names[p['oj']])))
        byop[k][0]+=1; byop[k][1]+=p['area']
    print('--- by object pair ---')
    for k,(c,a) in sorted(byop.items(),key=lambda kv:-kv[1][1]):
        print(f'{k[0]:24s} {k[1]:24s} pairs={c:5d} area={a:9.3f}')
