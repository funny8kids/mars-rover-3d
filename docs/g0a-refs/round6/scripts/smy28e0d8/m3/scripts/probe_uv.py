import bpy, sys, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for nm in argv[1:]:
    o=bpy.data.objects.get(nm)
    if o is None: print(nm,"missing"); continue
    me=o.data
    if not me.uv_layers: print(nm,"no uv"); continue
    uv=me.uv_layers[0].data
    print(nm, "locals", np.round(np.array([v.co[:] for v in me.vertices]).min(0),3), np.round(np.array([v.co[:] for v in me.vertices]).max(0),3))
    tiles=[]
    for p in me.polygons[:400]:
        n=p.normal; ax=int(np.argmax(np.abs(n)))
        for li in p.loop_indices:
            vi=me.loops[li].vertex_index; co=me.vertices[vi].co
            u,v=uv[li].uv
            axes=[i for i in range(3) if i!=ax]
            for k,comp in enumerate((u,v)):
                val=co[axes[k]]
                if abs(val)>0.02 and abs(comp)>0.005: tiles.append(val/comp)
    tiles=np.array(tiles)
    print("  tile estimate median %.4f (n=%d)"%(np.median(tiles), len(tiles)))
