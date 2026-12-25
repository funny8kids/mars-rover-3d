import bpy, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
GLB=argv[0]; names=argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for nm in names:
    o=bpy.data.objects.get(nm)
    if not o: print("MISSING",nm); continue
    mw=np.array(o.matrix_world); vs=np.array([v.co[:] for v in o.data.vertices]); ws=vs@mw[:3,:3].T+mw[:3,3]
    print("%-22s verts=%4d bbox min=%s max=%s"%(nm,len(ws), np.round(ws.min(0),4), np.round(ws.max(0),4)))
    if len(sys.argv)>3 and nm==names[0]:
        pass
