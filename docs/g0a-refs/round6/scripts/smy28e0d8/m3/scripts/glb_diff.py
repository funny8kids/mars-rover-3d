# Compare two GLBs: node names & world transforms, material names/params, bbox, counts.
import json, struct, sys, os
import numpy as np

def read_glb(path):
    data=open(path,'rb').read(); off=12; chunks=[]
    while off<len(data):
        clen,ctype=struct.unpack_from('<II',data,off); off+=8
        chunks.append((ctype,data[off:off+clen])); off+=clen
    return json.loads(chunks[0][1].decode()), len(data)

def qmat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]],float)
def nmat(nd):
    if 'matrix' in nd: return np.array(nd['matrix'],float).reshape(4,4).T
    T=np.eye(4); T[:3,3]=nd.get('translation',[0,0,0]); R=qmat(nd.get('rotation',[0,0,0,1])); S=np.diag(list(nd.get('scale',[1,1,1]))+[1.0]); return T@R@S
def world_info(j):
    nodes=j['nodes']; acc=j['accessors']
    out={}; bmin=np.array([1e9]*3); bmax=np.array([-1e9]*3)
    def walk(i,M,parent):
        nd=nodes[i]; M2=M@nmat(nd); nm=nd.get('name','?')
        info={'parent':parent,'M':np.round(M2,5),'mesh':None}
        if 'mesh' in nd:
            m=j['meshes'][nd['mesh']]; tris=0; verts=0
            for p in m['primitives']:
                pos=acc[p['attributes']['POSITION']]; verts+=pos['count']
                tris+=acc[p['indices']]['count']//3 if 'indices' in p else pos['count']//3
                for cx in (pos['min'][0],pos['max'][0]):
                    for cy in (pos['min'][1],pos['max'][1]):
                        for cz in (pos['min'][2],pos['max'][2]):
                            v=M2[:3,:3]@np.array([cx,cy,cz])+M2[:3,3]
                            nonlocal bmin,bmax
                            bmin=np.minimum(bmin,v); bmax=np.maximum(bmax,v)
            info['mesh']=dict(tris=tris,verts=verts,mats=[j['materials'][p['material']]['name'] if 'material' in p else None for p in m['primitives']])
        out[nm]=info
        for c in nd.get('children',[]): walk(c,M2,nm)
    for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,np.eye(4),None)
    return out,bmin,bmax

def matsum(j):
    res={}
    for m in j.get('materials',[]):
        pbr=m.get('pbrMetallicRoughness',{})
        res[m['name']]=dict(
            bc=[round(float(x),4) for x in pbr.get('baseColorFactor',[1,1,1,1])],
            met=round(float(pbr.get('metallicFactor',1)),3), rough=round(float(pbr.get('roughnessFactor',1)),3),
            ext=sorted(m.get('extensions',{}).keys()), alpha=m.get('alphaMode','OPAQUE'), ds=m.get('doubleSided',False),
            em=[round(float(x),3) for x in m.get('emissiveFactor',[0,0,0])],
            tex=('baseColorTexture' in pbr, 'normalTexture' in m, 'metallicRoughnessTexture' in pbr))
    return res

if __name__=='__main__':
    a,b=sys.argv[1],sys.argv[2]
    ja,na=read_glb(a); jb,nb=read_glb(b)
    na_,amin,amax=world_info(ja); nb_,bmin,bmax=world_info(jb)
    print("A", os.path.basename(a), na, "B", os.path.basename(b), nb)
    print("nodes A=%d B=%d  missing_in_B=%s  new_in_B=%s"%(len(na_),len(nb_), sorted(set(na_)-set(nb_))[:8], sorted(set(nb_)-set(na_))[:8]))
    # compare shared nodes
    md=0; matdiff=[]
    for k in sorted(set(na_)&set(nb_)):
        if not np.allclose(na_[k]['M'], nb_[k]['M'], atol=1e-4): matdiff.append(k)
        if na_[k]['parent']!=nb_[k]['parent']: md+=1
        if na_[k]['mesh'] and nb_[k]['mesh']:
            if na_[k]['mesh']['mats']!=nb_[k]['mesh']['mats']: md+=1
    print("transform_diffs:", len(matdiff), matdiff[:6], "other_diffs:", md)
    print("bbox A", np.round(amin,4), np.round(amax,4))
    print("bbox B", np.round(bmin,4), np.round(bmax,4))
    print("bbox diff", np.round(np.r_[bmin-amin,bmax-amax],4))
    sa=sum(v['mesh']['tris'] for v in na_.values() if v['mesh']); sb=sum(v['mesh']['tris'] for v in nb_.values() if v['mesh'])
    va=sum(v['mesh']['verts'] for v in na_.values() if v['mesh']); vb=sum(v['mesh']['verts'] for v in nb_.values() if v['mesh'])
    print("instanced tris A=%d B=%d ; instanced verts A=%d B=%d"%(sa,sb,va,vb))
    ma,mb=matsum(ja),matsum(jb)
    print("mats A=%d B=%d missing=%s new=%s"%(len(ma),len(mb), sorted(set(ma)-set(mb)), sorted(set(mb)-set(ma))))
    for k in sorted(set(ma)&set(mb)):
        diffs={kk:(ma[k][kk],mb[k][kk]) for kk in ma[k] if ma[k][kk]!=mb[k][kk]}
        if diffs: print("  matdiff",k,diffs)
