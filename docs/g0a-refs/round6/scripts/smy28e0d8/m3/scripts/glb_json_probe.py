import json, struct, sys, os

def read_glb(path):
    with open(path,'rb') as f:
        data=f.read()
    magic,ver,length=struct.unpack_from('<III',data,0)
    assert magic==0x46546C67
    off=12; chunks=[]
    while off<length:
        clen,ctype=struct.unpack_from('<II',data,off); off+=8
        chunks.append((ctype,data[off:off+clen])); off+=clen
    j=json.loads(chunks[0][1].decode('utf-8'))
    return j, chunks, len(data)

for path in sys.argv[1:]:
    j,chunks,n=read_glb(path)
    print("="*100)
    print(os.path.basename(path), "bytes=",n,"nodes=",len(j.get('nodes',[])),"meshes=",len(j.get('meshes',[])),"mats=",len(j.get('materials',[])),"images=",len(j.get('images',[])),"tex=",len(j.get('textures',[])))
    print("materials:", [m.get('name') for m in j.get('materials',[])])
    print("extensionsUsed:", j.get('extensionsUsed'))
    print("scenes:", j.get('scenes'))
    # nodes summary
    for i,nd in enumerate(j.get('nodes',[])):
        if i<60:
            print(" node",i,nd.get('name'), "mesh=",nd.get('mesh'), "children=",nd.get('children'), "T=",nd.get('translation'), "R=",nd.get('rotation'), "S=",nd.get('scale'))
    # mesh primitives summary + counts
    tot_tris=0; tot_verts=0
    acc=j.get('accessors',[])
    for mi,m in enumerate(j.get('meshes',[])):
        tris=0; verts=0; prims=[]
        for p in m.get('primitives',[]):
            pos=acc[p['attributes']['POSITION']]; verts+=pos['count']
            if 'indices' in p:
                tris+=acc[p['indices']]['count']//3
            else:
                tris+=pos['count']//3
            prims.append((j['materials'][p['material']]['name'] if 'material' in p else None, pos['count'], acc[p['indices']]['count']//3 if 'indices' in p else pos['count']//3, sorted(p['attributes'].keys())))
        tot_tris+=tris; tot_verts+=verts
        print(" mesh",mi,repr(m.get('name')),"verts=",verts,"tris=",tris, "prims=", len(prims))
        for pr in prims:
            print("    prim",pr[0],pr[1],pr[2],pr[3])
    print("TOTAL verts=",tot_verts,"tris=",tot_tris)
    # accessor minmax for POSITION gives bbox per node roughly
    mn=[1e9]*3; mx=[-1e9]*3
    for m in j.get('meshes',[]):
        for p in m.get('primitives',[]):
            pos=acc[p['attributes']['POSITION']]
            if 'min' in pos:
                for k in range(3):
                    mn[k]=min(mn[k],pos['min'][k]); mx[k]=max(mx[k],pos['max'][k])
    print("raw POSITION bbox min=",mn,"max=",mx)
    print("images:", [(im.get('name'), im.get('mimeType'), j['bufferViews'][im['bufferView']]['byteLength'] if 'bufferView' in im else None) for im in j.get('images',[])])
