import bpy, bmesh, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
for path in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    print("==", os.path.basename(path))
    tot=0
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data
        areas=np.array([p.area for p in me.polygons])
        degen=(areas<1e-9).sum(); tiny=(areas<1e-7).sum()
        # zero-length edges / collinear ratio
        if degen or tiny:
            cen=[tuple(round(float(x),3) for x in me.polygons[i].center) for i in np.where(areas<1e-9)[0][:6]]
            print("  ", o.name, "tris", len(me.polygons), "area<1e-9:", int(degen), "area<1e-7:", int(tiny), "min area", float(areas.min()), "centers", cen)
            tot+=int(degen)
    print("  TOTAL zero-area tris:", tot)
    # ground sinkers
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        mw=np.array(o.matrix_world); vs=np.array([v.co[:] for v in o.data.vertices]); ws=vs@mw[:3,:3].T+mw[:3,3]
        if ws[:,2].min() < -0.001:
            print("  BELOW GROUND:", o.name, "minz", round(float(ws[:,2].min()),4), "nverts below", int((ws[:,2]<-0.001).sum()))
