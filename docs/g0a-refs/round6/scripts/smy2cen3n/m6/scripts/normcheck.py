import bpy, sys, os
from mathutils import Vector
from collections import Counter
a=os.path.abspath(sys.argv[sys.argv.index('--')+1])
b=os.path.abspath(sys.argv[sys.argv.index('--')+2])
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=p)
    bpy.context.view_layer.update()
    d={}
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data; mw=o.matrix_world; nmat=mw.inverted().transposed().to_3x3()
        ns=Counter(); areas=[]
        for poly in me.polygons:
            n=(nmat @ poly.normal).normalized()
            ns[(round(n.x,3),round(n.y,3),round(n.z,3))]+=1
            vs=[mw @ me.vertices[i].co for i in poly.vertices]
            ar=0.0
            for i in range(1,len(vs)-1):
                ar += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
            areas.append(ar)
        d[o.name]=(len(me.polygons), len(me.vertices), ns, round(sum(areas),4), round(min(areas),8) if areas else 0)
    return d
A=load(a); B=load(b)
assert set(A)==set(B), (set(A)^set(B))
bad=[]
for k in sorted(A):
    na,nva,nsa,sa,mna=A[k]; nb,nvb,nsb,sb,mnb=B[k]
    if na!=nb or nsa!=nsb:
        diff={kk:(nsa[kk],nsb[kk]) for kk in set(nsa)|set(nsb) if nsa[kk]!=nsb[kk]}
        bad.append((k,na,nb,len(diff),list(diff.items())[:3]))
    print('%-22s polys %d=%d verts %d->%d area %.3f->%.3f minface %.2e->%.2e normals_hist_same=%s' % (k,na,nb,nva,nvb,sa,sb,mna,mnb,nsa==nsb))
print('NORMAL_HIST_MISMATCH_OBJS', len(bad))
for x in bad: print(' ', x)
print('NORMCHECK', 'PASS' if not bad else 'FAIL')
