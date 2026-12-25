import bpy, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
for path in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    print("==", os.path.basename(path))
    seen=0
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data
        sm=sum(1 for p in me.polygons if p.use_smooth)
        sharp=sum(1 for e in me.edges if e.use_edge_sharp)
        if seen<6:
            print("  %-18s verts=%4d polys=%4d custom_normals=%s smooth=%d/%d sharp_edges=%d attrs=%s"%(o.name,len(me.vertices),len(me.polygons),getattr(me,'has_custom_normals',None),sm,len(me.polygons),sharp,[a.name for a in me.attributes][:6]))
        seen+=1
