# Map audit floating/loose-gap component bboxes to object names (world bbox matching).
# Usage: blender --background --python locate_floating.py -- <asset> [<asset>...]
import bpy, sys, os, json
from mathutils import Vector
argv=sys.argv[sys.argv.index("--")+1:]
M2=os.environ.get("RSB_M2") or os.getcwd()
D=os.path.join(M2,"data")
def objs_bbox():
    out=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        mn=Vector((1e9,)*3); mx=Vector((-1e9,)*3)
        for c in o.bound_box:
            w=o.matrix_world @ Vector(c)
            for i in range(3): mn[i]=min(mn[i],w[i]); mx[i]=max(mx[i],w[i])
        tris=sum(len(p.vertices)-2 for p in o.data.polygons)
        out.append((o.name,tris,list(mn),list(mx)))
    return out
for asset in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(M2,"..","..","..","public","assets",asset+".glb"))
    obs=objs_bbox()
    au=json.load(open(os.path.join(D,"audit_%s.json"%asset)))
    print("=== LOCATE",asset)
    for kind,key in (("FLOAT","floating_components"),("GAP","loose_gap_components")):
        for comp in au.get(key,[])[:12]:
            bb=comp["bbox"]; tris=comp["tris"]
            hits=[]
            for name,ot,mn,mx in obs:
                if abs(mn[0]-bb[0][0])<0.02 and abs(mn[1]-bb[0][1])<0.02 and abs(mn[2]-bb[0][2])<0.02 and abs(mx[0]-bb[1][0])<0.02 and abs(mx[1]-bb[1][1])<0.02 and abs(mx[2]-bb[1][2])<0.02:
                    hits.append(name)
            print("  %s tris=%d z=%.3f gap=%s bbox=%s -> %s" % (kind,tris,comp["minz"],comp["gap"],[[round(v,3) for v in bb[0]],[round(v,3) for v in bb[1]]], hits or "(multi-object comp)"))
