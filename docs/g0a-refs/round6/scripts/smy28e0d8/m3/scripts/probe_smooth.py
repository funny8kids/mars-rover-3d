import bpy, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for nm in argv[1:]:
    o=bpy.data.objects[nm]; me=o.data
    me.calc_loop_triangles()
    ln=me.corner_normals  # read-only; per-loop
    ns=np.array([v.vector[:] for v in ln])
    fn=np.array([p.normal[:] for p in me.polygons])
    counts=np.array([p.loop_total for p in me.polygons])
    offs=np.concatenate([[0],np.cumsum(counts)])
    sm=np.array([p.use_smooth for p in me.polygons])
    # per polygon: max angle between loop normals and face normal
    mx=[]
    for i in range(len(fn)):
        a=ns[offs[i]:offs[i+1]]
        d=np.clip(a@fn[i],-1,1); mx.append(np.degrees(np.arccos(d)).max())
    mx=np.array(mx)
    print(nm, "polys",len(fn), "smooth",int(sm.sum()), "loop-vs-face maxang: smooth mean %.1f, flat mean %.1f"%(mx[sm].mean() if sm.any() else -1, mx[~sm].mean() if (~sm).any() else -1))
    print("   flat polys with maxang>1:", int(((~sm)&(mx>1)).sum()), " smooth polys maxang<1:", int((sm&(mx<1)).sum()))
