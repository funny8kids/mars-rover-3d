# Replicate m2 visual_audit coplanar-overlap bucketing, dump ALL pairs with material + centroid cluster.
import bpy, bmesh, sys, math, json
from mathutils import Vector
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
bpy.context.view_layer.update()
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
# tight vertex world bbox for size
vs=[mw @ v.co for v in me.vertices]
mn=[min(v[i] for v in vs) for i in range(3)]; mx=[max(v[i] for v in vs) for i in range(3)]
size=max(mx[i]-mn[i] for i in range(3))
nmat=mw.inverted().transposed().to_3x3()
buckets={}
allf=[]
mats=[m.name for m in me.materials]
for pidx, poly in enumerate(me.polygons):
    vv=[mw @ me.vertices[vi].co for vi in poly.vertices]
    n=(nmat @ poly.normal).normalized()
    d=n.dot(vv[0])
    key=(round(n.x*50), round(n.y*50), round(n.z*50), round(d/max(1e-3,size*0.0005)))
    buckets.setdefault(key,[]).append((pidx,vv,n,poly.material_index))
    allf.append((vv,n))
def clip_area(t1,t2):
    def area2(poly):
        s=0.0
        for i in range(len(poly)):
            x1,y1=poly[i]; x2,y2=poly[(i+1)%len(poly)]
            s+=x1*y2-x2*y1
        return s*0.5
    def ccw(poly): return poly if area2(poly)>=0 else list(reversed(poly))
    a=ccw(list(t1)); b=ccw(list(t2)); out=a
    for i in range(len(b)):
        x1,y1=b[i]; x2,y2=b[(i+1)%len(b)]
        inp=out; out=[]
        if not inp: break
        ex,ey=x2-x1,y2-y1
        def side(q): return ex*(q[1]-y1)-ey*(q[0]-x1)
        prev=inp[-1]; sp=side(prev)
        for cur in inp:
            sc=side(cur)
            if sc>=0:
                if sp<0:
                    t=sp/(sp-sc); out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
                out.append(cur)
            elif sp>=0:
                t=sp/(sp-sc); out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
            prev=cur; sp=sc
    return abs(area2(out)) if len(out)>=3 else 0.0
eps2=max(1e-5,(size*0.0005)**2)
pairs=[]
for key, items in buckets.items():
    if len(items)<2 or len(items)>4000: continue
    n=items[0][2]
    ax=Vector((1,0,0)) if abs(n.x)<0.9 else Vector((0,1,0))
    u=n.cross(ax).normalized(); v=n.cross(u).normalized()
    proj={}
    for (fi,vv,nn,mi) in items:
        pts2=[(q.dot(u),q.dot(v)) for q in vv]
        xs=[q[0] for q in pts2]; ys=[q[1] for q in pts2]
        proj[fi]=(min(xs),min(ys),max(xs),max(ys),pts2)
    arr=sorted(items,key=lambda it:proj[it[0]][0])
    def tris2(pts2): return [(pts2[0],pts2[i],pts2[i+1]) for i in range(1,len(pts2)-1)]
    for ii in range(len(arr)):
        fi=arr[ii][0]; ab=proj[fi]
        for jj in range(ii+1,len(arr)):
            fj=arr[jj][0]; bb=proj[fj]
            if bb[0]>=ab[2]-1e-9: break
            if bb[1]>=ab[3] or bb[3]<=ab[1]: continue
            n1=arr[ii][2]; n2=arr[jj][2]
            if abs(n1.dot(n2))<0.997: continue
            copl_tol=max(0.0008,size*0.0008)
            p0=arr[ii][1][0]; pj=arr[jj][1]
            dev=max(abs(n1.dot(q-p0)) for q in pj)
            if dev>copl_tol: continue
            area=0.0
            for t1 in tris2(ab[4]):
                ax0=min(q[0] for q in t1); ax1=max(q[0] for q in t1); ay0=min(q[1] for q in t1); ay1=max(q[1] for q in t1)
                for t2 in tris2(bb[4]):
                    if max(q[0] for q in t2)<=ax0 or min(q[0] for q in t2)>=ax1: continue
                    if max(q[1] for q in t2)<=ay0 or min(q[1] for q in t2)>=ay1: continue
                    area+=clip_area(t1,t2)
            if area>eps2:
                same=n1.dot(n2)>0
                ctr=sum(arr[ii][1],Vector())/len(arr[ii][1])
                nrm=n1 if same else -n1
                pairs.append(dict(area=area,same=same,mat_a=mats[arr[ii][3]],mat_b=mats[arr[jj][3]],
                    fi=fi,fj=fj,pt=[round(c,3) for c in ctr],normal=[round(c,2) for c in nrm],
                    visible=(nrm.z>=-0.5)))
pairs.sort(key=lambda x:-x['area'])
print('TOTAL pairs', len(pairs), 'area', round(sum(x['area'] for x in pairs),4),
      'visible', sum(1 for x in pairs if x['visible']), 'visarea', round(sum(x['area'] for x in pairs if x['visible']),4))
# material-pair aggregation
from collections import defaultdict
agg=defaultdict(lambda:[0,0.0,0.0])
for x in pairs:
    k=tuple(sorted([x['mat_a'],x['mat_b']]))
    agg[k][0]+=1; agg[k][1]+=x['area']
    if x['visible']: agg[k][2]+=x['area']
print('--- by material pair ---')
for k,v in sorted(agg.items(), key=lambda kv:-kv[1][2])[:30]:
    print(' %-34s n=%4d area=%.4f vis=%.4f' % ('+'.join(k), v[0], v[1], v[2]))
print('--- top 40 pairs ---')
for x in pairs[:40]:
    print(' %.5f %-22s %-22s same=%d vis=%d fi=%d fj=%d pt=%s n=%s' % (x['area'], x['mat_a'], x['mat_b'], x['same'], x['visible'], x['fi'], x['fj'], x['pt'], x['normal']))
