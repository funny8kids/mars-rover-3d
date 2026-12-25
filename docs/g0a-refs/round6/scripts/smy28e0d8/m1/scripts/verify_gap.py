import bpy,bmesh,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:]
path, target, px,py,pz = args[0], args[1], float(args[2]), float(args[3]), float(args[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
verts=[]; tris=[]; tgt_verts=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.name==target: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bm.verts.index_update()
    base=len(verts)
    for v in bm.verts:
        verts.append((v.co.x,v.co.y,v.co.z))
    for f in bm.faces:
        fv=f.verts
        for i in range(1,len(fv)-1):
            tris.append((base+fv[0].index, base+fv[i].index, base+fv[i+1].index))
    bm.free()
bvh=BVHTree.FromPolygons(verts,tris,all_triangles=True)
o=bpy.data.objects[target]
bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
tgt_verts=[(v.co.x,v.co.y,v.co.z) for v in bm.verts]; bm.free()
# nearest for target verts closest to point
tv=sorted(tgt_verts, key=lambda v:(v[0]-px)**2+(v[1]-py)**2+(v[2]-pz)**2)[:10]
for v in tv[:4]:
    loc,nrm,idx,dist=bvh.find_nearest(Vector(v))
    print('target vert', [round(c,3) for c in v], 'nearest dist', round(dist,4) if dist is not None else None, 'at', [round(c,3) for c in loc] if loc else None)
