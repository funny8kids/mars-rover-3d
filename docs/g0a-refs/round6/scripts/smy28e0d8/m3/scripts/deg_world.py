import bpy, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
for path in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    print("==", os.path.basename(path))
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data; mw=np.array(o.matrix_world)
        areas=np.array([p.area for p in me.polygons])
        idx=np.where(areas<1e-9)[0]
        if len(idx)==0: continue
        cs=[]
        for i in idx:
            p=me.polygons[i]
            c=mw[:3,:3]@np.array(p.center[:])+mw[:3,3]
            cs.append(c)
        cs=np.array(cs)
        print("  OBJ %-18s zero-area=%d  world bbox min=%s max=%s"%(o.name,len(idx),np.round(cs.min(0),3),np.round(cs.max(0),3)))
        # cluster by rounding 2 decimals
        from collections import Counter
        cnt=Counter(tuple(np.round(c,2)) for c in cs)
        for k,v in cnt.most_common(8): print("      cluster",k,"x",v)
