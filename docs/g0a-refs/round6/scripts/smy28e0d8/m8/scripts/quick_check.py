import bpy, bmesh, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in sorted([o for o in bpy.data.objects if o.type=='MESH'], key=lambda o:o.name):
    me = o.data; mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    W={}; wid=[]
    for v in bm.verts:
        p = mw @ v.co; k=(round(p.x*1e5),round(p.y*1e5),round(p.z*1e5)); wid.append(W.setdefault(k,len(W)))
    ec={}
    for f in bm.faces:
        vs=[wid[v.index] for v in f.verts]
        for i in range(len(vs)):
            a,b=vs[i],vs[(i+1)%len(vs)]
            if a!=b: ec[(min(a,b),max(a,b))]=ec.get((min(a,b),max(a,b)),0)+1
    bd=sum(1 for c in ec.values() if c==1); nm=sum(1 for c in ec.values() if c>2)
    dg=0
    for f in bm.faces:
        vs=[mw @ v.co for v in f.verts]
        ar=sum(((vs[i+1]-vs[i]).cross(vs[i+2]-vs[i])).length/2 for i in range(len(vs)-2)) if len(vs)>2 else 0
        if ar < 1e-10: dg+=1
    used=set(v.index for f in bm.faces for v in f.verts)
    loose=len(bm.verts)-len(used)
    sig={}
    for f in bm.faces:
        key=tuple(sorted((round((mw@v.co).x,4),round((mw@v.co).y,4),round((mw@v.co).z,4)) for v in f.verts))
        sig[key]=sig.get(key,0)+1
    dup=sum(v-1 for v in sig.values() if v>1)
    if bd or nm or dg or loose or dup:
        print('QC', o.name, 'faces', len(bm.faces), 'bd', bd, 'nm', nm, 'degen', dg, 'loose', loose, 'dup', dup)
    bm.free()
