import bpy, sys, json, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
out={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data; mw=o.matrix_world; nmat=mw.inverted().transposed().to_3x3()
    normals=[]; polys=[]; verts=[]
    for p in me.polygons:
        n=(nmat@p.normal).normalized()
        normals.append([n.x,n.y,n.z])
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        polys.append([[v.x,v.y,v.z] for v in vs])
    out[o.name]={'normals':normals,'polys':polys,'npoly':len(me.polygons),'nvert':len(me.vertices)}
json.dump(out, open(sys.argv[sys.argv.index('--')+2],'w'))
print('DUMPED', len(out))
