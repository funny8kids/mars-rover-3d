import json, struct, sys, os
def read_glb(path):
    data=open(path,'rb').read()
    off=12; chunks=[]
    while off<len(data):
        clen,ctype=struct.unpack_from('<II',data,off); off+=8
        chunks.append((ctype,data[off:off+clen])); off+=clen
    return json.loads(chunks[0][1].decode()), len(data)
for path in sys.argv[1:]:
    j,n=read_glb(path)
    print("="*90); print(os.path.basename(path), n, "B  nodes",len(j.get('nodes',[])),"meshes",len(j.get('meshes',[])),"mats",len(j.get('materials',[])),"images",len(j.get('images',[])))
    print("mats:", [m.get('name') for m in j.get('materials',[])])
    print("scene roots:", j['scenes'][0]['nodes'], "root names:", [j['nodes'][i].get('name') for i in j['scenes'][0]['nodes']])
    acc=j['accessors']; tot_t=0; tot_v=0
    prims=0
    for m in j['meshes']:
        for p in m['primitives']:
            v=acc[p['attributes']['POSITION']]['count']; t=acc[p['indices']]['count']//3 if 'indices' in p else v//3
            tot_v+=v; tot_t+=t; prims+=1
    print("TOTAL verts",tot_v,"tris",tot_t,"prims",prims)
    # hierarchy compressed: print nodes with non-identity transform or children
    for i,nd in enumerate(j['nodes']):
        nm=nd.get('name')
        tr=nd.get('translation'); ro=nd.get('rotation'); sc=nd.get('scale')
        ch=nd.get('children'); me=nd.get('mesh')
        if ch or tr or ro or sc:
            print("  n%d %-28s mesh=%s ch=%s T=%s R=%s S=%s"%(i,nm,me,ch,tr and [round(x,3) for x in tr],ro and [round(x,3) for x in ro],sc and [round(x,3) for x in sc]))
        else:
            print("  n%d %-28s mesh=%s"%(i,nm,me))
    # bbox from accessors (world bbox requires node transforms; print raw)
    mn=[1e9]*3; mx=[-1e9]*3
    for m in j['meshes']:
        for p in m['primitives']:
            pos=acc[p['attributes']['POSITION']]
            for k in range(3):
                if 'min' in pos: mn[k]=min(mn[k],pos['min'][k]); mx[k]=max(mx[k],pos['max'][k])
    print("mesh-local bbox", [round(x,3) for x in mn], [round(x,3) for x in mx])
    if j.get('images'):
        print("images:", [(im.get('name'), im.get('mimeType'), j['bufferViews'][im['bufferView']]['byteLength'] if 'bufferView' in im else None) for im in j['images']])
