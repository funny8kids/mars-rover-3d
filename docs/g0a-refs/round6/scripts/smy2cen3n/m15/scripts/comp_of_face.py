import bpy, bmesh, sys
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
faces_idx=[int(x) for x in sys.argv[sys.argv.index('--')+2:]]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.363*2e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
print('welded faces', len(bm.faces), 'orig polys', len(me.polygons))
# NOTE: bmesh face indices differ from me.polygons; map by matching vertex coords of original polygon
for pidx in faces_idx:
    poly=me.polygons[pidx]
    vs=[mw @ me.vertices[vi].co for vi in poly.vertices]
    # find bm face with same vertex set (centroid+area)
    target=sum(vs,Vector())/len(vs); best=None; bd=1e9
    for f in bm.faces:
        c=f.calc_center_median()
        d=(c-target).length
        if d<bd: bd=d; best=f
    # grow component
    seen={best.index}; stack=[best]; comp=[]
    while stack:
        cur=stack.pop(); comp.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); stack.append(nf)
    mn=[1e9]*3; mx=[-1e9]*3; mats={}; area=0
    for f in comp:
        area+=f.calc_area(); mats[me.materials[f.material_index].name]=mats.get(me.materials[f.material_index].name,0)+1
        for v in f.verts:
            for k in range(3): mn[k]=min(mn[k],v.co[k]); mx[k]=max(mx[k],v.co[k])
    print('orig poly',pidx,'-> comp tris',sum(len(f.verts)-2 for f in comp),'faces',len(comp),'area',round(area,5),'bbox',[round(v,3) for v in mn],[round(v,3) for v in mx],'mats',mats)
